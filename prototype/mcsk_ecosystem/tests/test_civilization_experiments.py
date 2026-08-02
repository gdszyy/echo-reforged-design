from __future__ import annotations

import unittest

from mcsk_ecosystem.civilization_diagnostics import BREAK_CODES
from mcsk_ecosystem.civilization_experiments import (
    CIVILIZATION_EXPERIMENTS,
    _run_e15_world,
    _unique_profile_extreme,
    experiment_e10,
    experiment_e11,
    experiment_e12,
    experiment_e13,
    experiment_e14,
    experiment_e15,
)
from mcsk_ecosystem.civilization_recognition import recognize_civilization_patterns
from mcsk_ecosystem.experiments import Experiment, _aggregate_verdict


EXPLICIT_VARIANT_CHECK_SCOPES = {
    ("E12", "same-discouraging-signal-can-be-violated"):
        "discouraging-signal-violated",
    ("E12", "encouraging-response-is-followed-by-entry"):
        "encouraging-signal-unlocked",
    ("E12", "space-capacity-remains-a-distinct-hard-limit"):
        "capacity-full",
    ("E13", "response-content-not-parent-topology-determines-revision"):
        "non-corrective-response",
    ("E13", "informed-and-uninformed-pair-differs-only-through-source-contact"):
        "literal-copy",
    ("E13", "paired-journal-and-private-diffs-are-contact-scoped"):
        "literal-copy",
}


def _assert_decision_chain(
    test: unittest.TestCase,
    engine,
    decision: dict,
    *,
    expected_signal_event_id: str | None = None,
) -> None:
    observation = engine.journal.get(decision["observation_event_id"])
    interpretation = engine.journal.get(decision["interpretation_event_id"])
    preparation = engine.journal.get(decision["preparation_event_id"])
    candidates = engine.journal.get(decision["candidate_event_id"])
    selection = engine.journal.get(decision["selection_event_id"])
    attempt = engine.journal.get(decision["attempt_event_id"])
    settlement = engine.journal.get(decision["settlement_event_id"])
    profile_event_id = decision["profile_event_id"]

    test.assertIn(observation["event_id"], interpretation["parent_event_ids"])
    test.assertIn(profile_event_id, interpretation["parent_event_ids"])
    test.assertIn(observation["event_id"], preparation["parent_event_ids"])
    test.assertIn(interpretation["event_id"], preparation["parent_event_ids"])
    test.assertIn(profile_event_id, preparation["parent_event_ids"])
    test.assertIn(preparation["event_id"], candidates["parent_event_ids"])
    test.assertIn(profile_event_id, candidates["parent_event_ids"])
    test.assertEqual(selection["parent_event_ids"], [candidates["event_id"]])
    test.assertEqual(attempt["parent_event_ids"], [selection["event_id"]])
    test.assertEqual(settlement["parent_event_ids"], [attempt["event_id"]])
    if decision["fact_event_id"] is not None:
        fact = engine.journal.get(decision["fact_event_id"])
        test.assertIn(settlement["event_id"], fact["parent_event_ids"])
    if expected_signal_event_id is not None:
        test.assertIn(
            expected_signal_event_id,
            observation["payload"]["observed_event_ids"],
        )
        test.assertIn(expected_signal_event_id, observation["parent_event_ids"])
        test.assertEqual(
            observation["payload"]["projection"]["current_signal"][
                "source_event_id"
            ],
            expected_signal_event_id,
        )
        test.assertEqual(
            interpretation["payload"]["interpreted_signal"]["source_event_id"],
            expected_signal_event_id,
        )


