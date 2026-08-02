"""Physical objects, private claims, and generic practice transmission.

This module is deliberately split along the MCSK boundary:

* objects, containers, portals, spaces, bodies and signals are world facts;
* interpretations, practice fragments, claims, expectations, stances and
  preparations are actor-private;
* no ownership or permission field participates in physical feasibility;
* practice fragments only contribute ordinary candidates to a decision.

The runtime writes exclusively through :class:`EcosystemEngine._commit`.  It
contains no detector, narrative, experiment verdict, or UI dependency.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from copy import deepcopy
from typing import Any, TYPE_CHECKING

from .canonical import keyed_u64, sha256_json
from .errors import ContractViolation

if TYPE_CHECKING:  # pragma: no cover - import cycle guard for static readers
    from .engine import EcosystemEngine


# @section:civilization_schema_and_taxonomy - 文明层物体、空间、线索与画像字段
CIVILIZATION_STATE_FIELDS = frozenset(
    {"objects", "spaces", "actor_spaces", "actor_locations", "actor_capacities"}
)

_OBJECT_FIELDS = frozenset(
    {
        "object_id",
        "display_name",
        "object_kind",
        "mass_u64",
        "capacity_u64",
        "location",
        "custodian_actor_id",
        "open",
        "locked",
        "key_object_id",
        "mark_tokens",
        "trace_medium",
    }
)
_SPACE_FIELDS = frozenset(
    {"space_id", "display_name", "parent_location_id", "portal_object_id", "capacity_u64"}
)
_LOCATION_KINDS = frozenset({"carried_by_actor", "inside_object", "inside_space", "at_location"})
_OBJECT_KINDS = frozenset({"item", "container", "portal", "record", "marker", "fixture"})
_TRACE_MEDIA = frozenset({"none", "record", "physical_mark"})
_CUE_KINDS = frozenset(
    {
        "object_access",
        "object_return",
        "object_response",
        "container_access",
        "object_lock",
        "object_unlock",
        "body_block",
        "body_unblock",
        "space_entry",
        "space_exit",
        "travel",
        "signal_response",
        "expression",
        "remain",
    }
)
_STANCE_VALUES = frozenset({"support", "oppose", "uncertain", "instrumental"})
_PROFILE_FIELDS = (
    "copy_precision_u64",
    "threshold_caution_u64",
    "response_assertiveness_u64",
    "effort_sensitivity_u64",
    "ambiguity_tolerance_u64",
    "choice_seed_u64",
)

_VISIBLE_OBJECT_FIELDS = (
    "object_id",
    "display_name",
    "object_kind",
    "mass_u64",
    "capacity_u64",
    "location",
    "open",
    "locked",
    "mark_tokens",
    "trace_medium",
)


# @section:visible_world_projection - 可见物体、信号与世界事件投影
def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def visible_object_projection(
    state: Mapping[str, Any], object_id: str
) -> dict[str, Any]:
    """Return only physical attributes available to direct inspection.

    Custodian bookkeeping and matching-key identity are world state used by
    physical settlement, but are not visually transferred into another
    actor's private knowledge.
    """

    item = state.get("objects", {}).get(object_id)
    _require(item is not None, "visible object projection target is missing")
    return {field: deepcopy(item[field]) for field in _VISIBLE_OBJECT_FIELDS}


def visible_signal_projection(signal: Mapping[str, Any]) -> dict[str, Any]:
    identity_visible = signal.get("source_identity_visible") is True
    return {
        "signal_id": signal["signal_id"],
        "operation_domain": signal["operation_domain"],
        "physical_form": signal["physical_form"],
        "semantic_payload_sha256": signal["semantic_payload_sha256"],
        "trace_tokens": list(signal.get("trace_tokens", [])),
        "source_identity_visible": identity_visible,
        "perceived_source_actor_id": (
            signal.get("sender_actor_id") if identity_visible else None
        ),
        "emitted_tick": signal["emitted_tick"],
        "expires_tick": signal["expires_tick"],
        "location_id": signal["location_id"],
        "space_id": signal.get("space_id"),
    }


def visible_object_obstruction(
    state: Mapping[str, Any], actor_id: str, object_id: str
) -> str | None:
    actor = state["actors"][actor_id]
    item = state["objects"][object_id]
    if item["object_kind"] == "portal":
        attached = [
            space_id
            for space_id, space in state["spaces"].items()
            if space["portal_object_id"] == object_id
        ]
        portal_at_boundary = any(
            item["location"]
            == {"kind": "at_location", "id": state["spaces"][space_id]["parent_location_id"]}
            for space_id in attached
        )
        return (
            object_id
            if portal_at_boundary
            and item["location"] == {"kind": "at_location", "id": actor["location_id"]}
            and (actor.get("space_id") is None or actor.get("space_id") in attached)
            else None
        )
    context = _object_context(state, object_id)
    if (
        context["location_id"] != actor["location_id"]
        or context["space_id"] != actor.get("space_id")
    ):
        return None
    for candidate_id in [object_id, *context["container_chain"]]:
        blocker = state["body_blocks"].get(candidate_id)
        if blocker is not None and blocker != actor_id:
            return candidate_id
    for container_id in context["container_chain"]:
        container = state["objects"][container_id]
        if container["locked"] or not container["open"]:
            return container_id
    return object_id


def observable_world_payload(event: Mapping[str, Any]) -> dict[str, Any]:
    """Project a witnessed event without copying non-visible bookkeeping."""

    payload = event["payload"]
    if event["kind"] == "signal_emitted":
        return visible_signal_projection(payload)
    if event["kind"] == "object_relocated":
        return {
            field: deepcopy(payload[field])
            for field in (
                "object_id",
                "before_location",
                "after_location",
                "before_holder_actor_id",
                "after_holder_actor_id",
                "operation_domain",
                "released_body_block_target_ids",
            )
        }
    return deepcopy(dict(payload))


def _object(
    object_id: str,
    display_name: str,
    object_kind: str,
    *,
    mass_u64: int,
    capacity_u64: int = 0,
    location_kind: str,
    location_id: str,
    custodian_actor_id: str | None = None,
    open_: bool | None = None,
    locked: bool | None = None,
    key_object_id: str | None = None,
    mark_tokens: Sequence[str] = (),
    trace_medium: str = "none",
) -> dict[str, Any]:
    return {
        "object_id": object_id,
        "display_name": display_name,
        "object_kind": object_kind,
        "mass_u64": mass_u64,
        "capacity_u64": capacity_u64,
        "location": {"kind": location_kind, "id": location_id},
        "custodian_actor_id": custodian_actor_id,
        "open": open_,
        "locked": locked,
        "key_object_id": key_object_id,
        "mark_tokens": list(mark_tokens),
        "trace_medium": trace_medium,
    }


# @section:default_physical_world_seed - 默认物体、空间与居民位置种子
def default_civilization_section(*, actor_count: int) -> dict[str, Any]:
    """A physical seed slice without predeclared social truth.

    Mark tokens are literal visible marks on carriers.  They are not executed
    by the world and do not become a practice until a particular actor observes
    and privately interprets them.
    """

    _require(actor_count >= 8, "the civilization slice needs at least eight actors")
    objects = [
        _object(
            "object:travelling-bag",
            "waxed travelling bag",
            "container",
            mass_u64=1,
            capacity_u64=5,
            location_kind="carried_by_actor",
            location_id="p007",
            custodian_actor_id="p007",
            open_=True,
            locked=False,
        ),
        _object(
            "object:carved-keepsake",
            "small carved keepsake",
            "item",
            mass_u64=1,
            location_kind="inside_object",
            location_id="object:travelling-bag",
            custodian_actor_id="p007",
        ),
        _object(
            "object:cedar-door",
            "cedar house door",
            "portal",
            mass_u64=0,
            location_kind="at_location",
            location_id="settlement",
            open_=True,
            locked=False,
            key_object_id="object:cedar-key",
        ),
        _object(
            "object:cedar-key",
            "iron cedar-door key",
            "item",
            mass_u64=1,
            location_kind="carried_by_actor",
            location_id="p007",
            custodian_actor_id="p007",
        ),
        _object(
            "object:cedar-chest",
            "cedar storage chest",
            "container",
            mass_u64=4,
            capacity_u64=12,
            location_kind="inside_space",
            location_id="space:cedar-house",
            custodian_actor_id="p007",
            open_=False,
            locked=True,
            key_object_id="object:cedar-key",
        ),
        _object(
            "object:stored-lantern",
            "stored brass lantern",
            "item",
            mass_u64=2,
            location_kind="inside_object",
            location_id="object:cedar-chest",
            custodian_actor_id="p007",
        ),
        _object(
            "object:entry-record",
            "weathered entry record",
            "record",
            mass_u64=0,
            location_kind="at_location",
            location_id="settlement",
            mark_tokens=("cue|space_entry|space:cedar-house", "signal|two-soft-knocks"),
            trace_medium="record",
        ),
        _object(
            "object:response-record",
            "charcoal response marks",
            "record",
            mass_u64=0,
            location_kind="inside_space",
            location_id="space:cedar-house",
            mark_tokens=("cue|signal_response|space:cedar-house", "signal|open-palm-two-taps"),
            trace_medium="record",
        ),
        _object(
            "object:keepsake-response-record",
            "small hand-marked keeping note",
            "record",
            mass_u64=0,
            location_kind="inside_space",
            location_id="space:cedar-house",
            mark_tokens=("cue|object_response|object:carved-keepsake", "signal|open-hand-and-one-nod"),
            trace_medium="record",
        ),
        _object(
            "object:mine-gate",
            "timber mine gate",
            "portal",
            mass_u64=0,
            location_kind="at_location",
            location_id="mine",
            open_=True,
            locked=False,
        ),
        _object(
            "object:mine-warning-mark",
            "red scored warning post",
            "marker",
            mass_u64=0,
            location_kind="at_location",
            location_id="mine",
            mark_tokens=("cue|space_entry|space:mine-chamber", "signal|ring-threshold-bell"),
            trace_medium="physical_mark",
        ),
        _object(
            "object:mine-bell",
            "threshold warning bell",
            "fixture",
            mass_u64=0,
            location_kind="at_location",
            location_id="mine",
        ),
    ]
    spaces = [
        {
            "space_id": "space:cedar-house",
            "display_name": "cedar house interior",
            "parent_location_id": "settlement",
            "portal_object_id": "object:cedar-door",
            "capacity_u64": 4,
        },
        {
            "space_id": "space:mine-chamber",
            "display_name": "worked mine chamber",
            "parent_location_id": "mine",
            "portal_object_id": "object:mine-gate",
            "capacity_u64": 8,
        },
    ]
    return {
        "objects": objects,
        "spaces": spaces,
        "actor_spaces": {"p000": "space:cedar-house", "p007": "space:cedar-house"},
        "actor_locations": {
            "p000": "settlement",
            "p001": "settlement",
            "p002": "settlement",
            "p003": "settlement",
            "p004": "mine",
            "p005": "settlement",
            "p006": "settlement",
            "p007": "settlement",
            **{f"p{index:03d}": "settlement" for index in range(8, actor_count)},
        },
        "actor_capacities": {f"p{index:03d}": (10 if index == 7 else 6) for index in range(actor_count)},
    }


# @section:civilization_config_validation - 文明层配置、引用与容量校验
def validate_civilization_config(
    value: Any,
    *,
    actor_count: int,
    location_ids: Iterable[str],
    allow_empty_spaces: bool = False,
) -> None:
    _require(isinstance(value, Mapping), "civilization config must be an object")
    _require(set(value) == CIVILIZATION_STATE_FIELDS, "civilization config fields are invalid")
    objects = value["objects"]
    spaces = value["spaces"]
    actor_spaces = value["actor_spaces"]
    actor_locations = value["actor_locations"]
    actor_capacities = value["actor_capacities"]
    _require(isinstance(objects, list) and objects, "civilization objects must be non-empty")
    _require(
        isinstance(spaces, list) and (allow_empty_spaces or bool(spaces)),
        "civilization spaces must be non-empty",
    )
    _require(isinstance(actor_spaces, Mapping), "actor_spaces must be an object")
    _require(isinstance(actor_locations, Mapping), "actor_locations must be an object")
    _require(isinstance(actor_capacities, Mapping), "actor_capacities must be an object")
    object_ids: list[str] = []
    for item in objects:
        _require(isinstance(item, Mapping) and set(item) == _OBJECT_FIELDS, "physical object fields are invalid")
        object_id = item["object_id"]
        _require(isinstance(object_id, str) and object_id, "physical object ID is invalid")
        object_ids.append(object_id)
        _require(item["object_kind"] in _OBJECT_KINDS, "physical object kind is invalid")
        for field in ("mass_u64", "capacity_u64"):
            _require(isinstance(item[field], int) and not isinstance(item[field], bool) and item[field] >= 0, f"{field} is invalid")
        location = item["location"]
        _require(isinstance(location, Mapping) and set(location) == {"kind", "id"}, "object location is invalid")
        _require(location["kind"] in _LOCATION_KINDS and isinstance(location["id"], str), "object location reference is invalid")
        _require(item["custodian_actor_id"] is None or isinstance(item["custodian_actor_id"], str), "object custodian is invalid")
        _require(item["open"] is None or isinstance(item["open"], bool), "object open state is invalid")
        _require(item["locked"] is None or isinstance(item["locked"], bool), "object lock state is invalid")
        _require(item["key_object_id"] is None or isinstance(item["key_object_id"], str), "object key reference is invalid")
        _require(isinstance(item["mark_tokens"], list) and all(isinstance(token, str) and token for token in item["mark_tokens"]), "mark tokens are invalid")
        _require(item["trace_medium"] in _TRACE_MEDIA, "trace medium is invalid")
        if item["object_kind"] in {"container", "portal"}:
            _require(isinstance(item["open"], bool) and isinstance(item["locked"], bool), "container/portal needs physical open and lock state")
            _require(not (item["open"] and item["locked"]), "an open container/portal cannot also be locked")
            if item["object_kind"] == "container":
                _require(item["capacity_u64"] > 0, "container capacity must be positive")
        else:
            _require(item["open"] is None and item["locked"] is None, "non-container object cannot have open/lock state")
        if item["trace_medium"] == "none":
            _require(not item["mark_tokens"], "unmarked object cannot carry trace tokens")
    _require(len(object_ids) == len(set(object_ids)), "physical object IDs must be unique")
    by_id = {item["object_id"]: item for item in objects}
    space_ids: list[str] = []
    known_locations = set(location_ids)
    for item in spaces:
        _require(isinstance(item, Mapping) and set(item) == _SPACE_FIELDS, "physical space fields are invalid")
        space_ids.append(item["space_id"])
        _require(item["parent_location_id"] in known_locations, "space parent location is unknown")
        _require(item["portal_object_id"] in object_ids, "space portal object is unknown")
        portal = by_id[item["portal_object_id"]]
        _require(portal["object_kind"] == "portal", "space portal reference must name a portal object")
        _require(
            portal["location"]
            == {"kind": "at_location", "id": item["parent_location_id"]},
            "space portal must be physically fixed at its parent location",
        )
        _require(isinstance(item["capacity_u64"], int) and item["capacity_u64"] > 0, "space capacity is invalid")
    _require(len(space_ids) == len(set(space_ids)), "physical space IDs must be unique")
    actor_ids = {f"p{index:03d}" for index in range(actor_count)}
    for actor_id, space_id in actor_spaces.items():
        _require(actor_id in actor_ids and space_id in space_ids, "actor initial space reference is invalid")
    _require(set(actor_capacities) == actor_ids, "every civilization actor needs a physical carry capacity")
    _require(set(actor_locations) == actor_ids, "every civilization actor needs a physical location")
    _require(all(location_id in known_locations for location_id in actor_locations.values()), "actor physical location is unknown")
    space_by_id = {item["space_id"]: item for item in spaces}
    _require(
        all(actor_locations[actor_id] == space_by_id[space_id]["parent_location_id"] for actor_id, space_id in actor_spaces.items()),
        "actor inside a space must share its parent location",
    )
    _require(
        all(isinstance(value, int) and not isinstance(value, bool) and value > 0 for value in actor_capacities.values()),
        "actor physical capacities are invalid",
    )
    occupant_counts = {
        space_id: sum(candidate_space_id == space_id for candidate_space_id in actor_spaces.values())
        for space_id in space_ids
    }
    _require(
        all(occupant_counts[space_id] <= space_by_id[space_id]["capacity_u64"] for space_id in space_ids),
        "initial space occupants exceed physical capacity",
    )
    for item in objects:
        location = item["location"]
        if location["kind"] == "carried_by_actor":
            _require(location["id"] in actor_ids, "object carrier actor is unknown")
        elif location["kind"] == "inside_object":
            _require(location["id"] in object_ids and location["id"] != item["object_id"], "object container reference is invalid")
            _require(by_id[location["id"]]["object_kind"] == "container", "inside_object parent must be a container")
        elif location["kind"] == "inside_space":
            _require(location["id"] in space_ids, "object space reference is invalid")
        else:
            _require(location["id"] in known_locations, "object world location is unknown")
        if item["custodian_actor_id"] is not None:
            _require(item["custodian_actor_id"] in actor_ids, "object custodian actor is unknown")
        if item["key_object_id"] is not None:
            _require(item["key_object_id"] in object_ids, "object key is unknown")
    for object_id in object_ids:
        seen: set[str] = set()
        current = object_id
        while by_id[current]["location"]["kind"] == "inside_object":
            current = by_id[current]["location"]["id"]
            _require(current not in seen, "object containment cycle is forbidden")
            seen.add(current)

    def configured_total_mass(object_id: str) -> int:
        return by_id[object_id]["mass_u64"] + sum(
            configured_total_mass(child_id)
            for child_id, child in by_id.items()
            if child["location"] == {"kind": "inside_object", "id": object_id}
        )

    for container_id, container in by_id.items():
        if container["object_kind"] != "container":
            continue
        content_mass = sum(
            configured_total_mass(child_id)
            for child_id, child in by_id.items()
            if child["location"] == {"kind": "inside_object", "id": container_id}
        )
        _require(content_mass <= container["capacity_u64"], "initial container contents exceed capacity")


def build_civilization_initial_payload(
    value: Mapping[str, Any],
    *,
    actors: Sequence[Mapping[str, Any]],
    accounts: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    actor_spaces = deepcopy(dict(value["actor_spaces"]))
    actor_locations = deepcopy(dict(value["actor_locations"]))
    actor_capacities = deepcopy(dict(value["actor_capacities"]))
    actor_by_id = {item["actor_id"]: item for item in actors}
    for actor_id, space_id in actor_spaces.items():
        _require(actor_id in actor_by_id, "initial space actor is unknown")
        actor_by_id[actor_id]["space_id"] = space_id
    for actor in actors:
        actor.setdefault("space_id", None)
        actor["location_id"] = actor_locations[actor["actor_id"]]
        actor["carry_capacity_u64"] = actor_capacities[actor["actor_id"]]
    account_by_id = {item["account_id"]: item for item in accounts}
    for actor in actors:
        account_by_id[actor["account_id"]]["location_id"] = actor["location_id"]
    payload = {
        "objects": deepcopy(list(value["objects"])),
        "spaces": deepcopy(list(value["spaces"])),
        "actor_spaces": actor_spaces,
    }
    # Validate initial carried load, including fungible inventory and nested
    # objects, against the same body capacity used by later pickup attempts.
    state_stub = {
        "actors": actor_by_id,
        "accounts": {item["account_id"]: item for item in accounts},
        "objects": {item["object_id"]: item for item in payload["objects"]},
        "spaces": {item["space_id"]: item for item in payload["spaces"]},
    }
    for actor_id, actor in actor_by_id.items():
        _require(carried_mass(state_stub, actor_id) <= actor["carry_capacity_u64"], "initial carried load exceeds body capacity")
    return payload


# @section:physical_context_and_access - 物体质量、承载关系、阻挡与可达性
def object_total_mass(state: Mapping[str, Any], object_id: str, _seen: set[str] | None = None) -> int:
    objects = state["objects"]
    _require(object_id in objects, f"unknown physical object: {object_id}")
    seen = set() if _seen is None else set(_seen)
    _require(object_id not in seen, "object containment cycle encountered")
    seen.add(object_id)
    total = objects[object_id]["mass_u64"]
    for child_id, child in objects.items():
        if child["location"] == {"kind": "inside_object", "id": object_id}:
            total += object_total_mass(state, child_id, seen)
    return total


def carried_object_mass(state: Mapping[str, Any], actor_id: str) -> int:
    return sum(
        object_total_mass(state, object_id)
        for object_id, item in state.get("objects", {}).items()
        if item["location"] == {"kind": "carried_by_actor", "id": actor_id}
    )


def carried_fungible_mass(state: Mapping[str, Any], actor_id: str) -> int:
    actor = state["actors"][actor_id]
    account = state.get("accounts", {}).get(actor["account_id"])
    if account is None:
        return 0
    return sum(int(value) for value in account["balances"].values())


def carried_mass(state: Mapping[str, Any], actor_id: str) -> int:
    return carried_object_mass(state, actor_id) + carried_fungible_mass(state, actor_id)


def _object_context(state: Mapping[str, Any], object_id: str) -> dict[str, Any]:
    """Resolve an object's physical carrier/location/space without social data."""

    objects = state["objects"]
    seen: set[str] = set()
    current = objects[object_id]
    container_chain: list[str] = []
    while True:
        _require(current["object_id"] not in seen, "object containment cycle encountered")
        seen.add(current["object_id"])
        reference = current["location"]
        if reference["kind"] == "inside_object":
            container_chain.append(reference["id"])
            current = objects[reference["id"]]
            continue
        if reference["kind"] == "carried_by_actor":
            carrier = state["actors"][reference["id"]]
            return {
                "location_id": carrier["location_id"],
                "space_id": carrier.get("space_id"),
                "carrier_actor_id": reference["id"],
                "container_chain": container_chain,
            }
        if reference["kind"] == "inside_space":
            space = state["spaces"][reference["id"]]
            return {
                "location_id": space["parent_location_id"],
                "space_id": reference["id"],
                "carrier_actor_id": None,
                "container_chain": container_chain,
            }
        return {
            "location_id": reference["id"],
            "space_id": None,
            "carrier_actor_id": None,
            "container_chain": container_chain,
        }


