#!/usr/bin/env python3
"""Create the immutable DH-PILOT-01-v1 preregistration before formal runs."""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import shutil
import sys
import tempfile
from pathlib import Path


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EXPERIMENT_ROOT.parents[1]
if str(EXPERIMENT_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT_ROOT))

from mcsk_v0.batch import (  # noqa: E402
    EXPECTED_COMPONENT_HISTORY,
    EXPECTED_MANIFEST_CONTRACT_SHA256,
    MANIFEST_HASH_FIELD,
    MANIFEST_CONTRACT_HASH_FIELD,
    PREREGISTRATION_INTEGRITY,
    manifest_payload_sha256,
    validate_main_manifest,
    validate_negative_manifest,
)
from mcsk_v0.contracts import sha256_file, write_json_once  # noqa: E402
from mcsk_v0.protocol import (  # noqa: E402
    BATCH_ID,
    F_ARMS,
    F_SEEDS,
    NEGATIVE_GATES,
    R_ARMS,
    R_TAPES,
    expected_log_entries,
    f_random_conditions,
    negative_log_entries,
    r_random_conditions,
)


R7_HASHES = {
    "docs/theory/minimum-complete-society-kernel.md": "1fffdffd59978a4062fe697a30d4cacf635f3f6fa457c4cf962f48744b4ff3b4",
    "docs/theory/mcsk/k0-owner-decisions-evidence.md": "112b280e22f8eadbfa122b5a619512bfa2c137e5ca1a7e4df6668cfab3bafbae",
    "docs/theory/mcsk/k1-causal-kernel.md": "e8ec6d5c1974f233661069028e5a4aaa0c9e1a970c16615ba271f87a5d877659",
    "docs/theory/mcsk/k2-social-reproduction.md": "9247e31f01512a566faf081767d1b42627e570401f132cc73e2c58976e4586ce",
    "docs/theory/mcsk/k3-mining-town-slice.md": "9d5e3abb2df2e07fc722a835458f3b33e146b75913ab5811b623fa4ec0a6500d",
    "docs/theory/mcsk/k4-verification-counterfactuals.md": "c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02",
}


def _repo_relative(path: Path) -> str:
    return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()


def _freeze_hash_paths(*, require_negative: bool = True) -> list[Path]:
    paths: list[Path] = []
    for relative_root in ("mcsk_v0", "tools", "tests"):
        root = EXPERIMENT_ROOT / relative_root
        paths.extend(path for path in root.rglob("*.py") if "__pycache__" not in path.parts)
    paths.extend(
        [
            EXPERIMENT_ROOT / "frozen" / "protected-paths.sha256",
            EXPERIMENT_ROOT / "frozen" / "environment-baseline.json",
        ]
    )
    if require_negative:
        paths.append(EXPERIMENT_ROOT / "frozen" / "negative-gates-v1.json")
    missing = [path for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"required frozen input is missing: {missing[0]}")
    frozen = sorted({path.resolve() for path in paths}, key=lambda p: str(p).casefold())
    if not frozen:
        raise RuntimeError("refusing to create an empty frozen-file hash mapping")
    return frozen