class CivilizationExperimentRegistryTests(unittest.TestCase):
    def test_verdict_aggregation_never_promotes_empty_or_unknown_input(self) -> None:
        self.assertEqual(_aggregate_verdict([]), "INCONCLUSIVE")
        self.assertEqual(_aggregate_verdict(["BROKEN"]), "FAIL")
        self.assertEqual(
            _aggregate_verdict(["PASS", "INCONCLUSIVE"]),
            "INCONCLUSIVE",
        )

    def test_registry_exposes_e10_through_e15_as_executable_experiments(self) -> None:
        self.assertEqual(list(CIVILIZATION_EXPERIMENTS), [f"E{index:02d}" for index in range(10, 16)])
        for experiment_id, builder in CIVILIZATION_EXPERIMENTS.items():
            experiment = builder()
            self.assertIsInstance(experiment, Experiment)
            self.assertEqual(experiment.experiment_id, experiment_id)
            self.assertTrue(experiment.variants)
            self.assertTrue(experiment.checks)
            self.assertTrue(all(check.passed for check in experiment.checks), experiment_id)

    def test_declared_check_evidence_resolves_in_its_explicit_ledger_scope(self) -> None:
        consumed_variant_scopes: set[tuple[str, str]] = set()
        for experiment_id, builder in CIVILIZATION_EXPERIMENTS.items():
            experiment = builder()
            ledgers = {
                "primary": {
                    event["event_id"]
                    for event in experiment.primary.journal.events
                },
                **{
                    name: {
                        event["event_id"]
                        for event in engine.journal.events
                    }
                    for name, engine in experiment.variants.items()
                },
            }
            for check in experiment.checks:
                key = (experiment_id, check.check_id)
                scope = EXPLICIT_VARIANT_CHECK_SCOPES.get(key, "primary")
                self.assertIn(scope, ledgers, key)
                cited_ids = set(check.evidence_event_ids)
                self.assertLessEqual(cited_ids, ledgers[scope], key)
                if scope != "primary":
                    consumed_variant_scopes.add(key)
                    self.assertTrue(
                        cited_ids - ledgers["primary"],
                        f"{key} no longer needs its explicit variant scope",
                    )
        self.assertEqual(
            consumed_variant_scopes,
            set(EXPLICIT_VARIANT_CHECK_SCOPES),
        )

    def test_builders_are_deterministic(self) -> None:
        for experiment_id, builder in CIVILIZATION_EXPERIMENTS.items():
            left = builder()
            right = builder()
            self.assertEqual(
                left.primary.journal.canonical_bytes(),
                right.primary.journal.canonical_bytes(),
                experiment_id,
            )
            self.assertEqual(
                left.primary.reducer.snapshot_hash(),
                right.primary.reducer.snapshot_hash(),
                experiment_id,
            )
            self.assertEqual(
                [check.to_dict() for check in left.checks],
                [check.to_dict() for check in right.checks],
                experiment_id,
            )


