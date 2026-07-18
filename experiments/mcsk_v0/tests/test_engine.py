from __future__ import annotations

import unittest

from mcsk_v0.audit import audit_single_log
from mcsk_v0.contracts import ContractViolation, validate_candidate_source_certificate
from mcsk_v0.engine import run_confirmation, run_formation
from mcsk_v0.posthoc import build_posthoc_overlay
from mcsk_v0.batch import project_simulation_arm

from tests.common import GENERATOR, f_pair, forced_conditions, r_conditions


def run_arm(arm: str, config: dict, *, conditions: dict | None = None):
    visible, hidden = f_pair()
    return run_confirmation(
        run_id=f"TEST-{arm}",
        slot=0,
        tape=1,
        arm=arm,
        arm_config=project_simulation_arm(config),
        visible_f_log=visible,
        hidden_f_log=hidden,
        conditions=conditions or r_conditions(),
        generator_config=GENERATOR,
    )


class FormationTests(unittest.TestCase):
    def test_visible_forms_from_empty_state_without_future_expression(self) -> None:
        log = run_formation(
            run_id="F",
            slot=0,
            seed=1,
            source_arm="VIS",
            conditions=forced_conditions(),
            generator_config=GENERATOR,
        )
        self.assertEqual(log["start_private_state"]["episodes"], [])
        self.assertEqual(log["eligibility"], "FWD")
        self.assertEqual(log["private_state"]["episodes"][0]["source_actor"], "B")
        self.assertTrue(log["private_state"]["prospective_fragments"][0]["does_not_assert_target_body_state"])

    def test_hidden_control_never_binds_B(self) -> None:
        log = run_formation(
            run_id="F-HID",
            slot=0,
            seed=1,
            source_arm="HID",
            conditions=forced_conditions(),
            generator_config=GENERATOR,
        )
        self.assertEqual(log["verdict"], "PASS")
        self.assertEqual(log["eligibility"], "CONTROL_ONLY")
        self.assertFalse(any(item.get("source_actor") == "B" for item in log["private_state"]["episodes"]))
        self.assertEqual(log["private_state"]["prospective_fragments"], [])


