from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.intent import IntentDirective
from mcsk_ecosystem.live_mine_world import (
    LIVE_MINE_WORLD_DRIVER_ID,
    LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
    LIVE_MINE_WORLD_POLICY_DESCRIPTOR,
    LIVE_MINE_WORLD_POLICY_SHA256,
    LivePlayerIntentDriver,
    advance_live_mine_world,
    arm_live_player_intent,
    build_live_mine_world_config,
    build_live_player_intent_directive,
    create_live_mine_world_engine,
    create_live_mine_world_intent_driver,
)
from mcsk_ecosystem.mine_world_fixture import (
    MINE_WORLD_DRIVER_ID,
    MINE_WORLD_INTENT_SCRIPT_SHA256,
    build_mine_world_config,
)
from mcsk_ecosystem.model import validate_config


def _events(
    engine: EcosystemEngine,
    *,
    kind: str | None = None,
    tick: int | None = None,
    actor_id: str | None = None,
) -> list[dict]:
    return [
        event
        for event in engine.journal.export()
        if (kind is None or event["kind"] == kind)
        and (tick is None or event["tick"] == tick)
        and (actor_id is None or event["actor_id"] == actor_id)
    ]


def _engine_with_edge_work(required_work: int) -> EcosystemEngine:
    config = build_live_mine_world_config()
    config["rules"]["default_edge_work_u64"] = required_work
    validate_config(config)
    return EcosystemEngine.create(
        config,
        intent_driver=create_live_mine_world_intent_driver(),
    )


