from __future__ import annotations

import copy
import unittest

from mcsk_v0.audit import audit_single_log
from mcsk_v0.batch import project_simulation_arm
from mcsk_v0.contracts import ContractViolation, WORLD_MUTATION_EVENT_KINDS, event_provenance_class
from mcsk_v0.engine import create_t0, run_confirmation

from tests.common import GENERATOR, f_pair, r_conditions


INTERNAL_A_PRIVATE_EVENT_KINDS = (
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
)
ACTOR_OWNED_OBSERVATION_EVENT_KINDS = (
    "initial_local_object_state",
    "local_observation",
    "body_result_observation",
    "local_affordance_observation",
    "received_trace",
    "blocked_route_and_channel_observed",
)
ACTOR_OWNED_SENSORY_SOURCE_EVENT_KINDS = (
    "physical_signal_emitted",
    "physical_body_and_container_trace_exists",
)


def _event(
    event_id: str,
    kind: str,
    *,
    actor: str | None,
    parent_id: str,
    time: str,
    details: dict | None = None,
    visible_to: list[str] | None = None,
) -> dict:
    return {
        "event_id": event_id,
        "time": time,
        "kind": kind,
        "actor": actor,
        "parent_ids": [parent_id],
        "details": copy.deepcopy(details or {}),
        "world_delta": {},
        "visible_to": list(visible_to or []),
        "provenance_class": event_provenance_class(kind),
        "world_mutation_authorized": kind in WORLD_MUTATION_EVENT_KINDS,
    }


