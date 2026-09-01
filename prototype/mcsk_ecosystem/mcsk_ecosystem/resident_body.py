"""Packet 3A body-homeostasis contracts and deterministic pure calculations.

This module owns the opt-in v5 body parameter contract.  It deliberately has
no selector, disease model, social interpretation, I/O, or production-valued
parameter fallback.  Every executable value comes from one preregistered
CALIBRATION_ONLY or PROPOSED_FOR_HOLDOUT pack.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
import re
from typing import Any

from .canonical import sha256_json
from .errors import ContractViolation
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)


RESIDENT_BODY_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v5"
RESIDENT_BODY_ECOSYSTEM_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v5"
RESIDENT_BODY_EVENT_SCHEMA_VERSION = "mcsk-ecosystem-event-v3"
RESIDENT_BODY_PROJECTION_SCHEMA_VERSION = "mcsk-resident-action-evidence-v2"

RESIDENT_BODY_CONTRACT_SCHEMA_VERSION = "mcsk-resident-body-config-v1"
RESIDENT_BODY_PARAMETER_REGISTRY_SCHEMA_VERSION = (
    "mcsk-resident-body-parameter-registry-v1"
)
RESIDENT_BODY_PARAMETER_PACK_SCHEMA_VERSION = "mcsk-resident-body-parameter-pack-v1"
RESIDENT_BODY_EXECUTION_SCHEMA_VERSION = "mcsk-resident-body-execution-v1"
RESIDENT_BODY_STATE_SCHEMA_VERSION = "mcsk-resident-body-state-v1"
RESIDENT_BODY_ACTOR_STATE_SCHEMA_VERSION = "mcsk-resident-body-actor-state-v1"
RESIDENT_BODY_TRANSITION_SCHEMA_VERSION = "mcsk-resident-body-transition-v1"
RESIDENT_BODY_SUPPORT_FACT_SCHEMA_VERSION = "mcsk-resident-body-support-fact-v1"
RESIDENT_BODY_EXPOSURE_SCHEMA_VERSION = "mcsk-resident-body-exposure-v1"
RESIDENT_BODY_IMPLEMENTATION_STATUS = "M3A_REFERENCE_ONLY"
RESIDENT_BODY_PACKET_ID = "M3A"

CALIBRATION_MODE = "CALIBRATION"
HOLDOUT_MODE = "HOLDOUT_ACCEPTANCE"
EXECUTION_MODES = frozenset({CALIBRATION_MODE, HOLDOUT_MODE})
ALLOWED_PACK_STATUSES = frozenset(
    {
        PARAMETER_STATUS_CALIBRATION_ONLY,
        PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
    }
)

BODY_CHANNEL_FIELDS = frozenset(
    {
        "nutrition_u64",
        "hydration_u64",
        "thermal_load_i64",
        "sleep_debt_u64",
        "fatigue_u64",
        "pain_u64",
        "injury_u64",
        "age_ticks",
    }
)
CAPABILITY_FIELDS = frozenset(
    {
        "movement_work_u64",
        "carry_capacity_u64",
        "labor_u64",
        "action_u64",
    }
)
BODY_RESOURCE_FIELDS = frozenset(
    {"food", "water", "basic_care", "thermal_support"}
)
PENALTY_CHANNELS = (
    "nutrition_u64",
    "hydration_u64",
    "thermal_load_i64",
    "sleep_debt_u64",
    "fatigue_u64",
    "pain_u64",
    "injury_u64",
    "age_ticks",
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
        "channel_max_u64",
        "thermal_channel_abs_max_u64",
        "actor_profiles",
        "environment_by_location",
        "passive_deltas",
        "operation_deltas",
        "death_thresholds",
        "penalty_rules",
    }
)
_ACTOR_PROFILE_FIELDS = frozenset(
    {"initial_channels", "base_capabilities", "initial_body_resources"}
)
_ENVIRONMENT_FIELDS = frozenset(
    {
        "thermal_delta_i64",
        "rest_supported",
        "warming_supported",
        "cooling_supported",
    }
)
_PASSIVE_FIELDS = frozenset(
    {
        "nutrition_loss_u64",
        "hydration_loss_u64",
        "sleep_debt_awake_gain_u64",
        "fatigue_awake_gain_u64",
        "age_gain_ticks",
    }
)
_OPERATION_FIELDS = frozenset(
    {
        "food_nutrition_gain_per_unit_u64",
        "water_hydration_gain_per_unit_u64",
        "warming_thermal_delta_per_unit_i64",
        "cooling_thermal_delta_per_unit_i64",
        "rest_sleep_debt_recovery_u64",
        "rest_fatigue_recovery_u64",
        "rest_pain_recovery_u64",
        "care_injury_recovery_u64",
        "care_pain_recovery_u64",
        "injury_pain_gain_per_unit_u64",
        "movement_fatigue_gain_u64",
    }
)
_DEATH_FIELDS = frozenset(
    {
        "nutrition_at_or_below_u64",
        "hydration_at_or_below_u64",
        "thermal_abs_at_or_above_u64",
        "injury_at_or_above_u64",
        "age_at_or_above_ticks",
    }
)
_PENALTY_FIELDS = frozenset(
    {
        "channel",
        "comparison",
        "threshold",
        "movement_work_penalty_u64",
        "carry_capacity_penalty_u64",
        "labor_penalty_u64",
        "action_penalty_u64",
    }
)
_SUPPORT_FIELDS = frozenset(
    {
        "last_rest_tick",
        "last_rest_event_id",
        "last_care_tick",
        "last_care_event_id",
    }
)
_CAPABILITY_VECTOR_FIELDS = frozenset({"base", "penalties", "effective"})
_CAUSE_FIELDS = frozenset({"event_id", "cause_kind", "contributions"})
_TRANSITION_FIELDS = frozenset(
    {
        "schema_version",
        "actor_id",
        "pack_ref",
        "execution_mode",
        "before_channels",
        "after_channels",
        "deltas",
        "changed_channels",
        "causes",
        "support_before",
        "support_after",
        "capabilities_before",
        "capabilities_after",
    }
)
_EXPOSURE_FIELDS = frozenset(
    {
        "schema_version",
        "subject_actor_id",
        "exposure_kind",
        "magnitude_u64",
        "direct_cause",
        "pack_ref",
    }
)
_SUPPORT_FACT_FIELDS = frozenset(
    {
        "schema_version",
        "actor_id",
        "support_kind",
        "actual_duration_ticks",
        "operation_domain",
    }
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def require_holdout_fixture_authorization(
    *, mode: str, authorize_holdout: bool
) -> None:
    """Fail before fixture construction unless holdout was explicitly opened."""

    _require(
        isinstance(authorize_holdout, bool),
        "holdout fixture authorization must be an explicit boolean",
    )
    if mode == HOLDOUT_MODE:
        _require(
            authorize_holdout,
            "holdout fixture requires explicit authorization",
        )


def _identifier(value: Any, label: str) -> str:
    _require(
        isinstance(value, str) and bool(value) and value == value.strip(),
        f"{label} must be a non-empty canonical string",
    )
    return value


def _u64(value: Any, label: str, *, positive: bool = False) -> int:
    _require(
        isinstance(value, int)
        and not isinstance(value, bool)
        and value >= (1 if positive else 0)
        and value < 1 << 64,
        f"{label} must be a {'positive' if positive else 'non-negative'} u64",
    )
    return value


def _i64(value: Any, label: str) -> int:
    _require(
        isinstance(value, int)
        and not isinstance(value, bool)
        and -(1 << 63) <= value < (1 << 63),
        f"{label} must fit in i64",
    )
    return value


def _validate_exact_mapping(value: Any, fields: frozenset[str], label: str) -> Mapping[str, Any]:
    _require(
        isinstance(value, Mapping) and frozenset(value) == fields,
        f"{label} fields must be exact: {sorted(fields)}",
    )
    return value


def _pack_identity(pack: Mapping[str, Any]) -> tuple[str, str, str]:
    return (pack["pack_id"], pack["pack_version"], pack["packet_id"])


def pack_ref(pack: Mapping[str, Any]) -> dict[str, str]:
    return {
        "pack_id": pack["pack_id"],
        "pack_version": pack["pack_version"],
        "packet_id": pack["packet_id"],
    }


def _pack_hash_material(pack: Mapping[str, Any]) -> dict[str, Any]:
    return {
        field: deepcopy(pack[field])
        for field in sorted(_PACK_FIELDS - {"content_sha256"})
    }


def _validate_channels(
    channels: Any,
    *,
    channel_max: int,
    thermal_abs_max: int,
    label: str,
) -> dict[str, int]:
    _validate_exact_mapping(channels, BODY_CHANNEL_FIELDS, label)
    validated = deepcopy(dict(channels))
    for field in BODY_CHANNEL_FIELDS - {"thermal_load_i64"}:
        _u64(validated[field], f"{label}.{field}")
    _i64(validated["thermal_load_i64"], f"{label}.thermal_load_i64")
    for field in BODY_CHANNEL_FIELDS - {"thermal_load_i64", "age_ticks"}:
        _require(validated[field] <= channel_max, f"{label}.{field} exceeds channel max")
    _require(
        abs(validated["thermal_load_i64"]) <= thermal_abs_max,
        f"{label}.thermal_load_i64 exceeds thermal channel max",
    )
    return validated


def _validate_capability_values(value: Any, label: str) -> dict[str, int]:
    _validate_exact_mapping(value, CAPABILITY_FIELDS, label)
    validated = deepcopy(dict(value))
    for field in CAPABILITY_FIELDS:
        _u64(validated[field], f"{label}.{field}")
    return validated


def _validate_preregistration(value: Any) -> dict[str, Any]:
    prereg = deepcopy(dict(_validate_exact_mapping(
        value, _PREREGISTRATION_FIELDS, "body pack preregistration"
    )))
    _require(prereg["mode"] in EXECUTION_MODES, "body pack preregistration mode is unknown")
    _identifier(prereg["fixture_set_id"], "body pack fixture_set_id")
    _require(
        isinstance(prereg["seeds"], list)
        and bool(prereg["seeds"])
        and len(prereg["seeds"]) == len(set(prereg["seeds"])),
        "body pack preregistration seeds must be a unique non-empty list",
    )
    for seed in prereg["seeds"]:
        _u64(seed, "body pack preregistration seed", positive=True)
    _u64(prereg["observation_window_ticks"], "observation_window_ticks", positive=True)
    _u64(prereg["tolerance_u64"], "tolerance_u64")
    _identifier(prereg["stop_rule"], "body pack stop_rule")
    return prereg


def _validate_values(value: Any) -> dict[str, Any]:
    values = deepcopy(dict(_validate_exact_mapping(value, _VALUES_FIELDS, "body pack values")))
    channel_max = _u64(values["channel_max_u64"], "channel_max_u64", positive=True)
    thermal_max = _u64(
        values["thermal_channel_abs_max_u64"],
        "thermal_channel_abs_max_u64",
        positive=True,
    )

    profiles = values["actor_profiles"]
    _require(isinstance(profiles, Mapping) and bool(profiles), "actor_profiles must be a non-empty object")
    validated_profiles: dict[str, Any] = {}
    for actor_id, raw_profile in profiles.items():
        _identifier(actor_id, "actor profile ID")
        profile = _validate_exact_mapping(raw_profile, _ACTOR_PROFILE_FIELDS, "actor profile")
        resources = deepcopy(dict(_validate_exact_mapping(
            profile["initial_body_resources"], BODY_RESOURCE_FIELDS, "initial body resources"
        )))
        for resource, amount in resources.items():
            _u64(amount, f"initial body resource {resource}")
        validated_profiles[actor_id] = {
            "initial_channels": _validate_channels(
                profile["initial_channels"],
                channel_max=channel_max,
                thermal_abs_max=thermal_max,
                label=f"actor profile {actor_id} initial channels",
            ),
            "base_capabilities": _validate_capability_values(
                profile["base_capabilities"],
                f"actor profile {actor_id} base capabilities",
            ),
            "initial_body_resources": resources,
        }
    values["actor_profiles"] = validated_profiles

    environments = values["environment_by_location"]
    _require(isinstance(environments, Mapping) and bool(environments), "environment_by_location must be non-empty")
    validated_environments: dict[str, Any] = {}
    for location_id, raw_environment in environments.items():
        _identifier(location_id, "body environment location ID")
        environment = deepcopy(dict(_validate_exact_mapping(
            raw_environment, _ENVIRONMENT_FIELDS, "body environment"
        )))
        _i64(environment["thermal_delta_i64"], "body environment thermal_delta_i64")
        for field in _ENVIRONMENT_FIELDS - {"thermal_delta_i64"}:
            _require(isinstance(environment[field], bool), f"body environment {field} must be boolean")
        validated_environments[location_id] = environment
    values["environment_by_location"] = validated_environments

    passive = deepcopy(dict(_validate_exact_mapping(
        values["passive_deltas"], _PASSIVE_FIELDS, "passive_deltas"
    )))
    for field, amount in passive.items():
        _u64(amount, f"passive_deltas.{field}", positive=(field == "age_gain_ticks"))
    values["passive_deltas"] = passive

    operations = deepcopy(dict(_validate_exact_mapping(
        values["operation_deltas"], _OPERATION_FIELDS, "operation_deltas"
    )))
    for field, amount in operations.items():
        if field.endswith("_i64"):
            _i64(amount, f"operation_deltas.{field}")
        else:
            _u64(amount, f"operation_deltas.{field}")
    _require(
        operations["warming_thermal_delta_per_unit_i64"] > 0
        and operations["cooling_thermal_delta_per_unit_i64"] < 0,
        "warming and cooling deltas must have explicit opposite signs",
    )
    values["operation_deltas"] = operations

    thresholds = deepcopy(dict(_validate_exact_mapping(
        values["death_thresholds"], _DEATH_FIELDS, "death_thresholds"
    )))
    for field, threshold in thresholds.items():
        _u64(threshold, f"death_thresholds.{field}")
    _require(
        thresholds["nutrition_at_or_below_u64"] < channel_max
        and thresholds["hydration_at_or_below_u64"] < channel_max,
        "nutrition and hydration death thresholds must leave a living range",
    )
    _require(
        thresholds["thermal_abs_at_or_above_u64"] <= thermal_max
        and thresholds["injury_at_or_above_u64"] <= channel_max,
        "body death thresholds exceed channel bounds",
    )
    values["death_thresholds"] = thresholds

    rules = values["penalty_rules"]
    _require(isinstance(rules, list), "penalty_rules must be a list")
    expected_comparison = {
        "nutrition_u64": "at_or_below",
        "hydration_u64": "at_or_below",
        "thermal_load_i64": "abs_at_or_above",
        "sleep_debt_u64": "at_or_above",
        "fatigue_u64": "at_or_above",
        "pain_u64": "at_or_above",
        "injury_u64": "at_or_above",
        "age_ticks": "at_or_above",
    }
    validated_rules: list[dict[str, Any]] = []
    for raw_rule in rules:
        rule = deepcopy(dict(_validate_exact_mapping(raw_rule, _PENALTY_FIELDS, "penalty rule")))
        _require(rule["channel"] in expected_comparison, "penalty rule channel is unknown")
        _require(
            rule["comparison"] == expected_comparison[rule["channel"]],
            "penalty rule comparison does not match its channel",
        )
        _u64(rule["threshold"], "penalty rule threshold")
        for field in _PENALTY_FIELDS - {"channel", "comparison", "threshold"}:
            _u64(rule[field], f"penalty rule {field}")
        validated_rules.append(rule)
    _require(
        [rule["channel"] for rule in validated_rules] == list(PENALTY_CHANNELS),
        "penalty_rules must contain every independent channel once in canonical order",
    )
    values["penalty_rules"] = validated_rules
    return values


def build_resident_body_parameter_pack(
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
        "schema_version": RESIDENT_BODY_PARAMETER_PACK_SCHEMA_VERSION,
        "pack_id": pack_id,
        "pack_version": pack_version,
        "packet_id": RESIDENT_BODY_PACKET_ID,
        "owner": owner,
        "status": status,
        "source": source,
        "preregistration": deepcopy(dict(preregistration)),
        "values": deepcopy(dict(values)),
        "content_sha256": "0" * 64,
    }
    pack["content_sha256"] = sha256_json(_pack_hash_material(pack))
    return _validate_parameter_pack(pack)


def _validate_parameter_pack(value: Any) -> dict[str, Any]:
    pack = deepcopy(dict(_validate_exact_mapping(value, _PACK_FIELDS, "body parameter pack")))
    _require(
        pack["schema_version"] == RESIDENT_BODY_PARAMETER_PACK_SCHEMA_VERSION,
        "body parameter pack schema version is unsupported",
    )
    for field in ("pack_id", "pack_version", "packet_id", "owner", "source"):
        _identifier(pack[field], f"body parameter pack {field}")
    _require(pack["packet_id"] == RESIDENT_BODY_PACKET_ID, "body parameter pack packet is not M3A")
    _require(pack["status"] in ALLOWED_PACK_STATUSES, "M3A permits only calibration/holdout parameter statuses")
    prereg = _validate_preregistration(pack["preregistration"])
    expected_mode = (
        CALIBRATION_MODE
        if pack["status"] == PARAMETER_STATUS_CALIBRATION_ONLY
        else HOLDOUT_MODE
    )
    _require(prereg["mode"] == expected_mode, "body parameter status and preregistered mode differ")
    pack["preregistration"] = prereg
    pack["values"] = _validate_values(pack["values"])
    _require(
        isinstance(pack["content_sha256"], str)
        and _SHA256_PATTERN.fullmatch(pack["content_sha256"]) is not None
        and pack["content_sha256"] == sha256_json(_pack_hash_material(pack)),
        "body parameter pack content hash is invalid",
    )
    return pack


def build_resident_body_contract(
    *,
    parameter_packs: Sequence[Mapping[str, Any]],
    execution: Mapping[str, Any],
) -> dict[str, Any]:
    contract = {
        "schema_version": RESIDENT_BODY_CONTRACT_SCHEMA_VERSION,
        "implementation_status": RESIDENT_BODY_IMPLEMENTATION_STATUS,
        "state_schema_version": RESIDENT_BODY_ECOSYSTEM_STATE_SCHEMA_VERSION,
        "event_schema_version": RESIDENT_BODY_EVENT_SCHEMA_VERSION,
        "projection_schema_version": RESIDENT_BODY_PROJECTION_SCHEMA_VERSION,
        "parameter_registry": {
            "schema_version": RESIDENT_BODY_PARAMETER_REGISTRY_SCHEMA_VERSION,
            "packs": [deepcopy(dict(pack)) for pack in parameter_packs],
        },
        "execution": deepcopy(dict(execution)),
    }
    validate_resident_body_contract(contract)
    return contract


def validate_resident_body_contract(
    value: Any,
    *,
    actor_ids: Sequence[str] | None = None,
    location_ids: Sequence[str] | None = None,
    config_seed: int | None = None,
) -> None:
    contract = _validate_exact_mapping(value, _CONTRACT_FIELDS, "resident_body")
    _require(contract["schema_version"] == RESIDENT_BODY_CONTRACT_SCHEMA_VERSION, "resident_body schema version is unsupported")
    _require(contract["implementation_status"] == RESIDENT_BODY_IMPLEMENTATION_STATUS, "resident_body must remain M3A reference-only")
    _require(contract["state_schema_version"] == RESIDENT_BODY_ECOSYSTEM_STATE_SCHEMA_VERSION, "resident_body state schema version is unsupported")
    _require(contract["event_schema_version"] == RESIDENT_BODY_EVENT_SCHEMA_VERSION, "resident_body event schema version is unsupported")
    _require(contract["projection_schema_version"] == RESIDENT_BODY_PROJECTION_SCHEMA_VERSION, "resident_body projection schema version is unsupported")

    registry = _validate_exact_mapping(contract["parameter_registry"], _REGISTRY_FIELDS, "body parameter registry")
    _require(registry["schema_version"] == RESIDENT_BODY_PARAMETER_REGISTRY_SCHEMA_VERSION, "body parameter registry schema version is unsupported")
    _require(isinstance(registry["packs"], list) and bool(registry["packs"]), "body parameter registry must contain explicit packs")
    packs = [_validate_parameter_pack(pack) for pack in registry["packs"]]
    identities = [_pack_identity(pack) for pack in packs]
    _require(len(identities) == len(set(identities)), "body parameter pack identities must be unique")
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
    _require(calibration_pairs and holdout_pairs, "body registry requires separate calibration and holdout packs")
    _require(calibration_pairs.isdisjoint(holdout_pairs), "calibration and holdout fixture/seed pairs must be disjoint")
    calibration_seeds = {seed for _, seed in calibration_pairs}
    holdout_seeds = {seed for _, seed in holdout_pairs}
    _require(
        calibration_seeds.isdisjoint(holdout_seeds),
        "calibration and holdout seeds must be disjoint",
    )

    execution = _validate_exact_mapping(contract["execution"], _EXECUTION_FIELDS, "body execution")
    _require(execution["schema_version"] == RESIDENT_BODY_EXECUTION_SCHEMA_VERSION, "body execution schema version is unsupported")
    _require(execution["mode"] in EXECUTION_MODES, "body execution mode is unknown")
    _identifier(execution["fixture_set_id"], "body execution fixture_set_id")
    _u64(execution["seed"], "body execution seed", positive=True)
    _u64(execution["observation_window_ticks"], "body execution observation window", positive=True)
    _u64(execution["tolerance_u64"], "body execution tolerance")
    _identifier(execution["stop_rule"], "body execution stop_rule")
    pack_reference = _validate_exact_mapping(execution["pack_ref"], _PACK_REF_FIELDS, "body execution pack_ref")
    selected = [pack for pack in packs if _pack_identity(pack) == tuple(pack_reference[field] for field in ("pack_id", "pack_version", "packet_id"))]
    _require(len(selected) == 1, "body execution pack is not explicitly registered")
    prereg = selected[0]["preregistration"]
    for field in ("mode", "fixture_set_id", "observation_window_ticks", "tolerance_u64", "stop_rule"):
        _require(execution[field] == prereg[field], f"body execution {field} differs from preregistration")
    _require(execution["seed"] in prereg["seeds"], "body execution seed is outside its preregistered partition")
    if config_seed is not None:
        _require(execution["seed"] == config_seed, "body execution seed differs from config seed")
    expected_status = (
        PARAMETER_STATUS_CALIBRATION_ONLY
        if execution["mode"] == CALIBRATION_MODE
        else PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT
    )
    _require(selected[0]["status"] == expected_status, "body execution mode cannot use this pack status")

    if actor_ids is not None:
        expected_actor_ids = set(actor_ids)
        for pack in packs:
            _require(set(pack["values"]["actor_profiles"]) == expected_actor_ids, "every body pack must explicitly cover every configured actor")
    if location_ids is not None:
        expected_location_ids = set(location_ids)
        for pack in packs:
            _require(set(pack["values"]["environment_by_location"]) == expected_location_ids, "every body pack must explicitly cover every configured location")


def resolve_resident_body_pack(contract: Mapping[str, Any]) -> dict[str, Any]:
    validate_resident_body_contract(contract)
    reference = contract["execution"]["pack_ref"]
    matching = [
        pack
        for pack in contract["parameter_registry"]["packs"]
        if _pack_identity(pack)
        == tuple(reference[field] for field in ("pack_id", "pack_version", "packet_id"))
    ]
    _require(len(matching) == 1, "body execution pack is not explicitly registered")
    return deepcopy(dict(matching[0]))


def initial_support_state() -> dict[str, Any]:
    return {
        "last_rest_tick": None,
        "last_rest_event_id": None,
        "last_care_tick": None,
        "last_care_event_id": None,
    }


def _penalty_triggered(rule: Mapping[str, Any], channels: Mapping[str, int]) -> bool:
    value = channels[rule["channel"]]
    if rule["comparison"] == "at_or_below":
        return value <= rule["threshold"]
    if rule["comparison"] == "abs_at_or_above":
        return abs(value) >= rule["threshold"]
    return value >= rule["threshold"]


def compute_capabilities(
    channels: Mapping[str, int],
    *,
    base_capabilities: Mapping[str, int],
    pack: Mapping[str, Any],
) -> dict[str, Any]:
    values = _validate_parameter_pack(pack)["values"]
    _validate_channels(
        channels,
        channel_max=values["channel_max_u64"],
        thermal_abs_max=values["thermal_channel_abs_max_u64"],
        label="capability channels",
    )
    base = _validate_capability_values(base_capabilities, "base capabilities")
    penalties: dict[str, dict[str, int]] = {}
    totals = {field: 0 for field in CAPABILITY_FIELDS}
    for rule in values["penalty_rules"]:
        contribution = {
            "movement_work_u64": rule["movement_work_penalty_u64"],
            "carry_capacity_u64": rule["carry_capacity_penalty_u64"],
            "labor_u64": rule["labor_penalty_u64"],
            "action_u64": rule["action_penalty_u64"],
        }
        if not _penalty_triggered(rule, channels):
            contribution = {field: 0 for field in CAPABILITY_FIELDS}
        penalties[rule["channel"]] = contribution
        for field, amount in contribution.items():
            totals[field] += amount
    effective = {
        field: max(0, base[field] - totals[field])
        for field in CAPABILITY_FIELDS
    }
    return {"base": base, "penalties": penalties, "effective": effective}


def _clamp_channels(raw: Mapping[str, int], values: Mapping[str, Any]) -> dict[str, int]:
    channel_max = values["channel_max_u64"]
    thermal_max = values["thermal_channel_abs_max_u64"]
    result: dict[str, int] = {}
    for field in BODY_CHANNEL_FIELDS:
        value = raw[field]
        if field == "thermal_load_i64":
            result[field] = max(-thermal_max, min(thermal_max, value))
        elif field == "age_ticks":
            result[field] = max(0, value)
        else:
            result[field] = max(0, min(channel_max, value))
    return result


def _cause(event_id: str, cause_kind: str, contributions: Mapping[str, int]) -> dict[str, Any]:
    return {
        "event_id": event_id,
        "cause_kind": cause_kind,
        "contributions": {
            field: amount
            for field, amount in sorted(contributions.items())
            if amount != 0
        },
    }


def build_body_transition_payload(
    *,
    actor_id: str,
    body_state: Mapping[str, Any],
    pack: Mapping[str, Any],
    execution_mode: str,
    tick: int,
    time_event_id: str,
    location_id: str,
    action_facts: Sequence[Mapping[str, Any]],
    pending_exposures: Sequence[Mapping[str, Any]],
    external_causes: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Build one traceable post-settlement body transition for one living actor."""

    validated_pack = _validate_parameter_pack(pack)
    values = validated_pack["values"]
    before = _validate_channels(
        body_state["channels"],
        channel_max=values["channel_max_u64"],
        thermal_abs_max=values["thermal_channel_abs_max_u64"],
        label="body transition before channels",
    )
    support_before = deepcopy(dict(_validate_exact_mapping(
        body_state["support"], _SUPPORT_FIELDS, "body support"
    )))
    facts = sorted(action_facts, key=lambda event: event["sequence"])
    rest_facts = [event for event in facts if event["kind"] == "resident_body_support_applied" and event["payload"].get("support_kind") == "rest"]
    passive = values["passive_deltas"]
    environment = values["environment_by_location"][location_id]
    passive_contributions = {
        "nutrition_u64": -passive["nutrition_loss_u64"],
        "hydration_u64": -passive["hydration_loss_u64"],
        "thermal_load_i64": environment["thermal_delta_i64"],
        "age_ticks": passive["age_gain_ticks"],
    }
    if not rest_facts:
        passive_contributions.update(
            {
                "sleep_debt_u64": passive["sleep_debt_awake_gain_u64"],
                "fatigue_u64": passive["fatigue_awake_gain_u64"],
            }
        )
    causes = [_cause(time_event_id, "passive-time-and-environment", passive_contributions)]
    support_after = deepcopy(support_before)
    operations = values["operation_deltas"]
    projected_thermal = (
        before["thermal_load_i64"] + environment["thermal_delta_i64"]
    )

    for event in facts:
        payload = event["payload"]
        contributions: dict[str, int] = {}
        cause_kind = event["kind"]
        if event["kind"] == "resource_transferred":
            amount = payload["amount"]
            resource = payload["resource"]
            domain = payload["operation_domain"]
            if resource == "food" and domain == "food_consumption":
                contributions["nutrition_u64"] = amount * operations["food_nutrition_gain_per_unit_u64"]
                cause_kind = "settled-food-consumption"
            elif resource == "water" and domain == "water_consumption":
                contributions["hydration_u64"] = amount * operations["water_hydration_gain_per_unit_u64"]
                cause_kind = "settled-water-consumption"
            elif resource == "thermal_support" and domain == "body_warming":
                requested = amount * operations["warming_thermal_delta_per_unit_i64"]
                contributions["thermal_load_i64"] = (
                    min(requested, -projected_thermal)
                    if projected_thermal < 0
                    else 0
                )
                projected_thermal += contributions["thermal_load_i64"]
                cause_kind = "settled-warming-support"
            elif resource == "thermal_support" and domain == "body_cooling":
                requested = amount * operations["cooling_thermal_delta_per_unit_i64"]
                contributions["thermal_load_i64"] = (
                    max(requested, -projected_thermal)
                    if projected_thermal > 0
                    else 0
                )
                projected_thermal += contributions["thermal_load_i64"]
                cause_kind = "settled-cooling-support"
            elif resource == "basic_care" and domain == "body_basic_care":
                support_after["last_care_tick"] = tick
                support_after["last_care_event_id"] = event["event_id"]
                cause_kind = "settled-basic-care"
                if support_before["last_rest_tick"] == tick - 1:
                    contributions["injury_u64"] = -operations["care_injury_recovery_u64"]
                    contributions["pain_u64"] = -operations["care_pain_recovery_u64"]
        elif event["kind"] == "resident_body_support_applied":
            support_after["last_rest_tick"] = tick
            support_after["last_rest_event_id"] = event["event_id"]
            contributions = {
                "sleep_debt_u64": -operations["rest_sleep_debt_recovery_u64"],
                "fatigue_u64": -operations["rest_fatigue_recovery_u64"],
                "pain_u64": -operations["rest_pain_recovery_u64"],
            }
            cause_kind = "settled-rest"
        elif event["kind"] in {"actor_moved", "move_progressed"}:
            contributions["fatigue_u64"] = operations["movement_fatigue_gain_u64"]
            cause_kind = "settled-movement-work"
        if contributions or cause_kind in {"settled-basic-care", "settled-rest"}:
            causes.append(_cause(event["event_id"], cause_kind, contributions))

    for exposure in sorted(pending_exposures, key=lambda item: item["event_id"]):
        exposure_payload = exposure["payload"]
        magnitude = exposure_payload["magnitude_u64"]
        causes.append(
            _cause(
                exposure["event_id"],
                "recorded-injury-exposure",
                {
                    "injury_u64": magnitude,
                    "pain_u64": magnitude * operations["injury_pain_gain_per_unit_u64"],
                },
            )
        )

    for external in sorted(external_causes, key=lambda item: item["event_id"]):
        contributions = external["contributions"]
        _require(
            isinstance(contributions, Mapping)
            and set(contributions).issubset(BODY_CHANNEL_FIELDS),
            "external body cause contributions contain an unknown channel",
        )
        for field, amount in contributions.items():
            _i64(amount, f"external body cause contribution {field}")
        causes.append(
            _cause(
                _identifier(external["event_id"], "external body cause event_id"),
                _identifier(external["cause_kind"], "external body cause kind"),
                contributions,
            )
        )

    raw = deepcopy(before)
    for cause in causes:
        for channel, amount in cause["contributions"].items():
            raw[channel] += amount
    after = _clamp_channels(raw, values)
    deltas = {field: after[field] - before[field] for field in sorted(BODY_CHANNEL_FIELDS)}
    changed = [field for field in sorted(BODY_CHANNEL_FIELDS) if deltas[field] != 0]
    capabilities_before = compute_capabilities(
        before,
        base_capabilities=body_state["base_capabilities"],
        pack=validated_pack,
    )
    capabilities_after = compute_capabilities(
        after,
        base_capabilities=body_state["base_capabilities"],
        pack=validated_pack,
    )
    payload = {
        "schema_version": RESIDENT_BODY_TRANSITION_SCHEMA_VERSION,
        "actor_id": actor_id,
        "pack_ref": pack_ref(validated_pack),
        "execution_mode": execution_mode,
        "before_channels": before,
        "after_channels": after,
        "deltas": deltas,
        "changed_channels": changed,
        "causes": causes,
        "support_before": support_before,
        "support_after": support_after,
        "capabilities_before": capabilities_before,
        "capabilities_after": capabilities_after,
    }
    validate_body_transition_payload(
        payload,
        body_state=body_state,
        pack=validated_pack,
        direct_parent_ids={cause["event_id"] for cause in causes},
    )
    return payload