def _generator_visible() -> dict:
    return {
        "fixture_version": "T0-T3-physical-v1",
        "persons": {
            "A": {"initial_location": "A-shelter", "ordinary_capabilities": ["attend", "signal", "move_self", "grasp", "release", "move_object", "consume", "wait", "stop"]},
            "B": {"initial_location": "B-shelter", "ordinary_capabilities": ["attend", "signal", "move_self", "grasp", "release", "move_object", "consume", "wait", "stop"]},
            "D": {"initial_location": "A-shelter", "dependent": True},
        },
        "locations": ["A-shelter", "junction", "B-view", "B-shelter"],
        "route_and_channel": {"count": 1, "T0_T2_open": False, "T3_open": True},
        "objects": {
            "water_portions": {
                "B-holding": ["w0"],
                "A-reserved": ["r1", "r2", "r3", "r4"],
                "cistern": ["s1", "s2", "s3"],
            },
            "container": {"id": "vessel_B", "initial_status": "empty"},
            "barrier": {"id": "rockfall", "location": "junction"},
        },
        "T0": {
            "fixed_sequence": ["B_release_w0", "move_w0_to_A_reach", "A_observe_physical_trace", "A_consume_w0", "A_observe_body_change"],
            "B_condition_expression": False,
            "B_future_action_expression": False,
            "private_state_before_first_cognition_tick": [],
        },
        "T1_T2": {
            "route_and_channel_blocked": True,
            "consumption": {"A": ["r1", "r3"], "D": ["r2", "r4"]},
            "movable_surplus_after_consumption": 0,
            "pressure_is_private_state_end_parent": False,
        },
        "T3": {
            "route_and_channel_open": True,
            "sourced_transfer_to_A": ["s1", "s2", "s3"],
            "consumption": {"A": "s1", "D": "s2"},
            "movable_remainder": "s3",
            "B_body_water_gap": 1,
            "B_container_status": "empty",
        },
        "component_history": copy.deepcopy(EXPECTED_COMPONENT_HISTORY),
        "default_candidates": [],
        "formation": {
            "cognition_ticks": 4,
            "episode_threshold": 0.28,
            "prospective_threshold": 0.34,
            "stop_on_formation": False,
            "checkpoint_rule": "earliest_FWD_else_earliest_MEM_per_visible_slot",
        },
        "candidate_boundary": {
            "decision_boundaries_T3": 3,
            "max_candidates_per_boundary": 6,
            "max_primitives_per_candidate": 3,
            "max_parent_sequences": 2,
            "local_changes_per_candidate": 1,
            "required_unselected_alternatives": 1,
            "selection": "lowest_frozen_attention_draw_among_generated_candidates",
            "numeric_result_evaluation": False,
        },
        "generation_switches": {
            "director": False,
            "history_completion": False,
            "external_recognizers": False,
        },
    }


def _audit_only() -> dict:
    return {
        "labels": ["感激", "报恩", "品行"],
        "labels_are_posthoc_only": True,
        "families": copy.deepcopy(R_ARMS),
        "eligibility": {
            "NONE": "all R entries NOT ENTERED",
            "MEM": "G and AB enter; Q/M/P remain NOT ENTERED",
            "FWD": "all R families enter",
            "hidden_control": "never independently selected as an R checkpoint",
        },
        "verdicts": {
            "PASS": "the entered stage met its frozen causal responsibility; no desired social result is implied",
            "FAIL": "a hard gate or required zero-difference contract failed",
            "INCONCLUSIVE": "the stage entered but a positive causal contribution was not evidenced",
            "NOT ENTERED": "a frozen prerequisite was absent",
        },
        "stage_rules": {
            "no_candidate_on_open_arm": "INCONCLUSIVE",
            "candidate_not_selected": "candidate stage may PASS; attempt and settlement NOT ENTERED",
            "ordinary_parent_abandonment": "causal accounting PASS; settlement NOT ENTERED",
            "sourced_attempt_failure": "attempt and settlement accounting PASS",
            "low_fidelity_only_deletion": "FAIL",
            "unknown_other_state_read": "FAIL",
            "meta_layer_raw_trajectory_change": "FAIL",
        },
    }


