"""Deterministic E5 artifact builders and all-or-nothing writer."""

from __future__ import annotations

import json
import os
import shutil
import stat
import sys
import tempfile
from collections import Counter, defaultdict
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .independent import (
    BATCH_ID,
    COMPARISON_EDGE_SPECS,
    COMPETITION_BLOCKS,
    COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT,
    COUNTERFACTUAL_STAGE_ORDER,
    E4_BATCH,
    EXPECTED_E4_LOGS,
    EXPECTED_F_LOGS,
    EXPECTED_F_RANDOM_ASSIGNMENTS,
    EXPECTED_F_UNIQUE_RANDOM_DRAWS,
    EXPECTED_R_LOGS,
    EXPECTED_R_RANDOM_ASSIGNMENTS,
    EXPECTED_R_UNIQUE_RANDOM_DRAWS,
    EXPECTED_RANDOM_SCALARS,
    EXPECTED_TOTAL_LOGS,
    EXPECTED_UNIQUE_RANDOM_DRAWS,
    F_BATCH,
    F_RANDOM_PURPOSES,
    F_SLOT_COUNT,
    F_TICKS,
    LIMITATION_ATTRIBUTION_CONTRACT,
    LIMITATION_ATTRIBUTIONS,
    PHYSICAL_BLOCKS,
    PROPAGATION_ACCEPTANCE_CONTRACT,
    PROPAGATION_FAMILY_SPECS,
    R_BATCH,
    R_RANDOM_PURPOSES,
    R_TAPE_COUNT,
    AuditFailure,
    AuditResult,
    _common_random_number_certificate,
    canonical_json,
    derive_f_master,
    derive_r_master,
    exact_formation_distribution_region,
    event_keyed_float,
    private_semantic_hash,
    random_scalar_certificate,
    semantic_private_state,
    sha256_file,
    sha256_json,
)


ARTIFACT_NAMES = (
    "codex-acceptance.json",
    "counterfactual-stage-contribution.json",
    "candidate-ledger.json",
    "hard-account-summary.json",
    "formation-distribution.json",
    "random-condition-index.json",
    "negative-gate-summary.json",
    "run-hash-index.json",
)
TRANSACTION_MARKER = ".e5-pilot-03.transaction.json"
E5_STAGE_PREFIX = ".e5-pilot-03-"


def _counter(values: list[str]) -> dict[str, int]:
    counts = Counter(values)
    return {key: counts.get(key, 0) for key in ("PASS", "FAIL", "INCONCLUSIVE", "NOT ENTERED")}


def _archive_completion_verdict(result: AuditResult) -> str:
    # ``audit_archive`` can only construct AuditResult after the exact raw
    # matrix, frozen bindings, batch summaries, first-batch baseline and E4
    # record structure have all been rebuilt.  Comparison FAIL rows are
    # mechanism/contract findings, not missing archive evidence.
    return "PASS"


def _mechanism_verdict(
    result: AuditResult,
    formation_artifact: Mapping[str, Any],
    propagation_coverage: Mapping[str, Any],
) -> str:
    if result.failures:
        return "FAIL"
    if formation_artifact.get("distribution_verdict") != "PASS":
        return "INCONCLUSIVE"
    if propagation_coverage.get("overall_verdict") == "FAIL":
        return "FAIL"
    if propagation_coverage.get("overall_verdict") != "PASS":
        return "INCONCLUSIVE"
    by_family: dict[str, list[str]] = defaultdict(list)
    for row in result.comparisons:
        family = str(row.get("family") or str(row.get("comparison", "")).split(":", 1)[0])
        if family != "R-STATIC-SUPERSET":
            by_family[family].append(str(row.get("verdict")))
    required = {"CF-14G", "AB-LABEL-02"}
    for family in required:
        entered = [value for value in by_family.get(family, []) if value != "NOT ENTERED"]
        if "FAIL" in entered:
            return "FAIL"
        if not entered or "INCONCLUSIVE" in entered:
            return "INCONCLUSIVE"
    return "PASS"


def _earliest_failure(result: AuditResult) -> Any:
    for row in result.failures:
        if isinstance(row.get("earliest_difference"), Mapping):
            return row["earliest_difference"]
        if isinstance(row.get("failure"), Mapping):
            return row["failure"]
    return None


def _earliest_limiting_point(
    result: AuditResult,
    formation_artifact: Mapping[str, Any],
    propagation_coverage: Mapping[str, Any] | None = None,
) -> Any:
    """Return the first evidentiary limit without relabeling it as a failure."""

    failure = _earliest_failure(result)
    if failure is not None:
        return {"classification": "FAIL", "point": failure}
    if formation_artifact.get("distribution_verdict") != "PASS":
        return {
            "classification": "INCONCLUSIVE",
            "stage": "formation",
            "reason": "observed_formation_tuple_outside_frozen_exact_region",
            "observed_tuple_NONE_MEM_ONLY_FWD": formation_artifact.get("observed_tuple_NONE_MEM_ONLY_FWD"),
        }

    required = (
        "CF-14G",
        "CF-14Q-request",
        "CF-14Q-clue",
        "AB-LABEL-02",
    )
    coverage_by_family = {
        str(row.get("family")): row
        for row in (propagation_coverage or {}).get("families", {}).values()
        if isinstance(row, Mapping)
    }
    for family in required:
        coverage_family = coverage_by_family.get(family)
        if coverage_family is not None:
            if coverage_family.get("family_verdict") == "PASS":
                continue
            limiting_stratum = next(
                (
                    row
                    for row in coverage_family.get("strata", [])
                    if isinstance(row, Mapping) and row.get("verdict") != "PASS"
                ),
                None,
            )
            if isinstance(limiting_stratum, Mapping):
                not_entered = limiting_stratum.get("verdict") == "NOT ENTERED"
                stage_counts = {
                    "trace": int(limiting_stratum.get("trace_pair_count", 0)),
                    "interpretation": int(limiting_stratum.get("interpretation_pair_count", 0)),
                    "candidate": int(limiting_stratum.get("candidate_pair_count", 0)),
                    "selection": int(limiting_stratum.get("selection_pair_count", 0)),
                    "attempt_operation": int(limiting_stratum.get("attempt_operation_pair_count", 0)),
                    "settlement_status": int(limiting_stratum.get("settlement_status_pair_count", 0)),
                }
                ordered_stages = tuple(stage_counts)
                first_missing = next((stage for stage in ordered_stages if stage_counts[stage] == 0), None)
                last_evidenced = None
                if first_missing is not None:
                    missing_index = ordered_stages.index(first_missing)
                    evidenced = [stage for stage in ordered_stages[:missing_index] if stage_counts[stage] > 0]
                    last_evidenced = evidenced[-1] if evidenced else None
                return {
                    "classification": "INCONCLUSIVE",
                    "stage": "R-entry" if not_entered else (first_missing or "same_pair_witness"),
                    "reason": "required_stratum_has_no_entered_pair" if not_entered else "entered_stratum_has_no_same_pair_propagation_witness",
                    "family": family,
                    "tape_index": limiting_stratum.get("tape_index"),
                    "physical_block": limiting_stratum.get("physical_block"),
                    "competition_block": limiting_stratum.get("competition_block"),
                    "entered_pair_count": limiting_stratum.get("entered_pair_count"),
                    "witness_pair_count": limiting_stratum.get("witness_pair_count"),
                    "last_evidenced_stage": None if not_entered else last_evidenced,
                    "first_missing_stage": None if not_entered else first_missing,
                    "first_missing_required_downstream_stage": None if not_entered else first_missing,
                    "stage_difference_counts": stage_counts,
                }
        rows = [
            row
            for row in result.comparisons
            if str(row.get("family") or str(row.get("comparison", "")).split(":", 1)[0]) == family
        ]
        entered = [row for row in rows if row.get("verdict") != "NOT ENTERED"]
        if not entered:
            return {
                "classification": "INCONCLUSIVE",
                "stage": "R-entry",
                "reason": "required_family_has_no_entered_pair",
                "family": family,
                "all_comparisons_not_entered": bool(result.comparisons)
                and all(row.get("verdict") == "NOT ENTERED" for row in result.comparisons),
            }
        inconclusive = next((row for row in entered if row.get("verdict") == "INCONCLUSIVE"), None)
        if inconclusive is not None:
            claims = inconclusive.get("claims", {})
            if isinstance(claims, Mapping) and claims.get("source_formation") == "INCONCLUSIVE":
                stage = "formation"
                reason = "required_source_formation_not_observed"
            elif isinstance(claims, Mapping) and claims.get("memory_recalled") == "INCONCLUSIVE":
                stage = "recall"
                reason = "required_recall_not_observed"
            else:
                stage = "candidate"
                reason = "entered_comparison_has_no_candidate_contribution"
            return {
                "classification": "INCONCLUSIVE",
                "stage": stage,
                "reason": reason,
                "family": family,
                "comparison_id": inconclusive.get("comparison_id"),
                "unique_variable": inconclusive.get("unique_variable"),
                "intervention_difference": inconclusive.get("intervention_difference"),
                "downstream_earliest_difference": inconclusive.get("downstream_earliest_difference"),
            }
    return None


