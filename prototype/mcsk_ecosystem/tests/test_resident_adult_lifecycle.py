from copy import deepcopy
import unittest

from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.resident_adult import RULE_SOURCE_TYPES
from mcsk_ecosystem.resident_adult_fixture import create_resident_adult_fixture
from mcsk_ecosystem.resident_learning_fixture import create_resident_learning_fixture


class ResidentAdultLifecycleTests(unittest.TestCase):
    def test_only_initial_capable_adults_receive_explicit_priors_and_rules(self) -> None:
        fixture = create_resident_adult_fixture()
        engine = fixture.engine
        self.assertEqual(engine.config["schema_version"], "mcsk-ecosystem-config-v8")
        self.assertEqual(engine.state["schema_version"], "mcsk-ecosystem-state-v8")

        adult_state = engine.state["resident_adult"]
        personality_events = {
            event["actor_id"]: event
            for event in engine.journal.events
            if event["kind"] == "adult_personality_seeded"
        }
        rule_events = {
            event["actor_id"]: event
            for event in engine.journal.events
            if event["kind"] == "adult_rules_seeded"
        }
        self.assertEqual(set(personality_events), {f"p{index:03d}" for index in range(2, 8)})
        self.assertEqual(set(rule_events), set(personality_events))

        for actor_id in ("p000", "p001"):
            actor = adult_state["actors"][actor_id]
            self.assertEqual(actor["life_stage"], "dependent")
            self.assertIsNone(actor["personality_priors"])
            self.assertEqual(actor["rules"], [])
            self.assertIsNone(actor["personality_event_id"])
            self.assertIsNone(actor["rule_event_id"])
            self.assertFalse(actor["adult_seed_eligible"])
            expected_seed = engine.state["resident_agency"]["selected_pack"][
                "values"
            ]["knowledge_seeds_by_actor"][actor_id]
            knowledge = engine.state["resident_agency"]["actors"][actor_id][
                "knowledge_items"
            ]
            self.assertEqual(
                [
                    {
                        "knowledge_id": item["knowledge_id"],
                        "certainty_u64": item["certainty_u64"],
                        "supports_domains": item["supports_domains"],
                        "physical_spec": item["physical_spec"],
                    }
                    for item in knowledge
                ],
                [
                    {
                        "knowledge_id": item["knowledge_id"],
                        "certainty_u64": item["certainty_u64"],
                        "supports_domains": item["supports_domains"],
                        "physical_spec": item["physical_spec"],
                    }
                    for item in expected_seed
                ],
            )
            source_ids = {item["source_event_id"] for item in knowledge}
            self.assertEqual(len(source_ids), 1)
            source_event = engine.journal.get(next(iter(source_ids)))
            self.assertEqual(source_event["kind"], "agency_knowledge_seeded")
            self.assertEqual(source_event["scope"], "private")
            self.assertEqual(source_event["owner_actor_id"], actor_id)
            self.assertEqual(source_event["parent_event_ids"], [engine.root_event_id])

        for actor_id in sorted(personality_events):
            actor = adult_state["actors"][actor_id]
            self.assertEqual(actor["life_stage"], "capable")
            self.assertEqual(
                actor["personality_event_id"], personality_events[actor_id]["event_id"]
            )
            self.assertEqual(actor["rule_event_id"], rule_events[actor_id]["event_id"])
            self.assertEqual(
                {rule["source"]["type"] for rule in actor["rules"]},
                set(RULE_SOURCE_TYPES),
            )
            knowledge = engine.state["resident_agency"]["actors"][actor_id][
                "knowledge_items"
            ]
            self.assertEqual(len(knowledge), 4)
            self.assertEqual(
                {item["source_event_id"] for item in knowledge},
                {rule_events[actor_id]["event_id"]},
            )
        self._assert_dependent_m4a_survives_m5_recall_and_settles_step_one()

    def test_event_prefix_replay_is_byte_and_state_exact(self) -> None:
        fixture = create_resident_adult_fixture()
        engine = fixture.engine
        replayed = EcosystemEngine.from_events(
            deepcopy(engine.config), engine.journal.export()
        )
        self.assertEqual(
            replayed.journal.canonical_bytes(), engine.journal.canonical_bytes()
        )
        self.assertEqual(replayed.state, engine.state)

    def test_choice_seed_is_not_present_in_adult_contract_or_state(self) -> None:
        fixture = create_resident_adult_fixture()
        engine = fixture.engine
        self.assertNotIn("choice_seed_u64", repr(engine.config["resident_adult"]))
        self.assertNotIn("choice_seed_u64", repr(engine.state["resident_adult"]))
        legacy_profile_events = [
            event
            for event in engine.journal.events
            if event["kind"] == "actor_profile_seeded"
        ]
        self.assertTrue(legacy_profile_events)
        adult_parent_ids = {
            parent_id
            for event in engine.journal.events
            if event["kind"] in {"adult_personality_seeded", "adult_rules_seeded"}
            for parent_id in event["parent_event_ids"]
        }
        self.assertEqual(adult_parent_ids, {engine.root_event_id})
        self.assertTrue(
            all(event["event_id"] not in adult_parent_ids for event in legacy_profile_events)
        )

    def test_dependent_maturity_does_not_bootstrap_adult_knowledge(self) -> None:
        engine = create_resident_adult_fixture().engine
        engine.reducer._apply_actor_grew(
            {
                "event_id": "test:event:dependent-grew",
                "payload": {
                    "actor_id": "p000",
                    "from_stage": "dependent",
                    "to_stage": "capable",
                },
            }
        )
        actor = engine.state["resident_adult"]["actors"]["p000"]
        self.assertEqual(actor["life_stage"], "capable")
        self.assertIsNone(actor["personality_priors"])
        self.assertEqual(actor["rules"], [])
        self.assertFalse(actor["adult_seed_eligible"])
        knowledge = engine.state["resident_agency"]["actors"]["p000"][
            "knowledge_items"
        ]
        self.assertEqual([item["knowledge_id"] for item in knowledge], ["consume-owned-food"])
        self.assertFalse(
            any(
                event["actor_id"] == "p000"
                and event["kind"] in {"adult_personality_seeded", "adult_rules_seeded"}
                for event in engine.journal.events
            )
        )

    def _assert_dependent_m4a_survives_m5_recall_and_settles_step_one(self) -> None:
        engine = create_resident_learning_fixture().engine
        engine.advance(1)

        generated = next(
            event
            for event in engine.journal.events
            if event["kind"] == "candidates_generated"
            and event["actor_id"] == "p000"
            and event["tick"] == 1
        )
        signature = "consume:food:acct:p000"
        self.assertIn(
            signature,
            [candidate["signature"] for candidate in generated["payload"]["candidates"]],
        )
        self.assertEqual(
            generated["payload"]["agency_candidate_origins"][signature]["knowledge_id"],
            "consume-owned-food",
        )
        selected = next(
            event
            for event in engine.journal.events
            if event["kind"] == "candidate_selected"
            and event["actor_id"] == "p000"
            and event["tick"] == 1
        )
        self.assertEqual(selected["payload"]["candidate"]["signature"], signature)
        settled = next(
            event
            for event in engine.journal.events
            if event["kind"] == "action_settled"
            and event["actor_id"] == "p000"
            and event["tick"] == 1
        )
        self.assertEqual(settled["payload"]["status"], "COMPLETED")
        self.assertEqual(settled["payload"]["operation"], "consume_resource")
        transfer = next(
            event
            for event in engine.journal.events
            if event["kind"] == "resource_transferred"
            and event["actor_id"] == "p000"
            and event["tick"] == 1
        )
        self.assertEqual(transfer["payload"]["source_account_id"], "acct:p000")
        self.assertEqual(transfer["payload"]["destination_account_id"], "sink:consumed")
        self.assertEqual(transfer["payload"]["resource"], "food")
        self.assertEqual(transfer["payload"]["amount"], 1)

        replayed = EcosystemEngine.from_events(
            deepcopy(engine.config), engine.journal.export()
        )
        self.assertEqual(replayed.journal.canonical_bytes(), engine.journal.canonical_bytes())
        self.assertEqual(replayed.state, engine.state)


if __name__ == "__main__":
    unittest.main()
