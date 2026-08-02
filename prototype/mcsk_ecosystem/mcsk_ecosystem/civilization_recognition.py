"""Read-only recognition of bounded civilization interaction patterns.

The recognizer is deliberately downstream from generation.  It accepts only
journal-shaped values and an optional materialised state snapshot, copies both
before inspection, and verifies that the supplied inputs have not changed.
Its conclusions never authorize access, mutate a selector, or assert a shared
social truth.  Private events may contribute to an aggregate conclusion, but
the result exposes their identifiers rather than copying private payloads.
"""

from __future__ import annotations

from collections import defaultdict, deque
from copy import deepcopy
from typing import Any, Mapping, Sequence

from .canonical import sha256_json
from .errors import ContractViolation
from .journal import EventJournal
from .state import StateReducer


RECOGNITION_SCHEMA_VERSION = "mcsk-civilization-recognition-v1"

CATEGORY_KEYS = (
    "contested_control_practice",
    "practice_transmission",
    "dissent_distribution",
    "exclusion_trajectory",
    "stable_cooperation_boundary",
)

_DEFAULT_LABELS = {
    "contested_control_practice": "Repeated contested-control practice",
    "practice_transmission": "Practice transmission through individual memory",
    "dissent_distribution": "Observed private stance distribution",
    "exclusion_trajectory": "Repeated concrete exclusion trajectory",
    "stable_cooperation_boundary": "Stable recorded cooperation boundary",
}

_OBJECT_CUES = frozenset(
    {
        "object_access",
        "object_return",
        "object_response",
        "container_access",
        "object_lock",
        "object_unlock",
        "body_block",
        "body_unblock",
    }
)
_SPACE_CUES = frozenset({"space_entry", "space_exit", "signal_response"})
_PHYSICAL_EFFECT_KINDS = frozenset(
    {
        "object_relocated",
        "object_state_changed",
        "actor_space_changed",
        "body_block_changed",
        "signal_emitted",
        "resource_transferred",
        "actor_moved",
    }
)
_PHYSICAL_REJECTION_REASONS = frozenset(
    {
        "body-blocked",
        "portal-body-blocked",
        "portal-physically-locked",
        "portal-physically-closed",
        "object-physically-locked",
        "container-locked",
        "container-closed",
    }
)
_COOPERATION_SIGNAL_DOMAINS = frozenset(
    {
        "entry_response",
        "concrete_response",
        "concrete_object_response",
        "practice_expression",
        "observed_signal_copy",
        "care",
        "support",
        "provision",
        "exchange",
    }
)

_REQUIRED_EVENT_FIELDS = frozenset(
    {
        "event_id",
        "sequence",
        "tick",
        "kind",
        "actor_id",
        "scope",
        "owner_actor_id",
        "location_id",
        "parent_event_ids",
        "payload",
    }
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _event_source(
    events: Any,
    *,
    cycle_ticks: int | None = None,
) -> tuple[list[dict[str, Any]], str, Any]:
    """Return a validated private working copy and a current-view callback."""

    source_cycle_ticks = getattr(events, "cycle_ticks", None)
    if hasattr(events, "export") and callable(events.export):
        getter = events.export
        supplied = getter()
    elif isinstance(events, Mapping):
        _require(isinstance(events.get("events"), (list, tuple)), "event mapping must contain an events array")
        source_cycle_ticks = events.get("cycle_ticks", source_cycle_ticks)
        getter = lambda: events["events"]
        supplied = getter()
    elif isinstance(events, (list, tuple)):
        getter = lambda: events
        supplied = events
    else:
        supplied = list(events)
        getter = lambda: supplied
    replay_cycle_ticks = cycle_ticks if cycle_ticks is not None else source_cycle_ticks
    if replay_cycle_ticks is None:
        replay_cycle_ticks = 100
    _require(
        isinstance(replay_cycle_ticks, int)
        and not isinstance(replay_cycle_ticks, bool)
        and replay_cycle_ticks > 0,
        "recognition replay cycle_ticks must be a positive integer",
    )
    before_hash = sha256_json(supplied)
    working = deepcopy(list(supplied))
    # Recognition accepts no merely journal-shaped input.  Rebuilding both the
    # hash/causal journal and its materialised physical/private state prevents a
    # forged but superficially well-formed array from becoming evidence.
    replayed = EventJournal.replay(working, cycle_ticks=replay_cycle_ticks)
    StateReducer.replay(replayed.export())
    working = replayed.export()
    _validate_events(working)
    return working, before_hash, getter


def _state_source(state: Any) -> tuple[dict[str, Any] | None, str | None, Any]:
    if state is None:
        return None, None, lambda: None
    if hasattr(state, "snapshot") and callable(state.snapshot):
        getter = state.snapshot
        supplied = getter()
    elif isinstance(state, Mapping):
        getter = lambda: state
        supplied = state
    else:
        raise ContractViolation("state must be a mapping or expose snapshot()")
    before_hash = sha256_json(supplied)
    return deepcopy(dict(supplied)), before_hash, getter


def _validate_events(events: Sequence[Mapping[str, Any]]) -> None:
    _require(bool(events), "civilization recognition requires a non-empty journal")
    ordered = sorted(events, key=lambda event: event.get("sequence", -1))
    seen: set[str] = set()
    previous_sequence = -1
    for event in ordered:
        _require(isinstance(event, Mapping) and _REQUIRED_EVENT_FIELDS.issubset(event), "event lacks recognition fields")
        event_id = event["event_id"]
        _require(isinstance(event_id, str) and event_id and event_id not in seen, "event ID is invalid or duplicate")
        sequence = event["sequence"]
        tick = event["tick"]
        _require(isinstance(sequence, int) and not isinstance(sequence, bool), "event sequence must be an integer")
        _require(sequence > previous_sequence, "event sequences must be strictly increasing")
        _require(isinstance(tick, int) and not isinstance(tick, bool) and tick >= 0, "event tick is invalid")
        _require(isinstance(event["payload"], Mapping), "event payload must be an object")
        _require(isinstance(event["parent_event_ids"], list), "event parents must be an array")
        seen.add(event_id)
        previous_sequence = sequence
    _require(ordered[0]["kind"] == "world_initialized", "journal must begin with world_initialized")
    by_id = {event["event_id"]: event for event in ordered}
    for event in ordered:
        for parent_id in event["parent_event_ids"]:
            parent = by_id.get(parent_id)
            _require(parent is not None, f"recognition event has missing parent: {parent_id}")
            _require(parent["sequence"] < event["sequence"], f"recognition event has non-prior parent: {parent_id}")
            _require(parent["tick"] <= event["tick"], f"recognition event has future parent: {parent_id}")


def _finish_guard(before_hash: str | None, getter: Any, label: str) -> str | None:
    if before_hash is None:
        return None
    after_hash = sha256_json(getter())
    if after_hash != before_hash:
        raise ContractViolation(f"{label} input changed while read-only recognition was running")
    return after_hash


def _graph(
    events: Sequence[Mapping[str, Any]],
) -> tuple[dict[str, Mapping[str, Any]], dict[str, list[Mapping[str, Any]]], dict[str, int]]:
    by_id = {event["event_id"]: event for event in events}
    children: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for event in events:
        for parent_id in event["parent_event_ids"]:
            children[parent_id].append(event)
    for entries in children.values():
        entries.sort(key=lambda event: event["sequence"])
    sequence_by_id = {event["event_id"]: event["sequence"] for event in events}
    return by_id, children, sequence_by_id


def _ordered_evidence(
    event_ids: Sequence[str] | set[str],
    sequence_by_id: Mapping[str, int],
) -> list[str]:
    return sorted(
        {event_id for event_id in event_ids if event_id in sequence_by_id},
        key=lambda event_id: (sequence_by_id[event_id], event_id),
    )


def _world_ancestry(
    event: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]
) -> set[str]:
    """Return only public world facts behind a private conclusion input."""

    result: set[str] = set()
    pending = list(event["parent_event_ids"])
    seen: set[str] = set()
    while pending:
        event_id = pending.pop()
        if event_id in seen or event_id not in by_id:
            continue
        seen.add(event_id)
        parent = by_id[event_id]
        if parent["scope"] == "world":
            result.add(event_id)
        pending.extend(parent["parent_event_ids"])
    return result


