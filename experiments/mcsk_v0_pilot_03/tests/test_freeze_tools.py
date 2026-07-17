from __future__ import annotations

import importlib.util
import hashlib
import json
import stat
import sys

sys.dont_write_bytecode = True

import tempfile
import unittest
from pathlib import Path
from unittest import mock


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, relative: str):
    path = EXPERIMENT_ROOT / relative
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FreezeProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tool = _load("pilot03_freeze_protocol_test", "tools/freeze_protocol.py")

    def test_snapshot_derives_all_counts_and_result_names(self) -> None:
        snapshot = self.tool.build_protocol_snapshot(EXPERIMENT_ROOT / "mcsk_v0_pilot_03/protocol.py")
        self.assertEqual(
            snapshot["derived_counts"],
            {
                "logs": {"formation": 48, "confirmation_superset": 5760, "negative_gates": 18, "total": 5826},
                "r_cells": 576,
                "comparisons": {"total": 3456, "q": 1152, "edges_per_cell": 6},
                "random_scalars": {"formation": 192, "confirmation": 4032, "total": 4224},
                "unique_sha_draws": {"formation": 192, "confirmation": 1008, "total": 1200},
                "results": 11,
            },
        )
        self.assertEqual(len(snapshot["expected_logs"]), 5826)
        self.assertEqual(len(snapshot["expected_comparisons"]), 3456)
        self.assertEqual(len(snapshot["random_condition_certificates"]), 4224)
        self.assertEqual(len(snapshot["expected_results"]), 11)
        self.assertFalse(snapshot["formal_conditions_executed"])

    def test_protocol_write_refuses_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "protocol.json"
            self.tool.write_once(path, {"first": True})
            with self.assertRaises(self.tool.ProtocolFreezeError):
                self.tool.write_once(path, {"second": True})
            path.chmod(path.stat().st_mode | stat.S_IWUSR)

    def test_protocol_rejects_one_scalar_certificate_key_or_float_drift(self) -> None:
        module = self.tool._load_protocol(EXPERIMENT_ROOT / "mcsk_v0_pilot_03/protocol.py")
        original = module.named_random_condition_certificates

        def tampered():
            value = original()
            first = next(iter(value))
            value[first] = {**value[first], "float": value[first]["float"] + 0.125}
            return value

        module.named_random_condition_certificates = tampered
        with self.assertRaises(self.tool.ProtocolFreezeError):
            self.tool._validate_protocol(module)

    def test_protocol_rejects_arm_or_block_definition_drift(self) -> None:
        module = self.tool._load_protocol(EXPERIMENT_ROOT / "mcsk_v0_pilot_03/protocol.py")
        module.R_ARMS = {**module.R_ARMS, "QREQ-ON": {**module.R_ARMS["QREQ-ON"], "gate": "MEM"}}
        with self.assertRaises(self.tool.ProtocolFreezeError):
            self.tool._validate_protocol(module)


class FreezeManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.protocol_tool = _load("pilot03_freeze_protocol_for_manifest_test", "tools/freeze_protocol.py")
        cls.tool = _load("pilot03_freeze_manifest_test", "tools/freeze_manifest.py")

    def test_manifest_build_is_preformal_and_count_derived(self) -> None:
        snapshot = self.protocol_tool.build_protocol_snapshot(EXPERIMENT_ROOT / "mcsk_v0_pilot_03/protocol.py")
        with tempfile.TemporaryDirectory() as temporary:
            snapshot_path = Path(temporary) / "protocol-preregistration.json"
            baseline_path = Path(temporary) / "prior-batches-baseline.json"
            baseline_sha_path = Path(temporary) / "prior-batches-archive.sha256"
            snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            sha_bytes = b"synthetic-prior-baseline-row\n"
            baseline_sha_path.write_bytes(sha_bytes)
            baseline = {
                "schema_version": "mcsk-dh-pilot-03.prior-batches-baseline.v1",
                "baseline_id": "DH-PILOT-03-E0-PRIOR-BATCHES",
                "scopes": [
                    {"scope_id": "pilot01", "batch_id": "DH-PILOT-01-v1"},
                    {"scope_id": "pilot02", "batch_id": "DH-PILOT-02-v1"},
                ],
                "combined": {
                    "scope_count": 2,
                    "aggregate_sha256": hashlib.sha256(sha_bytes).hexdigest(),
                    "sha_manifest": "experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256",
                },
                "prior_invariants": {"r7": {"value": "6/6"}, "k4": {"value": "41/41"}},
                "verifier_runs": {
                    "requested": True,
                    "execution_mode": "subprocess",
                    "all_pass": True,
                    "observations": [
                        {"scope_id": "pilot01", "verdict": "PASS", "exit_code": 0},
                        {"scope_id": "pilot02", "verdict": "PASS", "exit_code": 0},
                    ],
                },
            }
            baseline_path.write_text(json.dumps(baseline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            for path in (snapshot_path, baseline_path, baseline_sha_path):
                path.chmod(path.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
            try:
                synthetic_r7 = {
                    path: hashlib.sha256(f"synthetic:{path}".encode("utf-8")).hexdigest()
                    for path in self.tool.CANONICAL_R7_FINGERPRINT_PATHS
                }
                with mock.patch.object(self.tool, "_r7_fingerprints", return_value=synthetic_r7):
                    manifest, negative = self.tool.build_manifests(
                        snapshot_path,
                        frozen_at="SYNTHETIC-PREFLIGHT",
                        prior_baseline=baseline_path,
                        prior_baseline_sha=baseline_sha_path,
                    )
            finally:
                for path in (snapshot_path, baseline_path, baseline_sha_path):
                    path.chmod(path.stat().st_mode | stat.S_IWUSR)
        self.assertEqual(manifest["expected_log_counts"]["total"], 5826)
        self.assertEqual(len(manifest["r_matrix"]["comparison_edges"]), 3456)
        self.assertEqual(manifest["protocol_preregistration"]["complete_random_scalars"], 4224)
        self.assertEqual(manifest["protocol_preregistration"]["complete_unique_sha_draws"], 1200)
        self.assertEqual(manifest["common_random_number_certificate"]["attention_tie_count"], 0)
        self.assertEqual(manifest["expected_results"], list(self.tool.EXPECTED_RESULT_NAMES))
        self.assertFalse(manifest["formal_conditions_executed_at_freeze"])
        self.assertEqual(len(negative["injections"]), 18)
        self.assertEqual(negative["expected_outcomes"], self.tool.NEGATIVE_EXPECTED_OUTCOMES)
        self.assertEqual(manifest["negative_expected_outcomes"], self.tool.NEGATIVE_EXPECTED_OUTCOMES)
        self.assertEqual(manifest["frozen_inventory"], list(manifest["frozen_file_hashes"]))
        self.assertEqual(len(manifest["r7_fingerprints"]), 6)
        self.assertEqual(
            manifest["acceptance_contract"]["counterfactual_stage_contribution"]["ordered_stages"],
            ["trace", "interpretation", "candidate", "selection", "attempt_operation", "settlement_status", "hard_account"],
        )
        self.assertRegex(manifest["manifest_payload_sha256"], r"^[0-9a-f]{64}$")
        self.assertRegex(manifest["manifest_contract_sha256"], r"^[0-9a-f]{64}$")

    def test_pair_commit_rolls_back_if_main_move_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            stage = root / "stage"
            stage.mkdir()
            staged_negative = stage / "negative.json"
            staged_main = stage / "main.json"
            staged_negative.write_text("{}\n", encoding="utf-8")
            staged_main.write_text("{}\n", encoding="utf-8")
            negative_output = root / "negative.json"
            output = root / "main.json"
            marker = root / "transaction.json"
            original_rename = Path.rename

            def fail_main(path: Path, target: Path) -> Path:
                if path == staged_main and target == output:
                    raise PermissionError("synthetic refusal")
                return original_rename(path, target)

            with mock.patch.object(Path, "rename", fail_main):
                with self.assertRaises(PermissionError):
                    self.tool._commit_frozen_pair(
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


if __name__ == "__main__":
    unittest.main()
