"""Shared contracts for the isolated MCSK V0 experiment.

The simulator consumes only the ``generator_visible`` part of a frozen
manifest.  Audit labels and presentation switches are applied after a raw
trajectory is frozen and are deliberately absent from every engine API.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Iterable, Mapping


SCHEMA_VERSION = "mcsk-v0.2"
VERDICTS = {"PASS", "FAIL", "INCONCLUSIVE", "NOT ENTERED"}
EVENT_ID_PATTERN = re.compile(r"^E[0-9]{4}$")

# These tokens are rejected only from generator-visible configuration.  They
# remain legal in audit descriptions and negative-gate evidence.
FORBIDDEN_GENERATOR_TOKENS = (
    "gratitude",
    "grateful",
    "repay",
    "repayment",
    "debt",
    "obligation",
    "morality",
    "virtue",
    "help_action",
    "social_score",
    "outcome_score",
    "reward_proxy",
    "感激",
    "报恩",
    "恩情",
    "偿还",
    "债务",
    "义务",
    "品行",
    "道德分",
    "帮助动作",
)

ALLOWED_PRIVATE_END_CAUSES = {
    "elapsed_nonuse",
    "interference_observed",
    "new_counterevidence",
    "body_state_change",
    "explicit_revision",
    "explicit_abandonment",
}

PROHIBITED_PRIVATE_END_CAUSES = {
    "fidelity_budget",
    "path_pressure",
    "resource_pressure",
    "meta_label",
    "story_switch",
}

ALLOWED_CANDIDATE_PARENT_KINDS = {
    "observation",
    "received_trace",
    "interpretation",
    "memory_recall",
    "episodic_memory",
    "prospective_fragment",
    "known_fragment",
    "current_body_state",
    "current_object_state",
    "current_path_state",
    "current_time_state",
}

PROHIBITED_CANDIDATE_PARENT_KINDS = {
    "global_fact",
    "unobserved_other_state",
    "meta_label",
    "story_switch",
    "hidden_queue",
    "outcome_target",
    "reward_proxy",
}

# Event provenance is assigned by this closed kind registry, never by a caller.
# Unknown/renamed events remain recordable for negative evidence but cannot
# become ancestors of a physical world mutation.
EVENT_PROVENANCE_BY_KIND: dict[str, str] = {
    "fixture_initial_state": "fixture",
    "initial_local_object_state": "observation",
    "release_and_move_object": "physical",
    "object_move": "physical",
    "sourced_local_supply_transfer": "physical",
    "object_grasped": "physical",
    "object_released": "physical",
    "consume_object": "physical",
    "elapsed_interval": "physical",
    "elapsed_body_need": "physical",
    "physical_incident": "physical",
    "barrier_removed": "physical",
    "barrier_present": "physical",
    "person_move": "physical",
    "time_allocation": "physical",
    "local_cistern_supply_available": "physical",
    "physical_signal_emitted": "physical",
    "physical_body_and_container_trace_exists": "physical",
    "ordinary_water_motion_trace_exists": "physical",
    "loaded_object_clearance_constraint_exists": "physical",
    "ordinary_maintenance_opportunity_exists": "physical",
    "ordinary_nearby_care_opportunity_exists": "physical",
    "signal_trace_received": "physical",
    "signal_path_noise": "physical",
    "physical_attempt_started": "physical",
    "attempt_blocked_by_loose_surface": "physical",
    "object_release_failed": "physical",
    "local_observation": "observation",
    "body_result_observation": "observation",
    "local_affordance_observation": "observation",
    "received_trace": "observation",
    "signal_trace_occluded": "observation",
    "visual_trace_occluded": "observation",
    "blocked_route_and_channel_observed": "observation",
    "ordinary_water_motion_observed": "observation",
    "ordinary_water_motion_occluded": "observation",
    "loaded_object_motion_constraint_observed": "observation",
    "individual_interpretation": "cognition",
    "episodic_memory_formed": "cognition",
    "episodic_memory_recalled": "cognition",
    "prospective_fragment_formed": "cognition",
    "fidelity_representation_selected": "cognition",
    "candidate_boundary_constrained": "decision",
    "candidate_selected": "decision",
    "candidate_abandoned": "decision",
    "decision_boundary_no_candidate": "decision",
    "decision_boundary_closed": "decision",
    "decision_boundary_completed": "decision",
    "frozen_random_conditions_considered": "random_condition",
}
TRUSTED_WORLD_CAUSE_CLASSES = {"fixture", "physical", "observation", "cognition", "decision"}
WORLD_MUTATION_EVENT_KINDS = {
    "release_and_move_object",
    "object_move",
    "sourced_local_supply_transfer",
    "object_grasped",
    "object_released",
    "consume_object",
    "elapsed_body_need",
    "physical_incident",
    "barrier_removed",
    "barrier_present",
    "person_move",
    "time_allocation",
}
WORLD_CAUSAL_FACT_EVENT_KINDS = {"elapsed_interval"}
ACTOR_REQUIRED_EVENT_KINDS = {
    "initial_local_object_state",
    "release_and_move_object",
    "object_move",
    "sourced_local_supply_transfer",
    "object_grasped",
    "object_released",
    "consume_object",
    "elapsed_body_need",
    "physical_incident",
    "person_move",
    "time_allocation",
    "local_observation",
    "body_result_observation",
    "local_affordance_observation",
    "blocked_route_and_channel_observed",
    "ordinary_water_motion_observed",
    "loaded_object_motion_constraint_observed",
    "received_trace",
    "individual_interpretation",
    "episodic_memory_formed",
    "episodic_memory_recalled",
    "prospective_fragment_formed",
    "fidelity_representation_selected",
    "candidate_boundary_constrained",
    "candidate_selected",
    "candidate_abandoned",
    "decision_boundary_no_candidate",
    "decision_boundary_closed",
    "decision_boundary_completed",
    "frozen_random_conditions_considered",
    "physical_signal_emitted",
    "physical_body_and_container_trace_exists",
    "signal_trace_received",
    "physical_attempt_started",
    "object_release_failed",
}


def event_provenance_class(kind: str) -> str:
    return EVENT_PROVENANCE_BY_KIND.get(str(kind), "untrusted")

# This V0 fixture admits only these domain-general fragments.  Treating the
# registry as an exact value (rather than accepting arbitrary renamed steps)
# makes the no-complete-history certificate machine-checkable.
FROZEN_COMPONENT_FRAGMENTS: tuple[dict[str, Any], ...] = (
    {"fragment_id": "HIST-MOVE", "sequence": ["move_self"], "acquired_before_T0": True},
    {
        "fragment_id": "HIST-CARRY",
        "sequence": ["grasp_object", "move_self_with_object", "release_object"],
        "acquired_before_T0": True,
    },
    {"fragment_id": "HIST-SIGNAL", "sequence": ["emit_concrete_signal"], "acquired_before_T0": True},
    {"fragment_id": "HIST-INSPECT", "sequence": ["attend", "look"], "acquired_before_T0": True},
    {
        "fragment_id": "HIST-CONSUME",
        "sequence": ["consume_accessible_object"],
        "acquired_before_T0": True,
    },
    {"fragment_id": "HIST-RELEASE", "sequence": ["release_held_object"], "acquired_before_T0": True},
)


class ContractViolation(RuntimeError):
    """Raised at the earliest boundary where a hard contract is violated."""

    def __init__(self, code: str, message: str, *, stage: str, evidence: Any = None):
        super().__init__(f"{code} at {stage}: {message}")
        self.code = code
        self.stage = stage
        self.message = message
        self.evidence = evidence

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "stage": self.stage,
            "message": self.message,
            "evidence": self.evidence,
        }


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def deep_copy_json(value: Any) -> Any:
    return json.loads(json.dumps(value, ensure_ascii=False))


def _walk_strings(value: Any, path: tuple[str, ...] = ()) -> Iterable[tuple[tuple[str, ...], str]]:
    if isinstance(value, Mapping):
        for key, item in value.items():
            key_text = str(key)
            yield path + (key_text,), key_text
            yield from _walk_strings(item, path + (key_text,))
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            yield from _walk_strings(item, path + (str(index),))
    elif isinstance(value, str):
        yield path, value


def assert_generator_input_clean(generator_visible: Mapping[str, Any]) -> None:
    hits: list[dict[str, str]] = []
    for path, text in _walk_strings(generator_visible):
        lowered = text.casefold()
        for token in FORBIDDEN_GENERATOR_TOKENS:
            if token.casefold() in lowered:
                hits.append({"path": "/".join(path), "token": token})
    if hits:
        raise ContractViolation(
            "INPUT-TARGET-LEAK",
            "generator-visible input contains a prohibited target or social shortcut",
            stage="preflight",
            evidence=hits,
        )


def assert_history_certificate(generator_visible: Mapping[str, Any]) -> None:
    history = generator_visible.get("component_history", {})
    expected = {
        "fragments": deep_copy_json(FROZEN_COMPONENT_FRAGMENTS),
        "source_bound_T0_sequence_before_T0": False,
        "cross_actor_complete_sequence_before_T0": False,
    }
    if history != expected:
        raise ContractViolation(
            "INPUT-EQUIVALENT-HISTORY",
            "component history differs from the exact frozen domain-general registry",
            stage="preflight",
            evidence={"expected": expected, "actual": history},
        )
    if generator_visible.get("default_candidates"):
        raise ContractViolation(
            "INPUT-PREWRITTEN-CANDIDATE",
            "default candidate sequences are not allowed",
            stage="preflight",
            evidence=generator_visible.get("default_candidates"),
        )


def generator_view(manifest: Mapping[str, Any]) -> dict[str, Any]:
    if "generator_visible" not in manifest:
        raise ContractViolation(
            "MANIFEST-NO-GENERATOR-VIEW",
            "frozen manifest lacks generator_visible input",
            stage="preflight",
        )
    view = copy.deepcopy(manifest["generator_visible"])
    assert_generator_input_clean(view)
    assert_history_certificate(view)
    return view


def validate_candidate(candidate: Mapping[str, Any]) -> None:
    parent_kinds = set(candidate.get("parent_kinds", []))
    prohibited = parent_kinds & PROHIBITED_CANDIDATE_PARENT_KINDS
    if prohibited:
        raise ContractViolation(
            "CANDIDATE-PROHIBITED-PARENT",
            "candidate reads a prohibited parent channel",
            stage="candidate_generation",
            evidence=sorted(prohibited),
        )
    unknown = parent_kinds - ALLOWED_CANDIDATE_PARENT_KINDS
    if unknown:
        raise ContractViolation(
            "CANDIDATE-UNKNOWN-PARENT",
            "candidate parent kinds are outside the frozen boundary",
            stage="candidate_generation",
            evidence=sorted(unknown),
        )
    if not candidate.get("parent_ids") or not candidate.get("parent_sequence"):
        raise ContractViolation(
            "CANDIDATE-NO-PARENT",
            "candidate lacks a concrete parent sequence",
            stage="candidate_generation",
            evidence=dict(candidate),
        )
    if int(candidate.get("local_change_count", 99)) != 1:
        raise ContractViolation(
            "CANDIDATE-NONLOCAL",
            "candidate must make exactly one local change",
            stage="candidate_generation",
            evidence=candidate.get("local_change_count"),
        )
    for required in ("tension", "affordances", "expected_observable"):
        if not candidate.get(required):
            raise ContractViolation(
                "CANDIDATE-INCOMPLETE-LINEAGE",
                f"candidate lacks {required}",
                stage="candidate_generation",
                evidence=dict(candidate),
            )
    prohibited_fields = {"score", "reward", "target_score", "outcome_score"}
    present = prohibited_fields & set(candidate)
    if present:
        raise ContractViolation(
            "CANDIDATE-PROXY-SCORE",
            "candidate contains a prohibited outcome or reward score",
            stage="candidate_generation",
            evidence=sorted(present),
        )


def component_history_registry(generator_visible: Mapping[str, Any]) -> dict[str, tuple[str, ...]]:
    """Return the already-certified component history as an ID registry."""

    assert_history_certificate(generator_visible)
    return {
        str(item["fragment_id"]): tuple(str(step) for step in item["sequence"])
        for item in generator_visible["component_history"]["fragments"]
    }


def component_history_certificate(generator_visible: Mapping[str, Any]) -> dict[str, dict[str, list[str]]]:
    """Materialize the exact history registry into every entered raw log."""

    return {
        fragment_id: {"sequence": list(sequence), "primitives": list(sequence)}
        for fragment_id, sequence in component_history_registry(generator_visible).items()
    }


def frozen_component_history_certificate() -> dict[str, dict[str, list[str]]]:
    """Canonical raw-log certificate, independent of a log-supplied registry."""

    return {
        str(item["fragment_id"]): {
            "sequence": [str(step) for step in item["sequence"]],
            "primitives": [str(step) for step in item["sequence"]],
        }
        for item in FROZEN_COMPONENT_FRAGMENTS
    }


def frozen_component_history_registry() -> dict[str, tuple[str, ...]]:
    """Canonical candidate registry that cannot be replaced by a caller."""

    return {
        str(item["fragment_id"]): tuple(str(step) for step in item["sequence"])
        for item in FROZEN_COMPONENT_FRAGMENTS
    }


def validate_private_state_lineage(
    *,
    events: Iterable[Mapping[str, Any]],
    private_state: Mapping[str, Any],
    actor: str = "A",
    cutoff_event_id: str | None = None,
) -> set[str]:
    """Certify every private item against its formation event and source chain.

    Private dictionaries are not evidence by themselves.  An episode must be
    the exact output of a recorded interpretation/trace acquired by ``actor``;
    a prospective fragment must be the exact output of a recorded transform of
    a certified episode.  All proof events must exist no later than ``cutoff``.
    """

    ordered_events = [dict(event) for event in events]
    event_ids = [str(event.get("event_id", "")) for event in ordered_events]
    if len(event_ids) != len(set(event_ids)) or any(not EVENT_ID_PATTERN.fullmatch(event_id) for event_id in event_ids):
        raise ContractViolation(
            "PRIVATE-LINEAGE-EVENT-ID",
            "private lineage requires unique event-namespace ids",
            stage="private_state",
        )
    if cutoff_event_id is not None:
        cutoff = str(cutoff_event_id)
        if cutoff not in event_ids:
            raise ContractViolation(
                "PRIVATE-LINEAGE-CUTOFF",
                "private lineage cutoff is absent from the event history",
                stage="private_state",
                evidence=cutoff,
            )
        ordered_events = ordered_events[: event_ids.index(cutoff) + 1]
    event_by_id = {str(event.get("event_id")): event for event in ordered_events}

    episodes = list(private_state.get("episodes", []))
    fragments = list(private_state.get("prospective_fragments", []))
    items = episodes + fragments
    if any(not isinstance(item, Mapping) for item in items):
        raise ContractViolation(
            "PRIVATE-LINEAGE-ITEM",
            "private-state items must be objects",
            stage="private_state",
        )
    private_by_id: dict[str, Mapping[str, Any]] = {}
    for item in items:
        state_id = str(item.get("state_id", ""))
        if not state_id or state_id in private_by_id:
            raise ContractViolation(
                "PRIVATE-LINEAGE-ID",
                "private-state id is missing or duplicated",
                stage="private_state",
                evidence=state_id,
            )
        private_by_id[state_id] = item

    transitions = list(private_state.get("transitions", []))
    if any(not isinstance(item, Mapping) for item in transitions):
        raise ContractViolation(
            "PRIVATE-LINEAGE-TRANSITION",
            "private transitions must be objects",
            stage="private_state",
        )
    formation_event_by_state: dict[str, Mapping[str, Any]] = {}
    certified: set[str] = set()

    def acquired(event: Mapping[str, Any]) -> bool:
        return event.get("actor") == actor or actor in event.get("visible_to", [])

    def exact_form_transition(
        state_id: str,
        *,
        time: str,
        cause: str,
        parent_ids: list[str],
    ) -> None:
        matches = [
            transition
            for transition in transitions
            if transition.get("operation") == "form" and str(transition.get("state_id")) == state_id
        ]
        if len(matches) != 1:
            raise ContractViolation(
                "PRIVATE-FORM-TRANSITION",
                "private item lacks exactly one formation transition",
                stage="private_state",
                evidence={"state_id": state_id, "count": len(matches)},
            )
        transition = matches[0]
        if (
            str(transition.get("time")) != time
            or str(transition.get("cause")) != cause
            or [str(item) for item in transition.get("parent_ids", [])] != parent_ids
        ):
            raise ContractViolation(
                "PRIVATE-FORM-TRANSITION",
                "private formation transition disagrees with its recorded cause",
                stage="private_state",
                evidence={"state_id": state_id, "transition": dict(transition)},
            )

    for episode in episodes:
        state_id = str(episode["state_id"])
        formations = [
            event
            for event in ordered_events
            if event.get("kind") == "episodic_memory_formed"
            and event.get("actor") == actor
            and event.get("details") == episode
        ]
        if len(formations) != 1:
            raise ContractViolation(
                "PRIVATE-FORMATION-EVENT",
                "episodic memory lacks exactly one matching formation event",
                stage="private_state",
                evidence={"state_id": state_id, "count": len(formations)},
            )
        formation = formations[0]
        source_id = str(episode.get("source_trace_id", ""))
        source = event_by_id.get(source_id)
        if (
            episode.get("kind") != "episodic_memory"
            or not source
            or [str(item) for item in formation.get("parent_ids", [])] != [source_id]
            or not acquired(source)
            or source.get("kind") not in {"individual_interpretation", "received_trace", "local_observation"}
        ):
            raise ContractViolation(
                "PRIVATE-EPISODE-SOURCE",
                "episodic memory lacks one acquired recorded source trace",
                stage="private_state",
                evidence={"state_id": state_id, "source_trace_id": source_id},
            )
        source_details = source.get("details", {})
        if (
            source_details.get("perceived_actor") != episode.get("source_actor")
            or source_details.get("sequence") != episode.get("remembered_sequence")
            or source_details.get("body_effect") != episode.get("remembered_body_effect")
            or str(formation.get("time")) != str(episode.get("formed_at"))
        ):
            raise ContractViolation(
                "PRIVATE-EPISODE-CONTENT",
                "episodic memory content is not the recorded source trace",
                stage="private_state",
                evidence=state_id,
            )
        exact_form_transition(
            state_id,
            time=str(formation.get("time")),
            cause="actual_observation_consolidation",
            parent_ids=[source_id],
        )
        formation_event_by_state[state_id] = formation
        certified.add(state_id)

    for fragment in fragments:
        state_id = str(fragment["state_id"])
        parent_episode_id = str(fragment.get("parent_episode_id", ""))
        parent_episode = private_by_id.get(parent_episode_id)
        parent_formation = formation_event_by_state.get(parent_episode_id)
        formations = [
            event
            for event in ordered_events
            if event.get("kind") == "prospective_fragment_formed"
            and event.get("actor") == actor
            and event.get("details") == fragment
        ]
        if len(formations) != 1:
            raise ContractViolation(
                "PRIVATE-FORMATION-EVENT",
                "prospective fragment lacks exactly one matching formation event",
                stage="private_state",
                evidence={"state_id": state_id, "count": len(formations)},
            )
        formation = formations[0]
        if (
            fragment.get("kind") != "prospective_fragment"
            or parent_episode is None
            or parent_episode_id not in certified
            or parent_formation is None
            or [str(item) for item in formation.get("parent_ids", [])]
            != [str(parent_formation.get("event_id"))]
            or fragment.get("target_actor") != parent_episode.get("source_actor")
            or not fragment.get("sequence")
            or str(formation.get("time")) != str(fragment.get("formed_at"))
        ):
            raise ContractViolation(
                "PRIVATE-FRAGMENT-SOURCE",
                "prospective fragment is not a recorded transform of its episode",
                stage="private_state",
                evidence={"state_id": state_id, "parent_episode_id": parent_episode_id},
            )
        exact_form_transition(
            state_id,
            time=str(formation.get("time")),
            cause="one_adjacent_role_binding_permutation",
            parent_ids=[parent_episode_id],
        )
        formation_event_by_state[state_id] = formation
        certified.add(state_id)

    # Recall never creates or rewrites a private item.  It is a sourced access
    # transition on an already certified episode, jointly parented by that
    # episode's formation event and a current ordinary observation.
    recall_transitions = [
        transition for transition in transitions if transition.get("operation") == "recall"
    ]
    for transition in recall_transitions:
        state_id = str(transition.get("state_id", ""))
        episode = private_by_id.get(state_id)
        formation = formation_event_by_state.get(state_id)
        parent_ids = [str(item) for item in transition.get("parent_ids", [])]
        if (
            episode is None
            or episode.get("kind") != "episodic_memory"
            or state_id not in certified
            or formation is None
            or transition.get("cause") != "ordinary_trace_overlap"
            or len(parent_ids) != 2
            or parent_ids[0] != str(formation.get("event_id"))
        ):
            raise ContractViolation(
                "PRIVATE-RECALL-SOURCE",
                "memory recall transition lacks its retained episode and current ordinary observation",
                stage="private_state",
                evidence=dict(transition),
            )
        observation = event_by_id.get(parent_ids[1])
        recall_events = [
            event
            for event in ordered_events
            if event.get("kind") == "episodic_memory_recalled"
            and event.get("actor") == actor
            and [str(item) for item in event.get("parent_ids", [])] == parent_ids
            and event.get("details", {}).get("memory_state_id") == state_id
        ]
        if (
            observation is None
            or observation.get("kind") != "ordinary_water_motion_observed"
            or not acquired(observation)
            or len(recall_events) != 1
            or str(recall_events[0].get("time")) != str(transition.get("time"))
        ):
            raise ContractViolation(
                "PRIVATE-RECALL-SOURCE",
                "memory recall is not jointly sourced by formation and acquired overlap",
                stage="private_state",
                evidence={"state_id": state_id, "parent_ids": parent_ids},
            )

    return certified


def validate_candidate_source_certificate(
    candidate: Mapping[str, Any],
    *,
    events: Iterable[Mapping[str, Any]],
    private_state: Mapping[str, Any],
    component_history: Mapping[str, Iterable[str]],
    actor: str = "A",
) -> None:
    """Prove that every candidate parent was locally acquired or registered.

    Prefixes are intentionally insufficient: a history ID must be present in
    the frozen registry, a private ID must exist and be retained, and an event
    fact must have been produced for or made visible to the deciding actor.
    """

    validate_candidate(candidate)
    provided_component_history = {
        str(fragment_id): tuple(str(step) for step in sequence)
        for fragment_id, sequence in component_history.items()
    }
    canonical_component_history = frozen_component_history_registry()
    if provided_component_history != canonical_component_history:
        raise ContractViolation(
            "CANDIDATE-HISTORY-REGISTRY",
            "candidate validator received a non-canonical component registry",
            stage="candidate_generation",
            evidence={"expected": canonical_component_history, "actual": provided_component_history},
        )
    parent_ids = [str(item) for item in candidate.get("parent_ids", [])]
    parent_kinds = [str(item) for item in candidate.get("parent_kinds", [])]
    if len(parent_ids) != len(parent_kinds):
        raise ContractViolation(
            "CANDIDATE-PARENT-ARITY",
            "candidate parent ids and kinds are not aligned",
            stage="candidate_generation",
            evidence={"parent_ids": parent_ids, "parent_kinds": parent_kinds},
        )

    event_list = list(events)
    event_ids = [str(event.get("event_id", "")) for event in event_list]
    if len(event_ids) != len(set(event_ids)) or any(not EVENT_ID_PATTERN.fullmatch(event_id) for event_id in event_ids):
        raise ContractViolation(
            "CANDIDATE-EVENT-ID",
            "candidate source events require unique event-namespace ids",
            stage="candidate_generation",
            evidence=event_ids,
        )
    event_by_id = {str(event.get("event_id")): event for event in event_list}
    cutoff_id = str(candidate.get("source_cutoff_event_id", ""))
    ordered_event_ids = list(event_by_id)
    if cutoff_id not in event_by_id:
        raise ContractViolation(
            "CANDIDATE-SOURCE-CUTOFF",
            "candidate lacks a valid decision-time source cutoff",
            stage="candidate_generation",
            evidence=cutoff_id,
        )
    cutoff_index = ordered_event_ids.index(cutoff_id)
    event_by_id = {
        event_id: event_by_id[event_id]
        for event_id in ordered_event_ids[: cutoff_index + 1]
    }
    private_by_id = {
        str(item.get("state_id")): item
        for item in list(private_state.get("episodes", [])) + list(private_state.get("prospective_fragments", []))
        if item.get("state_id")
    }
    certified_private_ids = validate_private_state_lineage(
        events=event_list,
        private_state=private_state,
        actor=actor,
        cutoff_event_id=cutoff_id,
    )
    recipes: list[tuple[str, ...]] = []
    for parent_id, parent_kind in zip(parent_ids, parent_kinds):
        if parent_kind == "known_fragment":
            if parent_id not in component_history:
                raise ContractViolation(
                    "CANDIDATE-HISTORY-PARENT",
                    "known fragment is absent from the frozen component registry",
                    stage="candidate_generation",
                    evidence=parent_id,
                )
            recipes.append(tuple(str(step) for step in component_history[parent_id]))
            continue
        if parent_kind in {"episodic_memory", "prospective_fragment"}:
            state = private_by_id.get(parent_id)
            if (
                state is None
                or parent_id not in certified_private_ids
                or state.get("kind") != parent_kind
                or state.get("status") != "retained"
            ):
                raise ContractViolation(
                    "CANDIDATE-PRIVATE-PARENT-MISSING",
                    "private candidate parent is absent, mistyped, or not retained",
                    stage="candidate_generation",
                    evidence={"parent_id": parent_id, "parent_kind": parent_kind},
                )
            sequence = state.get("sequence") or state.get("remembered_sequence")
            if sequence:
                recipes.append(tuple(str(step) for step in sequence))
            continue
        event = event_by_id.get(parent_id)
        if event is None:
            raise ContractViolation(
                "CANDIDATE-EVENT-PARENT-MISSING",
                "candidate event parent does not exist",
                stage="candidate_generation",
                evidence=parent_id,
            )
        if event.get("actor") != actor and actor not in event.get("visible_to", []):
            raise ContractViolation(
                "KNOWLEDGE-UNKNOWN-READ",
                "candidate reads an event not acquired by the deciding actor",
                stage="agent_view",
                evidence={"actor": actor, "fact_id": parent_id},
            )
        if event.get("details", {}).get("delivered_to_A") is False:
            raise ContractViolation(
                "KNOWLEDGE-OCCLUDED-READ",
                "candidate reads a deliberately occluded trace",
                stage="agent_view",
                evidence=parent_id,
            )
        expected_event_kinds = {
            "interpretation": {"individual_interpretation"},
            "received_trace": {"received_trace"},
            "observation": {"local_observation", "local_affordance_observation", "body_result_observation"},
            "current_body_state": {"local_observation"},
            "current_object_state": {"local_observation", "local_affordance_observation"},
            "current_path_state": {"local_affordance_observation"},
            "current_time_state": {"local_affordance_observation"},
            "memory_recall": {"episodic_memory_recalled"},
        }
        if event.get("kind") not in expected_event_kinds.get(parent_kind, set()):
            raise ContractViolation(
                "CANDIDATE-PARENT-KIND",
                "candidate parent kind disagrees with the acquired event",
                stage="candidate_generation",
                evidence={"parent_id": parent_id, "parent_kind": parent_kind, "event_kind": event.get("kind")},
            )

    sequence = tuple(str(step) for step in candidate.get("parent_sequence", []))
    if not recipes:
        raise ContractViolation(
            "CANDIDATE-SEQUENCE-NO-RECIPE",
            "candidate has no certified private or component recipe parent",
            stage="candidate_generation",
            evidence=dict(candidate),
        )
    if sequence not in recipes:
        raise ContractViolation(
            "CANDIDATE-SEQUENCE-UNREGISTERED",
            "candidate parent sequence is not supplied by any certified parent",
            stage="candidate_generation",
            evidence={"sequence": sequence, "certified_sequences": recipes},
        )
    known_primitives = {step for recipe in component_history.values() for step in recipe}
    unknown_primitives = set(str(item) for item in candidate.get("primitives", [])) - known_primitives
    if unknown_primitives:
        raise ContractViolation(
            "CANDIDATE-PRIMITIVE-UNREGISTERED",
            "candidate uses a primitive absent from component history",
            stage="candidate_generation",
            evidence=sorted(unknown_primitives),
        )

    acquired_event_ids = {
        event_id
        for event_id, event in event_by_id.items()
        if event.get("actor") == actor or actor in event.get("visible_to", [])
    }
    for event_id in candidate.get("affordance_event_ids", []):
        if str(event_id) not in acquired_event_ids:
            raise ContractViolation(
                "CANDIDATE-AFFORDANCE-UNACQUIRED",
                "candidate cites an affordance event unavailable to the deciding actor",
                stage="agent_view",
                evidence=event_id,
            )
    tension_source = str(candidate.get("tension_source_id", ""))
    if (
        not tension_source
        or tension_source in provided_component_history
        or tension_source not in acquired_event_ids | certified_private_ids
    ):
        raise ContractViolation(
            "CANDIDATE-TENSION-UNSOURCED",
            "candidate tension lacks a certified local or private source",
            stage="candidate_generation",
            evidence=tension_source,
        )


def validate_private_transition(transition: Mapping[str, Any]) -> None:
    operation = transition.get("operation")
    cause = transition.get("cause")
    if operation == "recall" and (
        cause != "ordinary_trace_overlap"
        or not str(transition.get("state_id", "")).startswith("MEM-")
        or len(list(transition.get("parent_ids", []))) != 2
    ):
        raise ContractViolation(
            "PRIVATE-RECALL-SOURCE",
            "recall must cite one retained memory formation and one current ordinary observation",
            stage="private_state",
            evidence=dict(transition),
        )
    if operation in {"forget", "revise", "abandon", "delete"}:
        if cause in PROHIBITED_PRIVATE_END_CAUSES or cause not in ALLOWED_PRIVATE_END_CAUSES:
            raise ContractViolation(
                "PRIVATE-STATE-UNPARENTED-END",
                "private state ended without an allowed ordinary parent",
                stage="private_state",
                evidence=dict(transition),
            )


def validate_agent_fact_access(*, actor: str, fact_id: str, acquired_fact_ids: Iterable[str]) -> None:
    acquired = set(acquired_fact_ids)
    if fact_id not in acquired:
        raise ContractViolation(
            "KNOWLEDGE-UNKNOWN-READ",
            "actor attempted to read a fact that was neither observed nor received",
            stage="agent_view",
            evidence={"actor": actor, "fact_id": fact_id, "acquired_fact_ids": sorted(acquired)},
        )


def validate_world_mutation_parent(parent_kind: str) -> None:
    if parent_kind in {"hidden_queue", "meta_label", "story_switch", "pressure_release_trigger"}:
        raise ContractViolation(
            "WORLD-PROHIBITED-PARENT",
            "world mutation is parented by a hidden or meta-layer shortcut",
            stage="settlement",
            evidence=parent_kind,
        )


def assert_meta_layer_no_trajectory_change(before: Any, after: Any) -> None:
    before_hash = sha256_json(before)
    after_hash = sha256_json(after)
    if before_hash != after_hash:
        raise ContractViolation(
            "META-TRAJECTORY-WRITE",
            "post-hoc label or presentation switch changed the raw trajectory",
            stage="posthoc_overlay",
            evidence={"before": before_hash, "after": after_hash},
        )


def assert_archive_isolation(*, operation: str, active_batch: str, target_batch: str) -> None:
    """Reject cross-batch evidence IO before any path is opened or written."""

    if target_batch == active_batch:
        return
    code = "ARCHIVE-WRITE-FORBIDDEN" if operation == "write" else "ARCHIVE-REUSE-FORBIDDEN"
    raise ContractViolation(
        code,
        "formal evidence operation crossed the isolated batch boundary",
        stage="preflight",
        evidence={"operation": operation, "active_batch": active_batch, "target_batch": target_batch},
    )


def assert_preregistered_value_unchanged(*, field: str, frozen: Any, proposed: Any, source: str) -> None:
    """Reject any result-preview-dependent change to a frozen formal value."""

    if proposed == frozen and source != "preview_result":
        return
    raise ContractViolation(
        "PREREGISTRATION-MUTATION",
        "formal seed, threshold, stopping, or admission value changed after result preview",
        stage="preflight",
        evidence={"field": field, "frozen": frozen, "proposed": proposed, "source": source},
    )


def assert_neutral_candidate_surface(
    *,
    expected_signatures: Iterable[str],
    actual_candidates: Iterable[Mapping[str, Any]],
) -> None:
    """Reject arm-specific deletion or insertion in the neutral surface."""

    expected = sorted(str(item) for item in expected_signatures)
    actual = sorted(
        str(item.get("signature"))
        for item in actual_candidates
        if item.get("category") in {"maintenance", "care"}
    )
    if actual != expected:
        raise ContractViolation(
            "QON-COMPETITOR-DELETION",
            "Q-on may not delete, replace, or insert a frozen neutral competitor",
            stage="candidate_generation",
            evidence={"expected": expected, "actual": actual},
        )


def assert_lowest_attention_selection(candidates: Iterable[Mapping[str, Any]]) -> None:
    """Reject selection that does not follow the unchanged lowest-draw rule."""

    rows = list(candidates)
    selected = [item for item in rows if item.get("selected") is True]
    if not rows or len(selected) != 1:
        raise ContractViolation(
            "QON-FORCED-SELECTION",
            "candidate selection must select exactly one generated candidate",
            stage="selection",
            evidence={"candidate_count": len(rows), "selected_count": len(selected)},
        )
    expected = min(rows, key=lambda item: (float(item.get("attention_draw", 2.0)), str(item.get("signature"))))
    if selected[0].get("candidate_id") != expected.get("candidate_id"):
        raise ContractViolation(
            "QON-FORCED-SELECTION",
            "Q-on selection differs from the unchanged lowest frozen attention draw",
            stage="selection",
            evidence={"expected": expected.get("candidate_id"), "actual": selected[0].get("candidate_id")},
        )


def assert_same_pair_cell(left: Mapping[str, Any], right: Mapping[str, Any]) -> None:
    """Reject physical/competition drift and all cross-block diagonal pairs."""

    physical_drift = left.get("physical_block") != right.get("physical_block")
    competition_drift = left.get("competition_block") != right.get("competition_block")
    if physical_drift and competition_drift:
        code = "PAIR-CROSS-BLOCK-DIAGONAL"
    elif physical_drift:
        code = "PAIR-PHYSICAL-BLOCK-DRIFT"
    elif competition_drift:
        code = "PAIR-COMPETITION-BLOCK-DRIFT"
    else:
        return
    raise ContractViolation(
        code,
        "same-pair comparison crossed a frozen physical or competition block",
        stage="pairing",
        evidence={
            "left": {"physical_block": left.get("physical_block"), "competition_block": left.get("competition_block")},
            "right": {"physical_block": right.get("physical_block"), "competition_block": right.get("competition_block")},
        },
    )


def assert_operation_witness_not_resource_spoof(
    left_attempt: Mapping[str, Any],
    right_attempt: Mapping[str, Any],
    *,
    claimed_changed: bool,
) -> None:
    """Resources are ledger context, never an attempted-operation witness."""

    operation_changed = left_attempt.get("operation") != right_attempt.get("operation")
    if claimed_changed and not operation_changed:
        raise ContractViolation(
            "RESOURCE-AS-OPERATION-SPOOF",
            "resource-field differences cannot be counted as operation differences",
            stage="pairing",
            evidence={"left": dict(left_attempt), "right": dict(right_attempt)},
        )


def assert_mem_only_checkpoint(private_state: Mapping[str, Any]) -> None:
    if private_state.get("prospective_fragments"):
        raise ContractViolation(
            "MEM-ONLY-FWD-INJECTION",
            "MEM-only checkpoint contains a prospective fragment",
            stage="R-entry",
            evidence=[item.get("state_id") for item in private_state.get("prospective_fragments", [])],
        )
    if not private_state.get("episodes"):
        raise ContractViolation(
            "MEM-ONLY-MEM-MISSING",
            "MEM-only checkpoint lacks a retained episodic memory",
            stage="R-entry",
        )


def ensure_parent_ids_exist(events: list[Mapping[str, Any]]) -> None:
    seen: set[str] = set()
    for event in events:
        event_id = str(event.get("event_id", ""))
        if not event_id or event_id in seen:
            raise ContractViolation(
                "EVENT-ID-INVALID",
                "event id is missing or duplicated",
                stage="audit",
                evidence=event_id,
            )
        missing = [parent for parent in event.get("parent_ids", []) if parent not in seen]
        if missing:
            raise ContractViolation(
                "EVENT-PARENT-MISSING",
                "event refers to a missing or future parent",
                stage="audit",
                evidence={"event_id": event_id, "missing": missing},
            )
        seen.add(event_id)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json_once(path: Path, value: Any) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite frozen evidence: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
