from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.resident_agency import transition_goals


def _goal_policy() -> dict[str, object]:
    return {
        "schema_version": "mcsk-resident-agency-goal-policy-v1",
        "emergency_horizon_ticks": 3,
        "domain_context_order": ["injury", "thermal", "hydration", "nutrition"],
        "targets": [
            {
                "domain": "nutrition",
                "target_condition": {
                    "channel": "nutrition_u64",
                    "minimum_i64": 60,
                    "maximum_i64": 100,
                },
                "horizon_ticks": 12,
                "pause_condition": "more_immediate_reversible_harm",
                "replace_condition": "known_blocker_with_startable_competitor",
                "abandon_condition": "need_no_longer_present",
            },
            {
                "domain": "thermal",
                "target_condition": {
                    "channel": "thermal_load_i64",
                    "minimum_i64": -20,
                    "maximum_i64": 20,
                },
                "horizon_ticks": 4,
                "pause_condition": "more_immediate_reversible_harm",
                "replace_condition": "known_blocker_with_startable_competitor",
                "abandon_condition": "need_no_longer_present",
            },
            {
                "domain": "hydration",
                "target_condition": {
                    "channel": "hydration_u64",
                    "minimum_i64": 60,
                    "maximum_i64": 100,
                },
                "horizon_ticks": 8,
                "pause_condition": "more_immediate_reversible_harm",
                "replace_condition": "known_blocker_with_startable_competitor",
                "abandon_condition": "need_no_longer_present",
            },
            {
                "domain": "injury",
                "target_condition": {
                    "channel": "injury_u64",
                    "minimum_i64": 0,
                    "maximum_i64": 20,
                },
                "horizon_ticks": 4,
                "pause_condition": "more_immediate_reversible_harm",
                "replace_condition": "known_blocker_with_startable_competitor",
                "abandon_condition": "need_no_longer_present",
            },
        ],
    }


def _need(
    domain: str,
    *,
    signal_id: str,
    time_to_harm: int | None,
    blockers: list[str] | None = None,
) -> dict[str, object]:
    channel = {
        "nutrition": "nutrition_u64",
        "hydration": "hydration_u64",
        "thermal": "thermal_load_i64",
        "injury": "injury_u64",
    }[domain]
    return {
        "schema_version": "mcsk-resident-need-signal-v1",
        "signal_id": signal_id,
        "actor_id": "p002",
        "domain": domain,
        "current_condition": {
            "channel": channel,
            "value_i64": 30,
            "relation_to_acceptable_range": "below_acceptable"
            if domain != "injury"
            else "above_acceptable",
        },
        "acceptable_range": {"minimum_i64": 0, "maximum_i64": 20},
        "direction_and_rate": {
            "delta_i64_per_world_step": -2,
            "trend": "toward_harm",
            "source": "observed_body_transition",
        },
        "estimated_time_to_harm": time_to_harm,
        "reversibility": "reversible_with_material_support",
        "certainty_and_evidence": {
            "certainty_u64": 100,
            "evidence_event_ids": ["event:body:p002"],
        },
        "currently_blocked_by": [] if blockers is None else blockers,
        "source_event_ids": ["event:body:p002"],
    }


