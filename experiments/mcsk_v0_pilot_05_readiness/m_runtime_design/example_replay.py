"""Replay the two-phase M reference example without turning it into evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from reference_runtime import (
    DEFAULT_POLICY,
    RuntimeContractError,
    assemble_decision_envelope,
    canonical_json_bytes,
    form_source_memory_event,
    load_json_strict,
    reduce_source_memory_events,
    sha256_json,
    validate_consumer_policy,
)


PACKAGE_ROOT = Path(__file__).resolve().parent
DEFAULT_SESSION = PACKAGE_ROOT / "example-session.json"
SESSION_FIELDS = {"schema_version", "scenario_id", "variants", "confirmation", "expected"}
VARIANT_FIELDS = {"perceived_source_event", "priority_u64"}
CONFIRMATION_FIELDS = {"base_candidates", "decision_context", "current_q_trace"}
EXPECTED_FIELDS = {
    "identified_source_signatures",
    "identity_unknown_signatures",
    "candidate_semantic_delta",
    "selection_status",
    "world_mutation_status",
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeContractError(message)


def _exact(value: Mapping[str, Any], expected: set[str], label: str) -> None:
    _require(isinstance(value, Mapping), f"{label} must be an object")
    drift = sorted(set(value) ^ expected)
    _require(not drift, f"{label} field drift: {drift}")


def _round_trip(value: Any) -> Any:
    """Represent the persistence boundary between T0 formation and current Q."""

    return json.loads(canonical_json_bytes(value).decode("utf-8"))


def _signatures(selector_input: Mapping[str, Any]) -> list[str]:
    return sorted(candidate["signature"] for candidate in selector_input["candidate_semantic_projection"])


def run_reference_session(
    session: Mapping[str, Any],
    consumer_policy: Mapping[str, Any],
) -> dict[str, Any]:
    validate_consumer_policy(consumer_policy)
    _exact(session, SESSION_FIELDS, "reference session")
    _require(session["schema_version"] == "echo-reforged-m-reference-session-v1", "unsupported session schema")
    _require(isinstance(session["scenario_id"], str) and bool(session["scenario_id"].strip()), "scenario_id required")
    variants = session["variants"]
    _require(isinstance(variants, Mapping), "variants must be an object")
    _require(set(variants) == {"identified_source", "identity_unknown"}, "reference variant inventory drift")
    confirmation = session["confirmation"]
    _exact(confirmation, CONFIRMATION_FIELDS, "confirmation")
    expected = session["expected"]
    _exact(expected, EXPECTED_FIELDS, "expected")
    input_before = sha256_json(session)
    outputs: dict[str, Any] = {}
    for variant_name in sorted(variants):
        variant = variants[variant_name]
        _exact(variant, VARIANT_FIELDS, f"variant.{variant_name}")
        formation = form_source_memory_event(
            variant["perceived_source_event"],
            variant["priority_u64"],
            consumer_policy,
        )
        memory_events = [] if formation is None else [formation]
        formed_states = reduce_source_memory_events(
            memory_events,
            [variant["perceived_source_event"]],
            [],
            variant["perceived_source_event"]["observer_actor_id"],
            variant["perceived_source_event"]["perceived_tick"],
            consumer_policy,
        )
        retained_snapshot = _round_trip(formed_states)
        persisted_memory_events = _round_trip(memory_events)
        persisted_perceptions = _round_trip([variant["perceived_source_event"]])
        endpoint = assemble_decision_envelope(
            confirmation["base_candidates"],
            confirmation["decision_context"],
            confirmation["current_q_trace"],
            persisted_memory_events,
            persisted_perceptions,
            [],
            consumer_policy,
        )
        outputs[variant_name] = {
            "formation_status": "FORMED" if formation is not None else "SOURCE_IDENTITY_UNKNOWN_NO_FORMATION",
            "memory_event_count": len(memory_events),
            "retained_state_count": len(retained_snapshot),
            "retained_snapshot_sha256": sha256_json(retained_snapshot),
            "endpoint": endpoint,
        }
    identified = outputs["identified_source"]["endpoint"]
    unknown = outputs["identity_unknown"]["endpoint"]
    identified_selector = identified["selector_input"]
    unknown_selector = unknown["selector_input"]
    identified_sidecar = identified["private_trace_sidecar"]
    unknown_sidecar = unknown["private_trace_sidecar"]
    assessment = {
        "same_current_q": identified_sidecar["current_q_trace_sha256"] == unknown_sidecar["current_q_trace_sha256"],
        "same_decision_context": identified_sidecar["decision_context_sha256"] == unknown_sidecar["decision_context_sha256"],
        "candidate_semantic_delta": (
            identified_selector["candidate_semantic_projection_sha256"]
            != unknown_selector["candidate_semantic_projection_sha256"]
        ),
        "identified_source_signatures": _signatures(identified_selector),
        "identity_unknown_signatures": _signatures(unknown_selector),
    }
    expected_checks = {
        "identified_source_signatures": (
            assessment["identified_source_signatures"] == sorted(expected["identified_source_signatures"])
        ),
        "identity_unknown_signatures": (
            assessment["identity_unknown_signatures"] == sorted(expected["identity_unknown_signatures"])
        ),
        "candidate_semantic_delta": assessment["candidate_semantic_delta"] is expected["candidate_semantic_delta"],
        "same_current_q": assessment["same_current_q"] is True,
        "same_decision_context": assessment["same_decision_context"] is True,
        "selection_not_started": all(
            output["endpoint"]["private_trace_sidecar"]["selection_status"] == expected["selection_status"]
            for output in outputs.values()
        ),
        "world_mutation_not_started": all(
            output["endpoint"]["private_trace_sidecar"]["world_mutation_status"] == expected["world_mutation_status"]
            for output in outputs.values()
        ),
    }
    input_after = sha256_json(session)
    expected_checks["input_unchanged"] = input_before == input_after
    failed = sorted(name for name, passed in expected_checks.items() if not passed)
    return {
        "schema_version": "echo-reforged-m-reference-session-result-v1",
        "scenario_id": session["scenario_id"],
        "verdict": "PASS" if not failed else "FAIL",
        "evidence_boundary": "REFERENCE_DEMONSTRATION_ONLY_NOT_EMPIRICAL_M_EVIDENCE",
        "checks": expected_checks,
        "failed_checks": failed,
        "assessment": assessment,
        "variants": outputs,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", type=Path, default=DEFAULT_SESSION)
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    parser.add_argument("--require-pass", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        result = run_reference_session(
            load_json_strict(args.session.resolve()),
            load_json_strict(args.policy.resolve()),
        )
    except (OSError, RuntimeContractError, ValueError) as exc:
        print(json.dumps({"verdict": "FAIL", "error": str(exc)}, ensure_ascii=False, sort_keys=True, indent=2))
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result["verdict"] == "PASS" or not args.require_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
