"""Packet 7B proposal, participation, affiliation, and read-only certificates.

The module records only person-authored claims, person-owned interpretations,
and references to already settled ordinary actions.  It deliberately defines
no group actor, leader state, legitimacy score, ritual power, or settlement
shortcut.  Certificates are recomputed from copied evidence and never feed a
selector or reducer.
"""

from __future__ import annotations

from copy import deepcopy
import re
from typing import Any, Mapping, Sequence

from .canonical import sha256_json
from .errors import ContractViolation
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_body import CALIBRATION_MODE, HOLDOUT_MODE


RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v12"
RESIDENT_COORDINATION_ECOSYSTEM_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v12"
RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION = "mcsk-ecosystem-event-v10"
RESIDENT_COORDINATION_PROJECTION_SCHEMA_VERSION = "mcsk-resident-action-evidence-v9-draft"

RESIDENT_COORDINATION_CONTRACT_SCHEMA_VERSION = "mcsk-resident-coordination-config-v1"
RESIDENT_COORDINATION_PARAMETER_REGISTRY_SCHEMA_VERSION = (
    "mcsk-resident-coordination-parameter-registry-v1"
)
RESIDENT_COORDINATION_PARAMETER_PACK_SCHEMA_VERSION = (
    "mcsk-resident-coordination-parameter-pack-v1"
)
RESIDENT_COORDINATION_EXECUTION_SCHEMA_VERSION = "mcsk-resident-coordination-execution-v1"
RESIDENT_COORDINATION_STATE_SCHEMA_VERSION = "mcsk-resident-coordination-state-v1"
RESIDENT_COORDINATION_ACTOR_STATE_SCHEMA_VERSION = "mcsk-resident-coordination-actor-state-v1"
RESIDENT_COORDINATION_PROPOSAL_SCHEMA_VERSION = "mcsk-resident-coordination-proposal-v1"
RESIDENT_COORDINATION_IMPLEMENTATION_STATUS = "M7B_REFERENCE_ONLY"
RESIDENT_COORDINATION_PACKET_ID = "M7B"

PACK_KIND_INTEGRATION = "coordination_m6_integration"
PACK_KIND_DELIVERY_RESPONSE = "proposal_delivery_response"
PACK_KIND_PARTICIPATION_AFFILIATION = "participation_affiliation_lifecycle"
PACK_KIND_CERTIFICATE_WINDOW = "coordination_certificate_window"
PACK_KINDS = frozenset(
    {
        PACK_KIND_INTEGRATION,
        PACK_KIND_DELIVERY_RESPONSE,
        PACK_KIND_PARTICIPATION_AFFILIATION,
        PACK_KIND_CERTIFICATE_WINDOW,
    }
)

PRESENTATION_KINDS = frozenset({"ordinary", "ritual"})
RESPONSE_KINDS = frozenset(
    {
        "accept",
        "negotiate",
        "refuse",
        "contest",
        "remain_outside",
        "join_claim",
        "exit_claim",
    }
)
AFFILIATION_TRANSITIONS = frozenset({"join_claim", "exit_claim", "remain_outside"})
ORDINARY_OPERATIONS = frozenset(
    {
        "avoid_actor",
        "consume_resource",
        "emit_signal",
        "gather_resource",
        "move",
        "provide_basic_care",
        "remain",
        "request_basic_care",
        "rest_body",
        "take_resource",
        "transfer_resource",
    }
)
OUTCOME_KINDS = frozenset({"completed", "partial", "failed", "cancelled"})
CERTIFICATE_KEYS = (
    "local_leadership",
    "coordination_boundary",
    "public_ritual_evidence",
    "local_legitimacy",
)
CERTIFICATE_STATUSES = frozenset(
    {"SUPPORTED", "CONTESTED", "INCONCLUSIVE", "DISSOLVED"}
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
        "upstream_relation_pack_refs",
        "legacy_coordination_migration",
        "allowed_ordinary_operations",
        "upstream_belief_policy",
        "upstream_relation_policy",
        "m7a_evidence_policy",
        "group_actor_policy",
        "label_authorization_policy",
    }
)
_DELIVERY_FIELDS = frozenset(
    {
        "recipient_min_u64",
        "recipient_max_u64",
        "response_kinds",
        "per_recipient_delivery_policy",
        "interpretation_policy",
        "duplicate_active_response_policy",
        "cross_owner_private_parent_policy",
    }
)
_PARTICIPATION_FIELDS = frozenset(
    {
        "main_actions_per_actor_per_world_step_u64",
        "minimum_distinct_contributors_u64",
        "minimum_repeat_distinct_ticks_u64",
        "affiliation_transitions",
        "history_policy",
        "exit_motion_policy",
    }
)
_CERTIFICATE_FIELDS = frozenset(
    {
        "window_ticks_u64",
        "leadership_min_delivered_proposals_u64",
        "leadership_min_distinct_responders_u64",
        "leadership_min_distinct_contributors_u64",
        "leadership_min_settled_outcomes_u64",
        "ritual_min_carriers_u64",
        "ritual_min_receipts_u64",
        "ritual_min_contributors_u64",
        "boundary_min_participation_or_join_traces_u64",
        "dimension_policy",
        "recognizer_write_policy",
        "private_payload_policy",
    }
)

