"""Live, single-player intent seam for the deterministic mining world.

The frozen :mod:`mine_world_fixture` remains a four-step replay fixture.  This
module builds a fresh config with a policy-bound driver that overrides exactly
one stable player actor for one World Step at a time.  Every other actor keeps
using the ordinary core candidate and selection pipeline.

Only a server-authoritative ``wait`` or adjacent location ``move`` can be
armed.  Session IDs and request IDs intentionally never enter candidate
semantics, so equal seeds and equal normalized player-intent sequences produce
byte-equivalent journals.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

from .canonical import sha256_json
from .engine import EcosystemEngine
from .errors import ContractViolation
from .intent import IntentDirective, copy_validated_directive
from .mine_world_fixture import build_mine_world_config
from .model import (
    WORLD_STEP_CONFIG_SCHEMA_VERSION,
    WORLD_STEP_RUNTIME_MODE,
    validate_config,
)


LIVE_MINE_WORLD_PLAYER_ACTOR_ID = "p003"
LIVE_MINE_WORLD_DRIVER_ID = "mcsk-live-mine-player-intent-v1"
LIVE_MINE_WORLD_POLICY_SCHEMA_VERSION = "mcsk-live-player-intent-policy-v1"
LIVE_MINE_WORLD_POLICY_DESCRIPTOR = {
    "schema_version": LIVE_MINE_WORLD_POLICY_SCHEMA_VERSION,
    "player_actor_id": LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
    "intent_kinds": ["move", "wait"],
    "move_target_source": "authoritative-adjacent-location-neighbor",
    "portal_movement_enabled": False,
    "session_absence_handling": "normalize-to-wait-before-authoritative-step",
}
LIVE_MINE_WORLD_POLICY_SHA256 = sha256_json(LIVE_MINE_WORLD_POLICY_DESCRIPTOR)

_WAIT_INTENT_FIELDS = {"kind"}
_MOVE_INTENT_FIELDS = {"kind", "to_scene_id"}


def _candidate(
    *,
    signature: str,
    primitive: str,
    operation_intent: str,
    local_change: str,
    expected_observable: str,
) -> dict[str, Any]:
    return {
        "signature": signature,
        "primitives": [primitive],
        "operation_intent": operation_intent,
        "local_change": local_change,
        "expected_observable": expected_observable,
        "target_actor_id": LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
    }


def _require_live_engine(engine: Any) -> EcosystemEngine:
    if not isinstance(engine, EcosystemEngine):
        raise ContractViolation("live mine intent requires an EcosystemEngine")
    if (
        engine.config.get("schema_version") != WORLD_STEP_CONFIG_SCHEMA_VERSION
        or engine.config.get("runtime_mode") != WORLD_STEP_RUNTIME_MODE
    ):
        raise ContractViolation(
            "live mine intent requires config-v3 world_step_v1"
        )
    metadata = engine.config.get("game_read")
    if (
        not isinstance(metadata, Mapping)
        or metadata.get("scripted_intent_driver_id")
        != LIVE_MINE_WORLD_DRIVER_ID
        or metadata.get("intent_script_sha256")
        != LIVE_MINE_WORLD_POLICY_SHA256
    ):
        raise ContractViolation("engine is not bound to the live mine policy")
    driver = engine.intent_driver
    if (
        not isinstance(driver, LivePlayerIntentDriver)
        or driver.player_actor_id != LIVE_MINE_WORLD_PLAYER_ACTOR_ID
    ):
        raise ContractViolation("engine lacks its live mine player intent driver")
    return engine


def _require_player_eligible_next_step(engine: EcosystemEngine) -> Mapping[str, Any]:
    state = engine.reducer.state
    if state is None:
        raise ContractViolation("live mine engine has no authoritative state")
    actor = state.get("actors", {}).get(LIVE_MINE_WORLD_PLAYER_ACTOR_ID)
    if not isinstance(actor, Mapping) or not actor.get("alive"):
        raise ContractViolation("live mine player actor is not alive")

    # World Step lifecycle runs before the eligible set freezes.  Reject a
    # command that cannot reach player preparation rather than arming a driver
    # that would remain unused after a partially written step.
    rules = engine.config["rules"]
    next_world_step = engine.current_tick + 1
    next_age = (
        actor["initial_age_ticks"]
        + next_world_step
        - actor["birth_tick"]
    )
    if (
        actor["stress"] >= rules["stress_death_threshold"]
        or next_age >= rules["maximum_age_ticks"]
    ):
        raise ContractViolation(
            "live mine player actor is not eligible for the next World Step"
        )
    return actor


class LivePlayerIntentDriver:
    """One-shot policy-bound override for the stable mining-world player."""

    driver_id = LIVE_MINE_WORLD_DRIVER_ID
    script_sha256 = LIVE_MINE_WORLD_POLICY_SHA256

    def __init__(self) -> None:
        self._armed_world_step: int | None = None
        self._armed_directive: IntentDirective | None = None

    @property
    def player_actor_id(self) -> str:
        return LIVE_MINE_WORLD_PLAYER_ACTOR_ID

    @property
    def is_armed(self) -> bool:
        return self._armed_directive is not None

    @property
    def armed_world_step(self) -> int | None:
        return self._armed_world_step

    def arm(self, *, world_step: int, directive: IntentDirective) -> None:
        """Arm exactly one validated directive for exactly one future step."""

        if (
            not isinstance(world_step, int)
            or isinstance(world_step, bool)
            or world_step <= 0
        ):
            raise ContractViolation("armed live world step must be a positive integer")
        if self.is_armed:
            raise ContractViolation("live player intent driver is already armed")
        detached = copy_validated_directive(directive)
        if detached is None:
            raise ContractViolation("live player directive must not be null")
        if (
            detached.candidate["target_actor_id"]
            != LIVE_MINE_WORLD_PLAYER_ACTOR_ID
            or detached.spec.get("target_actor_id")
            != LIVE_MINE_WORLD_PLAYER_ACTOR_ID
        ):
            raise ContractViolation("live directive must target the stable player actor")
        expected_prefix = (
            f"live:t{world_step}:{LIVE_MINE_WORLD_PLAYER_ACTOR_ID}:"
        )
        if not detached.candidate["signature"].startswith(expected_prefix):
            raise ContractViolation("live directive signature is bound to another step")
        operation = detached.spec.get("operation")
        if operation == "remain":
            if set(detached.spec) != {"operation", "target_actor_id"}:
                raise ContractViolation("live wait directive fields are not exact")
        elif operation == "move":
            if set(detached.spec) != {
                "operation",
                "from_location_id",
                "to_location_id",
                "target_actor_id",
            }:
                raise ContractViolation("live move directive fields are not exact")
        else:
            raise ContractViolation("live directive operation must be remain or move")
        self._armed_world_step = world_step
        self._armed_directive = detached

    def clear(self) -> None:
        """Discard any unused directive without touching simulator state."""

        self._armed_world_step = None
        self._armed_directive = None

    def intent_for(
        self,
        *,
        actor_id: str,
        public_world_projection: Mapping[str, Any],
    ) -> IntentDirective | None:
        if actor_id != LIVE_MINE_WORLD_PLAYER_ACTOR_ID:
            return None
        world_step = public_world_projection.get("tick")
        if not isinstance(world_step, int) or isinstance(world_step, bool):
            raise ContractViolation(
                "live player driver requires an integer public world tick"
            )
        if self._armed_directive is None or self._armed_world_step is None:
            raise ContractViolation("live player intent driver is not armed")
        if world_step != self._armed_world_step:
            raise ContractViolation("live player intent is armed for another World Step")
        directive = copy_validated_directive(self._armed_directive)
        self.clear()
        if directive is None:  # Defensive; the armed value was already non-null.
            raise ContractViolation("armed live player directive disappeared")
        return directive


def create_live_mine_world_intent_driver() -> LivePlayerIntentDriver:
    """Return an empty one-shot driver bound to the live policy descriptor."""

    return LivePlayerIntentDriver()


def build_live_mine_world_config() -> dict[str, Any]:
    """Return a fresh seven-scene mine config bound to the live policy."""

    config = build_mine_world_config()
    config["game_read"]["scripted_intent_driver_id"] = LIVE_MINE_WORLD_DRIVER_ID
    config["game_read"]["intent_script_sha256"] = LIVE_MINE_WORLD_POLICY_SHA256
    validate_config(config)
    return config


def create_live_mine_world_engine() -> EcosystemEngine:
    """Create an unadvanced, session-local live mining-world engine."""

    return EcosystemEngine.create(
        build_live_mine_world_config(),
        intent_driver=create_live_mine_world_intent_driver(),
    )


def build_live_player_intent_directive(
    engine: EcosystemEngine,
    intent: Mapping[str, Any],
) -> IntentDirective:
    """Validate one exact player intent and build its authoritative directive.

    This function performs every user-controlled structural and movement check
    before ``engine.advance`` writes the next time event.  The engine still
    binds and rechecks its physical movement result inside the normal World
    Step pipeline.
    """

    live_engine = _require_live_engine(engine)
    actor = _require_player_eligible_next_step(live_engine)
    if not isinstance(intent, Mapping):
        raise ContractViolation("live player intent must be an object")
    supplied = deepcopy(dict(intent))
    kind = supplied.get("kind")
    next_world_step = live_engine.current_tick + 1

    if kind == "wait":
        if set(supplied) != _WAIT_INTENT_FIELDS:
            raise ContractViolation("wait intent fields must be exact")
        return copy_validated_directive(
            IntentDirective(
                candidate=_candidate(
                    signature=(
                        f"live:t{next_world_step}:"
                        f"{LIVE_MINE_WORLD_PLAYER_ACTOR_ID}:wait"
                    ),
                    primitive="remain_at_location",
                    operation_intent="player-wait",
                    local_change="maintain-current-position",
                    expected_observable="player-remained-at-current-scene",
                ),
                spec={
                    "operation": "remain",
                    "target_actor_id": LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
                },
            )
        )  # type: ignore[return-value]

    if kind != "move":
        raise ContractViolation("live player intent kind must be wait or move")
    if set(supplied) != _MOVE_INTENT_FIELDS:
        raise ContractViolation("move intent fields must be exact")
    target = supplied["to_scene_id"]
    if (
        not isinstance(target, str)
        or not target
        or target != target.strip()
    ):
        raise ContractViolation("move to_scene_id is invalid")
    if actor.get("stage") != "capable":
        raise ContractViolation("live player body cannot perform movement")
    if actor.get("space_id") is not None:
        raise ContractViolation("live player portal movement is not enabled")

    state = live_engine.reducer.state
    assert state is not None
    current = actor.get("location_id")
    location = state.get("locations", {}).get(current)
    if not isinstance(current, str) or not isinstance(location, Mapping):
        raise ContractViolation("live player current location is invalid")
    neighbors = location.get("neighbors")
    if not isinstance(neighbors, list) or target not in neighbors:
        raise ContractViolation("move target is not an adjacent movement exit")
    if target not in state["locations"]:
        raise ContractViolation("move target is not a location scene")

    pending = actor.get("pending_move")
    if pending is not None:
        if not isinstance(pending, Mapping):
            raise ContractViolation("live player pending movement is invalid")
        if (
            pending.get("from_scene_id") != current
            or pending.get("to_scene_id") != target
        ):
            raise ContractViolation(
                "pending movement can continue only toward its existing target"
            )

    directive = IntentDirective(
        candidate=_candidate(
            signature=(
                f"live:t{next_world_step}:"
                f"{LIVE_MINE_WORLD_PLAYER_ACTOR_ID}:move-to-{target}"
            ),
            primitive="move_body_between_adjacent_locations",
            operation_intent="player-move-to-adjacent-location",
            local_change="advance-body-along-adjacent-edge",
            expected_observable="player-movement-progress-or-arrival",
        ),
        spec={
            "operation": "move",
            "from_location_id": current,
            "to_location_id": target,
            "target_actor_id": LIVE_MINE_WORLD_PLAYER_ACTOR_ID,
        },
    )
    validated = copy_validated_directive(directive)
    if validated is None:  # Defensive; the constructed directive is non-null.
        raise ContractViolation("constructed live player directive is null")
    return validated


def arm_live_player_intent(
    engine: EcosystemEngine,
    intent: Mapping[str, Any],
) -> IntentDirective:
    """Preflight and arm the engine's one-shot player directive."""

    live_engine = _require_live_engine(engine)
    driver = live_engine.intent_driver
    assert isinstance(driver, LivePlayerIntentDriver)
    directive = build_live_player_intent_directive(live_engine, intent)
    driver.arm(
        world_step=live_engine.current_tick + 1,
        directive=directive,
    )
    return directive


def advance_live_mine_world(
    engine: EcosystemEngine,
    intent: Mapping[str, Any],
) -> dict[str, Any]:
    """Advance exactly one authoritative World Step with one player intent."""

    live_engine = _require_live_engine(engine)
    driver = live_engine.intent_driver
    assert isinstance(driver, LivePlayerIntentDriver)
    try:
        arm_live_player_intent(live_engine, intent)
        return live_engine.advance(1)
    finally:
        # The driver consumes a successful directive itself.  Clearing here
        # also prevents an unused value leaking into a later service request.
        driver.clear()


__all__ = [
    "LIVE_MINE_WORLD_DRIVER_ID",
    "LIVE_MINE_WORLD_PLAYER_ACTOR_ID",
    "LIVE_MINE_WORLD_POLICY_DESCRIPTOR",
    "LIVE_MINE_WORLD_POLICY_SCHEMA_VERSION",
    "LIVE_MINE_WORLD_POLICY_SHA256",
    "LivePlayerIntentDriver",
    "advance_live_mine_world",
    "arm_live_player_intent",
    "build_live_mine_world_config",
    "build_live_player_intent_directive",
    "create_live_mine_world_engine",
    "create_live_mine_world_intent_driver",
]
