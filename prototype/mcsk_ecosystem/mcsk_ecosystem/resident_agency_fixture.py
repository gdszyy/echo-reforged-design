"""Preregistered calibration/holdout fixtures for Packet 4A agency."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from .canonical import sha256_json
from .engine import EcosystemEngine
from .model import migrate_world_step_config_to_resident_agency_v7
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_agency import (
    RESIDENT_AGENCY_CHOICE_INPUT_POLICY_SCHEMA_VERSION,
    RESIDENT_AGENCY_EXECUTION_SCHEMA_VERSION,
    build_resident_agency_contract,
    build_resident_agency_parameter_pack,
    pack_ref as agency_pack_ref,
)
from .resident_body import (
    CALIBRATION_MODE,
    HOLDOUT_MODE,
    RESIDENT_BODY_EXECUTION_SCHEMA_VERSION,
    build_resident_body_contract,
    build_resident_body_parameter_pack,
    pack_ref as body_pack_ref,
    require_holdout_fixture_authorization,
)
from .resident_ecology import (
    RESIDENT_ECOLOGY_EXECUTION_SCHEMA_VERSION,
    build_resident_ecology_contract,
    build_resident_ecology_parameter_pack,
    pack_ref as ecology_pack_ref,
)
from .resident_ecology_fixture import (
    ResidentEcologyScriptDriver,
    _body_values_for_m3b,
    _ecology_values,
    _source_config,
)


CALIBRATION_FIXTURE_ID = "mcsk-resident-agency-calibration-v1"
HOLDOUT_FIXTURE_ID = "mcsk-resident-agency-holdout-v1"
CALIBRATION_SEED = 2026080502
HOLDOUT_SEED = 2026080592
OBSERVATION_WINDOW_TICKS = 12
STOP_RULE = "stop-after-m4a-survival-counterfactuals-and-wait-distribution"
M4A_PLAYER_ACTOR_ID = "p003"
M4A_PLAYER_CHOICE_DRIVER_ID = "mcsk-m4a-player-candidate-choice-v1"
M4A_PLAYER_CHOICE_POLICY_DESCRIPTOR = {
    "schema_version": RESIDENT_AGENCY_CHOICE_INPUT_POLICY_SCHEMA_VERSION,
    "driver_id": M4A_PLAYER_CHOICE_DRIVER_ID,
    "player_actor_id": M4A_PLAYER_ACTOR_ID,
    "intent_kinds": ["move", "wait"],
    "selection_semantics": "reference-generated-startable-candidate-only",
    "candidate_creation_authority": False,
    "attempt_or_settlement_bypass_authority": False,
}
M4A_PLAYER_CHOICE_POLICY_SHA256 = sha256_json(
    M4A_PLAYER_CHOICE_POLICY_DESCRIPTOR
)


@dataclass(frozen=True)
class ResidentAgencyFixture:
    fixture_id: str
    mode: str
    engine: EcosystemEngine


def _preregistration(*, mode: str, fixture_id: str, seed: int) -> dict[str, Any]:
    return {
        "mode": mode,
        "fixture_set_id": fixture_id,
        "seeds": [seed],
        "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
        "tolerance_u64": 0,
        "stop_rule": STOP_RULE,
    }


def _source(*, seed: int) -> dict[str, Any]:
    fixture_only_driver = ResidentEcologyScriptDriver({})
    source = _source_config(seed=seed, driver=fixture_only_driver)
    source["game_read"]["scripted_intent_driver_id"] = None
    source["game_read"]["intent_script_sha256"] = None
    for item in source["civilization"]["objects"]:
        if item["object_id"] == "object:harvest-knife":
            item["location"] = {"kind": "at_location", "id": "field"}
    return source


def _body_values(source: dict[str, Any]) -> dict[str, Any]:
    values = _body_values_for_m3b(source)
    initial_changes = {
        "p000": {"nutrition_u64": 50},
        "p001": {"nutrition_u64": 50},
        "p002": {"nutrition_u64": 50},
        "p003": {"hydration_u64": 40},
        "p004": {"thermal_load_i64": -30},
        "p005": {"injury_u64": 30, "pain_u64": 10},
        "p006": {"thermal_load_i64": -30},
        "p007": {"nutrition_u64": 50},
    }
    for actor_id, changes in initial_changes.items():
        values["actor_profiles"][actor_id]["initial_channels"].update(changes)
    return values


def _calibration_body_values(source: dict[str, Any]) -> dict[str, Any]:
    """Apply bounded calibration-only body resources and capability penalties."""

    values = _body_values(source)
    for actor_id in ("p002", "p003"):
        values["actor_profiles"][actor_id]["initial_body_resources"][
            "thermal_support"
        ] = 2
    for actor_id in ("p004", "p006"):
        values["actor_profiles"][actor_id]["initial_body_resources"][
            "thermal_support"
        ] = 1
    if values["operation_deltas"]["warming_thermal_delta_per_unit_i64"] != 15:
        raise ValueError("unexpected shared thermal-support recovery delta")
    values["operation_deltas"]["warming_thermal_delta_per_unit_i64"] = 50
    if values["operation_deltas"]["care_injury_recovery_u64"] != 10:
        raise ValueError("unexpected shared care injury recovery")
    values["operation_deltas"]["care_injury_recovery_u64"] = 30
    pain_rule = next(
        rule
        for rule in values["penalty_rules"]
        if rule["channel"] == "pain_u64"
    )
    if pain_rule["action_penalty_u64"] != 15:
        raise ValueError("unexpected shared pain action penalty")
    pain_rule["action_penalty_u64"] = 10
    calibrated_labor_penalties = {
        "nutrition_u64": 5,
        "hydration_u64": 5,
        "sleep_debt_u64": 2,
        "fatigue_u64": 5,
        "pain_u64": 2,
        "injury_u64": 10,
    }
    for rule in values["penalty_rules"]:
        if rule["channel"] in calibrated_labor_penalties:
            rule["labor_penalty_u64"] = calibrated_labor_penalties[
                rule["channel"]
            ]
    return values


def _calibration_ecology_values() -> dict[str, Any]:
    """Add bounded shelter and local survival-source calibration values."""

    values = _ecology_values()
    for location_id in ("settlement", "outpost"):
        location = values["locations"][location_id]
        if location["insulation_u64"] not in {5, 8}:
            raise ValueError(f"unexpected shared shelter insulation: {location_id}")
        location["insulation_u64"] = values["modifier_scale_u64"]
    values["sources"].extend(
        [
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
    )
    return values


def _consume(actor_id: str, resource: str, operation_domain: str) -> dict[str, Any]:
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
    physical_spec: dict[str, Any],
) -> dict[str, Any]:
    return {
        "knowledge_id": knowledge_id,
        "source_ref": f"M4A-survival-affordance:{actor_id}:{knowledge_id}",
        "certainty_u64": 100,
        "supports_domains": supports_domains,
        "physical_spec": physical_spec,
    }


def _agency_values(source: dict[str, Any]) -> dict[str, Any]:
    actor_ids = [f"p{index:03d}" for index in range(source["actor_count"])]
    knowledge: dict[str, list[dict[str, Any]]] = {actor_id: [] for actor_id in actor_ids}
    knowledge["p000"] = [
        _knowledge_seed(
            actor_id="p000",
            knowledge_id="consume-owned-food",
            supports_domains=["nutrition"],
            physical_spec=_consume("p000", "food", "food_consumption"),
        )
    ]
    knowledge["p001"] = [
        _knowledge_seed(
            actor_id="p001",
            knowledge_id="consume-owned-food",
            supports_domains=["nutrition"],
            physical_spec=_consume("p001", "food", "food_consumption"),
        )
    ]
    knowledge["p002"] = [
        _knowledge_seed(
            actor_id="p002",
            knowledge_id="gather-wild-food-here",
            supports_domains=["nutrition"],
            physical_spec={
                "operation": "gather_resource",
                "source_id": "wild-food",
                "resource": "food",
                "source_account_id": "env:wild-food",
                "destination_account_id": "acct:p002",
                "amount": 2,
                "target_actor_id": "p002",
                "required_tool_object_id": "object:harvest-knife",
                "operation_domain": "ecology_gathering",
            },
        ),
        _knowledge_seed(
            actor_id="p002",
            knowledge_id="consume-owned-food",
            supports_domains=["nutrition"],
            physical_spec=_consume("p002", "food", "food_consumption"),
        ),
    ]
    knowledge["p003"] = [
        _knowledge_seed(
            actor_id="p003",
            knowledge_id="gather-river-water-here",
            supports_domains=["hydration"],
            physical_spec={
                "operation": "gather_resource",
                "source_id": "river-water",
                "resource": "water",
                "source_account_id": "env:river-water",
                "destination_account_id": "acct:p003",
                "amount": 2,
                "target_actor_id": "p003",
                "required_tool_object_id": None,
                "operation_domain": "ecology_gathering",
            },
        ),
        _knowledge_seed(
            actor_id="p003",
            knowledge_id="consume-owned-water",
            supports_domains=["hydration"],
            physical_spec=_consume("p003", "water", "water_consumption"),
        ),
        _knowledge_seed(
            actor_id="p003",
            knowledge_id="path-river-to-route-river",
            supports_domains=["hydration"],
            physical_spec={
                "operation": "move",
                "from_location_id": "river",
                "to_location_id": "route:river",
                "target_actor_id": "p003",
            },
        ),
    ]
    knowledge["p004"] = [
        _knowledge_seed(
            actor_id="p004",
            knowledge_id="path-outpost-to-route-south",
            supports_domains=["thermal"],
            physical_spec={
                "operation": "move",
                "from_location_id": "outpost",
                "to_location_id": "route:south",
                "target_actor_id": "p004",
            },
        ),
        _knowledge_seed(
            actor_id="p004",
            knowledge_id="path-route-south-to-settlement",
            supports_domains=["thermal"],
            physical_spec={
                "operation": "move",
                "from_location_id": "route:south",
                "to_location_id": "settlement",
                "target_actor_id": "p004",
            },
        ),
    ]
    knowledge["p005"] = [
        _knowledge_seed(
            actor_id="p005",
            knowledge_id="consume-owned-basic-care",
            supports_domains=["injury"],
            physical_spec=_consume("p005", "basic_care", "body_basic_care"),
        )
    ]
    knowledge["p006"] = [
        _knowledge_seed(
            actor_id="p006",
            knowledge_id="path-mine-to-route-mine",
            supports_domains=["thermal"],
            physical_spec={
                "operation": "move",
                "from_location_id": "mine",
                "to_location_id": "route:mine",
                "target_actor_id": "p006",
            },
        ),
        _knowledge_seed(
            actor_id="p006",
            knowledge_id="path-route-mine-to-settlement",
            supports_domains=["thermal"],
            physical_spec={
                "operation": "move",
                "from_location_id": "route:mine",
                "to_location_id": "settlement",
                "target_actor_id": "p006",
            },
        ),
    ]
    return {
        "need_policy": {
            "schema_version": "mcsk-resident-agency-need-policy-v1",
            "certainty_scale_u64": 100,
            "domains": [
                {
                    "domain": "nutrition",
                    "channel": "nutrition_u64",
                    "pressure_direction": "below_minimum",
                    "acceptable_min_i64": 60,
                    "acceptable_max_i64": 100,
                    "harm_boundary_i64": 0,
                    "expected_drift_i64": -2,
                    "reversibility": "reversible_with_material_support",
                },
                {
                    "domain": "hydration",
                    "channel": "hydration_u64",
                    "pressure_direction": "below_minimum",
                    "acceptable_min_i64": 60,
                    "acceptable_max_i64": 100,
                    "harm_boundary_i64": 0,
                    "expected_drift_i64": -3,
                    "reversibility": "reversible_with_material_support",
                },
                {
                    "domain": "thermal",
                    "channel": "thermal_load_i64",
                    "pressure_direction": "outside_range",
                    "acceptable_min_i64": -20,
                    "acceptable_max_i64": 20,
                    "harm_boundary_i64": 100,
                    "expected_drift_i64": -8,
                    "reversibility": "reversible_with_material_support",
                },
                {
                    "domain": "injury",
                    "channel": "injury_u64",
                    "pressure_direction": "above_maximum",
                    "acceptable_min_i64": 0,
                    "acceptable_max_i64": 20,
                    "harm_boundary_i64": 100,
                    "expected_drift_i64": 0,
                    "reversibility": "partially_reversible",
                },
            ],
        },
        "goal_policy": {
            "schema_version": "mcsk-resident-agency-goal-policy-v1",
            "emergency_horizon_ticks": 3,
            "domain_context_order": [
                "injury",
                "thermal",
                "hydration",
                "nutrition",
            ],
            "targets": [
                {
                    "domain": domain,
                    "target_condition": {
                        "channel": channel,
                        "minimum_i64": minimum,
                        "maximum_i64": maximum,
                    },
                    "horizon_ticks": horizon,
                    "pause_condition": "more_immediate_reversible_harm",
                    "replace_condition": "known_blocker_with_startable_competitor",
                    "abandon_condition": "need_no_longer_present",
                }
                for domain, channel, minimum, maximum, horizon in (
                    ("nutrition", "nutrition_u64", 60, 100, 12),
                    ("hydration", "hydration_u64", 60, 100, 10),
                    ("thermal", "thermal_load_i64", -20, 20, 4),
                    ("injury", "injury_u64", 0, 20, 4),
                )
            ],
        },
        "comparison_policy": {
            "schema_version": "mcsk-resident-agency-comparison-policy-v1",
            "emergency_horizon_ticks": 3,
            "tie_break_policy_id": "source-backed-frontier-keyed-v1",
            "criteria": [
                "harm_window_fit",
                "progress",
                "time_to_effect",
                "reversibility",
                "risk",
                "uncertainty",
                "resource_opportunity",
            ],
        },
        "knowledge_seeds_by_actor": knowledge,
        "comparison_evidence_by_operation": {
            "food_consumption": {
                "progress_kind": "direct",
                "time_to_effect_ticks": 1,
                "reversibility": "reversible",
                "risk_u64": 0,
                "uncertainty_u64": 0,
                "resource_opportunity_cost_u64": 1,
            },
            "water_consumption": {
                "progress_kind": "direct",
                "time_to_effect_ticks": 1,
                "reversibility": "reversible",
                "risk_u64": 0,
                "uncertainty_u64": 0,
                "resource_opportunity_cost_u64": 1,
            },
            "body_basic_care": {
                "progress_kind": "direct",
                "time_to_effect_ticks": 1,
                "reversibility": "reversible",
                "risk_u64": 0,
                "uncertainty_u64": 0,
                "resource_opportunity_cost_u64": 1,
            },
            "ecology_gathering": {
                "progress_kind": "direct",
                "time_to_effect_ticks": 1,
                "reversibility": "reversible",
                "risk_u64": 3,
                "uncertainty_u64": 1,
                "resource_opportunity_cost_u64": 1,
            },
            "move": {
                "progress_kind": "indirect",
                "time_to_effect_ticks": 2,
                "reversibility": "reversible",
                "risk_u64": 2,
                "uncertainty_u64": 0,
                "resource_opportunity_cost_u64": 0,
            },
            "remain": {
                "progress_kind": "none",
                "time_to_effect_ticks": None,
                "reversibility": "reversible",
                "risk_u64": 0,
                "uncertainty_u64": 0,
                "resource_opportunity_cost_u64": 0,
            },
        },
        "choice_input_policy": {
            "schema_version": RESIDENT_AGENCY_CHOICE_INPUT_POLICY_SCHEMA_VERSION,
            "driver_id": M4A_PLAYER_CHOICE_DRIVER_ID,
            "policy_sha256": M4A_PLAYER_CHOICE_POLICY_SHA256,
            "player_actor_id": M4A_PLAYER_ACTOR_ID,
            "intent_kinds": ["move", "wait"],
            "selection_semantics": "reference-generated-startable-candidate-only",
        },
        "candidate_limit_u64": 16,
        "remain_reason_vocabulary": [
            "need-without-known-affordance",
            "all-known-options-hard-blocked",
            "goal-not-actionable-this-step",
            "pending-movement",
            "player-requested-wait",
        ],
    }


def _calibration_agency_values(source: dict[str, Any]) -> dict[str, Any]:
    """Add age-appropriate survival affordances to calibration actors only."""

    values = _agency_values(source)
    nutrition_domain = next(
        domain
        for domain in values["need_policy"]["domains"]
        if domain["domain"] == "nutrition"
    )
    if nutrition_domain["acceptable_min_i64"] != 60:
        raise ValueError("unexpected shared nutrition acceptable minimum")
    nutrition_domain["acceptable_min_i64"] = 51
    nutrition_target = next(
        target
        for target in values["goal_policy"]["targets"]
        if target["domain"] == "nutrition"
    )
    if nutrition_target["target_condition"]["minimum_i64"] != 60:
        raise ValueError("unexpected shared nutrition Goal minimum")
    nutrition_target["target_condition"]["minimum_i64"] = 51
    for actor_id, items in values["knowledge_seeds_by_actor"].items():
        if actor_id in {"p002", "p003", "p004", "p006"}:
            items.append(
                _knowledge_seed(
                    actor_id=actor_id,
                    knowledge_id="consume-owned-thermal-support-at-outpost",
                    supports_domains=["thermal"],
                    physical_spec=_consume(
                        actor_id, "thermal_support", "body_warming"
                    ),
                )
            )
        if not any(item["knowledge_id"] == "consume-owned-food" for item in items):
            items.append(
                _knowledge_seed(
                    actor_id=actor_id,
                    knowledge_id="consume-owned-food",
                    supports_domains=["nutrition"],
                    physical_spec=_consume(actor_id, "food", "food_consumption"),
                )
            )
        if not any(item["knowledge_id"] == "consume-owned-water" for item in items):
            items.append(
                _knowledge_seed(
                    actor_id=actor_id,
                    knowledge_id="consume-owned-water",
                    supports_domains=["hydration"],
                    physical_spec=_consume(actor_id, "water", "water_consumption"),
                )
            )
        if not any(
            item["knowledge_id"] == "consume-owned-basic-care" for item in items
        ):
            items.append(
                _knowledge_seed(
                    actor_id=actor_id,
                    knowledge_id="consume-owned-basic-care",
                    supports_domains=["injury"],
                    physical_spec=_consume(
                        actor_id, "basic_care", "body_basic_care"
                    ),
                )
            )
        for source_id, account_id, resource in (
            ("settlement-water", "env:settlement-water", "water"),
            ("outpost-water", "env:outpost-water", "water"),
            ("settlement-food", "env:settlement-food", "food"),
            ("outpost-food", "env:outpost-food", "food"),
        ):
            items.append(
                _knowledge_seed(
                    actor_id=actor_id,
                    knowledge_id=f"gather-finite-{source_id}",
                    supports_domains=[
                        "hydration"
                        if resource == "water"
                        else "nutrition"
                    ],
                    physical_spec=_gather(
                        actor_id,
                        source_id=source_id,
                        account_id=account_id,
                        resource=resource,
                    ),
                )
            )
    values["comparison_evidence_by_operation"]["body_warming"] = {
        "progress_kind": "direct",
        "time_to_effect_ticks": 1,
        "reversibility": "reversible",
        "risk_u64": 0,
        "uncertainty_u64": 0,
        "resource_opportunity_cost_u64": 1,
    }
    return values


def create_resident_agency_fixture(
    *, mode: str = CALIBRATION_MODE, authorize_holdout: bool = False
) -> ResidentAgencyFixture:
    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident agency fixture mode is unknown")
    require_holdout_fixture_authorization(
        mode=mode, authorize_holdout=authorize_holdout
    )
    selected_seed = CALIBRATION_SEED if mode == CALIBRATION_MODE else HOLDOUT_SEED
    selected_fixture = (
        CALIBRATION_FIXTURE_ID if mode == CALIBRATION_MODE else HOLDOUT_FIXTURE_ID
    )
    calibration_source = _source(seed=CALIBRATION_SEED)
    holdout_source = _source(seed=HOLDOUT_SEED)
    source = calibration_source if mode == CALIBRATION_MODE else holdout_source
    pack_specs = (
        (
            "calibration",
            PARAMETER_STATUS_CALIBRATION_ONLY,
            CALIBRATION_MODE,
            CALIBRATION_FIXTURE_ID,
            CALIBRATION_SEED,
            calibration_source,
        ),
        (
            "holdout-proposal",
            PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
            HOLDOUT_MODE,
            HOLDOUT_FIXTURE_ID,
            HOLDOUT_SEED,
            holdout_source,
        ),
    )

    body_packs = [
        build_resident_body_parameter_pack(
            pack_id=f"m4a-body-integration-{suffix}",
            pack_version="v1",
            owner="Echo Reforged M4A reference",
            status=status,
            source="REQ-20260804 Packet 4A preregistration",
            preregistration=_preregistration(
                mode=pack_mode, fixture_id=fixture_id, seed=seed
            ),
            values=_body_values(pack_source),
        )
        for suffix, status, pack_mode, fixture_id, seed, pack_source in pack_specs
    ]
    ecology_packs = [
        build_resident_ecology_parameter_pack(
            pack_id=f"m4a-ecology-integration-{suffix}",
            pack_version="v1",
            owner="Echo Reforged M4A reference",
            status=status,
            source="REQ-20260804 Packet 4A preregistration",
            preregistration=_preregistration(
                mode=pack_mode, fixture_id=fixture_id, seed=seed
            ),
            values=deepcopy(_ecology_values()),
        )
        for suffix, status, pack_mode, fixture_id, seed, _ in pack_specs
    ]
    agency_packs = [
        build_resident_agency_parameter_pack(
            pack_id=f"m4a-agency-{suffix}",
            pack_version="v1",
            owner="Echo Reforged M4A reference",
            status=status,
            source="REQ-20260804 Packet 4A preregistration",
            preregistration=_preregistration(
                mode=pack_mode, fixture_id=fixture_id, seed=seed
            ),
            values=_agency_values(pack_source),
        )
        for suffix, status, pack_mode, fixture_id, seed, pack_source in pack_specs
    ]
    selected_index = 0 if mode == CALIBRATION_MODE else 1

    def execution(schema_version: str, selected_pack: dict[str, Any], ref: dict[str, str]) -> dict[str, Any]:
        prereg = selected_pack["preregistration"]
        return {
            "schema_version": schema_version,
            "mode": mode,
            "fixture_set_id": selected_fixture,
            "seed": selected_seed,
            "observation_window_ticks": prereg["observation_window_ticks"],
            "tolerance_u64": prereg["tolerance_u64"],
            "stop_rule": prereg["stop_rule"],
            "pack_ref": ref,
        }

    body_selected = body_packs[selected_index]
    ecology_selected = ecology_packs[selected_index]
    agency_selected = agency_packs[selected_index]
    body_contract = build_resident_body_contract(
        parameter_packs=body_packs,
        execution=execution(
            RESIDENT_BODY_EXECUTION_SCHEMA_VERSION,
            body_selected,
            body_pack_ref(body_selected),
        ),
    )
    ecology_contract = build_resident_ecology_contract(
        parameter_packs=ecology_packs,
        execution=execution(
            RESIDENT_ECOLOGY_EXECUTION_SCHEMA_VERSION,
            ecology_selected,
            ecology_pack_ref(ecology_selected),
        ),
    )
    agency_contract = build_resident_agency_contract(
        parameter_packs=agency_packs,
        execution=execution(
            RESIDENT_AGENCY_EXECUTION_SCHEMA_VERSION,
            agency_selected,
            agency_pack_ref(agency_selected),
        ),
    )
    config = migrate_world_step_config_to_resident_agency_v7(
        source,
        resident_body_contract=body_contract,
        resident_ecology_contract=ecology_contract,
        resident_agency_contract=agency_contract,
    )
    return ResidentAgencyFixture(
        fixture_id=selected_fixture,
        mode=mode,
        engine=EcosystemEngine.create(config),
    )


__all__ = [
    "CALIBRATION_FIXTURE_ID",
    "CALIBRATION_SEED",
    "HOLDOUT_FIXTURE_ID",
    "HOLDOUT_SEED",
    "M4A_PLAYER_ACTOR_ID",
    "M4A_PLAYER_CHOICE_DRIVER_ID",
    "M4A_PLAYER_CHOICE_POLICY_DESCRIPTOR",
    "M4A_PLAYER_CHOICE_POLICY_SHA256",
    "OBSERVATION_WINDOW_TICKS",
    "ResidentAgencyFixture",
    "create_resident_agency_fixture",
]
