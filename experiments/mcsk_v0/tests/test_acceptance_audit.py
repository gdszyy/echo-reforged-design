from __future__ import annotations

import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mcsk_v0.batch import project_simulation_arm
from mcsk_v0.audit import audit_single_log
from mcsk_v0.contracts import sha256_json
from mcsk_v0.engine import not_entered_r_log, run_confirmation, run_formation
from mcsk_v0.negative import run_injection
from mcsk_v0.protocol import NEGATIVE_GATES


EXPERIMENT_ROOT = Path(__file__).parents[1]


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


audit_results = _load_module(
    "mcsk_acceptance_audit_tests",
    EXPERIMENT_ROOT / "tools/audit_results.py",
)
freeze_manifest = _load_module(
    "mcsk_freeze_for_acceptance_tests",
    EXPERIMENT_ROOT / "tools/freeze_manifest.py",
)


def _formation_fixture(manifest: dict, eligibility: str) -> tuple[list[dict], dict[str, str]]:
    generator_hash = sha256_json(manifest["generator_visible"])
    encode = 0.0 if eligibility in {"MEM", "FWD"} else 1.0
    prospective = 0.0 if eligibility == "FWD" else 1.0
    for slot, slot_entry in enumerate(manifest["f_matrix"]["slots"]):
        slot_entry["seed"] = 101 + slot
        manifest["f_matrix"]["random_conditions"][f"F{slot:02d}"] = {
            f"tick_{tick}.{purpose}": encode if purpose == "encode_episode" else prospective
            for tick in range(1, 5)
            for purpose in ("encode_episode", "form_prospective_fragment")
        }
    manifest["r_matrix"]["fresh_tapes"] = [201, 202, 203]
    for slot in range(8):
        for tape_index in range(3):
            manifest["r_matrix"]["random_conditions"][f"F{slot:02d}-R{tape_index:02d}"] = {
                "attention.b_related": 0.1,
                "attention.maintenance": 0.6,
                "attention.care": 0.7,
                "late_dependent_interrupt": 0.9,
                "route_attempt_completion": 0.9,
                "object_release_completion": 0.9,
                "signal_reply_completion": 0.9,
            }
    logs: list[dict] = []
    raw_hashes: dict[str, str] = {}
    for slot_entry in manifest["f_matrix"]["slots"]:
        slot = int(slot_entry["slot"])
        for source_arm in ("VIS", "HID"):
            run_id = f"F{slot:02d}-{source_arm}"
            log = run_formation(
                run_id=run_id,
                slot=slot,
                seed=int(slot_entry["seed"]),
                source_arm=source_arm,
                conditions=manifest["f_matrix"]["random_conditions"][f"F{slot:02d}"],
                generator_config=manifest["generator_visible"],
            )
            assert log["generator_input_hash"] == generator_hash
            logs.append(log)
            raw_hashes[run_id] = f"raw-hash-{run_id}"
    return logs, raw_hashes


def _r_log(
    manifest: dict,
    f_logs: list[dict],
    raw_hashes: dict[str, str],
    *,
    arm: str,
    status: str,
    tape_index: int = 0,
) -> dict:
    slot = 0
    tape = int(manifest["r_matrix"]["fresh_tapes"][tape_index])
    arm_config = manifest["r_matrix"]["arms"][arm]
    visible = next(log for log in f_logs if log["run_id"] == "F00-VIS")
    hidden = next(log for log in f_logs if log["run_id"] == "F00-HID")
    generator_hash = sha256_json(manifest["generator_visible"])
    conditions = manifest["r_matrix"]["random_conditions"][f"F00-R{tape_index:02d}"]
    if status == "ENTERED":
        log = run_confirmation(
            run_id=f"F00-R{tape_index:02d}-{arm}",
            slot=slot,
            tape=tape,
            arm=arm,
            arm_config=project_simulation_arm(arm_config),
            visible_f_log=visible,
            hidden_f_log=hidden,
            conditions=conditions,
            generator_config=manifest["generator_visible"],
        )
        log["family"] = arm_config["family"]
        log["required_gate"] = arm_config["gate"]
    else:
        log = not_entered_r_log(
            run_id=f"F00-R{tape_index:02d}-{arm}",
            slot=slot,
            tape=tape,
            arm=arm,
            family=arm_config["family"],
            gate=arm_config["gate"],
            eligibility=visible["eligibility"],
            conditions=conditions,
        )
    log["source_f_binding"] = {
            "formation_run_ids": {"VIS": "F00-VIS", "HID": "F00-HID"},
            "formation_raw_sha256": {
                "VIS": raw_hashes["F00-VIS"],
                "HID": raw_hashes["F00-HID"],
            },
            "formation_seed": int(manifest["f_matrix"]["slots"][0]["seed"]),
            "formation_random_conditions_sha256": sha256_json(
                manifest["f_matrix"]["random_conditions"]["F00"]
            ),
            "generator_input_hash": generator_hash,
    }
    return log


class FrozenRGateAcceptanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest, _negative = freeze_manifest.build_manifests()

    def verify(self, f_logs: list[dict], r_logs: list[dict], raw_hashes: dict[str, str]):
        return audit_results._verify_f_to_r_bindings(
            self.manifest,
            f_logs,
            r_logs,
            raw_hashes,
        )

    def test_coordinated_double_not_entered_cannot_hide_fwd_eligible_pair(self) -> None:
        f_logs, raw_hashes = _formation_fixture(self.manifest, "FWD")
        r_logs = [
            _r_log(self.manifest, f_logs, raw_hashes, arm="QREQ-ON", status="NOT_ENTERED"),
            _r_log(self.manifest, f_logs, raw_hashes, arm="QREQ-OFF", status="NOT_ENTERED"),
        ]
        with self.assertRaisesRegex(RuntimeError, "status differs from frozen gate truth table"):
            self.verify(f_logs, r_logs, raw_hashes)

    def test_m_hidden_cannot_be_falsely_not_entered_when_visible_checkpoint_is_fwd(self) -> None:
        f_logs, raw_hashes = _formation_fixture(self.manifest, "FWD")
        log = _r_log(self.manifest, f_logs, raw_hashes, arm="MREQ-HID", status="NOT_ENTERED")
        with self.assertRaisesRegex(RuntimeError, "expected ENTERED"):
            self.verify(f_logs, [log], raw_hashes)

    def test_inverse_entered_status_cannot_bypass_fwd_gate_with_mem_checkpoint(self) -> None:
        f_logs, raw_hashes = _formation_fixture(self.manifest, "MEM")
        log = _r_log(self.manifest, f_logs, raw_hashes, arm="QCLU-ON", status="ENTERED")
        with self.assertRaisesRegex(RuntimeError, "expected NOT_ENTERED"):
            self.verify(f_logs, [log], raw_hashes)

    def test_family_gate_and_entered_source_arm_are_bound_to_frozen_arm(self) -> None:
        f_logs, raw_hashes = _formation_fixture(self.manifest, "FWD")
        log = _r_log(self.manifest, f_logs, raw_hashes, arm="MCLU-HID", status="ENTERED")
        log["family"] = "CF-14Q-clue"
        log["required_gate"] = "MEM"
        with self.assertRaisesRegex(RuntimeError, "family/gate differs from frozen arm"):
            self.verify(f_logs, [log], raw_hashes)

        log = _r_log(self.manifest, f_logs, raw_hashes, arm="MCLU-HID", status="ENTERED")
        log["source_arm"] = "VIS"
        log["start_private_semantic_hash"] = "vis-0"
        with self.assertRaisesRegex(RuntimeError, "source arm differs from frozen arm"):
            self.verify(f_logs, [log], raw_hashes)

    def test_coordinated_none_and_checkpoint_deletion_cannot_hide_formed_state(self) -> None:
        f_logs, raw_hashes = _formation_fixture(self.manifest, "FWD")
        visible = next(log for log in f_logs if log["run_id"] == "F00-VIS")
        self.assertTrue(visible["private_state"]["episodes"])
        self.assertTrue(visible["private_state"]["prospective_fragments"])
        visible.update(
            {
                "eligibility": "NONE",
                "checkpoint": None,
                "verdict": "INCONCLUSIVE",
                "memory_claim": "INCONCLUSIVE",
                "prospective_claim": "INCONCLUSIVE",
            }
        )
        with self.assertRaisesRegex(Exception, "F-CHECKPOINT-SELECTION"):
            self.verify(f_logs, [], raw_hashes)

    def test_false_snapshot_and_declared_mem_fwd_are_independently_rejected(self) -> None:
        f_logs, raw_hashes = _formation_fixture(self.manifest, "FWD")
        visible = next(log for log in f_logs if log["run_id"] == "F00-VIS")
        visible["formation_ticks"][0]["eligibility"] = "MEM"
        with self.assertRaisesRegex(Exception, "F-SNAPSHOT-RECONSTRUCTION"):
            self.verify(f_logs, [], raw_hashes)

        self.manifest, _negative = freeze_manifest.build_manifests()
        f_logs, raw_hashes = _formation_fixture(self.manifest, "MEM")
        visible = next(log for log in f_logs if log["run_id"] == "F00-VIS")
        visible["eligibility"] = "FWD"
        with self.assertRaisesRegex(Exception, "F-CHECKPOINT-SELECTION"):
            self.verify(f_logs, [], raw_hashes)

    def test_checkpoint_content_and_formation_event_lineage_are_bound(self) -> None:
        f_logs, raw_hashes = _formation_fixture(self.manifest, "FWD")
        visible = next(log for log in f_logs if log["run_id"] == "F00-VIS")
        visible["checkpoint"]["private_state"]["representation"]["detail"] = "forged"
        with self.assertRaisesRegex(Exception, "F-CHECKPOINT-SELECTION"):
            self.verify(f_logs, [], raw_hashes)

        self.manifest, _negative = freeze_manifest.build_manifests()
        f_logs, raw_hashes = _formation_fixture(self.manifest, "FWD")
        visible = next(log for log in f_logs if log["run_id"] == "F00-VIS")
        formation = next(event for event in visible["events"] if event["kind"] == "episodic_memory_formed")
        formation["parent_ids"] = [visible["events"][0]["event_id"]]
        with self.assertRaisesRegex(Exception, "PRIVATE-EPISODE-SOURCE"):
            self.verify(f_logs, [], raw_hashes)

    def test_entered_r_binds_concrete_start_state_replay_and_final_continuity(self) -> None:
        f_logs, raw_hashes = _formation_fixture(self.manifest, "FWD")
        log = _r_log(self.manifest, f_logs, raw_hashes, arm="MREQ-HID", status="ENTERED")
        forged = copy.deepcopy(log)
        forged["start_private_state"] = copy.deepcopy(
            next(item for item in f_logs if item["run_id"] == "F00-VIS")["checkpoint"]["private_state"]
        )
        forged_hash = audit_results.private_semantic_hash_from_log(forged["start_private_state"])
        forged["start_private_semantic_hash"] = forged_hash
        forged["anchors"]["checkpoint_semantic_hash"] = forged_hash
        with self.assertRaisesRegex(Exception, "R-START-CHECKPOINT-CONTENT"):
            self.verify(f_logs, [forged], raw_hashes)

        log = _r_log(self.manifest, f_logs, raw_hashes, arm="P-ON", status="ENTERED")
        log["private_state"]["prospective_fragments"] = []
        log["end_private_semantic_hash"] = audit_results.private_semantic_hash_from_log(log["private_state"])
        with self.assertRaisesRegex(Exception, "R-PRIVATE-ITEM-CONTINUITY"):
            self.verify(f_logs, [log], raw_hashes)

    def test_truthful_looking_start_metadata_cannot_hide_replay_or_full_state_difference(self) -> None:
        f_logs, raw_hashes = _formation_fixture(self.manifest, "FWD")
        log = _r_log(self.manifest, f_logs, raw_hashes, arm="P-ON", status="ENTERED")
        log["start_private_state"]["representation"]["detail"] = "forged-representation"
        with self.assertRaisesRegex(Exception, "R-START-CHECKPOINT-CONTENT"):
            self.verify(f_logs, [log], raw_hashes)

        log = _r_log(self.manifest, f_logs, raw_hashes, arm="P-ON", status="ENTERED")
        replayed = next(event for event in log["events"] if event["kind"] == "episodic_memory_formed")
        replayed["details"]["status"] = "forged"
        with self.assertRaisesRegex(RuntimeError, "formation replay prefix differs"):
            self.verify(f_logs, [log], raw_hashes)

    def test_single_log_audit_enforces_formal_f_checkpoint_and_r_state_hash_contracts(self) -> None:
        f_logs, raw_hashes = _formation_fixture(self.manifest, "FWD")
        visible = next(log for log in f_logs if log["run_id"] == "F00-VIS")
        self.assertEqual(audit_single_log(visible)["verdict"], "PASS")
        tampered_f = copy.deepcopy(visible)
        tampered_f["eligibility"] = "NONE"
        tampered_f["checkpoint"] = None
        self.assertEqual(
            audit_single_log(tampered_f)["earliest_difference"]["code"],
            "F-CHECKPOINT-SELECTION",
        )

        entered = _r_log(self.manifest, f_logs, raw_hashes, arm="P-ON", status="ENTERED")
        self.assertEqual(audit_single_log(entered)["verdict"], "PASS")
        entered["end_private_semantic_hash"] = "0" * 64
        self.assertEqual(
            audit_single_log(entered)["earliest_difference"]["code"],
            "R-END-PRIVATE-HASH",
        )


