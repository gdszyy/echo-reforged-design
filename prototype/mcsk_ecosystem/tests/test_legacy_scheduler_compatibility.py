"""Frozen config-v1/v2 scheduler compatibility locks.

These tests preserve the legacy ``advance``, civilization ``decide`` and
``elapse`` semantics while the opt-in World Step scheduler is developed.
They intentionally assert pre-R1 journal digests and state hashes rather than
merely comparing two runs produced by the same current implementation.
"""

from __future__ import annotations

from collections import Counter
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.model import (
    CIVILIZATION_CONFIG_SCHEMA_VERSION,
    CONFIG_SCHEMA_VERSION,
    default_civilization_config,
    default_config,
)


class LegacySchedulerCompatibilityTests(unittest.TestCase):
    def assert_replay_equivalent(self, engine: EcosystemEngine) -> None:
        replayed = EcosystemEngine.from_events(
            engine.config,
            engine.journal.export(),
        )
        self.assertEqual(
            replayed.journal.canonical_bytes(),
            engine.journal.canonical_bytes(),
        )
        self.assertEqual(sha256_json(replayed.state), sha256_json(engine.state))
        self.assertEqual(replayed.current_tick, engine.current_tick)

    def test_config_v1_initial_world_is_frozen_and_replayable(self) -> None:
        engine = EcosystemEngine.create(default_config(seed=101, actor_count=3))
        events = engine.journal.export()

        self.assertEqual(engine.config["schema_version"], CONFIG_SCHEMA_VERSION)
        self.assertEqual(engine.current_tick, 0)
        self.assertEqual(len(events), 1)
        self.assertEqual(
            engine.journal.digest(),
            "f470ce5c98d5c946b6fcdc0e15e52e387d67dffb0f63f24765115b29077318d4",
        )
        self.assertEqual(
            sha256_json(engine.state),
            "d9f18d6e94a20440436144f1cfaf5d4188cb6994897876c0432127f84d609dcf",
        )
        self.assertEqual(
            (events[0]["tick"], events[0]["phase"], events[0]["kind"]),
            (0, "initial", "world_initialized"),
        )
        self.assert_replay_equivalent(engine)

    def test_config_v1_advance_three_keeps_one_actor_turn_per_tick(self) -> None:
        engine = EcosystemEngine.create(default_config(seed=101, actor_count=3))
        engine.advance(3, snapshot_interval=2)
        events = engine.journal.export()

        self.assertEqual(engine.config["schema_version"], CONFIG_SCHEMA_VERSION)
        self.assertEqual(engine.current_tick, 3)
        self.assertEqual(len(events), 28)
        self.assertEqual(
            engine.journal.digest(),
            "13196f4d766afd5a7eec3d3528720b1a1e5902e17d5b00f510564ee1cddc631b",
        )
        self.assertEqual(
            sha256_json(engine.state),
            "e00e7c7d4058c7521de402205045ec4c479b28d49d3040caf2aa02cda9634f32",
        )

        time_events = [event for event in events if event["kind"] == "time_advanced"]
        boundaries = [
            event for event in events if event["kind"] == "decision_boundary_opened"
        ]
        self.assertEqual([event["tick"] for event in time_events], [1, 2, 3])
        self.assertEqual(
            [(event["tick"], event["actor_id"]) for event in boundaries],
            [(1, "p000"), (2, "p001"), (3, "p002")],
        )
        for tick in (1, 2, 3):
            tick_events = [event for event in events if event["tick"] == tick]
            self.assertEqual(tick_events[0]["kind"], "time_advanced")
            self.assertEqual(
                sum(event["kind"] == "decision_boundary_opened" for event in tick_events),
                1,
            )
        self.assert_replay_equivalent(engine)

    def test_config_v2_advance_two_keeps_legacy_round_robin_scheduler(self) -> None:
        engine = EcosystemEngine.create(
            default_civilization_config(seed=101, actor_count=8)
        )
        engine.advance(2, snapshot_interval=2)
        events = engine.journal.export()
        counts = Counter(event["kind"] for event in events)

        self.assertEqual(
            engine.config["schema_version"],
            CIVILIZATION_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(engine.current_tick, 2)
        self.assertEqual(len(events), 49)
        self.assertEqual(
            engine.journal.digest(),
            "2bb0b119b0f9e655d05b46e16a027d9e309d3b42a457b78aec8ad5e87d21e183",
        )
        self.assertEqual(
            sha256_json(engine.state),
            "89c55cbd886aeb47afb2e5da9f1a22e13852367e07463832c83d85750f8c44b6",
        )
        self.assertEqual(counts["time_advanced"], 2)
        self.assertEqual(counts["decision_boundary_opened"], 2)
        self.assertEqual(
            [
                (event["tick"], event["actor_id"])
                for event in events
                if event["kind"] == "decision_boundary_opened"
            ],
            [(1, "p000"), (2, "p001")],
        )
        self.assertNotIn("action_prepared", counts)
        self.assert_replay_equivalent(engine)

    def test_config_v2_decide_advances_one_tick_and_settles_immediately(self) -> None:
        engine = EcosystemEngine.create(
            default_civilization_config(seed=101, actor_count=8)
        )
        runtime = engine.civilization
        assert runtime is not None

        result = runtime.decide(
            "p003",
            {"kind": "space_entry", "target_id": "space:cedar-house"},
        )
        events = engine.journal.export()
        fact = engine.journal.get(result["fact_event_id"])
        settlement = engine.journal.get(result["settlement_event_id"])

        self.assertEqual(
            engine.config["schema_version"],
            CIVILIZATION_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(engine.current_tick, 1)
        self.assertEqual(len(events), 41)
        self.assertEqual(
            engine.journal.digest(),
            "c7003d136210efcf34aebd0aebfc845c8072dc166f4520246edc5393d843faec",
        )
        self.assertEqual(
            sha256_json(engine.state),
            "2554aec196d2eb03a04e7d10cece2d17fd1f5134d4fd21e4bb7dfd4909671e93",
        )
        self.assertEqual(result["tick"], 1)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["selected_mode"], "direct")
        self.assertEqual(fact["kind"], "actor_space_changed")
        self.assertEqual(fact["tick"], 1)
        self.assertEqual(settlement["tick"], 1)
        self.assertEqual(engine.state["actors"]["p003"]["space_id"], "space:cedar-house")
        self.assertEqual(
            sum(event["kind"] == "time_advanced" for event in events),
            1,
        )
        self.assert_replay_equivalent(engine)

    def test_config_v2_elapse_two_emits_only_legacy_clock_events(self) -> None:
        engine = EcosystemEngine.create(
            default_civilization_config(seed=101, actor_count=8)
        )
        runtime = engine.civilization
        assert runtime is not None

        runtime.elapse(2)
        events = engine.journal.export()
        elapsed_events = [event for event in events if event["tick"] > 0]

        self.assertEqual(
            engine.config["schema_version"],
            CIVILIZATION_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(engine.current_tick, 2)
        self.assertEqual(len(events), 33)
        self.assertEqual(
            engine.journal.digest(),
            "9adc88bb41ee1a8624166d2c1341be439b1c3b8eaacee842e4702add7cfadd17",
        )
        self.assertEqual(
            sha256_json(engine.state),
            "c30dccd133c3d885ac03fcd46df481006a1be4cf038e0f8fece5c39f57b627a3",
        )
        self.assertEqual(
            [
                (event["tick"], event["phase"], event["kind"], event["actor_id"])
                for event in elapsed_events
            ],
            [
                (1, "time", "time_advanced", "system:clock"),
                (2, "time", "time_advanced", "system:clock"),
            ],
        )
        self.assert_replay_equivalent(engine)


if __name__ == "__main__":
    unittest.main()
