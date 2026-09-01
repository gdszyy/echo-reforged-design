"""Pure public/self/audit evidence projection for the Packet 2 foundation.

The adapter consumes an authorization grant issued by an outer boundary.  It
does not authenticate users, issue grants, expose an HTTP route, or write to
the journal/reducer.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from typing import Any

from .canonical import sha256_json
from .errors import ContractViolation
from .journal import EventJournal
from .model import RESIDENT_ACTION_CONFIG_SCHEMA_VERSION, validate_config
from .resident_action import (
    READ_ONLY_INFERENCE,
    RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_ACTION_EVENT_SCHEMA_VERSION,
    RESIDENT_ACTION_PROJECTION_SCHEMA_VERSION,
)
from .resident_agency import (
    RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
    RESIDENT_AGENCY_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_AGENCY_EVENT_SCHEMA_VERSION,
    RESIDENT_AGENCY_PROJECTION_SCHEMA_VERSION,
)
from .resident_body import (
    RESIDENT_BODY_CONFIG_SCHEMA_VERSION,
    RESIDENT_BODY_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_BODY_EVENT_SCHEMA_VERSION,
    RESIDENT_BODY_PROJECTION_SCHEMA_VERSION,
)
from .resident_ecology import (
    RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
    RESIDENT_ECOLOGY_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION,
    RESIDENT_ECOLOGY_PROJECTION_SCHEMA_VERSION,
)
from .state import StateReducer


RESIDENT_ACTION_VIEW_REQUEST_SCHEMA_VERSION = (
    "mcsk-resident-action-view-request-v1"
)
RESIDENT_ACTION_AUTHORIZATION_SCHEMA_VERSION = (
    "mcsk-resident-action-authorization-v1"
)

_REQUEST_FIELDS = frozenset(
    {"schema_version", "view", "actor_scope", "authorization", "source"}
)
_AUTHORIZATION_FIELDS = frozenset(
    {"schema_version", "authorization_id", "view", "actor_scope"}
)
_SOURCE_FIELDS = frozenset(
    {"head_sequence", "head_event_id", "head_event_hash", "state_hash"}
)
_INFERENCE_FIELDS = frozenset(
    {
        "inference_id",
        "inference_kind",
        "owner_actor_id",
        "visibility",
        "source_event_ids",
        "statement",
    }
)
_VIEWS = frozenset({"public", "self", "audit"})
_INFERENCE_VISIBILITIES = frozenset({"public", "self", "audit"})


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _identifier(value: Any, label: str) -> str:
    _require(
        isinstance(value, str) and bool(value) and value == value.strip(),
        f"{label} must be a non-empty canonical string",
    )
    return value


def _validate_request(
    request: Any, *, actor_ids: frozenset[str]
) -> tuple[str, str, Mapping[str, Any]]:
    _require(
        isinstance(request, Mapping) and frozenset(request) == _REQUEST_FIELDS,
        f"view request fields must be exact: {sorted(_REQUEST_FIELDS)}",
    )
    _require(
        request["schema_version"] == RESIDENT_ACTION_VIEW_REQUEST_SCHEMA_VERSION,
        "view request schema version is unsupported",
    )
    view = request["view"]
    _require(view in _VIEWS, "resident-action view is unknown")
    actor_scope = _identifier(request["actor_scope"], "actor_scope")
    if view == "public":
        _require(actor_scope == "public", "public view requires public actor scope")
    elif view == "self":
        _require(actor_scope in actor_ids, "self actor scope is unknown")
    else:
        _require(actor_scope == "all", "audit view requires all actor scope")

    authorization = request["authorization"]
    _require(
        isinstance(authorization, Mapping)
        and frozenset(authorization) == _AUTHORIZATION_FIELDS,
        f"authorization fields must be exact: {sorted(_AUTHORIZATION_FIELDS)}",
    )
    _require(
        authorization["schema_version"]
        == RESIDENT_ACTION_AUTHORIZATION_SCHEMA_VERSION,
        "authorization schema version is unsupported",
    )
    _identifier(authorization["authorization_id"], "authorization_id")
    _require(
        authorization["view"] == view
        and authorization["actor_scope"] == actor_scope,
        "authorization does not match the requested view and actor scope",
    )

    source = request["source"]
    _require(
        isinstance(source, Mapping) and frozenset(source) == _SOURCE_FIELDS,
        f"projection source fields must be exact: {sorted(_SOURCE_FIELDS)}",
    )
    return view, actor_scope, source


def _validate_source(
    source: Mapping[str, Any],
    *,
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
) -> None:
    _require(bool(events), "projection source event ledger is empty")
    head = events[-1]
    _require(
        isinstance(source["head_sequence"], int)
        and not isinstance(source["head_sequence"], bool)
        and source["head_sequence"] == head["sequence"],
        "projection source head sequence does not match",
    )
    _require(
        source["head_event_id"] == head["event_id"],
        "projection source head event ID does not match",
    )
    _require(
        source["head_event_hash"] == head["event_hash"],
        "projection source head event hash does not match",
    )
    _require(
        source["state_hash"] == sha256_json(state),
        "projection source state hash does not match",
    )


def _event_record(event: Mapping[str, Any], *, include_payload: bool) -> dict[str, Any]:
    return {
        "event_id": event["event_id"],
        "sequence": event["sequence"],
        "tick": event["tick"],
        "kind": event["kind"],
        "scope": event["scope"],
        "owner_actor_id": event["owner_actor_id"],
        "evidence_type": event["evidence_type"],
        "semantic_partition": event["evidence_type"],
        "source_event_ids": list(event["parent_event_ids"]),
        "payload_sha256": sha256_json(event["payload"]),
        "payload": deepcopy(event["payload"]) if include_payload else None,
    }


def _validate_inference(
    raw: Any,
    *,
    event_index: Mapping[str, Mapping[str, Any]],
    actor_ids: frozenset[str],
) -> dict[str, Any]:
    _require(
        isinstance(raw, Mapping) and frozenset(raw) == _INFERENCE_FIELDS,
        f"inference fields must be exact: {sorted(_INFERENCE_FIELDS)}",
    )
    inference = deepcopy(dict(raw))
    _identifier(inference["inference_id"], "inference_id")
    _identifier(inference["inference_kind"], "inference_kind")
    visibility = inference["visibility"]
    _require(
        visibility in _INFERENCE_VISIBILITIES,
        "inference visibility is unknown",
    )
    owner = inference["owner_actor_id"]
    if visibility == "public":
        _require(owner is None, "public inference cannot declare a private owner")
    elif visibility == "self":
        _require(owner in actor_ids, "self inference owner is unknown")
    else:
        _require(owner is None or owner in actor_ids, "audit inference owner is unknown")
    sources = inference["source_event_ids"]
    _require(
        isinstance(sources, list)
        and bool(sources)
        and all(isinstance(item, str) and item for item in sources)
        and len(sources) == len(set(sources)),
        "inference source_event_ids must be a unique non-empty list",
    )
    source_events: list[Mapping[str, Any]] = []
    for source_id in sources:
        source = event_index.get(source_id)
        _require(source is not None, f"inference source is unknown: {source_id}")
        source_events.append(source)
    if visibility == "public":
        _require(
            all(source["scope"] == "world" for source in source_events),
            "public inference cannot consume private or audit sources",
        )
    if visibility == "self":
        _require(
            all(
                source["scope"] == "world"
                or (
                    source["scope"] == "private"
                    and source["owner_actor_id"] == owner
                )
                for source in source_events
            ),
            "self inference cannot consume another actor or audit source",
        )
    _require(isinstance(inference["statement"], Mapping), "inference statement must be an object")
    return {
        **inference,
        "semantic_partition": READ_ONLY_INFERENCE,
    }


def project_resident_action_evidence(
    *,
    config: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
    request: Mapping[str, Any],
    inferences: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Return a source-bound evidence view without mutating authoritative state."""

    validate_config(config)
    config_schema = config.get("schema_version")
    if config_schema == RESIDENT_ACTION_CONFIG_SCHEMA_VERSION:
        expected_state_schema = RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION
        event_schema = RESIDENT_ACTION_EVENT_SCHEMA_VERSION
        projection_schema = RESIDENT_ACTION_PROJECTION_SCHEMA_VERSION
        body_enabled = False
        ecology_enabled = False
        agency_enabled = False
    elif config_schema == RESIDENT_BODY_CONFIG_SCHEMA_VERSION:
        expected_state_schema = RESIDENT_BODY_ECOSYSTEM_STATE_SCHEMA_VERSION
        event_schema = RESIDENT_BODY_EVENT_SCHEMA_VERSION
        projection_schema = RESIDENT_BODY_PROJECTION_SCHEMA_VERSION
        body_enabled = True
        ecology_enabled = False
        agency_enabled = False
    elif config_schema == RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION:
        expected_state_schema = RESIDENT_ECOLOGY_ECOSYSTEM_STATE_SCHEMA_VERSION
        event_schema = RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION
        projection_schema = RESIDENT_ECOLOGY_PROJECTION_SCHEMA_VERSION
        body_enabled = True
        ecology_enabled = True
        agency_enabled = False
    elif config_schema == RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION:
        expected_state_schema = RESIDENT_AGENCY_ECOSYSTEM_STATE_SCHEMA_VERSION
        event_schema = RESIDENT_AGENCY_EVENT_SCHEMA_VERSION
        projection_schema = RESIDENT_AGENCY_PROJECTION_SCHEMA_VERSION
        body_enabled = True
        ecology_enabled = True
        agency_enabled = True
    else:
        raise ContractViolation(
            "resident-action evidence requires config-v4, config-v5, config-v6, or config-v7"
        )
    _require(
        state.get("schema_version") == expected_state_schema,
        "resident-action evidence state schema does not match its config",
    )
    _require(
        state.get("config_hash") == sha256_json(config),
        "resident-action state does not match its config",
    )
    actor_ids = frozenset(state.get("actors", {}))
    view, actor_scope, source = _validate_request(request, actor_ids=actor_ids)
    _validate_source(source, events=events, state=state)

    journal = EventJournal.replay(
        events,
        cycle_ticks=config["cycle_ticks"],
        event_schema_version=event_schema,
    )
    replayed = StateReducer.replay(journal.export())
    _require(
        replayed.snapshot_hash() == sha256_json(state),
        "resident-action projection state differs from event replay",
    )

    records: list[dict[str, Any]] = []
    for event in events:
        if view == "public":
            if event["scope"] != "world":
                continue
            include_payload = False
        elif view == "self":
            if event["scope"] == "audit":
                continue
            if (
                event["scope"] == "private"
                and event["owner_actor_id"] != actor_scope
            ):
                continue
            include_payload = event["scope"] == "private"
            if body_enabled and event["kind"] == "resident_body_state_changed":
                include_payload = event["payload"].get("actor_id") == actor_scope
            if body_enabled and event["kind"] == "resident_body_exposure_recorded":
                include_payload = (
                    event["payload"].get("subject_actor_id") == actor_scope
                )
            if ecology_enabled and event["kind"] == "resident_ecology_exposure_recorded":
                include_payload = (
                    event["payload"].get("subject_actor_id") == actor_scope
                )
        else:
            include_payload = True
        records.append(_event_record(event, include_payload=include_payload))

    _require(
        isinstance(inferences, Sequence)
        and not isinstance(inferences, (str, bytes, bytearray)),
        "inferences must be an explicit sequence",
    )
    event_index = {event["event_id"]: event for event in events}
    validated_inferences = [
        _validate_inference(
            inference,
            event_index=event_index,
            actor_ids=actor_ids,
        )
        for inference in inferences
    ]
    visible_inferences = [
        inference
        for inference in validated_inferences
        if view == "audit"
        or inference["visibility"] == "public"
        or (
            view == "self"
            and inference["visibility"] == "self"
            and inference["owner_actor_id"] == actor_scope
        )
    ]
    result = {
        "schema_version": projection_schema,
        "view": view,
        "actor_scope": actor_scope,
        "authorization_id": request["authorization"]["authorization_id"],
        "source": deepcopy(dict(source)),
        "state_hash": source["state_hash"],
        "records": records,
        "inferences": visible_inferences,
    }
    if body_enabled:
        if view == "public":
            result["body_state"] = None
        elif view == "self":
            result["body_state"] = deepcopy(
                state["resident_body"]["actors"][actor_scope]
            )
        else:
            result["body_state"] = deepcopy(
                state["resident_body"]["actors"]
            )
    if ecology_enabled:
        if view == "public":
            result["ecology_state"] = None
        elif view == "self":
            actor = state["actors"][actor_scope]
            location_id = actor["location_id"]
            location = state["resident_ecology"]["selected_pack"]["values"][
                "locations"
            ][location_id]
            result["ecology_state"] = {
                "schema_version": "mcsk-resident-ecology-self-view-v1",
                "current_location_id": location_id,
                "transit_zone": location["transit_zone"],
                "inventory_account_id": actor["account_id"],
                "inventory_balances": deepcopy(
                    state["accounts"][actor["account_id"]]["balances"]
                ),
                "pack_ref": deepcopy(state["resident_ecology"]["pack_ref"]),
            }
        else:
            result["ecology_state"] = deepcopy(state["resident_ecology"])
    if agency_enabled:
        if view == "public":
            result["agency_state"] = None
        elif view == "self":
            result["agency_state"] = deepcopy(
                state["resident_agency"]["actors"][actor_scope]
            )
        else:
            result["agency_state"] = deepcopy(
                state["resident_agency"]["actors"]
            )
    return result


__all__ = [
    "RESIDENT_ACTION_AUTHORIZATION_SCHEMA_VERSION",
    "RESIDENT_ACTION_VIEW_REQUEST_SCHEMA_VERSION",
    "project_resident_action_evidence",
]
