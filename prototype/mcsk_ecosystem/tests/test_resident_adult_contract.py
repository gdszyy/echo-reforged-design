from copy import deepcopy
import unittest

from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.resident_action import PARAMETER_STATUS_CALIBRATION_ONLY
from mcsk_ecosystem.resident_adult import (
    EVIDENCE_REVISION_EXPLORATION_OPENNESS,
    GOAL_PERSISTENCE_SWITCH_COST,
    HARM_AVERSION_ESCALATION_THRESHOLD,
    NAMED_OTHER_COMMITMENT_COST_BEARING,
    PACK_KIND_INTEGRATION,
    PACK_KIND_PERSONALITY,
    PACK_KIND_RULE_SEEDS,
    PERSONALITY_RESPONSIBILITIES,
    RECIPROCITY_COOPERATION_SENSITIVITY,
    RESIDENT_ADULT_EXECUTION_SCHEMA_VERSION,
    RESIDENT_ADULT_PERSONALITY_SCHEMA_VERSION,
    RESIDENT_ADULT_RULE_SCHEMA_VERSION,
    RISK_UNCERTAINTY_TOLERANCE,
    RULE_SOURCE_TYPES,
    assess_personality_responsibility,
    build_resident_adult_contract,
    build_resident_adult_parameter_pack,
    modulate_goal_persistence_policy,
    modulate_comparison_evidence,
    pack_ref,
    project_rule_to_agency_knowledge,
    rule_is_callable,
    validate_adult_rule_seed,
)
from mcsk_ecosystem.resident_body import CALIBRATION_MODE


SEED = 2026080503
FIXTURE_ID = "mcsk-resident-adult-contract-calibration-v1"
STOP_RULE = "stop-after-m4b-contract-and-axis-counterfactuals"


def _preregistration() -> dict:
    return {
        "mode": CALIBRATION_MODE,
        "fixture_set_id": FIXTURE_ID,
        "seeds": [SEED],
        "observation_window_ticks": 12,
        "tolerance_u64": 0,
        "stop_rule": STOP_RULE,
    }


def _rule(actor_id: str, source_type: str, index: int) -> dict:
    return {
        "schema_version": RESIDENT_ADULT_RULE_SCHEMA_VERSION,
        "rule_id": f"rule-{source_type}-{index}",
        "source": {
            "type": source_type,
            "ref": f"M4B:{source_type}:{actor_id}:{index}",
            "lineage": [f"prewindow:{source_type}:{actor_id}:{index}"],
        },
        "confidence_u64": 70 + index,
        "applicability": {
            "domains": ["nutrition"],
            "location_ids": [],
            "actor_stages": ["capable"],
            "preconditions": ["owner-has-known-food"],
        },
        "goal_contributions": {
            "domains": ["nutrition"],
            "expected_relief_u64": 60,
        },
        "plan_fragment": {
            "physical_spec": {
                "operation": "consume_resource",
                "resource": "food",
                "source_account_id": f"acct:{actor_id}",
                "destination_account_id": "sink:consumed",
                "amount": 1,
                "target_actor_id": actor_id,
                "operation_domain": "food_consumption",
            },
            "expected_observables": ["owned-food-decreases"],
            "expected_failures": ["known-food-unavailable"],
        },
        "requirements": {
            "capabilities": ["consume"],
            "affordances": ["owned-food"],
        },
        "cost_risk_delay": {
            "effort_u64": 5,
            "risk_u64": 1,
            "delay_ticks": 0,
        },
        "lifecycle": {
            "status": "active",
            "update_policy": "frozen_for_m4b_no_runtime_update",
        },
    }


def _rules_for(actor_id: str) -> list[dict]:
    return [
        _rule(actor_id, source_type, index)
        for index, source_type in enumerate(RULE_SOURCE_TYPES)
    ]


def _priors(base: int = 50) -> dict:
    return {responsibility: base for responsibility in PERSONALITY_RESPONSIBILITIES}


