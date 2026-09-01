"""Versioned M7A/M7B parent-integration contract and fail-closed adapter.

This module does not add a group actor, authority score, supernatural fact, or
new physical operation.  It binds two separately qualified reference slices
into one opt-in config-v13 lineage and exposes the only M7A evidence that M7B
may consume: public, source-bound, already-settled consequences visible to the
resident recording an interpretation.
"""

from __future__ import annotations

from copy import deepcopy
import re
from typing import Any, Mapping

from .canonical import sha256_json
from .errors import ContractViolation
from .resident_action import PARAMETER_STATUS_CALIBRATION_ONLY
from .resident_adult import (
    PACK_KIND_RULE_SEEDS,
    RULE_SOURCE_TYPES,
    build_adult_rule_from_knowledge,
    build_resident_adult_parameter_pack,
    pack_ref as adult_pack_ref,
    resolve_resident_adult_packs,
    validate_resident_adult_rule_values,
)
from .resident_agency import (
    build_resident_agency_parameter_pack,
    pack_ref as agency_pack_ref,
    resolve_resident_agency_pack,
    validate_resident_agency_values,
)
from .resident_body import (
    CALIBRATION_MODE,
    build_resident_body_parameter_pack,
    pack_ref as body_pack_ref,
    resolve_resident_body_pack,
)
from .resident_coordination import (
    RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
    RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
    validate_resident_coordination_contract,
)
from .resident_ecology import (
    build_resident_ecology_parameter_pack,
    pack_ref as ecology_pack_ref,
    resolve_resident_ecology_pack,
)
from .resident_learning import (
    PACK_KIND_MEMORY_LIFECYCLE,
    build_resident_learning_parameter_pack,
    pack_ref as learning_pack_ref,
    resolve_resident_learning_packs,
)
from .resident_threat import (
    EVENT_CONTACT_RESOLVED as THREAT_CONTACT_RESOLVED,
    EVENT_RESPONSE_SETTLED as THREAT_RESPONSE_SETTLED,
    RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
    RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
    validate_resident_threat_contract,
)


RESIDENT_PARENT_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v13"
RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v13"
RESIDENT_PARENT_EVENT_SCHEMA_VERSION = "mcsk-ecosystem-event-v11"
# Config-v14 is an additive P1 envelope over the exact parent contract.  The
# parent contract remains event-v11; its runtime adapter may read the same
# settled M7A kinds after the outer journal has upgraded them to event-v12.
RESIDENT_PARENT_RUNTIME_EVENT_SCHEMA_VERSIONS = frozenset(
    {RESIDENT_PARENT_EVENT_SCHEMA_VERSION, "mcsk-ecosystem-event-v12"}
)
RESIDENT_PARENT_PROJECTION_SCHEMA_VERSION = (
    "mcsk-resident-action-evidence-v10-draft"
)
RESIDENT_PARENT_INTEGRATION_SCHEMA_VERSION = (
    "mcsk-resident-agency-parent-integration-v2"
)
RESIDENT_PARENT_CALIBRATION_OVERLAY_SCHEMA_VERSION = (
    "mcsk-resident-parent-calibration-overlay-v3"
)
RESIDENT_M7A_TO_M7B_ADAPTER_SCHEMA_VERSION = (
    "mcsk-m7a-to-m7b-evidence-adapter-v1"
)
RESIDENT_PARENT_IMPLEMENTATION_STATUS = "INTEGRATED_REFERENCE_ONLY"

M7A_TO_M7B_ALLOWED_EVENT_KINDS = frozenset(
    {THREAT_CONTACT_RESOLVED, THREAT_RESPONSE_SETTLED}
)

_CONTRACT_FIELDS = {
    "schema_version",
    "implementation_status",
    "config_schema_version",
    "state_schema_version",
    "event_schema_version",
    "projection_schema_version",
    "source_contracts",
    "calibration_overlay",
    "m7a_to_m7b_adapter",
    "authorizations",
}
_SOURCE_FIELDS = {
    "packet_id",
    "config_schema_version",
    "event_schema_version",
    "contract_sha256",
}
_ADAPTER_FIELDS = {
    "schema_version",
    "source_event_schema_version",
    "target_event_schema_version",
    "allowed_source_event_kinds",
    "visibility_policy",
    "private_state_policy",
    "authorization_effect",
}
_AUTHORIZATION_FIELDS = {
    "group_actor",
    "leadership_state",
    "legitimacy_score",
    "supernatural_world_fact",
    "war_state",
    "production_deployment",
}
_CALIBRATION_OVERLAY_FIELDS = {
    "schema_version",
    "status",
    "source",
    "values",
    "content_sha256",
}
_CALIBRATION_VALUE_FIELDS = {
    "location_affordance_overrides",
    "initial_actor_space_overrides",
    "relation_memory_decay_interval_ticks",
    "body_pack",
    "ecology_pack",
    "agency_pack",
    "adult_rule_pack",
    "learning_memory_pack",
}
_PACK_COMMITMENT_FIELDS = {
    "base_pack_ref",
    "base_content_sha256",
    "effective_pack_ref",
    "effective_content_sha256",
    "selection_policy",
}
_PACK_REF_FIELDS = {"pack_id", "pack_version", "packet_id"}
_ADULT_PACK_REF_FIELDS = {"pack_kind", *_PACK_REF_FIELDS}
_TYPED_PACK_LABELS = {"adult_rule_pack", "learning_memory_pack"}
_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")

