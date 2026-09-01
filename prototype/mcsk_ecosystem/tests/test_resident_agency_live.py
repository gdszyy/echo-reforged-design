from __future__ import annotations

from collections import Counter
import unittest

from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.live_mine_world import (
    advance_resident_agency_live_world,
    create_resident_agency_live_engine,
)
from mcsk_ecosystem.resident_agency_fixture import OBSERVATION_WINDOW_TICKS
from mcsk_ecosystem.resident_body import HOLDOUT_MODE


class ResidentAgencyLiveTests(unittest.TestCase):
    def _events(
        self, engine, *, tick: int, actor_id: str, kind: str
    ) -> list[dict]:
        return [
            event
            for event in engine.journal.export()
            if event["tick"] == tick
            and event["actor_id"] == actor_id
            and event["kind"] == kind
        ]

    def test_player_wait_selects_the_generated_remain_candidate(self) -> None:
        engine = create_resident_agency_live_engine()
        advance_resident_agency_live_world(engine, {"kind": "wait"})

        selection = self._events(
            engine, tick=1, actor_id="p003", kind="candidate_selected"
        )[0]
        self.assertEqual(selection["payload"]["choice_source"], "player_input")
        self.assertEqual(
            selection["payload"]["candidate"]["signature"],
            "remain:observe-local",
        )
        self.assertEqual(
            selection["payload"]["selection_reason"], "player-requested-wait"
        )
        self.assertEqual(
            len(self._events(engine, tick=1, actor_id="p003", kind="action_attempted")),
            1,
        )
        self.assertEqual(
            len(self._events(engine, tick=1, actor_id="p003", kind="action_settled")),
            1,
        )

    def test_player_move_must_reference_a_sourced_startable_candidate(self) -> None:
        engine = create_resident_agency_live_engine()
        advance_resident_agency_live_world(
            engine, {"kind": "move", "to_scene_id": "route:river"}
        )

        selection = self._events(
            engine, tick=1, actor_id="p003", kind="candidate_selected"
        )[0]
        self.assertEqual(selection["payload"]["choice_source"], "player_input")
        self.assertEqual(
            selection["payload"]["physical_commitment"]["operation"], "move"
        )
        candidate_event = next(
            event
            for event in engine.journal.export()
            if event["event_id"] in selection["parent_event_ids"]
            and event["kind"] == "candidates_generated"
        )
        self.assertIn(
            selection["payload"]["candidate"],
            candidate_event["payload"]["candidates"],
        )

    def test_unknown_player_path_fails_before_any_world_step_write(self) -> None:
        engine = create_resident_agency_live_engine()
        before_journal = engine.journal.canonical_bytes()
        before_state = engine.reducer.snapshot_hash()

        with self.assertRaisesRegex(ContractViolation, "adjacent|known path"):
            advance_resident_agency_live_world(
                engine, {"kind": "move", "to_scene_id": "mine"}
            )

        self.assertEqual(engine.journal.canonical_bytes(), before_journal)
        self.assertEqual(engine.reducer.snapshot_hash(), before_state)

    def test_twelve_player_waits_keep_every_actor_on_the_same_chain(self) -> None:
        engine = create_resident_agency_live_engine()
        for _ in range(OBSERVATION_WINDOW_TICKS):
            advance_resident_agency_live_world(engine, {"kind": "wait"})

        events = engine.journal.export()
        selections = [event for event in events if event["kind"] == "candidate_selected"]
        player_waits = [
            event
            for event in selections
            if event["actor_id"] == "p003"
            and event["payload"]["choice_source"] == "player_input"
            and event["payload"]["selection_reason"] == "player-requested-wait"
        ]
        npc_remain = [
            event
            for event in selections
            if event["actor_id"] != "p003"
            and event["payload"]["physical_commitment"]["operation"] == "remain"
        ]
        self.assertEqual(len(selections), 8 * OBSERVATION_WINDOW_TICKS)
        self.assertEqual(len(player_waits), OBSERVATION_WINDOW_TICKS)
        self.assertEqual(len(npc_remain), 75)
        self.assertEqual(
            Counter(
                event["payload"]["physical_commitment"]["operation"]
                for event in selections
            ),
            Counter({"remain": 87, "consume_resource": 5, "move": 4}),
        )
        self.assertEqual(
            Counter(event["payload"]["selection_reason"] for event in selections),
            Counter(
                {
                    "all-known-options-hard-blocked": 43,
                    "contextual-partial-order": 9,
                    "goal-not-actionable-this-step": 12,
                    "need-without-known-affordance": 20,
                    "player-requested-wait": 12,
                }
            ),
        )
        self.assertTrue(
            all(event["payload"]["selection_reason"] for event in npc_remain)
        )
        for tick in range(1, OBSERVATION_WINDOW_TICKS + 1):
            for actor_id in [f"p{index:03d}" for index in range(8)]:
                actor_kinds = [
                    event["kind"]
                    for event in events
                    if event["tick"] == tick and event["actor_id"] == actor_id
                ]
                for required_kind in (
                    "need_signals_derived",
                    "goal_transitioned",
                    "candidates_generated",
                    "candidate_feasibility_assessed",
                    "candidates_compared",
                    "candidate_selected",
                    "action_attempted",
                    "action_settled",
                ):
                    self.assertIn(required_kind, actor_kinds)

    def test_holdout_uses_preregistered_invariants_without_calibration_golden(self) -> None:
        with self.assertRaisesRegex(
            ContractViolation, "holdout fixture requires explicit authorization"
        ):
            create_resident_agency_live_engine(mode=HOLDOUT_MODE)


if __name__ == "__main__":
    unittest.main()
