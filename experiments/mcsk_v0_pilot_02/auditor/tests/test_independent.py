from __future__ import annotations

import ast
import copy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from auditor.artifacts import (
    _archive_completion_verdict,
    _earliest_limiting_point,
    _formation_mechanism_layer,
    _mechanism_verdict,
    _stage_outcome,
    build_candidate_ledger,
    build_propagation_coverage,
)

from auditor.independent import (
    ACCEPTANCE_CONTRACT,
    BATCH_ID,
    COMPARISON_EDGE_SPECS,
    E4_ATTEMPTED_INPUTS,
    E4_EXPECTED_CODES,
    E4_EXPECTED_STAGES,
    E4_IDS,
    FROZEN_INITIAL_HARD_ACCOUNT,
    PHYSICAL_BLOCKS,
    PROPAGATION_FAMILY_SPECS,
    REQUIRED_READING_NON_R7,
    V1_REUSE_CONTRACT,
    AuditFailure,
    _cue_events,
    _event_prefix_before_selection,
    _event_rows,
    _expected_continuation_time_kinds,
    _formation_identity_projection,
    _pair_base,
    _stage_differences,
    _t3_channel_inventory,
    _validate_candidates,
    _validate_continuation_time_kinds,
    _validate_elapsed_interval_sources,
    _validate_execution_reconstruction,
    _validate_recall_arm,
    _validate_propagation_acceptance_contract,
    _verify_f_only_recovery_state,
    _verify_v1_reuse_field_map,
    _validate_t3_channel_inventory,
    audit_negative_logs,
    derive_f_master,
    derive_formation,
    derive_r_master,
    eligibility_allows,
    exact_formation_distribution_region,
    load_strict_json,
    sha256_uint64,
)


def _event(
    event_id: str,
    *,
    time: str,
    kind: str,
    actor=None,
    parents=None,
    details=None,
    visible=None,
    delta=None,
    provenance="physical",
    authorized=False,
):
    return {
        "event_id": event_id,
        "time": time,
        "kind": kind,
        "actor": actor,
        "parent_ids": list(parents or []),
        "details": dict(details or {}),
        "world_delta": copy.deepcopy(delta or {}),
        "visible_to": list(visible or []),
        "provenance_class": provenance,
        "world_mutation_authorized": authorized,
    }


def _fixture(event_id="E0001"):
    return _event(
        event_id,
        time="T0",
        kind="fixture_initial_state",
        delta={"initial_hard_account": FROZEN_INITIAL_HARD_ACCOUNT},
        provenance="fixture",
        authorized=True,
    )


def _t3_body_prefix(*, include_decoy=False):
    rows = [_fixture()]
    if include_decoy:
        rows.append(_event("E0002", time="T0", kind="local_observation", actor="A", details={"delivered_to_A": True}, visible=["A"], provenance="observation"))
    anchor_id = rows[-1]["event_id"]
    interval = _event(
        "E0003",
        time="T3",
        kind="elapsed_interval",
        parents=[anchor_id],
        details={"interval_id": "T2->T3", "from_time": "T2", "to_time": "T3", "duration_units": 1, "physical_process": "ordinary_body_need"},
        visible=["A", "B", "D"],
    )
    gap = _event(
        "E0004",
        time="T3",
        kind="elapsed_body_need",
        actor="B",
        parents=[interval["event_id"]],
        details={"dimension": "water_gap", "amount": 1},
        visible=["B"],
        delta={"body": {"B": {"water_gap": 1}}},
        authorized=True,
    )
    return [*rows, interval, gap]


class StrictJsonTests(unittest.TestCase):
    def test_duplicate_key_and_nonfinite_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            duplicate = Path(directory) / "duplicate.json"
            duplicate.write_text('{"x":1,"x":2}', encoding="utf-8")
            with self.assertRaises(AuditFailure) as caught:
                load_strict_json(duplicate)
            self.assertEqual(caught.exception.code, "JSON-DUPLICATE-KEY")
            nonfinite = Path(directory) / "nan.json"
            nonfinite.write_text('{"x":NaN}', encoding="utf-8")
            with self.assertRaises(AuditFailure) as caught:
                load_strict_json(nonfinite)
            self.assertEqual(caught.exception.code, "JSON-NONFINITE")


