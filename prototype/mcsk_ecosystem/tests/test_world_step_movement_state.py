from __future__ import annotations

from copy import deepcopy
import unittest
from unittest.mock import patch

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.model import (
    WORLD_STEP_RUNTIME_MODE,
    build_initial_payload,
    default_civilization_config,
    default_config,
    default_world_step_config,
    validate_config,
)
from mcsk_ecosystem.movement import (
    MAX_U64,
    WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
    compute_move_progress,
    directed_edge_id,
)
from mcsk_ecosystem.state import (
    WORLD_STEP_STATE_SCHEMA_VERSION,
    StateReducer,
)


def _event(
    *,
    sequence: int,
    kind: str,
    tick: int,
    payload: dict[str, object],
    actor_id: str,
    location_id: str | None,
) -> dict[str, object]:
    return {
        "event_id": f"event:{sequence}:{kind}",
        "sequence": sequence,
        "tick": tick,
        "cycle": 0,
        "phase": "initial" if kind == "world_initialized" else "fact",
        "kind": kind,
        "actor_id": actor_id,
        "location_id": location_id,
        "scope": "world",
        "owner_actor_id": None,
        "parent_event_ids": [] if sequence == 0 else [f"event:{sequence - 1}:parent"],
        "payload": payload,
        "previous_event_hash": None,
        "event_hash": sha256_json({"sequence": sequence, "kind": kind}),
    }


