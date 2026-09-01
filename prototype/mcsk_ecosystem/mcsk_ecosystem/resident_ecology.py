"""Packet 3B minimal-ecology contracts and deterministic calculations.

The opt-in v6 slice keeps environmental supply and risk separate from the
M3A body parameter registry.  It contains no weather, season, crop, disease,
selector, learning, relationship, leadership, or supernatural authority.
Every executable value comes from one explicit CALIBRATION_ONLY or
PROPOSED_FOR_HOLDOUT pack.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
import re
from typing import Any

from .canonical import keyed_u64, sha256_json
from .errors import ContractViolation
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_body import CALIBRATION_MODE, HOLDOUT_MODE


RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v6"
RESIDENT_ECOLOGY_ECOSYSTEM_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v6"
RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION = "mcsk-ecosystem-event-v4"
RESIDENT_ECOLOGY_PROJECTION_SCHEMA_VERSION = "mcsk-resident-action-evidence-v3"

RESIDENT_ECOLOGY_CONTRACT_SCHEMA_VERSION = "mcsk-resident-ecology-config-v1"
RESIDENT_ECOLOGY_PARAMETER_REGISTRY_SCHEMA_VERSION = (
    "mcsk-resident-ecology-parameter-registry-v1"
)
RESIDENT_ECOLOGY_PARAMETER_PACK_SCHEMA_VERSION = (
    "mcsk-resident-ecology-parameter-pack-v1"
)
RESIDENT_ECOLOGY_EXECUTION_SCHEMA_VERSION = "mcsk-resident-ecology-execution-v1"
RESIDENT_ECOLOGY_STATE_SCHEMA_VERSION = "mcsk-resident-ecology-state-v1"
RESIDENT_ECOLOGY_EXPOSURE_SCHEMA_VERSION = "mcsk-resident-ecology-exposure-v1"
RESIDENT_ECOLOGY_TRANSFORMATION_SCHEMA_VERSION = (
    "mcsk-resident-ecology-transformation-v1"
)
RESIDENT_ECOLOGY_IMPLEMENTATION_STATUS = "M3B_REFERENCE_ONLY"
RESIDENT_ECOLOGY_PACKET_ID = "M3B"

EXECUTION_MODES = frozenset({CALIBRATION_MODE, HOLDOUT_MODE})
ALLOWED_PACK_STATUSES = frozenset(
    {
        PARAMETER_STATUS_CALIBRATION_ONLY,
        PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
    }
)
ECOLOGY_RESOURCES = frozenset({"food", "water", "fuel", "thermal_support"})
ECOLOGY_EXPOSURE_CONTRIBUTION_FIELDS = frozenset(
    {"thermal_load_i64", "fatigue_u64", "injury_u64", "pain_u64"}
)

_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")
_CONTRACT_FIELDS = frozenset(
    {
        "schema_version",
        "implementation_status",
        "state_schema_version",
        "event_schema_version",
        "projection_schema_version",
        "parameter_registry",
        "execution",
    }
)
_REGISTRY_FIELDS = frozenset({"schema_version", "packs"})
_PACK_FIELDS = frozenset(
    {
        "schema_version",
        "pack_id",
        "pack_version",
        "packet_id",
        "owner",
        "status",
        "source",
        "preregistration",
        "values",
        "content_sha256",
    }
)
_PACK_REF_FIELDS = frozenset({"pack_id", "pack_version", "packet_id"})
_PREREGISTRATION_FIELDS = frozenset(
    {
        "mode",
        "fixture_set_id",
        "seeds",
        "observation_window_ticks",
        "tolerance_u64",
        "stop_rule",
    }
)
_EXECUTION_FIELDS = frozenset(
    {
        "schema_version",
        "mode",
        "fixture_set_id",
        "seed",
        "observation_window_ticks",
        "tolerance_u64",
        "stop_rule",
        "pack_ref",
    }
)
_VALUES_FIELDS = frozenset(
    {
        "modifier_scale_u64",
        "locations",
        "sources",
        "recipes",
        "activity_rules",
        "loss_rules",
    }
)
_LOCATION_FIELDS = frozenset(
    {
        "ambient_thermal_delta_i64",
        "exposure_u64",
        "insulation_u64",
        "shelter_capacity_u64",
        "rest_supported",
        "warming_supported",
        "cooling_supported",
        "transit_zone",
    }
)
_SOURCE_FIELDS = frozenset(
    {
        "source_id",
        "account_id",
        "location_id",
        "resource",
        "initial_amount_u64",
        "gather_amount_u64",
        "required_tool_object_id",
        "minimum_labor_u64",
    }
)
_RECIPE_FIELDS = frozenset(
    {
        "recipe_id",
        "location_id",
        "input_resource",
        "input_amount_u64",
        "output_resource",
        "output_amount_u64",
        "output_destination",
        "required_tool_object_id",
        "minimum_labor_u64",
    }
)
_ACTIVITY_FIELDS = frozenset(
    {
        "gather_fatigue_u64",
        "loaded_move_threshold_u64",
        "loaded_move_fatigue_per_unit_u64",
        "risk_modulus_u64",
        "gather_risk_threshold_u64",
        "loaded_move_risk_threshold_u64",
        "risk_injury_u64",
        "risk_pain_u64",
    }
)
_LOSS_FIELDS = frozenset(
    {
        "loss_rule_id",
        "interval_ticks",
        "source_account_id",
        "resource",
        "amount_u64",
    }
)
_EXPOSURE_FIELDS = frozenset(
    {
        "schema_version",
        "subject_actor_id",
        "location_id",
        "cause_kind",
        "direct_cause_event_ids",
        "contributions",
        "pack_ref",
    }
)
_TRANSFORMATION_FIELDS = frozenset(
    {
        "schema_version",
        "recipe_id",
        "input_resource",
        "input_account_id",
        "input_amount_u64",
        "input_before_u64",
        "input_after_u64",
        "transformed_sink_account_id",
        "transformed_sink_before_u64",
        "transformed_sink_after_u64",
        "output_resource",
        "output_account_id",
        "output_amount_u64",
        "output_before_u64",
        "output_after_u64",
        "operation_domain",
    }
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _exact(value: Any, fields: frozenset[str], label: str) -> Mapping[str, Any]:
    _require(
        isinstance(value, Mapping) and frozenset(value) == fields,
        f"{label} fields must be exact: {sorted(fields)}",
    )
    return value


def _identifier(value: Any, label: str) -> str:
    _require(isinstance(value, str) and bool(value), f"{label} must be a non-empty string")
    return value


def _u64(value: Any, label: str, *, positive: bool = False) -> int:
    _require(
        isinstance(value, int)
        and not isinstance(value, bool)
        and value >= (1 if positive else 0),
        f"{label} must be a {'positive' if positive else 'non-negative'} integer",
    )
    return value


def _i64(value: Any, label: str) -> int:
    _require(isinstance(value, int) and not isinstance(value, bool), f"{label} must be an integer")
    return value


def _pack_identity(pack: Mapping[str, Any]) -> tuple[str, str, str]:
    return (pack["pack_id"], pack["pack_version"], pack["packet_id"])


def _pack_hash_material(pack: Mapping[str, Any]) -> dict[str, Any]:
    return {field: deepcopy(pack[field]) for field in sorted(_PACK_FIELDS - {"content_sha256"})}


def _validate_preregistration(value: Any) -> dict[str, Any]:
    prereg = deepcopy(dict(_exact(value, _PREREGISTRATION_FIELDS, "ecology preregistration")))
    _require(prereg["mode"] in EXECUTION_MODES, "ecology preregistration mode is unknown")
    _identifier(prereg["fixture_set_id"], "ecology fixture_set_id")
    _require(isinstance(prereg["seeds"], list) and bool(prereg["seeds"]), "ecology preregistration requires seeds")
    for seed in prereg["seeds"]:
        _u64(seed, "ecology preregistration seed", positive=True)
    _require(len(prereg["seeds"]) == len(set(prereg["seeds"])), "ecology preregistration seeds must be unique")
    _u64(prereg["observation_window_ticks"], "ecology observation window", positive=True)
    _u64(prereg["tolerance_u64"], "ecology tolerance")
    _identifier(prereg["stop_rule"], "ecology stop_rule")
    return prereg


def _validate_location(value: Any, *, scale: int, label: str) -> dict[str, Any]:
    location = deepcopy(dict(_exact(value, _LOCATION_FIELDS, label)))
    _i64(location["ambient_thermal_delta_i64"], f"{label}.ambient_thermal_delta_i64")
    for field in ("exposure_u64", "insulation_u64"):
        _u64(location[field], f"{label}.{field}")
        _require(location[field] <= scale, f"{label}.{field} must not exceed modifier scale")
    _u64(location["shelter_capacity_u64"], f"{label}.shelter_capacity_u64", positive=True)
    for field in ("rest_supported", "warming_supported", "cooling_supported", "transit_zone"):
        _require(isinstance(location[field], bool), f"{label}.{field} must be boolean")
    return location


def _validate_source(value: Any, *, resources: set[str] | None) -> dict[str, Any]:
    source = deepcopy(dict(_exact(value, _SOURCE_FIELDS, "ecology source")))
    for field in ("source_id", "account_id", "location_id", "resource"):
        _identifier(source[field], f"ecology source {field}")
    _require(source["resource"] in ECOLOGY_RESOURCES, "ecology source resource is outside M3B")
    if resources is not None:
        _require(source["resource"] in resources, "ecology source resource is not configured")
    _u64(source["initial_amount_u64"], "ecology source initial amount")
    _u64(source["gather_amount_u64"], "ecology source gather amount", positive=True)
    _u64(source["minimum_labor_u64"], "ecology source minimum labor", positive=True)
    tool = source["required_tool_object_id"]
    _require(tool is None or (isinstance(tool, str) and bool(tool)), "ecology source tool ID is invalid")
    return source


def _validate_recipe(value: Any, *, resources: set[str] | None) -> dict[str, Any]:
    recipe = deepcopy(dict(_exact(value, _RECIPE_FIELDS, "ecology recipe")))
    for field in ("recipe_id", "location_id", "input_resource", "output_resource"):
        _identifier(recipe[field], f"ecology recipe {field}")
    _require(recipe["input_resource"] in ECOLOGY_RESOURCES, "ecology recipe input is outside M3B")
    _require(recipe["output_resource"] in ECOLOGY_RESOURCES, "ecology recipe output is outside M3B")
    _require(
        recipe["input_resource"] != recipe["output_resource"],
        "ecology recipe input and output resources must differ",
    )
    if resources is not None:
        _require(
            recipe["input_resource"] in resources and recipe["output_resource"] in resources,
            "ecology recipe resource is not configured",
        )
    _u64(recipe["input_amount_u64"], "ecology recipe input amount", positive=True)
    _u64(recipe["output_amount_u64"], "ecology recipe output amount", positive=True)
    _require(recipe["output_destination"] == "actor", "M3B recipes may output only to the acting body account")
    _u64(recipe["minimum_labor_u64"], "ecology recipe minimum labor", positive=True)
    tool = recipe["required_tool_object_id"]
    _require(tool is None or (isinstance(tool, str) and bool(tool)), "ecology recipe tool ID is invalid")
    return recipe


def _validate_activity_rules(value: Any) -> dict[str, int]:
    rules = deepcopy(dict(_exact(value, _ACTIVITY_FIELDS, "ecology activity rules")))
    for field in _ACTIVITY_FIELDS:
        _u64(rules[field], f"ecology activity {field}", positive=(field == "risk_modulus_u64"))
    _require(rules["gather_risk_threshold_u64"] <= rules["risk_modulus_u64"], "gather risk threshold exceeds modulus")
    _require(rules["loaded_move_risk_threshold_u64"] <= rules["risk_modulus_u64"], "loaded-move risk threshold exceeds modulus")
    return rules


def _validate_loss_rule(value: Any, *, source_ids: set[str]) -> dict[str, Any]:
    rule = deepcopy(dict(_exact(value, _LOSS_FIELDS, "ecology loss rule")))
    for field in ("loss_rule_id", "source_account_id", "resource"):
        _identifier(rule[field], f"ecology loss {field}")
    _require(rule["source_account_id"] in source_ids, "ecology loss must name a registered finite source account")
    _require(rule["resource"] in ECOLOGY_RESOURCES, "ecology loss resource is outside M3B")
    _u64(rule["interval_ticks"], "ecology loss interval", positive=True)
    _u64(rule["amount_u64"], "ecology loss amount", positive=True)
    return rule


def _validate_values(
    value: Any,
    *,
    location_ids: set[str] | None = None,
    resources: set[str] | None = None,
) -> dict[str, Any]:
    values = deepcopy(dict(_exact(value, _VALUES_FIELDS, "ecology values")))
    scale = _u64(values["modifier_scale_u64"], "ecology modifier scale", positive=True)
    _require(isinstance(values["locations"], Mapping) and bool(values["locations"]), "ecology locations must be a non-empty mapping")
    locations = {
        _identifier(location_id, "ecology location ID"): _validate_location(
            location,
            scale=scale,
            label=f"ecology location {location_id}",
        )
        for location_id, location in values["locations"].items()
    }
    if location_ids is not None:
        _require(set(locations) == location_ids, "ecology pack must explicitly cover every configured location")
    _require(isinstance(values["sources"], list) and bool(values["sources"]), "ecology sources must be a non-empty list")
    sources = [_validate_source(source, resources=resources) for source in values["sources"]]
    source_ids = [source["source_id"] for source in sources]
    source_account_ids = [source["account_id"] for source in sources]
    _require(len(source_ids) == len(set(source_ids)), "ecology source IDs must be unique")
    _require(len(source_account_ids) == len(set(source_account_ids)), "ecology source accounts must be unique")
    _require(all(source["location_id"] in locations for source in sources), "ecology source location is unknown")
    _require(isinstance(values["recipes"], list), "ecology recipes must be a list")
    recipes = [_validate_recipe(recipe, resources=resources) for recipe in values["recipes"]]
    recipe_ids = [recipe["recipe_id"] for recipe in recipes]
    _require(len(recipe_ids) == len(set(recipe_ids)), "ecology recipe IDs must be unique")
    _require(all(recipe["location_id"] in locations for recipe in recipes), "ecology recipe location is unknown")
    activity_rules = _validate_activity_rules(values["activity_rules"])
    _require(isinstance(values["loss_rules"], list), "ecology loss_rules must be a list")
    loss_rules = [
        _validate_loss_rule(rule, source_ids=set(source_account_ids))
        for rule in values["loss_rules"]
    ]
    loss_ids = [rule["loss_rule_id"] for rule in loss_rules]
    _require(len(loss_ids) == len(set(loss_ids)), "ecology loss rule IDs must be unique")
    source_by_account = {source["account_id"]: source for source in sources}
    _require(
        all(source_by_account[rule["source_account_id"]]["resource"] == rule["resource"] for rule in loss_rules),
        "ecology loss resource must match its finite source",
    )
    values.update(
        {
            "locations": locations,
            "sources": sources,
            "recipes": recipes,
            "activity_rules": activity_rules,
            "loss_rules": loss_rules,
        }
    )
    return values


def build_resident_ecology_parameter_pack(
    *,
    pack_id: str,
    pack_version: str,
    owner: str,
    status: str,
    source: str,
    preregistration: Mapping[str, Any],
    values: Mapping[str, Any],
) -> dict[str, Any]:
    pack = {
        "schema_version": RESIDENT_ECOLOGY_PARAMETER_PACK_SCHEMA_VERSION,
        "pack_id": pack_id,
        "pack_version": pack_version,
        "packet_id": RESIDENT_ECOLOGY_PACKET_ID,
        "owner": owner,
        "status": status,
        "source": source,
        "preregistration": deepcopy(dict(preregistration)),
        "values": deepcopy(dict(values)),
        "content_sha256": "0" * 64,
    }
    pack["content_sha256"] = sha256_json(_pack_hash_material(pack))
    return _validate_parameter_pack(pack)


def _validate_parameter_pack(
    value: Any,
    *,
    location_ids: set[str] | None = None,
    resources: set[str] | None = None,
) -> dict[str, Any]:
    pack = deepcopy(dict(_exact(value, _PACK_FIELDS, "ecology parameter pack")))
    _require(pack["schema_version"] == RESIDENT_ECOLOGY_PARAMETER_PACK_SCHEMA_VERSION, "ecology parameter pack schema version is unsupported")
    for field in ("pack_id", "pack_version", "packet_id", "owner", "source"):
        _identifier(pack[field], f"ecology parameter pack {field}")
    _require(pack["packet_id"] == RESIDENT_ECOLOGY_PACKET_ID, "ecology parameter pack packet is not M3B")
    _require(pack["status"] in ALLOWED_PACK_STATUSES, "M3B permits only calibration/holdout parameter statuses")
    prereg = _validate_preregistration(pack["preregistration"])
    expected_mode = CALIBRATION_MODE if pack["status"] == PARAMETER_STATUS_CALIBRATION_ONLY else HOLDOUT_MODE
    _require(prereg["mode"] == expected_mode, "ecology parameter status and preregistered mode differ")
    pack["preregistration"] = prereg
    pack["values"] = _validate_values(
        pack["values"], location_ids=location_ids, resources=resources
    )
    _require(
        isinstance(pack["content_sha256"], str)
        and _SHA256_PATTERN.fullmatch(pack["content_sha256"]) is not None
        and pack["content_sha256"] == sha256_json(_pack_hash_material(pack)),
        "ecology parameter pack content hash is invalid",
    )
    return pack


def build_resident_ecology_contract(
    *, parameter_packs: Sequence[Mapping[str, Any]], execution: Mapping[str, Any]
) -> dict[str, Any]:
    contract = {
        "schema_version": RESIDENT_ECOLOGY_CONTRACT_SCHEMA_VERSION,
        "implementation_status": RESIDENT_ECOLOGY_IMPLEMENTATION_STATUS,
        "state_schema_version": RESIDENT_ECOLOGY_ECOSYSTEM_STATE_SCHEMA_VERSION,
        "event_schema_version": RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION,
        "projection_schema_version": RESIDENT_ECOLOGY_PROJECTION_SCHEMA_VERSION,
        "parameter_registry": {
            "schema_version": RESIDENT_ECOLOGY_PARAMETER_REGISTRY_SCHEMA_VERSION,
            "packs": [deepcopy(dict(pack)) for pack in parameter_packs],
        },
        "execution": deepcopy(dict(execution)),
    }
    validate_resident_ecology_contract(contract)
    return contract


def validate_resident_ecology_contract(
    value: Any,
    *,
    location_ids: Sequence[str] | None = None,
    resources: Sequence[str] | None = None,
    config_seed: int | None = None,
) -> None:
    contract = _exact(value, _CONTRACT_FIELDS, "resident_ecology")
    _require(contract["schema_version"] == RESIDENT_ECOLOGY_CONTRACT_SCHEMA_VERSION, "resident_ecology schema version is unsupported")
    _require(contract["implementation_status"] == RESIDENT_ECOLOGY_IMPLEMENTATION_STATUS, "resident_ecology must remain M3B reference-only")
    _require(contract["state_schema_version"] == RESIDENT_ECOLOGY_ECOSYSTEM_STATE_SCHEMA_VERSION, "resident_ecology state schema version is unsupported")
    _require(contract["event_schema_version"] == RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION, "resident_ecology event schema version is unsupported")
    _require(contract["projection_schema_version"] == RESIDENT_ECOLOGY_PROJECTION_SCHEMA_VERSION, "resident_ecology projection schema version is unsupported")
    registry = _exact(contract["parameter_registry"], _REGISTRY_FIELDS, "ecology parameter registry")
    _require(registry["schema_version"] == RESIDENT_ECOLOGY_PARAMETER_REGISTRY_SCHEMA_VERSION, "ecology parameter registry schema version is unsupported")
    _require(isinstance(registry["packs"], list) and bool(registry["packs"]), "ecology registry requires explicit packs")
    location_set = None if location_ids is None else set(location_ids)
    resource_set = None if resources is None else set(resources)
    packs = [
        _validate_parameter_pack(pack, location_ids=location_set, resources=resource_set)
        for pack in registry["packs"]
    ]
    identities = [_pack_identity(pack) for pack in packs]
    _require(len(identities) == len(set(identities)), "ecology parameter pack identities must be unique")
    calibration_pairs = {
        (pack["preregistration"]["fixture_set_id"], seed)
        for pack in packs
        if pack["status"] == PARAMETER_STATUS_CALIBRATION_ONLY
        for seed in pack["preregistration"]["seeds"]
    }
    holdout_pairs = {
        (pack["preregistration"]["fixture_set_id"], seed)
        for pack in packs
        if pack["status"] == PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT
        for seed in pack["preregistration"]["seeds"]
    }
    _require(calibration_pairs and holdout_pairs, "ecology registry requires separate calibration and holdout packs")
    _require(calibration_pairs.isdisjoint(holdout_pairs), "ecology calibration and holdout fixture/seed pairs must be disjoint")
    _require(
        {seed for _, seed in calibration_pairs}.isdisjoint({seed for _, seed in holdout_pairs}),
        "ecology calibration and holdout seeds must be disjoint",
    )
    execution = _exact(contract["execution"], _EXECUTION_FIELDS, "ecology execution")
    _require(execution["schema_version"] == RESIDENT_ECOLOGY_EXECUTION_SCHEMA_VERSION, "ecology execution schema version is unsupported")
    _require(execution["mode"] in EXECUTION_MODES, "ecology execution mode is unknown")
    _identifier(execution["fixture_set_id"], "ecology execution fixture_set_id")
    _u64(execution["seed"], "ecology execution seed", positive=True)
    _u64(execution["observation_window_ticks"], "ecology execution observation window", positive=True)
    _u64(execution["tolerance_u64"], "ecology execution tolerance")
    _identifier(execution["stop_rule"], "ecology execution stop_rule")
    reference = _exact(execution["pack_ref"], _PACK_REF_FIELDS, "ecology execution pack_ref")
    selected = [pack for pack in packs if _pack_identity(pack) == tuple(reference[field] for field in ("pack_id", "pack_version", "packet_id"))]
    _require(len(selected) == 1, "ecology execution pack is not explicitly registered")
    prereg = selected[0]["preregistration"]
    for field in ("mode", "fixture_set_id", "observation_window_ticks", "tolerance_u64", "stop_rule"):
        _require(execution[field] == prereg[field], f"ecology execution {field} differs from preregistration")
    _require(execution["seed"] in prereg["seeds"], "ecology execution seed is outside its preregistered partition")
    if config_seed is not None:
        _require(execution["seed"] == config_seed, "ecology execution seed differs from config seed")
    expected_status = PARAMETER_STATUS_CALIBRATION_ONLY if execution["mode"] == CALIBRATION_MODE else PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT
    _require(selected[0]["status"] == expected_status, "ecology execution mode cannot use this pack status")


def resolve_resident_ecology_pack(contract: Mapping[str, Any]) -> dict[str, Any]:
    validate_resident_ecology_contract(contract)
    reference = contract["execution"]["pack_ref"]
    matching = [
        pack
        for pack in contract["parameter_registry"]["packs"]
        if _pack_identity(pack) == tuple(reference[field] for field in ("pack_id", "pack_version", "packet_id"))
    ]
    _require(len(matching) == 1, "ecology execution pack is not explicitly registered")
    return deepcopy(dict(matching[0]))


def pack_ref(pack: Mapping[str, Any]) -> dict[str, str]:
    validated = _validate_parameter_pack(pack)
    return {field: validated[field] for field in ("pack_id", "pack_version", "packet_id")}


def location_thermal_contribution(location: Mapping[str, Any], *, modifier_scale_u64: int) -> int:
    """Return the sole M3B location contribution to M3A thermal load."""

    scale = _u64(modifier_scale_u64, "modifier scale", positive=True)
    validated = _validate_location(location, scale=scale, label="ecology location")
    ambient = validated["ambient_thermal_delta_i64"]
    magnitude = (
        abs(ambient)
        * validated["exposure_u64"]
        * (scale - validated["insulation_u64"])
        // (scale * scale)
    )
    return -magnitude if ambient < 0 else magnitude


def source_by_id(pack: Mapping[str, Any], source_id: str) -> dict[str, Any] | None:
    values = _validate_parameter_pack(pack)["values"]
    match = [source for source in values["sources"] if source["source_id"] == source_id]
    _require(len(match) <= 1, "ecology source ID is ambiguous")
    return deepcopy(match[0]) if match else None


def recipe_by_id(pack: Mapping[str, Any], recipe_id: str) -> dict[str, Any] | None:
    values = _validate_parameter_pack(pack)["values"]
    match = [recipe for recipe in values["recipes"] if recipe["recipe_id"] == recipe_id]
    _require(len(match) <= 1, "ecology recipe ID is ambiguous")
    return deepcopy(match[0]) if match else None


def deterministic_activity_risk(
    *, pack: Mapping[str, Any], seed: int, tick: int, actor_id: str, activity_kind: str
) -> bool:
    values = _validate_parameter_pack(pack)["values"]
    rules = values["activity_rules"]
    threshold_by_kind = {
        "gather": rules["gather_risk_threshold_u64"],
        "loaded_move": rules["loaded_move_risk_threshold_u64"],
    }
    _require(activity_kind in threshold_by_kind, "ecology activity risk kind is unknown")
    roll = keyed_u64(seed, "resident-ecology-risk", tick, actor_id, activity_kind) % rules["risk_modulus_u64"]
    return roll < threshold_by_kind[activity_kind]


def validate_resident_ecology_exposure(value: Any) -> None:
    payload = _exact(value, _EXPOSURE_FIELDS, "resident ecology exposure")
    _require(payload["schema_version"] == RESIDENT_ECOLOGY_EXPOSURE_SCHEMA_VERSION, "resident ecology exposure schema is unsupported")
    _identifier(payload["subject_actor_id"], "ecology exposure subject_actor_id")
    _identifier(payload["location_id"], "ecology exposure location_id")
    _identifier(payload["cause_kind"], "ecology exposure cause_kind")
    _require(isinstance(payload["direct_cause_event_ids"], list) and bool(payload["direct_cause_event_ids"]), "ecology exposure requires direct causes")
    for event_id in payload["direct_cause_event_ids"]:
        _identifier(event_id, "ecology exposure cause event ID")
    _require(len(payload["direct_cause_event_ids"]) == len(set(payload["direct_cause_event_ids"])), "ecology exposure cause IDs must be unique")
    contributions = _exact(payload["contributions"], ECOLOGY_EXPOSURE_CONTRIBUTION_FIELDS, "ecology exposure contributions")
    for field, amount in contributions.items():
        _i64(amount, f"ecology exposure contribution {field}")
        if field != "thermal_load_i64":
            _require(amount >= 0, f"ecology exposure {field} cannot recover the body")
    _require(any(amount != 0 for amount in contributions.values()), "ecology exposure must have a non-zero contribution")
    _exact(payload["pack_ref"], _PACK_REF_FIELDS, "ecology exposure pack_ref")


def validate_resource_transformation(value: Any) -> None:
    payload = _exact(value, _TRANSFORMATION_FIELDS, "resource transformation")
    _require(payload["schema_version"] == RESIDENT_ECOLOGY_TRANSFORMATION_SCHEMA_VERSION, "resource transformation schema is unsupported")
    for field in (
        "recipe_id", "input_resource", "input_account_id", "transformed_sink_account_id",
        "output_resource", "output_account_id", "operation_domain",
    ):
        _identifier(payload[field], f"resource transformation {field}")
    _require(payload["transformed_sink_account_id"] == "sink:transformed", "resource transformation must write its input to sink:transformed")
    for field in (
        "input_amount_u64", "input_before_u64", "input_after_u64",
        "transformed_sink_before_u64", "transformed_sink_after_u64",
        "output_amount_u64", "output_before_u64", "output_after_u64",
    ):
        _u64(payload[field], f"resource transformation {field}")
    _require(payload["input_amount_u64"] > 0 and payload["output_amount_u64"] > 0, "resource transformation amounts must be positive")
    _require(payload["input_after_u64"] == payload["input_before_u64"] - payload["input_amount_u64"], "resource transformation input arithmetic mismatch")
    _require(payload["transformed_sink_after_u64"] == payload["transformed_sink_before_u64"] + payload["input_amount_u64"], "resource transformation sink arithmetic mismatch")
    _require(payload["output_after_u64"] == payload["output_before_u64"] + payload["output_amount_u64"], "resource transformation output arithmetic mismatch")


def resource_ledger_snapshot(state: Mapping[str, Any]) -> dict[str, Any]:
    """Classify every balance once across the M3B conservation boundary.

    ``in_transit`` is a mutually exclusive view of an actor account while the
    actor occupies an explicitly declared route node.  It never creates a
    second balance or a shadow inventory.
    """

    _require("resident_ecology" in state, "resource ledger requires state-v6")
    categories = (
        "environment",
        "inventory",
        "in_transit",
        "location",
        "consumed",
        "transformed",
        "loss",
    )
    resources = sorted(
        {
            resource
            for account in state["accounts"].values()
            for resource in account["balances"]
        }
    )
    totals = {
        category: {resource: 0 for resource in resources}
        for category in categories
    }
    locations = state["resident_ecology"]["selected_pack"]["values"][
        "locations"
    ]
    account_categories: dict[str, str] = {}
    for account_id, account in sorted(state["accounts"].items()):
        if account["account_kind"] == "environment":
            category = "environment"
        elif account["account_kind"] == "location":
            category = "location"
        elif account["account_kind"] == "actor":
            actor = state["actors"][account["owner_id"]]
            category = (
                "in_transit"
                if locations[actor["location_id"]]["transit_zone"]
                else "inventory"
            )
        else:
            category = {
                "consumed": "consumed",
                "transformed": "transformed",
                "loss": "loss",
            }.get(account["owner_id"], "")
            _require(bool(category), "resource ledger encountered an unknown sink")
        account_categories[account_id] = category
        for resource in resources:
            totals[category][resource] += account["balances"].get(resource, 0)
    grand_totals = {
        resource: sum(totals[category][resource] for category in categories)
        for resource in resources
    }
    return {
        "schema_version": "mcsk-resident-ecology-ledger-snapshot-v1",
        "categories": totals,
        "account_categories": account_categories,
        "totals": grand_totals,
    }


__all__ = [
    "ECOLOGY_EXPOSURE_CONTRIBUTION_FIELDS",
    "ECOLOGY_RESOURCES",
    "RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION",
    "RESIDENT_ECOLOGY_CONTRACT_SCHEMA_VERSION",
    "RESIDENT_ECOLOGY_ECOSYSTEM_STATE_SCHEMA_VERSION",
    "RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION",
    "RESIDENT_ECOLOGY_EXECUTION_SCHEMA_VERSION",
    "RESIDENT_ECOLOGY_EXPOSURE_SCHEMA_VERSION",
    "RESIDENT_ECOLOGY_IMPLEMENTATION_STATUS",
    "RESIDENT_ECOLOGY_PACKET_ID",
    "RESIDENT_ECOLOGY_PARAMETER_PACK_SCHEMA_VERSION",
    "RESIDENT_ECOLOGY_PROJECTION_SCHEMA_VERSION",
    "RESIDENT_ECOLOGY_STATE_SCHEMA_VERSION",
    "RESIDENT_ECOLOGY_TRANSFORMATION_SCHEMA_VERSION",
    "build_resident_ecology_contract",
    "build_resident_ecology_parameter_pack",
    "deterministic_activity_risk",
    "location_thermal_contribution",
    "pack_ref",
    "recipe_by_id",
    "resource_ledger_snapshot",
    "resolve_resident_ecology_pack",
    "source_by_id",
    "validate_resident_ecology_contract",
    "validate_resident_ecology_exposure",
    "validate_resource_transformation",
]