def _repo_relative_manifest(result: AuditResult) -> str:
    declared_root = Path(str(result.manifest.get("experiment_root", "")))
    repo_root = result.experiment_root
    for _part in declared_root.parts:
        repo_root = repo_root.parent
    try:
        return result.manifest_path.relative_to(repo_root).as_posix()
    except ValueError as exc:
        raise AuditFailure("E5-MANIFEST-PATH", "acceptance manifest path is not repository-relative") from exc


def _formation_stage_status(
    source_formation: Mapping[str, Any],
    *,
    log: Mapping[str, Any] | None = None,
    admitted: bool = False,
) -> str:
    if admitted and isinstance(log, Mapping):
        start = semantic_private_state(log.get("start_private_state"))
        if start["prospective_fragments"]:
            return "MEMORY_AND_FWD_FORMED"
        if start["episodes"]:
            return "MEMORY_ONLY_FORMED"
        return "NO_FORMATION"
    if source_formation.get("prospective_tick") is not None:
        return "MEMORY_AND_FWD_FORMED"
    if source_formation.get("episode_tick") is not None:
        return "MEMORY_ONLY_FORMED"
    return "NO_FORMATION"


def _formation_mechanism_layer(formation: Mapping[str, Any]) -> dict[str, str]:
    eligibility = str(formation.get("eligibility"))
    if formation.get("source_arm") == "HID" or eligibility == "CONTROL_ONLY":
        return {
            "validation_verdict": "PASS",
            "mechanism_verdict": "NOT ENTERED",
            "mechanism_status": (
                "CONTROL_ONLY_MEMORY_FORMED"
                if formation.get("episode_tick") is not None
                else "CONTROL_ONLY_NO_FORMATION"
            ),
        }
    if eligibility == "NONE":
        return {
            "validation_verdict": "PASS",
            "mechanism_verdict": "INCONCLUSIVE",
            "mechanism_status": "NO_FORMATION",
        }
    return {
        "validation_verdict": "PASS",
        "mechanism_verdict": "PASS",
        "mechanism_status": "MEMORY_AND_FWD_FORMED" if eligibility == "FWD" else "MEMORY_ONLY_FORMED",
    }


def _recall_stage_status(log: Mapping[str, Any], admitted: bool, source_formation: Mapping[str, Any]) -> str:
    if not admitted:
        return "NOT_ENTERED"
    start = semantic_private_state(log.get("start_private_state"))
    if log.get("family") != "CF-15R" or not start["episodes"]:
        return "NOT_APPLICABLE"
    recalled = any(
        isinstance(row, Mapping) and row.get("kind") == "episodic_memory_recalled"
        for row in log.get("events", [])
    )
    return "RECALLED" if recalled else "NO_RECALL"


def _stage_outcome(log: Mapping[str, Any], admitted: bool, source_formation: Mapping[str, Any]) -> dict[str, Any]:
    formation = _formation_stage_status(source_formation, log=log, admitted=admitted)
    recall = _recall_stage_status(log, admitted, source_formation)
    cue = str(log.get("cue", "none"))
    if not admitted:
        trace = interpretation = "NOT_ENTERED"
    elif cue in {"request_on", "clue_on"}:
        trace = "TRACE_ACQUIRED"
        interpretation = "INTERPRETED"
    elif cue in {"request_off", "clue_off"}:
        trace = "TRACE_OCCLUDED"
        interpretation = "NO_INTERPRETATION"
    else:
        trace = interpretation = "NOT_APPLICABLE"
    common = {
        "formation": formation,
        "trace": trace,
        "interpretation": interpretation,
        "recall": recall,
        "validation_verdict": "PASS",
    }
    if not admitted:
        return {
            "classification": "NOT_ENTERED",
            **common,
            "candidate": "NOT_ENTERED",
            "selection": "NOT_ENTERED",
            "attempt_operation": "NOT_ENTERED",
            "settlement_status": "NOT_ENTERED",
        }
    related = [row for row in log.get("candidates", []) if isinstance(row, Mapping) and row.get("category") == "b_related"]
    selected = [row for row in related if row.get("selected") is True]
    settlements = [row for row in log.get("settlements", []) if isinstance(row, Mapping)]
    attempts = [row for row in log.get("attempts", []) if isinstance(row, Mapping)]
    if not related:
        return {"classification": "NO_RELEVANT_CANDIDATE", **common, "candidate": "NO_RELEVANT_CANDIDATE", "selection": "NOT_SELECTED", "attempt_operation": "NOT_ATTEMPTED", "settlement_status": "NOT_SETTLED"}
    if not selected:
        return {"classification": "CANDIDATE_NOT_SELECTED", **common, "candidate": "GENERATED", "selection": "NOT_SELECTED", "attempt_operation": "NOT_ATTEMPTED", "settlement_status": "NOT_SETTLED"}
    candidate_id = selected[0].get("candidate_id")
    candidate_attempts = [row for row in attempts if row.get("candidate_id") == candidate_id]
    attempt_ids = {row.get("attempt_id") for row in candidate_attempts}
    candidate_settlements = [row for row in settlements if row.get("candidate_id") == candidate_id or row.get("attempt_id") in attempt_ids]
    abandonment = next((row for row in candidate_settlements if row.get("status") == "ABANDONED_BEFORE_ATTEMPT"), None)
    if abandonment:
        return {"classification": "LEGAL_ABANDONMENT", **common, "candidate": "GENERATED", "selection": "SELECTED", "attempt_operation": "NOT_ATTEMPTED", "settlement_status": "LEGAL_ABANDONMENT"}
    failed = next((row for row in candidate_settlements if row.get("status") in {"PHYSICAL_FAILURE", "INTERRUPTED", "UNFINISHED"}), None)
    if failed:
        return {"classification": "ATTEMPT_FAILED", **common, "candidate": "GENERATED", "selection": "SELECTED", "attempt_operation": "ATTEMPTED" if candidate_attempts else "NOT_ATTEMPTED", "settlement_status": str(failed.get("status"))}
    success = next((row for row in candidate_settlements if row.get("status") in {"SUCCESS", "PARTIAL_SUCCESS"}), None)
    return {"classification": "PHYSICAL_COMPLETION" if success else "ATTEMPT_FAILED", **common, "candidate": "GENERATED", "selection": "SELECTED", "attempt_operation": "ATTEMPTED" if candidate_attempts else "NOT_ATTEMPTED", "settlement_status": str(success.get("status")) if success else "NOT_SETTLED"}


