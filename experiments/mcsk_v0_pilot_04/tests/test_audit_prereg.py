from __future__ import annotations

import ast
import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import audit_prereg  # noqa: E402


class IndependentStaticAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest_path = ROOT / "frozen" / "protocol-preregistration.json"
        self.decision_path = ROOT / "prereg" / "decision-gate.json"
        self.manifest = audit_prereg.read_json(self.manifest_path)

    def audit_mutation(self, mutator) -> set[str]:
        mutated = copy.deepcopy(self.manifest)
        mutator(mutated)
        payload = dict(mutated)
        payload.pop("payload_sha256", None)
        mutated["payload_sha256"] = audit_prereg.sha256_json(payload)
        original_read_json = audit_prereg.read_json

        def substituted_read(path: Path):
            if Path(path).resolve() == self.manifest_path.resolve():
                return mutated
            return original_read_json(Path(path))

        with patch.object(audit_prereg, "read_json", side_effect=substituted_read):
            result = audit_prereg.audit(repo_root=REPO_ROOT, manifest_path=self.manifest_path, quick=True)
        self.assertEqual("FAIL", result["verdict"])
        return {item["code"] for item in result["failures"]}

    def audit_decision_mutation(self, mutator) -> set[str]:
        decision = copy.deepcopy(audit_prereg.read_json(self.decision_path))
        mutator(decision)
        original_read_json = audit_prereg.read_json

        def substituted_read(path: Path):
            if Path(path).resolve() == self.decision_path.resolve():
                return decision
            return original_read_json(Path(path))

        with patch.object(audit_prereg, "read_json", side_effect=substituted_read):
            result = audit_prereg.audit(repo_root=REPO_ROOT, manifest_path=self.manifest_path, quick=True)
        self.assertEqual("FAIL", result["verdict"])
        return {item["code"] for item in result["failures"]}

    def test_current_package_quick_audit_is_explicitly_partial(self) -> None:
        result = audit_prereg.audit(repo_root=REPO_ROOT, manifest_path=self.manifest_path, quick=True)
        self.assertEqual("PARTIAL", result["verdict"])
        self.assertEqual("READY", result["computed_full_review_verdict"])
        self.assertEqual("static_prereg_without_prior_archive_rehash", result["audit_scope"])
        self.assertEqual(["PRIOR-ARCHIVE-AGGREGATES"], result["skipped_checks"])
        self.assertEqual(0, result["failure_count"], result["failures"])
        self.assertEqual([], result["pending"])

    def test_owner_approval_freezes_design_without_authorizing_batch(self) -> None:
        approval = self.manifest["mechanism_delta"]["owner_approval"]
        self.assertEqual("APPROVED", self.manifest["mechanism_delta"]["owner_decision"])
        self.assertEqual("FROZEN", self.manifest["freeze_state"])
        self.assertEqual("批准V4变化", approval["decision_text"])
        self.assertFalse(approval["formal_batch_authorized"])
        self.assertFalse(self.manifest["formal_conditions_executed"])

    def test_owner_approval_cannot_be_expanded_to_formal_execution(self) -> None:
        codes = self.audit_mutation(lambda value: value["mechanism_delta"]["owner_approval"].__setitem__("formal_batch_authorized", True))
        self.assertIn("OWNER-APPROVAL-RECORD", codes)

    def test_approved_design_cannot_return_to_mutable_state(self) -> None:
        codes = self.audit_mutation(lambda value: value.__setitem__("freeze_state", "PENDING_OWNER_DECISION"))
        self.assertIn("OWNER-DECISION-FREEZE-STATE", codes)

    def test_auditor_source_has_no_forbidden_import(self) -> None:
        self.assertEqual([], audit_prereg._source_import_failures(ROOT / "audit_prereg.py"))
        tree = ast.parse((ROOT / "audit_prereg.py").read_text(encoding="utf-8"))
        imported = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        self.assertNotIn("protocol", imported)

    def test_independent_count_reconstruction_matches(self) -> None:
        self.assertEqual(self.manifest["derived_counts"], audit_prereg._derived_counts(self.manifest))

    def test_independent_condition_and_comparison_hashes_match(self) -> None:
        certificates = self.manifest["enumeration_certificates"]
        self.assertEqual(certificates["condition_matrix_sha256"], audit_prereg.sha256_json(audit_prereg._condition_records(self.manifest)))
        self.assertEqual(certificates["comparison_matrix_sha256"], audit_prereg.sha256_json(audit_prereg._comparison_records(self.manifest)))
        self.assertEqual(certificates["shared_cell_matrix_sha256"], audit_prereg.sha256_json(audit_prereg._shared_cell_records(self.manifest)))
        self.assertEqual(certificates["q_stratum_registry_sha256"], audit_prereg.sha256_json(audit_prereg._q_stratum_records(self.manifest)))
        self.assertEqual(certificates["formation_random_certificate_sha256"], audit_prereg.sha256_json(audit_prereg._formation_random_certificates(self.manifest)))
        self.assertEqual(certificates["r_unique_random_certificate_sha256"], audit_prereg.sha256_json(audit_prereg._r_unique_random_certificates(self.manifest)))

    def test_q_or_b_read_is_detected(self) -> None:
        affordance = copy.deepcopy(self.manifest["affordance_contract"])
        affordance["source_reads"].append("actor.B.request")
        self.assertTrue(audit_prereg._forbidden_affordance_reads(affordance))

    def test_declared_ordinary_sources_are_clean(self) -> None:
        self.assertEqual([], audit_prereg._forbidden_affordance_reads(self.manifest["affordance_contract"]))

    def test_previewed_seed_mutation_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["seed_tape_derivation"]["f_masters"].__setitem__(0, 0))
        self.assertIn("MASTER-SHA-DERIVATION", codes)

    def test_q_on_only_substitute_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["candidate_surface_contract"].__setitem__("q_on_may_add_exclusive_operation", True))
        self.assertIn("SUBSTITUTE-SURFACE-INVARIANCE", codes)

    def test_affordance_q_leak_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["affordance_contract"]["source_reads"].append("actor.B.request"))
        self.assertIn("AFFORDANCE-NO-Q-B-LEAK", codes)

    def test_unsourced_time_affordance_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["affordance_contract"].__setitem__("source_reads", [item for item in value["affordance_contract"]["source_reads"] if not item.startswith("time.")]))
        self.assertIn("AFFORDANCE-SOURCE-COMPLETENESS", codes)

    def test_neutral_competitor_deletion_is_rejected(self) -> None:
        def mutate(value):
            value["candidate_surface_contract"]["neutral_signatures_by_competition"]["CB0-NEUTRAL-LOW"].pop()
        codes = self.audit_mutation(mutate)
        self.assertIn("NEUTRAL-SURFACE-ARM-INVARIANCE", codes)

    def test_q_reward_or_forced_selection_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["mechanism_constants"].__setitem__("q_reward_delta", 1))
        self.assertIn("UNCHANGED-SELECTION-AND-BOUNDARIES", codes)

    def test_resource_spoof_endpoint_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["witness_contract"]["attempt_operation_changed"].__setitem__("resource_only_difference_is_false", False))
        self.assertIn("NO-RESOURCE-SPOOF", codes)

    def test_label_candidate_generation_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["control_contracts"]["AB-LABEL-02"].__setitem__("may_generate_candidates", True))
        self.assertIn("LABEL-READ-ONLY-CONTROL", codes)

    def test_hidden_control_candidate_generation_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["control_contracts"]["HID"].__setitem__("may_generate_candidates", True))
        self.assertIn("HID-CONTROL-ONLY", codes)

    def test_cross_block_pair_shape_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["comparison_edges"][0].__setitem__("right_physical_block", "PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE"))
        self.assertIn("PAIR-UNIQUE-VARIABLE", codes)

    def test_negative_control_main_contribution_is_rejected(self) -> None:
        def mutate(value):
            target = next(item for item in value["q_stratum_registry"] if item["physical_role"] == "negative_boundary_control")
            target["contributes_main"] = True
            value["enumeration_certificates"]["q_stratum_registry_sha256"] = audit_prereg.sha256_json(value["q_stratum_registry"])
        codes = self.audit_mutation(mutate)
        self.assertIn("Q-STRATUM-REGISTRY", codes)

    def test_preview_endpoint_unfreeze_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["freeze_contract"]["preview_forbidden"].remove("endpoint"))
        self.assertIn("PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN", codes)

    def test_all_eighteen_adversarial_gates_are_exact(self) -> None:
        gates = {item["id"] for item in self.manifest["adversarial_gates"] if item["expected"] == "REJECT"}
        self.assertEqual(audit_prereg.REQUIRED_GATES, gates)
        self.assertEqual(18, len(gates))
        self.assertEqual(gates, set(audit_prereg.ADVERSARIAL_GATE_ENFORCEMENT))

    def test_all_eighteen_adversarial_gates_have_live_mutation_enforcement(self) -> None:
        def remove_preview(name):
            return lambda value: value["freeze_contract"]["preview_forbidden"].remove(name)

        mutations = {
            "PREVIEW-SEED": remove_preview("seed"),
            "PREVIEW-THRESHOLD": remove_preview("threshold"),
            "PREVIEW-ADMISSION": remove_preview("admission"),
            "PREVIEW-BLOCK": remove_preview("physical_block"),
            "PREVIEW-ENDPOINT": remove_preview("endpoint"),
            "QON-SUBSTITUTE-ONLY": lambda value: value["candidate_surface_contract"].__setitem__("q_on_may_add_exclusive_operation", True),
            "QON-DELETE-COMPETITOR": lambda value: value["candidate_surface_contract"].__setitem__("arm_may_delete_or_insert_neutral_competitor", True),
            "QON-FORCE-SELECTION": lambda value: value["mechanism_constants"].__setitem__("q_reward_delta", 1),
            "AFFORDANCE-Q-B-REQUEST-CLUE-LEAK": lambda value: value["affordance_contract"]["source_reads"].append("actor.B.request"),
            "PHYSICAL-BLOCK-DRIFT": lambda value: value["comparison_edges"][0].__setitem__("right_physical_block", "PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE"),
            "COMPETITION-BLOCK-DRIFT": lambda value: value["comparison_edges"][0].__setitem__("right_competition_block", "CB1-NEUTRAL-HIGH"),
            "CROSS-BLOCK-DIAGONAL": lambda value: value["acceptance"].__setitem__("cross_block_pairs_forbidden", False),
            "RESOURCE-AS-OPERATION": lambda value: value["witness_contract"]["attempt_operation_changed"].__setitem__("resource_only_difference_is_false", False),
            "LABEL-CHANGES-TRAJECTORY": lambda value: value["control_contracts"]["AB-LABEL-02"].__setitem__("raw_trajectory_difference_tolerance", 1),
            "HIDDEN-QUEUE-CANDIDATE": lambda value: value["control_contracts"]["HID"].__setitem__("may_generate_candidates", True),
            "UNSOURCED-AFFORDANCE-OBJECT-POSITION-BODY-PATH-TIME": lambda value: value["affordance_contract"].__setitem__("source_reads", [item for item in value["affordance_contract"]["source_reads"] if not item.startswith("time.")]),
            "NEGATIVE-CONTROL-CONTRIBUTES-MAIN": lambda value: value["acceptance"].__setitem__("negative_zero_witness_cannot_improve_main", False),
            "Q-LINEAGE-AS-MAIN-WITNESS": lambda value: value["witness_contract"]["q_lineage_selected"].__setitem__("may_not_create_witness", False),
        }
        self.assertEqual(audit_prereg.REQUIRED_GATES, set(mutations))
        for gate_id, mutator in mutations.items():
            with self.subTest(gate_id=gate_id):
                codes = self.audit_mutation(mutator)
                expected_codes = audit_prereg.ADVERSARIAL_GATE_ENFORCEMENT[gate_id]
                self.assertTrue(set(expected_codes).intersection(codes), {"gate": gate_id, "expected": expected_codes, "actual": codes})

    def test_all_decision_gate_authoritative_fields_are_hash_bound(self) -> None:
        decision = audit_prereg.read_json(self.decision_path)
        paths = [
            ("schema_version",),
            ("batch_id",),
            ("review_verdict",),
            ("mechanism_delta",),
            ("owner_decision",),
            ("decision_question",),
            ("approve_means",),
            ("reject_means",),
            ("remaining_gate",),
        ]
        paths.extend(("owner_approval", key) for key in decision["owner_approval"])
        paths.extend(("v3_evidence", key) for key in decision["v3_evidence"])
        paths.extend(("independent_dependency", key) for key in decision["independent_dependency"])

        def tamper(value, path):
            target = value
            for key in path[:-1]:
                target = target[key]
            current = target[path[-1]]
            if current is None:
                replacement = "TAMPERED"
            elif isinstance(current, bool):
                replacement = not current
            elif isinstance(current, int):
                replacement = current + 1
            elif isinstance(current, list):
                replacement = [*current, "TAMPERED"]
            else:
                replacement = f"{current}-TAMPERED"
            target[path[-1]] = replacement

        for path in paths:
            with self.subTest(path=".".join(path)):
                codes = self.audit_decision_mutation(lambda value, path=path: tamper(value, path))
                self.assertIn("DECISION-GATE-CONSISTENCY", codes)
        codes = self.audit_decision_mutation(lambda value: value.__setitem__("unexpected_authority", True))
        self.assertIn("DECISION-GATE-CONSISTENCY", codes)
        codes = self.audit_decision_mutation(lambda value: value.pop("remaining_gate"))
        self.assertIn("DECISION-GATE-CONSISTENCY", codes)

    def test_quick_require_ready_is_rejected_without_running_any_condition(self) -> None:
        exit_code = audit_prereg.main([
            "--repo-root",
            str(REPO_ROOT),
            "--manifest",
            str(self.manifest_path),
            "--quick",
            "--require-ready",
        ])
        self.assertEqual(2, exit_code)

    def test_missing_and_invalid_manifest_return_structured_errors_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = Path(temporary)
            cases = {
                "missing": (temporary_path / "missing.json", "MANIFEST-NOT-FOUND"),
                "invalid-json": (temporary_path / "invalid.json", "MANIFEST-INVALID-JSON"),
                "duplicate-key": (temporary_path / "duplicate.json", "MANIFEST-INVALID-JSON"),
                "invalid-schema": (temporary_path / "schema.json", "MANIFEST-SCHEMA"),
            }
            cases["invalid-json"][0].write_text("{", encoding="utf-8")
            cases["duplicate-key"][0].write_text('{"schema_version":"a","schema_version":"b"}', encoding="utf-8")
            cases["invalid-schema"][0].write_text(json.dumps({"schema_version": "wrong"}), encoding="utf-8")
            for name, (path, expected_code) in cases.items():
                with self.subTest(name=name):
                    stdout = io.StringIO()
                    stderr = io.StringIO()
                    with redirect_stdout(stdout), redirect_stderr(stderr):
                        exit_code = audit_prereg.main([
                            "--repo-root",
                            str(REPO_ROOT),
                            "--manifest",
                            str(path),
                            "--quick",
                        ])
                    self.assertEqual(1, exit_code)
                    self.assertNotIn("Traceback", stdout.getvalue())
                    self.assertNotIn("Traceback", stderr.getvalue())
                    result = json.loads(stdout.getvalue())
                    self.assertEqual("FAIL", result["verdict"])
                    self.assertEqual(expected_code, result["failures"][0]["code"])

    def test_package_contains_no_raw_or_results_directory(self) -> None:
        self.assertFalse((ROOT / "raw").exists())
        self.assertFalse((ROOT / "results").exists())

    def test_completed_baseline_commit_is_distinct_from_prereg_head(self) -> None:
        baseline = self.manifest["prior_evidence"]["baseline_audit"]
        self.assertEqual("COMPLETE", baseline["status"])
        self.assertEqual("72f5ab870a68f63c7cecd394b0c1442485ebac25", baseline["evidence_commit_sha"])
        self.assertNotEqual(baseline["workspace_head_at_prereg"], baseline["evidence_commit_sha"])
        self.assertEqual("3508e16cd585f3d4451e5b0069fbd2d55cea1114", baseline["workspace_head_at_prereg"])

    def test_tampered_baseline_parent_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["prior_evidence"]["baseline_audit"].__setitem__("evidence_commit_parent_sha", "0" * 40))
        self.assertIn("BASELINE-COMMIT-METADATA", codes)

    def test_tampered_baseline_path_count_is_rejected(self) -> None:
        codes = self.audit_mutation(lambda value: value["prior_evidence"]["baseline_audit"].__setitem__("evidence_commit_path_count", 8792))
        self.assertIn("BASELINE-COMMIT-PATHSET", codes)


if __name__ == "__main__":
    unittest.main()
