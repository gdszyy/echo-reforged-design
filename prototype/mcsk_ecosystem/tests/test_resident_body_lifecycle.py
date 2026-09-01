"""Packet 3A injury, capability, death, persistence, privacy, and live seams."""

from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.live_mine_world import (
    LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
    advance_live_mine_world,
    build_live_mine_world_config,
    create_live_mine_world_intent_driver,
)
from mcsk_ecosystem.resident_action_read import (
    RESIDENT_ACTION_AUTHORIZATION_SCHEMA_VERSION,
    RESIDENT_ACTION_VIEW_REQUEST_SCHEMA_VERSION,
    project_resident_action_evidence,
)
from mcsk_ecosystem.resident_body import (
    RESIDENT_BODY_PROJECTION_SCHEMA_VERSION,
)
from mcsk_ecosystem.resident_body_fixture import (
    body_operation_spec,
    create_resident_body_fixture,
)
from mcsk_ecosystem.state import StateReducer


def _request(events: list[dict], state: dict, view: str, actor_scope: str) -> dict:
    head = events[-1]
    return {
        "schema_version": RESIDENT_ACTION_VIEW_REQUEST_SCHEMA_VERSION,
        "view": view,
        "actor_scope": actor_scope,
        "authorization": {
            "schema_version": RESIDENT_ACTION_AUTHORIZATION_SCHEMA_VERSION,
            "authorization_id": f"m3a-grant:{view}:{actor_scope}",
            "view": view,
            "actor_scope": actor_scope,
        },
        "source": {
            "head_sequence": head["sequence"],
            "head_event_id": head["event_id"],
            "head_event_hash": head["event_hash"],
            "state_hash": sha256_json(state),
        },
    }