def build_candidate_ledger(result: AuditResult) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    outcomes: list[dict[str, Any]] = []
    for log in sorted(result.r_logs, key=lambda row: str(row.get("run_id", ""))):
        run_id = str(log["run_id"])
        admitted = result.derived_admission[run_id]
        slot = int(log["slot"])
        source_arm = str(log.get("source_arm", "VIS"))
        source_formation = result.formation[f"F{slot:02d}-{source_arm}"]
        outcomes.append({"run_id": run_id, **_stage_outcome(log, admitted, source_formation)})
        if not admitted:
            continue
        candidates = [row for row in log.get("candidates", []) if isinstance(row, Mapping)]
        attempts = [row for row in log.get("attempts", []) if isinstance(row, Mapping)]
        settlements = [row for row in log.get("settlements", []) if isinstance(row, Mapping)]
        for candidate in candidates:
            candidate_id = candidate.get("candidate_id")
            boundary = candidate.get("decision_boundary", 1)
            candidate_attempts = [dict(row) for row in attempts if row.get("candidate_id") == candidate_id]
            attempt_ids = {row.get("attempt_id") for row in candidate_attempts}
            candidate_settlements = [
                dict(row)
                for row in settlements
                if row.get("candidate_id") == candidate_id or row.get("attempt_id") in attempt_ids
            ]
            rows.append(
                {
                    "run_id": run_id,
                    "slot": log.get("slot"),
                    "tape_index": log.get("tape_index"),
                    "physical_block": log.get("physical_block"),
                    "competition_block": log.get("competition_block"),
                    "arm": log.get("arm"),
                    "family": log.get("family"),
                    "candidate_id": candidate_id,
                    "decision_boundary": boundary,
                    "signature": candidate.get("signature"),
                    "category": candidate.get("category"),
                    "parent_ids": candidate.get("parent_ids", []),
                    "parent_kinds": candidate.get("parent_kinds", []),
                    "parent_sequence": candidate.get("parent_sequence", []),
                    "local_change": candidate.get("local_change"),
                    "tension": candidate.get("tension"),
                    "tension_source_id": candidate.get("tension_source_id"),
                    "affordances": candidate.get("affordances", []),
                    "affordance_event_ids": candidate.get("affordance_event_ids", []),
                    "expected_observable": candidate.get("expected_observable"),
                    "selected": candidate.get("selected") is True,
                    "unselected_alternatives": [
                        other.get("signature")
                        for other in candidates
                        if other.get("decision_boundary", 1) == boundary and other.get("candidate_id") != candidate_id
                    ],
                    "attempts": candidate_attempts,
                    "settlements": candidate_settlements,
                }
            )
    classification_counts = Counter(row["classification"] for row in outcomes)
    stage_counts = {
        stage: dict(sorted(Counter(str(row[stage]) for row in outcomes).items()))
        for stage in (
            "formation",
            "trace",
            "interpretation",
            "recall",
            "candidate",
            "selection",
            "attempt_operation",
            "settlement_status",
        )
    }
    return {
        "schema_version": 3,
        "protocol_batch": BATCH_ID,
        "counterfactual_stage_order": list(COUNTERFACTUAL_STAGE_ORDER),
        "counterfactual_stage_contribution_contract": COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT,
        "counterfactual_stage_contribution_contract_sha256": sha256_json(COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT),
        "row_count": len(rows),
        "outcome_counts": dict(sorted(classification_counts.items())),
        "stage_counts": stage_counts,
        "stage_outcomes": outcomes,
        "rows": rows,
    }


def build_hard_account_summary(result: AuditResult) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for log in (*result.f_logs, *result.r_logs):
        run_id = str(log["run_id"])
        admitted = log.get("batch") == F_BATCH or result.derived_admission.get(run_id, False)
        if not admitted:
            continue
        account = log.get("hard_account", {})
        rows.append(
            {
                "run_id": run_id,
                "batch": log.get("batch"),
                "slot": log.get("slot"),
                "tape_index": log.get("tape_index"),
                "physical_block": log.get("physical_block"),
                "competition_block": log.get("competition_block"),
                "arm": log.get("arm", log.get("source_arm")),
                "hard_account_hash": sha256_json(account),
                "anchor_hash": sha256_json(log.get("anchors", {})),
                "private_semantic_hash": private_semantic_hash(log.get("private_state")),
                "population": account.get("population", {}).get("count") if isinstance(account, Mapping) else None,
                "object_count": len(account.get("objects", {})) if isinstance(account, Mapping) and isinstance(account.get("objects"), Mapping) else None,
                "route_open": account.get("route_open") if isinstance(account, Mapping) else None,
                "channel_open": account.get("channel_open") if isinstance(account, Mapping) else None,
                "time_allocations": account.get("time_allocations", []) if isinstance(account, Mapping) else [],
                "hard_account": account,
            }
        )
    g_rows = [row for row in result.comparisons if row.get("comparison") == "CF-14G" and row.get("verdict") != "NOT ENTERED"]
    g_failures = [row for row in g_rows if row.get("verdict") == "FAIL"]
    if not g_rows:
        g_zero_difference: bool | str = "NOT ENTERED"
        g_validation = "INCONCLUSIVE"
    elif g_failures:
        g_zero_difference = False
        g_validation = "FAIL"
    else:
        g_zero_difference = True
        g_validation = "PASS"
    by_block: dict[str, Counter[str]] = defaultdict(Counter)
    by_cell: dict[str, Counter[str]] = defaultdict(Counter)
    for row in result.comparisons:
        by_block[str(row.get("physical_block"))][str(row.get("verdict"))] += 1
        cell = f"{row.get('physical_block')}|{row.get('competition_block')}"
        by_cell[cell][str(row.get("verdict"))] += 1
    return {
        "schema_version": 2,
        "protocol_batch": BATCH_ID,
        "entered_log_count": len(rows),
        "cf14g_private_semantics_hard_accounts_and_anchors_zero_difference": g_zero_difference,
        "cf14g_validation_verdict": g_validation,
        "cf14g_entered_pair_count": len(g_rows),
        "cf14g_failures": g_failures,
        "comparison_counts_by_physical_block": {
            block: {key: counter.get(key, 0) for key in ("PASS", "FAIL", "INCONCLUSIVE", "NOT ENTERED")}
            for block, counter in sorted(by_block.items())
        },
        "comparison_counts_by_physical_competition_cell": {
            cell: {key: counter.get(key, 0) for key in ("PASS", "FAIL", "INCONCLUSIVE", "NOT ENTERED")}
            for cell, counter in sorted(by_cell.items())
        },
        "rows": rows,
    }


def _is_propagation_witness(row: Mapping[str, Any]) -> bool:
    contribution = row.get("stage_contribution", {})
    if not isinstance(contribution, Mapping):
        return False
    return bool(contribution.get("candidate_set_changed")) and any(
        bool(contribution.get(field_name))
        for field_name in ("selection_changed", "attempt_operation_changed", "settlement_status_changed")
    )