class FrozenRandomTests(unittest.TestCase):
    def test_master_derivation_uses_first_big_endian_sha64(self) -> None:
        self.assertEqual(derive_f_master(0), sha256_uint64(BATCH_ID, "F-MASTER", 0))
        self.assertEqual(derive_r_master(3), sha256_uint64(BATCH_ID, "R-MASTER", 3))

    def test_explicit_gate_truth_table(self) -> None:
        self.assertTrue(eligibility_allows("FWD", "FWD", has_mem_only_f4=False))
        self.assertTrue(eligibility_allows("MEM", "MEM", has_mem_only_f4=False))
        self.assertTrue(eligibility_allows("MEM", "FWD", has_mem_only_f4=False))
        self.assertTrue(eligibility_allows("MEM_ONLY", "MEM", has_mem_only_f4=True))
        self.assertFalse(eligibility_allows("MEM_ONLY", "MEM", has_mem_only_f4=False))
        self.assertFalse(eligibility_allows("FWD", "MEM", has_mem_only_f4=True))

    def test_exact_multinomial_region_is_at_least_95_percent(self) -> None:
        region = exact_formation_distribution_region()
        self.assertEqual(region["n"], 16)
        self.assertEqual(region["category_order"], ["NONE", "MEM_ONLY", "FWD"])
        self.assertEqual(region["accepted_tuple_count"], 51)
        self.assertEqual(region["probabilities"]["NONE"]["fraction"], "104976/390625")
        self.assertEqual(region["probabilities"]["MEM_ONLY"]["fraction"], "7602903/31250000")
        self.assertEqual(region["probabilities"]["FWD"]["fraction"], "15249017/31250000")
        coverage_numerator, coverage_denominator = map(int, region["coverage"]["fraction"].split("/"))
        self.assertGreaterEqual(coverage_numerator * 20, coverage_denominator * 19)
        self.assertTrue(all(sum(row) == 16 for row in region["accepted_tuples"]))

    def test_pair_metadata_uses_exact_preregistered_edge_identity(self) -> None:
        left_id = "F00-R00-PB0-MOVE-RELEASE-P-ON"
        right_id = "F00-R00-PB0-MOVE-RELEASE-P-OFF"
        common = {"slot": 0, "tape_index": 0, "physical_block": "PB0-MOVE-RELEASE"}
        row, terminal = _pair_base(
            "CF-14P",
            {**common, "arm": "P-ON", "run_id": left_id},
            {**common, "arm": "P-OFF", "run_id": right_id},
            {left_id: False, right_id: False},
        )
        self.assertTrue(terminal)
        self.assertEqual(row["comparison_id"], "F00-R00-PB0-MOVE-RELEASE-P-ON__P-OFF")
        self.assertEqual(row["unique_variable"], "retained_prospective_fragment_callable")
        self.assertIsNotNone(row["intervention_difference"])

    def test_no_formation_is_valid_evidence_but_inconclusive_mechanism(self) -> None:
        self.assertEqual(
            _formation_mechanism_layer({"eligibility": "NONE"}),
            {
                "validation_verdict": "PASS",
                "mechanism_verdict": "INCONCLUSIVE",
                "mechanism_status": "NO_FORMATION",
            },
        )

    def test_formation_identity_projection_records_visible_hidden_and_absent_sources(self) -> None:
        self.assertEqual(
            _formation_identity_projection({"source_actor": "B"}, {"target_actor": "B"}),
            {"memory_source_actor": "B", "prospective_target_actor": "B"},
        )
        self.assertEqual(
            _formation_identity_projection({"source_actor": "unresolved_actor"}, None),
            {"memory_source_actor": "unresolved_actor", "prospective_target_actor": None},
        )
        self.assertEqual(
            _formation_identity_projection(None, None),
            {"memory_source_actor": None, "prospective_target_actor": None},
        )

    def test_hidden_control_layer_is_not_mislabeled_as_memory_mechanism_pass(self) -> None:
        self.assertEqual(
            _formation_mechanism_layer({"source_arm": "HID", "eligibility": "CONTROL_ONLY", "episode_tick": 2}),
            {
                "validation_verdict": "PASS",
                "mechanism_verdict": "NOT ENTERED",
                "mechanism_status": "CONTROL_ONLY_MEMORY_FORMED",
            },
        )
        self.assertEqual(
            _formation_mechanism_layer({"source_arm": "HID", "eligibility": "CONTROL_ONLY", "episode_tick": None})["mechanism_status"],
            "CONTROL_ONLY_NO_FORMATION",
        )

    def test_comparison_failure_does_not_relabel_complete_archive(self) -> None:
        failure = {"family": "CF-14P", "comparison": "CF-14P", "verdict": "FAIL"}
        result = SimpleNamespace(failures=[failure], comparisons=[failure])
        self.assertEqual(_archive_completion_verdict(result), "PASS")
        self.assertEqual(
            _mechanism_verdict(result, {"distribution_verdict": "PASS"}, {"overall_verdict": "PASS"}),
            "FAIL",
        )

    def test_earliest_limiting_point_is_not_mislabeled_as_failure(self) -> None:
        formation_limit = _earliest_limiting_point(
            SimpleNamespace(failures=[], comparisons=[]),
            {"distribution_verdict": "INCONCLUSIVE", "observed_tuple_NONE_MEM_ONLY_FWD": [16, 0, 0]},
        )
        self.assertEqual((formation_limit["classification"], formation_limit["stage"]), ("INCONCLUSIVE", "formation"))

        no_entry = _earliest_limiting_point(
            SimpleNamespace(
                failures=[],
                comparisons=[{"family": "CF-14G", "comparison": "CF-14G", "verdict": "NOT ENTERED"}],
            ),
            {"distribution_verdict": "PASS"},
        )
        self.assertEqual((no_entry["stage"], no_entry["reason"]), ("R-entry", "required_family_has_no_entered_pair"))

        no_contribution = _earliest_limiting_point(
            SimpleNamespace(
                failures=[],
                comparisons=[
                    {
                        "family": "CF-14G",
                        "comparison": "CF-14G",
                        "comparison_id": "example",
                        "unique_variable": "private_state_representation_fidelity",
                        "verdict": "INCONCLUSIVE",
                        "claims": {"candidate_contribution": "INCONCLUSIVE"},
                    }
                ],
            ),
            {"distribution_verdict": "PASS"},
        )
        self.assertEqual((no_contribution["stage"], no_contribution["reason"]), ("candidate", "entered_comparison_has_no_candidate_contribution"))


