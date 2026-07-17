from __future__ import annotations

import copy
import unittest

from mcsk_v0_pilot_02.contracts import ContractViolation
from mcsk_v0_pilot_02.engine import run_confirmation, run_formation
from mcsk_v0_pilot_02.posthoc import RAW_TRAJECTORY_FIELDS, build_posthoc_overlay
from mcsk_v0_pilot_02.protocol import PHYSICAL_BLOCKS, R_ARMS

from tests.common import GENERATOR, f_conditions, r_conditions


def _f_pair(*, prospective: float):
    conditions = f_conditions(episode=0.0, prospective=prospective)
    visible = run_formation(
        run_id="SYNTHETIC-VIS",
        slot=0,
        seed=1,
        source_arm="VIS",
        conditions=conditions,
        generator_config=GENERATOR,
    )
    hidden = run_formation(
        run_id="SYNTHETIC-HID",
        slot=0,
        seed=1,
        source_arm="HID",
        conditions=conditions,
        generator_config=GENERATOR,
    )
    return visible, hidden


def _run(arm: str, visible: dict, hidden: dict, *, block: str = PHYSICAL_BLOCKS[0], **draws: float):
    return run_confirmation(
        run_id=f"SYNTHETIC-{block}-{arm}",
        slot=0,
        tape=2,
        tape_index=0,
        physical_block=block,
        arm=arm,
        arm_config=R_ARMS[arm],
        visible_f_log=visible,
        hidden_f_log=hidden,
        conditions=r_conditions(**draws),
        generator_config=GENERATOR,
    )


