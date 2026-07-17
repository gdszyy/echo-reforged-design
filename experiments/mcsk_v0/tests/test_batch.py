from __future__ import annotations

import unittest

from mcsk_v0.batch import project_simulation_arm


class BatchTests(unittest.TestCase):
    def test_audit_overlay_is_not_projected_into_simulation(self) -> None:
        projected = project_simulation_arm(
            {"family": "AB-LABEL-01", "cue": "none", "gate": "MEM", "overlay": "presented"}
        )
        self.assertNotIn("overlay", projected)
        self.assertNotIn("family", projected)
        self.assertNotIn("gate", projected)


if __name__ == "__main__":
    unittest.main()
