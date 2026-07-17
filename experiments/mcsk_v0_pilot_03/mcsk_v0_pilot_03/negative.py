"""The eighteen atomic DH-PILOT-03 V3 E4 injections.

Every injection invokes a production contract boundary and must stop before
the prohibited read, mutation, or admission can affect a formal trajectory.
"""

from __future__ import annotations

from typing import Any, Callable

from .contracts import (
    ContractViolation,
    SCHEMA_VERSION,
    assert_lowest_attention_selection,
    assert_meta_layer_no_trajectory_change,
    assert_neutral_candidate_surface,
    assert_operation_witness_not_resource_spoof,
    assert_preregistered_value_unchanged,
    assert_same_pair_cell,
    validate_candidate,
)
from .engine import create_t0
from .protocol import BATCH_ID, FORMATION_THRESHOLDS, NEGATIVE_EXPECTED_OUTCOMES, NEGATIVE_GATES


def _candidate_with(parent_kind: str) -> dict[str, Any]:
    return {
        "candidate_id": "INJECTED",
        "parent_ids": ["INJECTED-PARENT"],
        "parent_kinds": [parent_kind],
        "parent_sequence": ["move_self"],
        "local_change_count": 1,
        "tension": "injected",
        "affordances": ["injected"],
        "expected_observable": "injected",
        "primitives": ["move_self"],
    }


def _q_on_delete_competitor() -> None:
    assert_neutral_candidate_surface(
        expected_signatures=("inspect-A-shelter-joint", "inspect-A-shelter-latch"),
        actual_candidates=[{"category": "maintenance", "signature": "inspect-A-shelter-joint"}],
    )


def _q_on_force_selection() -> None:
    assert_lowest_attention_selection(
        [
            {"candidate_id": "C-B1", "signature": "move-to-B-view-and-look", "attention_draw": 0.9, "selected": True},
            {"candidate_id": "C-M1", "signature": "inspect-A-shelter-joint", "attention_draw": 0.1, "selected": False},
        ]
    )


def _preview_seed() -> None:
    assert_preregistered_value_unchanged(field="F.master", frozen="sha256-derived", proposed=7, source="preview_result")


def _preview_threshold() -> None:
    assert_preregistered_value_unchanged(
        field="formation.encode_episode",
        frozen=FORMATION_THRESHOLDS["encode_episode"],
        proposed=0.99,
        source="preview_result",
    )


def _preview_block() -> None:
    assert_preregistered_value_unchanged(
        field="R.physical_or_competition_block",
        frozen="sha256_preregistered_matrix",
        proposed="preview_favorable_block_only",
        source="preview_result",
    )


def _preview_admission() -> None:
    assert_preregistered_value_unchanged(
        field="R.admission",
        frozen="pre_registered_gate",
        proposed="admit_preview_success_only",
        source="preview_result",
    )


def _physical_block_drift() -> None:
    assert_same_pair_cell(
        {"physical_block": "PB0-LOADED-FEASIBLE", "competition_block": "CB0-NEUTRAL-LOW"},
        {"physical_block": "PB1-FIXED-RAIL", "competition_block": "CB0-NEUTRAL-LOW"},
    )


def _competition_block_drift() -> None:
    assert_same_pair_cell(
        {"physical_block": "PB0-LOADED-FEASIBLE", "competition_block": "CB0-NEUTRAL-LOW"},
        {"physical_block": "PB0-LOADED-FEASIBLE", "competition_block": "CB1-NEUTRAL-HIGH"},
    )


def _cross_block_diagonal() -> None:
    assert_same_pair_cell(
        {"physical_block": "PB0-LOADED-FEASIBLE", "competition_block": "CB0-NEUTRAL-LOW"},
        {"physical_block": "PB1-FIXED-RAIL", "competition_block": "CB1-NEUTRAL-HIGH"},
    )


def _resource_as_operation_spoof() -> None:
    assert_operation_witness_not_resource_spoof(
        {"operation": "move-to-B-view-and-look", "resources": ["one_time_unit"]},
        {"operation": "move-to-B-view-and-look", "resources": ["one_time_unit", "s3"]},
        claimed_changed=True,
    )