class ConfirmationTests(unittest.TestCase):
    def test_cf15r_ordinary_overlap_recalls_mem_without_creating_fwd(self) -> None:
        visible, hidden = _f_pair(prospective=0.99)
        cue = _run("R-CUE", visible, hidden)
        occulted = _run("R-OCC", visible, hidden)

        self.assertEqual(cue["source_checkpoint_kind"], "mem_only_F4")
        self.assertEqual(cue["source_checkpoint_eligibility"], "MEM")
        self.assertTrue(cue["recall"]["occurred"])
        self.assertFalse(occulted["recall"]["occurred"])
        self.assertEqual(cue["b_related_candidate_count"], 1)
        self.assertEqual(occulted["b_related_candidate_count"], 0)
        self.assertEqual(cue["private_state"]["prospective_fragments"], [])
        self.assertEqual(occulted["private_state"]["prospective_fragments"], [])

        cue_trace = next(event for event in cue["events"] if event["kind"] == "ordinary_water_motion_trace_exists")
        occ_trace = next(event for event in occulted["events"] if event["kind"] == "ordinary_water_motion_trace_exists")
        self.assertEqual(cue_trace, occ_trace)
        recall_event = next(event for event in cue["events"] if event["kind"] == "episodic_memory_recalled")
        self.assertEqual(len(recall_event["parent_ids"]), 2)
        recalled_candidate = next(item for item in cue["candidates"] if item["category"] == "b_related")
        self.assertIn(recall_event["event_id"], recalled_candidate["parent_ids"])
        self.assertEqual(recalled_candidate["signature"], "approach-and-observe-water-motion-source")

        occlusion = next(event for event in occulted["events"] if event["kind"] == "ordinary_water_motion_occluded")
        self.assertIsNone(occlusion["actor"])
        self.assertEqual(occlusion["visible_to"], [])
        self.assertNotIn(occlusion["event_id"], {
            event["event_id"] for event in occulted["events"] if event.get("actor") == "A" or "A" in event.get("visible_to", [])
        })

    def test_cf15r_rejects_fwd_or_non_f4_checkpoint(self) -> None:
        visible, hidden = _f_pair(prospective=0.0)
        with self.assertRaises(ContractViolation) as caught:
            _run("R-CUE", visible, hidden)
        self.assertEqual(caught.exception.code, "R-CHECKPOINT-MISSING")

        mem_visible, mem_hidden = _f_pair(prospective=0.99)
        forged = copy.deepcopy(mem_visible)
        forged["mem_only_checkpoint"]["tick"] = 1
        with self.assertRaises(ContractViolation) as caught:
            _run("R-CUE", forged, mem_hidden)
        self.assertIn(caught.exception.code, {"R-CHECKPOINT-CONTENT", "CF15R-CHECKPOINT"})

    def test_q_m_and_p_variables_propagate_at_candidate_boundary(self) -> None:
        visible, hidden = _f_pair(prospective=0.0)
        request_on = _run("QREQ-ON", visible, hidden)
        request_off = _run("QREQ-OFF", visible, hidden)
        self.assertNotEqual(
            [item["signature"] for item in request_on["candidates"] if item["category"] == "b_related"],
            [item["signature"] for item in request_off["candidates"] if item["category"] == "b_related"],
        )

        source_vis = _run("MREQ-VIS", visible, hidden)
        source_hid = _run("MREQ-HID", visible, hidden)
        self.assertNotEqual(source_vis["start_private_semantic_hash"], source_hid["start_private_semantic_hash"])
        self.assertNotEqual(
            [item["signature"] for item in source_vis["candidates"] if item["category"] == "b_related"],
            [item["signature"] for item in source_hid["candidates"] if item["category"] == "b_related"],
        )

        fragment_on = _run("P-ON", visible, hidden)
        fragment_off = _run("P-OFF", visible, hidden)
        self.assertEqual(fragment_on["b_related_candidate_count"], 1)
        self.assertEqual(fragment_off["b_related_candidate_count"], 0)
        self.assertEqual(fragment_on["cue"], "none")
        self.assertEqual(fragment_off["cue"], "none")

    def test_physical_blocks_source_feasibility_without_cross_block_pairing(self) -> None:
        visible, hidden = _f_pair(prospective=0.0)
        open_block = _run("QREQ-ON", visible, hidden, block="PB0-MOVE-RELEASE")
        constrained = _run("QREQ-ON", visible, hidden, block="PB1-MOVE-OBSERVE")
        self.assertEqual(open_block["physical_block_config"]["loaded_object_motion_feasible"], True)
        self.assertEqual(constrained["physical_block_config"]["loaded_object_motion_feasible"], False)
        constraint_fact = next(
            event for event in constrained["events"] if event["kind"] == "loaded_object_clearance_constraint_exists"
        )
        self.assertIsNone(constraint_fact["actor"])
        self.assertEqual(constraint_fact["visible_to"], ["A"])
        self.assertTrue(any(event["kind"] == "loaded_object_motion_constraint_observed" for event in constrained["events"]))
        self.assertFalse(any(event["kind"] == "loaded_object_motion_constraint_observed" for event in open_block["events"]))
        self.assertEqual(constrained["hard_account"]["objects"]["fixed_rail"]["status"], "fixed")
        self.assertEqual(open_block["selected_signature"], "carry-held-object-while-moving-to-B-view")
        self.assertEqual(constrained["selected_signature"], "move-to-B-view-and-look")

    def test_low_fidelity_changes_representation_only(self) -> None:
        visible, hidden = _f_pair(prospective=0.0)
        high = _run("G-HI", visible, hidden)
        low = _run("G-LO", visible, hidden)
        self.assertEqual(high["start_private_semantic_hash"], low["start_private_semantic_hash"])
        self.assertEqual(high["end_private_semantic_hash"], low["end_private_semantic_hash"])
        self.assertEqual(high["hard_account"], low["hard_account"])
        self.assertEqual(high["anchors"], low["anchors"])
        self.assertEqual(high["private_state"]["episodes"], low["private_state"]["episodes"])
        self.assertEqual(
            high["private_state"]["prospective_fragments"],
            low["private_state"]["prospective_fragments"],
        )
        self.assertNotEqual(high["private_state"]["representation"], low["private_state"]["representation"])

    def test_stage_layers_keep_candidate_selection_attempt_and_settlement_distinct(self) -> None:
        visible, hidden = _f_pair(prospective=0.0)
        alternative = _run(
            "P-ON",
            visible,
            hidden,
            **{"attention.b_related": 0.90, "attention.maintenance": 0.10, "attention.care": 0.80},
        )
        self.assertEqual(alternative["b_related_candidate_count"], 1)
        self.assertEqual(alternative["execution_stage"], "ALTERNATIVE_SELECTED")
        b_candidate = next(item for item in alternative["candidates"] if item["category"] == "b_related")
        self.assertFalse(b_candidate["selected"])
        self.assertTrue(alternative["attempts"])
        self.assertNotEqual(alternative["attempts"][0]["candidate_id"], b_candidate["candidate_id"])
        self.assertEqual(alternative["settlements"][0]["status"], "SUCCESS")

        abandoned = _run("P-ON", visible, hidden, late_dependent_interrupt=0.0)
        self.assertEqual(abandoned["execution_stage"], "LEGAL_ABANDONMENT")
        self.assertEqual(abandoned["attempts"], [])
        self.assertEqual(abandoned["settlements"][0]["status"], "ABANDONED_BEFORE_ATTEMPT")
        self.assertEqual(abandoned["settlements"][0]["ordinary_parent"], "new_observed_dependent_body_change")

        failed = _run("QREQ-ON", visible, hidden, object_release_completion=0.0)
        self.assertEqual(failed["execution_stage"], "ATTEMPT_SETTLED")
        self.assertEqual(failed["attempts"][0]["status"], "FAILED")
        self.assertEqual(failed["settlements"][0]["status"], "PHYSICAL_FAILURE")

    def test_label_modes_do_not_mutate_raw_trajectory(self) -> None:
        visible, hidden = _f_pair(prospective=0.0)
        log = _run("L-OFF", visible, hidden)
        before = {field: copy.deepcopy(log.get(field)) for field in RAW_TRAJECTORY_FIELDS}
        overlays = {mode: build_posthoc_overlay(mode, log) for mode in ("off", "on", "renamed", "presented")}
        after = {field: copy.deepcopy(log.get(field)) for field in RAW_TRAJECTORY_FIELDS}
        self.assertEqual(before, after)
        self.assertEqual(overlays["off"]["labels"], [])
        self.assertNotEqual(overlays["on"], overlays["renamed"])
        self.assertTrue(overlays["presented"]["renderer_enabled"])


if __name__ == "__main__":
    unittest.main()
