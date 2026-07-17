"""Pure-synthetic tests for the DH-PILOT-03 independent E5 boundary.

These tests never import or execute the formal runner, engine, batch,
protocol producer, or negative-injection implementation.
"""

from __future__ import annotations

import ast
import copy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Mapping

EXPERIMENT_ROOT = Path(__file__).resolve().parents[2]
if str(EXPERIMENT_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT_ROOT))

from auditor.artifacts import (
    ARTIFACT_NAMES,
    _earliest_limiting_point,
    _is_propagation_witness,
    build_limitation_attribution,
    build_propagation_coverage,
    build_random_condition_index,
)
from auditor.independent import (
    BATCH_ID,
    COUNTERFACTUAL_STAGE_ORDER,
    COMPARISON_EDGE_SPECS,
    COMPETITION_BLOCKS,
    E4_ATTEMPTED_INPUTS,
    E4_BATCH,
    E4_EXPECTED_CODES,
    E4_EXPECTED_STAGES,
    E4_IDS,
    EXPECTED_E4_LOGS,
    EXPECTED_F_LOGS,
    EXPECTED_RANDOM_SCALARS,
    EXPECTED_UNIQUE_RANDOM_DRAWS,
    EXPECTED_RESULT_NAMES,
    EXPECTED_R_LOGS,
    EXPECTED_TOTAL_LOGS,
    F_SLOT_COUNT,
    LIMITATION_ATTRIBUTIONS,
    PHYSICAL_BLOCKS,
    PROPAGATION_FAMILY_SPECS,
    R_ARMS,
    R_TAPE_COUNT,
    AuditFailure,
    _expected_comparison_entries,
    _expected_log_entries,
    _common_random_number_certificate,
    _downstream_earliest_difference,
    _named_random_certificates,
    _named_unique_random_certificates,
    _pair_base,
    _stage_differences,
    audit_negative_logs,
    derive_r_master,
    r_random_conditions,
)
from tools.verify_archive import _report_value_bound

def _q_rows(
    pattern: Mapping[Any, bool],
    *,
    q_selected_pattern: Mapping[Any, bool] | None = None,
    entered: bool = True,
    resource_only: bool = False,
) -> list[dict[str, Any]]:
    def value(
        source: Mapping[Any, bool],
        family: str,
        tape: int,
        physical: str,
        competition: str,
        slot: int,
    ) -> bool:
        slot_key = (family, tape, physical, competition, slot)
        full_key = (family, tape, physical, competition)
        if slot_key in source:
            return bool(source[slot_key])
        return bool(source[full_key] if full_key in source else source[(physical, competition)])

    rows: list[dict[str, Any]] = []
    for spec in PROPAGATION_FAMILY_SPECS.values():
        family = spec["family"]
        edge = next(
            item
            for item in COMPARISON_EDGE_SPECS
            if item["family"] == family and item["edge"] == spec["comparison_edge"]
        )
        for tape in range(R_TAPE_COUNT):
            for physical in PHYSICAL_BLOCKS:
                for competition in COMPETITION_BLOCKS:
                    for slot in range(F_SLOT_COUNT):
                        downstream = value(pattern, family, tape, physical, competition, slot)
                        q_selected = (
                            value(q_selected_pattern, family, tape, physical, competition, slot)
                            if q_selected_pattern is not None
                            else downstream
                        )
                        prefix = f"F{slot:02d}-R{tape:02d}-{physical}-{competition}"
                        contribution = None
                        verdict = "NOT ENTERED"
                        if entered:
                            verdict = "PASS"
                            contribution = {
                                "trace_changed": True,
                                "interpretation_changed": True,
                                "candidate_set_changed": True,
                                "selection_changed": downstream and not resource_only,
                                "attempt_changed": downstream,
                                "attempt_operation_changed": downstream and not resource_only,
                                "settlement_changed": False,
                                "settlement_status_changed": False,
                                "hard_account_changed": resource_only and downstream,
                            }
                        rows.append(
                            {
                                "comparison": family,
                                "comparison_id": f"{prefix}-{edge['edge']}",
                                "family": family,
                                "unique_variable": edge["unique_variable"],
                                "slot": slot,
                                "tape_index": tape,
                                "physical_block": physical,
                                "competition_block": competition,
                                "arms": [edge["left"], edge["right"]],
                                "left_run_id": f"{prefix}-{edge['left']}",
                                "right_run_id": f"{prefix}-{edge['right']}",
                                "verdict": verdict,
                                "stage_contribution": contribution,
                                "q_selection_evidence": (
                                    {
                                        "selection_source": "independently_reconstructed",
                                        "q_candidate_present": True,
                                        "q_candidate_selected": q_selected,
                                        "neutral_selected": not q_selected,
                                        "diagnostic_only": True,
                                        "changes_main_selection_changed": False,
                                        "changes_main_witness": False,
                                        "changes_main_verdict": False,
                                    }
                                    if entered
                                    else None
                                ),
                            }
                        )
    return rows