class ObservationBoundaryTests(unittest.TestCase):
    @staticmethod
    def _confirmation(arm: str, config: dict, *, conditions: dict | None = None) -> dict:
        visible, hidden = f_pair()
        return run_confirmation(
            run_id=f"BOUNDARY-{arm}",
            slot=0,
            tape=1,
            arm=arm,
            arm_config=project_simulation_arm(config),
            visible_f_log=visible,
            hidden_f_log=hidden,
            conditions=conditions or r_conditions(),
            generator_config=GENERATOR,
        )

    def test_runtime_rejects_b_only_fixture_laundering_before_interpretation_and_memory(self) -> None:
        _world, recorder, _trace, _start = create_t0(source_visible=True)
        b_only_fixture_id = recorder.events[1]["event_id"]
        before = len(recorder.events)

        with self.assertRaises(ContractViolation) as caught:
            recorder.add(
                time="X",
                kind="local_observation",
                actor="A",
                parent_ids=[b_only_fixture_id],
                details={"observed": "B-only fixture state"},
                visible_to=["A"],
            )

        self.assertEqual(caught.exception.code, "KNOWLEDGE-UNKNOWN-READ")
        self.assertEqual(len(recorder.events), before)
        self.assertFalse(
            any(event["kind"] in {"individual_interpretation", "episodic_memory_formed"} for event in recorder.events[before:])
        )

    def test_audit_rejects_complete_b_only_observation_interpretation_memory_chain(self) -> None:
        log, _hidden = f_pair()
        log = copy.deepcopy(log)
        b_only_fixture_id = log["events"][1]["event_id"]
        next_number = len(log["events"]) + 1
        observation_id = f"E{next_number:04d}"
        interpretation_id = f"E{next_number + 1:04d}"
        memory_id = f"E{next_number + 2:04d}"
        log["events"].extend(
            [
                _event(
                    observation_id,
                    "local_observation",
                    actor="A",
                    parent_id=b_only_fixture_id,
                    time="X",
                    details={"observed": "B-only fixture state"},
                    visible_to=["A"],
                ),
                _event(
                    interpretation_id,
                    "individual_interpretation",
                    actor="A",
                    parent_id=observation_id,
                    time="X",
                    details={"tentative": True},
                ),
                _event(
                    memory_id,
                    "episodic_memory_formed",
                    actor="A",
                    parent_id=interpretation_id,
                    time="X",
                    details={"state_id": "MEM-FORGED"},
                ),
            ]
        )

        result = audit_single_log(log)

        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["earliest_difference"]["code"], "KNOWLEDGE-UNKNOWN-READ")
        self.assertEqual(result["earliest_difference"]["left"]["event_id"], observation_id)

    def test_physical_sensory_sources_reject_unacquired_actor_parents(self) -> None:
        _world, recorder, _trace, _start = create_t0(source_visible=True)
        a_only_parent = next(
            event["event_id"]
            for event in recorder.events
            if event["kind"] == "body_result_observation" and event["actor"] == "A"
        )

        for kind in ("physical_signal_emitted", "physical_body_and_container_trace_exists"):
            with self.subTest(kind=kind), self.assertRaises(ContractViolation) as caught:
                recorder.add(
                    time="X",
                    kind=kind,
                    actor="B",
                    parent_ids=[a_only_parent],
                    details={},
                    visible_to=["B"],
                )
            self.assertEqual(caught.exception.code, "KNOWLEDGE-UNKNOWN-READ")

    def test_sensory_bridge_exceptions_require_exact_actor_delivery_time_and_visibility(self) -> None:
        bridge_pairs = (
            ("physical_signal_emitted", "received_trace"),
            ("physical_body_and_container_trace_exists", "local_observation"),
        )
        invalid_shapes = (
            {"actor": "D", "time": "T3", "details": {"delivered_to_A": True}, "visible_to": ["D"]},
            {"actor": "A", "time": "T4", "details": {"delivered_to_A": True}, "visible_to": ["A"]},
            {"actor": "A", "time": "T3", "details": {"delivered_to_A": False}, "visible_to": ["A"]},
            {"actor": "A", "time": "T3", "details": {"delivered_to_A": True}, "visible_to": ["A", "D"]},
        )
        for source_kind, observation_kind in bridge_pairs:
            for invalid in invalid_shapes:
                with self.subTest(source_kind=source_kind, observation_kind=observation_kind, invalid=invalid):
                    _world, recorder, _trace, _start = create_t0(source_visible=True)
                    source_id = recorder.add(
                        time="T3",
                        kind=source_kind,
                        actor="B",
                        parent_ids=[recorder.events[1]["event_id"]],
                        details={},
                        visible_to=["B"],
                    )
                    with self.assertRaises(ContractViolation) as caught:
                        recorder.add(
                            kind=observation_kind,
                            parent_ids=[source_id],
                            **invalid,
                        )
                    expected_code = (
                        "OBSERVATION-OWNERSHIP-SHAPE"
                        if invalid["visible_to"] != [invalid["actor"]]
                        else "KNOWLEDGE-UNKNOWN-READ"
                    )
                    self.assertEqual(caught.exception.code, expected_code)

    def test_audit_independently_rejects_malformed_sensory_bridges(self) -> None:
        arms = (
            ("QREQ-ON", {"family": "CF-14Q-request", "cue": "request_on", "gate": "FWD"}, "received_trace"),
            ("QCLU-ON", {"family": "CF-14Q-clue", "cue": "clue_on", "gate": "FWD"}, "local_observation"),
        )
        for arm, config, trace_kind in arms:
            with self.subTest(arm=arm):
                log = self._confirmation(arm, config)
                trace = next(
                    event
                    for event in log["events"]
                    if event["kind"] == trace_kind and event.get("details", {}).get("delivered_to_A") is True
                )
                trace["time"] = "T4"
                result = audit_single_log(log)
                self.assertEqual(result["verdict"], "FAIL")
                self.assertEqual(result["earliest_difference"]["code"], "KNOWLEDGE-UNKNOWN-READ")

    def test_request_and_clue_delivery_bridges_remain_runtime_and_audit_valid(self) -> None:
        arms = (
            ("QREQ-ON", {"family": "CF-14Q-request", "cue": "request_on", "gate": "FWD"}),
            ("QCLU-ON", {"family": "CF-14Q-clue", "cue": "clue_on", "gate": "FWD"}),
        )
        for arm, config in arms:
            with self.subTest(arm=arm):
                log = self._confirmation(arm, config)
                self.assertEqual(audit_single_log(log)["verdict"], "PASS")

    def test_runtime_rejects_visible_occlusion_before_it_can_source_private_state(self) -> None:
        pairs = (
            ("physical_signal_emitted", "signal_trace_occluded", "matched_channel_screen"),
            ("physical_body_and_container_trace_exists", "visual_trace_occluded", "matched_visual_screen"),
        )
        for source_kind, occlusion_kind, occlusion in pairs:
            with self.subTest(occlusion_kind=occlusion_kind):
                _world, recorder, _trace, _start = create_t0(source_visible=True)
                source_id = recorder.add(
                    time="T3",
                    kind=source_kind,
                    actor="B",
                    parent_ids=[recorder.events[1]["event_id"]],
                    details={},
                    visible_to=["B"],
                )
                before = len(recorder.events)
                with self.assertRaises(ContractViolation) as caught:
                    recorder.add(
                        time="T3",
                        kind=occlusion_kind,
                        actor=None,
                        parent_ids=[source_id],
                        details={"delivered_to_A": False, "occlusion": occlusion},
                        visible_to=["A"],
                    )
                self.assertEqual(caught.exception.code, "TRACE-OCCLUSION-SHAPE")
                self.assertEqual(len(recorder.events), before)

    def test_audit_rejects_visible_occlusion_interpretation_memory_chain(self) -> None:
        arms = (
            (
                "QREQ-OFF",
                {"family": "CF-14Q-request", "cue": "request_off", "gate": "FWD"},
                "signal_trace_occluded",
            ),
            (
                "QCLU-OFF",
                {"family": "CF-14Q-clue", "cue": "clue_off", "gate": "FWD"},
                "visual_trace_occluded",
            ),
        )
        for arm, config, occlusion_kind in arms:
            with self.subTest(arm=arm):
                log = self._confirmation(arm, config)
                occlusion = next(event for event in log["events"] if event["kind"] == occlusion_kind)
                occlusion["visible_to"] = ["A"]
                next_number = len(log["events"]) + 1
                interpretation_id = f"E{next_number:04d}"
                log["events"].extend(
                    [
                        _event(
                            interpretation_id,
                            "individual_interpretation",
                            actor="A",
                            parent_id=occlusion["event_id"],
                            time="T3",
                            details={"tentative": True},
                        ),
                        _event(
                            f"E{next_number + 1:04d}",
                            "episodic_memory_formed",
                            actor="A",
                            parent_id=interpretation_id,
                            time="T3",
                            details={"state_id": "MEM-OCCLUSION-FORGED"},
                        ),
                    ]
                )
                result = audit_single_log(log)
                self.assertEqual(result["verdict"], "FAIL")
                self.assertEqual(result["earliest_difference"]["code"], "TRACE-OCCLUSION-SHAPE")

    def test_q_off_and_clue_off_occlusions_remain_invisible_and_valid(self) -> None:
        arms = (
            (
                "QREQ-OFF",
                {"family": "CF-14Q-request", "cue": "request_off", "gate": "FWD"},
                "signal_trace_occluded",
            ),
            (
                "QCLU-OFF",
                {"family": "CF-14Q-clue", "cue": "clue_off", "gate": "FWD"},
                "visual_trace_occluded",
            ),
        )
        for arm, config, occlusion_kind in arms:
            with self.subTest(arm=arm):
                log = self._confirmation(arm, config)
                occlusion = next(event for event in log["events"] if event["kind"] == occlusion_kind)
                self.assertIsNone(occlusion["actor"])
                self.assertEqual(occlusion["visible_to"], [])
                self.assertIs(occlusion["details"]["delivered_to_A"], False)
                self.assertEqual(audit_single_log(log)["verdict"], "PASS")

    def test_runtime_rejects_malformed_signal_receipt_and_noise(self) -> None:
        invalid_outcomes = (
            ("signal_trace_received", "B", {"delivered": True}, ["A"], "X"),
            ("signal_trace_received", "B", {"delivered": False}, ["B"], "X"),
            ("signal_trace_received", "B", {"delivered": True}, ["B"], "Y"),
            ("signal_path_noise", None, {"delivered": False}, ["B"], "X"),
            ("signal_path_noise", None, {"delivered": True}, [], "X"),
        )
        for kind, actor, details, visible_to, time in invalid_outcomes:
            with self.subTest(kind=kind, actor=actor, details=details, visible_to=visible_to, time=time):
                _world, recorder, _trace, _start = create_t0(source_visible=True)
                a_parent = next(
                    event["event_id"]
                    for event in recorder.events
                    if event["kind"] == "body_result_observation" and event["actor"] == "A"
                )
                signal_id = recorder.add(
                    time="X",
                    kind="physical_signal_emitted",
                    actor="A",
                    parent_ids=[a_parent],
                    details={"form": ["test"]},
                    visible_to=["A"],
                )
                with self.assertRaises(ContractViolation) as caught:
                    recorder.add(
                        time=time,
                        kind=kind,
                        actor=actor,
                        parent_ids=[signal_id],
                        details=details,
                        visible_to=visible_to,
                    )
                self.assertEqual(caught.exception.code, "SIGNAL-SETTLEMENT-TRACE-SHAPE")

    def test_signal_attempt_receipt_and_noise_paths_remain_valid(self) -> None:
        config = {
            "family": "CF-14M-request",
            "cue": "request_on",
            "source_arm": "HID",
            "gate": "FWD",
        }
        cases = (
            ("SIGNAL-RECEIVED", r_conditions(signal_reply_completion=0.9), "signal_trace_received", "B", ["B"], True),
            ("SIGNAL-NOISE", r_conditions(signal_reply_completion=0.0), "signal_path_noise", None, [], False),
        )
        for arm, conditions, outcome_kind, actor, visible_to, delivered in cases:
            with self.subTest(outcome_kind=outcome_kind):
                log = self._confirmation(arm, config, conditions=conditions)
                outcome = next(event for event in log["events"] if event["kind"] == outcome_kind)
                self.assertEqual(outcome["actor"], actor)
                self.assertEqual(outcome["visible_to"], visible_to)
                self.assertIs(outcome["details"]["delivered"], delivered)
                self.assertEqual(audit_single_log(log)["verdict"], "PASS")

    def test_audit_independently_rejects_malformed_signal_receipt(self) -> None:
        config = {
            "family": "CF-14M-request",
            "cue": "request_on",
            "source_arm": "HID",
            "gate": "FWD",
        }
        log = self._confirmation("SIGNAL-MALFORMED", config, conditions=r_conditions(signal_reply_completion=0.9))
        received = next(event for event in log["events"] if event["kind"] == "signal_trace_received")
        received["visible_to"] = ["A", "B"]

        result = audit_single_log(log)

        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["earliest_difference"]["code"], "SIGNAL-SETTLEMENT-TRACE-SHAPE")

    def test_blocked_route_observation_cannot_be_actorless(self) -> None:
        _world, recorder, _trace, _start = create_t0(source_visible=True)
        a_parent = next(
            event["event_id"]
            for event in recorder.events
            if event["kind"] == "body_result_observation" and event["actor"] == "A"
        )
        with self.assertRaises(ContractViolation) as caught:
            recorder.add(
                time="T1",
                kind="blocked_route_and_channel_observed",
                actor=None,
                parent_ids=[a_parent],
                details={"route_open": False, "channel_open": False, "movable_surplus": 0},
                visible_to=["A"],
            )
        self.assertEqual(caught.exception.code, "EVENT-ACTOR-REQUIRED")

        log = self._confirmation("G-HI-ACTORLESS", {"family": "CF-14G", "fidelity": "high", "cue": "none", "gate": "MEM"})
        pressure = next(event for event in log["events"] if event["kind"] == "blocked_route_and_channel_observed")
        pressure["actor"] = None
        result = audit_single_log(log)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["earliest_difference"]["code"], "EVENT-ACTOR-REQUIRED")

    def test_actorless_visible_physical_facts_require_exact_sources(self) -> None:
        world, recorder, _trace, start = create_t0(source_visible=True)
        barrier = world.set_route(
            recorder,
            time="T3",
            open_state=True,
            parent_ids=[start["anchors"]["T0_consume_event"]],
        )
        with self.assertRaises(ContractViolation) as supply_caught:
            recorder.add(
                time="T3",
                kind="local_cistern_supply_available",
                actor=None,
                parent_ids=[barrier],
                details={"portions": ["s1", "s2", "s3"], "destination": "A-holding"},
                visible_to=["B"],
            )
        self.assertEqual(supply_caught.exception.code, "ACTORLESS-PHYSICAL-FACT-SHAPE")

        _world, recorder, _trace, _start = create_t0(source_visible=True)
        a_parent = next(
            event["event_id"]
            for event in recorder.events
            if event["kind"] == "body_result_observation" and event["actor"] == "A"
        )
        attempt = recorder.add(
            time="X",
            kind="physical_attempt_started",
            actor="A",
            parent_ids=[a_parent],
            details={"attempt_id": "QA"},
            visible_to=["A"],
        )
        with self.assertRaises(ContractViolation) as attempt_caught:
            recorder.add(
                time="Y",
                kind="attempt_blocked_by_loose_surface",
                actor=None,
                parent_ids=[attempt],
                details={"route_remains_open_after_window": True, "attempt_completed": False},
                visible_to=["A"],
            )
        self.assertEqual(attempt_caught.exception.code, "ACTORLESS-PHYSICAL-FACT-SHAPE")

    def test_audit_independently_source_shapes_actorless_visible_physical_facts(self) -> None:
        supply_log = self._confirmation(
            "P-SUPPLY-MALFORMED",
            {"family": "CF-14P", "cue": "none", "fragment_callable": True, "gate": "FWD"},
        )
        supply = next(event for event in supply_log["events"] if event["kind"] == "local_cistern_supply_available")
        supply["visible_to"] = ["A", "B"]
        supply_result = audit_single_log(supply_log)
        self.assertEqual(supply_result["verdict"], "FAIL")
        self.assertEqual(supply_result["earliest_difference"]["code"], "ACTORLESS-PHYSICAL-FACT-SHAPE")

        attempt_log = self._confirmation(
            "P-ATTEMPT-MALFORMED",
            {"family": "CF-14P", "cue": "none", "fragment_callable": True, "gate": "FWD"},
            conditions=r_conditions(route_attempt_completion=0.0),
        )
        blocked = next(event for event in attempt_log["events"] if event["kind"] == "attempt_blocked_by_loose_surface")
        blocked["details"]["attempt_completed"] = True
        attempt_result = audit_single_log(attempt_log)
        self.assertEqual(attempt_result["verdict"], "FAIL")
        self.assertEqual(attempt_result["earliest_difference"]["code"], "ACTORLESS-PHYSICAL-FACT-SHAPE")

    def test_runtime_rejects_b_interpretation_before_a_memory_and_decision_laundering(self) -> None:
        _world, recorder, _trace, _start = create_t0(source_visible=True)
        b_only_parent = recorder.events[1]["event_id"]
        before = len(recorder.events)

        with self.assertRaises(ContractViolation) as caught:
            recorder.add(
                time="X",
                kind="individual_interpretation",
                actor="B",
                parent_ids=[b_only_parent],
                details={"tentative": True, "observed": "B-only fact"},
                visible_to=["A"],
            )

        self.assertEqual(caught.exception.code, "INTERNAL-A-PRIVATE-EVENT-SHAPE")
        self.assertEqual(len(recorder.events), before)

    def test_audit_rejects_full_b_interpretation_a_memory_decision_chain(self) -> None:
        log, _hidden = f_pair()
        log = copy.deepcopy(log)
        b_only_parent = log["events"][1]["event_id"]
        next_number = len(log["events"]) + 1
        interpretation_id = f"E{next_number:04d}"
        memory_id = f"E{next_number + 1:04d}"
        log["events"].extend(
            [
                _event(
                    interpretation_id,
                    "individual_interpretation",
                    actor="B",
                    parent_id=b_only_parent,
                    time="X",
                    details={"tentative": True, "observed": "B-only fact"},
                    visible_to=["A"],
                ),
                _event(
                    memory_id,
                    "episodic_memory_formed",
                    actor="A",
                    parent_id=interpretation_id,
                    time="X",
                    details={"state_id": "MEM-CROSS-ACTOR-FORGED"},
                    visible_to=[],
                ),
                _event(
                    f"E{next_number + 2:04d}",
                    "candidate_boundary_constrained",
                    actor="A",
                    parent_id=memory_id,
                    time="X",
                    details={"attempted_candidate": "cross-actor-forged"},
                    visible_to=[],
                ),
            ]
        )

        result = audit_single_log(log)

        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["earliest_difference"]["code"], "INTERNAL-A-PRIVATE-EVENT-SHAPE")
        self.assertEqual(result["earliest_difference"]["left"]["event_id"], interpretation_id)

    def test_every_internal_kind_is_exactly_a_owned_and_invisible_at_runtime_and_audit(self) -> None:
        for kind in INTERNAL_A_PRIVATE_EVENT_KINDS:
            with self.subTest(kind=kind, boundary="runtime-owner"):
                _world, recorder, _trace, start = create_t0(source_visible=True)
                with self.assertRaises(ContractViolation) as caught:
                    recorder.add(
                        time="X",
                        kind=kind,
                        actor="B",
                        parent_ids=[recorder.events[1]["event_id"]],
                        details={},
                        visible_to=[],
                    )
                self.assertEqual(caught.exception.code, "INTERNAL-A-PRIVATE-EVENT-SHAPE")

            with self.subTest(kind=kind, boundary="runtime-visibility"):
                _world, recorder, _trace, start = create_t0(source_visible=True)
                with self.assertRaises(ContractViolation) as caught:
                    recorder.add(
                        time="X",
                        kind=kind,
                        actor="A",
                        parent_ids=[start["anchors"]["T0_consume_event"]],
                        details={},
                        visible_to=["A"],
                    )
                self.assertEqual(caught.exception.code, "INTERNAL-A-PRIVATE-EVENT-SHAPE")

            with self.subTest(kind=kind, boundary="audit"):
                log, _hidden = f_pair()
                log = copy.deepcopy(log)
                event_id = f"E{len(log['events']) + 1:04d}"
                log["events"].append(
                    _event(
                        event_id,
                        kind,
                        actor="B",
                        parent_id=log["events"][1]["event_id"],
                        time="X",
                        details={},
                        visible_to=["A"],
                    )
                )
                result = audit_single_log(log)
                self.assertEqual(result["verdict"], "FAIL")
                self.assertEqual(result["earliest_difference"]["code"], "INTERNAL-A-PRIVATE-EVENT-SHAPE")

    def test_runtime_rejects_b_observation_visible_to_a_before_private_laundering(self) -> None:
        _world, recorder, _trace, _start = create_t0(source_visible=True)
        before = len(recorder.events)
        with self.assertRaises(ContractViolation) as caught:
            recorder.add(
                time="X",
                kind="local_observation",
                actor="B",
                parent_ids=[recorder.events[1]["event_id"]],
                details={"observed": "B-only fact"},
                visible_to=["A"],
            )
        self.assertEqual(caught.exception.code, "OBSERVATION-OWNERSHIP-SHAPE")
        self.assertEqual(len(recorder.events), before)

    def test_audit_rejects_full_b_observation_a_memory_candidate_chain(self) -> None:
        log, _hidden = f_pair()
        log = copy.deepcopy(log)
        next_number = len(log["events"]) + 1
        observation_id = f"E{next_number:04d}"
        interpretation_id = f"E{next_number + 1:04d}"
        memory_id = f"E{next_number + 2:04d}"
        log["events"].extend(
            [
                _event(
                    observation_id,
                    "local_observation",
                    actor="B",
                    parent_id=log["events"][1]["event_id"],
                    time="X",
                    details={"observed": "B-only fact"},
                    visible_to=["A"],
                ),
                _event(
                    interpretation_id,
                    "individual_interpretation",
                    actor="A",
                    parent_id=observation_id,
                    time="X",
                    details={"tentative": True},
                    visible_to=[],
                ),
                _event(
                    memory_id,
                    "episodic_memory_formed",
                    actor="A",
                    parent_id=interpretation_id,
                    time="X",
                    details={"state_id": "MEM-OBSERVATION-FORGED"},
                    visible_to=[],
                ),
                _event(
                    f"E{next_number + 3:04d}",
                    "candidate_boundary_constrained",
                    actor="A",
                    parent_id=memory_id,
                    time="X",
                    details={"attempted_candidate": "observation-forged"},
                    visible_to=[],
                ),
            ]
        )
        result = audit_single_log(log)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["earliest_difference"]["code"], "OBSERVATION-OWNERSHIP-SHAPE")
        self.assertEqual(result["earliest_difference"]["left"]["event_id"], observation_id)

    def test_every_actor_owned_observation_is_visible_to_exactly_its_actor(self) -> None:
        invalid_visibility = (["A"], [])
        for kind in ACTOR_OWNED_OBSERVATION_EVENT_KINDS:
            for visible_to in invalid_visibility:
                with self.subTest(kind=kind, boundary="runtime", visible_to=visible_to):
                    _world, recorder, _trace, _start = create_t0(source_visible=True)
                    with self.assertRaises(ContractViolation) as caught:
                        recorder.add(
                            time="X",
                            kind=kind,
                            actor="B",
                            parent_ids=[recorder.events[1]["event_id"]],
                            details={},
                            visible_to=visible_to,
                        )
                    self.assertEqual(caught.exception.code, "OBSERVATION-OWNERSHIP-SHAPE")

            with self.subTest(kind=kind, boundary="audit"):
                log, _hidden = f_pair()
                log = copy.deepcopy(log)
                event_id = f"E{len(log['events']) + 1:04d}"
                log["events"].append(
                    _event(
                        event_id,
                        kind,
                        actor="B",
                        parent_id=log["events"][1]["event_id"],
                        time="X",
                        details={},
                        visible_to=["A"],
                    )
                )
                result = audit_single_log(log)
                self.assertEqual(result["verdict"], "FAIL")
                self.assertEqual(result["earliest_difference"]["code"], "OBSERVATION-OWNERSHIP-SHAPE")

    def test_b_release_observation_remains_b_owned_and_valid(self) -> None:
        log = self._confirmation(
            "QREQ-B-OBSERVATION",
            {"family": "CF-14Q-request", "cue": "request_on", "gate": "FWD"},
        )
        b_observation = next(
            event
            for event in log["events"]
            if event["kind"] == "local_observation" and event.get("actor") == "B"
        )
        self.assertEqual(b_observation["visible_to"], ["B"])
        self.assertEqual(audit_single_log(log)["verdict"], "PASS")

    def test_sensory_source_visible_to_other_cannot_feed_a_private_chain(self) -> None:
        for source_kind in ACTOR_OWNED_SENSORY_SOURCE_EVENT_KINDS:
            with self.subTest(source_kind=source_kind, boundary="runtime"):
                _world, recorder, _trace, _start = create_t0(source_visible=True)
                with self.assertRaises(ContractViolation) as caught:
                    recorder.add(
                        time="X",
                        kind=source_kind,
                        actor="B",
                        parent_ids=[recorder.events[1]["event_id"]],
                        details={},
                        visible_to=["A"],
                    )
                self.assertEqual(caught.exception.code, "SENSORY-SOURCE-OWNERSHIP-SHAPE")

            with self.subTest(source_kind=source_kind, boundary="audit-full-chain"):
                log, _hidden = f_pair()
                log = copy.deepcopy(log)
                next_number = len(log["events"]) + 1
                source_id = f"E{next_number:04d}"
                interpretation_id = f"E{next_number + 1:04d}"
                memory_id = f"E{next_number + 2:04d}"
                log["events"].extend(
                    [
                        _event(
                            source_id,
                            source_kind,
                            actor="B",
                            parent_id=log["events"][1]["event_id"],
                            time="X",
                            details={},
                            visible_to=["A"],
                        ),
                        _event(
                            interpretation_id,
                            "individual_interpretation",
                            actor="A",
                            parent_id=source_id,
                            time="X",
                            details={"tentative": True},
                            visible_to=[],
                        ),
                        _event(
                            memory_id,
                            "episodic_memory_formed",
                            actor="A",
                            parent_id=interpretation_id,
                            time="X",
                            details={"state_id": "MEM-SOURCE-FORGED"},
                            visible_to=[],
                        ),
                        _event(
                            f"E{next_number + 3:04d}",
                            "candidate_boundary_constrained",
                            actor="A",
                            parent_id=memory_id,
                            time="X",
                            details={"attempted_candidate": "source-forged"},
                            visible_to=[],
                        ),
                    ]
                )
                result = audit_single_log(log)
                self.assertEqual(result["verdict"], "FAIL")
                self.assertEqual(result["earliest_difference"]["code"], "SENSORY-SOURCE-OWNERSHIP-SHAPE")


if __name__ == "__main__":
    unittest.main()
