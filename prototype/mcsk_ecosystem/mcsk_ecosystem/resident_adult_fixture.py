"""Preregistered calibration/holdout fixtures for Packet 4B adults."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from .engine import EcosystemEngine
from .model import migrate_resident_agency_config_to_resident_adult_v8
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_adult import (
    EVIDENCE_REVISION_EXPLORATION_OPENNESS,
    GOAL_PERSISTENCE_SWITCH_COST,
    HARM_AVERSION_ESCALATION_THRESHOLD,
    NAMED_OTHER_COMMITMENT_COST_BEARING,
    PACK_KIND_INTEGRATION,
    PACK_KIND_PERSONALITY,
    PACK_KIND_RULE_SEEDS,
    RECIPROCITY_COOPERATION_SENSITIVITY,
    RESIDENT_ADULT_EXECUTION_SCHEMA_VERSION,
    RESIDENT_ADULT_PERSONALITY_SCHEMA_VERSION,
    RESIDENT_ADULT_RULE_SCHEMA_VERSION,
    RISK_UNCERTAINTY_TOLERANCE,
    RULE_SOURCE_TYPES,
    build_resident_adult_contract,
    build_resident_adult_parameter_pack,
    pack_ref,
)
from .resident_agency import (
    pack_ref as agency_pack_ref,
    resolve_resident_agency_pack,
)
from .resident_agency_fixture import create_resident_agency_fixture
from .resident_body import (
    CALIBRATION_MODE,
    HOLDOUT_MODE,
    require_holdout_fixture_authorization,
)


CALIBRATION_FIXTURE_ID = "mcsk-resident-adult-calibration-v1"
HOLDOUT_FIXTURE_ID = "mcsk-resident-adult-holdout-v1"
CALIBRATION_SEED = 2026080503
HOLDOUT_SEED = 2026080593
OBSERVATION_WINDOW_TICKS = 12
STOP_RULE = "stop-after-m4b-adult-priors-rules-newborn-and-replay"


@dataclass(frozen=True)
class ResidentAdultFixture:
    fixture_id: str
    mode: str
    engine: EcosystemEngine


_EXPLICIT_PERSONALITY_MATRIX = {
    "p002": (30, 60, 40, 70, 80, 35),
    "p003": (70, 40, 65, 30, 45, 75),
    "p004": (45, 55, 35, 80, 65, 40),
    "p005": (55, 70, 80, 75, 50, 60),
    "p006": (80, 30, 25, 40, 35, 85),
    "p007": (35, 80, 70, 60, 75, 50),
}


def _preregistration(*, mode: str, fixture_id: str, seed: int) -> dict[str, Any]:
    return {
        "mode": mode,
        "fixture_set_id": fixture_id,
        "seeds": [seed],
        "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
        "tolerance_u64": 0,
        "stop_rule": STOP_RULE,
    }


def _personality_values() -> dict[str, Any]:
    responsibilities = (
        RISK_UNCERTAINTY_TOLERANCE,
        RECIPROCITY_COOPERATION_SENSITIVITY,
        NAMED_OTHER_COMMITMENT_COST_BEARING,
        HARM_AVERSION_ESCALATION_THRESHOLD,
        GOAL_PERSISTENCE_SWITCH_COST,
        EVIDENCE_REVISION_EXPLORATION_OPENNESS,
    )
    return {
        "schema_version": RESIDENT_ADULT_PERSONALITY_SCHEMA_VERSION,
        "scale_min_u64": 0,
        "scale_max_u64": 100,
        "neutral_u64": 50,
        "update_policy": "frozen_for_m4b_no_runtime_update",
        "assignment_policy": "explicit-fixture-matrix-not-id-derived",
        "priors_by_actor": {
            actor_id: dict(zip(responsibilities, values, strict=True))
            for actor_id, values in _EXPLICIT_PERSONALITY_MATRIX.items()
        },
    }


def _rule_from_knowledge(
    *,
    actor_id: str,
    source_type: str,
    source_index: int,
    knowledge: dict[str, Any],
    confidence_u64: int,
    comparison_template: dict[str, Any],
) -> dict[str, Any]:
    spec = deepcopy(knowledge["physical_spec"])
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
    expected, failure = expected_by_operation[operation]
    location_ids = (
        [spec["from_location_id"]] if operation == "move" else []
    )
    lineage_prefix = (
        "prewindow-personal-record"
        if source_type == "prewindow_personal_experience"
        else "registered-adult-source"
    )
    return {
        "schema_version": RESIDENT_ADULT_RULE_SCHEMA_VERSION,
        "rule_id": f"adult-rule:{actor_id}:{source_type}:{source_index}",
        "source": {
            "type": source_type,
            "ref": source_ref,
            "lineage": [f"{lineage_prefix}:{source_ref}"],
        },
        "confidence_u64": confidence_u64,
        "applicability": {
            "domains": deepcopy(knowledge["supports_domains"]),
            "location_ids": location_ids,
            "actor_stages": ["capable"],
            "preconditions": ["owner-private-source-is-callable"],
        },
        "goal_contributions": {
            "domains": deepcopy(knowledge["supports_domains"]),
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


def _agency_pack_for_mode(
    v7_config: dict[str, Any], *, mode: str
) -> dict[str, Any]:
    matches = [
        pack
        for pack in v7_config["resident_agency"]["parameter_registry"]["packs"]
        if pack["preregistration"]["mode"] == mode
    ]
    if len(matches) != 1:
        raise ValueError("resident agency upstream pack must resolve exactly once")
    return deepcopy(matches[0])


def _rule_values(
    v7_config: dict[str, Any], *, upstream_mode: str | None = None
) -> dict[str, Any]:
    agency_pack = (
        resolve_resident_agency_pack(v7_config["resident_agency"])
        if upstream_mode is None
        else _agency_pack_for_mode(v7_config, mode=upstream_mode)
    )
    agency_values = agency_pack["values"]
    rules_by_actor: dict[str, list[dict[str, Any]]] = {}
    for actor_id in sorted(_EXPLICIT_PERSONALITY_MATRIX):
        knowledge_items = deepcopy(
            agency_values["knowledge_seeds_by_actor"][actor_id]
        )
        if not knowledge_items:
            knowledge_items = [
                {
                    "knowledge_id": "minimum-consume-owned-food",
                    "source_ref": f"M4B-minimum-life-knowledge:{actor_id}",
                    "certainty_u64": 100,
                    "supports_domains": ["nutrition"],
                    "physical_spec": {
                        "operation": "consume_resource",
                        "resource": "food",
                        "source_account_id": f"acct:{actor_id}",
                        "destination_account_id": "sink:consumed",
                        "amount": 1,
                        "target_actor_id": actor_id,
                        "operation_domain": "food_consumption",
                    },
                }
            ]
        rules: list[dict[str, Any]] = []
        for source_index, source_type in enumerate(RULE_SOURCE_TYPES):
            knowledge = knowledge_items[source_index % len(knowledge_items)]
            spec = knowledge["physical_spec"]
            template_key = spec.get("operation_domain") or spec["operation"]
            rules.append(
                _rule_from_knowledge(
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
    return {
        "schema_version": RESIDENT_ADULT_RULE_SCHEMA_VERSION,
        "confidence_scale_u64": 100,
        "minimum_callable_confidence_u64": 60,
        "source_types": list(RULE_SOURCE_TYPES),
        "forbidden_social_tokens": sorted(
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
        ),
        "rules_by_actor": rules_by_actor,
    }


def _calibration_rule_values(v7_config: dict[str, Any]) -> dict[str, Any]:
    """Add registered cold-shelter routes to the calibration rule pack only."""

    values = _rule_values(v7_config)
    agency_values = resolve_resident_agency_pack(v7_config["resident_agency"])[
        "values"
    ]
    thermal_edges = {
        "p002": (
            ("field", "route:river"),
            ("route:river", "outpost"),
        ),
        "p003": (
            ("river", "route:river"),
            ("route:river", "outpost"),
        ),
    }
    for actor_id, edges in thermal_edges.items():
        for offset, (from_location_id, to_location_id) in enumerate(edges, start=4):
            knowledge = {
                "knowledge_id": (
                    f"path-{from_location_id}-to-{to_location_id}".replace(":", "-")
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
            values["rules_by_actor"][actor_id].append(
                _rule_from_knowledge(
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
    warm_locations = {
        "p002": ["outpost"],
        "p003": ["route:river", "outpost"],
        "p004": ["settlement"],
        "p006": ["settlement"],
    }
    for actor_id, location_ids in warm_locations.items():
        warm_rules = [
            rule
            for rule in values["rules_by_actor"][actor_id]
            if rule["plan_fragment"]["physical_spec"].get("operation_domain")
            == "body_warming"
            and rule["confidence_u64"] > 0
        ]
        if len(warm_rules) != 1:
            raise ValueError(
                f"calibration actor {actor_id} must have one callable warm rule"
            )
        warm_rules[0]["applicability"]["location_ids"] = location_ids
    for actor_id, rules in values["rules_by_actor"].items():
        has_food_rule = any(
            rule["confidence_u64"] > 0
            and rule["plan_fragment"]["physical_spec"].get("operation")
            == "consume_resource"
            and rule["plan_fragment"]["physical_spec"].get("resource") == "food"
            for rule in rules
        )
        if has_food_rule:
            continue
        food_knowledge = [
            item
            for item in agency_values["knowledge_seeds_by_actor"][actor_id]
            if item["physical_spec"].get("operation") == "consume_resource"
            and item["physical_spec"].get("resource") == "food"
        ]
        if len(food_knowledge) != 1:
            raise ValueError(
                f"calibration actor {actor_id} must have one food affordance seed"
            )
        rules.append(
            _rule_from_knowledge(
                actor_id=actor_id,
                source_type="ordinary_life_knowledge",
                source_index=8,
                knowledge=food_knowledge[0],
                confidence_u64=100,
                comparison_template=agency_values[
                    "comparison_evidence_by_operation"
                ]["food_consumption"],
            )
        )
    for actor_id, rules in values["rules_by_actor"].items():
        has_water_rule = any(
            rule["confidence_u64"] > 0
            and rule["plan_fragment"]["physical_spec"].get("operation")
            == "consume_resource"
            and rule["plan_fragment"]["physical_spec"].get("resource") == "water"
            for rule in rules
        )
        if has_water_rule:
            continue
        water_knowledge = [
            item
            for item in agency_values["knowledge_seeds_by_actor"][actor_id]
            if item["physical_spec"].get("operation") == "consume_resource"
            and item["physical_spec"].get("resource") == "water"
        ]
        if len(water_knowledge) != 1:
            raise ValueError(
                f"calibration actor {actor_id} must have one water affordance seed"
            )
        rules.append(
            _rule_from_knowledge(
                actor_id=actor_id,
                source_type="ordinary_life_knowledge",
                source_index=9,
                knowledge=water_knowledge[0],
                confidence_u64=100,
                comparison_template=agency_values[
                    "comparison_evidence_by_operation"
                ]["water_consumption"],
            )
        )
    source_locations = {
        "settlement-water": "settlement",
        "outpost-water": "outpost",
        "settlement-food": "settlement",
        "outpost-food": "outpost",
    }
    for actor_id, rules in values["rules_by_actor"].items():
        supply_knowledge = [
            item
            for item in agency_values["knowledge_seeds_by_actor"][actor_id]
            if item["knowledge_id"].startswith("gather-finite-")
        ]
        if len(supply_knowledge) != 4:
            raise ValueError(
                f"calibration actor {actor_id} has wrong finite supply seed count"
            )
        for offset, knowledge in enumerate(supply_knowledge, start=10):
            rule = _rule_from_knowledge(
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
            rules.append(rule)
    for actor_id, rules in values["rules_by_actor"].items():
        has_basic_care_rule = any(
            rule["confidence_u64"] > 0
            and rule["plan_fragment"]["physical_spec"].get("operation")
            == "consume_resource"
            and rule["plan_fragment"]["physical_spec"].get("resource")
            == "basic_care"
            for rule in rules
        )
        if has_basic_care_rule:
            continue
        care_knowledge = [
            item
            for item in agency_values["knowledge_seeds_by_actor"][actor_id]
            if item["physical_spec"].get("operation") == "consume_resource"
            and item["physical_spec"].get("resource") == "basic_care"
        ]
        if len(care_knowledge) != 1:
            raise ValueError(
                f"calibration actor {actor_id} must have one basic care seed"
            )
        rules.append(
            _rule_from_knowledge(
                actor_id=actor_id,
                source_type="ordinary_life_knowledge",
                source_index=16,
                knowledge=care_knowledge[0],
                confidence_u64=100,
                comparison_template=agency_values[
                    "comparison_evidence_by_operation"
                ]["body_basic_care"],
            )
        )
    return values


def _integration_values(
    v7_config: dict[str, Any], *, upstream_mode: str | None = None
) -> dict[str, Any]:
    agency_pack = (
        resolve_resident_agency_pack(v7_config["resident_agency"])
        if upstream_mode is None
        else _agency_pack_for_mode(v7_config, mode=upstream_mode)
    )
    return {
        "upstream_agency_pack_ref": agency_pack_ref(agency_pack),
        "adult_stage": "capable",
        "rule_projection_semantics": "active-applicable-owner-rule-to-m4a-knowledge-only",
        "legacy_profile_migration": "disabled-explicit-adapter-required",
        "legacy_practice_migration": "disabled-explicit-adapter-required",
        "choice_seed_policy": "forbidden-not-personality",
        "newborn_policy": "empty-age-appropriate-container-no-adult-seeds",
    }


def create_resident_adult_fixture(
    *, mode: str = CALIBRATION_MODE, authorize_holdout: bool = False
) -> ResidentAdultFixture:
    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident adult fixture mode is unknown")
    require_holdout_fixture_authorization(
        mode=mode, authorize_holdout=authorize_holdout
    )
    upstream = create_resident_agency_fixture(
        mode=mode,
        authorize_holdout=(mode == HOLDOUT_MODE and authorize_holdout),
    )
    pack_specs = (
        (
            "calibration",
            PARAMETER_STATUS_CALIBRATION_ONLY,
            CALIBRATION_MODE,
            CALIBRATION_FIXTURE_ID,
            CALIBRATION_SEED,
        ),
        (
            "holdout-proposal",
            PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
            HOLDOUT_MODE,
            HOLDOUT_FIXTURE_ID,
            HOLDOUT_SEED,
        ),
    )
    registries: dict[str, list[dict[str, Any]]] = {
        pack_kind: []
        for pack_kind in (
            PACK_KIND_INTEGRATION,
            PACK_KIND_PERSONALITY,
            PACK_KIND_RULE_SEEDS,
        )
    }
    for suffix, status, pack_mode, fixture_id, seed in pack_specs:
        v7_config = upstream.engine.config
        values_by_kind = {
            PACK_KIND_INTEGRATION: _integration_values(
                v7_config, upstream_mode=pack_mode
            ),
            PACK_KIND_PERSONALITY: _personality_values(),
            PACK_KIND_RULE_SEEDS: _rule_values(
                v7_config, upstream_mode=pack_mode
            ),
        }
        for pack_kind, values in values_by_kind.items():
            registries[pack_kind].append(
                build_resident_adult_parameter_pack(
                    pack_kind=pack_kind,
                    pack_id=f"m4b-{pack_kind}-{suffix}",
                    pack_version="v1",
                    owner="Echo Reforged M4B reference",
                    status=status,
                    source="REQ-20260804 Packet 4B preregistration",
                    preregistration=_preregistration(
                        mode=pack_mode, fixture_id=fixture_id, seed=seed
                    ),
                    values=values,
                )
            )

    selected_index = 0 if mode == CALIBRATION_MODE else 1
    selected_fixture = (
        CALIBRATION_FIXTURE_ID if mode == CALIBRATION_MODE else HOLDOUT_FIXTURE_ID
    )
    selected_seed = CALIBRATION_SEED if mode == CALIBRATION_MODE else HOLDOUT_SEED
    selected_packs = {
        pack_kind: packs[selected_index] for pack_kind, packs in registries.items()
    }
    execution = {
        "schema_version": RESIDENT_ADULT_EXECUTION_SCHEMA_VERSION,
        "mode": mode,
        "fixture_set_id": selected_fixture,
        "seed": selected_seed,
        "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
        "tolerance_u64": 0,
        "stop_rule": STOP_RULE,
        "pack_refs": {
            pack_kind: pack_ref(pack)
            for pack_kind, pack in selected_packs.items()
        },
    }
    actor_stages = {
        actor_id: actor["stage"]
        for actor_id, actor in upstream.engine.state["actors"].items()
    }
    contract = build_resident_adult_contract(
        registries=registries,
        execution=execution,
        actor_stages=actor_stages,
        config_seed=selected_seed,
    )
    config = migrate_resident_agency_config_to_resident_adult_v8(
        upstream.engine.config,
        resident_adult_contract=contract,
    )
    return ResidentAdultFixture(
        fixture_id=selected_fixture,
        mode=mode,
        engine=EcosystemEngine.create(config),
    )


__all__ = [
    "CALIBRATION_FIXTURE_ID",
    "CALIBRATION_SEED",
    "HOLDOUT_FIXTURE_ID",
    "HOLDOUT_SEED",
    "OBSERVATION_WINDOW_TICKS",
    "ResidentAdultFixture",
    "create_resident_adult_fixture",
]
