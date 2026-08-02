from __future__ import annotations

import ast
import copy
import importlib.util
import json
from pathlib import Path
import unittest


PACKAGE = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[5]
RULE_PATH = PACKAGE / "m-scoped-falsifier-rule.json"
CLASSIFIER_PATH = PACKAGE / "classifier.py"
VALIDATOR_PATH = PACKAGE / "independent_validator.py"
OWNER_PATH = PACKAGE / "owner-authorization.json"
ASSESSMENT_PATH = PACKAGE / "amendment-assessment.json"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


classifier = _load_module("pilot05_m_k4_classifier", CLASSIFIER_PATH)
validator = _load_module("pilot05_m_k4_independent_validator", VALIDATOR_PATH)


def _rule() -> dict:
    return json.loads(RULE_PATH.read_text(encoding="utf-8"))


def _base_evidence(delta: bool = False) -> dict:
    rule = _rule()
    endpoint = rule["authorized_endpoint_contract"]["endpoint_ids"][0]
    return {
        "amendment_id": rule["amendment_id"],
        "target": "M",
        "pilot_scope": "FUTURE_PILOT05_ONLY",
        "evidence_class": "FUTURE_PILOT05_M_EMPIRICAL_FROZEN_BATCH",
        "integrity_gates": {
            gate_id: "PASS" for gate_id in rule["gate_contract"]["integrity_gate_ids"]
        },
        "support_gates": {
            gate_id: "PASS" for gate_id in rule["gate_contract"]["support_gate_ids"]
        },
        "predeclared_unit_ids": ["UNIT-01", "UNIT-02"],
        "predeclared_endpoint_ids": [endpoint],
        "units": [
            {
                "unit_id": "UNIT-01",
                "eligible": True,
                "consumer_active": True,
                "endpoint_observations": {
                    endpoint: {
                        "left_projection_sha256": "a" * 64,
                        "right_projection_sha256": "b" * 64 if delta else "a" * 64,
                    }
                },
            },
            {
                "unit_id": "UNIT-02",
                "eligible": True,
                "consumer_active": True,
                "endpoint_observations": {
                    endpoint: {
                        "left_projection_sha256": "c" * 64,
                        "right_projection_sha256": "c" * 64,
                    }
                },
            },
        ],
    }


