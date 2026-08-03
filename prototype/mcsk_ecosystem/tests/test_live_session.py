from __future__ import annotations

from copy import deepcopy
import threading
import unittest
from unittest.mock import patch

from mcsk_ecosystem.errors import (
    ContractViolation,
    LiveSessionCapacityError,
    LiveSessionConflict,
    LiveSessionInternalError,
    LiveSessionRateLimitError,
)
from mcsk_ecosystem.live_session import (
    LIVE_SESSION_SCHEMA_VERSION,
    LIVE_STEP_SCHEMA_VERSION,
    LiveMiningWorldService,
    create_live_mine_world_service,
)
from mcsk_ecosystem.service import create_mine_world_service
from mcsk_ecosystem.service import EcosystemObserverService


SESSION_FIELDS = {
    "schema_version",
    "session_id",
    "run_id",
    "player_actor_id",
    "lifecycle_state",
    "persistence_mode",
    "step_interval_ms",
    "world_step",
    "head_sequence",
    "head_event_id",
    "state_hash",
    "available_intents",
    "snapshot",
}
STEP_FIELDS = {
    "schema_version",
    "session_id",
    "run_id",
    "request_id",
    "expected_world_step",
    "applied_world_step",
    "normalized_intent",
    "from_head_sequence",
    "to_head_sequence",
    "state_hash",
    "events_page",
    "session",
}


class _Clock:
    def __init__(self) -> None:
        self.value = 0.0

    def __call__(self) -> float:
        return self.value


