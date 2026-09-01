"""Goal 1/P1 explicit expiry, refutation, revision, replacement, and recovery."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.state import StateReducer
from mcsk_ecosystem.storage import RunArchive, SaveBundle

if __package__:
    from .test_resident_information_lineage_contract import (
        _eligible_visual_sources,
        fresh_full_lineage_engine,
        full_lineage_material,
        information_message_groups,
        initial_material,
    )
else:
    from test_resident_information_lineage_contract import (
        _eligible_visual_sources,
        fresh_full_lineage_engine,
        full_lineage_material,
        information_message_groups,
        initial_material,
    )


def _source_event_id(engine: EcosystemEngine, message: dict) -> str:
    return (
        engine.state["resident_information"]["fact_sources"]
        [message["fact_source_id"]]["record"]["source_event_id"]
    )


def _eligible_expiry_message(engine: EcosystemEngine) -> dict:
    return min(
        (
            wrapper["record"]
            for wrapper in engine.state["resident_information"][
                "messages"
            ].values()
            if wrapper["record"]["expires_tick"] <= engine.current_tick
        ),
        key=lambda record: (record["expires_tick"], record["message_id"]),
    )


def _future_expiry_message(engine: EcosystemEngine) -> dict:
    return max(
        (
            wrapper["record"]
            for wrapper in engine.state["resident_information"][
                "messages"
            ].values()
            if wrapper["record"]["expires_tick"] > engine.current_tick
        ),
        key=lambda record: (record["expires_tick"], record["message_id"]),
    )


class ResidentInformationLineageLifecycleTests(unittest.TestCase):
    def test_expiry_is_explicit_historical_and_premature_expiry_is_rejected(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        premature = _future_expiry_message(engine)
        before = (sha256_json(engine.state), engine.journal.digest())
        with self.assertRaisesRegex(ContractViolation, "premature"):
            engine.record_resident_information_lifecycle(
                subject_kind="message",
                subject_id=premature["message_id"],
                transition="expire",
                reason_code="ttl-reached",
            )
        self.assertEqual((sha256_json(engine.state), engine.journal.digest()), before)

        message = _eligible_expiry_message(engine)
        lifecycle_event = engine.record_resident_information_lifecycle(
            subject_kind="message",
            subject_id=message["message_id"],
            transition="expire",
            reason_code="ttl-reached",
        )
        lifecycle = lifecycle_event["payload"]["lifecycle"]
        self.assertEqual(lifecycle["from_status"], "active")
        self.assertEqual(lifecycle["to_status"], "expired")
        self.assertEqual(lifecycle["expires_tick"], message["expires_tick"])
        self.assertEqual(
            engine.state["resident_information"]["subject_status"]
            [f"message:{message['message_id']}"],
            "expired",
        )
        self.assertEqual(
            engine.state["resident_information"]["lifecycle_history"][-1]
            ["record"],
            lifecycle,
        )

    def test_refutation_requires_an_independent_settled_counter_root(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        groups = information_message_groups(engine)
        subject = groups[0][0]
        same_root_event_id = _source_event_id(engine, subject)
        before = (sha256_json(engine.state), engine.journal.digest())
        with self.assertRaisesRegex(ContractViolation, "independent root"):
            engine.record_resident_information_lifecycle(
                subject_kind="message",
                subject_id=subject["message_id"],
                transition="refute",
                reason_code="same-root-is-not-counter-evidence",
                evidence_event_ids=(same_root_event_id,),
            )
        self.assertEqual((sha256_json(engine.state), engine.journal.digest()), before)

        counter_event_id = _source_event_id(engine, groups[1][0])
        event = engine.record_resident_information_lifecycle(
            subject_kind="message",
            subject_id=subject["message_id"],
            transition="refute",
            reason_code="independent-counter-fact",
            evidence_event_ids=(counter_event_id,),
        )
        lifecycle = event["payload"]["lifecycle"]
        self.assertEqual(lifecycle["to_status"], "refuted")
        self.assertEqual(lifecycle["evidence_event_ids"], [counter_event_id])
        self.assertNotEqual(
            subject["root_source_id"], groups[1][0]["root_source_id"]
        )

    def test_revision_retains_the_original_root_and_both_subjects(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        group = information_message_groups(engine)[0]
        old_message, new_message = group[0], group[1]
        event = engine.record_resident_information_lifecycle(
            subject_kind="message",
            subject_id=old_message["message_id"],
            transition="revise",
            reason_code="same-root-new-expression",
            new_subject_id=new_message["message_id"],
        )
        lifecycle = event["payload"]["lifecycle"]
        self.assertEqual(lifecycle["root_source_id"], old_message["root_source_id"])
        self.assertEqual(lifecycle["new_subject_id"], new_message["message_id"])
        self.assertEqual(lifecycle["to_status"], "revised")
        information = engine.state["resident_information"]
        self.assertIn(old_message["message_id"], information["messages"])
        self.assertIn(new_message["message_id"], information["messages"])
        self.assertEqual(
            information["subject_status"][f"message:{new_message['message_id']}"],
            "active",
        )

    def test_replacement_can_name_a_new_root_without_overwriting_history(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        groups = information_message_groups(engine)
        old_message = groups[1][0]
        new_message = groups[0][0]
        self.assertNotEqual(
            old_message["root_source_id"], new_message["root_source_id"]
        )
        event = engine.record_resident_information_lifecycle(
            subject_kind="message",
            subject_id=old_message["message_id"],
            transition="replace",
            reason_code="new-root-replacement",
            new_subject_id=new_message["message_id"],
        )
        lifecycle = event["payload"]["lifecycle"]
        self.assertEqual(lifecycle["to_status"], "replaced")
        self.assertEqual(lifecycle["new_subject_id"], new_message["message_id"])
        self.assertEqual(
            lifecycle["root_source_id"], old_message["root_source_id"]
        )
        self.assertIn(
            old_message["message_id"],
            engine.state["resident_information"]["messages"],
        )

    def test_terminal_unknown_cross_root_revision_and_cross_owner_private_refs_fail_closed(self) -> None:
        engine, metadata = fresh_full_lineage_engine()
        groups = information_message_groups(engine)
        relay_event = engine.journal.get(metadata["relay_event_ids"][0])
        relay = relay_event["payload"]["relay"]
        message = (
            engine.state["resident_information"]["messages"]
            [relay["predecessor_message_id"]]["record"]
        )
        engine.record_resident_information_lifecycle(
            subject_kind="message",
            subject_id=message["message_id"],
            transition="expire",
            reason_code="ttl-reached",
        )
        after_expiry = (sha256_json(engine.state), engine.journal.digest())
        later_signal = next(
            engine.journal.get(event_id)
            for event_id in metadata["signal_event_ids"]
            if engine.journal.get(event_id)["actor_id"] == relay["relay_actor_id"]
            and engine.journal.get(event_id)["tick"] > relay["relayed_tick"]
        )
        with self.assertRaisesRegex(ContractViolation, "no longer active"):
            engine.record_resident_information_relay(
                relay_actor_id=relay["relay_actor_id"],
                prior_receipt_event_id=relay["prior_receipt_event_id"],
                signal_emitted_event_id=later_signal["event_id"],
            )
        with self.assertRaisesRegex(ContractViolation, "terminal"):
            engine.record_resident_information_lifecycle(
                subject_kind="message",
                subject_id=message["message_id"],
                transition="refute",
                reason_code="late-counter-fact",
                evidence_event_ids=(_source_event_id(engine, groups[1][0]),),
            )
        with self.assertRaisesRegex(ContractViolation, "unknown"):
            engine.record_resident_information_lifecycle(
                subject_kind="message",
                subject_id="message:unknown",
                transition="expire",
                reason_code="unknown-subject",
            )
        active_old = next(
            record for record in groups[0] if record["message_id"] != message["message_id"]
        )
        active_other_root = next(
            record
            for record in groups[1]
            if record["message_id"] != message["message_id"]
        )
        with self.assertRaisesRegex(ContractViolation, "retain original root"):
            engine.record_resident_information_lifecycle(
                subject_kind="message",
                subject_id=active_old["message_id"],
                transition="revise",
                reason_code="illegal-root-reset",
                new_subject_id=active_other_root["message_id"],
            )
        p000_observation = engine.journal.get(
            metadata["observation_event_ids_by_actor"]["p000"][0]
        )["payload"]["observation"]
        p001_observation = engine.journal.get(
            metadata["observation_event_ids_by_actor"]["p001"][0]
        )["payload"]["observation"]
        with self.assertRaises(ContractViolation):
            engine.record_resident_information_lifecycle(
                subject_kind="observation",
                subject_id=p000_observation["observation_id"],
                transition="revise",
                reason_code="cross-owner-private-reference",
                new_subject_id=p001_observation["observation_id"],
            )
        self.assertEqual((sha256_json(engine.state), engine.journal.digest()), after_expiry)

    def test_full_replay_mid_snapshot_and_saved_checkpoint_restore_are_exact(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        groups = information_message_groups(engine)
        eligible = _eligible_expiry_message(engine)
        remaining_major = [
            record
            for record in groups[0]
            if record["message_id"] != eligible["message_id"]
        ]
        replacement_source = next(
            record
            for record in groups[1]
            if record["message_id"] != eligible["message_id"]
        )
        engine.record_resident_information_lifecycle(
            subject_kind="message",
            subject_id=eligible["message_id"],
            transition="expire",
            reason_code="ttl-reached",
        )
        engine.record_resident_information_lifecycle(
            subject_kind="message",
            subject_id=remaining_major[0]["message_id"],
            transition="refute",
            reason_code="independent-counter-fact",
            evidence_event_ids=(_source_event_id(engine, groups[1][0]),),
        )
        engine.record_resident_information_lifecycle(
            subject_kind="message",
            subject_id=remaining_major[1]["message_id"],
            transition="revise",
            reason_code="same-root-new-expression",
            new_subject_id=remaining_major[2]["message_id"],
        )
        engine.record_resident_information_lifecycle(
            subject_kind="message",
            subject_id=replacement_source["message_id"],
            transition="replace",
            reason_code="new-root-replacement",
            new_subject_id=remaining_major[2]["message_id"],
        )
        events = engine.journal.export()
        replay = EcosystemEngine.from_events(engine.config, events)
        self.assertEqual(replay.state, engine.state)
        self.assertEqual(replay.journal.digest(), engine.journal.digest())

        lifecycle_events = [
            event
            for event in events
            if event["kind"]
            in {
                "resident_information_public_lifecycle_recorded",
                "resident_information_subject_revised",
            }
        ]
        cut_sequence = lifecycle_events[1]["sequence"]
        prefix = events[: cut_sequence + 1]
        prefix_reducer = StateReducer.replay(prefix)
        resumed_reducer = StateReducer.from_verified_snapshot(
            prefix_reducer.snapshot(),
            sequence=cut_sequence,
            prior_events=prefix,
        )
        for event in events[cut_sequence + 1 :]:
            resumed_reducer.apply(event)
        self.assertEqual(resumed_reducer.snapshot(), engine.state)
        self.assertEqual(resumed_reducer.snapshot_hash(), engine.reducer.snapshot_hash())

        config, initial_events, _ = initial_material()
        continuous = EcosystemEngine.from_events(config, initial_events)
        third_source = _eligible_visual_sources(continuous, "p000")[2]
        continuous.capture_snapshot()
        with TemporaryDirectory() as temporary:
            archive = RunArchive(Path(temporary) / "p1-save-resume")
            archive.save_checkpoint(
                SaveBundle.from_runtime(
                    experiment_id="p1-information-save-resume",
                    version="test-v1",
                    hypothesis="P1 state and lineage survive a checkpoint",
                    variables={"goal": "P1"},
                    config=config,
                    journal=continuous.journal,
                    reducer=continuous.reducer,
                    snapshots=continuous.snapshots,
                    metadata={"goal": "P1"},
                )
            )
            resume_point = archive.resume()
            root = resume_point.journal.export()[0]
            restored = EcosystemEngine(
                config=config,
                journal=resume_point.journal,
                reducer=resume_point.reducer,
                root_event_id=root["event_id"],
                latest_time_event_id=root["event_id"],
            )
            restored.record_resident_information_visual_observation(
                observer_actor_id="p000",
                source_event_id=third_source["event_id"],
            )
            continuous.record_resident_information_visual_observation(
                observer_actor_id="p000",
                source_event_id=third_source["event_id"],
            )
        self.assertEqual(restored.state, continuous.state)
        self.assertEqual(
            restored.journal.canonical_bytes(),
            continuous.journal.canonical_bytes(),
        )


if __name__ == "__main__":
    unittest.main()
