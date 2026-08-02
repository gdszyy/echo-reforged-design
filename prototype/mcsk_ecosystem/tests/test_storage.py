from __future__ import annotations

import gzip
import sys
import tempfile
import unittest
from copy import deepcopy
from dataclasses import replace
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from mcsk_ecosystem.canonical import (  # noqa: E402
    canonical_json_line,
    canonical_jsonl_bytes,
    deterministic_gzip,
    sha256_bytes,
    sha256_json,
    strict_json_load,
    strict_json_loads,
)
from mcsk_ecosystem.journal import EventJournal  # noqa: E402
from mcsk_ecosystem.model import build_initial_payload, default_config  # noqa: E402
from mcsk_ecosystem.state import StateReducer  # noqa: E402
from mcsk_ecosystem.storage import (  # noqa: E402
    ARCHIVE_PATHS,
    RunArchive,
    SaveBundle,
    StorageViolation,
    _code_hash_inventory,
    _default_code_hash,
    snapshot_record,
)


def _runtime(seed: int = 73) -> tuple[dict, EventJournal, list[dict], list[dict]]:
    config = default_config(seed=seed, actor_count=2)
    initial = build_initial_payload(config)
    journal = EventJournal(cycle_ticks=config["cycle_ticks"])
    root = journal.append(
        tick=0,
        phase="initial",
        kind="world_initialized",
        actor_id="system:world",
        scope="world",
        parent_event_ids=[],
        payload=initial,
    )
    time_one = journal.append(
        tick=1,
        phase="time",
        kind="time_advanced",
        actor_id="system:clock",
        scope="world",
        parent_event_ids=[root["event_id"]],
        payload={"to_tick": 1},
    )
    journal.append(
        tick=2,
        phase="time",
        kind="time_advanced",
        actor_id="system:clock",
        scope="world",
        parent_event_ids=[time_one["event_id"]],
        payload={"to_tick": 2},
    )
    events = journal.export()
    at_one = StateReducer.replay(events, through_tick=1)
    snapshots = [snapshot_record(at_one.snapshot(), events[1])]
    return config, journal, events, snapshots


def _bundle(seed: int = 73) -> SaveBundle:
    config, journal, events, snapshots = _runtime(seed)
    return SaveBundle(
        experiment_id="storage-unit",
        version="test-v1",
        hypothesis="the same declared inputs produce the same archive bytes",
        variables={"arm": "baseline", "limit": 2},
        seed=seed,
        config=config,
        initial_state=events[0]["payload"],
        events=journal,
        snapshots=snapshots,
        metrics={"event_count": len(events)},
        anomalies=[],
        evidence={"event_ids": [event["event_id"] for event in events]},
        report="# Storage test\n\nEvidence is generated from the journal.\n",
        metadata={"resume_reason": "unit-test"},
    )


def _tree_bytes(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"), key=lambda item: item.relative_to(root).as_posix())
        if path.is_file()
    }


def _rebind_manifest(root: Path, relative: str, data: bytes, **manifest_updates: object) -> None:
    (root / relative).write_bytes(data)
    manifest_path = root / ARCHIVE_PATHS["manifest"]
    manifest = strict_json_load(manifest_path)
    manifest["file_hashes"][relative] = sha256_bytes(data)
    manifest.update(manifest_updates)
    body = {key: value for key, value in manifest.items() if key != "manifest_hash"}
    manifest["manifest_hash"] = sha256_json(body)
    manifest_path.write_bytes(canonical_json_line(manifest))


