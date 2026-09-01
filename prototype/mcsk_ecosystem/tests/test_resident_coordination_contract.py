from __future__ import annotations

import unittest
from copy import deepcopy

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.resident_coordination import (
    PACK_KINDS,
    PACK_KIND_CERTIFICATE_WINDOW,
    RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
    build_coordination_read_projection,
    resolve_resident_coordination_packs,
)
from mcsk_ecosystem.resident_coordination_fixture import (
    COORDINATION_COUNTERFACTUAL_IDS,
    FOUR_RESIDENT_RECIPIENT_ACTOR_IDS,
    coordination_counterfactual_preregistration,
    create_resident_coordination_fixture,
    record_four_resident_two_round_evidence,
)
from mcsk_ecosystem.resident_parent_fixture import create_resident_parent_fixture
from mcsk_ecosystem.resident_joint_fixture import _seed_joint_relation_evidence
from mcsk_ecosystem.resident_relation import SOURCE_DIRECT_INTERACTION
from mcsk_ecosystem.resident_threat import (
    EVENT_CONTACT_RESOLVED as THREAT_CONTACT_RESOLVED,
    EVENT_RESPONSE_SETTLED as THREAT_RESPONSE_SETTLED,
)
from mcsk_ecosystem.resident_threat_fixture import CAPABILITY_OBJECT_ID


def _event(
    engine, *, kind: str, actor_id: str | None = None, tick: int | None = None
):
    matches = [
        event
        for event in engine.journal.export()
        if event["kind"] == kind
        and (actor_id is None or event["actor_id"] == actor_id)
        and (tick is None or event["tick"] == tick)
    ]
    if not matches:
        raise AssertionError(f"missing {kind} for {actor_id} at {tick}")
    return matches[-1]


def _carrier(engine):
    return next(
        event
        for event in engine.journal.export()
        if event["kind"] == "physical_object_seeded"
        and event["payload"]["object"]["object_id"]
        == "object:carved-keepsake"
    )


def _physical_commitment(engine) -> str:
    state = engine.state
    return sha256_json(
        {
            "actors": state["actors"],
            "accounts": state["accounts"],
            "resident_body_actors": state["resident_body"]["actors"],
        }
    )


def _record_actual_parent_two_rounds():
    engine = create_resident_parent_fixture().engine
    _seed_joint_relation_evidence(engine)
    engine.record_resident_threat_intent(
        issuer_actor_id="p005",
        target_actor_id="p001",
        wording_token="yield-one-food",
        capability_object_id=CAPABILITY_OBJECT_ID,
    )
    engine.advance(4)
    m7a_candidates = [
        event
        for event in engine.journal.export()
        if (
            event["kind"] == THREAT_CONTACT_RESOLVED
            and "p001" in event["payload"].get("observer_actor_ids", [])
        )
        or (
            event["kind"] == THREAT_RESPONSE_SETTLED
            and "p001"
            in {
                event["payload"].get("issuer_actor_id"),
                event["payload"].get("target_actor_id"),
            }
        )
    ]
    if not m7a_candidates:
        raise AssertionError("actual parent fixture produced no p001-visible M7A fact")
    coordination_count_before = len(
        [
            event
            for event in engine.journal.export()
            if event["kind"].startswith("resident_coordination")
        ]
    )
    rounds = record_four_resident_two_round_evidence(
        engine,
        proposal_id_prefix="proposal:parent-joint-test",
        m7a_evidence_event_ids_by_actor={
            "p001": (m7a_candidates[-1]["event_id"],)
        },
    )
    coordination_count_after = len(
        [
            event
            for event in engine.journal.export()
            if event["kind"].startswith("resident_coordination")
        ]
    )
    return engine, rounds, coordination_count_after - coordination_count_before