class LiveMineWorldTests(unittest.TestCase):
    def test_live_config_is_fresh_policy_bound_and_preserves_frozen_fixture(
        self,
    ) -> None:
        frozen_before = build_mine_world_config()
        live = build_live_mine_world_config()
        second = build_live_mine_world_config()

        self.assertIsNot(live, second)
        self.assertIsNot(live["game_read"], second["game_read"])
        self.assertEqual(
            live["game_read"]["scripted_intent_driver_id"],
            LIVE_MINE_WORLD_DRIVER_ID,
        )
        self.assertEqual(
            live["game_read"]["intent_script_sha256"],
            LIVE_MINE_WORLD_POLICY_SHA256,
        )
        self.assertEqual(
            LIVE_MINE_WORLD_POLICY_SHA256,
            sha256_json(LIVE_MINE_WORLD_POLICY_DESCRIPTOR),
        )
        self.assertEqual(live["locations"], frozen_before["locations"])
        self.assertEqual(live["civilization"], frozen_before["civilization"])
        self.assertEqual(
            build_mine_world_config()["game_read"]["scripted_intent_driver_id"],
            MINE_WORLD_DRIVER_ID,
        )
        self.assertEqual(
            build_mine_world_config()["game_read"]["intent_script_sha256"],
            MINE_WORLD_INTENT_SCRIPT_SHA256,
        )

        engine = create_live_mine_world_engine()
        self.assertEqual(engine.current_tick, 0)
        self.assertEqual(
            engine.state["actors"][LIVE_MINE_WORLD_PLAYER_ACTOR_ID]["location_id"],
            "settlement",
        )
        self.assertIsInstance(engine.intent_driver, LivePlayerIntentDriver)

    def test_exact_wait_and_move_directives_use_authoritative_player_state(
        self,
    ) -> None:
        engine = create_live_mine_world_engine()
        before_bytes = engine.journal.canonical_bytes()
        before_hash = engine.reducer.snapshot_hash()

        wait = build_live_player_intent_directive(engine, {"kind": "wait"})
        self.assertEqual(
            wait.spec,
            {
                "operation": "remain",
                "target_actor_id": LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
            },
        )
        self.assertEqual(
            wait.candidate["signature"],
            "live:t1:p003:wait",
        )

        move = build_live_player_intent_directive(
            engine,
            {"kind": "move", "to_scene_id": "mine"},
        )
        self.assertEqual(
            move.spec,
            {
                "operation": "move",
                "from_location_id": "settlement",
                "to_location_id": "mine",
                "target_actor_id": LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
            },
        )
        self.assertEqual(
            engine.journal.canonical_bytes(),
            before_bytes,
        )
        self.assertEqual(engine.reducer.snapshot_hash(), before_hash)

    def test_invalid_or_forged_player_intents_fail_before_any_advance(self) -> None:
        invalid = (
            None,
            {},
            {"kind": "unknown"},
            {"kind": "wait", "to_scene_id": "mine"},
            {"kind": "move"},
            {"kind": "move", "to_scene_id": ""},
            {"kind": "move", "to_scene_id": " river"},
            {"kind": "move", "to_scene_id": "river"},
            {"kind": "move", "to_scene_id": "space:cedar-house"},
            {"kind": "move", "to_scene_id": "unknown"},
            {
                "kind": "move",
                "to_scene_id": "mine",
                "from_scene_id": "river",
            },
            {
                "kind": "move",
                "to_scene_id": "mine",
                "movement_result": {"completed": True},
            },
        )
        for intent in invalid:
            with self.subTest(intent=intent):
                engine = create_live_mine_world_engine()
                before_bytes = engine.journal.canonical_bytes()
                before_hash = engine.reducer.snapshot_hash()
                before_tick = engine.current_tick
                with self.assertRaises(ContractViolation):
                    build_live_player_intent_directive(engine, intent)  # type: ignore[arg-type]
                self.assertEqual(engine.current_tick, before_tick)
                self.assertEqual(engine.journal.canonical_bytes(), before_bytes)
                self.assertEqual(engine.reducer.snapshot_hash(), before_hash)

    def test_wait_overrides_only_player_and_all_eight_share_one_barrier(self) -> None:
        engine = create_live_mine_world_engine()
        advance_live_mine_world(engine, {"kind": "wait"})

        self.assertEqual(engine.current_tick, 1)
        selections = _events(engine, kind="candidate_selected", tick=1)
        attempts = _events(engine, kind="action_attempted", tick=1)
        settlements = _events(engine, kind="action_settled", tick=1)
        resolutions = _events(engine, kind="world_step_resolved", tick=1)
        self.assertEqual(len(selections), 8)
        self.assertEqual(len(attempts), 8)
        self.assertEqual(len(settlements), 8)
        self.assertEqual(len(resolutions), 1)

        selected_by_actor = {event["actor_id"]: event for event in selections}
        player = selected_by_actor[LIVE_MINE_WORLD_PLAYER_ACTOR_ID]
        self.assertEqual(
            player["payload"]["candidate"]["signature"],
            "live:t1:p003:wait",
        )
        self.assertEqual(
            player["payload"]["scripted_intent"],
            {
                "driver_id": LIVE_MINE_WORLD_DRIVER_ID,
                "script_sha256": LIVE_MINE_WORLD_POLICY_SHA256,
                "candidate_signature": "live:t1:p003:wait",
            },
        )
        self.assertTrue(
            all(
                "scripted_intent" not in event["payload"]
                for actor_id, event in selected_by_actor.items()
                if actor_id != LIVE_MINE_WORLD_PLAYER_ACTOR_ID
            )
        )
        self.assertEqual(
            {
                event["payload"]["source_snapshot_hash"]
                for event in selections
            },
            {resolutions[0]["payload"]["source_snapshot_hash"]},
        )
        self.assertFalse(engine.intent_driver.is_armed)  # type: ignore[union-attr]

    def test_other_seven_actors_keep_the_core_realtime_selection(self) -> None:
        live = create_live_mine_world_engine()
        advance_live_mine_world(live, {"kind": "wait"})

        autonomous_config = build_live_mine_world_config()
        autonomous_config["game_read"]["scripted_intent_driver_id"] = None
        autonomous_config["game_read"]["intent_script_sha256"] = None
        validate_config(autonomous_config)
        autonomous = EcosystemEngine.create(autonomous_config)
        autonomous.advance(1)

        def signatures(engine: EcosystemEngine) -> dict[str, str]:
            return {
                event["actor_id"]: event["payload"]["candidate"]["signature"]
                for event in _events(
                    engine,
                    kind="candidate_selected",
                    tick=1,
                )
                if event["actor_id"] != LIVE_MINE_WORLD_PLAYER_ACTOR_ID
            }

        self.assertEqual(signatures(live), signatures(autonomous))
        self.assertEqual(len(signatures(live)), 7)

    def test_adjacent_move_is_bound_and_settled_by_the_core(self) -> None:
        engine = create_live_mine_world_engine()
        advance_live_mine_world(
            engine,
            {"kind": "move", "to_scene_id": "mine"},
        )

        player = engine.state["actors"][LIVE_MINE_WORLD_PLAYER_ACTOR_ID]
        self.assertEqual(player["location_id"], "mine")
        self.assertIsNone(player["pending_move"])
        moved = _events(
            engine,
            kind="actor_moved",
            tick=1,
            actor_id=LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
        )
        self.assertEqual(len(moved), 1)
        result = moved[0]["payload"]["movement_result"]
        self.assertTrue(result["completed"])
        self.assertEqual(result["applied_work_u64"], 100)
        self.assertEqual(result["to_scene_id"], "mine")

    def test_pending_move_waits_continues_and_rejects_target_change(self) -> None:
        engine = _engine_with_edge_work(200)
        advance_live_mine_world(
            engine,
            {"kind": "move", "to_scene_id": "mine"},
        )
        pending = deepcopy(
            engine.state["actors"][LIVE_MINE_WORLD_PLAYER_ACTOR_ID][
                "pending_move"
            ]
        )
        self.assertEqual(pending["progress_work_u64"], 100)
        self.assertEqual(pending["required_work_u64"], 200)

        advance_live_mine_world(engine, {"kind": "wait"})
        self.assertEqual(
            engine.state["actors"][LIVE_MINE_WORLD_PLAYER_ACTOR_ID][
                "pending_move"
            ],
            pending,
        )
        paused = _events(
            engine,
            kind="move_paused",
            tick=2,
            actor_id=LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
        )
        self.assertEqual(len(paused), 1)
        self.assertEqual(
            paused[0]["payload"]["reason"],
            "major-action-occupied-world-step",
        )

        before_bytes = engine.journal.canonical_bytes()
        before_hash = engine.reducer.snapshot_hash()
        with self.assertRaises(ContractViolation):
            advance_live_mine_world(
                engine,
                {"kind": "move", "to_scene_id": "field"},
            )
        self.assertEqual(engine.current_tick, 2)
        self.assertEqual(engine.journal.canonical_bytes(), before_bytes)
        self.assertEqual(engine.reducer.snapshot_hash(), before_hash)

        advance_live_mine_world(
            engine,
            {"kind": "move", "to_scene_id": "mine"},
        )
        player = engine.state["actors"][LIVE_MINE_WORLD_PLAYER_ACTOR_ID]
        self.assertEqual(player["location_id"], "mine")
        self.assertIsNone(player["pending_move"])

    def test_one_shot_driver_rejects_double_arm_and_clears_after_use(self) -> None:
        engine = create_live_mine_world_engine()
        directive = arm_live_player_intent(engine, {"kind": "wait"})
        driver = engine.intent_driver
        self.assertIsInstance(driver, LivePlayerIntentDriver)
        assert isinstance(driver, LivePlayerIntentDriver)
        self.assertTrue(driver.is_armed)
        self.assertEqual(driver.armed_world_step, 1)
        with self.assertRaises(ContractViolation):
            driver.arm(world_step=1, directive=directive)

        engine.advance(1)
        self.assertFalse(driver.is_armed)
        self.assertIsNone(driver.armed_world_step)

        malformed = IntentDirective(
            candidate={
                "signature": "wrong-target",
                "primitives": ["remain_at_location"],
                "operation_intent": "wrong-target",
                "local_change": "none",
                "expected_observable": "none",
                "target_actor_id": "p004",
            },
            spec={"operation": "remain", "target_actor_id": "p004"},
        )
        with self.assertRaises(ContractViolation):
            driver.arm(world_step=2, directive=malformed)
        self.assertFalse(driver.is_armed)

        unsupported = IntentDirective(
            candidate={
                "signature": "live:t2:p003:signal",
                "primitives": ["produce_local_signal"],
                "operation_intent": "inject-unsupported-operation",
                "local_change": "create-signal",
                "expected_observable": "signal-present",
                "target_actor_id": LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
            },
            spec={
                "operation": "emit_signal",
                "target_actor_id": LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
            },
        )
        with self.assertRaises(ContractViolation):
            driver.arm(world_step=2, directive=unsupported)
        self.assertFalse(driver.is_armed)

    def test_same_normalized_intent_sequence_is_byte_equivalent(self) -> None:
        commands = (
            {"kind": "wait"},
            {"kind": "move", "to_scene_id": "mine"},
            {"kind": "wait"},
            {"kind": "move", "to_scene_id": "settlement"},
            {"kind": "move", "to_scene_id": "field"},
            {"kind": "wait"},
        )
        left = create_live_mine_world_engine()
        right = create_live_mine_world_engine()
        for command in commands:
            advance_live_mine_world(left, command)
            advance_live_mine_world(right, deepcopy(command))

        self.assertEqual(left.current_tick, 6)
        self.assertEqual(
            left.journal.canonical_bytes(),
            right.journal.canonical_bytes(),
        )
        self.assertEqual(
            left.reducer.snapshot_hash(),
            right.reducer.snapshot_hash(),
        )
        candidate_signatures = [
            event["payload"]["candidate"]["signature"]
            for event in _events(
                left,
                kind="candidate_selected",
                actor_id=LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
            )
        ]
        self.assertTrue(
            all(
                "session" not in signature and "request" not in signature
                for signature in candidate_signatures
            )
        )

    def test_live_helpers_reject_a_frozen_fixture_engine_without_writes(self) -> None:
        frozen = EcosystemEngine.create(
            build_mine_world_config(),
            intent_driver=None,
        )
        before = frozen.journal.canonical_bytes()
        with self.assertRaises(ContractViolation):
            build_live_player_intent_directive(frozen, {"kind": "wait"})
        self.assertEqual(frozen.journal.canonical_bytes(), before)


if __name__ == "__main__":
    unittest.main()