def _coverage(pattern: Mapping[Any, bool], **kwargs: Any) -> dict[str, Any]:
    return build_propagation_coverage(SimpleNamespace(comparisons=_q_rows(pattern, **kwargs)))


class FrozenCardinalityTests(unittest.TestCase):
    def test_exact_dimensions_and_result_inventory(self) -> None:
        self.assertEqual((EXPECTED_F_LOGS, EXPECTED_R_LOGS, EXPECTED_E4_LOGS), (48, 5760, 18))
        self.assertEqual(EXPECTED_TOTAL_LOGS, 5826)
        self.assertEqual(EXPECTED_RANDOM_SCALARS, 4224)
        self.assertEqual(EXPECTED_UNIQUE_RANDOM_DRAWS, 1200)
        self.assertEqual(len(_expected_log_entries()), 5826)
        self.assertEqual(len(_expected_comparison_entries()), 3456)
        self.assertEqual(len(_named_random_certificates()), 4224)
        self.assertEqual(len(EXPECTED_RESULT_NAMES), 11)
        self.assertEqual(tuple(EXPECTED_RESULT_NAMES[3:]), ARTIFACT_NAMES)

    def test_comparison_matrix_is_within_exact_cell(self) -> None:
        rows = _expected_comparison_entries()
        self.assertEqual(len({row["comparison_id"] for row in rows}), 3456)
        self.assertTrue(all("edge" not in row for row in rows))
        for row in rows:
            prefix = (
                f"F{row['slot']:02d}-R{row['tape_index']:02d}-"
                f"{row['physical_block']}-{row['competition_block']}"
            )
            self.assertTrue(row["left_run_id"].startswith(prefix + "-"))
            self.assertTrue(row["right_run_id"].startswith(prefix + "-"))

    def test_random_key_uses_common_blocks_and_excludes_arm_and_cell(self) -> None:
        slot, tape = 7, 3
        low = r_random_conditions(slot, tape, PHYSICAL_BLOCKS[0], COMPETITION_BLOCKS[0])
        high = r_random_conditions(slot, tape, PHYSICAL_BLOCKS[0], COMPETITION_BLOCKS[1])
        fixed = r_random_conditions(slot, tape, PHYSICAL_BLOCKS[1], COMPETITION_BLOCKS[0])
        self.assertEqual(low, high)
        self.assertEqual(low, fixed)
        expected_key_parts = {
            BATCH_ID,
            "R",
            str(slot),
            str(tape),
            str(derive_r_master(tape)),
            "COMMON-BLOCKS",
        }
        certificates = _named_random_certificates()
        sample = certificates[
            f"R.slot_{slot:02d}.tape_{tape:02d}.{PHYSICAL_BLOCKS[0]}.{COMPETITION_BLOCKS[0]}.attention.b_related"
        ]
        self.assertTrue(expected_key_parts.issubset(set(sample["key"].split("|"))))
        self.assertTrue(all(arm not in sample["key"].split("|") for arm in R_ARMS))
        self.assertTrue(all(block not in sample["key"].split("|") for block in (*PHYSICAL_BLOCKS, *COMPETITION_BLOCKS)))

    def test_common_random_assignments_deduplicate_to_exact_1200_sha_keys(self) -> None:
        named = _named_random_certificates()
        unique = _named_unique_random_certificates()
        self.assertEqual(len(named), 4224)
        self.assertEqual(len(unique), 1200)
        self.assertEqual(len({row["key"] for row in named.values()}), 1200)
        certificate = _common_random_number_certificate()
        self.assertEqual(certificate["attention_vector_count"], 144)
        self.assertEqual(certificate["attention_pairwise_comparisons"], 432)
        self.assertEqual(certificate["attention_tie_count"], 0)
        self.assertTrue(certificate["v1_lexical_signature_tie_break_unchanged"])

    def test_random_artifact_reconstructs_all_scalars(self) -> None:
        artifact = build_random_condition_index(SimpleNamespace())
        self.assertEqual(artifact["scalar_count"], 4224)
        self.assertEqual(len(artifact["conditions"]), 4224)
        self.assertEqual(artifact["unique_sha_key_count"], 1200)
        self.assertEqual(len(artifact["unique_draws"]), 1200)

    def test_counterfactual_stage_order_is_exact(self) -> None:
        self.assertEqual(
            COUNTERFACTUAL_STAGE_ORDER,
            ("trace", "interpretation", "candidate", "selection", "attempt_operation", "settlement_status", "hard_account"),
        )


class PropagationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.all_true = {
            (physical, competition): True
            for physical in PHYSICAL_BLOCKS
            for competition in COMPETITION_BLOCKS
        }
        self.all_false = {key: False for key in self.all_true}

    def test_all_48_q_strata_pass_only_with_same_pair_witness(self) -> None:
        coverage = _coverage(self.all_true)
        self.assertEqual(coverage["overall_verdict"], "PASS")
        self.assertEqual(coverage["family_count"], 2)
        for family in coverage["families"].values():
            self.assertEqual(family["stratum_count"], 24)
            self.assertEqual(family["family_verdict"], "PASS")
            self.assertEqual(family["entered_pair_count"], 576)
            self.assertEqual(family["witness_pair_count"], 576)
            self.assertTrue(all(row["exact_24_slot_pair_matrix"] for row in family["strata"]))

    def test_entered_candidate_change_without_downstream_witness_is_inconclusive(self) -> None:
        coverage = _coverage(self.all_false, q_selected_pattern=self.all_true)
        self.assertEqual(coverage["overall_verdict"], "INCONCLUSIVE")
        for family in coverage["families"].values():
            self.assertEqual(family["stratum_verdict_counts"]["INCONCLUSIVE"], 24)
            self.assertEqual(family["witness_pair_count"], 0)
            self.assertEqual(family["entered_pair_count"], 576)

    def test_q_lineage_selection_is_diagnostic_only_and_not_a_main_witness(self) -> None:
        rows = _q_rows(self.all_false, q_selected_pattern=self.all_true)
        fixed = next(
            row
            for row in rows
            if row["physical_block"] == "PB1-FIXED-RAIL"
            and row["competition_block"] == "CB0-NEUTRAL-LOW"
        )
        self.assertTrue(fixed["q_selection_evidence"]["q_candidate_selected"])
        self.assertFalse(fixed["stage_contribution"]["selection_changed"])
        self.assertFalse(_is_propagation_witness(fixed))

    def test_resource_difference_never_counts_as_attempt_operation(self) -> None:
        coverage = _coverage(self.all_true, resource_only=True)
        self.assertEqual(coverage["overall_verdict"], "INCONCLUSIVE")
        self.assertTrue(
            all(family["attempt_operation_witness_count"] == 0 for family in coverage["families"].values())
        )
        contribution = _stage_differences(
            {"attempts": [{"operation": "move", "resources": ["r1"], "status": "STARTED"}]},
            {"attempts": [{"operation": "move", "resources": ["r2"], "status": "STARTED"}]},
        )
        self.assertTrue(contribution["attempt_changed"])
        self.assertFalse(contribution["attempt_operation_changed"])

    def test_selection_flag_does_not_mutate_candidate_set_projection(self) -> None:
        candidate = {
            "candidate_id": "C-M1",
            "signature": "inspect-A-shelter-joint",
            "category": "maintenance",
            "parent_kinds": ["observation", "known_fragment"],
            "parent_sequence": ["attend", "look"],
            "local_change": "inspect-A-shelter-joint",
            "tension": "ordinary_local_maintenance",
            "affordances": ["A-shelter"],
            "expected_observable": "joint-inspected",
            "primitives": ["attend", "look"],
            "decision_boundary": 1,
        }
        left = {"candidates": [{**candidate, "selected": True}], "selected_signature": candidate["signature"]}
        right = {"candidates": [{**candidate, "selected": False}], "selected_signature": None}
        contribution = _stage_differences(left, right)
        self.assertFalse(contribution["candidate_set_changed"])
        self.assertTrue(contribution["selection_changed"])
        self.assertFalse(_is_propagation_witness({"stage_contribution": contribution}))

    def test_candidate_order_permutation_is_not_a_set_change(self) -> None:
        first = {"candidate_id": "C-M1", "signature": "inspect-joint", "category": "maintenance"}
        second = {"candidate_id": "C-M2", "signature": "inspect-latch", "category": "maintenance"}
        contribution = _stage_differences(
            {"candidates": [first, second]},
            {"candidates": [second, first]},
        )
        self.assertFalse(contribution["candidate_set_changed"])

    def test_downstream_earliest_difference_skips_trace_and_interpretation(self) -> None:
        contribution = {
            "earliest_stage": "trace",
            "differences": {
                "trace": {"path": "$.events.request_trace"},
                "interpretation": {"path": "$.events.interpretation"},
                "candidate": {"path": "$.candidate"},
                "selection": {"path": "$.selection"},
            },
        }
        self.assertEqual(
            _downstream_earliest_difference(contribution),
            {"stage": "candidate", "path": "$.candidate"},
        )
        self.assertIsNone(
            _downstream_earliest_difference(
                {
                    "earliest_stage": "trace",
                    "differences": {
                        "trace": {"path": "$.events.request_trace"},
                        "interpretation": {"path": "$.events.interpretation"},
                    },
                }
            )
        )

    def test_earliest_limitation_separates_last_candidate_from_missing_selection(self) -> None:
        coverage = _coverage(self.all_false)
        result = SimpleNamespace(
            failures=[],
            comparisons=[{"family": "CF-14G", "verdict": "PASS"}, *_q_rows(self.all_false)],
        )
        point = _earliest_limiting_point(result, {"distribution_verdict": "PASS"}, coverage)
        self.assertEqual(point["last_evidenced_stage"], "candidate")
        self.assertEqual(point["first_missing_stage"], "selection")
        self.assertEqual(point["first_missing_required_downstream_stage"], "selection")
        self.assertEqual(point["stage"], "selection")

    def test_zero_entered_is_not_entered_not_fail(self) -> None:
        coverage = _coverage(self.all_false, entered=False)
        self.assertEqual(coverage["overall_verdict"], "INCONCLUSIVE")
        for family in coverage["families"].values():
            self.assertEqual(family["stratum_verdict_counts"]["NOT ENTERED"], 24)

    def test_missing_slot_is_structural_fail(self) -> None:
        rows = _q_rows(self.all_true)
        rows.pop(0)
        coverage = build_propagation_coverage(SimpleNamespace(comparisons=rows))
        self.assertEqual(coverage["overall_verdict"], "FAIL")
        first = coverage["families"]["Qreq"]["strata"][0]
        self.assertEqual(first["verdict"], "FAIL")
        self.assertFalse(first["exact_24_slot_pair_matrix"])


