"""Lossless EventJournal-to-FactGraph projection.

The graph is a pure projection: it contains no planner-created facts.  Every
Fact and AudienceBelief points back to one journal event; every authoritative
CausalLink is either an explicit ``cause_event_ids`` edge or the output of a
versioned, registered rule.
"""

from __future__ import annotations

import copy
from typing import Any, Iterable, Mapping, Sequence

from .errors import EventJournalError
from .io import canonical_json_bytes, sha256
from .validation import validate_instance


EMPTY_RULESET: dict[str, Any] = {
    "id": "echo_reforged.no_derived_causality",
    "version": "1.0.0",
    "derived_causal_rules": [],
}


def _event_order(event: Mapping[str, Any]) -> tuple[int, int, str]:
    return (int(event["cycle"]), int(event["tick"]), str(event["event_id"]))


def _event_time(event: Mapping[str, Any]) -> tuple[int, int]:
    return (int(event["cycle"]), int(event["tick"]))


def _normalise_journal(event_log: Any) -> tuple[dict[str, Any], Any]:
    """Return a validated journal copy and the exact value that is hashed."""

    if isinstance(event_log, list):
        journal: dict[str, Any] = {
            "journal_id": "anonymous",
            "schema_version": "1.0.0",
            "events": copy.deepcopy(event_log),
        }
        hash_source = event_log
    elif isinstance(event_log, Mapping):
        journal = copy.deepcopy(dict(event_log))
        hash_source = event_log
    else:
        raise EventJournalError(
            "EventJournal must be an object or an event array",
            ({"path": "$", "code": "invalid_journal_type", "message": "expected object or array"},),
        )
    try:
        validate_instance(journal, "event_journal.schema.json")
    except Exception as exc:
        issues = getattr(exc, "issues", ())
        raise EventJournalError("EventJournal schema validation failed", issues) from exc
    return journal, hash_source


def _validate_journal_semantics(events: Sequence[Mapping[str, Any]]) -> None:
    issues: list[dict[str, str]] = []
    event_by_id: dict[str, Mapping[str, Any]] = {}
    for index, event in enumerate(events):
        event_id = str(event["event_id"])
        if event_id in event_by_id:
            issues.append(
                {
                    "path": f"$.events[{index}].event_id",
                    "code": "duplicate_event_id",
                    "message": f"duplicate event_id: {event_id}",
                }
            )
        else:
            event_by_id[event_id] = event
        belief_keys = [
            (
                belief["audience_id"],
                belief["relation"],
                tuple(belief["about_event_ids"]),
            )
            for belief in event.get("audience_beliefs", [])
        ]
        if len(belief_keys) != len(set(belief_keys)):
            issues.append(
                {
                    "path": f"$.events[{index}].audience_beliefs",
                    "code": "duplicate_audience_belief",
                    "message": "duplicate audience/relation/about_event_ids belief",
                }
            )
    for index, effect in enumerate(events):
        effect_id = str(effect["event_id"])
        for cause_id in effect["cause_event_ids"]:
            if cause_id not in event_by_id:
                issues.append(
                    {
                        "path": f"$.events[{index}].cause_event_ids",
                        "code": "unknown_cause_event",
                        "message": f"cause_event_id does not exist: {cause_id}",
                    }
                )
                continue
            cause = event_by_id[cause_id]
            if cause_id == effect_id or _event_order(cause) >= _event_order(effect):
                issues.append(
                    {
                        "path": f"$.events[{index}].cause_event_ids",
                        "code": "non_prior_cause_event",
                        "message": f"cause {cause_id} must precede effect {effect_id}",
                    }
                )
        for belief_index, belief in enumerate(effect.get("audience_beliefs", [])):
            belief_path = f"$.events[{index}].audience_beliefs[{belief_index}]"
            about_event_ids = belief["about_event_ids"]
            if belief["relation"] == "causes" and len(about_event_ids) < 2:
                issues.append(
                    {
                        "path": belief_path + ".about_event_ids",
                        "code": "causal_belief_requires_two_events",
                        "message": "a causes belief requires ordered cause and effect event ids",
                    }
                )
            for about_event_id in about_event_ids:
                if about_event_id not in event_by_id:
                    issues.append(
                        {
                            "path": belief_path + ".about_event_ids",
                            "code": "unknown_belief_about_event",
                            "message": f"belief references unknown event: {about_event_id}",
                        }
                    )
                    continue
                if _event_time(event_by_id[about_event_id]) > _event_time(effect):
                    issues.append(
                        {
                            "path": belief_path + ".about_event_ids",
                            "code": "future_belief_about_event",
                            "message": f"belief source precedes referenced event: {about_event_id}",
                        }
                    )
    belief_about_event_ids = {
        about_event_id
        for source_event in events
        for belief in source_event.get("audience_beliefs", [])
        for about_event_id in belief["about_event_ids"]
    }
    for index, event in enumerate(events):
        if (
            event.get("claim_modality", "canonical") in {"rumor", "disputed"}
            and event["event_id"] not in belief_about_event_ids
        ):
            issues.append(
                {
                    "path": f"$.events[{index}].claim_modality",
                    "code": "noncanonical_event_requires_belief",
                    "message": "rumor/disputed event modality requires a recorded belief about this event",
                }
            )
    if issues:
        raise EventJournalError(f"EventJournal semantic validation failed with {len(issues)} issue(s)", issues)