class WorldStepMovementStateTests(unittest.TestCase):
    def setUp(self) -> None:
        patcher = patch("mcsk_ecosystem.state.validate_event_shape", lambda _event: None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _reducer(self) -> StateReducer:
        reducer = StateReducer()
        reducer.apply(
            _event(
                sequence=0,
                kind="world_initialized",
                tick=0,
                payload=build_initial_payload(default_world_step_config()),
                actor_id="system:world",
                location_id=None,
            )
        )
        return reducer

    def _progress(
        self,
        reducer: StateReducer,
        *,
        actor_id: str = "p003",
        tick: int = 1,
        requested_work: int = 50,
    ) -> dict[str, object]:
        assert reducer.state is not None
        actor = reducer.state["actors"][actor_id]
        source = actor["location_id"]
        target = "field"
        result = compute_move_progress(
            current_scene_id=source,
            to_scene_id=target,
            edge_id=directed_edge_id(source, target),
            required_work=100,
            effective_mobility=requested_work,
            adjacent_scene_ids=reducer.state["locations"][source]["neighbors"],
            world_step=tick,
            pending_move=actor["pending_move"],
        ).to_dict()
        reducer.apply(
            _event(
                sequence=reducer.last_sequence + 1,
                kind="move_progressed",
                tick=tick,
                actor_id=actor_id,
                location_id=source,
                payload={
                    "movement_schema_version": WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
                    "actor_id": actor_id,
                    "movement_result": result,
                    "operation_domain": "movement",
                },
            )
        )
        return result

    def test_v3_config_root_and_state_are_explicit_without_changing_legacy(self) -> None:
        config = default_world_step_config()
        self.assertEqual(config["rules"]["default_edge_work_u64"], 100)
        self.assertEqual(config["rules"]["mobility_work_unit_u64"], 50)
        payload = build_initial_payload(config)
        self.assertEqual(payload["runtime_mode"], WORLD_STEP_RUNTIME_MODE)
        self.assertTrue(
            all(
                "pending_move" in actor and actor["pending_move"] is None
                for actor in payload["actors"]
            )
        )

        reducer = self._reducer()
        assert reducer.state is not None
        self.assertEqual(
            reducer.state["schema_version"],
            WORLD_STEP_STATE_SCHEMA_VERSION,
        )
        self.assertEqual(reducer.state["runtime_mode"], WORLD_STEP_RUNTIME_MODE)

        for legacy in (default_config(), default_civilization_config()):
            legacy_payload = build_initial_payload(legacy)
            self.assertNotIn("runtime_mode", legacy_payload)
            self.assertTrue(
                all("pending_move" not in actor for actor in legacy_payload["actors"])
            )
            self.assertNotIn("default_edge_work_u64", legacy["rules"])
            self.assertNotIn("mobility_work_unit_u64", legacy["rules"])

    def test_directed_edge_identity_is_stable_and_directional(self) -> None:
        expected = "edge-v1:" + sha256_json(
            {
                "from_scene_id": "settlement",
                "to_scene_id": "field",
            }
        )
        self.assertEqual(directed_edge_id("settlement", "field"), expected)
        self.assertNotEqual(
            directed_edge_id("settlement", "field"),
            directed_edge_id("field", "settlement"),
        )

    def test_world_step_movement_rule_units_must_fit_u64(self) -> None:
        for field in ("default_edge_work_u64", "mobility_work_unit_u64"):
            with self.subTest(field=field):
                config = default_world_step_config()
                config["rules"][field] = MAX_U64 + 1
                with self.assertRaisesRegex(ContractViolation, "fit in u64"):
                    validate_config(config)

    def test_partial_pause_and_arrival_preserve_then_clear_pending_move(self) -> None:
        reducer = self._reducer()
        first = self._progress(reducer)
        assert reducer.state is not None
        actor = reducer.state["actors"]["p003"]
        pending = deepcopy(actor["pending_move"])

        self.assertEqual(actor["location_id"], "settlement")
        self.assertEqual(first["next_progress_work_u64"], 50)
        self.assertEqual(pending["last_progress_world_step"], 1)
        self.assertEqual(reducer.state["body_blocks"], {})

        reducer.apply(
            _event(
                sequence=2,
                kind="move_paused",
                tick=2,
                actor_id="p003",
                location_id="settlement",
                payload={
                    "movement_schema_version": WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
                    "actor_id": "p003",
                    "pending_move": deepcopy(pending),
                    "reason": "another-major-action-occupied-step",
                    "occupied_by_operation": "emit_signal",
                    "occupied_action_status": "COMPLETED",
                },
            )
        )
        self.assertEqual(actor["pending_move"], pending)
        self.assertEqual(actor["pending_move"]["last_progress_world_step"], 1)
        self.assertEqual(
            reducer.state["last_fact_by_actor"]["p003"],
            "event:2:move_paused",
        )

        completed = compute_move_progress(
            current_scene_id="settlement",
            to_scene_id="field",
            edge_id=directed_edge_id("settlement", "field"),
            required_work=100,
            effective_mobility=50,
            adjacent_scene_ids=reducer.state["locations"]["settlement"]["neighbors"],
            world_step=3,
            pending_move=actor["pending_move"],
        ).to_dict()
        reducer.apply(
            _event(
                sequence=3,
                kind="actor_moved",
                tick=3,
                actor_id="p003",
                location_id="field",
                payload={
                    "actor_id": "p003",
                    "from_location_id": "settlement",
                    "to_location_id": "field",
                    "operation_domain": "movement",
                    "released_body_block_target_ids": [],
                    "movement_schema_version": WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
                    "movement_result": completed,
                },
            )
        )
        self.assertEqual(actor["location_id"], "field")
        self.assertEqual(
            reducer.state["accounts"][actor["account_id"]]["location_id"],
            "field",
        )
        self.assertIsNone(actor["pending_move"])
        self.assertEqual(
            reducer.state["last_fact_by_actor"]["p003"],
            "event:3:actor_moved",
        )

    def test_cancel_is_strong_and_death_requires_cancel_first(self) -> None:
        blocked = self._reducer()
        self._progress(blocked)
        assert blocked.state is not None
        actor = blocked.state["actors"]["p003"]
        with self.assertRaisesRegex(ContractViolation, "cancelled before actor death"):
            blocked.apply(
                _event(
                    sequence=2,
                    kind="actor_died",
                    tick=2,
                    actor_id="system:lifecycle",
                    location_id="settlement",
                    payload={
                        "actor_id": "p003",
                        "inventory_account_id": actor["account_id"],
                        "reason": "maximum_age",
                    },
                )
            )

        reducer = self._reducer()
        self._progress(reducer)
        assert reducer.state is not None
        actor = reducer.state["actors"]["p003"]
        before = deepcopy(actor["pending_move"])
        reducer.apply(
            _event(
                sequence=2,
                kind="move_cancelled",
                tick=2,
                actor_id="system:lifecycle",
                location_id="settlement",
                payload={
                    "movement_schema_version": WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
                    "actor_id": "p003",
                    "before_pending_move": before,
                    "reason": "actor-died",
                    "operation_domain": "lifecycle",
                },
            )
        )
        self.assertIsNone(actor["pending_move"])
        self.assertEqual(actor["location_id"], "settlement")
        self.assertEqual(reducer.state["body_blocks"], {})
        self.assertEqual(
            reducer.state["last_fact_by_actor"]["p003"],
            "event:2:move_cancelled",
        )

        reducer.apply(
            _event(
                sequence=3,
                kind="actor_died",
                tick=2,
                actor_id="system:lifecycle",
                location_id="settlement",
                payload={
                    "actor_id": "p003",
                    "inventory_account_id": actor["account_id"],
                    "reason": "maximum_age",
                },
            )
        )
        self.assertFalse(actor["alive"])

    def test_reducer_rejects_tampered_progress_jump_and_pause(self) -> None:
        reducer = self._reducer()
        assert reducer.state is not None
        actor = reducer.state["actors"]["p003"]
        result = compute_move_progress(
            current_scene_id="settlement",
            to_scene_id="field",
            edge_id=directed_edge_id("settlement", "field"),
            required_work=100,
            effective_mobility=50,
            adjacent_scene_ids=reducer.state["locations"]["settlement"]["neighbors"],
            world_step=1,
        ).to_dict()
        result["next_progress_work_u64"] = 60
        with self.assertRaisesRegex(
            ContractViolation,
            "differs from deterministic recomputation",
        ):
            reducer.apply(
                _event(
                    sequence=1,
                    kind="move_progressed",
                    tick=1,
                    actor_id="p003",
                    location_id="settlement",
                    payload={
                        "movement_schema_version": WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
                        "actor_id": "p003",
                        "movement_result": result,
                        "operation_domain": "movement",
                    },
                )
            )
        self.assertIsNone(actor["pending_move"])

        clean = self._reducer()
        self._progress(clean)
        assert clean.state is not None
        pending = deepcopy(clean.state["actors"]["p003"]["pending_move"])
        tampered = deepcopy(pending)
        tampered["last_progress_world_step"] = 2
        with self.assertRaisesRegex(ContractViolation, "preserve pending movement exactly"):
            clean.apply(
                _event(
                    sequence=2,
                    kind="move_paused",
                    tick=2,
                    actor_id="p003",
                    location_id="settlement",
                    payload={
                        "movement_schema_version": WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
                        "actor_id": "p003",
                        "pending_move": tampered,
                        "reason": "occupied",
                        "occupied_by_operation": "emit_signal",
                        "occupied_action_status": "COMPLETED",
                    },
                )
            )
        self.assertEqual(clean.state["actors"]["p003"]["pending_move"], pending)

    def test_world_step_newborn_must_explicitly_start_without_pending_move(self) -> None:
        reducer = self._reducer()
        assert reducer.state is not None
        template = deepcopy(reducer.state["actors"]["p001"])
        template.update(
            {
                "actor_id": "p999",
                "display_name": "Resident 999",
                "account_id": "acct:p999",
                "birth_tick": 1,
                "initial_age_ticks": 0,
                "pending_move": None,
            }
        )
        account = {
            "account_id": "acct:p999",
            "account_kind": "actor",
            "owner_id": "p999",
            "location_id": template["location_id"],
            "balances": {"food": 0, "ore": 0, "marker": 0},
        }
        reducer.apply(
            _event(
                sequence=1,
                kind="actor_born",
                tick=1,
                actor_id="system:lifecycle",
                location_id=template["location_id"],
                payload={"actor": template, "account": account},
            )
        )
        self.assertIsNone(reducer.state["actors"]["p999"]["pending_move"])

        missing = deepcopy(template)
        missing.update({"actor_id": "p998", "account_id": "acct:p998"})
        missing.pop("pending_move")
        missing_account = {
            **account,
            "account_id": "acct:p998",
            "owner_id": "p998",
        }
        with self.assertRaisesRegex(ContractViolation, "newborn"):
            reducer.apply(
                _event(
                    sequence=2,
                    kind="actor_born",
                    tick=2,
                    actor_id="system:lifecycle",
                    location_id=missing["location_id"],
                    payload={"actor": missing, "account": missing_account},
                )
            )


if __name__ == "__main__":
    unittest.main()