def _validate_capability_vector(value: Any, label: str) -> dict[str, Any]:
    vector = deepcopy(dict(_validate_exact_mapping(value, _CAPABILITY_VECTOR_FIELDS, label)))
    vector["base"] = _validate_capability_values(vector["base"], f"{label}.base")
    vector["effective"] = _validate_capability_values(vector["effective"], f"{label}.effective")
    _require(isinstance(vector["penalties"], Mapping) and set(vector["penalties"]) == set(PENALTY_CHANNELS), f"{label}.penalties must cover every channel")
    vector["penalties"] = {
        channel: _validate_capability_values(contribution, f"{label}.penalties.{channel}")
        for channel, contribution in vector["penalties"].items()
    }
    return vector


def validate_body_transition_payload(
    value: Any,
    *,
    body_state: Mapping[str, Any],
    pack: Mapping[str, Any],
    direct_parent_ids: set[str],
) -> None:
    payload = _validate_exact_mapping(value, _TRANSITION_FIELDS, "resident body transition")
    _require(payload["schema_version"] == RESIDENT_BODY_TRANSITION_SCHEMA_VERSION, "resident body transition schema is unsupported")
    _identifier(payload["actor_id"], "resident body transition actor_id")
    _require(payload["pack_ref"] == pack_ref(pack), "resident body transition pack reference mismatch")
    _require(payload["execution_mode"] in EXECUTION_MODES, "resident body transition execution mode is unknown")
    values = _validate_parameter_pack(pack)["values"]
    before = _validate_channels(payload["before_channels"], channel_max=values["channel_max_u64"], thermal_abs_max=values["thermal_channel_abs_max_u64"], label="transition before")
    after = _validate_channels(payload["after_channels"], channel_max=values["channel_max_u64"], thermal_abs_max=values["thermal_channel_abs_max_u64"], label="transition after")
    _require(before == body_state["channels"], "resident body transition before state mismatch")
    _validate_exact_mapping(payload["deltas"], BODY_CHANNEL_FIELDS, "resident body transition deltas")
    for field in BODY_CHANNEL_FIELDS:
        _i64(payload["deltas"][field], f"resident body transition delta {field}")
        _require(payload["deltas"][field] == after[field] - before[field], "resident body transition delta arithmetic mismatch")
    expected_changed = [field for field in sorted(BODY_CHANNEL_FIELDS) if before[field] != after[field]]
    _require(payload["changed_channels"] == expected_changed and bool(expected_changed), "resident body transition changed_channels must be non-empty and exact")
    _require(isinstance(payload["causes"], list) and bool(payload["causes"]), "resident body transition requires explicit causes")
    cause_ids: list[str] = []
    raw = deepcopy(before)
    for raw_cause in payload["causes"]:
        cause = _validate_exact_mapping(raw_cause, _CAUSE_FIELDS, "resident body transition cause")
        event_id = _identifier(cause["event_id"], "resident body transition cause event_id")
        cause_ids.append(event_id)
        _identifier(cause["cause_kind"], "resident body transition cause kind")
        _require(isinstance(cause["contributions"], Mapping) and set(cause["contributions"]).issubset(BODY_CHANNEL_FIELDS), "resident body cause contributions contain an unknown channel")
        for field, amount in cause["contributions"].items():
            _i64(amount, f"resident body cause contribution {field}")
            _require(amount != 0, "resident body cause contributions cannot contain zero entries")
            raw[field] += amount
    _require(len(cause_ids) == len(set(cause_ids)), "resident body transition cause events must be unique")
    _require(set(cause_ids).issubset(direct_parent_ids), "every body cause must be a direct parent event")
    _require(after == _clamp_channels(raw, values), "resident body transition does not equal its causal contributions")
    support_before = _validate_exact_mapping(payload["support_before"], _SUPPORT_FIELDS, "support_before")
    support_after = _validate_exact_mapping(payload["support_after"], _SUPPORT_FIELDS, "support_after")
    _require(dict(support_before) == body_state["support"], "resident body support before state mismatch")
    for support in (support_before, support_after):
        for tick_field in ("last_rest_tick", "last_care_tick"):
            if support[tick_field] is not None:
                _u64(support[tick_field], f"resident body support {tick_field}")
        for event_field in ("last_rest_event_id", "last_care_event_id"):
            if support[event_field] is not None:
                _identifier(support[event_field], f"resident body support {event_field}")
    expected_before_capabilities = compute_capabilities(before, base_capabilities=body_state["base_capabilities"], pack=pack)
    expected_after_capabilities = compute_capabilities(after, base_capabilities=body_state["base_capabilities"], pack=pack)
    _require(_validate_capability_vector(payload["capabilities_before"], "capabilities_before") == expected_before_capabilities, "resident body before capability vector mismatch")
    _require(_validate_capability_vector(payload["capabilities_after"], "capabilities_after") == expected_after_capabilities, "resident body after capability vector mismatch")


