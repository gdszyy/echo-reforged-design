from __future__ import annotations

import ast
import inspect
import sys

sys.dont_write_bytecode = True

import unittest
from pathlib import Path

from mcsk_v0_pilot_03 import engine, posthoc
from mcsk_v0_pilot_03.batch import project_simulation_arm
from mcsk_v0_pilot_03.protocol import R_ARMS


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]


class IsolationTests(unittest.TestCase):
    def test_runtime_has_no_old_batch_import(self) -> None:
        violations: list[tuple[str, str]] = []
        for path in sorted((EXPERIMENT_ROOT / "mcsk_v0_pilot_03").glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                names: list[str] = []
                if isinstance(node, ast.Import):
                    names.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names.append(node.module)
                for name in names:
                    if name == "mcsk_v0" or name.startswith(("mcsk_v0.", "mcsk_v0_pilot_01", "mcsk_v0_pilot_02")):
                        violations.append((path.name, name))
        self.assertEqual(violations, [])

    def test_trajectory_engine_does_not_read_results_or_labels(self) -> None:
        source = inspect.getsource(engine)
        for forbidden in (
            "results/codex-acceptance",
            "candidate-ledger.json",
            "expected_result",
            "expected_outcome",
            "meta_label",
            "posthoc_overlay",
        ):
            self.assertNotIn(forbidden, source)
        self.assertNotIn("mcsk_v0_pilot_02", source)

    def test_label_fields_are_removed_before_simulation(self) -> None:
        allowed = {"fidelity", "cue", "source_arm", "fragment_callable", "gate"}
        for arm in ("L-OFF", "L-ON", "L-RENAME", "L-PRESENT"):
            projected = project_simulation_arm(R_ARMS[arm])
            self.assertEqual(set(projected), {"cue", "gate"})
            self.assertTrue(set(projected) <= allowed)
            self.assertNotIn("overlay", projected)
        self.assertNotIn("posthoc", inspect.getsource(engine.run_confirmation))
        self.assertIn("build_posthoc_overlay", inspect.getsource(posthoc))

    def test_formal_runner_has_only_stdlib_top_level_imports(self) -> None:
        path = EXPERIMENT_ROOT / "tools/run_batch.py"
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        allowed = {"__future__", "argparse", "hashlib", "json", "stat", "sys", "pathlib", "typing"}
        observed: set[str] = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                observed.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                observed.add(node.module.split(".")[0])
        self.assertTrue(observed <= allowed, observed - allowed)
        source_before_main = path.read_text(encoding="utf-8").split("def main", 1)[0]
        self.assertNotIn("mcsk_v0_pilot_03", "\n".join(line for line in source_before_main.splitlines() if line.lstrip().startswith(("import ", "from "))))


if __name__ == "__main__":
    unittest.main()
