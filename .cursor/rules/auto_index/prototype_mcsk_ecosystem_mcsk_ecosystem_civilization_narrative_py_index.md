# prototype/mcsk_ecosystem/mcsk_ecosystem/civilization_narrative.py 函数索引

> 确定性生成 | 总行数: 752 | 定义数: 19 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_actor_text` | function | `_actor_text(value: Any) -> str` |  |
| `_object_text` | function | `_object_text(value: Any) -> str` |  |
| `_space_text` | function | `_space_text(value: Any) -> str` |  |
| `_location_id_text` | function | `_location_id_text(value: Any) -> str` |  |
| `_physical_form_text` | function | `_physical_form_text(value: Any) -> str` |  |
| `_scalar_text` | function | `_scalar_text(value: Any) -> str` |  |
| `_record_text` | function | `_record_text(value: Any) -> str` |  |
| `_target_text` | function | `_target_text(value: Any) -> str` |  |
| `_location_text` | function | `_location_text(value: Any) -> str` |  |
| `_operation_text` | function | `_operation_text(value: Any) -> str` |  |
| `is_subject_safe_participant` | function | `is_subject_safe_participant(event: Mapping[str, Any], viewer_id: str) -> bool` |  |
| `subject_event_visibility` | function | `subject_event_visibility(events: Sequence[Mapping[str, Any]], viewer_id: str, as_of_tick: int) -> tuple[dict[str, str], dict[str, Mapping[str, Any]]]` |  |
| `subject_story_primary_allowed` | function | `subject_story_primary_allowed(visibility_mode: str) -> bool` |  |
| `_render_object_seed` | function | `_render_object_seed(event: Mapping[str, Any]) -> str` |  |
| `_render_space_seed` | function | `_render_space_seed(event: Mapping[str, Any]) -> str` |  |
| `_render_observation` | function | `_render_observation(event: Mapping[str, Any]) -> str` |  |
| `_render_interpretation` | function | `_render_interpretation(event: Mapping[str, Any]) -> str` |  |
| `_render_practice_memory` | function | `_render_practice_memory(event: Mapping[str, Any]) -> str` |  |
| `render_civilization_event` | function | `render_civilization_event(event: Mapping[str, Any], *, viewer_id: str \| None) -> str \| None` |  |
