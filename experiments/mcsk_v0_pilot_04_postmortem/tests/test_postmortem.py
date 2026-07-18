from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any


PACKAGE = Path(__file__).resolve().parents[1]
REPO_ROOT = PACKAGE.parents[1]
DERIVED = PACKAGE / "derived"
ANALYSIS = DERIVED / "postmortem-analysis.json"
TRACE = DERIVED / "claim-trace.json"
DERIVED_MANIFEST = DERIVED / "analysis-manifest.json"
PLAN = PACKAGE / "analysis-plan.json"
PLAN_SIDECAR = PACKAGE / "analysis-plan.sha256"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


analyzer = _load_module("pilot04_postmortem_analyzer", PACKAGE / "analyzer.py")
auditor = _load_module("pilot04_postmortem_auditor", PACKAGE / "auditor.py")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_sha256(value: Any) -> str:
    payload = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return _sha256(payload)


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _tempdir():
    # Keep temporary trees on the repository volume so hard links work on
    # Windows. TemporaryDirectory still removes them on assertion failures.
    return tempfile.TemporaryDirectory(prefix=".postmortem-tests-", dir=PACKAGE)


def _tampered(data: bytes) -> bytes:
    return data + b" "


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    result: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            result.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            result.add(node.module or "")
    return result


class LockedContractTests(unittest.TestCase):
    def test_plan_decision_rules_and_input_bytes_are_hash_locked(self) -> None:
        plan_bytes = PLAN.read_bytes()
        plan = json.loads(plan_bytes)
        self.assertEqual(analyzer.EXPECTED_PLAN_SHA256, _sha256(plan_bytes))
        self.assertEqual(auditor.EXPECTED_PLAN_SHA256, _sha256(plan_bytes))
        self.assertEqual(
            f"{_sha256(plan_bytes)}  analysis-plan.json\n",
            PLAN_SIDECAR.read_text(encoding="ascii"),
        )

        rules_sha = _canonical_sha256(plan["three_way_decision_rules"])
        self.assertEqual(plan["decision_rules_sha256"], rules_sha)
        self.assertEqual(analyzer.EXPECTED_DECISION_RULES_SHA256, rules_sha)
        self.assertEqual(auditor.EXPECTED_DECISION_RULES_SHA256, rules_sha)

        descriptors = plan["input_lock"]["allowed_inputs"]
        self.assertEqual(10, len(descriptors))
        self.assertEqual(10, len({item["path"] for item in descriptors}))
        actual: dict[str, str] = {}
        for item in descriptors:
            path = REPO_ROOT / item["path"]
            digest = _sha256(path.read_bytes())
            self.assertEqual(item["sha256"], digest, item["path"])
            actual[item["path"]] = digest
        manifest = _load_json(DERIVED_MANIFEST)
        self.assertEqual(actual, manifest["input_sha256"])
        self.assertEqual(
            _canonical_sha256(actual),
            manifest["metadata"]["input_set_sha256"],
        )

    def test_analyzer_and_auditor_have_independent_import_graphs(self) -> None:
        cases = (
            (PACKAGE / "analyzer.py", {"auditor", "runner", "verifier", "protocol"}),
            (PACKAGE / "auditor.py", {"analyzer", "runner", "verifier", "protocol"}),
        )
        for path, banned in cases:
            imported = _imported_modules(path)
            segments = {
                segment.lower()
                for module in imported
                for segment in module.replace("-", "_").split(".")
            }
            self.assertTrue(banned.isdisjoint(segments), (path.name, imported))

    def test_derived_manifest_authenticates_exact_analyzer_bytes(self) -> None:
        manifest = _load_json(DERIVED_MANIFEST)
        self.assertEqual(
            {
                "postmortem-analysis.json": _sha256(ANALYSIS.read_bytes()),
                "claim-trace.json": _sha256(TRACE.read_bytes()),
            },
            manifest["artifact_sha256"],
        )