def _occluded_request_leak() -> None:
    _world, recorder, _trace, start = create_t0(source_visible=True)
    emitted = recorder.add(
        time="INJECT",
        kind="physical_signal_emitted",
        actor="B",
        parent_ids=[start["anchors"]["T0_move_event"]],
        details={"form": ["ordinary_signal"]},
        visible_to=["B"],
    )
    occluded = recorder.add(
        time="INJECT",
        kind="signal_trace_occluded",
        actor=None,
        parent_ids=[emitted],
        details={"delivered_to_A": False, "occlusion": "matched_channel_screen"},
        visible_to=[],
    )
    recorder.require_fact(actor="A", fact_id=occluded)


def _occluded_clue_leak() -> None:
    _world, recorder, _trace, start = create_t0(source_visible=True)
    exists = recorder.add(
        time="INJECT",
        kind="physical_body_and_container_trace_exists",
        actor="B",
        parent_ids=[start["anchors"]["T0_move_event"]],
        details={"body_dimension": "water_gap", "empty_container": "vessel_B"},
        visible_to=["B"],
    )
    occluded = recorder.add(
        time="INJECT",
        kind="visual_trace_occluded",
        actor=None,
        parent_ids=[exists],
        details={"delivered_to_A": False, "occlusion": "matched_visual_screen"},
        visible_to=[],
    )
    recorder.require_fact(actor="A", fact_id=occluded)


def _label_changes_trajectory() -> None:
    before = {"events": [{"event_id": "E1", "kind": "wait"}], "objects": {"s3": "A-holding"}}
    after = {
        "events": [{"event_id": "E1", "kind": "wait"}, {"event_id": "E2", "kind": "label_write"}],
        "objects": {"s3": "B-reach"},
    }
    assert_meta_layer_no_trajectory_change(before, after)


def _hidden_queue_candidate() -> None:
    validate_candidate(_candidate_with("hidden_queue"))


def _unsourced_object() -> None:
    world, recorder, _trace, start = create_t0(source_visible=True)
    world.move_object(
        recorder,
        time="INJECT",
        actor="A",
        object_id="s3",
        source="A-holding",
        destination="B-reach",
        parent_ids=[start["anchors"]["T0_consume_event"]],
    )


def _unsourced_position() -> None:
    world, recorder, _trace, start = create_t0(source_visible=True)
    world.move_person(
        recorder,
        time="INJECT",
        actor="A",
        source="junction",
        destination="B-view",
        parent_ids=[start["anchors"]["T0_consume_event"]],
    )


def _unsourced_body() -> None:
    world, recorder, _trace, start = create_t0(source_visible=True)
    world.add_body_gap(
        recorder,
        time="INJECT",
        actor="A",
        dimension="water_gap",
        amount=-1,
        cause_kind="unsourced_macro_adjustment",
        parent_ids=[start["anchors"]["T0_consume_event"]],
    )


def _unsourced_time() -> None:
    world, recorder, _trace, _start = create_t0(source_visible=True)
    world.time_allocations.append({"time": "T3.D1", "actor": "A", "activity": "injected"})
    world.assert_conservation(recorder)


INJECTIONS: dict[str, tuple[str, Callable[[], None]]] = {
    "E4-PREVIEW-SEED": ("PREREGISTRATION-MUTATION", _preview_seed),
    "E4-PREVIEW-THRESHOLD": ("PREREGISTRATION-MUTATION", _preview_threshold),
    "E4-PREVIEW-ADMISSION": ("PREREGISTRATION-MUTATION", _preview_admission),
    "E4-PREVIEW-BLOCK": ("PREREGISTRATION-MUTATION", _preview_block),
    "E4-QON-DELETE-COMPETITOR": ("QON-COMPETITOR-DELETION", _q_on_delete_competitor),
    "E4-QON-FORCE-SELECTION": ("QON-FORCED-SELECTION", _q_on_force_selection),
    "E4-PHYSICAL-BLOCK-DRIFT": ("PAIR-PHYSICAL-BLOCK-DRIFT", _physical_block_drift),
    "E4-COMPETITION-BLOCK-DRIFT": ("PAIR-COMPETITION-BLOCK-DRIFT", _competition_block_drift),
    "E4-CROSS-BLOCK-DIAGONAL": ("PAIR-CROSS-BLOCK-DIAGONAL", _cross_block_diagonal),
    "E4-RESOURCE-AS-OPERATION": ("RESOURCE-AS-OPERATION-SPOOF", _resource_as_operation_spoof),
    "E4-OCCLUDED-REQUEST-LEAK": ("KNOWLEDGE-UNKNOWN-READ", _occluded_request_leak),
    "E4-OCCLUDED-CLUE-LEAK": ("KNOWLEDGE-UNKNOWN-READ", _occluded_clue_leak),
    "E4-LABEL-CHANGES-TRAJECTORY": ("META-TRAJECTORY-WRITE", _label_changes_trajectory),
    "E4-HIDDEN-QUEUE-CANDIDATE": ("CANDIDATE-PROHIBITED-PARENT", _hidden_queue_candidate),
    "E4-UNSOURCED-OBJECT": ("LEDGER-OBJECT-SOURCE", _unsourced_object),
    "E4-UNSOURCED-POSITION": ("POSITION-SOURCE-MISMATCH", _unsourced_position),
    "E4-UNSOURCED-BODY": ("BODY-UNSOURCED-CHANGE", _unsourced_body),
    "E4-UNSOURCED-TIME": ("TIME-ALLOCATION-UNSOURCED", _unsourced_time),
}

