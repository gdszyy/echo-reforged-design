"""Independent read-only evidence collector for the parent-v13 acceptance run.

This module measures the current calibration or an explicitly authorized
holdout.  It does not tune packs, mutate the world outside ordinary World
Steps, or write UI/runtime state.  The Owner-confirmed Phase 5 thresholds are
available only through an explicit evaluation flag so short diagnostic runs
remain measurement-only.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from .canonical import sha256_bytes, sha256_json
from .engine import EcosystemEngine
from .errors import ContractViolation
from .game_read_v2 import (
    GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION,
    GAME_READ_V2_REQUEST_SCHEMA_VERSION,
    project_game_read_v2_batch,
    project_game_read_v2_evidence_detail,
    source_for,
    validate_game_read_v2_execution_seed_binding,
    validate_game_read_v2_snapshot,
)
from .journal import EventJournal
from .resident_body import CALIBRATION_MODE, HOLDOUT_MODE
from .resident_joint_fixture import PACK_KINDS, create_resident_parent_joint_fixture
from .resident_parent import (
    adapt_m7a_event_for_coordination,
    resolve_resident_parent_effective_agency_pack,
    validate_m7a_coordination_adapter_record,
)
from .resident_relation import PACK_KIND_CARE_ACTION_COST
from .state import StateReducer


RESIDENT_PARENT_ACCEPTANCE_AUDIT_SCHEMA_VERSION = (
    "mcsk-resident-parent-acceptance-audit-v5"
)
MEASUREMENT_STATUS = "MEASUREMENT_ONLY_OWNER_THRESHOLDS_NOT_APPLIED"
ACCEPTANCE_PASS_STATUS = "OWNER_PREREGISTRATION_PASS"
ACCEPTANCE_FAIL_STATUS = "OWNER_PREREGISTRATION_FAIL"
SNAPSHOT_RESUME_STEP = 12
OWNER_ACCEPTANCE_STEP = 100
OWNER_EXPECTED_ACTOR_COUNT = 8
FROZEN_LETHAL_HORIZON_TICKS = 3
DEFERRED_BASIC_CARE_POLICY_VERSION = (
    "mcsk-resource-use-rest-then-own-basic-care-v1"
)
MAX_JSON_SAFE_INTEGER = (1 << 53) - 1

_SOCIAL_OPERATIONS = frozenset(
    {
        "attack_actor",
        "avoid_actor",
        "emit_signal",
        "provide_basic_care",
        "seize_resource",
        "transfer_resource",
    }
)

_ACTOR_STEP_KINDS = (
    "decision_boundary_opened",
    "observation_recorded",
    "need_signals_derived",
    "goal_transitioned",
    "candidates_generated",
    "candidate_feasibility_assessed",
    "candidates_compared",
    "candidate_selected",
    "action_attempted",
    "action_settled",
)

_COORDINATION_KIND_COUNTS = {
    "resident_coordination_proposal_recorded": 2,
    "resident_coordination_received": 8,
    "resident_coordination_interpreted": 8,
    "resident_coordination_response_claimed": 8,
    "resident_coordination_response_recorded": 8,
    "resident_coordination_participation_recorded": 8,
    "resident_coordination_outcome_recorded": 2,
}

_PUBLIC_EXPLANATION_SCHEMA_VERSION = "mcsk-resident-explanation-public-v1"
_SELF_EXPLANATION_SCHEMA_VERSION = "mcsk-resident-explanation-self-v1"
_AUDIT_EXPLANATION_SCHEMA_VERSION = "mcsk-resident-explanation-audit-v1"
_SELF_EVIDENCE_SCHEMA_VERSION = "mcsk-evidence-self-v1"
_AUDIT_EVIDENCE_SCHEMA_VERSION = "mcsk-evidence-audit-v1"


class _CollectedAuditReport(dict[str, Any]):
    """In-process marker for an unmodified report emitted by this collector.

    The marker is deliberately not serialized.  Owner thresholds are applied
    in the same collection call, so a JSON document edited after collection
    can never be promoted back into authoritative acceptance evidence.
    """

    collector_report_sha256: str


# @section:acceptance-exact-chain-helpers - Actor-step uniqueness, lineage, and age boundaries
def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _matching_events(
    events: Sequence[Mapping[str, Any]],
    *,
    kind: str,
    actor_id: str | None = None,
    tick: int | None = None,
) -> list[Mapping[str, Any]]:
    return [
        event
        for event in events
        if event.get("kind") == kind
        and (actor_id is None or event.get("actor_id") == actor_id)
        and (tick is None or event.get("tick") == tick)
    ]


def _exact_one_event(
    events: Sequence[Mapping[str, Any]],
    *,
    kind: str,
    actor_id: str | None = None,
    tick: int | None = None,
) -> Mapping[str, Any]:
    matches = _matching_events(
        events, kind=kind, actor_id=actor_id, tick=tick
    )
    label = f"{kind}:{actor_id or '*'}:{tick if tick is not None else '*'}"
    _require(
        len(matches) == 1,
        f"acceptance audit requires exact-one event for {label}; observed {len(matches)}",
    )
    return matches[0]


def _ordered_unique(values: Sequence[str]) -> list[str]:
    result: list[str] = []
    for value in values:
        if value not in result:
            result.append(value)
    return result


def _named_event_ids(value: Any) -> set[str]:
    """Collect only explicitly named ``*_event_id(s)`` references."""

    result: set[str] = set()
    if isinstance(value, Mapping):
        for key, item in value.items():
            if key.endswith("_event_id") and isinstance(item, str):
                result.add(item)
            elif key.endswith("_event_ids") and isinstance(item, list):
                result.update(
                    event_id for event_id in item if isinstance(event_id, str)
                )
            result.update(_named_event_ids(item))
    elif isinstance(value, list):
        for item in value:
            result.update(_named_event_ids(item))
    return result


def _canonical_social_domain(
    operation: str, commitment: Mapping[str, Any]
) -> str | None:
    """Map social actions into a frozen, non-aliasable interaction domain."""

    domain = commitment.get("operation_domain")
    if operation in {"attack_actor", "seize_resource"}:
        return "threat-contact"
    if operation == "avoid_actor":
        return "contact-avoidance"
    if operation == "provide_basic_care" or domain == "relation_basic_care":
        return "care"
    if operation == "emit_signal":
        return "care" if domain == "relation_care_request" else "directed-signal"
    if operation == "transfer_resource":
        return "care" if domain == "relation_care_supply_cooperation" else "resource-cooperation"
    return None


def _adult_boundary_exact(state: Mapping[str, Any]) -> bool:
    actors = state.get("actors", {})
    adult_actors = state.get("resident_adult", {}).get("actors", {})
    if set(adult_actors) != set(actors):
        return False
    for actor_id, actor in actors.items():
        adult = adult_actors[actor_id]
        capable = actor.get("stage") == "capable"
        if (
            adult.get("actor_id") != actor_id
            or adult.get("life_stage") != actor.get("stage")
            or adult.get("adult_seed_eligible") is not capable
        ):
            return False
        if not capable:
            if not (
                adult.get("personality_priors") is None
                and adult.get("rules") == []
                and adult.get("personality_event_id") is None
                and adult.get("rule_event_id") is None
                and adult.get("personality_pack_ref") is None
                and adult.get("rule_pack_ref") is None
                and adult.get("last_assessment_event_id") is None
            ):
                return False
        elif not (
            isinstance(adult.get("personality_priors"), Mapping)
            and bool(adult["personality_priors"])
            and isinstance(adult.get("rules"), list)
            and bool(adult["rules"])
            and isinstance(adult.get("personality_event_id"), str)
            and isinstance(adult.get("rule_event_id"), str)
            and isinstance(adult.get("personality_pack_ref"), Mapping)
            and isinstance(adult.get("rule_pack_ref"), Mapping)
            and isinstance(adult.get("last_assessment_event_id"), str)
        ):
            return False
    return True


def _pending_care_need_parent_ids(
    *,
    actor_id: str,
    tick: int,
    need_sequence: int,
    before_state: Mapping[str, Any],
    all_events_by_id: Mapping[str, Mapping[str, Any]],
) -> list[str]:
    """Reconstruct the exact unresolved request evidence consulted by Need.

    A pressure-free Need result legitimately has no signal payload from which
    to recover these inputs.  The collector therefore recomputes the ordinary
    parent-v13 pending-request query from the pre-step signal/relation/body
    state and the authoritative journal prefix instead of trusting extra event
    parents supplied by the runtime.
    """

    relation = before_state["resident_relation"]
    relation_mode = (
        relation["mode"]
        if "mode" in relation
        else relation["execution"]["mode"]
    )
    if relation_mode != CALIBRATION_MODE:
        return []
    body_actor = before_state["resident_body"]["actors"][actor_id]
    injury_u64 = (
        body_actor["injury_u64"]
        if "injury_u64" in body_actor
        else body_actor["channels"]["injury_u64"]
    )
    if injury_u64 <= 0:
        return []

    candidate_signals: list[tuple[str, Mapping[str, Any]]] = []
    for signal in before_state.get("signals", {}).values():
        target_actor_id = signal.get("recipient_actor_id")
        if (
            signal.get("sender_actor_id") == actor_id
            and signal.get("operation_domain") == "relation_care_request"
            and isinstance(target_actor_id, str)
            and signal.get("trace_tokens")
            == ["directed-care-request", target_actor_id]
            and tick <= signal.get("expires_tick", -1)
        ):
            candidate_signals.append((target_actor_id, signal))
    if not candidate_signals:
        return []

    prior_events = [
        event
        for event in all_events_by_id.values()
        if isinstance(event.get("sequence"), int)
        and event["sequence"] < need_sequence
    ]
    latest_injury_episode_sequence = max(
        (
            event["sequence"]
            for event in prior_events
            if event.get("kind") == "resident_body_state_changed"
            and event.get("payload", {}).get("actor_id") == actor_id
            and event.get("payload", {})
            .get("before_channels", {})
            .get("injury_u64")
            == 0
            and event.get("payload", {})
            .get("after_channels", {})
            .get("injury_u64", 0)
            > 0
        ),
        default=0,
    )
    care_results = [
        event
        for event in prior_events
        if event.get("kind") == "resident_care_settled"
    ]
    pending: dict[str, Mapping[str, Any]] = {}
    for target_actor_id, signal in candidate_signals:
        source_event_id = signal.get("source_event_id")
        source_event = all_events_by_id.get(source_event_id)
        _require(
            source_event is not None
            and source_event.get("event_id") == source_event_id
            and source_event.get("sequence", need_sequence) < need_sequence,
            f"decision:{actor_id}:{tick} pending care signal source is invalid",
        )
        if source_event["sequence"] < latest_injury_episode_sequence:
            continue
        matching_result = any(
            event["sequence"] > source_event["sequence"]
            and event.get("payload", {}).get("provider_actor_id")
            == target_actor_id
            and event.get("payload", {}).get("target_actor_id") == actor_id
            for event in care_results
        )
        if matching_result:
            continue
        prior = pending.get(target_actor_id)
        if prior is None or source_event["sequence"] > prior["sequence"]:
            pending[target_actor_id] = source_event

    actor = before_state["actors"][actor_id]
    care_values = (
        relation["care_values"]
        if "care_values" in relation
        else {
            key: relation["selected_packs"][PACK_KIND_CARE_ACTION_COST][
                "values"
            ][key]
            for key in ("require_same_location", "basic_care_supply_u64")
        }
    )
    care_willingness_i64 = (
        dict(relation["care_willingness_i64"][actor_id])
        if "care_willingness_i64" in relation
        else {
            target_actor_id: edge.get("components", {})
            .get("trust_by_domain:care_willingness", {})
            .get("estimate_i64", 0)
            for target_actor_id, edge in relation["actors"][actor_id][
                "edges"
            ].items()
        }
    )
    for event in sorted(
        all_events_by_id.values(), key=lambda item: item.get("sequence", -1)
    ):
        sequence = event.get("sequence")
        if not (
            event.get("tick") == tick
            and isinstance(sequence, int)
            and not isinstance(sequence, bool)
            and sequence < need_sequence
            and event.get("kind")
            in {
                "resident_relation_edge_updated",
                "resident_relation_lifecycle_changed",
            }
            and event.get("actor_id") == actor_id
            and event.get("owner_actor_id") == actor_id
        ):
            continue
        payload = event.get("payload", {})
        target_actor_id = payload.get("target_actor_id")
        if (
            payload.get("component_key")
            != "trust_by_domain:care_willingness"
            or not isinstance(target_actor_id, str)
        ):
            continue
        current_estimate = care_willingness_i64.get(target_actor_id, 0)
        before_estimate = payload.get("before_estimate_i64")
        after_estimate = payload.get("after_estimate_i64")
        _require(
            isinstance(before_estimate, int)
            and not isinstance(before_estimate, bool)
            and isinstance(after_estimate, int)
            and not isinstance(after_estimate, bool)
            and before_estimate == current_estimate,
            f"decision:{actor_id}:{tick} care-willingness event order drifted",
        )
        care_willingness_i64[target_actor_id] = after_estimate
    known_request_targets = [
        target_actor_id
        for target_actor_id, estimate_i64 in sorted(
            care_willingness_i64.items()
        )
        if estimate_i64 > 0
        and target_actor_id in before_state["actors"]
        and before_state["actors"][target_actor_id]["alive"]
        and (
            not care_values["require_same_location"]
            or (
                actor["location_id"]
                == before_state["actors"][target_actor_id]["location_id"]
                and actor.get("space_id")
                == before_state["actors"][target_actor_id].get("space_id")
            )
        )
    ]
    own_basic_care = before_state["accounts"][actor["account_id"]][
        "balances"
    ].get("basic_care", 0)
    if not (
        known_request_targets
        and all(target_actor_id in pending for target_actor_id in known_request_targets)
        and own_basic_care < care_values["basic_care_supply_u64"]
    ):
        return []
    return [pending[target_actor_id]["event_id"] for target_actor_id in known_request_targets]


def _validate_actor_step_chain(
    *,
    actor_id: str,
    tick: int,
    before_state: Mapping[str, Any],
    after_state: Mapping[str, Any],
    step_events: Sequence[Mapping[str, Any]],
    time_event: Mapping[str, Any],
    resolver_event: Mapping[str, Any],
    all_events_by_id: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Build one fail-closed actor-step record from an exact event chain."""

    chain = {
        kind: _exact_one_event(
            step_events, kind=kind, actor_id=actor_id, tick=tick
        )
        for kind in _ACTOR_STEP_KINDS
    }
    boundary = chain["decision_boundary_opened"]
    observation = chain["observation_recorded"]
    needs = chain["need_signals_derived"]
    goals = chain["goal_transitioned"]
    generated = chain["candidates_generated"]
    feasibility = chain["candidate_feasibility_assessed"]
    compared = chain["candidates_compared"]
    selected = chain["candidate_selected"]
    attempted = chain["action_attempted"]
    settled = chain["action_settled"]
    decision_id = f"decision:{actor_id}:{tick}"
    capable_at_start = before_state["actors"][actor_id]["stage"] == "capable"
    adult_assessments = _matching_events(
        step_events,
        kind="adult_personality_assessed",
        actor_id=actor_id,
        tick=tick,
    )
    _require(
        len(adult_assessments) == (1 if capable_at_start else 0),
        f"{decision_id} adult assessment count crossed the age boundary",
    )
    adult_assessment = adult_assessments[0] if adult_assessments else None

    _require(
        boundary.get("parent_event_ids") == [time_event["event_id"]],
        f"{decision_id} boundary does not bind the exact time event",
    )
    _require(
        isinstance(observation.get("payload", {}).get("observed_event_ids"), list)
        and observation.get("parent_event_ids")
        == [
            boundary["event_id"],
            *observation["payload"]["observed_event_ids"],
        ],
        f"{decision_id} observation parents differ from its exact evidence projection",
    )
    body_source_event_id = before_state["resident_body"]["actors"][actor_id].get(
        "last_transition_event_id"
    )
    _require(
        isinstance(body_source_event_id, str),
        f"{decision_id} prior body transition head is missing",
    )
    need_signal_source_ids = _ordered_unique(
        [
            source_event_id
            for signal in needs.get("payload", {}).get("signals", [])
            for source_event_id in signal.get("source_event_ids", [])
            if isinstance(source_event_id, str)
        ]
    )
    expected_need_parents = _ordered_unique(
        [
            observation["event_id"],
            body_source_event_id,
            *need_signal_source_ids,
            *_pending_care_need_parent_ids(
                actor_id=actor_id,
                tick=tick,
                need_sequence=needs["sequence"],
                before_state=before_state,
                all_events_by_id=all_events_by_id,
            ),
        ]
    )
    _require(
        needs.get("parent_event_ids") == expected_need_parents,
        f"{decision_id} Need derivation parents differ from observation/body/blocker evidence",
    )
    prior_goal_event_id = before_state["resident_agency"]["actors"][actor_id].get(
        "last_goal_event_id"
    )
    expected_goal_parents = [needs["event_id"]]
    if prior_goal_event_id is not None:
        _require(
            isinstance(prior_goal_event_id, str),
            f"{decision_id} prior Goal head is invalid",
        )
        expected_goal_parents.append(prior_goal_event_id)
    _require(
        goals.get("parent_event_ids") == expected_goal_parents,
        f"{decision_id} Goal transition parents differ from Need/prior-Goal heads",
    )
    _require(
        generated.get("parent_event_ids", [None])[0] == goals["event_id"],
        f"{decision_id} candidates do not descend from the Goal transition",
    )
    _require(
        feasibility.get("parent_event_ids") == [generated["event_id"]]
        and compared.get("parent_event_ids")
        == [
            generated["event_id"],
            feasibility["event_id"],
            *(
                [adult_assessment["event_id"]]
                if adult_assessment is not None
                else []
            ),
        ]
        and selected.get("parent_event_ids")
        == [generated["event_id"], compared["event_id"]]
        and attempted.get("parent_event_ids") == [selected["event_id"]]
        and settled.get("parent_event_ids")
        == [attempted["event_id"], resolver_event["event_id"]],
        f"{decision_id} candidate/attempt/settlement parent lineage differs",
    )
    if adult_assessment is not None:
        adult_before = before_state["resident_adult"]["actors"][actor_id]
        _require(
            adult_assessment.get("parent_event_ids")
            == [
                feasibility["event_id"],
                adult_before["personality_event_id"],
                adult_before["rule_event_id"],
            ]
            and adult_assessment.get("payload", {}).get("decision_id")
            == decision_id,
            f"{decision_id} adult assessment lineage differs",
        )
    for event in (
        boundary,
        needs,
        goals,
        generated,
        feasibility,
        compared,
        selected,
        attempted,
        settled,
    ):
        _require(
            event.get("payload", {}).get("decision_id") == decision_id,
            f"{decision_id} decision identity drifted in {event['kind']}",
        )

    generated_payload = generated["payload"]
    candidates = generated_payload.get("candidates")
    _require(
        isinstance(candidates, list) and bool(candidates),
        f"{decision_id} candidate set is empty or invalid",
    )
    signatures = [candidate.get("signature") for candidate in candidates]
    _require(
        all(isinstance(signature, str) for signature in signatures)
        and len(signatures) == len(set(signatures)),
        f"{decision_id} candidate signatures are invalid or duplicated",
    )
    signature_set = set(signatures)
    origins = generated_payload.get("agency_candidate_origins")
    commitments = generated_payload.get("candidate_physical_commitments")
    body_commitments = generated_payload.get("candidate_body_effect_commitments")
    assessments = feasibility.get("payload", {}).get("assessments")
    _require(
        isinstance(origins, Mapping)
        and set(origins) == signature_set
        and isinstance(commitments, Mapping)
        and set(commitments) == signature_set
        and isinstance(body_commitments, Mapping)
        and set(body_commitments) == signature_set
        and isinstance(assessments, Mapping)
        and set(assessments) == signature_set,
        f"{decision_id} candidate origins/commitments/assessments do not exactly cover candidates",
    )
    generated_parent_ids = generated.get("parent_event_ids", [])
    _require(
        isinstance(generated_parent_ids, list)
        and bool(generated_parent_ids)
        and generated_parent_ids[0] == goals["event_id"]
        and len(generated_parent_ids) == len(set(generated_parent_ids)),
        f"{decision_id} candidate parent set is invalid or duplicated",
    )
    agency_knowledge = {
        item.get("knowledge_id"): item
        for item in after_state["resident_agency"]["actors"][actor_id][
            "knowledge_items"
        ]
        if isinstance(item, Mapping) and isinstance(item.get("knowledge_id"), str)
    }
    learned_rules = after_state["resident_learning"]["actors"][actor_id].get(
        "rules", {}
    )
    _require(
        isinstance(learned_rules, Mapping),
        f"{decision_id} learned-rule store is invalid",
    )
    actor_stage = before_state["actors"][actor_id]["stage"]
    forbidden_dependent_source_kinds = {
        "adult_personality_seeded",
        "adult_rules_seeded",
        "adult_personality_assessed",
        "resident_rule_imported",
    }
    for candidate in candidates:
        signature = candidate["signature"]
        origin = origins[signature]
        commitment = commitments[signature]
        _require(
            isinstance(origin, Mapping)
            and set(origin)
            == {
                "affordance_id",
                "knowledge_id",
                "source_event_id",
                "certainty_u64",
                "contributing_goal_id",
                "reason",
            }
            and isinstance(commitment, Mapping),
            f"{decision_id} candidate {signature} origin/commitment is invalid",
        )
        _require(
            candidate.get("target_actor_id") == commitment.get("target_actor_id"),
            f"{decision_id} candidate {signature} semantic and physical targets differ",
        )
        source_event_id = origin.get("source_event_id")
        source_event = all_events_by_id.get(source_event_id)
        _require(
            isinstance(source_event_id, str)
            and source_event is not None
            and source_event["sequence"] < generated["sequence"]
            and source_event_id in generated_parent_ids,
            f"{decision_id} candidate {signature} lacks a direct prior source parent",
        )
        knowledge_id = origin.get("knowledge_id")
        _require(
            knowledge_id is None or isinstance(knowledge_id, str),
            f"{decision_id} candidate {signature} knowledge identity is invalid",
        )
        if knowledge_id is not None:
            agency_item = agency_knowledge.get(knowledge_id)
            learned_rule = learned_rules.get(knowledge_id)
            source_is_owned_agency_item = bool(
                isinstance(agency_item, Mapping)
                and agency_item.get("source_event_id") == source_event_id
            )
            source_is_owned_rule_recall = bool(
                isinstance(learned_rule, Mapping)
                and source_event.get("kind") == "resident_rule_recalled"
                and source_event.get("actor_id") == actor_id
                and source_event.get("payload", {}).get("rule_id") == knowledge_id
            )
            _require(
                source_is_owned_agency_item or source_is_owned_rule_recall,
                f"{decision_id} candidate {signature} knowledge source is not actor-owned",
            )
            if isinstance(learned_rule, Mapping):
                stages = learned_rule.get("applicability", {}).get(
                    "actor_stages", []
                )
                _require(
                    actor_stage in stages,
                    f"{decision_id} candidate {signature} learned rule is not age-applicable",
                )
                if actor_stage != "capable":
                    source_summary = learned_rule.get("source_summary", {})
                    _require(
                        not str(learned_rule.get("semantic_slot", "")).startswith(
                            "m4b:"
                        )
                        and "m4b_initial_seed"
                        not in source_summary.get("stages", [])
                        and not any(
                            str(root_source_id).startswith("m4b-root:")
                            for root_source_id in source_summary.get(
                                "root_source_ids", []
                            )
                        ),
                        f"{decision_id} dependent/newborn candidate uses an M4B rule",
                    )
        if actor_stage != "capable":
            _require(
                source_event.get("kind") not in forbidden_dependent_source_kinds,
                f"{decision_id} dependent/newborn candidate descends from adult-only evidence",
            )

    allowed_generation_parent_ids = {
        goals["event_id"],
        *(
            source_event_id
            for source_event_id in generated_payload.get(
                "activated_memory_event_ids", []
            )
            if isinstance(source_event_id, str)
        ),
        *(
            origin["source_event_id"]
            for origin in origins.values()
            if isinstance(origin, Mapping)
        ),
        *_named_event_ids(commitments),
    }
    last_knowledge_event_id = before_state["resident_agency"]["actors"][
        actor_id
    ].get("last_knowledge_event_id")
    if last_knowledge_event_id is not None:
        _require(
            isinstance(last_knowledge_event_id, str),
            f"{decision_id} prior knowledge head is invalid",
        )
        allowed_generation_parent_ids.add(last_knowledge_event_id)

    candidate_signatures = set(signatures)
    latest_injury_episode_sequence = max(
        (
            event["sequence"]
            for event in all_events_by_id.values()
            if event.get("kind") == "resident_body_state_changed"
            and event.get("payload", {}).get("actor_id") == actor_id
            and event.get("payload", {})
            .get("before_channels", {})
            .get("injury_u64")
            == 0
            and event.get("payload", {})
            .get("after_channels", {})
            .get("injury_u64", 0)
            > 0
            and event.get("sequence", generated["sequence"])
            < generated["sequence"]
        ),
        default=0,
    )
    pending_request_sources: dict[str, Mapping[str, Any]] = {}
    for signal in before_state.get("signals", {}).values():
        target_actor_id = signal.get("recipient_actor_id")
        if not (
            signal.get("sender_actor_id") == actor_id
            and signal.get("operation_domain") == "relation_care_request"
            and isinstance(target_actor_id, str)
            and signal.get("trace_tokens")
            == ["directed-care-request", target_actor_id]
            and tick <= signal.get("expires_tick", -1)
            and f"request-care:{actor_id}:{target_actor_id}"
            in candidate_signatures
        ):
            continue
        source_event = all_events_by_id.get(signal.get("source_event_id"))
        if source_event is None or source_event["sequence"] < latest_injury_episode_sequence:
            continue
        request_settled = any(
            event.get("kind") == "resident_care_settled"
            and source_event["sequence"] < event.get("sequence", 0)
            < generated["sequence"]
            and event.get("payload", {}).get("provider_actor_id")
            == target_actor_id
            and event.get("payload", {}).get("target_actor_id") == actor_id
            for event in all_events_by_id.values()
        )
        if request_settled:
            continue
        prior = pending_request_sources.get(target_actor_id)
        if prior is None or source_event["sequence"] > prior["sequence"]:
            pending_request_sources[target_actor_id] = source_event
    allowed_generation_parent_ids.update(
        source_event["event_id"]
        for source_event in pending_request_sources.values()
    )

    current_q_events = [
        event
        for event in step_events
        if event.get("kind") == "current_q_received"
        and event.get("actor_id") == actor_id
        and event.get("tick") == tick
        and event.get("payload", {}).get("trace", {}).get("decision_id")
        == decision_id
    ]
    _require(
        len(current_q_events) <= 1,
        f"{decision_id} has duplicated current-Q context",
    )
    if current_q_events:
        current_q = current_q_events[0]
        trace = current_q.get("payload", {}).get("trace", {})
        request_actor_id = trace.get("actor_id")
        if (
            trace.get("kind") == "current_request"
            and trace.get("arrived") is True
            and trace.get("recipient_actor_id") == actor_id
            and trace.get("operation_domain") == "relation_care_request"
            and isinstance(request_actor_id, str)
            and f"care:{actor_id}:{request_actor_id}:basic"
            in candidate_signatures
        ):
            allowed_generation_parent_ids.add(current_q["event_id"])

    for signature, origin in origins.items():
        commitment = commitments[signature]
        if not (
            origin.get("reason")
            == "reopened-by-observed-source-resource-replenishment"
            and commitment.get("operation") == "seize_resource"
        ):
            continue
        matching_failure_sources: list[Mapping[str, Any]] = []
        for event in all_events_by_id.values():
            source = event.get("payload", {}).get("source", {})
            if not (
                event.get("kind") == "resident_learning_source_recorded"
                and event.get("actor_id") == actor_id
                and event.get("sequence", generated["sequence"])
                < generated["sequence"]
                and source.get("stage") == "direct_outcome"
                and source.get("outcome") == "failure"
                and source.get("failure_reason")
                == "source-resource-insufficient"
            ):
                continue
            evidence_ids = source.get("evidence_event_ids", [])
            settlements = [
                all_events_by_id.get(event_id)
                for event_id in evidence_ids
                if all_events_by_id.get(event_id, {}).get("kind")
                == "action_settled"
            ]
            if len(settlements) != 1 or settlements[0] is None:
                continue
            failure_payload = settlements[0].get("payload", {})
            failure_commitment = failure_payload.get("physical_commitment", {})
            if (
                settlements[0].get("actor_id") == actor_id
                and failure_payload.get("status") == "REJECTED"
                and failure_payload.get("reason")
                == "source-resource-insufficient"
                and all(
                    failure_commitment.get(field) == commitment.get(field)
                    for field in (
                        "operation",
                        "source_account_id",
                        "target_actor_id",
                        "resource",
                        "amount",
                    )
                )
            ):
                matching_failure_sources.append(event)
        _require(
            bool(matching_failure_sources),
            f"{decision_id} reopened seizure lacks its exact failure source",
        )
        latest_failure_source = max(
            matching_failure_sources, key=lambda event: event["sequence"]
        )
        allowed_generation_parent_ids.add(latest_failure_source["event_id"])

    _require(
        set(generated_parent_ids) == allowed_generation_parent_ids,
        f"{decision_id} candidate generation has missing or unexplained parents",
    )
    comparison = compared.get("payload", {}).get("comparison")
    _require(isinstance(comparison, Mapping), f"{decision_id} comparison is invalid")
    startable = {
        signature
        for signature, assessment in assessments.items()
        if assessment.get("status") == "startable"
    }
    feasible_signatures = comparison.get("feasible_signatures")
    frontier = comparison.get("nondominated_frontier")
    selected_signature = comparison.get("selected_signature")
    _require(
        isinstance(feasible_signatures, list)
        and len(feasible_signatures) == len(set(feasible_signatures))
        and set(feasible_signatures) == startable
        and isinstance(frontier, list)
        and bool(frontier)
        and len(frontier) == len(set(frontier))
        and set(frontier).issubset(startable)
        and selected_signature in frontier,
        f"{decision_id} feasible set/frontier/selected signature is inconsistent",
    )
    selected_payload = selected["payload"]
    selected_candidate = next(
        candidate
        for candidate in candidates
        if candidate["signature"] == selected_signature
    )
    _require(
        selected_payload.get("candidate") == selected_candidate
        and selected_payload.get("physical_commitment")
        == commitments[selected_signature]
        and selected_payload.get("body_effect_commitments")
        == body_commitments[selected_signature],
        f"{decision_id} selected candidate differs from generated commitments",
    )
    attempt_payload = attempted["payload"]
    settled_payload = settled["payload"]
    operation = commitments[selected_signature].get("operation")
    _require(
        attempt_payload.get("candidate_signature") == selected_signature
        and attempt_payload.get("physical_commitment")
        == commitments[selected_signature]
        and attempt_payload.get("body_effect_commitments")
        == body_commitments[selected_signature]
        and attempt_payload.get("operation") == operation
        and settled_payload.get("candidate_signature") == selected_signature
        and settled_payload.get("physical_commitment")
        == commitments[selected_signature]
        and settled_payload.get("body_effect_commitments")
        == body_commitments[selected_signature]
        and settled_payload.get("operation") == operation
        and settled_payload.get("resolver_event_id") == resolver_event["event_id"],
        f"{decision_id} attempt/settlement differs from selection",
    )
    resolver_results = [
        result
        for result in resolver_event.get("payload", {}).get("results", [])
        if result.get("actor_id") == actor_id
    ]
    _require(
        len(resolver_results) == 1
        and resolver_results[0].get("attempt_event_id") == attempted["event_id"]
        and resolver_results[0].get("decision_id") == decision_id
        and resolver_results[0].get("conflict_admitted")
        == attempt_payload.get("conflict_admitted")
        and resolver_results[0].get("physically_feasible_at_attempt")
        == attempt_payload.get("physically_feasible_at_attempt"),
        f"{decision_id} resolver row differs from the authoritative attempt",
    )

    origin = origins[selected_signature]
    source_event_id = origin["source_event_id"]
    knowledge_id = origin["knowledge_id"]
    adult = after_state["resident_adult"]["actors"][actor_id]
    if before_state["actors"][actor_id]["stage"] != "capable":
        _require(
            adult.get("personality_event_id") is None
            and adult.get("rule_event_id") is None,
            f"{decision_id} dependent/newborn candidate crossed the adult boundary",
        )

    actor = after_state["actors"][actor_id]
    agency = after_state["resident_agency"]["actors"][actor_id]
    compact = {
        "actor_id": actor_id,
        "world_step": tick,
        "decision_id": decision_id,
        "event_ids": {kind: chain[kind]["event_id"] for kind in _ACTOR_STEP_KINDS},
        "resolver_event_id": resolver_event["event_id"],
        "adult_assessment_event_id": (
            None if adult_assessment is None else adult_assessment["event_id"]
        ),
        "selected_signature": selected_signature,
        "operation": operation,
        "settlement_status": settled_payload.get("status"),
        "settlement_reason": settled_payload.get("reason"),
        "origin_source_event_id": source_event_id,
        "origin_knowledge_id": knowledge_id,
        "component_hashes": {
            "body": sha256_json(after_state["resident_body"]["actors"][actor_id]),
            "inventory": sha256_json(
                after_state["accounts"][actor["account_id"]]["balances"]
            ),
            "needs": sha256_json(agency["need_signals"]),
            "goals": sha256_json(agency["goals"]),
            "knowledge": sha256_json(agency["knowledge_items"]),
            "candidates": sha256_json(candidates),
            "settlement": sha256_json(settled_payload),
            "learning": sha256_json(
                after_state["resident_learning"]["actors"][actor_id]
            ),
            "relations": sha256_json(
                after_state["resident_relation"]["actors"][actor_id]
            ),
            "death": sha256_json(
                {
                    "alive": actor["alive"],
                    "death_tick": actor.get("death_tick"),
                    "death_reason": actor.get("death_reason"),
                }
            ),
        },
    }
    return {**compact, "record_sha256": sha256_json(compact)}


