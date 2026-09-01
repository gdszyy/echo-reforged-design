from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.resident_adult_fixture import create_resident_adult_fixture
from mcsk_ecosystem.state import StateReducer


def _mechanism_trace(engine: EcosystemEngine) -> list[tuple[str, str, object]]:
    return [
        (
            event["actor_id"],
            event["kind"],
            (
                event["payload"]["comparison"]["selected_signature"]
                if event["kind"] == "candidates_compared"
                else event["payload"]["adjustments"]
            ),
        )
        for event in engine.journal.events
        if event["kind"] in {"adult_personality_assessed", "candidates_compared"}
    ]


class ResidentAdultM4AIntegrationTests(unittest.TestCase):
    def test_callable_rules_and_personality_assessments_precede_comparison(self) -> None:
        engine = create_resident_adult_fixture().engine
        engine.advance(1)
        events = engine.journal.events
        assessments = [
            event for event in events if event["kind"] == "adult_personality_assessed"
        ]
        self.assertEqual(
            {event["actor_id"] for event in assessments},
            {f"p{index:03d}" for index in range(2, 8)},
        )
        for assessment in assessments:
            adjustments = assessment["payload"]["adjustments"]
            self.assertIn("rule_callability", adjustments)
            self.assertIn("goal_persistence", adjustments)
            self.assertIn("comparison_estimates", adjustments)
            self.assertNotIn("action", repr(adjustments).lower())
            comparison = next(
                event
                for event in events
                if event["kind"] == "candidates_compared"
                and event["actor_id"] == assessment["actor_id"]
                and event["payload"]["decision_id"]
                == assessment["payload"]["decision_id"]
            )
            self.assertIn(assessment["event_id"], comparison["parent_event_ids"])

        for actor_id in ("p000", "p001"):
            self.assertFalse(
                any(event["actor_id"] == actor_id for event in assessments)
            )

    def test_distinct_adults_complete_minimum_survival_window(self) -> None:
        engine = create_resident_adult_fixture().engine
        engine.advance(12)
        selected_by_actor: dict[str, list[str]] = {}
        for event in engine.journal.events:
            if event["kind"] == "candidates_compared":
                selected_by_actor.setdefault(event["actor_id"], []).append(
                    event["payload"]["comparison"]["selected_signature"]
                )
        for actor_id in (f"p{index:03d}" for index in range(2, 8)):
            self.assertTrue(engine.state["actors"][actor_id]["alive"])
            channels = engine.state["resident_body"]["actors"][actor_id]["channels"]
            self.assertGreater(channels["nutrition_u64"], 0)
            self.assertGreater(channels["thermal_load_i64"], -200)
            self.assertEqual(len(selected_by_actor[actor_id]), 12)
        self.assertTrue(
            any(
                signature != "remain:observe-local"
                for actor_id in ("p002", "p003", "p007")
                for signature in selected_by_actor[actor_id]
            )
        )

    def test_same_seed_replay_snapshot_and_continuation_are_exact(self) -> None:
        continuous = create_resident_adult_fixture().engine
        continuous.advance(4)

        prefix = create_resident_adult_fixture().engine
        prefix.advance(2)
        prefix_events = prefix.journal.export()
        snapshot = prefix.capture_snapshot()
        verified = StateReducer.from_verified_snapshot(
            snapshot["state"],
            sequence=snapshot["sequence"],
            prior_events=prefix_events,
        )
        self.assertEqual(verified.snapshot_hash(), snapshot["state_hash"])

        resumed = EcosystemEngine.from_events(deepcopy(prefix.config), prefix_events)
        resumed.advance(2)
        self.assertEqual(resumed.state, continuous.state)
        self.assertEqual(
            resumed.journal.canonical_bytes(), continuous.journal.canonical_bytes()
        )

        same_seed = create_resident_adult_fixture().engine
        same_seed.advance(4)
        self.assertEqual(
            same_seed.journal.canonical_bytes(), continuous.journal.canonical_bytes()
        )

    def test_removing_display_names_does_not_change_mechanism_trace(self) -> None:
        named = create_resident_adult_fixture().engine
        unnamed = create_resident_adult_fixture().engine
        for actor in unnamed.reducer.state["actors"].values():
            actor.pop("display_name", None)
        named.advance(1)
        unnamed.advance(1)
        self.assertEqual(_mechanism_trace(named), _mechanism_trace(unnamed))


if __name__ == "__main__":
    unittest.main()