class ResidentBodyInjuryRecoveryTests(unittest.TestCase):
    def test_injury_and_supported_recovery_are_parented_and_resource_backed(self) -> None:
        fixture = create_resident_body_fixture(
            schedule={
                2: {"p002": body_operation_spec("p002", "rest")},
                3: {"p002": body_operation_spec("p002", "basic_care")},
            }
        )
        engine = fixture.engine
        root_id = engine.journal.export()[0]["event_id"]
        exposure = engine.record_resident_body_injury(
            actor_id="p002",
            magnitude_u64=35,
            direct_cause="fixture-fall",
            cause_event_id=root_id,
        )
        before_care = engine.state["accounts"]["acct:p002"]["balances"][
            "basic_care"
        ]

        engine.advance(1)
        injured = engine.state["resident_body"]["actors"]["p002"]
        self.assertEqual(injured["channels"]["injury_u64"], 35)
        self.assertEqual(injured["channels"]["pain_u64"], 35)
        first_transition = engine.journal.get(injured["last_transition_event_id"])
        self.assertIn(exposure["event_id"], first_transition["parent_event_ids"])
        self.assertTrue(
            all(
                cause["event_id"] in first_transition["parent_event_ids"]
                for cause in first_transition["payload"]["causes"]
            )
        )

        engine.advance(1)
        rested = engine.state["resident_body"]["actors"]["p002"]
        self.assertEqual(rested["channels"]["injury_u64"], 35)
        self.assertEqual(rested["support"]["last_rest_tick"], 2)

        engine.advance(1)
        recovered = engine.state["resident_body"]["actors"]["p002"]
        self.assertEqual(recovered["channels"]["injury_u64"], 25)
        self.assertEqual(recovered["channels"]["pain_u64"], 23)
        self.assertEqual(recovered["support"]["last_care_tick"], 3)
        self.assertEqual(
            engine.state["accounts"]["acct:p002"]["balances"]["basic_care"],
            before_care - 1,
        )

    def test_basic_care_without_prior_actual_rest_does_not_recover_injury(self) -> None:
        fixture = create_resident_body_fixture(
            schedule={2: {"p002": body_operation_spec("p002", "basic_care")}}
        )
        engine = fixture.engine
        engine.record_resident_body_injury(
            actor_id="p002",
            magnitude_u64=35,
            direct_cause="fixture-fall",
            cause_event_id=engine.journal.export()[0]["event_id"],
        )
        engine.advance(2)
        body = engine.state["resident_body"]["actors"]["p002"]
        self.assertEqual(body["channels"]["injury_u64"], 35)
        self.assertEqual(body["support"]["last_rest_tick"], None)
        self.assertEqual(body["support"]["last_care_tick"], 2)

    def test_independent_penalties_reduce_real_movement_work(self) -> None:
        baseline = create_resident_body_fixture(
            schedule={2: {"p004": body_operation_spec("p004", "move", to_location_id="settlement")}}
        )
        baseline.engine.advance(2)
        baseline_attempt = next(
            event
            for event in baseline.engine.journal.export()
            if event["tick"] == 2
            and event["kind"] == "action_attempted"
            and event["actor_id"] == "p004"
        )

        injured = create_resident_body_fixture(
            schedule={2: {"p004": body_operation_spec("p004", "move", to_location_id="settlement")}}
        )
        injured.engine.record_resident_body_injury(
            actor_id="p004",
            magnitude_u64=35,
            direct_cause="fixture-fall",
            cause_event_id=injured.engine.journal.export()[0]["event_id"],
        )
        injured.engine.advance(2)
        body = injured.engine.state["resident_body"]["actors"]["p004"]
        injury_penalty = body["capabilities"]["penalties"]["injury_u64"]
        pain_penalty = body["capabilities"]["penalties"]["pain_u64"]
        self.assertGreater(injury_penalty["movement_work_u64"], 0)
        self.assertGreater(pain_penalty["movement_work_u64"], 0)
        injured_attempt = next(
            event
            for event in injured.engine.journal.export()
            if event["tick"] == 2
            and event["kind"] == "action_attempted"
            and event["actor_id"] == "p004"
        )
        self.assertEqual(
            baseline_attempt["payload"]["physical_commitment"]["movement_result"][
                "requested_work_u64"
            ],
            100,
        )
        self.assertEqual(
            injured_attempt["payload"]["physical_commitment"]["movement_result"][
                "requested_work_u64"
            ],
            60,
        )
        self.assertEqual(
            injured.engine.state["actors"]["p004"]["location_id"], "mine"
        )
        self.assertIsNotNone(
            injured.engine.state["actors"]["p004"]["pending_move"]
        )


