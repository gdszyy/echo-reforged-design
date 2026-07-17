from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import unittest

from mcsk_v0_pilot_03.negative import ATTEMPTED_INPUTS, INJECTIONS, run_injection
from mcsk_v0_pilot_03.protocol import NEGATIVE_EXPECTED_OUTCOMES, NEGATIVE_GATES


class NegativeContractTests(unittest.TestCase):
    def test_exact_eighteen_protocol_ids_and_inputs(self) -> None:
        self.assertEqual(len(NEGATIVE_GATES), 18)
        self.assertEqual(tuple(INJECTIONS), NEGATIVE_GATES)
        self.assertEqual(set(ATTEMPTED_INPUTS), set(NEGATIVE_GATES))

    def test_all_synthetic_injections_reject_at_expected_boundary(self) -> None:
        for run_id in NEGATIVE_GATES:
            with self.subTest(run_id=run_id):
                log = run_injection(run_id)
                self.assertEqual(log["status"], "REJECTED")
                self.assertEqual(log["verdict"], "PASS")
                self.assertEqual(log["caught_violation"]["code"], log["expected_code"])
                self.assertEqual(log["caught_violation"]["stage"], log["expected_stage"])
                self.assertEqual(
                    {"code": log["expected_code"], "stage": log["expected_stage"]},
                    NEGATIVE_EXPECTED_OUTCOMES[run_id],
                )
                self.assertEqual(log["events"], [])
                self.assertEqual(log["trajectory_hash"], "0" * 64)


if __name__ == "__main__":
    unittest.main()