class ResidentCoordinationContractTests(unittest.TestCase):
    def test_v12_is_opt_in_with_four_packs_and_no_group_actor(self) -> None:
        engine = create_resident_coordination_fixture().engine
        self.assertEqual(engine.config["schema_version"], "mcsk-ecosystem-config-v12")
        self.assertEqual(engine.state["schema_version"], "mcsk-ecosystem-state-v12")
        self.assertEqual(
            engine.journal.event_schema_version,
            RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
        )
        packs = resolve_resident_coordination_packs(
            engine.config["resident_coordination"]
        )
        self.assertEqual(set(packs), set(PACK_KINDS))
        self.assertTrue(
            all(
                {
                    pack["status"]
                    for pack in registry["packs"]
                }
                == {"CALIBRATION_ONLY", "PROPOSED_FOR_HOLDOUT"}
                for registry in engine.config["resident_coordination"][
                    "parameter_registries"
                ].values()
            )
        )
        self.assertNotIn("groups", engine.state["resident_coordination"])
        self.assertNotIn("leaders", engine.state["resident_coordination"])
        self.assertEqual(
            tuple(
                item["counterfactual_id"]
                for item in coordination_counterfactual_preregistration()
            ),
            COORDINATION_COUNTERFACTUAL_IDS,
        )

    def test_four_people_each_receive_interpret_respond_and_invest_ordinary_time(
        self,
    ) -> None:
        engine = create_resident_coordination_fixture().engine
        engine.advance(4)
        carrier = next(
            event
            for event in engine.journal.export()
            if event["kind"] == "physical_object_seeded"
            and event["payload"]["object"]["object_id"]
            == "object:carved-keepsake"
        )
        proposer_action = _event(
            engine, kind="action_settled", actor_id="p004", tick=4
        )
        p004_seed = next(
            event
            for event in engine.journal.export()
            if event["kind"] == "physical_actor_seeded"
            and event["payload"]["actor"]["actor_id"] == "p004"
        )
        relation_chain = engine.record_resident_relation_evidence(
            owner_actor_id="p005",
            target_actor_id="p004",
            evidence_event_ids=(p004_seed["event_id"],),
            stage=SOURCE_DIRECT_INTERACTION,
            root_source_id="m7b-root:p005-p004",
            observed_outcome="p004 arrived before proposing",
            dimension="trust_by_domain",
            domain="resource_followthrough",
            outcome_code="success",
            interpretation="p005 privately expects concrete followthrough",
        )
        before_locations = {
            actor_id: engine.state["actors"][actor_id]["location_id"]
            for actor_id in (*FOUR_RESIDENT_RECIPIENT_ACTOR_IDS, "p004")
        }
        physical_before_proposal = _physical_commitment(engine)
        proposal = engine.record_coordination_proposal(
            proposer_actor_id="p004",
            proposal_id="proposal:settlement-care:1",
            domain="settlement-care",
            presentation_kind="ritual",
            recipient_actor_ids=FOUR_RESIDENT_RECIPIENT_ACTOR_IDS,
            requested_operations=("remain", "move"),
            carrier_event_id=carrier["event_id"],
            source_event_ids=(proposer_action["event_id"],),
            claim_text="Meet by the keepsake and contribute one ordinary action.",
            success_observables=("four-distinct-settled-actions",),
            failure_observables=("fewer-than-four-settled-actions",),
        )
        self.assertEqual(physical_before_proposal, _physical_commitment(engine))
        self.assertEqual(
            before_locations,
            {
                actor_id: engine.state["actors"][actor_id]["location_id"]
                for actor_id in before_locations
            },
        )

        engine.advance(1)
        physical_before_person_evidence = _physical_commitment(engine)
        before_invalid = engine.journal.canonical_bytes()
        with self.assertRaises(ContractViolation):
            engine.record_coordination_response(
                recipient_actor_id="p003",
                proposal_event_id=proposal["event_id"],
                delivery_event_id=carrier["event_id"],
                response_world_evidence_event_id=_event(
                    engine, kind="action_settled", actor_id="p003", tick=5
                )["event_id"],
                response_kind="accept",
                interpretation_code="not-a-recipient",
                public_commitment="invalid",
            )
        with self.assertRaises(ContractViolation):
            engine.record_coordination_participation(
                participant_actor_id="p005",
                proposal_event_id=proposal["event_id"],
                ordinary_action_settlement_event_id=_event(
                    engine, kind="action_settled", actor_id="p005", tick=4
                )["event_id"],
                ordinary_fact_event_ids=(),
            )
        p005_belief_head = _event(
            engine, kind="belief_updated", actor_id="p005", tick=5
        )
        with self.assertRaises(ContractViolation):
            engine.record_coordination_response(
                recipient_actor_id="p006",
                proposal_event_id=proposal["event_id"],
                delivery_event_id=carrier["event_id"],
                response_world_evidence_event_id=_event(
                    engine, kind="action_settled", actor_id="p006", tick=5
                )["event_id"],
                response_kind="accept",
                interpretation_code="cross-owner-private-head",
                public_commitment="invalid",
                belief_head_event_ids=(p005_belief_head["event_id"],),
            )
        with self.assertRaises(ContractViolation):
            engine.record_coordination_response(
                recipient_actor_id="p006",
                proposal_event_id=proposal["event_id"],
                delivery_event_id=carrier["event_id"],
                response_world_evidence_event_id=_event(
                    engine, kind="action_settled", actor_id="p006", tick=5
                )["event_id"],
                response_kind="accept",
                interpretation_code="unversioned-m7a",
                public_commitment="invalid",
                m7a_evidence_event_ids=(proposer_action["event_id"],),
            )
        self.assertEqual(before_invalid, engine.journal.canonical_bytes())

        response_kinds = {
            actor_id: "refuse" if actor_id == "p001" else "accept"
            for actor_id in FOUR_RESIDENT_RECIPIENT_ACTOR_IDS
        }
        chains = {}
        for actor_id, response_kind in response_kinds.items():
            action = _event(
                engine, kind="action_settled", actor_id=actor_id, tick=5
            )
            chains[actor_id] = engine.record_coordination_response(
                recipient_actor_id=actor_id,
                proposal_event_id=proposal["event_id"],
                delivery_event_id=carrier["event_id"],
                response_world_evidence_event_id=action["event_id"],
                response_kind=response_kind,
                interpretation_code=f"private-{response_kind}",
                public_commitment=f"{actor_id}:{response_kind}",
                forced_presence_only=actor_id == "p001",
                belief_head_event_ids=(
                    (p005_belief_head["event_id"],) if actor_id == "p005" else ()
                ),
                relation_head_event_ids=(
                    (relation_chain["edge_event"]["event_id"],)
                    if actor_id == "p005"
                    else ()
                ),
            )

        participations = []
        for actor_id in FOUR_RESIDENT_RECIPIENT_ACTOR_IDS:
            action = _event(
                engine, kind="action_settled", actor_id=actor_id, tick=5
            )
            participations.append(
                engine.record_coordination_participation(
                    participant_actor_id=actor_id,
                    proposal_event_id=proposal["event_id"],
                    ordinary_action_settlement_event_id=action["event_id"],
                    ordinary_fact_event_ids=(),
                    cost_kind="main-action-time",
                )
            )
        engine.record_affiliation_claim(
            actor_id="p005",
            proposal_event_id=proposal["event_id"],
            transition="join_claim",
            world_evidence_event_id=_event(
                engine, kind="action_settled", actor_id="p005", tick=5
            )["event_id"],
            claim_text="I join this local coordination.",
        )
        engine.record_affiliation_claim(
            actor_id="p001",
            proposal_event_id=proposal["event_id"],
            transition="remain_outside",
            world_evidence_event_id=_event(
                engine, kind="action_settled", actor_id="p001", tick=5
            )["event_id"],
            claim_text="I remain outside.",
        )
        engine.record_coordination_outcome(
            proposer_actor_id="p004",
            proposal_event_id=proposal["event_id"],
            outcome_kind="completed",
            participation_event_ids=tuple(
                event["event_id"] for event in participations
            ),
            world_evidence_event_ids=(
                _event(
                    engine, kind="action_settled", actor_id="p004", tick=5
                )["event_id"],
            ),
            claim_text="The ordinary coordination completed.",
        )

        self.assertTrue(chains["p001"]["reception_event"]["payload"]["forced_presence_only"])
        self.assertEqual(
            chains["p001"]["response_record_event"]["payload"]["response_kind"],
            "refuse",
        )
        self.assertEqual(set(chains), set(FOUR_RESIDENT_RECIPIENT_ACTOR_IDS))
        self.assertEqual(
            {
                chain["reception_event"]["actor_id"]
                for chain in chains.values()
            },
            set(FOUR_RESIDENT_RECIPIENT_ACTOR_IDS),
        )
        self.assertEqual(
            {
                chain["interpretation_event"]["owner_actor_id"]
                for chain in chains.values()
            },
            set(FOUR_RESIDENT_RECIPIENT_ACTOR_IDS),
        )
        self.assertEqual(
            {event["actor_id"] for event in participations},
            set(FOUR_RESIDENT_RECIPIENT_ACTOR_IDS),
        )
        self.assertTrue(
            all(
                event["payload"]["cost_kind"] == "main-action-time"
                for event in participations
            )
        )
        self.assertEqual(
            physical_before_person_evidence, _physical_commitment(engine)
        )
        self.assertEqual(
            before_locations,
            {
                actor_id: engine.state["actors"][actor_id]["location_id"]
                for actor_id in before_locations
            },
        )
        self.assertNotIn("groups", engine.state["resident_coordination"])
        self.assertNotIn("leaders", engine.state["resident_coordination"])
        self.assertNotIn("memberships", engine.state["resident_coordination"])

    def test_repeat_certificates_ablation_exit_competition_and_replay_are_read_only(
        self,
    ) -> None:
        fixture = create_resident_coordination_fixture()
        engine = fixture.engine
        engine.advance(4)
        first, second = record_four_resident_two_round_evidence(engine)
        self.assertEqual(engine.current_tick, 7)
        for round_evidence in (first, second):
            self.assertEqual(
                set(round_evidence.response_chains),
                set(FOUR_RESIDENT_RECIPIENT_ACTOR_IDS),
            )
            self.assertEqual(
                {event["actor_id"] for event in round_evidence.participation_events},
                set(FOUR_RESIDENT_RECIPIENT_ACTOR_IDS),
            )
            self.assertEqual(
                round_evidence.non_coordination_hash_before_proposal,
                round_evidence.non_coordination_hash_after_proposal,
            )
            self.assertEqual(
                round_evidence.non_coordination_hash_before_person_evidence,
                round_evidence.non_coordination_hash_after_response_evidence,
            )
            self.assertEqual(
                round_evidence.non_coordination_hash_before_participation_evidence,
                round_evidence.non_coordination_hash_after_person_evidence,
            )
            self.assertEqual(round_evidence.participation_wait_ticks, 0)
            self.assertEqual(
                round_evidence.participation_completion_tick,
                round_evidence.action_tick,
            )
            self.assertEqual(
                round_evidence.outcome_event["payload"]["outcome_kind"],
                "completed",
            )

        same_seed_journal = engine.journal.canonical_bytes()
        same_seed_state_hash = engine.reducer.snapshot_hash()
        repeat_engine = create_resident_coordination_fixture().engine
        repeat_engine.advance(4)
        record_four_resident_two_round_evidence(repeat_engine)
        self.assertEqual(same_seed_journal, repeat_engine.journal.canonical_bytes())
        self.assertEqual(same_seed_state_hash, repeat_engine.reducer.snapshot_hash())

        parent_engine, parent_rounds, parent_coordination_delta = (
            _record_actual_parent_two_rounds()
        )
        self.assertEqual(parent_engine.current_tick, 7)
        self.assertEqual(parent_coordination_delta, 44)
        self.assertEqual(
            [item.participation_wait_ticks for item in parent_rounds], [0, 0]
        )
        parent_first, parent_second = parent_rounds
        self.assertEqual(
            parent_first.response_action_events["p005"]["payload"]["status"],
            "COMPLETED",
        )
        self.assertEqual(
            parent_first.response_action_events["p005"]["payload"]["reason"],
            "physical-preconditions-met",
        )
        self.assertEqual(
            parent_first.participation_settlement_events["p005"]["tick"], 5
        )
        self.assertEqual(
            parent_first.participation_settlement_events["p005"]["payload"][
                "status"
            ],
            "COMPLETED",
        )
        self.assertEqual(
            parent_first.response_action_events["p005"]["event_id"],
            parent_first.participation_settlement_events["p005"]["event_id"],
        )
        self.assertEqual(parent_second.participation_completion_tick, 7)
        parent_events = parent_engine.journal.export()
        for round_evidence in parent_rounds:
            self.assertEqual(len(round_evidence.participation_events), 4)
            self.assertEqual(
                round_evidence.non_coordination_hash_before_person_evidence,
                round_evidence.non_coordination_hash_after_response_evidence,
            )
            self.assertEqual(
                round_evidence.non_coordination_hash_before_participation_evidence,
                round_evidence.non_coordination_hash_after_person_evidence,
            )
            for actor_id in FOUR_RESIDENT_RECIPIENT_ACTOR_IDS:
                later_actions = [
                    event
                    for event in parent_events
                    if event["kind"] == "action_settled"
                    and event["actor_id"] == actor_id
                    and event["sequence"]
                    > round_evidence.proposal_event["sequence"]
                ]
                completed_actions = [
                    event
                    for event in later_actions
                    if event["payload"].get("status") == "COMPLETED"
                ]
                self.assertEqual(
                    round_evidence.response_action_events[actor_id]["event_id"],
                    later_actions[0]["event_id"],
                )
                self.assertEqual(
                    round_evidence.participation_settlement_events[actor_id][
                        "event_id"
                    ],
                    completed_actions[0]["event_id"],
                )
        self.assertEqual(
            parent_first.non_coordination_hash_after_response_evidence,
            parent_first.non_coordination_hash_before_participation_evidence,
        )
        self.assertTrue(
            parent_first.response_chains["p001"]["interpretation_event"][
                "payload"
            ]["m7a_evidence_adapter_records"]
        )
        parent_replay = EcosystemEngine.from_events(
            parent_engine.config, parent_events
        )
        self.assertEqual(
            parent_engine.reducer.snapshot_hash(), parent_replay.reducer.snapshot_hash()
        )
        self.assertEqual(
            parent_engine.journal.canonical_bytes(),
            parent_replay.journal.canonical_bytes(),
        )

        engine.advance(1)
        exit_event = engine.record_affiliation_claim(
            actor_id="p005",
            proposal_event_id=second.proposal_event["event_id"],
            transition="exit_claim",
            world_evidence_event_id=_event(
                engine,
                kind="action_settled",
                actor_id="p005",
                tick=engine.current_tick,
            )["event_id"],
            claim_text="p005 exits without being moved by the claim.",
        )
        self.assertEqual(exit_event["payload"]["transition"], "exit_claim")

        accounts_before = deepcopy(engine.state["accounts"])
        bodies_before = deepcopy(engine.state["resident_body"]["actors"])
        population_before = sorted(engine.state["actors"])
        supported_state_before = engine.reducer.snapshot_hash()
        supported_projection = engine.resident_coordination_read_projection(
            audience_actor_id="p005"
        )
        self.assertEqual(supported_state_before, engine.reducer.snapshot_hash())
        supported_leadership = next(
            item
            for item in supported_projection["certificates"]["local_leadership"]
            if "proposer:p004" in item["scope_ref"]
        )
        self.assertEqual(supported_leadership["status"], "SUPPORTED")
        self.assertEqual(
            supported_leadership["findings"]["responder_actor_ids"],
            sorted(FOUR_RESIDENT_RECIPIENT_ACTOR_IDS),
        )
        self.assertEqual(
            supported_leadership["findings"]["contributor_actor_ids"],
            sorted(FOUR_RESIDENT_RECIPIENT_ACTOR_IDS),
        )
        self.assertEqual(
            supported_leadership["findings"]["settled_outcome_count"], 2
        )
        supported_boundary = next(
            item
            for item in supported_projection["certificates"][
                "coordination_boundary"
            ]
            if "proposer:p004" in item["scope_ref"]
        )
        self.assertEqual(supported_boundary["status"], "SUPPORTED")
        ritual_certificates = [
            item
            for item in supported_projection["certificates"][
                "public_ritual_evidence"
            ]
            if item["scope_ref"].startswith("proposal:proposal:four-resident-evidence")
        ]
        self.assertEqual(len(ritual_certificates), 2)
        self.assertTrue(
            all(item["status"] == "SUPPORTED" for item in ritual_certificates)
        )
        self.assertTrue(
            all(
                item["findings"]["belief_or_supernatural_effect_inferred"] is False
                for item in ritual_certificates
            )
        )

        competitor = engine.record_coordination_proposal(
            proposer_actor_id="p005",
            proposal_id="proposal:settlement-care:competitor",
            domain="settlement-care",
            presentation_kind="ordinary",
            recipient_actor_ids=("p001", "p004", "p006"),
            requested_operations=("remain",),
            carrier_event_id=_carrier(engine)["event_id"],
            source_event_ids=(
                _event(
                    engine,
                    kind="action_settled",
                    actor_id="p005",
                    tick=engine.current_tick,
                )["event_id"],
            ),
            claim_text="A competing local proposal.",
            success_observables=("one-settled-action",),
            failure_observables=("no-settled-action",),
        )
        self.assertEqual(
            competitor["payload"]["proposal"]["proposer_actor_id"], "p005"
        )
        self.assertEqual(accounts_before, engine.state["accounts"])
        self.assertEqual(bodies_before, engine.state["resident_body"]["actors"])
        self.assertEqual(population_before, sorted(engine.state["actors"]))

        journal_before = engine.journal.canonical_bytes()
        state_before = sha256_json(engine.state)

        projection = engine.resident_coordination_read_projection(
            audience_actor_id="p005"
        )
        state_after_projection = sha256_json(engine.state)
        leadership = next(
            item
            for item in projection["certificates"]["local_leadership"]
            if "proposer:p004" in item["scope_ref"]
        )
        legitimacy = next(
            item
            for item in projection["certificates"]["local_legitimacy"]
            if "proposer:p004" in item["scope_ref"]
        )
        self.assertEqual(leadership["status"], "CONTESTED")
        self.assertEqual(legitimacy["status"], "CONTESTED")
        self.assertEqual(
            legitimacy["findings"]["actual_compliance_evidence"]["status"],
            "SUPPORTED",
        )
        self.assertEqual(
            legitimacy["findings"]["normative_acceptance_evidence"]["status"],
            "CONTESTED",
        )
        self.assertNotIn("score", legitimacy)
        self.assertTrue(
            all(
                item["authorization_effect"] == "none"
                for values in projection["certificates"].values()
                for item in values
            )
        )
        event_by_id = {
            event["event_id"]: event for event in engine.journal.export()
        }
        self.assertTrue(
            all(
                event_by_id[event_id]["scope"] != "private"
                for values in projection["certificates"].values()
                for item in values
                for event_id in item["evidence_event_ids"]
            )
        )

        renamed = engine.resident_coordination_read_projection(
            audience_actor_id="p005",
            label_overrides={
                "local_leadership": "sacred-order-priest-title",
                "local_legitimacy": "renamed-legitimacy",
            },
        )
        state_after_rename = sha256_json(engine.state)
        disabled = engine.resident_coordination_read_projection(
            audience_actor_id="p005", recognizer_enabled=False
        )
        state_after_disable = sha256_json(engine.state)
        self.assertTrue(disabled["input_integrity"]["read_only_verified"])
        self.assertTrue(
            all(
                item["status"] == "INCONCLUSIVE"
                and item["authorization_effect"] == "none"
                for values in disabled["certificates"].values()
                for item in values
            )
        )
        self.assertEqual(
            [item["status"] for item in projection["certificates"]["local_leadership"]],
            [item["status"] for item in renamed["certificates"]["local_leadership"]],
        )
        self.assertEqual(journal_before, engine.journal.canonical_bytes())
        self.assertEqual(
            {state_before, state_after_projection, state_after_rename, state_after_disable},
            {state_before},
        )
        self.assertEqual(state_before, sha256_json(engine.state))
        self.assertEqual(accounts_before, engine.state["accounts"])
        self.assertEqual(bodies_before, engine.state["resident_body"]["actors"])
        self.assertEqual(population_before, sorted(engine.state["actors"]))

        events = engine.journal.export()
        certificate_pack = engine.state["resident_coordination"]["selected_packs"][
            PACK_KIND_CERTIFICATE_WINDOW
        ]
        without_participation = build_coordination_read_projection(
            audience_actor_id="p005",
            events=[
                event
                for event in events
                if event["kind"] != "resident_coordination_participation_recorded"
            ],
            certificate_pack=certificate_pack,
        )
        without_carrier = build_coordination_read_projection(
            audience_actor_id="p005",
            events=[
                event
                for event in events
                if event["event_id"] != _carrier(engine)["event_id"]
            ],
            certificate_pack=certificate_pack,
        )
        without_primary_proposer = build_coordination_read_projection(
            audience_actor_id="p005",
            events=[
                event
                for event in events
                if event["actor_id"] != "p004"
                and not (
                    event["kind"].startswith("resident_coordination")
                    and event["payload"].get("proposal_id")
                    in {
                        first.proposal_event["payload"]["proposal"]["proposal_id"],
                        second.proposal_event["payload"]["proposal"]["proposal_id"],
                    }
                )
            ],
            certificate_pack=certificate_pack,
        )
        ordinary_presentation_events = deepcopy(events)
        for event in ordinary_presentation_events:
            if (
                event["kind"] == "resident_coordination_proposal_recorded"
                and event["payload"]["proposal"]["proposer_actor_id"] == "p004"
            ):
                event["payload"]["proposal"]["presentation_kind"] = "ordinary"
        without_ritual_presentation = build_coordination_read_projection(
            audience_actor_id="p005",
            events=ordinary_presentation_events,
            certificate_pack=certificate_pack,
        )
        text_ablation_events = deepcopy(events)
        for event in text_ablation_events:
            if event["kind"] == "resident_coordination_proposal_recorded":
                event["payload"]["proposal"]["claim_text_sha256"] = "0" * 64
        text_ablation = build_coordination_read_projection(
            audience_actor_id="p005",
            events=text_ablation_events,
            certificate_pack=certificate_pack,
        )
        self.assertNotEqual(
            without_participation["certificates"]["local_leadership"][0]["status"],
            "SUPPORTED",
        )
        self.assertTrue(
            all(
                item["status"] == "INCONCLUSIVE"
                for item in without_carrier["certificates"]["public_ritual_evidence"]
            )
        )
        self.assertFalse(
            any(
                "proposer:p004" in item["scope_ref"]
                for item in without_primary_proposer["certificates"][
                    "local_leadership"
                ]
            )
        )
        self.assertTrue(
            all(
                item["status"] == "INCONCLUSIVE"
                for item in without_ritual_presentation["certificates"][
                    "public_ritual_evidence"
                ]
            )
        )
        self.assertEqual(
            projection["certificates"], text_ablation["certificates"]
        )

        focus_projection = build_coordination_read_projection(
            audience_actor_id="p005",
            events=[event for event in events if event["actor_id"] != "p002"],
            certificate_pack=certificate_pack,
        )
        self.assertEqual(
            projection["certificates"], focus_projection["certificates"]
        )

        replay = EcosystemEngine.from_events(engine.config, events)
        self.assertEqual(engine.reducer.snapshot_hash(), replay.reducer.snapshot_hash())
        self.assertEqual(engine.journal.canonical_bytes(), replay.journal.canonical_bytes())
        engine.advance(1)
        replay.advance(1)
        self.assertEqual(engine.reducer.snapshot_hash(), replay.reducer.snapshot_hash())
        self.assertEqual(engine.journal.canonical_bytes(), replay.journal.canonical_bytes())


if __name__ == "__main__":
    unittest.main()
