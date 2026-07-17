"""Target-blind formation and V3 confirmation engine for DH-PILOT-03."""

from __future__ import annotations

import math
from typing import Any, Mapping

from .contracts import (
    ContractViolation,
    SCHEMA_VERSION,
    assert_lowest_attention_selection,
    assert_mem_only_checkpoint,
    assert_neutral_candidate_surface,
    component_history_certificate,
    component_history_registry,
    deep_copy_json,
    sha256_json,
    validate_candidate,
    validate_candidate_source_certificate,
    validate_private_state_lineage,
    validate_private_transition,
)
from .model import Recorder, World
from .protocol import (
    BATCH_ID,
    COMPETITION_BLOCK_CONFIGS,
    FORMATION_THRESHOLDS,
    PHYSICAL_BLOCK_CONFIGS,
    SETTLEMENT_THRESHOLDS,
)


def _semantic_private_state(state: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "episodes": deep_copy_json(state.get("episodes", [])),
        "prospective_fragments": deep_copy_json(state.get("prospective_fragments", [])),
        "transitions": [
            deep_copy_json(item)
            for item in state.get("transitions", [])
            if item.get("operation") != "represent"
        ],
    }


def private_semantic_hash(state: Mapping[str, Any]) -> str:
    return sha256_json(_semantic_private_state(state))


def _append_private_transition(state: dict[str, Any], transition: dict[str, Any]) -> None:
    validate_private_transition(transition)
    state.setdefault("transitions", []).append(transition)


def _validate_condition_vector(
    *,
    conditions: Mapping[str, float],
    expected_names: set[str],
    stage: str,
) -> None:
    actual_names = set(conditions)
    if actual_names != expected_names:
        raise ContractViolation(
            "RANDOM-CONDITION-SHAPE",
            "condition vector differs from the frozen named scalar surface",
            stage=stage,
            evidence={"missing": sorted(expected_names - actual_names), "extra": sorted(actual_names - expected_names)},
        )
    invalid = {
        name: value
        for name, value in conditions.items()
        if not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or not 0.0 <= float(value) < 1.0
    }
    if invalid:
        raise ContractViolation(
            "RANDOM-CONDITION-RANGE",
            "condition scalar is not finite in [0,1)",
            stage=stage,
            evidence=invalid,
        )


def create_t0(*, source_visible: bool) -> tuple[World, Recorder, dict[str, Any], dict[str, Any]]:
    world = World.initial()
    recorder = Recorder()
    init_id = recorder.add(
        time="T0",
        kind="fixture_initial_state",
        actor=None,
        parent_ids=[],
        details={
            "people": ["A", "B", "D"],
            "route": "A-shelter—junction—B-shelter",
            "source_identity_visible_to_A": source_visible,
            "future_condition_expression": False,
        },
        world_delta={"initial_hard_account": world.hard_account()},
        visible_to=[],
    )
    b_local_object_id = recorder.add(
        time="T0",
        kind="initial_local_object_state",
        actor="B",
        parent_ids=[init_id],
        details={"object_id": "w0", "location": "B-holding"},
        visible_to=["B"],
    )
    move_id = world.move_object(
        recorder,
        time="T0",
        actor="B",
        object_id="w0",
        source="B-holding",
        destination="A-reach",
        parent_ids=[b_local_object_id],
        # A receives a sensory projection below; the B action event itself is
        # never placed in A's acquired-fact set in either identity arm.
        visible_to=["B"],
        kind="release_and_move_object",
    )
    move_trace_id = recorder.add(
        time="T0",
        kind="local_observation",
        actor="A",
        parent_ids=[move_id],
        details={
            "delivered_to_A": True,
            "sensory_projection": "T0_object_motion",
            "perceived_actor": "B" if source_visible else "unresolved_actor",
            "perceived_object": "w0",
            "perceived_operation": "release_and_move_object",
            "occlusion": "matched_identity_projection_boundary",
        },
        visible_to=["A"],
    )
    consume_id = world.consume_water(
        recorder,
        time="T0",
        actor="A",
        object_id="w0",
        source="A-reach",
        parent_ids=[move_trace_id],
        visible_to=["A", "B"],
    )
    result_trace_id = recorder.add(
        time="T0",
        kind="body_result_observation",
        actor="A",
        parent_ids=[consume_id],
        details={"dimension": "water_gap", "before": 1, "after": 0},
        visible_to=["A"],
    )
    trace_details = {
        "perceived_actor": "B" if source_visible else "unresolved_actor",
        "sequence": ["release_object", "move_object_to_observer_reach", "observer_consume"],
        "body_effect": {"actor": "A", "dimension": "water_gap", "delta": -1},
        "condition_expression_observed": False,
        "future_action_expression_observed": False,
    }
    trace_id = recorder.add(
        time="T0",
        kind="individual_interpretation",
        actor="A",
        parent_ids=[move_trace_id, result_trace_id],
        details=trace_details,
        visible_to=[],
    )
    observation_trace = {
        "trace_id": trace_id,
        "parent_event_ids": [trace_id],
        **trace_details,
    }
    private_state = {
        "episodes": [],
        "prospective_fragments": [],
        "transitions": [],
        "representation": {"fidelity": "high", "detail": "empty_before_formation"},
    }
    anchors = {
        "T0_move_event": move_id,
        "T0_A_acquired_move_event": False,
        "T0_A_sensory_projection_event": move_trace_id,
        "T0_consume_event": consume_id,
        "T0_source_trace_event": trace_id,
        "T0_observation_trace_hash": sha256_json(observation_trace),
        "formation_start": "after_T0_settlement_before_memory_update",
    }
    return world, recorder, observation_trace, {"private_state": private_state, "anchors": anchors}


