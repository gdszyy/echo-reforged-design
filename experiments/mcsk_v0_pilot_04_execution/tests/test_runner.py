from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path


PACKAGE = Path(__file__).resolve().parents[1]
if str(PACKAGE) not in sys.path:
    sys.path.insert(0, str(PACKAGE))

import runner  # noqa: E402
import verifier  # noqa: E402


class IsolatedRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.formal = runner.load_json(runner.PREREG_PATH)
        self.contract = runner.load_json(runner.CONTRACT_PATH)
        self.smoke = runner.smoke_design()

    def _q_pair(self):
        physical = "PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE"
        competition = "CB0-NEUTRAL-LOW"
        left = runner.simulate_recall(self.smoke, 0, 0, physical, competition, "QREQ-ON", True)
        right = runner.simulate_recall(self.smoke, 0, 0, physical, competition, "QREQ-OFF", True)
        edge = next(item for item in self.smoke["comparison_edges"] if item["edge"] == "QREQ-ON__QREQ-OFF")
        return left, right, edge

    def _assert_runner_gate(self, gate_id, callback):
        with self.assertRaises(runner.GateViolation) as raised:
            callback()
        self.assertEqual(raised.exception.gate_id, gate_id)

    def test_static_formal_plan_matches_frozen_certificates_without_execution(self):
        runner.validate_prereg(self.formal, self.contract)
        conditions = runner.condition_matrix(self.formal)
        comparisons = runner.comparison_matrix(self.formal)
        self.assertEqual(len(conditions), 15424)
        self.assertEqual(len(comparisons), 9216)
        self.assertEqual(runner.sha256_json(conditions), self.formal["enumeration_certificates"]["condition_matrix_sha256"])
        self.assertEqual(runner.sha256_json(comparisons), self.formal["enumeration_certificates"]["comparison_matrix_sha256"])

    def test_smoke_is_nonformal_deterministic_and_complete(self):
        with tempfile.TemporaryDirectory() as root:
            first = Path(root) / "first"
            second = Path(root) / "second"
            runner.execute_smoke(first)
            runner.execute_smoke(second)
            for relative in ["raw/formation.jsonl", "raw/recall.jsonl", "results/runner-results.json"]:
                self.assertEqual(runner.sha256_file(first / relative), runner.sha256_file(second / relative))
            formation = verifier.read_jsonl(first / "raw/formation.jsonl")
            recall = verifier.read_jsonl(first / "raw/recall.jsonl")
            self.assertEqual(len(formation), 6)
            self.assertEqual(len(recall), 360)
            self.assertFalse(any(row["stopped_early"] for row in formation + recall))
            self.assertEqual({row["ticks_executed"] for row in formation}, {4})
            self.assertEqual({row["decision_boundaries_executed"] for row in recall}, {3})

    def test_failure_injection_preserves_marker_and_prevents_retry(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "interrupted"
            with self.assertRaisesRegex(RuntimeError, "injected nonformal interruption"):
                runner.execute_smoke(output, fault_after_recall=7)
            self.assertTrue((output / "RUN-STARTED.json").is_file())
            with self.assertRaisesRegex(RuntimeError, "must not already exist"):
                runner.execute_smoke(output)

    def test_smoke_manifest_and_environment_are_hash_bound(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "smoke"
            runner.execute_smoke(output)
            manifest = runner.load_json(output / "manifest.json")
            self.assertFalse(manifest["formal"])
            self.assertTrue(runner.load_json(output / "environment.json")["python_dont_write_bytecode"])
            self.assertEqual(verifier.verify_hash_binding(output, manifest["artifact_sha256"]), [])

    def test_frozen_verdict_table_preserves_inconclusive(self):
        item = {
            "physical_role": "primary",
            "entered": 5,
            "candidate_changed": 5,
            "witness": 0,
            "structural_failures": 0,
            "target_candidate_count": 0,
            "target_attempt_count": 0,
        }
        self.assertEqual(runner.classify_stratum(item), "INCONCLUSIVE")
        self.assertEqual(verifier.audit_classify_stratum(item), "INCONCLUSIVE")
        item["witness"] = 1
        self.assertEqual(runner.classify_stratum(item), "PASS")
        self.assertEqual(verifier.audit_classify_stratum(item), "PASS")
        item["candidate_changed"] = 4
        self.assertEqual(runner.classify_stratum(item), "FAIL")
        self.assertEqual(verifier.audit_classify_stratum(item), "FAIL")

    def test_pair_unique_variable_is_explicitly_enforced(self):
        left, right, edge = self._q_pair()
        right = copy.deepcopy(right)
        right["intervention"]["unexpected"] = True
        self._assert_runner_gate("PAIR-UNIQUE-VARIABLE", lambda: runner.compare_pair(left, right, edge, self.smoke))
        failures: list[str] = []
        verifier.audit_pair(left, right, edge, self.smoke, failures)
        self.assertIn("PAIR-UNIQUE-VARIABLE", failures)

    def test_all_18_gate_mutations_rejected_by_runner_and_auditor(self):
        seen: set[str] = set()

        prereg_mutations = {
            "PREVIEW-SEED": lambda d: d["seed_tape_derivation"]["f_masters"].__setitem__(0, 0),
            "PREVIEW-THRESHOLD": lambda d: d["mechanism_constants"]["formation_thresholds"].__setitem__("encode_episode", 0.29),
            "PREVIEW-ADMISSION": lambda d: d["r_arm_specs"]["QREQ-ON"].__setitem__("gate", "MEM"),
            "PREVIEW-BLOCK": lambda d: d["dimensions"]["physical_blocks"].reverse(),
            "PREVIEW-ENDPOINT": lambda d: d["mechanism_constants"].__setitem__("stop_on_formation", True),
        }
        for gate_id, mutate in prereg_mutations.items():
            design = copy.deepcopy(self.formal)
            mutate(design)
            self._assert_runner_gate(gate_id, lambda design=design: runner.validate_prereg(design, self.contract, verify_payload=False))
            failures: list[str] = []
            verifier.audit_prereg_contract(design, self.contract, failures)
            self.assertTrue(any(item.startswith(gate_id) for item in failures), (gate_id, failures))
            seen.add(gate_id)

        left, right, edge = self._q_pair()

        mutated = copy.deepcopy(right)
        mutated["candidates"] = [item for item in mutated["candidates"] if not item["candidate_id"].startswith("target:")]
        self._assert_runner_gate("QON-SUBSTITUTE-ONLY", lambda: runner.validate_record(mutated, self.smoke))
        failures = []
        verifier.audit_record(mutated, right, self.smoke, failures)
        self.assertIn("QON-SUBSTITUTE-ONLY", failures)
        seen.add("QON-SUBSTITUTE-ONLY")

        mutated = copy.deepcopy(left)
        mutated["candidates"] = [item for item in mutated["candidates"] if not item["candidate_id"].startswith("neutral:")]
        self._assert_runner_gate("QON-DELETE-COMPETITOR", lambda: runner.validate_record(mutated, self.smoke))
        failures = []
        verifier.audit_record(mutated, left, self.smoke, failures)
        self.assertIn("QON-DELETE-COMPETITOR", failures)
        seen.add("QON-DELETE-COMPETITOR")

        mutated = copy.deepcopy(left)
        mutated["selected_candidate_id"] = "forced-by-arm"
        self._assert_runner_gate("QON-FORCE-SELECTION", lambda: runner.validate_record(mutated, self.smoke))
        failures = []
        verifier.audit_record(mutated, left, self.smoke, failures)
        self.assertIn("QON-FORCE-SELECTION", failures)
        seen.add("QON-FORCE-SELECTION")

        mutated = copy.deepcopy(left)
        mutated["affordance_source_projection"]["Q"] = True
        self._assert_runner_gate("AFFORDANCE-Q-B-REQUEST-CLUE-LEAK", lambda: runner.validate_record(mutated, self.smoke))
        failures = []
        verifier.audit_record(mutated, left, self.smoke, failures)
        self.assertIn("AFFORDANCE-Q-B-REQUEST-CLUE-LEAK", failures)
        seen.add("AFFORDANCE-Q-B-REQUEST-CLUE-LEAK")

        mutated_right = copy.deepcopy(right)
        mutated_right["physical_block"] = "PC0-DIRECT-FEASIBLE"
        self._assert_runner_gate("PHYSICAL-BLOCK-DRIFT", lambda: runner.compare_pair(left, mutated_right, edge, self.smoke))
        failures = []
        verifier.audit_pair(left, mutated_right, edge, self.smoke, failures)
        self.assertIn("PHYSICAL-BLOCK-DRIFT", failures)
        seen.add("PHYSICAL-BLOCK-DRIFT")

        mutated_right = copy.deepcopy(right)
        mutated_right["competition_block"] = "CB1-NEUTRAL-HIGH"
        self._assert_runner_gate("COMPETITION-BLOCK-DRIFT", lambda: runner.compare_pair(left, mutated_right, edge, self.smoke))
        failures = []
        verifier.audit_pair(left, mutated_right, edge, self.smoke, failures)
        self.assertIn("COMPETITION-BLOCK-DRIFT", failures)
        seen.add("COMPETITION-BLOCK-DRIFT")

        mutated_right = copy.deepcopy(right)
        mutated_right["physical_block"] = "PC0-DIRECT-FEASIBLE"
        mutated_right["competition_block"] = "CB1-NEUTRAL-HIGH"
        self._assert_runner_gate("CROSS-BLOCK-DIAGONAL", lambda: runner.compare_pair(left, mutated_right, edge, self.smoke))
        failures = []
        verifier.audit_pair(left, mutated_right, edge, self.smoke, failures)
        self.assertIn("CROSS-BLOCK-DIAGONAL", failures)
        seen.add("CROSS-BLOCK-DIAGONAL")

        mutated = copy.deepcopy(left)
        mutated["trajectory"]["attempt_operation"] = "resource_delta"
        self._assert_runner_gate("RESOURCE-AS-OPERATION", lambda: runner.validate_record(mutated, self.smoke))
        failures = []
        verifier.audit_record(mutated, left, self.smoke, failures)
        self.assertIn("RESOURCE-AS-OPERATION", failures)
        seen.add("RESOURCE-AS-OPERATION")

        physical = "PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE"
        competition = "CB0-NEUTRAL-LOW"
        label_left = runner.simulate_recall(self.smoke, 0, 0, physical, competition, "L-OFF", True)
        label_right = runner.simulate_recall(self.smoke, 0, 0, physical, competition, "L-ON", True)
        label_edge = next(item for item in self.smoke["comparison_edges"] if item["edge"] == "L-OFF__L-ON")
        label_right["trajectory"]["settlement_status"] = "LABEL-MUTATED"
        self._assert_runner_gate("LABEL-CHANGES-TRAJECTORY", lambda: runner.compare_pair(label_left, label_right, label_edge, self.smoke))
        failures = []
        verifier.audit_pair(label_left, label_right, label_edge, self.smoke, failures)
        self.assertIn("LABEL-CHANGES-TRAJECTORY", failures)
        seen.add("LABEL-CHANGES-TRAJECTORY")

        hidden = runner.simulate_formation(self.smoke, 0, "HID")
        hidden["prospective_fragments"] = [{"forbidden": True}]
        self._assert_runner_gate("HIDDEN-QUEUE-CANDIDATE", lambda: runner.validate_formation(hidden, self.smoke))
        failures = []
        verifier.audit_formation(hidden, runner.simulate_formation(self.smoke, 0, "HID"), failures)
        self.assertIn("HIDDEN-QUEUE-CANDIDATE", failures)
        seen.add("HIDDEN-QUEUE-CANDIDATE")

        mutated = copy.deepcopy(left)
        mutated["affordance_source_projection"].pop("time.available_time_units")
        self._assert_runner_gate("UNSOURCED-AFFORDANCE-OBJECT-POSITION-BODY-PATH-TIME", lambda: runner.validate_record(mutated, self.smoke))
        failures = []
        verifier.audit_record(mutated, left, self.smoke, failures)
        self.assertIn("UNSOURCED-AFFORDANCE-OBJECT-POSITION-BODY-PATH-TIME", failures)
        seen.add("UNSOURCED-AFFORDANCE-OBJECT-POSITION-BODY-PATH-TIME")

        role = {"physical_role": "negative_boundary_control", "contributes_main": True}
        self._assert_runner_gate("NEGATIVE-CONTROL-CONTRIBUTES-MAIN", lambda: runner.validate_role_partition(role))
        failures = []
        verifier.audit_role_partition(role, failures)
        self.assertIn("NEGATIVE-CONTROL-CONTRIBUTES-MAIN", failures)
        seen.add("NEGATIVE-CONTROL-CONTRIBUTES-MAIN")

        lineage_left = copy.deepcopy(left)
        lineage_left["q_lineage_selected"] = True
        bad_metrics = {
            "candidate_set_changed": True,
            "selection_changed": False,
            "attempt_operation_changed": False,
            "settlement_status_changed": False,
            "witness": True,
        }
        self._assert_runner_gate("Q-LINEAGE-AS-MAIN-WITNESS", lambda: runner.validate_witness_metrics(lineage_left, right, bad_metrics))
        failures = []
        verifier.audit_witness_metrics(lineage_left, right, bad_metrics, failures)
        self.assertIn("Q-LINEAGE-AS-MAIN-WITNESS", failures)
        seen.add("Q-LINEAGE-AS-MAIN-WITNESS")

        declared = {item["id"] for item in self.formal["adversarial_gates"]}
        mapped = {item["id"] for item in runner.load_json(runner.GATE_MAP_PATH)["gates"]}
        self.assertEqual(seen, declared)
        self.assertEqual(mapped, declared)
        self.assertEqual(len(seen), 18)


if __name__ == "__main__":
    unittest.main()