class ResidentAgencyGoalTests(unittest.TestCase):
    def _transition(
        self,
        needs: list[dict[str, object]],
        prior: list[dict[str, object]] | None = None,
        *,
        need_event_id: str,
    ) -> list[dict[str, object]]:
        return transition_goals(
            actor_id="p002",
            need_signals=needs,
            prior_goals=[] if prior is None else prior,
            policy=_goal_policy(),
            need_event_id=need_event_id,
        )

    def test_goal_pauses_for_immediate_thermal_harm_then_resumes_same_id(self) -> None:
        nutrition = _need(
            "nutrition", signal_id="need:nutrition:1", time_to_harm=12
        )
        first = self._transition([nutrition], need_event_id="event:need:1")
        self.assertEqual([goal["status"] for goal in first], ["active"])
        nutrition_goal_id = first[0]["goal_id"]

        thermal = _need("thermal", signal_id="need:thermal:1", time_to_harm=2)
        second = self._transition(
            [nutrition, thermal], first, need_event_id="event:need:2"
        )
        by_domain = {goal["domain"]: goal for goal in second}
        self.assertEqual(by_domain["nutrition"]["status"], "paused")
        self.assertEqual(
            by_domain["nutrition"]["transition_reason"],
            "more_immediate_reversible_harm",
        )
        self.assertEqual(by_domain["thermal"]["status"], "active")

        third = self._transition([nutrition], second, need_event_id="event:need:3")
        by_domain = {goal["domain"]: goal for goal in third}
        self.assertEqual(by_domain["thermal"]["status"], "completed")
        self.assertEqual(by_domain["nutrition"]["status"], "active")
        self.assertEqual(by_domain["nutrition"]["goal_id"], nutrition_goal_id)
        self.assertEqual(by_domain["nutrition"]["transition_reason"], "resumed")
        self._assert_blocked_fatal_hydration_pauses_and_resumes()
        self._assert_blocked_fatal_hydration_beats_paused_preference()

    def test_known_blocked_goal_is_replaced_by_startable_competitor(self) -> None:
        blocked = _need(
            "nutrition",
            signal_id="need:nutrition:blocked",
            time_to_harm=8,
            blockers=["missing_known_food_affordance"],
        )
        prior = self._transition([blocked], need_event_id="event:need:blocked:1")
        injury = _need("injury", signal_id="need:injury:1", time_to_harm=6)
        changed = self._transition(
            [blocked, injury], prior, need_event_id="event:need:blocked:2"
        )
        by_domain = {goal["domain"]: goal for goal in changed}
        self.assertEqual(by_domain["nutrition"]["status"], "replaced")
        self.assertEqual(
            by_domain["nutrition"]["transition_reason"],
            "known_blocker_with_startable_competitor",
        )
        self.assertEqual(by_domain["injury"]["status"], "active")
        self._assert_non_emergency_blocked_hydration_uses_normal_replacement()

    def _assert_blocked_fatal_hydration_pauses_and_resumes(self) -> None:
        injury = _need("injury", signal_id="need:injury:1", time_to_harm=6)
        first = self._transition([injury], need_event_id="event:need:1")
        injury_goal_id = first[0]["goal_id"]
        hydration = _need(
            "hydration",
            signal_id="need:hydration:fatal",
            time_to_harm=3,
            blockers=["missing_known_affordance"],
        )
        second = self._transition(
            [injury, hydration], first, need_event_id="event:need:2"
        )
        by_domain = {goal["domain"]: goal for goal in second}
        self.assertEqual(by_domain["injury"]["status"], "paused")
        self.assertEqual(by_domain["hydration"]["status"], "active")
        self.assertEqual(
            hydration["currently_blocked_by"],
            ["missing_known_affordance"],
        )
        self.assertEqual(
            by_domain["hydration"]["horizon_or_deadline"][
                "estimated_time_to_harm"
            ],
            3,
        )

        third = self._transition([injury], second, need_event_id="event:need:3")
        by_domain = {goal["domain"]: goal for goal in third}
        self.assertEqual(by_domain["hydration"]["status"], "completed")
        self.assertEqual(by_domain["injury"]["status"], "active")
        self.assertEqual(by_domain["injury"]["goal_id"], injury_goal_id)
        self.assertEqual(by_domain["injury"]["transition_reason"], "resumed")

    def _assert_blocked_fatal_hydration_beats_paused_preference(self) -> None:
        injury = _need("injury", signal_id="need:injury:1", time_to_harm=8)
        first = self._transition([injury], need_event_id="event:need:1")
        thermal = _need("thermal", signal_id="need:thermal:1", time_to_harm=2)
        second = self._transition(
            [injury, thermal], first, need_event_id="event:need:2"
        )
        self.assertEqual(
            {goal["domain"]: goal["status"] for goal in second},
            {"injury": "paused", "thermal": "active"},
        )

        long_thermal = _need(
            "thermal", signal_id="need:thermal:long", time_to_harm=30
        )
        nutrition = _need(
            "nutrition", signal_id="need:nutrition:1", time_to_harm=8
        )
        hydration = _need(
            "hydration",
            signal_id="need:hydration:fatal",
            time_to_harm=1,
            blockers=["missing_known_affordance"],
        )
        third = self._transition(
            [injury, long_thermal, nutrition, hydration],
            second,
            need_event_id="event:need:3",
        )
        by_domain = {goal["domain"]: goal for goal in third}
        self.assertEqual(by_domain["hydration"]["status"], "active")
        self.assertEqual(by_domain["thermal"]["status"], "paused")
        self.assertEqual(by_domain["injury"]["status"], "paused")
        self.assertEqual(by_domain["nutrition"]["status"], "paused")

    def _assert_non_emergency_blocked_hydration_uses_normal_replacement(self) -> None:
        hydration = _need(
            "hydration",
            signal_id="need:hydration:blocked",
            time_to_harm=5,
            blockers=["missing_known_affordance"],
        )
        first = self._transition([hydration], need_event_id="event:need:1")
        injury = _need("injury", signal_id="need:injury:1", time_to_harm=6)
        second = self._transition(
            [hydration, injury], first, need_event_id="event:need:2"
        )
        by_domain = {goal["domain"]: goal for goal in second}
        self.assertEqual(by_domain["hydration"]["status"], "replaced")
        self.assertEqual(by_domain["injury"]["status"], "active")

    def test_goal_transition_is_deterministic_and_detached(self) -> None:
        needs = [_need("nutrition", signal_id="need:nutrition:1", time_to_harm=12)]
        left = self._transition(deepcopy(needs), need_event_id="event:need:1")
        right = self._transition(deepcopy(needs), need_event_id="event:need:1")
        self.assertEqual(left, right)
        left[0]["competing_goal_ids"].append("tamper")  # type: ignore[union-attr]
        self.assertEqual(right[0]["competing_goal_ids"], [])


if __name__ == "__main__":
    unittest.main()
