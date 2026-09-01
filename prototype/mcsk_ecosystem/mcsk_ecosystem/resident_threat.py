"""Packet 7A threat, attack-contact, fear, and coercion reference contract.

The module deliberately keeps authority split across private intent and
interpretation, ordinary action attempts, public contact/resource/body facts,
and actor-private observation/attribution.  A signal is never a resource
transfer, a displayed capability is never a fear write, and attack contact is
not resource seizure.  M7B recognition and group semantics are outside this
module.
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


RESIDENT_THREAT_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v11"
RESIDENT_THREAT_ECOSYSTEM_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v11"
RESIDENT_THREAT_EVENT_SCHEMA_VERSION = "mcsk-ecosystem-event-v9"
RESIDENT_THREAT_PROJECTION_SCHEMA_VERSION = "mcsk-resident-action-evidence-v8-draft"
M7_SHARED_SOCIAL_EVIDENCE_SCHEMA_VERSION = "mcsk-resident-social-evidence-v1-draft"

RESIDENT_THREAT_CONTRACT_SCHEMA_VERSION = "mcsk-resident-threat-config-v1"
RESIDENT_THREAT_PARAMETER_PACK_SCHEMA_VERSION = "mcsk-resident-threat-parameter-pack-v1"
RESIDENT_THREAT_PARAMETER_REGISTRY_SCHEMA_VERSION = "mcsk-resident-threat-parameter-registry-v1"
RESIDENT_THREAT_EXECUTION_SCHEMA_VERSION = "mcsk-resident-threat-execution-v1"
RESIDENT_THREAT_STATE_SCHEMA_VERSION = "mcsk-resident-threat-state-v1"
RESIDENT_THREAT_ACTOR_STATE_SCHEMA_VERSION = "mcsk-resident-threat-actor-state-v1"
RESIDENT_THREAT_INTENT_SCHEMA_VERSION = "mcsk-resident-threat-intent-v1"
RESIDENT_THREAT_INTERPRETATION_SCHEMA_VERSION = "mcsk-resident-threat-interpretation-v1"
RESIDENT_THREAT_OBSERVATION_SCHEMA_VERSION = "mcsk-resident-threat-observation-v1"
RESIDENT_THREAT_ATTRIBUTION_SCHEMA_VERSION = "mcsk-resident-threat-attribution-v1"
RESIDENT_THREAT_EDGE_SCHEMA_VERSION = "mcsk-resident-threat-edge-v1"
RESIDENT_THREAT_CONTACT_FACT_SCHEMA_VERSION = "mcsk-resident-attack-contact-fact-v1"
RESIDENT_THREAT_RESPONSE_FACT_SCHEMA_VERSION = "mcsk-resident-threat-response-fact-v1"
RESIDENT_THREAT_IMPLEMENTATION_STATUS = "M7A_REFERENCE_ONLY"
RESIDENT_THREAT_PACKET_ID = "M7A"

PACK_KIND_INTEGRATION = "threat_m6_integration"
PACK_KIND_INTERPRETATION = "threat_interpretation"
PACK_KIND_RESPONSE_OPTIONS = "threat_response_options"
PACK_KIND_CONTACT = "attack_contact_settlement"
PACK_KIND_ATTRIBUTION = "fear_attribution_lifecycle"
PACK_KINDS = frozenset(
    {
        PACK_KIND_INTEGRATION,
        PACK_KIND_INTERPRETATION,
        PACK_KIND_RESPONSE_OPTIONS,
        PACK_KIND_CONTACT,
        PACK_KIND_ATTRIBUTION,
    }
)

DIMENSION_FEAR = "fear_and_expected_harm"
DIMENSION_GRIEVANCE = "grievance_or_hostility"
DIMENSION_OBEDIENCE = "concrete_obedience_and_resistance_history"
THREAT_DIMENSIONS = frozenset({DIMENSION_FEAR, DIMENSION_GRIEVANCE, DIMENSION_OBEDIENCE})

CONTACT_HIT = "HIT"
CONTACT_MISSED = "MISSED"
CONTACT_EVADED = "EVADED"
CONTACT_BLOCKED = "BLOCKED"
CONTACT_OUTCOMES = frozenset({CONTACT_HIT, CONTACT_MISSED, CONTACT_EVADED, CONTACT_BLOCKED})

RESPONSE_NEGOTIATE = "negotiate"
RESPONSE_COMPLY = "comply"
RESPONSE_DECEIVE = "deceive"
RESPONSE_FLEE = "flee"
RESPONSE_SEEK_HELP = "seek_help"
RESPONSE_RESIST = "resist"
RESPONSE_COUNTERATTACK = "counterattack"
THREAT_RESPONSE_OPTIONS = (
    RESPONSE_NEGOTIATE,
    RESPONSE_COMPLY,
    RESPONSE_DECEIVE,
    RESPONSE_FLEE,
    RESPONSE_SEEK_HELP,
    RESPONSE_RESIST,
    RESPONSE_COUNTERATTACK,
)

EVENT_INTENT_RECORDED = "resident_threat_intent_recorded"
EVENT_INTERPRETATION_RECORDED = "resident_threat_interpretation_recorded"
EVENT_OPTIONS_GENERATED = "resident_threat_options_generated"
EVENT_CONTACT_RESOLVED = "resident_attack_contact_resolved"
EVENT_RESPONSE_SETTLED = "resident_threat_response_settled"
EVENT_OBSERVATION_RECORDED = "resident_threat_observation_recorded"
EVENT_ATTRIBUTION_RECORDED = "resident_threat_attribution_recorded"
EVENT_EDGE_UPDATED = "resident_threat_edge_updated"
EVENT_LIFECYCLE_CHANGED = "resident_threat_lifecycle_changed"
THREAT_EVENT_KINDS = frozenset(
    {
        EVENT_INTENT_RECORDED,
        EVENT_INTERPRETATION_RECORDED,
        EVENT_OPTIONS_GENERATED,
        EVENT_CONTACT_RESOLVED,
        EVENT_RESPONSE_SETTLED,
        EVENT_OBSERVATION_RECORDED,
        EVENT_ATTRIBUTION_RECORDED,
        EVENT_EDGE_UPDATED,
        EVENT_LIFECYCLE_CHANGED,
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
        "shared_social_evidence_schema_version",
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
    {"mode", "fixture_set_id", "seeds", "observation_window_ticks", "tolerance_u64", "stop_rule"}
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


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _string(value: Any, label: str) -> str:
    _require(isinstance(value, str) and bool(value), f"{label} must be a non-empty string")
    return value


def _integer(value: Any, label: str) -> int:
    _require(isinstance(value, int) and not isinstance(value, bool), f"{label} must be an integer")
    return value


def _u64(value: Any, label: str) -> int:
    parsed = _integer(value, label)
    _require(parsed >= 0, f"{label} must be non-negative")
    return parsed


def _strings(value: Any, label: str, *, allow_empty: bool = False) -> list[str]:
    _require(isinstance(value, list), f"{label} must be a list")
    parsed = [_string(item, label) for item in value]
    _require(len(parsed) == len(set(parsed)), f"{label} must be unique")
    _require(allow_empty or bool(parsed), f"{label} must not be empty")
    return parsed


def _validate_preregistration(value: Mapping[str, Any]) -> None:
    _require(isinstance(value, Mapping) and set(value) == _PREREGISTRATION_FIELDS, "threat preregistration fields must be exact")
    _require(value["mode"] in _ALLOWED_MODES, "threat preregistration mode is invalid")
    _string(value["fixture_set_id"], "threat fixture set ID")
    seeds = value["seeds"]
    _require(isinstance(seeds, list) and bool(seeds), "threat preregistration seeds are invalid")
    for seed in seeds:
        _require(_integer(seed, "threat seed") > 0, "threat seed must be positive")
    _require(_u64(value["observation_window_ticks"], "threat observation window") > 0, "threat observation window must be positive")
    _u64(value["tolerance_u64"], "threat tolerance")
    _string(value["stop_rule"], "threat stop rule")


def _validate_pack_values(kind: str, values: Mapping[str, Any]) -> None:
    _require(isinstance(values, Mapping), "threat pack values must be a mapping")
    if kind == PACK_KIND_INTEGRATION:
        required = {
            "upstream_relation_pack_refs",
            "authority_pipeline",
            "signal_write_policy",
            "capability_write_policy",
            "resource_body_separation_policy",
            "recognition_write_policy",
            "public_reputation_policy",
            "display_state_hash_policy",
        }
        _require(set(values) == required, "threat integration values must be exact")
        _require(isinstance(values["upstream_relation_pack_refs"], Mapping), "threat upstream refs must be a mapping")
        for field in required - {"upstream_relation_pack_refs"}:
            _string(values[field], f"threat integration {field}")
        return
    if kind == PACK_KIND_INTERPRETATION:
        required = {"same_wording_policy", "visible_capability_requirement", "private_interpretation_policy", "fear_write_policy"}
        _require(set(values) == required, "threat interpretation values must be exact")
        for field in required:
            _string(values[field], f"threat interpretation {field}")
        return
    if kind == PACK_KIND_RESPONSE_OPTIONS:
        required = {"allowed_options", "preserve_ordinary_candidates", "forced_choice_policy"}
        _require(set(values) == required, "threat response values must be exact")
        _require(tuple(_strings(values["allowed_options"], "threat response options")) == THREAT_RESPONSE_OPTIONS, "threat response option order is frozen")
        _require(values["preserve_ordinary_candidates"] is True, "ordinary candidates must remain available")
        _string(values["forced_choice_policy"], "threat forced-choice policy")
        return
    if kind == PACK_KIND_CONTACT:
        required = {
            "draw_modulus_u64", "hit_threshold_u64", "injury_magnitude_u64",
            "contact_outcomes", "post_contact_repeat_rest_comparison",
            "failure_effect_policy", "injury_cause_policy", "resource_seizure_policy",
        }
        _require(set(values) == required, "threat contact values must be exact")
        modulus = _u64(values["draw_modulus_u64"], "contact draw modulus")
        _require(modulus > 0 and _u64(values["hit_threshold_u64"], "contact hit threshold") <= modulus, "contact threshold is invalid")
        _require(_u64(values["injury_magnitude_u64"], "contact injury magnitude") > 0, "injury magnitude must be positive")
        _require(set(_strings(values["contact_outcomes"], "contact outcomes")) == set(CONTACT_OUTCOMES), "contact outcomes are invalid")
        comparison = values["post_contact_repeat_rest_comparison"]
        _require(
            isinstance(comparison, Mapping)
            and set(comparison)
            == {
                "progress_kind", "time_to_effect_ticks", "reversibility",
                "risk_u64", "uncertainty_u64", "resource_opportunity_cost_u64",
            },
            "post-contact repeat-rest comparison must be exact",
        )
        _require(comparison["progress_kind"] in {"direct", "indirect"}, "repeat-rest progress kind is invalid")
        _require(comparison["reversibility"] in {"reversible", "partially_reversible", "irreversible"}, "repeat-rest reversibility is invalid")
        for field in ("time_to_effect_ticks", "risk_u64", "uncertainty_u64", "resource_opportunity_cost_u64"):
            _u64(comparison[field], f"repeat-rest {field}")
        for field in ("failure_effect_policy", "injury_cause_policy", "resource_seizure_policy"):
            _string(values[field], f"threat contact {field}")
        return
    if kind == PACK_KIND_ATTRIBUTION:
        required = {
            "dimension_deltas_i64", "estimate_min_i64", "estimate_max_i64", "per_event_abs_cap_u64",
            "decay_interval_ticks", "decay_delta_u64", "unobserved_policy", "coerced_recognition_policy",
        }
        _require(set(values) == required, "threat attribution values must be exact")
        deltas = values["dimension_deltas_i64"]
        _require(isinstance(deltas, Mapping) and set(deltas) == set(THREAT_DIMENSIONS), "threat attribution dimensions must be exact")
        for dimension_values in deltas.values():
            _require(isinstance(dimension_values, Mapping) and bool(dimension_values), "threat attribution deltas are invalid")
            for delta in dimension_values.values():
                _integer(delta, "threat attribution delta")
        lower = _integer(values["estimate_min_i64"], "threat minimum estimate")
        upper = _integer(values["estimate_max_i64"], "threat maximum estimate")
        _require(lower < 0 < upper, "threat estimate bounds must straddle zero")
        _require(_u64(values["per_event_abs_cap_u64"], "threat attribution cap") > 0, "threat attribution cap must be positive")
        _require(_u64(values["decay_interval_ticks"], "threat decay interval") > 0, "threat decay interval must be positive")
        _u64(values["decay_delta_u64"], "threat decay delta")
        _string(values["unobserved_policy"], "threat unobserved policy")
        _string(values["coerced_recognition_policy"], "threat recognition policy")
        return
    raise ContractViolation("threat pack kind is invalid")


def build_resident_threat_parameter_pack(
    *, pack_kind: str, pack_id: str, pack_version: str, owner: str, status: str,
    source: str, preregistration: Mapping[str, Any], values: Mapping[str, Any]
) -> dict[str, Any]:
    _require(pack_kind in PACK_KINDS, "threat pack kind is invalid")
    for value, label in ((pack_id, "pack ID"), (pack_version, "pack version"), (owner, "owner"), (source, "source")):
        _string(value, f"threat {label}")
    _require(status in _ALLOWED_STATUSES, "threat pack status is invalid")
    _validate_preregistration(preregistration)
    _validate_pack_values(pack_kind, values)
    pack = {
        "schema_version": RESIDENT_THREAT_PARAMETER_PACK_SCHEMA_VERSION,
        "pack_kind": pack_kind,
        "pack_id": pack_id,
        "pack_version": pack_version,
        "packet_id": RESIDENT_THREAT_PACKET_ID,
        "owner": owner,
        "status": status,
        "source": source,
        "preregistration": deepcopy(dict(preregistration)),
        "values": deepcopy(dict(values)),
    }
    pack["content_sha256"] = sha256_json(pack)
    return pack


def pack_ref(pack: Mapping[str, Any]) -> dict[str, str]:
    return {key: str(pack[key]) for key in ("pack_kind", "pack_id", "pack_version", "packet_id")}


def resolve_resident_threat_packs(contract: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    resolved: dict[str, dict[str, Any]] = {}
    for kind in PACK_KINDS:
        ref = contract["execution"]["pack_refs"][kind]
        matches = [pack for pack in contract["parameter_registries"][kind]["packs"] if pack_ref(pack) == ref]
        _require(len(matches) == 1, f"threat {kind} execution pack must resolve exactly once")
        resolved[kind] = deepcopy(matches[0])
    return resolved


def validate_resident_threat_contract(contract: Mapping[str, Any], *, config_seed: int) -> None:
    _require(isinstance(contract, Mapping) and set(contract) == _CONTRACT_FIELDS, "resident threat contract fields must be exact")
    _require(
        contract["schema_version"] == RESIDENT_THREAT_CONTRACT_SCHEMA_VERSION
        and contract["implementation_status"] == RESIDENT_THREAT_IMPLEMENTATION_STATUS,
        "resident threat contract identity is invalid",
    )
    _require(
        contract["state_schema_version"] == RESIDENT_THREAT_ECOSYSTEM_STATE_SCHEMA_VERSION
        and contract["event_schema_version"] == RESIDENT_THREAT_EVENT_SCHEMA_VERSION
        and contract["projection_schema_version"] == RESIDENT_THREAT_PROJECTION_SCHEMA_VERSION
        and contract["shared_social_evidence_schema_version"] == M7_SHARED_SOCIAL_EVIDENCE_SCHEMA_VERSION,
        "resident threat outer schemas are invalid",
    )
    registries = contract["parameter_registries"]
    _require(isinstance(registries, Mapping) and set(registries) == set(PACK_KINDS), "resident threat registries must cover five responsibilities")
    for kind, registry in registries.items():
        _require(isinstance(registry, Mapping) and set(registry) == _REGISTRY_FIELDS, "threat registry fields must be exact")
        _require(registry["schema_version"] == RESIDENT_THREAT_PARAMETER_REGISTRY_SCHEMA_VERSION and registry["pack_kind"] == kind, "threat registry identity is invalid")
        _require(isinstance(registry["packs"], list) and bool(registry["packs"]), "threat registry must not be empty")
        for pack in registry["packs"]:
            _require(isinstance(pack, Mapping) and set(pack) == _PACK_FIELDS, "threat pack fields must be exact")
            _require(pack["schema_version"] == RESIDENT_THREAT_PARAMETER_PACK_SCHEMA_VERSION and pack["pack_kind"] == kind and pack["packet_id"] == RESIDENT_THREAT_PACKET_ID and pack["status"] in _ALLOWED_STATUSES, "threat pack identity is invalid")
            _validate_preregistration(pack["preregistration"])
            _validate_pack_values(kind, pack["values"])
            content = {key: deepcopy(pack[key]) for key in pack if key != "content_sha256"}
            _require(isinstance(pack["content_sha256"], str) and _SHA256_PATTERN.fullmatch(pack["content_sha256"]) is not None and pack["content_sha256"] == sha256_json(content), "threat pack content hash is invalid")
    execution = contract["execution"]
    _require(isinstance(execution, Mapping) and set(execution) == _EXECUTION_FIELDS, "threat execution fields must be exact")
    _require(execution["schema_version"] == RESIDENT_THREAT_EXECUTION_SCHEMA_VERSION and execution["mode"] in _ALLOWED_MODES, "threat execution identity is invalid")
    _require(_integer(config_seed, "threat config seed") > 0 and _integer(execution["seed"], "threat execution seed") > 0, "threat seeds must be positive")
    _require(isinstance(execution["pack_refs"], Mapping) and set(execution["pack_refs"]) == set(PACK_KINDS) and all(isinstance(ref, Mapping) and set(ref) == _PACK_REF_FIELDS for ref in execution["pack_refs"].values()), "threat execution pack refs are invalid")
    for kind, pack in resolve_resident_threat_packs(contract).items():
        prereg = pack["preregistration"]
        _require(
            prereg["mode"] == execution["mode"]
            and prereg["fixture_set_id"] == execution["fixture_set_id"]
            and execution["seed"] in prereg["seeds"]
            and prereg["observation_window_ticks"] == execution["observation_window_ticks"]
            and prereg["tolerance_u64"] == execution["tolerance_u64"]
            and prereg["stop_rule"] == execution["stop_rule"],
            f"threat {kind} preregistration differs from execution",
        )
        expected = PARAMETER_STATUS_CALIBRATION_ONLY if execution["mode"] == CALIBRATION_MODE else PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT
        _require(pack["status"] == expected, "threat pack status differs from execution mode")


def build_resident_threat_contract(
    *, registries: Mapping[str, Sequence[Mapping[str, Any]]], execution: Mapping[str, Any], config_seed: int
) -> dict[str, Any]:
    contract = {
        "schema_version": RESIDENT_THREAT_CONTRACT_SCHEMA_VERSION,
        "implementation_status": RESIDENT_THREAT_IMPLEMENTATION_STATUS,
        "state_schema_version": RESIDENT_THREAT_ECOSYSTEM_STATE_SCHEMA_VERSION,
        "event_schema_version": RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
        "projection_schema_version": RESIDENT_THREAT_PROJECTION_SCHEMA_VERSION,
        "shared_social_evidence_schema_version": M7_SHARED_SOCIAL_EVIDENCE_SCHEMA_VERSION,
        "parameter_registries": {
            kind: {"schema_version": RESIDENT_THREAT_PARAMETER_REGISTRY_SCHEMA_VERSION, "pack_kind": kind, "packs": [deepcopy(dict(pack)) for pack in registries[kind]]}
            for kind in PACK_KINDS
        },
        "execution": deepcopy(dict(execution)),
    }
    validate_resident_threat_contract(contract, config_seed=config_seed)
    return contract


def initial_threat_actor_state() -> dict[str, Any]:
    return {
        "schema_version": RESIDENT_THREAT_ACTOR_STATE_SCHEMA_VERSION,
        "intents": {},
        "interpretations": {},
        "option_sets": {},
        "observations": {},
        "attributions": {},
        "edges": {},
        "history": [],
        "processed_world_event_ids": [],
    }


def build_threat_intent(
    *, intent_id: str, issuer_actor_id: str, target_actor_id: str, wording_token: str,
    demand_kind: str, resource: str, amount_u64: int, capability_object_id: str | None
) -> dict[str, Any]:
    intent = {
        "schema_version": RESIDENT_THREAT_INTENT_SCHEMA_VERSION,
        "intent_id": _string(intent_id, "threat intent ID"),
        "issuer_actor_id": _string(issuer_actor_id, "threat issuer"),
        "target_actor_id": _string(target_actor_id, "threat target"),
        "wording_token": _string(wording_token, "threat wording token"),
        "demand_kind": _string(demand_kind, "threat demand kind"),
        "resource": _string(resource, "threat resource"),
        "amount_u64": _u64(amount_u64, "threat amount"),
        "capability_object_id": capability_object_id,
    }
    _require(intent["issuer_actor_id"] != intent["target_actor_id"], "threat intent cannot target self")
    _require(intent["amount_u64"] > 0, "threat amount must be positive")
    if capability_object_id is not None:
        _string(capability_object_id, "threat capability object")
    return intent


def encode_threat_trace(intent: Mapping[str, Any], *, capability_visible: bool) -> list[str]:
    return [
        "m7a-threat-demand",
        f"intent|{intent['intent_id']}",
        f"target|{intent['target_actor_id']}",
        f"wording|{intent['wording_token']}",
        f"demand-kind|{intent['demand_kind']}",
        f"resource|{intent['resource']}",
        f"amount|{intent['amount_u64']}",
        f"capability-visible|{'true' if capability_visible else 'false'}",
        f"capability-object|{intent['capability_object_id'] or 'none'}",
    ]


def parse_threat_trace(tokens: Sequence[str]) -> dict[str, Any] | None:
    if "m7a-threat-demand" not in tokens:
        return None
    parsed: dict[str, str] = {}
    for token in tokens:
        if "|" in token:
            key, value = token.split("|", 1)
            parsed[key] = value
    required = {"intent", "target", "wording", "demand-kind", "resource", "amount", "capability-visible", "capability-object"}
    _require(set(parsed) >= required, "threat signal trace is incomplete")
    _require(parsed["capability-visible"] in {"true", "false"}, "threat capability visibility is invalid")
    amount = int(parsed["amount"])
    _require(amount > 0, "threat signal amount must be positive")
    return {
        "intent_id": parsed["intent"],
        "target_actor_id": parsed["target"],
        "wording_token": parsed["wording"],
        "demand_kind": parsed["demand-kind"],
        "resource": parsed["resource"],
        "amount_u64": amount,
        "capability_visible": parsed["capability-visible"] == "true",
        "capability_object_id": None if parsed["capability-object"] == "none" else parsed["capability-object"],
    }


def build_threat_interpretation(
    *, interpretation_id: str, target_actor_id: str, issuer_actor_id: str,
    signal_event_id: str, trace: Mapping[str, Any]
) -> dict[str, Any]:
    return {
        "schema_version": RESIDENT_THREAT_INTERPRETATION_SCHEMA_VERSION,
        "interpretation_id": _string(interpretation_id, "threat interpretation ID"),
        "target_actor_id": _string(target_actor_id, "threat interpretation target"),
        "issuer_actor_id": _string(issuer_actor_id, "threat interpretation issuer"),
        "signal_event_id": _string(signal_event_id, "threat signal event ID"),
        "intent_id": _string(trace["intent_id"], "threat intent ID"),
        "wording_token": _string(trace["wording_token"], "threat wording token"),
        "demand_kind": _string(trace["demand_kind"], "threat demand kind"),
        "resource": _string(trace["resource"], "threat resource"),
        "amount_u64": _u64(trace["amount_u64"], "threat amount"),
        "capability_visible": bool(trace["capability_visible"]),
        "capability_object_id": trace["capability_object_id"],
        "persistent_fear_written": False,
    }


def resolve_contact(
    *, seed: int, tick: int, attacker_actor_id: str, target_actor_id: str,
    action_event_id: str, intent_id: str, contact_pack: Mapping[str, Any],
    forced_outcome: str | None = None
) -> dict[str, Any]:
    _validate_pack_values(PACK_KIND_CONTACT, contact_pack["values"])
    values = contact_pack["values"]
    if forced_outcome is None:
        draw = keyed_u64(seed, "m7a-attack-contact", tick, attacker_actor_id, target_actor_id, action_event_id) % values["draw_modulus_u64"]
        outcome = CONTACT_HIT if draw < values["hit_threshold_u64"] else CONTACT_MISSED
    else:
        _require(forced_outcome in CONTACT_OUTCOMES, "forced contact outcome is invalid")
        draw = None
        outcome = forced_outcome
    return {
        "schema_version": RESIDENT_THREAT_CONTACT_FACT_SCHEMA_VERSION,
        "attacker_actor_id": attacker_actor_id,
        "target_actor_id": target_actor_id,
        "action_event_id": action_event_id,
        "intent_id": intent_id,
        "outcome": outcome,
        "draw_u64": draw,
        "injury_magnitude_u64": values["injury_magnitude_u64"] if outcome == CONTACT_HIT else 0,
        "resource_transferred": False,
    }


def build_threat_observation(
    *, observation_id: str, owner_actor_id: str, subject_actor_id: str,
    source_event_id: str, root_source_id: str, observed_outcome: str
) -> dict[str, Any]:
    return {
        "schema_version": RESIDENT_THREAT_OBSERVATION_SCHEMA_VERSION,
        "observation_id": _string(observation_id, "threat observation ID"),
        "owner_actor_id": _string(owner_actor_id, "threat observation owner"),
        "subject_actor_id": _string(subject_actor_id, "threat observation subject"),
        "source_event_id": _string(source_event_id, "threat observation source"),
        "root_source_id": _string(root_source_id, "threat observation root"),
        "observed_outcome": _string(observed_outcome, "threat observed outcome"),
    }


def build_threat_attribution(
    *, attribution_id: str, owner_actor_id: str, target_actor_id: str,
    source_event_id: str, root_source_id: str, dimension: str, outcome_key: str,
    attribution_pack: Mapping[str, Any]
) -> dict[str, Any]:
    _require(dimension in THREAT_DIMENSIONS, "threat attribution dimension is invalid")
    _validate_pack_values(PACK_KIND_ATTRIBUTION, attribution_pack["values"])
    deltas = attribution_pack["values"]["dimension_deltas_i64"][dimension]
    _require(outcome_key in deltas, "threat attribution outcome has no registered delta")
    delta = _integer(deltas[outcome_key], "threat attribution delta")
    _require(abs(delta) <= attribution_pack["values"]["per_event_abs_cap_u64"], "threat attribution delta exceeds cap")
    return {
        "schema_version": RESIDENT_THREAT_ATTRIBUTION_SCHEMA_VERSION,
        "attribution_id": _string(attribution_id, "threat attribution ID"),
        "owner_actor_id": _string(owner_actor_id, "threat attribution owner"),
        "target_actor_id": _string(target_actor_id, "threat attribution target"),
        "source_event_id": _string(source_event_id, "threat attribution source"),
        "root_source_id": _string(root_source_id, "threat attribution root"),
        "dimension": dimension,
        "outcome_key": _string(outcome_key, "threat attribution outcome"),
        "delta_i64": delta,
        "recognition_claimed": False,
    }


def apply_threat_delta(*, before_estimate_i64: int, attribution: Mapping[str, Any], attribution_pack: Mapping[str, Any]) -> dict[str, Any]:
    values = attribution_pack["values"]
    _validate_pack_values(PACK_KIND_ATTRIBUTION, values)
    before = _integer(before_estimate_i64, "threat before estimate")
    delta = _integer(attribution["delta_i64"], "threat delta")
    after = max(values["estimate_min_i64"], min(values["estimate_max_i64"], before + delta))
    return {
        "before_estimate_i64": before,
        "applied_delta_i64": after - before,
        "after_estimate_i64": after,
    }


def decay_threat_estimate(*, before_estimate_i64: int, attribution_pack: Mapping[str, Any]) -> int:
    _validate_pack_values(PACK_KIND_ATTRIBUTION, attribution_pack["values"])
    before = _integer(before_estimate_i64, "threat decay before estimate")
    delta = attribution_pack["values"]["decay_delta_u64"]
    if before > 0:
        return max(0, before - delta)
    if before < 0:
        return min(0, before + delta)
    return 0


def build_threat_read_projection(
    *, state: Mapping[str, Any], audience_actor_id: str, presentation_profile: str = "abstract-minimal"
) -> dict[str, Any]:
    _require(presentation_profile in {"abstract-minimal", "abstract-expanded"}, "threat presentation profile is invalid")
    actor_state = state["resident_threat"]["actors"][audience_actor_id]
    observations = [deepcopy(item) for item in actor_state["observations"].values()]
    edges = [deepcopy(item) for item in actor_state["edges"].values()]
    evidence = []
    for observation in sorted(observations, key=lambda item: item["observation_id"]):
        evidence.append(
            {
                "source_event_id": observation["source_event_id"],
                "subject_actor_id": observation["subject_actor_id"],
                "outcome": observation["observed_outcome"] if presentation_profile == "abstract-expanded" else "adverse-social-contact",
            }
        )
    return {
        "schema_version": RESIDENT_THREAT_PROJECTION_SCHEMA_VERSION,
        "shared_social_evidence_schema_version": M7_SHARED_SOCIAL_EVIDENCE_SCHEMA_VERSION,
        "audience_actor_id": audience_actor_id,
        "presentation_profile": presentation_profile,
        "evidence": evidence,
        "directed_components": sorted(edges, key=lambda item: item["edge_key"]),
        "public_reputation": None,
        "recognition": None,
    }


def validate_resident_threat_event(kind: str, payload: Mapping[str, Any]) -> None:
    """Fail-closed semantic checks used by the event contract layer."""

    _require(kind in THREAT_EVENT_KINDS, "resident threat event kind is invalid")
    _require(isinstance(payload, Mapping), "resident threat event payload must be a mapping")
    forbidden = {"public_reputation", "recognition_state", "leader_state", "group_state"}
    _require(not (set(payload) & forbidden), "resident threat event cannot write M7B or macro state")
    if kind == EVENT_CONTACT_RESOLVED:
        fact = payload.get("contact")
        _require(isinstance(fact, Mapping) and fact.get("schema_version") == RESIDENT_THREAT_CONTACT_FACT_SCHEMA_VERSION, "attack contact fact is invalid")
        _require(fact.get("outcome") in CONTACT_OUTCOMES, "attack contact outcome is invalid")
        _require(fact.get("resource_transferred") is False, "attack contact cannot transfer resources")
        if fact["outcome"] != CONTACT_HIT:
            _require(fact.get("injury_magnitude_u64") == 0, "failed contact cannot cause body exposure")
    elif kind == EVENT_RESPONSE_SETTLED:
        _require(payload.get("recognition_claimed") is False, "coerced response cannot claim recognition")
    elif kind == EVENT_INTERPRETATION_RECORDED:
        _require(payload.get("interpretation", {}).get("persistent_fear_written") is False, "interpretation cannot write persistent fear")
    elif kind == EVENT_ATTRIBUTION_RECORDED:
        _require(payload.get("attribution", {}).get("recognition_claimed") is False, "fear attribution cannot claim recognition")


def deterministic_option_order(*, seed: int, actor_id: str, signal_event_id: str) -> list[str]:
    return sorted(
        THREAT_RESPONSE_OPTIONS,
        key=lambda option: (keyed_u64(seed, "m7a-option", actor_id, signal_event_id, option), option),
    )
