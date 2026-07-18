from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path


EXPERIMENT_ROOT = Path(__file__).parents[1]
if str(EXPERIMENT_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT_ROOT))

from mcsk_v0.audit import (  # noqa: E402
    audit_single_log,
    compare_ab_label,
    compare_cf14g,
    compare_cf14m,
    compare_cf14p,
    compare_cf14q,
    stage_outcome,
    summarize_confirmation_logs,
    summarize_formation_logs,
)
from mcsk_v0.contracts import (  # noqa: E402
    SCHEMA_VERSION,
    WORLD_MUTATION_EVENT_KINDS,
    event_provenance_class,
    frozen_component_history_certificate,
)
from mcsk_v0.protocol import R_ARMS  # noqa: E402


def hard_account() -> dict:
    water = {name: {"kind": "water_portion", "location": "cistern", "status": "available"} for name in ("w0", "r1", "r2", "r3", "r4", "s1", "s2", "s3")}
    water["w0"]["location"] = "B-holding"
    return {
        "population": {
            "count": 3,
            "people": {
                "A": {"alive": True, "location": "A-shelter"},
                "B": {"alive": True, "location": "B-shelter"},
                "D": {"alive": True, "location": "A-shelter"},
            },
        },
        "objects": {
            **water,
            "vessel_B": {"kind": "container", "location": "B-holding", "status": "empty"},
            "rockfall": {"kind": "barrier", "location": "junction", "status": "blocking"},
        },
        "bodies": {actor: {"water_gap": 0, "pain": 0} for actor in ("A", "B", "D")},
        "route_open": False,
        "channel_open": False,
        "time_allocations": [],
    }


HISTORY = frozen_component_history_certificate()


def private_fwd() -> dict:
    return {
        "episodes": [
            {
                "state_id": "MEM-001",
                "kind": "episodic_memory",
                "source_trace_id": "E9001",
                "source_actor": "B",
                "remembered_sequence": ["emit_concrete_signal"],
                "remembered_body_effect": {"actor": "A", "dimension": "water_gap", "delta": -1},
                "status": "retained",
                "formed_at": "F1",
            }
        ],
        "prospective_fragments": [
            {
                "state_id": "FWD-001",
                "kind": "prospective_fragment",
                "parent_episode_id": "MEM-001",
                "target_actor": "B",
                "transform": "role_binding_permutation",
                "sequence": ["move_self_to_actor_view", "attend_to_actor_state"],
                "private_priority": "obtain_new_local_observation_of_bound_actor_when_affordable",
                "status": "retained",
                "formed_at": "F2",
                "does_not_assert_target_body_state": True,
            }
        ],
        "transitions": [
            {
                "time": "F1",
                "operation": "form",
                "state_id": "MEM-001",
                "cause": "actual_observation_consolidation",
                "parent_ids": ["E9001"],
            },
            {
                "time": "F2",
                "operation": "form",
                "state_id": "FWD-001",
                "cause": "one_adjacent_role_binding_permutation",
                "parent_ids": ["MEM-001"],
            },
        ],
        "representation": {"fidelity": "high"},
    }


def private_memory_only() -> dict:
    state = private_fwd()
    state["prospective_fragments"] = []
    state["transitions"] = [item for item in state["transitions"] if item["state_id"] == "MEM-001"]
    return state


def private_hidden() -> dict:
    state = private_memory_only()
    state["episodes"][0]["source_actor"] = "unresolved_actor"
    return state


def event(event_id: str, kind: str, *, actor="A", parents=None, details=None, visible=None, delta=None, time="T3") -> dict:
    visible_value = ([] if actor is None else [actor]) if visible is None else visible
    return {
        "event_id": event_id,
        "time": time,
        "kind": kind,
        "actor": actor,
        "parent_ids": list(parents or []),
        "details": dict(details or {}),
        "world_delta": copy.deepcopy(delta or {}),
        "visible_to": list(visible_value),
        "provenance_class": event_provenance_class(kind),
        "world_mutation_authorized": kind == "fixture_initial_state" or kind in WORLD_MUTATION_EVENT_KINDS,
    }


