from __future__ import annotations

import copy
import unittest
from collections.abc import Callable
from typing import Any

from auditor.independent import (
    AuditFailure,
    _trajectory_core,
    audit_entered_r,
    compare_cf14p,
    sha256_json,
)
from mcsk_v0_pilot_02.posthoc import build_posthoc_overlay
from mcsk_v0_pilot_02.protocol import R_ARMS

from tests.test_confirmation import _f_pair, _run


class IndependentAuditorConsistencyTests(unittest.TestCase):
    """Synthetic consistency checks for the independent R-stage reconstruction."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.visible, cls.hidden = _f_pair(prospective=0.0)
        cls.formation_row = {
            "episode_event_id": next(
                event["event_id"]
                for event in cls.visible["events"]
                if event["kind"] == "episodic_memory_formed"
            ),
            "source_events": copy.deepcopy(cls.visible["events"]),
        }
        cls.admission = {
            "admitted": True,
            "source_checkpoint": copy.deepcopy(cls.visible["checkpoint"]),
        }

    def _fresh_log(self) -> dict[str, Any]:
        return _run("QREQ-ON", self.visible, self.hidden)

    def _prepare(self, log: dict[str, Any]) -> None:
        log["posthoc_overlay"] = build_posthoc_overlay(
            str(R_ARMS[log["arm"]].get("overlay", "off")),
            log,
        )
        log["trajectory_hash"] = sha256_json(_trajectory_core(log))

    def _audit(self, log: dict[str, Any]) -> dict[str, Any]:
        self._prepare(log)
        return audit_entered_r(log, self.admission, self.formation_row)

    def _assert_rejected(self, mutate: Callable[[dict[str, Any]], None]) -> None:
        log = self._fresh_log()
        mutate(log)
        with self.assertRaises(AuditFailure):
            self._audit(log)

    def test_rejects_incomplete_reported_unselected_alternatives(self) -> None:
        def mutate(log: dict[str, Any]) -> None:
            selected = next(event for event in log["events"] if event["kind"] == "candidate_selected")
            selected["details"]["unselected"] = ["inspect-A-shelter-joint"]

        self._assert_rejected(mutate)

    def test_rejects_self_inconsistent_execution_stage(self) -> None:
        self._assert_rejected(lambda log: log.update({"execution_stage": "LEGAL_ABANDONMENT"}))

    def test_reconstructs_top_level_stage_outcomes(self) -> None:
        def mutate(log: dict[str, Any]) -> None:
            inconsistent = {
                "candidate": "NO_CANDIDATE",
                "selection": "NOT_SELECTED",
                "attempt": "NOT_ATTEMPTED",
                "settlement": "NOT_SETTLED",
            }
            log["stage_outcome"] = copy.deepcopy(inconsistent)
            log["b_related_stage_outcome"] = copy.deepcopy(inconsistent)

        self._assert_rejected(mutate)

    def test_reconstructs_settlement_status_from_cause_event(self) -> None:
        self._assert_rejected(
            lambda log: log["settlements"][0].update({"status": "PHYSICAL_FAILURE"})
        )

    def test_reconstructs_settlement_cause_lineage(self) -> None:
        def mutate(log: dict[str, Any]) -> None:
            log["settlements"][0]["cause_event_id"] = log["events"][0]["event_id"]

        self._assert_rejected(mutate)

    def test_reconstructs_attempt_operation_and_resources(self) -> None:
        def mutate(log: dict[str, Any]) -> None:
            log["attempts"][0].update(
                {
                    "operation": "inspect-local-route",
                    "resources": ["one_time_unit"],
                }
            )

        self._assert_rejected(mutate)

    def test_reconstructs_complete_generated_candidate_set(self) -> None:
        def mutate(log: dict[str, Any]) -> None:
            log["candidates"].pop()
            selected = next(event for event in log["events"] if event["kind"] == "candidate_selected")
            selected["details"]["unselected"] = [
                candidate["signature"]
                for candidate in log["candidates"]
                if candidate["selected"] is not True
            ]

        self._assert_rejected(mutate)

    def test_reconstructs_candidate_semantic_fields(self) -> None:
        def mutate(log: dict[str, Any]) -> None:
            candidate = log["candidates"][-1]
            candidate.update(
                {
                    "signature": "review-nearby-local-condition",
                    "local_change": "substitute_nearby_local_subject",
                    "tension": "ordinary_local_uncertainty",
                    "affordances": ["visible", "one_time_unit"],
                    "expected_observable": "nearby_local_condition_seen",
                }
            )
            selected = next(event for event in log["events"] if event["kind"] == "candidate_selected")
            selected["details"]["unselected"] = [
                row["signature"] for row in log["candidates"] if row["selected"] is not True
            ]

        self._assert_rejected(mutate)

    def test_rejects_extra_unsettled_attempt(self) -> None:
        def mutate(log: dict[str, Any]) -> None:
            selected = next(candidate for candidate in log["candidates"] if candidate["selected"] is True)
            log["attempts"].append(
                {
                    "attempt_id": "A-T3-ALT",
                    "candidate_id": selected["candidate_id"],
                    "operation": "inspect-local-route",
                    "resources": ["one_time_unit"],
                    "status": "COMPLETED",
                }
            )

        self._assert_rejected(mutate)

    def test_rejects_duplicate_settlement_for_one_attempt(self) -> None:
        def mutate(log: dict[str, Any]) -> None:
            duplicate = copy.deepcopy(log["settlements"][0])
            duplicate["status"] = "PARTIAL_SUCCESS"
            log["settlements"].append(duplicate)

        self._assert_rejected(mutate)

    def test_rejects_unregistered_base_t3_observation_prefix(self) -> None:
        on = _run("P-ON", self.visible, self.hidden)
        cutoff = on["candidates"][0]["source_cutoff_event_id"]
        cutoff_index = next(
            index for index, event in enumerate(on["events"]) if event["event_id"] == cutoff
        )
        on["events"].insert(
            cutoff_index,
            {
                "event_id": "E9998",
                "time": "T3",
                "kind": "local_observation",
                "actor": "A",
                "parent_ids": ["E0037"],
                "details": {"focused_condition": "stable", "observed": "local_wall_mark"},
                "world_delta": {},
                "visible_to": ["A"],
                "provenance_class": "observation",
                "world_mutation_authorized": False,
            },
        )
        with self.assertRaises(AuditFailure):
            self._audit(on)

        off = _run("P-OFF", self.visible, self.hidden)
        self._prepare(off)
        comparison = compare_cf14p(
            on,
            off,
            {on["run_id"]: True, off["run_id"]: True},
        )
        self.assertEqual(comparison["verdict"], "FAIL")

    def test_rejects_unregistered_sourced_physical_prefix(self) -> None:
        on = _run("P-ON", self.visible, self.hidden)
        cutoff = on["candidates"][0]["source_cutoff_event_id"]
        cutoff_index = next(
            index for index, event in enumerate(on["events"]) if event["event_id"] == cutoff
        )
        on["events"].insert(
            cutoff_index,
            {
                "event_id": "E9997",
                "time": "T3",
                "kind": "physical_incident",
                "actor": "D",
                "parent_ids": ["E0026"],
                "details": {"dimension": "pain", "amount": 1},
                "world_delta": {"body": {"D": {"pain": 1}}},
                "visible_to": ["A", "D"],
                "provenance_class": "physical",
                "world_mutation_authorized": True,
            },
        )
        on["hard_account"]["bodies"]["D"]["pain"] = 1
        on["hard_account_hash"] = sha256_json(on["hard_account"])
        with self.assertRaises(AuditFailure):
            self._audit(on)

        off = _run("P-OFF", self.visible, self.hidden)
        self._prepare(off)
        comparison = compare_cf14p(
            on,
            off,
            {on["run_id"]: True, off["run_id"]: True},
        )
        self.assertEqual(comparison["verdict"], "FAIL")

    def test_clean_cf14p_pair_passes(self) -> None:
        on = _run("P-ON", self.visible, self.hidden)
        off = _run("P-OFF", self.visible, self.hidden)
        self._audit(on)
        self._audit(off)
        comparison = compare_cf14p(
            on,
            off,
            {on["run_id"]: True, off["run_id"]: True},
        )
        self.assertEqual(comparison["verdict"], "PASS")


if __name__ == "__main__":
    unittest.main()
