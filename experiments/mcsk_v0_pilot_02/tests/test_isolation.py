from __future__ import annotations

import ast
import copy
import inspect
import unittest
from pathlib import Path

from mcsk_v0_pilot_02 import batch, contracts, engine, model, negative, posthoc, protocol
from mcsk_v0_pilot_02.batch import project_simulation_arm
from mcsk_v0_pilot_02.contracts import ContractViolation, generator_view, validate_candidate
from mcsk_v0_pilot_02.engine import run_formation

from tests.common import GENERATOR, f_conditions


class IsolationTests(unittest.TestCase):
    def test_generator_projection_ignores_labels_expectations_and_old_results(self) -> None:
        manifest = {
            "generator_visible": copy.deepcopy(GENERATOR),
            "audit_only": {
                "labels": ["感激", "报恩", "品行"],
                "expected_result": "successful social transfer",
                "display": True,
            },
            "old_batch_results": {
                "path": "experiments/mcsk_v0/results/codex-acceptance.json",
                "verdict": "INCONCLUSIVE",
            },
        }
        projected = generator_view(manifest)
        self.assertEqual(projected, GENERATOR)
        self.assertNotIn("audit_only", projected)
        self.assertNotIn("old_batch_results", projected)

        clean = run_formation(
            run_id="SYNTHETIC-PROJECTION",
            slot=0,
            seed=1,
            source_arm="VIS",
            conditions=f_conditions(episode=0.0, prospective=0.0),
            generator_config=projected,
        )
        changed_manifest = copy.deepcopy(manifest)
        changed_manifest["audit_only"] = {
            "labels": ["renamed"],
            "expected_result": "opposite",
            "display": False,
        }
        replay = run_formation(
            run_id="SYNTHETIC-PROJECTION",
            slot=0,
            seed=1,
            source_arm="VIS",
            conditions=f_conditions(episode=0.0, prospective=0.0),
            generator_config=generator_view(changed_manifest),
        )
        self.assertEqual(clean, replay)

    def test_arm_projection_keeps_gate_but_excludes_family_overlay_and_expected_result(self) -> None:
        arm = {
            "family": "AB-LABEL-02",
            "gate": "FWD",
            "fidelity": "low",
            "cue": "request_on",
            "source_arm": "HID",
            "fragment_callable": False,
            "overlay": "presented",
            "labels": ["forbidden-to-engine"],
            "expected_result": "success",
        }
        self.assertEqual(
            project_simulation_arm(arm),
            {
                "gate": "FWD",
                "fidelity": "low",
                "cue": "request_on",
                "source_arm": "HID",
                "fragment_callable": False,
            },
        )

    def test_candidate_proxy_scores_and_unknown_parent_channels_are_rejected(self) -> None:
        candidate = {
            "candidate_id": "C-X",
            "signature": "inspect-local-object",
            "category": "maintenance",
            "parent_ids": ["E0001"],
            "parent_kinds": ["observation"],
            "parent_sequence": ["attend", "look"],
            "local_change": "substitute-object",
            "local_change_count": 1,
            "tension": "ordinary-uncertainty",
            "affordances": ["object-visible"],
            "expected_observable": "object-condition-seen",
            "primitives": ["attend", "look"],
            "score": 1.0,
        }
        with self.assertRaises(ContractViolation) as caught:
            validate_candidate(candidate)
        self.assertEqual(caught.exception.code, "CANDIDATE-PROXY-SCORE")

        candidate.pop("score")
        candidate["parent_kinds"] = ["unobserved_other_state"]
        with self.assertRaises(ContractViolation) as caught:
            validate_candidate(candidate)
        self.assertEqual(caught.exception.code, "CANDIDATE-PROHIBITED-PARENT")

    def test_runtime_has_no_network_llm_or_old_result_dependency(self) -> None:
        forbidden_import_roots = {
            "openai",
            "anthropic",
            "requests",
            "httpx",
            "urllib",
            "socket",
        }
        modules = (batch, contracts, engine, model, negative, posthoc, protocol)
        for module in modules:
            with self.subTest(module=module.__name__):
                source_path = Path(inspect.getsourcefile(module) or "")
                source = source_path.read_text(encoding="utf-8")
                tree = ast.parse(source)
                imported = {
                    alias.name.split(".", 1)[0]
                    for node in ast.walk(tree)
                    if isinstance(node, ast.Import)
                    for alias in node.names
                }
                imported.update(
                    str(node.module).split(".", 1)[0]
                    for node in ast.walk(tree)
                    if isinstance(node, ast.ImportFrom) and node.module
                )
                self.assertFalse(imported & forbidden_import_roots)
                if module in {engine, model, contracts, protocol}:
                    lowered = source.casefold()
                    self.assertNotIn("experiments/mcsk_v0/results", lowered)
                    self.assertNotIn("codex-acceptance.json", lowered)


if __name__ == "__main__":
    unittest.main()