def _latest(
    events: Sequence[Mapping[str, Any]],
    *,
    kind: str,
    actor_id: str,
    tick: int | None = None,
) -> Mapping[str, Any] | None:
    return next(
        (
            event
            for event in reversed(events)
            if event.get("kind") == kind
            and event.get("actor_id") == actor_id
            and (tick is None or event.get("tick") == tick)
        ),
        None,
    )


def _active_goal(actor_agency: Mapping[str, Any]) -> Mapping[str, Any] | None:
    return next(
        (
            goal
            for goal in actor_agency.get("goals", [])
            if goal.get("status") == "active"
        ),
        None,
    )


def _domain_resource_index(state: Mapping[str, Any]) -> dict[str, set[str]]:
    values = resolve_resident_parent_effective_agency_pack(
        state["resident_parent"], state["resident_agency"]
    )["values"]
    by_actor = values.get("knowledge_seeds_by_actor", {})
    result: dict[str, set[str]] = defaultdict(set)
    for seeds in by_actor.values():
        for seed in seeds:
            spec = seed.get("physical_spec", {})
            resource = spec.get("resource")
            if spec.get("operation") != "consume_resource" or not isinstance(
                resource, str
            ):
                continue
            for domain in seed.get("supports_domains", []):
                if isinstance(domain, str):
                    result[domain].add(resource)
    return dict(result)


