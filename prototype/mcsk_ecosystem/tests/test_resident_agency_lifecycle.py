from __future__ import annotations

import unittest

from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.resident_agency_fixture import create_resident_agency_fixture


def _actor_events(engine: EcosystemEngine, actor_id: str, tick: int) -> list[dict]:
    return [
        event
        for event in engine.journal.export()
        if event["actor_id"] == actor_id and event["tick"] == tick
    ]


class ResidentAgencyLifecycleTests(unittest.TestCase):
    def test_need_goal_feasibility_comparison_precede_selection_and_attempt(self) -> None:
        fixture = create_resident_agency_fixture()
        engine = fixture.engine
        engine.advance(1)

        expected_private_chain = [
            "decision_boundary_opened",
            "observation_recorded",
            "interpretation_formed",
            "belief_updated",
            "need_signals_derived",
            "goal_transitioned",
            "candidates_generated",
            "candidate_feasibility_assessed",
            "candidates_compared",
            "candidate_selected",
        ]
        for actor_id in sorted(engine.state["actors"]):
            kinds = [event["kind"] for event in _actor_events(engine, actor_id, 1)]
            positions = [kinds.index(kind) for kind in expected_private_chain]
            self.assertEqual(positions, sorted(positions), actor_id)
            self.assertIn("action_attempted", kinds)
            self.assertIn("action_settled", kinds)

        p000 = _actor_events(engine, "p000", 1)
        need = next(event for event in p000 if event["kind"] == "need_signals_derived")
        goal = next(event for event in p000 if event["kind"] == "goal_transitioned")
        candidates = next(event for event in p000 if event["kind"] == "candidates_generated")
        selection = next(event for event in p000 if event["kind"] == "candidate_selected")
        self.assertEqual([item["domain"] for item in need["payload"]["signals"]], ["nutrition"])
        self.assertEqual(
            [item["status"] for item in goal["payload"]["goals"]], ["active"]
        )
        self.assertEqual(
            {item["signature"] for item in candidates["payload"]["candidates"]},
            {"consume:food:acct:p000", "remain:observe-local"},
        )
        self.assertEqual(
            selection["payload"]["candidate"]["signature"],
            "consume:food:acct:p000",
        )
        self.assertEqual(
            selection["payload"]["choice_source"], "autonomous_comparison"
        )

    def test_no_affordance_remain_has_named_reason_and_preserved_blockers(self) -> None:
        engine = create_resident_agency_fixture().engine
        engine.advance(1)
        p007 = _actor_events(engine, "p007", 1)
        candidates = next(event for event in p007 if event["kind"] == "candidates_generated")
        comparison = next(event for event in p007 if event["kind"] == "candidates_compared")
        selection = next(event for event in p007 if event["kind"] == "candidate_selected")
        self.assertEqual(
            [item["signature"] for item in candidates["payload"]["candidates"]],
            ["remain:observe-local"],
        )
        self.assertEqual(
            candidates["payload"]["agency_candidate_origins"]["remain:observe-local"][
                "reason"
            ],
            "need-without-known-affordance",
        )
        self.assertEqual(
            comparison["payload"]["comparison"]["nondominated_frontier"],
            ["remain:observe-local"],
        )
        self.assertEqual(
            selection["payload"]["selection_reason"],
            "need-without-known-affordance",
        )


if __name__ == "__main__":
    unittest.main()