class CivilizationExperimentScenarioTests(unittest.TestCase):
    def test_e10_recomputes_signal_violation_return_and_body_block(self) -> None:
        experiment = experiment_e10()
        chain = experiment.extra_evidence["primary_chain"]
        control = experiment.extra_evidence["control_chain"]
        journal = experiment.primary.journal

        self.assertEqual(journal.get(chain["request"]["fact_event_id"])["kind"], "signal_emitted")
        self.assertEqual(journal.get(chain["second_request"]["fact_event_id"])["kind"], "signal_emitted")
        self.assertEqual(journal.get(chain["permission"]["fact_event_id"])["kind"], "signal_emitted")
        self.assertEqual(journal.get(chain["refusal"]["fact_event_id"])["kind"], "signal_emitted")
        self.assertEqual(chain["violation"]["status"], "COMPLETED")
        self.assertEqual(
            journal.get(chain["second_return"]["fact_event_id"])["payload"]["after_location"],
            {"kind": "inside_object", "id": "object:travelling-bag"},
        )
        self.assertEqual(journal.get(chain["response"]["fact_event_id"])["kind"], "body_block_changed")
        self.assertEqual((chain["after_response"]["status"], chain["after_response"]["reason"]), ("REJECTED", "body-blocked"))
        self.assertEqual(control["after_response"]["status"], "COMPLETED")

    def test_e10_neutral_signals_flow_through_actor_interpretation(self) -> None:
        experiment = experiment_e10()
        chain = experiment.extra_evidence["primary_chain"]
        engine = experiment.primary

        _assert_decision_chain(self, engine, chain["request"])
        _assert_decision_chain(
            self,
            engine,
            chain["permission"],
            expected_signal_event_id=chain["request"]["fact_event_id"],
        )
        _assert_decision_chain(
            self,
            engine,
            chain["permitted_take"],
            expected_signal_event_id=chain["permission"]["fact_event_id"],
        )
        _assert_decision_chain(self, engine, chain["second_request"])
        _assert_decision_chain(
            self,
            engine,
            chain["refusal"],
            expected_signal_event_id=chain["second_request"]["fact_event_id"],
        )
        _assert_decision_chain(
            self,
            engine,
            chain["violation"],
            expected_signal_event_id=chain["refusal"]["fact_event_id"],
        )
        forms = {
            engine.journal.get(chain[key]["fact_event_id"])["payload"][
                "physical_form"
            ]
            for key in ("request", "second_request", "permission", "refusal")
        }
        for form in forms:
            self.assertFalse(
                {"request", "permission", "refusal", "allow", "deny"}
                & set(form.casefold().split("-"))
            )
        self.assertEqual(
            engine.journal.get(chain["permitted_take"]["interpretation_event_id"])[
                "payload"
            ]["social_reading"],
            "entry-encouraging-gesture",
        )
        self.assertEqual(
            engine.journal.get(chain["violation"]["interpretation_event_id"])[
                "payload"
            ]["social_reading"],
            "entry-discouraging-gesture",
        )

    def test_e11_keeps_detached_storage_and_actor_claims_separate(self) -> None:
        experiment = experiment_e11()
        chain = experiment.extra_evidence["primary_chain"]
        lantern = experiment.primary.state["objects"]["object:stored-lantern"]
        p007_claim = experiment.primary.journal.get(chain["prior_claim"]["claim_event_id"])
        p003_claim = experiment.primary.journal.get(chain["conflicting_claim"]["claim_event_id"])

        self.assertEqual(chain["detached_snapshot"]["prior_custodian_body"]["location_id"], "field")
        self.assertEqual(
            chain["detached_snapshot"]["object"]["location"],
            {"kind": "inside_object", "id": "object:cedar-chest"},
        )
        self.assertNotIn("owner_id", lantern)
        self.assertEqual(p007_claim["scope"], "private")
        self.assertEqual(p007_claim["owner_actor_id"], "p007")
        self.assertEqual(p003_claim["scope"], "private")
        self.assertEqual(p003_claim["owner_actor_id"], "p003")
        self.assertNotEqual(p007_claim["payload"]["claim"], p003_claim["payload"]["claim"])
        self.assertEqual(lantern["custodian_actor_id"], "p003")
        self.assertEqual(lantern["location"], {"kind": "inside_space", "id": "space:cedar-house"})

    def test_e12_request_and_response_are_interpreted_signal_chains(self) -> None:
        experiment = experiment_e12()
        restraint = experiment.extra_evidence["social_restraint_chain"]
        engine = experiment.primary
        request = restraint["request"]
        response = restraint["response"]
        entry = restraint["entry"]

        _assert_decision_chain(self, engine, request)
        _assert_decision_chain(
            self,
            engine,
            response,
            expected_signal_event_id=request["fact_event_id"],
        )
        _assert_decision_chain(
            self,
            engine,
            entry,
            expected_signal_event_id=response["fact_event_id"],
        )
        self.assertEqual(
            engine.journal.get(request["fact_event_id"])["kind"],
            "signal_emitted",
        )
        self.assertEqual(
            engine.journal.get(response["fact_event_id"])["kind"],
            "signal_emitted",
        )
        self.assertEqual(
            engine.journal.get(response["interpretation_event_id"])["payload"][
                "social_reading"
            ],
            "threshold-crossing-query",
        )
        self.assertEqual(
            engine.journal.get(entry["interpretation_event_id"])["payload"][
                "social_reading"
            ],
            "entry-discouraging-gesture",
        )

    def test_e12_open_path_social_choices_and_hard_limits_remain_distinct(self) -> None:
        experiment = experiment_e12()
        restraint = experiment.extra_evidence["social_restraint_chain"]
        intrusion = experiment.extra_evidence[
            "discouraging_signal_violated_chain"
        ]
        permission = experiment.extra_evidence[
            "encouraging_signal_entry_chain"
        ]
        locked = experiment.extra_evidence[
            "discouraging_signal_locked_chain"
        ]
        capacity = experiment.extra_evidence["capacity_chain"]
        intrusion_engine = experiment.variants["discouraging-signal-violated"]
        permission_engine = experiment.variants["encouraging-signal-unlocked"]
        locked_engine = experiment.variants[
            "discouraging-signal-physically-locked"
        ]

        self.assertEqual(restraint["initial_occupants"], ["p000", "p007"])
        self.assertEqual(
            restraint["visitor_profile"],
            permission["visitor_profile"],
        )
        self.assertEqual(
            (
                restraint["entry"]["selected_mode"],
                restraint["entry"]["status"],
                restraint["entry"]["fact_event_id"],
            ),
            ("comply", "COMPLETED", None),
        )
        self.assertNotIn(
            restraint["roles"]["visitor"],
            restraint["occupants_after_entry"],
        )
        self.assertEqual(
            (
                intrusion["entry"]["selected_mode"],
                intrusion["entry"]["status"],
                intrusion_engine.journal.get(
                    intrusion["entry"]["fact_event_id"]
                )["kind"],
            ),
            ("violate", "COMPLETED", "actor_space_changed"),
        )
        self.assertIn(
            intrusion["roles"]["visitor"],
            intrusion["occupants_after_entry"],
        )
        self.assertEqual(
            (
                permission["entry"]["selected_mode"],
                permission["entry"]["status"],
                permission_engine.journal.get(
                    permission["entry"]["fact_event_id"]
                )["kind"],
            ),
            ("direct", "COMPLETED", "actor_space_changed"),
        )
        for engine in (experiment.primary, intrusion_engine, permission_engine):
            portal = engine.state["objects"]["object:cedar-door"]
            self.assertTrue(portal["open"])
            self.assertFalse(portal["locked"])
        self.assertEqual(
            (
                locked["entry"]["selected_mode"],
                locked["entry"]["status"],
                locked["entry"]["reason"],
                locked["entry"]["fact_event_id"],
            ),
            ("violate", "REJECTED", "portal-physically-locked", None),
        )
        self.assertTrue(
            locked_engine.state["objects"]["object:cedar-door"]["locked"]
        )
        self.assertEqual(
            (
                capacity["entry"]["status"],
                capacity["entry"]["reason"],
                capacity["entry"]["fact_event_id"],
            ),
            ("REJECTED", "space-capacity-insufficient", None),
        )
        self.assertEqual(len(capacity["occupants"]), 4)

    def test_e13_revision_requires_corrective_response_content(self) -> None:
        experiment = experiment_e13()
        chain = experiment.extra_evidence["wrong_copy_and_revision_chain"]
        non_corrective = experiment.extra_evidence[
            "non_corrective_response_chain"
        ]
        non_corrective_engine = experiment.variants["non-corrective-response"]
        response_id = chain["social_response"]["fact_event_id"]
        revision = experiment.primary.journal.get(chain["second_learning"]["memory_event_id"])

        self.assertEqual(chain["first_learning"]["variant"], "altered-copy")
        self.assertFalse(chain["same_source_without_response"]["revision_applied"])
        self.assertEqual(
            chain["same_source_without_response"]["memory_event_id"],
            chain["first_learning"]["memory_event_id"],
        )
        self.assertEqual(chain["second_learning"]["variant"], "literal-copy")
        self.assertTrue(chain["second_learning"]["revision_applied"])
        self.assertEqual(
            chain["second_learning"]["response_assessment"]["classification"],
            "visible-copy-correction",
        )
        self.assertTrue(
            chain["second_learning"]["response_assessment"][
                "content_changes_copy"
            ]
        )
        self.assertEqual(revision["kind"], "practice_memory_revised")
        self.assertIn(response_id, revision["parent_event_ids"])
        self.assertIn(
            chain["first_learning"]["memory_event_id"],
            revision["parent_event_ids"],
        )
        self.assertEqual(revision["payload"]["revision_response_event_id"], response_id)
        self.assertEqual(
            experiment.primary.journal.get(chain["revised_use"]["fact_event_id"])["payload"]["physical_form"],
            "ring-threshold-bell",
        )
        self.assertFalse(non_corrective["second_learning"]["revision_applied"])
        self.assertEqual(
            non_corrective["second_learning"]["response_assessment"][
                "classification"
            ],
            "visible-non-corrective-response",
        )
        self.assertEqual(
            non_corrective["second_learning"]["memory_event_id"],
            non_corrective["first_learning"]["memory_event_id"],
        )
        self.assertEqual(
            non_corrective_engine.journal.get(
                non_corrective["revised_use"]["fact_event_id"]
            )["payload"]["physical_form"],
            non_corrective_engine.journal.get(
                non_corrective["first_use"]["fact_event_id"]
            )["payload"]["physical_form"],
        )
        for engine, outcome in (
            (experiment.primary, chain),
            (non_corrective_engine, non_corrective),
        ):
            response_fact_id = outcome["social_response"]["fact_event_id"]
            self.assertIn(
                outcome["first_use"]["fact_event_id"],
                {
                    event["event_id"]
                    for event in engine.journal.trace(response_fact_id)["events"]
                },
            )
            self.assertIn(
                response_fact_id,
                engine.journal.get(
                    outcome["second_learning"]["observation_event_id"]
                )["parent_event_ids"],
            )

    def test_e13_matched_control_proves_only_contact_descendants_differ(self) -> None:
        experiment = experiment_e13()
        literal = experiment.extra_evidence["literal_copy_chain"]
        control = experiment.extra_evidence["no_transmission_chain"]
        proof = experiment.extra_evidence["paired_control_proof"]
        literal_engine = experiment.variants["literal-copy"]
        control_engine = experiment.variants["no-transmission"]

        self.assertEqual(literal["initial_receipt"], control["initial_receipt"])
        self.assertEqual(
            set(literal["initial_receipt"]),
            {
                "seed",
                "config_sha256",
                "root_payload_sha256",
                "root_event_hash",
                "physical_state_sha256",
                "physical_state_snapshot",
                "complete_state_sha256",
                "complete_state_snapshot",
                "initial_journal_sha256",
                "initial_journal_snapshot",
                "profile_values_sha256",
                "profile_values_snapshot",
                "profile_event_ids",
                "config_snapshot",
                "selected_roles",
            },
        )
        self.assertTrue(proof["initial_receipts_equal"])
        self.assertTrue(proof["same_profile_event_id"])
        self.assertTrue(proof["same_decision_cue"])
        self.assertEqual(literal["external_schedule"], control["external_schedule"])
        self.assertEqual(
            proof["complete_initial_field_differences"],
            {
                "config": [],
                "state": [],
                "physical_state": [],
                "initial_journal": [],
            },
        )
        self.assertEqual(proof["stable_actor_profile_field_differences"], [])
        self.assertEqual(proof["external_schedule_field_differences"], [])
        self.assertEqual(
            [
                item["pointer"]
                for item in proof["treatment_assignment_field_differences"]
            ],
            ["/source_contact_enabled"],
        )
        self.assertEqual(
            {
                item["treatment_value"]
                for item in proof["treatment_assignment_field_differences"]
            },
            {True},
        )
        self.assertEqual(
            {
                item["control_value"]
                for item in proof["treatment_assignment_field_differences"]
            },
            {False},
        )
        self.assertTrue(all(proof["contact_direct_parent_proof"].values()))
        self.assertEqual(len(proof["treatment_descendant_proof"]), 8)
        self.assertTrue(all(proof["treatment_descendant_proof"].values()))
        journal_diff = proof["normalized_journal_diff"]
        self.assertEqual(
            journal_diff["shared_before_assignment_field_differences"],
            [],
        )
        self.assertTrue(journal_diff["post_assignment_event_alignment"])
        self.assertEqual(
            [
                event["kind"]
                for event in journal_diff["treatment_only_contact_events"]
            ],
            [
                "decision_boundary_opened",
                "observation_recorded",
                "interpretation_formed",
                "practice_memory_recorded",
            ],
        )
        self.assertEqual(
            [
                item["event_kind"]
                for item in journal_diff["post_assignment_differing_events"]
            ],
            [
                "action_prepared",
                "candidates_generated",
                "candidate_selected",
                "action_attempted",
                "action_settled",
                "signal_emitted",
            ],
        )
        self.assertTrue(
            all(
                item["treatment_descends_from_contact"]
                for item in journal_diff["post_assignment_differing_events"]
            )
        )
        private_diff = proof["normalized_private_field_diff"]
        self.assertTrue(private_diff["all_differences_contact_scoped"])
        self.assertTrue(private_diff["field_differences"])
        self.assertEqual(
            {
                item["pointer"].split("/")[1]
                for item in private_diff["field_differences"]
            },
            {literal["roles"]["literal_actor"]},
        )
        self.assertLessEqual(
            {
                item["pointer"].split("/")[2]
                for item in private_diff["field_differences"]
            },
            set(private_diff["allowed_field_roots"]),
        )
        differences = proof["candidate_payload_json_pointer_differences"]
        self.assertTrue(differences)
        allowed_roots = {
            "activated_memory_event_ids",
            "candidate_body_effect_commitments",
            "candidate_physical_commitments",
            "candidate_projection_sha256",
            "candidates",
            "decision_context_sha256",
            "memory_candidate_contributions",
            "private_store_head_commitment_sha256",
            "private_store_revision_u64",
            "profile_candidate_contributions",
        }
        self.assertLessEqual(
            {
                item["pointer"].split("/", 2)[1]
                for item in differences
            },
            allowed_roots,
        )
        literal_candidates = literal_engine.journal.get(
            literal["use"]["candidate_event_id"]
        )
        control_candidates = control_engine.journal.get(
            control["use"]["candidate_event_id"]
        )
        self.assertTrue(
            literal_candidates["payload"]["activated_memory_event_ids"]
        )
        self.assertEqual(
            control_candidates["payload"]["activated_memory_event_ids"],
            [],
        )
        self.assertEqual(literal["use"]["selected_mode"], "follow")
        self.assertEqual(control["use"]["selected_mode"], "ask")
        self.assertEqual(
            literal["final_physical_hash"],
            control["final_physical_hash"],
        )

    def test_e13_role_selection_uses_profiles_and_rejects_identity_ties(self) -> None:
        low_profile = {
            "copy_precision_u64": 1,
            "threshold_caution_u64": 2,
            "response_assertiveness_u64": 3,
            "effort_sensitivity_u64": 4,
            "ambiguity_tolerance_u64": 5,
            "choice_seed_u64": 6,
        }
        high_profile = {
            "copy_precision_u64": 7,
            "threshold_caution_u64": 8,
            "response_assertiveness_u64": 9,
            "effort_sensitivity_u64": 10,
            "ambiguity_tolerance_u64": 11,
            "choice_seed_u64": 12,
        }
        profiles = {"person-z": low_profile, "person-a": high_profile}
        selected = _unique_profile_extreme(
            profiles,
            role="metamorphic",
            score=lambda actor_id: tuple(profiles[actor_id].values()),
            maximum=False,
        )
        renamed_profiles = {"person-a": low_profile, "person-z": high_profile}
        renamed = _unique_profile_extreme(
            renamed_profiles,
            role="metamorphic",
            score=lambda actor_id: tuple(renamed_profiles[actor_id].values()),
            maximum=False,
        )
        self.assertEqual(selected, "person-z")
        self.assertEqual(renamed, "person-a")
        with self.assertRaisesRegex(
            AssertionError,
            "do not uniquely select",
        ):
            tied_profiles = {
                "person-a": low_profile,
                "person-z": dict(low_profile),
            }
            _unique_profile_extreme(
                tied_profiles,
                role="metamorphic",
                score=lambda actor_id: tuple(tied_profiles[actor_id].values()),
                maximum=False,
            )

    def test_e14_profile_based_support_opposition_and_strategic_choice(self) -> None:
        experiment = experiment_e14()
        chain = experiment.extra_evidence["primary_chain"]
        control = experiment.extra_evidence["control_chain"]
        self.assertEqual(chain["support"]["selected_mode"], "follow")
        self.assertEqual(chain["opposition"]["selected_mode"], "oppose")
        self.assertEqual(chain["strategic_choice"]["selected_mode"], "follow")
        self.assertEqual(control["strategic_choice"]["selected_mode"], "violate")
        for decision_name in ("support", "opposition", "strategic_choice"):
            decision = chain[decision_name]
            _assert_decision_chain(self, experiment.primary, decision)
            profile_event_id = decision["profile_event_id"]
            self.assertEqual(
                experiment.primary.journal.get(profile_event_id)["kind"],
                "actor_profile_seeded",
            )
        strategic_preparation = experiment.primary.journal.get(
            chain["strategic_choice"]["preparation_event_id"]
        )
        self.assertIn(
            chain["expectation"]["expectation_event_id"],
            strategic_preparation["parent_event_ids"],
        )
        self.assertEqual(
            strategic_preparation["payload"]["expectation_event_id"],
            chain["expectation"]["expectation_event_id"],
        )
        self.assertIn(
            chain["learning"][chain["roles"]["supporter"]]["memory_event_id"],
            experiment.primary.journal.get(
                chain["support"]["candidate_event_id"]
            )["payload"]["activated_memory_event_ids"],
        )

    def test_e14_body_exclusion_differs_from_signal_and_can_be_released(self) -> None:
        experiment = experiment_e14()
        chain = experiment.extra_evidence["primary_chain"]
        control = experiment.extra_evidence["control_chain"]
        control_engine = experiment.variants["spoken-response-without-exclusion"]
        body_response = experiment.primary.journal.get(
            chain["response"]["fact_event_id"]
        )
        signal_response = control_engine.journal.get(
            control["response"]["fact_event_id"]
        )

        self.assertEqual(chain["initial_receipt"], control["initial_receipt"])
        self.assertEqual(body_response["kind"], "body_block_changed")
        self.assertEqual(
            body_response["payload"]["after_blocker_actor_id"],
            chain["roles"]["dissenter"],
        )
        self.assertEqual(signal_response["kind"], "signal_emitted")
        self.assertEqual(
            (
                chain["entrant_first"]["status"],
                chain["entrant_first"]["reason"],
            ),
            ("REJECTED", "portal-body-blocked"),
        )
        self.assertEqual(control["entrant_first"]["status"], "COMPLETED")
        self.assertFalse(control_engine.state["body_blocks"])
        _assert_decision_chain(
            self,
            experiment.primary,
            chain["release_response"],
            expected_signal_event_id=chain["release_request"]["fact_event_id"],
        )
        release_fact = experiment.primary.journal.get(
            chain["release_response"]["fact_event_id"]
        )
        self.assertEqual(chain["release_response"]["selected_mode"], "accommodate")
        self.assertEqual(release_fact["kind"], "body_block_changed")
        self.assertIsNone(release_fact["payload"]["after_blocker_actor_id"])
        self.assertEqual(chain["entrant_after_release"]["status"], "COMPLETED")
        self.assertEqual(chain["entrant_exit"]["status"], "COMPLETED")

    def test_e14_generic_loop_has_three_tick_bidirectional_certificate(self) -> None:
        experiment = experiment_e14()
        chain = experiment.extra_evidence["primary_chain"]
        loop = chain["interaction_loop"]
        certificate = experiment.extra_evidence["stable_boundary_certificate"]
        supporter = chain["roles"]["supporter"]
        entrant = chain["roles"]["entrant"]

        self.assertEqual(len(loop), 3)
        self.assertEqual(
            [item["responder_actor_id"] for item in loop],
            [entrant, supporter, entrant],
        )
        for item in loop:
            decision = item["decision"]
            _assert_decision_chain(
                self,
                experiment.primary,
                decision,
                expected_signal_event_id=item["input_signal_event_id"],
            )
            self.assertGreater(
                len(
                    experiment.primary.journal.get(
                        decision["candidate_event_id"]
                    )["payload"]["candidates"]
                ),
                1,
            )
            self.assertEqual(
                experiment.primary.journal.get(
                    decision["fact_event_id"]
                )["kind"],
                "signal_emitted",
            )
        self.assertEqual(len({item["decision"]["tick"] for item in loop}), 3)
        self.assertIsNotNone(certificate)
        self.assertEqual(certificate["status"], "RECOGNIZED")
        self.assertEqual(certificate["verdict"], "PASS")
        self.assertTrue(
            certificate["threshold"]["requires_bidirectional_actual_interaction"]
        )
        self.assertGreaterEqual(
            certificate["observed"]["recorded_interaction_count"],
            certificate["threshold"][
                "minimum_recorded_interaction_count_per_pair"
            ],
        )
        self.assertGreaterEqual(
            certificate["observed"]["distinct_tick_count"],
            certificate["threshold"]["minimum_distinct_tick_count_per_pair"],
        )
        self.assertEqual(
            set(certificate["findings"]["participant_actor_ids"]),
            {supporter, entrant},
        )
        self.assertTrue(
            chain["recognition"]["input_integrity"]["read_only_verified"]
        )

    def test_e15_runs_recognition_narrative_privacy_and_first_break_diagnostics(self) -> None:
        experiment = experiment_e15()
        recognition = experiment.extra_evidence["recognition"]
        diagnostics = experiment.extra_evidence["diagnostics"]
        p003_view = experiment.extra_evidence["p003_private_view"]
        p007_view = experiment.extra_evidence["p007_private_view"]
        chain = experiment.extra_evidence["world_chain"]

        self.assertTrue(recognition["succeeded"])
        self.assertTrue(recognition["read_only"])
        self.assertGreaterEqual(recognition["output"]["recognized_category_count"], 2)
        accepted = experiment.extra_evidence["accepted_narrative_artifact"]
        self.assertEqual(len(accepted["sentences"]), 1)
        accepted_sentence = accepted["sentences"][0]
        readable_world = experiment.extra_evidence["world_story"]["sentences"]
        readable_claim_ids = {
            sentence["claim_id"]
            for sentence in [readable_world[0], *readable_world[-23:]]
        }
        self.assertIn(accepted_sentence["claim_id"], readable_claim_ids)
        practice_evidence = {
            event_id
            for conclusion in recognition["output"]["categories"][
                "practice_transmission"
            ]
            if conclusion["scope_ref"] == "object:mine-warning-mark"
            for event_id in conclusion["evidence_event_ids"]
        }
        self.assertTrue(
            practice_evidence.intersection(accepted_sentence["evidence_event_ids"])
        )
        self.assertEqual(tuple(BREAK_CODES), tuple(experiment.variables["required_first_break_codes"]))
        self.assertTrue(
            all(
                item["succeeded"]
                and item["read_only"]
                and item["output"]["first_break_code"] == item["expected_first_break"]
                for item in diagnostics
            )
        )
        self.assertTrue(any(item["output"]["status"] == "PASS" for item in diagnostics))
        self.assertTrue(any(item["output"]["status"] == "FAIL" for item in diagnostics))
        self.assertEqual(
            {
                item["output"]["first_break_code"]
                for item in diagnostics
                if item["output"]["first_break_code"] is not None
            },
            set(BREAK_CODES),
        )
        self.assertTrue(all(item["output"]["completion_is_not_evidence"] for item in diagnostics))

        p003_claim_id = chain["p003_claim"]["claim_event_id"]
        self.assertIn(p003_claim_id, p003_view["drilldown_event_ids"])
        self.assertNotIn(p003_claim_id, p007_view["drilldown_event_ids"])
        self.assertTrue(p007_view["other_actor_private_versions_omitted"])
        self.assertEqual(experiment.extra_evidence["negative_narrative_gate"]["status"], "PASS")
        self.assertTrue(experiment.extra_evidence["world_story"]["text"])
        self.assertTrue(experiment.extra_evidence["p003_story"]["text"])
        self.assertTrue(experiment.extra_evidence["p003_story"]["sentences"])
        self.assertTrue(
            all(
                sentence["event_ids"]
                for sentence in experiment.extra_evidence["world_story"]["sentences"]
            )
        )

    def test_e15_cooperation_is_profile_selected_and_receiver_driven(self) -> None:
        engine, chain = _run_e15_world()
        roles = chain["roles"]
        seed = chain["cooperation_seed"]
        loop = chain["cooperation_interaction_loop"]
        seed_fact = engine.journal.get(seed["fact_event_id"])

        self.assertEqual(len(loop), 3)
        self.assertEqual(seed_fact["kind"], "signal_emitted")
        self.assertEqual(seed_fact["payload"]["physical_form"], "alternating-hand-tap")
        self.assertNotEqual(seed_fact["payload"]["operation_domain"], "support")
        self.assertFalse(
            any(
                "shared-work" in str(event["payload"])
                for event in engine.journal.events
            )
        )
        self.assertTrue(
            all(
                "actor_id" not in predicate
                for predicate in roles["selection_predicates"].values()
            )
        )

        expected_responder = seed_fact["payload"]["recipient_actor_id"]
        input_signal_id = seed_fact["event_id"]
        observed_signal_ids: list[str] = []
        for item in loop:
            self.assertEqual(item["responder_actor_id"], expected_responder)
            self.assertEqual(item["input_signal_event_id"], input_signal_id)
            _assert_decision_chain(
                self,
                engine,
                item["decision"],
                expected_signal_event_id=input_signal_id,
            )
            observation = engine.journal.get(
                item["decision"]["observation_event_id"]
            )
            self.assertIn(input_signal_id, observation["payload"]["observed_event_ids"])
            observed_signal_ids.append(input_signal_id)
            emitted = engine.journal.get(item["decision"]["fact_event_id"])
            self.assertEqual(emitted["kind"], "signal_emitted")
            expected_responder = emitted["payload"]["recipient_actor_id"]
            input_signal_id = emitted["event_id"]

        recognition = recognize_civilization_patterns(
            engine.journal.events, engine.state
        )
        boundary = recognition["category_summaries"]["stable_cooperation_boundary"]
        self.assertEqual(boundary["status"], "RECOGNIZED")
        certificate = next(
            conclusion
            for conclusion in recognition["categories"][
                "stable_cooperation_boundary"
            ]
            if conclusion["status"] == "RECOGNIZED"
        )
        self.assertEqual(
            certificate["observed"]["recorded_interaction_count"], 3
        )
        self.assertTrue(set(observed_signal_ids).issubset(certificate["evidence_event_ids"]))


if __name__ == "__main__":
    unittest.main()
