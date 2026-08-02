# prototype/mcsk_ecosystem/tests/test_world_step_acceptance_fixture.py 函数索引

> 确定性生成 | 总行数: 671 | 定义数: 22 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_events` | function | `_events(engine: EcosystemEngine, *, kind: str \| None=None, tick: int \| None=None, actor_id: str \| None=None) -> list[dict]` |  |
| `_is_ancestor` | function | `_is_ancestor(event_by_id: dict[str, dict], ancestor_event_id: str, descendant_event_id: str) -> bool` |  |
| `_script_candidate` | function | `_script_candidate(signature: str, actor_id: str, operation_intent: str) -> dict` |  |
| `_OneStepDriver` | class | `class _OneStepDriver` |  |
| `_OneStepDriver.__init__` | method | `_OneStepDriver.__init__(self, rows: list[dict], driver_id: str) -> None` |  |
| `_OneStepDriver.intent_for` | method | `_OneStepDriver.intent_for(self, *, actor_id: str, public_world_projection: dict) -> IntentDirective \| None` |  |
| `_pickup_negative_case` | function | `_pickup_negative_case(*, p001_location: str, p001_capacity: int, object_mass: int) -> tuple[dict, _OneStepDriver]` |  |
| `WorldStepAcceptanceFixtureTests` | class | `class WorldStepAcceptanceFixtureTests(unittest.TestCase)` |  |
| `WorldStepAcceptanceFixtureTests.test_fixture_has_exact_compact_world_and_hash_bound_metadata` | method | `WorldStepAcceptanceFixtureTests.test_fixture_has_exact_compact_world_and_hash_bound_metadata(self) -> None` |  |
| `WorldStepAcceptanceFixtureTests.test_seven_step_checkpoints_preserve_pause_and_do_not_skip_work` | method | `WorldStepAcceptanceFixtureTests.test_seven_step_checkpoints_preserve_pause_and_do_not_skip_work(self) -> None` |  |
| `WorldStepAcceptanceFixtureTests.test_scripted_candidates_use_the_full_pipeline_and_signal_ancestry` | method | `WorldStepAcceptanceFixtureTests.test_scripted_candidates_use_the_full_pipeline_and_signal_ancestry(self) -> None` |  |
| `WorldStepAcceptanceFixtureTests.test_fixture_is_byte_deterministic_replayable_and_auditable` | method | `WorldStepAcceptanceFixtureTests.test_fixture_is_byte_deterministic_replayable_and_auditable(self) -> None` |  |
| `WorldStepAcceptanceFixtureTests.test_event_replay_and_step_two_snapshot_continuation_are_byte_exact` | method | `WorldStepAcceptanceFixtureTests.test_event_replay_and_step_two_snapshot_continuation_are_byte_exact(self) -> None` |  |
| `WorldStepAcceptanceFixtureTests.test_missing_or_mismatched_required_driver_writes_nothing_on_advance` | method | `WorldStepAcceptanceFixtureTests.test_missing_or_mismatched_required_driver_writes_nothing_on_advance(self) -> None` |  |
| `WorldStepAcceptanceFixtureTests.test_missing_or_mismatched_required_driver_writes_nothing_on_advance.<locals>.MismatchedDriver` | class | `class WorldStepAcceptanceFixtureTests.test_missing_or_mismatched_required_driver_writes_nothing_on_advance.<locals>.MismatchedDriver(AcceptanceIntentDriver)` |  |
| `WorldStepAcceptanceFixtureTests.test_missing_or_mismatched_required_driver_writes_nothing_on_advance.<locals>.MismatchedHashDriver` | class | `class WorldStepAcceptanceFixtureTests.test_missing_or_mismatched_required_driver_writes_nothing_on_advance.<locals>.MismatchedHashDriver(AcceptanceIntentDriver)` |  |
| `WorldStepAcceptanceFixtureTests.test_scripted_driver_is_rejected_outside_config_v3` | method | `WorldStepAcceptanceFixtureTests.test_scripted_driver_is_rejected_outside_config_v3(self) -> None` |  |
| `WorldStepAcceptanceFixtureTests.test_driver_receives_a_detached_public_projection` | method | `WorldStepAcceptanceFixtureTests.test_driver_receives_a_detached_public_projection(self) -> None` |  |
| `WorldStepAcceptanceFixtureTests.test_driver_receives_a_detached_public_projection.<locals>.MutatingProbeDriver` | class | `class WorldStepAcceptanceFixtureTests.test_driver_receives_a_detached_public_projection.<locals>.MutatingProbeDriver(AcceptanceIntentDriver)` |  |
| `WorldStepAcceptanceFixtureTests.test_driver_receives_a_detached_public_projection.<locals>.MutatingProbeDriver.intent_for` | method | `WorldStepAcceptanceFixtureTests.test_driver_receives_a_detached_public_projection.<locals>.MutatingProbeDriver.intent_for(self, *, actor_id: str, public_world_projection: dict) -> IntentDirective \| None` |  |
| `WorldStepAcceptanceFixtureTests.test_unreachable_and_over_capacity_pickups_reject_without_fact` | method | `WorldStepAcceptanceFixtureTests.test_unreachable_and_over_capacity_pickups_reject_without_fact(self) -> None` |  |
| `WorldStepAcceptanceFixtureTests.test_object_relocation_replay_tamper_fails_closed` | method | `WorldStepAcceptanceFixtureTests.test_object_relocation_replay_tamper_fails_closed(self) -> None` |  |