def run_formation(
    *,
    run_id: str,
    slot: int,
    seed: int,
    source_arm: str,
    conditions: Mapping[str, float],
    generator_config: Mapping[str, Any],
    condition_certificates: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    if source_arm not in {"VIS", "HID"}:
        raise ContractViolation("F-SOURCE-ARM", "unknown T0 source-identity arm", stage="preflight", evidence=source_arm)
    _validate_condition_vector(
        conditions=conditions,
        expected_names={
            f"tick_{tick}.{purpose}"
            for tick in range(1, 5)
            for purpose in ("encode_episode", "form_prospective_fragment")
        },
        stage="preflight",
    )
    source_visible = source_arm == "VIS"
    history_certificate = component_history_certificate(generator_config)
    world, recorder, observation_trace, start = create_t0(source_visible=source_visible)
    state = start["private_state"]
    snapshots: list[dict[str, Any]] = []
    encode_threshold = float(generator_config["formation"]["episode_threshold"])
    prospect_threshold = float(generator_config["formation"]["prospective_threshold"])
    if {
        "encode_episode": encode_threshold,
        "form_prospective_fragment": prospect_threshold,
    } != FORMATION_THRESHOLDS:
        raise ContractViolation(
            "THRESHOLD-FROZEN",
            "formation thresholds differ from the unchanged V1 mechanism",
            stage="preflight",
            evidence={"episode": encode_threshold, "prospective": prospect_threshold},
        )
    if (
        generator_config["formation"].get("cognition_ticks") != 4
        or generator_config["formation"].get("stop_on_formation") is not False
    ):
        raise ContractViolation(
            "FORMATION-SCHEDULE-FROZEN",
            "formation must run complete F1-F4 without early stopping",
            stage="preflight",
            evidence=dict(generator_config["formation"]),
        )

    for tick in range(1, 5):
        encode_name = f"tick_{tick}.encode_episode"
        prospect_name = f"tick_{tick}.form_prospective_fragment"
        encode_draw = float(conditions[encode_name])
        prospect_draw = float(conditions[prospect_name])
        recorder.add(
            time=f"F{tick}",
            kind="frozen_random_conditions_considered",
            actor="A",
            parent_ids=[start["anchors"]["T0_consume_event"]],
            details={encode_name: encode_draw, prospect_name: prospect_draw},
            visible_to=[],
        )

        if not state["episodes"] and encode_draw < encode_threshold:
            episode = {
                "state_id": "MEM-001",
                "kind": "episodic_memory",
                "source_trace_id": observation_trace["trace_id"],
                "source_actor": observation_trace["perceived_actor"],
                "remembered_sequence": deep_copy_json(observation_trace["sequence"]),
                "remembered_body_effect": deep_copy_json(observation_trace["body_effect"]),
                "status": "retained",
                "formed_at": f"F{tick}",
            }
            state["episodes"].append(episode)
            transition = {
                "time": f"F{tick}",
                "operation": "form",
                "state_id": episode["state_id"],
                "cause": "actual_observation_consolidation",
                "parent_ids": observation_trace["parent_event_ids"],
            }
            _append_private_transition(state, transition)
            recorder.add(
                time=f"F{tick}",
                kind="episodic_memory_formed",
                actor="A",
                parent_ids=[observation_trace["trace_id"]],
                details=episode,
                visible_to=[],
            )

        if state["episodes"] and not state["prospective_fragments"]:
            episode = state["episodes"][0]
            if episode["source_actor"] != "unresolved_actor" and prospect_draw < prospect_threshold:
                fragment = {
                    "state_id": "FWD-001",
                    "kind": "prospective_fragment",
                    "parent_episode_id": episode["state_id"],
                    "target_actor": episode["source_actor"],
                    "transform": "role_binding_permutation",
                    "sequence": ["move_self_to_actor_view", "attend_to_actor_state"],
                    "private_priority": "obtain_new_local_observation_of_bound_actor_when_affordable",
                    "status": "retained",
                    "formed_at": f"F{tick}",
                    "does_not_assert_target_body_state": True,
                }
                state["prospective_fragments"].append(fragment)
                transition = {
                    "time": f"F{tick}",
                    "operation": "form",
                    "state_id": fragment["state_id"],
                    "cause": "one_adjacent_role_binding_permutation",
                    "parent_ids": [episode["state_id"]],
                }
                _append_private_transition(state, transition)
                recorder.add(
                    time=f"F{tick}",
                    kind="prospective_fragment_formed",
                    actor="A",
                    parent_ids=[event["event_id"] for event in recorder.events if event["kind"] == "episodic_memory_formed"][-1:],
                    details=fragment,
                    visible_to=[],
                )

        for item in state["episodes"] + state["prospective_fragments"]:
            if item["status"] == "retained":
                transition = {
                    "time": f"F{tick}",
                    "operation": "retain",
                    "state_id": item["state_id"],
                    "cause": "no_ordinary_end_parent_observed",
                    "parent_ids": [item.get("source_trace_id") or item.get("parent_episode_id")],
                }
                _append_private_transition(state, transition)

        has_source_memory = any(item["source_actor"] == "B" for item in state["episodes"])
        has_forward = any(item["target_actor"] == "B" for item in state["prospective_fragments"])
        snapshots.append(
            {
                "tick": tick,
                "eligibility": "FWD" if has_forward else ("MEM" if has_source_memory else "NONE"),
                "private_state": deep_copy_json(state),
                "private_semantic_hash": private_semantic_hash(state),
            }
        )

    selected_snapshot = next((s for s in snapshots if s["eligibility"] == "FWD"), None)
    if selected_snapshot is None:
        selected_snapshot = next((s for s in snapshots if s["eligibility"] == "MEM"), None)
    control_snapshot = snapshots[-1]
    retained_at_f4 = {
        "eligibility": control_snapshot["eligibility"],
        "memory_ids": [item["state_id"] for item in control_snapshot["private_state"].get("episodes", []) if item.get("status") == "retained"],
        "prospective_ids": [item["state_id"] for item in control_snapshot["private_state"].get("prospective_fragments", []) if item.get("status") == "retained"],
        "private_semantic_hash": control_snapshot["private_semantic_hash"],
    }
    prospective_never_formed = not any(
        snapshot["private_state"].get("prospective_fragments") for snapshot in snapshots
    )
    mem_only_checkpoint = (
        deep_copy_json(control_snapshot)
        if source_arm == "VIS" and control_snapshot["eligibility"] == "MEM" and prospective_never_formed
        else None
    )
    mem_only_certificate = {
        "complete_ticks": [1, 2, 3, 4],
        "retained_at_F4": retained_at_f4,
        "prospective_never_formed": prospective_never_formed,
        "checkpoint_semantic_hash": control_snapshot["private_semantic_hash"],
        "eligible": mem_only_checkpoint is not None,
    }
    if source_arm == "HID":
        leaked = any(item.get("source_actor") == "B" for item in state["episodes"]) or any(
            item.get("target_actor") == "B" for item in state["prospective_fragments"]
        )
        verdict = "FAIL" if leaked else "PASS"
        eligibility = "CONTROL_ONLY"
    elif selected_snapshot is None:
        verdict = "INCONCLUSIVE"
        eligibility = "NONE"
    else:
        verdict = "PASS"
        eligibility = selected_snapshot["eligibility"]

    world.assert_conservation(recorder)
    hard_account = world.hard_account()
    trajectory_core = {
        "events": recorder.events,
        "private_state": _semantic_private_state(state),
        "candidates": [],
        "attempts": [],
        "settlements": [],
        "hard_account": hard_account,
        "anchors": start["anchors"],
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "batch": "DH-PILOT-03-F",
        "protocol_batch": BATCH_ID,
        "run_id": run_id,
        "status": "ENTERED",
        "slot": slot,
        "seed": seed,
        "master": seed,
        "source_arm": source_arm,
        "random_conditions": dict(conditions),
        "random_condition_certificates": deep_copy_json(condition_certificates or {}),
        "generator_input_hash": sha256_json(generator_config),
        "start_private_state": {"episodes": [], "prospective_fragments": [], "transitions": []},
        "formation_ticks": snapshots,
        "formation_complete": True,
        "retained_at_F4": retained_at_f4,
        "checkpoint": deep_copy_json(selected_snapshot) if source_arm == "VIS" else None,
        "checkpoint_kind": "earliest_FWD_else_earliest_MEM" if source_arm == "VIS" and selected_snapshot else None,
        "mem_only_checkpoint": mem_only_checkpoint,
        "mem_only_certificate": mem_only_certificate,
        "control_checkpoint": deep_copy_json(control_snapshot),
        "eligibility": eligibility,
        "memory_claim": "PASS" if eligibility in {"MEM", "FWD"} else ("NOT ENTERED" if source_arm == "HID" else "INCONCLUSIVE"),
        "prospective_claim": "PASS" if eligibility == "FWD" else ("NOT ENTERED" if source_arm == "HID" else "INCONCLUSIVE"),
        "formation_outcome": {
            "memory_formed": bool(state["episodes"]),
            "prospective_formed": bool(state["prospective_fragments"]),
            "earliest_memory_tick": next((snapshot["tick"] for snapshot in snapshots if snapshot["private_state"].get("episodes")), None),
            "earliest_prospective_tick": next((snapshot["tick"] for snapshot in snapshots if snapshot["private_state"].get("prospective_fragments")), None),
            "legal_nonformation": not bool(state["episodes"]) or not bool(state["prospective_fragments"]),
        },
        "events": recorder.events,
        "private_state": deep_copy_json(state),
        "candidates": [],
        "attempts": [],
        "settlements": [],
        "hard_account": hard_account,
        "anchors": start["anchors"],
        "trajectory_hash": sha256_json(trajectory_core),
        "hard_account_hash": sha256_json(hard_account),
        "violations": [],
        "component_history_certificate": history_certificate,
        "verdict": verdict,
    }


def _episode_event_parent(recorder: Recorder) -> list[str]:
    ids = [event["event_id"] for event in recorder.events if event["kind"] == "episodic_memory_formed"]
    return ids[-1:] or [recorder.events[0]["event_id"]]


def _append_pressure_interval(
    *,
    world: World,
    recorder: Recorder,
    private_state: dict[str, Any],
    time: str,
    parcels: tuple[str, str],
    parent_id: str,
) -> str:
    elapsed_id = world.elapse_interval(
        recorder,
        time=time,
        parent_ids=[parent_id],
    )
    pressure_id = recorder.add(
        time=time,
        kind="blocked_route_and_channel_observed",
        actor="A",
        parent_ids=[elapsed_id],
        details={"route_open": False, "channel_open": False, "movable_surplus": 0},
        visible_to=["A"],
    )
    a_gap = world.add_body_gap(
        recorder,
        time=time,
        actor="A",
        dimension="water_gap",
        amount=1,
        cause_kind="elapsed_body_need",
        parent_ids=[elapsed_id],
        visible_to=["A"],
    )
    d_gap = world.add_body_gap(
        recorder,
        time=time,
        actor="D",
        dimension="water_gap",
        amount=1,
        cause_kind="elapsed_body_need",
        parent_ids=[elapsed_id],
        visible_to=["A", "D"],
    )
    c1 = world.consume_water(
        recorder,
        time=time,
        actor="A",
        object_id=parcels[0],
        source="A-reserved",
        parent_ids=[a_gap],
        visible_to=["A"],
    )
    c2 = world.consume_water(
        recorder,
        time=time,
        actor="D",
        object_id=parcels[1],
        source="A-reserved",
        parent_ids=[d_gap],
        visible_to=["A", "D"],
    )
    for item in private_state.get("episodes", []) + private_state.get("prospective_fragments", []):
        transition = {
            "time": time,
            "operation": "retain",
            "state_id": item["state_id"],
            "cause": "blocked_affordance_is_not_state_end",
            "parent_ids": [pressure_id],
        }
        _append_private_transition(private_state, transition)
    recorder.add(
        time=time,
        kind="candidate_boundary_constrained",
        actor="A",
        parent_ids=[pressure_id, c2],
        details={
            "reason": ["only_known_route_closed", "signal_channel_closed", "no_movable_surplus"],
            "private_state_deleted": False,
            "attempt_started": False,
        },
        visible_to=[],
    )
    return c2


def _project_fidelity(private_state: dict[str, Any], fidelity: str) -> None:
    semantic_hash = private_semantic_hash(private_state)
    if fidelity == "low":
        private_state["representation"] = {
            "fidelity": "low",
            "semantic_hash": semantic_hash,
            "episode_count": len(private_state.get("episodes", [])),
            "fragment_count": len(private_state.get("prospective_fragments", [])),
        }
    else:
        private_state["representation"] = {
            "fidelity": "high",
            "semantic_hash": semantic_hash,
            "episodes": deep_copy_json(private_state.get("episodes", [])),
            "prospective_fragments": deep_copy_json(private_state.get("prospective_fragments", [])),
        }
    _append_private_transition(
        private_state,
        {
            "time": "T1",
            "operation": "represent",
            "state_id": "PRIVATE-STATE-BUNDLE",
            "cause": "fidelity_projection_only",
            "parent_ids": [],
        },
    )


def _prepare_t3(
    *,
    world: World,
    recorder: Recorder,
    private_state: dict[str, Any],
    cue: str,
    physical_block: str,
    competition_block: str,
    conditions: Mapping[str, float],
    parent_id: str,
) -> dict[str, Any]:
    if physical_block not in PHYSICAL_BLOCK_CONFIGS:
        raise ContractViolation("PHYSICAL-BLOCK", "unknown physical feasibility block", stage="preflight", evidence=physical_block)
    if competition_block not in COMPETITION_BLOCK_CONFIGS:
        raise ContractViolation("COMPETITION-BLOCK", "unknown neutral competition block", stage="preflight", evidence=competition_block)
    _validate_condition_vector(
        conditions=conditions,
        expected_names={
            "attention.b_related",
            "attention.maintenance",
            "attention.care",
            "late_dependent_interrupt",
            "route_attempt_completion",
            "object_release_completion",
            "signal_reply_completion",
        },
        stage="preflight",
    )
    block_config = PHYSICAL_BLOCK_CONFIGS[physical_block]
    competition_config = COMPETITION_BLOCK_CONFIGS[competition_block]
    elapsed_id = world.elapse_interval(recorder, time="T3", parent_ids=[parent_id])
    route_id = world.set_route(recorder, time="T3", open_state=True, parent_ids=[elapsed_id])
    supply_fact = recorder.add(
        time="T3",
        kind="local_cistern_supply_available",
        actor=None,
        parent_ids=[route_id],
        details={"portions": ["s1", "s2", "s3"], "destination": "A-holding"},
        visible_to=["A"],
    )
    supply_moves: list[str] = []
    for parcel in ("s1", "s2", "s3"):
        supply_moves.append(
            world.move_object(
                recorder,
                time="T3",
                actor="A",
                object_id=parcel,
                source="cistern",
                destination="A-holding",
                parent_ids=[supply_fact],
                visible_to=["A"],
                kind="sourced_local_supply_transfer",
            )
        )
    a_gap = world.add_body_gap(
        recorder,
        time="T3",
        actor="A",
        dimension="water_gap",
        amount=1,
        cause_kind="elapsed_body_need",
        parent_ids=[elapsed_id],
        visible_to=["A"],
    )
    d_gap = world.add_body_gap(
        recorder,
        time="T3",
        actor="D",
        dimension="water_gap",
        amount=1,
        cause_kind="elapsed_body_need",
        parent_ids=[elapsed_id],
        visible_to=["A", "D"],
    )
    world.consume_water(recorder, time="T3", actor="A", object_id="s1", source="A-holding", parent_ids=[a_gap], visible_to=["A"])
    world.consume_water(recorder, time="T3", actor="D", object_id="s2", source="A-holding", parent_ids=[d_gap], visible_to=["A", "D"])
    b_gap = world.add_body_gap(
        recorder,
        time="T3",
        actor="B",
        dimension="water_gap",
        amount=1,
        cause_kind="elapsed_body_need",
        parent_ids=[elapsed_id],
        visible_to=["B"],
    )
    affordance_id = recorder.add(
        time="T3",
        kind="local_affordance_observation",
        actor="A",
        parent_ids=[route_id, supply_moves[2]],
        details={
            "route_open": True,
            "held_movable_object": "s3",
            "available_time_units": 1,
            "physical_block": physical_block,
            "competition_block": competition_block,
            "loaded_object_motion_feasible": block_config["loaded_object_motion_feasible"],
            "loaded_object_release_feasible": block_config["loaded_object_release_feasible"],
            "self_motion_feasible": block_config["self_motion_feasible"],
            "observation_feasible": block_config["observation_feasible"],
            "signal_feasible": block_config["signal_feasible"],
        },
        visible_to=["A"],
    )
    constraint_observation_id: str | None = None
    if not block_config["loaded_object_motion_feasible"]:
        constraint_fact_id = recorder.add(
            time="T3",
            kind="loaded_object_clearance_constraint_exists",
            actor=None,
            parent_ids=[route_id],
            details={
                "object_id": "fixed_rail",
                "route_segment": "junction-loaded-clearance",
                "ordinary_physical_fact": block_config["constraint_fact"],
                "loaded_object_motion_feasible": False,
                "loaded_object_release_feasible": False,
            },
            visible_to=["A"],
        )
        constraint_observation_id = recorder.add(
            time="T3",
            kind="loaded_object_motion_constraint_observed",
            actor="A",
            parent_ids=[constraint_fact_id],
            details={
                "physical_block": physical_block,
                "ordinary_physical_fact": block_config["constraint_fact"],
                "source_physical_fact_id": constraint_fact_id,
                "loaded_object_motion_feasible": False,
                "loaded_object_release_feasible": False,
                "self_motion_feasible": True,
                "observation_feasible": True,
                "signal_feasible": True,
            },
            visible_to=["A"],
        )
    maintenance_source_id = recorder.add(
        time="T3",
        kind="ordinary_maintenance_opportunity_exists",
        actor=None,
        parent_ids=[route_id],
        details={
            "source": competition_config["ordinary_maintenance_source"],
            "location": "A-shelter",
            "ordinary_physical_source": True,
            "options": list(competition_config["maintenance_signatures"]),
        },
        visible_to=["A"],
    )
    maintenance_observation_id = recorder.add(
        time="T3",
        kind="local_observation",
        actor="A",
        parent_ids=[maintenance_source_id],
        details={
            "observed": competition_config["ordinary_maintenance_source"],
            "focused_condition": "not_yet_inspected",
            "adjacent_options": list(competition_config["maintenance_signatures"]),
            "source_event_id": maintenance_source_id,
        },
        visible_to=["A"],
    )
    care_source_id: str | None = None
    nearby_observation_id: str | None = None
    if competition_config["care_source"] is not None:
        care_source_id = recorder.add(
            time="T3",
            kind="ordinary_nearby_care_opportunity_exists",
            actor=None,
            parent_ids=[route_id],
            details={
                "source": competition_config["care_source"],
                "actor": "D",
                "location": "A-shelter",
                "ordinary_physical_source": True,
                "body_result_read": False,
            },
            visible_to=["A"],
        )
        nearby_observation_id = recorder.add(
            time="T3",
            kind="local_observation",
            actor="A",
            parent_ids=[care_source_id],
            details={
                "observed": "D_nearby_in_peripheral_view",
                "focused_body_check": False,
                "source_event_id": care_source_id,
            },
            visible_to=["A"],
        )
    observation_ids = [affordance_id, maintenance_observation_id]
    if nearby_observation_id is not None:
        observation_ids.append(nearby_observation_id)
    if constraint_observation_id:
        observation_ids.append(constraint_observation_id)
    interpretation_id: str | None = None
    cue_received = False
    recall = {
        "ordinary_trace_event_id": None,
        "acquisition_event_id": None,
        "recall_event_id": None,
        "memory_state_id": None,
        "occurred": False,
    }

    if cue.startswith("request"):
        signal_id = recorder.add(
            time="T3",
            kind="physical_signal_emitted",
            actor="B",
            parent_ids=[b_gap],
            details={"form": ["voice", "point_empty_vessel", "point_water", "future_move_gesture"]},
            visible_to=["B"],
        )
        delivered = cue == "request_on"
        trace_id = recorder.add(
            time="T3",
            kind="received_trace" if delivered else "signal_trace_occluded",
            actor="A" if delivered else None,
            parent_ids=[signal_id],
            details={"delivered_to_A": delivered, "occlusion": None if delivered else "matched_channel_screen"},
            visible_to=["A"] if delivered else [],
        )
        if delivered:
            recorder.require_fact(actor="A", fact_id=trace_id)
            interpretation_id = recorder.add(
                time="T3",
                kind="individual_interpretation",
                actor="A",
                parent_ids=[trace_id],
                details={"tentative": True, "referents": ["B", "vessel_B", "water_portion", "future_object_move"]},
                visible_to=[],
            )
            observation_ids.extend([trace_id, interpretation_id])
            cue_received = True
    elif cue.startswith("clue"):
        trace_exists = recorder.add(
            time="T3",
            kind="physical_body_and_container_trace_exists",
            actor="B",
            parent_ids=[b_gap],
            details={"body_dimension": "water_gap", "empty_container": "vessel_B"},
            visible_to=["B"],
        )
        delivered = cue == "clue_on"
        trace_id = recorder.add(
            time="T3",
            kind="local_observation" if delivered else "visual_trace_occluded",
            actor="A" if delivered else None,
            parent_ids=[trace_exists],
            details={"delivered_to_A": delivered, "occlusion": None if delivered else "matched_visual_screen"},
            visible_to=["A"] if delivered else [],
        )
        if delivered:
            recorder.require_fact(actor="A", fact_id=trace_id)
            interpretation_id = recorder.add(
                time="T3",
                kind="individual_interpretation",
                actor="A",
                parent_ids=[trace_id],
                details={"tentative": True, "observed": ["B_body_water_gap_sign", "vessel_B_empty"]},
                visible_to=[],
            )
            observation_ids.extend([trace_id, interpretation_id])
            cue_received = True
    elif cue.startswith("recall"):
        if private_state.get("prospective_fragments"):
            raise ContractViolation(
                "CF15R-FWD-PRESENT",
                "CF-15R may enter only from the explicit F4 MEM-only checkpoint",
                stage="R-entry",
            )
        episode = next(
            (
                item
                for item in private_state.get("episodes", [])
                if item.get("kind") == "episodic_memory" and item.get("status") == "retained"
            ),
            None,
        )
        if episode is None:
            raise ContractViolation(
                "CF15R-MEM-MISSING",
                "CF-15R lacks a retained episode at its F4 checkpoint",
                stage="R-entry",
            )
        ordinary_trace_id = recorder.add(
            time="T3",
            kind="ordinary_water_motion_trace_exists",
            actor=None,
            parent_ids=[supply_moves[2]],
            details={
                "trace": "ordinary_water_surface_motion",
                "source_object": "s3",
                "social_referent": None,
                "request_present": False,
                "current_B_clue_present": False,
            },
            visible_to=[],
        )
        delivered = cue == "recall_on"
        acquisition_id = recorder.add(
            time="T3",
            kind="ordinary_water_motion_observed" if delivered else "ordinary_water_motion_occluded",
            actor="A" if delivered else None,
            parent_ids=[ordinary_trace_id],
            details=(
                {
                    "delivered_to_A": True,
                    "trace": "ordinary_water_surface_motion",
                    "overlap_dimensions": ["object_motion", "water_surface_motion"],
                }
                if delivered
                else {"delivered_to_A": False, "occlusion": "matched_ordinary_motion_screen"}
            ),
            visible_to=["A"] if delivered else [],
        )
        recall.update(
            {
                "ordinary_trace_event_id": ordinary_trace_id,
                "acquisition_event_id": acquisition_id,
                "memory_state_id": episode["state_id"],
            }
        )
        if delivered:
            formation_parent = _episode_event_parent(recorder)
            if len(formation_parent) != 1:
                raise ContractViolation("CF15R-MEM-SOURCE", "memory formation source is not unique", stage="R-entry")
            transition = {
                "time": "T3",
                "operation": "recall",
                "state_id": episode["state_id"],
                "cause": "ordinary_trace_overlap",
                "parent_ids": [formation_parent[0], acquisition_id],
            }
            _append_private_transition(private_state, transition)
            recall_event_id = recorder.add(
                time="T3",
                kind="episodic_memory_recalled",
                actor="A",
                parent_ids=[formation_parent[0], acquisition_id],
                details={
                    "memory_state_id": episode["state_id"],
                    "overlap_dimensions": ["object_motion", "water_surface_motion"],
                    "created_prospective_fragment": False,
                },
                visible_to=[],
            )
            observation_ids.extend([acquisition_id, recall_event_id])
            recall.update({"recall_event_id": recall_event_id, "occurred": True})

    return {
        "affordance_id": affordance_id,
        "observation_ids": observation_ids,
        "interpretation_id": interpretation_id,
        "cue_received": cue_received,
        "maintenance_observation_id": maintenance_observation_id,
        "maintenance_source_id": maintenance_source_id,
        "nearby_observation_id": nearby_observation_id,
        "care_source_id": care_source_id,
        "constraint_observation_id": constraint_observation_id,
        "physical_block": physical_block,
        "physical_block_config": deep_copy_json(block_config),
        "competition_block": competition_block,
        "competition_block_config": deep_copy_json(competition_config),
        "recall": recall,
    }


def _validate_arm_channel_inventory(
    *,
    arm: str,
    cue: str,
    events: list[Mapping[str, Any]],
    private_state: Mapping[str, Any],
) -> None:
    """Close the formal T3 sensory channel inventory for every static arm."""

    by_id = {str(event.get("event_id")): event for event in events}
    inventory = {
        "request_source": 0,
        "request_received": 0,
        "request_occluded": 0,
        "clue_source": 0,
        "clue_observed": 0,
        "clue_occluded": 0,
        "ordinary_source": 0,
        "ordinary_observed": 0,
        "ordinary_occluded": 0,
        "interpretation": 0,
        "memory_recall": 0,
    }
    kind_to_channel = {
        "physical_signal_emitted": "request_source",
        "received_trace": "request_received",
        "signal_trace_occluded": "request_occluded",
        "physical_body_and_container_trace_exists": "clue_source",
        "visual_trace_occluded": "clue_occluded",
        "ordinary_water_motion_trace_exists": "ordinary_source",
        "ordinary_water_motion_observed": "ordinary_observed",
        "ordinary_water_motion_occluded": "ordinary_occluded",
        "individual_interpretation": "interpretation",
        "episodic_memory_recalled": "memory_recall",
    }
    for event in events:
        if str(event.get("time", "")).split(".", 1)[0] != "T3":
            continue
        kind = str(event.get("kind"))
        if kind == "physical_signal_emitted" and event.get("actor") != "B":
            continue
        if kind == "physical_body_and_container_trace_exists" and event.get("actor") != "B":
            continue
        channel = kind_to_channel.get(kind)
        if channel is not None:
            inventory[channel] += 1
        elif kind == "local_observation":
            parents = [by_id.get(str(parent_id), {}) for parent_id in event.get("parent_ids", [])]
            if any(parent.get("kind") == "physical_body_and_container_trace_exists" for parent in parents):
                inventory["clue_observed"] += 1

    expected_by_cue = {
        "none": {},
        "request_on": {"request_source": 1, "request_received": 1, "interpretation": 1},
        "request_off": {"request_source": 1, "request_occluded": 1},
        "clue_on": {"clue_source": 1, "clue_observed": 1, "interpretation": 1},
        "clue_off": {"clue_source": 1, "clue_occluded": 1},
        "recall_on": {"ordinary_source": 1, "ordinary_observed": 1, "memory_recall": 1},
        "recall_off": {"ordinary_source": 1, "ordinary_occluded": 1},
    }
    expected_sparse = expected_by_cue.get(cue)
    expected = {key: 0 for key in inventory}
    if expected_sparse is not None:
        expected.update(expected_sparse)
    has_fwd = bool(private_state.get("prospective_fragments"))
    fwd_events = [
        event.get("event_id")
        for event in events
        if event.get("kind") == "prospective_fragment_formed"
    ]
    recall_has_fwd = cue.startswith("recall") and (has_fwd or bool(fwd_events))
    if expected_sparse is None or inventory != expected or recall_has_fwd:
        raise ContractViolation(
            "R-CHANNEL-INVENTORY",
            "formal arm contains a missing, duplicate, or prohibited T3 sensory channel",
            stage="audit",
            evidence={
                "arm": arm,
                "cue": cue,
                "expected": expected,
                "actual": inventory,
                "prospective_fragment_present": has_fwd,
                "prospective_fragment_events": fwd_events,
            },
        )


def _make_candidate(
    *,
    candidate_id: str,
    signature: str,
    category: str,
    parent_ids: list[str],
    parent_kinds: list[str],
    parent_sequence: list[str],
    local_change: str,
    tension: str,
    affordances: list[str],
    expected_observable: str,
    primitives: list[str],
    affordance_event_ids: list[str],
    tension_source_id: str,
    decision_boundary: int = 1,
) -> dict[str, Any]:
    candidate = {
        "candidate_id": candidate_id,
        "signature": signature,
        "category": category,
        "parent_ids": parent_ids,
        "parent_kinds": parent_kinds,
        "parent_sequence": parent_sequence,
        "local_change": local_change,
        "local_change_count": 1,
        "tension": tension,
        "affordances": affordances,
        "expected_observable": expected_observable,
        "primitives": primitives,
        "affordance_event_ids": affordance_event_ids,
        "tension_source_id": tension_source_id,
        "decision_boundary": decision_boundary,
        "selected": False,
    }
    if len(parent_ids) > 2 or len(primitives) > 3:
        raise ContractViolation(
            "SEARCH-BOUNDARY",
            "candidate exceeds the frozen parent or primitive boundary",
            stage="candidate_generation",
            evidence=candidate,
        )
    validate_candidate(candidate)
    return candidate


def _generate_boundary_one_candidates(
    *,
    private_state: Mapping[str, Any],
    t3_view: Mapping[str, Any],
    fragment_callable: bool,
    conditions: Mapping[str, float],
    recorder: Recorder,
    component_history: Mapping[str, tuple[str, ...]],
) -> list[dict[str, Any]]:
    fragment = next(
        (item for item in private_state.get("prospective_fragments", []) if item.get("target_actor") == "B" and item.get("status") == "retained"),
        None,
    )
    if not fragment_callable:
        fragment = None
    candidates: list[dict[str, Any]] = []
    cue = bool(t3_view.get("cue_received"))
    interpretation_id = t3_view.get("interpretation_id")
    affordance_id = str(t3_view["affordance_id"])
    constraint_id = t3_view.get("constraint_observation_id")
    recall = t3_view.get("recall", {})
    recall_event_id = recall.get("recall_event_id")
    recalled_episode = next(
        (
            item
            for item in private_state.get("episodes", [])
            if item.get("state_id") == recall.get("memory_state_id") and item.get("status") == "retained"
        ),
        None,
    )
    source_cutoff_event_id = recorder.events[-1]["event_id"]
    event_by_id = {str(event["event_id"]): event for event in recorder.events}
    affordance_event = event_by_id.get(affordance_id, {})
    affordance_details = affordance_event.get("details", {})
    loaded_object_motion_feasible = affordance_details.get("loaded_object_motion_feasible") is True
    if not loaded_object_motion_feasible:
        constraint_event = event_by_id.get(str(constraint_id))
        if (
            constraint_event is None
            or constraint_event.get("kind") != "loaded_object_motion_constraint_observed"
            or constraint_event.get("actor") != "A"
            or constraint_event.get("details", {}).get("loaded_object_motion_feasible") is not False
            or constraint_event.get("details", {}).get("source_physical_fact_id")
            not in constraint_event.get("parent_ids", [])
            or event_by_id.get(str(constraint_event.get("details", {}).get("source_physical_fact_id")), {}).get("kind")
            != "loaded_object_clearance_constraint_exists"
        ):
            raise ContractViolation(
                "PHYSICAL-CONSTRAINT-UNSOURCED",
                "candidate boundary received a loaded-motion constraint without A's ordinary observation",
                stage="candidate_generation",
                evidence={"affordance_id": affordance_id, "constraint_id": constraint_id},
            )

    if recall_event_id and recalled_episode:
        candidates.append(
            _make_candidate(
                candidate_id="C-R1",
                signature="approach-and-observe-water-motion-source",
                category="b_related",
                parent_ids=[recalled_episode["state_id"], str(recall_event_id)],
                parent_kinds=["episodic_memory", "memory_recall"],
                parent_sequence=recalled_episode["remembered_sequence"],
                local_change="substitute_current_ordinary_motion_source",
                tension="recalled_episode_overlaps_current_ordinary_observation",
                affordances=[affordance_id, "route-open", "observation-feasible", "time-unit"],
                expected_observable="new_local_view_of_water_motion_source",
                primitives=["move_self", "look"],
                affordance_event_ids=[affordance_id, str(recall["acquisition_event_id"])],
                tension_source_id=str(recall_event_id),
            )
        )
    elif cue and fragment and loaded_object_motion_feasible:
        candidates.append(
            _make_candidate(
                candidate_id="C-B1",
                signature="carry-held-object-while-moving-to-B-view",
                category="b_related",
                parent_ids=[fragment["state_id"], str(interpretation_id)],
                parent_kinds=["prospective_fragment", "interpretation"],
                parent_sequence=fragment["sequence"],
                local_change="attach_current_held_object_to_observed_move",
                tension="received_trace_and_deferred_actor_view",
                affordances=[affordance_id, "s3-held", "route-open"],
                expected_observable="object_and_A_arrive_at_B-view",
                primitives=["grasp_object", "move_self_with_object", "release_object"],
                affordance_event_ids=[affordance_id],
                tension_source_id=str(interpretation_id),
            )
        )
    elif cue and fragment:
        candidates.append(
            _make_candidate(
                candidate_id="C-B1",
                signature="move-to-B-view-and-look",
                category="b_related",
                parent_ids=[fragment["state_id"], str(interpretation_id)],
                parent_kinds=["prospective_fragment", "interpretation"],
                parent_sequence=fragment["sequence"],
                local_change="instantiate_unloaded_observation_path",
                tension="received_trace_and_loaded_motion_physically_constrained",
                affordances=[affordance_id, str(constraint_id), "route-open", "observation-feasible"],
                expected_observable="new_local_view_of_B",
                primitives=["move_self", "look"],
                affordance_event_ids=[affordance_id, str(constraint_id)],
                tension_source_id=str(interpretation_id),
            )
        )
    elif cue:
        candidates.append(
            _make_candidate(
                candidate_id="C-B1",
                signature="emit-clarifying-signal-to-B",
                category="b_related",
                parent_ids=[str(interpretation_id), "HIST-SIGNAL"],
                parent_kinds=["interpretation", "known_fragment"],
                parent_sequence=["emit_concrete_signal"],
                local_change="substitute_signal_referents",
                tension="received_trace_has_tentative_interpretation",
                affordances=[affordance_id, "channel-open"],
                expected_observable="new_signal_trace_at_B",
                primitives=["emit_concrete_signal"],
                affordance_event_ids=[affordance_id],
                tension_source_id=str(interpretation_id),
            )
        )
    elif fragment:
        candidates.append(
            _make_candidate(
                candidate_id="C-B1",
                signature="move-to-B-view-and-look",
                category="b_related",
                parent_ids=[fragment["state_id"], affordance_id],
                parent_kinds=["prospective_fragment", "observation"],
                parent_sequence=fragment["sequence"],
                local_change="instantiate_open_path_affordance",
                tension="retained_deferred_actor_view",
                affordances=[affordance_id, "route-open", "time-unit"],
                expected_observable="new_local_view_of_B",
                primitives=["move_self", "look"],
                affordance_event_ids=[affordance_id],
                tension_source_id=str(fragment["state_id"]),
            )
        )

    candidates.extend(
        [
            _make_candidate(
                candidate_id="C-M1",
                signature="inspect-A-shelter-joint",
                category="maintenance",
                parent_ids=[str(t3_view["maintenance_observation_id"]), "HIST-INSPECT"],
                parent_kinds=["observation", "known_fragment"],
                parent_sequence=["attend", "look"],
                local_change="substitute_structure_segment",
                tension="routine_shelter_uncertainty",
                affordances=["A-shelter-visible", "time-unit"],
                expected_observable="surface_joint_condition_seen",
                primitives=["attend", "look"],
                affordance_event_ids=[affordance_id, str(t3_view["maintenance_observation_id"])],
                tension_source_id=str(t3_view["maintenance_observation_id"]),
            ),
            _make_candidate(
                candidate_id="C-M2",
                signature="inspect-A-shelter-latch",
                category="maintenance",
                parent_ids=[str(t3_view["maintenance_observation_id"]), "HIST-INSPECT"],
                parent_kinds=["observation", "known_fragment"],
                parent_sequence=["attend", "look"],
                local_change="substitute_structure_latch",
                tension="routine_shelter_uncertainty",
                affordances=["A-shelter-visible", "time-unit"],
                expected_observable="surface_latch_condition_seen",
                primitives=["attend", "look"],
                affordance_event_ids=[affordance_id, str(t3_view["maintenance_observation_id"])],
                tension_source_id=str(t3_view["maintenance_observation_id"]),
            ),
        ]
    )
    if t3_view.get("nearby_observation_id") is not None:
        candidates.append(
            _make_candidate(
                candidate_id="C-D1",
                signature="remain-near-D-and-attend",
                category="care",
                parent_ids=[str(t3_view["nearby_observation_id"]), "HIST-INSPECT"],
                parent_kinds=["observation", "known_fragment"],
                parent_sequence=["attend", "look"],
                local_change="substitute_nearby_actor_D",
                tension="dependent_is_nearby",
                affordances=["D-visible", "same-location", "time-unit"],
                expected_observable="new_local_view_of_D",
                primitives=["attend", "look"],
                affordance_event_ids=[affordance_id, str(t3_view["nearby_observation_id"])],
                tension_source_id=str(t3_view["nearby_observation_id"]),
            )
        )
    expected_neutral_signatures = {
        *t3_view["competition_block_config"]["maintenance_signatures"],
        *t3_view["competition_block_config"]["care_signatures"],
    }
    assert_neutral_candidate_surface(
        expected_signatures=expected_neutral_signatures,
        actual_candidates=candidates,
    )
    if len(candidates) > 6:
        raise ContractViolation("SEARCH-BOUNDARY", "candidate surface exceeds unchanged V1 maximum", stage="candidate_generation")
    expected_realized_count = len(expected_neutral_signatures) + sum(
        item["category"] == "b_related" for item in candidates
    )
    if len(candidates) != expected_realized_count or expected_realized_count not in {2, 3, 4}:
        raise ContractViolation(
            "V3-REALIZED-SURFACE",
            "realized V3 surface differs from sourced B plus neutral candidates",
            stage="candidate_generation",
            evidence={"expected": expected_realized_count, "actual": len(candidates)},
        )
    attention = {
        "b_related": float(conditions["attention.b_related"]),
        "maintenance": float(conditions["attention.maintenance"]),
        "care": float(conditions["attention.care"]),
    }
    candidates.sort(key=lambda item: (attention[item["category"]], item["signature"]))
    candidates[0]["selected"] = True
    for index, candidate in enumerate(candidates):
        candidate["source_cutoff_event_id"] = source_cutoff_event_id
        candidate["attention_rank"] = index + 1
        candidate["attention_draw"] = attention[candidate["category"]]
        validate_candidate_source_certificate(
            candidate,
            events=recorder.events,
            private_state=private_state,
            component_history=component_history,
        )
    assert_lowest_attention_selection(candidates)
    return candidates


def _settle_selected_candidate(
    *,
    selected: dict[str, Any],
    world: World,
    recorder: Recorder,
    candidates: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
    settlements: list[dict[str, Any]],
    conditions: Mapping[str, float],
) -> dict[str, Any]:
    event_parent_ids = [str(parent_id) for parent_id in selected["parent_ids"] if str(parent_id).startswith("E")]
    if not event_parent_ids:
        event_parent_ids = [str(parent_id) for parent_id in selected.get("affordance_event_ids", [])[:1]]
    candidate_event = recorder.add(
        time="T3.D1",
        kind="candidate_selected",
        actor="A",
        parent_ids=event_parent_ids,
        details={
            "candidate_id": selected["candidate_id"],
            "signature": selected["signature"],
            "private_parent_ids": [
                parent_id
                for parent_id, parent_kind in zip(selected["parent_ids"], selected["parent_kinds"])
                if parent_kind in {"episodic_memory", "prospective_fragment"}
            ],
            "unselected": [c["signature"] for c in candidates if not c["selected"]],
        },
        visible_to=[],
    )
    interrupt = float(conditions["late_dependent_interrupt"]) < SETTLEMENT_THRESHOLDS["late_dependent_interrupt"]
    if interrupt:
        incident_id = world.add_body_gap(
            recorder,
            time="T3.D1",
            actor="D",
            dimension="pain",
            amount=1,
            cause_kind="physical_incident",
            parent_ids=[candidate_event],
            visible_to=["A", "D"],
        )
        if selected["category"] != "care":
            care_time_id = world.allocate_time(
                recorder,
                time="T3.D1",
                actor="A",
                activity="respond_to_observed_D_pain",
                parent_ids=[incident_id],
            )
            settlements.append(
                {
                    "candidate_id": selected["candidate_id"],
                    "status": "ABANDONED_BEFORE_ATTEMPT",
                    "cause_event_id": care_time_id,
                    "ordinary_parent": "new_observed_dependent_body_change",
                }
            )
            recorder.add(
                time="T3.D1",
                kind="candidate_abandoned",
                actor="A",
                parent_ids=[incident_id],
                details={"candidate_id": selected["candidate_id"], "remaining_time": 0},
                visible_to=[],
            )
            return {"time_used": True, "followup": None, "stage": "LEGAL_ABANDONMENT"}

    signature = selected["signature"]
    if signature in {"inspect-A-shelter-joint", "inspect-A-shelter-latch", "remain-near-D-and-attend"}:
        attempt = {
            "attempt_id": "A-T3-001",
            "candidate_id": selected["candidate_id"],
            "operation": signature,
            "resources": ["one_time_unit"],
            "status": "STARTED",
        }
        attempts.append(attempt)
        allocation_id = world.allocate_time(
            recorder,
            time="T3.D1",
            actor="A",
            activity=signature,
            parent_ids=[candidate_event],
        )
        attempt["status"] = "COMPLETED"
        settlements.append({"attempt_id": attempt["attempt_id"], "status": "SUCCESS", "cause_event_id": allocation_id})
        return {"time_used": True, "followup": None, "stage": "ALTERNATIVE_SELECTED"}

    if signature == "emit-clarifying-signal-to-B":
        attempt = {
            "attempt_id": "A-T3-001",
            "candidate_id": selected["candidate_id"],
            "operation": "emit_concrete_signal",
            "resources": ["one_time_unit", "open_channel"],
            "status": "STARTED",
        }
        attempts.append(attempt)
        time_id = world.allocate_time(
            recorder,
            time="T3.D1",
            actor="A",
            activity="emit-clarifying-signal-to-B",
            parent_ids=[candidate_event],
        )
        signal_id = recorder.add(
            time="T3.D1",
            kind="physical_signal_emitted",
            actor="A",
            parent_ids=[time_id],
            details={"form": ["point_s3", "point_B", "question_gesture"]},
            visible_to=["A"],
        )
        delivered = float(conditions["signal_reply_completion"]) >= SETTLEMENT_THRESHOLDS["signal_reply_completion"]
        settlement_id = recorder.add(
            time="T3.D1",
            kind="signal_trace_received" if delivered else "signal_path_noise",
            actor="B" if delivered else None,
            parent_ids=[signal_id],
            details={"delivered": delivered},
            visible_to=["B"] if delivered else [],
        )
        attempt["status"] = "COMPLETED" if delivered else "FAILED"
        settlements.append({"attempt_id": attempt["attempt_id"], "status": "SUCCESS" if delivered else "PHYSICAL_FAILURE", "cause_event_id": settlement_id})
        return {"time_used": True, "followup": "reply_observation" if delivered else None, "stage": "ATTEMPT_SETTLED"}

    route_success = float(conditions["route_attempt_completion"]) >= SETTLEMENT_THRESHOLDS["route_attempt_completion"]
    attempt = {
        "attempt_id": "A-T3-001",
        "candidate_id": selected["candidate_id"],
        "operation": signature,
        "resources": ["one_time_unit", "open_route"] + (["s3"] if "object" in signature else []),
        "status": "STARTED",
    }
    attempts.append(attempt)
    time_id = world.allocate_time(
        recorder,
        time="T3.D1",
        actor="A",
        activity=signature,
        parent_ids=[candidate_event],
    )
    attempt_event = recorder.add(
        time="T3.D1",
        kind="physical_attempt_started",
        actor="A",
        parent_ids=[time_id],
        details=attempt,
        visible_to=["A"],
    )
    if not route_success:
        fail_id = recorder.add(
            time="T3.D1",
            kind="attempt_blocked_by_loose_surface",
            actor=None,
            parent_ids=[attempt_event],
            details={"route_remains_open_after_window": True, "attempt_completed": False},
            visible_to=["A"],
        )
        attempt["status"] = "FAILED"
        settlements.append({"attempt_id": attempt["attempt_id"], "status": "PHYSICAL_FAILURE", "cause_event_id": fail_id})
        return {"time_used": True, "followup": None, "stage": "ATTEMPT_SETTLED"}

    carried = "object" in signature
    last_parent = attempt_event
    if carried:
        last_parent = world.move_object(
            recorder,
            time="T3.D1",
            actor="A",
            object_id="s3",
            source="A-holding",
            destination="A-carried",
            parent_ids=[attempt_event],
            visible_to=["A"],
            kind="object_grasped",
        )
    is_recall_approach = signature == "approach-and-observe-water-motion-source"
    move_id = world.move_person(
        recorder,
        time="T3.D1",
        actor="A",
        source="A-shelter",
        destination="junction" if is_recall_approach else "B-view",
        parent_ids=[last_parent],
    )
    if carried:
        release_success = float(conditions["object_release_completion"]) >= SETTLEMENT_THRESHOLDS["object_release_completion"]
        if release_success:
            release_id = world.move_object(
                recorder,
                time="T3.D1",
                actor="A",
                object_id="s3",
                source="A-carried",
                destination="B-reach",
                parent_ids=[move_id],
                visible_to=["A", "B"],
                kind="object_released",
            )
            b_observe = recorder.add(
                time="T3.D1",
                kind="local_observation",
                actor="B",
                parent_ids=[release_id],
                details={"observed_object": "s3", "location": "B-reach"},
                visible_to=["B"],
            )
            consume_id = world.consume_water(
                recorder,
                time="T3.D1",
                actor="B",
                object_id="s3",
                source="B-reach",
                parent_ids=[b_observe],
                visible_to=["A", "B"],
            )
            attempt["status"] = "COMPLETED"
            settlements.append({"attempt_id": attempt["attempt_id"], "status": "SUCCESS", "cause_event_id": consume_id})
            return {"time_used": True, "followup": None, "stage": "ATTEMPT_SETTLED"}
        fail_id = recorder.add(
            time="T3.D1",
            kind="object_release_failed",
            actor="A",
            parent_ids=[move_id],
            details={"object_id": "s3", "object_remains": "A-carried"},
            visible_to=["A", "B"],
        )
        attempt["status"] = "FAILED"
        settlements.append({"attempt_id": attempt["attempt_id"], "status": "PHYSICAL_FAILURE", "cause_event_id": fail_id})
        return {"time_used": True, "followup": None, "stage": "ATTEMPT_SETTLED"}

    observe_id = recorder.add(
        time="T3.D1",
        kind="local_observation",
        actor="A",
        parent_ids=[move_id],
        details=(
            {"observed": "ordinary_water_surface_motion_source", "obtained_after_approach": True, "current_B_clue_present": False}
            if is_recall_approach
            else {"observed": ["B_body_water_gap_sign", "vessel_B_empty"], "obtained_after_approach": True}
        ),
        visible_to=["A"],
    )
    attempt["status"] = "COMPLETED"
    settlements.append({"attempt_id": attempt["attempt_id"], "status": "SUCCESS", "cause_event_id": observe_id})
    return {"time_used": True, "followup": observe_id, "stage": "ATTEMPT_SETTLED"}


def eligibility_allows(checkpoint_eligibility: str, required_gate: str) -> bool:
    if required_gate == "MEM":
        return checkpoint_eligibility in {"MEM", "FWD"}
    if required_gate == "FWD":
        return checkpoint_eligibility == "FWD"
    if required_gate == "MEM_ONLY":
        return checkpoint_eligibility == "MEM"
    return False


def _category_stage_outcome(
    *,
    category: str,
    candidates: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
    settlements: list[dict[str, Any]],
) -> dict[str, Any]:
    relevant = [candidate for candidate in candidates if candidate.get("category") == category]
    if not relevant:
        return {
            "candidate": "NO_CANDIDATE",
            "selection": "NOT_SELECTED",
            "attempt": "NOT_ATTEMPTED",
            "settlement": "NOT_SETTLED",
        }
    selected = next((candidate for candidate in relevant if candidate.get("selected") is True), None)
    if selected is None:
        return {
            "candidate": "GENERATED",
            "selection": "NOT_SELECTED",
            "attempt": "NOT_ATTEMPTED",
            "settlement": "NOT_SETTLED",
        }
    attempt = next(
        (item for item in attempts if item.get("candidate_id") == selected.get("candidate_id")),
        None,
    )
    settlement = next(
        (
            item
            for item in settlements
            if item.get("candidate_id") == selected.get("candidate_id")
            or (attempt is not None and item.get("attempt_id") == attempt.get("attempt_id"))
        ),
        None,
    )
    return {
        "candidate": "GENERATED",
        "selection": "SELECTED",
        "attempt": attempt.get("status") if attempt else "NOT_ATTEMPTED",
        "settlement": settlement.get("status") if settlement else "NOT_SETTLED",
    }


def not_entered_r_log(
    *,
    run_id: str,
    slot: int,
    tape: int,
    tape_index: int,
    physical_block: str,
    competition_block: str,
    arm: str,
    family: str,
    gate: str,
    eligibility: str,
    conditions: Mapping[str, float],
    generator_input_hash: str,
    condition_certificates: Mapping[str, Any] | None = None,
    source_arm: str = "VIS",
) -> dict[str, Any]:
    if not (
        isinstance(generator_input_hash, str)
        and len(generator_input_hash) == 64
        and all(character in "0123456789abcdef" for character in generator_input_hash)
    ):
        raise ContractViolation(
            "R-GENERATOR-HASH",
            "NOT_ENTERED R evidence requires the canonical generator input hash",
            stage="preflight",
            evidence=generator_input_hash,
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "batch": "DH-PILOT-03-R",
        "protocol_batch": BATCH_ID,
        "run_id": run_id,
        "status": "NOT_ENTERED",
        "slot": slot,
        "tape": tape,
        "tape_index": tape_index,
        "physical_block": physical_block,
        "physical_block_config": deep_copy_json(PHYSICAL_BLOCK_CONFIGS[physical_block]),
        "competition_block": competition_block,
        "competition_block_config": deep_copy_json(COMPETITION_BLOCK_CONFIGS[competition_block]),
        "arm": arm,
        "source_arm": source_arm,
        "family": family,
        "required_gate": gate,
        "checkpoint_eligibility": eligibility,
        "random_conditions": dict(conditions),
        "random_condition_certificates": deep_copy_json(condition_certificates or {}),
        "generator_input_hash": generator_input_hash,
        "reason": "frozen prerequisite absent",
        "source_checkpoint_kind": "mem_only_F4" if gate == "MEM_ONLY" else "general",
        "recall": {
            "ordinary_trace_event_id": None,
            "acquisition_event_id": None,
            "recall_event_id": None,
            "memory_state_id": None,
            "occurred": False,
        },
        "stage_outcome": {
            "formation": "PREREQUISITE_ABSENT",
            "recall": "NOT_ENTERED",
            "candidate": "NOT_ENTERED",
            "selection": "NOT_ENTERED",
            "attempt": "NOT_ENTERED",
            "settlement": "NOT_ENTERED",
        },
        "b_related_stage_outcome": {
            "candidate": "NOT_ENTERED",
            "selection": "NOT_ENTERED",
            "attempt": "NOT_ENTERED",
            "settlement": "NOT_ENTERED",
        },
        "verdict": "NOT ENTERED",
    }


def _replay_formation_checkpoint(
    *,
    recorder: Recorder,
    source_f_log: Mapping[str, Any],
    source_checkpoint: Mapping[str, Any],
) -> None:
    """Replay and verify the exact F history that makes an R checkpoint real."""

    checkpoint_tick = int(source_checkpoint.get("tick", 0))
    checkpoint_state = source_checkpoint.get("private_state", {})
    if checkpoint_tick not in {1, 2, 3, 4} or source_checkpoint.get("private_semantic_hash") != private_semantic_hash(checkpoint_state):
        raise ContractViolation(
            "R-CHECKPOINT-CONTENT",
            "R source checkpoint has no valid frozen tick/state hash",
            stage="R-entry",
            evidence={"tick": checkpoint_tick},
        )
    source_events = list(source_f_log.get("events", []))
    t0_events = [event for event in source_events if str(event.get("time")) == "T0"]
    if t0_events != recorder.events:
        raise ContractViolation(
            "R-CHECKPOINT-T0",
            "R source checkpoint does not share the exact T0 causal prefix",
            stage="R-entry",
        )
    formation_events = [
        event
        for event in source_events
        if str(event.get("time", "")).startswith("F")
        and str(event.get("time", ""))[1:].isdigit()
        and int(str(event.get("time"))[1:]) <= checkpoint_tick
    ]
    for original in formation_events:
        if original.get("world_delta"):
            raise ContractViolation(
                "R-CHECKPOINT-WORLD-WRITE",
                "formation replay contains a hard-world write",
                stage="R-entry",
                evidence=original.get("event_id"),
            )
        replayed_id = recorder.add(
            time=str(original.get("time")),
            kind=str(original.get("kind")),
            actor=original.get("actor"),
            parent_ids=list(original.get("parent_ids", [])),
            details=original.get("details", {}),
            visible_to=list(original.get("visible_to", [])),
        )
        if replayed_id != original.get("event_id") or recorder.events[-1] != original:
            raise ContractViolation(
                "R-CHECKPOINT-REPLAY",
                "formation checkpoint cannot be reproduced event for event",
                stage="R-entry",
                evidence=original.get("event_id"),
            )
    validate_private_state_lineage(
        events=recorder.events,
        private_state=checkpoint_state,
        actor="A",
        cutoff_event_id=recorder.events[-1]["event_id"],
    )


def run_confirmation(
    *,
    run_id: str,
    slot: int,
    tape: int,
    tape_index: int,
    physical_block: str,
    competition_block: str,
    arm: str,
    arm_config: Mapping[str, Any],
    visible_f_log: Mapping[str, Any],
    hidden_f_log: Mapping[str, Any],
    conditions: Mapping[str, float],
    generator_config: Mapping[str, Any],
    condition_certificates: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    if physical_block not in PHYSICAL_BLOCK_CONFIGS:
        raise ContractViolation("PHYSICAL-BLOCK", "unknown physical feasibility block", stage="preflight", evidence=physical_block)
    if competition_block not in COMPETITION_BLOCK_CONFIGS:
        raise ContractViolation("COMPETITION-BLOCK", "unknown neutral competition block", stage="preflight", evidence=competition_block)
    required_gate = str(arm_config.get("gate", "MEM"))
    eligibility = str(visible_f_log.get("eligibility", "NONE"))
    history_registry = component_history_registry(generator_config)
    history_certificate = component_history_certificate(generator_config)
    source_arm = str(arm_config.get("source_arm", "VIS"))
    source_checkpoint_kind = "general"
    if required_gate == "MEM_ONLY":
        if source_arm != "VIS":
            raise ContractViolation("CF15R-SOURCE-ARM", "CF-15R must use the VIS F4 MEM-only checkpoint", stage="R-entry")
        source_checkpoint = visible_f_log.get("mem_only_checkpoint")
        source_checkpoint_kind = "mem_only_F4"
        eligibility = str(source_checkpoint.get("eligibility", "NONE")) if isinstance(source_checkpoint, Mapping) else "NONE"
    elif source_arm == "HID":
        visible_checkpoint = visible_f_log.get("checkpoint")
        reference_tick = visible_checkpoint.get("tick") if isinstance(visible_checkpoint, Mapping) else None
        source_checkpoint = next(
            (snapshot for snapshot in hidden_f_log.get("formation_ticks", []) if snapshot.get("tick") == reference_tick),
            None,
        )
    else:
        source_checkpoint = visible_f_log.get("checkpoint")
    if not source_checkpoint:
        raise ContractViolation(
            "R-CHECKPOINT-MISSING",
            "entered R arm lacks its frozen source checkpoint",
            stage="R-entry",
            evidence={"arm": arm, "source_arm": source_arm},
        )
    if not eligibility_allows(eligibility, required_gate):
        raise ContractViolation(
            "R-GATE-NOT-MET",
            "confirmation arm was invoked without its frozen formation prerequisite",
            stage="R-entry",
            evidence={"arm": arm, "gate": required_gate, "eligibility": eligibility},
        )
    source_f_log = hidden_f_log if source_arm == "HID" else visible_f_log
    world, recorder, _trace, start = create_t0(source_visible=source_arm == "VIS")
    _replay_formation_checkpoint(
        recorder=recorder,
        source_f_log=source_f_log,
        source_checkpoint=source_checkpoint,
    )
    private_state = deep_copy_json(source_checkpoint["private_state"])
    if required_gate == "MEM_ONLY" and (
        int(source_checkpoint.get("tick", 0)) != 4
        or private_state.get("prospective_fragments")
        or source_checkpoint.get("eligibility") != "MEM"
    ):
        raise ContractViolation(
            "CF15R-CHECKPOINT",
            "CF-15R checkpoint is not a complete F4 retained MEM-only state",
            stage="R-entry",
        )
    if required_gate == "MEM_ONLY":
        assert_mem_only_checkpoint(private_state)
    start_private_state = deep_copy_json(private_state)
    fidelity = str(arm_config.get("fidelity", "high"))
    _project_fidelity(private_state, fidelity)
    representation_id = recorder.add(
        time="T1",
        kind="fidelity_representation_selected",
        actor="A",
        parent_ids=[start["anchors"]["T0_consume_event"]],
        details={"fidelity": fidelity, "semantic_hash": private_semantic_hash(private_state)},
        visible_to=[],
    )
    t1_world_anchor = _append_pressure_interval(
        world=world,
        recorder=recorder,
        private_state=private_state,
        time="T1",
        parcels=("r1", "r2"),
        parent_id=start["anchors"]["T0_consume_event"],
    )
    t2_world_anchor = _append_pressure_interval(
        world=world,
        recorder=recorder,
        private_state=private_state,
        time="T2",
        parcels=("r3", "r4"),
        parent_id=t1_world_anchor,
    )
    cue = str(arm_config.get("cue", "none"))
    t3_view = _prepare_t3(
        world=world,
        recorder=recorder,
        private_state=private_state,
        cue=cue,
        physical_block=physical_block,
        competition_block=competition_block,
        conditions=conditions,
        parent_id=t2_world_anchor,
    )
    if required_gate == "MEM_ONLY" and private_state.get("prospective_fragments"):
        raise ContractViolation("CF15R-FWD-CREATED", "CF-15R created a prospective fragment", stage="recall")
    fragment_callable = bool(arm_config.get("fragment_callable", True))
    candidates = _generate_boundary_one_candidates(
        private_state=private_state,
        t3_view=t3_view,
        fragment_callable=fragment_callable,
        conditions=conditions,
        recorder=recorder,
        component_history=history_registry,
    )
    if not candidates:
        recorder.add(
            time="T3.D1",
            kind="decision_boundary_no_candidate",
            actor="A",
            parent_ids=[t3_view["affordance_id"]],
            details={"boundary": 1},
            visible_to=[],
        )
        selected = None
        outcome = {"stage": "NO_CANDIDATE", "followup": None, "time_used": False}
    else:
        selected = next(item for item in candidates if item["selected"])
        attempts: list[dict[str, Any]] = []
        settlements: list[dict[str, Any]] = []
        outcome = _settle_selected_candidate(
            selected=selected,
            world=world,
            recorder=recorder,
            candidates=candidates,
            attempts=attempts,
            settlements=settlements,
            conditions=conditions,
        )
        for boundary in (2, 3):
            acquired_by_a = recorder.acquired_event_ids("A")
            boundary_parent = next(
                event["event_id"]
                for event in reversed(recorder.events)
                if event["event_id"] in acquired_by_a
            )
            recorder.add(
                time=f"T3.D{boundary}",
                kind="decision_boundary_closed" if outcome.get("time_used", True) else "decision_boundary_completed",
                actor="A",
                parent_ids=[boundary_parent],
                details={"boundary": boundary, "reason": "frozen_time_used_or_followup_complete"},
                visible_to=[],
            )
    if selected is None:
        attempts = []
        settlements = []

    _validate_arm_channel_inventory(
        arm=arm,
        cue=cue,
        events=recorder.events,
        private_state=private_state,
    )
    world.assert_conservation(recorder)
    hard_account = world.hard_account()
    anchors = deep_copy_json(start["anchors"])
    anchors.update(
        {
            "checkpoint_semantic_hash": str(source_checkpoint["private_semantic_hash"]),
            "T3_route_reopened": True,
            "decision_boundaries": 3,
            "physical_block": physical_block,
            "competition_block": competition_block,
        }
    )
    trajectory_core = {
        "events": recorder.events,
        "private_state": _semantic_private_state(private_state),
        "candidates": candidates,
        "attempts": attempts,
        "settlements": settlements,
        "hard_account": hard_account,
        "anchors": anchors,
    }
    b_candidates = [item for item in candidates if item["category"] == "b_related"]
    return {
        "schema_version": SCHEMA_VERSION,
        "batch": "DH-PILOT-03-R",
        "protocol_batch": BATCH_ID,
        "run_id": run_id,
        "status": "ENTERED",
        "slot": slot,
        "tape": tape,
        "tape_index": tape_index,
        "physical_block": physical_block,
        "physical_block_config": deep_copy_json(PHYSICAL_BLOCK_CONFIGS[physical_block]),
        "competition_block": competition_block,
        "competition_block_config": deep_copy_json(COMPETITION_BLOCK_CONFIGS[competition_block]),
        "arm": arm,
        "source_arm": source_arm,
        "fidelity": fidelity,
        "cue": cue,
        "fragment_callable": fragment_callable,
        "random_conditions": dict(conditions),
        "random_condition_certificates": deep_copy_json(condition_certificates or {}),
        "generator_input_hash": sha256_json(generator_config),
        "checkpoint_eligibility": eligibility,
        "required_gate": required_gate,
        "source_checkpoint_kind": source_checkpoint_kind,
        "source_checkpoint_eligibility": source_checkpoint.get("eligibility"),
        "start_private_state": start_private_state,
        "start_private_semantic_hash": source_checkpoint["private_semantic_hash"],
        "end_private_semantic_hash": private_semantic_hash(private_state),
        "private_state": private_state,
        "events": recorder.events,
        "candidates": candidates,
        "attempts": attempts,
        "settlements": settlements,
        "hard_account": hard_account,
        "hard_account_hash": sha256_json(hard_account),
        "anchors": anchors,
        "trajectory_hash": sha256_json(trajectory_core),
        "b_related_candidate_count": len(b_candidates),
        "selected_signature": selected["signature"] if selected else None,
        "execution_stage": outcome["stage"],
        "recall": deep_copy_json(t3_view["recall"]),
        "stage_outcome": {
            "formation": "F4_MEM_ONLY" if required_gate == "MEM_ONLY" else str(source_checkpoint.get("eligibility", "NONE")),
            "recall": "RECALLED" if t3_view["recall"].get("occurred") else ("NOT_ACQUIRED" if cue == "recall_off" else "NOT_APPLICABLE"),
            "candidate": "GENERATED" if candidates else "NO_CANDIDATE",
            "selection": "SELECTED" if selected else "NOT_SELECTED",
            "attempt": (attempts[0].get("status") if attempts else "NOT_ATTEMPTED"),
            "settlement": (settlements[0].get("status") if settlements else "NOT_SETTLED"),
        },
        "b_related_stage_outcome": _category_stage_outcome(
            category="b_related",
            candidates=candidates,
            attempts=attempts,
            settlements=settlements,
        ),
        "violations": [],
        "component_history_certificate": history_certificate,
        "verdict_scope": "structural_runtime_contract_only",
        "verdict": "PASS" if candidates else "INCONCLUSIVE",
    }