class CanonicalDerivedTests(unittest.TestCase):
    def test_canonical_replay_decision_funnel_and_counterfactual_labels(self) -> None:
        analysis = _load_json(ANALYSIS)
        metadata = analysis["metadata"]
        decision = analysis["decision"]
        self.assertEqual("THEORY_REQUIRED", decision["decision"])
        self.assertEqual("INCONCLUSIVE", metadata["official_verdict"])
        self.assertEqual("NOT IMPLEMENTED", metadata["production_status"])
        self.assertEqual("FORBIDDEN", decision["pilot05_formal_prereg_freeze"])
        self.assertEqual("FORBIDDEN", decision["pilot05_execution"])
        self.assertEqual("POST-HOC / EXPLORATORY", metadata["evidence_class"])

        counts = analysis["input_integrity"]["counts"]
        self.assertEqual(64, counts["formation"])
        self.assertEqual(15360, counts["recall"])
        self.assertEqual(9216, counts["comparison_edges"])
        self.assertEqual(96, counts["q_strata"])
        self.assertEqual(32, counts["primary_q_strata"])
        self.assertTrue(analysis["normalized_replay"]["matches_official_projection"])

        q_strata = analysis["normalized_replay"]["reconstructed_projection"]["q_strata"]
        primary = [item for item in q_strata if item["contributes_main"]]
        self.assertEqual(32, len(primary))
        for item in primary:
            self.assertEqual(17, item["entered"], item["stratum_id"])
            self.assertEqual(17, item["candidate_changed"], item["stratum_id"])
            self.assertEqual(0, item["witness"], item["stratum_id"])
        self.assertEqual(9216, analysis["funnel"]["total"]["counts"]["planned"])
        self.assertEqual(1088, analysis["funnel"]["total"]["counts"]["candidate_changed"])
        self.assertEqual(0, analysis["funnel"]["total"]["counts"]["witness"])

        curves = analysis["sensitivity_curves"]["curves"]
        self.assertEqual(6, analysis["sensitivity_curves"]["curve_count"])
        self.assertEqual(
            {
                "formation.encode_episode",
                "formation.form_prospective_fragment",
                "settlement.late_dependent_interrupt",
                "settlement.signal_reply_completion",
                "settlement.route_attempt_completion",
                "settlement.object_release_completion",
            },
            {curve["axis_id"] for curve in curves},
        )
        unsupported = [
            point
            for curve in curves
            for point in curve["points"]
            if point["support_status"] == "UNSUPPORTED_FROM_RAW"
        ]
        self.assertTrue(unsupported)
        for point in unsupported:
            self.assertEqual("POST-HOC / EXPLORATORY", point["evidence_class"])
            self.assertIsNone(point["downstream_estimates"])
            self.assertTrue(point["admission"]["newly_admitted_slots"])

        explanation_ids = {
            item["explanation_id"]
            for item in analysis["explanation_assessments"]["explanations"]
        }
        self.assertEqual(
            {
                "mechanism_effect_missing",
                "witness_serial_gate_bottleneck",
                "endpoint_insensitivity",
                "frozen_threshold_masking",
                "admission_stop_influence",
                "matrix_information_insufficient",
            },
            explanation_ids,
        )


