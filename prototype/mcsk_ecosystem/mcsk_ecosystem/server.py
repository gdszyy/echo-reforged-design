"""Small, dependency-free HTTP observer for the MCSK ecosystem.

The HTTP layer deliberately depends on a read-model service rather than an
engine.  Consequently every GET route is structurally unable to advance or
mutate a world.  The sole mutation-shaped operation is the explicitly named
``advance`` control command; the service remains responsible for advancing
through the normal engine path.
"""

from __future__ import annotations

import argparse
import importlib
import json
import logging
import mimetypes
import re
import threading
from collections.abc import Mapping, Sequence
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Protocol, runtime_checkable
from urllib.parse import parse_qsl, unquote, urlsplit

from .canonical import strict_json_loads
from .errors import (
    ContractViolation,
    LiveSessionCapacityError,
    LiveSessionConflict,
    LiveSessionInternalError,
    LiveSessionRateLimitError,
    PrivacyViolation,
)


LOGGER = logging.getLogger(__name__)
MAX_REQUEST_BODY = 4_096
MAX_QUERY_FIELDS = 20
MAX_ADVANCE_TICKS = 10_000
MAX_INTEGER = (1 << 63) - 1
ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
STATIC_FILES = frozenset({"index.html", "app.js", "styles.css"})
DEFAULT_OBSERVER_STATIC_DIR = (
    Path(__file__).resolve().parents[2]
    / "mcsk_game_ui"
    / "archive"
    / "observer_v1"
    / "static"
)


@runtime_checkable
class ObserverService(Protocol):
    """Read-model boundary consumed by :mod:`mcsk_ecosystem.server`.

    ``viewer_mode`` is either ``"audit"`` or ``"subject:<actor_id>"``.
    ``slice_view`` receives exactly one of ``tick`` and ``window``.  Compare
    operands use ``experiment_id``, ``seed``, and ``tick`` keys; unavailable
    selectors have a value of ``None``.
    """

    def game_snapshot(self, scene_id: str | None, step: int | None) -> Any: ...

    def game_events(self, after_sequence: int, limit: int) -> Any: ...

    def world_summary(self, tick: int | None) -> Any: ...

    def world_story(self, tick: int | None) -> Any: ...

    def people(self, tick: int | None) -> Any: ...

    def person_story(self, actor_id: str, tick: int | None) -> Any: ...

    def civilization_summary(self, tick: int | None) -> Any: ...

    def person_civilization(self, actor_id: str, tick: int | None) -> Any: ...

    def timeline(self, from_tick: int, to_tick: int) -> Any: ...

    def slice_view(self, tick: int | None, window: tuple[int, int] | None) -> Any: ...

    def event_detail(
        self,
        event_id: str,
        viewer_mode: str,
        *,
        knowledge_anchor_event_id: str | None = None,
    ) -> Any: ...

    def report_event_detail(
        self,
        run_id: str,
        event_id: str,
        viewer_mode: str,
        *,
        knowledge_anchor_event_id: str | None = None,
    ) -> Any: ...

    def compare(self, left: Mapping[str, Any], right: Mapping[str, Any]) -> Any: ...

    def control(self, action: str, value: int) -> Any: ...


@runtime_checkable
class LiveSessionService(Protocol):
    """Optional live-session surface implemented by the mining-world factory."""

    def live_create_session(self, request_id: str) -> Any: ...

    def live_get_session(self, session_id: str) -> Any: ...

    def live_game_snapshot(
        self,
        session_id: str,
        scene_id: str | None,
        step: int | None,
    ) -> Any: ...

    def live_game_events(
        self,
        session_id: str,
        after_sequence: int,
        limit: int,
    ) -> Any: ...

    def live_step_session(
        self,
        session_id: str,
        *,
        request_id: str,
        expected_world_step: int,
        intent: Mapping[str, Any],
    ) -> Any: ...


@runtime_checkable
class ResidentLiveV2Service(Protocol):
    """Optional source-bound resident session surface for game-read-v2."""

    def resident_create_session(
        self,
        *,
        request_id: str,
        read_request: Mapping[str, Any],
    ) -> Any: ...

    def resident_resume_session(
        self,
        session_id: str,
        *,
        read_request: Mapping[str, Any],
    ) -> Any: ...

    def resident_step_session(
        self,
        session_id: str,
        *,
        request_id: str,
        expected_world_step: int,
        read_request: Mapping[str, Any],
    ) -> Any: ...

    def resident_evidence_page(
        self,
        session_id: str,
        *,
        read_request: Mapping[str, Any],
        after_sequence: int,
        limit: int,
    ) -> Any: ...

    def resident_evidence_detail(
        self,
        session_id: str,
        *,
        read_request: Mapping[str, Any],
        evidence_id: str,
    ) -> Any: ...


