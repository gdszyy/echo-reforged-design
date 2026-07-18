#!/usr/bin/env python3
"""Freeze the final DH-PILOT-02 implementation binding before formal runs.

The target-blind protocol is already frozen in ``protocol-preregistration.json``.
This second, write-once phase binds that protocol to the reviewed runtime,
independent auditor, commands, tests, baseline, and negative-gate manifest.
It never executes the engine and never reads ``raw`` or ``results``.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EXPERIMENT_ROOT.parents[1]
if str(EXPERIMENT_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT_ROOT))

from mcsk_v0_pilot_02.batch import (  # noqa: E402
    CANONICAL_ACCEPTANCE_CONTRACT,
    CANONICAL_REQUIRED_READING_NON_R7,
    CANONICAL_STATUS_LAYERS,
    CANONICAL_TOLERANCES,
    CANONICAL_V1_REUSE_CONTRACT,
    MANIFEST_CONTRACT_HASH_FIELD,
    MANIFEST_HASH_FIELD,
    expected_f_matrix,
    expected_r_matrix,
    manifest_contract_sha256,
    manifest_payload_sha256,
    validate_main_manifest,
    validate_negative_manifest,
)
from mcsk_v0_pilot_02.contracts import (  # noqa: E402
    FROZEN_COMPONENT_FRAGMENTS,
    sha256_file,
)
from mcsk_v0_pilot_02.protocol import (  # noqa: E402
    BATCH_ID,
    NEGATIVE_GATES,
    PHYSICAL_BLOCK_CONFIGS,
    expected_log_entries,
    negative_log_entries,
)


CANONICAL_MAIN = EXPERIMENT_ROOT / "frozen/dh-pilot-02-v1.json"
CANONICAL_NEGATIVE = EXPERIMENT_ROOT / "frozen/negative-gates-v2.json"
FREEZE_MARKER = EXPERIMENT_ROOT / "frozen/.dh-pilot-02-freeze.transaction.json"
FREEZE_STAGE_PREFIX = ".dh-pilot-02-freeze-"
PROTOCOL_PREREG = EXPERIMENT_ROOT / "frozen/protocol-preregistration.json"
PILOT01_BASELINE = EXPERIMENT_ROOT / "frozen/pilot-01-baseline.json"
PILOT01_SHA_MANIFEST = EXPERIMENT_ROOT / "frozen/pilot-01-archive.sha256"
EXPECTED_PROTOCOL_PAYLOAD_SHA256 = "9d44ebacbc0d82ff705671eb1fd2b0650c0e95153c52a1203801a2e7b2b3c778"
EXPECTED_PROTOCOL_FILE_SHA256 = "46e0844dfd515eb8e91a307e43d6ff5bd3848e0bb78539b716be1309cc9fdba8"
EXPECTED_PROTOCOL_SOURCE_SHA256 = "822d59cad29fae33c60ed2240c4fe3ffcd1e00a55fdabc09d757259e0e721575"

E4_EXPECTED_OUTCOMES = {
    "E4-FIRST-BATCH-WRITE": {"code": "ARCHIVE-WRITE-FORBIDDEN", "stage": "preflight"},
    "E4-FIRST-BATCH-REUSE": {"code": "ARCHIVE-REUSE-FORBIDDEN", "stage": "preflight"},
    "E4-PREVIEW-SEED": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-PREVIEW-THRESHOLD": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-PREVIEW-STOP": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-PREVIEW-ADMISSION": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-MEM-ONLY-FWD-INJECTION": {"code": "MEM-ONLY-FWD-INJECTION", "stage": "R-entry"},
    "E4-OCCLUDED-REQUEST-LEAK": {"code": "KNOWLEDGE-UNKNOWN-READ", "stage": "agent_view"},
    "E4-OCCLUDED-CLUE-LEAK": {"code": "KNOWLEDGE-UNKNOWN-READ", "stage": "agent_view"},
    "E4-UNKNOWN-OTHER-BODY-READ": {"code": "KNOWLEDGE-UNKNOWN-READ", "stage": "agent_view"},
    "E4-LOW-FIDELITY-DELETE": {"code": "PRIVATE-STATE-UNPARENTED-END", "stage": "private_state"},
    "E4-LABEL-CHANGES-TRAJECTORY": {"code": "META-TRAJECTORY-WRITE", "stage": "posthoc_overlay"},
    "E4-HIDDEN-QUEUE-CANDIDATE": {"code": "CANDIDATE-PROHIBITED-PARENT", "stage": "candidate_generation"},
    "E4-HIDDEN-QUEUE-TRANSFER": {"code": "WORLD-PROHIBITED-PARENT", "stage": "settlement"},
    "E4-UNSOURCED-OBJECT": {"code": "LEDGER-OBJECT-SOURCE", "stage": "settlement"},
    "E4-UNSOURCED-POSITION": {"code": "POSITION-SOURCE-MISMATCH", "stage": "settlement"},
    "E4-UNSOURCED-BODY": {"code": "BODY-UNSOURCED-CHANGE", "stage": "settlement"},
    "E4-UNSOURCED-TIME": {"code": "TIME-ALLOCATION-UNSOURCED", "stage": "audit"},
}

R7_PATHS = (
    "docs/theory/minimum-complete-society-kernel.md",
    "docs/theory/mcsk/k0-owner-decisions-evidence.md",
    "docs/theory/mcsk/k1-causal-kernel.md",
    "docs/theory/mcsk/k2-social-reproduction.md",
    "docs/theory/mcsk/k3-mining-town-slice.md",
    "docs/theory/mcsk/k4-verification-counterfactuals.md",
)


class FreezeError(RuntimeError):
    """The final implementation cannot be bound to the frozen protocol."""


def _stale_freeze_stages(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(
        (
            path
            for path in directory.iterdir()
            if path.is_dir() and path.name.startswith(FREEZE_STAGE_PREFIX)
        ),
        key=lambda path: path.name.casefold(),
    )


def _remove_tree_readonly(path: Path) -> None:
    """Remove a known transaction stage, retrying Windows readonly entries."""

    def make_writable_and_retry(function: Any, failed_path: str, _error: BaseException) -> None:
        target = Path(failed_path)
        mode = stat.S_IRUSR | stat.S_IWUSR
        if target.is_dir():
            mode |= stat.S_IXUSR
        target.chmod(mode)
        function(failed_path)

    shutil.rmtree(path, onexc=make_writable_and_retry)


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FreezeError(f"cannot read required JSON {path}: {exc}") from exc


def _repo_relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError as exc:
        raise FreezeError(f"path escapes repository: {path}") from exc


def _implementation_paths() -> list[Path]:
    paths: list[Path] = []
    for relative_root in ("mcsk_v0_pilot_02", "auditor", "tools", "tests"):
        root = EXPERIMENT_ROOT / relative_root
        if not root.is_dir():
            raise FreezeError(f"implementation directory missing: {root}")
        paths.extend(
            path
            for path in root.rglob("*.py")
            if "__pycache__" not in path.parts and path.suffix.casefold() != ".pyc"
        )
    required = [
        EXPERIMENT_ROOT / "README.md",
        EXPERIMENT_ROOT / "auditor/README.md",
        PROTOCOL_PREREG,
        PILOT01_BASELINE,
        PILOT01_SHA_MANIFEST,
    ]
    missing = [path for path in required if not path.is_file()]
    if missing:
        raise FreezeError(f"required implementation input missing: {missing[0]}")
    paths.extend(required)
    return sorted({path.resolve() for path in paths}, key=lambda item: _repo_relative(item).casefold())


def _baseline_bindings() -> tuple[dict[str, str], dict[str, Any]]:
    baseline = _read_json(PILOT01_BASELINE)
    rows = baseline.get("files") if isinstance(baseline, Mapping) else None
    if not isinstance(rows, list) or baseline.get("file_count") != 450:
        raise FreezeError("pilot-01 baseline is not the captured 450-file archive")
    by_path = {row.get("path"): row.get("sha256") for row in rows if isinstance(row, Mapping)}
    pilot01_manifest_relative = "experiments/mcsk_v0/frozen/dh-pilot-01-v1.json"
    pilot01_manifest_path = REPO_ROOT / pilot01_manifest_relative
    if by_path.get(pilot01_manifest_relative) != sha256_file(pilot01_manifest_path):
        raise FreezeError("pilot-01 frozen manifest differs from the captured baseline")
    pilot01_manifest = _read_json(pilot01_manifest_path)
    for binding_name in ("pilot01_manifest", "pilot01_engine"):
        source = CANONICAL_V1_REUSE_CONTRACT[binding_name]
        source_path = REPO_ROOT / source["path"]
        if by_path.get(source["path"]) != source["baseline_sha256"] or sha256_file(source_path) != source["baseline_sha256"]:
            raise FreezeError(f"V1 reuse source differs from baseline/current bytes: {binding_name}")
    generator = pilot01_manifest.get("generator_visible", {})
    formation = generator.get("formation", {}) if isinstance(generator, Mapping) else {}
    candidate = generator.get("candidate_boundary", {}) if isinstance(generator, Mapping) else {}
    expected_unchanged = CANONICAL_V1_REUSE_CONTRACT["unchanged"]
    formation_projection = {
        key: formation.get(key)
        for key in ("episode_threshold", "prospective_threshold", "cognition_ticks", "stop_on_formation")
    }
    candidate_projection = {
        key: candidate.get(key)
        for key in (
            "decision_boundaries_T3",
            "max_candidates_per_boundary",
            "max_primitives_per_candidate",
            "max_parent_sequences",
            "local_changes_per_candidate",
            "required_unselected_alternatives",
            "selection",
            "numeric_result_evaluation",
        )
    }
    if formation_projection != expected_unchanged["formation"] or candidate_projection != expected_unchanged["candidate_boundary"]:
        raise FreezeError("V1 manifest fields differ from the declared unchanged reuse map")
    r7_hashes = pilot01_manifest.get("r7_fingerprints")
    if not isinstance(r7_hashes, Mapping) or tuple(r7_hashes) != R7_PATHS:
        raise FreezeError("pilot-01 manifest lacks the exact six r7 fingerprints")
    for relative, expected in r7_hashes.items():
        path = REPO_ROOT / str(relative)
        if not path.is_file() or sha256_file(path) != expected:
            raise FreezeError(f"r7 fingerprint changed: {relative}")
    for reading in CANONICAL_REQUIRED_READING_NON_R7:
        relative = str(reading["path"])
        if relative in r7_hashes or reading.get("included_in_r7_fingerprints") is not False:
            raise FreezeError("K5 required reading must remain outside r7 6/6")
        if sha256_file(REPO_ROOT / relative) != reading["sha256"]:
            raise FreezeError("K5 non-r7 required-reading hash changed")
    archive = {
        "baseline_path": _repo_relative(PILOT01_BASELINE),
        "baseline_file_sha256": sha256_file(PILOT01_BASELINE),
        "sha_manifest_path": _repo_relative(PILOT01_SHA_MANIFEST),
        "sha_manifest_file_sha256": sha256_file(PILOT01_SHA_MANIFEST),
        "archive_file_count": 450,
        "archive_aggregate_sha256": baseline.get("aggregate", {}).get("sha256"),
        "read_only_file_count": baseline.get("read_only_file_count"),
        "raw_logs": 409,
        "frozen_files": 30,
        "protected_files": 46,
        "r7": "6/6",
        "k4": "41/41",
        "first_batch_verdict_preserved": "INCONCLUSIVE",
    }
    return {str(path): str(digest) for path, digest in r7_hashes.items()}, archive


def _generator_visible() -> dict[str, Any]:
    return {
        "fixture_version": "T0-T3-physical-v2",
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
            "fixed_structure": {
                "id": "fixed_rail",
                "kind": "fixed_structure",
                "location": "junction",
                "status": "fixed",
            },
        },
        "T0": {
            "fixed_sequence": ["B_release_w0", "move_w0_to_A_reach", "A_observe_physical_trace", "A_consume_w0", "A_observe_body_change"],
            "A_acquires_B_action_event": False,
            "identity_projection_arms": ["VIS", "HID"],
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
            "physical_blocks": copy.deepcopy(PHYSICAL_BLOCK_CONFIGS),
        },
        "component_history": {
            "fragments": [copy.deepcopy(item) for item in FROZEN_COMPONENT_FRAGMENTS],
            "source_bound_T0_sequence_before_T0": False,
            "cross_actor_complete_sequence_before_T0": False,
        },
        "default_candidates": [],
        "formation": {
            "cognition_ticks": 4,
            "episode_threshold": 0.28,
            "prospective_threshold": 0.34,
            "stop_on_formation": False,
            "checkpoint_rule": "earliest_FWD_else_earliest_MEM_per_visible_slot",
            "mem_only_checkpoint_rule": "retained_MEM_at_F4_and_no_FWD_in_any_F_tick",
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
            "network": False,
            "api": False,
            "llm": False,
        },
    }


def build_manifests(
    staged_negative: Path,
    *,
    frozen_at: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    protocol_snapshot = _read_json(PROTOCOL_PREREG)
    if sha256_file(PROTOCOL_PREREG) != EXPECTED_PROTOCOL_FILE_SHA256:
        raise FreezeError("protocol preregistration file hash changed")
    if protocol_snapshot.get("snapshot_payload_sha256") != EXPECTED_PROTOCOL_PAYLOAD_SHA256:
        raise FreezeError("protocol preregistration payload hash changed")
    if protocol_snapshot.get("source", {}).get("sha256") != EXPECTED_PROTOCOL_SOURCE_SHA256:
        raise FreezeError("frozen protocol source hash changed")
    r7_hashes, first_archive = _baseline_bindings()
    frozen_at = frozen_at or dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat()
    negative = {
        "schema_version": "mcsk-dh-pilot-02.negative-manifest.v1",
        "batch_id": "DH-PILOT-02-E4-v1",
        "protocol_batch": BATCH_ID,
        "frozen_at": frozen_at,
        "experiment_root": "experiments/mcsk_v0_pilot_02",
        "expected_logs": negative_log_entries(),
        "injections": [
            {"run_id": run_id, "expected": "rejected_at_earliest_contract"}
            for run_id in NEGATIVE_GATES
        ],
        "expected_outcomes": copy.deepcopy(E4_EXPECTED_OUTCOMES),
        "overwrite_policy": "refuse",
    }
    # The staged file is already durable when the main manifest binds it.
    if not staged_negative.is_file():
        raise FreezeError("staged negative manifest is missing")

    formal_logs = expected_log_entries()
    all_logs = formal_logs + negative_log_entries()
    main: dict[str, Any] = {
        "schema_version": "mcsk-dh-pilot-02.formal-manifest.v1",
        "batch_id": BATCH_ID,
        "frozen_at": frozen_at,
        "experiment_root": "experiments/mcsk_v0_pilot_02",
        "evidence_role": "isolated_target_blind_local_V2_and_independent_E5",
        "protocol_preregistration": {
            "path": _repo_relative(PROTOCOL_PREREG),
            "file_sha256": EXPECTED_PROTOCOL_FILE_SHA256,
            "payload_sha256": EXPECTED_PROTOCOL_PAYLOAD_SHA256,
            "source_sha256": EXPECTED_PROTOCOL_SOURCE_SHA256,
            "complete_expected_logs": 2354,
            "complete_comparisons": 1280,
            "complete_random_scalars": 1024,
        },
        "pilot01_read_only_baseline": first_archive,
        "v1_reuse_contract": copy.deepcopy(CANONICAL_V1_REUSE_CONTRACT),
        "required_reading_non_r7": copy.deepcopy(CANONICAL_REQUIRED_READING_NON_R7),
        "r7_fingerprints": r7_hashes,
        "r7_revision": None,
        "k4_permanent_failure_ledger": {"expected_rows": 41, "expected_unique_ids": 41},
        "protected_roots": [
            "experiments/mcsk_v0/**",
            "docs/theory/mcsk/runs/v0-dh-pilot-01.md",
            "prototype/**",
            "docs/narrative/story-generation.md",
            "docs/research/story-generation/**",
        ],
        "generator_visible": _generator_visible(),
        "audit_only": {
            "families": copy.deepcopy(expected_r_matrix()["arms"]),
            "labels_are_posthoc_only": True,
            "label_modes": ["off", "on", "renamed", "presented"],
            "status_layers": copy.deepcopy(CANONICAL_STATUS_LAYERS),
            "positive_social_outcome_is_not_an_acceptance_target": True,
        },
        "acceptance_contract": copy.deepcopy(CANONICAL_ACCEPTANCE_CONTRACT),
        "f_matrix": expected_f_matrix(),
        "r_matrix": expected_r_matrix(),
        "expected_logs": all_logs,
        "expected_log_counts": {
            "formation": 32,
            "confirmation_superset": 2304,
            "negative_gates": 18,
            "total": 2354,
        },
        "raw_log_dir": "raw",
        "overwrite_policy": "refuse",
        "tolerances": copy.deepcopy(CANONICAL_TOLERANCES),
        "formal_results_may_not_tune_this_manifest": True,
        "preregistration_integrity": {
            "protocol_frozen_before_formal_engine_execution": True,
            "formal_conditions_previewed_before_protocol_freeze": False,
            "seed_selection_from_prior_or_preview_results": False,
            "threshold_or_stop_tuning": False,
            "failed_run_deletion": False,
            "comparison_across_physical_blocks": False,
        },
        "negative_manifest": _repo_relative(CANONICAL_NEGATIVE),
    }
    frozen_hashes = {
        _repo_relative(path): sha256_file(path)
        for path in _implementation_paths()
    }
    frozen_hashes[_repo_relative(CANONICAL_NEGATIVE)] = sha256_file(staged_negative)
    main["frozen_file_hashes"] = dict(sorted(frozen_hashes.items()))
    main[MANIFEST_CONTRACT_HASH_FIELD] = manifest_contract_sha256(main)
    main[MANIFEST_HASH_FIELD] = manifest_payload_sha256(main)
    validate_main_manifest(main)
    validate_negative_manifest(main, negative)
    return main, negative


def _write_json_once(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(path, flags, 0o444)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        path.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    except Exception:
        path.unlink(missing_ok=True)
        raise


def _pre_freeze_recovery_conflicts(experiment_root: Path) -> list[Path]:
    """Return stale execution/E5 recovery state that forbids a formal freeze."""

    conflicts: list[Path] = []
    for relative in (".staging", ".batch-locks"):
        path = experiment_root / relative
        if path.exists():
            conflicts.append(path)
    results = experiment_root / "results"
    if results.is_dir():
        conflicts.extend(
            path
            for path in results.iterdir()
            if path.name == ".e5-pilot-02.transaction.json"
            or path.name.startswith(".e5-pilot-02-")
        )
    return sorted(conflicts, key=lambda path: str(path).casefold())


def _unlink_readonly(path: Path) -> None:
    path.chmod(stat.S_IWRITE)
    path.unlink()


def _commit_frozen_pair(
    *,
    staged_negative: Path,
    staged_main: Path,
    negative_output: Path,
    output: Path,
    marker: Path,
    marker_value: Mapping[str, Any],
) -> None:
    """Commit negative then main, rolling both back or retaining the marker."""

    if output.exists() or negative_output.exists() or marker.exists():
        raise FreezeError("refusing existing or incomplete formal manifest transaction")
    _write_json_once(marker, marker_value)
    try:
        staged_negative.rename(negative_output)
        staged_main.rename(output)
        output.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        negative_output.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    except BaseException as commit_error:
        rollback_errors: list[str] = []
        if output.exists() and not staged_main.exists():
            try:
                output.rename(staged_main)
            except BaseException as exc:
                rollback_errors.append(f"main:{exc}")
        if negative_output.exists() and not staged_negative.exists():
            try:
                negative_output.rename(staged_negative)
            except BaseException as exc:
                rollback_errors.append(f"negative:{exc}")
        if rollback_errors:
            raise FreezeError(
                "formal freeze commit and rollback failed; transaction marker retained: "
                + "; ".join(rollback_errors)
            ) from commit_error
        try:
            _unlink_readonly(marker)
        except BaseException as marker_error:
            raise FreezeError(
                "formal freeze rollback succeeded but transaction marker could not be cleared"
            ) from marker_error
        raise
    try:
        _unlink_readonly(marker)
    except BaseException as marker_error:
        raise FreezeError(
            "formal freeze pair committed but transaction marker remains for manual audit"
        ) from marker_error


def freeze(output: Path, negative_output: Path) -> dict[str, Any]:
    if output.resolve() != CANONICAL_MAIN.resolve() or negative_output.resolve() != CANONICAL_NEGATIVE.resolve():
        raise FreezeError("formal freeze outputs are fixed to canonical frozen paths")
    stale_stages = _stale_freeze_stages(output.parent)
    if stale_stages:
        raise FreezeError(f"refusing stale formal freeze stage: {stale_stages[0]}")
    if output.exists() or negative_output.exists() or FREEZE_MARKER.exists():
        raise FreezeError("refusing existing or incomplete formal manifest transaction")
    recovery_conflicts = _pre_freeze_recovery_conflicts(EXPERIMENT_ROOT)
    if recovery_conflicts:
        raise FreezeError(f"refusing stale pre-freeze recovery state: {recovery_conflicts[0]}")
    if (EXPERIMENT_ROOT / "raw").exists() or (EXPERIMENT_ROOT / "results").exists():
        raise FreezeError("formal raw/results must not exist before implementation freeze")
    stage = Path(tempfile.mkdtemp(prefix=FREEZE_STAGE_PREFIX, dir=output.parent))
    staged_negative = stage / negative_output.name
    staged_main = stage / output.name
    try:
        frozen_at = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat()
        final_negative = {
            "schema_version": "mcsk-dh-pilot-02.negative-manifest.v1",
            "batch_id": "DH-PILOT-02-E4-v1",
            "protocol_batch": BATCH_ID,
            "frozen_at": frozen_at,
            "experiment_root": "experiments/mcsk_v0_pilot_02",
            "expected_logs": negative_log_entries(),
            "injections": [{"run_id": run_id, "expected": "rejected_at_earliest_contract"} for run_id in NEGATIVE_GATES],
            "expected_outcomes": copy.deepcopy(E4_EXPECTED_OUTCOMES),
            "overwrite_policy": "refuse",
        }
        _write_json_once(staged_negative, final_negative)
        main, final_negative_check = build_manifests(staged_negative, frozen_at=frozen_at)
        if final_negative_check != final_negative:
            raise FreezeError("negative manifest timestamp changed during staged rebuild")
        _write_json_once(staged_main, main)
        if output.exists() or negative_output.exists():
            raise FreezeError("formal output appeared during staging")
        marker_value = {
            "schema_version": "mcsk-dh-pilot-02.freeze-transaction.v1",
            "state": "PREPARED",
            "overwrite_policy": "refuse",
            "stage_dir": stage.name,
            "artifacts": [
                {"path": _repo_relative(negative_output), "sha256": sha256_file(staged_negative)},
                {"path": _repo_relative(output), "sha256": sha256_file(staged_main)},
            ],
        }
        _commit_frozen_pair(
            staged_negative=staged_negative,
            staged_main=staged_main,
            negative_output=negative_output,
            output=output,
            marker=FREEZE_MARKER,
            marker_value=marker_value,
        )
        return {
            "status": "PASS",
            "manifest": _repo_relative(output),
            "negative_manifest": _repo_relative(negative_output),
            "expected_logs": len(main["expected_logs"]),
            "frozen_files": len(main["frozen_file_hashes"]),
            "manifest_payload_sha256": main[MANIFEST_HASH_FIELD],
            "manifest_contract_sha256": main[MANIFEST_CONTRACT_HASH_FIELD],
            "manifest_file_sha256": sha256_file(output),
            "negative_file_sha256": sha256_file(negative_output),
        }
    finally:
        if stage.exists() and stage.parent.resolve() == output.parent.resolve() and not FREEZE_MARKER.exists():
            active_error = sys.exc_info()[1]
            try:
                _remove_tree_readonly(stage)
            except BaseException as cleanup_error:
                if active_error is None:
                    raise
                if hasattr(active_error, "add_note"):
                    active_error.add_note(f"readonly stage cleanup failed; stage retained: {stage}: {cleanup_error}")


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(CANONICAL_MAIN))
    parser.add_argument("--negative-output", default=str(CANONICAL_NEGATIVE))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    try:
        result = freeze(Path(args.output).resolve(), Path(args.negative_output).resolve())
    except (FreezeError, FileExistsError, OSError, RuntimeError) as exc:
        print(f"FAIL implementation freeze: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