class PropagationCoverageTests(unittest.TestCase):
    def _rows(self, *, witness_strata=8, settlement=False, structural_fail=False):
        rows = []
        for spec in PROPAGATION_FAMILY_SPECS.values():
            edge_spec = next(row for row in COMPARISON_EDGE_SPECS if row["edge"] == spec["comparison_edge"])
            stratum_index = 0
            for tape_index in range(4):
                for physical_block in PHYSICAL_BLOCKS:
                    for slot in range(16):
                        witness = stratum_index < witness_strata and slot == 0
                        verdict = "FAIL" if structural_fail and stratum_index == 0 and slot == 0 else "INCONCLUSIVE"
                        rows.append(
                            {
                                "comparison": spec["family"],
                                "comparison_id": f"F{slot:02d}-R{tape_index:02d}-{physical_block}-{spec['comparison_edge']}",
                                "family": spec["family"],
                                "unique_variable": edge_spec["unique_variable"],
                                "arms": [edge_spec["left"], edge_spec["right"]],
                                "left_run_id": f"F{slot:02d}-R{tape_index:02d}-{physical_block}-{edge_spec['left']}",
                                "right_run_id": f"F{slot:02d}-R{tape_index:02d}-{physical_block}-{edge_spec['right']}",
                                "slot": slot,
                                "tape_index": tape_index,
                                "physical_block": physical_block,
                                "verdict": verdict,
                                "stage_contribution": {
                                    "candidate_set_changed": witness,
                                    "selection_changed": witness and not settlement,
                                    "attempt_operation_changed": False,
                                    "settlement_status_changed": witness and settlement,
                                },
                            }
                        )
                    stratum_index += 1
        return rows

    def _coverage(self, **kwargs):
        return build_propagation_coverage(SimpleNamespace(comparisons=self._rows(**kwargs)))

    def test_all_downstream_zero_is_inconclusive(self) -> None:
        coverage = self._coverage(witness_strata=0)
        self.assertEqual(coverage["overall_verdict"], "INCONCLUSIVE")
        self.assertTrue(all(row["family_verdict"] == "INCONCLUSIVE" for row in coverage["families"].values()))

    def test_seven_of_eight_strata_is_inconclusive(self) -> None:
        coverage = self._coverage(witness_strata=7)
        qreq = coverage["families"]["Qreq"]
        self.assertEqual(qreq["stratum_verdict_counts"]["PASS"], 7)
        self.assertEqual(qreq["family_verdict"], "INCONCLUSIVE")

    def test_all_eight_strata_is_pass_and_drives_mechanism(self) -> None:
        coverage = self._coverage(witness_strata=8)
        self.assertEqual(coverage["overall_verdict"], "PASS")
        result = SimpleNamespace(
            failures=[],
            comparisons=[
                {"family": "CF-14G", "comparison": "CF-14G", "verdict": "PASS"},
                {"family": "CF-15R", "comparison": "CF-15R", "verdict": "PASS"},
                {"family": "AB-LABEL-02", "comparison": "AB-LABEL-02", "verdict": "PASS"},
                {"family": "CF-14Q-request", "comparison": "CF-14Q-request", "verdict": "INCONCLUSIVE"},
            ],
        )
        self.assertEqual(_mechanism_verdict(result, {"distribution_verdict": "PASS"}, coverage), "PASS")

    def test_failed_or_abandoned_settlement_status_can_be_witness(self) -> None:
        coverage = self._coverage(witness_strata=8, settlement=True)
        self.assertEqual(coverage["overall_verdict"], "PASS")
        self.assertEqual(coverage["families"]["P"]["settlement_status_witness_count"], 8)

    def test_downstream_witness_uses_attempt_operation_or_settlement_status_only(self) -> None:
        common_candidates = ({"candidates": [{"signature": "left"}]}, {"candidates": [{"signature": "right"}]})
        resource_only = _stage_differences(
            {**common_candidates[0], "attempts": [{"operation": "look", "resources": ["time"]}]},
            {**common_candidates[1], "attempts": [{"operation": "look", "resources": ["route"]}]},
        )
        self.assertTrue(resource_only["attempt_changed"])
        self.assertFalse(resource_only["attempt_operation_changed"])
        operation = _stage_differences(
            {**common_candidates[0], "attempts": [{"operation": "look"}]},
            {**common_candidates[1], "attempts": [{"operation": "move_self"}]},
        )
        self.assertTrue(operation["attempt_operation_changed"])
        settlement = _stage_differences(
            {**common_candidates[0], "settlements": [{"status": "PHYSICAL_FAILURE"}]},
            {**common_candidates[1], "settlements": [{"status": "ABANDONED_BEFORE_ATTEMPT"}]},
        )
        self.assertTrue(settlement["settlement_status_changed"])

    def test_structural_failure_forces_stratum_and_family_fail(self) -> None:
        coverage = self._coverage(witness_strata=8, structural_fail=True)
        self.assertEqual(coverage["families"]["Qreq"]["strata"][0]["verdict"], "FAIL")
        self.assertEqual(coverage["families"]["Qreq"]["family_verdict"], "FAIL")
        self.assertEqual(coverage["overall_verdict"], "FAIL")

    def test_duplicate_slot_and_missing_slot_is_structural_fail(self) -> None:
        rows = self._rows(witness_strata=8)
        target = next(
            row for row in rows
            if row["family"] == "CF-14Q-request"
            and row["tape_index"] == 0
            and row["physical_block"] == PHYSICAL_BLOCKS[0]
            and row["slot"] == 15
        )
        target["slot"] = 0
        target["comparison_id"] = f"F00-R00-{PHYSICAL_BLOCKS[0]}-QREQ-ON__QREQ-OFF"
        coverage = build_propagation_coverage(SimpleNamespace(comparisons=rows))
        stratum = coverage["families"]["Qreq"]["strata"][0]
        self.assertFalse(stratum["exact_16_slot_pair_matrix"])
        self.assertEqual(stratum["verdict"], "FAIL")
        self.assertEqual(coverage["overall_verdict"], "FAIL")

    def test_generic_comparison_metadata_is_structural_fail(self) -> None:
        for field_name in ("comparison", "comparison_id", "unique_variable", "arms", "left_run_id", "right_run_id"):
            with self.subTest(field_name=field_name):
                rows = self._rows(witness_strata=8)
                target = next(row for row in rows if row["family"] == "CF-14Q-request")
                target[field_name] = "generic"
                coverage = build_propagation_coverage(SimpleNamespace(comparisons=rows))
                self.assertEqual(coverage["families"]["Qreq"]["strata"][0]["verdict"], "FAIL")
                self.assertEqual(coverage["overall_verdict"], "FAIL")


