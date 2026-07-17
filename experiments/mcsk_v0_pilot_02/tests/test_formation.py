from __future__ import annotations

import unittest

from mcsk_v0_pilot_02.contracts import ContractViolation
from mcsk_v0_pilot_02.engine import create_t0, run_formation

from tests.common import GENERATOR, f_conditions


def _formation(source_arm: str, conditions: dict[str, float]):
    return run_formation(
        run_id=f"SYNTHETIC-{source_arm}",
        slot=0,
        seed=1,
        source_arm=source_arm,
        conditions=conditions,
        generator_config=GENERATOR,
    )


class FormationTests(unittest.TestCase):
    def test_full_four_ticks_run_even_when_both_states_form_immediately(self) -> None:
        log = _formation("VIS", f_conditions(episode=0.0, prospective=0.0))
        self.assertTrue(log["formation_complete"])
        self.assertEqual([row["tick"] for row in log["formation_ticks"]], [1, 2, 3, 4])
        self.assertEqual(log["formation_outcome"]["earliest_memory_tick"], 1)
        self.assertEqual(log["formation_outcome"]["earliest_prospective_tick"], 1)
        self.assertEqual(log["eligibility"], "FWD")
        self.assertEqual(log["checkpoint"]["tick"], 1)
        self.assertIsNone(log["mem_only_checkpoint"])

    def test_legal_nonformation_is_preserved_without_insertion(self) -> None:
        log = _formation("VIS", f_conditions())
        self.assertEqual(log["eligibility"], "NONE")
        self.assertEqual(log["verdict"], "INCONCLUSIVE")
        self.assertIsNone(log["checkpoint"])
        self.assertEqual(log["private_state"]["episodes"], [])
        self.assertEqual(log["private_state"]["prospective_fragments"], [])
        self.assertTrue(log["formation_outcome"]["legal_nonformation"])

    def test_mem_only_checkpoint_is_the_retained_f4_state(self) -> None:
        log = _formation("VIS", f_conditions(episode=0.0, prospective=0.99))
        self.assertEqual(log["eligibility"], "MEM")
        self.assertEqual(log["checkpoint"]["tick"], 1)
        self.assertEqual(log["mem_only_checkpoint"]["tick"], 4)
        certificate = log["mem_only_certificate"]
        self.assertTrue(certificate["eligible"])
        self.assertEqual(certificate["complete_ticks"], [1, 2, 3, 4])
        self.assertTrue(certificate["prospective_never_formed"])
        self.assertEqual(certificate["retained_at_F4"]["eligibility"], "MEM")
        self.assertEqual(log["private_state"]["prospective_fragments"], [])

    def test_hid_identity_projection_never_acquires_b_action_or_forms_fwd(self) -> None:
        _world, recorder, _trace, start = create_t0(source_visible=False)
        move_id = start["anchors"]["T0_move_event"]
        projection_id = start["anchors"]["T0_A_sensory_projection_event"]
        self.assertNotIn(move_id, recorder.acquired_event_ids("A"))
        self.assertIn(projection_id, recorder.acquired_event_ids("A"))
        with self.assertRaises(ContractViolation) as caught:
            recorder.require_fact(actor="A", fact_id=move_id)
        self.assertEqual(caught.exception.code, "KNOWLEDGE-UNKNOWN-READ")

        log = _formation("HID", f_conditions(episode=0.0, prospective=0.0))
        self.assertEqual(log["eligibility"], "CONTROL_ONLY")
        self.assertIsNone(log["checkpoint"])
        self.assertTrue(log["private_state"]["episodes"])
        self.assertEqual(log["private_state"]["episodes"][0]["source_actor"], "unresolved_actor")
        self.assertEqual(log["private_state"]["prospective_fragments"], [])
        self.assertFalse(any(item.get("target_actor") == "B" for item in log["private_state"]["prospective_fragments"]))

    def test_threshold_or_stop_condition_changes_are_rejected(self) -> None:
        altered = {**GENERATOR, "formation": {**GENERATOR["formation"], "episode_threshold": 0.29}}
        with self.assertRaises(ContractViolation) as caught:
            run_formation(
                run_id="SYNTHETIC-ALTERED",
                slot=0,
                seed=1,
                source_arm="VIS",
                conditions=f_conditions(),
                generator_config=altered,
            )
        self.assertEqual(caught.exception.code, "THRESHOLD-FROZEN")


if __name__ == "__main__":
    unittest.main()
