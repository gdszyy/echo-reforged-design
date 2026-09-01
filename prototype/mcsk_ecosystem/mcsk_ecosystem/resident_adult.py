"""Packet 4B adult priors and initial-rule contracts.

This module is intentionally narrower than a personality, learning, or social
system.  It validates explicit M4B parameter packs, records six independent
prior responsibilities, validates source-bearing adult rule seeds, and
projects callable rules into the frozen M4A knowledge shape.  It never returns
an action and it contains no rule-update path.
"""

from __future__ import annotations

from copy import deepcopy
import re
from typing import Any, Mapping, Sequence

from .canonical import canonical_json_bytes, sha256_json
from .errors import ContractViolation
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_body import CALIBRATION_MODE, HOLDOUT_MODE


RESIDENT_ADULT_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v8"
RESIDENT_ADULT_ECOSYSTEM_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v8"
RESIDENT_ADULT_EVENT_SCHEMA_VERSION = "mcsk-ecosystem-event-v6"
RESIDENT_ADULT_PROJECTION_SCHEMA_VERSION = "mcsk-resident-action-evidence-v5"

RESIDENT_ADULT_CONTRACT_SCHEMA_VERSION = "mcsk-resident-adult-config-v1"
RESIDENT_ADULT_PARAMETER_REGISTRY_SCHEMA_VERSION = (
    "mcsk-resident-adult-parameter-registry-v1"
)
RESIDENT_ADULT_PARAMETER_PACK_SCHEMA_VERSION = (
    "mcsk-resident-adult-parameter-pack-v1"
)
RESIDENT_ADULT_EXECUTION_SCHEMA_VERSION = "mcsk-resident-adult-execution-v1"
RESIDENT_ADULT_STATE_SCHEMA_VERSION = "mcsk-resident-adult-state-v1"
RESIDENT_ADULT_ACTOR_STATE_SCHEMA_VERSION = "mcsk-resident-adult-actor-state-v1"
RESIDENT_ADULT_PERSONALITY_SCHEMA_VERSION = "mcsk-adult-personality-priors-v1"
RESIDENT_ADULT_RULE_SCHEMA_VERSION = "mcsk-adult-rule-seed-v1"
RESIDENT_ADULT_IMPLEMENTATION_STATUS = "M4B_REFERENCE_ONLY"
RESIDENT_ADULT_PACKET_ID = "M4B"

PACK_KIND_INTEGRATION = "adult_m4a_integration"
PACK_KIND_PERSONALITY = "adult_personality_priors"
PACK_KIND_RULE_SEEDS = "adult_initial_rule_seeds"
PACK_KINDS = frozenset(
    {PACK_KIND_INTEGRATION, PACK_KIND_PERSONALITY, PACK_KIND_RULE_SEEDS}
)

RISK_UNCERTAINTY_TOLERANCE = "risk_uncertainty_tolerance"
RECIPROCITY_COOPERATION_SENSITIVITY = "reciprocity_cooperation_sensitivity"
NAMED_OTHER_COMMITMENT_COST_BEARING = "named_other_commitment_cost_bearing"
HARM_AVERSION_ESCALATION_THRESHOLD = "harm_aversion_escalation_threshold"
GOAL_PERSISTENCE_SWITCH_COST = "goal_persistence_switch_cost"
EVIDENCE_REVISION_EXPLORATION_OPENNESS = (
    "evidence_revision_exploration_openness"
)
PERSONALITY_RESPONSIBILITIES = (
    RISK_UNCERTAINTY_TOLERANCE,
    RECIPROCITY_COOPERATION_SENSITIVITY,
    NAMED_OTHER_COMMITMENT_COST_BEARING,
    HARM_AVERSION_ESCALATION_THRESHOLD,
    GOAL_PERSISTENCE_SWITCH_COST,
    EVIDENCE_REVISION_EXPLORATION_OPENNESS,
)

RULE_SOURCE_TYPES = (
    "body_instinct",
    "ordinary_life_knowledge",
    "local_cultural_teaching",
    "prewindow_personal_experience",
)

_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")
_ALLOWED_STATUSES = frozenset(
    {
        PARAMETER_STATUS_CALIBRATION_ONLY,
        PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
    }
)
_ALLOWED_MODES = frozenset({CALIBRATION_MODE, HOLDOUT_MODE})
_ALLOWED_RULE_OPERATIONS = frozenset(
    {
        "consume_resource",
        "gather_resource",
        "move",
        "rest_body",
        "transform_resource",
    }
)
_FORBIDDEN_SOCIAL_TOKENS = frozenset(
    {
        "leader",
        "group",
        "obedience",
        "legitimacy",
        "priest",
        "sacred",
        "ownership",
        "violence",
        "social-outcome",
        "personality-type",
    }
)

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
_PACK_REF_FIELDS = frozenset(
    {"pack_kind", "pack_id", "pack_version", "packet_id"}
)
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