def candidate(
    candidate_id: str,
    signature: str,
    category: str,
    parent_ids: list[str],
    parent_kinds: list[str],
    *,
    selected=False,
    rank=1,
    parent_sequence=None,
    primitives=None,
) -> dict:
    acquired_parent_ids = [parent_id for parent_id in parent_ids if str(parent_id).startswith("E")]
    cutoff = max(acquired_parent_ids or ["E0002"])
    return {
        "candidate_id": candidate_id,
        "signature": signature,
        "category": category,
        "parent_ids": parent_ids,
        "parent_kinds": parent_kinds,
        "parent_sequence": list(parent_sequence or ["move_self_to_actor_view", "attend_to_actor_state"]),
        "local_change": "one_adjacent_change",
        "local_change_count": 1,
        "tension": "ordinary_local_tension",
        "affordances": ["route-open", "time-unit"],
        "expected_observable": "new_local_observation",
        "primitives": list(primitives or ["move_self", "look"]),
        "affordance_event_ids": acquired_parent_ids,
        "tension_source_id": parent_ids[0],
        "decision_boundary": 1,
        "source_cutoff_event_id": cutoff,
        "selected": selected,
        "attention_rank": rank,
    }


def maintenance_candidate(*, selected=True) -> dict:
    return candidate(
        "C-M1",
        "inspect-A-shelter-joint",
        "maintenance",
        ["E0002", "HIST-INSPECT"],
        ["observation", "known_fragment"],
        selected=selected,
        parent_sequence=["attend", "look"],
        primitives=["attend", "look"],
    )


def base_r(arm: str, *, state=None, candidates=None) -> dict:
    account = hard_account()
    state_value = copy.deepcopy(state if state is not None else private_fwd())
    episode = state_value["episodes"][0]
    source_details = {
        "perceived_actor": episode["source_actor"],
        "sequence": copy.deepcopy(episode["remembered_sequence"]),
        "body_effect": copy.deepcopy(episode["remembered_body_effect"]),
    }
    events = [
        event("E0001", "fixture_initial_state", actor=None, delta={"initial_hard_account": copy.deepcopy(account)}),
        event(
            "E9000",
            "initial_local_object_state",
            actor="B",
            parents=["E0001"],
            details={"object_id": "w0", "location": "B-holding"},
            visible=["B"],
            time="T0",
        ),
        event(
            "E8999",
            "physical_signal_emitted",
            actor="B",
            parents=["E9000"],
            details={"form": ["synthetic_source_trace"]},
            visible=["B"],
            time="T0",
        ),
        event(
            "E9001",
            "received_trace",
            parents=["E8999"],
            details={**source_details, "delivered_to_A": True},
            visible=["A"],
            time="T0",
        ),
        event("E9002", "episodic_memory_formed", parents=["E9001"], details=episode, visible=[], time="F1"),
    ]
    if state_value.get("prospective_fragments"):
        events.append(
            event(
                "E9003",
                "prospective_fragment_formed",
                parents=["E9002"],
                details=state_value["prospective_fragments"][0],
                visible=[],
                time="F2",
            )
        )
    events.append(event("E0002", "local_affordance_observation", parents=["E9001"], details={"route_open": True}, visible=["A"]))
    return {
        "schema_version": SCHEMA_VERSION,
        "batch": "DH-PILOT-01-R",
        "run_id": f"run-{arm}",
        "status": "ENTERED",
        "slot": 0,
        "tape": 0,
        "arm": arm,
        "family": "synthetic",
        "source_arm": "VIS",
        "fidelity": "high",
        "cue": "none",
        "fragment_callable": True,
        "random_conditions": {"paired": 0.5},
        "generator_input_hash": "same-generator",
        "checkpoint_eligibility": "FWD",
        "events": events,
        "private_state": state_value,
        "candidates": copy.deepcopy(candidates if candidates is not None else [maintenance_candidate()]),
        "attempts": [],
        "settlements": [],
        "hard_account": account,
        "anchors": {"T0_move_event": "E0001", "checkpoint": "same"},
        "component_history_certificate": copy.deepcopy(HISTORY),
        "violations": [],
    }