class ManifestAcceptanceContractTests(unittest.TestCase):
    def _manifest(self):
        return {
            "acceptance_contract": copy.deepcopy(ACCEPTANCE_CONTRACT),
            "v1_reuse_contract": copy.deepcopy(V1_REUSE_CONTRACT),
            "required_reading_non_r7": copy.deepcopy(REQUIRED_READING_NON_R7),
        }

    def test_exact_acceptance_v1_reuse_and_k5_contract_pass(self) -> None:
        _validate_propagation_acceptance_contract(self._manifest())

    def test_each_adjacent_contract_drift_is_rejected(self) -> None:
        mutations = (
            ("acceptance", lambda row: row["acceptance_contract"]["stopping_and_entry"].update({"no_result_aware_retry": False})),
            ("v1", lambda row: row["v1_reuse_contract"]["unchanged"]["settlement_thresholds"].update({"object_release_completion": 0.19})),
            ("k5", lambda row: row["required_reading_non_r7"][0].update({"included_in_r7_fingerprints": True})),
        )
        for name, mutate in mutations:
            with self.subTest(name=name):
                manifest = self._manifest()
                mutate(manifest)
                with self.assertRaises(AuditFailure):
                    _validate_propagation_acceptance_contract(manifest)

    def test_v1_manifest_field_projection_and_mutation(self) -> None:
        path = Path(__file__).resolve().parents[4] / "experiments/mcsk_v0/frozen/dh-pilot-01-v1.json"
        pilot01 = load_strict_json(path)
        _verify_v1_reuse_field_map(pilot01)
        pilot01["generator_visible"]["candidate_boundary"]["max_parent_sequences"] = 3
        with self.assertRaises(AuditFailure) as caught:
            _verify_v1_reuse_field_map(pilot01)
        self.assertEqual(caught.exception.code, "V1-REUSE-CANDIDATE-MAP")

    def test_final_report_requires_k5_non_r7_link_and_marker(self) -> None:
        from tools import verify_archive

        targets = verify_archive._required_report_targets()
        self.assertIn(verify_archive.K5_NON_R7_READING.as_posix(), targets)
        self.assertIn("K5", verify_archive.REQUIRED_REPORT_FRAGMENTS)


class FormationOnlyCliTests(unittest.TestCase):
    def test_empirical_inconclusive_keeps_zero_exit_when_archive_is_valid(self) -> None:
        from auditor import audit_formation as command

        result = {
            "status": "PASS",
            "mode": "F_ONLY_READ_ONLY",
            "archive_validation_verdict": "PASS",
            "empirical_verdict": "INCONCLUSIVE",
        }
        with mock.patch.object(command, "audit_formation_archive", return_value=result), mock.patch.object(command, "_print_json") as printer:
            exit_code = command.main([])
        self.assertEqual(exit_code, 0)
        printer.assert_called_once_with(result)

    def test_empty_batch_and_freeze_recovery_remnants_are_rejected(self) -> None:
        remnants = (
            (".staging", True),
            (".batch-locks", True),
            ("frozen/.dh-pilot-02-freeze.transaction.json", False),
            ("frozen/.dh-pilot-02-freeze-synthetic", True),
        )
        for relative, directory in remnants:
            with self.subTest(relative=relative), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                if directory:
                    path.mkdir()
                else:
                    path.write_text("{}\n", encoding="utf-8")
                with self.assertRaises(AuditFailure) as caught:
                    _verify_f_only_recovery_state(root)
                self.assertEqual(caught.exception.code, "F-ONLY-RECOVERY-STATE")


class ElapsedIntervalTests(unittest.TestCase):
    def _valid_events(self):
        anchors = (("T1", "T0", "A", "w0"), ("T2", "T1", "D", "r2"), ("T3", "T2", "D", "r4"))
        rows = []
        next_id = 1
        for to_time, from_time, actor, object_id in anchors:
            consume_id = f"E{next_id:04d}"
            rows.append(_event(consume_id, time=from_time, kind="consume_object", actor=actor, details={"object_id": object_id}))
            next_id += 1
            interval_id = f"E{next_id:04d}"
            rows.append(
                _event(
                    interval_id,
                    time=to_time,
                    kind="elapsed_interval",
                    parents=[consume_id],
                    details={"interval_id": f"{from_time}->{to_time}", "from_time": from_time, "to_time": to_time, "duration_units": 1, "physical_process": "ordinary_body_need"},
                    visible=["A", "B", "D"],
                )
            )
            next_id += 1
            rows.append(_event(f"E{next_id:04d}", time=to_time, kind="elapsed_body_need", actor="A", parents=[interval_id], details={"dimension": "water_gap", "amount": 1}))
            next_id += 1
        return rows

    def test_exact_nonmutating_elapsed_chain_passes(self) -> None:
        _validate_elapsed_interval_sources(self._valid_events())

    def test_body_gap_without_same_tick_interval_is_rejected(self) -> None:
        rows = self._valid_events()
        rows[2]["parent_ids"] = [rows[0]["event_id"]]
        with self.assertRaises(AuditFailure) as caught:
            _validate_elapsed_interval_sources(rows)
        self.assertEqual(caught.exception.code, "BODY-ELAPSED-SOURCE")


