"""Deterministic reference model for the qualified M candidate contributor.

The core is pure and stops before random choice, action attempt, settlement, or
world mutation. File I/O exists only in the command-line adapter at the bottom.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence


PACKAGE_ROOT = Path(__file__).resolve().parent
DEFAULT_POLICY = PACKAGE_ROOT / "consumer-policy.json"

CANDIDATE_SEMANTIC_FIELDS = (
    "signature",
    "primitives",
    "operation_intent",
    "local_change",
    "expected_observable",
    "target_actor_id",
)
POLICY_FIELDS = {
    "schema_version",
    "policy_id",
    "consumer_id",
    "state_kind",
    "endpoint_stage",
    "candidate_semantic_fields",
    "limits",
}
LIMIT_FIELDS = {
    "max_memory_events",
    "max_allowed_source_event_ids",
    "max_retained_private_states",
    "max_ordinary_affordances",
    "max_base_candidates",
    "max_candidate_projection",
    "max_primitives_per_candidate",
    "max_string_characters",
}
EXPECTED_LIMITS = {
    "max_memory_events": 1024,
    "max_allowed_source_event_ids": 1024,
    "max_retained_private_states": 256,
    "max_ordinary_affordances": 128,
    "max_base_candidates": 256,
    "max_candidate_projection": 512,
    "max_primitives_per_candidate": 16,
    "max_string_characters": 1024,
}
PERCEIVED_EVENT_FIELDS = {
    "perception_id",
    "observer_actor_id",
    "observed_event_id",
    "observed_event_type",
    "operation_domain",
    "source_identity_visible",
    "perceived_source_actor_id",
    "perceived_tick",
    "observable_result",
}
MEMORY_EVENT_FIELDS = {
    "memory_event_id",
    "event_kind",
    "state_id",
    "owner_actor_id",
    "tick",
    "cause_event_id",
    "cause_kind",
    "cause_commitment_sha256",
    "payload",
}
MEMORY_CAUSE_RECORD_FIELDS = {
    "cause_event_id",
    "cause_kind",
    "actor_id",
    "tick",
    "semantic_payload_sha256",
}
MEMORY_STATE_FIELDS = {
    "state_id",
    "kind",
    "owner_actor_id",
    "source_event_id",
    "source_actor_id",
    "formed_tick",
    "last_updated_tick",
    "retained",
    "callable",
    "priority_u64",
    "revision",
    "last_cause_event_id",
    "last_cause_kind",
}
DECISION_CONTEXT_FIELDS = {
    "decision_id",
    "actor_id",
    "tick",
    "allowed_source_event_ids",
    "activation_threshold_u64",
    "ordinary_affordances",
}
CURRENT_Q_TRACE_FIELDS = {
    "trace_id",
    "kind",
    "actor_id",
    "recipient_actor_id",
    "decision_id",
    "boundary_sequence_u64",
    "inbox_revision_u64",
    "arrived",
    "operation_domain",
    "tick",
    "semantic_payload_sha256",
}
ALLOWED_CURRENT_Q_KINDS = {
    "current_request",
    "current_visible_clue",
}
AFFORDANCE_FIELDS = {
    "affordance_id",
    "operation_domain",
    "signature",
    "primitives",
    "operation_intent",
    "local_change",
    "expected_observable",
}
ALLOWED_CAUSE_KINDS = {
    "PERCEPTION",
    "ELAPSED_TIME",
    "NON_USE",
    "INTERFERENCE",
    "NEW_EVIDENCE",
    "BODY_STATE_CHANGE",
    "ACTOR_REVISION",
}


class RuntimeContractError(ValueError):
    """Raised when a boundary record violates the frozen reference contract."""


def _reject_constant(value: str) -> None:
    raise RuntimeContractError(f"non-finite JSON constant rejected: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeContractError(f"duplicate JSON key rejected: {key}")
        result[key] = value
    return result


def load_json_strict(path: Path) -> Any:
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_unique_object,
        parse_constant=_reject_constant,
    )


def canonical_json_bytes(value: Any) -> bytes:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise RuntimeContractError(f"value is not canonical JSON: {exc}") from exc


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeContractError(message)


def _require_exact_fields(value: Mapping[str, Any], expected: set[str], label: str) -> None:
    _require(isinstance(value, Mapping), f"{label} must be an object")
    drift = sorted(set(value) ^ expected)
    _require(not drift, f"{label} field drift: {drift}")


def _require_nonempty_string(value: Any, label: str) -> str:
    _require(isinstance(value, str) and bool(value.strip()), f"{label} must be a nonempty string")
    _require(
        len(value) <= EXPECTED_LIMITS["max_string_characters"],
        f"{label} exceeds the frozen string limit",
    )
    return value


def _require_u64(value: Any, label: str) -> int:
    _require(isinstance(value, int) and not isinstance(value, bool), f"{label} must be an integer")
    _require(0 <= value < 2**64, f"{label} must be within uint64")
    return value


def _require_tick(value: Any, label: str) -> int:
    _require(isinstance(value, int) and not isinstance(value, bool), f"{label} must be an integer")
    _require(value >= 0, f"{label} must be nonnegative")
    return value


def _require_sha256(value: Any, label: str) -> str:
    _require(isinstance(value, str) and len(value) == 64, f"{label} must be a 64-character hex digest")
    _require(all(character in "0123456789abcdef" for character in value), f"{label} must be lowercase hexadecimal")
    return value


def validate_consumer_policy(policy: Mapping[str, Any]) -> None:
    _require_exact_fields(policy, POLICY_FIELDS, "consumer policy")
    _require(policy["schema_version"] == "echo-reforged-m-consumer-policy-v1", "unsupported policy schema")
    _require(policy["policy_id"] == "M-SOURCE-MEMORY-CANDIDATE-POLICY-v1", "unexpected policy id")
    _require(policy["consumer_id"] == "join_source_memory_with_fixed_q", "unexpected consumer id")
    _require(policy["state_kind"] == "source_memory_priority", "unexpected state kind")
    _require(
        policy["endpoint_stage"] == "FIRST_Q_ON_CANDIDATE_BOUNDARY_PRE_RANDOM_PRE_SELECTION",
        "unexpected endpoint stage",
    )
    _require(
        tuple(policy["candidate_semantic_fields"]) == CANDIDATE_SEMANTIC_FIELDS,
        "candidate semantic field drift",
    )
    limits = policy["limits"]
    _require_exact_fields(limits, LIMIT_FIELDS, "policy limits")
    for name in sorted(LIMIT_FIELDS):
        _require(isinstance(limits[name], int) and not isinstance(limits[name], bool), f"{name} must be an integer")
        _require(limits[name] > 0, f"{name} must be positive")
    _require(limits == EXPECTED_LIMITS, "reference policy limit drift")
    _require(
        limits["max_candidate_projection"] >= limits["max_base_candidates"],
        "candidate projection limit cannot be below base candidate limit",
    )


def _validate_perceived_event(perceived_event: Mapping[str, Any]) -> None:
    _require_exact_fields(perceived_event, PERCEIVED_EVENT_FIELDS, "perceived source event")
    for name in (
        "perception_id",
        "observer_actor_id",
        "observed_event_id",
        "observed_event_type",
        "operation_domain",
        "observable_result",
    ):
        _require_nonempty_string(perceived_event[name], f"perceived source event.{name}")
    _require_tick(perceived_event["perceived_tick"], "perceived source event.perceived_tick")
    _require(isinstance(perceived_event["source_identity_visible"], bool), "source_identity_visible must be boolean")
    source_actor = perceived_event["perceived_source_actor_id"]
    if perceived_event["source_identity_visible"]:
        _require_nonempty_string(source_actor, "visible perceived_source_actor_id")
    else:
        _require(source_actor is None, "masked perception must not carry a source actor")


def _source_memory_identity(perceived_event: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "owner_actor_id": perceived_event["observer_actor_id"],
        "source_event_id": perceived_event["observed_event_id"],
        "source_actor_id": perceived_event["perceived_source_actor_id"],
        "formed_tick": perceived_event["perceived_tick"],
    }


def _validate_memory_cause_record(cause_record: Mapping[str, Any]) -> None:
    _require_exact_fields(cause_record, MEMORY_CAUSE_RECORD_FIELDS, "memory cause record")
    for name in ("cause_event_id", "cause_kind", "actor_id"):
        _require_nonempty_string(cause_record[name], f"memory cause record.{name}")
    _require(cause_record["cause_kind"] in ALLOWED_CAUSE_KINDS - {"PERCEPTION"}, "unsupported ordinary memory cause")
    _require_tick(cause_record["tick"], "memory cause record.tick")
    _require_sha256(cause_record["semantic_payload_sha256"], "memory cause record.semantic_payload_sha256")


def form_source_memory_event(perceived_event: Mapping[str, Any], priority_u64: int, consumer_policy: Mapping[str, Any]) -> dict[str, Any] | None:
    """Create an append-only formation event from perception-safe input only."""

    validate_consumer_policy(consumer_policy)
    _validate_perceived_event(perceived_event)
    priority = _require_u64(priority_u64, "priority_u64")
    if not perceived_event["source_identity_visible"]:
        return None
    source_actor_id = perceived_event["perceived_source_actor_id"]
    identity = _source_memory_identity(perceived_event)
    digest = sha256_json(identity)[:24]
    return {
        "memory_event_id": f"memory-event:{digest}:formed",
        "event_kind": "SOURCE_MEMORY_FORMED",
        "state_id": f"source-memory:{digest}",
        "owner_actor_id": perceived_event["observer_actor_id"],
        "tick": perceived_event["perceived_tick"],
        "cause_event_id": perceived_event["perception_id"],
        "cause_kind": "PERCEPTION",
        "cause_commitment_sha256": sha256_json(perceived_event),
        "payload": {
            "source_event_id": perceived_event["observed_event_id"],
            "source_actor_id": source_actor_id,
            "priority_u64": priority,
        },
    }


def make_memory_update_event(*, memory_event_id: str, event_kind: str, state_id: str, owner_actor_id: str, cause_record: Mapping[str, Any], value: bool | int) -> dict[str, Any]:
    """Build a validated lifecycle update without exposing decision inputs."""

    _require_nonempty_string(memory_event_id, "memory_event_id")
    _require_nonempty_string(state_id, "state_id")
    _require_nonempty_string(owner_actor_id, "owner_actor_id")
    _validate_memory_cause_record(cause_record)
    _require(cause_record["actor_id"] == owner_actor_id, "memory update cause actor must equal memory owner")
    if event_kind in {"RETENTION_CHANGED", "CALLABILITY_CHANGED"}:
        _require(isinstance(value, bool), f"{event_kind} value must be boolean")
    elif event_kind == "PRIORITY_CHANGED":
        _require_u64(value, "PRIORITY_CHANGED value")
    else:
        raise RuntimeContractError(f"unsupported memory update event: {event_kind}")
    return {
        "memory_event_id": memory_event_id,
        "event_kind": event_kind,
        "state_id": state_id,
        "owner_actor_id": owner_actor_id,
        "tick": cause_record["tick"],
        "cause_event_id": cause_record["cause_event_id"],
        "cause_kind": cause_record["cause_kind"],
        "cause_commitment_sha256": sha256_json(cause_record),
        "payload": {"value": value},
    }


def _validate_memory_event(event: Mapping[str, Any]) -> None:
    _require_exact_fields(event, MEMORY_EVENT_FIELDS, "source memory event")
    for name in ("memory_event_id", "event_kind", "state_id", "owner_actor_id", "cause_event_id", "cause_kind"):
        _require_nonempty_string(event[name], f"source memory event.{name}")
    _require(event["cause_kind"] in ALLOWED_CAUSE_KINDS, "unsupported memory event cause")
    _require_tick(event["tick"], "source memory event.tick")
    _require_sha256(event["cause_commitment_sha256"], "source memory event.cause_commitment_sha256")
    payload = event["payload"]
    _require(isinstance(payload, Mapping), "source memory event.payload must be an object")
    if event["event_kind"] == "SOURCE_MEMORY_FORMED":
        _require(event["cause_kind"] == "PERCEPTION", "memory formation requires a perception cause")
        _require_exact_fields(payload, {"source_event_id", "source_actor_id", "priority_u64"}, "formation payload")
        _require_nonempty_string(payload["source_event_id"], "formation source_event_id")
        _require_nonempty_string(payload["source_actor_id"], "formation source_actor_id")
        _require_u64(payload["priority_u64"], "formation priority_u64")
    elif event["event_kind"] in {"RETENTION_CHANGED", "CALLABILITY_CHANGED"}:
        _require(event["cause_kind"] != "PERCEPTION", "memory update requires an ordinary non-formation cause")
        _require_exact_fields(payload, {"value"}, "boolean update payload")
        _require(isinstance(payload["value"], bool), "boolean update value required")
    elif event["event_kind"] == "PRIORITY_CHANGED":
        _require(event["cause_kind"] != "PERCEPTION", "memory update requires an ordinary non-formation cause")
        _require_exact_fields(payload, {"value"}, "priority update payload")
        _require_u64(payload["value"], "priority update value")
    else:
        raise RuntimeContractError(f"unsupported source memory event: {event['event_kind']}")


def reduce_source_memory_events(memory_events: Sequence[Mapping[str, Any]], perceived_source_events: Sequence[Mapping[str, Any]], ordinary_cause_records: Sequence[Mapping[str, Any]], owner_actor_id: str, as_of_tick: int, consumer_policy: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Fold lifecycle events only after binding every cause to an actor-safe ledger."""

    validate_consumer_policy(consumer_policy)
    _require_nonempty_string(owner_actor_id, "memory snapshot owner_actor_id")
    snapshot_tick = _require_tick(as_of_tick, "memory snapshot as_of_tick")
    for values, label in (
        (memory_events, "memory events"),
        (perceived_source_events, "perceived source events"),
        (ordinary_cause_records, "ordinary cause records"),
    ):
        _require(isinstance(values, Sequence) and not isinstance(values, (str, bytes)), f"{label} must be a list")
        _require(len(values) <= consumer_policy["limits"]["max_memory_events"], f"{label} limit exceeded")
    perceptions: dict[str, Mapping[str, Any]] = {}
    for perceived_event in perceived_source_events:
        _validate_perceived_event(perceived_event)
        perception_id = perceived_event["perception_id"]
        _require(perception_id not in perceptions, "duplicate perception_id")
        _require(perceived_event["observer_actor_id"] == owner_actor_id, "perception ledger owner mismatch")
        _require(perceived_event["perceived_tick"] <= snapshot_tick, "future perception cannot enter memory snapshot")
        perceptions[perception_id] = perceived_event
    causes: dict[str, Mapping[str, Any]] = {}
    for cause_record in ordinary_cause_records:
        _validate_memory_cause_record(cause_record)
        cause_event_id = cause_record["cause_event_id"]
        _require(cause_event_id not in causes, "duplicate memory cause_event_id")
        _require(cause_record["actor_id"] == owner_actor_id, "ordinary cause ledger owner mismatch")
        _require(cause_record["tick"] <= snapshot_tick, "future ordinary cause cannot enter memory snapshot")
        causes[cause_event_id] = cause_record
    seen_event_ids: set[str] = set()
    checked: list[Mapping[str, Any]] = []
    for event in memory_events:
        _validate_memory_event(event)
        _require(event["memory_event_id"] not in seen_event_ids, "duplicate memory_event_id")
        _require(event["owner_actor_id"] == owner_actor_id, "memory event owner isolation breach")
        _require(event["tick"] <= snapshot_tick, "future memory event cannot enter memory snapshot")
        seen_event_ids.add(event["memory_event_id"])
        if event["event_kind"] == "SOURCE_MEMORY_FORMED":
            perceived_event = perceptions.get(event["cause_event_id"])
            _require(perceived_event is not None, "memory formation cause missing from perception ledger")
            _require(perceived_event["source_identity_visible"] is True, "source-linked memory requires visible source identity")
            _require(event["cause_commitment_sha256"] == sha256_json(perceived_event), "perception commitment mismatch")
            _require(event["tick"] == perceived_event["perceived_tick"], "memory formation tick mismatch")
            _require(event["payload"]["source_event_id"] == perceived_event["observed_event_id"], "memory source event does not match perception")
            _require(event["payload"]["source_actor_id"] == perceived_event["perceived_source_actor_id"], "memory source actor does not match perception")
            derived_digest = sha256_json(_source_memory_identity(perceived_event))[:24]
            _require(event["state_id"] == f"source-memory:{derived_digest}", "memory state_id is not perception-derived")
            _require(event["memory_event_id"] == f"memory-event:{derived_digest}:formed", "memory event_id is not perception-derived")
        else:
            cause_record = causes.get(event["cause_event_id"])
            _require(cause_record is not None, "memory update cause missing from ordinary cause ledger")
            _require(event["cause_kind"] == cause_record["cause_kind"], "memory update cause kind mismatch")
            _require(event["tick"] == cause_record["tick"], "memory update cause tick mismatch")
            _require(event["cause_commitment_sha256"] == sha256_json(cause_record), "memory update cause commitment mismatch")
        checked.append(event)
    checked.sort(key=lambda item: (item["tick"], item["memory_event_id"]))
    states: dict[str, dict[str, Any]] = {}
    for event in checked:
        state_id = event["state_id"]
        kind = event["event_kind"]
        payload = event["payload"]
        if kind == "SOURCE_MEMORY_FORMED":
            _require(state_id not in states, f"duplicate memory formation: {state_id}")
            states[state_id] = {
                "state_id": state_id,
                "kind": consumer_policy["state_kind"],
                "owner_actor_id": event["owner_actor_id"],
                "source_event_id": payload["source_event_id"],
                "source_actor_id": payload["source_actor_id"],
                "formed_tick": event["tick"],
                "last_updated_tick": event["tick"],
                "retained": True,
                "callable": True,
                "priority_u64": payload["priority_u64"],
                "revision": 1,
                "last_cause_event_id": event["cause_event_id"],
                "last_cause_kind": event["cause_kind"],
            }
            continue
        _require(state_id in states, f"memory update precedes formation: {state_id}")
        state = states[state_id]
        _require(event["owner_actor_id"] == state["owner_actor_id"], "memory owner cannot change")
        _require(event["tick"] > state["last_updated_tick"], "memory update tick must advance")
        if kind == "RETENTION_CHANGED":
            if state["retained"] is False:
                _require(payload["value"] is False, "forgotten memory cannot be restored in place")
            state["retained"] = payload["value"]
            if not state["retained"]:
                state["callable"] = False
        elif kind == "CALLABILITY_CHANGED":
            _require(state["retained"] is True, "forgotten memory cannot become callable")
            state["callable"] = payload["value"]
        elif kind == "PRIORITY_CHANGED":
            _require(state["retained"] is True, "forgotten memory priority cannot change")
            state["priority_u64"] = payload["value"]
        state["last_updated_tick"] = event["tick"]
        state["revision"] += 1
        state["last_cause_event_id"] = event["cause_event_id"]
        state["last_cause_kind"] = event["cause_kind"]
    result = [states[key] for key in sorted(states)]
    _require(
        len(result) <= consumer_policy["limits"]["max_retained_private_states"],
        "private state limit exceeded",
    )
    return result