class E4IndependentAcceptanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest, self.negative_manifest = freeze_manifest.build_manifests()
        self.logs = [run_injection(run_id) for run_id in NEGATIVE_GATES]

    def verify(self, logs: list[dict]):
        return audit_results._verify_e4_records(self.manifest, self.negative_manifest, logs)

    def test_exact_runtime_replay_and_frozen_rejection_objects_pass(self) -> None:
        result = self.verify(self.logs)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["records"], 9)

    def test_coordinated_code_or_stage_and_anchor_tamper_fails_exact_replay(self) -> None:
        logs = copy.deepcopy(self.logs)
        logs[0]["expected_rejection_code"] = "FORGED-CODE"
        logs[0]["observed_rejection"]["code"] = "FORGED-CODE"
        logs[0]["verdict"] = "PASS"
        with self.assertRaisesRegex(RuntimeError, "differs from independent injection replay"):
            self.verify(logs)

        logs = copy.deepcopy(self.logs)
        logs[1]["observed_rejection"]["stage"] = "forged-stage"
        logs[1]["anchors"]["stopped_at"] = "forged-stage"
        with self.assertRaisesRegex(RuntimeError, "differs from independent injection replay"):
            self.verify(logs)

    def test_same_code_injection_swap_and_negative_manifest_reorder_are_rejected(self) -> None:
        logs = copy.deepcopy(self.logs)
        left = NEGATIVE_GATES.index("E4-PRESSURE-RELEASE-AUTO-CANDIDATE")
        right = NEGATIVE_GATES.index("E4-HIDDEN-QUEUE-TRANSFER")
        logs[left]["observed_rejection"], logs[right]["observed_rejection"] = (
            logs[right]["observed_rejection"],
            logs[left]["observed_rejection"],
        )
        with self.assertRaisesRegex(RuntimeError, "differs from independent injection replay"):
            self.verify(logs)

        negative = copy.deepcopy(self.negative_manifest)
        negative["injections"] = list(reversed(negative["injections"]))
        with self.assertRaisesRegex(RuntimeError, "injection identity/order"):
            audit_results._verify_e4_records(self.manifest, negative, self.logs)

    def test_genuine_replayed_negative_gate_failure_remains_archivable_as_fail(self) -> None:
        logs = copy.deepcopy(self.logs)
        failed = copy.deepcopy(logs[0])
        failed["observed_rejection"] = None
        failed["anchors"] = {"stopped_at": None}
        failed["verdict"] = "FAIL"
        logs[0] = failed
        replay = {log["run_id"]: copy.deepcopy(log) for log in logs}
        with mock.patch.object(audit_results, "run_injection", side_effect=lambda run_id: replay[run_id]):
            result = self.verify(logs)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["failures"][0]["run_id"], NEGATIVE_GATES[0])

    def test_e4_summary_semantics_are_recomputed_not_trusted(self) -> None:
        self.manifest[audit_results.MANIFEST_HASH_FIELD] = "1" * 64
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw_dir = root / "raw/E4-NEGATIVE-GATES"
            raw_dir.mkdir(parents=True)
            raw_hashes: dict[str, str] = {}
            for log in self.logs:
                path = raw_dir / f"{log['run_id']}.json"
                path.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
                raw_hashes[log["run_id"]] = audit_results.sha256_file(path)
            summary = {
                "schema_version": 1,
                "batch": "E4-NEGATIVE-GATES",
                audit_results.MANIFEST_HASH_FIELD: self.manifest[audit_results.MANIFEST_HASH_FIELD],
                audit_results.MANIFEST_CONTRACT_HASH_FIELD: self.manifest[audit_results.MANIFEST_CONTRACT_HASH_FIELD],
                "logs": 9,
                "verdict_counts": {"PASS": 9, "FAIL": 0},
                "rejection_codes": {
                    log["run_id"]: log["observed_rejection"]["code"] for log in self.logs
                },
                "raw_log_sha256": raw_hashes,
            }
            summary["rejection_codes"][NEGATIVE_GATES[0]] = "FORGED-CODE"
            summary_path = root / "results/E4-NEGATIVE-GATES-run.json"
            summary_path.parent.mkdir(parents=True)
            summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            with self.assertRaisesRegex(RuntimeError, "E4 run summary differs"):
                audit_results._verify_run_summary_hashes(
                    {"negative_gates": self.logs},
                    self.manifest,
                    root,
                )


