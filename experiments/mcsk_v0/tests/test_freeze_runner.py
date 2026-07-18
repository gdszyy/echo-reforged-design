from __future__ import annotations

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mcsk_v0 import batch


FREEZE_PATH = Path(__file__).parents[1] / "tools" / "freeze_manifest.py"
FREEZE_SPEC = importlib.util.spec_from_file_location("mcsk_freeze_manifest_tests", FREEZE_PATH)
assert FREEZE_SPEC is not None and FREEZE_SPEC.loader is not None
freeze_manifest = importlib.util.module_from_spec(FREEZE_SPEC)
FREEZE_SPEC.loader.exec_module(freeze_manifest)


def sealed_manifests() -> tuple[dict, dict]:
    main, negative = freeze_manifest.build_manifests()
    main["frozen_file_hashes"] = {"placeholder": "0" * 64}
    main[batch.MANIFEST_HASH_FIELD] = batch.manifest_payload_sha256(main)
    return main, negative


def reseal(main: dict) -> None:
    main[batch.MANIFEST_HASH_FIELD] = batch.manifest_payload_sha256(main)


class FrozenManifestContractTests(unittest.TestCase):
    def test_exact_matrix_identity_order_keys_and_values_are_required(self) -> None:
        main, _negative = sealed_manifests()
        main["expected_logs"][0] = {
            "run_id": "SYNTHETIC-FAKE",
            "log_path": "raw/DH-PILOT-01-F/SYNTHETIC-FAKE.json",
        }
        reseal(main)
        with self.assertRaisesRegex(RuntimeError, "expected_logs identity or order"):
            batch.validate_main_manifest(main)

        main, _negative = sealed_manifests()
        del main["r_matrix"]["random_conditions"]["F00-R00"]["attention.b_related"]
        reseal(main)
        with self.assertRaisesRegex(RuntimeError, "R matrix, condition keys, or condition values"):
            batch.validate_main_manifest(main)

        main, _negative = sealed_manifests()
        conditions = main["f_matrix"]["random_conditions"]
        main["f_matrix"]["random_conditions"] = dict(reversed(list(conditions.items())))
        reseal(main)
        with self.assertRaisesRegex(RuntimeError, "F matrix, condition keys, or condition values"):
            batch.validate_main_manifest(main)

    def test_component_history_is_the_exact_registered_fragment_schema(self) -> None:
        main, _negative = sealed_manifests()
        history = main["generator_visible"]["component_history"]
        self.assertEqual(history, batch.EXPECTED_COMPONENT_HISTORY)
        history["fragments"][0]["acquired_before_T0"] = False
        reseal(main)
        with self.assertRaisesRegex(RuntimeError, "component_history registry/schema"):
            batch.validate_main_manifest(main)

    def test_full_preregistration_cannot_be_rewritten_and_resealed(self) -> None:
        mutations = (
            lambda main: main["generator_visible"]["formation"].__setitem__("episode_threshold", 0.99),
            lambda main: main["generator_visible"]["candidate_boundary"].__setitem__("max_candidates_per_boundary", 9),
            lambda main: main["audit_only"]["stage_rules"].__setitem__("no_candidate_on_open_arm", "PASS"),
            lambda main: main["tolerances"].__setitem__("paired_random_conditions", 1),
            lambda main: main["r7_fingerprints"].__setitem__(next(iter(main["r7_fingerprints"])), "0" * 64),
        )
        for mutate in mutations:
            main, _negative = sealed_manifests()
            mutate(main)
            reseal(main)
            with self.assertRaisesRegex(RuntimeError, "code-anchored preregistration"):
                batch.validate_main_manifest(main)

    def test_retired_draft_conditions_are_disclosed_and_distinct(self) -> None:
        main, _negative = sealed_manifests()
        note = main["preregistration_integrity"]
        self.assertEqual(note, batch.PREREGISTRATION_INTEGRITY)
        self.assertNotEqual(
            note["retired_draft_conditions"]["formation_seeds"],
            note["formal_conditions"]["formation_seeds"],
        )
        del main["preregistration_integrity"]
        reseal(main)
        with self.assertRaisesRegex(RuntimeError, "preregistration integrity"):
            batch.validate_main_manifest(main)

    def test_payload_hash_and_nonempty_complete_frozen_mapping_are_required(self) -> None:
        main, _negative = sealed_manifests()
        main["expected_log_counts"]["total"] = 408
        with self.assertRaisesRegex(RuntimeError, "payload hash"):
            batch.validate_main_manifest(main)

        main, _negative = sealed_manifests()
        main["frozen_file_hashes"] = {}
        reseal(main)
        with self.assertRaisesRegex(RuntimeError, "non-empty complete mapping"):
            batch.verify_frozen_files(main, Path(__file__).parents[3])

        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            experiment = repo / "experiments/mcsk_v0"
            fixture_paths = [
                experiment / "mcsk_v0/runtime.py",
                experiment / "tools/runner.py",
                experiment / "tests/test_runtime.py",
                experiment / "frozen/protected-paths.sha256",
                experiment / "frozen/environment-baseline.json",
                experiment / "frozen/negative-gates-v1.json",
            ]
            for path in fixture_paths:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(f"fixture:{path.name}\n", encoding="utf-8")
            main, _negative = sealed_manifests()
            main["frozen_file_hashes"] = {
                path.relative_to(repo).as_posix(): batch.sha256_file(path)
                for path in sorted(
                    fixture_paths,
                    key=lambda item: item.relative_to(repo).as_posix().casefold(),
                )
            }
            reseal(main)
            batch.verify_frozen_files(main, repo)
            del main["frozen_file_hashes"]["experiments/mcsk_v0/tests/test_runtime.py"]
            reseal(main)
            with self.assertRaisesRegex(RuntimeError, "frozen_file_hashes set mismatch"):
                batch.verify_frozen_files(main, repo)

    def test_negative_manifest_is_strictly_bound_to_main(self) -> None:
        main, negative = sealed_manifests()
        batch.validate_negative_manifest(main, negative)
        negative = copy.deepcopy(negative)
        negative["expected_logs"] = list(reversed(negative["expected_logs"]))
        with self.assertRaisesRegex(RuntimeError, "expected_logs identity/order"):
            batch.validate_negative_manifest(main, negative)


