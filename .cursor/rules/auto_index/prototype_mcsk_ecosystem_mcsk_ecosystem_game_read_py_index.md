# prototype/mcsk_ecosystem/mcsk_ecosystem/game_read.py 函数索引

> 确定性生成 | 总行数: 1326 | 定义数: 27 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_identifier` | function | `_identifier(value: Any, label: str) -> str` |  |
| `_public_id` | function | `_public_id(value: Any, label: str) -> str` |  |
| `_u64` | function | `_u64(value: Any, label: str) -> int` |  |
| `_ProjectionContext` | class | `class _ProjectionContext` |  |
| `_ProjectionContext.scene_ids` | method | `_ProjectionContext.scene_ids(self) -> frozenset[str]` |  |
| `_projection_context` | function | `_projection_context(config: Mapping[str, Any]) -> _ProjectionContext` |  |
| `_validate_event_prefix` | function | `_validate_event_prefix(events: Sequence[Mapping[str, Any]], state: Mapping[str, Any]) -> None` |  |
| `_validate_state_static` | function | `_validate_state_static(context: _ProjectionContext, state: Mapping[str, Any]) -> tuple[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]]` |  |
| `_actor_scene_id` | function | `_actor_scene_id(actor: Mapping[str, Any], *, actor_id: str, locations: Mapping[str, Any], spaces: Mapping[str, Any]) -> str` |  |
| `_validated_pending_move` | function | `_validated_pending_move(raw_pending: Any, *, actor_id: str, actor_scene_id: str, actor: Mapping[str, Any], context: _ProjectionContext) -> dict[str, Any] \| None` |  |
| `_current_action` | function | `_current_action(event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_hidden_sender_lineage` | function | `_hidden_sender_lineage(events: Sequence[Mapping[str, Any]]) -> frozenset[str]` |  |
| `_actions_for_events` | function | `_actions_for_events(events: Sequence[Mapping[str, Any]], hidden_sender_event_ids: frozenset[str]) -> dict[str, dict[str, Any]]` |  |
| `_update_action` | function | `_update_action(actions: dict[str, dict[str, Any]], event: Mapping[str, Any], hidden_sender_event_ids: frozenset[str]) -> None` |  |
| `_object_record` | function | `_object_record(state: Mapping[str, Any], *, object_id: str, actors: Mapping[str, Any], locations: Mapping[str, Any], spaces: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_expression_records` | function | `_expression_records(context: _ProjectionContext, state: Mapping[str, Any], *, actors: Mapping[str, Any], locations: Mapping[str, Any], spaces: Mapping[str, Any], event_index: Mapping[str, Mapping[str, Any]]) -> dict[str, dict[str, Any]]` |  |
| `_entity_projection` | function | `_entity_projection(context: _ProjectionContext, state: Mapping[str, Any], actions: Mapping[str, Mapping[str, Any]], event_index: Mapping[str, Mapping[str, Any]]) -> dict[str, dict[str, dict[str, Any]]]` |  |
| `_empty_entity_projection` | function | `_empty_entity_projection() -> dict[str, dict[str, dict[str, Any]]]` |  |
| `_entity_changes` | function | `_entity_changes(before: Mapping[str, Mapping[str, Mapping[str, Any]]], after: Mapping[str, Mapping[str, Mapping[str, Any]]], *, redacted_actor_id: str \| None) -> list[dict[str, Any]]` |  |
| `_direct_reason` | function | `_direct_reason(event: Mapping[str, Any]) -> str \| None` |  |
| `_event_reason` | function | `_event_reason(event: Mapping[str, Any], event_index: Mapping[str, Mapping[str, Any]]) -> str \| None` |  |
| `_event_scene_id` | function | `_event_scene_id(event: Mapping[str, Any], after_entities: Mapping[str, Mapping[str, Mapping[str, Any]]], state: Mapping[str, Any]) -> str \| None` |  |
| `_parent_summary` | function | `_parent_summary(event: Mapping[str, Any], *, actor_id: str \| None, actor: Mapping[str, Any] \| None, scene_id: str \| None, scene: Mapping[str, Any] \| None, reason: str \| None) -> dict[str, Any]` |  |
| `_event_dto` | function | `_event_dto(event: Mapping[str, Any], *, before_entities: Mapping[str, Mapping[str, Mapping[str, Any]]], after_entities: Mapping[str, Mapping[str, Mapping[str, Any]]], after_state: Mapping[str, Any], event_index: Mapping[str, Mapping[str, Any]], parent_summaries: Mapping[str, Mapping[str, Any]], hidden_sender_event_ids: frozenset[str]) -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `project_game_snapshot` | function | `project_game_snapshot(*, run_id: str, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any], selected_scene_id: str \| None=None) -> dict[str, Any]` |  |
| `project_game_events` | function | `project_game_events(*, run_id: str, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], after_sequence: int=0, limit: int=100) -> dict[str, Any]` |  |
