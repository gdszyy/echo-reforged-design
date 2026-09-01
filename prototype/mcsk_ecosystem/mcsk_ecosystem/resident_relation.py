"""Packet 6 directed relation evidence and costed-care reference contract.

This module owns only actor-private, actor-to-actor evidence dimensions.  It does
not define a universal relationship score, public reputation state, family
authority, attack, leadership, or group state.
"""

from __future__ import annotations

from copy import deepcopy
import re
from typing import Any, Mapping, Sequence

from .canonical import keyed_u64, sha256_json
from .errors import ContractViolation
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_body import CALIBRATION_MODE, HOLDOUT_MODE


RESIDENT_RELATION_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v10"
RESIDENT_RELATION_ECOSYSTEM_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v10"
RESIDENT_RELATION_EVENT_SCHEMA_VERSION = "mcsk-ecosystem-event-v8"
RESIDENT_RELATION_PROJECTION_SCHEMA_VERSION = "mcsk-resident-action-evidence-v7-draft"

RESIDENT_RELATION_CONTRACT_SCHEMA_VERSION = "mcsk-resident-relation-config-v1"
RESIDENT_RELATION_PARAMETER_REGISTRY_SCHEMA_VERSION = (
    "mcsk-resident-relation-parameter-registry-v1"
)
RESIDENT_RELATION_PARAMETER_PACK_SCHEMA_VERSION = (
    "mcsk-resident-relation-parameter-pack-v1"
)
RESIDENT_RELATION_EXECUTION_SCHEMA_VERSION = "mcsk-resident-relation-execution-v1"
RESIDENT_RELATION_STATE_SCHEMA_VERSION = "mcsk-resident-relation-state-v1"
RESIDENT_RELATION_ACTOR_STATE_SCHEMA_VERSION = "mcsk-resident-relation-actor-state-v1"
RESIDENT_RELATION_SOURCE_SCHEMA_VERSION = "mcsk-resident-relation-source-v1"
RESIDENT_RELATION_ATTRIBUTION_SCHEMA_VERSION = "mcsk-resident-relation-attribution-v1"
RESIDENT_RELATION_EDGE_SCHEMA_VERSION = "mcsk-resident-relation-edge-v1"
RESIDENT_RELATION_COMPONENT_SCHEMA_VERSION = "mcsk-resident-relation-component-v1"
RESIDENT_RELATION_IMPLEMENTATION_STATUS = "M6_REFERENCE_ONLY"
RESIDENT_RELATION_PACKET_ID = "M6"
RESIDENT_CARE_FACT_SCHEMA_VERSION_V1 = "mcsk-resident-care-fact-v1"
RESIDENT_CARE_FACT_SCHEMA_VERSION = "mcsk-resident-care-fact-v2"

PACK_KIND_INTEGRATION = "relation_m5_integration"
PACK_KIND_EVIDENCE_UPDATE = "relation_evidence_update"
PACK_KIND_LIFECYCLE_HYSTERESIS = "relation_lifecycle_hysteresis"
PACK_KIND_CARE_ACTION_COST = "care_action_cost"
PACK_KINDS = frozenset(
    {
        PACK_KIND_INTEGRATION,
        PACK_KIND_EVIDENCE_UPDATE,
        PACK_KIND_LIFECYCLE_HYSTERESIS,
        PACK_KIND_CARE_ACTION_COST,
    }
)

RELATION_DIMENSION_CLOSENESS = "closeness"
RELATION_DIMENSION_TRUST_BY_DOMAIN = "trust_by_domain"
RELATION_DIMENSION_DEPENDENCY = "dependency_by_resource_or_capability"
RELATION_DIMENSION_RECOGNITION = "recognition_by_context"
RELATION_DIMENSION_RECIPROCITY = "reciprocity_history"
ACTIVE_RELATION_DIMENSIONS = frozenset(
    {
        RELATION_DIMENSION_CLOSENESS,
        RELATION_DIMENSION_TRUST_BY_DOMAIN,
        RELATION_DIMENSION_DEPENDENCY,
        RELATION_DIMENSION_RECOGNITION,
        RELATION_DIMENSION_RECIPROCITY,
    }
)
RESERVED_RELATION_DIMENSIONS = frozenset(
    {
        "fear_and_expected_harm",
        "grievance_or_hostility",
        "concrete_obedience_and_resistance_history",
    }
)
TRUST_DOMAINS = frozenset(
    {
        "care_willingness",
        "care_effectiveness",
        "resource_followthrough",
        "route_information",
        "resource_honesty",
    }
)

SOURCE_DIRECT_INTERACTION = "direct_interaction"
SOURCE_OBSERVED_INTERACTION = "observed_interaction"
SOURCE_EXPRESSION_OR_RECORD = "sourced_expression_or_record"
SOURCE_ATTRIBUTION_CORRECTION = "attribution_correction"
SOURCE_STAGES = frozenset(
    {
        SOURCE_DIRECT_INTERACTION,
        SOURCE_OBSERVED_INTERACTION,
        SOURCE_EXPRESSION_OR_RECORD,
        SOURCE_ATTRIBUTION_CORRECTION,
    }
)

