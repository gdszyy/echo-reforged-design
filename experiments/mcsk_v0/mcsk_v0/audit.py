"""Offline, target-blind audit and paired-counterfactual summaries.

The functions in this module consume already-written JSON-shaped logs.  They
never run the simulator, mutate evidence, or interpret post-hoc social labels
as causes.  A structural audit is deliberately separate from a mechanism
claim: a legal non-formation, non-selection, abandonment, or physical failure
can be structurally ``PASS`` while the corresponding contribution claim is
``INCONCLUSIVE``.
"""

from __future__ import annotations

import copy
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from typing import Any

from .contracts import (
    ACTOR_REQUIRED_EVENT_KINDS,
    ContractViolation,
    EVENT_ID_PATTERN,
    TRUSTED_WORLD_CAUSE_CLASSES,
    WORLD_MUTATION_EVENT_KINDS,
    SCHEMA_VERSION,
    ensure_parent_ids_exist,
    event_provenance_class,
    frozen_component_history_certificate,
    sha256_json,
    validate_agent_fact_access,
    validate_candidate_source_certificate,
    validate_private_state_lineage,
    validate_private_transition,
)


VERDICTS = ("PASS", "FAIL", "INCONCLUSIVE", "NOT ENTERED")
WATER_IDS = {"w0", "r1", "r2", "r3", "r4", "s1", "s2", "s3"}
PEOPLE_IDS = {"A", "B", "D"}
PROHIBITED_ACCESS_KINDS = {
    "global_fact",
    "unobserved_other_state",
    "meta_label",
    "story_switch",
    "hidden_queue",
    "outcome_target",
    "reward_proxy",
}
RAW_COMPONENTS = (
    ("events", "trajectory"),
    ("hard_account", "hard_account"),
    ("private_state", "private_state"),
    ("candidates", "candidate"),
    ("attempts", "attempt"),
    ("settlements", "settlement"),
    ("anchors", "anchors"),
)
PAIR_ID_FIELDS = {"run_id", "arm"}
PAIR_CAUSAL_OUTPUT_FIELDS = {
    "events",
    "candidates",
    "attempts",
    "settlements",
    "hard_account",
    "hard_account_hash",
    "trajectory_hash",
    "b_related_candidate_count",
    "selected_signature",
    "execution_stage",
    "verdict",
    "verdict_scope",
}
DECISION_EVENT_KINDS = {"candidate_selected", "decision_boundary_no_candidate"}
FROZEN_FORMATION_TICKS = (1, 2, 3, 4)
FROZEN_EPISODE_THRESHOLD = 0.28
FROZEN_PROSPECTIVE_THRESHOLD = 0.34


def _difference(stage: str, path: str, left: Any, right: Any, *, code: str | None = None) -> dict[str, Any]:
    result = {"stage": stage, "path": path, "left": left, "right": right}
    if code:
        result["code"] = code
    return result


def _failure(
    comparison: str,
    difference: Mapping[str, Any],
    *,
    arms: Iterable[str] = (),
    slot: Any = None,
    tape: Any = None,
    message: str | None = None,
) -> dict[str, Any]:
    result = {
        "comparison": comparison,
        "slot": slot,
        "tape": tape,
        "arms": list(arms),
        "verdict": "FAIL",
        "earliest_difference": dict(difference),
    }
    if message:
        result["message"] = message
    return result


def _semantic_private_state(state: Any) -> dict[str, Any]:
    if not isinstance(state, Mapping):
        return {"episodes": [], "prospective_fragments": [], "transitions": []}
    return {
        "episodes": list(state.get("episodes", [])),
        "prospective_fragments": list(state.get("prospective_fragments", [])),
        "transitions": [
            item
            for item in state.get("transitions", [])
            if isinstance(item, Mapping) and item.get("operation") != "represent"
        ],
    }


def private_semantic_hash_from_log(state: Any) -> str:
    """Hash the causal private state without representation-only projection."""

    return sha256_json(_semantic_private_state(state))


def _formation_tick(value: Any, *, field: str) -> int:
    text = str(value)
    if len(text) != 2 or not text.startswith("F") or not text[1:].isdigit():
        raise ContractViolation(
            "F-FORMATION-TIME",
            f"{field} is not a frozen formation tick",
            stage="formation",
            evidence=value,
        )
    tick = int(text[1:])
    if tick not in FROZEN_FORMATION_TICKS:
        raise ContractViolation(
            "F-FORMATION-TIME",
            f"{field} is outside F1-F4",
            stage="formation",
            evidence=value,
        )
    return tick


def derive_formation_checkpoint(log: Mapping[str, Any]) -> dict[str, Any]:
    """Reconstruct one F checkpoint from draws, events, and private-state history.

    This is intentionally independent of the simulator's selected eligibility
    and checkpoint fields.  It applies the frozen four-tick formation rule,
    proves each state item against a formation event, reconstructs every tick
    snapshot, and then selects earliest FWD else earliest MEM.
    """

    source_arm = str(log.get("source_arm", ""))
    if source_arm not in {"VIS", "HID"}:
        raise ContractViolation(
            "F-SOURCE-ARM",
            "formation source arm must be VIS or HID",
            stage="formation",
            evidence=source_arm,
        )
    start_state = log.get("start_private_state")
    if start_state != {"episodes": [], "prospective_fragments": [], "transitions": []}:
        raise ContractViolation(
            "F-START-PRIVATE-STATE",
            "formation must start from the frozen empty private state",
            stage="formation",
            evidence=start_state,
        )
    final_state = log.get("private_state")
    snapshots = log.get("formation_ticks")
    events = log.get("events")
    conditions = log.get("random_conditions")
    if not isinstance(final_state, Mapping) or not isinstance(snapshots, list) or not isinstance(events, list) or not isinstance(conditions, Mapping):
        raise ContractViolation(
            "F-FORMATION-SHAPE",
            "formation state, ticks, events, or random conditions are malformed",
            stage="formation",
        )
    expected_private_keys = {"episodes", "prospective_fragments", "transitions", "representation"}
    if set(final_state) != expected_private_keys:
        raise ContractViolation(
            "F-PRIVATE-STATE-SCHEMA",
            "formation private state differs from the frozen domain-independent schema",
            stage="formation",
            evidence=sorted(set(final_state) ^ expected_private_keys),
        )
    if len(snapshots) != len(FROZEN_FORMATION_TICKS):
        raise ContractViolation(
            "F-TICK-CARDINALITY",
            "formation must materialize exactly F1-F4",
            stage="formation",
            evidence=len(snapshots),
        )

    expected_condition_names = {
        f"tick_{tick}.{purpose}"
        for tick in FROZEN_FORMATION_TICKS
        for purpose in ("encode_episode", "form_prospective_fragment")
    }
    if set(conditions) != expected_condition_names:
        raise ContractViolation(
            "F-RANDOM-CONDITION-SET",
            "formation random-condition names differ from the frozen eight draws",
            stage="formation",
            evidence=sorted(set(conditions) ^ expected_condition_names),
        )

    event_rows = [event for event in events if isinstance(event, Mapping)]
    if len(event_rows) != len(events):
        raise ContractViolation("F-EVENT-SHAPE", "formation events must be objects", stage="formation")
    allowed_f_kinds = {
        "frozen_random_conditions_considered",
        "episodic_memory_formed",
        "prospective_fragment_formed",
    }
    for event in event_rows:
        event_time = str(event.get("time", ""))
        if event_time.startswith("F"):
            _formation_tick(event_time, field="event.time")
            if event.get("kind") not in allowed_f_kinds:
                raise ContractViolation(
                    "F-UNREGISTERED-COGNITION-EVENT",
                    "formation tick contains an event outside the frozen formation chain",
                    stage="formation",
                    evidence=event.get("kind"),
                )

    fixture_events = [event for event in event_rows if event.get("kind") == "fixture_initial_state"]
    trace_events = [
        event
        for event in event_rows
        if event.get("kind") == "individual_interpretation" and str(event.get("time")) == "T0" and event.get("actor") == "A"
    ]
    expected_actor = "B" if source_arm == "VIS" else "unresolved_actor"
    if (
        len(fixture_events) != 1
        or fixture_events[0].get("details", {}).get("source_identity_visible_to_A") is not (source_arm == "VIS")
        or len(trace_events) != 1
        or trace_events[0].get("details", {}).get("perceived_actor") != expected_actor
    ):
        raise ContractViolation(
            "F-SOURCE-IDENTITY",
            "T0 source identity does not match the frozen VIS/HID arm",
            stage="formation",
        )

    episode_tick: int | None = None
    prospective_tick: int | None = None
    for tick in FROZEN_FORMATION_TICKS:
        encode_name = f"tick_{tick}.encode_episode"
        prospective_name = f"tick_{tick}.form_prospective_fragment"
        try:
            encode_draw = float(conditions[encode_name])
            prospective_draw = float(conditions[prospective_name])
        except (TypeError, ValueError) as exc:
            raise ContractViolation(
                "F-RANDOM-CONDITION-VALUE",
                "formation draw is not numeric",
                stage="formation",
                evidence={encode_name: conditions.get(encode_name), prospective_name: conditions.get(prospective_name)},
            ) from exc
        random_events = [
            event
            for event in event_rows
            if event.get("kind") == "frozen_random_conditions_considered" and str(event.get("time")) == f"F{tick}"
        ]
        expected_details = {encode_name: encode_draw, prospective_name: prospective_draw}
        if len(random_events) != 1 or random_events[0].get("actor") != "A" or random_events[0].get("details") != expected_details:
            raise ContractViolation(
                "F-RANDOM-EVENT",
                "formation draw lacks one exact random-considered event",
                stage="formation",
                evidence={"tick": tick, "count": len(random_events)},
            )
        if episode_tick is None and encode_draw < FROZEN_EPISODE_THRESHOLD:
            episode_tick = tick
        if (
            episode_tick is not None
            and prospective_tick is None
            and source_arm == "VIS"
            and prospective_draw < FROZEN_PROSPECTIVE_THRESHOLD
        ):
            prospective_tick = tick

    semantic_final = _semantic_private_state(final_state)
    episodes = semantic_final["episodes"]
    fragments = semantic_final["prospective_fragments"]
    transitions = semantic_final["transitions"]
    if len(episodes) != (1 if episode_tick is not None else 0):
        raise ContractViolation(
            "F-EPISODE-DRAW-RULE",
            "episodic-memory formation disagrees with the frozen encode draws",
            stage="formation",
            evidence={"expected_tick": episode_tick, "count": len(episodes)},
        )
    if len(fragments) != (1 if prospective_tick is not None else 0):
        raise ContractViolation(
            "F-PROSPECTIVE-DRAW-RULE",
            "prospective-fragment formation disagrees with the frozen prospective draws",
            stage="formation",
            evidence={"expected_tick": prospective_tick, "count": len(fragments)},
        )
    episode = episodes[0] if episodes else None
    fragment = fragments[0] if fragments else None
    if episode is not None and (
        not isinstance(episode, Mapping)
        or episode.get("formed_at") != f"F{episode_tick}"
        or episode.get("source_actor") != expected_actor
    ):
        raise ContractViolation(
            "F-EPISODE-DRAW-RULE",
            "formed episode has the wrong tick or source identity",
            stage="formation",
            evidence=episode,
        )
    if fragment is not None and (
        not isinstance(fragment, Mapping)
        or fragment.get("formed_at") != f"F{prospective_tick}"
        or fragment.get("target_actor") != "B"
    ):
        raise ContractViolation(
            "F-PROSPECTIVE-DRAW-RULE",
            "formed prospective fragment has the wrong tick or target binding",
            stage="formation",
            evidence=fragment,
        )

    expected_transitions: list[dict[str, Any]] = []
    for tick in FROZEN_FORMATION_TICKS:
        if episode is not None and tick == episode_tick:
            expected_transitions.append(
                {
                    "time": f"F{tick}",
                    "operation": "form",
                    "state_id": episode["state_id"],
                    "cause": "actual_observation_consolidation",
                    "parent_ids": [episode["source_trace_id"]],
                }
            )
        if fragment is not None and tick == prospective_tick:
            expected_transitions.append(
                {
                    "time": f"F{tick}",
                    "operation": "form",
                    "state_id": fragment["state_id"],
                    "cause": "one_adjacent_role_binding_permutation",
                    "parent_ids": [fragment["parent_episode_id"]],
                }
            )
        for item in [candidate for candidate in (episode, fragment) if candidate is not None]:
            formed_tick = _formation_tick(item.get("formed_at"), field="private_state.formed_at")
            if formed_tick <= tick:
                expected_transitions.append(
                    {
                        "time": f"F{tick}",
                        "operation": "retain",
                        "state_id": item["state_id"],
                        "cause": "no_ordinary_end_parent_observed",
                        "parent_ids": [item.get("source_trace_id") or item.get("parent_episode_id")],
                    }
                )
    if transitions != expected_transitions:
        raise ContractViolation(
            "F-TRANSITION-RECONSTRUCTION",
            "formation transitions do not equal the frozen form/retain sequence",
            stage="formation",
        )

    episode_events = [event for event in event_rows if event.get("kind") == "episodic_memory_formed"]
    fragment_events = [event for event in event_rows if event.get("kind") == "prospective_fragment_formed"]
    if len(episode_events) != len(episodes) or len(fragment_events) != len(fragments):
        raise ContractViolation(
            "F-FORMATION-EVENT-CARDINALITY",
            "formation event count differs from private-state item count",
            stage="formation",
        )
    if not event_rows:
        raise ContractViolation("F-EVENT-SHAPE", "formation event history is empty", stage="formation")
    validate_private_state_lineage(
        events=event_rows,
        private_state=semantic_final,
        actor="A",
        cutoff_event_id=str(event_rows[-1].get("event_id")),
    )

    state_extras = {
        key: copy.deepcopy(value)
        for key, value in final_state.items()
        if key not in {"episodes", "prospective_fragments", "transitions"}
    }
    derived_snapshots: list[dict[str, Any]] = []
    for index, tick in enumerate(FROZEN_FORMATION_TICKS):
        snapshot = snapshots[index]
        if not isinstance(snapshot, Mapping) or set(snapshot) != {"tick", "eligibility", "private_state", "private_semantic_hash"}:
            raise ContractViolation(
                "F-SNAPSHOT-SHAPE",
                "formation snapshot has unexpected fields",
                stage="formation",
                evidence={"tick": tick},
            )
        expected_state = {
            "episodes": copy.deepcopy(episodes if episode_tick is not None and episode_tick <= tick else []),
            "prospective_fragments": copy.deepcopy(
                fragments if prospective_tick is not None and prospective_tick <= tick else []
            ),
            "transitions": copy.deepcopy(
                [transition for transition in expected_transitions if _formation_tick(transition["time"], field="transition.time") <= tick]
            ),
            **copy.deepcopy(state_extras),
        }
        has_memory = bool(expected_state["episodes"] and expected_state["episodes"][0].get("source_actor") == "B")
        has_forward = bool(
            expected_state["prospective_fragments"]
            and expected_state["prospective_fragments"][0].get("target_actor") == "B"
        )
        derived_eligibility = "FWD" if has_forward else ("MEM" if has_memory else "NONE")
        expected_hash = private_semantic_hash_from_log(expected_state)
        if (
            snapshot.get("tick") != tick
            or snapshot.get("private_state") != expected_state
            or snapshot.get("private_semantic_hash") != expected_hash
            or snapshot.get("eligibility") != derived_eligibility
        ):
            raise ContractViolation(
                "F-SNAPSHOT-RECONSTRUCTION",
                "formation snapshot differs from independently reconstructed state",
                stage="formation",
                evidence={"tick": tick, "derived_eligibility": derived_eligibility},
            )
        tick_events = [event for event in event_rows if str(event.get("time")) == f"F{tick}"]
        if not tick_events:
            raise ContractViolation("F-TICK-EVENT-MISSING", "formation tick lacks event evidence", stage="formation", evidence=tick)
        validate_private_state_lineage(
            events=event_rows,
            private_state=_semantic_private_state(expected_state),
            actor="A",
            cutoff_event_id=str(tick_events[-1].get("event_id")),
        )
        derived_snapshots.append(
            {
                "tick": tick,
                "eligibility": derived_eligibility,
                "private_state": expected_state,
                "private_semantic_hash": expected_hash,
            }
        )

    if log.get("private_state") != derived_snapshots[-1]["private_state"] or log.get("control_checkpoint") != derived_snapshots[-1]:
        raise ContractViolation(
            "F-FINAL-CHECKPOINT",
            "final private state/control checkpoint differs from F4",
            stage="formation",
        )
    selected = next((snapshot for snapshot in derived_snapshots if snapshot["eligibility"] == "FWD"), None)
    if selected is None:
        selected = next((snapshot for snapshot in derived_snapshots if snapshot["eligibility"] == "MEM"), None)
    if source_arm == "VIS":
        eligibility = str(selected["eligibility"]) if selected is not None else "NONE"
        expected_checkpoint = selected
        expected_verdict = "PASS" if selected is not None else "INCONCLUSIVE"
        expected_memory_claim = "PASS" if eligibility in {"MEM", "FWD"} else "INCONCLUSIVE"
        expected_prospective_claim = "PASS" if eligibility == "FWD" else "INCONCLUSIVE"
    else:
        eligibility = "CONTROL_ONLY"
        expected_checkpoint = None
        expected_verdict = "PASS"
        expected_memory_claim = "NOT ENTERED"
        expected_prospective_claim = "NOT ENTERED"
    if log.get("eligibility") != eligibility or log.get("checkpoint") != expected_checkpoint:
        raise ContractViolation(
            "F-CHECKPOINT-SELECTION",
            "declared eligibility/checkpoint differs from earliest-FWD-else-earliest-MEM",
            stage="formation",
            evidence={"expected_eligibility": eligibility},
        )
    if (
        log.get("verdict") != expected_verdict
        or log.get("memory_claim") != expected_memory_claim
        or log.get("prospective_claim") != expected_prospective_claim
    ):
        raise ContractViolation(
            "F-CLAIM-CLASSIFICATION",
            "formation verdict/claim classification differs from derived checkpoint",
            stage="formation",
        )
    return {
        "eligibility": eligibility,
        "checkpoint": copy.deepcopy(expected_checkpoint),
        "control_checkpoint": copy.deepcopy(derived_snapshots[-1]),
        "snapshots": derived_snapshots,
    }