class ConfirmationTests(unittest.TestCase):
    def test_pressure_retains_state_and_fidelity_is_behaviorally_equal(self) -> None:
        high = run_arm("G-HI", {"family": "CF-14G", "fidelity": "high", "cue": "none", "gate": "MEM"})
        low = run_arm("G-LO", {"family": "CF-14G", "fidelity": "low", "cue": "none", "gate": "MEM"})
        self.assertEqual(high["start_private_semantic_hash"], low["start_private_semantic_hash"])
        self.assertEqual(high["end_private_semantic_hash"], low["end_private_semantic_hash"])
        self.assertEqual(high["hard_account_hash"], low["hard_account_hash"])
        self.assertEqual([c["signature"] for c in high["candidates"]], [c["signature"] for c in low["candidates"]])
        self.assertFalse(any(t.get("operation") in {"forget", "delete"} for t in low["private_state"]["transitions"]))

    def test_request_changes_trace_interpretation_and_candidate(self) -> None:
        on = run_arm("QREQ-ON", {"family": "CF-14Q-request", "cue": "request_on", "gate": "FWD"})
        off = run_arm("QREQ-OFF", {"family": "CF-14Q-request", "cue": "request_off", "gate": "FWD"})
        self.assertTrue(any(event["kind"] == "received_trace" for event in on["events"]))
        self.assertFalse(any(event["kind"] == "received_trace" for event in off["events"]))
        self.assertEqual(on["candidates"][0]["signature"], "carry-held-object-while-moving-to-B-view")
        self.assertEqual(off["candidates"][0]["signature"], "move-to-B-view-and-look")

    def test_source_hidden_changes_q_on_candidate_lineage(self) -> None:
        f_visible, f_hidden = f_pair()
        visible = run_confirmation(
            run_id="M-VIS", slot=0, tape=1, arm="MREQ-VIS",
            arm_config=project_simulation_arm({"family": "CF-14M-request", "cue": "request_on", "source_arm": "VIS", "gate": "FWD"}),
            visible_f_log=f_visible, hidden_f_log=f_hidden, conditions=r_conditions(), generator_config=GENERATOR,
        )
        hidden = run_confirmation(
            run_id="M-HID", slot=0, tape=1, arm="MREQ-HID",
            arm_config=project_simulation_arm({"family": "CF-14M-request", "cue": "request_on", "source_arm": "HID", "gate": "FWD"}),
            visible_f_log=f_visible, hidden_f_log=f_hidden, conditions=r_conditions(), generator_config=GENERATOR,
        )
        self.assertEqual(visible["candidates"][0]["signature"], "carry-held-object-while-moving-to-B-view")
        self.assertEqual(hidden["candidates"][0]["signature"], "emit-clarifying-signal-to-B")
        matched_hidden = next(item for item in f_hidden["formation_ticks"] if item["tick"] == f_visible["checkpoint"]["tick"])
        self.assertEqual(hidden["start_private_semantic_hash"], matched_hidden["private_semantic_hash"])

    def test_fragment_ablation_changes_only_relevant_candidate(self) -> None:
        on = run_arm("P-ON", {"family": "CF-14P", "cue": "none", "fragment_callable": True, "gate": "FWD"})
        off = run_arm("P-OFF", {"family": "CF-14P", "cue": "none", "fragment_callable": False, "gate": "FWD"})
        self.assertGreaterEqual(on["b_related_candidate_count"], 1)
        self.assertEqual(off["b_related_candidate_count"], 0)
        self.assertEqual(on["start_private_semantic_hash"], off["start_private_semantic_hash"])
        self.assertEqual(on["private_state"]["episodes"], off["private_state"]["episodes"])

    def test_candidate_has_no_numeric_result_score(self) -> None:
        log = run_arm("P-ON", {"family": "CF-14P", "cue": "none", "fragment_callable": True, "gate": "FWD"})
        for candidate in log["candidates"]:
            self.assertFalse({"score", "reward", "target_score", "outcome_score"} & set(candidate))
            self.assertIn("expected_observable", candidate)

    def test_candidate_sources_are_registered_and_locally_acquired(self) -> None:
        log = run_arm("P-ON", {"family": "CF-14P", "cue": "none", "fragment_callable": True, "gate": "FWD"})
        self.assertEqual(audit_single_log(log)["verdict"], "PASS")
        for candidate in log["candidates"]:
            self.assertTrue(candidate["tension_source_id"])
            self.assertTrue(candidate["affordance_event_ids"])
            for parent_id, parent_kind in zip(candidate["parent_ids"], candidate["parent_kinds"]):
                if parent_kind == "known_fragment":
                    self.assertIn(parent_id, log["component_history_certificate"])

    def test_private_parent_requires_formation_event_and_known_fragment_cannot_source_tension(self) -> None:
        log = run_arm("P-ON", {"family": "CF-14P", "cue": "none", "fragment_callable": True, "gate": "FWD"})
        missing_formation = dict(log)
        missing_formation["events"] = [
            event for event in log["events"] if event["kind"] != "prospective_fragment_formed"
        ]
        result = audit_single_log(missing_formation)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["earliest_difference"]["code"], "PRIVATE-FORMATION-EVENT")

        forged_private = dict(log)
        forged_private["private_state"] = dict(log["private_state"])
        forged_private["private_state"]["prospective_fragments"] = list(log["private_state"]["prospective_fragments"]) + [
            {
                "state_id": "FWD-FORGED",
                "kind": "prospective_fragment",
                "parent_episode_id": "MEM-001",
                "target_actor": "B",
                "sequence": ["move_self"],
                "status": "retained",
                "formed_at": "F1",
            }
        ]
        result = audit_single_log(forged_private)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["earliest_difference"]["code"], "PRIVATE-FORMATION-EVENT")

        known_fragment_tension = dict(log)
        known_fragment_tension["candidates"] = [dict(item) for item in log["candidates"]]
        known_fragment_tension["candidates"][0]["tension_source_id"] = "HIST-INSPECT"
        result = audit_single_log(known_fragment_tension)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["earliest_difference"]["code"], "CANDIDATE-TENSION-UNSOURCED")

    def test_low_level_candidate_validator_rejects_forged_history_registry(self) -> None:
        log = run_arm("P-ON", {"family": "CF-14P", "cue": "none", "fragment_callable": True, "gate": "FWD"})
        registry = {
            fragment_id: tuple(item["sequence"])
            for fragment_id, item in log["component_history_certificate"].items()
        }
        registry["HIST-FAKE"] = ("move_self_to_actor_view", "attend_to_actor_state")
        with self.assertRaises(ContractViolation) as caught:
            validate_candidate_source_certificate(
                log["candidates"][0],
                events=log["events"],
                private_state=log["private_state"],
                component_history=registry,
                actor="A",
            )
        self.assertEqual(caught.exception.code, "CANDIDATE-HISTORY-REGISTRY")

    def test_t3_never_spends_more_than_one_time_unit(self) -> None:
        log = run_arm("P-ON", {"family": "CF-14P", "cue": "none", "fragment_callable": True, "gate": "FWD"})
        allocations = [
            item
            for item in log["hard_account"]["time_allocations"]
            if item["actor"] == "A" and item["time"].split(".", 1)[0] == "T3"
        ]
        self.assertEqual(len(allocations), 1)
        self.assertEqual(len(log["attempts"]), 1)

    def test_posthoc_overlay_does_not_change_trajectory_hash(self) -> None:
        log = run_arm("L", {"family": "AB-LABEL-01", "cue": "none", "gate": "MEM"})
        trajectory_hash = log["trajectory_hash"]
        overlays = [build_posthoc_overlay(mode, log) for mode in ("off", "on", "renamed", "presented")]
        self.assertEqual(log["trajectory_hash"], trajectory_hash)
        self.assertEqual(overlays[0]["labels"], [])
        self.assertNotEqual(overlays[1], overlays[2])

    def test_sourced_attempt_failure_is_logged(self) -> None:
        log = run_arm(
            "P-ON",
            {"family": "CF-14P", "cue": "none", "fragment_callable": True, "gate": "FWD"},
            conditions=r_conditions(**{"route_attempt_completion": 0.0}),
        )
        self.assertTrue(log["attempts"])
        self.assertEqual(log["settlements"][0]["status"], "PHYSICAL_FAILURE")
        self.assertTrue(any(event["kind"] == "attempt_blocked_by_loose_surface" for event in log["events"]))

    def test_ordinary_parent_abandonment_is_explicit(self) -> None:
        log = run_arm(
            "P-ON",
            {"family": "CF-14P", "cue": "none", "fragment_callable": True, "gate": "FWD"},
            conditions=r_conditions(**{"late_dependent_interrupt": 0.0}),
        )
        self.assertEqual(log["execution_stage"], "LEGAL_ABANDONMENT")
        self.assertEqual(log["attempts"], [])
        self.assertEqual(log["settlements"][0]["ordinary_parent"], "new_observed_dependent_body_change")


if __name__ == "__main__":
    unittest.main()
