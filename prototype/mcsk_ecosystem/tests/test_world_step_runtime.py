from __future__ import annotations

from collections import Counter
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.contracts import (
    WORLD_MUTATION_KINDS,
    expected_primary_action_fact_kind,
)
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.model import default_world_step_config
from mcsk_ecosystem.scheduler import conflict_rank


SHARED_FOOD_CONFLICT_KEY = "resource-capacity:store:settlement:food"
CONTENDING_ACTORS = ("p005", "p010")


def _contention_config(*, seed: int = 173) -> dict:
    """Give exactly p005 and p010 access to one shared settlement food."""

    config = default_world_step_config(seed=seed, actor_count=12)
    stocks = config["initial_stocks"]
    stocks["capable_actor_food"] = 2
    stocks["field_food"] = 0
    stocks["outpost_environment_food"] = 0
    stocks["settlement_store_food"] = 1
    stocks["outpost_store_food"] = 0

    civilization = config["civilization"]
    civilization["actor_spaces"] = {}
    civilization["actor_locations"] = {
        "p000": "settlement",
        "p001": "settlement",
        "p002": "field",
        "p003": "mine",
        "p004": "outpost",
        "p005": "settlement",
        "p006": "river",
        "p007": "field",
        "p008": "mine",
        "p009": "outpost",
        "p010": "settlement",
        "p011": "river",
    }
    return config


def _events_at_tick(
    engine: EcosystemEngine,
    tick: int,
) -> list[dict]:
    return [
        event
        for event in engine.journal.export()
        if event["tick"] == tick
    ]