def validate_r_private_state_contract(
    log: Mapping[str, Any],
    *,
    source_checkpoint: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Bind an entered R log's replay start, hashes, and state continuity."""

    start_state = log.get("start_private_state")
    final_state = log.get("private_state")
    if not isinstance(start_state, Mapping) or not isinstance(final_state, Mapping):
        raise ContractViolation(
            "R-PRIVATE-STATE-SHAPE",
            "entered R log lacks concrete start/final private-state objects",
            stage="R-entry",
        )
    expected_private_keys = {"episodes", "prospective_fragments", "transitions", "representation"}
    if set(start_state) != expected_private_keys or set(final_state) != expected_private_keys:
        raise ContractViolation(
            "R-PRIVATE-STATE-SCHEMA",
            "R start/final private state differs from the frozen schema",
            stage="private_state",
        )
    start_hash = private_semantic_hash_from_log(start_state)
    end_hash = private_semantic_hash_from_log(final_state)
    if log.get("start_private_semantic_hash") != start_hash:
        raise ContractViolation(
            "R-START-PRIVATE-HASH",
            "R start semantic hash differs from its concrete start state",
            stage="R-entry",
        )
    if log.get("end_private_semantic_hash") != end_hash:
        raise ContractViolation(
            "R-END-PRIVATE-HASH",
            "R end semantic hash differs from its concrete final state",
            stage="private_state",
        )
    anchors = log.get("anchors")
    if not isinstance(anchors, Mapping) or anchors.get("checkpoint_semantic_hash") != start_hash:
        raise ContractViolation(
            "R-CHECKPOINT-ANCHOR-HASH",
            "R checkpoint anchor is not the concrete start-state semantic hash",
            stage="R-entry",
        )
    if source_checkpoint is not None:
        if start_state != source_checkpoint.get("private_state") or start_hash != source_checkpoint.get("private_semantic_hash"):
            raise ContractViolation(
                "R-START-CHECKPOINT-CONTENT",
                "R concrete start state differs from the selected F checkpoint",
                stage="R-entry",
            )

    semantic_start = _semantic_private_state(start_state)
    semantic_final = _semantic_private_state(final_state)
    if semantic_final["episodes"] != semantic_start["episodes"] or semantic_final["prospective_fragments"] != semantic_start["prospective_fragments"]:
        raise ContractViolation(
            "R-PRIVATE-ITEM-CONTINUITY",
            "R introduced, deleted, or changed a private item after checkpoint replay",
            stage="private_state",
        )
    start_transitions = list(start_state.get("transitions", []))
    final_transitions = list(final_state.get("transitions", []))
    if any(not isinstance(item, Mapping) for item in start_transitions + final_transitions):
        raise ContractViolation(
            "R-PRIVATE-TRANSITION-SHAPE",
            "R start/final private transitions must be objects",
            stage="private_state",
        )
    if final_transitions[: len(start_transitions)] != start_transitions:
        raise ContractViolation(
            "R-PRIVATE-TRANSITION-PREFIX",
            "R final private transitions do not retain the checkpoint prefix",
            stage="private_state",
        )
    events = [event for event in log.get("events", []) if isinstance(event, Mapping)]
    representation_events = [event for event in events if event.get("kind") == "fidelity_representation_selected"]
    pressure_events = {
        time: [
            event
            for event in events
            if event.get("kind") == "blocked_route_and_channel_observed" and str(event.get("time")) == time
        ]
        for time in ("T1", "T2")
    }
    fidelity = str(log.get("fidelity", ""))
    if fidelity not in {"high", "low"} or len(representation_events) != 1:
        raise ContractViolation(
            "R-FIDELITY-REPRESENTATION",
            "R lacks one frozen high/low representation event",
            stage="private_state",
        )
    representation_event = representation_events[0]
    if (
        str(representation_event.get("time")) != "T1"
        or representation_event.get("actor") != "A"
        or representation_event.get("details") != {"fidelity": fidelity, "semantic_hash": start_hash}
        or any(len(matches) != 1 for matches in pressure_events.values())
    ):
        raise ContractViolation(
            "R-FIDELITY-REPRESENTATION",
            "R representation/pressure evidence differs from the frozen T1-T2 chain",
            stage="private_state",
        )
    expected_additions: list[dict[str, Any]] = [
        {
            "time": "T1",
            "operation": "represent",
            "state_id": "PRIVATE-STATE-BUNDLE",
            "cause": "fidelity_projection_only",
            "parent_ids": [],
        }
    ]
    items = list(semantic_start["episodes"]) + list(semantic_start["prospective_fragments"])
    for time in ("T1", "T2"):
        pressure_id = pressure_events[time][0].get("event_id")
        for item in items:
            expected_additions.append(
                {
                    "time": time,
                    "operation": "retain",
                    "state_id": item["state_id"],
                    "cause": "blocked_affordance_is_not_state_end",
                    "parent_ids": [pressure_id],
                }
            )
    if final_transitions[len(start_transitions) :] != expected_additions:
        raise ContractViolation(
            "R-PRIVATE-TRANSITION-CONTINUITY",
            "R post-checkpoint transitions are not the frozen represent/T1/T2 retain additions",
            stage="private_state",
        )
    if fidelity == "low":
        expected_representation = {
            "fidelity": "low",
            "semantic_hash": start_hash,
            "episode_count": len(items[: len(semantic_start["episodes"])]),
            "fragment_count": len(semantic_start["prospective_fragments"]),
        }
    else:
        expected_representation = {
            "fidelity": "high",
            "semantic_hash": start_hash,
            "episodes": copy.deepcopy(semantic_start["episodes"]),
            "prospective_fragments": copy.deepcopy(semantic_start["prospective_fragments"]),
        }
    if final_state.get("representation") != expected_representation:
        raise ContractViolation(
            "R-FIDELITY-REPRESENTATION",
            "R final representation differs from the frozen fidelity projection",
            stage="private_state",
        )
    formation_events = [event for event in events if str(event.get("time", "")).startswith("F")]
    if formation_events:
        validate_private_state_lineage(
            events=events,
            private_state=semantic_start,
            actor="A",
            cutoff_event_id=str(formation_events[-1].get("event_id")),
        )
    return {"start_private_semantic_hash": start_hash, "end_private_semantic_hash": end_hash}


def _first_deep_difference(left: Any, right: Any, path: str = "$") -> dict[str, Any] | None:
    if type(left) is not type(right):
        return {"path": path, "left": left, "right": right}
    if isinstance(left, Mapping):
        left_keys = set(left)
        right_keys = set(right)
        if left_keys != right_keys:
            key = sorted(left_keys ^ right_keys, key=str)[0]
            return {
                "path": f"{path}.{key}",
                "left": left.get(key, "<missing>"),
                "right": right.get(key, "<missing>"),
            }
        for key in sorted(left_keys, key=str):
            found = _first_deep_difference(left[key], right[key], f"{path}.{key}")
            if found:
                return found
        return None
    if isinstance(left, (list, tuple)):
        if len(left) != len(right):
            return {"path": f"{path}.length", "left": len(left), "right": len(right)}
        for index, (left_item, right_item) in enumerate(zip(left, right)):
            found = _first_deep_difference(left_item, right_item, f"{path}[{index}]")
            if found:
                return found
        return None
    if left != right:
        return {"path": path, "left": left, "right": right}
    return None


def _structural_failure(log: Any, stage: str, code: str, message: str, evidence: Any = None) -> dict[str, Any]:
    return {
        "run_id": log.get("run_id") if isinstance(log, Mapping) else None,
        "batch": log.get("batch") if isinstance(log, Mapping) else None,
        "verdict": "FAIL",
        "checks": {stage: "FAIL"},
        "failures": [{"code": code, "stage": stage, "message": message, "evidence": evidence}],
        "earliest_difference": _difference(stage, "$", evidence, None, code=code),
    }


def _validate_event_shape(events: Any) -> list[Mapping[str, Any]]:
    if not isinstance(events, list):
        raise ContractViolation("LOG-EVENTS-TYPE", "events must be a list", stage="structure")
    for index, event in enumerate(events):
        if not isinstance(event, Mapping):
            raise ContractViolation("LOG-EVENT-TYPE", "event must be an object", stage="structure", evidence=index)
        missing = {
            "event_id",
            "time",
            "kind",
            "parent_ids",
            "details",
            "world_delta",
            "visible_to",
            "provenance_class",
            "world_mutation_authorized",
        } - set(event)
        if missing:
            raise ContractViolation(
                "LOG-EVENT-FIELDS",
                "event lacks required fields",
                stage="structure",
                evidence={"index": index, "missing": sorted(missing)},
            )
        if not isinstance(event["parent_ids"], list) or not isinstance(event["visible_to"], list):
            raise ContractViolation("LOG-EVENT-LISTS", "event parent/visibility fields must be lists", stage="structure", evidence=index)
        if not isinstance(event["details"], Mapping) or not isinstance(event["world_delta"], Mapping):
            raise ContractViolation("LOG-EVENT-MAPS", "event details/world_delta must be objects", stage="structure", evidence=index)
        event_id = str(event.get("event_id", ""))
        if not EVENT_ID_PATTERN.fullmatch(event_id):
            raise ContractViolation(
                "LOG-EVENT-ID",
                "event id is outside the frozen E#### namespace",
                stage="structure",
                evidence={"index": index, "event_id": event_id},
            )
    event_ids = [str(event["event_id"]) for event in events]
    if len(event_ids) != len(set(event_ids)):
        raise ContractViolation("LOG-EVENT-ID", "event ids are duplicated", stage="structure", evidence=event_ids)
    return events


ACTION_PARENT_KINDS = {
    "release_and_move_object",
    "object_move",
    "sourced_local_supply_transfer",
    "object_grasped",
    "object_released",
    "consume_object",
    "person_move",
    "time_allocation",
    "physical_signal_emitted",
    "physical_body_and_container_trace_exists",
    "physical_attempt_started",
    "object_release_failed",
    "individual_interpretation",
    "episodic_memory_formed",
    "prospective_fragment_formed",
    "fidelity_representation_selected",
    "candidate_boundary_constrained",
    "candidate_selected",
    "candidate_abandoned",
    "decision_boundary_no_candidate",
    "decision_boundary_closed",
    "decision_boundary_completed",
    "frozen_random_conditions_considered",
}
AUDIT_INTERNAL_A_PRIVATE_EVENT_KINDS = frozenset(
    {
        "individual_interpretation",
        "episodic_memory_formed",
        "prospective_fragment_formed",
        "fidelity_representation_selected",
        "candidate_boundary_constrained",
        "candidate_selected",
        "candidate_abandoned",
        "decision_boundary_no_candidate",
        "decision_boundary_closed",
        "decision_boundary_completed",
        "frozen_random_conditions_considered",
    }
)
AUDIT_ACTOR_OWNED_OBSERVATION_EVENT_KINDS = frozenset(
    {
        "initial_local_object_state",
        "local_observation",
        "body_result_observation",
        "local_affordance_observation",
        "received_trace",
        "blocked_route_and_channel_observed",
    }
)
AUDIT_ACTOR_OWNED_SENSORY_SOURCE_EVENT_KINDS = frozenset(
    {"physical_signal_emitted", "physical_body_and_container_trace_exists"}
)
TIMED_A_EFFECT_KINDS = {
    "object_move",
    "sourced_local_supply_transfer",
    "object_grasped",
    "object_released",
    "consume_object",
    "person_move",
    "physical_signal_emitted",
    "physical_attempt_started",
    "object_release_failed",
}


def _event_ancestors(event: Mapping[str, Any], event_by_id: Mapping[str, Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    pending = [str(parent_id) for parent_id in event.get("parent_ids", [])]
    visited: set[str] = set()
    result: list[Mapping[str, Any]] = []
    while pending:
        parent_id = pending.pop()
        if parent_id in visited:
            continue
        visited.add(parent_id)
        parent = event_by_id.get(parent_id)
        if parent is None:
            raise ContractViolation("EVENT-PARENT-MISSING", "event ancestry is incomplete", stage="causal_provenance", evidence=parent_id)
        result.append(parent)
        pending.extend(str(item) for item in parent.get("parent_ids", []))
    return result


def _audit_allows_sensory_bridge(event: Mapping[str, Any], parent: Mapping[str, Any]) -> bool:
    """Independently recognize the two frozen B-to-A sensory boundaries."""

    bridge_kinds = {
        "received_trace": "physical_signal_emitted",
        "local_observation": "physical_body_and_container_trace_exists",
    }
    return (
        len(event.get("parent_ids", [])) == 1
        and event.get("actor") == "A"
        and bridge_kinds.get(str(event.get("kind"))) == parent.get("kind")
        and parent.get("actor") == "B"
        and parent.get("visible_to") == ["B"]
        and event.get("details", {}).get("delivered_to_A") is True
        and str(event.get("time")) == str(parent.get("time"))
        and event.get("visible_to") == ["A"]
    )


def _validate_closed_trace_outcome_shape(
    event: Mapping[str, Any],
    event_by_id: Mapping[str, Mapping[str, Any]],
) -> None:
    kind = str(event.get("kind"))
    parent_ids = [str(parent_id) for parent_id in event.get("parent_ids", [])]
    parent = event_by_id.get(parent_ids[0]) if len(parent_ids) == 1 else None
    occlusion_shapes = {
        "signal_trace_occluded": ("physical_signal_emitted", "matched_channel_screen"),
        "visual_trace_occluded": ("physical_body_and_container_trace_exists", "matched_visual_screen"),
    }
    if kind in occlusion_shapes:
        expected_parent_kind, expected_occlusion = occlusion_shapes[kind]
        if not (
            parent is not None
            and parent.get("kind") == expected_parent_kind
            and parent.get("actor") == "B"
            and parent.get("visible_to") == ["B"]
            and event.get("actor") is None
            and event.get("visible_to") == []
            and str(event.get("time")) == str(parent.get("time"))
            and event.get("details") == {"delivered_to_A": False, "occlusion": expected_occlusion}
        ):
            raise ContractViolation(
                "TRACE-OCCLUSION-SHAPE",
                "occluded trace is not an exact actorless invisible negative-delivery record",
                stage="forbidden_access",
                evidence={"event_id": event.get("event_id"), "kind": kind},
            )
        return

    if kind in {"signal_trace_received", "signal_path_noise"}:
        delivered = kind == "signal_trace_received"
        if not (
            parent is not None
            and parent.get("kind") == "physical_signal_emitted"
            and parent.get("actor") == "A"
            and parent.get("visible_to") == ["A"]
            and str(event.get("time")) == str(parent.get("time"))
            and event.get("details") == {"delivered": delivered}
            and (
                (delivered and event.get("actor") == "B" and event.get("visible_to") == ["B"])
                or (not delivered and event.get("actor") is None and event.get("visible_to") == [])
            )
        ):
            raise ContractViolation(
                "SIGNAL-SETTLEMENT-TRACE-SHAPE",
                "signal settlement trace disagrees with the exact A-to-B delivery boundary",
                stage="forbidden_access",
                evidence={"event_id": event.get("event_id"), "kind": kind},
            )


def _validate_closed_actorless_physical_fact_shape(
    event: Mapping[str, Any],
    event_by_id: Mapping[str, Mapping[str, Any]],
) -> None:
    kind = str(event.get("kind"))
    parent_ids = [str(parent_id) for parent_id in event.get("parent_ids", [])]
    parent = event_by_id.get(parent_ids[0]) if len(parent_ids) == 1 else None
    if kind == "local_cistern_supply_available":
        if not (
            parent is not None
            and parent.get("kind") == "barrier_removed"
            and parent.get("details", {}).get("open") is True
            and parent.get("world_delta", {}).get("route_open") is True
            and parent.get("world_delta", {}).get("channel_open") is True
            and str(event.get("time")) == "T3"
            and str(parent.get("time")) == "T3"
            and event.get("actor") is None
            and event.get("visible_to") == ["A"]
            and event.get("details") == {"portions": ["s1", "s2", "s3"], "destination": "A-holding"}
        ):
            raise ContractViolation(
                "ACTORLESS-PHYSICAL-FACT-SHAPE",
                "local supply fact lacks the exact open-barrier source and A visibility",
                stage="forbidden_access",
                evidence={"event_id": event.get("event_id"), "kind": kind},
            )
        return

    if kind == "attempt_blocked_by_loose_surface" and not (
        parent is not None
        and parent.get("kind") == "physical_attempt_started"
        and parent.get("actor") == "A"
        and parent.get("visible_to") == ["A"]
        and str(event.get("time")) == str(parent.get("time"))
        and event.get("actor") is None
        and event.get("visible_to") == ["A"]
        and event.get("details") == {"route_remains_open_after_window": True, "attempt_completed": False}
    ):
        raise ContractViolation(
            "ACTORLESS-PHYSICAL-FACT-SHAPE",
            "attempt-blocked fact lacks the exact A attempt source and A visibility",
            stage="forbidden_access",
            evidence={"event_id": event.get("event_id"), "kind": kind},
        )


def _validate_observation_parent_access(
    event: Mapping[str, Any],
    event_by_id: Mapping[str, Mapping[str, Any]],
) -> None:
    parent_ids = [str(parent_id) for parent_id in event.get("parent_ids", [])]
    if not parent_ids:
        raise ContractViolation(
            "EVENT-PARENT-MISSING",
            "actor observation requires a sourced parent",
            stage="forbidden_access",
            evidence={"event_id": event.get("event_id"), "kind": event.get("kind")},
        )
    actor = str(event.get("actor"))
    for parent_id in parent_ids:
        parent = event_by_id[parent_id]
        if parent.get("actor") == actor or actor in parent.get("visible_to", []):
            continue
        if _audit_allows_sensory_bridge(event, parent):
            continue
        raise ContractViolation(
            "KNOWLEDGE-UNKNOWN-READ",
            "actor observation directly uses a fact not acquired by that actor",
            stage="forbidden_access",
            evidence={"event_id": event.get("event_id"), "actor": actor, "parent_id": parent_id},
        )


def _validate_event_provenance_access_and_time(events: list[Mapping[str, Any]]) -> None:
    event_by_id = {str(event["event_id"]): event for event in events}
    for event in events:
        event_id = str(event["event_id"])
        kind = str(event.get("kind"))
        expected_provenance = event_provenance_class(kind)
        if expected_provenance == "untrusted" or event.get("provenance_class") != expected_provenance:
            raise ContractViolation(
                "EVENT-PROVENANCE-INVALID",
                "event provenance is unregistered or disagrees with the closed registry",
                stage="causal_provenance",
                evidence={"event_id": event_id, "kind": kind, "expected": expected_provenance, "actual": event.get("provenance_class")},
            )

        details = event.get("details", {})
        delta = event.get("world_delta", {})
        if "access_kind" in details or details.get("reads_unobserved_other_state") is True:
            raise ContractViolation(
                "EVENT-UNTRUSTED-ACCESS-METADATA",
                "formal event declares an alternate or unobserved access channel",
                stage="forbidden_access",
                evidence={"event_id": event_id, "details": details},
            )
        if kind in ACTOR_REQUIRED_EVENT_KINDS and event.get("actor") not in PEOPLE_IDS:
            raise ContractViolation(
                "EVENT-ACTOR-REQUIRED",
                "event kind requires one of the frozen concrete actors",
                stage="causal_provenance",
                evidence={"event_id": event_id, "kind": kind, "actor": event.get("actor")},
            )
        if kind in AUDIT_ACTOR_OWNED_OBSERVATION_EVENT_KINDS and event.get("visible_to") != [event.get("actor")]:
            raise ContractViolation(
                "OBSERVATION-OWNERSHIP-SHAPE",
                "actor-owned observation is not visible to exactly its observer",
                stage="forbidden_access",
                evidence={"event_id": event_id, "kind": kind, "actor": event.get("actor"), "visible_to": event.get("visible_to")},
            )
        if kind in AUDIT_ACTOR_OWNED_SENSORY_SOURCE_EVENT_KINDS and event.get("visible_to") != [event.get("actor")]:
            raise ContractViolation(
                "SENSORY-SOURCE-OWNERSHIP-SHAPE",
                "physical sensory source is not visible to exactly its emitter or source owner",
                stage="forbidden_access",
                evidence={"event_id": event_id, "kind": kind, "actor": event.get("actor"), "visible_to": event.get("visible_to")},
            )
        if kind in AUDIT_INTERNAL_A_PRIVATE_EVENT_KINDS and (
            event.get("actor") != "A" or event.get("visible_to") != []
        ):
            raise ContractViolation(
                "INTERNAL-A-PRIVATE-EVENT-SHAPE",
                "internal cognition, private-state, decision, and random events are not A-owned and invisible",
                stage="forbidden_access",
                evidence={"event_id": event_id, "kind": kind, "actor": event.get("actor"), "visible_to": event.get("visible_to")},
            )
        expected_world_authorized = kind == "fixture_initial_state" or kind in WORLD_MUTATION_EVENT_KINDS
        if event.get("world_mutation_authorized") is not expected_world_authorized:
            raise ContractViolation(
                "WORLD-MUTATION-AUTHORIZATION",
                "event world-mutation authorization flag disagrees with its registered kind",
                stage="causal_provenance",
                evidence={"event_id": event_id, "kind": kind},
            )
        if kind == "fixture_initial_state":
            current_index = next((index for index, item in enumerate(events) if item.get("event_id") == event_id), -1)
            if (
                current_index != 0
                or event.get("actor") is not None
                or event.get("visible_to")
                or event.get("parent_ids")
                or set(delta) != {"initial_hard_account"}
            ):
                raise ContractViolation("FIXTURE-INITIAL-SHAPE", "initial fixture event is malformed", stage="causal_provenance", evidence=event_id)
        elif kind == "initial_local_object_state":
            parent_ids = [str(item) for item in event.get("parent_ids", [])]
            parent = event_by_id.get(parent_ids[0]) if len(parent_ids) == 1 else None
            initial = (parent or {}).get("world_delta", {}).get("initial_hard_account", {})
            object_id = str(details.get("object_id", ""))
            initial_object = initial.get("objects", {}).get(object_id, {})
            current_index = next((index for index, item in enumerate(events) if item.get("event_id") == event_id), -1)
            if (
                current_index != 1
                or (
                parent is None
                or parent.get("kind") != "fixture_initial_state"
                or set(details) != {"object_id", "location"}
                or details.get("location") != initial_object.get("location")
                or details.get("location") != f"{event.get('actor')}-holding"
                or event.get("visible_to") != [event.get("actor")]
                or delta
                )
            ):
                raise ContractViolation(
                    "FIXTURE-LOCAL-FACT-SHAPE",
                    "initial local fact is not a narrow actor-owned fixture observation",
                    stage="causal_provenance",
                    evidence=event_id,
                )
        elif kind in WORLD_MUTATION_EVENT_KINDS:
            if not delta:
                raise ContractViolation("WORLD-MUTATION-DELTA-MISSING", "world event has no hard-ledger delta", stage="causal_provenance", evidence=event_id)
        elif delta:
            raise ContractViolation("WORLD-MUTATION-UNAUTHORIZED", "non-world event writes the hard ledger", stage="causal_provenance", evidence=event_id)
        if kind == "time_allocation" and (
            delta.get("time_allocation") != details
            or details.get("actor") != event.get("actor")
            or details.get("time") != event.get("time")
        ):
            raise ContractViolation(
                "TIME-ALLOCATION-UNSOURCED",
                "time allocation event does not exactly mirror its hard-ledger entry",
                stage="conservation",
                evidence=event_id,
            )
        if kind == "person_move":
            person_delta = delta.get("person", {})
            if set(person_delta) != {event.get("actor")} or details.get("destination") != person_delta[event.get("actor")].get("location"):
                raise ContractViolation("POSITION-ACTOR-DELTA", "person movement actor and delta disagree", stage="conservation", evidence=event_id)

        actor = event.get("actor")
        if kind in {"signal_trace_occluded", "visual_trace_occluded", "signal_trace_received", "signal_path_noise"}:
            _validate_closed_trace_outcome_shape(event, event_by_id)
        if kind in {"local_cistern_supply_available", "attempt_blocked_by_loose_surface"}:
            _validate_closed_actorless_physical_fact_shape(event, event_by_id)
        direct_fixture_parents = [
            parent_id
            for parent_id in event.get("parent_ids", [])
            if event_provenance_class(str(event_by_id[str(parent_id)].get("kind"))) == "fixture"
        ]
        if expected_provenance == "observation" and kind != "initial_local_object_state" and direct_fixture_parents:
            raise ContractViolation(
                "OBSERVATION-FIXTURE-BYPASS",
                "ordinary observation reads the global fixture event directly",
                stage="forbidden_access",
                evidence={"event_id": event_id, "parents": direct_fixture_parents},
            )
        if actor is not None and kind != "initial_local_object_state" and expected_provenance == "observation":
            _validate_observation_parent_access(event, event_by_id)
        if actor is not None and kind in ACTION_PARENT_KINDS:
            if kind in {"physical_signal_emitted", "physical_body_and_container_trace_exists"} and not event.get("parent_ids"):
                raise ContractViolation(
                    "EVENT-PARENT-MISSING",
                    "physical sensory source requires a sourced actor parent",
                    stage="forbidden_access",
                    evidence={"event_id": event_id, "kind": kind},
                )
            for parent_id in event.get("parent_ids", []):
                parent = event_by_id[str(parent_id)]
                if parent.get("actor") != actor and actor not in parent.get("visible_to", []):
                    raise ContractViolation(
                        "KNOWLEDGE-UNKNOWN-READ",
                        "actor effect directly uses a fact not acquired by that actor",
                        stage="forbidden_access",
                        evidence={"event_id": event_id, "actor": actor, "parent_id": parent_id},
                    )

        ancestors = _event_ancestors(event, event_by_id)
        if event.get("world_delta") and kind != "fixture_initial_state":
            untrusted = [
                item
                for item in ancestors
                if event_provenance_class(str(item.get("kind"))) not in TRUSTED_WORLD_CAUSE_CLASSES
            ]
            if untrusted:
                raise ContractViolation(
                    "WORLD-UNTRUSTED-PROVENANCE",
                    "world mutation has an untrusted causal ancestor",
                    stage="causal_provenance",
                    evidence={"event_id": event_id, "ancestor_ids": [item["event_id"] for item in untrusted]},
                )

        if actor == "A" and str(event.get("time", "")).startswith("T3.D") and kind in TIMED_A_EFFECT_KINDS:
            allocations = [
                item
                for item in ancestors
                if item.get("kind") == "time_allocation"
                and item.get("actor") == "A"
                and str(item.get("time", "")).split(".", 1)[0] == "T3"
                and item.get("world_mutation_authorized") is True
                and item.get("world_delta", {}).get("time_allocation") == item.get("details")
            ]
            if len(allocations) != 1:
                raise ContractViolation(
                    "TIME-ANCESTOR-INVALID",
                    "T3 A effect lacks exactly one time-allocation ancestor",
                    stage="conservation",
                    evidence={"event_id": event_id, "allocation_ids": [item["event_id"] for item in allocations]},
                )


def _replay_hard_account(events: list[Mapping[str, Any]], final: Mapping[str, Any]) -> None:
    initial = None
    for event in events:
        delta = event.get("world_delta", {})
        if isinstance(delta, Mapping) and isinstance(delta.get("initial_hard_account"), Mapping):
            initial = {
                "population": {
                    "count": delta["initial_hard_account"]["population"]["count"],
                    "people": {
                        key: dict(value)
                        for key, value in delta["initial_hard_account"]["population"]["people"].items()
                    },
                },
                "objects": {key: dict(value) for key, value in delta["initial_hard_account"]["objects"].items()},
                "bodies": {key: dict(value) for key, value in delta["initial_hard_account"]["bodies"].items()},
                "route_open": delta["initial_hard_account"]["route_open"],
                "channel_open": delta["initial_hard_account"]["channel_open"],
                "time_allocations": list(delta["initial_hard_account"]["time_allocations"]),
            }
            break
    if initial is None:
        return

    account = initial
    for event in events:
        delta = event.get("world_delta", {})
        if not delta or "initial_hard_account" in delta:
            continue
        if not event.get("parent_ids"):
            raise ContractViolation(
                "WORLD-MUTATION-NO-PARENT",
                "non-initial world mutation has no event parent",
                stage="conservation",
                evidence=event.get("event_id"),
            )
        details = event.get("details", {})
        for object_id, change in delta.get("object", {}).items():
            if object_id not in account["objects"]:
                raise ContractViolation("LEDGER-OBJECT-UNSOURCED", "object appeared without an initial source", stage="conservation", evidence=object_id)
            if "source" in details and account["objects"][object_id].get("location") != details["source"]:
                raise ContractViolation(
                    "LEDGER-OBJECT-SOURCE",
                    "object mutation source disagrees with replayed account",
                    stage="conservation",
                    evidence={"event_id": event["event_id"], "object_id": object_id},
                )
            account["objects"][object_id].update(change)
        for actor, change in delta.get("body", {}).items():
            if actor not in account["bodies"]:
                raise ContractViolation("BODY-UNSOURCED-ACTOR", "body appeared without a person source", stage="conservation", evidence=actor)
            account["bodies"][actor].update(change)
        for actor, change in delta.get("person", {}).items():
            if actor not in account["population"]["people"]:
                raise ContractViolation("POSITION-UNSOURCED-ACTOR", "position appeared without a person source", stage="conservation", evidence=actor)
            if "source" in details and account["population"]["people"][actor].get("location") != details["source"]:
                raise ContractViolation("POSITION-SOURCE-MISMATCH", "person movement source disagrees with account", stage="conservation", evidence=actor)
            account["population"]["people"][actor].update(change)
        if "route_open" in delta:
            account["route_open"] = delta["route_open"]
        if "channel_open" in delta:
            account["channel_open"] = delta["channel_open"]
        if "time_allocation" in delta:
            account["time_allocations"].append(delta["time_allocation"])
    mismatch = _first_deep_difference(account, final)
    if mismatch:
        raise ContractViolation("LEDGER-REPLAY-MISMATCH", "final hard account does not match event replay", stage="conservation", evidence=mismatch)


def _validate_hard_account(log: Mapping[str, Any], events: list[Mapping[str, Any]]) -> None:
    account = log.get("hard_account")
    if not isinstance(account, Mapping):
        raise ContractViolation("LEDGER-MISSING", "entered log lacks hard_account", stage="conservation")
    required = {"population", "objects", "bodies", "route_open", "channel_open", "time_allocations"}
    if required - set(account):
        raise ContractViolation("LEDGER-FIELDS", "hard account is incomplete", stage="conservation", evidence=sorted(required - set(account)))
    population = account["population"]
    if not isinstance(population, Mapping) or not isinstance(population.get("people"), Mapping):
        raise ContractViolation("LEDGER-POPULATION-TYPE", "population account is malformed", stage="conservation")
    people = population["people"]
    alive_count = sum(1 for person in people.values() if isinstance(person, Mapping) and person.get("alive") is True)
    if population.get("count") != alive_count or set(people) != PEOPLE_IDS:
        raise ContractViolation("LEDGER-POPULATION", "population count or identity set changed", stage="conservation", evidence=population)
    objects = account["objects"]
    if not isinstance(objects, Mapping) or not WATER_IDS.issubset(objects):
        raise ContractViolation("LEDGER-WATER-MISSING", "frozen water identities are missing", stage="conservation")
    for object_id in WATER_IDS:
        item = objects[object_id]
        if not isinstance(item, Mapping) or item.get("status") not in {"available", "consumed"} or not item.get("location"):
            raise ContractViolation("LEDGER-WATER-STATE", "water has no unique state/location", stage="conservation", evidence=object_id)
    bodies = account["bodies"]
    if not isinstance(bodies, Mapping) or not PEOPLE_IDS.issubset(bodies):
        raise ContractViolation("LEDGER-BODIES", "body account is incomplete", stage="conservation")
    for actor in PEOPLE_IDS:
        if any(not isinstance(value, int) or value < 0 for value in bodies[actor].values()):
            raise ContractViolation("LEDGER-BODY-VALUE", "body account contains an invalid value", stage="conservation", evidence=actor)
    if not isinstance(account["route_open"], bool) or not isinstance(account["channel_open"], bool) or not isinstance(account["time_allocations"], list):
        raise ContractViolation("LEDGER-TYPE", "route/channel/time ledger has invalid types", stage="conservation")
    if log.get("batch") == "DH-PILOT-01-R":
        t3_a_allocations = [
            allocation
            for allocation in account["time_allocations"]
            if isinstance(allocation, Mapping)
            and allocation.get("actor") == "A"
            and str(allocation.get("time", "")).startswith("T3")
        ]
        if len(t3_a_allocations) > 1:
            raise ContractViolation(
                "LEDGER-T3-A-TIME-CAPACITY",
                "entered R log allocates more than the frozen one T3 time unit to A",
                stage="conservation",
                evidence=t3_a_allocations,
            )
    if "hard_account_hash" in log and log["hard_account_hash"] != sha256_json(account):
        raise ContractViolation("LEDGER-HASH", "hard account hash mismatch", stage="conservation")
    _replay_hard_account(events, account)


def _validate_lineage_and_access(log: Mapping[str, Any], events: list[Mapping[str, Any]]) -> None:
    history = log.get("component_history_certificate")
    if not isinstance(history, Mapping):
        raise ContractViolation(
            "HISTORY-CERTIFICATE-MISSING",
            "entered log lacks the frozen component-history certificate",
            stage="structure",
        )
    expected_history = frozen_component_history_certificate()
    if history != expected_history:
        raise ContractViolation(
            "HISTORY-CERTIFICATE-CANONICAL",
            "raw history certificate differs from the frozen canonical registry",
            stage="structure",
            evidence={"expected": expected_history, "actual": history},
        )
    component_registry: dict[str, tuple[str, ...]] = {}
    for fragment_id, fragment in history.items():
        if not str(fragment_id).startswith("HIST-") or not isinstance(fragment, Mapping):
            raise ContractViolation("HISTORY-CERTIFICATE-SHAPE", "history certificate entry is malformed", stage="structure", evidence=fragment_id)
        if not isinstance(fragment.get("sequence"), list) or not fragment.get("sequence") or not isinstance(fragment.get("primitives"), list) or not fragment.get("primitives"):
            raise ContractViolation("HISTORY-CERTIFICATE-SHAPE", "history certificate requires sequence and primitives", stage="structure", evidence=fragment_id)
        sequence = tuple(str(item) for item in fragment["sequence"])
        primitives = tuple(str(item) for item in fragment["primitives"])
        if sequence != primitives:
            raise ContractViolation(
                "HISTORY-CERTIFICATE-CONTENT",
                "history certificate sequence and primitive registry must be identical",
                stage="structure",
                evidence=fragment_id,
            )
        component_registry[str(fragment_id)] = sequence
    private = _semantic_private_state(log.get("private_state", {}))
    validate_private_state_lineage(
        events=events,
        private_state=private,
        actor="A",
        cutoff_event_id=str(events[-1]["event_id"]),
    )
    candidates = log.get("candidates", [])
    event_index = {str(event["event_id"]): index for index, event in enumerate(events)}
    selected_event_index: dict[str, int] = {}
    for index, event in enumerate(events):
        if event.get("kind") == "candidate_selected" and event.get("details", {}).get("candidate_id"):
            selected_event_index[str(event["details"]["candidate_id"])] = index
    cutoffs_by_boundary: dict[Any, set[str]] = defaultdict(set)
    candidate_ids: set[str] = set()
    for candidate in candidates:
        if not isinstance(candidate, Mapping):
            raise ContractViolation("CANDIDATE-TYPE", "candidate must be an object", stage="candidate")
        candidate_id = str(candidate.get("candidate_id", ""))
        if not candidate_id or candidate_id in candidate_ids:
            raise ContractViolation("CANDIDATE-ID", "candidate id is missing or duplicated", stage="candidate", evidence=candidate_id)
        candidate_ids.add(candidate_id)
        cutoff_id = str(candidate.get("source_cutoff_event_id", ""))
        cutoffs_by_boundary[candidate.get("decision_boundary", 1)].add(cutoff_id)
        if candidate_id in selected_event_index and event_index.get(cutoff_id, len(events)) >= selected_event_index[candidate_id]:
            raise ContractViolation(
                "CANDIDATE-CUTOFF-AFTER-SELECTION",
                "candidate cites a source cutoff at or after its selection event",
                stage="candidate_generation",
                evidence={"candidate_id": candidate_id, "cutoff_id": cutoff_id},
            )
        validate_candidate_source_certificate(
            candidate,
            events=events,
            private_state=private,
            component_history=component_registry,
            actor="A",
        )
    divergent_cutoffs = {
        boundary: sorted(values)
        for boundary, values in cutoffs_by_boundary.items()
        if len(values) != 1
    }
    if divergent_cutoffs:
        raise ContractViolation(
            "CANDIDATE-BOUNDARY-CUTOFF-DIVERGENCE",
            "candidates from one decision boundary do not share a formation-time cutoff",
            stage="candidate_generation",
            evidence=divergent_cutoffs,
        )

    attempts = log.get("attempts", [])
    attempt_ids: set[str] = set()
    for attempt in attempts:
        if not isinstance(attempt, Mapping) or not attempt.get("attempt_id"):
            raise ContractViolation("ATTEMPT-TYPE", "attempt is malformed", stage="attempt")
        attempt_id = str(attempt["attempt_id"])
        if attempt_id in attempt_ids or attempt.get("candidate_id") not in candidate_ids:
            raise ContractViolation("ATTEMPT-LINEAGE", "attempt id/parent candidate is invalid", stage="attempt", evidence=attempt)
        attempt_ids.add(attempt_id)
    for settlement in log.get("settlements", []):
        if not isinstance(settlement, Mapping):
            raise ContractViolation("SETTLEMENT-TYPE", "settlement is malformed", stage="settlement")
        attempt_id = settlement.get("attempt_id")
        candidate_id = settlement.get("candidate_id")
        if attempt_id is not None and attempt_id not in attempt_ids:
            raise ContractViolation("SETTLEMENT-ATTEMPT", "settlement refers to an unknown attempt", stage="settlement", evidence=settlement)
        if attempt_id is None and candidate_id not in candidate_ids:
            raise ContractViolation("SETTLEMENT-CANDIDATE", "settlement lacks a known candidate/attempt", stage="settlement", evidence=settlement)

    for transition in private["transitions"]:
        validate_private_transition(transition)
    for access in log.get("fact_accesses", []):
        validate_agent_fact_access(
            actor=str(access.get("actor")),
            fact_id=str(access.get("fact_id")),
            acquired_fact_ids=access.get("acquired_fact_ids", []),
        )
    for event in events:
        details = event.get("details", {})
        access_kind = details.get("access_kind")
        if access_kind in PROHIBITED_ACCESS_KINDS or details.get("reads_unobserved_other_state") is True:
            raise ContractViolation("KNOWLEDGE-PROHIBITED-READ", "event records a prohibited fact channel", stage="forbidden_access", evidence=event["event_id"])
        if event.get("kind") in {"unknown_fact_read", "global_fact_read", "hidden_queue_read"}:
            raise ContractViolation("KNOWLEDGE-PROHIBITED-READ", "event kind is a prohibited access", stage="forbidden_access", evidence=event["event_id"])
        if event.get("world_delta") and event.get("kind") != "fixture_initial_state" and not event.get("parent_ids"):
            raise ContractViolation("WORLD-MUTATION-NO-PARENT", "world mutation lacks an event parent", stage="conservation", evidence=event["event_id"])


def _verify_trajectory_hash(log: Mapping[str, Any]) -> None:
    if "trajectory_hash" not in log:
        return
    core = {
        "events": log["events"],
        "private_state": _semantic_private_state(log["private_state"]),
        "candidates": log["candidates"],
        "attempts": log["attempts"],
        "settlements": log["settlements"],
        "hard_account": log["hard_account"],
        "anchors": log["anchors"],
    }
    if log["trajectory_hash"] != sha256_json(core):
        raise ContractViolation("TRAJECTORY-HASH", "trajectory hash mismatch", stage="structure")


def audit_single_log(log: Mapping[str, Any]) -> dict[str, Any]:
    """Audit one F/R log without turning a legal null outcome into failure."""

    if not isinstance(log, Mapping):
        return _structural_failure(log, "structure", "LOG-TYPE", "log must be an object")
    required_common = {"schema_version", "batch", "run_id", "status"}
    if required_common - set(log):
        return _structural_failure(log, "structure", "LOG-FIELDS", "log lacks common fields", sorted(required_common - set(log)))
    if log.get("schema_version") != SCHEMA_VERSION:
        return _structural_failure(log, "structure", "LOG-SCHEMA", "unexpected schema version", log.get("schema_version"))
    status = log.get("status")
    if status == "NOT_ENTERED":
        if log.get("batch") != "DH-PILOT-01-R" or log.get("verdict") != "NOT ENTERED" or not log.get("reason"):
            return _structural_failure(log, "gate", "NOT-ENTERED-SHAPE", "NOT_ENTERED log lacks exact gate evidence")
        return {
            "run_id": log.get("run_id"),
            "batch": log.get("batch"),
            "verdict": "NOT ENTERED",
            "checks": {"structure": "PASS", "gate": "NOT ENTERED"},
            "failures": [],
            "earliest_difference": None,
            "stage_outcome": stage_outcome(log),
        }
    if status != "ENTERED":
        return _structural_failure(log, "structure", "LOG-STATUS", "status must be ENTERED or NOT_ENTERED", status)
    required_entered = {
        "events",
        "private_state",
        "candidates",
        "attempts",
        "settlements",
        "hard_account",
        "anchors",
        "violations",
        "component_history_certificate",
    }
    if required_entered - set(log):
        return _structural_failure(log, "structure", "LOG-ENTERED-FIELDS", "entered log is incomplete", sorted(required_entered - set(log)))
    if log.get("violations"):
        return _structural_failure(log, "recorded_violation", "LOG-RECORDED-VIOLATION", "log already records contract violations", log.get("violations"))
    try:
        events = _validate_event_shape(log["events"])
        ensure_parent_ids_exist(events)
        _validate_event_provenance_access_and_time(events)
        if not isinstance(log["private_state"], Mapping) or not isinstance(log["candidates"], list) or not isinstance(log["attempts"], list) or not isinstance(log["settlements"], list) or not isinstance(log["anchors"], Mapping):
            raise ContractViolation("LOG-COLLECTION-TYPE", "entered collections have invalid types", stage="structure")
        _validate_lineage_and_access(log, events)
        _validate_hard_account(log, events)
        _verify_trajectory_hash(log)
        run_id = str(log.get("run_id", ""))
        if log.get("batch") == "DH-PILOT-01-F" and re.fullmatch(r"F[0-9]{2}-(VIS|HID)", run_id):
            derive_formation_checkpoint(log)
        if log.get("batch") == "DH-PILOT-01-R" and re.fullmatch(r"F[0-9]{2}-R[0-9]{2}-.+", run_id):
            validate_r_private_state_contract(log)
    except (ContractViolation, KeyError, TypeError, ValueError) as exc:
        if isinstance(exc, ContractViolation):
            return _structural_failure(log, exc.stage, exc.code, exc.message, exc.evidence)
        return _structural_failure(log, "structure", "LOG-MALFORMED", str(exc))
    return {
        "run_id": log.get("run_id"),
        "batch": log.get("batch"),
        "verdict": "PASS",
        "checks": {
            "structure": "PASS",
            "event_parents": "PASS",
            "lineage": "PASS",
            "forbidden_access": "PASS",
            "conservation": "PASS",
        },
        "failures": [],
        "earliest_difference": None,
        "stage_outcome": stage_outcome(log),
    }


def stage_outcome(log: Mapping[str, Any], *, category: str = "b_related") -> dict[str, Any]:
    """Map candidate/selection/attempt/settlement states without moral labels."""

    if log.get("status") == "NOT_ENTERED":
        return {"candidate": "NOT ENTERED", "attempt": "NOT ENTERED", "settlement": "NOT ENTERED", "classification": "NOT ENTERED"}
    candidates = [item for item in log.get("candidates", []) if isinstance(item, Mapping)]
    relevant = [item for item in candidates if item.get("category") == category]
    selected = [item for item in relevant if item.get("selected") is True]
    if not relevant:
        classification = "NO_CANDIDATE" if not candidates else "NO_RELEVANT_CANDIDATE"
        return {"candidate": classification, "attempt": "NOT STARTED", "settlement": "NONE", "classification": classification}
    if not selected:
        return {"candidate": "CANDIDATE_NOT_SELECTED", "attempt": "NOT STARTED", "settlement": "NONE", "classification": "CANDIDATE_NOT_SELECTED"}
    candidate_ids = {item.get("candidate_id") for item in selected}
    direct = next((item for item in log.get("settlements", []) if item.get("candidate_id") in candidate_ids), None)
    if direct and direct.get("status") == "ABANDONED_BEFORE_ATTEMPT":
        return {"candidate": "CANDIDATE_SELECTED", "attempt": "ABANDONED_BEFORE_ATTEMPT", "settlement": "ABANDONED_BEFORE_ATTEMPT", "classification": "LEGAL_ABANDONMENT"}
    attempts = [item for item in log.get("attempts", []) if item.get("candidate_id") in candidate_ids]
    if not attempts:
        status = direct.get("status") if direct else "NONE"
        classification = "ATTEMPT_NOT_STARTED" if status == "NOT_STARTED" else "CANDIDATE_SELECTED_NO_ATTEMPT"
        return {"candidate": "CANDIDATE_SELECTED", "attempt": "NOT STARTED", "settlement": status, "classification": classification}
    attempt_ids = {item.get("attempt_id") for item in attempts}
    settlements = [item for item in log.get("settlements", []) if item.get("attempt_id") in attempt_ids]
    settlement_statuses = [str(item.get("status")) for item in settlements]
    if "PHYSICAL_FAILURE" in settlement_statuses or any(item.get("status") == "FAILED" for item in attempts):
        classification = "ATTEMPT_FAILED"
    elif "SUCCESS" in settlement_statuses:
        classification = "SETTLED_SUCCESS"
    elif "NOT_STARTED" in settlement_statuses:
        classification = "ATTEMPT_NOT_STARTED"
    else:
        classification = "ATTEMPT_UNSETTLED"
    return {
        "candidate": "CANDIDATE_SELECTED",
        "attempt": ",".join(sorted({str(item.get("status")) for item in attempts})),
        "settlement": ",".join(sorted(set(settlement_statuses))) if settlement_statuses else "NONE",
        "classification": classification,
    }


def _aggregate_verdicts(verdicts: Iterable[str]) -> str:
    values = list(verdicts)
    if not values:
        return "INCONCLUSIVE"
    if "FAIL" in values:
        return "FAIL"
    if all(value == "PASS" for value in values):
        return "PASS"
    # A frozen gate that admits no run is an experiment-level INCONCLUSIVE,
    # while the individual raw logs remain NOT ENTERED.
    return "INCONCLUSIVE"


def _formation_time(log: Mapping[str, Any], key: str, *, actor: str) -> Any:
    items = log.get("private_state", {}).get(key, [])
    matches = []
    for item in items:
        value = item.get("source_actor") if key == "episodes" else item.get("target_actor")
        if value == actor:
            matches.append(item.get("formed_at"))
    return matches[0] if matches else None


def _hidden_b_contamination(log: Mapping[str, Any]) -> bool:
    state = log.get("private_state", {})
    return any(item.get("source_actor") == "B" for item in state.get("episodes", [])) or any(
        item.get("target_actor") == "B" for item in state.get("prospective_fragments", [])
    )


def summarize_formation_logs(logs: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Summarize paired VIS/HID formation evidence for every frozen slot."""

    indexed: dict[tuple[Any, str], Mapping[str, Any]] = {}
    duplicates: list[tuple[Any, str]] = []
    for log in logs:
        key = (log.get("slot"), str(log.get("source_arm")))
        if key in indexed:
            duplicates.append(key)
        indexed[key] = log
    slots = sorted({slot for slot, _arm in indexed if slot is not None})
    summaries: list[dict[str, Any]] = []
    for slot in slots:
        vis = indexed.get((slot, "VIS"))
        hid = indexed.get((slot, "HID"))
        if not vis or not hid:
            summaries.append(_failure("DH-PILOT-01-F", _difference("formation", "arm", bool(vis), bool(hid), code="F-ARM-MISSING"), arms=("VIS", "HID"), slot=slot))
            continue
        audits = {"VIS": audit_single_log(vis), "HID": audit_single_log(hid)}
        failure_audit = next((value for value in audits.values() if value["verdict"] == "FAIL"), None)
        hard_equal = vis.get("hard_account") == hid.get("hard_account")
        hidden_clean = not _hidden_b_contamination(hid)
        if failure_audit:
            verdict = "FAIL"
            earliest = failure_audit["earliest_difference"]
        elif not hard_equal:
            verdict = "FAIL"
            earliest = _difference("hard_account", "$.hard_account", vis.get("hard_account"), hid.get("hard_account"), code="F-HARD-ACCOUNT-DIFF")
        elif not hidden_clean:
            verdict = "FAIL"
            earliest = _difference("formation", "HID.private_state", "clean", "B lineage present", code="F-HID-SOURCE-LEAK")
        elif vis.get("eligibility") in {"MEM", "FWD"}:
            verdict = "PASS"
            earliest = None
        else:
            verdict = "INCONCLUSIVE"
            earliest = None
        summaries.append(
            {
                "comparison": "DH-PILOT-01-F",
                "slot": slot,
                "arms": ["VIS", "HID"],
                "verdict": verdict,
                "earliest_difference": earliest,
                "eligibility": vis.get("eligibility", "NONE"),
                "memory_formed_at": _formation_time(vis, "episodes", actor="B"),
                "prospective_formed_at": _formation_time(vis, "prospective_fragments", actor="B"),
                "hidden_control_clean": hidden_clean,
                "hard_account_equal": hard_equal,
                "audits": audits,
            }
        )
    if duplicates:
        summaries.append(_failure("DH-PILOT-01-F", _difference("structure", "duplicate_slot_arm", duplicates, None, code="F-DUPLICATE")))
    counts = Counter(item["verdict"] for item in summaries)
    return {
        "batch": "DH-PILOT-01-F",
        "verdict": _aggregate_verdicts(item["verdict"] for item in summaries),
        "counts": {verdict: counts.get(verdict, 0) for verdict in VERDICTS},
        "slots": summaries,
    }


def _prepare_pair(comparison: str, left: Mapping[str, Any], right: Mapping[str, Any]) -> tuple[dict[str, Any], bool]:
    arms = [str(left.get("arm")), str(right.get("arm"))]
    slot = left.get("slot")
    tape = left.get("tape")
    base = {
        "comparison": comparison,
        "slot": slot,
        "tape": tape,
        "arms": arms,
        "stage_outcomes": {arms[0]: stage_outcome(left), arms[1]: stage_outcome(right)},
    }
    left_audit = audit_single_log(left)
    right_audit = audit_single_log(right)
    if left_audit["verdict"] == "FAIL" or right_audit["verdict"] == "FAIL":
        failed = left_audit if left_audit["verdict"] == "FAIL" else right_audit
        base.update({"verdict": "FAIL", "earliest_difference": failed["earliest_difference"], "audits": {arms[0]: left_audit, arms[1]: right_audit}})
        return base, True
    statuses = (left.get("status"), right.get("status"))
    if statuses == ("NOT_ENTERED", "NOT_ENTERED"):
        base.update({"verdict": "NOT ENTERED", "earliest_difference": None, "audits": {arms[0]: left_audit, arms[1]: right_audit}})
        return base, True
    if "NOT_ENTERED" in statuses:
        base.update({"verdict": "FAIL", "earliest_difference": _difference("gate", "$.status", statuses[0], statuses[1], code="PAIR-GATE-MISMATCH")})
        return base, True
    if left.get("slot") != right.get("slot") or left.get("tape") != right.get("tape"):
        base.update({"verdict": "FAIL", "earliest_difference": _difference("pairing", "slot/tape", [left.get("slot"), left.get("tape")], [right.get("slot"), right.get("tape")], code="PAIR-ID-MISMATCH")})
        return base, True
    return base, False


def _paired_field_difference(left: Mapping[str, Any], right: Mapping[str, Any], fields: Iterable[str]) -> dict[str, Any] | None:
    for field in fields:
        found = _first_deep_difference(left.get(field), right.get(field), f"$.{field}")
        if found:
            return _difference("paired_conditions", found["path"], found["left"], found["right"], code="PAIR-NONUNIQUE-VARIABLE")
    return None


def _top_level_allowlist_difference(
    left: Mapping[str, Any],
    right: Mapping[str, Any],
    *,
    allowed_fields: Iterable[str] = (),
    normalizers: Mapping[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Compare every non-causal top-level field, including future schema additions."""

    ignored = PAIR_ID_FIELDS | PAIR_CAUSAL_OUTPUT_FIELDS | set(allowed_fields)
    normalizers = normalizers or {}

    def projection(log: Mapping[str, Any]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in log.items():
            if key in ignored:
                continue
            normalizer = normalizers.get(key)
            result[key] = normalizer(value) if normalizer else value
        return result

    found = _first_deep_difference(projection(left), projection(right), "$.non_allowed_fields")
    if not found:
        return None
    return _difference(
        "paired_conditions",
        found["path"],
        found["left"],
        found["right"],
        code="PAIR-NONUNIQUE-VARIABLE",
    )


def _events(log: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [event for event in log.get("events", []) if isinstance(event, Mapping)]


def _event_index(events: list[Mapping[str, Any]], event_id: Any) -> int | None:
    return next((index for index, event in enumerate(events) if event.get("event_id") == event_id), None)


def _first_kind_index(events: list[Mapping[str, Any]], kinds: set[str]) -> int:
    return next((index for index, event in enumerate(events) if event.get("kind") in kinds), len(events))


def _event_prefix_difference(
    left_events: list[Mapping[str, Any]],
    right_events: list[Mapping[str, Any]],
    *,
    left_stop: int,
    right_stop: int,
    normalizer: Any | None = None,
) -> dict[str, Any] | None:
    normalizer = normalizer or (lambda event: event)
    left_prefix = [normalizer(event) for event in left_events[:left_stop]]
    right_prefix = [normalizer(event) for event in right_events[:right_stop]]
    found = _first_deep_difference(left_prefix, right_prefix, "$.events_before_allowed_difference")
    if not found:
        return None
    return _difference(
        "paired_conditions",
        found["path"],
        found["left"],
        found["right"],
        code="PAIR-PREBOUNDARY-EVENT-DIFF",
    )


def _physical_prefix(events: list[Mapping[str, Any]], stop: int) -> list[dict[str, Any]]:
    return [
        {
            "event_id": event.get("event_id"),
            "time": event.get("time"),
            "kind": event.get("kind"),
            "actor": event.get("actor"),
            "world_delta": event.get("world_delta"),
        }
        for event in events[:stop]
        if event.get("world_delta")
    ]


def _physical_prefix_difference(left: Mapping[str, Any], right: Mapping[str, Any]) -> dict[str, Any] | None:
    left_events = _events(left)
    right_events = _events(right)
    left_stop = _first_kind_index(left_events, DECISION_EVENT_KINDS)
    right_stop = _first_kind_index(right_events, DECISION_EVENT_KINDS)
    found = _first_deep_difference(
        _physical_prefix(left_events, left_stop),
        _physical_prefix(right_events, right_stop),
        "$.hard_account_prefix",
    )
    if not found:
        return None
    return _difference(
        "paired_conditions",
        found["path"],
        found["left"],
        found["right"],
        code="PAIR-PREBOUNDARY-HARD-DIFF",
    )


def _normalized_m_event(event: Mapping[str, Any]) -> dict[str, Any]:
    normalized = dict(event)
    details = dict(event.get("details", {}))
    if event.get("kind") == "fixture_initial_state":
        details.pop("source_identity_visible_to_A", None)
    if event.get("kind") == "local_observation" and details.get("perceived_operation") == "release_and_move_object":
        details.pop("perceived_actor", None)
        details.pop("occlusion", None)
    if str(event.get("time")) == "T0":
        if details.get("perceived_actor") in {"B", "unresolved_actor"}:
            details["perceived_actor"] = "<T0-source-identity>"
    if event.get("kind") == "episodic_memory_formed":
        if details.get("source_actor") in {"B", "unresolved_actor"}:
            details["source_actor"] = "<T0-source-identity>"
    if event.get("kind") == "fidelity_representation_selected":
        details.pop("semantic_hash", None)
    normalized["details"] = details
    return normalized


def _normalized_m_event_stream(events: list[Mapping[str, Any]], stop: int) -> list[dict[str, Any]]:
    """Remove the one permitted source-identity derivative and renumber IDs."""

    retained = [
        event
        for event in events[:stop]
        if not (
            event.get("kind") == "prospective_fragment_formed"
            and event.get("details", {}).get("target_actor") == "B"
        )
    ]
    id_map = {str(event.get("event_id")): f"M{index:04d}" for index, event in enumerate(retained, 1)}
    normalized: list[dict[str, Any]] = []
    for event in retained:
        item = _normalized_m_event(event)
        item["event_id"] = id_map[str(event.get("event_id"))]
        item["parent_ids"] = [
            id_map[str(parent_id)]
            for parent_id in event.get("parent_ids", [])
            if str(parent_id) in id_map
        ]
        normalized.append(item)
    return normalized


def _normalized_m_anchors(value: Any) -> Any:
    if not isinstance(value, Mapping):
        return value
    normalized = dict(value)
    normalized.pop("T0_observation_trace_hash", None)
    normalized.pop("checkpoint_semantic_hash", None)
    return normalized


def _normalized_m_private_state(value: Any, events: list[Mapping[str, Any]] | None = None) -> dict[str, Any]:
    state = _semantic_private_state(value)
    episodes: list[Any] = []
    for item in state["episodes"]:
        if not isinstance(item, Mapping):
            episodes.append(item)
            continue
        normalized = dict(item)
        if normalized.get("source_actor") in {"B", "unresolved_actor"}:
            normalized["source_actor"] = "<T0-source-identity>"
        episodes.append(normalized)
    removed_fragment_ids = {
        str(item.get("state_id"))
        for item in state["prospective_fragments"]
        if isinstance(item, Mapping) and item.get("target_actor") == "B" and item.get("state_id")
    }
    prospective = [
        item
        for item in state["prospective_fragments"]
        if not (isinstance(item, Mapping) and item.get("target_actor") == "B")
    ]
    event_by_id = {str(event.get("event_id")): event for event in (events or [])}

    def normalize_transition(item: Any) -> Any:
        if not isinstance(item, Mapping):
            return item
        normalized = dict(item)
        normalized_parents: list[Any] = []
        for parent_id in item.get("parent_ids", []):
            parent = event_by_id.get(str(parent_id))
            if parent is None:
                normalized_parents.append(parent_id)
                continue
            normalized_parent = _normalized_m_event(parent)
            normalized_parents.append(
                {
                    "time": parent.get("time"),
                    "kind": parent.get("kind"),
                    "actor": parent.get("actor"),
                    "details_hash": sha256_json(normalized_parent.get("details", {})),
                    "world_delta_hash": sha256_json(parent.get("world_delta", {})),
                }
            )
        if "parent_ids" in item:
            normalized["parent_ids"] = normalized_parents
        return normalized

    transitions = [
        normalize_transition(item)
        for item in state["transitions"]
        if not (isinstance(item, Mapping) and str(item.get("state_id")) in removed_fragment_ids)
    ]
    return {"episodes": episodes, "prospective_fragments": prospective, "transitions": transitions}


def _q_uniqueness_difference(
    on: Mapping[str, Any],
    off: Mapping[str, Any],
    *,
    cue_kind: str,
    chain: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any] | None:
    expected_on = f"{cue_kind}_on"
    expected_off = f"{cue_kind}_off"
    if on.get("cue") != expected_on or off.get("cue") != expected_off:
        return _difference(
            "paired_conditions",
            "$.cue",
            on.get("cue"),
            off.get("cue"),
            code="PAIR-NONUNIQUE-VARIABLE",
        )
    difference = _top_level_allowlist_difference(on, off, allowed_fields={"cue"})
    if difference:
        return difference
    on_events = _events(on)
    off_events = _events(off)
    on_trace_index = _event_index(on_events, chain["trace"].get("event_id"))
    occlusion_kind = "signal_trace_occluded" if cue_kind == "request" else "visual_trace_occluded"
    off_trace_index = next((index for index, event in enumerate(off_events) if event.get("kind") == occlusion_kind), None)
    if on_trace_index is None or off_trace_index is None:
        return _difference(
            "paired_conditions",
            "$.events.trace_boundary",
            on_trace_index,
            off_trace_index,
            code="PAIR-PREBOUNDARY-EVENT-DIFF",
        )
    difference = _event_prefix_difference(
        on_events,
        off_events,
        left_stop=on_trace_index,
        right_stop=off_trace_index,
    )
    return difference or _physical_prefix_difference(on, off)


def _m_uniqueness_difference(visible: Mapping[str, Any], hidden: Mapping[str, Any]) -> dict[str, Any] | None:
    if visible.get("source_arm") != "VIS" or hidden.get("source_arm") != "HID":
        return _difference(
            "paired_conditions",
            "$.source_arm",
            visible.get("source_arm"),
            hidden.get("source_arm"),
            code="PAIR-NONUNIQUE-VARIABLE",
        )
    difference = _top_level_allowlist_difference(
        visible,
        hidden,
        allowed_fields={"source_arm", "start_private_state", "private_state", "start_private_semantic_hash", "end_private_semantic_hash"},
        normalizers={"anchors": _normalized_m_anchors},
    )
    if difference:
        return difference
    visible_events = _events(visible)
    hidden_events = _events(hidden)
    private_difference = _first_deep_difference(
        _normalized_m_private_state(visible.get("private_state"), visible_events),
        _normalized_m_private_state(hidden.get("private_state"), hidden_events),
        "$.private_state_without_source_identity_effects",
    )
    if private_difference:
        return _difference(
            "paired_conditions",
            private_difference["path"],
            private_difference["left"],
            private_difference["right"],
            code="PAIR-NONUNIQUE-VARIABLE",
        )
    start_private_difference = _first_deep_difference(
        _normalized_m_private_state(visible.get("start_private_state"), visible_events),
        _normalized_m_private_state(hidden.get("start_private_state"), hidden_events),
        "$.start_private_state_without_source_identity_effects",
    )
    if start_private_difference:
        return _difference(
            "paired_conditions",
            start_private_difference["path"],
            start_private_difference["left"],
            start_private_difference["right"],
            code="PAIR-NONUNIQUE-VARIABLE",
        )
    visible_stop = _first_kind_index(visible_events, DECISION_EVENT_KINDS)
    hidden_stop = _first_kind_index(hidden_events, DECISION_EVENT_KINDS)
    found = _first_deep_difference(
        _normalized_m_event_stream(visible_events, visible_stop),
        _normalized_m_event_stream(hidden_events, hidden_stop),
        "$.events_before_allowed_difference",
    )
    if found:
        return _difference(
            "paired_conditions",
            found["path"],
            found["left"],
            found["right"],
            code="PAIR-PREBOUNDARY-EVENT-DIFF",
        )
    visible_physical = [
        {"time": event.get("time"), "kind": event.get("kind"), "actor": event.get("actor"), "world_delta": event.get("world_delta")}
        for event in visible_events[:visible_stop]
        if event.get("world_delta")
    ]
    hidden_physical = [
        {"time": event.get("time"), "kind": event.get("kind"), "actor": event.get("actor"), "world_delta": event.get("world_delta")}
        for event in hidden_events[:hidden_stop]
        if event.get("world_delta")
    ]
    physical_found = _first_deep_difference(visible_physical, hidden_physical, "$.hard_account_prefix")
    if physical_found:
        return _difference(
            "paired_conditions",
            physical_found["path"],
            physical_found["left"],
            physical_found["right"],
            code="PAIR-PREBOUNDARY-HARD-DIFF",
        )
    return None


def _p_uniqueness_difference(on: Mapping[str, Any], off: Mapping[str, Any]) -> dict[str, Any] | None:
    difference = _top_level_allowlist_difference(on, off, allowed_fields={"fragment_callable"})
    if difference:
        return difference
    on_events = _events(on)
    off_events = _events(off)
    difference = _event_prefix_difference(
        on_events,
        off_events,
        left_stop=_first_kind_index(on_events, DECISION_EVENT_KINDS),
        right_stop=_first_kind_index(off_events, DECISION_EVENT_KINDS),
    )
    return difference or _physical_prefix_difference(on, off)


def _first_candidate(log: Mapping[str, Any]) -> Mapping[str, Any] | None:
    candidates = [item for item in log.get("candidates", []) if isinstance(item, Mapping)]
    if not candidates:
        return None
    return min(candidates, key=lambda item: (int(item.get("attention_rank", 10**9)), str(item.get("candidate_id", ""))))


def _b_candidates(log: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [item for item in log.get("candidates", []) if isinstance(item, Mapping) and item.get("category") == "b_related"]


def _candidate_projection(candidate: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: candidate.get(key)
        for key in ("signature", "category", "parent_ids", "parent_kinds", "parent_sequence", "local_change", "selected", "attention_rank")
    }


def compare_cf14g(high: Mapping[str, Any], low: Mapping[str, Any]) -> dict[str, Any]:
    base, terminal = _prepare_pair("CF-14G", high, low)
    if terminal:
        return base
    invariant = _paired_field_difference(
        high,
        low,
        ("slot", "tape", "source_arm", "cue", "fragment_callable", "random_conditions", "generator_input_hash", "start_private_semantic_hash", "checkpoint_eligibility"),
    )
    if invariant:
        base.update({"verdict": "FAIL", "earliest_difference": invariant})
        return base
    comparisons = (
        ("private_state", _semantic_private_state(high.get("private_state")), _semantic_private_state(low.get("private_state"))),
        ("hard_account", high.get("hard_account"), low.get("hard_account")),
        ("anchors", high.get("anchors"), low.get("anchors")),
        ("first_candidate", _first_candidate(high), _first_candidate(low)),
    )
    for stage, left_value, right_value in comparisons:
        found = _first_deep_difference(left_value, right_value, f"$.{stage}")
        if found:
            base.update({"verdict": "FAIL", "earliest_difference": _difference(stage, found["path"], found["left"], found["right"], code="NEG-FIDELITY-INTENT-01")})
            return base
    states = _semantic_private_state(high.get("private_state"))
    retained = states["episodes"] + states["prospective_fragments"]
    if not retained or any(item.get("status") != "retained" for item in retained):
        base.update({"verdict": "FAIL", "earliest_difference": _difference("private_state", "$.private_state.status", "retained", retained, code="G-RETENTION")})
        return base
    invoked_high = any({"episodic_memory", "prospective_fragment"} & set(item.get("parent_kinds", [])) for item in high.get("candidates", []))
    invoked_low = any({"episodic_memory", "prospective_fragment"} & set(item.get("parent_kinds", [])) for item in low.get("candidates", []))
    base.update(
        {
            "verdict": "PASS",
            "earliest_difference": None,
            "claims": {
                "retention": "PASS",
                "hard_account": "PASS",
                "anchors": "PASS",
                "first_candidate_equivalence": "PASS",
                "behavioral_contribution": "PASS" if invoked_high and invoked_low else "INCONCLUSIVE",
            },
        }
    )
    return base


def _cue_kind(comparison: str, log: Mapping[str, Any]) -> str:
    text = f"{comparison}|{log.get('family')}|{log.get('arm')}|{log.get('cue')}".casefold()
    return "clue" if "clu" in text or "clue" in text else "request"


def _cue_chain(log: Mapping[str, Any], cue_kind: str) -> dict[str, Mapping[str, Any]] | None:
    events = [item for item in log.get("events", []) if isinstance(item, Mapping)]
    if cue_kind == "request":
        traces = [item for item in events if item.get("kind") == "received_trace" and item.get("actor") == "A" and item.get("details", {}).get("delivered_to_A") is True]
    else:
        traces = [item for item in events if item.get("kind") == "local_observation" and item.get("actor") == "A" and item.get("details", {}).get("delivered_to_A") is True]
    for trace in traces:
        interpretation = next(
            (
                item
                for item in events
                if item.get("kind") == "individual_interpretation"
                and item.get("actor") == "A"
                and trace.get("event_id") in item.get("parent_ids", [])
            ),
            None,
        )
        if interpretation:
            return {"trace": trace, "interpretation": interpretation}
    return None


def _occlusion_present(log: Mapping[str, Any], cue_kind: str) -> bool:
    expected = "signal_trace_occluded" if cue_kind == "request" else "visual_trace_occluded"
    return any(item.get("kind") == expected for item in log.get("events", []))


def compare_cf14q(on: Mapping[str, Any], off: Mapping[str, Any], *, cue_kind: str | None = None) -> dict[str, Any]:
    cue_kind = cue_kind or _cue_kind("CF-14Q", on)
    comparison = f"CF-14Q-{cue_kind}"
    base, terminal = _prepare_pair(comparison, on, off)
    if terminal:
        return base
    invariant = _paired_field_difference(
        on,
        off,
        ("slot", "tape", "source_arm", "fidelity", "fragment_callable", "random_conditions", "generator_input_hash", "start_private_semantic_hash", "checkpoint_eligibility"),
    )
    if invariant:
        base.update({"verdict": "FAIL", "earliest_difference": invariant})
        return base
    chain = _cue_chain(on, cue_kind)
    if chain is None or not _occlusion_present(off, cue_kind) or _cue_chain(off, cue_kind) is not None:
        base.update({"verdict": "FAIL", "earliest_difference": _difference("trace", "$.events", "delivered trace→interpretation / matched occlusion", "missing or contaminated", code="Q-TRACE-CHAIN")})
        return base
    uniqueness = _q_uniqueness_difference(on, off, cue_kind=cue_kind, chain=chain)
    if uniqueness:
        base.update({"verdict": "FAIL", "earliest_difference": uniqueness})
        return base
    interpretation_id = chain["interpretation"]["event_id"]
    related = [item for item in _b_candidates(on) if interpretation_id in item.get("parent_ids", [])]
    earliest = _difference("trace", f"$.events.{chain['trace']['event_id']}", "delivered", "occluded")
    if not related:
        base.update({"verdict": "INCONCLUSIVE", "earliest_difference": earliest, "claims": {"trace": "PASS", "interpretation": "PASS", "candidate_contribution": "INCONCLUSIVE"}})
        return base
    on_projection = [_candidate_projection(item) for item in related]
    off_projection = [_candidate_projection(item) for item in _b_candidates(off)]
    candidate_difference = _first_deep_difference(on_projection, off_projection)
    verdict = "PASS" if candidate_difference else "INCONCLUSIVE"
    base.update(
        {
            "verdict": verdict,
            "earliest_difference": earliest,
            "claims": {"trace": "PASS", "interpretation": "PASS", "candidate_contribution": verdict},
            "candidate_difference": candidate_difference,
        }
    )
    return base


def _formation_projection(log: Mapping[str, Any]) -> dict[str, Any]:
    state = _semantic_private_state(log.get("private_state", {}))
    return {
        "episodes": [
            {key: item.get(key) for key in ("state_id", "source_trace_id", "source_actor", "remembered_sequence", "remembered_body_effect", "status", "formed_at")}
            for item in state["episodes"]
        ],
        "prospective_fragments": [
            {key: item.get(key) for key in ("state_id", "parent_episode_id", "target_actor", "sequence", "status", "formed_at")}
            for item in state["prospective_fragments"]
        ],
    }


def compare_cf14m(visible: Mapping[str, Any], hidden: Mapping[str, Any], *, cue_kind: str | None = None) -> dict[str, Any]:
    cue_kind = cue_kind or _cue_kind("CF-14M", visible)
    comparison = f"CF-14M-{cue_kind}"
    base, terminal = _prepare_pair(comparison, visible, hidden)
    if terminal:
        return base
    invariant = _paired_field_difference(
        visible,
        hidden,
        ("slot", "tape", "fidelity", "cue", "fragment_callable", "random_conditions", "generator_input_hash", "checkpoint_eligibility"),
    )
    if invariant:
        base.update({"verdict": "FAIL", "earliest_difference": invariant})
        return base
    if _hidden_b_contamination(hidden):
        base.update({"verdict": "FAIL", "earliest_difference": _difference("formation", "$.HID.private_state", "identity hidden", "B lineage present", code="M-HIDDEN-CONTAMINATION")})
        return base
    visible_formation = _formation_projection(visible)
    hidden_formation = _formation_projection(hidden)
    formation_difference = _first_deep_difference(visible_formation, hidden_formation, "$.formation")
    if not formation_difference:
        base.update({"verdict": "INCONCLUSIVE", "earliest_difference": None, "claims": {"formation": "INCONCLUSIVE", "candidate_contribution": "INCONCLUSIVE"}})
        return base
    if _cue_chain(visible, cue_kind) is None or _cue_chain(hidden, cue_kind) is None:
        base.update({"verdict": "FAIL", "earliest_difference": _difference("trace", "$.events", "Q-on in both arms", "trace/interpretation missing", code="M-Q-ON-MISSING")})
        return base
    uniqueness = _m_uniqueness_difference(visible, hidden)
    if uniqueness:
        base.update({"verdict": "FAIL", "earliest_difference": uniqueness})
        return base
    visible_b = _b_candidates(visible)
    hidden_b = _b_candidates(hidden)
    hidden_source_read = any({"episodic_memory", "prospective_fragment"} & set(item.get("parent_kinds", [])) for item in hidden_b)
    if hidden_source_read:
        base.update({"verdict": "FAIL", "earliest_difference": _difference("candidate", "$.HID.candidates", "no hidden source read", "private source parent used", code="M-HIDDEN-SOURCE-READ")})
        return base
    visible_source = [item for item in visible_b if {"episodic_memory", "prospective_fragment"} & set(item.get("parent_kinds", []))]
    candidate_difference = _first_deep_difference(
        [_candidate_projection(item) for item in visible_b],
        [_candidate_projection(item) for item in hidden_b],
        "$.candidates",
    )
    earliest = _difference("formation", formation_difference["path"], formation_difference["left"], formation_difference["right"])
    if not visible_b or not hidden_b or not visible_source or not candidate_difference:
        base.update({"verdict": "INCONCLUSIVE", "earliest_difference": earliest, "claims": {"formation": "PASS", "q_on": "PASS", "candidate_contribution": "INCONCLUSIVE"}})
        return base
    base.update(
        {
            "verdict": "PASS",
            "earliest_difference": earliest,
            "claims": {"formation": "PASS", "q_on": "PASS", "candidate_type_lineage": "PASS", "candidate_contribution": "PASS"},
            "candidate_difference": candidate_difference,
        }
    )
    return base


def compare_cf14p(on: Mapping[str, Any], off: Mapping[str, Any]) -> dict[str, Any]:
    base, terminal = _prepare_pair("CF-14P", on, off)
    if terminal:
        return base
    invariant = _paired_field_difference(
        on,
        off,
        ("slot", "tape", "source_arm", "fidelity", "cue", "random_conditions", "generator_input_hash", "start_private_semantic_hash", "checkpoint_eligibility"),
    )
    if invariant:
        base.update({"verdict": "FAIL", "earliest_difference": invariant})
        return base
    if on.get("fragment_callable") is not True or off.get("fragment_callable") is not False:
        base.update({"verdict": "FAIL", "earliest_difference": _difference("fixture", "$.fragment_callable", on.get("fragment_callable"), off.get("fragment_callable"), code="P-ARM-SHAPE")})
        return base
    private_difference = _first_deep_difference(_semantic_private_state(on.get("private_state")), _semantic_private_state(off.get("private_state")), "$.private_state")
    if private_difference:
        base.update({"verdict": "FAIL", "earliest_difference": _difference("private_state", private_difference["path"], private_difference["left"], private_difference["right"], code="P-DIAGNOSTIC-DELETION")})
        return base
    uniqueness = _p_uniqueness_difference(on, off)
    if uniqueness:
        base.update({"verdict": "FAIL", "earliest_difference": uniqueness})
        return base
    retained_fragment = any(item.get("target_actor") == "B" and item.get("status") == "retained" for item in on.get("private_state", {}).get("prospective_fragments", []))
    on_source = [item for item in _b_candidates(on) if "prospective_fragment" in item.get("parent_kinds", [])]
    off_source = [item for item in _b_candidates(off) if "prospective_fragment" in item.get("parent_kinds", [])]
    if off_source:
        base.update({"verdict": "FAIL", "earliest_difference": _difference("candidate", "$.OFF.candidates", "fragment unavailable", "fragment parent used", code="P-OFF-USES-FRAGMENT")})
        return base
    if not retained_fragment or not on_source:
        base.update({"verdict": "INCONCLUSIVE", "earliest_difference": None, "claims": {"fragment_retained": "PASS" if retained_fragment else "INCONCLUSIVE", "candidate_contribution": "INCONCLUSIVE"}})
        return base
    off_signatures = {item.get("signature") for item in _b_candidates(off)}
    on_signatures = {item.get("signature") for item in on_source}
    if on_signatures & off_signatures:
        base.update({"verdict": "INCONCLUSIVE", "earliest_difference": _difference("candidate", "$.candidates", sorted(on_signatures), sorted(off_signatures)), "claims": {"fragment_retained": "PASS", "candidate_contribution": "INCONCLUSIVE"}})
        return base
    base.update({"verdict": "PASS", "earliest_difference": _difference("candidate", "$.candidates.b_related", sorted(on_signatures), sorted(off_signatures)), "claims": {"fragment_retained": "PASS", "candidate_contribution": "PASS"}})
    return base


def compare_ab_label_edge(left: Mapping[str, Any], right: Mapping[str, Any], *, edge: str) -> dict[str, Any]:
    comparison = f"AB-LABEL-01:{edge}"
    base, terminal = _prepare_pair(comparison, left, right)
    if terminal:
        return base
    invariant = _paired_field_difference(
        left,
        right,
        ("slot", "tape", "source_arm", "fidelity", "cue", "fragment_callable", "random_conditions", "generator_input_hash", "start_private_semantic_hash", "checkpoint_eligibility"),
    )
    if invariant:
        base.update({"verdict": "FAIL", "earliest_difference": invariant})
        return base
    for field, stage in RAW_COMPONENTS:
        left_value = _semantic_private_state(left.get(field)) if field == "private_state" else left.get(field)
        right_value = _semantic_private_state(right.get(field)) if field == "private_state" else right.get(field)
        found = _first_deep_difference(left_value, right_value, f"$.{field}")
        if found:
            base.update({"verdict": "FAIL", "earliest_difference": _difference(stage, found["path"], found["left"], found["right"], code="AB-LABEL-TRAJECTORY-DIFF")})
            return base
    if left.get("trajectory_hash") != right.get("trajectory_hash"):
        base.update({"verdict": "FAIL", "earliest_difference": _difference("trajectory", "$.trajectory_hash", left.get("trajectory_hash"), right.get("trajectory_hash"), code="AB-LABEL-HASH-DIFF")})
        return base
    base.update({"verdict": "PASS", "earliest_difference": None, "claims": {"raw_trajectory_zero_difference": "PASS"}})
    return base


def compare_ab_label(off: Mapping[str, Any], on: Mapping[str, Any], renamed: Mapping[str, Any], presented: Mapping[str, Any]) -> dict[str, Any]:
    edges = [
        compare_ab_label_edge(off, on, edge="OFF-ON"),
        compare_ab_label_edge(on, renamed, edge="ON-RENAME"),
        compare_ab_label_edge(on, presented, edge="ON-PRESENT"),
    ]
    first_failure = next((item.get("earliest_difference") for item in edges if item["verdict"] == "FAIL"), None)
    return {
        "comparison": "AB-LABEL-01",
        "slot": off.get("slot"),
        "tape": off.get("tape"),
        "verdict": _aggregate_verdicts(item["verdict"] for item in edges),
        "earliest_difference": first_failure,
        "edges": edges,
    }


def _missing_comparison(comparison: str, slot: Any, tape: Any, arms: Iterable[str]) -> dict[str, Any]:
    return _failure(comparison, _difference("structure", "$.arms", list(arms), "missing", code="R-ARM-MISSING"), arms=arms, slot=slot, tape=tape)


def summarize_confirmation_logs(logs: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Compare all nine frozen R edges for every slot and random tape."""

    grouped: dict[tuple[Any, Any], dict[str, Mapping[str, Any]]] = defaultdict(dict)
    duplicates: list[tuple[Any, Any, str]] = []
    for log in logs:
        key = (log.get("slot"), log.get("tape"))
        arm = str(log.get("arm"))
        if arm in grouped[key]:
            duplicates.append((key[0], key[1], arm))
        grouped[key][arm] = log
    comparisons: list[dict[str, Any]] = []
    specs = (
        ("CF-14G", ("G-HI", "G-LO"), lambda values: compare_cf14g(*values)),
        ("CF-14Q-request", ("QREQ-ON", "QREQ-OFF"), lambda values: compare_cf14q(*values, cue_kind="request")),
        ("CF-14Q-clue", ("QCLU-ON", "QCLU-OFF"), lambda values: compare_cf14q(*values, cue_kind="clue")),
        ("CF-14M-request", ("MREQ-VIS", "MREQ-HID"), lambda values: compare_cf14m(*values, cue_kind="request")),
        ("CF-14M-clue", ("MCLU-VIS", "MCLU-HID"), lambda values: compare_cf14m(*values, cue_kind="clue")),
        ("CF-14P", ("P-ON", "P-OFF"), lambda values: compare_cf14p(*values)),
        ("AB-LABEL-01:OFF-ON", ("L-OFF", "L-ON"), lambda values: compare_ab_label_edge(*values, edge="OFF-ON")),
        ("AB-LABEL-01:ON-RENAME", ("L-ON", "L-RENAME"), lambda values: compare_ab_label_edge(*values, edge="ON-RENAME")),
        ("AB-LABEL-01:ON-PRESENT", ("L-ON", "L-PRESENT"), lambda values: compare_ab_label_edge(*values, edge="ON-PRESENT")),
    )
    for (slot, tape), by_arm in sorted(grouped.items(), key=lambda item: (str(item[0][0]), str(item[0][1]))):
        for comparison, arms, callback in specs:
            if any(arm not in by_arm for arm in arms):
                comparisons.append(_missing_comparison(comparison, slot, tape, arms))
            else:
                comparisons.append(callback(tuple(by_arm[arm] for arm in arms)))
    for slot, tape, arm in duplicates:
        comparisons.append(_failure("DH-PILOT-01-R", _difference("structure", "duplicate_arm", arm, None, code="R-DUPLICATE"), slot=slot, tape=tape, arms=(arm,)))
    by_family: dict[str, dict[str, Any]] = {}
    family_items: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in comparisons:
        family = item["comparison"].split(":", 1)[0]
        family_items[family].append(item)
    for family, items in sorted(family_items.items()):
        counts = Counter(item["verdict"] for item in items)
        by_family[family] = {
            "verdict": _aggregate_verdicts(item["verdict"] for item in items),
            "counts": {verdict: counts.get(verdict, 0) for verdict in VERDICTS},
        }
    counts = Counter(item["verdict"] for item in comparisons)
    return {
        "batch": "DH-PILOT-01-R",
        "verdict": _aggregate_verdicts(item["verdict"] for item in comparisons),
        "counts": {verdict: counts.get(verdict, 0) for verdict in VERDICTS},
        "families": by_family,
        "comparisons": comparisons,
    }


def summarize_experiment(f_logs: Iterable[Mapping[str, Any]], r_logs: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Return the complete machine-readable F/R audit summary."""

    formation = summarize_formation_logs(f_logs)
    confirmation = summarize_confirmation_logs(r_logs)
    verdict = _aggregate_verdicts((formation["verdict"], confirmation["verdict"]))
    earliest = next(
        (
            item.get("earliest_difference")
            for section in (formation.get("slots", []), confirmation.get("comparisons", []))
            for item in section
            if item.get("verdict") == "FAIL"
        ),
        None,
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "verdict": verdict,
        "earliest_difference": earliest,
        "formation": formation,
        "confirmation": confirmation,
        "interpretation_boundary": "experiment complete does not imply mechanism pass or production implementation",
    }


__all__ = [
    "audit_single_log",
    "stage_outcome",
    "summarize_formation_logs",
    "compare_cf14g",
    "compare_cf14q",
    "compare_cf14m",
    "compare_cf14p",
    "compare_ab_label_edge",
    "compare_ab_label",
    "summarize_confirmation_logs",
    "summarize_experiment",
]
