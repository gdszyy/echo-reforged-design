from __future__ import annotations

import ast
import copy
import importlib.util
import inspect
import json
from pathlib import Path
import unittest


PACKAGE = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[4]
SPEC_PATH = PACKAGE / "architecture-spec.json"
SOURCE_PATH = PACKAGE / "architecture.py"
VALIDATOR_PATH = PACKAGE / "independent_validator.py"
ASSESSMENT_PATH = PACKAGE / "architecture-assessment.json"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


architecture = _load_module("pilot05_m_architecture", SOURCE_PATH)
validator = _load_module("pilot05_m_architecture_validator", VALIDATOR_PATH)


def _spec() -> dict:
    return json.loads(SPEC_PATH.read_text(encoding="utf-8"))


def _assessment() -> dict:
    return json.loads(ASSESSMENT_PATH.read_text(encoding="utf-8"))


class ArchitectureBehaviorTests(unittest.TestCase):
    def test_01_canonical_reference_qualification_passes(self) -> None:
        result = architecture.qualify(_spec())
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual((result["checks_passed"], result["checks_total"]), (31, 31))
        self.assertFalse(result["pairs"]["target_interface"]["candidate_semantic_delta"])
        self.assertTrue(result["pairs"]["sensitivity_positive"]["candidate_semantic_delta"])
        self.assertFalse(result["pairs"]["specificity_negative"]["candidate_semantic_delta"])

    def test_02_target_delta_is_an_outcome_not_a_qualification_gate(self) -> None:
        value = _spec()
        state = value["fixtures"]["target_interface"]["arms"]["SOURCE-VISIBLE"]["retained_private_states"][0]
        state["priority_u64"] = 6
        result = architecture.qualify(value)
        self.assertEqual(result["verdict"], "PASS")
        self.assertTrue(result["pairs"]["target_interface"]["candidate_semantic_delta"])
        self.assertEqual(result["decision"]["target_fixture_outcome"], "MEASURED_DELTA_SYNTHETIC_NOT_M_EVIDENCE")

    def test_03_consumer_signature_has_no_arm_or_hidden_truth_input(self) -> None:
        parameters = list(inspect.signature(architecture.join_source_memory_with_fixed_q).parameters)
        self.assertEqual(parameters, ["decision_context", "current_q_trace", "retained_private_states", "spec"])
        self.assertFalse(any(token in name for name in parameters for token in ("arm", "visibility", "mask", "hidden", "result")))

    def test_04_target_arm_unknown_q_payload_is_rejected(self) -> None:
        value = _spec()
        value["fixtures"]["target_interface"]["arms"]["SOURCE-IDENTITY-MASKED"]["current_q_trace"] = {
            "arrived": False
        }
        with self.assertRaises(architecture.ArchitectureError):
            architecture.qualify(value)

    def test_05_masked_independent_source_contamination_fails(self) -> None:
        value = _spec()
        value["fixtures"]["target_interface"]["arms"]["SOURCE-IDENTITY-MASKED"]["independent_source_evidence"] = True
        result = architecture.qualify(value)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("target_no_source_contamination_derived", result["failed_checks"])

    def test_06_future_q_candidate_hidden_in_private_state_is_rejected(self) -> None:
        value = _spec()
        state = value["fixtures"]["target_interface"]["arms"]["SOURCE-VISIBLE"]["retained_private_states"][0]
        state["candidate_template"] = {"signature": "hidden-future-response"}
        with self.assertRaises(architecture.ArchitectureError):
            architecture.qualify(value)

    def test_07_positive_control_must_change_concrete_semantics(self) -> None:
        value = _spec()
        state = value["fixtures"]["sensitivity_positive"]["arms"]["CONTROL-PRIORITY-HIGH"]["retained_private_states"][0]
        state["priority_u64"] = 4
        result = architecture.qualify(value)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("positive_control_concrete_candidate_semantic_delta", result["failed_checks"])

    def test_08_irrelevant_actor_cannot_leak_into_endpoint(self) -> None:
        value = _spec()
        state = value["fixtures"]["specificity_negative"]["arms"]["IRRELEVANT-STATE-PRESENT"]["retained_private_states"][0]
        state["source_actor_id"] = "C"
        result = architecture.qualify(value)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("negative_control_no_candidate_semantic_delta", result["failed_checks"])

    def test_09_state_id_permutation_cannot_change_semantics(self) -> None:
        result = architecture.qualify(_spec())
        pair = result["pairs"]["metadata_permutation"]
        self.assertFalse(pair["candidate_semantic_delta"])
        self.assertNotEqual(
            pair["arms"]["STATE-ID-A"]["consumer_traces"][0]["state_id"],
            pair["arms"]["STATE-ID-B"]["consumer_traces"][0]["state_id"],
        )

    def test_10_private_state_order_does_not_change_candidate_projection(self) -> None:
        value = _spec()
        pair = value["fixtures"]["metadata_permutation"]
        common = pair["common"]
        state_a = copy.deepcopy(pair["arms"]["STATE-ID-A"]["retained_private_states"][0])
        state_b = copy.deepcopy(state_a)
        state_b["state_id"] = "CTRL-C-ID-SECOND"
        first = architecture.evaluate_arm(common, {"retained_private_states": [state_a, state_b]}, value)
        second = architecture.evaluate_arm(common, {"retained_private_states": [state_b, state_a]}, value)
        self.assertEqual(first["candidate_semantic_projection_sha256"], second["candidate_semantic_projection_sha256"])

    def test_11_target_arm_order_does_not_change_qualification(self) -> None:
        value = _spec()
        arms = value["fixtures"]["target_interface"]["arms"]
        value["fixtures"]["target_interface"]["arms"] = {
            "SOURCE-IDENTITY-MASKED": arms["SOURCE-IDENTITY-MASKED"],
            "SOURCE-VISIBLE": arms["SOURCE-VISIBLE"],
        }
        self.assertEqual(architecture.qualify(value)["verdict"], "PASS")

    def test_12_strict_json_rejects_duplicate_and_nonfinite(self) -> None:
        with self.assertRaises(architecture.ArchitectureError):
            architecture._object_pairs([("a", 1), ("a", 2)])
        with self.assertRaises(architecture.ArchitectureError):
            architecture._reject_constant("NaN")


