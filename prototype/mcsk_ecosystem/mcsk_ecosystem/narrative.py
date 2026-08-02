"""Deterministic, evidence-gated read-only stories.

No sentence is accepted merely because it is a fixed template.  The grounding
gate rebuilds each claim from its cited event, checks direct causal edges,
applies the audience visibility boundary, and requires byte-equivalent claim
content.  Results expose compact provenance only; they never embed a complete
private event graph or raw private payload collection.
"""

from __future__ import annotations

from copy import deepcopy
import json
from typing import Any, Iterable, Mapping, Sequence

from .analysis import _event_source, _finish_event_guard
from .canonical import canonical_json_bytes, sha256_json
from .civilization_narrative import (
    CIVILIZATION_WORLD_STORY_KINDS,
    render_civilization_event,
    subject_event_visibility,
    subject_story_primary_allowed,
)
from .errors import ContractViolation, NarrativeEvidenceError


NARRATIVE_SCHEMA_VERSION = "mcsk-ecosystem-narrative-v2"

_WORLD_STORY_KINDS = frozenset(
    {
        "world_initialized",
        "resource_transferred",
        "actor_moved",
        "body_state_changed",
        "actor_born",
        "actor_grew",
        "actor_died",
        "signal_emitted",
        "signal_arrived",
        "resource_shortage_observed",
        *CIVILIZATION_WORLD_STORY_KINDS,
    }
)

_CLAIM_FIELDS = frozenset(
    {
        "claim_id",
        "claim_kind",
        "text",
        "event_ids",
        "evidence_event_ids",
        "causal_edges",
        "tick_range",
        "modality",
    }
)


def _prepare(events: Any) -> tuple[list[dict[str, Any]], str, Any]:
    try:
        return _event_source(events)
    except ContractViolation as exc:
        raise NarrativeEvidenceError(f"narrative rejected an invalid journal: {exc}") from exc


def _as_of_tick(as_of: Any, events: Sequence[Mapping[str, Any]]) -> int:
    if as_of is None:
        return max(event["tick"] for event in events)
    if isinstance(as_of, Mapping):
        as_of = as_of.get("tick")
    elif isinstance(as_of, (tuple, list)) and len(as_of) == 2:
        as_of = as_of[1]
    if not isinstance(as_of, int) or isinstance(as_of, bool) or as_of < 0:
        raise NarrativeEvidenceError("as_of must resolve to a non-negative tick")
    return as_of


def _person_visibility(
    events: Sequence[Mapping[str, Any]], viewer_id: str, as_of_tick: int
) -> tuple[dict[str, str], dict[str, Mapping[str, Any]]]:
    return subject_event_visibility(events, viewer_id, as_of_tick)


def _world_visibility(
    events: Sequence[Mapping[str, Any]], as_of_tick: int
) -> tuple[dict[str, str], dict[str, Mapping[str, Any]]]:
    by_id = {event["event_id"]: event for event in events}
    visible = {
        event["event_id"]: ("world_fact" if event["scope"] == "world" else "audit_record")
        for event in events
        if event["tick"] <= as_of_tick and event["scope"] != "private"
    }
    return visible, by_id


def _short(value: Any, *, limit: int = 72) -> str:
    if isinstance(value, (str, int, float, bool)) or value is None:
        text = json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
    else:
        # Complex private values stay private.  The owner-facing sentence still
        # records that a value changed and carries the source event ID.
        text = f"value#{sha256_json(value)[:12]}"
    if len(text) > limit:
        return text[: limit - 1] + "…"
    return text


def _belief_value_text(value: Any) -> str:
    if not isinstance(value, Mapping):
        return _short(value)
    parts: list[str] = []
    for key in sorted(value)[:6]:
        item = value[key]
        if isinstance(item, (str, int, float, bool)) or item is None:
            parts.append(f"{key}={_short(item, limit=32)}")
        else:
            parts.append(f"{key}=value#{sha256_json(item)[:8]}")
    if len(value) > 6:
        parts.append(f"+{len(value) - 6} more")
    return "{" + ", ".join(parts) + "}"