class LimitationAttributionTests(unittest.TestCase):
    def _attribution(
        self,
        pattern: Mapping[Any, bool],
        q_selected_pattern: Mapping[Any, bool],
    ) -> dict[str, Any]:
        result = build_limitation_attribution(
            _coverage(pattern, q_selected_pattern=q_selected_pattern)
        )
        self.assertTrue(result["diagnostic_only"])
        self.assertFalse(result["changes_mechanism_verdict"])
        self.assertFalse(result["cross_block_aggregate_scope"]["creates_counterfactual_pairs"])
        self.assertIn(result["attribution"], LIMITATION_ATTRIBUTIONS)
        return result

    def test_strict_physical_pattern(self) -> None:
        pattern = {
            (physical, competition): physical == "PB0-LOADED-FEASIBLE"
            for physical in PHYSICAL_BLOCKS
            for competition in COMPETITION_BLOCKS
        }
        q_selected = {key: True for key in pattern}
        result = self._attribution(pattern, q_selected)
        self.assertEqual(result["attribution"], "LOADED_OBJECT_PHYSICAL_INFEASIBILITY")
        self.assertTrue(result["all_12_groups_same_strict_pattern"])

    def test_strict_competition_pattern(self) -> None:
        pattern = {
            (physical, competition): False
            for physical in PHYSICAL_BLOCKS
            for competition in COMPETITION_BLOCKS
        }
        q_selected = {key: False for key in pattern}
        self.assertEqual(self._attribution(pattern, q_selected)["attribution"], "ORDINARY_CANDIDATE_COMPETITION")

    def test_interaction(self) -> None:
        pattern = {
            ("PB0-LOADED-FEASIBLE", "CB0-NEUTRAL-LOW"): True,
            ("PB0-LOADED-FEASIBLE", "CB1-NEUTRAL-HIGH"): False,
            ("PB1-FIXED-RAIL", "CB0-NEUTRAL-LOW"): False,
            ("PB1-FIXED-RAIL", "CB1-NEUTRAL-HIGH"): False,
        }
        q_selected = {
            (physical, competition): competition == "CB0-NEUTRAL-LOW"
            for physical in PHYSICAL_BLOCKS
            for competition in COMPETITION_BLOCKS
        }
        self.assertEqual(self._attribution(pattern, q_selected)["attribution"], "INTERACTION")

    def test_indeterminate_and_zero_entered(self) -> None:
        flat = {
            (physical, competition): False
            for physical in PHYSICAL_BLOCKS
            for competition in COMPETITION_BLOCKS
        }
        q_selected = {key: True for key in flat}
        self.assertEqual(
            self._attribution(flat, q_selected)["attribution"],
            "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS",
        )
        zero = build_limitation_attribution(_coverage(flat, q_selected_pattern=q_selected, entered=False))
        self.assertFalse(zero["all_required_strata_entered"])
        self.assertEqual(zero["attribution"], "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS")

    def test_mixed_group_patterns_are_indeterminate(self) -> None:
        witness: dict[Any, bool] = {}
        selected: dict[Any, bool] = {}
        for family in ("CF-14Q-request", "CF-14Q-clue"):
            for tape in range(R_TAPE_COUNT):
                for physical in PHYSICAL_BLOCKS:
                    for competition in COMPETITION_BLOCKS:
                        key = (family, tape, physical, competition)
                        if family == "CF-14Q-request" and tape == 0:
                            selected[key] = False
                            witness[key] = False
                        else:
                            selected[key] = True
                            witness[key] = physical == "PB0-LOADED-FEASIBLE"
        result = self._attribution(witness, selected)
        self.assertFalse(result["all_12_groups_same_strict_pattern"])
        self.assertEqual(result["attribution"], "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS")

    def test_missing_stratum_is_indeterminate_not_reclassified(self) -> None:
        witness = {
            (physical, competition): False
            for physical in PHYSICAL_BLOCKS
            for competition in COMPETITION_BLOCKS
        }
        selected = {key: False for key in witness}
        coverage = _coverage(witness, q_selected_pattern=selected)
        coverage = copy.deepcopy(coverage)
        coverage["families"]["Qreq"]["strata"].pop()
        result = build_limitation_attribution(coverage)
        self.assertFalse(result["all_required_strata_present"])
        self.assertEqual(result["attribution"], "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS")

    def test_disjoint_q_selected_and_witness_slots_are_indeterminate(self) -> None:
        witness: dict[Any, bool] = {}
        selected: dict[Any, bool] = {}
        for family in ("CF-14Q-request", "CF-14Q-clue"):
            for tape in range(R_TAPE_COUNT):
                for physical in PHYSICAL_BLOCKS:
                    for competition in COMPETITION_BLOCKS:
                        for slot in range(F_SLOT_COUNT):
                            key = (family, tape, physical, competition, slot)
                            selected[key] = slot < 12
                            witness[key] = physical == "PB0-LOADED-FEASIBLE" and slot >= 12
        result = self._attribution(witness, selected)
        self.assertEqual(result["attribution"], "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS")
        self.assertTrue(
            any(
                not cell["witness_slots_subset_of_q_selected_slots"]
                for group in result["groups"]
                for cell in group["cells"]
            )
        )