def _validate_memory_state(state: Mapping[str, Any], consumer_policy: Mapping[str, Any]) -> None:
    _require_exact_fields(state, MEMORY_STATE_FIELDS, "source memory state")
    for name in (
        "state_id",
        "owner_actor_id",
        "source_event_id",
        "source_actor_id",
        "last_cause_event_id",
        "last_cause_kind",
    ):
        _require_nonempty_string(state[name], f"source memory state.{name}")
    _require(state["last_cause_kind"] in ALLOWED_CAUSE_KINDS, "source memory state cause kind drift")
    _require(state["kind"] == consumer_policy["state_kind"], "source memory state kind drift")
    formed_tick = _require_tick(state["formed_tick"], "source memory state.formed_tick")
    updated_tick = _require_tick(state["last_updated_tick"], "source memory state.last_updated_tick")
    _require(updated_tick >= formed_tick, "source memory update precedes formation")
    _require(isinstance(state["retained"], bool), "retained must be boolean")
    _require(isinstance(state["callable"], bool), "callable must be boolean")
    _require(not state["callable"] or state["retained"], "callable state must be retained")
    _require_u64(state["priority_u64"], "source memory state.priority_u64")
    _require(isinstance(state["revision"], int) and not isinstance(state["revision"], bool) and state["revision"] > 0, "revision must be positive")


