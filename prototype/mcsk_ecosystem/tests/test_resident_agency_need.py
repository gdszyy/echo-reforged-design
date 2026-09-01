from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.resident_agency import derive_need_signals


def _policy() -> dict[str, object]:
    return {
        "schema_version": "mcsk-resident-agency-need-policy-v1",
        "certainty_scale_u64": 100,
        "domains": [
            {
                "domain": "nutrition",
                "channel": "nutrition_u64",
                "pressure_direction": "below_minimum",
                "acceptable_min_i64": 60,
                "acceptable_max_i64": 100,
                "harm_boundary_i64": 0,
                "expected_drift_i64": -2,
                "reversibility": "reversible_with_material_support",
            },
            {
                "domain": "thermal",
                "channel": "thermal_load_i64",
                "pressure_direction": "outside_range",
                "acceptable_min_i64": -20,
                "acceptable_max_i64": 20,
                "harm_boundary_i64": 100,
                "expected_drift_i64": -8,
                "reversibility": "reversible_with_material_support",
            },
            {
                "domain": "injury",
                "channel": "injury_u64",
                "pressure_direction": "above_maximum",
                "acceptable_min_i64": 0,
                "acceptable_max_i64": 20,
                "harm_boundary_i64": 100,
                "expected_drift_i64": 0,
                "reversibility": "partially_reversible",
            },
        ],
    }


class ResidentAgencyNeedTests(unittest.TestCase):
    def setUp(self) -> None:
        self.channels = {
            "nutrition_u64": 80,
            "hydration_u64": 80,
            "thermal_load_i64": 0,
            "sleep_debt_u64": 10,
            "fatigue_u64": 10,
            "pain_u64": 0,
            "injury_u64": 0,
            "age_ticks": 240,
        }

    def _signals(self, channels: dict[str, int]) -> list[dict[str, object]]:
        return derive_need_signals(
            actor_id="p002",
            channels=channels,
            previous_channels=self.channels,
            policy=_policy(),
            source_event_ids=["event:body:p002:0"],
            blockers_by_domain={},
        )

    def test_hunger_cold_and_injury_single_changes_first_change_one_need(self) -> None:
        cases = (
            ("nutrition_u64", 50, "nutrition"),
            ("thermal_load_i64", -30, "thermal"),
            ("injury_u64", 30, "injury"),
        )
        for channel, value, expected_domain in cases:
            with self.subTest(channel=channel):
                changed = deepcopy(self.channels)
                changed[channel] = value
                signals = self._signals(changed)
                self.assertEqual([item["domain"] for item in signals], [expected_domain])
                signal = signals[0]
                self.assertEqual(signal["actor_id"], "p002")
                self.assertEqual(signal["source_event_ids"], ["event:body:p002:0"])
                self.assertEqual(signal["currently_blocked_by"], [])
                self.assertIn("estimated_time_to_harm", signal)
                self.assertNotIn("operation", signal)

    def test_acceptable_body_has_no_active_need_signal(self) -> None:
        self.assertEqual(self._signals(deepcopy(self.channels)), [])

    def test_need_signal_is_deterministic_and_detached(self) -> None:
        changed = deepcopy(self.channels)
        changed["nutrition_u64"] = 50
        left = self._signals(changed)
        right = self._signals(changed)
        self.assertEqual(left, right)
        left[0]["currently_blocked_by"].append("tamper")  # type: ignore[union-attr]
        self.assertEqual(right[0]["currently_blocked_by"], [])


if __name__ == "__main__":
    unittest.main()