class ClassifierTruthTests(unittest.TestCase):
    def test_01_all_zero_complete_support_is_scoped_falsifier(self) -> None:
        result = classifier.classify(_base_evidence(), _rule())
        self.assertEqual(result["verdict"], "M_FALSIFIED_WITHIN_SUPPORT")
        self.assertEqual((result["evaluated_units"], result["evaluated_endpoints"]), (2, 2))
        self.assertFalse(result["global_m_claim"])

    def test_02_any_projection_delta_is_not_falsified(self) -> None:
        result = classifier.classify(_base_evidence(delta=True), _rule())
        self.assertEqual(result["verdict"], "M_NOT_FALSIFIED_WITHIN_SUPPORT")
        self.assertEqual(result["reason_codes"], ["AT_LEAST_ONE_PREDECLARED_ENDPOINT_DELTA"])

    def test_03_each_support_gate_not_proved_is_inconclusive_even_with_delta(self) -> None:
        for gate_id in _rule()["gate_contract"]["support_gate_ids"]:
            with self.subTest(gate_id=gate_id):
                evidence = _base_evidence(delta=True)
                evidence["support_gates"][gate_id] = "NOT_PROVED"
                result = classifier.classify(evidence, _rule())
                self.assertEqual(result["verdict"], "INCONCLUSIVE")
                self.assertIn(f"NOT_PROVED:{gate_id}", result["reason_codes"])
                self.assertEqual(result["evaluated_endpoints"], 0)

    def test_04_each_integrity_not_proved_is_inconclusive(self) -> None:
        for gate_id in _rule()["gate_contract"]["integrity_gate_ids"]:
            with self.subTest(gate_id=gate_id):
                evidence = _base_evidence()
                evidence["integrity_gates"][gate_id] = "NOT_PROVED"
                self.assertEqual(classifier.classify(evidence, _rule())["verdict"], "INCONCLUSIVE")

    def test_05_each_explicit_integrity_breach_is_invalid(self) -> None:
        for gate_id in _rule()["gate_contract"]["integrity_gate_ids"]:
            with self.subTest(gate_id=gate_id):
                evidence = _base_evidence()
                evidence["integrity_gates"][gate_id] = "BREACH"
                result = classifier.classify(evidence, _rule())
                self.assertEqual(result["verdict"], "INVALID")
                self.assertIn(f"INTEGRITY_BREACH:{gate_id}", result["reason_codes"])

    def test_06_breach_precedes_unproved_support(self) -> None:
        evidence = _base_evidence()
        evidence["integrity_gates"][next(iter(evidence["integrity_gates"]))] = "BREACH"
        evidence["support_gates"][next(iter(evidence["support_gates"]))] = "NOT_PROVED"
        self.assertEqual(classifier.classify(evidence, _rule())["verdict"], "INVALID")

    def test_07_synthetic_fixture_is_out_of_scope(self) -> None:
        evidence = _base_evidence()
        evidence["evidence_class"] = "SYNTHETIC_INTERFACE_QUALIFICATION_ONLY_NOT_EMPIRICAL_M_EVIDENCE"
        result = classifier.classify(evidence, _rule())
        self.assertEqual(result["verdict"], "INVALID")
        self.assertIn("EVIDENCE_CLASS_NOT_ELIGIBLE", result["reason_codes"])

    def test_08_pilot04_is_out_of_scope(self) -> None:
        evidence = _base_evidence()
        evidence["pilot_scope"] = "HISTORICAL_PILOT04"
        self.assertEqual(classifier.classify(evidence, _rule())["verdict"], "INVALID")

    def test_09_q_and_p_are_out_of_scope(self) -> None:
        for target in ("Q", "P"):
            with self.subTest(target=target):
                evidence = _base_evidence()
                evidence["target"] = target
                self.assertEqual(classifier.classify(evidence, _rule())["verdict"], "INVALID")

    def test_10_wrong_amendment_identity_is_invalid(self) -> None:
        evidence = _base_evidence()
        evidence["amendment_id"] = "K4-M-POSTHOC-OTHER"
        self.assertEqual(classifier.classify(evidence, _rule())["verdict"], "INVALID")


