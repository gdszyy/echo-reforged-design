"""Pure event reducer and deterministic state snapshots."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Iterable, Mapping

from .canonical import sha256_json
from .contracts import validate_event_shape
from .errors import ContractViolation, ReplayViolation
from .model import WORLD_STEP_RUNTIME_MODE
from .movement import (
    WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
    MoveProgressResult,
    MovementValidationError,
    PendingMove,
    compute_move_progress,
    directed_edge_id,
)


WORLD_STEP_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v3"
_PENDING_MOVE_FIELDS = frozenset(
    {
        "edge_id",
        "from_scene_id",
        "to_scene_id",
        "progress_work_u64",
        "required_work_u64",
        "started_at_world_step",
        "last_progress_world_step",
    }
)
_MOVEMENT_RESULT_FIELDS = frozenset(
    {
        "status",
        "edge_id",
        "from_scene_id",
        "to_scene_id",
        "required_work_u64",
        "previous_progress_work_u64",
        "requested_work_u64",
        "applied_work_u64",
        "discarded_work_u64",
        "next_progress_work_u64",
        "remaining_work_u64",
        "completed",
        "next_current_scene_id",
        "next_pending_move",
    }
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _is_world_step_state(state: Mapping[str, Any]) -> bool:
    return state.get("schema_version") == WORLD_STEP_STATE_SCHEMA_VERSION


def _validated_pending_move(
    state: Mapping[str, Any],
    actor: Mapping[str, Any],
    value: Any,
) -> PendingMove:
    _require(
        isinstance(value, Mapping) and frozenset(value) == _PENDING_MOVE_FIELDS,
        "pending movement fields are invalid",
    )
    try:
        pending = PendingMove.from_mapping(value)
        expected_edge_id = directed_edge_id(
            pending.from_scene_id,
            pending.to_scene_id,
        )
    except MovementValidationError as exc:
        raise ContractViolation(f"pending movement is invalid: {exc}") from exc
    _require(
        pending.edge_id == expected_edge_id,
        "pending movement edge identity is not deterministic",
    )
    _require(
        actor["location_id"] == pending.from_scene_id,
        "pending movement origin differs from the actor location",
    )
    _require(
        actor.get("space_id") is None,
        "pending movement actor must remain outside enclosed space",
    )
    source = state["locations"].get(pending.from_scene_id)
    _require(source is not None, "pending movement origin is unknown")
    _require(
        pending.to_scene_id in source["neighbors"],
        "pending movement destination is not adjacent",
    )
    return pending


def _recompute_movement_result(
    state: Mapping[str, Any],
    actor: Mapping[str, Any],
    value: Any,
    *,
    world_step: int,
) -> MoveProgressResult:
    _require(
        isinstance(value, Mapping) and frozenset(value) == _MOVEMENT_RESULT_FIELDS,
        "movement result fields are invalid",
    )
    pending_value = actor.get("pending_move")
    if pending_value is not None:
        _validated_pending_move(state, actor, pending_value)
    try:
        expected_edge_id = directed_edge_id(
            value["from_scene_id"],
            value["to_scene_id"],
        )
        _require(
            value["edge_id"] == expected_edge_id,
            "movement result edge identity is not deterministic",
        )
        computed = compute_move_progress(
            current_scene_id=actor["location_id"],
            to_scene_id=value["to_scene_id"],
            edge_id=value["edge_id"],
            required_work=value["required_work_u64"],
            effective_mobility=value["requested_work_u64"],
            adjacent_scene_ids=state["locations"][actor["location_id"]]["neighbors"],
            world_step=world_step,
            pending_move=pending_value,
        )
    except MovementValidationError as exc:
        raise ContractViolation(f"movement result is invalid: {exc}") from exc
    _require(
        computed.to_dict() == dict(value),
        "movement result differs from deterministic recomputation",
    )
    return computed


def _actor_private_shell(*, include_decision_profile: bool = True) -> dict[str, Any]:
    shell = {
        "known_world_event_ids": [],
        "observations": [],
        "beliefs": {},
        "memory_event_ids": [],
        "m_perceived_source_events": [],
        "m_memory_events": [],
        "m_cause_records": [],
        "consumed_signal_ids": [],
        "last_decision": None,
        "interpretation_event_ids": [],
        "known_expressions": [],
        "practice_memories": {},
        "practice_source_heads": {},
        "practice_source_history": [],
        "claim_versions": {},
        "claim_heads": {},
        "response_expectations": {},
        "expectation_heads": {},
        "prepared_actions": [],
        "stances": {},
        "stance_heads": {},
    }
    if include_decision_profile:
        shell.update(
            {
                "decision_profile": None,
                "decision_profile_event_id": None,
            }
        )
    return shell


def _physical_context_for_location(
    state: Mapping[str, Any], location: Mapping[str, Any]
) -> tuple[str, str | None, str | None]:
    seen: set[str] = set()
    current = location
    while current["kind"] == "inside_object":
        object_id = current["id"]
        _require(object_id not in seen, "object containment cycle encountered")
        seen.add(object_id)
        current = state["objects"][object_id]["location"]
    if current["kind"] == "carried_by_actor":
        actor = state["actors"][current["id"]]
        return actor["location_id"], actor.get("space_id"), current["id"]
    if current["kind"] == "inside_space":
        space = state["spaces"][current["id"]]
        return space["parent_location_id"], current["id"], None
    return current["id"], None, None


def _carrier_for_location(state: Mapping[str, Any], location: Mapping[str, Any]) -> str | None:
    return _physical_context_for_location(state, location)[2]


def _object_total_mass(state: Mapping[str, Any], object_id: str) -> int:
    item = state["objects"][object_id]
    return item["mass_u64"] + sum(
        _object_total_mass(state, child_id)
        for child_id, child in state["objects"].items()
        if child["location"] == {"kind": "inside_object", "id": object_id}
    )


def _carried_mass(state: Mapping[str, Any], actor_id: str) -> int:
    actor = state["actors"][actor_id]
    fungible = sum(state["accounts"][actor["account_id"]]["balances"].values())
    objects = sum(
        _object_total_mass(state, object_id)
        for object_id, item in state.get("objects", {}).items()
        if item["location"] == {"kind": "carried_by_actor", "id": actor_id}
    )
    return fungible + objects


def _blocked_targets(state: Mapping[str, Any], actor_id: str) -> list[str]:
    return sorted(
        target_id
        for target_id, blocker_actor_id in state.get("body_blocks", {}).items()
        if blocker_actor_id == actor_id
    )


def _object_subtree_ids(state: Mapping[str, Any], object_id: str) -> set[str]:
    result = {object_id}
    changed = True
    while changed:
        changed = False
        for child_id, child in state.get("objects", {}).items():
            if (
                child_id not in result
                and child["location"]["kind"] == "inside_object"
                and child["location"]["id"] in result
            ):
                result.add(child_id)
                changed = True
    return result


def _actor_carried_object_ids(state: Mapping[str, Any], actor_id: str) -> set[str]:
    return {
        object_id
        for object_id, item in state.get("objects", {}).items()
        if _carrier_for_location(state, item["location"]) == actor_id
    }


def _external_motion_blockers(
    state: Mapping[str, Any], actor_id: str, moving_object_ids: set[str]
) -> list[str]:
    return sorted(
        target_id
        for target_id, blocker_actor_id in state.get("body_blocks", {}).items()
        if target_id in moving_object_ids and blocker_actor_id != actor_id
    )


def _actor_motion_release_targets(state: Mapping[str, Any], actor_id: str) -> list[str]:
    carried = _actor_carried_object_ids(state, actor_id)
    return sorted(
        target_id
        for target_id, blocker_actor_id in state.get("body_blocks", {}).items()
        if blocker_actor_id == actor_id or target_id in carried
    )


def _object_motion_release_targets(state: Mapping[str, Any], object_id: str) -> list[str]:
    moving = _object_subtree_ids(state, object_id)
    return sorted(target_id for target_id in state.get("body_blocks", {}) if target_id in moving)


def _actor_can_reach_object(
    state: Mapping[str, Any], actor: Mapping[str, Any], item: Mapping[str, Any]
) -> bool:
    target_location, target_space, _ = _physical_context_for_location(state, item["location"])
    if actor["location_id"] != target_location:
        return False
    if item["object_kind"] != "portal":
        return actor.get("space_id") == target_space
    attached_spaces = {
        space_id
        for space_id, space in state["spaces"].items()
        if space["portal_object_id"] == item["object_id"]
    }
    return actor.get("space_id") is None or actor.get("space_id") in attached_spaces


def _object_is_accessible_to_actor(
    state: Mapping[str, Any], actor: Mapping[str, Any], object_id: str
) -> bool:
    item = state["objects"].get(object_id)
    if item is None or not _actor_can_reach_object(state, actor, item):
        return False
    current_id = object_id
    seen: set[str] = set()
    while True:
        _require(current_id not in seen, "object containment cycle encountered")
        seen.add(current_id)
        blocker = state.get("body_blocks", {}).get(current_id)
        if blocker is not None and blocker != actor["actor_id"]:
            return False
        location = state["objects"][current_id]["location"]
        if location["kind"] != "inside_object":
            return True
        container = state["objects"][location["id"]]
        if container["object_kind"] != "container" or container["locked"] or not container["open"]:
            return False
        current_id = container["object_id"]


def _object_visible_from_context(
    state: Mapping[str, Any], object_id: str, location_id: str, space_id: str | None
) -> bool:
    item = state.get("objects", {}).get(object_id)
    if item is None:
        return False
    if item["object_kind"] == "portal":
        attached = {
            candidate_space_id
            for candidate_space_id, candidate_space in state.get("spaces", {}).items()
            if candidate_space["portal_object_id"] == object_id
        }
        return (
            item["location"] == {"kind": "at_location", "id": location_id}
            and (space_id is None or space_id in attached)
        )
    target_location, target_space, _ = _physical_context_for_location(state, item["location"])
    if target_location != location_id or target_space != space_id:
        return False
    current_id = object_id
    seen: set[str] = set()
    while state["objects"][current_id]["location"]["kind"] == "inside_object":
        _require(current_id not in seen, "object containment cycle encountered")
        seen.add(current_id)
        container_id = state["objects"][current_id]["location"]["id"]
        container = state["objects"][container_id]
        if container["object_kind"] != "container" or container["locked"] or not container["open"]:
            return False
        current_id = container_id
    return True


def _event_visible_from_context(
    state: Mapping[str, Any],
    actor_id: str,
    event: Mapping[str, Any],
    location_id: str,
    space_id: str | None,
) -> bool:
    if event["scope"] != "world":
        return False
    if event["kind"] == "world_initialized":
        # The root is only a causal anchor; its full payload is never copied
        # into an actor projection.
        return True
    if event["kind"] == "actor_moved":
        return space_id is None and location_id in {
            event["payload"].get("from_location_id"),
            event["payload"].get("to_location_id"),
        }
    payload = event["payload"]
    if event["kind"] == "resource_transferred":
        observer = state.get("actors", {}).get(actor_id)
        if observer is not None and observer.get("account_id") in {
            payload.get("source_account_id"),
            payload.get("destination_account_id"),
        }:
            return True
    if event["kind"] == "body_state_changed" and payload.get("actor_id") == actor_id:
        return True
    if event["kind"] in {"actor_grew", "actor_died"} and payload.get("actor_id") == actor_id:
        return True
    if event["kind"] == "actor_born":
        born = payload.get("actor")
        if isinstance(born, Mapping) and born.get("actor_id") == actor_id:
            return True
    if event["location_id"] is not None and event["location_id"] != location_id:
        return False
    if event["kind"] == "resource_transferred":
        return space_id is None
    if event["kind"] == "physical_actor_seeded":
        seeded = payload.get("actor")
        return isinstance(seeded, Mapping) and seeded.get("actor_id") == actor_id
    if event["kind"] == "actor_space_changed":
        return space_id in {payload.get("from_space_id"), payload.get("to_space_id")}
    if event["kind"] == "physical_space_seeded":
        seeded_space = payload.get("space")
        return isinstance(seeded_space, Mapping) and space_id in {None, seeded_space.get("space_id")}
    if event["kind"] == "physical_object_seeded":
        item = payload.get("object")
        return isinstance(item, Mapping) and _object_visible_from_context(
            state, str(item.get("object_id", "")), location_id, space_id
        )
    if event["kind"] in {"object_relocated", "object_state_changed", "body_block_changed"}:
        object_id = payload.get("object_id", payload.get("target_id"))
        return isinstance(object_id, str) and _object_visible_from_context(
            state, object_id, location_id, space_id
        )
    if "space_id" in payload:
        return payload.get("space_id") == space_id
    return space_id is None


def _actor_context_before_sequence(
    state: Mapping[str, Any],
    events_by_id: Mapping[str, Mapping[str, Any]],
    actor_id: str,
    sequence: int,
) -> tuple[str, str | None] | None:
    location_id: str | None = None
    space_id: str | None = None
    for candidate in events_by_id.values():
        if candidate["sequence"] >= sequence:
            break
        if candidate["kind"] == "world_initialized":
            seeded = next(
                (
                    actor
                    for actor in candidate["payload"].get("actors", [])
                    if actor.get("actor_id") == actor_id
                ),
                None,
            )
            if seeded is not None:
                location_id = seeded.get("location_id")
                space_id = seeded.get("space_id")
        elif candidate["kind"] == "physical_actor_seeded":
            seeded = candidate["payload"].get("actor")
            if isinstance(seeded, Mapping) and seeded.get("actor_id") == actor_id:
                location_id = seeded.get("location_id")
                space_id = seeded.get("space_id")
        elif candidate["actor_id"] == actor_id and candidate["kind"] == "actor_moved":
            location_id = candidate["payload"].get("to_location_id")
            space_id = None
        elif candidate["actor_id"] == actor_id and candidate["kind"] == "actor_space_changed":
            location_id = candidate["location_id"] or location_id
            space_id = candidate["payload"].get("to_space_id")
        elif candidate["kind"] == "actor_born":
            born = candidate["payload"].get("actor")
            if isinstance(born, Mapping) and born.get("actor_id") == actor_id:
                location_id = born.get("location_id")
                space_id = born.get("space_id")
    if not isinstance(location_id, str):
        return None
    return location_id, space_id


def _projection_contains_forbidden_world_bookkeeping(value: Any) -> bool:
    if isinstance(value, Mapping):
        if set(value).intersection({"custodian_actor_id", "key_object_id", "sender_actor_id"}):
            return True
        return any(_projection_contains_forbidden_world_bookkeeping(item) for item in value.values())
    if isinstance(value, list):
        return any(_projection_contains_forbidden_world_bookkeeping(item) for item in value)
    return False


def _validate_civilization_projection_schema(
    payload: Mapping[str, Any],
    *,
    world_step: bool,
) -> None:
    projection = payload.get("projection")
    _require(isinstance(projection, Mapping), "civilization observation projection is invalid")
    mode = payload.get("perception_mode")
    allowed_by_mode = {
        "local_direct_or_received_signal": {
            "actor_id",
            "location_id",
            "own_food",
            "own_ore",
            "local_accessible_food",
            "local_accessible_ore",
            "own_stress",
            "nearby_dependents_without_food",
            "current_signal",
        },
        "direct_practice_source_contact": {
            "source_ref",
            "source_kind",
            "visible_mark_tokens",
            "carrier_context",
            "observed_kind",
            "observable_payload",
            "revision_response",
        },
        "direct_target_inspection": {"target", "physical_state", "occupant_actor_ids"},
        "observed_concrete_response": {"target", "observed_response_event_ids"},
        "current_physical_situation": {
            "cue",
            "actor_location_id",
            "actor_space_id",
            "carried_mass_u64",
            "carry_capacity_u64",
            "target_object_id",
            "target_object",
            "resolved_context",
            "physically_accessible",
            "access_reason",
            "access_obstruction_object",
            "body_blocker_actor_id",
            "destination",
            "target_space",
            "portal",
            "occupant_actor_ids",
            "destination_location_id",
            "adjacent",
            "prepared_physical_form",
            "current_signal",
        },
    }
    allowed = allowed_by_mode.get(mode)
    if allowed is not None and world_step and mode == "local_direct_or_received_signal":
        allowed = allowed | {"pending_move"}
    _require(allowed is not None and set(projection).issubset(allowed), "civilization projection fields are invalid")
    _require(
        not _projection_contains_forbidden_world_bookkeeping(projection),
        "civilization projection exposes non-visible world bookkeeping",
    )


def _commitment_matches_decision_target(
    state: Mapping[str, Any], commitment: Mapping[str, Any]
) -> bool:
    target = commitment.get("decision_target")
    if target is None:
        return True
    if not isinstance(target, Mapping) or set(target) != {"kind", "id"}:
        return False
    target_id = target["id"]
    cue_kind = target["kind"]
    operation = commitment.get("operation")
    if operation in {"emit_signal", "remain"}:
        return True
    if operation in {"pick_up_object", "place_object", "open_object", "close_object", "lock_object", "unlock_object"}:
        object_id = commitment.get("object_id")
        if cue_kind in {"space_entry", "space_exit", "signal_response"}:
            space = state.get("spaces", {}).get(target_id)
            return space is not None and object_id == space["portal_object_id"]
        return object_id == target_id
    if operation in {"enter_space", "exit_space"}:
        return commitment.get("space_id") == target_id
    if operation == "move_location":
        return commitment.get("to_location_id") == target_id
    if operation in {"set_body_block", "clear_body_block"}:
        expected = target_id
        if cue_kind == "signal_response":
            space = state.get("spaces", {}).get(target_id)
            if space is None:
                return False
            expected = space["portal_object_id"]
        return commitment.get("target_id") == expected
    return False


def _account_is_reachable(
    state: Mapping[str, Any], actor: Mapping[str, Any], account: Mapping[str, Any]
) -> bool:
    if account["account_kind"] == "sink":
        return True
    if account["account_kind"] == "actor":
        account_actor = state["actors"].get(account["owner_id"])
        return (
            account_actor is not None
            and account_actor["alive"]
            and account_actor["location_id"] == actor["location_id"]
            and account_actor.get("space_id") == actor.get("space_id")
        )
    return (
        actor.get("space_id") is None
        and account.get("location_id") == actor["location_id"]
    )


def _account_physical_context(
    state: Mapping[str, Any], account: Mapping[str, Any]
) -> dict[str, Any]:
    if account["account_kind"] == "sink":
        return {"kind": "sink", "location_id": None, "space_id": None}
    if account["account_kind"] == "actor":
        owner = state["actors"][account["owner_id"]]
        return {
            "kind": "actor_body",
            "location_id": owner["location_id"],
            "space_id": owner.get("space_id"),
        }
    return {
        "kind": "ambient_account",
        "location_id": account["location_id"],
        "space_id": None,
    }


def _release_declared_body_blocks(
    state: dict[str, Any], expected: list[str], declared: Any, event_id: str
) -> None:
    _require(
        isinstance(declared, list)
        and all(isinstance(target_id, str) for target_id in declared)
        and declared == expected,
        "released body block targets do not match the physical motion",
    )
    for target_id in declared:
        state["body_blocks"].pop(target_id, None)
        state["last_fact_by_object"][target_id] = event_id


class StateReducer:
    """Applies validated events; it has no clock, random source, or I/O."""

    def __init__(self) -> None:
        self.state: dict[str, Any] | None = None
        self.last_sequence = -1
        self._events_by_id: dict[str, dict[str, Any]] = {}
        self._actor_context_history: dict[str, list[tuple[int, str, str | None]]] = {}

    def apply(self, event: Mapping[str, Any]) -> None:
        validate_event_shape(event)
        if event["sequence"] != self.last_sequence + 1:
            raise ReplayViolation("state reducer received a non-contiguous sequence")
        kind = event["kind"]
        payload = event["payload"]
        if kind == "world_initialized":
            self._initialize(payload)
        else:
            _require(self.state is not None, "world must be initialized before other events")
            _require(event["tick"] >= self.state["tick"], "state time cannot move backwards")
            self.state["tick"] = event["tick"]
            self.state["cycle"] = event["cycle"]
            handler = getattr(self, f"_apply_{kind}", None)
            if handler is not None:
                handler(event)
        self.last_sequence = event["sequence"]
        self._events_by_id[event["event_id"]] = deepcopy(dict(event))
        self._record_actor_context(event)
        assert self.state is not None
        self.state["journal_head_event_id"] = event["event_id"]
        self.state["journal_head_hash"] = event["event_hash"]
        # Callers that need an immutable view must request snapshot() explicitly.
        # Avoiding a full deep copy for every event keeps long deterministic runs
        # linear instead of repeatedly copying the growing private histories.

    def _record_actor_context(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        actor_ids: list[str] = []
        if event["kind"] == "world_initialized":
            actor_ids = sorted(self.state["actors"])
        elif event["kind"] == "physical_actor_seeded":
            seeded = event["payload"].get("actor")
            if isinstance(seeded, Mapping) and isinstance(seeded.get("actor_id"), str):
                actor_ids = [seeded["actor_id"]]
        elif event["kind"] in {"actor_moved", "actor_space_changed"}:
            actor_ids = [event["actor_id"]]
        elif event["kind"] == "actor_born":
            born = event["payload"].get("actor")
            if isinstance(born, Mapping) and isinstance(born.get("actor_id"), str):
                actor_ids = [born["actor_id"]]
        for actor_id in actor_ids:
            actor = self.state["actors"].get(actor_id)
            if actor is None:
                continue
            record = (event["sequence"], actor["location_id"], actor.get("space_id"))
            history = self._actor_context_history.setdefault(actor_id, [])
            if not history or history[-1][1:] != record[1:]:
                history.append(record)

    def _context_before_sequence(
        self, actor_id: str, sequence: int
    ) -> tuple[str, str | None] | None:
        for record_sequence, location_id, space_id in reversed(
            self._actor_context_history.get(actor_id, [])
        ):
            if record_sequence < sequence:
                return location_id, space_id
        return None

    def _initialize(self, payload: Mapping[str, Any]) -> None:
        required = {"config_hash", "rules_hash", "actors", "locations", "accounts"}
        civilization_fields = {"objects", "spaces", "actor_spaces"}
        world_step_fields = civilization_fields | {"runtime_mode"}
        _require(
            frozenset(payload)
            in {
                frozenset(required),
                frozenset(required | civilization_fields),
                frozenset(required | world_step_fields),
            },
            "world_initialized payload fields are invalid",
        )
        has_civilization = "objects" in payload
        has_world_step = "runtime_mode" in payload
        if has_world_step:
            _require(
                has_civilization
                and payload["runtime_mode"] == WORLD_STEP_RUNTIME_MODE,
                "world-step root runtime mode is invalid",
            )
        actors: dict[str, Any] = {}
        private: dict[str, Any] = {}
        for actor in payload["actors"]:
            actor_id = actor["actor_id"]
            _require(actor_id not in actors, f"duplicate actor: {actor_id}")
            if has_world_step:
                _require(
                    "pending_move" in actor and actor["pending_move"] is None,
                    "world-step root actors must start without pending movement",
                )
            actors[actor_id] = deepcopy(actor)
            private[actor_id] = _actor_private_shell(
                include_decision_profile=has_civilization
            )
        locations = {item["location_id"]: deepcopy(item) for item in payload["locations"]}
        _require(len(locations) == len(payload["locations"]), "duplicate location")
        accounts = {item["account_id"]: deepcopy(item) for item in payload["accounts"]}
        _require(len(accounts) == len(payload["accounts"]), "duplicate resource account")
        for account in accounts.values():
            for amount in account["balances"].values():
                _require(isinstance(amount, int) and not isinstance(amount, bool) and amount >= 0, "invalid balance")
        self.state = {
            "schema_version": (
                WORLD_STEP_STATE_SCHEMA_VERSION
                if has_world_step
                else "mcsk-ecosystem-state-v2"
                if has_civilization
                else "mcsk-ecosystem-state-v1"
            ),
            "config_hash": payload["config_hash"],
            "rules_hash": payload["rules_hash"],
            "tick": 0,
            "cycle": 0,
            "actors": actors,
            "locations": locations,
            "accounts": accounts,
            "signals": {},
            "private": private,
            "last_fact_by_account": {},
            "last_fact_by_actor": {},
            "journal_head_event_id": None,
            "journal_head_hash": None,
        }
        if has_world_step:
            self.state["runtime_mode"] = payload["runtime_mode"]
        if has_civilization:
            objects = {item["object_id"]: deepcopy(item) for item in payload["objects"]}
            spaces = {item["space_id"]: deepcopy(item) for item in payload["spaces"]}
            _require(len(objects) == len(payload["objects"]), "duplicate physical object")
            _require(len(spaces) == len(payload["spaces"]), "duplicate physical space")
            _require(set(payload["actor_spaces"]).issubset(actors), "initial actor space references unknown actor")
            for actor_id, actor in actors.items():
                expected_space = payload["actor_spaces"].get(actor_id)
                _require(actor.get("space_id") == expected_space, "actor space state differs from root mapping")
                if expected_space is not None:
                    _require(expected_space in spaces, "actor space is unknown")
                    _require(actor["location_id"] == spaces[expected_space]["parent_location_id"], "actor space/location mismatch")
            self.state.update(
                {
                    "objects": objects,
                    "spaces": spaces,
                    "body_blocks": {},
                    "last_fact_by_object": {},
                    "last_fact_by_space": {},
                }
            )

    def _apply_time_advanced(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        _require(event["payload"] == {"to_tick": event["tick"]}, "invalid time_advanced payload")

    def _apply_resource_transferred(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        required = {
            "resource",
            "source_account_id",
            "destination_account_id",
            "amount",
            "source_before",
            "source_after",
            "destination_before",
            "destination_after",
            "operation_domain",
        }
        _require(set(payload) == required, "invalid resource_transferred fields")
        amount = payload["amount"]
        _require(isinstance(amount, int) and not isinstance(amount, bool) and amount > 0, "transfer amount must be positive")
        source = self.state["accounts"].get(payload["source_account_id"])
        destination = self.state["accounts"].get(payload["destination_account_id"])
        _require(source is not None and destination is not None, "unknown resource account")
        _require(source["account_id"] != destination["account_id"], "resource transfer endpoints must differ")
        event_actor = self.state["actors"].get(event["actor_id"])
        if "objects" in self.state and event_actor is not None:
            _require(event_actor["alive"], "resource transfer actor is unavailable")
            _require(event["location_id"] == event_actor["location_id"], "resource transfer location is not the actor context")
            _require(_account_is_reachable(self.state, event_actor, source), "resource source is outside the actor context")
            _require(_account_is_reachable(self.state, event_actor, destination), "resource destination is outside the actor context")
        elif "objects" in self.state:
            source_context = _account_physical_context(self.state, source)
            destination_context = _account_physical_context(self.state, destination)
            if source_context["kind"] != "sink" and destination_context["kind"] != "sink":
                _require(
                    source_context["location_id"] == destination_context["location_id"]
                    and source_context["space_id"] == destination_context["space_id"],
                    "system resource transfer crosses a physical enclosure boundary",
                )
            settlement = next(
                (
                    self._events_by_id[parent_id]
                    for parent_id in event["parent_event_ids"]
                    if self._events_by_id[parent_id]["kind"]
                    in {"environment_settled", "lifecycle_settled"}
                ),
                None,
            )
            _require(settlement is not None, "system resource transfer lacks its settlement context")
            if settlement["kind"] == "environment_settled":
                commitment = settlement["payload"].get("physical_commitment", {})
                _require(
                    commitment.get("source_context") == source_context
                    and commitment.get("destination_context") == destination_context,
                    "environment settlement account context differs from physical state",
                )
                expected_path = (
                    "local-material-to-sink"
                    if destination_context["kind"] == "sink"
                    else "sink-to-local-material"
                    if source_context["kind"] == "sink"
                    else "same-physical-context-relocation"
                )
                _require(
                    commitment.get("physical_path") == expected_path,
                    "environment settlement physical path is invalid",
                )
        resource = payload["resource"]
        source_value = source["balances"].get(resource, 0)
        destination_value = destination["balances"].get(resource, 0)
        _require(source_value == payload["source_before"], "source before-value mismatch")
        _require(destination_value == payload["destination_before"], "destination before-value mismatch")
        _require(source_value >= amount, "resource inventory cannot become negative")
        _require(payload["source_after"] == source_value - amount, "source after-value mismatch")
        _require(payload["destination_after"] == destination_value + amount, "destination after-value mismatch")
        if "objects" in self.state and destination["account_kind"] == "actor":
            destination_actor_id = destination["owner_id"]
            additional = amount if source["account_id"] != destination["account_id"] else 0
            _require(
                _carried_mass(self.state, destination_actor_id) + additional
                <= self.state["actors"][destination_actor_id]["carry_capacity_u64"],
                "resource transfer exceeds destination body capacity",
            )
        source["balances"][resource] = source_value - amount
        destination["balances"][resource] = destination_value + amount
        self.state["last_fact_by_account"][source["account_id"]] = event["event_id"]
        self.state["last_fact_by_account"][destination["account_id"]] = event["event_id"]

    def _apply_actor_moved(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        base_fields = {"actor_id", "from_location_id", "to_location_id", "operation_domain"}
        v2_fields = base_fields | {"released_body_block_target_ids"}
        v3_fields = v2_fields | {
            "movement_schema_version",
            "movement_result",
        }
        if _is_world_step_state(self.state):
            _require(set(payload) == v3_fields, "invalid world-step actor_moved fields")
            _require(
                payload["movement_schema_version"]
                == WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
                "unsupported movement schema version",
            )
        else:
            _require(
                frozenset(payload)
                in {frozenset(base_fields), frozenset(v2_fields)},
                "invalid actor_moved fields",
            )
        actor = self.state["actors"].get(payload["actor_id"])
        _require(actor is not None and actor["alive"], "only a living actor can move")
        _require(event["actor_id"] == payload["actor_id"], "actor move event cannot move another body")
        _require(actor["stage"] == "capable", "only a capable body can move between locations")
        _require(actor["location_id"] == payload["from_location_id"], "actor move source mismatch")
        _require(actor.get("space_id") is None, "actor must exit an enclosed space before moving location")
        _require(payload["to_location_id"] in self.state["locations"], "unknown move destination")
        _require(
            payload["to_location_id"] in self.state["locations"][payload["from_location_id"]]["neighbors"],
            "actor move destination is not adjacent",
        )
        _require(event["location_id"] == payload["to_location_id"], "actor move fact must be located at its destination")
        _require(
            self.state["accounts"][actor["account_id"]]["location_id"] == payload["from_location_id"],
            "actor inventory location is out of sync before movement",
        )
        if _is_world_step_state(self.state):
            movement = _recompute_movement_result(
                self.state,
                actor,
                payload["movement_result"],
                world_step=event["tick"],
            )
            _require(
                movement.completed
                and movement.status == "completed"
                and movement.next_pending_move is None,
                "actor_moved requires a completed movement result",
            )
            _require(
                movement.from_scene_id == payload["from_location_id"]
                and movement.to_scene_id == payload["to_location_id"]
                and movement.next_current_scene_id == payload["to_location_id"],
                "actor_moved location fields differ from its movement result",
            )
        if "objects" in self.state:
            _require("released_body_block_target_ids" in payload, "civilization movement must declare released body blocks")
            carried = _actor_carried_object_ids(self.state, actor["actor_id"])
            _require(
                not _external_motion_blockers(self.state, actor["actor_id"], carried),
                "actor movement is prevented by a body blocking a carried object",
            )
            _release_declared_body_blocks(
                self.state,
                _actor_motion_release_targets(self.state, actor["actor_id"]),
                payload["released_body_block_target_ids"],
                event["event_id"],
            )
        actor["location_id"] = payload["to_location_id"]
        if _is_world_step_state(self.state):
            actor["pending_move"] = None
        self.state["accounts"][actor["account_id"]]["location_id"] = payload["to_location_id"]
        self.state["last_fact_by_actor"][actor["actor_id"]] = event["event_id"]
        for carried_object_id in carried if "objects" in self.state else ():
            self.state["last_fact_by_object"][carried_object_id] = event["event_id"]

    def _apply_move_progressed(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        _require(
            _is_world_step_state(self.state),
            "move_progressed is only valid in world-step state",
        )
        payload = event["payload"]
        _require(
            set(payload)
            == {
                "movement_schema_version",
                "actor_id",
                "movement_result",
                "operation_domain",
            },
            "invalid move_progressed fields",
        )
        _require(
            payload["movement_schema_version"] == WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
            "unsupported movement schema version",
        )
        actor = self.state["actors"].get(payload["actor_id"])
        _require(
            actor is not None and actor["alive"] and actor["stage"] == "capable",
            "move progress requires a living capable actor",
        )
        _require(
            event["actor_id"] == actor["actor_id"],
            "move progress event cannot progress another body",
        )
        _require(
            event["location_id"] == actor["location_id"],
            "move progress fact is outside the actor context",
        )
        _require(
            self.state["accounts"][actor["account_id"]]["location_id"]
            == actor["location_id"],
            "actor inventory location is out of sync during movement progress",
        )
        movement = _recompute_movement_result(
            self.state,
            actor,
            payload["movement_result"],
            world_step=event["tick"],
        )
        _require(
            not movement.completed
            and movement.status == "progressed"
            and movement.applied_work_u64 > 0
            and movement.next_current_scene_id == actor["location_id"]
            and movement.next_pending_move is not None,
            "move_progressed requires positive unfinished movement work",
        )
        actor["pending_move"] = movement.next_pending_move.to_dict()
        self.state["last_fact_by_actor"][actor["actor_id"]] = event["event_id"]

    def _apply_move_paused(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        _require(
            _is_world_step_state(self.state),
            "move_paused is only valid in world-step state",
        )
        payload = event["payload"]
        _require(
            set(payload)
            == {
                "movement_schema_version",
                "actor_id",
                "pending_move",
                "reason",
                "occupied_by_operation",
                "occupied_action_status",
            },
            "invalid move_paused fields",
        )
        _require(
            payload["movement_schema_version"] == WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
            "unsupported movement schema version",
        )
        actor = self.state["actors"].get(payload["actor_id"])
        _require(actor is not None and actor["alive"], "move pause actor is unavailable")
        _require(
            event["actor_id"] == actor["actor_id"],
            "move pause event cannot pause another body",
        )
        _require(
            event["location_id"] == actor["location_id"],
            "move pause fact is outside the actor context",
        )
        pending = actor.get("pending_move")
        _require(pending is not None, "move pause requires pending movement")
        _validated_pending_move(self.state, actor, pending)
        _require(
            payload["pending_move"] == pending,
            "move pause must preserve pending movement exactly",
        )
        self.state["last_fact_by_actor"][actor["actor_id"]] = event["event_id"]

    def _apply_move_cancelled(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        _require(
            _is_world_step_state(self.state),
            "move_cancelled is only valid in world-step state",
        )
        payload = event["payload"]
        _require(
            set(payload)
            == {
                "movement_schema_version",
                "actor_id",
                "before_pending_move",
                "reason",
                "operation_domain",
            },
            "invalid move_cancelled fields",
        )
        _require(
            payload["movement_schema_version"] == WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
            "unsupported movement schema version",
        )
        actor = self.state["actors"].get(payload["actor_id"])
        _require(actor is not None and actor["alive"], "move cancellation actor is unavailable")
        _require(
            event["actor_id"] in {actor["actor_id"], "system:lifecycle"},
            "move cancellation event cannot cancel another body",
        )
        _require(
            event["location_id"] == actor["location_id"],
            "move cancellation fact is outside the actor context",
        )
        pending = actor.get("pending_move")
        _require(pending is not None, "move cancellation requires pending movement")
        _validated_pending_move(self.state, actor, pending)
        _require(
            payload["before_pending_move"] == pending,
            "move cancellation before-value mismatch",
        )
        actor["pending_move"] = None
        self.state["last_fact_by_actor"][actor["actor_id"]] = event["event_id"]

    def _apply_body_state_changed(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        _require(set(payload) == {"actor_id", "field", "before", "after", "reason"}, "invalid body state fields")
        actor = self.state["actors"].get(payload["actor_id"])
        _require(actor is not None, "unknown body actor")
        _require(
            event["actor_id"] == payload["actor_id"]
            or event["actor_id"] == "system:lifecycle",
            "body state event cannot change another actor",
        )
        _require(event["location_id"] == actor["location_id"], "body state fact is outside the actor context")
        field = payload["field"]
        _require(field in {"stress", "last_consumed_tick"}, "unsupported body field")
        _require(actor[field] == payload["before"], "body before-value mismatch")
        _require(isinstance(payload["after"], int) and not isinstance(payload["after"], bool), "invalid body value")
        if field == "stress":
            _require(payload["after"] >= 0, "stress cannot be negative")
        actor[field] = payload["after"]
        self.state["last_fact_by_actor"][actor["actor_id"]] = event["event_id"]

    def _apply_actor_born(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        actor = deepcopy(event["payload"]["actor"])
        actor_id = actor["actor_id"]
        _require(actor_id not in self.state["actors"], "birth cannot overwrite an actor")
        _require(actor["alive"] and actor["stage"] == "dependent", "new actor must begin alive and dependent")
        if _is_world_step_state(self.state):
            _require(
                "pending_move" in actor and actor["pending_move"] is None,
                "world-step newborn must start without pending movement",
            )
        account = deepcopy(event["payload"]["account"])
        _require(account["account_id"] not in self.state["accounts"], "birth account already exists")
        _require(all(value == 0 for value in account["balances"].values()), "birth cannot create inventory")
        self.state["actors"][actor_id] = actor
        self.state["accounts"][account["account_id"]] = account
        self.state["private"][actor_id] = _actor_private_shell(
            include_decision_profile="objects" in self.state
        )
        self.state["last_fact_by_actor"][actor_id] = event["event_id"]

    def _apply_actor_grew(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        actor = self.state["actors"].get(payload["actor_id"])
        _require(actor is not None and actor["alive"], "unknown growth actor")
        _require(actor["stage"] == payload["from_stage"], "growth source stage mismatch")
        _require(payload["from_stage"] == "dependent" and payload["to_stage"] == "capable", "unsupported growth transition")
        actor["stage"] = payload["to_stage"]
        self.state["last_fact_by_actor"][actor["actor_id"]] = event["event_id"]

    def _apply_actor_died(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        actor = self.state["actors"].get(payload["actor_id"])
        _require(actor is not None and actor["alive"], "death requires a living actor")
        if _is_world_step_state(self.state):
            _require(
                actor.get("pending_move") is None,
                "pending movement must be cancelled before actor death",
            )
        _require(payload["inventory_account_id"] == actor["account_id"], "death must preserve the existing inventory account")
        actor["alive"] = False
        actor["death_tick"] = event["tick"]
        actor["death_reason"] = payload["reason"]
        for target_id in _blocked_targets(self.state, actor["actor_id"]):
            self.state["body_blocks"].pop(target_id, None)
            self.state["last_fact_by_object"][target_id] = event["event_id"]
        self.state["last_fact_by_actor"][actor["actor_id"]] = event["event_id"]

    def _apply_action_attempted(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        if "objects" not in self.state:
            return
        commitment = event["payload"].get("physical_commitment")
        _require(
            isinstance(commitment, Mapping)
            and _commitment_matches_decision_target(self.state, commitment),
            "action commitment does not operate on its observed decision target",
        )

    def _apply_signal_emitted(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        required = {
            "signal_id",
            "sender_actor_id",
            "recipient_actor_id",
            "operation_domain",
            "physical_form",
            "semantic_payload_sha256",
            "trace_tokens",
            "source_identity_visible",
            "emitted_tick",
            "expires_tick",
            "location_id",
            "space_id",
        }
        _require(set(payload) == required, "invalid signal fields")
        signal_id = payload["signal_id"]
        _require(isinstance(signal_id, str), "signal identity must be a string")
        _require(signal_id not in self.state["signals"], "duplicate signal")
        sender = self.state["actors"].get(event["actor_id"])
        _require(sender is not None and sender["alive"], "signal sender is unavailable")
        _require(payload["sender_actor_id"] == event["actor_id"], "signal sender mismatch")
        legacy_identity_material = {
            "tick": event["tick"],
            "operation_domain": payload["operation_domain"],
            "physical_form": payload["physical_form"],
            "trace_tokens": payload["trace_tokens"],
            "target_actor_id": payload["recipient_actor_id"],
            "location_id": payload["location_id"],
            "space_id": payload["space_id"],
        }
        legacy_prefix = f"signal:{event['tick']}:"
        v2_prefix = f"signal-v2:{event['tick']}:"
        if signal_id.startswith(legacy_prefix):
            expected_signal_id = (
                f"{legacy_prefix}{sha256_json(legacy_identity_material)[:16]}"
            )
        elif signal_id.startswith(v2_prefix):
            v2_identity_material = {
                "identity_version": "sender-bound-v2",
                **legacy_identity_material,
                "sender_actor_id": payload["sender_actor_id"],
            }
            expected_signal_id = (
                f"{v2_prefix}{sha256_json(v2_identity_material)[:16]}"
            )
        else:
            raise ContractViolation("unsupported signal identity prefix")
        _require(
            signal_id == expected_signal_id,
            "signal identity is not deterministic",
        )
        _require(payload["emitted_tick"] == event["tick"], "signal emitted tick mismatch")
        _require(
            isinstance(payload["expires_tick"], int)
            and not isinstance(payload["expires_tick"], bool)
            and payload["expires_tick"] > payload["emitted_tick"],
            "signal lifetime is invalid",
        )
        _require(
            event["location_id"] == payload["location_id"] == sender["location_id"],
            "signal location differs from the sending body",
        )
        _require(payload["space_id"] == sender.get("space_id"), "signal space differs from the sending body")
        _require(
            payload["recipient_actor_id"] is None
            or payload["recipient_actor_id"] in self.state["actors"],
            "signal recipient is unknown",
        )
        _require(
            isinstance(payload["trace_tokens"], list)
            and all(isinstance(token, str) for token in payload["trace_tokens"]),
            "signal trace tokens are invalid",
        )
        _require(isinstance(payload["source_identity_visible"], bool), "signal identity visibility is invalid")
        _require(
            payload["semantic_payload_sha256"]
            == sha256_json(
                {
                    "operation_domain": payload["operation_domain"],
                    "physical_form": payload["physical_form"],
                    "trace_tokens": payload["trace_tokens"],
                }
            ),
            "signal semantic commitment mismatch",
        )
        self.state["signals"][signal_id] = {**deepcopy(payload), "source_event_id": event["event_id"]}

    def _apply_signal_arrived(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        signal = self.state["signals"].get(payload.get("signal_id"))
        _require(signal is not None, "signal arrival references an unavailable signal")
        recipient = self.state["actors"].get(payload.get("recipient_actor_id"))
        _require(recipient is not None and recipient["alive"], "signal arrival recipient is unavailable")
        _require(
            recipient["location_id"] == signal["location_id"] == event["location_id"],
            "signal and recipient are at different locations",
        )
        _require(recipient.get("space_id") == signal.get("space_id"), "signal and recipient are in different spaces")
        _require(signal["emitted_tick"] < event["tick"] <= signal["expires_tick"], "signal is not physically present")

    def _apply_physical_object_seeded(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        item = event["payload"].get("object")
        _require(isinstance(item, Mapping) and item.get("object_id") in self.state.get("objects", {}), "seeded object is unknown")
        object_id = item["object_id"]
        _require(
            object_id not in self.state["last_fact_by_object"],
            "physical object has already been expanded from the root",
        )
        _require(self.state["objects"][object_id] == item, "seeded object differs from root physical state")
        self.state["last_fact_by_object"][object_id] = event["event_id"]

    def _apply_physical_actor_seeded(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        actor = event["payload"].get("actor")
        _require(
            isinstance(actor, Mapping) and actor.get("actor_id") in self.state["actors"],
            "seeded actor is unknown",
        )
        actor_id = actor["actor_id"]
        _require(
            actor_id not in self.state["last_fact_by_actor"],
            "physical actor has already been expanded from the root",
        )
        _require(self.state["actors"][actor_id] == actor, "seeded actor differs from root physical state")
        _require(event["payload"].get("space_id") == actor.get("space_id"), "seeded actor space differs")
        self.state["last_fact_by_actor"][actor_id] = event["event_id"]

    def _apply_physical_space_seeded(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        space = event["payload"].get("space")
        _require(isinstance(space, Mapping) and space.get("space_id") in self.state.get("spaces", {}), "seeded space is unknown")
        space_id = space["space_id"]
        _require(
            space_id not in self.state["last_fact_by_space"],
            "physical space has already been expanded from the root",
        )
        _require(self.state["spaces"][space_id] == space, "seeded space differs from root physical state")
        _require(set(event["payload"]) == {"space"}, "seeded space must not disclose occupant identities")
        self.state["last_fact_by_space"][space_id] = event["event_id"]

    def _apply_object_relocated(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        required = {
            "object_id",
            "before_location",
            "after_location",
            "before_holder_actor_id",
            "after_holder_actor_id",
            "before_custodian_actor_id",
            "after_custodian_actor_id",
            "operation_domain",
            "space_id",
            "released_body_block_target_ids",
        }
        _require(set(payload) == required, "invalid object relocation fields")
        item = self.state.get("objects", {}).get(payload["object_id"])
        _require(item is not None, "relocated object is unknown")
        _require(item["object_kind"] not in {"portal", "fixture"}, "relocated object is not portable")
        actor = self.state["actors"].get(event["actor_id"])
        _require(actor is not None and actor["alive"], "object relocation actor is unavailable")
        _require(payload["space_id"] == actor.get("space_id"), "object relocation space is not the actor context")
        _require(event["location_id"] == actor["location_id"], "object relocation location is not the actor context")
        _require(item["location"] == payload["before_location"], "object relocation source mismatch")
        before_holder = _carrier_for_location(self.state, item["location"])
        before_location_id, before_space_id, _ = _physical_context_for_location(
            self.state, item["location"]
        )
        _require(
            actor["location_id"] == before_location_id and actor.get("space_id") == before_space_id,
            "object relocation actor cannot reach the source context",
        )
        _require(
            _object_is_accessible_to_actor(self.state, actor, item["object_id"]),
            "object relocation source is behind a closed, locked, or body-blocked access chain",
        )
        moving_object_ids = _object_subtree_ids(self.state, item["object_id"])
        _require(
            not _external_motion_blockers(self.state, actor["actor_id"], moving_object_ids),
            "object relocation is prevented by a body blocking the moving object tree",
        )
        source_location = item["location"]
        while source_location["kind"] == "inside_object":
            source_container = self.state["objects"][source_location["id"]]
            _require(
                source_container["object_kind"] == "container"
                and source_container["open"]
                and not source_container["locked"],
                "object relocation source container is not physically accessible",
            )
            source_location = source_container["location"]
        _require(before_holder == payload["before_holder_actor_id"], "object holder before-value mismatch")
        _require(item["custodian_actor_id"] == payload["before_custodian_actor_id"], "object custodian before-value mismatch")
        after = payload["after_location"]
        _require(isinstance(after, Mapping) and set(after) == {"kind", "id"}, "object relocation destination is invalid")
        _require(after["kind"] in {"carried_by_actor", "inside_object", "inside_space", "at_location"}, "object destination kind is invalid")
        if after["kind"] == "carried_by_actor":
            _require(after["id"] in self.state["actors"], "object destination actor is unknown")
            _require(after["id"] == event["actor_id"], "pickup may only place the object on the acting body")
        if after["kind"] == "inside_object":
            _require(after["id"] in self.state["objects"] and after["id"] != item["object_id"], "object destination container is invalid")
            container = self.state["objects"][after["id"]]
            _require(container["object_kind"] == "container", "object destination is not a container")
            _require(container["open"] and not container["locked"], "object destination container is not physically accessible")
            _require(
                _object_is_accessible_to_actor(self.state, actor, container["object_id"]),
                "object destination is behind a closed, locked, or body-blocked access chain",
            )
            content_mass = sum(
                _object_total_mass(self.state, child_id)
                for child_id, child in self.state["objects"].items()
                if child["location"] == {"kind": "inside_object", "id": after["id"]}
            )
            _require(
                content_mass + _object_total_mass(self.state, item["object_id"])
                <= container["capacity_u64"],
                "object relocation exceeds container capacity",
            )
            current_id = after["id"]
            seen = {item["object_id"]}
            while self.state["objects"][current_id]["location"]["kind"] == "inside_object":
                _require(current_id not in seen, "object relocation would create a containment cycle")
                seen.add(current_id)
                current_id = self.state["objects"][current_id]["location"]["id"]
            _require(current_id not in seen, "object relocation would create a containment cycle")
        elif after["kind"] == "inside_space":
            _require(after["id"] in self.state["spaces"], "object destination space is invalid")
        elif after["kind"] == "at_location":
            _require(after["id"] in self.state["locations"], "object destination location is invalid")
        after_location_id, after_space_id, _ = _physical_context_for_location(self.state, after)
        _require(
            after_location_id == actor["location_id"] and after_space_id == actor.get("space_id"),
            "object relocation destination is outside the actor context",
        )
        after_holder = _carrier_for_location(self.state, after)
        _require(
            payload["after_holder_actor_id"] == after_holder,
            "object resolved holder after-value mismatch",
        )
        if after_holder is not None and after_holder != before_holder:
            _require(
                _carried_mass(self.state, after_holder) + _object_total_mass(self.state, item["object_id"])
                <= self.state["actors"][after_holder]["carry_capacity_u64"],
                "object relocation exceeds destination carrier body capacity",
            )
        expected_custodian = after_holder if after_holder is not None else event["actor_id"]
        _require(
            payload["after_custodian_actor_id"] == expected_custodian,
            "object custodian after-value is not the physical holder or acting placer",
        )
        _release_declared_body_blocks(
            self.state,
            _object_motion_release_targets(self.state, item["object_id"]),
            payload["released_body_block_target_ids"],
            event["event_id"],
        )
        item["location"] = deepcopy(dict(after))
        item["custodian_actor_id"] = payload["after_custodian_actor_id"]
        for moved_object_id in moving_object_ids:
            self.state["last_fact_by_object"][moved_object_id] = event["event_id"]
        if payload["after_holder_actor_id"] is not None:
            self.state["last_fact_by_actor"][payload["after_holder_actor_id"]] = event["event_id"]

    def _apply_object_state_changed(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        _require(
            set(payload)
            == {"object_id", "field", "before", "after", "operation_domain", "space_id"},
            "invalid object state fields",
        )
        item = self.state.get("objects", {}).get(payload["object_id"])
        _require(item is not None and payload["field"] in {"open", "locked"}, "object state target is invalid")
        actor = self.state["actors"].get(event["actor_id"])
        _require(actor is not None and actor["alive"], "object state actor is unavailable")
        _require(payload["space_id"] == actor.get("space_id"), "object state space is not the actor context")
        _require(event["location_id"] == actor["location_id"], "object state location is not the actor context")
        target_location, target_space, _ = _physical_context_for_location(
            self.state, item["location"]
        )
        _require(actor["location_id"] == target_location, "object state actor is at another location")
        if item["object_kind"] == "portal":
            _require(_actor_can_reach_object(self.state, actor, item), "object state actor is on an unrelated portal side")
        else:
            _require(
                _object_is_accessible_to_actor(self.state, actor, item["object_id"]),
                "object state target is behind a closed, locked, or body-blocked access chain",
            )
        _require(item[payload["field"]] == payload["before"], "object state before-value mismatch")
        _require(isinstance(payload["after"], bool), "object state after-value is invalid")
        _require(payload["after"] != payload["before"], "object state change must toggle its field")
        closes_access = (
            payload["field"] == "open" and payload["after"] is False
        ) or (
            payload["field"] == "locked" and payload["after"] is True
        )
        if closes_access:
            occupied_paths = sorted(
                target_id
                for target_id in _object_subtree_ids(self.state, item["object_id"])
                if target_id in self.state["body_blocks"]
            )
            _require(
                not occupied_paths,
                "object cannot close or lock around an active body-blocked access path",
            )
        if payload["field"] == "open":
            _require(not payload["after"] or not item["locked"], "a locked object cannot be opened")
        else:
            _require(not payload["after"] or not item["open"], "an open object cannot be locked")
            key_object_id = item.get("key_object_id")
            _require(isinstance(key_object_id, str), "lock state change requires a physical key")
            key = self.state["objects"].get(key_object_id)
            _require(
                key is not None
                and _carrier_for_location(self.state, key["location"]) == event["actor_id"]
                and _object_is_accessible_to_actor(self.state, actor, key["object_id"]),
                "lock state change requires an accessible matching key on the acting body",
            )
        item[payload["field"]] = payload["after"]
        _require(not (item["open"] and item["locked"]), "object cannot be both open and locked")
        self.state["last_fact_by_object"][item["object_id"]] = event["event_id"]

    def _apply_actor_space_changed(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        required = {
            "actor_id",
            "from_space_id",
            "to_space_id",
            "via_portal_object_id",
            "operation_domain",
            "released_body_block_target_ids",
        }
        _require(set(payload) == required, "invalid actor space fields")
        actor = self.state["actors"].get(payload["actor_id"])
        _require(actor is not None and actor["alive"], "actor space change requires a living actor")
        if _is_world_step_state(self.state):
            _require(
                actor.get("pending_move") is None,
                "pending movement must be cancelled before entering or exiting a space",
            )
        _require(event["actor_id"] == payload["actor_id"], "actor space event cannot move another body")
        _require(event["location_id"] == actor["location_id"], "actor space fact is outside the actor context")
        _require(actor.get("space_id") == payload["from_space_id"], "actor space source mismatch")
        _require(
            (payload["from_space_id"] is None) != (payload["to_space_id"] is None),
            "actor space change must cross exactly one portal boundary",
        )
        target_space = payload["to_space_id"] or payload["from_space_id"]
        space = self.state["spaces"].get(target_space)
        _require(space is not None and space["portal_object_id"] == payload["via_portal_object_id"], "actor used an unrelated portal")
        _require(
            actor["location_id"] == space["parent_location_id"],
            "actor space change is not at the space parent location",
        )
        portal = self.state["objects"].get(space["portal_object_id"])
        _require(portal is not None and portal["object_kind"] == "portal", "actor space change portal is unavailable")
        _require(
            portal["location"] == {"kind": "at_location", "id": space["parent_location_id"]},
            "actor space change portal is detached from the space boundary",
        )
        _require(portal["open"] and not portal["locked"], "actor space change portal is physically closed or locked")
        blocker = self.state["body_blocks"].get(portal["object_id"])
        _require(blocker is None or blocker == actor["actor_id"], "actor space change portal is body-blocked")
        carried = _actor_carried_object_ids(self.state, actor["actor_id"])
        _require(
            not _external_motion_blockers(self.state, actor["actor_id"], carried),
            "actor space change is prevented by a body blocking a carried object",
        )
        if payload["to_space_id"] is not None:
            occupants = sum(
                candidate["alive"] and candidate.get("space_id") == payload["to_space_id"]
                for candidate in self.state["actors"].values()
            )
            _require(occupants < space["capacity_u64"], "actor space change exceeds capacity")
        _release_declared_body_blocks(
            self.state,
            _actor_motion_release_targets(self.state, actor["actor_id"]),
            payload["released_body_block_target_ids"],
            event["event_id"],
        )
        actor["space_id"] = payload["to_space_id"]
        self.state["last_fact_by_actor"][actor["actor_id"]] = event["event_id"]
        self.state["last_fact_by_space"][space["space_id"]] = event["event_id"]
        for carried_object_id in carried:
            self.state["last_fact_by_object"][carried_object_id] = event["event_id"]

    def _apply_body_block_changed(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        required = {
            "target_id",
            "before_blocker_actor_id",
            "after_blocker_actor_id",
            "operation_domain",
            "space_id",
        }
        _require(set(payload) == required, "invalid body block fields")
        _require(payload["target_id"] in self.state.get("objects", {}), "body block target is unknown")
        before = self.state["body_blocks"].get(payload["target_id"])
        _require(before == payload["before_blocker_actor_id"], "body block before-value mismatch")
        event_actor = self.state["actors"].get(event["actor_id"])
        _require(event_actor is not None and event_actor["alive"], "body block event actor is unavailable")
        _require(payload["space_id"] == event_actor.get("space_id"), "body block space is not the actor context")
        _require(event["location_id"] == event_actor["location_id"], "body block location is not the actor context")
        after = payload["after_blocker_actor_id"]
        _require(
            after is None
            or (after in self.state["actors"] and self.state["actors"][after]["alive"]),
            "body blocker actor is unknown or not alive",
        )
        if after is None:
            _require(before == event["actor_id"], "only the blocking body can clear its block")
        else:
            _require(before is None, "a body block can only be placed on an unblocked target")
            _require(after == event["actor_id"], "a body block event cannot place another actor's body")
        target = self.state["objects"][payload["target_id"]]
        if target["object_kind"] == "portal":
            _require(
                _actor_can_reach_object(self.state, event_actor, target),
                "body block actor is on an unrelated portal side",
            )
        else:
            _require(
                _object_is_accessible_to_actor(self.state, event_actor, target["object_id"]),
                "body block target is behind a closed, locked, or body-blocked access chain",
            )
        if after is not None:
            target_location, target_space, _ = _physical_context_for_location(
                self.state, target["location"]
            )
            blocker = self.state["actors"][after]
            _require(blocker["location_id"] == target_location, "blocking body is at another location")
            if target["object_kind"] != "portal":
                _require(blocker.get("space_id") == target_space, "blocking body is in another space")
            _require(
                not _blocked_targets(self.state, after),
                "one body cannot block multiple access paths",
            )
        if after is None:
            self.state["body_blocks"].pop(payload["target_id"], None)
        else:
            self.state["body_blocks"][payload["target_id"]] = after
            self.state["last_fact_by_actor"][after] = event["event_id"]
        self.state["last_fact_by_object"][payload["target_id"]] = event["event_id"]

    def _apply_observation_recorded(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        observed = event["payload"].get("observed_event_ids", [])
        _require(isinstance(observed, list) and observed, "observation requires observed_event_ids")
        if self.state is not None and "objects" in self.state:
            _require(
                event["payload"].get("perception_mode") != "controlled-sensor",
                "controlled sensor observations are not available in the civilization runtime",
            )
            _validate_civilization_projection_schema(
                event["payload"],
                world_step=_is_world_step_state(self.state),
            )
            actor = self.state["actors"].get(event["owner_actor_id"])
            _require(actor is not None and actor["alive"], "observation owner is unavailable")
            _require(event["location_id"] == actor["location_id"], "observation is outside the observer context")
            current_fact_ids = {
                event_id
                for fact_map in (
                    self.state["last_fact_by_account"],
                    self.state["last_fact_by_actor"],
                    self.state["last_fact_by_object"],
                    self.state["last_fact_by_space"],
                )
                for event_id in fact_map.values()
            }
            for event_id in observed:
                evidence = self._events_by_id.get(event_id)
                _require(evidence is not None, "observation evidence is unavailable to the reducer")
                _require(
                    _event_visible_from_context(
                        self.state,
                        actor["actor_id"],
                        evidence,
                        actor["location_id"],
                        actor.get("space_id"),
                    ),
                    "observation evidence is not visible from the observer context",
                )
                if evidence["kind"] == "world_initialized":
                    continue
                if evidence["kind"] == "signal_emitted":
                    _require(
                        evidence["payload"].get("expires_tick", -1) >= event["tick"],
                        "observation cites an expired physical signal",
                    )
                    historical = self._context_before_sequence(
                        actor["actor_id"], evidence["sequence"]
                    )
                    _require(
                        historical is not None
                        and _event_visible_from_context(
                            self.state,
                            actor["actor_id"],
                            evidence,
                            historical[0],
                            historical[1],
                        ),
                        "observer was not present for the cited signal emission",
                    )
                    continue
                if evidence["kind"] == "signal_arrived":
                    _require(
                        evidence["payload"].get("recipient_actor_id") == actor["actor_id"]
                        and evidence["tick"] == event["tick"],
                        "observation cites another actor's or a stale signal arrival",
                    )
                    continue
                if event_id in current_fact_ids:
                    continue
                if evidence["tick"] == event["tick"]:
                    historical = self._context_before_sequence(
                        actor["actor_id"], evidence["sequence"]
                    )
                    _require(
                        historical is not None
                        and _event_visible_from_context(
                            self.state,
                            actor["actor_id"],
                            evidence,
                            historical[0],
                            historical[1],
                        ),
                        "observer was not present for the cited current-tick event",
                    )
                    continue
                _require(False, "observation cites neither a current fact nor a directly witnessed event")
        for event_id in observed:
            if event_id not in private["known_world_event_ids"]:
                private["known_world_event_ids"].append(event_id)
        private["observations"].append(event["event_id"])

    def _apply_interpretation_formed(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        private["interpretation_event_ids"].append(event["event_id"])
        interpreted_signal = event["payload"].get("interpreted_signal")
        if interpreted_signal is not None:
            private["known_expressions"].append(
                {"interpretation_event_id": event["event_id"], "expression": deepcopy(interpreted_signal)}
            )

    def _apply_actor_profile_seeded(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        _require(
            "decision_profile" in private
            and "decision_profile_event_id" in private,
            "actor decision profile is unavailable outside civilization state",
        )
        _require(
            private["decision_profile"] is None
            and private["decision_profile_event_id"] is None,
            "actor decision profile has already been seeded",
        )
        _require(
            event["payload"].get("actor_id") == event["actor_id"],
            "actor decision profile owner mismatch",
        )
        private["decision_profile"] = deepcopy(event["payload"]["profile"])
        private["decision_profile_event_id"] = event["event_id"]

    def _apply_belief_updated(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        payload = event["payload"]
        _require("belief_key" in payload and "value" in payload, "belief update is incomplete")
        private["beliefs"][payload["belief_key"]] = {
            "value": deepcopy(payload["value"]),
            "certainty_u64": payload.get("certainty_u64", 0),
            "source_event_id": event["event_id"],
        }

    def _apply_source_memory_recorded(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        payload = event["payload"]
        private["memory_event_ids"].append(event["event_id"])
        private["m_perceived_source_events"].append(deepcopy(payload["perceived_source_event"]))
        memory_event = payload.get("memory_event")
        if memory_event is not None:
            private["m_memory_events"].append(deepcopy(memory_event))

    def _apply_memory_cause_recorded(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        private["m_cause_records"].append(deepcopy(event["payload"]["cause_record"]))
        memory_event = event["payload"].get("memory_event")
        if memory_event is not None:
            private["m_memory_events"].append(deepcopy(memory_event))

    def _apply_practice_memory_recorded(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        fragment = deepcopy(event["payload"]["fragment"])
        fragment_id = fragment["fragment_id"]
        _require(fragment_id not in private["practice_memories"], "practice fragment already exists")
        private["practice_memories"][fragment_id] = {
            "fragment": fragment,
            "event_id": event["event_id"],
            "active": True,
        }
        private["practice_source_heads"][fragment["source_ref"]] = event["event_id"]
        private["practice_source_history"].append(fragment["source_ref"])
        private["memory_event_ids"].append(event["event_id"])

    def _apply_practice_memory_revised(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        fragment = deepcopy(event["payload"]["fragment"])
        fragment_id = fragment["fragment_id"]
        prior = private["practice_memories"].get(fragment_id)
        _require(prior is not None and prior["event_id"] == event["payload"]["revises_event_id"], "practice revision head mismatch")
        private["practice_memories"][fragment_id] = {
            "fragment": fragment,
            "event_id": event["event_id"],
            "active": True,
        }
        private["practice_source_heads"][fragment["source_ref"]] = event["event_id"]
        private["practice_source_history"].append(fragment["source_ref"])
        private["memory_event_ids"].append(event["event_id"])

    def _apply_practice_memory_forgotten(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        fragment_id = event["payload"]["fragment_id"]
        record = private["practice_memories"].get(fragment_id)
        _require(record is not None and record["active"], "forgotten practice fragment is not active")
        _require(record["event_id"] == event["payload"]["forgets_event_id"], "practice forgetting head mismatch")
        record["active"] = False
        record["forgotten_event_id"] = event["event_id"]

    def _apply_claim_version_recorded(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        target = event["payload"]["target"]
        key = f"{target['kind']}:{target['id']}"
        prior = private["claim_heads"].get(key)
        _require(prior == event["payload"].get("revises_event_id"), "claim revision head mismatch")
        record = {"event_id": event["event_id"], **deepcopy(event["payload"])}
        private["claim_versions"].setdefault(key, []).append(record)
        private["claim_heads"][key] = event["event_id"]

    def _apply_response_expectation_recorded(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        target = event["payload"]["target"]
        key = f"{target['kind']}:{target['id']}"
        prior = private["expectation_heads"].get(key)
        _require(prior == event["payload"].get("revises_event_id"), "response expectation head mismatch")
        private["response_expectations"][key] = {"event_id": event["event_id"], **deepcopy(event["payload"])}
        private["expectation_heads"][key] = event["event_id"]

    def _apply_action_prepared(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        private["prepared_actions"].append({"event_id": event["event_id"], **deepcopy(event["payload"])})

    def _apply_stance_recorded(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        target = event["payload"]["target"]
        key = f"{target['kind']}:{target['target_id']}"
        prior = private["stance_heads"].get(key)
        _require(prior == event["payload"].get("revises_event_id"), "stance revision head mismatch")
        private["stances"][key] = {"event_id": event["event_id"], **deepcopy(event["payload"])}
        private["stance_heads"][key] = event["event_id"]

    def _apply_current_q_received(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        signal_id = event["payload"]["signal_id"]
        _require(signal_id not in private["consumed_signal_ids"], "current Q signal cannot be consumed twice")
        private["consumed_signal_ids"].append(signal_id)

    def _apply_candidates_generated(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        for memory_event_id in event["payload"].get("activated_memory_event_ids", []):
            memory_event = self._events_by_id.get(memory_event_id)
            if memory_event is None or memory_event["kind"] not in {
                "practice_memory_recorded",
                "practice_memory_revised",
            }:
                continue
            fragment_id = memory_event["payload"].get("fragment", {}).get("fragment_id")
            retained = private["practice_memories"].get(fragment_id)
            _require(
                retained is not None
                and retained["active"]
                and retained["event_id"] == memory_event_id,
                "candidate generation activated a non-current practice memory",
            )
        private["last_decision"] = {
            "decision_id": event["payload"]["decision_id"],
            "candidate_event_id": event["event_id"],
            "candidate_count": len(event["payload"]["candidates"]),
        }

    def _apply_candidate_selected(self, event: Mapping[str, Any]) -> None:
        private = self._private_owner(event)
        if private["last_decision"] is not None:
            private["last_decision"]["selection_event_id"] = event["event_id"]
            private["last_decision"]["selected_signature"] = event["payload"]["candidate"]["signature"]

    def _private_owner(self, event: Mapping[str, Any]) -> dict[str, Any]:
        assert self.state is not None
        owner = event["owner_actor_id"]
        _require(owner in self.state["private"], f"unknown private owner: {owner}")
        return self.state["private"][owner]

    def snapshot(self) -> dict[str, Any]:
        _require(self.state is not None, "world is not initialized")
        return deepcopy(self.state)

    def snapshot_hash(self) -> str:
        return sha256_json(self.snapshot())

    @classmethod
    def from_verified_snapshot(
        cls,
        state: Mapping[str, Any],
        *,
        sequence: int,
        prior_events: Iterable[Mapping[str, Any]],
    ) -> "StateReducer":
        """Restore reducer-only history needed for safe continuation.

        Callers must already have compared the snapshot with an origin replay;
        this method preserves the prior event index used by observation and
        settlement validation instead of creating a history-blind reducer.
        """

        events = [deepcopy(dict(event)) for event in prior_events]
        _require(
            isinstance(sequence, int)
            and not isinstance(sequence, bool)
            and sequence >= 0
            and len(events) == sequence + 1,
            "verified snapshot event prefix is incomplete",
        )
        _require(
            all(event["sequence"] == index for index, event in enumerate(events)),
            "verified snapshot event prefix is non-contiguous",
        )
        reducer = cls()
        reducer.state = deepcopy(dict(state))
        reducer.last_sequence = sequence
        reducer._events_by_id = {event["event_id"]: event for event in events}
        for event in events:
            if event["kind"] == "world_initialized":
                for actor in event["payload"].get("actors", []):
                    reducer._actor_context_history.setdefault(actor["actor_id"], []).append(
                        (event["sequence"], actor["location_id"], actor.get("space_id"))
                    )
            elif event["kind"] == "physical_actor_seeded":
                actor = event["payload"].get("actor")
                if isinstance(actor, Mapping):
                    history = reducer._actor_context_history.setdefault(actor["actor_id"], [])
                    record = (event["sequence"], actor["location_id"], actor.get("space_id"))
                    if not history or history[-1][1:] != record[1:]:
                        history.append(record)
            elif event["kind"] in {"actor_moved", "actor_space_changed"}:
                actor_id = event["actor_id"]
                if event["kind"] == "actor_moved":
                    location_id = event["payload"]["to_location_id"]
                    space_id = None
                else:
                    prior = reducer._actor_context_history.get(actor_id, [])
                    location_id = event["location_id"] or (prior[-1][1] if prior else "")
                    space_id = event["payload"]["to_space_id"]
                reducer._actor_context_history.setdefault(actor_id, []).append(
                    (event["sequence"], location_id, space_id)
                )
            elif event["kind"] == "actor_born":
                actor = event["payload"].get("actor")
                if isinstance(actor, Mapping):
                    reducer._actor_context_history.setdefault(actor["actor_id"], []).append(
                        (event["sequence"], actor["location_id"], actor.get("space_id"))
                    )
        _require(
            reducer.state.get("journal_head_event_id") == events[-1]["event_id"]
            and reducer.state.get("journal_head_hash") == events[-1]["event_hash"],
            "verified snapshot journal head differs from its event prefix",
        )
        return reducer

    @classmethod
    def replay(cls, events: Iterable[Mapping[str, Any]], *, through_tick: int | None = None) -> "StateReducer":
        reducer = cls()
        for event in events:
            if through_tick is not None and event["tick"] > through_tick:
                break
            reducer.apply(event)
        if reducer.state is None:
            raise ReplayViolation("no world state was reconstructed")
        return reducer