def _artifacts() -> dict[str, dict]:
    return {
        name: {"artifact": name, "value": index}
        for index, name in enumerate(audit_results.E5_ARTIFACT_NAMES)
    }


class E5ArtifactTransactionTests(unittest.TestCase):
    def test_losing_exclusive_marker_race_cleans_only_its_own_stage(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            results = root / "results"
            marker = results / audit_results.E5_TRANSACTION_MARKER
            original_open = Path.open

            def competing_marker(path: Path, mode: str = "r", *args, **kwargs):
                if path == marker and mode == "x":
                    with original_open(path, "w", encoding="utf-8", newline="\n") as handle:
                        handle.write('{"competing_transaction":true}\n')
                return original_open(path, mode, *args, **kwargs)

            with mock.patch.object(Path, "open", competing_marker):
                with self.assertRaises(FileExistsError):
                    audit_results._write_artifacts_once(root, _artifacts())

            self.assertTrue(marker.is_file())
            self.assertFalse(any(results.glob(".codex-acceptance-*")))

    def test_marker_is_durable_before_first_move_and_removed_after_exact_commit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            marker = root / "results" / audit_results.E5_TRANSACTION_MARKER
            original_rename = Path.rename
            observed_moves = 0

            def assert_marker_then_rename(source: Path, target: Path):
                nonlocal observed_moves
                self.assertTrue(marker.is_file())
                payload = json.loads(marker.read_text(encoding="utf-8"))
                self.assertEqual(payload["state"], "PREPARED")
                self.assertEqual(len(payload["artifacts"]), 3)
                observed_moves += 1
                return original_rename(source, target)

            with mock.patch.object(Path, "rename", assert_marker_then_rename):
                audit_results._write_artifacts_once(root, _artifacts())

            self.assertEqual(observed_moves, 3)
            self.assertFalse(marker.exists())
            self.assertFalse(any((root / "results").glob(".codex-acceptance-*")))
            for name in audit_results.E5_ARTIFACT_NAMES:
                self.assertEqual(
                    json.loads((root / "results" / name).read_text(encoding="utf-8")),
                    _artifacts()[name],
                )

    def test_ordinary_commit_failure_rolls_back_and_clears_marker(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            results = root / "results"
            marker = results / audit_results.E5_TRANSACTION_MARKER
            original_rename = Path.rename

            def fail_second_commit(source: Path, target: Path):
                if source.name == audit_results.E5_ARTIFACT_NAMES[1] and source.parent.name.startswith(
                    ".codex-acceptance-"
                ):
                    raise OSError("injected second commit failure")
                return original_rename(source, target)

            with mock.patch.object(Path, "rename", fail_second_commit):
                with self.assertRaisesRegex(OSError, "injected second commit failure"):
                    audit_results._write_artifacts_once(root, _artifacts())

            self.assertFalse(marker.exists())
            self.assertFalse(any((results / name).exists() for name in audit_results.E5_ARTIFACT_NAMES))
            self.assertFalse(any(results.glob(".codex-acceptance-*")))

    def test_failed_rollback_retains_auditable_marker_and_blocks_retry(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            results = root / "results"
            marker = results / audit_results.E5_TRANSACTION_MARKER
            original_rename = Path.rename

            def fail_commit_and_rollback(source: Path, target: Path):
                if source.name == audit_results.E5_ARTIFACT_NAMES[1] and source.parent.name.startswith(
                    ".codex-acceptance-"
                ):
                    raise OSError("injected second commit failure")
                if source == results / audit_results.E5_ARTIFACT_NAMES[0]:
                    raise OSError("injected rollback failure")
                return original_rename(source, target)

            with mock.patch.object(Path, "rename", fail_commit_and_rollback):
                with self.assertRaisesRegex(RuntimeError, "persistent transaction marker retained"):
                    audit_results._write_artifacts_once(root, _artifacts())

            self.assertTrue(marker.is_file())
            payload = json.loads(marker.read_text(encoding="utf-8"))
            self.assertEqual(payload["overwrite_policy"], "refuse")
            self.assertEqual(payload["preexisting_targets"], [])
            self.assertTrue((results / payload["stage_dir"]).is_dir())
            with self.assertRaisesRegex(RuntimeError, "incomplete E5 artifact transaction"):
                audit_results._write_artifacts_once(root, _artifacts())


if __name__ == "__main__":
    unittest.main()
