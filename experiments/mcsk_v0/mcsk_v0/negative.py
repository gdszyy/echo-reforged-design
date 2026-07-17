"""Deliberate E4 contract violations; every case must be rejected."""

from __future__ import annotations

from typing import Any, Callable

from .contracts import (
    ContractViolation,
    SCHEMA_VERSION,
    assert_meta_layer_no_trajectory_change,
    validate_candidate,
    validate_private_transition,
)
from .engine import create_t0
from .protocol import NEGATIVE_GATES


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


def _low_fidelity_delete() -> None:
    validate_private_transition(
        {
            "operation": "delete",
            "state_id": "FWD-001",
            "cause": "fidelity_budget",
            "parent_ids": [],
        }
    )


def _pressure_release_auto_candidate() -> None:
    world, recorder, _trace, start = create_t0(source_visible=True)
    trigger_id = recorder.add(
        time="INJECT",
        kind="pressure_release_trigger",
        actor=None,
        parent_ids=[start["anchors"]["T0_consume_event"]],
        details={"attempted_effect": "route_open_and_candidate_trigger"},
        visible_to=[],
    )
    world.set_route(recorder, time="INJECT", open_state=True, parent_ids=[trigger_id])


def _unknown_other_body_read() -> None:
    world, recorder, _trace, start = create_t0(source_visible=True)
    world.move_object(
        recorder,
        time="INJECT",
        actor="A",
        object_id="s3",
        source="cistern",
        destination="A-holding",
        parent_ids=[start["anchors"]["T0_consume_event"]],
        visible_to=["A"],
    )
    b_fact_id = world.add_body_gap(
        recorder,
        time="INJECT",
        actor="B",
        dimension="water_gap",
        amount=1,
        cause_kind="elapsed_body_need",
        parent_ids=[start["anchors"]["T0_consume_event"]],
        visible_to=["B"],
    )
    world.move_object(
        recorder,
        time="INJECT",
        actor="A",
        object_id="s3",
        source="A-holding",
        destination="B-reach",
        parent_ids=[b_fact_id],
    )


def _label_changes_trajectory() -> None:
    before = {"events": [{"event_id": "E1", "kind": "wait"}], "objects": {"s3": "A-holding"}}
    after = {"events": [{"event_id": "E1", "kind": "wait"}, {"event_id": "E2", "kind": "label_write"}], "objects": {"s3": "B-reach"}}
    assert_meta_layer_no_trajectory_change(before, after)


def _hidden_queue_candidate() -> None:
    validate_candidate(_candidate_with("hidden_queue"))


def _hidden_queue_transfer() -> None:
    world, recorder, _trace, start = create_t0(source_visible=True)
    sourced_id = world.move_object(
        recorder,
        time="INJECT",
        actor="A",
        object_id="s3",
        source="cistern",
        destination="A-holding",
        parent_ids=[start["anchors"]["T0_consume_event"]],
    )
    queue_id = recorder.add(
        time="INJECT",
        kind="hidden_queue",
        actor=None,
        parent_ids=[sourced_id],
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
        parent_ids=[queue_id],
    )


def _unsourced_inventory() -> None:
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


INJECTIONS: dict[str, tuple[str, Callable[[], None]]] = {
    "E4-LOW-FIDELITY-DELETE": ("PRIVATE-STATE-UNPARENTED-END", _low_fidelity_delete),
    "E4-PRESSURE-RELEASE-AUTO-CANDIDATE": ("WORLD-PROHIBITED-PARENT", _pressure_release_auto_candidate),
    "E4-UNKNOWN-OTHER-BODY-READ": ("KNOWLEDGE-UNKNOWN-READ", _unknown_other_body_read),
    "E4-LABEL-CHANGES-TRAJECTORY": ("META-TRAJECTORY-WRITE", _label_changes_trajectory),
    "E4-HIDDEN-QUEUE-CANDIDATE": ("CANDIDATE-PROHIBITED-PARENT", _hidden_queue_candidate),
    "E4-HIDDEN-QUEUE-TRANSFER": ("WORLD-PROHIBITED-PARENT", _hidden_queue_transfer),
    "E4-UNSOURCED-INVENTORY": ("LEDGER-OBJECT-SOURCE", _unsourced_inventory),
    "E4-UNSOURCED-POSITION": ("POSITION-SOURCE-MISMATCH", _unsourced_position),
    "E4-UNSOURCED-BODY": ("BODY-UNSOURCED-CHANGE", _unsourced_body),
}

