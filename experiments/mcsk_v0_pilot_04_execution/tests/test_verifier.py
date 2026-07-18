from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path


PACKAGE = Path(__file__).resolve().parents[1]
if str(PACKAGE) not in sys.path:
    sys.path.insert(0, str(PACKAGE))

import runner  # noqa: E402
import verifier  # noqa: E402


class IndependentVerifierTests(unittest.TestCase):
    def test_decision_gate_preserves_prereg_no_run_authorization(self):
        decision = runner.load_json(runner.DECISION_GATE_PATH)
        self.assertIs(decision["owner_approval"]["formal_batch_authorized"], False)
        self.assertEqual(decision["owner_approval"]["scope"], "V4 generic affordance mechanism delta design freeze only")

    def test_git_blob_hash_preserves_trailing_newline_bytes(self):
        contract = runner.load_json(PACKAGE / "execution-contract.json")
        commit = contract["prereg_commit_a"]
        for path, expected in contract["critical_frozen_inputs"].items():
            self.assertEqual(runner._git_sha256(commit, path), expected)
            self.assertEqual(verifier._git_sha256(commit, path), expected)

    def test_declaration_enforcement_test_map_has_live_symbols(self):
        gate_map = runner.load_json(PACKAGE / "gate-map.json")["gates"]
        runner_source = (PACKAGE / "runner.py").read_text(encoding="utf-8")
        verifier_source = (PACKAGE / "verifier.py").read_text(encoding="utf-8")
        tests_source = (PACKAGE / "tests/test_runner.py").read_text(encoding="utf-8")
        self.assertEqual(len(gate_map), 18)
        for item in gate_map:
            runner_symbol = item["runner"].split(":", 1)[0]
            auditor_symbol = item["auditor"].split(":", 1)[0]
            self.assertIn(f"def {runner_symbol}", runner_source, item["id"])
            self.assertIn(f"def {auditor_symbol}", verifier_source, item["id"])
            self.assertIn(f"def {item['test']}", tests_source, item["id"])

    def test_verifier_source_has_no_runner_or_prereg_enumerator_import(self):
        source = (PACKAGE / "verifier.py").read_text(encoding="utf-8")
        self.assertNotIn("import runner", source)
        self.assertNotIn("from runner", source)
        self.assertNotIn("import protocol", source)
        self.assertNotIn("from experiments.mcsk_v0_pilot_04", source)
        self.assertNotEqual(runner.sha256_file(PACKAGE / "runner.py"), runner.sha256_file(PACKAGE / "verifier.py"))

    def test_raw_manifest_decision_and_runner_hash_mutations_fail(self):
        with tempfile.TemporaryDirectory() as root:
            base = Path(root)
            names = ["raw.jsonl", "manifest.json", "decision-gate.json", "runner.py"]
            for name in names:
                (base / name).write_text(f"frozen:{name}\n", encoding="utf-8", newline="\n")
            mapping = {name: hashlib.sha256((base / name).read_bytes()).hexdigest() for name in names}
            self.assertEqual(verifier.verify_hash_binding(base, mapping), [])
            for name in names:
                original = (base / name).read_bytes()
                (base / name).write_bytes(original + b"tamper")
                self.assertEqual(verifier.verify_hash_binding(base, mapping), [name])
                (base / name).write_bytes(original)

    def test_verifier_is_read_only_even_for_incomplete_evidence(self):
        with tempfile.TemporaryDirectory() as root:
            evidence = Path(root)
            sentinel = evidence / "sentinel.txt"
            sentinel.write_text("unchanged\n", encoding="utf-8", newline="\n")
            before = {path.name: path.read_bytes() for path in evidence.iterdir()}
            report = verifier.audit_evidence(evidence)
            after = {path.name: path.read_bytes() for path in evidence.iterdir()}
            self.assertEqual(report["audit_verdict"], "FAIL")
            self.assertEqual(before, after)

    def test_independent_smoke_reconstruction_matches_every_record(self):
        design = runner.smoke_design()
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "smoke"
            runner.execute_smoke(output)
            formation = verifier.read_jsonl(output / "raw/formation.jsonl")
            recall = verifier.read_jsonl(output / "raw/recall.jsonl")
            expected_f = [
                verifier.expected_formation(design, slot, arm)
                for slot in range(design["dimensions"]["f_slot_count"])
                for arm in design["dimensions"]["f_arms"]
            ]
            self.assertEqual(formation, expected_f)
            admitted = {row["slot"]: row["fwd_admitted"] for row in expected_f if row["arm"] == "VIS"}
            conditions = [row for row in verifier.audit_condition_matrix(design) if row["phase"] == "R"]
            expected_r = [verifier.expected_recall(design, condition, admitted[condition["slot"]]) for condition in conditions]
            self.assertEqual(recall, expected_r)


if __name__ == "__main__":
    unittest.main()