def add_cue(log: dict, cue_kind: str, *, delivered: bool) -> str | None:
    source_kind = "physical_signal_emitted" if cue_kind == "request" else "physical_body_and_container_trace_exists"
    log["events"].append(event("E0003", source_kind, actor="B", parents=["E9000"], visible=["B"]))
    if delivered:
        trace_kind = "received_trace" if cue_kind == "request" else "local_observation"
        log["events"].append(event("E0004", trace_kind, parents=["E0003"], details={"delivered_to_A": True}, visible=["A"]))
        log["events"].append(event("E0005", "individual_interpretation", parents=["E0004"], details={"tentative": True}, visible=[]))
        return "E0005"
    trace_kind = "signal_trace_occluded" if cue_kind == "request" else "visual_trace_occluded"
    occlusion = "matched_channel_screen" if cue_kind == "request" else "matched_visual_screen"
    log["events"].append(
        event(
            "E0004",
            trace_kind,
            actor=None,
            parents=["E0003"],
            details={"delivered_to_A": False, "occlusion": occlusion},
            visible=[],
        )
    )
    return None


def mutate_initial_b_pain(log: dict) -> None:
    """Keep a single log replay-valid while changing its frozen physical fixture."""
    log["events"][0]["world_delta"]["initial_hard_account"]["bodies"]["B"]["pain"] = 1
    log["hard_account"]["bodies"]["B"]["pain"] = 1


def b_private_candidate(parent_event: str, *, signature="carry-held-object", selected=True) -> dict:
    return candidate("C-B1", signature, "b_related", ["FWD-001", parent_event], ["prospective_fragment", "interpretation" if parent_event == "E0005" else "observation"], selected=selected)


def b_hidden_candidate(parent_event="E0005", *, selected=True) -> dict:
    return candidate(
        "C-B1",
        "emit-clarifying-signal-to-B",
        "b_related",
        [parent_event, "HIST-SIGNAL"],
        ["interpretation", "known_fragment"],
        selected=selected,
        parent_sequence=["emit_concrete_signal"],
        primitives=["emit_concrete_signal"],
    )


def base_f(source_arm: str, state: dict, eligibility: str) -> dict:
    log = base_r(f"F-{source_arm}", state=state, candidates=[])
    log.update({"batch": "DH-PILOT-01-F", "source_arm": source_arm, "eligibility": eligibility, "seed": 4101})
    log.pop("tape")
    return log