_ALLOWED_MODES = frozenset({CALIBRATION_MODE, HOLDOUT_MODE})
_ALLOWED_STATUSES = frozenset(
    {PARAMETER_STATUS_CALIBRATION_ONLY, PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT}
)
_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")
_CONTRACT_FIELDS = frozenset(
    {
        "schema_version",
        "implementation_status",
        "state_schema_version",
        "event_schema_version",
        "projection_schema_version",
        "parameter_registries",
        "execution",
    }
)
_REGISTRY_FIELDS = frozenset({"schema_version", "pack_kind", "packs"})
_PACK_FIELDS = frozenset(
    {
        "schema_version",
        "pack_kind",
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
_PACK_REF_FIELDS = frozenset({"pack_kind", "pack_id", "pack_version", "packet_id"})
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
        "pack_refs",
    }
)
_INTEGRATION_FIELDS = frozenset(
    {
        "upstream_learning_pack_refs",
        "legacy_relation_migration",
        "frozen_agency_policy",
        "frozen_learning_policy",
        "frozen_body_resource_policy",
        "reserved_dimension_write_policy",
        "reputation_state_policy",
    }
)
_EVIDENCE_UPDATE_FIELDS = frozenset(
    {
        "writable_dimensions",
        "reserved_dimensions",
        "trust_domains",
        "source_stages",
        "root_independence_policy",
        "unobserved_policy",
        "attribution_policy",
        "update_deltas_i64",
        "estimate_min_i64",
        "estimate_max_i64",
        "per_event_abs_cap_u64",
    }
)
_LIFECYCLE_FIELDS = frozenset(
    {
        "decay_interval_ticks",
        "decay_delta_u64",
        "decay_toward",
        "anchor_threshold_abs_u64",
        "weak_counterevidence_abs_max_u64",
        "weak_counterevidence_applied_abs_u64",
        "strong_counterevidence_abs_min_u64",
        "repair_independent_root_count_u64",
        "source_capacity_u64",
        "edge_capacity_u64",
        "history_policy",
        "online_tuning_policy",
    }
)
_CARE_FIELDS = frozenset(
    {
        "time_cost_ticks",
        "basic_care_supply_u64",
        "minimum_provider_action_u64",
        "minimum_provider_labor_u64",
        "provider_fatigue_u64",
        "rescue_risk_modulus_u64",
        "rescue_risk_threshold_u64",
        "rescue_risk_injury_u64",
        "rescue_risk_pain_u64",
        "failed_attempt_consumes_supply",
        "require_same_location",
        "require_alive",
        "require_prior_rest",
        "require_target_injury",
        "request_visibility_policy",
        "opportunity_cost_policy",
        "allowed_operations",
    }
)
_SOURCE_FIELDS = frozenset(
    {
        "schema_version",
        "source_id",
        "owner_actor_id",
        "target_actor_id",
        "stage",
        "root_source_id",
        "evidence_event_ids",
        "observed_outcome",
        "domain",
        "payload_commitment_sha256",
    }
)
_ATTRIBUTION_FIELDS = frozenset(
    {
        "schema_version",
        "attribution_id",
        "owner_actor_id",
        "target_actor_id",
        "dimension",
        "domain",
        "interpretation",
        "source_event_id",
        "root_source_id",
        "delta_i64",
        "strength_u64",
    }
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _non_empty_string(value: Any, label: str) -> str:
    _require(isinstance(value, str) and bool(value), f"{label} must be a non-empty string")
    return value


def _integer(value: Any, label: str) -> int:
    _require(
        isinstance(value, int) and not isinstance(value, bool),
        f"{label} must be an integer",
    )
    return value


def _u64(value: Any, label: str) -> int:
    parsed = _integer(value, label)
    _require(parsed >= 0, f"{label} cannot be negative")
    return parsed


def _unique_strings(value: Any, label: str, *, allow_empty: bool = False) -> list[str]:
    _require(
        isinstance(value, list)
        and (allow_empty or bool(value))
        and all(isinstance(item, str) and bool(item) for item in value)
        and len(value) == len(set(value)),
        f"{label} must be a unique string list",
    )
    return list(value)


def _validate_preregistration(value: Mapping[str, Any]) -> None:
    _require(
        isinstance(value, Mapping) and set(value) == _PREREGISTRATION_FIELDS,
        "relation preregistration fields must be exact",
    )
    _require(value["mode"] in _ALLOWED_MODES, "relation mode is invalid")
    _non_empty_string(value["fixture_set_id"], "relation fixture set ID")
    seeds = value["seeds"]
    _require(
        isinstance(seeds, list)
        and bool(seeds)
        and len(seeds) == len(set(seeds))
        and all(isinstance(seed, int) and not isinstance(seed, bool) and seed > 0 for seed in seeds),
        "relation preregistration seeds are invalid",
    )
    _require(
        _u64(value["observation_window_ticks"], "relation observation window") > 0,
        "relation observation window must be positive",
    )
    _u64(value["tolerance_u64"], "relation tolerance")
    _non_empty_string(value["stop_rule"], "relation stop rule")


def _validate_pack_values(pack_kind: str, values: Mapping[str, Any]) -> None:
    _require(isinstance(values, Mapping), "relation pack values must be a mapping")
    if pack_kind == PACK_KIND_INTEGRATION:
        _require(set(values) == _INTEGRATION_FIELDS, "relation integration fields must be exact")
        refs = values["upstream_learning_pack_refs"]
        _require(
            isinstance(refs, Mapping)
            and bool(refs)
            and all(isinstance(ref, Mapping) and set(ref) == _PACK_REF_FIELDS for ref in refs.values()),
            "relation upstream learning pack refs are invalid",
        )
        expected = {
            "legacy_relation_migration": "disabled",
            "frozen_agency_policy": "m4a-feasibility-and-settlement-remain-authoritative",
            "frozen_learning_policy": "m5-rules-remain-actor-private-input-only",
            "frozen_body_resource_policy": "settled-world-facts-only",
            "reserved_dimension_write_policy": "forbidden-fail-closed",
            "reputation_state_policy": "forbidden-read-projection-only",
        }
        _require(
            all(values[field] == expected_value for field, expected_value in expected.items()),
            "relation integration policy is invalid",
        )
        return
    if pack_kind == PACK_KIND_EVIDENCE_UPDATE:
        _require(set(values) == _EVIDENCE_UPDATE_FIELDS, "relation evidence-update fields must be exact")
        _require(
            set(_unique_strings(values["writable_dimensions"], "writable_dimensions"))
            == set(ACTIVE_RELATION_DIMENSIONS),
            "writable_dimensions must equal the approved M6 dimensions",
        )
        _require(
            set(_unique_strings(values["reserved_dimensions"], "reserved_dimensions"))
            == set(RESERVED_RELATION_DIMENSIONS),
            "reserved_dimensions must equal the frozen M7 dimensions",
        )
        _require(
            not (set(values["writable_dimensions"]) & set(values["reserved_dimensions"])),
            "writable_dimensions cannot include a reserved dimension",
        )
        _require(
            set(_unique_strings(values["trust_domains"], "trust_domains")) == set(TRUST_DOMAINS),
            "trust_domains must equal the preregistered domains",
        )
        _require(
            set(_unique_strings(values["source_stages"], "source_stages")) == set(SOURCE_STAGES),
            "source_stages must equal the preregistered stages",
        )
        expected_policies = {
            "root_independence_policy": "distinct-root-evidence-only",
            "unobserved_policy": "no-private-update-and-no-public-reputation",
            "attribution_policy": "owner-believed-version-never-settled-intent",
        }
        _require(
            all(values[field] == expected for field, expected in expected_policies.items()),
            "relation evidence policy is invalid",
        )
        deltas = values["update_deltas_i64"]
        _require(
            isinstance(deltas, Mapping)
            and set(deltas) == set(ACTIVE_RELATION_DIMENSIONS)
            and all(
                isinstance(by_outcome, Mapping)
                and bool(by_outcome)
                and all(
                    isinstance(delta, int) and not isinstance(delta, bool)
                    for delta in by_outcome.values()
                )
                for by_outcome in deltas.values()
            ),
            "relation update_deltas_i64 must be explicit per dimension",
        )
        minimum = _integer(values["estimate_min_i64"], "relation estimate minimum")
        maximum = _integer(values["estimate_max_i64"], "relation estimate maximum")
        cap = _u64(values["per_event_abs_cap_u64"], "relation per-event cap")
        _require(minimum < 0 < maximum and cap > 0, "relation estimate bounds are invalid")
        _require(
            all(abs(delta) <= cap for by_outcome in deltas.values() for delta in by_outcome.values()),
            "relation update delta exceeds per-event cap",
        )
        return
    if pack_kind == PACK_KIND_LIFECYCLE_HYSTERESIS:
        _require(set(values) == _LIFECYCLE_FIELDS, "relation lifecycle fields must be exact")
        for field in (
            "decay_interval_ticks",
            "decay_delta_u64",
            "anchor_threshold_abs_u64",
            "weak_counterevidence_abs_max_u64",
            "weak_counterevidence_applied_abs_u64",
            "strong_counterevidence_abs_min_u64",
            "repair_independent_root_count_u64",
            "source_capacity_u64",
            "edge_capacity_u64",
        ):
            _require(_u64(values[field], f"relation {field}") > 0, f"relation {field} must be positive")
        _require(values["decay_toward"] == "zero", "relation decay must tend toward zero")
        _require(
            values["weak_counterevidence_abs_max_u64"]
            < values["strong_counterevidence_abs_min_u64"],
            "relation hysteresis thresholds overlap",
        )
        _require(
            values["weak_counterevidence_applied_abs_u64"]
            <= values["weak_counterevidence_abs_max_u64"],
            "relation weak counterevidence application is invalid",
        )
        _require(values["history_policy"] == "append-only", "relation history must be append-only")
        _require(
            values["online_tuning_policy"]
            == "forbidden-no-story-recognizer-or-acceptance-feedback",
            "relation online tuning policy is invalid",
        )
        return
    _require(pack_kind == PACK_KIND_CARE_ACTION_COST, "relation pack kind is invalid")
    _require(set(values) == _CARE_FIELDS, "care action-cost fields must be exact")
    for field in (
        "time_cost_ticks",
        "basic_care_supply_u64",
        "minimum_provider_action_u64",
        "minimum_provider_labor_u64",
        "provider_fatigue_u64",
        "rescue_risk_modulus_u64",
        "rescue_risk_injury_u64",
        "rescue_risk_pain_u64",
    ):
        _require(_u64(values[field], f"care {field}") > 0, f"care {field} must be positive")
    threshold = _u64(values["rescue_risk_threshold_u64"], "care rescue risk threshold")
    _require(threshold < values["rescue_risk_modulus_u64"], "care rescue risk threshold is invalid")
    for field in (
        "failed_attempt_consumes_supply",
        "require_same_location",
        "require_alive",
        "require_prior_rest",
        "require_target_injury",
    ):
        _require(isinstance(values[field], bool), f"care {field} must be boolean")
    _require(
        values["request_visibility_policy"] == "local-observers-only",
        "care request visibility policy is invalid",
    )
    _require(
        values["opportunity_cost_policy"] == "one-main-action-no-second-role",
        "care opportunity-cost policy is invalid",
    )
    _require(
        set(_unique_strings(values["allowed_operations"], "care allowed_operations"))
        == {"request_care", "provide_basic_care", "transfer_resource", "approach_actor", "avoid_actor"},
        "care allowed operations differ from M6 scope",
    )


def build_resident_relation_parameter_pack(
    *,
    pack_kind: str,
    pack_id: str,
    pack_version: str,
    owner: str,
    status: str,
    source: str,
    preregistration: Mapping[str, Any],
    values: Mapping[str, Any],
) -> dict[str, Any]:
    _require(pack_kind in PACK_KINDS, "relation pack kind is invalid")
    _non_empty_string(pack_id, "relation pack ID")
    _non_empty_string(pack_version, "relation pack version")
    _non_empty_string(owner, "relation pack owner")
    _non_empty_string(source, "relation pack source")
    _require(status in _ALLOWED_STATUSES, "relation pack status is invalid")
    _validate_preregistration(preregistration)
    _validate_pack_values(pack_kind, values)
    pack = {
        "schema_version": RESIDENT_RELATION_PARAMETER_PACK_SCHEMA_VERSION,
        "pack_kind": pack_kind,
        "pack_id": pack_id,
        "pack_version": pack_version,
        "packet_id": RESIDENT_RELATION_PACKET_ID,
        "owner": owner,
        "status": status,
        "source": source,
        "preregistration": deepcopy(dict(preregistration)),
        "values": deepcopy(dict(values)),
    }
    pack["content_sha256"] = sha256_json(pack)
    return pack


def pack_ref(pack: Mapping[str, Any]) -> dict[str, str]:
    return {
        "pack_kind": str(pack["pack_kind"]),
        "pack_id": str(pack["pack_id"]),
        "pack_version": str(pack["pack_version"]),
        "packet_id": str(pack["packet_id"]),
    }


def _resolve_pack(contract: Mapping[str, Any], pack_kind: str) -> dict[str, Any]:
    ref = contract["execution"]["pack_refs"][pack_kind]
    registry = contract["parameter_registries"][pack_kind]
    matches = [pack for pack in registry["packs"] if pack_ref(pack) == ref]
    _require(len(matches) == 1, f"relation {pack_kind} execution pack must resolve exactly once")
    return deepcopy(matches[0])


def resolve_resident_relation_packs(contract: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    return {kind: _resolve_pack(contract, kind) for kind in PACK_KINDS}


def validate_resident_relation_contract(contract: Mapping[str, Any], *, config_seed: int) -> None:
    _require(
        isinstance(contract, Mapping) and set(contract) == _CONTRACT_FIELDS,
        "resident relation contract fields must be exact",
    )
    _require(
        contract["schema_version"] == RESIDENT_RELATION_CONTRACT_SCHEMA_VERSION
        and contract["implementation_status"] == RESIDENT_RELATION_IMPLEMENTATION_STATUS,
        "resident relation contract identity is invalid",
    )
    _require(
        contract["state_schema_version"] == RESIDENT_RELATION_ECOSYSTEM_STATE_SCHEMA_VERSION
        and contract["event_schema_version"] == RESIDENT_RELATION_EVENT_SCHEMA_VERSION
        and contract["projection_schema_version"] == RESIDENT_RELATION_PROJECTION_SCHEMA_VERSION,
        "resident relation outer schema versions are invalid",
    )
    registries = contract["parameter_registries"]
    _require(
        isinstance(registries, Mapping) and set(registries) == set(PACK_KINDS),
        "resident relation registries must cover four responsibilities",
    )
    for kind, registry in registries.items():
        _require(
            isinstance(registry, Mapping) and set(registry) == _REGISTRY_FIELDS,
            "relation registry fields must be exact",
        )
        _require(
            registry["schema_version"] == RESIDENT_RELATION_PARAMETER_REGISTRY_SCHEMA_VERSION
            and registry["pack_kind"] == kind,
            "relation registry identity is invalid",
        )
        packs = registry["packs"]
        _require(isinstance(packs, list) and bool(packs), "relation registry is empty")
        for pack in packs:
            _require(
                isinstance(pack, Mapping) and set(pack) == _PACK_FIELDS,
                "relation pack fields must be exact",
            )
            _require(
                pack["schema_version"] == RESIDENT_RELATION_PARAMETER_PACK_SCHEMA_VERSION
                and pack["pack_kind"] == kind
                and pack["packet_id"] == RESIDENT_RELATION_PACKET_ID
                and pack["status"] in _ALLOWED_STATUSES,
                "relation pack identity is invalid",
            )
            _validate_preregistration(pack["preregistration"])
            _validate_pack_values(kind, pack["values"])
            content = {key: deepcopy(pack[key]) for key in pack if key != "content_sha256"}
            _require(
                isinstance(pack["content_sha256"], str)
                and _SHA256_PATTERN.fullmatch(pack["content_sha256"]) is not None
                and pack["content_sha256"] == sha256_json(content),
                "relation pack content hash is invalid",
            )
    execution = contract["execution"]
    _require(
        isinstance(execution, Mapping) and set(execution) == _EXECUTION_FIELDS,
        "relation execution fields must be exact",
    )
    _require(
        execution["schema_version"] == RESIDENT_RELATION_EXECUTION_SCHEMA_VERSION
        and execution["mode"] in _ALLOWED_MODES,
        "relation execution identity is invalid",
    )
    _require(
        isinstance(config_seed, int)
        and not isinstance(config_seed, bool)
        and config_seed > 0
        and isinstance(execution["seed"], int)
        and not isinstance(execution["seed"], bool)
        and execution["seed"] > 0,
        "relation seeds must be explicit positive integers",
    )
    _require(
        isinstance(execution["pack_refs"], Mapping)
        and set(execution["pack_refs"]) == set(PACK_KINDS)
        and all(
            isinstance(ref, Mapping) and set(ref) == _PACK_REF_FIELDS
            for ref in execution["pack_refs"].values()
        ),
        "relation execution pack refs are invalid",
    )
    selected = resolve_resident_relation_packs(contract)
    for kind, pack in selected.items():
        prereg = pack["preregistration"]
        _require(
            prereg["mode"] == execution["mode"]
            and prereg["fixture_set_id"] == execution["fixture_set_id"]
            and execution["seed"] in prereg["seeds"]
            and prereg["observation_window_ticks"] == execution["observation_window_ticks"]
            and prereg["tolerance_u64"] == execution["tolerance_u64"]
            and prereg["stop_rule"] == execution["stop_rule"],
            f"relation {kind} preregistration differs from execution",
        )
        expected_status = (
            PARAMETER_STATUS_CALIBRATION_ONLY
            if execution["mode"] == CALIBRATION_MODE
            else PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT
        )
        _require(pack["status"] == expected_status, "relation pack status differs from execution mode")


def build_resident_relation_contract(
    *,
    registries: Mapping[str, Sequence[Mapping[str, Any]]],
    execution: Mapping[str, Any],
    config_seed: int,
) -> dict[str, Any]:
    contract = {
        "schema_version": RESIDENT_RELATION_CONTRACT_SCHEMA_VERSION,
        "implementation_status": RESIDENT_RELATION_IMPLEMENTATION_STATUS,
        "state_schema_version": RESIDENT_RELATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
        "event_schema_version": RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
        "projection_schema_version": RESIDENT_RELATION_PROJECTION_SCHEMA_VERSION,
        "parameter_registries": {
            kind: {
                "schema_version": RESIDENT_RELATION_PARAMETER_REGISTRY_SCHEMA_VERSION,
                "pack_kind": kind,
                "packs": [deepcopy(dict(pack)) for pack in registries[kind]],
            }
            for kind in PACK_KINDS
        },
        "execution": deepcopy(dict(execution)),
    }
    validate_resident_relation_contract(contract, config_seed=config_seed)
    return contract


def initial_relation_actor_state() -> dict[str, Any]:
    return {
        "schema_version": RESIDENT_RELATION_ACTOR_STATE_SCHEMA_VERSION,
        "edges": {},
        "sources": {},
        "attributions": {},
        "history": [],
        "processed_evidence_event_ids": [],
    }


def validate_relation_source(value: Mapping[str, Any]) -> dict[str, Any]:
    _require(isinstance(value, Mapping) and set(value) == _SOURCE_FIELDS, "relation source fields must be exact")
    _require(value["schema_version"] == RESIDENT_RELATION_SOURCE_SCHEMA_VERSION, "relation source schema is invalid")
    for field in ("source_id", "owner_actor_id", "target_actor_id", "root_source_id", "observed_outcome", "domain"):
        _non_empty_string(value[field], f"relation source {field}")
    _require(value["owner_actor_id"] != value["target_actor_id"], "relation source must target another actor")
    _require(value["stage"] in SOURCE_STAGES, "relation source stage is invalid")
    _unique_strings(value["evidence_event_ids"], "relation source evidence_event_ids")
    commitment = value["payload_commitment_sha256"]
    _require(
        isinstance(commitment, str) and _SHA256_PATTERN.fullmatch(commitment) is not None,
        "relation source payload commitment is invalid",
    )
    return deepcopy(dict(value))


def build_relation_source(
    *,
    source_id: str,
    owner_actor_id: str,
    target_actor_id: str,
    stage: str,
    root_source_id: str,
    evidence_event_ids: Sequence[str],
    observed_outcome: str,
    domain: str,
    payload: Mapping[str, Any],
) -> dict[str, Any]:
    source = {
        "schema_version": RESIDENT_RELATION_SOURCE_SCHEMA_VERSION,
        "source_id": source_id,
        "owner_actor_id": owner_actor_id,
        "target_actor_id": target_actor_id,
        "stage": stage,
        "root_source_id": root_source_id,
        "evidence_event_ids": list(evidence_event_ids),
        "observed_outcome": observed_outcome,
        "domain": domain,
        "payload_commitment_sha256": sha256_json(payload),
    }
    return validate_relation_source(source)


def validate_relation_attribution(value: Mapping[str, Any]) -> dict[str, Any]:
    _require(
        isinstance(value, Mapping) and set(value) == _ATTRIBUTION_FIELDS,
        "relation attribution fields must be exact",
    )
    _require(
        value["schema_version"] == RESIDENT_RELATION_ATTRIBUTION_SCHEMA_VERSION,
        "relation attribution schema is invalid",
    )
    for field in (
        "attribution_id",
        "owner_actor_id",
        "target_actor_id",
        "interpretation",
        "source_event_id",
        "root_source_id",
    ):
        _non_empty_string(value[field], f"relation attribution {field}")
    _require(value["owner_actor_id"] != value["target_actor_id"], "relation attribution must target another actor")
    _require(value["dimension"] in ACTIVE_RELATION_DIMENSIONS, "relation attribution dimension is not writable")
    domain = value["domain"]
    if value["dimension"] == RELATION_DIMENSION_TRUST_BY_DOMAIN:
        _require(domain in TRUST_DOMAINS, "relation attribution trust domain is invalid")
    elif value["dimension"] in {RELATION_DIMENSION_DEPENDENCY, RELATION_DIMENSION_RECOGNITION}:
        _non_empty_string(domain, "relation attribution domain")
    else:
        _require(domain is None, "relation attribution domain must be null for this dimension")
    _integer(value["delta_i64"], "relation attribution delta")
    _u64(value["strength_u64"], "relation attribution strength")
    return deepcopy(dict(value))


def build_relation_attribution(
    *,
    attribution_id: str,
    owner_actor_id: str,
    target_actor_id: str,
    dimension: str,
    domain: str | None,
    interpretation: str,
    source_event_id: str,
    root_source_id: str,
    delta_i64: int,
    strength_u64: int,
) -> dict[str, Any]:
    attribution = {
        "schema_version": RESIDENT_RELATION_ATTRIBUTION_SCHEMA_VERSION,
        "attribution_id": attribution_id,
        "owner_actor_id": owner_actor_id,
        "target_actor_id": target_actor_id,
        "dimension": dimension,
        "domain": domain,
        "interpretation": interpretation,
        "source_event_id": source_event_id,
        "root_source_id": root_source_id,
        "delta_i64": delta_i64,
        "strength_u64": strength_u64,
    }
    return validate_relation_attribution(attribution)


def relation_component_key(dimension: str, domain: str | None) -> str:
    _require(dimension in ACTIVE_RELATION_DIMENSIONS, "relation component dimension is not writable")
    if dimension in {RELATION_DIMENSION_CLOSENESS, RELATION_DIMENSION_RECIPROCITY}:
        _require(domain is None, "relation component domain must be null for this dimension")
        return dimension
    _non_empty_string(domain, "relation component domain")
    if dimension == RELATION_DIMENSION_TRUST_BY_DOMAIN:
        _require(domain in TRUST_DOMAINS, "relation component trust domain is invalid")
    return f"{dimension}:{domain}"


def apply_relation_delta(
    *,
    before_estimate_i64: int,
    attribution: Mapping[str, Any],
    evidence_pack: Mapping[str, Any],
    lifecycle_pack: Mapping[str, Any],
    prior_root_source_ids: Sequence[str],
) -> dict[str, Any]:
    """Apply one registered delta with bounded, source-aware hysteresis."""

    parsed = validate_relation_attribution(attribution)
    _validate_pack_values(PACK_KIND_EVIDENCE_UPDATE, evidence_pack["values"])
    _validate_pack_values(PACK_KIND_LIFECYCLE_HYSTERESIS, lifecycle_pack["values"])
    before = _integer(before_estimate_i64, "relation before estimate")
    update = evidence_pack["values"]
    lifecycle = lifecycle_pack["values"]
    _require(
        update["estimate_min_i64"] <= before <= update["estimate_max_i64"],
        "relation before estimate is outside registered bounds",
    )
    requested = parsed["delta_i64"]
    _require(
        abs(requested) <= update["per_event_abs_cap_u64"],
        "relation attribution delta exceeds per-event cap",
    )
    prior_roots = _unique_strings(
        list(prior_root_source_ids),
        "relation prior root sources",
        allow_empty=True,
    )
    independent_roots = sorted(set(prior_roots) | {parsed["root_source_id"]})
    applied = requested
    hysteresis_reason = "not-opposed-to-anchored-estimate"
    is_opposed = before != 0 and requested != 0 and (before > 0) != (requested > 0)
    is_anchored = abs(before) >= lifecycle["anchor_threshold_abs_u64"]
    if is_opposed and is_anchored:
        magnitude = abs(requested)
        if magnitude <= lifecycle["weak_counterevidence_abs_max_u64"]:
            applied_magnitude = min(
                magnitude,
                lifecycle["weak_counterevidence_applied_abs_u64"],
            )
            applied = applied_magnitude if requested > 0 else -applied_magnitude
            hysteresis_reason = "weak-counterevidence-damped"
        elif magnitude < lifecycle["strong_counterevidence_abs_min_u64"]:
            applied = 0
            hysteresis_reason = "intermediate-counterevidence-held"
        elif len(independent_roots) < lifecycle["repair_independent_root_count_u64"]:
            applied = 0
            hysteresis_reason = "strong-counterevidence-awaits-independent-root"
        else:
            hysteresis_reason = "strong-independent-counterevidence-applied"
    after = max(
        update["estimate_min_i64"],
        min(update["estimate_max_i64"], before + applied),
    )
    return {
        "before_estimate_i64": before,
        "requested_delta_i64": requested,
        "applied_delta_i64": after - before,
        "after_estimate_i64": after,
        "hysteresis_reason": hysteresis_reason,
        "independent_root_source_ids": independent_roots,
    }


def decay_relation_estimate(
    *, before_estimate_i64: int, lifecycle_pack: Mapping[str, Any]
) -> int:
    _validate_pack_values(PACK_KIND_LIFECYCLE_HYSTERESIS, lifecycle_pack["values"])
    before = _integer(before_estimate_i64, "relation decay before estimate")
    delta = lifecycle_pack["values"]["decay_delta_u64"]
    if before > 0:
        return max(0, before - delta)
    if before < 0:
        return min(0, before + delta)
    return 0


def build_care_candidate(
    *,
    provider_actor_id: str,
    target_actor_id: str,
    provider_account_id: str,
    relation_event_id: str,
    relation_component_key_value: str,
    relation_estimate_i64: int,
    care_pack: Mapping[str, Any],
    known_context: Mapping[str, Any],
) -> dict[str, Any] | None:
    """Build one relation-sourced care candidate without collapsing dimensions."""

    _validate_pack_values(PACK_KIND_CARE_ACTION_COST, care_pack["values"])
    _non_empty_string(provider_actor_id, "care provider")
    _non_empty_string(target_actor_id, "care target")
    _non_empty_string(provider_account_id, "care provider account")
    _non_empty_string(relation_event_id, "care relation event")
    _require(provider_actor_id != target_actor_id, "care must target another actor")
    _require(
        relation_component_key_value == "trust_by_domain:care_willingness",
        "care candidate requires the care_willingness trust component",
    )
    estimate = _integer(relation_estimate_i64, "care willingness estimate")
    if estimate <= 0:
        return None
    required_context = {
        "provider_location_id",
        "target_location_id",
        "target_alive",
        "target_injury_u64",
        "target_last_rest_tick",
        "current_tick",
        "provider_basic_care_u64",
        "provider_action_u64",
        "provider_labor_u64",
    }
    _require(
        isinstance(known_context, Mapping) and set(known_context) == required_context,
        "care candidate known context fields must be exact",
    )
    values = care_pack["values"]
    signature = f"care:{provider_actor_id}:{target_actor_id}:basic"
    blockers: list[str] = []
    if values["require_same_location"] and known_context["provider_location_id"] != known_context["target_location_id"]:
        blockers.append("known-target-not-local")
    if values["require_alive"] and known_context["target_alive"] is not True:
        blockers.append("known-target-not-alive")
    if values["require_target_injury"] and _u64(known_context["target_injury_u64"], "care target injury") == 0:
        blockers.append("known-target-not-injured")
    current_tick = _u64(known_context["current_tick"], "care current tick")
    if values["require_prior_rest"] and known_context["target_last_rest_tick"] != current_tick - 1:
        blockers.append("known-prior-rest-unmet")
    if _u64(known_context["provider_basic_care_u64"], "care provider supply") < values["basic_care_supply_u64"]:
        blockers.append("known-basic-care-supply-unavailable")
    if _u64(known_context["provider_action_u64"], "care provider action") < values["minimum_provider_action_u64"]:
        blockers.append("known-provider-action-unavailable")
    if _u64(known_context["provider_labor_u64"], "care provider labor") < values["minimum_provider_labor_u64"]:
        blockers.append("known-provider-labor-unavailable")
    candidate = {
        "signature": signature,
        "primitives": ["provide_local_basic_care"],
        "operation_intent": f"provide-basic-care-to-{target_actor_id}",
        "local_change": "consume-basic-care-and-attempt-injury-support",
        "expected_observable": "care-settled-success-or-failed-rescue",
        "target_actor_id": target_actor_id,
    }
    spec = {
        "operation": "provide_basic_care",
        "operation_domain": "relation_basic_care",
        "provider_actor_id": provider_actor_id,
        "target_actor_id": target_actor_id,
        "source_account_id": provider_account_id,
        "destination_account_id": "sink:consumed",
        "resource": "basic_care",
        "amount": values["basic_care_supply_u64"],
        "actual_duration_ticks": values["time_cost_ticks"],
        "relation_event_id": relation_event_id,
        "relation_component_key": relation_component_key_value,
        "care_pack_ref": pack_ref(care_pack),
    }
    assessment = {
        "status": "known_blocked" if blockers else "startable",
        "blocker_codes": sorted(blockers),
        "uncertainty_codes": [],
        "physical_commitment_sha256": sha256_json(spec),
    }
    comparison_evidence = {
        "progress_kind": "indirect",
        "time_to_effect_ticks": values["time_cost_ticks"],
        "reversibility": "partially_reversible",
        "risk_u64": values["rescue_risk_threshold_u64"],
        "uncertainty_u64": 0,
        "resource_opportunity_cost_u64": values["basic_care_supply_u64"] + values["time_cost_ticks"],
        "evidence_event_ids": [relation_event_id],
    }
    return {
        "candidate": candidate,
        "spec": spec,
        "origin": {
            "affordance_id": f"relation-care:{provider_actor_id}:{target_actor_id}",
            "knowledge_id": None,
            "source_event_id": relation_event_id,
            "certainty_u64": min(100, abs(estimate)),
            "contributing_goal_id": None,
            "reason": "directed-care-willingness-evidence",
        },
        "assessment": assessment,
        "comparison_evidence": comparison_evidence,
    }


def build_request_care_candidate(
    *,
    requester_actor_id: str,
    target_actor_id: str,
    relation_event_id: str,
    relation_component_key_value: str,
    relation_estimate_i64: int,
    care_pack: Mapping[str, Any],
    known_context: Mapping[str, Any],
) -> dict[str, Any] | None:
    """Build one directed, physically expressed request for basic care."""

    _validate_pack_values(PACK_KIND_CARE_ACTION_COST, care_pack["values"])
    _non_empty_string(requester_actor_id, "care requester")
    _non_empty_string(target_actor_id, "care request target")
    _non_empty_string(relation_event_id, "care request relation event")
    _require(requester_actor_id != target_actor_id, "care request must target another actor")
    _require(
        relation_component_key_value == "trust_by_domain:care_willingness",
        "care request requires the care_willingness trust component",
    )
    estimate = _integer(relation_estimate_i64, "care request willingness estimate")
    if estimate <= 0:
        return None
    required_context = {
        "requester_location_id",
        "target_location_id",
        "target_alive",
        "requester_injury_u64",
        "requester_action_u64",
    }
    _require(
        isinstance(known_context, Mapping) and set(known_context) == required_context,
        "care request known context fields must be exact",
    )
    values = care_pack["values"]
    blockers: list[str] = []
    if values["require_same_location"] and known_context["requester_location_id"] != known_context["target_location_id"]:
        blockers.append("known-request-target-not-local")
    if values["require_alive"] and known_context["target_alive"] is not True:
        blockers.append("known-request-target-not-alive")
    if _u64(known_context["requester_injury_u64"], "care requester injury") == 0:
        blockers.append("known-requester-not-injured")
    if _u64(known_context["requester_action_u64"], "care requester action") < values["minimum_provider_action_u64"]:
        blockers.append("known-requester-action-unavailable")
    signature = f"request-care:{requester_actor_id}:{target_actor_id}"
    spec = {
        "operation": "emit_signal",
        "operation_domain": "relation_care_request",
        "target_actor_id": target_actor_id,
        "physical_form": "three-short-stone-taps",
        "trace_tokens": ["directed-care-request", target_actor_id],
    }
    return {
        "candidate": {
            "signature": signature,
            "primitives": ["produce_local_directed_signal"],
            "operation_intent": f"request-basic-care-from-{target_actor_id}",
            "local_change": "create-directed-physical-care-request",
            "expected_observable": "care-request-signal-settled-or-rejected",
            "target_actor_id": target_actor_id,
        },
        "spec": spec,
        "origin": {
            "affordance_id": f"relation-request-care:{requester_actor_id}:{target_actor_id}",
            "knowledge_id": None,
            "source_event_id": relation_event_id,
            "certainty_u64": min(100, abs(estimate)),
            "contributing_goal_id": None,
            "reason": "directed-care-willingness-evidence",
        },
        "assessment": {
            "status": "known_blocked" if blockers else "startable",
            "blocker_codes": sorted(blockers),
            "uncertainty_codes": [],
            "physical_commitment_sha256": sha256_json(spec),
        },
        "comparison_evidence": {
            "progress_kind": "direct",
            "time_to_effect_ticks": values["time_cost_ticks"],
            "reversibility": "reversible",
            "risk_u64": 0,
            "uncertainty_u64": 0,
            "resource_opportunity_cost_u64": values["time_cost_ticks"],
            "evidence_event_ids": [relation_event_id],
        },
    }


def build_relation_resource_cooperation_candidate(
    *,
    provider_actor_id: str,
    target_actor_id: str,
    provider_account_id: str,
    target_account_id: str,
    relation_event_id: str,
    relation_component_key_value: str,
    relation_estimate_i64: int,
    care_pack: Mapping[str, Any],
    known_context: Mapping[str, Any],
) -> dict[str, Any] | None:
    """Build one concrete basic-care supply transfer from scoped trust evidence."""

    _validate_pack_values(PACK_KIND_CARE_ACTION_COST, care_pack["values"])
    for value, label in (
        (provider_actor_id, "cooperation provider"),
        (target_actor_id, "cooperation target"),
        (provider_account_id, "cooperation provider account"),
        (target_account_id, "cooperation target account"),
        (relation_event_id, "cooperation relation event"),
    ):
        _non_empty_string(value, label)
    _require(provider_actor_id != target_actor_id, "cooperation must target another actor")
    _require(
        relation_component_key_value == "trust_by_domain:resource_followthrough",
        "resource cooperation requires resource_followthrough trust",
    )
    estimate = _integer(relation_estimate_i64, "resource cooperation estimate")
    if estimate <= 0:
        return None
    required_context = {
        "provider_location_id",
        "target_location_id",
        "target_alive",
        "target_injury_u64",
        "provider_basic_care_u64",
        "provider_action_u64",
    }
    _require(
        isinstance(known_context, Mapping) and set(known_context) == required_context,
        "resource cooperation known context fields must be exact",
    )
    values = care_pack["values"]
    blockers: list[str] = []
    if values["require_same_location"] and known_context["provider_location_id"] != known_context["target_location_id"]:
        blockers.append("known-cooperation-target-not-local")
    if values["require_alive"] and known_context["target_alive"] is not True:
        blockers.append("known-cooperation-target-not-alive")
    if _u64(known_context["target_injury_u64"], "cooperation target injury") == 0:
        blockers.append("known-cooperation-target-not-injured")
    amount = values["basic_care_supply_u64"]
    if _u64(known_context["provider_basic_care_u64"], "cooperation provider supply") < amount:
        blockers.append("known-cooperation-supply-unavailable")
    if _u64(known_context["provider_action_u64"], "cooperation provider action") < values["minimum_provider_action_u64"]:
        blockers.append("known-cooperation-action-unavailable")
    signature = f"cooperate-care-supply:{provider_actor_id}:{target_actor_id}"
    spec = {
        "operation": "transfer_resource",
        "resource": "basic_care",
        "source_account_id": provider_account_id,
        "destination_account_id": target_account_id,
        "amount": amount,
        "target_actor_id": target_actor_id,
        "operation_domain": "relation_care_supply_cooperation",
        "relation_event_id": relation_event_id,
        "relation_component_key": relation_component_key_value,
    }
    return {
        "candidate": {
            "signature": signature,
            "primitives": ["transfer_owned_resource_to_reachable_actor"],
            "operation_intent": f"transfer-basic-care-to-{target_actor_id}",
            "local_change": "relocate-one-basic-care-supply",
            "expected_observable": "basic-care-supply-transfer-settled-or-rejected",
            "target_actor_id": target_actor_id,
        },
        "spec": spec,
        "origin": {
            "affordance_id": f"relation-care-supply:{provider_actor_id}:{target_actor_id}",
            "knowledge_id": None,
            "source_event_id": relation_event_id,
            "certainty_u64": min(100, abs(estimate)),
            "contributing_goal_id": None,
            "reason": "directed-resource-followthrough-evidence",
        },
        "assessment": {
            "status": "known_blocked" if blockers else "startable",
            "blocker_codes": sorted(blockers),
            "uncertainty_codes": [],
            "physical_commitment_sha256": sha256_json(spec),
        },
        "comparison_evidence": {
            "progress_kind": "direct",
            "time_to_effect_ticks": values["time_cost_ticks"],
            "reversibility": "reversible",
            "risk_u64": 0,
            "uncertainty_u64": 0,
            "resource_opportunity_cost_u64": amount + values["time_cost_ticks"],
            "evidence_event_ids": [relation_event_id],
        },
    }


def build_relation_avoid_candidate(
    *,
    actor_id: str,
    target_actor_id: str,
    from_location_id: str,
    to_location_id: str,
    relation_event_id: str,
    relation_component_key_value: str,
    relation_estimate_i64: int,
    care_pack: Mapping[str, Any],
    known_context: Mapping[str, Any],
) -> dict[str, Any] | None:
    """Build nonviolent avoidance from scoped low trust and a known adjacent route."""

    _validate_pack_values(PACK_KIND_CARE_ACTION_COST, care_pack["values"])
    for value, label in (
        (actor_id, "avoid actor"),
        (target_actor_id, "avoid target"),
        (from_location_id, "avoid origin"),
        (to_location_id, "avoid destination"),
        (relation_event_id, "avoid relation event"),
    ):
        _non_empty_string(value, label)
    _require(actor_id != target_actor_id, "avoidance must name another actor")
    _require(
        relation_component_key_value == "trust_by_domain:care_willingness",
        "M6 avoidance requires matching care_willingness failure history",
    )
    estimate = _integer(relation_estimate_i64, "avoid relation estimate")
    if estimate >= 0:
        return None
    required_context = {
        "known_target_location_id",
        "own_location_id",
        "known_neighbor_ids",
        "movement_work_u64",
    }
    _require(
        isinstance(known_context, Mapping) and set(known_context) == required_context,
        "avoid known context fields must be exact",
    )
    blockers: list[str] = []
    if known_context["known_target_location_id"] != known_context["own_location_id"]:
        blockers.append("known-target-not-in-current-context")
    neighbors = _unique_strings(known_context["known_neighbor_ids"], "avoid known neighbors", allow_empty=True)
    if to_location_id not in neighbors or from_location_id != known_context["own_location_id"]:
        blockers.append("known-avoid-route-not-adjacent")
    if _u64(known_context["movement_work_u64"], "avoid movement work") == 0:
        blockers.append("known-avoid-movement-unavailable")
    spec = {
        "operation": "move",
        "from_location_id": from_location_id,
        "to_location_id": to_location_id,
        "target_actor_id": actor_id,
    }
    signature = f"avoid:{actor_id}:{target_actor_id}:to:{to_location_id}"
    return {
        "candidate": {
            "signature": signature,
            "primitives": ["move_along_known_adjacent_route"],
            "operation_intent": f"leave-context-of-{target_actor_id}",
            "local_change": f"move-to-{to_location_id}",
            "expected_observable": "movement-progress-settled-or-rejected",
            "target_actor_id": actor_id,
        },
        "spec": spec,
        "origin": {
            "affordance_id": f"relation-avoid:{actor_id}:{target_actor_id}:{to_location_id}",
            "knowledge_id": None,
            "source_event_id": relation_event_id,
            "certainty_u64": min(100, abs(estimate)),
            "contributing_goal_id": None,
            "reason": "directed-domain-failure-evidence-with-known-route",
        },
        "assessment": {
            "status": "known_blocked" if blockers else "startable",
            "blocker_codes": sorted(blockers),
            "uncertainty_codes": [],
            "physical_commitment_sha256": sha256_json(spec),
        },
        "comparison_evidence": {
            "progress_kind": "direct",
            "time_to_effect_ticks": care_pack["values"]["time_cost_ticks"],
            "reversibility": "reversible",
            "risk_u64": 0,
            "uncertainty_u64": 0,
            "resource_opportunity_cost_u64": care_pack["values"]["time_cost_ticks"],
            "evidence_event_ids": [relation_event_id],
        },
    }


def build_care_fact(
    *,
    seed: int,
    tick: int,
    provider_actor_id: str,
    target_actor_id: str,
    location_id: str,
    source_account_id: str,
    source_before_u64: int,
    destination_account_id: str,
    destination_before_u64: int,
    provider_channels: Mapping[str, int],
    target_channels: Mapping[str, int],
    body_operation_values: Mapping[str, int],
    body_channel_max_u64: int,
    care_pack: Mapping[str, Any],
    relation_event_id: str,
) -> dict[str, Any]:
    """Settle supply, support, rescue risk, and opportunity cost in one fact."""

    _validate_pack_values(PACK_KIND_CARE_ACTION_COST, care_pack["values"])
    values = care_pack["values"]
    amount = values["basic_care_supply_u64"]
    source_before = _u64(source_before_u64, "care source before")
    destination_before = _u64(
        destination_before_u64, "care destination before"
    )
    _require(source_before >= amount, "care source supply is insufficient")
    _require(
        destination_account_id == "sink:consumed",
        "care destination must be the named consumed sink",
    )
    draw = keyed_u64(seed, "resident-care-risk", tick, provider_actor_id, target_actor_id) % values["rescue_risk_modulus_u64"]
    failed = draw < values["rescue_risk_threshold_u64"]
    target_before = {
        "injury_u64": _u64(target_channels["injury_u64"], "care target injury"),
        "pain_u64": _u64(target_channels["pain_u64"], "care target pain"),
    }
    provider_before = {
        "fatigue_u64": _u64(provider_channels["fatigue_u64"], "care provider fatigue"),
        "injury_u64": _u64(provider_channels["injury_u64"], "care provider injury"),
        "pain_u64": _u64(provider_channels["pain_u64"], "care provider pain"),
    }
    target_after = deepcopy(target_before)
    if not failed:
        target_after["injury_u64"] = max(
            0,
            target_before["injury_u64"]
            - _u64(body_operation_values["care_injury_recovery_u64"], "care injury recovery"),
        )
        target_after["pain_u64"] = max(
            0,
            target_before["pain_u64"]
            - _u64(body_operation_values["care_pain_recovery_u64"], "care pain recovery"),
        )
    provider_after = deepcopy(provider_before)
    provider_after["fatigue_u64"] = min(
        body_channel_max_u64,
        provider_before["fatigue_u64"] + values["provider_fatigue_u64"],
    )
    if failed:
        provider_after["injury_u64"] = min(
            body_channel_max_u64,
            provider_before["injury_u64"] + values["rescue_risk_injury_u64"],
        )
        provider_after["pain_u64"] = min(
            body_channel_max_u64,
            provider_before["pain_u64"] + values["rescue_risk_pain_u64"],
        )
    return {
        "schema_version": RESIDENT_CARE_FACT_SCHEMA_VERSION,
        "provider_actor_id": provider_actor_id,
        "target_actor_id": target_actor_id,
        "location_id": location_id,
        "status": "FAILED_RESCUE" if failed else "COMPLETED",
        "failure_reason": "registered-rescue-risk" if failed else None,
        "risk_draw_u64": draw,
        "risk_modulus_u64": values["rescue_risk_modulus_u64"],
        "risk_threshold_u64": values["rescue_risk_threshold_u64"],
        "source_account_id": source_account_id,
        "destination_account_id": destination_account_id,
        "resource": "basic_care",
        "source_before_u64": source_before,
        "source_after_u64": source_before - amount,
        "destination_before_u64": destination_before,
        "destination_after_u64": destination_before + amount,
        "amount_u64": amount,
        "provider_channels_before": provider_before,
        "provider_channels_after": provider_after,
        "target_channels_before": target_before,
        "target_channels_after": target_after,
        "actual_duration_ticks": values["time_cost_ticks"],
        "opportunity_cost_policy": values["opportunity_cost_policy"],
        "relation_event_id": relation_event_id,
        "care_pack_ref": pack_ref(care_pack),
    }


def build_relation_read_projection(
    *,
    audience_actor_id: str,
    actor_relation_state: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    recognizer_enabled: bool = False,
) -> dict[str, Any]:
    """Build an audience-scoped read draft; it never writes reputation state."""

    _non_empty_string(audience_actor_id, "relation read audience")
    _require(isinstance(actor_relation_state, Mapping), "relation read actor state is invalid")
    observation_ids_by_fact: dict[str, list[str]] = {}
    for event in events:
        if (
            event.get("kind") != "observation_recorded"
            or event.get("scope") != "private"
            or event.get("owner_actor_id") != audience_actor_id
        ):
            continue
        for fact_id in event.get("payload", {}).get("observed_event_ids", []):
            observation_ids_by_fact.setdefault(fact_id, []).append(event["event_id"])
    reputation: dict[str, dict[str, Any]] = {}
    for event in events:
        if event.get("kind") != "resident_care_settled":
            continue
        observation_ids = observation_ids_by_fact.get(event.get("event_id"), [])
        if not observation_ids:
            continue
        payload = event.get("payload", {})
        target_id = payload.get("provider_actor_id")
        if not isinstance(target_id, str) or not target_id:
            continue
        record = reputation.setdefault(
            target_id,
            {
                "target_actor_id": target_id,
                "domain": "care_effectiveness",
                "observed_completed_u64": 0,
                "observed_failed_rescue_u64": 0,
                "source_event_ids": [],
                "observation_event_ids": [],
            },
        )
        if payload.get("status") == "COMPLETED":
            record["observed_completed_u64"] += 1
        elif payload.get("status") == "FAILED_RESCUE":
            record["observed_failed_rescue_u64"] += 1
        record["source_event_ids"].append(event["event_id"])
        record["observation_event_ids"].extend(observation_ids)
    directed_edges = []
    for target_actor_id, edge in sorted(actor_relation_state.get("edges", {}).items()):
        directed_edges.append(
            {
                "owner_actor_id": audience_actor_id,
                "target_actor_id": target_actor_id,
                "components": [
                    {
                        "component_key": component["component_key"],
                        "dimension": component["dimension"],
                        "domain": component["domain"],
                        "estimate_i64": component["estimate_i64"],
                        "source_event_ids": deepcopy(component["source_event_ids"]),
                        "attribution_event_ids": deepcopy(
                            component["attribution_event_ids"]
                        ),
                    }
                    for _, component in sorted(edge["components"].items())
                ],
            }
        )
    return {
        "schema_version": RESIDENT_RELATION_PROJECTION_SCHEMA_VERSION,
        "contract_status": "DRAFT_NOT_RUNTIME_API",
        "audience_actor_id": audience_actor_id,
        "recognizer_enabled": bool(recognizer_enabled),
        "recognizer_write_authority": False,
        "directed_edges": directed_edges,
        "reputation_projections": [reputation[key] for key in sorted(reputation)],
    }


__all__ = [
    "ACTIVE_RELATION_DIMENSIONS",
    "PACK_KIND_CARE_ACTION_COST",
    "PACK_KIND_EVIDENCE_UPDATE",
    "PACK_KIND_INTEGRATION",
    "PACK_KIND_LIFECYCLE_HYSTERESIS",
    "PACK_KINDS",
    "RESERVED_RELATION_DIMENSIONS",
    "RESIDENT_RELATION_ACTOR_STATE_SCHEMA_VERSION",
    "RESIDENT_CARE_FACT_SCHEMA_VERSION",
    "RESIDENT_CARE_FACT_SCHEMA_VERSION_V1",
    "RESIDENT_RELATION_CONFIG_SCHEMA_VERSION",
    "RESIDENT_RELATION_CONTRACT_SCHEMA_VERSION",
    "RESIDENT_RELATION_ECOSYSTEM_STATE_SCHEMA_VERSION",
    "RESIDENT_RELATION_EVENT_SCHEMA_VERSION",
    "RESIDENT_RELATION_EXECUTION_SCHEMA_VERSION",
    "RESIDENT_RELATION_IMPLEMENTATION_STATUS",
    "RESIDENT_RELATION_PROJECTION_SCHEMA_VERSION",
    "RESIDENT_RELATION_SOURCE_SCHEMA_VERSION",
    "SOURCE_ATTRIBUTION_CORRECTION",
    "SOURCE_DIRECT_INTERACTION",
    "SOURCE_EXPRESSION_OR_RECORD",
    "SOURCE_OBSERVED_INTERACTION",
    "SOURCE_STAGES",
    "TRUST_DOMAINS",
    "build_relation_attribution",
    "build_care_candidate",
    "build_relation_avoid_candidate",
    "build_relation_resource_cooperation_candidate",
    "build_request_care_candidate",
    "build_care_fact",
    "build_relation_read_projection",
    "build_relation_source",
    "build_resident_relation_contract",
    "build_resident_relation_parameter_pack",
    "apply_relation_delta",
    "decay_relation_estimate",
    "initial_relation_actor_state",
    "pack_ref",
    "relation_component_key",
    "resolve_resident_relation_packs",
    "validate_relation_attribution",
    "validate_relation_source",
    "validate_resident_relation_contract",
]
