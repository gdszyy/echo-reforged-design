from __future__ import annotations

import http.client
import json
import threading
import unittest
from pathlib import Path
from typing import Any

from mcsk_ecosystem.server import create_server


EVENT_ID = "e000000001:0123456789abcdef"
ANCHOR_ID = "e000000002:fedcba9876543210"


class FakeObserverService:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.lock = threading.Lock()
        self.tick = 17

    def record(self, name: str, *args: Any) -> None:
        with self.lock:
            self.calls.append((name, args))

    def world_summary(self, tick: int | None) -> dict[str, Any]:
        self.record("world_summary", tick)
        return {"tick": self.tick if tick is None else tick, "population": 2, "event_id": EVENT_ID}

    def world_story(self, tick: int | None) -> dict[str, Any]:
        self.record("world_story", tick)
        return {"sentences": [{"text": "资源被结算。", "evidence_event_ids": [EVENT_ID]}]}

    def people(self, tick: int | None) -> dict[str, Any]:
        self.record("people", tick)
        return {"people": [{"actor_id": "p001", "display_name": "Resident 01", "alive": True}]}

    def person_story(self, actor_id: str, tick: int | None) -> dict[str, Any]:
        self.record("person_story", actor_id, tick)
        return {"sentences": [{"text": f"{actor_id} 看到了一个信号。", "evidence_event_ids": [EVENT_ID]}]}

    def civilization_summary(self, tick: int | None) -> dict[str, Any]:
        self.record("civilization_summary", tick)
        return {"enabled": True, "drilldown_event_ids": [EVENT_ID]}

    def person_civilization(self, actor_id: str, tick: int | None) -> dict[str, Any]:
        self.record("person_civilization", actor_id, tick)
        return {"enabled": True, "actor_id": actor_id, "drilldown_event_ids": [EVENT_ID]}

    def timeline(self, from_tick: int, to_tick: int) -> dict[str, Any]:
        self.record("timeline", from_tick, to_tick)
        return {"events": [{"event_id": EVENT_ID, "tick": from_tick, "kind": "time_advanced"}]}

    def slice_view(self, tick: int | None, window: tuple[int, int] | None) -> dict[str, Any]:
        self.record("slice_view", tick, window)
        return {"tick": tick, "window": window, "population": 2}

    def event_detail(
        self,
        event_id: str,
        viewer_mode: str,
        *,
        knowledge_anchor_event_id: str | None = None,
    ) -> dict[str, Any]:
        self.record(
            "event_detail",
            event_id,
            viewer_mode,
            *(
                (knowledge_anchor_event_id,)
                if knowledge_anchor_event_id is not None
                else ()
            ),
        )
        if viewer_mode == "audit":
            return {"event_id": event_id, "scope": "world", "world_truth": {"resource": "food"}}
        return {
            "event_id": event_id,
            "viewer_mode": viewer_mode,
            "subject_knowledge": [EVENT_ID],
            "knowledge_anchor_event_id": knowledge_anchor_event_id,
        }

    def report_event_detail(
        self,
        run_id: str,
        event_id: str,
        viewer_mode: str,
        *,
        knowledge_anchor_event_id: str | None = None,
    ) -> dict[str, Any]:
        self.record(
            "report_event_detail",
            run_id,
            event_id,
            viewer_mode,
            *(
                (knowledge_anchor_event_id,)
                if knowledge_anchor_event_id is not None
                else ()
            ),
        )
        return {
            "run": {"run_id": run_id},
            "evidence_ref": {"run_id": run_id, "event_id": event_id},
            "viewer_mode": viewer_mode,
            "knowledge_anchor_event_id": knowledge_anchor_event_id,
        }

    def compare(self, left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
        self.record("compare", left, right)
        return {"left": left, "right": right, "differences": []}

    def control(self, action: str, value: int) -> dict[str, Any]:
        self.record("control", action, value)
        if action != "advance":
            raise AssertionError("the HTTP layer must only issue advance")
        self.tick += value
        return {"tick": self.tick, "advanced": value}


class ObserverServerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.service = FakeObserverService()
        static_dir = (
            Path(__file__).resolve().parents[2]
            / "mcsk_game_ui"
            / "archive"
            / "observer_v1"
            / "static"
        )
        self.server = create_server(self.service, host="127.0.0.1", port=0, static_dir=static_dir)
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
        result = response.status, {key.lower(): value for key, value in response.getheaders()}, content
        connection.close()
        return result

    def json_request(self, method: str, target: str, **kwargs: Any) -> tuple[int, dict[str, str], Any]:
        status, headers, body = self.request(method, target, **kwargs)
        return status, headers, json.loads(body.decode("utf-8"))

    def test_static_entry_and_assets_are_served_with_security_headers(self) -> None:
        status, headers, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["content-type"])
        self.assertIn(b"MCSK", body)
        self.assertEqual(headers["x-content-type-options"], "nosniff")
        self.assertIn("default-src 'self'", headers["content-security-policy"])

        status, headers, body = self.request("GET", "/app.js")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers["content-type"])
        self.assertIn(b"/api/control", body)

        status, headers, body = self.request("HEAD", "/styles.css")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"")
        self.assertGreater(int(headers["content-length"]), 0)

    def test_read_only_routes_never_call_control(self) -> None:
        targets = [
            "/api/world?tick=5",
            "/api/world/story?tick=5",
            "/api/people?tick=5",
            "/api/people/p001/story?tick=5",
            "/api/civilization?tick=5",
            "/api/people/p001/civilization?tick=5",
            "/api/timeline?from=1&to=5",
            "/api/slice?tick=5",
            "/api/slice?from=1&to=5",
            "/api/events/e000000001:0123456789abcdef?viewer_mode=audit",
            "/api/runs/E10/events/e000000001:0123456789abcdef?viewer_mode=audit",
            "/api/compare?left_seed=7&left_tick=5&right_seed=8&right_tick=5",
        ]
        for target in targets:
            status, _headers, payload = self.json_request("GET", target)
            self.assertEqual(status, 200, (target, payload))
            self.assertIn("data", payload)
        self.assertNotIn("control", [name for name, _args in self.service.calls])
        self.assertIn(("slice_view", (5, None)), self.service.calls)
        self.assertIn(("slice_view", (None, (1, 5))), self.service.calls)
        self.assertIn(("civilization_summary", (5,)), self.service.calls)
        self.assertIn(("person_civilization", ("p001", 5)), self.service.calls)
        self.assertIn(
            ("report_event_detail", ("E10", EVENT_ID, "audit")),
            self.service.calls,
        )

    def test_advance_is_the_only_server_control(self) -> None:
        body = json.dumps({"action": "advance", "value": 3}).encode("utf-8")
        status, _headers, payload = self.json_request(
            "POST",
            "/api/control",
            body=body,
            headers={"Content-Type": "application/json", "Content-Length": str(len(body))},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["advanced"], 3)
        self.assertEqual(self.service.calls, [("control", ("advance", 3))])

        rejected = json.dumps({"action": "seek", "value": 9}).encode("utf-8")
        status, _headers, payload = self.json_request(
            "POST",
            "/api/control",
            body=rejected,
            headers={"Content-Type": "application/json", "Content-Length": str(len(rejected))},
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "read_only_control")
        self.assertEqual(self.service.calls, [("control", ("advance", 3))])

        non_object = json.dumps([]).encode("utf-8")
        status, _headers, payload = self.json_request(
            "POST",
            "/api/control",
            body=non_object,
            headers={
                "Content-Type": "application/json",
                "Content-Length": str(len(non_object)),
            },
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "invalid_control")
        self.assertEqual(self.service.calls, [("control", ("advance", 3))])

    def test_privacy_mode_is_explicit_and_normalized_for_service(self) -> None:
        status, _headers, audit = self.json_request(
            "GET",
            f"/api/events/{EVENT_ID}?viewer_mode=audit",
        )
        self.assertEqual(status, 200)
        self.assertEqual(audit["view"]["mode"], "audit")
        self.assertIn("world_truth", audit["data"])

        status, _headers, subject = self.json_request(
            "GET",
            f"/api/events/{EVENT_ID}?viewer_mode=subject&subject_id=p001",
        )
        self.assertEqual(status, 200)
        self.assertEqual(subject["view"]["mode"], "subject")
        self.assertEqual(subject["view"]["subject_id"], "p001")
        self.assertIn(("event_detail", (EVENT_ID, "subject:p001")), self.service.calls)

        status, _headers, anchored = self.json_request(
            "GET",
            f"/api/events/{EVENT_ID}?viewer_mode=subject&subject_id=p001"
            f"&knowledge_anchor_event_id={ANCHOR_ID}",
        )
        self.assertEqual(status, 200)
        self.assertEqual(
            anchored["data"]["knowledge_anchor_event_id"],
            ANCHOR_ID,
        )
        self.assertIn(
            ("event_detail", (EVENT_ID, "subject:p001", ANCHOR_ID)),
            self.service.calls,
        )

        status, _headers, payload = self.json_request(
            "GET",
            f"/api/events/{EVENT_ID}?viewer_mode=subject",
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "invalid_viewer")

        status, _headers, payload = self.json_request(
            "GET",
            f"/api/events/{EVENT_ID}?viewer_mode=audit"
            f"&knowledge_anchor_event_id={ANCHOR_ID}",
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "invalid_viewer")

    def test_report_evidence_route_requires_explicit_run_and_viewer(self) -> None:
        status, _headers, audit = self.json_request(
            "GET",
            f"/api/runs/E10/events/{EVENT_ID}?viewer_mode=audit",
        )
        self.assertEqual(status, 200)
        self.assertEqual(audit["data"]["run"]["run_id"], "E10")
        self.assertIn(
            ("report_event_detail", ("E10", EVENT_ID, "audit")),
            self.service.calls,
        )

        status, _headers, subject = self.json_request(
            "GET",
            f"/api/runs/E10/events/{EVENT_ID}?viewer_mode=subject&subject_id=p001",
        )
        self.assertEqual(status, 200)
        self.assertEqual(subject["view"]["subject_id"], "p001")
        self.assertIn(
            ("report_event_detail", ("E10", EVENT_ID, "subject:p001")),
            self.service.calls,
        )

        status, _headers, anchored = self.json_request(
            "GET",
            f"/api/runs/E10/events/{EVENT_ID}?viewer_mode=subject&subject_id=p001"
            f"&knowledge_anchor_event_id={ANCHOR_ID}",
        )
        self.assertEqual(status, 200)
        self.assertEqual(
            anchored["data"]["knowledge_anchor_event_id"],
            ANCHOR_ID,
        )
        self.assertIn(
            (
                "report_event_detail",
                ("E10", EVENT_ID, "subject:p001", ANCHOR_ID),
            ),
            self.service.calls,
        )

        status, _headers, payload = self.json_request(
            "GET", f"/api/runs/E10/events/{EVENT_ID}?viewer_mode=subject"
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "invalid_viewer")

    def test_routes_queries_and_paths_fail_closed(self) -> None:
        cases = [
            ("GET", "/..%2Fmcsk_ecosystem%2Fcanonical.py", 400, "unsafe_path"),
            ("GET", "/canonical.py", 404, "not_found"),
            ("GET", "/api/world?tick=1&tick=2", 400, "duplicate_parameter"),
            ("GET", "/api/world?seek=5", 400, "unknown_parameter"),
            ("GET", "/api/slice?tick=1&from=0&to=1", 400, "invalid_slice"),
            ("GET", "/api/timeline?from=9&to=2", 400, "invalid_range"),
            ("GET", "/api/events/not/one?viewer_mode=audit", 404, "route_not_found"),
        ]
        for method, target, expected_status, expected_code in cases:
            status, _headers, payload = self.json_request(method, target)
            self.assertEqual(status, expected_status, target)
            self.assertEqual(payload["error"]["code"], expected_code, target)


if __name__ == "__main__":
    unittest.main()
