"""Bounded in-process live sessions for the executable mining-world reference.

The frozen ``/api/game`` projection remains owned by
:class:`service.EcosystemObserverService`.  This module adds a separate
session namespace: every session owns one single-writer engine, one
command-driven player intent adapter, one journal, and one re-entrant lock.
No wall-clock thread advances a world; one accepted step request advances
exactly one authoritative World Step.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass, field
import gzip
import math
import re
import secrets
import threading
import time
from typing import Any

from .canonical import canonical_json_bytes, deterministic_gzip, sha256_json, strict_json_loads
from .engine import EcosystemEngine
from .errors import (
    ContractViolation,
    LiveSessionCapacityError,
    LiveSessionConflict,
    LiveSessionInternalError,
    LiveSessionRateLimitError,
)
from .game_read import MAX_GAME_EVENT_LIMIT
from .live_mine_world import (
    LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
    advance_live_mine_world,
    create_live_mine_world_engine,
)
from .mine_world_fixture import (
    MINE_WORLD_FINAL_STEP,
    MINE_WORLD_FIXTURE_ID,
    create_mine_world_engine,
)
from .service import EcosystemObserverService


LIVE_SESSION_SCHEMA_VERSION = "mcsk-live-session-v1"
LIVE_STEP_SCHEMA_VERSION = "mcsk-live-step-v1"
LIVE_STEP_INTERVAL_MS = 2_000
LIVE_SESSION_PERSISTENCE_MODE = "process_memory"
DEFAULT_MAX_LIVE_SESSIONS = 64
DEFAULT_IDLE_TTL_SECONDS = 7_200.0
PUBLIC_MAX_LIVE_SESSIONS = 6
PUBLIC_IDLE_TTL_SECONDS = 600.0
PUBLIC_MIN_STEP_INTERVAL_SECONDS = 0.5
PUBLIC_MAX_SESSION_WORLD_STEPS = 180

_PUBLIC_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")


@dataclass(frozen=True)
class _StepReceipt:
    request_fingerprint: str
    compressed_response: bytes


@dataclass(frozen=True)
class _CreateReceipt:
    session_id: str
    compressed_response: bytes


@dataclass
class _LiveSession:
    session_id: str
    run_id: str
    create_request_id: str
    engine: EcosystemEngine
    last_access_at: float
    lifecycle_state: str = "ready"
    lock: threading.RLock = field(default_factory=threading.RLock)
    active_calls: int = 0
    last_step_at: float | None = None
    step_receipts: dict[str, _StepReceipt] = field(default_factory=dict)
    last_good_envelope: dict[str, Any] | None = None


def _require_public_id(value: Any, label: str) -> str:
    if not isinstance(value, str) or _PUBLIC_ID_PATTERN.fullmatch(value) is None:
        raise ContractViolation(f"{label} must be a safe non-empty identifier")
    return value


def _require_world_step(value: Any) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ContractViolation("expected_world_step must be a non-negative integer")
    return value


def _normalize_intent(value: Any) -> dict[str, str]:
    if not isinstance(value, Mapping):
        raise ContractViolation("live intent must be an object")
    supplied = dict(value)
    kind = supplied.get("kind")
    if kind == "wait" and set(supplied) == {"kind"}:
        return {"kind": "wait"}
    if kind == "move" and set(supplied) == {"kind", "to_scene_id"}:
        return {
            "kind": "move",
            "to_scene_id": _require_public_id(
                supplied["to_scene_id"],
                "intent.to_scene_id",
            ),
        }
    raise ContractViolation(
        "live intent must be exactly wait or move with to_scene_id"
    )


def _compress_response(value: Mapping[str, Any]) -> bytes:
    return deterministic_gzip(canonical_json_bytes(value))


def _decompress_response(value: bytes) -> dict[str, Any]:
    try:
        decoded = strict_json_loads(gzip.decompress(value))
    except Exception as exc:
        raise LiveSessionInternalError(
            "a cached live-session receipt could not be decoded"
        ) from exc
    if not isinstance(decoded, dict):  # pragma: no cover - encoder invariant
        raise LiveSessionInternalError("a cached live-session receipt is not an object")
    return decoded


class LiveMiningWorldService(EcosystemObserverService):
    """Frozen observer plus isolated, bounded live mining-world sessions."""

    def __init__(
        self,
        *,
        max_sessions: int = DEFAULT_MAX_LIVE_SESSIONS,
        idle_ttl_seconds: float = DEFAULT_IDLE_TTL_SECONDS,
        evict_lru_on_capacity: bool = False,
        min_step_interval_seconds: float = 0.0,
        max_session_world_steps: int | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if (
            not isinstance(max_sessions, int)
            or isinstance(max_sessions, bool)
            or max_sessions <= 0
        ):
            raise ContractViolation("max_sessions must be a positive integer")
        if (
            not isinstance(idle_ttl_seconds, (int, float))
            or isinstance(idle_ttl_seconds, bool)
            or not math.isfinite(float(idle_ttl_seconds))
            or float(idle_ttl_seconds) <= 0
        ):
            raise ContractViolation("idle_ttl_seconds must be a positive finite number")
        if not callable(clock):
            raise ContractViolation("clock must be callable")
        if not isinstance(evict_lru_on_capacity, bool):
            raise ContractViolation("evict_lru_on_capacity must be boolean")
        if (
            not isinstance(min_step_interval_seconds, (int, float))
            or isinstance(min_step_interval_seconds, bool)
            or not math.isfinite(float(min_step_interval_seconds))
            or float(min_step_interval_seconds) < 0
        ):
            raise ContractViolation(
                "min_step_interval_seconds must be a finite non-negative number"
            )
        if (
            max_session_world_steps is not None
            and (
                not isinstance(max_session_world_steps, int)
                or isinstance(max_session_world_steps, bool)
                or max_session_world_steps <= 0
            )
        ):
            raise ContractViolation(
                "max_session_world_steps must be None or a positive integer"
            )

        # Preserve the old frozen GET surface byte-for-byte.  Live sessions
        # never share this engine and cannot unlock its legacy control route.
        super().__init__(
            create_mine_world_engine(through_step=MINE_WORLD_FINAL_STEP),
            run_id=MINE_WORLD_FIXTURE_ID,
            allow_advance=False,
        )
        self._max_sessions = max_sessions
        self._idle_ttl_seconds = float(idle_ttl_seconds)
        self._evict_lru_on_capacity = evict_lru_on_capacity
        self._min_step_interval_seconds = float(min_step_interval_seconds)
        self._max_session_world_steps = max_session_world_steps
        self._clock = clock
        self._registry_lock = threading.RLock()
        self._sessions: dict[str, _LiveSession] = {}
        self._create_receipts: dict[str, _CreateReceipt] = {}

    def _now(self) -> float:
        value = self._clock()
        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(float(value))
        ):
            raise ContractViolation("live-session clock returned an invalid value")
        return float(value)

    def _evict_idle_locked(self, now: float) -> None:
        expired = [
            session_id
            for session_id, session in self._sessions.items()
            if session.active_calls == 0
            and now - session.last_access_at >= self._idle_ttl_seconds
        ]
        for session_id in sorted(expired):
            self._remove_session_locked(session_id)

    def _remove_session_locked(self, session_id: str) -> None:
        session = self._sessions.pop(session_id)
        self._create_receipts.pop(session.create_request_id, None)

    def _evict_lru_locked(self) -> bool:
        candidates = [
            session
            for session in self._sessions.values()
            if session.active_calls == 0
        ]
        if not candidates:
            return False
        victim = min(candidates, key=lambda item: (item.last_access_at, item.session_id))
        self._remove_session_locked(victim.session_id)
        return True

    @contextmanager
    def _locked_session(self, session_id: str) -> Iterator[_LiveSession]:
        selected_id = _require_public_id(session_id, "session_id")
        with self._registry_lock:
            now = self._now()
            self._evict_idle_locked(now)
            session = self._sessions.get(selected_id)
            if session is None:
                raise KeyError(selected_id)
            session.active_calls += 1
            session.last_access_at = now
        try:
            with session.lock:
                yield session
        finally:
            with self._registry_lock:
                session.active_calls -= 1
                session.last_access_at = self._now()

    @staticmethod
    def _observer(session: _LiveSession) -> EcosystemObserverService:
        return EcosystemObserverService(
            session.engine,
            run_id=session.run_id,
            allow_advance=False,
        )

    @staticmethod
    def _engine_commitment(engine: EcosystemEngine) -> tuple[int, int, str, str]:
        events = engine.journal.export()
        return (
            engine.current_tick,
            events[-1]["sequence"],
            engine.journal.digest(),
            sha256_json(engine.state),
        )

    @staticmethod
    def _available_intents(
        snapshot: Mapping[str, Any],
        *,
        lifecycle_state: str,
        player_action_eligible: bool,
    ) -> list[dict[str, str]]:
        if lifecycle_state != "ready":
            return []
        player = next(
            (
                actor
                for actor in snapshot["actors"]
                if actor["actor_id"] == LIVE_MINE_WORLD_PLAYER_ACTOR_ID
            ),
            None,
        )
        available: list[dict[str, str]] = [{"kind": "wait"}]
        if (
            player is None
            or not player["alive"]
            or not player_action_eligible
            or player["stage"] != "capable"
        ):
            return available
        scene = next(
            (
                item
                for item in snapshot["scenes"]
                if item["scene_id"] == player["current_scene_id"]
            ),
            None,
        )
        if scene is None:
            raise ContractViolation("live player current scene is unavailable")
        destinations = sorted(
            exit_row["to_scene_id"]
            for exit_row in scene["exits"]
            if exit_row["exit_kind"] == "movement"
        )
        pending = player["pending_move"]
        if pending is not None:
            destinations = [
                destination
                for destination in destinations
                if destination == pending["to_scene_id"]
            ]
        available.extend(
            {"kind": "move", "to_scene_id": destination}
            for destination in destinations
        )
        return available

    def _current_envelope(
        self,
        session: _LiveSession,
        *,
        remember: bool = True,
    ) -> dict[str, Any]:
        if session.lifecycle_state == "faulted":
            if session.last_good_envelope is None:
                raise ContractViolation("faulted session lacks a verified envelope")
            envelope = deepcopy(session.last_good_envelope)
            envelope["lifecycle_state"] = "faulted"
            envelope["available_intents"] = []
            return envelope

        state = session.engine.state
        player_state = state["actors"].get(LIVE_MINE_WORLD_PLAYER_ACTOR_ID)
        if player_state is None:
            raise ContractViolation("live player actor is unavailable")
        selected_scene_id = player_state.get("space_id") or player_state["location_id"]
        snapshot = self._observer(session).game_snapshot(
            scene_id=selected_scene_id,
            step=None,
        )
        player = next(
            actor
            for actor in snapshot["actors"]
            if actor["actor_id"] == LIVE_MINE_WORLD_PLAYER_ACTOR_ID
        )
        next_world_step = session.engine.current_tick + 1
        next_age = (
            player_state["initial_age_ticks"]
            + next_world_step
            - player_state["birth_tick"]
        )
        rules = session.engine.config["rules"]
        if (
            self._max_session_world_steps is not None
            and snapshot["as_of_world_step"] >= self._max_session_world_steps
        ):
            session.lifecycle_state = "ended"
        player_action_eligible = (
            player["alive"]
            and player_state["stress"] < rules["stress_death_threshold"]
            and next_age < rules["maximum_age_ticks"]
        )
        envelope = {
            "schema_version": LIVE_SESSION_SCHEMA_VERSION,
            "session_id": session.session_id,
            "run_id": session.run_id,
            "player_actor_id": LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
            "lifecycle_state": session.lifecycle_state,
            "persistence_mode": LIVE_SESSION_PERSISTENCE_MODE,
            "step_interval_ms": LIVE_STEP_INTERVAL_MS,
            "world_step": snapshot["as_of_world_step"],
            "head_sequence": snapshot["head_sequence"],
            "head_event_id": snapshot["head_event_id"],
            "state_hash": snapshot["state_hash"],
            "available_intents": self._available_intents(
                snapshot,
                lifecycle_state=session.lifecycle_state,
                player_action_eligible=player_action_eligible,
            ),
            "snapshot": snapshot,
        }
        if remember:
            session.last_good_envelope = deepcopy(envelope)
        return envelope

    def _mark_faulted(self, session: _LiveSession) -> None:
        session.lifecycle_state = "faulted"
        if session.last_good_envelope is not None:
            session.last_good_envelope["lifecycle_state"] = "faulted"
            session.last_good_envelope["available_intents"] = []

    def live_create_session(self, request_id: str) -> dict[str, Any]:
        selected_request_id = _require_public_id(request_id, "request_id")
        with self._registry_lock:
            now = self._now()
            self._evict_idle_locked(now)
            prior = self._create_receipts.get(selected_request_id)
            if prior is not None:
                session = self._sessions.get(prior.session_id)
                if session is None:  # pragma: no cover - registry invariant
                    raise ContractViolation("create receipt points to a missing session")
                session.last_access_at = now
                return _decompress_response(prior.compressed_response)
            if len(self._sessions) >= self._max_sessions:
                if not self._evict_lru_on_capacity or not self._evict_lru_locked():
                    raise LiveSessionCapacityError(
                        "live-session registry is at capacity; retry after an idle session expires"
                    )

            while True:
                session_id = f"live-{secrets.token_hex(16)}"
                if session_id not in self._sessions:
                    break
            session = _LiveSession(
                session_id=session_id,
                run_id=f"mcsk-live-mine:{session_id}",
                create_request_id=selected_request_id,
                engine=create_live_mine_world_engine(),
                last_access_at=now,
            )
            envelope = self._current_envelope(session)
            self._sessions[session_id] = session
            self._create_receipts[selected_request_id] = _CreateReceipt(
                session_id=session_id,
                compressed_response=_compress_response(envelope),
            )
            return deepcopy(envelope)

    def live_get_session(self, session_id: str) -> dict[str, Any]:
        with self._locked_session(session_id) as session:
            return deepcopy(self._current_envelope(session))

    def live_game_snapshot(
        self,
        session_id: str,
        scene_id: str | None = None,
        step: int | None = None,
    ) -> dict[str, Any]:
        with self._locked_session(session_id) as session:
            if session.lifecycle_state == "faulted":
                raise LiveSessionConflict(
                    "session_faulted",
                    "the live session is faulted and cannot expose an unverified ledger",
                )
            return self._observer(session).game_snapshot(scene_id=scene_id, step=step)

    def live_game_events(
        self,
        session_id: str,
        after_sequence: int = 0,
        limit: int = 100,
    ) -> dict[str, Any]:
        with self._locked_session(session_id) as session:
            if session.lifecycle_state == "faulted":
                raise LiveSessionConflict(
                    "session_faulted",
                    "the live session is faulted and cannot expose an unverified ledger",
                )
            return self._observer(session).game_events(
                after_sequence=after_sequence,
                limit=limit,
            )

    def live_step_session(
        self,
        session_id: str,
        *,
        request_id: str,
        expected_world_step: int,
        intent: Mapping[str, Any],
    ) -> dict[str, Any]:
        selected_request_id = _require_public_id(request_id, "request_id")
        selected_expected_step = _require_world_step(expected_world_step)
        normalized_intent = _normalize_intent(intent)
        request_fingerprint = sha256_json(
            {
                "request_id": selected_request_id,
                "expected_world_step": selected_expected_step,
                "intent": normalized_intent,
            }
        )

        with self._locked_session(session_id) as session:
            prior = session.step_receipts.get(selected_request_id)
            if prior is not None:
                if prior.request_fingerprint != request_fingerprint:
                    raise LiveSessionConflict(
                        "idempotency_conflict",
                        "request_id was already used with different step content",
                    )
                return _decompress_response(prior.compressed_response)
            if session.lifecycle_state == "faulted":
                raise LiveSessionConflict(
                    "session_faulted",
                    "the live session is faulted and cannot advance",
                )
            current_envelope = self._current_envelope(session)
            if session.lifecycle_state == "ended":
                raise LiveSessionConflict(
                    "session_ended",
                    "the live player cannot enter the next World Step; the session has ended",
                )
            current_world_step = current_envelope["world_step"]
            if selected_expected_step != current_world_step:
                raise LiveSessionConflict(
                    "world_step_conflict",
                    "expected_world_step does not match the authoritative session head",
                )
            requested_at = self._now()
            if (
                session.last_step_at is not None
                and requested_at - session.last_step_at
                < self._min_step_interval_seconds
            ):
                raise LiveSessionRateLimitError(
                    "live steps are rate limited; retry the same request after the session interval"
                )

            from_head_sequence = current_envelope["head_sequence"]
            before_commitment = self._engine_commitment(session.engine)
            try:
                advance_live_mine_world(session.engine, normalized_intent)
                next_envelope = self._current_envelope(session, remember=False)
                events_page = self._observer(session).game_events(
                    after_sequence=from_head_sequence,
                    limit=MAX_GAME_EVENT_LIMIT,
                )
                if (
                    next_envelope["world_step"] != selected_expected_step + 1
                    or events_page["run_id"] != session.run_id
                    or events_page["head_sequence"]
                    != next_envelope["head_sequence"]
                    or events_page["head_world_step"]
                    != next_envelope["world_step"]
                    or events_page["head_state_hash"] != next_envelope["state_hash"]
                ):
                    raise ContractViolation(
                        "live step projections disagree with the authoritative engine head"
                    )
                response = {
                    "schema_version": LIVE_STEP_SCHEMA_VERSION,
                    "session_id": session.session_id,
                    "run_id": session.run_id,
                    "request_id": selected_request_id,
                    "expected_world_step": selected_expected_step,
                    "applied_world_step": next_envelope["world_step"],
                    "normalized_intent": deepcopy(normalized_intent),
                    "from_head_sequence": from_head_sequence,
                    "to_head_sequence": next_envelope["head_sequence"],
                    "state_hash": next_envelope["state_hash"],
                    "events_page": events_page,
                    "session": next_envelope,
                }
                cached_response = deepcopy(response)
                compressed_response = _compress_response(cached_response)
                next_last_good_envelope = deepcopy(next_envelope)
                completed_at = self._now()
                session.step_receipts[selected_request_id] = _StepReceipt(
                    request_fingerprint=request_fingerprint,
                    compressed_response=compressed_response,
                )
                session.last_good_envelope = next_last_good_envelope
                session.last_step_at = completed_at
                outbound_response = deepcopy(response)
                return outbound_response
            except Exception as exc:
                try:
                    changed = self._engine_commitment(session.engine) != before_commitment
                except Exception:
                    changed = True
                if changed or not isinstance(exc, ContractViolation):
                    self._mark_faulted(session)
                    raise LiveSessionInternalError(
                        "the live session failed internally and is now faulted"
                    ) from exc
                raise


def create_live_mine_world_service() -> LiveMiningWorldService:
    """Return the zero-argument factory used by the live Railway reference UI."""

    return LiveMiningWorldService(
        max_sessions=PUBLIC_MAX_LIVE_SESSIONS,
        idle_ttl_seconds=PUBLIC_IDLE_TTL_SECONDS,
        evict_lru_on_capacity=True,
        min_step_interval_seconds=PUBLIC_MIN_STEP_INTERVAL_SECONDS,
        max_session_world_steps=PUBLIC_MAX_SESSION_WORLD_STEPS,
    )


__all__ = [
    "DEFAULT_IDLE_TTL_SECONDS",
    "DEFAULT_MAX_LIVE_SESSIONS",
    "LIVE_SESSION_PERSISTENCE_MODE",
    "LIVE_SESSION_SCHEMA_VERSION",
    "LIVE_STEP_INTERVAL_MS",
    "LIVE_STEP_SCHEMA_VERSION",
    "PUBLIC_IDLE_TTL_SECONDS",
    "PUBLIC_MAX_LIVE_SESSIONS",
    "PUBLIC_MAX_SESSION_WORLD_STEPS",
    "PUBLIC_MIN_STEP_INTERVAL_SECONDS",
    "LiveMiningWorldService",
    "create_live_mine_world_service",
]