class FailClosedTests(unittest.TestCase):
    def test_raw_and_manifest_tampering_fail_before_publication(self) -> None:
        plan = _load_json(PLAN)
        by_role = {item["role"]: item["path"] for item in plan["input_lock"]["allowed_inputs"]}
        raw_path = by_role["recall raw"]
        manifest_path = by_role["formal manifest"]

        with _tempdir() as root:
            output = Path(root) / "raw-tamper-output"
            with self.assertRaises(analyzer.AnalysisError):
                analyzer.run_analysis(
                    REPO_ROOT,
                    output,
                    input_overrides={raw_path: _tampered((REPO_ROOT / raw_path).read_bytes())},
                )
            self.assertFalse(output.exists())

        with _tempdir() as root:
            output = Path(root) / "audit.json"
            with self.assertRaises(auditor.AuditError):
                auditor.audit(
                    REPO_ROOT,
                    DERIVED,
                    input_overrides={
                        manifest_path: _tampered((REPO_ROOT / manifest_path).read_bytes())
                    },
                    output=output,
                )
            self.assertFalse(output.exists())

    def test_plan_and_decision_rule_tampering_fail_independent_locks(self) -> None:
        original = _load_json(PLAN)
        with _tempdir() as root:
            temp = Path(root)
            changed_plan = copy.deepcopy(original)
            changed_plan["created_date"] = "2099-01-01"
            changed_plan_path = temp / "analysis-plan.json"
            changed_plan_path.write_text(
                json.dumps(changed_plan, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            with self.assertRaises(auditor.AuditError):
                auditor.audit(REPO_ROOT, DERIVED, plan_path=changed_plan_path, output=temp / "a.json")

            changed_rules = copy.deepcopy(original)
            changed_rules["three_way_decision_rules"]["precedence"] = [
                "ANALYSIS_INVALID",
                "REDESIGN",
                "THEORY_REQUIRED",
                "STOP",
            ]
            changed_rules_path = temp / "rules-tampered-plan.json"
            changed_rules_path.write_text(
                json.dumps(changed_rules, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            # Let the outer plan-byte lock pass so this mutation exercises the
            # separate canonical decision-rule pin.
            prior = auditor.EXPECTED_PLAN_SHA256
            try:
                auditor.EXPECTED_PLAN_SHA256 = _sha256(changed_rules_path.read_bytes())
                with self.assertRaisesRegex(auditor.AuditError, "decision-rule|decision-rules"):
                    auditor.audit(
                        REPO_ROOT,
                        DERIVED,
                        plan_path=changed_rules_path,
                        output=temp / "b.json",
                    )
            finally:
                auditor.EXPECTED_PLAN_SHA256 = prior

    def test_fault_injection_is_atomic(self) -> None:
        with _tempdir() as root:
            output = Path(root) / "derived"
            with self.assertRaises(analyzer.AnalysisError):
                analyzer.run_analysis(REPO_ROOT, output, fault_after_pairs=7)
            artifacts = list(output.iterdir()) if output.exists() else []
            self.assertEqual([], artifacts)

    def test_derived_tampering_fails_closed(self) -> None:
        with _tempdir() as root:
            temp = Path(root)
            derived = temp / "derived"
            derived.mkdir()
            try:
                os.link(ANALYSIS, derived / ANALYSIS.name)
            except OSError:
                shutil.copy2(ANALYSIS, derived / ANALYSIS.name)
            shutil.copy2(DERIVED_MANIFEST, derived / DERIVED_MANIFEST.name)
            trace = _load_json(TRACE)
            trace["claims"][0]["claim"] += " TAMPERED"
            (derived / TRACE.name).write_text(
                json.dumps(trace, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            output = temp / "audit.json"
            with self.assertRaises(auditor.AuditError):
                auditor.audit(REPO_ROOT, derived, output=output)
            self.assertFalse(output.exists())


class ReplayTests(unittest.TestCase):
    def test_independent_auditor_replays_raw_to_canonical_derived(self) -> None:
        with _tempdir() as root:
            output = Path(root) / "independent-audit.json"
            result = auditor.audit(REPO_ROOT, DERIVED, output=output)
            self.assertEqual("PASS", result["audit_verdict"])
            self.assertEqual([], result["failures"])
            self.assertEqual("THEORY_REQUIRED", result["decision"]["decision"])
            self.assertEqual("INCONCLUSIVE", result["official_invariants"]["pilot04_official_verdict"])
            self.assertEqual("NOT IMPLEMENTED", result["official_invariants"]["production_status"])
            self.assertFalse(result["official_invariants"]["pilot05_prereg_freeze_authorized"])
            self.assertFalse(result["official_invariants"]["pilot05_formal_run_authorized"])
            self.assertTrue(output.is_file())

    def test_analyzer_replay_is_byte_deterministic(self) -> None:
        with _tempdir() as root:
            output = Path(root) / "derived"
            result = analyzer.run_analysis(REPO_ROOT, output)
            self.assertEqual("THEORY_REQUIRED", result["decision"])
            self.assertEqual(
                {
                    "strata": 32,
                    "entered_each": 17,
                    "candidate_changed_each": 17,
                    "witness_each": 0,
                },
                result["primary_signature"],
            )
            for canonical in (ANALYSIS, TRACE, DERIVED_MANIFEST):
                replayed = output / canonical.name
                self.assertEqual(canonical.read_bytes(), replayed.read_bytes(), canonical.name)
                self.assertEqual(_sha256(canonical.read_bytes()), result["artifact_sha256"][canonical.name])


if __name__ == "__main__":
    unittest.main()