def _get_path(value: Mapping[str, Any], path: str) -> Any:
    current: Any = value
    for part in path.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return None
        current = current[part]
    return current


def _rule_matches(
    rule: Mapping[str, Any], cause: Mapping[str, Any], effect: Mapping[str, Any]
) -> bool:
    if cause["event_type"] not in rule["cause_event_types"]:
        return False
    if effect["event_type"] not in rule["effect_event_types"]:
        return False
    if _event_order(cause) >= _event_order(effect):
        return False
    if rule.get("requires_effect_opt_in", True):
        opted_in = effect.get("payload", {}).get("derived_rule_ids", [])
        if not isinstance(opted_in, list) or rule["id"] not in opted_in:
            return False
    for path in rule["match_on"]:
        cause_value = _get_path(cause, path)
        effect_value = _get_path(effect, path)
        # Missing data can never satisfy a derived-causality rule merely because
        # it is absent from both events.
        if cause_value is None or effect_value is None or cause_value != effect_value:
            return False
    return True


def _causal_link(
    cause: Mapping[str, Any],
    effect: Mapping[str, Any],
    authority: str,
    rule: Mapping[str, Any] | None,
) -> dict[str, Any]:
    cause_id = str(cause["event_id"])
    effect_id = str(effect["event_id"])
    rule_suffix = "explicit" if rule is None else str(rule["id"])
    return {
        "causal_link_id": "causal:" + sha256([cause_id, effect_id, rule_suffix])[:24],
        "cause_event_id": cause_id,
        "effect_event_id": effect_id,
        "cause_fact_ids": [f"fact:{cause_id}"],
        "effect_fact_ids": [f"fact:{effect_id}"],
        "authority": authority,
        "rule_ref": None if rule is None else {"id": rule["id"], "version": rule["version"]},
    }


def _build_causal_links(
    events: Sequence[Mapping[str, Any]], ruleset: Mapping[str, Any]
) -> list[dict[str, Any]]:
    event_by_id = {str(event["event_id"]): event for event in events}
    links: list[dict[str, Any]] = []
    linked_pairs: set[tuple[str, str]] = set()
    for effect in events:
        for cause_id in sorted(effect["cause_event_ids"]):
            cause = event_by_id[cause_id]
            link = _causal_link(cause, effect, "explicit_event_reference", None)
            links.append(link)
            linked_pairs.add((cause_id, str(effect["event_id"])))

    registered_rules = sorted(
        ruleset.get("derived_causal_rules", []), key=lambda item: (item["id"], item["version"])
    )
    for effect in events:
        for rule in registered_rules:
            candidates = [cause for cause in events if _rule_matches(rule, cause, effect)]
            if not candidates:
                continue
            # One rule application emits one edge: use the most recent matching
            # cause.  This is rule semantics, not inference from adjacency.
            cause = max(candidates, key=_event_order)
            pair = (str(cause["event_id"]), str(effect["event_id"]))
            if pair in linked_pairs:
                continue
            links.append(_causal_link(cause, effect, "registered_derived_rule", rule))
            linked_pairs.add(pair)
    return sorted(links, key=lambda item: (item["effect_event_id"], item["cause_event_id"], item["causal_link_id"]))


def _fact_from_event(event: Mapping[str, Any]) -> dict[str, Any]:
    event_id = str(event["event_id"])
    return {
        "fact_id": f"fact:{event_id}",
        "event_id": event_id,
        "predicate": event["event_type"],
        "cycle": event["cycle"],
        "tick": event["tick"],
        "actor_ids": sorted(event["actor_ids"]),
        "location_id": event["location_id"],
        "modality": event.get("claim_modality", "canonical"),
        "data": copy.deepcopy(event["payload"]),
    }