class PairAndNegativeGateTests(unittest.TestCase):
    @staticmethod
    def _pair_log(arm: str, *, physical: str, competition: str) -> dict[str, Any]:
        return {
            "run_id": f"F00-R00-{physical}-{competition}-{arm}",
            "slot": 0,
            "tape_index": 0,
            "physical_block": physical,
            "competition_block": competition,
            "arm": arm,
        }

    def test_cross_physical_and_competition_pairs_fail_at_fixture(self) -> None:
        left = self._pair_log("QREQ-ON", physical=PHYSICAL_BLOCKS[0], competition=COMPETITION_BLOCKS[0])
        right = self._pair_log("QREQ-OFF", physical=PHYSICAL_BLOCKS[1], competition=COMPETITION_BLOCKS[0])
        row, terminal = _pair_base("CF-14Q-request", left, right, {})
        self.assertTrue(terminal)
        self.assertEqual(row["earliest_difference"]["code"], "CROSS-BLOCK-PAIR")
        right = self._pair_log("QREQ-OFF", physical=PHYSICAL_BLOCKS[0], competition=COMPETITION_BLOCKS[1])
        row, terminal = _pair_base("CF-14Q-request", left, right, {})
        self.assertTrue(terminal)
        self.assertEqual(row["earliest_difference"]["path"], "$.competition_block")

    @staticmethod
    def _negative_fixture() -> tuple[list[dict[str, Any]], dict[str, Any]]:
        logs = []
        for run_id in E4_IDS:
            stage = E4_EXPECTED_STAGES[run_id]
            logs.append(
                {
                    "batch": E4_BATCH,
                    "protocol_batch": BATCH_ID,
                    "run_id": run_id,
                    "status": "REJECTED",
                    "injection": {
                        "id": run_id,
                        "expected_boundary": "earliest_contract",
                        "attempted_input": E4_ATTEMPTED_INPUTS[run_id],
                    },
                    "expected_code": E4_EXPECTED_CODES[run_id],
                    "caught_violation": {
                        "code": E4_EXPECTED_CODES[run_id],
                        "stage": stage,
                        "message": "synthetic intercepted violation",
                        "evidence": {"synthetic": True},
                    },
                    "trajectory_hash": "0" * 64,
                    "hard_account": {},
                    "anchors": {"stopped_at": stage},
                    "events": [],
                    "candidates": [],
                    "attempts": [],
                    "settlements": [],
                    "verdict": "PASS",
                }
            )
        manifest = {
            "batch_id": "DH-PILOT-03-E4-v1",
            "protocol_batch": BATCH_ID,
            "experiment_root": "experiments/mcsk_v0_pilot_03",
            "overwrite_policy": "refuse",
            "expected_logs": [
                {"run_id": run_id, "log_path": f"raw/E4-NEGATIVE-GATES/{run_id}.json"}
                for run_id in E4_IDS
            ],
            "injections": [
                {"run_id": run_id, "expected": "rejected_at_earliest_contract"}
                for run_id in E4_IDS
            ],
            "expected_outcomes": {
                run_id: {"code": E4_EXPECTED_CODES[run_id], "stage": E4_EXPECTED_STAGES[run_id]}
                for run_id in E4_IDS
            },
        }
        return logs, manifest

    def test_all_18_synthetic_negative_gates_are_rebuilt(self) -> None:
        logs, manifest = self._negative_fixture()
        rows = audit_negative_logs(logs, manifest)
        self.assertEqual(len(rows), 18)
        self.assertTrue(all(row["verdict"] == "PASS" for row in rows))

    def test_negative_code_and_manifest_outcome_tampering_is_rejected(self) -> None:
        logs, manifest = self._negative_fixture()
        logs[0]["caught_violation"]["code"] = "WRONG"
        with self.assertRaises(AuditFailure):
            audit_negative_logs(logs, manifest)
        logs, manifest = self._negative_fixture()
        tampered = copy.deepcopy(manifest)
        tampered["expected_outcomes"][E4_IDS[-1]]["stage"] = "selection"
        with self.assertRaises(AuditFailure):
            audit_negative_logs(logs, tampered)


