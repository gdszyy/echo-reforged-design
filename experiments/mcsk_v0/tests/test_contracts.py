from __future__ import annotations

import copy
import unittest

from mcsk_v0.contracts import ContractViolation, assert_history_certificate
from tests.common import GENERATOR


class HistoryCertificateTests(unittest.TestCase):
    def test_exact_frozen_registry_is_accepted(self) -> None:
        assert_history_certificate(GENERATOR)

    def test_renamed_or_extra_equivalent_history_is_rejected(self) -> None:
        changed = copy.deepcopy(GENERATOR)
        changed["component_history"]["fragments"][0] = {
            "fragment_id": "HIST-RENAMED-MOVE",
            "sequence": ["move_self"],
            "acquired_before_T0": True,
        }
        with self.assertRaises(ContractViolation) as caught:
            assert_history_certificate(changed)
        self.assertEqual(caught.exception.code, "INPUT-EQUIVALENT-HISTORY")


if __name__ == "__main__":
    unittest.main()
