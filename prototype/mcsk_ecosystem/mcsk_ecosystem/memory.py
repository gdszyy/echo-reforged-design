"""Production-strength adapter around the M source-memory reference runtime."""

from __future__ import annotations

from copy import deepcopy
import importlib.util
from pathlib import Path
from typing import Any, Iterable, Mapping

from .canonical import sha256_json, strict_json_load
from .errors import ContractViolation


MAX_WIRE_INT = (1 << 63) - 1
CANDIDATE_FIELDS = (
    "signature",
    "primitives",
    "operation_intent",
    "local_change",
    "expected_observable",
    "target_actor_id",
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _load_reference_runtime() -> Any:
    path = (
        _repo_root()
        / "experiments"
        / "mcsk_v0_pilot_05_readiness"
        / "m_runtime_design"
        / "reference_runtime.py"
    )
    spec = importlib.util.spec_from_file_location("mcsk_m_reference_runtime", path)
    if spec is None or spec.loader is None:
        raise ContractViolation("M reference runtime cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reference_runtime = _load_reference_runtime()


def _validate_wire_numbers(value: Any, path: str = "$") -> None:
    if isinstance(value, bool):
        return
    if isinstance(value, int):
        if value < 0 or value > MAX_WIRE_INT:
            raise ContractViolation(f"M wire integer outside signed-64 range at {path}")
    elif isinstance(value, Mapping):
        for key, item in value.items():
            _validate_wire_numbers(item, f"{path}.{key}")
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _validate_wire_numbers(item, f"{path}[{index}]")


def _validate_policy(policy: Mapping[str, Any]) -> None:
    fields = policy.get("candidate_semantic_fields")
    if not isinstance(fields, list) or not all(isinstance(item, str) for item in fields):
        raise ContractViolation("M policy candidate_semantic_fields must be a string list")
    if tuple(fields) != CANDIDATE_FIELDS:
        raise ContractViolation("M policy candidate semantic fields do not match the adapter")
    _validate_wire_numbers(policy)
    try:
        reference_runtime.validate_consumer_policy(policy)
    except Exception as exc:  # reference currently exposes more than one exception type
        raise ContractViolation(f"invalid M policy: {type(exc).__name__}") from exc


def _enforce_forgotten_terminal(memory_events: Iterable[Mapping[str, Any]]) -> None:
    forgotten: set[str] = set()
    ordered = sorted(memory_events, key=lambda event: (event["tick"], event["memory_event_id"]))
    for event in ordered:
        state_id = event["state_id"]
        if state_id in forgotten:
            raise ContractViolation("FORGOTTEN source memory is terminal; later updates are forbidden")
        if event["event_kind"] == "RETENTION_CHANGED" and event["payload"]["value"] is False:
            forgotten.add(state_id)


def _enforce_transition_policy(memory_events: Iterable[Mapping[str, Any]]) -> None:
    """Authorize update direction; a cause label and matching hash are not enough."""

    states: dict[str, dict[str, Any]] = {}
    weakening_causes = {"NON_USE", "INTERFERENCE", "BODY_STATE_CHANGE"}
    ordered = sorted(memory_events, key=lambda event: (event["tick"], event["memory_event_id"]))
    for event in ordered:
        state_id = event["state_id"]
        kind = event["event_kind"]
        if kind == "SOURCE_MEMORY_FORMED":
            if state_id in states:
                raise ContractViolation("source memory can only be formed once")
            states[state_id] = {
                "retained": True,
                "callable": True,
                "priority_u64": event["payload"]["priority_u64"],
            }
            continue
        state = states.get(state_id)
        if state is None:
            raise ContractViolation("memory update cannot precede formation")
        if state["retained"] is False:
            raise ContractViolation("FORGOTTEN source memory is terminal")
        cause = event["cause_kind"]
        value = event["payload"]["value"]
        if kind == "RETENTION_CHANGED":
            if value is not False:
                raise ContractViolation("retention updates may only transition to forgotten")
            state["retained"] = False
            state["callable"] = False
        elif kind == "CALLABILITY_CHANGED":
            if value is state["callable"]:
                raise ContractViolation("callability no-op transition is forbidden")
            if cause in weakening_causes and value is not False:
                raise ContractViolation("weakening cause cannot restore callability")
            state["callable"] = value
        elif kind == "PRIORITY_CHANGED":
            if value == state["priority_u64"]:
                raise ContractViolation("priority no-op transition is forbidden")
            if cause in weakening_causes and value > state["priority_u64"]:
                raise ContractViolation("weakening cause cannot increase memory priority")
            state["priority_u64"] = value
        else:
            raise ContractViolation(f"unsupported memory transition: {kind}")


def _canonical_candidate(candidate: Mapping[str, Any]) -> dict[str, Any]:
    if set(candidate) != set(CANDIDATE_FIELDS):
        raise ContractViolation("candidate semantic fields are not exact")
    return {field: deepcopy(candidate[field]) for field in CANDIDATE_FIELDS}


def _base_selector_input(
    base_candidates: Iterable[Mapping[str, Any]], decision_context: Mapping[str, Any]
) -> dict[str, Any]:
    unique: dict[str, dict[str, Any]] = {}
    for supplied in base_candidates:
        candidate = _canonical_candidate(supplied)
        unique.setdefault(sha256_json(candidate), candidate)
    candidates = sorted(unique.values(), key=lambda item: tuple(str(item[field]) for field in CANDIDATE_FIELDS))
    return {
        "schema_version": "echo-reforged-m-selector-input-v1",
        "decision_id": decision_context["decision_id"],
        "actor_id": decision_context["actor_id"],
        "stage": "FIRST_Q_ON_CANDIDATE_BOUNDARY_PRE_RANDOM_PRE_SELECTION",
        "candidate_semantic_projection": candidates,
        "candidate_semantic_projection_sha256": sha256_json(candidates),
    }


class SourceMemoryAdapter:
    """Closes reference-only gaps while preserving the reference consumer semantics."""

    def __init__(self, policy: Mapping[str, Any] | None = None) -> None:
        if policy is None:
            policy_path = (
                _repo_root()
                / "experiments"
                / "mcsk_v0_pilot_05_readiness"
                / "m_runtime_design"
                / "consumer-policy.json"
            )
            policy = strict_json_load(policy_path)
        _validate_policy(policy)
        self.policy = deepcopy(dict(policy))
        self.policy_hash = sha256_json(self.policy)

    def form(self, perceived_source_event: Mapping[str, Any], priority_u64: int) -> dict[str, Any] | None:
        _validate_wire_numbers(perceived_source_event)
        _validate_wire_numbers(priority_u64)
        try:
            return reference_runtime.form_source_memory_event(
                deepcopy(dict(perceived_source_event)), priority_u64, deepcopy(self.policy)
            )
        except Exception as exc:
            raise ContractViolation(f"M formation rejected: {type(exc).__name__}: {exc}") from exc

    def assemble(
        self,
        *,
        base_candidates: Iterable[Mapping[str, Any]],
        decision_context: Mapping[str, Any],
        current_q_trace: Mapping[str, Any] | None,
        memory_events: Iterable[Mapping[str, Any]],
        perceived_source_events: Iterable[Mapping[str, Any]],
        ordinary_cause_records: Iterable[Mapping[str, Any]],
    ) -> dict[str, Any]:
        base = [_canonical_candidate(item) for item in base_candidates]
        memories = [deepcopy(dict(item)) for item in memory_events]
        perceptions = [deepcopy(dict(item)) for item in perceived_source_events]
        causes = [deepcopy(dict(item)) for item in ordinary_cause_records]
        try:
            _validate_wire_numbers(decision_context)
            _validate_wire_numbers(current_q_trace)
            _validate_wire_numbers(memories)
            _validate_wire_numbers(perceptions)
            _validate_wire_numbers(causes)
            _enforce_forgotten_terminal(memories)
            _enforce_transition_policy(memories)
            envelope = reference_runtime.assemble_decision_envelope(
                base,
                deepcopy(dict(decision_context)),
                None if current_q_trace is None else deepcopy(dict(current_q_trace)),
                memories,
                perceptions,
                causes,
                deepcopy(self.policy),
            )
            return {"status": "AVAILABLE", **envelope, "error": None}
        except Exception as exc:
            selector_input = _base_selector_input(base, decision_context)
            return {
                "status": "M_CONTRIBUTOR_UNAVAILABLE",
                "selector_input": selector_input,
                "private_trace_sidecar": {
                    "mode": "FAIL_CLOSED_BASE_ONLY",
                    "decision_id": decision_context["decision_id"],
                    "actor_id": decision_context["actor_id"],
                    "policy_hash": self.policy_hash,
                    "input_commitment_sha256": sha256_json(
                        {
                            "memory_events": memories,
                            "perceived_source_events": perceptions,
                            "ordinary_cause_records": causes,
                        }
                    ),
                },
                "error": {"code": "M_ADAPTER_REJECTED", "exception_type": type(exc).__name__},
            }
