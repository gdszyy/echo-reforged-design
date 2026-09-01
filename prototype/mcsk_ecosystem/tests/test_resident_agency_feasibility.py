from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.resident_agency import assess_candidate_feasibility


def _candidate(signature: str) -> dict[str, object]:
    return {
        "signature": signature,
        "primitives": ["physical-primitive"],
        "operation_intent": "physical-operation",
        "local_change": "local-change",
        "expected_observable": "settled-or-rejected",
        "target_actor_id": "p002",
    }


def _origin(signature: str) -> dict[str, object]:
    return {
        "affordance_id": f"affordance:{signature}",
        "knowledge_id": f"knowledge:{signature}",
        "source_event_id": f"event:knowledge:{signature}",
        "certainty_u64": 100,
        "contributing_goal_id": "goal:p002:nutrition:abc",
        "reason": "source-backed-affordance",
    }


def _known_context() -> dict[str, object]:
    return {
        "own_location_id": "field",
        "known_account_balances": {"acct:p002": {"food": 0}},
        "known_object_ids": ["object:harvest-knife"],
        "known_neighbor_ids": ["outpost"],
        "known_source_locations": {"wild-food": "field"},
        "known_recipe_locations": {},
        "known_rest_supported": True,
        "known_warming_supported": True,
        "known_cooling_supported": True,
        "known_last_rest_tick": None,
        "current_tick": 1,
        "capabilities": {
            "movement_work_u64": 100,
            "carry_capacity_u64": 10,
            "labor_u64": 100,
            "action_u64": 100,
        },
        "pending_move": None,
    }


class ResidentAgencyFeasibilityTests(unittest.TestCase):
    def _assess(
        self,
        signature: str,
        spec: dict[str, object],
        context: dict[str, object] | None = None,
    ) -> dict[str, object]:
        return assess_candidate_feasibility(
            actor_id="p002",
            candidates=[_candidate(signature)],
            specs={signature: spec},
            origins={signature: _origin(signature)},
            known_context=_known_context() if context is None else context,
        )[signature]

    def test_known_zero_balance_is_blocked_before_comparison(self) -> None:
        assessment = self._assess(
            "consume:food:acct:p002",
            {
                "operation": "consume_resource",
                "resource": "food",
                "source_account_id": "acct:p002",
                "destination_account_id": "sink:consumed",
                "amount": 1,
                "target_actor_id": "p002",
                "operation_domain": "food_consumption",
            },
        )
        self.assertEqual(assessment["status"], "known_blocked")
        self.assertEqual(
            assessment["blocker_codes"], ["known_insufficient_resource"]
        )

        care_context = _known_context()
        care_context["known_account_balances"] = {
            "acct:p002": {"basic_care": 1}
        }
        care_spec = {
            "operation": "consume_resource",
            "resource": "basic_care",
            "source_account_id": "acct:p002",
            "destination_account_id": "sink:consumed",
            "amount": 1,
            "target_actor_id": "p002",
            "operation_domain": "body_basic_care",
        }
        blocked_care = self._assess(
            "consume:basic_care:acct:p002", care_spec, care_context
        )
        self.assertEqual(blocked_care["status"], "known_blocked")
        self.assertEqual(
            blocked_care["blocker_codes"], ["known_prior_rest_unmet"]
        )
        care_context["known_last_rest_tick"] = 0
        startable_care = self._assess(
            "consume:basic_care:acct:p002", care_spec, care_context
        )
        self.assertEqual(startable_care["status"], "startable")

        warm_context = _known_context()
        warm_context["known_account_balances"] = {
            "acct:p002": {"thermal_support": 1}
        }
        warm_context["known_warming_supported"] = False
        warm_spec = {
            "operation": "consume_resource",
            "resource": "thermal_support",
            "source_account_id": "acct:p002",
            "destination_account_id": "sink:consumed",
            "amount": 1,
            "target_actor_id": "p002",
            "operation_domain": "body_warming",
        }
        blocked_warm = self._assess(
            "consume:thermal_support:acct:p002", warm_spec, warm_context
        )
        self.assertEqual(blocked_warm["status"], "known_blocked")
        self.assertEqual(
            blocked_warm["blocker_codes"],
            ["known_warming_unsupported_here"],
        )
        warm_context["known_warming_supported"] = True
        self.assertEqual(
            self._assess(
                "consume:thermal_support:acct:p002", warm_spec, warm_context
            )["status"],
            "startable",
        )

    def test_unknown_balance_remains_startable_and_can_fail_at_attempt(self) -> None:
        context = _known_context()
        context["known_account_balances"] = {}
        assessment = self._assess(
            "consume:food:acct:p002",
            {
                "operation": "consume_resource",
                "resource": "food",
                "source_account_id": "acct:p002",
                "destination_account_id": "sink:consumed",
                "amount": 1,
                "target_actor_id": "p002",
                "operation_domain": "food_consumption",
            },
            context,
        )
        self.assertEqual(assessment["status"], "startable")
        self.assertEqual(assessment["blocker_codes"], [])
        self.assertEqual(
            assessment["uncertainty_codes"],
            ["resource_balance_not_currently_known"],
        )

    def test_known_path_and_tool_constraints_are_named_and_all_items_retained(self) -> None:
        candidates = [
            _candidate("move:field:mine"),
            _candidate("gather:wild-food"),
            _candidate("remain:observe-local"),
        ]
        specs = {
            "move:field:mine": {
                "operation": "move",
                "from_location_id": "field",
                "to_location_id": "mine",
                "target_actor_id": "p002",
            },
            "gather:wild-food": {
                "operation": "gather_resource",
                "source_id": "wild-food",
                "resource": "food",
                "source_account_id": "env:wild-food",
                "destination_account_id": "acct:p002",
                "amount": 2,
                "target_actor_id": "p002",
                "required_tool_object_id": "object:missing-tool",
                "operation_domain": "ecology_gathering",
            },
            "remain:observe-local": {
                "operation": "remain",
                "target_actor_id": "p002",
            },
        }
        origins = {item["signature"]: _origin(item["signature"]) for item in candidates}
        origins["remain:observe-local"]["knowledge_id"] = None
        origins["remain:observe-local"]["reason"] = "all-known-options-hard-blocked"
        result = assess_candidate_feasibility(
            actor_id="p002",
            candidates=candidates,
            specs=specs,
            origins=origins,
            known_context=_known_context(),
        )
        self.assertEqual(set(result), set(specs))
        self.assertEqual(
            result["move:field:mine"]["blocker_codes"],
            ["known_path_not_adjacent"],
        )
        self.assertEqual(
            result["gather:wild-food"]["blocker_codes"],
            ["known_required_tool_unavailable"],
        )
        self.assertEqual(result["remain:observe-local"]["status"], "startable")

        detached = deepcopy(result)
        result["move:field:mine"]["blocker_codes"].append("tamper")
        self.assertNotEqual(result, detached)


if __name__ == "__main__":
    unittest.main()
