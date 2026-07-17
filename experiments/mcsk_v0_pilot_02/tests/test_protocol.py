from __future__ import annotations

import hashlib
import math
import unittest

from mcsk_v0_pilot_02.protocol import (
    BATCH_ID,
    COMPARISON_EDGES,
    EXPECTED_E4_LOGS,
    EXPECTED_F_LOGS,
    EXPECTED_R_LOGS,
    F_MASTERS,
    F_SLOT_COUNT,
    FORMATION_ACCEPTANCE_TUPLES_95,
    FORMATION_DISTRIBUTION_MODEL,
    FORMATION_DISTRIBUTION_PROBABILITIES,
    NEGATIVE_GATES,
    PHYSICAL_BLOCKS,
    PHYSICAL_BLOCK_CONFIGS,
    R_ARMS,
    R_MASTERS,
    R_TAPE_COUNT,
    _multinomial_probability,
    derive_master,
    eligibility_allows,
    expected_comparison_entries,
    expected_log_entries,
    f_random_condition_certificates,
    named_random_condition_certificates,
    named_random_conditions,
    negative_log_entries,
    r_random_condition_certificates,
)


class ProtocolTests(unittest.TestCase):
    def test_sha256_masters_are_derived_only_from_batch_and_slot(self) -> None:
        self.assertEqual(F_SLOT_COUNT, 16)
        self.assertEqual(R_TAPE_COUNT, 4)
        for kind, masters in (("F", F_MASTERS), ("R", R_MASTERS)):
            for slot, observed in enumerate(masters):
                key = f"{BATCH_ID}|{kind}-MASTER|{slot}".encode("utf-8")
                expected = int.from_bytes(hashlib.sha256(key).digest()[:8], "big")
                self.assertEqual(observed, expected)
                self.assertEqual(derive_master(kind, slot), expected)

    def test_complete_static_superset_and_pair_matrix_are_exact(self) -> None:
        self.assertEqual(len(PHYSICAL_BLOCKS), 2)
        self.assertEqual(len(R_ARMS), 18)
        self.assertEqual(len(COMPARISON_EDGES), 10)
        self.assertEqual(EXPECTED_F_LOGS, 32)
        self.assertEqual(EXPECTED_R_LOGS, 2304)
        self.assertEqual(EXPECTED_E4_LOGS, 18)

        raw = expected_log_entries() + negative_log_entries()
        self.assertEqual(len(raw), 2354)
        self.assertEqual(len({row["run_id"] for row in raw}), 2354)
        self.assertEqual(tuple(NEGATIVE_GATES), tuple(row["run_id"] for row in negative_log_entries()))

        comparisons = expected_comparison_entries()
        self.assertEqual(len(comparisons), 1280)
        self.assertEqual(len({row["comparison_id"] for row in comparisons}), 1280)
        for row in comparisons:
            self.assertIn(row["physical_block"], PHYSICAL_BLOCKS)
            self.assertIn(f"-{row['physical_block']}-", row["left_run_id"])
            self.assertIn(f"-{row['physical_block']}-", row["right_run_id"])
            self.assertNotEqual(row["left"], row["right"])

    def test_random_certificate_is_exact_and_complete(self) -> None:
        floats = named_random_conditions()
        certificates = named_random_condition_certificates()
        self.assertEqual(len(floats), 1024)
        self.assertEqual(set(certificates), set(floats))
        for name, certificate in certificates.items():
            digest = hashlib.sha256(certificate["key"].encode("utf-8")).digest()
            expected = int.from_bytes(digest[:8], "big")
            self.assertEqual(certificate["u64"], expected, name)
            self.assertEqual(certificate["hex"], f"{expected:016x}", name)
            self.assertEqual(certificate["float"], expected / float(1 << 64), name)
            self.assertEqual(floats[name], certificate["float"], name)

        for slot, master in enumerate(F_MASTERS):
            self.assertEqual(len(f_random_condition_certificates(slot, master)), 8)
        for slot in range(F_SLOT_COUNT):
            for tape_index, master in enumerate(R_MASTERS):
                for block in PHYSICAL_BLOCKS:
                    self.assertEqual(
                        len(r_random_condition_certificates(slot, tape_index, master, block)),
                        7,
                    )

    def test_within_block_pairing_shares_conditions_and_blocks_are_not_paired(self) -> None:
        certificates = named_random_condition_certificates()
        for slot in range(F_SLOT_COUNT):
            for tape_index in range(R_TAPE_COUNT):
                for block in PHYSICAL_BLOCKS:
                    prefix = f"R.slot_{slot:02d}.tape_{tape_index:02d}.{block}."
                    vector = {key.removeprefix(prefix): value for key, value in certificates.items() if key.startswith(prefix)}
                    self.assertEqual(len(vector), 7)
                    # Arm identity is absent from the condition key, so all 18
                    # arms inside this cell necessarily consume this one vector.
                    self.assertTrue(all(arm not in "".join(vector) for arm in R_ARMS))

        self.assertTrue(PHYSICAL_BLOCK_CONFIGS["PB0-MOVE-RELEASE"]["loaded_object_motion_feasible"])
        self.assertFalse(PHYSICAL_BLOCK_CONFIGS["PB1-MOVE-OBSERVE"]["loaded_object_motion_feasible"])
        self.assertIsNotNone(PHYSICAL_BLOCK_CONFIGS["PB1-MOVE-OBSERVE"]["constraint_fact"])

    def test_formation_model_and_preregistered_95_percent_region(self) -> None:
        probabilities = FORMATION_DISTRIBUTION_PROBABILITIES
        self.assertEqual(FORMATION_DISTRIBUTION_MODEL["sample_size"], 16)
        self.assertAlmostEqual(sum(probabilities.values()), 1.0, places=15)
        self.assertAlmostEqual(probabilities["NONE"], 0.26873856, places=15)
        self.assertAlmostEqual(probabilities["MEM_ONLY"], 0.243292896, places=15)
        self.assertAlmostEqual(probabilities["FWD"], 0.487968544, places=15)
        self.assertTrue(FORMATION_ACCEPTANCE_TUPLES_95)
        self.assertTrue(all(sum(row) == 16 for row in FORMATION_ACCEPTANCE_TUPLES_95))
        coverage = math.fsum(_multinomial_probability(row) for row in FORMATION_ACCEPTANCE_TUPLES_95)
        self.assertGreaterEqual(coverage, 0.95)
        self.assertLess(coverage, 0.951)

    def test_frozen_gate_truth_table_distinguishes_mem_only(self) -> None:
        self.assertTrue(eligibility_allows("MEM", "MEM"))
        self.assertTrue(eligibility_allows("MEM", "FWD"))
        self.assertTrue(eligibility_allows("MEM_ONLY", "MEM"))
        self.assertFalse(eligibility_allows("MEM_ONLY", "FWD"))
        self.assertTrue(eligibility_allows("FWD", "FWD"))
        self.assertFalse(eligibility_allows("FWD", "MEM"))


if __name__ == "__main__":
    unittest.main()
