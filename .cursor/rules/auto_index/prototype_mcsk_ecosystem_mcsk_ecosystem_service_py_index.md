# prototype/mcsk_ecosystem/mcsk_ecosystem/service.py 函数索引

> 确定性生成 | 总行数: 1662 | 定义数: 54 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require_tick` | function | `_require_tick(value: Any, label: str='tick') -> int` |  |
| `_event_ids` | function | `_event_ids(value: Any, known_ids: set[str]) -> list[str]` |  |
| `_event_ids.<locals>.visit` | nested_function | `_event_ids.<locals>.visit(item: Any) -> None` |  |
| `_numeric_delta` | function | `_numeric_delta(before: Any, after: Any) -> Any` |  |
| `_Source` | class | `class _Source` |  |
| `_View` | class | `class _View` |  |
| `_View.event_index` | method | `_View.event_index(self) -> dict[str, dict[str, Any]]` |  |
| `_ExperimentReport` | class | `class _ExperimentReport` |  |
| `EcosystemObserverService` | class | `class EcosystemObserverService` |  |
| `EcosystemObserverService.__init__` | method | `EcosystemObserverService.__init__(self, engine: EcosystemEngine \| None=None, *, run_id: str='live', allow_advance: bool=True, manifest: Mapping[str, Any] \| None=None, archives: Mapping[str, str \| Path \| RunArchive] \| None=None) -> None` |  |
| `EcosystemObserverService.from_archive` | method | `EcosystemObserverService.from_archive(cls, archive: str \| Path \| RunArchive, *, run_id: str \| None=None, resumable: bool=False) -> 'EcosystemObserverService'` |  |
| `EcosystemObserverService.register_archive` | method | `EcosystemObserverService.register_archive(self, run_id: str, archive: str \| Path \| RunArchive) -> dict[str, Any]` |  |
| `EcosystemObserverService.register_experiment_report` | method | `EcosystemObserverService.register_experiment_report(self, experiment: Any) -> dict[str, Any]` |  |
| `EcosystemObserverService._experiment_report_index` | method | `EcosystemObserverService._experiment_report_index(self) -> list[dict[str, Any]]` |  |
| `EcosystemObserverService._live_commitment` | method | `EcosystemObserverService._live_commitment(self) -> tuple[int, str, str]` |  |
| `EcosystemObserverService._read_guard` | method | `EcosystemObserverService._read_guard(self)` |  |
| `EcosystemObserverService._primary_source` | method | `EcosystemObserverService._primary_source(self) -> _Source` |  |
| `EcosystemObserverService._replay` | method | `EcosystemObserverService._replay(source: _Source, tick: int \| None) -> _View` |  |
| `EcosystemObserverService._view` | method | `EcosystemObserverService._view(self, tick: int \| None) -> _View` |  |
| `EcosystemObserverService.game_snapshot` | method | `EcosystemObserverService.game_snapshot(self, scene_id: str \| None=None, step: int \| None=None) -> dict[str, Any]` |  |
| `EcosystemObserverService.game_events` | method | `EcosystemObserverService.game_events(self, after_sequence: int=0, limit: int=100) -> dict[str, Any]` |  |
| `EcosystemObserverService._state_projection` | method | `EcosystemObserverService._state_projection(view: _View) -> dict[str, Any]` |  |
| `EcosystemObserverService.world_summary` | method | `EcosystemObserverService.world_summary(self, tick: int \| None) -> dict[str, Any]` |  |
| `EcosystemObserverService.world_story` | method | `EcosystemObserverService.world_story(self, tick: int \| None) -> dict[str, Any]` |  |
| `EcosystemObserverService.people` | method | `EcosystemObserverService.people(self, tick: int \| None) -> dict[str, Any]` |  |
| `EcosystemObserverService._civilization_audit_projection` | method | `EcosystemObserverService._civilization_audit_projection(view: _View) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `EcosystemObserverService._civilization_audit_projection.<locals>.payload_contains` | nested_function | `EcosystemObserverService._civilization_audit_projection.<locals>.payload_contains(value: Any, reference: str) -> bool` |  |
| `EcosystemObserverService._civilization_audit_projection.<locals>.physical_evidence` | nested_function | `EcosystemObserverService._civilization_audit_projection.<locals>.physical_evidence(references: set[str], kinds: set[str]) -> list[str]` |  |
| `EcosystemObserverService._civilization_audit_projection.<locals>.ordered_union` | nested_function | `EcosystemObserverService._civilization_audit_projection.<locals>.ordered_union(*groups: list[str]) -> list[str]` |  |
| `EcosystemObserverService.civilization_summary` | method | `EcosystemObserverService.civilization_summary(self, tick: int \| None) -> dict[str, Any]` |  |
| `EcosystemObserverService.person_civilization` | method | `EcosystemObserverService.person_civilization(self, actor_id: str, tick: int \| None) -> dict[str, Any]` |  |
| `EcosystemObserverService._safe_participant` | method | `EcosystemObserverService._safe_participant(event: Mapping[str, Any], actor_id: str) -> bool` |  |
| `EcosystemObserverService._subject_access` | method | `EcosystemObserverService._subject_access(cls, events: tuple[dict[str, Any], ...], actor_id: str, *, as_of_tick: int \| None=None, as_of_position: tuple[int, int] \| None=None) -> tuple[dict[str, str], dict[str, list[dict[str, Any]]]]` |  |
| `EcosystemObserverService._filtered_person_story` | method | `EcosystemObserverService._filtered_person_story(events: tuple[dict[str, Any], ...], actor_id: str, tick: int) -> dict[str, Any]` |  |
| `EcosystemObserverService.person_story` | method | `EcosystemObserverService.person_story(self, actor_id: str, tick: int \| None) -> dict[str, Any]` |  |
| `EcosystemObserverService.timeline` | method | `EcosystemObserverService.timeline(self, from_tick: int, to_tick: int) -> dict[str, Any]` |  |
| `EcosystemObserverService._belief_records` | method | `EcosystemObserverService._belief_records(view: _View, *, start_tick: int=0) -> list[dict[str, Any]]` |  |
| `EcosystemObserverService._action_records` | method | `EcosystemObserverService._action_records(view: _View, *, start_tick: int=0) -> list[dict[str, Any]]` |  |
| `EcosystemObserverService._interaction_records` | method | `EcosystemObserverService._interaction_records(view: _View, *, start_tick: int=0) -> list[dict[str, Any]]` |  |
| `EcosystemObserverService._slice_payload` | method | `EcosystemObserverService._slice_payload(cls, view: _View, *, start_tick: int=0) -> dict[str, Any]` |  |
| `EcosystemObserverService.slice_view` | method | `EcosystemObserverService.slice_view(self, tick: int \| None, window: tuple[int, int] \| None) -> dict[str, Any]` |  |
| `EcosystemObserverService._audit_event_dto` | method | `EcosystemObserverService._audit_event_dto(event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `EcosystemObserverService._subject_event_dto` | method | `EcosystemObserverService._subject_event_dto(event: Mapping[str, Any], mode: str, access: Mapping[str, str], projections: Mapping[str, list[dict[str, Any]]]) -> dict[str, Any]` |  |
| `EcosystemObserverService.event_detail` | method | `EcosystemObserverService.event_detail(self, event_id: str, viewer_mode: str, *, knowledge_anchor_event_id: str \| None=None, _source: _Source \| None=None) -> dict[str, Any]` |  |
| `EcosystemObserverService.report_event_detail` | method | `EcosystemObserverService.report_event_detail(self, run_id: str, event_id: str, viewer_mode: str, knowledge_anchor_event_id: str \| None=None) -> dict[str, Any]` |  |
| `EcosystemObserverService._source_for_operand` | method | `EcosystemObserverService._source_for_operand(self, operand: Mapping[str, Any]) -> _Source` |  |
| `EcosystemObserverService._comparison_projection` | method | `EcosystemObserverService._comparison_projection(view: _View) -> dict[str, Any]` |  |
| `EcosystemObserverService.compare` | method | `EcosystemObserverService.compare(self, left: Mapping[str, Any], right: Mapping[str, Any]) -> dict[str, Any]` |  |
| `EcosystemObserverService.control` | method | `EcosystemObserverService.control(self, action: str, value: int) -> dict[str, Any]` |  |
| `create_service` | function | `create_service() -> EcosystemObserverService` |  |
| `create_civilization_demo_service` | function | `create_civilization_demo_service() -> EcosystemObserverService` |  |
| `create_game_acceptance_service` | function | `create_game_acceptance_service() -> EcosystemObserverService` |  |
| `create_mine_world_service` | function | `create_mine_world_service() -> EcosystemObserverService` |  |
| `create_archive_service` | function | `create_archive_service(archive: str \| Path \| RunArchive, *, resumable: bool=False) -> EcosystemObserverService` |  |
