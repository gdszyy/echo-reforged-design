from __future__ import annotations

import unittest

from mcsk_v0.contracts import ContractViolation
from mcsk_v0.engine import create_t0
from mcsk_v0.model import Recorder, WATER_IDS, World


class ModelTests(unittest.TestCase):
    def test_t0_is_sourced_and_conserved(self) -> None:
        world, recorder, trace, start = create_t0(source_visible=True)
        world.assert_conservation()
        self.assertEqual(len(WATER_IDS), 8)
        self.assertEqual(world.objects["w0"]["location"], "consumed:A")
        self.assertEqual(world.people["A"]["body"]["water_gap"], 0)
        self.assertEqual(trace["perceived_actor"], "B")
        self.assertEqual(start["private_state"]["episodes"], [])
        self.assertTrue(all(event["event_id"].startswith("E") for event in recorder.events))

    def test_inventory_source_guard(self) -> None:
        world, recorder, _trace, start = create_t0(source_visible=True)
        with self.assertRaises(ContractViolation) as caught:
            world.move_object(
                recorder,
                time="X",
                actor="A",
                object_id="s3",
                source="A-holding",
                destination="B-reach",
                parent_ids=[start["anchors"]["T0_consume_event"]],
            )
        self.assertEqual(caught.exception.code, "LEDGER-OBJECT-SOURCE")

    def test_unknown_fact_read_uses_runtime_acquisition_gate(self) -> None:
        world, recorder, _trace, start = create_t0(source_visible=True)
        fact_id = world.add_body_gap(
            recorder,
            time="X",
            actor="B",
            dimension="water_gap",
            amount=1,
            cause_kind="elapsed_body_need",
            parent_ids=[start["anchors"]["T0_consume_event"]],
            visible_to=["B"],
        )
        with self.assertRaises(ContractViolation) as caught:
            recorder.require_fact(actor="A", fact_id=fact_id)
        self.assertEqual(caught.exception.code, "KNOWLEDGE-UNKNOWN-READ")

    def test_world_action_cannot_use_other_actor_only_fact_as_parent(self) -> None:
        world, recorder, _trace, start = create_t0(source_visible=True)
        world.move_object(
            recorder,
            time="T3",
            actor="A",
            object_id="s3",
            source="cistern",
            destination="A-holding",
            parent_ids=[start["anchors"]["T0_consume_event"]],
            visible_to=["A"],
        )
        b_only = world.add_body_gap(
            recorder,
            time="T3",
            actor="B",
            dimension="water_gap",
            amount=1,
            cause_kind="elapsed_body_need",
            parent_ids=[start["anchors"]["T0_consume_event"]],
            visible_to=["B"],
        )
        with self.assertRaises(ContractViolation) as caught:
            world.move_object(
                recorder,
                time="T3.D1",
                actor="A",
                object_id="s3",
                source="A-holding",
                destination="B-reach",
                parent_ids=[b_only],
            )
        self.assertEqual(caught.exception.code, "KNOWLEDGE-UNKNOWN-READ")

    def test_t3_actor_effect_requires_time_allocation_ancestor(self) -> None:
        world, recorder, _trace, start = create_t0(source_visible=True)
        sourced = world.move_object(
            recorder,
            time="T3",
            actor="A",
            object_id="s3",
            source="cistern",
            destination="A-holding",
            parent_ids=[start["anchors"]["T0_consume_event"]],
            visible_to=["A"],
        )
        with self.assertRaises(ContractViolation) as caught:
            world.move_object(
                recorder,
                time="T3.D1",
                actor="A",
                object_id="s3",
                source="A-holding",
                destination="B-reach",
                parent_ids=[sourced],
            )
        self.assertEqual(caught.exception.code, "TIME-ANCESTOR-INVALID")

    def test_time_budget_is_enforced_in_world_ledger(self) -> None:
        world, recorder, _trace, start = create_t0(source_visible=True)
        first = world.allocate_time(
            recorder,
            time="T3.D1",
            actor="A",
            activity="first",
            parent_ids=[start["anchors"]["T0_consume_event"]],
        )
        with self.assertRaises(ContractViolation) as caught:
            world.allocate_time(
                recorder,
                time="T3.D2",
                actor="A",
                activity="second",
                parent_ids=[first],
            )
        self.assertEqual(caught.exception.code, "TIME-BUDGET-EXCEEDED")
        self.assertEqual(len(world.time_allocations), 1)

    def test_hidden_parent_is_rejected_through_intermediate_event(self) -> None:
        world, recorder, _trace, start = create_t0(source_visible=True)
        hidden = recorder.add(
            time="X",
            kind="hidden_queue",
            actor=None,
            parent_ids=[start["anchors"]["T0_consume_event"]],
            details={},
            visible_to=[],
        )
        with self.assertRaises(ContractViolation) as caught:
            recorder.add(
                time="X",
                kind="local_cistern_supply_available",
                actor=None,
                parent_ids=[hidden],
                details={},
                visible_to=[],
            )
        self.assertEqual(caught.exception.code, "ACTORLESS-PHYSICAL-FACT-SHAPE")

    def test_renamed_meta_parent_is_rejected_by_positive_provenance(self) -> None:
        world, recorder, _trace, start = create_t0(source_visible=True)
        renamed_meta = recorder.add(
            time="X",
            kind="renamed_meta_write",
            actor=None,
            parent_ids=[start["anchors"]["T0_consume_event"]],
            details={},
            visible_to=[],
        )
        with self.assertRaises(ContractViolation) as caught:
            recorder.add(
                time="X",
                kind="local_cistern_supply_available",
                actor=None,
                parent_ids=[renamed_meta],
                details={},
                visible_to=[],
            )
        self.assertEqual(caught.exception.code, "ACTORLESS-PHYSICAL-FACT-SHAPE")

    def test_registered_kind_cannot_smuggle_renamed_access_channel(self) -> None:
        _world, recorder, _trace, start = create_t0(source_visible=True)
        with self.assertRaises(ContractViolation) as caught:
            recorder.add(
                time="X",
                kind="local_cistern_supply_available",
                actor=None,
                parent_ids=[start["anchors"]["T0_consume_event"]],
                details={"access_kind": "hidden_queue_v2"},
                visible_to=["A"],
            )
        self.assertEqual(caught.exception.code, "EVENT-UNTRUSTED-ACCESS-METADATA")

    def test_phantom_time_and_actorless_effect_cannot_be_recorded(self) -> None:
        _world, recorder, _trace, start = create_t0(source_visible=True)
        with self.assertRaises(ContractViolation) as phantom:
            recorder.add(
                time="T3.D1",
                kind="time_allocation",
                actor="A",
                parent_ids=[start["anchors"]["T0_consume_event"]],
                details={"time": "T3.D1", "actor": "A", "activity": "phantom"},
                world_delta={},
                visible_to=["A"],
            )
        self.assertEqual(phantom.exception.code, "WORLD-MUTATION-UNAUTHORIZED")

        with self.assertRaises(ContractViolation) as actorless:
            recorder.add(
                time="T3.D1",
                kind="person_move",
                actor=None,
                parent_ids=[start["anchors"]["T0_consume_event"]],
                details={"source": "A-shelter", "destination": "B-view"},
                world_delta={"person": {"A": {"location": "B-view"}}},
                visible_to=[],
            )
        self.assertEqual(actorless.exception.code, "EVENT-ACTOR-REQUIRED")

    def test_actorless_cognition_cannot_launder_private_fact(self) -> None:
        world, recorder, _trace, start = create_t0(source_visible=True)
        b_only = world.add_body_gap(
            recorder,
            time="T3",
            actor="B",
            dimension="water_gap",
            amount=1,
            cause_kind="elapsed_body_need",
            parent_ids=[start["anchors"]["T0_consume_event"]],
            visible_to=["B"],
        )
        with self.assertRaises(ContractViolation) as caught:
            recorder.add(
                time="T3",
                kind="individual_interpretation",
                actor=None,
                parent_ids=[b_only],
                details={"tentative": True},
                visible_to=["A"],
            )
        self.assertEqual(caught.exception.code, "EVENT-ACTOR-REQUIRED")

    def test_global_fixture_cannot_be_interpreted_or_observed_by_actor(self) -> None:
        _world, recorder, _trace, _start = create_t0(source_visible=True)
        fixture_id = recorder.events[0]["event_id"]
        with self.assertRaises(ContractViolation) as interpretation:
            recorder.add(
                time="X",
                kind="individual_interpretation",
                actor="A",
                parent_ids=[fixture_id],
                details={"tentative": True},
                visible_to=[],
            )
        self.assertEqual(interpretation.exception.code, "KNOWLEDGE-UNKNOWN-READ")

        with self.assertRaises(ContractViolation) as observation:
            recorder.add(
                time="X",
                kind="local_observation",
                actor="A",
                parent_ids=[fixture_id],
                details={"observed": "global_fixture"},
                visible_to=["A"],
            )
        self.assertEqual(observation.exception.code, "OBSERVATION-FIXTURE-BYPASS")

    def test_global_fixture_root_cannot_be_made_visible_or_actor_owned(self) -> None:
        world = World.initial()
        for actor, visible_to in ((None, ["A"]), ("A", [])):
            with self.subTest(actor=actor, visible_to=visible_to):
                recorder = Recorder()
                with self.assertRaises(ContractViolation) as caught:
                    recorder.add(
                        time="T0",
                        kind="fixture_initial_state",
                        actor=actor,
                        parent_ids=[],
                        details={},
                        world_delta={"initial_hard_account": world.hard_account()},
                        visible_to=visible_to,
                    )
                self.assertEqual(caught.exception.code, "FIXTURE-INITIAL-SHAPE")


if __name__ == "__main__":
    unittest.main()