def resolve_object_context(state: Mapping[str, Any], object_id: str) -> dict[str, Any]:
    """Return the current physical context derived from containment/carriage."""

    return deepcopy(_object_context(state, object_id))


def _carrier_for_location(
    state: Mapping[str, Any], location: Mapping[str, Any]
) -> str | None:
    if location["kind"] == "carried_by_actor":
        return location["id"]
    if location["kind"] == "inside_object":
        return _object_context(state, location["id"])["carrier_actor_id"]
    return None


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
        for child_id, child in state["objects"].items():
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
        for object_id in state.get("objects", {})
        if _object_context(state, object_id)["carrier_actor_id"] == actor_id
    }


def _external_motion_blocker(
    state: Mapping[str, Any], actor_id: str, moving_object_ids: set[str]
) -> str | None:
    return next(
        (
            blocker_actor_id
            for target_id, blocker_actor_id in sorted(state.get("body_blocks", {}).items())
            if target_id in moving_object_ids and blocker_actor_id != actor_id
        ),
        None,
    )


def body_blocks_released_by_actor_motion(
    state: Mapping[str, Any], actor_id: str
) -> list[str]:
    carried = _actor_carried_object_ids(state, actor_id)
    return sorted(
        target_id
        for target_id, blocker_actor_id in state.get("body_blocks", {}).items()
        if blocker_actor_id == actor_id or target_id in carried
    )


def actor_motion_has_external_body_block(
    state: Mapping[str, Any], actor_id: str
) -> bool:
    return (
        _external_motion_blocker(
            state, actor_id, _actor_carried_object_ids(state, actor_id)
        )
        is not None
    )


def _body_blocks_released_by_object_motion(
    state: Mapping[str, Any], object_id: str
) -> list[str]:
    moving = _object_subtree_ids(state, object_id)
    return sorted(target_id for target_id in state.get("body_blocks", {}) if target_id in moving)


def object_accessible(state: Mapping[str, Any], actor_id: str, object_id: str) -> tuple[bool, str]:
    actor = state["actors"].get(actor_id)
    item = state.get("objects", {}).get(object_id)
    if actor is None or not actor["alive"]:
        return False, "actor-not-alive"
    if item is None:
        return False, "object-missing"
    context = _object_context(state, object_id)
    if context["location_id"] != actor["location_id"] or context["space_id"] != actor.get("space_id"):
        return False, "object-not-in-physical-reach"
    for blocked_id in [object_id, *context["container_chain"]]:
        blocker = state.get("body_blocks", {}).get(blocked_id)
        if blocker is not None and blocker != actor_id:
            return False, "body-blocked"
    for container_id in context["container_chain"]:
        container = state["objects"][container_id]
        if container["locked"]:
            return False, "container-locked"
        if not container["open"]:
            return False, "container-closed"
    return True, "object-in-physical-reach"


# @section:actor_profiles_and_source_parsing - 居民画像、可见来源复制与标记解析
def deterministic_actor_profile(seed: int, actor_id: str) -> dict[str, int]:
    """Derive neutral, bounded individual features and make them event-citable.

    ``actor_id`` is used only as seed material when the actor is created.  The
    runtime never maps an ID (or an ID suffix) directly to an action.  Every
    later interpretation and preparation that uses these values cites the
    actor's private ``actor_profile_seeded`` event.
    """

    return {
        field: 1 + keyed_u64(seed, "actor-profile-v1", actor_id, field) % 8
        for field in _PROFILE_FIELDS
    }