class LiveMiningWorldServiceTests(unittest.TestCase):
    def create(self, service: LiveMiningWorldService, request_id: str = "create-1"):
        return service.live_create_session(request_id)

    @staticmethod
    def commitment(envelope):
        return (
            envelope["world_step"],
            envelope["head_sequence"],
            envelope["head_event_id"],
            envelope["state_hash"],
        )

    def test_factory_preserves_frozen_surface_and_creates_real_step_zero(self) -> None:
        service = create_live_mine_world_service()
        self.assertEqual(
            service.game_snapshot(step=0),
            create_mine_world_service().game_snapshot(step=0),
        )
        envelope = self.create(service)
        self.assertEqual(set(envelope), SESSION_FIELDS)
        self.assertEqual(envelope["schema_version"], LIVE_SESSION_SCHEMA_VERSION)
        self.assertEqual(envelope["world_step"], 0)
        self.assertGreater(envelope["head_sequence"], 0)
        self.assertEqual(envelope["head_sequence"], envelope["snapshot"]["head_sequence"])
        self.assertEqual(envelope["player_actor_id"], "p003")
        self.assertEqual(envelope["lifecycle_state"], "ready")
        self.assertEqual(envelope["persistence_mode"], "process_memory")
        self.assertEqual(envelope["step_interval_ms"], 2_000)
        self.assertEqual(len(envelope["snapshot"]["scenes"]), 7)
        self.assertEqual(len(envelope["snapshot"]["actors"]), 8)
        self.assertEqual(len(envelope["snapshot"]["objects"]), 12)
        self.assertEqual(
            envelope["available_intents"],
            [
                {"kind": "wait"},
                {"kind": "move", "to_scene_id": "field"},
                {"kind": "move", "to_scene_id": "mine"},
                {"kind": "move", "to_scene_id": "outpost"},
            ],
        )

    def test_create_retry_is_exact_and_distinct_requests_are_isolated(self) -> None:
        service = LiveMiningWorldService()
        first = self.create(service, "create-a")
        self.assertEqual(self.create(service, "create-a"), first)
        second = self.create(service, "create-b")
        self.assertNotEqual(second["session_id"], first["session_id"])
        self.assertNotEqual(second["run_id"], first["run_id"])

        service.live_step_session(
            first["session_id"],
            request_id="step-a",
            expected_world_step=0,
            intent={"kind": "move", "to_scene_id": "mine"},
        )
        untouched = service.live_get_session(second["session_id"])
        self.assertEqual(self.commitment(untouched), self.commitment(second))
        first_now = service.live_get_session(first["session_id"])
        self.assertEqual(first_now["world_step"], 1)
        self.assertNotEqual(first_now["state_hash"], untouched["state_hash"])

    def test_wait_advances_once_and_only_player_uses_live_override(self) -> None:
        service = LiveMiningWorldService()
        created = self.create(service)
        receipt = service.live_step_session(
            created["session_id"],
            request_id="step-1",
            expected_world_step=0,
            intent={"kind": "wait"},
        )
        self.assertEqual(set(receipt), STEP_FIELDS)
        self.assertEqual(receipt["schema_version"], LIVE_STEP_SCHEMA_VERSION)
        self.assertEqual(receipt["applied_world_step"], 1)
        self.assertEqual(receipt["normalized_intent"], {"kind": "wait"})
        self.assertEqual(receipt["from_head_sequence"], created["head_sequence"])
        self.assertEqual(receipt["to_head_sequence"], receipt["session"]["head_sequence"])
        self.assertEqual(receipt["state_hash"], receipt["events_page"]["head_state_hash"])

        session = service._sessions[created["session_id"]]
        selections = [
            event
            for event in session.engine.journal.export()
            if event["tick"] == 1 and event["kind"] == "candidate_selected"
        ]
        self.assertEqual({event["actor_id"] for event in selections}, {f"p{i:03d}" for i in range(8)})
        player = next(event for event in selections if event["actor_id"] == "p003")
        self.assertIn("scripted_intent", player["payload"])
        self.assertTrue(
            all(
                "scripted_intent" not in event["payload"]
                for event in selections
                if event["actor_id"] != "p003"
            )
        )

    def test_move_is_authoritative_and_live_reads_are_read_only(self) -> None:
        service = LiveMiningWorldService()
        created = self.create(service)
        receipt = service.live_step_session(
            created["session_id"],
            request_id="move-1",
            expected_world_step=0,
            intent={"kind": "move", "to_scene_id": "mine"},
        )
        player = next(
            actor
            for actor in receipt["session"]["snapshot"]["actors"]
            if actor["actor_id"] == "p003"
        )
        self.assertEqual(player["current_scene_id"], "mine")
        before = self.commitment(receipt["session"])
        snapshot = service.live_game_snapshot(created["session_id"], step=1)
        events = service.live_game_events(
            created["session_id"],
            after_sequence=created["head_sequence"],
            limit=200,
        )
        self.assertEqual(snapshot["run_id"], created["run_id"])
        self.assertEqual(events["head_sequence"], receipt["to_head_sequence"])
        self.assertEqual(
            self.commitment(service.live_get_session(created["session_id"])),
            before,
        )

    def test_invalid_move_and_stale_expected_step_fail_without_progress(self) -> None:
        service = LiveMiningWorldService()
        created = self.create(service)
        before = self.commitment(created)
        with self.assertRaises(ContractViolation):
            service.live_step_session(
                created["session_id"],
                request_id="bad-move",
                expected_world_step=0,
                intent={"kind": "move", "to_scene_id": "river"},
            )
        self.assertEqual(
            self.commitment(service.live_get_session(created["session_id"])),
            before,
        )
        with self.assertRaises(LiveSessionConflict) as stale:
            service.live_step_session(
                created["session_id"],
                request_id="stale",
                expected_world_step=1,
                intent={"kind": "wait"},
            )
        self.assertEqual(stale.exception.code, "world_step_conflict")
        self.assertEqual(
            self.commitment(service.live_get_session(created["session_id"])),
            before,
        )

    def test_step_retry_is_exact_and_request_id_reuse_conflicts(self) -> None:
        service = LiveMiningWorldService()
        created = self.create(service)
        first = service.live_step_session(
            created["session_id"],
            request_id="same-step",
            expected_world_step=0,
            intent={"kind": "wait"},
        )
        self.assertEqual(
            service.live_step_session(
                created["session_id"],
                request_id="same-step",
                expected_world_step=0,
                intent={"kind": "wait"},
            ),
            first,
        )
        with self.assertRaises(LiveSessionConflict) as reused:
            service.live_step_session(
                created["session_id"],
                request_id="same-step",
                expected_world_step=0,
                intent={"kind": "move", "to_scene_id": "mine"},
            )
        self.assertEqual(reused.exception.code, "idempotency_conflict")
        self.assertEqual(service.live_get_session(created["session_id"])["world_step"], 1)

    def test_six_live_waits_cross_frozen_step_four_with_new_authoritative_heads(self) -> None:
        service = LiveMiningWorldService()
        current = self.create(service)
        commitments = [self.commitment(current)]
        for expected in range(6):
            receipt = service.live_step_session(
                current["session_id"],
                request_id=f"wait-{expected + 1}",
                expected_world_step=expected,
                intent={"kind": "wait"},
            )
            current = receipt["session"]
            commitments.append(self.commitment(current))
            self.assertEqual(current["world_step"], expected + 1)
            self.assertGreater(current["head_sequence"], commitments[-2][1])
            self.assertNotEqual(current["state_hash"], commitments[-2][3])
        self.assertEqual(current["world_step"], 6)
        self.assertGreater(current["world_step"], 4)

    def test_concurrent_same_request_advances_once(self) -> None:
        service = LiveMiningWorldService()
        created = self.create(service)
        barrier = threading.Barrier(3)
        results = []

        def call() -> None:
            barrier.wait()
            results.append(
                service.live_step_session(
                    created["session_id"],
                    request_id="concurrent-same",
                    expected_world_step=0,
                    intent={"kind": "wait"},
                )
            )

        threads = [threading.Thread(target=call) for _ in range(2)]
        for thread in threads:
            thread.start()
        barrier.wait()
        for thread in threads:
            thread.join(timeout=10)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0], results[1])
        self.assertEqual(service.live_get_session(created["session_id"])["world_step"], 1)

    def test_concurrent_distinct_requests_admit_one_expected_head(self) -> None:
        service = LiveMiningWorldService()
        created = self.create(service)
        barrier = threading.Barrier(3)
        outcomes = []

        def call(request_id: str) -> None:
            barrier.wait()
            try:
                outcomes.append(
                    service.live_step_session(
                        created["session_id"],
                        request_id=request_id,
                        expected_world_step=0,
                        intent={"kind": "wait"},
                    )
                )
            except LiveSessionConflict as exc:
                outcomes.append(exc)

        threads = [
            threading.Thread(target=call, args=(request_id,))
            for request_id in ("concurrent-a", "concurrent-b")
        ]
        for thread in threads:
            thread.start()
        barrier.wait()
        for thread in threads:
            thread.join(timeout=10)
        receipts = [item for item in outcomes if isinstance(item, dict)]
        conflicts = [item for item in outcomes if isinstance(item, LiveSessionConflict)]
        self.assertEqual(len(receipts), 1)
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0].code, "world_step_conflict")
        self.assertEqual(service.live_get_session(created["session_id"])["world_step"], 1)

    def test_registry_capacity_and_idle_expiry_are_bounded_without_timer(self) -> None:
        clock = _Clock()
        service = LiveMiningWorldService(
            max_sessions=1,
            idle_ttl_seconds=10,
            clock=clock,
        )
        first = self.create(service, "create-first")
        with self.assertRaises(LiveSessionCapacityError):
            self.create(service, "create-full")
        clock.value = 11
        second = self.create(service, "create-after-expiry")
        self.assertNotEqual(second["session_id"], first["session_id"])
        with self.assertRaises(KeyError):
            service.live_get_session(first["session_id"])

    def test_public_style_lru_eviction_prevents_a_stable_capacity_wedge(self) -> None:
        clock = _Clock()
        service = LiveMiningWorldService(
            max_sessions=1,
            idle_ttl_seconds=10_000,
            evict_lru_on_capacity=True,
            clock=clock,
        )
        first = self.create(service, "create-lru-first")
        clock.value = 1
        second = self.create(service, "create-lru-second")
        self.assertNotEqual(second["session_id"], first["session_id"])
        with self.assertRaises(KeyError):
            service.live_get_session(first["session_id"])

    def test_rate_limit_and_world_step_cap_bound_a_live_session(self) -> None:
        clock = _Clock()
        service = LiveMiningWorldService(
            min_step_interval_seconds=1,
            max_session_world_steps=2,
            clock=clock,
        )
        created = self.create(service, "create-bounded")
        first = service.live_step_session(
            created["session_id"],
            request_id="bounded-step-1",
            expected_world_step=0,
            intent={"kind": "wait"},
        )
        session = service._sessions[created["session_id"]]
        self.assertIsInstance(
            session.step_receipts["bounded-step-1"].compressed_response,
            bytes,
        )
        with self.assertRaises(LiveSessionRateLimitError):
            service.live_step_session(
                created["session_id"],
                request_id="bounded-step-2",
                expected_world_step=1,
                intent={"kind": "wait"},
            )
        self.assertEqual(service.live_get_session(created["session_id"])["world_step"], 1)

        clock.value = 1
        second = service.live_step_session(
            created["session_id"],
            request_id="bounded-step-2",
            expected_world_step=1,
            intent={"kind": "wait"},
        )
        self.assertEqual(second["applied_world_step"], 2)
        self.assertEqual(second["session"]["lifecycle_state"], "ended")
        self.assertEqual(
            service.live_step_session(
                created["session_id"],
                request_id="bounded-step-1",
                expected_world_step=0,
                intent={"kind": "wait"},
            ),
            first,
        )
        with self.assertRaises(LiveSessionConflict) as ended:
            service.live_step_session(
                created["session_id"],
                request_id="bounded-step-3",
                expected_world_step=2,
                intent={"kind": "wait"},
            )
        self.assertEqual(ended.exception.code, "session_ended")

    def test_unexpected_step_failure_faults_session_but_semantic_rejection_does_not(self) -> None:
        service = LiveMiningWorldService()
        created = self.create(service)
        with patch(
            "mcsk_ecosystem.live_session.advance_live_mine_world",
            side_effect=RuntimeError("injected failure"),
        ):
            with self.assertRaises(LiveSessionInternalError) as failed:
                service.live_step_session(
                    created["session_id"],
                    request_id="fault",
                    expected_world_step=0,
                    intent={"kind": "wait"},
                )
        self.assertIsInstance(failed.exception.__cause__, RuntimeError)
        faulted = service.live_get_session(created["session_id"])
        self.assertEqual(faulted["lifecycle_state"], "faulted")
        self.assertEqual(faulted["available_intents"], [])
        with self.assertRaises(LiveSessionConflict) as blocked:
            service.live_step_session(
                created["session_id"],
                request_id="after-fault",
                expected_world_step=0,
                intent={"kind": "wait"},
            )
        self.assertEqual(blocked.exception.code, "session_faulted")

    def test_post_advance_projection_failure_keeps_pre_step_last_good_envelope(self) -> None:
        service = LiveMiningWorldService()
        created = self.create(service)
        before = self.commitment(created)
        with patch.object(
            EcosystemObserverService,
            "game_events",
            side_effect=ContractViolation("injected projection failure"),
        ):
            with self.assertRaises(LiveSessionInternalError) as failed:
                service.live_step_session(
                    created["session_id"],
                    request_id="projection-fault",
                    expected_world_step=0,
                    intent={"kind": "wait"},
                )
        self.assertIsInstance(failed.exception.__cause__, ContractViolation)
        faulted = service.live_get_session(created["session_id"])
        self.assertEqual(faulted["lifecycle_state"], "faulted")
        self.assertEqual(self.commitment(faulted), before)

    def test_receipt_copy_failure_faults_with_pre_step_last_good(self) -> None:
        service = LiveMiningWorldService()
        created = self.create(service)

        def fail_receipt_copy(value):
            if (
                isinstance(value, dict)
                and value.get("schema_version") == LIVE_STEP_SCHEMA_VERSION
            ):
                raise RuntimeError("injected receipt copy failure")
            return deepcopy(value)

        with patch(
            "mcsk_ecosystem.live_session.deepcopy",
            side_effect=fail_receipt_copy,
        ):
            with self.assertRaises(LiveSessionInternalError) as failed:
                service.live_step_session(
                    created["session_id"],
                    request_id="receipt-copy-fault",
                    expected_world_step=0,
                    intent={"kind": "wait"},
                )
        self.assertIsInstance(failed.exception.__cause__, RuntimeError)
        session = service._sessions[created["session_id"]]
        self.assertEqual(session.engine.current_tick, 1)
        self.assertNotIn("receipt-copy-fault", session.step_receipts)
        faulted = service.live_get_session(created["session_id"])
        self.assertEqual(faulted["lifecycle_state"], "faulted")
        self.assertEqual(self.commitment(faulted), self.commitment(created))

    def test_outbound_copy_failure_faults_but_cached_retry_is_exact(self) -> None:
        service = LiveMiningWorldService()
        created = self.create(service)
        step_response_copies = 0

        def fail_outbound_copy(value):
            nonlocal step_response_copies
            if (
                isinstance(value, dict)
                and value.get("schema_version") == LIVE_STEP_SCHEMA_VERSION
            ):
                step_response_copies += 1
                if step_response_copies == 2:
                    raise RuntimeError("injected outbound copy failure")
            return deepcopy(value)

        with patch(
            "mcsk_ecosystem.live_session.deepcopy",
            side_effect=fail_outbound_copy,
        ):
            with self.assertRaises(LiveSessionInternalError) as failed:
                service.live_step_session(
                    created["session_id"],
                    request_id="outbound-copy-fault",
                    expected_world_step=0,
                    intent={"kind": "wait"},
                )
        self.assertIsInstance(failed.exception.__cause__, RuntimeError)
        session = service._sessions[created["session_id"]]
        self.assertEqual(session.lifecycle_state, "faulted")
        self.assertIn("outbound-copy-fault", session.step_receipts)

        replay = service.live_step_session(
            created["session_id"],
            request_id="outbound-copy-fault",
            expected_world_step=0,
            intent={"kind": "wait"},
        )
        self.assertEqual(replay["request_id"], "outbound-copy-fault")
        self.assertEqual(replay["applied_world_step"], 1)
        self.assertEqual(session.engine.current_tick, 1)


if __name__ == "__main__":
    unittest.main()
