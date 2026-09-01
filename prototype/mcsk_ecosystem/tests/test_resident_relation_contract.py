from __future__ import annotations

from copy import deepcopy
from types import SimpleNamespace
import unittest

from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from mcsk_ecosystem.resident_body import CALIBRATION_MODE, HOLDOUT_MODE
from mcsk_ecosystem.resident_agency import compare_agency_candidates
from mcsk_ecosystem.resident_learning_fixture import create_resident_learning_fixture
from mcsk_ecosystem.resident_relation import (
    ACTIVE_RELATION_DIMENSIONS,
    PACK_KIND_CARE_ACTION_COST,
    PACK_KIND_EVIDENCE_UPDATE,
    PACK_KIND_INTEGRATION,
    PACK_KIND_LIFECYCLE_HYSTERESIS,
    PACK_KINDS,
    RESERVED_RELATION_DIMENSIONS,
    RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
    SOURCE_DIRECT_INTERACTION,
    build_care_candidate,
    build_care_fact,
    build_relation_read_projection,
    resolve_resident_relation_packs,
    validate_resident_relation_contract,
)
from mcsk_ecosystem.resident_relation_fixture import (
    CALIBRATION_FIXTURE_ID,
    CALIBRATION_SEED,
    HOLDOUT_FIXTURE_ID,
    HOLDOUT_SEED,
    RELATION_COUNTERFACTUAL_IDS,
    create_resident_relation_fixture,
    relation_counterfactual_preregistration,
)
from mcsk_ecosystem.state import StateReducer