class CueBoundaryTests(unittest.TestCase):
    def test_t0_local_observation_is_not_counted_as_t3_clue(self) -> None:
        rows = _t3_body_prefix(include_decoy=True)
        source = _event("E0005", time="T3", kind="physical_body_and_container_trace_exists", actor="B", parents=["E0004"], details={"body_dimension": "water_gap", "empty_container": "vessel_B"}, visible=["B"])
        delivered = _event("E0006", time="T3", kind="local_observation", actor="A", parents=["E0005"], details={"delivered_to_A": True, "occlusion": None}, visible=["A"], provenance="observation")
        interpretation = _event("E0007", time="T3", kind="individual_interpretation", actor="A", parents=["E0006"], details={"tentative": True, "observed": ["B_body_water_gap_sign", "vessel_B_empty"]}, provenance="cognition")
        found, occluded, interpretations = _cue_events({"events": [*rows, source, delivered, interpretation]}, "clue")
        self.assertEqual([row["event_id"] for row in found], ["E0006"])
        self.assertEqual(occluded, [])
        self.assertEqual([row["event_id"] for row in interpretations], ["E0007"])

    def test_request_requires_exact_t3_physical_signal_parent(self) -> None:
        rows = _t3_body_prefix()
        source = _event("E0005", time="T3", kind="physical_signal_emitted", actor="B", parents=["E0004"], details={"form": ["voice", "point_empty_vessel", "point_water", "future_move_gesture"]}, visible=["B"])
        delivered = _event("E0006", time="T3", kind="received_trace", actor="A", parents=["E0005"], details={"delivered_to_A": True, "occlusion": None}, visible=["A"], provenance="observation")
        interpretation = _event("E0007", time="T3", kind="individual_interpretation", actor="A", parents=["E0006"], details={"tentative": True, "referents": ["B", "vessel_B", "water_portion", "future_object_move"]}, provenance="cognition")
        found, _, _ = _cue_events({"events": [*rows, source, delivered, interpretation]}, "request")
        self.assertEqual([row["event_id"] for row in found], ["E0006"])

        forged = copy.deepcopy([*rows, source, delivered, interpretation])
        forged[-3]["parent_ids"] = ["E0003"]
        with self.assertRaises(AuditFailure) as caught:
            _cue_events({"events": forged}, "request")
        self.assertEqual(caught.exception.code, "Q-REQUEST-SOURCE-SHAPE")

    def test_clue_rejects_vessel_mutation_in_source_prefix(self) -> None:
        rows = _t3_body_prefix()
        moved = _event("E0005", time="T3", kind="object_move", actor="B", parents=["E0004"], details={"object_id": "vessel_B", "source": "B-holding", "destination": "junction"}, delta={"object": {"vessel_B": {"location": "junction"}}}, authorized=True)
        source = _event("E0006", time="T3", kind="physical_body_and_container_trace_exists", actor="B", parents=["E0004"], details={"body_dimension": "water_gap", "empty_container": "vessel_B"}, visible=["B"])
        delivered = _event("E0007", time="T3", kind="local_observation", actor="A", parents=["E0006"], details={"delivered_to_A": True, "occlusion": None}, visible=["A"], provenance="observation")
        interpretation = _event("E0008", time="T3", kind="individual_interpretation", actor="A", parents=["E0007"], details={"tentative": True, "observed": ["B_body_water_gap_sign", "vessel_B_empty"]}, provenance="cognition")
        with self.assertRaises(AuditFailure) as caught:
            _cue_events({"events": [*rows, moved, source, delivered, interpretation]}, "clue")
        self.assertEqual(caught.exception.code, "Q-CLUE-VESSEL-PREFIX")


class FrozenLedgerTests(unittest.TestCase):
    def test_initial_fixture_is_not_self_reported(self) -> None:
        _event_rows({"events": [_fixture()]})
        forged = _fixture()
        forged["world_delta"]["initial_hard_account"]["population"]["people"]["A"]["location"] = "forged"
        with self.assertRaises(AuditFailure) as caught:
            _event_rows({"events": [forged]})
        self.assertEqual(caught.exception.code, "FIXTURE-INITIAL-LEDGER")


class ChannelPurityTests(unittest.TestCase):
    def _recall_fixture(self):
        episode = {"state_id": "MEM-1", "kind": "episodic_memory", "status": "retained"}
        formation = _event("E0009", time="F1", kind="episodic_memory_formed", actor="A", provenance="cognition")
        route = _event("E0010", time="T3", kind="barrier_removed", parents=["E0009"], details={"route": "A-junction-B", "channel": "visual-acoustic", "open": True}, authorized=True)
        supply = _event("E0011", time="T3", kind="local_cistern_supply_available", parents=["E0010"], details={"portions": ["s1", "s2", "s3"], "destination": "A-holding"}, visible=["A"])
        transfer = _event("E0012", time="T3", kind="sourced_local_supply_transfer", actor="A", parents=["E0011"], details={"object_id": "s3", "source": "cistern", "destination": "A-holding"}, visible=["A"], delta={"object": {"s3": {"location": "A-holding"}}}, authorized=True)
        trace = _event(
            "E0013",
            time="T3",
            kind="ordinary_water_motion_trace_exists",
            parents=["E0012"],
            details={"trace": "ordinary_water_surface_motion", "source_object": "s3", "social_referent": None, "request_present": False, "current_B_clue_present": False},
        )
        observed = _event("E0014", time="T3", kind="ordinary_water_motion_observed", actor="A", parents=["E0013"], details={"delivered_to_A": True, "trace": "ordinary_water_surface_motion", "overlap_dimensions": ["object_motion", "water_surface_motion"]}, visible=["A"], provenance="observation")
        recalled = _event("E0015", time="T3", kind="episodic_memory_recalled", actor="A", parents=["E0009", "E0014"], details={"memory_state_id": "MEM-1", "overlap_dimensions": ["object_motion", "water_surface_motion"], "created_prospective_fragment": False}, provenance="cognition")
        events = [formation, route, supply, transfer, trace, observed, recalled]
        log = {
            "run_id": "SYNTHETIC-R-CUE",
            "arm": "R-CUE",
            "cue": "recall_on",
            "events": events,
            "start_private_state": {"episodes": [episode], "prospective_fragments": [], "transitions": []},
            "recall": {"ordinary_trace_event_id": "E0013", "acquisition_event_id": "E0014", "recall_event_id": "E0015", "memory_state_id": "MEM-1", "occurred": True},
            "candidates": [],
        }
        return log, {"episode_event_id": "E0009"}

    def test_exact_generic_cf15_chain_passes_and_social_flag_fails(self) -> None:
        log, formation = self._recall_fixture()
        result = _validate_recall_arm(log, formation, log["events"])
        self.assertTrue(result["occurred"])
        _validate_t3_channel_inventory(log, log["events"])
        forged = copy.deepcopy(log)
        next(row for row in forged["events"] if row["kind"] == "ordinary_water_motion_trace_exists")["details"]["request_present"] = True
        with self.assertRaises(AuditFailure) as caught:
            _validate_recall_arm(forged, formation, forged["events"])
        self.assertEqual(caught.exception.code, "R-RECALL-TRACE-SOURCE")

    def test_recall_rejects_cross_request_at_t3_substep(self) -> None:
        log, _ = self._recall_fixture()
        forged = copy.deepcopy(log)
        forged["events"].append(_event("E0016", time="T3.D1", kind="physical_signal_emitted", actor="B", parents=["E0015"], details={"form": ["voice"]}, visible=["B"]))
        with self.assertRaises(AuditFailure) as caught:
            _validate_t3_channel_inventory(forged, forged["events"])
        self.assertEqual(caught.exception.code, "R-CHANNEL-INVENTORY")

    def test_none_channel_rejects_current_clue_source(self) -> None:
        clue = _event("E0001", time="T3", kind="physical_body_and_container_trace_exists", actor="B", details={"body_dimension": "water_gap", "empty_container": "vessel_B"}, visible=["B"])
        self.assertTrue(_t3_channel_inventory([clue])["clue_sources"])
        with self.assertRaises(AuditFailure) as caught:
            _validate_t3_channel_inventory({"run_id": "SYNTHETIC-P", "cue": "none", "events": [clue]}, [clue])
        self.assertEqual(caught.exception.code, "R-CHANNEL-INVENTORY")


