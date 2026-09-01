"""Bounded, source-bound live sessions for the eight-resident reference UI.

This adapter composes, but does not modify, either the frozen config-v10
resident engine or the integrated config-v13 parent engine, plus the frozen
read-v1 live service.  Each v2 session is bound to one
local reference grant and one exact M8 pack set.  Only ``resident_step_session``
advances the authoritative engine, exactly one ordinary autonomous World Step.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass, field
import secrets
import threading
import time
from typing import Any

from .canonical import sha256_json
from .engine import EcosystemEngine
from .errors import (
    ContractViolation,
    LiveSessionCapacityError,
    LiveSessionConflict,
    LiveSessionInternalError,
)
from .game_read_v2 import (
    GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION,
    GAME_READ_V2_REQUEST_SCHEMA_VERSION,
    project_game_read_v2_evidence_detail,
    project_game_read_v2_evidence_page,
    project_game_read_v2_snapshot,
    source_for,
    validate_game_read_v2_execution_seed_binding,
)
from .live_session import LiveMiningWorldService
from .resident_body import CALIBRATION_MODE, HOLDOUT_MODE
from .resident_joint_fixture import (
    OBSERVATION_WINDOW_TICKS,
    PACK_KINDS,
    ResidentJointFixture,
    create_resident_joint_fixture,
    create_resident_parent_joint_fixture,
)


RESIDENT_GAME_SESSION_SCHEMA_VERSION = "mcsk-resident-game-session-v1"
RESIDENT_GAME_STEP_SCHEMA_VERSION = "mcsk-resident-game-step-v1"
RESIDENT_GAME_PERSISTENCE_MODE = "process_memory"
RESIDENT_GAME_STEP_INTERVAL_MS = 2_000
RESIDENT_GAME_MAX_SESSIONS = 8
RESIDENT_GAME_IDLE_TTL_SECONDS = 1_800.0
RESIDENT_GAME_GRANT_SOURCE = "local-reference-factory-no-production-identity"
RESIDENT_GAME_LINEAGES = frozenset({"legacy-v10", "parent-v13"})

_ALLOWED_BINDINGS = frozenset(
    {
        ("public", "public"),
        ("self", "p003"),
        ("audit", "all"),
    }
)


@dataclass(frozen=True)
class _CreateReceipt:
    request_fingerprint: str
    session_id: str
    response: dict[str, Any]


@dataclass(frozen=True)
class _StepReceipt:
    request_fingerprint: str
    response: dict[str, Any]


@dataclass
class _ResidentSession:
    session_id: str
    run_id: str
    create_request_id: str
    engine: EcosystemEngine
    integration_contract: dict[str, Any]
    read_request: dict[str, Any]
    last_access_at: float
    lifecycle_state: str = "ready"
    lock: threading.RLock = field(default_factory=threading.RLock)
    active_calls: int = 0
    last_step_at: float | None = None
    step_receipts: dict[str, _StepReceipt] = field(default_factory=dict)
    last_good_envelope: dict[str, Any] | None = None


def _identifier(value: Any, label: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or len(value) > 128
    ):
        raise ContractViolation(f"{label} must be a safe non-empty identifier")
    return value


def _world_step(value: Any) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ContractViolation("expected_world_step must be a non-negative integer")
    return value


def _engine_parts(
    engine: EcosystemEngine,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    return engine.config, engine.journal.export(), engine.state


def _engine_source(engine: EcosystemEngine) -> dict[str, Any]:
    config, events, state = _engine_parts(engine)
    return source_for(config=config, events=events, state=state)


def _engine_commitment(engine: EcosystemEngine) -> tuple[int, int, str, str]:
    events = engine.journal.export()
    return (
        engine.current_tick,
        events[-1]["sequence"],
        engine.journal.digest(),
        sha256_json(engine.state),
    )


class ResidentGameService(LiveMiningWorldService):
    """Frozen read-v1 service plus an isolated game-read-v2 session registry."""

    def __init__(
        self,
        *,
        view: str,
        actor_scope: str,
        mode: str = CALIBRATION_MODE,
        lineage: str = "legacy-v10",
        max_sessions: int = RESIDENT_GAME_MAX_SESSIONS,
        idle_ttl_seconds: float = RESIDENT_GAME_IDLE_TTL_SECONDS,
        clock: Any = time.monotonic,
    ) -> None:
        if (view, actor_scope) not in _ALLOWED_BINDINGS:
            raise ContractViolation(
                "resident reference factory view and actor scope are not authorized"
            )
        if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
            raise ContractViolation("resident reference factory mode is unknown")
        if lineage not in RESIDENT_GAME_LINEAGES:
            raise ContractViolation("resident reference lineage is unknown")
        if (
            not isinstance(max_sessions, int)
            or isinstance(max_sessions, bool)
            or max_sessions <= 0
            or max_sessions > RESIDENT_GAME_MAX_SESSIONS
        ):
            raise ContractViolation("resident max_sessions is outside the M8 pack")
        if (
            not isinstance(idle_ttl_seconds, (int, float))
            or isinstance(idle_ttl_seconds, bool)
            or float(idle_ttl_seconds) <= 0
            or float(idle_ttl_seconds) > RESIDENT_GAME_IDLE_TTL_SECONDS
        ):
            raise ContractViolation("resident idle TTL is outside the M8 pack")
        if not callable(clock):
            raise ContractViolation("resident session clock must be callable")

        # Preserve the old read-v1 and /api/live behavior through inheritance.
        super().__init__()
        self._resident_view = view
        self._resident_actor_scope = actor_scope
        self._resident_mode = mode
        self._resident_lineage = lineage
        self._resident_fixture_factory = (
            create_resident_parent_joint_fixture
            if lineage == "parent-v13"
            else create_resident_joint_fixture
        )
        self._resident_authorization = {
            "schema_version": GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION,
            "authorization_id": (
                f"m8-local-{view}-{actor_scope}-reference"
                if lineage == "legacy-v10"
                else f"m8-parent-v13-{view}-{actor_scope}-reference"
            ),
            "view": view,
            "actor_scope": actor_scope,
            "grant_source": RESIDENT_GAME_GRANT_SOURCE,
        }
        template = self._resident_fixture_factory(mode=mode)
        validate_game_read_v2_execution_seed_binding(
            config=template.engine.config,
            integration_contract=template.integration_contract,
        )
        self._resident_template_contract = deepcopy(template.integration_contract)
        self._resident_template_fixture_id = template.fixture_id
        self._resident_template_config = deepcopy(template.engine.config)
        self._resident_template_events = template.engine.journal.export()
        self._resident_initial_request = self._read_request_for(template.engine)
        self._resident_max_sessions = max_sessions
        self._resident_idle_ttl_seconds = float(idle_ttl_seconds)
        self._resident_clock = clock
        self._resident_registry_lock = threading.RLock()
        self._resident_sessions: dict[str, _ResidentSession] = {}
        self._resident_create_receipts: dict[str, _CreateReceipt] = {}

    def _now(self) -> float:
        value = self._resident_clock()
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ContractViolation("resident session clock returned an invalid value")
        return float(value)

    def _read_request_for(self, engine: EcosystemEngine) -> dict[str, Any]:
        refs = self._resident_template_contract["execution"]["pack_refs"]
        return {
            "schema_version": GAME_READ_V2_REQUEST_SCHEMA_VERSION,
            "view": self._resident_view,
            "actor_scope": self._resident_actor_scope,
            "authorization": deepcopy(self._resident_authorization),
            "source": _engine_source(engine),
            "approved_pack_refs": [deepcopy(refs[kind]) for kind in PACK_KINDS],
        }

    def initial_read_request(self) -> dict[str, Any]:
        """Return the non-secret, exact bootstrap request for this local factory."""

        return deepcopy(self._resident_initial_request)

    def resident_session_count(self) -> int:
        with self._resident_registry_lock:
            self._evict_resident_idle_locked(self._now())
            return len(self._resident_sessions)

    def _evict_resident_idle_locked(self, now: float) -> None:
        expired = [
            session_id
            for session_id, session in self._resident_sessions.items()
            if session.active_calls == 0
            and now - session.last_access_at >= self._resident_idle_ttl_seconds
        ]
        for session_id in sorted(expired):
            session = self._resident_sessions.pop(session_id)
            self._resident_create_receipts.pop(session.create_request_id, None)

    @contextmanager
    def _locked_resident_session(
        self, session_id: str
    ) -> Iterator[_ResidentSession]:
        selected_id = _identifier(session_id, "session_id")
        with self._resident_registry_lock:
            now = self._now()
            self._evict_resident_idle_locked(now)
            session = self._resident_sessions.get(selected_id)
            if session is None:
                raise KeyError(selected_id)
            session.active_calls += 1
            session.last_access_at = now
        try:
            with session.lock:
                yield session
        finally:
            with self._resident_registry_lock:
                session.active_calls -= 1
                session.last_access_at = self._now()

    @staticmethod
    def _require_exact_request(
        supplied: Mapping[str, Any], expected: Mapping[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(supplied, Mapping):
            raise ContractViolation("read_request must be an object")
        selected = deepcopy(dict(supplied))
        if selected != expected:
            raise ContractViolation(
                "read_request does not match the session view/scope/grant/source/pack binding"
            )
        return selected

    @staticmethod
    def _project_snapshot(
        *,
        run_id: str,
        engine: EcosystemEngine,
        read_request: Mapping[str, Any],
        integration_contract: Mapping[str, Any],
    ) -> dict[str, Any]:
        config, events, state = _engine_parts(engine)
        return project_game_read_v2_snapshot(
            run_id=run_id,
            config=config,
            events=events,
            state=state,
            request=read_request,
            integration_contract=integration_contract,
        )

    def _current_envelope(
        self,
        session: _ResidentSession,
        *,
        remember: bool = True,
    ) -> dict[str, Any]:
        snapshot = self._project_snapshot(
            run_id=session.run_id,
            engine=session.engine,
            read_request=session.read_request,
            integration_contract=session.integration_contract,
        )
        if snapshot["source"] != session.read_request["source"]:
            raise ContractViolation("resident snapshot source differs from session binding")
        if session.engine.current_tick >= OBSERVATION_WINDOW_TICKS:
            session.lifecycle_state = "ended"
        envelope = {
            "schema_version": RESIDENT_GAME_SESSION_SCHEMA_VERSION,
            "session_id": session.session_id,
            "run_id": session.run_id,
            "lifecycle_state": session.lifecycle_state,
            "persistence_mode": RESIDENT_GAME_PERSISTENCE_MODE,
            "step_interval_ms": RESIDENT_GAME_STEP_INTERVAL_MS,
            "max_world_steps": OBSERVATION_WINDOW_TICKS,
            "world_step": session.engine.current_tick,
            "head_sequence": snapshot["source"]["head_sequence"],
            "state_hash": snapshot["source"]["state_hash"],
            "source": deepcopy(snapshot["source"]),
            "read_request": deepcopy(session.read_request),
            "snapshot": snapshot,
        }
        if remember:
            session.last_good_envelope = deepcopy(envelope)
        return envelope

    def resident_create_session(
        self,
        *,
        request_id: str,
        read_request: Mapping[str, Any],
    ) -> dict[str, Any]:
        selected_request_id = _identifier(request_id, "request_id")
        selected_request = self._require_exact_request(
            read_request,
            self._resident_initial_request,
        )
        fingerprint = sha256_json(
            {"request_id": selected_request_id, "read_request": selected_request}
        )
        with self._resident_registry_lock:
            now = self._now()
            self._evict_resident_idle_locked(now)
            prior = self._resident_create_receipts.get(selected_request_id)
            if prior is not None:
                if prior.request_fingerprint != fingerprint:
                    raise LiveSessionConflict(
                        "resident_idempotency_conflict",
                        "resident create request_id was reused with different content",
                    )
                return deepcopy(prior.response)
            if len(self._resident_sessions) >= self._resident_max_sessions:
                raise LiveSessionCapacityError(
                    "resident live-session registry is at the M8 capacity"
                )

            fixture = ResidentJointFixture(
                fixture_id=self._resident_template_fixture_id,
                mode=self._resident_mode,
                engine=EcosystemEngine.from_events(
                    self._resident_template_config,
                    self._resident_template_events,
                ),
                integration_contract=deepcopy(self._resident_template_contract),
            )
            # The browser bootstrap is a commitment, not a request to choose a
            # nearby fixture. Replay from the immutable template bytes and
            # exact source comparison close the factory on drift.
            if fixture.integration_contract != self._resident_template_contract:
                raise ContractViolation("resident integration contract drifted")
            if _engine_source(fixture.engine) != selected_request["source"]:
                raise ContractViolation("resident fixture source drifted")
            while True:
                session_id = f"resident-{secrets.token_hex(16)}"
                if session_id not in self._resident_sessions:
                    break
            session = _ResidentSession(
                session_id=session_id,
                run_id=f"{fixture.fixture_id}:{session_id}",
                create_request_id=selected_request_id,
                engine=fixture.engine,
                integration_contract=deepcopy(fixture.integration_contract),
                read_request=deepcopy(selected_request),
                last_access_at=now,
            )
            envelope = self._current_envelope(session)
            self._resident_sessions[session_id] = session
            self._resident_create_receipts[selected_request_id] = _CreateReceipt(
                request_fingerprint=fingerprint,
                session_id=session_id,
                response=deepcopy(envelope),
            )
            return deepcopy(envelope)

    def resident_resume_session(
        self,
        session_id: str,
        *,
        read_request: Mapping[str, Any],
    ) -> dict[str, Any]:
        with self._locked_resident_session(session_id) as session:
            self._require_exact_request(read_request, session.read_request)
            if session.lifecycle_state == "faulted":
                return self.resident_faulted_session(session.session_id)
            return deepcopy(self._current_envelope(session))

    def resident_faulted_session(self, session_id: str) -> dict[str, Any]:
        selected_id = _identifier(session_id, "session_id")
        with self._resident_registry_lock:
            session = self._resident_sessions.get(selected_id)
            if session is None:
                raise KeyError(selected_id)
            if session.lifecycle_state != "faulted" or session.last_good_envelope is None:
                raise LiveSessionConflict(
                    "resident_session_not_faulted",
                    "resident session does not have a faulted last-good envelope",
                )
            envelope = deepcopy(session.last_good_envelope)
            envelope["lifecycle_state"] = "faulted"
            return envelope

    def resident_step_session(
        self,
        session_id: str,
        *,
        request_id: str,
        expected_world_step: int,
        read_request: Mapping[str, Any],
    ) -> dict[str, Any]:
        selected_request_id = _identifier(request_id, "request_id")
        selected_step = _world_step(expected_world_step)
        fingerprint = sha256_json(
            {
                "request_id": selected_request_id,
                "expected_world_step": selected_step,
                "read_request": deepcopy(dict(read_request)),
            }
        )
        with self._locked_resident_session(session_id) as session:
            prior = session.step_receipts.get(selected_request_id)
            if prior is not None:
                if prior.request_fingerprint != fingerprint:
                    raise LiveSessionConflict(
                        "resident_idempotency_conflict",
                        "resident step request_id was reused with different content",
                    )
                return deepcopy(prior.response)
            self._require_exact_request(read_request, session.read_request)
            if session.lifecycle_state == "faulted":
                raise LiveSessionConflict(
                    "resident_session_faulted",
                    "resident session is faulted and cannot advance",
                )
            if session.lifecycle_state == "ended":
                raise LiveSessionConflict(
                    "resident_session_ended",
                    "resident session reached the registered 20-step stop",
                )
            if selected_step != session.engine.current_tick:
                raise LiveSessionConflict(
                    "resident_world_step_conflict",
                    "expected_world_step does not match the resident session head",
                )
            now = self._now()
            if (
                session.last_step_at is not None
                and (now - session.last_step_at) * 1_000
                < RESIDENT_GAME_STEP_INTERVAL_MS
            ):
                raise LiveSessionConflict(
                    "resident_step_rate_limited",
                    "resident session cannot advance faster than the M8 step interval",
                )

            from_source = deepcopy(session.read_request["source"])
            before = _engine_commitment(session.engine)
            try:
                session.engine.advance(1)
                next_request = deepcopy(session.read_request)
                next_request["source"] = _engine_source(session.engine)
                session.read_request = next_request
                next_envelope = self._current_envelope(session, remember=False)
                response = {
                    "schema_version": RESIDENT_GAME_STEP_SCHEMA_VERSION,
                    "session_id": session.session_id,
                    "run_id": session.run_id,
                    "request_id": selected_request_id,
                    "expected_world_step": selected_step,
                    "applied_world_step": next_envelope["world_step"],
                    "from_source": from_source,
                    "to_source": deepcopy(next_envelope["source"]),
                    "session": next_envelope,
                }
                session.step_receipts[selected_request_id] = _StepReceipt(
                    request_fingerprint=fingerprint,
                    response=deepcopy(response),
                )
                session.last_step_at = self._now()
                session.last_good_envelope = deepcopy(next_envelope)
                return deepcopy(response)
            except Exception as exc:
                try:
                    changed = _engine_commitment(session.engine) != before
                except Exception:
                    changed = True
                if changed:
                    session.lifecycle_state = "faulted"
                    raise LiveSessionInternalError(
                        "resident step failed after world mutation; session is faulted"
                    ) from exc
                raise

    def resident_evidence_page(
        self,
        session_id: str,
        *,
        read_request: Mapping[str, Any],
        after_sequence: int,
        limit: int,
    ) -> dict[str, Any]:
        with self._locked_resident_session(session_id) as session:
            selected = self._require_exact_request(
                read_request, session.read_request
            )
            if session.lifecycle_state == "faulted":
                raise LiveSessionConflict(
                    "resident_session_faulted",
                    "faulted resident session cannot expose an unverified ledger",
                )
            config, events, state = _engine_parts(session.engine)
            return project_game_read_v2_evidence_page(
                run_id=session.run_id,
                config=config,
                events=events,
                state=state,
                request=selected,
                integration_contract=session.integration_contract,
                after_sequence=after_sequence,
                limit=limit,
            )

    def resident_evidence_detail(
        self,
        session_id: str,
        *,
        read_request: Mapping[str, Any],
        evidence_id: str,
    ) -> dict[str, Any]:
        with self._locked_resident_session(session_id) as session:
            selected = self._require_exact_request(
                read_request, session.read_request
            )
            if session.lifecycle_state == "faulted":
                raise LiveSessionConflict(
                    "resident_session_faulted",
                    "faulted resident session cannot expose an unverified ledger",
                )
            config, events, state = _engine_parts(session.engine)
            return project_game_read_v2_evidence_detail(
                run_id=session.run_id,
                config=config,
                events=events,
                state=state,
                request=selected,
                integration_contract=session.integration_contract,
                evidence_id=evidence_id,
            )


def create_resident_public_service() -> ResidentGameService:
    return ResidentGameService(
        view="public", actor_scope="public", lineage="parent-v13"
    )


def create_resident_self_p003_service() -> ResidentGameService:
    return ResidentGameService(
        view="self", actor_scope="p003", lineage="parent-v13"
    )


def create_resident_audit_service() -> ResidentGameService:
    return ResidentGameService(view="audit", actor_scope="all", lineage="parent-v13")


__all__ = [
    "RESIDENT_GAME_IDLE_TTL_SECONDS",
    "RESIDENT_GAME_LINEAGES",
    "RESIDENT_GAME_MAX_SESSIONS",
    "RESIDENT_GAME_PERSISTENCE_MODE",
    "RESIDENT_GAME_SESSION_SCHEMA_VERSION",
    "RESIDENT_GAME_STEP_INTERVAL_MS",
    "RESIDENT_GAME_STEP_SCHEMA_VERSION",
    "ResidentGameService",
    "create_resident_audit_service",
    "create_resident_public_service",
    "create_resident_self_p003_service",
]
