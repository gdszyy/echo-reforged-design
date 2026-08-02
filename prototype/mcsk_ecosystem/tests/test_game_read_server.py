from __future__ import annotations

import http.client
import json
import threading
import unittest
from pathlib import Path
from typing import Any

from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.server import ObserverService, create_server
from mcsk_ecosystem.service import create_game_acceptance_service


class FakeGameReadService:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...]]] = []

    def game_snapshot(
        self,
        scene_id: str | None,
        step: int | None,
    ) -> dict[str, Any]:
        self.calls.append(("game_snapshot", (scene_id, step)))
        if scene_id == "missing":
            raise KeyError(scene_id)
        if step is not None and step > 7:
            raise ContractViolation("future step")
        return {
            "schema_version": "mcsk-game-read-v1",
            "projection_version": "mcsk-game-projection-v1",
            "selected_scene_id": "A" if scene_id is None else scene_id,
            "as_of_world_step": 7 if step is None else step,
        }

    def game_events(
        self,
        after_sequence: int,
        limit: int,
    ) -> dict[str, Any]:
        self.calls.append(("game_events", (after_sequence, limit)))
        if after_sequence > 156:
            raise ContractViolation("future cursor")
        if not 1 <= limit <= 200:
            raise ContractViolation("invalid limit")
        return {
            "schema_version": "mcsk-game-read-v1",
            "projection_version": "mcsk-game-projection-v1",
            "after_sequence": after_sequence,
            "next_sequence": after_sequence,
            "head_sequence": 156,
            "events": [],
        }


class GameReadServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = FakeGameReadService()
        static_dir = (
            Path(__file__).resolve().parents[2]
            / "mcsk_game_ui"
            / "archive"
            / "observer_v1"
            / "static"
        )
        self.server = create_server(
            self.service,  # type: ignore[arg-type] - focused route fake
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
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        connection = http.client.HTTPConnection(self.host, self.port, timeout=3)
        connection.request(method, target, body=body, headers=headers or {})
        response = connection.getresponse()
        content = response.read()
        result = (
            response.status,
            {key.lower(): value for key, value in response.getheaders()},
            content,
        )
        connection.close()
        return result

    def json_request(
        self,
        method: str,
        target: str,
        **kwargs: Any,
    ) -> tuple[int, dict[str, str], Any]:
        status, headers, body = self.request(method, target, **kwargs)
        return status, headers, json.loads(body.decode("utf-8"))

    def test_snapshot_and_events_are_direct_json_with_frozen_defaults(self) -> None:
        status, headers, snapshot = self.json_request("GET", "/api/game/snapshot")
        self.assertEqual(status, 200)
        self.assertEqual(headers["cache-control"], "no-store")
        self.assertEqual(snapshot["schema_version"], "mcsk-game-read-v1")
        self.assertEqual(snapshot["selected_scene_id"], "A")
        self.assertNotIn("view", snapshot)
        self.assertNotIn("data", snapshot)

        status, _headers, selected = self.json_request(
            "GET",
            "/api/game/snapshot?scene_id=R1&step=3",
        )
        self.assertEqual(status, 200)
        self.assertEqual(selected["selected_scene_id"], "R1")
        self.assertEqual(selected["as_of_world_step"], 3)

        status, _headers, default_page = self.json_request(
            "GET",
            "/api/game/events",
        )
        self.assertEqual(status, 200)
        self.assertEqual(default_page["after_sequence"], 0)
        self.assertNotIn("view", default_page)
        self.assertNotIn("data", default_page)

        status, _headers, page = self.json_request(
            "GET",
            "/api/game/events?after_sequence=41&limit=2",
        )
        self.assertEqual(status, 200)
        self.assertEqual(page["after_sequence"], 41)
        self.assertEqual(
            self.service.calls,
            [
                ("game_snapshot", (None, None)),
                ("game_snapshot", ("R1", 3)),
                ("game_events", (0, 100)),
                ("game_events", (41, 2)),
            ],
        )

    def test_errors_map_to_400_404_and_422_without_shape_wrapping(self) -> None:
        cases = [
            (
                "/api/game/snapshot?scene_id=missing",
                404,
                "not_found",
            ),
            (
                "/api/game/snapshot?step=8",
                422,
                "contract_violation",
            ),
            (
                "/api/game/events?after_sequence=157",
                422,
                "contract_violation",
            ),
            (
                "/api/game/events?limit=0",
                422,
                "contract_violation",
            ),
            (
                "/api/game/events?limit=201",
                422,
                "contract_violation",
            ),
            (
                "/api/game/snapshot?step=-1",
                400,
                "invalid_integer",
            ),
            (
                "/api/game/snapshot?scene_id=bad!",
                400,
                "invalid_identifier",
            ),
            (
                "/api/game/events?limit=1&limit=2",
                400,
                "duplicate_parameter",
            ),
            (
                "/api/game/events?cursor=1",
                400,
                "unknown_parameter",
            ),
        ]
        for target, expected_status, expected_code in cases:
            with self.subTest(target=target):
                status, _headers, payload = self.json_request("GET", target)
                self.assertEqual(status, expected_status)
                self.assertEqual(payload["error"]["code"], expected_code)
                self.assertNotIn("view", payload)
                self.assertNotIn("data", payload)

    def test_mutating_and_head_methods_are_json_405_without_service_calls(self) -> None:
        for method in ("POST", "HEAD", "PUT", "PATCH", "DELETE", "OPTIONS"):
            for path in ("/api/game/snapshot", "/api/game/events"):
                with self.subTest(method=method, path=path):
                    before = list(self.service.calls)
                    status, headers, body = self.request(
                        method,
                        path,
                        headers={"Connection": "close"},
                    )
                    self.assertEqual(status, 405)
                    self.assertEqual(self.service.calls, before)
                    self.assertIn("application/json", headers["content-type"])
                    if method != "HEAD":
                        payload = json.loads(body.decode("utf-8"))
                        self.assertEqual(
                            payload["error"]["code"],
                            "method_not_allowed",
                        )

    def test_acceptance_factory_satisfies_protocol_and_is_not_advanceable(self) -> None:
        service = create_game_acceptance_service()
        self.assertIsInstance(service, ObserverService)
        snapshot = service.game_snapshot(step=0)
        self.assertEqual(snapshot["run_id"], "mcsk-r4-acceptance-v1")
        self.assertEqual(snapshot["selected_scene_id"], "A")
        with self.assertRaisesRegex(ContractViolation, "read-only"):
            service.control("advance", 1)


if __name__ == "__main__":
    unittest.main()
