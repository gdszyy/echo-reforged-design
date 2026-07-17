from __future__ import annotations

import unittest

from mcsk_v0.negative import run_injection
from mcsk_v0.protocol import NEGATIVE_GATES


class NegativeGateTests(unittest.TestCase):
    def test_every_preregistered_injection_is_rejected(self) -> None:
        logs = [run_injection(run_id) for run_id in NEGATIVE_GATES]
        self.assertEqual(len(logs), 9)
        self.assertTrue(all(log["verdict"] == "PASS" for log in logs))
        self.assertTrue(all(log["observed_rejection"] for log in logs))


if __name__ == "__main__":
    unittest.main()

