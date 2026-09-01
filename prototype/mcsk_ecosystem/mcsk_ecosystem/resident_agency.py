"""Packet 4A need, goal, and contextual-selection reference contracts.

The module is intentionally opt-in.  It owns no world mutation and provides no
legacy/default parameter fallback.  Executable policy must arrive through an
explicit, preregistered M4A parameter pack before engine integration may use it.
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


RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v7"
RESIDENT_AGENCY_ECOSYSTEM_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v7"
RESIDENT_AGENCY_EVENT_SCHEMA_VERSION = "mcsk-ecosystem-event-v5"
RESIDENT_AGENCY_PROJECTION_SCHEMA_VERSION = "mcsk-resident-action-evidence-v4"

RESIDENT_AGENCY_CONTRACT_SCHEMA_VERSION = "mcsk-resident-agency-config-v1"
RESIDENT_AGENCY_PARAMETER_REGISTRY_SCHEMA_VERSION = (
    "mcsk-resident-agency-parameter-registry-v1"
)
RESIDENT_AGENCY_PARAMETER_PACK_SCHEMA_VERSION = (
    "mcsk-resident-agency-parameter-pack-v1"
)
RESIDENT_AGENCY_EXECUTION_SCHEMA_VERSION = "mcsk-resident-agency-execution-v1"
RESIDENT_AGENCY_STATE_SCHEMA_VERSION = "mcsk-resident-agency-state-v1"
RESIDENT_AGENCY_ACTOR_STATE_SCHEMA_VERSION = "mcsk-resident-agency-actor-state-v1"
RESIDENT_AGENCY_CHOICE_INPUT_POLICY_SCHEMA_VERSION = (
    "mcsk-resident-agency-choice-input-policy-v1"
)
RESIDENT_AGENCY_NEED_POLICY_SCHEMA_VERSION = "mcsk-resident-agency-need-policy-v1"
RESIDENT_AGENCY_NEED_SIGNAL_SCHEMA_VERSION = "mcsk-resident-need-signal-v1"
RESIDENT_AGENCY_GOAL_POLICY_SCHEMA_VERSION = "mcsk-resident-agency-goal-policy-v1"
RESIDENT_AGENCY_GOAL_SCHEMA_VERSION = "mcsk-resident-goal-v1"
RESIDENT_AGENCY_IMPLEMENTATION_STATUS = "M4A_REFERENCE_ONLY"
RESIDENT_AGENCY_PACKET_ID = "M4A"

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
_AGENCY_VALUES_FIELDS = frozenset(
    {
        "need_policy",
        "goal_policy",
        "comparison_policy",
        "knowledge_seeds_by_actor",
        "comparison_evidence_by_operation",
        "choice_input_policy",
        "candidate_limit_u64",
        "remain_reason_vocabulary",
    }
)
_CHOICE_INPUT_POLICY_FIELDS = frozenset(
    {
        "schema_version",
        "driver_id",
        "policy_sha256",
        "player_actor_id",
        "intent_kinds",
        "selection_semantics",
    }
)
_KNOWLEDGE_SEED_FIELDS = frozenset(
    {
        "knowledge_id",
        "source_ref",
        "certainty_u64",
        "supports_domains",
        "physical_spec",
    }
)
_COMPARISON_TEMPLATE_FIELDS = frozenset(
    {
        "progress_kind",
        "time_to_effect_ticks",
        "reversibility",
        "risk_u64",
        "uncertainty_u64",
        "resource_opportunity_cost_u64",
    }
)
_EXECUTION_MODES = frozenset({CALIBRATION_MODE, HOLDOUT_MODE})
_ALLOWED_PACK_STATUSES = frozenset(
    {
        PARAMETER_STATUS_CALIBRATION_ONLY,
        PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
    }
)

# @section:need_signal_contract - exact NeedSignal policy and pure body-pressure derivation

_NEED_POLICY_FIELDS = frozenset(
    {"schema_version", "certainty_scale_u64", "domains"}
)
_NEED_DOMAIN_FIELDS = frozenset(
    {
        "domain",
        "channel",
        "pressure_direction",
        "acceptable_min_i64",
        "acceptable_max_i64",
        "harm_boundary_i64",
        "expected_drift_i64",
        "reversibility",
    }
)
_PRESSURE_DIRECTIONS = frozenset(
    {"below_minimum", "above_maximum", "outside_range"}
)
_REVERSIBILITY_VALUES = frozenset(
    {
        "reversible_with_material_support",
        "partially_reversible",
        "irreversible",
    }
)
_GOAL_POLICY_FIELDS = frozenset(
    {
        "schema_version",
        "emergency_horizon_ticks",
        "domain_context_order",
        "targets",
    }
)
_GOAL_TARGET_FIELDS = frozenset(
    {
        "domain",
        "target_condition",
        "horizon_ticks",
        "pause_condition",
        "replace_condition",
        "abandon_condition",
    }
)
_GOAL_TARGET_CONDITION_FIELDS = frozenset(
    {"channel", "minimum_i64", "maximum_i64"}
)
_GOAL_STATUSES = frozenset(
    {"active", "paused", "completed", "failed", "replaced"}
)
_KNOWLEDGE_ITEM_FIELDS = frozenset(
    {
        "knowledge_id",
        "source_event_id",
        "certainty_u64",
        "supports_domains",
        "physical_spec",
    }
)
_CANDIDATE_SEMANTIC_FIELDS = frozenset(
    {
        "signature",
        "primitives",
        "operation_intent",
        "local_change",
        "expected_observable",
        "target_actor_id",
    }
)
_M4A_OPERATIONS = frozenset(
    {
        "remain",
        "consume_resource",
        "rest_body",
        "gather_resource",
        "move",
        "transform_resource",
    }
)
_KNOWN_CONTEXT_FIELDS = frozenset(
    {
        "own_location_id",
        "known_account_balances",
        "known_object_ids",
        "known_neighbor_ids",
        "known_source_locations",
        "known_recipe_locations",
        "known_rest_supported",
        "known_warming_supported",
        "known_cooling_supported",
        "known_last_rest_tick",
        "current_tick",
        "capabilities",
        "pending_move",
    }
)
_CAPABILITY_FIELDS = frozenset(
    {
        "movement_work_u64",
        "carry_capacity_u64",
        "labor_u64",
        "action_u64",
    }
)
RESIDENT_AGENCY_COMPARISON_POLICY_SCHEMA_VERSION = (
    "mcsk-resident-agency-comparison-policy-v1"
)
_COMPARISON_POLICY_FIELDS = frozenset(
    {
        "schema_version",
        "emergency_horizon_ticks",
        "tie_break_policy_id",
        "criteria",
    }
)
_COMPARISON_CRITERIA = (
    "harm_window_fit",
    "progress",
    "time_to_effect",
    "reversibility",
    "risk",
    "uncertainty",
    "resource_opportunity",
)
_COMPARISON_EVIDENCE_FIELDS = frozenset(
    {
        "progress_kind",
        "time_to_effect_ticks",
        "reversibility",
        "risk_u64",
        "uncertainty_u64",
        "resource_opportunity_cost_u64",
        "evidence_event_ids",
    }
)
_PROGRESS_RANK = {"none": 0, "indirect": 1, "direct": 2}
_REVERSIBILITY_RANK = {
    "irreversible": 0,
    "partially_reversible": 1,
    "reversible": 2,
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _integer(value: Any, label: str) -> int:
    _require(
        isinstance(value, int) and not isinstance(value, bool),
        f"{label} must be an integer",
    )
    return value


def _non_empty_string(value: Any, label: str) -> str:
    _require(isinstance(value, str) and bool(value), f"{label} must be non-empty")
    return value


def validate_need_policy(policy: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and detach one exact M4A NeedSignal derivation policy."""

    _require(isinstance(policy, Mapping), "need policy must be an object")
    _require(set(policy) == _NEED_POLICY_FIELDS, "need policy fields must be exact")
    _require(
        policy["schema_version"] == RESIDENT_AGENCY_NEED_POLICY_SCHEMA_VERSION,
        "need policy schema version is invalid",
    )
    certainty_scale = _integer(
        policy["certainty_scale_u64"], "need certainty scale"
    )
    _require(certainty_scale > 0, "need certainty scale must be positive")
    raw_domains = policy["domains"]
    _require(
        isinstance(raw_domains, list) and bool(raw_domains),
        "need policy domains must be a non-empty list",
    )
    domain_ids: list[str] = []
    channels: list[str] = []
    for raw_domain in raw_domains:
        _require(isinstance(raw_domain, Mapping), "need domain must be an object")
        _require(
            set(raw_domain) == _NEED_DOMAIN_FIELDS,
            "need domain fields must be exact",
        )
        domain_id = _non_empty_string(raw_domain["domain"], "need domain")
        channel = _non_empty_string(raw_domain["channel"], "need channel")
        direction = raw_domain["pressure_direction"]
        _require(
            direction in _PRESSURE_DIRECTIONS,
            f"need domain {domain_id} pressure direction is invalid",
        )
        acceptable_min = _integer(
            raw_domain["acceptable_min_i64"],
            f"need domain {domain_id} acceptable minimum",
        )
        acceptable_max = _integer(
            raw_domain["acceptable_max_i64"],
            f"need domain {domain_id} acceptable maximum",
        )
        _require(
            acceptable_min <= acceptable_max,
            f"need domain {domain_id} acceptable range is inverted",
        )
        harm_boundary = _integer(
            raw_domain["harm_boundary_i64"],
            f"need domain {domain_id} harm boundary",
        )
        _integer(
            raw_domain["expected_drift_i64"],
            f"need domain {domain_id} expected drift",
        )
        _require(
            raw_domain["reversibility"] in _REVERSIBILITY_VALUES,
            f"need domain {domain_id} reversibility is invalid",
        )
        if direction == "below_minimum":
            _require(
                harm_boundary <= acceptable_min,
                f"need domain {domain_id} harm boundary must not exceed its minimum",
            )
        elif direction == "above_maximum":
            _require(
                harm_boundary >= acceptable_max,
                f"need domain {domain_id} harm boundary must not precede its maximum",
            )
        else:
            _require(
                harm_boundary >= max(abs(acceptable_min), abs(acceptable_max)),
                f"need domain {domain_id} absolute harm boundary is invalid",
            )
        domain_ids.append(domain_id)
        channels.append(channel)
    _require(len(domain_ids) == len(set(domain_ids)), "need domains must be unique")
    _require(len(channels) == len(set(channels)), "need channels must be unique")
    return deepcopy(dict(policy))


