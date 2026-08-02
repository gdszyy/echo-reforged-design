from __future__ import annotations

import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from mcsk_ecosystem.audit import run_audit
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.model import default_world_step_config
from mcsk_ecosystem.movement import WORLD_STEP_MOVEMENT_SCHEMA_VERSION
from mcsk_ecosystem.scheduler import ConflictClaim
from mcsk_ecosystem.storage import RunArchive, SaveBundle


def _movement_config(
    *,
    seed: int = 311,
    maturity_age_ticks: int = 240,
    maximum_age_ticks: int = 50_000,
    consume_interval_ticks: int = 60,
    mobility_work_unit_u64: int = 50,
) -> dict:
    config = default_world_step_config(seed=seed, actor_count=8)
    for key in config["initial_stocks"]:
        config["initial_stocks"][key] = 0
    config["rules"].update(
        {
            "maturity_age_ticks": maturity_age_ticks,
            "maximum_age_ticks": maximum_age_ticks,
            "consume_interval_ticks": consume_interval_ticks,
            "mobility_work_unit_u64": mobility_work_unit_u64,
        }
    )
    config["civilization"]["actor_spaces"] = {}
    config["civilization"]["actor_locations"] = {
        f"p{index:03d}": "settlement" for index in range(8)
    }
    return config


def _events(
    engine: EcosystemEngine,
    *,
    tick: int,
    kind: str,
    subject_actor_id: str | None = None,
) -> list[dict]:
    result = []
    for event in engine.journal.export():
        if event["tick"] != tick or event["kind"] != kind:
            continue
        if subject_actor_id is not None:
            payload_actor = event["payload"].get("actor_id")
            if (
                event["actor_id"] != subject_actor_id
                and payload_actor != subject_actor_id
            ):
                continue
        result.append(event)
    return result


