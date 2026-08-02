from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from mcsk_ecosystem.analysis import compute_metrics  # noqa: E402
from mcsk_ecosystem.canonical import (  # noqa: E402
    canonical_json_bytes,
    sha256_bytes,
    strict_json_load,
)
from mcsk_ecosystem.engine import EcosystemEngine  # noqa: E402
from mcsk_ecosystem.experiments import (  # noqa: E402
    Check,
    Experiment,
    _canonical_metric_document,
    _report,
    experiment_e09,
    finalize_experiment,
)
from mcsk_ecosystem.model import default_config  # noqa: E402
from mcsk_ecosystem.storage import ARCHIVE_PATHS  # noqa: E402


def _tree_bytes(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(
            root.rglob("*"),
            key=lambda item: item.relative_to(root).as_posix(),
        )
        if path.is_file()
    }


def _small_experiment(ticks: int) -> Experiment:
    config = default_config(seed=73, actor_count=2)
    engine = EcosystemEngine.create(config)
    engine.advance(ticks)
    return Experiment(
        experiment_id="semantic-metric-fixture",
        title="Canonical semantic metric fixture",
        hypothesis="A real semantic change remains committed by canonical metrics.",
        variables={"fixture": "semantic-delta"},
        primary=engine,
        checks=[Check("fixture-completed", True, "the fixture run completed")],
        audit_actor_ids=sorted(engine.state["actors"])[:2],
        audit_macro=False,
        audit_narrative=False,
    )


class ExperimentCanonicalDeterminismTests(unittest.TestCase):
    def test_e09_consecutive_runs_and_clock_perturbation_are_canonical(self) -> None:
        with patch.object(
            time,
            "perf_counter",
            side_effect=AssertionError("E09 must not read wall-clock time"),
        ):
            experiment = experiment_e09()

        repeat = experiment.variants["same-seed-long-repeat"]
        self.assertEqual(
            experiment.primary.journal.canonical_bytes(),
            repeat.journal.canonical_bytes(),
        )
        self.assertEqual(experiment.primary.snapshots, repeat.snapshots)

        # Even compatibility callers that attach local timing data cannot
        # accidentally commit it to canonical metrics or reports.
        first = replace(
            experiment,
            performance={
                "primary_wall_seconds": 1.0,
                "repeat_wall_seconds": 2.0,
                "primary_events_per_second": 3.0,
            },
        )
        second = replace(
            experiment,
            performance={
                "primary_wall_seconds": 9001.0,
                "repeat_wall_seconds": 9002.0,
                "primary_events_per_second": 0.001,
            },
        )
        checks = [item.to_dict() for item in experiment.checks]
        observations = compute_metrics(
            experiment.primary.journal,
            experiment.primary.state,
        )
        first_metrics = _canonical_metric_document(
            first,
            verdict="PASS",
            checks=checks,
            observations=observations,
        )
        second_metrics = _canonical_metric_document(
            second,
            verdict="PASS",
            checks=checks,
            observations=observations,
        )
        report_arguments = {
            "verdict": "PASS",
            "checks": checks,
            "audit": {"verdict": "PASS"},
            "metrics": observations,
            "story": {"text": ""},
            "cases": {},
            "timeline": [],
        }
        first_report = _report(first, **report_arguments)
        second_report = _report(second, **report_arguments)

        self.assertEqual(
            canonical_json_bytes(first_metrics),
            canonical_json_bytes(second_metrics),
        )
        self.assertEqual(first_metrics["performance"], {})
        self.assertEqual(second_metrics["performance"], {})
        self.assertEqual(
            sha256_bytes(first_report.encode("utf-8")),
            sha256_bytes(second_report.encode("utf-8")),
        )
        self.assertNotIn("wall_seconds", first_report)
        self.assertNotIn("9001", first_report)

    def test_noncanonical_timing_cannot_change_archive_bytes(self) -> None:
        experiment = _small_experiment(2)
        first = replace(
            experiment,
            performance={"primary_wall_seconds": 1.0},
        )
        second = replace(
            experiment,
            performance={"primary_wall_seconds": 9001.0},
        )
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            first_result = finalize_experiment(first, base / "first")
            second_result = finalize_experiment(second, base / "second")
            first_root = base / "first" / "semantic-metric-fixture"
            second_root = base / "second" / "semantic-metric-fixture"

            self.assertEqual(first_result, second_result)
            self.assertEqual(_tree_bytes(first_root), _tree_bytes(second_root))
            metrics = strict_json_load(first_root / ARCHIVE_PATHS["metrics"])
            self.assertEqual(metrics["performance"], {})

    def test_real_semantic_metric_change_changes_canonical_hash(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            finalize_experiment(_small_experiment(1), base / "first")
            finalize_experiment(_small_experiment(2), base / "second")

            first_root = base / "first" / "semantic-metric-fixture"
            second_root = base / "second" / "semantic-metric-fixture"
            first_manifest = strict_json_load(first_root / ARCHIVE_PATHS["manifest"])
            second_manifest = strict_json_load(second_root / ARCHIVE_PATHS["manifest"])
            metrics_path = ARCHIVE_PATHS["metrics"]
            first_metrics = strict_json_load(first_root / metrics_path)
            second_metrics = strict_json_load(second_root / metrics_path)

            self.assertNotEqual(
                first_metrics["observations"],
                second_metrics["observations"],
            )
            self.assertNotEqual(
                (first_root / metrics_path).read_bytes(),
                (second_root / metrics_path).read_bytes(),
            )
            self.assertNotEqual(
                first_manifest["file_hashes"][metrics_path],
                second_manifest["file_hashes"][metrics_path],
            )
            self.assertNotEqual(
                first_manifest["manifest_hash"],
                second_manifest["manifest_hash"],
            )


if __name__ == "__main__":
    unittest.main()
