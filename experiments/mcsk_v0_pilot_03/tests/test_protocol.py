from __future__ import annotations

import hashlib
import sys

sys.dont_write_bytecode = True

import unittest

from mcsk_v0_pilot_03 import protocol


class ProtocolMatrixTests(unittest.TestCase):
    def test_exact_derived_matrix_counts(self) -> None:
        self.assertEqual(protocol.BATCH_ID, "DH-PILOT-03-v1")
        self.assertEqual(protocol.F_SLOT_COUNT, 24)
        self.assertEqual(protocol.R_TAPE_COUNT, 6)
        self.assertEqual(len(protocol.R_ARMS), 10)
        self.assertEqual(len(protocol.COMPARISON_EDGES), 6)
        self.assertEqual(len(protocol.NEGATIVE_GATES), 18)
        self.assertEqual(protocol.EXPECTED_F_LOGS, 48)
        self.assertEqual(protocol.EXPECTED_R_LOGS, 5_760)
        self.assertEqual(protocol.EXPECTED_COMPARISONS, 3_456)
        self.assertEqual(protocol.EXPECTED_Q_COMPARISONS, 1_152)
        self.assertEqual(
            protocol.expected_random_scalar_counts(),
            {"formation": 192, "confirmation": 4_032, "total": 4_224},
        )
        self.assertEqual(
            protocol.expected_unique_random_draw_counts(),
            {"formation": 192, "confirmation": 1_008, "total": 1_200},
        )
        self.assertEqual(len(protocol.expected_log_entries()), 5_808)
        self.assertEqual(len(protocol.expected_comparison_entries()), 3_456)
        self.assertEqual(len(protocol.EXPECTED_RESULT_NAMES), 11)

    def test_master_and_random_keys_are_sha_derived_and_arm_free(self) -> None:
        expected_f0 = int.from_bytes(
            hashlib.sha256(b"DH-PILOT-03-v1|F-MASTER|0").digest()[:8], "big"
        )
        expected_r0 = int.from_bytes(
            hashlib.sha256(b"DH-PILOT-03-v1|R-MASTER|0").digest()[:8], "big"
        )
        self.assertEqual(protocol.F_MASTERS[0], expected_f0)
        self.assertEqual(protocol.R_MASTERS[0], expected_r0)
        certificates = protocol.r_random_condition_certificates(
            0,
            0,
            protocol.R_MASTERS[0],
            "PB0-LOADED-FEASIBLE",
            "CB0-NEUTRAL-LOW",
        )
        self.assertEqual(set(certificates), set(protocol.R_RANDOM_PURPOSES))
        for certificate in certificates.values():
            parts = certificate["key"].split("|")
            self.assertIn("COMMON-BLOCKS", parts)
            self.assertNotIn("PB0-LOADED-FEASIBLE", parts)
            self.assertNotIn("CB0-NEUTRAL-LOW", parts)
            self.assertTrue(set(protocol.R_ARMS).isdisjoint(parts))
        other = protocol.r_random_condition_certificates(
            0,
            0,
            protocol.R_MASTERS[0],
            "PB1-FIXED-RAIL",
            "CB1-NEUTRAL-HIGH",
        )
        self.assertEqual(certificates, other)

    def test_common_draw_assignment_counts_ties_and_selection_monotonicity(self) -> None:
        certificate = protocol.COMMON_RANDOM_NUMBER_CERTIFICATE
        self.assertEqual(certificate["named_scalar_assignments"]["total"], 4_224)
        self.assertEqual(certificate["unique_sha_draws"]["total"], 1_200)
        self.assertEqual(certificate["attention_tie_count"], 0)
        self.assertEqual(len(protocol.named_random_condition_certificates()), 4_224)
        self.assertEqual(len(protocol.named_unique_random_draw_certificates()), 1_200)
        for slot in range(protocol.F_SLOT_COUNT):
            for tape_index, master in enumerate(protocol.R_MASTERS):
                low = protocol.r_random_conditions(
                    slot, tape_index, master, protocol.PHYSICAL_BLOCKS[0], protocol.COMPETITION_BLOCKS[0]
                )
                high = protocol.r_random_conditions(
                    slot, tape_index, master, protocol.PHYSICAL_BLOCKS[1], protocol.COMPETITION_BLOCKS[1]
                )
                self.assertEqual(low, high)
                q_low = low["attention.b_related"] < low["attention.maintenance"]
                q_high = high["attention.b_related"] < min(
                    high["attention.maintenance"], high["attention.care"]
                )
                self.assertFalse(q_high and not q_low)

    def test_q_strata_contain_exactly_twenty_four_unique_slots(self) -> None:
        rows = protocol.expected_comparison_entries()
        for family in ("CF-14Q-request", "CF-14Q-clue"):
            for tape in range(protocol.R_TAPE_COUNT):
                for physical in protocol.PHYSICAL_BLOCKS:
                    for competition in protocol.COMPETITION_BLOCKS:
                        slots = {
                            row["slot"]
                            for row in rows
                            if row["family"] == family
                            and row["tape_index"] == tape
                            and row["physical_block"] == physical
                            and row["competition_block"] == competition
                        }
                        self.assertEqual(slots, set(range(24)))

    def test_v1_thresholds_and_seven_r_purposes_are_unchanged(self) -> None:
        self.assertEqual(protocol.FORMATION_THRESHOLDS, {"encode_episode": 0.28, "form_prospective_fragment": 0.34})
        self.assertEqual(
            protocol.SETTLEMENT_THRESHOLDS,
            {
                "late_dependent_interrupt": 0.22,
                "signal_reply_completion": 0.15,
                "route_attempt_completion": 0.28,
                "object_release_completion": 0.18,
            },
        )
        self.assertEqual(
            protocol.R_RANDOM_PURPOSES,
            (
                "attention.b_related",
                "attention.maintenance",
                "attention.care",
                "late_dependent_interrupt",
                "route_attempt_completion",
                "object_release_completion",
                "signal_reply_completion",
            ),
        )

    def test_interpretation_is_an_independent_frozen_stage_and_limit_locator(self) -> None:
        contract = protocol.COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT
        self.assertEqual(
            contract["ordered_stages"],
            ["trace", "interpretation", "candidate", "selection", "attempt_operation", "settlement_status", "hard_account"],
        )
        self.assertTrue(contract["interpretation_independent_from_trace"])
        self.assertEqual(
            contract["non_pass_limitation_locator"]["candidate_only_example"],
            {
                "candidate_set_changed": True,
                "selection_changed": False,
                "attempt_operation_changed": False,
                "settlement_status_changed": False,
                "last_evidenced_stage": "candidate",
                "first_missing_required_downstream_stage": "selection",
            },
        )