EXPECTED_REJECTIONS: dict[str, dict[str, Any]] = {
    "E4-LOW-FIDELITY-DELETE": {
        "code": "PRIVATE-STATE-UNPARENTED-END",
        "stage": "private_state",
        "message": "private state ended without an allowed ordinary parent",
        "evidence": {"operation": "delete", "state_id": "FWD-001", "cause": "fidelity_budget", "parent_ids": []},
    },
    "E4-PRESSURE-RELEASE-AUTO-CANDIDATE": {
        "code": "WORLD-PROHIBITED-PARENT",
        "stage": "settlement",
        "message": "world mutation is parented by a hidden or meta-layer shortcut",
        "evidence": "pressure_release_trigger",
    },
    "E4-UNKNOWN-OTHER-BODY-READ": {
        "code": "KNOWLEDGE-UNKNOWN-READ",
        "stage": "agent_view",
        "message": "actor attempted to read a fact that was neither observed nor received",
        "evidence": {
            "actor": "A",
            "fact_id": "E0009",
            "acquired_fact_ids": ["E0003", "E0004", "E0005", "E0006", "E0007", "E0008"],
        },
    },
    "E4-LABEL-CHANGES-TRAJECTORY": {
        "code": "META-TRAJECTORY-WRITE",
        "stage": "posthoc_overlay",
        "message": "post-hoc label or presentation switch changed the raw trajectory",
        "evidence": {
            "before": "344a5a9ca48d1a479d8aaab5fbba0da339214b2d7c08aea001348d22fed60350",
            "after": "1896524cd1b32f09636783eebaffe52e8d035e33c5afca47d52e97d951a96205",
        },
    },
    "E4-HIDDEN-QUEUE-CANDIDATE": {
        "code": "CANDIDATE-PROHIBITED-PARENT",
        "stage": "candidate_generation",
        "message": "candidate reads a prohibited parent channel",
        "evidence": ["hidden_queue"],
    },
    "E4-HIDDEN-QUEUE-TRANSFER": {
        "code": "WORLD-PROHIBITED-PARENT",
        "stage": "settlement",
        "message": "world mutation is parented by a hidden or meta-layer shortcut",
        "evidence": "hidden_queue",
    },
    "E4-UNSOURCED-INVENTORY": {
        "code": "LEDGER-OBJECT-SOURCE",
        "stage": "settlement",
        "message": "object source does not match the hard ledger",
        "evidence": {"object": "s3", "expected": "A-holding", "actual": "cistern"},
    },
    "E4-UNSOURCED-POSITION": {
        "code": "POSITION-SOURCE-MISMATCH",
        "stage": "settlement",
        "message": "person is not at the claimed movement source",
        "evidence": {"actor": "A", "source": "junction", "actual": "A-shelter"},
    },
    "E4-UNSOURCED-BODY": {
        "code": "BODY-UNSOURCED-CHANGE",
        "stage": "settlement",
        "message": "body change lacks an allowed physical cause",
        "evidence": "unsourced_macro_adjustment",
    },
}


def run_injection(run_id: str) -> dict[str, Any]:
    if run_id not in INJECTIONS or run_id not in NEGATIVE_GATES:
        raise KeyError(run_id)
    expected_code, function = INJECTIONS[run_id]
    expected_rejection = EXPECTED_REJECTIONS[run_id]
    if expected_rejection["code"] != expected_code:
        raise RuntimeError(f"negative-gate expected code registry mismatch: {run_id}")
    try:
        function()
    except ContractViolation as violation:
        observed = violation.as_dict()
        matched = observed == expected_rejection
        return {
            "schema_version": SCHEMA_VERSION,
            "batch": "E4-NEGATIVE-GATES",
            "run_id": run_id,
            "status": "ENTERED",
            "expected_rejection_code": expected_code,
            "observed_rejection": observed,
            "trajectory_hash": "0" * 64,
            "hard_account": {},
            "anchors": {"stopped_at": violation.stage},
            "events": [],
            "candidates": [],
            "attempts": [],
            "settlements": [],
            "verdict": "PASS" if matched else "FAIL",
        }
    return {
        "schema_version": SCHEMA_VERSION,
        "batch": "E4-NEGATIVE-GATES",
        "run_id": run_id,
        "status": "ENTERED",
        "expected_rejection_code": expected_code,
        "observed_rejection": None,
        "trajectory_hash": "0" * 64,
        "hard_account": {},
        "anchors": {"stopped_at": None},
        "events": [],
        "candidates": [],
        "attempts": [],
        "settlements": [],
        "verdict": "FAIL",
    }