def _render_event(event: Mapping[str, Any], *, viewer_id: str | None) -> str:
    tick = event["tick"]
    actor = str(event["actor_id"])
    kind = event["kind"]
    payload = event["payload"]
    civilization_text = render_civilization_event(event, viewer_id=viewer_id)
    if civilization_text is not None:
        return civilization_text
    if kind == "world_initialized":
        actors = payload.get("actors", [])
        locations = payload.get("locations", [])
        return f"At tick {tick}, the recorded world began with {len(actors)} actors across {len(locations)} locations."
    if kind == "resource_transferred":
        return (
            f"At tick {tick}, {payload.get('amount')} units of {payload.get('resource')} moved from "
            f"{payload.get('source_account_id')} to {payload.get('destination_account_id')} "
            f"under {payload.get('operation_domain')}."
        )
    if kind == "actor_moved":
        return (
            f"At tick {tick}, {payload.get('actor_id', actor)} moved from "
            f"{payload.get('from_location_id')} to {payload.get('to_location_id')}."
        )
    if kind == "body_state_changed":
        return (
            f"At tick {tick}, {payload.get('actor_id', actor)} changed {payload.get('field')} "
            f"from {_short(payload.get('before'))} to {_short(payload.get('after'))}."
        )
    if kind == "actor_born":
        born = payload.get("actor", {})
        born_id = born.get("actor_id", actor) if isinstance(born, Mapping) else actor
        return f"At tick {tick}, actor {born_id} was recorded as born."
    if kind == "actor_grew":
        return (
            f"At tick {tick}, {payload.get('actor_id', actor)} changed stage from "
            f"{payload.get('from_stage')} to {payload.get('to_stage')}."
        )
    if kind == "actor_died":
        return f"At tick {tick}, {payload.get('actor_id', actor)} was recorded dead for reason {_short(payload.get('reason'))}."
    if kind == "signal_emitted":
        return f"At tick {tick}, {actor} emitted signal {payload.get('signal_id', 'unspecified')}."
    if kind == "signal_arrived":
        recipient = payload.get("recipient_actor_id", actor)
        return f"At tick {tick}, signal {payload.get('signal_id', 'unspecified')} arrived for {recipient}."
    if kind == "resource_shortage_observed":
        return f"At tick {tick}, {actor} recorded a shortage of {payload.get('resource', 'an unspecified resource')}."
    if kind == "observation_recorded":
        observed = payload.get("observed_event_ids", [])
        count = len(observed) if isinstance(observed, list) else 0
        return f"At tick {tick}, {actor} recorded {count} world observation(s)."
    if kind == "interpretation_formed":
        return f"At tick {tick}, {actor} formed an interpretation from recorded observations."
    if kind == "belief_updated":
        return (
            f"At tick {tick}, {actor} updated belief {_short(payload.get('belief_key'))} "
            f"to {_belief_value_text(payload.get('value'))}."
        )
    if kind == "source_memory_recorded":
        perceived = payload.get("perceived_source_event", {})
        if isinstance(perceived, Mapping) and perceived.get("source_identity_visible") is True:
            source = perceived.get("perceived_source_actor_id")
            source_text = f"perceived source {source}"
        else:
            source_text = "an unknown perceived source"
        return f"At tick {tick}, {actor} recorded a source memory linked to {source_text}."
    if kind == "memory_cause_recorded":
        cause = payload.get("cause_record", {})
        cause_kind = cause.get("cause_kind", "a recorded cause") if isinstance(cause, Mapping) else "a recorded cause"
        return f"At tick {tick}, {actor} recorded memory change cause {_short(cause_kind)}."
    if kind == "current_q_received":
        return f"At tick {tick}, {actor} received current signal {payload.get('signal_id', 'unspecified')}."
    if kind == "decision_boundary_opened":
        return f"At tick {tick}, a decision boundary opened for {actor}."
    if kind == "candidates_generated":
        candidates = payload.get("candidates", [])
        count = len(candidates) if isinstance(candidates, list) else 0
        return f"At tick {tick}, {actor} generated {count} recorded candidate action(s)."
    if kind == "candidate_selected":
        candidate = payload.get("candidate", {})
        signature = candidate.get("signature") if isinstance(candidate, Mapping) else None
        return f"At tick {tick}, {actor} selected candidate {_short(signature)}."
    if kind == "action_attempted":
        domain = payload.get("operation_domain", payload.get("operation_intent", "unspecified"))
        return f"At tick {tick}, {actor} attempted recorded operation {_short(domain)}."
    if kind == "action_settled":
        outcome = payload.get("status", payload.get("outcome", payload.get("result", "recorded")))
        return f"At tick {tick}, {actor}'s action settled as {_short(outcome)}."
    if kind == "lifecycle_condition_detected":
        return f"At tick {tick}, a lifecycle condition was recorded for {actor}."
    if kind == "lifecycle_attempted":
        return f"At tick {tick}, a lifecycle transition was attempted for {actor}."
    if kind == "lifecycle_settled":
        return f"At tick {tick}, a lifecycle transition settled for {actor}."
    if kind == "environment_condition_detected":
        return f"At tick {tick}, an environment condition was recorded at {event.get('location_id')}."
    if kind == "environment_attempted":
        return f"At tick {tick}, an environment transition was attempted at {event.get('location_id')}."
    if kind == "environment_settled":
        return f"At tick {tick}, an environment transition settled at {event.get('location_id')}."
    # Generic prose is still grounded: it asserts only that this exact journal
    # record exists, without interpreting its payload.
    return f"At tick {tick}, {actor} had a recorded {kind} event."