class WorldStepRuntimeTests(unittest.TestCase):
    def test_one_step_has_global_barriers_and_one_deterministic_food_winner(
        self,
    ) -> None:
        config = _contention_config()
        engine = EcosystemEngine.create(config)
        initial_actor_ids = tuple(sorted(engine.state["actors"]))

        engine.advance(1)
        events = _events_at_tick(engine, 1)
        counts = Counter(event["kind"] for event in events)
        selections = [
            event for event in events if event["kind"] == "candidate_selected"
        ]
        attempts = [
            event for event in events if event["kind"] == "action_attempted"
        ]
        settlements = [
            event for event in events if event["kind"] == "action_settled"
        ]
        resolvers = [
            event for event in events if event["kind"] == "world_step_resolved"
        ]

        self.assertEqual(counts["time_advanced"], 1)
        self.assertEqual(len(resolvers), 1)
        self.assertEqual(len(selections), len(initial_actor_ids))
        self.assertEqual(len(attempts), len(initial_actor_ids))
        self.assertEqual(len(settlements), len(initial_actor_ids))
        for collection in (selections, attempts, settlements):
            self.assertEqual(
                Counter(event["actor_id"] for event in collection),
                Counter({actor_id: 1 for actor_id in initial_actor_ids}),
            )

        source_hashes = {
            event["payload"]["source_snapshot_hash"]
            for event in [*selections, *attempts]
        }
        context_commitments = {
            event["payload"]["world_step_context_commitment_sha256"]
            for event in [*selections, *attempts]
        }
        self.assertEqual(len(source_hashes), 1)
        self.assertEqual(len(context_commitments), 1)

        resolver = resolvers[0]
        self.assertEqual(
            resolver["payload"]["eligible_actor_ids"],
            list(initial_actor_ids),
        )
        self.assertEqual(
            resolver["payload"]["source_snapshot_hash"],
            next(iter(source_hashes)),
        )
        self.assertEqual(
            resolver["payload"]["context_commitment_sha256"],
            next(iter(context_commitments)),
        )

        settlement_by_id = {
            event["event_id"]: event for event in settlements
        }
        primary_facts: list[dict] = []
        for event in events:
            for parent_id in event["parent_event_ids"]:
                settlement = settlement_by_id.get(parent_id)
                if settlement is None:
                    continue
                expected_kind = expected_primary_action_fact_kind(
                    settlement["payload"]
                )
                if expected_kind is not None and event["kind"] == expected_kind:
                    primary_facts.append(event)
        self.assertTrue(primary_facts)
        self.assertLess(
            max(event["sequence"] for event in settlements),
            min(event["sequence"] for event in primary_facts),
        )

        attempts_by_actor = {
            event["actor_id"]: event for event in attempts
        }
        settlements_by_actor = {
            event["actor_id"]: event for event in settlements
        }
        for actor_id in CONTENDING_ACTORS:
            attempt = attempts_by_actor[actor_id]
            self.assertEqual(
                attempt["payload"]["physical_commitment"]["operation"],
                "take_resource",
            )
            self.assertEqual(
                attempt["payload"]["physical_commitment"][
                    "source_account_id"
                ],
                "store:settlement",
            )
            self.assertTrue(
                attempt["payload"]["physically_feasible_at_attempt"]
            )
            self.assertIn(
                {
                    "conflict_key": SHARED_FOOD_CONFLICT_KEY,
                    "mode": "capacity",
                    "amount_u64": 1,
                },
                attempt["payload"]["conflict_claims"],
            )

        expected_winner = min(
            CONTENDING_ACTORS,
            key=lambda actor_id: (
                conflict_rank(
                    config["seed"],
                    1,
                    SHARED_FOOD_CONFLICT_KEY,
                    actor_id,
                ),
                actor_id,
            ),
        )
        loser = next(
            actor_id
            for actor_id in CONTENDING_ACTORS
            if actor_id != expected_winner
        )
        self.assertEqual(
            settlements_by_actor[expected_winner]["payload"]["status"],
            "COMPLETED",
        )
        self.assertEqual(
            settlements_by_actor[loser]["payload"]["status"],
            "REJECTED",
        )
        self.assertEqual(
            settlements_by_actor[loser]["payload"]["reason"],
            "world-step-conflict-not-admitted",
        )

        shared_food_facts = [
            event
            for event in events
            if event["kind"] == "resource_transferred"
            and event["payload"]["source_account_id"] == "store:settlement"
            and event["payload"]["resource"] == "food"
        ]
        self.assertEqual(len(shared_food_facts), 1)
        self.assertEqual(shared_food_facts[0]["actor_id"], expected_winner)
        self.assertEqual(
            shared_food_facts[0]["payload"]["destination_account_id"],
            f"acct:{expected_winner}",
        )

        loser_settlement_id = settlements_by_actor[loser]["event_id"]
        self.assertFalse(
            any(
                event["kind"] in WORLD_MUTATION_KINDS
                and loser_settlement_id in event["parent_event_ids"]
                for event in events
            )
        )

    def test_replay_then_next_step_matches_continuous_execution(self) -> None:
        config = _contention_config(seed=211)
        continuous = EcosystemEngine.create(config)
        continuous.advance(1)

        replayed = EcosystemEngine.from_events(
            config,
            continuous.journal.export(),
        )
        self.assertEqual(
            replayed.journal.canonical_bytes(),
            continuous.journal.canonical_bytes(),
        )
        self.assertEqual(
            sha256_json(replayed.state),
            sha256_json(continuous.state),
        )

        continuous.advance(1)
        replayed.advance(1)
        self.assertEqual(
            replayed.journal.canonical_bytes(),
            continuous.journal.canonical_bytes(),
        )
        self.assertEqual(
            sha256_json(replayed.state),
            sha256_json(continuous.state),
        )

    def test_runtime_result_ignores_source_mapping_insertion_order(self) -> None:
        config = _contention_config(seed=219)
        baseline = EcosystemEngine.create(config)
        perturbed = EcosystemEngine.create(config)
        assert perturbed.reducer.state is not None
        for field in ("actors", "accounts", "private", "locations"):
            items = list(perturbed.reducer.state[field].items())
            perturbed.reducer.state[field] = dict(reversed(items))

        baseline.advance(1)
        perturbed.advance(1)

        self.assertEqual(
            perturbed.journal.canonical_bytes(),
            baseline.journal.canonical_bytes(),
        )
        self.assertEqual(
            sha256_json(perturbed.state),
            sha256_json(baseline.state),
        )

    def test_conflict_loser_still_receives_independent_body_lifecycle(self) -> None:
        config = _contention_config(seed=223)
        config["initial_stocks"]["capable_actor_food"] = 0
        config["rules"]["consume_interval_ticks"] = 1
        engine = EcosystemEngine.create(config)

        engine.advance(1)
        events = _events_at_tick(engine, 1)
        settlements = {
            event["actor_id"]: event
            for event in events
            if event["kind"] == "action_settled"
        }
        loser = next(
            actor_id
            for actor_id in CONTENDING_ACTORS
            if settlements[actor_id]["payload"]["status"] == "REJECTED"
        )
        loser_body_facts = [
            event
            for event in events
            if event["kind"] == "body_state_changed"
            and event["payload"]["actor_id"] == loser
        ]

        self.assertEqual(len(loser_body_facts), 1)
        self.assertEqual(
            loser_body_facts[0]["payload"],
            {
                "actor_id": loser,
                "field": "stress",
                "before": 0,
                "after": 1,
                "reason": "consumption-window-unmet",
            },
        )
        parent = engine.journal.get(
            loser_body_facts[0]["parent_event_ids"][0]
        )
        self.assertEqual(parent["kind"], "lifecycle_settled")
        self.assertNotIn(
            settlements[loser]["event_id"],
            loser_body_facts[0]["parent_event_ids"],
        )

    def test_same_step_signals_are_sender_unique_and_arrive_next_step(self) -> None:
        config = default_world_step_config(seed=225)
        stocks = config["initial_stocks"]
        for field in (
            "capable_actor_food",
            "dependent_actor_food",
            "field_food",
            "outpost_environment_food",
            "settlement_store_food",
            "outpost_store_food",
        ):
            stocks[field] = 0
        stocks["mine_ore"] = 0
        config["rules"]["consume_interval_ticks"] = 1
        engine = EcosystemEngine.create(config)

        engine.advance(1)
        tick_one = _events_at_tick(engine, 1)
        emitted = [
            event for event in tick_one if event["kind"] == "signal_emitted"
        ]
        self.assertEqual(len(emitted), 8)
        self.assertFalse(
            any(event["kind"] == "signal_arrived" for event in tick_one)
        )
        signal_ids = [event["payload"]["signal_id"] for event in emitted]
        self.assertEqual(len(signal_ids), len(set(signal_ids)))
        self.assertTrue(
            all(signal_id.startswith("signal-v2:1:") for signal_id in signal_ids)
        )

        engine.advance(1)
        tick_two_arrivals = [
            event
            for event in _events_at_tick(engine, 2)
            if event["kind"] == "signal_arrived"
        ]
        self.assertTrue(tick_two_arrivals)
        self.assertTrue(
            all(
                engine.journal.get(event["parent_event_ids"][0])["tick"] == 1
                for event in tick_two_arrivals
            )
        )

    def test_legacy_civilization_clock_methods_fail_without_writes(
        self,
    ) -> None:
        engine = EcosystemEngine.create(default_world_step_config(seed=227))
        runtime = engine.civilization
        self.assertIsNotNone(runtime)
        before_journal = engine.journal.canonical_bytes()
        before_state_hash = sha256_json(engine.state)

        with self.assertRaises(ContractViolation):
            runtime.decide(  # type: ignore[union-attr]
                "p005",
                {
                    "kind": "space_entry",
                    "target_id": "space:cedar-house",
                },
            )
        with self.assertRaises(ContractViolation):
            runtime.elapse(1)  # type: ignore[union-attr]

        self.assertEqual(engine.current_tick, 0)
        self.assertEqual(engine.journal.canonical_bytes(), before_journal)
        self.assertEqual(sha256_json(engine.state), before_state_hash)

    def test_newborn_first_selects_on_the_following_world_step(self) -> None:
        config = default_world_step_config(seed=239, actor_count=12)
        config["rules"]["birth_interval_ticks"] = 1
        engine = EcosystemEngine.create(config)

        engine.advance(1)
        tick_one = _events_at_tick(engine, 1)
        births_one = [
            event for event in tick_one if event["kind"] == "actor_born"
        ]
        self.assertEqual(len(births_one), 1)
        self.assertEqual(
            births_one[0]["payload"]["actor"]["actor_id"],
            "p012",
        )
        selections_one = [
            event["actor_id"]
            for event in tick_one
            if event["kind"] == "candidate_selected"
        ]
        self.assertNotIn("p012", selections_one)
        self.assertEqual(len(selections_one), 12)

        engine.advance(1)
        tick_two = _events_at_tick(engine, 2)
        births_two = [
            event for event in tick_two if event["kind"] == "actor_born"
        ]
        self.assertEqual(len(births_two), 1)
        self.assertEqual(
            births_two[0]["payload"]["actor"]["actor_id"],
            "p013",
        )
        selections_two = [
            event["actor_id"]
            for event in tick_two
            if event["kind"] == "candidate_selected"
        ]
        self.assertEqual(selections_two.count("p012"), 1)
        self.assertNotIn("p013", selections_two)
        self.assertEqual(len(selections_two), 13)


if __name__ == "__main__":
    unittest.main()