class ClassifierIntegrityTests(unittest.TestCase):
    def test_11_empty_support_cannot_falsify(self) -> None:
        evidence = _base_evidence()
        evidence["predeclared_unit_ids"] = []
        evidence["units"] = []
        result = classifier.classify(evidence, _rule())
        self.assertEqual(result["verdict"], "INVALID")
        self.assertIn("ALL_PASS_WITH_EMPTY_PREDECLARED_SUPPORT", result["reason_codes"])

    def test_12_duplicate_predeclared_unit_id_is_schema_error(self) -> None:
        evidence = _base_evidence()
        evidence["predeclared_unit_ids"] = ["UNIT-01", "UNIT-01"]
        with self.assertRaises(classifier.ClassificationError):
            classifier.classify(evidence, _rule())

    def test_13_missing_or_extra_unit_contradicts_all_pass(self) -> None:
        missing = _base_evidence()
        missing["units"].pop()
        self.assertEqual(classifier.classify(missing, _rule())["verdict"], "INVALID")
        extra = _base_evidence()
        extra["units"].append(copy.deepcopy(extra["units"][0]))
        extra["units"][-1]["unit_id"] = "UNIT-03"
        self.assertEqual(classifier.classify(extra, _rule())["verdict"], "INVALID")

    def test_14_later_or_proxy_endpoint_is_invalid(self) -> None:
        evidence = _base_evidence()
        evidence["predeclared_endpoint_ids"] = ["SELECTION-OR-LINEAGE-PROXY"]
        result = classifier.classify(evidence, _rule())
        self.assertEqual(result["verdict"], "INVALID")
        self.assertIn("ENDPOINT_OUTSIDE_AUTHORIZED_CONTRACT", result["reason_codes"])

    def test_15_caller_supplied_boolean_delta_is_rejected(self) -> None:
        evidence = _base_evidence()
        endpoint = evidence["predeclared_endpoint_ids"][0]
        unit = evidence["units"][0]
        unit.pop("endpoint_observations")
        unit["endpoint_deltas"] = {endpoint: True}
        result = classifier.classify(evidence, _rule())
        self.assertEqual(result["verdict"], "INVALID")
        self.assertIn("ALL_PASS_UNIT_SCHEMA_CONTRADICTION", result["reason_codes"])

    def test_16_malformed_or_uppercase_projection_hash_is_schema_error(self) -> None:
        endpoint = _base_evidence()["predeclared_endpoint_ids"][0]
        for invalid in ("short", "A" * 64, "g" * 64):
            with self.subTest(invalid=invalid[:8]):
                evidence = _base_evidence()
                evidence["units"][0]["endpoint_observations"][endpoint]["left_projection_sha256"] = invalid
                with self.assertRaises(classifier.ClassificationError):
                    classifier.classify(evidence, _rule())

    def test_17_observation_schema_extra_field_is_invalid(self) -> None:
        evidence = _base_evidence()
        endpoint = evidence["predeclared_endpoint_ids"][0]
        evidence["units"][0]["endpoint_observations"][endpoint]["claimed_delta"] = True
        self.assertEqual(classifier.classify(evidence, _rule())["verdict"], "INVALID")

    def test_18_ineligible_or_inactive_all_pass_unit_is_invalid(self) -> None:
        for field in ("eligible", "consumer_active"):
            with self.subTest(field=field):
                evidence = _base_evidence()
                evidence["units"][0][field] = False
                self.assertEqual(classifier.classify(evidence, _rule())["verdict"], "INVALID")

    def test_19_unit_order_does_not_change_verdict(self) -> None:
        evidence = _base_evidence(delta=True)
        first = classifier.classify(evidence, _rule())
        evidence["units"].reverse()
        second = classifier.classify(evidence, _rule())
        self.assertEqual(first, second)

    def test_20_gate_inventory_or_status_drift_is_schema_error(self) -> None:
        missing = _base_evidence()
        missing["support_gates"].pop(next(iter(missing["support_gates"])))
        with self.assertRaises(classifier.ClassificationError):
            classifier.classify(missing, _rule())
        illegal = _base_evidence()
        illegal["support_gates"][next(iter(illegal["support_gates"]))] = "BREACH"
        with self.assertRaises(classifier.ClassificationError):
            classifier.classify(illegal, _rule())

    def test_21_ineffective_rule_cannot_classify(self) -> None:
        rule = _rule()
        rule["status"] = "PROPOSED_ONLY"
        with self.assertRaises(classifier.ClassificationError):
            classifier.classify(_base_evidence(), rule)

    def test_22_repeated_classification_is_deterministic(self) -> None:
        evidence = _base_evidence(delta=True)
        first = json.dumps(classifier.classify(evidence, _rule()), sort_keys=True, separators=(",", ":"))
        second = json.dumps(classifier.classify(evidence, _rule()), sort_keys=True, separators=(",", ":"))
        self.assertEqual(first, second)

    def test_23_caller_cannot_delete_rule_gates_and_falsify(self) -> None:
        rule = _rule()
        rule["gate_contract"]["support_gate_ids"] = []
        evidence = _base_evidence()
        evidence["support_gates"] = {}
        with self.assertRaisesRegex(classifier.ClassificationError, "rule support gate inventory drift"):
            classifier.classify(evidence, rule)

    def test_24_caller_cannot_replace_authorized_endpoint(self) -> None:
        rule = _rule()
        original = rule["authorized_endpoint_contract"]["endpoint_ids"][0]
        proxy = "POSTHOC-LATER-BEHAVIOR-PROXY"
        rule["authorized_endpoint_contract"]["endpoint_ids"] = [proxy]
        evidence = _base_evidence()
        evidence["predeclared_endpoint_ids"] = [proxy]
        for unit in evidence["units"]:
            unit["endpoint_observations"] = {proxy: unit["endpoint_observations"].pop(original)}
        with self.assertRaisesRegex(classifier.ClassificationError, "rule authorized endpoint drift"):
            classifier.classify(evidence, rule)

    def test_25_caller_cannot_rebind_owner_base_or_scope(self) -> None:
        mutations = (
            ("authority", "owner_authorization_sha256", "0" * 64, "Owner authority"),
            ("base_contract", "sha256", "0" * 64, "r7 base"),
            ("scope", "eligible_evidence_class", "SYNTHETIC", "scope drift"),
        )
        for section, key, value, message in mutations:
            with self.subTest(section=section, key=key):
                rule = _rule()
                rule[section][key] = value
                with self.assertRaisesRegex(classifier.ClassificationError, message):
                    classifier.classify(_base_evidence(), rule)


