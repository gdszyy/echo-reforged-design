from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json, strict_json_loads
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation, ReplayViolation
from mcsk_ecosystem.journal import EventJournal, MAX_TICK
from mcsk_ecosystem.model import build_initial_payload, default_civilization_config, default_config


class CanonicalAndJournalTests(unittest.TestCase):
    def test_strict_json_rejects_duplicates_and_non_finite_numbers(self) -> None:
        with self.assertRaises(ValueError):
            strict_json_loads('{"a":1,"a":2}')
        with self.assertRaises(ValueError):
            strict_json_loads('{"a":NaN}')

    def test_same_seed_is_byte_deterministic_and_replay_equivalent(self) -> None:
        left = EcosystemEngine.create()
        right = EcosystemEngine.create()
        no_copy = EcosystemEngine.create()
        left.advance(80, snapshot_interval=20)
        right.advance(80, snapshot_interval=20)
        no_copy._advance_in_place(
            80, snapshot_interval=20, capture_snapshots=False
        )

        self.assertEqual(left.journal.canonical_bytes(), right.journal.canonical_bytes())
        self.assertEqual(left.journal.canonical_bytes(), no_copy.journal.canonical_bytes())
        self.assertEqual(left.snapshots, right.snapshots)
        self.assertEqual(left.reducer.snapshot_hash(), right.reducer.snapshot_hash())
        self.assertEqual(left.reducer.snapshot_hash(), no_copy.reducer.snapshot_hash())
        self.assertEqual(len(no_copy.snapshots), 1)
        exported = left.journal.export()
        self.assertEqual(
            left.journal.export_kind("time_advanced"),
            [event for event in exported if event["kind"] == "time_advanced"],
        )
        indexed_kinds = {"time_advanced", "action_settled"}
        self.assertEqual(
            left.journal.export_kinds(indexed_kinds),
            [event for event in exported if event["kind"] in indexed_kinds],
        )
        self.assertEqual(
            left.journal.export_tick(20),
            [event for event in exported if event["tick"] == 20],
        )
        self.assertEqual(
            left.journal.export_tick(20, kinds=indexed_kinds),
            [
                event
                for event in exported
                if event["tick"] == 20 and event["kind"] in indexed_kinds
            ],
        )

        replayed = EcosystemEngine.from_events(left.config, exported)
        self.assertEqual(left.reducer.snapshot_hash(), replayed.reducer.snapshot_hash())
        self.assertEqual(left.journal.head_hash, replayed.journal.head_hash)

    def test_different_seed_changes_root_and_run_digest(self) -> None:
        left = EcosystemEngine.create(default_config(seed=1))
        right = EcosystemEngine.create(default_config(seed=2))
        left.advance(10)
        right.advance(10)
        self.assertNotEqual(left.journal.digest(), right.journal.digest())
        self.assertNotEqual(left.reducer.snapshot_hash(), right.reducer.snapshot_hash())

    def test_tampered_replay_and_out_of_range_tick_fail_closed(self) -> None:
        engine = EcosystemEngine.create()
        engine.advance(3)
        events = engine.journal.export()
        events[-1]["payload"]["reason"] = "tampered"
        with self.assertRaises((ContractViolation, ReplayViolation)):
            EventJournal.replay(events, cycle_ticks=engine.config["cycle_ticks"])

        with self.assertRaises(ContractViolation):
            engine.journal.append(
                tick=MAX_TICK + 1,
                phase="time",
                kind="time_advanced",
                actor_id="system:clock",
                scope="world",
                parent_event_ids=[engine.latest_time_event_id],
                payload={"to_tick": MAX_TICK + 1},
            )

    def test_payload_cannot_claim_undeclared_observation_evidence(self) -> None:
        engine = EcosystemEngine.create()
        engine.advance(1)
        boundary = next(event for event in engine.journal.events if event["kind"] == "decision_boundary_opened")
        with self.assertRaises(ContractViolation):
            engine.journal.append(
                tick=engine.current_tick,
                phase="observe",
                kind="observation_recorded",
                actor_id=boundary["actor_id"],
                scope="private",
                owner_actor_id=boundary["actor_id"],
                parent_event_ids=[boundary["event_id"], engine.root_event_id],
                payload={
                    "observed_event_ids": ["not-a-parent"],
                    "projection": {},
                    "perception_mode": "invalid-probe",
                },
            )

    def test_unknown_event_kind_is_rejected_before_it_can_be_silently_ignored(self) -> None:
        engine = EcosystemEngine.create()
        with self.assertRaisesRegex(ContractViolation, "unknown event kind"):
            engine.journal.append(
                tick=engine.current_tick,
                phase="fact",
                kind="invented_social_fact",
                actor_id="system:world",
                scope="world",
                parent_event_ids=[engine.root_event_id],
                payload={},
            )

    def test_physical_seed_is_system_owned_tick_zero_and_single_use(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        seeded = next(
            event
            for event in engine.journal.events
            if event["kind"] == "physical_object_seeded"
        )
        common = {
            "tick": 0,
            "phase": "initial",
            "kind": "physical_object_seeded",
            "scope": "world",
            "parent_event_ids": [engine.root_event_id],
            "payload": deepcopy(seeded["payload"]),
            "location_id": seeded["location_id"],
        }
        with self.assertRaisesRegex(ContractViolation, "system:world"):
            engine.journal.append(actor_id="p003", **common)
        with self.assertRaisesRegex(ContractViolation, "only once"):
            engine.journal.append(actor_id="system:world", **common)
        with self.assertRaisesRegex(ContractViolation, "phase initial"):
            engine.journal.append(
                actor_id="system:world",
                **{**common, "phase": "fact"},
            )

    def test_restore_rejects_a_root_that_is_not_the_exact_config_initial_state(self) -> None:
        config = default_config()
        payload = build_initial_payload(config)
        payload["actors"][0]["location_id"] = "field"
        journal = EventJournal(cycle_ticks=config["cycle_ticks"])
        journal.append(
            tick=0,
            phase="initial",
            kind="world_initialized",
            actor_id="system:world",
            scope="world",
            parent_event_ids=[],
            payload=payload,
        )
        with self.assertRaisesRegex(ContractViolation, "root does not exactly match"):
            EcosystemEngine.from_events(config, journal.export())

    def test_selection_must_be_member_of_generated_candidate_set(self) -> None:
        engine = EcosystemEngine.create()
        engine.advance(1)
        generated = next(event for event in engine.journal.events if event["kind"] == "candidates_generated")
        bogus = deepcopy(generated["payload"]["candidates"][0])
        bogus["signature"] = "not-generated"
        with self.assertRaises(ContractViolation):
            engine.journal.append(
                tick=engine.current_tick,
                phase="select",
                kind="candidate_selected",
                actor_id=generated["actor_id"],
                scope="private",
                owner_actor_id=generated["owner_actor_id"],
                parent_event_ids=[generated["event_id"]],
                payload={
                    "decision_id": generated["payload"]["decision_id"],
                    "candidate": bogus,
                    "unselected_signatures": [],
                    "choice_key_hex": "0" * 16,
                },
            )

    def test_one_candidate_set_cannot_be_selected_twice(self) -> None:
        engine = EcosystemEngine.create()
        engine.advance(1)
        selection = next(event for event in engine.journal.events if event["kind"] == "candidate_selected")
        with self.assertRaisesRegex(ContractViolation, "only once"):
            engine.journal.append(
                tick=selection["tick"],
                phase="select",
                kind="candidate_selected",
                actor_id=selection["actor_id"],
                scope="private",
                owner_actor_id=selection["owner_actor_id"],
                parent_event_ids=list(selection["parent_event_ids"]),
                payload=deepcopy(selection["payload"]),
                location_id=selection["location_id"],
            )

    def test_private_lineage_cannot_cross_subjects(self) -> None:
        engine = EcosystemEngine.create()
        engine.advance(2)
        observation = next(event for event in engine.journal.events if event["kind"] == "observation_recorded")
        other = next(actor_id for actor_id in engine.state["actors"] if actor_id != observation["owner_actor_id"])
        with self.assertRaises(ContractViolation):
            engine.journal.append(
                tick=engine.current_tick,
                phase="interpret",
                kind="interpretation_formed",
                actor_id=other,
                scope="private",
                owner_actor_id=other,
                parent_event_ids=[observation["event_id"]],
                payload={
                    "observation_event_id": observation["event_id"],
                    "interpreted_value": "forbidden",
                },
            )

    def test_rejected_settlement_cannot_mutate_world(self) -> None:
        config = default_civilization_config()
        door = next(
            item for item in config["civilization"]["objects"]
            if item["object_id"] == "object:cedar-door"
        )
        door["open"] = False
        door["locked"] = True
        engine = EcosystemEngine.create(config)
        runtime = engine.civilization
        assert runtime is not None
        result = runtime.decide(
            "p003", {"kind": "space_entry", "target_id": "space:cedar-house"}
        )
        self.assertEqual(result["status"], "REJECTED")
        attempt = engine.journal.get(result["attempt_event_id"])
        rejected = engine.journal.get(result["settlement_event_id"])
        with self.assertRaises(ContractViolation):
            engine.journal.append(
                tick=rejected["tick"],
                phase="fact",
                kind="resource_transferred",
                actor_id=attempt["actor_id"],
                scope="world",
                parent_event_ids=[rejected["event_id"]],
                payload={
                    "resource": "food",
                    "source_account_id": "acct:p000",
                    "destination_account_id": "sink:consumed",
                    "amount": 1,
                    "source_before": 1,
                    "source_after": 0,
                    "destination_before": 0,
                    "destination_after": 1,
                    "operation_domain": "negative-test",
                },
            )

    def test_settlement_status_and_primary_fact_are_bound_to_the_attempt(self) -> None:
        engine = EcosystemEngine.create()
        engine.advance(1)
        attempt = next(event for event in engine.journal.events if event["kind"] == "action_attempted")
        inverted_status = "REJECTED" if attempt["payload"]["feasible_at_attempt"] else "COMPLETED"
        with self.assertRaisesRegex(ContractViolation, "contradicts feasibility"):
            engine.journal.append(
                tick=attempt["tick"],
                phase="settle",
                kind="action_settled",
                actor_id=attempt["actor_id"],
                scope="world",
                parent_event_ids=[attempt["event_id"]],
                payload={
                    "decision_id": attempt["payload"]["decision_id"],
                    "candidate_signature": attempt["payload"]["candidate_signature"],
                    "operation": attempt["payload"]["operation"],
                    "status": inverted_status,
                    "reason": "negative-test",
                    "physical_commitment": deepcopy(attempt["payload"]["physical_commitment"]),
                    "body_effect_commitments": deepcopy(attempt["payload"]["body_effect_commitments"]),
                },
            )

        completed = next(
            event
            for event in engine.journal.events
            if event["kind"] == "action_settled" and event["payload"]["status"] == "COMPLETED"
        )
        wrong_kind = (
            "object_relocated"
            if completed["payload"]["operation"] not in {"pick_up_object", "place_object"}
            else "actor_moved"
        )
        with self.assertRaisesRegex(ContractViolation, "no-effect operation|mutation kind differs"):
            engine.journal.append(
                tick=completed["tick"],
                phase="fact",
                kind=wrong_kind,
                actor_id=completed["actor_id"],
                scope="world",
                parent_event_ids=[completed["event_id"]],
                payload={},
            )


class EcologyChainTests(unittest.TestCase):
    def test_physical_capacity_produces_birth_and_care_event_chains(self) -> None:
        config = default_config(actor_count=7)
        config["rules"].update(
            {
                "birth_interval_ticks": 1,
                "birth_population_ceiling": 8,
                "consume_interval_ticks": 10,
                "maturity_age_ticks": 50,
                "maximum_age_ticks": 1000,
            }
        )
        config["initial_stocks"]["dependent_actor_food"] = 0
        engine = EcosystemEngine.create(config)
        engine.advance(24, snapshot_interval=8)
        events = engine.journal.export()

        births = [event for event in events if event["kind"] == "actor_born"]
        care_transfers = [
            event
            for event in events
            if event["kind"] == "resource_transferred"
            and event["payload"]["source_account_id"].startswith("acct:")
            and event["payload"]["destination_account_id"].startswith("acct:")
        ]
        self.assertTrue(births)
        self.assertTrue(care_transfers)
        for event in births + care_transfers:
            trace = engine.journal.trace(event["event_id"])
            self.assertIn("lifecycle_settled" if event["kind"] == "actor_born" else "action_settled", {
                item["kind"] for item in trace["events"]
            })

        replayed = EcosystemEngine.from_events(config, events)
        self.assertEqual(sha256_json(engine.state), sha256_json(replayed.state))


if __name__ == "__main__":
    unittest.main()
