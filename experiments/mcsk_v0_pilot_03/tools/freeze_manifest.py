#!/usr/bin/env python3
"""Freeze DH-PILOT-03 manifests after code, auditor, README, and baselines exist.

The tool is deliberately configurable: implementation bindings and read-only
baseline bindings are supplied or discovered at freeze time.  It never runs an
F, R, or E4 condition and refuses every overwrite or stale transaction state.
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

from mcsk_v0_pilot_03.batch import (  # noqa: E402
    CANONICAL_ACCEPTANCE_CONTRACT,
    CANONICAL_PROTOCOL_PREREGISTRATION,
    CANONICAL_R7_FINGERPRINT_PATHS,
    CANONICAL_R7_FINGERPRINT_SOURCE,
    CANONICAL_REQUIRED_READING_NON_R7,
    CANONICAL_STATUS_LAYERS,
    CANONICAL_TOLERANCES,
    CANONICAL_V1_REUSE_CONTRACT,
    PREREGISTRATION_INTEGRITY,
    expected_f_matrix,
    expected_frozen_inventory,
    expected_r_matrix,
    manifest_contract_sha256,
    manifest_payload_sha256,
    validate_main_manifest,
)
from mcsk_v0_pilot_03.contracts import FROZEN_COMPONENT_FRAGMENTS, deep_copy_json, sha256_file, sha256_json  # noqa: E402
from mcsk_v0_pilot_03.protocol import (  # noqa: E402
    BATCH_ID,
    COMMON_RANDOM_NUMBER_CERTIFICATE,
    COMPETITION_BLOCK_CONFIGS,
    COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT,
    EXPECTED_E4_LOGS,
    EXPECTED_F_LOGS,
    EXPECTED_R_LOGS,
    EXPECTED_RESULT_NAMES,
    LIMITATION_ATTRIBUTION_CONTRACT,
    LIMITATION_ATTRIBUTIONS,
    NEGATIVE_EXPECTED_OUTCOMES,
    NEGATIVE_GATES,
    PHYSICAL_BLOCK_CONFIGS,
    expected_comparison_entries,
    expected_log_entries,
    expected_random_scalar_counts,
    expected_unique_random_draw_counts,
    negative_log_entries,
)


CANONICAL_MAIN = EXPERIMENT_ROOT / "frozen/dh-pilot-03-v1.json"
CANONICAL_NEGATIVE = EXPERIMENT_ROOT / "frozen/negative-gates-v3.json"
CANONICAL_PROTOCOL = EXPERIMENT_ROOT / "frozen/protocol-preregistration.json"
CANONICAL_PRIOR_BASELINE = EXPERIMENT_ROOT / "frozen/prior-batches-baseline.json"
CANONICAL_PRIOR_BASELINE_SHA = EXPERIMENT_ROOT / "frozen/prior-batches-archive.sha256"
FREEZE_MARKER_NAME = ".dh-pilot-03-freeze.transaction.json"
FREEZE_STAGE_PREFIX = ".dh-pilot-03-freeze-"
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
E4_EXPECTED_OUTCOMES = deep_copy_json(NEGATIVE_EXPECTED_OUTCOMES)


class FreezeError(RuntimeError):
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


def _read_json(path: Path) -> Any:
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
        raise FreezeError(f"cannot read strict UTF-8 JSON: {path}") from exc


def _repo_relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError as exc:
        raise FreezeError(f"binding escapes repository: {path}") from exc


def _is_hex(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(character in "0123456789abcdef" for character in value)


def _serialized_json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _sha256_bytes(value: bytes) -> str:
    import hashlib

    return hashlib.sha256(value).hexdigest()


def _implementation_paths(extra: Iterable[Path] = ()) -> list[Path]:
    support = {
        CANONICAL_PROTOCOL.resolve(),
        CANONICAL_PRIOR_BASELINE.resolve(),
        CANONICAL_PRIOR_BASELINE_SHA.resolve(),
        CANONICAL_NEGATIVE.resolve(),
    }
    paths = {
        (REPO_ROOT / relative).resolve()
        for relative in expected_frozen_inventory(REPO_ROOT)
        if (REPO_ROOT / relative).resolve() not in support
    }
    extras = {Path(item).resolve() for item in extra}
    if extras - paths:
        raise FreezeError(f"extra implementation binding is outside the exact inventory: {sorted(str(path) for path in extras - paths)}")
    for path in paths:
        if not path.is_file():
            raise FreezeError(f"implementation binding is unavailable: {path}")
        try:
            path.relative_to(EXPERIMENT_ROOT.resolve())
        except ValueError as exc:
            raise FreezeError(f"implementation binding escapes experiment root: {path}") from exc
    return sorted(paths, key=lambda item: item.as_posix())


def _r7_fingerprints() -> dict[str, str]:
    source_path = (REPO_ROOT / CANONICAL_R7_FINGERPRINT_SOURCE["path"]).resolve()
    if not source_path.is_file() or sha256_file(source_path) != CANONICAL_R7_FINGERPRINT_SOURCE["sha256"]:
        raise FreezeError("canonical pilot-01 manifest no longer matches its frozen source hash")
    source = _read_json(source_path)
    fingerprints = source.get("r7_fingerprints") if isinstance(source, Mapping) else None
    if not isinstance(fingerprints, Mapping) or tuple(fingerprints) != CANONICAL_R7_FINGERPRINT_PATHS:
        raise FreezeError("canonical pilot-01 manifest lacks the exact ordered r7 6/6 fingerprints")
    rebuilt: dict[str, str] = {}
    for relative in CANONICAL_R7_FINGERPRINT_PATHS:
        expected = fingerprints.get(relative)
        path = (REPO_ROOT / relative).resolve()
        if not _is_hex(expected) or not path.is_file() or sha256_file(path) != expected:
            raise FreezeError(f"r7 fingerprint no longer matches canonical pilot-01 evidence: {relative}")
        rebuilt[relative] = str(expected)
    return rebuilt


def _prior_baseline_binding(baseline_path: Path, sha_manifest_path: Path) -> dict[str, Any]:
    baseline_path = baseline_path.resolve()
    sha_manifest_path = sha_manifest_path.resolve()
    for path in (baseline_path, sha_manifest_path):
        if not path.is_file():
            raise FreezeError(f"mandatory prior baseline file is unavailable: {path}")
        if path.stat().st_mode & WRITE_MASK:
            raise FreezeError(f"mandatory prior baseline file must be read-only: {path}")
    baseline = _read_json(baseline_path)
    scopes = baseline.get("scopes") if isinstance(baseline, Mapping) else None
    scope_ids = [row.get("scope_id") for row in scopes] if isinstance(scopes, list) and all(isinstance(row, Mapping) for row in scopes) else []
    batch_ids = [row.get("batch_id") for row in scopes] if isinstance(scopes, list) and all(isinstance(row, Mapping) for row in scopes) else []
    verifier_runs = baseline.get("verifier_runs", {}) if isinstance(baseline, Mapping) else {}
    observations = verifier_runs.get("observations", []) if isinstance(verifier_runs, Mapping) else []
    if (
        baseline.get("schema_version") != "mcsk-dh-pilot-03.prior-batches-baseline.v1"
        or baseline.get("baseline_id") != "DH-PILOT-03-E0-PRIOR-BATCHES"
        or scope_ids != ["pilot01", "pilot02"]
        or batch_ids != ["DH-PILOT-01-v1", "DH-PILOT-02-v1"]
        or verifier_runs.get("requested") is not True
        or verifier_runs.get("all_pass") is not True
        or verifier_runs.get("execution_mode") != "subprocess"
        or [row.get("scope_id") for row in observations if isinstance(row, Mapping)] != ["pilot01", "pilot02"]
        or any(not isinstance(row, Mapping) or row.get("verdict") != "PASS" or row.get("exit_code") != 0 for row in observations)
    ):
        raise FreezeError("mandatory prior baseline lacks two recorded PASS verifier exits")
    combined = baseline.get("combined", {})
    if (
        not isinstance(combined, Mapping)
        or combined.get("scope_count") != 2
        or combined.get("sha_manifest") != "experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256"
        or not _is_hex(combined.get("aggregate_sha256"))
        or _sha256_bytes(sha_manifest_path.read_bytes()) != combined.get("aggregate_sha256")
    ):
        raise FreezeError("mandatory prior baseline combined scope contract mismatch")
    invariants = baseline.get("prior_invariants", {})
    if (
        not isinstance(invariants, Mapping)
        or invariants.get("r7", {}).get("value") != "6/6"
        or invariants.get("k4", {}).get("value") != "41/41"
    ):
        raise FreezeError("mandatory prior baseline does not preserve r7 6/6 and K4 41/41")
    return {
        "baseline_id": baseline["baseline_id"],
        "json_path": "experiments/mcsk_v0_pilot_03/frozen/prior-batches-baseline.json",
        "json_sha256": sha256_file(baseline_path),
        "sha_manifest_path": "experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256",
        "sha_manifest_sha256": sha256_file(sha_manifest_path),
        "combined_aggregate_sha256": combined.get("aggregate_sha256"),
        "scope_batches": batch_ids,
        "verifier_scope_ids": ["pilot01", "pilot02"],
        "verifiers_all_pass": True,
    }


def _generator_visible() -> dict[str, Any]:
    """Exact target-blind V1 mechanism view plus the two V3 input factors."""

    return {
        "fixture_version": "T0-T3-physical-v3",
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
            "fixed_structure": {"id": "fixed_rail", "kind": "fixed_structure", "location": "junction", "status": "fixed"},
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
            "competition_blocks": copy.deepcopy(COMPETITION_BLOCK_CONFIGS),
        },
        "component_history": {
            "fragments": [deep_copy_json(item) for item in FROZEN_COMPONENT_FRAGMENTS],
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


def _protocol_binding(protocol_preregistration: Path) -> tuple[dict[str, Any], Mapping[str, Any]]:
    protocol_preregistration = protocol_preregistration.resolve()
    if not protocol_preregistration.is_file() or protocol_preregistration.stat().st_mode & WRITE_MASK:
        raise FreezeError("protocol preregistration must exist and remain read-only")
    snapshot = _read_json(protocol_preregistration)
    if (
        snapshot.get("schema_version") != "mcsk-dh-pilot-03.protocol-snapshot.v1"
        or snapshot.get("batch_id") != BATCH_ID
        or snapshot.get("formal_conditions_executed") is not False
    ):
        raise FreezeError("protocol preregistration identity or no-execution certificate mismatch")
    payload_hash = snapshot.get("payload_sha256")
    source_hash = snapshot.get("source_sha256")
    if not _is_hex(payload_hash) or not _is_hex(source_hash):
        raise FreezeError("protocol preregistration lacks canonical hashes")
    payload = dict(snapshot)
    payload.pop("payload_sha256", None)
    if payload_hash != sha256_json(payload):
        raise FreezeError("protocol preregistration payload self-hash mismatch")
    protocol_source = EXPERIMENT_ROOT / "mcsk_v0_pilot_03/protocol.py"
    if (
        snapshot.get("source_path") != "experiments/mcsk_v0_pilot_03/mcsk_v0_pilot_03/protocol.py"
        or source_hash != sha256_file(protocol_source)
        or snapshot.get("negative_expected_outcomes") != NEGATIVE_EXPECTED_OUTCOMES
        or snapshot.get("counterfactual_stage_contribution_contract") != COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT
    ):
        raise FreezeError("protocol preregistration source, E4, or stage contract binding mismatch")
    derived = snapshot.get("derived_counts")
    scalar_counts = expected_random_scalar_counts()
    if derived != {
        "logs": {
            "formation": EXPECTED_F_LOGS,
            "confirmation_superset": EXPECTED_R_LOGS,
            "negative_gates": EXPECTED_E4_LOGS,
            "total": EXPECTED_F_LOGS + EXPECTED_R_LOGS + EXPECTED_E4_LOGS,
        },
        "r_cells": 24 * 6 * 2 * 2,
        "comparisons": {"total": len(expected_comparison_entries()), "q": 1152, "edges_per_cell": 6},
        "random_scalars": scalar_counts,
        "unique_sha_draws": expected_unique_random_draw_counts(),
        "results": len(EXPECTED_RESULT_NAMES),
    }:
        raise FreezeError("protocol preregistration derived counts drifted")
    binding = {
        **CANONICAL_PROTOCOL_PREREGISTRATION,
        "file_sha256": sha256_file(protocol_preregistration),
        "payload_sha256": str(payload_hash),
        "source_sha256": str(source_hash),
    }
    return binding, snapshot


def build_manifests(
    protocol_preregistration: Path,
    *,
    frozen_at: str,
    implementation_paths: Iterable[Path] = (),
    prior_baseline: Path = CANONICAL_PRIOR_BASELINE,
    prior_baseline_sha: Path = CANONICAL_PRIOR_BASELINE_SHA,
) -> tuple[dict[str, Any], dict[str, Any]]:
    protocol_binding, snapshot = _protocol_binding(Path(protocol_preregistration))
    baseline_binding = _prior_baseline_binding(prior_baseline, prior_baseline_sha)
    r7_fingerprints = _r7_fingerprints()
    implementation = _implementation_paths(implementation_paths)
    frozen_hashes = {_repo_relative(path): sha256_file(path) for path in implementation}
    frozen_hashes["experiments/mcsk_v0_pilot_03/frozen/protocol-preregistration.json"] = sha256_file(Path(protocol_preregistration))
    frozen_hashes["experiments/mcsk_v0_pilot_03/frozen/prior-batches-baseline.json"] = sha256_file(Path(prior_baseline))
    frozen_hashes["experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256"] = sha256_file(Path(prior_baseline_sha))
    negative = {
        "schema_version": "mcsk-dh-pilot-03.negative-manifest.v1",
        "batch_id": "DH-PILOT-03-E4-v1",
        "protocol_batch": BATCH_ID,
        "frozen_at": frozen_at,
        "experiment_root": "experiments/mcsk_v0_pilot_03",
        "expected_logs": negative_log_entries(),
        "injections": [{"run_id": run_id, "expected": "rejected_at_earliest_contract"} for run_id in NEGATIVE_GATES],
        "expected_outcomes": E4_EXPECTED_OUTCOMES,
        "overwrite_policy": "refuse",
    }
    negative["negative_manifest_payload_sha256"] = sha256_json(negative)
    negative_file_sha256 = _sha256_bytes(_serialized_json_bytes(negative))
    frozen_hashes["experiments/mcsk_v0_pilot_03/frozen/negative-gates-v3.json"] = negative_file_sha256
    frozen_hashes = dict(sorted(frozen_hashes.items()))
    expected_inventory = expected_frozen_inventory(REPO_ROOT)
    if list(frozen_hashes) != expected_inventory:
        missing = sorted(set(expected_inventory) - set(frozen_hashes))
        extra = sorted(set(frozen_hashes) - set(expected_inventory))
        raise FreezeError(f"exact frozen inventory mismatch; missing={missing}, extra={extra}")
    expected_counts = {
        "formation": EXPECTED_F_LOGS,
        "confirmation_superset": EXPECTED_R_LOGS,
        "negative_gates": EXPECTED_E4_LOGS,
        "total": EXPECTED_F_LOGS + EXPECTED_R_LOGS + EXPECTED_E4_LOGS,
    }
    manifest: dict[str, Any] = {
        "schema_version": "mcsk-dh-pilot-03.formal-manifest.v1",
        "batch_id": BATCH_ID,
        "frozen_at": frozen_at,
        "experiment_root": "experiments/mcsk_v0_pilot_03",
        "overwrite_policy": "refuse",
        "formal_results_may_not_tune_this_manifest": True,
        "protocol_preregistration": protocol_binding,
        "negative_manifest": "experiments/mcsk_v0_pilot_03/frozen/negative-gates-v3.json",
        "negative_manifest_file_sha256": negative_file_sha256,
        "negative_expected_outcomes": E4_EXPECTED_OUTCOMES,
        "preregistration_integrity": PREREGISTRATION_INTEGRITY,
        "acceptance_contract": CANONICAL_ACCEPTANCE_CONTRACT,
        "v1_reuse_contract": CANONICAL_V1_REUSE_CONTRACT,
        "required_reading_non_r7": CANONICAL_REQUIRED_READING_NON_R7,
        "tolerances": CANONICAL_TOLERANCES,
        "limitation_attribution_contract": LIMITATION_ATTRIBUTION_CONTRACT,
        "limitation_attributions": list(LIMITATION_ATTRIBUTIONS),
        "common_random_number_certificate": COMMON_RANDOM_NUMBER_CERTIFICATE,
        "expected_results": list(EXPECTED_RESULT_NAMES),
        "audit_only": {
            "status_layers": CANONICAL_STATUS_LAYERS,
            "positive_social_outcome_is_not_an_acceptance_target": True,
            "archive_completion_separate_from_mechanism_verdict": True,
        },
        "expected_logs": expected_log_entries() + negative_log_entries(),
        "expected_log_counts": expected_counts,
        "f_matrix": expected_f_matrix(),
        "r_matrix": expected_r_matrix(),
        "generator_visible": _generator_visible(),
        "frozen_file_hashes": frozen_hashes,
        "frozen_inventory": list(frozen_hashes),
        "prior_baseline": baseline_binding,
        "protocol_snapshot_payload_sha256": snapshot["payload_sha256"],
        "formal_conditions_executed_at_freeze": False,
        "r7_fingerprint_source": CANONICAL_R7_FINGERPRINT_SOURCE,
        "r7_fingerprints": r7_fingerprints,
        "r7_revision": None,
        "k4_permanent_failure_ledger": {"expected_rows": 41, "expected_unique_ids": 41},
    }
    manifest["manifest_contract_sha256"] = manifest_contract_sha256(manifest)
    manifest["manifest_payload_sha256"] = manifest_payload_sha256(manifest)
    validate_main_manifest(manifest)
    return manifest, negative


def _write_json_once(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
    except FileExistsError as exc:
        raise FreezeError(f"refusing overwrite: {path}") from exc


def _stale_freeze_stages(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(
        (path for path in directory.iterdir() if path.name.startswith(FREEZE_STAGE_PREFIX)),
        key=lambda path: path.name,
    )


def _remove_tree_readonly(path: Path) -> None:
    def onerror(function: Any, target: str, _exc: Any) -> None:
        target_path = Path(target)
        target_path.chmod(target_path.stat().st_mode | stat.S_IWUSR)
        function(target)

    if path.exists():
        shutil.rmtree(path, onerror=onerror)


remove_freeze_tree_readonly = _remove_tree_readonly


def _pre_freeze_recovery_conflicts(directory: Path) -> list[Path]:
    conflicts = _stale_freeze_stages(directory)
    marker = directory / FREEZE_MARKER_NAME
    if marker.exists():
        conflicts.append(marker)
    staging = directory / ".staging"
    if staging.exists():
        conflicts.append(staging)
    for path in (
        EXPERIMENT_ROOT / "raw",
        EXPERIMENT_ROOT / "results",
        EXPERIMENT_ROOT / ".batch-locks",
        EXPERIMENT_ROOT / ".staging",
    ):
        if path.exists():
            conflicts.append(path)
    return sorted(set(conflicts), key=lambda path: path.as_posix())


def _commit_frozen_pair(
    *,
    staged_negative: Path,
    staged_main: Path,
    negative_output: Path,
    output: Path,
    marker: Path,
    marker_value: Mapping[str, Any],
) -> None:
    if output.exists() or negative_output.exists() or marker.exists():
        raise FreezeError("refusing overwrite or stale freeze marker")
    _write_json_once(marker, marker_value)
    negative_moved = False
    try:
        staged_negative.rename(negative_output)
        negative_moved = True
        staged_main.rename(output)
    except BaseException:
        if negative_moved and negative_output.exists() and not staged_negative.exists():
            negative_output.rename(staged_negative)
        raise
    finally:
        if marker.exists():
            marker.chmod(marker.stat().st_mode | stat.S_IWUSR)
            marker.unlink()
    output.chmod(output.stat().st_mode & ~WRITE_MASK)
    negative_output.chmod(negative_output.stat().st_mode & ~WRITE_MASK)


def freeze(
    output: Path,
    negative_output: Path,
    *,
    protocol_preregistration: Path = CANONICAL_PROTOCOL,
    implementation_paths: Iterable[Path] = (),
    prior_baseline: Path = CANONICAL_PRIOR_BASELINE,
    prior_baseline_sha: Path = CANONICAL_PRIOR_BASELINE_SHA,
    frozen_at: str | None = None,
) -> dict[str, Any]:
    output = output.resolve()
    negative_output = negative_output.resolve()
    if output != CANONICAL_MAIN.resolve() or negative_output != CANONICAL_NEGATIVE.resolve():
        raise FreezeError("formal manifest freeze requires canonical output paths")
    if Path(protocol_preregistration).resolve() != CANONICAL_PROTOCOL.resolve():
        raise FreezeError("formal manifest freeze requires the canonical protocol snapshot")
    if Path(prior_baseline).resolve() != CANONICAL_PRIOR_BASELINE.resolve() or Path(prior_baseline_sha).resolve() != CANONICAL_PRIOR_BASELINE_SHA.resolve():
        raise FreezeError("formal manifest freeze requires canonical prior baseline JSON and SHA files")
    if output.parent != negative_output.parent:
        raise FreezeError("main and negative manifests must share one frozen directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    allowed_pre_freeze = {
        CANONICAL_PROTOCOL.resolve(),
        CANONICAL_PRIOR_BASELINE.resolve(),
        CANONICAL_PRIOR_BASELINE_SHA.resolve(),
    }
    existing_frozen = {
        path.resolve()
        for path in output.parent.iterdir()
        if path.is_file() and not path.name.startswith(FREEZE_STAGE_PREFIX)
    }
    if existing_frozen != allowed_pre_freeze:
        raise FreezeError(
            "frozen directory must contain exactly protocol and prior-baseline support files before manifest freeze"
        )
    conflicts = _pre_freeze_recovery_conflicts(output.parent)
    if output.exists() or negative_output.exists() or conflicts:
        raise FreezeError(f"refusing overwrite or recovery ambiguity: {[str(path) for path in conflicts]}")
    frozen_at = frozen_at or dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    manifest, negative = build_manifests(
        protocol_preregistration,
        frozen_at=frozen_at,
        implementation_paths=implementation_paths,
        prior_baseline=prior_baseline,
        prior_baseline_sha=prior_baseline_sha,
    )
    stage = Path(tempfile.mkdtemp(prefix=FREEZE_STAGE_PREFIX, dir=output.parent))
    marker = output.parent / FREEZE_MARKER_NAME
    try:
        staged_negative = stage / negative_output.name
        staged_main = stage / output.name
        _write_json_once(staged_negative, negative)
        _write_json_once(staged_main, manifest)
        _commit_frozen_pair(
            staged_negative=staged_negative,
            staged_main=staged_main,
            negative_output=negative_output,
            output=output,
            marker=marker,
            marker_value={"schema_version": "mcsk-dh-pilot-03.freeze-transaction.v1", "state": "PREPARED"},
        )
    finally:
        _remove_tree_readonly(stage)
    return manifest


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol-preregistration", type=Path, default=CANONICAL_PROTOCOL)
    parser.add_argument("--output", type=Path, default=CANONICAL_MAIN)
    parser.add_argument("--negative-output", type=Path, default=CANONICAL_NEGATIVE)
    parser.add_argument("--frozen-at")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    manifest = freeze(
        args.output,
        args.negative_output,
        protocol_preregistration=args.protocol_preregistration,
        frozen_at=args.frozen_at,
    )
    print(json.dumps({"output": str(args.output), "manifest_payload_sha256": manifest["manifest_payload_sha256"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
