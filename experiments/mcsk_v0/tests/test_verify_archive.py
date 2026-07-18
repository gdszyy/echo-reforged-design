from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).parents[1] / "tools" / "verify_archive.py"
SPEC = importlib.util.spec_from_file_location("mcsk_verify_archive", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
verify_archive = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = verify_archive
SPEC.loader.exec_module(verify_archive)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


class ArchiveFixture:
    def __init__(self, root: Path):
        self.root = root
        self.experiment = root / "experiments/mcsk_v0"
        self.frozen = self.experiment / "frozen"
        self.manifest = self.frozen / "manifest.json"
        self.protected_manifest = self.frozen / "protected-paths.sha256"
        self.report = root / "docs/theory/mcsk/runs/v0-dh-pilot-01.md"
        self.raw_log = self.experiment / "raw/run-001.json"
        self.note = self.frozen / "note.txt"
        self.protected_file = root / "protected/evidence.txt"

    def build(self) -> None:
        self._build_theory_files()
        self._build_protected_files()
        self._build_archive_files()

    def _build_theory_files(self) -> None:
        substantive = {
            "docs/theory/minimum-complete-society-kernel.md": "# MCSK\n",
            "docs/theory/mcsk/k0-owner-decisions-evidence.md": "# K0\n",
            "docs/theory/mcsk/k1-causal-kernel.md": "# K1\n",
            "docs/theory/mcsk/k2-social-reproduction.md": "# K2\n",
            "docs/theory/mcsk/k3-mining-town-slice.md": "# K3\n",
        }
        ids = [f"NEG-TEST-{index:02d}" for index in range(1, 42)]
        ledger_rows = "\n".join(
            f"| {failure_id} | fixture | contract | fail | revise | rerun | kept |"
            for failure_id in ids
        )
        k4 = (
            "# K4\n\n"
            "## 10. 永久失败台账\n\n"
            "| 反例 ID | 失败/反例 | 最早失效契约 | 失败判定 | 必要修订 | 受影响重跑 | 当前状态 |\n"
            "|---|---|---|---|---|---|---|\n"
            f"{ledger_rows}\n\n"
            "## 11. 最早上游定位与重跑范围\n"
        )
        substantive["docs/theory/mcsk/k4-verification-counterfactuals.md"] = k4
        for relative, text in substantive.items():
            _write_text(self.root / relative, text)

        rows = []
        links = {
            "docs/theory/minimum-complete-society-kernel.md": "../minimum-complete-society-kernel.md",
            "docs/theory/mcsk/k0-owner-decisions-evidence.md": "./k0-owner-decisions-evidence.md",
            "docs/theory/mcsk/k1-causal-kernel.md": "./k1-causal-kernel.md",
            "docs/theory/mcsk/k2-social-reproduction.md": "./k2-social-reproduction.md",
            "docs/theory/mcsk/k3-mining-town-slice.md": "./k3-mining-town-slice.md",
            "docs/theory/mcsk/k4-verification-counterfactuals.md": "./k4-verification-counterfactuals.md",
        }
        for relative, link in links.items():
            path = self.root / relative
            rows.append(
                f"| [`{path.name}`]({link}) | `{verify_archive.sha256_file(path)}` | S |"
            )
        k5 = (
            "# K5\n\n"
            "| v0.9.6/r7 实质文件 | 当前 SHA-256 | 主标签 |\n"
            "|---|---|---|\n"
            + "\n".join(rows)
            + "\n\n## 2. Outcome\n"
        )
        _write_text(self.root / "docs/theory/mcsk/k5-owner-review-audit.md", k5)

    def _build_protected_files(self) -> None:
        _write_text(self.protected_file, "protected evidence\n")
        relative = "protected/evidence.txt"
        row = f"{verify_archive.sha256_file(self.protected_file)}  {relative}"
        _write_text(self.protected_manifest, row + "\n")
        aggregate = _sha256(row.encode("utf-8"))
        baseline = {
            "protected_roots": ["protected/**"],
            "protected_file_count": 1,
            "protected_manifest_aggregate_sha256": aggregate,
        }
        _write_text(
            self.frozen / "environment-baseline.json",
            json.dumps(baseline, ensure_ascii=False, indent=2) + "\n",
        )

    def _build_archive_files(self) -> None:
        _write_text(self.note, "frozen note\n")
        record = {
            "run_id": "run-001",
            "status": "ENTERED",
            "trajectory_hash": _sha256(b"trajectory"),
            "hard_account": {"water": 1},
            "anchors": ["T0"],
            "events": [],
            "candidates": [],
            "attempts": [],
            "settlements": [],
            "verdict": "PASS",
        }
        _write_text(
            self.raw_log,
            json.dumps(record, ensure_ascii=False, indent=2) + "\n",
        )
        protected_row = self.protected_manifest.read_text(encoding="utf-8").rstrip("\n")
        manifest = {
            "schema_version": 1,
            "experiment_root": "experiments/mcsk_v0",
            "protected_roots": ["protected/**"],
            "protected_file_count": 1,
            "protected_manifest_aggregate_sha256": _sha256(
                protected_row.encode("utf-8")
            ),
            "raw_log_dir": "raw",
            "expected_logs": [
                {"run_id": "run-001", "log_path": "raw/run-001.json"}
            ],
            "frozen_file_hashes": {
                "experiments/mcsk_v0/frozen/note.txt": verify_archive.sha256_file(
                    self.note
                )
            },
        }
        _write_text(
            self.manifest,
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        )
        _write_text(self.report, "# Result\n\n[manifest](../../../../experiments/mcsk_v0/frozen/manifest.json)\n")

    def verify(self):
        return verify_archive.verify_archive(
            manifest_path=self.manifest,
            protected_manifest_path=self.protected_manifest,
            report_path=self.report,
            repo_root=self.root,
        )


class VerifyArchiveTests(unittest.TestCase):
    def make_fixture(self) -> tuple[tempfile.TemporaryDirectory[str], ArchiveFixture]:
        temporary = tempfile.TemporaryDirectory()
        fixture = ArchiveFixture(Path(temporary.name))
        fixture.build()
        return temporary, fixture

    def test_complete_fixture_passes_all_checks_and_cli(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)

        result = fixture.verify()
        self.assertTrue(result.ok, "\n".join(result.errors))
        self.assertEqual(result.checks["r7_hashes"]["matches"], 6)
        self.assertEqual(result.checks["k4_failure_ledger"]["row_count"], 41)
        self.assertEqual(result.checks["raw_logs"]["entered_count"], 1)

        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            exit_code = verify_archive.main(
                [
                    "--manifest",
                    str(fixture.manifest),
                    "--protected-manifest",
                    str(fixture.protected_manifest),
                    "--report",
                    str(fixture.report),
                    "--repo-root",
                    str(fixture.root),
                ]
            )
        self.assertEqual(exit_code, 0, stderr.getvalue())
        self.assertIn("PASS verify_archive", stdout.getvalue())

    def test_formal_archive_cannot_pass_without_e5_acceptance_artifacts(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        manifest = json.loads(fixture.manifest.read_text(encoding="utf-8"))
        manifest["batch_id"] = "DH-PILOT-01-v1"
        _write_text(fixture.manifest, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

        result = fixture.verify()
        self.assertFalse(result.ok)
        self.assertTrue(
            any("required E5 acceptance artifact missing" in error for error in result.errors),
            "\n".join(result.errors),
        )

    def test_canonical_formal_manifest_cannot_evade_e5_by_tampering_batch_id(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        canonical = fixture.frozen / "dh-pilot-01-v1.json"
        fixture.manifest.replace(canonical)
        fixture.manifest = canonical
        manifest = json.loads(canonical.read_text(encoding="utf-8"))
        manifest["batch_id"] = "renamed-to-evade-formal-validation"
        _write_text(canonical, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

        result = fixture.verify()
        self.assertFalse(result.ok)
        joined = "\n".join(result.errors)
        self.assertIn("formal_manifest_contract", joined)
        self.assertIn("required E5 acceptance artifact missing", joined)

    def test_surviving_e5_transaction_marker_fails_even_with_all_targets(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        results = fixture.experiment / "results"
        for name in (
            "codex-acceptance.json",
            "candidate-ledger.json",
            "hard-account-summary.json",
        ):
            _write_text(results / name, "{}\n")
        _write_text(
            results / ".e5-acceptance.transaction.json",
            json.dumps(
                {
                    "schema_version": 1,
                    "transaction": "E5-acceptance-artifacts-v1",
                    "state": "PREPARED",
                },
                indent=2,
            )
            + "\n",
        )

        result = fixture.verify()
        self.assertFalse(result.ok)
        self.assertIn(
            "incomplete or uncertain E5 acceptance transaction marker exists",
            "\n".join(result.errors),
        )

    def test_protected_change_and_entered_schema_failure_are_both_reported(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        _write_text(fixture.protected_file, "changed\n")
        record = json.loads(fixture.raw_log.read_text(encoding="utf-8"))
        del record["settlements"]
        _write_text(fixture.raw_log, json.dumps(record, indent=2) + "\n")

        result = fixture.verify()
        self.assertFalse(result.ok)
        joined = "\n".join(result.errors)
        self.assertIn("protected hash mismatch", joined)
        self.assertIn("settlements", joined)

    def test_text_checks_report_bom_invalid_json_broken_link_and_conflict(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        bom_file = fixture.experiment / "bom.txt"
        bom_file.write_bytes(verify_archive.UTF8_BOM + b"text\n")
        _write_text(fixture.experiment / "invalid.json", "{not-json}\n")
        _write_text(
            fixture.experiment / "broken.md",
            "[missing](missing.json)\n<<<<<<< ours\n=======\n>>>>>>> theirs\n",
        )

        result = fixture.verify()
        self.assertFalse(result.ok)
        joined = "\n".join(result.errors)
        self.assertIn("UTF-8 BOM is forbidden", joined)
        self.assertIn("invalid JSON", joined)
        self.assertIn("broken local Markdown link", joined)
        self.assertIn("conflict marker", joined)

    def test_strict_json_rejects_duplicate_keys_and_nonstandard_constants(self) -> None:
        with self.assertRaises(verify_archive.VerificationError) as duplicate:
            verify_archive.parse_strict_json('{"run_id":"a","run_id":"b"}')
        self.assertIn("duplicate object key", str(duplicate.exception))

        with self.assertRaises(verify_archive.VerificationError) as nonstandard:
            verify_archive.parse_strict_json('{"value":NaN}')
        self.assertIn("non-standard JSON constant", str(nonstandard.exception))

    def test_protected_baseline_and_manifest_must_agree(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        manifest = json.loads(fixture.manifest.read_text(encoding="utf-8"))
        manifest["protected_roots"] = []
        _write_text(fixture.manifest, json.dumps(manifest, indent=2) + "\n")

        result = fixture.verify()
        self.assertFalse(result.ok)
        self.assertIn(
            "conflicting protected_roots declarations", "\n".join(result.errors)
        )

    def test_noncanonical_not_entered_is_rejected_for_formal_log(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        formal_path = fixture.experiment / "raw/DH-PILOT-01-F/run-001.json"
        formal_path.parent.mkdir(parents=True, exist_ok=True)
        fixture.raw_log.replace(formal_path)
        manifest = json.loads(fixture.manifest.read_text(encoding="utf-8"))
        manifest["expected_logs"][0]["log_path"] = "raw/DH-PILOT-01-F/run-001.json"
        _write_text(fixture.manifest, json.dumps(manifest, indent=2) + "\n")
        _write_text(
            formal_path,
            '{"run_id":"run-001","status":"not_entered"}\n',
        )

        result = fixture.verify()
        self.assertFalse(result.ok)
        self.assertIn("invalid formal raw-log status", "\n".join(result.errors))

    def test_markdown_footnote_and_balanced_parentheses_are_not_false_failures(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        _write_text(fixture.experiment / "name(with).json", "{}\n")
        _write_text(
            fixture.experiment / "links.md",
            "[valid](name(with).json)\n\n[^1]: explanatory prose, not a path\n",
        )

        result = fixture.verify()
        self.assertTrue(result.ok, "\n".join(result.errors))

    def test_raw_cardinality_and_frozen_hash_mismatch_fail(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        _write_text(fixture.experiment / "raw/extra.json", '{"run_id":"extra","status":"NOT_ENTERED"}\n')
        _write_text(fixture.note, "mutated note\n")

        result = fixture.verify()
        self.assertFalse(result.ok)
        joined = "\n".join(result.errors)
        self.assertIn("raw-log cardinality mismatch", joined)
        self.assertIn("unexpected raw log", joined)
        self.assertIn("frozen hash mismatch", joined)

    def test_duplicate_k4_id_is_rejected(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        k4 = fixture.root / "docs/theory/mcsk/k4-verification-counterfactuals.md"
        text = k4.read_text(encoding="utf-8")
        text = text.replace("NEG-TEST-41", "NEG-TEST-40")
        _write_text(k4, text)

        with self.assertRaises(verify_archive.VerificationError) as context:
            verify_archive.verify_k4_failure_ledger(fixture.root)
        self.assertIn("unique-ID count", str(context.exception))
        self.assertIn("duplicate IDs", str(context.exception))

    def test_not_entered_log_needs_only_identity_and_status(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        _write_text(
            fixture.raw_log,
            '{"run_id":"run-001","status":"NOT_ENTERED"}\n',
        )

        result = fixture.verify()
        self.assertTrue(result.ok, "\n".join(result.errors))
        self.assertEqual(result.checks["raw_logs"]["not_entered_count"], 1)

    def test_frozen_mcsk_log_counts_are_enforced_when_declared(self) -> None:
        temporary, fixture = self.make_fixture()
        self.addCleanup(temporary.cleanup)
        manifest = json.loads(fixture.manifest.read_text(encoding="utf-8"))
        manifest["expected_log_counts"] = {"total": 408}
        _write_text(fixture.manifest, json.dumps(manifest, indent=2) + "\n")

        result = fixture.verify()
        self.assertFalse(result.ok)
        joined = "\n".join(result.errors)
        self.assertIn("expected_log_counts.total must be 409", joined)
        self.assertIn("expected_logs has 1 entries", joined)


if __name__ == "__main__":
    unittest.main()