def _evidence_chain(
    event: Mapping[str, Any],
    visible: Mapping[str, str],
    by_id: Mapping[str, Mapping[str, Any]],
    as_of_tick: int,
) -> list[str]:
    """Collect the complete visible causal ancestry of one primary event."""

    pending = [event["event_id"]]
    included: set[str] = set()
    while pending:
        current_id = pending.pop()
        if current_id in included or current_id not in visible:
            continue
        current = by_id.get(current_id)
        if current is None or current["tick"] > as_of_tick:
            continue
        included.add(current_id)
        pending.extend(
            parent_id
            for parent_id in current["parent_event_ids"]
            if parent_id in visible
        )
    return [
        item["event_id"]
        for item in sorted(
            (by_id[event_id] for event_id in included),
            key=lambda item: item["sequence"],
        )
    ]


def _claim_edges(
    evidence_event_ids: Sequence[str],
    by_id: Mapping[str, Mapping[str, Any]],
) -> list[dict[str, str]]:
    included = set(evidence_event_ids)
    edges: list[dict[str, str]] = []
    for effect_id in evidence_event_ids:
        effect = by_id[effect_id]
        for parent_id in effect["parent_event_ids"]:
            if parent_id in included:
                edges.append(
                    {"cause_event_id": parent_id, "effect_event_id": effect_id}
                )
    return sorted(
        edges,
        key=lambda edge: (
            by_id[edge["effect_event_id"]]["sequence"],
            by_id[edge["cause_event_id"]]["sequence"],
        ),
    )


def _build_claim(
    event: Mapping[str, Any],
    *,
    viewer_id: str | None,
    visible: Mapping[str, str],
    by_id: Mapping[str, Mapping[str, Any]],
    as_of_tick: int,
) -> dict[str, Any]:
    event_id = event["event_id"]
    if event_id not in visible or event["tick"] > as_of_tick:
        raise NarrativeEvidenceError(f"claim evidence is not visible at as_of: {event_id}")
    if viewer_id is None:
        if event["scope"] != "world":
            raise NarrativeEvidenceError(f"world story primary evidence must be a world fact: {event_id}")
        modality = "world_fact"
    else:
        modality = visible[event_id]
        if not subject_story_primary_allowed(modality):
            raise NarrativeEvidenceError(
                f"observed world fact is evidence-only for subject prose: {event_id}"
            )
    evidence_event_ids = _evidence_chain(event, visible, by_id, as_of_tick)
    edges = _claim_edges(evidence_event_ids, by_id)
    semantic = {
        "claim_kind": "event_statement",
        "text": _render_event(event, viewer_id=viewer_id),
        "event_ids": [event_id],
        "evidence_event_ids": evidence_event_ids,
        "causal_edges": edges,
        "tick_range": {"start_tick": event["tick"], "end_tick": event["tick"]},
        "modality": modality,
    }
    return {"claim_id": "claim:" + sha256_json(semantic)[:24], **semantic}


