# prototype/mcsk_ecosystem/tests/test_movement.py 函数索引

> 确定性生成 | 总行数: 336 | 定义数: 22 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `compute` | function | `compute(**overrides: object)` |  |
| `MoveProgressTests` | class | `class MoveProgressTests(unittest.TestCase)` |  |
| `MoveProgressTests.test_standard_movement_completes_one_adjacent_edge` | method | `MoveProgressTests.test_standard_movement_completes_one_adjacent_edge(self) -> None` |  |
| `MoveProgressTests.test_slow_movement_remains_in_origin_then_completes` | method | `MoveProgressTests.test_slow_movement_remains_in_origin_then_completes(self) -> None` |  |
| `MoveProgressTests.test_zero_work_creates_a_serializable_proposed_commitment` | method | `MoveProgressTests.test_zero_work_creates_a_serializable_proposed_commitment(self) -> None` |  |
| `MoveProgressTests.test_zero_work_preserves_an_existing_commitment_exactly` | method | `MoveProgressTests.test_zero_work_preserves_an_existing_commitment_exactly(self) -> None` |  |
| `MoveProgressTests.test_positive_work_cannot_be_applied_twice_in_one_world_step` | method | `MoveProgressTests.test_positive_work_cannot_be_applied_twice_in_one_world_step(self) -> None` |  |
| `MoveProgressTests.test_zero_work_can_leave_pending_unchanged_in_the_same_step` | method | `MoveProgressTests.test_zero_work_can_leave_pending_unchanged_in_the_same_step(self) -> None` |  |
| `MoveProgressTests.test_overflow_is_discarded_and_cannot_cross_another_edge` | method | `MoveProgressTests.test_overflow_is_discarded_and_cannot_cross_another_edge(self) -> None` |  |
| `MoveProgressTests.test_overflow_after_partial_progress_is_also_discarded` | method | `MoveProgressTests.test_overflow_after_partial_progress_is_also_discarded(self) -> None` |  |
| `MoveProgressTests.test_max_u64_input_after_ninety_work_applies_only_ten` | method | `MoveProgressTests.test_max_u64_input_after_ninety_work_applies_only_ten(self) -> None` |  |
| `MoveProgressTests.test_non_divisible_work_needs_a_final_partial_step` | method | `MoveProgressTests.test_non_divisible_work_needs_a_final_partial_step(self) -> None` |  |
| `MoveProgressTests.test_non_adjacent_target_is_rejected` | method | `MoveProgressTests.test_non_adjacent_target_is_rejected(self) -> None` |  |
| `MoveProgressTests.test_transitively_reachable_scene_is_not_directly_adjacent` | method | `MoveProgressTests.test_transitively_reachable_scene_is_not_directly_adjacent(self) -> None` |  |
| `MoveProgressTests.test_self_loop_is_rejected_even_if_listed_as_adjacent` | method | `MoveProgressTests.test_self_loop_is_rejected_even_if_listed_as_adjacent(self) -> None` |  |
| `MoveProgressTests.test_unfinished_movement_cannot_change_target` | method | `MoveProgressTests.test_unfinished_movement_cannot_change_target(self) -> None` |  |
| `MoveProgressTests.test_unfinished_movement_cannot_change_edge_or_required_work` | method | `MoveProgressTests.test_unfinished_movement_cannot_change_edge_or_required_work(self) -> None` |  |
| `MoveProgressTests.test_pending_origin_must_remain_the_current_scene` | method | `MoveProgressTests.test_pending_origin_must_remain_the_current_scene(self) -> None` |  |
| `MoveProgressTests.test_input_pending_mapping_is_not_mutated` | method | `MoveProgressTests.test_input_pending_mapping_is_not_mutated(self) -> None` |  |
| `MoveProgressTests.test_work_units_reject_floats_bools_negative_and_overflow` | method | `MoveProgressTests.test_work_units_reject_floats_bools_negative_and_overflow(self) -> None` |  |
| `MoveProgressTests.test_world_step_uses_the_journal_signed_63_upper_bound` | method | `MoveProgressTests.test_world_step_uses_the_journal_signed_63_upper_bound(self) -> None` |  |
| `MoveProgressTests.test_future_pending_steps_are_rejected` | method | `MoveProgressTests.test_future_pending_steps_are_rejected(self) -> None` |  |