def build_propagation_coverage(result: AuditResult) -> dict[str, Any]:
    """Aggregate preregistered same-pair propagation witnesses by R stratum."""

    families: dict[str, Any] = {}
    for short_name, spec in PROPAGATION_FAMILY_SPECS.items():
        family_name = spec["family"]
        edge_spec = next(
            row for row in COMPARISON_EDGE_SPECS
            if row["edge"] == spec["comparison_edge"] and row["family"] == family_name
        )
        strata: list[dict[str, Any]] = []
        for tape_index in range(R_TAPE_COUNT):
            for physical_block in PHYSICAL_BLOCKS:
                for competition_block in COMPETITION_BLOCKS:
                    rows = [
                        row
                        for row in result.comparisons
                        if row.get("family") == family_name
                        and row.get("tape_index") == tape_index
                        and row.get("physical_block") == physical_block
                        and row.get("competition_block") == competition_block
                    ]
                    generic_structural_failures = [
                        row
                        for row in result.comparisons
                        if row.get("comparison") == "R-STATIC-SUPERSET"
                        and row.get("verdict") == "FAIL"
                        and row.get("tape_index") == tape_index
                        and row.get("physical_block") == physical_block
                        and row.get("competition_block") == competition_block
                    ]
                    slots = [row.get("slot") for row in rows]
                    exact_slots = (
                        len(rows) == F_SLOT_COUNT
                        and all(type(slot) is int for slot in slots)
                        and sorted(slots) == list(range(F_SLOT_COUNT))
                    )
                    metadata_failures = []
                    for row in rows:
                        slot = row.get("slot")
                        prefix = (
                            f"F{slot:02d}-R{tape_index:02d}-{physical_block}-{competition_block}"
                            if type(slot) is int and 0 <= slot < F_SLOT_COUNT
                            else None
                        )
                        expected_id = f"{prefix}-{edge_spec['edge']}" if prefix else None
                        mismatches = []
                        for field_name, expected in (
                            ("comparison", family_name),
                            ("comparison_id", expected_id),
                            ("unique_variable", edge_spec["unique_variable"]),
                            ("arms", [edge_spec["left"], edge_spec["right"]]),
                            ("left_run_id", f"{prefix}-{edge_spec['left']}" if prefix else None),
                            ("right_run_id", f"{prefix}-{edge_spec['right']}" if prefix else None),
                        ):
                            if row.get(field_name) != expected:
                                mismatches.append(field_name)
                        if mismatches:
                            metadata_failures.append(
                                {
                                    "slot": slot,
                                    "comparison_id": row.get("comparison_id"),
                                    "mismatched_fields": mismatches,
                                }
                            )
                    matrix_failure = not exact_slots or bool(metadata_failures)
                    structural_failures = [row for row in rows if row.get("verdict") == "FAIL"] + generic_structural_failures
                    entered = [row for row in rows if row.get("verdict") != "NOT ENTERED"]
                    witnesses = [
                        row
                        for row in entered
                        if not matrix_failure and row.get("verdict") != "FAIL" and _is_propagation_witness(row)
                    ]
                    selection_evidence_rows = [
                        row
                        for row in entered
                        if isinstance(row.get("q_selection_evidence"), Mapping)
                        and row["q_selection_evidence"].get("selection_source")
                        == "independently_reconstructed"
                    ]
                    q_candidate_rows = [
                        row
                        for row in selection_evidence_rows
                        if row["q_selection_evidence"].get("q_candidate_present") is True
                    ]
                    q_selected_rows = [
                        row
                        for row in selection_evidence_rows
                        if row["q_selection_evidence"].get("q_candidate_selected") is True
                    ]
                    neutral_selected_rows = [
                        row
                        for row in selection_evidence_rows
                        if row["q_selection_evidence"].get("neutral_selected") is True
                    ]
                    if structural_failures or matrix_failure:
                        verdict = "FAIL"
                    elif not entered:
                        verdict = "NOT ENTERED"
                    elif witnesses:
                        verdict = "PASS"
                    else:
                        verdict = "INCONCLUSIVE"
                    strata.append(
                        {
                            "family": family_name,
                            "tape_index": tape_index,
                            "physical_block": physical_block,
                            "competition_block": competition_block,
                            "comparison_count": len(rows),
                            "comparison_verdict_counts": _counter([str(row.get("verdict")) for row in rows]),
                            "entered_pair_count": len(entered),
                            "structural_failure_count": len(structural_failures) + int(not exact_slots) + len(metadata_failures),
                            "exact_24_slot_pair_matrix": not matrix_failure,
                            "metadata_failures": metadata_failures,
                            "witness_pair_count": len(witnesses),
                            "witness_slots": sorted(int(row["slot"]) for row in witnesses),
                            "trace_pair_count": sum(
                                bool((row.get("stage_contribution") or {}).get("trace_changed"))
                                for row in entered
                            ),
                            "interpretation_pair_count": sum(
                                bool((row.get("stage_contribution") or {}).get("interpretation_changed"))
                                for row in entered
                            ),
                            "candidate_pair_count": sum(
                                bool((row.get("stage_contribution") or {}).get("candidate_set_changed"))
                                for row in entered
                            ),
                            "candidate_changed_pair_count": sum(
                                bool((row.get("stage_contribution") or {}).get("candidate_set_changed"))
                                for row in entered
                            ),
                            "independently_reconstructed_selection_pair_count": len(selection_evidence_rows),
                            "q_candidate_present_pair_count": len(q_candidate_rows),
                            "q_candidate_selected_pair_count": len(q_selected_rows),
                            "neutral_selected_pair_count": len(neutral_selected_rows),
                            "q_candidate_selected_slots": sorted(int(row["slot"]) for row in q_selected_rows),
                            "neutral_selected_slots": sorted(int(row["slot"]) for row in neutral_selected_rows),
                            "selection_source": "independently_reconstructed",
                            "diagnostic_selection_does_not_change_main_witness": True,
                            "selection_pair_count": sum(
                                bool((row.get("stage_contribution") or {}).get("selection_changed"))
                                for row in entered
                            ),
                            "attempt_operation_pair_count": sum(
                                bool((row.get("stage_contribution") or {}).get("attempt_operation_changed"))
                                for row in entered
                            ),
                            "settlement_status_pair_count": sum(
                                bool((row.get("stage_contribution") or {}).get("settlement_status_changed"))
                                for row in entered
                            ),
                            "selection_witness_count": sum(
                                bool(row.get("stage_contribution", {}).get("selection_changed"))
                                for row in witnesses
                            ),
                            "attempt_operation_witness_count": sum(
                                bool(row.get("stage_contribution", {}).get("attempt_operation_changed"))
                                for row in witnesses
                            ),
                            "settlement_status_witness_count": sum(
                                bool(row.get("stage_contribution", {}).get("settlement_status_changed"))
                                for row in witnesses
                            ),
                            "witness_comparison_ids": [row.get("comparison_id") for row in witnesses],
                            "verdict": verdict,
                        }
                    )
        stratum_verdicts = [str(row["verdict"]) for row in strata]
        if "FAIL" in stratum_verdicts:
            family_verdict = "FAIL"
        elif len(strata) == 24 and all(verdict == "PASS" for verdict in stratum_verdicts):
            family_verdict = "PASS"
        else:
            family_verdict = "INCONCLUSIVE"
        families[short_name] = {
            "family": family_name,
            "comparison_edge": spec["comparison_edge"],
            "stratum_count": len(strata),
            "stratum_verdict_counts": _counter(stratum_verdicts),
            "entered_pair_count": sum(int(row["entered_pair_count"]) for row in strata),
            "witness_pair_count": sum(int(row["witness_pair_count"]) for row in strata),
            "trace_pair_count": sum(int(row["trace_pair_count"]) for row in strata),
            "interpretation_pair_count": sum(int(row["interpretation_pair_count"]) for row in strata),
            "candidate_pair_count": sum(int(row["candidate_pair_count"]) for row in strata),
            "candidate_changed_pair_count": sum(int(row["candidate_changed_pair_count"]) for row in strata),
            "independently_reconstructed_selection_pair_count": sum(int(row["independently_reconstructed_selection_pair_count"]) for row in strata),
            "q_candidate_present_pair_count": sum(int(row["q_candidate_present_pair_count"]) for row in strata),
            "q_candidate_selected_pair_count": sum(int(row["q_candidate_selected_pair_count"]) for row in strata),
            "neutral_selected_pair_count": sum(int(row["neutral_selected_pair_count"]) for row in strata),
            "selection_pair_count": sum(int(row["selection_pair_count"]) for row in strata),
            "attempt_operation_pair_count": sum(int(row["attempt_operation_pair_count"]) for row in strata),
            "settlement_status_pair_count": sum(int(row["settlement_status_pair_count"]) for row in strata),
            "selection_witness_count": sum(int(row["selection_witness_count"]) for row in strata),
            "attempt_operation_witness_count": sum(int(row["attempt_operation_witness_count"]) for row in strata),
            "settlement_status_witness_count": sum(int(row["settlement_status_witness_count"]) for row in strata),
            "family_verdict": family_verdict,
            "strata": strata,
        }
    family_verdicts = [str(row["family_verdict"]) for row in families.values()]
    if "FAIL" in family_verdicts:
        overall_verdict = "FAIL"
    elif len(families) == 2 and all(verdict == "PASS" for verdict in family_verdicts):
        overall_verdict = "PASS"
    else:
        overall_verdict = "INCONCLUSIVE"
    return {
        "schema_version": 1,
        "contract_sha256": sha256_json(PROPAGATION_ACCEPTANCE_CONTRACT),
        "same_pair_witness_rule": PROPAGATION_ACCEPTANCE_CONTRACT["same_pair_witness"],
        "family_count": len(families),
        "family_verdict_counts": _counter(family_verdicts),
        "overall_verdict": overall_verdict,
        "families": families,
    }