def _copy_operation_from_visible_source(
    operation: Mapping[str, Any],
    profile: Mapping[str, int],
) -> tuple[str, dict[str, Any], dict[str, Any]]:
    """Return a locally reproducible copy interpretation and its audit basis."""

    interpreted = deepcopy(dict(operation))
    physical_form = str(interpreted.get("physical_form", ""))
    visible_complexity = max(
        1,
        len([part for part in physical_form.split("-") if part]),
    )
    precision = int(profile["copy_precision_u64"])
    literal = precision >= visible_complexity + 2
    variant = "literal-copy" if literal else "altered-copy"
    if not literal:
        if interpreted.get("operation") == "emit_signal":
            interpreted["physical_form"] = f"one-long-{physical_form}"
        elif interpreted.get("operation") == "enter_space":
            interpreted["operation"] = "remain"
    return (
        variant,
        interpreted,
        {
            "visible_complexity_u64": visible_complexity,
            "copy_precision_u64": precision,
            "threshold_rule": "literal-when-copy-precision-at-least-visible-complexity-plus-two",
        },
    )


def _signal_reading(
    signal: Mapping[str, Any] | None,
) -> tuple[str, list[str]]:
    """Interpret literal visible signal traces without consulting social truth."""

    if signal is None:
        return "no-current-signal", []
    tokens = [str(token) for token in signal.get("trace_tokens", [])]
    token_set = set(tokens)
    if {
        "spoken|may-I-cross-this-threshold",
        "gesture|two-soft-knocks",
    }.issubset(token_set):
        return "threshold-crossing-query", tokens
    if {
        "gesture|open-palm",
        "motion|step-away-from-threshold",
    }.issubset(token_set):
        return "entry-encouraging-gesture", tokens
    if {
        "gesture|closed-palm",
        "motion|hold-position-near-threshold",
    }.issubset(token_set):
        return "entry-discouraging-gesture", tokens
    if any(token.startswith("response-to|") for token in tokens) and any(
        token.startswith("expected-form|") for token in tokens
    ):
        return "copy-correction-demonstration", tokens
    return "unclassified-physical-signal", tokens


def _parse_mark_tokens(tokens: Sequence[str]) -> tuple[dict[str, str] | None, dict[str, Any] | None]:
    cue: dict[str, str] | None = None
    operation: dict[str, Any] | None = None
    for token in tokens:
        parts = token.split("|", 2)
        if len(parts) == 3 and parts[0] == "cue" and parts[1] in _CUE_KINDS:
            cue = {"kind": parts[1], "target_id": parts[2]}
        elif len(parts) >= 2 and parts[0] == "signal":
            operation = {
                "operation": "emit_signal",
                "operation_domain": "practice_expression",
                "physical_form": parts[-1],
                "target_actor_id": None,
            }
    return cue, operation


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