_INTEGRATION_VALUE_FIELDS = frozenset(
    {
        "upstream_agency_pack_ref",
        "adult_stage",
        "rule_projection_semantics",
        "legacy_profile_migration",
        "legacy_practice_migration",
        "choice_seed_policy",
        "newborn_policy",
    }
)
_PERSONALITY_VALUE_FIELDS = frozenset(
    {
        "schema_version",
        "scale_min_u64",
        "scale_max_u64",
        "neutral_u64",
        "update_policy",
        "assignment_policy",
        "priors_by_actor",
    }
)
_RULE_VALUE_FIELDS = frozenset(
    {
        "schema_version",
        "confidence_scale_u64",
        "minimum_callable_confidence_u64",
        "source_types",
        "forbidden_social_tokens",
        "rules_by_actor",
    }
)

_RULE_FIELDS = frozenset(
    {
        "schema_version",
        "rule_id",
        "source",
        "confidence_u64",
        "applicability",
        "goal_contributions",
        "plan_fragment",
        "requirements",
        "cost_risk_delay",
        "lifecycle",
    }
)
_RULE_SOURCE_FIELDS = frozenset({"type", "ref", "lineage"})
_RULE_APPLICABILITY_FIELDS = frozenset(
    {"domains", "location_ids", "actor_stages", "preconditions"}
)
_RULE_GOAL_FIELDS = frozenset({"domains", "expected_relief_u64"})
_RULE_PLAN_FIELDS = frozenset(
    {"physical_spec", "expected_observables", "expected_failures"}
)
_RULE_REQUIREMENT_FIELDS = frozenset({"capabilities", "affordances"})
_RULE_COST_FIELDS = frozenset(
    {"effort_u64", "risk_u64", "delay_ticks"}
)
_RULE_LIFECYCLE_FIELDS = frozenset({"status", "update_policy"})

