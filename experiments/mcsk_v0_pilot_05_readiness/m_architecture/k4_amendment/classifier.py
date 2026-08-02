#!/usr/bin/env python3
"""Pure, result-neutral classifier for the Pilot05 M scoped K4 amendment.

This module reads only the two mappings supplied by the caller. It does not
load repository files, generate evidence, select support, or execute a batch.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence


class ClassificationError(ValueError):
    """Raised when an input is malformed rather than scientifically adverse."""


EXPECTED_SCHEMA = "mcsk-v0-pilot-05-k4-m-scoped-falsifier-rule-v1"
EXPECTED_AMENDMENT_ID = "K4-M-SCOPED-CONDITIONAL-FALSIFIER-2026-07-20-A1"
EXPECTED_STATUS = "EFFECTIVE_OWNER_AUTHORIZED_SCOPED_OVERLAY"
EXPECTED_BASE_VERSION = "MCSK-ORC-2026-07-15-r7"
EXPECTED_BASE_K4_SHA256 = "c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02"
EXPECTED_OWNER_SHA256 = "0839fca6557ea6457b4d367d668bd6e96a904b695bf84410d3c234abe1fdbfd1"
EXPECTED_TARGET = "M"
EXPECTED_PILOT_SCOPE = "FUTURE_PILOT05_ONLY"
EXPECTED_EVIDENCE_CLASS = "FUTURE_PILOT05_M_EMPIRICAL_FROZEN_BATCH"
EXPECTED_CONSUMER = "join_source_memory_with_fixed_q"
EXPECTED_ENDPOINT = "M-FIXED-Q-CONSUMER-ACTIVE-CANDIDATE-SEMANTIC-DELTA"
EXPECTED_STAGE = "FIRST_Q_ON_CANDIDATE_BOUNDARY_PRE_RANDOM_PRE_SELECTION"
EXPECTED_FIELDS = (
    "signature",
    "primitives",
    "operation_intent",
    "local_change",
    "expected_observable",
    "target_actor_id",
)
EXPECTED_INTEGRITY_GATES = (
    "AMENDMENT_AND_SUPPORT_IDENTITY_FROZEN",
    "NO_POST_HOC_UNIT_OR_ENDPOINT_SELECTION",
    "ENDPOINT_IDENTITY_FROZEN",
    "EXACT_PREDECLARED_UNIT_INVENTORY",
    "CONTAMINATION_DISCLOSURE_COMPLETE",
    "RAW_INVENTORY_AND_REPORTING_INTEGRITY",
)
EXPECTED_SUPPORT_GATES = (
    "UNIQUE_SOURCE_IDENTITY_INTERVENTION",
    "FIXED_Q_EQUALITY",
    "SOURCE_STATE_MANIPULATION_SUCCEEDED",
    "NAMED_CONSUMER_TRACE_OBSERVED",
    "INDEPENDENT_ENDPOINT_SENSITIVITY_PASSED",
    "NO_SOURCE_CONTAMINATION",
    "ADMISSION_SUPPORTED",
    "THRESHOLD_HANDLING_SUPPORTED",
    "RANDOM_DEPENDENCE_ACCOUNTED",
    "COMPLETE_PREDECLARED_ELIGIBLE_UNITS",
)
EXPECTED_OUTCOMES = {
    "M_FALSIFIED_WITHIN_SUPPORT",
    "M_NOT_FALSIFIED_WITHIN_SUPPORT",
    "INCONCLUSIVE",
    "INVALID",
}


def _require_mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ClassificationError(f"{label} must be a mapping")
    return value


def _validate_authoritative_rule(rule: Mapping[str, Any]) -> None:
    """Reject caller-supplied rule drift before any evidence is classified."""

    if rule.get("schema_version") != EXPECTED_SCHEMA:
        raise ClassificationError("rule schema identity drift")
    if rule.get("amendment_id") != EXPECTED_AMENDMENT_ID:
        raise ClassificationError("rule amendment identity drift")
    if rule.get("status") != EXPECTED_STATUS:
        raise ClassificationError("rule is not the effective scoped overlay")

    authority = _require_mapping(rule.get("authority"), "rule.authority")
    if authority.get("owner_authorization_sha256") != EXPECTED_OWNER_SHA256:
        raise ClassificationError("rule Owner authority binding drift")
    base = _require_mapping(rule.get("base_contract"), "rule.base_contract")
    if (
        base.get("version") != EXPECTED_BASE_VERSION
        or base.get("sha256") != EXPECTED_BASE_K4_SHA256
    ):
        raise ClassificationError("rule r7 base binding drift")

    scope = _require_mapping(rule.get("scope"), "rule.scope")
    if (
        scope.get("primary_target") != EXPECTED_TARGET
        or scope.get("pilot_scope") != EXPECTED_PILOT_SCOPE
        or scope.get("eligible_evidence_class") != EXPECTED_EVIDENCE_CLASS
        or scope.get("q_status") != "DEFERRED_UNCHANGED"
        or scope.get("p_status") != "DEFERRED_UNCHANGED"
        or scope.get("pilot04_status") != "HISTORICAL_OFFICIAL_INCONCLUSIVE_UNCHANGED"
        or scope.get("synthetic_architecture_fixture_eligible") is not False
    ):
        raise ClassificationError("rule scope drift")

    precedence = _require_mapping(rule.get("precedence"), "rule.precedence")
    if (
        precedence.get("mode") != "SCOPED_OVERLAY"
        or precedence.get("version_effect") != "NO_R7_BYTE_REWRITE_AND_NO_FULL_R8_BASELINE"
    ):
        raise ClassificationError("rule precedence drift")

    gates = _require_mapping(rule.get("gate_contract"), "rule.gate_contract")
    if tuple(gates.get("integrity_gate_ids", [])) != EXPECTED_INTEGRITY_GATES:
        raise ClassificationError("rule integrity gate inventory drift")
    if tuple(gates.get("support_gate_ids", [])) != EXPECTED_SUPPORT_GATES:
        raise ClassificationError("rule support gate inventory drift")
    if set(gates.get("status_values", [])) != {"PASS", "NOT_PROVED", "BREACH"}:
        raise ClassificationError("rule gate status contract drift")

    endpoint = _require_mapping(
        rule.get("authorized_endpoint_contract"),
        "rule.authorized_endpoint_contract",
    )
    if (
        endpoint.get("consumer_id") != EXPECTED_CONSUMER
        or endpoint.get("endpoint_ids") != [EXPECTED_ENDPOINT]
        or endpoint.get("stage") != EXPECTED_STAGE
        or tuple(endpoint.get("projection_fields", [])) != EXPECTED_FIELDS
        or endpoint.get("caller_supplied_delta_forbidden") is not True
        or endpoint.get("candidate_id_or_lineage_proxy_forbidden") is not True
        or endpoint.get("later_endpoint_requires_separate_qualification_and_authority") is not True
    ):
        raise ClassificationError("rule authorized endpoint drift")

    matrix = _require_mapping(rule.get("endpoint_matrix_contract"), "rule.endpoint_matrix_contract")
    if (
        matrix.get("nonempty_support_required") is not True
        or matrix.get("exact_unit_inventory_required") is not True
        or matrix.get("exact_endpoint_inventory_per_unit_required") is not True
        or matrix.get("eligible_required_for_every_unit") is not True
        or matrix.get("consumer_active_required_for_every_unit") is not True
        or matrix.get("endpoint_delta_type") != "DERIVED_FROM_PROJECTION_SHA256_INEQUALITY"
        or matrix.get("post_hoc_threshold_or_endpoint_selection_forbidden") is not True
    ):
        raise ClassificationError("rule endpoint matrix contract drift")

    outcomes = _require_mapping(rule.get("outcomes"), "rule.outcomes")
    if set(outcomes) != EXPECTED_OUTCOMES:
        raise ClassificationError("rule outcome inventory drift")
    boundary = _require_mapping(rule.get("authorization_boundary"), "rule.authorization_boundary")
    if (
        any(
            boundary.get(key) is not False
            for key in (
                "pilot05_proposal_authorized",
                "pilot05_preregistration_authorized",
                "pilot05_formal_execution_authorized",
                "production_implementation_authorized",
            )
        )
        or boundary.get("current_empirical_m_verdict") != "NOT_AVAILABLE_NO_PILOT05_BATCH"
    ):
        raise ClassificationError("rule authorization boundary drift")


def _require_exact_gate_map(
    value: Any,
    expected_ids: Sequence[str],
    label: str,
    allowed_statuses: set[str],
) -> dict[str, str]:
    gates = _require_mapping(value, label)
    if set(gates) != set(expected_ids):
        raise ClassificationError(f"{label} inventory drift")
    normalized: dict[str, str] = {}
    for gate_id in expected_ids:
        status = gates[gate_id]
        if not isinstance(status, str) or status not in allowed_statuses:
            raise ClassificationError(f"{label}.{gate_id} has invalid status")
        normalized[gate_id] = status
    return normalized


def _identifier_list(value: Any, label: str) -> list[str]:
    if not isinstance(value, list):
        raise ClassificationError(f"{label} must be a list")
    if not value:
        return []
    if any(not isinstance(item, str) or not item for item in value):
        raise ClassificationError(f"{label} must contain nonempty strings")
    if len(set(value)) != len(value):
        raise ClassificationError(f"{label} contains duplicates")
    return list(value)


def _projection_sha256(value: Any, label: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise ClassificationError(f"{label} must be a lowercase SHA-256")
    return value


def _outcome(
    verdict: str,
    reason_codes: Sequence[str],
    evaluated_units: int = 0,
    evaluated_endpoints: int = 0,
) -> dict[str, Any]:
    return {
        "verdict": verdict,
        "claim_scope": "M_WITHIN_PREDECLARED_FUTURE_PILOT05_SUPPORT",
        "reason_codes": list(reason_codes),
        "evaluated_units": evaluated_units,
        "evaluated_endpoints": evaluated_endpoints,
        "global_m_claim": False,
        "q_or_p_claim": False,
        "social_meaning_claim": False,
    }


def classify(evidence: Mapping[str, Any], rule: Mapping[str, Any]) -> dict[str, Any]:
    """Classify one already-frozen evidence package under the scoped rule."""

    evidence = _require_mapping(evidence, "evidence")
    rule = _require_mapping(rule, "rule")
    _validate_authoritative_rule(rule)

    integrity_ids = list(EXPECTED_INTEGRITY_GATES)
    support_ids = list(EXPECTED_SUPPORT_GATES)
    integrity = _require_exact_gate_map(
        evidence.get("integrity_gates"),
        integrity_ids,
        "integrity_gates",
        {"PASS", "NOT_PROVED", "BREACH"},
    )
    support = _require_exact_gate_map(
        evidence.get("support_gates"),
        support_ids,
        "support_gates",
        {"PASS", "NOT_PROVED"},
    )

    scope_mismatches: list[str] = []
    if evidence.get("amendment_id") != EXPECTED_AMENDMENT_ID:
        scope_mismatches.append("AMENDMENT_ID_MISMATCH")
    if evidence.get("target") != EXPECTED_TARGET:
        scope_mismatches.append("TARGET_OUT_OF_SCOPE")
    if evidence.get("pilot_scope") != EXPECTED_PILOT_SCOPE:
        scope_mismatches.append("PILOT_SCOPE_OUT_OF_SCOPE")
    if evidence.get("evidence_class") != EXPECTED_EVIDENCE_CLASS:
        scope_mismatches.append("EVIDENCE_CLASS_NOT_ELIGIBLE")
    if scope_mismatches:
        return _outcome("INVALID", scope_mismatches)

    breaches = [gate_id for gate_id in integrity_ids if integrity[gate_id] == "BREACH"]
    if breaches:
        return _outcome("INVALID", [f"INTEGRITY_BREACH:{gate_id}" for gate_id in breaches])

    unproved = [gate_id for gate_id in integrity_ids if integrity[gate_id] == "NOT_PROVED"]
    unproved.extend(gate_id for gate_id in support_ids if support[gate_id] == "NOT_PROVED")
    if unproved:
        return _outcome("INCONCLUSIVE", [f"NOT_PROVED:{gate_id}" for gate_id in unproved])

    unit_ids = _identifier_list(evidence.get("predeclared_unit_ids"), "predeclared_unit_ids")
    endpoint_ids = _identifier_list(evidence.get("predeclared_endpoint_ids"), "predeclared_endpoint_ids")
    if not unit_ids or not endpoint_ids:
        return _outcome("INVALID", ["ALL_PASS_WITH_EMPTY_PREDECLARED_SUPPORT"])
    authorized_endpoint_ids = [EXPECTED_ENDPOINT]
    if endpoint_ids != authorized_endpoint_ids:
        return _outcome("INVALID", ["ENDPOINT_OUTSIDE_AUTHORIZED_CONTRACT"])

    units = evidence.get("units")
    if not isinstance(units, list):
        raise ClassificationError("units must be a list")
    if any(not isinstance(unit, Mapping) for unit in units):
        raise ClassificationError("each unit must be a mapping")
    actual_ids = [unit.get("unit_id") for unit in units]
    if any(not isinstance(unit_id, str) or not unit_id for unit_id in actual_ids):
        raise ClassificationError("each unit_id must be a nonempty string")
    if len(set(actual_ids)) != len(actual_ids) or set(actual_ids) != set(unit_ids):
        return _outcome("INVALID", ["ALL_PASS_UNIT_INVENTORY_CONTRADICTION"])

    delta_count = 0
    for unit in units:
        if set(unit) != {"unit_id", "eligible", "consumer_active", "endpoint_observations"}:
            return _outcome("INVALID", ["ALL_PASS_UNIT_SCHEMA_CONTRADICTION"])
        if unit.get("eligible") is not True:
            return _outcome("INVALID", ["ALL_PASS_ELIGIBILITY_CONTRADICTION"])
        if unit.get("consumer_active") is not True:
            return _outcome("INVALID", ["ALL_PASS_CONSUMER_ACTIVITY_CONTRADICTION"])
        observations = unit.get("endpoint_observations")
        if not isinstance(observations, Mapping) or set(observations) != set(endpoint_ids):
            return _outcome("INVALID", ["ALL_PASS_ENDPOINT_INVENTORY_CONTRADICTION"])
        for endpoint_id in endpoint_ids:
            observation = _require_mapping(
                observations[endpoint_id],
                f"endpoint_observations.{endpoint_id}",
            )
            if set(observation) != {"left_projection_sha256", "right_projection_sha256"}:
                return _outcome("INVALID", ["ALL_PASS_OBSERVATION_SCHEMA_CONTRADICTION"])
            left = _projection_sha256(
                observation["left_projection_sha256"],
                f"{endpoint_id}.left_projection_sha256",
            )
            right = _projection_sha256(
                observation["right_projection_sha256"],
                f"{endpoint_id}.right_projection_sha256",
            )
            delta_count += int(left != right)

    evaluated_endpoints = len(unit_ids) * len(endpoint_ids)
    if delta_count:
        return _outcome(
            "M_NOT_FALSIFIED_WITHIN_SUPPORT",
            ["AT_LEAST_ONE_PREDECLARED_ENDPOINT_DELTA"],
            len(unit_ids),
            evaluated_endpoints,
        )
    return _outcome(
        "M_FALSIFIED_WITHIN_SUPPORT",
        ["ALL_PREDECLARED_ENDPOINT_DELTAS_ZERO"],
        len(unit_ids),
        evaluated_endpoints,
    )
