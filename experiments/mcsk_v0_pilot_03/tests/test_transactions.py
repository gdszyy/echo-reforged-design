from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import tempfile
import unittest
from pathlib import Path

from mcsk_v0_pilot_03.batch import _reserve_batch, _streaming_batch


class BatchTransactionTests(unittest.TestCase):
    def test_existing_output_refuses_before_reservation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            final_raw = root / "raw/DH-PILOT-03-R"
            final_summary = root / "results/DH-PILOT-03-R-run.json"
            final_raw.mkdir(parents=True)
            with self.assertRaises(FileExistsError):
                with _reserve_batch(
                    experiment_root=root,
                    batch_key="SYNTHETIC-P03-R",
                    final_raw_dir=final_raw,
                    final_summary=final_summary,
                ):
                    self.fail("reservation must not enter")

    def test_active_marker_refuses_second_writer(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw = root / "raw/synthetic"
            summary = root / "results/synthetic.json"
            with _reserve_batch(
                experiment_root=root,
                batch_key="SYNTHETIC-P03",
                final_raw_dir=raw,
                final_summary=summary,
            ):
                with self.assertRaises(FileExistsError):
                    with _reserve_batch(
                        experiment_root=root,
                        batch_key="SYNTHETIC-P03",
                        final_raw_dir=raw,
                        final_summary=summary,
                    ):
                        self.fail("second writer must not enter")

    def test_streamed_evidence_and_failed_marker_survive_condition_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw = root / "raw/synthetic"
            summary = root / "results/synthetic.json"
            with self.assertRaisesRegex(RuntimeError, "synthetic condition failure"):
                with _streaming_batch(
                    experiment_root=root,
                    batch_key="SYNTHETIC-P03",
                    final_raw_dir=raw,
                    final_summary=summary,
                ) as writer:
                    writer.write_record("SYNTHETIC-000", {"run_id": "SYNTHETIC-000", "status": "ENTERED"})
                    raise RuntimeError("synthetic condition failure")
            stage = root / ".staging/SYNTHETIC-P03"
            self.assertTrue((stage / "raw/SYNTHETIC-000.json").is_file())
            self.assertTrue((stage / "FAILED.json").is_file())
            self.assertTrue((root / ".batch-locks/SYNTHETIC-P03.lock").is_file())
            self.assertFalse(raw.exists())
            self.assertFalse(summary.exists())
            with self.assertRaises(FileExistsError):
                with _reserve_batch(
                    experiment_root=root,
                    batch_key="SYNTHETIC-RETRY",
                    final_raw_dir=raw,
                    final_summary=summary,
                ):
                    self.fail("failed formal evidence forbids every retry")


if __name__ == "__main__":
    unittest.main()
