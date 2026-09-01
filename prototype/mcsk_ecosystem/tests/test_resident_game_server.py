from __future__ import annotations

from copy import deepcopy
import http.client
import json
from pathlib import Path
import threading
import unittest
from typing import Any

from mcsk_ecosystem.resident_game_session import ResidentGameService
from mcsk_ecosystem.server import create_server


class ResidentGameServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.service = ResidentGameService(view="public", actor_scope="public")
        static_dir = (
            Path(__file__).resolve().parents[2]
            / "mcsk_game_ui"
            / "fixed_scene_v1"
            / "static"
        )
        cls.server = create_server(
            cls.service,
            host="127.0.0.1",
            port=0,
            static_dir=static_dir,
        )
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.host, cls.port = cls.server.server_address[:2]

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def request(
        self,
        method: str,
        target: str,
        *,
        payload: Any = None,
        raw_body: bytes | None = None,
    ) -> tuple[int, dict[str, str], Any]:
        headers: dict[str, str] = {"Connection": "close"}
        body = raw_body
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if body is not None:
            headers["Content-Length"] = str(len(body))
            headers.setdefault("Content-Type", "application/json")
        connection = http.client.HTTPConnection(self.host, self.port, timeout=20)
        connection.request(method, target, body=body, headers=headers)
        response = connection.getresponse()
        content = response.read()
        result = (
            response.status,
            {key.lower(): value for key, value in response.getheaders()},
            None if not content else json.loads(content.decode("utf-8")),
        )
        connection.close()
        return result

    def create_session(self, suffix: str) -> dict[str, Any]:
        status, headers, payload = self.request(
            "POST",
            "/api/resident-live/v2/sessions",
            payload={
                "request_id": f"create-{suffix}",
                "read_request": self.service.initial_read_request(),
            },
        )
        self.assertEqual(status, 201, payload)
        self.assertEqual(headers["cache-control"], "no-store")
        return payload

    def test_create_resume_step_and_evidence_routes(self) -> None:
        created = self.create_session("flow")
        session_id = created["session_id"]
        binding = deepcopy(created["read_request"])

        status, _headers, resumed = self.request(
            "POST",
            f"/api/resident-live/v2/sessions/{session_id}/resume",
            payload={"read_request": binding},
        )
        self.assertEqual(status, 200, resumed)
        self.assertEqual(resumed, created)

        status, _headers, page = self.request(
            "POST",
            f"/api/resident-live/v2/sessions/{session_id}/evidence",
            payload={
                "read_request": binding,
                "after_sequence": 0,
                "limit": 2,
            },
        )
        self.assertEqual(status, 200, page)
        self.assertEqual(len(page["records"]), 2)
        self.assertTrue(all("audit_payload" not in row for row in page["records"]))

        evidence_id = page["records"][0]["evidence_id"]
        status, _headers, detail = self.request(
            "POST",
            f"/api/resident-live/v2/sessions/{session_id}/evidence/{evidence_id}",
            payload={"read_request": binding},
        )
        self.assertEqual(status, 200, detail)
        self.assertNotIn("audit_payload", detail["record"])

        status, _headers, receipt = self.request(
            "POST",
            f"/api/resident-live/v2/sessions/{session_id}/steps",
            payload={
                "request_id": "flow-step-1",
                "expected_world_step": 0,
                "read_request": binding,
            },
        )
        self.assertEqual(status, 200, receipt)
        self.assertEqual(receipt["applied_world_step"], 1)
        self.assertNotIn("intent", receipt)

    def test_missing_extra_wrong_grant_pack_and_source_fail_closed(self) -> None:
        before = self.service.resident_session_count()
        initial = self.service.initial_read_request()
        cases = []
        for field in ("view", "actor_scope", "authorization", "source", "approved_pack_refs"):
            changed = deepcopy(initial)
            changed.pop(field)
            cases.append((f"missing-{field}", changed, 422, "contract_violation"))
        extra = deepcopy(initial)
        extra["guessed_goal"] = "survive"
        cases.append(("extra-field", extra, 422, "contract_violation"))
        wrong_grant = deepcopy(initial)
        wrong_grant["authorization"]["authorization_id"] = "wrong"
        cases.append(("wrong-grant", wrong_grant, 422, "contract_violation"))
        wrong_pack = deepcopy(initial)
        wrong_pack["approved_pack_refs"][0]["content_sha256"] = "0" * 64
        cases.append(("wrong-pack", wrong_pack, 422, "contract_violation"))
        wrong_source = deepcopy(initial)
        wrong_source["source"]["state_hash"] = "0" * 64
        cases.append(("wrong-source", wrong_source, 422, "contract_violation"))

        for suffix, read_request, expected_status, expected_code in cases:
            with self.subTest(suffix=suffix):
                status, _headers, payload = self.request(
                    "POST",
                    "/api/resident-live/v2/sessions",
                    payload={
                        "request_id": f"negative-{suffix}",
                        "read_request": read_request,
                    },
                )
                self.assertEqual(status, expected_status, payload)
                self.assertEqual(payload["error"]["code"], expected_code)
        self.assertEqual(self.service.resident_session_count(), before)

        status, _headers, payload = self.request(
            "POST",
            "/api/resident-live/v2/sessions",
            payload={"request_id": "top-extra", "read_request": initial, "extra": True},
        )
        self.assertEqual(status, 400, payload)
        self.assertEqual(payload["error"]["code"], "invalid_resident_session_create")

    def test_step_rejects_actor_intent_and_stale_source(self) -> None:
        created = self.create_session("negative-step")
        session_id = created["session_id"]
        target = f"/api/resident-live/v2/sessions/{session_id}/steps"
        payload = {
            "request_id": "negative-step-1",
            "expected_world_step": 0,
            "read_request": deepcopy(created["read_request"]),
        }
        with_intent = deepcopy(payload)
        with_intent["intent"] = {"kind": "wait"}
        status, _headers, result = self.request("POST", target, payload=with_intent)
        self.assertEqual(status, 400, result)
        self.assertEqual(result["error"]["code"], "invalid_resident_step")

        status, _headers, receipt = self.request("POST", target, payload=payload)
        self.assertEqual(status, 200, receipt)
        status, _headers, stale = self.request(
            "POST",
            f"/api/resident-live/v2/sessions/{session_id}/resume",
            payload={"read_request": created["read_request"]},
        )
        self.assertEqual(status, 422, stale)
        self.assertEqual(stale["error"]["code"], "contract_violation")

    def test_method_matrix_and_duplicate_json_are_rejected(self) -> None:
        for method in ("GET", "HEAD", "PUT", "PATCH", "DELETE", "OPTIONS"):
            status, _headers, payload = self.request(
                method,
                "/api/resident-live/v2/sessions",
            )
            self.assertEqual(status, 405, method)
            if method != "HEAD":
                self.assertEqual(payload["error"]["code"], "method_not_allowed")

        duplicate = b'{"request_id":"one","request_id":"two","read_request":{}}'
        status, _headers, payload = self.request(
            "POST",
            "/api/resident-live/v2/sessions",
            raw_body=duplicate,
        )
        self.assertEqual(status, 400, payload)
        self.assertEqual(payload["error"]["code"], "invalid_json")

    def test_v2_step_does_not_change_frozen_v1_snapshot(self) -> None:
        status, _headers, before = self.request("GET", "/api/game/snapshot")
        self.assertEqual(status, 200)
        created = self.create_session("v1-regression")
        status, _headers, _receipt = self.request(
            "POST",
            f"/api/resident-live/v2/sessions/{created['session_id']}/steps",
            payload={
                "request_id": "v1-regression-step",
                "expected_world_step": 0,
                "read_request": created["read_request"],
            },
        )
        self.assertEqual(status, 200)
        status, _headers, after = self.request("GET", "/api/game/snapshot")
        self.assertEqual(status, 200)
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
