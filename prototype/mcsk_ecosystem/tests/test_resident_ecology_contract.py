from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from mcsk_ecosystem.resident_body import CALIBRATION_MODE, HOLDOUT_MODE
from mcsk_ecosystem.resident_ecology import (
    RESIDENT_ECOLOGY_EXECUTION_SCHEMA_VERSION,
    RESIDENT_ECOLOGY_PACKET_ID,
    RESIDENT_ECOLOGY_TRANSFORMATION_SCHEMA_VERSION,
    build_resident_ecology_contract,
    build_resident_ecology_parameter_pack,
    deterministic_activity_risk,
    location_thermal_contribution,
    validate_resident_ecology_contract,
    validate_resource_transformation,
)


def _values(*, cold: int = -8) -> dict:
    location = {
        "ambient_thermal_delta_i64": cold,
        "exposure_u64": 10,
        "insulation_u64": 0,
        "shelter_capacity_u64": 2,
        "rest_supported": True,
        "warming_supported": True,
        "cooling_supported": False,
        "transit_zone": False,
    }
    return {
        "modifier_scale_u64": 10,
        "locations": {"shelter": location},
        "sources": [
            {
                "source_id": "woodlot",
                "account_id": "env:woodlot",
                "location_id": "shelter",
                "resource": "fuel",
                "initial_amount_u64": 20,
                "gather_amount_u64": 2,
                "required_tool_object_id": None,
                "minimum_labor_u64": 1,
            }
        ],
        "recipes": [
            {
                "recipe_id": "burn-fuel",
                "location_id": "shelter",
                "input_resource": "fuel",
                "input_amount_u64": 1,
                "output_resource": "thermal_support",
                "output_amount_u64": 1,
                "output_destination": "actor",
                "required_tool_object_id": None,
                "minimum_labor_u64": 1,
            }
        ],
        "activity_rules": {
            "gather_fatigue_u64": 2,
            "loaded_move_threshold_u64": 1,
            "loaded_move_fatigue_per_unit_u64": 1,
            "risk_modulus_u64": 10,
            "gather_risk_threshold_u64": 2,
            "loaded_move_risk_threshold_u64": 3,
            "risk_injury_u64": 4,
            "risk_pain_u64": 5,
        },
        "loss_rules": [
            {
                "loss_rule_id": "wood-decay",
                "interval_ticks": 7,
                "source_account_id": "env:woodlot",
                "resource": "fuel",
                "amount_u64": 1,
            }
        ],
    }


def _pack(*, holdout: bool, seed_override: int | None = None) -> dict:
    mode = HOLDOUT_MODE if holdout else CALIBRATION_MODE
    status = (
        PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT
        if holdout
        else PARAMETER_STATUS_CALIBRATION_ONLY
    )
    fixture = "m3b-holdout" if holdout else "m3b-calibration"
    seed = seed_override if seed_override is not None else (99 if holdout else 11)
    return build_resident_ecology_parameter_pack(
        pack_id=f"minimal-ecology-{'holdout' if holdout else 'calibration'}",
        pack_version="1",
        owner="echo-reforged",
        status=status,
        source="REQ-20260804-resident-agency-system",
        preregistration={
            "mode": mode,
            "fixture_set_id": fixture,
            "seeds": [seed],
            "observation_window_ticks": 20,
            "tolerance_u64": 0,
            "stop_rule": "fixed-window",
        },
        values=_values(),
    )


def _contract() -> dict:
    calibration = _pack(holdout=False)
    holdout = _pack(holdout=True)
    return build_resident_ecology_contract(
        parameter_packs=[calibration, holdout],
        execution={
            "schema_version": RESIDENT_ECOLOGY_EXECUTION_SCHEMA_VERSION,
            "mode": CALIBRATION_MODE,
            "fixture_set_id": "m3b-calibration",
            "seed": 11,
            "observation_window_ticks": 20,
            "tolerance_u64": 0,
            "stop_rule": "fixed-window",
            "pack_ref": {
                "pack_id": calibration["pack_id"],
                "pack_version": calibration["pack_version"],
                "packet_id": RESIDENT_ECOLOGY_PACKET_ID,
            },
        },
    )


class ResidentEcologyContractTests(unittest.TestCase):
    def test_contract_requires_disjoint_calibration_and_holdout(self) -> None:
        calibration = _pack(holdout=False)
        holdout = _pack(holdout=True, seed_override=11)
        with self.assertRaisesRegex(ContractViolation, "disjoint"):
            build_resident_ecology_contract(
                parameter_packs=[calibration, holdout],
                execution={
                    "schema_version": RESIDENT_ECOLOGY_EXECUTION_SCHEMA_VERSION,
                    "mode": CALIBRATION_MODE,
                    "fixture_set_id": "m3b-calibration",
                    "seed": 11,
                    "observation_window_ticks": 20,
                    "tolerance_u64": 0,
                    "stop_rule": "fixed-window",
                    "pack_ref": {
                        "pack_id": calibration["pack_id"],
                        "pack_version": calibration["pack_version"],
                        "packet_id": RESIDENT_ECOLOGY_PACKET_ID,
                    },
                },
            )

    def test_location_thermal_effect_uses_exposure_and_insulation(self) -> None:
        exposed = _values()["locations"]["shelter"]
        insulated = deepcopy(exposed)
        insulated["insulation_u64"] = 8
        self.assertEqual(
            location_thermal_contribution(exposed, modifier_scale_u64=10),
            -8,
        )
        self.assertEqual(
            location_thermal_contribution(insulated, modifier_scale_u64=10),
            -1,
        )
        label_only = deepcopy(exposed)
        label_only["rest_supported"] = False
        self.assertEqual(
            location_thermal_contribution(label_only, modifier_scale_u64=10),
            -8,
        )

    def test_risk_is_deterministic_and_pack_bounded(self) -> None:
        pack = _pack(holdout=False)
        first = deterministic_activity_risk(
            pack=pack, seed=11, tick=4, actor_id="p000", activity_kind="gather"
        )
        second = deterministic_activity_risk(
            pack=pack, seed=11, tick=4, actor_id="p000", activity_kind="gather"
        )
        self.assertEqual(first, second)
        with self.assertRaisesRegex(ContractViolation, "kind"):
            deterministic_activity_risk(
                pack=pack, seed=11, tick=4, actor_id="p000", activity_kind="disease"
            )

    def test_transformation_arithmetic_requires_input_sink_and_output(self) -> None:
        payload = {
            "schema_version": RESIDENT_ECOLOGY_TRANSFORMATION_SCHEMA_VERSION,
            "recipe_id": "burn-fuel",
            "input_resource": "fuel",
            "input_account_id": "acct:p000",
            "input_amount_u64": 2,
            "input_before_u64": 3,
            "input_after_u64": 1,
            "transformed_sink_account_id": "sink:transformed",
            "transformed_sink_before_u64": 0,
            "transformed_sink_after_u64": 2,
            "output_resource": "thermal_support",
            "output_account_id": "acct:p000",
            "output_amount_u64": 1,
            "output_before_u64": 0,
            "output_after_u64": 1,
            "operation_domain": "ecology_resource_transformation",
        }
        validate_resource_transformation(payload)
        invalid = deepcopy(payload)
        invalid["input_after_u64"] = 2
        with self.assertRaisesRegex(ContractViolation, "input arithmetic"):
            validate_resource_transformation(invalid)


if __name__ == "__main__":
    unittest.main()