def _condition_relation(
    *, value: int, acceptable_min: int, acceptable_max: int
) -> str:
    if value < acceptable_min:
        return "below_acceptable"
    if value > acceptable_max:
        return "above_acceptable"
    return "within_acceptable"


def _pressure_is_active(*, value: int, domain: Mapping[str, Any]) -> bool:
    direction = domain["pressure_direction"]
    if direction == "below_minimum":
        return value < domain["acceptable_min_i64"]
    if direction == "above_maximum":
        return value > domain["acceptable_max_i64"]
    return not (
        domain["acceptable_min_i64"]
        <= value
        <= domain["acceptable_max_i64"]
    )


def _distance_and_harm_rate(
    *, value: int, rate: int, domain: Mapping[str, Any]
) -> tuple[int, int]:
    direction = domain["pressure_direction"]
    boundary = domain["harm_boundary_i64"]
    if direction == "below_minimum":
        return max(0, value - boundary), max(0, -rate)
    if direction == "above_maximum":
        return max(0, boundary - value), max(0, rate)
    return max(0, boundary - abs(value)), (
        abs(rate)
        if (value < 0 and rate < 0) or (value > 0 and rate > 0)
        else 0
    )


def _estimated_time_to_harm(
    *, value: int, rate: int, domain: Mapping[str, Any]
) -> int | None:
    distance, harm_rate = _distance_and_harm_rate(
        value=value, rate=rate, domain=domain
    )
    if distance == 0:
        return 0
    if harm_rate == 0:
        return None
    return (distance + harm_rate - 1) // harm_rate


def _trend_toward_harm(
    *, value: int, rate: int, domain: Mapping[str, Any]
) -> str:
    if rate == 0:
        return "steady"
    _, toward_rate = _distance_and_harm_rate(value=value, rate=rate, domain=domain)
    return "toward_harm" if toward_rate > 0 else "away_from_harm"


def derive_need_signals(
    *,
    actor_id: str,
    channels: Mapping[str, Any],
    previous_channels: Mapping[str, Any] | None,
    policy: Mapping[str, Any],
    source_event_ids: Sequence[str],
    blockers_by_domain: Mapping[str, Sequence[str]],
) -> list[dict[str, Any]]:
    """Derive active NeedSignals from one actor's own frozen body evidence.

    This pure function neither names nor selects an operation.  It exposes only
    current pressure, trend, estimated harm horizon, reversibility, evidence,
    and actor-known blockers.
    """

    actor_id = _non_empty_string(actor_id, "need actor_id")
    validated_policy = validate_need_policy(policy)
    _require(isinstance(channels, Mapping), "need channels must be an object")
    _require(
        previous_channels is None or isinstance(previous_channels, Mapping),
        "previous need channels must be an object or null",
    )
    _require(
        isinstance(source_event_ids, Sequence)
        and not isinstance(source_event_ids, (str, bytes))
        and bool(source_event_ids)
        and all(isinstance(item, str) and item for item in source_event_ids),
        "need source_event_ids must be a non-empty string sequence",
    )
    _require(
        len(source_event_ids) == len(set(source_event_ids)),
        "need source_event_ids cannot contain duplicates",
    )
    _require(
        isinstance(blockers_by_domain, Mapping),
        "need blockers_by_domain must be an object",
    )

    signals: list[dict[str, Any]] = []
    for domain in validated_policy["domains"]:
        channel = domain["channel"]
        _require(channel in channels, f"need channel is unavailable: {channel}")
        current_value = _integer(channels[channel], f"need channel {channel}")
        if not _pressure_is_active(value=current_value, domain=domain):
            continue
        if previous_channels is not None:
            _require(
                channel in previous_channels,
                f"previous need channel is unavailable: {channel}",
            )
            previous_value = _integer(
                previous_channels[channel], f"previous need channel {channel}"
            )
            observed_rate = current_value - previous_value
        else:
            observed_rate = 0
        if observed_rate == 0:
            rate = domain["expected_drift_i64"]
            rate_source = "pack_expected_drift"
        else:
            rate = observed_rate
            rate_source = "observed_body_transition"

        raw_blockers = blockers_by_domain.get(domain["domain"], ())
        _require(
            isinstance(raw_blockers, Sequence)
            and not isinstance(raw_blockers, (str, bytes))
            and all(isinstance(item, str) and item for item in raw_blockers),
            f"need blockers are invalid: {domain['domain']}",
        )
        blockers = sorted(set(raw_blockers))
        relation = _condition_relation(
            value=current_value,
            acceptable_min=domain["acceptable_min_i64"],
            acceptable_max=domain["acceptable_max_i64"],
        )
        signal_basis = {
            "actor_id": actor_id,
            "domain": domain["domain"],
            "current_value_i64": current_value,
            "rate_i64": rate,
            "source_event_ids": list(source_event_ids),
            "blockers": blockers,
        }
        signals.append(
            {
                "schema_version": RESIDENT_AGENCY_NEED_SIGNAL_SCHEMA_VERSION,
                "signal_id": (
                    f"need:{actor_id}:{domain['domain']}:"
                    f"{sha256_json(signal_basis)[:16]}"
                ),
                "actor_id": actor_id,
                "domain": domain["domain"],
                "current_condition": {
                    "channel": channel,
                    "value_i64": current_value,
                    "relation_to_acceptable_range": relation,
                },
                "acceptable_range": {
                    "minimum_i64": domain["acceptable_min_i64"],
                    "maximum_i64": domain["acceptable_max_i64"],
                },
                "direction_and_rate": {
                    "delta_i64_per_world_step": rate,
                    "trend": _trend_toward_harm(
                        value=current_value, rate=rate, domain=domain
                    ),
                    "source": rate_source,
                },
                "estimated_time_to_harm": _estimated_time_to_harm(
                    value=current_value, rate=rate, domain=domain
                ),
                "reversibility": domain["reversibility"],
                "certainty_and_evidence": {
                    "certainty_u64": validated_policy["certainty_scale_u64"],
                    "evidence_event_ids": list(source_event_ids),
                },
                "currently_blocked_by": blockers,
                "source_event_ids": list(source_event_ids),
            }
        )
    return sorted(signals, key=lambda item: item["domain"])


