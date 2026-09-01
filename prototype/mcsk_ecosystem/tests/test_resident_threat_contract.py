"""Packet 7A threat/contact/fear/coercion contract and counterfactuals."""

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
from mcsk_ecosystem.resident_body import CALIBRATION_MODE, HOLDOUT_MODE
from mcsk_ecosystem.resident_threat import (
    CONTACT_EVADED,
    CONTACT_HIT,
    DIMENSION_FEAR,
    EVENT_ATTRIBUTION_RECORDED,
    EVENT_CONTACT_RESOLVED,
    EVENT_EDGE_UPDATED,
    EVENT_INTERPRETATION_RECORDED,
    EVENT_OBSERVATION_RECORDED,
    EVENT_OPTIONS_GENERATED,
    EVENT_RESPONSE_SETTLED,
    PACK_KIND_CONTACT,
    PACK_KINDS,
    RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
    RESIDENT_THREAT_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
    RESIDENT_THREAT_CONTACT_FACT_SCHEMA_VERSION,
    THREAT_RESPONSE_OPTIONS,
    pack_ref,
    resolve_contact,
    validate_resident_threat_event,
)
from mcsk_ecosystem.resident_threat_fixture import (
    CALIBRATION_FIXTURE_ID,
    CALIBRATION_SEED,
    CAPABILITY_OBJECT_ID,
    HOLDOUT_FIXTURE_ID,
    HOLDOUT_SEED,
    create_resident_threat_fixture,
)


def _events(engine: EcosystemEngine, kind: str) -> list[dict]:
    return [event for event in engine.journal.export() if event["kind"] == kind]


def _m7a_transfers(engine: EcosystemEngine) -> list[dict]:
    return [
        event
        for event in _events(engine, "resource_transferred")
        if event["payload"].get("operation_domain", "").startswith("m7a_")
    ]


def _resource_total(state: dict, resource: str) -> int:
    return sum(
        account["balances"].get(resource, 0)
        for account in state["accounts"].values()
    )


def _advance_until(
    engine: EcosystemEngine, predicate, *, maximum_steps: int = 8
) -> None:
    for _ in range(maximum_steps):
        if predicate():
            return
        engine.advance(1)
    if not predicate():
        raise AssertionError("bounded threat fixture did not reach its named event")