class IndependentValidatorTests(unittest.TestCase):
    def test_23_canonical_independent_validation_passes(self) -> None:
        result = validator.validate(REPO)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["checks_passed"], 117)
        self.assertFalse(result["classifier_imported_or_executed"])
        self.assertFalse(result["formal_module_imported_or_executed"])

    def test_24_rule_tamper_fails_exact_pin(self) -> None:
        rule = _rule()
        rule["scope"]["primary_target"] = "Q"
        payload = json.dumps(rule, ensure_ascii=False).encode("utf-8")
        result = validator.validate(REPO, {validator.RULE_REL: payload})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith(f"HASH-{validator.RULE_REL}") for error in result["errors"]))
        self.assertIn("RULE-M-P05-SCOPE", result["errors"])

    def test_25_owner_authorization_broadening_fails(self) -> None:
        owner = json.loads(OWNER_PATH.read_text(encoding="utf-8"))
        owner["invariants"]["pilot05_proposal_authorized"] = True
        payload = json.dumps(owner, ensure_ascii=False).encode("utf-8")
        result = validator.validate(REPO, {validator.OWNER_REL: payload})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith(f"HASH-{validator.OWNER_REL}") for error in result["errors"]))

    def test_26_assessment_fake_empirical_verdict_fails(self) -> None:
        assessment = json.loads(ASSESSMENT_PATH.read_text(encoding="utf-8"))
        assessment["current_state"]["current_empirical_m_verdict"] = "M_FALSIFIED_WITHIN_SUPPORT"
        payload = json.dumps(assessment, ensure_ascii=False).encode("utf-8")
        result = validator.validate(REPO, {validator.ASSESSMENT_REL: payload})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("ASSESSMENT-NO-EMPIRICAL-VERDICT", result["errors"])

    def test_27_classifier_fake_boolean_or_constant_result_fails_hash_and_ast(self) -> None:
        source = CLASSIFIER_PATH.read_text(encoding="utf-8")
        tampered = source.replace("left != right", "False", 1).encode("utf-8")
        result = validator.validate(REPO, {validator.CLASSIFIER_REL: tampered})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith(f"HASH-{validator.CLASSIFIER_REL}") for error in result["errors"]))
        self.assertIn("CLASSIFIER-DERIVES-HASH-INEQUALITY", result["errors"])

    def test_28_base_k4_tamper_fails_history_pin(self) -> None:
        path = "docs/theory/mcsk/k4-verification-counterfactuals.md"
        payload = (REPO / path).read_bytes() + b"\n"
        result = validator.validate(REPO, {path: payload})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith(f"HASH-{path}") for error in result["errors"]))

    def test_29_pilot04_formal_inventory_deletion_fails(self) -> None:
        path = "experiments/mcsk_v0_pilot_04_execution/formal/raw/formation.jsonl"
        result = validator.validate(REPO, {path: None})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(error.startswith("FORMAL-INVENTORY-EXACT-BEFORE") for error in result["errors"]))

    def test_30_locked_manifest_drift_fails(self) -> None:
        payload = (PACKAGE / "locked-hashes.sha256").read_bytes() + b"\n"
        result = validator.validate(REPO, {validator.MANIFEST_REL: payload})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("LOCKED-MANIFEST-EXACT", result["errors"])

    def test_31_duplicate_json_key_fails_strict_parser(self) -> None:
        payload = b'{"schema_version":"x","schema_version":"y"}'
        result = validator.validate(REPO, {validator.OWNER_REL: payload})
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any("duplicate JSON key" in error for error in result["errors"]))

    def test_32_validator_import_graph_is_independent(self) -> None:
        tree = ast.parse(VALIDATOR_PATH.read_text(encoding="utf-8"))
        imports: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module.split(".")[0])
        self.assertLessEqual(imports, {"__future__", "argparse", "ast", "hashlib", "json", "pathlib", "typing"})
        self.assertNotIn("classifier", imports)
        self.assertNotIn("architecture", imports)


if __name__ == "__main__":
    unittest.main()
