from __future__ import annotations

import copy
import unittest
from unittest import mock

from mcsk_v0_pilot_02 import engine
from mcsk_v0_pilot_02.contracts import ContractViolation
from mcsk_v0_pilot_02.engine import _validate_arm_channel_inventory, create_t0
from mcsk_v0_pilot_02.model import Recorder

from tests.test_confirmation import _f_pair, _run


REQUEST_DETAILS = {
    "form": ["voice", "point_empty_vessel", "point_water", "future_move_gesture"]
}
CLUE_DETAILS = {"body_dimension": "water_gap", "empty_container": "vessel_B"}
ORDINARY_DETAILS = {
    "trace": "ordinary_water_surface_motion",
    "source_object": "s3",
    "social_referent": None,
    "request_present": False,
    "current_B_clue_present": False,
}


class T3SensorySourceContractTests(unittest.TestCase):
    def test_request_and_clue_reject_unrelated_old_b_parent(self) -> None:
        for kind, details in (
            ("physical_signal_emitted", REQUEST_DETAILS),
            ("physical_body_and_container_trace_exists", CLUE_DETAILS),
        ):
            with self.subTest(kind=kind):
                _world, recorder, _trace, start = create_t0(source_visible=True)
                with self.assertRaises(ContractViolation) as caught:
                    recorder.add(
                        time="T3",
                        kind=kind,
                        actor="B",
                        parent_ids=[start["anchors"]["T0_move_event"]],
                        details=details,
                        visible_to=["B"],
                    )
                self.assertEqual(caught.exception.code, "T3-SENSORY-SOURCE-SHAPE")

    def test_clue_reconstructs_current_empty_vessel_ledger(self) -> None:
        visible, hidden = _f_pair(prospective=0.0)
        p_log = _run("P-ON", visible, hidden)
        events = copy.deepcopy(p_log["events"])
        events[0]["world_delta"]["initial_hard_account"]["objects"]["vessel_B"]["status"] = "filled"
        recorder = Recorder(events=events)
        b_gap = next(
            event["event_id"]
            for event in events
            if event["kind"] == "elapsed_body_need" and event["actor"] == "B" and event["time"] == "T3"
        )
        with self.assertRaises(ContractViolation) as caught:
            recorder.add(
                time="T3",
                kind="physical_body_and_container_trace_exists",
                actor="B",
                parent_ids=[b_gap],
                details=CLUE_DETAILS,
                visible_to=["B"],
            )
        self.assertEqual(caught.exception.code, "T3-SENSORY-SOURCE-SHAPE")

    def test_ordinary_overlap_rejects_ghost_t0_supply_parent(self) -> None:
        world, recorder, _trace, start = create_t0(source_visible=True)
        ghost_supply = world.move_object(
            recorder,
            time="T3",
            actor="A",
            object_id="s3",
            source="cistern",
            destination="A-holding",
            parent_ids=[start["anchors"]["T0_consume_event"]],
            visible_to=["A"],
            kind="sourced_local_supply_transfer",
        )
        with self.assertRaises(ContractViolation) as caught:
            recorder.add(
                time="T3",
                kind="ordinary_water_motion_trace_exists",
                actor=None,
                parent_ids=[ghost_supply],
                details=ORDINARY_DETAILS,
                visible_to=[],
            )
        self.assertEqual(caught.exception.code, "ACTORLESS-PHYSICAL-FACT-SHAPE")

    def test_ordinary_overlap_rejects_fwd_and_later_request_source(self) -> None:
        fwd_visible, fwd_hidden = _f_pair(prospective=0.0)
        p_log = _run("P-ON", fwd_visible, fwd_hidden)
        p_recorder = Recorder(events=copy.deepcopy(p_log["events"]))
        supply = next(
            event["event_id"]
            for event in p_recorder.events
            if event["kind"] == "sourced_local_supply_transfer"
            and event["details"].get("object_id") == "s3"
        )
        with self.assertRaises(ContractViolation) as fwd_error:
            p_recorder.add(
                time="T3",
                kind="ordinary_water_motion_trace_exists",
                actor=None,
                parent_ids=[supply],
                details=ORDINARY_DETAILS,
                visible_to=[],
            )
        self.assertEqual(fwd_error.exception.code, "ACTORLESS-PHYSICAL-FACT-SHAPE")

        mem_visible, mem_hidden = _f_pair(prospective=0.99)
        recall_log = _run("R-CUE", mem_visible, mem_hidden)
        recall_recorder = Recorder(events=copy.deepcopy(recall_log["events"]))
        b_gap = next(
            event["event_id"]
            for event in recall_recorder.events
            if event["kind"] == "elapsed_body_need" and event["actor"] == "B" and event["time"] == "T3"
        )
        with self.assertRaises(ContractViolation) as request_error:
            recall_recorder.add(
                time="T3",
                kind="physical_signal_emitted",
                actor="B",
                parent_ids=[b_gap],
                details=REQUEST_DETAILS,
                visible_to=["B"],
            )
        self.assertEqual(request_error.exception.code, "T3-SENSORY-SOURCE-SHAPE")

    def test_p_arm_final_inventory_rejects_appended_t3_channel(self) -> None:
        visible, hidden = _f_pair(prospective=0.0)
        original_prepare = engine._prepare_t3

        def append_request(**kwargs):
            view = original_prepare(**kwargs)
            recorder = kwargs["recorder"]
            b_gap = next(
                event["event_id"]
                for event in recorder.events
                if event["kind"] == "elapsed_body_need" and event["actor"] == "B" and event["time"] == "T3"
            )
            recorder.add(
                time="T3",
                kind="physical_signal_emitted",
                actor="B",
                parent_ids=[b_gap],
                details=REQUEST_DETAILS,
                visible_to=["B"],
            )
            return view

        with mock.patch.object(engine, "_prepare_t3", append_request):
            with self.assertRaises(ContractViolation) as caught:
                _run("P-ON", visible, hidden)
        self.assertEqual(caught.exception.code, "P-CHANNEL-INVENTORY")

    def test_t3_decision_time_b_source_is_rejected_but_a_attempt_signal_is_not_a_cue(self) -> None:
        visible, hidden = _f_pair(prospective=0.0)
        p_log = _run("P-ON", visible, hidden)
        recorder = Recorder(events=copy.deepcopy(p_log["events"]))
        b_gap = next(
            event["event_id"]
            for event in recorder.events
            if event["kind"] == "elapsed_body_need" and event["actor"] == "B" and event["time"] == "T3"
        )
        with self.assertRaises(ContractViolation) as producer_error:
            recorder.add(
                time="T3.D2",
                kind="physical_signal_emitted",
                actor="B",
                parent_ids=[b_gap],
                details=REQUEST_DETAILS,
                visible_to=["B"],
            )
        self.assertEqual(producer_error.exception.code, "T3-SENSORY-SOURCE-SHAPE")

        forged_events = copy.deepcopy(p_log["events"])
        forged_events.append(
            {
                "event_id": "E9998",
                "time": "T3.D2",
                "kind": "physical_body_and_container_trace_exists",
                "actor": "B",
                "parent_ids": [b_gap],
                "details": CLUE_DETAILS,
                "world_delta": {},
                "visible_to": ["B"],
                "provenance_class": "physical",
                "world_mutation_authorized": False,
            }
        )
        with self.assertRaises(ContractViolation) as inventory_error:
            _validate_arm_channel_inventory(
                arm="P-ON",
                cue="none",
                events=forged_events,
                private_state=p_log["private_state"],
            )
        self.assertEqual(inventory_error.exception.code, "P-CHANNEL-INVENTORY")

        a_attempt_events = copy.deepcopy(p_log["events"])
        a_attempt_events.append(
            {
                "event_id": "E9999",
                "time": "T3.D1",
                "kind": "physical_signal_emitted",
                "actor": "A",
                "parent_ids": [],
                "details": {"form": ["ordinary_attempt_signal"]},
                "world_delta": {},
                "visible_to": ["A"],
                "provenance_class": "physical",
                "world_mutation_authorized": False,
            }
        )
        _validate_arm_channel_inventory(
            arm="P-ON",
            cue="none",
            events=a_attempt_events,
            private_state=p_log["private_state"],
        )


if __name__ == "__main__":
    unittest.main()