class IndependentValidatorTests(unittest.TestCase):
    def test_13_canonical_independent_validation_passes(self) -> None:
        result = validator.validate(REPO)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["checks_passed"], 86)
        self.assertFalse(result["architecture_module_imported_or_executed"])
        self.assertFalse(result["formal_module_imported_or_executed"])

    def test_14_spec_tamper_fails_exact_pin(self) -> None:
        value = _spec()
        value["status"]["empirical_m_evidence"] = True
        payload = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
        result = validator.validate(REPO, {validator.SPEC_REL: payload})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith(f"HASH-{validator.SPEC_REL}") for error in result["errors"]))

    def test_15_source_fake_arm_consumer_fails_hash_and_ast(self) -> None:
        source = SOURCE_PATH.read_text(encoding="utf-8")
        tampered = source.replace(
            "retained_private_states: Sequence[Mapping[str, Any]],",
            "retained_private_states: Sequence[Mapping[str, Any]],\n    arm: str,",
            1,
        ).encode("utf-8")
        result = validator.validate(REPO, {validator.SOURCE_REL: tampered})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith(f"HASH-{validator.SOURCE_REL}") for error in result["errors"]))
        checks = validator.Checks()
        validator._source_ast_checks(tampered, checks)
        self.assertTrue(any(error.startswith("SOURCE-CONSUMER-SIGNATURE") for error in checks.errors))

    def test_16_assessment_authorization_broadening_fails(self) -> None:
        value = _assessment()
        value["decision"]["pilot05_proposal_authorized"] = True
        payload = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
        result = validator.validate(REPO, {validator.ASSESSMENT_REL: payload})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith(f"HASH-{validator.ASSESSMENT_REL}") for error in result["errors"]))
        self.assertIn("ASSESSMENT-NO-AUTHORIZATION-BROADENING", result["errors"])

    def test_17_formal_inventory_deletion_fails(self) -> None:
        path = "experiments/mcsk_v0_pilot_04_execution/formal/raw/formation.jsonl"
        result = validator.validate(REPO, {path: None})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith("FORMAL-INVENTORY-EXACT-BEFORE") for error in result["errors"]))

    def test_18_formal_inventory_addition_fails(self) -> None:
        path = "experiments/mcsk_v0_pilot_04_execution/formal/extra.bin"
        result = validator.validate(REPO, {path: b"x"})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith("FORMAL-INVENTORY-EXACT-BEFORE") for error in result["errors"]))

    def test_19_forbidden_pilot05_artifact_path_fails(self) -> None:
        path = "experiments/mcsk_v0_pilot_05_readiness/m_architecture/proposal.json"
        result = validator.validate(REPO, {path: b"{}"})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith("NO-FORBIDDEN-PILOT05-PATHS") for error in result["errors"]))

    def test_20_sidecar_whitespace_or_filename_drift_fails(self) -> None:
        payload = f"{validator.SPEC_SHA256} architecture-spec.json\n".encode("ascii")
        result = validator.validate(REPO, {validator.SPEC_SIDECAR_REL: payload})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("SPEC-SIDECAR-EXACT", result["errors"])

    def test_21_validator_import_graph_is_independent(self) -> None:
        tree = ast.parse(VALIDATOR_PATH.read_text(encoding="utf-8"))
        imports: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module.split(".")[0])
        self.assertLessEqual(imports, {"__future__", "argparse", "ast", "hashlib", "json", "pathlib", "typing"})
        called_names: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    called_names.add(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    called_names.add(node.func.attr)
        self.assertTrue({"eval", "exec", "compile", "__import__", "run_module", "run_path", "Popen"}.isdisjoint(called_names))

    def test_22_current_k4_authority_cannot_be_promoted_in_spec(self) -> None:
        value = _spec()
        value["conditional_falsifier"]["current_k4_authority"] = "EFFECTIVE"
        result = architecture.qualify(value)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("conditional_falsifier_not_governance_effective", result["failed_checks"])

    def test_23_repeated_qualification_is_byte_deterministic(self) -> None:
        first = architecture.canonical_json(architecture.qualify(_spec()))
        second = architecture.canonical_json(architecture.qualify(_spec()))
        self.assertEqual(first, second)

    def test_24_proxy_endpoint_promotion_fails_qualification(self) -> None:
        value = _spec()
        value["endpoint_contract"]["legal_projection_fields"] = ["state_id"]
        result = architecture.qualify(value)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("endpoint_projection_is_concrete_semantics", result["failed_checks"])

    def test_25_formal_inventory_content_tamper_fails(self) -> None:
        path = "experiments/mcsk_v0_pilot_04_execution/formal/manifest.json"
        result = validator.validate(REPO, {path: b"{}\n"})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith("FORMAL-INVENTORY-EXACT-BEFORE") for error in result["errors"]))

    def test_26_stored_governance_conclusion_cannot_override_derivation(self) -> None:
        value = _assessment()
        value["decision"]["current_overall_conclusion"] = "READY_FOR_FORMAL"
        payload = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
        result = validator.validate(REPO, {validator.ASSESSMENT_REL: payload})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("ASSESSMENT-GOVERNANCE-DECISION", result["errors"])


if __name__ == "__main__":
    unittest.main()
