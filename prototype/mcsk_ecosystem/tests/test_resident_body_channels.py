"""Packet 3A independent-channel counterfactuals and parameter gates."""

from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.model import validate_config
from mcsk_ecosystem.resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from mcsk_ecosystem.resident_body import (
    CALIBRATION_MODE,
    HOLDOUT_MODE,
    RESIDENT_BODY_CONFIG_SCHEMA_VERSION,
    RESIDENT_BODY_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_BODY_EVENT_SCHEMA_VERSION,
    compute_capabilities,
)
from mcsk_ecosystem.resident_body_fixture import (
    CALIBRATION_FIXTURE_ID,
    CALIBRATION_SEED,
    HOLDOUT_FIXTURE_ID,
    HOLDOUT_SEED,
    body_operation_spec,
    create_resident_body_fixture,
)


class ResidentBodyParameterContractTests(unittest.TestCase):
    def test_calibration_and_holdout_are_explicit_disjoint_partitions(self) -> None:
        calibration = create_resident_body_fixture(mode=CALIBRATION_MODE)

        self.assertEqual(calibration.fixture_id, CALIBRATION_FIXTURE_ID)
        self.assertEqual(calibration.engine.config["seed"], CALIBRATION_SEED)
        self.assertEqual(
            calibration.engine.config["schema_version"],
            RESIDENT_BODY_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(
            calibration.engine.state["schema_version"],
            RESIDENT_BODY_ECOSYSTEM_STATE_SCHEMA_VERSION,
        )
        self.assertTrue(
            all(
                event["schema_version"] == RESIDENT_BODY_EVENT_SCHEMA_VERSION
                for event in calibration.engine.journal.export()
            )
        )
        packs = calibration.engine.config["resident_body"]["parameter_registry"][
            "packs"
        ]
        self.assertEqual(
            {pack["status"] for pack in packs},
            {
                PARAMETER_STATUS_CALIBRATION_ONLY,
                PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
            },
        )
        self.assertEqual(
            calibration.engine.config["resident_body"]["execution"]["mode"],
            CALIBRATION_MODE,
        )
        by_status = {pack["status"]: pack for pack in packs}
        calibration_pack = by_status[PARAMETER_STATUS_CALIBRATION_ONLY]
        sealed_holdout = by_status[PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT]
        self.assertEqual(
            calibration_pack["preregistration"]["fixture_set_id"],
            CALIBRATION_FIXTURE_ID,
        )
        self.assertEqual(calibration_pack["preregistration"]["seeds"], [CALIBRATION_SEED])
        self.assertEqual(
            sealed_holdout["preregistration"]["fixture_set_id"], HOLDOUT_FIXTURE_ID
        )
        self.assertEqual(sealed_holdout["preregistration"]["seeds"], [HOLDOUT_SEED])
        self.assertRegex(sealed_holdout["content_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(
            calibration.engine.config["resident_body"]["execution"]["pack_ref"],
            {
                field: calibration_pack[field]
                for field in ("pack_id", "pack_version", "packet_id")
            },
        )
        with self.assertRaisesRegex(
            ContractViolation, "holdout fixture requires explicit authorization"
        ):
            create_resident_body_fixture(mode=HOLDOUT_MODE)

    def test_unknown_accepted_and_cross_partition_execution_fail_closed(self) -> None:
        fixture = create_resident_body_fixture()
        forged = deepcopy(fixture.engine.config)
        forged["resident_body"]["parameter_registry"]["packs"][0][
            "status"
        ] = "ACCEPTED_FOR_NAMED_PACKET"
        with self.assertRaisesRegex(ContractViolation, "only calibration/holdout"):
            validate_config(forged)

        forged = deepcopy(fixture.engine.config)
        forged["resident_body"]["execution"]["fixture_set_id"] = HOLDOUT_FIXTURE_ID
        with self.assertRaisesRegex(ContractViolation, "preregistration"):
            validate_config(forged)

    def test_both_partitions_advance_only_their_own_preregistered_pack(self) -> None:
        fixture = create_resident_body_fixture(mode=CALIBRATION_MODE)
        fixture.engine.advance(2)
        body_root = fixture.engine.state["resident_body"]
        self.assertEqual(body_root["execution"]["mode"], CALIBRATION_MODE)
        self.assertEqual(
            body_root["selected_pack"]["status"], PARAMETER_STATUS_CALIBRATION_ONLY
        )
        transitions = [
            event
            for event in fixture.engine.journal.export()
            if event["kind"] == "resident_body_state_changed"
        ]
        self.assertTrue(transitions)
        self.assertTrue(
            all(
                event["payload"]["execution_mode"] == CALIBRATION_MODE
                and event["payload"]["pack_ref"]
                == body_root["actors"][event["payload"]["actor_id"]]["pack_ref"]
                for event in transitions
            )
        )
        self.assertFalse(
            any(
                event["kind"] == "body_state_changed"
                for event in fixture.engine.journal.export()
            )
        )
        with self.assertRaisesRegex(
            ContractViolation, "holdout fixture requires explicit authorization"
        ):
            create_resident_body_fixture(mode=HOLDOUT_MODE)

    def test_each_body_channel_triggers_only_its_own_capability_penalty(self) -> None:
        fixture = create_resident_body_fixture()
        pack = fixture.engine.state["resident_body"]["selected_pack"]
        base = fixture.engine.state["resident_body"]["actors"]["p002"][
            "capabilities"
        ]["base"]
        safe_channels = {
            "nutrition_u64": 100,
            "hydration_u64": 100,
            "thermal_load_i64": 0,
            "sleep_debt_u64": 0,
            "fatigue_u64": 0,
            "pain_u64": 0,
            "injury_u64": 0,
            "age_ticks": 0,
        }
        baseline = compute_capabilities(
            safe_channels,
            base_capabilities=base,
            pack=pack,
        )
        self.assertEqual(baseline["effective"], base)

        for rule in pack["values"]["penalty_rules"]:
            changed = deepcopy(safe_channels)
            changed[rule["channel"]] = rule["threshold"]
            result = compute_capabilities(
                changed,
                base_capabilities=base,
                pack=pack,
            )
            triggered_channels = {
                channel
                for channel, contribution in result["penalties"].items()
                if any(contribution.values())
            }
            self.assertEqual(triggered_channels, {rule["channel"]})
            for capability, penalty_field in (
                ("movement_work_u64", "movement_work_penalty_u64"),
                ("carry_capacity_u64", "carry_capacity_penalty_u64"),
                ("labor_u64", "labor_penalty_u64"),
                ("action_u64", "action_penalty_u64"),
            ):
                self.assertEqual(
                    result["effective"][capability],
                    max(0, base[capability] - rule[penalty_field]),
                )


class ResidentBodySingleConditionCounterfactualTests(unittest.TestCase):
    @staticmethod
    def _channels(
        actor_id: str,
        *,
        operation: str,
        to_location_id: str | None = None,
    ) -> dict[str, int]:
        fixture = create_resident_body_fixture(
            schedule={
                1: {
                    actor_id: body_operation_spec(
                        actor_id,
                        operation,
                        to_location_id=to_location_id,
                    )
                }
            }
        )
        fixture.engine.advance(1)
        return fixture.engine.state["resident_body"]["actors"][actor_id][
            "channels"
        ]

    def test_food_changes_nutrition_only_against_same_step_remain(self) -> None:
        baseline = self._channels("p002", operation="remain")
        fed = self._channels("p002", operation="eat")
        self.assertEqual(fed["nutrition_u64"] - baseline["nutrition_u64"], 20)
        self.assertEqual(
            {key: value for key, value in fed.items() if key != "nutrition_u64"},
            {key: value for key, value in baseline.items() if key != "nutrition_u64"},
        )

    def test_water_changes_hydration_only_against_same_step_remain(self) -> None:
        baseline = self._channels("p002", operation="remain")
        hydrated = self._channels("p002", operation="drink")
        self.assertEqual(hydrated["hydration_u64"], 100)
        self.assertEqual(
            {key: value for key, value in hydrated.items() if key != "hydration_u64"},
            {key: value for key, value in baseline.items() if key != "hydration_u64"},
        )

    def test_mine_cold_and_actual_warming_have_isolated_thermal_effect(self) -> None:
        cold = self._channels("p004", operation="remain")
        warmed = self._channels("p004", operation="warm")
        self.assertEqual(cold["thermal_load_i64"], -2)
        self.assertEqual(warmed["thermal_load_i64"], 0)
        self.assertEqual(
            {key: value for key, value in warmed.items() if key != "thermal_load_i64"},
            {key: value for key, value in cold.items() if key != "thermal_load_i64"},
        )

    def test_field_heat_and_actual_cooling_have_isolated_thermal_effect(self) -> None:
        def run(second_operation: str) -> dict[str, int]:
            fixture = create_resident_body_fixture(
                schedule={
                    1: {
                        "p002": body_operation_spec(
                            "p002", "move", to_location_id="field"
                        )
                    },
                    2: {
                        "p002": body_operation_spec("p002", second_operation)
                    },
                }
            )
            fixture.engine.advance(2)
            return fixture.engine.state["resident_body"]["actors"]["p002"][
                "channels"
            ]

        hot = run("remain")
        cooled = run("cool")
        self.assertEqual(hot["thermal_load_i64"], 4)
        self.assertEqual(cooled["thermal_load_i64"], 0)
        self.assertEqual(
            {key: value for key, value in cooled.items() if key != "thermal_load_i64"},
            {key: value for key, value in hot.items() if key != "thermal_load_i64"},
        )

    def test_actual_rest_recovers_sleep_debt_and_fatigue_without_free_care(self) -> None:
        awake = self._channels("p002", operation="remain")
        rested = self._channels("p002", operation="rest")
        self.assertLess(rested["sleep_debt_u64"], awake["sleep_debt_u64"])
        self.assertLess(rested["fatigue_u64"], awake["fatigue_u64"])
        self.assertEqual(rested["injury_u64"], awake["injury_u64"])
        self.assertEqual(rested["nutrition_u64"], awake["nutrition_u64"])
        self.assertEqual(rested["hydration_u64"], awake["hydration_u64"])

    def test_body_support_requires_a_settled_resource_transfer(self) -> None:
        fixture = create_resident_body_fixture(
            schedule={
                1: {
                    "p002": body_operation_spec("p002", "eat"),
                    "p003": body_operation_spec("p003", "drink"),
                    "p004": body_operation_spec("p004", "warm"),
                }
            }
        )
        before = deepcopy(fixture.engine.state["accounts"])
        fixture.engine.advance(1)
        after = fixture.engine.state["accounts"]
        events = {
            event["event_id"]: event for event in fixture.engine.journal.export()
        }

        for actor_id, resource in (
            ("p002", "food"),
            ("p003", "water"),
            ("p004", "thermal_support"),
        ):
            self.assertEqual(
                after[f"acct:{actor_id}"]["balances"][resource],
                before[f"acct:{actor_id}"]["balances"][resource] - 1,
            )
            self.assertEqual(
                after["sink:consumed"]["balances"][resource],
                before["sink:consumed"]["balances"][resource] + 1,
            )
            transfers = [
                event
                for event in events.values()
                if event["kind"] == "resource_transferred"
                and event["actor_id"] == actor_id
                and event["payload"].get("resource") == resource
            ]
            self.assertEqual(len(transfers), 1)
            transition_event = events[
                fixture.engine.state["resident_body"]["actors"][actor_id][
                    "last_transition_event_id"
                ]
            ]
            self.assertIn(
                transfers[0]["event_id"], transition_event["parent_event_ids"]
            )


if __name__ == "__main__":
    unittest.main()