class LayeredOutcomeTests(unittest.TestCase):
    def test_formation_and_recall_are_independent_from_candidate_classification(self) -> None:
        mem = {"episode_tick": 2, "prospective_tick": None}
        start = {"episodes": [{"state_id": "MEM-001"}], "prospective_fragments": [], "transitions": []}
        outcome = _stage_outcome({"family": "CF-15R", "start_private_state": start, "events": [{"kind": "episodic_memory_recalled"}], "candidates": [], "attempts": [], "settlements": []}, True, mem)
        self.assertEqual(outcome["formation"], "MEMORY_ONLY_FORMED")
        self.assertEqual(outcome["recall"], "RECALLED")
        self.assertEqual(outcome["classification"], "NO_RELEVANT_CANDIDATE")
        no_recall = _stage_outcome({"family": "CF-15R", "start_private_state": start, "events": [], "candidates": []}, True, mem)
        self.assertEqual(no_recall["recall"], "NO_RECALL")
        not_applicable = _stage_outcome({"family": "CF-14Q-request", "start_private_state": start, "events": [], "candidates": []}, True, mem)
        self.assertEqual(not_applicable["recall"], "NOT_APPLICABLE")
        not_entered = _stage_outcome({"events": [], "candidates": []}, False, {"episode_tick": None, "prospective_tick": None})
        self.assertEqual((not_entered["formation"], not_entered["recall"], not_entered["classification"]), ("NO_FORMATION", "NOT_ENTERED", "NOT_ENTERED"))

    def test_real_derived_mem_only_checkpoint_drives_cf15_recall_layers(self) -> None:
        from mcsk_v0_pilot_02.engine import run_formation
        from tests.common import GENERATOR, f_conditions

        conditions = f_conditions(episode=0.0, prospective=0.99)
        log = run_formation(
            run_id="F00-VIS",
            slot=0,
            seed=1,
            source_arm="VIS",
            conditions=conditions,
            generator_config=GENERATOR,
        )
        with mock.patch("auditor.independent.derive_f_master", return_value=1), mock.patch(
            "auditor.independent.f_random_conditions",
            return_value=conditions,
        ):
            derived = derive_formation(log)
        checkpoint_state = log["mem_only_checkpoint"]["private_state"]
        cue = _stage_outcome(
            {"family": "CF-15R", "start_private_state": checkpoint_state, "events": [{"kind": "episodic_memory_recalled"}], "candidates": []},
            True,
            derived,
        )
        occulted = _stage_outcome(
            {"family": "CF-15R", "start_private_state": checkpoint_state, "events": [], "candidates": []},
            True,
            derived,
        )
        self.assertEqual((cue["formation"], cue["recall"]), ("MEMORY_ONLY_FORMED", "RECALLED"))
        self.assertEqual((occulted["formation"], occulted["recall"]), ("MEMORY_ONLY_FORMED", "NO_RECALL"))

    def test_entered_hidden_reference_checkpoint_uses_actual_start_state(self) -> None:
        hidden_start = {
            "episodes": [{"state_id": "MEM-HID", "source_actor": "unresolved_actor"}],
            "prospective_fragments": [],
            "transitions": [],
        }
        outcome = _stage_outcome(
            {"family": "CF-14M-request", "start_private_state": hidden_start, "events": [], "candidates": []},
            True,
            {"episode_tick": None, "prospective_tick": None},
        )
        self.assertEqual(outcome["formation"], "MEMORY_ONLY_FORMED")
        self.assertEqual(outcome["recall"], "NOT_APPLICABLE")

    def test_candidate_ledger_stage_counts_and_order_are_deterministic(self) -> None:
        logs = [
            {"run_id": "R-Z", "slot": 0, "source_arm": "VIS", "family": "CF-15R", "start_private_state": {"episodes": [], "prospective_fragments": [], "transitions": []}, "events": [], "candidates": [], "attempts": [], "settlements": []},
            {"run_id": "R-A", "slot": 0, "source_arm": "VIS", "family": "CF-15R", "start_private_state": {"episodes": [{"state_id": "MEM-1"}], "prospective_fragments": [], "transitions": []}, "events": [{"kind": "episodic_memory_recalled"}], "candidates": [], "attempts": [], "settlements": []},
        ]
        formation = {"F00-VIS": {"episode_tick": 1, "prospective_tick": None}}
        admissions = {"R-Z": False, "R-A": True}
        first = build_candidate_ledger(SimpleNamespace(r_logs=logs, formation=formation, derived_admission=admissions))
        second = build_candidate_ledger(SimpleNamespace(r_logs=list(reversed(logs)), formation=formation, derived_admission=admissions))
        self.assertEqual(first, second)
        self.assertEqual([row["run_id"] for row in first["stage_outcomes"]], ["R-A", "R-Z"])
        self.assertEqual(first["stage_counts"]["recall"], {"NOT_ENTERED": 1, "RECALLED": 1})


