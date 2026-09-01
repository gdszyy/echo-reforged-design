"""Versioned, parameter-free contracts for the Packet 2 agency foundation."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
import re
from typing import Any

from .errors import ContractViolation


RESIDENT_ACTION_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v4"
RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v4"
RESIDENT_ACTION_EVENT_SCHEMA_VERSION = "mcsk-ecosystem-event-v2"
RESIDENT_ACTION_PROJECTION_SCHEMA_VERSION = "mcsk-resident-action-evidence-v1"

RESIDENT_ACTION_CONTRACT_SCHEMA_VERSION = "mcsk-resident-action-config-v1"
RESIDENT_ACTION_PARAMETER_REGISTRY_SCHEMA_VERSION = (
    "mcsk-resident-action-parameter-registry-v1"
)
RESIDENT_ACTION_STATE_SCHEMA_VERSION = "mcsk-resident-action-state-v1"
RESIDENT_ACTION_ACTOR_STATE_SCHEMA_VERSION = "mcsk-resident-action-actor-state-v1"
RESIDENT_ACTION_FOUNDATION_STATUS = "FOUNDATION_ONLY"

WORLD_SETTLED_FACT = "WORLD/SETTLED FACT"
ACTOR_PRIVATE_STATE = "ACTOR-PRIVATE STATE"
OBSERVATION_CLAIM_BELIEF = "OBSERVATION/CLAIM/BELIEF"
READ_ONLY_INFERENCE = "READ-ONLY INFERENCE"
UNKNOWN_REDACTED = "UNKNOWN/REDACTED"

PARAMETER_STATUS_UNKNOWN = "UNKNOWN"
PARAMETER_STATUS_CALIBRATION_ONLY = "CALIBRATION_ONLY"
PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT = "PROPOSED_FOR_HOLDOUT"
PARAMETER_STATUS_ACCEPTED = "ACCEPTED_FOR_NAMED_PACKET"
PARAMETER_STATUS_REJECTED = "REJECTED"
PARAMETER_STATUS_HISTORY = "HISTORY"
PARAMETER_STATUSES = frozenset(
    {
        PARAMETER_STATUS_UNKNOWN,
        PARAMETER_STATUS_CALIBRATION_ONLY,
        PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
        PARAMETER_STATUS_ACCEPTED,
        PARAMETER_STATUS_REJECTED,
        PARAMETER_STATUS_HISTORY,
    }
)

_CONTRACT_FIELDS = frozenset(
    {
        "schema_version",
        "foundation_status",
        "state_schema_version",
        "event_schema_version",
        "projection_schema_version",
        "parameter_registry",
    }
)
_REGISTRY_FIELDS = frozenset({"schema_version", "packs"})
_PACK_FIELDS = frozenset(
    {
        "pack_id",
        "pack_version",
        "packet_id",
        "owner",
        "status",
        "source",
        "content_sha256",
    }
)
_PACK_REF_FIELDS = frozenset({"pack_id", "pack_version", "packet_id"})
_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _canonical_identifier(value: Any, label: str) -> str:
    _require(
        isinstance(value, str) and bool(value) and value == value.strip(),
        f"{label} must be a non-empty canonical string",
    )
    return value


def _validate_parameter_pack(pack: Any) -> dict[str, Any]:
    _require(
        isinstance(pack, Mapping) and frozenset(pack) == _PACK_FIELDS,
        f"parameter pack fields must be exact: {sorted(_PACK_FIELDS)}",
    )
    validated = deepcopy(dict(pack))
    for field in (
        "pack_id",
        "pack_version",
        "packet_id",
        "owner",
        "source",
    ):
        _canonical_identifier(validated[field], f"parameter pack {field}")
    _require(
        validated["status"] in PARAMETER_STATUSES,
        "parameter pack status is unknown",
    )
    content_sha256 = validated["content_sha256"]
    if validated["status"] == PARAMETER_STATUS_UNKNOWN:
        _require(
            content_sha256 is None,
            "UNKNOWN parameter pack cannot claim frozen content",
        )
    else:
        _require(
            isinstance(content_sha256, str)
            and _SHA256_PATTERN.fullmatch(content_sha256) is not None,
            "non-UNKNOWN parameter pack requires a lowercase content sha256",
        )
    return validated


def build_resident_action_contract(
    *, parameter_packs: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """Build an explicit M2 contract without inventing a behavior parameter pack."""

    _require(
        isinstance(parameter_packs, Sequence)
        and not isinstance(parameter_packs, (str, bytes, bytearray)),
        "parameter_packs must be an explicit sequence",
    )
    contract = {
        "schema_version": RESIDENT_ACTION_CONTRACT_SCHEMA_VERSION,
        "foundation_status": RESIDENT_ACTION_FOUNDATION_STATUS,
        "state_schema_version": RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION,
        "event_schema_version": RESIDENT_ACTION_EVENT_SCHEMA_VERSION,
        "projection_schema_version": RESIDENT_ACTION_PROJECTION_SCHEMA_VERSION,
        "parameter_registry": {
            "schema_version": RESIDENT_ACTION_PARAMETER_REGISTRY_SCHEMA_VERSION,
            "packs": [_validate_parameter_pack(pack) for pack in parameter_packs],
        },
    }
    validate_resident_action_contract(contract)
    return contract


def validate_resident_action_contract(value: Any) -> None:
    _require(
        isinstance(value, Mapping) and frozenset(value) == _CONTRACT_FIELDS,
        f"resident_action fields must be exact: {sorted(_CONTRACT_FIELDS)}",
    )
    _require(
        value["schema_version"] == RESIDENT_ACTION_CONTRACT_SCHEMA_VERSION,
        "resident_action schema version is unsupported",
    )
    _require(
        value["foundation_status"] == RESIDENT_ACTION_FOUNDATION_STATUS,
        "resident_action must remain FOUNDATION_ONLY in Packet 2",
    )
    _require(
        value["state_schema_version"]
        == RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION,
        "resident_action state schema version is unsupported",
    )
    _require(
        value["event_schema_version"] == RESIDENT_ACTION_EVENT_SCHEMA_VERSION,
        "resident_action event schema version is unsupported",
    )
    _require(
        value["projection_schema_version"]
        == RESIDENT_ACTION_PROJECTION_SCHEMA_VERSION,
        "resident_action projection schema version is unsupported",
    )
    registry = value["parameter_registry"]
    _require(
        isinstance(registry, Mapping) and frozenset(registry) == _REGISTRY_FIELDS,
        f"parameter registry fields must be exact: {sorted(_REGISTRY_FIELDS)}",
    )
    _require(
        registry["schema_version"]
        == RESIDENT_ACTION_PARAMETER_REGISTRY_SCHEMA_VERSION,
        "parameter registry schema version is unsupported",
    )
    packs = registry["packs"]
    _require(isinstance(packs, list), "parameter registry packs must be a list")
    validated = [_validate_parameter_pack(pack) for pack in packs]
    identities = [
        (pack["pack_id"], pack["pack_version"], pack["packet_id"])
        for pack in validated
    ]
    _require(
        len(identities) == len(set(identities)),
        "parameter registry identities must be unique",
    )


def require_accepted_parameter_pack(
    contract: Mapping[str, Any], pack_ref: Mapping[str, Any]
) -> dict[str, Any]:
    """Resolve only an explicitly accepted pack; no legacy/default fallback exists."""

    validate_resident_action_contract(contract)
    _require(
        isinstance(pack_ref, Mapping) and frozenset(pack_ref) == _PACK_REF_FIELDS,
        f"parameter pack reference fields must be exact: {sorted(_PACK_REF_FIELDS)}",
    )
    identity = tuple(
        _canonical_identifier(pack_ref[field], f"parameter pack ref {field}")
        for field in ("pack_id", "pack_version", "packet_id")
    )
    matching = [
        pack
        for pack in contract["parameter_registry"]["packs"]
        if (
            pack["pack_id"],
            pack["pack_version"],
            pack["packet_id"],
        )
        == identity
    ]
    _require(len(matching) == 1, "parameter pack is not explicitly registered")
    pack = matching[0]
    _require(
        pack["status"] == PARAMETER_STATUS_ACCEPTED,
        "parameter pack is not accepted for its named packet",
    )
    return deepcopy(dict(pack))


__all__ = [
    "ACTOR_PRIVATE_STATE",
    "OBSERVATION_CLAIM_BELIEF",
    "PARAMETER_STATUSES",
    "PARAMETER_STATUS_ACCEPTED",
    "PARAMETER_STATUS_CALIBRATION_ONLY",
    "PARAMETER_STATUS_HISTORY",
    "PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT",
    "PARAMETER_STATUS_REJECTED",
    "PARAMETER_STATUS_UNKNOWN",
    "READ_ONLY_INFERENCE",
    "RESIDENT_ACTION_ACTOR_STATE_SCHEMA_VERSION",
    "RESIDENT_ACTION_CONFIG_SCHEMA_VERSION",
    "RESIDENT_ACTION_CONTRACT_SCHEMA_VERSION",
    "RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION",
    "RESIDENT_ACTION_EVENT_SCHEMA_VERSION",
    "RESIDENT_ACTION_FOUNDATION_STATUS",
    "RESIDENT_ACTION_PARAMETER_REGISTRY_SCHEMA_VERSION",
    "RESIDENT_ACTION_PROJECTION_SCHEMA_VERSION",
    "RESIDENT_ACTION_STATE_SCHEMA_VERSION",
    "UNKNOWN_REDACTED",
    "WORLD_SETTLED_FACT",
    "build_resident_action_contract",
    "require_accepted_parameter_pack",
    "validate_resident_action_contract",
]