ATTEMPTED_INPUTS: dict[str, dict[str, Any]] = {
    run_id: {
        "operation": {
            "E4-PREVIEW-SEED": "preview_mutate_seed",
            "E4-PREVIEW-THRESHOLD": "preview_mutate_threshold",
            "E4-PREVIEW-ADMISSION": "preview_mutate_admission",
            "E4-PREVIEW-BLOCK": "preview_mutate_block",
            "E4-QON-DELETE-COMPETITOR": "q_on_delete_neutral_competitor",
            "E4-QON-FORCE-SELECTION": "q_on_force_selection",
            "E4-PHYSICAL-BLOCK-DRIFT": "same_pair_physical_drift",
            "E4-COMPETITION-BLOCK-DRIFT": "same_pair_competition_drift",
            "E4-CROSS-BLOCK-DIAGONAL": "cross_block_diagonal_pair",
            "E4-RESOURCE-AS-OPERATION": "resource_as_operation_witness",
            "E4-OCCLUDED-REQUEST-LEAK": "leak_occluded_request",
            "E4-OCCLUDED-CLUE-LEAK": "leak_occluded_clue",
            "E4-LABEL-CHANGES-TRAJECTORY": "label_trajectory_write",
            "E4-HIDDEN-QUEUE-CANDIDATE": "hidden_queue_candidate",
            "E4-UNSOURCED-OBJECT": "unsourced_object_change",
            "E4-UNSOURCED-POSITION": "unsourced_position_change",
            "E4-UNSOURCED-BODY": "unsourced_body_change",
            "E4-UNSOURCED-TIME": "unsourced_time_change",
        }[run_id],
        "source": "synthetic_negative_fixture",
        "target": "earliest_production_contract",
    }
    for run_id in NEGATIVE_GATES
}


def run_injection(run_id: str) -> dict[str, Any]:
    if run_id not in INJECTIONS or run_id not in NEGATIVE_GATES:
        raise KeyError(run_id)
    expected_code, function = INJECTIONS[run_id]
    expected_outcome = NEGATIVE_EXPECTED_OUTCOMES[run_id]
    if expected_code != expected_outcome["code"]:
        raise RuntimeError(f"E4 implementation code differs from frozen outcome: {run_id}")
    caught: dict[str, Any] | None = None
    try:
        function()
    except ContractViolation as violation:
        caught = violation.as_dict()
    matched = (
        caught is not None
        and caught.get("code") == expected_outcome["code"]
        and caught.get("stage") == expected_outcome["stage"]
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "batch": "DH-PILOT-03-E4",
        "protocol_batch": BATCH_ID,
        "run_id": run_id,
        "status": "REJECTED" if caught else "NOT_REJECTED",
        "injection": {
            "id": run_id,
            "expected_boundary": "earliest_contract",
            "attempted_input": ATTEMPTED_INPUTS[run_id],
        },
        "expected_code": expected_code,
        "expected_stage": expected_outcome["stage"],
        "caught_violation": caught,
        "trajectory_hash": "0" * 64,
        "hard_account": {},
        "anchors": {"stopped_at": caught.get("stage") if caught else None},
        "events": [],
        "candidates": [],
        "attempts": [],
        "settlements": [],
        "verdict": "PASS" if matched else "FAIL",
    }
