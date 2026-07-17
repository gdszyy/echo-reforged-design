"""Isolated, overwrite-refusing DH-PILOT-02 batch orchestration.

No path, module, or output from another experiment is imported or opened here.
Formal batch functions are explicit entry points; importing this module is
data-only and never executes an F, R, or E4 condition.
"""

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
    EXPECTED_E4_LOGS,
    EXPECTED_F_LOGS,
    EXPECTED_R_LOGS,
    F_ARMS,
    F_MASTERS,
    NEGATIVE_GATES,
    PHYSICAL_BLOCKS,
    R_ARMS,
    R_MASTERS,
    expected_comparison_entries,
    expected_log_entries,
    f_random_condition_certificates,
    f_random_conditions,
    negative_log_entries,
    r_random_condition_certificates,
    r_random_conditions,
)


EXPERIMENT_ROOT = "experiments/mcsk_v0_pilot_02"
MANIFEST_HASH_FIELD = "manifest_payload_sha256"
MANIFEST_CONTRACT_HASH_FIELD = "manifest_contract_sha256"
SIMULATION_ARM_KEYS = {"fidelity", "cue", "source_arm", "fragment_callable", "gate"}
CANONICAL_PROTOCOL_PREREGISTRATION = {
    "path": "experiments/mcsk_v0_pilot_02/frozen/protocol-preregistration.json",
    "file_sha256": "46e0844dfd515eb8e91a307e43d6ff5bd3848e0bb78539b716be1309cc9fdba8",
    "payload_sha256": "9d44ebacbc0d82ff705671eb1fd2b0650c0e95153c52a1203801a2e7b2b3c778",
    "source_sha256": "822d59cad29fae33c60ed2240c4fe3ffcd1e00a55fdabc09d757259e0e721575",
    "complete_expected_logs": 2354,
    "complete_comparisons": 1280,
    "complete_random_scalars": 1024,
}
CANONICAL_NEGATIVE_MANIFEST = "experiments/mcsk_v0_pilot_02/frozen/negative-gates-v2.json"
PREREGISTRATION_INTEGRITY = {
    "protocol_frozen_before_formal_engine_execution": True,
    "formal_conditions_previewed_before_protocol_freeze": False,
    "seed_selection_from_prior_or_preview_results": False,
    "threshold_or_stop_tuning": False,
    "failed_run_deletion": False,
    "comparison_across_physical_blocks": False,
}
CANONICAL_PROPAGATION_FAMILIES = {
    "Qreq": {"family": "CF-14Q-request", "comparison_edge": "QREQ-ON__QREQ-OFF"},
    "Qclu": {"family": "CF-14Q-clue", "comparison_edge": "QCLU-ON__QCLU-OFF"},
    "Mreq": {"family": "CF-14M-request", "comparison_edge": "MREQ-VIS__MREQ-HID"},
    "Mclu": {"family": "CF-14M-clue", "comparison_edge": "MCLU-VIS__MCLU-HID"},
    "P": {"family": "CF-14P", "comparison_edge": "P-ON__P-OFF"},
}
CANONICAL_PROPAGATION_COVERAGE = {
    "families": CANONICAL_PROPAGATION_FAMILIES,
    "strata": {
        "tape_indices": list(range(len(R_MASTERS))),
        "physical_blocks": list(PHYSICAL_BLOCKS),
        "slot_pool": list(range(len(F_MASTERS))),
        "strata_per_family": len(R_MASTERS) * len(PHYSICAL_BLOCKS),
        "pairing": "same_slot_tape_and_physical_block_only",
    },
    "same_pair_witness": {
        "all_of": ["candidate_set_changed"],
        "any_of": ["selection_changed", "attempt_operation_changed", "settlement_status_changed"],
        "success_required": False,
        "social_outcome_required": False,
    },
    "stratum_verdict": {
        "structural_fail": "FAIL",
        "zero_entered_pairs": "NOT ENTERED",
        "entered_without_witness": "INCONCLUSIVE",
        "one_or_more_same_pair_witnesses": "PASS",
    },
    "family_verdict": {
        "all_8_strata_pass": "PASS",
        "any_stratum_fail": "FAIL",
        "otherwise": "INCONCLUSIVE",
    },
}
CANONICAL_TOLERANCES = {
    "population_inventory_position_body_sources": 0,
    "high_low_hard_accounts_anchors_private_semantics": 0,
    "meta_label_raw_trajectory": 0,
    "within_block_paired_random_conditions": 0,
    "cross_block_pairing_allowed": False,
}
CANONICAL_ACCEPTANCE_CONTRACT = {
    "frozen_before_formal_execution": True,
    "verdict_vocabulary": ["PASS", "FAIL", "INCONCLUSIVE", "NOT ENTERED"],
    "stopping_and_entry": {
        "formation_ticks": [1, 2, 3, 4],
        "stop_on_formation": False,
        "complete_F_required": True,
        "complete_R_static_superset_required": True,
        "failed_runs_preserved": True,
        "no_result_aware_retry": True,
    },
    "zero_tolerances": CANONICAL_TOLERANCES,
    "propagation_coverage": CANONICAL_PROPAGATION_COVERAGE,
}
CANONICAL_V1_REUSE_CONTRACT = {
    "pilot01_manifest": {
        "path": "experiments/mcsk_v0/frozen/dh-pilot-01-v1.json",
        "baseline_sha256": "9fa119d6a8cb1590b29ae682024018ccff44c4253fee70aef80084b110a222d2",
    },
    "pilot01_engine": {
        "path": "experiments/mcsk_v0/mcsk_v0/engine.py",
        "baseline_sha256": "238f7b7fe8f9b08df29b85ab0540797e89ee7a73154ac419617d2e41f4c1a036",
    },
    "unchanged": {
        "formation": {
            "episode_threshold": 0.28,
            "prospective_threshold": 0.34,
            "cognition_ticks": 4,
            "stop_on_formation": False,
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
        "settlement_thresholds": {
            "late_dependent_interrupt": 0.22,
            "signal_reply_completion": 0.15,
            "route_attempt_completion": 0.28,
            "object_release_completion": 0.18,
        },
    },
    "v2_additions": {
        "mem_only_cf15": True,
        "formation_slots": len(F_MASTERS),
        "r_tapes": len(R_MASTERS),
        "physical_blocks": len(PHYSICAL_BLOCKS),
        "propagation_coverage": True,
    },
}
CANONICAL_REQUIRED_READING_NON_R7 = [
    {
        "path": "docs/theory/mcsk/k5-owner-review-audit.md",
        "sha256": "62947c17d685a0fa7cc8867180720a16a59ae69287ce337e5c5106a875c06f3b",
        "role": "read_only_reference",
        "included_in_r7_fingerprints": False,
    }
]
CANONICAL_STATUS_LAYERS = [
    "NO_FORMATION",
    "NO_RECALL",
    "NO_RELEVANT_CANDIDATE",
    "CANDIDATE_NOT_SELECTED",
    "LEGAL_ABANDONMENT",
    "ATTEMPT_FAILED",
    "PHYSICAL_COMPLETION",
    "NOT_ENTERED",
]


def project_simulation_arm(arm_config: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in arm_config.items() if key in SIMULATION_ARM_KEYS}


def manifest_payload_sha256(manifest: Mapping[str, Any]) -> str:
    payload = dict(manifest)
    payload.pop(MANIFEST_HASH_FIELD, None)
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def manifest_contract_sha256(manifest: Mapping[str, Any]) -> str:
    """Hash the complete frozen manifest except its two self-identifying hashes."""

    payload = dict(manifest)
    payload.pop(MANIFEST_HASH_FIELD, None)
    payload.pop(MANIFEST_CONTRACT_HASH_FIELD, None)
    return sha256_json(payload)


def _ordered_equal(actual: Any, expected: Any) -> bool:
    if isinstance(actual, Mapping) and isinstance(expected, Mapping):
        return list(actual) == list(expected) and all(_ordered_equal(actual[key], expected[key]) for key in expected)
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _ordered_equal(left, right) for left, right in zip(actual, expected, strict=True)
        )
    return actual == expected