class StorageTests(unittest.TestCase):
    def test_archive_bytes_are_deterministic_and_write_once(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            first = RunArchive(base / "first")
            second = RunArchive(base / "second")
            first_manifest = first.write(_bundle())
            second_manifest = second.write(_bundle())

            self.assertEqual(first_manifest, second_manifest)
            self.assertEqual(_tree_bytes(first.root), _tree_bytes(second.root))
            self.assertEqual(gzip.decompress(first.path("events").read_bytes()), _bundle().events.canonical_bytes())
            with self.assertRaises(FileExistsError):
                first.write(_bundle())

    def test_tampered_artifact_and_duplicate_json_key_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            archive = RunArchive(Path(temporary) / "run")
            archive.write(_bundle())
            events_path = archive.path("events")
            changed = bytearray(events_path.read_bytes())
            changed[-1] ^= 1
            events_path.write_bytes(changed)
            with self.assertRaisesRegex(StorageViolation, "hash mismatch"):
                archive.verify()

        with tempfile.TemporaryDirectory() as temporary:
            archive = RunArchive(Path(temporary) / "run")
            archive.write(_bundle())
            duplicate_json = b'{"count":1,"count":2}\n'
            _rebind_manifest(archive.root, ARCHIVE_PATHS["metrics"], duplicate_json)
            with self.assertRaisesRegex(StorageViolation, "strict JSON"):
                archive.verify()

    def test_archive_code_hash_must_match_current_source_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            archive = RunArchive(Path(temporary) / "run")
            with self.assertRaisesRegex(StorageViolation, "supplied code_hash"):
                archive.write(replace(_bundle(), code_hash="0" * 64))

            archive.write(_bundle())
            metrics = archive.path("metrics").read_bytes()
            _rebind_manifest(
                archive.root,
                ARCHIVE_PATHS["metrics"],
                metrics,
                code_hash="0" * 64,
            )
            with self.assertRaisesRegex(StorageViolation, "current package source"):
                archive.verify()
            historical = archive.verify(require_current_code=False)
            self.assertEqual(historical["code_hash"], "0" * 64)
            with self.assertRaisesRegex(StorageViolation, "current package source"):
                archive.load()

    def test_code_hash_covers_runtime_tests_ui_and_external_runtime_inputs(self) -> None:
        inventory = _code_hash_inventory()
        paths = {item["path"] for item in inventory}
        required = {
            "prototype/mcsk_ecosystem/run.py",
            "prototype/mcsk_ecosystem/tests/test_storage.py",
            "prototype/mcsk_game_ui/archive/observer_v1/static/index.html",
            "prototype/mcsk_game_ui/archive/observer_v1/static/app.js",
            "prototype/mcsk_game_ui/archive/observer_v1/static/styles.css",
            "prototype/mcsk_game_ui/archive/observer_v1/tests/test_readability_ui.py",
            "prototype/mcsk_game_ui/archive/observer_v1/tests/test_evidence_viewer_dom.py",
            "prototype/mcsk_game_ui/archive/observer_v1/tests/evidence_viewer_dom_harness.mjs",
            "prototype/mcsk_game_ui/archive/observer_v1/scripts/build_e15_browser_receipt.py",
            "prototype/mcsk_game_ui/archive/observer_v1/browser_receipts/E15.json",
            "prototype/mcsk_game_ui/archive/observer_v1/browser_receipts/E15.observations.json",
            "prototype/mcsk_game_ui/fixed_scene_v1/static/index.html",
            "prototype/mcsk_game_ui/fixed_scene_v1/static/app.js",
            "prototype/mcsk_game_ui/fixed_scene_v1/static/styles.css",
            "prototype/mcsk_game_ui/fixed_scene_v1/tests/test_fixed_scene_ui.py",
            "prototype/mcsk_game_ui/fixed_scene_v1/tests/fixed_scene_dom_harness.mjs",
            "experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/reference_runtime.py",
            "experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/consumer-policy.json",
        }
        self.assertTrue(required.issubset(paths), sorted(required - paths))
        self.assertTrue(any(path.startswith("prototype/mcsk_ecosystem/mcsk_ecosystem/") for path in paths))
        self.assertEqual(_default_code_hash(), sha256_json(inventory))

    def test_archive_rejects_unexpected_entries_but_allows_variant_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            archive = RunArchive(Path(temporary) / "run")
            archive.write(_bundle())
            (archive.root / "variants").mkdir()
            archive.verify()
            (archive.root / "unexpected.txt").write_text("not committed\n", encoding="utf-8")
            with self.assertRaisesRegex(StorageViolation, "unexpected archive entry"):
                archive.verify()

        with tempfile.TemporaryDirectory() as temporary:
            archive = RunArchive(Path(temporary) / "run")
            archive.write(_bundle())
            (archive.root / "unexpected").mkdir()
            with self.assertRaisesRegex(StorageViolation, "unexpected archive entry"):
                archive.verify()

    def test_replay_arbitrary_tick_prefers_verified_snapshot_and_rejects_future(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            archive = RunArchive(Path(temporary) / "run")
            archive.write(_bundle())
            replay = archive.replay(through_tick=1)
            expected_events = _bundle().events.export()[:2]
            expected = StateReducer.replay(expected_events)

            self.assertEqual(replay.through_tick, 1)
            self.assertEqual(replay.snapshot_sequence, 1)
            self.assertEqual(replay.journal.digest(), EventJournal.replay(expected_events).digest())
            self.assertEqual(replay.reducer.snapshot_hash(), expected.snapshot_hash())
            self.assertTrue(all(event["tick"] <= 1 for event in replay.journal.events))
            with self.assertRaisesRegex(StorageViolation, "beyond archived time"):
                archive.replay(through_tick=3)

    def test_snapshot_rebound_to_manifest_still_must_match_event_replay(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            archive = RunArchive(Path(temporary) / "run")
            archive.write(_bundle())
            snapshot_bytes = archive.path("snapshots").read_bytes()
            snapshots = [strict_json_loads(line) for line in gzip.decompress(snapshot_bytes).splitlines()]
            snapshots[0] = deepcopy(snapshots[0])
            snapshots[0]["state"]["tick"] = 999
            snapshots[0]["state_hash"] = sha256_json(snapshots[0]["state"])
            payload = canonical_jsonl_bytes(snapshots)
            rebound = deterministic_gzip(payload)
            _rebind_manifest(
                archive.root,
                ARCHIVE_PATHS["snapshots"],
                rebound,
                snapshot_hash=sha256_bytes(payload),
            )
            with self.assertRaisesRegex(StorageViolation, "does not match event replay|differs from event replay"):
                archive.verify()

    def test_checkpoint_resume_can_continue_with_baseline_equivalence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            bundle = _bundle(seed=91)
            archive = RunArchive(Path(temporary) / "run")
            archive.save_checkpoint(bundle)
            resumed = archive.resume()
            journal, reducer, metadata = resumed
            self.assertEqual(metadata, {"resume_reason": "unit-test"})

            parent = journal.events[-1]
            continued_event = journal.append(
                tick=3,
                phase="time",
                kind="time_advanced",
                actor_id="system:clock",
                scope="world",
                parent_event_ids=[parent["event_id"]],
                payload={"to_tick": 3},
            )
            reducer.apply(continued_event)

            uninterrupted = EventJournal.replay(bundle.events.export(), cycle_ticks=bundle.config["cycle_ticks"])
            expected_parent = uninterrupted.events[-1]
            expected_event = uninterrupted.append(
                tick=3,
                phase="time",
                kind="time_advanced",
                actor_id="system:clock",
                scope="world",
                parent_event_ids=[expected_parent["event_id"]],
                payload={"to_tick": 3},
            )
            expected_reducer = StateReducer.replay(uninterrupted.events)

            self.assertEqual(continued_event, expected_event)
            self.assertEqual(journal.canonical_bytes(), uninterrupted.canonical_bytes())
            self.assertEqual(reducer.snapshot_hash(), expected_reducer.snapshot_hash())


if __name__ == "__main__":
    unittest.main()