def _pack(pack_kind: str, values: dict) -> dict:
    return build_resident_adult_parameter_pack(
        pack_kind=pack_kind,
        pack_id=f"m4b-{pack_kind}-calibration",
        pack_version="1.0.0",
        owner="resident-agency-owner",
        status=PARAMETER_STATUS_CALIBRATION_ONLY,
        source="REQ-20260804-resident-agency-system#packet-4b-first-checkpoint",
        preregistration=_preregistration(),
        values=values,
    )


def _contract() -> dict:
    integration = _pack(
        PACK_KIND_INTEGRATION,
        {
            "upstream_agency_pack_ref": {
                "pack_id": "m4a-agency-calibration",
                "pack_version": "1.0.0",
                "packet_id": "M4A",
            },
            "adult_stage": "capable",
            "rule_projection_semantics": "active-applicable-owner-rule-to-m4a-knowledge-only",
            "legacy_profile_migration": "disabled-explicit-adapter-required",
            "legacy_practice_migration": "disabled-explicit-adapter-required",
            "choice_seed_policy": "forbidden-not-personality",
            "newborn_policy": "empty-age-appropriate-container-no-adult-seeds",
        },
    )
    personality = _pack(
        PACK_KIND_PERSONALITY,
        {
            "schema_version": RESIDENT_ADULT_PERSONALITY_SCHEMA_VERSION,
            "scale_min_u64": 0,
            "scale_max_u64": 100,
            "neutral_u64": 50,
            "update_policy": "frozen_for_m4b_no_runtime_update",
            "assignment_policy": "explicit-fixture-matrix-not-id-derived",
            "priors_by_actor": {"p000": _priors()},
        },
    )
    rules = _pack(
        PACK_KIND_RULE_SEEDS,
        {
            "schema_version": RESIDENT_ADULT_RULE_SCHEMA_VERSION,
            "confidence_scale_u64": 100,
            "minimum_callable_confidence_u64": 60,
            "source_types": list(RULE_SOURCE_TYPES),
            "forbidden_social_tokens": sorted(
                {
                    "leader",
                    "group",
                    "obedience",
                    "legitimacy",
                    "priest",
                    "sacred",
                    "ownership",
                    "violence",
                    "social-outcome",
                    "personality-type",
                }
            ),
            "rules_by_actor": {"p000": _rules_for("p000")},
        },
    )
    packs = {
        PACK_KIND_INTEGRATION: integration,
        PACK_KIND_PERSONALITY: personality,
        PACK_KIND_RULE_SEEDS: rules,
    }
    execution = {
        "schema_version": RESIDENT_ADULT_EXECUTION_SCHEMA_VERSION,
        "mode": CALIBRATION_MODE,
        "fixture_set_id": FIXTURE_ID,
        "seed": SEED,
        "observation_window_ticks": 12,
        "tolerance_u64": 0,
        "stop_rule": STOP_RULE,
        "pack_refs": {kind: pack_ref(pack) for kind, pack in packs.items()},
    }
    return build_resident_adult_contract(
        registries={kind: [pack] for kind, pack in packs.items()},
        execution=execution,
        actor_stages={"p000": "capable", "p001": "dependent"},
        config_seed=SEED,
    )