def _is_canonical_sha256(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def expected_f_matrix() -> dict[str, Any]:
    return {
        "slots": [
            {"slot": slot, "master": master, "arms": list(F_ARMS)}
            for slot, master in enumerate(F_MASTERS)
        ],
        "random_conditions": {
            f"F{slot:02d}": f_random_conditions(slot, master)
            for slot, master in enumerate(F_MASTERS)
        },
        "random_condition_certificates": {
            f"F{slot:02d}": f_random_condition_certificates(slot, master)
            for slot, master in enumerate(F_MASTERS)
        },
    }


def expected_r_matrix() -> dict[str, Any]:
    return {
        "masters": list(R_MASTERS),
        "physical_blocks": list(PHYSICAL_BLOCKS),
        "arms": R_ARMS,
        "random_conditions": {
            f"F{slot:02d}-R{tape_index:02d}-{block}": r_random_conditions(slot, tape_index, master, block)
            for slot in range(len(F_MASTERS))
            for tape_index, master in enumerate(R_MASTERS)
            for block in PHYSICAL_BLOCKS
        },
        "random_condition_certificates": {
            f"F{slot:02d}-R{tape_index:02d}-{block}": r_random_condition_certificates(slot, tape_index, master, block)
            for slot in range(len(F_MASTERS))
            for tape_index, master in enumerate(R_MASTERS)
            for block in PHYSICAL_BLOCKS
        },
        "comparison_edges": expected_comparison_entries(),
    }


def validate_main_manifest(manifest: Mapping[str, Any]) -> dict[str, int]:
    if manifest.get("batch_id") != BATCH_ID:
        raise RuntimeError("frozen main manifest batch identity mismatch")
    if manifest.get("experiment_root") != EXPERIMENT_ROOT:
        raise RuntimeError("frozen main manifest experiment_root mismatch")
    if manifest.get("overwrite_policy") != "refuse":
        raise RuntimeError("formal overwrite policy must be refuse")
    if manifest.get("formal_results_may_not_tune_this_manifest") is not True:
        raise RuntimeError("formal manifest must prohibit result-aware tuning")
    claimed_hash = manifest.get(MANIFEST_HASH_FIELD)
    if not _is_canonical_sha256(claimed_hash):
        raise RuntimeError("frozen main manifest payload hash must be present as canonical 64-hex")
    if claimed_hash != manifest_payload_sha256(manifest):
        raise RuntimeError("frozen main manifest payload hash mismatch")
    claimed_contract = manifest.get(MANIFEST_CONTRACT_HASH_FIELD)
    if not _is_canonical_sha256(claimed_contract):
        raise RuntimeError("frozen main manifest contract hash must be present as canonical 64-hex")
    if claimed_contract != manifest_contract_sha256(manifest):
        raise RuntimeError("frozen main manifest contract hash mismatch")
    if not _ordered_equal(manifest.get("protocol_preregistration"), CANONICAL_PROTOCOL_PREREGISTRATION):
        raise RuntimeError("formal manifest is not bound to the canonical frozen protocol preregistration")
    if manifest.get("negative_manifest") != CANONICAL_NEGATIVE_MANIFEST:
        raise RuntimeError("formal manifest is not bound to the canonical negative manifest")
    if not _ordered_equal(manifest.get("preregistration_integrity"), PREREGISTRATION_INTEGRITY):
        raise RuntimeError("formal manifest preregistration-integrity contract mismatch")
    if not _ordered_equal(manifest.get("acceptance_contract"), CANONICAL_ACCEPTANCE_CONTRACT):
        raise RuntimeError("formal manifest acceptance contract mismatch")
    if not _ordered_equal(manifest.get("v1_reuse_contract"), CANONICAL_V1_REUSE_CONTRACT):
        raise RuntimeError("formal manifest V1 reuse contract mismatch")
    if not _ordered_equal(manifest.get("required_reading_non_r7"), CANONICAL_REQUIRED_READING_NON_R7):
        raise RuntimeError("formal manifest non-r7 required reading mismatch")
    if not _ordered_equal(manifest.get("tolerances"), CANONICAL_TOLERANCES):
        raise RuntimeError("formal manifest top-level tolerances differ from acceptance contract")
    audit_only = manifest.get("audit_only")
    if not isinstance(audit_only, Mapping) or audit_only.get("status_layers") != CANONICAL_STATUS_LAYERS:
        raise RuntimeError("formal manifest explicit status-layer vocabulary mismatch")
    if audit_only.get("positive_social_outcome_is_not_an_acceptance_target") is not True:
        raise RuntimeError("formal manifest must keep positive social outcomes outside acceptance")

    expected_all = expected_log_entries() + negative_log_entries()
    if manifest.get("expected_logs") != expected_all:
        raise RuntimeError("frozen expected_logs identity or order mismatch")
    counts = {
        "formation": EXPECTED_F_LOGS,
        "confirmation_superset": EXPECTED_R_LOGS,
        "negative_gates": EXPECTED_E4_LOGS,
        "total": EXPECTED_F_LOGS + EXPECTED_R_LOGS + EXPECTED_E4_LOGS,
    }
    if manifest.get("expected_log_counts") != counts:
        raise RuntimeError("frozen expected_log_counts mismatch")
    if not _ordered_equal(manifest.get("f_matrix"), expected_f_matrix()):
        raise RuntimeError("frozen F matrix or exact condition certificates mismatch")
    if not _ordered_equal(manifest.get("r_matrix"), expected_r_matrix()):
        raise RuntimeError("frozen R matrix, physical blocks, comparisons, or condition certificates mismatch")
    generator_view(manifest)
    return counts


def validate_negative_manifest(main_manifest: Mapping[str, Any], negative_manifest: Mapping[str, Any]) -> None:
    if negative_manifest.get("batch_id") != "DH-PILOT-02-E4-v1":
        raise RuntimeError("negative manifest batch identity mismatch")
    if negative_manifest.get("protocol_batch") != BATCH_ID:
        raise RuntimeError("negative manifest protocol identity mismatch")
    if negative_manifest.get("experiment_root") != EXPERIMENT_ROOT:
        raise RuntimeError("negative manifest experiment_root mismatch")
    if negative_manifest.get("expected_logs") != negative_log_entries():
        raise RuntimeError("negative manifest expected-log matrix mismatch")
    expected_injections = [
        {"run_id": run_id, "expected": "rejected_at_earliest_contract"}
        for run_id in NEGATIVE_GATES
    ]
    if negative_manifest.get("injections") != expected_injections:
        raise RuntimeError("negative manifest injections mismatch")
    if negative_manifest.get("overwrite_policy") != "refuse":
        raise RuntimeError("negative overwrite policy must be refuse")
    main_negative = [
        entry
        for entry in main_manifest.get("expected_logs", [])
        if str(entry.get("log_path", "")).startswith("raw/E4-NEGATIVE-GATES/")
    ]
    if main_negative != negative_log_entries():
        raise RuntimeError("main and negative manifests are not bound to the same E4 logs")


def verify_frozen_files(manifest: Mapping[str, Any], repo_root: Path) -> None:
    """Verify only files explicitly frozen inside this experiment boundary."""

    validate_main_manifest(manifest)
    frozen_hashes = manifest.get("frozen_file_hashes")
    if not isinstance(frozen_hashes, Mapping) or not frozen_hashes:
        raise RuntimeError("frozen_file_hashes must be a non-empty mapping")
    allowed_root = (repo_root / EXPERIMENT_ROOT).resolve()
    for relative, expected in frozen_hashes.items():
        path = (repo_root / str(relative)).resolve()
        try:
            path.relative_to(allowed_root)
        except ValueError as exc:
            raise RuntimeError(f"frozen file escapes isolated experiment root: {relative}") from exc
        if not path.is_file() or not isinstance(expected, str) or len(expected) != 64:
            raise RuntimeError(f"invalid frozen file entry: {relative}")
        if sha256_file(path) != expected:
            raise RuntimeError(f"frozen file changed after preregistration: {relative}")


def _write_staged_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


@contextlib.contextmanager
def _reserve_batch(*, experiment_root: Path, batch_key: str, final_raw_dir: Path, final_summary: Path) -> Iterator[None]:
    if final_raw_dir.exists() or final_summary.exists():
        raise FileExistsError("refusing partial or overwrite formal run")
    lock_root = experiment_root / ".batch-locks"
    lock_root.mkdir(parents=True, exist_ok=True)
    lock_path = lock_root / f"{batch_key}.lock"
    try:
        with lock_path.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(
                {"state": "RESERVED", "batch": batch_key, "pid": os.getpid()},
                handle,
                ensure_ascii=False,
                sort_keys=True,
            )
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
    except FileExistsError as exc:
        raise FileExistsError(f"batch already reserved: {lock_path}") from exc
    succeeded = False
    try:
        if final_raw_dir.exists() or final_summary.exists():
            raise FileExistsError("refusing partial or overwrite formal run")
        yield
        succeeded = True
    except BaseException as exc:
        try:
            with lock_path.open("a", encoding="utf-8", newline="\n") as handle:
                json.dump(
                    {
                        "state": "FAILED",
                        "error_type": type(exc).__name__,
                        "message": str(exc),
                    },
                    handle,
                    ensure_ascii=False,
                    sort_keys=True,
                )
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException as marker_error:
            if hasattr(exc, "add_note"):
                exc.add_note(f"could not append FAILED lock record: {marker_error}")
        raise
    finally:
        partial_commit = final_raw_dir.exists() != final_summary.exists()
        if succeeded and not partial_commit:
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
    staging_root = experiment_root / ".staging"
    staging_root.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f"{batch_key}-", dir=staging_root))
    staged_raw = stage / "raw"
    staged_summary = stage / "summary.json"
    committed = False
    try:
        seen: set[str] = set()
        hashes: dict[str, str] = {}
        for run_id, record in records:
            if run_id in seen:
                raise RuntimeError(f"duplicate staged run id: {run_id}")
            seen.add(run_id)
            path = staged_raw / f"{run_id}.json"
            _write_staged_json(path, record)
            hashes[run_id] = sha256_file(path)
        summary_value = dict(summary)
        summary_value["raw_log_sha256"] = hashes
        _write_staged_json(staged_summary, summary_value)
        if final_raw_dir.exists() or final_summary.exists():
            raise FileExistsError("formal output appeared during staging")
        final_raw_dir.parent.mkdir(parents=True, exist_ok=True)
        final_summary.parent.mkdir(parents=True, exist_ok=True)
        staged_raw.rename(final_raw_dir)
        try:
            staged_summary.rename(final_summary)
        except BaseException:
            if final_raw_dir.exists() and not staged_raw.exists():
                try:
                    final_raw_dir.rename(staged_raw)
                except BaseException:
                    pass
            raise
        committed = True
    except BaseException as exc:
        failure_marker = stage / "FAILED.json"
        if not failure_marker.exists():
            try:
                _write_staged_json(
                    failure_marker,
                    {
                        "schema_version": 1,
                        "state": "FAILED",
                        "batch": batch_key,
                        "error_type": type(exc).__name__,
                        "message": str(exc),
                        "partial_raw_files": (
                            len(list(staged_raw.glob("*.json"))) if staged_raw.is_dir() else 0
                        ),
                    },
                )
            except BaseException:
                pass
        raise
    finally:
        if committed and stage.exists() and stage.parent.resolve() == staging_root.resolve():
            shutil.rmtree(stage)
        if committed:
            try:
                staging_root.rmdir()
            except OSError:
                pass