_PARENT_CALIBRATION_OWNER = "Echo Reforged parent-v13 calibration reference"
_PARENT_CALIBRATION_SOURCE = (
    "REQ-20260804 Phase 5 Owner-confirmed preregistration"
)
_PARENT_PACK_IDENTITIES = {
    "body_pack": ("m13-parent-body-calibration", "v1"),
    "ecology_pack": ("m13-parent-ecology-calibration", "v1"),
    "agency_pack": ("m13-parent-agency-calibration", "v1"),
    "adult_rule_pack": ("m13-parent-adult-rule-calibration", "v2"),
    "learning_memory_pack": ("m13-parent-learning-memory-calibration", "v2"),
}
_PARENT_PACK_SELECTION_POLICIES = {
    "body_pack": "parent-execution-selected",
    "ecology_pack": "parent-execution-selected",
    "agency_pack": "parent-overlay-effective-unselected",
    "adult_rule_pack": "parent-overlay-effective-unselected",
    "learning_memory_pack": "parent-overlay-effective-unselected",
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _find_pack(
    packs: Any,
    reference: Mapping[str, Any],
    *,
    label: str,
) -> dict[str, Any]:
    _require(isinstance(packs, list), f"{label} registry packs are invalid")
    matches = [
        pack
        for pack in packs
        if isinstance(pack, Mapping)
        and all(pack.get(field) == value for field, value in reference.items())
    ]
    _require(len(matches) == 1, f"{label} pack commitment must resolve exactly once")
    return deepcopy(dict(matches[0]))


def _consume(
    actor_id: str, resource: str, operation_domain: str
) -> dict[str, Any]:
    return {
        "operation": "consume_resource",
        "resource": resource,
        "source_account_id": f"acct:{actor_id}",
        "destination_account_id": "sink:consumed",
        "amount": 1,
        "target_actor_id": actor_id,
        "operation_domain": operation_domain,
    }


def _gather(
    actor_id: str,
    *,
    source_id: str,
    account_id: str,
    resource: str,
) -> dict[str, Any]:
    return {
        "operation": "gather_resource",
        "source_id": source_id,
        "resource": resource,
        "source_account_id": account_id,
        "destination_account_id": f"acct:{actor_id}",
        "amount": 1,
        "target_actor_id": actor_id,
        "required_tool_object_id": None,
        "operation_domain": "ecology_gathering",
    }


def _knowledge_seed(
    *,
    actor_id: str,
    knowledge_id: str,
    supports_domains: list[str],
    physical_spec: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "knowledge_id": knowledge_id,
        "source_ref": f"M4A-survival-affordance:{actor_id}:{knowledge_id}",
        "certainty_u64": 100,
        "supports_domains": deepcopy(supports_domains),
        "physical_spec": deepcopy(dict(physical_spec)),
    }


def _parent_body_values(base_values: Mapping[str, Any]) -> dict[str, Any]:
    values = deepcopy(dict(base_values))
    profiles = values["actor_profiles"]
    _require(
        {f"p{index:03d}" for index in range(8)}.issubset(profiles),
        "resident parent body calibration requires the eight-resident fixture",
    )
    for actor_id, amount in {
        "p002": 2,
        "p003": 2,
        "p004": 1,
        "p006": 1,
    }.items():
        current = profiles[actor_id]["initial_body_resources"]["thermal_support"]
        _require(
            current == 0,
            f"resident parent body base thermal support drifted: {actor_id}",
        )
        profiles[actor_id]["initial_body_resources"]["thermal_support"] = amount
    deltas = values["operation_deltas"]
    _require(
        deltas["warming_thermal_delta_per_unit_i64"] == 15
        and deltas["care_injury_recovery_u64"] == 10,
        "resident parent body recovery base values drifted",
    )
    deltas["warming_thermal_delta_per_unit_i64"] = 50
    deltas["care_injury_recovery_u64"] = 30
    pain_rules = [
        rule for rule in values["penalty_rules"] if rule["channel"] == "pain_u64"
    ]
    _require(
        len(pain_rules) == 1 and pain_rules[0]["action_penalty_u64"] == 15,
        "resident parent body pain penalty base value drifted",
    )
    pain_rules[0]["action_penalty_u64"] = 10
    labor_penalties = {
        "nutrition_u64": 5,
        "hydration_u64": 5,
        "sleep_debt_u64": 2,
        "fatigue_u64": 5,
        "pain_u64": 2,
        "injury_u64": 10,
    }
    for rule in values["penalty_rules"]:
        if rule["channel"] in labor_penalties:
            rule["labor_penalty_u64"] = labor_penalties[rule["channel"]]
    return values


def _parent_ecology_values(base_values: Mapping[str, Any]) -> dict[str, Any]:
    values = deepcopy(dict(base_values))
    for location_id, expected in {"settlement": 8, "outpost": 5}.items():
        location = values["locations"][location_id]
        _require(
            location["insulation_u64"] == expected,
            f"resident parent ecology shelter base value drifted: {location_id}",
        )
        location["insulation_u64"] = values["modifier_scale_u64"]
    additions = [
        {
            "source_id": "settlement-water",
            "account_id": "env:settlement-water",
            "location_id": "settlement",
            "resource": "water",
            "initial_amount_u64": 64,
            "gather_amount_u64": 1,
            "required_tool_object_id": None,
            "minimum_labor_u64": 1,
        },
        {
            "source_id": "outpost-water",
            "account_id": "env:outpost-water",
            "location_id": "outpost",
            "resource": "water",
            "initial_amount_u64": 24,
            "gather_amount_u64": 1,
            "required_tool_object_id": None,
            "minimum_labor_u64": 1,
        },
        {
            "source_id": "settlement-food",
            "account_id": "env:settlement-food",
            "location_id": "settlement",
            "resource": "food",
            "initial_amount_u64": 48,
            "gather_amount_u64": 1,
            "required_tool_object_id": None,
            "minimum_labor_u64": 1,
        },
        {
            "source_id": "outpost-food",
            "account_id": "env:outpost-food",
            "location_id": "outpost",
            "resource": "food",
            "initial_amount_u64": 16,
            "gather_amount_u64": 1,
            "required_tool_object_id": None,
            "minimum_labor_u64": 1,
        },
    ]
    existing_source_ids = {source["source_id"] for source in values["sources"]}
    existing_account_ids = {source["account_id"] for source in values["sources"]}
    _require(
        not existing_source_ids.intersection(
            source["source_id"] for source in additions
        )
        and not existing_account_ids.intersection(
            source["account_id"] for source in additions
        ),
        "resident parent ecology finite-source IDs already exist in the base pack",
    )
    values["sources"].extend(additions)
    return values


def _parent_agency_values(base_values: Mapping[str, Any]) -> dict[str, Any]:
    values = validate_resident_agency_values(base_values)
    actor_ids = sorted(values["knowledge_seeds_by_actor"])
    _require(
        {f"p{index:03d}" for index in range(8)}.issubset(actor_ids),
        "resident parent agency calibration requires the eight-resident fixture",
    )
    nutrition_domain = next(
        domain
        for domain in values["need_policy"]["domains"]
        if domain["domain"] == "nutrition"
    )
    hydration_domain = next(
        domain
        for domain in values["need_policy"]["domains"]
        if domain["domain"] == "hydration"
    )
    nutrition_target = next(
        target
        for target in values["goal_policy"]["targets"]
        if target["domain"] == "nutrition"
    )
    hydration_target = next(
        target
        for target in values["goal_policy"]["targets"]
        if target["domain"] == "hydration"
    )
    _require(
        nutrition_domain["acceptable_min_i64"] == 60
        and nutrition_target["target_condition"]["minimum_i64"] == 60,
        "resident parent nutrition base threshold drifted",
    )
    _require(
        hydration_domain["acceptable_min_i64"] == 60
        and hydration_target["target_condition"]["minimum_i64"] == 60,
        "resident parent hydration base threshold drifted",
    )
    nutrition_domain["acceptable_min_i64"] = 51
    nutrition_target["target_condition"]["minimum_i64"] = 51
    hydration_domain["acceptable_min_i64"] = 59
    hydration_target["target_condition"]["minimum_i64"] = 59
    for actor_id, items in values["knowledge_seeds_by_actor"].items():
        additions: list[dict[str, Any]] = []
        if actor_id in {"p002", "p003", "p004", "p006"}:
            additions.append(
                _knowledge_seed(
                    actor_id=actor_id,
                    knowledge_id="consume-owned-thermal-support-at-outpost",
                    supports_domains=["thermal"],
                    physical_spec=_consume(
                        actor_id, "thermal_support", "body_warming"
                    ),
                )
            )
        additions.extend(
            [
                _knowledge_seed(
                    actor_id=actor_id,
                    knowledge_id="consume-owned-food",
                    supports_domains=["nutrition"],
                    physical_spec=_consume(
                        actor_id, "food", "food_consumption"
                    ),
                ),
                _knowledge_seed(
                    actor_id=actor_id,
                    knowledge_id="consume-owned-water",
                    supports_domains=["hydration"],
                    physical_spec=_consume(
                        actor_id, "water", "water_consumption"
                    ),
                ),
                _knowledge_seed(
                    actor_id=actor_id,
                    knowledge_id="consume-owned-basic-care",
                    supports_domains=["injury"],
                    physical_spec=_consume(
                        actor_id, "basic_care", "body_basic_care"
                    ),
                ),
            ]
        )
        for source_id, account_id, resource in (
            ("settlement-water", "env:settlement-water", "water"),
            ("outpost-water", "env:outpost-water", "water"),
            ("settlement-food", "env:settlement-food", "food"),
            ("outpost-food", "env:outpost-food", "food"),
        ):
            additions.append(
                _knowledge_seed(
                    actor_id=actor_id,
                    knowledge_id=f"gather-finite-{source_id}",
                    supports_domains=[
                        "hydration" if resource == "water" else "nutrition"
                    ],
                    physical_spec=_gather(
                        actor_id,
                        source_id=source_id,
                        account_id=account_id,
                        resource=resource,
                    ),
                )
            )
        known_ids = {item["knowledge_id"] for item in items}
        for item in additions:
            if item["knowledge_id"] not in known_ids:
                items.append(item)
                known_ids.add(item["knowledge_id"])
    values["comparison_evidence_by_operation"]["body_warming"] = {
        "progress_kind": "direct",
        "time_to_effect_ticks": 1,
        "reversibility": "reversible",
        "risk_u64": 0,
        "uncertainty_u64": 0,
        "resource_opportunity_cost_u64": 1,
    }
    return validate_resident_agency_values(values, actor_ids=actor_ids)


def _parent_adult_rule_values(
    base_values: Mapping[str, Any],
    *,
    agency_values: Mapping[str, Any],
) -> dict[str, Any]:
    base = validate_resident_adult_rule_values(base_values)
    values = {
        key: deepcopy(value)
        for key, value in base.items()
        if key != "rules_by_actor"
    }
    rules_by_actor: dict[str, list[dict[str, Any]]] = {}
    for actor_id in sorted(base["rules_by_actor"]):
        knowledge_items = deepcopy(
            agency_values["knowledge_seeds_by_actor"][actor_id]
        )
        _require(
            bool(knowledge_items),
            f"resident parent capable actor lacks agency knowledge: {actor_id}",
        )
        rules: list[dict[str, Any]] = []
        for source_index, source_type in enumerate(RULE_SOURCE_TYPES):
            knowledge = knowledge_items[source_index % len(knowledge_items)]
            spec = knowledge["physical_spec"]
            template_key = spec.get("operation_domain") or spec["operation"]
            rules.append(
                build_adult_rule_from_knowledge(
                    actor_id=actor_id,
                    source_type=source_type,
                    source_index=source_index,
                    knowledge=knowledge,
                    confidence_u64=(
                        int(knowledge["certainty_u64"])
                        if source_index < len(knowledge_items)
                        else 0
                    ),
                    comparison_template=agency_values[
                        "comparison_evidence_by_operation"
                    ][template_key],
                )
            )
        rules_by_actor[actor_id] = rules
    values["rules_by_actor"] = rules_by_actor

    thermal_edges = {
        "p002": (("field", "route:river"), ("route:river", "outpost")),
        "p003": (("river", "route:river"), ("route:river", "outpost")),
    }
    for actor_id, edges in thermal_edges.items():
        for offset, (from_location_id, to_location_id) in enumerate(
            edges, start=4
        ):
            knowledge = {
                "knowledge_id": (
                    f"path-{from_location_id}-to-{to_location_id}".replace(
                        ":", "-"
                    )
                ),
                "certainty_u64": 100,
                "supports_domains": ["thermal"],
                "physical_spec": {
                    "operation": "move",
                    "from_location_id": from_location_id,
                    "to_location_id": to_location_id,
                    "target_actor_id": actor_id,
                },
            }
            rules_by_actor[actor_id].append(
                build_adult_rule_from_knowledge(
                    actor_id=actor_id,
                    source_type="ordinary_life_knowledge",
                    source_index=offset,
                    knowledge=knowledge,
                    confidence_u64=100,
                    comparison_template=agency_values[
                        "comparison_evidence_by_operation"
                    ]["move"],
                )
            )
    # p003 can leave the river for thermal shelter, so the same capable adult
    # must retain the ordinary reverse route needed to return to the only
    # source-bound river-water affordance. This is parent-only knowledge; it
    # does not seed a dependent/newborn with an adult prior or rule.
    hydration_return = {
        "knowledge_id": "path-route-river-to-river",
        "certainty_u64": 100,
        "supports_domains": ["hydration"],
        "physical_spec": {
            "operation": "move",
            "from_location_id": "route:river",
            "to_location_id": "river",
            "target_actor_id": "p003",
        },
    }
    rules_by_actor["p003"].append(
        build_adult_rule_from_knowledge(
            actor_id="p003",
            source_type="ordinary_life_knowledge",
            source_index=6,
            knowledge=hydration_return,
            confidence_u64=100,
            comparison_template=agency_values[
                "comparison_evidence_by_operation"
            ]["move"],
        )
    )
    warm_locations = {
        "p002": ["outpost"],
        "p003": ["route:river", "outpost"],
        "p004": ["settlement"],
        "p006": ["settlement"],
    }
    for actor_id, location_ids in warm_locations.items():
        warm_rules = [
            rule
            for rule in rules_by_actor[actor_id]
            if rule["plan_fragment"]["physical_spec"].get("operation_domain")
            == "body_warming"
            and rule["confidence_u64"] > 0
        ]
        _require(
            len(warm_rules) == 1,
            f"resident parent actor must have one callable warming rule: {actor_id}",
        )
        warm_rules[0]["applicability"]["location_ids"] = location_ids

    def append_resource_rule(
        actor_id: str,
        *,
        resource: str,
        source_index: int,
        template_key: str,
    ) -> None:
        rules = rules_by_actor[actor_id]
        if any(
            rule["confidence_u64"] > 0
            and rule["plan_fragment"]["physical_spec"].get("operation")
            == "consume_resource"
            and rule["plan_fragment"]["physical_spec"].get("resource")
            == resource
            for rule in rules
        ):
            return
        matches = [
            item
            for item in agency_values["knowledge_seeds_by_actor"][actor_id]
            if item["physical_spec"].get("operation") == "consume_resource"
            and item["physical_spec"].get("resource") == resource
        ]
        _require(
            len(matches) == 1,
            f"resident parent actor must have one {resource} seed: {actor_id}",
        )
        rules.append(
            build_adult_rule_from_knowledge(
                actor_id=actor_id,
                source_type="ordinary_life_knowledge",
                source_index=source_index,
                knowledge=matches[0],
                confidence_u64=100,
                comparison_template=agency_values[
                    "comparison_evidence_by_operation"
                ][template_key],
            )
        )

    for actor_id in sorted(rules_by_actor):
        append_resource_rule(
            actor_id,
            resource="food",
            source_index=8,
            template_key="food_consumption",
        )
        append_resource_rule(
            actor_id,
            resource="water",
            source_index=9,
            template_key="water_consumption",
        )
        supply_knowledge = [
            item
            for item in agency_values["knowledge_seeds_by_actor"][actor_id]
            if item["knowledge_id"].startswith("gather-finite-")
        ]
        _require(
            len(supply_knowledge) == 4,
            f"resident parent actor has wrong finite supply seed count: {actor_id}",
        )
        source_locations = {
            "settlement-water": "settlement",
            "outpost-water": "outpost",
            "settlement-food": "settlement",
            "outpost-food": "outpost",
        }
        for offset, knowledge in enumerate(supply_knowledge, start=10):
            rule = build_adult_rule_from_knowledge(
                actor_id=actor_id,
                source_type="ordinary_life_knowledge",
                source_index=offset,
                knowledge=knowledge,
                confidence_u64=100,
                comparison_template=agency_values[
                    "comparison_evidence_by_operation"
                ]["ecology_gathering"],
            )
            rule["applicability"]["location_ids"] = [
                source_locations[knowledge["physical_spec"]["source_id"]]
            ]
            rules_by_actor[actor_id].append(rule)
        append_resource_rule(
            actor_id,
            resource="basic_care",
            source_index=16,
            template_key="body_basic_care",
        )
    return validate_resident_adult_rule_values(values)


def _parent_learning_memory_values(
    base_values: Mapping[str, Any],
) -> dict[str, Any]:
    """Apply the preregistered long-horizon memory interval only in v13."""

    values = deepcopy(dict(base_values))
    _require(
        values.get("decay_interval_ticks") == 3
        and values.get("decay_delta_u64") == 15,
        "resident parent learning base differs from frozen M5 memory values",
    )
    values["decay_interval_ticks"] = 20
    return values


def _build_effective_pack_set(
    *,
    base_body_pack: Mapping[str, Any],
    base_ecology_pack: Mapping[str, Any],
    base_agency_pack: Mapping[str, Any],
    base_adult_rule_pack: Mapping[str, Any],
    base_learning_memory_pack: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    bases = {
        "body_pack": base_body_pack,
        "ecology_pack": base_ecology_pack,
        "agency_pack": base_agency_pack,
        "adult_rule_pack": base_adult_rule_pack,
        "learning_memory_pack": base_learning_memory_pack,
    }
    for label, pack in bases.items():
        _require(
            pack["status"] == PARAMETER_STATUS_CALIBRATION_ONLY
            and pack["preregistration"]["mode"] == CALIBRATION_MODE,
            f"resident parent {label} base must be CALIBRATION_ONLY",
        )
    agency_values = _parent_agency_values(base_agency_pack["values"])
    adult_rule_values = _parent_adult_rule_values(
        base_adult_rule_pack["values"], agency_values=agency_values
    )
    body_id, body_version = _PARENT_PACK_IDENTITIES["body_pack"]
    ecology_id, ecology_version = _PARENT_PACK_IDENTITIES["ecology_pack"]
    agency_id, agency_version = _PARENT_PACK_IDENTITIES["agency_pack"]
    adult_id, adult_version = _PARENT_PACK_IDENTITIES["adult_rule_pack"]
    learning_id, learning_version = _PARENT_PACK_IDENTITIES[
        "learning_memory_pack"
    ]
    return {
        "body_pack": build_resident_body_parameter_pack(
            pack_id=body_id,
            pack_version=body_version,
            owner=_PARENT_CALIBRATION_OWNER,
            status=PARAMETER_STATUS_CALIBRATION_ONLY,
            source=_PARENT_CALIBRATION_SOURCE,
            preregistration=base_body_pack["preregistration"],
            values=_parent_body_values(base_body_pack["values"]),
        ),
        "ecology_pack": build_resident_ecology_parameter_pack(
            pack_id=ecology_id,
            pack_version=ecology_version,
            owner=_PARENT_CALIBRATION_OWNER,
            status=PARAMETER_STATUS_CALIBRATION_ONLY,
            source=_PARENT_CALIBRATION_SOURCE,
            preregistration=base_ecology_pack["preregistration"],
            values=_parent_ecology_values(base_ecology_pack["values"]),
        ),
        "agency_pack": build_resident_agency_parameter_pack(
            pack_id=agency_id,
            pack_version=agency_version,
            owner=_PARENT_CALIBRATION_OWNER,
            status=PARAMETER_STATUS_CALIBRATION_ONLY,
            source=_PARENT_CALIBRATION_SOURCE,
            preregistration=base_agency_pack["preregistration"],
            values=agency_values,
        ),
        "adult_rule_pack": build_resident_adult_parameter_pack(
            pack_kind=PACK_KIND_RULE_SEEDS,
            pack_id=adult_id,
            pack_version=adult_version,
            owner=_PARENT_CALIBRATION_OWNER,
            status=PARAMETER_STATUS_CALIBRATION_ONLY,
            source=_PARENT_CALIBRATION_SOURCE,
            preregistration=base_adult_rule_pack["preregistration"],
            values=adult_rule_values,
        ),
        "learning_memory_pack": build_resident_learning_parameter_pack(
            pack_kind=PACK_KIND_MEMORY_LIFECYCLE,
            pack_id=learning_id,
            pack_version=learning_version,
            owner=_PARENT_CALIBRATION_OWNER,
            status=PARAMETER_STATUS_CALIBRATION_ONLY,
            source=_PARENT_CALIBRATION_SOURCE,
            preregistration=base_learning_memory_pack["preregistration"],
            values=_parent_learning_memory_values(
                base_learning_memory_pack["values"]
            ),
        ),
    }


def _base_pack_set(
    *,
    resident_body_contract: Mapping[str, Any],
    resident_ecology_contract: Mapping[str, Any],
    resident_agency_contract: Mapping[str, Any],
    resident_adult_contract: Mapping[str, Any],
    resident_learning_contract: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    return {
        "body_pack": resolve_resident_body_pack(resident_body_contract),
        "ecology_pack": resolve_resident_ecology_pack(resident_ecology_contract),
        "agency_pack": resolve_resident_agency_pack(resident_agency_contract),
        "adult_rule_pack": resolve_resident_adult_packs(resident_adult_contract)[
            PACK_KIND_RULE_SEEDS
        ],
        "learning_memory_pack": resolve_resident_learning_packs(
            resident_learning_contract
        )[PACK_KIND_MEMORY_LIFECYCLE],
    }


def _pack_reference(label: str, pack: Mapping[str, Any]) -> dict[str, str]:
    if label == "body_pack":
        return body_pack_ref(pack)
    if label == "ecology_pack":
        return ecology_pack_ref(pack)
    if label == "agency_pack":
        return agency_pack_ref(pack)
    if label == "adult_rule_pack":
        return adult_pack_ref(pack)
    return learning_pack_ref(pack)


def _pack_commitment(
    label: str,
    *,
    base_pack: Mapping[str, Any],
    effective_pack: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "base_pack_ref": _pack_reference(label, base_pack),
        "base_content_sha256": base_pack["content_sha256"],
        "effective_pack_ref": _pack_reference(label, effective_pack),
        "effective_content_sha256": effective_pack["content_sha256"],
        "selection_policy": _PARENT_PACK_SELECTION_POLICIES[label],
    }


def build_resident_parent_calibration_overlay(
    *,
    resident_body_contract: Mapping[str, Any],
    resident_ecology_contract: Mapping[str, Any],
    resident_agency_contract: Mapping[str, Any],
    resident_adult_contract: Mapping[str, Any],
    resident_learning_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Build the content-addressed, parent-only Phase 5 calibration slice."""

    base_packs = _base_pack_set(
        resident_body_contract=resident_body_contract,
        resident_ecology_contract=resident_ecology_contract,
        resident_agency_contract=resident_agency_contract,
        resident_adult_contract=resident_adult_contract,
        resident_learning_contract=resident_learning_contract,
    )
    effective_packs = _build_effective_pack_set(
        base_body_pack=base_packs["body_pack"],
        base_ecology_pack=base_packs["ecology_pack"],
        base_agency_pack=base_packs["agency_pack"],
        base_adult_rule_pack=base_packs["adult_rule_pack"],
        base_learning_memory_pack=base_packs["learning_memory_pack"],
    )
    basis = {
        "schema_version": RESIDENT_PARENT_CALIBRATION_OVERLAY_SCHEMA_VERSION,
        "status": "CALIBRATION_ONLY",
        "source": _PARENT_CALIBRATION_SOURCE,
        "values": {
            "location_affordance_overrides": {
                "route:river": {"warming_supported": True}
            },
            "initial_actor_space_overrides": {
                "p000": None,
                "p007": None,
            },
            "relation_memory_decay_interval_ticks": 12,
            **{
                label: _pack_commitment(
                    label,
                    base_pack=base_packs[label],
                    effective_pack=effective_packs[label],
                )
                for label in (
                    "body_pack",
                    "ecology_pack",
                    "agency_pack",
                    "adult_rule_pack",
                    "learning_memory_pack",
                )
            },
        },
    }
    overlay = {**basis, "content_sha256": sha256_json(basis)}
    validate_resident_parent_calibration_overlay(overlay)
    return overlay


def validate_resident_parent_calibration_overlay(
    overlay: Mapping[str, Any],
) -> None:
    """Reject unversioned, uncommitted, or authority-expanding overrides."""

    _require(
        isinstance(overlay, Mapping)
        and set(overlay) == _CALIBRATION_OVERLAY_FIELDS,
        "resident parent calibration overlay fields are invalid",
    )
    _require(
        overlay["schema_version"]
        == RESIDENT_PARENT_CALIBRATION_OVERLAY_SCHEMA_VERSION
        and overlay["status"] == "CALIBRATION_ONLY"
        and overlay["source"] == _PARENT_CALIBRATION_SOURCE,
        "resident parent calibration overlay identity is invalid",
    )
    values = overlay["values"]
    _require(
        isinstance(values, Mapping)
        and set(values) == _CALIBRATION_VALUE_FIELDS,
        "resident parent calibration values are invalid",
    )
    _require(
        values["location_affordance_overrides"]
        == {"route:river": {"warming_supported": True}},
        "resident parent location affordance override is invalid",
    )
    _require(
        values["initial_actor_space_overrides"]
        == {"p000": None, "p007": None},
        "resident parent initial actor-space override is invalid",
    )
    _require(
        values["relation_memory_decay_interval_ticks"] == 12,
        "resident parent relation memory interval is invalid",
    )
    for label in (
        "body_pack",
        "ecology_pack",
        "agency_pack",
        "adult_rule_pack",
        "learning_memory_pack",
    ):
        commitment = values[label]
        ref_fields = (
            _ADULT_PACK_REF_FIELDS
            if label in _TYPED_PACK_LABELS
            else _PACK_REF_FIELDS
        )
        _require(
            isinstance(commitment, Mapping)
            and set(commitment) == _PACK_COMMITMENT_FIELDS
            and isinstance(commitment["base_pack_ref"], Mapping)
            and set(commitment["base_pack_ref"]) == ref_fields
            and isinstance(commitment["effective_pack_ref"], Mapping)
            and set(commitment["effective_pack_ref"]) == ref_fields,
            f"resident parent {label} commitment fields are invalid",
        )
        _require(
            all(
                isinstance(value, str)
                and _SHA256_PATTERN.fullmatch(value) is not None
                for value in (
                    commitment["base_content_sha256"],
                    commitment["effective_content_sha256"],
                )
            )
            and commitment["selection_policy"]
            == _PARENT_PACK_SELECTION_POLICIES[label],
            f"resident parent {label} commitment identity is invalid",
        )
    basis = {
        key: deepcopy(overlay[key])
        for key in overlay
        if key != "content_sha256"
    }
    _require(
        overlay["content_sha256"] == sha256_json(basis),
        "resident parent calibration overlay hash is invalid",
    )


def _append_exact_pack(
    packs: list[dict[str, Any]],
    pack: Mapping[str, Any],
    reference: Mapping[str, Any],
    *,
    label: str,
) -> None:
    matches = [
        item
        for item in packs
        if all(item.get(field) == value for field, value in reference.items())
    ]
    if matches:
        _require(
            len(matches) == 1 and matches[0] == pack,
            f"resident parent {label} effective pack identity collides",
        )
        return
    packs.append(deepcopy(dict(pack)))


def materialize_resident_parent_calibration_contracts(
    *,
    resident_parent_contract: Mapping[str, Any],
    resident_body_contract: Mapping[str, Any],
    resident_ecology_contract: Mapping[str, Any],
    resident_agency_contract: Mapping[str, Any],
    resident_adult_contract: Mapping[str, Any],
    resident_learning_contract: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    """Materialize v13-only effective packs without changing v7-v12 sources."""

    overlay = resident_parent_contract.get("calibration_overlay")
    _require(
        isinstance(overlay, Mapping),
        "resident parent calibration materialization requires its overlay",
    )
    validate_resident_parent_calibration_overlay(overlay)
    contracts = {
        "resident_body": deepcopy(dict(resident_body_contract)),
        "resident_ecology": deepcopy(dict(resident_ecology_contract)),
        "resident_agency": deepcopy(dict(resident_agency_contract)),
        "resident_adult": deepcopy(dict(resident_adult_contract)),
        "resident_learning": deepcopy(dict(resident_learning_contract)),
    }
    values = overlay["values"]
    base_packs = {
        "body_pack": _find_pack(
            contracts["resident_body"]["parameter_registry"]["packs"],
            values["body_pack"]["base_pack_ref"],
            label="resident parent body base",
        ),
        "ecology_pack": _find_pack(
            contracts["resident_ecology"]["parameter_registry"]["packs"],
            values["ecology_pack"]["base_pack_ref"],
            label="resident parent ecology base",
        ),
        "agency_pack": _find_pack(
            contracts["resident_agency"]["parameter_registry"]["packs"],
            values["agency_pack"]["base_pack_ref"],
            label="resident parent agency base",
        ),
        "adult_rule_pack": _find_pack(
            contracts["resident_adult"]["parameter_registries"][
                PACK_KIND_RULE_SEEDS
            ]["packs"],
            values["adult_rule_pack"]["base_pack_ref"],
            label="resident parent adult-rule base",
        ),
        "learning_memory_pack": _find_pack(
            contracts["resident_learning"]["parameter_registries"][
                PACK_KIND_MEMORY_LIFECYCLE
            ]["packs"],
            values["learning_memory_pack"]["base_pack_ref"],
            label="resident parent learning-memory base",
        ),
    }
    for label, pack in base_packs.items():
        _require(
            pack["content_sha256"]
            == values[label]["base_content_sha256"],
            f"resident parent {label} base hash differs from its overlay",
        )
    effective_packs = _build_effective_pack_set(
        base_body_pack=base_packs["body_pack"],
        base_ecology_pack=base_packs["ecology_pack"],
        base_agency_pack=base_packs["agency_pack"],
        base_adult_rule_pack=base_packs["adult_rule_pack"],
        base_learning_memory_pack=base_packs["learning_memory_pack"],
    )
    for label, pack in effective_packs.items():
        commitment = values[label]
        _require(
            _pack_reference(label, pack) == commitment["effective_pack_ref"]
            and pack["content_sha256"]
            == commitment["effective_content_sha256"],
            f"resident parent {label} effective commitment drifted",
        )
    _append_exact_pack(
        contracts["resident_body"]["parameter_registry"]["packs"],
        effective_packs["body_pack"],
        values["body_pack"]["effective_pack_ref"],
        label="body",
    )
    contracts["resident_body"]["execution"]["pack_ref"] = deepcopy(
        values["body_pack"]["effective_pack_ref"]
    )
    _append_exact_pack(
        contracts["resident_ecology"]["parameter_registry"]["packs"],
        effective_packs["ecology_pack"],
        values["ecology_pack"]["effective_pack_ref"],
        label="ecology",
    )
    contracts["resident_ecology"]["execution"]["pack_ref"] = deepcopy(
        values["ecology_pack"]["effective_pack_ref"]
    )
    _append_exact_pack(
        contracts["resident_agency"]["parameter_registry"]["packs"],
        effective_packs["agency_pack"],
        values["agency_pack"]["effective_pack_ref"],
        label="agency",
    )
    _append_exact_pack(
        contracts["resident_adult"]["parameter_registries"][
            PACK_KIND_RULE_SEEDS
        ]["packs"],
        effective_packs["adult_rule_pack"],
        values["adult_rule_pack"]["effective_pack_ref"],
        label="adult-rule",
    )
    _append_exact_pack(
        contracts["resident_learning"]["parameter_registries"][
            PACK_KIND_MEMORY_LIFECYCLE
        ]["packs"],
        effective_packs["learning_memory_pack"],
        values["learning_memory_pack"]["effective_pack_ref"],
        label="learning-memory",
    )
    _require(
        contracts["resident_agency"]["execution"]["pack_ref"]
        == values["agency_pack"]["base_pack_ref"],
        "resident parent agency source execution must remain on its v7 base pack",
    )
    _require(
        contracts["resident_adult"]["execution"]["pack_refs"][
            PACK_KIND_RULE_SEEDS
        ]
        == values["adult_rule_pack"]["base_pack_ref"],
        "resident parent adult source execution must remain on its v8 base pack",
    )
    _require(
        contracts["resident_learning"]["execution"]["pack_refs"][
            PACK_KIND_MEMORY_LIFECYCLE
        ]
        == values["learning_memory_pack"]["base_pack_ref"],
        "resident parent learning source execution must remain on its v9 base pack",
    )
    return contracts


def validate_resident_parent_calibration_bindings(
    contract: Mapping[str, Any],
    *,
    resident_body_contract: Mapping[str, Any],
    resident_ecology_contract: Mapping[str, Any],
    resident_agency_contract: Mapping[str, Any],
    resident_adult_contract: Mapping[str, Any],
    resident_learning_contract: Mapping[str, Any],
    require_materialized: bool,
) -> None:
    expected = materialize_resident_parent_calibration_contracts(
        resident_parent_contract=contract,
        resident_body_contract=resident_body_contract,
        resident_ecology_contract=resident_ecology_contract,
        resident_agency_contract=resident_agency_contract,
        resident_adult_contract=resident_adult_contract,
        resident_learning_contract=resident_learning_contract,
    )
    if require_materialized:
        actual = {
            "resident_body": dict(resident_body_contract),
            "resident_ecology": dict(resident_ecology_contract),
            "resident_agency": dict(resident_agency_contract),
            "resident_adult": dict(resident_adult_contract),
            "resident_learning": dict(resident_learning_contract),
        }
        _require(
            actual == expected,
            "resident parent calibration packs are not exactly materialized",
        )


def _resolve_effective_pack(
    contract: Mapping[str, Any],
    source_contract: Mapping[str, Any],
    *,
    label: str,
) -> dict[str, Any]:
    overlay = contract.get("calibration_overlay")
    if overlay is None:
        if label == "agency_pack":
            return resolve_resident_agency_pack(source_contract)
        if label == "adult_rule_pack":
            return resolve_resident_adult_packs(source_contract)[
                PACK_KIND_RULE_SEEDS
            ]
        return resolve_resident_learning_packs(source_contract)[
            PACK_KIND_MEMORY_LIFECYCLE
        ]
    validate_resident_parent_calibration_overlay(overlay)
    commitment = overlay["values"][label]
    if label == "agency_pack":
        packs = source_contract["parameter_registry"]["packs"]
    elif label == "adult_rule_pack":
        packs = source_contract["parameter_registries"][PACK_KIND_RULE_SEEDS][
            "packs"
        ]
    else:
        packs = source_contract["parameter_registries"][
            PACK_KIND_MEMORY_LIFECYCLE
        ]["packs"]
    pack = _find_pack(
        packs,
        commitment["effective_pack_ref"],
        label=f"resident parent effective {label}",
    )
    _require(
        pack["content_sha256"] == commitment["effective_content_sha256"],
        f"resident parent effective {label} hash differs from its overlay",
    )
    return pack


def resolve_resident_parent_effective_agency_pack(
    contract: Mapping[str, Any], resident_agency_contract: Mapping[str, Any]
) -> dict[str, Any]:
    return _resolve_effective_pack(
        contract, resident_agency_contract, label="agency_pack"
    )


def resolve_resident_parent_effective_adult_rule_pack(
    contract: Mapping[str, Any], resident_adult_contract: Mapping[str, Any]
) -> dict[str, Any]:
    return _resolve_effective_pack(
        contract, resident_adult_contract, label="adult_rule_pack"
    )


def resolve_resident_parent_effective_learning_memory_pack(
    contract: Mapping[str, Any], resident_learning_contract: Mapping[str, Any]
) -> dict[str, Any]:
    return _resolve_effective_pack(
        contract,
        resident_learning_contract,
        label="learning_memory_pack",
    )


def resident_parent_calibration_values(
    contract: Mapping[str, Any],
) -> dict[str, Any] | None:
    """Return detached runtime-only values; absence means no calibration override."""

    overlay = contract.get("calibration_overlay")
    if overlay is None:
        return None
    validate_resident_parent_calibration_overlay(overlay)
    return {
        "location_affordance_overrides": deepcopy(
            overlay["values"]["location_affordance_overrides"]
        ),
        "relation_memory_decay_interval_ticks": overlay["values"][
            "relation_memory_decay_interval_ticks"
        ],
    }


def materialize_resident_parent_initial_fixture(
    contract: Mapping[str, Any], civilization: Mapping[str, Any]
) -> dict[str, Any]:
    """Apply content-addressed v13-only initial-space overrides."""

    materialized = deepcopy(dict(civilization))
    overlay = contract.get("calibration_overlay")
    if overlay is None:
        return materialized
    validate_resident_parent_calibration_overlay(overlay)
    actor_spaces = materialized.get("actor_spaces")
    _require(
        isinstance(actor_spaces, dict),
        "resident parent initial actor spaces are unavailable",
    )
    for actor_id, space_id in overlay["values"][
        "initial_actor_space_overrides"
    ].items():
        if space_id is None:
            actor_spaces.pop(actor_id, None)
        else:
            actor_spaces[actor_id] = space_id
    return materialized


def validate_resident_parent_initial_fixture_binding(
    contract: Mapping[str, Any], civilization: Mapping[str, Any]
) -> None:
    overlay = contract.get("calibration_overlay")
    if overlay is None:
        return
    validate_resident_parent_calibration_overlay(overlay)
    actor_spaces = civilization.get("actor_spaces")
    _require(
        isinstance(actor_spaces, Mapping),
        "resident parent initial actor spaces are unavailable",
    )
    for actor_id, space_id in overlay["values"][
        "initial_actor_space_overrides"
    ].items():
        _require(
            actor_spaces.get(actor_id) == space_id
            and (space_id is not None or actor_id not in actor_spaces),
            f"resident parent initial actor-space binding drifted: {actor_id}",
        )


def build_resident_parent_contract(
    *,
    config_seed: int,
    resident_threat_contract: Mapping[str, Any],
    resident_coordination_contract: Mapping[str, Any],
    calibration_overlay: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the content-addressed config-v13 integration boundary."""

    validate_resident_threat_contract(
        resident_threat_contract, config_seed=config_seed
    )
    validate_resident_coordination_contract(
        resident_coordination_contract, config_seed=config_seed
    )
    contract = {
        "schema_version": RESIDENT_PARENT_INTEGRATION_SCHEMA_VERSION,
        "implementation_status": RESIDENT_PARENT_IMPLEMENTATION_STATUS,
        "config_schema_version": RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        "state_schema_version": RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION,
        "event_schema_version": RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
        "projection_schema_version": RESIDENT_PARENT_PROJECTION_SCHEMA_VERSION,
        "source_contracts": {
            "M7A": {
                "packet_id": "M7A",
                "config_schema_version": RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
                "event_schema_version": RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
                "contract_sha256": sha256_json(resident_threat_contract),
            },
            "M7B": {
                "packet_id": "M7B",
                "config_schema_version": RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
                "event_schema_version": RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
                "contract_sha256": sha256_json(resident_coordination_contract),
            },
        },
        "calibration_overlay": (
            None
            if calibration_overlay is None
            else deepcopy(dict(calibration_overlay))
        ),
        "m7a_to_m7b_adapter": {
            "schema_version": RESIDENT_M7A_TO_M7B_ADAPTER_SCHEMA_VERSION,
            "source_event_schema_version": RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
            "target_event_schema_version": RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
            "allowed_source_event_kinds": sorted(M7A_TO_M7B_ALLOWED_EVENT_KINDS),
            "visibility_policy": "public-and-observer-or-party-bound",
            "private_state_policy": "no-cross-owner-private-heads",
            "authorization_effect": "none",
        },
        "authorizations": {
            "group_actor": False,
            "leadership_state": False,
            "legitimacy_score": False,
            "supernatural_world_fact": False,
            "war_state": False,
            "production_deployment": False,
        },
    }
    validate_resident_parent_contract(
        contract,
        config_seed=config_seed,
        resident_threat_contract=resident_threat_contract,
        resident_coordination_contract=resident_coordination_contract,
    )
    return contract


def validate_resident_parent_contract(
    contract: Mapping[str, Any],
    *,
    config_seed: int,
    resident_threat_contract: Mapping[str, Any],
    resident_coordination_contract: Mapping[str, Any],
    resident_body_contract: Mapping[str, Any] | None = None,
    resident_ecology_contract: Mapping[str, Any] | None = None,
    resident_agency_contract: Mapping[str, Any] | None = None,
    resident_adult_contract: Mapping[str, Any] | None = None,
    resident_learning_contract: Mapping[str, Any] | None = None,
    require_materialized_calibration: bool = False,
) -> None:
    """Validate exact lineage, content hashes, and non-authority boundaries."""

    _require(
        isinstance(contract, Mapping) and set(contract) == _CONTRACT_FIELDS,
        "resident parent contract fields are invalid",
    )
    _require(
        contract["schema_version"] == RESIDENT_PARENT_INTEGRATION_SCHEMA_VERSION
        and contract["implementation_status"]
        == RESIDENT_PARENT_IMPLEMENTATION_STATUS
        and contract["config_schema_version"]
        == RESIDENT_PARENT_CONFIG_SCHEMA_VERSION
        and contract["state_schema_version"]
        == RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION
        and contract["event_schema_version"]
        == RESIDENT_PARENT_EVENT_SCHEMA_VERSION
        and contract["projection_schema_version"]
        == RESIDENT_PARENT_PROJECTION_SCHEMA_VERSION,
        "resident parent version lineage is invalid",
    )
    validate_resident_threat_contract(
        resident_threat_contract, config_seed=config_seed
    )
    validate_resident_coordination_contract(
        resident_coordination_contract, config_seed=config_seed
    )
    sources = contract["source_contracts"]
    _require(
        isinstance(sources, Mapping) and set(sources) == {"M7A", "M7B"},
        "resident parent source contracts are invalid",
    )
    expected_sources = {
        "M7A": {
            "packet_id": "M7A",
            "config_schema_version": RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
            "event_schema_version": RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
            "contract_sha256": sha256_json(resident_threat_contract),
        },
        "M7B": {
            "packet_id": "M7B",
            "config_schema_version": RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
            "event_schema_version": RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
            "contract_sha256": sha256_json(resident_coordination_contract),
        },
    }
    for packet_id, expected in expected_sources.items():
        source = sources[packet_id]
        _require(
            isinstance(source, Mapping)
            and set(source) == _SOURCE_FIELDS
            and dict(source) == expected,
            f"resident parent {packet_id} source commitment is invalid",
        )
    source_modes = {
        resident_threat_contract["execution"]["mode"],
        resident_coordination_contract["execution"]["mode"],
    }
    _require(
        len(source_modes) == 1,
        "resident parent source execution modes differ",
    )
    calibration_overlay = contract["calibration_overlay"]
    if next(iter(source_modes)) == CALIBRATION_MODE:
        _require(
            isinstance(calibration_overlay, Mapping),
            "resident parent calibration execution requires its overlay",
        )
        validate_resident_parent_calibration_overlay(calibration_overlay)
        upstream_contracts = (
            resident_body_contract,
            resident_ecology_contract,
            resident_agency_contract,
            resident_adult_contract,
            resident_learning_contract,
        )
        _require(
            all(item is None for item in upstream_contracts)
            or all(isinstance(item, Mapping) for item in upstream_contracts),
            "resident parent calibration binding inputs must be all present or all absent",
        )
        if all(isinstance(item, Mapping) for item in upstream_contracts):
            validate_resident_parent_calibration_bindings(
                contract,
                resident_body_contract=resident_body_contract,
                resident_ecology_contract=resident_ecology_contract,
                resident_agency_contract=resident_agency_contract,
                resident_adult_contract=resident_adult_contract,
                resident_learning_contract=resident_learning_contract,
                require_materialized=require_materialized_calibration,
            )
        else:
            _require(
                not require_materialized_calibration,
                "resident parent materialized validation requires upstream contracts",
            )
    else:
        _require(
            calibration_overlay is None,
            "resident parent non-calibration execution cannot use calibration overlay",
        )
        _require(
            not require_materialized_calibration,
            "resident parent holdout cannot require calibration materialization",
        )
    adapter = contract["m7a_to_m7b_adapter"]
    _require(
        isinstance(adapter, Mapping)
        and set(adapter) == _ADAPTER_FIELDS
        and adapter["schema_version"]
        == RESIDENT_M7A_TO_M7B_ADAPTER_SCHEMA_VERSION
        and adapter["source_event_schema_version"]
        == RESIDENT_PARENT_EVENT_SCHEMA_VERSION
        and adapter["target_event_schema_version"]
        == RESIDENT_PARENT_EVENT_SCHEMA_VERSION
        and adapter["allowed_source_event_kinds"]
        == sorted(M7A_TO_M7B_ALLOWED_EVENT_KINDS)
        and adapter["visibility_policy"]
        == "public-and-observer-or-party-bound"
        and adapter["private_state_policy"]
        == "no-cross-owner-private-heads"
        and adapter["authorization_effect"] == "none",
        "resident parent M7A-to-M7B adapter is invalid",
    )
    authorizations = contract["authorizations"]
    _require(
        isinstance(authorizations, Mapping)
        and set(authorizations) == _AUTHORIZATION_FIELDS
        and all(value is False for value in authorizations.values()),
        "resident parent cannot authorize excluded macro or production state",
    )


def adapt_m7a_event_for_coordination(
    event: Mapping[str, Any], *, observer_actor_id: str
) -> dict[str, Any]:
    """Return a read-only M7A evidence reference or fail closed.

    The adapter never copies a private interpretation, fear edge, label, or
    certificate.  Its output is evidence metadata for a same-owner M7B
    interpretation event; it has no state-transition authority.
    """

    _require(isinstance(event, Mapping), "M7A adapter source must be an event")
    _require(
        event.get("schema_version") in RESIDENT_PARENT_RUNTIME_EVENT_SCHEMA_VERSIONS,
        "M7A adapter requires the parent event-v11 or additive event-v12 lineage",
    )
    _require(
        event.get("kind") in M7A_TO_M7B_ALLOWED_EVENT_KINDS
        and event.get("scope") == "world"
        and event.get("owner_actor_id") is None,
        "M7A adapter accepts only public settled threat consequences",
    )
    payload = event.get("payload")
    _require(isinstance(payload, Mapping), "M7A adapter payload is invalid")
    visibility_basis: str
    if event["kind"] == THREAT_CONTACT_RESOLVED:
        observers = payload.get("observer_actor_ids")
        _require(
            isinstance(observers, list)
            and observer_actor_id in observers,
            "M7A contact evidence is not visible to this resident",
        )
        visibility_basis = "contact-observer"
    else:
        parties = {payload.get("issuer_actor_id"), payload.get("target_actor_id")}
        _require(
            observer_actor_id in parties,
            "M7A response evidence is not party-visible to this resident",
        )
        visibility_basis = "settled-response-party"
    return {
        "schema_version": RESIDENT_M7A_TO_M7B_ADAPTER_SCHEMA_VERSION,
        "source_event_id": event["event_id"],
        "source_event_kind": event["kind"],
        "source_event_schema_version": event["schema_version"],
        "observer_actor_id": observer_actor_id,
        "visibility_basis": visibility_basis,
        "source_commitment_sha256": sha256_json(event),
        "authorization_effect": "none",
    }


def validate_m7a_coordination_adapter_record(
    value: Mapping[str, Any], *, source_event: Mapping[str, Any], observer_actor_id: str
) -> None:
    """Validate that a stored adapter receipt exactly matches its source."""

    expected = adapt_m7a_event_for_coordination(
        source_event, observer_actor_id=observer_actor_id
    )
    _require(
        isinstance(value, Mapping) and dict(value) == expected,
        "M7A-to-M7B adapter record differs from its source event",
    )


def parent_contract_commitment(contract: Mapping[str, Any]) -> dict[str, Any]:
    """Return the small state-safe content reference for a validated contract."""

    return {
        "schema_version": RESIDENT_PARENT_INTEGRATION_SCHEMA_VERSION,
        "contract_sha256": sha256_json(contract),
        "calibration_overlay": deepcopy(contract["calibration_overlay"]),
        "m7a_to_m7b_adapter": deepcopy(contract["m7a_to_m7b_adapter"]),
        "authorizations": deepcopy(contract["authorizations"]),
    }


__all__ = [
    "M7A_TO_M7B_ALLOWED_EVENT_KINDS",
    "RESIDENT_M7A_TO_M7B_ADAPTER_SCHEMA_VERSION",
    "RESIDENT_PARENT_CONFIG_SCHEMA_VERSION",
    "RESIDENT_PARENT_CALIBRATION_OVERLAY_SCHEMA_VERSION",
    "RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION",
    "RESIDENT_PARENT_EVENT_SCHEMA_VERSION",
    "RESIDENT_PARENT_RUNTIME_EVENT_SCHEMA_VERSIONS",
    "RESIDENT_PARENT_IMPLEMENTATION_STATUS",
    "RESIDENT_PARENT_INTEGRATION_SCHEMA_VERSION",
    "RESIDENT_PARENT_PROJECTION_SCHEMA_VERSION",
    "adapt_m7a_event_for_coordination",
    "build_resident_parent_calibration_overlay",
    "build_resident_parent_contract",
    "materialize_resident_parent_calibration_contracts",
    "materialize_resident_parent_initial_fixture",
    "parent_contract_commitment",
    "resident_parent_calibration_values",
    "resolve_resident_parent_effective_adult_rule_pack",
    "resolve_resident_parent_effective_agency_pack",
    "resolve_resident_parent_effective_learning_memory_pack",
    "validate_resident_parent_calibration_overlay",
    "validate_resident_parent_calibration_bindings",
    "validate_resident_parent_initial_fixture_binding",
    "validate_m7a_coordination_adapter_record",
    "validate_resident_parent_contract",
]
