"""Batch orchestration with strict frozen-input and atomic raw-batch writes."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Iterator, Mapping

from .contracts import generator_view, read_json, sha256_file, sha256_json
from .engine import eligibility_allows, not_entered_r_log, run_confirmation, run_formation
from .negative import run_injection
from .posthoc import build_posthoc_overlay
from .protocol import (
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


SIMULATION_ARM_KEYS = {"fidelity", "cue", "source_arm", "fragment_callable"}
MANIFEST_HASH_FIELD = "manifest_payload_sha256"
MANIFEST_CONTRACT_HASH_FIELD = "manifest_contract_sha256"
MANIFEST_CONTRACT_FIELDS = (
    "schema_version",
    "batch_id",
    "experiment_root",
    "evidence_role",
    "r7_fingerprints",
    "k4_permanent_failure_ledger",
    "protected_roots",
    "protected_file_count",
    "protected_manifest_aggregate_sha256",
    "generator_visible",
    "audit_only",
    "f_matrix",
    "r_matrix",
    "expected_logs",
    "expected_log_counts",
    "raw_log_dir",
    "overwrite_policy",
    "tolerances",
    "formal_results_may_not_tune_this_manifest",
    "preregistration_integrity",
    "negative_manifest",
)
EXPECTED_MANIFEST_CONTRACT_SHA256 = "84b2a1960c9db1e7fd1eeee8771d9db0d5c474db173f33e400317eb9644bf330"
NEGATIVE_MANIFEST_PATH = "experiments/mcsk_v0/frozen/negative-gates-v1.json"
EXPECTED_COMPONENT_HISTORY = {
    "fragments": [
        {"fragment_id": "HIST-MOVE", "sequence": ["move_self"], "acquired_before_T0": True},
        {
            "fragment_id": "HIST-CARRY",
            "sequence": ["grasp_object", "move_self_with_object", "release_object"],
            "acquired_before_T0": True,
        },
        {"fragment_id": "HIST-SIGNAL", "sequence": ["emit_concrete_signal"], "acquired_before_T0": True},
        {"fragment_id": "HIST-INSPECT", "sequence": ["attend", "look"], "acquired_before_T0": True},
        {"fragment_id": "HIST-CONSUME", "sequence": ["consume_accessible_object"], "acquired_before_T0": True},
        {"fragment_id": "HIST-RELEASE", "sequence": ["release_held_object"], "acquired_before_T0": True},
    ],
    "source_bound_T0_sequence_before_T0": False,
    "cross_actor_complete_sequence_before_T0": False,
}
PREREGISTRATION_INTEGRITY = {
    "retired_draft_conditions": {
        "formation_seeds": list(range(4101, 4109)),
        "confirmation_tapes": list(range(9101, 9104)),
        "reason": "prefreeze runner-unit test exercised draft conditions in a temporary directory",
        "retained_raw_logs": 0,
        "used_for_tuning_or_acceptance": False,
    },
    "formal_conditions": {
        "formation_seeds": list(F_SEEDS),
        "confirmation_tapes": list(R_TAPES),
        "first_engine_execution_must_follow_manifest_freeze": True,
    },
}


def project_simulation_arm(arm_config: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in arm_config.items() if key in SIMULATION_ARM_KEYS}


def manifest_payload_sha256(manifest: Mapping[str, Any]) -> str:
    payload = dict(manifest)
    payload.pop(MANIFEST_HASH_FIELD, None)
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def manifest_contract_sha256(manifest: Mapping[str, Any]) -> str:
    payload = {field: manifest.get(field) for field in MANIFEST_CONTRACT_FIELDS}
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _ordered_equal(actual: Any, expected: Any) -> bool:
    if isinstance(actual, Mapping) and isinstance(expected, Mapping):
        return list(actual) == list(expected) and all(
            _ordered_equal(actual[key], expected[key]) for key in expected
        )
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _ordered_equal(left, right) for left, right in zip(actual, expected, strict=True)
        )
    return actual == expected


def _expected_frozen_paths(repo_root: Path) -> dict[str, Path]:
    experiment_root = repo_root / "experiments/mcsk_v0"
    paths: list[Path] = []
    for relative_root in ("mcsk_v0", "tools", "tests"):
        root = experiment_root / relative_root
        if root.is_dir():
            paths.extend(path for path in root.rglob("*.py") if "__pycache__" not in path.parts)
    paths.extend(
        [
            experiment_root / "frozen/protected-paths.sha256",
            experiment_root / "frozen/environment-baseline.json",
            experiment_root / "frozen/negative-gates-v1.json",
        ]
    )
    missing = [path for path in paths if not path.is_file()]
    if missing:
        raise RuntimeError(f"required frozen file missing: {missing[0]}")
    ordered = sorted({path.resolve() for path in paths}, key=lambda path: str(path).casefold())
    return {path.relative_to(repo_root.resolve()).as_posix(): path for path in ordered}


def validate_main_manifest(manifest: Mapping[str, Any]) -> dict[str, int]:
    expected_keys = (
        "schema_version",
        "batch_id",
        "frozen_at",
        "experiment_root",
        "evidence_role",
        MANIFEST_CONTRACT_HASH_FIELD,
        "r7_fingerprints",
        "k4_permanent_failure_ledger",
        "protected_roots",
        "protected_file_count",
        "protected_manifest_aggregate_sha256",
        "generator_visible",
        "audit_only",
        "f_matrix",
        "r_matrix",
        "expected_logs",
        "expected_log_counts",
        "raw_log_dir",
        "overwrite_policy",
        "tolerances",
        "formal_results_may_not_tune_this_manifest",
        "preregistration_integrity",
        "negative_manifest",
        "frozen_file_hashes",
        MANIFEST_HASH_FIELD,
    )
    claimed_hash = manifest.get(MANIFEST_HASH_FIELD)
    actual_hash = manifest_payload_sha256(manifest)
    if not isinstance(claimed_hash, str) or len(claimed_hash) != 64 or claimed_hash != actual_hash:
        raise RuntimeError("frozen main manifest payload hash is missing or mismatched")
    if manifest.get("schema_version") != 1 or manifest.get("batch_id") != BATCH_ID:
        raise RuntimeError("frozen main manifest identity/schema mismatch")
    if manifest.get("experiment_root") != "experiments/mcsk_v0":
        raise RuntimeError("frozen main manifest experiment_root mismatch")

    formal_logs = expected_log_entries()
    negative_logs = negative_log_entries()
    expected_all = formal_logs + negative_logs
    if manifest.get("expected_logs") != expected_all:
        raise RuntimeError("frozen expected_logs identity or order mismatch")
    expected_counts = {
        "formation": 16,
        "confirmation_superset": 384,
        "negative_gates": 9,
        "total": 409,
    }
    if manifest.get("expected_log_counts") != expected_counts:
        raise RuntimeError("frozen expected_log_counts mismatch")

    expected_f_matrix = {
        "slots": [
            {"slot": slot, "seed": seed, "arms": list(F_ARMS)}
            for slot, seed in enumerate(F_SEEDS)
        ],
        "random_conditions": {
            f"F{slot:02d}": f_random_conditions(slot, seed)
            for slot, seed in enumerate(F_SEEDS)
        },
    }
    if not _ordered_equal(manifest.get("f_matrix"), expected_f_matrix):
        raise RuntimeError("frozen F matrix, condition keys, or condition values mismatch")

    expected_r_matrix = {
        "fresh_tapes": list(R_TAPES),
        "arms": R_ARMS,
        "random_conditions": {
            f"F{slot:02d}-R{tape_index:02d}": r_random_conditions(slot, tape)
            for slot, _seed in enumerate(F_SEEDS)
            for tape_index, tape in enumerate(R_TAPES)
        },
    }
    if not _ordered_equal(manifest.get("r_matrix"), expected_r_matrix):
        raise RuntimeError("frozen R matrix, condition keys, or condition values mismatch")
    if manifest.get("negative_manifest") != NEGATIVE_MANIFEST_PATH:
        raise RuntimeError("frozen negative-manifest binding mismatch")
    if manifest.get("preregistration_integrity") != PREREGISTRATION_INTEGRITY:
        raise RuntimeError("preregistration integrity note mismatch")
    generator = manifest.get("generator_visible")
    if not isinstance(generator, Mapping) or not _ordered_equal(
        generator.get("component_history"), EXPECTED_COMPONENT_HISTORY
    ):
        raise RuntimeError("generator component_history registry/schema mismatch")
    if tuple(manifest) != expected_keys:
        raise RuntimeError("frozen main manifest schema/order mismatch")
    if (
        manifest.get(MANIFEST_CONTRACT_HASH_FIELD) != EXPECTED_MANIFEST_CONTRACT_SHA256
        or manifest_contract_sha256(manifest) != EXPECTED_MANIFEST_CONTRACT_SHA256
    ):
        raise RuntimeError("frozen full manifest contract differs from the code-anchored preregistration")
    return {"formation": 16, "confirmation": 384, "negative": 9, "total": 409}


def validate_negative_manifest(
    main_manifest: Mapping[str, Any], negative_manifest: Mapping[str, Any]
) -> None:
    expected_keys = (
        "schema_version",
        "batch_id",
        "frozen_at",
        "experiment_root",
        "expected_logs",
        "injections",
        "overwrite_policy",
    )
    if tuple(negative_manifest) != expected_keys:
        raise RuntimeError("negative manifest schema keys mismatch")
    if negative_manifest.get("schema_version") != 1:
        raise RuntimeError("negative manifest schema_version mismatch")
    if negative_manifest.get("batch_id") != "E4-NEGATIVE-GATES-v1":
        raise RuntimeError("negative manifest batch_id mismatch")
    if negative_manifest.get("frozen_at") != main_manifest.get("frozen_at"):
        raise RuntimeError("main/negative manifest frozen_at mismatch")
    if negative_manifest.get("experiment_root") != "experiments/mcsk_v0":
        raise RuntimeError("negative manifest experiment_root mismatch")
    expected_logs = negative_log_entries()
    if negative_manifest.get("expected_logs") != expected_logs:
        raise RuntimeError("negative manifest expected_logs identity/order mismatch")
    expected_injections = [
        {"run_id": run_id, "expected": "rejected_at_earliest_contract"}
        for run_id in NEGATIVE_GATES
    ]
    if negative_manifest.get("injections") != expected_injections:
        raise RuntimeError("negative manifest injection identity/order mismatch")
    if negative_manifest.get("overwrite_policy") != "refuse":
        raise RuntimeError("negative manifest overwrite policy mismatch")
    main_negative = [
        entry
        for entry in main_manifest.get("expected_logs", [])
        if isinstance(entry, Mapping) and str(entry.get("log_path", "")).startswith("raw/E4-NEGATIVE-GATES/")
    ]
    if main_negative != expected_logs:
        raise RuntimeError("main/negative manifest expected-log binding mismatch")


def verify_frozen_files(manifest: Mapping[str, Any], repo_root: Path) -> None:
    validate_main_manifest(manifest)
    frozen_hashes = manifest.get("frozen_file_hashes")
    if not isinstance(frozen_hashes, Mapping) or not frozen_hashes:
        raise RuntimeError("frozen_file_hashes must be a non-empty complete mapping")
    expected_paths = _expected_frozen_paths(repo_root.resolve())
    if list(frozen_hashes) != list(expected_paths):
        missing = sorted(set(expected_paths) - set(frozen_hashes))
        extra = sorted(set(frozen_hashes) - set(expected_paths))
        raise RuntimeError(f"frozen_file_hashes set mismatch: missing={missing}, extra={extra}")
    for relative, path in expected_paths.items():
        expected = frozen_hashes[relative]
        if not isinstance(expected, str) or len(expected) != 64:
            raise RuntimeError(f"invalid frozen SHA-256: {relative}")
        actual = sha256_file(path)
        if actual != expected:
            raise RuntimeError(f"frozen file changed after preregistration: {relative}")


def _write_staged_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


@contextlib.contextmanager
def _reserve_batch(
    *, experiment_root: Path, batch_key: str, final_raw_dir: Path, final_summary: Path
) -> Iterator[None]:
    lock_root = experiment_root / ".batch-locks"
    lock_root.mkdir(parents=True, exist_ok=True)
    lock_path = lock_root / f"{batch_key}.lock"
    try:
        with lock_path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(f"pid={os.getpid()}\n")
    except FileExistsError as exc:
        raise FileExistsError(f"batch is already reserved or a prior commit was interrupted: {lock_path}") from exc
    try:
        if final_raw_dir.exists() or final_summary.exists():
            existing = final_raw_dir if final_raw_dir.exists() else final_summary
            raise FileExistsError(f"refusing partial/overwrite run; output already exists: {existing}")
        yield
    finally:
        # A one-sided formal commit is a recovery condition, not a rerunnable
        # batch.  Preserve the exclusive lock if a catastrophic rollback ever
        # leaves only one of raw/summary present.
        partial_commit = final_raw_dir.exists() != final_summary.exists()
        if not partial_commit:
            lock_path.unlink(missing_ok=True)
        try:
            lock_root.rmdir()
        except OSError:
            pass


def _commit_staged_batch(
    *,
    experiment_root: Path,
    batch_key: str,
    final_raw_dir: Path,
    final_summary: Path,
    records: list[tuple[str, Mapping[str, Any]]],
    summary: Mapping[str, Any],
) -> None:
    staging_root = experiment_root / ".batch-staging"
    staging_root.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f"{batch_key}-", dir=staging_root))
    staged_raw = stage / "raw"
    staged_summary = stage / "summary.json"
    try:
        seen: set[str] = set()
        raw_log_sha256: dict[str, str] = {}
        for run_id, record in records:
            if run_id in seen:
                raise RuntimeError(f"duplicate staged run_id: {run_id}")
            seen.add(run_id)
            staged_path = staged_raw / f"{run_id}.json"
            _write_staged_json(staged_path, record)
            raw_log_sha256[run_id] = sha256_file(staged_path)
        summary_with_hashes = dict(summary)
        summary_with_hashes["raw_log_sha256"] = raw_log_sha256
        _write_staged_json(staged_summary, summary_with_hashes)
        if final_raw_dir.exists() or final_summary.exists():
            existing = final_raw_dir if final_raw_dir.exists() else final_summary
            raise FileExistsError(f"refusing concurrent overwrite; output appeared during staging: {existing}")
        final_raw_dir.parent.mkdir(parents=True, exist_ok=True)
        final_summary.parent.mkdir(parents=True, exist_ok=True)
        staged_raw.rename(final_raw_dir)
        try:
            staged_summary.rename(final_summary)
        except BaseException:
            # Roll the directory rename back before removing staging.  If that
            # exceptional rollback also fails, _reserve_batch keeps its lock so
            # the partial formal evidence cannot be mistaken for a rerunnable
            # or complete batch.
            if final_raw_dir.exists() and not staged_raw.exists():
                try:
                    final_raw_dir.rename(staged_raw)
                except BaseException:
                    pass
            raise
    finally:
        if stage.exists() and stage.is_dir() and stage.parent.resolve() == staging_root.resolve():
            shutil.rmtree(stage)
        try:
            staging_root.rmdir()
        except OSError:
            pass


def run_f_batch(*, manifest: Mapping[str, Any], experiment_root: Path) -> dict[str, Any]:
    generator = generator_view(manifest)
    specs: list[tuple[int, int, str, str]] = []
    for slot, seed in enumerate(F_SEEDS):
        for arm in F_ARMS:
            run_id = f"F{slot:02d}-{arm}"
            specs.append((slot, seed, arm, run_id))
    final_raw = experiment_root / "raw/DH-PILOT-01-F"
    final_summary = experiment_root / "results/DH-PILOT-01-F-run.json"
    with _reserve_batch(
        experiment_root=experiment_root,
        batch_key="DH-PILOT-01-F",
        final_raw_dir=final_raw,
        final_summary=final_summary,
    ):
        counts = {"PASS": 0, "FAIL": 0, "INCONCLUSIVE": 0, "NOT ENTERED": 0}
        eligibility_counts = {"FWD": 0, "MEM": 0, "NONE": 0, "CONTROL_ONLY": 0}
        records: list[tuple[str, Mapping[str, Any]]] = []
        for slot, seed, arm, run_id in specs:
            conditions = manifest["f_matrix"]["random_conditions"][f"F{slot:02d}"]
            log = run_formation(
                run_id=run_id,
                slot=slot,
                seed=seed,
                source_arm=arm,
                conditions=conditions,
                generator_config=generator,
            )
            records.append((run_id, log))
            counts[log["verdict"]] += 1
            eligibility_counts[log["eligibility"]] += 1
        summary = {
            "schema_version": 1,
            "batch": "DH-PILOT-01-F",
            MANIFEST_HASH_FIELD: manifest[MANIFEST_HASH_FIELD],
            MANIFEST_CONTRACT_HASH_FIELD: manifest[MANIFEST_CONTRACT_HASH_FIELD],
            "entered_logs": len(specs),
            "verdict_counts": counts,
            "eligibility_counts": eligibility_counts,
            "selection_rule": "all eight visible slots plus their paired hidden controls; no seed selection",
        }
        _commit_staged_batch(
            experiment_root=experiment_root,
            batch_key="DH-PILOT-01-F",
            final_raw_dir=final_raw,
            final_summary=final_summary,
            records=records,
            summary=summary,
        )
    return summary


def _committed_f_hashes(experiment_root: Path) -> dict[str, str]:
    summary_path = experiment_root / "results/DH-PILOT-01-F-run.json"
    summary = read_json(summary_path)
    hashes = summary.get("raw_log_sha256")
    expected_ids = {f"F{slot:02d}-{arm}" for slot in range(len(F_SEEDS)) for arm in F_ARMS}
    if not isinstance(hashes, Mapping) or set(hashes) != expected_ids:
        raise RuntimeError("committed F summary raw hash index is missing or incomplete")
    checked: dict[str, str] = {}
    for run_id in sorted(expected_ids):
        claimed = str(hashes[run_id])
        path = experiment_root / f"raw/DH-PILOT-01-F/{run_id}.json"
        if len(claimed) != 64 or sha256_file(path) != claimed:
            raise RuntimeError(f"committed F raw hash mismatch: {run_id}")
        checked[run_id] = claimed
    return checked


def _load_f_pair(
    manifest: Mapping[str, Any],
    experiment_root: Path,
    slot: int,
    committed_hashes: Mapping[str, str],
    generator_hash: str,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    visible = read_json(experiment_root / f"raw/DH-PILOT-01-F/F{slot:02d}-VIS.json")
    hidden = read_json(experiment_root / f"raw/DH-PILOT-01-F/F{slot:02d}-HID.json")
    expected_seed = int(manifest["f_matrix"]["slots"][slot]["seed"])
    expected_conditions = manifest["f_matrix"]["random_conditions"][f"F{slot:02d}"]
    for arm, log in (("VIS", visible), ("HID", hidden)):
        expected_run_id = f"F{slot:02d}-{arm}"
        expected_identity = {
            "run_id": expected_run_id,
            "batch": "DH-PILOT-01-F",
            "status": "ENTERED",
            "slot": slot,
            "seed": expected_seed,
            "source_arm": arm,
            "random_conditions": expected_conditions,
            "generator_input_hash": generator_hash,
        }
        mismatched = {
            key: {"expected": value, "actual": log.get(key)}
            for key, value in expected_identity.items()
            if log.get(key) != value
        }
        if mismatched:
            raise RuntimeError(f"F→R source binding mismatch at {expected_run_id}: {mismatched}")
        if expected_run_id not in committed_hashes:
            raise RuntimeError(f"F→R source lacks committed raw hash: {expected_run_id}")
    binding = {
        "formation_run_ids": {"VIS": f"F{slot:02d}-VIS", "HID": f"F{slot:02d}-HID"},
        "formation_raw_sha256": {
            "VIS": committed_hashes[f"F{slot:02d}-VIS"],
            "HID": committed_hashes[f"F{slot:02d}-HID"],
        },
        "formation_seed": expected_seed,
        "formation_random_conditions_sha256": sha256_json(expected_conditions),
        "generator_input_hash": generator_hash,
    }
    return visible, hidden, binding


def run_r_batch(*, manifest: Mapping[str, Any], experiment_root: Path) -> dict[str, Any]:
    generator = generator_view(manifest)
    generator_hash = sha256_json(generator)
    specs: list[tuple[int, int, int, str, str]] = []
    for slot, _seed in enumerate(F_SEEDS):
        for tape_index, tape in enumerate(R_TAPES):
            for arm in R_ARMS:
                run_id = f"F{slot:02d}-R{tape_index:02d}-{arm}"
                specs.append((slot, tape_index, tape, arm, run_id))
    final_raw = experiment_root / "raw/DH-PILOT-01-R"
    final_summary = experiment_root / "results/DH-PILOT-01-R-run.json"
    with _reserve_batch(
        experiment_root=experiment_root,
        batch_key="DH-PILOT-01-R",
        final_raw_dir=final_raw,
        final_summary=final_summary,
    ):
        committed_hashes = _committed_f_hashes(experiment_root)
        pairs = {
            slot: _load_f_pair(manifest, experiment_root, slot, committed_hashes, generator_hash)
            for slot in range(len(F_SEEDS))
        }
        counts = {"PASS": 0, "FAIL": 0, "INCONCLUSIVE": 0, "NOT ENTERED": 0}
        entered_by_family: dict[str, int] = {}
        records: list[tuple[str, Mapping[str, Any]]] = []
        for slot, tape_index, tape, arm, run_id in specs:
            visible, hidden, source_binding = pairs[slot]
            full_arm = R_ARMS[arm]
            simulation_arm = project_simulation_arm(full_arm)
            conditions = manifest["r_matrix"]["random_conditions"][f"F{slot:02d}-R{tape_index:02d}"]
            eligibility = str(visible.get("eligibility", "NONE"))
            gate = str(full_arm["gate"])
            if eligibility_allows(eligibility, gate):
                log = run_confirmation(
                    run_id=run_id,
                    slot=slot,
                    tape=tape,
                    arm=arm,
                    arm_config=simulation_arm,
                    visible_f_log=visible,
                    hidden_f_log=hidden,
                    conditions=conditions,
                    generator_config=generator,
                )
                log["family"] = full_arm["family"]
                log["required_gate"] = gate
            else:
                log = not_entered_r_log(
                    run_id=run_id,
                    slot=slot,
                    tape=tape,
                    arm=arm,
                    family=str(full_arm["family"]),
                    gate=gate,
                    eligibility=eligibility,
                    conditions=conditions,
                )
            if log["status"] != "NOT_ENTERED":
                overlay_mode = str(full_arm.get("overlay", "off"))
                log["posthoc_overlay"] = build_posthoc_overlay(overlay_mode, log)
                entered_by_family[log["family"]] = entered_by_family.get(log["family"], 0) + 1
            log["source_f_binding"] = source_binding
            records.append((run_id, log))
            counts[log["verdict"]] += 1
        summary = {
            "schema_version": 1,
            "batch": "DH-PILOT-01-R",
            MANIFEST_HASH_FIELD: manifest[MANIFEST_HASH_FIELD],
            MANIFEST_CONTRACT_HASH_FIELD: manifest[MANIFEST_CONTRACT_HASH_FIELD],
            "superset_logs": len(specs),
            "verdict_counts_before_pair_audit": counts,
            "entered_by_family": entered_by_family,
            "gating_rule": "all slots materialized; absent frozen prerequisites are NOT_ENTERED",
        }
        _commit_staged_batch(
            experiment_root=experiment_root,
            batch_key="DH-PILOT-01-R",
            final_raw_dir=final_raw,
            final_summary=final_summary,
            records=records,
            summary=summary,
        )
    return summary


def run_e4_batch(
    *,
    manifest: Mapping[str, Any],
    negative_manifest: Mapping[str, Any],
    experiment_root: Path,
) -> dict[str, Any]:
    validate_main_manifest(manifest)
    validate_negative_manifest(manifest, negative_manifest)
    final_raw = experiment_root / "raw/E4-NEGATIVE-GATES"
    final_summary = experiment_root / "results/E4-NEGATIVE-GATES-run.json"
    with _reserve_batch(
        experiment_root=experiment_root,
        batch_key="E4-NEGATIVE-GATES",
        final_raw_dir=final_raw,
        final_summary=final_summary,
    ):
        counts = {"PASS": 0, "FAIL": 0}
        rejection_codes: dict[str, str | None] = {}
        records: list[tuple[str, Mapping[str, Any]]] = []
        for run_id in NEGATIVE_GATES:
            log = run_injection(run_id)
            records.append((run_id, log))
            counts[log["verdict"]] += 1
            observed = log.get("observed_rejection") or {}
            rejection_codes[run_id] = observed.get("code")
        summary = {
            "schema_version": 1,
            "batch": "E4-NEGATIVE-GATES",
            MANIFEST_HASH_FIELD: manifest[MANIFEST_HASH_FIELD],
            MANIFEST_CONTRACT_HASH_FIELD: manifest[MANIFEST_CONTRACT_HASH_FIELD],
            "logs": len(records),
            "verdict_counts": counts,
            "rejection_codes": rejection_codes,
        }
        _commit_staged_batch(
            experiment_root=experiment_root,
            batch_key="E4-NEGATIVE-GATES",
            final_raw_dir=final_raw,
            final_summary=final_summary,
            records=records,
            summary=summary,
        )
    return summary