def build_limitation_attribution(propagation: Mapping[str, Any]) -> dict[str, Any]:
    """Apply the strict 12-group 2x2 diagnostic without changing verdicts.

    Cross-block selected-slot sets below are aggregate integrity checks.  They
    never construct a counterfactual edge and never contribute a witness.
    """

    families = propagation.get("families", {})
    strata = [
        row
        for family in families.values() if isinstance(families, Mapping) and isinstance(family, Mapping)
        for row in family.get("strata", [])
        if isinstance(row, Mapping)
    ] if isinstance(families, Mapping) else []
    expected_strata = {
        (family, tape, physical, competition)
        for family in ("CF-14Q-request", "CF-14Q-clue")
        for tape in range(R_TAPE_COUNT)
        for physical in PHYSICAL_BLOCKS
        for competition in COMPETITION_BLOCKS
    }
    indexed: dict[tuple[str, int, str, str], Mapping[str, Any]] = {}
    duplicates: list[tuple[str, int, str, str]] = []
    for row in strata:
        key = (
            str(row.get("family", "")),
            int(row.get("tape_index", -1)),
            str(row.get("physical_block", "")),
            str(row.get("competition_block", "")),
        )
        if key in indexed:
            duplicates.append(key)
        indexed[key] = row
    strata_complete = set(indexed) == expected_strata and not duplicates

    group_rows: list[dict[str, Any]] = []
    slot_checks: list[dict[str, Any]] = []
    for family in ("CF-14Q-request", "CF-14Q-clue"):
        for tape in range(R_TAPE_COUNT):
            cells = {
                (physical, competition): indexed.get((family, tape, physical, competition))
                for physical in PHYSICAL_BLOCKS
                for competition in COMPETITION_BLOCKS
            }
            present = all(isinstance(row, Mapping) for row in cells.values())
            cell_evidence: list[dict[str, Any]] = []
            prerequisites = present
            q_slots: dict[tuple[str, str], set[int]] = {}
            neutral_slots: dict[tuple[str, str], set[int]] = {}
            witness_slots: dict[tuple[str, str], set[int]] = {}
            for cell, row in cells.items():
                if not isinstance(row, Mapping):
                    prerequisites = False
                    continue
                entered = int(row.get("entered_pair_count", 0))
                candidate = int(row.get("candidate_changed_pair_count", row.get("candidate_pair_count", 0)))
                reconstructed = int(row.get("independently_reconstructed_selection_pair_count", 0))
                q_present = int(row.get("q_candidate_present_pair_count", 0))
                q_selected = int(row.get("q_candidate_selected_pair_count", 0))
                neutral_selected = int(row.get("neutral_selected_pair_count", 0))
                witness = int(row.get("witness_pair_count", 0))
                q_slots[cell] = {int(slot) for slot in row.get("q_candidate_selected_slots", [])}
                neutral_slots[cell] = {int(slot) for slot in row.get("neutral_selected_slots", [])}
                witness_slots[cell] = {int(slot) for slot in row.get("witness_slots", [])}
                witness_same_q_selected_slots = witness_slots[cell] <= q_slots[cell]
                cell_complete = bool(row.get("exact_24_slot_pair_matrix")) and (
                    entered > 0
                    and candidate == entered
                    and reconstructed == entered
                    and q_present == entered
                    and q_selected + neutral_selected == entered
                    and witness_same_q_selected_slots
                )
                prerequisites = prerequisites and cell_complete
                cell_evidence.append(
                    {
                        "physical_block": cell[0],
                        "competition_block": cell[1],
                        "entered_pair_count": entered,
                        "candidate_changed_pair_count": candidate,
                        "independently_reconstructed_selection_pair_count": reconstructed,
                        "q_candidate_present_pair_count": q_present,
                        "q_candidate_selected_pair_count": q_selected,
                        "neutral_selected_pair_count": neutral_selected,
                        "witness_pair_count": witness,
                        "witness_slots": sorted(witness_slots[cell]),
                        "q_candidate_selected_slots": sorted(q_slots[cell]),
                        "neutral_selected_slots": sorted(neutral_slots[cell]),
                        "witness_slots_subset_of_q_selected_slots": witness_same_q_selected_slots,
                        "prerequisite_complete": cell_complete,
                    }
                )

            high_subset_checks: list[dict[str, Any]] = []
            physical_match_checks: list[dict[str, Any]] = []
            if present:
                for physical in PHYSICAL_BLOCKS:
                    low = q_slots[(physical, "CB0-NEUTRAL-LOW")]
                    high = q_slots[(physical, "CB1-NEUTRAL-HIGH")]
                    check = high <= low
                    high_subset_checks.append(
                        {
                            "physical_block": physical,
                            "high_slots": sorted(high),
                            "low_slots": sorted(low),
                            "high_subset_of_low": check,
                        }
                    )
                for competition in COMPETITION_BLOCKS:
                    pb0 = q_slots[("PB0-LOADED-FEASIBLE", competition)]
                    pb1 = q_slots[("PB1-FIXED-RAIL", competition)]
                    neutral_pb0 = neutral_slots[("PB0-LOADED-FEASIBLE", competition)]
                    neutral_pb1 = neutral_slots[("PB1-FIXED-RAIL", competition)]
                    check = pb0 == pb1 and neutral_pb0 == neutral_pb1
                    physical_match_checks.append(
                        {
                            "competition_block": competition,
                            "PB0_q_slots": sorted(pb0),
                            "PB1_q_slots": sorted(pb1),
                            "PB0_neutral_slots": sorted(neutral_pb0),
                            "PB1_neutral_slots": sorted(neutral_pb1),
                            "selected_category_slot_sets_match": check,
                        }
                    )
            common_random_checks_pass = present and all(
                row["high_subset_of_low"] for row in high_subset_checks
            ) and all(row["selected_category_slot_sets_match"] for row in physical_match_checks)
            slot_checks.append(
                {
                    "family": family,
                    "tape_index": tape,
                    "high_subset_low": high_subset_checks,
                    "physical_selected_category_sets_match": physical_match_checks,
                    "status": "PASS" if common_random_checks_pass else "INCONCLUSIVE",
                }
            )

            pattern = "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS"
            if prerequisites and common_random_checks_pass:
                by_cell = {
                    (row["physical_block"], row["competition_block"]): row
                    for row in cell_evidence
                }
                all_q_zero = all(row["q_candidate_selected_pair_count"] == 0 for row in cell_evidence)
                all_q_positive = all(row["q_candidate_selected_pair_count"] > 0 for row in cell_evidence)
                all_witness_zero = all(row["witness_pair_count"] == 0 for row in cell_evidence)
                physical_pattern = all(
                    by_cell[("PB0-LOADED-FEASIBLE", competition)]["witness_pair_count"] > 0
                    and by_cell[("PB1-FIXED-RAIL", competition)]["witness_pair_count"] == 0
                    for competition in COMPETITION_BLOCKS
                )
                interaction_pattern = (
                    all(by_cell[(physical, "CB0-NEUTRAL-LOW")]["q_candidate_selected_pair_count"] > 0 for physical in PHYSICAL_BLOCKS)
                    and all(by_cell[(physical, "CB1-NEUTRAL-HIGH")]["q_candidate_selected_pair_count"] == 0 for physical in PHYSICAL_BLOCKS)
                    and by_cell[("PB0-LOADED-FEASIBLE", "CB0-NEUTRAL-LOW")]["witness_pair_count"] > 0
                    and all(
                        row["witness_pair_count"] == 0
                        for cell, row in by_cell.items()
                        if cell != ("PB0-LOADED-FEASIBLE", "CB0-NEUTRAL-LOW")
                    )
                )
                if all_q_zero and all_witness_zero:
                    pattern = "ORDINARY_CANDIDATE_COMPETITION"
                elif all_q_positive and physical_pattern:
                    pattern = "LOADED_OBJECT_PHYSICAL_INFEASIBILITY"
                elif interaction_pattern:
                    pattern = "INTERACTION"
            group_rows.append(
                {
                    "family": family,
                    "tape_index": tape,
                    "four_cells_present": present,
                    "prerequisites_complete": prerequisites,
                    "common_random_selected_slot_checks_pass": common_random_checks_pass,
                    "matched_pattern": pattern,
                    "cells": cell_evidence,
                }
            )

    pattern_counts = Counter(str(row["matched_pattern"]) for row in group_rows)
    strict_patterns = {
        "ORDINARY_CANDIDATE_COMPETITION",
        "LOADED_OBJECT_PHYSICAL_INFEASIBILITY",
        "INTERACTION",
    }
    unique_patterns = set(pattern_counts)
    all_same_strict_pattern = (
        strata_complete
        and len(group_rows) == 12
        and len(unique_patterns) == 1
        and next(iter(unique_patterns), None) in strict_patterns
    )
    attribution = (
        next(iter(unique_patterns))
        if all_same_strict_pattern
        else "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS"
    )
    if attribution not in LIMITATION_ATTRIBUTIONS:
        raise AuditFailure("LIMITATION-ATTRIBUTION-VOCABULARY", "derived attribution left frozen vocabulary")
    all_entered = strata_complete and all(int(indexed[key].get("entered_pair_count", 0)) > 0 for key in expected_strata)
    return {
        "schema_version": 2,
        "contract_sha256": sha256_json(LIMITATION_ATTRIBUTION_CONTRACT),
        "diagnostic_only": True,
        "changes_mechanism_verdict": False,
        "changes_main_witness": False,
        "selection_source": "independently_reconstructed",
        "logged_selected_signature_trusted": False,
        "cross_block_aggregate_scope": {
            "purpose": "common-random selected-slot set integrity only",
            "creates_counterfactual_pairs": False,
            "contributes_comparison_edges": 0,
            "contributes_witnesses": 0,
            "same_cell_comparison_edge_count_remains": 3456,
        },
        "required_strata": len(expected_strata),
        "observed_unique_strata": len(indexed),
        "duplicate_strata": [list(key) for key in duplicates],
        "all_required_strata_present": strata_complete,
        "all_required_strata_entered": all_entered,
        "required_groups": 12,
        "observed_groups": len(group_rows),
        "group_pattern_counts": dict(sorted(pattern_counts.items())),
        "all_12_groups_same_strict_pattern": all_same_strict_pattern,
        "common_random_selected_slot_set_checks": {
            "all_pass": all(row["status"] == "PASS" for row in slot_checks),
            "checks": slot_checks,
        },
        "matched_rule": "strict_12_group_2x2_pattern" if all_same_strict_pattern else "fallback",
        "matched_pattern": attribution if all_same_strict_pattern else None,
        "attribution": attribution,
        "groups": group_rows,
    }