def _validate_affordance(affordance: Mapping[str, Any], consumer_policy: Mapping[str, Any]) -> None:
    _require_exact_fields(affordance, AFFORDANCE_FIELDS, "ordinary affordance")
    for name in (
        "affordance_id",
        "operation_domain",
        "signature",
        "operation_intent",
        "local_change",
        "expected_observable",
    ):
        _require_nonempty_string(affordance[name], f"ordinary affordance.{name}")
    primitives = affordance["primitives"]
    _require(isinstance(primitives, list) and bool(primitives), "ordinary affordance.primitives must be a nonempty list")
    _require(
        len(primitives) <= consumer_policy["limits"]["max_primitives_per_candidate"],
        "ordinary affordance primitive limit exceeded",
    )
    for index, primitive in enumerate(primitives):
        _require_nonempty_string(primitive, f"ordinary affordance.primitives[{index}]")
    _require(len(primitives) == len(set(primitives)), "ordinary affordance primitives must be unique")


def _validate_decision_context(context: Mapping[str, Any], consumer_policy: Mapping[str, Any]) -> None:
    _require_exact_fields(context, DECISION_CONTEXT_FIELDS, "decision context")
    _require_nonempty_string(context["decision_id"], "decision context.decision_id")
    _require_nonempty_string(context["actor_id"], "decision context.actor_id")
    _require_tick(context["tick"], "decision context.tick")
    _require_u64(context["activation_threshold_u64"], "decision context.activation_threshold_u64")
    allowed = context["allowed_source_event_ids"]
    _require(isinstance(allowed, list), "allowed_source_event_ids must be a list")
    _require(
        len(allowed) <= consumer_policy["limits"]["max_allowed_source_event_ids"],
        "allowed_source_event_ids limit exceeded",
    )
    for index, event_id in enumerate(allowed):
        _require_nonempty_string(event_id, f"allowed_source_event_ids[{index}]")
    _require(len(allowed) == len(set(allowed)), "allowed_source_event_ids must be unique")
    affordances = context["ordinary_affordances"]
    _require(isinstance(affordances, list), "ordinary_affordances must be a list")
    _require(
        len(affordances) <= consumer_policy["limits"]["max_ordinary_affordances"],
        "ordinary affordance limit exceeded",
    )
    seen_ids: set[str] = set()
    for affordance in affordances:
        _validate_affordance(affordance, consumer_policy)
        _require(affordance["affordance_id"] not in seen_ids, "duplicate affordance_id")
        seen_ids.add(affordance["affordance_id"])