class ResidentRelationContractTests(unittest.TestCase):
    def test_v10_is_opt_in_with_four_versioned_packs_and_empty_directed_edges(self) -> None:
        calibration = create_resident_relation_fixture().engine
        self.assertEqual(calibration.config["schema_version"], "mcsk-ecosystem-config-v10")
        self.assertEqual(calibration.state["schema_version"], "mcsk-ecosystem-state-v10")
        self.assertEqual(
            calibration.journal.event_schema_version,
            RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
        )
        contract = calibration.config["resident_relation"]
        packs = resolve_resident_relation_packs(contract)
        self.assertEqual(set(packs), set(PACK_KINDS))
        self.assertTrue(
            all(
                pack["status"] == PARAMETER_STATUS_CALIBRATION_ONLY
                for pack in packs.values()
            )
        )
        for pack_kind in PACK_KINDS:
            registry = contract["parameter_registries"][pack_kind]["packs"]
            by_status = {pack["status"]: pack for pack in registry}
            calibration_pack = by_status[PARAMETER_STATUS_CALIBRATION_ONLY]
            sealed_holdout = by_status[PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT]
            self.assertEqual(
                calibration_pack["preregistration"]["mode"], CALIBRATION_MODE
            )
            self.assertEqual(
                calibration_pack["preregistration"]["fixture_set_id"],
                CALIBRATION_FIXTURE_ID,
            )
            self.assertEqual(
                calibration_pack["preregistration"]["seeds"], [CALIBRATION_SEED]
            )
            self.assertEqual(sealed_holdout["preregistration"]["mode"], HOLDOUT_MODE)
            self.assertEqual(
                sealed_holdout["preregistration"]["fixture_set_id"],
                HOLDOUT_FIXTURE_ID,
            )
            self.assertEqual(
                sealed_holdout["preregistration"]["seeds"], [HOLDOUT_SEED]
            )
            self.assertRegex(sealed_holdout["content_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(
                contract["execution"]["pack_refs"][pack_kind],
                {
                    field: calibration_pack[field]
                    for field in (
                        "pack_kind",
                        "pack_id",
                        "pack_version",
                        "packet_id",
                    )
                },
            )
        self.assertEqual(
            set(packs[PACK_KIND_EVIDENCE_UPDATE]["values"]["writable_dimensions"]),
            set(ACTIVE_RELATION_DIMENSIONS),
        )
        self.assertEqual(
            set(packs[PACK_KIND_EVIDENCE_UPDATE]["values"]["reserved_dimensions"]),
            set(RESERVED_RELATION_DIMENSIONS),
        )
        relation_state = calibration.state["resident_relation"]
        self.assertEqual(set(relation_state["pack_refs"]), set(PACK_KINDS))
        self.assertTrue(
            all(
                not actor_state["edges"]
                for actor_state in relation_state["actors"].values()
            )
        )
        integration = packs[PACK_KIND_INTEGRATION]["values"]
        self.assertEqual(integration["legacy_relation_migration"], "disabled")
        self.assertEqual(
            integration["reputation_state_policy"],
            "forbidden-read-projection-only",
        )
        with self.assertRaisesRegex(
            ContractViolation, "holdout fixture requires explicit authorization"
        ):
            create_resident_relation_fixture(mode=HOLDOUT_MODE)


        v9 = create_resident_learning_fixture().engine
        self.assertEqual(v9.config["schema_version"], "mcsk-ecosystem-config-v9")
        self.assertNotIn("resident_relation", v9.config)
        self.assertNotIn("resident_relation", v9.state)

    def test_reserved_dimension_or_pack_tampering_fails_closed(self) -> None:
        config = create_resident_relation_fixture().engine.config
        contract = deepcopy(config["resident_relation"])
        evidence_registry = contract["parameter_registries"][PACK_KIND_EVIDENCE_UPDATE]
        selected_ref = contract["execution"]["pack_refs"][PACK_KIND_EVIDENCE_UPDATE]
        selected = next(
            pack
            for pack in evidence_registry["packs"]
            if all(pack[field] == selected_ref[field] for field in selected_ref)
        )
        selected["values"]["writable_dimensions"].append("fear_and_expected_harm")
        with self.assertRaisesRegex(ContractViolation, "writable_dimensions"):
            validate_resident_relation_contract(contract, config_seed=config["seed"])

        engine = create_resident_relation_fixture().engine
        target_seed = next(
            event
            for event in engine.journal.events
            if event["kind"] == "physical_actor_seeded"
            and event["payload"]["actor"]["actor_id"] == "p004"
        )
        chain = engine.record_resident_relation_evidence(
            owner_actor_id="p003",
            target_actor_id="p004",
            evidence_event_ids=[target_seed["event_id"]],
            stage=SOURCE_DIRECT_INTERACTION,
            root_source_id="fixture-root:pack-ref-authority",
            observed_outcome="care was completed",
            dimension="trust_by_domain",
            domain="care_willingness",
            outcome_code="success",
            interpretation="p004 provided source-bound care",
        )
        for event_key, ref_field, ref_kind in (
            ("source_event", "pack_ref", PACK_KIND_EVIDENCE_UPDATE),
            ("attribution_event", "pack_ref", PACK_KIND_EVIDENCE_UPDATE),
            ("edge_event", "pack_refs", PACK_KIND_EVIDENCE_UPDATE),
            (
                "edge_event",
                "pack_refs",
                PACK_KIND_LIFECYCLE_HYSTERESIS,
            ),
        ):
            event = chain[event_key]
            forged_payload = deepcopy(event["payload"])
            if ref_field == "pack_ref":
                forged_payload[ref_field]["pack_version"] = "v2-forged"
            else:
                forged_payload[ref_field][ref_kind]["pack_version"] = (
                    "v2-forged"
                )
            state_before_forgery = engine.state
            events_before_forgery = engine.journal.export()
            head_before_forgery = engine.journal.head_hash
            sequence_before_forgery = engine.reducer.last_sequence
            with self.assertRaisesRegex(
                ContractViolation, "differs from config authority"
            ):
                engine._commit(
                    tick=engine.current_tick + 1,
                    phase=event["phase"],
                    kind=event["kind"],
                    actor_id=event["actor_id"],
                    scope=event["scope"],
                    owner_actor_id=event["owner_actor_id"],
                    parents=event["parent_event_ids"],
                    payload=forged_payload,
                    location_id=event["location_id"],
                )
            self.assertEqual(engine.state, state_before_forgery)
            self.assertEqual(engine.journal.export(), events_before_forgery)
            self.assertEqual(engine.journal.head_hash, head_before_forgery)
            self.assertEqual(engine.reducer.last_sequence, sequence_before_forgery)

    def test_private_evidence_updates_only_one_direction_and_one_trust_domain(self) -> None:
        engine = create_resident_relation_fixture().engine
        target_seed = next(
            event
            for event in engine.journal.events
            if event["kind"] == "physical_actor_seeded"
            and event["payload"]["actor"]["actor_id"] == "p004"
        )
        care = engine.record_resident_relation_evidence(
            owner_actor_id="p003",
            target_actor_id="p004",
            evidence_event_ids=[target_seed["event_id"]],
            stage=SOURCE_DIRECT_INTERACTION,
            root_source_id="fixture-root:p004-care",
            observed_outcome="care was completed",
            dimension="trust_by_domain",
            domain="care_willingness",
            outcome_code="success",
            interpretation="p004 was willing to provide care",
        )
        route = engine.record_resident_relation_evidence(
            owner_actor_id="p003",
            target_actor_id="p004",
            evidence_event_ids=[target_seed["event_id"]],
            stage=SOURCE_DIRECT_INTERACTION,
            root_source_id="fixture-root:p004-route",
            observed_outcome="route advice failed",
            dimension="trust_by_domain",
            domain="route_information",
            outcome_code="failure",
            interpretation="p004's route information did not work",
        )
        edge = engine.state["resident_relation"]["actors"]["p003"]["edges"]["p004"]
        self.assertGreater(edge["components"]["trust_by_domain:care_willingness"]["estimate_i64"], 0)
        self.assertLess(edge["components"]["trust_by_domain:route_information"]["estimate_i64"], 0)
        self.assertNotIn("p003", engine.state["resident_relation"]["actors"]["p004"]["edges"])
        for chain in (care, route):
            self.assertTrue(
                all(
                    event["scope"] == "private"
                    and event["owner_actor_id"] == "p003"
                    for event in chain.values()
                )
            )
        forged = deepcopy(care["attribution_event"]["payload"])
        forged["attribution"]["owner_actor_id"] = "p004"
        with self.assertRaises(ContractViolation):
            engine._commit(
                tick=engine.state["tick"],
                phase="believe",
                kind="resident_relation_attribution_recorded",
                actor_id="p004",
                scope="private",
                owner_actor_id="p004",
                parents=[care["source_event"]["event_id"]],
                payload=forged,
                location_id=engine.state["actors"]["p004"]["location_id"],
            )

        replay = type(engine).from_events(engine.config, engine.journal.export())
        self.assertEqual(replay.state, engine.state)

    def test_relation_care_candidate_enters_ordinary_set_but_prior_rest_blocks_it(self) -> None:
        no_relation = create_resident_relation_fixture().engine
        no_relation.advance(1)
        no_relation_generated = next(
            event
            for event in reversed(no_relation.journal.events)
            if event["kind"] == "candidates_generated"
            and event["actor_id"] == "p007"
            and event["tick"] == 1
        )
        self.assertFalse(
            any(
                item["signature"].startswith("care:p007:p005")
                for item in no_relation_generated["payload"]["candidates"]
            )
        )

        engine = create_resident_relation_fixture().engine
        target_seed = next(
            event
            for event in engine.journal.events
            if event["kind"] == "physical_actor_seeded"
            and event["payload"]["actor"]["actor_id"] == "p005"
        )
        engine.record_resident_relation_evidence(
            owner_actor_id="p007",
            target_actor_id="p005",
            evidence_event_ids=[target_seed["event_id"]],
            stage=SOURCE_DIRECT_INTERACTION,
            root_source_id="fixture-root:p005-prior-care",
            observed_outcome="prior care was offered",
            dimension="trust_by_domain",
            domain="care_willingness",
            outcome_code="success",
            interpretation="p005 is a concrete care target for p007",
        )
        before_supply = engine.state["accounts"]["acct:p007"]["balances"]["basic_care"]
        engine.advance(1)
        generated = next(
            event
            for event in reversed(engine.journal.events)
            if event["kind"] == "candidates_generated"
            and event["actor_id"] == "p007"
            and event["tick"] == 1
        )
        feasibility = next(
            event
            for event in reversed(engine.journal.events)
            if event["kind"] == "candidate_feasibility_assessed"
            and event["actor_id"] == "p007"
            and event["tick"] == 1
        )
        signatures = [item["signature"] for item in generated["payload"]["candidates"]]
        self.assertIn("care:p007:p005:basic", signatures)
        self.assertIn("consume:food:acct:p007", signatures)
        self.assertEqual(
            feasibility["payload"]["assessments"]["care:p007:p005:basic"]["blocker_codes"],
            ["known-prior-rest-unmet"],
        )
        self.assertEqual(
            engine.state["accounts"]["acct:p007"]["balances"]["basic_care"],
            before_supply,
        )

    def test_request_cooperation_and_nonviolent_avoidance_use_the_ordinary_choice_chain(self) -> None:
        cases = (
            (
                "p005",
                "p001",
                "care_willingness",
                "success",
                "request-care:p005:p001",
            ),
            (
                "p007",
                "p005",
                "resource_followthrough",
                "success",
                "cooperate-care-supply:p007:p005",
            ),
            (
                "p007",
                "p005",
                "care_willingness",
                "failure",
                "avoid:p007:p005:to:route:mine",
            ),
        )
        for owner, target, domain, outcome, signature in cases:
            with self.subTest(signature=signature):
                engine = create_resident_relation_fixture().engine
                target_seed = next(
                    event
                    for event in engine.journal.events
                    if event["kind"] == "physical_actor_seeded"
                    and event["payload"]["actor"]["actor_id"] == target
                )
                relation = engine.record_resident_relation_evidence(
                    owner_actor_id=owner,
                    target_actor_id=target,
                    evidence_event_ids=[target_seed["event_id"]],
                    stage=SOURCE_DIRECT_INTERACTION,
                    root_source_id=f"fixture-root:{signature}",
                    observed_outcome=f"registered {outcome} evidence",
                    dimension="trust_by_domain",
                    domain=domain,
                    outcome_code=outcome,
                    interpretation=f"scoped evidence for {signature}",
                )
                engine.advance(1)
                generated = next(
                    event
                    for event in engine.journal.events
                    if event["kind"] == "candidates_generated"
                    and event["actor_id"] == owner
                    and event["tick"] == 1
                )
                feasibility = next(
                    event
                    for event in engine.journal.events
                    if event["kind"] == "candidate_feasibility_assessed"
                    and event["actor_id"] == owner
                    and event["tick"] == 1
                )
                compared = next(
                    event
                    for event in engine.journal.events
                    if event["kind"] == "candidates_compared"
                    and event["actor_id"] == owner
                    and event["tick"] == 1
                )
                self.assertIn(
                    signature,
                    [item["signature"] for item in generated["payload"]["candidates"]],
                )
                self.assertEqual(
                    feasibility["payload"]["assessments"][signature]["status"],
                    "startable",
                )
                self.assertIn(
                    signature,
                    compared["payload"]["comparison"]["feasible_signatures"],
                )
                self.assertIn(
                    relation["edge_event"]["event_id"],
                    generated["parent_event_ids"],
                )
                self.assertNotIn(
                    "fear_and_expected_harm",
                    engine.state["resident_relation"]["actors"][owner]["edges"][target]["components"],
                )
                if signature.startswith("avoid:"):
                    selected = next(
                        event
                        for event in engine.journal.events
                        if event["kind"] == "candidate_selected"
                        and event["actor_id"] == owner
                        and event["tick"] == 1
                    )
                    self.assertEqual(
                        selected["payload"]["candidate"]["signature"], signature
                    )
                elif signature.startswith("request-care:"):
                    selected = next(
                        event
                        for event in engine.journal.events
                        if event["kind"] == "candidate_selected"
                        and event["actor_id"] == owner
                        and event["tick"] == 1
                    )
                    request_tick = 1
                    if selected["payload"]["candidate"]["signature"] != signature:
                        # The request and owned basic-care consumption are a
                        # legitimate incomparable frontier at tick 1. Preserve
                        # that ordinary choice, then verify the request through
                        # the same chain at the next changed context.
                        self.assertEqual(
                            selected["payload"]["candidate"]["signature"],
                            f"consume:basic_care:acct:{owner}",
                        )
                        first_settlement = next(
                            event
                            for event in engine.journal.events
                            if event["kind"] == "action_settled"
                            and event["actor_id"] == owner
                            and event["tick"] == 1
                        )
                        self.assertEqual(
                            first_settlement["payload"]["status"], "COMPLETED"
                        )
                        engine.advance(1)
                        request_tick = 2
                        selected = next(
                            event
                            for event in engine.journal.events
                            if event["kind"] == "candidate_selected"
                            and event["actor_id"] == owner
                            and event["tick"] == request_tick
                        )
                    self.assertEqual(
                        selected["payload"]["candidate"]["signature"], signature
                    )
                    settled = next(
                        event
                        for event in engine.journal.events
                        if event["kind"] == "action_settled"
                        and event["actor_id"] == owner
                        and event["tick"] == request_tick
                    )
                    self.assertEqual(settled["payload"]["status"], "COMPLETED")
                    self.assertEqual(
                        settled["payload"]["reason"],
                        "care-request-signal-physical-channel-startable",
                    )
                    signal = next(
                        event
                        for event in engine.journal.events
                        if event["kind"] == "signal_emitted"
                        and event["actor_id"] == owner
                        and event["tick"] == request_tick
                        and event["payload"]["operation_domain"]
                        == "relation_care_request"
                    )
                    before_events = engine.journal.export()
                    before_state = deepcopy(engine.state)
                    malformed = deepcopy(settled["payload"]["physical_commitment"])
                    malformed["trace_tokens"] = ["directed-care-request", owner]
                    feasible, reason = engine._operation_is_feasible(owner, malformed)
                    self.assertFalse(feasible)
                    self.assertEqual(reason, "care-request-signal-binding-invalid")
                    self.assertEqual(engine.journal.export(), before_events)
                    self.assertEqual(engine.state, before_state)
                    engine.advance(1)
                    arrival = next(
                        event
                        for event in engine.journal.events
                        if event["kind"] == "signal_arrived"
                        and event["payload"]["signal_id"]
                        == signal["payload"]["signal_id"]
                    )
                    self.assertEqual(arrival["actor_id"], "system:channel")
                    replayed = EcosystemEngine.from_events(
                        engine.config, engine.journal.export()
                    )
                    self.assertEqual(replayed.state, engine.state)
                    self.assertEqual(
                        replayed.journal.export(), engine.journal.export()
                    )

        boundary_config = deepcopy(
            create_resident_relation_fixture().engine.config
        )
        boundary_config["civilization"]["actor_spaces"][
            "p007"
        ] = "space:cedar-house"
        request_boundary = EcosystemEngine.create(boundary_config)
        separated_target = next(
            event
            for event in request_boundary.journal.events
            if event["kind"] == "physical_actor_seeded"
            and event["payload"]["actor"]["actor_id"] == "p007"
        )
        request_boundary.record_resident_relation_evidence(
            owner_actor_id="p005",
            target_actor_id="p007",
            evidence_event_ids=[separated_target["event_id"]],
            stage=SOURCE_DIRECT_INTERACTION,
            root_source_id="fixture-root:request-care-space-boundary",
            observed_outcome="registered success evidence before a space boundary",
            dimension="trust_by_domain",
            domain="care_willingness",
            outcome_code="success",
            interpretation="the directed request still requires a reachable physical channel",
        )
        request_boundary.advance(2)
        boundary_settlement = next(
            event
            for event in request_boundary.journal.events
            if event["kind"] == "action_settled"
            and event["actor_id"] == "p005"
            and event["tick"] == 2
        )
        self.assertEqual(boundary_settlement["payload"]["status"], "REJECTED")
        self.assertEqual(
            boundary_settlement["payload"]["reason"],
            "care-request-target-not-reachable",
        )
        self.assertFalse(
            any(
                event["kind"] == "signal_emitted"
                and event["actor_id"] == "p005"
                and event["tick"] == 2
                and event["payload"]["operation_domain"]
                == "relation_care_request"
                for event in request_boundary.journal.events
            )
        )
        replayed_boundary = EcosystemEngine.from_events(
            request_boundary.config, request_boundary.journal.export()
        )
        self.assertEqual(replayed_boundary.state, request_boundary.state)
        self.assertEqual(
            replayed_boundary.journal.export(), request_boundary.journal.export()
        )

        cooperation = create_resident_relation_fixture().engine
        injured_seed = next(
            event
            for event in cooperation.journal.events
            if event["kind"] == "physical_actor_seeded"
            and event["payload"]["actor"]["actor_id"] == "p005"
        )
        cooperation.record_resident_relation_evidence(
            owner_actor_id="p001",
            target_actor_id="p005",
            evidence_event_ids=[injured_seed["event_id"]],
            stage=SOURCE_DIRECT_INTERACTION,
            root_source_id="fixture-root:actual-care-supply-cooperation",
            observed_outcome="target needs a concrete care supply",
            dimension="trust_by_domain",
            domain="resource_followthrough",
            outcome_code="success",
            interpretation="p001 expects a concrete resource handoff to matter",
        )
        cooperation.advance(1)
        selected = next(
            event
            for event in cooperation.journal.events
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
            for event in cooperation.journal.events
            if event["kind"] == "candidates_generated"
            and event["actor_id"] == "p001"
            and event["tick"] == 1
        )
        self.assertIn(
            "cooperate-care-supply:p001:p005",
            [item["signature"] for item in generated["payload"]["candidates"]],
        )
        cooperation.advance(1)
        selected = next(
            event
            for event in cooperation.journal.events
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
            for event in cooperation.journal.events
            if event["kind"] == "resource_transferred"
            and event["actor_id"] == "p001"
            and event["payload"]["operation_domain"]
            == "relation_care_supply_cooperation"
        )
        self.assertEqual(transfer["payload"]["amount"], 1)
        self.assertEqual(
            cooperation.state["accounts"]["acct:p001"]["balances"]["basic_care"],
            0,
        )
        received_edge = cooperation.state["resident_relation"]["actors"]["p005"][
            "edges"
        ]["p001"]["components"]
        self.assertGreater(
            received_edge["trust_by_domain:resource_followthrough"]["estimate_i64"],
            0,
        )
        self.assertEqual(received_edge["reciprocity_history"]["estimate_i64"], 1)

    def test_care_cost_success_and_failed_rescue_are_settled_from_registered_values(self) -> None:
        engine = create_resident_relation_fixture().engine
        care_pack = engine.state["resident_relation"]["selected_packs"][
            PACK_KIND_CARE_ACTION_COST
        ]
        candidate = build_care_candidate(
            provider_actor_id="p007",
            target_actor_id="p005",
            provider_account_id="acct:p007",
            relation_event_id="edge:care-willingness",
            relation_component_key_value="trust_by_domain:care_willingness",
            relation_estimate_i64=16,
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
        remain = {
            "signature": "remain:observe-local",
            "primitives": ["remain_at_location", "observe_local_context"],
            "operation_intent": "remain-at-current-location",
            "local_change": "none",
            "expected_observable": "actor-remained-at-location",
            "target_actor_id": "p007",
        }
        comparison = compare_agency_candidates(
            actor_id="p007",
            active_goal=None,
            candidates=[candidate["candidate"], remain],
            assessments={
                candidate["candidate"]["signature"]: candidate["assessment"],
                remain["signature"]: {
                    "status": "startable",
                    "blocker_codes": [],
                    "uncertainty_codes": [],
                    "physical_commitment_sha256": "fixture-remain",
                },
            },
            comparison_evidence={
                candidate["candidate"]["signature"]: candidate["comparison_evidence"],
                remain["signature"]: {
                    "progress_kind": "none",
                    "time_to_effect_ticks": None,
                    "reversibility": "reversible",
                    "risk_u64": 0,
                    "uncertainty_u64": 0,
                    "resource_opportunity_cost_u64": 0,
                    "evidence_event_ids": ["goal:fixture"],
                },
            },
            origins={
                candidate["candidate"]["signature"]: candidate["origin"],
                remain["signature"]: {
                    "source_event_id": "goal:fixture",
                    "reason": "ordinary-remain-fallback",
                },
            },
            policy=engine.state["resident_agency"]["selected_pack"]["values"][
                "comparison_policy"
            ],
            seed=engine.config["seed"],
            world_step=1,
        )
        self.assertEqual(comparison["selected_signature"], "care:p007:p005:basic")
        self.assertIn("remain:observe-local", comparison["preserved_unselected"])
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
            "provider_channels": {"fatigue_u64": 10, "injury_u64": 0, "pain_u64": 0},
            "target_channels": {"injury_u64": 30, "pain_u64": 10},
            "body_operation_values": body_values["operation_deltas"],
            "body_channel_max_u64": body_values["channel_max_u64"],
            "care_pack": care_pack,
            "relation_event_id": "edge:care-willingness",
        }
        completed = build_care_fact(tick=1, **common)
        failed = build_care_fact(tick=3, **common)
        self.assertEqual(completed["status"], "COMPLETED")
        self.assertEqual(completed["source_after_u64"], 0)
        self.assertEqual(completed["destination_after_u64"], 1)
        self.assertGreater(completed["provider_channels_after"]["fatigue_u64"], 10)
        self.assertLess(completed["target_channels_after"]["injury_u64"], 30)
        self.assertEqual(failed["status"], "FAILED_RESCUE")
        self.assertEqual(failed["source_after_u64"], 0)
        self.assertEqual(failed["destination_after_u64"], 1)
        self.assertEqual(failed["target_channels_after"], failed["target_channels_before"])
        self.assertGreater(failed["provider_channels_after"]["injury_u64"], 0)

        failed_engine = create_resident_relation_fixture().engine
        failed_source = failed_engine.state["accounts"]["acct:p007"]
        failed_sink = failed_engine.state["accounts"]["sink:consumed"]
        failed_provider = failed_engine.state["resident_body"]["actors"]["p007"]
        failed_target = failed_engine.state["resident_body"]["actors"]["p005"]
        before_total = sum(
            account["balances"].get("basic_care", 0)
            for account in failed_engine.state["accounts"].values()
        )
        failed_payload = build_care_fact(
            seed=CALIBRATION_SEED,
            tick=3,
            provider_actor_id="p007",
            target_actor_id="p005",
            location_id="settlement",
            source_account_id="acct:p007",
            source_before_u64=failed_source["balances"]["basic_care"],
            destination_account_id="sink:consumed",
            destination_before_u64=failed_sink["balances"].get("basic_care", 0),
            provider_channels=failed_provider["channels"],
            target_channels=failed_target["channels"],
            body_operation_values=body_values["operation_deltas"],
            body_channel_max_u64=body_values["channel_max_u64"],
            care_pack=care_pack,
            relation_event_id="edge:care-willingness",
        )
        self.assertEqual(failed_payload["status"], "FAILED_RESCUE")
        forged_care_payload = deepcopy(failed_payload)
        forged_care_payload["care_pack_ref"]["pack_version"] = "v2-forged"
        state_before_forged_care = deepcopy(failed_engine.state)
        with self.assertRaisesRegex(
            ContractViolation, "differs from selected action-cost pack"
        ):
            failed_engine.reducer._apply_resident_care_settled(
                {
                    "event_id": "test:forged-care-pack-ref",
                    "actor_id": "p007",
                    "tick": 3,
                    "location_id": "settlement",
                    "payload": forged_care_payload,
                }
            )
        self.assertEqual(failed_engine.state, state_before_forged_care)
        failed_engine.reducer._apply_resident_care_settled(
            {
                "event_id": "test:failed-care-to-named-sink",
                "actor_id": "p007",
                "tick": 3,
                "location_id": "settlement",
                "payload": failed_payload,
            }
        )
        self.assertEqual(
            sum(
                account["balances"].get("basic_care", 0)
                for account in failed_engine.state["accounts"].values()
            ),
            before_total,
        )
        self.assertEqual(
            failed_engine.state["accounts"]["sink:consumed"]["balances"][
                "basic_care"
            ],
            failed_payload["destination_after_u64"],
        )

    def test_world_step_capacity_registry_covers_selected_basic_care(self) -> None:
        engine = create_resident_relation_fixture().engine
        source = engine.state["accounts"]["acct:p007"]
        prepared = SimpleNamespace(
            actor_id="p007",
            physical_commitment={
                "operation": "provide_basic_care",
                "source_account_id": "acct:p007",
                "destination_account_id": "sink:consumed",
                "amount": 1,
                "target_actor_id": "p005",
            },
        )

        capacities = engine._world_step_claim_capacities([prepared])

        self.assertEqual(
            capacities["resource-capacity:acct:p007:basic_care"],
            source["balances"]["basic_care"],
        )

    def test_decay_replay_counterfactual_registry_and_observer_scoped_reputation(self) -> None:
        engine = create_resident_relation_fixture().engine
        seed_event = next(
            event for event in engine.journal.events if event["kind"] == "physical_actor_seeded"
        )
        engine.record_resident_relation_evidence(
            owner_actor_id="p003",
            target_actor_id="p004",
            evidence_event_ids=[seed_event["event_id"]],
            stage=SOURCE_DIRECT_INTERACTION,
            root_source_id="fixture-root:decay",
            observed_outcome="care completed",
            dimension="trust_by_domain",
            domain="care_willingness",
            outcome_code="success",
            interpretation="registered evidence before decay",
        )
        engine.advance(4)
        lifecycle = next(
            event
            for event in engine.journal.events
            if event["kind"] == "resident_relation_lifecycle_changed"
            and event["actor_id"] == "p003"
        )
        forged_lifecycle_payload = deepcopy(lifecycle["payload"])
        forged_lifecycle_payload["pack_ref"]["pack_version"] = "v2-forged"
        state_before_forgery = engine.state
        events_before_forgery = engine.journal.export()
        head_before_forgery = engine.journal.head_hash
        sequence_before_forgery = engine.reducer.last_sequence
        with self.assertRaisesRegex(
            ContractViolation, "differs from config authority"
        ):
            engine._commit(
                tick=engine.current_tick + 1,
                phase=lifecycle["phase"],
                kind=lifecycle["kind"],
                actor_id=lifecycle["actor_id"],
                scope=lifecycle["scope"],
                owner_actor_id=lifecycle["owner_actor_id"],
                parents=lifecycle["parent_event_ids"],
                payload=forged_lifecycle_payload,
                location_id=lifecycle["location_id"],
            )
        self.assertEqual(engine.state, state_before_forgery)
        self.assertEqual(engine.journal.export(), events_before_forgery)
        self.assertEqual(engine.journal.head_hash, head_before_forgery)
        self.assertEqual(engine.reducer.last_sequence, sequence_before_forgery)
        component = engine.state["resident_relation"]["actors"]["p003"]["edges"]["p004"][
            "components"
        ]["trust_by_domain:care_willingness"]
        self.assertEqual(component["estimate_i64"], 14)
        replay = type(engine).from_events(engine.config, engine.journal.export())
        self.assertEqual(replay.state, engine.state)
        self.assertEqual(
            tuple(item["counterfactual_id"] for item in relation_counterfactual_preregistration()),
            RELATION_COUNTERFACTUAL_IDS,
        )

        care_fact = {
            "event_id": "care:1",
            "kind": "resident_care_settled",
            "payload": {"provider_actor_id": "p004", "status": "COMPLETED"},
        }
        no_observer = build_relation_read_projection(
            audience_actor_id="p003",
            actor_relation_state=engine.state["resident_relation"]["actors"]["p003"],
            events=[care_fact],
        )
        observed = build_relation_read_projection(
            audience_actor_id="p003",
            actor_relation_state=engine.state["resident_relation"]["actors"]["p003"],
            events=[
                care_fact,
                {
                    "event_id": "observation:1",
                    "kind": "observation_recorded",
                    "scope": "private",
                    "owner_actor_id": "p003",
                    "payload": {"observed_event_ids": ["care:1"]},
                },
            ],
            recognizer_enabled=True,
        )
        self.assertEqual(no_observer["reputation_projections"], [])
        self.assertEqual(observed["reputation_projections"][0]["source_event_ids"], ["care:1"])
        self.assertFalse(observed["recognizer_write_authority"])

        before_state = deepcopy(engine.state)
        before_bytes = engine.journal.canonical_bytes()
        off = engine.resident_relation_read_projection(
            audience_actor_id="p003", recognizer_enabled=False
        )
        on = engine.resident_relation_read_projection(
            audience_actor_id="p003", recognizer_enabled=True
        )
        self.assertFalse(off["recognizer_enabled"])
        self.assertTrue(on["recognizer_enabled"])
        self.assertEqual(engine.state, before_state)
        self.assertEqual(engine.journal.canonical_bytes(), before_bytes)

    def test_same_seed_event_replay_and_verified_snapshot_continuation_are_exact(self) -> None:
        def seeded_engine() -> EcosystemEngine:
            engine = create_resident_relation_fixture().engine
            target_seed = next(
                event
                for event in engine.journal.events
                if event["kind"] == "physical_actor_seeded"
                and event["payload"]["actor"]["actor_id"] == "p004"
            )
            engine.record_resident_relation_evidence(
                owner_actor_id="p003",
                target_actor_id="p004",
                evidence_event_ids=[target_seed["event_id"]],
                stage=SOURCE_DIRECT_INTERACTION,
                root_source_id="fixture-root:snapshot-relation",
                observed_outcome="care completed",
                dimension="trust_by_domain",
                domain="care_willingness",
                outcome_code="success",
                interpretation="registered relation before continuation",
            )
            return engine

        continuous = seeded_engine()
        continuous.advance(4)

        prefix = seeded_engine()
        prefix.advance(2)
        prefix_events = prefix.journal.export()
        snapshot = prefix.capture_snapshot()
        verified = StateReducer.from_verified_snapshot(
            snapshot["state"],
            sequence=snapshot["sequence"],
            prior_events=prefix_events,
        )
        self.assertEqual(verified.snapshot_hash(), snapshot["state_hash"])

        resumed = EcosystemEngine.from_events(deepcopy(prefix.config), prefix_events)
        resumed.advance(2)
        self.assertEqual(resumed.state, continuous.state)
        self.assertEqual(
            resumed.journal.canonical_bytes(), continuous.journal.canonical_bytes()
        )

        same_seed = seeded_engine()
        same_seed.advance(4)
        self.assertEqual(
            same_seed.journal.canonical_bytes(), continuous.journal.canonical_bytes()
        )

    def test_misattribution_correction_and_hysteresis_preserve_world_facts(self) -> None:
        engine = create_resident_relation_fixture().engine
        actual_seed = next(
            event
            for event in engine.journal.events
            if event["kind"] == "physical_actor_seeded"
            and event["payload"]["actor"]["actor_id"] == "p005"
        )
        engine.record_resident_relation_evidence(
            owner_actor_id="p003",
            target_actor_id="p004",
            evidence_event_ids=[actual_seed["event_id"]],
            stage=SOURCE_DIRECT_INTERACTION,
            root_source_id="misattributed-root",
            observed_outcome="believed p004 supplied honest resource information",
            dimension="trust_by_domain",
            domain="resource_honesty",
            outcome_code="success",
            interpretation="the owner initially attributed the fact to p004",
        )
        engine.record_resident_relation_evidence(
            owner_actor_id="p003",
            target_actor_id="p004",
            evidence_event_ids=[actual_seed["event_id"]],
            stage="attribution_correction",
            root_source_id="correction-root",
            observed_outcome="the attribution was corrected",
            dimension="trust_by_domain",
            domain="resource_honesty",
            outcome_code="correction",
            interpretation="p004 was not the settled actor",
        )
        engine.record_resident_relation_evidence(
            owner_actor_id="p003",
            target_actor_id="p005",
            evidence_event_ids=[actual_seed["event_id"]],
            stage="attribution_correction",
            root_source_id="correction-root",
            observed_outcome="the attribution was corrected to p005",
            dimension="trust_by_domain",
            domain="resource_honesty",
            outcome_code="success",
            interpretation="p005 is now the believed source",
        )
        p003 = engine.state["resident_relation"]["actors"]["p003"]
        self.assertEqual(
            p003["edges"]["p004"]["components"]["trust_by_domain:resource_honesty"]["estimate_i64"],
            6,
        )
        self.assertEqual(
            p003["edges"]["p005"]["components"]["trust_by_domain:resource_honesty"]["estimate_i64"],
            16,
        )
        self.assertEqual(actual_seed["payload"]["actor"]["actor_id"], "p005")

        last = None
        for index in range(3):
            last = engine.record_resident_relation_evidence(
                owner_actor_id="p003",
                target_actor_id="p004",
                evidence_event_ids=[actual_seed["event_id"]],
                stage=SOURCE_DIRECT_INTERACTION,
                root_source_id=f"anchor-root:{index}",
                observed_outcome="care willingness confirmed",
                dimension="trust_by_domain",
                domain="care_willingness",
                outcome_code="success",
                interpretation="independent care-willingness evidence",
            )
        held = engine.record_resident_relation_evidence(
            owner_actor_id="p003",
            target_actor_id="p004",
            evidence_event_ids=[actual_seed["event_id"]],
            stage="attribution_correction",
            root_source_id="anchor-correction",
            observed_outcome="moderate contrary attribution",
            dimension="trust_by_domain",
            domain="care_willingness",
            outcome_code="correction",
            interpretation="registered intermediate counterevidence",
        )
        self.assertIsNotNone(last)
        self.assertEqual(held["edge_event"]["payload"]["applied_delta_i64"], 0)
        repaired = engine.record_resident_relation_evidence(
            owner_actor_id="p003",
            target_actor_id="p004",
            evidence_event_ids=[actual_seed["event_id"]],
            stage=SOURCE_DIRECT_INTERACTION,
            root_source_id="anchor-strong-independent",
            observed_outcome="care willingness failed",
            dimension="trust_by_domain",
            domain="care_willingness",
            outcome_code="failure",
            interpretation="strong independent failure evidence",
        )
        self.assertEqual(repaired["edge_event"]["payload"]["applied_delta_i64"], -14)


if __name__ == "__main__":
    unittest.main()
    PACK_KIND_CARE_ACTION_COST,