def build_counterfactual_summary(result: AuditResult) -> dict[str, Any]:
    by_family: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in result.comparisons:
        family = str(row.get("family") or str(row.get("comparison", "")).split(":", 1)[0])
        by_family[family].append(row)
    families: dict[str, Any] = {}
    for family, rows in sorted(by_family.items()):
        verdicts = [str(row.get("verdict")) for row in rows]
        entered = [row for row in rows if row.get("verdict") != "NOT ENTERED"]
        entered_verdicts = [str(row.get("verdict")) for row in entered]
        family_verdict = "INCONCLUSIVE" if not entered else ("FAIL" if "FAIL" in entered_verdicts else ("INCONCLUSIVE" if "INCONCLUSIVE" in entered_verdicts else "PASS"))
        families[family] = {
            "counts": _counter(verdicts),
            "entered_pairs": len(entered),
            "family_verdict": family_verdict,
            "candidate_set_changed": sum(bool((row.get("stage_contribution") or {}).get("candidate_set_changed")) for row in entered),
            "trace_changed": sum(bool((row.get("stage_contribution") or {}).get("trace_changed")) for row in entered),
            "interpretation_changed": sum(bool((row.get("stage_contribution") or {}).get("interpretation_changed")) for row in entered),
            "selection_changed": sum(bool((row.get("stage_contribution") or {}).get("selection_changed")) for row in entered),
            "attempt_changed": sum(bool((row.get("stage_contribution") or {}).get("attempt_changed")) for row in entered),
            "attempt_operation_changed": sum(bool((row.get("stage_contribution") or {}).get("attempt_operation_changed")) for row in entered),
            "settlement_changed": sum(bool((row.get("stage_contribution") or {}).get("settlement_changed")) for row in entered),
            "settlement_status_changed": sum(bool((row.get("stage_contribution") or {}).get("settlement_status_changed")) for row in entered),
            "hard_account_changed": sum(bool((row.get("stage_contribution") or {}).get("hard_account_changed")) for row in entered),
            "cross_block_pairs": sum(row.get("earliest_difference", {}).get("code") == "CROSS-BLOCK-PAIR" for row in rows if isinstance(row.get("earliest_difference"), Mapping)),
        }
    propagation = build_propagation_coverage(result)
    return {
        "schema_version": 3,
        "protocol_batch": BATCH_ID,
        "counterfactual_stage_order": list(COUNTERFACTUAL_STAGE_ORDER),
        "counterfactual_stage_contribution_contract": COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT,
        "counterfactual_stage_contribution_contract_sha256": sha256_json(COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT),
        "pair_count": len(result.comparisons),
        "counts": _counter([str(row.get("verdict")) for row in result.comparisons]),
        "families": families,
        "propagation_coverage": propagation,
        "limitation_attribution": build_limitation_attribution(propagation),
        "comparisons": result.comparisons,
    }