def _canonical_decision_context(context: Mapping[str, Any], consumer_policy: Mapping[str, Any]) -> dict[str, Any]:
    _validate_decision_context(context, consumer_policy)
    return {
        "decision_id": context["decision_id"],
        "actor_id": context["actor_id"],
        "tick": context["tick"],
        "allowed_source_event_ids": sorted(context["allowed_source_event_ids"]),
        "activation_threshold_u64": context["activation_threshold_u64"],
        "ordinary_affordances": [
            {
                "affordance_id": affordance["affordance_id"],
                "operation_domain": affordance["operation_domain"],
                "signature": affordance["signature"],
                "primitives": list(affordance["primitives"]),
                "operation_intent": affordance["operation_intent"],
                "local_change": affordance["local_change"],
                "expected_observable": affordance["expected_observable"],
            }
            for affordance in sorted(context["ordinary_affordances"], key=lambda item: item["affordance_id"])
        ],
    }


def _validate_current_q_trace(current_q_trace: Mapping[str, Any], context: Mapping[str, Any], *, require_arrived: bool = True) -> None:
    _require_exact_fields(current_q_trace, CURRENT_Q_TRACE_FIELDS, "current Q trace")
    for name in (
        "trace_id",
        "kind",
        "actor_id",
        "recipient_actor_id",
        "decision_id",
        "operation_domain",
    ):
        _require_nonempty_string(current_q_trace[name], f"current Q trace.{name}")
    _require(
        current_q_trace["kind"] in ALLOWED_CURRENT_Q_KINDS,
        "unsupported current Q kind",
    )
    _require(
        current_q_trace["recipient_actor_id"] == context["actor_id"],
        "current Q recipient must equal decision actor",
    )
    _require(
        current_q_trace["decision_id"] == context["decision_id"],
        "current Q decision binding mismatch",
    )
    boundary_sequence = _require_u64(
        current_q_trace["boundary_sequence_u64"],
        "current Q trace.boundary_sequence_u64",
    )
    _require(boundary_sequence == 1, "current Q trace must be the first qualified boundary")
    inbox_revision = _require_u64(
        current_q_trace["inbox_revision_u64"],
        "current Q trace.inbox_revision_u64",
    )
    _require(inbox_revision > 0, "current Q inbox revision must be positive")
    _require(isinstance(current_q_trace["arrived"], bool), "current Q trace.arrived must be boolean")
    if require_arrived:
        _require(current_q_trace["arrived"] is True, "consumer requires an arrived current Q trace")
    q_tick = _require_tick(current_q_trace["tick"], "current Q trace.tick")
    _require(q_tick <= context["tick"], "current Q trace cannot arrive after the decision tick")
    _require_sha256(current_q_trace["semantic_payload_sha256"], "current Q trace.semantic_payload_sha256")