def run_f_batch(*, manifest: Mapping[str, Any], experiment_root: Path) -> dict[str, Any]:
    validate_main_manifest(manifest)
    generator = generator_view(manifest)
    final_raw = experiment_root / "raw/DH-PILOT-02-F"
    final_summary = experiment_root / "results/DH-PILOT-02-F-run.json"
    with _reserve_batch(experiment_root=experiment_root, batch_key="DH-PILOT-02-F", final_raw_dir=final_raw, final_summary=final_summary):
        counts = {"PASS": 0, "FAIL": 0, "INCONCLUSIVE": 0, "NOT ENTERED": 0}
        eligibility_counts = {"FWD": 0, "MEM": 0, "NONE": 0, "CONTROL_ONLY": 0}
        records: list[tuple[str, Mapping[str, Any]]] = []
        for slot, master in enumerate(F_MASTERS):
            conditions = f_random_conditions(slot, master)
            certificates = f_random_condition_certificates(slot, master)
            for arm in F_ARMS:
                run_id = f"F{slot:02d}-{arm}"
                log = run_formation(
                    run_id=run_id,
                    slot=slot,
                    seed=master,
                    source_arm=arm,
                    conditions=conditions,
                    generator_config=generator,
                    condition_certificates=certificates,
                )
                records.append((run_id, log))
                counts[log["verdict"]] += 1
                eligibility_counts[log["eligibility"]] += 1
        summary = {
            "schema_version": 2,
            "batch": "DH-PILOT-02-F",
            "protocol_batch": BATCH_ID,
            "entered_logs": len(records),
            "verdict_counts": counts,
            "eligibility_counts": eligibility_counts,
            "selection_rule": "all sixteen SHA-derived slots and both identity projections; full F1-F4; no stopping",
        }
        _commit_staged_batch(
            experiment_root=experiment_root,
            batch_key="DH-PILOT-02-F",
            final_raw_dir=final_raw,
            final_summary=final_summary,
            records=records,
            summary=summary,
        )
    return summary