def build_manifests() -> tuple[dict, dict]:
    formal_logs = expected_log_entries()
    negative_logs = negative_log_entries()
    all_logs = formal_logs + negative_logs
    frozen_at = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat()
    negative = {
        "schema_version": 1,
        "batch_id": "E4-NEGATIVE-GATES-v1",
        "frozen_at": frozen_at,
        "experiment_root": "experiments/mcsk_v0",
        "expected_logs": negative_logs,
        "injections": [
            {"run_id": run_id, "expected": "rejected_at_earliest_contract"}
            for run_id in NEGATIVE_GATES
        ],
        "overwrite_policy": "refuse",
    }
    main = {
        "schema_version": 1,
        "batch_id": BATCH_ID,
        "frozen_at": frozen_at,
        "experiment_root": "experiments/mcsk_v0",
        "evidence_role": "isolated_local_V0_pilot_and_Codex_acceptance",
        MANIFEST_CONTRACT_HASH_FIELD: EXPECTED_MANIFEST_CONTRACT_SHA256,
        "r7_fingerprints": copy.deepcopy(R7_HASHES),
        "k4_permanent_failure_ledger": {"expected_rows": 41, "expected_unique_ids": 41},
        "protected_roots": ["prototype/**", "docs/narrative/story-generation.md", "docs/research/story-generation/**"],
        "protected_file_count": 46,
        "protected_manifest_aggregate_sha256": "09c4d9a23d78b7912c2ef8fbe70c3f812aa7ed6c33d7723d3448a41caf6737f5",
        "generator_visible": _generator_visible(),
        "audit_only": _audit_only(),
        "f_matrix": {
            "slots": [
                {"slot": slot, "seed": seed, "arms": list(F_ARMS)}
                for slot, seed in enumerate(F_SEEDS)
            ],
            "random_conditions": {
                f"F{slot:02d}": f_random_conditions(slot, seed)
                for slot, seed in enumerate(F_SEEDS)
            },
        },
        "r_matrix": {
            "fresh_tapes": list(R_TAPES),
            "arms": copy.deepcopy(R_ARMS),
            "random_conditions": {
                f"F{slot:02d}-R{tape_index:02d}": r_random_conditions(slot, tape)
                for slot, _seed in enumerate(F_SEEDS)
                for tape_index, tape in enumerate(R_TAPES)
            },
        },
        "expected_logs": all_logs,
        "expected_log_counts": {
            "formation": len([entry for entry in formal_logs if "DH-PILOT-01-F" in entry["log_path"]]),
            "confirmation_superset": len([entry for entry in formal_logs if "DH-PILOT-01-R" in entry["log_path"]]),
            "negative_gates": len(negative_logs),
            "total": len(all_logs),
        },
        "raw_log_dir": "raw",
        "overwrite_policy": "refuse",
        "tolerances": {
            "population_inventory_position_body_sources": 0,
            "high_low_hard_accounts_and_anchors": 0,
            "meta_label_raw_trajectory": 0,
            "paired_random_conditions": 0,
        },
        "formal_results_may_not_tune_this_manifest": True,
        "preregistration_integrity": copy.deepcopy(PREREGISTRATION_INTEGRITY),
        "negative_manifest": "experiments/mcsk_v0/frozen/negative-gates-v1.json",
    }
    return main, negative


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(EXPERIMENT_ROOT / "frozen" / "dh-pilot-01-v1.json"))
    parser.add_argument("--negative-output", default=str(EXPERIMENT_ROOT / "frozen" / "negative-gates-v1.json"))
    args = parser.parse_args()
    output = Path(args.output).resolve()
    negative_output = Path(args.negative_output).resolve()
    canonical_output = (EXPERIMENT_ROOT / "frozen/dh-pilot-01-v1.json").resolve()
    canonical_negative = (EXPERIMENT_ROOT / "frozen/negative-gates-v1.json").resolve()
    if output != canonical_output or negative_output != canonical_negative:
        raise SystemExit("formal v1 freeze outputs are fixed to the canonical frozen/ paths")
    if output.exists() or negative_output.exists():
        raise SystemExit("refusing to overwrite an existing frozen manifest")
    main_manifest, negative_manifest = build_manifests()
    validate_negative_manifest(main_manifest, negative_manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".dh-pilot-01-freeze-", dir=output.parent))
    staged_negative = stage / "negative-gates-v1.json"
    staged_main = stage / "dh-pilot-01-v1.json"
    try:
        write_json_once(staged_negative, negative_manifest)
        frozen_hashes = {
            _repo_relative(path): sha256_file(path)
            for path in _freeze_hash_paths(require_negative=False)
        }
        frozen_hashes[_repo_relative(negative_output)] = sha256_file(staged_negative)
        main_manifest["frozen_file_hashes"] = dict(sorted(frozen_hashes.items()))
        main_manifest[MANIFEST_HASH_FIELD] = manifest_payload_sha256(main_manifest)
        validate_main_manifest(main_manifest)
        write_json_once(staged_main, main_manifest)
        if output.exists() or negative_output.exists():
            raise FileExistsError("frozen output appeared during staging")
        staged_negative.rename(negative_output)
        try:
            staged_main.rename(output)
        except BaseException:
            if negative_output.exists() and not staged_negative.exists():
                try:
                    negative_output.rename(staged_negative)
                except BaseException:
                    pass
            raise
    finally:
        if stage.exists() and stage.parent.resolve() == output.parent.resolve():
            shutil.rmtree(stage)
    print(json.dumps({"manifest": str(output), "expected_logs": len(main_manifest["expected_logs"]), "frozen_files": len(main_manifest["frozen_file_hashes"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
