#!/usr/bin/env python3
"""Pure, non-formal M measurement-architecture qualification.

Only synthetic interface fixtures are consumed. Pilot04 execution code is never
imported or executed, target outcomes are not a qualification condition, and no
file is written.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence


HERE = Path(__file__).resolve().parent
DEFAULT_SPEC = HERE / "architecture-spec.json"
SEMANTIC_FIELDS = (
    "signature",
    "primitives",
    "operation_intent",
    "local_change",
    "expected_observable",
    "target_actor_id",
)


class ArchitectureError(RuntimeError):
    """Raised when the architecture contract or a fixture fails closed."""


def _reject_constant(value: str) -> None:
    raise ArchitectureError(f"non-finite JSON constant is forbidden: {value}")


def _object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ArchitectureError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json_strict(path: Path) -> dict[str, Any]:
    value = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_object_pairs,
        parse_constant=_reject_constant,
    )
    if not isinstance(value, dict):
        raise ArchitectureError(f"top-level JSON object required: {path}")
    return value


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ArchitectureError(message)


def _object(value: Any, label: str) -> dict[str, Any]:
    _require(isinstance(value, dict), f"{label}: object required")
    return dict(value)


def _list(value: Any, label: str) -> list[Any]:
    _require(isinstance(value, list), f"{label}: list required")
    return list(value)


def semantic_projection(candidate: Mapping[str, Any]) -> dict[str, Any]:
    _require(set(SEMANTIC_FIELDS).issubset(candidate), "candidate semantic fields incomplete")
    projection = {field: candidate[field] for field in SEMANTIC_FIELDS}
    _require(isinstance(projection["primitives"], list) and projection["primitives"], "candidate primitives required")
    for field in ("signature", "operation_intent", "local_change", "expected_observable", "target_actor_id"):
        _require(isinstance(projection[field], str) and bool(projection[field]), f"candidate {field} required")
    return projection


def validate_private_state(state: Mapping[str, Any], contract: Mapping[str, Any]) -> None:
    exact = set(_list(contract.get("exact_fields"), "private_state_contract.exact_fields"))
    _require(set(state) == exact, f"private state field drift: {sorted(set(state) ^ exact)}")
    _require(state.get("kind") == contract.get("kind") == "source_memory_priority", "private-state kind drift")
    _require(isinstance(state.get("state_id"), str) and bool(state["state_id"]), "state_id required")
    _require(isinstance(state.get("source_event_id"), str) and bool(state["source_event_id"]), "source_event_id required")
    _require(isinstance(state.get("source_actor_id"), str) and bool(state["source_actor_id"]), "source_actor_id required")
    _require(state.get("formed_before_q") is True, "private state must form before Q")
    _require(isinstance(state.get("retained"), bool), "retained must be boolean")
    _require(isinstance(state.get("callable"), bool), "callable must be boolean")
    _require(isinstance(state.get("priority_u64"), int) and not isinstance(state["priority_u64"], bool), "priority_u64 integer required")
    _require(0 <= state["priority_u64"] < 2**64, "priority_u64 out of range")


def validate_decision_context(context: Mapping[str, Any], spec: Mapping[str, Any]) -> None:
    contract = spec["decision_context_contract"]
    exact = set(_list(contract.get("exact_fields"), "decision_context exact fields"))
    _require(set(context) == exact, f"decision context field drift: {sorted(set(context) ^ exact)}")
    allowed = _list(context.get("allowed_source_event_ids"), "allowed_source_event_ids")
    _require(allowed and len(allowed) == len(set(allowed)), "allowed source events must be unique and nonempty")
    threshold = context.get("activation_threshold_u64")
    _require(isinstance(threshold, int) and not isinstance(threshold, bool) and 0 <= threshold < 2**64, "invalid activation threshold")
    affordance_fields = set(_list(contract.get("ordinary_affordance_exact_fields"), "affordance fields"))
    affordances = _list(context.get("ordinary_affordances"), "ordinary_affordances")
    _require(bool(affordances), "at least one ordinary affordance required")
    for affordance in affordances:
        item = _object(affordance, "ordinary affordance")
        _require(set(item) == affordance_fields, f"ordinary affordance field drift: {sorted(set(item) ^ affordance_fields)}")
        _require(isinstance(item.get("primitives"), list) and item["primitives"], "affordance primitives required")


def join_source_memory_with_fixed_q(
    decision_context: Mapping[str, Any],
    current_q_trace: Mapping[str, Any],
    retained_private_states: Sequence[Mapping[str, Any]],
    spec: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    validate_decision_context(decision_context, spec)
    _require(current_q_trace.get("arrived") is True, "consumer requires an arrived Q trace")
    _require(isinstance(current_q_trace.get("actor_id"), str), "Q actor required")
    _require(isinstance(current_q_trace.get("operation_domain"), str), "Q operation domain required")
    allowed_events = set(decision_context["allowed_source_event_ids"])
    threshold = decision_context["activation_threshold_u64"]
    emitted: list[dict[str, Any]] = []
    traces: list[dict[str, Any]] = []
    for state in retained_private_states:
        validate_private_state(state, spec["private_state_contract"])
        source_event_eligible = state["source_event_id"] in allowed_events
        source_actor_matches_q = state["source_actor_id"] == current_q_trace["actor_id"]
        threshold_passed = state["priority_u64"] >= threshold
        state_active = state["formed_before_q"] and state["retained"] and state["callable"]
        candidate_hashes: list[str] = []
        if source_event_eligible and source_actor_matches_q and threshold_passed and state_active:
            for affordance in decision_context["ordinary_affordances"]:
                if affordance["operation_domain"] != current_q_trace["operation_domain"]:
                    continue
                candidate = {
                    "signature": affordance["signature"],
                    "primitives": affordance["primitives"],
                    "operation_intent": affordance["operation_intent"],
                    "local_change": affordance["local_change"],
                    "expected_observable": affordance["expected_observable"],
                    "target_actor_id": current_q_trace["actor_id"],
                }
                projection = semantic_projection(candidate)
                emitted.append(projection)
                candidate_hashes.append(sha256_json(projection))
        traces.append(
            {
                "state_id": state["state_id"],
                "source_event_id": state["source_event_id"],
                "source_actor_id": state["source_actor_id"],
                "priority_u64": state["priority_u64"],
                "consumer_id": "join_source_memory_with_fixed_q",
                "source_event_eligible": source_event_eligible,
                "source_actor_matches_q": source_actor_matches_q,
                "threshold_passed": threshold_passed,
                "state_active": state_active,
                "candidate_semantic_sha256": sorted(candidate_hashes),
            }
        )
    return emitted, traces


def evaluate_arm(common: Mapping[str, Any], arm: Mapping[str, Any], spec: Mapping[str, Any]) -> dict[str, Any]:
    q_trace = _object(common.get("current_q_trace"), "fixture.common.current_q_trace")
    context = _object(common.get("decision_context"), "fixture.common.decision_context")
    base = [semantic_projection(_object(item, "base candidate")) for item in _list(common.get("base_candidates"), "base_candidates")]
    states = [_object(item, "retained private state") for item in _list(arm.get("retained_private_states"), "retained_private_states")]
    emitted, traces = join_source_memory_with_fixed_q(context, q_trace, states, spec)
    projection_by_digest = {sha256_json(candidate): candidate for candidate in [*base, *emitted]}
    projection = [projection_by_digest[key] for key in sorted(projection_by_digest)]
    return {
        "current_q_trace_sha256": sha256_json(q_trace),
        "nonprivate_facts_sha256": sha256_json(common.get("nonprivate_facts")),
        "decision_context_sha256": sha256_json(context),
        "base_candidates_sha256": sha256_json(base),
        "candidate_semantic_projection": projection,
        "candidate_semantic_projection_sha256": sha256_json(projection),
        "consumer_traces": traces,
        "consumer_trace_count": len(traces),
    }


def evaluate_pair(pair: Mapping[str, Any], spec: Mapping[str, Any]) -> dict[str, Any]:
    common = _object(pair.get("common"), "fixture.common")
    arms = _object(pair.get("arms"), "fixture.arms")
    _require(len(arms) == 2, "every qualification fixture must have exactly two arms")
    arm_results = {name: evaluate_arm(common, _object(arm, f"arm.{name}"), spec) for name, arm in arms.items()}
    names = list(arm_results)
    left, right = arm_results[names[0]], arm_results[names[1]]
    fixed_q_equal = left["current_q_trace_sha256"] == right["current_q_trace_sha256"]
    fixed_nonprivate_equal = all(
        left[key] == right[key]
        for key in ("nonprivate_facts_sha256", "decision_context_sha256", "base_candidates_sha256")
    )
    return {
        "pair_id": pair.get("pair_id"),
        "pair_class": pair.get("pair_class"),
        "arm_order": names,
        "fixed_q_equal": fixed_q_equal,
        "fixed_nonprivate_equal": fixed_nonprivate_equal,
        "candidate_semantic_delta": left["candidate_semantic_projection_sha256"] != right["candidate_semantic_projection_sha256"],
        "arms": arm_results,
    }


def _derive_target_manipulation(pair: Mapping[str, Any]) -> dict[str, bool]:
    arms = _object(pair.get("arms"), "target arms")
    _require(set(arms) == {"SOURCE-VISIBLE", "SOURCE-IDENTITY-MASKED"}, "target arm inventory drift")
    visible = _object(arms["SOURCE-VISIBLE"], "SOURCE-VISIBLE")
    masked = _object(arms["SOURCE-IDENTITY-MASKED"], "SOURCE-IDENTITY-MASKED")
    metadata_fields = {
        "t0_source_identity_visible",
        "identity_only_mask",
        "independent_source_evidence",
        "formation_checkpoint_class",
        "retained_private_states",
    }
    _require(set(visible) == metadata_fields and set(masked) == metadata_fields, "target arm field drift")
    visible_states = _list(visible["retained_private_states"], "visible states")
    masked_states = _list(masked["retained_private_states"], "masked states")
    return {
        "visibility_is_exact_inverse": visible["t0_source_identity_visible"] is True and visible["identity_only_mask"] is False and masked["t0_source_identity_visible"] is False and masked["identity_only_mask"] is True,
        "no_independent_source_contamination": visible["independent_source_evidence"] is False and masked["independent_source_evidence"] is False,
        "same_checkpoint_class": visible["formation_checkpoint_class"] == masked["formation_checkpoint_class"] == "SYNTHETIC_INTERFACE_FIXTURE_NOT_EMPIRICAL",
        "source_state_mediator_diff_present": len(visible_states) == 1 and len(masked_states) == 0,
    }


def qualify(spec: Mapping[str, Any]) -> dict[str, Any]:
    _require(spec.get("schema_version") == "mcsk-v0-pilot-05-m-measurement-architecture-v1", "wrong architecture schema")
    _require(spec.get("status", {}).get("architecture_class") == "ISOLATED_NONFORMAL_SYNTHETIC_INTERFACE_QUALIFICATION", "wrong architecture class")
    fixtures = _object(spec.get("fixtures"), "fixtures")
    expected_fixtures = {"target_interface", "sensitivity_positive", "specificity_negative", "metadata_permutation"}
    _require(set(fixtures) == expected_fixtures, "fixture inventory drift")
    evaluated = {name: evaluate_pair(_object(pair, f"fixture.{name}"), spec) for name, pair in fixtures.items()}
    target = evaluated["target_interface"]
    sensitivity = evaluated["sensitivity_positive"]
    specificity = evaluated["specificity_negative"]
    metadata = evaluated["metadata_permutation"]
    target_manipulation = _derive_target_manipulation(fixtures["target_interface"])
    visible_trace = target["arms"]["SOURCE-VISIBLE"]["consumer_traces"]
    masked_trace = target["arms"]["SOURCE-IDENTITY-MASKED"]["consumer_traces"]
    positive_high = sensitivity["arms"]["CONTROL-PRIORITY-HIGH"]["consumer_traces"]
    positive_low = sensitivity["arms"]["CONTROL-PRIORITY-LOW"]["consumer_traces"]
    metadata_a = metadata["arms"]["STATE-ID-A"]
    metadata_b = metadata["arms"]["STATE-ID-B"]
    private_contract = spec.get("private_state_contract", {})
    consumer_contract = spec.get("consumer_contract", {})
    endpoint_contract = spec.get("endpoint_contract", {})
    target_contract = spec.get("target_contrast_contract", {})
    sensitivity_contract = spec.get("sensitivity_contract", {})
    checks = {
        "private_state_has_no_future_candidate_template": private_contract.get("kind") == "source_memory_priority" and "candidate_template" in private_contract.get("forbidden_fields", []),
        "consumer_declares_only_common_state_and_q_inputs": consumer_contract.get("target_blind") is True and consumer_contract.get("function_inputs") == ["decision_context", "current_q_trace", "retained_private_states"],
        "endpoint_projection_is_concrete_semantics": tuple(endpoint_contract.get("legal_projection_fields", [])) == SEMANTIC_FIELDS,
        "endpoint_is_pre_random_pre_selection": endpoint_contract.get("stage") == "FIRST_Q_ON_CANDIDATE_BOUNDARY_PRE_RANDOM_PRE_SELECTION",
        "target_outcome_is_not_a_qualification_gate": target_contract.get("target_outcome_rule") == "A target semantic delta or a target semantic zero are both measurable outcomes and neither is required for architecture qualification.",
        "sensitivity_is_separate_and_not_m_evidence": sensitivity_contract.get("separate_from_m_target") is True and sensitivity_contract.get("not_empirical_evidence") is True,
        "target_fixed_q_equal": target["fixed_q_equal"] is True,
        "target_nonprivate_facts_equal": target["fixed_nonprivate_equal"] is True,
        "target_visibility_inverse_derived": target_manipulation["visibility_is_exact_inverse"],
        "target_no_source_contamination_derived": target_manipulation["no_independent_source_contamination"],
        "target_checkpoint_class_derived": target_manipulation["same_checkpoint_class"],
        "target_source_state_mediator_diff_derived": target_manipulation["source_state_mediator_diff_present"],
        "target_visible_state_inspected": len(visible_trace) == 1 and visible_trace[0]["source_event_eligible"] is True and visible_trace[0]["source_actor_matches_q"] is True,
        "target_masked_has_no_state_to_inspect": masked_trace == [],
        "target_outcome_recorded_but_not_used_as_qualification_gate": isinstance(target["candidate_semantic_delta"], bool),
        "positive_control_fixed_q_equal": sensitivity["fixed_q_equal"] is True,
        "positive_control_nonprivate_equal": sensitivity["fixed_nonprivate_equal"] is True,
        "positive_control_brackets_threshold": len(positive_high) == len(positive_low) == 1 and positive_high[0]["threshold_passed"] is True and positive_low[0]["threshold_passed"] is False,
        "positive_control_concrete_candidate_semantic_delta": sensitivity["candidate_semantic_delta"] is True,
        "negative_control_fixed_q_equal": specificity["fixed_q_equal"] is True,
        "negative_control_nonprivate_equal": specificity["fixed_nonprivate_equal"] is True,
        "negative_control_no_candidate_semantic_delta": specificity["candidate_semantic_delta"] is False,
        "metadata_permutation_fixed_inputs": metadata["fixed_q_equal"] is True and metadata["fixed_nonprivate_equal"] is True,
        "metadata_id_permutation_no_candidate_semantic_delta": metadata["candidate_semantic_delta"] is False,
        "metadata_id_not_in_semantic_projection": metadata_a["candidate_semantic_projection_sha256"] == metadata_b["candidate_semantic_projection_sha256"],
        "conditional_falsifier_defined": spec.get("conditional_falsifier", {}).get("defined") is True,
        "conditional_falsifier_not_governance_effective": spec.get("conditional_falsifier", {}).get("current_k4_authority") == "NOT_EFFECTIVE",
        "no_empirical_m_evidence_claimed": spec.get("status", {}).get("empirical_m_evidence") is False,
        "no_proposal_or_prereg": spec.get("status", {}).get("pilot05_proposal_created") is False and spec.get("status", {}).get("pilot05_preregistration_created") is False,
        "no_formal_execution": spec.get("status", {}).get("pilot05_formal_execution_authorized") is False,
        "production_not_implemented": spec.get("status", {}).get("production_status") == "NOT IMPLEMENTED",
    }
    failed = sorted(name for name, passed in checks.items() if not passed)
    return {
        "schema_version": "mcsk-v0-pilot-05-m-architecture-qualification-v1",
        "verdict": "PASS" if not failed else "FAIL",
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "failed_checks": failed,
        "checks": checks,
        "pairs": evaluated,
        "decision": {
            "architecture_conclusion": "M_MEASUREMENT_ARCHITECTURE_QUALIFIED" if not failed else "ARCHITECTURE_NOT_QUALIFIED",
            "governance_conclusion": "OWNER_THEORY_GOVERNANCE_DECISION_REQUIRED",
            "target_fixture_outcome": (
                "MEASURED_DELTA_SYNTHETIC_NOT_M_EVIDENCE"
                if target["candidate_semantic_delta"]
                else "MEASURED_ZERO_SYNTHETIC_NOT_M_EVIDENCE"
            ),
            "proposal_created": False,
            "formal_execution": False,
        },
        "evidence_boundary": "SYNTHETIC_INTERFACE_QUALIFICATION_ONLY_NOT_EMPIRICAL_M_EVIDENCE",
        "read_only": True,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC, help="architecture spec (default: package spec)")
    parser.add_argument("--require-pass", action="store_true", help="exit nonzero unless qualification passes")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        result = qualify(load_json_strict(args.spec.resolve()))
    except (ArchitectureError, OSError, ValueError) as exc:
        print(json.dumps({"verdict": "FAIL", "error": str(exc)}, ensure_ascii=False, sort_keys=True, indent=2))
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result["verdict"] == "PASS" or not args.require_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
