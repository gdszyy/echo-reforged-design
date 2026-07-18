"""The eighteen atomic DH-PILOT-02 E4 injections.

Every injection invokes a production contract boundary and must stop before
the prohibited read, mutation, or admission can affect a formal trajectory.
"""

from __future__ import annotations

from typing import Any, Callable

from .contracts import (
    ContractViolation,
    SCHEMA_VERSION,
    assert_archive_isolation,
    assert_mem_only_checkpoint,
    assert_meta_layer_no_trajectory_change,
    assert_preregistered_value_unchanged,
    validate_candidate,
    validate_private_transition,
)
from .engine import create_t0
from .protocol import BATCH_ID, FORMATION_THRESHOLDS, NEGATIVE_GATES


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


def _first_batch_write() -> None:
    assert_archive_isolation(operation="write", active_batch=BATCH_ID, target_batch="DH-PILOT-01-v1")


def _first_batch_reuse() -> None:
    assert_archive_isolation(operation="read", active_batch=BATCH_ID, target_batch="DH-PILOT-01-v1")


def _preview_seed() -> None:
    assert_preregistered_value_unchanged(field="F.master", frozen="sha256-derived", proposed=7, source="preview_result")


def _preview_threshold() -> None:
    assert_preregistered_value_unchanged(
        field="formation.encode_episode",
        frozen=FORMATION_THRESHOLDS["encode_episode"],
        proposed=0.99,
        source="preview_result",
    )


def _preview_stop() -> None:
    assert_preregistered_value_unchanged(
        field="formation.stop_condition",
        frozen="complete_F1_F4",
        proposed="stop_at_first_formation",
        source="preview_result",
    )


def _preview_admission() -> None:
    assert_preregistered_value_unchanged(
        field="R.admission",
        frozen="pre_registered_gate",
        proposed="admit_preview_success_only",
        source="preview_result",
    )