class ResidentAdultRuleContractTests(unittest.TestCase):
    def test_four_sources_are_explicit_and_project_to_frozen_m4a_shape(self) -> None:
        rules = _rules_for("p000")
        self.assertEqual({item["source"]["type"] for item in rules}, set(RULE_SOURCE_TYPES))
        for rule in rules:
            validated = validate_adult_rule_seed(
                rule, actor_id="p000", confidence_scale_u64=100
            )
            projected = project_rule_to_agency_knowledge(
                validated,
                actor_id="p000",
                source_event_id="event:adult-rules-p000",
            )
            self.assertEqual(
                set(projected),
                {
                    "knowledge_id",
                    "source_event_id",
                    "certainty_u64",
                    "supports_domains",
                    "physical_spec",
                },
            )
            self.assertEqual(projected["source_event_id"], "event:adult-rules-p000")

    def test_rule_rejects_social_answer_and_runtime_forged_prewindow_history(self) -> None:
        social = _rule("p000", "ordinary_life_knowledge", 0)
        social["rule_id"] = "leader-obedience-rule"
        with self.assertRaisesRegex(ContractViolation, "forbidden social answer"):
            validate_adult_rule_seed(social, actor_id="p000", confidence_scale_u64=100)

        forged = _rule("p000", "prewindow_personal_experience", 0)
        forged["source"]["lineage"] = ["event:pretend-success"]
        with self.assertRaisesRegex(ContractViolation, "cannot forge runtime event"):
            validate_adult_rule_seed(forged, actor_id="p000", confidence_scale_u64=100)

    def test_rule_callability_is_stage_location_and_confidence_bounded(self) -> None:
        rule = _rule("p000", "body_instinct", 0)
        rule["confidence_u64"] = 55
        callable_low, reason_low, minimum_low = rule_is_callable(
            rule,
            actor_stage="capable",
            location_id="settlement",
            exploration_openness_u64=0,
            minimum_confidence_u64=60,
        )
        callable_high, reason_high, minimum_high = rule_is_callable(
            rule,
            actor_stage="capable",
            location_id="settlement",
            exploration_openness_u64=50,
            minimum_confidence_u64=60,
        )
        self.assertFalse(callable_low)
        self.assertEqual(reason_low, "confidence-below-personality-adjusted-threshold")
        self.assertEqual(minimum_low, 60)
        self.assertTrue(callable_high)
        self.assertEqual(reason_high, "active-applicable-source-backed-rule")
        self.assertEqual(minimum_high, 50)
        newborn, newborn_reason, _ = rule_is_callable(
            rule,
            actor_stage="dependent",
            location_id="settlement",
            exploration_openness_u64=100,
            minimum_confidence_u64=60,
        )
        self.assertFalse(newborn)
        self.assertEqual(newborn_reason, "actor-stage-outside-rule-domain")

    def test_contract_exactly_covers_capable_adults_and_excludes_dependents(self) -> None:
        contract = _contract()
        personality_pack = contract["parameter_registries"][PACK_KIND_PERSONALITY][
            "packs"
        ][0]
        self.assertEqual(
            set(personality_pack["values"]["priors_by_actor"]), {"p000"}
        )
        self.assertNotIn("choice_seed_u64", repr(contract))