def validate_resident_body_support_fact(value: Any) -> None:
    payload = _validate_exact_mapping(value, _SUPPORT_FACT_FIELDS, "resident body support fact")
    _require(payload["schema_version"] == RESIDENT_BODY_SUPPORT_FACT_SCHEMA_VERSION, "resident body support fact schema is unsupported")
    _identifier(payload["actor_id"], "resident body support actor_id")
    _require(payload["support_kind"] == "rest", "M3A support fact permits only actual rest")
    _u64(payload["actual_duration_ticks"], "actual rest duration", positive=True)
    _require(payload["operation_domain"] == "body_rest", "resident body rest operation domain is invalid")


def validate_resident_body_exposure(value: Any) -> None:
    payload = _validate_exact_mapping(value, _EXPOSURE_FIELDS, "resident body exposure")
    _require(payload["schema_version"] == RESIDENT_BODY_EXPOSURE_SCHEMA_VERSION, "resident body exposure schema is unsupported")
    _identifier(payload["subject_actor_id"], "resident body exposure subject_actor_id")
    _require(payload["exposure_kind"] == "injury", "M3A exposure permits only the controlled injury port")
    _u64(payload["magnitude_u64"], "resident body injury magnitude", positive=True)
    _identifier(payload["direct_cause"], "resident body exposure direct_cause")
    _validate_exact_mapping(payload["pack_ref"], _PACK_REF_FIELDS, "resident body exposure pack_ref")


