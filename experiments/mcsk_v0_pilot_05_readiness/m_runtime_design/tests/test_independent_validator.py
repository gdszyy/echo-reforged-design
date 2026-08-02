from __future__ import annotations

import json
import hashlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PACKAGE_ROOT.parents[2]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

import independent_validator as validator  # noqa: E402


class IndependentValidatorAdversarialTests(unittest.TestCase):
    def _copy_validation_surface(self, destination: Path) -> None:
        lock = json.loads((REPO_ROOT / validator.LOCK_REL).read_text(encoding="utf-8"))
        paths = {
            validator.CONTRACT_REL,
            validator.POLICY_REL,
            validator.RUNTIME_REL,
            validator.EXAMPLE_REL,
            validator.EXAMPLE_REPLAY_REL,
            validator.README_REL,
            validator.LOCK_REL,
            validator.ASSESSMENT_REL,
            validator.NORM_REL,
            validator.INDEX_REL,
            validator.RUNTIME_INDEX_REL,
            *validator.PROTECTED_SHA256,
            *(entry["path"] for entry in lock["entries"]),
        }
        for relative in sorted(paths):
            source = REPO_ROOT / relative
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)

    def _with_copy(self) -> tuple[tempfile.TemporaryDirectory, Path]:
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name)
        self._copy_validation_surface(root)
        return temporary, root

    def _refresh_locked_digest(self, root: Path, relative: str) -> None:
        lock_path = root / validator.LOCK_REL
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        digest = hashlib.sha256((root / relative).read_bytes()).hexdigest()
        entry = next(item for item in lock["entries"] if item["path"] == relative)
        entry["sha256"] = digest
        lock_path.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def test_baseline_copy_passes_without_reference_execution(self) -> None:
        temporary, root = self._with_copy()
        with temporary:
            result = validator.validate(root)
        self.assertEqual(result["verdict"], "PASS")
        self.assertFalse(result["reference_imported_or_executed"])

    def test_contract_production_claim_is_rejected(self) -> None:
        temporary, root = self._with_copy()
        with temporary:
            path = root / validator.CONTRACT_REL
            value = json.loads(path.read_text(encoding="utf-8"))
            value["status"]["production_integration"] = "IMPLEMENTED"
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
            result = validator.validate(root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any("STATUS-PRODUCTION-NOT-IMPLEMENTED" in item for item in result["failed_checks"]))

    def test_consumer_policy_field_injection_is_rejected(self) -> None:
        temporary, root = self._with_copy()
        with temporary:
            path = root / validator.POLICY_REL
            value = json.loads(path.read_text(encoding="utf-8"))
            value["arm"] = "SOURCE-VISIBLE"
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
            result = validator.validate(root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any("POLICY-MINIMAL-EXACT-FIELDS" in item for item in result["failed_checks"]))

    def test_caller_expanded_policy_limits_are_rejected_even_with_fresh_lock(self) -> None:
        temporary, root = self._with_copy()
        with temporary:
            path = root / validator.POLICY_REL
            value = json.loads(path.read_text(encoding="utf-8"))
            for name in value["limits"]:
                value["limits"][name] = 10**12
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            self._refresh_locked_digest(root, validator.POLICY_REL)
            result = validator.validate(root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any("POLICY-FROZEN-EXACT-LIMITS" in item for item in result["failed_checks"]))

    def test_runtime_random_import_and_hash_drift_are_rejected(self) -> None:
        temporary, root = self._with_copy()
        with temporary:
            path = root / validator.RUNTIME_REL
            source = path.read_text(encoding="utf-8")
            path.write_text("import random\n" + source, encoding="utf-8")
            result = validator.validate(root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any("AST-NO-RANDOM-CLOCK-ENV-NETWORK" in item for item in result["failed_checks"]))
        self.assertTrue(any("LOCK-HASH" in item for item in result["failed_checks"]))

    def test_artifact_lock_digest_tamper_is_rejected(self) -> None:
        temporary, root = self._with_copy()
        with temporary:
            path = root / validator.LOCK_REL
            value = json.loads(path.read_text(encoding="utf-8"))
            value["entries"][0]["sha256"] = "0" * 64
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
            result = validator.validate(root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any("LOCK-HASH" in item for item in result["failed_checks"]))

    def test_protected_k4_byte_tamper_is_rejected(self) -> None:
        temporary, root = self._with_copy()
        with temporary:
            relative = "docs/theory/mcsk/k4-verification-counterfactuals.md"
            path = root / relative
            path.write_text(path.read_text(encoding="utf-8") + "\nTAMPER\n", encoding="utf-8")
            result = validator.validate(root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any(f"PROTECTED-HASH-{relative}" in item for item in result["failed_checks"]))

    def test_generated_index_omission_is_rejected(self) -> None:
        temporary, root = self._with_copy()
        with temporary:
            path = root / validator.RUNTIME_INDEX_REL
            text = path.read_text(encoding="utf-8").replace("join_source_memory_with_fixed_q", "missing_consumer")
            path.write_text(text, encoding="utf-8")
            result = validator.validate(root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any("INDEX-PUBLIC-FUNCTION-COVERAGE" in item for item in result["failed_checks"]))

    def test_candidate_validator_self_tamper_is_audited_from_candidate_tree(self) -> None:
        temporary, root = self._with_copy()
        with temporary:
            path = root / validator.VALIDATOR_REL
            source = path.read_text(encoding="utf-8").replace(
                "from __future__ import annotations\n",
                "from __future__ import annotations\nimport reference_runtime\n",
                1,
            )
            path.write_text(source, encoding="utf-8")
            self._refresh_locked_digest(root, validator.VALIDATOR_REL)
            result = validator.validate(root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(
            any("VALIDATOR-INDEPENDENT-NO-REFERENCE-IMPORT" in item for item in result["failed_checks"])
        )

    def test_unlocked_safe_named_package_file_is_rejected(self) -> None:
        temporary, root = self._with_copy()
        with temporary:
            extra = root / validator.PACKAGE_REL / "selector_adapter.py"
            extra.write_text("VALUE = 1\n", encoding="utf-8")
            result = validator.validate(root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any("LOCK-PACKAGE-INVENTORY-EXACT" in item for item in result["failed_checks"]))

    def test_forbidden_execution_surface_and_pycache_are_rejected(self) -> None:
        temporary, root = self._with_copy()
        with temporary:
            package = root / validator.PACKAGE_REL
            forbidden = package / "future-proposal" / "payload.json"
            forbidden.parent.mkdir(parents=True)
            forbidden.write_text("{}", encoding="utf-8")
            pycache = package / "__pycache__"
            pycache.mkdir()
            result = validator.validate(root)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertTrue(any("PACKAGE-NO-EXPERIMENT-EXECUTION-SURFACE" in item for item in result["failed_checks"]))
        self.assertTrue(any("PACKAGE-NO-PYCACHE" in item for item in result["failed_checks"]))


if __name__ == "__main__":
    unittest.main()
