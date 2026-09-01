from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from mcsk_ecosystem.resident_action_read import (
    RESIDENT_ACTION_AUTHORIZATION_SCHEMA_VERSION,
    RESIDENT_ACTION_VIEW_REQUEST_SCHEMA_VERSION,
    project_resident_action_evidence,
)
from mcsk_ecosystem.resident_body import CALIBRATION_MODE, HOLDOUT_MODE
from mcsk_ecosystem.resident_ecology import (
    RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
    RESIDENT_ECOLOGY_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION,
    RESIDENT_ECOLOGY_PROJECTION_SCHEMA_VERSION,
    resource_ledger_snapshot,
)
from mcsk_ecosystem.resident_ecology_fixture import (
    CALIBRATION_FIXTURE_ID,
    CALIBRATION_SEED,
    HOLDOUT_FIXTURE_ID,
    HOLDOUT_SEED,
    create_resident_ecology_fixture,
    ecology_operation_spec,
)


def _resource_total(state: dict, resource: str) -> int:
    return sum(
        account["balances"].get(resource, 0)
        for account in state["accounts"].values()
    )


class ResidentEcologyVersionAndTemperatureTests(unittest.TestCase):
    def test_v6_uses_separate_disjoint_body_and_ecology_partitions(self) -> None:
        calibration = create_resident_ecology_fixture(mode=CALIBRATION_MODE)
        self.assertEqual(calibration.fixture_id, CALIBRATION_FIXTURE_ID)
        self.assertEqual(calibration.engine.config["seed"], CALIBRATION_SEED)
        self.assertEqual(
            calibration.engine.config["schema_version"],
            RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(
            calibration.engine.state["schema_version"],
            RESIDENT_ECOLOGY_ECOSYSTEM_STATE_SCHEMA_VERSION,
        )
        self.assertTrue(
            all(
                event["schema_version"] == RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION
                for event in calibration.engine.journal.export()
            )
        )
        for contract_name in ("resident_body", "resident_ecology"):
            contract = calibration.engine.config[contract_name]
            packs = contract["parameter_registry"]["packs"]
            self.assertEqual(
                {pack["status"] for pack in packs},
                {
                    PARAMETER_STATUS_CALIBRATION_ONLY,
                    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
                },
            )
            by_status = {pack["status"]: pack for pack in packs}
            calibration_pack = by_status[PARAMETER_STATUS_CALIBRATION_ONLY]
            sealed_holdout = by_status[PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT]
            self.assertEqual(
                calibration_pack["preregistration"]["fixture_set_id"],
                CALIBRATION_FIXTURE_ID,
            )
            self.assertEqual(
                calibration_pack["preregistration"]["seeds"], [CALIBRATION_SEED]
            )
            self.assertEqual(
                sealed_holdout["preregistration"]["fixture_set_id"],
                HOLDOUT_FIXTURE_ID,
            )
            self.assertEqual(
                sealed_holdout["preregistration"]["seeds"], [HOLDOUT_SEED]
            )
            self.assertRegex(sealed_holdout["content_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(
                contract["execution"]["pack_ref"],
                {
                    field: calibration_pack[field]
                    for field in ("pack_id", "pack_version", "packet_id")
                },
            )
        with self.assertRaisesRegex(
            ContractViolation, "holdout fixture requires explicit authorization"
        ):
            create_resident_ecology_fixture(mode=HOLDOUT_MODE)

    def test_cold_reaches_body_only_through_location_exposure_and_insulation(self) -> None:
        fixture = create_resident_ecology_fixture()
        self.assertTrue(
            all(
                environment["thermal_delta_i64"] == 0
                for pack in fixture.engine.config["resident_body"][
                    "parameter_registry"
                ]["packs"]
                for environment in pack["values"][
                    "environment_by_location"
                ].values()
            )
        )
        fixture.engine.advance(1)
        bodies = fixture.engine.state["resident_body"]["actors"]
        self.assertEqual(bodies["p002"]["channels"]["thermal_load_i64"], -8)
        self.assertEqual(bodies["p005"]["channels"]["thermal_load_i64"], -1)
        exposure = next(
            event
            for event in fixture.engine.journal.export()
            if event["kind"] == "resident_ecology_exposure_recorded"
            and event["payload"]["subject_actor_id"] == "p002"
        )
        transition = fixture.engine.journal.get(
            bodies["p002"]["last_transition_event_id"]
        )
        self.assertIn(exposure["event_id"], transition["parent_event_ids"])
        self.assertNotIn("building_kind", exposure["payload"])

    def test_gathered_fuel_is_transformed_then_consumed_for_warming(self) -> None:
        schedule = {
            1: {
                "p004": ecology_operation_spec(
                    "p004", "gather", source_id="woodlot-fuel"
                )
            },
            2: {
                "p004": ecology_operation_spec(
                    "p004", "move", to_location_id="route:south"
                )
            },
            3: {
                "p004": ecology_operation_spec(
                    "p004", "move", to_location_id="settlement"
                )
            },
            4: {"p004": ecology_operation_spec("p004", "burn_fuel")},
            5: {"p004": ecology_operation_spec("p004", "warm")},
        }
        fixture = create_resident_ecology_fixture(schedule=schedule)
        fixture.engine.advance(5)
        account = fixture.engine.state["accounts"]["acct:p004"]["balances"]
        transformed = fixture.engine.state["accounts"]["sink:transformed"][
            "balances"
        ]
        consumed = fixture.engine.state["accounts"]["sink:consumed"][
            "balances"
        ]
        self.assertEqual(account["fuel"], 1)
        self.assertEqual(account["thermal_support"], 0)
        self.assertEqual(transformed["fuel"], 1)
        self.assertEqual(consumed["thermal_support"], 1)
        transformation = next(
            event
            for event in fixture.engine.journal.export()
            if event["kind"] == "resource_transformed"
        )
        self.assertEqual(transformation["payload"]["input_before_u64"], 2)
        self.assertEqual(transformation["payload"]["input_after_u64"], 1)
        self.assertEqual(
            transformation["payload"]["transformed_sink_after_u64"], 1
        )
        self.assertEqual(transformation["payload"]["output_after_u64"], 1)

    def test_full_shelter_rejects_entry_at_frozen_capacity(self) -> None:
        schedule = {
            1: {
                "p002": ecology_operation_spec(
                    "p002", "move", to_location_id="route:north"
                )
            },
            2: {
                "p002": ecology_operation_spec(
                    "p002", "move", to_location_id="settlement"
                )
            },
        }
        fixture = create_resident_ecology_fixture(
            schedule=schedule, shelter_capacity_u64=4
        )
        fixture.engine.advance(2)
        self.assertEqual(
            fixture.engine.state["actors"]["p002"]["location_id"],
            "route:north",
        )
        settlement = next(
            event
            for event in fixture.engine.journal.export()
            if event["kind"] == "action_settled"
            and event["tick"] == 2
            and event["actor_id"] == "p002"
        )
        self.assertEqual(settlement["payload"]["status"], "REJECTED")
        self.assertEqual(
            settlement["payload"]["reason"],
            "destination-occupancy-capacity-full",
        )


class ResidentEcologySupplyRiskAndReplayTests(unittest.TestCase):
    def test_unreachable_source_rejects_without_inventory_write(self) -> None:
        fixture = create_resident_ecology_fixture(
            schedule={
                1: {
                    "p005": ecology_operation_spec(
                        "p005", "gather", source_id="wild-food"
                    )
                }
            }
        )
        before_source = fixture.engine.state["accounts"]["env:wild-food"][
            "balances"
        ]["food"]
        before_actor = fixture.engine.state["accounts"]["acct:p005"][
            "balances"
        ]["food"]
        fixture.engine.advance(1)
        settlement = next(
            event
            for event in fixture.engine.journal.export()
            if event["kind"] == "action_settled"
            and event["tick"] == 1
            and event["actor_id"] == "p005"
        )
        self.assertEqual(settlement["payload"]["status"], "REJECTED")
        self.assertEqual(
            settlement["payload"]["reason"],
            "ecology-source-not-at-actor-location",
        )
        self.assertEqual(
            fixture.engine.state["accounts"]["env:wild-food"]["balances"][
                "food"
            ],
            before_source,
        )
        self.assertEqual(
            fixture.engine.state["accounts"]["acct:p005"]["balances"]["food"],
            before_actor,
        )

    def test_water_gather_and_consumption_are_conserved_across_accounts(self) -> None:
        fixture = create_resident_ecology_fixture(
            schedule={
                1: {
                    "p003": ecology_operation_spec(
                        "p003", "gather", source_id="river-water"
                    )
                },
                2: {"p003": ecology_operation_spec("p003", "drink")},
            }
        )
        total_before = _resource_total(fixture.engine.state, "water")
        fixture.engine.advance(2)
        self.assertEqual(_resource_total(fixture.engine.state, "water"), total_before)
        self.assertEqual(
            fixture.engine.state["accounts"]["env:river-water"]["balances"][
                "water"
            ],
            30,
        )
        self.assertEqual(
            fixture.engine.state["accounts"]["acct:p003"]["balances"]["water"],
            2,
        )
        self.assertEqual(
            fixture.engine.state["accounts"]["sink:consumed"]["balances"][
                "water"
            ],
            1,
        )

    def test_route_inventory_is_classified_once_as_in_transit(self) -> None:
        fixture = create_resident_ecology_fixture(
            schedule={
                1: {
                    "p002": ecology_operation_spec(
                        "p002", "gather", source_id="wild-food"
                    )
                },
                2: {
                    "p002": ecology_operation_spec(
                        "p002", "move", to_location_id="route:north"
                    )
                },
            }
        )
        before = resource_ledger_snapshot(fixture.engine.state)
        fixture.engine.advance(1)
        after_gather = resource_ledger_snapshot(fixture.engine.state)
        self.assertEqual(after_gather["totals"], before["totals"])
        fixture.engine.advance(1)
        in_transit = resource_ledger_snapshot(fixture.engine.state)
        self.assertEqual(in_transit["totals"], before["totals"])
        self.assertEqual(
            in_transit["account_categories"]["acct:p002"], "in_transit"
        )
        actor_food = fixture.engine.state["accounts"]["acct:p002"]["balances"][
            "food"
        ]
        self.assertGreaterEqual(
            in_transit["categories"]["in_transit"]["food"], actor_food
        )

    def test_gather_and_loaded_carry_risk_recover_only_through_body_support(self) -> None:
        schedule = {
            1: {
                "p002": ecology_operation_spec(
                    "p002", "gather", source_id="wild-food"
                )
            },
            2: {
                "p002": ecology_operation_spec(
                    "p002", "move", to_location_id="route:north"
                )
            },
            3: {
                "p002": ecology_operation_spec(
                    "p002", "move", to_location_id="settlement"
                )
            },
            4: {"p002": ecology_operation_spec("p002", "rest")},
            5: {"p002": ecology_operation_spec("p002", "basic_care")},
        }
        fixture = create_resident_ecology_fixture(
            schedule=schedule, gather_risk_threshold_u64=10
        )
        fixture.engine.advance(1)
        injured = deepcopy(
            fixture.engine.state["resident_body"]["actors"]["p002"]["channels"]
        )
        self.assertEqual(injured["injury_u64"], 6)
        self.assertEqual(injured["pain_u64"], 4)
        fixture.engine.advance(4)
        recovered = fixture.engine.state["resident_body"]["actors"]["p002"]
        self.assertEqual(recovered["channels"]["injury_u64"], 0)
        self.assertEqual(recovered["channels"]["pain_u64"], 0)
        self.assertEqual(recovered["support"]["last_rest_tick"], 4)
        self.assertEqual(recovered["support"]["last_care_tick"], 5)
        loaded_exposure = next(
            event
            for event in fixture.engine.journal.export()
            if event["kind"] == "resident_ecology_exposure_recorded"
            and event["tick"] == 2
            and event["payload"]["subject_actor_id"] == "p002"
        )
        self.assertGreater(
            loaded_exposure["payload"]["contributions"]["fatigue_u64"], 0
        )
        self.assertEqual(
            loaded_exposure["payload"]["cause_kind"],
            "location-and-loaded-move-exposure",
        )

    def test_explicit_losses_never_create_source_stock_and_marker_ore_stay_legacy(self) -> None:
        fixture = create_resident_ecology_fixture()
        initial = deepcopy(fixture.engine.state["accounts"])
        fixture.engine.advance(7)
        final = fixture.engine.state["accounts"]
        self.assertEqual(final["env:wild-food"]["balances"]["food"], 23)
        self.assertEqual(final["env:river-water"]["balances"]["water"], 31)
        self.assertEqual(final["sink:loss"]["balances"]["food"], 1)
        self.assertEqual(final["sink:loss"]["balances"]["water"], 1)
        self.assertEqual(
            final["env:mine"]["balances"]["ore"],
            initial["env:mine"]["balances"]["ore"],
        )
        self.assertEqual(
            final["store:settlement"]["balances"]["marker"],
            initial["store:settlement"]["balances"]["marker"],
        )
        self.assertFalse(
            any(
                event["kind"] == "resource_transferred"
                and str(event["payload"].get("destination_account_id", "")).startswith(
                    "env:"
                )
                for event in fixture.engine.journal.export()
            )
        )

    def test_snapshot_replay_is_exact_and_scope_keys_never_appear(self) -> None:
        schedule = {
            1: {
                "p002": ecology_operation_spec(
                    "p002", "gather", source_id="wild-food"
                ),
                "p003": ecology_operation_spec(
                    "p003", "gather", source_id="river-water"
                ),
            },
            2: {"p003": ecology_operation_spec("p003", "drink")},
        }
        fixture = create_resident_ecology_fixture(schedule=schedule)
        fixture.engine.advance(3, snapshot_interval=1)
        events = fixture.engine.journal.export()
        restored = EcosystemEngine.from_events(
            fixture.engine.config,
            events,
            intent_driver=fixture.driver,
        )
        self.assertEqual(restored.state, fixture.engine.state)
        self.assertEqual(restored.journal.digest(), fixture.engine.journal.digest())
        self.assertEqual(
            fixture.engine.snapshots[-1]["state_hash"],
            sha256_json(fixture.engine.state),
        )
        forbidden = {"disease", "weather", "season", "crop"}

        def keys(value: object) -> set[str]:
            if isinstance(value, dict):
                return set(value) | set().union(*(keys(item) for item in value.values()))
            if isinstance(value, list):
                return set().union(*(keys(item) for item in value))
            return set()

        self.assertTrue(forbidden.isdisjoint(keys(fixture.engine.config)))
        self.assertTrue(forbidden.isdisjoint(keys(events)))
        self.assertTrue(forbidden.isdisjoint(keys(fixture.engine.state)))

    def test_self_projection_reports_route_classification_without_new_account(self) -> None:
        fixture = create_resident_ecology_fixture(
            schedule={
                1: {
                    "p002": ecology_operation_spec(
                        "p002", "move", to_location_id="route:north"
                    )
                }
            }
        )
        fixture.engine.advance(1)
        events = fixture.engine.journal.export()
        state = fixture.engine.state
        head = events[-1]
        projection = project_resident_action_evidence(
            config=fixture.engine.config,
            events=events,
            state=state,
            request={
                "schema_version": RESIDENT_ACTION_VIEW_REQUEST_SCHEMA_VERSION,
                "view": "self",
                "actor_scope": "p002",
                "authorization": {
                    "schema_version": RESIDENT_ACTION_AUTHORIZATION_SCHEMA_VERSION,
                    "authorization_id": "m3b-self-p002",
                    "view": "self",
                    "actor_scope": "p002",
                },
                "source": {
                    "head_sequence": head["sequence"],
                    "head_event_id": head["event_id"],
                    "head_event_hash": head["event_hash"],
                    "state_hash": sha256_json(state),
                },
            },
            inferences=[],
        )
        self.assertEqual(
            projection["schema_version"],
            RESIDENT_ECOLOGY_PROJECTION_SCHEMA_VERSION,
        )
        self.assertTrue(projection["ecology_state"]["transit_zone"])
        self.assertEqual(
            projection["ecology_state"]["inventory_account_id"], "acct:p002"
        )


if __name__ == "__main__":
    unittest.main()
