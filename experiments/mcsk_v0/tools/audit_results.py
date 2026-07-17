#!/usr/bin/env python3
"""Independently audit frozen F/R logs and write immutable Codex evidence."""

from __future__ import annotations

import argparse
import collections
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Mapping

HERE = Path(__file__).resolve()
EXPERIMENT_ROOT = HERE.parents[1]
REPO_ROOT = HERE.parents[3]
sys.path.insert(0, str(EXPERIMENT_ROOT))

from mcsk_v0.audit import (  # noqa: E402
    audit_single_log,
    derive_formation_checkpoint,
    private_semantic_hash_from_log,
    stage_outcome,
    summarize_experiment,
    validate_r_private_state_contract,
)
from mcsk_v0.batch import (  # noqa: E402
    MANIFEST_CONTRACT_HASH_FIELD,
    MANIFEST_HASH_FIELD,
    validate_main_manifest,
    validate_negative_manifest,
    verify_frozen_files,
)
from mcsk_v0.contracts import read_json, sha256_file, sha256_json, write_json_once  # noqa: E402
from mcsk_v0.negative import EXPECTED_REJECTIONS, INJECTIONS, run_injection  # noqa: E402
from mcsk_v0.protocol import NEGATIVE_GATES  # noqa: E402


E5_ARTIFACT_NAMES = (
    "codex-acceptance.json",
    "candidate-ledger.json",
    "hard-account-summary.json",
)
E5_TRANSACTION_MARKER = ".e5-acceptance.transaction.json"


def _frozen_gate_allows(checkpoint_eligibility: str, required_gate: str) -> bool:
    """Independent exact truth table for the preregistered MEM/FWD gates."""

    if checkpoint_eligibility not in {"NONE", "MEM", "FWD"}:
        raise RuntimeError(f"formation checkpoint has invalid eligibility: {checkpoint_eligibility!r}")
    if required_gate not in {"MEM", "FWD"}:
        raise RuntimeError(f"R arm has invalid frozen gate: {required_gate!r}")
    return checkpoint_eligibility == "FWD" or (
        checkpoint_eligibility == "MEM" and required_gate == "MEM"
    )