_PROPOSAL_FIELDS = frozenset(
    {
        "schema_version",
        "proposal_id",
        "proposer_actor_id",
        "domain",
        "presentation_kind",
        "recipient_actor_ids",
        "requested_operations",
        "carrier_event_id",
        "source_event_ids",
        "success_observables",
        "failure_observables",
        "claim_text_sha256",
        "active_from_tick",
        "expires_after_tick",
        "replaced_proposal_id",
    }
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _non_empty_string(value: Any, label: str) -> str:
    _require(isinstance(value, str) and bool(value), f"{label} must be a non-empty string")
    return value


def _u64(value: Any, label: str) -> int:
    _require(
        isinstance(value, int) and not isinstance(value, bool) and 0 <= value < (1 << 64),
        f"{label} must fit in u64",
    )
    return value


def _unique_strings(value: Any, label: str, *, allow_empty: bool = False) -> list[str]:
    _require(isinstance(value, list), f"{label} must be a list")
    _require(all(isinstance(item, str) and item for item in value), f"{label} entries are invalid")
    _require(len(value) == len(set(value)), f"{label} must not contain duplicates")
    _require(allow_empty or bool(value), f"{label} must not be empty")
    return list(value)


def _validate_preregistration(value: Mapping[str, Any]) -> None:
    _require(
        isinstance(value, Mapping) and set(value) == _PREREGISTRATION_FIELDS,
        "coordination preregistration fields must be exact",
    )
    _require(value["mode"] in _ALLOWED_MODES, "coordination preregistration mode is invalid")
    _non_empty_string(value["fixture_set_id"], "coordination fixture set ID")
    seeds = value["seeds"]
    _require(
        isinstance(seeds, list)
        and bool(seeds)
        and len(seeds) == len(set(seeds))
        and all(isinstance(seed, int) and not isinstance(seed, bool) and seed > 0 for seed in seeds),
        "coordination preregistration seeds are invalid",
    )
    _require(_u64(value["observation_window_ticks"], "coordination observation window") > 0, "coordination observation window must be positive")
    _u64(value["tolerance_u64"], "coordination tolerance")
    _non_empty_string(value["stop_rule"], "coordination stop rule")


def _validate_pack_values(pack_kind: str, values: Mapping[str, Any]) -> None:
    expected = {
        PACK_KIND_INTEGRATION: _INTEGRATION_FIELDS,
        PACK_KIND_DELIVERY_RESPONSE: _DELIVERY_FIELDS,
        PACK_KIND_PARTICIPATION_AFFILIATION: _PARTICIPATION_FIELDS,
        PACK_KIND_CERTIFICATE_WINDOW: _CERTIFICATE_FIELDS,
    }[pack_kind]
    _require(isinstance(values, Mapping) and set(values) == expected, f"coordination {pack_kind} fields must be exact")
    if pack_kind == PACK_KIND_INTEGRATION:
        refs = values["upstream_relation_pack_refs"]
        _require(isinstance(refs, Mapping) and bool(refs), "coordination integration requires relation pack refs")
        _require(
            all(isinstance(ref, Mapping) and set(ref) == _PACK_REF_FIELDS for ref in refs.values()),
            "coordination upstream relation pack refs are invalid",
        )
        _require(
            set(_unique_strings(values["allowed_ordinary_operations"], "coordination ordinary operations")) == set(ORDINARY_OPERATIONS),
            "coordination ordinary operations differ from M7B scope",
        )
        expected_policies = {
            "legacy_coordination_migration": "disabled",
            "upstream_belief_policy": "owner-private-head-reference-only",
            "upstream_relation_policy": "owner-private-directed-head-reference-only",
            "m7a_evidence_policy": "absent-until-versioned-event-adapter-fail-closed",
            "group_actor_policy": "forbidden-no-group-agent",
            "label_authorization_policy": "forbidden-labels-have-no-capability",
        }
        for field, expected_value in expected_policies.items():
            _require(values[field] == expected_value, f"coordination {field} is invalid")
        return
    if pack_kind == PACK_KIND_DELIVERY_RESPONSE:
        minimum = _u64(values["recipient_min_u64"], "coordination recipient minimum")
        maximum = _u64(values["recipient_max_u64"], "coordination recipient maximum")
        _require(minimum == 1 and maximum == 5, "coordination recipient bounds must be 1..5")
        _require(set(_unique_strings(values["response_kinds"], "coordination response kinds")) == set(RESPONSE_KINDS), "coordination response kinds differ from M7B scope")
        _require(values["per_recipient_delivery_policy"] == "separate-arrival-or-observation-required", "coordination delivery policy is invalid")
        _require(values["interpretation_policy"] == "owner-private-no-shared-belief", "coordination interpretation policy is invalid")
        _require(values["duplicate_active_response_policy"] == "forbidden-unless-new-world-evidence", "coordination response duplicate policy is invalid")
        _require(values["cross_owner_private_parent_policy"] == "forbidden", "coordination private parent policy is invalid")
        return
    if pack_kind == PACK_KIND_PARTICIPATION_AFFILIATION:
        _require(_u64(values["main_actions_per_actor_per_world_step_u64"], "coordination main action count") == 1, "coordination must use one main action")
        _require(_u64(values["minimum_distinct_contributors_u64"], "coordination contributor minimum") == 2, "coordination requires two contributors")
        _require(_u64(values["minimum_repeat_distinct_ticks_u64"], "coordination repeat minimum") == 2, "coordination requires two distinct ticks")
        _require(set(_unique_strings(values["affiliation_transitions"], "coordination affiliation transitions")) == set(AFFILIATION_TRANSITIONS), "coordination affiliation transitions differ from M7B scope")
        _require(values["history_policy"] == "append-only", "coordination history must be append-only")
        _require(values["exit_motion_policy"] == "claim-does-not-move-actor", "coordination exit motion policy is invalid")
        return
    numeric_expected = {
        "window_ticks_u64": 24,
        "leadership_min_delivered_proposals_u64": 2,
        "leadership_min_distinct_responders_u64": 2,
        "leadership_min_distinct_contributors_u64": 2,
        "leadership_min_settled_outcomes_u64": 2,
        "ritual_min_carriers_u64": 1,
        "ritual_min_receipts_u64": 2,
        "ritual_min_contributors_u64": 2,
        "boundary_min_participation_or_join_traces_u64": 2,
    }
    for field, expected_value in numeric_expected.items():
        _require(_u64(values[field], f"coordination certificate {field}") == expected_value, f"coordination certificate {field} is invalid")
    _require(values["dimension_policy"] == "four-separate-evidence-dimensions-no-score", "coordination certificate dimension policy is invalid")
    _require(values["recognizer_write_policy"] == "forbidden-read-only-copy-guarded", "coordination recognizer write policy is invalid")
    _require(values["private_payload_policy"] == "event-identifiers-only", "coordination certificate privacy policy is invalid")


def build_resident_coordination_parameter_pack(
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
    _require(pack_kind in PACK_KINDS, "coordination pack kind is invalid")
    _non_empty_string(pack_id, "coordination pack ID")
    _non_empty_string(pack_version, "coordination pack version")
    _non_empty_string(owner, "coordination pack owner")
    _non_empty_string(source, "coordination pack source")
    _require(status in _ALLOWED_STATUSES, "coordination pack status is invalid")
    _validate_preregistration(preregistration)
    _validate_pack_values(pack_kind, values)
    pack = {
        "schema_version": RESIDENT_COORDINATION_PARAMETER_PACK_SCHEMA_VERSION,
        "pack_kind": pack_kind,
        "pack_id": pack_id,
        "pack_version": pack_version,
        "packet_id": RESIDENT_COORDINATION_PACKET_ID,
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
    _require(len(matches) == 1, f"coordination {pack_kind} execution pack must resolve exactly once")
    return deepcopy(matches[0])


def resolve_resident_coordination_packs(contract: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    return {kind: _resolve_pack(contract, kind) for kind in PACK_KINDS}


def validate_resident_coordination_contract(contract: Mapping[str, Any], *, config_seed: int) -> None:
    _require(isinstance(contract, Mapping) and set(contract) == _CONTRACT_FIELDS, "resident coordination contract fields must be exact")
    _require(
        contract["schema_version"] == RESIDENT_COORDINATION_CONTRACT_SCHEMA_VERSION
        and contract["implementation_status"] == RESIDENT_COORDINATION_IMPLEMENTATION_STATUS,
        "resident coordination contract identity is invalid",
    )
    _require(
        contract["state_schema_version"] == RESIDENT_COORDINATION_ECOSYSTEM_STATE_SCHEMA_VERSION
        and contract["event_schema_version"] == RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION
        and contract["projection_schema_version"] == RESIDENT_COORDINATION_PROJECTION_SCHEMA_VERSION,
        "resident coordination outer schema versions are invalid",
    )
    registries = contract["parameter_registries"]
    _require(isinstance(registries, Mapping) and set(registries) == set(PACK_KINDS), "resident coordination registries must cover four responsibilities")
    for kind, registry in registries.items():
        _require(isinstance(registry, Mapping) and set(registry) == _REGISTRY_FIELDS, "coordination registry fields must be exact")
        _require(registry["schema_version"] == RESIDENT_COORDINATION_PARAMETER_REGISTRY_SCHEMA_VERSION and registry["pack_kind"] == kind, "coordination registry identity is invalid")
        packs = registry["packs"]
        _require(isinstance(packs, list) and bool(packs), "coordination registry is empty")
        for pack in packs:
            _require(isinstance(pack, Mapping) and set(pack) == _PACK_FIELDS, "coordination pack fields must be exact")
            _require(
                pack["schema_version"] == RESIDENT_COORDINATION_PARAMETER_PACK_SCHEMA_VERSION
                and pack["pack_kind"] == kind
                and pack["packet_id"] == RESIDENT_COORDINATION_PACKET_ID
                and pack["status"] in _ALLOWED_STATUSES,
                "coordination pack identity is invalid",
            )
            _validate_preregistration(pack["preregistration"])
            _validate_pack_values(kind, pack["values"])
            content = {key: deepcopy(pack[key]) for key in pack if key != "content_sha256"}
            _require(
                isinstance(pack["content_sha256"], str)
                and _SHA256_PATTERN.fullmatch(pack["content_sha256"]) is not None
                and pack["content_sha256"] == sha256_json(content),
                "coordination pack content hash is invalid",
            )
    execution = contract["execution"]
    _require(isinstance(execution, Mapping) and set(execution) == _EXECUTION_FIELDS, "coordination execution fields must be exact")
    _require(execution["schema_version"] == RESIDENT_COORDINATION_EXECUTION_SCHEMA_VERSION and execution["mode"] in _ALLOWED_MODES, "coordination execution identity is invalid")
    _require(
        isinstance(config_seed, int)
        and not isinstance(config_seed, bool)
        and config_seed > 0
        and isinstance(execution["seed"], int)
        and not isinstance(execution["seed"], bool)
        and execution["seed"] > 0,
        "coordination config and execution seeds must be explicit positive integers",
    )
    _require(
        isinstance(execution["pack_refs"], Mapping)
        and set(execution["pack_refs"]) == set(PACK_KINDS)
        and all(isinstance(ref, Mapping) and set(ref) == _PACK_REF_FIELDS for ref in execution["pack_refs"].values()),
        "coordination execution pack refs are invalid",
    )
    selected = resolve_resident_coordination_packs(contract)
    for kind, pack in selected.items():
        prereg = pack["preregistration"]
        _require(
            prereg["mode"] == execution["mode"]
            and prereg["fixture_set_id"] == execution["fixture_set_id"]
            and execution["seed"] in prereg["seeds"]
            and prereg["observation_window_ticks"] == execution["observation_window_ticks"]
            and prereg["tolerance_u64"] == execution["tolerance_u64"]
            and prereg["stop_rule"] == execution["stop_rule"],
            f"coordination {kind} preregistration differs from execution",
        )
        expected_status = PARAMETER_STATUS_CALIBRATION_ONLY if execution["mode"] == CALIBRATION_MODE else PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT
        _require(pack["status"] == expected_status, "coordination pack status differs from execution mode")


def build_resident_coordination_contract(
    *,
    registries: Mapping[str, Sequence[Mapping[str, Any]]],
    execution: Mapping[str, Any],
    config_seed: int,
) -> dict[str, Any]:
    contract = {
        "schema_version": RESIDENT_COORDINATION_CONTRACT_SCHEMA_VERSION,
        "implementation_status": RESIDENT_COORDINATION_IMPLEMENTATION_STATUS,
        "state_schema_version": RESIDENT_COORDINATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
        "event_schema_version": RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
        "projection_schema_version": RESIDENT_COORDINATION_PROJECTION_SCHEMA_VERSION,
        "parameter_registries": {
            kind: {
                "schema_version": RESIDENT_COORDINATION_PARAMETER_REGISTRY_SCHEMA_VERSION,
                "pack_kind": kind,
                "packs": [deepcopy(dict(pack)) for pack in registries[kind]],
            }
            for kind in PACK_KINDS
        },
        "execution": deepcopy(dict(execution)),
    }
    validate_resident_coordination_contract(contract, config_seed=config_seed)
    return contract


def initial_coordination_actor_state() -> dict[str, Any]:
    return {
        "schema_version": RESIDENT_COORDINATION_ACTOR_STATE_SCHEMA_VERSION,
        "receptions": [],
        "interpretations": [],
        "responses": [],
        "participation_event_ids": [],
        "affiliation_event_ids": [],
        "history": [],
    }


def build_coordination_proposal(
    *,
    proposal_id: str,
    proposer_actor_id: str,
    domain: str,
    presentation_kind: str,
    recipient_actor_ids: Sequence[str],
    requested_operations: Sequence[str],
    carrier_event_id: str | None,
    source_event_ids: Sequence[str],
    success_observables: Sequence[str],
    failure_observables: Sequence[str],
    claim_text_sha256: str,
    active_from_tick: int,
    expires_after_tick: int,
    replaced_proposal_id: str | None = None,
) -> dict[str, Any]:
    proposal = {
        "schema_version": RESIDENT_COORDINATION_PROPOSAL_SCHEMA_VERSION,
        "proposal_id": proposal_id,
        "proposer_actor_id": proposer_actor_id,
        "domain": domain,
        "presentation_kind": presentation_kind,
        "recipient_actor_ids": list(recipient_actor_ids),
        "requested_operations": list(requested_operations),
        "carrier_event_id": carrier_event_id,
        "source_event_ids": list(source_event_ids),
        "success_observables": list(success_observables),
        "failure_observables": list(failure_observables),
        "claim_text_sha256": claim_text_sha256,
        "active_from_tick": active_from_tick,
        "expires_after_tick": expires_after_tick,
        "replaced_proposal_id": replaced_proposal_id,
    }
    return validate_coordination_proposal(proposal)


def validate_coordination_proposal(value: Mapping[str, Any]) -> dict[str, Any]:
    _require(isinstance(value, Mapping) and set(value) == _PROPOSAL_FIELDS, "coordination proposal fields must be exact")
    _require(value["schema_version"] == RESIDENT_COORDINATION_PROPOSAL_SCHEMA_VERSION, "coordination proposal schema is invalid")
    for field in ("proposal_id", "proposer_actor_id", "domain"):
        _non_empty_string(value[field], f"coordination proposal {field}")
    _require(value["presentation_kind"] in PRESENTATION_KINDS, "coordination presentation kind is invalid")
    recipients = _unique_strings(value["recipient_actor_ids"], "coordination proposal recipients")
    _require(1 <= len(recipients) <= 5 and value["proposer_actor_id"] not in recipients, "coordination proposal recipients are invalid")
    operations = _unique_strings(value["requested_operations"], "coordination requested operations")
    _require(set(operations).issubset(ORDINARY_OPERATIONS), "coordination proposal requests a non-ordinary operation")
    _require(value["carrier_event_id"] is None or isinstance(value["carrier_event_id"], str), "coordination carrier event ID is invalid")
    _unique_strings(value["source_event_ids"], "coordination proposal source IDs")
    _unique_strings(value["success_observables"], "coordination success observables")
    _unique_strings(value["failure_observables"], "coordination failure observables")
    _require(isinstance(value["claim_text_sha256"], str) and _SHA256_PATTERN.fullmatch(value["claim_text_sha256"]) is not None, "coordination claim text commitment is invalid")
    active = _u64(value["active_from_tick"], "coordination active tick")
    expires = _u64(value["expires_after_tick"], "coordination expiry tick")
    _require(expires > active, "coordination proposal expiry must follow activation")
    _require(value["replaced_proposal_id"] is None or isinstance(value["replaced_proposal_id"], str), "coordination replacement proposal ID is invalid")
    return deepcopy(dict(value))


def _event_input(events: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], str]:
    copied = [deepcopy(dict(event)) for event in events]
    return copied, sha256_json(copied)


def _certificate(
    *,
    key: str,
    label: str,
    status: str,
    scope_ref: str,
    evidence_event_ids: Sequence[str],
    findings: Mapping[str, Any],
) -> dict[str, Any]:
    _require(key in CERTIFICATE_KEYS, "coordination certificate key is invalid")
    _require(status in CERTIFICATE_STATUSES, "coordination certificate status is invalid")
    return {
        "certificate_key": key,
        "label": label,
        "status": status,
        "scope_ref": scope_ref,
        "evidence_event_ids": sorted(set(evidence_event_ids)),
        "findings": deepcopy(dict(findings)),
        "authorization_effect": "none",
    }


def build_coordination_read_projection(
    *,
    audience_actor_id: str,
    events: Sequence[Mapping[str, Any]],
    certificate_pack: Mapping[str, Any],
    recognizer_enabled: bool = True,
    label_overrides: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Recompute audience-scoped certificates without mutating inputs."""

    _non_empty_string(audience_actor_id, "coordination read audience")
    _require(isinstance(recognizer_enabled, bool), "coordination recognizer flag must be boolean")
    _validate_pack_values(PACK_KIND_CERTIFICATE_WINDOW, certificate_pack["values"])
    labels = {
        "local_leadership": "Local leadership evidence",
        "coordination_boundary": "Coordination boundary evidence",
        "public_ritual_evidence": "Public ritual evidence",
        "local_legitimacy": "Local legitimacy evidence",
    }
    overrides = dict(label_overrides or {})
    _require(set(overrides).issubset(labels), "unknown coordination certificate label override")
    _require(all(isinstance(value, str) and value for value in overrides.values()), "coordination certificate labels must be non-empty")
    labels.update(overrides)
    copied, before_hash = _event_input(events)
    by_id = {str(event["event_id"]): event for event in copied}
    current_tick = max((int(event["tick"]) for event in copied), default=0)
    window_start = max(0, current_tick - certificate_pack["values"]["window_ticks_u64"] + 1)
    in_window = [event for event in copied if int(event["tick"]) >= window_start]

    if not recognizer_enabled:
        certificates = {
            key: [_certificate(key=key, label=labels[key], status="INCONCLUSIVE", scope_ref="global", evidence_event_ids=[], findings={"reason": "recognizer-disabled"})]
            for key in CERTIFICATE_KEYS
        }
    else:
        proposals = [event for event in in_window if event["kind"] == "resident_coordination_proposal_recorded"]
        responses = [event for event in in_window if event["kind"] == "resident_coordination_response_claimed"]
        participations = [event for event in in_window if event["kind"] == "resident_coordination_participation_recorded"]
        affiliations = [event for event in in_window if event["kind"] == "resident_affiliation_claim_recorded"]
        outcomes = [event for event in in_window if event["kind"] == "resident_coordination_outcome_recorded"]

        leadership: list[dict[str, Any]] = []
        boundary: list[dict[str, Any]] = []
        ritual: list[dict[str, Any]] = []
        legitimacy: list[dict[str, Any]] = []
        grouped: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
        for event in proposals:
            proposal = event["payload"]["proposal"]
            grouped.setdefault((proposal["proposer_actor_id"], proposal["domain"]), []).append(event)
        cv = certificate_pack["values"]
        for (proposer, domain), proposer_events in sorted(grouped.items()):
            proposal_ids = {event["payload"]["proposal"]["proposal_id"] for event in proposer_events}
            scoped_responses = [event for event in responses if event["payload"]["proposal_id"] in proposal_ids]
            scoped_parts = [event for event in participations if event["payload"]["proposal_id"] in proposal_ids]
            scoped_outcomes = [event for event in outcomes if event["payload"]["proposal_id"] in proposal_ids]
            responders = {event["actor_id"] for event in scoped_responses}
            contributors = {event["actor_id"] for event in scoped_parts}
            competing = sorted(
                {
                    event["payload"]["proposal"]["proposer_actor_id"]
                    for event in proposals
                    if event["payload"]["proposal"]["domain"] == domain
                    and event["payload"]["proposal"]["proposer_actor_id"] != proposer
                }
            )
            leadership_ok = (
                len(proposal_ids) >= cv["leadership_min_delivered_proposals_u64"]
                and len(responders) >= cv["leadership_min_distinct_responders_u64"]
                and len(contributors) >= cv["leadership_min_distinct_contributors_u64"]
                and len(scoped_outcomes) >= cv["leadership_min_settled_outcomes_u64"]
            )
            leadership.append(
                _certificate(
                    key="local_leadership",
                    label=labels["local_leadership"],
                    status="CONTESTED" if competing and leadership_ok else "SUPPORTED" if leadership_ok else "INCONCLUSIVE",
                    scope_ref=f"proposer:{proposer}|domain:{domain}",
                    evidence_event_ids=[event["event_id"] for event in [*proposer_events, *scoped_responses, *scoped_parts, *scoped_outcomes]],
                    findings={
                        "proposer_actor_id": proposer,
                        "domain": domain,
                        "proposal_ids": sorted(proposal_ids),
                        "responder_actor_ids": sorted(responders),
                        "contributor_actor_ids": sorted(contributors),
                        "competing_proposer_actor_ids": competing,
                        "settled_outcome_count": len(scoped_outcomes),
                    },
                )
            )

            joins = [event for event in affiliations if event["payload"]["proposal_id"] in proposal_ids and event["payload"]["transition"] == "join_claim"]
            exits = [event for event in affiliations if event["payload"]["proposal_id"] in proposal_ids and event["payload"]["transition"] == "exit_claim"]
            outside = [event for event in affiliations if event["payload"]["proposal_id"] in proposal_ids and event["payload"]["transition"] == "remain_outside"]
            refused = [event for event in scoped_responses if event["payload"]["response_kind"] in {"refuse", "contest", "remain_outside"}]
            latest_affiliation: dict[str, str] = {}
            for event in sorted([*joins, *exits, *outside], key=lambda item: item["sequence"]):
                latest_affiliation[event["actor_id"]] = event["payload"]["transition"]
            active_joined = sorted(actor for actor, transition in latest_affiliation.items() if transition == "join_claim")
            boundary_traces = len(scoped_parts) + len(joins)
            boundary_status = "DISSOLVED" if joins and not active_joined else "SUPPORTED" if boundary_traces >= cv["boundary_min_participation_or_join_traces_u64"] else "INCONCLUSIVE"
            boundary.append(
                _certificate(
                    key="coordination_boundary",
                    label=labels["coordination_boundary"],
                    status=boundary_status,
                    scope_ref=f"domain:{domain}|proposer:{proposer}",
                    evidence_event_ids=[event["event_id"] for event in [*scoped_parts, *joins, *exits, *outside, *refused]],
                    findings={
                        "participating_actor_ids": sorted(contributors),
                        "joined_actor_ids": active_joined,
                        "refused_actor_ids": sorted({event["actor_id"] for event in refused}),
                        "exited_actor_ids": sorted({event["actor_id"] for event in exits}),
                        "outside_actor_ids": sorted({event["actor_id"] for event in outside}),
                    },
                )
            )

            accepted = [event for event in scoped_responses if event["payload"]["response_kind"] in {"accept", "join_claim"}]
            contested = [event for event in scoped_responses if event["payload"]["response_kind"] in {"contest", "refuse", "exit_claim"}]
            governance_supported = leadership_ok
            legitimacy_status = "CONTESTED" if contested else "SUPPORTED" if accepted and governance_supported else "INCONCLUSIVE"
            legitimacy.append(
                _certificate(
                    key="local_legitimacy",
                    label=labels["local_legitimacy"],
                    status=legitimacy_status,
                    scope_ref=f"audience:{audience_actor_id}|proposer:{proposer}|domain:{domain}",
                    evidence_event_ids=[event["event_id"] for event in [*accepted, *contested, *scoped_parts, *scoped_outcomes]],
                    findings={
                        "power_capability_evidence": {"status": "INCONCLUSIVE", "event_ids": []},
                        "actual_compliance_evidence": {"status": "SUPPORTED" if scoped_parts else "INCONCLUSIVE", "actor_ids": sorted(contributors), "event_ids": sorted(event["event_id"] for event in scoped_parts)},
                        "normative_acceptance_evidence": {"status": "CONTESTED" if contested else "SUPPORTED" if accepted else "INCONCLUSIVE", "accepting_actor_ids": sorted({event["actor_id"] for event in accepted}), "contesting_actor_ids": sorted({event["actor_id"] for event in contested}), "event_ids": sorted(event["event_id"] for event in [*accepted, *contested])},
                        "governance_performance_evidence": {"status": "SUPPORTED" if governance_supported else "INCONCLUSIVE", "event_ids": sorted(event["event_id"] for event in [*scoped_parts, *scoped_outcomes])},
                    },
                )
            )

        for proposal_event in proposals:
            proposal = proposal_event["payload"]["proposal"]
            if proposal["presentation_kind"] != "ritual":
                continue
            proposal_id = proposal["proposal_id"]
            proposal_responses = [
                event
                for event in responses
                if event["payload"]["proposal_id"] == proposal_id
            ]
            proposal_parts = [event for event in participations if event["payload"]["proposal_id"] == proposal_id]
            carrier_count = 1 if proposal["carrier_event_id"] is not None and proposal["carrier_event_id"] in by_id else 0
            supported = (
                carrier_count >= cv["ritual_min_carriers_u64"]
                and len({event["actor_id"] for event in proposal_responses})
                >= cv["ritual_min_receipts_u64"]
                and len({event["actor_id"] for event in proposal_parts}) >= cv["ritual_min_contributors_u64"]
            )
            ritual.append(
                _certificate(
                    key="public_ritual_evidence",
                    label=labels["public_ritual_evidence"],
                    status="SUPPORTED" if supported else "INCONCLUSIVE",
                    scope_ref=f"proposal:{proposal_id}",
                    evidence_event_ids=[proposal_event["event_id"], *[event["event_id"] for event in proposal_responses], *[event["event_id"] for event in proposal_parts]],
                    findings={
                        "proposal_id": proposal_id,
                        "carrier_event_id": proposal["carrier_event_id"],
                        "receipt_actor_ids": sorted(
                            {event["actor_id"] for event in proposal_responses}
                        ),
                        "contributor_actor_ids": sorted({event["actor_id"] for event in proposal_parts}),
                        "belief_or_supernatural_effect_inferred": False,
                    },
                )
            )

        certificates = {
            "local_leadership": leadership or [_certificate(key="local_leadership", label=labels["local_leadership"], status="INCONCLUSIVE", scope_ref="global", evidence_event_ids=[], findings={"reason": "insufficient-repeated-proposals"})],
            "coordination_boundary": boundary or [_certificate(key="coordination_boundary", label=labels["coordination_boundary"], status="INCONCLUSIVE", scope_ref="global", evidence_event_ids=[], findings={"reason": "insufficient-participation"})],
            "public_ritual_evidence": ritual or [_certificate(key="public_ritual_evidence", label=labels["public_ritual_evidence"], status="INCONCLUSIVE", scope_ref="global", evidence_event_ids=[], findings={"reason": "no-qualifying-ritual-presentation"})],
            "local_legitimacy": legitimacy or [_certificate(key="local_legitimacy", label=labels["local_legitimacy"], status="INCONCLUSIVE", scope_ref=f"audience:{audience_actor_id}", evidence_event_ids=[], findings={"reason": "insufficient-separated-authority-evidence"})],
        }

    after_hash = sha256_json([deepcopy(dict(event)) for event in events])
    return {
        "schema_version": RESIDENT_COORDINATION_PROJECTION_SCHEMA_VERSION,
        "audience_actor_id": audience_actor_id,
        "recognizer_enabled": recognizer_enabled,
        "recognizer_role": "read-only-certificate-recomputation",
        "authorization_effect": "none",
        "privacy_boundary": {
            "private_payloads_emitted": False,
            "private_evidence_event_ids_only": True,
            "shared_belief_inferred": False,
        },
        "window": {"start_tick": window_start, "end_tick": current_tick},
        "certificates": certificates,
        "input_integrity": {
            "event_input_hash_before": before_hash,
            "event_input_hash_after": after_hash,
            "read_only_verified": before_hash == after_hash,
        },
    }


__all__ = [
    "AFFILIATION_TRANSITIONS",
    "CERTIFICATE_KEYS",
    "ORDINARY_OPERATIONS",
    "OUTCOME_KINDS",
    "PACK_KIND_CERTIFICATE_WINDOW",
    "PACK_KIND_DELIVERY_RESPONSE",
    "PACK_KIND_INTEGRATION",
    "PACK_KIND_PARTICIPATION_AFFILIATION",
    "PACK_KINDS",
    "PRESENTATION_KINDS",
    "RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION",
    "RESIDENT_COORDINATION_CONTRACT_SCHEMA_VERSION",
    "RESIDENT_COORDINATION_ECOSYSTEM_STATE_SCHEMA_VERSION",
    "RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION",
    "RESIDENT_COORDINATION_EXECUTION_SCHEMA_VERSION",
    "RESIDENT_COORDINATION_IMPLEMENTATION_STATUS",
    "RESIDENT_COORDINATION_PROJECTION_SCHEMA_VERSION",
    "RESIDENT_COORDINATION_STATE_SCHEMA_VERSION",
    "RESPONSE_KINDS",
    "build_coordination_proposal",
    "build_coordination_read_projection",
    "build_resident_coordination_contract",
    "build_resident_coordination_parameter_pack",
    "initial_coordination_actor_state",
    "pack_ref",
    "resolve_resident_coordination_packs",
    "validate_coordination_proposal",
    "validate_resident_coordination_contract",
]
