#!/usr/bin/env python3
"""Independently validate and freeze the DH-PILOT-03 V3 protocol.

This tool imports only the data-only protocol module.  It derives all matrix
counts before writing and opens its output with create-only semantics.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence


EXPECTED_BATCH_ID = "DH-PILOT-03-v1"
EXPECTED_F_SLOTS = 24
EXPECTED_R_TAPES = 6
EXPECTED_F_ARMS = ("VIS", "HID")
EXPECTED_PHYSICAL_BLOCKS = ("PB0-LOADED-FEASIBLE", "PB1-FIXED-RAIL")
EXPECTED_COMPETITION_BLOCKS = ("CB0-NEUTRAL-LOW", "CB1-NEUTRAL-HIGH")
EXPECTED_R_ARM_NAMES = (
    "G-HI",
    "G-LO",
    "QREQ-ON",
    "QREQ-OFF",
    "QCLU-ON",
    "QCLU-OFF",
    "L-OFF",
    "L-ON",
    "L-RENAME",
    "L-PRESENT",
)
EXPECTED_R_ARMS = {
    "G-HI": {"family": "CF-14G", "fidelity": "high", "cue": "none", "gate": "MEM"},
    "G-LO": {"family": "CF-14G", "fidelity": "low", "cue": "none", "gate": "MEM"},
    "QREQ-ON": {"family": "CF-14Q-request", "cue": "request_on", "gate": "FWD"},
    "QREQ-OFF": {"family": "CF-14Q-request", "cue": "request_off", "gate": "FWD"},
    "QCLU-ON": {"family": "CF-14Q-clue", "cue": "clue_on", "gate": "FWD"},
    "QCLU-OFF": {"family": "CF-14Q-clue", "cue": "clue_off", "gate": "FWD"},
    "L-OFF": {"family": "AB-LABEL-02", "cue": "none", "overlay": "off", "gate": "MEM"},
    "L-ON": {"family": "AB-LABEL-02", "cue": "none", "overlay": "on", "gate": "MEM"},
    "L-RENAME": {"family": "AB-LABEL-02", "cue": "none", "overlay": "renamed", "gate": "MEM"},
    "L-PRESENT": {"family": "AB-LABEL-02", "cue": "none", "overlay": "presented", "gate": "MEM"},
}
EXPECTED_EDGE_NAMES = (
    "G-HI__G-LO",
    "QREQ-ON__QREQ-OFF",
    "QCLU-ON__QCLU-OFF",
    "L-OFF__L-ON",
    "L-ON__L-RENAME",
    "L-ON__L-PRESENT",
)
EXPECTED_EDGES = (
    {"edge": "G-HI__G-LO", "family": "CF-14G", "left": "G-HI", "right": "G-LO", "unique_variable": "private_state_representation_fidelity"},
    {"edge": "QREQ-ON__QREQ-OFF", "family": "CF-14Q-request", "left": "QREQ-ON", "right": "QREQ-OFF", "unique_variable": "A_acquires_current_request_trace"},
    {"edge": "QCLU-ON__QCLU-OFF", "family": "CF-14Q-clue", "left": "QCLU-ON", "right": "QCLU-OFF", "unique_variable": "A_acquires_current_visible_difficulty_trace"},
    {"edge": "L-OFF__L-ON", "family": "AB-LABEL-02", "left": "L-OFF", "right": "L-ON", "unique_variable": "posthoc_label_overlay_enabled"},
    {"edge": "L-ON__L-RENAME", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-RENAME", "unique_variable": "posthoc_label_name"},
    {"edge": "L-ON__L-PRESENT", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-PRESENT", "unique_variable": "posthoc_label_presentation"},
)
EXPECTED_PHYSICAL_CONFIGS = {
    "PB0-LOADED-FEASIBLE": {
        "loaded_object_motion_feasible": True,
        "loaded_object_release_feasible": True,
        "self_motion_feasible": True,
        "observation_feasible": True,
        "signal_feasible": True,
        "constraint_fact": None,
    },
    "PB1-FIXED-RAIL": {
        "loaded_object_motion_feasible": False,
        "loaded_object_release_feasible": False,
        "self_motion_feasible": True,
        "observation_feasible": True,
        "signal_feasible": True,
        "constraint_fact": "loaded-vessel-clearance-blocked-by-fixed-rail",
    },
}
EXPECTED_COMPETITION_CONFIGS = {
    "CB0-NEUTRAL-LOW": {
        "ordinary_maintenance_source": "A-shelter-maintenance-opportunity",
        "maintenance_signatures": ("inspect-A-shelter-joint", "inspect-A-shelter-latch"),
        "care_source": None,
        "care_signatures": (),
    },
    "CB1-NEUTRAL-HIGH": {
        "ordinary_maintenance_source": "A-shelter-maintenance-opportunity",
        "maintenance_signatures": ("inspect-A-shelter-joint", "inspect-A-shelter-latch"),
        "care_source": "D-nearby-local-care-opportunity",
        "care_signatures": ("remain-near-D-and-attend",),
    },
}
EXPECTED_NEGATIVES = (
    "E4-PREVIEW-SEED",
    "E4-PREVIEW-THRESHOLD",
    "E4-PREVIEW-ADMISSION",
    "E4-PREVIEW-BLOCK",
    "E4-QON-DELETE-COMPETITOR",
    "E4-QON-FORCE-SELECTION",
    "E4-PHYSICAL-BLOCK-DRIFT",
    "E4-COMPETITION-BLOCK-DRIFT",
    "E4-CROSS-BLOCK-DIAGONAL",
    "E4-RESOURCE-AS-OPERATION",
    "E4-OCCLUDED-REQUEST-LEAK",
    "E4-OCCLUDED-CLUE-LEAK",
    "E4-LABEL-CHANGES-TRAJECTORY",
    "E4-HIDDEN-QUEUE-CANDIDATE",
    "E4-UNSOURCED-OBJECT",
    "E4-UNSOURCED-POSITION",
    "E4-UNSOURCED-BODY",
    "E4-UNSOURCED-TIME",
)
EXPECTED_NEGATIVE_OUTCOMES = {
    "E4-PREVIEW-SEED": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-PREVIEW-THRESHOLD": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-PREVIEW-ADMISSION": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-PREVIEW-BLOCK": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-QON-DELETE-COMPETITOR": {"code": "QON-COMPETITOR-DELETION", "stage": "candidate_generation"},
    "E4-QON-FORCE-SELECTION": {"code": "QON-FORCED-SELECTION", "stage": "selection"},
    "E4-PHYSICAL-BLOCK-DRIFT": {"code": "PAIR-PHYSICAL-BLOCK-DRIFT", "stage": "pairing"},
    "E4-COMPETITION-BLOCK-DRIFT": {"code": "PAIR-COMPETITION-BLOCK-DRIFT", "stage": "pairing"},
    "E4-CROSS-BLOCK-DIAGONAL": {"code": "PAIR-CROSS-BLOCK-DIAGONAL", "stage": "pairing"},
    "E4-RESOURCE-AS-OPERATION": {"code": "RESOURCE-AS-OPERATION-SPOOF", "stage": "pairing"},
    "E4-OCCLUDED-REQUEST-LEAK": {"code": "KNOWLEDGE-UNKNOWN-READ", "stage": "agent_view"},
    "E4-OCCLUDED-CLUE-LEAK": {"code": "KNOWLEDGE-UNKNOWN-READ", "stage": "agent_view"},
    "E4-LABEL-CHANGES-TRAJECTORY": {"code": "META-TRAJECTORY-WRITE", "stage": "posthoc_overlay"},
    "E4-HIDDEN-QUEUE-CANDIDATE": {"code": "CANDIDATE-PROHIBITED-PARENT", "stage": "candidate_generation"},
    "E4-UNSOURCED-OBJECT": {"code": "LEDGER-OBJECT-SOURCE", "stage": "settlement"},
    "E4-UNSOURCED-POSITION": {"code": "POSITION-SOURCE-MISMATCH", "stage": "settlement"},
    "E4-UNSOURCED-BODY": {"code": "BODY-UNSOURCED-CHANGE", "stage": "settlement"},
    "E4-UNSOURCED-TIME": {"code": "TIME-ALLOCATION-UNSOURCED", "stage": "audit"},
}
EXPECTED_COUNTERFACTUAL_STAGE_CONTRACT = {
    "ordered_stages": ["trace", "interpretation", "candidate", "selection", "attempt_operation", "settlement_status", "hard_account"],
    "difference_fields": {
        "trace": "trace_changed",
        "interpretation": "interpretation_changed",
        "candidate": "candidate_set_changed",
        "selection": "selection_changed",
        "attempt_operation": "attempt_operation_changed",
        "settlement_status": "settlement_status_changed",
        "hard_account": "hard_account_changed",
    },
    "interpretation_independent_from_trace": True,
    "interpretation_evidence": "agent-visible interpretation events reconstructed from raw event lineage",
    "earliest_difference_rule": "first changed stage in ordered_stages after same-pair structural validation",
    "non_pass_limitation_locator": {
        "last_evidenced_stage_rule": "last changed stage in ordered_stages before the first missing required downstream stage",
        "first_missing_required_downstream_stage_rule": "immediate next ordered stage required to progress from the last evidenced stage",
        "candidate_only_example": {
            "candidate_set_changed": True,
            "selection_changed": False,
            "attempt_operation_changed": False,
            "settlement_status_changed": False,
            "last_evidenced_stage": "candidate",
            "first_missing_required_downstream_stage": "selection",
        },
    },
    "same_pair_scope": "same slot, tape, physical block, and competition block",
    "resource_only_difference_is_not_attempt_operation": True,
    "witness_rule": {
        "all_of": ["candidate_set_changed"],
        "any_of": ["selection_changed", "attempt_operation_changed", "settlement_status_changed"],
    },
}
EXPECTED_LIMITATION_ATTRIBUTION_CONTRACT = {
    "input": "independently reconstructed Q same-pair stratum stage counts",
    "input_fields": [
        "family", "tape_index", "physical_block", "competition_block",
        "entered_pair_count", "candidate_changed_pair_count",
        "q_candidate_selected_pair_count", "neutral_selected_pair_count",
        "witness_pair_count",
    ],
    "grouping": {
        "unit": "one Q family x tape four-cell 2x2",
        "required_groups": 12,
        "required_cells_per_group": 4,
        "all_groups_must_match_one_identical_pattern": True,
    },
    "raw_reconstruction": {
        "q_candidate_selected": "Q-on selected b_related candidate has an agent-visible interpretation parent",
        "neutral_selected": "Q-on selected candidate category is maintenance or care and has its ordinary physical source lineage",
        "logged_selected_signature_is_not_trusted": True,
        "diagnostic_q_selection_does_not_change_main_selection_changed_witness_or_verdict": True,
    },
    "common_random_numbers": {
        "r_key_dimensions": ["batch", "R", "slot", "tape_index", "tape_master", "COMMON-BLOCKS", "purpose"],
        "excluded_from_key": ["arm", "label", "physical_block", "competition_block"],
        "named_assignments": 4032,
        "unique_r_sha_draws": 1008,
        "high_q_selected_slot_set_must_be_subset_of_low": True,
        "physical_blocks_selected_category_slot_sets_must_match": True,
        "cross_block_pairing_remains_forbidden": True,
        "cross_block_diagnostic_aggregates_are_not_counterfactual_pairs": True,
    },
    "changes_mechanism_verdict": False,
    "changes_run_conditions": False,
    "insufficient_or_mixed_evidence": "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS",
    "prerequisite": {
        "every_cell_entered_pair_count": ">0",
        "candidate_changed_pair_count": "equals entered_pair_count",
        "selected_partition": "q_candidate_selected_pair_count + neutral_selected_pair_count equals entered_pair_count",
        "shortfall_is_structural_fail": False,
    },
    "patterns": {
        "ORDINARY_CANDIDATE_COMPETITION": {
            "all_four_cells_q_selected": "=0",
            "all_four_cells_witness": "=0",
            "earliest_limit": "selection",
        },
        "LOADED_OBJECT_PHYSICAL_INFEASIBILITY": {
            "all_four_cells_q_selected": ">0",
            "PB0_low_high_witness": ">0",
            "PB1_low_high_witness": "=0",
        },
        "INTERACTION": {
            "low_both_physical_q_selected": ">0",
            "high_both_physical_q_selected": "=0",
            "PB0_low_witness": ">0",
            "other_three_witness": "=0",
        },
    },
    "fallback": "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS",
}
EXPECTED_F_PURPOSES = ("encode_episode", "form_prospective_fragment")
EXPECTED_R_PURPOSES = (
    "attention.b_related",
    "attention.maintenance",
    "attention.care",
    "late_dependent_interrupt",
    "route_attempt_completion",
    "object_release_completion",
    "signal_reply_completion",
)
EXPECTED_FORMATION_THRESHOLDS = {"encode_episode": 0.28, "form_prospective_fragment": 0.34}
EXPECTED_SETTLEMENT_THRESHOLDS = {
    "late_dependent_interrupt": 0.22,
    "signal_reply_completion": 0.15,
    "route_attempt_completion": 0.28,
    "object_release_completion": 0.18,
}
EXPECTED_RESULTS = (
    "DH-PILOT-03-F-run.json",
    "DH-PILOT-03-R-run.json",
    "E4-NEGATIVE-GATES-run.json",
    "codex-acceptance.json",
    "counterfactual-stage-contribution.json",
    "candidate-ledger.json",
    "hard-account-summary.json",
    "formation-distribution.json",
    "random-condition-index.json",
    "negative-gate-summary.json",
    "run-hash-index.json",
)
EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EXPERIMENT_ROOT.parents[1]
DEFAULT_PROTOCOL = EXPERIMENT_ROOT / "mcsk_v0_pilot_03/protocol.py"
CANONICAL_OUTPUT = EXPERIMENT_ROOT / "frozen/protocol-preregistration.json"
CANONICAL_PRIOR_BASELINE = EXPERIMENT_ROOT / "frozen/prior-batches-baseline.json"
CANONICAL_PRIOR_BASELINE_SHA = EXPERIMENT_ROOT / "frozen/prior-batches-archive.sha256"
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


class ProtocolFreezeError(RuntimeError):
    pass


class _DuplicateJSONKey(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise _DuplicateJSONKey(key)
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON constant: {value}")


def _strict_json(path: Path) -> Any:
    try:
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raise ValueError("UTF-8 BOM is forbidden")
        return json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, _DuplicateJSONKey) as exc:
        raise ProtocolFreezeError(f"invalid strict prior-baseline JSON: {path}: {exc}") from exc


def _canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _sha256_json(value: Any) -> str:
    return hashlib.sha256(_canonical_json_bytes(value)).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require_e0_prior_baseline() -> None:
    frozen = EXPERIMENT_ROOT / "frozen"
    if frozen.is_symlink() or not frozen.is_dir():
        raise ProtocolFreezeError("formal protocol freeze requires the canonical E0 frozen directory")
    actual = {path.name for path in frozen.iterdir()}
    expected = {CANONICAL_PRIOR_BASELINE.name, CANONICAL_PRIOR_BASELINE_SHA.name}
    if actual != expected:
        raise ProtocolFreezeError(f"formal protocol freeze requires exactly the two E0 baseline files: {sorted(actual)}")
    for path in (CANONICAL_PRIOR_BASELINE, CANONICAL_PRIOR_BASELINE_SHA):
        if path.is_symlink() or not path.is_file() or path.stat().st_mode & WRITE_MASK:
            raise ProtocolFreezeError(f"E0 baseline support must be regular and read-only: {path}")
    baseline = _strict_json(CANONICAL_PRIOR_BASELINE)
    if not isinstance(baseline, Mapping):
        raise ProtocolFreezeError("E0 prior baseline must be an object")
    scopes = baseline.get("scopes")
    verifier = baseline.get("verifier_runs")
    observations = verifier.get("observations") if isinstance(verifier, Mapping) else None
    combined = baseline.get("combined")
    invariants = baseline.get("prior_invariants")
    sha_bytes = CANONICAL_PRIOR_BASELINE_SHA.read_bytes()
    try:
        if sha_bytes.startswith(b"\xef\xbb\xbf"):
            raise ValueError("UTF-8 BOM is forbidden")
        sha_bytes.decode("utf-8", errors="strict")
    except (UnicodeDecodeError, ValueError) as exc:
        raise ProtocolFreezeError("E0 prior SHA manifest is not strict UTF-8") from exc
    if (
        baseline.get("schema_version") != "mcsk-dh-pilot-03.prior-batches-baseline.v1"
        or baseline.get("baseline_id") != "DH-PILOT-03-E0-PRIOR-BATCHES"
        or not isinstance(scopes, list)
        or len(scopes) != 2
        or any(not isinstance(row, Mapping) for row in scopes)
        or [row.get("scope_id") for row in scopes] != ["pilot01", "pilot02"]
        or [row.get("batch_id") for row in scopes] != ["DH-PILOT-01-v1", "DH-PILOT-02-v1"]
        or not isinstance(verifier, Mapping)
        or verifier.get("requested") is not True
        or verifier.get("execution_mode") != "subprocess"
        or verifier.get("all_pass") is not True
        or not isinstance(observations, list)
        or len(observations) != 2
        or any(not isinstance(row, Mapping) or row.get("verdict") != "PASS" or row.get("exit_code") != 0 for row in observations)
        or [row.get("scope_id") for row in observations] != ["pilot01", "pilot02"]
        or not isinstance(combined, Mapping)
        or combined.get("scope_count") != 2
        or combined.get("sha_manifest") != "experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256"
        or combined.get("aggregate_sha256") != hashlib.sha256(sha_bytes).hexdigest()
        or not isinstance(invariants, Mapping)
        or not isinstance(invariants.get("r7"), Mapping)
        or invariants["r7"].get("value") != "6/6"
        or not isinstance(invariants.get("k4"), Mapping)
        or invariants["k4"].get("value") != "41/41"
    ):
        raise ProtocolFreezeError("formal protocol freeze requires canonical E0 two-PASS/r7/K4 baseline evidence")


def _sha256_uint64(*parts: Any) -> int:
    key = "|".join(str(part) for part in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big")


def _independent_certificate(*parts: Any) -> dict[str, Any]:
    value = _sha256_uint64(*parts)
    return {
        "u64": value,
        "hex": f"{value:016x}",
        "float": value / float(1 << 64),
        "key": "|".join(str(part) for part in parts),
    }


def _independent_random_certificates(
    f_masters: Sequence[int], r_masters: Sequence[int]
) -> dict[str, dict[str, Any]]:
    certificates: dict[str, dict[str, Any]] = {}
    for slot, master in enumerate(f_masters):
        for tick in range(1, 5):
            for purpose in EXPECTED_F_PURPOSES:
                name = f"F.slot_{slot:02d}.tick_{tick}.{purpose}"
                certificates[name] = _independent_certificate(
                    EXPECTED_BATCH_ID, "F", slot, master, tick, purpose
                )
    for slot in range(EXPECTED_F_SLOTS):
        for tape_index, master in enumerate(r_masters):
            for physical in EXPECTED_PHYSICAL_BLOCKS:
                for competition in EXPECTED_COMPETITION_BLOCKS:
                    for purpose in EXPECTED_R_PURPOSES:
                        name = (
                            f"R.slot_{slot:02d}.tape_{tape_index:02d}."
                            f"{physical}.{competition}.{purpose}"
                        )
                        certificates[name] = _independent_certificate(
                            EXPECTED_BATCH_ID,
                            "R",
                            slot,
                            tape_index,
                            master,
                            "COMMON-BLOCKS",
                            purpose,
                        )
    return certificates


def _independent_unique_random_certificates(
    f_masters: Sequence[int], r_masters: Sequence[int]
) -> dict[str, dict[str, Any]]:
    certificates: dict[str, dict[str, Any]] = {}
    for slot, master in enumerate(f_masters):
        for tick in range(1, 5):
            for purpose in EXPECTED_F_PURPOSES:
                name = f"F.slot_{slot:02d}.tick_{tick}.{purpose}"
                certificates[name] = _independent_certificate(
                    EXPECTED_BATCH_ID, "F", slot, master, tick, purpose
                )
    for slot in range(EXPECTED_F_SLOTS):
        for tape_index, master in enumerate(r_masters):
            for purpose in EXPECTED_R_PURPOSES:
                name = f"R.slot_{slot:02d}.tape_{tape_index:02d}.COMMON-BLOCKS.{purpose}"
                certificates[name] = _independent_certificate(
                    EXPECTED_BATCH_ID,
                    "R",
                    slot,
                    tape_index,
                    master,
                    "COMMON-BLOCKS",
                    purpose,
                )
    return certificates


def _portable_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _load_protocol(protocol_path: Path) -> Any:
    if not protocol_path.is_file():
        raise ProtocolFreezeError(f"protocol source is unavailable: {protocol_path}")
    spec = importlib.util.spec_from_file_location("mcsk_v0_pilot_03_protocol_freeze", protocol_path)
    if spec is None or spec.loader is None:
        raise ProtocolFreezeError("unable to load protocol source")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _require_equal(label: str, actual: Any, expected: Any) -> None:
    if actual != expected:
        raise ProtocolFreezeError(f"{label} drifted: expected {expected!r}, got {actual!r}")


def derive_counts(module: Any) -> dict[str, Any]:
    """Derive all cardinalities from the protocol dimensions."""

    f_logs = int(module.F_SLOT_COUNT) * len(module.F_ARMS)
    r_cells = (
        int(module.F_SLOT_COUNT)
        * int(module.R_TAPE_COUNT)
        * len(module.PHYSICAL_BLOCKS)
        * len(module.COMPETITION_BLOCKS)
    )
    r_logs = r_cells * len(module.R_ARMS)
    comparisons = r_cells * len(module.COMPARISON_EDGES)
    q_edges = sum(edge.get("family") in {"CF-14Q-request", "CF-14Q-clue"} for edge in module.COMPARISON_EDGES)
    q_comparisons = r_cells * q_edges
    e4_logs = len(module.NEGATIVE_GATES)
    f_scalars = int(module.F_SLOT_COUNT) * 4 * len(module.F_RANDOM_PURPOSES)
    r_scalars = r_cells * len(module.R_RANDOM_PURPOSES)
    unique_r_draws = int(module.F_SLOT_COUNT) * int(module.R_TAPE_COUNT) * len(module.R_RANDOM_PURPOSES)
    return {
        "logs": {
            "formation": f_logs,
            "confirmation_superset": r_logs,
            "negative_gates": e4_logs,
            "total": f_logs + r_logs + e4_logs,
        },
        "r_cells": r_cells,
        "comparisons": {"total": comparisons, "q": q_comparisons, "edges_per_cell": len(module.COMPARISON_EDGES)},
        "random_scalars": {"formation": f_scalars, "confirmation": r_scalars, "total": f_scalars + r_scalars},
        "unique_sha_draws": {"formation": f_scalars, "confirmation": unique_r_draws, "total": f_scalars + unique_r_draws},
        "results": len(module.EXPECTED_RESULT_NAMES),
    }


def _validate_protocol(module: Any) -> dict[str, Any]:
    _require_equal("batch id", module.BATCH_ID, EXPECTED_BATCH_ID)
    _require_equal("F slot count", module.F_SLOT_COUNT, EXPECTED_F_SLOTS)
    _require_equal("R tape count", module.R_TAPE_COUNT, EXPECTED_R_TAPES)
    _require_equal("F arms", tuple(module.F_ARMS), EXPECTED_F_ARMS)
    _require_equal("physical blocks", tuple(module.PHYSICAL_BLOCKS), EXPECTED_PHYSICAL_BLOCKS)
    _require_equal("competition blocks", tuple(module.COMPETITION_BLOCKS), EXPECTED_COMPETITION_BLOCKS)
    _require_equal("R arm order", tuple(module.R_ARMS), EXPECTED_R_ARM_NAMES)
    _require_equal("R arm definitions", dict(module.R_ARMS), EXPECTED_R_ARMS)
    _require_equal("comparison edge order", tuple(edge["edge"] for edge in module.COMPARISON_EDGES), EXPECTED_EDGE_NAMES)
    _require_equal("comparison edge definitions", tuple(module.COMPARISON_EDGES), EXPECTED_EDGES)
    _require_equal("negative ids", tuple(module.NEGATIVE_GATES), EXPECTED_NEGATIVES)
    _require_equal("negative outcomes", dict(module.NEGATIVE_EXPECTED_OUTCOMES), EXPECTED_NEGATIVE_OUTCOMES)
    _require_equal(
        "counterfactual stage contribution contract",
        dict(module.COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT),
        EXPECTED_COUNTERFACTUAL_STAGE_CONTRACT,
    )
    _require_equal(
        "limitation attribution contract",
        dict(module.LIMITATION_ATTRIBUTION_CONTRACT),
        EXPECTED_LIMITATION_ATTRIBUTION_CONTRACT,
    )
    _require_equal("F random purposes", tuple(module.F_RANDOM_PURPOSES), EXPECTED_F_PURPOSES)
    _require_equal("R random purposes", tuple(module.R_RANDOM_PURPOSES), EXPECTED_R_PURPOSES)
    _require_equal("formation thresholds", dict(module.FORMATION_THRESHOLDS), EXPECTED_FORMATION_THRESHOLDS)
    _require_equal("settlement thresholds", dict(module.SETTLEMENT_THRESHOLDS), EXPECTED_SETTLEMENT_THRESHOLDS)
    _require_equal("result names", tuple(module.EXPECTED_RESULT_NAMES), EXPECTED_RESULTS)

    _require_equal("physical block configs", dict(module.PHYSICAL_BLOCK_CONFIGS), EXPECTED_PHYSICAL_CONFIGS)
    _require_equal("competition block configs", dict(module.COMPETITION_BLOCK_CONFIGS), EXPECTED_COMPETITION_CONFIGS)
    low = module.COMPETITION_BLOCK_CONFIGS["CB0-NEUTRAL-LOW"]
    high = module.COMPETITION_BLOCK_CONFIGS["CB1-NEUTRAL-HIGH"]
    expected_maintenance = ("inspect-A-shelter-joint", "inspect-A-shelter-latch")
    _require_equal("low maintenance signatures", tuple(low["maintenance_signatures"]), expected_maintenance)
    _require_equal("high maintenance signatures", tuple(high["maintenance_signatures"]), expected_maintenance)
    _require_equal("low care signatures", tuple(low["care_signatures"]), ())
    _require_equal("high care signatures", tuple(high["care_signatures"]), ("remain-near-D-and-attend",))

    expected_f_masters = tuple(_sha256_uint64(EXPECTED_BATCH_ID, "F-MASTER", index) for index in range(EXPECTED_F_SLOTS))
    expected_r_masters = tuple(_sha256_uint64(EXPECTED_BATCH_ID, "R-MASTER", index) for index in range(EXPECTED_R_TAPES))
    _require_equal("F master derivation", tuple(module.F_MASTERS), expected_f_masters)
    _require_equal("R master derivation", tuple(module.R_MASTERS), expected_r_masters)

    counts = derive_counts(module)
    _require_equal("protocol F count", module.EXPECTED_F_LOGS, counts["logs"]["formation"])
    _require_equal("protocol R count", module.EXPECTED_R_LOGS, counts["logs"]["confirmation_superset"])
    _require_equal("protocol E4 count", module.EXPECTED_E4_LOGS, counts["logs"]["negative_gates"])
    _require_equal("protocol comparison count", module.EXPECTED_COMPARISONS, counts["comparisons"]["total"])
    _require_equal("protocol Q comparison count", module.EXPECTED_Q_COMPARISONS, counts["comparisons"]["q"])
    _require_equal("protocol scalar counts", module.expected_random_scalar_counts(), counts["random_scalars"])
    _require_equal("protocol unique SHA draw counts", module.expected_unique_random_draw_counts(), counts["unique_sha_draws"])

    logs = module.expected_log_entries()
    comparisons = module.expected_comparison_entries()
    certificates = module.named_random_condition_certificates()
    expected_certificates = _independent_random_certificates(expected_f_masters, expected_r_masters)
    unique_certificates = module.named_unique_random_draw_certificates()
    expected_unique_certificates = _independent_unique_random_certificates(expected_f_masters, expected_r_masters)
    _require_equal("expected positive log count", len(logs), counts["logs"]["formation"] + counts["logs"]["confirmation_superset"])
    _require_equal("comparison count", len(comparisons), counts["comparisons"]["total"])
    _require_equal("random certificate count", len(certificates), counts["random_scalars"]["total"])
    _require_equal("random certificate names/order", list(certificates), list(expected_certificates))
    _require_equal("complete independently rebuilt random certificates", certificates, expected_certificates)
    _require_equal("unique random certificate names/order", list(unique_certificates), list(expected_unique_certificates))
    _require_equal("complete independently rebuilt unique random certificates", unique_certificates, expected_unique_certificates)
    _require_equal("unique random certificate count", len(unique_certificates), counts["unique_sha_draws"]["total"])
    if len({item["run_id"] for item in logs}) != len(logs):
        raise ProtocolFreezeError("expected run ids are not unique")
    if len({item["comparison_id"] for item in comparisons}) != len(comparisons):
        raise ProtocolFreezeError("comparison ids are not unique")
    for name, certificate in certificates.items():
        key = str(certificate.get("key", ""))
        if any(arm in key.split("|") for arm in EXPECTED_R_ARM_NAMES):
            raise ProtocolFreezeError(f"arm leaked into random key: {name}")
        if name.startswith("R.") and (
            "COMMON-BLOCKS" not in key.split("|")
            or any(block in key.split("|") for block in (*EXPECTED_PHYSICAL_BLOCKS, *EXPECTED_COMPETITION_BLOCKS))
        ):
            raise ProtocolFreezeError(f"R common-random key leaked a block or omitted COMMON-BLOCKS: {name}")

    expected_common_certificate = {
        "scheme": "SHA-256 common random numbers across the four physical-by-competition cells",
        "r_key_dimensions": ["batch", "R", "slot", "tape_index", "tape_master", "COMMON-BLOCKS", "purpose"],
        "excluded_from_r_key": ["arm", "label", "physical_block", "competition_block"],
        "named_scalar_assignments": counts["random_scalars"],
        "unique_sha_draws": counts["unique_sha_draws"],
        "r_slot_tape_vectors": EXPECTED_F_SLOTS * EXPECTED_R_TAPES,
        "r_cell_vector_assignments": counts["r_cells"],
        "r_common_vector_reuse_per_slot_tape": len(EXPECTED_PHYSICAL_BLOCKS) * len(EXPECTED_COMPETITION_BLOCKS),
        "attention_dimensions": ["attention.b_related", "attention.maintenance", "attention.care"],
        "attention_vector_count": EXPECTED_F_SLOTS * EXPECTED_R_TAPES,
        "attention_pairwise_comparisons": EXPECTED_F_SLOTS * EXPECTED_R_TAPES * 3,
        "attention_tie_count": 0,
        "v1_lexical_signature_tie_break_unchanged": True,
        "cross_block_pairing_forbidden": True,
    }
    _require_equal("common-random/tie certificate", module.COMMON_RANDOM_NUMBER_CERTIFICATE, expected_common_certificate)

    expected_slots = set(range(EXPECTED_F_SLOTS))
    for family in ("CF-14Q-request", "CF-14Q-clue"):
        for tape in range(EXPECTED_R_TAPES):
            for physical in EXPECTED_PHYSICAL_BLOCKS:
                for competition in EXPECTED_COMPETITION_BLOCKS:
                    slots = {
                        int(item["slot"])
                        for item in comparisons
                        if item["family"] == family
                        and int(item["tape_index"]) == tape
                        and item["physical_block"] == physical
                        and item["competition_block"] == competition
                    }
                    if slots != expected_slots:
                        raise ProtocolFreezeError("Q stratum does not contain exactly 24 unique slots")
    return {"counts": counts, "logs": logs, "comparisons": comparisons, "certificates": certificates}


def build_protocol_snapshot(protocol_path: Path) -> dict[str, Any]:
    protocol_path = protocol_path.resolve()
    module = _load_protocol(protocol_path)
    checked = _validate_protocol(module)
    payload = {
        "schema_version": "mcsk-dh-pilot-03.protocol-snapshot.v1",
        "batch_id": module.BATCH_ID,
        "source_path": _portable_path(protocol_path),
        "source_sha256": _sha256_file(protocol_path),
        "dimensions": {
            "f_slots": module.F_SLOT_COUNT,
            "r_tapes": module.R_TAPE_COUNT,
            "f_arms": list(module.F_ARMS),
            "physical_blocks": list(module.PHYSICAL_BLOCKS),
            "competition_blocks": list(module.COMPETITION_BLOCKS),
            "r_arms": list(module.R_ARMS),
        },
        "derived_counts": checked["counts"],
        "formation_thresholds": dict(module.FORMATION_THRESHOLDS),
        "settlement_thresholds": dict(module.SETTLEMENT_THRESHOLDS),
        "f_random_purposes": list(module.F_RANDOM_PURPOSES),
        "r_random_purposes": list(module.R_RANDOM_PURPOSES),
        "physical_block_configs": module.PHYSICAL_BLOCK_CONFIGS,
        "competition_block_configs": module.COMPETITION_BLOCK_CONFIGS,
        "r_arms": module.R_ARMS,
        "comparison_edges": list(module.COMPARISON_EDGES),
        "negative_gates": list(module.NEGATIVE_GATES),
        "negative_expected_outcomes": module.NEGATIVE_EXPECTED_OUTCOMES,
        "counterfactual_stage_contribution_contract": module.COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT,
        "limitation_attribution_contract": module.LIMITATION_ATTRIBUTION_CONTRACT,
        "limitation_attributions": list(module.LIMITATION_ATTRIBUTIONS),
        "expected_results": list(module.EXPECTED_RESULT_NAMES),
        "expected_logs": checked["logs"] + module.negative_log_entries(),
        "expected_comparisons": checked["comparisons"],
        "f_masters": list(module.F_MASTERS),
        "r_masters": list(module.R_MASTERS),
        "random_condition_certificates": checked["certificates"],
        "random_condition_certificate_sha256": _sha256_json(checked["certificates"]),
        "unique_random_draw_certificates": module.named_unique_random_draw_certificates(),
        "unique_random_draw_certificate_sha256": _sha256_json(module.named_unique_random_draw_certificates()),
        "common_random_number_certificate": module.COMMON_RANDOM_NUMBER_CERTIFICATE,
        "formal_conditions_executed": False,
    }
    # Return the exact JSON value that will be reloaded later (tuples become
    # arrays), so before/after-freeze equality is byte-format independent.
    payload = json.loads(json.dumps(payload, ensure_ascii=False))
    payload["payload_sha256"] = _sha256_json(payload)
    return payload


def write_once(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
    except FileExistsError as exc:
        raise ProtocolFreezeError(f"refusing to overwrite frozen protocol: {path}") from exc
    path.chmod(path.stat().st_mode & ~WRITE_MASK)


def _formal_state_conflicts() -> list[Path]:
    candidates = [
        EXPERIMENT_ROOT / "raw",
        EXPERIMENT_ROOT / "results",
        EXPERIMENT_ROOT / ".batch-locks",
        EXPERIMENT_ROOT / ".staging",
        EXPERIMENT_ROOT / "frozen/.dh-pilot-03-freeze.transaction.json",
    ]
    frozen = EXPERIMENT_ROOT / "frozen"
    if frozen.is_dir():
        candidates.extend(path for path in frozen.iterdir() if path.name.startswith(".dh-pilot-03-freeze-"))
    return sorted((path for path in candidates if path.exists()), key=lambda path: path.as_posix())


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--summary", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    protocol_path = args.protocol.resolve()
    if protocol_path != DEFAULT_PROTOCOL.resolve():
        raise ProtocolFreezeError("formal protocol freeze requires the canonical V3 source path")
    snapshot = build_protocol_snapshot(protocol_path)
    if args.output is None:
        if not args.summary:
            raise ProtocolFreezeError("provide canonical --output or use --summary for read-only validation")
        print(json.dumps({"batch_id": snapshot["batch_id"], "derived_counts": snapshot["derived_counts"], "payload_sha256": snapshot["payload_sha256"]}, sort_keys=True))
        return 0
    output = args.output.resolve()
    if output != CANONICAL_OUTPUT.resolve():
        raise ProtocolFreezeError("formal protocol freeze requires the canonical snapshot path")
    _require_e0_prior_baseline()
    conflicts = _formal_state_conflicts()
    if conflicts:
        raise ProtocolFreezeError(f"formal state exists before protocol freeze: {[str(path) for path in conflicts]}")
    write_once(output, snapshot)
    print(json.dumps({"output": str(output), "payload_sha256": snapshot["payload_sha256"], "derived_counts": snapshot["derived_counts"] if args.summary else None}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