_ASSESSMENT_CONTEXT_KINDS = {
    RISK_UNCERTAINTY_TOLERANCE: frozenset(
        {"nutrition_uncertain_affordance", "thermal_uncertain_exposure"}
    ),
    RECIPROCITY_COOPERATION_SENSITIVITY: frozenset(
        {"observed_shared_work", "observed_resource_return"}
    ),
    NAMED_OTHER_COMMITMENT_COST_BEARING: frozenset(
        {"named_other_need_evidence", "own_public_commitment_evidence"}
    ),
    HARM_AVERSION_ESCALATION_THRESHOLD: frozenset(
        {"known_activity_injury", "known_irreversible_exposure"}
    ),
    GOAL_PERSISTENCE_SWITCH_COST: frozenset(
        {"nutrition_interrupted_by_thermal", "thermal_interrupted_by_nutrition"}
    ),
    EVIDENCE_REVISION_EXPLORATION_OPENNESS: frozenset(
        {"weak_counterevidence", "low_confidence_new_affordance"}
    ),
}
_ASSESSMENT_FIELDS = frozenset(
    {"context_id", "kind", "base_u64", "evidence_u64", "secondary_u64"}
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


def _u64(value: Any, label: str, *, maximum: int | None = None) -> int:
    parsed = _integer(value, label)
    _require(parsed >= 0, f"{label} cannot be negative")
    if maximum is not None:
        _require(parsed <= maximum, f"{label} exceeds its registered scale")
    return parsed


def _string_list(value: Any, label: str, *, allow_empty: bool = True) -> list[str]:
    _require(
        isinstance(value, list)
        and (allow_empty or bool(value))
        and all(isinstance(item, str) and bool(item) for item in value)
        and len(value) == len(set(value)),
        f"{label} must be a unique string list",
    )
    return list(value)


def _contains_forbidden_social_answer(value: Mapping[str, Any]) -> str | None:
    serialized = canonical_json_bytes(value).decode("utf-8").lower()
    return next(
        (token for token in sorted(_FORBIDDEN_SOCIAL_TOKENS) if token in serialized),
        None,
    )


def validate_adult_rule_seed(
    value: Mapping[str, Any],
    *,
    actor_id: str,
    confidence_scale_u64: int,
) -> dict[str, Any]:
    """Validate one immutable, source-bearing adult rule seed."""

    _require(isinstance(value, Mapping), "adult rule seed must be an object")
    _require(set(value) == _RULE_FIELDS, "adult rule seed fields must be exact")
    _require(
        value["schema_version"] == RESIDENT_ADULT_RULE_SCHEMA_VERSION,
        "adult rule seed schema version is invalid",
    )
    _non_empty_string(value["rule_id"], "adult rule ID")

    source = value["source"]
    _require(
        isinstance(source, Mapping) and set(source) == _RULE_SOURCE_FIELDS,
        "adult rule source fields must be exact",
    )
    _require(source["type"] in RULE_SOURCE_TYPES, "adult rule source type is invalid")
    _non_empty_string(source["ref"], "adult rule source ref")
    lineage = _string_list(
        source["lineage"], "adult rule source lineage", allow_empty=False
    )
    _require(
        source["type"] != "prewindow_personal_experience"
        or all(not item.startswith("event:") for item in lineage),
        "prewindow personal experience cannot forge runtime event lineage",
    )
    _u64(
        value["confidence_u64"],
        "adult rule confidence",
        maximum=confidence_scale_u64,
    )

    applicability = value["applicability"]
    _require(
        isinstance(applicability, Mapping)
        and set(applicability) == _RULE_APPLICABILITY_FIELDS,
        "adult rule applicability fields must be exact",
    )
    domains = _string_list(
        applicability["domains"], "adult rule applicability domains", allow_empty=False
    )
    _string_list(applicability["location_ids"], "adult rule locations")
    stages = _string_list(
        applicability["actor_stages"], "adult rule stages", allow_empty=False
    )
    _require(stages == ["capable"], "adult rules apply only to capable actors")
    _string_list(applicability["preconditions"], "adult rule preconditions")

    goal = value["goal_contributions"]
    _require(
        isinstance(goal, Mapping) and set(goal) == _RULE_GOAL_FIELDS,
        "adult rule goal contribution fields must be exact",
    )
    goal_domains = _string_list(
        goal["domains"], "adult rule goal domains", allow_empty=False
    )
    _require(
        goal_domains == domains,
        "adult rule applicability and goal domains must be identical",
    )
    _u64(goal["expected_relief_u64"], "adult rule expected relief", maximum=100)

    plan = value["plan_fragment"]
    _require(
        isinstance(plan, Mapping) and set(plan) == _RULE_PLAN_FIELDS,
        "adult rule plan fragment fields must be exact",
    )
    spec = plan["physical_spec"]
    _require(isinstance(spec, Mapping), "adult rule physical spec must be an object")
    _require(
        spec.get("operation") in _ALLOWED_RULE_OPERATIONS,
        "adult rule physical operation is outside M4B survival scope",
    )
    _require(
        spec.get("target_actor_id") == actor_id,
        "adult rule physical target differs from its owner",
    )
    _string_list(
        plan["expected_observables"],
        "adult rule expected observables",
        allow_empty=False,
    )
    _string_list(
        plan["expected_failures"],
        "adult rule expected failures",
        allow_empty=False,
    )

    requirements = value["requirements"]
    _require(
        isinstance(requirements, Mapping)
        and set(requirements) == _RULE_REQUIREMENT_FIELDS,
        "adult rule requirement fields must be exact",
    )
    _string_list(requirements["capabilities"], "adult rule capabilities")
    _string_list(requirements["affordances"], "adult rule affordances")

    costs = value["cost_risk_delay"]
    _require(
        isinstance(costs, Mapping) and set(costs) == _RULE_COST_FIELDS,
        "adult rule cost/risk/delay fields must be exact",
    )
    _u64(costs["effort_u64"], "adult rule effort", maximum=100)
    _u64(costs["risk_u64"], "adult rule risk", maximum=100)
    _u64(costs["delay_ticks"], "adult rule delay")

    lifecycle = value["lifecycle"]
    _require(
        isinstance(lifecycle, Mapping) and set(lifecycle) == _RULE_LIFECYCLE_FIELDS,
        "adult rule lifecycle fields must be exact",
    )
    _require(lifecycle["status"] == "active", "M4B accepts only active initial rules")
    _require(
        lifecycle["update_policy"] == "frozen_for_m4b_no_runtime_update",
        "M4B rule update policy must remain frozen",
    )
    forbidden = _contains_forbidden_social_answer(value)
    _require(forbidden is None, f"adult rule contains a forbidden social answer: {forbidden}")
    return deepcopy(dict(value))


def project_rule_to_agency_knowledge(
    rule: Mapping[str, Any],
    *,
    actor_id: str,
    source_event_id: str,
) -> dict[str, Any]:
    """Project a validated rule into the exact frozen M4A knowledge shape."""

    actor_id = _non_empty_string(actor_id, "adult rule projection actor ID")
    _non_empty_string(source_event_id, "adult rule source event ID")
    physical_spec = rule["plan_fragment"]["physical_spec"]
    _require(
        physical_spec.get("target_actor_id") == actor_id,
        "adult rule projection owner differs from its physical target",
    )
    return {
        "knowledge_id": _non_empty_string(rule.get("rule_id"), "adult rule ID"),
        "source_event_id": source_event_id,
        "certainty_u64": _u64(rule.get("confidence_u64"), "adult rule confidence"),
        "supports_domains": list(rule["goal_contributions"]["domains"]),
        "physical_spec": deepcopy(physical_spec),
    }


def rule_is_callable(
    rule: Mapping[str, Any],
    *,
    actor_stage: str,
    location_id: str,
    exploration_openness_u64: int,
    minimum_confidence_u64: int,
) -> tuple[bool, str, int]:
    """Return a source-preserving callability gate, never an action."""

    openness = _u64(
        exploration_openness_u64, "exploration openness", maximum=100
    )
    minimum = _u64(minimum_confidence_u64, "minimum rule confidence", maximum=100)
    adjusted_minimum = max(0, minimum - openness // 5)
    if rule["lifecycle"]["status"] != "active":
        return False, "rule-not-active", adjusted_minimum
    applicability = rule["applicability"]
    if actor_stage not in applicability["actor_stages"]:
        return False, "actor-stage-outside-rule-domain", adjusted_minimum
    location_ids = applicability["location_ids"]
    if location_ids and location_id not in location_ids:
        return False, "location-outside-rule-domain", adjusted_minimum
    if int(rule["confidence_u64"]) < adjusted_minimum:
        return False, "confidence-below-personality-adjusted-threshold", adjusted_minimum
    return True, "active-applicable-source-backed-rule", adjusted_minimum


def assess_personality_responsibility(
    responsibility: str,
    value_u64: int,
    context: Mapping[str, Any],
) -> dict[str, Any]:
    """Evaluate one prior in one registered context without selecting an action."""

    _require(
        responsibility in PERSONALITY_RESPONSIBILITIES,
        "personality responsibility is unsupported",
    )
    value = _u64(value_u64, "personality prior value", maximum=100)
    _require(
        isinstance(context, Mapping) and set(context) == _ASSESSMENT_FIELDS,
        "personality assessment context fields must be exact",
    )
    context_id = _non_empty_string(context["context_id"], "assessment context ID")
    kind = _non_empty_string(context["kind"], "assessment context kind")
    _require(
        kind in _ASSESSMENT_CONTEXT_KINDS[responsibility],
        "assessment context is outside the responsibility's registered pair",
    )
    base = _u64(context["base_u64"], "assessment base", maximum=100)
    evidence = _u64(context["evidence_u64"], "assessment evidence", maximum=100)
    secondary = _u64(context["secondary_u64"], "assessment secondary", maximum=100)

    if responsibility == RISK_UNCERTAINTY_TOLERANCE:
        effect_kind = "perceived_risk_uncertainty_u64"
        output = min(100, base + secondary * (100 - value) // 100)
        direction = "higher-prior-lowers-perceived-uncertainty"
    elif responsibility == RECIPROCITY_COOPERATION_SENSITIVITY:
        effect_kind = "reciprocity_evidence_salience_u64"
        output = min(100, base + evidence * value // 100)
        direction = "higher-prior-raises-existing-reciprocity-evidence-salience"
    elif responsibility == NAMED_OTHER_COMMITMENT_COST_BEARING:
        effect_kind = "acceptable_cost_threshold_u64"
        output = min(100, base + evidence * value // 100)
        direction = "higher-prior-raises-cost-threshold-only-with-named-evidence"
    elif responsibility == HARM_AVERSION_ESCALATION_THRESHOLD:
        effect_kind = "perceived_harm_u64"
        output = min(100, base + secondary * value // 100)
        direction = "higher-prior-raises-perceived-harm"
    elif responsibility == GOAL_PERSISTENCE_SWITCH_COST:
        effect_kind = "goal_switch_cost_u64"
        output = min(100, base + secondary * value // 100)
        direction = "higher-prior-raises-goal-switch-cost"
    else:
        effect_kind = "minimum_callable_confidence_u64"
        output = max(0, base - secondary * value // 100)
        direction = "higher-prior-lowers-source-backed-exploration-threshold"

    return {
        "responsibility": responsibility,
        "context_id": context_id,
        "context_kind": kind,
        "effect_kind": effect_kind,
        "prior_value_u64": value,
        "base_u64": base,
        "evidence_u64": evidence,
        "secondary_u64": secondary,
        "output_u64": output,
        "direction": direction,
    }


def modulate_comparison_evidence(
    priors: Mapping[str, int], evidence: Mapping[str, Any]
) -> dict[str, Any]:
    """Adjust only subjective risk/uncertainty evidence for M4A comparison."""

    _require(
        set(priors) == set(PERSONALITY_RESPONSIBILITIES),
        "personality priors must cover exactly six responsibilities",
    )
    adjusted = deepcopy(dict(evidence))
    risk = _u64(adjusted.get("risk_u64"), "comparison risk")
    uncertainty = _u64(adjusted.get("uncertainty_u64"), "comparison uncertainty")
    tolerance = _u64(
        priors[RISK_UNCERTAINTY_TOLERANCE], "risk tolerance", maximum=100
    )
    harm_aversion = _u64(
        priors[HARM_AVERSION_ESCALATION_THRESHOLD],
        "harm aversion",
        maximum=100,
    )
    adjusted["risk_u64"] = risk * (50 + harm_aversion) // 100
    adjusted["uncertainty_u64"] = uncertainty * (150 - tolerance) // 100
    adjusted["personality_adjustments"] = {
        HARM_AVERSION_ESCALATION_THRESHOLD: {
            "input_u64": risk,
            "output_u64": adjusted["risk_u64"],
        },
        RISK_UNCERTAINTY_TOLERANCE: {
            "input_u64": uncertainty,
            "output_u64": adjusted["uncertainty_u64"],
        },
    }
    return adjusted


def modulate_goal_persistence_policy(
    persistence_u64: int, policy: Mapping[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Adjust persistence without narrowing M4A's hard emergency boundary."""

    persistence = _u64(
        persistence_u64, "goal persistence prior", maximum=100
    )
    _require(isinstance(policy, Mapping), "goal policy must be an object")
    base_horizon = _u64(
        policy.get("emergency_horizon_ticks"), "goal emergency horizon"
    )
    _require(base_horizon > 0, "goal emergency horizon must be positive")
    adjusted_horizon = max(
        base_horizon,
        base_horizon * (150 - persistence) // 100,
    )
    adjusted = deepcopy(dict(policy))
    adjusted["emergency_horizon_ticks"] = adjusted_horizon
    return adjusted, {
        "responsibility": GOAL_PERSISTENCE_SWITCH_COST,
        "effect_kind": "goal_emergency_switch_horizon_ticks",
        "prior_value_u64": persistence,
        "input_u64": base_horizon,
        "output_u64": adjusted_horizon,
        "direction": "higher-prior-narrows-nonblocked-emergency-switch-window",
    }


def _validate_preregistration(value: Mapping[str, Any]) -> dict[str, Any]:
    _require(isinstance(value, Mapping), "adult preregistration must be an object")
    _require(
        set(value) == _PREREGISTRATION_FIELDS,
        "adult preregistration fields must be exact",
    )
    _require(value["mode"] in _ALLOWED_MODES, "adult preregistration mode is invalid")
    _non_empty_string(value["fixture_set_id"], "adult fixture set ID")
    seeds = value["seeds"]
    _require(
        isinstance(seeds, list)
        and bool(seeds)
        and all(isinstance(item, int) and not isinstance(item, bool) and item > 0 for item in seeds)
        and len(seeds) == len(set(seeds)),
        "adult preregistration seeds are invalid",
    )
    _require(
        _integer(value["observation_window_ticks"], "adult observation window") > 0,
        "adult observation window must be positive",
    )
    _u64(value["tolerance_u64"], "adult tolerance")
    _non_empty_string(value["stop_rule"], "adult stop rule")
    return deepcopy(dict(value))


def _validate_pack_values(
    pack_kind: str,
    values: Mapping[str, Any],
    *,
    actor_stages: Mapping[str, str] | None,
) -> dict[str, Any]:
    _require(isinstance(values, Mapping), "adult pack values must be an object")
    if pack_kind == PACK_KIND_INTEGRATION:
        _require(
            set(values) == _INTEGRATION_VALUE_FIELDS,
            "adult integration values fields must be exact",
        )
        _require(
            isinstance(values["upstream_agency_pack_ref"], Mapping)
            and set(values["upstream_agency_pack_ref"]) == {"pack_id", "pack_version", "packet_id"},
            "adult upstream agency pack ref is invalid",
        )
        _require(values["adult_stage"] == "capable", "adult stage must be capable")
        _require(
            values["rule_projection_semantics"]
            == "active-applicable-owner-rule-to-m4a-knowledge-only",
            "adult rule projection semantics are invalid",
        )
        _require(
            values["legacy_profile_migration"] == "disabled-explicit-adapter-required"
            and values["legacy_practice_migration"] == "disabled-explicit-adapter-required",
            "adult legacy migration must remain explicit and disabled",
        )
        _require(
            values["choice_seed_policy"] == "forbidden-not-personality",
            "adult choice seed policy is invalid",
        )
        _require(
            values["newborn_policy"] == "empty-age-appropriate-container-no-adult-seeds",
            "adult newborn policy is invalid",
        )
        return deepcopy(dict(values))

    if pack_kind == PACK_KIND_PERSONALITY:
        _require(
            set(values) == _PERSONALITY_VALUE_FIELDS,
            "adult personality values fields must be exact",
        )
        _require(
            values["schema_version"] == RESIDENT_ADULT_PERSONALITY_SCHEMA_VERSION,
            "adult personality values schema is invalid",
        )
        minimum = _u64(values["scale_min_u64"], "adult personality scale minimum")
        maximum = _u64(values["scale_max_u64"], "adult personality scale maximum")
        neutral = _u64(values["neutral_u64"], "adult personality neutral")
        _require(minimum == 0 and maximum == 100 and neutral == 50, "adult personality scale must be explicit 0..100 with neutral 50")
        _require(
            values["update_policy"] == "frozen_for_m4b_no_runtime_update",
            "adult personality updates are outside M4B",
        )
        _require(
            values["assignment_policy"] == "explicit-fixture-matrix-not-id-derived",
            "adult personality assignment policy is invalid",
        )
        priors = values["priors_by_actor"]
        _require(isinstance(priors, Mapping), "adult priors_by_actor must be an object")
        if actor_stages is not None:
            expected_adults = {
                actor_id for actor_id, stage in actor_stages.items() if stage == "capable"
            }
            _require(
                set(priors) == expected_adults,
                "adult personality priors must exactly cover initial capable actors",
            )
        for actor_id, actor_priors in priors.items():
            _non_empty_string(actor_id, "adult personality actor ID")
            _require(
                isinstance(actor_priors, Mapping)
                and set(actor_priors) == set(PERSONALITY_RESPONSIBILITIES),
                "adult personality actor priors must cover exactly six responsibilities",
            )
            for responsibility, prior_value in actor_priors.items():
                _u64(prior_value, f"adult personality {responsibility}", maximum=maximum)
        return deepcopy(dict(values))

    _require(pack_kind == PACK_KIND_RULE_SEEDS, "adult pack kind is unsupported")
    _require(
        set(values) == _RULE_VALUE_FIELDS,
        "adult rule values fields must be exact",
    )
    _require(
        values["schema_version"] == RESIDENT_ADULT_RULE_SCHEMA_VERSION,
        "adult rule values schema is invalid",
    )
    confidence_scale = _u64(
        values["confidence_scale_u64"], "adult rule confidence scale"
    )
    _require(confidence_scale == 100, "adult rule confidence scale must be 100")
    _u64(
        values["minimum_callable_confidence_u64"],
        "adult minimum callable confidence",
        maximum=confidence_scale,
    )
    _require(
        values["source_types"] == list(RULE_SOURCE_TYPES),
        "adult rule source types must be exact and ordered",
    )
    _require(
        values["forbidden_social_tokens"] == sorted(_FORBIDDEN_SOCIAL_TOKENS),
        "adult forbidden social token registry is invalid",
    )
    rules_by_actor = values["rules_by_actor"]
    _require(isinstance(rules_by_actor, Mapping), "adult rules_by_actor must be an object")
    if actor_stages is not None:
        expected_adults = {
            actor_id for actor_id, stage in actor_stages.items() if stage == "capable"
        }
        _require(
            set(rules_by_actor) == expected_adults,
            "adult rules must exactly cover initial capable actors",
        )
    for actor_id, rules in rules_by_actor.items():
        _require(isinstance(rules, list) and bool(rules), "every adult requires at least one rule")
        validated = [
            validate_adult_rule_seed(
                rule,
                actor_id=actor_id,
                confidence_scale_u64=confidence_scale,
            )
            for rule in rules
        ]
        rule_ids = [item["rule_id"] for item in validated]
        _require(len(rule_ids) == len(set(rule_ids)), "adult rule IDs must be unique per actor")
        present_sources = {item["source"]["type"] for item in validated}
        _require(
            present_sources == set(RULE_SOURCE_TYPES),
            "every adult fixture row must demonstrate all four rule source types",
        )
    return deepcopy(dict(values))


def build_adult_rule_from_knowledge(
    *,
    actor_id: str,
    source_type: str,
    source_index: int,
    knowledge: Mapping[str, Any],
    confidence_u64: int,
    comparison_template: Mapping[str, Any],
) -> dict[str, Any]:
    """Build one frozen M4B rule from an explicit M4A knowledge record.

    Parent-v13 uses the same rule construction contract as the standalone M4B
    fixture.  Keeping the constructor here prevents the calibration overlay
    from growing a second, subtly different rule representation.
    """

    _require(source_type in RULE_SOURCE_TYPES, "adult rule source type is invalid")
    _require(
        isinstance(source_index, int)
        and not isinstance(source_index, bool)
        and source_index >= 0,
        "adult rule source index must be a non-negative integer",
    )
    spec = deepcopy(dict(knowledge["physical_spec"]))
    operation = spec["operation"]
    source_ref = f"M4B:{source_type}:{actor_id}:{source_index}"
    expected_by_operation = {
        "consume_resource": (
            "owned-resource-transfer-settles",
            "owned-resource-unavailable-or-unreachable",
        ),
        "gather_resource": (
            "known-local-source-transfer-settles",
            "source-tool-capacity-or-reachability-blocks",
        ),
        "move": (
            "known-directed-edge-progresses",
            "path-or-mobility-blocks",
        ),
        "rest_body": (
            "rest-at-current-location-settles",
            "body-or-location-blocks-rest",
        ),
        "transform_resource": (
            "known-recipe-transformation-settles",
            "input-tool-location-or-capacity-blocks",
        ),
    }
    _require(operation in expected_by_operation, "adult rule operation is unsupported")
    expected, failure = expected_by_operation[operation]
    location_ids = [spec["from_location_id"]] if operation == "move" else []
    lineage_prefix = (
        "prewindow-personal-record"
        if source_type == "prewindow_personal_experience"
        else "registered-adult-source"
    )
    rule = {
        "schema_version": RESIDENT_ADULT_RULE_SCHEMA_VERSION,
        "rule_id": f"adult-rule:{actor_id}:{source_type}:{source_index}",
        "source": {
            "type": source_type,
            "ref": source_ref,
            "lineage": [f"{lineage_prefix}:{source_ref}"],
        },
        "confidence_u64": confidence_u64,
        "applicability": {
            "domains": deepcopy(list(knowledge["supports_domains"])),
            "location_ids": location_ids,
            "actor_stages": ["capable"],
            "preconditions": ["owner-private-source-is-callable"],
        },
        "goal_contributions": {
            "domains": deepcopy(list(knowledge["supports_domains"])),
            "expected_relief_u64": 60,
        },
        "plan_fragment": {
            "physical_spec": spec,
            "expected_observables": [expected],
            "expected_failures": [failure],
        },
        "requirements": {
            "capabilities": [f"operation:{operation}"],
            "affordances": [f"source:{knowledge['knowledge_id']}"],
        },
        "cost_risk_delay": {
            "effort_u64": min(
                100, int(comparison_template["resource_opportunity_cost_u64"])
            ),
            "risk_u64": min(100, int(comparison_template["risk_u64"])),
            "delay_ticks": int(comparison_template["time_to_effect_ticks"] or 0),
        },
        "lifecycle": {
            "status": "active",
            "update_policy": "frozen_for_m4b_no_runtime_update",
        },
    }
    return validate_adult_rule_seed(
        rule,
        actor_id=actor_id,
        confidence_scale_u64=100,
    )


def validate_resident_adult_rule_values(
    values: Mapping[str, Any],
    *,
    actor_stages: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Validate a detached M4B rule-values object without selecting a pack."""

    return _validate_pack_values(
        PACK_KIND_RULE_SEEDS,
        values,
        actor_stages=actor_stages,
    )


def build_resident_adult_parameter_pack(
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
    _require(pack_kind in PACK_KINDS, "adult pack kind is invalid")
    _non_empty_string(pack_id, "adult pack ID")
    _non_empty_string(pack_version, "adult pack version")
    _non_empty_string(owner, "adult pack owner")
    _non_empty_string(source, "adult pack source")
    _require(status in _ALLOWED_STATUSES, "adult pack status is invalid")
    _validate_preregistration(preregistration)
    _validate_pack_values(pack_kind, values, actor_stages=None)
    pack = {
        "schema_version": RESIDENT_ADULT_PARAMETER_PACK_SCHEMA_VERSION,
        "pack_kind": pack_kind,
        "pack_id": pack_id,
        "pack_version": pack_version,
        "packet_id": RESIDENT_ADULT_PACKET_ID,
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
    execution_ref = contract["execution"]["pack_refs"][pack_kind]
    registry = contract["parameter_registries"][pack_kind]
    matches = [item for item in registry["packs"] if pack_ref(item) == execution_ref]
    _require(len(matches) == 1, f"adult {pack_kind} execution pack must resolve exactly once")
    return deepcopy(matches[0])


def resolve_resident_adult_packs(
    contract: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    return {pack_kind: _resolve_pack(contract, pack_kind) for pack_kind in PACK_KINDS}


def validate_resident_adult_contract(
    contract: Mapping[str, Any],
    *,
    actor_stages: Mapping[str, str],
    config_seed: int,
) -> None:
    _require(isinstance(contract, Mapping), "resident adult contract must be an object")
    _require(set(contract) == _CONTRACT_FIELDS, "resident adult contract fields must be exact")
    _require(
        contract["schema_version"] == RESIDENT_ADULT_CONTRACT_SCHEMA_VERSION,
        "resident adult contract schema is invalid",
    )
    _require(
        contract["implementation_status"] == RESIDENT_ADULT_IMPLEMENTATION_STATUS,
        "resident adult implementation status is invalid",
    )
    _require(
        contract["state_schema_version"] == RESIDENT_ADULT_ECOSYSTEM_STATE_SCHEMA_VERSION
        and contract["event_schema_version"] == RESIDENT_ADULT_EVENT_SCHEMA_VERSION
        and contract["projection_schema_version"] == RESIDENT_ADULT_PROJECTION_SCHEMA_VERSION,
        "resident adult outer schema versions are invalid",
    )
    registries = contract["parameter_registries"]
    _require(
        isinstance(registries, Mapping) and set(registries) == set(PACK_KINDS),
        "resident adult registries must cover exactly three responsibilities",
    )
    for pack_kind, registry in registries.items():
        _require(
            isinstance(registry, Mapping) and set(registry) == _REGISTRY_FIELDS,
            "resident adult registry fields must be exact",
        )
        _require(
            registry["schema_version"] == RESIDENT_ADULT_PARAMETER_REGISTRY_SCHEMA_VERSION
            and registry["pack_kind"] == pack_kind,
            "resident adult registry identity is invalid",
        )
        packs = registry["packs"]
        _require(isinstance(packs, list) and bool(packs), "resident adult registry packs are empty")
        for item in packs:
            _require(isinstance(item, Mapping) and set(item) == _PACK_FIELDS, "adult pack fields must be exact")
            _require(item["schema_version"] == RESIDENT_ADULT_PARAMETER_PACK_SCHEMA_VERSION, "adult pack schema is invalid")
            _require(item["pack_kind"] == pack_kind, "adult pack kind differs from registry")
            _require(item["packet_id"] == RESIDENT_ADULT_PACKET_ID, "adult pack packet ID is invalid")
            _require(item["status"] in _ALLOWED_STATUSES, "adult pack status is invalid")
            _validate_preregistration(item["preregistration"])
            _validate_pack_values(pack_kind, item["values"], actor_stages=actor_stages)
            content = {key: deepcopy(item[key]) for key in item if key != "content_sha256"}
            _require(
                isinstance(item["content_sha256"], str)
                and _SHA256_PATTERN.fullmatch(item["content_sha256"]) is not None
                and item["content_sha256"] == sha256_json(content),
                "adult pack content hash is invalid",
            )

    execution = contract["execution"]
    _require(
        isinstance(execution, Mapping) and set(execution) == _EXECUTION_FIELDS,
        "resident adult execution fields must be exact",
    )
    _require(
        execution["schema_version"] == RESIDENT_ADULT_EXECUTION_SCHEMA_VERSION,
        "resident adult execution schema is invalid",
    )
    _require(execution["mode"] in _ALLOWED_MODES, "resident adult execution mode is invalid")
    _require(
        isinstance(execution["seed"], int)
        and not isinstance(execution["seed"], bool)
        and execution["seed"] > 0
        and isinstance(config_seed, int)
        and not isinstance(config_seed, bool)
        and config_seed > 0,
        "resident adult and upstream config seeds must both be explicit positive integers",
    )
    _require(
        isinstance(execution["pack_refs"], Mapping)
        and set(execution["pack_refs"]) == set(PACK_KINDS)
        and all(
            isinstance(ref, Mapping) and set(ref) == _PACK_REF_FIELDS
            for ref in execution["pack_refs"].values()
        ),
        "resident adult execution pack refs are invalid",
    )
    selected = resolve_resident_adult_packs(contract)
    for pack_kind, pack in selected.items():
        registration = pack["preregistration"]
        _require(
            registration["mode"] == execution["mode"]
            and registration["fixture_set_id"] == execution["fixture_set_id"]
            and execution["seed"] in registration["seeds"]
            and registration["observation_window_ticks"] == execution["observation_window_ticks"]
            and registration["tolerance_u64"] == execution["tolerance_u64"]
            and registration["stop_rule"] == execution["stop_rule"],
            f"resident adult {pack_kind} preregistration differs from execution",
        )
        expected_status = (
            PARAMETER_STATUS_CALIBRATION_ONLY
            if execution["mode"] == CALIBRATION_MODE
            else PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT
        )
        _require(pack["status"] == expected_status, "resident adult pack status differs from execution mode")


def build_resident_adult_contract(
    *,
    registries: Mapping[str, Sequence[Mapping[str, Any]]],
    execution: Mapping[str, Any],
    actor_stages: Mapping[str, str],
    config_seed: int,
) -> dict[str, Any]:
    contract = {
        "schema_version": RESIDENT_ADULT_CONTRACT_SCHEMA_VERSION,
        "implementation_status": RESIDENT_ADULT_IMPLEMENTATION_STATUS,
        "state_schema_version": RESIDENT_ADULT_ECOSYSTEM_STATE_SCHEMA_VERSION,
        "event_schema_version": RESIDENT_ADULT_EVENT_SCHEMA_VERSION,
        "projection_schema_version": RESIDENT_ADULT_PROJECTION_SCHEMA_VERSION,
        "parameter_registries": {
            pack_kind: {
                "schema_version": RESIDENT_ADULT_PARAMETER_REGISTRY_SCHEMA_VERSION,
                "pack_kind": pack_kind,
                "packs": [deepcopy(dict(item)) for item in registries[pack_kind]],
            }
            for pack_kind in PACK_KINDS
        },
        "execution": deepcopy(dict(execution)),
    }
    validate_resident_adult_contract(
        contract, actor_stages=actor_stages, config_seed=config_seed
    )
    return contract


__all__ = [
    "EVIDENCE_REVISION_EXPLORATION_OPENNESS",
    "GOAL_PERSISTENCE_SWITCH_COST",
    "HARM_AVERSION_ESCALATION_THRESHOLD",
    "NAMED_OTHER_COMMITMENT_COST_BEARING",
    "PACK_KIND_INTEGRATION",
    "PACK_KIND_PERSONALITY",
    "PACK_KIND_RULE_SEEDS",
    "PERSONALITY_RESPONSIBILITIES",
    "RECIPROCITY_COOPERATION_SENSITIVITY",
    "RESIDENT_ADULT_ACTOR_STATE_SCHEMA_VERSION",
    "RESIDENT_ADULT_CONFIG_SCHEMA_VERSION",
    "RESIDENT_ADULT_CONTRACT_SCHEMA_VERSION",
    "RESIDENT_ADULT_ECOSYSTEM_STATE_SCHEMA_VERSION",
    "RESIDENT_ADULT_EVENT_SCHEMA_VERSION",
    "RESIDENT_ADULT_EXECUTION_SCHEMA_VERSION",
    "RESIDENT_ADULT_IMPLEMENTATION_STATUS",
    "RESIDENT_ADULT_PACKET_ID",
    "RESIDENT_ADULT_PERSONALITY_SCHEMA_VERSION",
    "RESIDENT_ADULT_PROJECTION_SCHEMA_VERSION",
    "RESIDENT_ADULT_RULE_SCHEMA_VERSION",
    "RESIDENT_ADULT_STATE_SCHEMA_VERSION",
    "RISK_UNCERTAINTY_TOLERANCE",
    "RULE_SOURCE_TYPES",
    "assess_personality_responsibility",
    "build_adult_rule_from_knowledge",
    "build_resident_adult_contract",
    "build_resident_adult_parameter_pack",
    "modulate_goal_persistence_policy",
    "modulate_comparison_evidence",
    "pack_ref",
    "project_rule_to_agency_knowledge",
    "resolve_resident_adult_packs",
    "rule_is_callable",
    "validate_adult_rule_seed",
    "validate_resident_adult_contract",
    "validate_resident_adult_rule_values",
]
