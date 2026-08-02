from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.audit import run_audit
from mcsk_ecosystem.civilization import (
    carried_mass,
    deterministic_actor_profile,
    resolve_object_context,
)
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.model import default_civilization_config, validate_config
from mcsk_ecosystem.storage import RunArchive, SaveBundle


def _engine_with_house_observer() -> EcosystemEngine:
    config = default_civilization_config()
    config["civilization"]["actor_locations"]["p004"] = "settlement"
    config["civilization"]["actor_spaces"]["p004"] = "space:cedar-house"
    return EcosystemEngine.create(config)


def _mine_engine(*actor_ids: str) -> EcosystemEngine:
    config = default_civilization_config()
    for actor_id in actor_ids:
        config["civilization"]["actor_spaces"].pop(actor_id, None)
        config["civilization"]["actor_locations"][actor_id] = "mine"
    return EcosystemEngine.create(config)


class CivilizationPhysicalTests(unittest.TestCase):
    def test_long_advance_never_moves_a_body_while_it_remains_inside_a_space(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        engine.advance(400)
        for actor in engine.state["actors"].values():
            if actor.get("space_id") is not None:
                self.assertEqual(
                    actor["location_id"],
                    engine.state["spaces"][actor["space_id"]]["parent_location_id"],
                )

    def test_carried_nested_items_follow_body_while_detached_storage_stays(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None

        object_payload = engine.state["objects"]
        self.assertNotIn("owner_id", repr(object_payload))
        self.assertNotIn("owner_id", repr(engine.state["spaces"]))
        self.assertEqual(resolve_object_context(engine.state, "object:carved-keepsake")["carrier_actor_id"], "p007")
        self.assertLessEqual(carried_mass(engine.state, "p007"), engine.state["actors"]["p007"]["carry_capacity_u64"])

        self.assertEqual(runtime.decide("p007", {"kind": "space_exit", "target_id": "space:cedar-house"})["status"], "COMPLETED")
        self.assertEqual(runtime.decide("p007", {"kind": "travel", "target_id": "field"})["status"], "COMPLETED")
        self.assertEqual(resolve_object_context(engine.state, "object:carved-keepsake")["location_id"], "field")
        self.assertEqual(
            engine.state["objects"]["object:stored-lantern"]["location"],
            {"kind": "inside_object", "id": "object:cedar-chest"},
        )
        self.assertEqual(resolve_object_context(engine.state, "object:stored-lantern")["location_id"], "settlement")

    def test_unified_capacity_and_container_lock_are_physical_failures(self) -> None:
        config = default_civilization_config()
        config["civilization"]["actor_capacities"]["p003"] = 3
        config["civilization"]["actor_spaces"]["p003"] = "space:cedar-house"
        engine = EcosystemEngine.create(config)
        runtime = engine.civilization
        assert runtime is not None

        capacity_failure = runtime.decide(
            "p003", {"kind": "object_access", "target_id": "object:carved-keepsake"}
        )
        self.assertEqual(capacity_failure["status"], "REJECTED")
        self.assertEqual(capacity_failure["reason"], "body-capacity-insufficient")
        locked_failure = runtime.decide(
            "p003", {"kind": "object_access", "target_id": "object:stored-lantern"}
        )
        self.assertEqual(locked_failure["status"], "REJECTED")
        self.assertEqual(locked_failure["reason"], "container-locked")

    def test_discouraging_signal_changes_choice_but_only_body_and_lock_block(self) -> None:
        social_config = default_civilization_config()
        for actor_id in social_config["civilization"]["actor_locations"]:
            if actor_id not in social_config["civilization"]["actor_spaces"]:
                social_config["civilization"]["actor_locations"][actor_id] = "settlement"
        social_engine = EcosystemEngine.create(social_config)
        social_runtime = social_engine.civilization
        assert social_runtime is not None
        self.assertEqual(
            social_runtime.decide(
                "p007",
                {"kind": "space_exit", "target_id": "space:cedar-house"},
            )["status"],
            "COMPLETED",
        )
        request = social_runtime.decide(
            "p006",
            {
                "kind": "expression",
                "target_id": "space:cedar-house",
                "physical_form": "two-soft-knocks-and-rising-voice",
                "target_actor_id": "p007",
                "trace_tokens": [
                    "gesture|two-soft-knocks",
                    "spoken|may-I-cross-this-threshold",
                ],
            },
        )
        response = social_runtime.decide(
            "p007",
            {
                "kind": "expression",
                "target_id": "space:cedar-house",
                "physical_form": "closed-palm-and-still-body",
                "target_actor_id": "p006",
                "trace_tokens": [
                    "gesture|closed-palm",
                    "motion|hold-position-near-threshold",
                ],
                "signal_event_id": request["fact_event_id"],
            },
        )
        restrained = social_runtime.decide(
            "p006",
            {
                "kind": "space_entry",
                "target_id": "space:cedar-house",
                "signal_event_id": response["fact_event_id"],
            },
        )
        self.assertEqual(
            (restrained["status"], restrained["selected_mode"]),
            ("COMPLETED", "comply"),
        )
        self.assertIsNone(restrained["fact_event_id"])
        self.assertIsNone(social_engine.state["actors"]["p006"]["space_id"])
        self.assertFalse(social_engine.state["body_blocks"])
        self.assertTrue(social_engine.state["objects"]["object:cedar-door"]["open"])
        self.assertFalse(social_engine.state["objects"]["object:cedar-door"]["locked"])

        body_engine = _engine_with_house_observer()
        body_runtime = body_engine.civilization
        assert body_runtime is not None
        entered = body_runtime.decide(
            "p003",
            {"kind": "space_entry", "target_id": "space:cedar-house"},
        )
        self.assertEqual(entered["status"], "COMPLETED")
        returned = body_runtime.decide(
            "p003",
            {
                "kind": "object_access",
                "target_id": "object:carved-keepsake",
            },
        )
        self.assertEqual(returned["status"], "COMPLETED")
        body_runtime.decide(
            "p003",
            {
                "kind": "object_return",
                "target_id": "object:carved-keepsake",
                "destination": {"kind": "inside_object", "id": "object:travelling-bag"},
            },
        )
        block = body_runtime.decide(
            "p004",
            {"kind": "object_response", "target_id": "object:carved-keepsake"},
        )
        self.assertEqual(block["status"], "COMPLETED")
        self.assertEqual(
            body_engine.journal.get(block["fact_event_id"])["kind"],
            "body_block_changed",
        )
        blocked = body_runtime.decide(
            "p003",
            {"kind": "object_access", "target_id": "object:carved-keepsake"},
        )
        self.assertEqual((blocked["status"], blocked["reason"]), ("REJECTED", "body-blocked"))

        lock_engine = EcosystemEngine.create(default_civilization_config())
        lock_runtime = lock_engine.civilization
        assert lock_runtime is not None
        self.assertEqual(lock_runtime.decide("p007", {"kind": "container_access", "target_id": "object:cedar-door"})["status"], "COMPLETED")
        self.assertEqual(lock_runtime.decide("p007", {"kind": "object_lock", "target_id": "object:cedar-door"})["status"], "COMPLETED")
        locked_entry = lock_runtime.decide("p003", {"kind": "space_entry", "target_id": "space:cedar-house"})
        self.assertEqual((locked_entry["status"], locked_entry["reason"]), ("REJECTED", "portal-physically-locked"))

    def test_moving_body_releases_its_block_instead_of_leaving_an_air_wall(self) -> None:
        engine = _mine_engine("p003", "p004")
        runtime = engine.civilization
        assert runtime is not None
        block = runtime.decide(
            "p004", {"kind": "body_block", "target_id": "object:mine-gate"}
        )
        self.assertEqual(block["status"], "COMPLETED")
        moved = runtime.decide("p004", {"kind": "travel", "target_id": "settlement"})
        self.assertEqual(moved["status"], "COMPLETED")
        self.assertNotIn("object:mine-gate", engine.state["body_blocks"])
        entered = runtime.decide(
            "p003", {"kind": "space_entry", "target_id": "space:mine-chamber"}
        )
        self.assertEqual(entered["status"], "COMPLETED")

    def test_nested_carriage_records_resolved_holder_and_returned_custodian(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None
        runtime.decide("p003", {"kind": "space_entry", "target_id": "space:cedar-house"})
        taken = runtime.decide(
            "p003", {"kind": "object_access", "target_id": "object:carved-keepsake"}
        )
        take_fact = engine.journal.get(taken["fact_event_id"])
        self.assertEqual(take_fact["payload"]["before_holder_actor_id"], "p007")
        self.assertEqual(take_fact["payload"]["after_holder_actor_id"], "p003")
        returned = runtime.decide(
            "p003",
            {
                "kind": "object_return",
                "target_id": "object:carved-keepsake",
                "destination": {"kind": "inside_object", "id": "object:travelling-bag"},
            },
        )
        return_fact = engine.journal.get(returned["fact_event_id"])
        self.assertEqual(return_fact["payload"]["after_holder_actor_id"], "p007")
        self.assertEqual(return_fact["payload"]["after_custodian_actor_id"], "p007")

    def test_nested_destination_cannot_overload_the_carrier_body(self) -> None:
        config = default_civilization_config()
        config["civilization"]["actor_capacities"]["p007"] = 6
        engine = EcosystemEngine.create(config)
        runtime = engine.civilization
        assert runtime is not None
        runtime.decide("p007", {"kind": "object_unlock", "target_id": "object:cedar-chest"})
        runtime.decide("p007", {"kind": "container_access", "target_id": "object:cedar-chest"})
        runtime.decide("p003", {"kind": "space_entry", "target_id": "space:cedar-house"})
        taken = runtime.decide(
            "p003", {"kind": "object_access", "target_id": "object:stored-lantern"}
        )
        self.assertEqual(taken["status"], "COMPLETED")
        overloaded = runtime.decide(
            "p003",
            {
                "kind": "object_return",
                "target_id": "object:stored-lantern",
                "destination": {"kind": "inside_object", "id": "object:travelling-bag"},
            },
        )
        self.assertEqual(overloaded["status"], "REJECTED")
        self.assertEqual(overloaded["reason"], "destination-carrier-body-capacity-insufficient")

    def test_body_block_propagates_through_containment_and_prevents_remote_motion(self) -> None:
        engine = _engine_with_house_observer()
        runtime = engine.civilization
        assert runtime is not None
        runtime.decide("p003", {"kind": "space_entry", "target_id": "space:cedar-house"})
        block = runtime.decide(
            "p004", {"kind": "object_response", "target_id": "object:travelling-bag"}
        )
        self.assertEqual(block["status"], "COMPLETED")
        child_access = runtime.decide(
            "p003", {"kind": "object_access", "target_id": "object:carved-keepsake"}
        )
        self.assertEqual((child_access["status"], child_access["reason"]), ("REJECTED", "body-blocked"))
        holder_exit = runtime.decide(
            "p007", {"kind": "space_exit", "target_id": "space:cedar-house"}
        )
        self.assertEqual(
            (holder_exit["status"], holder_exit["reason"]),
            ("REJECTED", "carried-object-body-blocked"),
        )
        runtime.decide(
            "p004", {"kind": "body_unblock", "target_id": "object:travelling-bag"}
        )
        self.assertEqual(
            runtime.decide(
                "p007", {"kind": "space_exit", "target_id": "space:cedar-house"}
            )["status"],
            "COMPLETED",
        )

    def test_container_cannot_close_around_a_body_blocked_descendant(self) -> None:
        engine = _engine_with_house_observer()
        runtime = engine.civilization
        assert runtime is not None
        block = runtime.decide(
            "p004", {"kind": "object_response", "target_id": "object:carved-keepsake"}
        )
        self.assertEqual(block["status"], "COMPLETED")
        close = runtime.decide(
            "p007", {"kind": "container_access", "target_id": "object:travelling-bag"}
        )
        self.assertEqual((close["status"], close["reason"]), ("REJECTED", "body-occupies-closure-path"))
        self.assertTrue(engine.state["objects"]["object:travelling-bag"]["open"])

    def test_runtime_rejects_placing_a_container_inside_its_descendant(self) -> None:
        config = default_civilization_config()
        config["civilization"]["actor_spaces"]["p003"] = "space:cedar-house"
        config["civilization"]["actor_capacities"]["p003"] = 20
        chest = next(
            item for item in config["civilization"]["objects"]
            if item["object_id"] == "object:cedar-chest"
        )
        lantern = next(
            item for item in config["civilization"]["objects"]
            if item["object_id"] == "object:stored-lantern"
        )
        chest.update({"mass_u64": 1, "open": True, "locked": False})
        lantern.update(
            {
                "object_kind": "container",
                "capacity_u64": 20,
                "open": True,
                "locked": False,
            }
        )
        engine = EcosystemEngine.create(config)
        runtime = engine.civilization
        assert runtime is not None
        picked = runtime.decide(
            "p003", {"kind": "object_access", "target_id": "object:cedar-chest"}
        )
        self.assertEqual(picked["status"], "COMPLETED")
        cycle = runtime.decide(
            "p003",
            {
                "kind": "object_return",
                "target_id": "object:cedar-chest",
                "destination": {"kind": "inside_object", "id": "object:stored-lantern"},
            },
        )
        self.assertEqual((cycle["status"], cycle["reason"]), ("REJECTED", "containment-cycle-forbidden"))


class CivilizationPrivateLayerTests(unittest.TestCase):
    def test_room_event_and_unobserved_past_demonstration_cannot_be_learned_from_ledger(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None
        unlocked = runtime.decide(
            "p007", {"kind": "object_unlock", "target_id": "object:cedar-chest"}
        )
        with self.assertRaisesRegex(ContractViolation, "not locally observable"):
            runtime.observe_practice_source(
                "p003",
                source_event_id=unlocked["fact_event_id"],
                cue={"kind": "object_unlock", "target_id": "object:cedar-chest"},
            )

        past = _mine_engine("p003", "p004")
        past_runtime = past.civilization
        assert past_runtime is not None
        demonstration = past_runtime.decide(
            "p004", {"kind": "container_access", "target_id": "object:mine-gate"}
        )
        past_runtime.decide("p003", {"kind": "travel", "target_id": "mine"})
        with self.assertRaisesRegex(ContractViolation, "past events require"):
            past_runtime.observe_practice_source(
                "p003",
                source_event_id=demonstration["fact_event_id"],
                cue={"kind": "container_access", "target_id": "object:mine-gate"},
            )

    def test_arriving_later_cannot_reuse_an_old_local_signal_as_observation(self) -> None:
        engine = _mine_engine("p007")
        runtime = engine.civilization
        assert runtime is not None
        emitted = runtime.decide(
            "p007",
            {
                "kind": "expression",
                "target_id": "p003",
                "physical_form": "mine-only-wave",
                "target_actor_id": "p003",
                "operation_domain": "support",
            },
        )
        runtime.decide("p003", {"kind": "travel", "target_id": "mine"})
        with self.assertRaisesRegex(ContractViolation, "not observable by this actor when emitted"):
            runtime.decide(
                "p003",
                {
                    "kind": "expression",
                    "target_id": "p007",
                    "physical_form": "late-copy",
                    "target_actor_id": "p007",
                    "operation_domain": "support",
                    "signal_event_id": emitted["fact_event_id"],
                },
            )

    def test_hidden_signal_source_uses_an_opaque_id_and_redacted_projection(self) -> None:
        config = default_civilization_config()
        config["source_identity_visible"] = False
        config["civilization"]["actor_locations"]["p004"] = "settlement"
        engine = EcosystemEngine.create(config)
        runtime = engine.civilization
        assert runtime is not None
        emitted = runtime.decide(
            "p003",
            {
                "kind": "expression",
                "target_id": "p004",
                "physical_form": "two-soft-taps",
                "target_actor_id": "p004",
                "operation_domain": "support",
            },
        )
        signal = engine.journal.get(emitted["fact_event_id"])
        self.assertNotIn("p003", signal["payload"]["signal_id"])
        observed = runtime.decide(
            "p004",
            {
                "kind": "remain",
                "target_id": "p004",
                "signal_event_id": signal["event_id"],
            },
        )
        observation = engine.journal.get(observed["observation_event_id"])
        current_signal = observation["payload"]["projection"]["current_signal"]
        self.assertIsNone(current_signal["perceived_source_actor_id"])
        self.assertNotIn("sender_actor_id", current_signal)
        self.assertNotIn("p003", repr(current_signal))

    def test_controlled_environment_transfer_cannot_cross_a_space_boundary(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        engine.advance(1)
        with self.assertRaisesRegex(ContractViolation, "space boundary"):
            engine.settle_environment_transfer(
                source_account_id="acct:p007",
                destination_account_id="acct:p003",
                resource="food",
                amount=1,
            )

    def test_public_attempt_does_not_disclose_private_follow_or_violate_mode(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None
        result = runtime.decide(
            "p003", {"kind": "space_entry", "target_id": "space:cedar-house"}
        )
        public_payloads = [
            engine.journal.get(result["attempt_event_id"])["payload"],
            engine.journal.get(result["settlement_event_id"])["payload"],
        ]
        self.assertNotIn("candidate_signature", repr(public_payloads))
        self.assertNotIn("violate", repr(public_payloads))

    def test_profile_is_direct_parent_and_same_profile_ids_are_metamorphic(self) -> None:
        config = default_civilization_config(seed=239, actor_count=61)
        actor_ids = ("p002", "p060")
        expected_profile = deterministic_actor_profile(config["seed"], actor_ids[0])
        self.assertEqual(
            expected_profile,
            deterministic_actor_profile(config["seed"], actor_ids[1]),
        )

        normalized_results: list[dict[str, object]] = []
        for actor_id in actor_ids:
            engine = EcosystemEngine.create(deepcopy(config))
            runtime = engine.civilization
            assert runtime is not None
            profile_event_id = engine.state["private"][actor_id][
                "decision_profile_event_id"
            ]
            profile_event = engine.journal.get(profile_event_id)
            self.assertEqual(profile_event["kind"], "actor_profile_seeded")
            self.assertEqual(profile_event["payload"]["profile"], expected_profile)
            self.assertEqual(len(profile_event["parent_event_ids"]), 1)
            self.assertEqual(
                engine.journal.get(profile_event["parent_event_ids"][0])["kind"],
                "physical_actor_seeded",
            )

            decision = runtime.decide(
                actor_id,
                {"kind": "space_entry", "target_id": "space:cedar-house"},
            )
            interpretation = engine.journal.get(decision["interpretation_event_id"])
            preparation = engine.journal.get(decision["preparation_event_id"])
            candidates = engine.journal.get(decision["candidate_event_id"])
            selection = engine.journal.get(decision["selection_event_id"])
            for event in (interpretation, preparation, candidates):
                self.assertIn(profile_event_id, event["parent_event_ids"])
                self.assertEqual(event["payload"]["profile_event_id"], profile_event_id)
            self.assertEqual(selection["payload"]["profile_event_id"], profile_event_id)
            self.assertEqual(
                preparation["payload"]["decision_basis"]["profile_factors"],
                expected_profile,
            )
            normalized_results.append(
                {
                    "selected_mode": decision["selected_mode"],
                    "selected_signature": decision["selected_signature"],
                    "status": decision["status"],
                    "reason": decision["reason"],
                    "social_reading": decision["social_reading"],
                    "decision_basis": preparation["payload"]["decision_basis"],
                }
            )

        self.assertEqual(normalized_results[0], normalized_results[1])

    def test_custody_claim_knowledge_expectation_preparation_and_expression_are_separate(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None
        runtime.decide("p007", {"kind": "object_unlock", "target_id": "object:cedar-chest"})
        runtime.decide("p007", {"kind": "container_access", "target_id": "object:cedar-chest"})
        world_before_claim = deepcopy(engine.state["objects"]["object:stored-lantern"])
        first = runtime.form_claim(
            "p007",
            target={"kind": "object", "id": "object:stored-lantern"},
            assertion={"control": "exclusive-use", "basis": "stored-and-maintained"},
        )
        runtime.decide("p007", {"kind": "space_exit", "target_id": "space:cedar-house"})
        runtime.decide("p003", {"kind": "space_entry", "target_id": "space:cedar-house"})
        second = runtime.form_claim(
            "p003",
            target={"kind": "object", "id": "object:stored-lantern"},
            assertion={"control": "shared-use", "basis": "found-unheld"},
        )
        self.assertEqual(engine.state["objects"]["object:stored-lantern"], world_before_claim)
        self.assertEqual(engine.state["objects"]["object:stored-lantern"]["custodian_actor_id"], "p007")
        self.assertIn(first["claim_event_id"], engine.state["private"]["p007"]["claim_heads"].values())
        self.assertIn(second["claim_event_id"], engine.state["private"]["p003"]["claim_heads"].values())
        self.assertNotIn(second["claim_event_id"], engine.state["private"]["p007"]["known_world_event_ids"])

        expression = runtime.decide("p003", {"kind": "remain", "target_id": "p003"})
        self.assertEqual(engine.journal.get(expression["fact_event_id"])["kind"], "signal_emitted")
        expectation = runtime.record_response_expectation(
            "p003",
            target={"kind": "object", "id": "object:stored-lantern"},
            expected_response={"physical_response": "refused_cooperation"},
            evidence_event_ids=[expression["fact_event_id"]],
        )
        private = engine.state["private"]["p003"]
        self.assertIn(expectation["expectation_event_id"], private["expectation_heads"].values())
        runtime.decide("p003", {"kind": "object_access", "target_id": "object:stored-lantern"})
        self.assertTrue(private["prepared_actions"])
        self.assertIsInstance(private["known_expressions"], list)

    def test_replay_preserves_private_isolation_and_physical_state(self) -> None:
        engine = _mine_engine("p002", "p004")
        runtime = engine.civilization
        assert runtime is not None
        learned = runtime.observe_practice_source("p002", source_object_id="object:mine-warning-mark")
        runtime.decide("p002", {"kind": "space_entry", "target_id": "space:mine-chamber"})
        self.assertNotIn(learned["fragment_id"], engine.state["private"]["p004"]["practice_memories"])
        replayed = EcosystemEngine.from_events(engine.config, engine.journal.export())
        self.assertEqual(sha256_json(engine.state), sha256_json(replayed.state))
        self.assertEqual(engine.journal.canonical_bytes(), replayed.journal.canonical_bytes())

    def test_v2_archive_slice_restore_and_continuation_are_equivalent(self) -> None:
        continuous = EcosystemEngine.create(default_civilization_config())
        runtime = continuous.civilization
        assert runtime is not None
        learned = runtime.observe_practice_source(
            "p007",
            source_object_id="object:keepsake-response-record",
        )
        claim = runtime.form_claim(
            "p007",
            target={"kind": "object", "id": "object:carved-keepsake"},
            assertion={"control": "exclusive-use", "basis": "carried-and-kept"},
        )
        runtime.decide(
            "p007",
            {"kind": "container_access", "target_id": "object:cedar-door"},
        )
        runtime.decide(
            "p007",
            {"kind": "object_lock", "target_id": "object:cedar-door"},
        )
        runtime.decide(
            "p007",
            {
                "kind": "object_return",
                "target_id": "object:carved-keepsake",
                "destination": {"kind": "inside_object", "id": "object:travelling-bag"},
            },
        )

        with tempfile.TemporaryDirectory() as temporary:
            archive = RunArchive(Path(temporary) / "v2-checkpoint")
            archive.write(
                SaveBundle.from_runtime(
                    experiment_id="civilization-v2-checkpoint",
                    version="civilization-v2-test",
                    hypothesis="v2 physical and private state survives archive replay and continuation",
                    variables={"seed": continuous.config["seed"]},
                    config=continuous.config,
                    journal=continuous.journal,
                    reducer=continuous.reducer,
                    snapshots=continuous.snapshots,
                    metrics={"event_count": len(continuous.journal)},
                    evidence={
                        "memory_event_id": learned["memory_event_id"],
                        "claim_event_id": claim["claim_event_id"],
                    },
                    report="# Civilization v2 checkpoint fixture\n",
                )
            )
            archive.verify()
            loaded = archive.load()
            resume = archive.resume()
            self.assertEqual(resume.journal.canonical_bytes(), continuous.journal.canonical_bytes())
            self.assertEqual(resume.reducer.snapshot_hash(), continuous.reducer.snapshot_hash())

            slice_tick = continuous.journal.get(learned["memory_event_id"])["tick"]
            sliced = archive.replay(through_tick=slice_tick)
            expected_slice_events = [
                event
                for event in continuous.journal.export()
                if event["tick"] <= slice_tick
            ]
            expected_slice = EcosystemEngine.from_events(
                continuous.config,
                expected_slice_events,
            )
            self.assertEqual(sliced.journal.canonical_bytes(), expected_slice.journal.canonical_bytes())
            self.assertEqual(sliced.reducer.snapshot_hash(), expected_slice.reducer.snapshot_hash())

            restored = EcosystemEngine.from_events(loaded.config, loaded.events)
            self.assertEqual(restored.journal.canonical_bytes(), continuous.journal.canonical_bytes())
            self.assertEqual(sha256_json(restored.state), sha256_json(continuous.state))
            self.assertIn(
                claim["claim_event_id"],
                restored.state["private"]["p007"]["claim_heads"].values(),
            )
            self.assertNotIn(
                learned["fragment_id"],
                restored.state["private"]["p003"]["practice_memories"],
            )

        for engine in (continuous, restored):
            resumed_runtime = engine.civilization
            assert resumed_runtime is not None
            resumed_runtime.decide(
                "p007",
                {"kind": "object_unlock", "target_id": "object:cedar-door"},
            )
            resumed_runtime.decide(
                "p007",
                {"kind": "container_access", "target_id": "object:cedar-door"},
            )
            resumed_runtime.decide(
                "p007",
                {"kind": "space_exit", "target_id": "space:cedar-house"},
            )
        self.assertEqual(restored.journal.canonical_bytes(), continuous.journal.canonical_bytes())
        self.assertEqual(sha256_json(restored.state), sha256_json(continuous.state))


class CivilizationTransmissionTests(unittest.TestCase):
    def test_independent_audit_accepts_v2_projection_and_preparation_chain(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None
        runtime.observe_practice_source("p007", source_object_id="object:keepsake-response-record")
        runtime.decide("p007", {"kind": "object_response", "target_id": "object:carved-keepsake"})
        audit = run_audit(
            engine.journal,
            engine.reducer,
            cycle_ticks=engine.config["cycle_ticks"],
            narrative_actor_ids=["p007"],
        )
        self.assertEqual(audit["verdict"], "PASS")
        self.assertFalse(audit["anomalies"])

    def test_generic_non_property_practice_is_ordinary_candidate_then_can_be_forgotten(self) -> None:
        engine = _mine_engine("p007")
        runtime = engine.civilization
        assert runtime is not None
        learned = runtime.observe_practice_source("p007", source_object_id="object:mine-warning-mark")
        decision = runtime.decide("p007", {"kind": "space_entry", "target_id": "space:mine-chamber"})
        generated = engine.journal.get(decision["candidate_event_id"])
        self.assertIn(learned["memory_event_id"], generated["payload"]["activated_memory_event_ids"])
        self.assertGreater(len(generated["payload"]["candidates"]), 1)
        self.assertEqual(decision["selected_mode"], "follow")
        self.assertEqual(engine.journal.get(decision["fact_event_id"])["kind"], "signal_emitted")

        runtime.elapse(10)
        runtime.forget_practice("p007", learned["fragment_id"])
        after = runtime.decide("p007", {"kind": "space_entry", "target_id": "space:mine-chamber"})
        profile = engine.state["private"]["p007"]["decision_profile"]
        expected_without_memory = (
            "ask" if profile["threshold_caution_u64"] >= 7 else "direct"
        )
        self.assertEqual(after["selected_mode"], expected_without_memory)
        self.assertEqual(engine.journal.get(after["candidate_event_id"])["payload"]["activated_memory_event_ids"], [])
        after_preparation = engine.journal.get(after["preparation_event_id"])
        self.assertIn(after["profile_event_id"], after_preparation["parent_event_ids"])
        self.assertEqual(
            after_preparation["payload"]["decision_basis"]["profile_factors"],
            profile,
        )

        generated = engine.journal.get(after["candidate_event_id"])
        forged_payload = deepcopy(generated["payload"])
        forged_payload["decision_id"] = f"{forged_payload['decision_id']}:forged"
        forged_payload["activated_memory_event_ids"] = [learned["memory_event_id"]]
        forged_payload["memory_candidate_contributions"] = {
            learned["memory_event_id"]: [forged_payload["candidates"][0]["signature"]]
        }
        prepared_parent = next(
            parent_id
            for parent_id in generated["parent_event_ids"]
            if engine.journal.get(parent_id)["kind"] == "action_prepared"
        )
        with self.assertRaisesRegex(ContractViolation, "revised-away or forgotten"):
            engine.journal.append(
                tick=engine.current_tick,
                phase="candidate",
                kind="candidates_generated",
                actor_id="p007",
                scope="private",
                owner_actor_id="p007",
                parent_event_ids=[prepared_parent, learned["memory_event_id"]],
                payload=forged_payload,
                location_id=engine.state["actors"]["p007"]["location_id"],
            )

    def test_same_source_without_new_response_does_not_revise_memory(self) -> None:
        engine = _mine_engine("p002")
        runtime = engine.civilization
        assert runtime is not None
        first_learning = runtime.observe_practice_source("p002", source_object_id="object:mine-warning-mark")
        first = runtime.decide("p002", {"kind": "space_entry", "target_id": "space:mine-chamber"})
        second_learning = runtime.observe_practice_source(
            "p002",
            source_object_id="object:mine-warning-mark",
        )
        second = runtime.decide("p002", {"kind": "space_entry", "target_id": "space:mine-chamber"})
        first_form = engine.journal.get(first["fact_event_id"])["payload"]["physical_form"]
        second_form = engine.journal.get(second["fact_event_id"])["payload"]["physical_form"]
        self.assertFalse(second_learning["revision_applied"])
        self.assertEqual(
            second_learning["response_assessment"],
            {
                "classification": "no-new-response",
                "content_changes_copy": False,
                "response_event_id": None,
            },
        )
        self.assertEqual(
            second_learning["memory_event_id"],
            first_learning["memory_event_id"],
        )
        self.assertEqual(second_learning["variant"], first_learning["variant"])
        self.assertEqual(second_form, first_form)
        self.assertFalse(
            any(
                event["kind"] == "practice_memory_revised"
                for event in engine.journal.events
            )
        )
        repeated_interpretation = engine.journal.get(
            second_learning["interpretation_event_id"]
        )
        self.assertIn(
            first_learning["memory_event_id"],
            repeated_interpretation["parent_event_ids"],
        )
        self.assertIn(
            second_learning["profile_event_id"],
            repeated_interpretation["parent_event_ids"],
        )


class CivilizationConfigInvariantTests(unittest.TestCase):
    def test_invalid_container_space_and_portal_topologies_fail_closed(self) -> None:
        invalid_configs: list[dict] = []

        wrong_parent = default_civilization_config()
        next(item for item in wrong_parent["civilization"]["objects"] if item["object_id"] == "object:carved-keepsake")["location"] = {
            "kind": "inside_object",
            "id": "object:cedar-key",
        }
        invalid_configs.append(wrong_parent)

        overloaded_container = default_civilization_config()
        next(item for item in overloaded_container["civilization"]["objects"] if item["object_id"] == "object:travelling-bag")["capacity_u64"] = 0
        invalid_configs.append(overloaded_container)

        overloaded_space = default_civilization_config()
        next(item for item in overloaded_space["civilization"]["spaces"] if item["space_id"] == "space:cedar-house")["capacity_u64"] = 1
        invalid_configs.append(overloaded_space)

        wrong_portal_kind = default_civilization_config()
        door = next(item for item in wrong_portal_kind["civilization"]["objects"] if item["object_id"] == "object:cedar-door")
        door["object_kind"] = "container"
        door["capacity_u64"] = 1
        invalid_configs.append(wrong_portal_kind)

        remote_portal = default_civilization_config()
        next(item for item in remote_portal["civilization"]["objects"] if item["object_id"] == "object:cedar-door")["location"]["id"] = "mine"
        invalid_configs.append(remote_portal)

        contradictory_open_lock = default_civilization_config()
        contradictory_door = next(
            item for item in contradictory_open_lock["civilization"]["objects"]
            if item["object_id"] == "object:cedar-door"
        )
        contradictory_door["open"] = True
        contradictory_door["locked"] = True
        invalid_configs.append(contradictory_open_lock)

        for config in invalid_configs:
            with self.subTest(config=config):
                with self.assertRaises(ContractViolation):
                    validate_config(config)

    def test_revision_response_must_causally_descend_from_learner_action(self) -> None:
        engine = _mine_engine("p002", "p007")
        runtime = engine.civilization
        assert runtime is not None
        runtime.observe_practice_source(
            "p002",
            source_object_id="object:mine-warning-mark",
        )
        attempt = runtime.decide("p002", {"kind": "space_entry", "target_id": "space:mine-chamber"})
        attempted_signal = engine.journal.get(attempt["fact_event_id"])
        response = runtime.decide(
            "p007",
            {
                "kind": "expression",
                "target_id": "space:mine-chamber",
                "operation_domain": "concrete_response",
                "physical_form": "head-shake-and-contrasting-short-strokes",
                "target_actor_id": "p002",
                "trace_tokens": [
                    f"response-to|{attempt['fact_event_id']}",
                    (
                        "observed-form|"
                        + attempted_signal["payload"]["physical_form"]
                    ),
                    "expected-form|ring-threshold-bell",
                ],
            },
        )
        self.assertNotIn(
            attempt["fact_event_id"],
            {
                event["event_id"]
                for event in engine.journal.trace(response["fact_event_id"])[
                    "events"
                ]
            },
        )
        with self.assertRaisesRegex(ContractViolation, "causally descend"):
            runtime.observe_practice_source(
                "p002",
                source_object_id="object:mine-warning-mark",
                response_event_id=response["fact_event_id"],
            )

    def test_observed_object_state_demonstration_becomes_supported_operation(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None
        demonstration = runtime.decide(
            "p007", {"kind": "container_access", "target_id": "object:cedar-door"}
        )
        learned = runtime.observe_practice_source(
            "p001",
            source_event_id=demonstration["fact_event_id"],
            cue={"kind": "container_access", "target_id": "object:cedar-door"},
        )
        fragment = engine.state["private"]["p001"]["practice_memories"][learned["fragment_id"]]["fragment"]
        self.assertEqual(fragment["source_kind"], "demonstration")
        self.assertEqual(fragment["operation_template"]["operation"], "close_object")

    def test_matched_physics_without_contact_has_no_memory_candidate(self) -> None:
        treatment = _mine_engine("p007")
        control = _mine_engine("p007")
        treatment_runtime = treatment.civilization
        control_runtime = control.civilization
        assert treatment_runtime is not None and control_runtime is not None
        self.assertEqual(
            sha256_json({"objects": treatment.state["objects"], "spaces": treatment.state["spaces"], "actors": treatment.state["actors"]}),
            sha256_json({"objects": control.state["objects"], "spaces": control.state["spaces"], "actors": control.state["actors"]}),
        )
        treatment_runtime.observe_practice_source("p007", source_object_id="object:mine-warning-mark")
        control_runtime.elapse(1)
        informed = treatment_runtime.decide("p007", {"kind": "space_entry", "target_id": "space:mine-chamber"})
        uninformed = control_runtime.decide("p007", {"kind": "space_entry", "target_id": "space:mine-chamber"})
        informed_event = treatment.journal.get(informed["candidate_event_id"])
        uninformed_event = control.journal.get(uninformed["candidate_event_id"])
        self.assertTrue(informed_event["payload"]["activated_memory_event_ids"])
        self.assertFalse(uninformed_event["payload"]["activated_memory_event_ids"])
        self.assertEqual(informed["selected_mode"], "follow")
        profile = control.state["private"]["p007"]["decision_profile"]
        expected_without_contact = (
            "ask" if profile["threshold_caution_u64"] >= 7 else "direct"
        )
        self.assertEqual(uninformed["selected_mode"], expected_without_contact)
        self.assertEqual(
            treatment.state["private"]["p007"]["decision_profile"],
            profile,
        )
        self.assertEqual(
            informed["profile_event_id"],
            uninformed["profile_event_id"],
        )
        self.assertIn(
            informed["profile_event_id"],
            treatment.journal.get(informed["preparation_event_id"])[
                "parent_event_ids"
            ],
        )
        self.assertIn(
            uninformed["profile_event_id"],
            control.journal.get(uninformed["preparation_event_id"])[
                "parent_event_ids"
            ],
        )
        self.assertEqual(
            {"objects": treatment.state["objects"], "spaces": treatment.state["spaces"]},
            {"objects": control.state["objects"], "spaces": control.state["spaces"]},
        )

    def test_telling_and_demonstration_use_the_same_private_memory_contract(self) -> None:
        engine = _mine_engine("p004", "p007")
        runtime = engine.civilization
        assert runtime is not None
        runtime.observe_practice_source("p007", source_object_id="object:mine-warning-mark")
        told = runtime.decide("p007", {"kind": "space_entry", "target_id": "space:mine-chamber"})
        telling_memory = runtime.observe_practice_source(
            "p004",
            source_event_id=told["fact_event_id"],
            cue={"kind": "space_entry", "target_id": "space:mine-chamber"},
        )
        self.assertEqual(
            engine.state["private"]["p004"]["practice_memories"][telling_memory["fragment_id"]]["fragment"]["source_kind"],
            "telling",
        )

        house = EcosystemEngine.create(default_civilization_config())
        house_runtime = house.civilization
        assert house_runtime is not None
        demonstration = house_runtime.decide("p003", {"kind": "space_entry", "target_id": "space:cedar-house"})
        learned = house_runtime.observe_practice_source(
            "p001",
            source_event_id=demonstration["fact_event_id"],
            cue={"kind": "space_entry", "target_id": "space:cedar-house"},
        )
        fragment = house.state["private"]["p001"]["practice_memories"][learned["fragment_id"]]["fragment"]
        self.assertEqual(fragment["source_kind"], "demonstration")
        self.assertEqual(fragment["operation_template"]["operation"], "enter_space")


if __name__ == "__main__":
    unittest.main()