def _load_expected(
    manifest: Mapping[str, Any], experiment_root: Path = EXPERIMENT_ROOT
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    f_logs: list[dict[str, Any]] = []
    r_logs: list[dict[str, Any]] = []
    e4_logs: list[dict[str, Any]] = []
    for entry in manifest["expected_logs"]:
        path = experiment_root / str(entry["log_path"])
        if not path.is_file():
            raise FileNotFoundError(f"missing preregistered raw log: {path}")
        log = read_json(path)
        if log.get("run_id") != entry["run_id"]:
            raise RuntimeError(f"raw log identity mismatch: {path}")
        batch = str(log.get("batch"))
        if batch == "DH-PILOT-01-F":
            f_logs.append(log)
        elif batch == "DH-PILOT-01-R":
            r_logs.append(log)
        elif batch == "E4-NEGATIVE-GATES":
            e4_logs.append(log)
        else:
            raise RuntimeError(f"unexpected raw batch {batch!r}: {path}")
    return f_logs, r_logs, e4_logs


def _verify_run_summary_hashes(
    groups: Mapping[str, list[Mapping[str, Any]]],
    manifest: Mapping[str, Any],
    experiment_root: Path = EXPERIMENT_ROOT,
) -> dict[str, Any]:
    summary_paths = {
        "formation": experiment_root / "results/DH-PILOT-01-F-run.json",
        "confirmation_superset": experiment_root / "results/DH-PILOT-01-R-run.json",
        "negative_gates": experiment_root / "results/E4-NEGATIVE-GATES-run.json",
    }
    raw_dirs = {
        "formation": experiment_root / "raw/DH-PILOT-01-F",
        "confirmation_superset": experiment_root / "raw/DH-PILOT-01-R",
        "negative_gates": experiment_root / "raw/E4-NEGATIVE-GATES",
    }
    checked = 0
    summary_hashes: dict[str, str] = {}
    raw_hashes: dict[str, str] = {}
    for name, logs in groups.items():
        summary = read_json(summary_paths[name])
        if (
            summary.get(MANIFEST_HASH_FIELD) != manifest.get(MANIFEST_HASH_FIELD)
            or summary.get(MANIFEST_CONTRACT_HASH_FIELD) != manifest.get(MANIFEST_CONTRACT_HASH_FIELD)
        ):
            raise RuntimeError(f"run summary is not bound to the frozen main manifest: {summary_paths[name]}")
        summary_hashes[name] = sha256_file(summary_paths[name])
        hashes = summary.get("raw_log_sha256")
        expected_ids = {str(log["run_id"]) for log in logs}
        if not isinstance(hashes, Mapping) or set(hashes) != expected_ids:
            raise RuntimeError(f"run summary raw hash index mismatch: {summary_paths[name]}")
        for run_id, expected_hash in hashes.items():
            actual_hash = sha256_file(raw_dirs[name] / f"{run_id}.json")
            if actual_hash != expected_hash:
                raise RuntimeError(f"raw log changed after batch commit: {run_id}")
            raw_hashes[str(run_id)] = str(expected_hash)
            checked += 1
        if name == "negative_gates":
            verdict_counter = collections.Counter(str(log.get("verdict")) for log in logs)
            expected_counts = {"PASS": verdict_counter.get("PASS", 0), "FAIL": verdict_counter.get("FAIL", 0)}
            expected_codes = {
                str(log.get("run_id")): (
                    log.get("observed_rejection", {}).get("code")
                    if isinstance(log.get("observed_rejection"), Mapping)
                    else None
                )
                for log in logs
            }
            expected_summary_keys = {
                "schema_version",
                "batch",
                MANIFEST_HASH_FIELD,
                MANIFEST_CONTRACT_HASH_FIELD,
                "logs",
                "verdict_counts",
                "rejection_codes",
                "raw_log_sha256",
            }
            if (
                set(summary) != expected_summary_keys
                or summary.get("schema_version") != 1
                or summary.get("batch") != "E4-NEGATIVE-GATES"
                or summary.get("logs") != len(logs)
                or summary.get("verdict_counts") != expected_counts
                or summary.get("rejection_codes") != expected_codes
                or tuple(summary.get("rejection_codes", {})) != tuple(expected_codes)
                or tuple(summary.get("raw_log_sha256", {})) != tuple(expected_codes)
            ):
                raise RuntimeError(f"E4 run summary differs from independently recomputed records: {summary_paths[name]}")
    return {
        "status": "PASS",
        "summaries": len(groups),
        "raw_logs": checked,
        "run_summary_sha256": summary_hashes,
        "raw_log_sha256": dict(sorted(raw_hashes.items())),
    }


def _verify_f_to_r_bindings(
    manifest: Mapping[str, Any],
    f_logs: list[Mapping[str, Any]],
    r_logs: list[Mapping[str, Any]],
    raw_hashes: Mapping[str, str],
) -> dict[str, Any]:
    f_by_id = {str(log.get("run_id")): log for log in f_logs}
    expected_generator_hash = sha256_json(manifest["generator_visible"])
    derived_f: dict[str, dict[str, Any]] = {}
    derived_f_evidence: dict[str, dict[str, Any]] = {}
    checked_f = 0
    checked_r = 0
    for slot_entry in manifest["f_matrix"]["slots"]:
        slot = int(slot_entry["slot"])
        seed = int(slot_entry["seed"])
        conditions = manifest["f_matrix"]["random_conditions"][f"F{slot:02d}"]
        for arm in ("VIS", "HID"):
            run_id = f"F{slot:02d}-{arm}"
            log = f_by_id.get(run_id)
            if not log:
                raise RuntimeError(f"F→R binding lacks formation log: {run_id}")
            expected = {
                "batch": "DH-PILOT-01-F",
                "status": "ENTERED",
                "slot": slot,
                "seed": seed,
                "source_arm": arm,
                "random_conditions": conditions,
                "generator_input_hash": expected_generator_hash,
            }
            if any(log.get(key) != value for key, value in expected.items()):
                raise RuntimeError(f"formation log differs from frozen source identity: {run_id}")
            derived_f[run_id] = derive_formation_checkpoint(log)
            derived_checkpoint = derived_f[run_id]["checkpoint"]
            derived_f_evidence[run_id] = {
                "eligibility": derived_f[run_id]["eligibility"],
                "checkpoint_tick": derived_checkpoint.get("tick") if isinstance(derived_checkpoint, Mapping) else None,
                "checkpoint_private_semantic_hash": (
                    derived_checkpoint.get("private_semantic_hash") if isinstance(derived_checkpoint, Mapping) else None
                ),
                "control_private_semantic_hash": derived_f[run_id]["control_checkpoint"]["private_semantic_hash"],
            }
            checked_f += 1

    for log in r_logs:
        slot = int(log.get("slot", -1))
        tape = int(log.get("tape", -1))
        arm = str(log.get("arm", ""))
        if slot not in range(8) or arm not in manifest["r_matrix"]["arms"]:
            raise RuntimeError(f"R binding has invalid slot/arm: {log.get('run_id')}")
        frozen_arm = manifest["r_matrix"]["arms"][arm]
        expected_family = str(frozen_arm["family"])
        expected_gate = str(frozen_arm["gate"])
        expected_source_arm = str(frozen_arm.get("source_arm", "VIS"))
        try:
            tape_index = list(manifest["r_matrix"]["fresh_tapes"]).index(tape)
        except ValueError as exc:
            raise RuntimeError(f"R binding has invalid tape: {log.get('run_id')}") from exc
        expected_run_id = f"F{slot:02d}-R{tape_index:02d}-{arm}"
        if log.get("run_id") != expected_run_id:
            raise RuntimeError(f"R binding run identity mismatch: {log.get('run_id')}")
        expected_conditions = manifest["r_matrix"]["random_conditions"][f"F{slot:02d}-R{tape_index:02d}"]
        if log.get("random_conditions") != expected_conditions:
            raise RuntimeError(f"R binding random conditions mismatch: {expected_run_id}")
        visible_id = f"F{slot:02d}-VIS"
        hidden_id = f"F{slot:02d}-HID"
        visible = f_by_id[visible_id]
        hidden = f_by_id[hidden_id]
        expected_binding = {
            "formation_run_ids": {"VIS": visible_id, "HID": hidden_id},
            "formation_raw_sha256": {"VIS": raw_hashes[visible_id], "HID": raw_hashes[hidden_id]},
            "formation_seed": int(manifest["f_matrix"]["slots"][slot]["seed"]),
            "formation_random_conditions_sha256": sha256_json(
                manifest["f_matrix"]["random_conditions"][f"F{slot:02d}"]
            ),
            "generator_input_hash": expected_generator_hash,
        }
        if log.get("source_f_binding") != expected_binding:
            raise RuntimeError(f"R log lacks exact committed F binding: {expected_run_id}")
        visible_derived = derived_f[visible_id]
        hidden_derived = derived_f[hidden_id]
        checkpoint_eligibility = str(visible_derived["eligibility"])
        if log.get("checkpoint_eligibility") != checkpoint_eligibility:
            raise RuntimeError(f"R checkpoint eligibility differs from F: {expected_run_id}")
        if log.get("family") != expected_family or log.get("required_gate") != expected_gate:
            raise RuntimeError(f"R family/gate differs from frozen arm: {expected_run_id}")
        expected_status = (
            "ENTERED"
            if _frozen_gate_allows(checkpoint_eligibility, expected_gate)
            else "NOT_ENTERED"
        )
        if log.get("status") != expected_status:
            raise RuntimeError(
                f"R status differs from frozen gate truth table: {expected_run_id}; "
                f"expected {expected_status}, got {log.get('status')}"
            )
        if expected_status == "ENTERED":
            if log.get("generator_input_hash") != expected_generator_hash:
                raise RuntimeError(f"entered R generator hash mismatch: {expected_run_id}")
            if log.get("source_arm") != expected_source_arm:
                raise RuntimeError(f"entered R source arm differs from frozen arm: {expected_run_id}")
            visible_checkpoint = visible_derived["checkpoint"]
            if expected_source_arm == "VIS":
                source_checkpoint = visible_checkpoint
            elif expected_source_arm == "HID" and isinstance(visible_checkpoint, Mapping):
                source_checkpoint = next(
                    (
                        snapshot
                        for snapshot in hidden_derived["snapshots"]
                        if snapshot.get("tick") == visible_checkpoint.get("tick")
                    ),
                    None,
                )
            else:
                source_checkpoint = None
            if not isinstance(source_checkpoint, Mapping):
                raise RuntimeError(f"entered R checkpoint is absent from derived F evidence: {expected_run_id}")
            source_f_log = visible if expected_source_arm == "VIS" else hidden
            checkpoint_tick = int(source_checkpoint["tick"])
            expected_replay = [
                event
                for event in source_f_log.get("events", [])
                if str(event.get("time")) == "T0"
                or (
                    str(event.get("time", "")).startswith("F")
                    and str(event.get("time"))[1:].isdigit()
                    and int(str(event.get("time"))[1:]) <= checkpoint_tick
                )
            ]
            actual_events = log.get("events")
            actual_replay = (
                [
                    event
                    for event in actual_events
                    if str(event.get("time")) == "T0" or str(event.get("time", "")).startswith("F")
                ]
                if isinstance(actual_events, list)
                else None
            )
            if actual_replay != expected_replay:
                raise RuntimeError(f"entered R formation replay prefix differs from bound F: {expected_run_id}")
            validate_r_private_state_contract(log, source_checkpoint=source_checkpoint)
        checked_r += 1
    return {
        "status": "PASS",
        "formation_logs": checked_f,
        "confirmation_logs": checked_r,
        "derived_formation": derived_f_evidence,
    }


def _verify_e4_records(
    manifest: Mapping[str, Any],
    negative_manifest: Mapping[str, Any],
    e4_logs: list[Mapping[str, Any]],
) -> dict[str, Any]:
    """Re-run and exactly compare every frozen negative-gate injection."""

    validate_negative_manifest(manifest, negative_manifest)
    expected_ids = tuple(NEGATIVE_GATES)
    if tuple(INJECTIONS) != expected_ids or tuple(EXPECTED_REJECTIONS) != expected_ids:
        raise RuntimeError("E4 runtime/expectation registries differ from frozen NEGATIVE_GATES order")
    if tuple(str(log.get("run_id")) for log in e4_logs) != expected_ids:
        raise RuntimeError("E4 raw records differ from frozen NEGATIVE_GATES identity/order")
    checked: list[dict[str, Any]] = []
    for log in e4_logs:
        run_id = str(log.get("run_id"))
        expected_rejection = EXPECTED_REJECTIONS[run_id]
        expected_code, function = INJECTIONS[run_id]
        if expected_code != expected_rejection["code"] or not function.__name__.startswith("_"):
            raise RuntimeError(f"E4 frozen injection registry is malformed: {run_id}")
        independently_observed = run_injection(run_id)
        if log != independently_observed:
            raise RuntimeError(f"E4 raw record differs from independent injection replay: {run_id}")
        matched = (
            independently_observed.get("verdict") == "PASS"
            and independently_observed.get("observed_rejection") == expected_rejection
        )
        checked.append(
            {
                "run_id": run_id,
                "code": expected_rejection["code"],
                "stage": expected_rejection["stage"],
                "runtime_replay_equal": True,
                "verdict": "PASS" if matched else "FAIL",
            }
        )
    failures = [row for row in checked if row["verdict"] == "FAIL"]
    return {
        "status": "PASS" if not failures else "FAIL",
        "records": len(checked),
        "checks": checked,
        "failures": failures,
    }


def _candidate_ledger(r_logs: list[Mapping[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for log in r_logs:
        if log.get("status") == "NOT_ENTERED":
            continue
        candidates = list(log.get("candidates", []))
        attempts = list(log.get("attempts", []))
        settlements = list(log.get("settlements", []))
        for candidate in candidates:
            candidate_id = candidate.get("candidate_id")
            boundary = candidate.get("decision_boundary", 1)
            rows.append(
                {
                    "run_id": log.get("run_id"),
                    "slot": log.get("slot"),
                    "tape": log.get("tape"),
                    "arm": log.get("arm"),
                    "family": log.get("family"),
                    "candidate_id": candidate_id,
                    "decision_boundary": boundary,
                    "signature": candidate.get("signature"),
                    "category": candidate.get("category"),
                    "parent_ids": candidate.get("parent_ids", []),
                    "parent_kinds": candidate.get("parent_kinds", []),
                    "parent_sequence": candidate.get("parent_sequence", []),
                    "tension_source_id": candidate.get("tension_source_id"),
                    "affordance_event_ids": candidate.get("affordance_event_ids", []),
                    "selected": candidate.get("selected") is True,
                    "unselected_alternatives": [
                        item.get("signature")
                        for item in candidates
                        if item.get("decision_boundary", 1) == boundary and item.get("candidate_id") != candidate_id
                    ],
                    "attempts": [item for item in attempts if item.get("candidate_id") == candidate_id],
                    "settlements": [
                        item
                        for item in settlements
                        if item.get("candidate_id") == candidate_id
                        or any(
                            attempt.get("attempt_id") == item.get("attempt_id")
                            for attempt in attempts
                            if attempt.get("candidate_id") == candidate_id
                        )
                    ],
                }
            )
    return {"schema_version": 1, "row_count": len(rows), "rows": rows}


def _hard_account_summary(f_logs: list[Mapping[str, Any]], r_logs: list[Mapping[str, Any]]) -> dict[str, Any]:
    rows = [
        {
            "run_id": log.get("run_id"),
            "batch": log.get("batch"),
            "status": log.get("status"),
            "hard_account_hash": log.get("hard_account_hash"),
            "anchor_hash": sha256_json(log.get("anchors", {})),
            "time_allocations": len(log.get("hard_account", {}).get("time_allocations", [])),
        }
        for log in f_logs + r_logs
        if log.get("status") != "NOT_ENTERED"
    ]
    by_r = {str(log.get("run_id")): log for log in r_logs}
    g_differences: list[dict[str, Any]] = []
    for slot in range(8):
        for tape_index in range(3):
            high = by_r.get(f"F{slot:02d}-R{tape_index:02d}-G-HI")
            low = by_r.get(f"F{slot:02d}-R{tape_index:02d}-G-LO")
            if not high or not low or high.get("status") == "NOT_ENTERED" or low.get("status") == "NOT_ENTERED":
                continue
            if high.get("hard_account") != low.get("hard_account") or high.get("anchors") != low.get("anchors"):
                g_differences.append(
                    {
                        "slot": slot,
                        "tape_index": tape_index,
                        "hard_account_equal": high.get("hard_account") == low.get("hard_account"),
                        "anchors_equal": high.get("anchors") == low.get("anchors"),
                    }
                )
    return {
        "schema_version": 1,
        "entered_log_count": len(rows),
        "cf14g_hard_account_and_anchor_zero_difference": not g_differences,
        "cf14g_differences": g_differences,
        "rows": rows,
    }


def build_acceptance_artifacts(
    *,
    manifest_path: Path,
    manifest: Mapping[str, Any],
    experiment_root: Path = EXPERIMENT_ROOT,
    repo_root: Path = REPO_ROOT,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    validate_main_manifest(manifest)
    verify_frozen_files(manifest, repo_root)
    negative_manifest_path = (repo_root / str(manifest["negative_manifest"])).resolve()
    try:
        negative_manifest_path.relative_to(repo_root.resolve())
    except ValueError as exc:
        raise RuntimeError(f"negative manifest escapes repository root: {negative_manifest_path}") from exc
    negative_manifest = read_json(negative_manifest_path)
    if not isinstance(negative_manifest, Mapping):
        raise RuntimeError(f"negative manifest is not an object: {negative_manifest_path}")
    validate_negative_manifest(manifest, negative_manifest)
    f_logs, r_logs, e4_logs = _load_expected(manifest, experiment_root)
    raw_hash_index = _verify_run_summary_hashes(
        {
            "formation": f_logs,
            "confirmation_superset": r_logs,
            "negative_gates": e4_logs,
        },
        manifest,
        experiment_root,
    )
    f_to_r_binding = _verify_f_to_r_bindings(
        manifest,
        f_logs,
        r_logs,
        raw_hash_index["raw_log_sha256"],
    )
    negative_gate_verification = _verify_e4_records(manifest, negative_manifest, e4_logs)

    structural = [audit_single_log(log) for log in f_logs + r_logs]
    structural_counts = collections.Counter(item["verdict"] for item in structural)
    structural_failures = [item for item in structural if item["verdict"] == "FAIL"]
    experiment = summarize_experiment(f_logs, r_logs)
    e4_failures = list(negative_gate_verification["failures"])
    if structural_failures or e4_failures:
        codex_verdict = "FAIL"
    else:
        codex_verdict = str(experiment["verdict"])

    acceptance = {
        "schema_version": 1,
        "manifest": manifest_path.relative_to(repo_root).as_posix(),
        "manifest_payload_sha256": manifest[MANIFEST_HASH_FIELD],
        "manifest_contract_sha256": manifest[MANIFEST_CONTRACT_HASH_FIELD],
        "raw_log_count": len(f_logs) + len(r_logs) + len(e4_logs),
        "raw_log_counts": {"formation": len(f_logs), "confirmation_superset": len(r_logs), "negative_gates": len(e4_logs)},
        "raw_hash_index": raw_hash_index,
        "f_to_r_binding": f_to_r_binding,
        "negative_gate_verification": negative_gate_verification,
        "structural_audit_counts": dict(sorted(structural_counts.items())),
        "structural_failures": structural_failures,
        "negative_gate_failures": e4_failures,
        "stage_outcomes": [
            {
                "run_id": log.get("run_id"),
                "batch": log.get("batch"),
                "status": log.get("status"),
                **stage_outcome(log),
            }
            for log in f_logs + r_logs
        ],
        "paired_experiment": experiment,
        "codex_verdict": codex_verdict,
        "interpretation_boundary": "experiment complete does not imply mechanism pass or production implementation",
    }
    candidate_ledger = _candidate_ledger(r_logs)
    hard_accounts = _hard_account_summary(f_logs, r_logs)
    return acceptance, candidate_ledger, hard_accounts


def _write_artifacts_once(experiment_root: Path, artifacts: Mapping[str, Mapping[str, Any]]) -> None:
    results_root = experiment_root / "results"
    if tuple(artifacts) != E5_ARTIFACT_NAMES:
        raise ValueError(f"E5 artifact identity/order mismatch: {tuple(artifacts)!r}")
    results_root.mkdir(parents=True, exist_ok=True)
    transaction_marker = results_root / E5_TRANSACTION_MARKER
    if transaction_marker.exists():
        raise RuntimeError(
            f"incomplete E5 artifact transaction requires audit before retry: {transaction_marker}"
        )
    targets = {name: results_root / name for name in E5_ARTIFACT_NAMES}
    existing = [path for path in targets.values() if path.exists()]
    if existing:
        raise FileExistsError(f"refusing to overwrite acceptance artifact: {existing[0]}")
    stage = Path(tempfile.mkdtemp(prefix=".codex-acceptance-", dir=results_root))
    moved: list[tuple[Path, Path]] = []
    marker_created = False
    marker_prepared = False
    try:
        for name in E5_ARTIFACT_NAMES:
            value = artifacts[name]
            write_json_once(stage / name, value)
        marker = {
            "schema_version": 1,
            "transaction": "E5-acceptance-artifacts-v1",
            "state": "PREPARED",
            "stage_dir": stage.name,
            "overwrite_policy": "refuse",
            "preexisting_targets": [],
            "artifacts": [
                {
                    "name": name,
                    "target": name,
                    "staged": f"{stage.name}/{name}",
                    "sha256": sha256_file(stage / name),
                }
                for name in E5_ARTIFACT_NAMES
            ],
        }
        handle = transaction_marker.open("x", encoding="utf-8", newline="\n")
        marker_created = True
        with handle:
            handle.write(json.dumps(marker, ensure_ascii=False, indent=2) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        marker_prepared = True
        for name in E5_ARTIFACT_NAMES:
            target = targets[name]
            source = stage / name
            source.rename(target)
            moved.append((target, source))
        for entry in marker["artifacts"]:
            target = results_root / str(entry["target"])
            if not target.is_file() or sha256_file(target) != entry["sha256"]:
                raise RuntimeError(f"E5 artifact commit verification failed: {target}")
        transaction_marker.unlink()
        marker_created = False
        marker_prepared = False
    except BaseException as exc:
        rollback_failure: BaseException | None = None
        for target, source in reversed(moved):
            if target.exists() and not source.exists():
                try:
                    target.rename(source)
                except BaseException as rollback_exc:  # preserve marker and stage for audit
                    rollback_failure = rollback_failure or rollback_exc
        if marker_prepared and rollback_failure is None:
            try:
                transaction_marker.unlink()
                marker_created = False
                marker_prepared = False
            except BaseException as marker_exc:
                rollback_failure = marker_exc
        if rollback_failure is not None:
            raise RuntimeError(
                f"E5 artifact rollback incomplete; persistent transaction marker retained: {transaction_marker}"
            ) from exc
        raise
    finally:
        if stage.exists() and (not marker_created or not transaction_marker.exists()):
            shutil.rmtree(stage)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args()
    manifest_path = args.manifest.resolve()
    manifest = read_json(manifest_path)
    acceptance, candidate_ledger, hard_accounts = build_acceptance_artifacts(
        manifest_path=manifest_path,
        manifest=manifest,
    )
    _write_artifacts_once(
        EXPERIMENT_ROOT,
        {
            "codex-acceptance.json": acceptance,
            "candidate-ledger.json": candidate_ledger,
            "hard-account-summary.json": hard_accounts,
        },
    )
    codex_verdict = str(acceptance["codex_verdict"])
    structural_failures = acceptance["structural_failures"]
    print(
        f"Codex audit: {codex_verdict}; raw={acceptance['raw_log_count']}; "
        f"candidates={candidate_ledger['row_count']}; structural_failures={len(structural_failures)}"
    )
    return 1 if codex_verdict == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
