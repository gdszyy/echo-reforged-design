from __future__ import annotations

import ast
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path
from typing import Any


PACKAGE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PACKAGE_DIR))

import validator  # noqa: E402


def _read_json(relative: str) -> dict[str, Any]:
    return json.loads((REPO_ROOT / relative).read_text(encoding="utf-8"))


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _sidecar(digest: str, name: str) -> bytes:
    return f"{digest}  {name}\n".encode("ascii")


def _relock_contract(contract: dict[str, Any]) -> dict[str, bytes]:
    digest_bindings = {
        "source_registry_canonical_sha256": "source_registry",
        "field_semantics_canonical_sha256": "field_semantics",
        "claim_contracts_canonical_sha256": "claim_contracts",
        "alternative_explanations_canonical_sha256": "alternative_explanation_assessments",
        "readiness_evaluation_canonical_sha256": "readiness_evaluation",
        "owner_options_canonical_sha256": "owner_decision_options",
    }
    for digest_key, value_key in digest_bindings.items():
        contract["integrity"][digest_key] = validator.canonical_sha256(contract[value_key])
    contract_bytes = _json_bytes(contract)
    digest = hashlib.sha256(contract_bytes).hexdigest()
    return {
        validator.CONTRACT_REL: contract_bytes,
        validator.CONTRACT_SIDECAR_REL: _sidecar(digest, "measurement-contract.json"),
    }


def _relock_plan_and_contract(
    plan: dict[str, Any], contract: dict[str, Any]
) -> dict[str, bytes]:
    plan_bytes = _json_bytes(plan)
    plan_digest = hashlib.sha256(plan_bytes).hexdigest()
    contract["definition_plan_binding"]["exact_bytes_sha256"] = plan_digest
    contract["definition_plan_binding"][
        "readiness_algorithm_canonical_sha256"
    ] = validator.canonical_sha256(plan["readiness_algorithm"])
    overrides = {
        validator.PLAN_REL: plan_bytes,
        validator.PLAN_SIDECAR_REL: _sidecar(plan_digest, "definition-plan.json"),
    }
    overrides.update(_relock_contract(contract))
    return overrides


class ReadinessPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.plan = _read_json(validator.PLAN_REL)
        cls.contract = _read_json(validator.CONTRACT_REL)

    def assert_validation_fails(self, result: dict[str, Any], check_prefix: str) -> None:
        self.assertEqual("FAIL", result["verdict"], result)
        self.assertTrue(
            any(error.startswith(check_prefix) for error in result.get("errors", [])),
            result,
        )

    def test_01_canonical_package_passes_independent_validation(self) -> None:
        result = validator.validate(REPO_ROOT)
        self.assertEqual("PASS", result["verdict"], result)
        self.assertEqual([], result["errors"])
        self.assertFalse(result["formal_runner_executed_by_validator"])
        self.assertEqual(
            "OWNER_THEORY_DECISION_REQUIRED",
            result["summary"]["derived_conclusion"],
        )

    def test_02_relocked_non_rule_plan_tamper_still_fails_exact_pin(self) -> None:
        plan = copy.deepcopy(self.plan)
        contract = copy.deepcopy(self.contract)
        plan["created_on"] = "2099-01-01"
        result = validator.validate(
            REPO_ROOT, overrides=_relock_plan_and_contract(plan, contract)
        )
        self.assert_validation_fails(result, "PLAN-PINNED-EXACT-BYTES")

    def test_03_relocked_readiness_rule_tamper_still_fails_rule_pin(self) -> None:
        plan = copy.deepcopy(self.plan)
        contract = copy.deepcopy(self.contract)
        plan["readiness_algorithm"]["decision_order"][0][
            "conclusion"
        ] = "READY_FOR_PILOT05_DESIGN"
        result = validator.validate(
            REPO_ROOT, overrides=_relock_plan_and_contract(plan, contract)
        )
        self.assert_validation_fails(result, "PLAN-READINESS-RULE-PIN")

    def test_04_relocked_protected_source_tamper_still_fails_source_pin(self) -> None:
        contract = copy.deepcopy(self.contract)
        source_path = "docs/theory/mcsk/k1-causal-kernel.md"
        source_bytes = (REPO_ROOT / source_path).read_bytes() + b"\n"
        for source in contract["source_registry"]:
            if source["path"] == source_path:
                source["sha256"] = hashlib.sha256(source_bytes).hexdigest()
                break
        overrides = _relock_contract(contract)
        overrides[source_path] = source_bytes
        result = validator.validate(REPO_ROOT, overrides=overrides)
        self.assert_validation_fails(result, "SOURCE-CONTRACT-PIN")
        self.assert_validation_fails(result, "SOURCE-ACTUAL-PIN")

    def test_05_relocked_claim_source_mapping_cannot_swap_q_for_m(self) -> None:
        contract = copy.deepcopy(self.contract)
        reference = contract["claim_contracts"]["Q"]["source_paragraphs"][0]
        reference["section"] = "5.4.1 CF-14M"
        reference["anchor"] = "`CF-14M` 来源记忆贡献"
        result = validator.validate(REPO_ROOT, overrides=_relock_contract(contract))
        self.assert_validation_fails(result, "CONTRACT-PINNED-EXACT-BYTES")
        self.assert_validation_fails(result, "CLAIM-SOURCE-MAPPING")

    def test_06_fake_parent_kinds_behavior_consumer_cannot_upgrade_metadata(self) -> None:
        contract = copy.deepcopy(self.contract)
        semantics = contract["field_semantics"]["parent_kinds"]
        semantics["behavioral_classification"] = "CAUSAL_STATE_CONSUMED"
        semantics["behavior_consumers"] = ["runner.py::simulate_recall fake consumer"]
        semantics["selection_consumed"] = True
        result = validator.validate(REPO_ROOT, overrides=_relock_contract(contract))
        self.assert_validation_fails(result, "PARENT-BEHAVIORAL-CLASSIFICATION")
        self.assert_validation_fails(result, "PARENT-NO-BEHAVIOR-CONSUMERS")

    def test_07_claim_consumer_trace_cannot_be_removed_or_rewritten(self) -> None:
        contract = copy.deepcopy(self.contract)
        contract["claim_contracts"]["Q"]["consumers"] = [
            "runner.py::simulate_recall parent_kinds drives selection"
        ]
        result = validator.validate(REPO_ROOT, overrides=_relock_contract(contract))
        self.assert_validation_fails(result, "CONTRACT-PINNED-EXACT-BYTES")
        self.assert_validation_fails(result, "CLAIM-CONSUMER-MAPPING")

    def test_08_q_m_p_cannot_be_deleted_or_merged(self) -> None:
        contract = copy.deepcopy(self.contract)
        del contract["claim_contracts"]["M"]
        result = validator.validate(REPO_ROOT, overrides=_relock_contract(contract))
        self.assert_validation_fails(result, "CLAIM-EXACT-Q-M-P")
        self.assert_validation_fails(result, "READINESS-ACTIVE-TARGETS")

    def test_09_coordinated_parent_only_proxy_promotion_still_fails(self) -> None:
        contract = copy.deepcopy(self.contract)
        for endpoint in contract["claim_contracts"]["Q"]["current_endpoints"]:
            if endpoint["id"] == "P04-CANDIDATE-SET-CHANGED-PARENT-ONLY":
                endpoint["evidence_status"] = "CURRENT_READINESS_EVIDENCE"
                break
        contract["claim_contracts"]["Q"]["legal_endpoints"].append(
            "P04-CANDIDATE-SET-CHANGED-PARENT-ONLY"
        )
        result = validator.validate(REPO_ROOT, overrides=_relock_contract(contract))
        self.assert_validation_fails(result, "CONTRACT-PINNED-EXACT-BYTES")
        self.assert_validation_fails(result, "Q-PARENT-ONLY-ENDPOINT-IS-PROXY")
        self.assert_validation_fails(result, "Q-PARENT-ONLY-ENDPOINT-NOT-LEGAL")

    def test_10_stored_conclusion_cannot_override_independent_derivation(self) -> None:
        contract = copy.deepcopy(self.contract)
        contract["readiness_evaluation"]["conclusion"] = "READY_FOR_PILOT05_DESIGN"
        result = validator.validate(REPO_ROOT, overrides=_relock_contract(contract))
        self.assert_validation_fails(result, "READINESS-INDEPENDENT-DECISION")
        self.assert_validation_fails(result, "READINESS-EXACTLY-ONE-CONCLUSION")

    def test_11_ready_authorization_cannot_be_broadened_after_relock(self) -> None:
        contract = copy.deepcopy(self.contract)
        contract["authorization_boundary"][
            "ready_would_authorize_only"
        ] = "Pilot05 preregistration freeze and formal execution"
        result = validator.validate(REPO_ROOT, overrides=_relock_contract(contract))
        self.assert_validation_fails(result, "CONTRACT-PINNED-EXACT-BYTES")
        self.assert_validation_fails(result, "AUTHORIZATION-EXACT-BOUNDARY")

    def test_12_readiness_algorithm_exercises_all_three_branches(self) -> None:
        self.assertEqual(
            "OWNER_THEORY_DECISION_REQUIRED",
            validator.derive_readiness(
                ["Q", "M", "P"],
                None,
                valid_endpoint=True,
                unique_dimension=True,
                explicit_falsifier=True,
            ),
        )
        self.assertEqual(
            "NO_VALID_MEASUREMENT",
            validator.derive_readiness(
                ["M"],
                "M",
                valid_endpoint=False,
                unique_dimension=True,
                explicit_falsifier=True,
            ),
        )
        self.assertEqual(
            "NO_VALID_MEASUREMENT",
            validator.derive_readiness(
                ["M"],
                "M",
                valid_endpoint=True,
                unique_dimension=False,
                explicit_falsifier=True,
            ),
        )
        self.assertEqual(
            "READY_FOR_PILOT05_DESIGN",
            validator.derive_readiness(
                ["M"],
                "M",
                valid_endpoint=True,
                unique_dimension=True,
                explicit_falsifier=True,
            ),
        )
        self.assertEqual(
            "NO_VALID_MEASUREMENT",
            validator.derive_readiness(
                ["M"],
                None,
                valid_endpoint=True,
                unique_dimension=True,
                explicit_falsifier=True,
            ),
        )

    def test_13_ready_tuple_cannot_drop_required_boolean_keys(self) -> None:
        contract = copy.deepcopy(self.contract)
        contract["readiness_evaluation"]["ready_tuple"] = {}
        result = validator.validate(REPO_ROOT, overrides=_relock_contract(contract))
        self.assert_validation_fails(result, "CONTRACT-PINNED-EXACT-BYTES")
        self.assert_validation_fails(result, "READINESS-TUPLE-EXACT-BOOLEAN-SCHEMA")
        self.assert_validation_fails(result, "READINESS-NOT-READY-TUPLE")

    def test_14_validator_import_graph_and_subprocess_are_independent(self) -> None:
        source = (PACKAGE_DIR / "validator.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported_modules: set[str] = set()
        imported_names: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules.update(alias.name for alias in node.names)
                imported_names.update(alias.asname or alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_modules.add(node.module)
                imported_names.update(alias.asname or alias.name for alias in node.names)
        self.assertEqual(
            {
                "__future__",
                "argparse",
                "ast",
                "collections",
                "hashlib",
                "io",
                "json",
                "pathlib",
                "subprocess",
                "sys",
                "typing",
            },
            imported_modules,
        )
        forbidden = {"runner", "verifier", "protocol", "analyzer", "auditor"}
        self.assertFalse(
            ({part for name in imported_modules for part in name.split(".")} | imported_names)
            & forbidden,
            (imported_modules, imported_names),
        )
        dynamic_calls = {
            node.func.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in {"__import__", "compile", "eval", "exec"}
        }
        self.assertEqual(set(), dynamic_calls)
        self.assertFalse(imported_modules & {"importlib", "runpy"})
        subprocess_calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "subprocess"
        ]
        self.assertEqual(1, len(subprocess_calls))
        self.assertEqual("run", subprocess_calls[0].func.attr)
        self.assertEqual(
            ["git", "status", "--porcelain=v1", "--untracked-files=all"],
            ast.literal_eval(subprocess_calls[0].args[0]),
        )

    def test_15_strict_json_rejects_duplicate_keys_and_nonfinite_values(self) -> None:
        with self.assertRaises(validator.ValidationFailure):
            validator.load_json_bytes(b'{"x": 1, "x": 2}', "duplicate")
        with self.assertRaises(validator.ValidationFailure):
            validator.load_json_bytes(b'{"x": NaN}', "nonfinite")


if __name__ == "__main__":
    unittest.main()