class ResidentThreatContractTests(unittest.TestCase):
    """Share preregistered runtime traces across read-only assertions."""

    @classmethod
    def setUpClass(cls) -> None:
        fixture = create_resident_threat_fixture(mode=CALIBRATION_MODE)
        cls.config = deepcopy(fixture.engine.config)
        cls.root_events = fixture.engine.journal.export()
        cls.root_state = deepcopy(fixture.engine.state)

        cls.visible = EcosystemEngine.from_events(cls.config, cls.root_events)
        cls.visible.record_resident_threat_intent(
            issuer_actor_id="p005",
            target_actor_id="p001",
            wording_token="yield-one-food",
            resource="water",
            capability_object_id=CAPABILITY_OBJECT_ID,
        )
        _advance_until(
            cls.visible,
            lambda: any(
                event["payload"].get("operation_domain")
                == "m7a_resource_seizure"
                for event in _m7a_transfers(cls.visible)
            ),
        )

        cls.not_visible = EcosystemEngine.from_events(cls.config, cls.root_events)
        cls.not_visible.record_resident_threat_intent(
            issuer_actor_id="p005",
            target_actor_id="p001",
            wording_token="yield-one-food",
            capability_object_id=None,
        )
        cls.not_visible.advance(3)

        cls.escape = EcosystemEngine.from_events(cls.config, cls.root_events)
        cls.escape.record_resident_threat_intent(
            issuer_actor_id="p001",
            target_actor_id="p005",
            wording_token="escape-2",
        )
        cls.escape.advance(3)

        cls.compliance = EcosystemEngine.from_events(cls.config, cls.root_events)
        cls.compliance.advance(2)
        cls.compliance.record_resident_threat_intent(
            issuer_actor_id="p005",
            target_actor_id="p001",
            wording_token="compliance-3",
            resource="water",
            capability_object_id=CAPABILITY_OBJECT_ID,
        )
        _advance_until(
            cls.compliance,
            lambda: any(
                event["payload"]["response_kind"] == "comply"
                for event in _events(cls.compliance, EVENT_RESPONSE_SETTLED)
            ),
        )

        cls.recovery = EcosystemEngine.from_events(cls.config, cls.root_events)
        cls.recovery.record_resident_threat_intent(
            issuer_actor_id="p005",
            target_actor_id="p007",
            wording_token="yield-one-food",
            capability_object_id=CAPABILITY_OBJECT_ID,
        )
        cls.recovery.advance(5)

    def test_v11_v9_and_separate_calibration_holdout_packs_are_fail_closed(self) -> None:
        self.assertEqual(self.config["schema_version"], RESIDENT_THREAT_CONFIG_SCHEMA_VERSION)
        self.assertEqual(
            self.root_state["schema_version"],
            RESIDENT_THREAT_ECOSYSTEM_STATE_SCHEMA_VERSION,
        )
        self.assertTrue(
            all(
                event["schema_version"] == RESIDENT_THREAT_EVENT_SCHEMA_VERSION
                for event in self.visible.journal.export()
            )
        )
        contract = self.config["resident_threat"]
        self.assertEqual(contract["execution"]["mode"], CALIBRATION_MODE)
        self.assertEqual(
            contract["execution"]["fixture_set_id"],
            CALIBRATION_FIXTURE_ID,
        )
        self.assertEqual(contract["execution"]["seed"], CALIBRATION_SEED)
        for kind in PACK_KINDS:
            packs = contract["parameter_registries"][kind]["packs"]
            self.assertEqual(
                {pack["status"] for pack in packs},
                {
                    PARAMETER_STATUS_CALIBRATION_ONLY,
                    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
                },
            )
            self.assertEqual(
                {pack["preregistration"]["mode"] for pack in packs},
                {CALIBRATION_MODE, HOLDOUT_MODE},
            )
            by_mode = {
                pack["preregistration"]["mode"]: pack
                for pack in packs
            }
            calibration_preregistration = by_mode[CALIBRATION_MODE][
                "preregistration"
            ]
            holdout_preregistration = by_mode[HOLDOUT_MODE]["preregistration"]
            self.assertEqual(
                calibration_preregistration["fixture_set_id"],
                CALIBRATION_FIXTURE_ID,
            )
            self.assertEqual(
                holdout_preregistration["fixture_set_id"],
                HOLDOUT_FIXTURE_ID,
            )
            self.assertNotEqual(
                calibration_preregistration["fixture_set_id"],
                holdout_preregistration["fixture_set_id"],
            )
            self.assertEqual(calibration_preregistration["seeds"], [CALIBRATION_SEED])
            self.assertEqual(holdout_preregistration["seeds"], [HOLDOUT_SEED])
            self.assertTrue(
                set(calibration_preregistration["seeds"]).isdisjoint(
                    holdout_preregistration["seeds"]
                )
            )
            self.assertEqual(len({pack["content_sha256"] for pack in packs}), 2)
            for pack in packs:
                self.assertRegex(pack["content_sha256"], r"^[0-9a-f]{64}$")
                self.assertEqual(
                    set(pack_ref(pack)),
                    {"pack_kind", "pack_id", "pack_version", "packet_id"},
                )
                self.assertTrue(all(pack_ref(pack).values()))
            self.assertEqual(
                contract["execution"]["pack_refs"][kind],
                pack_ref(by_mode[CALIBRATION_MODE]),
            )
        with self.assertRaisesRegex(
            ContractViolation,
            "holdout fixture requires explicit authorization",
        ):
            create_resident_threat_fixture(mode=HOLDOUT_MODE)
        with self.assertRaises(ContractViolation):
            validate_resident_threat_event(
                EVENT_CONTACT_RESOLVED,
                {
                    "contact": {
                        "schema_version": RESIDENT_THREAT_CONTACT_FACT_SCHEMA_VERSION,
                        "outcome": CONTACT_EVADED,
                        "resource_transferred": False,
                        "injury_magnitude_u64": 1,
                    }
                },
            )
        with self.assertRaises(ContractViolation):
            validate_resident_threat_event(
                EVENT_RESPONSE_SETTLED,
                {"recognition_claimed": True},
            )

    def test_same_wording_capability_visibility_changes_only_private_interpretation(self) -> None:
        visible_signal = next(
            event
            for event in _events(self.visible, "signal_emitted")
            if "wording|yield-one-food" in event["payload"]["trace_tokens"]
        )
        hidden_signal = next(
            event
            for event in _events(self.not_visible, "signal_emitted")
            if "wording|yield-one-food" in event["payload"]["trace_tokens"]
        )
        self.assertEqual(
            visible_signal["payload"]["physical_form"],
            hidden_signal["payload"]["physical_form"],
        )
        self.assertIn("capability-visible|true", visible_signal["payload"]["trace_tokens"])
        self.assertIn("capability-visible|false", hidden_signal["payload"]["trace_tokens"])

        visible_interpretation = next(
            event["payload"]["interpretation"]
            for event in _events(self.visible, EVENT_INTERPRETATION_RECORDED)
            if event["actor_id"] == "p001"
        )
        hidden_interpretation = next(
            event["payload"]["interpretation"]
            for event in _events(self.not_visible, EVENT_INTERPRETATION_RECORDED)
            if event["actor_id"] == "p001"
        )
        self.assertTrue(visible_interpretation["capability_visible"])
        self.assertFalse(hidden_interpretation["capability_visible"])
        self.assertEqual(
            visible_interpretation["wording_token"],
            hidden_interpretation["wording_token"],
        )
        self.assertFalse(visible_interpretation["persistent_fear_written"])
        self.assertFalse(hidden_interpretation["persistent_fear_written"])
        for event in _events(self.visible, EVENT_EDGE_UPDATED):
            if event["payload"]["dimension"] == DIMENSION_FEAR:
                self.assertNotEqual(
                    event["payload"]["source_event_id"],
                    visible_signal["event_id"],
                )

    def test_private_options_and_observed_history_do_not_leak_to_remote_actor(self) -> None:
        option_event = next(
            event
            for event in _events(self.visible, EVENT_OPTIONS_GENERATED)
            if event["actor_id"] == "p001"
        )
        self.assertEqual(set(option_event["payload"]["options"]), set(THREAT_RESPONSE_OPTIONS))
        selected = next(
            event
            for event in _events(self.visible, "candidate_selected")
            if event["tick"] == 3 and event["actor_id"] == "p001"
        )
        signatures = {
            selected["payload"]["candidate"]["signature"],
            *selected["payload"]["unselected_signatures"],
        }
        self.assertIn("remain:observe-local", signatures)

        local = self.visible.resident_threat_read_projection(
            audience_actor_id="p001",
            presentation_profile="abstract-expanded",
        )
        remote = self.visible.resident_threat_read_projection(
            audience_actor_id="p003",
            presentation_profile="abstract-expanded",
        )
        self.assertTrue(local["directed_components"])
        self.assertEqual(remote["directed_components"], [])
        self.assertEqual(remote["evidence"], [])
        self.assertIsNone(local["public_reputation"])
        self.assertIsNone(remote["public_reputation"])
        self.assertIsNone(remote["recognition"])

    def test_flee_candidate_and_evaded_contact_have_zero_body_resource_effect(self) -> None:
        generated = next(
            event
            for event in _events(self.escape, "candidates_generated")
            if event["actor_id"] == "p005"
            and any(
                signature.startswith("m7a:response:flee:")
                for signature in event["payload"][
                    "candidate_physical_commitments"
                ]
            )
        )
        flee_signature = next(
            signature
            for signature in generated["payload"][
                "candidate_physical_commitments"
            ]
            if signature.startswith("m7a:response:flee:")
        )
        feasibility = next(
            event
            for event in _events(self.escape, "candidate_feasibility_assessed")
            if event["actor_id"] == "p005"
            and flee_signature in event["payload"]["assessments"]
        )
        self.assertEqual(
            generated["payload"]["candidate_physical_commitments"][
                flee_signature
            ]["operation"],
            "move",
        )
        self.assertEqual(
            feasibility["payload"]["assessments"][flee_signature]["status"],
            "startable",
        )

        before_state_hash = sha256_json(self.escape.state)
        before_journal = self.escape.journal.canonical_bytes()
        contact_pack = self.escape.state["resident_threat"]["selected_packs"][
            PACK_KIND_CONTACT
        ]
        contacts = [
            resolve_contact(
                seed=self.escape.config["seed"],
                tick=3 + index,
                attacker_actor_id="p001",
                target_actor_id="p005",
                action_event_id=f"counterfactual:flee:{index}",
                intent_id="counterfactual:flee",
                contact_pack=contact_pack,
                forced_outcome=CONTACT_EVADED,
            )
            for index in range(2)
        ]
        self.assertTrue(
            all(
                contact["outcome"] == CONTACT_EVADED
                and contact["injury_magnitude_u64"] == 0
                and contact["resource_transferred"] is False
                for contact in contacts
            )
        )
        self.assertEqual(sha256_json(self.escape.state), before_state_hash)
        self.assertEqual(self.escape.journal.canonical_bytes(), before_journal)

    def test_hit_body_exposure_and_later_seizure_are_separate_and_conserving(self) -> None:
        contact_event = next(
            event
            for event in _events(self.visible, EVENT_CONTACT_RESOLVED)
            if event["payload"]["contact"]["outcome"] == CONTACT_HIT
        )
        contact = contact_event["payload"]["contact"]
        self.assertFalse(contact["resource_transferred"])
        exposure = next(
            event
            for event in _events(self.visible, "resident_body_exposure_recorded")
            if contact_event["event_id"] in event["parent_event_ids"]
        )
        self.assertEqual(exposure["payload"]["magnitude_u64"], contact["injury_magnitude_u64"])
        transition = next(
            event
            for event in _events(self.visible, "resident_body_state_changed")
            if event["payload"]["actor_id"] == "p001"
            and exposure["event_id"] in event["parent_event_ids"]
        )
        self.assertEqual(
            transition["payload"]["after_channels"]["injury_u64"]
            - transition["payload"]["before_channels"]["injury_u64"],
            contact["injury_magnitude_u64"],
        )
        seizure = next(
            event
            for event in _m7a_transfers(self.visible)
            if event["payload"]["operation_domain"] == "m7a_resource_seizure"
        )
        self.assertGreater(seizure["tick"], contact_event["tick"])
        self.assertEqual(seizure["payload"]["amount"], 1)
        self.assertEqual(
            _resource_total(self.visible.state, "water"),
            _resource_total(self.root_state, "water"),
        )

    def test_injury_recovers_only_after_settled_rest_and_basic_care(self) -> None:
        contact_event = next(
            event
            for event in _events(self.recovery, EVENT_CONTACT_RESOLVED)
            if event["payload"]["contact"]["target_actor_id"] == "p007"
            and event["payload"]["contact"]["outcome"] == CONTACT_HIT
        )
        rest = next(
            event
            for event in _events(self.recovery, "resident_body_support_applied")
            if event["actor_id"] == "p007" and event["payload"]["support_kind"] == "rest"
        )
        care = next(
            event
            for event in _events(self.recovery, "resource_transferred")
            if event["actor_id"] == "p007"
            and event["payload"].get("operation_domain") == "body_basic_care"
        )
        self.assertEqual(
            (rest["tick"], care["tick"]),
            (contact_event["tick"] + 1, contact_event["tick"] + 2),
        )
        exposure = next(
            event
            for event in _events(self.recovery, "resident_body_exposure_recorded")
            if contact_event["event_id"] in event["parent_event_ids"]
        )
        transitions = [
            event
            for event in _events(self.recovery, "resident_body_state_changed")
            if event["payload"]["actor_id"] == "p007"
        ]
        contact_transition = next(
            event
            for event in transitions
            if exposure["event_id"] in event["parent_event_ids"]
        )
        rest_transition = next(
            event
            for event in transitions
            if rest["event_id"] in event["parent_event_ids"]
        )
        care_transition = next(
            event
            for event in transitions
            if care["event_id"] in event["parent_event_ids"]
        )
        operation_deltas = self.recovery.state["resident_body"]["selected_pack"][
            "values"
        ]["operation_deltas"]
        channel_max = self.recovery.state["resident_body"]["selected_pack"][
            "values"
        ]["channel_max_u64"]
        injury_magnitude = contact_event["payload"]["contact"][
            "injury_magnitude_u64"
        ]
        self.assertEqual(
            contact_transition["payload"]["after_channels"]["injury_u64"],
            min(
                channel_max,
                contact_transition["payload"]["before_channels"]["injury_u64"]
                + injury_magnitude,
            ),
        )
        self.assertEqual(
            contact_transition["payload"]["after_channels"]["pain_u64"],
            min(
                channel_max,
                contact_transition["payload"]["before_channels"]["pain_u64"]
                + injury_magnitude
                * operation_deltas["injury_pain_gain_per_unit_u64"],
            ),
        )
        self.assertEqual(
            rest_transition["payload"]["after_channels"]["injury_u64"],
            rest_transition["payload"]["before_channels"]["injury_u64"],
        )
        self.assertEqual(
            rest_transition["payload"]["after_channels"]["pain_u64"],
            max(
                0,
                rest_transition["payload"]["before_channels"]["pain_u64"]
                - operation_deltas["rest_pain_recovery_u64"],
            ),
        )
        self.assertEqual(
            care_transition["payload"]["support_before"]["last_rest_tick"],
            care["tick"] - 1,
        )
        self.assertEqual(
            care_transition["payload"]["after_channels"]["injury_u64"],
            max(
                0,
                care_transition["payload"]["before_channels"]["injury_u64"]
                - operation_deltas["care_injury_recovery_u64"],
            ),
        )
        self.assertEqual(
            care_transition["payload"]["after_channels"]["pain_u64"],
            max(
                0,
                care_transition["payload"]["before_channels"]["pain_u64"]
                - operation_deltas["care_pain_recovery_u64"],
            ),
        )
        body = self.recovery.state["resident_body"]["actors"]["p007"]
        self.assertEqual(
            body["channels"]["injury_u64"],
            care_transition["payload"]["after_channels"]["injury_u64"],
        )
        self.assertEqual(
            body["channels"]["pain_u64"],
            care_transition["payload"]["after_channels"]["pain_u64"],
        )
        self.assertEqual(body["support"]["last_rest_tick"], rest["tick"])
        self.assertEqual(body["support"]["last_rest_event_id"], rest["event_id"])
        self.assertEqual(body["support"]["last_care_tick"], care["tick"])
        self.assertEqual(body["support"]["last_care_event_id"], care["event_id"])

    def test_coerced_compliance_transfers_resource_without_recognition(self) -> None:
        response = next(
            event
            for event in _events(self.compliance, EVENT_RESPONSE_SETTLED)
            if event["payload"]["response_kind"] == "comply"
        )
        self.assertFalse(response["payload"]["recognition_claimed"])
        transfer = next(
            event
            for event in _m7a_transfers(self.compliance)
            if event["payload"]["operation_domain"] == "m7a_coerced_compliance"
        )
        self.assertEqual(transfer["payload"]["source_account_id"], "acct:p001")
        self.assertEqual(transfer["payload"]["destination_account_id"], "acct:p005")
        contact = next(
            event["payload"]["contact"]
            for event in _events(self.compliance, EVENT_CONTACT_RESOLVED)
        )
        self.assertEqual(contact["outcome"], CONTACT_EVADED)
        read = self.compliance.resident_threat_read_projection(
            audience_actor_id="p001",
            presentation_profile="abstract-expanded",
        )
        self.assertIsNone(read["recognition"])
        self.assertIsNone(read["public_reputation"])

    def test_replay_and_display_profile_do_not_change_state_or_next_trajectory(self) -> None:
        exported = self.visible.journal.export()
        replayed = EcosystemEngine.from_events(self.config, exported)
        self.assertEqual(sha256_json(replayed.state), sha256_json(self.visible.state))
        self.assertEqual(replayed.journal.export(), exported)

        minimal = EcosystemEngine.from_events(self.config, exported)
        expanded = EcosystemEngine.from_events(self.config, exported)
        before_hash = sha256_json(minimal.state)
        before_events = minimal.journal.export()
        minimal_read = minimal.resident_threat_read_projection(
            audience_actor_id="p001",
            presentation_profile="abstract-minimal",
        )
        expanded_read = expanded.resident_threat_read_projection(
            audience_actor_id="p001",
            presentation_profile="abstract-expanded",
        )
        self.assertEqual(
            {item["outcome"] for item in minimal_read["evidence"]},
            {"adverse-social-contact"},
        )
        self.assertTrue(expanded_read["evidence"])
        self.assertEqual(
            {item["outcome"] for item in expanded_read["evidence"]},
            {CONTACT_HIT},
        )
        self.assertEqual(sha256_json(minimal.state), before_hash)
        self.assertEqual(sha256_json(expanded.state), before_hash)
        self.assertEqual(minimal.journal.export(), before_events)
        self.assertEqual(expanded.journal.export(), before_events)

        minimal.advance(1)
        expanded.advance(1)
        self.assertEqual(minimal.journal.export(), expanded.journal.export())
        self.assertEqual(sha256_json(minimal.state), sha256_json(expanded.state))

    def test_observation_attribution_chain_is_private_and_source_bound(self) -> None:
        contact_event = next(
            event
            for event in _events(self.visible, EVENT_CONTACT_RESOLVED)
            if event["payload"]["contact"]["outcome"] == CONTACT_HIT
        )
        observation = next(
            event
            for event in _events(self.visible, EVENT_OBSERVATION_RECORDED)
            if event["actor_id"] == "p001"
        )
        attribution = next(
            event
            for event in _events(self.visible, EVENT_ATTRIBUTION_RECORDED)
            if event["actor_id"] == "p001"
            and event["payload"]["attribution"]["dimension"] == DIMENSION_FEAR
        )
        edge = next(
            event
            for event in _events(self.visible, EVENT_EDGE_UPDATED)
            if event["actor_id"] == "p001"
            and event["payload"]["dimension"] == DIMENSION_FEAR
        )
        self.assertEqual(observation["scope"], "private")
        self.assertEqual(observation["owner_actor_id"], "p001")
        self.assertEqual(
            observation["payload"]["observation"]["source_event_id"],
            contact_event["event_id"],
        )
        self.assertEqual(attribution["parent_event_ids"], [observation["event_id"]])
        self.assertEqual(edge["parent_event_ids"], [attribution["event_id"]])
        self.assertEqual(edge["payload"]["source_event_id"], contact_event["event_id"])


if __name__ == "__main__":
    unittest.main()