def _committed_f_hashes(experiment_root: Path) -> dict[str, str]:
    summary = read_json(experiment_root / "results/DH-PILOT-02-F-run.json")
    expected_summary = {
        "schema_version": 2,
        "batch": "DH-PILOT-02-F",
        "protocol_batch": BATCH_ID,
        "entered_logs": EXPECTED_F_LOGS,
    }
    drift = {
        key: {"expected": value, "actual": summary.get(key)}
        for key, value in expected_summary.items()
        if summary.get(key) != value
    }
    if drift:
        raise RuntimeError(f"committed F summary identity mismatch: {drift}")
    hashes = summary.get("raw_log_sha256")
    expected_ids = {f"F{slot:02d}-{arm}" for slot in range(len(F_MASTERS)) for arm in F_ARMS}
    if not isinstance(hashes, Mapping) or set(hashes) != expected_ids:
        raise RuntimeError("committed F hash index is incomplete")
    raw_dir = experiment_root / "raw/DH-PILOT-02-F"
    if not raw_dir.is_dir() or {path.name for path in raw_dir.iterdir()} != {
        f"{run_id}.json" for run_id in expected_ids
    }:
        raise RuntimeError("committed F raw directory inventory is incomplete or contains uncommitted files")
    for run_id, claimed in hashes.items():
        path = raw_dir / f"{run_id}.json"
        if not _is_canonical_sha256(claimed) or not path.is_file() or sha256_file(path) != claimed:
            raise RuntimeError(f"committed F hash mismatch: {run_id}")
    return {str(key): str(value) for key, value in hashes.items()}


