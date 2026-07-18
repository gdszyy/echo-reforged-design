from __future__ import annotations

import json
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from auditor.artifacts import (
    ARTIFACT_NAMES,
    E5_STAGE_PREFIX,
    TRANSACTION_MARKER,
    write_artifacts_once,
)
from auditor.independent import AuditFailure
from mcsk_v0_pilot_02.batch import _commit_staged_batch, _reserve_batch
from tools.freeze_manifest import (
    FREEZE_STAGE_PREFIX,
    _commit_frozen_pair,
    _pre_freeze_recovery_conflicts,
    _remove_tree_readonly as remove_freeze_tree_readonly,
    _stale_freeze_stages,
)
from tools.e5_integrity import (
    BATCH_SUMMARY_NAMES,
    E5IntegrityError,
    require_no_recovery_state,
    require_results_inventory,
)


def _artifacts() -> dict[str, dict[str, object]]:
    return {
        name: {"schema_version": 2, "artifact": name}
        for name in ARTIFACT_NAMES
    }


class BatchTransactionTests(unittest.TestCase):
    def test_execution_failure_retains_failed_lock_and_refuses_retry(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            final_raw = root / "raw/F"
            final_summary = root / "results/F.json"
            with self.assertRaisesRegex(RuntimeError, "synthetic failure"):
                with _reserve_batch(
                    experiment_root=root,
                    batch_key="SYNTHETIC-F",
                    final_raw_dir=final_raw,
                    final_summary=final_summary,
                ):
                    raise RuntimeError("synthetic failure")

            lock = root / ".batch-locks/SYNTHETIC-F.lock"
            self.assertTrue(lock.is_file())
            records = [json.loads(line) for line in lock.read_text(encoding="utf-8").splitlines()]
            self.assertEqual([record["state"] for record in records], ["RESERVED", "FAILED"])
            with self.assertRaises(FileExistsError):
                with _reserve_batch(
                    experiment_root=root,
                    batch_key="SYNTHETIC-F",
                    final_raw_dir=final_raw,
                    final_summary=final_summary,
                ):
                    pass

    def test_summary_rename_failure_rolls_back_and_preserves_stage(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            final_raw = root / "raw/F"
            final_summary = root / "results/F.json"
            original_rename = Path.rename

            def fail_summary_rename(path: Path, target: Path) -> Path:
                if path.name == "summary.json":
                    raise PermissionError("synthetic Windows rename refusal")
                return original_rename(path, target)

            with self.assertRaises(PermissionError):
                with _reserve_batch(
                    experiment_root=root,
                    batch_key="SYNTHETIC-F",
                    final_raw_dir=final_raw,
                    final_summary=final_summary,
                ):
                    with mock.patch.object(Path, "rename", fail_summary_rename):
                        _commit_staged_batch(
                            experiment_root=root,
                            batch_key="SYNTHETIC-F",
                            final_raw_dir=final_raw,
                            final_summary=final_summary,
                            records=[("RUN-1", {"run_id": "RUN-1"})],
                            summary={"batch": "SYNTHETIC-F"},
                        )

            self.assertFalse(final_raw.exists())
            self.assertFalse(final_summary.exists())
            stages = list((root / ".staging").iterdir())
            self.assertEqual(len(stages), 1)
            self.assertTrue((stages[0] / "raw/RUN-1.json").is_file())
            self.assertTrue((stages[0] / "summary.json").is_file())
            self.assertTrue((stages[0] / "FAILED.json").is_file())
            self.assertTrue((root / ".batch-locks/SYNTHETIC-F.lock").is_file())

    def test_success_cleans_transaction_state_only_after_pair_commit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            final_raw = root / "raw/F"
            final_summary = root / "results/F.json"
            with _reserve_batch(
                experiment_root=root,
                batch_key="SYNTHETIC-F",
                final_raw_dir=final_raw,
                final_summary=final_summary,
            ):
                _commit_staged_batch(
                    experiment_root=root,
                    batch_key="SYNTHETIC-F",
                    final_raw_dir=final_raw,
                    final_summary=final_summary,
                    records=[("RUN-1", {"run_id": "RUN-1"})],
                    summary={"batch": "SYNTHETIC-F"},
                )

            self.assertTrue((final_raw / "RUN-1.json").is_file())
            self.assertTrue(final_summary.is_file())
            self.assertFalse((root / ".batch-locks").exists())
            self.assertFalse((root / ".staging").exists())


class FreezeTransactionTests(unittest.TestCase):
    def test_stale_freeze_stage_inventory_is_exact(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            stale = root / f"{FREEZE_STAGE_PREFIX}stale"
            unrelated = root / ".unrelated"
            stale.mkdir()
            unrelated.mkdir()
            self.assertEqual(_stale_freeze_stages(root), [stale])

    def test_readonly_freeze_stage_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            stage = Path(temporary) / f"{FREEZE_STAGE_PREFIX}readonly"
            stage.mkdir()
            frozen = stage / "frozen.json"
            frozen.write_text("{}\n", encoding="utf-8", newline="\n")
            frozen.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
            remove_freeze_tree_readonly(stage)
            self.assertFalse(stage.exists())

    def test_negative_then_main_failure_rolls_back_both_and_clears_marker(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            stage = root / "stage"
            stage.mkdir()
            staged_negative = stage / "negative.json"
            staged_main = stage / "main.json"
            staged_negative.write_text("{}\n", encoding="utf-8", newline="\n")
            staged_main.write_text("{}\n", encoding="utf-8", newline="\n")
            negative_output = root / "negative.json"
            output = root / "main.json"
            marker = root / "transaction.json"
            original_rename = Path.rename

            def fail_main_move(path: Path, target: Path) -> Path:
                if path == staged_main and target == output:
                    raise PermissionError("synthetic main commit refusal")
                return original_rename(path, target)

            with mock.patch.object(Path, "rename", fail_main_move):
                with self.assertRaises(PermissionError):
                    _commit_frozen_pair(
                        staged_negative=staged_negative,
                        staged_main=staged_main,
                        negative_output=negative_output,
                        output=output,
                        marker=marker,
                        marker_value={"state": "PREPARED"},
                    )
            self.assertTrue(staged_negative.is_file())
            self.assertTrue(staged_main.is_file())
            self.assertFalse(negative_output.exists())
            self.assertFalse(output.exists())
            self.assertFalse(marker.exists())

    def test_freeze_refuses_stale_batch_recovery_state(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            stale = root / ".staging"
            stale.mkdir()
            self.assertEqual(_pre_freeze_recovery_conflicts(root), [stale])


class E5TransactionTests(unittest.TestCase):
    def test_results_inventory_is_exact_before_and_after_e5(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            results = root / "results"
            results.mkdir()
            for name in BATCH_SUMMARY_NAMES:
                (results / name).write_text("{}\n", encoding="utf-8", newline="\n")
            before = require_results_inventory(root, ARTIFACT_NAMES, phase="PRE_E5")
            self.assertEqual(before["file_count"], 3)
            for name in ARTIFACT_NAMES:
                (results / name).write_text("{}\n", encoding="utf-8", newline="\n")
            final = require_results_inventory(root, ARTIFACT_NAMES, phase="FINAL")
            self.assertEqual(final["file_count"], 11)
            (results / "extra.json").write_text("{}\n", encoding="utf-8", newline="\n")
            with self.assertRaises(E5IntegrityError):
                require_results_inventory(root, ARTIFACT_NAMES, phase="FINAL")

    def test_recovery_checker_rejects_even_empty_stale_lock_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".batch-locks").mkdir()
            with self.assertRaises(E5IntegrityError):
                require_no_recovery_state(root)

    def test_success_is_complete_and_refuses_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "results"
            write_artifacts_once(output, _artifacts())
            self.assertEqual(
                {path.name for path in output.iterdir()},
                set(ARTIFACT_NAMES),
            )
            with self.assertRaises(FileExistsError):
                write_artifacts_once(output, _artifacts())

    def test_stale_marker_and_stage_are_each_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            marker_output = Path(temporary) / "marker"
            marker_output.mkdir()
            (marker_output / TRANSACTION_MARKER).write_text("{}\n", encoding="utf-8", newline="\n")
            with self.assertRaises(AuditFailure) as marker_error:
                write_artifacts_once(marker_output, _artifacts())
            self.assertEqual(marker_error.exception.code, "E5-TRANSACTION")

            stage_output = Path(temporary) / "stage"
            stage_output.mkdir()
            stale = stage_output / f"{E5_STAGE_PREFIX}stale"
            stale.mkdir()
            with self.assertRaises(AuditFailure) as stage_error:
                write_artifacts_once(stage_output, _artifacts())
            self.assertEqual(stage_error.exception.code, "E5-TRANSACTION")
            self.assertTrue(stale.is_dir())

    def test_rename_failure_rolls_back_all_targets(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "results"
            original_rename = Path.rename
            failed_name = ARTIFACT_NAMES[2]

            def fail_one_stage_move(path: Path, target: Path) -> Path:
                if path.parent.name.startswith(E5_STAGE_PREFIX) and path.name == failed_name:
                    raise PermissionError("synthetic Windows rename refusal")
                return original_rename(path, target)

            with mock.patch.object(Path, "rename", fail_one_stage_move):
                with self.assertRaises(PermissionError):
                    write_artifacts_once(output, _artifacts())

            self.assertFalse((output / TRANSACTION_MARKER).exists())
            self.assertFalse(any((output / name).exists() for name in ARTIFACT_NAMES))
            self.assertFalse(any(path.name.startswith(E5_STAGE_PREFIX) for path in output.iterdir()))

    def test_uncertain_rollback_retains_marker_stage_and_partial_target(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "results"
            original_rename = Path.rename
            failed_move = ARTIFACT_NAMES[2]
            failed_rollback = ARTIFACT_NAMES[1]

            def fail_commit_and_rollback(path: Path, target: Path) -> Path:
                if path.parent.name.startswith(E5_STAGE_PREFIX) and path.name == failed_move:
                    raise PermissionError("synthetic commit rename refusal")
                if path.parent == output and path.name == failed_rollback:
                    raise PermissionError("synthetic rollback rename refusal")
                return original_rename(path, target)

            with mock.patch.object(Path, "rename", fail_commit_and_rollback):
                with self.assertRaises(RuntimeError):
                    write_artifacts_once(output, _artifacts())

            self.assertTrue((output / TRANSACTION_MARKER).is_file())
            self.assertTrue((output / failed_rollback).is_file())
            self.assertTrue(any(path.name.startswith(E5_STAGE_PREFIX) for path in output.iterdir()))
            with self.assertRaises(AuditFailure):
                write_artifacts_once(output, _artifacts())


if __name__ == "__main__":
    unittest.main()