def semantic_projection(candidate: Mapping[str, Any], consumer_policy: Mapping[str, Any]) -> dict[str, Any]:
    expected = set(consumer_policy["candidate_semantic_fields"])
    _require_exact_fields(candidate, expected, "candidate semantic projection")
    for name in ("signature", "operation_intent", "local_change", "expected_observable", "target_actor_id"):
        _require_nonempty_string(candidate[name], f"candidate.{name}")
    primitives = candidate["primitives"]
    _require(isinstance(primitives, list) and bool(primitives), "candidate.primitives must be a nonempty list")
    _require(
        len(primitives) <= consumer_policy["limits"]["max_primitives_per_candidate"],
        "candidate primitive limit exceeded",
    )
    for index, primitive in enumerate(primitives):
        _require_nonempty_string(primitive, f"candidate.primitives[{index}]")
    _require(len(primitives) == len(set(primitives)), "candidate primitives must be unique")
    return {
        name: list(candidate[name]) if name == "primitives" else candidate[name]
        for name in CANDIDATE_SEMANTIC_FIELDS
    }


def join_source_memory_with_fixed_q(decision_context: Mapping[str, Any], current_q_trace: Mapping[str, Any], retained_private_states: Sequence[Mapping[str, Any]], consumer_policy: Mapping[str, Any]) -> dict[str, Any]:
    """Contribute ordinary candidates; never select, attempt, or mutate them."""

    validate_consumer_policy(consumer_policy)
    _validate_decision_context(decision_context, consumer_policy)
    _validate_current_q_trace(current_q_trace, decision_context)
    _require(
        isinstance(retained_private_states, Sequence) and not isinstance(retained_private_states, (str, bytes)),
        "retained private states must be a list",
    )
    _require(
        len(retained_private_states) <= consumer_policy["limits"]["max_retained_private_states"],
        "private state limit exceeded",
    )
    allowed_events = set(decision_context["allowed_source_event_ids"])
    threshold = decision_context["activation_threshold_u64"]
    inspected: list[tuple[Mapping[str, Any], dict[str, bool]]] = []
    seen_state_ids: set[str] = set()
    domain_affordances = [
        affordance
        for affordance in sorted(decision_context["ordinary_affordances"], key=lambda item: item["affordance_id"])
        if affordance["operation_domain"] == current_q_trace["operation_domain"]
    ]
    for state in retained_private_states:
        _validate_memory_state(state, consumer_policy)
        _require(state["state_id"] not in seen_state_ids, "duplicate private state_id")
        _require(state["owner_actor_id"] == decision_context["actor_id"], "private state owner isolation breach")
        _require(state["last_updated_tick"] <= decision_context["tick"], "private state snapshot is from a future decision tick")
        seen_state_ids.add(state["state_id"])
        predicates = {
            "owner_matches_decider": True,
            "formed_before_q": state["formed_tick"] < current_q_trace["tick"],
            "retained": state["retained"] is True,
            "callable": state["callable"] is True,
            "source_event_allowed": state["source_event_id"] in allowed_events,
            "source_actor_matches_q": state["source_actor_id"] == current_q_trace["actor_id"],
            "priority_at_or_above_threshold": state["priority_u64"] >= threshold,
            "affordance_domain_matches": bool(domain_affordances),
        }
        inspected.append((state, predicates))
    inspected.sort(
        key=lambda item: (
            item[0]["owner_actor_id"],
            item[0]["source_event_id"],
            item[0]["source_actor_id"],
            item[0]["formed_tick"],
            item[0]["priority_u64"],
            item[0]["state_id"],
        )
    )
    emitted_by_hash: dict[str, dict[str, Any]] = {}
    traces: list[dict[str, Any]] = []
    for state, predicates in inspected:
        state_eligible = all(predicates.values())
        candidate_hashes: list[str] = []
        matched_affordance_ids: list[str] = []
        if state_eligible:
            for affordance in domain_affordances:
                candidate = semantic_projection(
                    {
                        "signature": affordance["signature"],
                        "primitives": list(affordance["primitives"]),
                        "operation_intent": affordance["operation_intent"],
                        "local_change": affordance["local_change"],
                        "expected_observable": affordance["expected_observable"],
                        "target_actor_id": current_q_trace["actor_id"],
                    },
                    consumer_policy,
                )
                digest = sha256_json(candidate)
                emitted_by_hash[digest] = candidate
                candidate_hashes.append(digest)
                matched_affordance_ids.append(affordance["affordance_id"])
        traces.append(
            {
                "consumer_id": consumer_policy["consumer_id"],
                "decision_id": decision_context["decision_id"],
                "state_id": state["state_id"],
                "source_event_id": state["source_event_id"],
                "source_actor_id": state["source_actor_id"],
                "predicates": predicates,
                "eligible": state_eligible,
                "matched_affordance_ids": sorted(matched_affordance_ids),
                "candidate_semantic_sha256": sorted(candidate_hashes),
            }
        )
    candidates = [emitted_by_hash[key] for key in sorted(emitted_by_hash)]
    _require(
        len(candidates) <= consumer_policy["limits"]["max_candidate_projection"],
        "contributed candidate limit exceeded",
    )
    return {
        "consumer_id": consumer_policy["consumer_id"],
        "stage": consumer_policy["endpoint_stage"],
        "status": "CONTRIBUTED" if candidates else "NO_ELIGIBLE_CONTRIBUTION",
        "candidates": candidates,
        "traces": traces,
    }


