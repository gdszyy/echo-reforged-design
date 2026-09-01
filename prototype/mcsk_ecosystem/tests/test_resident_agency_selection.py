from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.resident_agency import compare_agency_candidates


def _policy() -> dict[str, object]:
    return {
        "schema_version": "mcsk-resident-agency-comparison-policy-v1",
        "emergency_horizon_ticks": 3,
        "tie_break_policy_id": "source-backed-frontier-keyed-v1",
        "criteria": [
            "harm_window_fit",
            "progress",
            "time_to_effect",
            "reversibility",
            "risk",
            "uncertainty",
            "resource_opportunity",
        ],
    }


def _candidate(signature: str) -> dict[str, object]:
    return {
        "signature": signature,
        "primitives": ["physical-primitive"],
        "operation_intent": "physical-operation",
        "local_change": "local-change",
        "expected_observable": "settled-or-rejected",
        "target_actor_id": "p002",
    }


def _assessment(
    *, blocked: list[str] | None = None
) -> dict[str, object]:
    blocker_codes = [] if blocked is None else blocked
    return {
        "status": "known_blocked" if blocker_codes else "startable",
        "blocker_codes": blocker_codes,
        "uncertainty_codes": [],
        "evidence_event_ids": ["event:knowledge"],
        "physical_commitment_sha256": "a" * 64,
    }


def _evidence(
    *,
    progress: str,
    time_to_effect: int | None,
    risk: int,
    uncertainty: int = 0,
    opportunity: int = 0,
) -> dict[str, object]:
    return {
        "progress_kind": progress,
        "time_to_effect_ticks": time_to_effect,
        "reversibility": "reversible",
        "risk_u64": risk,
        "uncertainty_u64": uncertainty,
        "resource_opportunity_cost_u64": opportunity,
        "evidence_event_ids": ["event:knowledge"],
    }


def _goal(time_to_harm: int | None = 2) -> dict[str, object]:
    return {
        "goal_id": "goal:p002:nutrition:abc",
        "actor_id": "p002",
        "domain": "nutrition",
        "status": "active",
        "horizon_or_deadline": {
            "horizon_ticks": 12,
            "estimated_time_to_harm": time_to_harm,
        },
    }


class ResidentAgencySelectionTests(unittest.TestCase):
    def _compare(
        self,
        signatures: list[str],
        assessments: dict[str, dict[str, object]],
        evidence: dict[str, dict[str, object]],
        *,
        seed: int = 2026080502,
        time_to_harm: int | None = 2,
    ) -> dict[str, object]:
        return compare_agency_candidates(
            actor_id="p002",
            active_goal=_goal(time_to_harm),
            candidates=[_candidate(item) for item in signatures],
            assessments=assessments,
            comparison_evidence=evidence,
            origins={
                item: {
                    "source_event_id": f"event:origin:{item}",
                    "reason": "source-backed-affordance",
                }
                for item in signatures
            },
            policy=_policy(),
            seed=seed,
            world_step=4,
        )

    def test_hard_constraints_precede_contextual_comparison(self) -> None:
        signatures = ["consume:food:acct:p002", "remain:observe-local"]
        blocked = self._compare(
            signatures,
            {
                signatures[0]: _assessment(blocked=["known_insufficient_resource"]),
                signatures[1]: _assessment(),
            },
            {
                signatures[0]: _evidence(progress="direct", time_to_effect=1, risk=0),
                signatures[1]: _evidence(progress="none", time_to_effect=None, risk=0),
            },
        )
        self.assertEqual(blocked["selected_signature"], "remain:observe-local")
        self.assertEqual(
            blocked["preserved_unselected"]["consume:food:acct:p002"],
            "known_blocked:known_insufficient_resource",
        )

    def test_urgent_harm_window_prefers_direct_progress_without_utility(self) -> None:
        signatures = ["consume:food:acct:p002", "remain:observe-local"]
        result = self._compare(
            signatures,
            {item: _assessment() for item in signatures},
            {
                signatures[0]: _evidence(progress="direct", time_to_effect=1, risk=3),
                signatures[1]: _evidence(progress="none", time_to_effect=None, risk=0),
            },
        )
        self.assertEqual(result["selected_signature"], signatures[0])
        self.assertEqual(result["nondominated_frontier"], [signatures[0]])
        relation = result["pairwise_relations"][0]
        self.assertEqual(relation["criterion"], "harm_window_fit")
        self.assertNotIn("utility", repr(result).casefold())
        self.assertEqual(
            result["preserved_unselected"]["remain:observe-local"],
            "dominated:harm_window_fit",
        )

        # Counterexample: both choices fit the lethal window, but only one
        # produces relief before the slower movement can complete.
        signatures = [
            "consume:thermal_support:acct:p003",
            "move:route:river:outpost",
        ]
        result = self._compare(
            signatures,
            {item: _assessment() for item in signatures},
            {
                signatures[0]: _evidence(
                    progress="direct", time_to_effect=1, risk=0
                ),
                signatures[1]: _evidence(
                    progress="indirect", time_to_effect=2, risk=0
                ),
            },
            time_to_harm=3,
        )
        self.assertEqual(result["selected_signature"], signatures[0])
        self.assertEqual(result["nondominated_frontier"], [signatures[0]])
        self.assertEqual(
            result["pairwise_relations"][0]["criterion"],
            "harm_window_time_to_effect",
        )
        self.assertNotIn("utility", repr(result).casefold())

    def test_unresolved_source_backed_frontier_uses_only_deterministic_tie_break(self) -> None:
        signatures = ["gather:wild-food", "move:field:outpost"]
        assessments = {item: _assessment() for item in signatures}
        evidence = {
            signatures[0]: _evidence(progress="direct", time_to_effect=3, risk=8),
            signatures[1]: _evidence(progress="indirect", time_to_effect=2, risk=1),
        }
        left = self._compare(
            signatures, deepcopy(assessments), deepcopy(evidence), time_to_harm=8
        )
        right = self._compare(
            signatures, deepcopy(assessments), deepcopy(evidence), time_to_harm=8
        )
        self.assertEqual(left, right)
        self.assertEqual(set(left["nondominated_frontier"]), set(signatures))
        self.assertTrue(left["tie_break_record"]["applied"])
        self.assertEqual(set(left["unresolved_signatures"]), set(signatures))
        self.assertIn(left["selected_signature"], signatures)
        unselected = next(item for item in signatures if item != left["selected_signature"])
        self.assertEqual(
            left["preserved_unselected"][unselected], "unresolved_tie_break"
        )


if __name__ == "__main__":
    unittest.main()
