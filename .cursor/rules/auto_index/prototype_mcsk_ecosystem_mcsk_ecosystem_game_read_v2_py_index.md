# prototype/mcsk_ecosystem/mcsk_ecosystem/game_read_v2.py 函数索引

> 确定性生成 | 总行数: 1562 | 定义数: 33 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_exact` | function | `_exact(value: Any, fields: frozenset[str], label: str) -> Mapping[str, Any]` |  |
| `_identifier` | function | `_identifier(value: Any, label: str) -> str` |  |
| `_u64` | function | `_u64(value: Any, label: str) -> int` |  |
| `_sha256` | function | `_sha256(value: Any, label: str) -> str` |  |
| `source_for` | function | `source_for(*, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_integration_contract` | function | `validate_integration_contract(contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_game_read_v2_execution_seed_binding` | function | `validate_game_read_v2_execution_seed_binding(*, config: Mapping[str, Any], integration_contract: Mapping[str, Any]) -> None` |  |
| `_validate_request` | function | `_validate_request(request: Mapping[str, Any], *, actor_ids: frozenset[str], contract: Mapping[str, Any]) -> tuple[str, str, dict[str, Any]]` |  |
| `_validate_source` | function | `_validate_source(source: Mapping[str, Any], *, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any]) -> None` |  |
| `_validate_source_commitment` | function | `_validate_source_commitment(source: Mapping[str, Any], *, expected: Mapping[str, Any]) -> None` |  |
| `_validate_inputs` | function | `_validate_inputs(*, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any], request: Mapping[str, Any], integration_contract: Mapping[str, Any]) -> tuple[str, str, dict[str, Any], dict[str, Any]]` |  |
| `_validate_world_contract` | function | `_validate_world_contract(*, config: Mapping[str, Any], state: Mapping[str, Any], integration_contract: Mapping[str, Any]) -> tuple[frozenset[str], str, dict[str, Any]]` |  |
| `_validate_replay` | function | `_validate_replay(*, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any], expected_event_schema: str) -> None` |  |
| `_latest` | function | `_latest(events: Sequence[Mapping[str, Any]], kind: str, actor_id: str) -> Mapping[str, Any] \| None` |  |
| `_public_action` | function | `_public_action(events: Sequence[Mapping[str, Any]], actor_id: str) -> dict[str, Any] \| None` |  |
| `_belief_summaries` | function | `_belief_summaries(state: Mapping[str, Any], actor_id: str) -> list[dict[str, Any]]` |  |
| `_private_explanation` | function | `_private_explanation(*, actor_id: str, state: Mapping[str, Any], events: Sequence[Mapping[str, Any]], audit: bool) -> dict[str, Any]` |  |
| `_public_explanation` | function | `_public_explanation(actor_id: str, action: Mapping[str, Any] \| None) -> dict[str, Any]` |  |
| `_world_projection` | function | `_world_projection(*, config: Mapping[str, Any], state: Mapping[str, Any], events: Sequence[Mapping[str, Any]], view: str, scope: str) -> dict[str, Any]` |  |
| `_recognizers` | function | `_recognizers(events: Sequence[Mapping[str, Any]], *, parent_enabled: bool) -> list[dict[str, Any]]` |  |
| `validate_game_read_v2_snapshot` | function | `validate_game_read_v2_snapshot(snapshot: Mapping[str, Any]) -> dict[str, Any]` |  |
| `project_game_read_v2_snapshot` | function | `project_game_read_v2_snapshot(*, run_id: str, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any], request: Mapping[str, Any], integration_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_project_game_read_v2_snapshot_validated` | function | `_project_game_read_v2_snapshot_validated(*, run_id: str, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any], view: str, scope: str, selected_request: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_event_visible` | function | `_event_visible(event: Mapping[str, Any], view: str, scope: str) -> bool` |  |
| `_evidence_record` | function | `_evidence_record(event: Mapping[str, Any], view: str, scope: str) -> dict[str, Any]` |  |
| `validate_game_read_v2_evidence_detail` | function | `validate_game_read_v2_evidence_detail(detail: Mapping[str, Any]) -> dict[str, Any]` |  |
| `project_game_read_v2_evidence_page` | function | `project_game_read_v2_evidence_page(*, run_id: str, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any], request: Mapping[str, Any], integration_contract: Mapping[str, Any], after_sequence: int, limit: int) -> dict[str, Any]` |  |
| `project_game_read_v2_evidence_detail` | function | `project_game_read_v2_evidence_detail(*, run_id: str, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any], request: Mapping[str, Any], integration_contract: Mapping[str, Any], evidence_id: str) -> dict[str, Any]` |  |
| `_project_game_read_v2_evidence_detail_validated` | function | `_project_game_read_v2_evidence_detail_validated(*, run_id: str, events: Sequence[Mapping[str, Any]], view: str, scope: str, selected_request: Mapping[str, Any], evidence_id: str) -> dict[str, Any]` |  |
| `validate_game_read_v2_projection_batch` | function | `validate_game_read_v2_projection_batch(batch: Mapping[str, Any]) -> dict[str, Any]` |  |
| `project_game_read_v2_batch` | function | `project_game_read_v2_batch(*, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any], integration_contract: Mapping[str, Any], snapshot_jobs: Sequence[Mapping[str, Any]], evidence_detail_jobs: Sequence[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `unknown_redacted_evidence` | function | `unknown_redacted_evidence(*, reason_code: str, requested_partition: str) -> dict[str, Any]` |  |