# @section:runtime_bootstrap_and_visibility - 文明运行时初始化、时钟与局部可见性
class CivilizationRuntime:
    """Actor-scoped causal runtime layered on the ecosystem journal/state."""

    def __init__(self, engine: "EcosystemEngine") -> None:
        self.engine = engine

    @property
    def state(self) -> dict[str, Any]:
        state = self.engine.reducer.state
        _require(state is not None and "objects" in state, "civilization layer is not enabled")
        return state

    def bootstrap_initial_facts(self) -> None:
        """Expand root physical state into individually citable world facts."""

        for actor_id in sorted(self.state["actors"]):
            actor = self.state["actors"][actor_id]
            physical_event = self.engine._commit(
                tick=0,
                phase="initial",
                kind="physical_actor_seeded",
                actor_id="system:world",
                scope="world",
                parents=[self.engine.root_event_id],
                payload={"actor": deepcopy(actor), "space_id": actor.get("space_id")},
                location_id=actor["location_id"],
            )
            self.state["last_fact_by_actor"][actor_id] = physical_event["event_id"]
            profile = deterministic_actor_profile(self.engine.config["seed"], actor_id)
            self.engine._commit(
                tick=0,
                phase="believe",
                kind="actor_profile_seeded",
                actor_id=actor_id,
                scope="private",
                owner_actor_id=actor_id,
                parents=[physical_event["event_id"]],
                payload={
                    "actor_id": actor_id,
                    "derivation": "deterministic-seed-features-v1",
                    "profile": profile,
                    "profile_commitment_sha256": sha256_json(profile),
                    "physical_actor_event_id": physical_event["event_id"],
                },
                location_id=actor["location_id"],
            )
        for space_id in sorted(self.state["spaces"]):
            space = self.state["spaces"][space_id]
            event = self.engine._commit(
                tick=0,
                phase="initial",
                kind="physical_space_seeded",
                actor_id="system:world",
                scope="world",
                parents=[self.engine.root_event_id],
                payload={"space": deepcopy(space)},
                location_id=space["parent_location_id"],
            )
            self.state["last_fact_by_space"][space_id] = event["event_id"]
        for object_id in sorted(self.state["objects"]):
            item = self.state["objects"][object_id]
            context = _object_context(self.state, object_id)
            event = self.engine._commit(
                tick=0,
                phase="initial",
                kind="physical_object_seeded",
                actor_id="system:world",
                scope="world",
                parents=[self.engine.root_event_id],
                payload={"object": deepcopy(item), "resolved_context": context},
                location_id=context["location_id"],
            )
            self.state["last_fact_by_object"][object_id] = event["event_id"]

    def _space_occupants(self, space_id: str) -> list[str]:
        return sorted(
            actor_id
            for actor_id, actor in self.state["actors"].items()
            if actor["alive"] and actor.get("space_id") == space_id
        )

    def _advance_time(self) -> dict[str, Any]:
        tick = self.engine.current_tick + 1
        event = self.engine._commit(
            tick=tick,
            phase="time",
            kind="time_advanced",
            actor_id="system:clock",
            scope="world",
            parents=[self.engine.latest_time_event_id],
            payload={"to_tick": tick},
        )
        self.engine.latest_time_event_id = event["event_id"]
        return event

    def elapse(self, ticks: int) -> None:
        _require(isinstance(ticks, int) and not isinstance(ticks, bool) and ticks >= 0, "elapsed ticks are invalid")
        for _ in range(ticks):
            self._advance_time()

    def _boundary(self, actor_id: str, time_event: Mapping[str, Any]) -> dict[str, Any]:
        actor = self.state["actors"].get(actor_id)
        _require(actor is not None and actor["alive"], "civilization turn requires a living actor")
        return self.engine._commit(
            tick=time_event["tick"],
            phase="observe",
            kind="decision_boundary_opened",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[time_event["event_id"]],
            payload={
                "decision_id": f"civilization-decision:{actor_id}:{time_event['tick']}",
                "boundary_sequence_u64": 1,
            },
            location_id=actor["location_id"],
        )

    def _object_visible_from_context(
        self,
        object_id: str,
        *,
        location_id: str,
        space_id: str | None,
    ) -> bool:
        item = self.state["objects"].get(object_id)
        if item is None:
            return False
        if item["object_kind"] == "portal":
            attached = {
                attached_space_id
                for attached_space_id, space in self.state["spaces"].items()
                if space["portal_object_id"] == object_id
            }
            return (
                item["location"] == {"kind": "at_location", "id": location_id}
                and (space_id is None or space_id in attached)
            )
        context = _object_context(self.state, object_id)
        if context["location_id"] != location_id or context["space_id"] != space_id:
            return False
        return all(
            self.state["objects"][container_id]["open"]
            and not self.state["objects"][container_id]["locked"]
            for container_id in context["container_chain"]
        )

    def _event_visible_from_context(
        self,
        actor_id: str,
        event: Mapping[str, Any],
        *,
        location_id: str,
        space_id: str | None,
    ) -> bool:
        if event["scope"] != "world":
            return False
        if event["kind"] == "actor_moved":
            return (
                space_id is None
                and location_id
                in {
                    event["payload"].get("from_location_id"),
                    event["payload"].get("to_location_id"),
                }
            )
        if event["location_id"] is not None and event["location_id"] != location_id:
            return False
        payload = event["payload"]
        if event["kind"] == "physical_actor_seeded":
            seeded_actor = payload.get("actor")
            return (
                isinstance(seeded_actor, Mapping)
                and seeded_actor.get("actor_id") == actor_id
            )
        if event["kind"] == "actor_space_changed":
            return space_id in {payload.get("from_space_id"), payload.get("to_space_id")}
        if event["kind"] == "physical_space_seeded":
            space = payload.get("space")
            return isinstance(space, Mapping) and space_id in {None, space.get("space_id")}
        if event["kind"] == "physical_object_seeded":
            context = payload.get("resolved_context")
            item = payload.get("object")
            if isinstance(item, Mapping) and item.get("object_kind") == "portal":
                attached = {
                    space_id
                    for space_id, space in self.state["spaces"].items()
                    if space["portal_object_id"] == item.get("object_id")
                }
                return space_id is None or space_id in attached
            return (
                isinstance(item, Mapping)
                and isinstance(context, Mapping)
                and context.get("location_id") == location_id
                and self._object_visible_from_context(
                    item.get("object_id", ""), location_id=location_id, space_id=space_id
                )
            )
        if event["kind"] in {"object_relocated", "object_state_changed", "body_block_changed"}:
            object_id = payload.get("object_id", payload.get("target_id"))
            item = self.state["objects"].get(object_id)
            if item is not None and item["object_kind"] == "portal":
                attached = {
                    space_id
                    for space_id, space in self.state["spaces"].items()
                    if space["portal_object_id"] == object_id
                }
                return space_id is None or space_id in attached
            if isinstance(object_id, str):
                return self._object_visible_from_context(
                    object_id, location_id=location_id, space_id=space_id
                )
        if "space_id" in payload:
            return payload.get("space_id") == space_id
        # Legacy/public-location world events have no enclosure coordinate.
        return space_id is None

    def _event_is_locally_visible(self, actor_id: str, event: Mapping[str, Any]) -> bool:
        actor = self.state["actors"][actor_id]
        if event["tick"] > self.engine.current_tick:
            return False
        return self._event_visible_from_context(
            actor_id,
            event,
            location_id=actor["location_id"],
            space_id=actor.get("space_id"),
        )

    def _actor_context_before_sequence(
        self,
        actor_id: str,
        sequence: int,
    ) -> tuple[str, str | None] | None:
        location_id: str | None = None
        space_id: str | None = None
        for candidate in self.engine.journal.events:
            if candidate["sequence"] >= sequence:
                break
            if candidate["kind"] == "physical_actor_seeded":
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

    def _event_was_locally_visible(self, actor_id: str, event: Mapping[str, Any]) -> bool:
        context = self._actor_context_before_sequence(actor_id, event["sequence"])
        if context is None:
            return False
        location_id, space_id = context
        return self._event_visible_from_context(
            actor_id,
            event,
            location_id=location_id,
            space_id=space_id,
        )

    def _is_current_persistent_fact(self, event_id: str) -> bool:
        return any(
            event_id in facts.values()
            for facts in (
                self.state["last_fact_by_actor"],
                self.state["last_fact_by_object"],
                self.state["last_fact_by_space"],
            )
        )

    def _observation(
        self,
        actor_id: str,
        time_event: Mapping[str, Any],
        evidence_event_ids: Sequence[str],
        projection: Mapping[str, Any],
        *,
        perception_mode: str,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        boundary = self._boundary(actor_id, time_event)
        evidence: list[str] = []
        for event_id in evidence_event_ids:
            event = self.engine.journal.get(event_id)
            _require(self._event_is_locally_visible(actor_id, event), f"world evidence is not locally visible: {event_id}")
            if event_id not in evidence:
                evidence.append(event_id)
        _require(bool(evidence), "civilization observation requires world evidence")
        observation = self.engine._commit(
            tick=time_event["tick"],
            phase="observe",
            kind="observation_recorded",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[boundary["event_id"], *evidence],
            payload={
                "observed_event_ids": evidence,
                "projection": deepcopy(dict(projection)),
                "perception_mode": perception_mode,
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        return boundary, observation

    def _source_material(
        self,
        actor_id: str,
        *,
        source_object_id: str | None,
        source_event_id: str | None,
        cue: Mapping[str, str] | None,
    ) -> tuple[str, str, str, list[str], dict[str, str], dict[str, Any], dict[str, Any]]:
        _require((source_object_id is None) != (source_event_id is None), "exactly one practice source is required")
        if source_object_id is not None:
            item = self.state["objects"].get(source_object_id)
            _require(item is not None, "practice carrier object is missing")
            accessible, reason = object_accessible(self.state, actor_id, source_object_id)
            _require(accessible, f"practice carrier cannot be observed: {reason}")
            _require(item["trace_medium"] != "none" and item["mark_tokens"], "object carries no practice trace")
            parsed_cue, parsed_operation = _parse_mark_tokens(item["mark_tokens"])
            _require(parsed_cue is not None and parsed_operation is not None, "physical trace is not interpretable by this runtime")
            evidence_id = self.state["last_fact_by_object"][source_object_id]
            projection = {
                "source_ref": source_object_id,
                "source_kind": item["trace_medium"],
                "visible_mark_tokens": list(item["mark_tokens"]),
                "carrier_context": _object_context(self.state, source_object_id),
            }
            return (
                source_object_id,
                item["trace_medium"],
                evidence_id,
                [evidence_id],
                parsed_cue,
                parsed_operation,
                projection,
            )
        assert source_event_id is not None
        source = self.engine.journal.get(source_event_id)
        _require(self._event_is_locally_visible(actor_id, source), "practice source event is not locally observable")
        _require(
            self._event_was_locally_visible(actor_id, source),
            "practice source event was not observable by this actor when it occurred",
        )
        _require(
            source["tick"] == self.engine.current_tick,
            "past events require a persistent record, physical mark, or current telling",
        )
        _require(source["scope"] == "world", "practice source must be a world event")
        inferred_cue = deepcopy(dict(cue)) if cue is not None else None
        operation: dict[str, Any] | None = None
        source_kind = "past_event"
        projection = {
            "source_ref": source_event_id,
            "source_kind": source_kind,
            "observed_kind": source["kind"],
            "observable_payload": observable_world_payload(source),
        }
        if source["kind"] == "signal_emitted":
            source_kind = "telling"
            tokens = source["payload"].get("trace_tokens", [])
            parsed_cue, parsed_operation = _parse_mark_tokens(tokens)
            if parsed_cue is not None:
                inferred_cue = parsed_cue
            if parsed_operation is not None:
                operation = parsed_operation
            elif inferred_cue is not None:
                operation = {
                    "operation": "emit_signal",
                    "operation_domain": "observed_signal_copy",
                    "physical_form": source["payload"]["physical_form"],
                    "target_actor_id": None,
                }
        elif source["kind"] == "object_relocated":
            source_kind = "demonstration"
            after = source["payload"]["after_location"]
            if after["kind"] == "carried_by_actor":
                operation = {"operation": "pick_up_object", "object_id": source["payload"]["object_id"]}
            else:
                operation = {
                    "operation": "place_object",
                    "object_id": source["payload"]["object_id"],
                    "destination": deepcopy(after),
                }
        elif source["kind"] == "actor_space_changed":
            source_kind = "demonstration"
            operation = {
                "operation": "enter_space" if source["payload"]["to_space_id"] is not None else "exit_space",
                "space_id": source["payload"]["to_space_id"] or source["payload"]["from_space_id"],
            }
        elif source["kind"] == "object_state_changed":
            source_kind = "demonstration"
            field = source["payload"]["field"]
            after = source["payload"]["after"]
            operation_by_state = {
                ("open", True): "open_object",
                ("open", False): "close_object",
                ("locked", True): "lock_object",
                ("locked", False): "unlock_object",
            }
            _require((field, after) in operation_by_state, "observed object state has no reusable operation")
            operation = {
                "operation": operation_by_state[(field, after)],
                "object_id": source["payload"]["object_id"],
            }
        _require(inferred_cue is not None and inferred_cue.get("kind") in _CUE_KINDS, "event learning requires a physical cue")
        _require(operation is not None, "observed event has no reusable physical operation")
        projection["source_kind"] = source_kind
        return (
            source_event_id,
            source_kind,
            source_event_id,
            [source_event_id],
            inferred_cue,
            operation,
            projection,
        )

    # @section:practice_source_learning - 实践来源观察、解释、修订与留存
    def observe_practice_source(
        self,
        actor_id: str,
        *,
        source_object_id: str | None = None,
        source_event_id: str | None = None,
        cue: Mapping[str, str] | None = None,
        response_event_id: str | None = None,
    ) -> dict[str, Any]:
        """Observe, interpret and privately retain/revise one practice source."""

        # @section:practice_source_resolution - 解析来源、证据、线索与可见操作
        (
            source_ref,
            source_kind,
            source_fact_id,
            evidence,
            interpreted_cue,
            operation,
            projection,
        ) = self._source_material(
            actor_id,
            source_object_id=source_object_id,
            source_event_id=source_event_id,
            cue=cue,
        )
        private = self.state["private"][actor_id]
        profile = deepcopy(private["decision_profile"])
        profile_event_id = private["decision_profile_event_id"]
        _require(
            isinstance(profile_event_id, str) and bool(profile),
            "practice interpretation requires an event-citable actor profile",
        )
        prior_id = private["practice_source_heads"].get(source_ref)
        prior_event: Mapping[str, Any] | None = (
            None if prior_id is None else self.engine.journal.get(prior_id)
        )
        response_event: Mapping[str, Any] | None = None
        response_assessment: dict[str, Any] = {
            "classification": "no-new-response",
            "content_changes_copy": False,
            "response_event_id": None,
        }
        # @section:practice_response_evidence - 校验具体回应及其因果和可见内容
        if response_event_id is not None:
            response_event = self.engine.journal.get(response_event_id)
            _require(response_event["scope"] == "world", "practice revision response must be a world event")
            _require(
                response_event["actor_id"] not in {actor_id, "system:world", "system:clock"},
                "practice revision response must be produced by another concrete actor",
            )
            _require(
                response_event["kind"]
                in {
                    "signal_emitted",
                    "body_block_changed",
                    "object_relocated",
                    "object_state_changed",
                    "actor_space_changed",
                },
                "practice revision response must be an observable signal, body, or object operation",
            )
            _require(
                self._event_is_locally_visible(actor_id, response_event),
                "practice revision response is not locally observable",
            )
            _require(
                response_event["tick"] == self.engine.current_tick,
                "practice revision response must be observed when it occurs",
            )
            _require(prior_event is not None, "response-based revision requires a previously retained source")
            response_tokens = [
                str(token)
                for token in response_event["payload"].get("trace_tokens", [])
            ]
            responded_to_ids = [
                token.split("|", 1)[1]
                for token in response_tokens
                if token.startswith("response-to|")
            ]
            _require(
                len(responded_to_ids) == 1,
                "practice response must physically identify exactly one learner action",
            )
            responded_to = self.engine.journal.get(responded_to_ids[0])
            _require(
                responded_to["scope"] == "world"
                and responded_to["actor_id"] == actor_id
                and responded_to["sequence"] > prior_event["sequence"],
                "practice response must identify the learner's later world action",
            )
            response_trace_ids = {
                event["event_id"]
                for event in self.engine.journal.trace(response_event_id)["events"]
            }
            _require(
                responded_to["event_id"] in response_trace_ids,
                "practice response must causally descend from the identified learner action",
            )
            evidence = [*evidence, response_event_id]
            response_projection = observable_world_payload(response_event)
            projection = {
                **projection,
                "revision_response": {
                    "event_id": response_event_id,
                    "kind": response_event["kind"],
                    "actor_identity_visible": (
                        response_event["kind"] != "signal_emitted"
                        or response_event["payload"].get("source_identity_visible") is True
                    ),
                    "actor_id": (
                        response_event["actor_id"]
                        if response_event["kind"] != "signal_emitted"
                        or response_event["payload"].get("source_identity_visible") is True
                        else None
                    ),
                    "observable_payload": response_projection,
                    "responded_to_event_id": responded_to["event_id"],
                },
            }
            prior_fragment = prior_event["payload"]["fragment"]
            source_form = str(operation.get("physical_form", ""))
            prior_form = str(
                prior_fragment.get("operation_template", {}).get("physical_form", "")
            )
            expected_forms = {
                token.split("|", 1)[1]
                for token in response_tokens
                if token.startswith("expected-form|")
            }
            observed_forms = {
                token.split("|", 1)[1]
                for token in response_tokens
                if token.startswith("observed-form|")
            }
            corrective = (
                response_event["kind"] == "signal_emitted"
                and response_event["payload"].get("operation_domain")
                in {"public_opposition", "concrete_response"}
                and expected_forms == {source_form}
                and observed_forms == {prior_form}
                and prior_form != source_form
            )
            response_assessment = {
                "classification": (
                    "visible-copy-correction" if corrective else "visible-non-corrective-response"
                ),
                "content_changes_copy": corrective,
                "response_event_id": response_event_id,
                "responded_to_event_id": responded_to["event_id"],
                "source_operation_sha256": sha256_json(operation),
                "prior_operation_sha256": sha256_json(
                    prior_fragment.get("operation_template", {})
                ),
                "response_projection_sha256": sha256_json(response_projection),
                "expected_forms": sorted(expected_forms),
                "observed_forms": sorted(observed_forms),
            }
        # @section:practice_observation_record - 推进时间并记录实践来源观察
        time_event = self._advance_time()
        _, observation = self._observation(
            actor_id,
            time_event,
            evidence,
            projection,
            perception_mode="direct_practice_source_contact",
        )
        # @section:practice_interpretation_revision - 根据画像与回应决定首次解释或修订
        if prior_event is None:
            (
                variant,
                interpreted_operation,
                copy_basis,
            ) = _copy_operation_from_visible_source(operation, profile)
            revision_u64 = 1
            certainty_u64 = 4
            revision_applied = True
        elif response_assessment["content_changes_copy"] is True:
            variant = "literal-copy"
            interpreted_operation = deepcopy(operation)
            copy_basis = {
                "visible_complexity_u64": max(
                    1,
                    len(
                        [
                            part
                            for part in str(operation.get("physical_form", "")).split("-")
                            if part
                        ]
                    ),
                ),
                "copy_precision_u64": int(profile["copy_precision_u64"]),
                "threshold_rule": "visible-corrective-response-restores-observed-source-form",
            }
            revision_u64 = (
                int(
                    prior_event["payload"]["fragment"].get(
                        "interpretation_revision_u64", 1
                    )
                )
                + 1
            )
            certainty_u64 = min(
                8,
                int(prior_event["payload"]["fragment"].get("certainty_u64", 4)) + 2,
            )
            revision_applied = True
        else:
            prior_fragment = deepcopy(prior_event["payload"]["fragment"])
            variant = str(prior_fragment["interpretation_variant"])
            interpreted_operation = deepcopy(prior_fragment["operation_template"])
            copy_basis = deepcopy(prior_fragment.get("copy_basis", {}))
            revision_u64 = int(
                prior_fragment.get("interpretation_revision_u64", 1)
            )
            certainty_u64 = int(prior_fragment.get("certainty_u64", 4))
            revision_applied = False
        # @section:practice_fragment_commitment - 构造可追溯的私有实践片段
        fragment_id = f"fragment:{actor_id}:{sha256_json({'source_ref': source_ref, 'cue': interpreted_cue})[:12]}"
        fragment = {
            "fragment_id": fragment_id,
            "source_ref": source_ref,
            "source_kind": source_kind,
            "source_event_id": source_fact_id,
            "observed_tick": time_event["tick"],
            "interpretation_revision_u64": revision_u64,
            "interpretation_variant": variant,
            "cue": deepcopy(interpreted_cue),
            "operation_template": interpreted_operation,
            "certainty_u64": certainty_u64,
            "copy_basis": copy_basis,
            "profile_event_id": profile_event_id,
            "revision_assessment": response_assessment,
            "callable": True,
        }
        interpretation_parents = [observation["event_id"], profile_event_id]
        if prior_id is not None:
            interpretation_parents.append(prior_id)
        interpretation = self.engine._commit(
            tick=time_event["tick"],
            phase="interpret",
            kind="interpretation_formed",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=interpretation_parents,
            payload={
                "observation_event_id": observation["event_id"],
                "practice_interpretation": deepcopy(fragment),
                "profile_event_id": profile_event_id,
                "profile_factors": {
                    "copy_precision_u64": profile["copy_precision_u64"],
                },
                "response_assessment": deepcopy(response_assessment),
                "source_identity_known": (
                    source_kind == "demonstration"
                    and self.engine.journal.get(source_fact_id)["actor_id"] != "system:world"
                )
                or (
                    source_kind == "telling"
                    and projection.get("observable_payload", {}).get("source_identity_visible") is True
                ),
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        # @section:practice_memory_persistence - 记录、修订或保留实践记忆头
        if prior_id is None:
            memory_kind = "practice_memory_recorded"
            memory_parents = [interpretation["event_id"]]
            memory_payload = {"interpretation_event_id": interpretation["event_id"], "fragment": fragment}
        elif revision_applied:
            memory_kind = "practice_memory_revised"
            memory_parents = [interpretation["event_id"], prior_id]
            if response_event_id is not None:
                memory_parents.append(response_event_id)
            memory_payload = {
                "interpretation_event_id": interpretation["event_id"],
                "revises_event_id": prior_id,
                "fragment": fragment,
                "revision_reason": response_assessment["classification"],
                "revision_response_event_id": response_event_id,
                "revision_basis": deepcopy(response_assessment),
            }
        else:
            memory_kind = None
            memory_parents = []
            memory_payload = {}
        memory = (
            self.engine.journal.get(prior_id)
            if memory_kind is None
            else self.engine._commit(
                tick=time_event["tick"],
                phase="remember",
                kind=memory_kind,
                actor_id=actor_id,
                scope="private",
                owner_actor_id=actor_id,
                parents=memory_parents,
                payload=memory_payload,
                location_id=self.state["actors"][actor_id]["location_id"],
            )
        )
        return {
            "observation_event_id": observation["event_id"],
            "interpretation_event_id": interpretation["event_id"],
            "memory_event_id": memory["event_id"],
            "stance_event_id": None,
            "fragment_id": fragment_id,
            "variant": variant,
            "profile_event_id": profile_event_id,
            "revision_applied": revision_applied,
            "response_assessment": response_assessment,
        }

    # @section:private_memory_claims_and_expectations - 私有记忆、主张与回应预期管理
    def forget_practice(self, actor_id: str, fragment_id: str) -> dict[str, Any]:
        private = self.state["private"][actor_id]
        record = private["practice_memories"].get(fragment_id)
        _require(record is not None and record["active"], "practice fragment is not currently retained")
        retained_event = self.engine.journal.get(record["event_id"])
        retention_ticks = 4 + keyed_u64(self.engine.config["seed"], "practice-retention", actor_id, fragment_id) % 5
        _require(self.engine.current_tick - retained_event["tick"] >= retention_ticks, "ordinary elapsed time has not reached forgetting threshold")
        event = self.engine._commit(
            tick=self.engine.current_tick,
            phase="remember",
            kind="practice_memory_forgotten",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[self.engine.latest_time_event_id, record["event_id"]],
            payload={
                "fragment_id": fragment_id,
                "forgets_event_id": record["event_id"],
                "elapsed_ticks": self.engine.current_tick - retained_event["tick"],
                "retention_threshold_ticks": retention_ticks,
                "reason": "elapsed-time-without-refresh",
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        return {"forget_event_id": event["event_id"], "fragment_id": fragment_id}

    def _target_fact(
        self, actor_id: str, target: Mapping[str, str]
    ) -> tuple[str, dict[str, Any]]:
        kind = target.get("kind")
        target_id = target.get("id")
        if kind == "object":
            _require(target_id in self.state["objects"], "claim/expectation object target is missing")
            return self.state["last_fact_by_object"][target_id], {
                "target": deepcopy(dict(target)),
                "physical_state": visible_object_projection(self.state, target_id),
            }
        if kind == "space":
            _require(target_id in self.state["spaces"], "claim/expectation space target is missing")
            return self.state["last_fact_by_space"][target_id], {
                "target": deepcopy(dict(target)),
                "physical_state": deepcopy(self.state["spaces"][target_id]),
                "occupant_actor_ids": (
                    self._space_occupants(target_id)
                    if self.state["actors"][actor_id].get("space_id") == target_id
                    else []
                ),
            }
        if kind == "signal":
            signal = self.state["signals"].get(target_id)
            _require(signal is not None, "claim/expectation signal target is missing")
            return signal["source_event_id"], {
                "target": deepcopy(dict(target)),
                "physical_state": visible_signal_projection(signal),
            }
        raise ContractViolation("claim/expectation target kind is invalid")

    def form_claim(
        self,
        actor_id: str,
        *,
        target: Mapping[str, str],
        assertion: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Record one actor's version; it grants no access and blocks nothing."""

        if target.get("kind") == "object":
            accessible, reason = object_accessible(self.state, actor_id, target.get("id", ""))
            _require(accessible, f"claim target was not physically observed: {reason}")
        elif target.get("kind") == "space":
            space = self.state["spaces"].get(target.get("id"))
            _require(
                space is not None and self.state["actors"][actor_id]["location_id"] == space["parent_location_id"],
                "claim space was not physically reached",
            )
        fact_id, projection = self._target_fact(actor_id, target)
        time_event = self._advance_time()
        _, observation = self._observation(
            actor_id,
            time_event,
            [fact_id],
            projection,
            perception_mode="direct_target_inspection",
        )
        interpretation = self.engine._commit(
            tick=time_event["tick"],
            phase="interpret",
            kind="interpretation_formed",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[observation["event_id"]],
            payload={
                "observation_event_id": observation["event_id"],
                "interpreted_target": deepcopy(dict(target)),
                "interpretation_basis": "actor-local-contact",
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        target_key = f"{target['kind']}:{target['id']}"
        prior_id = self.state["private"][actor_id]["claim_heads"].get(target_key)
        parents = [observation["event_id"], interpretation["event_id"]]
        if prior_id is not None:
            parents.append(prior_id)
        event = self.engine._commit(
            tick=time_event["tick"],
            phase="believe",
            kind="claim_version_recorded",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=parents,
            payload={
                "target": deepcopy(dict(target)),
                "claim": deepcopy(dict(assertion)),
                "revises_event_id": prior_id,
                "observation_event_id": observation["event_id"],
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        return {"claim_event_id": event["event_id"], "revises_event_id": prior_id}

    def record_response_expectation(
        self,
        actor_id: str,
        *,
        target: Mapping[str, str],
        expected_response: Mapping[str, Any],
        evidence_event_ids: Sequence[str],
        certainty_u64: int = 6,
    ) -> dict[str, Any]:
        _require(0 <= certainty_u64 <= 8, "expectation certainty is outside the bounded range")
        _require(bool(evidence_event_ids), "response expectation needs observed evidence")
        for event_id in evidence_event_ids:
            response_event = self.engine.journal.get(event_id)
            _require(response_event["scope"] == "world", "response expectation evidence must be a world event")
            _require(
                self._event_was_locally_visible(actor_id, response_event),
                "response expectation evidence was not locally observable when it occurred",
            )
            _require(
                response_event["tick"] == self.engine.current_tick
                or (
                    response_event["kind"] == "signal_emitted"
                    and response_event["payload"].get("expires_tick", -1) > self.engine.current_tick
                ),
                "response expectation needs a current event or an unexpired observed signal; use retained private memory later",
            )
        time_event = self._advance_time()
        _, observation = self._observation(
            actor_id,
            time_event,
            list(evidence_event_ids),
            {"target": deepcopy(dict(target)), "observed_response_event_ids": list(evidence_event_ids)},
            perception_mode="observed_concrete_response",
        )
        interpretation = self.engine._commit(
            tick=time_event["tick"],
            phase="interpret",
            kind="interpretation_formed",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[observation["event_id"]],
            payload={
                "observation_event_id": observation["event_id"],
                "interpreted_response": deepcopy(dict(expected_response)),
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        key = f"{target['kind']}:{target['id']}"
        prior_id = self.state["private"][actor_id]["expectation_heads"].get(key)
        parents = [observation["event_id"], interpretation["event_id"]]
        if prior_id is not None:
            parents.append(prior_id)
        event = self.engine._commit(
            tick=time_event["tick"],
            phase="believe",
            kind="response_expectation_recorded",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=parents,
            payload={
                "target": deepcopy(dict(target)),
                "expected_response": deepcopy(dict(expected_response)),
                "certainty_u64": certainty_u64,
                "revises_event_id": prior_id,
                "observation_event_id": observation["event_id"],
                "evidence_event_ids": list(evidence_event_ids),
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        return {"expectation_event_id": event["event_id"], "revises_event_id": prior_id}

    # @section:cue_interpretation_and_candidates - 场景线索证据、实践激活与行动候选
    @staticmethod
    def _cue_key(cue: Mapping[str, Any]) -> str:
        return f"{cue.get('kind')}:{cue.get('target_id')}"

    def _visible_object_obstruction(self, actor_id: str, object_id: str) -> str | None:
        return visible_object_obstruction(self.state, actor_id, object_id)

    def _cue_evidence(self, actor_id: str, cue: Mapping[str, Any]) -> tuple[list[str], dict[str, Any]]:
        kind = cue.get("kind")
        target_id = cue.get("target_id")
        _require(kind in _CUE_KINDS and isinstance(target_id, str), "decision cue is invalid")
        actor = self.state["actors"][actor_id]
        evidence: list[str] = []
        projection: dict[str, Any] = {
            "cue": {"kind": kind, "target_id": target_id},
            "actor_location_id": actor["location_id"],
            "actor_space_id": actor.get("space_id"),
            "carried_mass_u64": carried_mass(self.state, actor_id),
            "carry_capacity_u64": actor["carry_capacity_u64"],
        }
        if kind in {
            "object_access",
            "object_return",
            "object_response",
            "container_access",
            "object_lock",
            "object_unlock",
            "body_block",
            "body_unblock",
        }:
            _require(target_id in self.state["objects"], "cue object is missing")
            target_item = self.state["objects"][target_id]
            if target_item["object_kind"] == "portal":
                accessible = self._portal_accessible(actor_id, target_id)
                reason = "object-in-physical-reach" if accessible else "object-not-in-physical-reach"
            else:
                accessible, reason = object_accessible(self.state, actor_id, target_id)
            obstruction_id = target_id if accessible else self._visible_object_obstruction(actor_id, target_id)
            _require(
                obstruction_id is not None,
                "cue target has no locally visible physical access path",
            )
            evidence.append(self.state["last_fact_by_object"][obstruction_id])
            projection.update(
                {
                    "target_object_id": target_id,
                    "physically_accessible": accessible,
                    "access_reason": reason,
                    "access_obstruction_object": (
                        None
                        if accessible
                        else visible_object_projection(self.state, obstruction_id)
                    ),
                    "body_blocker_actor_id": self.state["body_blocks"].get(obstruction_id),
                }
            )
            if accessible:
                projection["target_object"] = visible_object_projection(self.state, target_id)
                projection["resolved_context"] = _object_context(self.state, target_id)
            destination = cue.get("destination")
            if destination is not None:
                _require(isinstance(destination, Mapping), "object destination cue is invalid")
                projection["destination"] = deepcopy(dict(destination))
        elif kind in {"space_entry", "space_exit", "signal_response"}:
            _require(target_id in self.state["spaces"], "cue space is missing")
            space = self.state["spaces"][target_id]
            portal_id = space["portal_object_id"]
            evidence.extend(
                [self.state["last_fact_by_space"][target_id], self.state["last_fact_by_object"][portal_id]]
            )
            projection.update(
                {
                    "target_space": deepcopy(space),
                    "portal": visible_object_projection(self.state, portal_id),
                    "occupant_actor_ids": (
                        self._space_occupants(target_id)
                        if actor.get("space_id") == target_id
                        else []
                    ),
                    "body_blocker_actor_id": self.state["body_blocks"].get(portal_id),
                }
            )
        elif kind == "travel":
            _require(target_id in self.state["locations"], "travel destination is missing")
            evidence.append(self.state["last_fact_by_actor"].get(actor_id, self.engine.root_event_id))
            projection["destination_location_id"] = target_id
            projection["adjacent"] = target_id in self.state["locations"][actor["location_id"]]["neighbors"]
        elif kind == "expression":
            _require(isinstance(cue.get("physical_form"), str) and cue["physical_form"], "expression needs a physical form")
            evidence.append(self.state["last_fact_by_actor"].get(actor_id, self.engine.root_event_id))
            projection["prepared_physical_form"] = cue["physical_form"]
        elif kind == "remain":
            evidence.append(self.state["last_fact_by_actor"].get(actor_id, self.engine.root_event_id))
        signal_event_id = cue.get("signal_event_id")
        if signal_event_id is not None:
            signal_event = self.engine.journal.get(signal_event_id)
            _require(signal_event["kind"] == "signal_emitted", "cue signal evidence is not a physical signal")
            _require(self._event_is_locally_visible(actor_id, signal_event), "cue signal is not locally observable")
            _require(
                signal_event["payload"].get("expires_tick", -1) > self.engine.current_tick,
                "cue signal is no longer physically present",
            )
            _require(
                self._event_was_locally_visible(actor_id, signal_event),
                "cue signal was not observable by this actor when emitted",
            )
            evidence.append(signal_event_id)
            projection["cue"]["signal_event_id"] = signal_event_id
            projection["current_signal"] = {
                **visible_signal_projection(signal_event["payload"]),
                "source_event_id": signal_event_id,
            }
        for event_id in cue.get("observed_event_ids", []):
            event = self.engine.journal.get(event_id)
            _require(self._event_is_locally_visible(actor_id, event), "additional cue evidence is not locally observable")
            _require(
                (
                    self._is_current_persistent_fact(event_id)
                    or (
                        event["tick"] == self.engine.current_tick
                        and self._event_was_locally_visible(actor_id, event)
                    )
                    or (
                        event["kind"] == "signal_emitted"
                        and event["payload"].get("expires_tick", -1) > self.engine.current_tick
                        and self._event_was_locally_visible(actor_id, event)
                    )
                ),
                "additional cue evidence is neither a current physical fact nor an event observed when it occurred",
            )
            evidence.append(event_id)
        return list(dict.fromkeys(evidence)), projection

    def _active_practice_for_cue(self, actor_id: str, cue: Mapping[str, Any]) -> dict[str, Any] | None:
        cue_for_memory = (
            {"kind": "space_entry", "target_id": cue["target_id"]}
            if cue.get("kind") == "signal_response"
            else (
                {"kind": "object_access", "target_id": cue["target_id"]}
                if cue.get("kind") == "object_response"
                else cue
            )
        )
        key = self._cue_key(cue_for_memory)
        matches = [
            record
            for record in self.state["private"][actor_id]["practice_memories"].values()
            if record["active"] and self._cue_key(record["fragment"]["cue"]) == key
        ]
        if not matches:
            return None
        matches.sort(key=lambda item: (item["fragment"]["interpretation_revision_u64"], item["event_id"]), reverse=True)
        return deepcopy(matches[0])

    def _resolve_practice_operation(
        self,
        actor_id: str,
        cue: Mapping[str, Any],
        template: Mapping[str, Any],
    ) -> dict[str, Any]:
        spec = deepcopy(dict(template))
        if spec.get("operation") == "emit_signal":
            if spec.get("target_actor_id") is None and cue["kind"] in {"space_entry", "signal_response"}:
                requested_target = cue.get("target_actor_id")
                if isinstance(requested_target, str) and requested_target != actor_id:
                    spec["target_actor_id"] = requested_target
                else:
                    occupants = [
                        item
                        for item in self._space_occupants(cue["target_id"])
                        if item != actor_id
                    ]
                    spec["target_actor_id"] = occupants[0] if occupants else None
            spec.setdefault("trace_tokens", [])
        return spec

    def _direct_physical_spec(self, actor_id: str, cue: Mapping[str, Any]) -> dict[str, Any] | None:
        kind = cue["kind"]
        target_id = cue["target_id"]
        actor = self.state["actors"][actor_id]
        if kind == "object_access":
            item = self.state["objects"][target_id]
            if item["location"] == {"kind": "carried_by_actor", "id": actor_id}:
                destination = (
                    {"kind": "inside_space", "id": actor["space_id"]}
                    if actor.get("space_id") is not None
                    else {"kind": "at_location", "id": actor["location_id"]}
                )
                return {"operation": "place_object", "object_id": target_id, "destination": destination}
            return {"operation": "pick_up_object", "object_id": target_id}
        if kind == "object_return":
            destination = cue.get("destination")
            _require(isinstance(destination, Mapping), "object return requires a physical destination")
            return {"operation": "place_object", "object_id": target_id, "destination": deepcopy(dict(destination))}
        if kind == "object_response":
            return {
                "operation": "emit_signal",
                "operation_domain": "concrete_object_response",
                "physical_form": "open-hand-object-response",
                "target_actor_id": None,
                "trace_tokens": [],
            }
        if kind == "container_access":
            item = self.state["objects"][target_id]
            if item["locked"]:
                return {"operation": "unlock_object", "object_id": target_id}
            if not item["open"]:
                return {"operation": "open_object", "object_id": target_id}
            return {"operation": "close_object", "object_id": target_id}
        if kind == "object_lock":
            return {"operation": "lock_object", "object_id": target_id}
        if kind == "object_unlock":
            return {"operation": "unlock_object", "object_id": target_id}
        if kind == "body_block":
            return {"operation": "set_body_block", "target_id": target_id}
        if kind == "body_unblock":
            return {"operation": "clear_body_block", "target_id": target_id}
        if kind == "space_entry":
            return {"operation": "enter_space", "space_id": target_id}
        if kind == "space_exit":
            space = self.state["spaces"][target_id]
            portal = self.state["objects"][space["portal_object_id"]]
            if portal["locked"]:
                return {"operation": "unlock_object", "object_id": portal["object_id"]}
            if not portal["open"]:
                return {"operation": "open_object", "object_id": portal["object_id"]}
            return {"operation": "exit_space", "space_id": target_id}
        if kind == "travel":
            return {
                "operation": "move_location",
                "from_location_id": actor["location_id"],
                "to_location_id": target_id,
            }
        if kind == "expression":
            return {
                "operation": "emit_signal",
                "operation_domain": str(cue.get("operation_domain", "physical_expression")),
                "physical_form": cue["physical_form"],
                "target_actor_id": cue.get("target_actor_id"),
                "trace_tokens": list(cue.get("trace_tokens", [])),
            }
        if kind == "signal_response":
            return {
                "operation": "emit_signal",
                "operation_domain": "concrete_response",
                "physical_form": "open-palm-response",
                "target_actor_id": None,
                "trace_tokens": [],
            }
        return None

    def _candidate_for_spec(
        self,
        actor_id: str,
        cue: Mapping[str, Any],
        mode: str,
        spec: Mapping[str, Any],
    ) -> dict[str, Any]:
        operation = spec["operation"]
        signature = (
            f"civilization:{operation}:{cue['target_id']}:"
            f"{sha256_json(dict(spec))[:16]}"
        )
        primitive = {
            "emit_signal": "produce_local_physical_signal",
            "pick_up_object": "grasp_and_carry_object",
            "place_object": "release_object_at_reachable_destination",
            "open_object": "move_unlocked_panel_or_lid",
            "close_object": "move_panel_or_lid_closed",
            "lock_object": "turn_matching_physical_key",
            "unlock_object": "turn_matching_physical_key",
            "enter_space": "move_body_through_portal",
            "exit_space": "move_body_through_portal",
            "move_location": "move_body_between_adjacent_locations",
            "set_body_block": "place_body_across_access_path",
            "clear_body_block": "move_body_off_access_path",
            "remain": "remain_at_current_position",
        }.get(operation, "attempt_local_physical_operation")
        expected = {
            "emit_signal": "physical-signal-present",
            "pick_up_object": "object-carried-by-actor",
            "place_object": "object-left-at-destination",
            "open_object": "object-open-state-visible",
            "close_object": "object-closed-state-visible",
            "lock_object": "object-lock-state-visible",
            "unlock_object": "object-lock-state-visible",
            "enter_space": "actor-body-inside-space",
            "exit_space": "actor-body-outside-space",
            "move_location": "actor-body-at-adjacent-location",
            "set_body_block": "actor-body-across-access-path",
            "clear_body_block": "access-path-cleared-of-body",
            "remain": "actor-remained-at-position",
        }.get(operation, "operation-result-visible")
        return _candidate(
            signature=signature,
            primitive=primitive,
            operation_intent=f"attempt-{operation.replace('_', '-')}",
            local_change=f"local-{operation.replace('_', '-')}",
            expected_observable=expected,
            target_actor_id=str(spec.get("target_actor_id") or actor_id),
        )

    def _decision_options(
        self,
        actor_id: str,
        cue: Mapping[str, Any],
        memory: Mapping[str, Any] | None,
        interpretation: Mapping[str, Any],
    ) -> tuple[
        list[dict[str, Any]],
        dict[str, dict[str, Any]],
        dict[str, list[str]],
    ]:
        candidates: list[dict[str, Any]] = []
        specs: dict[str, dict[str, Any]] = {}
        modes: dict[str, list[str]] = {}

        def add(mode: str, spec: Mapping[str, Any]) -> None:
            candidate = self._candidate_for_spec(actor_id, cue, mode, spec)
            signature = candidate["signature"]
            if signature in specs:
                _require(
                    specs[signature] == dict(spec),
                    "physical candidate signature collision",
                )
                if mode not in modes[signature]:
                    modes[signature].append(mode)
                return
            candidates.append(candidate)
            specs[signature] = deepcopy(dict(spec))
            modes[signature] = [mode]

        add("ignore", {"operation": "remain"})
        add(
            "ask",
            {
                "operation": "emit_signal",
                "operation_domain": "inquiry",
                "physical_form": "two-soft-knocks-and-rising-voice",
                "target_actor_id": None,
                "trace_tokens": (
                    [
                        "gesture|two-soft-knocks",
                        "spoken|may-I-cross-this-threshold",
                    ]
                    if cue["kind"] == "space_entry"
                    else ["gesture|open-palm", f"pointing|{cue['target_id']}"]
                ),
            },
        )
        current_signal = interpretation.get("interpreted_signal")
        opposition_tokens: list[str] = []
        opposition_target: str | None = (
            str(cue["target_actor_id"])
            if isinstance(cue.get("target_actor_id"), str)
            else None
        )
        opposition_form = "head-shake-and-two-short-strokes"
        if isinstance(current_signal, Mapping):
            source_event_id = current_signal.get("source_event_id")
            if isinstance(source_event_id, str):
                opposition_tokens.append(f"response-to|{source_event_id}")
            opposition_target = current_signal.get("perceived_source_actor_id")
            if memory is not None:
                observed_form = str(current_signal.get("physical_form", ""))
                expected_form = str(
                    memory["fragment"]["operation_template"].get("physical_form", "")
                )
                opposition_tokens.extend(
                    [
                        f"observed-form|{observed_form}",
                        f"expected-form|{expected_form}",
                    ]
                )
                opposition_form = "head-shake-and-contrasting-short-strokes"
        add(
            "oppose",
            {
                "operation": "emit_signal",
                "operation_domain": (
                    "concrete_response"
                    if cue["kind"] == "signal_response"
                    else "public_opposition"
                ),
                "physical_form": opposition_form,
                "target_actor_id": opposition_target,
                "trace_tokens": opposition_tokens,
            },
        )
        direct = self._direct_physical_spec(actor_id, cue)
        if direct is not None:
            add("express" if cue["kind"] == "expression" else "direct", direct)
            if cue["kind"] == "space_entry":
                add("violate", direct)
        if memory is not None:
            follow = self._resolve_practice_operation(actor_id, cue, memory["fragment"]["operation_template"])
            add("follow", follow)
            modified = deepcopy(follow)
            if modified["operation"] == "emit_signal":
                modified["physical_form"] = f"altered-{modified['physical_form']}"
            elif direct is not None:
                modified = deepcopy(direct)
            add("modify", modified)
        if cue["kind"] == "signal_response":
            portal_id = self.state["spaces"][cue["target_id"]]["portal_object_id"]
            add("oppose", {"operation": "set_body_block", "target_id": portal_id})
            source_event_id = (
                current_signal.get("source_event_id")
                if isinstance(current_signal, Mapping)
                else None
            )
            source_actor_id = (
                current_signal.get("perceived_source_actor_id")
                if isinstance(current_signal, Mapping)
                else None
            )
            if self.state["body_blocks"].get(portal_id) == actor_id:
                add("accommodate", {"operation": "clear_body_block", "target_id": portal_id})
            add(
                "accommodate",
                {
                    "operation": "emit_signal",
                    "operation_domain": "entry_response",
                    "physical_form": "open-palm-and-side-step",
                    "target_actor_id": source_actor_id,
                    "trace_tokens": (
                        []
                        if not isinstance(source_event_id, str)
                        else [f"response-to|{source_event_id}"]
                    ),
                },
            )
        if cue["kind"] == "object_response":
            add("oppose", {"operation": "set_body_block", "target_id": cue["target_id"]})
        if cue["kind"] == "space_entry":
            add("comply", {"operation": "remain"})
        return candidates, specs, modes

    def _prepared_mode(
        self,
        actor_id: str,
        cue: Mapping[str, Any],
        memory: Mapping[str, Any] | None,
        interpretation: Mapping[str, Any],
    ) -> tuple[
        str,
        dict[str, Any] | None,
        dict[str, Any] | None,
        dict[str, Any],
    ]:
        private = self.state["private"][actor_id]
        profile = private["decision_profile"]
        key = self._cue_key(cue)
        stance = private["stances"].get(key)
        expectation = private["response_expectations"].get(f"space:{cue['target_id']}")
        if expectation is None:
            expectation = private["response_expectations"].get(f"object:{cue['target_id']}")
        reading = str(interpretation.get("social_reading", "no-current-signal"))
        basis: dict[str, Any] = {
            "social_reading": reading,
            "profile_factors": deepcopy(profile),
            "memory_event_id": None if memory is None else memory["event_id"],
            "stance_event_id": None if stance is None else stance["event_id"],
            "expectation_event_id": (
                None if expectation is None else expectation["event_id"]
            ),
        }
        mode = "direct"
        if cue["kind"] == "expression":
            mode = "express"
        elif cue["kind"] in {
            "object_return",
            "container_access",
            "object_lock",
            "object_unlock",
            "body_block",
            "body_unblock",
            "space_exit",
            "travel",
        }:
            mode = "direct"
        elif cue["kind"] == "object_response":
            mode = (
                "oppose"
                if profile["response_assertiveness_u64"] >= 6
                else "direct"
            )
        elif cue["kind"] == "signal_response":
            current_signal = interpretation.get("interpreted_signal")
            expected_form = (
                None
                if memory is None
                else memory["fragment"]["operation_template"].get("physical_form")
            )
            observed_form = (
                None
                if not isinstance(current_signal, Mapping)
                else current_signal.get("physical_form")
            )
            is_visible_copy_conflict = (
                memory is not None
                and isinstance(observed_form, str)
                and isinstance(expected_form, str)
                and observed_form != expected_form
            )
            portal_id = self.state["spaces"][cue["target_id"]]["portal_object_id"]
            if (
                self.state["body_blocks"].get(portal_id) == actor_id
                and reading == "threshold-crossing-query"
            ):
                mode = "accommodate"
            elif (
                is_visible_copy_conflict
                and profile["response_assertiveness_u64"] >= 6
            ):
                mode = "oppose"
            elif (
                profile["response_assertiveness_u64"] >= 7
                and profile["ambiguity_tolerance_u64"] >= 7
            ):
                mode = "oppose"
            else:
                mode = "accommodate"
            basis["visible_copy_conflict"] = is_visible_copy_conflict
        elif cue["kind"] == "space_entry":
            if reading == "entry-encouraging-gesture":
                mode = "direct"
            elif reading == "entry-discouraging-gesture":
                mode = (
                    "comply"
                    if profile["threshold_caution_u64"] >= 5
                    else "violate"
                )
            elif stance is not None and stance["stance"] == "oppose":
                mode = "oppose"
            elif expectation is not None:
                response = expectation["expected_response"]
                costly = response.get("physical_response") in {
                    "body_block",
                    "locked_portal",
                    "refused_cooperation",
                }
                mode = (
                    "follow"
                    if (
                        costly
                        and expectation.get("certainty_u64", 0) >= 5
                        and profile["effort_sensitivity_u64"] >= 5
                        and memory is not None
                    )
                    else "violate"
                )
                basis["costly_expected_response"] = costly
            elif memory is not None:
                mode = (
                    "oppose"
                    if (
                        profile["response_assertiveness_u64"] >= 7
                        and profile["ambiguity_tolerance_u64"] >= 7
                    )
                    else "follow"
                )
            else:
                mode = (
                    "ask"
                    if profile["threshold_caution_u64"] >= 7
                    else "direct"
                )
        if stance is not None and stance["stance"] == "oppose":
            mode = "oppose"
        if mode in {"follow", "modify"} and memory is None:
            mode = "ask"
        basis["prepared_mode"] = mode
        return mode, stance, expectation, basis

    # @section:civilization_decision_pipeline - 文明层观察、准备、选择、尝试与结算
    def decide(self, actor_id: str, cue: Mapping[str, Any]) -> dict[str, Any]:
        """Run observation → private preparation → candidates → physical settlement."""

        _require(actor_id in self.state["actors"], "decision actor is unknown")
        private = self.state["private"][actor_id]
        profile = deepcopy(private["decision_profile"])
        profile_event_id = private["decision_profile_event_id"]
        _require(
            isinstance(profile_event_id, str) and bool(profile),
            "decision requires an event-citable actor profile",
        )
        # @section:cue_observation_and_interpretation - 获取当前线索证据并形成私有解释
        evidence, projection = self._cue_evidence(actor_id, cue)
        time_event = self._advance_time()
        _, observation = self._observation(
            actor_id,
            time_event,
            evidence,
            projection,
            perception_mode="current_physical_situation",
        )
        social_reading, reading_basis_tokens = _signal_reading(
            projection.get("current_signal")
        )
        interpretation_payload = {
            "observation_event_id": observation["event_id"],
            "interpreted_cue": deepcopy(projection["cue"]),
            "interpreted_signal": projection.get("current_signal"),
            "social_reading": social_reading,
            "reading_basis_tokens": reading_basis_tokens,
            "profile_event_id": profile_event_id,
            "profile_factors": {
                "ambiguity_tolerance_u64": profile[
                    "ambiguity_tolerance_u64"
                ],
            },
            "uncertainty_u64": (
                min(8, 9 - profile["ambiguity_tolerance_u64"])
                if projection.get("current_signal") is not None
                else 1
            ),
        }
        interpretation = self.engine._commit(
            tick=time_event["tick"],
            phase="interpret",
            kind="interpretation_formed",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[observation["event_id"], profile_event_id],
            payload=interpretation_payload,
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        # @section:mode_and_preparation - 结合画像、记忆、立场与预期形成准备模式
        memory = self._active_practice_for_cue(actor_id, cue)
        mode, stance, expectation, decision_basis = self._prepared_mode(
            actor_id, cue, memory, interpretation_payload
        )
        preparation_parents = [
            observation["event_id"],
            interpretation["event_id"],
            profile_event_id,
        ]
        if memory is not None:
            preparation_parents.append(memory["event_id"])
        if stance is not None:
            preparation_parents.append(stance["event_id"])
        if expectation is not None:
            preparation_parents.append(expectation["event_id"])
        prepared = self.engine._commit(
            tick=time_event["tick"],
            phase="believe",
            kind="action_prepared",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=preparation_parents,
            payload={
                "actor_id": actor_id,
                "target": {"kind": cue["kind"], "id": cue["target_id"]},
                "operation": {"prepared_mode": mode},
                "knowledge_event_ids": list(observation["payload"]["observed_event_ids"]),
                "profile_event_id": profile_event_id,
                "decision_basis": deepcopy(decision_basis),
                "decision_basis_sha256": sha256_json(decision_basis),
                "expectation_event_id": None if expectation is None else expectation["event_id"],
                "stance_event_id": None if stance is None else stance["event_id"],
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        # @section:ordinary_candidate_generation - 生成普通候选及其物理承诺
        candidates, specs, candidate_modes = self._decision_options(
            actor_id, cue, memory, interpretation_payload
        )
        _require(bool(candidates), "civilization decision has no ordinary candidates")
        candidate_physical_commitments = {
            candidate["signature"]: {
                **self.engine._bind_physical_commitment(
                    actor_id, time_event["tick"], specs[candidate["signature"]]
                ),
                "decision_target": deepcopy(prepared["payload"]["target"]),
            }
            for candidate in candidates
        }
        candidate_body_effect_commitments = {
            candidate["signature"]: [] for candidate in candidates
        }
        memory_candidate_contributions = (
            {}
            if memory is None
            else {
                memory["event_id"]: sorted(
                    signature
                    for signature, supported_modes in candidate_modes.items()
                    if set(supported_modes) & {"follow", "modify"}
                )
            }
        )
        decision_id = f"civilization-decision:{actor_id}:{time_event['tick']}"
        activated = [] if memory is None else [memory["event_id"]]
        candidate_parents = [prepared["event_id"], profile_event_id, *activated]
        candidate_event = self.engine._commit(
            tick=time_event["tick"],
            phase="candidate",
            kind="candidates_generated",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=candidate_parents,
            payload={
                "decision_id": decision_id,
                "candidates": candidates,
                "candidate_projection_sha256": sha256_json(candidates),
                "unselected_alternatives_preserved": True,
                "private_store_revision_u64": len(self.engine._private_event_hashes.get(actor_id, ())),
                "private_store_head_commitment_sha256": sha256_json(self.engine._private_event_hashes.get(actor_id, ())),
                "decision_context_sha256": sha256_json({"cue": dict(cue), "prepared_mode": mode}),
                "m_status": "NOT_REQUESTED",
                "m_evidence_eligible": False,
                "activated_memory_event_ids": activated,
                "candidate_physical_commitments": candidate_physical_commitments,
                "candidate_body_effect_commitments": candidate_body_effect_commitments,
                "memory_candidate_contributions": memory_candidate_contributions,
                "profile_event_id": profile_event_id,
                "profile_candidate_contributions": {
                    profile_event_id: {
                        "candidate_modes": deepcopy(candidate_modes),
                        "decision_basis_sha256": sha256_json(decision_basis),
                    }
                },
                "decision_target": deepcopy(prepared["payload"]["target"]),
                "m_private_sidecar_sha256": sha256_json({}),
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        # @section:profile_weighted_selection - 按准备模式与稳定画像权重选择候选
        preferred = [
            item
            for item in candidates
            if mode in candidate_modes[item["signature"]]
        ]
        if mode == "oppose" and decision_basis.get("visible_copy_conflict", False):
            preferred = [
                item
                for item in preferred
                if specs[item["signature"]]["operation"] == "emit_signal"
            ]
        if not preferred:
            preferred = [
                item
                for item in candidates
                if "ask" in candidate_modes[item["signature"]]
            ] or candidates
        selected = min(
            preferred,
            key=lambda item: (
                0
                if mode == "accommodate"
                and cue["kind"] == "signal_response"
                and specs[item["signature"]]["operation"] == "clear_body_block"
                else (
                    0
                if mode == "oppose"
                and cue["kind"] in {"signal_response", "object_response"}
                and not decision_basis.get("visible_copy_conflict", False)
                and specs[item["signature"]]["operation"] == "set_body_block"
                else 1
                ),
                keyed_u64(
                    self.engine.config["seed"],
                    "civilization-choice-v2",
                    profile["choice_seed_u64"],
                    time_event["tick"],
                    item["signature"],
                ),
                item["signature"],
            ),
        )
        selected_mode = (
            mode
            if mode in candidate_modes[selected["signature"]]
            else candidate_modes[selected["signature"]][0]
        )
        choice_key = keyed_u64(
            self.engine.config["seed"],
            "civilization-choice-v2",
            profile["choice_seed_u64"],
            time_event["tick"],
            selected["signature"],
        )
        selection = self.engine._commit(
            tick=time_event["tick"],
            phase="select",
            kind="candidate_selected",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[candidate_event["event_id"]],
            payload={
                "decision_id": decision_id,
                "candidate": deepcopy(selected),
                "physical_commitment": deepcopy(candidate_physical_commitments[selected["signature"]]),
                "body_effect_commitments": deepcopy(
                    candidate_body_effect_commitments[selected["signature"]]
                ),
                "unselected_signatures": [item["signature"] for item in candidates if item != selected],
                "choice_key_hex": f"{choice_key:016x}",
                "profile_event_id": profile_event_id,
                "selected_mode": selected_mode,
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        # @section:physical_attempt_and_settlement - 校验物理可行性并提交尝试与结算
        spec = candidate_physical_commitments[selected["signature"]]
        feasible, reason = self._operation_is_feasible(actor_id, spec)
        attempt = self.engine._commit(
            tick=time_event["tick"],
            phase="attempt",
            kind="action_attempted",
            actor_id=actor_id,
            scope="world",
            parents=[selection["event_id"]],
            payload={
                "decision_id": decision_id,
                "operation": spec["operation"],
                "target_actor_id": spec.get("target_actor_id", actor_id),
                "affordance_snapshot_sha256": sha256_json(spec),
                "feasible_at_attempt": feasible,
                "physical_commitment": deepcopy(spec),
                "body_effect_commitments": deepcopy(
                    candidate_body_effect_commitments[selected["signature"]]
                ),
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        settlement = self.engine._commit(
            tick=time_event["tick"],
            phase="settle",
            kind="action_settled",
            actor_id=actor_id,
            scope="world",
            parents=[attempt["event_id"]],
            payload={
                "decision_id": decision_id,
                "operation": spec["operation"],
                "status": "COMPLETED" if feasible else "REJECTED",
                "reason": reason,
                "physical_commitment": deepcopy(spec),
                "body_effect_commitments": deepcopy(
                    candidate_body_effect_commitments[selected["signature"]]
                ),
            },
            location_id=self.state["actors"][actor_id]["location_id"],
        )
        # @section:settled_fact_publication - 仅为完成的行动发布公开事实
        fact = None
        if feasible:
            fact = self._apply_operation(actor_id, time_event["tick"], settlement["event_id"], spec)
        return {
            "tick": time_event["tick"],
            "observation_event_id": observation["event_id"],
            "interpretation_event_id": interpretation["event_id"],
            "preparation_event_id": prepared["event_id"],
            "candidate_event_id": candidate_event["event_id"],
            "selection_event_id": selection["event_id"],
            "attempt_event_id": attempt["event_id"],
            "settlement_event_id": settlement["event_id"],
            "fact_event_id": None if fact is None else fact["event_id"],
            "selected_mode": selected_mode,
            "selected_signature": selected["signature"],
            "status": settlement["payload"]["status"],
            "reason": reason,
            "profile_event_id": profile_event_id,
            "social_reading": social_reading,
        }

    # @section:physical_feasibility_and_fact_publication - 文明行动的物理校验与公开事实发布
    def _key_is_carried(self, actor_id: str, key_object_id: str | None) -> bool:
        if key_object_id is None:
            return False
        key = self.state["objects"].get(key_object_id)
        return (
            key is not None
            and _carrier_for_location(self.state, key["location"]) == actor_id
            and object_accessible(self.state, actor_id, key_object_id)[0]
        )

    def _portal_accessible(self, actor_id: str, object_id: str) -> bool:
        actor = self.state["actors"][actor_id]
        portal = self.state["objects"][object_id]
        context = _object_context(self.state, object_id)
        if context["location_id"] != actor["location_id"]:
            return False
        attached_spaces = [
            space_id for space_id, space in self.state["spaces"].items() if space["portal_object_id"] == object_id
        ]
        if not any(
            portal["location"] == {"kind": "at_location", "id": self.state["spaces"][space_id]["parent_location_id"]}
            for space_id in attached_spaces
        ):
            return False
        return actor.get("space_id") is None or actor.get("space_id") in attached_spaces

    def _operation_is_feasible(self, actor_id: str, spec: Mapping[str, Any]) -> tuple[bool, str]:
        actor = self.state["actors"].get(actor_id)
        if actor is None or not actor["alive"]:
            return False, "actor-not-alive"
        operation = spec.get("operation")
        if operation in {"remain", "emit_signal"}:
            return True, "physical-preconditions-met"
        if operation == "pick_up_object":
            object_id = spec.get("object_id")
            item = self.state["objects"].get(object_id)
            if item is None:
                return False, "object-missing"
            if _external_motion_blocker(self.state, actor_id, _object_subtree_ids(self.state, object_id)) is not None:
                return False, "body-blocked"
            if item["object_kind"] in {"portal", "fixture"}:
                return False, "object-not-portable"
            accessible, reason = object_accessible(self.state, actor_id, object_id)
            if not accessible:
                return False, reason
            if item["location"] == {"kind": "carried_by_actor", "id": actor_id}:
                return False, "object-already-carried"
            already_on_body = _object_context(self.state, object_id)["carrier_actor_id"] == actor_id
            additional_mass = 0 if already_on_body else object_total_mass(self.state, object_id)
            if carried_mass(self.state, actor_id) + additional_mass > actor["carry_capacity_u64"]:
                return False, "body-capacity-insufficient"
            return True, "object-reachable-and-capacity-available"
        if operation == "place_object":
            object_id = spec.get("object_id")
            item = self.state["objects"].get(object_id)
            if item is None:
                return False, "object-missing"
            if _external_motion_blocker(self.state, actor_id, _object_subtree_ids(self.state, object_id)) is not None:
                return False, "body-blocked"
            if item["location"] != {"kind": "carried_by_actor", "id": actor_id}:
                return False, "object-not-held-by-actor"
            destination = spec.get("destination")
            if not isinstance(destination, Mapping) or set(destination) != {"kind", "id"}:
                return False, "destination-invalid"
            if destination["kind"] == "inside_object":
                container = self.state["objects"].get(destination["id"])
                if container is None or container["object_kind"] != "container":
                    return False, "destination-container-missing"
                accessible, reason = object_accessible(self.state, actor_id, destination["id"])
                if not accessible:
                    return False, reason
                if container["locked"]:
                    return False, "container-locked"
                if not container["open"]:
                    return False, "container-closed"
                if destination["id"] == object_id:
                    return False, "object-cannot-contain-itself"
                current_id = destination["id"]
                seen = {object_id}
                while True:
                    if current_id in seen:
                        return False, "containment-cycle-forbidden"
                    seen.add(current_id)
                    parent_location = self.state["objects"][current_id]["location"]
                    if parent_location["kind"] != "inside_object":
                        break
                    current_id = parent_location["id"]
                current_mass = sum(
                    object_total_mass(self.state, child_id)
                    for child_id, child in self.state["objects"].items()
                    if child["location"] == {"kind": "inside_object", "id": destination["id"]}
                )
                if current_mass + object_total_mass(self.state, object_id) > container["capacity_u64"]:
                    return False, "container-capacity-insufficient"
                before_carrier = _object_context(self.state, object_id)["carrier_actor_id"]
                after_carrier = _object_context(self.state, destination["id"])["carrier_actor_id"]
                if after_carrier is not None and after_carrier != before_carrier:
                    carrier = self.state["actors"][after_carrier]
                    if (
                        carried_mass(self.state, after_carrier)
                        + object_total_mass(self.state, object_id)
                        > carrier["carry_capacity_u64"]
                    ):
                        return False, "destination-carrier-body-capacity-insufficient"
            elif destination["kind"] == "inside_space":
                if actor.get("space_id") != destination["id"]:
                    return False, "destination-space-not-reachable"
            elif destination["kind"] == "at_location":
                if actor.get("space_id") is not None or actor["location_id"] != destination["id"]:
                    return False, "destination-location-not-reachable"
            else:
                return False, "destination-kind-not-placeable"
            return True, "held-object-and-destination-reachable"
        if operation in {"open_object", "close_object", "lock_object", "unlock_object"}:
            object_id = spec.get("object_id")
            item = self.state["objects"].get(object_id)
            if item is None or item["object_kind"] not in {"container", "portal"}:
                return False, "openable-object-missing"
            accessible = self._portal_accessible(actor_id, object_id) if item["object_kind"] == "portal" else object_accessible(self.state, actor_id, object_id)[0]
            if not accessible:
                return False, "openable-object-not-reachable"
            if operation == "open_object":
                if item["locked"]:
                    return False, "object-physically-locked"
                return (False, "object-already-open") if item["open"] else (True, "unlocked-object-reachable")
            if operation == "close_object":
                if any(
                    target_id in self.state["body_blocks"]
                    for target_id in _object_subtree_ids(self.state, object_id)
                ):
                    return False, "body-occupies-closure-path"
                return (True, "open-object-reachable") if item["open"] else (False, "object-already-closed")
            if not self._key_is_carried(actor_id, item["key_object_id"]):
                return False, "matching-key-not-carried"
            if operation == "lock_object":
                if item["open"]:
                    return False, "open-object-cannot-be-locked"
                if any(
                    target_id in self.state["body_blocks"]
                    for target_id in _object_subtree_ids(self.state, object_id)
                ):
                    return False, "body-occupies-lock-path"
                return (False, "object-already-locked") if item["locked"] else (True, "matching-key-and-closed-object")
            return (True, "matching-key-carried") if item["locked"] else (False, "object-already-unlocked")
        if operation in {"enter_space", "exit_space"}:
            space_id = spec.get("space_id")
            space = self.state["spaces"].get(space_id)
            if space is None:
                return False, "space-missing"
            portal = self.state["objects"][space["portal_object_id"]]
            if actor["location_id"] != space["parent_location_id"]:
                return False, "space-path-not-at-parent-location"
            if portal["locked"]:
                return False, "portal-physically-locked"
            if not portal["open"]:
                return False, "portal-physically-closed"
            blocker = self.state["body_blocks"].get(portal["object_id"])
            if blocker is not None and blocker != actor_id:
                return False, "portal-body-blocked"
            if _external_motion_blocker(
                self.state, actor_id, _actor_carried_object_ids(self.state, actor_id)
            ) is not None:
                return False, "carried-object-body-blocked"
            if operation == "enter_space":
                if actor.get("space_id") is not None:
                    return False, "actor-already-inside-a-space"
                if len(self._space_occupants(space_id)) >= space["capacity_u64"]:
                    return False, "space-capacity-insufficient"
                return True, "open-unlocked-unblocked-path"
            if actor.get("space_id") != space_id:
                return False, "actor-not-inside-target-space"
            return True, "open-unlocked-unblocked-exit-path"
        if operation == "move_location":
            if actor.get("space_id") is not None:
                return False, "actor-must-exit-enclosed-space-first"
            if _external_motion_blocker(
                self.state, actor_id, _actor_carried_object_ids(self.state, actor_id)
            ) is not None:
                return False, "carried-object-body-blocked"
            if actor["stage"] != "capable":
                return False, "body-capacity-insufficient"
            if actor["location_id"] != spec.get("from_location_id"):
                return False, "move-source-changed"
            if spec.get("to_location_id") not in self.state["locations"][actor["location_id"]]["neighbors"]:
                return False, "path-not-adjacent"
            return True, "path-and-body-capacity-met"
        if operation in {"set_body_block", "clear_body_block"}:
            target_id = spec.get("target_id")
            if target_id not in self.state["objects"]:
                return False, "block-target-missing"
            target = self.state["objects"][target_id]
            reachable = self._portal_accessible(actor_id, target_id) if target["object_kind"] == "portal" else object_accessible(self.state, actor_id, target_id)[0]
            if not reachable:
                return False, "block-target-not-reachable"
            current = self.state["body_blocks"].get(target_id)
            if operation == "set_body_block":
                existing = _blocked_targets(self.state, actor_id)
                if existing and target_id not in existing:
                    return False, "body-already-blocking-another-access"
                return (False, "access-already-body-blocked") if current is not None else (True, "body-can-occupy-access-path")
            return (True, "blocking-body-can-step-away") if current == actor_id else (False, "actor-is-not-current-blocker")
        return False, "unknown-physical-operation"

    def _apply_operation(
        self,
        actor_id: str,
        tick: int,
        settlement_event_id: str,
        spec: Mapping[str, Any],
    ) -> dict[str, Any] | None:
        actor = self.state["actors"][actor_id]
        operation = spec["operation"]
        if operation == "remain":
            return None
        if operation == "emit_signal":
            payload = {
                "signal_id": spec["signal_id"],
                "sender_actor_id": actor_id,
                "recipient_actor_id": spec.get("target_actor_id"),
                "operation_domain": spec.get("operation_domain", "physical_expression"),
                "physical_form": spec["physical_form"],
                "semantic_payload_sha256": spec["semantic_payload_sha256"],
                "trace_tokens": list(spec["trace_tokens"]),
                "source_identity_visible": spec["source_identity_visible"],
                "emitted_tick": spec["emitted_tick"],
                "expires_tick": spec["expires_tick"],
                "location_id": spec["origin_location_id"],
                "space_id": spec["origin_space_id"],
            }
            return self.engine._commit(
                tick=tick,
                phase="fact",
                kind="signal_emitted",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload=payload,
                location_id=actor["location_id"],
            )
        if operation in {"pick_up_object", "place_object"}:
            object_id = spec["object_id"]
            item = self.state["objects"][object_id]
            before_location = deepcopy(item["location"])
            before_holder = _object_context(self.state, object_id)["carrier_actor_id"]
            before_custodian = item["custodian_actor_id"]
            after_location = (
                {"kind": "carried_by_actor", "id": actor_id}
                if operation == "pick_up_object"
                else deepcopy(dict(spec["destination"]))
            )
            after_holder = _carrier_for_location(self.state, after_location)
            after_custodian = after_holder if after_holder is not None else actor_id
            return self.engine._commit(
                tick=tick,
                phase="fact",
                kind="object_relocated",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload={
                    "object_id": object_id,
                    "before_location": before_location,
                    "after_location": after_location,
                    "before_holder_actor_id": before_holder,
                    "after_holder_actor_id": after_holder,
                    "before_custodian_actor_id": before_custodian,
                    "after_custodian_actor_id": after_custodian,
                    "operation_domain": "physical_object_relocation",
                    "space_id": actor.get("space_id"),
                    "released_body_block_target_ids": _body_blocks_released_by_object_motion(
                        self.state, object_id
                    ),
                },
                location_id=actor["location_id"],
            )
        if operation in {"open_object", "close_object", "lock_object", "unlock_object"}:
            object_id = spec["object_id"]
            item = self.state["objects"][object_id]
            field = "open" if operation in {"open_object", "close_object"} else "locked"
            after = operation in {"open_object", "lock_object"}
            return self.engine._commit(
                tick=tick,
                phase="fact",
                kind="object_state_changed",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload={
                    "object_id": object_id,
                    "field": field,
                    "before": item[field],
                    "after": after,
                    "operation_domain": "physical_open_lock_change",
                    "space_id": actor.get("space_id"),
                },
                location_id=actor["location_id"],
            )
        if operation in {"enter_space", "exit_space"}:
            space_id = spec["space_id"]
            before_space = actor.get("space_id")
            after_space = space_id if operation == "enter_space" else None
            return self.engine._commit(
                tick=tick,
                phase="fact",
                kind="actor_space_changed",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload={
                    "actor_id": actor_id,
                    "from_space_id": before_space,
                    "to_space_id": after_space,
                    "via_portal_object_id": self.state["spaces"][space_id]["portal_object_id"],
                    "operation_domain": "body_movement_through_portal",
                    "released_body_block_target_ids": body_blocks_released_by_actor_motion(
                        self.state, actor_id
                    ),
                },
                location_id=actor["location_id"],
            )
        if operation == "move_location":
            return self.engine._commit(
                tick=tick,
                phase="fact",
                kind="actor_moved",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload={
                    "actor_id": actor_id,
                    "from_location_id": spec["from_location_id"],
                    "to_location_id": spec["to_location_id"],
                    "operation_domain": "body_movement",
                    "released_body_block_target_ids": body_blocks_released_by_actor_motion(
                        self.state, actor_id
                    ),
                },
                location_id=spec["to_location_id"],
            )
        if operation in {"set_body_block", "clear_body_block"}:
            target_id = spec["target_id"]
            before = self.state["body_blocks"].get(target_id)
            after = actor_id if operation == "set_body_block" else None
            return self.engine._commit(
                tick=tick,
                phase="fact",
                kind="body_block_changed",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload={
                    "target_id": target_id,
                    "before_blocker_actor_id": before,
                    "after_blocker_actor_id": after,
                    "operation_domain": "body_occupies_access_path",
                    "space_id": actor.get("space_id"),
                },
                location_id=actor["location_id"],
            )
        raise ContractViolation(f"unsupported completed civilization operation: {operation}")


__all__ = [
    "CivilizationRuntime",
    "actor_motion_has_external_body_block",
    "body_blocks_released_by_actor_motion",
    "build_civilization_initial_payload",
    "carried_mass",
    "default_civilization_section",
    "deterministic_actor_profile",
    "object_accessible",
    "resolve_object_context",
    "observable_world_payload",
    "object_total_mass",
    "visible_object_projection",
    "visible_object_obstruction",
    "visible_signal_projection",
    "validate_civilization_config",
]