class CandidateSelectionTests(unittest.TestCase):
    def _fixture(self):
        affordance = _event("E0001", time="T3", kind="local_affordance_observation", actor="A", visible=["A"], provenance="observation")
        maintenance_observation = _event("E0002", time="T3", kind="local_observation", actor="A", details={"observed": "A_shelter_joint", "focused_condition": "not_yet_inspected"}, visible=["A"], provenance="observation")
        nearby_observation = _event("E0003", time="T3", kind="local_observation", actor="A", details={"observed": "D_nearby_in_peripheral_view", "focused_body_check": False}, visible=["A"], provenance="observation")
        common = {"parent_kinds": ["observation", "known_fragment"], "parent_sequence": ["attend", "look"], "local_change_count": 1, "primitives": ["attend", "look"], "decision_boundary": 1, "source_cutoff_event_id": "E0003"}
        first = {**common, "candidate_id": "C-M1", "signature": "inspect-A-shelter-joint", "category": "maintenance", "parent_ids": ["E0002", "HIST-INSPECT"], "local_change": "substitute_structure_segment", "tension": "routine_shelter_uncertainty", "affordances": ["A-shelter-visible", "time-unit"], "expected_observable": "surface_joint_condition_seen", "affordance_event_ids": ["E0001", "E0002"], "tension_source_id": "E0002", "selected": True, "attention_rank": 1, "attention_draw": 0.1}
        second = {**common, "candidate_id": "C-D1", "signature": "remain-near-D-and-attend", "category": "care", "parent_ids": ["E0003", "HIST-INSPECT"], "local_change": "substitute_nearby_actor_D", "tension": "dependent_is_nearby", "affordances": ["D-visible", "same-location", "time-unit"], "expected_observable": "new_local_view_of_D", "affordance_event_ids": ["E0001", "E0003"], "tension_source_id": "E0003", "selected": False, "attention_rank": 2, "attention_draw": 0.2}
        selected_event = _event("E0004", time="T3.D1", kind="candidate_selected", actor="A", parents=["E0002"], details={"candidate_id": "C-M1", "signature": "inspect-A-shelter-joint", "private_parent_ids": [], "unselected": ["remain-near-D-and-attend"]}, provenance="decision")
        log = {"run_id": "SYNTHETIC", "cue": "none", "fragment_callable": True, "physical_block_config": {"loaded_object_motion_feasible": True}, "random_conditions": {"attention.maintenance": 0.1, "attention.care": 0.2, "attention.b_related": 0.3}, "candidates": [first, second], "selected_signature": "inspect-A-shelter-joint", "attempts": [], "settlements": []}
        return log, [affordance, maintenance_observation, nearby_observation, selected_event]

    def test_selection_is_rebuilt_from_draw_then_signature(self) -> None:
        log, events = self._fixture()
        _validate_candidates(log, events, {"episodes": [], "prospective_fragments": [], "transitions": []})
        log["candidates"][0]["attention_rank"] = 2
        with self.assertRaises(AuditFailure) as caught:
            _validate_candidates(log, events, {"episodes": [], "prospective_fragments": [], "transitions": []})
        self.assertIn(caught.exception.code, {"CANDIDATE-SET-RECONSTRUCTION", "SELECTION-RECONSTRUCTION"})

        deleted, deleted_events = self._fixture()
        deleted["candidates"].pop()
        with self.assertRaises(AuditFailure) as caught:
            _validate_candidates(deleted, deleted_events, {"episodes": [], "prospective_fragments": [], "transitions": []})
        self.assertIn(caught.exception.code, {"CANDIDATE-SET-RECONSTRUCTION", "SEARCH-CANDIDATE-BOUND"})


