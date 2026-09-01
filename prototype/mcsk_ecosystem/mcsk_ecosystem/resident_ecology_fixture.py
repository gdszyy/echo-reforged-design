"""Preregistered calibration/holdout fixtures for the Packet 3B ecology slice."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from .canonical import sha256_json
from .engine import EcosystemEngine
from .intent import IntentDirective
from .model import (
    default_world_step_config,
    migrate_world_step_config_to_resident_ecology_v6,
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
    pack_ref as body_pack_ref,
    require_holdout_fixture_authorization,
)
from .resident_body_fixture import _body_values
from .resident_ecology import (
    RESIDENT_ECOLOGY_EXECUTION_SCHEMA_VERSION,
    build_resident_ecology_contract,
    build_resident_ecology_parameter_pack,
    pack_ref as ecology_pack_ref,
)


CALIBRATION_FIXTURE_ID = "mcsk-resident-ecology-calibration-v1"
HOLDOUT_FIXTURE_ID = "mcsk-resident-ecology-holdout-v1"
CALIBRATION_SEED = 2026080501
HOLDOUT_SEED = 2026080591
ECOLOGY_FIXTURE_DRIVER_ID = "mcsk-resident-ecology-preregistered-driver-v1"


_SOURCE_BY_ID = {
    "wild-food": {
        "resource": "food",
        "account_id": "env:wild-food",
        "amount": 2,
        "required_tool_object_id": "object:harvest-knife",
    },
    "river-water": {
        "resource": "water",
        "account_id": "env:river-water",
        "amount": 2,
        "required_tool_object_id": None,
    },
    "woodlot-fuel": {
        "resource": "fuel",
        "account_id": "env:woodlot-fuel",
        "amount": 2,
        "required_tool_object_id": "object:wood-axe",
    },
}


def ecology_operation_spec(
    actor_id: str,
    operation: str,
    *,
    source_id: str | None = None,
    to_location_id: str | None = None,
    resource: str | None = None,
    destination_account_id: str | None = None,
    amount: int = 1,
) -> dict[str, Any]:
    """Return one exact M3B fixture operation without runtime defaults."""

    if operation == "remain":
        return {"operation": "remain", "target_actor_id": actor_id}
    if operation == "rest":
        return {
            "operation": "rest_body",
            "target_actor_id": actor_id,
            "actual_duration_ticks": 1,
            "operation_domain": "body_rest",
        }
    body_resources = {
        "eat": ("food", "food_consumption"),
        "drink": ("water", "water_consumption"),
        "basic_care": ("basic_care", "body_basic_care"),
        "warm": ("thermal_support", "body_warming"),
    }
    if operation in body_resources:
        selected_resource, domain = body_resources[operation]
        return {
            "operation": "consume_resource",
            "resource": selected_resource,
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
    if operation == "gather":
        if source_id not in _SOURCE_BY_ID:
            raise ValueError("gather fixture operation requires a registered source_id")
        source = _SOURCE_BY_ID[source_id]
        return {
            "operation": "gather_resource",
            "source_id": source_id,
            "resource": source["resource"],
            "source_account_id": source["account_id"],
            "destination_account_id": f"acct:{actor_id}",
            "amount": source["amount"],
            "target_actor_id": actor_id,
            "required_tool_object_id": source["required_tool_object_id"],
            "operation_domain": "ecology_gathering",
        }
    if operation == "deposit":
        if (
            not isinstance(resource, str)
            or not resource
            or not isinstance(destination_account_id, str)
            or not destination_account_id
        ):
            raise ValueError("deposit requires resource and destination_account_id")
        return {
            "operation": "deposit_resource",
            "resource": resource,
            "source_account_id": f"acct:{actor_id}",
            "destination_account_id": destination_account_id,
            "amount": amount,
            "target_actor_id": actor_id,
            "operation_domain": "ecology_deposit",
        }
    if operation == "burn_fuel":
        return {
            "operation": "transform_resource",
            "recipe_id": "burn-fuel-for-body-support",
            "input_resource": "fuel",
            "input_account_id": f"acct:{actor_id}",
            "input_amount_u64": 1,
            "transformed_sink_account_id": "sink:transformed",
            "output_resource": "thermal_support",
            "output_account_id": f"acct:{actor_id}",
            "output_amount_u64": 1,
            "target_actor_id": actor_id,
            "required_tool_object_id": None,
            "operation_domain": "ecology_resource_transformation",
        }
    raise ValueError(f"unsupported M3B fixture operation: {operation}")


class ResidentEcologyScriptDriver:
    """Fixture-only command schedule; it is not an agency selector."""

    driver_id = ECOLOGY_FIXTURE_DRIVER_ID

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
                "schema_version": "mcsk-resident-ecology-fixture-script-v1",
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
            else deepcopy(dict(supplied))
        )
        if spec["operation"] == "move" and spec.get("from_location_id") is None:
            spec["from_location_id"] = public_world_projection["actors"][actor_id][
                "location_id"
            ]
        signature = f"m3b-script:{tick}:{actor_id}:{sha256_json(spec)[:12]}"
        return IntentDirective(
            candidate={
                "signature": signature,
                "primitives": ["execute_preregistered_ecology_fixture_operation"],
                "operation_intent": f"m3b-fixture-{spec['operation']}",
                "local_change": "settle-explicit-ecology-operation",
                "expected_observable": "signed-operation-fact-or-rejection",
                "target_actor_id": actor_id,
            },
            spec=spec,
        )


@dataclass(frozen=True)
class ResidentEcologyFixture:
    fixture_id: str
    mode: str
    engine: EcosystemEngine
    driver: ResidentEcologyScriptDriver


def _locations() -> list[dict[str, Any]]:
    neighbors = {
        "settlement": ["route:north", "route:mine", "route:south"],
        "route:north": ["settlement", "field"],
        "field": ["route:north", "route:river"],
        "route:mine": ["settlement", "mine"],
        "mine": ["route:mine"],
        "route:south": ["settlement", "outpost"],
        "outpost": ["route:south", "route:river"],
        "route:river": ["field", "river", "outpost"],
        "river": ["route:river"],
    }
    return [
        {
            "location_id": location_id,
            "name": location_id.replace(":", " ").title(),
            "neighbors": adjacent,
        }
        for location_id, adjacent in neighbors.items()
    ]


def _add_tools(source: dict[str, Any]) -> None:
    source["civilization"]["objects"].extend(
        [
            {
                "object_id": "object:harvest-knife",
                "display_name": "field harvest knife",
                "object_kind": "item",
                "mass_u64": 1,
                "capacity_u64": 0,
                "location": {"kind": "at_location", "id": "field"},
                "custodian_actor_id": None,
                "open": None,
                "locked": None,
                "key_object_id": None,
                "mark_tokens": [],
                "trace_medium": "none",
            },
            {
                "object_id": "object:wood-axe",
                "display_name": "woodlot axe",
                "object_kind": "item",
                "mass_u64": 2,
                "capacity_u64": 0,
                "location": {"kind": "at_location", "id": "outpost"},
                "custodian_actor_id": None,
                "open": None,
                "locked": None,
                "key_object_id": None,
                "mark_tokens": [],
                "trace_medium": "none",
            },
        ]
    )


def _source_config(*, seed: int, driver: ResidentEcologyScriptDriver) -> dict[str, Any]:
    source = default_world_step_config(seed=seed, actor_count=8)
    source["locations"] = _locations()
    source["resources"] = [
        "food",
        "ore",
        "marker",
        "water",
        "basic_care",
        "thermal_support",
        "fuel",
    ]
    source["initial_stocks"].update(
        {
            "field_food": 0,
            "outpost_environment_food": 0,
            "settlement_store_food": 0,
            "outpost_store_food": 0,
        }
    )
    source["civilization"]["actor_capacities"] = {
        f"p{index:03d}": 80 if index < 2 else 100
        for index in range(source["actor_count"])
    }
    source["civilization"]["actor_locations"].update(
        {
            "p002": "field",
            "p003": "river",
            "p004": "outpost",
            "p005": "settlement",
            "p006": "mine",
        }
    )
    _add_tools(source)
    space_scenes = [
        scene
        for scene in source["game_read"]["scenes"]
        if scene["scene_id"]
        in {space["space_id"] for space in source["civilization"]["spaces"]}
    ]
    source["game_read"]["scenes"] = [
        *[
            {"scene_id": location["location_id"], "scene_type": "persistent"}
            for location in source["locations"]
        ],
        *space_scenes,
    ]
    source["game_read"]["scripted_intent_driver_id"] = driver.driver_id
    source["game_read"]["intent_script_sha256"] = driver.script_sha256
    return source


def _body_values_for_m3b(source: Mapping[str, Any]) -> dict[str, Any]:
    values = _body_values(source)
    values["environment_by_location"] = {
        location["location_id"]: {
            "thermal_delta_i64": 0,
            "rest_supported": False,
            "warming_supported": False,
            "cooling_supported": False,
        }
        for location in source["locations"]
    }
    for profile in values["actor_profiles"].values():
        profile["initial_body_resources"].update(
            {
                "water": 1,
                "basic_care": 1,
                "thermal_support": 0,
            }
        )
    return values


def _ecology_values(
    *, shelter_capacity_u64: int = 6, gather_risk_threshold_u64: int = 3
) -> dict[str, Any]:
    def location(
        ambient: int,
        *,
        insulation: int,
        capacity: int,
        rest: bool,
        warming: bool,
        transit: bool,
    ) -> dict[str, Any]:
        return {
            "ambient_thermal_delta_i64": ambient,
            "exposure_u64": 10,
            "insulation_u64": insulation,
            "shelter_capacity_u64": capacity,
            "rest_supported": rest,
            "warming_supported": warming,
            "cooling_supported": False,
            "transit_zone": transit,
        }

    return {
        "modifier_scale_u64": 10,
        "locations": {
            "settlement": location(
                -8,
                insulation=8,
                capacity=shelter_capacity_u64,
                rest=True,
                warming=True,
                transit=False,
            ),
            "route:north": location(-8, insulation=0, capacity=8, rest=False, warming=False, transit=True),
            "field": location(-8, insulation=0, capacity=8, rest=False, warming=False, transit=False),
            "route:mine": location(-9, insulation=0, capacity=8, rest=False, warming=False, transit=True),
            "mine": location(-10, insulation=1, capacity=8, rest=False, warming=False, transit=False),
            "route:south": location(-7, insulation=0, capacity=8, rest=False, warming=False, transit=True),
            "outpost": location(-7, insulation=5, capacity=4, rest=True, warming=True, transit=False),
            "route:river": location(-8, insulation=0, capacity=8, rest=False, warming=False, transit=True),
            "river": location(-8, insulation=0, capacity=8, rest=False, warming=False, transit=False),
        },
        "sources": [
            {
                "source_id": "wild-food",
                "account_id": "env:wild-food",
                "location_id": "field",
                "resource": "food",
                "initial_amount_u64": 24,
                "gather_amount_u64": 2,
                "required_tool_object_id": "object:harvest-knife",
                "minimum_labor_u64": 20,
            },
            {
                "source_id": "river-water",
                "account_id": "env:river-water",
                "location_id": "river",
                "resource": "water",
                "initial_amount_u64": 32,
                "gather_amount_u64": 2,
                "required_tool_object_id": None,
                "minimum_labor_u64": 10,
            },
            {
                "source_id": "woodlot-fuel",
                "account_id": "env:woodlot-fuel",
                "location_id": "outpost",
                "resource": "fuel",
                "initial_amount_u64": 20,
                "gather_amount_u64": 2,
                "required_tool_object_id": "object:wood-axe",
                "minimum_labor_u64": 20,
            },
        ],
        "recipes": [
            {
                "recipe_id": "burn-fuel-for-body-support",
                "location_id": "settlement",
                "input_resource": "fuel",
                "input_amount_u64": 1,
                "output_resource": "thermal_support",
                "output_amount_u64": 1,
                "output_destination": "actor",
                "required_tool_object_id": None,
                "minimum_labor_u64": 10,
            }
        ],
        "activity_rules": {
            "gather_fatigue_u64": 3,
            "loaded_move_threshold_u64": 2,
            "loaded_move_fatigue_per_unit_u64": 1,
            "risk_modulus_u64": 10,
            "gather_risk_threshold_u64": gather_risk_threshold_u64,
            "loaded_move_risk_threshold_u64": 3,
            "risk_injury_u64": 6,
            "risk_pain_u64": 4,
        },
        "loss_rules": [
            {
                "loss_rule_id": "wild-food-spoilage",
                "interval_ticks": 5,
                "source_account_id": "env:wild-food",
                "resource": "food",
                "amount_u64": 1,
            },
            {
                "loss_rule_id": "river-water-seepage",
                "interval_ticks": 7,
                "source_account_id": "env:river-water",
                "resource": "water",
                "amount_u64": 1,
            },
            {
                "loss_rule_id": "woodlot-decay",
                "interval_ticks": 11,
                "source_account_id": "env:woodlot-fuel",
                "resource": "fuel",
                "amount_u64": 1,
            },
        ],
    }


def _pack_preregistration(
    *, mode: str, fixture_id: str, seed: int
) -> dict[str, Any]:
    return {
        "mode": mode,
        "fixture_set_id": fixture_id,
        "seeds": [seed],
        "observation_window_ticks": 24,
        "tolerance_u64": 0,
        "stop_rule": "stop-after-preregistered-ecology-counterfactuals",
    }


def create_resident_ecology_fixture(
    *,
    mode: str = CALIBRATION_MODE,
    authorize_holdout: bool = False,
    schedule: Mapping[int, Mapping[str, Mapping[str, Any]]] | None = None,
    shelter_capacity_u64: int = 6,
    gather_risk_threshold_u64: int = 3,
) -> ResidentEcologyFixture:
    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident ecology fixture mode is unknown")
    require_holdout_fixture_authorization(
        mode=mode, authorize_holdout=authorize_holdout
    )
    seed = CALIBRATION_SEED if mode == CALIBRATION_MODE else HOLDOUT_SEED
    fixture_id = (
        CALIBRATION_FIXTURE_ID
        if mode == CALIBRATION_MODE
        else HOLDOUT_FIXTURE_ID
    )
    driver = ResidentEcologyScriptDriver({} if schedule is None else schedule)
    source = _source_config(seed=seed, driver=driver)

    calibration_source = _source_config(
        seed=CALIBRATION_SEED, driver=driver
    )
    holdout_source = _source_config(seed=HOLDOUT_SEED, driver=driver)
    body_pack_specs = [
        (
            "m3b-body-calibration",
            PARAMETER_STATUS_CALIBRATION_ONLY,
            CALIBRATION_MODE,
            CALIBRATION_FIXTURE_ID,
            CALIBRATION_SEED,
            calibration_source,
        ),
        (
            "m3b-body-holdout-proposal",
            PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
            HOLDOUT_MODE,
            HOLDOUT_FIXTURE_ID,
            HOLDOUT_SEED,
            holdout_source,
        ),
    ]
    body_packs = [
        build_resident_body_parameter_pack(
            pack_id=pack_id,
            pack_version="v1",
            owner="Echo Reforged M3B reference",
            status=status,
            source="REQ-20260804 Packet 3B preregistration",
            preregistration=_pack_preregistration(
                mode=pack_mode, fixture_id=pack_fixture, seed=pack_seed
            ),
            values=_body_values_for_m3b(pack_source),
        )
        for (
            pack_id,
            status,
            pack_mode,
            pack_fixture,
            pack_seed,
            pack_source,
        ) in body_pack_specs
    ]
    selected_body = body_packs[0] if mode == CALIBRATION_MODE else body_packs[1]
    body_prereg = selected_body["preregistration"]
    body_contract = build_resident_body_contract(
        parameter_packs=body_packs,
        execution={
            "schema_version": RESIDENT_BODY_EXECUTION_SCHEMA_VERSION,
            "mode": mode,
            "fixture_set_id": fixture_id,
            "seed": seed,
            "observation_window_ticks": body_prereg["observation_window_ticks"],
            "tolerance_u64": body_prereg["tolerance_u64"],
            "stop_rule": body_prereg["stop_rule"],
            "pack_ref": body_pack_ref(selected_body),
        },
    )

    ecology_values = _ecology_values(
        shelter_capacity_u64=shelter_capacity_u64,
        gather_risk_threshold_u64=gather_risk_threshold_u64,
    )
    ecology_pack_specs = [
        (
            "m3b-ecology-calibration",
            PARAMETER_STATUS_CALIBRATION_ONLY,
            CALIBRATION_MODE,
            CALIBRATION_FIXTURE_ID,
            CALIBRATION_SEED,
        ),
        (
            "m3b-ecology-holdout-proposal",
            PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
            HOLDOUT_MODE,
            HOLDOUT_FIXTURE_ID,
            HOLDOUT_SEED,
        ),
    ]
    ecology_packs = [
        build_resident_ecology_parameter_pack(
            pack_id=pack_id,
            pack_version="v1",
            owner="Echo Reforged M3B reference",
            status=status,
            source="REQ-20260804 Packet 3B preregistration",
            preregistration=_pack_preregistration(
                mode=pack_mode, fixture_id=pack_fixture, seed=pack_seed
            ),
            values=ecology_values,
        )
        for pack_id, status, pack_mode, pack_fixture, pack_seed in ecology_pack_specs
    ]
    selected_ecology = (
        ecology_packs[0] if mode == CALIBRATION_MODE else ecology_packs[1]
    )
    ecology_prereg = selected_ecology["preregistration"]
    ecology_contract = build_resident_ecology_contract(
        parameter_packs=ecology_packs,
        execution={
            "schema_version": RESIDENT_ECOLOGY_EXECUTION_SCHEMA_VERSION,
            "mode": mode,
            "fixture_set_id": fixture_id,
            "seed": seed,
            "observation_window_ticks": ecology_prereg[
                "observation_window_ticks"
            ],
            "tolerance_u64": ecology_prereg["tolerance_u64"],
            "stop_rule": ecology_prereg["stop_rule"],
            "pack_ref": ecology_pack_ref(selected_ecology),
        },
    )
    config = migrate_world_step_config_to_resident_ecology_v6(
        source,
        resident_body_contract=body_contract,
        resident_ecology_contract=ecology_contract,
    )
    return ResidentEcologyFixture(
        fixture_id=fixture_id,
        mode=mode,
        engine=EcosystemEngine.create(config, intent_driver=driver),
        driver=driver,
    )


__all__ = [
    "CALIBRATION_FIXTURE_ID",
    "CALIBRATION_SEED",
    "ECOLOGY_FIXTURE_DRIVER_ID",
    "HOLDOUT_FIXTURE_ID",
    "HOLDOUT_SEED",
    "ResidentEcologyFixture",
    "ResidentEcologyScriptDriver",
    "create_resident_ecology_fixture",
    "ecology_operation_spec",
]
