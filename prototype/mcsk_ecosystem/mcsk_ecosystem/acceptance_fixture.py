"""Authoritative compact R4 acceptance fixture for the World Step kernel.

The handoff checkpoint is deliberately physical rather than institutional:
p000 emits a targeted offer expression, then p001 performs an independently
validated reachable/capacity-checked pickup.  It is not a bilateral
give/accept transaction and establishes no ownership or permission fact.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

from .canonical import sha256_json
from .engine import EcosystemEngine
from .errors import ContractViolation
from .intent import IntentDirective
from .model import (
    GAME_READ_METADATA_SCHEMA_VERSION,
    WORLD_STEP_CONFIG_SCHEMA_VERSION,
    WORLD_STEP_RUNTIME_MODE,
    default_config,
    validate_config,
)


ACCEPTANCE_FIXTURE_ID = "mcsk-r4-acceptance-v1"
ACCEPTANCE_DRIVER_ID = "mcsk-r4-scripted-intent-v1"
ACCEPTANCE_FINAL_STEP = 7
ACCEPTANCE_ACTOR_IDS = ("p000", "p001")
ACCEPTANCE_SCENE_IDS = ("A", "R1", "B")
ACCEPTANCE_ITEM_ID = "object:handoff-token"

ACCEPTANCE_SCENE_ROWS = (
    {"scene_id": "A", "scene_type": "persistent"},
    {"scene_id": "R1", "scene_type": "route"},
    {"scene_id": "B", "scene_type": "persistent"},
)
ACCEPTANCE_EXPRESSION_PRESENTATIONS = (
    {
        "physical_form": "spoken-question",
        "speech_act": "question",
        "display_text": "Are you still coming?",
        "emoji": "❓",
        "emotion_hint": "curious",
    },
    {
        "physical_form": "spoken-reply",
        "speech_act": "answer",
        "display_text": "Yes. Give me one more moment.",
        "emoji": "💬",
        "emotion_hint": "focused",
    },
    {
        "physical_form": "open-hand-handoff",
        "speech_act": "offer",
        "display_text": "The token is ready for you.",
        "emoji": "🤲",
        "emotion_hint": "warm",
    },
)
_ACCEPTANCE_SCENE_TEMPLATE = deepcopy(ACCEPTANCE_SCENE_ROWS)
_ACCEPTANCE_EXPRESSION_TEMPLATE = deepcopy(
    ACCEPTANCE_EXPRESSION_PRESENTATIONS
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
            signature=f"fixture:t{world_step}:{actor_id}:remain",
            primitive="remain_at_location",
            operation_intent="remain-for-scripted-world-step",
            local_change="maintain-current-position",
            expected_observable="actor-remained-at-location",
            target_actor_id=actor_id,
        ),
        "spec": {
            "operation": "remain",
            "target_actor_id": actor_id,
        },
    }


ACCEPTANCE_INTENT_SCRIPT: tuple[dict[str, Any], ...] = (
    {
        "world_step": 1,
        "actor_id": "p000",
        "candidate": _candidate(
            signature="fixture:t1:p000:move-A-R1",
            primitive="move_body_between_adjacent_locations",
            operation_intent="move-from-A-to-R1",
            local_change="increase-edge-movement-progress",
            expected_observable="movement-progress-at-fifty-of-one-hundred",
            target_actor_id="p000",
        ),
        "spec": {
            "operation": "move",
            "from_location_id": "A",
            "to_location_id": "R1",
            "target_actor_id": "p000",
        },
    },
    {
        "world_step": 1,
        "actor_id": "p001",
        "candidate": _candidate(
            signature="fixture:t1:p001:targeted-question",
            primitive="produce_local_signal",
            operation_intent="ask-p000-about-arrival",
            local_change="create-targeted-physical-expression",
            expected_observable="question-signal-present-at-A",
            target_actor_id="p000",
        ),
        "spec": {
            "operation": "emit_signal",
            "operation_domain": "physical_expression",
            "target_actor_id": "p000",
            "physical_form": "spoken-question",
            "trace_tokens": ["question", "arrival"],
        },
    },
    {
        "world_step": 2,
        "actor_id": "p000",
        "candidate": _candidate(
            signature="fixture:t2:p000:targeted-reply",
            primitive="produce_local_signal",
            operation_intent="answer-p001-before-continuing",
            local_change="create-targeted-physical-expression",
            expected_observable="reply-signal-present-and-movement-paused",
            target_actor_id="p001",
        ),
        "spec": {
            "operation": "emit_signal",
            "operation_domain": "physical_expression",
            "target_actor_id": "p001",
            "physical_form": "spoken-reply",
            "trace_tokens": ["answer", "arrival", "pause"],
        },
    },
    {
        "world_step": 2,
        "actor_id": "p001",
        "candidate": _candidate(
            signature="fixture:t2:p001:move-A-R1",
            primitive="move_body_between_adjacent_locations",
            operation_intent="move-from-A-to-R1",
            local_change="increase-edge-movement-progress",
            expected_observable="movement-progress-at-fifty-of-one-hundred",
            target_actor_id="p001",
        ),
        "spec": {
            "operation": "move",
            "from_location_id": "A",
            "to_location_id": "R1",
            "target_actor_id": "p001",
        },
    },
    {
        "world_step": 3,
        "actor_id": "p000",
        "candidate": _candidate(
            signature="fixture:t3:p000:complete-A-R1",
            primitive="continue_body_between_adjacent_locations",
            operation_intent="complete-move-from-A-to-R1",
            local_change="complete-edge-movement-progress",
            expected_observable="actor-arrived-at-R1",
            target_actor_id="p000",
        ),
        "spec": {
            "operation": "move",
            "from_location_id": "A",
            "to_location_id": "R1",
            "target_actor_id": "p000",
        },
    },
    {
        "world_step": 3,
        "actor_id": "p001",
        "candidate": _candidate(
            signature="fixture:t3:p001:complete-A-R1",
            primitive="continue_body_between_adjacent_locations",
            operation_intent="complete-move-from-A-to-R1",
            local_change="complete-edge-movement-progress",
            expected_observable="actor-arrived-at-R1",
            target_actor_id="p001",
        ),
        "spec": {
            "operation": "move",
            "from_location_id": "A",
            "to_location_id": "R1",
            "target_actor_id": "p001",
        },
    },
    {
        "world_step": 4,
        "actor_id": "p000",
        "candidate": _candidate(
            signature="fixture:t4:p000:handoff-expression",
            primitive="produce_local_signal",
            operation_intent="offer-handoff-token-to-p001",
            local_change="create-targeted-physical-expression",
            expected_observable="handoff-signal-present-at-R1",
            target_actor_id="p001",
        ),
        "spec": {
            "operation": "emit_signal",
            "operation_domain": "physical_expression",
            "target_actor_id": "p001",
            "physical_form": "open-hand-handoff",
            "trace_tokens": ["offer", "handoff", "token"],
        },
    },
    _remain("p001", 4),
    _remain("p000", 5),
    {
        "world_step": 5,
        "actor_id": "p001",
        "candidate": _candidate(
            signature="fixture:t5:p001:accept-handoff-token",
            primitive="move_reachable_object_to_own_body",
            operation_intent="accept-reachable-handoff-token",
            local_change="relocate-object-from-p000-to-p001",
            expected_observable="handoff-token-carried-by-p001",
            target_actor_id="p000",
        ),
        "spec": {
            "operation": "pick_up_object",
            "object_id": ACCEPTANCE_ITEM_ID,
            "target_actor_id": "p000",
        },
    },
    {
        "world_step": 6,
        "actor_id": "p000",
        "candidate": _candidate(
            signature="fixture:t6:p000:move-R1-B",
            primitive="move_body_between_adjacent_locations",
            operation_intent="move-from-R1-to-B",
            local_change="increase-edge-movement-progress",
            expected_observable="movement-progress-at-fifty-of-one-hundred",
            target_actor_id="p000",
        ),
        "spec": {
            "operation": "move",
            "from_location_id": "R1",
            "to_location_id": "B",
            "target_actor_id": "p000",
        },
    },
    _remain("p001", 6),
    {
        "world_step": 7,
        "actor_id": "p000",
        "candidate": _candidate(
            signature="fixture:t7:p000:complete-R1-B",
            primitive="continue_body_between_adjacent_locations",
            operation_intent="complete-move-from-R1-to-B",
            local_change="complete-edge-movement-progress",
            expected_observable="actor-arrived-at-B",
            target_actor_id="p000",
        ),
        "spec": {
            "operation": "move",
            "from_location_id": "R1",
            "to_location_id": "B",
            "target_actor_id": "p000",
        },
    },
    _remain("p001", 7),
)

_ACCEPTANCE_INTENT_SCRIPT_TEMPLATE = deepcopy(ACCEPTANCE_INTENT_SCRIPT)
ACCEPTANCE_INTENT_SCRIPT_SHA256 = sha256_json(
    _ACCEPTANCE_INTENT_SCRIPT_TEMPLATE
)


class AcceptanceIntentDriver:
    """Stateless lookup over the hash-bound seven-step acceptance script."""

    driver_id = ACCEPTANCE_DRIVER_ID
    script_sha256 = ACCEPTANCE_INTENT_SCRIPT_SHA256

    def __init__(self) -> None:
        self._by_step_actor = {
            (row["world_step"], row["actor_id"]): row
            for row in deepcopy(_ACCEPTANCE_INTENT_SCRIPT_TEMPLATE)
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
                "acceptance driver requires a public integer world tick"
            )
        row = self._by_step_actor.get((world_step, actor_id))
        if row is None:
            return None
        return IntentDirective(
            candidate=deepcopy(row["candidate"]),
            spec=deepcopy(row["spec"]),
        )


def create_acceptance_intent_driver() -> AcceptanceIntentDriver:
    """Return a fresh stateless driver bound to the exported script hash."""

    return AcceptanceIntentDriver()


def build_acceptance_config() -> dict[str, Any]:
    """Build the exact two-actor, three-scene, one-object acceptance config."""

    config = default_config(seed=20260729, actor_count=2)
    config["schema_version"] = WORLD_STEP_CONFIG_SCHEMA_VERSION
    config["runtime_mode"] = WORLD_STEP_RUNTIME_MODE
    config["locations"] = [
        {"location_id": "A", "name": "Origin", "neighbors": ["R1"]},
        {
            "location_id": "R1",
            "name": "Route midpoint",
            "neighbors": ["A", "B"],
        },
        {"location_id": "B", "name": "Destination", "neighbors": ["R1"]},
    ]
    config["rules"].update(
        {
            "maturity_age_ticks": 1,
            "maximum_age_ticks": 1000,
            "consume_interval_ticks": 100,
            "stress_death_threshold": 100,
            "birth_interval_ticks": 1000,
            "birth_population_ceiling": 8,
            "birth_store_food_minimum": 1,
            "birth_food_cost": 1,
            "environment_loss_interval_ticks": 1000,
            "signal_ttl_ticks": 20,
            "candidate_limit": 32,
            "default_edge_work_u64": 100,
            "mobility_work_unit_u64": 50,
        }
    )
    config["initial_stocks"] = {
        field: 0 for field in config["initial_stocks"]
    }
    config["civilization"] = {
        "objects": [
            {
                "object_id": ACCEPTANCE_ITEM_ID,
                "display_name": "Handoff token",
                "object_kind": "item",
                "mass_u64": 1,
                "capacity_u64": 0,
                "location": {
                    "kind": "carried_by_actor",
                    "id": "p000",
                },
                "custodian_actor_id": "p000",
                "open": None,
                "locked": None,
                "key_object_id": None,
                "mark_tokens": [],
                "trace_medium": "none",
            }
        ],
        "spaces": [],
        "actor_spaces": {},
        "actor_locations": {
            "p000": "A",
            "p001": "A",
        },
        "actor_capacities": {
            "p000": 4,
            "p001": 4,
        },
    }
    config["game_read"] = {
        "schema_version": GAME_READ_METADATA_SCHEMA_VERSION,
        "scenes": [
            deepcopy(row) for row in _ACCEPTANCE_SCENE_TEMPLATE
        ],
        "expression_presentations": [
            deepcopy(row)
            for row in _ACCEPTANCE_EXPRESSION_TEMPLATE
        ],
        "scripted_intent_driver_id": ACCEPTANCE_DRIVER_ID,
        "intent_script_sha256": ACCEPTANCE_INTENT_SCRIPT_SHA256,
    }
    validate_config(config)
    return config


def create_acceptance_engine(
    through_step: int = ACCEPTANCE_FINAL_STEP,
) -> EcosystemEngine:
    """Create and deterministically advance the compact acceptance world."""

    if (
        not isinstance(through_step, int)
        or isinstance(through_step, bool)
        or not 0 <= through_step <= ACCEPTANCE_FINAL_STEP
    ):
        raise ContractViolation(
            f"through_step must be between 0 and {ACCEPTANCE_FINAL_STEP}"
        )
    engine = EcosystemEngine.create(
        build_acceptance_config(),
        intent_driver=create_acceptance_intent_driver(),
    )
    if through_step:
        engine.advance(through_step)
    return engine


__all__ = [
    "ACCEPTANCE_ACTOR_IDS",
    "ACCEPTANCE_DRIVER_ID",
    "ACCEPTANCE_EXPRESSION_PRESENTATIONS",
    "ACCEPTANCE_FINAL_STEP",
    "ACCEPTANCE_FIXTURE_ID",
    "ACCEPTANCE_INTENT_SCRIPT",
    "ACCEPTANCE_INTENT_SCRIPT_SHA256",
    "ACCEPTANCE_ITEM_ID",
    "ACCEPTANCE_SCENE_IDS",
    "ACCEPTANCE_SCENE_ROWS",
    "AcceptanceIntentDriver",
    "build_acceptance_config",
    "create_acceptance_engine",
    "create_acceptance_intent_driver",
]