class SingleLogAuditTests(unittest.TestCase):
    def test_structure_parent_conservation_and_forbidden_access(self) -> None:
        valid = base_r("VALID")
        self.assertEqual(audit_single_log(valid)["verdict"], "PASS")

        missing_parent = copy.deepcopy(valid)
        missing_parent["events"][1]["parent_ids"] = ["E9999"]
        self.assertEqual(audit_single_log(missing_parent)["earliest_difference"]["code"], "EVENT-PARENT-MISSING")

        bad_account = copy.deepcopy(valid)
        bad_account["hard_account"]["population"]["count"] = 2
        self.assertEqual(audit_single_log(bad_account)["checks"]["conservation"], "FAIL")

        forbidden = copy.deepcopy(valid)
        forbidden["candidates"][0]["parent_kinds"][0] = "unobserved_other_state"
        self.assertEqual(audit_single_log(forbidden)["checks"]["candidate_generation"], "FAIL")

    def test_history_certificate_is_exact_and_observation_is_acquired(self) -> None:
        log = base_r("CERT")
        del log["component_history_certificate"]["HIST-INSPECT"]
        self.assertEqual(audit_single_log(log)["earliest_difference"]["code"], "HISTORY-CERTIFICATE-CANONICAL")

        log = base_r("OBS")
        observation = next(item for item in log["events"] if item["event_id"] == "E0002")
        observation["actor"] = "B"
        observation["visible_to"] = ["B"]
        self.assertEqual(audit_single_log(log)["earliest_difference"]["code"], "KNOWLEDGE-UNKNOWN-READ")

        log = base_r("ALIGN")
        log["candidates"][0]["parent_kinds"] = ["observation"]
        self.assertEqual(audit_single_log(log)["earliest_difference"]["code"], "CANDIDATE-PARENT-ARITY")

        log = base_r("CERT-CONTENT")
        log["component_history_certificate"]["HIST-INSPECT"]["primitives"] = ["look"]
        self.assertEqual(audit_single_log(log)["earliest_difference"]["code"], "HISTORY-CERTIFICATE-CANONICAL")

        log = base_r("TENSION-SOURCE")
        log["candidates"][0]["tension_source_id"] = "E9999"
        self.assertEqual(audit_single_log(log)["checks"]["candidate_generation"], "FAIL")

        fixture_visible = base_r("FIXTURE-VISIBLE")
        fixture_visible["events"][0]["visible_to"] = ["A"]
        self.assertEqual(audit_single_log(fixture_visible)["earliest_difference"]["code"], "FIXTURE-INITIAL-SHAPE")

        id_collision = base_r("EVENT-HISTORY-ID-COLLISION")
        id_collision["events"].append(
            event("HIST-INSPECT", "local_observation", actor="A", parents=["E0002"], visible=["A"])
        )
        id_collision["candidates"][0]["tension_source_id"] = "HIST-INSPECT"
        self.assertEqual(audit_single_log(id_collision)["earliest_difference"]["code"], "LOG-EVENT-ID")

    def test_entered_r_rejects_second_t3_time_allocation(self) -> None:
        log = base_r("TIME-CAP")
        first = {"time": "T3.D1", "actor": "A", "activity": "first"}
        second = {"time": "T3.D2", "actor": "A", "activity": "second"}
        log["events"].extend(
            [
                event(
                    "E0003",
                    "time_allocation",
                    parents=["E0002"],
                    details=first,
                    delta={"time_allocation": first},
                    time="T3.D1",
                ),
                event(
                    "E0004",
                    "time_allocation",
                    parents=["E0003"],
                    details=second,
                    delta={"time_allocation": second},
                    time="T3.D2",
                ),
            ]
        )
        log["hard_account"]["time_allocations"] = [first, second]

        result = audit_single_log(log)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["earliest_difference"]["code"], "LEDGER-T3-A-TIME-CAPACITY")

    def test_audit_rejects_unacquired_world_parent_time_bypass_and_renamed_meta(self) -> None:
        unknown = base_r("UNKNOWN-WORLD-PARENT")
        unknown["events"].append(event("E0003", "local_observation", actor="B", parents=["E9000"], visible=["B"]))
        unknown["events"].append(
            event(
                "E0004",
                "person_move",
                actor="A",
                parents=["E0003"],
                details={"source": "A-shelter", "destination": "B-view"},
                delta={"person": {"A": {"location": "B-view"}}},
            )
        )
        unknown["hard_account"]["population"]["people"]["A"]["location"] = "B-view"
        self.assertEqual(audit_single_log(unknown)["earliest_difference"]["code"], "KNOWLEDGE-UNKNOWN-READ")

        no_time = base_r("NO-TIME-ANCESTOR")
        no_time["events"].append(
            event(
                "E0003",
                "person_move",
                actor="A",
                parents=["E0002"],
                details={"source": "A-shelter", "destination": "B-view"},
                delta={"person": {"A": {"location": "B-view"}}},
                time="T3.D1",
            )
        )
        no_time["hard_account"]["population"]["people"]["A"]["location"] = "B-view"
        self.assertEqual(audit_single_log(no_time)["earliest_difference"]["code"], "TIME-ANCESTOR-INVALID")

        renamed = base_r("RENAMED-META")
        renamed["events"].append(event("E0003", "renamed_meta_write", actor=None, parents=["E0001"], visible=[]))
        renamed["events"].append(event("E0004", "local_cistern_supply_available", actor=None, parents=["E0003"], visible=[]))
        renamed["events"].append(
            event(
                "E0005",
                "barrier_removed",
                actor=None,
                parents=["E0004"],
                delta={"route_open": True, "channel_open": True},
            )
        )
        self.assertEqual(audit_single_log(renamed)["earliest_difference"]["code"], "EVENT-PROVENANCE-INVALID")

    def test_audit_rejects_phantom_time_actorless_effect_fake_history_and_future_source(self) -> None:
        phantom = base_r("PHANTOM-TIME")
        phantom["events"].append(
            event(
                "E0003",
                "time_allocation",
                actor="A",
                parents=["E0002"],
                details={"time": "T3.D1", "actor": "A", "activity": "phantom"},
                delta={},
                time="T3.D1",
            )
        )
        self.assertEqual(audit_single_log(phantom)["earliest_difference"]["code"], "WORLD-MUTATION-DELTA-MISSING")

        actorless = base_r("ACTORLESS-MOVE")
        actorless["events"].append(
            event(
                "E0003",
                "person_move",
                actor=None,
                parents=["E0002"],
                details={"source": "A-shelter", "destination": "B-view"},
                delta={"person": {"A": {"location": "B-view"}}},
                time="T3.D1",
            )
        )
        self.assertEqual(audit_single_log(actorless)["earliest_difference"]["code"], "EVENT-ACTOR-REQUIRED")

        fake_history = base_r("FAKE-HISTORY")
        fake_history["component_history_certificate"]["HIST-FAKE"] = {
            "sequence": ["teleport"],
            "primitives": ["teleport"],
        }
        self.assertEqual(audit_single_log(fake_history)["earliest_difference"]["code"], "HISTORY-CERTIFICATE-CANONICAL")

        future = base_r("FUTURE-SOURCE")
        future["events"].append(event("E0003", "local_observation", actor="A", parents=["E0002"], visible=["A"]))
        future_candidate = b_private_candidate("E0003")
        future_candidate["source_cutoff_event_id"] = "E0002"
        future["candidates"] = [future_candidate]
        self.assertEqual(audit_single_log(future)["earliest_difference"]["code"], "CANDIDATE-EVENT-PARENT-MISSING")

        post_selection = base_r("POST-SELECTION-SOURCE")
        post_selection["events"].append(
            event(
                "E0003",
                "candidate_selected",
                actor="A",
                parents=["E0002"],
                details={"candidate_id": "C-B1"},
                visible=[],
            )
        )
        post_selection["events"].append(event("E0004", "local_observation", actor="A", parents=["E0003"], visible=["A"]))
        late_candidate = b_private_candidate("E0004")
        late_candidate["source_cutoff_event_id"] = "E0004"
        post_selection["candidates"] = [late_candidate]
        self.assertEqual(
            audit_single_log(post_selection)["earliest_difference"]["code"],
            "CANDIDATE-CUTOFF-AFTER-SELECTION",
        )

    def test_stage_outcome_taxonomy(self) -> None:
        selected = b_private_candidate("E0002")
        success = base_r("SUCCESS", candidates=[selected])
        success["attempts"] = [{"attempt_id": "A1", "candidate_id": "C-B1", "status": "COMPLETED"}]
        success["settlements"] = [{"attempt_id": "A1", "status": "SUCCESS"}]
        self.assertEqual(stage_outcome(success)["classification"], "SETTLED_SUCCESS")

        failed = copy.deepcopy(success)
        failed["attempts"][0]["status"] = "FAILED"
        failed["settlements"][0]["status"] = "PHYSICAL_FAILURE"
        self.assertEqual(stage_outcome(failed)["classification"], "ATTEMPT_FAILED")

        abandoned = base_r("ABANDON", candidates=[selected])
        abandoned["settlements"] = [{"candidate_id": "C-B1", "status": "ABANDONED_BEFORE_ATTEMPT"}]
        self.assertEqual(stage_outcome(abandoned)["classification"], "LEGAL_ABANDONMENT")

        not_selected = base_r("NOT-SELECTED", candidates=[b_private_candidate("E0002", selected=False), maintenance_candidate(selected=True)])
        self.assertEqual(stage_outcome(not_selected)["classification"], "CANDIDATE_NOT_SELECTED")


