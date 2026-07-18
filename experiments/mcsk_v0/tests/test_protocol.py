from __future__ import annotations

import unittest

from mcsk_v0.protocol import (
    F_SEEDS,
    R_ARMS,
    R_TAPES,
    expected_log_entries,
    f_random_conditions,
    negative_log_entries,
    r_random_conditions,
)


class ProtocolTests(unittest.TestCase):
    def test_static_superset_cardinality(self) -> None:
        self.assertEqual(len(F_SEEDS), 8)
        self.assertEqual(len(R_TAPES), 3)
        self.assertEqual(len(R_ARMS), 16)
        self.assertEqual(len(expected_log_entries()), 400)
        self.assertEqual(len(negative_log_entries()), 9)
        self.assertEqual(len({entry["run_id"] for entry in expected_log_entries() + negative_log_entries()}), 409)

    def test_event_keyed_draws_are_stable_and_complete(self) -> None:
        f_one = f_random_conditions(0, 4101)
        self.assertEqual(f_one, f_random_conditions(0, 4101))
        self.assertEqual(len(f_one), 8)
        r_one = r_random_conditions(0, 9101)
        self.assertEqual(r_one, r_random_conditions(0, 9101))
        self.assertEqual(len(r_one), 7)
        self.assertTrue(all(0.0 <= value < 1.0 for value in [*f_one.values(), *r_one.values()]))


if __name__ == "__main__":
    unittest.main()