class AtomicBatchTests(unittest.TestCase):
    def test_generation_failure_leaves_no_partial_raw_or_summary(self) -> None:
        main, _negative = sealed_manifests()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            calls = 0

            def fail_on_second(**_kwargs):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise RuntimeError("injected generation failure")
                return {"verdict": "PASS", "eligibility": "FWD"}

            with mock.patch.object(batch, "run_formation", side_effect=fail_on_second):
                with self.assertRaisesRegex(RuntimeError, "injected generation failure"):
                    batch.run_f_batch(manifest=main, experiment_root=root)
            self.assertFalse((root / "raw/DH-PILOT-01-F").exists())
            self.assertFalse((root / "results/DH-PILOT-01-F-run.json").exists())
            self.assertFalse((root / ".batch-staging").exists())

    def test_summary_conflict_refuses_before_generation(self) -> None:
        main, _negative = sealed_manifests()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            summary = root / "results/DH-PILOT-01-F-run.json"
            summary.parent.mkdir(parents=True)
            summary.write_text("{}\n", encoding="utf-8")
            with mock.patch.object(batch, "run_formation") as formation:
                with self.assertRaisesRegex(FileExistsError, "refusing partial/overwrite"):
                    batch.run_f_batch(manifest=main, experiment_root=root)
                formation.assert_not_called()
            self.assertFalse((root / "raw/DH-PILOT-01-F").exists())

    def test_summary_commit_failure_rolls_raw_directory_back(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw = root / "raw/B"
            summary = root / "results/B.json"
            original_rename = Path.rename

            def controlled_rename(source: Path, target: Path):
                if Path(target) == summary:
                    raise OSError("injected summary rename failure")
                return original_rename(source, target)

            with self.assertRaisesRegex(OSError, "injected summary rename failure"):
                with batch._reserve_batch(
                    experiment_root=root,
                    batch_key="B",
                    final_raw_dir=raw,
                    final_summary=summary,
                ):
                    with mock.patch.object(Path, "rename", controlled_rename):
                        batch._commit_staged_batch(
                            experiment_root=root,
                            batch_key="B",
                            final_raw_dir=raw,
                            final_summary=summary,
                            records=[("one", {"run_id": "one"})],
                            summary={"logs": 1},
                        )
            self.assertFalse(raw.exists())
            self.assertFalse(summary.exists())
            self.assertFalse((root / ".batch-locks").exists())
            self.assertFalse((root / ".batch-staging").exists())

    def test_e4_requires_bound_manifests_and_commits_exactly_nine_once(self) -> None:
        main, negative = sealed_manifests()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bad_negative = copy.deepcopy(negative)
            bad_negative["injections"][0]["run_id"] = "WRONG"
            with self.assertRaisesRegex(RuntimeError, "injection identity/order"):
                batch.run_e4_batch(
                    manifest=main,
                    negative_manifest=bad_negative,
                    experiment_root=root,
                )
            self.assertFalse((root / "raw/E4-NEGATIVE-GATES").exists())

            summary = batch.run_e4_batch(
                manifest=main,
                negative_manifest=negative,
                experiment_root=root,
            )
            logs = sorted((root / "raw/E4-NEGATIVE-GATES").glob("*.json"))
            self.assertEqual(summary["logs"], 9)
            self.assertEqual(len(logs), 9)
            self.assertTrue((root / "results/E4-NEGATIVE-GATES-run.json").is_file())
            stored_summary = json.loads((root / "results/E4-NEGATIVE-GATES-run.json").read_text(encoding="utf-8"))
            self.assertEqual(len(stored_summary["raw_log_sha256"]), 9)
            for path in logs:
                self.assertEqual(stored_summary["raw_log_sha256"][path.stem], batch.sha256_file(path))
            with self.assertRaisesRegex(FileExistsError, "refusing partial/overwrite"):
                batch.run_e4_batch(
                    manifest=main,
                    negative_manifest=negative,
                    experiment_root=root,
                )

    def test_f_and_r_commit_exact_static_cardinality_with_frozen_gates(self) -> None:
        main, _negative = sealed_manifests()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)

            def fake_formation(**kwargs):
                source_arm = kwargs["source_arm"]
                eligibility = "FWD" if source_arm == "VIS" and kwargs["slot"] % 2 == 0 else (
                    "MEM" if source_arm == "VIS" else "CONTROL_ONLY"
                )
                return {
                    "run_id": kwargs["run_id"],
                    "batch": "DH-PILOT-01-F",
                    "status": "ENTERED",
                    "slot": kwargs["slot"],
                    "seed": kwargs["seed"],
                    "source_arm": source_arm,
                    "random_conditions": dict(kwargs["conditions"]),
                    "generator_input_hash": batch.sha256_json(kwargs["generator_config"]),
                    "eligibility": eligibility,
                    "verdict": "PASS",
                }

            def fake_confirmation(**kwargs):
                return {
                    "run_id": kwargs["run_id"],
                    "slot": kwargs["slot"],
                    "arm": kwargs["arm"],
                    "status": "ENTERED",
                    "checkpoint_eligibility": kwargs["visible_f_log"]["eligibility"],
                    "events": [],
                    "private_state": {},
                    "candidates": [],
                    "attempts": [],
                    "settlements": [],
                    "hard_account": {},
                    "anchors": {},
                    "trajectory_hash": "0" * 64,
                    "verdict": "PASS",
                }

            with mock.patch.object(batch, "run_formation", side_effect=fake_formation), mock.patch.object(
                batch, "run_confirmation", side_effect=fake_confirmation
            ):
                batch.run_f_batch(manifest=main, experiment_root=root)
                summary = batch.run_r_batch(manifest=main, experiment_root=root)
            self.assertEqual(len(list((root / "raw/DH-PILOT-01-F").glob("*.json"))), 16)
            r_logs = sorted((root / "raw/DH-PILOT-01-R").glob("*.json"))
            self.assertEqual(len(r_logs), 384)
            self.assertEqual(summary["superset_logs"], 384)
            stored_r_summary = json.loads((root / "results/DH-PILOT-01-R-run.json").read_text(encoding="utf-8"))
            self.assertEqual(len(stored_r_summary["raw_log_sha256"]), 384)
            for path in r_logs:
                record = json.loads(path.read_text(encoding="utf-8"))
                eligibility = record["checkpoint_eligibility"]
                gate = record.get("required_gate")
                should_enter = eligibility == "FWD" or (
                    eligibility == "MEM" and gate == "MEM"
                )
                self.assertEqual(record["status"] == "ENTERED", should_enter, path.name)

    def test_r_rejects_jointly_rehashed_f_source_identity_tamper(self) -> None:
        main, _negative = sealed_manifests()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)

            def fake_formation(**kwargs):
                return {
                    "run_id": kwargs["run_id"],
                    "batch": "DH-PILOT-01-F",
                    "status": "ENTERED",
                    "slot": kwargs["slot"],
                    "seed": kwargs["seed"],
                    "source_arm": kwargs["source_arm"],
                    "random_conditions": dict(kwargs["conditions"]),
                    "generator_input_hash": batch.sha256_json(kwargs["generator_config"]),
                    "eligibility": "MEM" if kwargs["source_arm"] == "VIS" else "CONTROL_ONLY",
                    "verdict": "PASS",
                }

            with mock.patch.object(batch, "run_formation", side_effect=fake_formation):
                batch.run_f_batch(manifest=main, experiment_root=root)
            raw_path = root / "raw/DH-PILOT-01-F/F00-VIS.json"
            raw = json.loads(raw_path.read_text(encoding="utf-8"))
            raw["seed"] = 999999
            raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            summary_path = root / "results/DH-PILOT-01-F-run.json"
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            summary["raw_log_sha256"]["F00-VIS"] = batch.sha256_file(raw_path)
            summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            with self.assertRaisesRegex(RuntimeError, "F→R source binding mismatch"):
                batch.run_r_batch(manifest=main, experiment_root=root)


if __name__ == "__main__":
    unittest.main()