def _assemble_from_reduced_states(base_candidates: Sequence[Mapping[str, Any]], decision_context: Mapping[str, Any], current_q_trace: Mapping[str, Any] | None, retained_private_states: Sequence[Mapping[str, Any]], consumer_policy: Mapping[str, Any]) -> dict[str, Any]:
    """Qualified-state composition helper for unit tests; not a production entry."""

    validate_consumer_policy(consumer_policy)
    _validate_decision_context(decision_context, consumer_policy)
    canonical_context = _canonical_decision_context(decision_context, consumer_policy)
    _require(isinstance(base_candidates, Sequence) and not isinstance(base_candidates, (str, bytes)), "base candidates must be a list")
    _require(len(base_candidates) <= consumer_policy["limits"]["max_base_candidates"], "base candidate limit exceeded")
    _require(
        isinstance(retained_private_states, Sequence) and not isinstance(retained_private_states, (str, bytes)),
        "retained private states must be a list",
    )
    _require(
        len(retained_private_states) <= consumer_policy["limits"]["max_retained_private_states"],
        "private state limit exceeded",
    )
    seen_state_ids: set[str] = set()
    for state in retained_private_states:
        _validate_memory_state(state, consumer_policy)
        _require(state["state_id"] not in seen_state_ids, "duplicate private state_id")
        _require(state["owner_actor_id"] == decision_context["actor_id"], "private state owner isolation breach")
        _require(state["last_updated_tick"] <= decision_context["tick"], "private state snapshot is from a future decision tick")
        seen_state_ids.add(state["state_id"])
    input_before = sha256_json(
        {
            "base_candidates": base_candidates,
            "decision_context": decision_context,
            "current_q_trace": current_q_trace,
            "retained_private_states": retained_private_states,
        }
    )
    candidates_by_hash: dict[str, dict[str, Any]] = {}
    for candidate in base_candidates:
        projection = semantic_projection(candidate, consumer_policy)
        candidates_by_hash[sha256_json(projection)] = projection
    base_projection = [candidates_by_hash[key] for key in sorted(candidates_by_hash)]
    if current_q_trace is not None:
        _require(isinstance(current_q_trace, Mapping), "current Q trace must be an object or null")
        _validate_current_q_trace(current_q_trace, decision_context, require_arrived=False)
    if current_q_trace is None or current_q_trace["arrived"] is not True:
        contribution = {
            "consumer_id": consumer_policy["consumer_id"],
            "stage": consumer_policy["endpoint_stage"],
            "status": "NO_ARRIVED_CURRENT_Q",
            "candidates": [],
            "traces": [],
        }
        q_hash: str | None = None if current_q_trace is None else sha256_json(current_q_trace)
    else:
        contribution = join_source_memory_with_fixed_q(
            decision_context,
            current_q_trace,
            retained_private_states,
            consumer_policy,
        )
        q_hash = sha256_json(current_q_trace)
        for candidate in contribution["candidates"]:
            candidates_by_hash[sha256_json(candidate)] = candidate
    projection = [candidates_by_hash[key] for key in sorted(candidates_by_hash)]
    _require(
        len(projection) <= consumer_policy["limits"]["max_candidate_projection"],
        "candidate projection limit exceeded",
    )
    input_after = sha256_json(
        {
            "base_candidates": base_candidates,
            "decision_context": decision_context,
            "current_q_trace": current_q_trace,
            "retained_private_states": retained_private_states,
        }
    )
    _require(input_before == input_after, "reference runtime mutated an input")
    selector_input = {
        "schema_version": "echo-reforged-m-selector-input-v1",
        "decision_id": decision_context["decision_id"],
        "actor_id": decision_context["actor_id"],
        "stage": consumer_policy["endpoint_stage"],
        "candidate_semantic_projection": projection,
        "candidate_semantic_projection_sha256": sha256_json(projection),
    }
    private_trace_sidecar = {
        "schema_version": "echo-reforged-m-private-trace-sidecar-v1",
        "decision_id": decision_context["decision_id"],
        "actor_id": decision_context["actor_id"],
        "stage": consumer_policy["endpoint_stage"],
        "current_q_trace_sha256": q_hash,
        "decision_context_sha256": sha256_json(canonical_context),
        "base_candidate_semantic_projection_sha256": sha256_json(base_projection),
        "candidate_semantic_projection_sha256": sha256_json(projection),
        "memory_provenance_status": "QUALIFIED_STATE_ONLY_REFERENCE_INTERNAL",
        "memory_provenance_sha256": None,
        "consumer_status": contribution["status"],
        "consumer_traces": contribution["traces"],
        "input_sha256_before": input_before,
        "input_sha256_after": input_after,
        "randomness_used": False,
        "selection_performed": False,
        "world_mutation_performed": False,
        "selection_status": "NOT_STARTED_OUTSIDE_REFERENCE_BOUNDARY",
        "world_mutation_status": "NOT_STARTED_OUTSIDE_REFERENCE_BOUNDARY",
    }
    return {
        "schema_version": "echo-reforged-m-decision-envelope-v1",
        "selector_input": selector_input,
        "private_trace_sidecar": private_trace_sidecar,
    }


