"""Preregistered calibration/holdout fixtures for the Packet 3A body slice."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from .canonical import sha256_json
from .engine import EcosystemEngine
from .intent import IntentDirective
from .model import (
    build_initial_payload,
    default_world_step_config,
    migrate_world_step_config_to_resident_body_v5,
)
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_body import (
    CALIBRATION_MODE,
    HOLDOUT_MODE,
    RESIDENT_BODY_EXECUTION_SCHEMA_VERSION,
    build_resident_body_contract,
    build_resident_body_parameter_pack,
    pack_ref,
    require_holdout_fixture_authorization,
)


CALIBRATION_FIXTURE_ID = "mcsk-resident-body-calibration-v1"
HOLDOUT_FIXTURE_ID = "mcsk-resident-body-holdout-v1"
CALIBRATION_SEED = 2026080401
HOLDOUT_SEED = 2026080491
BODY_FIXTURE_DRIVER_ID = "mcsk-resident-body-preregistered-driver-v1"


def body_operation_spec(
    actor_id: str,
    operation: str,
    *,
    to_location_id: str | None = None,
) -> dict[str, Any]:
    """Return one explicit M3A operation specification without defaults."""

    if operation == "remain":
        return {"operation": "remain", "target_actor_id": actor_id}
    if operation == "rest":
        return {
            "operation": "rest_body",
            "target_actor_id": actor_id,
            "actual_duration_ticks": 1,
            "operation_domain": "body_rest",
        }
    resource_by_operation = {
        "eat": ("food", "food_consumption"),
        "drink": ("water", "water_consumption"),
        "basic_care": ("basic_care", "body_basic_care"),
        "warm": ("thermal_support", "body_warming"),
        "cool": ("thermal_support", "body_cooling"),
    }
    if operation in resource_by_operation:
        resource, domain = resource_by_operation[operation]
        return {
            "operation": "consume_resource",
            "resource": resource,
            "source_account_id": f"acct:{actor_id}",
            "destination_account_id": "sink:consumed",
            "amount": 1,
            "target_actor_id": actor_id,
            "operation_domain": domain,
        }
    if operation == "move":
        if not isinstance(to_location_id, str) or not to_location_id:
            raise ValueError("move fixture operation requires to_location_id")
        return {
            "operation": "move",
            "from_location_id": None,
            "to_location_id": to_location_id,
            "target_actor_id": actor_id,
        }
    raise ValueError(f"unsupported M3A fixture operation: {operation}")


class ResidentBodyScriptDriver:
    """A fixture-only exact script; it is not a goal or selector policy."""

    driver_id = BODY_FIXTURE_DRIVER_ID

    def __init__(self, schedule: Mapping[int, Mapping[str, Mapping[str, Any]]]) -> None:
        self._schedule = {
            int(tick): {
                actor_id: deepcopy(dict(spec))
                for actor_id, spec in sorted(actor_specs.items())
            }
            for tick, actor_specs in sorted(schedule.items())
        }
        self.script_sha256 = sha256_json(
            {
                "schema_version": "mcsk-resident-body-fixture-script-v1",
                "default_operation": "remain",
                "schedule": self._schedule,
            }
        )

    def intent_for(
        self,
        *,
        actor_id: str,
        public_world_projection: Mapping[str, Any],
    ) -> IntentDirective:
        tick = public_world_projection["tick"]
        supplied = self._schedule.get(tick, {}).get(actor_id)
        spec = (
            {"operation": "remain", "target_actor_id": actor_id}
            if supplied is None
            else deepcopy(supplied)
        )
        if spec["operation"] == "move" and spec.get("from_location_id") is None:
            spec["from_location_id"] = public_world_projection["actors"][actor_id][
                "location_id"
            ]
        signature = f"m3a-script:{tick}:{actor_id}:{sha256_json(spec)[:12]}"
        return IntentDirective(
            candidate={
                "signature": signature,
                "primitives": ["execute_preregistered_body_fixture_operation"],
                "operation_intent": f"m3a-fixture-{spec['operation']}",
                "local_change": "settle-explicit-body-operation",
                "expected_observable": "signed-operation-fact-or-rejection",
                "target_actor_id": actor_id,
            },
            spec=spec,
        )


@dataclass(frozen=True)
class ResidentBodyFixture:
    fixture_id: str
    mode: str
    engine: EcosystemEngine
    driver: ResidentBodyScriptDriver


def _body_values(source: Mapping[str, Any]) -> dict[str, Any]:
    root = build_initial_payload(source)
    actors = {actor["actor_id"]: actor for actor in root["actors"]}
    accounts = {account["account_id"]: account for account in root["accounts"]}
    profiles: dict[str, Any] = {}
    for actor_id, actor in sorted(actors.items()):
        capable = actor["stage"] == "capable"
        profiles[actor_id] = {
            "initial_channels": {
                "nutrition_u64": 80,
                "hydration_u64": 80,
                "thermal_load_i64": 0,
                "sleep_debt_u64": 10,
                "fatigue_u64": 10,
                "pain_u64": 0,
                "injury_u64": 0,
                "age_ticks": actor["initial_age_ticks"],
            },
            "base_capabilities": {
                "movement_work_u64": 100 if capable else 50,
                "carry_capacity_u64": actor["carry_capacity_u64"],
                "labor_u64": 100 if capable else 40,
                "action_u64": 100 if capable else 80,
            },
            "initial_body_resources": {
                "food": accounts[actor["account_id"]]["balances"]["food"],
                "water": 3,
                "basic_care": 2,
                "thermal_support": 2,
            },
        }
    environments = {
        "settlement": {
            "thermal_delta_i64": 0,
            "rest_supported": True,
            "warming_supported": True,
            "cooling_supported": True,
        },
        "field": {
            "thermal_delta_i64": 2,
            "rest_supported": True,
            "warming_supported": True,
            "cooling_supported": True,
        },
        "mine": {
            "thermal_delta_i64": -2,
            "rest_supported": True,
            "warming_supported": True,
            "cooling_supported": True,
        },
        "river": {
            "thermal_delta_i64": 1,
            "rest_supported": True,
            "warming_supported": True,
            "cooling_supported": True,
        },
        "outpost": {
            "thermal_delta_i64": -1,
            "rest_supported": True,
            "warming_supported": True,
            "cooling_supported": True,
        },
    }
    return {
        "channel_max_u64": 100,
        "thermal_channel_abs_max_u64": 100,
        "actor_profiles": profiles,
        "environment_by_location": environments,
        "passive_deltas": {
            "nutrition_loss_u64": 2,
            "hydration_loss_u64": 3,
            "sleep_debt_awake_gain_u64": 2,
            "fatigue_awake_gain_u64": 1,
            "age_gain_ticks": 1,
        },
        "operation_deltas": {
            "food_nutrition_gain_per_unit_u64": 20,
            "water_hydration_gain_per_unit_u64": 25,
            "warming_thermal_delta_per_unit_i64": 15,
            "cooling_thermal_delta_per_unit_i64": -15,
            "rest_sleep_debt_recovery_u64": 15,
            "rest_fatigue_recovery_u64": 12,
            "rest_pain_recovery_u64": 4,
            "care_injury_recovery_u64": 10,
            "care_pain_recovery_u64": 8,
            "injury_pain_gain_per_unit_u64": 1,
            "movement_fatigue_gain_u64": 4,
        },
        "death_thresholds": {
            "nutrition_at_or_below_u64": 0,
            "hydration_at_or_below_u64": 0,
            "thermal_abs_at_or_above_u64": 100,
            "injury_at_or_above_u64": 100,
            "age_at_or_above_ticks": source["rules"]["maximum_age_ticks"],
        },
        "penalty_rules": [
            {
                "channel": "nutrition_u64",
                "comparison": "at_or_below",
                "threshold": 40,
                "movement_work_penalty_u64": 20,
                "carry_capacity_penalty_u64": 1,
                "labor_penalty_u64": 20,
                "action_penalty_u64": 10,
            },
            {
                "channel": "hydration_u64",
                "comparison": "at_or_below",
                "threshold": 40,
                "movement_work_penalty_u64": 25,
                "carry_capacity_penalty_u64": 1,
                "labor_penalty_u64": 25,
                "action_penalty_u64": 15,
            },
            {
                "channel": "thermal_load_i64",
                "comparison": "abs_at_or_above",
                "threshold": 40,
                "movement_work_penalty_u64": 20,
                "carry_capacity_penalty_u64": 0,
                "labor_penalty_u64": 20,
                "action_penalty_u64": 10,
            },
            {
                "channel": "sleep_debt_u64",
                "comparison": "at_or_above",
                "threshold": 40,
                "movement_work_penalty_u64": 10,
                "carry_capacity_penalty_u64": 0,
                "labor_penalty_u64": 10,
                "action_penalty_u64": 10,
            },
            {
                "channel": "fatigue_u64",
                "comparison": "at_or_above",
                "threshold": 40,
                "movement_work_penalty_u64": 20,
                "carry_capacity_penalty_u64": 1,
                "labor_penalty_u64": 20,
                "action_penalty_u64": 20,
            },
            {
                "channel": "pain_u64",
                "comparison": "at_or_above",
                "threshold": 30,
                "movement_work_penalty_u64": 10,
                "carry_capacity_penalty_u64": 0,
                "labor_penalty_u64": 10,
                "action_penalty_u64": 15,
            },
            {
                "channel": "injury_u64",
                "comparison": "at_or_above",
                "threshold": 30,
                "movement_work_penalty_u64": 30,
                "carry_capacity_penalty_u64": 1,
                "labor_penalty_u64": 30,
                "action_penalty_u64": 30,
            },
            {
                "channel": "age_ticks",
                "comparison": "at_or_above",
                "threshold": 40000,
                "movement_work_penalty_u64": 20,
                "carry_capacity_penalty_u64": 1,
                "labor_penalty_u64": 20,
                "action_penalty_u64": 10,
            },
        ],
    }


def create_resident_body_fixture(
    *,
    mode: str = CALIBRATION_MODE,
    authorize_holdout: bool = False,
    schedule: Mapping[int, Mapping[str, Mapping[str, Any]]] | None = None,
    age_boundary: bool = False,
) -> ResidentBodyFixture:
    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident body fixture mode is unknown")
    require_holdout_fixture_authorization(
        mode=mode, authorize_holdout=authorize_holdout
    )
    seed = CALIBRATION_SEED if mode == CALIBRATION_MODE else HOLDOUT_SEED
    calibration_fixture_id = (
        f"{CALIBRATION_FIXTURE_ID}-age-boundary"
        if age_boundary
        else CALIBRATION_FIXTURE_ID
    )
    holdout_fixture_id = (
        f"{HOLDOUT_FIXTURE_ID}-age-boundary"
        if age_boundary
        else HOLDOUT_FIXTURE_ID
    )
    fixture_id = calibration_fixture_id if mode == CALIBRATION_MODE else holdout_fixture_id
    driver = ResidentBodyScriptDriver({} if schedule is None else schedule)
    source = default_world_step_config(seed=seed, actor_count=8)
    if age_boundary:
        source["rules"]["maximum_age_ticks"] = 242
    source["resources"] = [
        "food",
        "ore",
        "marker",
        "water",
        "basic_care",
        "thermal_support",
    ]
    source["civilization"]["actor_capacities"] = {
        f"p{index:03d}": 80 if index < 2 else 100
        for index in range(source["actor_count"])
    }
    source["game_read"]["scripted_intent_driver_id"] = driver.driver_id
    source["game_read"]["intent_script_sha256"] = driver.script_sha256
    values = _body_values(source)
    calibration_pack = build_resident_body_parameter_pack(
        pack_id="m3a-body-calibration",
        pack_version="v1",
        owner="Echo Reforged M3A reference",
        status=PARAMETER_STATUS_CALIBRATION_ONLY,
        source="REQ-20260804 Packet 3A preregistration",
        preregistration={
            "mode": CALIBRATION_MODE,
            "fixture_set_id": calibration_fixture_id,
            "seeds": [CALIBRATION_SEED],
            "observation_window_ticks": 120,
            "tolerance_u64": 0,
            "stop_rule": "stop-after-preregistered-channel-invariants",
        },
        values=values,
    )
    holdout_pack = build_resident_body_parameter_pack(
        pack_id="m3a-body-holdout-proposal",
        pack_version="v1",
        owner="Echo Reforged M3A reference",
        status=PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
        source="REQ-20260804 Packet 3A preregistration",
        preregistration={
            "mode": HOLDOUT_MODE,
            "fixture_set_id": holdout_fixture_id,
            "seeds": [HOLDOUT_SEED],
            "observation_window_ticks": 120,
            "tolerance_u64": 0,
            "stop_rule": "stop-after-preregistered-channel-invariants",
        },
        values=values,
    )
    selected = calibration_pack if mode == CALIBRATION_MODE else holdout_pack
    prereg = selected["preregistration"]
    contract = build_resident_body_contract(
        parameter_packs=[calibration_pack, holdout_pack],
        execution={
            "schema_version": RESIDENT_BODY_EXECUTION_SCHEMA_VERSION,
            "mode": mode,
            "fixture_set_id": fixture_id,
            "seed": seed,
            "observation_window_ticks": prereg["observation_window_ticks"],
            "tolerance_u64": prereg["tolerance_u64"],
            "stop_rule": prereg["stop_rule"],
            "pack_ref": pack_ref(selected),
        },
    )
    config = migrate_world_step_config_to_resident_body_v5(
        source,
        resident_body_contract=contract,
    )
    return ResidentBodyFixture(
        fixture_id=fixture_id,
        mode=mode,
        engine=EcosystemEngine.create(config, intent_driver=driver),
        driver=driver,
    )


__all__ = [
    "BODY_FIXTURE_DRIVER_ID",
    "CALIBRATION_FIXTURE_ID",
    "CALIBRATION_SEED",
    "HOLDOUT_FIXTURE_ID",
    "HOLDOUT_SEED",
    "ResidentBodyFixture",
    "ResidentBodyScriptDriver",
    "body_operation_spec",
    "create_resident_body_fixture",
]