class IsolationTests(unittest.TestCase):
    def test_report_labels_bind_exact_values_not_loose_literals(self) -> None:
        correct = (
            "| 归档完成判定 | PASS |\n"
            "| 机制判定 | INCONCLUSIVE |\n"
            "| 限制归因 | ORDINARY_CANDIDATE_COMPETITION |\n"
        )
        self.assertTrue(_report_value_bound(correct, ("归档完成判定", "archive_completion_verdict"), "PASS"))
        self.assertTrue(_report_value_bound(correct, ("机制判定", "mechanism_verdict"), "INCONCLUSIVE"))
        self.assertTrue(_report_value_bound(correct, ("限制归因", "limitation_attribution"), "ORDINARY_CANDIDATE_COMPETITION"))
        swapped = (
            "| 归档完成判定 | INCONCLUSIVE |\n"
            "| 机制判定 | PASS |\n"
            "historical literals: PASS INCONCLUSIVE\n"
        )
        self.assertFalse(_report_value_bound(swapped, ("归档完成判定",), "PASS"))
        self.assertFalse(_report_value_bound(swapped, ("机制判定",), "INCONCLUSIVE"))
        self.assertFalse(_report_value_bound("归档完成判定\nPASS\n", ("归档完成判定",), "PASS"))

    def test_auditor_and_e5_tools_never_import_formal_producers(self) -> None:
        paths = list((EXPERIMENT_ROOT / "auditor").glob("*.py")) + [
            EXPERIMENT_ROOT / "tools" / name
            for name in ("audit_formation.py", "audit_results.py", "e5_integrity.py", "verify_archive.py")
        ]
        forbidden = {"mcsk_v0_pilot_03", "batch", "engine", "negative", "protocol", "run_batch"}
        violations: list[str] = []
        for path in paths:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="strict"), filename=str(path))
            for node in ast.walk(tree):
                modules: list[str] = []
                if isinstance(node, ast.Import):
                    modules.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    modules.append(node.module)
                for module in modules:
                    parts = set(module.split("."))
                    if forbidden & parts:
                        violations.append(f"{path.name}:{node.lineno}:{module}")
        self.assertEqual(violations, [])

    def test_tests_are_synthetic_and_do_not_open_formal_raw_roots(self) -> None:
        text = Path(__file__).read_text(encoding="utf-8", errors="strict")
        self.assertNotIn("raw/" + "DH-PILOT-03-F", text)
        self.assertNotIn("raw/" + "DH-PILOT-03-R", text)
        self.assertNotIn("from " + "mcsk_v0_pilot_03", text)

    def test_formal_entrypoints_bootstrap_before_lazy_auditor_import(self) -> None:
        for name, bootstrap_call in (
            ("audit_results.py", "bootstrap_manifest(manifest_path)"),
            ("audit_formation.py", "_minimal_bootstrap(manifest_path)"),
            ("verify_archive.py", "_minimal_bootstrap(manifest_path)"),
        ):
            text = (EXPERIMENT_ROOT / "tools" / name).read_text(encoding="utf-8", errors="strict")
            self.assertLess(text.index(bootstrap_call), text.index('importlib.import_module("auditor'))


if __name__ == "__main__":
    unittest.main()
