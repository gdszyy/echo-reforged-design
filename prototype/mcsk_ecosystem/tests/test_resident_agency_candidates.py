from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.resident_agency import generate_agency_candidates


def _goal() -> dict[str, object]:
    return {
        "schema_version": "mcsk-resident-goal-v1",
        "goal_id": "goal:p002:nutrition:abc",
        "actor_id": "p002",
        "domain": "nutrition",
        "status": "active",
        "target_condition": {
            "channel": "nutrition_u64",
            "minimum_i64": 60,
            "maximum_i64": 100,
        },
        "originating_need_event_id": "event:need:p002",
        "originating_need_signal_id": "need:p002:nutrition:abc",
        "horizon_or_deadline": {
            "horizon_ticks": 12,
            "estimated_time_to_harm": 8,
        },
        "progress_evidence_event_ids": ["event:need:p002"],
        "competing_goal_ids": [],
        "transition_reason": "need_became_actionable",
        "prior_goal_event_id": None,
        "abandon_pause_replace_conditions": {
            "abandon": "need_no_longer_present",
            "pause": "more_immediate_reversible_harm",
            "replace": "known_blocker_with_startable_competitor",
        },
    }


def _knowledge(
    knowledge_id: str,
    spec: dict[str, object],
) -> dict[str, object]:
    return {
        "knowledge_id": knowledge_id,
        "source_event_id": f"event:knowledge:{knowledge_id}",
        "certainty_u64": 100,
        "supports_domains": ["nutrition"],
        "physical_spec": spec,
    }


class ResidentAgencyCandidateTests(unittest.TestCase):
    def _generate(
        self, knowledge: list[dict[str, object]]
    ) -> dict[str, object]:
        return generate_agency_candidates(
            actor_id="p002",
            active_goal=_goal(),
            knowledge_items=knowledge,
            observation={
                "own_location_id": "field",
                "own_account_id": "acct:p002",
            },
        )

    def test_same_goal_different_knowledge_and_path_changes_candidates(self) -> None:
        owned = _knowledge(
            "owned-food",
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
        source = _knowledge(
            "wild-food",
            {
                "operation": "gather_resource",
                "source_id": "wild-food",
                "resource": "food",
                "source_account_id": "env:wild-food",
                "destination_account_id": "acct:p002",
                "amount": 2,
                "target_actor_id": "p002",
                "required_tool_object_id": "object:harvest-knife",
                "operation_domain": "ecology_gathering",
            },
        )
        path = _knowledge(
            "path-to-outpost",
            {
                "operation": "move",
                "from_location_id": "field",
                "to_location_id": "outpost",
                "target_actor_id": "p002",
            },
        )

        owned_signatures = {
            item["signature"] for item in self._generate([owned])["candidates"]
        }
        source_signatures = {
            item["signature"] for item in self._generate([source])["candidates"]
        }
        path_signatures = {
            item["signature"] for item in self._generate([path])["candidates"]
        }
        self.assertNotEqual(owned_signatures, source_signatures)
        self.assertNotEqual(source_signatures, path_signatures)
        self.assertTrue(any(item.startswith("consume:") for item in owned_signatures))
        self.assertTrue(any(item.startswith("gather:") for item in source_signatures))
        self.assertTrue(any(item.startswith("move:") for item in path_signatures))

    def test_no_known_affordance_yields_only_sourced_remain(self) -> None:
        result = self._generate([])
        self.assertEqual(
            [item["signature"] for item in result["candidates"]],
            ["remain:observe-local"],
        )
        self.assertEqual(
            result["origins"]["remain:observe-local"]["reason"],
            "need-without-known-affordance",
        )
        self.assertEqual(
            result["specs"]["remain:observe-local"],
            {"operation": "remain", "target_actor_id": "p002"},
        )

    def test_candidates_have_no_goal_or_script_leakage_and_are_detached(self) -> None:
        knowledge = _knowledge(
            "owned-food",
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
        left = self._generate([knowledge])
        right = self._generate([deepcopy(knowledge)])
        self.assertEqual(left, right)
        forbidden = ("goal", "need", "script", "fixture", "holdout", "success")
        for candidate in left["candidates"]:
            text = " ".join(
                str(value) for value in candidate.values() if not isinstance(value, list)
            ).casefold()
            text += " " + " ".join(candidate["primitives"]).casefold()
            self.assertFalse(any(token in text for token in forbidden), text)
        left["candidates"][0]["signature"] = "tamper"
        self.assertNotEqual(left, right)


if __name__ == "__main__":
    unittest.main()
