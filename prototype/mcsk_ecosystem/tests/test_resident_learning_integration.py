from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.resident_agency import assess_candidate_feasibility
from mcsk_ecosystem.resident_learning import (
    EPISTEMIC_NATURALISTIC_RULE,
    EPISTEMIC_SYMBOLIC_BELIEF,
    SOURCE_EXPRESSION_OR_RECORD,
    SOURCE_OBSERVED_DEMONSTRATION,
)
from mcsk_ecosystem.resident_learning_fixture import (
    create_resident_learning_fixture,
)


def _last_event(engine: EcosystemEngine, actor_id: str, kind: str) -> dict:
    return [
        event
        for event in engine.journal.events
        if event["actor_id"] == actor_id and event["kind"] == kind
    ][-1]


class ResidentLearningIntegrationTests(unittest.TestCase):
    def test_explicit_record_source_forks_belief_and_changes_next_candidates(self) -> None:
        engine = create_resident_learning_fixture().engine
        initial = engine.state["resident_body"]["actors"]
        pressure_fields = (
            "nutrition_u64",
            "hydration_u64",
            "thermal_load_i64",
            "sleep_debt_u64",
            "fatigue_u64",
            "pain_u64",
            "injury_u64",
        )
        self.assertEqual(
            {field: initial["p004"]["channels"][field] for field in pressure_fields},
            {field: initial["p006"]["channels"][field] for field in pressure_fields},
        )

        engine.advance(1)
        learning = engine.state["resident_learning"]["actors"]
        p004 = [
            rule
            for rule in learning["p004"]["rules"].values()
            if rule["semantic_slot"] == "thermal-rest-explanation"
        ]
        p006 = [
            rule
            for rule in learning["p006"]["rules"].values()
            if rule["semantic_slot"] == "thermal-rest-explanation"
        ]
        self.assertEqual([rule["epistemic_kind"] for rule in p004], [EPISTEMIC_SYMBOLIC_BELIEF])
        self.assertEqual([rule["epistemic_kind"] for rule in p006], [EPISTEMIC_NATURALISTIC_RULE])
        for actor_id in ("p004", "p006"):
            generated = _last_event(engine, actor_id, "candidates_generated")
            recall_ids = {
                event["event_id"]
                for event in engine.journal.events
                if event["kind"] == "resident_rule_recalled"
                and event["actor_id"] == actor_id
            }
            self.assertTrue(
                recall_ids.intersection(generated["parent_event_ids"])
            )
            self.assertIn(
                f"consume:water:acct:{actor_id}",
                generated["payload"]["agency_candidate_origins"],
            )
            selected_signature = _last_event(
                engine, actor_id, "candidate_selected"
            )["payload"]["candidate"]["signature"]
            self.assertIn(
                selected_signature,
                {item["signature"] for item in generated["payload"]["candidates"]},
            )

    def test_unsigned_and_unobserved_sources_do_not_create_symbolic_rules(self) -> None:
        engine = create_resident_learning_fixture().engine
        engine.advance(1)
        learning = engine.state["resident_learning"]["actors"]
        self.assertEqual(learning["p002"]["sources"], [])
        self.assertEqual(learning["p003"]["sources"], [])
        for actor_id in ("p002", "p003"):
            self.assertFalse(
                any(
                    rule["epistemic_kind"] == EPISTEMIC_SYMBOLIC_BELIEF
                    for rule in learning[actor_id]["rules"].values()
                )
            )

    def test_local_visible_demonstration_forms_one_source_backed_rule(self) -> None:
        baseline = create_resident_learning_fixture().engine
        observed_config = deepcopy(baseline.config)
        observed_config["civilization"]["actor_locations"]["p003"] = "field"
        observed = EcosystemEngine.create(observed_config)
        observed.advance(2)

        actor = observed.state["resident_learning"]["actors"]["p003"]
        sources = [
            item["source"]
            for item in actor["sources"]
            if item["source"]["stage"] == SOURCE_OBSERVED_DEMONSTRATION
        ]
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0]["observed_actor_id"], "p002")
        self.assertTrue(
            any(
                item["stage"] == SOURCE_OBSERVED_DEMONSTRATION
                for rule in actor["rules"].values()
                for item in rule["evidence_history"]
            )
        )

    def test_common_root_does_not_confirm_and_independent_alternative_supersedes(self) -> None:
        engine = create_resident_learning_fixture().engine
        engine.advance(1)
        actor = engine.state["resident_learning"]["actors"]["p005"]
        shared = [
            item
            for item in actor["sources"]
            if item["source"]["root_source_id"] == "m5-root:shared-copy"
        ]
        self.assertEqual(len(shared), 2)
        rules = [
            rule
            for rule in actor["rules"].values()
            if rule["semantic_slot"] == "common-root-rest-copy"
        ]
        active = next(rule for rule in rules if rule["lifecycle"]["status"] == "active")
        superseded = next(
            rule for rule in rules if rule["lifecycle"]["status"] == "superseded"
        )
        self.assertEqual(active["confidence_u64"], 30)
        self.assertEqual(active["source_summary"]["root_source_ids"], ["m5-root:shared-copy"])
        self.assertEqual(
            active["evidence_history"][-1]["branch"],
            "common-source-no-independent-confirmation",
        )
        self.assertEqual(superseded["lifecycle"]["reason"], "alternative-superseded")
        self.assertEqual(
            superseded["lifecycle"]["superseded_by_rule_id"], active["rule_id"]
        )

    def test_record_source_ablation_removes_the_learned_candidate(self) -> None:
        baseline = create_resident_learning_fixture().engine
        ablated_config = deepcopy(baseline.config)
        ablated_config["civilization"]["objects"] = [
            item
            for item in ablated_config["civilization"]["objects"]
            if not item["object_id"].startswith("object:m5-")
        ]
        ablated = EcosystemEngine.create(ablated_config)
        baseline.advance(1)
        ablated.advance(1)
        baseline_candidates = {
            item["signature"]
            for item in _last_event(baseline, "p004", "candidates_generated")[
                "payload"
            ]["candidates"]
        }
        ablated_candidates = {
            item["signature"]
            for item in _last_event(ablated, "p004", "candidates_generated")[
                "payload"
            ]["candidates"]
        }
        self.assertIn("consume:water:acct:p004", baseline_candidates)
        self.assertNotIn("consume:water:acct:p004", ablated_candidates)
        self.assertFalse(
            any(
                item["source"]["stage"] == SOURCE_EXPRESSION_OR_RECORD
                for item in ablated.state["resident_learning"]["actors"]["p004"][
                    "sources"
                ]
            )
        )

    def test_learned_candidate_cannot_bypass_unavailable_action_capability(self) -> None:
        engine = create_resident_learning_fixture().engine
        engine.advance(1)
        generated = _last_event(engine, "p004", "candidates_generated")
        signature = "consume:water:acct:p004"
        candidate = next(
            item
            for item in generated["payload"]["candidates"]
            if item["signature"] == signature
        )
        spec = generated["payload"]["candidate_physical_commitments"][signature]
        origin = generated["payload"]["agency_candidate_origins"][signature]
        context = {
            "own_location_id": "outpost",
            "known_account_balances": {"acct:p004": {"water": 1}},
            "known_object_ids": [],
            "known_neighbor_ids": ["route:south", "route:river"],
            "known_source_locations": {},
            "known_recipe_locations": {},
            "known_rest_supported": True,
            "known_warming_supported": True,
            "known_cooling_supported": True,
            "known_last_rest_tick": None,
            "current_tick": 1,
            "capabilities": {
                "movement_work_u64": 100,
                "carry_capacity_u64": 100,
                "labor_u64": 100,
                "action_u64": 0,
            },
            "pending_move": None,
        }
        assessment = assess_candidate_feasibility(
            actor_id="p004",
            candidates=[candidate],
            specs={signature: spec},
            origins={signature: origin},
            known_context=context,
        )[signature]
        self.assertEqual(assessment["status"], "known_blocked")
        self.assertIn(
            "known_action_capability_unavailable", assessment["blocker_codes"]
        )


if __name__ == "__main__":
    unittest.main()