class WorldStepMovementRuntimeTests(unittest.TestCase):
    def test_standard_speed_arrives_one_adjacent_scene_and_discards_overflow(
        self,
    ) -> None:
        config = _movement_config(mobility_work_unit_u64=125)
        engine = EcosystemEngine.create(config)

        engine.advance(1)

        actor = engine.state["actors"]["p002"]
        self.assertEqual(actor["location_id"], "field")
        self.assertIsNone(actor["pending_move"])
        moved = _events(
            engine,
            tick=1,
            kind="actor_moved",
            subject_actor_id="p002",
        )
        self.assertEqual(len(moved), 1)
        payload = moved[0]["payload"]
        self.assertEqual(
            payload["movement_schema_version"],
            WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
        )
        self.assertEqual(payload["from_location_id"], "settlement")
        self.assertEqual(payload["to_location_id"], "field")
        self.assertTrue(payload["movement_result"]["completed"])
        self.assertEqual(
            payload["movement_result"]["requested_work_u64"],
            250,
        )
        self.assertEqual(
            payload["movement_result"]["applied_work_u64"],
            100,
        )
        self.assertEqual(
            payload["movement_result"]["discarded_work_u64"],
            150,
        )
        self.assertFalse(
            _events(
                engine,
                tick=1,
                kind="actor_moved",
                subject_actor_id="p002",
            )[0]["payload"]["to_location_id"]
            == "river"
        )

    def test_slow_move_progresses_then_replay_continues_to_arrival(self) -> None:
        config = _movement_config(
            maturity_age_ticks=1,
            consume_interval_ticks=60,
        )
        continuous = EcosystemEngine.create(config)
        continuous.advance(1)

        actor_after_one = continuous.state["actors"]["p001"]
        self.assertEqual(actor_after_one["location_id"], "settlement")
        self.assertEqual(
            actor_after_one["pending_move"]["progress_work_u64"],
            50,
        )
        progressed = _events(
            continuous,
            tick=1,
            kind="move_progressed",
            subject_actor_id="p001",
        )
        self.assertEqual(len(progressed), 1)
        self.assertFalse(
            progressed[0]["payload"]["movement_result"]["completed"]
        )
        self.assertEqual(
            progressed[0]["payload"]["movement_result"][
                "next_pending_move"
            ],
            actor_after_one["pending_move"],
        )

        resumed = EcosystemEngine.from_events(
            config,
            continuous.journal.export(),
        )
        continuous.advance(1)
        resumed.advance(1)

        self.assertEqual(
            resumed.journal.canonical_bytes(),
            continuous.journal.canonical_bytes(),
        )
        self.assertEqual(resumed.state, continuous.state)
        actor_after_two = continuous.state["actors"]["p001"]
        self.assertEqual(actor_after_two["location_id"], "field")
        self.assertIsNone(actor_after_two["pending_move"])
        self.assertEqual(
            len(
                _events(
                    continuous,
                    tick=2,
                    kind="actor_moved",
                    subject_actor_id="p001",
                )
            ),
            1,
        )

    def test_snapshot_resume_continues_pending_move_byte_exactly(self) -> None:
        config = _movement_config(
            maturity_age_ticks=1,
            consume_interval_ticks=60,
        )
        continuous = EcosystemEngine.create(config)
        continuous.advance(1)

        with tempfile.TemporaryDirectory() as temporary:
            archive = RunArchive(Path(temporary) / "r3-movement")
            archive.save_checkpoint(
                SaveBundle.from_runtime(
                    experiment_id="r3-movement-resume",
                    version="test-v1",
                    hypothesis=(
                        "snapshot resume preserves pending movement"
                    ),
                    variables={"world_steps_before_resume": 1},
                    config=config,
                    journal=continuous.journal,
                    reducer=continuous.reducer,
                    snapshots=continuous.snapshots,
                    metadata={"resume_reason": "movement-test"},
                )
            )
            resumed = archive.resume()
            resumed_events = resumed.journal.export()
            root = resumed_events[0]
            latest_time = [
                event
                for event in resumed_events
                if event["kind"] == "time_advanced"
            ][-1]
            resumed_engine = EcosystemEngine(
                config=config,
                journal=resumed.journal,
                reducer=resumed.reducer,
                root_event_id=root["event_id"],
                latest_time_event_id=latest_time["event_id"],
            )

            continuous.advance(1)
            resumed_engine.advance(1)

        self.assertEqual(
            resumed_engine.journal.canonical_bytes(),
            continuous.journal.canonical_bytes(),
        )
        self.assertEqual(resumed_engine.state, continuous.state)
        self.assertEqual(
            resumed_engine.state["actors"]["p001"]["location_id"],
            "field",
        )

    def test_major_communication_action_pauses_without_changing_progress(
        self,
    ) -> None:
        config = _movement_config(
            maturity_age_ticks=1,
            consume_interval_ticks=2,
        )
        engine = EcosystemEngine.create(config)
        engine.advance(1)
        before = engine.state["actors"]["p001"]["pending_move"]

        engine.advance(1)

        after = engine.state["actors"]["p001"]["pending_move"]
        self.assertEqual(after, before)
        self.assertEqual(after["last_progress_world_step"], 1)
        self.assertEqual(
            len(
                _events(
                    engine,
                    tick=2,
                    kind="signal_emitted",
                    subject_actor_id="p001",
                )
            ),
            1,
        )
        paused = _events(
            engine,
            tick=2,
            kind="move_paused",
            subject_actor_id="p001",
        )
        self.assertEqual(len(paused), 1)
        self.assertEqual(paused[0]["payload"]["pending_move"], before)
        self.assertEqual(
            paused[0]["payload"]["occupied_by_operation"],
            "emit_signal",
        )
        self.assertEqual(
            paused[0]["payload"]["occupied_action_status"],
            "COMPLETED",
        )
        settlement = engine.journal.get(
            paused[0]["parent_event_ids"][0]
        )
        self.assertEqual(settlement["kind"], "action_settled")
        self.assertEqual(settlement["payload"]["operation"], "emit_signal")

    def test_death_explicitly_cancels_pending_move_before_actor_died(
        self,
    ) -> None:
        config = _movement_config(
            maturity_age_ticks=1,
            maximum_age_ticks=2,
            consume_interval_ticks=60,
        )
        engine = EcosystemEngine.create(config)
        engine.advance(1)
        self.assertIsNotNone(
            engine.state["actors"]["p001"]["pending_move"]
        )

        engine.advance(1)

        cancelled = _events(
            engine,
            tick=2,
            kind="move_cancelled",
            subject_actor_id="p001",
        )
        died = _events(
            engine,
            tick=2,
            kind="actor_died",
            subject_actor_id="p001",
        )
        self.assertEqual(len(cancelled), 1)
        self.assertEqual(len(died), 1)
        self.assertLess(cancelled[0]["sequence"], died[0]["sequence"])
        self.assertEqual(
            cancelled[0]["payload"]["reason"],
            "age-limit-reached",
        )
        self.assertEqual(
            engine.journal.get(cancelled[0]["parent_event_ids"][0])[
                "kind"
            ],
            "lifecycle_settled",
        )
        actor = engine.state["actors"]["p001"]
        self.assertFalse(actor["alive"])
        self.assertEqual(actor["location_id"], "settlement")
        self.assertIsNone(actor["pending_move"])

    def test_conflict_rejected_continuation_pauses_and_retains_progress(
        self,
    ) -> None:
        config = _movement_config(
            maturity_age_ticks=1,
            consume_interval_ticks=60,
            mobility_work_unit_u64=25,
        )
        engine = EcosystemEngine.create(config)
        engine.advance(1)
        before = {
            actor_id: engine.state["actors"][actor_id]["pending_move"]
            for actor_id in ("p001", "p002")
        }
        original_claims = engine._conflict_claims_for_operation

        def competing_claims(actor_id: str, spec: dict):
            if (
                actor_id in {"p001", "p002"}
                and spec["operation"] == "move"
            ):
                return (
                    ConflictClaim(
                        conflict_key=(
                            "test-only:exclusive-route-entry:"
                            "settlement:field"
                        ),
                        mode="exclusive",
                        amount_u64=1,
                    ),
                )
            return original_claims(actor_id, spec)

        with patch.object(
            engine,
            "_conflict_claims_for_operation",
            side_effect=competing_claims,
        ):
            engine.advance(1)

        settlements = {
            event["actor_id"]: event
            for event in engine.journal.export()
            if event["tick"] == 2
            and event["kind"] == "action_settled"
            and event["actor_id"] in {"p001", "p002"}
        }
        losers = [
            actor_id
            for actor_id, settlement in settlements.items()
            if settlement["payload"]["status"] == "REJECTED"
        ]
        self.assertEqual(len(losers), 1)
        loser = losers[0]
        self.assertEqual(
            engine.state["actors"][loser]["pending_move"],
            before[loser],
        )
        paused = _events(
            engine,
            tick=2,
            kind="move_paused",
            subject_actor_id=loser,
        )
        self.assertEqual(len(paused), 1)
        self.assertEqual(
            paused[0]["payload"]["occupied_by_operation"],
            "move",
        )
        self.assertEqual(
            paused[0]["payload"]["occupied_action_status"],
            "REJECTED",
        )
        self.assertEqual(
            paused[0]["payload"]["reason"],
            "world-step-conflict-not-admitted",
        )

    def test_route_is_two_separate_adjacent_arrivals_without_node_skip(
        self,
    ) -> None:
        engine = EcosystemEngine.create(_movement_config())

        engine.advance(2)

        moves = [
            event["payload"]
            for event in engine.journal.export()
            if event["kind"] == "actor_moved"
            and event["actor_id"] == "p002"
        ]
        self.assertEqual(
            [
                (
                    payload["from_location_id"],
                    payload["to_location_id"],
                )
                for payload in moves
            ],
            [
                ("settlement", "field"),
                ("field", "river"),
            ],
        )
        self.assertEqual(
            engine.state["actors"]["p002"]["location_id"],
            "river",
        )

    def test_progress_pause_and_arrival_pass_independent_audit(self) -> None:
        config = _movement_config(
            maturity_age_ticks=1,
            consume_interval_ticks=2,
        )
        config["initial_stocks"]["capable_actor_food"] = 2
        config["civilization"]["actor_spaces"] = {
            "p000": "space:cedar-house"
        }
        engine = EcosystemEngine.create(config)
        engine.advance(1)
        original_builder = engine._build_candidates

        def with_one_food_transfer(
            actor_id: str,
            tick: int,
            projection: dict,
            q_trace: dict | None,
        ):
            candidates, specs, affordances = original_builder(
                actor_id,
                tick,
                projection,
                q_trace,
            )
            if actor_id == "p002" and tick == 2:
                signature = "test-transfer-food-to-p001"
                candidates.append(
                    {
                        "signature": signature,
                        "primitives": [
                            "move_held_resource_to_reachable_actor"
                        ],
                        "operation_intent": (
                            "transfer-one-food-to-visible-actor"
                        ),
                        "local_change": "relocate-one-food",
                        "expected_observable": (
                            "food-entered-target-account"
                        ),
                        "target_actor_id": "p001",
                    }
                )
                specs[signature] = {
                    "operation": "transfer_resource",
                    "resource": "food",
                    "source_account_id": "acct:p002",
                    "destination_account_id": "acct:p001",
                    "amount": 1,
                    "target_actor_id": "p001",
                    "operation_domain": "food_relocation",
                }
            return candidates, specs, affordances

        with patch.object(
            engine,
            "_build_candidates",
            side_effect=with_one_food_transfer,
        ):
            engine.advance(1)
        engine.advance(2)

        audit = run_audit(
            engine.journal,
            engine.reducer,
            cycle_ticks=config["cycle_ticks"],
            check_macro=False,
            check_narrative=False,
        )

        self.assertEqual(audit["verdict"], "PASS")
        self.assertTrue(
            all(check["status"] == "PASS" for check in audit["checks"])
        )
        self.assertEqual(
            engine.state["actors"]["p001"]["location_id"],
            "field",
        )
        self.assertIsNone(
            engine.state["actors"]["p001"]["pending_move"]
        )


if __name__ == "__main__":
    unittest.main()
