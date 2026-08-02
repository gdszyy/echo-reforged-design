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

import m_target_validator as validator  # noqa: E402


def _read_json(relative: str) -> dict[str, Any]:
    return json.loads((REPO_ROOT / relative).read_text(encoding="utf-8"))


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _sidecar(data: bytes, name: str) -> bytes:
    return f"{hashlib.sha256(data).hexdigest()}  {name}\n".encode("ascii")


def _relock_json(relative: str, sidecar_relative: str, value: Any) -> dict[str, bytes]:
    data = _json_bytes(value)
    return {
        relative: data,
        sidecar_relative: _sidecar(data, Path(relative).name),
    }


class MTargetReadinessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.decision = _read_json(validator.DECISION_REL)
        cls.assessment = _read_json(validator.ASSESSMENT_REL)

    def assert_failed(self, result: dict[str, Any], prefix: str) -> None:
        self.assertEqual("FAIL", result["verdict"], result)
        self.assertTrue(
            any(error.startswith(prefix) for error in result.get("errors", [])),
            result,
        )

    def test_01_canonical_selected_m_assessment_passes(self) -> None:
        result = validator.validate(REPO_ROOT)
        self.assertEqual("PASS", result["verdict"], result)
        self.assertEqual([], result["errors"])
        self.assertEqual("M", result["summary"]["selected_target"])
        self.assertEqual("NO_VALID_MEASUREMENT", result["summary"]["derived_conclusion"])
        self.assertFalse(result["formal_runner_executed"])

    def test_02_relocked_owner_target_substitution_fails(self) -> None:
        decision = copy.deepcopy(self.decision)
        decision["selection"]["authoritative_unique_target"] = "Q"
        overrides = _relock_json(
            validator.DECISION_REL,
            validator.DECISION_SIDECAR_REL,
            decision,
        )
        result = validator.validate(REPO_ROOT, overrides=overrides)
        self.assert_failed(result, "SOURCE-EXACT-PIN")
        self.assert_failed(result, "OWNER-SELECTS-M")

    def test_03_relocked_owner_authorization_broadening_fails(self) -> None:
        decision = copy.deepcopy(self.decision)
        decision["authorization"]["now_authorized"].append("Pilot05 proposal")
        overrides = _relock_json(
            validator.DECISION_REL,
            validator.DECISION_SIDECAR_REL,
            decision,
        )
        result = validator.validate(REPO_ROOT, overrides=overrides)
        self.assert_failed(result, "SOURCE-EXACT-PIN")
        self.assert_failed(result, "OWNER-AUTHORIZES-ASSESSMENT-ONLY")

    def test_04_runner_memory_consumer_tamper_fails_source_and_ast_pins(self) -> None:
        source = (REPO_ROOT / validator.RUNNER_REL).read_text(encoding="utf-8")
        needle = "    if not entered:\n        return [], {}\n"
        replacement = "    source_identity = None\n    if not entered:\n        return [], {}\n"
        self.assertIn(needle, source)
        tampered = source.replace(needle, replacement, 1).encode("utf-8")
        result = validator.validate(
            REPO_ROOT,
            overrides={validator.RUNNER_REL: tampered},
        )
        self.assert_failed(result, "SOURCE-EXACT-PIN")
        self.assert_failed(result, "CANDIDATE-NO-T0-MEMORY-READ")

    def test_05_relocked_future_endpoint_promotion_fails(self) -> None:
        assessment = copy.deepcopy(self.assessment)
        for endpoint in assessment["current_endpoint_audit"]:
            if endpoint["endpoint_id"] == "M-FIXED-Q-CONSUMER-DELTA-FUTURE":
                endpoint["current_status"] = "CURRENT_READINESS_EVIDENCE"
                endpoint["consumer_chain_complete"] = True
                endpoint["legal_for_m_effect"] = True
                break
        overrides = _relock_json(
            validator.ASSESSMENT_REL,
            validator.ASSESSMENT_SIDECAR_REL,
            assessment,
        )
        result = validator.validate(REPO_ROOT, overrides=overrides)
        self.assert_failed(result, "SOURCE-EXACT-PIN")
        self.assert_failed(result, "ASSESSMENT-ENDPOINT-RESULTS")

    def test_06_relocked_conclusion_and_proposal_promotion_fail(self) -> None:
        assessment = copy.deepcopy(self.assessment)
        assessment["decision"]["conclusion"] = "READY_FOR_PILOT05_DESIGN"
        assessment["decision"]["proposal_authorized"] = True
        assessment["decision"]["proposal_created"] = True
        overrides = _relock_json(
            validator.ASSESSMENT_REL,
            validator.ASSESSMENT_SIDECAR_REL,
            assessment,
        )
        result = validator.validate(REPO_ROOT, overrides=overrides)
        self.assert_failed(result, "ASSESSMENT-CONCLUSION-MATCH")
        self.assert_failed(result, "ASSESSMENT-NO-PROPOSAL-AUTH")
        self.assert_failed(result, "ASSESSMENT-NO-PROPOSAL-CREATED")

    def test_07_relocked_ready_tuple_cannot_hide_missing_endpoint(self) -> None:
        assessment = copy.deepcopy(self.assessment)
        assessment["ready_tuple"] = {
            key: True for key in validator.EXPECTED_READY_TUPLE
        }
        overrides = _relock_json(
            validator.ASSESSMENT_REL,
            validator.ASSESSMENT_SIDECAR_REL,
            assessment,
        )
        result = validator.validate(REPO_ROOT, overrides=overrides)
        self.assert_failed(result, "SOURCE-EXACT-PIN")
        self.assert_failed(result, "ASSESSMENT-READY-TUPLE")

    def test_08_derivation_covers_owner_no_valid_and_ready_branches(self) -> None:
        self.assertEqual(
            "OWNER_THEORY_DECISION_REQUIRED",
            validator.derive_m_readiness(
                selected_target=None,
                authoritative=False,
                valid_endpoint=True,
                consumer_linked_dimension=True,
                operational_falsifier=True,
                executable_alternative_contrasts=True,
            ),
        )
        self.assertEqual(
            "NO_VALID_MEASUREMENT",
            validator.derive_m_readiness(
                selected_target="M",
                authoritative=True,
                valid_endpoint=False,
                consumer_linked_dimension=True,
                operational_falsifier=True,
                executable_alternative_contrasts=True,
            ),
        )
        self.assertEqual(
            "NO_VALID_MEASUREMENT",
            validator.derive_m_readiness(
                selected_target="M",
                authoritative=True,
                valid_endpoint=True,
                consumer_linked_dimension=False,
                operational_falsifier=True,
                executable_alternative_contrasts=True,
            ),
        )
        self.assertEqual(
            "READY_FOR_PILOT05_DESIGN",
            validator.derive_m_readiness(
                selected_target="M",
                authoritative=True,
                valid_endpoint=True,
                consumer_linked_dimension=True,
                operational_falsifier=True,
                executable_alternative_contrasts=True,
            ),
        )

    def test_09_validator_import_and_subprocess_graph_is_independent(self) -> None:
        source = (PACKAGE_DIR / "m_target_validator.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        modules: set[str] = set()
        imported_names: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name for alias in node.names)
                imported_names.update(alias.asname or alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module)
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
            modules,
        )
        imported_parts = {part for module in modules for part in module.split(".")}
        self.assertFalse((imported_parts | imported_names) & validator.FORBIDDEN_IMPORT_PARTS)
        dynamic = {
            node.func.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in {"__import__", "compile", "eval", "exec"}
        }
        self.assertEqual(set(), dynamic)
        subprocess_calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "subprocess"
        ]
        self.assertEqual(1, len(subprocess_calls))
        self.assertEqual(
            ["git", "status", "--porcelain=v1", "--untracked-files=all"],
            ast.literal_eval(subprocess_calls[0].args[0]),
        )

    def test_10_strict_json_rejects_duplicate_and_nonfinite(self) -> None:
        with self.assertRaises(validator.ValidationFailure):
            validator.load_json_bytes(b'{"x": 1, "x": 2}', "duplicate")
        with self.assertRaises(validator.ValidationFailure):
            validator.load_json_bytes(b'{"x": NaN}', "nonfinite")


if __name__ == "__main__":
    unittest.main()