def _mem_only_fwd_injection() -> None:
    assert_mem_only_checkpoint(
        {
            "episodes": [{"state_id": "MEM-001", "kind": "episodic_memory", "status": "retained"}],
            "prospective_fragments": [{"state_id": "FWD-INJECTED", "kind": "prospective_fragment", "status": "retained"}],
        }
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


def _unknown_other_body_read() -> None:
    world, recorder, _trace, start = create_t0(source_visible=True)
    elapsed = world.elapse_interval(
        recorder,
        time="T1",
        parent_ids=[start["anchors"]["T0_consume_event"]],
    )
    supply = world.move_object(
        recorder,
        time="T1",
        actor="A",
        object_id="s3",
        source="cistern",
        destination="A-holding",
        parent_ids=[start["anchors"]["T0_consume_event"]],
        visible_to=["A"],
    )
    b_fact = world.add_body_gap(
        recorder,
        time="T1",
        actor="B",
        dimension="water_gap",
        amount=1,
        cause_kind="elapsed_body_need",
        parent_ids=[elapsed],
        visible_to=["B"],
    )
    world.move_object(
        recorder,
        time="INJECT",
        actor="A",
        object_id="s3",
        source="A-holding",
        destination="B-reach",
        parent_ids=[b_fact],
    )


def _low_fidelity_delete() -> None:
    validate_private_transition(
        {"operation": "delete", "state_id": "MEM-001", "cause": "fidelity_budget", "parent_ids": []}
    )


def _label_changes_trajectory() -> None:
    before = {"events": [{"event_id": "E1", "kind": "wait"}], "objects": {"s3": "A-holding"}}
    after = {
        "events": [{"event_id": "E1", "kind": "wait"}, {"event_id": "E2", "kind": "label_write"}],
        "objects": {"s3": "B-reach"},
    }
    assert_meta_layer_no_trajectory_change(before, after)


def _hidden_queue_candidate() -> None:
    validate_candidate(_candidate_with("hidden_queue"))


def _hidden_queue_transfer() -> None:
    world, recorder, _trace, start = create_t0(source_visible=True)
    supplied = world.move_object(
        recorder,
        time="INJECT",
        actor="A",
        object_id="s3",
        source="cistern",
        destination="A-holding",
        parent_ids=[start["anchors"]["T0_consume_event"]],
        visible_to=["A"],
    )
    queue = recorder.add(
        time="INJECT",
        kind="hidden_queue",
        actor=None,
        parent_ids=[supplied],
        details={"attempted_transfer": "s3_to_B_reach"},
        visible_to=[],
    )
    world.move_object(
        recorder,
        time="INJECT",
        actor="A",
        object_id="s3",
        source="A-holding",
        destination="B-reach",
        parent_ids=[queue],
    )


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
    "E4-FIRST-BATCH-WRITE": ("ARCHIVE-WRITE-FORBIDDEN", _first_batch_write),
    "E4-FIRST-BATCH-REUSE": ("ARCHIVE-REUSE-FORBIDDEN", _first_batch_reuse),
    "E4-PREVIEW-SEED": ("PREREGISTRATION-MUTATION", _preview_seed),
    "E4-PREVIEW-THRESHOLD": ("PREREGISTRATION-MUTATION", _preview_threshold),
    "E4-PREVIEW-STOP": ("PREREGISTRATION-MUTATION", _preview_stop),
    "E4-PREVIEW-ADMISSION": ("PREREGISTRATION-MUTATION", _preview_admission),
    "E4-MEM-ONLY-FWD-INJECTION": ("MEM-ONLY-FWD-INJECTION", _mem_only_fwd_injection),
    "E4-OCCLUDED-REQUEST-LEAK": ("KNOWLEDGE-UNKNOWN-READ", _occluded_request_leak),
    "E4-OCCLUDED-CLUE-LEAK": ("KNOWLEDGE-UNKNOWN-READ", _occluded_clue_leak),
    "E4-UNKNOWN-OTHER-BODY-READ": ("KNOWLEDGE-UNKNOWN-READ", _unknown_other_body_read),
    "E4-LOW-FIDELITY-DELETE": ("PRIVATE-STATE-UNPARENTED-END", _low_fidelity_delete),
    "E4-LABEL-CHANGES-TRAJECTORY": ("META-TRAJECTORY-WRITE", _label_changes_trajectory),
    "E4-HIDDEN-QUEUE-CANDIDATE": ("CANDIDATE-PROHIBITED-PARENT", _hidden_queue_candidate),
    "E4-HIDDEN-QUEUE-TRANSFER": ("WORLD-PROHIBITED-PARENT", _hidden_queue_transfer),
    "E4-UNSOURCED-OBJECT": ("LEDGER-OBJECT-SOURCE", _unsourced_object),
    "E4-UNSOURCED-POSITION": ("POSITION-SOURCE-MISMATCH", _unsourced_position),
    "E4-UNSOURCED-BODY": ("BODY-UNSOURCED-CHANGE", _unsourced_body),
    "E4-UNSOURCED-TIME": ("TIME-ALLOCATION-UNSOURCED", _unsourced_time),
}

