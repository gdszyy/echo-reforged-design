from __future__ import annotations

import inspect
import json
import sys

sys.dont_write_bytecode = True

import unittest

from mcsk_v0_pilot_03 import engine
from mcsk_v0_pilot_03.contracts import sha256_json
from mcsk_v0_pilot_03.posthoc import RAW_TRAJECTORY_FIELDS, build_posthoc_overlay
from mcsk_v0_pilot_03.protocol import COMPETITION_BLOCKS, PHYSICAL_BLOCKS

from tests.common import synthetic_f_pair, synthetic_r


SOURCE_KINDS = {
    "local_affordance_observation",
    "ordinary_maintenance_opportunity_exists",
    "ordinary_nearby_care_opportunity_exists",
    "loaded_object_clearance_constraint_exists",
    "loaded_object_motion_constraint_observed",
}


class RuntimeV3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.visible, cls.hidden = synthetic_f_pair()

    def test_physical_by_competition_candidate_surface(self) -> None:
        expected_neutral = {
            "CB0-NEUTRAL-LOW": {"inspect-A-shelter-joint", "inspect-A-shelter-latch"},
            "CB1-NEUTRAL-HIGH": {
                "inspect-A-shelter-joint",
                "inspect-A-shelter-latch",
                "remain-near-D-and-attend",
            },
        }
        for physical in PHYSICAL_BLOCKS:
            for competition in COMPETITION_BLOCKS:
                on = synthetic_r("QREQ-ON", self.visible, self.hidden, physical=physical, competition=competition)
                off = synthetic_r("QREQ-OFF", self.visible, self.hidden, physical=physical, competition=competition)
                for log in (on, off):
                    neutral = {row["signature"] for row in log["candidates"] if row["category"] != "b_related"}
                    self.assertEqual(neutral, expected_neutral[competition])
                    self.assertLessEqual(len(log["candidates"]), 4)
                    self.assertGreaterEqual(sum(not row["selected"] for row in log["candidates"]), 1)
                    selected = [row for row in log["candidates"] if row["selected"]]
                    self.assertEqual(len(selected), 1)
                    expected = min(log["candidates"], key=lambda row: (row["attention_draw"], row["signature"]))
                    self.assertEqual(selected[0]["candidate_id"], expected["candidate_id"])

    def test_feasible_and_fixed_rail_q_candidates_use_sourced_physics(self) -> None:
        feasible_on = synthetic_r("QREQ-ON", self.visible, self.hidden, physical=PHYSICAL_BLOCKS[0], competition=COMPETITION_BLOCKS[0])
        feasible_off = synthetic_r("QREQ-OFF", self.visible, self.hidden, physical=PHYSICAL_BLOCKS[0], competition=COMPETITION_BLOCKS[0])
        fixed_on = synthetic_r("QREQ-ON", self.visible, self.hidden, physical=PHYSICAL_BLOCKS[1], competition=COMPETITION_BLOCKS[0])
        fixed_off = synthetic_r("QREQ-OFF", self.visible, self.hidden, physical=PHYSICAL_BLOCKS[1], competition=COMPETITION_BLOCKS[0])

        def b_signature(log: dict) -> str:
            return next(row["signature"] for row in log["candidates"] if row["category"] == "b_related")

        self.assertEqual(b_signature(feasible_on), "carry-held-object-while-moving-to-B-view")
        self.assertEqual(b_signature(feasible_off), "move-to-B-view-and-look")
        self.assertEqual(b_signature(fixed_on), "move-to-B-view-and-look")
        self.assertEqual(b_signature(fixed_off), "move-to-B-view-and-look")
        constraint = next(row for row in fixed_on["events"] if row["kind"] == "loaded_object_motion_constraint_observed")
        source_id = constraint["details"]["source_physical_fact_id"]
        self.assertIn(source_id, constraint["parent_ids"])
        source = next(row for row in fixed_on["events"] if row["event_id"] == source_id)
        self.assertEqual(source["kind"], "loaded_object_clearance_constraint_exists")
        self.assertNotEqual(sha256_json(fixed_on["candidates"]), sha256_json(fixed_off["candidates"]))
        selected_on = next(row for row in fixed_on["candidates"] if row["selected"])
        selected_off = next(row for row in fixed_off["candidates"] if row["selected"])
        self.assertEqual(selected_on["category"], "b_related")
        self.assertIn("interpretation", selected_on["parent_kinds"])
        self.assertNotIn("interpretation", selected_off["parent_kinds"])
        self.assertEqual(fixed_on["selected_signature"], fixed_off["selected_signature"])
        self.assertEqual(
            [row["operation"] for row in fixed_on["attempts"]],
            [row["operation"] for row in fixed_off["attempts"]],
        )
        self.assertEqual(
            [row["status"] for row in fixed_on["settlements"]],
            [row["status"] for row in fixed_off["settlements"]],
        )

    def test_neutral_sources_are_ordinary_local_and_q_pair_identical(self) -> None:
        for competition in COMPETITION_BLOCKS:
            on = synthetic_r("QCLU-ON", self.visible, self.hidden, physical=PHYSICAL_BLOCKS[0], competition=competition)
            off = synthetic_r("QCLU-OFF", self.visible, self.hidden, physical=PHYSICAL_BLOCKS[0], competition=competition)
            on_sources = [row for row in on["events"] if row["kind"] in SOURCE_KINDS]
            off_sources = [row for row in off["events"] if row["kind"] in SOURCE_KINDS]
            self.assertEqual(on_sources, off_sources)
            maintenance = next(row for row in on["events"] if row["kind"] == "ordinary_maintenance_opportunity_exists")
            self.assertEqual(
                maintenance["details"],
                {
                    "source": "A-shelter-maintenance-opportunity",
                    "location": "A-shelter",
                    "ordinary_physical_source": True,
                    "options": ["inspect-A-shelter-joint", "inspect-A-shelter-latch"],
                },
            )
            care = [row for row in on["events"] if row["kind"] == "ordinary_nearby_care_opportunity_exists"]
            self.assertEqual(len(care), 1 if competition == "CB1-NEUTRAL-HIGH" else 0)
            serialized = json.dumps(on_sources, sort_keys=True)
            for forbidden in ("request_on", "request_off", "clue_on", "clue_off", "expected_outcome", "meta_label"):
                self.assertNotIn(forbidden, serialized)

    def test_maintenance_tie_retains_latch_and_ordinary_settlement(self) -> None:
        log = synthetic_r(
            "QREQ-OFF",
            self.visible,
            self.hidden,
            physical=PHYSICAL_BLOCKS[0],
            competition=COMPETITION_BLOCKS[0],
            **{"attention.b_related": 0.9, "attention.maintenance": 0.1},
        )
        joint = next(row for row in log["candidates"] if row["signature"] == "inspect-A-shelter-joint")
        latch = next(row for row in log["candidates"] if row["signature"] == "inspect-A-shelter-latch")
        self.assertEqual(joint["attention_draw"], latch["attention_draw"])
        self.assertTrue(joint["selected"])
        self.assertFalse(latch["selected"])
        self.assertEqual(log["attempts"][0]["resources"], ["one_time_unit"])
        self.assertEqual(log["settlements"][0]["status"], "SUCCESS")

    def test_labels_are_posthoc_and_raw_trajectory_is_identical(self) -> None:
        logs = [
            synthetic_r(arm, self.visible, self.hidden, physical=PHYSICAL_BLOCKS[0], competition=COMPETITION_BLOCKS[0])
            for arm in ("L-OFF", "L-ON", "L-RENAME", "L-PRESENT")
        ]
        self.assertEqual(len({log["trajectory_hash"] for log in logs}), 1)
        projections = [{field: log[field] for field in RAW_TRAJECTORY_FIELDS} for log in logs]
        self.assertTrue(all(projection == projections[0] for projection in projections[1:]))
        for mode, log in zip(("off", "on", "renamed", "presented"), logs, strict=True):
            overlay = build_posthoc_overlay(mode, log)
            self.assertEqual(log["trajectory_hash"], logs[0]["trajectory_hash"])
            self.assertIn("labels", overlay)

    def test_hid_control_never_acquires_b_source_identity(self) -> None:
        self.assertFalse(self.hidden["anchors"]["T0_A_acquired_move_event"])
        t0_projection = next(
            row for row in self.hidden["events"]
            if row["kind"] == "local_observation" and row["details"].get("sensory_projection") == "T0_object_motion"
        )
        self.assertEqual(t0_projection["details"]["perceived_actor"], "unresolved_actor")
        acquired = {
            row["event_id"]
            for row in self.hidden["events"]
            if row.get("actor") == "A" or "A" in row.get("visible_to", [])
        }
        self.assertNotIn(self.hidden["anchors"]["T0_move_event"], acquired)

    def test_engine_api_has_no_label_or_expected_result_input(self) -> None:
        for function in (engine.run_formation, engine.run_confirmation, engine._prepare_t3, engine._generate_boundary_one_candidates):
            parameters = set(inspect.signature(function).parameters)
            self.assertTrue(parameters.isdisjoint({"label", "overlay", "expected_result", "expected_outcome"}))


if __name__ == "__main__":
    unittest.main()
