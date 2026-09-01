"""Event contract, causal parent rules, and generative semantic boundaries."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from .canonical import sha256_json
from .errors import ContractViolation
from .movement import (
    WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
    directed_edge_id,
)
from .resident_action import (
    ACTOR_PRIVATE_STATE,
    OBSERVATION_CLAIM_BELIEF,
    RESIDENT_ACTION_EVENT_SCHEMA_VERSION,
    WORLD_SETTLED_FACT,
)
from .resident_agency import (
    RESIDENT_AGENCY_EVENT_SCHEMA_VERSION,
    resolve_resident_agency_pack,
)
from .resident_adult import (
    PACK_KIND_PERSONALITY,
    PACK_KIND_RULE_SEEDS,
    RESIDENT_ADULT_EVENT_SCHEMA_VERSION,
    pack_ref as adult_pack_ref,
    resolve_resident_adult_packs,
)
from .resident_body import (
    RESIDENT_BODY_EVENT_SCHEMA_VERSION,
    validate_resident_body_exposure,
    validate_resident_body_support_fact,
)
from .resident_ecology import (
    RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION,
    validate_resident_ecology_exposure,
    validate_resource_transformation,
)
from .resident_learning import (
    PACK_KIND_MEMORY_LIFECYCLE as PACK_KIND_LEARNING_MEMORY_LIFECYCLE,
    PACK_KIND_SOURCE_LINEAGE as PACK_KIND_LEARNING_SOURCE_LINEAGE,
    PACK_KIND_UPDATE_REVISION as PACK_KIND_LEARNING_UPDATE_REVISION,
    RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
    RULE_LIFECYCLE_STATUSES,
    validate_learning_rule,
    validate_learning_source,
)
from .resident_relation import (
    RESIDENT_CARE_FACT_SCHEMA_VERSION,
    RESIDENT_CARE_FACT_SCHEMA_VERSION_V1,
    PACK_KIND_EVIDENCE_UPDATE as PACK_KIND_RELATION_EVIDENCE_UPDATE,
    PACK_KIND_CARE_ACTION_COST as PACK_KIND_RELATION_CARE_ACTION_COST,
    PACK_KIND_LIFECYCLE_HYSTERESIS as PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS,
    RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
    relation_component_key,
    validate_relation_attribution,
    validate_relation_source,
)
from .resident_coordination import (
    AFFILIATION_TRANSITIONS,
    ORDINARY_OPERATIONS,
    OUTCOME_KINDS,
    PACK_KIND_DELIVERY_RESPONSE as PACK_KIND_COORDINATION_DELIVERY_RESPONSE,
    PACK_KIND_INTEGRATION as PACK_KIND_COORDINATION_INTEGRATION,
    PACK_KIND_PARTICIPATION_AFFILIATION as PACK_KIND_COORDINATION_PARTICIPATION_AFFILIATION,
    RESPONSE_KINDS,
    RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
    validate_coordination_proposal,
)
from .resident_threat import (
    EVENT_ATTRIBUTION_RECORDED as THREAT_ATTRIBUTION_RECORDED,
    EVENT_CONTACT_RESOLVED as THREAT_CONTACT_RESOLVED,
    EVENT_EDGE_UPDATED as THREAT_EDGE_UPDATED,
    EVENT_INTENT_RECORDED as THREAT_INTENT_RECORDED,
    EVENT_INTERPRETATION_RECORDED as THREAT_INTERPRETATION_RECORDED,
    EVENT_LIFECYCLE_CHANGED as THREAT_LIFECYCLE_CHANGED,
    EVENT_OBSERVATION_RECORDED as THREAT_OBSERVATION_RECORDED,
    EVENT_OPTIONS_GENERATED as THREAT_OPTIONS_GENERATED,
    EVENT_RESPONSE_SETTLED as THREAT_RESPONSE_SETTLED,
    RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
    THREAT_EVENT_KINDS,
    validate_resident_threat_event,
)
from .resident_parent import (
    RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
    resolve_resident_parent_effective_adult_rule_pack,
    resolve_resident_parent_effective_agency_pack,
    validate_m7a_coordination_adapter_record,
)
from .resident_information import (
    EVENT_DIRECT_INTERACTION_RECORDED as INFORMATION_DIRECT_INTERACTION_RECORDED,
    EVENT_FACT_OBSERVED as INFORMATION_FACT_OBSERVED,
    EVENT_MESSAGE_DELIVERED as INFORMATION_MESSAGE_DELIVERED,
    EVENT_MESSAGE_PUBLISHED as INFORMATION_MESSAGE_PUBLISHED,
    EVENT_MESSAGE_RELAYED as INFORMATION_MESSAGE_RELAYED,
    EVENT_PRIVATE_LIFECYCLE_RECORDED as INFORMATION_PRIVATE_LIFECYCLE_RECORDED,
    EVENT_PUBLIC_LIFECYCLE_RECORDED as INFORMATION_PUBLIC_LIFECYCLE_RECORDED,
    EVENT_RECEIPT_RECORDED as INFORMATION_RECEIPT_RECORDED,
    EVENT_SUBJECT_REVISED as INFORMATION_SUBJECT_REVISED,
    P1_AUDIT_EVENT_KINDS as INFORMATION_AUDIT_EVENT_KINDS,
    P1_EVENT_KINDS as INFORMATION_EVENT_KINDS,
    P1_PRIVATE_EVENT_KINDS as INFORMATION_PRIVATE_EVENT_KINDS,
    RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
    ROOT_ELIGIBLE_SETTLED_KINDS as INFORMATION_ROOT_ELIGIBLE_SETTLED_KINDS,
    validate_information_event_payload,
)


# @section:event_schema_and_taxonomy - 事件结构、种类与动作事实分类
SCHEMA_VERSION = "mcsk-ecosystem-event-v1"
EVENT_SCHEMA_VERSION_V1 = SCHEMA_VERSION
EVENT_SCHEMA_VERSIONS = frozenset(
    {
        EVENT_SCHEMA_VERSION_V1,
        RESIDENT_ACTION_EVENT_SCHEMA_VERSION,
        RESIDENT_BODY_EVENT_SCHEMA_VERSION,
        RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION,
        RESIDENT_AGENCY_EVENT_SCHEMA_VERSION,
        RESIDENT_ADULT_EVENT_SCHEMA_VERSION,
        RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
        RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
        RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
        RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
        RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
        RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
    }
)
WORLD_STEP_RESOLUTION_SCHEMA_VERSION = "mcsk-world-step-resolution-v1"
WORLD_STEP_RESOLUTION_POLICY = "deterministic-claim-rank-v1"
MAX_U64 = (1 << 64) - 1
MAX_WORLD_STEP = (1 << 63) - 1
SCOPES = frozenset({"world", "private", "audit"})
PHASES = frozenset(
    {
        "initial",
        "time",
        "observe",
        "interpret",
        "believe",
        "remember",
        "q",
        "candidate",
        "need",
        "goal",
        "feasibility",
        "compare",
        "select",
        "attempt",
        "settle",
        "fact",
        "lifecycle",
        "environment",
    }
)

EVENT_FIELDS = frozenset(
    {
        "schema_version",
        "event_id",
        "sequence",
        "cycle",
        "tick",
        "phase",
        "kind",
        "actor_id",
        "scope",
        "owner_actor_id",
        "location_id",
        "parent_event_ids",
        "payload",
        "previous_event_hash",
        "event_hash",
    }
)
EVENT_FIELDS_BY_SCHEMA = {
    EVENT_SCHEMA_VERSION_V1: EVENT_FIELDS,
    RESIDENT_ACTION_EVENT_SCHEMA_VERSION: EVENT_FIELDS | {"evidence_type"},
    RESIDENT_BODY_EVENT_SCHEMA_VERSION: EVENT_FIELDS | {"evidence_type"},
    RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION: EVENT_FIELDS | {"evidence_type"},
    RESIDENT_AGENCY_EVENT_SCHEMA_VERSION: EVENT_FIELDS | {"evidence_type"},
    RESIDENT_ADULT_EVENT_SCHEMA_VERSION: EVENT_FIELDS | {"evidence_type"},
    RESIDENT_LEARNING_EVENT_SCHEMA_VERSION: EVENT_FIELDS | {"evidence_type"},
    RESIDENT_RELATION_EVENT_SCHEMA_VERSION: EVENT_FIELDS | {"evidence_type"},
    RESIDENT_THREAT_EVENT_SCHEMA_VERSION: EVENT_FIELDS | {"evidence_type"},
    RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION: EVENT_FIELDS | {"evidence_type"},
    RESIDENT_PARENT_EVENT_SCHEMA_VERSION: EVENT_FIELDS | {"evidence_type"},
    RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION: EVENT_FIELDS | {"evidence_type"},
}

ROOT_KINDS = frozenset({"world_initialized"})

ACTOR_PROFILE_DERIVATION = "deterministic-seed-features-v1"
ACTOR_PROFILE_FIELDS = frozenset(
    {
        "copy_precision_u64",
        "threshold_caution_u64",
        "response_assertiveness_u64",
        "effort_sensitivity_u64",
        "ambiguity_tolerance_u64",
        "choice_seed_u64",
    }
)
ACTOR_PROFILE_PAYLOAD_FIELDS = frozenset(
    {
        "actor_id",
        "derivation",
        "profile",
        "profile_commitment_sha256",
        "physical_actor_event_id",
    }
)

PRIMARY_ACTION_FACT_BY_OPERATION = {
    "consume_resource": "resource_transferred",
    "take_resource": "resource_transferred",
    "transfer_resource": "resource_transferred",
    "move": "actor_moved",
    "move_location": "actor_moved",
    "emit_signal": "signal_emitted",
    "pick_up_object": "object_relocated",
    "place_object": "object_relocated",
    "open_object": "object_state_changed",
    "close_object": "object_state_changed",
    "lock_object": "object_state_changed",
    "unlock_object": "object_state_changed",
    "enter_space": "actor_space_changed",
    "exit_space": "actor_space_changed",
    "set_body_block": "body_block_changed",
    "clear_body_block": "body_block_changed",
    "cancel_move": "move_cancelled",
    "rest_body": "resident_body_support_applied",
    "provide_basic_care": "resident_care_settled",
    "attack_actor": THREAT_CONTACT_RESOLVED,
    "seize_resource": "resource_transferred",
    "m7a_coerced_compliance": "resource_transferred",
    "gather_resource": "resource_transferred",
    "deposit_resource": "resource_transferred",
    "transform_resource": "resource_transformed",
    "remain": None,
}


def expected_primary_action_fact_kind(
    settlement_payload: Mapping[str, Any],
) -> str | None:
    """Resolve the primary fact promised by one completed action settlement.

    Legacy movement remains an immediate ``actor_moved``.  An opt-in World
    Step movement commitment instead materializes either progress or arrival
    according to its immutable movement result.
    """

    commitment = settlement_payload.get("physical_commitment")
    if not isinstance(commitment, Mapping):
        return PRIMARY_ACTION_FACT_BY_OPERATION.get(
            settlement_payload.get("operation")
        )
    operation = commitment.get("operation")
    if operation == "move":
        movement_result = commitment.get("movement_result")
        if isinstance(movement_result, Mapping):
            completed = movement_result.get("completed")
            if completed is True:
                return "actor_moved"
            if completed is False:
                return "move_progressed"
    return PRIMARY_ACTION_FACT_BY_OPERATION.get(operation)


WORLD_FACT_KINDS = frozenset(
    {
        "world_initialized",
        "time_advanced",
        "resource_transferred",
        "resource_transformed",
        "actor_moved",
        "move_progressed",
        "move_paused",
        "move_cancelled",
        "body_state_changed",
        "resident_body_state_changed",
        "resident_body_support_applied",
        "resident_care_settled",
        "resident_body_exposure_recorded",
        "resident_ecology_exposure_recorded",
        "actor_born",
        "actor_grew",
        "actor_died",
        "signal_emitted",
        "signal_arrived",
        "resource_shortage_observed",
        "physical_object_seeded",
        "physical_space_seeded",
        "physical_actor_seeded",
        "object_relocated",
        "object_state_changed",
        "actor_space_changed",
        "body_block_changed",
        THREAT_CONTACT_RESOLVED,
        THREAT_RESPONSE_SETTLED,
    }
)

WORLD_MUTATION_KINDS = frozenset(
    {
        "resource_transferred",
        "resource_transformed",
        "actor_moved",
        "move_progressed",
        "move_cancelled",
        "body_state_changed",
        "resident_body_state_changed",
        "resident_care_settled",
        "actor_born",
        "actor_grew",
        "actor_died",
        "signal_emitted",
        "object_relocated",
        "object_state_changed",
        "actor_space_changed",
        "body_block_changed",
    }
)

PRIVATE_KINDS = frozenset(
    {
        "decision_boundary_opened",
        "observation_recorded",
        "interpretation_formed",
        "belief_updated",
        "source_memory_recorded",
        "memory_cause_recorded",
        "current_q_received",
        "candidates_generated",
        "candidate_selected",
        "practice_memory_recorded",
        "practice_memory_revised",
        "practice_memory_forgotten",
        "claim_version_recorded",
        "response_expectation_recorded",
        "action_prepared",
        "stance_recorded",
        "actor_profile_seeded",
        "agency_knowledge_seeded",
        "adult_personality_seeded",
        "adult_rules_seeded",
        "resident_rule_imported",
        "resident_learning_source_recorded",
        "resident_rule_formed",
        "resident_rule_revised",
        "resident_rule_lifecycle_changed",
        "resident_rule_recalled",
        "resident_relation_source_recorded",
        "resident_relation_attribution_recorded",
        "resident_relation_edge_updated",
        "resident_relation_lifecycle_changed",
        THREAT_INTENT_RECORDED,
        THREAT_INTERPRETATION_RECORDED,
        THREAT_OPTIONS_GENERATED,
        THREAT_OBSERVATION_RECORDED,
        THREAT_ATTRIBUTION_RECORDED,
        THREAT_EDGE_UPDATED,
        THREAT_LIFECYCLE_CHANGED,
        "resident_coordination_received",
        "resident_coordination_interpreted",
        "resident_coordination_response_recorded",
        "adult_personality_assessed",
        "need_signals_derived",
        "goal_transitioned",
        "candidate_feasibility_assessed",
        "candidates_compared",
    }
    | INFORMATION_PRIVATE_EVENT_KINDS
)

# At least one direct parent must have one of these kinds. Additional parents are
# permitted, but all still pass temporal and privacy checks in EventJournal.
# @section:causal_parent_and_role_tables - 事件父级、阶段、作用域与系统生产者约束
DIRECT_PARENT_REQUIREMENTS: dict[str, frozenset[str]] = {
    "time_advanced": frozenset({"world_initialized", "time_advanced"}),
    "decision_boundary_opened": frozenset({"time_advanced"}),
    "agency_knowledge_seeded": frozenset({"world_initialized"}),
    "adult_personality_seeded": frozenset({"world_initialized"}),
    "adult_rules_seeded": frozenset({"world_initialized"}),
    "resident_rule_imported": frozenset({"adult_rules_seeded"}),
    "resident_learning_source_recorded": frozenset(
        WORLD_FACT_KINDS
        | {
            "observation_recorded",
            "candidate_selected",
            "candidates_generated",
        }
    ),
    "resident_rule_formed": frozenset({"resident_learning_source_recorded"}),
    "resident_rule_revised": frozenset(
        {
            "resident_learning_source_recorded",
            "resident_rule_imported",
            "resident_rule_formed",
            "resident_rule_revised",
            "resident_rule_lifecycle_changed",
        }
    ),
    "resident_rule_lifecycle_changed": frozenset(
        {
            "time_advanced",
            "resident_rule_imported",
            "resident_rule_formed",
            "resident_rule_revised",
            "resident_rule_lifecycle_changed",
        }
    ),
    "resident_rule_recalled": frozenset(
        {
            "goal_transitioned",
            "resident_rule_imported",
            "resident_rule_formed",
            "resident_rule_revised",
            "resident_rule_lifecycle_changed",
        }
    ),
    "resident_relation_source_recorded": frozenset(
        WORLD_FACT_KINDS
        | {
            "observation_recorded",
            "resident_relation_source_recorded",
            "resident_relation_attribution_recorded",
            "resident_relation_edge_updated",
        }
    ),
    "resident_relation_attribution_recorded": frozenset(
        {"resident_relation_source_recorded"}
    ),
    "resident_relation_edge_updated": frozenset(
        {
            "resident_relation_attribution_recorded",
            "resident_relation_edge_updated",
            "resident_relation_lifecycle_changed",
        }
    ),
    "resident_relation_lifecycle_changed": frozenset(
        {
            "time_advanced",
            "resident_relation_edge_updated",
            "resident_relation_lifecycle_changed",
        }
    ),
    THREAT_INTENT_RECORDED: frozenset(
        {"world_initialized", "time_advanced", THREAT_INTENT_RECORDED}
    ),
    THREAT_INTERPRETATION_RECORDED: frozenset({"signal_arrived"}),
    THREAT_OPTIONS_GENERATED: frozenset({THREAT_INTERPRETATION_RECORDED}),
    THREAT_CONTACT_RESOLVED: frozenset({"action_settled"}),
    THREAT_RESPONSE_SETTLED: frozenset(
        {
            "resource_transferred",
            "actor_moved",
            "signal_emitted",
            THREAT_CONTACT_RESOLVED,
        }
    ),
    THREAT_OBSERVATION_RECORDED: frozenset(
        {
            THREAT_CONTACT_RESOLVED,
            THREAT_RESPONSE_SETTLED,
            "resident_body_state_changed",
            "resource_transferred",
        }
    ),
    THREAT_ATTRIBUTION_RECORDED: frozenset({THREAT_OBSERVATION_RECORDED}),
    THREAT_EDGE_UPDATED: frozenset(
        {THREAT_ATTRIBUTION_RECORDED, THREAT_EDGE_UPDATED, THREAT_LIFECYCLE_CHANGED}
    ),
    THREAT_LIFECYCLE_CHANGED: frozenset(
        {"time_advanced", THREAT_EDGE_UPDATED, THREAT_LIFECYCLE_CHANGED}
    ),
    "resident_coordination_proposal_recorded": frozenset(
        {"signal_emitted", "physical_object_seeded"}
    ),
    "resident_coordination_received": frozenset(
        {
            "resident_coordination_proposal_recorded",
            "signal_arrived",
            "observation_recorded",
            "physical_object_seeded",
        }
    ),
    "resident_coordination_interpreted": frozenset(
        {"resident_coordination_received"}
    ),
    "resident_coordination_response_claimed": frozenset(
        {
            "resident_coordination_proposal_recorded",
            "signal_emitted",
            "action_settled",
        }
    ),
    "resident_coordination_response_recorded": frozenset(
        {
            "resident_coordination_interpreted",
            "resident_coordination_response_claimed",
        }
    ),
    "resident_coordination_participation_recorded": frozenset(
        {"resident_coordination_proposal_recorded", "action_settled"}
    ),
    "resident_affiliation_claim_recorded": frozenset(
        {
            "resident_coordination_proposal_recorded",
            "signal_emitted",
            "action_settled",
        }
    ),
    "resident_coordination_outcome_recorded": frozenset(
        {
            "resident_coordination_proposal_recorded",
            "resident_coordination_participation_recorded",
            "signal_emitted",
        }
    ),
    "adult_personality_assessed": frozenset(
        {
            "candidate_feasibility_assessed",
            "adult_personality_seeded",
            "adult_rules_seeded",
        }
    ),
    "observation_recorded": WORLD_FACT_KINDS,
    "interpretation_formed": frozenset({"observation_recorded"}),
    "belief_updated": frozenset({"interpretation_formed"}),
    "source_memory_recorded": frozenset({"observation_recorded", "belief_updated"}),
    "memory_cause_recorded": frozenset({"source_memory_recorded", "memory_cause_recorded"}),
    "current_q_received": frozenset({"observation_recorded", "interpretation_formed"}),
    "need_signals_derived": frozenset({"observation_recorded"}),
    "goal_transitioned": frozenset({"need_signals_derived", "goal_transitioned"}),
    "candidates_generated": frozenset(
        {
            "belief_updated",
            "current_q_received",
            "source_memory_recorded",
            "decision_boundary_opened",
            "interpretation_formed",
            "practice_memory_recorded",
            "practice_memory_revised",
            "action_prepared",
            "goal_transitioned",
            "resident_rule_recalled",
            "resident_relation_edge_updated",
            "resident_relation_lifecycle_changed",
            THREAT_INTENT_RECORDED,
            THREAT_INTERPRETATION_RECORDED,
            THREAT_OPTIONS_GENERATED,
            THREAT_EDGE_UPDATED,
            THREAT_LIFECYCLE_CHANGED,
        }
    ),
    "candidate_selected": frozenset({"candidates_generated"}),
    "candidate_feasibility_assessed": frozenset({"candidates_generated"}),
    "candidates_compared": frozenset({"candidate_feasibility_assessed"}),
    "action_attempted": frozenset({"candidate_selected"}),
    "world_step_resolved": frozenset({"time_advanced", "action_attempted"}),
    "action_settled": frozenset({"action_attempted", "world_step_resolved"}),
    "resource_transferred": frozenset({"action_settled", "environment_settled", "lifecycle_settled"}),
    "resource_transformed": frozenset({"action_settled"}),
    "actor_moved": frozenset({"action_settled"}),
    "move_progressed": frozenset({"action_settled"}),
    "move_paused": frozenset({"action_settled"}),
    "move_cancelled": frozenset({"action_settled", "lifecycle_settled"}),
    "body_state_changed": frozenset({"action_settled", "lifecycle_settled"}),
    "resident_body_state_changed": frozenset({"lifecycle_settled"}),
    "resident_body_support_applied": frozenset({"action_settled"}),
    "resident_care_settled": frozenset({"action_settled"}),
    "resident_body_exposure_recorded": frozenset(
        {
            "world_initialized",
            "time_advanced",
            "resident_body_state_changed",
            THREAT_CONTACT_RESOLVED,
        }
    ),
    "resident_ecology_exposure_recorded": frozenset(
        {
            "time_advanced",
            "resource_transferred",
            "resource_transformed",
            "actor_moved",
            "move_progressed",
        }
    ),
    "signal_emitted": frozenset({"action_settled"}),
    "signal_arrived": frozenset({"signal_emitted"}),
    "resource_shortage_observed": frozenset({"observation_recorded"}),
    "lifecycle_condition_detected": frozenset(
        {
            "time_advanced",
            "body_state_changed",
            "resident_body_state_changed",
            "resident_body_exposure_recorded",
            "resident_ecology_exposure_recorded",
            "actor_born",
        }
    ),
    "lifecycle_attempted": frozenset({"lifecycle_condition_detected"}),
    "lifecycle_settled": frozenset({"lifecycle_attempted"}),
    "actor_born": frozenset({"lifecycle_settled"}),
    "actor_grew": frozenset({"lifecycle_settled"}),
    "actor_died": frozenset({"lifecycle_settled"}),
    "environment_condition_detected": frozenset({"time_advanced", "resource_transferred"}),
    "environment_attempted": frozenset({"environment_condition_detected"}),
    "environment_settled": frozenset({"environment_attempted"}),
    "physical_object_seeded": frozenset({"world_initialized"}),
    "physical_space_seeded": frozenset({"world_initialized"}),
    "physical_actor_seeded": frozenset({"world_initialized"}),
    "actor_profile_seeded": frozenset({"physical_actor_seeded"}),
    "object_relocated": frozenset({"action_settled"}),
    "object_state_changed": frozenset({"action_settled"}),
    "actor_space_changed": frozenset({"action_settled"}),
    "body_block_changed": frozenset({"action_settled"}),
    "practice_memory_recorded": frozenset({"interpretation_formed"}),
    "practice_memory_revised": frozenset({"interpretation_formed", "practice_memory_recorded", "practice_memory_revised"}),
    "practice_memory_forgotten": frozenset({"time_advanced", "practice_memory_recorded", "practice_memory_revised"}),
    "claim_version_recorded": frozenset({"observation_recorded", "interpretation_formed", "claim_version_recorded"}),
    "response_expectation_recorded": frozenset(
        {"observation_recorded", "interpretation_formed", "belief_updated", "response_expectation_recorded"}
    ),
    "action_prepared": frozenset(
        {
            "interpretation_formed",
            "practice_memory_recorded",
            "practice_memory_revised",
            "response_expectation_recorded",
            "stance_recorded",
        }
    ),
    "stance_recorded": frozenset({"interpretation_formed", "practice_memory_recorded", "practice_memory_revised", "stance_recorded"}),
    INFORMATION_FACT_OBSERVED: frozenset(
        INFORMATION_ROOT_ELIGIBLE_SETTLED_KINDS
    ),
    INFORMATION_MESSAGE_PUBLISHED: frozenset(
        {INFORMATION_FACT_OBSERVED, "signal_emitted"}
    ),
    INFORMATION_MESSAGE_DELIVERED: frozenset(
        {
            INFORMATION_MESSAGE_PUBLISHED,
            INFORMATION_MESSAGE_RELAYED,
            "signal_arrived",
        }
    ),
    INFORMATION_RECEIPT_RECORDED: frozenset(
        {INFORMATION_MESSAGE_DELIVERED}
    ),
    INFORMATION_MESSAGE_RELAYED: frozenset(
        {INFORMATION_RECEIPT_RECORDED, "signal_emitted"}
    ),
    INFORMATION_DIRECT_INTERACTION_RECORDED: frozenset(
        INFORMATION_ROOT_ELIGIBLE_SETTLED_KINDS
        | {INFORMATION_MESSAGE_DELIVERED, INFORMATION_RECEIPT_RECORDED}
    ),
    INFORMATION_PUBLIC_LIFECYCLE_RECORDED: frozenset(
        {
            INFORMATION_MESSAGE_PUBLISHED,
            INFORMATION_MESSAGE_RELAYED,
            INFORMATION_PUBLIC_LIFECYCLE_RECORDED,
            INFORMATION_SUBJECT_REVISED,
            "time_advanced",
        }
        | INFORMATION_ROOT_ELIGIBLE_SETTLED_KINDS
    ),
    INFORMATION_PRIVATE_LIFECYCLE_RECORDED: frozenset(
        {
            INFORMATION_FACT_OBSERVED,
            INFORMATION_RECEIPT_RECORDED,
            INFORMATION_PRIVATE_LIFECYCLE_RECORDED,
        }
        | INFORMATION_ROOT_ELIGIBLE_SETTLED_KINDS
    ),
    INFORMATION_SUBJECT_REVISED: frozenset(
        {
            INFORMATION_MESSAGE_PUBLISHED,
            INFORMATION_MESSAGE_RELAYED,
            INFORMATION_PUBLIC_LIFECYCLE_RECORDED,
            INFORMATION_SUBJECT_REVISED,
        }
        | INFORMATION_ROOT_ELIGIBLE_SETTLED_KINDS
    ),
}

KNOWN_EVENT_KINDS = frozenset(ROOT_KINDS | frozenset(DIRECT_PARENT_REQUIREMENTS))

# A kind is not merely a payload label.  Its production phase, visibility
# boundary and reserved system producer are part of the signed event meaning.
# Keeping the table exhaustive prevents a replay caller from relabelling an
# initial/world fact as a person-authored event (or vice versa) while retaining
# an otherwise valid hash chain.
EVENT_PHASE_BY_KIND: dict[str, str] = {
    "world_initialized": "initial",
    "time_advanced": "time",
    "decision_boundary_opened": "observe",
    "agency_knowledge_seeded": "initial",
    "adult_personality_seeded": "initial",
    "adult_rules_seeded": "initial",
    "resident_rule_imported": "initial",
    "resident_learning_source_recorded": "remember",
    "resident_rule_formed": "remember",
    "resident_rule_revised": "remember",
    "resident_rule_lifecycle_changed": "remember",
    "resident_rule_recalled": "remember",
    "resident_relation_source_recorded": "remember",
    "resident_relation_attribution_recorded": "believe",
    "resident_relation_edge_updated": "remember",
    "resident_relation_lifecycle_changed": "lifecycle",
    THREAT_INTENT_RECORDED: "believe",
    THREAT_INTERPRETATION_RECORDED: "interpret",
    THREAT_OPTIONS_GENERATED: "candidate",
    THREAT_CONTACT_RESOLVED: "fact",
    THREAT_RESPONSE_SETTLED: "fact",
    THREAT_OBSERVATION_RECORDED: "observe",
    THREAT_ATTRIBUTION_RECORDED: "believe",
    THREAT_EDGE_UPDATED: "remember",
    THREAT_LIFECYCLE_CHANGED: "lifecycle",
    "resident_coordination_proposal_recorded": "believe",
    "resident_coordination_received": "observe",
    "resident_coordination_interpreted": "interpret",
    "resident_coordination_response_claimed": "believe",
    "resident_coordination_response_recorded": "remember",
    "resident_coordination_participation_recorded": "remember",
    "resident_affiliation_claim_recorded": "believe",
    "resident_coordination_outcome_recorded": "believe",
    "adult_personality_assessed": "compare",
    "observation_recorded": "observe",
    "interpretation_formed": "interpret",
    "belief_updated": "believe",
    "source_memory_recorded": "remember",
    "memory_cause_recorded": "remember",
    "current_q_received": "q",
    "need_signals_derived": "need",
    "goal_transitioned": "goal",
    "candidates_generated": "candidate",
    "candidate_feasibility_assessed": "feasibility",
    "candidates_compared": "compare",
    "candidate_selected": "select",
    "action_attempted": "attempt",
    "world_step_resolved": "settle",
    "action_settled": "settle",
    "resource_transferred": "fact",
    "resource_transformed": "fact",
    "actor_moved": "fact",
    "move_progressed": "fact",
    "move_paused": "fact",
    "move_cancelled": "fact",
    "body_state_changed": "fact",
    "resident_body_state_changed": "fact",
    "resident_body_support_applied": "fact",
    "resident_care_settled": "fact",
    "resident_body_exposure_recorded": "environment",
    "resident_ecology_exposure_recorded": "environment",
    "actor_born": "fact",
    "actor_grew": "fact",
    "actor_died": "fact",
    "signal_emitted": "fact",
    "signal_arrived": "observe",
    "resource_shortage_observed": "observe",
    "lifecycle_condition_detected": "lifecycle",
    "lifecycle_attempted": "lifecycle",
    "lifecycle_settled": "lifecycle",
    "environment_condition_detected": "environment",
    "environment_attempted": "environment",
    "environment_settled": "environment",
    "physical_object_seeded": "initial",
    "physical_space_seeded": "initial",
    "physical_actor_seeded": "initial",
    "actor_profile_seeded": "believe",
    "object_relocated": "fact",
    "object_state_changed": "fact",
    "actor_space_changed": "fact",
    "body_block_changed": "fact",
    "practice_memory_recorded": "remember",
    "practice_memory_revised": "remember",
    "practice_memory_forgotten": "remember",
    "claim_version_recorded": "believe",
    "response_expectation_recorded": "believe",
    "action_prepared": "believe",
    "stance_recorded": "believe",
    INFORMATION_FACT_OBSERVED: "observe",
    INFORMATION_MESSAGE_PUBLISHED: "believe",
    INFORMATION_MESSAGE_DELIVERED: "observe",
    INFORMATION_RECEIPT_RECORDED: "observe",
    INFORMATION_MESSAGE_RELAYED: "believe",
    INFORMATION_DIRECT_INTERACTION_RECORDED: "remember",
    INFORMATION_PUBLIC_LIFECYCLE_RECORDED: "lifecycle",
    INFORMATION_PRIVATE_LIFECYCLE_RECORDED: "lifecycle",
    INFORMATION_SUBJECT_REVISED: "lifecycle",
}

_AUDIT_EVENT_KINDS = frozenset(
    {
        "lifecycle_condition_detected",
        "environment_condition_detected",
        "world_step_resolved",
    }
    | INFORMATION_AUDIT_EVENT_KINDS
)
_WORLD_EVENT_KINDS = frozenset(KNOWN_EVENT_KINDS - PRIVATE_KINDS - _AUDIT_EVENT_KINDS)
EVENT_SCOPE_BY_KIND: dict[str, str] = {
    **{kind: "private" for kind in PRIVATE_KINDS},
    **{kind: "audit" for kind in _AUDIT_EVENT_KINDS},
    **{kind: "world" for kind in _WORLD_EVENT_KINDS},
}

SYSTEM_ACTOR_BY_KIND: dict[str, str] = {
    "world_initialized": "system:world",
    "physical_actor_seeded": "system:world",
    "physical_space_seeded": "system:world",
    "physical_object_seeded": "system:world",
    "time_advanced": "system:clock",
    "world_step_resolved": "system:scheduler",
    "signal_arrived": "system:channel",
    INFORMATION_MESSAGE_DELIVERED: "system:channel",
    INFORMATION_DIRECT_INTERACTION_RECORDED: "system:information",
    INFORMATION_PUBLIC_LIFECYCLE_RECORDED: "system:information",
    INFORMATION_SUBJECT_REVISED: "system:information",
    "lifecycle_condition_detected": "system:lifecycle",
    "lifecycle_attempted": "system:lifecycle",
    "lifecycle_settled": "system:lifecycle",
    "actor_born": "system:lifecycle",
    "actor_grew": "system:lifecycle",
    "actor_died": "system:lifecycle",
    "environment_condition_detected": "system:environment",
    "environment_attempted": "system:environment",
    "environment_settled": "system:environment",
    "resident_body_exposure_recorded": "system:environment",
    "resident_ecology_exposure_recorded": "system:environment",
}
_ADDITIONAL_SYSTEM_ACTORS_BY_KIND: dict[str, frozenset[str]] = {
    "resource_transferred": frozenset({"system:lifecycle", "system:environment"}),
    "body_state_changed": frozenset({"system:lifecycle"}),
    "resident_body_state_changed": frozenset({"system:lifecycle"}),
    "move_cancelled": frozenset({"system:lifecycle"}),
}

if set(EVENT_PHASE_BY_KIND) != set(KNOWN_EVENT_KINDS):
    raise RuntimeError("event phase-role table must cover every known event kind")
if set(EVENT_SCOPE_BY_KIND) != set(KNOWN_EVENT_KINDS):
    raise RuntimeError("event scope-role table must cover every known event kind")

_OBSERVATION_CLAIM_BELIEF_KINDS = frozenset(
    {
        "observation_recorded",
        "interpretation_formed",
        "belief_updated",
        "source_memory_recorded",
        "current_q_received",
        "practice_memory_recorded",
        "practice_memory_revised",
        "practice_memory_forgotten",
        "claim_version_recorded",
        "response_expectation_recorded",
        "stance_recorded",
        "signal_emitted",
        "resident_coordination_proposal_recorded",
        "resident_coordination_response_claimed",
        "resident_coordination_participation_recorded",
        "resident_affiliation_claim_recorded",
        "resident_coordination_outcome_recorded",
        THREAT_INTERPRETATION_RECORDED,
        THREAT_OBSERVATION_RECORDED,
        THREAT_ATTRIBUTION_RECORDED,
    }
    | INFORMATION_EVENT_KINDS
)

_FORBIDDEN_SETTLED_AUTHORITY_FIELDS = frozenset(
    {
        "objective_supernatural_effect",
        "supernatural_effect",
        "divine_effect",
        "miracle_effect",
        "religion_state",
        "ritual_state",
        "sacred_authority",
        "leader_state",
        "group_state",
        "legitimacy_state",
        "order_state",
        "recognizer_write",
        "story_write",
    }
)


def expected_event_evidence_type(kind: str) -> str:
    """Return the only evidence partition legal for an event-v2 kind."""

    _require(kind in KNOWN_EVENT_KINDS, f"unknown event kind: {kind}")
    if kind in _OBSERVATION_CLAIM_BELIEF_KINDS:
        return OBSERVATION_CLAIM_BELIEF
    if kind in PRIVATE_KINDS:
        return ACTOR_PRIVATE_STATE
    return WORLD_SETTLED_FACT


def _mapping_keys(value: Any) -> list[str]:
    keys: list[str] = []
    if isinstance(value, Mapping):
        for key, child in value.items():
            if isinstance(key, str):
                keys.append(key)
            keys.extend(_mapping_keys(child))
    elif isinstance(value, Sequence) and not isinstance(
        value, (str, bytes, bytearray)
    ):
        for child in value:
            keys.extend(_mapping_keys(child))
    return keys


def _validate_naturalistic_settled_payload(event: Mapping[str, Any]) -> None:
    if (
        event.get("schema_version")
        not in {
            RESIDENT_ACTION_EVENT_SCHEMA_VERSION,
            RESIDENT_BODY_EVENT_SCHEMA_VERSION,
            RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION,
            RESIDENT_AGENCY_EVENT_SCHEMA_VERSION,
            RESIDENT_ADULT_EVENT_SCHEMA_VERSION,
            RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
            RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
            RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
            RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
            RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
            RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
        }
        or event.get("evidence_type") != WORLD_SETTLED_FACT
    ):
        return
    forbidden = sorted(
        set(_mapping_keys(event.get("payload"))).intersection(
            _FORBIDDEN_SETTLED_AUTHORITY_FIELDS
        )
    )
    _require(
        not forbidden,
        "resident-action settled facts must remain naturalistic; forbidden "
        f"authority fields: {forbidden}",
    )

OBSERVATION_MODES = frozenset(
    {
        "local_direct_or_received_signal",
        "controlled-sensor",
        "direct_practice_source_contact",
        "direct_target_inspection",
        "observed_concrete_response",
        "current_physical_situation",
    }
)

PRACTICE_RESPONSE_KINDS = frozenset(
    {
        "signal_emitted",
        "body_block_changed",
        "object_relocated",
        "object_state_changed",
        "actor_space_changed",
    }
)


# @section:observable_response_projection - 可观察实践回应的公开投影
def _observable_practice_response_payload(
    event: Mapping[str, Any],
) -> dict[str, Any]:
    """Recompute the public projection used by practice-response observations."""

    payload = event["payload"]
    if event["kind"] == "signal_emitted":
        identity_visible = payload.get("source_identity_visible") is True
        return {
            "signal_id": payload.get("signal_id"),
            "operation_domain": payload.get("operation_domain"),
            "physical_form": payload.get("physical_form"),
            "semantic_payload_sha256": payload.get("semantic_payload_sha256"),
            "trace_tokens": list(payload.get("trace_tokens", [])),
            "source_identity_visible": identity_visible,
            "perceived_source_actor_id": (
                payload.get("sender_actor_id") if identity_visible else None
            ),
            "emitted_tick": payload.get("emitted_tick"),
            "expires_tick": payload.get("expires_tick"),
            "location_id": payload.get("location_id"),
            "space_id": payload.get("space_id"),
        }
    if event["kind"] == "object_relocated":
        return {
            field: payload.get(field)
            for field in (
                "object_id",
                "before_location",
                "after_location",
                "before_holder_actor_id",
                "after_holder_actor_id",
                "operation_domain",
                "released_body_block_target_ids",
            )
        }
    return dict(payload)


def _trace_token_values(payload: Mapping[str, Any], prefix: str) -> list[str]:
    if not isinstance(payload, Mapping):
        return []
    return [
        str(token).split("|", 1)[1]
        for token in payload.get("trace_tokens", [])
        if isinstance(token, str) and token.startswith(prefix)
    ]


# These strings may occur in post-hoc analysis, but never in generative state,
# candidate, action, or settlement payloads.
# @section:semantic_guardrails_and_world_step_fields - 禁止生成语义与世界步扩展字段
FORBIDDEN_GENERATIVE_TOKENS = (
    "gratitude",
    "debt",
    "morality",
    "relationship_score",
    "relationship score",
    "repay_queue",
    "help_action",
    "family_score",
    "institution_power",
    "property_right",
    "is_money",
    "social_reward",
    "obligation_balance",
    "感激值",
    "恩情",
    "债务",
    "道德值",
    "关系分",
    "报恩",
    "偿还队列",
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


WORLD_STEP_ATTEMPT_EXTENSION_FIELDS = frozenset(
    {
        "source_world_step",
        "source_snapshot_hash",
        "world_step_context_commitment_sha256",
        "physically_feasible_at_attempt",
        "physical_feasibility_reason",
        "conflict_admitted",
        "conflict_claims",
    }
)
WORLD_STEP_SETTLEMENT_EXTENSION_FIELDS = frozenset(
    {
        "resolver_event_id",
        "world_step_context_commitment_sha256",
        "physically_feasible_at_attempt",
        "conflict_admitted",
    }
)
WORLD_STEP_RESOLUTION_FIELDS = frozenset(
    {
        "schema_version",
        "world_step",
        "source_snapshot_hash",
        "context_commitment_sha256",
        "eligible_actor_ids",
        "attempt_event_ids",
        "capacities",
        "results",
        "resolution_policy",
    }
)
WORLD_STEP_RESULT_FIELDS = frozenset(
    {
        "actor_id",
        "decision_id",
        "attempt_event_id",
        "physically_feasible_at_attempt",
        "physical_reason",
        "conflict_admitted",
        "conflict_reason",
        "conflict_claims",
    }
)
CONFLICT_CLAIM_FIELDS = frozenset(
    {"conflict_key", "mode", "amount_u64"}
)
PENDING_MOVE_FIELDS = frozenset(
    {
        "edge_id",
        "from_scene_id",
        "to_scene_id",
        "progress_work_u64",
        "required_work_u64",
        "started_at_world_step",
        "last_progress_world_step",
    }
)
MOVEMENT_RESULT_FIELDS = frozenset(
    {
        "status",
        "edge_id",
        "from_scene_id",
        "to_scene_id",
        "required_work_u64",
        "previous_progress_work_u64",
        "requested_work_u64",
        "applied_work_u64",
        "discarded_work_u64",
        "next_progress_work_u64",
        "remaining_work_u64",
        "completed",
        "next_current_scene_id",
        "next_pending_move",
    }
)
MOVE_PROGRESSED_PAYLOAD_FIELDS = frozenset(
    {
        "movement_schema_version",
        "actor_id",
        "movement_result",
        "operation_domain",
    }
)
MOVE_PAUSED_PAYLOAD_FIELDS = frozenset(
    {
        "movement_schema_version",
        "actor_id",
        "pending_move",
        "reason",
        "occupied_by_operation",
        "occupied_action_status",
    }
)
MOVE_CANCELLED_PAYLOAD_FIELDS = frozenset(
    {
        "movement_schema_version",
        "actor_id",
        "before_pending_move",
        "reason",
        "operation_domain",
    }
)
WORLD_STEP_ACTOR_MOVED_PAYLOAD_FIELDS = frozenset(
    {
        "actor_id",
        "from_location_id",
        "to_location_id",
        "operation_domain",
        "released_body_block_target_ids",
        "movement_schema_version",
        "movement_result",
    }
)
WORLD_STEP_MOVE_COMMITMENT_FIELDS = frozenset(
    {
        "operation",
        "from_location_id",
        "to_location_id",
        "target_actor_id",
        "movement_schema_version",
        "movement_result",
    }
)
WORLD_STEP_CANCEL_MOVE_COMMITMENT_FIELDS = frozenset(
    {
        "operation",
        "target_actor_id",
        "movement_schema_version",
        "before_pending_move",
        "reason",
        "operation_domain",
    }
)


def _require_identifier(value: Any, label: str) -> str:
    _require(
        isinstance(value, str) and bool(value) and value == value.strip(),
        f"{label} must be a non-empty canonical string",
    )
    return value


def _require_canonical_sha256(value: Any, label: str) -> str:
    _require_identifier(value, label)
    _require(
        len(value) == 64
        and value == value.lower()
        and all(character in "0123456789abcdef" for character in value),
        f"{label} must be a canonical lowercase SHA-256 digest",
    )
    return value


def _require_u64(
    value: Any,
    label: str,
    *,
    positive: bool = False,
) -> int:
    _require(
        isinstance(value, int) and not isinstance(value, bool),
        f"{label} must be an integer",
    )
    _require(0 <= value <= MAX_U64, f"{label} must be an unsigned 64-bit integer")
    if positive:
        _require(value > 0, f"{label} must be positive")
    return value


def _require_world_step(value: Any, label: str) -> int:
    _require(
        isinstance(value, int) and not isinstance(value, bool),
        f"{label} must be an integer",
    )
    _require(
        0 <= value <= MAX_WORLD_STEP,
        f"{label} must be between zero and the signed 63-bit journal limit",
    )
    return value


def _has_any_fields(payload: Mapping[str, Any], fields: frozenset[str]) -> bool:
    return bool(set(payload).intersection(fields))


def _validate_conflict_claims(value: Any, label: str) -> list[Mapping[str, Any]]:
    _require(isinstance(value, list), f"{label} must be a list")
    claims: list[Mapping[str, Any]] = []
    for index, supplied in enumerate(value):
        item_label = f"{label}[{index}]"
        _require(isinstance(supplied, Mapping), f"{item_label} must be an object")
        _require(
            set(supplied) == CONFLICT_CLAIM_FIELDS,
            f"{item_label} fields must be exact",
        )
        conflict_key = _require_identifier(
            supplied.get("conflict_key"),
            f"{item_label}.conflict_key",
        )
        mode = supplied.get("mode")
        _require(
            mode in {"exclusive", "capacity"},
            f"{item_label}.mode must be exclusive or capacity",
        )
        amount = _require_u64(
            supplied.get("amount_u64"),
            f"{item_label}.amount_u64",
            positive=True,
        )
        if mode == "exclusive":
            _require(
                amount == 1,
                f"{item_label} exclusive claim must request exactly one unit",
            )
        claims.append(supplied)
    keys = [str(item["conflict_key"]) for item in claims]
    _require(
        len(keys) == len(set(keys)),
        f"{label} cannot repeat a conflict_key",
    )
    expected_order = sorted(
        claims,
        key=lambda item: (
            item["conflict_key"],
            item["mode"],
            item["amount_u64"],
        ),
    )
    _require(claims == expected_order, f"{label} must use canonical claim order")
    return claims


def _validate_world_step_attempt_payload(payload: Mapping[str, Any]) -> bool:
    is_world_step = _has_any_fields(payload, WORLD_STEP_ATTEMPT_EXTENSION_FIELDS)
    if not is_world_step:
        return False
    _require(
        WORLD_STEP_ATTEMPT_EXTENSION_FIELDS.issubset(payload),
        "World Step attempt extension fields must be complete",
    )
    _require_world_step(payload.get("source_world_step"), "source_world_step")
    _require_canonical_sha256(
        payload.get("source_snapshot_hash"),
        "source_snapshot_hash",
    )
    _require_canonical_sha256(
        payload.get("world_step_context_commitment_sha256"),
        "world_step_context_commitment_sha256",
    )
    physically_feasible = payload.get("physically_feasible_at_attempt")
    conflict_admitted = payload.get("conflict_admitted")
    _require(
        isinstance(physically_feasible, bool),
        "physically_feasible_at_attempt must be boolean",
    )
    _require(
        isinstance(conflict_admitted, bool),
        "conflict_admitted must be boolean",
    )
    _require_identifier(
        payload.get("physical_feasibility_reason"),
        "physical_feasibility_reason",
    )
    _validate_conflict_claims(payload.get("conflict_claims"), "conflict_claims")
    _require(
        payload.get("feasible_at_attempt")
        is (physically_feasible and conflict_admitted),
        "World Step attempt feasibility must equal physical feasibility and conflict admission",
    )
    return True


def _validate_pending_move_payload(
    value: Any,
    label: str,
    *,
    event_tick: int,
) -> Mapping[str, Any]:
    _require(isinstance(value, Mapping), f"{label} must be an object")
    _require(set(value) == PENDING_MOVE_FIELDS, f"{label} fields must be exact")
    edge_id = _require_identifier(value.get("edge_id"), f"{label}.edge_id")
    from_scene_id = _require_identifier(
        value.get("from_scene_id"),
        f"{label}.from_scene_id",
    )
    to_scene_id = _require_identifier(
        value.get("to_scene_id"),
        f"{label}.to_scene_id",
    )
    _require(
        from_scene_id != to_scene_id,
        f"{label} must connect two different scenes",
    )
    _require(
        edge_id == directed_edge_id(from_scene_id, to_scene_id),
        f"{label}.edge_id is not the deterministic directed edge identity",
    )
    progress = _require_u64(
        value.get("progress_work_u64"),
        f"{label}.progress_work_u64",
        positive=True,
    )
    required = _require_u64(
        value.get("required_work_u64"),
        f"{label}.required_work_u64",
        positive=True,
    )
    _require(progress < required, f"{label} must remain incomplete")
    started = _require_world_step(
        value.get("started_at_world_step"),
        f"{label}.started_at_world_step",
    )
    last_progress = _require_world_step(
        value.get("last_progress_world_step"),
        f"{label}.last_progress_world_step",
    )
    _require(
        started <= last_progress <= event_tick,
        f"{label} progress steps must be ordered and not in the future",
    )
    return value


def _validate_movement_result_payload(
    value: Any,
    label: str,
    *,
    event_tick: int,
    expect_completed: bool,
) -> Mapping[str, Any]:
    _require(isinstance(value, Mapping), f"{label} must be an object")
    _require(set(value) == MOVEMENT_RESULT_FIELDS, f"{label} fields must be exact")
    edge_id = _require_identifier(value.get("edge_id"), f"{label}.edge_id")
    from_scene_id = _require_identifier(
        value.get("from_scene_id"),
        f"{label}.from_scene_id",
    )
    to_scene_id = _require_identifier(
        value.get("to_scene_id"),
        f"{label}.to_scene_id",
    )
    _require(
        from_scene_id != to_scene_id,
        f"{label} must connect two different scenes",
    )
    _require(
        edge_id == directed_edge_id(from_scene_id, to_scene_id),
        f"{label}.edge_id is not the deterministic directed edge identity",
    )
    required = _require_u64(
        value.get("required_work_u64"),
        f"{label}.required_work_u64",
        positive=True,
    )
    previous = _require_u64(
        value.get("previous_progress_work_u64"),
        f"{label}.previous_progress_work_u64",
    )
    requested = _require_u64(
        value.get("requested_work_u64"),
        f"{label}.requested_work_u64",
        positive=True,
    )
    applied = _require_u64(
        value.get("applied_work_u64"),
        f"{label}.applied_work_u64",
        positive=True,
    )
    discarded = _require_u64(
        value.get("discarded_work_u64"),
        f"{label}.discarded_work_u64",
    )
    next_progress = _require_u64(
        value.get("next_progress_work_u64"),
        f"{label}.next_progress_work_u64",
    )
    remaining = _require_u64(
        value.get("remaining_work_u64"),
        f"{label}.remaining_work_u64",
    )
    _require(previous < required, f"{label} previous progress must be incomplete")
    _require(
        applied == min(requested, required - previous),
        f"{label} applied work must be capped by remaining edge work",
    )
    _require(
        discarded == requested - applied,
        f"{label} discarded work must equal unused requested work",
    )
    _require(
        next_progress == previous + applied
        and remaining == required - next_progress,
        f"{label} progress arithmetic is inconsistent",
    )
    completed = value.get("completed")
    _require(isinstance(completed, bool), f"{label}.completed must be boolean")
    _require(
        completed is (next_progress == required),
        f"{label}.completed contradicts its progress",
    )
    _require(
        completed is expect_completed,
        f"{label}.completed contradicts its event kind",
    )
    if completed:
        _require(
            value.get("status") == "completed",
            f"{label} completed status is invalid",
        )
        _require(
            value.get("next_current_scene_id") == to_scene_id,
            f"{label} completed movement must arrive at its target",
        )
        _require(
            value.get("next_pending_move") is None,
            f"{label} completed movement cannot retain a pending move",
        )
    else:
        _require(
            value.get("status") == "progressed",
            f"{label} incomplete movement must record positive progress",
        )
        _require(
            value.get("next_current_scene_id") == from_scene_id,
            f"{label} incomplete movement must remain at its origin",
        )
        pending = _validate_pending_move_payload(
            value.get("next_pending_move"),
            f"{label}.next_pending_move",
            event_tick=event_tick,
        )
        for field in (
            "edge_id",
            "from_scene_id",
            "to_scene_id",
            "required_work_u64",
        ):
            _require(
                pending.get(field) == value.get(field),
                f"{label} pending {field} differs from its result",
            )
        _require(
            pending.get("progress_work_u64") == next_progress
            and pending.get("last_progress_world_step") == event_tick,
            f"{label} pending progress differs from its result boundary",
        )
    return value


def _walk_strings(value: Any, path: str = "$") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(value, str):
        found.append((path, value))
    elif isinstance(value, Mapping):
        for key, item in value.items():
            found.extend(_walk_strings(str(key), f"{path}.<key>"))
            found.extend(_walk_strings(item, f"{path}.{key}"))
    elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        for index, item in enumerate(value):
            found.extend(_walk_strings(item, f"{path}[{index}]"))
    return found


def assert_no_forbidden_generative_semantics(value: Any) -> None:
    for path, text in _walk_strings(value):
        if text in {
            "sleep_debt_u64",
            "sleep_debt_awake_gain_u64",
            "rest_sleep_debt_recovery_u64",
        }:
            # Packet 3A uses the physiological sleep-debt term as an exact
            # independent body channel, not as social debt or generative rank.
            continue
        lowered = text.casefold()
        for token in FORBIDDEN_GENERATIVE_TOKENS:
            if token.casefold() in lowered:
                raise ContractViolation(f"forbidden generative social semantic at {path}: {token}")


# @section:event_envelope_validation - 事件外壳、角色与直接父级校验
def validate_event_shape(event: Mapping[str, Any]) -> None:
    schema_version = event.get("schema_version")
    expected_fields = EVENT_FIELDS_BY_SCHEMA.get(schema_version)
    _require(expected_fields is not None, "unsupported event schema")
    _require(
        set(event) == expected_fields,
        f"event fields must be exact: {sorted(expected_fields)}",
    )
    for field in ("event_id", "phase", "kind", "actor_id", "scope", "previous_event_hash", "event_hash"):
        _require(isinstance(event[field], str) and bool(event[field]), f"{field} must be a non-empty string")
    for field in ("sequence", "cycle", "tick"):
        _require(isinstance(event[field], int) and not isinstance(event[field], bool) and event[field] >= 0, f"{field} must be a non-negative integer")
    _require(event["phase"] in PHASES, f"unknown phase: {event['phase']}")
    _require(event["kind"] in KNOWN_EVENT_KINDS, f"unknown event kind: {event['kind']}")
    _require(event["scope"] in SCOPES, f"unknown scope: {event['scope']}")
    _require(
        event["phase"] == EVENT_PHASE_BY_KIND[event["kind"]],
        f"{event['kind']} must use phase {EVENT_PHASE_BY_KIND[event['kind']]}",
    )
    _require(
        event["scope"] == EVENT_SCOPE_BY_KIND[event["kind"]],
        f"{event['kind']} must use scope {EVENT_SCOPE_BY_KIND[event['kind']]}",
    )
    required_system_actor = SYSTEM_ACTOR_BY_KIND.get(event["kind"])
    if required_system_actor is not None:
        _require(
            event["actor_id"] == required_system_actor,
            f"{event['kind']} must be produced by {required_system_actor}",
        )
    elif event["actor_id"].startswith("system:"):
        _require(
            event["actor_id"]
            in _ADDITIONAL_SYSTEM_ACTORS_BY_KIND.get(event["kind"], frozenset()),
            f"{event['kind']} cannot be produced by {event['actor_id']}",
        )
    _require(event["owner_actor_id"] is None or isinstance(event["owner_actor_id"], str), "invalid owner_actor_id")
    _require(event["location_id"] is None or isinstance(event["location_id"], str), "invalid location_id")
    _require(isinstance(event["parent_event_ids"], list), "parent_event_ids must be a list")
    _require(all(isinstance(item, str) and item for item in event["parent_event_ids"]), "invalid parent event ID")
    _require(len(set(event["parent_event_ids"])) == len(event["parent_event_ids"]), "duplicate parent event ID")
    _require(isinstance(event["payload"], dict), "payload must be an object")
    if schema_version in {
        RESIDENT_ACTION_EVENT_SCHEMA_VERSION,
        RESIDENT_BODY_EVENT_SCHEMA_VERSION,
        RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION,
        RESIDENT_AGENCY_EVENT_SCHEMA_VERSION,
        RESIDENT_ADULT_EVENT_SCHEMA_VERSION,
        RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
        RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
        RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
        RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
        RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
        RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
    }:
        _require(
            event["evidence_type"] == expected_event_evidence_type(event["kind"]),
            "versioned evidence type does not match its event kind",
        )
        _validate_naturalistic_settled_payload(event)
    _require(len(event["previous_event_hash"]) == 64 and len(event["event_hash"]) == 64, "event hashes must be SHA-256")
    if event["scope"] == "private":
        _require(bool(event["owner_actor_id"]), "private event requires owner_actor_id")
        _require(
            event["owner_actor_id"] == event["actor_id"],
            "private event producer must equal its subject owner",
        )
        _require(event["kind"] in PRIVATE_KINDS, f"private scope is not legal for {event['kind']}")
    else:
        _require(event["owner_actor_id"] is None, "non-private event cannot declare owner_actor_id")
    if event["kind"] in PRIVATE_KINDS:
        _require(event["scope"] == "private", f"{event['kind']} must be private")
    if event["kind"] in WORLD_FACT_KINDS:
        _require(event["scope"] == "world", f"{event['kind']} must be a world fact")
    if event["kind"] not in ROOT_KINDS:
        _require(bool(event["parent_event_ids"]), f"{event['kind']} requires at least one parent")
    if event["kind"] in ROOT_KINDS:
        _require(not event["parent_event_ids"], "root event cannot have parents")
        _require(event["sequence"] == 0 and event["tick"] == 0, "root event must be sequence/tick zero")
    if event["phase"] == "initial":
        _require(event["tick"] == 0, "initial facts must remain at tick zero")
    assert_no_forbidden_generative_semantics(event["payload"])


def validate_direct_parent_kinds(kind: str, parent_kinds: set[str]) -> None:
    required = DIRECT_PARENT_REQUIREMENTS.get(kind)
    if required is not None and not parent_kinds.intersection(required):
        raise ContractViolation(f"{kind} requires a direct parent in {sorted(required)}; got {sorted(parent_kinds)}")


def _require_coordination_pack_ref(value: Any, pack_kind: str) -> None:
    _require(
        isinstance(value, Mapping)
        and set(value) == {"pack_kind", "pack_id", "pack_version", "packet_id"}
        and value.get("pack_kind") == pack_kind
        and value.get("packet_id") == "M7B"
        and all(
            isinstance(value.get(field), str) and bool(value.get(field))
            for field in ("pack_id", "pack_version")
        ),
        f"coordination {pack_kind} pack ref is invalid",
    )


# @section:physical_fact_commitment_validation - 行动结算与物理事实承诺绑定
def _validate_action_fact_commitment(
    event: Mapping[str, Any], settlement: Mapping[str, Any]
) -> None:
    payload = event["payload"]
    settled = settlement["payload"]
    commitment = settled.get("physical_commitment")
    _require(isinstance(commitment, Mapping), "action fact requires a settled physical commitment")
    operation = commitment.get("operation")
    expected_kind = expected_primary_action_fact_kind(settled)
    _require(operation in PRIMARY_ACTION_FACT_BY_OPERATION, "action fact has an unknown committed operation")
    _require(expected_kind is not None, "a no-effect operation cannot produce a primary world mutation")
    _require(event["kind"] == expected_kind, "world mutation kind differs from the settled physical operation")
    _require(event["actor_id"] == settlement["actor_id"], "world mutation actor differs from its settlement")
    _require(event["tick"] == settlement["tick"], "action fact must share its settlement tick")

    if event["kind"] == "resident_care_settled":
        expected_fields = {
            "schema_version",
            "provider_actor_id",
            "target_actor_id",
            "location_id",
            "status",
            "failure_reason",
            "risk_draw_u64",
            "risk_modulus_u64",
            "risk_threshold_u64",
            "source_account_id",
            "resource",
            "source_before_u64",
            "source_after_u64",
            "amount_u64",
            "provider_channels_before",
            "provider_channels_after",
            "target_channels_before",
            "target_channels_after",
            "actual_duration_ticks",
            "opportunity_cost_policy",
            "relation_event_id",
            "care_pack_ref",
        }
        if payload.get("schema_version") == RESIDENT_CARE_FACT_SCHEMA_VERSION:
            expected_fields |= {
                "destination_account_id",
                "destination_before_u64",
                "destination_after_u64",
            }
        _require(set(payload) == expected_fields, "resident care fact fields must be exact")
        _require(
            payload["schema_version"]
            in {
                RESIDENT_CARE_FACT_SCHEMA_VERSION_V1,
                RESIDENT_CARE_FACT_SCHEMA_VERSION,
            }
            and operation == "provide_basic_care"
            and payload["provider_actor_id"] == event["actor_id"]
            and payload["provider_actor_id"] == commitment.get("provider_actor_id")
            and payload["target_actor_id"] == commitment.get("target_actor_id")
            and payload["location_id"] == event["location_id"]
            and payload["source_account_id"] == commitment.get("source_account_id")
            and payload["resource"] == commitment.get("resource") == "basic_care"
            and payload["amount_u64"] == commitment.get("amount")
            and payload["actual_duration_ticks"] == commitment.get("actual_duration_ticks")
            and payload["relation_event_id"] == commitment.get("relation_event_id")
            and payload["care_pack_ref"] == commitment.get("care_pack_ref"),
            "resident care fact differs from its committed operation",
        )
        if payload["schema_version"] == RESIDENT_CARE_FACT_SCHEMA_VERSION:
            _require(
                payload["destination_account_id"]
                == commitment.get("destination_account_id")
                == "sink:consumed"
                and payload["destination_after_u64"]
                == payload["destination_before_u64"] + payload["amount_u64"],
                "resident care sink settlement differs from its commitment",
            )
        _require(
            isinstance(payload["care_pack_ref"], Mapping)
            and payload["care_pack_ref"].get("pack_kind")
            == PACK_KIND_RELATION_CARE_ACTION_COST,
            "resident care fact pack ref is invalid",
        )
        _require(
            payload["status"] in {"COMPLETED", "FAILED_RESCUE"}
            and (
                (payload["status"] == "COMPLETED" and payload["failure_reason"] is None)
                or (
                    payload["status"] == "FAILED_RESCUE"
                    and payload["failure_reason"] == "registered-rescue-risk"
                )
            ),
            "resident care fact outcome is invalid",
        )
    elif event["kind"] == "resource_transferred":
        for field in ("resource", "source_account_id", "destination_account_id", "amount"):
            _require(payload.get(field) == commitment.get(field), f"resource mutation {field} differs from commitment")
    elif event["kind"] == "resource_transformed":
        validate_resource_transformation(payload)
        for payload_field, commitment_field in (
            ("recipe_id", "recipe_id"),
            ("input_resource", "input_resource"),
            ("input_account_id", "input_account_id"),
            ("input_amount_u64", "input_amount_u64"),
            ("transformed_sink_account_id", "transformed_sink_account_id"),
            ("output_resource", "output_resource"),
            ("output_account_id", "output_account_id"),
            ("output_amount_u64", "output_amount_u64"),
            ("operation_domain", "operation_domain"),
        ):
            _require(
                payload.get(payload_field) == commitment.get(commitment_field),
                f"resource transformation {payload_field} differs from commitment",
            )
    elif event["kind"] == "actor_moved":
        _require(payload.get("actor_id") == event["actor_id"], "movement payload actor differs from settlement actor")
        _require(payload.get("from_location_id") == commitment.get("from_location_id"), "movement source differs from commitment")
        _require(payload.get("to_location_id") == commitment.get("to_location_id"), "movement destination differs from commitment")
        if "movement_schema_version" in payload:
            _require(
                set(payload) == WORLD_STEP_ACTOR_MOVED_PAYLOAD_FIELDS,
                "World Step actor_moved payload fields must be exact",
            )
            _require(
                set(commitment) == WORLD_STEP_MOVE_COMMITMENT_FIELDS,
                "World Step move commitment fields must be exact",
            )
            _require(
                payload.get("movement_schema_version")
                == commitment.get("movement_schema_version")
                == WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
                "World Step movement schema is invalid",
            )
            movement_result = _validate_movement_result_payload(
                payload.get("movement_result"),
                "actor_moved.movement_result",
                event_tick=event["tick"],
                expect_completed=True,
            )
            _require(
                movement_result == commitment.get("movement_result"),
                "movement fact result differs from its commitment",
            )
            _require(
                payload.get("from_location_id")
                == movement_result.get("from_scene_id")
                and payload.get("to_location_id")
                == movement_result.get("to_scene_id"),
                "movement fact locations differ from its movement result",
            )
            _require(
                payload.get("operation_domain") == "body_movement",
                "World Step arrival operation domain is invalid",
            )
            released = payload.get("released_body_block_target_ids")
            _require(
                isinstance(released, list)
                and all(
                    isinstance(target_id, str) and bool(target_id)
                    for target_id in released
                )
                and released == sorted(set(released)),
                "World Step arrival released body blocks must be sorted and unique",
            )
            _require(
                commitment.get("target_actor_id") == event["actor_id"],
                "World Step move target actor differs from its settlement actor",
            )
            _require(
                event.get("location_id") == payload.get("to_location_id"),
                "World Step arrival event location must be its destination",
            )
            _require(
                settlement.get("location_id")
                == movement_result.get("from_scene_id"),
                "World Step arrival settlement location must be its origin",
            )
            _require(
                WORLD_STEP_SETTLEMENT_EXTENSION_FIELDS.issubset(settled),
                "World Step arrival requires a World Step settlement",
            )
    elif event["kind"] == "move_progressed":
        _require(
            set(payload) == MOVE_PROGRESSED_PAYLOAD_FIELDS,
            "move_progressed payload fields must be exact",
        )
        _require(
            set(commitment) == WORLD_STEP_MOVE_COMMITMENT_FIELDS,
            "World Step move commitment fields must be exact",
        )
        _require(
            payload.get("movement_schema_version")
            == commitment.get("movement_schema_version")
            == WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
            "World Step movement schema is invalid",
        )
        _require(
            payload.get("actor_id")
            == event["actor_id"]
            == commitment.get("target_actor_id"),
            "movement progress actor differs from its settlement actor",
        )
        movement_result = _validate_movement_result_payload(
            payload.get("movement_result"),
            "move_progressed.movement_result",
            event_tick=event["tick"],
            expect_completed=False,
        )
        _require(
            movement_result == commitment.get("movement_result"),
            "movement progress result differs from its commitment",
        )
        _require(
            movement_result.get("from_scene_id")
            == commitment.get("from_location_id")
            and movement_result.get("to_scene_id")
            == commitment.get("to_location_id"),
            "movement progress locations differ from its commitment",
        )
        _require(
            payload.get("operation_domain") == "body_movement",
            "movement progress operation domain is invalid",
        )
        _require(
            event.get("location_id") == movement_result.get("from_scene_id"),
            "movement progress event location must remain its origin",
        )
        _require(
            settlement.get("location_id")
            == movement_result.get("from_scene_id"),
            "movement progress settlement location must be its origin",
        )
        _require(
            WORLD_STEP_SETTLEMENT_EXTENSION_FIELDS.issubset(settled),
            "movement progress requires a World Step settlement",
        )
    elif event["kind"] == "move_cancelled":
        _require(
            set(payload) == MOVE_CANCELLED_PAYLOAD_FIELDS,
            "move_cancelled payload fields must be exact",
        )
        _require(
            set(commitment) == WORLD_STEP_CANCEL_MOVE_COMMITMENT_FIELDS,
            "World Step cancel_move commitment fields must be exact",
        )
        _require(
            payload.get("movement_schema_version")
            == commitment.get("movement_schema_version")
            == WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
            "World Step movement schema is invalid",
        )
        _require(
            payload.get("actor_id")
            == event["actor_id"]
            == commitment.get("target_actor_id"),
            "movement cancellation actor differs from its settlement actor",
        )
        pending = _validate_pending_move_payload(
            payload.get("before_pending_move"),
            "move_cancelled.before_pending_move",
            event_tick=event["tick"],
        )
        _require(
            pending == commitment.get("before_pending_move"),
            "movement cancellation pending move differs from its commitment",
        )
        for field in ("reason", "operation_domain"):
            _require(
                payload.get(field) == commitment.get(field),
                f"movement cancellation {field} differs from its commitment",
            )
        _require_identifier(payload.get("reason"), "move_cancelled.reason")
        _require(
            payload.get("operation_domain") == "body_movement",
            "movement cancellation operation domain is invalid",
        )
        _require(
            event.get("location_id") == pending.get("from_scene_id"),
            "movement cancellation event location must remain its origin",
        )
        _require(
            settlement.get("location_id") == pending.get("from_scene_id"),
            "movement cancellation settlement location must be its origin",
        )
        _require(
            WORLD_STEP_SETTLEMENT_EXTENSION_FIELDS.issubset(settled),
            "movement cancellation requires a World Step settlement",
        )
    elif event["kind"] == "signal_emitted":
        _require(payload.get("sender_actor_id") == event["actor_id"], "signal sender differs from settlement actor")
        for fact_field, commitment_field in (
            ("signal_id", "signal_id"),
            ("recipient_actor_id", "target_actor_id"),
            ("operation_domain", "operation_domain"),
            ("physical_form", "physical_form"),
            ("semantic_payload_sha256", "semantic_payload_sha256"),
            ("trace_tokens", "trace_tokens"),
            ("source_identity_visible", "source_identity_visible"),
            ("emitted_tick", "emitted_tick"),
            ("expires_tick", "expires_tick"),
            ("location_id", "origin_location_id"),
            ("space_id", "origin_space_id"),
        ):
            _require(payload.get(fact_field) == commitment.get(commitment_field), f"signal {fact_field} differs from commitment")
        _require(event["tick"] == commitment.get("emitted_tick"), "signal tick differs from commitment")
        _require(event["location_id"] == commitment.get("origin_location_id"), "signal event location differs from commitment")
    elif event["kind"] == "object_relocated":
        _require(payload.get("object_id") == commitment.get("object_id"), "relocated object differs from commitment")
        if operation == "pick_up_object":
            _require(
                payload.get("after_location") == {"kind": "carried_by_actor", "id": event["actor_id"]},
                "pickup fact does not place the object on the acting body",
            )
        else:
            _require(payload.get("after_location") == commitment.get("destination"), "placement destination differs from commitment")
    elif event["kind"] == "object_state_changed":
        _require(payload.get("object_id") == commitment.get("object_id"), "object state target differs from commitment")
        expected_field = "open" if operation in {"open_object", "close_object"} else "locked"
        expected_after = operation in {"open_object", "lock_object"}
        _require(payload.get("field") == expected_field, "object state field differs from commitment")
        _require(payload.get("after") is expected_after, "object state value differs from commitment")
    elif event["kind"] == "actor_space_changed":
        space_id = commitment.get("space_id")
        if operation == "enter_space":
            _require(payload.get("from_space_id") is None and payload.get("to_space_id") == space_id, "space entry differs from commitment")
        else:
            _require(payload.get("from_space_id") == space_id and payload.get("to_space_id") is None, "space exit differs from commitment")
    elif event["kind"] == "body_block_changed":
        _require(payload.get("target_id") == commitment.get("target_id"), "body block target differs from commitment")
        expected_after = event["actor_id"] if operation == "set_body_block" else None
        _require(payload.get("after_blocker_actor_id") == expected_after, "body block result differs from commitment")
    elif event["kind"] == "resident_body_support_applied":
        validate_resident_body_support_fact(payload)
        _require(
            operation == "rest_body"
            and commitment.get("target_actor_id") == event["actor_id"]
            and commitment.get("operation_domain") == payload.get("operation_domain")
            and commitment.get("actual_duration_ticks")
            == payload.get("actual_duration_ticks"),
            "resident body rest fact differs from its committed operation",
        )


def _root_object_context(root_payload: Mapping[str, Any], object_id: str) -> dict[str, Any]:
    objects = {
        item.get("object_id"): item
        for item in root_payload.get("objects", [])
        if isinstance(item, Mapping) and isinstance(item.get("object_id"), str)
    }
    actors = {
        item.get("actor_id"): item
        for item in root_payload.get("actors", [])
        if isinstance(item, Mapping) and isinstance(item.get("actor_id"), str)
    }
    spaces = {
        item.get("space_id"): item
        for item in root_payload.get("spaces", [])
        if isinstance(item, Mapping) and isinstance(item.get("space_id"), str)
    }
    item = objects.get(object_id)
    _require(item is not None, "physical object seed is absent from the root")
    location = item.get("location")
    chain: list[str] = []
    seen = {object_id}
    while isinstance(location, Mapping) and location.get("kind") == "inside_object":
        container_id = location.get("id")
        _require(
            isinstance(container_id, str)
            and container_id in objects
            and container_id not in seen,
            "root physical object containment is invalid",
        )
        seen.add(container_id)
        chain.append(container_id)
        location = objects[container_id].get("location")
    _require(isinstance(location, Mapping), "root physical object has no location")
    location_kind = location.get("kind")
    location_ref = location.get("id")
    _require(isinstance(location_ref, str), "root physical object location reference is invalid")
    if location_kind == "carried_by_actor":
        actor = actors.get(location_ref)
        _require(actor is not None, "root carried object references an unknown actor")
        return {
            "location_id": actor.get("location_id"),
            "space_id": actor.get("space_id"),
            "carrier_actor_id": location_ref,
            "container_chain": chain,
        }
    if location_kind == "inside_space":
        space = spaces.get(location_ref)
        _require(space is not None, "root object references an unknown space")
        return {
            "location_id": space.get("parent_location_id"),
            "space_id": location_ref,
            "carrier_actor_id": None,
            "container_chain": chain,
        }
    _require(location_kind == "at_location", "root object terminal location kind is invalid")
    return {
        "location_id": location_ref,
        "space_id": None,
        "carrier_actor_id": None,
        "container_chain": chain,
    }


# @section:world_step_resolution_validation - 世界步解析结果与全部尝试的确定性校验
def _validate_world_step_resolution(
    event: Mapping[str, Any],
    parents: Sequence[Mapping[str, Any]],
) -> None:
    payload = event["payload"]
    _require(
        set(payload) == WORLD_STEP_RESOLUTION_FIELDS,
        "world_step_resolved payload fields must be exact",
    )
    _require(
        payload.get("schema_version") == WORLD_STEP_RESOLUTION_SCHEMA_VERSION,
        "unsupported World Step resolution schema",
    )
    world_step = _require_world_step(payload.get("world_step"), "world_step")
    _require(
        world_step == event["tick"],
        "World Step resolution counter must equal its event tick",
    )
    source_snapshot_hash = _require_canonical_sha256(
        payload.get("source_snapshot_hash"),
        "source_snapshot_hash",
    )
    context_commitment = _require_canonical_sha256(
        payload.get("context_commitment_sha256"),
        "context_commitment_sha256",
    )
    _require(
        payload.get("resolution_policy") == WORLD_STEP_RESOLUTION_POLICY,
        "unsupported World Step resolution policy",
    )

    eligible_actor_ids = payload.get("eligible_actor_ids")
    _require(isinstance(eligible_actor_ids, list), "eligible_actor_ids must be a list")
    validated_actor_ids = [
        _require_identifier(actor_id, "eligible actor ID")
        for actor_id in eligible_actor_ids
    ]
    _require(
        validated_actor_ids == sorted(set(validated_actor_ids)),
        "eligible_actor_ids must be sorted and unique",
    )

    time_parents = [parent for parent in parents if parent["kind"] == "time_advanced"]
    attempt_parents = [parent for parent in parents if parent["kind"] == "action_attempted"]
    _require(
        len(time_parents) == 1
        and len(parents) == 1 + len(attempt_parents),
        "world_step_resolved parents must be exactly one time event and its action attempts",
    )
    _require(
        time_parents[0]["tick"] == event["tick"],
        "World Step resolver time parent must be from the same tick",
    )
    attempts_by_actor: dict[str, Mapping[str, Any]] = {}
    for attempt in attempt_parents:
        actor_id = _require_identifier(attempt.get("actor_id"), "attempt actor ID")
        _require(
            actor_id not in attempts_by_actor,
            "World Step resolver cannot contain duplicate actor attempts",
        )
        _require(
            attempt["tick"] == event["tick"],
            "World Step attempt parent must be from the resolver tick",
        )
        attempt_payload = attempt["payload"]
        _require(
            _validate_world_step_attempt_payload(attempt_payload),
            "World Step resolver requires World Step attempts",
        )
        _require(
            attempt_payload["source_world_step"] == world_step
            and attempt_payload["source_snapshot_hash"] == source_snapshot_hash
            and attempt_payload["world_step_context_commitment_sha256"]
            == context_commitment,
            "World Step attempt source context differs from its resolver",
        )
        attempts_by_actor[actor_id] = attempt
    _require(
        set(attempts_by_actor) == set(validated_actor_ids),
        "World Step attempts must cover every eligible actor exactly once",
    )

    ordered_attempts = [
        attempts_by_actor[actor_id] for actor_id in validated_actor_ids
    ]
    attempt_event_ids = payload.get("attempt_event_ids")
    _require(
        isinstance(attempt_event_ids, list)
        and attempt_event_ids
        == [attempt["event_id"] for attempt in ordered_attempts],
        "attempt_event_ids must follow eligible actor order and cover every attempt",
    )

    capacities = payload.get("capacities")
    _require(isinstance(capacities, dict), "capacities must be an object")
    validated_capacities: dict[str, int] = {}
    for conflict_key, capacity in capacities.items():
        validated_key = _require_identifier(conflict_key, "capacity conflict key")
        validated_capacities[validated_key] = _require_u64(
            capacity,
            f"capacity for {validated_key}",
        )

    results = payload.get("results")
    _require(isinstance(results, list), "World Step results must be a list")
    _require(
        len(results) == len(validated_actor_ids),
        "World Step results must cover every eligible actor",
    )
    result_actor_ids: list[str] = []
    required_capacity_keys: set[str] = set()
    for index, result in enumerate(results):
        result_label = f"results[{index}]"
        _require(isinstance(result, Mapping), f"{result_label} must be an object")
        _require(
            set(result) == WORLD_STEP_RESULT_FIELDS,
            f"{result_label} fields must be exact",
        )
        actor_id = _require_identifier(result.get("actor_id"), f"{result_label}.actor_id")
        result_actor_ids.append(actor_id)
        _require(
            index < len(validated_actor_ids)
            and actor_id == validated_actor_ids[index],
            "World Step results must be sorted by actor_id",
        )
        attempt = attempts_by_actor.get(actor_id)
        _require(attempt is not None, "World Step result names an ineligible actor")
        attempt_payload = attempt["payload"]
        _require_identifier(
            result.get("decision_id"),
            f"{result_label}.decision_id",
        )
        _require_identifier(
            result.get("attempt_event_id"),
            f"{result_label}.attempt_event_id",
        )
        _require(
            result["decision_id"] == attempt_payload.get("decision_id")
            and result["attempt_event_id"] == attempt["event_id"],
            "World Step result is detached from its actor attempt",
        )
        _require(
            isinstance(result.get("physically_feasible_at_attempt"), bool)
            and isinstance(result.get("conflict_admitted"), bool),
            "World Step result feasibility fields must be boolean",
        )
        _require_identifier(
            result.get("physical_reason"),
            f"{result_label}.physical_reason",
        )
        _require_identifier(
            result.get("conflict_reason"),
            f"{result_label}.conflict_reason",
        )
        claims = _validate_conflict_claims(
            result.get("conflict_claims"),
            f"{result_label}.conflict_claims",
        )
        required_capacity_keys.update(
            str(claim["conflict_key"])
            for claim in claims
            if claim["mode"] == "capacity"
        )
        _require(
            result["physically_feasible_at_attempt"]
            == attempt_payload["physically_feasible_at_attempt"]
            and result["physical_reason"]
            == attempt_payload["physical_feasibility_reason"]
            and result["conflict_admitted"]
            == attempt_payload["conflict_admitted"]
            and result["conflict_claims"] == attempt_payload["conflict_claims"],
            "World Step result differs from its committed attempt outcome",
        )
    _require(
        result_actor_ids == validated_actor_ids,
        "World Step result actors must equal eligible_actor_ids",
    )
    _require(
        required_capacity_keys.issubset(validated_capacities),
        "World Step resolution lacks a declared claim capacity",
    )


# @section:event_causal_semantics - 各事件类型的载荷与因果语义校验
def validate_event_semantics(event: Mapping[str, Any], parents: Sequence[Mapping[str, Any]]) -> None:
    """Bind payload references to explicit causal parents.

    The hash chain protects bytes. These checks protect meaning: an event
    cannot name evidence, a prior belief, a candidate, or a settlement that is
    absent from its declared causal edge.
    """

    kind = event["kind"]
    payload = event["payload"]
    parent_by_id = {parent["event_id"]: parent for parent in parents}
    parent_kinds = {parent["kind"] for parent in parents}

    # @section:clock_world_step_and_seed_events - 时钟、世界步解析与初始物理事实
    if kind in INFORMATION_EVENT_KINDS:
        validate_information_event_payload(event, parents)
    elif kind == "time_advanced":
        _require(payload == {"to_tick": event["tick"]}, "time_advanced must name its own tick")
    elif kind == "world_step_resolved":
        _validate_world_step_resolution(event, parents)
    elif kind == "resident_body_exposure_recorded":
        validate_resident_body_exposure(payload)
        _require(
            len(parents) == 1 and parents[0]["scope"] == "world",
            "resident body exposure requires exactly one authoritative world cause",
        )
        _require(
            event["location_id"] is not None,
            "resident body exposure requires its physical location",
        )
    elif kind == "resident_ecology_exposure_recorded":
        validate_resident_ecology_exposure(payload)
        _require(
            bool(parents) and all(parent["scope"] == "world" for parent in parents),
            "resident ecology exposure requires authoritative world causes",
        )
        _require(
            set(payload["direct_cause_event_ids"]) == set(parent_by_id),
            "resident ecology exposure must name every direct cause exactly",
        )
        _require(
            event["location_id"] == payload["location_id"],
            "resident ecology exposure location mismatch",
        )
    elif kind in {
        "physical_actor_seeded",
        "physical_space_seeded",
        "physical_object_seeded",
    }:
        roots = [parent for parent in parents if parent["kind"] == "world_initialized"]
        _require(
            len(parents) == 1 and len(roots) == 1,
            "expanded physical seed requires exactly the root parent",
        )
        root_payload = roots[0]["payload"]
        if kind == "physical_actor_seeded":
            _require(set(payload) == {"actor", "space_id"}, "physical actor seed fields are invalid")
            actor = payload.get("actor")
            _require(isinstance(actor, Mapping), "physical actor seed requires an actor")
            actor_id = actor.get("actor_id")
            matching = [
                item
                for item in root_payload.get("actors", [])
                if isinstance(item, Mapping) and item.get("actor_id") == actor_id
            ]
            _require(len(matching) == 1 and actor == matching[0], "physical actor seed differs from root state")
            _require(
                payload.get("space_id") == actor.get("space_id")
                == root_payload.get("actor_spaces", {}).get(actor_id),
                "physical actor seed space differs from the root mapping",
            )
            _require(event["location_id"] == actor.get("location_id"), "physical actor seed location mismatch")
        elif kind == "physical_space_seeded":
            _require(set(payload) == {"space"}, "physical space seed fields are invalid")
            space = payload.get("space")
            _require(isinstance(space, Mapping), "physical space seed requires a space")
            space_id = space.get("space_id")
            matching = [
                item
                for item in root_payload.get("spaces", [])
                if isinstance(item, Mapping) and item.get("space_id") == space_id
            ]
            _require(len(matching) == 1 and space == matching[0], "physical space seed differs from root state")
            _require(
                event["location_id"] == space.get("parent_location_id"),
                "physical space seed location mismatch",
            )
        else:
            _require(
                set(payload) == {"object", "resolved_context"},
                "physical object seed fields are invalid",
            )
            item = payload.get("object")
            _require(isinstance(item, Mapping), "physical object seed requires an object")
            object_id = item.get("object_id")
            matching = [
                candidate
                for candidate in root_payload.get("objects", [])
                if isinstance(candidate, Mapping)
                and candidate.get("object_id") == object_id
            ]
            _require(len(matching) == 1 and item == matching[0], "physical object seed differs from root state")
            expected_context = _root_object_context(root_payload, str(object_id))
            _require(
                payload.get("resolved_context") == expected_context,
                "physical object seed context differs from root containment",
            )
            _require(
                event["location_id"] == expected_context["location_id"],
                "physical object seed location mismatch",
            )
    # @section:actor_profile_seed_events - 居民决策画像的种子承诺
    elif kind == "actor_profile_seeded":
        _require(
            set(payload) == ACTOR_PROFILE_PAYLOAD_FIELDS,
            "actor profile seed fields are invalid",
        )
        _require(
            len(parents) == 1 and parents[0]["kind"] == "physical_actor_seeded",
            "actor profile seed requires exactly one physical actor parent",
        )
        physical_actor_event = parents[0]
        physical_actor = physical_actor_event["payload"].get("actor")
        _require(
            isinstance(physical_actor, Mapping)
            and physical_actor.get("actor_id") == event["actor_id"],
            "actor profile seed differs from its physical actor parent",
        )
        _require(
            payload.get("actor_id") == event["actor_id"]
            == event["owner_actor_id"],
            "actor profile seed actor differs from its private owner",
        )
        _require(
            payload.get("physical_actor_event_id")
            == physical_actor_event["event_id"],
            "actor profile seed must identify its direct physical actor parent",
        )
        _require(
            event["tick"] == physical_actor_event["tick"] == 0
            and event["location_id"] == physical_actor_event["location_id"]
            == physical_actor.get("location_id"),
            "actor profile seed must share its physical actor's initial place and time",
        )
        _require(
            payload.get("derivation") == ACTOR_PROFILE_DERIVATION,
            "actor profile derivation is invalid",
        )
        profile = payload.get("profile")
        _require(
            isinstance(profile, Mapping) and set(profile) == ACTOR_PROFILE_FIELDS,
            "actor profile fields are invalid",
        )
        _require(
            all(
                isinstance(value, int)
                and not isinstance(value, bool)
                and 1 <= value <= 8
                for value in profile.values()
            ),
            "actor profile values must be integers in the inclusive range 1..8",
        )
        _require(
            payload.get("profile_commitment_sha256") == sha256_json(profile),
            "actor profile commitment differs from its profile",
        )
    # @section:resident_learning_events - M5 私有来源、规则版本与检索生命周期
    # @section:resident_coordination_events - M7B per-person evidence chains
    elif kind == "resident_coordination_proposal_recorded":
        _require(
            set(payload) == {"proposal", "pack_refs"},
            "coordination proposal event fields are invalid",
        )
        proposal = validate_coordination_proposal(payload["proposal"])
        _require(
            event["schema_version"]
            in {
                RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
                RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
                RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
            }
            and event["scope"] == "world"
            and event["actor_id"] == proposal["proposer_actor_id"]
            and proposal["active_from_tick"] <= event["tick"]
            <= proposal["expires_after_tick"],
            "coordination proposal actor, version, or active window is invalid",
        )
        _require(
            set(parent_by_id)
            == {proposal["carrier_event_id"], *proposal["source_event_ids"]},
            "coordination proposal parents differ from carrier and sources",
        )
        carrier = parent_by_id.get(proposal["carrier_event_id"])
        _require(
            carrier is not None
            and carrier["kind"] in {"signal_emitted", "physical_object_seeded"}
            and carrier["location_id"] == event["location_id"],
            "coordination proposal requires a local physical signal or object carrier",
        )
        source_actions = [
            parent
            for parent in parents
            if parent["kind"] == "action_settled"
            and parent["actor_id"] == event["actor_id"]
            and parent["payload"].get("status") == "COMPLETED"
        ]
        _require(
            (carrier["kind"] == "signal_emitted" and carrier["actor_id"] == event["actor_id"])
            or bool(source_actions),
            "an object-carried proposal requires the proposer's settled ordinary action",
        )
        _require(
            isinstance(payload["pack_refs"], Mapping)
            and set(payload["pack_refs"])
            == {
                PACK_KIND_COORDINATION_INTEGRATION,
                PACK_KIND_COORDINATION_DELIVERY_RESPONSE,
            },
            "coordination proposal pack refs are invalid",
        )
        for pack_kind, pack in payload["pack_refs"].items():
            _require_coordination_pack_ref(pack, pack_kind)
    elif kind == "resident_coordination_received":
        _require(
            set(payload)
            == {
                "proposal_id",
                "proposal_event_id",
                "delivery_event_id",
                "forced_presence_only",
                "pack_ref",
            },
            "coordination reception fields are invalid",
        )
        proposal_event = parent_by_id.get(payload["proposal_event_id"])
        delivery = parent_by_id.get(payload["delivery_event_id"])
        _require(
            proposal_event is not None
            and proposal_event["kind"] == "resident_coordination_proposal_recorded"
            and delivery is not None
            and delivery["kind"]
            in {"signal_arrived", "observation_recorded", "physical_object_seeded"}
            and len(parents) == 2,
            "coordination reception requires exactly its proposal and delivery",
        )
        proposal = proposal_event["payload"]["proposal"]
        delivery_valid = (
            delivery["kind"] == "signal_arrived"
            and delivery["payload"].get("recipient_actor_id") == event["actor_id"]
            and proposal["carrier_event_id"] in delivery["parent_event_ids"]
        ) or (
            delivery["kind"] == "observation_recorded"
            and delivery["actor_id"] == event["actor_id"]
            and proposal["carrier_event_id"]
            in delivery["payload"].get("observed_event_ids", [])
        ) or (
            delivery["kind"] == "physical_object_seeded"
            and delivery["event_id"] == proposal["carrier_event_id"]
            and delivery["location_id"] == event["location_id"]
        )
        _require(
            payload["proposal_id"] == proposal["proposal_id"]
            and event["actor_id"] == event["owner_actor_id"]
            and event["actor_id"] in proposal["recipient_actor_ids"]
            and proposal_event["location_id"] == event["location_id"]
            and delivery_valid
            and isinstance(payload["forced_presence_only"], bool),
            "coordination reception recipient or carrier lineage is invalid",
        )
        _require_coordination_pack_ref(
            payload["pack_ref"], PACK_KIND_COORDINATION_DELIVERY_RESPONSE
        )
    elif kind == "resident_coordination_interpreted":
        _require(
            set(payload)
            == {
                "proposal_id",
                "proposal_event_id",
                "received_event_id",
                "interpretation_code",
                "belief_head_event_ids",
                "relation_head_event_ids",
                "m7a_evidence_event_ids",
                "m7a_evidence_adapter_records",
                "pack_ref",
            },
            "coordination interpretation fields are invalid",
        )
        receipt = parent_by_id.get(payload["received_event_id"])
        proposal_event = parent_by_id.get(payload["proposal_event_id"])
        _require(
            receipt is not None
            and receipt["kind"] == "resident_coordination_received"
            and proposal_event is not None
            and proposal_event["kind"] == "resident_coordination_proposal_recorded"
            and receipt["actor_id"] == event["actor_id"] == event["owner_actor_id"]
            and payload["proposal_id"] == receipt["payload"]["proposal_id"],
            "coordination interpretation owner or proposal lineage is invalid",
        )
        _require(
            isinstance(payload["interpretation_code"], str)
            and bool(payload["interpretation_code"]),
            "coordination interpretation code is invalid",
        )
        allowed_private_heads = {
            "belief_updated",
            "resident_rule_imported",
            "resident_rule_formed",
            "resident_rule_revised",
            "resident_rule_lifecycle_changed",
        }
        for field, allowed in (
            ("belief_head_event_ids", allowed_private_heads),
            (
                "relation_head_event_ids",
                {"resident_relation_edge_updated", "resident_relation_lifecycle_changed"},
            ),
        ):
            ids = payload[field]
            _require(
                isinstance(ids, list)
                and len(ids) == len(set(ids))
                and all(
                    event_id in parent_by_id
                    and parent_by_id[event_id]["kind"] in allowed
                    and parent_by_id[event_id]["owner_actor_id"] == event["actor_id"]
                    for event_id in ids
                ),
                f"coordination interpretation {field} are invalid",
            )
        m7a_ids = payload["m7a_evidence_event_ids"]
        adapter_records = payload["m7a_evidence_adapter_records"]
        _require(
            isinstance(m7a_ids, list)
            and len(m7a_ids) == len(set(m7a_ids))
            and isinstance(adapter_records, list)
            and len(adapter_records) == len(m7a_ids),
            "M7A evidence adapter declarations are invalid",
        )
        if event["schema_version"] == RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION:
            _require(
                not m7a_ids and not adapter_records,
                "standalone M7B must fail closed without the parent adapter",
            )
        else:
            records_by_source = {
                record.get("source_event_id"): record
                for record in adapter_records
                if isinstance(record, Mapping)
            }
            _require(
                len(records_by_source) == len(adapter_records)
                and set(records_by_source) == set(m7a_ids),
                "M7A adapter records must bind one-to-one to declared sources",
            )
            for source_event_id in m7a_ids:
                source_event = parent_by_id.get(source_event_id)
                _require(
                    source_event is not None,
                    "M7A adapter source must be a direct parent",
                )
                validate_m7a_coordination_adapter_record(
                    records_by_source[source_event_id],
                    source_event=source_event,
                    observer_actor_id=event["actor_id"],
                )
        _require(
            set(parent_by_id)
            == {
                payload["proposal_event_id"],
                payload["received_event_id"],
                *payload["belief_head_event_ids"],
                *payload["relation_head_event_ids"],
                *m7a_ids,
            },
            "coordination interpretation parents differ from declared private heads",
        )
        _require_coordination_pack_ref(
            payload["pack_ref"], PACK_KIND_COORDINATION_DELIVERY_RESPONSE
        )
    elif kind == "resident_coordination_response_claimed":
        _require(
            set(payload)
            == {
                "proposal_id",
                "proposal_event_id",
                "response_kind",
                "response_world_evidence_event_id",
                "public_commitment_sha256",
            },
            "coordination public response fields are invalid",
        )
        proposal_event = parent_by_id.get(payload["proposal_event_id"])
        evidence = parent_by_id.get(payload["response_world_evidence_event_id"])
        _require(
            proposal_event is not None
            and proposal_event["kind"] == "resident_coordination_proposal_recorded"
            and evidence is not None
            and evidence["kind"] in {"signal_emitted", "action_settled"}
            and len(parents) == 2,
            "coordination public response requires proposal and ordinary action evidence",
        )
        proposal = proposal_event["payload"]["proposal"]
        _require(
            payload["proposal_id"] == proposal["proposal_id"]
            and event["actor_id"] in proposal["recipient_actor_ids"]
            and evidence["actor_id"] == event["actor_id"]
            and evidence["sequence"] > proposal_event["sequence"]
            and payload["response_kind"] in RESPONSE_KINDS,
            "coordination public response actor, kind, or timing is invalid",
        )
        _require_canonical_sha256(
            payload["public_commitment_sha256"],
            "coordination public response commitment",
        )
    elif kind == "resident_coordination_response_recorded":
        _require(
            set(payload)
            == {
                "proposal_id",
                "proposal_event_id",
                "interpretation_event_id",
                "response_claim_event_id",
                "response_kind",
                "pack_ref",
            },
            "coordination private response fields are invalid",
        )
        interpretation = parent_by_id.get(payload["interpretation_event_id"])
        response = parent_by_id.get(payload["response_claim_event_id"])
        proposal_event = parent_by_id.get(payload["proposal_event_id"])
        _require(
            interpretation is not None
            and interpretation["kind"] == "resident_coordination_interpreted"
            and response is not None
            and response["kind"] == "resident_coordination_response_claimed"
            and proposal_event is not None
            and proposal_event["kind"] == "resident_coordination_proposal_recorded"
            and len(parents) == 3
            and interpretation["actor_id"] == response["actor_id"]
            == event["actor_id"] == event["owner_actor_id"]
            and payload["proposal_id"] == response["payload"]["proposal_id"]
            and payload["response_kind"] == response["payload"]["response_kind"],
            "coordination private response lineage is invalid",
        )
        _require_coordination_pack_ref(
            payload["pack_ref"], PACK_KIND_COORDINATION_DELIVERY_RESPONSE
        )
    elif kind == "resident_coordination_participation_recorded":
        _require(
            set(payload)
            == {
                "proposal_id",
                "proposal_event_id",
                "ordinary_action_settlement_event_id",
                "ordinary_fact_event_ids",
                "operation",
                "cost_kind",
                "cost_evidence_event_ids",
                "pack_ref",
            },
            "coordination participation fields are invalid",
        )
        proposal_event = parent_by_id.get(payload["proposal_event_id"])
        settlement = parent_by_id.get(payload["ordinary_action_settlement_event_id"])
        _require(
            proposal_event is not None
            and proposal_event["kind"] == "resident_coordination_proposal_recorded"
            and settlement is not None
            and settlement["kind"] == "action_settled"
            and settlement["actor_id"] == event["actor_id"]
            and settlement["payload"].get("status") == "COMPLETED"
            and settlement["payload"].get("operation") == payload["operation"]
            and payload["operation"] in ORDINARY_OPERATIONS
            and settlement["sequence"] > proposal_event["sequence"],
            "coordination participation requires the participant's later settled ordinary action",
        )
        fact_ids = payload["ordinary_fact_event_ids"]
        cost_ids = payload["cost_evidence_event_ids"]
        _require(
            isinstance(fact_ids, list)
            and len(fact_ids) == len(set(fact_ids))
            and isinstance(cost_ids, list)
            and len(cost_ids) == len(set(cost_ids))
            and payload["ordinary_action_settlement_event_id"] in cost_ids
            and set(fact_ids).issubset(cost_ids)
            and all(
                event_id in parent_by_id
                and parent_by_id[event_id]["scope"] == "world"
                and parent_by_id[event_id]["actor_id"] == event["actor_id"]
                for event_id in [*fact_ids, *cost_ids]
            ),
            "coordination participation fact or cost lineage is invalid",
        )
        _require(
            set(parent_by_id)
            == {
                payload["proposal_event_id"],
                payload["ordinary_action_settlement_event_id"],
                *fact_ids,
                *cost_ids,
            }
            and payload["cost_kind"]
            in {"main-action-time", "resource", "body", "resource-and-body"},
            "coordination participation parents or cost kind are invalid",
        )
        _require_coordination_pack_ref(
            payload["pack_ref"], PACK_KIND_COORDINATION_PARTICIPATION_AFFILIATION
        )
    elif kind == "resident_affiliation_claim_recorded":
        _require(
            set(payload)
            == {
                "proposal_id",
                "proposal_event_id",
                "transition",
                "world_evidence_event_id",
                "claim_commitment_sha256",
                "pack_ref",
            },
            "resident affiliation claim fields are invalid",
        )
        proposal_event = parent_by_id.get(payload["proposal_event_id"])
        evidence = parent_by_id.get(payload["world_evidence_event_id"])
        _require(
            proposal_event is not None
            and proposal_event["kind"] == "resident_coordination_proposal_recorded"
            and evidence is not None
            and evidence["kind"] in {"signal_emitted", "action_settled"}
            and evidence["actor_id"] == event["actor_id"]
            and evidence["sequence"] > proposal_event["sequence"]
            and len(parents) == 2
            and payload["transition"] in AFFILIATION_TRANSITIONS,
            "resident affiliation claim requires the claimant's later signal",
        )
        proposal = proposal_event["payload"]["proposal"]
        _require(
            payload["proposal_id"] == proposal["proposal_id"]
            and event["actor_id"] != proposal["proposer_actor_id"],
            "resident affiliation proposal identity is invalid",
        )
        _require_canonical_sha256(
            payload["claim_commitment_sha256"],
            "resident affiliation claim commitment",
        )
        _require_coordination_pack_ref(
            payload["pack_ref"], PACK_KIND_COORDINATION_PARTICIPATION_AFFILIATION
        )
    elif kind == "resident_coordination_outcome_recorded":
        _require(
            set(payload)
            == {
                "proposal_id",
                "proposal_event_id",
                "outcome_kind",
                "participation_event_ids",
                "world_evidence_event_ids",
                "claim_commitment_sha256",
                "pack_ref",
            },
            "coordination outcome claim fields are invalid",
        )
        proposal_event = parent_by_id.get(payload["proposal_event_id"])
        participation_ids = payload["participation_event_ids"]
        evidence_ids = payload["world_evidence_event_ids"]
        _require(
            proposal_event is not None
            and proposal_event["kind"] == "resident_coordination_proposal_recorded"
            and isinstance(participation_ids, list)
            and bool(participation_ids)
            and len(participation_ids) == len(set(participation_ids))
            and isinstance(evidence_ids, list)
            and bool(evidence_ids)
            and len(evidence_ids) == len(set(evidence_ids)),
            "coordination outcome requires proposal, participation, and world evidence",
        )
        proposal = proposal_event["payload"]["proposal"]
        _require(
            payload["proposal_id"] == proposal["proposal_id"]
            and event["actor_id"] == proposal["proposer_actor_id"]
            and payload["outcome_kind"] in OUTCOME_KINDS
            and all(
                event_id in parent_by_id
                and parent_by_id[event_id]["kind"]
                == "resident_coordination_participation_recorded"
                and parent_by_id[event_id]["payload"]["proposal_id"]
                == payload["proposal_id"]
                for event_id in participation_ids
            )
            and all(
                event_id in parent_by_id
                and parent_by_id[event_id]["scope"] == "world"
                and parent_by_id[event_id]["kind"]
                != "resident_coordination_outcome_recorded"
                for event_id in evidence_ids
            )
            and set(parent_by_id)
            == {
                payload["proposal_event_id"],
                *participation_ids,
                *evidence_ids,
            },
            "coordination outcome actor or evidence lineage is invalid",
        )
        _require_canonical_sha256(
            payload["claim_commitment_sha256"],
            "coordination outcome claim commitment",
        )
        _require_coordination_pack_ref(
            payload["pack_ref"], PACK_KIND_COORDINATION_PARTICIPATION_AFFILIATION
        )
    elif kind == "resident_rule_imported":
        _require(
            set(payload)
            == {"actor_id", "adult_rule_id", "adult_rule_event_id", "rule", "pack_refs"},
            "resident rule import fields are invalid",
        )
        _require(
            event["schema_version"]
            in {
                RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
                RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
                RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
                RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
                RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
                RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
            }
            and event["tick"] == 0
            and payload["actor_id"] == event["actor_id"] == event["owner_actor_id"],
            "resident rule import owner, version, or tick is invalid",
        )
        adult_parents = [parent for parent in parents if parent["kind"] == "adult_rules_seeded"]
        _require(
            len(parents) == 1 and len(adult_parents) == 1,
            "resident rule import requires exactly one adult-rule parent",
        )
        parent = adult_parents[0]
        _require(
            parent["actor_id"] == event["actor_id"]
            and payload["adult_rule_event_id"] == parent["event_id"],
            "resident rule import parent identity is invalid",
        )
        source_rules = parent["payload"].get("rules", [])
        matches = [
            rule for rule in source_rules if rule.get("rule_id") == payload["adult_rule_id"]
        ]
        _require(len(matches) == 1, "resident rule import source must resolve once")
        imported = validate_learning_rule(payload["rule"])
        _require(
            imported["owner_actor_id"] == event["actor_id"]
            and imported["source_summary"]["source_event_ids"] == [parent["event_id"]],
            "resident rule import lineage differs from its M4B parent",
        )
        _require(
            isinstance(payload["pack_refs"], Mapping)
            and set(payload["pack_refs"])
            == {
                PACK_KIND_LEARNING_MEMORY_LIFECYCLE,
                PACK_KIND_LEARNING_UPDATE_REVISION,
            },
            "resident rule import pack refs are invalid",
        )
    elif kind == "resident_learning_source_recorded":
        _require(
            set(payload) == {"source", "pack_ref"},
            "resident learning source fields are invalid",
        )
        _require(
            event["schema_version"]
            in {
                RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
                RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
                RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
                RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
                RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
                RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
            },
            "resident learning source requires event-v7, event-v8, or event-v9",
        )
        source = validate_learning_source(payload["source"])
        _require(
            set(source["evidence_event_ids"]).issubset(parent_by_id)
            and all(parent_by_id[event_id]["scope"] != "audit" for event_id in source["evidence_event_ids"]),
            "resident learning source evidence must be direct non-audit parents",
        )
        _require(
            isinstance(payload["pack_ref"], Mapping)
            and payload["pack_ref"].get("pack_kind")
            == PACK_KIND_LEARNING_SOURCE_LINEAGE,
            "resident learning source pack ref is invalid",
        )
    elif kind in {"resident_rule_formed", "resident_rule_revised"}:
        _require(
            set(payload)
            == {"rule", "source_event_id", "previous_head_event_id", "pack_refs"},
            f"{kind} fields are invalid",
        )
        source_parents = [
            parent for parent in parents if parent["kind"] == "resident_learning_source_recorded"
        ]
        _require(len(source_parents) == 1, f"{kind} requires exactly one source parent")
        _require(
            payload["source_event_id"] == source_parents[0]["event_id"],
            f"{kind} source head differs from its parent",
        )
        rule = validate_learning_rule(payload["rule"])
        _require(
            rule["owner_actor_id"] == event["actor_id"],
            f"{kind} rule owner mismatch",
        )
        prior_id = payload["previous_head_event_id"]
        if kind == "resident_rule_formed":
            _require(prior_id is None, "formed rule cannot name a prior head")
        else:
            _require(
                isinstance(prior_id, str)
                and prior_id in parent_by_id
                and parent_by_id[prior_id]["kind"]
                in {
                    "resident_rule_imported",
                    "resident_rule_formed",
                    "resident_rule_revised",
                    "resident_rule_lifecycle_changed",
                },
                "revised rule must cite its direct current head",
            )
        _require(
            isinstance(payload["pack_refs"], Mapping)
            and set(payload["pack_refs"])
            == {
                PACK_KIND_LEARNING_MEMORY_LIFECYCLE,
                PACK_KIND_LEARNING_UPDATE_REVISION,
            },
            f"{kind} pack refs are invalid",
        )
    elif kind == "resident_rule_lifecycle_changed":
        _require(
            set(payload)
            == {"rule", "previous_head_event_id", "transition", "pack_refs"},
            "resident rule lifecycle fields are invalid",
        )
        rule = validate_learning_rule(payload["rule"])
        prior_id = payload["previous_head_event_id"]
        _require(
            rule["owner_actor_id"] == event["actor_id"]
            and isinstance(prior_id, str)
            and prior_id in parent_by_id
            and payload["transition"] in RULE_LIFECYCLE_STATUSES | {"decayed"},
            "resident rule lifecycle head or transition is invalid",
        )
        _require(
            isinstance(payload["pack_refs"], Mapping)
            and set(payload["pack_refs"])
            == {
                PACK_KIND_LEARNING_MEMORY_LIFECYCLE,
                PACK_KIND_LEARNING_UPDATE_REVISION,
            },
            "resident rule lifecycle pack refs are invalid",
        )
    elif kind == "resident_rule_recalled":
        _require(
            set(payload)
            == {"decision_id", "rule_id", "rule_head_event_id", "pack_ref"},
            "resident rule recall fields are invalid",
        )
        head_id = payload["rule_head_event_id"]
        _require(
            isinstance(head_id, str)
            and head_id in parent_by_id
            and parent_by_id[head_id]["kind"]
            in {
                "resident_rule_imported",
                "resident_rule_formed",
                "resident_rule_revised",
                "resident_rule_lifecycle_changed",
            }
            and any(parent["kind"] == "goal_transitioned" for parent in parents),
            "resident rule recall requires goal and current rule-head parents",
        )
        _require(
            isinstance(payload["pack_ref"], Mapping)
            and payload["pack_ref"].get("pack_kind")
            == PACK_KIND_LEARNING_MEMORY_LIFECYCLE,
            "resident rule recall pack ref is invalid",
        )
    # @section:adult_prior_and_rule_seed_events - M4B 成人先验、规则与纯调节评估
    # @section:resident_relation_events - M6 private source, attribution, edge, and lifecycle
    elif kind == "resident_relation_source_recorded":
        _require(set(payload) == {"source", "pack_ref"}, "resident relation source fields are invalid")
        _require(
            event["schema_version"]
            in {
                RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
                RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
                RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
                RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
                RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
            },
            "resident relation source requires the M6-M7 parent lineage",
        )
        source = validate_relation_source(payload["source"])
        _require(
            source["owner_actor_id"] == event["actor_id"] == event["owner_actor_id"],
            "resident relation source owner mismatch",
        )
        _require(
            set(source["evidence_event_ids"]).issubset(parent_by_id)
            and all(parent_by_id[event_id]["scope"] != "audit" for event_id in source["evidence_event_ids"]),
            "resident relation source evidence must be direct non-audit parents",
        )
        _require(
            isinstance(payload["pack_ref"], Mapping)
            and payload["pack_ref"].get("pack_kind") == PACK_KIND_RELATION_EVIDENCE_UPDATE,
            "resident relation source pack ref is invalid",
        )
    elif kind == "resident_relation_attribution_recorded":
        _require(
            set(payload) == {"attribution", "source_event_id", "pack_ref"},
            "resident relation attribution fields are invalid",
        )
        attribution = validate_relation_attribution(payload["attribution"])
        source_parents = [parent for parent in parents if parent["kind"] == "resident_relation_source_recorded"]
        _require(
            len(source_parents) == 1
            and payload["source_event_id"] == source_parents[0]["event_id"]
            and attribution["source_event_id"] == source_parents[0]["event_id"]
            and attribution["owner_actor_id"] == event["actor_id"] == event["owner_actor_id"],
            "resident relation attribution source or owner is invalid",
        )
        source = source_parents[0]["payload"]["source"]
        _require(
            attribution["target_actor_id"] == source["target_actor_id"]
            and attribution["root_source_id"] == source["root_source_id"],
            "resident relation attribution differs from its believed source",
        )
        _require(
            isinstance(payload["pack_ref"], Mapping)
            and payload["pack_ref"].get("pack_kind") == PACK_KIND_RELATION_EVIDENCE_UPDATE,
            "resident relation attribution pack ref is invalid",
        )
    elif kind == "resident_relation_edge_updated":
        expected_fields = {
            "owner_actor_id",
            "target_actor_id",
            "component_key",
            "dimension",
            "domain",
            "before_estimate_i64",
            "requested_delta_i64",
            "applied_delta_i64",
            "after_estimate_i64",
            "hysteresis_reason",
            "independent_root_source_ids",
            "source_event_id",
            "attribution_event_id",
            "previous_head_event_id",
            "pack_refs",
        }
        _require(set(payload) == expected_fields, "resident relation edge fields are invalid")
        attribution_parents = [parent for parent in parents if parent["kind"] == "resident_relation_attribution_recorded"]
        _require(
            len(attribution_parents) == 1
            and payload["attribution_event_id"] == attribution_parents[0]["event_id"],
            "resident relation edge requires exactly one attribution parent",
        )
        attribution = attribution_parents[0]["payload"]["attribution"]
        _require(
            payload["owner_actor_id"] == attribution["owner_actor_id"] == event["actor_id"] == event["owner_actor_id"]
            and payload["target_actor_id"] == attribution["target_actor_id"]
            and payload["dimension"] == attribution["dimension"]
            and payload["domain"] == attribution["domain"]
            and payload["requested_delta_i64"] == attribution["delta_i64"]
            and payload["component_key"] == relation_component_key(attribution["dimension"], attribution["domain"]),
            "resident relation edge differs from its attribution",
        )
        prior_id = payload["previous_head_event_id"]
        _require(
            prior_id is None
            or (
                isinstance(prior_id, str)
                and prior_id in parent_by_id
                and parent_by_id[prior_id]["kind"]
                in {"resident_relation_edge_updated", "resident_relation_lifecycle_changed"}
            ),
            "resident relation edge prior head is invalid",
        )
        _require(
            isinstance(payload["pack_refs"], Mapping)
            and set(payload["pack_refs"])
            == {PACK_KIND_RELATION_EVIDENCE_UPDATE, PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS},
            "resident relation edge pack refs are invalid",
        )
    elif kind == "resident_relation_lifecycle_changed":
        _require(
            set(payload)
            == {
                "owner_actor_id",
                "target_actor_id",
                "component_key",
                "dimension",
                "domain",
                "before_estimate_i64",
                "after_estimate_i64",
                "previous_head_event_id",
                "transition",
                "pack_ref",
            },
            "resident relation lifecycle fields are invalid",
        )
        prior_id = payload["previous_head_event_id"]
        _require(
            payload["owner_actor_id"] == event["actor_id"] == event["owner_actor_id"]
            and payload["component_key"] == relation_component_key(payload["dimension"], payload["domain"])
            and payload["transition"] == "decayed-toward-zero"
            and isinstance(prior_id, str)
            and prior_id in parent_by_id
            and parent_by_id[prior_id]["kind"]
            in {"resident_relation_edge_updated", "resident_relation_lifecycle_changed"},
            "resident relation lifecycle identity or head is invalid",
        )
        _require(
            isinstance(payload["pack_ref"], Mapping)
            and payload["pack_ref"].get("pack_kind") == PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS,
            "resident relation lifecycle pack ref is invalid",
        )
    # @section:resident_threat_events - M7A intent/contact/body/resource/observe/attribute separation
    elif kind in THREAT_EVENT_KINDS:
        _require(
            event["schema_version"]
            in {
                RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
                RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
                RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
            },
            "resident threat events require standalone event-v9 or parent event-v11",
        )
        validate_resident_threat_event(kind, payload)
        if kind == THREAT_INTENT_RECORDED:
            _require(set(payload) == {"intent", "pack_ref"}, "threat intent fields are invalid")
            _require(payload["intent"].get("issuer_actor_id") == event["actor_id"] == event["owner_actor_id"], "threat intent owner is invalid")
        elif kind == THREAT_INTERPRETATION_RECORDED:
            _require(set(payload) == {"interpretation", "pack_ref"}, "threat interpretation fields are invalid")
            arrivals = [parent for parent in parents if parent["kind"] == "signal_arrived"]
            _require(len(arrivals) == 1 and payload["interpretation"].get("signal_event_id") == arrivals[0]["event_id"], "threat interpretation must cite one arrived signal")
            _require(payload["interpretation"].get("target_actor_id") == event["actor_id"] == event["owner_actor_id"], "threat interpretation owner is invalid")
        elif kind == THREAT_OPTIONS_GENERATED:
            _require(set(payload) == {"interpretation_event_id", "options", "pack_ref"}, "threat option fields are invalid")
            interpretation_parents = [parent for parent in parents if parent["kind"] == THREAT_INTERPRETATION_RECORDED]
            _require(len(interpretation_parents) == 1 and payload["interpretation_event_id"] == interpretation_parents[0]["event_id"], "threat options require their private interpretation")
        elif kind == THREAT_CONTACT_RESOLVED:
            _require(set(payload) == {"contact", "pack_ref", "observer_actor_ids"}, "threat contact fields are invalid")
            settlements = [parent for parent in parents if parent["kind"] == "action_settled"]
            _require(len(settlements) == 1 and payload["contact"].get("action_event_id") == settlements[0]["event_id"], "threat contact requires its action settlement")
            _require(payload["contact"].get("attacker_actor_id") == event["actor_id"], "threat contact attacker is invalid")
        elif kind == THREAT_RESPONSE_SETTLED:
            expected = {"response_kind", "issuer_actor_id", "target_actor_id", "intent_id", "source_fact_event_ids", "resource", "amount_u64", "recognition_claimed", "pack_ref"}
            _require(set(payload) == expected, "threat response fields are invalid")
            _require(payload["target_actor_id"] == event["actor_id"] and set(payload["source_fact_event_ids"]).issubset(parent_by_id), "threat response actor or facts are invalid")
        elif kind == THREAT_OBSERVATION_RECORDED:
            _require(set(payload) == {"observation", "pack_ref"}, "threat observation fields are invalid")
            observation = payload["observation"]
            _require(observation.get("owner_actor_id") == event["actor_id"] == event["owner_actor_id"] and observation.get("source_event_id") in parent_by_id, "threat observation owner or source is invalid")
        elif kind == THREAT_ATTRIBUTION_RECORDED:
            _require(set(payload) == {"attribution", "observation_event_id", "pack_ref"}, "threat attribution fields are invalid")
            observations = [parent for parent in parents if parent["kind"] == THREAT_OBSERVATION_RECORDED]
            _require(len(observations) == 1 and payload["observation_event_id"] == observations[0]["event_id"] and payload["attribution"].get("owner_actor_id") == event["actor_id"] == event["owner_actor_id"], "threat attribution observation or owner is invalid")
        elif kind == THREAT_EDGE_UPDATED:
            expected = {"owner_actor_id", "target_actor_id", "edge_key", "dimension", "before_estimate_i64", "applied_delta_i64", "after_estimate_i64", "source_event_id", "attribution_event_id", "previous_head_event_id", "pack_ref"}
            _require(set(payload) == expected, "threat edge fields are invalid")
            attributions = [parent for parent in parents if parent["kind"] == THREAT_ATTRIBUTION_RECORDED]
            _require(len(attributions) == 1 and payload["attribution_event_id"] == attributions[0]["event_id"] and payload["owner_actor_id"] == event["actor_id"] == event["owner_actor_id"], "threat edge attribution or owner is invalid")
        elif kind == THREAT_LIFECYCLE_CHANGED:
            expected = {"owner_actor_id", "target_actor_id", "edge_key", "dimension", "before_estimate_i64", "after_estimate_i64", "previous_head_event_id", "transition", "pack_ref"}
            _require(set(payload) == expected and payload["owner_actor_id"] == event["actor_id"] == event["owner_actor_id"] and payload["transition"] == "decayed-toward-zero", "threat lifecycle fields are invalid")
    elif kind in {"adult_personality_seeded", "adult_rules_seeded"}:
        expected_fields = (
            {"actor_id", "priors", "pack_ref", "initialization_source"}
            if kind == "adult_personality_seeded"
            else {"actor_id", "rules", "pack_ref"}
        )
        _require(set(payload) == expected_fields, f"{kind} fields are invalid")
        _require(
            len(parents) == 1 and parents[0]["kind"] == "world_initialized",
            f"{kind} requires exactly the root parent",
        )
        _require(
            event["schema_version"]
            in {
                RESIDENT_ADULT_EVENT_SCHEMA_VERSION,
                RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
                RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
                RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
                RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
                RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
                RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
            }
            and event["tick"] == 0
            and payload["actor_id"] == event["actor_id"] == event["owner_actor_id"],
            f"{kind} owner, version, or tick is invalid",
        )
        root = parents[0]
        adult_contract = root["payload"].get("resident_adult")
        _require(
            isinstance(adult_contract, Mapping),
            "adult seed root contract is unavailable",
        )
        root_actors = {
            actor.get("actor_id"): actor
            for actor in root["payload"].get("actors", [])
            if isinstance(actor, Mapping)
        }
        actor = root_actors.get(event["actor_id"])
        _require(
            isinstance(actor, Mapping) and actor.get("stage") == "capable",
            "adult seeds are legal only for initial capable actors",
        )
        selected = resolve_resident_adult_packs(adult_contract)
        pack_kind = (
            PACK_KIND_PERSONALITY
            if kind == "adult_personality_seeded"
            else PACK_KIND_RULE_SEEDS
        )
        parent_contract = root["payload"].get("resident_parent")
        selected_pack = (
            resolve_resident_parent_effective_adult_rule_pack(
                parent_contract, adult_contract
            )
            if kind == "adult_rules_seeded"
            and isinstance(parent_contract, Mapping)
            else selected[pack_kind]
        )
        _require(
            payload["pack_ref"] == adult_pack_ref(selected_pack),
            "adult seed pack differs from root execution",
        )
        expected = (
            selected_pack["values"]["priors_by_actor"].get(event["actor_id"])
            if kind == "adult_personality_seeded"
            else selected_pack["values"]["rules_by_actor"].get(event["actor_id"])
        )
        actual = payload["priors"] if kind == "adult_personality_seeded" else payload["rules"]
        _require(actual == expected, "adult seed values differ from the selected pack")
        if kind == "adult_personality_seeded":
            _require(
                payload["initialization_source"] == "adult_initialization_prior",
                "adult personality initialization source is invalid",
            )
    elif kind == "adult_personality_assessed":
        _require(
            set(payload)
            == {
                "decision_id",
                "personality_event_id",
                "rule_event_id",
                "adjustments",
                "pack_refs",
            },
            "adult personality assessment fields are invalid",
        )
        _require(
            event["schema_version"]
            in {
                RESIDENT_ADULT_EVENT_SCHEMA_VERSION,
                RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
                RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
                RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
                RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
                RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
                RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
            },
            "adult personality assessment requires event-v6, event-v7, or event-v8",
        )
        personality_parents = [
            parent for parent in parents if parent["kind"] == "adult_personality_seeded"
        ]
        rule_parents = [
            parent for parent in parents if parent["kind"] == "adult_rules_seeded"
        ]
        feasibility_parents = [
            parent
            for parent in parents
            if parent["kind"] == "candidate_feasibility_assessed"
        ]
        _require(
            len(personality_parents) == len(rule_parents) == len(feasibility_parents) == 1,
            "adult personality assessment requires personality, rule, and feasibility parents",
        )
        _require(
            payload["personality_event_id"] == personality_parents[0]["event_id"]
            and payload["rule_event_id"] == rule_parents[0]["event_id"]
            and all(parent["actor_id"] == event["actor_id"] for parent in parents),
            "adult personality assessment parent identity is invalid",
        )
        adjustments = payload["adjustments"]
        adjustment_keys = set(_mapping_keys(adjustments))
        _require(
            isinstance(adjustments, Mapping)
            and not adjustment_keys.intersection(
                {"action", "candidate", "candidate_signature", "selected_signature"}
            ),
            "adult personality assessment cannot select or create an action",
        )
        _require(
            isinstance(payload["pack_refs"], Mapping)
            and set(payload["pack_refs"])
            == {PACK_KIND_PERSONALITY, PACK_KIND_RULE_SEEDS},
            "adult personality assessment pack refs are invalid",
        )
        _require(
            payload["pack_refs"]
            == {
                PACK_KIND_PERSONALITY: personality_parents[0]["payload"][
                    "pack_ref"
                ],
                PACK_KIND_RULE_SEEDS: rule_parents[0]["payload"]["pack_ref"],
            },
            "adult personality assessment pack refs differ from seed parents",
        )
    elif kind == "agency_knowledge_seeded":
        _require(
            set(payload) == {"actor_id", "knowledge_items", "pack_ref"},
            "agency knowledge seed fields are invalid",
        )
        _require(
            len(parents) == 1 and parents[0]["kind"] == "world_initialized",
            "agency knowledge seed requires exactly the root parent",
        )
        _require(
            event["tick"] == 0
            and payload["actor_id"] == event["actor_id"] == event["owner_actor_id"],
            "agency knowledge seed owner or tick is invalid",
        )
        root_contract = parents[0]["payload"].get("resident_agency")
        _require(isinstance(root_contract, Mapping), "agency knowledge root contract is unavailable")
        parent_contract = parents[0]["payload"].get("resident_parent")
        expected_pack = (
            resolve_resident_parent_effective_agency_pack(
                parent_contract, root_contract
            )
            if isinstance(parent_contract, Mapping)
            else resolve_resident_agency_pack(root_contract)
        )
        _require(
            payload["pack_ref"]
            == {
                "pack_id": expected_pack["pack_id"],
                "pack_version": expected_pack["pack_version"],
                "packet_id": expected_pack["packet_id"],
            },
            "agency knowledge seed pack differs from root execution",
        )
        matching_packs = [
            pack
            for pack in root_contract.get("parameter_registry", {}).get("packs", [])
            if {
                "pack_id": pack.get("pack_id"),
                "pack_version": pack.get("pack_version"),
                "packet_id": pack.get("packet_id"),
            }
            == payload["pack_ref"]
        ]
        _require(len(matching_packs) == 1, "agency knowledge seed pack must resolve exactly once")
        expected_items = expected_pack.get("values", {}).get(
            "knowledge_seeds_by_actor", {}
        ).get(event["actor_id"])
        _require(
            isinstance(expected_items, list)
            and payload["knowledge_items"] == expected_items,
            "agency knowledge items differ from the selected pack",
        )
    elif kind == "need_signals_derived":
        _require(
            set(payload)
            == {"decision_id", "signals", "body_channels_sha256", "pack_ref"},
            "need-signals event fields are invalid",
        )
        _require(
            isinstance(payload["signals"], list),
            "need-signals event requires an explicit signal list",
        )
        signal_ids: list[str] = []
        required_signal_fields = {
            "schema_version",
            "signal_id",
            "actor_id",
            "domain",
            "current_condition",
            "acceptable_range",
            "direction_and_rate",
            "estimated_time_to_harm",
            "reversibility",
            "certainty_and_evidence",
            "currently_blocked_by",
            "source_event_ids",
        }
        for signal in payload["signals"]:
            _require(
                isinstance(signal, Mapping)
                and set(signal) == required_signal_fields
                and signal.get("actor_id") == event["actor_id"],
                "need signal fields or owner are invalid",
            )
            signal_ids.append(signal["signal_id"])
            _require(
                set(signal["source_event_ids"]).issubset(parent_by_id),
                "need signal source must be a direct event parent",
            )
        _require(len(signal_ids) == len(set(signal_ids)), "need signal IDs must be unique")
        _require(
            any(parent["kind"] == "observation_recorded" for parent in parents),
            "need signal derivation requires its current observation",
        )
    elif kind == "goal_transitioned":
        _require(
            set(payload) == {"decision_id", "goals", "pack_ref"},
            "goal-transition event fields are invalid",
        )
        need_parents = [parent for parent in parents if parent["kind"] == "need_signals_derived"]
        _require(len(need_parents) == 1, "goal transition requires exactly one need parent")
        _require(
            payload["decision_id"] == need_parents[0]["payload"].get("decision_id"),
            "goal transition decision differs from its need parent",
        )
        _require(isinstance(payload["goals"], list), "goal transition requires a goal list")
        goal_ids: list[str] = []
        for goal in payload["goals"]:
            _require(
                isinstance(goal, Mapping)
                and goal.get("actor_id") == event["actor_id"]
                and goal.get("status")
                in {"active", "paused", "completed", "failed", "replaced"},
                "goal transition record is invalid",
            )
            goal_ids.append(goal.get("goal_id"))
            prior_goal_event_id = goal.get("prior_goal_event_id")
            if prior_goal_event_id is not None:
                _require(
                    prior_goal_event_id in parent_by_id
                    and parent_by_id[prior_goal_event_id]["kind"] == "goal_transitioned",
                    "goal prior head must be a direct goal-transition parent",
                )
        _require(len(goal_ids) == len(set(goal_ids)), "goal IDs must be unique")
    # @section:observation_evidence_events - 观察投影与直接证据约束
    elif kind == "observation_recorded":
        observed = payload.get("observed_event_ids")
        _require(isinstance(observed, list) and bool(observed), "observation requires observed_event_ids")
        _require(len(observed) == len(set(observed)), "observation evidence cannot contain duplicates")
        _require(payload.get("perception_mode") in OBSERVATION_MODES, "observation perception mode is invalid")
        _require(isinstance(payload.get("projection"), Mapping), "observation projection must be an object")
        for observed_id in observed:
            parent = parent_by_id.get(observed_id)
            _require(parent is not None, "observation may only cite direct parent evidence")
            _require(parent["scope"] == "world", "observation evidence must be a world fact")
            _require(parent["tick"] <= event["tick"], "observation cannot cite future evidence")
        projection = payload["projection"]
        revision_response = projection.get("revision_response")
        if revision_response is not None:
            _require(
                isinstance(revision_response, Mapping)
                and set(revision_response)
                == {
                    "event_id",
                    "kind",
                    "actor_identity_visible",
                    "actor_id",
                    "observable_payload",
                    "responded_to_event_id",
                },
                "practice response projection fields are invalid",
            )
            response_id = revision_response.get("event_id")
            response = parent_by_id.get(response_id)
            _require(
                isinstance(response_id, str)
                and response_id in observed
                and response is not None
                and response["scope"] == "world"
                and response["kind"] in PRACTICE_RESPONSE_KINDS,
                "practice response projection must identify one directly observed world response",
            )
            _require(
                response["kind"] == revision_response.get("kind")
                and response["actor_id"]
                not in {event["actor_id"], "system:world", "system:clock"}
                and response["location_id"] == event["location_id"]
                and response["tick"] < event["tick"],
                "practice response must be a fresh local event from another concrete actor",
            )
            if response["kind"] == "signal_emitted":
                _require(
                    response["payload"].get("recipient_actor_id")
                    == event["actor_id"],
                    "practice response signal must address the observing learner",
                )
            identity_visible = (
                response["kind"] != "signal_emitted"
                or response["payload"].get("source_identity_visible") is True
            )
            _require(
                revision_response.get("actor_identity_visible")
                is identity_visible
                and revision_response.get("actor_id")
                == (response["actor_id"] if identity_visible else None),
                "practice response actor projection contradicts the world response",
            )
            _require(
                revision_response.get("observable_payload")
                == _observable_practice_response_payload(response),
                "practice response observable content differs from its world parent",
            )
            responded_to_ids = _trace_token_values(
                response["payload"], "response-to|"
            )
            _require(
                len(responded_to_ids) == 1
                and revision_response.get("responded_to_event_id")
                == responded_to_ids[0],
                "practice response must visibly identify exactly one learner action",
            )
        if payload.get("perception_mode") == "local_direct_or_received_signal":
            arrivals = [parent for parent in parents if parent["kind"] == "signal_arrived"]
            _require(len(arrivals) <= 1, "one observation cannot receive multiple current signals")
            expected_signal = None
            if arrivals:
                arrived = arrivals[0]["payload"]
                expected_signal = {
                    field: arrived.get(field)
                    for field in (
                        "signal_id",
                        "operation_domain",
                        "physical_form",
                        "semantic_payload_sha256",
                        "trace_tokens",
                        "source_identity_visible",
                        "perceived_source_actor_id",
                        "emitted_tick",
                        "expires_tick",
                        "location_id",
                        "space_id",
                    )
                }
            _require(
                projection.get("current_signal") == expected_signal,
                "received-signal projection differs from its physical arrival",
            )
        elif payload.get("perception_mode") == "current_physical_situation":
            cue = projection.get("cue")
            _require(isinstance(cue, Mapping), "current physical observation requires its cue")
            cue_signal_id = cue.get("signal_event_id")
            expected_signal = None
            if cue_signal_id is not None:
                source = parent_by_id.get(cue_signal_id)
                _require(
                    source is not None and source["kind"] == "signal_emitted",
                    "cue signal must be a direct emitted-signal parent",
                )
                expected_signal = {
                    "signal_id": source["payload"].get("signal_id"),
                    "operation_domain": source["payload"].get("operation_domain"),
                    "physical_form": source["payload"].get("physical_form"),
                    "semantic_payload_sha256": source["payload"].get("semantic_payload_sha256"),
                    "trace_tokens": source["payload"].get("trace_tokens"),
                    "source_identity_visible": source["payload"].get("source_identity_visible") is True,
                    "perceived_source_actor_id": (
                        source["payload"].get("sender_actor_id")
                        if source["payload"].get("source_identity_visible") is True
                        else None
                    ),
                    "emitted_tick": source["payload"].get("emitted_tick"),
                    "expires_tick": source["payload"].get("expires_tick"),
                    "location_id": source["payload"].get("location_id"),
                    "space_id": source["payload"].get("space_id"),
                    "source_event_id": source["event_id"],
                }
            _require(
                projection.get("current_signal") == expected_signal,
                "cue-signal projection differs from its physical emission",
            )
    # @section:interpretation_evidence_events - 私有解释与观察投影的一致性
    elif kind == "interpretation_formed":
        observation_id = payload.get("observation_event_id")
        _require(
            observation_id in parent_by_id and parent_by_id[observation_id]["kind"] == "observation_recorded",
            "interpretation must identify its observation parent",
        )
        projection = parent_by_id[observation_id]["payload"].get("projection", {})
        if "current_signal_actor_id" in payload:
            current_signal = projection.get("current_signal")
            _require(
                payload.get("current_signal_actor_id")
                == (
                    current_signal.get("perceived_source_actor_id")
                    if isinstance(current_signal, Mapping)
                    else None
                ),
                "interpretation signal actor differs from the observation projection",
            )
        if "interpreted_signal" in payload:
            _require(
                payload.get("interpreted_signal") == projection.get("current_signal"),
                "interpreted signal differs from the observation projection",
            )
        profile_parents = [
            parent for parent in parents if parent["kind"] == "actor_profile_seeded"
        ]
        declares_profile = "profile_event_id" in payload
        profile_event_id = payload.get("profile_event_id")
        profile_parent = parent_by_id.get(profile_event_id)
        if declares_profile:
            _require(
                isinstance(profile_event_id, str)
                and profile_parent is not None
                and profile_parent["kind"] == "actor_profile_seeded"
                and len(profile_parents) == 1
                and profile_parent["actor_id"] == event["actor_id"]
                and profile_parent["owner_actor_id"] == event["owner_actor_id"],
                "interpretation profile_event_id must be its same-owner direct actor profile parent",
            )
        else:
            _require(
                not profile_parents,
                "interpretation must declare its direct actor profile parent",
            )
        profile_factors = payload.get("profile_factors")
        if profile_factors is not None:
            profile = (
                profile_parent["payload"].get("profile")
                if profile_parent is not None
                else None
            )
            _require(
                isinstance(profile_factors, Mapping)
                and bool(profile_factors)
                and isinstance(profile, Mapping)
                and set(profile_factors).issubset(profile)
                and all(
                    profile_factors[field] == profile[field]
                    for field in profile_factors
                ),
                "interpretation profile factors must equal its direct profile parent",
            )

        practice = payload.get("practice_interpretation")
        if practice is not None:
            _require(
                isinstance(practice, Mapping)
                and profile_parent is not None
                and practice.get("profile_event_id") == profile_event_id,
                "practice interpretation must cite the same direct actor profile",
            )
            _require(
                profile_factors
                == {
                    "copy_precision_u64": profile_parent["payload"]["profile"][
                        "copy_precision_u64"
                    ]
                },
                "practice interpretation copy factor differs from its actor profile",
            )
            response_assessment = payload.get("response_assessment")
            _require(
                isinstance(response_assessment, Mapping)
                and practice.get("revision_assessment") == response_assessment,
                "practice interpretation fragment and response assessment must agree",
            )
            _require(
                practice.get("observed_tick") == event["tick"],
                "practice interpretation must record its current observation tick",
            )
            prior_memories = [
                parent
                for parent in parents
                if parent["kind"]
                in {"practice_memory_recorded", "practice_memory_revised"}
            ]
            _require(
                len(prior_memories) <= 1,
                "practice interpretation accepts at most one direct prior memory",
            )
            revision_response = projection.get("revision_response")
            if not prior_memories:
                _require(
                    dict(response_assessment)
                    == {
                        "classification": "no-new-response",
                        "content_changes_copy": False,
                        "response_event_id": None,
                    }
                    and revision_response is None
                    and practice.get("interpretation_revision_u64") == 1,
                    "initial practice interpretation cannot claim a revision response",
                )
            else:
                prior_fragment = prior_memories[0]["payload"].get("fragment")
                _require(
                    isinstance(prior_fragment, Mapping)
                    and practice.get("fragment_id")
                    == prior_fragment.get("fragment_id")
                    and practice.get("source_ref")
                    == prior_fragment.get("source_ref"),
                    "practice reinterpretation must continue one retained source",
                )
                content_changes_copy = response_assessment.get(
                    "content_changes_copy"
                )
                if content_changes_copy is True:
                    _require(
                        response_assessment.get("classification")
                        == "visible-copy-correction"
                        and isinstance(revision_response, Mapping)
                        and response_assessment.get("response_event_id")
                        == revision_response.get("event_id"),
                        "practice correction must come from the currently observed response",
                    )
                    source_operation = practice.get("operation_template")
                    prior_operation = prior_fragment.get("operation_template")
                    _require(
                        isinstance(source_operation, Mapping)
                        and isinstance(prior_operation, Mapping)
                        and source_operation != prior_operation
                        and response_assessment.get("source_operation_sha256")
                        == sha256_json(source_operation)
                        and response_assessment.get("prior_operation_sha256")
                        == sha256_json(prior_operation)
                        and response_assessment.get(
                            "response_projection_sha256"
                        )
                        == sha256_json(
                            revision_response.get("observable_payload")
                        ),
                        "practice correction hashes must bind response, old copy, and new copy",
                    )
                    source_form = source_operation.get("physical_form")
                    prior_form = prior_operation.get("physical_form")
                    response_payload = revision_response.get(
                        "observable_payload", {}
                    )
                    expected_forms = sorted(
                        set(
                            _trace_token_values(
                                response_payload, "expected-form|"
                            )
                        )
                    )
                    observed_forms = sorted(
                        set(
                            _trace_token_values(
                                response_payload, "observed-form|"
                            )
                        )
                    )
                    _require(
                        isinstance(source_form, str)
                        and isinstance(prior_form, str)
                        and source_form != prior_form
                        and expected_forms == [source_form]
                        and observed_forms == [prior_form]
                        and response_assessment.get("expected_forms")
                        == expected_forms
                        and response_assessment.get("observed_forms")
                        == observed_forms,
                        "practice correction visible forms must explain the changed copy",
                    )
                    _require(
                        practice.get("interpretation_variant") == "literal-copy"
                        and practice.get("interpretation_revision_u64")
                        == int(
                            prior_fragment.get(
                                "interpretation_revision_u64", 0
                            )
                        )
                        + 1
                        and practice.get("certainty_u64")
                        == min(
                            8,
                            int(prior_fragment.get("certainty_u64", 0)) + 2,
                        ),
                        "practice correction must advance its private revision state",
                    )
                    expected_copy_basis = {
                        "visible_complexity_u64": max(
                            1,
                            len(
                                [
                                    part
                                    for part in source_form.split("-")
                                    if part
                                ]
                            ),
                        ),
                        "copy_precision_u64": profile_factors[
                            "copy_precision_u64"
                        ],
                        "threshold_rule": (
                            "visible-corrective-response-restores-observed-source-form"
                        ),
                    }
                    _require(
                        practice.get("copy_basis") == expected_copy_basis,
                        "practice correction copy basis is not reproducible",
                    )
                else:
                    _require(
                        content_changes_copy is False,
                        "practice response assessment must use a boolean content decision",
                    )
                    if revision_response is None:
                        _require(
                            dict(response_assessment)
                            == {
                                "classification": "no-new-response",
                                "content_changes_copy": False,
                                "response_event_id": None,
                            },
                            "practice repeat without a response must say so exactly",
                        )
                    else:
                        response_payload = revision_response.get(
                            "observable_payload", {}
                        )
                        expected_forms = sorted(
                            set(
                                _trace_token_values(
                                    response_payload, "expected-form|"
                                )
                            )
                        )
                        observed_forms = sorted(
                            set(
                                _trace_token_values(
                                    response_payload, "observed-form|"
                                )
                            )
                        )
                        _require(
                            response_assessment.get("classification")
                            == "visible-non-corrective-response"
                            and response_assessment.get("response_event_id")
                            == revision_response.get("event_id")
                            and response_assessment.get(
                                "response_projection_sha256"
                            )
                            == sha256_json(response_payload)
                            and response_assessment.get("expected_forms")
                            == expected_forms
                            and response_assessment.get("observed_forms")
                            == observed_forms,
                            "non-corrective response assessment differs from visible content",
                        )
                    for field in (
                        "fragment_id",
                        "source_ref",
                        "source_kind",
                        "source_event_id",
                        "interpretation_revision_u64",
                        "interpretation_variant",
                        "cue",
                        "operation_template",
                        "certainty_u64",
                        "copy_basis",
                        "profile_event_id",
                        "callable",
                    ):
                        _require(
                            practice.get(field) == prior_fragment.get(field),
                            "non-corrective contact cannot change retained practice content",
                        )
    # @section:belief_memory_and_current_cue_events - 信念、来源记忆与当前线索约束
    elif kind == "belief_updated":
        revises = payload.get("revises_event_id")
        prior_beliefs = [parent for parent in parents if parent["kind"] == "belief_updated"]
        if revises is None:
            _require(not prior_beliefs, "a belief with a prior belief parent must declare revises_event_id")
        else:
            _require(
                revises in parent_by_id and parent_by_id[revises]["kind"] == "belief_updated",
                "belief revision must cite its direct prior-belief parent",
            )
    elif kind == "source_memory_recorded":
        perceived = payload.get("perceived_source_event")
        _require(isinstance(perceived, Mapping), "source memory requires a perceived source event")
        observed_id = perceived.get("observed_event_id")
        observations = [parent for parent in parents if parent["kind"] == "observation_recorded"]
        _require(bool(observations), "source memory requires an observation parent")
        _require(
            any(observed_id in parent["payload"].get("observed_event_ids", []) for parent in observations),
            "source memory may only retain evidence present in its observation",
        )
    elif kind == "current_q_received":
        trace = payload.get("trace")
        _require(isinstance(trace, Mapping) and trace.get("arrived") is True, "Q must be an arrived trace")
        _require(trace.get("kind") in {"current_request", "visible_clue"}, "Q kind is not admissible")
        _require(trace.get("recipient_actor_id") == event["actor_id"], "Q recipient must be the private owner")
        signal_id = payload.get("signal_id")
        observations = [parent for parent in parents if parent["kind"] == "observation_recorded"]
        current_signals = [parent["payload"].get("projection", {}).get("current_signal") for parent in observations]
        matching_signals = [
            signal
            for signal in current_signals
            if isinstance(signal, Mapping) and signal.get("signal_id") == signal_id
        ]
        _require(
            len(matching_signals) == 1,
            "Q must be traceable to the current observed signal",
        )
        signal = matching_signals[0]
        for trace_field, signal_field in (
            ("operation_domain", "operation_domain"),
            ("tick", "emitted_tick"),
            ("semantic_payload_sha256", "semantic_payload_sha256"),
        ):
            _require(
                trace.get(trace_field) == signal.get(signal_field),
                f"Q trace {trace_field} differs from the observed signal",
            )
        expected_actor = signal.get("perceived_source_actor_id")
        if expected_actor is None:
            expected_actor = f"unknown:{signal_id}"
        _require(trace.get("actor_id") == expected_actor, "Q trace actor differs from perceived source")
    # @section:candidate_and_selection_events - 候选集合、承诺与选择校验
    elif kind == "candidates_generated":
        candidates = payload.get("candidates")
        _require(isinstance(candidates, list) and bool(candidates), "candidate set must be non-empty")
        signatures: list[str] = []
        expected_fields = {
            "signature",
            "primitives",
            "operation_intent",
            "local_change",
            "expected_observable",
            "target_actor_id",
        }
        for candidate in candidates:
            _require(isinstance(candidate, Mapping), "candidate must be an object")
            _require(set(candidate) == expected_fields, "candidate semantic fields must be exact")
            _require(isinstance(candidate["signature"], str) and candidate["signature"], "candidate signature is invalid")
            signatures.append(candidate["signature"])
        _require(len(signatures) == len(set(signatures)), "candidate signatures must be unique")
        activated = payload.get("activated_memory_event_ids", [])
        _require(isinstance(activated, list), "activated memory lineage must be a list")
        _require(len(activated) == len(set(activated)), "activated memory lineage cannot contain duplicates")
        for memory_event_id in activated:
            _require(
                memory_event_id in parent_by_id
                and parent_by_id[memory_event_id]["kind"]
                in {
                    "source_memory_recorded",
                    "memory_cause_recorded",
                    "practice_memory_recorded",
                    "practice_memory_revised",
                    "resident_rule_recalled",
                },
                "activated memory must be a direct memory parent",
            )
        commitments = payload.get("candidate_physical_commitments")
        _require(isinstance(commitments, Mapping), "candidate set requires private physical commitments")
        _require(set(commitments) == set(signatures), "candidate physical commitments must cover the candidate set exactly")
        for signature, commitment in commitments.items():
            _require(isinstance(commitment, Mapping), f"candidate physical commitment is invalid: {signature}")
            _require(
                isinstance(commitment.get("operation"), str) and bool(commitment["operation"]),
                f"candidate physical commitment lacks an operation: {signature}",
            )
        body_commitments = payload.get("candidate_body_effect_commitments")
        _require(isinstance(body_commitments, Mapping), "candidate set requires body-effect commitments")
        _require(set(body_commitments) == set(signatures), "candidate body effects must cover the candidate set exactly")
        for signature, effects in body_commitments.items():
            _require(
                isinstance(effects, list)
                and all(isinstance(item, Mapping) for item in effects)
                and len({sha256_json(item) for item in effects}) == len(effects),
                f"candidate body effects are invalid: {signature}",
            )
        contributions = payload.get("memory_candidate_contributions")
        _require(isinstance(contributions, Mapping), "candidate set requires memory contribution lineage")
        _require(set(contributions).issubset(set(activated)), "candidate contribution names an inactive memory")
        for memory_event_id, contributed_signatures in contributions.items():
            _require(
                isinstance(contributed_signatures, list)
                and len(contributed_signatures) == len(set(contributed_signatures))
                and set(contributed_signatures).issubset(set(signatures)),
                f"memory candidate contribution is invalid: {memory_event_id}",
            )
        prepared_parents = [parent for parent in parents if parent["kind"] == "action_prepared"]
        if prepared_parents:
            _require(len(prepared_parents) == 1, "candidate set requires one prepared-action context")
            decision_target = payload.get("decision_target")
            _require(
                decision_target == prepared_parents[0]["payload"].get("target"),
                "candidate decision target differs from the prepared action",
            )
            _require(
                all(
                    commitment.get("decision_target") == decision_target
                    for commitment in commitments.values()
                ),
                "candidate physical commitment is detached from the prepared target",
            )
        else:
            _require(payload.get("decision_target") is None, "unprepared candidate set declares a decision target")
    elif kind == "candidate_feasibility_assessed":
        _require(
            set(payload)
            == {"decision_id", "candidate_event_id", "assessments", "pack_ref"},
            "candidate-feasibility event fields are invalid",
        )
        candidate_parents = [
            parent for parent in parents if parent["kind"] == "candidates_generated"
        ]
        _require(
            len(candidate_parents) == 1,
            "candidate feasibility requires exactly one candidate-set parent",
        )
        generated = candidate_parents[0]["payload"]
        _require(
            payload["candidate_event_id"] == candidate_parents[0]["event_id"]
            and payload["decision_id"] == generated.get("decision_id"),
            "candidate feasibility differs from its candidate set",
        )
        signatures = {
            item["signature"] for item in generated.get("candidates", [])
        }
        assessments = payload["assessments"]
        _require(
            isinstance(assessments, Mapping) and set(assessments) == signatures,
            "candidate feasibility must exactly cover generated candidates",
        )
        for signature, assessment in assessments.items():
            _require(
                isinstance(assessment, Mapping)
                and assessment.get("status") in {"startable", "known_blocked"},
                f"candidate feasibility assessment is invalid: {signature}",
            )
            blockers = assessment.get("blocker_codes")
            _require(
                isinstance(blockers, list)
                and (
                    (assessment["status"] == "known_blocked" and bool(blockers))
                    or (assessment["status"] == "startable" and not blockers)
                ),
                f"candidate feasibility blocker evidence is invalid: {signature}",
            )
    elif kind == "candidates_compared":
        _require(
            set(payload)
            == {
                "decision_id",
                "candidate_event_id",
                "feasibility_event_id",
                "comparison",
                "pack_ref",
            },
            "candidate-comparison event fields are invalid",
        )
        candidate_parents = [
            parent for parent in parents if parent["kind"] == "candidates_generated"
        ]
        feasibility_parents = [
            parent
            for parent in parents
            if parent["kind"] == "candidate_feasibility_assessed"
        ]
        _require(
            len(candidate_parents) == 1 and len(feasibility_parents) == 1,
            "candidate comparison requires candidate and feasibility parents",
        )
        _require(
            payload["candidate_event_id"] == candidate_parents[0]["event_id"]
            and payload["feasibility_event_id"]
            == feasibility_parents[0]["event_id"]
            and payload["decision_id"]
            == candidate_parents[0]["payload"].get("decision_id")
            == feasibility_parents[0]["payload"].get("decision_id"),
            "candidate comparison parent identity is invalid",
        )
        comparison = payload["comparison"]
        required_comparison_fields = {
            "feasible_signatures",
            "pairwise_relations",
            "nondominated_frontier",
            "preserved_unselected",
            "unresolved_signatures",
            "tie_break_record",
            "selected_signature",
        }
        _require(
            isinstance(comparison, Mapping)
            and set(comparison) == required_comparison_fields,
            "candidate comparison result fields are invalid",
        )
        assessments = feasibility_parents[0]["payload"]["assessments"]
        startable = {
            signature
            for signature, assessment in assessments.items()
            if assessment["status"] == "startable"
        }
        _require(
            set(comparison["feasible_signatures"]) == startable
            and set(comparison["nondominated_frontier"]).issubset(startable)
            and comparison["selected_signature"]
            in comparison["nondominated_frontier"],
            "candidate comparison selected or frontier membership is invalid",
        )
    elif kind == "candidate_selected":
        candidate_parents = [parent for parent in parents if parent["kind"] == "candidates_generated"]
        _require(len(candidate_parents) == 1, "selection requires exactly one candidate-set parent")
        generated = candidate_parents[0]["payload"]
        _require(payload.get("decision_id") == generated.get("decision_id"), "selection decision ID mismatch")
        _require(payload.get("candidate") in generated.get("candidates", []), "selected candidate was not generated")
        selected_signature = payload.get("candidate", {}).get("signature")
        _require(
            payload.get("physical_commitment")
            == generated.get("candidate_physical_commitments", {}).get(selected_signature),
            "selection physical commitment was not generated for the selected candidate",
        )
        _require(
            payload.get("body_effect_commitments")
            == generated.get("candidate_body_effect_commitments", {}).get(selected_signature),
            "selection body effects were not generated for the selected candidate",
        )
        if event["schema_version"] in {
            RESIDENT_AGENCY_EVENT_SCHEMA_VERSION,
            RESIDENT_ADULT_EVENT_SCHEMA_VERSION,
            RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
            RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
            RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
            RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
            RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
            RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
        }:
            comparison_parents = [
                parent for parent in parents if parent["kind"] == "candidates_compared"
            ]
            _require(
                len(comparison_parents) == 1,
                "M4A selection requires exactly one comparison parent",
            )
            comparison = comparison_parents[0]["payload"]["comparison"]
            _require(
                payload.get("choice_source")
                in {"autonomous_comparison", "player_input"},
                "M4A selection choice source is invalid",
            )
            if payload["choice_source"] == "autonomous_comparison":
                _require(
                    selected_signature == comparison["selected_signature"],
                    "autonomous M4A selection differs from comparison",
                )
            else:
                _require(
                    selected_signature in comparison["feasible_signatures"],
                    "player M4A selection is not startable",
                )
            _require(
                isinstance(payload.get("selection_reason"), str)
                and bool(payload["selection_reason"]),
                "M4A selection requires a named reason",
            )
    # @section:action_attempt_and_settlement_events - 行动尝试、世界步仲裁与结算绑定
    elif kind == "action_attempted":
        selections = [parent for parent in parents if parent["kind"] == "candidate_selected"]
        _require(len(selections) == 1, "action attempt requires exactly one selection parent")
        selection = selections[0]
        _require(selection["owner_actor_id"] == event["actor_id"], "action may only consume its actor's selection")
        _require(payload.get("decision_id") == selection["payload"].get("decision_id"), "attempt decision ID mismatch")
        commitment = payload.get("physical_commitment")
        _require(isinstance(commitment, Mapping), "action attempt requires a public physical commitment")
        _require(commitment == selection["payload"].get("physical_commitment"), "attempt physical commitment mismatch")
        _require(
            payload.get("body_effect_commitments") == selection["payload"].get("body_effect_commitments"),
            "attempt body effects differ from the private selection commitment",
        )
        _require(payload.get("operation") == commitment.get("operation"), "attempt operation differs from its commitment")
        _require(isinstance(payload.get("feasible_at_attempt"), bool), "action attempt feasibility must be boolean")
        _require(
            isinstance(payload.get("body_effect_commitments"), list)
            and all(isinstance(item, Mapping) for item in payload["body_effect_commitments"]),
            "action attempt body effects must be an explicit list",
        )
        _require(
            payload.get("affordance_snapshot_sha256") == sha256_json(commitment),
            "attempt affordance commitment hash mismatch",
        )
        if "candidate_signature" in payload:
            _require(
                payload.get("candidate_signature")
                == selection["payload"].get("candidate", {}).get("signature"),
                "attempt candidate mismatch",
            )
        _validate_world_step_attempt_payload(payload)
    elif kind == "action_settled":
        attempts = [parent for parent in parents if parent["kind"] == "action_attempted"]
        _require(len(attempts) == 1, "action settlement requires exactly one attempt parent")
        attempt_event = attempts[0]
        attempted = attempt_event["payload"]
        for field in ("decision_id", "operation"):
            _require(payload.get(field) == attempted.get(field), f"settlement {field} mismatch")
        _require(
            payload.get("physical_commitment") == attempted.get("physical_commitment"),
            "settlement physical commitment mismatch",
        )
        _require(
            payload.get("body_effect_commitments") == attempted.get("body_effect_commitments"),
            "settlement body effect commitment mismatch",
        )
        _require(
            payload.get("candidate_signature") == attempted.get("candidate_signature"),
            "settlement candidate commitment mismatch",
        )
        _require(payload.get("status") in {"COMPLETED", "REJECTED"}, "invalid action settlement status")
        _require(isinstance(payload.get("reason"), str) and bool(payload["reason"]), "action settlement requires a reason")
        _require(
            isinstance(payload.get("body_effect_commitments"), list)
            and all(isinstance(item, Mapping) for item in payload["body_effect_commitments"]),
            "action settlement body effects must be an explicit list",
        )
        _require(
            (payload.get("status") == "COMPLETED") is (attempted.get("feasible_at_attempt") is True),
            "settlement status contradicts feasibility at attempt",
        )
        attempt_is_world_step = _has_any_fields(
            attempted,
            WORLD_STEP_ATTEMPT_EXTENSION_FIELDS,
        )
        settlement_is_world_step = _has_any_fields(
            payload,
            WORLD_STEP_SETTLEMENT_EXTENSION_FIELDS,
        )
        _require(
            attempt_is_world_step == settlement_is_world_step,
            "World Step attempt and settlement extensions must be paired",
        )
        resolver_parents = [
            parent for parent in parents if parent["kind"] == "world_step_resolved"
        ]
        if settlement_is_world_step:
            _require(
                WORLD_STEP_SETTLEMENT_EXTENSION_FIELDS.issubset(payload),
                "World Step settlement extension fields must be complete",
            )
            _require(
                _validate_world_step_attempt_payload(attempted),
                "World Step settlement requires a World Step attempt",
            )
            _require(
                len(resolver_parents) == 1 and len(parents) == 2,
                "World Step settlement requires exactly one attempt and one resolver parent",
            )
            resolver = resolver_parents[0]
            resolver_payload = resolver["payload"]
            _require(
                payload.get("resolver_event_id") == resolver["event_id"],
                "World Step settlement resolver_event_id mismatch",
            )
            context_commitment = _require_canonical_sha256(
                payload.get("world_step_context_commitment_sha256"),
                "world_step_context_commitment_sha256",
            )
            _require(
                context_commitment
                == attempted["world_step_context_commitment_sha256"]
                == resolver_payload.get("context_commitment_sha256"),
                "World Step settlement context commitment mismatch",
            )
            _require(
                isinstance(payload.get("physically_feasible_at_attempt"), bool)
                and isinstance(payload.get("conflict_admitted"), bool),
                "World Step settlement feasibility fields must be boolean",
            )
            _require(
                payload["physically_feasible_at_attempt"]
                == attempted["physically_feasible_at_attempt"]
                and payload["conflict_admitted"]
                == attempted["conflict_admitted"],
                "World Step settlement outcome differs from its attempt",
            )
            _require(
                attempt_event["event_id"]
                in resolver_payload.get("attempt_event_ids", []),
                "World Step resolver does not cover the settlement attempt",
            )
            matching_results = [
                result
                for result in resolver_payload.get("results", [])
                if isinstance(result, Mapping)
                and result.get("attempt_event_id") == attempt_event["event_id"]
            ]
            _require(
                len(matching_results) == 1,
                "World Step resolver must contain exactly one result for the settlement attempt",
            )
            resolver_result = matching_results[0]
            _require(
                resolver_result.get("actor_id") == event["actor_id"]
                and resolver_result.get("decision_id") == attempted.get("decision_id")
                and resolver_result.get("physically_feasible_at_attempt")
                == payload["physically_feasible_at_attempt"]
                and resolver_result.get("conflict_admitted")
                == payload["conflict_admitted"],
                "World Step settlement differs from its resolver result",
            )
        else:
            _require(
                not resolver_parents,
                "legacy action settlement cannot cite a World Step resolver",
            )
    # @section:world_mutation_and_signal_arrival_events - 世界变更事实与信号到达校验
    elif kind == "move_paused":
        _require(
            set(payload) == MOVE_PAUSED_PAYLOAD_FIELDS,
            "move_paused payload fields must be exact",
        )
        _require(
            payload.get("movement_schema_version")
            == WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
            "World Step movement schema is invalid",
        )
        settlements = [
            parent for parent in parents if parent["kind"] == "action_settled"
        ]
        _require(
            len(parents) == 1 and len(settlements) == 1,
            "move_paused requires exactly one direct action settlement parent",
        )
        settlement = settlements[0]
        settled = settlement["payload"]
        _require(
            WORLD_STEP_SETTLEMENT_EXTENSION_FIELDS.issubset(settled),
            "move_paused requires a World Step settlement",
        )
        _require(
            settled.get("status") in {"COMPLETED", "REJECTED"},
            "move_paused requires a settled occupied action",
        )
        _require(
            event["actor_id"]
            == payload.get("actor_id")
            == settlement["actor_id"],
            "move_paused actor differs from its occupied action settlement",
        )
        _require(
            event["tick"] == settlement["tick"],
            "move_paused must share its occupied action settlement tick",
        )
        pending = _validate_pending_move_payload(
            payload.get("pending_move"),
            "move_paused.pending_move",
            event_tick=event["tick"],
        )
        _require(
            payload.get("occupied_by_operation") == settled.get("operation"),
            "move_paused occupied operation differs from its settlement",
        )
        _require(
            payload.get("occupied_action_status") == settled.get("status"),
            "move_paused occupied status differs from its settlement",
        )
        _require_identifier(payload.get("reason"), "move_paused.reason")
        _require_identifier(
            payload.get("occupied_by_operation"),
            "move_paused.occupied_by_operation",
        )
        _require(
            event.get("location_id") == pending.get("from_scene_id"),
            "move_paused event location must remain its pending origin",
        )
        _require(
            settlement.get("location_id") == pending.get("from_scene_id"),
            "move_paused settlement location must remain its pending origin",
        )
    elif kind == "resident_body_support_applied":
        settlements = [
            parent for parent in parents if parent["kind"] == "action_settled"
        ]
        _require(
            len(parents) == 1 and len(settlements) == 1,
            "resident body support requires exactly one action settlement",
        )
        _require(
            settlements[0]["payload"].get("status") == "COMPLETED",
            "rejected rest cannot produce body support",
        )
        _validate_action_fact_commitment(event, settlements[0])
    elif kind in WORLD_MUTATION_KINDS:
        settlements = [
            parent
            for parent in parents
            if parent["kind"] in {"action_settled", "lifecycle_settled", "environment_settled"}
        ]
        _require(len(settlements) == 1, "world mutation requires exactly one direct settlement parent")
        _require(
            all(parent["payload"].get("status") == "COMPLETED" for parent in settlements),
            "rejected work cannot mutate world",
        )
        if settlements[0]["kind"] == "action_settled":
            if kind == "body_state_changed":
                _require(
                    event["actor_id"] == settlements[0]["actor_id"],
                    "body side effect actor differs from its action settlement",
                )
                _require(
                    payload in settlements[0]["payload"].get("body_effect_commitments", []),
                    "body side effect was not committed by the action settlement",
                )
            else:
                _validate_action_fact_commitment(event, settlements[0])
        elif settlements[0]["kind"] == "environment_settled":
            commitment = settlements[0]["payload"].get("physical_commitment", {})
            _require(kind == "resource_transferred", "environment settlement may only produce its committed transfer")
            _require(event["actor_id"] == settlements[0]["actor_id"], "environment fact actor mismatch")
            for field in ("resource", "source_account_id", "destination_account_id", "amount"):
                _require(payload.get(field) == commitment.get(field), f"environment fact {field} mismatch")
            _require(
                payload.get("operation_domain") == settlements[0]["payload"].get("operation_domain"),
                "environment fact operation domain mismatch",
            )
        else:
            settled = settlements[0]["payload"]
            _require(event["actor_id"] == settlements[0]["actor_id"], "lifecycle fact actor mismatch")
            if kind == "move_cancelled":
                _require(
                    set(payload) == MOVE_CANCELLED_PAYLOAD_FIELDS,
                    "move_cancelled payload fields must be exact",
                )
                _require(
                    payload.get("movement_schema_version")
                    == WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
                    "World Step movement schema is invalid",
                )
                _require(
                    payload.get("actor_id") == settled.get("subject_actor_id"),
                    "lifecycle movement cancellation subject mismatch",
                )
                pending = _validate_pending_move_payload(
                    payload.get("before_pending_move"),
                    "move_cancelled.before_pending_move",
                    event_tick=event["tick"],
                )
                _require_identifier(
                    payload.get("reason"),
                    "move_cancelled.reason",
                )
                _require(
                    payload.get("operation_domain") == "body_movement",
                    "movement cancellation operation domain is invalid",
                )
                _require(
                    event["tick"] == settlements[0]["tick"],
                    "lifecycle movement cancellation must share its settlement tick",
                )
                _require(
                    event.get("location_id") == pending.get("from_scene_id"),
                    "movement cancellation event location must remain its origin",
                )
                _require(
                    settlements[0].get("location_id")
                    == pending.get("from_scene_id"),
                    "lifecycle cancellation settlement location must be its origin",
                )
            if kind == settled.get("primary_fact_kind"):
                _require(payload == settled.get("primary_fact_payload"), "lifecycle primary fact payload mismatch")
            elif kind == "resource_transferred":
                matching = [
                    item
                    for item in settled.get("additional_effect_commitments", [])
                    if isinstance(item, Mapping)
                    and item.get("kind") == kind
                    and all(
                        payload.get(field) == item.get(field)
                        for field in (
                            "resource",
                            "source_account_id",
                            "destination_account_id",
                            "amount",
                            "operation_domain",
                        )
                    )
                ]
                _require(bool(matching), "lifecycle transfer lacks a matching settled commitment")
            else:
                _require(False, "lifecycle settlement produced an uncommitted world mutation")
    elif kind == "signal_arrived":
        emitted = [parent for parent in parents if parent["kind"] == "signal_emitted"]
        _require(len(emitted) == 1, "signal arrival requires exactly one emission parent")
        source = emitted[0]
        source_payload = source["payload"]
        _require(event["actor_id"] == "system:channel", "signal arrival must be produced by the physical channel")
        required = {
            "signal_id",
            "recipient_actor_id",
            "operation_domain",
            "physical_form",
            "semantic_payload_sha256",
            "trace_tokens",
            "source_identity_visible",
            "perceived_source_actor_id",
            "emitted_tick",
            "expires_tick",
            "location_id",
            "space_id",
        }
        _require(set(payload) == required, "signal arrival fields are invalid")
        for field in (
            "signal_id",
            "operation_domain",
            "physical_form",
            "semantic_payload_sha256",
            "trace_tokens",
            "emitted_tick",
            "expires_tick",
            "location_id",
            "space_id",
        ):
            _require(payload.get(field) == source_payload.get(field), f"signal arrival {field} mismatch")
        recipient = payload.get("recipient_actor_id")
        _require(isinstance(recipient, str) and bool(recipient), "signal arrival requires a recipient")
        _require(
            source_payload.get("recipient_actor_id") in {None, recipient},
            "signal arrived for an actor outside its physical addressee",
        )
        identity_visible = payload.get("source_identity_visible")
        _require(isinstance(identity_visible, bool), "signal source visibility must be boolean")
        _require(
            identity_visible == source_payload.get("source_identity_visible"),
            "signal arrival source visibility differs from the emitted physical channel",
        )
        _require(
            payload.get("perceived_source_actor_id")
            == (source_payload.get("sender_actor_id") if identity_visible else None),
            "signal perceived source contradicts its visibility",
        )
        _require(
            source["tick"] < event["tick"] <= source_payload.get("expires_tick", -1),
            "signal arrival is outside its physical lifetime",
        )
        _require(event["location_id"] == source_payload.get("location_id"), "signal arrival event location mismatch")
    # @section:practice_memory_events - 实践记忆记录、修订与遗忘
    elif kind == "practice_memory_recorded":
        interpretations = [parent for parent in parents if parent["kind"] == "interpretation_formed"]
        _require(len(interpretations) == 1, "practice memory requires exactly one interpretation parent")
        interpretation = interpretations[0]
        _require(
            payload.get("interpretation_event_id") == interpretation["event_id"],
            "practice memory must identify its interpretation parent",
        )
        _require(isinstance(payload.get("fragment"), Mapping), "practice memory requires a private fragment")
        _require(
            payload.get("fragment") == interpretation["payload"].get("practice_interpretation"),
            "practice memory fragment must equal the actor's interpretation",
        )
        fragment = payload["fragment"]
        _require(
            len(parents) == 1
            and len(interpretation["parent_event_ids"]) == 2
            and fragment.get("interpretation_revision_u64") == 1
            and fragment.get("revision_assessment")
            == {
                "classification": "no-new-response",
                "content_changes_copy": False,
                "response_event_id": None,
            },
            "initial practice memory cannot be emitted from a prior or response revision",
        )
    elif kind == "practice_memory_revised":
        prior_id = payload.get("revises_event_id")
        _require(
            prior_id in parent_by_id
            and parent_by_id[prior_id]["kind"] in {"practice_memory_recorded", "practice_memory_revised"},
            "practice revision must cite its direct prior-memory parent",
        )
        interpretations = [parent for parent in parents if parent["kind"] == "interpretation_formed"]
        _require(len(interpretations) == 1, "practice revision requires exactly one new interpretation parent")
        interpretation = interpretations[0]
        _require(
            payload.get("interpretation_event_id") == interpretation["event_id"]
            and prior_id in interpretation["parent_event_ids"]
            and len(interpretation["parent_event_ids"]) == 3,
            "practice revision interpretation must directly continue its cited prior memory",
        )
        _require(isinstance(payload.get("fragment"), Mapping), "practice revision requires a private fragment")
        _require(
            payload.get("fragment") == interpretation["payload"].get("practice_interpretation"),
            "practice revision fragment must equal the new interpretation",
        )
        prior_fragment = parent_by_id[prior_id]["payload"].get("fragment", {})
        _require(
            payload["fragment"].get("fragment_id") == prior_fragment.get("fragment_id")
            and payload["fragment"].get("source_ref") == prior_fragment.get("source_ref"),
            "practice revision must retain fragment and source identity",
        )
        response_id = payload.get("revision_response_event_id")
        response_parent = parent_by_id.get(response_id)
        _require(
            isinstance(response_id, str)
            and response_parent is not None
            and response_parent["scope"] == "world"
            and response_parent["kind"] == "signal_emitted"
            and len(parents) == 3,
            "practice revision requires exactly one direct visible signal response",
        )
        _require(
            response_parent["actor_id"]
            not in {event["actor_id"], "system:world", "system:clock"}
            and response_parent["payload"].get("recipient_actor_id")
            == event["actor_id"]
            and response_parent["sequence"] > parent_by_id[prior_id]["sequence"]
            and response_parent["tick"] + 1 == event["tick"],
            "practice revision response must be a fresh other-actor signal to the learner",
        )
        response_tokens = response_parent["payload"]
        responded_to_ids = _trace_token_values(
            response_tokens, "response-to|"
        )
        expected_forms = sorted(
            set(_trace_token_values(response_tokens, "expected-form|"))
        )
        observed_forms = sorted(
            set(_trace_token_values(response_tokens, "observed-form|"))
        )
        fragment = payload["fragment"]
        source_operation = fragment.get("operation_template")
        prior_operation = prior_fragment.get("operation_template")
        source_form = (
            source_operation.get("physical_form")
            if isinstance(source_operation, Mapping)
            else None
        )
        prior_form = (
            prior_operation.get("physical_form")
            if isinstance(prior_operation, Mapping)
            else None
        )
        revision_basis = payload.get("revision_basis")
        interpretation_assessment = interpretation["payload"].get(
            "response_assessment"
        )
        _require(
            isinstance(revision_basis, Mapping)
            and revision_basis == interpretation_assessment
            == fragment.get("revision_assessment")
            and payload.get("revision_reason") == "visible-copy-correction"
            == revision_basis.get("classification")
            and revision_basis.get("content_changes_copy") is True
            and revision_basis.get("response_event_id") == response_id,
            "practice revision basis must equal its corrective interpretation",
        )
        _require(
            len(responded_to_ids) == 1
            and revision_basis.get("responded_to_event_id")
            == responded_to_ids[0]
            and expected_forms == [source_form]
            and observed_forms == [prior_form]
            and source_form != prior_form,
            "practice revision response tokens must explain an actual copy change",
        )
        _require(
            isinstance(source_operation, Mapping)
            and isinstance(prior_operation, Mapping)
            and source_operation != prior_operation
            and revision_basis.get("source_operation_sha256")
            == sha256_json(source_operation)
            and revision_basis.get("prior_operation_sha256")
            == sha256_json(prior_operation)
            and revision_basis.get("response_projection_sha256")
            == sha256_json(
                _observable_practice_response_payload(response_parent)
            )
            and revision_basis.get("expected_forms") == expected_forms
            and revision_basis.get("observed_forms") == observed_forms,
            "practice revision response content and fragment hashes do not agree",
        )
    elif kind == "practice_memory_forgotten":
        prior_id = payload.get("forgets_event_id")
        _require(
            prior_id in parent_by_id
            and parent_by_id[prior_id]["kind"] in {"practice_memory_recorded", "practice_memory_revised"},
            "practice forgetting must cite its direct retained-memory parent",
        )
        _require(any(parent["kind"] == "time_advanced" for parent in parents), "practice forgetting requires elapsed world time")
        prior_fragment = parent_by_id[prior_id]["payload"].get("fragment", {})
        _require(
            payload.get("fragment_id") == prior_fragment.get("fragment_id"),
            "practice forgetting must name the retained fragment",
        )
    # @section:claims_expectations_and_preparation_events - 主张、预期、准备与立场事件
    elif kind == "claim_version_recorded":
        _require(isinstance(payload.get("target"), Mapping), "claim version requires a target")
        _require(isinstance(payload.get("claim"), Mapping), "claim version requires actor-private content")
        observation_id = payload.get("observation_event_id")
        _require(
            observation_id in parent_by_id and parent_by_id[observation_id]["kind"] == "observation_recorded",
            "claim version must cite its direct observation parent",
        )
        interpretations = [parent for parent in parents if parent["kind"] == "interpretation_formed"]
        _require(
            len(interpretations) == 1
            and interpretations[0]["payload"].get("interpreted_target") == payload.get("target"),
            "claim target must equal the interpreted observed target",
        )
        revises = payload.get("revises_event_id")
        if revises is not None:
            _require(
                revises in parent_by_id and parent_by_id[revises]["kind"] == "claim_version_recorded",
                "claim revision must cite its direct prior version",
            )
    elif kind == "response_expectation_recorded":
        _require(isinstance(payload.get("target"), Mapping), "response expectation requires a target")
        _require(isinstance(payload.get("expected_response"), Mapping), "response expectation requires private content")
        observation_id = payload.get("observation_event_id")
        _require(
            observation_id in parent_by_id and parent_by_id[observation_id]["kind"] == "observation_recorded",
            "response expectation must cite its direct observation parent",
        )
        evidence_ids = payload.get("evidence_event_ids")
        _require(
            isinstance(evidence_ids, list)
            and bool(evidence_ids)
            and evidence_ids == parent_by_id[observation_id]["payload"].get("observed_event_ids"),
            "response expectation evidence must equal its observation evidence",
        )
        observation = parent_by_id[observation_id]
        _require(
            observation["payload"].get("projection", {}).get("target") == payload.get("target"),
            "response expectation target must equal the observed target",
        )
        interpretations = [parent for parent in parents if parent["kind"] == "interpretation_formed"]
        _require(
            len(interpretations) == 1
            and interpretations[0]["payload"].get("interpreted_response")
            == payload.get("expected_response"),
            "response expectation must equal the actor's direct interpretation",
        )
        revises = payload.get("revises_event_id")
        if revises is not None:
            _require(
                revises in parent_by_id and parent_by_id[revises]["kind"] == "response_expectation_recorded",
                "response expectation revision must cite its direct prior version",
            )
    elif kind == "action_prepared":
        _require(payload.get("actor_id") == event["actor_id"], "prepared action actor mismatch")
        _require(isinstance(payload.get("target"), Mapping), "prepared action requires a target")
        _require(isinstance(payload.get("operation"), Mapping), "prepared action requires an operation")
        observations = [parent for parent in parents if parent["kind"] == "observation_recorded"]
        _require(len(observations) == 1, "prepared action requires exactly one direct observation parent")
        _require(
            payload.get("knowledge_event_ids") == observations[0]["payload"].get("observed_event_ids"),
            "prepared action knowledge must equal its current observation",
        )
        interpretations = [parent for parent in parents if parent["kind"] == "interpretation_formed"]
        _require(len(interpretations) == 1, "prepared action requires exactly one interpretation parent")
        interpretation = interpretations[0]
        _require(
            interpretation["payload"].get("observation_event_id")
            == observations[0]["event_id"],
            "prepared action observation and interpretation must be one causal chain",
        )
        interpreted_cue = interpretations[0]["payload"].get("interpreted_cue")
        projection_cue = observations[0]["payload"].get("projection", {}).get("cue")
        _require(
            isinstance(interpreted_cue, Mapping)
            and interpreted_cue == projection_cue
            and payload.get("target")
            == {"kind": interpreted_cue.get("kind"), "id": interpreted_cue.get("target_id")},
            "prepared action target must equal the directly observed and interpreted cue",
        )
        for payload_field, parent_kind in (
            ("expectation_event_id", "response_expectation_recorded"),
            ("stance_event_id", "stance_recorded"),
        ):
            referenced_id = payload.get(payload_field)
            matching = [parent for parent in parents if parent["kind"] == parent_kind]
            if referenced_id is None:
                _require(not matching, f"prepared action has an undeclared {parent_kind} parent")
            else:
                _require(
                    referenced_id in parent_by_id
                    and parent_by_id[referenced_id]["kind"] == parent_kind
                    and len(matching) == 1,
                    f"prepared action {payload_field} must be its direct parent",
                )
        profile_event_id = payload.get("profile_event_id")
        profile_parent = parent_by_id.get(profile_event_id)
        profile_parents = [
            parent for parent in parents if parent["kind"] == "actor_profile_seeded"
        ]
        _require(
            isinstance(profile_event_id, str)
            and profile_parent is not None
            and profile_parent["kind"] == "actor_profile_seeded"
            and len(profile_parents) == 1
            and profile_parent["actor_id"] == event["actor_id"]
            and profile_parent["owner_actor_id"] == event["owner_actor_id"]
            and interpretation["payload"].get("profile_event_id")
            == profile_event_id,
            "prepared action profile_event_id must be the chain's same-owner direct actor profile parent",
        )
        decision_basis = payload.get("decision_basis")
        _require(
            isinstance(decision_basis, Mapping)
            and payload.get("decision_basis_sha256")
            == sha256_json(decision_basis)
            and decision_basis.get("profile_factors")
            == profile_parent["payload"].get("profile")
            and decision_basis.get("prepared_mode")
            == payload["operation"].get("prepared_mode")
            and decision_basis.get("social_reading")
            == interpretation["payload"].get("social_reading")
            and decision_basis.get("expectation_event_id")
            == payload.get("expectation_event_id")
            and decision_basis.get("stance_event_id")
            == payload.get("stance_event_id"),
            "prepared action decision basis must be reproducible from its direct private parents",
        )
        memory_id = decision_basis.get("memory_event_id")
        memory_parents = [
            parent
            for parent in parents
            if parent["kind"]
            in {"practice_memory_recorded", "practice_memory_revised"}
        ]
        if memory_id is None:
            _require(
                not memory_parents
                and payload["operation"].get("prepared_mode")
                not in {"follow", "modify"},
                "prepared action cannot follow an undeclared practice memory",
            )
        else:
            _require(
                memory_id in parent_by_id
                and parent_by_id[memory_id]["kind"]
                in {"practice_memory_recorded", "practice_memory_revised"}
                and len(memory_parents) == 1,
                "prepared action memory basis must be its one direct retained-memory parent",
            )
    elif kind == "stance_recorded":
        _require(isinstance(payload.get("target"), Mapping), "stance requires a target")
        _require(payload.get("stance") in {"support", "oppose", "uncertain", "instrumental"}, "invalid stance")
        source_memory_id = payload.get("source_memory_event_id")
        _require(
            source_memory_id in parent_by_id
            and parent_by_id[source_memory_id]["kind"] in {"practice_memory_recorded", "practice_memory_revised"},
            "stance source memory must be a direct retained-memory parent",
        )
        _require(
            parent_by_id[source_memory_id]["payload"].get("fragment", {}).get("cue") == payload.get("target"),
            "stance target must equal its source memory cue",
        )
        revises = payload.get("revises_event_id")
        if revises is not None:
            _require(
                revises in parent_by_id and parent_by_id[revises]["kind"] == "stance_recorded",
                "stance revision must cite its direct prior version",
            )

    # @section:lifecycle_and_environment_events - 生命周期与环境尝试及结算
    if kind == "lifecycle_attempted":
        detected = [parent for parent in parents if parent["kind"] == "lifecycle_condition_detected"]
        _require(len(detected) == 1, "lifecycle attempt requires exactly one detected condition")
        _require(payload.get("condition_event_id") == detected[0]["event_id"], "lifecycle attempt condition ID mismatch")
        _require(payload.get("subject_actor_id") == detected[0]["payload"].get("subject_actor_id"), "lifecycle attempt subject mismatch")
        _require(payload.get("condition") == detected[0]["payload"].get("condition"), "lifecycle attempt condition mismatch")
        _require(isinstance(payload.get("primary_fact_kind"), str), "lifecycle attempt needs a primary fact kind")
        _require(isinstance(payload.get("primary_fact_payload"), Mapping), "lifecycle attempt needs a primary fact payload")
        additional_effects = payload.get("additional_effect_commitments")
        _require(
            isinstance(additional_effects, list)
            and all(isinstance(item, Mapping) for item in additional_effects)
            and len({sha256_json(item) for item in additional_effects}) == len(additional_effects),
            "lifecycle attempt additional effects must be a unique object list",
        )
    elif kind == "environment_attempted":
        detected = [parent for parent in parents if parent["kind"] == "environment_condition_detected"]
        _require(len(detected) == 1, "environment attempt requires exactly one detected condition")
        _require(payload.get("condition_event_id") == detected[0]["event_id"], "environment attempt condition ID mismatch")
        _require(isinstance(payload.get("amount"), int) and payload["amount"] > 0, "environment attempt amount is invalid")
        detected_payload = detected[0]["payload"]
        _require(payload.get("resource") == detected_payload.get("resource"), "environment attempt resource mismatch")
        expected_source = detected_payload.get("source_account_id", detected_payload.get("account_id"))
        _require(payload.get("source_account_id") == expected_source, "environment attempt source mismatch")
        expected_destination = detected_payload.get("destination_account_id", "sink:loss")
        _require(payload.get("destination_account_id") == expected_destination, "environment attempt destination mismatch")
        for field in ("source_context", "destination_context", "physical_path"):
            _require(
                payload.get(field) == detected_payload.get(field),
                f"environment attempt {field} mismatch",
            )
    elif kind == "lifecycle_settled":
        attempts = [parent for parent in parents if parent["kind"] == "lifecycle_attempted"]
        _require(len(attempts) == 1, "lifecycle settlement requires exactly one attempt")
        attempted = attempts[0]["payload"]
        for field in (
            "subject_actor_id",
            "condition",
            "primary_fact_kind",
            "primary_fact_payload",
            "additional_effect_commitments",
        ):
            _require(payload.get(field) == attempted.get(field), f"lifecycle settlement {field} mismatch")
        _require(payload.get("status") in {"COMPLETED", "REJECTED"}, "invalid lifecycle settlement status")
        _require(isinstance(payload.get("reason"), str) and bool(payload["reason"]), "lifecycle settlement requires a reason")
    elif kind == "environment_settled":
        attempts = [parent for parent in parents if parent["kind"] == "environment_attempted"]
        _require(len(attempts) == 1, "environment settlement requires exactly one attempt")
        attempted = attempts[0]["payload"]
        expected_commitment = {
            field: attempted.get(field)
            for field in (
                "resource",
                "source_account_id",
                "destination_account_id",
                "amount",
                "source_context",
                "destination_context",
                "physical_path",
            )
        }
        _require(payload.get("physical_commitment") == expected_commitment, "environment settlement commitment mismatch")
        _require(payload.get("status") in {"COMPLETED", "REJECTED"}, "invalid environment settlement status")
        _require(isinstance(payload.get("reason"), str) and bool(payload["reason"]), "environment settlement requires a reason")
    RESIDENT_CARE_FACT_SCHEMA_VERSION,
