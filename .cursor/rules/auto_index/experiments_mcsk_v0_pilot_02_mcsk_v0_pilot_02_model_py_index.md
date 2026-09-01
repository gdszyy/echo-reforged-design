# experiments/mcsk_v0_pilot_02/mcsk_v0_pilot_02/model.py 函数索引

> 确定性生成 | 总行数: 1361 | 定义数: 28 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 2 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `Recorder` | class | `class Recorder` |  |
| `Recorder.acquired_event_ids` | method | `Recorder.acquired_event_ids(self, actor: str) -> set[str]` |  |
| `Recorder.require_fact` | method | `Recorder.require_fact(self, *, actor: str, fact_id: str) -> None` |  |
| `Recorder.validate_world_parents` | method | `Recorder.validate_world_parents(self, parent_ids: list[str] \| tuple[str, ...]) -> None` |  |
| `Recorder.validate_actor_parents` | method | `Recorder.validate_actor_parents(self, *, actor: str, parent_ids: list[str] \| tuple[str, ...]) -> None` |  |
| `Recorder._is_allowed_sensory_bridge` | method | `Recorder._is_allowed_sensory_bridge(*, time: str, kind: str, actor: str, parent_ids: list[str] \| tuple[str, ...], details: Mapping[str, Any], visible_to: list[str] \| tuple[str, ...], parent: Mapping[str, Any]) -> bool` |  |
| `Recorder.validate_closed_trace_outcome` | method | `Recorder.validate_closed_trace_outcome(self, *, time: str, kind: str, actor: str \| None, parent_ids: list[str] \| tuple[str, ...], details: Mapping[str, Any], visible_to: list[str] \| tuple[str, ...]) -> None` |  |
| `Recorder.validate_closed_actorless_physical_fact` | method | `Recorder.validate_closed_actorless_physical_fact(self, *, time: str, kind: str, actor: str \| None, parent_ids: list[str] \| tuple[str, ...], details: Mapping[str, Any], visible_to: list[str] \| tuple[str, ...]) -> None` | ⚠️ 巨型函数，见 @section 导航 |
| `Recorder._current_object_state` | method | `Recorder._current_object_state(self, object_id: str) -> dict[str, Any]` |  |
| `Recorder.validate_closed_t3_sensory_source` | method | `Recorder.validate_closed_t3_sensory_source(self, *, time: str, kind: str, actor: str \| None, parent_ids: list[str] \| tuple[str, ...], details: Mapping[str, Any], visible_to: list[str] \| tuple[str, ...]) -> None` |  |
| `Recorder.validate_closed_recall_event` | method | `Recorder.validate_closed_recall_event(self, *, time: str, kind: str, actor: str \| None, parent_ids: list[str] \| tuple[str, ...], details: Mapping[str, Any], visible_to: list[str] \| tuple[str, ...]) -> None` |  |
| `Recorder.validate_observation_parents` | method | `Recorder.validate_observation_parents(self, *, time: str, kind: str, actor: str, parent_ids: list[str] \| tuple[str, ...], details: Mapping[str, Any], visible_to: list[str] \| tuple[str, ...]) -> None` |  |
| `Recorder._ancestor_events` | method | `Recorder._ancestor_events(self, parent_ids: list[str] \| tuple[str, ...]) -> list[dict[str, Any]]` |  |
| `Recorder.require_t3_time_ancestor` | method | `Recorder.require_t3_time_ancestor(self, *, actor: str, time: str, parent_ids: list[str] \| tuple[str, ...]) -> None` |  |
| `Recorder.add` | method | `Recorder.add(self, *, time: str, kind: str, actor: str \| None, parent_ids: list[str] \| tuple[str, ...], details: Mapping[str, Any] \| None=None, world_delta: Mapping[str, Any] \| None=None, visible_to: list[str] \| tuple[str, ...]=(), _capability: object \| None=None) -> str` | ⚠️ 巨型函数，见 @section 导航 |
| `World` | class | `class World` |  |
| `World.initial` | method | `World.initial(cls) -> 'World'` |  |
| `World.clone` | method | `World.clone(self) -> 'World'` |  |
| `World.elapse_interval` | method | `World.elapse_interval(self, recorder: Recorder, *, time: str, parent_ids: list[str]) -> str` |  |
| `World.move_object` | method | `World.move_object(self, recorder: Recorder, *, time: str, actor: str, object_id: str, source: str, destination: str, parent_ids: list[str], visible_to: list[str] \| tuple[str, ...]=(), kind: str='object_move') -> str` |  |
| `World.consume_water` | method | `World.consume_water(self, recorder: Recorder, *, time: str, actor: str, object_id: str, source: str, parent_ids: list[str], visible_to: list[str] \| tuple[str, ...]=()) -> str` |  |
| `World.add_body_gap` | method | `World.add_body_gap(self, recorder: Recorder, *, time: str, actor: str, dimension: str, amount: int, cause_kind: str, parent_ids: list[str], visible_to: list[str] \| tuple[str, ...]=()) -> str` |  |
| `World.set_route` | method | `World.set_route(self, recorder: Recorder, *, time: str, open_state: bool, parent_ids: list[str]) -> str` |  |
| `World.move_person` | method | `World.move_person(self, recorder: Recorder, *, time: str, actor: str, source: str, destination: str, parent_ids: list[str]) -> str` |  |
| `World.allocate_time` | method | `World.allocate_time(self, recorder: Recorder, *, time: str, actor: str, activity: str, parent_ids: list[str]) -> str` |  |
| `World.hard_account` | method | `World.hard_account(self) -> dict[str, Any]` |  |
| `World.hard_account_hash` | method | `World.hard_account_hash(self) -> str` |  |
| `World.assert_conservation` | method | `World.assert_conservation(self, recorder: Recorder \| None=None) -> None` |  |