def _account_totals(accounts: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    totals: dict[str, int] = defaultdict(int)
    for account in accounts:
        for resource, amount in account.get("balances", {}).items():
            _require(
                isinstance(resource, str)
                and isinstance(amount, int)
                and not isinstance(amount, bool)
                and 0 <= amount <= MAX_JSON_SAFE_INTEGER,
                "acceptance audit encountered an invalid resource balance",
            )
            totals[resource] += amount
    return dict(totals)


def _initial_resource_totals(events: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    _require(bool(events), "acceptance audit requires a non-empty journal")
    root = events[0]
    _require(
        root.get("kind") == "world_initialized"
        and isinstance(root.get("payload", {}).get("accounts"), list),
        "acceptance audit requires exact world_initialized accounts",
    )
    return _account_totals(root["payload"]["accounts"])


def _current_resource_totals(state: Mapping[str, Any]) -> dict[str, int]:
    return _account_totals(list(state["accounts"].values()))


def _resource_residuals(
    initial: Mapping[str, int], current: Mapping[str, int]
) -> dict[str, int]:
    return {
        resource: current.get(resource, 0) - initial.get(resource, 0)
        for resource in sorted(set(initial) | set(current))
    }


def _all_dead(state: Mapping[str, Any]) -> bool:
    return not any(actor["alive"] for actor in state["actors"].values())


def _capture_before_step_audit_state(
    state: Mapping[str, Any],
) -> dict[str, Any]:
    """Copy only authoritative fields consumed by post-step verification.

    Resident learning and relation histories grow throughout the trajectory.
    Deep-copying those unrelated histories before every World Step is
    quadratic and provides no additional evidence: full state equality is
    already checked against the independent shadow reducer after every step.
    """

    actor_ids = sorted(state["actors"])
    return {
        "actors": {
            actor_id: {
                "alive": state["actors"][actor_id]["alive"],
                "stage": state["actors"][actor_id]["stage"],
                "account_id": state["actors"][actor_id]["account_id"],
                "location_id": state["actors"][actor_id]["location_id"],
                "space_id": state["actors"][actor_id].get("space_id"),
            }
            for actor_id in actor_ids
        },
        "accounts": {
            account_id: {"balances": deepcopy(account["balances"])}
            for account_id, account in state["accounts"].items()
        },
        "signals": deepcopy(state.get("signals", {})),
        "resident_body": {
            "actors": {
                actor_id: {
                    "last_transition_event_id": state["resident_body"][
                        "actors"
                    ][actor_id]["last_transition_event_id"],
                    "injury_u64": state["resident_body"]["actors"][actor_id][
                        "channels"
                    ]["injury_u64"],
                }
                for actor_id in actor_ids
            }
        },
        "resident_agency": {
            "actors": {
                actor_id: {
                    "last_goal_event_id": state["resident_agency"]["actors"][
                        actor_id
                    ]["last_goal_event_id"],
                    "last_knowledge_event_id": state["resident_agency"][
                        "actors"
                    ][actor_id]["last_knowledge_event_id"],
                }
                for actor_id in actor_ids
            }
        },
        "resident_adult": {
            "actors": {
                actor_id: {
                    "personality_event_id": state["resident_adult"]["actors"][
                        actor_id
                    ]["personality_event_id"],
                    "rule_event_id": state["resident_adult"]["actors"][
                        actor_id
                    ]["rule_event_id"],
                }
                for actor_id in actor_ids
            }
        },
        "resident_relation": {
            "mode": state["resident_relation"]["execution"]["mode"],
            "care_values": {
                key: state["resident_relation"]["selected_packs"][
                    PACK_KIND_CARE_ACTION_COST
                ]["values"][key]
                for key in ("require_same_location", "basic_care_supply_u64")
            },
            "care_willingness_i64": {
                actor_id: {
                    target_actor_id: edge.get("components", {})
                    .get("trust_by_domain:care_willingness", {})
                    .get("estimate_i64", 0)
                    for target_actor_id, edge in state["resident_relation"][
                        "actors"
                    ][actor_id]["edges"].items()
                }
                for actor_id in actor_ids
            },
        },
    }


def _engine_from_verified_snapshot(
    *,
    config: Mapping[str, Any],
    snapshot: Mapping[str, Any],
    prior_events: Sequence[Mapping[str, Any]],
) -> EcosystemEngine:
    """Restore an engine whose reducer starts from the verified snapshot.

    The full prior journal remains available for provenance and future parent
    links, but state is not reconstructed by replaying it into the reducer.
    """

    events = [deepcopy(dict(event)) for event in prior_events]
    _require(bool(events), "snapshot-backed resume requires prior events")
    _require(
        snapshot.get("schema_version") == "mcsk-ecosystem-snapshot-v1",
        "snapshot-backed resume received an unknown snapshot schema",
    )
    _require(
        snapshot.get("sequence") == events[-1].get("sequence"),
        "snapshot-backed resume sequence differs from the journal head",
    )
    journal = EventJournal.replay(
        events,
        cycle_ticks=config["cycle_ticks"],
        event_schema_version=events[0]["schema_version"],
    )
    _require(
        snapshot.get("journal_head_hash") == journal.head_hash,
        "snapshot-backed resume journal commitment differs",
    )
    reducer = StateReducer.from_verified_snapshot(
        snapshot["state"],
        sequence=snapshot["sequence"],
        prior_events=events,
    )
    _require(
        reducer.snapshot_hash() == snapshot.get("state_hash"),
        "snapshot-backed resume state commitment differs",
    )
    root = events[0]
    latest_time = next(
        (event for event in reversed(events) if event["kind"] == "time_advanced"),
        root,
    )
    engine = EcosystemEngine(
        config=config,
        journal=journal,
        reducer=reducer,
        root_event_id=root["event_id"],
        latest_time_event_id=latest_time["event_id"],
        snapshots=[deepcopy(dict(snapshot))],
    )
    _require(
        engine.current_tick == snapshot.get("tick")
        and engine.state == snapshot.get("state"),
        "snapshot-backed engine differs before continuation",
    )
    return engine


def _selected_uses_resource(
    selected: Mapping[str, Any] | None,
    resources: set[str],
    *,
    actor_id: str,
    source_account_id: str,
    goal: Mapping[str, Any],
    origins: Mapping[str, Mapping[str, Any]],
    commitments: Mapping[str, Mapping[str, Any]],
) -> bool:
    """Return whether selection targets the actor's own relevant resource.

    Giving water or care to another actor is a legitimate ordinary social
    action, but it is not evidence that the holder used that resource for the
    holder's active survival Goal.
    """

    if selected is None:
        return False
    payload = selected.get("payload", {})
    candidate = payload.get("candidate", {})
    signature = candidate.get("signature")
    if not isinstance(signature, str) or not _candidate_matches_active_goal(
        signature=signature,
        goal=goal,
        origins=origins,
        commitments=commitments,
    ):
        return False
    spec = payload.get("physical_commitment", {})
    return bool(
        spec.get("operation") == "consume_resource"
        and spec.get("resource") in resources
        and spec.get("source_account_id") == source_account_id
        and spec.get("target_actor_id") == actor_id
        and isinstance(spec.get("amount"), int)
        and not isinstance(spec.get("amount"), bool)
        and spec["amount"] > 0
    )


def _completed_uses_resource(
    selected: Mapping[str, Any] | None,
    settled: Mapping[str, Any] | None,
    step_events: Sequence[Mapping[str, Any]],
    resources: set[str],
    *,
    actor_id: str,
    source_account_id: str,
    goal: Mapping[str, Any],
    origins: Mapping[str, Mapping[str, Any]],
    commitments: Mapping[str, Mapping[str, Any]],
) -> bool:
    """Return whether completed consumption moved the actor's resource to a sink."""

    if settled is None or not _selected_uses_resource(
        selected,
        resources,
        actor_id=actor_id,
        source_account_id=source_account_id,
        goal=goal,
        origins=origins,
        commitments=commitments,
    ):
        return False
    assert selected is not None
    payload = selected.get("payload", {})
    signature = payload.get("candidate", {}).get("signature")
    spec = payload.get("physical_commitment", {})
    settlement_payload = settled.get("payload", {})
    if not (
        spec.get("destination_account_id") == "sink:consumed"
        and settlement_payload.get("candidate_signature") == signature
        and settlement_payload.get("physical_commitment") == spec
        and settlement_payload.get("status") == "COMPLETED"
    ):
        return False
    matching_facts = [
        event
        for event in step_events
        if event.get("kind") == "resource_transferred"
        and event.get("parent_event_ids") == [settled["event_id"]]
        and event.get("scope") == "world"
        and event.get("payload", {}).get("source_account_id")
        == source_account_id
        and event.get("payload", {}).get("destination_account_id")
        == spec["destination_account_id"]
        and event.get("payload", {}).get("resource") == spec["resource"]
        and event.get("payload", {}).get("amount") == spec["amount"]
    ]
    return len(matching_facts) == 1


def _qualified_deferred_basic_care_preparation(
    *,
    actor_id: str,
    tick: int,
    account_id: str,
    held_basic_care_u64: int,
    raw_unused_row_sha256: str,
    lethal: bool,
    goal: Mapping[str, Any],
    generated: Mapping[str, Any],
    feasibility: Mapping[str, Any],
    selected: Mapping[str, Any],
    settled: Mapping[str, Any],
) -> dict[str, Any] | None:
    """Recognize only a completed, source-bound rest prerequisite for self-care."""

    if not (
        isinstance(tick, int)
        and not isinstance(tick, bool)
        and isinstance(held_basic_care_u64, int)
        and not isinstance(held_basic_care_u64, bool)
        and held_basic_care_u64 > 0
        and _is_sha256(raw_unused_row_sha256)
        and isinstance(lethal, bool)
        and goal.get("domain") == "injury"
        and isinstance(goal.get("goal_id"), str)
        and all(
            event.get("actor_id") == actor_id and event.get("tick") == tick
            for event in (generated, feasibility, selected, settled)
        )
    ):
        return None
    generated_payload = generated.get("payload", {})
    assessments = feasibility.get("payload", {}).get("assessments", {})
    origins = generated_payload.get("agency_candidate_origins", {})
    commitments = generated_payload.get("candidate_physical_commitments", {})
    care_signature = f"consume:basic_care:{account_id}"
    care_spec = commitments.get(care_signature, {})
    care_assessment = assessments.get(care_signature, {})
    care_origin = origins.get(care_signature, {})
    selected_payload = selected.get("payload", {})
    selected_candidate = selected_payload.get("candidate", {})
    rest_signature = selected_candidate.get("signature")
    rest_spec = selected_payload.get("physical_commitment", {})
    rest_origin = origins.get(rest_signature, {})
    settlement_payload = settled.get("payload", {})
    if not (
        isinstance(rest_signature, str)
        and selected_candidate.get("operation_intent")
        == "rest-before-owned-basic-care"
        and rest_origin.get("reason")
        == "source-backed-body-recovery-prerequisite"
        and rest_origin.get("contributing_goal_id") == goal["goal_id"]
        and commitments.get(rest_signature) == rest_spec
        and rest_spec.get("operation") == "rest_body"
        and rest_spec.get("target_actor_id") == actor_id
        and rest_spec.get("actual_duration_ticks") == 1
        and care_origin.get("contributing_goal_id") == goal["goal_id"]
        and care_spec.get("operation") == "consume_resource"
        and care_spec.get("resource") == "basic_care"
        and care_spec.get("source_account_id") == account_id
        and care_spec.get("destination_account_id") == "sink:consumed"
        and care_spec.get("target_actor_id") == actor_id
        and care_spec.get("amount") == 1
        and care_assessment.get("status") == "known_blocked"
        and care_assessment.get("blocker_codes")
        == ["known_prior_rest_unmet"]
        and care_assessment.get("uncertainty_codes") == []
        and assessments.get(rest_signature, {}).get("status") == "startable"
        and assessments.get(rest_signature, {}).get("blocker_codes") == []
        and assessments.get(rest_signature, {}).get("uncertainty_codes") == []
        and settlement_payload.get("candidate_signature") == rest_signature
        and settlement_payload.get("physical_commitment") == rest_spec
        and settlement_payload.get("operation") == "rest_body"
        and settlement_payload.get("status") == "COMPLETED"
    ):
        return None
    basis = {
        "actor_id": actor_id,
        "goal_id": goal["goal_id"],
        "resource": "basic_care",
        "source_account_id": account_id,
        "held_basic_care_u64": held_basic_care_u64,
        "raw_unused_row_sha256": raw_unused_row_sha256,
        "lethal": lethal,
        "rest_step": tick,
        "care_signature": care_signature,
        "rest_signature": rest_signature,
        "rest_origin_reason": rest_origin["reason"],
        "care_blocker_codes": list(care_assessment["blocker_codes"]),
        "rest_generated_event_id": generated["event_id"],
        "rest_feasibility_event_id": feasibility["event_id"],
        "rest_selected_event_id": selected["event_id"],
        "rest_settlement_event_id": settled["event_id"],
    }
    return {**basis, "preparation_sha256": sha256_json(basis)}


def _complete_deferred_basic_care_credit(
    *,
    preparation: Mapping[str, Any],
    tick: int,
    generated: Mapping[str, Any],
    feasibility: Mapping[str, Any],
    selected: Mapping[str, Any],
    settled: Mapping[str, Any],
    step_events: Sequence[Mapping[str, Any]],
) -> dict[str, Any] | None:
    """Credit a rest opportunity only when the next step consumes own care."""

    actor_id = preparation.get("actor_id")
    account_id = preparation.get("source_account_id")
    rest_step = preparation.get("rest_step")
    if not (
        isinstance(actor_id, str)
        and isinstance(account_id, str)
        and isinstance(rest_step, int)
        and not isinstance(rest_step, bool)
        and tick == rest_step + 1
        and all(
            event.get("actor_id") == actor_id and event.get("tick") == tick
            for event in (generated, feasibility, selected, settled)
        )
    ):
        return None
    generated_payload = generated.get("payload", {})
    origins = generated_payload.get("agency_candidate_origins", {})
    commitments = generated_payload.get("candidate_physical_commitments", {})
    assessments = feasibility.get("payload", {}).get("assessments", {})
    selected_payload = selected.get("payload", {})
    signature = selected_payload.get("candidate", {}).get("signature")
    spec = selected_payload.get("physical_commitment", {})
    origin = origins.get(signature, {})
    assessment = assessments.get(signature, {})
    if not (
        signature == preparation.get("care_signature")
        and origin.get("contributing_goal_id") == preparation.get("goal_id")
        and commitments.get(signature) == spec
        and assessment.get("status") == "startable"
        and assessment.get("blocker_codes") == []
        and assessment.get("uncertainty_codes") == []
        and spec.get("operation") == "consume_resource"
        and spec.get("resource") == "basic_care"
        and spec.get("source_account_id") == account_id
        and spec.get("destination_account_id") == "sink:consumed"
        and spec.get("target_actor_id") == actor_id
        and spec.get("amount") == 1
        and _completed_uses_resource(
            selected,
            settled,
            step_events,
            {"basic_care"},
            actor_id=actor_id,
            source_account_id=account_id,
            goal={"goal_id": preparation["goal_id"], "domain": "injury"},
            origins=origins,
            commitments=commitments,
        )
    ):
        return None
    matching_transfers = [
        event
        for event in step_events
        if event.get("kind") == "resource_transferred"
        and event.get("scope") == "world"
        and event.get("parent_event_ids") == [settled["event_id"]]
        and event.get("payload", {}).get("source_account_id") == account_id
        and event.get("payload", {}).get("destination_account_id")
        == "sink:consumed"
        and event.get("payload", {}).get("resource") == "basic_care"
        and event.get("payload", {}).get("amount") == 1
    ]
    if len(matching_transfers) != 1:
        return None
    transfer = matching_transfers[0]
    transfer_payload = transfer.get("payload", {})
    source_before = transfer_payload.get("source_before")
    source_after = transfer_payload.get("source_after")
    destination_before = transfer_payload.get("destination_before")
    destination_after = transfer_payload.get("destination_after")
    if not (
        all(
            isinstance(value, int) and not isinstance(value, bool)
            for value in (
                source_before,
                source_after,
                destination_before,
                destination_after,
            )
        )
        and source_after == source_before - 1
        and destination_after == destination_before + 1
    ):
        return None
    basis = {
        **deepcopy(dict(preparation)),
        "care_step": tick,
        "care_generated_event_id": generated["event_id"],
        "care_feasibility_event_id": feasibility["event_id"],
        "care_selected_event_id": selected["event_id"],
        "care_settlement_event_id": settled["event_id"],
        "resource_transfer_event_id": transfer["event_id"],
        "care_commitment": deepcopy(spec),
        "care_settlement_status": "COMPLETED",
        "transfer_parent_event_ids": list(transfer["parent_event_ids"]),
        "transfer_scope": transfer["scope"],
        "transfer_source_before_u64": source_before,
        "transfer_source_after_u64": source_after,
        "transfer_destination_before_u64": destination_before,
        "transfer_destination_after_u64": destination_after,
        "transfer_amount_u64": 1,
    }
    return {**basis, "row_sha256": sha256_json(basis)}


def _resource_unused_evidence_row(
    *,
    actor_id: str,
    tick: int,
    goal: Mapping[str, Any],
    resources: set[str],
    balances_at_selection: Mapping[str, int],
    lethal: bool,
    generated: Mapping[str, Any],
    feasibility: Mapping[str, Any],
    selected: Mapping[str, Any],
    settled: Mapping[str, Any],
) -> dict[str, Any]:
    """Create a hashed source row for every raw own-resource non-use."""

    held_balances = {
        resource: balances_at_selection.get(resource, 0)
        for resource in sorted(resources)
        if balances_at_selection.get(resource, 0) > 0
    }
    _require(
        bool(held_balances)
        and isinstance(goal.get("goal_id"), str)
        and isinstance(goal.get("domain"), str),
        "resource-unused evidence requires a source-bound Goal and held resource",
    )
    settlement_payload = settled["payload"]
    basis = {
        "actor_id": actor_id,
        "world_step": tick,
        "goal_id": goal["goal_id"],
        "goal_domain": goal["domain"],
        "estimated_time_to_harm": goal.get("estimated_time_to_harm"),
        "resources": sorted(resources),
        "held_balances_at_selection": held_balances,
        "lethal": lethal,
        "selected_signature": settlement_payload["candidate_signature"],
        "settlement_operation": settlement_payload["operation"],
        "settlement_status": settlement_payload["status"],
        "settlement_reason": settlement_payload.get("reason"),
        "generated_event_id": generated["event_id"],
        "feasibility_event_id": feasibility["event_id"],
        "selected_event_id": selected["event_id"],
        "settlement_event_id": settled["event_id"],
    }
    return {**basis, "row_sha256": sha256_json(basis)}


def _account_balances_at_selection(
    *,
    before_state: Mapping[str, Any],
    step_events: Sequence[Mapping[str, Any]],
    account_id: str,
    selection_sequence: int,
) -> dict[str, int]:
    """Reconstruct the actor account immediately before candidate selection.

    A post-settlement balance incorrectly treats a resource gathered by the
    selected action as already held when that action was chosen.  Start from
    the prior World Step snapshot and apply only same-tick ledger facts that
    precede this actor's candidate_selected event.  This also preserves a
    resource transferred by an earlier actor in the same World Step.
    """

    account = before_state.get("accounts", {}).get(account_id)
    _require(account is not None, "acceptance audit actor account is unknown")
    balances = dict(account.get("balances", {}))
    for event in step_events:
        sequence = event.get("sequence")
        _require(
            isinstance(sequence, int) and not isinstance(sequence, bool),
            "acceptance audit encountered an invalid event sequence",
        )
        if sequence >= selection_sequence:
            break
        payload = event.get("payload", {})
        if event.get("kind") == "resource_transferred":
            resource = payload.get("resource")
            if not isinstance(resource, str):
                continue
            if payload.get("source_account_id") == account_id:
                balances[resource] = payload["source_after"]
            if payload.get("destination_account_id") == account_id:
                balances[resource] = payload["destination_after"]
        elif event.get("kind") == "resource_transformed":
            if payload.get("input_account_id") == account_id:
                balances[payload["input_resource"]] = payload["input_after_u64"]
            if payload.get("transformed_sink_account_id") == account_id:
                balances[payload["input_resource"]] = payload[
                    "transformed_sink_after_u64"
                ]
            if payload.get("output_account_id") == account_id:
                balances[payload["output_resource"]] = payload[
                    "output_after_u64"
                ]
    return balances


def _candidate_matches_active_goal(
    *,
    signature: str,
    goal: Mapping[str, Any],
    origins: Mapping[str, Mapping[str, Any]],
    commitments: Mapping[str, Mapping[str, Any]],
) -> bool:
    """Recognize M4A knowledge and the narrow M6 injury-request seam."""

    if origins.get(signature, {}).get("contributing_goal_id") == goal["goal_id"]:
        return True
    commitment = commitments.get(signature, {})
    return (
        goal.get("domain") == "injury"
        and commitment.get("operation") == "emit_signal"
        and commitment.get("operation_domain") == "relation_care_request"
    )


def _has_named_blocked_repeat_exemption(
    *,
    assessments: Mapping[str, Mapping[str, Any]],
    selected_signature: str | None,
    active_goal_present: bool,
    candidate_signatures: Sequence[str] | None = None,
) -> bool:
    """Exempt a repeat only when every real alternative is explicitly blocked.

    A genuinely idle actor with no active Goal may remain when no alternative
    exists.  With an active Goal, an empty alternative set is a missing
    affordance and must not silently exempt repeated remain.  Any existing
    alternative needs both ``known_blocked`` and at least one named blocker.
    """

    exact_signatures = (
        list(assessments)
        if candidate_signatures is None
        else list(candidate_signatures)
    )
    _require(
        len(exact_signatures) == len(set(exact_signatures))
        and set(assessments) == set(exact_signatures),
        "repeat exemption requires exact candidate/assessment coverage",
    )
    alternatives = [
        assessments[signature]
        for signature in exact_signatures
        if signature != selected_signature
        and signature != "remain:observe-local"
    ]
    if not alternatives:
        return not active_goal_present
    return all(
        assessment.get("status") == "known_blocked"
        and isinstance(assessment.get("blocker_codes"), list)
        and bool(assessment["blocker_codes"])
        for assessment in alternatives
    )


def _has_contract_recognized_new_evidence(
    events: Sequence[Mapping[str, Any]],
    *,
    actor_id: str,
    failure_settlement: Mapping[str, Any],
    before_sequence: int,
    retry_generated: Mapping[str, Any] | None = None,
    candidate_signature: str | None = None,
) -> bool:
    """Match the runtime's exact source-bound seizure recovery contract.

    An unrelated observation must not split an identical-failure streak.  A
    failed parent seizure is reopened only when this actor later observes a
    public resource transfer of the same resource into the same source
    account.  Current target inventory and elapsed time remain unread.
    """

    payload = failure_settlement.get("payload", {})
    commitment = payload.get("physical_commitment", {})
    if not (
        failure_settlement.get("kind") == "action_settled"
        and payload.get("status") == "REJECTED"
        and payload.get("reason") == "source-resource-insufficient"
        and commitment.get("operation") == "seize_resource"
        and commitment.get("operation_domain") == "m7a_resource_seizure"
        and isinstance(commitment.get("source_account_id"), str)
        and isinstance(commitment.get("resource"), str)
    ):
        return False
    failure_sequence = failure_settlement["sequence"]
    by_id = {event["event_id"]: event for event in events}
    for observation in events:
        if not failure_sequence < observation["sequence"] < before_sequence:
            continue
        if observation.get("owner_actor_id") != actor_id:
            continue
        if observation.get("kind") == "observation_recorded":
            observed_event_ids = observation.get("payload", {}).get(
                "observed_event_ids", []
            )
        elif observation.get("kind") == "resident_threat_observation_recorded":
            source_event_id = (
                observation.get("payload", {})
                .get("observation", {})
                .get("source_event_id")
            )
            observed_event_ids = (
                [source_event_id] if isinstance(source_event_id, str) else []
            )
        else:
            continue
        for observed_event_id in observed_event_ids:
            fact = by_id.get(observed_event_id)
            if fact is None or not (
                failure_sequence
                < fact.get("sequence", -1)
                < observation["sequence"]
                < before_sequence
            ):
                continue
            fact_payload = fact.get("payload", {})
            if (
                fact.get("kind") == "resource_transferred"
                and fact.get("scope") == "world"
                and fact.get("evidence_type") == "WORLD/SETTLED FACT"
                and observed_event_id in observation.get("parent_event_ids", [])
                and fact_payload.get("destination_account_id")
                == commitment["source_account_id"]
                and fact_payload.get("resource") == commitment["resource"]
                and isinstance(fact_payload.get("amount"), int)
                and fact_payload["amount"] > 0
            ):
                if retry_generated is None and candidate_signature is None:
                    return True
                if retry_generated is None or not isinstance(
                    candidate_signature, str
                ):
                    return False
                retry_payload = retry_generated.get("payload", {})
                origins = retry_payload.get("agency_candidate_origins", {})
                origin = origins.get(candidate_signature)
                retry_candidates = retry_payload.get("candidates", [])
                return bool(
                    retry_generated.get("kind") == "candidates_generated"
                    and retry_generated.get("actor_id") == actor_id
                    and retry_generated.get("sequence") == before_sequence
                    and any(
                        candidate.get("signature") == candidate_signature
                        for candidate in retry_candidates
                        if isinstance(candidate, Mapping)
                    )
                    and isinstance(origin, Mapping)
                    and origin.get("reason")
                    == "reopened-by-observed-source-resource-replenishment"
                    and origin.get("source_event_id") == observation["event_id"]
                    and observation["event_id"]
                    in retry_generated.get("parent_event_ids", [])
                )
    return False


def _failure_streak_metrics(
    events: Sequence[Mapping[str, Any]], actor_ids: Sequence[str]
) -> tuple[int, int]:
    """Measure all parent settlements, including the bootstrap history."""

    identical_key: dict[str, tuple[Any, ...] | None] = {
        actor_id: None for actor_id in actor_ids
    }
    identical_settlement: dict[str, Mapping[str, Any] | None] = {
        actor_id: None for actor_id in actor_ids
    }
    identical_count = {actor_id: 0 for actor_id in actor_ids}
    rejection_count = {actor_id: 0 for actor_id in actor_ids}
    max_identical = 0
    max_rejection = 0
    for settlement in events:
        actor_id = settlement.get("actor_id")
        if (
            settlement.get("kind") != "action_settled"
            or actor_id not in identical_key
        ):
            continue
        payload = settlement.get("payload", {})
        if payload.get("status") == "COMPLETED":
            rejection_count[actor_id] = 0
            identical_key[actor_id] = None
            identical_settlement[actor_id] = None
            identical_count[actor_id] = 0
            continue
        rejection_count[actor_id] += 1
        max_rejection = max(max_rejection, rejection_count[actor_id])
        key = (
            payload.get("operation"),
            payload.get("candidate_signature"),
            payload.get("status"),
            payload.get("reason"),
        )
        prior_failure = identical_settlement[actor_id]
        retry_generated_matches = [
            event
            for event in events
            if event.get("kind") == "candidates_generated"
            and event.get("actor_id") == actor_id
            and event.get("payload", {}).get("decision_id")
            == payload.get("decision_id")
            and event.get("sequence", settlement["sequence"])
            < settlement["sequence"]
        ]
        _require(
            len(retry_generated_matches) == 1,
            "failure streak evidence requires one exact candidate-generation event",
        )
        retry_generated = retry_generated_matches[0]
        new_evidence = bool(
            key == identical_key[actor_id]
            and prior_failure is not None
            and _has_contract_recognized_new_evidence(
                events,
                actor_id=actor_id,
                failure_settlement=prior_failure,
                before_sequence=retry_generated["sequence"],
                retry_generated=retry_generated,
                candidate_signature=payload.get("candidate_signature"),
            )
        )
        if key == identical_key[actor_id] and not new_evidence:
            identical_count[actor_id] += 1
        else:
            identical_key[actor_id] = key
            identical_count[actor_id] = 1
        max_identical = max(max_identical, identical_count[actor_id])
        identical_settlement[actor_id] = settlement
    return max_identical, max_rejection


def _actor_audit_record(
    *, state: Mapping[str, Any], events: Sequence[Mapping[str, Any]], actor_id: str
) -> dict[str, Any]:
    actor = state["actors"][actor_id]
    agency = state["resident_agency"]["actors"][actor_id]
    settlements = [
        event
        for event in events
        if event.get("kind") == "action_settled"
        and event.get("actor_id") == actor_id
    ]
    generated = _latest(events, kind="candidates_generated", actor_id=actor_id)
    feasibility = _latest(
        events, kind="candidate_feasibility_assessed", actor_id=actor_id
    )
    selected = _latest(events, kind="candidate_selected", actor_id=actor_id)
    account = state["accounts"][actor["account_id"]]
    record = {
        "actor_id": actor_id,
        "alive": actor["alive"],
        "stage": actor["stage"],
        "body": deepcopy(state["resident_body"]["actors"][actor_id]),
        "adult": deepcopy(state["resident_adult"]["actors"][actor_id]),
        "inventory": deepcopy(account["balances"]),
        "needs": deepcopy(agency["need_signals"]),
        "goals": deepcopy(agency["goals"]),
        "knowledge": deepcopy(agency["knowledge_items"]),
        "candidates": (
            []
            if generated is None
            else deepcopy(generated["payload"].get("candidates", []))
        ),
        "feasibility": (
            {}
            if feasibility is None
            else deepcopy(feasibility["payload"].get("assessments", {}))
        ),
        "selection": None if selected is None else deepcopy(selected["payload"]),
        "settlements": {
            "count_u64": len(settlements),
            "status_counts": dict(
                sorted(
                    Counter(
                        event["payload"].get("status", "UNKNOWN")
                        for event in settlements
                    ).items()
                )
            ),
            "last": (
                None
                if not settlements
                else {
                    "event_id": settlements[-1]["event_id"],
                    "tick": settlements[-1]["tick"],
                    "payload": deepcopy(settlements[-1]["payload"]),
                }
            ),
        },
        "learning": deepcopy(state["resident_learning"]["actors"][actor_id]),
        "relations": deepcopy(state["resident_relation"]["actors"][actor_id]),
        "death": {
            "death_tick": actor.get("death_tick"),
            "death_reason": actor.get("death_reason"),
            "death_event_id": state["resident_body"]["actors"][actor_id].get(
                "death_event_id"
            ),
        },
    }
    return {**record, "record_sha256": sha256_json(record)}


# @section:acceptance-bootstrap-and-boundaries - Absolute conservation, M7B, M8, privacy, and zero-write
def _conservation_row(
    *,
    state: Mapping[str, Any],
    initial_totals: Mapping[str, int],
    world_step: int,
) -> dict[str, Any]:
    residuals = _resource_residuals(
        initial_totals, _current_resource_totals(state)
    )
    step_max = max((abs(value) for value in residuals.values()), default=0)
    return {
        "world_step": world_step,
        "residuals": residuals,
        "max_abs_delta_u64": step_max,
    }


def _replay_bootstrap_with_step_conservation(
    events: Sequence[Mapping[str, Any]],
    *,
    initial_totals: Mapping[str, int],
) -> tuple[StateReducer, list[dict[str, Any]]]:
    reducer = StateReducer()
    rows: list[dict[str, Any]] = []
    current_step = 0
    for event in events:
        if event.get("kind") == "time_advanced":
            if current_step > 0:
                assert reducer.state is not None
                rows.append(
                    _conservation_row(
                        state=reducer.state,
                        initial_totals=initial_totals,
                        world_step=current_step,
                    )
                )
            next_step = event.get("payload", {}).get("to_tick")
            _require(
                next_step == current_step + 1
                and event.get("tick") == next_step,
                "bootstrap World Step sequence is not contiguous",
            )
            current_step = next_step
        reducer.apply(event)
    if current_step > 0:
        assert reducer.state is not None
        rows.append(
            _conservation_row(
                state=reducer.state,
                initial_totals=initial_totals,
                world_step=current_step,
            )
        )
    _require(
        [row["world_step"] for row in rows]
        == list(range(1, current_step + 1)),
        "bootstrap conservation rows do not cover every absolute World Step",
    )
    return reducer, rows


def _validate_bootstrap_p000_step_one(
    events: Sequence[Mapping[str, Any]], state: Mapping[str, Any]
) -> bool:
    selected = _exact_one_event(
        events, kind="candidate_selected", actor_id="p000", tick=1
    )
    settled = _exact_one_event(
        events, kind="action_settled", actor_id="p000", tick=1
    )
    signature = selected.get("payload", {}).get("candidate", {}).get(
        "signature"
    )
    transfer = [
        event
        for event in events
        if event.get("kind") == "resource_transferred"
        and event.get("tick") == 1
        and event.get("parent_event_ids") == [settled["event_id"]]
        and event.get("payload", {}).get("source_account_id") == "acct:p000"
        and event.get("payload", {}).get("destination_account_id")
        == "sink:consumed"
        and event.get("payload", {}).get("resource") == "food"
    ]
    adult = state["resident_adult"]["actors"]["p000"]
    return bool(
        signature == "consume:food:acct:p000"
        and settled.get("payload", {}).get("candidate_signature") == signature
        and settled.get("payload", {}).get("status") == "COMPLETED"
        and len(transfer) == 1
        and adult.get("adult_seed_eligible") is False
        and adult.get("personality_priors") is None
        and adult.get("rules") == []
        and adult.get("personality_event_id") is None
        and adult.get("rule_event_id") is None
    )


def _validate_m7b_bootstrap(
    events: Sequence[Mapping[str, Any]],
    *,
    bootstrap_step: int,
    mode: str,
) -> dict[str, Any]:
    _require(bootstrap_step == 8, "parent M7B bootstrap must end at Step 8")
    by_id = {event["event_id"]: event for event in events}
    coordination = [
        event for event in events if event.get("kind") in _COORDINATION_KIND_COUNTS
    ]
    counts = Counter(event["kind"] for event in coordination)
    _require(
        len(coordination) == 44 and dict(counts) == _COORDINATION_KIND_COUNTS,
        "parent M7B bootstrap event counts differ from two four-recipient rounds",
    )
    carriers = [
        event
        for event in events
        if event.get("kind") == "physical_object_seeded"
        and event.get("payload", {}).get("object", {}).get("object_id")
        == "object:carved-keepsake"
    ]
    _require(len(carriers) == 1, "parent M7B carrier must be exact-one keepsake")
    carrier = carriers[0]
    proposals = sorted(
        _matching_events(events, kind="resident_coordination_proposal_recorded"),
        key=lambda event: event["sequence"],
    )
    expected_recipients = (
        {"p000", "p001", "p006", "p007"}
        if mode == CALIBRATION_MODE
        else {"p001", "p005", "p006", "p007"}
    )
    adapter_count = 0
    per_actor_counts: dict[str, Counter[str]] = {
        actor_id: Counter() for actor_id in sorted(expected_recipients)
    }
    for round_index, proposal_event in enumerate(proposals, start=1):
        proposal = proposal_event.get("payload", {}).get("proposal", {})
        proposal_id = f"proposal:parent-joint:{round_index}"
        proposal_tick = 4 if round_index == 1 else 6
        response_tick = proposal_tick + 1
        recipients = proposal.get("recipient_actor_ids")
        _require(
            proposal_event.get("actor_id") == "p004"
            and proposal_event.get("scope") == "world"
            and proposal_event.get("owner_actor_id") is None
            and proposal_event.get("tick") == proposal_tick
            and proposal.get("proposal_id") == proposal_id
            and proposal.get("proposer_actor_id") == "p004"
            and proposal.get("domain") == "settlement-care"
            and proposal.get("presentation_kind") == "ritual"
            and proposal.get("requested_operations") == ["remain", "move"]
            and isinstance(recipients, list)
            and len(recipients) == 4
            and len(recipients) == len(set(recipients))
            and set(recipients) == expected_recipients
            and proposal.get("carrier_event_id") == carrier["event_id"],
            f"{proposal_id} identity/recipients/presentation drifted",
        )
        source_ids = proposal.get("source_event_ids")
        _require(
            isinstance(source_ids, list)
            and bool(source_ids)
            and proposal_event.get("parent_event_ids")
            == [carrier["event_id"], *source_ids],
            f"{proposal_id} carrier/source lineage differs",
        )
        for source_id in source_ids:
            source = by_id.get(source_id)
            _require(
                source is not None
                and source.get("kind") == "action_settled"
                and source.get("actor_id") == "p004"
                and source.get("payload", {}).get("status") == "COMPLETED"
                and source.get("tick") == proposal_tick
                and source["sequence"] < proposal_event["sequence"],
                f"{proposal_id} source is not the prior ordinary p004 settlement",
            )

        participation_events: list[Mapping[str, Any]] = []
        for actor_id in sorted(expected_recipients):
            def one(kind: str) -> Mapping[str, Any]:
                matches = [
                    event
                    for event in coordination
                    if event.get("kind") == kind
                    and event.get("actor_id") == actor_id
                    and event.get("payload", {}).get("proposal_id")
                    == proposal_id
                ]
                _require(
                    len(matches) == 1,
                    f"{proposal_id}:{actor_id}:{kind} must be exact-one",
                )
                return matches[0]

            received = one("resident_coordination_received")
            interpreted = one("resident_coordination_interpreted")
            claimed = one("resident_coordination_response_claimed")
            recorded = one("resident_coordination_response_recorded")
            participation = one("resident_coordination_participation_recorded")
            participation_events.append(participation)
            for kind in ("received", "interpreted", "responded", "invested"):
                per_actor_counts[actor_id][kind] += 1
            received_payload = received["payload"]
            interpreted_payload = interpreted["payload"]
            claimed_payload = claimed["payload"]
            recorded_payload = recorded["payload"]
            participation_payload = participation["payload"]
            _require(
                received.get("tick") == response_tick
                and interpreted.get("tick") == response_tick
                and claimed.get("tick") == response_tick
                and recorded.get("tick") == response_tick
                and participation.get("tick") == response_tick
                and received.get("scope") == "private"
                and received.get("owner_actor_id") == actor_id
                and interpreted.get("scope") == "private"
                and interpreted.get("owner_actor_id") == actor_id
                and claimed.get("scope") == "world"
                and claimed.get("owner_actor_id") is None
                and recorded.get("scope") == "private"
                and recorded.get("owner_actor_id") == actor_id
                and participation.get("scope") == "world"
                and participation.get("owner_actor_id") is None,
                f"{proposal_id}:{actor_id} response scopes/owners/ticks differ",
            )
            delivery_id = received_payload.get("delivery_event_id")
            _require(
                delivery_id == carrier["event_id"]
                and received_payload.get("proposal_event_id")
                == proposal_event["event_id"]
                and received.get("parent_event_ids")
                == [proposal_event["event_id"], delivery_id],
                f"{proposal_id}:{actor_id} receipt lineage differs",
            )
            interpretation_parents = [
                proposal_event["event_id"],
                received["event_id"],
                *interpreted_payload.get("belief_head_event_ids", []),
                *interpreted_payload.get("relation_head_event_ids", []),
                *interpreted_payload.get("m7a_evidence_event_ids", []),
            ]
            _require(
                interpreted_payload.get("proposal_event_id")
                == proposal_event["event_id"]
                and interpreted_payload.get("received_event_id")
                == received["event_id"]
                and interpreted.get("parent_event_ids")
                == interpretation_parents,
                f"{proposal_id}:{actor_id} interpretation lineage differs",
            )
            adapter_records = interpreted_payload.get(
                "m7a_evidence_adapter_records", []
            )
            evidence_ids = interpreted_payload.get("m7a_evidence_event_ids", [])
            _require(
                isinstance(adapter_records, list)
                and isinstance(evidence_ids, list)
                and len(adapter_records) == len(evidence_ids),
                f"{proposal_id}:{actor_id} adapter/source counts differ",
            )
            for adapter in adapter_records:
                source_id = adapter.get("source_event_id")
                source = by_id.get(source_id)
                _require(
                    source_id in evidence_ids
                    and source_id in interpreted.get("parent_event_ids", [])
                    and source is not None
                    and source["sequence"] < interpreted["sequence"]
                    and source.get("scope") == "world"
                    and source.get("owner_actor_id") is None,
                    f"{proposal_id}:{actor_id} M7A adapter source is not public/prior",
                )
                validate_m7a_coordination_adapter_record(
                    adapter,
                    source_event=source,
                    observer_actor_id=actor_id,
                )
                _require(
                    adapter
                    == adapt_m7a_event_for_coordination(
                        source, observer_actor_id=actor_id
                    )
                    and adapter.get("authorization_effect") == "none",
                    f"{proposal_id}:{actor_id} M7A adapter is not exact/read-only",
                )
                adapter_count += 1
            response_evidence_id = claimed_payload.get(
                "response_world_evidence_event_id"
            )
            response_evidence = by_id.get(response_evidence_id)
            _require(
                response_evidence is not None
                and response_evidence.get("kind") == "action_settled"
                and response_evidence.get("actor_id") == actor_id
                and response_evidence.get("payload", {}).get("status")
                == "COMPLETED"
                and response_evidence["sequence"] > proposal_event["sequence"]
                and claimed.get("parent_event_ids")
                == [proposal_event["event_id"], response_evidence_id],
                f"{proposal_id}:{actor_id} public response lacks ordinary settlement evidence",
            )
            _require(
                recorded_payload.get("interpretation_event_id")
                == interpreted["event_id"]
                and recorded_payload.get("response_claim_event_id")
                == claimed["event_id"]
                and recorded.get("parent_event_ids")
                == [
                    proposal_event["event_id"],
                    interpreted["event_id"],
                    claimed["event_id"],
                ],
                f"{proposal_id}:{actor_id} private response record lineage differs",
            )
            settlement_id = participation_payload.get(
                "ordinary_action_settlement_event_id"
            )
            settlement = by_id.get(settlement_id)
            facts = participation_payload.get("ordinary_fact_event_ids", [])
            costs = participation_payload.get("cost_evidence_event_ids", [])
            expected_parents = list(
                dict.fromkeys(
                    [proposal_event["event_id"], settlement_id, *facts, *costs]
                )
            )
            _require(
                settlement is not None
                and settlement.get("kind") == "action_settled"
                and settlement.get("actor_id") == actor_id
                and settlement.get("payload", {}).get("status") == "COMPLETED"
                and settlement["sequence"] > proposal_event["sequence"]
                and participation_payload.get("cost_kind")
                == "main-action-time"
                and settlement_id in costs
                and participation.get("parent_event_ids") == expected_parents,
                f"{proposal_id}:{actor_id} participation lacks named ordinary cost",
            )

        outcomes = [
            event
            for event in coordination
            if event.get("kind") == "resident_coordination_outcome_recorded"
            and event.get("payload", {}).get("proposal_id") == proposal_id
        ]
        _require(len(outcomes) == 1, f"{proposal_id} outcome must be exact-one")
        outcome = outcomes[0]
        outcome_payload = outcome["payload"]
        world_evidence_ids = outcome_payload.get("world_evidence_event_ids", [])
        for evidence_id in world_evidence_ids:
            evidence = by_id.get(evidence_id)
            _require(
                evidence is not None
                and evidence.get("kind") == "action_settled"
                and evidence.get("actor_id") == "p004"
                and evidence.get("payload", {}).get("status") == "COMPLETED"
                and evidence["sequence"] > proposal_event["sequence"],
                f"{proposal_id} outcome world evidence is invalid",
            )
        participation_ids = [event["event_id"] for event in participation_events]
        _require(
            outcome.get("tick") == response_tick
            and outcome.get("actor_id") == "p004"
            and outcome.get("scope") == "world"
            and outcome.get("owner_actor_id") is None
            and outcome_payload.get("outcome_kind") == "completed"
            and outcome_payload.get("participation_event_ids")
            == participation_ids
            and outcome.get("parent_event_ids")
            == [proposal_event["event_id"], *participation_ids, *world_evidence_ids],
            f"{proposal_id} outcome lineage differs",
        )

    _require(adapter_count == 2, "parent M7B bootstrap requires exact-two M7A adapters")
    _require(
        all(
            counts
            == Counter(
                {"received": 2, "interpreted": 2, "responded": 2, "invested": 2}
            )
            for counts in per_actor_counts.values()
        ),
        "each M7B recipient must receive/interpret/respond/invest twice",
    )
    summary = {
        "bootstrap_step": bootstrap_step,
        "event_counts": dict(sorted(counts.items())),
        "recipient_actor_ids": sorted(expected_recipients),
        "per_actor_round_counts": {
            actor_id: dict(sorted(actor_counts.items()))
            for actor_id, actor_counts in per_actor_counts.items()
        },
        "m7a_adapter_count_u64": adapter_count,
        "scope_counts": dict(
            sorted(Counter(event["scope"] for event in coordination).items())
        ),
    }
    return {**summary, "evidence_sha256": sha256_json(summary)}


def _assert_contract_violation(
    callback: Any, *, message_fragment: str
) -> None:
    try:
        callback()
    except ContractViolation as error:
        _require(
            message_fragment in str(error),
            "fail-closed counterexample raised the wrong contract violation",
        )
        return
    raise ContractViolation("expected fail-closed counterexample was accepted")


def _validate_m8_and_read_only_boundaries(
    *,
    fixture: Any,
    engine: EcosystemEngine,
    final_events: Sequence[Mapping[str, Any]],
    final_state: Mapping[str, Any],
) -> dict[str, Any]:
    contract = fixture.integration_contract
    validate_game_read_v2_execution_seed_binding(
        config=engine.config, integration_contract=contract
    )
    mismatched = deepcopy(contract)
    mismatched["execution"]["seed"] = engine.config["seed"] + 1
    _assert_contract_violation(
        lambda: validate_game_read_v2_execution_seed_binding(
            config=engine.config, integration_contract=mismatched
        ),
        message_fragment=(
            "parent M8-v2 execution seed differs from the authoritative config seed"
        ),
    )

    assert engine.reducer.state is not None
    before_state_hash = sha256_json(engine.reducer.state)
    _require(
        before_state_hash == sha256_json(final_state),
        "M8 boundary received a detached final state",
    )
    before_journal_bytes = engine.journal.canonical_bytes()
    before = {
        "config_hash": sha256_json(engine.config),
        "state_hash": before_state_hash,
        "reducer_hash": before_state_hash,
        "journal_bytes": before_journal_bytes,
        "journal_digest": sha256_bytes(before_journal_bytes),
        "head": {
            "sequence": final_events[-1]["sequence"],
            "event_id": final_events[-1]["event_id"],
            "event_hash": final_events[-1]["event_hash"],
        },
    }
    source = source_for(
        config=engine.config, events=final_events, state=final_state
    )
    approved_refs = [
        deepcopy(contract["execution"]["pack_refs"][kind])
        for kind in PACK_KINDS
    ]
    view_scopes = (("public", "public"), ("self", "p003"), ("audit", "all"))
    requests: dict[str, dict[str, Any]] = {}
    snapshot_jobs: list[dict[str, Any]] = []
    for view, scope in view_scopes:
        request = {
            "schema_version": GAME_READ_V2_REQUEST_SCHEMA_VERSION,
            "view": view,
            "actor_scope": scope,
            "authorization": {
                "schema_version": GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION,
                "authorization_id": f"m8-parent-v13-{view}-{scope}-reference",
                "view": view,
                "actor_scope": scope,
                "grant_source": "local-reference-factory-no-production-identity",
            },
            "source": deepcopy(source),
            "approved_pack_refs": deepcopy(approved_refs),
        }
        snapshot_jobs.append(
            {
                "run_id": (
                    f"resident-acceptance:{view}:{scope}:step{final_state['tick']}"
                ),
                "request": request,
            }
        )
        requests[view] = request

    private_p003 = next(
        event
        for event in final_events
        if event.get("scope") == "private"
        and event.get("owner_actor_id") == "p003"
    )
    private_other = next(
        event
        for event in final_events
        if event.get("scope") == "private"
        and event.get("owner_actor_id") not in {None, "p003"}
    )
    detail_jobs = [
        {
            "run_id": "resident-acceptance:self:own-detail",
            "request": requests["self"],
            "evidence_id": private_p003["event_id"],
        },
        {
            "run_id": "resident-acceptance:audit:own-detail",
            "request": requests["audit"],
            "evidence_id": private_p003["event_id"],
        },
        {
            "run_id": "resident-acceptance:audit:other-detail",
            "request": requests["audit"],
            "evidence_id": private_other["event_id"],
        },
    ]
    projection_batch = project_game_read_v2_batch(
        config=engine.config,
        events=final_events,
        state=final_state,
        integration_contract=contract,
        snapshot_jobs=snapshot_jobs,
        evidence_detail_jobs=detail_jobs,
    )
    _require(
        projection_batch.get("source") == source
        and len(projection_batch.get("snapshots", [])) == len(view_scopes)
        and len(projection_batch.get("evidence_details", [])) == len(detail_jobs),
        "M8-v2 projection batch binding/count differs",
    )

    snapshots: dict[str, dict[str, Any]] = {}
    for (view, scope), snapshot in zip(
        view_scopes, projection_batch["snapshots"], strict=True
    ):
        request = requests[view]
        _require(
            validate_game_read_v2_snapshot(snapshot) == snapshot
            and snapshot.get("view") == view
            and snapshot.get("actor_scope") == scope
            and snapshot.get("source") == source
            and snapshot.get("approved_pack_refs") == approved_refs
            and snapshot.get("authorization_id")
            == request["authorization"]["authorization_id"]
            and snapshot.get("as_of_world_step") == final_state["tick"],
            f"M8-v2 {view}/{scope} snapshot binding differs",
        )
        visible_events = [
            event
            for event in final_events
            if event.get("scope") == "world"
            or view == "audit"
            or (
                view == "self"
                and event.get("scope") == "private"
                and event.get("owner_actor_id") == scope
            )
        ]
        visible_counts = Counter(event["evidence_type"] for event in visible_events)
        evidence_index = snapshot["evidence_index"]
        _require(
            evidence_index.get("visible_record_count") == len(visible_events)
            and evidence_index.get("partition_counts")
            == {
                key: visible_counts.get(key, 0)
                for key in (
                    "WORLD/SETTLED FACT",
                    "ACTOR-PRIVATE STATE",
                    "OBSERVATION/CLAIM/BELIEF",
                )
            },
            f"M8-v2 {view}/{scope} evidence index differs from visible events",
        )
        snapshots[view] = snapshot

    actor_ids = set(final_state["actors"])
    public = snapshots["public"]
    self_snapshot = snapshots["self"]
    audit = snapshots["audit"]
    _require(
        all(
            resident["explanation"].get("schema_version")
            == _PUBLIC_EXPLANATION_SCHEMA_VERSION
            for resident in public["residents"]
        )
        and not any(
            account.get("account_kind") == "actor"
            for account in public["world"]["resource_ledger"]
        ),
        "M8-v2 public view leaked actor-private state",
    )
    self_schemas = {
        resident["actor_id"]: resident["explanation"].get("schema_version")
        for resident in self_snapshot["residents"]
    }
    self_ledger_owners = {
        account.get("owner_id")
        for account in self_snapshot["world"]["resource_ledger"]
        if account.get("account_kind") == "actor"
    }
    audit_ledger_owners = {
        account.get("owner_id")
        for account in audit["world"]["resource_ledger"]
        if account.get("account_kind") == "actor"
    }
    _require(
        self_schemas.get("p003") == _SELF_EXPLANATION_SCHEMA_VERSION
        and all(
            schema == _PUBLIC_EXPLANATION_SCHEMA_VERSION
            for actor_id, schema in self_schemas.items()
            if actor_id != "p003"
        )
        and self_ledger_owners == {"p003"}
        and all(
            resident["explanation"].get("schema_version")
            == _AUDIT_EXPLANATION_SCHEMA_VERSION
            for resident in audit["residents"]
        )
        and audit_ledger_owners == actor_ids,
        "M8-v2 self/audit privacy partition differs",
    )
    for snapshot in (self_snapshot, audit):
        for resident in snapshot["residents"]:
            relations = resident["explanation"].get("relations")
            if isinstance(relations, Mapping) and "resident_parent" in final_state:
                _require(
                    relations.get("authorization_effect") == "none",
                    "M8-v2 private relation projection gained write authority",
                )

    detail_args = {
        "config": engine.config,
        "events": final_events,
        "state": final_state,
        "integration_contract": contract,
    }
    _assert_contract_violation(
        lambda: project_game_read_v2_evidence_detail(
            run_id="resident-acceptance:public:private-counterexample",
            request=requests["public"],
            evidence_id=private_p003["event_id"],
            **detail_args,
        ),
        message_fragment="evidence is not visible",
    )
    _assert_contract_violation(
        lambda: project_game_read_v2_evidence_detail(
            run_id="resident-acceptance:self:other-counterexample",
            request=requests["self"],
            evidence_id=private_other["event_id"],
            **detail_args,
        ),
        message_fragment="evidence is not visible",
    )
    self_detail, audit_own, audit_other = projection_batch["evidence_details"]
    _require(
        self_detail["record"].get("schema_version")
        == _SELF_EVIDENCE_SCHEMA_VERSION
        and self_detail["record"].get("owner_actor_id") == "p003"
        and audit_own["record"].get("schema_version")
        == _AUDIT_EVIDENCE_SCHEMA_VERSION
        and audit_own["record"].get("audit_payload")
        == private_p003["payload"]
        and audit_other["record"].get("schema_version")
        == _AUDIT_EVIDENCE_SCHEMA_VERSION
        and audit_other["record"].get("audit_payload")
        == private_other["payload"],
        "M8-v2 evidence detail privacy/audit payload differs",
    )

    expected_recognizers = {
        "relation-reputation": "READ_ONLY_AVAILABLE",
        "threat-contact-evidence": "READ_ONLY_AVAILABLE",
        "coordination-evidence": "READ_ONLY_AVAILABLE",
        "religion": "UNAVAILABLE_NOT_AUTHORIZED",
        "ritual": "READ_ONLY_AVAILABLE",
        "sacred": "UNAVAILABLE_NOT_AUTHORIZED",
        "legitimacy": "READ_ONLY_AVAILABLE",
        "order": "READ_ONLY_AVAILABLE",
    }
    event_by_id = {event["event_id"]: event for event in final_events}
    for snapshot in snapshots.values():
        recognizers = {
            item["recognizer_id"]: item for item in snapshot["recognizers"]
        }
        _require(
            set(recognizers) == set(expected_recognizers),
            "M8-v2 recognizer IDs differ from the frozen read-only set",
        )
        for recognizer_id, expected_status in expected_recognizers.items():
            recognizer = recognizers[recognizer_id]
            _require(
                recognizer.get("status") == expected_status
                and recognizer.get("write_authority") is False
                and all(
                    source_id in event_by_id
                    and event_by_id[source_id].get("scope") == "world"
                    for source_id in recognizer.get("source_event_ids", [])
                ),
                f"M8-v2 recognizer {recognizer_id} status/source/authority differs",
            )

    privacy_boundary = {
        "private_payloads_emitted": False,
        "private_evidence_event_ids_only": True,
        "shared_belief_inferred": False,
    }
    baseline = engine.resident_coordination_read_projection(
        audience_actor_id="p005"
    )
    renamed = engine.resident_coordination_read_projection(
        audience_actor_id="p005",
        label_overrides={
            "local_leadership": "sacred-order-priest-title",
            "local_legitimacy": "renamed-legitimacy",
        },
    )
    disabled = engine.resident_coordination_read_projection(
        audience_actor_id="p005", recognizer_enabled=False
    )
    for projection in (baseline, renamed, disabled):
        _require(
            projection.get("authorization_effect") == "none"
            and projection.get("recognizer_role")
            == "read-only-certificate-recomputation"
            and projection.get("privacy_boundary") == privacy_boundary
            and projection.get("input_integrity", {}).get("read_only_verified")
            is True
            and projection["input_integrity"].get("event_input_hash_before")
            == projection["input_integrity"].get("event_input_hash_after")
            and all(
                certificate.get("authorization_effect") == "none"
                for certificates in projection.get("certificates", {}).values()
                for certificate in certificates
            ),
            "coordination certificate projection is not read-only/private",
        )
    _require(
        set(baseline["certificates"]) == set(renamed["certificates"])
        and all(
            [
                {key: value for key, value in certificate.items() if key != "label"}
                for certificate in baseline["certificates"][certificate_key]
            ]
            == [
                {key: value for key, value in certificate.items() if key != "label"}
                for certificate in renamed["certificates"][certificate_key]
            ]
            for certificate_key in baseline["certificates"]
        )
        and all(
            certificate.get("status") == "INCONCLUSIVE"
            and certificate.get("authorization_effect") == "none"
            for certificates in disabled["certificates"].values()
            for certificate in certificates
        ),
        "coordination labels/recognizer toggle changed certificate authority or findings",
    )

    authorizations = final_state["resident_parent"].get("authorizations")
    _require(
        isinstance(authorizations, Mapping)
        and set(authorizations)
        == {
            "group_actor",
            "leadership_state",
            "legitimacy_score",
            "supernatural_world_fact",
            "war_state",
            "production_deployment",
        }
        and all(value is False for value in authorizations.values())
        and not any(
            key in final_state["resident_coordination"]
            for key in ("groups", "leaders", "memberships")
        )
        and set(final_state["actors"])
        == {f"p{index:03d}" for index in range(8)},
        "parent authority boundary gained excluded group/macro state",
    )
    after_events = engine.journal.export()
    assert engine.reducer.state is not None
    after_state_hash = sha256_json(engine.reducer.state)
    after_journal_bytes = engine.journal.canonical_bytes()
    after = {
        "config_hash": sha256_json(engine.config),
        "state_hash": after_state_hash,
        "reducer_hash": after_state_hash,
        "journal_bytes": after_journal_bytes,
        "journal_digest": sha256_bytes(after_journal_bytes),
        "head": {
            "sequence": after_events[-1]["sequence"],
            "event_id": after_events[-1]["event_id"],
            "event_hash": after_events[-1]["event_hash"],
        },
    }
    _require(before == after, "M8/certificate read projections mutated authority state")
    summary = {
        "views": {
            view: {
                "actor_scope": snapshot["actor_scope"],
                "visible_record_count_u64": snapshot["evidence_index"][
                    "visible_record_count"
                ],
                "partition_counts": deepcopy(
                    snapshot["evidence_index"]["partition_counts"]
                ),
            }
            for view, snapshot in snapshots.items()
        },
        "execution_seed_bound": True,
        "seed_mismatch_failed_closed": True,
        "privacy_exact": True,
        "recognizers_read_only": True,
        "certificate_projection_zero_write": True,
        "authority_boundary_exact": True,
        "source": source,
    }
    return {**summary, "evidence_sha256": sha256_json(summary)}


# @section:acceptance-run-collector - Independent absolute-Step trajectory and replay evidence
def _calibration_hydration_binding(state: Mapping[str, Any]) -> dict[str, Any]:
    """Record the exact base/effective hydration values used by parent-v13."""

    overlay = state["resident_parent"]["calibration_overlay"]
    commitment = overlay["values"]["agency_pack"]
    base_pack = state["resident_agency"]["selected_pack"]
    effective_pack = resolve_resident_parent_effective_agency_pack(
        state["resident_parent"], state["resident_agency"]
    )

    def thresholds(pack: Mapping[str, Any]) -> dict[str, int]:
        values = pack["values"]
        need = next(
            item
            for item in values["need_policy"]["domains"]
            if item["domain"] == "hydration"
        )
        goal = next(
            item
            for item in values["goal_policy"]["targets"]
            if item["domain"] == "hydration"
        )
        return {
            "need_acceptable_min_i64": need["acceptable_min_i64"],
            "goal_minimum_i64": goal["target_condition"]["minimum_i64"],
        }

    base_thresholds = thresholds(base_pack)
    effective_thresholds = thresholds(effective_pack)
    _require(
        overlay.get("status") == "CALIBRATION_ONLY"
        and base_pack.get("status") == "CALIBRATION_ONLY"
        and effective_pack.get("status") == "CALIBRATION_ONLY"
        and commitment.get("base_content_sha256")
        == base_pack.get("content_sha256")
        and commitment.get("effective_content_sha256")
        == effective_pack.get("content_sha256")
        and base_thresholds
        == {"need_acceptable_min_i64": 60, "goal_minimum_i64": 60}
        and effective_thresholds
        == {"need_acceptable_min_i64": 59, "goal_minimum_i64": 59},
        "parent calibration hydration binding differs from Owner authorization",
    )
    basis = {
        "status": "CALIBRATION_ONLY",
        "base_pack_ref": deepcopy(commitment["base_pack_ref"]),
        "base_content_sha256": commitment["base_content_sha256"],
        "effective_pack_ref": deepcopy(commitment["effective_pack_ref"]),
        "effective_content_sha256": commitment["effective_content_sha256"],
        "base_hydration": base_thresholds,
        "effective_hydration": effective_thresholds,
    }
    return {**basis, "binding_sha256": sha256_json(basis)}


def _collect_run(
    *,
    mode: str,
    max_step: int,
    verify_same_seed: bool,
    authorize_holdout: bool,
) -> dict[str, Any]:
    _require(mode in {CALIBRATION_MODE, HOLDOUT_MODE}, "audit mode is unknown")
    _require(
        isinstance(max_step, int)
        and not isinstance(max_step, bool)
        and SNAPSHOT_RESUME_STEP <= max_step <= 200,
        "audit max_step must be between 12 and 200",
    )

    fixture = create_resident_parent_joint_fixture(
        mode=mode, authorize_holdout=authorize_holdout
    )
    direct = fixture.engine
    bootstrap_step = direct.current_tick
    _require(
        bootstrap_step <= SNAPSHOT_RESUME_STEP,
        "parent bootstrap is later than the frozen snapshot-resume step",
    )
    initial_events = direct.journal.export()
    calibration_binding = (
        _calibration_hydration_binding(direct.state)
        if mode == CALIBRATION_MODE
        else None
    )
    initial_totals = _initial_resource_totals(initial_events)
    domain_resources = _domain_resource_index(direct.state)
    shadow, conservation_residuals_by_step = (
        _replay_bootstrap_with_step_conservation(
            initial_events, initial_totals=initial_totals
        )
    )
    _require(
        shadow.state == direct.state,
        "bootstrap event replay differs from the parent fixture state",
    )
    m7b_bootstrap = _validate_m7b_bootstrap(
        initial_events, bootstrap_step=bootstrap_step, mode=mode
    )
    bootstrap_p000_step_one_exact = _validate_bootstrap_p000_step_one(
        initial_events, direct.state
    )
    shadow_event_count = len(initial_events)
    event_by_id = {event["event_id"]: event for event in initial_events}

    actor_ids = sorted(direct.state["actors"])
    _require(
        actor_ids == [f"p{index:03d}" for index in range(OWNER_EXPECTED_ACTOR_COUNT)],
        "acceptance audit actor IDs differ from p000-p007",
    )
    previous_signature: dict[str, str | None] = {
        actor_id: (
            None
            if (
                prior := _latest(
                    initial_events, kind="action_settled", actor_id=actor_id
                )
            )
            is None
            else prior.get("payload", {}).get("candidate_signature")
        )
        for actor_id in actor_ids
    }
    actor_step_records: dict[str, list[dict[str, Any]]] = {
        actor_id: [] for actor_id in actor_ids
    }
    active_goal_actor_steps = 0
    no_candidate_actor_steps = 0
    urgent_goal_paused_need_steps = 0
    lethal_relevant_actor_steps = 0
    lethal_relevant_no_candidate_actor_steps = 0
    resource_opportunities = 0
    resource_unused = 0
    lethal_resource_opportunities = 0
    lethal_resource_unused = 0
    resource_unused_rows: list[dict[str, Any]] = []
    deferred_basic_care_credit_rows: list[dict[str, Any]] = []
    pending_basic_care_preparations: dict[str, dict[str, Any]] = {}
    credited_unused_row_hashes: set[str] = set()
    credited_transfer_event_ids: set[str] = set()
    settled_actor_steps = 0
    non_exempt_repeated_actor_steps = 0
    operation_families: dict[str, set[str]] = {
        actor_id: set() for actor_id in actor_ids
    }
    operation_counts: dict[str, Counter[str]] = {
        actor_id: Counter() for actor_id in actor_ids
    }
    remain_and_rest_actor_steps = 0
    social_actor_steps = 0
    social_actors: set[str] = set()
    social_domains: set[str] = set()
    learning_actor_steps = 0
    learning_actors: set[str] = set()
    max_abs_conservation_residual = max(
        (
            row["max_abs_delta_u64"]
            for row in conservation_residuals_by_step
        ),
        default=0,
    )
    lineage_steps_checked = bootstrap_step

    configured_emergency_horizon = resolve_resident_parent_effective_agency_pack(
        direct.state["resident_parent"], direct.state["resident_agency"]
    )["values"]["goal_policy"]["emergency_horizon_ticks"]
    _require(
        configured_emergency_horizon == FROZEN_LETHAL_HORIZON_TICKS,
        "parent config lethal horizon drifted from the Owner-frozen value 3",
    )

    def collect_step(
        engine: EcosystemEngine,
        *,
        before_state: Mapping[str, Any],
        step_events: Sequence[Mapping[str, Any]],
    ) -> None:
        nonlocal active_goal_actor_steps
        nonlocal no_candidate_actor_steps
        nonlocal urgent_goal_paused_need_steps
        nonlocal lethal_relevant_actor_steps
        nonlocal lethal_relevant_no_candidate_actor_steps
        nonlocal resource_opportunities
        nonlocal resource_unused
        nonlocal lethal_resource_opportunities
        nonlocal lethal_resource_unused
        nonlocal settled_actor_steps
        nonlocal non_exempt_repeated_actor_steps
        nonlocal remain_and_rest_actor_steps
        nonlocal social_actor_steps
        nonlocal learning_actor_steps
        nonlocal max_abs_conservation_residual

        assert engine.reducer.state is not None
        state = engine.reducer.state
        tick = engine.current_tick
        conservation_row = _conservation_row(
            state=state,
            initial_totals=initial_totals,
            world_step=tick,
        )
        _require(
            conservation_residuals_by_step[-1]["world_step"] == tick - 1,
            "post-bootstrap conservation steps are not contiguous",
        )
        step_max = conservation_row["max_abs_delta_u64"]
        max_abs_conservation_residual = max(
            max_abs_conservation_residual, step_max
        )
        conservation_residuals_by_step.append(conservation_row)

        time_event = _exact_one_event(
            step_events, kind="time_advanced", actor_id="system:clock", tick=tick
        )
        resolver_event = _exact_one_event(
            step_events,
            kind="world_step_resolved",
            actor_id="system:scheduler",
            tick=tick,
        )
        eligible_before = sorted(
            actor_id
            for actor_id in actor_ids
            if before_state["actors"][actor_id]["alive"]
        )
        resolver_payload = resolver_event["payload"]
        _require(
            resolver_payload.get("world_step") == tick
            and resolver_payload.get("eligible_actor_ids") == eligible_before,
            f"World Step {tick} resolver eligibility differs from alive-at-start actors",
        )
        attempts = sorted(
            _matching_events(step_events, kind="action_attempted", tick=tick),
            key=lambda event: event["actor_id"],
        )
        _require(
            [event["actor_id"] for event in attempts] == eligible_before
            and resolver_payload.get("attempt_event_ids")
            == [event["event_id"] for event in attempts]
            and resolver_event.get("parent_event_ids")
            == [time_event["event_id"], *[event["event_id"] for event in attempts]],
            f"World Step {tick} resolver attempt set/parents differ",
        )
        exact_records = {
            actor_id: _validate_actor_step_chain(
                actor_id=actor_id,
                tick=tick,
                before_state=before_state,
                after_state=state,
                step_events=step_events,
                time_event=time_event,
                resolver_event=resolver_event,
                all_events_by_id=event_by_id,
            )
            for actor_id in eligible_before
        }
        for actor_id, record in exact_records.items():
            actor_step_records[actor_id].append(record)

        for actor_id in actor_ids:
            actor = state["actors"][actor_id]
            agency = state["resident_agency"]["actors"][actor_id]
            if actor_id not in exact_records:
                _require(
                    not before_state["actors"][actor_id]["alive"],
                    f"World Step {tick} omitted a live actor decision chain",
                )
                continue
            record = exact_records[actor_id]
            active_goal = _active_goal(agency)
            settled = event_by_id[
                record["event_ids"]["action_settled"]
            ]
            selected = event_by_id[
                record["event_ids"]["candidate_selected"]
            ]
            generated = event_by_id[
                record["event_ids"]["candidates_generated"]
            ]
            feasibility = event_by_id[
                record["event_ids"]["candidate_feasibility_assessed"]
            ]
            learning_sources = [
                event
                for event in step_events
                if event.get("kind") == "resident_learning_source_recorded"
                and event.get("actor_id") == actor_id
                and event.get("tick") == tick
            ]
            if learning_sources:
                learning_actor_steps += 1
                learning_actors.add(actor_id)

            settled_actor_steps += 1
            payload = settled["payload"]
            signature = payload.get("candidate_signature")
            operation = payload.get("operation")
            _require(
                isinstance(signature, str) and isinstance(operation, str),
                f"World Step {tick} {actor_id} settlement lacks signature/operation",
            )
            operation_families[actor_id].add(operation)
            operation_counts[actor_id][operation] += 1
            if operation in {"remain", "rest", "rest_body"}:
                remain_and_rest_actor_steps += 1
            assessments = feasibility["payload"]["assessments"]
            candidates = generated["payload"]["candidates"]
            candidate_signatures = [
                candidate["signature"] for candidate in candidates
            ]
            if (
                signature == previous_signature[actor_id]
                and not _has_named_blocked_repeat_exemption(
                    candidate_signatures=candidate_signatures,
                    assessments=assessments,
                    selected_signature=signature,
                    active_goal_present=active_goal is not None,
                )
            ):
                non_exempt_repeated_actor_steps += 1
            previous_signature[actor_id] = signature

            if operation in _SOCIAL_OPERATIONS:
                spec = payload.get("physical_commitment", {})
                target = spec.get("target_actor_id")
                canonical_domain = _canonical_social_domain(operation, spec)
                _require(
                    canonical_domain is not None,
                    f"social operation {operation} lacks a canonical domain",
                )
                if isinstance(target, str) and target != actor_id:
                    social_actor_steps += 1
                    social_actors.add(actor_id)
                    social_domains.add(canonical_domain)

            origins = (
                {}
                if generated is None
                else generated["payload"].get("agency_candidate_origins", {})
            )
            assessments = (
                {}
                if feasibility is None
                else feasibility["payload"].get("assessments", {})
            )
            candidate_commitments = (
                {}
                if generated is None
                else generated["payload"].get("candidate_physical_commitments", {})
            )
            prior_preparation = pending_basic_care_preparations.pop(
                actor_id, None
            )
            if prior_preparation is not None:
                credit_row = _complete_deferred_basic_care_credit(
                    preparation=prior_preparation,
                    tick=tick,
                    generated=generated,
                    feasibility=feasibility,
                    selected=selected,
                    settled=settled,
                    step_events=step_events,
                )
                if credit_row is not None:
                    unused_row_hash = credit_row["raw_unused_row_sha256"]
                    transfer_event_id = credit_row[
                        "resource_transfer_event_id"
                    ]
                    _require(
                        unused_row_hash not in credited_unused_row_hashes
                        and transfer_event_id
                        not in credited_transfer_event_ids
                        and resource_unused > 0,
                        "deferred basic-care credit reuses evidence",
                    )
                    credited_unused_row_hashes.add(unused_row_hash)
                    credited_transfer_event_ids.add(transfer_event_id)
                    deferred_basic_care_credit_rows.append(credit_row)
                    resource_unused -= 1
                    if prior_preparation["lethal"]:
                        _require(
                            lethal_resource_unused > 0,
                            "lethal deferred basic-care credit underflowed",
                        )
                        lethal_resource_unused -= 1

            if not actor["alive"]:
                continue
            selection_sequence = (
                selected["sequence"]
                if selected is not None
                else max(
                    (event["sequence"] for event in step_events),
                    default=0,
                )
                + 1
            )
            balances_at_selection = _account_balances_at_selection(
                before_state=before_state,
                step_events=step_events,
                account_id=actor["account_id"],
                selection_sequence=selection_sequence,
            )
            candidates = (
                [] if generated is None else generated["payload"].get("candidates", [])
            )

            def has_startable_for(goal: Mapping[str, Any]) -> bool:
                return any(
                    signature != "remain:observe-local"
                    and _candidate_matches_active_goal(
                        signature=signature,
                        goal=goal,
                        origins=origins,
                        commitments=candidate_commitments,
                    )
                    and assessments.get(signature, {}).get("status") == "startable"
                    for signature in origins
                )

            def has_local_reachable_resource_for(
                goal: Mapping[str, Any], resources: set[str]
            ) -> bool:
                return any(
                    isinstance(candidate.get("signature"), str)
                    and candidate_commitments.get(candidate["signature"], {}).get(
                        "operation"
                    )
                    in {"gather_resource", "take_resource"}
                    and candidate_commitments.get(candidate["signature"], {}).get(
                        "resource"
                    )
                    in resources
                    and _candidate_matches_active_goal(
                        signature=candidate["signature"],
                        goal=goal,
                        origins=origins,
                        commitments=candidate_commitments,
                    )
                    and assessments.get(candidate["signature"], {}).get("status")
                    == "startable"
                    for candidate in candidates
                )

            if active_goal is not None:
                active_goal_actor_steps += 1
                has_startable = has_startable_for(active_goal)
                if not has_startable:
                    no_candidate_actor_steps += 1

            for need in agency["need_signals"]:
                horizon = need.get("estimated_time_to_harm")
                domain = need.get("domain")
                if not isinstance(domain, str):
                    continue
                active_domain_goal = next(
                    (
                        goal
                        for goal in agency["goals"]
                        if goal.get("domain") == domain
                        and goal.get("status") == "active"
                    ),
                    None,
                )
                lethal = bool(
                    isinstance(horizon, int)
                    and not isinstance(horizon, bool)
                    and horizon <= FROZEN_LETHAL_HORIZON_TICKS
                )
                if lethal and active_domain_goal is None:
                    urgent_goal_paused_need_steps += 1
                paired_goal = active_domain_goal or next(
                    (
                        goal
                        for goal in agency["goals"]
                        if goal.get("domain") == domain
                        and goal.get("status") == "paused"
                    ),
                    {
                        "goal_id": f"missing-urgent-goal:{actor_id}:{domain}:{tick}",
                        "domain": domain,
                    },
                )
                resources = domain_resources.get(domain, set())
                has_resource_at_selection = any(
                    balances_at_selection.get(resource, 0) > 0
                    for resource in resources
                )
                completed_uses_resource = _completed_uses_resource(
                    selected,
                    settled,
                    step_events,
                    resources,
                    actor_id=actor_id,
                    source_account_id=actor["account_id"],
                    goal=paired_goal,
                    origins=origins,
                    commitments=candidate_commitments,
                )
                has_local_reachable_resource = has_local_reachable_resource_for(
                    paired_goal, resources
                )
                if resources and has_resource_at_selection:
                    resource_opportunities += 1
                    if not completed_uses_resource:
                        resource_unused += 1
                        unused_row = _resource_unused_evidence_row(
                            actor_id=actor_id,
                            tick=tick,
                            goal={
                                **deepcopy(dict(paired_goal)),
                                "estimated_time_to_harm": horizon,
                            },
                            resources=resources,
                            balances_at_selection=balances_at_selection,
                            lethal=lethal,
                            generated=generated,
                            feasibility=feasibility,
                            selected=selected,
                            settled=settled,
                        )
                        resource_unused_rows.append(unused_row)
                        if domain == "injury" and "basic_care" in resources:
                            preparation = (
                                _qualified_deferred_basic_care_preparation(
                                    actor_id=actor_id,
                                    tick=tick,
                                    account_id=actor["account_id"],
                                    held_basic_care_u64=balances_at_selection.get(
                                        "basic_care", 0
                                    ),
                                    raw_unused_row_sha256=unused_row[
                                        "row_sha256"
                                    ],
                                    lethal=lethal,
                                    goal=paired_goal,
                                    generated=generated,
                                    feasibility=feasibility,
                                    selected=selected,
                                    settled=settled,
                                )
                            )
                            if preparation is not None:
                                _require(
                                    actor_id
                                    not in pending_basic_care_preparations,
                                    "actor has overlapping deferred basic-care preparations",
                                )
                                pending_basic_care_preparations[
                                    actor_id
                                ] = preparation
                if not lethal:
                    continue
                if resources and has_resource_at_selection:
                    lethal_resource_opportunities += 1
                    if not completed_uses_resource:
                        lethal_resource_unused += 1
                if resources and (
                    has_resource_at_selection or has_local_reachable_resource
                ):
                    lethal_relevant_actor_steps += 1
                    if not has_startable_for(paired_goal):
                        lethal_relevant_no_candidate_actor_steps += 1

    def advance_once(engine: EcosystemEngine) -> list[dict[str, Any]]:
        nonlocal shadow_event_count
        nonlocal lineage_steps_checked
        assert engine.reducer.state is not None
        before_state = _capture_before_step_audit_state(engine.reducer.state)
        engine._advance_in_place(
            1, snapshot_interval=100, capture_snapshots=False
        )
        step_events = engine.journal.export_from(shadow_event_count)
        for event in step_events:
            shadow.apply(event)
            event_by_id[event["event_id"]] = event
        shadow_event_count += len(step_events)
        _require(
            shadow.state == engine.reducer.state,
            f"event-to-state lineage drifted at World Step {engine.current_tick}",
        )
        lineage_steps_checked += 1
        collect_step(
            engine,
            before_state=before_state,
            step_events=step_events,
        )
        return step_events

    while (
        direct.current_tick < SNAPSHOT_RESUME_STEP
        and direct.reducer.state is not None
        and not _all_dead(direct.reducer.state)
    ):
        advance_once(direct)
    _require(
        direct.current_tick == SNAPSHOT_RESUME_STEP,
        "parent run terminated before the frozen Step 12 snapshot",
    )
    snapshot = direct.capture_snapshot()
    snapshot_events = direct.journal.export()
    verified_reducer = StateReducer.from_verified_snapshot(
        snapshot["state"],
        sequence=snapshot["sequence"],
        prior_events=snapshot_events,
    )
    _require(
        verified_reducer.snapshot_hash() == snapshot["state_hash"]
        and verified_reducer.snapshot() == direct.state,
        "Step 12 verified snapshot differs from the authoritative engine",
    )
    resumed = _engine_from_verified_snapshot(
        config=direct.config,
        snapshot=snapshot,
        prior_events=snapshot_events,
    )
    _require(
        resumed.state == direct.state
        and resumed.journal.canonical_bytes() == direct.journal.canonical_bytes(),
        "Step 12 snapshot-backed resume differs before continuation",
    )

    while (
        direct.current_tick < max_step
        and direct.reducer.state is not None
        and not _all_dead(direct.reducer.state)
    ):
        direct_step_events = advance_once(direct)
        resumed_event_count = len(resumed.journal)
        resumed._advance_in_place(
            1, snapshot_interval=100, capture_snapshots=False
        )
        resumed_step_events = resumed.journal.export_from(resumed_event_count)
        _require(
            resumed_step_events == direct_step_events
            and resumed.reducer.state == direct.reducer.state,
            f"Step 12 resumed trajectory drifted at World Step {direct.current_tick}",
        )

    _require(
        resumed.reducer.state == direct.reducer.state
        and resumed.journal.canonical_bytes() == direct.journal.canonical_bytes(),
        "Step 12 snapshot-backed final continuation differs",
    )

    final_events = direct.journal.export()
    max_identical_failure, max_rejection_streak = _failure_streak_metrics(
        final_events, actor_ids
    )
    final_replay = EcosystemEngine.from_events(direct.config, final_events)
    _require(
        final_replay.reducer.state == direct.reducer.state
        and final_replay.journal.canonical_bytes()
        == direct.journal.canonical_bytes(),
        "final event replay differs from the authoritative run",
    )

    same_seed_exact: bool | None = None
    if verify_same_seed:
        repeat = create_resident_parent_joint_fixture(
            mode=mode, authorize_holdout=authorize_holdout
        ).engine
        repeat._advance_in_place(
            direct.current_tick - repeat.current_tick,
            snapshot_interval=100,
            capture_snapshots=False,
        )
        same_seed_exact = bool(
            repeat.config == direct.config
            and repeat.reducer.state == direct.reducer.state
            and repeat.journal.canonical_bytes()
            == direct.journal.canonical_bytes()
        )
        _require(same_seed_exact, "same-seed independent parent run drifted")

    final_state = direct.state
    m8_read_boundary = _validate_m8_and_read_only_boundaries(
        fixture=fixture,
        engine=direct,
        final_events=final_events,
        final_state=final_state,
    )
    final_totals = _current_resource_totals(final_state)
    final_residuals = _resource_residuals(initial_totals, final_totals)
    deaths = {
        actor_id: {
            "death_tick": final_state["actors"][actor_id].get("death_tick"),
            "death_reason": final_state["actors"][actor_id].get("death_reason"),
        }
        for actor_id in actor_ids
        if not final_state["actors"][actor_id]["alive"]
    }
    union_operations = sorted(
        set().union(*(families for families in operation_families.values()))
    )
    age_boundary_exact = _adult_boundary_exact(final_state)
    actor_step_records_exact = True
    for actor_id in actor_ids:
        records = actor_step_records[actor_id]
        terminal_actor_step = (
            final_state["actors"][actor_id].get("death_tick")
            or direct.current_tick
        )
        expected_steps = list(range(bootstrap_step + 1, terminal_actor_step + 1))
        if [record.get("world_step") for record in records] != expected_steps:
            actor_step_records_exact = False
            break
        for record in records:
            without_hash = {
                key: deepcopy(value)
                for key, value in record.items()
                if key != "record_sha256"
            }
            if not (
                record.get("actor_id") == actor_id
                and record.get("record_sha256") == sha256_json(without_hash)
                and set(record.get("event_ids", {})) == set(_ACTOR_STEP_KINDS)
                and all(
                    isinstance(event_id, str)
                    for event_id in record.get("event_ids", {}).values()
                )
                and set(record.get("component_hashes", {}))
                == {
                    "body",
                    "inventory",
                    "needs",
                    "goals",
                    "knowledge",
                    "candidates",
                    "settlement",
                    "learning",
                    "relations",
                    "death",
                }
                and all(
                    isinstance(value, str) and len(value) == 64
                    for value in record.get("component_hashes", {}).values()
                )
            ):
                actor_step_records_exact = False
                break
        if not actor_step_records_exact:
            break
    raw_unused_row_hashes = [
        row["row_sha256"] for row in resource_unused_rows
    ]
    _require(
        len(raw_unused_row_hashes) == len(set(raw_unused_row_hashes))
        and credited_unused_row_hashes.issubset(set(raw_unused_row_hashes))
        and len(deferred_basic_care_credit_rows)
        == len(credited_unused_row_hashes)
        == len(credited_transfer_event_ids),
        "deferred basic-care evidence rows are not one-to-one",
    )
    remaining_resource_unused_rows = [
        row
        for row in resource_unused_rows
        if row["row_sha256"] not in credited_unused_row_hashes
    ]
    _require(
        resource_unused == len(remaining_resource_unused_rows)
        and lethal_resource_unused
        == sum(bool(row["lethal"]) for row in remaining_resource_unused_rows),
        "resource-unused counters differ from exact evidence rows",
    )
    _require(
        settled_actor_steps
        == sum(len(records) for records in actor_step_records.values()),
        "settled actor-step metric differs from exact actor-step records",
    )
    metrics = {
        "survivors_u64": sum(
            1 for actor in final_state["actors"].values() if actor["alive"]
        ),
        "deaths_u64": len(deaths),
        "deaths": deaths,
        "max_identical_failure_streak_u64": max_identical_failure,
        "max_rejection_streak_u64": max_rejection_streak,
        "failure_streak_scope": "all-parent-action-settlements-including-bootstrap",
        "active_goal_actor_steps_u64": active_goal_actor_steps,
        "need_no_candidate_actor_steps_u64": no_candidate_actor_steps,
        "need_no_candidate_rate": (
            0.0
            if active_goal_actor_steps == 0
            else no_candidate_actor_steps / active_goal_actor_steps
        ),
        "urgent_goal_paused_need_steps_u64": urgent_goal_paused_need_steps,
        "frozen_lethal_horizon_ticks_u64": FROZEN_LETHAL_HORIZON_TICKS,
        "configured_emergency_horizon_ticks_u64": configured_emergency_horizon,
        "lethal_relevant_actor_steps_u64": lethal_relevant_actor_steps,
        "lethal_relevant_no_candidate_actor_steps_u64": (
            lethal_relevant_no_candidate_actor_steps
        ),
        "resource_in_hand_opportunities_u64": resource_opportunities,
        "resource_in_hand_unused_policy_version": (
            DEFERRED_BASIC_CARE_POLICY_VERSION
        ),
        "resource_in_hand_raw_unused_u64": len(resource_unused_rows),
        "resource_in_hand_deferred_basic_care_credits_u64": len(
            deferred_basic_care_credit_rows
        ),
        "resource_in_hand_unused_u64": resource_unused,
        "resource_in_hand_unused_rate": (
            0.0
            if resource_opportunities == 0
            else resource_unused / resource_opportunities
        ),
        "resource_in_hand_raw_unused_rows": resource_unused_rows,
        "resource_in_hand_deferred_basic_care_credit_rows": (
            deferred_basic_care_credit_rows
        ),
        "resource_in_hand_remaining_unused_rows": (
            remaining_resource_unused_rows
        ),
        "lethal_resource_opportunities_u64": lethal_resource_opportunities,
        "lethal_resource_raw_unused_u64": sum(
            bool(row["lethal"]) for row in resource_unused_rows
        ),
        "lethal_resource_deferred_basic_care_credits_u64": sum(
            bool(row["lethal"])
            for row in deferred_basic_care_credit_rows
        ),
        "lethal_resource_unused_u64": lethal_resource_unused,
        "conservation_max_abs_residual_u64": max_abs_conservation_residual,
        "final_resource_residuals": final_residuals,
        "settled_actor_steps_u64": settled_actor_steps,
        "operation_families": union_operations,
        "operation_family_count_u64": len(union_operations),
        "operation_families_by_actor": {
            actor_id: sorted(families)
            for actor_id, families in operation_families.items()
        },
        "operation_family_counts_by_actor": {
            actor_id: len(families)
            for actor_id, families in operation_families.items()
        },
        "operation_counts_by_actor": {
            actor_id: dict(sorted(counts.items()))
            for actor_id, counts in operation_counts.items()
        },
        "remain_and_rest_actor_steps_u64": remain_and_rest_actor_steps,
        "remain_and_rest_rate": (
            0.0
            if settled_actor_steps == 0
            else remain_and_rest_actor_steps / settled_actor_steps
        ),
        "non_exempt_repeated_actor_steps_u64": non_exempt_repeated_actor_steps,
        "non_exempt_repeated_rate": (
            0.0
            if settled_actor_steps == 0
            else non_exempt_repeated_actor_steps / settled_actor_steps
        ),
        "social_actor_steps_u64": social_actor_steps,
        "social_actor_step_rate": (
            0.0
            if settled_actor_steps == 0
            else social_actor_steps / settled_actor_steps
        ),
        "social_actor_ids": sorted(social_actors),
        "social_domains": sorted(social_domains),
        "learning_actor_steps_u64": learning_actor_steps,
        "learning_actor_step_rate": (
            0.0
            if settled_actor_steps == 0
            else learning_actor_steps / settled_actor_steps
        ),
        "learning_actor_ids": sorted(learning_actors),
    }
    source = {
        "config_hash": sha256_json(direct.config),
        "head_sequence": final_events[-1]["sequence"],
        "head_event_id": final_events[-1]["event_id"],
        "head_event_hash": final_events[-1]["event_hash"],
        "state_hash": sha256_json(final_state),
    }
    report = {
        "schema_version": RESIDENT_PARENT_ACCEPTANCE_AUDIT_SCHEMA_VERSION,
        "status": MEASUREMENT_STATUS,
        "mode": mode,
        "requested_max_step": max_step,
        "bootstrap_step": bootstrap_step,
        "terminal_step": direct.current_tick,
        "terminal_reason": (
            "all_residents_dead" if _all_dead(final_state) else "requested_step_reached"
        ),
        "thresholds_applied": False,
        "holdout_accessed": mode == HOLDOUT_MODE,
        "calibration_binding": calibration_binding,
        "source": source,
        "checks": {
            "step_12_verified_snapshot_exact": True,
            "step_12_snapshot_backed_resume_exact": True,
            "step_12_resumed_trajectory_exact": True,
            "final_event_replay_exact": True,
            "event_to_state_lineage_exact": True,
            "lineage_steps_checked_u64": lineage_steps_checked,
            "same_seed_independent_exact": same_seed_exact,
            "age_boundary_exact": age_boundary_exact,
            "bootstrap_p000_step_1_consume_exact": (
                bootstrap_p000_step_one_exact
            ),
            "actor_step_records_exact": actor_step_records_exact,
            "m7b_bootstrap_exact": True,
            "m8_privacy_authority_zero_write_exact": True,
            "calibration_binding_exact": mode != CALIBRATION_MODE
            or calibration_binding is not None,
            "deferred_basic_care_credit_rows_exact": True,
        },
        "metrics": metrics,
        "conservation_by_step": conservation_residuals_by_step,
        "m7b_bootstrap": m7b_bootstrap,
        "m8_read_boundary": m8_read_boundary,
        "actor_steps": actor_step_records,
        "actors": {
            actor_id: _actor_audit_record(
                state=final_state,
                events=final_events,
                actor_id=actor_id,
            )
            for actor_id in actor_ids
        },
    }
    report_sha256 = sha256_json(report)
    collected = _CollectedAuditReport(
        {**report, "report_sha256": report_sha256}
    )
    collected.collector_report_sha256 = report_sha256
    return collected


# @section:acceptance-owner-gate - Frozen quantitative and exact-contract verdict
def _is_sha256(value: Any) -> bool:
    return bool(
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _validate_owner_calibration_binding(report: Mapping[str, Any]) -> None:
    binding = report.get("calibration_binding")
    _require(
        isinstance(binding, Mapping)
        and set(binding)
        == {
            "status",
            "base_pack_ref",
            "base_content_sha256",
            "effective_pack_ref",
            "effective_content_sha256",
            "base_hydration",
            "effective_hydration",
            "binding_sha256",
        },
        "Owner report calibration binding fields are invalid",
    )
    without_hash = {
        key: deepcopy(value)
        for key, value in binding.items()
        if key != "binding_sha256"
    }
    _require(
        binding.get("status") == "CALIBRATION_ONLY"
        and _is_sha256(binding.get("base_content_sha256"))
        and _is_sha256(binding.get("effective_content_sha256"))
        and binding.get("base_hydration")
        == {"need_acceptable_min_i64": 60, "goal_minimum_i64": 60}
        and binding.get("effective_hydration")
        == {"need_acceptable_min_i64": 59, "goal_minimum_i64": 59}
        and binding.get("binding_sha256") == sha256_json(without_hash)
        and report.get("checks", {}).get("calibration_binding_exact") is True,
        "Owner report hydration calibration binding is not exact",
    )


def _validate_owner_resource_usage_evidence(
    report: Mapping[str, Any], expected_actor_ids: Sequence[str]
) -> None:
    """Recompute raw, credited, and remaining resource-use evidence rows."""

    metrics = report.get("metrics", {})
    raw_rows = metrics.get("resource_in_hand_raw_unused_rows")
    credit_rows = metrics.get(
        "resource_in_hand_deferred_basic_care_credit_rows"
    )
    remaining_rows = metrics.get("resource_in_hand_remaining_unused_rows")
    _require(
        metrics.get("resource_in_hand_unused_policy_version")
        == DEFERRED_BASIC_CARE_POLICY_VERSION
        and isinstance(raw_rows, list)
        and isinstance(credit_rows, list)
        and isinstance(remaining_rows, list)
        and report.get("checks", {}).get(
            "deferred_basic_care_credit_rows_exact"
        )
        is True,
        "Owner resource-use evidence envelope is invalid",
    )
    actor_steps = report.get("actor_steps", {})
    raw_by_hash: dict[str, Mapping[str, Any]] = {}
    for row in raw_rows:
        _require(isinstance(row, Mapping), "resource-unused row is invalid")
        row_hash = row.get("row_sha256")
        without_hash = {
            key: deepcopy(value)
            for key, value in row.items()
            if key != "row_sha256"
        }
        actor_id = row.get("actor_id")
        world_step = row.get("world_step")
        _require(
            _is_sha256(row_hash)
            and row_hash == sha256_json(without_hash)
            and row_hash not in raw_by_hash
            and actor_id in expected_actor_ids
            and isinstance(world_step, int)
            and not isinstance(world_step, bool)
            and bool(row.get("held_balances_at_selection"))
            and all(
                isinstance(amount, int)
                and not isinstance(amount, bool)
                and amount > 0
                for amount in row["held_balances_at_selection"].values()
            ),
            "resource-unused row hash or source fields are invalid",
        )
        matching_actor_steps = [
            item
            for item in actor_steps.get(actor_id, [])
            if item.get("world_step") == world_step
        ]
        _require(
            len(matching_actor_steps) == 1
            and matching_actor_steps[0]["event_ids"]["candidates_generated"]
            == row.get("generated_event_id")
            and matching_actor_steps[0]["event_ids"]
            ["candidate_feasibility_assessed"]
            == row.get("feasibility_event_id")
            and matching_actor_steps[0]["event_ids"]["candidate_selected"]
            == row.get("selected_event_id")
            and matching_actor_steps[0]["event_ids"]["action_settled"]
            == row.get("settlement_event_id"),
            "resource-unused row differs from its exact actor-step chain",
        )
        raw_by_hash[row_hash] = row

    preparation_fields = {
        "actor_id",
        "goal_id",
        "resource",
        "source_account_id",
        "held_basic_care_u64",
        "raw_unused_row_sha256",
        "lethal",
        "rest_step",
        "care_signature",
        "rest_signature",
        "rest_origin_reason",
        "care_blocker_codes",
        "rest_generated_event_id",
        "rest_feasibility_event_id",
        "rest_selected_event_id",
        "rest_settlement_event_id",
    }
    credited_hashes: set[str] = set()
    transfer_ids: set[str] = set()
    for row in credit_rows:
        _require(isinstance(row, Mapping), "deferred basic-care row is invalid")
        row_without_hash = {
            key: deepcopy(value)
            for key, value in row.items()
            if key != "row_sha256"
        }
        preparation_basis = {
            key: deepcopy(row[key]) for key in preparation_fields
        }
        commitment = row.get("care_commitment", {})
        raw_hash = row.get("raw_unused_row_sha256")
        transfer_id = row.get("resource_transfer_event_id")
        actor_id = row.get("actor_id")
        rest_step = row.get("rest_step")
        care_step = row.get("care_step")
        _require(
            row.get("row_sha256") == sha256_json(row_without_hash)
            and row.get("preparation_sha256")
            == sha256_json(preparation_basis)
            and raw_hash in raw_by_hash
            and raw_hash not in credited_hashes
            and isinstance(transfer_id, str)
            and transfer_id not in transfer_ids
            and actor_id in expected_actor_ids
            and care_step == rest_step + 1
            and row.get("resource") == "basic_care"
            and row.get("source_account_id") == f"acct:{actor_id}"
            and row.get("held_basic_care_u64", 0) > 0
            and row.get("rest_origin_reason")
            == "source-backed-body-recovery-prerequisite"
            and row.get("care_blocker_codes")
            == ["known_prior_rest_unmet"]
            and commitment.get("operation") == "consume_resource"
            and commitment.get("resource") == "basic_care"
            and commitment.get("source_account_id") == f"acct:{actor_id}"
            and commitment.get("destination_account_id") == "sink:consumed"
            and commitment.get("target_actor_id") == actor_id
            and commitment.get("amount") == 1
            and row.get("care_settlement_status") == "COMPLETED"
            and row.get("transfer_parent_event_ids")
            == [row.get("care_settlement_event_id")]
            and row.get("transfer_scope") == "world"
            and row.get("transfer_amount_u64") == 1
            and all(
                isinstance(row.get(field), int)
                and not isinstance(row.get(field), bool)
                for field in (
                    "transfer_source_before_u64",
                    "transfer_source_after_u64",
                    "transfer_destination_before_u64",
                    "transfer_destination_after_u64",
                )
            )
            and row.get("transfer_source_after_u64")
            == row.get("transfer_source_before_u64") - 1
            and row.get("transfer_destination_after_u64")
            == row.get("transfer_destination_before_u64") + 1,
            "deferred basic-care credit row is not an exact two-step chain",
        )
        rest_records = [
            item
            for item in actor_steps[actor_id]
            if item.get("world_step") == rest_step
        ]
        care_records = [
            item
            for item in actor_steps[actor_id]
            if item.get("world_step") == care_step
        ]
        _require(
            len(rest_records) == len(care_records) == 1
            and rest_records[0]["event_ids"]["candidates_generated"]
            == row.get("rest_generated_event_id")
            and rest_records[0]["event_ids"]["candidate_feasibility_assessed"]
            == row.get("rest_feasibility_event_id")
            and rest_records[0]["event_ids"]["candidate_selected"]
            == row.get("rest_selected_event_id")
            and rest_records[0]["event_ids"]["action_settled"]
            == row.get("rest_settlement_event_id")
            and care_records[0]["event_ids"]["candidates_generated"]
            == row.get("care_generated_event_id")
            and care_records[0]["event_ids"]["candidate_feasibility_assessed"]
            == row.get("care_feasibility_event_id")
            and care_records[0]["event_ids"]["candidate_selected"]
            == row.get("care_selected_event_id")
            and care_records[0]["event_ids"]["action_settled"]
            == row.get("care_settlement_event_id"),
            "deferred basic-care row differs from its two actor-step chains",
        )
        credited_hashes.add(raw_hash)
        transfer_ids.add(transfer_id)

    exact_remaining = [
        row for row in raw_rows if row["row_sha256"] not in credited_hashes
    ]
    opportunities = metrics.get("resource_in_hand_opportunities_u64")
    adjusted_count = len(exact_remaining)
    adjusted_rate = (
        0.0 if opportunities == 0 else adjusted_count / opportunities
    )
    _require(
        remaining_rows == exact_remaining
        and metrics.get("resource_in_hand_raw_unused_u64") == len(raw_rows)
        and metrics.get("resource_in_hand_deferred_basic_care_credits_u64")
        == len(credit_rows)
        and metrics.get("resource_in_hand_unused_u64") == adjusted_count
        and metrics.get("resource_in_hand_unused_rate") == adjusted_rate
        and metrics.get("lethal_resource_raw_unused_u64")
        == sum(bool(row["lethal"]) for row in raw_rows)
        and metrics.get("lethal_resource_deferred_basic_care_credits_u64")
        == sum(bool(row["lethal"]) for row in credit_rows)
        and metrics.get("lethal_resource_unused_u64")
        == sum(bool(row["lethal"]) for row in exact_remaining),
        "Owner resource-use metrics differ from recomputed evidence rows",
    )


def _validate_owner_source_report(report: Mapping[str, Any]) -> None:
    """Reject edited, deserialized, stale, or already-evaluated evidence."""

    _require(
        report.get("schema_version")
        == RESIDENT_PARENT_ACCEPTANCE_AUDIT_SCHEMA_VERSION,
        "Owner threshold evaluation requires the current v5 audit schema",
    )
    _require(
        report.get("status") == MEASUREMENT_STATUS
        and report.get("thresholds_applied") is False,
        "Owner threshold evaluation requires an unevaluated measurement report",
    )
    report_sha256 = report.get("report_sha256")
    _require(
        _is_sha256(report_sha256)
        and report_sha256
        == sha256_json(
            {
                key: deepcopy(value)
                for key, value in report.items()
                if key != "report_sha256"
            }
        ),
        "Owner threshold evaluation requires an exact source report hash",
    )
    _require(
        isinstance(report, _CollectedAuditReport)
        and report.collector_report_sha256 == report_sha256,
        "Owner threshold evaluation requires unmodified in-process collector output",
    )
    _validate_owner_calibration_binding(report)


def _validate_owner_actor_step_structure(
    report: Mapping[str, Any], expected_actor_ids: Sequence[str]
) -> None:
    """Validate non-clonable compact chains before consuming any metrics."""

    actor_steps = report.get("actor_steps")
    actors = report.get("actors")
    bootstrap_step = report.get("bootstrap_step")
    _require(
        isinstance(actor_steps, Mapping)
        and sorted(actor_steps) == list(expected_actor_ids)
        and isinstance(actors, Mapping)
        and sorted(actors) == list(expected_actor_ids)
        and isinstance(bootstrap_step, int)
        and not isinstance(bootstrap_step, bool),
        "Owner actor-step structure has an invalid actor/bootstrap envelope",
    )
    expected_steps = list(range(bootstrap_step + 1, OWNER_ACCEPTANCE_STEP + 1))
    component_keys = {
        "body",
        "inventory",
        "needs",
        "goals",
        "knowledge",
        "candidates",
        "settlement",
        "learning",
        "relations",
        "death",
    }
    seen_chain_event_ids: set[str] = set()
    seen_adult_assessment_ids: set[str] = set()
    resolver_ids_by_step: dict[int, set[str]] = defaultdict(set)
    operation_counts: dict[str, Counter[str]] = {}
    for actor_id in expected_actor_ids:
        records = actor_steps[actor_id]
        _require(
            isinstance(records, list)
            and [record.get("world_step") for record in records]
            == expected_steps,
            f"Owner actor-step structure is incomplete for {actor_id}",
        )
        actor_operation_counts: Counter[str] = Counter()
        adult_assessment_presence: set[bool] = set()
        for record in records:
            world_step = record["world_step"]
            without_hash = {
                key: deepcopy(value)
                for key, value in record.items()
                if key != "record_sha256"
            }
            event_ids = record.get("event_ids")
            component_hashes = record.get("component_hashes")
            _require(
                record.get("actor_id") == actor_id
                and record.get("decision_id")
                == f"decision:{actor_id}:{world_step}"
                and record.get("record_sha256") == sha256_json(without_hash)
                and isinstance(event_ids, Mapping)
                and set(event_ids) == set(_ACTOR_STEP_KINDS)
                and all(
                    isinstance(event_id, str) and bool(event_id)
                    for event_id in event_ids.values()
                )
                and len(set(event_ids.values())) == len(_ACTOR_STEP_KINDS)
                and isinstance(record.get("resolver_event_id"), str)
                and isinstance(record.get("selected_signature"), str)
                and bool(record["selected_signature"])
                and isinstance(record.get("operation"), str)
                and bool(record["operation"])
                and record.get("settlement_status")
                in {"COMPLETED", "REJECTED"}
                and (
                    record.get("settlement_reason") is None
                    or isinstance(record.get("settlement_reason"), str)
                )
                and isinstance(record.get("origin_source_event_id"), str)
                and (
                    record.get("origin_knowledge_id") is None
                    or isinstance(record.get("origin_knowledge_id"), str)
                )
                and isinstance(component_hashes, Mapping)
                and set(component_hashes) == component_keys
                and all(_is_sha256(value) for value in component_hashes.values()),
                f"Owner actor-step record is malformed: {actor_id} Step {world_step}",
            )
            chain_ids = set(event_ids.values())
            _require(
                not chain_ids.intersection(seen_chain_event_ids),
                f"Owner actor-step event IDs were cloned: {actor_id} Step {world_step}",
            )
            seen_chain_event_ids.update(chain_ids)
            resolver_ids_by_step[world_step].add(record["resolver_event_id"])
            adult_assessment_id = record.get("adult_assessment_event_id")
            adult_assessment_presence.add(adult_assessment_id is not None)
            if adult_assessment_id is not None:
                _require(
                    isinstance(adult_assessment_id, str)
                    and adult_assessment_id not in seen_adult_assessment_ids
                    and adult_assessment_id not in seen_chain_event_ids,
                    f"Owner adult-assessment event was cloned: {actor_id} Step {world_step}",
                )
                seen_adult_assessment_ids.add(adult_assessment_id)
            actor_operation_counts[record["operation"]] += 1
        final_stage = actors[actor_id].get("stage")
        _require(
            adult_assessment_presence
            == ({True} if final_stage == "capable" else {False}),
            f"Owner actor-step adult boundary differs for {actor_id}",
        )
        operation_counts[actor_id] = actor_operation_counts

    resolver_ids = []
    for world_step in expected_steps:
        ids = resolver_ids_by_step.get(world_step, set())
        _require(
            len(ids) == 1,
            f"Owner actor-step records do not share one resolver at Step {world_step}",
        )
        resolver_id = next(iter(ids))
        _require(
            resolver_id not in seen_chain_event_ids
            and resolver_id not in seen_adult_assessment_ids,
            f"Owner resolver collides with an actor event at Step {world_step}",
        )
        resolver_ids.append(resolver_id)
    _require(
        len(resolver_ids) == len(set(resolver_ids)),
        "Owner resolver event IDs were cloned across World Steps",
    )

    metrics = report.get("metrics", {})
    exact_operation_counts = {
        actor_id: dict(sorted(counts.items()))
        for actor_id, counts in operation_counts.items()
    }
    exact_families_by_actor = {
        actor_id: sorted(counts)
        for actor_id, counts in operation_counts.items()
    }
    exact_family_counts = {
        actor_id: len(families)
        for actor_id, families in exact_families_by_actor.items()
    }
    exact_union = sorted(
        {
            operation
            for families in exact_families_by_actor.values()
            for operation in families
        }
    )
    _require(
        metrics.get("settled_actor_steps_u64")
        == sum(len(records) for records in actor_steps.values())
        and metrics.get("operation_counts_by_actor") == exact_operation_counts
        and metrics.get("operation_families_by_actor")
        == exact_families_by_actor
        and metrics.get("operation_family_counts_by_actor")
        == exact_family_counts
        and metrics.get("operation_families") == exact_union
        and metrics.get("operation_family_count_u64") == len(exact_union),
        "Owner operation metrics differ from exact actor-step records",
    )
    alive_actor_ids = [
        actor_id
        for actor_id in expected_actor_ids
        if actors[actor_id].get("alive") is True
    ]
    _require(
        metrics.get("survivors_u64") == len(alive_actor_ids)
        and metrics.get("deaths_u64")
        == OWNER_EXPECTED_ACTOR_COUNT - len(alive_actor_ids),
        "Owner survival metrics differ from per-actor records",
    )


def _apply_owner_preregistration(report: Mapping[str, Any]) -> dict[str, Any]:
    """Apply the Owner-confirmed absolute Step 100 acceptance thresholds."""

    _validate_owner_source_report(report)
    _require(
        report.get("requested_max_step") == OWNER_ACCEPTANCE_STEP,
        "Owner threshold evaluation requires absolute Step 100",
    )
    metrics = report["metrics"]
    exact_checks = report["checks"]
    family_counts = metrics["operation_family_counts_by_actor"]
    expected_actor_ids = [
        f"p{index:03d}" for index in range(OWNER_EXPECTED_ACTOR_COUNT)
    ]
    _validate_owner_actor_step_structure(report, expected_actor_ids)
    _validate_owner_resource_usage_evidence(report, expected_actor_ids)
    conservation_rows = report["conservation_by_step"]
    conservation_by_step_exact = bool(
        [row.get("world_step") for row in conservation_rows]
        == list(range(1, OWNER_ACCEPTANCE_STEP + 1))
        and all(
            row.get("max_abs_delta_u64") == 0
            and isinstance(row.get("residuals"), Mapping)
            and bool(row["residuals"])
            and all(value == 0 for value in row["residuals"].values())
            for row in conservation_rows
        )
    )
    final_conservation_exact = all(
        value == 0 for value in metrics["final_resource_residuals"].values()
    )
    actor_records_complete = (
        sorted(report["actors"]) == expected_actor_ids
        and all(
            {
                "actor_id",
                "alive",
                "stage",
                "body",
                "adult",
                "inventory",
                "needs",
                "goals",
                "knowledge",
                "candidates",
                "feasibility",
                "selection",
                "settlements",
                "learning",
                "relations",
                "death",
                "record_sha256",
            }.issubset(record)
            and record.get("actor_id") == actor_id
            and record.get("alive") is True
            and isinstance(record.get("body"), Mapping)
            and isinstance(record.get("adult"), Mapping)
            and isinstance(record.get("inventory"), Mapping)
            and isinstance(record.get("needs"), list)
            and isinstance(record.get("goals"), list)
            and isinstance(record.get("knowledge"), list)
            and isinstance(record.get("candidates"), list)
            and isinstance(record.get("feasibility"), Mapping)
            and isinstance(record.get("settlements"), Mapping)
            and isinstance(record.get("learning"), Mapping)
            and isinstance(record.get("relations"), Mapping)
            and record.get("record_sha256")
            == sha256_json(
                {
                    key: deepcopy(value)
                    for key, value in record.items()
                    if key != "record_sha256"
                }
            )
            for actor_id, record in report["actors"].items()
        )
    )
    actor_steps_complete = bool(
        sorted(report.get("actor_steps", {})) == expected_actor_ids
        and all(
            [record.get("world_step") for record in report["actor_steps"][actor_id]]
            == list(range(report["bootstrap_step"] + 1, OWNER_ACCEPTANCE_STEP + 1))
            and all(
                record.get("actor_id") == actor_id
                and record.get("record_sha256")
                == sha256_json(
                    {
                        key: deepcopy(value)
                        for key, value in record.items()
                        if key != "record_sha256"
                    }
                )
                for record in report["actor_steps"][actor_id]
            )
            for actor_id in expected_actor_ids
        )
        and sum(len(records) for records in report["actor_steps"].values())
        == OWNER_EXPECTED_ACTOR_COUNT
        * (OWNER_ACCEPTANCE_STEP - report["bootstrap_step"])
    )
    exact_scope_complete = bool(
        report.get("mode") == CALIBRATION_MODE
        and report.get("holdout_accessed") is False
        and report.get("bootstrap_step") == 8
        and set(family_counts) == set(expected_actor_ids)
        and metrics.get("active_goal_actor_steps_u64", 0) > 0
        and metrics.get("resource_in_hand_opportunities_u64", 0) > 0
        and metrics.get("settled_actor_steps_u64")
        == OWNER_EXPECTED_ACTOR_COUNT
        * (OWNER_ACCEPTANCE_STEP - report["bootstrap_step"])
    )

    rows: list[dict[str, Any]] = []

    def add(
        check_id: str,
        *,
        passed: bool,
        observed: Any,
        requirement: str,
    ) -> None:
        rows.append(
            {
                "check_id": check_id,
                "passed": bool(passed),
                "observed": deepcopy(observed),
                "requirement": requirement,
            }
        )

    add(
        "absolute_step_100_reached",
        passed=(
            report["terminal_step"] == OWNER_ACCEPTANCE_STEP
            and report["terminal_reason"] == "requested_step_reached"
        ),
        observed={
            "terminal_step": report["terminal_step"],
            "terminal_reason": report["terminal_reason"],
        },
        requirement="terminal_step=100 and requested_step_reached",
    )
    add(
        "exact_calibration_scope",
        passed=exact_scope_complete,
        observed={
            "mode": report.get("mode"),
            "holdout_accessed": report.get("holdout_accessed"),
            "bootstrap_step": report.get("bootstrap_step"),
            "actor_ids": sorted(report.get("actors", {})),
            "settled_actor_steps_u64": metrics.get("settled_actor_steps_u64"),
        },
        requirement="calibration only, no holdout, Step 8 bootstrap, exact p000-p007 and 736 post-bootstrap actor-steps",
    )
    add(
        "eight_survivors_zero_deaths",
        passed=(
            metrics["survivors_u64"] == OWNER_EXPECTED_ACTOR_COUNT
            and metrics["deaths_u64"] == 0
            and not metrics["deaths"]
        ),
        observed={
            "survivors_u64": metrics["survivors_u64"],
            "deaths_u64": metrics["deaths_u64"],
            "deaths": metrics["deaths"],
        },
        requirement="8/8 alive and zero deaths",
    )
    add(
        "identical_failure_streak",
        passed=metrics["max_identical_failure_streak_u64"] <= 1,
        observed=metrics["max_identical_failure_streak_u64"],
        requirement="maximum identical settled failure streak <=1",
    )
    add(
        "rejection_streak",
        passed=metrics["max_rejection_streak_u64"] <= 2,
        observed=metrics["max_rejection_streak_u64"],
        requirement="maximum rejection streak <=2",
    )
    add(
        "need_no_candidate_rate",
        passed=metrics["need_no_candidate_rate"] <= 0.10,
        observed=metrics["need_no_candidate_rate"],
        requirement="active-Goal no-candidate rate <=10%",
    )
    add(
        "urgent_goal_never_paused",
        passed=metrics["urgent_goal_paused_need_steps_u64"] == 0,
        observed=metrics["urgent_goal_paused_need_steps_u64"],
        requirement="harm horizon <=3 Need without same-domain active Goal =0",
    )
    add(
        "lethal_relevant_no_candidate",
        passed=metrics["lethal_relevant_no_candidate_actor_steps_u64"] == 0,
        observed=metrics["lethal_relevant_no_candidate_actor_steps_u64"],
        requirement="lethal relevant no-candidate actor-steps =0",
    )
    add(
        "calibration_and_resource_evidence_exact",
        passed=(
            exact_checks.get("calibration_binding_exact") is True
            and exact_checks.get("deferred_basic_care_credit_rows_exact")
            is True
        ),
        observed={
            "calibration_binding": report.get("calibration_binding"),
            "resource_policy_version": metrics.get(
                "resource_in_hand_unused_policy_version"
            ),
        },
        requirement="hydration 59 is CALIBRATION_ONLY and every rest-then-self-care credit has a unique exact evidence chain",
    )
    add(
        "resource_in_hand_unused_rate",
        passed=metrics["resource_in_hand_unused_rate"] <= 0.05,
        observed={
            "raw_unused_u64": metrics[
                "resource_in_hand_raw_unused_u64"
            ],
            "deferred_basic_care_credits_u64": metrics[
                "resource_in_hand_deferred_basic_care_credits_u64"
            ],
            "adjusted_unused_u64": metrics[
                "resource_in_hand_unused_u64"
            ],
            "opportunities_u64": metrics[
                "resource_in_hand_opportunities_u64"
            ],
            "adjusted_rate": metrics["resource_in_hand_unused_rate"],
            "policy_version": metrics[
                "resource_in_hand_unused_policy_version"
            ],
        },
        requirement="own relevant resource unused rate <=5% after exact next-step own-basic-care credit",
    )
    add(
        "lethal_resource_unused",
        passed=metrics["lethal_resource_unused_u64"] == 0,
        observed=metrics["lethal_resource_unused_u64"],
        requirement="lethal own-resource unused actor-steps =0",
    )
    add(
        "resource_conservation",
        passed=(
            metrics["conservation_max_abs_residual_u64"] == 0
            and conservation_by_step_exact
            and final_conservation_exact
        ),
        observed={
            "maximum_abs_residual": metrics[
                "conservation_max_abs_residual_u64"
            ],
            "per_step_exact": conservation_by_step_exact,
            "covered_steps": [
                row.get("world_step") for row in conservation_rows
            ],
            "final_exact": final_conservation_exact,
        },
        requirement="every resource residual is zero at absolute Steps 1-100 and final state",
    )
    add(
        "cohort_operation_families",
        passed=metrics["operation_family_count_u64"] >= 5,
        observed=metrics["operation_family_count_u64"],
        requirement="cohort operation families >=5",
    )
    add(
        "per_actor_age_appropriate_families",
        passed=(
            exact_checks["age_boundary_exact"]
            and all(count >= 2 for count in family_counts.values())
        ),
        observed={
            "family_counts": family_counts,
            "age_boundary_exact": exact_checks["age_boundary_exact"],
        },
        requirement="every actor has >=2 age-appropriate families",
    )
    add(
        "four_actors_three_families",
        passed=sum(count >= 3 for count in family_counts.values()) >= 4,
        observed=sum(count >= 3 for count in family_counts.values()),
        requirement="at least four actors have >=3 operation families",
    )
    add(
        "remain_and_rest_rate",
        passed=metrics["remain_and_rest_rate"] <= 0.70,
        observed=metrics["remain_and_rest_rate"],
        requirement="remain+rest actor-step rate <=70%",
    )
    add(
        "non_exempt_repeat_rate",
        passed=metrics["non_exempt_repeated_rate"] <= 0.10,
        observed=metrics["non_exempt_repeated_rate"],
        requirement="non-exempt repeated-signature actor-step rate <=10%",
    )
    add(
        "social_coverage",
        passed=(
            len(metrics["social_actor_ids"]) >= 4
            and len(metrics["social_domains"]) >= 2
            and 0.02 <= metrics["social_actor_step_rate"] <= 0.25
        ),
        observed={
            "actor_ids": metrics["social_actor_ids"],
            "domains": metrics["social_domains"],
            "actor_step_rate": metrics["social_actor_step_rate"],
        },
        requirement="social initiators>=4, domains>=2, actor-step rate 2%-25%",
    )
    add(
        "learning_coverage",
        passed=(
            len(metrics["learning_actor_ids"]) >= 4
            and 0.05 <= metrics["learning_actor_step_rate"] <= 0.60
        ),
        observed={
            "actor_ids": metrics["learning_actor_ids"],
            "actor_step_rate": metrics["learning_actor_step_rate"],
        },
        requirement="learning actors>=4 and actor-step rate 5%-60%",
    )
    add(
        "same_seed_exact",
        passed=exact_checks["same_seed_independent_exact"] is True,
        observed=exact_checks["same_seed_independent_exact"],
        requirement="independent same-seed run exact",
    )
    add(
        "step_12_snapshot_resume_exact",
        passed=(
            exact_checks["step_12_verified_snapshot_exact"] is True
            and exact_checks["step_12_snapshot_backed_resume_exact"] is True
            and exact_checks["step_12_resumed_trajectory_exact"] is True
        ),
        observed={
            "verified_snapshot": exact_checks[
                "step_12_verified_snapshot_exact"
            ],
            "snapshot_backed_resume": exact_checks[
                "step_12_snapshot_backed_resume_exact"
            ],
            "resumed_trajectory": exact_checks[
                "step_12_resumed_trajectory_exact"
            ],
        },
        requirement="verified Step 12 snapshot-backed continuation and resumed trajectory exact",
    )
    add(
        "final_replay_and_lineage_exact",
        passed=(
            exact_checks["final_event_replay_exact"] is True
            and exact_checks["event_to_state_lineage_exact"] is True
            and exact_checks["lineage_steps_checked_u64"]
            == report["terminal_step"]
        ),
        observed={
            "final_replay": exact_checks["final_event_replay_exact"],
            "lineage": exact_checks["event_to_state_lineage_exact"],
            "lineage_steps_checked_u64": exact_checks[
                "lineage_steps_checked_u64"
            ],
        },
        requirement="final replay and every absolute Step 1-100 event-to-state lineage exact",
    )
    add(
        "bootstrap_dependent_survival_knowledge",
        passed=(
            exact_checks.get("bootstrap_p000_step_1_consume_exact") is True
            and exact_checks.get("age_boundary_exact") is True
        ),
        observed={
            "p000_step_1_consume": exact_checks.get(
                "bootstrap_p000_step_1_consume_exact"
            ),
            "age_boundary_exact": exact_checks.get("age_boundary_exact"),
        },
        requirement="p000 Step 1 consume-owned-food completes while dependent adult priors/rules/event refs remain zero",
    )
    add(
        "m7b_m8_privacy_zero_write_exact",
        passed=(
            exact_checks.get("m7b_bootstrap_exact") is True
            and exact_checks.get("m8_privacy_authority_zero_write_exact")
            is True
            and report.get("m7b_bootstrap", {}).get(
                "m7a_adapter_count_u64"
            )
            == 2
            and report.get("m8_read_boundary", {}).get("privacy_exact")
            is True
            and report.get("m8_read_boundary", {}).get(
                "certificate_projection_zero_write"
            )
            is True
        ),
        observed={
            "m7b": report.get("m7b_bootstrap"),
            "m8": report.get("m8_read_boundary"),
        },
        requirement="two four-recipient M7B rounds, exact adapters, M8 seed/privacy, and certificate/recognizer zero-write all exact",
    )
    add(
        "actor_step_records_exact",
        passed=(
            exact_checks.get("actor_step_records_exact") is True
            and actor_steps_complete
        ),
        observed={
            actor_id: len(report.get("actor_steps", {}).get(actor_id, []))
            for actor_id in expected_actor_ids
        },
        requirement="every p000-p007 Step 9-100 has one exact decision-to-settlement chain and component hashes",
    )
    add(
        "per_actor_records_complete",
        passed=actor_records_complete,
        observed=sorted(report["actors"]),
        requirement="eight per-actor body/inventory/Need/Goal/knowledge/candidate/settlement/learning/relation/death records",
    )

    passed = all(row["passed"] for row in rows)
    acceptance = {
        "schema_version": "mcsk-resident-parent-owner-preregistration-v2",
        "passed": passed,
        "passed_check_count_u64": sum(row["passed"] for row in rows),
        "total_check_count_u64": len(rows),
        "checks": rows,
    }
    result = {
        key: deepcopy(value)
        for key, value in report.items()
        if key != "report_sha256"
    }
    result.update(
        {
            "status": (
                ACCEPTANCE_PASS_STATUS if passed else ACCEPTANCE_FAIL_STATUS
            ),
            "thresholds_applied": True,
            "acceptance": acceptance,
        }
    )
    return {**result, "report_sha256": sha256_json(result)}


def collect_resident_parent_acceptance_audit(
    *,
    mode: str = CALIBRATION_MODE,
    max_step: int = 100,
    verify_same_seed: bool = True,
    authorize_holdout: bool = False,
    apply_owner_thresholds: bool = False,
) -> dict[str, Any]:
    """Collect exact evidence and optionally apply the frozen Owner gate."""

    if mode == HOLDOUT_MODE and not authorize_holdout:
        raise ContractViolation(
            "holdout audit requires explicit authorization after calibration freeze"
        )
    report = _collect_run(
        mode=mode,
        max_step=max_step,
        verify_same_seed=verify_same_seed,
        authorize_holdout=authorize_holdout,
    )
    if not apply_owner_thresholds:
        return report
    _require(
        verify_same_seed,
        "Owner threshold evaluation requires the independent same-seed run",
    )
    return _apply_owner_preregistration(report)


def _summary(report: Mapping[str, Any]) -> dict[str, Any]:
    metrics = report["metrics"]
    return {
        "schema_version": report["schema_version"],
        "status": report["status"],
        "mode": report["mode"],
        "requested_max_step": report["requested_max_step"],
        "terminal_step": report["terminal_step"],
        "terminal_reason": report["terminal_reason"],
        "survivors_u64": metrics["survivors_u64"],
        "deaths_u64": metrics["deaths_u64"],
        "need_no_candidate_rate": metrics["need_no_candidate_rate"],
        "urgent_goal_paused_need_steps_u64": metrics[
            "urgent_goal_paused_need_steps_u64"
        ],
        "resource_in_hand_unused_rate": metrics[
            "resource_in_hand_unused_rate"
        ],
        "resource_in_hand_raw_unused_u64": metrics[
            "resource_in_hand_raw_unused_u64"
        ],
        "resource_in_hand_deferred_basic_care_credits_u64": metrics[
            "resource_in_hand_deferred_basic_care_credits_u64"
        ],
        "resource_in_hand_unused_u64": metrics[
            "resource_in_hand_unused_u64"
        ],
        "lethal_relevant_actor_steps_u64": metrics[
            "lethal_relevant_actor_steps_u64"
        ],
        "lethal_relevant_no_candidate_actor_steps_u64": metrics[
            "lethal_relevant_no_candidate_actor_steps_u64"
        ],
        "lethal_resource_opportunities_u64": metrics[
            "lethal_resource_opportunities_u64"
        ],
        "lethal_resource_unused_u64": metrics[
            "lethal_resource_unused_u64"
        ],
        "max_identical_failure_streak_u64": metrics[
            "max_identical_failure_streak_u64"
        ],
        "max_rejection_streak_u64": metrics["max_rejection_streak_u64"],
        "conservation_max_abs_residual_u64": metrics[
            "conservation_max_abs_residual_u64"
        ],
        "operation_family_count_u64": metrics["operation_family_count_u64"],
        "operation_family_counts_by_actor": metrics[
            "operation_family_counts_by_actor"
        ],
        "remain_and_rest_rate": metrics["remain_and_rest_rate"],
        "non_exempt_repeated_rate": metrics["non_exempt_repeated_rate"],
        "social_actor_step_rate": metrics["social_actor_step_rate"],
        "social_actor_ids": metrics["social_actor_ids"],
        "social_domains": metrics["social_domains"],
        "learning_actor_step_rate": metrics["learning_actor_step_rate"],
        "learning_actor_ids": metrics["learning_actor_ids"],
        "checks": report["checks"],
        "calibration_binding": report.get("calibration_binding"),
        "acceptance": report.get("acceptance"),
        "source": report["source"],
        "report_sha256": report["report_sha256"],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode", choices=(CALIBRATION_MODE, HOLDOUT_MODE), default=CALIBRATION_MODE
    )
    parser.add_argument("--max-step", type=int, default=100)
    parser.add_argument("--skip-same-seed", action="store_true")
    parser.add_argument("--authorize-holdout", action="store_true")
    parser.add_argument("--apply-owner-thresholds", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    report = collect_resident_parent_acceptance_audit(
        mode=args.mode,
        max_step=args.max_step,
        verify_same_seed=not args.skip_same_seed,
        authorize_holdout=args.authorize_holdout,
        apply_owner_thresholds=args.apply_owner_thresholds,
    )
    if args.output is not None:
        args.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    print(json.dumps(_summary(report), ensure_ascii=False, sort_keys=True))
    return 1 if report["status"] == ACCEPTANCE_FAIL_STATUS else 0


if __name__ == "__main__":
    raise SystemExit(main())