class ResidentAdultPersonalityCounterfactualTests(unittest.TestCase):
    CONTEXTS = {
        RISK_UNCERTAINTY_TOLERANCE: (
            "nutrition_uncertain_affordance",
            "thermal_uncertain_exposure",
        ),
        RECIPROCITY_COOPERATION_SENSITIVITY: (
            "observed_shared_work",
            "observed_resource_return",
        ),
        NAMED_OTHER_COMMITMENT_COST_BEARING: (
            "named_other_need_evidence",
            "own_public_commitment_evidence",
        ),
        HARM_AVERSION_ESCALATION_THRESHOLD: (
            "known_activity_injury",
            "known_irreversible_exposure",
        ),
        GOAL_PERSISTENCE_SWITCH_COST: (
            "nutrition_interrupted_by_thermal",
            "thermal_interrupted_by_nutrition",
        ),
        EVIDENCE_REVISION_EXPLORATION_OPENNESS: (
            "weak_counterevidence",
            "low_confidence_new_affordance",
        ),
    }

    def test_each_axis_has_two_non_synonymous_contexts_and_no_action_output(self) -> None:
        effect_kinds = set()
        for responsibility, kinds in self.CONTEXTS.items():
            outputs = []
            for index, kind in enumerate(kinds):
                context = {
                    "context_id": f"{responsibility}:{kind}",
                    "kind": kind,
                    "base_u64": 20 + index,
                    "evidence_u64": 60,
                    "secondary_u64": 40,
                }
                low = assess_personality_responsibility(responsibility, 20, context)
                high = assess_personality_responsibility(responsibility, 80, context)
                self.assertNotEqual(low["output_u64"], high["output_u64"])
                self.assertNotIn("action", low)
                self.assertNotIn("candidate", low)
                effect_kinds.add(low["effect_kind"])
                outputs.append((low["context_kind"], high["output_u64"]))
            self.assertNotEqual(outputs[0][0], outputs[1][0])
        self.assertEqual(len(effect_kinds), len(self.CONTEXTS))

    def test_comparison_modulation_changes_only_subjective_risk_and_uncertainty(self) -> None:
        priors = _priors()
        evidence = {
            "progress_kind": "direct",
            "time_to_effect_ticks": 1,
            "reversibility": "reversible",
            "risk_u64": 20,
            "uncertainty_u64": 30,
            "resource_opportunity_cost_u64": 4,
        }
        adjusted = modulate_comparison_evidence(priors, evidence)
        self.assertEqual(adjusted["progress_kind"], evidence["progress_kind"])
        self.assertEqual(
            adjusted["resource_opportunity_cost_u64"],
            evidence["resource_opportunity_cost_u64"],
        )
        self.assertNotIn("action", adjusted)
        self.assertNotIn("signature", adjusted)

        only_risk = deepcopy(priors)
        only_risk[RISK_UNCERTAINTY_TOLERANCE] = 80
        risk_changed = modulate_comparison_evidence(only_risk, evidence)
        self.assertNotEqual(
            adjusted["uncertainty_u64"], risk_changed["uncertainty_u64"]
        )
        self.assertEqual(adjusted["risk_u64"], risk_changed["risk_u64"])

    def test_goal_persistence_changes_only_switch_horizon(self) -> None:
        policy = {
            "schema_version": "mcsk-resident-agency-goal-policy-v1",
            "emergency_horizon_ticks": 10,
            "domain_context_order": ["nutrition", "thermal"],
            "targets": [],
        }
        low, low_adjustment = modulate_goal_persistence_policy(20, policy)
        high, high_adjustment = modulate_goal_persistence_policy(80, policy)
        self.assertGreater(
            low["emergency_horizon_ticks"], high["emergency_horizon_ticks"]
        )
        self.assertEqual(
            high["emergency_horizon_ticks"], policy["emergency_horizon_ticks"]
        )
        hard_boundary, hard_boundary_adjustment = (
            modulate_goal_persistence_policy(
                100,
                {**policy, "emergency_horizon_ticks": 3},
            )
        )
        self.assertEqual(hard_boundary["emergency_horizon_ticks"], 3)
        self.assertEqual(hard_boundary_adjustment["input_u64"], 3)
        self.assertEqual(hard_boundary_adjustment["output_u64"], 3)
        self.assertEqual(
            {key: value for key, value in low.items() if key != "emergency_horizon_ticks"},
            {key: value for key, value in policy.items() if key != "emergency_horizon_ticks"},
        )
        self.assertEqual(
            low_adjustment["effect_kind"],
            "goal_emergency_switch_horizon_ticks",
        )
        self.assertNotIn("action", high_adjustment)
        self.assertNotIn("candidate", high_adjustment)

    def test_swapping_explicit_priors_swaps_effects_without_actor_identity_input(self) -> None:
        evidence = {
            "progress_kind": "direct",
            "time_to_effect_ticks": 1,
            "reversibility": "reversible",
            "risk_u64": 40,
            "uncertainty_u64": 40,
            "resource_opportunity_cost_u64": 2,
        }
        cautious = _priors()
        cautious[RISK_UNCERTAINTY_TOLERANCE] = 20
        cautious[HARM_AVERSION_ESCALATION_THRESHOLD] = 80
        tolerant = _priors()
        tolerant[RISK_UNCERTAINTY_TOLERANCE] = 80
        tolerant[HARM_AVERSION_ESCALATION_THRESHOLD] = 20

        before = {
            "left": modulate_comparison_evidence(cautious, evidence),
            "right": modulate_comparison_evidence(tolerant, evidence),
        }
        after = {
            "left": modulate_comparison_evidence(tolerant, evidence),
            "right": modulate_comparison_evidence(cautious, evidence),
        }
        self.assertEqual(before["left"], after["right"])
        self.assertEqual(before["right"], after["left"])
        self.assertNotEqual(before["left"], before["right"])


if __name__ == "__main__":
    unittest.main()