def fatal_body_reason(channels: Mapping[str, int], pack: Mapping[str, Any]) -> str | None:
    thresholds = _validate_parameter_pack(pack)["values"]["death_thresholds"]
    if channels["nutrition_u64"] <= thresholds["nutrition_at_or_below_u64"]:
        return "nutrition-depletion"
    if channels["hydration_u64"] <= thresholds["hydration_at_or_below_u64"]:
        return "hydration-depletion"
    if abs(channels["thermal_load_i64"]) >= thresholds["thermal_abs_at_or_above_u64"]:
        return "fatal-thermal-load"
    if channels["injury_u64"] >= thresholds["injury_at_or_above_u64"]:
        return "fatal-injury"
    if channels["age_ticks"] >= thresholds["age_at_or_above_ticks"]:
        return "age-limit-reached"
    return None


__all__ = [
    "BODY_CHANNEL_FIELDS",
    "BODY_RESOURCE_FIELDS",
    "CALIBRATION_MODE",
    "CAPABILITY_FIELDS",
    "HOLDOUT_MODE",
    "PENALTY_CHANNELS",
    "RESIDENT_BODY_ACTOR_STATE_SCHEMA_VERSION",
    "RESIDENT_BODY_CONFIG_SCHEMA_VERSION",
    "RESIDENT_BODY_CONTRACT_SCHEMA_VERSION",
    "RESIDENT_BODY_ECOSYSTEM_STATE_SCHEMA_VERSION",
    "RESIDENT_BODY_EVENT_SCHEMA_VERSION",
    "RESIDENT_BODY_EXECUTION_SCHEMA_VERSION",
    "RESIDENT_BODY_EXPOSURE_SCHEMA_VERSION",
    "RESIDENT_BODY_IMPLEMENTATION_STATUS",
    "RESIDENT_BODY_PACKET_ID",
    "RESIDENT_BODY_PARAMETER_PACK_SCHEMA_VERSION",
    "RESIDENT_BODY_PROJECTION_SCHEMA_VERSION",
    "RESIDENT_BODY_STATE_SCHEMA_VERSION",
    "RESIDENT_BODY_SUPPORT_FACT_SCHEMA_VERSION",
    "RESIDENT_BODY_TRANSITION_SCHEMA_VERSION",
    "require_holdout_fixture_authorization",
    "build_body_transition_payload",
    "build_resident_body_contract",
    "build_resident_body_parameter_pack",
    "compute_capabilities",
    "fatal_body_reason",
    "initial_support_state",
    "pack_ref",
    "resolve_resident_body_pack",
    "validate_body_transition_payload",
    "validate_resident_body_contract",
    "validate_resident_body_exposure",
    "validate_resident_body_support_fact",
]
