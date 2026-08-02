from __future__ import annotations

from copy import deepcopy
import json
import unittest

from mcsk_ecosystem.movement import (
    MAX_U64,
    MAX_WORLD_STEP,
    MovementValidationError,
    PendingMove,
    compute_move_progress,
)


def compute(**overrides: object):
    values: dict[str, object] = {
        "current_scene_id": "scene:a",
        "to_scene_id": "scene:b",
        "edge_id": "edge:a-b",
        "required_work": 100,
        "effective_mobility": 100,
        "adjacent_scene_ids": ["scene:b"],
        "world_step": 7,
    }
    values.update(overrides)
    return compute_move_progress(**values)


class MoveProgressTests(unittest.TestCase):
    def test_standard_movement_completes_one_adjacent_edge(self) -> None:
        result = compute()

        self.assertEqual("completed", result.status)
        self.assertTrue(result.completed)
        self.assertEqual(100, result.applied_work_u64)
        self.assertEqual(0, result.discarded_work_u64)
        self.assertEqual(0, result.remaining_work_u64)
        self.assertEqual("scene:b", result.next_current_scene_id)
        self.assertIsNone(result.next_pending_move)

    def test_slow_movement_remains_in_origin_then_completes(self) -> None:
        first = compute(effective_mobility=40)

        self.assertEqual("progressed", first.status)
        self.assertFalse(first.completed)
        self.assertEqual("scene:a", first.next_current_scene_id)
        self.assertEqual(40, first.next_pending_move.progress_work_u64)
        self.assertEqual(60, first.remaining_work_u64)
        self.assertEqual(7, first.next_pending_move.started_at_world_step)

        second = compute(
            effective_mobility=60,
            world_step=8,
            pending_move=first.next_pending_move,
        )
        self.assertTrue(second.completed)
        self.assertEqual(40, second.previous_progress_work_u64)
        self.assertEqual(100, second.next_progress_work_u64)
        self.assertEqual(0, second.to_dict()["remaining_work_u64"])
        self.assertEqual("scene:b", second.next_current_scene_id)
        self.assertIsNone(second.next_pending_move)

    def test_zero_work_creates_a_serializable_proposed_commitment(self) -> None:
        result = compute(effective_mobility=0)
        serialized = result.to_dict()

        self.assertEqual("proposed", result.status)
        self.assertEqual(0, result.applied_work_u64)
        self.assertEqual("scene:a", result.next_current_scene_id)
        self.assertEqual(0, serialized["next_pending_move"]["progress_work_u64"])
        self.assertEqual(7, serialized["next_pending_move"]["last_progress_world_step"])
        self.assertIsInstance(json.dumps(serialized, allow_nan=False), str)

    def test_zero_work_preserves_an_existing_commitment_exactly(self) -> None:
        pending = PendingMove(
            edge_id="edge:a-b",
            from_scene_id="scene:a",
            to_scene_id="scene:b",
            progress_work_u64=25,
            required_work_u64=100,
            started_at_world_step=3,
            last_progress_world_step=4,
        )

        result = compute(
            effective_mobility=0,
            world_step=9,
            pending_move=pending,
        )

        self.assertEqual("unchanged", result.status)
        self.assertIsNot(pending, result.next_pending_move)
        self.assertEqual(pending, result.next_pending_move)
        self.assertEqual(4, result.next_pending_move.last_progress_world_step)

    def test_positive_work_cannot_be_applied_twice_in_one_world_step(self) -> None:
        first = compute(effective_mobility=25)

        with self.assertRaisesRegex(
            MovementValidationError, "cannot be applied twice"
        ):
            compute(
                effective_mobility=25,
                world_step=7,
                pending_move=first.next_pending_move,
            )

    def test_zero_work_can_leave_pending_unchanged_in_the_same_step(self) -> None:
        first = compute(effective_mobility=25)

        unchanged = compute(
            effective_mobility=0,
            world_step=7,
            pending_move=first.next_pending_move,
        )

        self.assertEqual("unchanged", unchanged.status)
        self.assertEqual(first.next_pending_move, unchanged.next_pending_move)
        self.assertIsNot(first.next_pending_move, unchanged.next_pending_move)
        self.assertEqual(75, unchanged.remaining_work_u64)

    def test_overflow_is_discarded_and_cannot_cross_another_edge(self) -> None:
        result = compute(
            effective_mobility=250,
            adjacent_scene_ids=["scene:b", "scene:c"],
        )

        self.assertEqual(100, result.applied_work_u64)
        self.assertEqual(150, result.discarded_work_u64)
        self.assertEqual("scene:b", result.next_current_scene_id)
        self.assertNotEqual("scene:c", result.next_current_scene_id)

    def test_overflow_after_partial_progress_is_also_discarded(self) -> None:
        pending = PendingMove(
            edge_id="edge:a-b",
            from_scene_id="scene:a",
            to_scene_id="scene:b",
            progress_work_u64=80,
            required_work_u64=100,
            started_at_world_step=1,
            last_progress_world_step=1,
        )

        result = compute(effective_mobility=50, pending_move=pending)

        self.assertEqual(20, result.applied_work_u64)
        self.assertEqual(30, result.discarded_work_u64)
        self.assertTrue(result.completed)

    def test_max_u64_input_after_ninety_work_applies_only_ten(self) -> None:
        pending = PendingMove(
            edge_id="edge:a-b",
            from_scene_id="scene:a",
            to_scene_id="scene:b",
            progress_work_u64=90,
            required_work_u64=100,
            started_at_world_step=1,
            last_progress_world_step=1,
        )

        result = compute(effective_mobility=MAX_U64, pending_move=pending)

        self.assertEqual(10, result.applied_work_u64)
        self.assertEqual(MAX_U64 - 10, result.discarded_work_u64)
        self.assertEqual(100, result.next_progress_work_u64)
        self.assertTrue(result.completed)

    def test_non_divisible_work_needs_a_final_partial_step(self) -> None:
        first = compute(effective_mobility=33)
        second = compute(
            effective_mobility=33,
            world_step=8,
            pending_move=first.next_pending_move,
        )
        third = compute(
            effective_mobility=33,
            world_step=9,
            pending_move=second.next_pending_move,
        )
        fourth = compute(
            effective_mobility=33,
            world_step=10,
            pending_move=third.next_pending_move,
        )

        self.assertEqual(99, third.next_progress_work_u64)
        self.assertFalse(third.completed)
        self.assertEqual(1, fourth.applied_work_u64)
        self.assertEqual(32, fourth.discarded_work_u64)
        self.assertTrue(fourth.completed)

    def test_non_adjacent_target_is_rejected(self) -> None:
        with self.assertRaisesRegex(MovementValidationError, "not adjacent"):
            compute(adjacent_scene_ids=["scene:c"])

    def test_transitively_reachable_scene_is_not_directly_adjacent(self) -> None:
        # A -> R1 -> B is a valid path, but B is not a legal one-step target
        # when the caller supplies A's direct adjacency only.
        with self.assertRaisesRegex(MovementValidationError, "not adjacent"):
            compute(
                to_scene_id="scene:b",
                adjacent_scene_ids=["scene:r1"],
            )

    def test_self_loop_is_rejected_even_if_listed_as_adjacent(self) -> None:
        with self.assertRaisesRegex(
            MovementValidationError, "must differ from current scene"
        ):
            compute(
                to_scene_id="scene:a",
                adjacent_scene_ids=["scene:a"],
            )

    def test_unfinished_movement_cannot_change_target(self) -> None:
        pending = PendingMove(
            edge_id="edge:a-c",
            from_scene_id="scene:a",
            to_scene_id="scene:c",
            progress_work_u64=10,
            required_work_u64=100,
            started_at_world_step=1,
            last_progress_world_step=1,
        )

        with self.assertRaisesRegex(
            MovementValidationError, "cannot silently change target"
        ):
            compute(pending_move=pending)

    def test_unfinished_movement_cannot_change_edge_or_required_work(self) -> None:
        pending = PendingMove(
            edge_id="edge:a-b:old",
            from_scene_id="scene:a",
            to_scene_id="scene:b",
            progress_work_u64=10,
            required_work_u64=90,
            started_at_world_step=1,
            last_progress_world_step=1,
        )

        with self.assertRaisesRegex(
            MovementValidationError, "cannot silently change edge"
        ):
            compute(pending_move=pending)

        pending_same_edge = PendingMove(
            edge_id="edge:a-b",
            from_scene_id="scene:a",
            to_scene_id="scene:b",
            progress_work_u64=10,
            required_work_u64=90,
            started_at_world_step=1,
            last_progress_world_step=1,
        )
        with self.assertRaisesRegex(
            MovementValidationError, "cannot silently change required work"
        ):
            compute(pending_move=pending_same_edge)

    def test_pending_origin_must_remain_the_current_scene(self) -> None:
        pending = PendingMove(
            edge_id="edge:a-b",
            from_scene_id="scene:elsewhere",
            to_scene_id="scene:b",
            progress_work_u64=10,
            required_work_u64=100,
            started_at_world_step=1,
            last_progress_world_step=1,
        )

        with self.assertRaisesRegex(
            MovementValidationError, "origin differs from current scene"
        ):
            compute(pending_move=pending)

    def test_input_pending_mapping_is_not_mutated(self) -> None:
        pending = {
            "edge_id": "edge:a-b",
            "from_scene_id": "scene:a",
            "to_scene_id": "scene:b",
            "progress_work_u64": 20,
            "required_work_u64": 100,
            "started_at_world_step": 2,
            "last_progress_world_step": 3,
            "extension_owned_by_caller": {"keep": True},
        }
        before = deepcopy(pending)

        result = compute(
            effective_mobility=10,
            world_step=8,
            pending_move=pending,
        )

        self.assertEqual(before, pending)
        self.assertEqual(30, result.next_progress_work_u64)

    def test_work_units_reject_floats_bools_negative_and_overflow(self) -> None:
        invalid_values = (1.5, True, "1", -1, MAX_U64 + 1)
        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaises(MovementValidationError):
                    compute(effective_mobility=value)

        with self.assertRaises(MovementValidationError):
            compute(required_work=0)

    def test_world_step_uses_the_journal_signed_63_upper_bound(self) -> None:
        self.assertEqual(
            MAX_WORLD_STEP,
            compute(
                effective_mobility=0,
                world_step=MAX_WORLD_STEP,
            ).next_pending_move.started_at_world_step,
        )
        with self.assertRaises(MovementValidationError):
            compute(world_step=MAX_WORLD_STEP + 1)

    def test_future_pending_steps_are_rejected(self) -> None:
        pending = PendingMove(
            edge_id="edge:a-b",
            from_scene_id="scene:a",
            to_scene_id="scene:b",
            progress_work_u64=10,
            required_work_u64=100,
            started_at_world_step=8,
            last_progress_world_step=8,
        )

        with self.assertRaisesRegex(MovementValidationError, "cannot start after"):
            compute(world_step=7, pending_move=pending)


if __name__ == "__main__":
    unittest.main()