AUDIT_VIEW = {
    "mode": "audit",
    "label": "世界事实 / 审计真值",
    "description": "该视图可包含主体当时并不知道的已结算世界事实。",
}


def _subject_view(actor_id: str) -> dict[str, str]:
    return {
        "mode": "subject",
        "subject_id": actor_id,
        "label": f"主体所知 / {actor_id}",
        "description": "仅显示该主体截至所选时点可获得的观察、信念和私人记忆。",
    }


class ObserverHTTPServer(ThreadingHTTPServer):
    """HTTP server carrying an injected service and immutable static root."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        service: ObserverService,
        static_dir: Path,
    ) -> None:
        self.service = service
        self.static_dir = static_dir.resolve(strict=True)
        self.service_lock = threading.RLock()
        super().__init__(server_address, ObserverRequestHandler)


class RequestFailure(Exception):
    def __init__(self, status: HTTPStatus, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


class ObserverRequestHandler(BaseHTTPRequestHandler):
    """Strict routes for the browser observer and its JSON API."""

    protocol_version = "HTTP/1.1"
    server_version = "MCSKObserver/1"
    sys_version = ""

    @property
    def application(self) -> ObserverHTTPServer:
        server = self.server
        if not isinstance(server, ObserverHTTPServer):  # pragma: no cover - construction invariant
            raise RuntimeError("observer handler requires ObserverHTTPServer")
        return server

    def log_message(self, format: str, *args: Any) -> None:
        LOGGER.info("%s - %s", self.client_address[0], format % args)

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler contract
        self._dispatch("GET")

    def do_HEAD(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler contract
        self._dispatch("HEAD")

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler contract
        self._dispatch("POST")

    def do_PUT(self) -> None:  # noqa: N802
        self._dispatch("PUT")

    def do_PATCH(self) -> None:  # noqa: N802
        self._dispatch("PATCH")

    def do_DELETE(self) -> None:  # noqa: N802
        self._dispatch("DELETE")

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._dispatch("OPTIONS")

    def _dispatch(self, method: str) -> None:
        try:
            path, query = self._parse_target()
            if path.startswith("/api/") or path == "/api":
                if method == "HEAD":
                    raise RequestFailure(HTTPStatus.METHOD_NOT_ALLOWED, "method_not_allowed", "HEAD is unavailable for API routes")
                self._handle_api(method, path, query)
            elif method in {"GET", "HEAD"}:
                self._handle_static(path, query, head_only=method == "HEAD")
            else:
                self._method_not_allowed()
        except RequestFailure as failure:
            self._send_error(failure.status, failure.code, failure.message)
        except PrivacyViolation:
            self._send_error(HTTPStatus.FORBIDDEN, "privacy_violation", "该主体无权查看请求的私人证据。")
        except LiveSessionConflict as exc:
            self._send_error(HTTPStatus.CONFLICT, exc.code, str(exc))
        except LiveSessionCapacityError as exc:
            self._send_error(HTTPStatus.SERVICE_UNAVAILABLE, exc.code, str(exc))
        except LiveSessionRateLimitError as exc:
            self._send_error(HTTPStatus.TOO_MANY_REQUESTS, exc.code, str(exc))
        except LiveSessionInternalError as exc:
            LOGGER.exception("live-session request failed inside its trusted boundary")
            self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, exc.code, str(exc))
        except KeyError:
            self._send_error(HTTPStatus.NOT_FOUND, "not_found", "请求的实体不存在。")
        except ContractViolation as exc:
            self._send_error(HTTPStatus.UNPROCESSABLE_ENTITY, "contract_violation", str(exc))
        except (TypeError, ValueError) as exc:
            self._send_error(HTTPStatus.BAD_REQUEST, "invalid_request", str(exc))
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:
            LOGGER.exception("unhandled observer request failure")
            self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, "internal_error", "观察服务未能完成请求。")

    def _parse_target(self) -> tuple[str, dict[str, str]]:
        try:
            target = urlsplit(self.path)
        except ValueError as exc:
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_target", "请求地址无效。") from exc
        if target.scheme or target.netloc or target.fragment:
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_target", "请求地址必须是本地绝对路径。")
        try:
            path = unquote(target.path, encoding="utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_encoding", "路径必须是有效 UTF-8。") from exc
        if not path.startswith("/") or "\x00" in path or "\\" in path:
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "unsafe_path", "路径不安全。")
        segments = path.split("/")
        if any(segment in {".", ".."} for segment in segments):
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "unsafe_path", "路径遍历被拒绝。")
        try:
            pairs = parse_qsl(
                target.query,
                keep_blank_values=True,
                strict_parsing=True,
                max_num_fields=MAX_QUERY_FIELDS,
                separator="&",
            )
        except ValueError as exc:
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_query", "查询参数无效。") from exc
        query: dict[str, str] = {}
        for key, value in pairs:
            if key in query:
                raise RequestFailure(HTTPStatus.BAD_REQUEST, "duplicate_parameter", f"查询参数 {key} 不可重复。")
            query[key] = value
        return path, query

    def _handle_api(self, method: str, path: str, query: dict[str, str]) -> None:
        if path == "/api/resident-live/v2/sessions":
            if method != "POST":
                self._method_not_allowed()
                return
            self._expect_query(query, set())
            payload = self._read_json_object("resident session create")
            if set(payload) != {"request_id", "read_request"}:
                raise RequestFailure(
                    HTTPStatus.BAD_REQUEST,
                    "invalid_resident_session_create",
                    "resident session create fields must be exactly request_id and read_request",
                )
            request_id = self._identifier(payload["request_id"], "request_id")
            read_request = payload["read_request"]
            if not isinstance(read_request, dict):
                raise RequestFailure(
                    HTTPStatus.BAD_REQUEST,
                    "invalid_resident_read_request",
                    "read_request must be a JSON object",
                )
            self._send_json(
                HTTPStatus.CREATED,
                self._invoke(
                    "resident_create_session",
                    request_id=request_id,
                    read_request=read_request,
                ),
            )
            return

        segments = path.strip("/").split("/")
        if len(segments) >= 4 and segments[:4] == [
            "api",
            "resident-live",
            "v2",
            "sessions",
        ]:
            if len(segments) not in {6, 7}:
                raise RequestFailure(
                    HTTPStatus.NOT_FOUND,
                    "route_not_found",
                    "resident game API route does not exist",
                )
            if method != "POST":
                self._method_not_allowed()
                return
            self._expect_query(query, set())
            session_id = self._identifier(segments[4], "session_id")
            operation = segments[5]
            payload = self._read_json_object(f"resident session {operation}")
            if operation == "resume" and len(segments) == 6:
                if set(payload) != {"read_request"}:
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_resident_resume",
                        "resident resume fields must be exactly read_request",
                    )
                read_request = payload["read_request"]
                if not isinstance(read_request, dict):
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_resident_read_request",
                        "read_request must be a JSON object",
                    )
                self._send_json(
                    HTTPStatus.OK,
                    self._invoke(
                        "resident_resume_session",
                        session_id,
                        read_request=read_request,
                    ),
                )
                return
            if operation == "steps" and len(segments) == 6:
                if set(payload) != {
                    "request_id",
                    "expected_world_step",
                    "read_request",
                }:
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_resident_step",
                        "resident step fields must be exactly request_id, expected_world_step, and read_request",
                    )
                request_id = self._identifier(payload["request_id"], "request_id")
                expected_world_step = self._json_non_negative_integer(
                    payload["expected_world_step"],
                    "expected_world_step",
                )
                read_request = payload["read_request"]
                if not isinstance(read_request, dict):
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_resident_read_request",
                        "read_request must be a JSON object",
                    )
                self._send_json(
                    HTTPStatus.OK,
                    self._invoke(
                        "resident_step_session",
                        session_id,
                        request_id=request_id,
                        expected_world_step=expected_world_step,
                        read_request=read_request,
                    ),
                )
                return
            if operation == "evidence" and len(segments) == 6:
                if set(payload) != {"read_request", "after_sequence", "limit"}:
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_resident_evidence_page",
                        "resident evidence page fields must be exactly read_request, after_sequence, and limit",
                    )
                read_request = payload["read_request"]
                if not isinstance(read_request, dict):
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_resident_read_request",
                        "read_request must be a JSON object",
                    )
                after_sequence = self._json_non_negative_integer(
                    payload["after_sequence"],
                    "after_sequence",
                )
                limit = self._json_non_negative_integer(payload["limit"], "limit")
                self._send_json(
                    HTTPStatus.OK,
                    self._invoke(
                        "resident_evidence_page",
                        session_id,
                        read_request=read_request,
                        after_sequence=after_sequence,
                        limit=limit,
                    ),
                )
                return
            if operation == "evidence" and len(segments) == 7:
                if set(payload) != {"read_request"}:
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_resident_evidence_detail",
                        "resident evidence detail fields must be exactly read_request",
                    )
                read_request = payload["read_request"]
                if not isinstance(read_request, dict):
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_resident_read_request",
                        "read_request must be a JSON object",
                    )
                evidence_id = self._identifier(segments[6], "evidence_id")
                self._send_json(
                    HTTPStatus.OK,
                    self._invoke(
                        "resident_evidence_detail",
                        session_id,
                        read_request=read_request,
                        evidence_id=evidence_id,
                    ),
                )
                return
            raise RequestFailure(
                HTTPStatus.NOT_FOUND,
                "route_not_found",
                "resident game API route does not exist",
            )

        if path == "/api/live/sessions":
            if method != "POST":
                self._method_not_allowed()
                return
            self._expect_query(query, set())
            payload = self._read_json_object("live session create")
            if set(payload) != {"request_id"}:
                raise RequestFailure(
                    HTTPStatus.BAD_REQUEST,
                    "invalid_live_session_create",
                    "live session create 字段必须严格为 request_id。",
                )
            request_id = self._identifier(payload["request_id"], "request_id")
            self._send_json(
                HTTPStatus.CREATED,
                self._invoke("live_create_session", request_id),
            )
            return

        segments = path.strip("/").split("/")
        if len(segments) >= 3 and segments[:3] == ["api", "live", "sessions"]:
            if len(segments) == 4:
                if method != "GET":
                    self._method_not_allowed()
                    return
                self._expect_query(query, set())
                session_id = self._identifier(segments[3], "session_id")
                self._send_json(
                    HTTPStatus.OK,
                    self._invoke("live_get_session", session_id),
                )
                return
            if len(segments) == 5 and segments[4] == "snapshot":
                if method != "GET":
                    self._method_not_allowed()
                    return
                self._expect_query(query, {"scene_id", "step"})
                session_id = self._identifier(segments[3], "session_id")
                scene_id = (
                    self._identifier(query["scene_id"], "scene_id")
                    if "scene_id" in query
                    else None
                )
                step = self._optional_integer(query, "step")
                self._send_json(
                    HTTPStatus.OK,
                    self._invoke(
                        "live_game_snapshot",
                        session_id,
                        scene_id,
                        step,
                    ),
                )
                return
            if len(segments) == 5 and segments[4] == "events":
                if method != "GET":
                    self._method_not_allowed()
                    return
                self._expect_query(query, {"after_sequence", "limit"})
                session_id = self._identifier(segments[3], "session_id")
                after_sequence = (
                    self._required_integer(query, "after_sequence")
                    if "after_sequence" in query
                    else 0
                )
                limit = (
                    self._required_integer(query, "limit")
                    if "limit" in query
                    else 100
                )
                self._send_json(
                    HTTPStatus.OK,
                    self._invoke(
                        "live_game_events",
                        session_id,
                        after_sequence,
                        limit,
                    ),
                )
                return
            if len(segments) == 5 and segments[4] == "steps":
                if method != "POST":
                    self._method_not_allowed()
                    return
                self._expect_query(query, set())
                session_id = self._identifier(segments[3], "session_id")
                payload = self._read_json_object("live session step")
                if set(payload) != {
                    "request_id",
                    "expected_world_step",
                    "intent",
                }:
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_live_step",
                        "live step 字段必须严格为 request_id、expected_world_step 和 intent。",
                    )
                request_id = self._identifier(payload["request_id"], "request_id")
                expected_world_step = self._json_non_negative_integer(
                    payload["expected_world_step"],
                    "expected_world_step",
                )
                intent = payload["intent"]
                if not isinstance(intent, dict):
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_live_intent",
                        "intent 必须是 JSON 对象。",
                    )
                if intent.get("kind") == "wait" and set(intent) == {"kind"}:
                    normalized_intent: dict[str, Any] = {"kind": "wait"}
                elif intent.get("kind") == "move" and set(intent) == {
                    "kind",
                    "to_scene_id",
                }:
                    normalized_intent = {
                        "kind": "move",
                        "to_scene_id": self._identifier(
                            intent["to_scene_id"],
                            "intent.to_scene_id",
                        ),
                    }
                else:
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_live_intent",
                        "intent 必须严格为 wait 或带 to_scene_id 的 move。",
                    )
                self._send_json(
                    HTTPStatus.OK,
                    self._invoke(
                        "live_step_session",
                        session_id,
                        request_id=request_id,
                        expected_world_step=expected_world_step,
                        intent=normalized_intent,
                    ),
                )
                return
            raise RequestFailure(
                HTTPStatus.NOT_FOUND,
                "route_not_found",
                "API 路由不存在。",
            )

        if path in {"/api/game/snapshot", "/api/game/events"} and method != "GET":
            self._method_not_allowed()
            return
        if method == "POST":
            if path != "/api/control":
                raise RequestFailure(HTTPStatus.NOT_FOUND, "route_not_found", "API 路由不存在。")
            self._expect_query(query, set())
            self._handle_control()
            return
        if method != "GET":
            self._method_not_allowed()
            return

        if path == "/api/game/snapshot":
            self._expect_query(query, {"scene_id", "step"})
            scene_id = (
                self._identifier(query["scene_id"], "scene_id")
                if "scene_id" in query
                else None
            )
            step = self._optional_integer(query, "step")
            self._send_json(
                HTTPStatus.OK,
                self._invoke("game_snapshot", scene_id, step),
            )
            return
        if path == "/api/game/events":
            self._expect_query(query, {"after_sequence", "limit"})
            after_sequence = (
                self._required_integer(query, "after_sequence")
                if "after_sequence" in query
                else 0
            )
            limit = (
                self._required_integer(query, "limit")
                if "limit" in query
                else 100
            )
            self._send_json(
                HTTPStatus.OK,
                self._invoke("game_events", after_sequence, limit),
            )
            return
        if path == "/api/health":
            self._expect_query(query, set())
            self._send_json(HTTPStatus.OK, {"status": "ok", "service": "mcsk-observer"})
            return
        if path == "/api/world":
            self._expect_query(query, {"tick"})
            tick = self._optional_integer(query, "tick")
            self._send_view(self._invoke("world_summary", tick), AUDIT_VIEW)
            return
        if path == "/api/world/story":
            self._expect_query(query, {"tick"})
            tick = self._optional_integer(query, "tick")
            self._send_view(self._invoke("world_story", tick), AUDIT_VIEW)
            return
        if path == "/api/people":
            self._expect_query(query, {"tick"})
            tick = self._optional_integer(query, "tick")
            self._send_view(self._invoke("people", tick), AUDIT_VIEW)
            return
        if path == "/api/civilization":
            self._expect_query(query, {"tick"})
            tick = self._optional_integer(query, "tick")
            self._send_view(self._invoke("civilization_summary", tick), AUDIT_VIEW)
            return

        segments = path.strip("/").split("/")
        if len(segments) == 4 and segments[:2] == ["api", "people"] and segments[3] == "story":
            self._expect_query(query, {"tick"})
            actor_id = self._identifier(segments[2], "actor_id")
            tick = self._optional_integer(query, "tick")
            self._send_view(self._invoke("person_story", actor_id, tick), _subject_view(actor_id))
            return
        if len(segments) == 4 and segments[:2] == ["api", "people"] and segments[3] == "civilization":
            self._expect_query(query, {"tick"})
            actor_id = self._identifier(segments[2], "actor_id")
            tick = self._optional_integer(query, "tick")
            self._send_view(self._invoke("person_civilization", actor_id, tick), _subject_view(actor_id))
            return
        if path == "/api/timeline":
            self._expect_query(query, {"from", "to"})
            from_tick = self._required_integer(query, "from")
            to_tick = self._required_integer(query, "to")
            if to_tick < from_tick:
                raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_range", "to 必须大于或等于 from。")
            self._send_view(self._invoke("timeline", from_tick, to_tick), AUDIT_VIEW)
            return
        if path == "/api/slice":
            self._expect_query(query, {"tick", "from", "to"})
            has_tick = "tick" in query
            has_window = "from" in query or "to" in query
            if has_tick == has_window:
                raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_slice", "必须且只能提供 tick 或 from/to 时间窗。")
            if has_tick:
                tick = self._required_integer(query, "tick")
                window = None
            else:
                if "from" not in query or "to" not in query:
                    raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_slice", "时间窗需要同时提供 from 和 to。")
                tick = None
                from_tick = self._required_integer(query, "from")
                to_tick = self._required_integer(query, "to")
                if to_tick < from_tick:
                    raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_range", "to 必须大于或等于 from。")
                window = (from_tick, to_tick)
            self._send_view(self._invoke("slice_view", tick, window), AUDIT_VIEW)
            return
        if len(segments) == 3 and segments[:2] == ["api", "events"]:
            self._expect_query(
                query,
                {"viewer_mode", "subject_id", "knowledge_anchor_event_id"},
            )
            event_id = self._identifier(segments[2], "event_id")
            viewer_mode = query.get("viewer_mode")
            knowledge_anchor_event_id = None
            if viewer_mode == "audit":
                if "subject_id" in query or "knowledge_anchor_event_id" in query:
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_viewer",
                        "审计视图不得携带 subject_id 或 knowledge_anchor_event_id。",
                    )
                service_mode = "audit"
                view = AUDIT_VIEW
            elif viewer_mode == "subject":
                if "subject_id" not in query:
                    raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_viewer", "主体视图需要 subject_id。")
                subject_id = self._identifier(query["subject_id"], "subject_id")
                service_mode = f"subject:{subject_id}"
                view = _subject_view(subject_id)
                if "knowledge_anchor_event_id" in query:
                    knowledge_anchor_event_id = self._identifier(
                        query["knowledge_anchor_event_id"],
                        "knowledge_anchor_event_id",
                    )
            else:
                raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_viewer", "viewer_mode 必须是 audit 或 subject。")
            invoke_options = (
                {"knowledge_anchor_event_id": knowledge_anchor_event_id}
                if knowledge_anchor_event_id is not None
                else {}
            )
            self._send_view(
                self._invoke("event_detail", event_id, service_mode, **invoke_options),
                view,
            )
            return
        if (
            len(segments) == 5
            and segments[:2] == ["api", "runs"]
            and segments[3] == "events"
        ):
            self._expect_query(
                query,
                {"viewer_mode", "subject_id", "knowledge_anchor_event_id"},
            )
            run_id = self._identifier(segments[2], "run_id")
            event_id = self._identifier(segments[4], "event_id")
            viewer_mode = query.get("viewer_mode")
            knowledge_anchor_event_id = None
            if viewer_mode == "audit":
                if "subject_id" in query or "knowledge_anchor_event_id" in query:
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_viewer",
                        "audit report evidence must not include subject_id or "
                        "knowledge_anchor_event_id",
                    )
                service_mode = "audit"
                view = AUDIT_VIEW
            elif viewer_mode == "subject":
                if "subject_id" not in query:
                    raise RequestFailure(
                        HTTPStatus.BAD_REQUEST,
                        "invalid_viewer",
                        "subject report evidence requires subject_id",
                    )
                subject_id = self._identifier(query["subject_id"], "subject_id")
                service_mode = f"subject:{subject_id}"
                view = _subject_view(subject_id)
                if "knowledge_anchor_event_id" in query:
                    knowledge_anchor_event_id = self._identifier(
                        query["knowledge_anchor_event_id"],
                        "knowledge_anchor_event_id",
                    )
            else:
                raise RequestFailure(
                    HTTPStatus.BAD_REQUEST,
                    "invalid_viewer",
                    "viewer_mode must be audit or subject",
                )
            invoke_options = (
                {"knowledge_anchor_event_id": knowledge_anchor_event_id}
                if knowledge_anchor_event_id is not None
                else {}
            )
            self._send_view(
                self._invoke(
                    "report_event_detail",
                    run_id,
                    event_id,
                    service_mode,
                    **invoke_options,
                ),
                view,
            )
            return
        if path == "/api/compare":
            allowed = {
                "left_run",
                "left_seed",
                "left_tick",
                "right_run",
                "right_seed",
                "right_tick",
            }
            self._expect_query(query, allowed)
            left = self._comparison_operand(query, "left")
            right = self._comparison_operand(query, "right")
            self._send_view(self._invoke("compare", left, right), AUDIT_VIEW)
            return
        raise RequestFailure(HTTPStatus.NOT_FOUND, "route_not_found", "API 路由不存在。")

    def _handle_control(self) -> None:
        payload = self._read_json_object(
            "control",
            non_object_error=(
                "invalid_control",
                "control 字段必须严格为 action 和 value。",
            ),
        )
        if set(payload) != {"action", "value"}:
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_control", "control 字段必须严格为 action 和 value。")
        if payload["action"] != "advance":
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "read_only_control", "仅允许 advance；播放、暂停、倍速和 seek 属于客户端只读控制。")
        value = payload["value"]
        if not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= MAX_ADVANCE_TICKS:
            raise RequestFailure(
                HTTPStatus.BAD_REQUEST,
                "invalid_advance",
                f"advance value 必须是 1 到 {MAX_ADVANCE_TICKS} 的整数。",
            )
        result = self._invoke("control", "advance", value)
        self._send_view(result, AUDIT_VIEW)

    def _read_json_object(
        self,
        label: str,
        *,
        non_object_error: tuple[str, str] | None = None,
    ) -> dict[str, Any]:
        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            raise RequestFailure(
                HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                "content_type",
                f"{label} 只接受 application/json。",
            )
        if self.headers.get("Transfer-Encoding"):
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "transfer_encoding", "不接受分块请求体。")
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            raise RequestFailure(HTTPStatus.LENGTH_REQUIRED, "length_required", "缺少 Content-Length。")
        try:
            length = int(raw_length)
        except ValueError as exc:
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_length", "Content-Length 无效。") from exc
        if length <= 0 or length > MAX_REQUEST_BODY:
            raise RequestFailure(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "body_size", "请求体大小无效。")
        try:
            payload = strict_json_loads(self.rfile.read(length))
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_json", "请求体不是严格 JSON。") from exc
        if not isinstance(payload, dict):
            code, message = non_object_error or (
                "invalid_json",
                "请求体必须是 JSON 对象。",
            )
            raise RequestFailure(
                HTTPStatus.BAD_REQUEST,
                code,
                message,
            )
        return payload

    def _handle_static(self, path: str, query: dict[str, str], *, head_only: bool) -> None:
        self._expect_query(query, set())
        name = "index.html" if path in {"/", "/index.html"} else path.removeprefix("/")
        if name not in STATIC_FILES or "/" in name:
            raise RequestFailure(HTTPStatus.NOT_FOUND, "not_found", "静态资源不存在。")
        candidate = (self.application.static_dir / name).resolve(strict=False)
        if candidate.parent != self.application.static_dir or not candidate.is_file():
            raise RequestFailure(HTTPStatus.NOT_FOUND, "not_found", "静态资源不存在。")
        content_type, _ = mimetypes.guess_type(candidate.name)
        body = candidate.read_bytes()
        self.send_response(HTTPStatus.OK)
        self._security_headers(is_api=False)
        self.send_header("Content-Type", f"{content_type or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def _method_not_allowed(self) -> None:
        raise RequestFailure(HTTPStatus.METHOD_NOT_ALLOWED, "method_not_allowed", "该 HTTP 方法不可用。")

    def _invoke(self, method_name: str, *args: Any, **kwargs: Any) -> Any:
        method = getattr(self.application.service, method_name, None)
        if method is None or not callable(method):
            raise RuntimeError(f"observer service does not implement {method_name}")
        with self.application.service_lock:
            return method(*args, **kwargs)

    def _comparison_operand(self, query: Mapping[str, str], side: str) -> dict[str, Any]:
        run_key = f"{side}_run"
        seed_key = f"{side}_seed"
        tick_key = f"{side}_tick"
        if not any(key in query for key in (run_key, seed_key, tick_key)):
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "missing_comparison", f"{side} 至少需要一个 run、seed 或 tick 选择器。")
        run = None
        if run_key in query:
            run = self._identifier(query[run_key], run_key)
        return {
            "experiment_id": run,
            "seed": self._optional_integer(query, seed_key),
            "tick": self._optional_integer(query, tick_key),
        }

    @staticmethod
    def _expect_query(query: Mapping[str, str], allowed: set[str]) -> None:
        unknown = set(query).difference(allowed)
        if unknown:
            names = ", ".join(sorted(unknown))
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "unknown_parameter", f"未知查询参数：{names}。")

    def _required_integer(self, query: Mapping[str, str], name: str) -> int:
        if name not in query:
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "missing_parameter", f"缺少查询参数 {name}。")
        value = query[name]
        if not value or not value.isascii() or not value.isdecimal():
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_integer", f"{name} 必须是非负整数。")
        number = int(value)
        if number > MAX_INTEGER:
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_integer", f"{name} 超出允许范围。")
        return number

    def _optional_integer(self, query: Mapping[str, str], name: str) -> int | None:
        return self._required_integer(query, name) if name in query else None

    @staticmethod
    def _json_non_negative_integer(value: Any, name: str) -> int:
        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
            or value > MAX_INTEGER
        ):
            raise RequestFailure(
                HTTPStatus.BAD_REQUEST,
                "invalid_integer",
                f"{name} 必须是允许范围内的非负整数。",
            )
        return value

    @staticmethod
    def _identifier(value: Any, name: str) -> str:
        if not isinstance(value, str) or not ID_PATTERN.fullmatch(value):
            raise RequestFailure(HTTPStatus.BAD_REQUEST, "invalid_identifier", f"{name} 格式无效。")
        return value

    def _send_view(self, data: Any, view: Mapping[str, str]) -> None:
        self._send_json(HTTPStatus.OK, {"view": dict(view), "data": data})

    def _send_json(self, status: HTTPStatus, value: Any) -> None:
        try:
            body = json.dumps(
                value,
                ensure_ascii=False,
                allow_nan=False,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise RuntimeError("observer service returned a non-JSON value") from exc
        self.send_response(status)
        self._security_headers(is_api=True)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: HTTPStatus, code: str, message: str) -> None:
        try:
            self._send_json(status, {"error": {"code": code, "message": message}, "status": int(status)})
        except (BrokenPipeError, ConnectionResetError):
            return

    def _security_headers(self, *, is_api: bool) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; "
            "form-action 'self'; img-src 'self' data:; connect-src 'self'; "
            "script-src 'self'; style-src 'self'",
        )
        if is_api:
            self.send_header("Vary", "Accept")


def create_server(
    service: ObserverService,
    *,
    host: str = "127.0.0.1",
    port: int = 0,
    static_dir: str | Path | None = None,
) -> ObserverHTTPServer:
    """Create, but do not start, an observer server with an injected service."""

    if not isinstance(host, str) or not host:
        raise ValueError("host must be a non-empty string")
    if not isinstance(port, int) or isinstance(port, bool) or not 0 <= port <= 65_535:
        raise ValueError("port must be between 0 and 65535")
    # The observer is a separate UI project.  Keep this source-layout default
    # only as a compatibility adapter; production callers should inject their
    # static root explicitly.
    root = Path(static_dir) if static_dir is not None else DEFAULT_OBSERVER_STATIC_DIR
    if not root.is_dir():
        raise FileNotFoundError(f"static directory does not exist: {root}")
    return ObserverHTTPServer((host, port), service, root)


def serve(
    service: ObserverService,
    *,
    host: str = "127.0.0.1",
    port: int = 8000,
    static_dir: str | Path | None = None,
) -> None:
    """Run the local observer until interrupted."""

    server = create_server(service, host=host, port=port, static_dir=static_dir)
    address, assigned_port = server.server_address[:2]
    LOGGER.warning("MCSK observer listening on http://%s:%s", address, assigned_port)
    try:
        server.serve_forever()
    finally:
        server.server_close()


def _load_service(specification: str) -> ObserverService:
    if specification.count(":") != 1:
        raise ValueError("factory must use module:callable syntax")
    module_name, attribute_name = specification.split(":", 1)
    if not module_name or not attribute_name:
        raise ValueError("factory must use module:callable syntax")
    factory = getattr(importlib.import_module(module_name), attribute_name)
    if not callable(factory):
        raise TypeError("service factory is not callable")
    return factory()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the local MCSK observer with an injected service factory.")
    parser.add_argument("--factory", required=True, help="zero-argument service factory in module:callable form")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--static-dir")
    arguments = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    serve(
        _load_service(arguments.factory),
        host=arguments.host,
        port=arguments.port,
        static_dir=arguments.static_dir,
    )
    return 0


if __name__ == "__main__":  # pragma: no cover - exercised by the launch command
    raise SystemExit(main())