def _committed_r_hashes(experiment_root: Path) -> dict[str, str]:
    summary = read_json(experiment_root / "results/DH-PILOT-02-R-run.json")
    expected_summary = {
        "schema_version": 2,
        "batch": "DH-PILOT-02-R",
        "protocol_batch": BATCH_ID,
        "superset_logs": EXPECTED_R_LOGS,
    }
    drift = {
        key: {"expected": value, "actual": summary.get(key)}
        for key, value in expected_summary.items()
        if summary.get(key) != value
    }
    if drift:
        raise RuntimeError(f"committed R summary identity mismatch: {drift}")
    expected_ids = {
        f"F{slot:02d}-R{tape_index:02d}-{physical_block}-{arm}"
        for slot in range(len(F_MASTERS))
        for tape_index in range(len(R_MASTERS))
        for physical_block in PHYSICAL_BLOCKS
        for arm in R_ARMS
    }
    hashes = summary.get("raw_log_sha256")
    if not isinstance(hashes, Mapping) or set(hashes) != expected_ids:
        raise RuntimeError("committed R hash index is incomplete")
    raw_dir = experiment_root / "raw/DH-PILOT-02-R"
    if not raw_dir.is_dir() or {path.name for path in raw_dir.iterdir()} != {
        f"{run_id}.json" for run_id in expected_ids
    }:
        raise RuntimeError("committed R raw directory inventory is incomplete or contains uncommitted files")
    for run_id, claimed in hashes.items():
        path = raw_dir / f"{run_id}.json"
        if not _is_canonical_sha256(claimed) or not path.is_file() or sha256_file(path) != claimed:
            raise RuntimeError(f"committed R hash mismatch: {run_id}")
    return {str(key): str(value) for key, value in hashes.items()}