def _direct_child(
    children: Mapping[str, Sequence[Mapping[str, Any]]],
    event_id: str,
    kind: str,
) -> Mapping[str, Any] | None:
    return next((event for event in children.get(event_id, ()) if event["kind"] == kind), None)


def _prepared_parent(
    candidate_event: Mapping[str, Any],
    by_id: Mapping[str, Mapping[str, Any]],
) -> Mapping[str, Any] | None:
    return next(
        (
            by_id[parent_id]
            for parent_id in candidate_event["parent_event_ids"]
            if by_id[parent_id]["kind"] == "action_prepared"
        ),
        None,
    )


def _normalise_target(target: Mapping[str, Any] | None) -> str | None:
    if not isinstance(target, Mapping):
        return None
    kind = target.get("kind")
    target_id = target.get("id", target.get("target_id"))
    if not isinstance(target_id, str) or not target_id:
        return None
    if kind in _OBJECT_CUES or kind == "object":
        return target_id if target_id.startswith("object:") else f"object:{target_id}"
    if kind in _SPACE_CUES or kind == "space":
        return target_id if target_id.startswith("space:") else f"space:{target_id}"
    return f"{kind}:{target_id}" if isinstance(kind, str) and kind else None


def _decision_chains(
    events: Sequence[Mapping[str, Any]],
    by_id: Mapping[str, Mapping[str, Any]],
    children: Mapping[str, Sequence[Mapping[str, Any]]],
) -> list[dict[str, Any]]:
    chains: list[dict[str, Any]] = []
    for candidate in events:
        if candidate["kind"] != "candidates_generated":
            continue
        prepared = _prepared_parent(candidate, by_id)
        selection = _direct_child(children, candidate["event_id"], "candidate_selected")
        attempt = None if selection is None else _direct_child(children, selection["event_id"], "action_attempted")
        settlement = None if attempt is None else _direct_child(children, attempt["event_id"], "action_settled")
        effects = [] if settlement is None else [
            event
            for event in children.get(settlement["event_id"], ())
            if event["kind"] in _PHYSICAL_EFFECT_KINDS
        ]
        evidence = [candidate["event_id"]]
        for event in (prepared, selection, attempt, settlement):
            if event is not None:
                evidence.append(event["event_id"])
        evidence.extend(event["event_id"] for event in effects)
        chains.append(
            {
                "actor_id": candidate["actor_id"],
                "tick": candidate["tick"],
                "candidate": candidate,
                "prepared": prepared,
                "selection": selection,
                "attempt": attempt,
                "settlement": settlement,
                "effects": effects,
                "target_ref": None if prepared is None else _normalise_target(prepared["payload"].get("target")),
                "evidence_event_ids": evidence,
                "complete": selection is not None and attempt is not None and settlement is not None,
            }
        )
    return chains


def _conclusion(
    *,
    category: str,
    label: str,
    scope_ref: str,
    status: str,
    evidence_event_ids: Sequence[str],
    threshold: Mapping[str, Any],
    observed: Mapping[str, Any],
    inconclusive_reason: str | None,
    findings: Mapping[str, Any],
    ordinal: int,
) -> dict[str, Any]:
    _require(status in {"RECOGNIZED", "INCONCLUSIVE"}, "recognition conclusion status is invalid")
    return {
        "conclusion_id": f"{category}:{ordinal:03d}",
        "category": category,
        "label": label,
        "scope_ref": scope_ref,
        "status": status,
        "verdict": "PASS" if status == "RECOGNIZED" else "INCONCLUSIVE",
        "evidence_event_ids": list(evidence_event_ids),
        "threshold": deepcopy(dict(threshold)),
        "observed": deepcopy(dict(observed)),
        "inconclusive_reason": inconclusive_reason,
        "findings": deepcopy(dict(findings)),
        "non_authorizing": True,
        "epistemic_boundary": (
            "This is a retrospective pattern conclusion over recorded events. It grants no access, "
            "does not identify a legitimate controller, and cannot affect any actor choice or settlement."
        ),
    }