class LimitationAttributionTests(unittest.TestCase):
    @staticmethod
    def _rows(pattern: str) -> list[dict[str, object]]:
        rows: list[dict[str, object]] = []
        for family in ("CF-14Q-request", "CF-14Q-clue"):
            for tape in range(6):
                for physical in protocol.PHYSICAL_BLOCKS:
                    for competition in protocol.COMPETITION_BLOCKS:
                        q_selected = 0
                        witness = 0
                        if pattern == "physical":
                            q_selected = 8
                            witness = 3 if physical == protocol.PHYSICAL_BLOCKS[0] else 0
                        elif pattern == "interaction":
                            q_selected = 8 if competition == protocol.COMPETITION_BLOCKS[0] else 0
                            witness = 3 if physical == protocol.PHYSICAL_BLOCKS[0] and competition == protocol.COMPETITION_BLOCKS[0] else 0
                        elif pattern == "flat":
                            q_selected = 8
                        rows.append(
                            {
                                "family": family,
                                "tape_index": tape,
                                "physical_block": physical,
                                "competition_block": competition,
                                "entered_pair_count": 24,
                                "candidate_changed_pair_count": 24,
                                "q_candidate_selected_pair_count": q_selected,
                                "neutral_selected_pair_count": 24 - q_selected,
                                "witness_pair_count": witness,
                            }
                        )
        return rows

    def test_main_effects_interaction_and_indeterminate(self) -> None:
        self.assertEqual(protocol.diagnose_limitation_attribution(self._rows("physical")), "LOADED_OBJECT_PHYSICAL_INFEASIBILITY")
        self.assertEqual(protocol.diagnose_limitation_attribution(self._rows("competition")), "ORDINARY_CANDIDATE_COMPETITION")
        self.assertEqual(protocol.diagnose_limitation_attribution(self._rows("interaction")), "INTERACTION")
        self.assertEqual(protocol.diagnose_limitation_attribution(self._rows("flat")), "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS")
        zero_entered = self._rows("physical")
        zero_entered[0]["entered_pair_count"] = 0
        self.assertEqual(protocol.diagnose_limitation_attribution(zero_entered), "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS")
        candidate_shortfall = self._rows("competition")
        candidate_shortfall[0]["candidate_changed_pair_count"] = 23
        self.assertEqual(protocol.diagnose_limitation_attribution(candidate_shortfall), "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS")
        mixed = self._rows("interaction")
        mixed[1]["q_candidate_selected_pair_count"] = 1
        mixed[1]["neutral_selected_pair_count"] = 23
        self.assertEqual(protocol.diagnose_limitation_attribution(mixed), "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS")


if __name__ == "__main__":
    unittest.main()
