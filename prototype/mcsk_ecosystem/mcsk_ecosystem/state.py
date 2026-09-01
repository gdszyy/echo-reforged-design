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
from .resident_action import (
    RESIDENT_ACTION_ACTOR_STATE_SCHEMA_VERSION,
    RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_ACTION_STATE_SCHEMA_VERSION,
    validate_resident_action_contract,
)
from .resident_agency import (
    RESIDENT_AGENCY_ACTOR_STATE_SCHEMA_VERSION,
    RESIDENT_AGENCY_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_AGENCY_IMPLEMENTATION_STATUS,
    RESIDENT_AGENCY_STATE_SCHEMA_VERSION,
    pack_ref as agency_pack_ref,
    resolve_resident_agency_pack,
    validate_resident_agency_contract,
)
from .resident_adult import (
    PACK_KIND_PERSONALITY,
    PACK_KIND_RULE_SEEDS,
    RESIDENT_ADULT_ACTOR_STATE_SCHEMA_VERSION,
    RESIDENT_ADULT_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_ADULT_IMPLEMENTATION_STATUS,
    RESIDENT_ADULT_STATE_SCHEMA_VERSION,
    pack_ref as adult_pack_ref,
    project_rule_to_agency_knowledge,
    resolve_resident_adult_packs,
    validate_resident_adult_contract,
)
from .resident_body import (
    RESIDENT_BODY_ACTOR_STATE_SCHEMA_VERSION,
    RESIDENT_BODY_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_BODY_IMPLEMENTATION_STATUS,
    RESIDENT_BODY_STATE_SCHEMA_VERSION,
    build_body_transition_payload,
    compute_capabilities,
    fatal_body_reason,
    initial_support_state,
    pack_ref,
    resolve_resident_body_pack,
    validate_body_transition_payload,
    validate_resident_body_contract,
    validate_resident_body_exposure,
    validate_resident_body_support_fact,
)
from .resident_ecology import (
    RESIDENT_ECOLOGY_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_ECOLOGY_IMPLEMENTATION_STATUS,
    RESIDENT_ECOLOGY_STATE_SCHEMA_VERSION,
    pack_ref as ecology_pack_ref,
    resolve_resident_ecology_pack,
    validate_resident_ecology_contract,
    validate_resident_ecology_exposure,
    validate_resource_transformation,
)
from .resident_learning import (
    PACK_KIND_MEMORY_LIFECYCLE as PACK_KIND_LEARNING_MEMORY_LIFECYCLE,
    PACK_KIND_SOURCE_LINEAGE as PACK_KIND_LEARNING_SOURCE_LINEAGE,
    PACK_KIND_UPDATE_REVISION as PACK_KIND_LEARNING_UPDATE_REVISION,
    RESIDENT_LEARNING_ACTOR_STATE_SCHEMA_VERSION,
    RESIDENT_LEARNING_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_LEARNING_IMPLEMENTATION_STATUS,
    RESIDENT_LEARNING_STATE_SCHEMA_VERSION,
    SOURCE_DIRECT_OUTCOME,
    SOURCE_EXPRESSION_OR_RECORD,
    SOURCE_OBSERVED_DEMONSTRATION,
    pack_ref as learning_pack_ref,
    resolve_resident_learning_packs,
    validate_learning_rule,
    validate_learning_source,
    validate_resident_learning_contract,
)
from .resident_relation import (
    PACK_KIND_CARE_ACTION_COST as PACK_KIND_RELATION_CARE_ACTION_COST,
    PACK_KIND_EVIDENCE_UPDATE as PACK_KIND_RELATION_EVIDENCE_UPDATE,
    PACK_KIND_LIFECYCLE_HYSTERESIS as PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS,
    RESIDENT_CARE_FACT_SCHEMA_VERSION,
    RESIDENT_CARE_FACT_SCHEMA_VERSION_V1,
    RESIDENT_RELATION_COMPONENT_SCHEMA_VERSION,
    RESIDENT_RELATION_EDGE_SCHEMA_VERSION,
    RESIDENT_RELATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_RELATION_IMPLEMENTATION_STATUS,
    RESIDENT_RELATION_STATE_SCHEMA_VERSION,
    apply_relation_delta,
    decay_relation_estimate,
    initial_relation_actor_state,
    pack_ref as relation_pack_ref,
    relation_component_key,
    resolve_resident_relation_packs,
    validate_relation_attribution,
    validate_relation_source,
    validate_resident_relation_contract,
)
from .resident_coordination import (
    RESIDENT_COORDINATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_COORDINATION_IMPLEMENTATION_STATUS,
    RESIDENT_COORDINATION_STATE_SCHEMA_VERSION,
    initial_coordination_actor_state,
    pack_ref as coordination_pack_ref,
    resolve_resident_coordination_packs,
    validate_resident_coordination_contract,
)
from .resident_threat import (
    PACK_KIND_ATTRIBUTION as PACK_KIND_THREAT_ATTRIBUTION,
    RESIDENT_THREAT_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_THREAT_IMPLEMENTATION_STATUS,
    RESIDENT_THREAT_STATE_SCHEMA_VERSION,
    apply_threat_delta,
    decay_threat_estimate,
    initial_threat_actor_state,
    pack_ref as threat_pack_ref,
    resolve_resident_threat_packs,
    validate_resident_threat_contract,
)
from .resident_parent import (
    RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION,
    parent_contract_commitment,
    validate_resident_parent_contract,
)
from .resident_information import (
    EVENT_DIRECT_INTERACTION_RECORDED as INFORMATION_DIRECT_INTERACTION_RECORDED,
    EVENT_FACT_OBSERVED as INFORMATION_FACT_OBSERVED,
    EVENT_MESSAGE_DELIVERED as INFORMATION_MESSAGE_DELIVERED,
    EVENT_MESSAGE_PUBLISHED as INFORMATION_MESSAGE_PUBLISHED,
    EVENT_MESSAGE_RELAYED as INFORMATION_MESSAGE_RELAYED,
    EVENT_PRIVATE_LIFECYCLE_RECORDED as INFORMATION_PRIVATE_LIFECYCLE_RECORDED,
    EVENT_PUBLIC_LIFECYCLE_RECORDED as INFORMATION_PUBLIC_LIFECYCLE_RECORDED,
    EVENT_RECEIPT_RECORDED as INFORMATION_RECEIPT_RECORDED,
    EVENT_SUBJECT_REVISED as INFORMATION_SUBJECT_REVISED,
    PERSONAL_OBSERVATION_SCHEMA_VERSION,
    RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_INFORMATION_IMPLEMENTATION_STATUS,
    RESIDENT_INFORMATION_STATE_SCHEMA_VERSION,
    actor_context_before_sequence as information_actor_context_before_sequence,
    build_fact_source_record,
    information_contract_commitment,
    initial_information_state,
    public_content_from_signal,
    source_space_id as information_source_space_id,
    stable_record_id as information_record_id,
    validate_delivery_record,
    validate_direct_interaction_record,
    validate_fact_source_record,
    validate_information_lifecycle_record,
    validate_message_record,
    validate_personal_observation_record,
    validate_receipt_record,
    validate_relay_record,
    validate_resident_information_contract,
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


# @section:state_validation_and_physical_helpers - 状态版本、移动、可达性与物理上下文纯函数
def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _is_world_step_state(state: Mapping[str, Any]) -> bool:
    return state.get("schema_version") in {
        WORLD_STEP_STATE_SCHEMA_VERSION,
        RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION,
        RESIDENT_BODY_ECOSYSTEM_STATE_SCHEMA_VERSION,
        RESIDENT_ECOLOGY_ECOSYSTEM_STATE_SCHEMA_VERSION,
        RESIDENT_AGENCY_ECOSYSTEM_STATE_SCHEMA_VERSION,
        RESIDENT_ADULT_ECOSYSTEM_STATE_SCHEMA_VERSION,
        RESIDENT_LEARNING_ECOSYSTEM_STATE_SCHEMA_VERSION,
        RESIDENT_RELATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
        RESIDENT_THREAT_ECOSYSTEM_STATE_SCHEMA_VERSION,
        RESIDENT_COORDINATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
        RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION,
        RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
    }


def _effective_carry_capacity(state: Mapping[str, Any], actor_id: str) -> int:
    if "resident_body" in state:
        return state["resident_body"]["actors"][actor_id]["capabilities"][
            "effective"
        ]["carry_capacity_u64"]
    return state["actors"][actor_id]["carry_capacity_u64"]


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
    if event["kind"] in {"resource_transferred", "resource_transformed"}:
        observer = state.get("actors", {}).get(actor_id)
        account_ids = (
            {
                payload.get("input_account_id"),
                payload.get("output_account_id"),
            }
            if event["kind"] == "resource_transformed"
            else {
                payload.get("source_account_id"),
                payload.get("destination_account_id"),
            }
        )
        if observer is not None and observer.get("account_id") in account_ids:
            return True
    if event["kind"] == "body_state_changed" and payload.get("actor_id") == actor_id:
        return True
    if (
        event["kind"] == "resident_body_state_changed"
        and payload.get("actor_id") == actor_id
    ):
        return True
    if (
        event["kind"] == "resident_body_exposure_recorded"
        and payload.get("subject_actor_id") == actor_id
    ):
        return True
    if (
        event["kind"] == "resident_ecology_exposure_recorded"
        and payload.get("subject_actor_id") == actor_id
    ):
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


# @section:reducer_dispatch_and_initialization - 事件分派、根状态初始化与上下文历史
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
            self._initialize(payload, event_id=event["event_id"])
        else:
            _require(self.state is not None, "world must be initialized before other events")
            _require(event["tick"] >= self.state["tick"], "state time cannot move backwards")
            handler = getattr(self, f"_apply_{kind}", None)
            if handler is not None:
                handler(event)
            self.state["tick"] = event["tick"]
            self.state["cycle"] = event["cycle"]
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

    def _initialize(self, payload: Mapping[str, Any], *, event_id: str) -> None:
        required = {"config_hash", "rules_hash", "actors", "locations", "accounts"}
        civilization_fields = {"objects", "spaces", "actor_spaces"}
        world_step_fields = civilization_fields | {"runtime_mode"}
        resident_action_fields = world_step_fields | {"resident_action"}
        resident_body_fields = world_step_fields | {"resident_body"}
        resident_ecology_fields = world_step_fields | {
            "resident_body",
            "resident_ecology",
        }
        resident_agency_fields = resident_ecology_fields | {"resident_agency"}
        resident_adult_fields = resident_agency_fields | {"resident_adult"}
        resident_learning_fields = resident_adult_fields | {"resident_learning"}
        resident_relation_fields = resident_learning_fields | {"resident_relation"}
        resident_threat_fields = resident_relation_fields | {"resident_threat"}
        resident_coordination_fields = resident_relation_fields | {
            "resident_coordination"
        }
        resident_parent_fields = resident_relation_fields | {
            "resident_threat",
            "resident_coordination",
            "resident_parent",
        }
        resident_information_fields = resident_parent_fields | {
            "resident_information"
        }
        _require(
            frozenset(payload)
            in {
                frozenset(required),
                frozenset(required | civilization_fields),
                frozenset(required | world_step_fields),
                frozenset(required | resident_action_fields),
                frozenset(required | resident_body_fields),
                frozenset(required | resident_ecology_fields),
                frozenset(required | resident_agency_fields),
                frozenset(required | resident_adult_fields),
                frozenset(required | resident_learning_fields),
                frozenset(required | resident_relation_fields),
                frozenset(required | resident_threat_fields),
                frozenset(required | resident_coordination_fields),
                frozenset(required | resident_parent_fields),
                frozenset(required | resident_information_fields),
            },
            "world_initialized payload fields are invalid",
        )
        has_civilization = "objects" in payload
        has_world_step = "runtime_mode" in payload
        has_resident_action = "resident_action" in payload
        has_resident_body = "resident_body" in payload
        has_resident_ecology = "resident_ecology" in payload
        has_resident_agency = "resident_agency" in payload
        has_resident_adult = "resident_adult" in payload
        has_resident_learning = "resident_learning" in payload
        has_resident_relation = "resident_relation" in payload
        has_resident_threat = "resident_threat" in payload
        has_resident_coordination = "resident_coordination" in payload
        has_resident_parent = "resident_parent" in payload
        has_resident_information = "resident_information" in payload
        if has_resident_action:
            _require(has_world_step, "resident-action root requires World Step")
            validate_resident_action_contract(payload["resident_action"])
        if has_resident_body:
            _require(has_world_step, "resident-body root requires World Step")
            validate_resident_body_contract(
                payload["resident_body"],
                actor_ids=[actor["actor_id"] for actor in payload["actors"]],
                location_ids=[location["location_id"] for location in payload["locations"]],
                config_seed=payload["resident_body"]["execution"]["seed"],
            )
        if has_resident_ecology:
            _require(
                has_resident_body and has_world_step,
                "resident-ecology root requires World Step and resident body",
            )
            validate_resident_ecology_contract(
                payload["resident_ecology"],
                location_ids=[location["location_id"] for location in payload["locations"]],
                resources=next(
                    iter(payload["accounts"]), {"balances": {}}
                )["balances"].keys(),
                config_seed=payload["resident_ecology"]["execution"]["seed"],
            )
        if has_resident_agency:
            _require(
                has_resident_body and has_resident_ecology and has_world_step,
                "resident-agency root requires World Step, resident body, and ecology",
            )
            validate_resident_agency_contract(
                payload["resident_agency"],
                actor_ids=[actor["actor_id"] for actor in payload["actors"]],
                config_seed=payload["resident_agency"]["execution"]["seed"],
            )
        if has_resident_adult:
            _require(
                has_resident_agency
                and has_resident_body
                and has_resident_ecology
                and has_world_step,
                "resident-adult root requires M4A, body, ecology, and World Step",
            )
            validate_resident_adult_contract(
                payload["resident_adult"],
                actor_stages={
                    actor["actor_id"]: actor["stage"] for actor in payload["actors"]
                },
                config_seed=payload["resident_adult"]["execution"]["seed"],
            )
        if has_resident_learning:
            _require(
                has_resident_adult
                and has_resident_agency
                and has_resident_body
                and has_resident_ecology
                and has_world_step,
                "resident-learning root requires M4B and all frozen upstream layers",
            )
            validate_resident_learning_contract(
                payload["resident_learning"],
                config_seed=payload["resident_learning"]["execution"]["seed"],
            )
        if has_resident_relation:
            _require(
                has_resident_learning
                and has_resident_adult
                and has_resident_agency
                and has_resident_body
                and has_resident_ecology
                and has_world_step,
                "resident-relation root requires M5 and all frozen upstream layers",
            )
            validate_resident_relation_contract(
                payload["resident_relation"],
                config_seed=payload["resident_relation"]["execution"]["seed"],
            )
        if has_resident_threat:
            _require(
                has_resident_relation
                and has_resident_learning
                and has_resident_body,
                "resident-threat root requires M6 relation, M5, and M3 body",
            )
            validate_resident_threat_contract(
                payload["resident_threat"],
                config_seed=payload["resident_threat"]["execution"]["seed"],
            )
        if has_resident_coordination:
            _require(
                has_resident_relation
                and has_resident_learning
                and has_resident_adult
                and has_resident_agency
                and has_resident_body
                and has_resident_ecology
                and has_world_step,
                "resident-coordination root requires M6 and all frozen upstream layers",
            )
            validate_resident_coordination_contract(
                payload["resident_coordination"],
                config_seed=payload["resident_coordination"]["execution"]["seed"],
            )
        if has_resident_parent:
            _require(
                has_resident_threat and has_resident_coordination,
                "resident parent root requires both M7A and M7B contracts",
            )
            validate_resident_parent_contract(
                payload["resident_parent"],
                config_seed=payload["resident_threat"]["execution"]["seed"],
                resident_threat_contract=payload["resident_threat"],
                resident_coordination_contract=payload["resident_coordination"],
                resident_body_contract=payload["resident_body"],
                resident_ecology_contract=payload["resident_ecology"],
                resident_agency_contract=payload["resident_agency"],
                resident_adult_contract=payload["resident_adult"],
                resident_learning_contract=payload["resident_learning"],
                require_materialized_calibration=(
                    payload["resident_parent"]["calibration_overlay"] is not None
                ),
            )
        if has_resident_information:
            _require(
                has_resident_parent,
                "resident information root requires exact resident parent",
            )
            validate_resident_information_contract(
                payload["resident_information"],
                resident_parent_contract=payload["resident_parent"],
            )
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
                RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION
                if has_resident_information
                else RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION
                if has_resident_parent
                else RESIDENT_THREAT_ECOSYSTEM_STATE_SCHEMA_VERSION
                if has_resident_threat
                else RESIDENT_COORDINATION_ECOSYSTEM_STATE_SCHEMA_VERSION
                if has_resident_coordination
                else RESIDENT_RELATION_ECOSYSTEM_STATE_SCHEMA_VERSION
                if has_resident_relation
                else RESIDENT_LEARNING_ECOSYSTEM_STATE_SCHEMA_VERSION
                if has_resident_learning
                else RESIDENT_ADULT_ECOSYSTEM_STATE_SCHEMA_VERSION
                if has_resident_adult
                else RESIDENT_AGENCY_ECOSYSTEM_STATE_SCHEMA_VERSION
                if has_resident_agency
                else RESIDENT_ECOLOGY_ECOSYSTEM_STATE_SCHEMA_VERSION
                if has_resident_ecology
                else RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION
                if has_resident_action
                else RESIDENT_BODY_ECOSYSTEM_STATE_SCHEMA_VERSION
                if has_resident_body
                else WORLD_STEP_STATE_SCHEMA_VERSION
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
        if has_resident_action:
            contract = payload["resident_action"]
            self.state["resident_action"] = {
                "schema_version": RESIDENT_ACTION_STATE_SCHEMA_VERSION,
                "foundation_status": contract["foundation_status"],
                "contract_hash": sha256_json(contract),
                "parameter_registry": deepcopy(contract["parameter_registry"]),
                "actors": {
                    actor_id: {
                        "schema_version": RESIDENT_ACTION_ACTOR_STATE_SCHEMA_VERSION,
                        "actor_id": actor_id,
                        "initialized_by_event_id": event_id,
                        "record_heads": {},
                    }
                    for actor_id in sorted(actors)
                },
            }
        if has_resident_body:
            contract = payload["resident_body"]
            selected_pack = resolve_resident_body_pack(contract)
            body_actors: dict[str, Any] = {}
            for actor_id, actor in sorted(actors.items()):
                profile = selected_pack["values"]["actor_profiles"][actor_id]
                channels = deepcopy(profile["initial_channels"])
                _require(
                    channels["age_ticks"] == actor["initial_age_ticks"],
                    "resident body initial age differs from its actor",
                )
                _require(
                    fatal_body_reason(channels, selected_pack) is None,
                    "resident body initial state must be alive below every death threshold",
                )
                capabilities = compute_capabilities(
                    channels,
                    base_capabilities=profile["base_capabilities"],
                    pack=selected_pack,
                )
                body_actors[actor_id] = {
                    "schema_version": RESIDENT_BODY_ACTOR_STATE_SCHEMA_VERSION,
                    "actor_id": actor_id,
                    "initialized_by_event_id": event_id,
                    "pack_ref": pack_ref(selected_pack),
                    "base_capabilities": deepcopy(profile["base_capabilities"]),
                    "channels": channels,
                    "support": initial_support_state(),
                    "capabilities": capabilities,
                    "pending_exposures": [],
                    "last_transition_event_id": None,
                    "death_event_id": None,
                }
            self.state["resident_body"] = {
                "schema_version": RESIDENT_BODY_STATE_SCHEMA_VERSION,
                "implementation_status": RESIDENT_BODY_IMPLEMENTATION_STATUS,
                "contract_hash": sha256_json(contract),
                "parameter_registry": deepcopy(contract["parameter_registry"]),
                "execution": deepcopy(contract["execution"]),
                "selected_pack": selected_pack,
                "actors": body_actors,
            }
        if has_resident_ecology:
            ecology_contract = payload["resident_ecology"]
            selected_ecology_pack = resolve_resident_ecology_pack(
                ecology_contract
            )
            self.state["resident_ecology"] = {
                "schema_version": RESIDENT_ECOLOGY_STATE_SCHEMA_VERSION,
                "implementation_status": RESIDENT_ECOLOGY_IMPLEMENTATION_STATUS,
                "contract_hash": sha256_json(ecology_contract),
                "parameter_registry": deepcopy(
                    ecology_contract["parameter_registry"]
                ),
                "execution": deepcopy(ecology_contract["execution"]),
                "selected_pack": selected_ecology_pack,
                "pack_ref": ecology_pack_ref(selected_ecology_pack),
            }
        if has_resident_agency:
            agency_contract = payload["resident_agency"]
            selected_agency_pack = resolve_resident_agency_pack(agency_contract)
            self.state["resident_agency"] = {
                "schema_version": RESIDENT_AGENCY_STATE_SCHEMA_VERSION,
                "implementation_status": RESIDENT_AGENCY_IMPLEMENTATION_STATUS,
                "contract_hash": sha256_json(agency_contract),
                "parameter_registry": deepcopy(
                    agency_contract["parameter_registry"]
                ),
                "execution": deepcopy(agency_contract["execution"]),
                "selected_pack": selected_agency_pack,
                "pack_ref": agency_pack_ref(selected_agency_pack),
                "actors": {
                    actor_id: {
                        "schema_version": RESIDENT_AGENCY_ACTOR_STATE_SCHEMA_VERSION,
                        "actor_id": actor_id,
                        "initialized_by_event_id": event_id,
                        "knowledge_items": [],
                        "need_signals": [],
                        "goals": [],
                        "previous_body_channels": deepcopy(
                            self.state["resident_body"]["actors"][actor_id][
                                "channels"
                            ]
                        ),
                        "last_knowledge_event_id": None,
                        "last_need_event_id": None,
                        "last_goal_event_id": None,
                        "last_feasibility_event_id": None,
                        "last_comparison_event_id": None,
                    }
                    for actor_id in sorted(actors)
                },
            }
        if has_resident_adult:
            adult_contract = payload["resident_adult"]
            selected_adult_packs = resolve_resident_adult_packs(adult_contract)
            personality_pack = selected_adult_packs[PACK_KIND_PERSONALITY]
            rule_pack = selected_adult_packs[PACK_KIND_RULE_SEEDS]
            self.state["resident_adult"] = {
                "schema_version": RESIDENT_ADULT_STATE_SCHEMA_VERSION,
                "implementation_status": RESIDENT_ADULT_IMPLEMENTATION_STATUS,
                "contract_hash": sha256_json(adult_contract),
                "parameter_registries": deepcopy(
                    adult_contract["parameter_registries"]
                ),
                "execution": deepcopy(adult_contract["execution"]),
                "selected_packs": selected_adult_packs,
                "pack_refs": {
                    pack_kind: adult_pack_ref(pack)
                    for pack_kind, pack in selected_adult_packs.items()
                },
                "actors": {
                    actor_id: {
                        "schema_version": RESIDENT_ADULT_ACTOR_STATE_SCHEMA_VERSION,
                        "actor_id": actor_id,
                        "initialized_by_event_id": event_id,
                        "life_stage": actor["stage"],
                        "personality_priors": None,
                        "rules": [],
                        "personality_event_id": None,
                        "rule_event_id": None,
                        "last_assessment_event_id": None,
                        "adult_seed_eligible": actor["stage"] == "capable",
                        "personality_pack_ref": (
                            adult_pack_ref(personality_pack)
                            if actor["stage"] == "capable"
                            else None
                        ),
                        "rule_pack_ref": (
                            adult_pack_ref(rule_pack)
                            if actor["stage"] == "capable"
                            else None
                        ),
                    }
                    for actor_id, actor in sorted(actors.items())
                },
            }
        if has_resident_learning:
            learning_contract = payload["resident_learning"]
            selected_learning_packs = resolve_resident_learning_packs(
                learning_contract
            )
            self.state["resident_learning"] = {
                "schema_version": RESIDENT_LEARNING_STATE_SCHEMA_VERSION,
                "implementation_status": RESIDENT_LEARNING_IMPLEMENTATION_STATUS,
                "contract_hash": sha256_json(learning_contract),
                "parameter_registries": deepcopy(
                    learning_contract["parameter_registries"]
                ),
                "execution": deepcopy(learning_contract["execution"]),
                "selected_packs": selected_learning_packs,
                "pack_refs": {
                    kind: learning_pack_ref(pack)
                    for kind, pack in selected_learning_packs.items()
                },
                "actors": {
                    actor_id: {
                        "schema_version": RESIDENT_LEARNING_ACTOR_STATE_SCHEMA_VERSION,
                        "actor_id": actor_id,
                        "initialized_by_event_id": event_id,
                        "rules": {},
                        "rule_heads": {},
                        "rule_history": [],
                        "sources": [],
                        "processed_evidence_event_ids": [],
                        "recalls": [],
                        "last_source_event_id": None,
                    }
                    for actor_id in sorted(actors)
                },
            }
        if has_resident_relation:
            relation_contract = payload["resident_relation"]
            selected_relation_packs = resolve_resident_relation_packs(
                relation_contract
            )
            self.state["resident_relation"] = {
                "schema_version": RESIDENT_RELATION_STATE_SCHEMA_VERSION,
                "implementation_status": RESIDENT_RELATION_IMPLEMENTATION_STATUS,
                "contract_hash": sha256_json(relation_contract),
                "parameter_registries": deepcopy(
                    relation_contract["parameter_registries"]
                ),
                "execution": deepcopy(relation_contract["execution"]),
                "selected_packs": selected_relation_packs,
                "pack_refs": {
                    kind: relation_pack_ref(pack)
                    for kind, pack in selected_relation_packs.items()
                },
                "actors": {
                    actor_id: {
                        **initial_relation_actor_state(),
                        "actor_id": actor_id,
                        "initialized_by_event_id": event_id,
                    }
                    for actor_id in sorted(actors)
                },
            }
        if has_resident_threat:
            threat_contract = payload["resident_threat"]
            selected_threat_packs = resolve_resident_threat_packs(
                threat_contract
            )
            self.state["resident_threat"] = {
                "schema_version": RESIDENT_THREAT_STATE_SCHEMA_VERSION,
                "implementation_status": RESIDENT_THREAT_IMPLEMENTATION_STATUS,
                "contract_hash": sha256_json(threat_contract),
                "parameter_registries": deepcopy(
                    threat_contract["parameter_registries"]
                ),
                "execution": deepcopy(threat_contract["execution"]),
                "selected_packs": selected_threat_packs,
                "pack_refs": {
                    kind: threat_pack_ref(pack)
                    for kind, pack in selected_threat_packs.items()
                },
                "actors": {
                    actor_id: {
                        **initial_threat_actor_state(),
                        "actor_id": actor_id,
                        "initialized_by_event_id": event_id,
                    }
                    for actor_id in sorted(actors)
                },
            }
        if has_resident_coordination:
            coordination_contract = payload["resident_coordination"]
            selected_coordination_packs = resolve_resident_coordination_packs(
                coordination_contract
            )
            self.state["resident_coordination"] = {
                "schema_version": RESIDENT_COORDINATION_STATE_SCHEMA_VERSION,
                "implementation_status": RESIDENT_COORDINATION_IMPLEMENTATION_STATUS,
                "contract_hash": sha256_json(coordination_contract),
                "parameter_registries": deepcopy(
                    coordination_contract["parameter_registries"]
                ),
                "execution": deepcopy(coordination_contract["execution"]),
                "selected_packs": selected_coordination_packs,
                "pack_refs": {
                    kind: coordination_pack_ref(pack)
                    for kind, pack in selected_coordination_packs.items()
                },
                "proposals": {},
                "actors": {
                    actor_id: {
                        **initial_coordination_actor_state(),
                        "actor_id": actor_id,
                        "initialized_by_event_id": event_id,
                    }
                    for actor_id in sorted(actors)
                },
                "public_response_event_ids": [],
                "participation_event_ids": [],
                "affiliation_event_ids": [],
                "outcome_event_ids": [],
                "history": [],
            }
        if has_resident_parent:
            self.state["resident_parent"] = parent_contract_commitment(
                payload["resident_parent"]
            )
        if has_resident_information:
            self.state["resident_information"] = initial_information_state(
                payload["resident_information"]
            )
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

    # @section:time_resource_and_movement_reducers - 时间、资源与 World Step 移动事实归约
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
                <= _effective_carry_capacity(self.state, destination_actor_id),
                "resource transfer exceeds destination body capacity",
            )
        source["balances"][resource] = source_value - amount
        destination["balances"][resource] = destination_value + amount
        self.state["last_fact_by_account"][source["account_id"]] = event["event_id"]
        self.state["last_fact_by_account"][destination["account_id"]] = event["event_id"]

    def _apply_resource_transformed(self, event: Mapping[str, Any]) -> None:
        """Apply one atomic recipe: input to sink plus declared output."""

        assert self.state is not None
        _require(
            "resident_ecology" in self.state,
            "resource transformation requires state-v6",
        )
        payload = event["payload"]
        validate_resource_transformation(payload)
        actor = self.state["actors"].get(event["actor_id"])
        _require(
            actor is not None
            and actor["alive"]
            and event["location_id"] == actor["location_id"],
            "resource transformation actor or location mismatch",
        )
        input_account = self.state["accounts"].get(payload["input_account_id"])
        sink_account = self.state["accounts"].get(
            payload["transformed_sink_account_id"]
        )
        output_account = self.state["accounts"].get(payload["output_account_id"])
        _require(
            input_account is not None
            and sink_account is not None
            and output_account is not None,
            "resource transformation account is unknown",
        )
        _require(
            _account_is_reachable(self.state, actor, input_account)
            and _account_is_reachable(self.state, actor, output_account),
            "resource transformation material is outside the actor context",
        )
        input_resource = payload["input_resource"]
        output_resource = payload["output_resource"]
        input_before = input_account["balances"].get(input_resource, 0)
        sink_before = sink_account["balances"].get(input_resource, 0)
        output_before = output_account["balances"].get(output_resource, 0)
        _require(
            input_before == payload["input_before_u64"]
            and sink_before == payload["transformed_sink_before_u64"]
            and output_before == payload["output_before_u64"],
            "resource transformation before-value mismatch",
        )
        input_account["balances"][input_resource] = payload["input_after_u64"]
        sink_account["balances"][input_resource] = payload[
            "transformed_sink_after_u64"
        ]
        output_account["balances"][output_resource] = payload["output_after_u64"]
        for account_id in {
            input_account["account_id"],
            sink_account["account_id"],
            output_account["account_id"],
        }:
            self.state["last_fact_by_account"][account_id] = event["event_id"]

    def _apply_resident_ecology_exposure_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        _require(
            "resident_ecology" in self.state,
            "resident ecology exposure requires state-v6",
        )
        validate_resident_ecology_exposure(event["payload"])
        payload = event["payload"]
        actor_id = payload["subject_actor_id"]
        actor = self.state["actors"].get(actor_id)
        _require(
            actor is not None
            and actor["alive"]
            and event["actor_id"] == "system:environment"
            and event["location_id"] == actor["location_id"]
            and payload["location_id"] == actor["location_id"],
            "resident ecology exposure actor or location mismatch",
        )
        _require(
            payload["pack_ref"] == self.state["resident_ecology"]["pack_ref"],
            "resident ecology exposure pack mismatch",
        )
        _require(
            set(payload["direct_cause_event_ids"]).issubset(
                set(event["parent_event_ids"])
            ),
            "resident ecology exposure causes must be direct parents",
        )
        self.state["last_fact_by_actor"][actor_id] = event["event_id"]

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

    # @section:body_lifecycle_reducers - legacy 身体、M3A 身体、出生、成长与死亡事实归约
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

    def _apply_resident_body_support_applied(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        _require("resident_body" in self.state, "resident body support requires state-v5")
        validate_resident_body_support_fact(event["payload"])
        actor_id = event["payload"]["actor_id"]
        actor = self.state["actors"].get(actor_id)
        _require(
            actor is not None
            and actor["alive"]
            and event["actor_id"] == actor_id
            and event["location_id"] == actor["location_id"],
            "resident body support actor or location mismatch",
        )
        self.state["last_fact_by_actor"][actor_id] = event["event_id"]

    def _apply_resident_care_settled(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        _require(
            payload["schema_version"]
            in {
                RESIDENT_CARE_FACT_SCHEMA_VERSION_V1,
                RESIDENT_CARE_FACT_SCHEMA_VERSION,
            },
            "resident care fact schema is invalid",
        )
        provider_id = payload["provider_actor_id"]
        target_id = payload["target_actor_id"]
        provider = self.state["actors"].get(provider_id)
        target = self.state["actors"].get(target_id)
        _require(
            provider is not None
            and target is not None
            and provider["alive"]
            and target["alive"]
            and provider["location_id"] == target["location_id"] == event["location_id"]
            and event["actor_id"] == provider_id,
            "resident care actors or location differ from settled world state",
        )
        relation = self.state.get("resident_relation")
        _require(relation is not None, "resident care requires relation state")
        selected_pack = relation["selected_packs"][PACK_KIND_RELATION_CARE_ACTION_COST]
        _require(
            payload["care_pack_ref"] == relation_pack_ref(selected_pack),
            "resident care fact differs from selected action-cost pack",
        )
        source_account = self.state["accounts"].get(payload["source_account_id"])
        _require(
            source_account is not None
            and source_account["owner_id"] == provider_id
            and source_account["balances"].get("basic_care", 0)
            == payload["source_before_u64"]
            and payload["source_after_u64"]
            == payload["source_before_u64"] - payload["amount_u64"],
            "resident care supply settlement differs from current account",
        )
        destination_account = None
        if payload["schema_version"] == RESIDENT_CARE_FACT_SCHEMA_VERSION:
            destination_account = self.state["accounts"].get(
                payload["destination_account_id"]
            )
            _require(
                destination_account is not None
                and destination_account["account_id"] == "sink:consumed"
                and destination_account["account_kind"] == "sink"
                and destination_account["balances"].get("basic_care", 0)
                == payload["destination_before_u64"]
                and payload["destination_after_u64"]
                == payload["destination_before_u64"] + payload["amount_u64"],
                "resident care sink settlement differs from current account",
            )
        provider_body = self.state["resident_body"]["actors"][provider_id]
        target_body = self.state["resident_body"]["actors"][target_id]
        for field, before in payload["provider_channels_before"].items():
            _require(
                provider_body["channels"][field] == before,
                f"resident care provider {field} before-value mismatch",
            )
        for field, before in payload["target_channels_before"].items():
            _require(
                target_body["channels"][field] == before,
                f"resident care target {field} before-value mismatch",
            )
        source_account["balances"]["basic_care"] = payload["source_after_u64"]
        if destination_account is not None:
            destination_account["balances"]["basic_care"] = payload[
                "destination_after_u64"
            ]
        provider_body["channels"].update(deepcopy(payload["provider_channels_after"]))
        target_body["channels"].update(deepcopy(payload["target_channels_after"]))
        target_body["support"]["last_care_tick"] = event["tick"]
        target_body["support"]["last_care_event_id"] = event["event_id"]
        self.state["last_fact_by_account"][source_account["account_id"]] = event["event_id"]
        if destination_account is not None:
            self.state["last_fact_by_account"][
                destination_account["account_id"]
            ] = event["event_id"]
        self.state["last_fact_by_actor"][provider_id] = event["event_id"]
        self.state["last_fact_by_actor"][target_id] = event["event_id"]

    def _apply_resident_body_exposure_recorded(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        _require("resident_body" in self.state, "resident body exposure requires state-v5")
        validate_resident_body_exposure(event["payload"])
        actor_id = event["payload"]["subject_actor_id"]
        actor = self.state["actors"].get(actor_id)
        body = self.state["resident_body"]["actors"].get(actor_id)
        _require(
            actor is not None
            and body is not None
            and actor["alive"]
            and event["location_id"] == actor["location_id"],
            "resident body exposure subject or location mismatch",
        )
        _require(
            event["payload"]["pack_ref"] == body["pack_ref"],
            "resident body exposure pack mismatch",
        )
        body["pending_exposures"].append(
            {"event_id": event["event_id"], "payload": deepcopy(event["payload"])}
        )
        self.state["last_fact_by_actor"][actor_id] = event["event_id"]

    def _apply_resident_body_state_changed(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        _require("resident_body" in self.state, "resident body transition requires state-v5")
        payload = event["payload"]
        actor_id = payload.get("actor_id")
        actor = self.state["actors"].get(actor_id)
        body = self.state["resident_body"]["actors"].get(actor_id)
        _require(
            actor is not None
            and body is not None
            and actor["alive"]
            and event["actor_id"] == "system:lifecycle"
            and event["location_id"] == actor["location_id"],
            "resident body transition actor or location mismatch",
        )
        parent_ids = set(event["parent_event_ids"])
        validate_body_transition_payload(
            payload,
            body_state=body,
            pack=self.state["resident_body"]["selected_pack"],
            direct_parent_ids=parent_ids,
        )
        time_parents = [
            self._events_by_id[parent_id]
            for parent_id in event["parent_event_ids"]
            if self._events_by_id[parent_id]["kind"] == "time_advanced"
        ]
        _require(
            len(time_parents) == 1 and time_parents[0]["tick"] == event["tick"],
            "resident body transition requires its same-step time parent",
        )
        action_fact_kinds = {
            "resource_transferred",
            "resource_transformed",
            "resident_body_support_applied",
            "resident_care_settled",
            "actor_moved",
            "move_progressed",
        }
        action_facts = [
            self._events_by_id[parent_id]
            for parent_id in event["parent_event_ids"]
            if self._events_by_id[parent_id]["kind"] in action_fact_kinds
            and (
                self._events_by_id[parent_id]["actor_id"] == actor_id
                or (
                    self._events_by_id[parent_id]["kind"]
                    == "resident_care_settled"
                    and self._events_by_id[parent_id]["payload"][
                        "target_actor_id"
                    ]
                    == actor_id
                )
            )
        ]
        ecology_exposures = [
            self._events_by_id[parent_id]
            for parent_id in event["parent_event_ids"]
            if self._events_by_id[parent_id]["kind"]
            == "resident_ecology_exposure_recorded"
        ]
        _require(
            len(ecology_exposures) <= 1,
            "resident body transition permits at most one ecology exposure per step",
        )
        expected_payload = build_body_transition_payload(
            actor_id=actor_id,
            body_state=body,
            pack=self.state["resident_body"]["selected_pack"],
            execution_mode=self.state["resident_body"]["execution"]["mode"],
            tick=event["tick"],
            time_event_id=time_parents[0]["event_id"],
            location_id=actor["location_id"],
            action_facts=action_facts,
            pending_exposures=body["pending_exposures"],
            external_causes=[
                {
                    "event_id": exposure["event_id"],
                    "cause_kind": exposure["payload"]["cause_kind"],
                    "contributions": exposure["payload"]["contributions"],
                }
                for exposure in ecology_exposures
            ],
        )
        _require(
            payload == expected_payload,
            "resident body transition differs from deterministic causal recomputation",
        )
        exposure_parent_ids = {
            parent_id
            for parent_id in parent_ids
            if self._events_by_id[parent_id]["kind"]
            == "resident_body_exposure_recorded"
        }
        pending_exposure_ids = {
            exposure["event_id"] for exposure in body["pending_exposures"]
        }
        _require(
            exposure_parent_ids == pending_exposure_ids,
            "resident body transition must consume every pending exposure exactly once",
        )
        for cause in payload["causes"]:
            source = self._events_by_id[cause["event_id"]]
            _require(
                source["tick"] <= event["tick"]
                and (
                    source["actor_id"] == actor_id
                    or source["kind"]
                    in {
                        "time_advanced",
                        "resident_body_exposure_recorded",
                        "resident_ecology_exposure_recorded",
                    }
                ),
                "resident body cause is not a same-body action or controlled world source",
            )
        body["channels"] = deepcopy(payload["after_channels"])
        body["support"] = deepcopy(payload["support_after"])
        body["capabilities"] = deepcopy(payload["capabilities_after"])
        body["pending_exposures"] = []
        body["last_transition_event_id"] = event["event_id"]
        self.state["last_fact_by_actor"][actor_id] = event["event_id"]

    def _apply_actor_born(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        _require(
            "resident_body" not in self.state,
            "M3A reference state does not authorize birth/newborn body defaults",
        )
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
        if "resident_action" in self.state:
            self.state["resident_action"]["actors"][actor_id] = {
                "schema_version": RESIDENT_ACTION_ACTOR_STATE_SCHEMA_VERSION,
                "actor_id": actor_id,
                "initialized_by_event_id": event["event_id"],
                "record_heads": {},
            }
        if "resident_adult" in self.state:
            self.state["resident_adult"]["actors"][actor_id] = {
                "schema_version": RESIDENT_ADULT_ACTOR_STATE_SCHEMA_VERSION,
                "actor_id": actor_id,
                "initialized_by_event_id": event["event_id"],
                "life_stage": "dependent",
                "personality_priors": None,
                "rules": [],
                "personality_event_id": None,
                "rule_event_id": None,
                "last_assessment_event_id": None,
                "adult_seed_eligible": False,
                "personality_pack_ref": None,
                "rule_pack_ref": None,
            }
        self.state["last_fact_by_actor"][actor_id] = event["event_id"]

    def _apply_actor_grew(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        payload = event["payload"]
        actor = self.state["actors"].get(payload["actor_id"])
        _require(actor is not None and actor["alive"], "unknown growth actor")
        _require(actor["stage"] == payload["from_stage"], "growth source stage mismatch")
        _require(payload["from_stage"] == "dependent" and payload["to_stage"] == "capable", "unsupported growth transition")
        actor["stage"] = payload["to_stage"]
        if "resident_adult" in self.state:
            adult_actor = self.state["resident_adult"]["actors"][actor["actor_id"]]
            adult_actor["life_stage"] = payload["to_stage"]
            _require(
                adult_actor["personality_priors"] is None
                and adult_actor["rules"] == []
                and adult_actor["personality_event_id"] is None
                and adult_actor["rule_event_id"] is None,
                "maturity cannot silently grant adult priors or rules",
            )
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
        if "resident_body" in self.state:
            body = self.state["resident_body"]["actors"][actor["actor_id"]]
            _require(
                payload.get("body_transition_event_id")
                == body["last_transition_event_id"],
                "M3A death must cite the latest resident body transition",
            )
            _require(
                payload.get("death_tick") == event["tick"]
                and payload.get("death_location_id") == actor["location_id"],
                "M3A death time or place mismatch",
            )
            body["death_event_id"] = event["event_id"]
        for target_id in _blocked_targets(self.state, actor["actor_id"]):
            self.state["body_blocks"].pop(target_id, None)
            self.state["last_fact_by_object"][target_id] = event["event_id"]
        self.state["last_fact_by_actor"][actor["actor_id"]] = event["event_id"]

    # @section:action_signal_and_physical_reducers - 行动、信号与对象/空间物理事实归约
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
        if (
            isinstance(commitment, Mapping)
            and commitment.get("operation") == "provide_basic_care"
        ):
            relation = self.state.get("resident_relation")
            _require(relation is not None, "resident care action requires relation state")
            _require(
                commitment.get("care_pack_ref")
                == relation["pack_refs"][PACK_KIND_RELATION_CARE_ACTION_COST],
                "resident care action differs from the selected action-cost pack",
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

    # @section:private_evidence_and_memory_reducers - 观察、解释、信念、记忆与决策私有状态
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

    def _apply_adult_personality_seeded(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        adult_actor = self.state["resident_adult"]["actors"][event["actor_id"]]
        _require(
            adult_actor["adult_seed_eligible"]
            and adult_actor["personality_event_id"] is None,
            "adult personality seed is ineligible or already present",
        )
        adult_actor["personality_priors"] = deepcopy(event["payload"]["priors"])
        adult_actor["personality_event_id"] = event["event_id"]

    def _apply_adult_rules_seeded(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        adult_actor = self.state["resident_adult"]["actors"][event["actor_id"]]
        _require(
            adult_actor["adult_seed_eligible"] and adult_actor["rule_event_id"] is None,
            "adult rule seed is ineligible or already present",
        )
        rules = deepcopy(event["payload"]["rules"])
        adult_actor["rules"] = rules
        adult_actor["rule_pack_ref"] = deepcopy(event["payload"]["pack_ref"])
        adult_actor["rule_event_id"] = event["event_id"]
        agency_actor = self.state["resident_agency"]["actors"][event["actor_id"]]
        _require(
            agency_actor["last_knowledge_event_id"] is None,
            "resident agency knowledge has already been seeded",
        )
        agency_actor["knowledge_items"] = [
            project_rule_to_agency_knowledge(
                rule,
                actor_id=event["actor_id"],
                source_event_id=event["event_id"],
            )
            for rule in rules
        ]
        agency_actor["last_knowledge_event_id"] = event["event_id"]

    def _apply_adult_personality_assessed(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        adult_actor = self.state["resident_adult"]["actors"][event["actor_id"]]
        _require(
            event["payload"]["personality_event_id"]
            == adult_actor["personality_event_id"]
            and event["payload"]["rule_event_id"] == adult_actor["rule_event_id"],
            "adult personality assessment differs from current seed heads",
        )
        adult_actor["last_assessment_event_id"] = event["event_id"]

    def _learning_actor(self, event: Mapping[str, Any]) -> dict[str, Any]:
        assert self.state is not None
        learning = self.state.get("resident_learning")
        _require(learning is not None, "resident learning state is unavailable")
        actor = learning["actors"].get(event["actor_id"])
        _require(actor is not None, "resident learning actor is unknown")
        return actor

    def _learning_memory_pack_and_ref(
        self,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Resolve the config-authoritative M5 memory pack, including parent overlays."""

        assert self.state is not None
        learning = self.state.get("resident_learning")
        _require(learning is not None, "resident learning state is unavailable")
        selected_pack = learning["selected_packs"][
            PACK_KIND_LEARNING_MEMORY_LIFECYCLE
        ]
        expected_ref = learning["pack_refs"][
            PACK_KIND_LEARNING_MEMORY_LIFECYCLE
        ]
        expected_hash = selected_pack["content_sha256"]
        parent = self.state.get("resident_parent")
        overlay = None if parent is None else parent.get("calibration_overlay")
        if overlay is not None:
            commitment = overlay["values"]["learning_memory_pack"]
            expected_ref = commitment["effective_pack_ref"]
            expected_hash = commitment["effective_content_sha256"]
        matches = [
            pack
            for pack in learning["parameter_registries"][
                PACK_KIND_LEARNING_MEMORY_LIFECYCLE
            ]["packs"]
            if learning_pack_ref(pack) == expected_ref
            and pack["content_sha256"] == expected_hash
        ]
        _require(
            len(matches) == 1,
            "resident learning memory authority must resolve exactly once",
        )
        return matches[0], expected_ref

    def _require_learning_pack_ref(
        self, supplied_ref: Mapping[str, Any], pack_kind: str
    ) -> None:
        assert self.state is not None
        learning = self.state.get("resident_learning")
        _require(learning is not None, "resident learning state is unavailable")
        if pack_kind == PACK_KIND_LEARNING_MEMORY_LIFECYCLE:
            _, expected_ref = self._learning_memory_pack_and_ref()
        else:
            expected_ref = learning["pack_refs"][pack_kind]
        _require(
            supplied_ref == expected_ref,
            f"resident learning {pack_kind} ref differs from config authority",
        )

    def _require_learning_pack_refs(
        self, supplied_refs: Mapping[str, Any]
    ) -> None:
        self._require_learning_pack_ref(
            supplied_refs[PACK_KIND_LEARNING_MEMORY_LIFECYCLE],
            PACK_KIND_LEARNING_MEMORY_LIFECYCLE,
        )
        self._require_learning_pack_ref(
            supplied_refs[PACK_KIND_LEARNING_UPDATE_REVISION],
            PACK_KIND_LEARNING_UPDATE_REVISION,
        )

    def _apply_resident_rule_imported(self, event: Mapping[str, Any]) -> None:
        actor = self._learning_actor(event)
        self._require_learning_pack_refs(event["payload"]["pack_refs"])
        rule = validate_learning_rule(event["payload"]["rule"])
        rule_id = rule["rule_id"]
        _require(rule_id not in actor["rules"], "resident rule import is duplicated")
        actor["rules"][rule_id] = rule
        actor["rule_heads"][rule_id] = event["event_id"]
        actor["rule_history"].append(
            {"event_id": event["event_id"], "kind": event["kind"], "rule": rule}
        )

    def _apply_resident_learning_source_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        actor = self._learning_actor(event)
        self._require_learning_pack_ref(
            event["payload"]["pack_ref"], PACK_KIND_LEARNING_SOURCE_LINEAGE
        )
        source = validate_learning_source(event["payload"]["source"])
        evidence = [self._events_by_id[event_id] for event_id in source["evidence_event_ids"]]
        if source["stage"] == SOURCE_DIRECT_OUTCOME:
            settlements = [item for item in evidence if item["kind"] == "action_settled"]
            _require(
                len(settlements) == 1
                and settlements[0]["actor_id"] == event["actor_id"],
                "direct learning outcome must be the owner's settled action",
            )
        elif source["stage"] == SOURCE_OBSERVED_DEMONSTRATION:
            settlements = [item for item in evidence if item["kind"] == "action_settled"]
            _require(
                len(settlements) == 1
                and settlements[0]["actor_id"] != event["actor_id"]
                and settlements[0]["actor_id"] == source["observed_actor_id"]
                and settlements[0]["location_id"] == event["location_id"]
                and self.state["actors"][event["actor_id"]].get("space_id") is None
                and self.state["actors"][settlements[0]["actor_id"]].get("space_id")
                is None,
                "observed demonstration must be another actor's local settled action",
            )
        elif source["stage"] == SOURCE_EXPRESSION_OR_RECORD:
            object_id = source["carrier_object_id"]
            state_actor = self.state["actors"][event["actor_id"]]
            _require(
                isinstance(object_id, str)
                and object_id in self.state.get("objects", {})
                and self.state["last_fact_by_object"].get(object_id)
                in source["evidence_event_ids"]
                and _object_is_accessible_to_actor(self.state, state_actor, object_id),
                "sourced learning record must be the actor's current accessible physical carrier",
            )
        memory_pack, _ = self._learning_memory_pack_and_ref()
        capacity = memory_pack["values"]["source_capacity_u64"]
        _require(len(actor["sources"]) < capacity, "resident learning source capacity reached")
        _require(
            source["source_id"] not in {item["source"]["source_id"] for item in actor["sources"]},
            "resident learning source ID is duplicated",
        )
        actor["sources"].append(
            {"event_id": event["event_id"], "source": source}
        )
        for evidence_event_id in source["evidence_event_ids"]:
            if evidence_event_id not in actor["processed_evidence_event_ids"]:
                actor["processed_evidence_event_ids"].append(evidence_event_id)
        actor["last_source_event_id"] = event["event_id"]

    def _apply_resident_rule_formed(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        actor = self._learning_actor(event)
        self._require_learning_pack_refs(event["payload"]["pack_refs"])
        rule = validate_learning_rule(event["payload"]["rule"])
        rule_id = rule["rule_id"]
        memory_pack, _ = self._learning_memory_pack_and_ref()
        capacity = memory_pack["values"]["rule_capacity_u64"]
        _require(len(actor["rules"]) < capacity, "resident learning rule capacity reached")
        _require(rule_id not in actor["rules"], "resident learned rule is duplicated")
        actor["rules"][rule_id] = rule
        actor["rule_heads"][rule_id] = event["event_id"]
        actor["rule_history"].append(
            {"event_id": event["event_id"], "kind": event["kind"], "rule": rule}
        )

    def _apply_resident_rule_revised(self, event: Mapping[str, Any]) -> None:
        actor = self._learning_actor(event)
        self._require_learning_pack_refs(event["payload"]["pack_refs"])
        rule = validate_learning_rule(event["payload"]["rule"])
        rule_id = rule["rule_id"]
        _require(
            actor["rule_heads"].get(rule_id)
            == event["payload"]["previous_head_event_id"],
            "resident learned rule revision head mismatch",
        )
        actor["rules"][rule_id] = rule
        actor["rule_heads"][rule_id] = event["event_id"]
        actor["rule_history"].append(
            {"event_id": event["event_id"], "kind": event["kind"], "rule": rule}
        )

    def _apply_resident_rule_lifecycle_changed(
        self, event: Mapping[str, Any]
    ) -> None:
        actor = self._learning_actor(event)
        self._require_learning_pack_refs(event["payload"]["pack_refs"])
        rule = validate_learning_rule(event["payload"]["rule"])
        rule_id = rule["rule_id"]
        _require(
            actor["rule_heads"].get(rule_id)
            == event["payload"]["previous_head_event_id"],
            "resident learned rule lifecycle head mismatch",
        )
        actor["rules"][rule_id] = rule
        actor["rule_heads"][rule_id] = event["event_id"]
        actor["rule_history"].append(
            {"event_id": event["event_id"], "kind": event["kind"], "rule": rule}
        )

    def _apply_resident_rule_recalled(self, event: Mapping[str, Any]) -> None:
        actor = self._learning_actor(event)
        payload = event["payload"]
        self._require_learning_pack_ref(
            payload["pack_ref"], PACK_KIND_LEARNING_MEMORY_LIFECYCLE
        )
        rule_id = payload["rule_id"]
        _require(
            actor["rule_heads"].get(rule_id) == payload["rule_head_event_id"],
            "resident learned rule recall head mismatch",
        )
        actor["rules"][rule_id]["lifecycle"]["last_recalled_tick"] = event["tick"]
        actor["recalls"].append(
            {
                "event_id": event["event_id"],
                "decision_id": payload["decision_id"],
                "rule_id": rule_id,
                "rule_head_event_id": payload["rule_head_event_id"],
            }
        )

    # @section:resident_relation_reducers - M6 私有来源、归因、边与生命周期归约
    def _relation_actor(self, event: Mapping[str, Any]) -> dict[str, Any]:
        assert self.state is not None
        relation = self.state.get("resident_relation")
        _require(relation is not None, "resident relation state is unavailable")
        actor = relation["actors"].get(event["actor_id"])
        _require(actor is not None, "resident relation actor is unknown")
        return actor

    def _require_relation_pack_ref(
        self, supplied_ref: Mapping[str, Any], pack_kind: str
    ) -> None:
        assert self.state is not None
        relation = self.state.get("resident_relation")
        _require(relation is not None, "resident relation state is unavailable")
        _require(
            supplied_ref == relation["pack_refs"][pack_kind],
            f"resident relation {pack_kind} ref differs from config authority",
        )

    def _apply_resident_relation_source_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        actor = self._relation_actor(event)
        self._require_relation_pack_ref(
            event["payload"]["pack_ref"], PACK_KIND_RELATION_EVIDENCE_UPDATE
        )
        source = validate_relation_source(event["payload"]["source"])
        _require(
            source["target_actor_id"] in self.state["actors"],
            "resident relation source target is unknown",
        )
        _require(
            source["source_id"] not in actor["sources"],
            "resident relation source ID is duplicated",
        )
        capacity = self.state["resident_relation"]["selected_packs"][
            PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS
        ]["values"]["source_capacity_u64"]
        _require(len(actor["sources"]) < capacity, "resident relation source capacity reached")
        _require(
            all(event_id in self._events_by_id for event_id in source["evidence_event_ids"]),
            "resident relation source evidence is unavailable during replay",
        )
        actor["sources"][source["source_id"]] = {
            "event_id": event["event_id"],
            "source": source,
        }
        for evidence_event_id in source["evidence_event_ids"]:
            if evidence_event_id not in actor["processed_evidence_event_ids"]:
                actor["processed_evidence_event_ids"].append(evidence_event_id)
        actor["history"].append(
            {"event_id": event["event_id"], "kind": event["kind"], "source_id": source["source_id"]}
        )

    def _apply_resident_relation_attribution_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        actor = self._relation_actor(event)
        self._require_relation_pack_ref(
            event["payload"]["pack_ref"], PACK_KIND_RELATION_EVIDENCE_UPDATE
        )
        attribution = validate_relation_attribution(event["payload"]["attribution"])
        _require(
            attribution["attribution_id"] not in actor["attributions"],
            "resident relation attribution ID is duplicated",
        )
        source_records = [
            record
            for record in actor["sources"].values()
            if record["event_id"] == event["payload"]["source_event_id"]
        ]
        _require(len(source_records) == 1, "resident relation attribution source is not owner-private")
        actor["attributions"][attribution["attribution_id"]] = {
            "event_id": event["event_id"],
            "attribution": attribution,
        }
        actor["history"].append(
            {
                "event_id": event["event_id"],
                "kind": event["kind"],
                "attribution_id": attribution["attribution_id"],
            }
        )

    def _apply_resident_relation_edge_updated(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        actor = self._relation_actor(event)
        payload = event["payload"]
        self._require_relation_pack_ref(
            payload["pack_refs"][PACK_KIND_RELATION_EVIDENCE_UPDATE],
            PACK_KIND_RELATION_EVIDENCE_UPDATE,
        )
        self._require_relation_pack_ref(
            payload["pack_refs"][PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS],
            PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS,
        )
        target_actor_id = payload["target_actor_id"]
        edges = actor["edges"]
        if target_actor_id not in edges:
            capacity = self.state["resident_relation"]["selected_packs"][
                PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS
            ]["values"]["edge_capacity_u64"]
            _require(len(edges) < capacity, "resident relation edge capacity reached")
            edges[target_actor_id] = {
                "schema_version": RESIDENT_RELATION_EDGE_SCHEMA_VERSION,
                "owner_actor_id": event["actor_id"],
                "target_actor_id": target_actor_id,
                "components": {},
                "reciprocity_history": [],
                "last_event_id": None,
            }
        edge = edges[target_actor_id]
        key = relation_component_key(payload["dimension"], payload["domain"])
        component = edge["components"].get(key)
        before = 0 if component is None else component["estimate_i64"]
        prior_roots = [] if component is None else component["independent_root_source_ids"]
        prior_head = None if component is None else component["last_event_id"]
        _require(
            payload["before_estimate_i64"] == before
            and payload["previous_head_event_id"] == prior_head,
            "resident relation edge current head mismatch",
        )
        attribution_records = [
            record
            for record in actor["attributions"].values()
            if record["event_id"] == payload["attribution_event_id"]
        ]
        _require(len(attribution_records) == 1, "resident relation edge attribution is unavailable")
        outcome = apply_relation_delta(
            before_estimate_i64=before,
            attribution=attribution_records[0]["attribution"],
            evidence_pack=self.state["resident_relation"]["selected_packs"][
                PACK_KIND_RELATION_EVIDENCE_UPDATE
            ],
            lifecycle_pack=self.state["resident_relation"]["selected_packs"][
                PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS
            ],
            prior_root_source_ids=prior_roots,
        )
        for field in (
            "before_estimate_i64",
            "requested_delta_i64",
            "applied_delta_i64",
            "after_estimate_i64",
            "hysteresis_reason",
            "independent_root_source_ids",
        ):
            _require(payload[field] == outcome[field], f"resident relation edge {field} differs from reducer")
        if component is None:
            component = {
                "schema_version": RESIDENT_RELATION_COMPONENT_SCHEMA_VERSION,
                "component_key": key,
                "dimension": payload["dimension"],
                "domain": payload["domain"],
                "estimate_i64": 0,
                "last_evidence_tick": None,
                "last_update_tick": 0,
                "independent_root_source_ids": [],
                "source_event_ids": [],
                "attribution_event_ids": [],
                "last_event_id": None,
            }
            edge["components"][key] = component
        component["estimate_i64"] = outcome["after_estimate_i64"]
        component["last_evidence_tick"] = event["tick"]
        component["last_update_tick"] = event["tick"]
        component["independent_root_source_ids"] = deepcopy(outcome["independent_root_source_ids"])
        component["source_event_ids"].append(payload["source_event_id"])
        component["attribution_event_ids"].append(payload["attribution_event_id"])
        component["last_event_id"] = event["event_id"]
        if payload["dimension"] == "reciprocity_history":
            edge["reciprocity_history"].append(
                {
                    "event_id": event["event_id"],
                    "source_event_id": payload["source_event_id"],
                    "attribution_event_id": payload["attribution_event_id"],
                    "applied_delta_i64": payload["applied_delta_i64"],
                }
            )
        edge["last_event_id"] = event["event_id"]
        actor["history"].append(
            {"event_id": event["event_id"], "kind": event["kind"], "target_actor_id": target_actor_id, "component_key": key}
        )

    def _apply_resident_relation_lifecycle_changed(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        actor = self._relation_actor(event)
        payload = event["payload"]
        self._require_relation_pack_ref(
            payload["pack_ref"], PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS
        )
        edge = actor["edges"].get(payload["target_actor_id"])
        _require(edge is not None, "resident relation lifecycle edge is unavailable")
        component = edge["components"].get(payload["component_key"])
        _require(component is not None, "resident relation lifecycle component is unavailable")
        lifecycle_pack = self.state["resident_relation"]["selected_packs"][
            PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS
        ]
        _require(
            component["last_event_id"] == payload["previous_head_event_id"]
            and component["estimate_i64"] == payload["before_estimate_i64"]
            and event["tick"] - component["last_update_tick"]
            >= lifecycle_pack["values"]["decay_interval_ticks"],
            "resident relation lifecycle head or interval is invalid",
        )
        expected_after = decay_relation_estimate(
            before_estimate_i64=component["estimate_i64"],
            lifecycle_pack=lifecycle_pack,
        )
        _require(
            payload["after_estimate_i64"] == expected_after,
            "resident relation lifecycle estimate differs from registered decay",
        )
        component["estimate_i64"] = expected_after
        component["last_update_tick"] = event["tick"]
        component["last_event_id"] = event["event_id"]
        edge["last_event_id"] = event["event_id"]
        actor["history"].append(
            {
                "event_id": event["event_id"],
                "kind": event["kind"],
                "target_actor_id": payload["target_actor_id"],
                "component_key": payload["component_key"],
            }
        )

    # @section:resident_threat_reducers - M7A private intent/evidence and public consequence heads
    def _threat_actor(self, event: Mapping[str, Any]) -> dict[str, Any]:
        assert self.state is not None
        threat = self.state.get("resident_threat")
        _require(threat is not None, "resident threat state is unavailable")
        actor = threat["actors"].get(event["actor_id"])
        _require(actor is not None, "resident threat actor is unknown")
        return actor

    def _apply_resident_threat_intent_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        actor = self._threat_actor(event)
        intent = deepcopy(event["payload"]["intent"])
        intent_id = intent["intent_id"]
        _require(intent_id not in actor["intents"], "threat intent ID is duplicated")
        actor["intents"][intent_id] = {
            "event_id": event["event_id"],
            "intent": intent,
        }
        actor["history"].append({"event_id": event["event_id"], "kind": event["kind"], "intent_id": intent_id})

    def _apply_resident_threat_interpretation_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        actor = self._threat_actor(event)
        interpretation = deepcopy(event["payload"]["interpretation"])
        interpretation_id = interpretation["interpretation_id"]
        _require(interpretation_id not in actor["interpretations"], "threat interpretation ID is duplicated")
        actor["interpretations"][interpretation_id] = {
            "event_id": event["event_id"],
            "interpretation": interpretation,
        }
        actor["history"].append({"event_id": event["event_id"], "kind": event["kind"], "interpretation_id": interpretation_id})

    def _apply_resident_threat_options_generated(
        self, event: Mapping[str, Any]
    ) -> None:
        actor = self._threat_actor(event)
        actor["option_sets"][event["event_id"]] = {
            "interpretation_event_id": event["payload"]["interpretation_event_id"],
            "options": deepcopy(event["payload"]["options"]),
        }
        actor["history"].append({"event_id": event["event_id"], "kind": event["kind"]})

    def _apply_resident_attack_contact_resolved(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        contact = event["payload"]["contact"]
        attacker = self.state["actors"].get(contact["attacker_actor_id"])
        target = self.state["actors"].get(contact["target_actor_id"])
        _require(
            attacker is not None
            and target is not None
            and attacker["location_id"] == event["location_id"],
            "attack contact must remain in the attacker's settled physical context",
        )
        if contact["outcome"] == "HIT":
            _require(
                target["location_id"] == event["location_id"],
                "successful attack contact requires a co-located target",
            )
        _require(contact["resource_transferred"] is False, "attack contact cannot mutate resources")
        self.state["last_fact_by_actor"][attacker["actor_id"]] = event["event_id"]
        self.state["last_fact_by_actor"][target["actor_id"]] = event["event_id"]

    def _apply_resident_threat_response_settled(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        payload = event["payload"]
        _require(payload["recognition_claimed"] is False, "coerced response cannot mutate recognition")
        self.state["last_fact_by_actor"][payload["target_actor_id"]] = event["event_id"]

    def _apply_resident_threat_observation_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        actor = self._threat_actor(event)
        observation = deepcopy(event["payload"]["observation"])
        observation_id = observation["observation_id"]
        _require(observation_id not in actor["observations"], "threat observation ID is duplicated")
        _require(observation["source_event_id"] in self._events_by_id, "threat observation source is unavailable")
        actor["observations"][observation_id] = {
            **observation,
            "event_id": event["event_id"],
        }
        if observation["source_event_id"] not in actor["processed_world_event_ids"]:
            actor["processed_world_event_ids"].append(observation["source_event_id"])
        actor["history"].append({"event_id": event["event_id"], "kind": event["kind"], "observation_id": observation_id})

    def _apply_resident_threat_attribution_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        actor = self._threat_actor(event)
        attribution = deepcopy(event["payload"]["attribution"])
        attribution_id = attribution["attribution_id"]
        _require(attribution_id not in actor["attributions"], "threat attribution ID is duplicated")
        _require(
            any(record["event_id"] == event["payload"]["observation_event_id"] for record in actor["observations"].values()),
            "threat attribution observation is not owner-private",
        )
        actor["attributions"][attribution_id] = {
            "event_id": event["event_id"],
            "attribution": attribution,
        }
        actor["history"].append({"event_id": event["event_id"], "kind": event["kind"], "attribution_id": attribution_id})

    def _apply_resident_threat_edge_updated(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        actor = self._threat_actor(event)
        payload = event["payload"]
        edge = actor["edges"].get(payload["edge_key"])
        before = 0 if edge is None else edge["estimate_i64"]
        prior_head = None if edge is None else edge["last_event_id"]
        _require(before == payload["before_estimate_i64"] and prior_head == payload["previous_head_event_id"], "threat edge current head mismatch")
        attribution_records = [record for record in actor["attributions"].values() if record["event_id"] == payload["attribution_event_id"]]
        _require(len(attribution_records) == 1, "threat edge attribution is unavailable")
        result = apply_threat_delta(
            before_estimate_i64=before,
            attribution=attribution_records[0]["attribution"],
            attribution_pack=self.state["resident_threat"]["selected_packs"][PACK_KIND_THREAT_ATTRIBUTION],
        )
        _require(
            payload["applied_delta_i64"] == result["applied_delta_i64"]
            and payload["after_estimate_i64"] == result["after_estimate_i64"],
            "threat edge delta differs from selected pack",
        )
        actor["edges"][payload["edge_key"]] = {
            "edge_key": payload["edge_key"],
            "owner_actor_id": payload["owner_actor_id"],
            "target_actor_id": payload["target_actor_id"],
            "dimension": payload["dimension"],
            "estimate_i64": result["after_estimate_i64"],
            "source_event_ids": ([] if edge is None else edge["source_event_ids"]) + [payload["source_event_id"]],
            "last_update_tick": event["tick"],
            "last_event_id": event["event_id"],
        }
        actor["history"].append({"event_id": event["event_id"], "kind": event["kind"], "edge_key": payload["edge_key"]})

    def _apply_resident_threat_lifecycle_changed(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        actor = self._threat_actor(event)
        payload = event["payload"]
        edge = actor["edges"].get(payload["edge_key"])
        _require(edge is not None and edge["last_event_id"] == payload["previous_head_event_id"] and edge["estimate_i64"] == payload["before_estimate_i64"], "threat lifecycle head is invalid")
        pack = self.state["resident_threat"]["selected_packs"][PACK_KIND_THREAT_ATTRIBUTION]
        _require(event["tick"] - edge["last_update_tick"] >= pack["values"]["decay_interval_ticks"], "threat lifecycle interval is not reached")
        expected = decay_threat_estimate(before_estimate_i64=edge["estimate_i64"], attribution_pack=pack)
        _require(expected == payload["after_estimate_i64"], "threat lifecycle decay differs from selected pack")
        edge["estimate_i64"] = expected
        edge["last_update_tick"] = event["tick"]
        edge["last_event_id"] = event["event_id"]
        actor["history"].append({"event_id": event["event_id"], "kind": event["kind"], "edge_key": payload["edge_key"]})

    # @section:resident_coordination_reducers - append-only M7B evidence, never group authority
    def _coordination_actor(self, event: Mapping[str, Any]) -> dict[str, Any]:
        assert self.state is not None
        coordination = self.state.get("resident_coordination")
        _require(coordination is not None, "resident coordination state is unavailable")
        actor = coordination["actors"].get(event["actor_id"])
        _require(actor is not None, "resident coordination actor is unknown")
        return actor

    def _apply_resident_coordination_proposal_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        coordination = self.state["resident_coordination"]
        proposal = deepcopy(event["payload"]["proposal"])
        proposal_id = proposal["proposal_id"]
        _require(
            proposal_id not in coordination["proposals"],
            "resident coordination proposal ID is duplicated",
        )
        coordination["proposals"][proposal_id] = {
            "event_id": event["event_id"],
            "proposal": proposal,
        }
        coordination["history"].append(
            {
                "event_id": event["event_id"],
                "kind": event["kind"],
                "actor_id": event["actor_id"],
                "proposal_id": proposal_id,
            }
        )

    def _apply_resident_coordination_received(
        self, event: Mapping[str, Any]
    ) -> None:
        actor = self._coordination_actor(event)
        proposal_id = event["payload"]["proposal_id"]
        _require(
            not any(item["proposal_id"] == proposal_id for item in actor["receptions"]),
            "resident coordination reception is duplicated for this actor",
        )
        record = {
            "event_id": event["event_id"],
            "proposal_id": proposal_id,
            "delivery_event_id": event["payload"]["delivery_event_id"],
            "forced_presence_only": event["payload"]["forced_presence_only"],
        }
        actor["receptions"].append(record)
        actor["history"].append(
            {"event_id": event["event_id"], "kind": event["kind"], "proposal_id": proposal_id}
        )

    def _apply_resident_coordination_interpreted(
        self, event: Mapping[str, Any]
    ) -> None:
        actor = self._coordination_actor(event)
        proposal_id = event["payload"]["proposal_id"]
        _require(
            any(
                item["event_id"] == event["payload"]["received_event_id"]
                for item in actor["receptions"]
            ),
            "resident coordination interpretation has no owner reception",
        )
        actor["interpretations"].append(
            {
                "event_id": event["event_id"],
                "proposal_id": proposal_id,
                "interpretation_code": event["payload"]["interpretation_code"],
                "belief_head_event_ids": deepcopy(
                    event["payload"]["belief_head_event_ids"]
                ),
                "relation_head_event_ids": deepcopy(
                    event["payload"]["relation_head_event_ids"]
                ),
                "m7a_evidence_event_ids": deepcopy(
                    event["payload"]["m7a_evidence_event_ids"]
                ),
                "m7a_evidence_adapter_records": deepcopy(
                    event["payload"]["m7a_evidence_adapter_records"]
                ),
            }
        )
        actor["history"].append(
            {"event_id": event["event_id"], "kind": event["kind"], "proposal_id": proposal_id}
        )

    def _apply_resident_coordination_response_claimed(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        coordination = self.state["resident_coordination"]
        coordination["public_response_event_ids"].append(event["event_id"])
        coordination["history"].append(
            {
                "event_id": event["event_id"],
                "kind": event["kind"],
                "actor_id": event["actor_id"],
                "proposal_id": event["payload"]["proposal_id"],
            }
        )

    def _apply_resident_coordination_response_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        actor = self._coordination_actor(event)
        proposal_id = event["payload"]["proposal_id"]
        actor["responses"].append(
            {
                "event_id": event["event_id"],
                "proposal_id": proposal_id,
                "response_kind": event["payload"]["response_kind"],
                "interpretation_event_id": event["payload"][
                    "interpretation_event_id"
                ],
                "response_claim_event_id": event["payload"][
                    "response_claim_event_id"
                ],
            }
        )
        actor["history"].append(
            {"event_id": event["event_id"], "kind": event["kind"], "proposal_id": proposal_id}
        )

    def _apply_resident_coordination_participation_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        coordination = self.state["resident_coordination"]
        actor = self._coordination_actor(event)
        coordination["participation_event_ids"].append(event["event_id"])
        actor["participation_event_ids"].append(event["event_id"])
        summary = {
            "event_id": event["event_id"],
            "kind": event["kind"],
            "actor_id": event["actor_id"],
            "proposal_id": event["payload"]["proposal_id"],
        }
        coordination["history"].append(summary)
        actor["history"].append(deepcopy(summary))

    def _apply_resident_affiliation_claim_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        coordination = self.state["resident_coordination"]
        actor = self._coordination_actor(event)
        coordination["affiliation_event_ids"].append(event["event_id"])
        actor["affiliation_event_ids"].append(event["event_id"])
        summary = {
            "event_id": event["event_id"],
            "kind": event["kind"],
            "actor_id": event["actor_id"],
            "proposal_id": event["payload"]["proposal_id"],
            "transition": event["payload"]["transition"],
        }
        coordination["history"].append(summary)
        actor["history"].append(deepcopy(summary))

    def _apply_resident_coordination_outcome_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        coordination = self.state["resident_coordination"]
        coordination["outcome_event_ids"].append(event["event_id"])
        coordination["history"].append(
            {
                "event_id": event["event_id"],
                "kind": event["kind"],
                "actor_id": event["actor_id"],
                "proposal_id": event["payload"]["proposal_id"],
                "outcome_kind": event["payload"]["outcome_kind"],
            }
        )

    def _apply_agency_knowledge_seeded(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        agency_actor = self.state["resident_agency"]["actors"][event["actor_id"]]
        _require(
            agency_actor["last_knowledge_event_id"] is None,
            "resident agency knowledge has already been seeded",
        )
        agency_actor["knowledge_items"] = [
            {
                "knowledge_id": item["knowledge_id"],
                "source_event_id": event["event_id"],
                "certainty_u64": item["certainty_u64"],
                "supports_domains": deepcopy(item["supports_domains"]),
                "physical_spec": deepcopy(item["physical_spec"]),
            }
            for item in event["payload"]["knowledge_items"]
        ]
        agency_actor["last_knowledge_event_id"] = event["event_id"]

    def _apply_need_signals_derived(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        agency_actor = self.state["resident_agency"]["actors"][event["actor_id"]]
        agency_actor["need_signals"] = deepcopy(event["payload"]["signals"])
        agency_actor["previous_body_channels"] = deepcopy(
            self.state["resident_body"]["actors"][event["actor_id"]]["channels"]
        )
        agency_actor["last_need_event_id"] = event["event_id"]

    def _apply_goal_transitioned(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        agency_actor = self.state["resident_agency"]["actors"][event["actor_id"]]
        agency_actor["goals"] = deepcopy(event["payload"]["goals"])
        agency_actor["last_goal_event_id"] = event["event_id"]

    def _apply_candidate_feasibility_assessed(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        agency_actor = self.state["resident_agency"]["actors"][event["actor_id"]]
        agency_actor["last_feasibility_event_id"] = event["event_id"]

    def _apply_candidates_compared(self, event: Mapping[str, Any]) -> None:
        assert self.state is not None
        agency_actor = self.state["resident_agency"]["actors"][event["actor_id"]]
        agency_actor["last_comparison_event_id"] = event["event_id"]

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

    # @section:resident_information_projection - P1 来源、感知、消息、转告与生命周期状态
    def _information_state(self) -> dict[str, Any]:
        assert self.state is not None
        information = self.state.get("resident_information")
        _require(
            isinstance(information, dict)
            and information.get("schema_version")
            == RESIDENT_INFORMATION_STATE_SCHEMA_VERSION
            and information.get("implementation_status")
            == RESIDENT_INFORMATION_IMPLEMENTATION_STATUS,
            "resident information event requires state-v14",
        )
        return information

    def _information_prior_event(self, event_id: str) -> dict[str, Any]:
        event = self._events_by_id.get(event_id)
        _require(event is not None, f"resident information source is unknown: {event_id}")
        return event

    def _validated_information_fact_source(
        self, record: Mapping[str, Any]
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        validate_fact_source_record(record)
        source = self._information_prior_event(record["source_event_id"])
        expected = build_fact_source_record(
            source,
            space_id=information_source_space_id(
                source, self._events_by_id.values()
            ),
        )
        _require(
            dict(record) == expected,
            "resident information FactSource differs from its settled event",
        )
        return expected, source

    @staticmethod
    def _information_subject_key(subject_kind: str, subject_id: str) -> str:
        return f"{subject_kind}:{subject_id}"

    def _information_subject(
        self, subject_kind: str, subject_id: str
    ) -> tuple[dict[str, Any], str, str, str | None, int | None]:
        information = self._information_state()
        collection_name = {
            "message": "messages",
            "observation": "observations",
            "receipt": "receipts",
        }.get(subject_kind)
        _require(collection_name is not None, "information lifecycle subject kind is invalid")
        wrapper = information[collection_name].get(subject_id)
        _require(wrapper is not None, "information lifecycle subject is unknown")
        record = wrapper["record"]
        owner = (
            record["sender_actor_id"]
            if subject_kind == "message"
            else record["observer_actor_id"]
            if subject_kind == "observation"
            else record["recipient_actor_id"]
        )
        expiry = record["expires_tick"] if subject_kind == "message" else None
        return wrapper, wrapper["event_id"], record["root_source_id"], owner, expiry

    def _store_information_fact_source(
        self, information: dict[str, Any], record: Mapping[str, Any], event_id: str
    ) -> None:
        existing = information["fact_sources"].get(record["fact_source_id"])
        if existing is None:
            information["fact_sources"][record["fact_source_id"]] = {
                "event_id": event_id,
                "record": deepcopy(dict(record)),
            }
        else:
            _require(
                existing["record"] == record,
                "resident information FactSource identity was reused with different bytes",
            )

    def _apply_resident_information_fact_observed(
        self, event: Mapping[str, Any]
    ) -> None:
        assert self.state is not None
        information = self._information_state()
        fact, source = self._validated_information_fact_source(
            event["payload"]["fact_source"]
        )
        observation = event["payload"]["observation"]
        validate_personal_observation_record(observation)
        observer_id = event["actor_id"]
        observer = self.state["actors"].get(observer_id)
        _require(observer is not None and observer["alive"], "P1 observer must be alive")
        context = information_actor_context_before_sequence(
            self._events_by_id.values(), observer_id, source["sequence"]
        )
        _require(context is not None, "P1 observer lacks historical physical context")
        _require(
            context["location_id"] == fact["location_id"]
            and context["space_id"] == fact["space_id"],
            "P1 observer was not in the exact fact-time physical context",
        )
        evidence_ids = [context["context_event_id"], source["event_id"]]
        expected_id = information_record_id(
            "observation",
            {
                "observer_actor_id": observer_id,
                "source_event_id": source["event_id"],
                "source_event_hash": source["event_hash"],
            },
        )
        expected = {
            "schema_version": PERSONAL_OBSERVATION_SCHEMA_VERSION,
            "observation_id": expected_id,
            "observer_actor_id": observer_id,
            "age_ticks_u64": context["age_ticks_u64"],
            "life_stage": context["life_stage"],
            "perception_mode": "visual_at_source",
            "observed_tick": source["tick"],
            "observed_sequence_u64": source["sequence"],
            "location_id": context["location_id"],
            "space_id": context["space_id"],
            "context_event_id": context["context_event_id"],
            "direct_source_event_id": source["event_id"],
            "perception_evidence_event_ids": evidence_ids,
            "fact_source_id": fact["fact_source_id"],
            "root_source_id": fact["root_source_id"],
            "content_commitment_sha256": sha256_json(fact["safe_summary"]),
            "uncertainty_status": "DIRECT_PERCEPTION_LIMITED",
        }
        _require(observation == expected, "P1 visual observation differs from source-time recomputation")
        _require(
            event["tick"] == source["tick"]
            and event["location_id"] == context["location_id"]
            and set(event["parent_event_ids"]) == set(evidence_ids),
            "P1 visual observation timing or direct evidence is invalid",
        )
        _require(
            expected_id not in information["observations"],
            "P1 visual observation is duplicated",
        )
        self._store_information_fact_source(information, fact, event["event_id"])
        information["observations"][expected_id] = {
            "event_id": event["event_id"],
            "record": deepcopy(expected),
        }
        information["subject_status"][
            self._information_subject_key("observation", expected_id)
        ] = "active"

    def _validate_information_signal_action(
        self, signal_event_id: str, settlement_event_id: str, actor_id: str
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        signal = self._information_prior_event(signal_event_id)
        settlement = self._information_prior_event(settlement_event_id)
        _require(
            signal["kind"] == "signal_emitted"
            and settlement["kind"] == "action_settled"
            and signal["actor_id"] == settlement["actor_id"] == actor_id
            and settlement["event_id"] in signal["parent_event_ids"]
            and settlement["payload"].get("status") == "COMPLETED"
            and settlement["payload"].get("physical_commitment", {}).get("operation")
            == "emit_signal",
            "P1 Message requires one completed existing emit_signal action",
        )
        return signal, settlement

    def _expected_information_message(
        self,
        *,
        sender_actor_id: str,
        signal: Mapping[str, Any],
        settlement: Mapping[str, Any],
        fact: Mapping[str, Any],
        direct_source_event_id: str,
        predecessor: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        content = public_content_from_signal(signal)
        message_id = information_record_id(
            "message",
            {
                "signal_emitted_event_id": signal["event_id"],
                "root_source_id": fact["root_source_id"],
                "sender_actor_id": sender_actor_id,
            },
        )
        if predecessor is None:
            original_message_id = message_id
            predecessor_message_id = None
            relay_hop_u64 = 0
            actor_path = [sender_actor_id]
        else:
            original_message_id = predecessor["original_message_id"]
            predecessor_message_id = predecessor["message_id"]
            relay_hop_u64 = predecessor["relay_hop_u64"] + 1
            _require(
                sender_actor_id not in predecessor["actor_path"],
                "P1 Relay actor path would form a cycle",
            )
            actor_path = [*predecessor["actor_path"], sender_actor_id]
        record = {
            "schema_version": "mcsk-information-message-v1",
            "message_id": message_id,
            "message_type": "sourced_public_statement",
            "sender_actor_id": sender_actor_id,
            "public_content": content,
            "public_content_sha256": sha256_json(content),
            "truth_status": "PUBLIC_CLAIM_NOT_SETTLED_TRUTH",
            "fact_source_id": fact["fact_source_id"],
            "root_source_id": fact["root_source_id"],
            "direct_source_event_id": direct_source_event_id,
            "original_message_id": original_message_id,
            "predecessor_message_id": predecessor_message_id,
            "relay_hop_u64": relay_hop_u64,
            "actor_path": actor_path,
            "sent_tick": signal["tick"],
            "sent_sequence_u64": signal["sequence"],
            "location_id": signal["payload"]["location_id"],
            "space_id": signal["payload"].get("space_id"),
            "expires_tick": signal["payload"]["expires_tick"],
            "signal_emitted_event_id": signal["event_id"],
            "settled_action_event_id": settlement["event_id"],
        }
        validate_message_record(record)
        return record

    def _apply_resident_information_message_published(
        self, event: Mapping[str, Any]
    ) -> None:
        information = self._information_state()
        fact, source = self._validated_information_fact_source(
            event["payload"]["fact_source"]
        )
        supplied = event["payload"]["message"]
        validate_message_record(supplied)
        observation_wrapper = next(
            (
                wrapper
                for wrapper in information["observations"].values()
                if wrapper["event_id"] == supplied["direct_source_event_id"]
            ),
            None,
        )
        _require(observation_wrapper is not None, "initial P1 Message requires the sender's P1 observation")
        observation = observation_wrapper["record"]
        _require(
            observation["observer_actor_id"] == event["actor_id"]
            and observation["fact_source_id"] == fact["fact_source_id"]
            and observation["root_source_id"] == fact["root_source_id"],
            "initial P1 Message observation/source binding is invalid",
        )
        _require(
            information["subject_status"].get(
                self._information_subject_key(
                    "observation", observation["observation_id"]
                )
            )
            == "active",
            "initial P1 Message observation is no longer active",
        )
        signal, settlement = self._validate_information_signal_action(
            supplied["signal_emitted_event_id"],
            supplied["settled_action_event_id"],
            event["actor_id"],
        )
        _require(
            self._information_prior_event(observation_wrapper["event_id"])["sequence"]
            < signal["sequence"],
            "P1 Message action must occur after its direct observation",
        )
        expected = self._expected_information_message(
            sender_actor_id=event["actor_id"],
            signal=signal,
            settlement=settlement,
            fact=fact,
            direct_source_event_id=observation_wrapper["event_id"],
            predecessor=None,
        )
        required_parents = {
            source["event_id"],
            observation_wrapper["event_id"],
            signal["event_id"],
            settlement["event_id"],
        }
        _require(supplied == expected, "initial P1 Message differs from causal recomputation")
        _require(
            event["tick"] == signal["tick"]
            and event["location_id"] == expected["location_id"]
            and set(event["parent_event_ids"]) == required_parents,
            "initial P1 Message timing or parents are invalid",
        )
        _require(
            expected["message_id"] not in information["messages"]
            and all(
                wrapper["record"]["signal_emitted_event_id"]
                != signal["event_id"]
                for wrapper in information["messages"].values()
            ),
            "one physical signal may create only one P1 Message",
        )
        self._store_information_fact_source(information, fact, event["event_id"])
        information["messages"][expected["message_id"]] = {
            "event_id": event["event_id"],
            "record": deepcopy(expected),
            "hop_chain": [],
        }
        information["subject_status"][
            self._information_subject_key("message", expected["message_id"])
        ] = "active"

    def _apply_resident_information_message_delivered(
        self, event: Mapping[str, Any]
    ) -> None:
        information = self._information_state()
        supplied = event["payload"]["delivery"]
        validate_delivery_record(supplied)
        message_wrapper = information["messages"].get(supplied["message_id"])
        _require(message_wrapper is not None, "P1 Delivery references an unknown Message")
        message = message_wrapper["record"]
        _require(
            information["subject_status"].get(
                self._information_subject_key("message", message["message_id"])
            )
            == "active",
            "P1 Delivery Message is no longer active",
        )
        arrival = self._information_prior_event(supplied["signal_arrived_event_id"])
        signal = self._information_prior_event(message["signal_emitted_event_id"])
        recipient_id = supplied["recipient_actor_id"]
        _require(
            arrival["kind"] == "signal_arrived"
            and arrival["payload"].get("signal_id") == signal["payload"].get("signal_id")
            and arrival["payload"].get("recipient_actor_id") == recipient_id,
            "P1 Delivery requires this recipient's exact signal arrival",
        )
        send_context = information_actor_context_before_sequence(
            self._events_by_id.values(), recipient_id, signal["sequence"]
        )
        delivery_context = information_actor_context_before_sequence(
            self._events_by_id.values(), recipient_id, arrival["sequence"]
        )
        _require(
            send_context is not None
            and delivery_context is not None
            and send_context["location_id"] == message["location_id"]
            and send_context["space_id"] == message["space_id"]
            and delivery_context["location_id"] == message["location_id"]
            and delivery_context["space_id"] == message["space_id"],
            "P1 Delivery recipient was not present at both send and delivery",
        )
        _require(
            recipient_id not in message["actor_path"],
            "P1 Delivery would close an actor relay cycle",
        )
        delivery_id = information_record_id(
            "delivery",
            {"message_id": message["message_id"], "recipient_actor_id": recipient_id},
        )
        expected = {
            "schema_version": "mcsk-information-delivery-v1",
            "delivery_id": delivery_id,
            "message_id": message["message_id"],
            "send_event_id": message_wrapper["event_id"],
            "signal_id": signal["payload"]["signal_id"],
            "signal_arrived_event_id": arrival["event_id"],
            "sender_actor_id": message["sender_actor_id"],
            "recipient_actor_id": recipient_id,
            "delivered_tick": arrival["tick"],
            "delivered_sequence_u64": arrival["sequence"],
            "location_id": message["location_id"],
            "space_id": message["space_id"],
            "fact_source_id": message["fact_source_id"],
            "root_source_id": message["root_source_id"],
            "original_message_id": message["original_message_id"],
            "relay_hop_u64": message["relay_hop_u64"],
            "payload_commitment_sha256": message["public_content_sha256"],
            "passive": True,
            "major_action_count_delta_u64": 0,
        }
        _require(supplied == expected, "P1 Delivery differs from arrival recomputation")
        _require(
            signal["tick"] < event["tick"] == arrival["tick"] <= message["expires_tick"]
            and event["actor_id"] == "system:channel"
            and event["location_id"] == message["location_id"]
            and set(event["parent_event_ids"])
            == {message_wrapper["event_id"], arrival["event_id"]},
            "P1 Delivery timing, producer, or parents are invalid",
        )
        _require(delivery_id not in information["deliveries"], "P1 Delivery is duplicated")
        information["deliveries"][delivery_id] = {
            "event_id": event["event_id"],
            "record": deepcopy(expected),
        }

    def _apply_resident_information_receipt_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        information = self._information_state()
        supplied = event["payload"]["receipt"]
        validate_receipt_record(supplied)
        delivery_wrapper = information["deliveries"].get(supplied["delivery_id"])
        _require(delivery_wrapper is not None, "P1 Receipt references an unknown Delivery")
        delivery = delivery_wrapper["record"]
        message_wrapper = information["messages"][delivery["message_id"]]
        message = message_wrapper["record"]
        _require(
            information["subject_status"].get(
                self._information_subject_key("message", message["message_id"])
            )
            == "active",
            "P1 Receipt Message is no longer active",
        )
        receipt_id = information_record_id(
            "receipt",
            {
                "delivery_id": delivery["delivery_id"],
                "recipient_actor_id": delivery["recipient_actor_id"],
            },
        )
        expected = {
            "schema_version": "mcsk-information-receipt-v1",
            "receipt_id": receipt_id,
            "recipient_actor_id": delivery["recipient_actor_id"],
            "delivery_id": delivery["delivery_id"],
            "message_id": delivery["message_id"],
            "direct_source_event_id": delivery_wrapper["event_id"],
            "received_tick": delivery["delivered_tick"],
            "received_sequence_u64": self._information_prior_event(
                delivery_wrapper["event_id"]
            )["sequence"],
            "location_id": delivery["location_id"],
            "space_id": delivery["space_id"],
            "fact_source_id": delivery["fact_source_id"],
            "root_source_id": delivery["root_source_id"],
            "original_message_id": delivery["original_message_id"],
            "public_content_sha256": message["public_content_sha256"],
            "perception_mode": "heard_by_explicit_delivery",
            "claim_truth_status": "UNVERIFIED",
            "passive": True,
            "major_action_count_delta_u64": 0,
        }
        _require(supplied == expected, "P1 Receipt differs from its exact Delivery")
        _require(
            event["actor_id"] == event["owner_actor_id"] == delivery["recipient_actor_id"]
            and event["tick"] == delivery["delivered_tick"]
            and event["location_id"] == delivery["location_id"]
            and event["parent_event_ids"] == [delivery_wrapper["event_id"]],
            "P1 Receipt owner, timing, or parent is invalid",
        )
        _require(receipt_id not in information["receipts"], "P1 Receipt is duplicated")
        hop_chain = [
            *deepcopy(message_wrapper["hop_chain"]),
            {
                "hop_u64": len(message_wrapper["hop_chain"]) + 1,
                "sender_actor_id": message["sender_actor_id"],
                "message_id": message["message_id"],
                "send_event_id": message_wrapper["event_id"],
                "recipient_actor_id": delivery["recipient_actor_id"],
                "delivery_event_id": delivery_wrapper["event_id"],
                "receipt_event_id": event["event_id"],
            },
        ]
        information["receipts"][receipt_id] = {
            "event_id": event["event_id"],
            "record": deepcopy(expected),
            "hop_chain": hop_chain,
        }
        information["subject_status"][
            self._information_subject_key("receipt", receipt_id)
        ] = "active"

    def _apply_resident_information_message_relayed(
        self, event: Mapping[str, Any]
    ) -> None:
        information = self._information_state()
        fact, source = self._validated_information_fact_source(
            event["payload"]["fact_source"]
        )
        supplied_message = event["payload"]["message"]
        supplied_relay = event["payload"]["relay"]
        validate_message_record(supplied_message)
        validate_relay_record(supplied_relay)
        receipt_wrapper = information["receipts"].get(supplied_relay["prior_receipt_id"])
        _require(receipt_wrapper is not None, "P1 Relay requires a retained prior Receipt")
        receipt = receipt_wrapper["record"]
        predecessor_wrapper = information["messages"].get(receipt["message_id"])
        _require(predecessor_wrapper is not None, "P1 Relay predecessor Message is unknown")
        predecessor = predecessor_wrapper["record"]
        relay_actor_id = event["actor_id"]
        _require(
            receipt["recipient_actor_id"] == relay_actor_id
            and receipt["root_source_id"] == fact["root_source_id"]
            and predecessor["message_id"] == supplied_relay["predecessor_message_id"],
            "P1 Relay actor, root, or predecessor mismatch",
        )
        _require(
            information["subject_status"].get(
                self._information_subject_key("receipt", receipt["receipt_id"])
            )
            == "active"
            and information["subject_status"].get(
                self._information_subject_key(
                    "message", predecessor["message_id"]
                )
            )
            == "active",
            "P1 Relay prior Receipt or predecessor Message is no longer active",
        )
        signal, settlement = self._validate_information_signal_action(
            supplied_relay["new_send_event_id"],
            supplied_relay["settled_action_event_id"],
            relay_actor_id,
        )
        _require(
            self._information_prior_event(receipt_wrapper["event_id"])["sequence"]
            < signal["sequence"]
            and receipt["received_tick"] < signal["tick"],
            "P1 Relay send must be strictly after its prior Receipt",
        )
        expected_message = self._expected_information_message(
            sender_actor_id=relay_actor_id,
            signal=signal,
            settlement=settlement,
            fact=fact,
            direct_source_event_id=receipt_wrapper["event_id"],
            predecessor=predecessor,
        )
        relay_id = information_record_id(
            "relay",
            {
                "prior_receipt_id": receipt["receipt_id"],
                "relay_message_id": expected_message["message_id"],
            },
        )
        expected_relay = {
            "schema_version": "mcsk-information-relay-v1",
            "relay_id": relay_id,
            "relay_actor_id": relay_actor_id,
            "prior_receipt_id": receipt["receipt_id"],
            "prior_receipt_event_id": receipt_wrapper["event_id"],
            "predecessor_message_id": predecessor["message_id"],
            "relay_message_id": expected_message["message_id"],
            "original_message_id": predecessor["original_message_id"],
            "fact_source_id": fact["fact_source_id"],
            "root_source_id": fact["root_source_id"],
            "relay_hop_u64": predecessor["relay_hop_u64"] + 1,
            "actor_path": deepcopy(expected_message["actor_path"]),
            "hop_chain": deepcopy(receipt_wrapper["hop_chain"]),
            "relayed_tick": signal["tick"],
            "relayed_sequence_u64": signal["sequence"],
            "new_send_event_id": signal["event_id"],
            "settled_action_event_id": settlement["event_id"],
        }
        required_parents = {
            source["event_id"],
            receipt_wrapper["event_id"],
            signal["event_id"],
            settlement["event_id"],
        }
        _require(
            supplied_message == expected_message and supplied_relay == expected_relay,
            "P1 Relay differs from its ordered receipt/message chain",
        )
        _require(
            event["tick"] == signal["tick"]
            and event["location_id"] == signal["location_id"]
            and set(event["parent_event_ids"]) == required_parents,
            "P1 Relay timing, location, or parents are invalid",
        )
        _require(
            expected_message["message_id"] not in information["messages"]
            and relay_id not in information["relays"]
            and all(
                wrapper["record"]["signal_emitted_event_id"] != signal["event_id"]
                for wrapper in information["messages"].values()
            ),
            "P1 Relay or physical send is duplicated",
        )
        self._store_information_fact_source(information, fact, event["event_id"])
        information["messages"][expected_message["message_id"]] = {
            "event_id": event["event_id"],
            "record": deepcopy(expected_message),
            "hop_chain": deepcopy(expected_relay["hop_chain"]),
        }
        information["relays"][relay_id] = {
            "event_id": event["event_id"],
            "record": deepcopy(expected_relay),
        }
        information["subject_status"][
            self._information_subject_key("message", expected_message["message_id"])
        ] = "active"

    @staticmethod
    def _information_co_parties(source: Mapping[str, Any]) -> list[str] | None:
        payload = source["payload"]
        values: list[Any] | None = None
        if source["kind"] == "resident_care_settled":
            values = [payload.get("provider_actor_id"), payload.get("target_actor_id")]
        elif source["kind"] == "resident_threat_contact_resolved":
            contact = payload.get("contact")
            if isinstance(contact, Mapping):
                values = [contact.get("attacker_actor_id"), contact.get("target_actor_id")]
        elif source["kind"] == "resident_threat_response_settled":
            values = [payload.get("issuer_actor_id"), payload.get("target_actor_id")]
        if values is None or not all(isinstance(item, str) for item in values):
            return None
        parties = sorted(str(item) for item in values)
        return parties if len(set(parties)) == 2 else None

    def _apply_resident_information_direct_interaction_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        information = self._information_state()
        supplied = event["payload"]["evidence"]
        validate_direct_interaction_record(supplied)
        source_ids = supplied["source_event_ids"]
        sources = [self._information_prior_event(event_id) for event_id in source_ids]
        if supplied["basis_kind"] == "actual_co_participation":
            _require(len(sources) == 1, "co-participation evidence requires one settled event")
            parties = self._information_co_parties(sources[0])
            _require(parties is not None, "settled event lacks two explicit participant roles")
            occurred_tick = sources[0]["tick"]
            location_id = sources[0]["location_id"]
            space_id = information_source_space_id(sources[0], self._events_by_id.values())
            root_event_id = sources[0]["event_id"]
        else:
            _require(len(sources) == 2, "delivery interaction evidence requires Delivery and Receipt")
            delivery_wrapper = next(
                (wrapper for wrapper in information["deliveries"].values() if wrapper["event_id"] == source_ids[0]),
                None,
            )
            receipt_wrapper = next(
                (wrapper for wrapper in information["receipts"].values() if wrapper["event_id"] == source_ids[1]),
                None,
            )
            _require(
                delivery_wrapper is not None
                and receipt_wrapper is not None
                and receipt_wrapper["record"]["delivery_id"]
                == delivery_wrapper["record"]["delivery_id"],
                "direct interaction requires one exact delivered-and-received chain",
            )
            delivery = delivery_wrapper["record"]
            parties = sorted([delivery["sender_actor_id"], delivery["recipient_actor_id"]])
            occurred_tick = delivery["delivered_tick"]
            location_id = delivery["location_id"]
            space_id = delivery["space_id"]
            root_event_id = delivery_wrapper["event_id"]
        expected_id = information_record_id(
            "direct-interaction",
            {"basis_kind": supplied["basis_kind"], "source_event_ids": source_ids},
        )
        expected = {
            "schema_version": "mcsk-information-direct-interaction-v1",
            "interaction_evidence_id": expected_id,
            "party_actor_ids": parties,
            "basis_kind": supplied["basis_kind"],
            "source_event_ids": source_ids,
            "occurred_tick": occurred_tick,
            "location_id": location_id,
            "space_id": space_id,
            "root_evidence_event_id": root_event_id,
            "source_commitment_sha256": sha256_json(sources),
        }
        _require(supplied == expected, "direct interaction differs from actual participation/delivery")
        _require(
            event["tick"] == occurred_tick
            and event["actor_id"] == "system:information"
            and event["location_id"] == location_id
            and event["parent_event_ids"] == source_ids,
            "direct interaction producer, timing, location, or sources are invalid",
        )
        _require(expected_id not in information["direct_interactions"], "direct interaction evidence is duplicated")
        information["direct_interactions"][expected_id] = {
            "event_id": event["event_id"],
            "record": deepcopy(expected),
        }

    def _apply_information_lifecycle(self, event: Mapping[str, Any]) -> None:
        information = self._information_state()
        supplied = event["payload"]["lifecycle"]
        validate_information_lifecycle_record(supplied)
        subject_kind = supplied["subject_kind"]
        subject_id = supplied["subject_id"]
        subject_wrapper, subject_event_id, root_id, owner, subject_expiry = (
            self._information_subject(subject_kind, subject_id)
        )
        subject_key = self._information_subject_key(subject_kind, subject_id)
        _require(
            information["subject_status"].get(subject_key) == "active",
            "information lifecycle subject is terminal or unavailable",
        )
        previous_head = information["lifecycle_heads"].get(subject_key)
        previous_revision = 0
        if previous_head is not None:
            previous_wrapper = next(
                wrapper
                for wrapper in reversed(information["lifecycle_history"])
                if wrapper["event_id"] == previous_head
            )
            previous_revision = previous_wrapper["record"]["revision_u64"]
        transition = supplied["transition"]
        evidence_ids = supplied["evidence_event_ids"]
        for evidence_id in evidence_ids:
            self._information_prior_event(evidence_id)
        new_subject_id = supplied["new_subject_id"]
        if transition == "expire":
            _require(
                subject_kind == "message"
                and subject_expiry is not None
                and event["tick"] >= subject_expiry,
                "information expiry requires a Message at or after its declared expiry",
            )
            _require(
                len(evidence_ids) == 1
                and self._information_prior_event(evidence_ids[0])["kind"] == "time_advanced"
                and self._information_prior_event(evidence_ids[0])["tick"] == event["tick"],
                "information expiry requires its same-tick clock evidence",
            )
            expires_tick = subject_expiry
        elif transition == "refute":
            _require(len(evidence_ids) == 1, "information refutation requires one counter-fact")
            counter = self._information_prior_event(evidence_ids[0])
            counter_record = build_fact_source_record(
                counter,
                space_id=information_source_space_id(counter, self._events_by_id.values()),
            )
            _require(
                counter_record["root_source_id"] != root_id,
                "information refutation requires an independent settled counter-root",
            )
            expires_tick = None
        else:
            _require(new_subject_id is not None, "information revision requires a new subject")
            new_wrapper, new_event_id, new_root, _, _ = self._information_subject(
                subject_kind, new_subject_id
            )
            _require(new_subject_id != subject_id, "information revision cannot target itself")
            _require(
                information["subject_status"].get(
                    self._information_subject_key(subject_kind, new_subject_id)
                )
                == "active",
                "information revision target is no longer active",
            )
            _require(
                evidence_ids == [new_event_id],
                "information revision/replacement must cite the exact new subject event",
            )
            if transition == "revise":
                _require(new_root == root_id, "information revision must retain the original root")
            expires_tick = None
            del new_wrapper
        expected_id = information_record_id(
            "lifecycle",
            {
                "subject_kind": subject_kind,
                "subject_id": subject_id,
                "revision_u64": previous_revision + 1,
                "transition": transition,
                "evidence_event_ids": evidence_ids,
                "new_subject_id": new_subject_id,
            },
        )
        expected = {
            "schema_version": "mcsk-information-lifecycle-v1",
            "lifecycle_record_id": expected_id,
            "subject_kind": subject_kind,
            "subject_id": subject_id,
            "root_source_id": root_id,
            "previous_head_event_id": previous_head,
            "revision_u64": previous_revision + 1,
            "transition": transition,
            "from_status": "active",
            "to_status": {
                "expire": "expired",
                "refute": "refuted",
                "revise": "revised",
                "replace": "replaced",
            }[transition],
            "reason_code": supplied["reason_code"],
            "effective_tick": event["tick"],
            "evidence_event_ids": evidence_ids,
            "new_subject_id": new_subject_id,
            "expires_tick": expires_tick,
        }
        _require(supplied == expected, "information lifecycle differs from append-only head recomputation")
        expected_kind = (
            INFORMATION_SUBJECT_REVISED
            if subject_kind == "message" and transition in {"revise", "replace"}
            else INFORMATION_PUBLIC_LIFECYCLE_RECORDED
            if subject_kind == "message"
            else INFORMATION_PRIVATE_LIFECYCLE_RECORDED
        )
        _require(event["kind"] == expected_kind, "information lifecycle event kind/scope mismatch")
        if subject_kind == "message":
            _require(
                event["actor_id"] == "system:information"
                and event["owner_actor_id"] is None,
                "public information lifecycle must be system-derived",
            )
        else:
            _require(
                event["actor_id"] == event["owner_actor_id"] == owner,
                "private information lifecycle owner mismatch",
            )
        required_parents = {
            subject_event_id,
            *evidence_ids,
            *([previous_head] if previous_head is not None else []),
        }
        _require(
            set(event["parent_event_ids"]) == required_parents,
            "information lifecycle direct parent set is invalid",
        )
        information["subject_status"][subject_key] = expected["to_status"]
        information["lifecycle_heads"][subject_key] = event["event_id"]
        information["lifecycle_history"].append(
            {"event_id": event["event_id"], "record": deepcopy(expected)}
        )

    def _apply_resident_information_public_lifecycle_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        self._apply_information_lifecycle(event)

    def _apply_resident_information_private_lifecycle_recorded(
        self, event: Mapping[str, Any]
    ) -> None:
        self._apply_information_lifecycle(event)

    def _apply_resident_information_subject_revised(
        self, event: Mapping[str, Any]
    ) -> None:
        self._apply_information_lifecycle(event)

    def _private_owner(self, event: Mapping[str, Any]) -> dict[str, Any]:
        assert self.state is not None
        owner = event["owner_actor_id"]
        _require(owner in self.state["private"], f"unknown private owner: {owner}")
        return self.state["private"][owner]

    # @section:snapshot_restore_and_replay - 深拷贝快照、验证恢复与事件重放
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
    apply_relation_delta,
    decay_relation_estimate,
    relation_component_key,
    RESIDENT_CARE_FACT_SCHEMA_VERSION,