def build_formation_distribution(result: AuditResult) -> dict[str, Any]:
    slots: list[dict[str, Any]] = []
    visible_counts: Counter[str] = Counter()
    memory_ticks: Counter[str] = Counter()
    prospective_ticks: Counter[str] = Counter()
    for slot in range(F_SLOT_COUNT):
        visible = result.formation[f"F{slot:02d}-VIS"]
        hidden = result.formation[f"F{slot:02d}-HID"]
        visible_counts[str(visible["eligibility"])] += 1
        memory_ticks[str(visible["episode_tick"] if visible["episode_tick"] is not None else "NONE")] += 1
        prospective_ticks[str(visible["prospective_tick"] if visible["prospective_tick"] is not None else "NONE")] += 1
        slots.append(
            {
                "slot": slot,
                "master": visible["master"],
                "visible": {
                    "eligibility": visible["eligibility"],
                    **_formation_mechanism_layer(visible),
                    "memory_tick": visible["episode_tick"],
                    "memory_source_actor": visible["memory_source_actor"],
                    "prospective_tick": visible["prospective_tick"],
                    "prospective_target_actor": visible["prospective_target_actor"],
                    "retained_at_F4": visible["retained_at_f4"],
                    "mem_only": visible["mem_only"],
                    "memory_formation_event_id": visible["episode_event_id"],
                    "prospective_formation_event_id": visible["fragment_event_id"],
                    "general_checkpoint_tick": visible["general_checkpoint"]["tick"] if visible["general_checkpoint"] else None,
                    "mem_only_checkpoint_tick": visible["mem_only_checkpoint"]["tick"] if visible["mem_only_checkpoint"] else None,
                    "F4_private_semantic_hash": visible["snapshots"][-1]["private_semantic_hash"],
                },
                "hidden": {
                    "eligibility": hidden["eligibility"],
                    **_formation_mechanism_layer(hidden),
                    "memory_tick": hidden["episode_tick"],
                    "memory_source_actor": hidden["memory_source_actor"],
                    "prospective_tick": hidden["prospective_tick"],
                    "prospective_target_actor": hidden["prospective_target_actor"],
                    "retained_at_F4": hidden["retained_at_f4"],
                    "memory_formation_event_id": hidden["episode_event_id"],
                    "prospective_formation_event_id": hidden["fragment_event_id"],
                    "F4_private_semantic_hash": hidden["snapshots"][-1]["private_semantic_hash"],
                },
            }
        )
    theoretical = exact_formation_distribution_region()
    observed_tuple = [visible_counts.get("NONE", 0), visible_counts.get("MEM", 0), visible_counts.get("FWD", 0)]
    compatible = observed_tuple in theoretical["accepted_tuples"]
    return {
        "schema_version": 3,
        "protocol_batch": BATCH_ID,
        "slot_count": F_SLOT_COUNT,
        "validation_verdict": "PASS",
        "visible_eligibility_counts": {key: visible_counts.get(key, 0) for key in ("NONE", "MEM", "FWD")},
        "visible_formation_class_counts": {
            "NONE": visible_counts.get("NONE", 0),
            "MEM_ONLY": visible_counts.get("MEM", 0),
            "FWD": visible_counts.get("FWD", 0),
        },
        "visible_memory_formation_tick_counts": dict(sorted(memory_ticks.items())),
        "visible_prospective_formation_tick_counts": dict(sorted(prospective_ticks.items())),
        "observed_tuple_NONE_MEM_ONLY_FWD": observed_tuple,
        "theoretical_exact_multinomial": theoretical,
        "preregistration_binding": {
            "protocol_file_sha256": result.protocol_preregistration.get("file_sha256"),
            "protocol_payload_sha256": result.protocol_preregistration.get("payload_sha256"),
            "formation_distribution_sha256": result.protocol_preregistration.get("formation_distribution_sha256"),
            "accepted_tuple_count": result.protocol_preregistration.get("formation_accepted_tuple_count"),
        },
        "distribution_compatible_with_frozen_95_percent_region": compatible,
        "distribution_verdict": "PASS" if compatible else "INCONCLUSIVE",
        "mechanism_verdict": "PASS" if compatible else "INCONCLUSIVE",
        "legal_nonformation_slots": [row["slot"] for row in slots if row["visible"]["eligibility"] == "NONE"],
        "mem_only_slots": [row["slot"] for row in slots if row["visible"]["mem_only"]],
        "fwd_slots": [row["slot"] for row in slots if row["visible"]["eligibility"] == "FWD"],
        "slots": slots,
    }


def build_random_condition_index(result: AuditResult) -> dict[str, Any]:
    masters = {
        "formation": {f"F{slot:02d}": derive_f_master(slot) for slot in range(F_SLOT_COUNT)},
        "confirmation": {f"R{index:02d}": derive_r_master(index) for index in range(R_TAPE_COUNT)},
    }
    conditions: dict[str, dict[str, Any]] = {}
    unique_draws: dict[str, dict[str, Any]] = {}
    for slot in range(F_SLOT_COUNT):
        master = derive_f_master(slot)
        for tick in F_TICKS:
            for purpose in F_RANDOM_PURPOSES:
                name = f"F.slot_{slot:02d}.tick_{tick}.{purpose}"
                certificate = random_scalar_certificate((BATCH_ID, "F", slot, master, tick, purpose))
                conditions[name] = certificate
                unique_draws[name] = certificate
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            master = derive_r_master(tape_index)
            for block in PHYSICAL_BLOCKS:
                for competition_block in COMPETITION_BLOCKS:
                    for purpose in R_RANDOM_PURPOSES:
                        name = (
                            f"R.slot_{slot:02d}.tape_{tape_index:02d}."
                            f"{block}.{competition_block}.{purpose}"
                        )
                        conditions[name] = random_scalar_certificate(
                            (
                                BATCH_ID,
                                "R",
                                slot,
                                tape_index,
                                master,
                                "COMMON-BLOCKS",
                                purpose,
                            )
                        )
                        unique_name = (
                            f"R.slot_{slot:02d}.tape_{tape_index:02d}."
                            f"COMMON-BLOCKS.{purpose}"
                        )
                        unique_draws[unique_name] = conditions[name]
    distinct_assignment_keys = {str(row["key"]) for row in conditions.values()}
    if (
        len(conditions) != EXPECTED_RANDOM_SCALARS
        or len(unique_draws) != EXPECTED_UNIQUE_RANDOM_DRAWS
        or len(distinct_assignment_keys) != EXPECTED_UNIQUE_RANDOM_DRAWS
    ):
        raise AuditFailure(
            "E5-RANDOM-COUNT",
            "E5 random index does not contain 4,224 named assignments backed by 1,200 unique SHA keys",
            evidence={
                "assignments": len(conditions),
                "unique_draw_rows": len(unique_draws),
                "distinct_assignment_keys": len(distinct_assignment_keys),
            },
        )
    return {
        "schema_version": 4,
        "protocol_batch": BATCH_ID,
        "derivation": "first unsigned 64 bits of SHA-256 over UTF-8 pipe-joined key; big-endian; scalar=u64/2^64",
        "r_common_random_key": "batch|R|slot|tape_index|tape_master|COMMON-BLOCKS|purpose",
        "r_key_excludes": ["arm", "label", "physical_block", "competition_block"],
        "common_random_number_certificate": _common_random_number_certificate(),
        "master_count": F_SLOT_COUNT + R_TAPE_COUNT,
        "scalar_count": len(conditions),
        "named_assignment_count": len(conditions),
        "named_assignment_counts": {
            "formation": EXPECTED_F_RANDOM_ASSIGNMENTS,
            "confirmation": EXPECTED_R_RANDOM_ASSIGNMENTS,
            "total": EXPECTED_RANDOM_SCALARS,
        },
        "unique_sha_key_count": len(unique_draws),
        "unique_sha_key_counts": {
            "formation": EXPECTED_F_UNIQUE_RANDOM_DRAWS,
            "confirmation": EXPECTED_R_UNIQUE_RANDOM_DRAWS,
            "total": EXPECTED_UNIQUE_RANDOM_DRAWS,
        },
        "masters": masters,
        "conditions_sha256": sha256_json(conditions),
        "unique_draws_sha256": sha256_json(unique_draws),
        "conditions": conditions,
        "unique_draws": unique_draws,
    }


def build_negative_summary(result: AuditResult) -> dict[str, Any]:
    return {
        "schema_version": 2,
        "protocol_batch": BATCH_ID,
        "batch": E4_BATCH,
        "record_count": len(result.negative_checks),
        "all_18_intercepted": len(result.negative_checks) == EXPECTED_E4_LOGS and all(row.get("verdict") == "PASS" for row in result.negative_checks),
        "checks": result.negative_checks,
    }


def build_run_hash_index(result: AuditResult) -> dict[str, Any]:
    return {
        "schema_version": 2,
        "protocol_batch": BATCH_ID,
        "raw_log_count": len(result.raw_hashes),
        "keying": "repository-relative path",
        "raw_log_sha256_by_repo_relative_path": result.raw_hashes,
        "batch_summary_sha256_by_repo_relative_path": result.batch_summary_hashes,
        "aggregate_sha256": sha256_json(result.raw_hashes),
        "batch_summary_aggregate_sha256": sha256_json(result.batch_summary_hashes),
    }