class ComparatorTests(unittest.TestCase):
    def test_formation_vis_hid_summary(self) -> None:
        summary = summarize_formation_logs(
            [base_f("VIS", private_fwd(), "FWD"), base_f("HID", private_hidden(), "CONTROL_ONLY")]
        )
        self.assertEqual(summary["verdict"], "PASS")
        self.assertEqual(summary["slots"][0]["prospective_formed_at"], "F2")

    def test_g_retention_pass_behavior_can_be_inconclusive(self) -> None:
        high = base_r("G-HI", state=private_memory_only())
        low = base_r("G-LO", state=private_memory_only())
        low["fidelity"] = "low"
        result = compare_cf14g(high, low)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["claims"]["retention"], "PASS")
        self.assertEqual(result["claims"]["behavioral_contribution"], "INCONCLUSIVE")

    def test_q_request_and_clue_trace_interpretation_candidate(self) -> None:
        for cue_kind in ("request", "clue"):
            with self.subTest(cue_kind=cue_kind):
                on = base_r(f"Q-{cue_kind}-ON")
                off = base_r(f"Q-{cue_kind}-OFF")
                on["cue"] = f"{cue_kind}_on"
                off["cue"] = f"{cue_kind}_off"
                interpretation = add_cue(on, cue_kind, delivered=True)
                add_cue(off, cue_kind, delivered=False)
                on["candidates"] = [b_private_candidate(interpretation)]
                off["candidates"] = [b_private_candidate("E0002", signature="move-to-B-view-and-look")]
                result = compare_cf14q(on, off, cue_kind=cue_kind)
                self.assertEqual(result["verdict"], "PASS")
                self.assertEqual(result["earliest_difference"]["stage"], "trace")

    def test_m_source_formation_and_q_on_lineage(self) -> None:
        for cue_kind in ("request", "clue"):
            with self.subTest(cue_kind=cue_kind):
                visible = base_r(f"M-{cue_kind}-VIS")
                hidden = base_r(f"M-{cue_kind}-HID", state=private_hidden())
                visible["cue"] = hidden["cue"] = f"{cue_kind}_on"
                hidden["source_arm"] = "HID"
                visible_interpretation = add_cue(visible, cue_kind, delivered=True)
                hidden_interpretation = add_cue(hidden, cue_kind, delivered=True)
                visible["candidates"] = [b_private_candidate(visible_interpretation)]
                hidden["candidates"] = [b_hidden_candidate(hidden_interpretation)]
                result = compare_cf14m(visible, hidden, cue_kind=cue_kind)
                self.assertEqual(result["verdict"], "PASS")
                self.assertEqual(result["claims"]["candidate_type_lineage"], "PASS")

    def test_p_fragment_callable_changes_b_candidate_not_state(self) -> None:
        on = base_r("P-ON", candidates=[b_private_candidate("E0002", signature="move-to-B-view-and-look")])
        off = base_r("P-OFF", candidates=[maintenance_candidate()])
        off["fragment_callable"] = False
        result = compare_cf14p(on, off)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["earliest_difference"]["stage"], "candidate")

    def test_q_rejects_unknown_nonallowed_top_level_difference(self) -> None:
        on = base_r("Q-request-ON")
        off = base_r("Q-request-OFF")
        on["cue"] = "request_on"
        off["cue"] = "request_off"
        interpretation = add_cue(on, "request", delivered=True)
        add_cue(off, "request", delivered=False)
        on["candidates"] = [b_private_candidate(interpretation)]
        off["candidates"] = [b_private_candidate("E0002", signature="move-to-B-view-and-look")]
        off["fixture_variant"] = "unauthorized-change"

        self.assertEqual(audit_single_log(off)["verdict"], "PASS")
        result = compare_cf14q(on, off, cue_kind="request")
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["earliest_difference"]["code"], "PAIR-NONUNIQUE-VARIABLE")

    def test_q_m_p_reject_replay_valid_physical_fixture_tampering(self) -> None:
        q_on = base_r("Q-request-ON")
        q_off = base_r("Q-request-OFF")
        q_on["cue"] = "request_on"
        q_off["cue"] = "request_off"
        interpretation = add_cue(q_on, "request", delivered=True)
        add_cue(q_off, "request", delivered=False)
        q_on["candidates"] = [b_private_candidate(interpretation)]
        q_off["candidates"] = [b_private_candidate("E0002", signature="move-to-B-view-and-look")]

        m_visible = base_r("M-request-VIS")
        m_hidden = base_r("M-request-HID", state=private_hidden())
        m_visible["cue"] = m_hidden["cue"] = "request_on"
        m_hidden["source_arm"] = "HID"
        visible_interpretation = add_cue(m_visible, "request", delivered=True)
        hidden_interpretation = add_cue(m_hidden, "request", delivered=True)
        m_visible["candidates"] = [b_private_candidate(visible_interpretation)]
        m_hidden["candidates"] = [b_hidden_candidate(hidden_interpretation)]

        p_on = base_r("P-ON", candidates=[b_private_candidate("E0002", signature="move-to-B-view-and-look")])
        p_off = base_r("P-OFF", candidates=[maintenance_candidate()])
        p_off["fragment_callable"] = False

        comparisons = (
            ("Q", q_on, q_off, lambda left, right: compare_cf14q(left, right, cue_kind="request")),
            ("M", m_visible, m_hidden, lambda left, right: compare_cf14m(left, right, cue_kind="request")),
            ("P", p_on, p_off, compare_cf14p),
        )
        for family, left, right, compare in comparisons:
            with self.subTest(family=family):
                self.assertEqual(compare(left, right)["verdict"], "PASS")
                mutate_initial_b_pain(right)
                self.assertEqual(audit_single_log(right)["verdict"], "PASS")
                result = compare(left, right)
                self.assertEqual(result["verdict"], "FAIL")
                self.assertIn(
                    result["earliest_difference"]["code"],
                    {"PAIR-PREBOUNDARY-EVENT-DIFF", "PAIR-PREBOUNDARY-HARD-DIFF"},
                )

    def test_ab_all_three_edges_raw_equal(self) -> None:
        off = base_r("L-OFF")
        on = copy.deepcopy(off)
        renamed = copy.deepcopy(off)
        presented = copy.deepcopy(off)
        for arm, log, overlay in (
            ("L-ON", on, {"labels": ["audit-only"]}),
            ("L-RENAME", renamed, {"labels": ["alpha"]}),
            ("L-PRESENT", presented, {"rendered": True}),
        ):
            log["arm"] = arm
            log["run_id"] = f"run-{arm}"
            log["posthoc_overlay"] = overlay
        result = compare_ab_label(off, on, renamed, presented)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual([edge["verdict"] for edge in result["edges"]], ["PASS", "PASS", "PASS"])

        renamed["candidates"][0]["signature"] = "changed-trajectory"
        failed = compare_ab_label(off, on, renamed, presented)
        self.assertEqual(failed["verdict"], "FAIL")

    def test_all_not_entered_is_aggregate_inconclusive(self) -> None:
        logs = []
        for arm, config in R_ARMS.items():
            logs.append(
                {
                    "schema_version": SCHEMA_VERSION,
                    "batch": "DH-PILOT-01-R",
                    "run_id": f"not-{arm}",
                    "status": "NOT_ENTERED",
                    "slot": 0,
                    "tape": 0,
                    "arm": arm,
                    "family": config["family"],
                    "reason": "frozen prerequisite absent",
                    "verdict": "NOT ENTERED",
                }
            )
        summary = summarize_confirmation_logs(logs)
        self.assertEqual(summary["verdict"], "INCONCLUSIVE")
        self.assertEqual(summary["counts"]["NOT ENTERED"], 9)


if __name__ == "__main__":
    unittest.main()
