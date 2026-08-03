from __future__ import annotations

import http.client
import json
import threading
import unittest
from unittest.mock import patch
from pathlib import Path
from typing import Any

from mcsk_ecosystem.errors import ContractViolation, LiveSessionRateLimitError
from mcsk_ecosystem.live_session import LiveMiningWorldService
from mcsk_ecosystem.server import create_server
from mcsk_ecosystem.service import EcosystemObserverService


class LiveSessionServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = LiveMiningWorldService()
        static_dir = (
            Path(__file__).resolve().parents[2]
            / "mcsk_game_ui"
            / "fixed_scene_v1"
            / "static"
        )
        self.server = create_server(
            self.service,
            host="127.0.0.1",
            port=0,
            static_dir=static_dir,
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.host, self.port = self.server.server_address[:2]

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)

    def request(
        self,
        method: str,
        target: str,
        *,
        raw_body: bytes | None = None,
        payload: Any = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], Any]:
        supplied_headers = dict(headers or {})
        body = raw_body
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            supplied_headers.setdefault("Content-Type", "application/json")
        if body is not None:
            supplied_headers.setdefault("Content-Length", str(len(body)))
        connection = http.client.HTTPConnection(self.host, self.port, timeout=10)
        connection.request(method, target, body=body, headers=supplied_headers)
        response = connection.getresponse()
        content = response.read()
        result = (
            response.status,
            {key.lower(): value for key, value in response.getheaders()},
            None if not content else json.loads(content.decode("utf-8")),
        )
        connection.close()
        return result

    def create_session(self, request_id: str = "http-create") -> dict[str, Any]:
        status, headers, payload = self.request(
            "POST",
            "/api/live/sessions",
            payload={"request_id": request_id},
        )
        self.assertEqual(status, 201, payload)
        self.assertEqual(headers["cache-control"], "no-store")
        self.assertNotIn("view", payload)
        self.assertNotIn("data", payload)
        return payload

    def test_create_resume_step_and_session_replay_are_direct_versioned_json(self) -> None:
        created = self.create_session()
        session_id = created["session_id"]

        status, _headers, resumed = self.request(
            "GET",
            f"/api/live/sessions/{session_id}",
        )
        self.assertEqual(status, 200)
        self.assertEqual(resumed, created)

        status, _headers, receipt = self.request(
            "POST",
            f"/api/live/sessions/{session_id}/steps",
            payload={
                "request_id": "http-step-1",
                "expected_world_step": 0,
                "intent": {"kind": "wait"},
            },
        )
        self.assertEqual(status, 200, receipt)
        self.assertEqual(receipt["applied_world_step"], 1)
        self.assertEqual(receipt["session"]["world_step"], 1)

        status, _headers, snapshot = self.request(
            "GET",
            f"/api/live/sessions/{session_id}/snapshot?step=1",
        )
        self.assertEqual(status, 200)
        self.assertEqual(snapshot["schema_version"], "mcsk-game-read-v1")
        self.assertEqual(snapshot["run_id"], created["run_id"])
        status, _headers, events = self.request(
            "GET",
            f"/api/live/sessions/{session_id}/events"
            f"?after_sequence={created['head_sequence']}&limit=200",
        )
        self.assertEqual(status, 200)
        self.assertEqual(events["schema_version"], "mcsk-game-read-v1")
        self.assertEqual(events["head_sequence"], receipt["to_head_sequence"])

    def test_create_and_step_retries_are_idempotent_over_http(self) -> None:
        created = self.create_session("http-create-retry")
        self.assertEqual(self.create_session("http-create-retry"), created)
        target = f"/api/live/sessions/{created['session_id']}/steps"
        body = {
            "request_id": "http-same-step",
            "expected_world_step": 0,
            "intent": {"kind": "wait"},
        }
        status, _headers, first = self.request("POST", target, payload=body)
        self.assertEqual(status, 200)
        status, _headers, second = self.request("POST", target, payload=body)
        self.assertEqual(status, 200)
        self.assertEqual(second, first)

        changed = deepcopy_json(body)
        changed["intent"] = {"kind": "move", "to_scene_id": "mine"}
        status, _headers, conflict = self.request("POST", target, payload=changed)
        self.assertEqual(status, 409)
        self.assertEqual(conflict["error"]["code"], "idempotency_conflict")

    def test_http_statuses_distinguish_bad_shape_missing_conflict_and_semantics(self) -> None:
        cases = [
            (
                "POST",
                "/api/live/sessions",
                {"request_id": "create", "extra": True},
                400,
                "invalid_live_session_create",
            ),
            (
                "GET",
                "/api/live/sessions/live-missing",
                None,
                404,
                "not_found",
            ),
            (
                "GET",
                "/api/live/sessions",
                None,
                405,
                "method_not_allowed",
            ),
        ]
        for method, target, payload, expected_status, expected_code in cases:
            with self.subTest(target=target):
                status, _headers, result = self.request(method, target, payload=payload)
                self.assertEqual(status, expected_status)
                self.assertEqual(result["error"]["code"], expected_code)

        created = self.create_session("status-create")
        target = f"/api/live/sessions/{created['session_id']}/steps"
        status, _headers, bad_integer = self.request(
            "POST",
            target,
            payload={
                "request_id": "bad-int",
                "expected_world_step": True,
                "intent": {"kind": "wait"},
            },
        )
        self.assertEqual(status, 400)
        self.assertEqual(bad_integer["error"]["code"], "invalid_integer")

        status, _headers, invalid_move = self.request(
            "POST",
            target,
            payload={
                "request_id": "bad-move",
                "expected_world_step": 0,
                "intent": {"kind": "move", "to_scene_id": "river"},
            },
        )
        self.assertEqual(status, 422)
        self.assertEqual(invalid_move["error"]["code"], "contract_violation")
        status, _headers, stale = self.request(
            "POST",
            target,
            payload={
                "request_id": "stale",
                "expected_world_step": 1,
                "intent": {"kind": "wait"},
            },
        )
        self.assertEqual(status, 409)
        self.assertEqual(stale["error"]["code"], "world_step_conflict")

    def test_live_step_rate_limit_maps_to_429(self) -> None:
        with patch.object(
            self.service,
            "live_step_session",
            side_effect=LiveSessionRateLimitError("retry the same request later"),
        ):
            status, _headers, payload = self.request(
                "POST",
                "/api/live/sessions/live-rate-limited/steps",
                payload={
                    "request_id": "rate-step",
                    "expected_world_step": 0,
                    "intent": {"kind": "wait"},
                },
            )
        self.assertEqual(status, 429)
        self.assertEqual(payload["error"]["code"], "live_step_rate_limited")

    def test_strict_json_and_method_matrix_fail_before_service_mutation(self) -> None:
        duplicate = b'{"request_id":"one","request_id":"two"}'
        status, _headers, payload = self.request(
            "POST",
            "/api/live/sessions",
            raw_body=duplicate,
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "invalid_json")
        for method in ("GET", "HEAD", "PUT", "PATCH", "DELETE", "OPTIONS"):
            status, _headers, payload = self.request(
                method,
                "/api/live/sessions/live-missing/steps",
                headers={"Connection": "close"},
            )
            self.assertEqual(status, 405, method)
            if method != "HEAD":
                self.assertEqual(payload["error"]["code"], "method_not_allowed")

    def test_registry_capacity_maps_to_503_and_old_game_get_never_changes(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)

        self.service = LiveMiningWorldService(max_sessions=1, idle_ttl_seconds=10_000)
        static_dir = (
            Path(__file__).resolve().parents[2]
            / "mcsk_game_ui"
            / "fixed_scene_v1"
            / "static"
        )
        self.server = create_server(
            self.service,
            host="127.0.0.1",
            port=0,
            static_dir=static_dir,
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.host, self.port = self.server.server_address[:2]

        status, _headers, frozen_before = self.request("GET", "/api/game/snapshot")
        self.assertEqual(status, 200)
        created = self.create_session("capacity-first")
        status, _headers, full = self.request(
            "POST",
            "/api/live/sessions",
            payload={"request_id": "capacity-second"},
        )
        self.assertEqual(status, 503)
        self.assertEqual(full["error"]["code"], "session_capacity")
        status, _headers, _receipt = self.request(
            "POST",
            f"/api/live/sessions/{created['session_id']}/steps",
            payload={
                "request_id": "capacity-step",
                "expected_world_step": 0,
                "intent": {"kind": "wait"},
            },
        )
        self.assertEqual(status, 200)
        status, _headers, frozen_after = self.request("GET", "/api/game/snapshot")
        self.assertEqual(status, 200)
        self.assertEqual(frozen_after, frozen_before)

    def test_post_advance_internal_failures_map_to_500_and_fault_session(self) -> None:
        failures = (
            ContractViolation("injected projection contract failure"),
            KeyError("injected projection key failure"),
        )
        for index, failure in enumerate(failures):
            with self.subTest(failure=type(failure).__name__):
                created = self.create_session(f"internal-create-{index}")
                with patch.object(
                    EcosystemObserverService,
                    "game_events",
                    side_effect=failure,
                ):
                    status, _headers, payload = self.request(
                        "POST",
                        f"/api/live/sessions/{created['session_id']}/steps",
                        payload={
                            "request_id": f"internal-step-{index}",
                            "expected_world_step": 0,
                            "intent": {"kind": "wait"},
                        },
                    )
                self.assertEqual(status, 500, payload)
                self.assertEqual(
                    payload["error"]["code"],
                    "live_session_internal_error",
                )
                status, _headers, faulted = self.request(
                    "GET",
                    f"/api/live/sessions/{created['session_id']}",
                )
                self.assertEqual(status, 200)
                self.assertEqual(faulted["lifecycle_state"], "faulted")
                self.assertEqual(faulted["world_step"], 0)


def deepcopy_json(value: Any) -> Any:
    return json.loads(json.dumps(value))


if __name__ == "__main__":
    unittest.main()
