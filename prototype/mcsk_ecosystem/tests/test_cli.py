from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
from types import ModuleType, SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.cli import (
    DEFAULT_SERVICE_FACTORY,
    _load_service,
    main,
    run_verification,
    verification_steps,
)


class VerificationInventoryTests(unittest.TestCase):
    def test_quick_profile_covers_core_and_both_game_ui_suites(self) -> None:
        steps = verification_steps("quick")
        self.assertEqual(
            [step.name for step in steps],
            [
                "ecosystem-unittest",
                "observer-v1-unittest",
                "fixed-scene-v1-unittest",
            ],
        )
        self.assertTrue(all(step.command[1] == "-B" for step in steps))
        self.assertTrue(all("unittest" in step.arguments for step in steps))

    def test_full_profile_covers_every_required_regression_surface(self) -> None:
        steps = verification_steps("full")
        names = {step.name for step in steps}
        required = {
            "ecosystem-unittest",
            "observer-v1-unittest",
            "fixed-scene-v1-unittest",
            "narrative-mvp-unittest",
            "narrative-mvp-pack-validation",
            "narrative-mvp-replay",
            "narrative-mvp-evaluation",
            "m-runtime-policy",
            "m-runtime-example",
            "m-runtime-unittest",
            "m-runtime-independent",
            "mcsk-v0-unittest",
            "pilot02-unittest",
            "pilot02-auditor-unittest",
            "pilot03-unittest",
            "pilot03-auditor-unittest",
            "pilot04-unittest",
            "pilot04-execution-unittest",
            "pilot04-postmortem-unittest",
            "pilot05-readiness-unittest",
            "pilot05-architecture-unittest",
            "pilot05-k4-amendment-unittest",
        }
        self.assertTrue(required.issubset(names), sorted(required - names))
        self.assertTrue(all(step.command[1] == "-B" for step in steps))
        replay = next(step for step in steps if step.name == "narrative-mvp-replay")
        self.assertIn("100", replay.arguments)
        mcsk_v0 = next(step for step in steps if step.name == "mcsk-v0-unittest")
        self.assertEqual(
            mcsk_v0.arguments[mcsk_v0.arguments.index("-t") + 1],
            "experiments/mcsk_v0",
        )
        readiness = next(step for step in steps if step.name == "pilot05-readiness-unittest")
        self.assertEqual(
            readiness.git_excludes,
            (
                ".cursor/",
                ".cursorrules",
                "AGENTS.md",
                "docs/README.md",
                "docs/systems/",
                "prototype/mcsk_ecosystem/",
                "prototype/mcsk_game_ui/",
                "scripts/",
            ),
        )

    def test_verification_runs_without_bytecode_and_reports_failure(self) -> None:
        calls: list[tuple[list[str], dict[str, object]]] = []

        def fake_runner(command: list[str], **kwargs: object) -> SimpleNamespace:
            calls.append((command, kwargs))
            return SimpleNamespace(returncode=3)

        output = io.StringIO()
        with redirect_stdout(output):
            returncode = run_verification("quick", runner=fake_runner)
        self.assertEqual(returncode, 1)
        self.assertEqual(len(calls), 3)
        self.assertTrue(all(call[0][1] == "-B" for call in calls))
        for _, kwargs in calls:
            environment = kwargs["env"]
            self.assertEqual(environment["PYTHONDONTWRITEBYTECODE"], "1")
            self.assertEqual(environment["PYTHONHASHSEED"], "0")
        self.assertIn("overall=FAIL", output.getvalue())


class ServiceFactoryTests(unittest.TestCase):
    def test_default_factory_contract_is_stable(self) -> None:
        self.assertEqual(DEFAULT_SERVICE_FACTORY, "mcsk_ecosystem.service:create_service")

    def test_factory_is_loaded_only_when_requested(self) -> None:
        module = ModuleType("test_cli_service_factory")
        sentinel = object()
        module.create = lambda: sentinel  # type: ignore[attr-defined]
        with patch.dict(sys.modules, {module.__name__: module}):
            self.assertIs(_load_service(f"{module.__name__}:create"), sentinel)


