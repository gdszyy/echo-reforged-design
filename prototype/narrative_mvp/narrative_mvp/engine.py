"""Bounded deterministic planner and renderer for runtime story artifacts."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Iterable, Mapping, MutableMapping, Sequence

from .errors import EventJournalError, SearchBudgetError
from .fact_graph import build_fact_graph, normalise_event_journal
from .io import canonical_json_bytes, load_json, sha256
from .validation import (
    validate_generation_result,
    validate_instance,
    validate_pattern_pack,
)


DEFAULT_PATTERN_PACK_PATH = (
    Path(__file__).resolve().parent.parent / "pattern_packs" / "echo_reforged_core_v1.json"
)


EVENT_DESCRIPTIONS: dict[str, str] = {
    "settlement_founded": "a settlement was founded",
    "defense_started": "the defense began",
    "defense_succeeded": "the settlement's defense succeeded",
    "defense_failed": "the settlement's defense failed",
    "monster_defeated": "a monster was defeated",
    "beta_crystal_mined": "beta crystal was mined",
    "alpha_crystal_surge": "alpha crystal activity surged",
    "mine_collapse": "the mine collapsed",
    "actor_injured": "an actor was injured",
    "actor_died": "an actor died",
    "migration_started": "a migration began",
    "migration_arrived": "a migration arrived",
    "migration_abandoned": "a migration was abandoned",
    "relic_discovered": "a relic was discovered",
    "clue_discovered": "a clue was discovered",
}

PATTERN_TITLES: dict[str, str] = {
    "heroic_defense": "The Recorded Defense",
    "mining_tragedy": "The Mine Record",
    "unfinished_migration": "The Unfinished Migration",
    "self_trace_next_cycle": "A Trace Across Cycles",
    "factual_chronicle": "A Factual Chronicle",
}


def load_default_pattern_pack() -> dict[str, Any]:
    """Load and validate the bundled repo-native PatternPack."""

    pack = load_json(DEFAULT_PATTERN_PACK_PATH)
    validate_pattern_pack(pack)
    return pack


def _coerce_pack(pattern_pack: Any) -> dict[str, Any]:
    if pattern_pack is None:
        return load_default_pattern_pack()
    if isinstance(pattern_pack, (str, Path)):
        value = load_json(pattern_pack)
    elif isinstance(pattern_pack, Mapping):
        value = copy.deepcopy(dict(pattern_pack))
    else:
        raise TypeError("pattern_pack must be a mapping, path, or None")
    validate_pattern_pack(value)
    return value


class _SeedChooser:
    """Hash-indexed deterministic chooser with an auditable trace."""

    def __init__(self, seed: int | str) -> None:
        if isinstance(seed, bool) or not isinstance(seed, (int, str)):
            raise TypeError("seed must be an integer or string")
        self.seed = seed
        self.decisions: list[dict[str, Any]] = []

    def choose(self, label: str, values: Sequence[Any]) -> Any:
        if not values:
            raise ValueError(f"cannot choose from an empty sequence: {label}")
        digest = sha256({"algorithm": "sha256-index-v1", "seed": self.seed, "label": label})
        index = int(digest, 16) % len(values)
        selected = values[index]
        self.decisions.append(
            {
                "label": label,
                "candidate_count": len(values),
                "selected_index": index,
                "selected": copy.deepcopy(selected),
                "digest_prefix": digest[:16],
            }
        )
        return selected

    def trace(self) -> dict[str, Any]:
        return {
            "algorithm": "sha256-index-v1",
            "seed": self.seed,
            "decisions": copy.deepcopy(self.decisions),
        }


def _fact_order(fact: Mapping[str, Any]) -> tuple[int, int, str]:
    return (int(fact["cycle"]), int(fact["tick"]), str(fact["fact_id"]))


def _event_id_for_fact(fact: Mapping[str, Any]) -> str:
    return str(fact["event_id"])


def _causal_adjacency(
    links: Sequence[Mapping[str, Any]],
) -> dict[str, list[tuple[str, str]]]:
    adjacency: dict[str, list[tuple[str, str]]] = {}
    for link in links:
        adjacency.setdefault(str(link["cause_event_id"]), []).append(
            (str(link["effect_event_id"]), str(link["causal_link_id"]))
        )
    for values in adjacency.values():
        values.sort()
    return adjacency


def _causal_path(
    cause_event_id: str,
    effect_event_id: str,
    links: Sequence[Mapping[str, Any]],
) -> list[str] | None:
    """Return a deterministic explicit/registered causal path, if one exists."""

    adjacency = _causal_adjacency(links)
    frontier: list[tuple[str, list[str]]] = [(cause_event_id, [])]
    visited = {cause_event_id}
    while frontier:
        current, path = frontier.pop(0)
        for neighbour, link_id in adjacency.get(current, []):
            next_path = path + [link_id]
            if neighbour == effect_event_id:
                return next_path
            if neighbour not in visited:
                visited.add(neighbour)
                frontier.append((neighbour, next_path))
    return None


def _roles_for_constraint(constraint: Mapping[str, Any]) -> set[str]:
    result = set(constraint.get("roles", []))
    for key in ("before", "after", "from", "to", "role", "references"):
        value = constraint.get(key)
        if isinstance(value, str):
            result.add(value)
    return result


def _same_location(left: Mapping[str, Any], right: Mapping[str, Any]) -> bool:
    return left["location_id"] is not None and left["location_id"] == right["location_id"]


def _shares_actor(left: Mapping[str, Any], right: Mapping[str, Any]) -> bool:
    return bool(set(left["actor_ids"]) & set(right["actor_ids"]))


def _later_event_matches(
    anchor: Mapping[str, Any], candidate: Mapping[str, Any], match: str
) -> bool:
    if _fact_order(candidate) <= _fact_order(anchor):
        return False
    actor_match = _shares_actor(anchor, candidate)
    location_match = _same_location(anchor, candidate)
    anchor_payload_ids = {
        value
        for key, value in anchor.get("data", {}).items()
        if key.endswith("_id") and isinstance(value, str)
    }
    candidate_payload_ids = {
        value
        for key, value in candidate.get("data", {}).items()
        if key.endswith("_id") and isinstance(value, str)
    }
    payload_identity_match = bool(anchor_payload_ids & candidate_payload_ids)
    if match == "actor":
        return actor_match
    if match == "location":
        return location_match
    return actor_match or location_match or payload_identity_match


def _beliefs_for_causal_pair(
    cause: Mapping[str, Any],
    effect: Mapping[str, Any],
    audience_beliefs: Sequence[Mapping[str, Any]],
) -> list[Mapping[str, Any]]:
    """Return beliefs that directionally cover cause then effect."""

    cause_fact_id = str(cause["fact_id"])
    effect_fact_id = str(effect["fact_id"])
    matches: list[Mapping[str, Any]] = []
    for belief in audience_beliefs:
        fact_ids = list(belief["fact_ids"])
        if belief["relation"] != "causes":
            continue
        if cause_fact_id not in fact_ids or effect_fact_id not in fact_ids:
            continue
        if fact_ids.index(cause_fact_id) >= fact_ids.index(effect_fact_id):
            continue
        matches.append(belief)
    return sorted(matches, key=lambda item: str(item["belief_id"]))


def _belief_ids_for_fact(
    fact: Mapping[str, Any], audience_beliefs: Sequence[Mapping[str, Any]]
) -> list[str]:
    if fact["modality"] in {"canonical", "unknown"}:
        return []
    fact_id = str(fact["fact_id"])
    return sorted(
        str(belief["belief_id"])
        for belief in audience_beliefs
        if fact_id in belief["fact_ids"]
    )


def _constraint_holds(
    constraint: Mapping[str, Any],
    bindings: Mapping[str, Mapping[str, Any]],
    all_facts: Sequence[Mapping[str, Any]],
    causal_links: Sequence[Mapping[str, Any]],
    audience_beliefs: Sequence[Mapping[str, Any]],
) -> bool:
    kind = constraint["type"]
    if kind == "same_location":
        left, right = (bindings[name] for name in constraint["roles"])
        return _same_location(left, right)
    if kind == "shares_actor":
        left, right = (bindings[name] for name in constraint["roles"])
        return _shares_actor(left, right)
    if kind == "cycle_order":
        before = bindings[constraint["before"]]
        after = bindings[constraint["after"]]
        delta = int(after["cycle"]) - int(before["cycle"])
        return delta >= int(constraint.get("min_cycle_delta", 0)) and _fact_order(before) < _fact_order(after)
    if kind == "causal":
        cause = bindings[constraint["from"]]
        effect = bindings[constraint["to"]]
        path = _causal_path(_event_id_for_fact(cause), _event_id_for_fact(effect), causal_links)
        endpoints_are_canonical = (
            cause["modality"] == "canonical" and effect["modality"] == "canonical"
        )
        if path is not None and endpoints_are_canonical:
            return True
        return constraint.get("on_missing") == "rumor" and bool(
            _beliefs_for_causal_pair(cause, effect, audience_beliefs)
        )
    if kind == "no_later_event":
        anchor = bindings[constraint["role"]]
        forbidden = set(constraint["event_types"])
        return not any(
            fact["predicate"] in forbidden
            and _later_event_matches(anchor, fact, constraint.get("match", "actor_or_location"))
            for fact in all_facts
        )
    if kind == "payload_references":
        source = bindings[constraint["role"]]
        referenced = bindings[constraint["references"]]
        values = source.get("data", {}).get(constraint["field"], [])
        return isinstance(values, list) and referenced["event_id"] in values
    raise ValueError(f"unsupported constraint type: {kind}")


def _partial_constraints_hold(
    pattern: Mapping[str, Any],
    bindings: Mapping[str, Mapping[str, Any]],
    all_facts: Sequence[Mapping[str, Any]],
    causal_links: Sequence[Mapping[str, Any]],
    audience_beliefs: Sequence[Mapping[str, Any]],
) -> bool:
    bound_roles = set(bindings)
    for constraint in pattern["constraints"]:
        referenced = _roles_for_constraint(constraint)
        if referenced <= bound_roles and not _constraint_holds(
            constraint, bindings, all_facts, causal_links, audience_beliefs
        ):
            return False
    return True


def _find_binding(
    pattern: Mapping[str, Any],
    facts: Sequence[Mapping[str, Any]],
    causal_links: Sequence[Mapping[str, Any]],
    audience_beliefs: Sequence[Mapping[str, Any]],
    state: MutableMapping[str, Any],
) -> dict[str, Mapping[str, Any]] | None:
    roles: Sequence[Mapping[str, Any]] = pattern["roles"]
    candidates_by_role = {
        role["name"]: [fact for fact in facts if fact["predicate"] in role["event_types"]]
        for role in roles
    }

    def recurse(index: int, bindings: dict[str, Mapping[str, Any]]) -> dict[str, Mapping[str, Any]] | None:
        if index == len(roles):
            return dict(bindings)
        role = roles[index]
        role_name = role["name"]
        used = {fact["fact_id"] for fact in bindings.values()}
        for fact in candidates_by_role[role_name]:
            if fact["fact_id"] in used:
                continue
            if state["nodes_expanded"] >= state["node_budget"]:
                state["exhausted"] = True
                return None
            state["nodes_expanded"] += 1
            bindings[role_name] = fact
            if _partial_constraints_hold(
                pattern, bindings, facts, causal_links, audience_beliefs
            ):
                result = recurse(index + 1, bindings)
                if result is not None:
                    return result
                if state["exhausted"]:
                    bindings.pop(role_name, None)
                    return None
            bindings.pop(role_name, None)
        return None

    return recurse(0, {})


def _search(
    patterns: Sequence[Mapping[str, Any]],
    facts: Sequence[Mapping[str, Any]],
    causal_links: Sequence[Mapping[str, Any]],
    audience_beliefs: Sequence[Mapping[str, Any]],
    node_budget: int,
) -> tuple[Mapping[str, Any] | None, dict[str, Mapping[str, Any]], dict[str, Any]]:
    state: dict[str, Any] = {
        "nodes_expanded": 0,
        "node_budget": node_budget,
        "exhausted": False,
    }
    considered: list[dict[str, str]] = []
    ordered_patterns = sorted(patterns, key=lambda item: (-int(item["priority"]), item["id"], item["version"]))
    selected_pattern: Mapping[str, Any] | None = None
    selected_binding: dict[str, Mapping[str, Any]] = {}
    for pattern in ordered_patterns:
        considered.append({"id": pattern["id"], "version": pattern["version"]})
        binding = _find_binding(
            pattern, facts, causal_links, audience_beliefs, state
        )
        if binding is not None:
            selected_pattern = pattern
            selected_binding = binding
            break
        if state["exhausted"]:
            break
    termination = "node_budget_exhausted" if state["exhausted"] else "complete"
    metadata = {
        "nodes_expanded": state["nodes_expanded"],
        "visited_nodes": state["nodes_expanded"],
        "node_budget": node_budget,
        "termination": termination,
        "terminated": True,
        "patterns_considered": considered,
        "candidate_count": 1 if selected_pattern is not None else 0,
    }
    return selected_pattern, selected_binding, metadata


def _fact_text(fact: Mapping[str, Any]) -> str:
    description = EVENT_DESCRIPTIONS.get(str(fact["predicate"]), str(fact["predicate"]).replace("_", " "))
    actors = ", ".join(fact["actor_ids"])
    location = fact["location_id"]
    qualifiers: list[str] = []
    if actors:
        qualifiers.append("actors " + actors)
    if location is not None:
        qualifiers.append("at " + str(location))
    qualifiers.append(f"in cycle {fact['cycle']} tick {fact['tick']}")
    return description + " (" + "; ".join(qualifiers) + ")"


def _unique_bound_facts(bindings: Mapping[str, Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    by_id = {str(fact["fact_id"]): fact for fact in bindings.values()}
    return sorted(by_id.values(), key=_fact_order)


def _claim_id(pattern_id: str, kind: str, fact_ids: Sequence[str], ordinal: int) -> str:
    return "claim:" + sha256([pattern_id, kind, list(fact_ids), ordinal])[:24]


def _claims_for_pattern(
    pattern: Mapping[str, Any],
    bindings: Mapping[str, Mapping[str, Any]],
    causal_links: Sequence[Mapping[str, Any]],
    audience_beliefs: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    claims: list[dict[str, Any]] = []
    for fact in _unique_bound_facts(bindings):
        fact_ids = [str(fact["fact_id"])]
        claims.append(
            {
                "claim_id": _claim_id(pattern["id"], "event_fact", fact_ids, len(claims)),
                "kind": "event_fact",
                "text": _fact_text(fact),
                "modality": fact["modality"],
                "fact_ids": fact_ids,
                "causal_link_ids": [],
                "belief_ids": _belief_ids_for_fact(fact, audience_beliefs),
                "cause_fact_ids": [],
                "effect_fact_ids": [],
                "relation": None,
            }
        )
    for constraint in pattern["constraints"]:
        if constraint["type"] != "causal":
            continue
        cause = bindings[constraint["from"]]
        effect = bindings[constraint["to"]]
        cause_ids = [str(cause["fact_id"])]
        effect_ids = [str(effect["fact_id"])]
        all_fact_ids = cause_ids + effect_ids
        causal_path = _causal_path(_event_id_for_fact(cause), _event_id_for_fact(effect), causal_links)
        endpoints_are_canonical = (
            cause["modality"] == "canonical" and effect["modality"] == "canonical"
        )
        if causal_path is not None and endpoints_are_canonical:
            modality = "canonical"
            belief_ids: list[str] = []
            text = "The registered causal record connects " + _fact_text(cause) + " to " + _fact_text(effect) + "."
        else:
            supporting_beliefs = _beliefs_for_causal_pair(
                cause, effect, audience_beliefs
            )
            if not supporting_beliefs:
                raise EventJournalError(
                    "rumor causal claim lacks AudienceBelief provenance",
                    (
                        {
                            "path": "$.fact_graph.audience_beliefs",
                            "code": "rumor_belief_provenance_required",
                            "message": "no causes belief directionally covers the bound facts",
                        },
                    ),
                )
            belief_ids = [str(belief["belief_id"]) for belief in supporting_beliefs]
            modality = (
                "rumor"
                if any(belief["modality"] == "believed" for belief in supporting_beliefs)
                else "disputed"
            )
            causal_path = []
            text = (
                "A recorded audience belief attributes "
                + _fact_text(cause)
                + " as a cause of "
                + _fact_text(effect)
                + "; the journal establishes no authoritative causal path."
            )
        claims.append(
            {
                "claim_id": _claim_id(pattern["id"], "causal_attribution", all_fact_ids, len(claims)),
                "kind": "causal_attribution",
                "text": text,
                "modality": modality,
                "fact_ids": all_fact_ids,
                "causal_link_ids": causal_path,
                "belief_ids": belief_ids,
                "cause_fact_ids": cause_ids,
                "effect_fact_ids": effect_ids,
                "relation": "causes",
            }
        )
    if pattern["outcome"] == "unfinished_story":
        facts = _unique_bound_facts(bindings)
        fact_ids = [str(fact["fact_id"]) for fact in facts]
        claims.append(
            {
                "claim_id": _claim_id(pattern["id"], "record_gap", fact_ids, len(claims)),
                "kind": "record_gap",
                "text": "The available journal does not establish what followed the recorded departure.",
                "modality": "unknown",
                "fact_ids": fact_ids,
                "causal_link_ids": [],
                "belief_ids": [],
                "cause_fact_ids": [],
                "effect_fact_ids": [],
                "relation": None,
            }
        )
    return claims


def _chronicle_claims(
    facts: Sequence[Mapping[str, Any]],
    pattern_id: str,
    audience_beliefs: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    claims: list[dict[str, Any]] = []
    for fact in facts:
        fact_ids = [str(fact["fact_id"])]
        claims.append(
            {
                "claim_id": _claim_id(pattern_id, "event_fact", fact_ids, len(claims)),
                "kind": "event_fact",
                "text": _fact_text(fact),
                "modality": fact["modality"],
                "fact_ids": fact_ids,
                "causal_link_ids": [],
                "belief_ids": _belief_ids_for_fact(fact, audience_beliefs),
                "cause_fact_ids": [],
                "effect_fact_ids": [],
                "relation": None,
            }
        )
    return claims


def _render_slots(
    facts: Sequence[Mapping[str, Any]], claims: Sequence[Mapping[str, Any]]
) -> dict[str, str]:
    actors = sorted({actor for fact in facts for actor in fact["actor_ids"]})
    locations = sorted({str(fact["location_id"]) for fact in facts if fact["location_id"] is not None})
    subject = ", ".join(actors) if actors else "the unnamed participants"
    location = ", ".join(locations) if locations else "an unrecorded place"
    summary = " ".join(str(claim["text"]) for claim in claims)
    if not summary:
        summary = "No authoritative events are available."
    return {"subject": subject, "location": location, "event_summary": summary}


def _choose_template(
    pack: Mapping[str, Any], allowed_media: Sequence[str], chooser: _SeedChooser
) -> tuple[Mapping[str, Any], str]:
    medium = chooser.choose("medium", sorted(allowed_media))
    candidates = sorted(
        [template for template in pack["templates"] if template["medium"] == medium],
        key=lambda item: (item["id"], item["version"]),
    )
    template = chooser.choose("template:" + medium, candidates)
    variant = chooser.choose("wording:" + template["id"], template["text_variants"])
    return template, variant


def _pattern_ref(pattern: Mapping[str, Any], pack: Mapping[str, Any]) -> dict[str, str]:
    return {
        "id": str(pattern["id"]),
        "version": str(pattern["version"]),
        "pack_id": str(pack["pack_id"]),
        "pack_version": str(pack["version"]),
    }


def _proposal_for_pattern(
    pattern: Mapping[str, Any],
    bindings: Mapping[str, Mapping[str, Any]],
    graph: Mapping[str, Any],
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    spec = pattern.get("proposal")
    if spec is None:
        return None, []
    actor_fact = bindings[spec["actor_role"]]
    actor_ids = sorted(actor_fact["actor_ids"])
    source_fact_ids = sorted({str(fact["fact_id"]) for fact in bindings.values()})
    max_cycle = max((int(fact["cycle"]) for fact in graph["facts"]), default=0)
    rejection_codes: list[str] = []
    actor_state_by_id = {state["actor_id"]: state for state in graph["actor_states"]}
    dead_actors = [actor_id for actor_id in actor_ids if actor_state_by_id.get(actor_id, {}).get("state") == "dead"]
    death_fact_ids = sorted(
        {
            fact_id
            for actor_id in dead_actors
            for fact_id in actor_state_by_id[actor_id].get("source_fact_ids", [])
        }
    )
    source_fact_ids = sorted(set(source_fact_ids) | set(death_fact_ids))
    proposal_id = "proposal:" + sha256(
        [pattern["id"], pattern["version"], source_fact_ids, actor_ids, max_cycle + 1]
    )[:24]
    rejections: list[dict[str, Any]] = []
    if spec["requires_actor_action"] and dead_actors:
        rejection_codes.append("dead_actor_backfill_rejected")
        rejections.append(
            {
                "code": "dead_actor_backfill_rejected",
                "proposal_id": proposal_id,
                "actor_ids": dead_actors,
                "source_fact_ids": death_fact_ids,
                "message": "A future proposal may not make a recorded-dead actor move or complete an action.",
            }
        )
    if spec["requires_actor_action"] and not actor_ids:
        rejection_codes.append("missing_actor_binding")
        rejections.append(
            {
                "code": "missing_actor_binding",
                "proposal_id": proposal_id,
                "actor_ids": [],
                "source_fact_ids": source_fact_ids,
                "message": "An actor-action proposal requires an actor bound by authoritative facts.",
            }
        )
    proposal = {
        "proposal_id": proposal_id,
        "proposal_type": spec["proposal_type"],
        "temporal_scope": "future_only",
        "status": "rejected" if rejection_codes else "pending_simulation_validation",
        "canonical": False,
        "pattern_ref": {"id": pattern["id"], "version": pattern["version"]},
        "source_fact_ids": source_fact_ids,
        "actor_ids": actor_ids,
        "not_before": {"cycle": max_cycle + 1, "tick": 0},
        "requires_simulation_validation": True,
        "constraints": [
            "future_only",
            "event_journal_read_only",
            "no_past_canonical_fact",
            "no_actor_state_override",
        ],
        "rejection_codes": rejection_codes,
    }
    validate_instance(proposal, "backfill_proposal.schema.json")
    return proposal, rejections


def generate(
    event_log: Any,
    pattern_pack: Any = None,
    seed: int | str = 0,
    node_budget: int = 128,
    *,
    ruleset: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate one reproducible StoryArtifact without mutating the journal.

    Search is bounded by *node_budget*.  If no pattern has a legal binding, the
    function emits a factual chronicle; if an unfinished pattern cannot legally
    schedule a future opportunity, it remains unfinished and returns a
    structured rejected proposal.  No proposal is inserted into EventJournal.
    """

    if isinstance(node_budget, bool) or not isinstance(node_budget, int) or node_budget < 1:
        raise SearchBudgetError("node_budget must be a positive integer")
    pack = _coerce_pack(pattern_pack)
    active_ruleset = copy.deepcopy(dict(ruleset)) if ruleset is not None else copy.deepcopy(pack["ruleset"])

    journal_before = canonical_json_bytes(event_log)
    event_log_hash = sha256(journal_before)
    # Validation/normalization happens on a deep copy.  This call also gives a
    # clear EventJournal error before the planner runs.
    normalise_event_journal(event_log)
    graph = build_fact_graph(event_log, active_ruleset)
    facts: Sequence[Mapping[str, Any]] = graph["facts"]
    causal_links: Sequence[Mapping[str, Any]] = graph["causal_links"]
    audience_beliefs: Sequence[Mapping[str, Any]] = graph["audience_beliefs"]
    pattern, raw_bindings, search = _search(
        pack["patterns"], facts, causal_links, audience_beliefs, node_budget
    )

    if pattern is None:
        pattern = next(
            fallback
            for fallback in pack["fallback_patterns"]
            if fallback["id"] == "factual_chronicle"
        )
        raw_bindings = {}
        claims = _chronicle_claims(facts, pattern["id"], audience_beliefs)
        bound_facts = list(facts)
    else:
        claims = _claims_for_pattern(
            pattern, raw_bindings, causal_links, audience_beliefs
        )
        bound_facts = _unique_bound_facts(raw_bindings)

    fact_bindings: dict[str, list[str]]
    if pattern["id"] == "factual_chronicle":
        fact_bindings = {"chronicle": [str(fact["fact_id"]) for fact in facts]} if facts else {}
    else:
        fact_bindings = {
            role: [str(fact["fact_id"])] for role, fact in sorted(raw_bindings.items())
        }

    proposal, rejections = _proposal_for_pattern(pattern, raw_bindings, graph)
    cited_ids = {fact_id for claim in claims for fact_id in claim["fact_ids"]}
    evidence_ids = {
        fact_id
        for rejection in rejections
        for fact_id in rejection.get("source_fact_ids", [])
        if fact_id not in cited_ids
    }
    fact_index = {str(fact["fact_id"]): fact for fact in facts}
    for fact_id in sorted(evidence_ids, key=lambda item: _fact_order(fact_index[item])):
        fact = fact_index[fact_id]
        claims.append(
            {
                "claim_id": _claim_id(pattern["id"], "event_fact", [fact_id], len(claims)),
                "kind": "event_fact",
                "text": _fact_text(fact),
                "modality": fact["modality"],
                "fact_ids": [fact_id],
                "causal_link_ids": [],
                "belief_ids": _belief_ids_for_fact(fact, audience_beliefs),
                "cause_fact_ids": [],
                "effect_fact_ids": [],
                "relation": None,
            }
        )
        bound_facts.append(fact)
    bound_facts = sorted({str(fact["fact_id"]): fact for fact in bound_facts}.values(), key=_fact_order)

    chooser = _SeedChooser(seed)
    template, variant = _choose_template(pack, pattern["allowed_media"], chooser)
    slots = _render_slots(bound_facts, claims)
    text = variant.format(**slots)
    seed_trace = chooser.trace()
    pattern_ref = _pattern_ref(pattern, pack)
    template_ref = {"id": template["id"], "version": template["version"]}
    ruleset_hash = sha256(active_ruleset)
    artifact_identity = {
        "event_log_hash": event_log_hash,
        "pattern_ref": pattern_ref,
        "fact_bindings": fact_bindings,
        "template_ref": template_ref,
        "medium": template["medium"],
        "seed_trace": seed_trace,
    }
    artifact = {
        "artifact_id": "artifact:" + sha256(artifact_identity)[:24],
        "outcome": pattern["outcome"],
        "pattern_ref": pattern_ref,
        "fact_bindings": fact_bindings,
        "claims": claims,
        "template_ref": template_ref,
        "medium": template["medium"],
        "title": PATTERN_TITLES[pattern["id"]],
        "text": text,
        "seed_trace": seed_trace,
        "ruleset_hash": ruleset_hash,
        "event_log_hash": event_log_hash,
    }
    validate_instance(artifact, "story_artifact.schema.json")

    journal_after = canonical_json_bytes(event_log)
    journal_hash_after = sha256(journal_after)
    if journal_before != journal_after:
        raise EventJournalError(
            "planner mutated EventJournal",
            (
                {
                    "path": "$",
                    "code": "event_journal_mutation_forbidden",
                    "message": "canonical journal bytes changed during planning",
                },
            ),
        )
    result = {
        "schema_version": "1.0.0",
        "outcome": artifact["outcome"],
        "pattern_ref": pattern_ref,
        "fact_bindings": fact_bindings,
        "claims": claims,
        "template_ref": template_ref,
        "media": template["medium"],
        "seed_trace": seed_trace,
        "ruleset_hash": ruleset_hash,
        "event_log_hash": event_log_hash,
        "journal_hash_after": journal_hash_after,
        "artifact": artifact,
        "fact_graph": graph,
        "proposal": proposal,
        "rejections": rejections,
        "search": search,
        "nodes_expanded": search["nodes_expanded"],
        "node_budget": search["node_budget"],
        "termination": search["termination"],
    }
    validate_generation_result(result)
    return result