def _validate_claim(
    supplied: Mapping[str, Any],
    *,
    viewer_id: str | None,
    visible: Mapping[str, str],
    by_id: Mapping[str, Mapping[str, Any]],
    as_of_tick: int,
) -> dict[str, Any]:
    if not isinstance(supplied, Mapping) or set(supplied) != _CLAIM_FIELDS:
        raise NarrativeEvidenceError("story claim fields are not exact")
    event_ids = supplied.get("event_ids")
    if not isinstance(event_ids, list) or len(event_ids) != 1 or not isinstance(event_ids[0], str):
        raise NarrativeEvidenceError("each event statement requires exactly one primary event ID")
    primary_id = event_ids[0]
    primary = by_id.get(primary_id)
    if primary is None:
        raise NarrativeEvidenceError(f"claim cites an unknown event: {primary_id}")
    if primary["tick"] > as_of_tick:
        raise NarrativeEvidenceError(f"claim cites future evidence: {primary_id}")
    if primary_id not in visible:
        raise NarrativeEvidenceError(f"claim cites evidence outside the audience boundary: {primary_id}")
    evidence_event_ids = supplied.get("evidence_event_ids")
    if (
        not isinstance(evidence_event_ids, list)
        or not evidence_event_ids
        or any(not isinstance(event_id, str) or not event_id for event_id in evidence_event_ids)
        or len(evidence_event_ids) != len(set(evidence_event_ids))
        or primary_id not in evidence_event_ids
    ):
        raise NarrativeEvidenceError(
            "claim evidence_event_ids must be unique visible IDs including the primary event"
        )
    for evidence_id in evidence_event_ids:
        evidence = by_id.get(evidence_id)
        if evidence is None:
            raise NarrativeEvidenceError(f"claim cites unknown chain evidence: {evidence_id}")
        if evidence_id not in visible:
            raise NarrativeEvidenceError(
                f"claim chain evidence crosses the audience boundary: {evidence_id}"
            )
        if evidence["tick"] > as_of_tick:
            raise NarrativeEvidenceError(f"claim cites future chain evidence: {evidence_id}")
    edges = supplied.get("causal_edges")
    if not isinstance(edges, list):
        raise NarrativeEvidenceError("claim causal_edges must be a list")
    for edge in edges:
        if not isinstance(edge, Mapping) or set(edge) != {"cause_event_id", "effect_event_id"}:
            raise NarrativeEvidenceError("claim contains a malformed causal edge")
        cause_id = edge["cause_event_id"]
        effect_id = edge["effect_event_id"]
        cause = by_id.get(cause_id)
        effect = by_id.get(effect_id)
        if cause is None or effect is None or cause_id not in effect["parent_event_ids"]:
            raise NarrativeEvidenceError("claim contains a causal edge absent from the journal")
        if cause["tick"] > as_of_tick or effect["tick"] > as_of_tick:
            raise NarrativeEvidenceError("claim contains a future causal edge")
        if cause_id not in visible or effect_id not in visible:
            raise NarrativeEvidenceError("claim causal edge crosses the audience boundary")
        if cause_id not in evidence_event_ids or effect_id not in evidence_event_ids:
            raise NarrativeEvidenceError("claim causal edge is outside its declared evidence chain")
    expected = _build_claim(
        primary,
        viewer_id=viewer_id,
        visible=visible,
        by_id=by_id,
        as_of_tick=as_of_tick,
    )
    # This comparison is the fixed-text grounding gate: even a claim citing a
    # real event cannot substitute arbitrary prose or a different modality.
    if canonical_json_bytes(dict(supplied)) != canonical_json_bytes(expected):
        raise NarrativeEvidenceError(
            f"claim text or provenance does not match its recorded evidence: {primary_id}"
        )
    return expected


def validate_story_claims(
    events: Any,
    claims: Iterable[Mapping[str, Any]],
    *,
    viewer_id: str | None = None,
    as_of: Any = None,
) -> list[dict[str, Any]]:
    """Validate and return canonical copies of externally supplied claims."""

    ordered, before_hash, getter = _prepare(events)
    tick = _as_of_tick(as_of, ordered)
    if viewer_id is None:
        visible, by_id = _world_visibility(ordered, tick)
    else:
        visible, by_id = _person_visibility(ordered, viewer_id, tick)
    validated = [
        _validate_claim(
            claim,
            viewer_id=viewer_id,
            visible=visible,
            by_id=by_id,
            as_of_tick=tick,
        )
        for claim in deepcopy(list(claims))
    ]
    try:
        _finish_event_guard(before_hash, getter)
    except ContractViolation as exc:
        raise NarrativeEvidenceError(str(exc)) from exc
    return validated


def ground_claim(
    events: Any,
    claim: Mapping[str, Any],
    *,
    viewer_id: str | None = None,
    as_of: Any = None,
) -> dict[str, Any]:
    """Ground one claim, failing closed on text, time, privacy, or edge errors."""

    return validate_story_claims(
        events, [claim], viewer_id=viewer_id, as_of=as_of
    )[0]