def _beliefs_from_event(event: Mapping[str, Any]) -> Iterable[dict[str, Any]]:
    event_id = str(event["event_id"])
    for belief in sorted(
        event.get("audience_beliefs", []),
        key=lambda item: (
            item["audience_id"],
            item["relation"],
            tuple(item["about_event_ids"]),
            item["modality"],
            item.get("confidence", 0.5),
        ),
    ):
        about_event_ids = list(belief["about_event_ids"])
        yield {
            "belief_id": "belief:"
            + sha256(
                [
                    event_id,
                    belief["audience_id"],
                    belief["relation"],
                    about_event_ids,
                ]
            )[:24],
            "audience_id": belief["audience_id"],
            "about_event_ids": about_event_ids,
            "fact_ids": [f"fact:{about_event_id}" for about_event_id in about_event_ids],
            "relation": belief["relation"],
            "modality": belief["modality"],
            "confidence": belief.get("confidence", 0.5),
            "source_event_id": event_id,
        }


def _actor_states(events: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    actors = sorted(
        {actor_id for event in events for actor_id in event["actor_ids"]}
        | {
            event["payload"]["dead_actor_id"]
            for event in events
            if event["event_type"] == "actor_died"
            and isinstance(event.get("payload", {}).get("dead_actor_id"), str)
        }
    )
    results: list[dict[str, Any]] = []
    for actor_id in actors:
        actor_events = [event for event in events if actor_id in event["actor_ids"]]
        death_events = [
            event
            for event in events
            if event["event_type"] == "actor_died"
            and (
                event.get("payload", {}).get("dead_actor_id") == actor_id
                or (
                    "dead_actor_id" not in event.get("payload", {})
                    and actor_id in event["actor_ids"]
                )
            )
        ]
        if death_events:
            death = min(death_events, key=_event_order)
            results.append(
                {
                    "actor_id": actor_id,
                    "state": "dead",
                    "as_of": {"cycle": death["cycle"], "tick": death["tick"]},
                    "source_fact_ids": [f"fact:{death['event_id']}"],
                }
            )
        else:
            # An actor explicitly named only in death payload still has that
            # event as its last authoritative occurrence.
            relevant_events = actor_events or death_events
            last = max(relevant_events, key=_event_order)
            results.append(
                {
                    "actor_id": actor_id,
                    "state": "not_recorded_dead",
                    "as_of": {"cycle": last["cycle"], "tick": last["tick"]},
                    "source_fact_ids": [f"fact:{last['event_id']}"],
                }
            )
    return results


def build_fact_graph(event_log: Any, ruleset: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Rebuild a deterministic FactGraph entirely from *event_log*.

    Passing the same JSON journal and ruleset always returns byte-identical
    canonical JSON.  The input is deep-copied before validation and never
    exposed to planner code.
    """

    journal, hash_source = _normalise_journal(event_log)
    events: list[Mapping[str, Any]] = sorted(journal["events"], key=_event_order)
    _validate_journal_semantics(events)
    active_ruleset: Mapping[str, Any] = copy.deepcopy(ruleset if ruleset is not None else EMPTY_RULESET)
    try:
        validate_instance(active_ruleset, "ruleset.schema.json")
    except Exception as exc:
        issues = getattr(exc, "issues", ())
        raise EventJournalError("narrative ruleset validation failed", issues) from exc

    facts = [_fact_from_event(event) for event in events]
    for fact in facts:
        validate_instance(fact, "fact.schema.json")
    causal_links = _build_causal_links(events, active_ruleset)
    for link in causal_links:
        validate_instance(link, "causal_link.schema.json")
    audience_beliefs = [belief for event in events for belief in _beliefs_from_event(event)]
    for belief in audience_beliefs:
        validate_instance(belief, "audience_belief.schema.json")

    graph: dict[str, Any] = {
        "schema_version": "1.0.0",
        "journal_id": journal["journal_id"],
        "event_log_hash": sha256(hash_source),
        "ruleset_ref": {"id": active_ruleset["id"], "version": active_ruleset["version"]},
        "ruleset_hash": sha256(active_ruleset),
        "source_event_ids": [str(event["event_id"]) for event in events],
        "facts": facts,
        "causal_links": causal_links,
        "audience_beliefs": audience_beliefs,
        "actor_states": _actor_states(events),
    }
    graph["fact_graph_hash"] = sha256(graph)
    validate_instance(graph, "fact_graph.schema.json")
    return graph


def normalise_event_journal(event_log: Any) -> dict[str, Any]:
    """Public read-only normalizer used by tests and replay tools."""

    journal, _ = _normalise_journal(event_log)
    _validate_journal_semantics(journal["events"])
    return journal