def _portal_aliases(events: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    aliases: dict[str, str] = {}
    root_spaces = events[0]["payload"].get("spaces", [])
    for space in root_spaces if isinstance(root_spaces, list) else []:
        if isinstance(space, Mapping) and isinstance(space.get("portal_object_id"), str):
            aliases[space["portal_object_id"]] = str(space.get("space_id"))
    for event in events:
        if event["kind"] != "physical_space_seeded":
            continue
        space = event["payload"].get("space")
        if isinstance(space, Mapping) and isinstance(space.get("portal_object_id"), str):
            aliases[space["portal_object_id"]] = str(space.get("space_id"))
    return aliases


def _property_conclusions(
    events: Sequence[Mapping[str, Any]],
    chains: Sequence[Mapping[str, Any]],
    by_id: Mapping[str, Mapping[str, Any]],
    sequence_by_id: Mapping[str, int],
    label: str,
) -> list[dict[str, Any]]:
    latest_claims: dict[tuple[str, str], Mapping[str, Any]] = {}
    for event in events:
        if event["kind"] == "claim_version_recorded":
            target_ref = _normalise_target(event["payload"].get("target"))
            if target_ref is not None:
                latest_claims[(target_ref, event["actor_id"])] = event
    claims: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for (target_ref, _actor_id), event in latest_claims.items():
        claims[target_ref].append(event)
    threshold = {
        "minimum_distinct_claim_actor_count": 2,
        "minimum_distinct_current_claim_count": 2,
        "minimum_completed_physical_interaction_count": 2,
        "minimum_total_actor_count": 2,
    }
    conclusions: list[dict[str, Any]] = []
    for ordinal, target_ref in enumerate(sorted(claims), start=1):
        target_claims = claims[target_ref]
        claim_actors = {event["actor_id"] for event in target_claims}
        if len(claim_actors) < 2:
            continue
        related = [
            chain
            for chain in chains
            if chain["target_ref"] == target_ref
            and chain["settlement"] is not None
            and chain["settlement"]["payload"].get("status") == "COMPLETED"
            and bool(chain["effects"])
        ]
        interaction_actors = {chain["actor_id"] for chain in related}
        claim_commitments = {
            sha256_json(event["payload"].get("claim", {})) for event in target_claims
        }
        evidence: set[str] = set()
        for event in target_claims:
            evidence.update(_world_ancestry(event, by_id))
        for chain in related:
            evidence.update(
                event_id
                for event_id in chain["evidence_event_ids"]
                if by_id[event_id]["scope"] == "world"
            )
        observed = {
            "distinct_claim_actor_count": len(claim_actors),
            "distinct_current_claim_count": len(claim_commitments),
            "completed_physical_interaction_count": len(related),
            "total_actor_count": len(claim_actors.union(interaction_actors)),
        }
        recognized = (
            observed["distinct_claim_actor_count"] >= threshold["minimum_distinct_claim_actor_count"]
            and observed["distinct_current_claim_count"]
            >= threshold["minimum_distinct_current_claim_count"]
            and observed["completed_physical_interaction_count"]
            >= threshold["minimum_completed_physical_interaction_count"]
            and observed["total_actor_count"] >= threshold["minimum_total_actor_count"]
        )
        reason = None if recognized else (
            "Recorded claims and physical interactions do not yet meet the repeated multi-actor threshold."
        )
        conclusions.append(
            _conclusion(
                category="contested_control_practice",
                label=label,
                scope_ref=target_ref,
                status="RECOGNIZED" if recognized else "INCONCLUSIVE",
                evidence_event_ids=_ordered_evidence(evidence, sequence_by_id),
                threshold=threshold,
                observed=observed,
                inconclusive_reason=reason,
                findings={
                    "description": "Repeated actor-local claims accompanied by recorded physical handling or response.",
                    "current_claims_differ": len(claim_commitments) >= 2,
                    "private_claim_payloads_withheld": True,
                    "private_chain_commitment_sha256": sha256_json(
                        sorted(event["event_id"] for event in target_claims)
                    ),
                },
                ordinal=ordinal,
            )
        )
    if not conclusions:
        conclusions.append(
            _conclusion(
                category="contested_control_practice",
                label=label,
                scope_ref="global",
                status="INCONCLUSIVE",
                evidence_event_ids=[],
                threshold=threshold,
                observed={
                    "distinct_claim_actor_count": 0,
                    "distinct_current_claim_count": 0,
                    "completed_physical_interaction_count": 0,
                    "total_actor_count": 0,
                },
                inconclusive_reason="No actor-local claim versions were recorded for a physical object or space.",
                findings={"description": "No contested-control pattern can be inferred."},
                ordinal=1,
            )
        )
    return conclusions


def _memory_source_evidence(
    memory: Mapping[str, Any],
    by_id: Mapping[str, Mapping[str, Any]],
) -> tuple[list[str], Mapping[str, Any] | None, Mapping[str, Any] | None]:
    interpretation = next(
        (
            by_id[parent_id]
            for parent_id in memory["parent_event_ids"]
            if by_id[parent_id]["kind"] == "interpretation_formed"
        ),
        None,
    )
    observation = None
    evidence: list[str] = []
    if interpretation is not None:
        evidence.append(interpretation["event_id"])
        observation_id = interpretation["payload"].get("observation_event_id")
        candidate = by_id.get(observation_id)
        if candidate is not None and candidate["kind"] == "observation_recorded":
            observation = candidate
            evidence.append(candidate["event_id"])
            evidence.extend(candidate["payload"].get("observed_event_ids", []))
    return evidence, interpretation, observation


def _transmission_conclusions(
    events: Sequence[Mapping[str, Any]],
    chains: Sequence[Mapping[str, Any]],
    by_id: Mapping[str, Mapping[str, Any]],
    sequence_by_id: Mapping[str, int],
    label: str,
) -> list[dict[str, Any]]:
    memories: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for event in events:
        if event["kind"] not in {"practice_memory_recorded", "practice_memory_revised"}:
            continue
        fragment = event["payload"].get("fragment", {})
        source_ref = fragment.get("source_ref")
        if isinstance(source_ref, str) and source_ref:
            memories[source_ref].append(event)
    threshold = {
        "minimum_retained_or_revised_memory_count": 1,
        "minimum_complete_memory_to_effect_chain_count": 1,
        "minimum_distinct_receiving_actor_count": 2,
    }
    conclusions: list[dict[str, Any]] = []
    for ordinal, source_ref in enumerate(sorted(memories), start=1):
        source_memories = memories[source_ref]
        receiving_actors = {event["actor_id"] for event in source_memories}
        if len(receiving_actors) < threshold["minimum_distinct_receiving_actor_count"]:
            continue
        memory_ids = {event["event_id"] for event in source_memories}
        activated_chains = [
            chain
            for chain in chains
            if memory_ids.intersection(chain["candidate"]["payload"].get("activated_memory_event_ids", []))
        ]
        def selected_memory_contribution(chain: Mapping[str, Any]) -> bool:
            selection = chain.get("selection")
            if selection is None:
                return False
            signature = selection["payload"].get("candidate", {}).get("signature")
            contributions = chain["candidate"]["payload"].get(
                "memory_candidate_contributions", {}
            )
            return any(
                signature in contributions.get(memory_event_id, [])
                for memory_event_id in memory_ids.intersection(
                    chain["candidate"]["payload"].get("activated_memory_event_ids", [])
                )
            )
        complete = [
            chain
            for chain in activated_chains
            if chain["complete"]
            and selected_memory_contribution(chain)
            and chain["settlement"]["payload"].get("status") == "COMPLETED"
            and bool(chain["effects"])
        ]
        evidence: set[str] = set()
        variants: set[str] = set()
        revision_count = 0
        for memory in source_memories:
            source_evidence, _, _ = _memory_source_evidence(memory, by_id)
            evidence.update(
                event_id for event_id in source_evidence if by_id[event_id]["scope"] == "world"
            )
            fragment = memory["payload"].get("fragment", {})
            variant = fragment.get("interpretation_variant")
            if isinstance(variant, str):
                variants.add(variant)
            revision_count += int(memory["kind"] == "practice_memory_revised")
        for chain in activated_chains:
            evidence.update(
                event_id
                for event_id in chain["evidence_event_ids"]
                if by_id[event_id]["scope"] == "world"
            )
        observed = {
            "retained_or_revised_memory_count": len(source_memories),
            "complete_memory_to_effect_chain_count": len(complete),
            "distinct_receiving_actor_count": len(receiving_actors),
            "revision_count": revision_count,
        }
        recognized = (
            observed["retained_or_revised_memory_count"]
            >= threshold["minimum_retained_or_revised_memory_count"]
            and observed["complete_memory_to_effect_chain_count"]
            >= threshold["minimum_complete_memory_to_effect_chain_count"]
            and observed["distinct_receiving_actor_count"]
            >= threshold["minimum_distinct_receiving_actor_count"]
        )
        conclusions.append(
            _conclusion(
                category="practice_transmission",
                label=label,
                scope_ref=source_ref,
                status="RECOGNIZED" if recognized else "INCONCLUSIVE",
                evidence_event_ids=_ordered_evidence(evidence, sequence_by_id),
                threshold=threshold,
                observed=observed,
                inconclusive_reason=None if recognized else (
                    "A source was retained, but no complete memory-activated selection, settlement, and physical effect was recorded."
                ),
                findings={
                    "private_interpretation_details_withheld": True,
                    "observed_interpretation_variant_count": len(variants),
                    "private_chain_commitment_sha256": sha256_json(sorted(memory_ids)),
                    "description": "Source contact contributed an ordinary candidate through actor-private memory.",
                },
                ordinal=ordinal,
            )
        )
    if not conclusions:
        conclusions.append(
            _conclusion(
                category="practice_transmission",
                label=label,
                scope_ref="global",
                status="INCONCLUSIVE",
                evidence_event_ids=[],
                threshold=threshold,
                observed={
                    "retained_or_revised_memory_count": 0,
                    "complete_memory_to_effect_chain_count": 0,
                    "distinct_receiving_actor_count": 0,
                    "revision_count": 0,
                },
                inconclusive_reason="No actor-private practice memory was recorded.",
                findings={"description": "No transmission pattern can be inferred."},
                ordinal=1,
            )
        )
    return conclusions


def _dissent_conclusions(
    events: Sequence[Mapping[str, Any]],
    by_id: Mapping[str, Mapping[str, Any]],
    sequence_by_id: Mapping[str, int],
    label: str,
) -> list[dict[str, Any]]:
    latest: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    prepared_stance = {
        "follow": "support",
        "comply": "support",
        "accommodate": "support",
        "oppose": "oppose",
        "violate": "instrumental",
    }
    for event in events:
        if event["kind"] == "stance_recorded":
            target_ref = _normalise_target(event["payload"].get("target"))
            if target_ref is not None:
                latest[(target_ref, event["actor_id"], "recorded-stance")] = event
        elif event["kind"] == "action_prepared":
            target = event["payload"].get("target")
            target_ref = _normalise_target(target)
            mode = event["payload"].get("operation", {}).get("prepared_mode")
            if (
                target_ref is None
                or not isinstance(target, Mapping)
                or target.get("kind") not in {"space_entry", "signal_response"}
                or mode not in prepared_stance
            ):
                continue
            derived = deepcopy(dict(event))
            memory_parent_id = next(
                (
                    parent_id
                    for parent_id in event["parent_event_ids"]
                    if by_id[parent_id]["kind"]
                    in {"practice_memory_recorded", "practice_memory_revised"}
                ),
                None,
            )
            derived["payload"]["stance"] = prepared_stance[str(mode)]
            derived["payload"]["source_memory_event_id"] = memory_parent_id
            latest[
                (target_ref, event["actor_id"], f"prepared-{prepared_stance[str(mode)]}")
            ] = derived
    grouped: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for (target_ref, _actor_id, _basis), event in latest.items():
        grouped[target_ref].append(event)
    threshold = {
        "minimum_distinct_actor_count": 3,
        "minimum_distinct_stance_count": 2,
        "requires_recorded_opposition": True,
    }
    conclusions: list[dict[str, Any]] = []
    for ordinal, target_ref in enumerate(sorted(grouped), start=1):
        entries = grouped[target_ref]
        distribution: dict[str, int] = defaultdict(int)
        for event in entries:
            distribution[str(event["payload"].get("stance", "unknown"))] += 1
        actors = {event["actor_id"] for event in entries}
        if len(actors) < 2:
            continue
        aggregation_allowed = len(actors) >= threshold["minimum_distinct_actor_count"]
        observed = {
            "distinct_actor_count": len(actors),
            "distinct_stance_count": len(distribution) if aggregation_allowed else None,
            "recorded_opposition_count": distribution.get("oppose", 0) if aggregation_allowed else None,
            "informed_stance_count": (
                sum(
                    isinstance(event["payload"].get("source_memory_event_id"), str)
                    for event in entries
                )
                if aggregation_allowed
                else None
            ),
        }
        recognized = (
            aggregation_allowed
            and len(distribution) >= threshold["minimum_distinct_stance_count"]
            and distribution.get("oppose", 0) > 0
        )
        evidence: set[str] = set()
        for event in entries:
            evidence.update(_world_ancestry(event, by_id))
        conclusions.append(
            _conclusion(
                category="dissent_distribution",
                label=label,
                scope_ref=target_ref,
                status="RECOGNIZED" if recognized else "INCONCLUSIVE",
                evidence_event_ids=_ordered_evidence(evidence, sequence_by_id),
                threshold=threshold,
                observed=observed,
                inconclusive_reason=None if recognized else (
                    "The record does not yet contain multi-actor private stance or prepared-action variation including explicit opposition."
                ),
                findings={
                    "aggregate_stance_counts": (
                        {key: distribution[key] for key in sorted(distribution)}
                        if aggregation_allowed
                        else {}
                    ),
                    "private_aggregation_minimum_actor_count": 3,
                    "aggregate_stance_counts_withheld": not aggregation_allowed,
                    "individual_private_versions_withheld": True,
                    "private_chain_commitment_sha256": sha256_json(
                        sorted(event["event_id"] for event in entries)
                    ),
                },
                ordinal=ordinal,
            )
        )
    if not conclusions:
        conclusions.append(
            _conclusion(
                category="dissent_distribution",
                label=label,
                scope_ref="global",
                status="INCONCLUSIVE",
                evidence_event_ids=[],
                threshold=threshold,
                observed={
                    "distinct_actor_count": 0,
                    "distinct_stance_count": 0,
                    "recorded_opposition_count": 0,
                    "informed_stance_count": 0,
                },
                inconclusive_reason="No actor-private stances or relevant prepared actions were recorded.",
                findings={
                    "aggregate_stance_counts": {},
                    "private_aggregation_minimum_actor_count": 3,
                    "aggregate_stance_counts_withheld": True,
                    "individual_private_versions_withheld": True,
                },
                ordinal=1,
            )
        )
    return conclusions


def _effect_target_refs(
    event: Mapping[str, Any],
    portal_aliases: Mapping[str, str],
) -> set[str]:
    payload = event["payload"]
    refs: set[str] = set()
    if event["kind"] in {"object_relocated", "object_state_changed", "physical_object_seeded"}:
        object_id = payload.get("object_id")
        if event["kind"] == "physical_object_seeded" and isinstance(payload.get("object"), Mapping):
            object_id = payload["object"].get("object_id")
        if isinstance(object_id, str):
            refs.add(object_id if object_id.startswith("object:") else f"object:{object_id}")
            if object_id in portal_aliases:
                space_id = portal_aliases[object_id]
                refs.add(space_id if space_id.startswith("space:") else f"space:{space_id}")
    elif event["kind"] == "body_block_changed":
        target_id = payload.get("target_id")
        if isinstance(target_id, str):
            refs.add(target_id if target_id.startswith("object:") else f"object:{target_id}")
            if target_id in portal_aliases:
                space_id = portal_aliases[target_id]
                refs.add(space_id if space_id.startswith("space:") else f"space:{space_id}")
    elif event["kind"] in {"actor_space_changed", "physical_space_seeded"}:
        space_id = payload.get("to_space_id") or payload.get("from_space_id")
        if event["kind"] == "physical_space_seeded" and isinstance(payload.get("space"), Mapping):
            space_id = payload["space"].get("space_id")
        if isinstance(space_id, str):
            refs.add(space_id if space_id.startswith("space:") else f"space:{space_id}")
    return refs


def _object_constraint_refs_at(
    events: Sequence[Mapping[str, Any]],
    target_ref: str,
    *,
    before_sequence: int,
) -> list[str]:
    """Return target then containing objects as they existed before a denial."""

    if not target_ref.startswith("object:"):
        return [target_ref]
    locations: dict[str, Mapping[str, Any]] = {}
    root_objects = events[0]["payload"].get("objects", [])
    for item in root_objects if isinstance(root_objects, list) else []:
        if isinstance(item, Mapping) and isinstance(item.get("object_id"), str):
            location = item.get("location")
            if isinstance(location, Mapping):
                locations[item["object_id"]] = location
    for event in events[1:]:
        if event["sequence"] >= before_sequence:
            break
        if event["kind"] == "physical_object_seeded":
            item = event["payload"].get("object")
            if isinstance(item, Mapping) and isinstance(item.get("object_id"), str):
                location = item.get("location")
                if isinstance(location, Mapping):
                    locations[item["object_id"]] = location
        elif event["kind"] == "object_relocated":
            object_id = event["payload"].get("object_id")
            location = event["payload"].get("after_location")
            if isinstance(object_id, str) and isinstance(location, Mapping):
                locations[object_id] = location

    refs: list[str] = []
    current = target_ref
    seen: set[str] = set()
    while current.startswith("object:") and current not in seen:
        seen.add(current)
        refs.append(current)
        location = locations.get(current)
        if not isinstance(location, Mapping) or location.get("kind") != "inside_object":
            break
        container_id = location.get("id")
        if not isinstance(container_id, str):
            break
        current = container_id if container_id.startswith("object:") else f"object:{container_id}"
    return refs


def _exclusion_conclusions(
    events: Sequence[Mapping[str, Any]],
    chains: Sequence[Mapping[str, Any]],
    sequence_by_id: Mapping[str, int],
    label: str,
) -> list[dict[str, Any]]:
    aliases = _portal_aliases(events)
    event_by_id = {event["event_id"]: event for event in events}
    constraint_events: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for event in events:
        if event["kind"] == "body_block_changed":
            for ref in _effect_target_refs(event, aliases):
                constraint_events[ref].append(event)
        elif event["kind"] == "object_state_changed" and event["payload"].get("field") in {"locked", "open"}:
            for ref in _effect_target_refs(event, aliases):
                constraint_events[ref].append(event)

    def active_response(
        target_refs: Sequence[str],
        settlement: Mapping[str, Any],
        requester_actor_id: str,
    ) -> tuple[Mapping[str, Any], str] | None:
        reason = settlement["payload"].get("reason")
        for target_ref in target_refs:
            if reason in {"body-blocked", "portal-body-blocked"}:
                relevant = [
                    event
                    for event in constraint_events.get(target_ref, ())
                    if event["kind"] == "body_block_changed"
                ]
                active = lambda event: event["payload"].get("after_blocker_actor_id") is not None
            elif reason in {"portal-physically-locked", "object-physically-locked", "container-locked"}:
                relevant = [
                    event
                    for event in constraint_events.get(target_ref, ())
                    if event["kind"] == "object_state_changed"
                    and event["payload"].get("field") == "locked"
                ]
                active = lambda event: event["payload"].get("after") is True
            else:
                relevant = [
                    event
                    for event in constraint_events.get(target_ref, ())
                    if event["kind"] == "object_state_changed"
                    and event["payload"].get("field") == "open"
                ]
                active = lambda event: event["payload"].get("after") is False
            response = max(
                (event for event in relevant if event["sequence"] < settlement["sequence"]),
                key=lambda event: event["sequence"],
                default=None,
            )
            if (
                response is not None
                and active(response)
                and response["actor_id"] != requester_actor_id
            ):
                return response, target_ref
        return None

    episodes: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for chain in chains:
        settlement = chain["settlement"]
        target_ref = chain["target_ref"]
        if settlement is None or target_ref is None:
            continue
        if settlement["payload"].get("status") != "REJECTED":
            continue
        if settlement["payload"].get("reason") not in _PHYSICAL_REJECTION_REASONS:
            continue
        response_match = active_response(
            _object_constraint_refs_at(
                events,
                target_ref,
                before_sequence=settlement["sequence"],
            ),
            settlement,
            chain["actor_id"],
        )
        if response_match is None:
            continue
        response, constraint_ref = response_match
        episodes[constraint_ref].append(
            {
                "request_actor_id": chain["actor_id"],
                "response_actor_id": response["actor_id"],
                "tick": settlement["tick"],
                "evidence_event_ids": [
                    response["event_id"],
                    *(
                        event_id
                        for event_id in chain["evidence_event_ids"]
                        if event_by_id[event_id]["scope"] == "world"
                    ),
                ],
                "physical_reason": settlement["payload"].get("reason"),
                "attempt_target_ref": target_ref,
            }
        )
    threshold = {
        "minimum_concrete_denial_episode_count": 2,
        "minimum_distinct_tick_count": 2,
        "minimum_distinct_actor_count": 2,
    }
    conclusions: list[dict[str, Any]] = []
    candidate_refs = sorted(set(constraint_events).union(episodes))
    for ordinal, target_ref in enumerate(candidate_refs, start=1):
        target_episodes = episodes.get(target_ref, [])
        actors = {
            actor_id
            for episode in target_episodes
            for actor_id in (episode["request_actor_id"], episode["response_actor_id"])
        }
        evidence: set[str] = set()
        for episode in target_episodes:
            evidence.update(episode["evidence_event_ids"])
        observed = {
            "concrete_denial_episode_count": len(target_episodes),
            "distinct_tick_count": len({episode["tick"] for episode in target_episodes}),
            "distinct_actor_count": len(actors),
        }
        recognized = (
            observed["concrete_denial_episode_count"] >= threshold["minimum_concrete_denial_episode_count"]
            and observed["distinct_tick_count"] >= threshold["minimum_distinct_tick_count"]
            and observed["distinct_actor_count"] >= threshold["minimum_distinct_actor_count"]
        )
        conclusions.append(
            _conclusion(
                category="exclusion_trajectory",
                label=label,
                scope_ref=target_ref,
                status="RECOGNIZED" if recognized else "INCONCLUSIVE",
                evidence_event_ids=_ordered_evidence(evidence, sequence_by_id),
                threshold=threshold,
                observed=observed,
                inconclusive_reason=None if recognized else (
                    "Concrete blocking or locking exists, but repeated multi-tick denial episodes are not yet recorded."
                ),
                findings={
                    "physical_reasons": sorted({episode["physical_reason"] for episode in target_episodes}),
                    "constraint_target_ref": target_ref,
                    "attempt_target_refs": sorted(
                        {episode["attempt_target_ref"] for episode in target_episodes}
                    ),
                    "description": "Only concrete body/object constraints and their recorded failed attempts are counted.",
                },
                ordinal=ordinal,
            )
        )
    if not conclusions:
        conclusions.append(
            _conclusion(
                category="exclusion_trajectory",
                label=label,
                scope_ref="global",
                status="INCONCLUSIVE",
                evidence_event_ids=[],
                threshold=threshold,
                observed={
                    "concrete_denial_episode_count": 0,
                    "distinct_tick_count": 0,
                    "distinct_actor_count": 0,
                },
                inconclusive_reason="No concrete blocking/locking response followed by another actor's failed attempt was recorded.",
                findings={"physical_reasons": []},
                ordinal=1,
            )
        )
    return conclusions


def _account_actor_map(events: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    result: dict[str, str] = {}
    accounts = events[0]["payload"].get("accounts", [])
    for account in accounts if isinstance(accounts, list) else []:
        if isinstance(account, Mapping) and account.get("account_kind") == "actor":
            owner = account.get("owner_id", account.get("owner_actor_id"))
            account_id = account.get("account_id")
            if isinstance(owner, str) and isinstance(account_id, str):
                result[account_id] = owner
    return result


def _cooperation_interactions(
    events: Sequence[Mapping[str, Any]],
) -> dict[tuple[str, str], list[dict[str, Any]]]:
    account_actors = _account_actor_map(events)
    arrivals: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    observed_signal_events: dict[tuple[str, str], Mapping[str, Any]] = {}
    for event in events:
        if event["kind"] == "signal_arrived":
            arrivals[str(event["payload"].get("signal_id"))].append(event)
        elif event["kind"] == "observation_recorded" and isinstance(event.get("owner_actor_id"), str):
            for event_id in event["payload"].get("observed_event_ids", []):
                observed_signal_events[(event["owner_actor_id"], event_id)] = event
    interactions: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for event in events:
        actor_a: str | None = None
        actor_b: str | None = None
        evidence_event_ids = [event["event_id"]]
        if event["kind"] == "signal_emitted":
            domain = str(event["payload"].get("operation_domain", ""))
            if domain not in _COOPERATION_SIGNAL_DOMAINS:
                continue
            actor_a = event["payload"].get("sender_actor_id")
            actor_b = event["payload"].get("recipient_actor_id")
            received = next(
                (
                    arrival
                    for arrival in arrivals.get(str(event["payload"].get("signal_id")), ())
                    if arrival["payload"].get("recipient_actor_id") == actor_b
                ),
                None,
            )
            observation = (
                observed_signal_events.get((actor_b, event["event_id"]))
                if isinstance(actor_b, str)
                else None
            )
            # A physical arrival alone is not a social interaction.  Count the
            # signal only after the named recipient actually records an
            # observation of that exact event; otherwise a script can manufacture
            # a "stable boundary" merely by emitting addressed signals.  Direct
            # same-place expressions do not need a separate channel-arrival event:
            # their world-scoped signal plus the receiver's observation is the
            # complete physical/epistemic pair.
            if observation is None:
                continue
            if received is not None:
                evidence_event_ids.append(received["event_id"])
            if observation is not None:
                evidence_event_ids.append(observation["event_id"])
        elif event["kind"] == "resource_transferred":
            domain = str(event["payload"].get("operation_domain", "")).casefold()
            if any(token in domain for token in ("loss", "consum", "decay")):
                continue
            actor_a = account_actors.get(str(event["payload"].get("source_account_id")))
            actor_b = account_actors.get(str(event["payload"].get("destination_account_id")))
            if event["actor_id"] != actor_a:
                continue
        elif event["kind"] == "object_relocated":
            actor_a = event["payload"].get("before_holder_actor_id")
            actor_b = event["payload"].get("after_holder_actor_id")
            if event["actor_id"] != actor_a:
                continue
        if not isinstance(actor_a, str) or not isinstance(actor_b, str) or actor_a == actor_b:
            continue
        pair = tuple(sorted((actor_a, actor_b)))
        interactions[pair].append(
            {
                "event": event,
                "from_actor_id": actor_a,
                "to_actor_id": actor_b,
                "evidence_event_ids": evidence_event_ids,
            }
        )
    return interactions


def _stable_boundary_conclusions(
    events: Sequence[Mapping[str, Any]],
    sequence_by_id: Mapping[str, int],
    label: str,
) -> list[dict[str, Any]]:
    interactions = _cooperation_interactions(events)
    threshold = {
        "minimum_recorded_interaction_count_per_pair": 3,
        "minimum_distinct_tick_count_per_pair": 3,
        "minimum_boundary_actor_count": 2,
        "requires_bidirectional_actual_interaction": True,
    }
    stable_pairs = {
        pair: entries
        for pair, entries in interactions.items()
        if len(entries) >= threshold["minimum_recorded_interaction_count_per_pair"]
        and len({entry["event"]["tick"] for entry in entries})
        >= threshold["minimum_distinct_tick_count_per_pair"]
        and {entry["from_actor_id"] for entry in entries} == set(pair)
    }
    adjacency: dict[str, set[str]] = defaultdict(set)
    for actor_a, actor_b in stable_pairs:
        adjacency[actor_a].add(actor_b)
        adjacency[actor_b].add(actor_a)
    components: list[list[str]] = []
    unseen = set(adjacency)
    while unseen:
        start = min(unseen)
        pending = deque([start])
        component: set[str] = set()
        while pending:
            actor_id = pending.popleft()
            if actor_id in component:
                continue
            component.add(actor_id)
            pending.extend(sorted(adjacency[actor_id] - component))
        unseen.difference_update(component)
        components.append(sorted(component))
    conclusions: list[dict[str, Any]] = []
    for ordinal, actors in enumerate(sorted(components), start=1):
        pairs = [pair for pair in stable_pairs if set(pair).issubset(actors)]
        evidence = {
            event_id
            for pair in pairs
            for entry in stable_pairs[pair]
            for event_id in entry["evidence_event_ids"]
        }
        ticks = {
            entry["event"]["tick"]
            for pair in pairs
            for entry in stable_pairs[pair]
        }
        interaction_count = sum(len(stable_pairs[pair]) for pair in pairs)
        conclusions.append(
            _conclusion(
                category="stable_cooperation_boundary",
                label=label,
                scope_ref=f"interaction-component:{ordinal:03d}",
                status="RECOGNIZED",
                evidence_event_ids=_ordered_evidence(evidence, sequence_by_id),
                threshold=threshold,
                observed={
                    "stable_pair_count": len(pairs),
                    "boundary_actor_count": len(actors),
                    "recorded_interaction_count": interaction_count,
                    "distinct_tick_count": len(ticks),
                },
                inconclusive_reason=None,
                findings={
                    "participant_actor_ids": actors,
                    "description": "A connected boundary derived only from repeated recorded pair interactions.",
                },
                ordinal=ordinal,
            )
        )
    if not conclusions:
        best_pair: tuple[str, str] | None = None
        best_entries: list[Mapping[str, Any]] = []
        for pair, entries in sorted(interactions.items()):
            if (len(entries), len({entry["event"]["tick"] for entry in entries}), pair) > (
                len(best_entries),
                len({entry["event"]["tick"] for entry in best_entries}),
                best_pair or ("", ""),
            ):
                best_pair = pair
                best_entries = entries
        conclusions.append(
            _conclusion(
                category="stable_cooperation_boundary",
                label=label,
                scope_ref="global" if best_pair is None else "pair:" + "|".join(best_pair),
                status="INCONCLUSIVE",
                evidence_event_ids=_ordered_evidence(
                    {
                        event_id
                        for entry in best_entries
                        for event_id in entry["evidence_event_ids"]
                    },
                    sequence_by_id,
                ),
                threshold=threshold,
                observed={
                    "stable_pair_count": 0,
                    "boundary_actor_count": 0 if best_pair is None else 2,
                    "recorded_interaction_count": len(best_entries),
                    "distinct_tick_count": len(
                        {entry["event"]["tick"] for entry in best_entries}
                    ),
                },
                inconclusive_reason="No actor pair has repeated qualifying interactions across three distinct ticks.",
                findings={
                    "participant_actor_ids": [] if best_pair is None else list(best_pair),
                    "description": "Available interactions do not yet support a stable boundary conclusion.",
                },
                ordinal=1,
            )
        )
    return conclusions


def _disabled_conclusions(labels: Mapping[str, str]) -> dict[str, list[dict[str, Any]]]:
    return {
        category: [
            _conclusion(
                category=category,
                label=labels[category],
                scope_ref="global",
                status="INCONCLUSIVE",
                evidence_event_ids=[],
                threshold={"recognizer_enabled": True},
                observed={"recognizer_enabled": False},
                inconclusive_reason="Recognizer output is disabled; generative inputs remain unchanged.",
                findings={"description": "No conclusion was evaluated."},
                ordinal=1,
            )
        ]
        for category in CATEGORY_KEYS
    }


def _category_summary(conclusions: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    recognized = [item for item in conclusions if item["status"] == "RECOGNIZED"]
    evidence = sorted({event_id for item in conclusions for event_id in item["evidence_event_ids"]})
    return {
        "status": "RECOGNIZED" if recognized else "INCONCLUSIVE",
        "verdict": "PASS" if recognized else "INCONCLUSIVE",
        "conclusion_count": len(conclusions),
        "recognized_conclusion_count": len(recognized),
        "evidence_event_ids": evidence,
        "inconclusive_reason": None if recognized else "; ".join(
            sorted(
                {
                    str(item["inconclusive_reason"])
                    for item in conclusions
                    if item.get("inconclusive_reason") is not None
                }
            )
        ),
    }


def recognize_civilization_patterns(
    events: Any,
    state: Any = None,
    *,
    enabled: bool = True,
    label_overrides: Mapping[str, str] | None = None,
    cycle_ticks: int | None = None,
) -> dict[str, Any]:
    """Recognize five evidence-bounded categories without generative effects.

    ``enabled=False`` suppresses evaluation only.  ``label_overrides`` changes
    presentation labels only.  Neither option is visible to the engine, state
    reducer, candidate selector, or settlement path.
    """

    _require(isinstance(enabled, bool), "recognizer enabled flag must be boolean")
    overrides = dict(label_overrides or {})
    _require(
        all(isinstance(key, str) and isinstance(value, str) and value for key, value in overrides.items()),
        "recognizer label overrides must be non-empty strings",
    )
    unknown = set(overrides) - set(CATEGORY_KEYS)
    _require(not unknown, f"unknown civilization recognition label override(s): {sorted(unknown)}")
    labels = {**_DEFAULT_LABELS, **overrides}

    working_events, event_before, event_getter = _event_source(
        events,
        cycle_ticks=cycle_ticks,
    )
    _, state_before, state_getter = _state_source(state)
    by_id, children, sequence_by_id = _graph(working_events)
    chains = _decision_chains(working_events, by_id, children)

    if enabled:
        categories = {
            "contested_control_practice": _property_conclusions(
                working_events, chains, by_id, sequence_by_id, labels["contested_control_practice"]
            ),
            "practice_transmission": _transmission_conclusions(
                working_events, chains, by_id, sequence_by_id, labels["practice_transmission"]
            ),
            "dissent_distribution": _dissent_conclusions(
                working_events, by_id, sequence_by_id, labels["dissent_distribution"]
            ),
            "exclusion_trajectory": _exclusion_conclusions(
                working_events, chains, sequence_by_id, labels["exclusion_trajectory"]
            ),
            "stable_cooperation_boundary": _stable_boundary_conclusions(
                working_events, sequence_by_id, labels["stable_cooperation_boundary"]
            ),
        }
    else:
        categories = _disabled_conclusions(labels)

    event_after = _finish_guard(event_before, event_getter, "event")
    state_after = _finish_guard(state_before, state_getter, "state")
    summaries = {category: _category_summary(categories[category]) for category in CATEGORY_KEYS}
    return {
        "schema_version": RECOGNITION_SCHEMA_VERSION,
        "recognizer_enabled": enabled,
        "recognizer_role": "read-only-pattern-conclusion",
        "authorization_effect": "none",
        "privacy_boundary": {
            "private_payloads_emitted": False,
            "private_evidence_drilldown_requires_subject_authorization": True,
            "single_actor_stance_values_withheld": True,
        },
        "categories": categories,
        "category_summaries": summaries,
        "recognized_category_count": sum(
            summary["status"] == "RECOGNIZED" for summary in summaries.values()
        ),
        "conclusion_count": sum(len(entries) for entries in categories.values()),
        "input_integrity": {
            "event_input_hash_before": event_before,
            "event_input_hash_after": event_after,
            "state_input_hash_before": state_before,
            "state_input_hash_after": state_after,
            "read_only_verified": event_before == event_after and state_before == state_after,
        },
    }


__all__ = [
    "CATEGORY_KEYS",
    "RECOGNITION_SCHEMA_VERSION",
    "recognize_civilization_patterns",
]