# @section:goal_lifecycle_contract - persistent goal creation, pause, replace, resume, and completion
def validate_goal_policy(policy: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and detach one exact goal-lifecycle policy."""

    _require(isinstance(policy, Mapping), "goal policy must be an object")
    _require(set(policy) == _GOAL_POLICY_FIELDS, "goal policy fields must be exact")
    _require(
        policy["schema_version"] == RESIDENT_AGENCY_GOAL_POLICY_SCHEMA_VERSION,
        "goal policy schema version is invalid",
    )
    emergency_horizon = _integer(
        policy["emergency_horizon_ticks"], "goal emergency horizon"
    )
    _require(emergency_horizon > 0, "goal emergency horizon must be positive")
    context_order = policy["domain_context_order"]
    _require(
        isinstance(context_order, list)
        and bool(context_order)
        and all(isinstance(item, str) and item for item in context_order),
        "goal domain context order must be a non-empty string list",
    )
    _require(
        len(context_order) == len(set(context_order)),
        "goal domain context order cannot contain duplicates",
    )
    targets = policy["targets"]
    _require(
        isinstance(targets, list) and bool(targets),
        "goal targets must be a non-empty list",
    )
    target_domains: list[str] = []
    for target in targets:
        _require(isinstance(target, Mapping), "goal target must be an object")
        _require(
            set(target) == _GOAL_TARGET_FIELDS,
            "goal target fields must be exact",
        )
        domain = _non_empty_string(target["domain"], "goal target domain")
        condition = target["target_condition"]
        _require(
            isinstance(condition, Mapping)
            and set(condition) == _GOAL_TARGET_CONDITION_FIELDS,
            f"goal target condition is invalid: {domain}",
        )
        _non_empty_string(condition["channel"], f"goal target channel {domain}")
        minimum = _integer(
            condition["minimum_i64"], f"goal target minimum {domain}"
        )
        maximum = _integer(
            condition["maximum_i64"], f"goal target maximum {domain}"
        )
        _require(minimum <= maximum, f"goal target range is inverted: {domain}")
        _require(
            _integer(target["horizon_ticks"], f"goal horizon {domain}") > 0,
            f"goal horizon must be positive: {domain}",
        )
        for field in (
            "pause_condition",
            "replace_condition",
            "abandon_condition",
        ):
            _non_empty_string(target[field], f"goal {field} {domain}")
        target_domains.append(domain)
    _require(
        len(target_domains) == len(set(target_domains)),
        "goal target domains must be unique",
    )
    _require(
        set(context_order) == set(target_domains),
        "goal context order must exactly cover target domains",
    )
    return deepcopy(dict(policy))


def _validate_need_signal_for_goal(
    value: Mapping[str, Any], *, actor_id: str
) -> None:
    required = {
        "schema_version",
        "signal_id",
        "actor_id",
        "domain",
        "current_condition",
        "acceptable_range",
        "direction_and_rate",
        "estimated_time_to_harm",
        "reversibility",
        "certainty_and_evidence",
        "currently_blocked_by",
        "source_event_ids",
    }
    _require(isinstance(value, Mapping), "goal need signal must be an object")
    _require(set(value) == required, "goal need signal fields must be exact")
    _require(
        value["schema_version"] == RESIDENT_AGENCY_NEED_SIGNAL_SCHEMA_VERSION,
        "goal need signal schema version is invalid",
    )
    _require(value["actor_id"] == actor_id, "goal need signal owner mismatch")
    _non_empty_string(value["signal_id"], "goal need signal_id")
    _non_empty_string(value["domain"], "goal need domain")
    time_to_harm = value["estimated_time_to_harm"]
    _require(
        time_to_harm is None
        or (
            isinstance(time_to_harm, int)
            and not isinstance(time_to_harm, bool)
            and time_to_harm >= 0
        ),
        "goal need harm horizon is invalid",
    )
    blockers = value["currently_blocked_by"]
    _require(
        isinstance(blockers, list)
        and all(isinstance(item, str) and item for item in blockers),
        "goal need blockers are invalid",
    )


def _goal_id(actor_id: str, need_signal: Mapping[str, Any]) -> str:
    basis = {
        "actor_id": actor_id,
        "domain": need_signal["domain"],
        "originating_need_signal_id": need_signal["signal_id"],
    }
    return f"goal:{actor_id}:{need_signal['domain']}:{sha256_json(basis)[:16]}"


def _goal_record(
    *,
    actor_id: str,
    need_signal: Mapping[str, Any],
    target: Mapping[str, Any],
    need_event_id: str,
    status: str,
    transition_reason: str,
    prior: Mapping[str, Any] | None,
) -> dict[str, Any]:
    _require(status in _GOAL_STATUSES, "goal status is invalid")
    origin_event_id = (
        need_event_id if prior is None else prior["originating_need_event_id"]
    )
    origin_signal_id = (
        need_signal["signal_id"]
        if prior is None
        else prior["originating_need_signal_id"]
    )
    progress = [] if prior is None else list(prior["progress_evidence_event_ids"])
    if need_event_id not in progress:
        progress.append(need_event_id)
    return {
        "schema_version": RESIDENT_AGENCY_GOAL_SCHEMA_VERSION,
        "goal_id": _goal_id(actor_id, need_signal) if prior is None else prior["goal_id"],
        "actor_id": actor_id,
        "domain": need_signal["domain"],
        "status": status,
        "target_condition": deepcopy(dict(target["target_condition"])),
        "originating_need_event_id": origin_event_id,
        "originating_need_signal_id": origin_signal_id,
        "horizon_or_deadline": {
            "horizon_ticks": target["horizon_ticks"],
            "estimated_time_to_harm": need_signal["estimated_time_to_harm"],
        },
        "progress_evidence_event_ids": progress,
        "competing_goal_ids": [],
        "transition_reason": transition_reason,
        "prior_goal_event_id": (
            None if prior is None else prior.get("prior_goal_event_id")
        ),
        "abandon_pause_replace_conditions": {
            "abandon": target["abandon_condition"],
            "pause": target["pause_condition"],
            "replace": target["replace_condition"],
        },
    }


def _need_horizon(value: Mapping[str, Any]) -> int | None:
    horizon = value["estimated_time_to_harm"]
    return horizon if isinstance(horizon, int) else None


def transition_goals(
    *,
    actor_id: str,
    need_signals: Sequence[Mapping[str, Any]],
    prior_goals: Sequence[Mapping[str, Any]],
    policy: Mapping[str, Any],
    need_event_id: str,
) -> list[dict[str, Any]]:
    """Apply the minimal pausable/replaced/completed M4A goal lifecycle."""

    actor_id = _non_empty_string(actor_id, "goal actor_id")
    need_event_id = _non_empty_string(need_event_id, "goal need_event_id")
    validated_policy = validate_goal_policy(policy)
    _require(
        isinstance(need_signals, Sequence)
        and not isinstance(need_signals, (str, bytes)),
        "goal need signals must be a sequence",
    )
    _require(
        isinstance(prior_goals, Sequence)
        and not isinstance(prior_goals, (str, bytes)),
        "prior goals must be a sequence",
    )
    needs_by_domain: dict[str, Mapping[str, Any]] = {}
    for need in need_signals:
        _validate_need_signal_for_goal(need, actor_id=actor_id)
        domain = str(need["domain"])
        _require(domain not in needs_by_domain, "goal need domains must be unique")
        needs_by_domain[domain] = need
    targets_by_domain = {
        target["domain"]: target for target in validated_policy["targets"]
    }
    _require(
        set(needs_by_domain).issubset(targets_by_domain),
        "goal need domain lacks a registered target",
    )
    prior_by_domain: dict[str, Mapping[str, Any]] = {}
    for prior in prior_goals:
        _require(isinstance(prior, Mapping), "prior goal must be an object")
        _require(prior.get("actor_id") == actor_id, "prior goal owner mismatch")
        domain = _non_empty_string(prior.get("domain"), "prior goal domain")
        _require(domain not in prior_by_domain, "prior goal domains must be unique")
        _require(prior.get("status") in _GOAL_STATUSES, "prior goal status is invalid")
        prior_by_domain[domain] = prior

    current_active_domain = next(
        (
            domain
            for domain, goal in prior_by_domain.items()
            if goal["status"] == "active"
        ),
        None,
    )
    rank = {
        domain: index
        for index, domain in enumerate(validated_policy["domain_context_order"])
    }
    emergency_domains = [
        domain
        for domain, need in needs_by_domain.items()
        if _need_horizon(need) is not None
        and _need_horizon(need)
        <= validated_policy["emergency_horizon_ticks"]
    ]
    emergency_domain = (
        min(
            emergency_domains,
            key=lambda domain: (_need_horizon(needs_by_domain[domain]), rank[domain]),
        )
        if emergency_domains
        else None
    )
    selected_domain: str | None = None
    displaced_status: str | None = None
    displaced_reason: str | None = None
    if current_active_domain in needs_by_domain:
        assert current_active_domain is not None
        current_need = needs_by_domain[current_active_domain]
        current_horizon = _need_horizon(current_need)
        emergency_preempts = bool(
            emergency_domain is not None
            and emergency_domain != current_active_domain
            and (
                current_horizon is None
                or current_horizon
                > validated_policy["emergency_horizon_ticks"]
                or _need_horizon(needs_by_domain[emergency_domain])
                < current_horizon
            )
        )
        if emergency_preempts:
            selected_domain = emergency_domain
            displaced_status = "paused"
            displaced_reason = "more_immediate_reversible_harm"
        elif (
            current_horizon is not None
            and current_horizon
            <= validated_policy["emergency_horizon_ticks"]
        ):
            selected_domain = current_active_domain
        else:
            startable_competitors = [
                need
                for domain, need in needs_by_domain.items()
                if domain != current_active_domain
                and not need["currently_blocked_by"]
            ]
            if current_need["currently_blocked_by"] and startable_competitors:
                displaced_status = "replaced"
                displaced_reason = "known_blocker_with_startable_competitor"
            if displaced_status is None:
                selected_domain = current_active_domain

    if selected_domain is None and emergency_domain is not None:
        selected_domain = emergency_domain

    selectable_domains = [
        domain
        for domain, need in needs_by_domain.items()
        if not need["currently_blocked_by"]
        and domain != current_active_domain
    ]
    if selected_domain is None and selectable_domains:
        paused_domains = [
            domain
            for domain in selectable_domains
            if prior_by_domain.get(domain, {}).get("status") == "paused"
        ]
        pool = paused_domains if paused_domains else selectable_domains
        selected_domain = min(
            pool,
            key=lambda domain: (
                _need_horizon(needs_by_domain[domain]) is None,
                _need_horizon(needs_by_domain[domain])
                if _need_horizon(needs_by_domain[domain]) is not None
                else 0,
                rank[domain],
            ),
        )
    if selected_domain is None and current_active_domain in needs_by_domain:
        selected_domain = current_active_domain
        displaced_status = None
        displaced_reason = None
    if selected_domain is None and needs_by_domain:
        selected_domain = min(needs_by_domain, key=lambda domain: rank[domain])

    records: list[dict[str, Any]] = []
    all_domains = set(prior_by_domain) | set(needs_by_domain)
    for domain in sorted(all_domains):
        prior = prior_by_domain.get(domain)
        need = needs_by_domain.get(domain)
        if need is None:
            if prior is None:
                continue
            completed = deepcopy(dict(prior))
            if completed["status"] not in {"completed", "failed", "replaced"}:
                completed["status"] = "completed"
                completed["transition_reason"] = "need_no_longer_present"
            records.append(completed)
            continue
        target = targets_by_domain[domain]
        if domain == current_active_domain and displaced_status is not None:
            status = displaced_status
            reason = str(displaced_reason)
        elif domain == selected_domain:
            status = "active"
            if prior is None:
                reason = "need_became_actionable"
            elif prior["status"] == "paused":
                reason = "resumed"
            else:
                reason = "continued"
        else:
            status = "paused"
            reason = (
                "competing_need_deferred"
                if prior is None or prior["status"] != "paused"
                else "continued_paused"
            )
        records.append(
            _goal_record(
                actor_id=actor_id,
                need_signal=need,
                target=target,
                need_event_id=need_event_id,
                status=status,
                transition_reason=reason,
                prior=prior,
            )
        )

    live_goal_ids = [
        record["goal_id"]
        for record in records
        if record["status"] in {"active", "paused"}
    ]
    for record in records:
        record["competing_goal_ids"] = sorted(
            goal_id for goal_id in live_goal_ids if goal_id != record["goal_id"]
        )
    return records


# @section:actor_local_candidate_generation - source-backed physical affordances without target leakage
def _validate_active_goal(value: Mapping[str, Any], *, actor_id: str) -> None:
    _require(isinstance(value, Mapping), "active goal must be an object")
    _require(value.get("schema_version") == RESIDENT_AGENCY_GOAL_SCHEMA_VERSION, "active goal schema version is invalid")
    _require(value.get("actor_id") == actor_id, "active goal owner mismatch")
    _require(value.get("status") == "active", "candidate generation requires one active goal")
    _non_empty_string(value.get("goal_id"), "active goal_id")
    _non_empty_string(value.get("domain"), "active goal domain")


def _candidate_from_spec(
    *, actor_id: str, spec: Mapping[str, Any], observation: Mapping[str, Any]
) -> dict[str, Any]:
    operation = spec["operation"]
    if operation == "consume_resource":
        resource = _non_empty_string(spec.get("resource"), "consume resource")
        source_account = _non_empty_string(
            spec.get("source_account_id"), "consume source account"
        )
        return {
            "signature": f"consume:{resource}:{source_account}",
            "primitives": ["consume_owned_resource"],
            "operation_intent": f"consume-{resource}",
            "local_change": f"transfer-one-{resource}-to-consumed-sink",
            "expected_observable": "resource-transfer-settled-or-rejected",
            "target_actor_id": actor_id,
        }
    if operation == "gather_resource":
        source_id = _non_empty_string(spec.get("source_id"), "gather source_id")
        return {
            "signature": f"gather:{source_id}",
            "primitives": ["gather_from_known_local_source"],
            "operation_intent": f"gather-from-{source_id}",
            "local_change": "transfer-source-material-to-carried-account",
            "expected_observable": "resource-transfer-settled-or-rejected",
            "target_actor_id": actor_id,
        }
    if operation == "move":
        from_location = _non_empty_string(
            spec.get("from_location_id"), "move from_location_id"
        )
        to_location = _non_empty_string(
            spec.get("to_location_id"), "move to_location_id"
        )
        return {
            "signature": f"move:{from_location}:{to_location}",
            "primitives": ["traverse_known_adjacent_path"],
            "operation_intent": f"move-from-{from_location}-to-{to_location}",
            "local_change": "advance-one-directed-edge",
            "expected_observable": "movement-settled-or-rejected",
            "target_actor_id": actor_id,
        }
    if operation == "rest_body":
        location_id = _non_empty_string(
            observation.get("own_location_id"), "rest location"
        )
        return {
            "signature": f"rest:{location_id}",
            "primitives": ["rest_at_current_location"],
            "operation_intent": "rest-at-current-location",
            "local_change": "spend-one-world-step-resting",
            "expected_observable": "rest-settled-or-rejected",
            "target_actor_id": actor_id,
        }
    if operation == "transform_resource":
        recipe_id = _non_empty_string(spec.get("recipe_id"), "transform recipe_id")
        return {
            "signature": f"transform:{recipe_id}",
            "primitives": ["apply_known_local_recipe"],
            "operation_intent": f"apply-recipe-{recipe_id}",
            "local_change": "exchange-explicit-input-for-explicit-output",
            "expected_observable": "resource-transform-settled-or-rejected",
            "target_actor_id": actor_id,
        }
    raise ContractViolation(f"M4A knowledge operation is unsupported: {operation}")


def _remain_candidate(actor_id: str) -> dict[str, Any]:
    return {
        "signature": "remain:observe-local",
        "primitives": ["remain_at_location", "observe_local_context"],
        "operation_intent": "remain-at-current-location",
        "local_change": "none",
        "expected_observable": "actor-remained-at-location",
        "target_actor_id": actor_id,
    }


def generate_agency_candidates(
    *,
    actor_id: str,
    active_goal: Mapping[str, Any] | None,
    knowledge_items: Sequence[Mapping[str, Any]],
    observation: Mapping[str, Any],
    decision_source_event_id: str | None = None,
) -> dict[str, Any]:
    """Generate only actor-known, source-backed physical candidates.

    The active goal filters which affordance records are relevant, but no goal,
    fixture, script, target outcome, or tick is encoded into candidate semantics.
    Subject-known hard blockers are assessed by the next pipeline stage.
    """

    actor_id = _non_empty_string(actor_id, "candidate actor_id")
    if active_goal is not None:
        _validate_active_goal(active_goal, actor_id=actor_id)
    else:
        decision_source_event_id = _non_empty_string(
            decision_source_event_id, "idle candidate source event"
        )
    _require(
        isinstance(observation, Mapping)
        and set(observation) == {"own_location_id", "own_account_id"},
        "candidate observation fields must be exact",
    )
    _non_empty_string(observation["own_location_id"], "candidate own location")
    _non_empty_string(observation["own_account_id"], "candidate own account")
    _require(
        isinstance(knowledge_items, Sequence)
        and not isinstance(knowledge_items, (str, bytes)),
        "candidate knowledge must be a sequence",
    )

    candidates: list[dict[str, Any]] = []
    specs: dict[str, dict[str, Any]] = {}
    origins: dict[str, dict[str, Any]] = {}
    knowledge_ids: list[str] = []
    for raw_item in knowledge_items:
        _require(isinstance(raw_item, Mapping), "knowledge item must be an object")
        _require(
            set(raw_item) == _KNOWLEDGE_ITEM_FIELDS,
            "knowledge item fields must be exact",
        )
        knowledge_id = _non_empty_string(
            raw_item["knowledge_id"], "knowledge item ID"
        )
        _require(knowledge_id not in knowledge_ids, "knowledge item IDs must be unique")
        knowledge_ids.append(knowledge_id)
        source_event_id = _non_empty_string(
            raw_item["source_event_id"], "knowledge source event"
        )
        certainty = _integer(
            raw_item["certainty_u64"], "knowledge certainty"
        )
        _require(0 <= certainty <= 100, "knowledge certainty is outside its scale")
        supports = raw_item["supports_domains"]
        _require(
            isinstance(supports, list)
            and bool(supports)
            and all(isinstance(item, str) and item for item in supports)
            and len(supports) == len(set(supports)),
            "knowledge supports_domains are invalid",
        )
        if active_goal is None or active_goal["domain"] not in supports:
            continue
        spec = raw_item["physical_spec"]
        _require(isinstance(spec, Mapping), "knowledge physical_spec must be an object")
        operation = spec.get("operation")
        _require(
            operation in _M4A_OPERATIONS and operation != "remain",
            "knowledge physical operation is outside M4A",
        )
        _require(
            spec.get("target_actor_id") == actor_id,
            "knowledge physical target must be the knowing actor",
        )
        candidate = _candidate_from_spec(
            actor_id=actor_id, spec=spec, observation=observation
        )
        _require(
            set(candidate) == _CANDIDATE_SEMANTIC_FIELDS,
            "generated candidate semantic fields are invalid",
        )
        signature = candidate["signature"]
        _require(signature not in specs, "knowledge candidates collide by signature")
        candidates.append(candidate)
        specs[signature] = deepcopy(dict(spec))
        origins[signature] = {
            "affordance_id": knowledge_id,
            "knowledge_id": knowledge_id,
            "source_event_id": source_event_id,
            "certainty_u64": certainty,
            "contributing_goal_id": active_goal["goal_id"],
            "reason": "source-backed-affordance",
        }

    candidates.sort(key=lambda item: item["signature"])
    remain = _remain_candidate(actor_id)
    candidates.append(remain)
    specs[remain["signature"]] = {
        "operation": "remain",
        "target_actor_id": actor_id,
    }
    origins[remain["signature"]] = {
        "affordance_id": "current-location-observation",
        "knowledge_id": None,
        "source_event_id": (
            decision_source_event_id
            if active_goal is None
            else active_goal["originating_need_event_id"]
        ),
        "certainty_u64": 100,
        "contributing_goal_id": (
            None if active_goal is None else active_goal["goal_id"]
        ),
        "reason": (
            "goal-not-actionable-this-step"
            if active_goal is None
            else "need-without-known-affordance"
            if len(candidates) == 1
            else "goal-not-actionable-this-step"
        ),
    }
    return {
        "candidates": deepcopy(candidates),
        "specs": deepcopy(specs),
        "origins": deepcopy(origins),
        "candidate_projection_sha256": sha256_json(candidates),
    }


# @section:subject_known_feasibility - hard blockers known by the actor before authoritative attempt
def _validate_known_context(value: Mapping[str, Any]) -> dict[str, Any]:
    _require(isinstance(value, Mapping), "known feasibility context must be an object")
    _require(
        set(value) == _KNOWN_CONTEXT_FIELDS,
        "known feasibility context fields must be exact",
    )
    _non_empty_string(value["own_location_id"], "known own location")
    for field in ("known_object_ids", "known_neighbor_ids"):
        items = value[field]
        _require(
            isinstance(items, list)
            and all(isinstance(item, str) and item for item in items)
            and len(items) == len(set(items)),
            f"known feasibility {field} is invalid",
        )
    balances = value["known_account_balances"]
    _require(isinstance(balances, Mapping), "known account balances must be an object")
    for account_id, resources in balances.items():
        _non_empty_string(account_id, "known account ID")
        _require(isinstance(resources, Mapping), "known account resources must be an object")
        for resource, amount in resources.items():
            _non_empty_string(resource, "known resource")
            _require(
                _integer(amount, f"known {account_id}/{resource} balance") >= 0,
                "known resource balance cannot be negative",
            )
    for field in ("known_source_locations", "known_recipe_locations"):
        locations = value[field]
        _require(isinstance(locations, Mapping), f"{field} must be an object")
        for item_id, location_id in locations.items():
            _non_empty_string(item_id, f"{field} item ID")
            _non_empty_string(location_id, f"{field} location ID")
    for field, label in (
        ("known_rest_supported", "rest"),
        ("known_warming_supported", "warming"),
        ("known_cooling_supported", "cooling"),
    ):
        _require(
            value[field] in {True, False, None},
            f"known {label} support must be true, false, or null",
        )
    current_tick = _integer(value["current_tick"], "known current tick")
    _require(current_tick > 0, "known current tick must be positive")
    last_rest_tick = value["known_last_rest_tick"]
    _require(
        last_rest_tick is None
        or (
            isinstance(last_rest_tick, int)
            and not isinstance(last_rest_tick, bool)
            and 0 <= last_rest_tick < current_tick
        ),
        "known last rest tick is invalid",
    )
    capabilities = value["capabilities"]
    _require(
        isinstance(capabilities, Mapping)
        and set(capabilities) == _CAPABILITY_FIELDS,
        "known capabilities fields must be exact",
    )
    for field in sorted(_CAPABILITY_FIELDS):
        _require(
            _integer(capabilities[field], f"known capability {field}") >= 0,
            f"known capability {field} cannot be negative",
        )
    pending = value["pending_move"]
    _require(
        pending is None or isinstance(pending, Mapping),
        "known pending move must be an object or null",
    )
    return deepcopy(dict(value))


def _known_balance_status(
    *,
    context: Mapping[str, Any],
    account_id: str,
    resource: str,
    amount: int,
    blockers: list[str],
    uncertainties: list[str],
) -> None:
    balances = context["known_account_balances"]
    if account_id not in balances or resource not in balances[account_id]:
        uncertainties.append("resource_balance_not_currently_known")
    elif balances[account_id][resource] < amount:
        blockers.append("known_insufficient_resource")


def assess_candidate_feasibility(
    *,
    actor_id: str,
    candidates: Sequence[Mapping[str, Any]],
    specs: Mapping[str, Mapping[str, Any]],
    origins: Mapping[str, Mapping[str, Any]],
    known_context: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    """Assess hard startability using only actor-known evidence.

    Unknown world truth is recorded as uncertainty and remains startable.  The
    authoritative attempt/resolver/settlement chain is responsible for actual
    feasibility and can therefore reject a stale or mistaken belief.
    """

    actor_id = _non_empty_string(actor_id, "feasibility actor_id")
    context = _validate_known_context(known_context)
    _require(
        isinstance(candidates, Sequence)
        and not isinstance(candidates, (str, bytes))
        and bool(candidates),
        "feasibility candidates must be a non-empty sequence",
    )
    _require(isinstance(specs, Mapping), "feasibility specs must be an object")
    _require(isinstance(origins, Mapping), "feasibility origins must be an object")
    signatures: list[str] = []
    for candidate in candidates:
        _require(
            isinstance(candidate, Mapping)
            and set(candidate) == _CANDIDATE_SEMANTIC_FIELDS,
            "feasibility candidate fields are invalid",
        )
        signature = _non_empty_string(
            candidate["signature"], "feasibility candidate signature"
        )
        _require(candidate["target_actor_id"] == actor_id, "feasibility candidate owner mismatch")
        signatures.append(signature)
    _require(len(signatures) == len(set(signatures)), "feasibility signatures must be unique")
    _require(set(specs) == set(signatures), "feasibility specs must exactly cover candidates")
    _require(set(origins) == set(signatures), "feasibility origins must exactly cover candidates")

    assessments: dict[str, dict[str, Any]] = {}
    for signature in signatures:
        spec = specs[signature]
        origin = origins[signature]
        _require(isinstance(spec, Mapping), "feasibility physical spec must be an object")
        _require(isinstance(origin, Mapping), "feasibility origin must be an object")
        operation = spec.get("operation")
        _require(operation in _M4A_OPERATIONS, "feasibility operation is outside M4A")
        _require(spec.get("target_actor_id") == actor_id, "feasibility physical target mismatch")
        source_event_id = _non_empty_string(
            origin.get("source_event_id"), "feasibility source event"
        )
        blockers: list[str] = []
        uncertainties: list[str] = []
        capabilities = context["capabilities"]

        if operation != "remain" and capabilities["action_u64"] == 0:
            blockers.append("known_action_capability_unavailable")
        if operation == "consume_resource":
            _known_balance_status(
                context=context,
                account_id=_non_empty_string(spec.get("source_account_id"), "consume source account"),
                resource=_non_empty_string(spec.get("resource"), "consume resource"),
                amount=_integer(spec.get("amount"), "consume amount"),
                blockers=blockers,
                uncertainties=uncertainties,
            )
            if (
                spec.get("resource") == "basic_care"
                and spec.get("operation_domain") == "body_basic_care"
                and context["known_last_rest_tick"]
                != context["current_tick"] - 1
            ):
                blockers.append("known_prior_rest_unmet")
            operation_domain = spec.get("operation_domain")
            if operation_domain == "body_warming":
                if context["known_warming_supported"] is False:
                    blockers.append("known_warming_unsupported_here")
                elif context["known_warming_supported"] is None:
                    uncertainties.append(
                        "warming_support_not_currently_known"
                    )
            elif operation_domain == "body_cooling":
                if context["known_cooling_supported"] is False:
                    blockers.append("known_cooling_unsupported_here")
                elif context["known_cooling_supported"] is None:
                    uncertainties.append(
                        "cooling_support_not_currently_known"
                    )
        elif operation == "gather_resource":
            source_id = _non_empty_string(spec.get("source_id"), "gather source ID")
            known_source_locations = context["known_source_locations"]
            if source_id not in known_source_locations:
                uncertainties.append("source_location_not_currently_known")
            elif known_source_locations[source_id] != context["own_location_id"]:
                blockers.append("known_source_not_local")
            required_tool = spec.get("required_tool_object_id")
            if required_tool is not None:
                _non_empty_string(required_tool, "gather required tool")
                if required_tool not in context["known_object_ids"]:
                    blockers.append("known_required_tool_unavailable")
            if capabilities["labor_u64"] == 0:
                blockers.append("known_labor_capability_unavailable")
            amount = _integer(spec.get("amount"), "gather amount")
            if amount > capabilities["carry_capacity_u64"]:
                blockers.append("known_carry_capacity_insufficient")
        elif operation == "move":
            from_location = _non_empty_string(
                spec.get("from_location_id"), "move from location"
            )
            to_location = _non_empty_string(
                spec.get("to_location_id"), "move to location"
            )
            if from_location != context["own_location_id"]:
                blockers.append("known_move_origin_mismatch")
            if to_location not in context["known_neighbor_ids"]:
                blockers.append("known_path_not_adjacent")
            if capabilities["movement_work_u64"] == 0:
                blockers.append("known_movement_capability_unavailable")
            pending = context["pending_move"]
            if pending is not None and pending.get("to_scene_id") != to_location:
                blockers.append("known_pending_move_conflict")
        elif operation == "rest_body":
            if context["known_rest_supported"] is False:
                blockers.append("known_rest_unsupported_here")
            elif context["known_rest_supported"] is None:
                uncertainties.append("rest_support_not_currently_known")
        elif operation == "transform_resource":
            recipe_id = _non_empty_string(spec.get("recipe_id"), "transform recipe ID")
            recipe_locations = context["known_recipe_locations"]
            if recipe_id not in recipe_locations:
                uncertainties.append("recipe_location_not_currently_known")
            elif recipe_locations[recipe_id] != context["own_location_id"]:
                blockers.append("known_recipe_not_local")
            required_tool = spec.get("required_tool_object_id")
            if required_tool is not None and required_tool not in context["known_object_ids"]:
                blockers.append("known_required_tool_unavailable")
            if capabilities["labor_u64"] == 0:
                blockers.append("known_labor_capability_unavailable")
            _known_balance_status(
                context=context,
                account_id=_non_empty_string(spec.get("input_account_id"), "transform input account"),
                resource=_non_empty_string(spec.get("input_resource"), "transform input resource"),
                amount=_integer(spec.get("input_amount_u64"), "transform input amount"),
                blockers=blockers,
                uncertainties=uncertainties,
            )

        blocker_codes = sorted(set(blockers))
        uncertainty_codes = sorted(set(uncertainties))
        assessments[signature] = {
            "status": "known_blocked" if blocker_codes else "startable",
            "blocker_codes": blocker_codes,
            "uncertainty_codes": uncertainty_codes,
            "evidence_event_ids": [source_event_id],
            "physical_commitment_sha256": sha256_json(spec),
        }
    return deepcopy(assessments)


# @section:contextual_partial_order - pairwise dominance and bounded source-backed tie resolution
def validate_comparison_policy(policy: Mapping[str, Any]) -> dict[str, Any]:
    _require(isinstance(policy, Mapping), "comparison policy must be an object")
    _require(
        set(policy) == _COMPARISON_POLICY_FIELDS,
        "comparison policy fields must be exact",
    )
    _require(
        policy["schema_version"]
        == RESIDENT_AGENCY_COMPARISON_POLICY_SCHEMA_VERSION,
        "comparison policy schema version is invalid",
    )
    _require(
        _integer(policy["emergency_horizon_ticks"], "comparison emergency horizon")
        > 0,
        "comparison emergency horizon must be positive",
    )
    _non_empty_string(policy["tie_break_policy_id"], "comparison tie-break policy")
    _require(
        policy["tie_break_policy_id"] == "source-backed-frontier-keyed-v1",
        "comparison tie-break policy is unsupported",
    )
    criteria = policy["criteria"]
    _require(
        isinstance(criteria, list)
        and tuple(criteria) == _COMPARISON_CRITERIA,
        "comparison criteria order must be exact",
    )
    return deepcopy(dict(policy))


def _validate_comparison_evidence(
    value: Mapping[str, Any], *, signature: str
) -> dict[str, Any]:
    _require(isinstance(value, Mapping), f"comparison evidence is invalid: {signature}")
    _require(
        set(value) == _COMPARISON_EVIDENCE_FIELDS,
        f"comparison evidence fields are invalid: {signature}",
    )
    _require(
        value["progress_kind"] in _PROGRESS_RANK,
        f"comparison progress is invalid: {signature}",
    )
    time_to_effect = value["time_to_effect_ticks"]
    _require(
        time_to_effect is None
        or (
            isinstance(time_to_effect, int)
            and not isinstance(time_to_effect, bool)
            and time_to_effect >= 0
        ),
        f"comparison time to effect is invalid: {signature}",
    )
    _require(
        value["reversibility"] in _REVERSIBILITY_RANK,
        f"comparison reversibility is invalid: {signature}",
    )
    for field in (
        "risk_u64",
        "uncertainty_u64",
        "resource_opportunity_cost_u64",
    ):
        _require(
            _integer(value[field], f"comparison {field} {signature}") >= 0,
            f"comparison {field} cannot be negative: {signature}",
        )
    event_ids = value["evidence_event_ids"]
    _require(
        isinstance(event_ids, list)
        and bool(event_ids)
        and all(isinstance(item, str) and item for item in event_ids)
        and len(event_ids) == len(set(event_ids)),
        f"comparison evidence lineage is invalid: {signature}",
    )
    return deepcopy(dict(value))


def _harm_window_fit(evidence: Mapping[str, Any], horizon: int | None) -> bool:
    time_to_effect = evidence["time_to_effect_ticks"]
    return (
        horizon is not None
        and evidence["progress_kind"] != "none"
        and isinstance(time_to_effect, int)
        and time_to_effect <= horizon
    )


def _pairwise_relation(
    *,
    left: Mapping[str, Any],
    right: Mapping[str, Any],
    harm_horizon: int | None,
    goal_horizon: int | None,
    emergency_horizon: int,
) -> tuple[str, str]:
    if harm_horizon is not None and harm_horizon <= emergency_horizon:
        left_fit = _harm_window_fit(left, harm_horizon)
        right_fit = _harm_window_fit(right, harm_horizon)
        if left_fit != right_fit:
            return (
                ("left_preferred", "harm_window_fit")
                if left_fit
                else ("right_preferred", "harm_window_fit")
            )
        if left_fit and right_fit:
            left_time = left["time_to_effect_ticks"]
            right_time = right["time_to_effect_ticks"]
            if left_time != right_time:
                return (
                    (
                        "left_preferred",
                        "harm_window_time_to_effect",
                    )
                    if left_time < right_time
                    else (
                        "right_preferred",
                        "harm_window_time_to_effect",
                    )
                )
    if goal_horizon is not None:
        left_progresses = (
            left["progress_kind"] != "none"
            and isinstance(left["time_to_effect_ticks"], int)
            and left["time_to_effect_ticks"] <= goal_horizon
        )
        right_progresses = (
            right["progress_kind"] != "none"
            and isinstance(right["time_to_effect_ticks"], int)
            and right["time_to_effect_ticks"] <= goal_horizon
        )
        if left_progresses != right_progresses:
            return (
                ("left_preferred", "progress")
                if left_progresses
                else ("right_preferred", "progress")
            )

    directions: list[tuple[str, int]] = []
    progress_delta = _PROGRESS_RANK[left["progress_kind"]] - _PROGRESS_RANK[
        right["progress_kind"]
    ]
    if progress_delta:
        directions.append(("progress", 1 if progress_delta > 0 else -1))
    left_time = left["time_to_effect_ticks"]
    right_time = right["time_to_effect_ticks"]
    if isinstance(left_time, int) and isinstance(right_time, int) and left_time != right_time:
        directions.append(("time_to_effect", 1 if left_time < right_time else -1))
    reversible_delta = _REVERSIBILITY_RANK[left["reversibility"]] - _REVERSIBILITY_RANK[
        right["reversibility"]
    ]
    if reversible_delta:
        directions.append(
            ("reversibility", 1 if reversible_delta > 0 else -1)
        )
    for criterion, field in (
        ("risk", "risk_u64"),
        ("uncertainty", "uncertainty_u64"),
        ("resource_opportunity", "resource_opportunity_cost_u64"),
    ):
        if left[field] != right[field]:
            directions.append((criterion, 1 if left[field] < right[field] else -1))
    if not directions:
        return "incomparable", "evidence_equivalent"
    direction_values = {direction for _, direction in directions}
    if len(direction_values) > 1:
        return "incomparable", "contextual_tradeoff"
    winning_criterion = directions[0][0]
    return (
        ("left_preferred", winning_criterion)
        if next(iter(direction_values)) > 0
        else ("right_preferred", winning_criterion)
    )


def compare_agency_candidates(
    *,
    actor_id: str,
    active_goal: Mapping[str, Any] | None,
    candidates: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, Mapping[str, Any]],
    comparison_evidence: Mapping[str, Mapping[str, Any]],
    origins: Mapping[str, Mapping[str, Any]],
    policy: Mapping[str, Any],
    seed: int,
    world_step: int,
) -> dict[str, Any]:
    """Build a contextual partial order and resolve only its sourced frontier."""

    actor_id = _non_empty_string(actor_id, "comparison actor_id")
    if active_goal is None:
        goal_id = f"no-active-goal:{actor_id}"
    else:
        _require(active_goal.get("actor_id") == actor_id, "comparison goal owner mismatch")
        _require(active_goal.get("status") == "active", "comparison goal must be active")
        goal_id = _non_empty_string(active_goal.get("goal_id"), "comparison goal_id")
    validated_policy = validate_comparison_policy(policy)
    _require(_integer(seed, "comparison seed") > 0, "comparison seed must be positive")
    _require(
        _integer(world_step, "comparison world step") > 0,
        "comparison world step must be positive",
    )
    _require(
        isinstance(candidates, Sequence)
        and not isinstance(candidates, (str, bytes))
        and bool(candidates),
        "comparison candidates must be non-empty",
    )
    signatures = [
        _non_empty_string(candidate.get("signature"), "comparison signature")
        for candidate in candidates
    ]
    _require(len(signatures) == len(set(signatures)), "comparison signatures must be unique")
    signature_set = set(signatures)
    for mapping, label in (
        (assessments, "assessments"),
        (comparison_evidence, "evidence"),
        (origins, "origins"),
    ):
        _require(isinstance(mapping, Mapping), f"comparison {label} must be an object")
        _require(set(mapping) == signature_set, f"comparison {label} must exactly cover candidates")

    validated_evidence = {
        signature: _validate_comparison_evidence(
            comparison_evidence[signature], signature=signature
        )
        for signature in signatures
    }
    startable: list[str] = []
    preserved: dict[str, str] = {}
    for signature in signatures:
        assessment = assessments[signature]
        _require(isinstance(assessment, Mapping), "comparison assessment must be an object")
        status = assessment.get("status")
        _require(status in {"startable", "known_blocked"}, "comparison assessment status is invalid")
        origin = origins[signature]
        _require(isinstance(origin, Mapping), "comparison origin must be an object")
        _non_empty_string(origin.get("source_event_id"), "comparison origin source")
        _non_empty_string(origin.get("reason"), "comparison origin reason")
        if status == "known_blocked":
            blockers = assessment.get("blocker_codes")
            _require(
                isinstance(blockers, list) and bool(blockers),
                "known-blocked comparison item requires blocker codes",
            )
            preserved[signature] = "known_blocked:" + ",".join(sorted(blockers))
        else:
            startable.append(signature)
    _require(bool(startable), "comparison requires at least one startable candidate")

    horizon_record = (
        {"estimated_time_to_harm": None}
        if active_goal is None
        else active_goal.get("horizon_or_deadline")
    )
    _require(isinstance(horizon_record, Mapping), "comparison goal horizon is unavailable")
    harm_horizon = horizon_record.get("estimated_time_to_harm")
    goal_horizon = horizon_record.get("horizon_ticks")
    _require(
        harm_horizon is None
        or (
            isinstance(harm_horizon, int)
            and not isinstance(harm_horizon, bool)
            and harm_horizon >= 0
        ),
        "comparison goal harm horizon is invalid",
    )
    _require(
        goal_horizon is None
        or (
            isinstance(goal_horizon, int)
            and not isinstance(goal_horizon, bool)
            and goal_horizon > 0
        ),
        "comparison goal action horizon is invalid",
    )

    dominated_by: dict[str, tuple[str, str]] = {}
    relations: list[dict[str, Any]] = []
    ordered_startable = sorted(startable)
    for left_index, left_signature in enumerate(ordered_startable):
        for right_signature in ordered_startable[left_index + 1 :]:
            relation, criterion = _pairwise_relation(
                left=validated_evidence[left_signature],
                right=validated_evidence[right_signature],
                harm_horizon=harm_horizon,
                goal_horizon=goal_horizon,
                emergency_horizon=validated_policy["emergency_horizon_ticks"],
            )
            relations.append(
                {
                    "left_signature": left_signature,
                    "right_signature": right_signature,
                    "relation": relation,
                    "criterion": criterion,
                    "evidence_event_ids": sorted(
                        set(validated_evidence[left_signature]["evidence_event_ids"])
                        | set(validated_evidence[right_signature]["evidence_event_ids"])
                    ),
                }
            )
            if relation == "left_preferred":
                dominated_by[right_signature] = (left_signature, criterion)
            elif relation == "right_preferred":
                dominated_by[left_signature] = (right_signature, criterion)
    frontier = sorted(
        signature for signature in startable if signature not in dominated_by
    )
    _require(bool(frontier), "comparison produced an empty nondominated frontier")

    if len(frontier) == 1:
        selected_signature = frontier[0]
        ranked = list(frontier)
        tie_break_record = {
            "applied": False,
            "policy_id": validated_policy["tie_break_policy_id"],
            "key_input_sha256": None,
            "ranked_signatures": ranked,
            "selected_signature": selected_signature,
        }
        unresolved: list[str] = []
    else:
        key_input = {
            "seed": seed,
            "world_step": world_step,
            "actor_id": actor_id,
            "active_goal_id": goal_id,
            "frontier_signatures": frontier,
            "policy_id": validated_policy["tie_break_policy_id"],
        }
        ranked = sorted(
            frontier,
            key=lambda signature: (
                keyed_u64(
                    seed,
                    validated_policy["tie_break_policy_id"],
                    world_step,
                    actor_id,
                    goal_id,
                    tuple(frontier),
                    signature,
                ),
                signature,
            ),
        )
        selected_signature = ranked[0]
        unresolved = list(frontier)
        tie_break_record = {
            "applied": True,
            "policy_id": validated_policy["tie_break_policy_id"],
            "key_input_sha256": sha256_json(key_input),
            "ranked_signatures": ranked,
            "selected_signature": selected_signature,
        }
    for signature, (_, criterion) in dominated_by.items():
        preserved[signature] = f"dominated:{criterion}"
    for signature in frontier:
        if signature != selected_signature:
            preserved[signature] = "unresolved_tie_break"

    return {
        "feasible_signatures": ordered_startable,
        "pairwise_relations": relations,
        "nondominated_frontier": frontier,
        "preserved_unselected": {key: preserved[key] for key in sorted(preserved)},
        "unresolved_signatures": unresolved,
        "tie_break_record": tie_break_record,
        "selected_signature": selected_signature,
    }


# @section:parameter_registry_and_contract - D7 preregistered packs, execution binding, and fail-closed resolution
def _validate_preregistration(value: Mapping[str, Any]) -> dict[str, Any]:
    _require(isinstance(value, Mapping), "agency preregistration must be an object")
    _require(
        set(value) == _PREREGISTRATION_FIELDS,
        "agency preregistration fields must be exact",
    )
    _require(value["mode"] in _EXECUTION_MODES, "agency preregistration mode is invalid")
    _non_empty_string(value["fixture_set_id"], "agency fixture_set_id")
    seeds = value["seeds"]
    _require(
        isinstance(seeds, list)
        and bool(seeds)
        and all(
            isinstance(seed, int) and not isinstance(seed, bool) and seed > 0
            for seed in seeds
        )
        and len(seeds) == len(set(seeds)),
        "agency preregistration seeds are invalid",
    )
    _require(
        _integer(
            value["observation_window_ticks"],
            "agency observation window",
        )
        > 0,
        "agency observation window must be positive",
    )
    _require(
        _integer(value["tolerance_u64"], "agency tolerance") >= 0,
        "agency tolerance cannot be negative",
    )
    _non_empty_string(value["stop_rule"], "agency stop rule")
    return deepcopy(dict(value))


def _comparison_template_key(spec: Mapping[str, Any]) -> str:
    operation_domain = spec.get("operation_domain")
    if isinstance(operation_domain, str) and operation_domain:
        return operation_domain
    return _non_empty_string(spec.get("operation"), "agency knowledge operation")


def _validate_agency_values(
    value: Mapping[str, Any], *, actor_ids: Sequence[str] | None
) -> dict[str, Any]:
    _require(isinstance(value, Mapping), "agency values must be an object")
    _require(set(value) == _AGENCY_VALUES_FIELDS, "agency values fields must be exact")
    need_policy = validate_need_policy(value["need_policy"])
    goal_policy = validate_goal_policy(value["goal_policy"])
    comparison_policy = validate_comparison_policy(value["comparison_policy"])
    need_domains = {item["domain"] for item in need_policy["domains"]}
    goal_domains = {item["domain"] for item in goal_policy["targets"]}
    _require(
        need_domains == goal_domains,
        "agency need and goal policies must cover the same domains",
    )
    seeds_by_actor = value["knowledge_seeds_by_actor"]
    _require(
        isinstance(seeds_by_actor, Mapping),
        "agency knowledge_seeds_by_actor must be an object",
    )
    if actor_ids is not None:
        _require(
            set(seeds_by_actor) == set(actor_ids),
            "agency knowledge seeds must exactly cover configured actors",
        )
    required_template_keys = {"remain"}
    for actor_id, raw_items in seeds_by_actor.items():
        _non_empty_string(actor_id, "agency knowledge actor ID")
        _require(
            isinstance(raw_items, list),
            f"agency knowledge seeds must be a list: {actor_id}",
        )
        knowledge_ids: list[str] = []
        for raw_item in raw_items:
            _require(
                isinstance(raw_item, Mapping)
                and set(raw_item) == _KNOWLEDGE_SEED_FIELDS,
                f"agency knowledge seed fields are invalid: {actor_id}",
            )
            knowledge_id = _non_empty_string(
                raw_item["knowledge_id"], "agency knowledge ID"
            )
            knowledge_ids.append(knowledge_id)
            _non_empty_string(raw_item["source_ref"], "agency knowledge source_ref")
            certainty = _integer(
                raw_item["certainty_u64"], "agency knowledge certainty"
            )
            _require(
                0 <= certainty <= need_policy["certainty_scale_u64"],
                "agency knowledge certainty is outside the registered scale",
            )
            supports = raw_item["supports_domains"]
            _require(
                isinstance(supports, list)
                and bool(supports)
                and all(isinstance(item, str) and item for item in supports)
                and len(supports) == len(set(supports))
                and set(supports).issubset(goal_domains),
                "agency knowledge supports_domains are invalid",
            )
            spec = raw_item["physical_spec"]
            _require(
                isinstance(spec, Mapping)
                and spec.get("operation") in _M4A_OPERATIONS
                and spec.get("operation") != "remain",
                "agency knowledge physical_spec is outside M4A",
            )
            _require(
                spec.get("target_actor_id") == actor_id,
                "agency knowledge physical target differs from its actor",
            )
            required_template_keys.add(_comparison_template_key(spec))
        _require(
            len(knowledge_ids) == len(set(knowledge_ids)),
            f"agency knowledge IDs must be unique per actor: {actor_id}",
        )

    templates = value["comparison_evidence_by_operation"]
    _require(
        isinstance(templates, Mapping)
        and set(templates) == required_template_keys,
        "agency comparison templates must exactly cover seeded operations plus remain",
    )
    for template_key, raw_template in templates.items():
        _non_empty_string(template_key, "agency comparison template key")
        _require(
            isinstance(raw_template, Mapping)
            and set(raw_template) == _COMPARISON_TEMPLATE_FIELDS,
            f"agency comparison template fields are invalid: {template_key}",
        )
        _require(
            raw_template["progress_kind"] in _PROGRESS_RANK,
            f"agency comparison progress is invalid: {template_key}",
        )
        time_to_effect = raw_template["time_to_effect_ticks"]
        _require(
            time_to_effect is None
            or (
                isinstance(time_to_effect, int)
                and not isinstance(time_to_effect, bool)
                and time_to_effect >= 0
            ),
            f"agency comparison time is invalid: {template_key}",
        )
        _require(
            raw_template["reversibility"] in _REVERSIBILITY_RANK,
            f"agency comparison reversibility is invalid: {template_key}",
        )
        for field in (
            "risk_u64",
            "uncertainty_u64",
            "resource_opportunity_cost_u64",
        ):
            _require(
                _integer(raw_template[field], f"agency {template_key}/{field}")
                >= 0,
                f"agency comparison value cannot be negative: {template_key}/{field}",
            )
    choice_input_policy = value["choice_input_policy"]
    _require(
        isinstance(choice_input_policy, Mapping)
        and set(choice_input_policy) == _CHOICE_INPUT_POLICY_FIELDS,
        "agency choice input policy fields must be exact",
    )
    _require(
        choice_input_policy["schema_version"]
        == RESIDENT_AGENCY_CHOICE_INPUT_POLICY_SCHEMA_VERSION,
        "agency choice input policy schema version is invalid",
    )
    for field in ("driver_id", "player_actor_id"):
        _non_empty_string(
            choice_input_policy[field], f"agency choice input {field}"
        )
    _require(
        actor_ids is None or choice_input_policy["player_actor_id"] in actor_ids,
        "agency choice input player actor is not configured",
    )
    policy_hash = choice_input_policy["policy_sha256"]
    _require(
        isinstance(policy_hash, str)
        and _SHA256_PATTERN.fullmatch(policy_hash) is not None,
        "agency choice input policy hash is invalid",
    )
    _require(
        choice_input_policy["intent_kinds"] == ["move", "wait"],
        "agency choice input kinds must be exact",
    )
    _require(
        choice_input_policy["selection_semantics"]
        == "reference-generated-startable-candidate-only",
        "agency choice input selection semantics are invalid",
    )
    candidate_limit = _integer(value["candidate_limit_u64"], "agency candidate limit")
    _require(2 <= candidate_limit <= 64, "agency candidate limit is out of bounds")
    vocabulary = value["remain_reason_vocabulary"]
    _require(
        isinstance(vocabulary, list)
        and bool(vocabulary)
        and all(isinstance(item, str) and item for item in vocabulary)
        and len(vocabulary) == len(set(vocabulary)),
        "agency remain reason vocabulary is invalid",
    )
    required_reasons = {
        "need-without-known-affordance",
        "all-known-options-hard-blocked",
        "goal-not-actionable-this-step",
        "pending-movement",
        "player-requested-wait",
    }
    _require(
        required_reasons.issubset(vocabulary),
        "agency remain reason vocabulary is incomplete",
    )
    return {
        "need_policy": need_policy,
        "goal_policy": goal_policy,
        "comparison_policy": comparison_policy,
        "knowledge_seeds_by_actor": deepcopy(dict(seeds_by_actor)),
        "comparison_evidence_by_operation": deepcopy(dict(templates)),
        "choice_input_policy": deepcopy(dict(choice_input_policy)),
        "candidate_limit_u64": candidate_limit,
        "remain_reason_vocabulary": list(vocabulary),
    }


def validate_resident_agency_values(
    value: Mapping[str, Any],
    *,
    actor_ids: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Validate detached M4A values for a parent-scoped effective pack."""

    return _validate_agency_values(value, actor_ids=actor_ids)


def build_resident_agency_parameter_pack(
    *,
    pack_id: str,
    pack_version: str,
    owner: str,
    status: str,
    source: str,
    preregistration: Mapping[str, Any],
    values: Mapping[str, Any],
) -> dict[str, Any]:
    """Build one content-addressed D7 M4A candidate pack."""

    material = {
        "schema_version": RESIDENT_AGENCY_PARAMETER_PACK_SCHEMA_VERSION,
        "pack_id": pack_id,
        "pack_version": pack_version,
        "packet_id": RESIDENT_AGENCY_PACKET_ID,
        "owner": owner,
        "status": status,
        "source": source,
        "preregistration": deepcopy(dict(preregistration)),
        "values": deepcopy(dict(values)),
    }
    pack = {**material, "content_sha256": sha256_json(material)}
    return _validate_parameter_pack(pack)


def _validate_parameter_pack(
    pack: Mapping[str, Any], *, actor_ids: Sequence[str] | None = None
) -> dict[str, Any]:
    _require(isinstance(pack, Mapping), "agency parameter pack must be an object")
    _require(set(pack) == _PACK_FIELDS, "agency parameter pack fields must be exact")
    _require(
        pack["schema_version"] == RESIDENT_AGENCY_PARAMETER_PACK_SCHEMA_VERSION,
        "agency parameter pack schema version is invalid",
    )
    for field in ("pack_id", "pack_version", "owner", "source"):
        _non_empty_string(pack[field], f"agency parameter pack {field}")
    _require(pack["packet_id"] == RESIDENT_AGENCY_PACKET_ID, "agency packet ID is invalid")
    _require(pack["status"] in _ALLOWED_PACK_STATUSES, "agency parameter status is not executable")
    preregistration = _validate_preregistration(pack["preregistration"])
    expected_mode = (
        CALIBRATION_MODE
        if pack["status"] == PARAMETER_STATUS_CALIBRATION_ONLY
        else HOLDOUT_MODE
    )
    _require(
        preregistration["mode"] == expected_mode,
        "agency pack status differs from its preregistration mode",
    )
    _validate_agency_values(pack["values"], actor_ids=actor_ids)
    content_hash = pack["content_sha256"]
    _require(
        isinstance(content_hash, str)
        and _SHA256_PATTERN.fullmatch(content_hash) is not None,
        "agency parameter content hash is invalid",
    )
    material = {key: deepcopy(value) for key, value in pack.items() if key != "content_sha256"}
    _require(
        sha256_json(material) == content_hash,
        "agency parameter content hash differs from its material",
    )
    return deepcopy(dict(pack))


def pack_ref(pack: Mapping[str, Any]) -> dict[str, str]:
    validated = _validate_parameter_pack(pack)
    return {
        "pack_id": validated["pack_id"],
        "pack_version": validated["pack_version"],
        "packet_id": validated["packet_id"],
    }


def build_resident_agency_contract(
    *,
    parameter_packs: Sequence[Mapping[str, Any]],
    execution: Mapping[str, Any],
) -> dict[str, Any]:
    contract = {
        "schema_version": RESIDENT_AGENCY_CONTRACT_SCHEMA_VERSION,
        "implementation_status": RESIDENT_AGENCY_IMPLEMENTATION_STATUS,
        "state_schema_version": RESIDENT_AGENCY_STATE_SCHEMA_VERSION,
        "event_schema_version": RESIDENT_AGENCY_EVENT_SCHEMA_VERSION,
        "projection_schema_version": RESIDENT_AGENCY_PROJECTION_SCHEMA_VERSION,
        "parameter_registry": {
            "schema_version": RESIDENT_AGENCY_PARAMETER_REGISTRY_SCHEMA_VERSION,
            "packs": [deepcopy(dict(pack)) for pack in parameter_packs],
        },
        "execution": deepcopy(dict(execution)),
    }
    return validate_resident_agency_contract(contract)


def validate_resident_agency_contract(
    contract: Mapping[str, Any],
    *,
    actor_ids: Sequence[str] | None = None,
    config_seed: int | None = None,
) -> dict[str, Any]:
    _require(isinstance(contract, Mapping), "resident agency contract must be an object")
    _require(set(contract) == _CONTRACT_FIELDS, "resident agency contract fields must be exact")
    _require(
        contract["schema_version"] == RESIDENT_AGENCY_CONTRACT_SCHEMA_VERSION,
        "resident agency contract schema version is invalid",
    )
    _require(
        contract["implementation_status"] == RESIDENT_AGENCY_IMPLEMENTATION_STATUS,
        "resident agency implementation status is invalid",
    )
    _require(contract["state_schema_version"] == RESIDENT_AGENCY_STATE_SCHEMA_VERSION, "resident agency state schema version is invalid")
    _require(contract["event_schema_version"] == RESIDENT_AGENCY_EVENT_SCHEMA_VERSION, "resident agency event schema version is invalid")
    _require(contract["projection_schema_version"] == RESIDENT_AGENCY_PROJECTION_SCHEMA_VERSION, "resident agency projection schema version is invalid")
    registry = contract["parameter_registry"]
    _require(
        isinstance(registry, Mapping) and set(registry) == _REGISTRY_FIELDS,
        "resident agency parameter registry fields must be exact",
    )
    _require(
        registry["schema_version"] == RESIDENT_AGENCY_PARAMETER_REGISTRY_SCHEMA_VERSION,
        "resident agency parameter registry schema version is invalid",
    )
    packs = registry["packs"]
    _require(isinstance(packs, list) and len(packs) >= 2, "resident agency registry requires calibration and holdout packs")
    validated_packs = [
        _validate_parameter_pack(pack, actor_ids=actor_ids) for pack in packs
    ]
    identities = [(pack["pack_id"], pack["pack_version"]) for pack in validated_packs]
    _require(len(identities) == len(set(identities)), "resident agency pack identities must be unique")
    calibration_pairs = {
        (pack["preregistration"]["fixture_set_id"], seed)
        for pack in validated_packs
        if pack["status"] == PARAMETER_STATUS_CALIBRATION_ONLY
        for seed in pack["preregistration"]["seeds"]
    }
    holdout_pairs = {
        (pack["preregistration"]["fixture_set_id"], seed)
        for pack in validated_packs
        if pack["status"] == PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT
        for seed in pack["preregistration"]["seeds"]
    }
    _require(calibration_pairs and holdout_pairs, "resident agency registry requires both partitions")
    _require(calibration_pairs.isdisjoint(holdout_pairs), "resident agency calibration and holdout pairs must be disjoint")
    _require(
        {seed for _, seed in calibration_pairs}.isdisjoint({seed for _, seed in holdout_pairs}),
        "resident agency calibration and holdout seeds must be disjoint",
    )
    execution = contract["execution"]
    _require(
        isinstance(execution, Mapping) and set(execution) == _EXECUTION_FIELDS,
        "resident agency execution fields must be exact",
    )
    _require(
        execution["schema_version"] == RESIDENT_AGENCY_EXECUTION_SCHEMA_VERSION,
        "resident agency execution schema version is invalid",
    )
    _require(execution["mode"] in _EXECUTION_MODES, "resident agency execution mode is invalid")
    _non_empty_string(execution["fixture_set_id"], "resident agency execution fixture")
    seed = _integer(execution["seed"], "resident agency execution seed")
    _require(seed > 0, "resident agency execution seed must be positive")
    if config_seed is not None:
        _require(seed == config_seed, "resident agency execution seed differs from config seed")
    pack_reference = execution["pack_ref"]
    _require(
        isinstance(pack_reference, Mapping)
        and set(pack_reference) == _PACK_REF_FIELDS,
        "resident agency execution pack_ref fields must be exact",
    )
    selected = [pack for pack in validated_packs if pack_ref(pack) == dict(pack_reference)]
    _require(len(selected) == 1, "resident agency execution pack_ref must resolve exactly once")
    selected_pack = selected[0]
    prereg = selected_pack["preregistration"]
    _require(execution["mode"] == prereg["mode"], "resident agency execution mode differs from selected pack")
    _require(execution["fixture_set_id"] == prereg["fixture_set_id"], "resident agency execution fixture differs from selected pack")
    _require(seed in prereg["seeds"], "resident agency execution seed is outside its partition")
    expected_status = (
        PARAMETER_STATUS_CALIBRATION_ONLY
        if execution["mode"] == CALIBRATION_MODE
        else PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT
    )
    _require(selected_pack["status"] == expected_status, "resident agency selected pack status differs from execution mode")
    for field in ("observation_window_ticks", "tolerance_u64", "stop_rule"):
        _require(execution[field] == prereg[field], f"resident agency execution {field} differs from selected pack")
    return deepcopy(dict(contract))


def resolve_resident_agency_pack(contract: Mapping[str, Any]) -> dict[str, Any]:
    validated = validate_resident_agency_contract(contract)
    reference = validated["execution"]["pack_ref"]
    return next(
        deepcopy(pack)
        for pack in validated["parameter_registry"]["packs"]
        if pack_ref(pack) == reference
    )


__all__ = [
    "RESIDENT_AGENCY_ACTOR_STATE_SCHEMA_VERSION",
    "RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION",
    "RESIDENT_AGENCY_COMPARISON_POLICY_SCHEMA_VERSION",
    "RESIDENT_AGENCY_CHOICE_INPUT_POLICY_SCHEMA_VERSION",
    "RESIDENT_AGENCY_CONTRACT_SCHEMA_VERSION",
    "RESIDENT_AGENCY_ECOSYSTEM_STATE_SCHEMA_VERSION",
    "RESIDENT_AGENCY_EVENT_SCHEMA_VERSION",
    "RESIDENT_AGENCY_EXECUTION_SCHEMA_VERSION",
    "RESIDENT_AGENCY_GOAL_POLICY_SCHEMA_VERSION",
    "RESIDENT_AGENCY_GOAL_SCHEMA_VERSION",
    "RESIDENT_AGENCY_IMPLEMENTATION_STATUS",
    "RESIDENT_AGENCY_NEED_POLICY_SCHEMA_VERSION",
    "RESIDENT_AGENCY_NEED_SIGNAL_SCHEMA_VERSION",
    "RESIDENT_AGENCY_PACKET_ID",
    "RESIDENT_AGENCY_PARAMETER_PACK_SCHEMA_VERSION",
    "RESIDENT_AGENCY_PARAMETER_REGISTRY_SCHEMA_VERSION",
    "RESIDENT_AGENCY_PROJECTION_SCHEMA_VERSION",
    "RESIDENT_AGENCY_STATE_SCHEMA_VERSION",
    "derive_need_signals",
    "assess_candidate_feasibility",
    "compare_agency_candidates",
    "build_resident_agency_contract",
    "build_resident_agency_parameter_pack",
    "generate_agency_candidates",
    "transition_goals",
    "pack_ref",
    "resolve_resident_agency_pack",
    "validate_goal_policy",
    "validate_comparison_policy",
    "validate_need_policy",
    "validate_resident_agency_contract",
    "validate_resident_agency_values",
]
