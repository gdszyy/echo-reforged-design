from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from mcsk_ecosystem.analysis import compute_metrics
from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation, PrivacyViolation
from mcsk_ecosystem.model import default_config
from mcsk_ecosystem.service import (
    EcosystemObserverService,
    create_archive_service,
    create_service,
)
from mcsk_ecosystem.storage import RunArchive, SaveBundle


class EcosystemObserverServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = EcosystemEngine.create()
        self.engine.advance(5)
        self.service = EcosystemObserverService(self.engine)

    def commitment(self) -> tuple[int, str, str]:
        return (
            self.engine.current_tick,
            self.engine.journal.digest(),
            sha256_json(self.engine.state),
        )

    def test_zero_argument_factory_and_protocol_surface(self) -> None:
        service = create_service()
        self.assertIsInstance(service, EcosystemObserverService)
        for name in (
            "world_summary",
            "world_story",
            "people",
            "person_story",
            "timeline",
            "slice_view",
            "event_detail",
            "compare",
            "control",
        ):
            self.assertTrue(callable(getattr(service, name)))

    def test_all_read_models_are_replay_based_and_do_not_mutate_live_state(self) -> None:
        before = self.commitment()
        world = self.service.world_summary(3)
        story = self.service.world_story(3)
        people = self.service.people(3)
        person = self.service.person_story("p000", 3)
        timeline = self.service.timeline(1, 3)
        point = self.service.slice_view(3, None)
        window = self.service.slice_view(None, (1, 3))
        comparison = self.service.compare(
            {"experiment_id": None, "seed": None, "tick": 3},
            {"experiment_id": "live", "seed": self.engine.config["seed"], "tick": 3},
        )
        self.assertEqual(self.commitment(), before)

        self.assertEqual(world["as_of_tick"], 3)
        self.assertEqual(world["metrics"]["as_of_tick"], 3)
        self.assertEqual(story["as_of_tick"], 3)
        self.assertEqual(len(people["people"]), self.engine.config["actor_count"])
        self.assertEqual(person["audience"]["viewer_id"], "p000")
        self.assertTrue(all(1 <= event["tick"] <= 3 for event in timeline["events"]))
        self.assertEqual(point["slice_kind"], "point")
        self.assertEqual(window["slice_kind"], "window")
        self.assertTrue(comparison["equivalent"])

    def test_story_and_statistics_expose_real_drilldown_ids(self) -> None:
        known = {event["event_id"] for event in self.engine.journal.export()}
        for result in (
            self.service.world_summary(5),
            self.service.world_story(5),
            self.service.people(5),
            self.service.person_story("p000", 5),
            self.service.slice_view(5, None),
        ):
            self.assertIn("drilldown_event_ids", result)
            self.assertTrue(set(result["drilldown_event_ids"]).issubset(known))
        for sentence in self.service.world_story(5)["sentences"]:
            for event_id in sentence["event_ids"]:
                detail = self.service.event_detail(event_id, "audit")
                self.assertEqual(detail["requested_event"]["event_id"], event_id)
        for sentence in self.service.person_story("p000", 5)["sentences"]:
            for event_id in sentence["event_ids"]:
                detail = self.service.event_detail(event_id, "subject:p000")
                self.assertEqual(detail["requested_event"]["event_id"], event_id)

    def test_audit_and_subject_private_views_are_explicitly_separated(self) -> None:
        events = self.engine.journal.export()
        p000_private = next(
            event
            for event in events
            if event["scope"] == "private" and event["owner_actor_id"] == "p000"
        )
        p001_private = next(
            event
            for event in events
            if event["scope"] == "private" and event["owner_actor_id"] == "p001"
        )

        audit = self.service.event_detail(p001_private["event_id"], "audit")
        self.assertEqual(audit["viewer"]["mode"], "audit")
        self.assertEqual(
            audit["requested_event"]["truth_class"],
            "subject_private_record_visible_to_audit",
        )
        own = self.service.event_detail(p000_private["event_id"], "subject:p000")
        self.assertEqual(own["requested_event"]["visibility_basis"], "subject_record")
        self.assertFalse(own["redaction"]["other_subject_private_payloads_embedded"])
        with self.assertRaises(PrivacyViolation):
            self.service.event_detail(p001_private["event_id"], "subject:p000")

        serialized = repr(own)
        self.assertNotIn(p001_private["event_hash"], serialized)
        self.assertNotIn(repr(p001_private["payload"]), serialized)

    def test_observed_world_fact_returns_projection_not_authoritative_payload(self) -> None:
        events = self.engine.journal.export()
        observation = next(
            event
            for event in events
            if event["kind"] == "observation_recorded" and event["owner_actor_id"] == "p000"
        )
        root_id = events[0]["event_id"]
        self.assertIn(root_id, observation["payload"]["observed_event_ids"])
        detail = self.service.event_detail(observation["event_id"], "subject:p000")
        requested = next(
            event for event in detail["causal_trace"]["events"] if event["event_id"] == root_id
        )
        self.assertEqual(requested["visibility_basis"], "observed_world_fact")
        self.assertIsNone(requested["actor_id"])
        self.assertTrue(requested["payload"]["raw_world_payload_redacted"])
        self.assertNotIn("actors", requested["payload"])
        self.assertNotIn("accounts", requested["payload"])
        self.assertTrue(requested["payload"]["subject_observation_projections"])
        self.assertFalse(detail["redaction"]["unobserved_world_payloads_embedded"])
        # Directly querying the tick-0 fact cannot use the later tick-1
        # observation as retroactive authorization.
        with self.assertRaises(PrivacyViolation):
            self.service.event_detail(root_id, "subject:p000")
        anchored = self.service.event_detail(
            root_id,
            "subject:p000",
            knowledge_anchor_event_id=observation["event_id"],
        )
        self.assertEqual(
            anchored["requested_event"]["visibility_basis"],
            "observed_world_fact",
        )
        self.assertTrue(
            anchored["requested_event"]["payload"]["raw_world_payload_redacted"]
        )
        self.assertEqual(
            anchored["knowledge_anchor"]["event_id"],
            observation["event_id"],
        )
        with self.assertRaises(ContractViolation):
            self.service.event_detail(
                root_id,
                "audit",
                knowledge_anchor_event_id=observation["event_id"],
            )
        other_subject_anchor = next(
            event
            for event in events
            if event["scope"] == "private"
            and event["owner_actor_id"] == "p001"
        )
        with self.assertRaises(PrivacyViolation):
            self.service.event_detail(
                root_id,
                "subject:p000",
                knowledge_anchor_event_id=other_subject_anchor["event_id"],
            )

    def test_hidden_source_transfer_never_leaks_through_person_story_or_drilldown(self) -> None:
        config = default_config(seed=77, actor_count=2)
        config["source_identity_visible"] = False
        engine = EcosystemEngine.create(config)
        engine.advance(1)
        # A controlled, settled transfer to p001 becomes a world fact.  p001
        # then takes a turn and records only the policy-filtered perception.
        transfer = engine.settle_environment_transfer(
            source_account_id="acct:p000",
            destination_account_id="acct:p001",
            resource="food",
            amount=1,
        )
        engine.advance(1)
        service = EcosystemObserverService(engine)

        transfer_id = transfer["fact_event_id"]
        observation = next(
            event
            for event in engine.journal.export()
            if event["kind"] == "observation_recorded"
            and event["owner_actor_id"] == "p001"
            and transfer_id in event["payload"]["observed_event_ids"]
        )
        detail = service.event_detail(observation["event_id"], "subject:p001")
        transfer_dto = next(
            event
            for event in detail["causal_trace"]["events"]
            if event["event_id"] == transfer_id
        )
        self.assertEqual(transfer_dto["visibility_basis"], "observed_world_fact")
        self.assertTrue(transfer_dto["payload"]["raw_world_payload_redacted"])
        self.assertNotIn("acct:p000", repr(transfer_dto))
        with self.assertRaises(PrivacyViolation):
            service.event_detail(transfer_id, "subject:p001")
        story = service.person_story("p001", engine.current_tick)
        self.assertNotIn("acct:p000", story["text"])
        self.assertTrue(
            all(sentence["event_ids"] != [transfer_id] for sentence in story["sentences"])
        )

    def test_only_positive_advance_can_mutate(self) -> None:
        before = self.commitment()
        for action in ("seek", "play", "pause", "speed"):
            with self.assertRaises(ContractViolation):
                self.service.control(action, 1)
            self.assertEqual(self.commitment(), before)
        with self.assertRaises(ContractViolation):
            self.service.control("advance", 0)
        self.assertEqual(self.commitment(), before)

        result = self.service.control("advance", 2)
        self.assertEqual(result["from_tick"], 5)
        self.assertEqual(result["tick"], 7)
        self.assertEqual(self.engine.current_tick, 7)

    def test_future_as_of_and_unavailable_world_truth_fail_closed(self) -> None:
        with self.assertRaises(ContractViolation):
            self.service.world_summary(6)
        # Select a world fact that was neither authored nor observed by p000;
        # a guessed event ID must not reveal it.
        events = self.engine.journal.export()
        p000_observed = {
            event_id
            for event in events
            if event["kind"] == "observation_recorded"
            and event["owner_actor_id"] == "p000"
            for event_id in event["payload"]["observed_event_ids"]
        }
        inaccessible = next(
            event
            for event in reversed(events)
            if event["scope"] == "world"
            and event["actor_id"] != "p000"
            and event["event_id"] not in p000_observed
        )
        with self.assertRaises(PrivacyViolation):
            self.service.event_detail(inaccessible["event_id"], "subject:p000")

    def test_verified_archive_is_replayable_and_read_only_by_default(self) -> None:
        metrics = compute_metrics(self.engine.journal, self.engine.reducer)
        bundle = SaveBundle.from_runtime(
            experiment_id="E-test-service",
            version="1",
            hypothesis="observer archive replay",
            variables={"ticks": 5},
            config=self.engine.config,
            journal=self.engine.journal,
            reducer=self.engine.reducer,
            snapshots=self.engine.snapshots,
            metrics=metrics,
            evidence={"event_ids": [self.engine.journal.export()[-1]["event_id"]]},
            report="# Service archive test\n",
        )
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "run"
            RunArchive(archive_path).write(bundle)
            service = create_archive_service(archive_path)
            summary = service.world_summary(3)
            self.assertEqual(summary["run"]["experiment_id"], "E-test-service")
            self.assertEqual(summary["as_of_tick"], 3)
            with self.assertRaises(ContractViolation):
                service.control("advance", 1)


if __name__ == "__main__":
    unittest.main()