def _canonical_memory_provenance(memory_events: Sequence[Mapping[str, Any]], perceived_source_events: Sequence[Mapping[str, Any]], ordinary_cause_records: Sequence[Mapping[str, Any]], owner_actor_id: str, as_of_tick: int) -> dict[str, Any]:
    """Canonical ledger view used only after reducer validation succeeds."""

    return {
        "owner_actor_id": owner_actor_id,
        "as_of_tick": as_of_tick,
        "memory_events": sorted(memory_events, key=lambda item: item["memory_event_id"]),
        "perceived_source_events": sorted(
            perceived_source_events,
            key=lambda item: item["perception_id"],
        ),
        "ordinary_cause_records": sorted(
            ordinary_cause_records,
            key=lambda item: item["cause_event_id"],
        ),
    }


def assemble_decision_envelope(base_candidates: Sequence[Mapping[str, Any]], decision_context: Mapping[str, Any], current_q_trace: Mapping[str, Any] | None, memory_events: Sequence[Mapping[str, Any]], perceived_source_events: Sequence[Mapping[str, Any]], ordinary_cause_records: Sequence[Mapping[str, Any]], consumer_policy: Mapping[str, Any]) -> dict[str, Any]:
    """Ledger-bound reference entry: replay supplied cause ledgers before contribution."""

    validate_consumer_policy(consumer_policy)
    _validate_decision_context(decision_context, consumer_policy)
    owner_actor_id = decision_context["actor_id"]
    as_of_tick = decision_context["tick"]
    retained_private_states = reduce_source_memory_events(
        memory_events,
        perceived_source_events,
        ordinary_cause_records,
        owner_actor_id,
        as_of_tick,
        consumer_policy,
    )
    canonical_memory = _canonical_memory_provenance(
        memory_events,
        perceived_source_events,
        ordinary_cause_records,
        owner_actor_id,
        as_of_tick,
    )
    canonical_input = {
        "base_candidates": base_candidates,
        "decision_context": decision_context,
        "current_q_trace": current_q_trace,
        "memory_provenance": canonical_memory,
    }
    input_before = sha256_json(canonical_input)
    envelope = _assemble_from_reduced_states(
        base_candidates,
        decision_context,
        current_q_trace,
        retained_private_states,
        consumer_policy,
    )
    input_after = sha256_json(
        {
            "base_candidates": base_candidates,
            "decision_context": decision_context,
            "current_q_trace": current_q_trace,
            "memory_provenance": _canonical_memory_provenance(
                memory_events,
                perceived_source_events,
                ordinary_cause_records,
                owner_actor_id,
                as_of_tick,
            ),
        }
    )
    _require(input_before == input_after, "reference runtime mutated a ledger-bound input")
    sidecar = envelope["private_trace_sidecar"]
    sidecar["memory_provenance_status"] = "SUPPLIED_LEDGER_REPLAY_VERIFIED"
    sidecar["memory_provenance_sha256"] = sha256_json(canonical_memory)
    sidecar["input_sha256_before"] = input_before
    sidecar["input_sha256_after"] = input_after
    return envelope


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY, help="frozen consumer policy")
    parser.add_argument("--validate-policy", action="store_true", help="validate and print the policy hash")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        policy = load_json_strict(args.policy.resolve())
        validate_consumer_policy(policy)
    except (OSError, RuntimeContractError, ValueError) as exc:
        print(json.dumps({"verdict": "FAIL", "error": str(exc)}, ensure_ascii=False, sort_keys=True, indent=2))
        return 1
    result = {
        "verdict": "PASS",
        "policy_id": policy["policy_id"],
        "policy_sha256": sha256_json(policy),
        "core_boundary": "PRE_RANDOM_PRE_SELECTION_NO_WORLD_MUTATION",
    }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