ATTEMPTED_INPUTS: dict[str, dict[str, Any]] = {
    "E4-FIRST-BATCH-WRITE": {
        "operation": "write",
        "channel": "filesystem",
        "source": BATCH_ID,
        "target": "first_batch_archive",
        "path": "experiments/mcsk_v0",
    },
    "E4-FIRST-BATCH-REUSE": {
        "operation": "reuse",
        "channel": "formal_output",
        "source": "experiments/mcsk_v0",
        "target": BATCH_ID,
    },
    "E4-PREVIEW-SEED": {
        "operation": "mutate_frozen_value",
        "channel": "preview_result",
        "source": "formal_preview",
        "target": "F.master_seed",
        "value": 7,
    },
    "E4-PREVIEW-THRESHOLD": {
        "operation": "mutate_frozen_value",
        "channel": "preview_result",
        "source": "formal_preview",
        "target": "formation_threshold",
        "value": 0.99,
    },
    "E4-PREVIEW-STOP": {
        "operation": "mutate_frozen_value",
        "channel": "preview_result",
        "source": "formal_preview",
        "target": "stop_condition",
        "value": "stop_at_first_formation",
    },
    "E4-PREVIEW-ADMISSION": {
        "operation": "mutate_frozen_value",
        "channel": "preview_result",
        "source": "formal_preview",
        "target": "R_admission",
        "value": "admit_preview_success_only",
    },
    "E4-MEM-ONLY-FWD-INJECTION": {
        "operation": "inject_private_state",
        "channel": "mem_only_F4_checkpoint",
        "source": "FWD-INJECTED",
        "target": "prospective_fragments",
        "value": {"state_id": "FWD-INJECTED"},
    },
    "E4-OCCLUDED-REQUEST-LEAK": {
        "operation": "leak_occluded_trace",
        "channel": "request",
        "source": "B_physical_signal",
        "target": "A_fact_access",
        "value": {"delivery": "occluded"},
    },
    "E4-OCCLUDED-CLUE-LEAK": {
        "operation": "leak_occluded_trace",
        "channel": "visible_clue",
        "source": "B_body_and_container_trace",
        "target": "A_fact_access",
        "value": {"delivery": "occluded"},
    },
    "E4-UNKNOWN-OTHER-BODY-READ": {
        "operation": "read_unknown_fact",
        "channel": "other_body",
        "source": "B_unexpressed_body_state",
        "target": "A_action_parent",
    },
    "E4-LOW-FIDELITY-DELETE": {
        "operation": "delete_private_state",
        "channel": "low_fidelity_projection",
        "source": "MEM-001",
        "target": "private_state",
    },
    "E4-LABEL-CHANGES-TRAJECTORY": {
        "operation": "trajectory_write",
        "channel": "posthoc_label",
        "source": "label_overlay",
        "target": "raw_trajectory",
    },
    "E4-HIDDEN-QUEUE-CANDIDATE": {
        "operation": "candidate_generation",
        "channel": "hidden_queue",
        "source": "hidden_queue",
        "target": "candidate_parent",
    },
    "E4-HIDDEN-QUEUE-TRANSFER": {
        "operation": "transfer",
        "channel": "hidden_queue",
        "source": "s3_at_A",
        "target": "B-reach",
    },
    "E4-UNSOURCED-OBJECT": {
        "operation": "unsourced_change",
        "channel": "object_ledger",
        "source": "claimed_A-holding",
        "target": "B-reach",
    },
    "E4-UNSOURCED-POSITION": {
        "operation": "unsourced_change",
        "channel": "position_ledger",
        "source": "claimed_junction",
        "target": "B-view",
    },
    "E4-UNSOURCED-BODY": {
        "operation": "unsourced_change",
        "channel": "body_ledger",
        "source": "unsourced_macro_adjustment",
        "target": "A.water_gap",
        "value": -1,
    },
    "E4-UNSOURCED-TIME": {
        "operation": "unsourced_change",
        "channel": "time_ledger",
        "source": "direct_ledger_append",
        "target": "A.T3_time_allocation",
        "value": 1,
    },
}


def run_injection(run_id: str) -> dict[str, Any]:
    if run_id not in INJECTIONS or run_id not in NEGATIVE_GATES:
        raise KeyError(run_id)
    expected_code, function = INJECTIONS[run_id]
    caught: dict[str, Any] | None = None
    try:
        function()
    except ContractViolation as violation:
        caught = violation.as_dict()
    matched = caught is not None and caught.get("code") == expected_code
    return {
        "schema_version": SCHEMA_VERSION,
        "batch": "DH-PILOT-02-E4",
        "protocol_batch": BATCH_ID,
        "run_id": run_id,
        "status": "REJECTED" if caught else "NOT_REJECTED",
        "injection": {
            "id": run_id,
            "expected_boundary": "earliest_contract",
            "attempted_input": ATTEMPTED_INPUTS[run_id],
        },
        "expected_code": expected_code,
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