def build_codex_acceptance(result: AuditResult, artifacts: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    single_counts = _counter([str(row.get("verdict")) for row in result.single_run_audits])
    pair_counts = _counter([str(row.get("verdict")) for row in result.comparisons])
    propagation_coverage = artifacts["counterfactual-stage-contribution.json"]["propagation_coverage"]
    limitation_attribution = artifacts["counterfactual-stage-contribution.json"]["limitation_attribution"]
    limiting_point = _earliest_limiting_point(result, artifacts["formation-distribution.json"], propagation_coverage)
    mechanism_verdict = _mechanism_verdict(result, artifacts["formation-distribution.json"], propagation_coverage)
    return {
        "schema_version": 3,
        "protocol_batch": BATCH_ID,
        "manifest": _repo_relative_manifest(result),
        "manifest_payload_sha256": result.manifest.get("manifest_payload_sha256"),
        "raw_log_count": len(result.raw_hashes),
        "raw_log_counts": {"formation": len(result.f_logs), "confirmation_superset": len(result.r_logs), "negative_gates": len(result.e4_logs)},
        "expected_raw_log_counts": {"formation": EXPECTED_F_LOGS, "confirmation_superset": EXPECTED_R_LOGS, "negative_gates": EXPECTED_E4_LOGS, "total": EXPECTED_TOTAL_LOGS},
        "derived_admission_counts": {
            "ENTERED": sum(result.derived_admission.values()),
            "NOT_ENTERED": len(result.derived_admission) - sum(result.derived_admission.values()),
        },
        "single_run_audit_counts": single_counts,
        "paired_comparison_counts": pair_counts,
        "formation": artifacts["formation-distribution.json"],
        "counterfactual_family_summary": artifacts["counterfactual-stage-contribution.json"]["families"],
        "counterfactual_stage_order": list(COUNTERFACTUAL_STAGE_ORDER),
        "counterfactual_stage_contribution_contract": COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT,
        "propagation_coverage": propagation_coverage,
        "limitation_attribution": limitation_attribution,
        "negative_gate_verification": artifacts["negative-gate-summary.json"],
        "prior_batches_archive_reverification": result.prior_batches_baseline,
        "protocol_preregistration_reverification": result.protocol_preregistration,
        "raw_hash_index": {"count": artifacts["run-hash-index.json"]["raw_log_count"], "aggregate_sha256": artifacts["run-hash-index.json"]["aggregate_sha256"]},
        "archive_integrity_failures": [],
        "mechanism_failures": result.failures,
        "comparison_failures": [
            row for row in result.comparisons if row.get("verdict") == "FAIL"
        ],
        "earliest_failure": _earliest_failure(result),
        "earliest_limiting_point": limiting_point,
        "earliest_nonpass": limiting_point,
        "archive_completion_verdict": _archive_completion_verdict(result),
        "mechanism_verdict": mechanism_verdict,
        "codex_verdict": mechanism_verdict,
        "artifact_payload_sha256": {name: sha256_json(value) for name, value in artifacts.items() if name != "codex-acceptance.json"},
        "interpretation_boundary": "experiment complete does not imply mechanism pass or production implementation",
    }


def build_e5_artifacts(result: AuditResult) -> dict[str, dict[str, Any]]:
    artifacts: dict[str, dict[str, Any]] = {
        "candidate-ledger.json": build_candidate_ledger(result),
        "hard-account-summary.json": build_hard_account_summary(result),
        "counterfactual-stage-contribution.json": build_counterfactual_summary(result),
        "formation-distribution.json": build_formation_distribution(result),
        "random-condition-index.json": build_random_condition_index(result),
        "negative-gate-summary.json": build_negative_summary(result),
        "run-hash-index.json": build_run_hash_index(result),
    }
    artifacts["codex-acceptance.json"] = build_codex_acceptance(result, artifacts)
    return {name: artifacts[name] for name in ARTIFACT_NAMES}


def _write_json_exclusive(path: Path, value: Mapping[str, Any]) -> None:
    text = json.dumps(value, ensure_ascii=False, sort_keys=False, indent=2, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())


def _stale_e5_stages(output_dir: Path) -> list[Path]:
    return sorted(
        (
            path
            for path in output_dir.iterdir()
            if path.is_dir() and path.name.startswith(E5_STAGE_PREFIX)
        ),
        key=lambda path: path.name.casefold(),
    )


def _remove_tree_readonly(path: Path) -> None:
    """Remove a known E5 stage while tolerating Windows readonly entries."""

    def make_writable_and_retry(function: Any, failed_path: str, _error: BaseException) -> None:
        target = Path(failed_path)
        mode = stat.S_IRUSR | stat.S_IWUSR
        if target.is_dir():
            mode |= stat.S_IXUSR
        target.chmod(mode)
        function(failed_path)

    shutil.rmtree(path, onexc=make_writable_and_retry)


def write_artifacts_once(output_dir: Path, artifacts: Mapping[str, Mapping[str, Any]]) -> None:
    """Commit the complete artifact set atomically, refusing all overwrites."""

    if tuple(artifacts) != ARTIFACT_NAMES:
        raise AuditFailure("E5-ARTIFACT-SET", "artifact identity/order differs from frozen E5 set", evidence=list(artifacts))
    output_dir.mkdir(parents=True, exist_ok=True)
    marker = output_dir / TRANSACTION_MARKER
    if marker.exists():
        raise AuditFailure("E5-TRANSACTION", "incomplete prior E5 transaction requires manual audit", evidence=str(marker))
    stale_stages = _stale_e5_stages(output_dir)
    if stale_stages:
        raise AuditFailure(
            "E5-TRANSACTION",
            "stale E5 stage requires manual audit",
            evidence=str(stale_stages[0]),
        )
    targets = {name: output_dir / name for name in ARTIFACT_NAMES}
    existing = [path for path in targets.values() if path.exists()]
    if existing:
        raise FileExistsError(f"refusing to overwrite E5 artifact: {existing[0]}")
    stage = Path(tempfile.mkdtemp(prefix=E5_STAGE_PREFIX, dir=output_dir))
    moved: list[tuple[Path, Path]] = []
    marker_created = False
    try:
        for name in ARTIFACT_NAMES:
            _write_json_exclusive(stage / name, artifacts[name])
        marker_value = {
            "schema_version": 2,
            "transaction": "DH-PILOT-03-E5",
            "state": "PREPARED",
            "overwrite_policy": "refuse",
            "stage_dir": stage.name,
            "artifacts": [{"name": name, "sha256": sha256_file(stage / name)} for name in ARTIFACT_NAMES],
        }
        _write_json_exclusive(marker, marker_value)
        marker_created = True
        for name in ARTIFACT_NAMES:
            source = stage / name
            target = targets[name]
            source.rename(target)
            moved.append((target, source))
        for row in marker_value["artifacts"]:
            target = targets[str(row["name"])]
            if not target.is_file() or sha256_file(target) != row["sha256"]:
                raise AuditFailure("E5-COMMIT-HASH", "committed artifact hash mismatch", evidence=str(target))
        marker.unlink()
        marker_created = False
    except BaseException as commit_error:
        rollback_failed = False
        for target, source in reversed(moved):
            if target.exists() and not source.exists():
                try:
                    target.rename(source)
                except OSError:
                    rollback_failed = True
        if marker_created and not rollback_failed:
            try:
                marker.unlink()
                marker_created = False
            except OSError:
                rollback_failed = True
        if rollback_failed:
            raise RuntimeError(f"E5 rollback incomplete; transaction marker retained: {marker}") from commit_error
        raise
    finally:
        if stage.exists() and not marker_created:
            active_error = sys.exc_info()[1]
            try:
                _remove_tree_readonly(stage)
            except BaseException as cleanup_error:
                if active_error is None:
                    raise
                if hasattr(active_error, "add_note"):
                    active_error.add_note(f"E5 stage cleanup failed; stage retained: {stage}: {cleanup_error}")


__all__ = [
    "ARTIFACT_NAMES",
    "build_candidate_ledger",
    "build_codex_acceptance",
    "build_counterfactual_summary",
    "build_e5_artifacts",
    "build_formation_distribution",
    "build_hard_account_summary",
    "build_negative_summary",
    "build_random_condition_index",
    "build_run_hash_index",
    "write_artifacts_once",
]
