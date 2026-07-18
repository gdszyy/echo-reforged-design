from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import protocol  # noqa: E402


class ProtocolEnumerationTests(unittest.TestCase):
    def test_sha_master_derivation_is_deterministic_and_slot_only(self) -> None:
        self.assertEqual(protocol.derive_master("F", 0), protocol.derive_master("F", 0))
        self.assertNotEqual(protocol.derive_master("F", 0), protocol.derive_master("F", 1))
        self.assertNotEqual(protocol.derive_master("F", 0), protocol.derive_master("R", 0))
        with self.assertRaises(ValueError):
            protocol.derive_master("R", protocol.R_TAPE_COUNT)

    def test_exact_counts_are_enumerator_outputs(self) -> None:
        counts = protocol.derived_counts()
        self.assertEqual(64, counts["planned_f_conditions"])
        self.assertEqual(15_360, counts["planned_r_conditions"])
        self.assertEqual(9_216, counts["comparison_edges"])
        self.assertEqual(3_072, counts["q_comparison_edges"])
        self.assertEqual(1_024, counts["primary_q_comparison_edges"])
        self.assertEqual(11_008, counts["named_scalar_assignments_total"])
        self.assertEqual(2_048, counts["unique_sha_draws_total"])
        self.assertEqual(0, counts["formal_raw_logs_created"])
        self.assertEqual(0, counts["formal_results_created"])

    def test_three_physical_roles_are_distinct(self) -> None:
        roles = {config["role"]: config for config in protocol.PHYSICAL_BLOCK_CONFIGS.values()}
        self.assertTrue(roles["positive_control"]["loaded_object_motion_feasible"])
        self.assertFalse(roles["primary"]["loaded_object_motion_feasible"])
        self.assertTrue(roles["primary"]["ordinary_substitute_operation_feasible"])
        self.assertFalse(roles["negative_boundary_control"]["ordinary_substitute_operation_feasible"])

    def test_competition_is_orthogonal_to_physical(self) -> None:
        rows = protocol.condition_records()
        sample = [row for row in rows if row["phase"] == "R" and row["slot"] == 0 and row["tape_index"] == 0 and row["arm"] == "QREQ-ON"]
        self.assertEqual(6, len(sample))
        self.assertEqual(3, len({row["physical_block"] for row in sample}))
        self.assertEqual(2, len({row["competition_block"] for row in sample}))
        self.assertEqual(1, len({row["tape_master"] for row in sample}))

    def test_every_comparison_has_exactly_one_intervention_difference(self) -> None:
        failures = protocol._pair_design_failures(protocol.comparison_records())
        self.assertEqual([], failures)
        self.assertEqual(9_216, len(protocol.comparison_records()))

    def test_no_comparison_crosses_cell(self) -> None:
        for row in protocol.comparison_records():
            self.assertIn(row["physical_block"], protocol.PHYSICAL_BLOCKS)
            self.assertIn(row["competition_block"], protocol.COMPETITION_BLOCKS)
            self.assertNotIn("right_physical_block", row)
            self.assertNotIn("right_competition_block", row)

    def test_witness_contract_excludes_lineage_and_resources(self) -> None:
        witness = protocol.WITNESS_CONTRACT
        self.assertTrue(witness["q_lineage_selected"]["diagnostic_only"])
        self.assertTrue(witness["attempt_operation_changed"]["resource_only_difference_is_false"])
        self.assertEqual(["candidate_set_changed"], witness["same_pair_witness"]["all_of"])

    def test_affordance_is_arm_invariant_and_generic(self) -> None:
        affordance = protocol.AFFORDANCE_CONTRACT
        self.assertTrue(affordance["on_off_projection_identical"])
        self.assertTrue(affordance["ordinary_candidate_present_in_both_q_arms"])
        self.assertTrue(affordance["may_appear_in_non_q_arms"])
        self.assertEqual("release_held_object", affordance["primitive"])
        self.assertNotIn("B", affordance["operation_signature"])

    def test_negative_boundary_cannot_contribute_main(self) -> None:
        acceptance = protocol.build_manifest()["acceptance"]
        self.assertTrue(acceptance["primary_only_contributes_main_pass"])
        self.assertTrue(acceptance["negative_zero_witness_cannot_improve_main"])

    def test_frozen_manifest_is_exact_enumerator_output(self) -> None:
        frozen = ROOT / "frozen" / "protocol-preregistration.json"
        self.assertTrue(frozen.is_file())
        self.assertEqual(protocol.rendered_manifest(protocol.build_manifest()), frozen.read_text(encoding="utf-8"))

    def test_payload_hash_binds_every_declared_field(self) -> None:
        manifest = protocol.build_manifest()
        claimed = manifest.pop("payload_sha256")
        self.assertEqual(claimed, protocol.sha256_json(manifest))
        mutated = copy.deepcopy(manifest)
        mutated["derived_counts"]["primary_q_strata"] += 1
        self.assertNotEqual(claimed, protocol.sha256_json(mutated))

    def test_rebuild_is_byte_deterministic(self) -> None:
        first = protocol.rendered_manifest(protocol.build_manifest())
        second = protocol.rendered_manifest(protocol.build_manifest())
        self.assertEqual(first, second)
        json.loads(first)


if __name__ == "__main__":
    unittest.main()
