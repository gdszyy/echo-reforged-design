"""Deterministic, privacy-safe read projection for the game-facing UI.

This module is deliberately a pure adapter over a frozen configuration and an
event prefix.  It never writes to an engine or journal and never copies raw
journal payloads into the public API.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
import re
from typing import Any

from .canonical import sha256_json
from .civilization import resolve_object_context
from .errors import ContractViolation
from .model import (
    GAME_READ_METADATA_SCHEMA_VERSION,
    WORLD_STEP_CONFIG_SCHEMA_VERSION,
    WORLD_STEP_RUNTIME_MODE,
    validate_config,
)
from .movement import MovementValidationError, PendingMove, directed_edge_id
from .state import StateReducer, WORLD_STEP_STATE_SCHEMA_VERSION


GAME_READ_SCHEMA_VERSION = "mcsk-game-read-v1"
GAME_PROJECTION_VERSION = "mcsk-game-projection-v1"
MAX_GAME_EVENT_LIMIT = 200
MAX_JSON_SAFE_INTEGER = (1 << 53) - 1

_GAME_READ_FIELDS = {
    "schema_version",
    "scenes",
    "expression_presentations",
    "scripted_intent_driver_id",
    "intent_script_sha256",
}
_SCENE_METADATA_FIELDS = {"scene_id", "scene_type"}
_EXPRESSION_PRESENTATION_FIELDS = {
    "physical_form",
    "speech_act",
    "display_text",
    "emoji",
    "emotion_hint",
}
_PENDING_MOVE_FIELDS = {
    "edge_id",
    "from_scene_id",
    "to_scene_id",
    "progress_work_u64",
    "required_work_u64",
    "started_at_world_step",
    "last_progress_world_step",
}
_ENTITY_ORDER = ("scene", "actor", "object", "public_expression")
_PUBLIC_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_PUBLIC_GAME_EVENT_KINDS = frozenset(
    {
        "world_initialized",
        "time_advanced",
        "action_attempted",
        "action_settled",
        "resource_transferred",
        "actor_moved",
        "move_progressed",
        "move_paused",
        "move_cancelled",
        "body_state_changed",
        "actor_born",
        "actor_grew",
        "actor_died",
        "signal_emitted",
        "signal_arrived",
        "resource_shortage_observed",
        "physical_object_seeded",
        "physical_space_seeded",
        "physical_actor_seeded",
        "object_relocated",
        "object_state_changed",
        "actor_space_changed",
        "body_block_changed",
        "lifecycle_attempted",
        "lifecycle_settled",
        "environment_attempted",
        "environment_settled",
    }
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _identifier(value: Any, label: str) -> str:
    _require(isinstance(value, str) and bool(value), f"{label} must be a non-empty string")
    return value


def _public_id(value: Any, label: str) -> str:
    _require(
        isinstance(value, str) and _PUBLIC_ID_PATTERN.fullmatch(value) is not None,
        f"{label} must be an alphanumeric-leading public ID of at most 128 characters",
    )
    return value


def _u64(value: Any, label: str) -> int:
    _require(
        isinstance(value, int)
        and not isinstance(value, bool)
        and 0 <= value <= MAX_JSON_SAFE_INTEGER,
        f"{label} must be a non-negative JSON-safe integer",
    )
    return value


@dataclass(frozen=True)
class _ProjectionContext:
    location_configs: dict[str, dict[str, Any]]
    space_configs: dict[str, dict[str, Any]]
    object_ids: frozenset[str]
    scene_types: dict[str, str]
    presentations: dict[str, dict[str, str]]
    default_edge_work_u64: int

    @property
    def scene_ids(self) -> frozenset[str]:
        return frozenset(self.scene_types)


def _projection_context(config: Mapping[str, Any]) -> _ProjectionContext:
    """Validate config-v3 plus game metadata and freeze static lookup tables."""

    validate_config(config)
    _require(
        config.get("schema_version") == WORLD_STEP_CONFIG_SCHEMA_VERSION,
        "game read supports only config-v3",
    )
    _require(
        config.get("runtime_mode") == WORLD_STEP_RUNTIME_MODE,
        "game read supports only world_step_v1",
    )

    raw_locations = config.get("locations")
    _require(isinstance(raw_locations, list) and bool(raw_locations), "locations are unavailable")
    location_configs: dict[str, dict[str, Any]] = {}
    for raw_location in raw_locations:
        _require(
            isinstance(raw_location, Mapping)
            and set(raw_location) == {"location_id", "name", "neighbors"},
            "location fields are invalid for game read",
        )
        location_id = _public_id(raw_location["location_id"], "location_id")
        _require(location_id not in location_configs, f"duplicate location: {location_id}")
        _identifier(raw_location["name"], f"location {location_id} name")
        neighbors = raw_location["neighbors"]
        _require(
            isinstance(neighbors, list)
            and all(isinstance(item, str) and item for item in neighbors),
            f"location {location_id} neighbors are invalid",
        )
        for neighbor_id in neighbors:
            _public_id(neighbor_id, f"location {location_id} neighbor")
        _require(
            len(neighbors) == len(set(neighbors)),
            f"location {location_id} has duplicate movement exits",
        )
        _require(location_id not in neighbors, f"location {location_id} cannot neighbor itself")
        location_configs[location_id] = deepcopy(dict(raw_location))
    for location_id, location in location_configs.items():
        for neighbor_id in location["neighbors"]:
            _require(
                neighbor_id in location_configs,
                f"location {location_id} has dangling neighbor {neighbor_id}",
            )

    civilization = config.get("civilization")
    _require(isinstance(civilization, Mapping), "civilization config is unavailable")
    raw_spaces = civilization.get("spaces")
    raw_objects = civilization.get("objects")
    _require(isinstance(raw_spaces, list), "civilization spaces are invalid")
    _require(isinstance(raw_objects, list), "civilization objects are invalid")
    space_configs: dict[str, dict[str, Any]] = {}
    for raw_space in raw_spaces:
        _require(isinstance(raw_space, Mapping), "space config is invalid")
        space_id = _public_id(raw_space.get("space_id"), "space_id")
        _require(space_id not in space_configs, f"duplicate space: {space_id}")
        space_configs[space_id] = deepcopy(dict(raw_space))
    collision = set(location_configs).intersection(space_configs)
    _require(
        not collision,
        f"location and space scene IDs collide: {', '.join(sorted(collision))}",
    )
    object_ids: list[str] = []
    for raw_object in raw_objects:
        _require(isinstance(raw_object, Mapping), "object config is invalid")
        object_ids.append(_public_id(raw_object.get("object_id"), "object_id"))
    _require(len(object_ids) == len(set(object_ids)), "object config IDs are duplicated")

    metadata = config.get("game_read")
    _require(
        isinstance(metadata, Mapping) and set(metadata) == _GAME_READ_FIELDS,
        f"game_read fields must be exact: {sorted(_GAME_READ_FIELDS)}",
    )
    _require(
        metadata["schema_version"] == GAME_READ_METADATA_SCHEMA_VERSION,
        f"game_read schema_version must be {GAME_READ_METADATA_SCHEMA_VERSION!r}",
    )
    raw_scene_metadata = metadata["scenes"]
    _require(isinstance(raw_scene_metadata, list), "game_read scenes must be a list")
    scene_types: dict[str, str] = {}
    for raw_scene in raw_scene_metadata:
        _require(
            isinstance(raw_scene, Mapping) and set(raw_scene) == _SCENE_METADATA_FIELDS,
            "game_read scene fields are invalid",
        )
        scene_id = _public_id(raw_scene["scene_id"], "game_read scene_id")
        _require(scene_id not in scene_types, f"duplicate game_read scene: {scene_id}")
        scene_type = raw_scene["scene_type"]
        _require(
            scene_type in {"persistent", "route"},
            f"game_read scene {scene_id} has an invalid scene_type",
        )
        scene_types[scene_id] = scene_type
    expected_scene_ids = set(location_configs) | set(space_configs)
    _require(
        set(scene_types) == expected_scene_ids,
        "game_read metadata must exactly cover locations and spaces",
    )

    raw_presentations = metadata["expression_presentations"]
    _require(
        isinstance(raw_presentations, list),
        "game_read expression_presentations must be a list",
    )
    presentations: dict[str, dict[str, str]] = {}
    for raw_presentation in raw_presentations:
        _require(
            isinstance(raw_presentation, Mapping)
            and set(raw_presentation) == _EXPRESSION_PRESENTATION_FIELDS,
            "game_read expression presentation fields are invalid",
        )
        _require(
            all(
                isinstance(raw_presentation[field], str) and raw_presentation[field]
                for field in _EXPRESSION_PRESENTATION_FIELDS
            ),
            "game_read expression presentation values must be non-empty strings",
        )
        physical_form = raw_presentation["physical_form"]
        _require(
            physical_form not in presentations,
            f"duplicate expression presentation: {physical_form}",
        )
        presentations[physical_form] = {
            field: raw_presentation[field]
            for field in sorted(_EXPRESSION_PRESENTATION_FIELDS)
        }

    default_edge_work_u64 = _u64(
        config["rules"].get("default_edge_work_u64"),
        "default_edge_work_u64",
    )
    _require(default_edge_work_u64 > 0, "default_edge_work_u64 must be positive")
    return _ProjectionContext(
        location_configs=location_configs,
        space_configs=space_configs,
        object_ids=frozenset(object_ids),
        scene_types=scene_types,
        presentations=presentations,
        default_edge_work_u64=default_edge_work_u64,
    )


def _validate_event_prefix(
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
) -> None:
    _require(bool(events), "game read requires a non-empty event prefix")
    for expected_sequence, event in enumerate(events):
        _require(isinstance(event, Mapping), "game read event prefix contains a non-object")
        _public_id(event.get("event_id"), "event_id")
        _require(
            event.get("sequence") == expected_sequence,
            "game read event prefix must have contiguous zero-based sequences",
        )
        _u64(event.get("sequence"), "event sequence")
        _u64(event.get("tick"), "event world step")
        _public_id(event.get("actor_id"), "event actor_id")
        for parent_event_id in event.get("parent_event_ids", ()):
            _public_id(parent_event_id, "parent_event_id")
        _require(
            event.get("scope") in {"world", "private", "audit"},
            "game read event has an invalid scope",
        )
        if event.get("scope") == "world":
            _require(
                event.get("kind") in _PUBLIC_GAME_EVENT_KINDS,
                f"world event kind is not allowed by game read: {event.get('kind')}",
            )
    head = events[-1]
    _require(
        state.get("journal_head_event_id") == head.get("event_id")
        and state.get("journal_head_hash") == head.get("event_hash"),
        "game read state and event-prefix head differ",
    )
    _require(
        state.get("tick") == head.get("tick"),
        "game read state and event-prefix world step differ",
    )


def _validate_state_static(
    context: _ProjectionContext,
    state: Mapping[str, Any],
) -> tuple[
    Mapping[str, Any],
    Mapping[str, Any],
    Mapping[str, Any],
    Mapping[str, Any],
]:
    _require(
        state.get("schema_version") == WORLD_STEP_STATE_SCHEMA_VERSION,
        "game read requires state schema v3",
    )
    _require(
        state.get("runtime_mode") == WORLD_STEP_RUNTIME_MODE,
        "game read state runtime mode is invalid",
    )
    locations = state.get("locations")
    spaces = state.get("spaces")
    actors = state.get("actors")
    objects = state.get("objects")
    _require(isinstance(locations, Mapping), "state locations are unavailable")
    _require(isinstance(spaces, Mapping), "state spaces are unavailable")
    _require(isinstance(actors, Mapping), "state actors are unavailable")
    _require(isinstance(objects, Mapping), "state objects are unavailable")
    _require(
        set(locations) == set(context.location_configs),
        "state locations differ from game-read config",
    )
    _require(
        set(spaces) == set(context.space_configs),
        "state spaces differ from game-read config",
    )
    _require(
        set(objects) == set(context.object_ids),
        "state objects differ from game-read config",
    )
    for location_id, expected in context.location_configs.items():
        _require(
            locations[location_id] == expected,
            f"state location {location_id} differs from config",
        )
    for space_id, expected in context.space_configs.items():
        _require(
            spaces[space_id] == expected,
            f"state space {space_id} differs from config",
        )

    used_portals: dict[str, str] = {}
    for space_id, raw_space in spaces.items():
        _require(isinstance(raw_space, Mapping), f"space {space_id} is invalid")
        _require(raw_space.get("space_id") == space_id, f"space key mismatch: {space_id}")
        parent_id = raw_space.get("parent_location_id")
        _require(
            parent_id in locations,
            f"space {space_id} has dangling parent location {parent_id}",
        )
        portal_id = raw_space.get("portal_object_id")
        _require(portal_id in objects, f"space {space_id} has a dangling portal")
        _require(
            portal_id not in used_portals,
            f"portal {portal_id} is shared by spaces {used_portals.get(portal_id)} and {space_id}",
        )
        used_portals[portal_id] = space_id
        portal = objects[portal_id]
        _require(
            isinstance(portal, Mapping)
            and portal.get("object_kind") == "portal"
            and portal.get("location") == {"kind": "at_location", "id": parent_id},
            f"space {space_id} portal is detached or has the wrong kind",
        )

    body_blocks = state.get("body_blocks", {})
    _require(isinstance(body_blocks, Mapping), "state body blocks are invalid")
    for object_id, actor_id in body_blocks.items():
        _require(object_id in objects, f"body block targets unknown object {object_id}")
        _require(actor_id in actors, f"body block names unknown actor {actor_id}")
    return locations, spaces, actors, objects


def _actor_scene_id(
    actor: Mapping[str, Any],
    *,
    actor_id: str,
    locations: Mapping[str, Any],
    spaces: Mapping[str, Any],
) -> str:
    location_id = actor.get("location_id")
    _require(location_id in locations, f"actor {actor_id} has a dangling location")
    space_id = actor.get("space_id")
    if space_id is None:
        return location_id
    _require(space_id in spaces, f"actor {actor_id} has a dangling space")
    _require(
        spaces[space_id]["parent_location_id"] == location_id,
        f"actor {actor_id} space/location context conflicts",
    )
    return space_id


def _validated_pending_move(
    raw_pending: Any,
    *,
    actor_id: str,
    actor_scene_id: str,
    actor: Mapping[str, Any],
    context: _ProjectionContext,
) -> dict[str, Any] | None:
    if raw_pending is None:
        return None
    _require(
        isinstance(raw_pending, Mapping) and set(raw_pending) == _PENDING_MOVE_FIELDS,
        f"actor {actor_id} pending_move fields are invalid",
    )
    try:
        pending = PendingMove.from_mapping(raw_pending)
    except MovementValidationError as exc:
        raise ContractViolation(f"actor {actor_id} pending_move is invalid: {exc}") from exc
    for field in (
        "progress_work_u64",
        "required_work_u64",
        "started_at_world_step",
        "last_progress_world_step",
    ):
        _u64(raw_pending[field], f"actor {actor_id} pending_move.{field}")
    _public_id(pending.edge_id, f"actor {actor_id} pending_move.edge_id")
    _public_id(
        pending.from_scene_id,
        f"actor {actor_id} pending_move.from_scene_id",
    )
    _public_id(
        pending.to_scene_id,
        f"actor {actor_id} pending_move.to_scene_id",
    )
    _require(
        actor.get("space_id") is None and actor_scene_id == pending.from_scene_id,
        f"actor {actor_id} pending_move origin conflicts with its current scene",
    )
    _require(
        pending.from_scene_id in context.location_configs
        and pending.to_scene_id
        in context.location_configs[pending.from_scene_id]["neighbors"],
        f"actor {actor_id} pending_move uses a dangling movement edge",
    )
    _require(
        pending.edge_id
        == directed_edge_id(pending.from_scene_id, pending.to_scene_id),
        f"actor {actor_id} pending_move edge identity is invalid",
    )
    return pending.to_dict()


def _current_action(
    event: Mapping[str, Any],
) -> dict[str, Any]:
    payload = event.get("payload")
    _require(isinstance(payload, Mapping), "action settlement payload is invalid")
    physical_commitment = payload.get("physical_commitment")
    _require(
        isinstance(physical_commitment, Mapping),
        "action settlement physical commitment is invalid",
    )
    target_actor_id = payload.get("target_actor_id")
    if target_actor_id is None:
        target_actor_id = physical_commitment.get("target_actor_id")
    _require(
        target_actor_id is None
        or (isinstance(target_actor_id, str) and bool(target_actor_id)),
        "action settlement target_actor_id is invalid",
    )
    if target_actor_id is not None:
        _public_id(target_actor_id, "action settlement target_actor_id")
    for field in ("operation", "status", "reason"):
        _identifier(payload.get(field), f"action settlement {field}")
    _u64(event.get("tick"), "action settlement world_step")
    _public_id(event.get("event_id"), "action settlement event_id")
    return {
        "operation": payload["operation"],
        "status": payload["status"],
        "reason": payload["reason"],
        "world_step": event["tick"],
        "event_id": event["event_id"],
        "target_actor_id": target_actor_id,
    }


def _hidden_sender_lineage(
    events: Sequence[Mapping[str, Any]],
) -> frozenset[str]:
    """Return world events whose actor link would reveal a hidden signal source."""

    by_id = {event["event_id"]: event for event in events}
    hidden: set[str] = set()
    pending: list[str] = []
    for event in events:
        payload = event.get("payload")
        if (
            event.get("scope") == "world"
            and event.get("kind") == "signal_emitted"
            and isinstance(payload, Mapping)
            and payload.get("source_identity_visible") is False
        ):
            hidden.add(event["event_id"])
            pending.extend(event.get("parent_event_ids", ()))
    while pending:
        event_id = pending.pop()
        event = by_id.get(event_id)
        if event is None or event.get("scope") != "world" or event_id in hidden:
            continue
        hidden.add(event_id)
        pending.extend(event.get("parent_event_ids", ()))
    return frozenset(hidden)


def _actions_for_events(
    events: Sequence[Mapping[str, Any]],
    hidden_sender_event_ids: frozenset[str],
) -> dict[str, dict[str, Any]]:
    actions: dict[str, dict[str, Any]] = {}
    for event in events:
        _update_action(actions, event, hidden_sender_event_ids)
    return actions


def _update_action(
    actions: dict[str, dict[str, Any]],
    event: Mapping[str, Any],
    hidden_sender_event_ids: frozenset[str],
) -> None:
    if (
        event.get("scope") == "world"
        and event.get("kind") == "action_settled"
        and event.get("event_id") not in hidden_sender_event_ids
    ):
        actor_id = _public_id(event.get("actor_id"), "action settlement actor_id")
        actions[actor_id] = _current_action(event)


def _object_record(
    state: Mapping[str, Any],
    *,
    object_id: str,
    actors: Mapping[str, Any],
    locations: Mapping[str, Any],
    spaces: Mapping[str, Any],
) -> dict[str, Any]:
    objects = state["objects"]
    raw_object = objects[object_id]
    _public_id(object_id, "object_id")
    _require(isinstance(raw_object, Mapping), f"object {object_id} is invalid")
    _require(raw_object.get("object_id") == object_id, f"object key mismatch: {object_id}")
    location = raw_object.get("location")
    _require(
        isinstance(location, Mapping) and set(location) == {"kind", "id"},
        f"object {object_id} location is invalid",
    )
    reference_kind = location["kind"]
    reference_id = location["id"]
    _public_id(reference_id, f"object {object_id} location reference")
    if reference_kind == "carried_by_actor":
        _require(reference_id in actors, f"object {object_id} has a dangling carrier")
    elif reference_kind == "inside_object":
        _require(reference_id in objects, f"object {object_id} has a dangling container")
        _require(
            objects[reference_id].get("object_kind") == "container",
            f"object {object_id} parent is not a container",
        )
    elif reference_kind == "inside_space":
        _require(reference_id in spaces, f"object {object_id} has a dangling space")
    elif reference_kind == "at_location":
        _require(reference_id in locations, f"object {object_id} has a dangling location")
    else:
        raise ContractViolation(f"object {object_id} has an invalid location kind")
    try:
        resolved = resolve_object_context(state, object_id)
    except (KeyError, RecursionError, ContractViolation) as exc:
        raise ContractViolation(f"object {object_id} containment context is invalid") from exc
    resolved_location_id = resolved.get("location_id")
    resolved_space_id = resolved.get("space_id")
    holder_actor_id = resolved.get("carrier_actor_id")
    _require(
        resolved_location_id in locations,
        f"object {object_id} resolves to a dangling location",
    )
    if resolved_space_id is None:
        current_scene_id = resolved_location_id
    else:
        _require(
            resolved_space_id in spaces
            and spaces[resolved_space_id]["parent_location_id"] == resolved_location_id,
            f"object {object_id} resolves to a conflicting space/location",
        )
        current_scene_id = resolved_space_id
    _require(
        holder_actor_id is None or holder_actor_id in actors,
        f"object {object_id} resolves to a dangling holder",
    )
    custodian_actor_id = raw_object.get("custodian_actor_id")
    if holder_actor_id is not None:
        _public_id(holder_actor_id, f"object {object_id} holder_actor_id")
    if custodian_actor_id is not None:
        _public_id(custodian_actor_id, f"object {object_id} custodian_actor_id")
    _require(
        custodian_actor_id is None or custodian_actor_id in actors,
        f"object {object_id} has a dangling custodian",
    )
    for field in ("open", "locked"):
        _require(
            raw_object.get(field) is None or isinstance(raw_object.get(field), bool),
            f"object {object_id} {field} state is invalid",
        )
    return {
        "object_id": object_id,
        "display_name": _identifier(
            raw_object.get("display_name"), f"object {object_id} display_name"
        ),
        "object_kind": _identifier(
            raw_object.get("object_kind"), f"object {object_id} object_kind"
        ),
        "current_scene_id": current_scene_id,
        "holder_actor_id": holder_actor_id,
        "custodian_actor_id": custodian_actor_id,
        "container_object_id": reference_id if reference_kind == "inside_object" else None,
        "open": raw_object.get("open"),
        "locked": raw_object.get("locked"),
    }


def _expression_records(
    context: _ProjectionContext,
    state: Mapping[str, Any],
    *,
    actors: Mapping[str, Any],
    locations: Mapping[str, Any],
    spaces: Mapping[str, Any],
    event_index: Mapping[str, Mapping[str, Any]],
) -> dict[str, dict[str, Any]]:
    signals = state.get("signals")
    _require(isinstance(signals, Mapping), "state signals are unavailable")
    world_step = _u64(state.get("tick"), "state world step")
    result: dict[str, dict[str, Any]] = {}
    for expression_id, raw_signal in signals.items():
        _public_id(expression_id, "expression_id")
        _require(
            isinstance(raw_signal, Mapping)
            and raw_signal.get("signal_id") == expression_id,
            f"expression {expression_id} signal identity is invalid",
        )
        physical_form = _identifier(
            raw_signal.get("physical_form"),
            f"expression {expression_id} physical_form",
        )
        presentation = context.presentations.get(physical_form)
        _require(
            presentation is not None,
            f"expression physical_form is missing presentation metadata: {physical_form}",
        )
        location_id = raw_signal.get("location_id")
        _require(
            location_id in locations,
            f"expression {expression_id} has a dangling location",
        )
        space_id = raw_signal.get("space_id")
        if space_id is None:
            current_scene_id = location_id
        else:
            _require(
                space_id in spaces
                and spaces[space_id]["parent_location_id"] == location_id,
                f"expression {expression_id} has a conflicting space/location",
            )
            current_scene_id = space_id
        sender_actor_id = raw_signal.get("sender_actor_id")
        recipient_actor_id = raw_signal.get("recipient_actor_id")
        _public_id(
            sender_actor_id,
            f"expression {expression_id} sender_actor_id",
        )
        if recipient_actor_id is not None:
            _public_id(
                recipient_actor_id,
                f"expression {expression_id} recipient_actor_id",
            )
        _require(
            sender_actor_id in actors,
            f"expression {expression_id} has a dangling sender",
        )
        _require(
            recipient_actor_id is None or recipient_actor_id in actors,
            f"expression {expression_id} has a dangling recipient",
        )
        identity_visible = raw_signal.get("source_identity_visible")
        _require(
            isinstance(identity_visible, bool),
            f"expression {expression_id} source visibility is invalid",
        )
        emitted_world_step = _u64(
            raw_signal.get("emitted_tick"),
            f"expression {expression_id} emitted world step",
        )
        expires_world_step = _u64(
            raw_signal.get("expires_tick"),
            f"expression {expression_id} expires world step",
        )
        _require(
            emitted_world_step < expires_world_step,
            f"expression {expression_id} lifetime is invalid",
        )
        source_event_id = _public_id(
            raw_signal.get("source_event_id"),
            f"expression {expression_id} source_event_id",
        )
        source_event = event_index.get(source_event_id)
        _require(
            source_event is not None
            and source_event.get("kind") == "signal_emitted"
            and source_event.get("scope") == "world",
            f"expression {expression_id} has a dangling source event",
        )
        if not emitted_world_step <= world_step <= expires_world_step:
            continue
        result[expression_id] = {
            "expression_id": expression_id,
            "event_id": source_event_id,
            "world_step": emitted_world_step,
            "current_scene_id": current_scene_id,
            "sender_actor_id": sender_actor_id if identity_visible else None,
            "recipient_actor_id": recipient_actor_id,
            "speech_act": presentation["speech_act"],
            "display_text": presentation["display_text"],
            "physical_form": physical_form,
            "emoji": presentation["emoji"],
            "emotion_hint": presentation["emotion_hint"],
            "expires_world_step": expires_world_step,
        }
    return result


def _entity_projection(
    context: _ProjectionContext,
    state: Mapping[str, Any],
    actions: Mapping[str, Mapping[str, Any]],
    event_index: Mapping[str, Mapping[str, Any]],
) -> dict[str, dict[str, dict[str, Any]]]:
    locations, spaces, actors, objects = _validate_state_static(context, state)

    actor_records: dict[str, dict[str, Any]] = {}
    for actor_id, raw_actor in actors.items():
        _public_id(actor_id, "actor_id")
        _require(isinstance(raw_actor, Mapping), f"actor {actor_id} is invalid")
        _require(raw_actor.get("actor_id") == actor_id, f"actor key mismatch: {actor_id}")
        current_scene_id = _actor_scene_id(
            raw_actor,
            actor_id=actor_id,
            locations=locations,
            spaces=spaces,
        )
        pending_move = _validated_pending_move(
            raw_actor.get("pending_move"),
            actor_id=actor_id,
            actor_scene_id=current_scene_id,
            actor=raw_actor,
            context=context,
        )
        alive = raw_actor.get("alive")
        _require(isinstance(alive, bool), f"actor {actor_id} alive state is invalid")
        stress = _u64(raw_actor.get("stress"), f"actor {actor_id} stress")
        carry_capacity_u64 = _u64(
            raw_actor.get("carry_capacity_u64"),
            f"actor {actor_id} carry_capacity_u64",
        )
        action = actions.get(actor_id)
        if action is not None:
            _require(
                set(action)
                == {
                    "operation",
                    "status",
                    "reason",
                    "world_step",
                    "event_id",
                    "target_actor_id",
                },
                f"actor {actor_id} current_action fields are invalid",
            )
        actor_records[actor_id] = {
            "actor_id": actor_id,
            "display_name": _identifier(
                raw_actor.get("display_name"), f"actor {actor_id} display_name"
            ),
            "alive": alive,
            "stage": _identifier(raw_actor.get("stage"), f"actor {actor_id} stage"),
            "body": {
                "stress": stress,
                "carry_capacity_u64": carry_capacity_u64,
            },
            "current_scene_id": current_scene_id,
            "current_action": None if action is None else deepcopy(dict(action)),
            "pending_move": pending_move,
        }

    object_records = {
        object_id: _object_record(
            state,
            object_id=object_id,
            actors=actors,
            locations=locations,
            spaces=spaces,
        )
        for object_id in sorted(objects)
    }
    expression_records = _expression_records(
        context,
        state,
        actors=actors,
        locations=locations,
        spaces=spaces,
        event_index=event_index,
    )

    actor_ids_by_scene = {scene_id: [] for scene_id in context.scene_ids}
    for actor_id, record in actor_records.items():
        if record["alive"]:
            actor_ids_by_scene[record["current_scene_id"]].append(actor_id)
    object_ids_by_scene = {scene_id: [] for scene_id in context.scene_ids}
    for object_id, record in object_records.items():
        object_ids_by_scene[record["current_scene_id"]].append(object_id)

    portal_by_space: dict[str, str] = {}
    for space_id, raw_space in spaces.items():
        portal_by_space[space_id] = raw_space["portal_object_id"]

    scene_records: dict[str, dict[str, Any]] = {}
    for location_id, raw_location in locations.items():
        exits = [
            {
                "exit_id": directed_edge_id(location_id, neighbor_id),
                "to_scene_id": neighbor_id,
                "exit_kind": "movement",
                "required_work_u64": context.default_edge_work_u64,
                "portal_object_id": None,
            }
            for neighbor_id in raw_location["neighbors"]
        ]
        for space_id, raw_space in spaces.items():
            if raw_space["parent_location_id"] != location_id:
                continue
            exits.append(
                {
                    "exit_id": directed_edge_id(location_id, space_id),
                    "to_scene_id": space_id,
                    "exit_kind": "portal",
                    "required_work_u64": 0,
                    "portal_object_id": portal_by_space[space_id],
                }
            )
        scene_records[location_id] = {
            "scene_id": location_id,
            "display_name": _identifier(
                raw_location.get("name"), f"location {location_id} display_name"
            ),
            "scene_type": context.scene_types[location_id],
            "parent_scene_id": None,
            "exits": sorted(
                exits,
                key=lambda item: (
                    item["exit_kind"],
                    item["to_scene_id"],
                    item["exit_id"],
                ),
            ),
            "occupant_actor_ids": sorted(actor_ids_by_scene[location_id]),
            "object_ids": sorted(object_ids_by_scene[location_id]),
        }
    for space_id, raw_space in spaces.items():
        parent_id = raw_space["parent_location_id"]
        scene_records[space_id] = {
            "scene_id": space_id,
            "display_name": _identifier(
                raw_space.get("display_name"), f"space {space_id} display_name"
            ),
            "scene_type": context.scene_types[space_id],
            "parent_scene_id": parent_id,
            "exits": [
                {
                    "exit_id": directed_edge_id(space_id, parent_id),
                    "to_scene_id": parent_id,
                    "exit_kind": "portal",
                    "required_work_u64": 0,
                    "portal_object_id": portal_by_space[space_id],
                }
            ],
            "occupant_actor_ids": sorted(actor_ids_by_scene[space_id]),
            "object_ids": sorted(object_ids_by_scene[space_id]),
        }
    _require(
        set(scene_records) == set(context.scene_ids),
        "projected scenes differ from the validated scene catalog",
    )
    return {
        "scene": scene_records,
        "actor": actor_records,
        "object": object_records,
        "public_expression": expression_records,
    }


def _empty_entity_projection() -> dict[str, dict[str, dict[str, Any]]]:
    return {entity_type: {} for entity_type in _ENTITY_ORDER}


def _entity_changes(
    before: Mapping[str, Mapping[str, Mapping[str, Any]]],
    after: Mapping[str, Mapping[str, Mapping[str, Any]]],
    *,
    redacted_actor_id: str | None,
) -> list[dict[str, Any]]:
    changes: list[dict[str, Any]] = []
    for entity_type in _ENTITY_ORDER:
        before_records = before[entity_type]
        after_records = after[entity_type]
        for entity_id in sorted(set(before_records) | set(after_records)):
            if entity_type == "actor" and entity_id == redacted_actor_id:
                continue
            before_record = before_records.get(entity_id)
            after_record = after_records.get(entity_id)
            if before_record == after_record:
                continue
            changes.append(
                {
                    "entity_type": entity_type,
                    "entity_id": entity_id,
                    "before": None if before_record is None else deepcopy(dict(before_record)),
                    "after": None if after_record is None else deepcopy(dict(after_record)),
                }
            )
    return changes


def _direct_reason(event: Mapping[str, Any]) -> str | None:
    payload = event.get("payload")
    if not isinstance(payload, Mapping):
        return None
    for field in ("reason", "physical_feasibility_reason"):
        value = payload.get(field)
        if isinstance(value, str) and value:
            return value
    return None


def _event_reason(
    event: Mapping[str, Any],
    event_index: Mapping[str, Mapping[str, Any]],
) -> str | None:
    direct = _direct_reason(event)
    if direct is not None:
        return direct
    pending = list(event.get("parent_event_ids", ()))
    visited: set[str] = set()
    while pending:
        parent_id = pending.pop(0)
        if parent_id in visited:
            continue
        visited.add(parent_id)
        parent = event_index.get(parent_id)
        if parent is None or parent.get("scope") != "world":
            continue
        inherited = _direct_reason(parent)
        if inherited is not None:
            return inherited
        pending.extend(parent.get("parent_event_ids", ()))
    return None


def _event_scene_id(
    event: Mapping[str, Any],
    after_entities: Mapping[str, Mapping[str, Mapping[str, Any]]],
    state: Mapping[str, Any],
) -> str | None:
    actor_id = event.get("actor_id")
    actor = after_entities["actor"].get(actor_id)
    if actor is not None:
        return actor["current_scene_id"]
    payload = event.get("payload")
    if isinstance(payload, Mapping):
        signal_id = payload.get("signal_id")
        expression = after_entities["public_expression"].get(signal_id)
        if expression is not None:
            return expression["current_scene_id"]
        object_id = payload.get("object_id")
        if object_id is None and isinstance(payload.get("object"), Mapping):
            object_id = payload["object"].get("object_id")
        object_record = after_entities["object"].get(object_id)
        if object_record is not None:
            return object_record["current_scene_id"]
        seeded_actor = payload.get("actor")
        if isinstance(seeded_actor, Mapping):
            seeded_record = after_entities["actor"].get(seeded_actor.get("actor_id"))
            if seeded_record is not None:
                return seeded_record["current_scene_id"]
        space = payload.get("space")
        if isinstance(space, Mapping) and space.get("space_id") in after_entities["scene"]:
            return space["space_id"]
        space_id = payload.get("space_id")
        if space_id in after_entities["scene"]:
            return space_id
    location_id = event.get("location_id")
    if location_id in after_entities["scene"]:
        return location_id
    # A signal can be expired at this step and therefore absent from the
    # active expression map while retaining its authoritative world context.
    if isinstance(payload, Mapping) and payload.get("signal_id") in state.get("signals", {}):
        signal = state["signals"][payload["signal_id"]]
        return signal.get("space_id") or signal.get("location_id")
    return None


def _parent_summary(
    event: Mapping[str, Any],
    *,
    actor_id: str | None,
    actor: Mapping[str, Any] | None,
    scene_id: str | None,
    scene: Mapping[str, Any] | None,
    reason: str | None,
) -> dict[str, Any]:
    return {
        "event_id": event["event_id"],
        "sequence": event["sequence"],
        "world_step": event["tick"],
        "phase": event["phase"],
        "kind": event["kind"],
        "actor_id": actor_id,
        "scene_id": scene_id,
        "scope": "world",
        "actor": None if actor is None else deepcopy(dict(actor)),
        "scene": None if scene is None else deepcopy(dict(scene)),
        "reason": reason,
    }


def _event_dto(
    event: Mapping[str, Any],
    *,
    before_entities: Mapping[str, Mapping[str, Mapping[str, Any]]],
    after_entities: Mapping[str, Mapping[str, Mapping[str, Any]]],
    after_state: Mapping[str, Any],
    event_index: Mapping[str, Mapping[str, Any]],
    parent_summaries: Mapping[str, Mapping[str, Any]],
    hidden_sender_event_ids: frozenset[str],
) -> tuple[dict[str, Any], dict[str, Any]]:
    redacted = event["event_id"] in hidden_sender_event_ids
    raw_actor_id = event.get("actor_id")
    public_actor_id = None if redacted else raw_actor_id
    actor = None if redacted else after_entities["actor"].get(raw_actor_id)
    scene_id = _event_scene_id(event, after_entities, after_state)
    scene = after_entities["scene"].get(scene_id)
    public_parent_ids: list[str] = []
    public_parents: list[dict[str, Any]] = []
    for parent_id in event.get("parent_event_ids", ()):
        parent = event_index.get(parent_id)
        if parent is None:
            raise ContractViolation(f"event {event['event_id']} has a dangling parent")
        if (
            parent.get("scope") != "world"
            or parent.get("kind") not in _PUBLIC_GAME_EVENT_KINDS
        ):
            continue
        summary = parent_summaries.get(parent_id)
        _require(
            summary is not None,
            f"event {event['event_id']} public parent summary is unavailable",
        )
        public_parent_ids.append(parent_id)
        public_parents.append(deepcopy(dict(summary)))
    reason = _event_reason(event, event_index)
    redacted_actor_id = (
        raw_actor_id
        if redacted and isinstance(raw_actor_id, str) and raw_actor_id in after_entities["actor"]
        else None
    )
    changes = _entity_changes(
        before_entities,
        after_entities,
        redacted_actor_id=redacted_actor_id,
    )
    dto = {
        "event_id": event["event_id"],
        "sequence": event["sequence"],
        "world_step": event["tick"],
        "phase": event["phase"],
        "kind": event["kind"],
        "actor_id": public_actor_id,
        "scene_id": scene_id,
        "scope": "world",
        "parent_event_ids": public_parent_ids,
        "actor": None if actor is None else deepcopy(dict(actor)),
        "scene": None if scene is None else deepcopy(dict(scene)),
        "payload": {
            "reason": reason,
            "parent_events": public_parents,
            "hidden_parent_count": len(event.get("parent_event_ids", ()))
            - len(public_parent_ids),
            "changes": changes,
        },
    }
    summary = _parent_summary(
        event,
        actor_id=public_actor_id,
        actor=actor,
        scene_id=scene_id,
        scene=scene,
        reason=reason,
    )
    return dto, summary


def project_game_snapshot(
    *,
    run_id: str,
    config: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
    selected_scene_id: str | None = None,
) -> dict[str, Any]:
    """Return one exact ``mcsk-game-read-v1`` snapshot."""

    _public_id(run_id, "run_id")
    context = _projection_context(config)
    _validate_event_prefix(events, state)
    event_index = {event["event_id"]: event for event in events}
    hidden_sender_event_ids = _hidden_sender_lineage(events)
    actions = _actions_for_events(events, hidden_sender_event_ids)
    entities = _entity_projection(context, state, actions, event_index)
    _require(
        selected_scene_id is None
        or (isinstance(selected_scene_id, str) and bool(selected_scene_id)),
        "selected_scene_id must be null or a non-empty string",
    )
    if selected_scene_id is not None:
        _public_id(selected_scene_id, "selected_scene_id")
    if selected_scene_id is None:
        selected_scene_id = sorted(entities["scene"])[0]
    if selected_scene_id is not None and selected_scene_id not in entities["scene"]:
        raise KeyError(selected_scene_id)
    return {
        "schema_version": GAME_READ_SCHEMA_VERSION,
        "projection_version": GAME_PROJECTION_VERSION,
        "run_id": run_id,
        "as_of_world_step": state["tick"],
        "head_sequence": events[-1]["sequence"],
        "head_event_id": events[-1]["event_id"],
        "state_hash": sha256_json(state),
        "selected_scene_id": selected_scene_id,
        "scenes": [
            deepcopy(entities["scene"][scene_id])
            for scene_id in sorted(entities["scene"])
        ],
        "actors": [
            deepcopy(entities["actor"][actor_id])
            for actor_id in sorted(entities["actor"])
        ],
        "objects": [
            deepcopy(entities["object"][object_id])
            for object_id in sorted(entities["object"])
        ],
        "public_expressions": [
            deepcopy(entities["public_expression"][expression_id])
            for expression_id in sorted(entities["public_expression"])
        ],
    }


def project_game_events(
    *,
    run_id: str,
    config: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    after_sequence: int = 0,
    limit: int = 100,
) -> dict[str, Any]:
    """Return a raw-sequence cursor page of transformed public world events."""

    _public_id(run_id, "run_id")
    _require(
        isinstance(after_sequence, int)
        and not isinstance(after_sequence, bool)
        and after_sequence >= 0,
        "after_sequence must be a non-negative integer",
    )
    _u64(after_sequence, "after_sequence")
    _require(
        isinstance(limit, int)
        and not isinstance(limit, bool)
        and 1 <= limit <= MAX_GAME_EVENT_LIMIT,
        f"limit must be between 1 and {MAX_GAME_EVENT_LIMIT}",
    )
    context = _projection_context(config)
    _require(bool(events), "game read requires a non-empty event ledger")
    for expected_sequence, event in enumerate(events):
        _require(isinstance(event, Mapping), "game read event ledger contains a non-object")
        _public_id(event.get("event_id"), "event_id")
        _require(
            event.get("sequence") == expected_sequence,
            "game read event ledger must have contiguous zero-based sequences",
        )
        _u64(event.get("sequence"), "event sequence")
        _u64(event.get("tick"), "event world step")
        _public_id(event.get("actor_id"), "event actor_id")
        for parent_event_id in event.get("parent_event_ids", ()):
            _public_id(parent_event_id, "parent_event_id")
        if event.get("scope") == "world":
            _require(
                event.get("kind") in _PUBLIC_GAME_EVENT_KINDS,
                f"world event kind is not allowed by game read: {event.get('kind')}",
            )
    raw_head_sequence = events[-1].get("sequence")
    _require(
        isinstance(raw_head_sequence, int)
        and not isinstance(raw_head_sequence, bool)
        and raw_head_sequence >= 0,
        "game read event head sequence is invalid",
    )
    _u64(raw_head_sequence, "raw head sequence")
    if after_sequence > raw_head_sequence:
        raise ContractViolation(
            f"after_sequence {after_sequence} is beyond raw head {raw_head_sequence}"
        )

    head_reducer = StateReducer.replay(events)
    head_state = head_reducer.snapshot()
    _validate_event_prefix(events, head_state)
    event_index = {event["event_id"]: event for event in events}
    hidden_sender_event_ids = _hidden_sender_lineage(events)
    head_actions = _actions_for_events(events, hidden_sender_event_ids)
    # Validate all public mappings and every run-used expression form even if
    # this page stops before the raw head.
    _entity_projection(context, head_state, head_actions, event_index)

    reducer = StateReducer()
    actions: dict[str, dict[str, Any]] = {}
    parent_summaries: dict[str, dict[str, Any]] = {}
    page: list[dict[str, Any]] = []
    next_sequence = after_sequence
    for event in events:
        sequence = event["sequence"]
        if reducer.state is None:
            before_entities = _empty_entity_projection()
        elif event["scope"] == "world":
            before_entities = _entity_projection(
                context,
                reducer.snapshot(),
                actions,
                event_index,
            )
        else:
            before_entities = _empty_entity_projection()

        reducer.apply(event)
        _update_action(actions, event, hidden_sender_event_ids)
        if event["scope"] == "world":
            after_state = reducer.snapshot()
            after_entities = _entity_projection(
                context,
                after_state,
                actions,
                event_index,
            )
            dto, summary = _event_dto(
                event,
                before_entities=before_entities,
                after_entities=after_entities,
                after_state=after_state,
                event_index=event_index,
                parent_summaries=parent_summaries,
                hidden_sender_event_ids=hidden_sender_event_ids,
            )
            parent_summaries[event["event_id"]] = summary
        else:
            dto = None

        if sequence <= after_sequence:
            continue
        next_sequence = sequence
        if dto is not None:
            page.append(dto)
            if len(page) == limit:
                break

    return {
        "schema_version": GAME_READ_SCHEMA_VERSION,
        "projection_version": GAME_PROJECTION_VERSION,
        "run_id": run_id,
        "after_sequence": after_sequence,
        "next_sequence": next_sequence,
        "head_sequence": raw_head_sequence,
        "head_world_step": events[-1]["tick"],
        "head_state_hash": sha256_json(head_state),
        "has_more": next_sequence < raw_head_sequence,
        "events": page,
    }


__all__ = [
    "GAME_PROJECTION_VERSION",
    "GAME_READ_SCHEMA_VERSION",
    "MAX_GAME_EVENT_LIMIT",
    "project_game_events",
    "project_game_snapshot",
]
