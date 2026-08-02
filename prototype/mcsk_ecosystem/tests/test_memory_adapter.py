from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.memory import MAX_WIRE_INT, SourceMemoryAdapter
from mcsk_ecosystem.model import default_config


def _source_identity_run(identity_visible: bool) -> EcosystemEngine:
    config = default_config(actor_count=6)
    config["source_identity_visible"] = identity_visible
    config["rules"].update(
        {
            "maturity_age_ticks": 10,
            "maximum_age_ticks": 1000,
            "consume_interval_ticks": 10,
            "birth_interval_ticks": 1000,
            "birth_population_ceiling": 6,
        }
    )
    config["initial_stocks"].update(
        {
            "dependent_actor_food": 0,
            "field_food": 0,
            "outpost_environment_food": 0,
            "settlement_store_food": 5,
            "outpost_store_food": 0,
        }
    )
    engine = EcosystemEngine.create(config)
    engine.advance(7)

    engine.settle_environment_transfer(
        source_account_id="store:settlement",
        destination_account_id="acct:p000",
        resource="food",
        amount=3,
        condition="E03-recipient-affordance",
    )
    store_food = engine.state["accounts"]["store:settlement"]["balances"]["food"]
    engine.settle_environment_transfer(
        source_account_id="store:settlement",
        destination_account_id="sink:loss",
        resource="food",
        amount=store_food,
        condition="E03-remove-shared-stock",
    )
    source_food = engine.state["accounts"]["acct:p005"]["balances"]["food"]
    engine.settle_environment_transfer(
        source_account_id="acct:p005",
        destination_account_id="sink:loss",
        resource="food",
        amount=source_food,
        condition="E03-source-shortage-stimulus",
    )
    engine.advance(6)
    return engine


class SourceMemoryIntegrationTests(unittest.TestCase):
    def test_received_signal_projection_is_exactly_bound_to_arrival(self) -> None:
        engine = _source_identity_run(False)
        observation = next(
            event
            for event in engine.journal.events
            if event["kind"] == "observation_recorded"
            and event["payload"]["projection"].get("current_signal") is not None
        )
        forged = deepcopy(observation["payload"])
        forged["projection"]["current_signal"]["source_identity_visible"] = True
        forged["projection"]["current_signal"]["perceived_source_actor_id"] = "p005"
        with self.assertRaisesRegex(
            ContractViolation, "received-signal projection differs"
        ):
            engine.journal.append(
                tick=observation["tick"],
                phase="observe",
                kind="observation_recorded",
                actor_id=observation["actor_id"],
                scope="private",
                owner_actor_id=observation["owner_actor_id"],
                parent_event_ids=list(observation["parent_event_ids"]),
                payload=forged,
                location_id=observation["location_id"],
            )

        omitted = deepcopy(observation["payload"])
        omitted["projection"]["current_signal"] = None
        with self.assertRaisesRegex(
            ContractViolation, "received-signal projection differs"
        ):
            engine.journal.append(
                tick=observation["tick"],
                phase="observe",
                kind="observation_recorded",
                actor_id=observation["actor_id"],
                scope="private",
                owner_actor_id=observation["owner_actor_id"],
                parent_event_ids=list(observation["parent_event_ids"]),
                payload=omitted,
                location_id=observation["location_id"],
            )

    def test_identified_source_contributes_and_unknown_identity_does_not(self) -> None:
        identified = _source_identity_run(True)
        unknown = _source_identity_run(False)

        identified_decision = next(
            event
            for event in identified.journal.events
            if event["kind"] == "candidates_generated" and event["actor_id"] == "p000" and event["tick"] == 13
        )
        unknown_decision = next(
            event
            for event in unknown.journal.events
            if event["kind"] == "candidates_generated" and event["actor_id"] == "p000" and event["tick"] == 13
        )
        identified_signatures = {item["signature"] for item in identified_decision["payload"]["candidates"]}
        unknown_signatures = {item["signature"] for item in unknown_decision["payload"]["candidates"]}

        self.assertIn("transfer-food-for-current-q-actor", identified_signatures)
        self.assertNotIn("transfer-food-for-current-q-actor", unknown_signatures)
        identified_attempt = next(
            event
            for event in identified.journal.events
            if event["kind"] == "action_attempted" and event["actor_id"] == "p000" and event["tick"] == 13
        )
        unknown_attempt = next(
            event
            for event in unknown.journal.events
            if event["kind"] == "action_attempted" and event["actor_id"] == "p000" and event["tick"] == 13
        )
        self.assertEqual(identified_attempt["payload"]["candidate_signature"], "transfer-food-for-current-q-actor")
        self.assertNotEqual(unknown_attempt["payload"]["candidate_signature"], "transfer-food-for-current-q-actor")
        self.assertEqual(len(identified.state["private"]["p000"]["m_memory_events"]), 1)
        self.assertEqual(unknown.state["private"]["p000"]["m_memory_events"], [])
        self.assertEqual(
            {
                event["kind"]
                for event in identified.journal.trace(identified_decision["event_id"])["events"]
            }.issuperset({"source_memory_recorded", "current_q_received", "candidates_generated"}),
            True,
        )

    def test_malformed_policy_is_wrapped_as_contract_violation(self) -> None:
        adapter = SourceMemoryAdapter()
        malformed = deepcopy(adapter.policy)
        malformed["candidate_semantic_fields"] = "not-a-list"
        with self.assertRaises(ContractViolation):
            SourceMemoryAdapter(malformed)

    def test_wire_overflow_falls_back_to_base_only_without_leaking_trace(self) -> None:
        adapter = SourceMemoryAdapter()
        base_candidate = {
            "signature": "remain-and-observe",
            "primitives": ["remain_at_location"],
            "operation_intent": "remain-and-observe",
            "local_change": "maintain-current-position",
            "expected_observable": "actor-remained-at-location",
            "target_actor_id": "p000",
        }
        result = adapter.assemble(
            base_candidates=[base_candidate],
            decision_context={
                "decision_id": "overflow-test",
                "actor_id": "p000",
                "tick": MAX_WIRE_INT + 1,
                "allowed_source_event_ids": [],
                "activation_threshold_u64": 5,
                "ordinary_affordances": [],
            },
            current_q_trace=None,
            memory_events=[],
            perceived_source_events=[],
            ordinary_cause_records=[],
        )
        self.assertEqual(result["status"], "M_CONTRIBUTOR_UNAVAILABLE")
        self.assertEqual(result["selector_input"]["candidate_semantic_projection"], [base_candidate])
        self.assertNotIn("memory_events", result["private_trace_sidecar"])


if __name__ == "__main__":
    unittest.main()