class ExecutionReconstructionTests(unittest.TestCase):
    def _alternative_fixture(self):
        log, events = CandidateSelectionTests()._fixture()
        log["random_conditions"].update({"late_dependent_interrupt": 0.9, "signal_reply_completion": 0.9, "route_attempt_completion": 0.9, "object_release_completion": 0.9})
        allocation_details = {"time": "T3.D1", "actor": "A", "activity": "inspect-A-shelter-joint"}
        allocation = _event("E0005", time="T3.D1", kind="time_allocation", actor="A", parents=["E0004"], details=allocation_details, visible=["A"], delta={"time_allocation": allocation_details}, authorized=True)
        boundary2 = _event("E0006", time="T3.D2", kind="decision_boundary_closed", actor="A", parents=["E0005"], details={"boundary": 2, "reason": "frozen_time_used_or_followup_complete"}, provenance="decision")
        boundary3 = _event("E0007", time="T3.D3", kind="decision_boundary_closed", actor="A", parents=["E0006"], details={"boundary": 3, "reason": "frozen_time_used_or_followup_complete"}, provenance="decision")
        log.update(
            {
                "attempts": [{"attempt_id": "A-T3-001", "candidate_id": "C-M1", "operation": "inspect-A-shelter-joint", "resources": ["one_time_unit"], "status": "COMPLETED"}],
                "settlements": [{"attempt_id": "A-T3-001", "status": "SUCCESS", "cause_event_id": "E0005"}],
                "execution_stage": "ALTERNATIVE_SELECTED",
                "required_gate": "MEM",
                "source_checkpoint_eligibility": "MEM",
                "stage_outcome": {"formation": "MEM", "recall": "NOT_APPLICABLE", "candidate": "GENERATED", "selection": "SELECTED", "attempt": "COMPLETED", "settlement": "SUCCESS"},
                "b_related_stage_outcome": {"candidate": "NO_CANDIDATE", "selection": "NOT_SELECTED", "attempt": "NOT_ATTEMPTED", "settlement": "NOT_SETTLED"},
            }
        )
        return log, [*events, allocation, boundary2, boundary3]

    def test_exact_alternative_branch_passes(self) -> None:
        log, events = self._alternative_fixture()
        result = _validate_execution_reconstruction(log, events)
        self.assertEqual(result["execution_stage"], "ALTERNATIVE_SELECTED")

    def test_downstream_self_reports_cannot_be_rewritten(self) -> None:
        mutations = {
            "attempt-operation": lambda log: log["attempts"][0].update(operation="forged"),
            "attempt-resources": lambda log: log["attempts"][0].update(resources=["forged"]),
            "extra-attempt": lambda log: log["attempts"].append(copy.deepcopy(log["attempts"][0])),
            "settlement-status": lambda log: log["settlements"][0].update(status="PHYSICAL_FAILURE"),
            "settlement-cause": lambda log: log["settlements"][0].update(cause_event_id="E0001"),
            "duplicate-settlement": lambda log: log["settlements"].append(copy.deepcopy(log["settlements"][0])),
            "top-stage": lambda log: log["stage_outcome"].update(attempt="FAILED"),
            "b-stage": lambda log: log["b_related_stage_outcome"].update(candidate="GENERATED"),
        }
        for name, mutate in mutations.items():
            with self.subTest(name=name):
                log, events = self._alternative_fixture()
                mutate(log)
                with self.assertRaises(AuditFailure) as caught:
                    _validate_execution_reconstruction(log, events)
                self.assertIn(caught.exception.code, {"ATTEMPT-RECONSTRUCTION", "SETTLEMENT-RECONSTRUCTION", "STAGE-OUTCOME-RECONSTRUCTION", "B-STAGE-OUTCOME-RECONSTRUCTION"})


class ContinuationClosureTests(unittest.TestCase):
    def _continuation(self):
        log = {"run_id": "SYNTHETIC-P-ON", "physical_block": "PB0-MOVE-RELEASE", "cue": "none"}
        rows = [{"event_id": f"E{index:04d}", "time": time, "kind": kind} for index, (time, kind) in enumerate(_expected_continuation_time_kinds(log), start=1)]
        return log, rows

    def test_extra_registered_observation_and_incident_are_rejected(self) -> None:
        log, rows = self._continuation()
        _validate_continuation_time_kinds(log, rows)
        extras = (
            {"event_id": "E9001", "time": "T3", "kind": "local_observation"},
            {"event_id": "E9002", "time": "T3", "kind": "physical_incident"},
        )
        for extra in extras:
            with self.subTest(kind=extra["kind"]):
                forged = [*rows[:-1], extra, rows[-1]]
                with self.assertRaises(AuditFailure) as caught:
                    _validate_continuation_time_kinds(log, forged)
                self.assertEqual(caught.exception.code, "R-CONTINUATION-SEQUENCE")

    def test_pair_prefix_projection_exposes_one_arm_insertion(self) -> None:
        _log, rows = self._continuation()
        selection = {"event_id": "E9999", "time": "T3.D1", "kind": "candidate_selected"}
        left = {"events": [*rows, selection]}
        right = {"events": [*rows[:-1], {"event_id": "E9001", "time": "T3", "kind": "local_observation"}, rows[-1], selection]}
        self.assertNotEqual(_event_prefix_before_selection(left), _event_prefix_before_selection(right))


class NegativeGateTests(unittest.TestCase):
    def test_all_18_structured_injections_are_reconstructed(self) -> None:
        logs = []
        for run_id in E4_IDS:
            stage = E4_EXPECTED_STAGES[run_id]
            logs.append({"batch": "DH-PILOT-02-E4", "protocol_batch": BATCH_ID, "run_id": run_id, "status": "REJECTED", "injection": {"id": run_id, "expected_boundary": "earliest_contract", "attempted_input": E4_ATTEMPTED_INPUTS[run_id]}, "expected_code": E4_EXPECTED_CODES[run_id], "caught_violation": {"code": E4_EXPECTED_CODES[run_id], "stage": stage, "message": "synthetic caught violation", "evidence": {}}, "trajectory_hash": "0" * 64, "hard_account": {}, "anchors": {"stopped_at": stage}, "events": [], "candidates": [], "attempts": [], "settlements": [], "verdict": "PASS"})
        negative_manifest = {"batch_id": "DH-PILOT-02-E4-v1", "protocol_batch": BATCH_ID, "experiment_root": "experiments/mcsk_v0_pilot_02", "overwrite_policy": "refuse", "expected_logs": [{"run_id": run_id, "log_path": f"raw/E4-NEGATIVE-GATES/{run_id}.json"} for run_id in E4_IDS], "injections": [{"run_id": run_id, "expected": "rejected_at_earliest_contract"} for run_id in E4_IDS], "expected_outcomes": {run_id: {"code": E4_EXPECTED_CODES[run_id], "stage": E4_EXPECTED_STAGES[run_id]} for run_id in E4_IDS}}
        self.assertEqual(len(audit_negative_logs(logs, negative_manifest)), 18)


class ImportIsolationTests(unittest.TestCase):
    def test_auditor_has_no_runtime_import(self) -> None:
        root = Path(__file__).resolve().parents[1]
        forbidden = {"mcsk_v0_pilot_02", "batch", "engine", "negative", "protocol"}
        violations = []
        for path in root.glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    violations.extend((path.name, alias.name) for alias in node.names if alias.name.split(".")[0] in forbidden)
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and (node.module or "").split(".")[0] in forbidden:
                    violations.append((path.name, node.module))
        self.assertEqual(violations, [])


if __name__ == "__main__":
    unittest.main()