def _load_f_pair(
    experiment_root: Path,
    slot: int,
    committed_hashes: Mapping[str, str],
    generator_hash: str,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    visible = read_json(experiment_root / f"raw/DH-PILOT-02-F/F{slot:02d}-VIS.json")
    hidden = read_json(experiment_root / f"raw/DH-PILOT-02-F/F{slot:02d}-HID.json")
    master = F_MASTERS[slot]
    conditions = f_random_conditions(slot, master)
    for arm, log in (("VIS", visible), ("HID", hidden)):
        run_id = f"F{slot:02d}-{arm}"
        expected = {
            "run_id": run_id,
            "batch": "DH-PILOT-02-F",
            "protocol_batch": BATCH_ID,
            "status": "ENTERED",
            "slot": slot,
            "master": master,
            "source_arm": arm,
            "random_conditions": conditions,
            "generator_input_hash": generator_hash,
            "formation_complete": True,
        }
        drift = {key: {"expected": value, "actual": log.get(key)} for key, value in expected.items() if log.get(key) != value}
        if drift:
            raise RuntimeError(f"F-to-R source binding mismatch at {run_id}: {drift}")
    binding = {
        "formation_run_ids": {"VIS": f"F{slot:02d}-VIS", "HID": f"F{slot:02d}-HID"},
        "formation_raw_sha256": {
            "VIS": committed_hashes[f"F{slot:02d}-VIS"],
            "HID": committed_hashes[f"F{slot:02d}-HID"],
        },
        "formation_master": master,
        "formation_random_conditions_sha256": sha256_json(conditions),
        "generator_input_hash": generator_hash,
    }
    return visible, hidden, binding


def run_r_batch(*, manifest: Mapping[str, Any], experiment_root: Path) -> dict[str, Any]:
    validate_main_manifest(manifest)
    generator = generator_view(manifest)
    generator_hash = sha256_json(generator)
    final_raw = experiment_root / "raw/DH-PILOT-02-R"
    final_summary = experiment_root / "results/DH-PILOT-02-R-run.json"
    with _reserve_batch(experiment_root=experiment_root, batch_key="DH-PILOT-02-R", final_raw_dir=final_raw, final_summary=final_summary):
        committed = _committed_f_hashes(experiment_root)
        pairs = {slot: _load_f_pair(experiment_root, slot, committed, generator_hash) for slot in range(len(F_MASTERS))}
        counts = {"PASS": 0, "FAIL": 0, "INCONCLUSIVE": 0, "NOT ENTERED": 0}
        entered_by_family: dict[str, int] = {}
        records: list[tuple[str, Mapping[str, Any]]] = []
        for slot in range(len(F_MASTERS)):
            visible, hidden, source_binding = pairs[slot]
            for tape_index, master in enumerate(R_MASTERS):
                for physical_block in PHYSICAL_BLOCKS:
                    conditions = r_random_conditions(slot, tape_index, master, physical_block)
                    certificates = r_random_condition_certificates(slot, tape_index, master, physical_block)
                    for arm, full_arm in R_ARMS.items():
                        run_id = f"F{slot:02d}-R{tape_index:02d}-{physical_block}-{arm}"
                        gate = str(full_arm["gate"])
                        eligibility = (
                            "MEM"
                            if gate == "MEM_ONLY" and visible.get("mem_only_checkpoint")
                            else str(visible.get("eligibility", "NONE"))
                        )
                        if eligibility_allows(eligibility, gate):
                            log = run_confirmation(
                                run_id=run_id,
                                slot=slot,
                                tape=master,
                                tape_index=tape_index,
                                physical_block=physical_block,
                                arm=arm,
                                arm_config=project_simulation_arm(full_arm),
                                visible_f_log=visible,
                                hidden_f_log=hidden,
                                conditions=conditions,
                                generator_config=generator,
                                condition_certificates=certificates,
                            )
                            log["family"] = full_arm["family"]
                        else:
                            log = not_entered_r_log(
                                run_id=run_id,
                                slot=slot,
                                tape=master,
                                tape_index=tape_index,
                                physical_block=physical_block,
                                arm=arm,
                                family=str(full_arm["family"]),
                                gate=gate,
                                eligibility=eligibility,
                                conditions=conditions,
                                generator_input_hash=generator_hash,
                                condition_certificates=certificates,
                                source_arm=str(full_arm.get("source_arm", "VIS")),
                            )
                        if log["status"] != "NOT_ENTERED":
                            log["posthoc_overlay"] = build_posthoc_overlay(str(full_arm.get("overlay", "off")), log)
                            entered_by_family[log["family"]] = entered_by_family.get(log["family"], 0) + 1
                        log["source_f_binding"] = source_binding
                        records.append((run_id, log))
                        counts[log["verdict"]] += 1
        summary = {
            "schema_version": 2,
            "batch": "DH-PILOT-02-R",
            "protocol_batch": BATCH_ID,
            "superset_logs": len(records),
            "verdict_counts_before_pair_audit": counts,
            "entered_by_family": entered_by_family,
            "gating_rule": "complete static superset; absent frozen prerequisite is NOT_ENTERED; no cross-block pair",
        }
        _commit_staged_batch(
            experiment_root=experiment_root,
            batch_key="DH-PILOT-02-R",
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
    _committed_f_hashes(experiment_root)
    _committed_r_hashes(experiment_root)
    final_raw = experiment_root / "raw/E4-NEGATIVE-GATES"
    final_summary = experiment_root / "results/E4-NEGATIVE-GATES-run.json"
    with _reserve_batch(experiment_root=experiment_root, batch_key="DH-PILOT-02-E4", final_raw_dir=final_raw, final_summary=final_summary):
        records = [(run_id, run_injection(run_id)) for run_id in NEGATIVE_GATES]
        counts = {"PASS": 0, "FAIL": 0}
        for _run_id, log in records:
            counts[log["verdict"]] += 1
        summary = {
            "schema_version": 2,
            "batch": "DH-PILOT-02-E4",
            "protocol_batch": BATCH_ID,
            "logs": len(records),
            "verdict_counts": counts,
            "rejection_codes": {
                run_id: (log.get("caught_violation") or log.get("observed_rejection") or {}).get("code")
                for run_id, log in records
            },
        }
        _commit_staged_batch(
            experiment_root=experiment_root,
            batch_key="DH-PILOT-02-E4",
            final_raw_dir=final_raw,
            final_summary=final_summary,
            records=records,
            summary=summary,
        )
    return summary
