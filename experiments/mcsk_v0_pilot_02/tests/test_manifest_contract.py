from __future__ import annotations

import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
FREEZE_TOOL = EXPERIMENT_ROOT / "tools/freeze_manifest.py"


def _load_freeze_tool():
    spec = importlib.util.spec_from_file_location("mcsk_pilot02_test_freeze_manifest", FREEZE_TOOL)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load freeze_manifest.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    return module


class ManifestContractTests(unittest.TestCase):
    def test_final_manifest_can_be_built_without_executing_formal_conditions(self) -> None:
        module = _load_freeze_tool()
        frozen_at = "TEST-PREFLIGHT"
        negative = {
            "schema_version": "mcsk-dh-pilot-02.negative-manifest.v1",
            "batch_id": "DH-PILOT-02-E4-v1",
            "protocol_batch": module.BATCH_ID,
            "frozen_at": frozen_at,
            "experiment_root": "experiments/mcsk_v0_pilot_02",
            "expected_logs": module.negative_log_entries(),
            "injections": [
                {"run_id": run_id, "expected": "rejected_at_earliest_contract"}
                for run_id in module.NEGATIVE_GATES
            ],
            "expected_outcomes": module.E4_EXPECTED_OUTCOMES,
            "overwrite_policy": "refuse",
        }
        with tempfile.TemporaryDirectory() as temporary:
            staged_negative = Path(temporary) / "negative-gates-v2.json"
            staged_negative.write_text(
                json.dumps(negative, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            manifest, rebuilt_negative = module.build_manifests(
                staged_negative,
                frozen_at=frozen_at,
            )
        self.assertEqual(rebuilt_negative, negative)
        self.assertEqual(manifest["expected_log_counts"]["total"], 2354)
        self.assertEqual(len(manifest["r_matrix"]["comparison_edges"]), 1280)
        self.assertEqual(manifest["protocol_preregistration"]["complete_random_scalars"], 1024)
        self.assertEqual(manifest["pilot01_read_only_baseline"]["archive_file_count"], 450)
        self.assertEqual(manifest["r7_revision"], None)
        self.assertEqual(manifest["k4_permanent_failure_ledger"], {"expected_rows": 41, "expected_unique_ids": 41})
        self.assertEqual(manifest["acceptance_contract"], module.CANONICAL_ACCEPTANCE_CONTRACT)
        self.assertEqual(manifest["v1_reuse_contract"], module.CANONICAL_V1_REUSE_CONTRACT)
        self.assertEqual(manifest["required_reading_non_r7"], module.CANONICAL_REQUIRED_READING_NON_R7)
        self.assertEqual(manifest["audit_only"]["status_layers"], module.CANONICAL_STATUS_LAYERS)
        self.assertNotIn(manifest["required_reading_non_r7"][0]["path"], manifest["r7_fingerprints"])
        frozen_paths = set(manifest["frozen_file_hashes"])
        self.assertIn("experiments/mcsk_v0_pilot_02/auditor/independent.py", frozen_paths)
        self.assertIn("experiments/mcsk_v0_pilot_02/README.md", frozen_paths)
        self.assertIn("experiments/mcsk_v0_pilot_02/auditor/README.md", frozen_paths)
        self.assertIn("experiments/mcsk_v0_pilot_02/auditor/tests/test_independent.py", frozen_paths)
        self.assertIn("experiments/mcsk_v0_pilot_02/tools/audit_formation.py", frozen_paths)
        self.assertTrue(all(path.startswith("experiments/mcsk_v0_pilot_02/") for path in frozen_paths))
        self.assertRegex(manifest["manifest_payload_sha256"], r"^[0-9a-f]{64}$")
        self.assertRegex(manifest["manifest_contract_sha256"], r"^[0-9a-f]{64}$")

        mutations = (
            lambda row: row["acceptance_contract"]["stopping_and_entry"].update({"no_result_aware_retry": False}),
            lambda row: row["v1_reuse_contract"]["unchanged"]["formation"].update({"episode_threshold": 0.29}),
            lambda row: row["required_reading_non_r7"][0].update({"included_in_r7_fingerprints": True}),
            lambda row: row["audit_only"]["status_layers"].__setitem__(5, "SOURCED_ATTEMPT_FAILURE"),
        )
        for mutate in mutations:
            changed = copy.deepcopy(manifest)
            mutate(changed)
            changed["manifest_contract_sha256"] = module.manifest_contract_sha256(changed)
            changed["manifest_payload_sha256"] = module.manifest_payload_sha256(changed)
            with self.assertRaises(RuntimeError):
                module.validate_main_manifest(changed)


if __name__ == "__main__":
    unittest.main()
