# prototype/mcsk_ecosystem/tests/test_world_step_movement_runtime.py 函数索引

> 确定性生成 | 总行数: 513 | 定义数: 13 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_movement_config` | function | `_movement_config(*, seed: int=311, maturity_age_ticks: int=240, maximum_age_ticks: int=50000, consume_interval_ticks: int=60, mobility_work_unit_u64: int=50) -> dict` |  |
| `_events` | function | `_events(engine: EcosystemEngine, *, tick: int, kind: str, subject_actor_id: str \| None=None) -> list[dict]` |  |
| `WorldStepMovementRuntimeTests` | class | `class WorldStepMovementRuntimeTests(unittest.TestCase)` |  |
| `WorldStepMovementRuntimeTests.test_standard_speed_arrives_one_adjacent_scene_and_discards_overflow` | method | `WorldStepMovementRuntimeTests.test_standard_speed_arrives_one_adjacent_scene_and_discards_overflow(self) -> None` |  |
| `WorldStepMovementRuntimeTests.test_slow_move_progresses_then_replay_continues_to_arrival` | method | `WorldStepMovementRuntimeTests.test_slow_move_progresses_then_replay_continues_to_arrival(self) -> None` |  |
| `WorldStepMovementRuntimeTests.test_snapshot_resume_continues_pending_move_byte_exactly` | method | `WorldStepMovementRuntimeTests.test_snapshot_resume_continues_pending_move_byte_exactly(self) -> None` |  |
| `WorldStepMovementRuntimeTests.test_major_communication_action_pauses_without_changing_progress` | method | `WorldStepMovementRuntimeTests.test_major_communication_action_pauses_without_changing_progress(self) -> None` |  |
| `WorldStepMovementRuntimeTests.test_death_explicitly_cancels_pending_move_before_actor_died` | method | `WorldStepMovementRuntimeTests.test_death_explicitly_cancels_pending_move_before_actor_died(self) -> None` |  |
| `WorldStepMovementRuntimeTests.test_conflict_rejected_continuation_pauses_and_retains_progress` | method | `WorldStepMovementRuntimeTests.test_conflict_rejected_continuation_pauses_and_retains_progress(self) -> None` |  |
| `WorldStepMovementRuntimeTests.test_conflict_rejected_continuation_pauses_and_retains_progress.<locals>.competing_claims` | nested_function | `WorldStepMovementRuntimeTests.test_conflict_rejected_continuation_pauses_and_retains_progress.<locals>.competing_claims(actor_id: str, spec: dict)` |  |
| `WorldStepMovementRuntimeTests.test_route_is_two_separate_adjacent_arrivals_without_node_skip` | method | `WorldStepMovementRuntimeTests.test_route_is_two_separate_adjacent_arrivals_without_node_skip(self) -> None` |  |
| `WorldStepMovementRuntimeTests.test_progress_pause_and_arrival_pass_independent_audit` | method | `WorldStepMovementRuntimeTests.test_progress_pause_and_arrival_pass_independent_audit(self) -> None` |  |
| `WorldStepMovementRuntimeTests.test_progress_pause_and_arrival_pass_independent_audit.<locals>.with_one_food_transfer` | nested_function | `WorldStepMovementRuntimeTests.test_progress_pause_and_arrival_pass_independent_audit.<locals>.with_one_food_transfer(actor_id: str, tick: int, projection: dict, q_trace: dict \| None)` |  |