def _select_events(
    candidates: Sequence[Mapping[str, Any]], max_claims: int
) -> tuple[list[Mapping[str, Any]], int]:
    if not isinstance(max_claims, int) or isinstance(max_claims, bool) or max_claims <= 0:
        raise NarrativeEvidenceError("max_claims must be a positive integer")
    if len(candidates) <= max_claims:
        return list(candidates), 0
    # Preserve the beginning of the record and the most recent evidence.  No
    # semantic score feeds back into the simulation or invents an event.
    if max_claims == 1:
        selected = [candidates[-1]]
    else:
        selected = [candidates[0], *candidates[-(max_claims - 1) :]]
    unique = {event["event_id"]: event for event in selected}
    ordered = sorted(unique.values(), key=lambda event: event["sequence"])
    return ordered, len(candidates) - len(ordered)


def _story_result(
    *,
    ordered: Sequence[Mapping[str, Any]],
    before_hash: str,
    getter: Any,
    as_of_tick: int,
    audience: Mapping[str, Any],
    visible: Mapping[str, str],
    by_id: Mapping[str, Mapping[str, Any]],
    candidates: Sequence[Mapping[str, Any]],
    viewer_id: str | None,
    max_claims: int,
    claims: Iterable[Mapping[str, Any]] | None,
) -> dict[str, Any]:
    if claims is None:
        selected, omitted = _select_events(candidates, max_claims)
        story_claims = [
            _build_claim(
                event,
                viewer_id=viewer_id,
                visible=visible,
                by_id=by_id,
                as_of_tick=as_of_tick,
            )
            for event in selected
        ]
    else:
        supplied = deepcopy(list(claims))
        story_claims = [
            _validate_claim(
                claim,
                viewer_id=viewer_id,
                visible=visible,
                by_id=by_id,
                as_of_tick=as_of_tick,
            )
            for claim in supplied
        ]
        omitted = 0
    try:
        after_hash = _finish_event_guard(before_hash, getter)
    except ContractViolation as exc:
        raise NarrativeEvidenceError(str(exc)) from exc
    result: dict[str, Any] = {
        "schema_version": NARRATIVE_SCHEMA_VERSION,
        "audience": deepcopy(dict(audience)),
        "as_of_tick": as_of_tick,
        "text": "\n".join(claim["text"] for claim in story_claims),
        "sentences": story_claims,
        "claim_count": len(story_claims),
        "omitted_visible_event_count": omitted,
        "provenance": {
            "event_input_hash_before": before_hash,
            "event_input_hash_after": after_hash,
            "read_only_verified": before_hash == after_hash,
            "private_payload_graph_embedded": False,
        },
    }
    result["story_hash"] = sha256_json(result)
    return result


def world_story(
    events: Any,
    as_of: Any = None,
    *,
    max_claims: int = 200,
    claims: Iterable[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Render an audit-world chronicle from settled public facts only."""

    ordered, before_hash, getter = _prepare(events)
    tick = _as_of_tick(as_of, ordered)
    visible, by_id = _world_visibility(ordered, tick)
    candidates = [
        event
        for event in ordered
        if event["tick"] <= tick
        and event["scope"] == "world"
        and event["kind"] in _WORLD_STORY_KINDS
    ]
    return _story_result(
        ordered=ordered,
        before_hash=before_hash,
        getter=getter,
        as_of_tick=tick,
        audience={"kind": "world_audit", "truth_scope": "settled_world_facts"},
        visible=visible,
        by_id=by_id,
        candidates=candidates,
        viewer_id=None,
        max_claims=max_claims,
        claims=claims,
    )


def person_story(
    events: Any,
    viewer_id: str,
    as_of: Any = None,
    *,
    max_claims: int = 200,
    claims: Iterable[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Render owner-private and subject-safe participant records.

    Actually observed world facts remain evidence-only so their raw payload
    cannot bypass the observation projection (for example by revealing an
    unperceived transfer source).
    """

    ordered, before_hash, getter = _prepare(events)
    tick = _as_of_tick(as_of, ordered)
    visible, by_id = _person_visibility(ordered, viewer_id, tick)
    candidates = [
        event
        for event in ordered
        if event["event_id"] in visible
        and event["tick"] <= tick
        and subject_story_primary_allowed(visible[event["event_id"]])
        and event["kind"] not in {"world_initialized", "time_advanced"}
    ]
    return _story_result(
        ordered=ordered,
        before_hash=before_hash,
        getter=getter,
        as_of_tick=tick,
        audience={"kind": "person", "viewer_id": viewer_id, "knowledge_scope": "subject_available_only"},
        visible=visible,
        by_id=by_id,
        candidates=candidates,
        viewer_id=viewer_id,
        max_claims=max_claims,
        claims=claims,
    )


__all__ = [
    "ground_claim",
    "validate_story_claims",
    "world_story",
    "person_story",
    "subject_event_visibility",
    "NarrativeEvidenceError",
]