class ExperimentCommandTests(unittest.TestCase):
    def _write_index(
        self,
        root: Path,
        verdict: str = "PASS",
        *,
        variants: dict[str, list[str]] | None = None,
    ) -> dict[Path, SimpleNamespace]:
        root.mkdir(parents=True, exist_ok=True)
        archives: dict[Path, SimpleNamespace] = {}
        results: list[dict[str, object]] = []
        variants = {} if variants is None else variants
        version = "mcsk-ecosystem-civilization-v2"
        for number in range(1, 16):
            experiment_id = f"E{number:02d}"
            manifest_hash = sha256_json({"manifest": experiment_id})
            ledger_hash = sha256_json({"ledger": experiment_id})
            tick = 80 + number
            event_count = 900 + number
            variant_index: dict[str, dict[str, object]] = {}
            for variant_name in variants.get(experiment_id, []):
                variant_manifest_hash = sha256_json(
                    {"manifest": experiment_id, "variant": variant_name}
                )
                variant_ledger_hash = sha256_json(
                    {"ledger": experiment_id, "variant": variant_name}
                )
                variant_state_hash = sha256_json(
                    {"state": experiment_id, "variant": variant_name}
                )
                variant_entry = {
                    "path": f"variants/{variant_name}",
                    "manifest_hash": variant_manifest_hash,
                    "journal_digest": variant_ledger_hash,
                    "state_hash": variant_state_hash,
                    "tick": tick - 1,
                    "event_count": event_count - 1,
                }
                variant_index[variant_name] = variant_entry
                variant_path = (root / experiment_id / "variants" / variant_name).resolve()
                variant_path.mkdir(parents=True, exist_ok=True)
                archives[variant_path] = SimpleNamespace(
                    manifest={
                        "experiment_id": f"{experiment_id}:{variant_name}",
                        "version": version,
                        "manifest_hash": variant_manifest_hash,
                        "ledger_hash": variant_ledger_hash,
                        "checkpoint": {"state_hash": variant_state_hash},
                        "tick_range": {"first": 0, "last": tick - 1},
                        "event_count": event_count - 1,
                    },
                    metrics={},
                    evidence={
                        "experiment_id": experiment_id,
                        "variant": variant_name,
                        "journal_digest": variant_ledger_hash,
                        "state_hash": variant_state_hash,
                    },
                )
            results.append(
                {
                    "experiment_id": experiment_id,
                    "verdict": verdict,
                    "path": experiment_id,
                    "manifest_hash": manifest_hash,
                    "verified_manifest_hash": manifest_hash,
                    "journal_digest": ledger_hash,
                    "tick": tick,
                    "event_count": event_count,
                    "variants": variant_index,
                }
            )
            archives[(root / experiment_id).resolve()] = SimpleNamespace(
                manifest={
                    "experiment_id": experiment_id,
                    "version": version,
                    "manifest_hash": manifest_hash,
                    "ledger_hash": ledger_hash,
                    "tick_range": {"first": 0, "last": tick},
                    "event_count": event_count,
                },
                metrics={"verdict": verdict},
                evidence={"verdict": verdict, "variants": variant_index},
            )
        body = {
            "schema_version": "mcsk-ecosystem-experiment-index-v1",
            "version": version,
            "verdict": verdict,
            "experiment_count": len(results),
            "results": results,
        }
        index = {**body, "index_hash": sha256_json(body)}
        (root / "index.json").write_text(
            json.dumps(index, ensure_ascii=False),
            encoding="utf-8",
        )
        return archives

    @staticmethod
    def _archive_factory(archives: dict[Path, SimpleNamespace]):
        def factory(path: str | Path) -> SimpleNamespace:
            resolved = Path(path).resolve()
            loaded = archives[resolved]
            return SimpleNamespace(load=lambda: loaded)

        return factory

    def test_status_and_index_are_read_only_index_operations(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archives = self._write_index(root)
            status_output = io.StringIO()
            with patch(
                "mcsk_ecosystem.storage.RunArchive",
                side_effect=self._archive_factory(archives),
            ):
                with redirect_stdout(status_output):
                    status_code = main(["experiments", "status", "--output", str(root)])
            self.assertEqual(status_code, 0)
            self.assertIn("E01", status_output.getvalue())
            self.assertIn("E15", status_output.getvalue())
            self.assertIn("PASS", status_output.getvalue())

            index_output = io.StringIO()
            with redirect_stdout(index_output):
                index_code = main(["experiments", "--index", "--output", str(root)])
            self.assertEqual(index_code, 0)
            self.assertEqual(json.loads(index_output.getvalue())["verdict"], "PASS")

    def test_status_rejects_an_index_without_a_verified_archive(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._write_index(root)
            errors = io.StringIO()
            with redirect_stderr(errors):
                returncode = main(["experiments", "status", "--output", str(root)])
            self.assertEqual(returncode, 2)
            self.assertIn("archive verification failed", errors.getvalue())

    def test_status_requires_the_exact_e01_through_e15_suite(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._write_index(root)
            index_path = root / "index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["results"] = index["results"][:-1]
            index["experiment_count"] = len(index["results"])
            body = {key: value for key, value in index.items() if key != "index_hash"}
            index["index_hash"] = sha256_json(body)
            index_path.write_text(json.dumps(index), encoding="utf-8")
            errors = io.StringIO()
            with redirect_stderr(errors):
                returncode = main(["experiments", "status", "--output", str(root)])
            self.assertEqual(returncode, 2)
            self.assertIn("exactly E01-E15", errors.getvalue())

    def test_status_verifies_variant_archive_and_primary_variant_commitments(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archives = self._write_index(root, variants={"E10": ["matched-control"]})
            with patch(
                "mcsk_ecosystem.storage.RunArchive",
                side_effect=self._archive_factory(archives),
            ):
                self.assertEqual(
                    main(["experiments", "status", "--output", str(root)]),
                    0,
                )

            primary = archives[(root / "E10").resolve()]
            primary.evidence["variants"]["matched-control"]["event_count"] += 1
            errors = io.StringIO()
            with patch(
                "mcsk_ecosystem.storage.RunArchive",
                side_effect=self._archive_factory(archives),
            ):
                with redirect_stderr(errors):
                    returncode = main(["experiments", "status", "--output", str(root)])
            self.assertEqual(returncode, 2)
            self.assertIn("index variants disagree", errors.getvalue())

    def test_status_rejects_an_undeclared_variant_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archives = self._write_index(root, variants={"E10": ["matched-control"]})
            (root / "E10" / "variants" / "stale-control").mkdir()
            errors = io.StringIO()
            with patch(
                "mcsk_ecosystem.storage.RunArchive",
                side_effect=self._archive_factory(archives),
            ):
                with redirect_stderr(errors):
                    returncode = main(["experiments", "status", "--output", str(root)])
            self.assertEqual(returncode, 2)
            self.assertIn("variant directories disagree", errors.getvalue())

    def test_status_crosschecks_variant_facts_against_the_verified_archive(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archives = self._write_index(root, variants={"E10": ["matched-control"]})
            index_path = root / "index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            row = next(item for item in index["results"] if item["experiment_id"] == "E10")
            row["variants"]["matched-control"]["event_count"] += 1
            body = {key: value for key, value in index.items() if key != "index_hash"}
            index["index_hash"] = sha256_json(body)
            index_path.write_text(json.dumps(index), encoding="utf-8")
            archives[(root / "E10").resolve()].evidence["variants"]["matched-control"][
                "event_count"
            ] += 1

            errors = io.StringIO()
            with patch(
                "mcsk_ecosystem.storage.RunArchive",
                side_effect=self._archive_factory(archives),
            ):
                with redirect_stderr(errors):
                    returncode = main(["experiments", "status", "--output", str(root)])
            self.assertEqual(returncode, 2)
            self.assertIn("event_count does not match", errors.getvalue())

    def test_missing_index_is_a_concise_cli_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            errors = io.StringIO()
            with redirect_stderr(errors):
                returncode = main(["experiments", "status", "--output", temporary])
            self.assertEqual(returncode, 2)
            self.assertIn("run `experiments --all` first", errors.getvalue())

    def test_malformed_index_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "index.json").write_text(
                '{"verdict":"PASS","results":[],"results":[]}',
                encoding="utf-8",
            )
            errors = io.StringIO()
            with redirect_stderr(errors):
                returncode = main(["experiments", "status", "--output", temporary])
            self.assertEqual(returncode, 2)
            self.assertIn("duplicate JSON key", errors.getvalue())

    def test_index_hash_is_required_and_verified(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._write_index(root)
            index_path = root / "index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            index["results"][0]["tick"] += 1
            index_path.write_text(json.dumps(index), encoding="utf-8")
            errors = io.StringIO()
            with redirect_stderr(errors):
                returncode = main(["experiments", "status", "--output", str(root)])
            self.assertEqual(returncode, 2)
            self.assertIn("commitment mismatch", errors.getvalue())

    def test_generated_index_persists_its_self_commitment(self) -> None:
        from mcsk_ecosystem.experiments import _write_index

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            returned = _write_index(root, [])
            persisted = json.loads((root / "index.json").read_text(encoding="utf-8"))
            body = {key: value for key, value in persisted.items() if key != "index_hash"}
            self.assertEqual(persisted, returned)
            self.assertEqual(persisted["index_hash"], sha256_json(body))

    def test_selected_experiments_delegate_to_existing_runner(self) -> None:
        observed: dict[str, object] = {}

        def fake_run(output_root: Path, selected: list[str] | None, *, progress):
            observed["output_root"] = output_root
            observed["selected"] = selected
            progress("E02 PASS")
            return {"verdict": "PASS", "results": []}

        with tempfile.TemporaryDirectory() as temporary:
            output = io.StringIO()
            with patch("mcsk_ecosystem.experiments.run_experiments", fake_run):
                with redirect_stdout(output):
                    returncode = main(["experiments", "e02", "--output", temporary])
        self.assertEqual(returncode, 0)
        self.assertEqual(observed["selected"], ["E02"])
        self.assertEqual(observed["output_root"], Path(temporary).resolve())
        self.assertIn("E02 PASS", output.getvalue())

    def test_all_and_ids_fail_closed_instead_of_choosing_silently(self) -> None:
        errors = io.StringIO()
        with redirect_stderr(errors):
            returncode = main(["experiments", "E01", "--all"])
        self.assertEqual(returncode, 2)
        self.assertIn("cannot be combined", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
