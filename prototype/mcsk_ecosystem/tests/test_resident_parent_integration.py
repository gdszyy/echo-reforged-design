"""Parent v13 lineage, M7A→M7B adapter, replay, and read-only checks."""

from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import (
    EcosystemEngine,
    _contextualize_parent_relation_comparison_evidence,
)
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.model import validate_config
from mcsk_ecosystem.resident_adult import PACK_KIND_RULE_SEEDS
from mcsk_ecosystem.resident_acceptance_audit import (
    MEASUREMENT_STATUS,
    RESIDENT_PARENT_ACCEPTANCE_AUDIT_SCHEMA_VERSION,
    _account_balances_at_selection,
    _apply_owner_preregistration,
    _candidate_matches_active_goal,
    _complete_deferred_basic_care_credit,
    _completed_uses_resource,
    _engine_from_verified_snapshot,
    _has_contract_recognized_new_evidence,
    _has_named_blocked_repeat_exemption,
    _pending_care_need_parent_ids,
    _qualified_deferred_basic_care_preparation,
    _selected_uses_resource,
    _validate_actor_step_chain,
    collect_resident_parent_acceptance_audit,
)
from mcsk_ecosystem.resident_body import CALIBRATION_MODE, HOLDOUT_MODE
from mcsk_ecosystem.resident_parent import (
    RESIDENT_M7A_TO_M7B_ADAPTER_SCHEMA_VERSION,
    RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
    RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
    adapt_m7a_event_for_coordination,
    resolve_resident_parent_effective_adult_rule_pack,
    resolve_resident_parent_effective_agency_pack,
    resolve_resident_parent_effective_learning_memory_pack,
)
from mcsk_ecosystem.resident_parent_fixture import create_resident_parent_fixture
from mcsk_ecosystem.resident_joint_fixture import (
    create_resident_parent_joint_fixture,
)
from mcsk_ecosystem.resident_threat import (
    EVENT_INTENT_RECORDED as THREAT_INTENT_RECORDED,
    EVENT_RESPONSE_SETTLED as THREAT_RESPONSE_SETTLED,
)
from mcsk_ecosystem.resident_threat_fixture import CAPABILITY_OBJECT_ID


def _event(engine: EcosystemEngine, *, kind: str, actor_id: str | None = None):
    matches = [
        event
        for event in engine.journal.export()
        if event["kind"] == kind
        and (actor_id is None or event["actor_id"] == actor_id)
    ]
    if not matches:
        raise AssertionError(f"missing event {kind} for {actor_id}")
    return matches[-1]


def _carrier(engine: EcosystemEngine) -> dict:
    return next(
        event
        for event in engine.journal.export()
        if event["kind"] == "physical_object_seeded"
        and event["payload"]["object"]["object_id"] == "object:carved-keepsake"
    )


class ResidentParentIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        fixture = create_resident_parent_fixture()
        cls.engine = fixture.engine
        cls.engine.record_resident_threat_intent(
            issuer_actor_id="p005",
            target_actor_id="p001",
            wording_token="yield-one-food",
            capability_object_id=CAPABILITY_OBJECT_ID,
        )
        cls.engine.advance(4)
        cls.m7a_evidence = _event(cls.engine, kind=THREAT_RESPONSE_SETTLED)

        carrier = _carrier(cls.engine)
        proposal = cls.engine.record_coordination_proposal(
            proposer_actor_id="p004",
            proposal_id="proposal:parent-adapter:1",
            domain="settlement-care",
            presentation_kind="ritual",
            recipient_actor_ids=("p001",),
            requested_operations=("remain",),
            carrier_event_id=carrier["event_id"],
            source_event_ids=(
                _event(cls.engine, kind="action_settled", actor_id="p004")[
                    "event_id"
                ],
            ),
            claim_text="Meet by the keepsake after the settled demand.",
            success_observables=("one-public-response",),
            failure_observables=("no-public-response",),
        )
        cls.engine.advance(1)
        cls.chain = cls.engine.record_coordination_response(
            recipient_actor_id="p001",
            proposal_event_id=proposal["event_id"],
            delivery_event_id=carrier["event_id"],
            response_world_evidence_event_id=_event(
                cls.engine, kind="action_settled", actor_id="p001"
            )["event_id"],
            response_kind="refuse",
            interpretation_code="private-source-bound-refusal",
            public_commitment="I refuse this proposal.",
            forced_presence_only=False,
            m7a_evidence_event_ids=(cls.m7a_evidence["event_id"],),
        )

    # @section:parent-audit-contract - Parent lineage, exact audit helpers, and gates
    def test_parent_lineage_is_v13_state_v13_event_v11(self) -> None:
        self.assertEqual(
            self.engine.config["schema_version"],
            RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(
            self.engine.state["schema_version"],
            RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION,
        )
        self.assertEqual(
            self.engine.journal.event_schema_version,
            RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
        )
        self.assertEqual(len(self.engine.state["actors"]), 8)
        self.assertTrue(
            all(
                event["schema_version"] == RESIDENT_PARENT_EVENT_SCHEMA_VERSION
                for event in self.engine.journal.export()
            )
        )
        parent_events = self.engine.journal.export()
        self.assertEqual(
            self.engine.journal.export_from(len(parent_events) - 1),
            parent_events[-1:],
        )
        with self.assertRaisesRegex(
            ContractViolation, "journal export start sequence is invalid"
        ):
            self.engine.journal.export_from(len(parent_events) + 1)
        self._assert_parent_bootstrap_preserves_dependent_m4a()
        report = collect_resident_parent_acceptance_audit(
            max_step=13,
            verify_same_seed=False,
        )
        self.assertEqual(
            report["schema_version"],
            RESIDENT_PARENT_ACCEPTANCE_AUDIT_SCHEMA_VERSION,
        )
        self.assertEqual(report["status"], MEASUREMENT_STATUS)
        self.assertFalse(report["thresholds_applied"])
        self.assertFalse(report["holdout_accessed"])
        self.assertEqual(report["terminal_step"], 13)
        self.assertEqual(report["metrics"]["conservation_max_abs_residual_u64"], 0)
        self.assertEqual(
            report["calibration_binding"]["base_hydration"],
            {"need_acceptable_min_i64": 60, "goal_minimum_i64": 60},
        )
        self.assertEqual(
            report["calibration_binding"]["effective_hydration"],
            {"need_acceptable_min_i64": 59, "goal_minimum_i64": 59},
        )
        self.assertEqual(
            report["metrics"]["resource_in_hand_raw_unused_u64"], 0
        )
        self.assertEqual(
            report["metrics"][
                "resource_in_hand_deferred_basic_care_credits_u64"
            ],
            0,
        )
        self.assertTrue(report["checks"]["calibration_binding_exact"])
        self.assertTrue(
            report["checks"]["deferred_basic_care_credit_rows_exact"]
        )
        self.assertTrue(report["checks"]["step_12_verified_snapshot_exact"])
        self.assertTrue(
            report["checks"]["step_12_snapshot_backed_resume_exact"]
        )
        self.assertTrue(report["checks"]["step_12_resumed_trajectory_exact"])
        self.assertTrue(report["checks"]["final_event_replay_exact"])
        self.assertTrue(report["checks"]["event_to_state_lineage_exact"])
        self.assertTrue(report["checks"]["age_boundary_exact"])
        pending_before = {
            "resident_relation": {
                "mode": CALIBRATION_MODE,
                "care_values": {
                    "require_same_location": True,
                    "basic_care_supply_u64": 1,
                },
                "care_willingness_i64": {"p007": {"p005": 2}},
            },
            "resident_body": {"actors": {"p007": {"injury_u64": 23}}},
            "signals": {
                "signal:pending-care": {
                    "sender_actor_id": "p007",
                    "recipient_actor_id": "p005",
                    "operation_domain": "relation_care_request",
                    "trace_tokens": ["directed-care-request", "p005"],
                    "expires_tick": 120,
                    "source_event_id": "event:pending-care",
                }
            },
            "actors": {
                "p007": {
                    "alive": True,
                    "account_id": "acct:p007",
                    "location_id": "settlement",
                    "space_id": None,
                },
                "p005": {
                    "alive": True,
                    "account_id": "acct:p005",
                    "location_id": "settlement",
                    "space_id": None,
                },
            },
            "accounts": {"acct:p007": {"balances": {"basic_care": 0}}},
        }
        pending_source = {
            "event_id": "event:pending-care",
            "sequence": 10,
            "tick": 90,
            "kind": "signal_emitted",
        }
        decay_before_need = {
            "event_id": "event:care-decay",
            "sequence": 20,
            "tick": 96,
            "kind": "resident_relation_lifecycle_changed",
            "actor_id": "p007",
            "owner_actor_id": "p007",
            "payload": {
                "target_actor_id": "p005",
                "component_key": "trust_by_domain:care_willingness",
                "before_estimate_i64": 2,
                "after_estimate_i64": 0,
            },
        }
        self.assertEqual(
            _pending_care_need_parent_ids(
                actor_id="p007",
                tick=96,
                need_sequence=30,
                before_state=pending_before,
                all_events_by_id={
                    pending_source["event_id"]: pending_source,
                    decay_before_need["event_id"]: decay_before_need,
                },
            ),
            [],
        )
        decay_after_need = deepcopy(decay_before_need)
        decay_after_need["sequence"] = 31
        self.assertEqual(
            _pending_care_need_parent_ids(
                actor_id="p007",
                tick=96,
                need_sequence=30,
                before_state=pending_before,
                all_events_by_id={
                    pending_source["event_id"]: pending_source,
                    decay_after_need["event_id"]: decay_after_need,
                },
            ),
            [pending_source["event_id"]],
        )
        unrelated_decay = deepcopy(decay_before_need)
        unrelated_decay["actor_id"] = "p006"
        unrelated_decay["owner_actor_id"] = "p006"
        self.assertEqual(
            _pending_care_need_parent_ids(
                actor_id="p007",
                tick=96,
                need_sequence=30,
                before_state=pending_before,
                all_events_by_id={
                    pending_source["event_id"]: pending_source,
                    unrelated_decay["event_id"]: unrelated_decay,
                },
            ),
            [pending_source["event_id"]],
        )
        gained_before = deepcopy(pending_before)
        gained_before["resident_relation"]["care_willingness_i64"]["p007"][
            "p005"
        ] = 0
        gained = deepcopy(decay_before_need)
        gained["payload"]["before_estimate_i64"] = 0
        gained["payload"]["after_estimate_i64"] = 2
        self.assertEqual(
            _pending_care_need_parent_ids(
                actor_id="p007",
                tick=96,
                need_sequence=30,
                before_state=gained_before,
                all_events_by_id={
                    pending_source["event_id"]: pending_source,
                    gained["event_id"]: gained,
                },
            ),
            [pending_source["event_id"]],
        )
        forged_fixture = create_resident_parent_joint_fixture()
        forged_engine = forged_fixture.engine
        forged_before_state = deepcopy(forged_engine.state)
        forged_start_sequence = len(forged_engine.journal.events)
        forged_engine.advance(1)
        forged_all_events = deepcopy(forged_engine.journal.export())
        forged_step_events = forged_all_events[forged_start_sequence:]
        forged_generated = next(
            event
            for event in forged_step_events
            if event["kind"] == "candidates_generated"
            and event["actor_id"] == "p000"
        )
        adult_rule_source = next(
            event
            for event in forged_all_events[:forged_start_sequence]
            if event["kind"] == "resident_rule_imported"
            and event["actor_id"] == "p002"
        )
        forged_signature = "forged:unselected-adult-source"
        forged_candidate = deepcopy(
            forged_generated["payload"]["candidates"][-1]
        )
        forged_candidate["signature"] = forged_signature
        forged_generated["payload"]["candidates"].append(forged_candidate)
        forged_generated["payload"]["agency_candidate_origins"][
            forged_signature
        ] = {
            "affordance_id": "forged-adult-affordance",
            "knowledge_id": None,
            "source_event_id": adult_rule_source["event_id"],
            "certainty_u64": 100,
            "contributing_goal_id": None,
            "reason": "forged-unselected-adult-source",
        }
        forged_generated["payload"]["candidate_physical_commitments"][
            forged_signature
        ] = deepcopy(
            forged_generated["payload"]["candidate_physical_commitments"][
                "remain:observe-local"
            ]
        )
        forged_generated["payload"]["candidate_body_effect_commitments"][
            forged_signature
        ] = []
        forged_feasibility = next(
            event
            for event in forged_step_events
            if event["kind"] == "candidate_feasibility_assessed"
            and event["actor_id"] == "p000"
        )
        forged_feasibility["payload"]["assessments"][forged_signature] = deepcopy(
            forged_feasibility["payload"]["assessments"][
                "remain:observe-local"
            ]
        )
        forged_generated["parent_event_ids"].append(
            adult_rule_source["event_id"]
        )
        forged_events_by_id = {
            event["event_id"]: event for event in forged_all_events
        }
        with self.assertRaisesRegex(
            ContractViolation,
            "dependent/newborn candidate descends from adult-only evidence",
        ):
            _validate_actor_step_chain(
                actor_id="p000",
                tick=forged_engine.current_tick,
                before_state=forged_before_state,
                after_state=forged_engine.state,
                step_events=forged_step_events,
                time_event=next(
                    event
                    for event in forged_step_events
                    if event["kind"] == "time_advanced"
                ),
                resolver_event=next(
                    event
                    for event in forged_step_events
                    if event["kind"] == "world_step_resolved"
                ),
                all_events_by_id=forged_events_by_id,
            )
        bootstrap_snapshot = self.engine.capture_snapshot()
        snapshot_restored = _engine_from_verified_snapshot(
            config=self.engine.config,
            snapshot=bootstrap_snapshot,
            prior_events=self.engine.journal.export(),
        )
        self.assertEqual(snapshot_restored.state, self.engine.state)
        tampered_snapshot = deepcopy(bootstrap_snapshot)
        tampered_snapshot["state_hash"] = "0" * 64
        with self.assertRaisesRegex(
            ContractViolation, "snapshot-backed resume state commitment differs"
        ):
            _engine_from_verified_snapshot(
                config=self.engine.config,
                snapshot=tampered_snapshot,
                prior_events=self.engine.journal.export(),
            )
        operation_counts = report["metrics"]["operation_counts_by_actor"]
        self.assertEqual(
            sum(sum(counts.values()) for counts in operation_counts.values()),
            report["metrics"]["settled_actor_steps_u64"],
        )
        expected_remain_and_rest = sum(
            counts.get("remain", 0) + counts.get("rest", 0)
            for counts in operation_counts.values()
        )
        self.assertEqual(
            report["metrics"]["remain_and_rest_actor_steps_u64"],
            expected_remain_and_rest,
        )
        self.assertEqual(
            report["metrics"]["remain_and_rest_rate"],
            expected_remain_and_rest
            / report["metrics"]["settled_actor_steps_u64"],
        )
        self.assertEqual(report["metrics"]["max_identical_failure_streak_u64"], 1)
        self.assertEqual(report["metrics"]["max_rejection_streak_u64"], 1)
        self.assertEqual(
            report["metrics"]["failure_streak_scope"],
            "all-parent-action-settlements-including-bootstrap",
        )
        balances_at_selection = _account_balances_at_selection(
            before_state={
                "accounts": {"acct:p000": {"balances": {"water": 0}}}
            },
            step_events=[
                {
                    "sequence": 2,
                    "kind": "resource_transferred",
                    "payload": {
                        "resource": "water",
                        "source_account_id": "acct:p001",
                        "destination_account_id": "acct:p000",
                        "source_after": 0,
                        "destination_after": 2,
                    },
                },
                {
                    "sequence": 6,
                    "kind": "resource_transferred",
                    "payload": {
                        "resource": "water",
                        "source_account_id": "env:water",
                        "destination_account_id": "acct:p000",
                        "source_after": 9,
                        "destination_after": 3,
                    },
                },
            ],
            account_id="acct:p000",
            selection_sequence=5,
        )
        self.assertEqual(balances_at_selection["water"], 2)
        selected_consume = {
            "payload": {
                "candidate": {"signature": "consume-owned-water"},
                "physical_commitment": {
                    "operation": "consume_resource",
                    "resource": "water",
                    "source_account_id": "acct:p000",
                    "target_actor_id": "p000",
                    "amount": 1,
                }
            }
        }
        hydration_goal = {
            "goal_id": "goal:p000:hydration:1",
            "domain": "hydration",
        }
        hydration_origins = {
            "consume-owned-water": {
                "contributing_goal_id": hydration_goal["goal_id"]
            }
        }
        hydration_commitments = {
            "consume-owned-water": selected_consume["payload"][
                "physical_commitment"
            ]
        }
        self.assertTrue(
            _selected_uses_resource(
                selected_consume,
                {"water"},
                actor_id="p000",
                source_account_id="acct:p000",
                goal=hydration_goal,
                origins=hydration_origins,
                commitments=hydration_commitments,
            )
        )
        self.assertFalse(
            _selected_uses_resource(
                selected_consume,
                {"water"},
                actor_id="p000",
                source_account_id="acct:p001",
                goal=hydration_goal,
                origins=hydration_origins,
                commitments=hydration_commitments,
            )
        )
        selected_transfer = deepcopy(selected_consume)
        selected_transfer["payload"]["physical_commitment"].update(
            {
                "operation": "transfer_resource",
                "destination_account_id": "acct:p001",
                "target_actor_id": "p001",
            }
        )
        self.assertFalse(
            _selected_uses_resource(
                selected_transfer,
                {"water"},
                actor_id="p000",
                source_account_id="acct:p000",
                goal=hydration_goal,
                origins=hydration_origins,
                commitments={
                    "consume-owned-water": selected_transfer["payload"][
                        "physical_commitment"
                    ]
                },
            )
        )
        selected_completed = deepcopy(selected_consume)
        selected_completed["payload"]["physical_commitment"][
            "destination_account_id"
        ] = "sink:consumed"
        completed_settlement = {
            "event_id": "audit:test:consume-settlement",
            "payload": {
                "candidate_signature": "consume-owned-water",
                "physical_commitment": deepcopy(
                    selected_completed["payload"]["physical_commitment"]
                ),
                "status": "COMPLETED",
            },
        }
        completed_transfer = {
            "kind": "resource_transferred",
            "scope": "world",
            "parent_event_ids": [completed_settlement["event_id"]],
            "payload": {
                "source_account_id": "acct:p000",
                "destination_account_id": "sink:consumed",
                "resource": "water",
                "amount": 1,
            },
        }
        completed_arguments = {
            "actor_id": "p000",
            "source_account_id": "acct:p000",
            "goal": hydration_goal,
            "origins": hydration_origins,
            "commitments": {
                "consume-owned-water": selected_completed["payload"][
                    "physical_commitment"
                ]
            },
        }
        self.assertTrue(
            _completed_uses_resource(
                selected_completed,
                completed_settlement,
                [completed_transfer],
                {"water"},
                **completed_arguments,
            )
        )
        self.assertFalse(
            _completed_uses_resource(
                selected_completed,
                completed_settlement,
                [],
                {"water"},
                **completed_arguments,
            )
        )
        wrong_parent_transfer = deepcopy(completed_transfer)
        wrong_parent_transfer["parent_event_ids"] = ["audit:test:wrong-parent"]
        self.assertFalse(
            _completed_uses_resource(
                selected_completed,
                completed_settlement,
                [wrong_parent_transfer],
                {"water"},
                **completed_arguments,
            )
        )
        rejected_settlement = deepcopy(completed_settlement)
        rejected_settlement["payload"]["status"] = "REJECTED"
        self.assertFalse(
            _completed_uses_resource(
                selected_completed,
                rejected_settlement,
                [completed_transfer],
                {"water"},
                **completed_arguments,
            )
        )
        wrong_sink_selection = deepcopy(selected_completed)
        wrong_sink_selection["payload"]["physical_commitment"][
            "destination_account_id"
        ] = "sink:care"
        self.assertFalse(
            _completed_uses_resource(
                wrong_sink_selection,
                completed_settlement,
                [completed_transfer],
                {"water"},
                actor_id="p000",
                source_account_id="acct:p000",
                goal=hydration_goal,
                origins=hydration_origins,
                commitments={
                    "consume-owned-water": wrong_sink_selection["payload"][
                        "physical_commitment"
                    ]
                },
            )
        )
        injury_goal = {
            "goal_id": "goal:p000:injury:two-step",
            "domain": "injury",
        }
        rest_signature = "rest:settlement"
        care_signature = "consume:basic_care:acct:p000"
        rest_spec = {
            "operation": "rest_body",
            "operation_domain": "body_rest",
            "target_actor_id": "p000",
            "actual_duration_ticks": 1,
        }
        care_spec = {
            "operation": "consume_resource",
            "resource": "basic_care",
            "source_account_id": "acct:p000",
            "destination_account_id": "sink:consumed",
            "amount": 1,
            "target_actor_id": "p000",
            "operation_domain": "body_basic_care",
        }
        rest_generated = {
            "event_id": "audit:test:rest-generated",
            "actor_id": "p000",
            "tick": 20,
            "payload": {
                "agency_candidate_origins": {
                    rest_signature: {
                        "contributing_goal_id": injury_goal["goal_id"],
                        "reason": "source-backed-body-recovery-prerequisite",
                    },
                    care_signature: {
                        "contributing_goal_id": injury_goal["goal_id"]
                    },
                },
                "candidate_physical_commitments": {
                    rest_signature: rest_spec,
                    care_signature: care_spec,
                },
            },
        }
        rest_feasibility = {
            "event_id": "audit:test:rest-feasibility",
            "actor_id": "p000",
            "tick": 20,
            "payload": {
                "assessments": {
                    rest_signature: {
                        "status": "startable",
                        "blocker_codes": [],
                        "uncertainty_codes": [],
                    },
                    care_signature: {
                        "status": "known_blocked",
                        "blocker_codes": ["known_prior_rest_unmet"],
                        "uncertainty_codes": [],
                    },
                }
            },
        }
        rest_selected = {
            "event_id": "audit:test:rest-selected",
            "actor_id": "p000",
            "tick": 20,
            "payload": {
                "candidate": {
                    "signature": rest_signature,
                    "operation_intent": "rest-before-owned-basic-care",
                },
                "physical_commitment": rest_spec,
            },
        }
        rest_settled = {
            "event_id": "audit:test:rest-settled",
            "actor_id": "p000",
            "tick": 20,
            "payload": {
                "candidate_signature": rest_signature,
                "physical_commitment": rest_spec,
                "operation": "rest_body",
                "status": "COMPLETED",
            },
        }
        preparation_arguments = {
            "actor_id": "p000",
            "tick": 20,
            "account_id": "acct:p000",
            "held_basic_care_u64": 1,
            "raw_unused_row_sha256": "a" * 64,
            "lethal": False,
            "goal": injury_goal,
            "generated": rest_generated,
            "feasibility": rest_feasibility,
            "selected": rest_selected,
            "settled": rest_settled,
        }
        preparation = _qualified_deferred_basic_care_preparation(
            **preparation_arguments
        )
        self.assertIsNotNone(preparation)
        bad_rest_reason = deepcopy(rest_generated)
        bad_rest_reason["payload"]["agency_candidate_origins"][
            rest_signature
        ]["reason"] = "ordinary-rest"
        self.assertIsNone(
            _qualified_deferred_basic_care_preparation(
                **{**preparation_arguments, "generated": bad_rest_reason}
            )
        )
        no_prior_rest_blocker = deepcopy(rest_feasibility)
        no_prior_rest_blocker["payload"]["assessments"][care_signature][
            "blocker_codes"
        ] = []
        self.assertIsNone(
            _qualified_deferred_basic_care_preparation(
                **{
                    **preparation_arguments,
                    "feasibility": no_prior_rest_blocker,
                }
            )
        )
        self.assertIsNone(
            _qualified_deferred_basic_care_preparation(
                **{**preparation_arguments, "held_basic_care_u64": 0}
            )
        )

        care_generated = {
            "event_id": "audit:test:care-generated",
            "actor_id": "p000",
            "tick": 21,
            "payload": {
                "agency_candidate_origins": {
                    care_signature: {
                        "contributing_goal_id": injury_goal["goal_id"]
                    }
                },
                "candidate_physical_commitments": {
                    care_signature: care_spec
                },
            },
        }
        care_feasibility = {
            "event_id": "audit:test:care-feasibility",
            "actor_id": "p000",
            "tick": 21,
            "payload": {
                "assessments": {
                    care_signature: {
                        "status": "startable",
                        "blocker_codes": [],
                        "uncertainty_codes": [],
                    }
                }
            },
        }
        care_selected = {
            "event_id": "audit:test:care-selected",
            "actor_id": "p000",
            "tick": 21,
            "payload": {
                "candidate": {"signature": care_signature},
                "physical_commitment": care_spec,
            },
        }
        care_settled = {
            "event_id": "audit:test:care-settled",
            "actor_id": "p000",
            "tick": 21,
            "payload": {
                "candidate_signature": care_signature,
                "physical_commitment": care_spec,
                "operation": "consume_resource",
                "status": "COMPLETED",
            },
        }
        care_transfer = {
            "event_id": "audit:test:care-transfer",
            "kind": "resource_transferred",
            "scope": "world",
            "parent_event_ids": [care_settled["event_id"]],
            "payload": {
                "resource": "basic_care",
                "operation_domain": "body_basic_care",
                "amount": 1,
                "source_account_id": "acct:p000",
                "source_before": 1,
                "source_after": 0,
                "destination_account_id": "sink:consumed",
                "destination_before": 4,
                "destination_after": 5,
            },
        }
        completion_arguments = {
            "preparation": preparation,
            "tick": 21,
            "generated": care_generated,
            "feasibility": care_feasibility,
            "selected": care_selected,
            "settled": care_settled,
            "step_events": [care_transfer],
        }
        credit = _complete_deferred_basic_care_credit(
            **completion_arguments
        )
        self.assertIsNotNone(credit)
        self.assertEqual(credit["care_step"], 21)
        self.assertEqual(
            credit["resource_transfer_event_id"], care_transfer["event_id"]
        )
        self.assertIsNone(
            _complete_deferred_basic_care_credit(
                **{**completion_arguments, "tick": 22}
            )
        )
        wrong_actor_selected = deepcopy(care_selected)
        wrong_actor_selected["actor_id"] = "p001"
        self.assertIsNone(
            _complete_deferred_basic_care_credit(
                **{**completion_arguments, "selected": wrong_actor_selected}
            )
        )
        rejected_care = deepcopy(care_settled)
        rejected_care["payload"]["status"] = "REJECTED"
        self.assertIsNone(
            _complete_deferred_basic_care_credit(
                **{**completion_arguments, "settled": rejected_care}
            )
        )
        wrong_transfer_parent = deepcopy(care_transfer)
        wrong_transfer_parent["parent_event_ids"] = ["audit:test:wrong"]
        self.assertIsNone(
            _complete_deferred_basic_care_credit(
                **{
                    **completion_arguments,
                    "step_events": [wrong_transfer_parent],
                }
            )
        )
        duplicated_transfer = deepcopy(care_transfer)
        duplicated_transfer["event_id"] = "audit:test:care-transfer-copy"
        self.assertIsNone(
            _complete_deferred_basic_care_credit(
                **{
                    **completion_arguments,
                    "step_events": [care_transfer, duplicated_transfer],
                }
            )
        )
        self.assertTrue(
            _candidate_matches_active_goal(
                signature="request-care:p001:p004",
                goal={"goal_id": "goal:p001:injury:1", "domain": "injury"},
                origins={
                    "request-care:p001:p004": {"contributing_goal_id": None}
                },
                commitments={
                    "request-care:p001:p004": {
                        "operation": "emit_signal",
                        "operation_domain": "relation_care_request",
                    }
                },
            )
        )
        request_evidence = {
            "progress_kind": "direct",
            "time_to_effect_ticks": 1,
            "reversibility": "reversible",
            "risk_u64": 0,
            "uncertainty_u64": 0,
            "resource_opportunity_cost_u64": 1,
            "evidence_event_ids": ["relation:test:1"],
        }
        unrelated_request = _contextualize_parent_relation_comparison_evidence(
            evidence=request_evidence,
            physical_commitment={
                "operation": "emit_signal",
                "operation_domain": "relation_care_request",
            },
            active_goal={"domain": "hydration"},
            goal_event_id="goal:test:hydration",
        )
        self.assertEqual(unrelated_request["progress_kind"], "none")
        self.assertIsNone(unrelated_request["time_to_effect_ticks"])
        self.assertEqual(
            unrelated_request["evidence_event_ids"],
            ["relation:test:1", "goal:test:hydration"],
        )
        injury_request = _contextualize_parent_relation_comparison_evidence(
            evidence=request_evidence,
            physical_commitment={
                "operation": "emit_signal",
                "operation_domain": "relation_care_request",
            },
            active_goal={"domain": "injury"},
            goal_event_id="goal:test:injury",
        )
        self.assertEqual(injury_request, request_evidence)
        self.assertFalse(
            _has_named_blocked_repeat_exemption(
                assessments={
                    "remain:observe-local": {"status": "startable"}
                },
                selected_signature="remain:observe-local",
                active_goal_present=True,
            )
        )
        self.assertTrue(
            _has_named_blocked_repeat_exemption(
                assessments={
                    "remain:observe-local": {"status": "startable"}
                },
                selected_signature="remain:observe-local",
                active_goal_present=False,
            )
        )
        self.assertTrue(
            _has_named_blocked_repeat_exemption(
                assessments={
                    "remain:observe-local": {"status": "startable"},
                    "request-care:p005:p004": {
                        "status": "known_blocked",
                        "blocker_codes": ["care_request_pending"],
                    },
                },
                selected_signature="remain:observe-local",
                active_goal_present=True,
            )
        )
        self.assertFalse(
            _has_named_blocked_repeat_exemption(
                assessments={
                    "remain:observe-local": {"status": "startable"},
                    "request-care:p005:p004": {"status": "known_blocked"},
                },
                selected_signature="remain:observe-local",
                active_goal_present=True,
            )
        )
        self.assertFalse(
            _has_named_blocked_repeat_exemption(
                assessments={
                    "remain:observe-local": {"status": "startable"},
                    "care:p004:p005:basic": {"status": "startable"},
                },
                selected_signature="remain:observe-local",
                active_goal_present=True,
            )
        )
        threshold_probe = deepcopy(report)
        with self.assertRaisesRegex(
            ContractViolation,
            "absolute Step 100",
        ):
            _apply_owner_preregistration(threshold_probe)
        threshold_probe["requested_max_step"] = 100
        threshold_probe["terminal_step"] = 100
        threshold_probe["terminal_reason"] = "requested_step_reached"
        threshold_probe["report_sha256"] = sha256_json(
            {
                key: deepcopy(value)
                for key, value in threshold_probe.items()
                if key != "report_sha256"
            }
        )
        with self.assertRaisesRegex(
            ContractViolation,
            "unmodified in-process collector output",
        ):
            _apply_owner_preregistration(threshold_probe)
        request_engine = create_resident_parent_joint_fixture().engine
        bootstrap_tick = request_engine.current_tick
        request_engine.advance(3)
        care_attempt = next(
            event
            for event in request_engine.journal.events
            if event["kind"] == "action_attempted"
            and event["payload"]["physical_commitment"].get("operation")
            == "provide_basic_care"
        )
        care_prefix = EcosystemEngine.from_events(
            request_engine.config,
            request_engine.journal.export()[: care_attempt["sequence"]],
        )
        future_care_attempt = care_prefix.journal.prepare(
            tick=care_attempt["tick"] + 1,
            phase=care_attempt["phase"],
            kind=care_attempt["kind"],
            actor_id=care_attempt["actor_id"],
            scope=care_attempt["scope"],
            owner_actor_id=care_attempt["owner_actor_id"],
            parent_event_ids=care_attempt["parent_event_ids"],
            payload=care_attempt["payload"],
            location_id=care_attempt["location_id"],
        )
        future_care_attempt["payload"]["physical_commitment"]["care_pack_ref"][
            "pack_version"
        ] = "v2-forged"
        care_state_before = deepcopy(care_prefix.state)
        care_events_before = care_prefix.journal.export()
        care_head_before = care_prefix.journal.head_hash
        care_sequence_before = care_prefix.reducer.last_sequence
        with self.assertRaisesRegex(
            ContractViolation,
            "resident care action differs from the selected action-cost pack",
        ):
            care_prefix.reducer.apply(future_care_attempt)
        self.assertEqual(care_prefix.state, care_state_before)
        self.assertEqual(care_prefix.journal.export(), care_events_before)
        self.assertEqual(care_prefix.journal.head_hash, care_head_before)
        self.assertEqual(care_prefix.reducer.last_sequence, care_sequence_before)

        forged_care_payload = deepcopy(care_attempt["payload"])
        forged_care_payload["physical_commitment"]["care_pack_ref"][
            "pack_version"
        ] = "v2-forged"
        with self.assertRaisesRegex(
            ContractViolation, "attempt physical commitment mismatch"
        ):
            care_prefix._commit(
                tick=care_attempt["tick"] + 1,
                phase=care_attempt["phase"],
                kind=care_attempt["kind"],
                actor_id=care_attempt["actor_id"],
                scope=care_attempt["scope"],
                owner_actor_id=care_attempt["owner_actor_id"],
                parents=care_attempt["parent_event_ids"],
                payload=forged_care_payload,
                location_id=care_attempt["location_id"],
            )
        self.assertEqual(care_prefix.state, care_state_before)
        self.assertEqual(care_prefix.journal.export(), care_events_before)
        self.assertEqual(care_prefix.journal.head_hash, care_head_before)
        self.assertEqual(care_prefix.reducer.last_sequence, care_sequence_before)

        request_signal = next(
            event
            for event in request_engine.journal.events
            if event["kind"] == "signal_emitted"
            and event["actor_id"] == "p007"
            and event["tick"] > bootstrap_tick
            and event["payload"]["operation_domain"]
            == "relation_care_request"
        )
        request_tick = request_signal["tick"]
        request_settlement = next(
            event
            for event in request_engine.journal.events
            if event["kind"] == "action_settled"
            and event["actor_id"] == "p007"
            and event["tick"] == request_tick
            and event["payload"]["physical_commitment"].get(
                "operation_domain"
            )
            == "relation_care_request"
        )
        self.assertEqual(request_settlement["payload"]["status"], "COMPLETED")
        self.assertEqual(
            request_settlement["payload"]["reason"],
            "care-request-signal-physical-channel-startable",
        )
        request_recipient_id = request_signal["payload"][
            "recipient_actor_id"
        ]
        current_q = next(
            event
            for event in request_engine.journal.events
            if event["kind"] == "current_q_received"
            and event["actor_id"] == request_recipient_id
            and event["payload"]["signal_id"]
            == request_signal["payload"]["signal_id"]
        )
        arrival_tick = current_q["tick"]
        recipient_generated = next(
            event
            for event in request_engine.journal.events
            if event["kind"] == "candidates_generated"
            and event["actor_id"] == request_recipient_id
            and event["tick"] == arrival_tick
            and current_q["event_id"] in event["parent_event_ids"]
        )
        self.assertIn(current_q["event_id"], recipient_generated["parent_event_ids"])
        requester_feasibility = next(
            event
            for event in request_engine.journal.events
            if event["kind"] == "candidate_feasibility_assessed"
            and event["actor_id"] == "p007"
            and event["tick"] == arrival_tick
        )
        self.assertEqual(
            requester_feasibility["payload"]["assessments"][
                f"request-care:p007:{request_recipient_id}"
            ]["blocker_codes"],
            ["care_request_pending"],
        )
        replayed_request = EcosystemEngine.from_events(
            request_engine.config,
            request_engine.journal.export(),
        )
        self.assertEqual(replayed_request.state, request_engine.state)
        self.assertEqual(
            replayed_request.journal.export(), request_engine.journal.export()
        )
        failure = {
            "event_id": "audit:test:failure",
            "sequence": 10,
            "kind": "action_settled",
            "actor_id": "p005",
            "owner_actor_id": None,
            "payload": {
                "status": "REJECTED",
                "reason": "source-resource-insufficient",
                "physical_commitment": {
                    "operation": "seize_resource",
                    "operation_domain": "m7a_resource_seizure",
                    "source_account_id": "acct:p001",
                    "resource": "food",
                },
            },
        }
        unrelated_fact = {
            "event_id": "audit:test:unrelated-transfer",
            "sequence": 11,
            "kind": "resource_transferred",
            "scope": "world",
            "evidence_type": "WORLD/SETTLED FACT",
            "owner_actor_id": None,
            "payload": {
                "destination_account_id": "acct:p007",
                "resource": "food",
                "amount": 1,
            },
        }
        unrelated_observation = {
            "event_id": "audit:test:unrelated-observation",
            "sequence": 12,
            "kind": "observation_recorded",
            "parent_event_ids": [unrelated_fact["event_id"]],
            "owner_actor_id": "p005",
            "payload": {"observed_event_ids": [unrelated_fact["event_id"]]},
        }
        replenishment = {
            "event_id": "audit:test:matching-transfer",
            "sequence": 13,
            "kind": "resource_transferred",
            "scope": "world",
            "evidence_type": "WORLD/SETTLED FACT",
            "owner_actor_id": None,
            "payload": {
                "destination_account_id": "acct:p001",
                "resource": "food",
                "amount": 1,
            },
        }
        matching_observation = {
            "event_id": "audit:test:matching-observation",
            "sequence": 14,
            "kind": "resident_threat_observation_recorded",
            "parent_event_ids": [replenishment["event_id"]],
            "owner_actor_id": "p005",
            "payload": {
                "observation": {"source_event_id": replenishment["event_id"]}
            },
        }
        self.assertFalse(
            _has_contract_recognized_new_evidence(
                [failure, unrelated_fact, unrelated_observation],
                actor_id="p005",
                failure_settlement=failure,
                before_sequence=20,
            )
        )
        self.assertTrue(
            _has_contract_recognized_new_evidence(
                [
                    failure,
                    unrelated_fact,
                    unrelated_observation,
                    replenishment,
                    matching_observation,
                ],
                actor_id="p005",
                failure_settlement=failure,
                before_sequence=20,
            )
        )
        retry_generated = {
            "event_id": "audit:test:retry-generated",
            "kind": "candidates_generated",
            "actor_id": "p005",
            "sequence": 15,
            "parent_event_ids": [
                "audit:test:goal",
                matching_observation["event_id"],
            ],
            "payload": {
                "candidates": [{"signature": "m7a:seize:test"}],
                "agency_candidate_origins": {
                    "m7a:seize:test": {
                        "reason": "reopened-by-observed-source-resource-replenishment",
                        "source_event_id": matching_observation["event_id"],
                    }
                },
            },
        }
        self.assertTrue(
            _has_contract_recognized_new_evidence(
                [failure, replenishment, matching_observation, retry_generated],
                actor_id="p005",
                failure_settlement=failure,
                before_sequence=retry_generated["sequence"],
                retry_generated=retry_generated,
                candidate_signature="m7a:seize:test",
            )
        )
        wrong_origin_retry = deepcopy(retry_generated)
        wrong_origin_retry["payload"]["agency_candidate_origins"][
            "m7a:seize:test"
        ]["reason"] = "unrelated-evidence"
        self.assertFalse(
            _has_contract_recognized_new_evidence(
                [failure, replenishment, matching_observation, wrong_origin_retry],
                actor_id="p005",
                failure_settlement=failure,
                before_sequence=wrong_origin_retry["sequence"],
                retry_generated=wrong_origin_retry,
                candidate_signature="m7a:seize:test",
            )
        )
        late_observation = deepcopy(matching_observation)
        late_observation["sequence"] = 16
        self.assertFalse(
            _has_contract_recognized_new_evidence(
                [failure, replenishment, late_observation, retry_generated],
                actor_id="p005",
                failure_settlement=failure,
                before_sequence=retry_generated["sequence"],
                retry_generated=retry_generated,
                candidate_signature="m7a:seize:test",
            )
        )
        with self.assertRaisesRegex(
            ContractViolation,
            "holdout audit requires explicit authorization",
        ):
            collect_resident_parent_acceptance_audit(
                mode=HOLDOUT_MODE,
                max_step=12,
                verify_same_seed=False,
            )

    # @section:parent-bootstrap-calibration - Age boundaries and parent-only values
    def _assert_parent_bootstrap_preserves_dependent_m4a(self) -> None:
        engine = create_resident_parent_fixture().engine
        body_values = engine.state["resident_body"]["selected_pack"]["values"]
        self.assertEqual(
            next(
                rule["action_penalty_u64"]
                for rule in body_values["penalty_rules"]
                if rule["channel"] == "pain_u64"
            ),
            10,
        )
        self.assertEqual(
            body_values["death_thresholds"],
            {
                "nutrition_at_or_below_u64": 0,
                "hydration_at_or_below_u64": 0,
                "thermal_abs_at_or_above_u64": 100,
                "injury_at_or_above_u64": 100,
                "age_at_or_above_ticks": 50000,
            },
        )
        self.assertEqual(
            body_values["operation_deltas"][
                "warming_thermal_delta_per_unit_i64"
            ],
            50,
        )
        self.assertEqual(
            body_values["operation_deltas"]["care_injury_recovery_u64"],
            30,
        )
        self_care_spec = {
            "operation": "consume_resource",
            "resource": "basic_care",
            "source_account_id": "acct:p005",
            "destination_account_id": "sink:consumed",
            "amount": 1,
            "target_actor_id": "p005",
            "operation_domain": "body_basic_care",
        }
        feasible, reason = engine._operation_is_feasible("p005", self_care_spec)
        self.assertFalse(feasible)
        self.assertEqual(reason, "body-basic-care-prior-rest-unmet")
        self.assertEqual(
            {
                rule["channel"]: rule["labor_penalty_u64"]
                for rule in body_values["penalty_rules"]
                if rule["channel"]
                in {
                    "nutrition_u64",
                    "hydration_u64",
                    "sleep_debt_u64",
                    "fatigue_u64",
                    "pain_u64",
                    "injury_u64",
                }
            },
            {
                "nutrition_u64": 5,
                "hydration_u64": 5,
                "sleep_debt_u64": 2,
                "fatigue_u64": 5,
                "pain_u64": 2,
                "injury_u64": 10,
            },
        )
        ecology_values = engine.state["resident_ecology"]["selected_pack"]["values"]
        self.assertEqual(ecology_values["locations"]["settlement"]["insulation_u64"], 10)
        self.assertEqual(ecology_values["locations"]["outpost"]["insulation_u64"], 10)
        self.assertFalse(
            ecology_values["locations"]["route:river"]["warming_supported"]
        )
        calibration_overlay = engine.config["resident_parent"][
            "calibration_overlay"
        ]
        self.assertEqual(calibration_overlay["status"], "CALIBRATION_ONLY")
        self.assertEqual(
            calibration_overlay["values"]["location_affordance_overrides"],
            {"route:river": {"warming_supported": True}},
        )
        self.assertEqual(
            calibration_overlay["values"]["initial_actor_space_overrides"],
            {"p000": None, "p007": None},
        )
        self.assertEqual(
            engine.state["resident_parent"]["calibration_overlay"],
            calibration_overlay,
        )
        self.assertEqual(
            {
                source["source_id"]: source["initial_amount_u64"]
                for source in ecology_values["sources"]
                if source["source_id"]
                in {
                    "settlement-water",
                    "outpost-water",
                    "settlement-food",
                    "outpost-food",
                }
            },
            {
                "settlement-water": 64,
                "outpost-water": 24,
                "settlement-food": 48,
                "outpost-food": 16,
            },
        )
        self.assertTrue(
            all(
                source["minimum_labor_u64"] == 1
                for source in ecology_values["sources"]
                if source["source_id"]
                in {
                    "settlement-water",
                    "outpost-water",
                    "settlement-food",
                    "outpost-food",
                }
            )
        )
        base_agency_pack = engine.state["resident_agency"]["selected_pack"]
        agency_values = resolve_resident_parent_effective_agency_pack(
            engine.state["resident_parent"], engine.state["resident_agency"]
        )["values"]
        self.assertEqual(
            next(
                domain["acceptable_min_i64"]
                for domain in base_agency_pack["values"]["need_policy"]["domains"]
                if domain["domain"] == "nutrition"
            ),
            60,
        )
        self.assertEqual(
            next(
                domain["acceptable_min_i64"]
                for domain in base_agency_pack["values"]["need_policy"]["domains"]
                if domain["domain"] == "hydration"
            ),
            60,
        )
        self.assertEqual(
            engine.config["resident_agency"]["execution"]["pack_ref"],
            calibration_overlay["values"]["agency_pack"]["base_pack_ref"],
        )
        self.assertNotEqual(
            calibration_overlay["values"]["agency_pack"]["base_pack_ref"],
            calibration_overlay["values"]["agency_pack"][
                "effective_pack_ref"
            ],
        )
        self.assertEqual(
            next(
                domain["acceptable_min_i64"]
                for domain in agency_values["need_policy"]["domains"]
                if domain["domain"] == "nutrition"
            ),
            51,
        )
        self.assertEqual(
            next(
                domain["acceptable_min_i64"]
                for domain in agency_values["need_policy"]["domains"]
                if domain["domain"] == "hydration"
            ),
            59,
        )
        base_adult_rules = engine.state["resident_adult"]["selected_packs"][
            PACK_KIND_RULE_SEEDS
        ]["values"]["rules_by_actor"]["p003"]
        effective_adult_pack = resolve_resident_parent_effective_adult_rule_pack(
            engine.state["resident_parent"], engine.state["resident_adult"]
        )
        effective_adult_rules = effective_adult_pack["values"][
            "rules_by_actor"
        ]["p003"]
        hydration_return_spec = {
            "operation": "move",
            "from_location_id": "route:river",
            "to_location_id": "river",
            "target_actor_id": "p003",
        }
        self.assertFalse(
            any(
                rule["plan_fragment"]["physical_spec"]
                == hydration_return_spec
                for rule in base_adult_rules
            )
        )
        self.assertEqual(effective_adult_pack["pack_version"], "v2")
        self.assertEqual(
            sum(
                rule["plan_fragment"]["physical_spec"]
                == hydration_return_spec
                for rule in effective_adult_rules
            ),
            1,
        )
        base_memory_pack = engine.state["resident_learning"]["selected_packs"][
            "learning_memory_lifecycle"
        ]
        effective_memory_pack = (
            resolve_resident_parent_effective_learning_memory_pack(
                engine.state["resident_parent"],
                engine.state["resident_learning"],
            )
        )
        self.assertEqual(base_memory_pack["pack_version"], "v1")
        self.assertEqual(base_memory_pack["values"]["decay_interval_ticks"], 3)
        self.assertEqual(base_memory_pack["values"]["decay_delta_u64"], 15)
        self.assertEqual(effective_memory_pack["pack_version"], "v2")
        self.assertEqual(
            effective_memory_pack["values"]["decay_interval_ticks"], 20
        )
        self.assertEqual(
            engine.config["resident_learning"]["execution"]["pack_refs"][
                "learning_memory_lifecycle"
            ],
            calibration_overlay["values"]["learning_memory_pack"][
                "base_pack_ref"
            ],
        )
        self.assertNotEqual(
            calibration_overlay["values"]["learning_memory_pack"][
                "base_pack_ref"
            ],
            calibration_overlay["values"]["learning_memory_pack"][
                "effective_pack_ref"
            ],
        )
        care_pack = engine.state["resident_relation"]["selected_packs"][
            "care_action_cost"
        ]
        self.assertEqual(care_pack["pack_version"], "v1")
        self.assertTrue(care_pack["values"]["require_prior_rest"])
        relation_lifecycle = engine.state["resident_relation"][
            "selected_packs"
        ]["relation_lifecycle_hysteresis"]
        self.assertEqual(relation_lifecycle["pack_version"], "v1")
        self.assertEqual(
            relation_lifecycle["values"]["decay_interval_ticks"], 4
        )
        self.assertEqual(
            calibration_overlay["values"][
                "relation_memory_decay_interval_ticks"
            ],
            12,
        )
        self.assertEqual(
            next(
                target["target_condition"]["minimum_i64"]
                for target in agency_values["goal_policy"]["targets"]
                if target["domain"] == "nutrition"
            ),
            51,
        )
        self.assertEqual(
            next(
                target["target_condition"]["minimum_i64"]
                for target in agency_values["goal_policy"]["targets"]
                if target["domain"] == "hydration"
            ),
            59,
        )
        dependent = engine.state["resident_adult"]["actors"]["p000"]
        self.assertIsNone(dependent["personality_priors"])
        self.assertEqual(dependent["rules"], [])
        self.assertFalse(dependent["adult_seed_eligible"])
        self.assertEqual(
            [
                item["knowledge_id"]
                for item in engine.state["resident_agency"]["actors"]["p000"][
                    "knowledge_items"
                ]
            ],
            [
                "consume-owned-food",
                "consume-owned-water",
                "consume-owned-basic-care",
                "gather-finite-settlement-water",
                "gather-finite-outpost-water",
                "gather-finite-settlement-food",
                "gather-finite-outpost-food",
            ],
        )
        self.assertIsNone(engine.state["actors"]["p000"].get("space_id"))
        self.assertIsNone(engine.state["actors"]["p007"].get("space_id"))
        for actor_id, actor in engine.state["resident_agency"]["actors"].items():
            self.assertEqual(
                sum(
                    item["certainty_u64"] > 0
                    and item["physical_spec"]["operation"] == "consume_resource"
                    and item["physical_spec"].get("resource") == "food"
                    for item in actor["knowledge_items"]
                ),
                1,
                actor_id,
            )
            self.assertEqual(
                sum(
                    item["certainty_u64"] > 0
                    and item["physical_spec"]["operation"] == "consume_resource"
                    and item["physical_spec"].get("resource") == "basic_care"
                    for item in actor["knowledge_items"]
                ),
                1,
                actor_id,
            )
            self.assertEqual(
                sum(
                    item["certainty_u64"] > 0
                    and item["physical_spec"]["operation"] == "consume_resource"
                    and item["physical_spec"].get("resource") == "water"
                    for item in actor["knowledge_items"]
                ),
                1,
                actor_id,
            )
            self.assertEqual(
                {
                    item["physical_spec"].get("source_id")
                    for item in actor["knowledge_items"]
                    if item["certainty_u64"] > 0
                    and item["physical_spec"]["operation"] == "gather_resource"
                    and item["physical_spec"].get("source_id")
                    in {
                        "settlement-water",
                        "outpost-water",
                        "settlement-food",
                        "outpost-food",
                    }
                },
                {
                    "settlement-water",
                    "outpost-water",
                    "settlement-food",
                    "outpost-food",
                },
                actor_id,
            )
        for actor_id, expected_paths in {
            "p002": {
                ("field", "route:river"),
                ("route:river", "outpost"),
            },
            "p003": {
                ("river", "route:river"),
                ("route:river", "outpost"),
            },
        }.items():
            self.assertTrue(
                expected_paths.issubset(
                    {
                        (
                            item["physical_spec"].get("from_location_id"),
                            item["physical_spec"].get("to_location_id"),
                        )
                        for item in engine.state["resident_agency"]["actors"][actor_id][
                            "knowledge_items"
                        ]
                        if item["certainty_u64"] > 0
                        and item["physical_spec"]["operation"] == "move"
                        and "thermal" in item["supports_domains"]
                    }
                ),
                actor_id,
            )
        for actor_id, (location_ids, amount) in {
            "p002": (["outpost"], 2),
            "p003": (["route:river", "outpost"], 2),
            "p004": (["settlement"], 1),
            "p006": (["settlement"], 1),
        }.items():
            self.assertEqual(
                len(
                    [
                        rule
                        for rule in engine.state["resident_adult"]["actors"][
                            actor_id
                        ]["rules"]
                        if rule["confidence_u64"] > 0
                        and rule["plan_fragment"]["physical_spec"].get(
                            "operation_domain"
                        )
                        == "body_warming"
                        and rule["applicability"]["location_ids"] == location_ids
                    ]
                ),
                1,
                actor_id,
            )
            self.assertEqual(
                engine.state["accounts"][f"acct:{actor_id}"]["balances"][
                    "thermal_support"
                ],
                amount,
                actor_id,
            )

        basic_care_before = engine.state["accounts"]["acct:p005"]["balances"][
            "basic_care"
        ]
        sink_before = engine.state["accounts"]["sink:consumed"]["balances"].get(
            "basic_care", 0
        )
        engine.advance(1)
        selected = _event(engine, kind="candidate_selected", actor_id="p000")
        settled = _event(engine, kind="action_settled", actor_id="p000")
        self.assertEqual(
            selected["payload"]["candidate"]["signature"],
            "consume:food:acct:p000",
        )
        self.assertEqual(settled["payload"]["status"], "COMPLETED")
        self.assertEqual(settled["payload"]["operation"], "consume_resource")
        p005_generated = _event(
            engine, kind="candidates_generated", actor_id="p005"
        )
        p005_assessed = _event(
            engine, kind="candidate_feasibility_assessed", actor_id="p005"
        )
        p005_selected = _event(
            engine, kind="candidate_selected", actor_id="p005"
        )
        self.assertEqual(
            p005_assessed["payload"]["assessments"][
                "consume:basic_care:acct:p005"
            ]["blocker_codes"],
            ["known_prior_rest_unmet"],
        )
        self.assertEqual(
            p005_generated["payload"]["agency_candidate_origins"][
                "rest:settlement"
            ]["reason"],
            "source-backed-body-recovery-prerequisite",
        )
        self.assertEqual(
            p005_selected["payload"]["candidate"]["signature"],
            "rest:settlement",
        )
        self.assertEqual(
            engine.state["resident_body"]["actors"]["p005"]["support"][
                "last_rest_tick"
            ],
            1,
        )
        self.assertEqual(
            engine.state["accounts"]["acct:p005"]["balances"]["basic_care"],
            basic_care_before,
        )

        engine.advance(1)
        p005_selected = _event(
            engine, kind="candidate_selected", actor_id="p005"
        )
        p005_settled = _event(engine, kind="action_settled", actor_id="p005")
        self.assertEqual(
            p005_selected["payload"]["candidate"]["signature"],
            "consume:basic_care:acct:p005",
        )
        self.assertEqual(p005_settled["payload"]["status"], "COMPLETED")
        self.assertEqual(
            engine.state["accounts"]["acct:p005"]["balances"]["basic_care"],
            basic_care_before - 1,
        )
        self.assertEqual(
            engine.state["accounts"]["sink:consumed"]["balances"]["basic_care"],
            sink_before + 1,
        )
        self.assertEqual(
            engine.state["resident_body"]["actors"]["p005"]["channels"][
                "injury_u64"
            ],
            0,
        )
        replayed = EcosystemEngine.from_events(engine.config, engine.journal.export())
        self.assertEqual(replayed.state, engine.state)
        self.assertEqual(replayed.journal.export(), engine.journal.export())

    # @section:parent-failure-feedback - Settled failure and evidence recovery
    def _assert_settled_seizure_failure_blocks_repeat(self) -> None:
        engine = create_resident_parent_fixture().engine
        engine.record_resident_threat_intent(
            issuer_actor_id="p005",
            target_actor_id="p001",
            wording_token="yield-one-food",
            capability_object_id=CAPABILITY_OBJECT_ID,
        )
        engine.advance(8)

        failures = [
            event
            for event in engine.journal.events
            if event["kind"] == "action_settled"
            and event["actor_id"] == "p005"
            and event["payload"]["reason"] == "source-resource-insufficient"
        ]
        self.assertEqual(len(failures), 1)
        failure = failures[0]
        signature = failure["payload"]["candidate_signature"]
        feedback = [
            event
            for event in engine.journal.events
            if event["kind"] == "resident_learning_source_recorded"
            and event["actor_id"] == "p005"
            and event["payload"]["source"]["failure_reason"]
            == "source-resource-insufficient"
        ]
        self.assertEqual(len(feedback), 1)
        self.assertIn(
            failure["event_id"],
            feedback[0]["payload"]["source"]["evidence_event_ids"],
        )
        for tick in range(failure["tick"] + 1, engine.current_tick + 1):
            generated = next(
                event
                for event in engine.journal.events
                if event["kind"] == "candidates_generated"
                and event["actor_id"] == "p005"
                and event["tick"] == tick
            )
            assessed = next(
                event
                for event in engine.journal.events
                if event["kind"] == "candidate_feasibility_assessed"
                and event["actor_id"] == "p005"
                and event["tick"] == tick
            )
            selected = next(
                event
                for event in engine.journal.events
                if event["kind"] == "candidate_selected"
                and event["actor_id"] == "p005"
                and event["tick"] == tick
            )
            self.assertIn(feedback[0]["event_id"], generated["parent_event_ids"])
            self.assertEqual(
                assessed["payload"]["assessments"][signature],
                {
                    "status": "known_blocked",
                    "blocker_codes": [
                        "settled_source_resource_insufficient_without_new_evidence"
                    ],
                    "uncertainty_codes": [],
                    "physical_commitment_sha256": sha256_json(
                        failure["payload"]["physical_commitment"]
                    ),
                },
            )
            self.assertNotEqual(
                selected["payload"]["candidate"]["signature"], signature
            )

        replayed = EcosystemEngine.from_events(engine.config, engine.journal.export())
        self.assertEqual(replayed.state, engine.state)
        self.assertEqual(replayed.journal.export(), engine.journal.export())

        hidden_change = create_resident_parent_fixture().engine
        hidden_change.record_resident_threat_intent(
            issuer_actor_id="p005",
            target_actor_id="p001",
            wording_token="yield-one-food",
            capability_object_id=CAPABILITY_OBJECT_ID,
        )
        hidden_change.advance(4)
        hidden_change.reducer.state["accounts"]["acct:p001"]["balances"]["food"] = 1
        hidden_change.advance(1)
        hidden_assessment = _event(
            hidden_change, kind="candidate_feasibility_assessed", actor_id="p005"
        )
        self.assertEqual(
            hidden_assessment["payload"]["assessments"][signature]["status"],
            "known_blocked",
        )

    def _assert_observed_replenishment_reopens_one_attempt(self) -> None:
        engine = create_resident_parent_fixture().engine
        engine.record_resident_threat_intent(
            issuer_actor_id="p005",
            target_actor_id="p001",
            # This source identity leaves both ordinary candidates on the
            # nondominated frontier at the recovery step; the registered keyed
            # tie-break (not a forced action) selects the reopened attempt.
            wording_token="yield-food-1",
            resource="food",
            amount_u64=1,
            capability_object_id=CAPABILITY_OBJECT_ID,
        )
        engine.advance(4)
        failure = next(
            event
            for event in reversed(engine.journal.events)
            if event["kind"] == "action_settled"
            and event["actor_id"] == "p005"
            and event["payload"]["reason"] == "source-resource-insufficient"
        )
        signature = failure["payload"]["candidate_signature"]

        sequence_before_replenishment = engine.journal.events[-1]["sequence"]
        replenishment = None
        for _ in range(12):
            engine.advance(1)
            replenishment = next(
                (
                    event
                    for event in reversed(engine.journal.events)
                    if event["kind"] == "resource_transferred"
                    and event["sequence"] > sequence_before_replenishment
                    and event["payload"]["destination_account_id"] == "acct:p001"
                    and event["payload"]["resource"] == "food"
                    and event["payload"].get("operation_domain")
                    == "ecology_gathering"
                ),
                None,
            )
            if replenishment is not None:
                break
        self.assertIsNotNone(replenishment)
        observation = engine.record_resident_threat_resource_observation(
            observer_actor_id="p005",
            target_actor_id="p001",
            resource_event_id=replenishment["event_id"],
        )
        engine.advance(1)

        generated = _event(engine, kind="candidates_generated", actor_id="p005")
        assessed = _event(
            engine, kind="candidate_feasibility_assessed", actor_id="p005"
        )
        compared = _event(engine, kind="candidates_compared", actor_id="p005")
        selected = _event(engine, kind="candidate_selected", actor_id="p005")
        settled = _event(engine, kind="action_settled", actor_id="p005")
        self.assertEqual(
            observation["payload"]["observation"]["source_event_id"],
            replenishment["event_id"],
        )
        recovery_source_id = generated["payload"]["agency_candidate_origins"][
            signature
        ]["source_event_id"]
        self.assertIn(recovery_source_id, generated["parent_event_ids"])
        recovery_source = engine.journal.get(recovery_source_id)
        if recovery_source["kind"] == "observation_recorded":
            self.assertIn(
                replenishment["event_id"],
                recovery_source["payload"]["observed_event_ids"],
            )
        else:
            self.assertEqual(
                recovery_source["kind"], "resident_threat_observation_recorded"
            )
            self.assertEqual(
                recovery_source["payload"]["observation"]["source_event_id"],
                replenishment["event_id"],
            )
        self.assertEqual(
            generated["payload"]["agency_candidate_origins"][signature]["reason"],
            "reopened-by-observed-source-resource-replenishment",
        )
        self.assertEqual(
            assessed["payload"]["assessments"][signature]["status"], "startable"
        )
        self.assertEqual(
            compared["payload"]["comparison"]["nondominated_frontier"],
            sorted([signature, "remain:observe-local"]),
        )
        self.assertTrue(
            compared["payload"]["comparison"]["tie_break_record"]["applied"]
        )
        self.assertEqual(
            compared["payload"]["comparison"]["selected_signature"], signature
        )
        self.assertEqual(selected["payload"]["candidate"]["signature"], signature)
        self.assertEqual(settled["payload"]["candidate_signature"], signature)
        # Recovery governs candidacy and selection. It does not bypass the
        # ordinary World Step arbiter: p001 consumes the just-gathered unit in
        # the same frozen step, so this separately valid attempt loses the
        # shared source-account capacity claim.
        self.assertEqual(settled["payload"]["status"], "REJECTED")
        self.assertEqual(
            settled["payload"]["reason"], "world-step-conflict-not-admitted"
        )

        replayed = EcosystemEngine.from_events(engine.config, engine.journal.export())
        self.assertEqual(replayed.state, engine.state)
        self.assertEqual(replayed.journal.export(), engine.journal.export())

        # A separate timing counterexample proves that the same recovered
        # signature can also complete through the ordinary World Step path.
        # Under the parent calibration the first replenishment is consumed
        # before the recovered attempt wins selection, yielding a second
        # settled insufficiency.  The next public replenishment is therefore
        # the exact new evidence for the successful ordinary attempt.
        completed = create_resident_parent_fixture().engine
        completed.advance(6)
        completed.record_resident_threat_intent(
            issuer_actor_id="p005",
            target_actor_id="p001",
            wording_token="yield-food-recovery-47",
            resource="food",
            amount_u64=1,
            capability_object_id=CAPABILITY_OBJECT_ID,
        )
        completed.advance(25)

        completed_failures = [
            event
            for event in completed.journal.events
            if event["kind"] == "action_settled"
            and event["actor_id"] == "p005"
            and event["payload"]["reason"] == "source-resource-insufficient"
        ]
        self.assertEqual(
            [event["tick"] for event in completed_failures],
            [14, 24],
        )
        completed_failure = completed_failures[-1]
        completed_signature = completed_failure["payload"]["candidate_signature"]
        self.assertEqual(completed_failure["payload"]["status"], "REJECTED")

        public_replenishment = next(
            event
            for event in completed.journal.events
            if event["kind"] == "resource_transferred"
            and event["tick"] == 31
            and event["scope"] == "world"
            and event["actor_id"] == "p001"
            and event["payload"]["source_account_id"] == "env:settlement-food"
            and event["payload"]["destination_account_id"] == "acct:p001"
            and event["payload"]["resource"] == "food"
            and event["payload"]["operation_domain"] == "ecology_gathering"
        )
        self.assertGreater(
            public_replenishment["sequence"], completed_failure["sequence"]
        )
        completed_observation = completed.record_resident_threat_resource_observation(
            observer_actor_id="p005",
            target_actor_id="p001",
            resource_event_id=public_replenishment["event_id"],
        )
        self.assertEqual(
            completed_observation["parent_event_ids"],
            [public_replenishment["event_id"]],
        )
        self.assertEqual(
            completed_observation["payload"]["observation"]["source_event_id"],
            public_replenishment["event_id"],
        )
        completed.advance(1)

        completed_generated = _event(
            completed, kind="candidates_generated", actor_id="p005"
        )
        completed_assessed = _event(
            completed, kind="candidate_feasibility_assessed", actor_id="p005"
        )
        completed_compared = _event(
            completed, kind="candidates_compared", actor_id="p005"
        )
        completed_selected = _event(
            completed, kind="candidate_selected", actor_id="p005"
        )
        completed_attempted = _event(
            completed, kind="action_attempted", actor_id="p005"
        )
        completed_settled = _event(
            completed, kind="action_settled", actor_id="p005"
        )
        completed_origin = completed_generated["payload"][
            "agency_candidate_origins"
        ][completed_signature]
        origin_source = completed.journal.get(completed_origin["source_event_id"])
        if origin_source["kind"] == "observation_recorded":
            self.assertIn(
                public_replenishment["event_id"],
                origin_source["payload"]["observed_event_ids"],
            )
        else:
            self.assertEqual(
                origin_source["kind"],
                "resident_threat_observation_recorded",
            )
            self.assertEqual(
                origin_source["payload"]["observation"]["source_event_id"],
                public_replenishment["event_id"],
            )
        self.assertIn(origin_source["event_id"], completed_generated["parent_event_ids"])
        self.assertEqual(
            completed_origin["reason"],
            "reopened-by-observed-source-resource-replenishment",
        )
        self.assertEqual(
            completed_assessed["payload"]["assessments"][completed_signature][
                "status"
            ],
            "startable",
        )
        self.assertEqual(
            completed_compared["payload"]["comparison"]["nondominated_frontier"],
            sorted([completed_signature, "remain:observe-local"]),
        )
        self.assertEqual(
            completed_compared["payload"]["comparison"]["selected_signature"],
            completed_signature,
        )
        self.assertEqual(
            completed_selected["payload"]["candidate"]["signature"],
            completed_signature,
        )
        self.assertEqual(
            completed_attempted["payload"]["candidate_signature"],
            completed_signature,
        )
        self.assertTrue(completed_attempted["payload"]["feasible_at_attempt"])
        self.assertTrue(
            completed_attempted["payload"]["physically_feasible_at_attempt"]
        )
        self.assertTrue(completed_attempted["payload"]["conflict_admitted"])
        self.assertEqual(
            completed_settled["payload"]["candidate_signature"],
            completed_signature,
        )
        self.assertEqual(completed_settled["payload"]["status"], "COMPLETED")
        self.assertEqual(
            completed_settled["payload"]["reason"], "physical-preconditions-met"
        )

        seizure_transfer = next(
            event
            for event in completed.journal.events
            if event["kind"] == "resource_transferred"
            and event["actor_id"] == "p005"
            and event["payload"]["operation_domain"] == "m7a_resource_seizure"
            and event["payload"]["source_account_id"] == "acct:p001"
            and event["payload"]["destination_account_id"] == "acct:p005"
            and event["payload"]["resource"] == "food"
        )
        self.assertEqual(seizure_transfer["scope"], "world")
        self.assertEqual(
            seizure_transfer["parent_event_ids"], [completed_settled["event_id"]]
        )
        self.assertGreater(seizure_transfer["sequence"], completed_settled["sequence"])

        completed_replay = EcosystemEngine.from_events(
            completed.config, completed.journal.export()
        )
        self.assertEqual(completed_replay.state, completed.state)
        self.assertEqual(
            completed_replay.journal.export(), completed.journal.export()
        )

    # @section:parent-adapter-authority - M7 adapter and zero-write boundaries
    def test_adapter_is_explicit_source_bound_and_zero_authority(self) -> None:
        interpretation = self.chain["interpretation_event"]
        records = interpretation["payload"]["m7a_evidence_adapter_records"]
        self.assertEqual(
            interpretation["payload"]["m7a_evidence_event_ids"],
            [self.m7a_evidence["event_id"]],
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(
            records[0]["schema_version"],
            RESIDENT_M7A_TO_M7B_ADAPTER_SCHEMA_VERSION,
        )
        self.assertEqual(records[0]["authorization_effect"], "none")
        self.assertEqual(
            records[0]["source_commitment_sha256"], sha256_json(self.m7a_evidence)
        )
        self.assertFalse(any(self.engine.state["resident_parent"]["authorizations"].values()))
        self._assert_settled_seizure_failure_blocks_repeat()

    def test_private_or_unversioned_m7a_inputs_fail_closed(self) -> None:
        private_intent = _event(self.engine, kind=THREAT_INTENT_RECORDED)
        with self.assertRaises(ContractViolation):
            adapt_m7a_event_for_coordination(
                private_intent, observer_actor_id="p001"
            )
        tampered = deepcopy(self.m7a_evidence)
        tampered["schema_version"] = "mcsk-ecosystem-event-v9"
        with self.assertRaises(ContractViolation):
            adapt_m7a_event_for_coordination(tampered, observer_actor_id="p001")
        tampered_config = deepcopy(self.engine.config)
        tampered_config["resident_parent"]["calibration_overlay"]["values"][
            "relation_memory_decay_interval_ticks"
        ] = 11
        with self.assertRaisesRegex(
            ContractViolation,
            "resident parent relation memory interval is invalid",
        ):
            validate_config(tampered_config)

        tampered_space = deepcopy(self.engine.config)
        tampered_space["civilization"]["actor_spaces"][
            "p000"
        ] = "space:cedar-house"
        with self.assertRaisesRegex(
            ContractViolation,
            "resident parent initial actor-space binding drifted: p000",
        ):
            validate_config(tampered_space)

        tampered_base = deepcopy(self.engine.config)
        overlay = tampered_base["resident_parent"]["calibration_overlay"]
        overlay["values"]["agency_pack"]["base_content_sha256"] = "0" * 64
        overlay["content_sha256"] = sha256_json(
            {
                key: deepcopy(value)
                for key, value in overlay.items()
                if key != "content_sha256"
            }
        )
        with self.assertRaisesRegex(
            ContractViolation,
            "agency_pack base hash differs from its overlay",
        ):
            validate_config(tampered_base)

        tampered_learning_base = deepcopy(self.engine.config)
        overlay = tampered_learning_base["resident_parent"]["calibration_overlay"]
        overlay["values"]["learning_memory_pack"][
            "base_content_sha256"
        ] = "0" * 64
        overlay["content_sha256"] = sha256_json(
            {
                key: deepcopy(value)
                for key, value in overlay.items()
                if key != "content_sha256"
            }
        )
        with self.assertRaisesRegex(
            ContractViolation,
            "learning_memory_pack base hash differs from its overlay",
        ):
            validate_config(tampered_learning_base)

        tampered_effective = deepcopy(self.engine.config)
        overlay = tampered_effective["resident_parent"]["calibration_overlay"]
        effective_ref = overlay["values"]["agency_pack"]["effective_pack_ref"]
        effective_pack = next(
            pack
            for pack in tampered_effective["resident_agency"][
                "parameter_registry"
            ]["packs"]
            if {
                "pack_id": pack["pack_id"],
                "pack_version": pack["pack_version"],
                "packet_id": pack["packet_id"],
            }
            == effective_ref
        )
        next(
            domain
            for domain in effective_pack["values"]["need_policy"]["domains"]
            if domain["domain"] == "nutrition"
        )["acceptable_min_i64"] = 52
        effective_pack["content_sha256"] = sha256_json(
            {
                key: deepcopy(value)
                for key, value in effective_pack.items()
                if key != "content_sha256"
            }
        )
        overlay["values"]["agency_pack"][
            "effective_content_sha256"
        ] = effective_pack["content_sha256"]
        overlay["content_sha256"] = sha256_json(
            {
                key: deepcopy(value)
                for key, value in overlay.items()
                if key != "content_sha256"
            }
        )
        with self.assertRaisesRegex(
            ContractViolation,
            "agency_pack effective commitment drifted",
        ):
            validate_config(tampered_effective)

        tampered_learning = deepcopy(self.engine.config)
        overlay = tampered_learning["resident_parent"]["calibration_overlay"]
        effective_ref = overlay["values"]["learning_memory_pack"][
            "effective_pack_ref"
        ]
        effective_pack = next(
            pack
            for pack in tampered_learning["resident_learning"][
                "parameter_registries"
            ]["learning_memory_lifecycle"]["packs"]
            if {
                "pack_kind": pack["pack_kind"],
                "pack_id": pack["pack_id"],
                "pack_version": pack["pack_version"],
                "packet_id": pack["packet_id"],
            }
            == effective_ref
        )
        effective_pack["values"]["decay_interval_ticks"] = 19
        effective_pack["content_sha256"] = sha256_json(
            {
                key: deepcopy(value)
                for key, value in effective_pack.items()
                if key != "content_sha256"
            }
        )
        overlay["values"]["learning_memory_pack"][
            "effective_content_sha256"
        ] = effective_pack["content_sha256"]
        overlay["content_sha256"] = sha256_json(
            {
                key: deepcopy(value)
                for key, value in overlay.items()
                if key != "content_sha256"
            }
        )
        with self.assertRaisesRegex(
            ContractViolation,
            "learning_memory_pack effective commitment drifted",
        ):
            validate_config(tampered_learning)

        recall = next(
            event
            for event in self.engine.journal.events
            if event["kind"] == "resident_rule_recalled"
        )
        base_ref = self.engine.state["resident_parent"]["calibration_overlay"][
            "values"
        ]["learning_memory_pack"]["base_pack_ref"]
        nonexistent_ref = deepcopy(base_ref)
        nonexistent_ref["pack_version"] = "v999-forged"
        for forged_ref in (base_ref, nonexistent_ref):
            forged_payload = deepcopy(recall["payload"])
            forged_payload["pack_ref"] = deepcopy(forged_ref)
            state_before_forgery = self.engine.state
            events_before_forgery = self.engine.journal.export()
            head_before_forgery = self.engine.journal.head_hash
            sequence_before_forgery = self.engine.reducer.last_sequence
            with self.assertRaisesRegex(
                ContractViolation, "differs from config authority"
            ):
                self.engine._commit(
                    tick=self.engine.current_tick + 1,
                    phase=recall["phase"],
                    kind=recall["kind"],
                    actor_id=recall["actor_id"],
                    scope=recall["scope"],
                    owner_actor_id=recall["owner_actor_id"],
                    parents=recall["parent_event_ids"],
                    payload=forged_payload,
                    location_id=self.engine.state["actors"][recall["actor_id"]][
                        "location_id"
                    ],
                )
            self.assertEqual(self.engine.state, state_before_forgery)
            self.assertEqual(self.engine.journal.export(), events_before_forgery)
            self.assertEqual(self.engine.journal.head_hash, head_before_forgery)
            self.assertEqual(
                self.engine.reducer.last_sequence, sequence_before_forgery
            )
        self._assert_observed_replenishment_reopens_one_attempt()

    def test_replay_and_certificate_labels_do_not_change_authority(self) -> None:
        events_before = self.engine.journal.export()
        state_before = deepcopy(self.engine.state)
        normal = self.engine.resident_coordination_read_projection(
            audience_actor_id="p001"
        )
        renamed = self.engine.resident_coordination_read_projection(
            audience_actor_id="p001",
            label_overrides={
                "local_leadership": "Renamed local pattern",
                "public_ritual_evidence": "Renamed public presentation",
            },
        )
        self.assertEqual(events_before, self.engine.journal.export())
        self.assertEqual(state_before, self.engine.state)
        self.assertNotEqual(normal, renamed)
        replay = EcosystemEngine.from_events(
            self.engine.config, self.engine.journal.export()
        )
        self.assertEqual(replay.state, self.engine.state)
        self.assertEqual(replay.journal.export(), self.engine.journal.export())


if __name__ == "__main__":
    unittest.main()
