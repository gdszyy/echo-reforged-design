from __future__ import annotations

import unittest

from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from mcsk_ecosystem.resident_body import HOLDOUT_MODE
from mcsk_ecosystem.resident_joint_fixture import (
    CALIBRATION_FIXTURE_ID,
    CALIBRATION_SEED,
    HOLDOUT_FIXTURE_ID,
    HOLDOUT_SEED,
    PACK_KINDS,
    create_resident_joint_fixture,
)
from mcsk_ecosystem.resident_relation import (
    PACK_KIND_CARE_ACTION_COST,
    build_care_candidate,
    build_care_fact,
)
from mcsk_ecosystem.resident_relation_fixture import (
    RELATION_COUNTERFACTUAL_IDS,
    relation_counterfactual_preregistration,
)


class ResidentJointFixtureTests(unittest.TestCase):
    def test_four_packs_are_registered_and_holdout_is_isolated(self) -> None:
        calibration = create_resident_joint_fixture()
        contract = calibration.integration_contract
        execution = contract["execution"]
        self.assertEqual(execution["fixture_set_id"], CALIBRATION_FIXTURE_ID)
        self.assertEqual(execution["seed"], CALIBRATION_SEED)
        self.assertEqual(execution["actor_count"], 8)
        self.assertEqual(execution["observation_window_ticks"], 20)
        self.assertEqual(execution["tolerance_u64"], 0)
        self.assertEqual(set(execution["pack_refs"]), set(PACK_KINDS))
        self.assertTrue(
            all(
                ref["status"] == PARAMETER_STATUS_CALIBRATION_ONLY
                for ref in execution["pack_refs"].values()
            )
        )
        for pack_kind in PACK_KINDS:
            registry = contract["parameter_registries"][pack_kind]
            by_status = {pack["status"]: pack for pack in registry}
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
                execution["pack_refs"][pack_kind],
                {
                    field: calibration_pack[field]
                    for field in (
                        "pack_kind",
                        "pack_id",
                        "pack_version",
                        "packet_id",
                        "status",
                        "content_sha256",
                    )
                },
            )
        self.assertNotEqual(CALIBRATION_SEED, HOLDOUT_SEED)

        joint_values = calibration.integration_contract["parameter_registries"][
            "joint_fixture_evidence"
        ][0]["values"]
        self.assertEqual(
            set(joint_values["variant_preregistration"]),
            set(joint_values["fixture_variants"]),
        )
        self.assertEqual(joint_values["k3_path_targeting"], "forbidden")
        self.assertEqual(
            joint_values["variant_preregistration"]
            ["J03-belief-claim-lie-unobserved"]["driver"],
            "frozen-read-v2-claim-boundary-and-owner-scope",
        )
        with self.assertRaisesRegex(
            ContractViolation, "holdout fixture requires explicit authorization"
        ):
            create_resident_joint_fixture(mode=HOLDOUT_MODE)

    def test_fixture_has_eight_actors_and_source_bound_relation_edges(self) -> None:
        fixture = create_resident_joint_fixture()
        state = fixture.engine.state
        self.assertEqual(sorted(state["actors"]), [f"p{index:03d}" for index in range(8)])
        p007 = state["resident_relation"]["actors"]["p007"]["edges"]["p005"]
        self.assertGreater(
            p007["components"]["trust_by_domain:care_willingness"]["estimate_i64"],
            0,
        )
        self.assertLess(
            p007["components"]["trust_by_domain:route_information"]["estimate_i64"],
            0,
        )
        self.assertEqual(state["resident_relation"]["actors"]["p000"]["edges"], {})

    def test_relation_cooperation_enters_the_ordinary_selector(self) -> None:
        fixture = create_resident_joint_fixture()
        fixture.engine.advance(1)
        selected = next(
            event
            for event in fixture.engine.journal.events
            if event["kind"] == "candidate_selected"
            and event["actor_id"] == "p001"
            and event["tick"] == 1
        )
        self.assertEqual(
            selected["payload"]["candidate"]["signature"],
            "consume:food:acct:p001",
        )
        generated = next(
            event
            for event in fixture.engine.journal.events
            if event["kind"] == "candidates_generated"
            and event["actor_id"] == "p001"
            and event["tick"] == 1
        )
        self.assertIn(
            "cooperate-care-supply:p001:p005",
            [item["signature"] for item in generated["payload"]["candidates"]],
        )
        fixture.engine.advance(1)
        selected = next(
            event
            for event in fixture.engine.journal.events
            if event["kind"] == "candidate_selected"
            and event["actor_id"] == "p001"
            and event["tick"] == 2
        )
        self.assertEqual(
            selected["payload"]["candidate"]["signature"],
            "cooperate-care-supply:p001:p005",
        )
        transfer = next(
            event
            for event in fixture.engine.journal.events
            if event["kind"] == "resource_transferred"
            and event["actor_id"] == "p001"
            and event["payload"].get("operation_domain")
            == "relation_care_supply_cooperation"
        )
        self.assertEqual(transfer["payload"]["amount"], 1)

        remained = next(
            event
            for event in fixture.engine.journal.events
            if event["kind"] == "action_settled"
            and event["actor_id"] == "p000"
            and event["tick"] == 1
        )
        self.assertEqual(remained["payload"]["status"], "COMPLETED")
        self.assertTrue(
            any(
                event["kind"] == "resident_body_state_changed"
                and event["payload"]["actor_id"] == "p000"
                and event["tick"] == 1
                for event in fixture.engine.journal.events
            )
        )

    def test_joint_care_success_failure_domain_boundary_and_counterfactuals(self) -> None:
        fixture = create_resident_joint_fixture()
        engine = fixture.engine
        relation_actor = engine.state["resident_relation"]["actors"]["p007"]
        edge = relation_actor["edges"]["p005"]
        care_component = edge["components"]["trust_by_domain:care_willingness"]
        route_component = edge["components"]["trust_by_domain:route_information"]
        care_pack = engine.state["resident_relation"]["selected_packs"][
            PACK_KIND_CARE_ACTION_COST
        ]
        candidate = build_care_candidate(
            provider_actor_id="p007",
            target_actor_id="p005",
            provider_account_id="acct:p007",
            relation_event_id=care_component["last_event_id"],
            relation_component_key_value="trust_by_domain:care_willingness",
            relation_estimate_i64=care_component["estimate_i64"],
            care_pack=care_pack,
            known_context={
                "provider_location_id": "settlement",
                "target_location_id": "settlement",
                "target_alive": True,
                "target_injury_u64": 30,
                "target_last_rest_tick": 0,
                "current_tick": 1,
                "provider_basic_care_u64": 1,
                "provider_action_u64": 5,
                "provider_labor_u64": 5,
            },
        )
        self.assertIsNotNone(candidate)
        assert candidate is not None
        self.assertEqual(candidate["assessment"]["status"], "startable")
        self.assertGreater(care_component["estimate_i64"], 0)
        self.assertLess(route_component["estimate_i64"], 0)
        with self.assertRaisesRegex(ContractViolation, "care_willingness"):
            build_care_candidate(
                provider_actor_id="p007",
                target_actor_id="p005",
                provider_account_id="acct:p007",
                relation_event_id=route_component["last_event_id"],
                relation_component_key_value="trust_by_domain:route_information",
                relation_estimate_i64=route_component["estimate_i64"],
                care_pack=care_pack,
                known_context={
                    "provider_location_id": "settlement",
                    "target_location_id": "settlement",
                    "target_alive": True,
                    "target_injury_u64": 30,
                    "target_last_rest_tick": 0,
                    "current_tick": 1,
                    "provider_basic_care_u64": 1,
                    "provider_action_u64": 5,
                    "provider_labor_u64": 5,
                },
            )

        body_values = engine.state["resident_body"]["selected_pack"]["values"]
        common = {
            "seed": CALIBRATION_SEED,
            "provider_actor_id": "p007",
            "target_actor_id": "p005",
            "location_id": "settlement",
            "source_account_id": "acct:p007",
            "source_before_u64": 1,
            "destination_account_id": "sink:consumed",
            "destination_before_u64": 0,
            "provider_channels": {
                "fatigue_u64": 10,
                "injury_u64": 0,
                "pain_u64": 0,
            },
            "target_channels": {"injury_u64": 30, "pain_u64": 10},
            "body_operation_values": body_values["operation_deltas"],
            "body_channel_max_u64": body_values["channel_max_u64"],
            "care_pack": care_pack,
            "relation_event_id": care_component["last_event_id"],
        }
        completed = build_care_fact(tick=1, **common)
        failed = build_care_fact(tick=3, **common)
        self.assertEqual(completed["status"], "COMPLETED")
        self.assertEqual(failed["status"], "FAILED_RESCUE")
        self.assertEqual(completed["source_after_u64"], 0)
        self.assertEqual(failed["source_after_u64"], 0)
        self.assertEqual(completed["destination_after_u64"], 1)
        self.assertEqual(failed["destination_after_u64"], 1)
        self.assertLess(
            completed["target_channels_after"]["injury_u64"],
            completed["target_channels_before"]["injury_u64"],
        )
        self.assertEqual(
            failed["target_channels_after"], failed["target_channels_before"]
        )
        self.assertGreater(failed["provider_channels_after"]["injury_u64"], 0)
        self.assertEqual(
            tuple(
                item["counterfactual_id"]
                for item in relation_counterfactual_preregistration()
            ),
            RELATION_COUNTERFACTUAL_IDS,
        )

if __name__ == "__main__":
    unittest.main()
