"""Deterministic full mining-world fixture for the game read projection.

This fixture keeps the executable seven-scene, eight-resident and twelve-
object baseline from :func:`model.default_world_step_config`.  Its scripted
chain is deliberately modest: two residents physically move from Stone
Hollow to Slate Mine, the on-site resident emits targeted threshold-bell
signals addressed to those visitors, and each visitor emits a later
acknowledgement after receiving that signal.  Movement and bell emission in
the same World Step are concurrent prepared actions, not an observed-arrival
causal claim.  No role, permission, ownership, room entry or institutional
meaning is inferred from those public facts.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

from .canonical import sha256_json
from .engine import EcosystemEngine
from .errors import ContractViolation
from .intent import IntentDirective
from .model import default_world_step_config, validate_config


MINE_WORLD_FIXTURE_ID = "mcsk-mine-world-v1"
MINE_WORLD_DRIVER_ID = "mcsk-mine-world-scripted-intent-v1"
MINE_WORLD_FINAL_STEP = 4
MINE_WORLD_ACTOR_IDS = tuple(f"p{index:03d}" for index in range(8))
MINE_WORLD_LOCATION_IDS = (
    "settlement",
    "field",
    "mine",
    "river",
    "outpost",
)
MINE_WORLD_SPACE_IDS = (
    "space:cedar-house",
    "space:mine-chamber",
)
MINE_WORLD_SCENE_IDS = MINE_WORLD_LOCATION_IDS + MINE_WORLD_SPACE_IDS
MINE_WORLD_OBJECT_IDS = (
    "object:travelling-bag",
    "object:carved-keepsake",
    "object:cedar-door",
    "object:cedar-key",
    "object:cedar-chest",
    "object:stored-lantern",
    "object:entry-record",
    "object:response-record",
    "object:keepsake-response-record",
    "object:mine-gate",
    "object:mine-warning-mark",
    "object:mine-bell",
)

MINE_WORLD_SCENE_ROWS = (
    *(
        {"scene_id": scene_id, "scene_type": "persistent"}
        for scene_id in MINE_WORLD_LOCATION_IDS
    ),
    *(
        {"scene_id": scene_id, "scene_type": "persistent"}
        for scene_id in MINE_WORLD_SPACE_IDS
    ),
)

MINE_WORLD_EXPRESSION_PRESENTATIONS = (
    {
        "physical_form": "three-short-stone-taps",
        "speech_act": "request",
        "display_text": "Food is needed here.",
        "emoji": "🪨",
        "emotion_hint": "urgent",
    },
    {
        "physical_form": "ring-threshold-bell",
        "speech_act": "warning",
        "display_text": (
            "The mine bell rings: wait by the red warning post before entering."
        ),
        "emoji": "🔔",
        "emotion_hint": "alert",
    },
    {
        "physical_form": "spoken-threshold-acknowledgement",
        "speech_act": "answer",
        "display_text": (
            "I heard the warning. I will wait outside the mine gate."
        ),
        "emoji": "✋",
        "emotion_hint": "careful",
    },
)

_MINE_WORLD_SCENE_TEMPLATE = deepcopy(MINE_WORLD_SCENE_ROWS)
_MINE_WORLD_EXPRESSION_TEMPLATE = deepcopy(
    MINE_WORLD_EXPRESSION_PRESENTATIONS
)


def _candidate(
    *,
    signature: str,
    primitive: str,
    operation_intent: str,
    local_change: str,
    expected_observable: str,
    target_actor_id: str,
) -> dict[str, Any]:
    return {
        "signature": signature,
        "primitives": [primitive],
        "operation_intent": operation_intent,
        "local_change": local_change,
        "expected_observable": expected_observable,
        "target_actor_id": target_actor_id,
    }


def _remain(actor_id: str, world_step: int) -> dict[str, Any]:
    return {
        "world_step": world_step,
        "actor_id": actor_id,
        "candidate": _candidate(
            signature=f"mine:t{world_step}:{actor_id}:remain",
            primitive="remain_at_location",
            operation_intent="remain-and-observe-mining-world",
            local_change="maintain-current-position",
            expected_observable="actor-remained-at-current-scene",
            target_actor_id=actor_id,
        ),
        "spec": {
            "operation": "remain",
            "target_actor_id": actor_id,
        },
    }


def _move_to_mine(actor_id: str, world_step: int) -> dict[str, Any]:
    return {
        "world_step": world_step,
        "actor_id": actor_id,
        "candidate": _candidate(
            signature=f"mine:t{world_step}:{actor_id}:move-settlement-mine",
            primitive="move_body_between_adjacent_locations",
            operation_intent="walk-from-stone-hollow-to-slate-mine",
            local_change="move-body-along-settlement-mine-edge",
            expected_observable="resident-arrived-at-slate-mine",
            target_actor_id=actor_id,
        ),
        "spec": {
            "operation": "move",
            "from_location_id": "settlement",
            "to_location_id": "mine",
            "target_actor_id": actor_id,
        },
    }


def _ring_bell_for(
    target_actor_id: str,
    world_step: int,
) -> dict[str, Any]:
    actor_id = "p004"
    return {
        "world_step": world_step,
        "actor_id": actor_id,
        "candidate": _candidate(
            signature=(
                f"mine:t{world_step}:{actor_id}:ring-bell-for-{target_actor_id}"
            ),
            primitive="produce_local_signal",
            operation_intent="ring-threshold-bell-addressed-to-visitor",
            local_change="create-audible-warning-at-mine-threshold",
            expected_observable="threshold-bell-signal-present-at-slate-mine",
            target_actor_id=target_actor_id,
        ),
        "spec": {
            "operation": "emit_signal",
            "operation_domain": "mine_threshold_coordination",
            "target_actor_id": target_actor_id,
            "physical_form": "ring-threshold-bell",
            "trace_tokens": ["warning", "mine-gate", "threshold-bell"],
        },
    }


def _acknowledge_bell(actor_id: str, world_step: int) -> dict[str, Any]:
    return {
        "world_step": world_step,
        "actor_id": actor_id,
        "candidate": _candidate(
            signature=f"mine:t{world_step}:{actor_id}:acknowledge-bell",
            primitive="produce_local_signal",
            operation_intent="acknowledge-received-mine-threshold-warning",
            local_change="create-spoken-acknowledgement-at-mine-threshold",
            expected_observable="warning-acknowledgement-present-at-slate-mine",
            target_actor_id="p004",
        ),
        "spec": {
            "operation": "emit_signal",
            "operation_domain": "mine_threshold_coordination",
            "target_actor_id": "p004",
            "physical_form": "spoken-threshold-acknowledgement",
            "trace_tokens": ["answer", "mine-gate", "wait"],
        },
    }


def _build_intent_script() -> tuple[dict[str, Any], ...]:
    overrides = {
        (1, "p003"): _move_to_mine("p003", 1),
        (1, "p004"): _ring_bell_for("p003", 1),
        (2, "p003"): _acknowledge_bell("p003", 2),
        (2, "p005"): _move_to_mine("p005", 2),
        (3, "p004"): _ring_bell_for("p005", 3),
        (4, "p005"): _acknowledge_bell("p005", 4),
    }
    return tuple(
        deepcopy(overrides.get((world_step, actor_id), _remain(actor_id, world_step)))
        for world_step in range(1, MINE_WORLD_FINAL_STEP + 1)
        for actor_id in MINE_WORLD_ACTOR_IDS
    )


MINE_WORLD_INTENT_SCRIPT = _build_intent_script()
_MINE_WORLD_INTENT_SCRIPT_TEMPLATE = deepcopy(MINE_WORLD_INTENT_SCRIPT)
MINE_WORLD_INTENT_SCRIPT_SHA256 = sha256_json(
    _MINE_WORLD_INTENT_SCRIPT_TEMPLATE
)


class MineWorldIntentDriver:
    """Stateless lookup over the hash-bound mining-world script."""

    driver_id = MINE_WORLD_DRIVER_ID
    script_sha256 = MINE_WORLD_INTENT_SCRIPT_SHA256

    def __init__(self) -> None:
        self._by_step_actor = {
            (row["world_step"], row["actor_id"]): row
            for row in deepcopy(_MINE_WORLD_INTENT_SCRIPT_TEMPLATE)
        }

    def intent_for(
        self,
        *,
        actor_id: str,
        public_world_projection: Mapping[str, Any],
    ) -> IntentDirective | None:
        world_step = public_world_projection.get("tick")
        if not isinstance(world_step, int) or isinstance(world_step, bool):
            raise ContractViolation(
                "mine-world driver requires a public integer world tick"
            )
        row = self._by_step_actor.get((world_step, actor_id))
        if row is None:
            return None
        return IntentDirective(
            candidate=deepcopy(row["candidate"]),
            spec=deepcopy(row["spec"]),
        )


def create_mine_world_intent_driver() -> MineWorldIntentDriver:
    """Return a fresh stateless driver bound to the exported script hash."""

    return MineWorldIntentDriver()


def build_mine_world_config() -> dict[str, Any]:
    """Build the frozen executable mining-world config-v3 fixture."""

    config = default_world_step_config(seed=20260803, actor_count=8)
    config["rules"]["candidate_limit"] = 32

    location_ids = tuple(
        location["location_id"] for location in config["locations"]
    )
    space_ids = tuple(
        space["space_id"] for space in config["civilization"]["spaces"]
    )
    object_ids = tuple(
        item["object_id"] for item in config["civilization"]["objects"]
    )
    actor_ids = tuple(sorted(config["civilization"]["actor_locations"]))
    if location_ids != MINE_WORLD_LOCATION_IDS:
        raise ContractViolation("default mining locations drifted from the fixture")
    if space_ids != MINE_WORLD_SPACE_IDS:
        raise ContractViolation("default mining spaces drifted from the fixture")
    if object_ids != MINE_WORLD_OBJECT_IDS:
        raise ContractViolation("default mining objects drifted from the fixture")
    if actor_ids != MINE_WORLD_ACTOR_IDS:
        raise ContractViolation("default mining actors drifted from the fixture")

    config["game_read"] = {
        "schema_version": config["game_read"]["schema_version"],
        "scenes": [
            deepcopy(row) for row in _MINE_WORLD_SCENE_TEMPLATE
        ],
        "expression_presentations": [
            deepcopy(row) for row in _MINE_WORLD_EXPRESSION_TEMPLATE
        ],
        "scripted_intent_driver_id": MINE_WORLD_DRIVER_ID,
        "intent_script_sha256": MINE_WORLD_INTENT_SCRIPT_SHA256,
    }
    validate_config(config)
    return config


def create_mine_world_engine(
    through_step: int = MINE_WORLD_FINAL_STEP,
) -> EcosystemEngine:
    """Create and deterministically advance the frozen mining world."""

    if (
        not isinstance(through_step, int)
        or isinstance(through_step, bool)
        or not 0 <= through_step <= MINE_WORLD_FINAL_STEP
    ):
        raise ContractViolation(
            f"through_step must be between 0 and {MINE_WORLD_FINAL_STEP}"
        )
    engine = EcosystemEngine.create(
        build_mine_world_config(),
        intent_driver=create_mine_world_intent_driver(),
    )
    if through_step:
        engine.advance(through_step)
    return engine


__all__ = [
    "MINE_WORLD_ACTOR_IDS",
    "MINE_WORLD_DRIVER_ID",
    "MINE_WORLD_EXPRESSION_PRESENTATIONS",
    "MINE_WORLD_FINAL_STEP",
    "MINE_WORLD_FIXTURE_ID",
    "MINE_WORLD_INTENT_SCRIPT",
    "MINE_WORLD_INTENT_SCRIPT_SHA256",
    "MINE_WORLD_LOCATION_IDS",
    "MINE_WORLD_OBJECT_IDS",
    "MINE_WORLD_SCENE_IDS",
    "MINE_WORLD_SCENE_ROWS",
    "MINE_WORLD_SPACE_IDS",
    "MineWorldIntentDriver",
    "build_mine_world_config",
    "create_mine_world_engine",
    "create_mine_world_intent_driver",
]