class ResidentBodyDeathPersistencePrivacyTests(unittest.TestCase):
    def test_fatal_injury_is_irreversible_and_world_continues(self) -> None:
        fixture = create_resident_body_fixture()
        engine = fixture.engine
        account_before = deepcopy(engine.state["accounts"]["acct:p002"])
        engine.record_resident_body_injury(
            actor_id="p002",
            magnitude_u64=100,
            direct_cause="fixture-fatal-fall",
            cause_event_id=engine.journal.export()[0]["event_id"],
        )
        engine.advance(1)
        death = next(
            event
            for event in engine.journal.export()
            if event["kind"] == "actor_died"
            and event["payload"].get("actor_id") == "p002"
        )
        transition_id = death["payload"]["body_transition_event_id"]
        self.assertFalse(engine.state["actors"]["p002"]["alive"])
        self.assertEqual(engine.state["actors"]["p002"]["death_reason"], "fatal-injury")
        self.assertIn(transition_id, death["parent_event_ids"])
        self.assertEqual(engine.state["accounts"]["acct:p002"], account_before)
        other_age = engine.state["resident_body"]["actors"]["p003"]["channels"][
            "age_ticks"
        ]
        engine.advance(1)
        self.assertEqual(engine.current_tick, 2)
        self.assertFalse(engine.state["actors"]["p002"]["alive"])
        self.assertEqual(
            engine.state["resident_body"]["actors"]["p003"]["channels"][
                "age_ticks"
            ],
            other_age + 1,
        )

    def test_age_boundary_death_uses_body_age_and_dependents_continue(self) -> None:
        fixture = create_resident_body_fixture(age_boundary=True)
        fixture.engine.advance(2)
        self.assertFalse(fixture.engine.state["actors"]["p002"]["alive"])
        self.assertEqual(
            fixture.engine.state["actors"]["p002"]["death_reason"],
            "age-limit-reached",
        )
        self.assertTrue(fixture.engine.state["actors"]["p000"]["alive"])
        fixture.engine.advance(1)
        self.assertEqual(fixture.engine.current_tick, 3)

    def test_event_replay_snapshot_and_three_views_are_exact_and_non_mutating(self) -> None:
        fixture = create_resident_body_fixture(
            schedule={1: {"p002": body_operation_spec("p002", "drink")}}
        )
        engine = fixture.engine
        engine.advance(2)
        events = engine.journal.export()
        state = engine.state
        digest_before = engine.journal.digest()
        state_hash_before = sha256_json(state)

        restored = EcosystemEngine.from_events(
            engine.config,
            events,
            intent_driver=fixture.driver,
        )
        self.assertEqual(restored.state, state)
        self.assertEqual(restored.journal.digest(), digest_before)
        snapshot = engine.capture_snapshot()
        restored_reducer = StateReducer.from_verified_snapshot(
            snapshot["state"],
            sequence=snapshot["sequence"],
            prior_events=events,
        )
        self.assertEqual(restored_reducer.snapshot_hash(), snapshot["state_hash"])

        public = project_resident_action_evidence(
            config=engine.config,
            events=events,
            state=state,
            request=_request(events, state, "public", "public"),
            inferences=[],
        )
        own = project_resident_action_evidence(
            config=engine.config,
            events=events,
            state=state,
            request=_request(events, state, "self", "p002"),
            inferences=[],
        )
        audit = project_resident_action_evidence(
            config=engine.config,
            events=events,
            state=state,
            request=_request(events, state, "audit", "all"),
            inferences=[],
        )
        self.assertEqual(public["schema_version"], RESIDENT_BODY_PROJECTION_SCHEMA_VERSION)
        self.assertIsNone(public["body_state"])
        self.assertTrue(all(record["payload"] is None for record in public["records"]))
        self.assertEqual(own["body_state"]["actor_id"], "p002")
        self.assertTrue(
            any(
                record["kind"] == "resident_body_state_changed"
                and record["payload"] is not None
                for record in own["records"]
            )
        )
        self.assertEqual(set(audit["body_state"]), set(state["actors"]))
        self.assertEqual(engine.journal.digest(), digest_before)
        self.assertEqual(sha256_json(engine.state), state_hash_before)


class LiveWorldContinuationRegressionTests(unittest.TestCase):
    def test_alive_but_next_step_ineligible_then_dead_player_does_not_stop_world(self) -> None:
        config = build_live_mine_world_config()
        config["rules"]["consume_interval_ticks"] = 1
        config["rules"]["stress_death_threshold"] = 1
        driver = create_live_mine_world_intent_driver()
        engine = EcosystemEngine.create(config, intent_driver=driver)

        advance_live_mine_world(engine, {"kind": "wait"})
        player = engine.state["actors"][LIVE_MINE_WORLD_PLAYER_ACTOR_ID]
        self.assertTrue(player["alive"])
        self.assertEqual(player["stress"], 1)

        advance_live_mine_world(engine, {"kind": "wait"})
        self.assertFalse(
            engine.state["actors"][LIVE_MINE_WORLD_PLAYER_ACTOR_ID]["alive"]
        )
        player_attempts = [
            event
            for event in engine.journal.export()
            if event["tick"] == 2
            and event["kind"] == "action_attempted"
            and event["actor_id"] == LIVE_MINE_WORLD_PLAYER_ACTOR_ID
        ]
        self.assertEqual(player_attempts, [])
        advance_live_mine_world(engine, {"kind": "wait"})
        self.assertEqual(engine.current_tick, 3)
        self.assertTrue(engine.state["actors"]["p004"]["alive"])


if __name__ == "__main__":
    unittest.main()
