# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_information.py 函数索引

> 确定性生成 | 总行数: 1523 | 定义数: 34 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_require_exact` | function | `_require_exact(value: Any, fields: frozenset[str], label: str) -> Mapping[str, Any]` |  |
| `_require_string` | function | `_require_string(value: Any, label: str) -> str` |  |
| `_require_optional_string` | function | `_require_optional_string(value: Any, label: str) -> str \| None` |  |
| `_require_u64` | function | `_require_u64(value: Any, label: str) -> int` |  |
| `_require_hash` | function | `_require_hash(value: Any, label: str) -> str` |  |
| `stable_record_id` | function | `stable_record_id(prefix: str, material: Mapping[str, Any]) -> str` |  |
| `build_resident_information_contract` | function | `build_resident_information_contract(*, resident_parent_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_resident_information_contract` | function | `validate_resident_information_contract(contract: Mapping[str, Any], *, resident_parent_contract: Mapping[str, Any]) -> None` |  |
| `information_contract_commitment` | function | `information_contract_commitment(contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_fact_source_record` | function | `validate_fact_source_record(value: Any) -> Mapping[str, Any]` |  |
| `validate_personal_observation_record` | function | `validate_personal_observation_record(value: Any) -> Mapping[str, Any]` |  |
| `_validate_actor_path` | function | `_validate_actor_path(value: Any, *, label: str) -> list[str]` |  |
| `validate_message_record` | function | `validate_message_record(value: Any) -> Mapping[str, Any]` |  |
| `validate_delivery_record` | function | `validate_delivery_record(value: Any) -> Mapping[str, Any]` |  |
| `validate_receipt_record` | function | `validate_receipt_record(value: Any) -> Mapping[str, Any]` |  |
| `validate_relay_record` | function | `validate_relay_record(value: Any) -> Mapping[str, Any]` |  |
| `validate_direct_interaction_record` | function | `validate_direct_interaction_record(value: Any) -> Mapping[str, Any]` |  |
| `validate_information_lifecycle_record` | function | `validate_information_lifecycle_record(value: Any) -> Mapping[str, Any]` |  |
| `source_space_id` | function | `source_space_id(source_event: Mapping[str, Any], prior_events: Iterable[Mapping[str, Any]]) -> str \| None` |  |
| `build_fact_source_record` | function | `build_fact_source_record(source_event: Mapping[str, Any], *, space_id: str \| None) -> dict[str, Any]` |  |
| `actor_context_before_sequence` | function | `actor_context_before_sequence(events: Iterable[Mapping[str, Any]], actor_id: str, sequence: int) -> dict[str, Any] \| None` |  |
| `public_content_from_signal` | function | `public_content_from_signal(signal_event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_information_event_payload` | function | `validate_information_event_payload(event: Mapping[str, Any], parents: Sequence[Mapping[str, Any]]) -> None` |  |
| `initial_information_state` | function | `initial_information_state(contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `build_information_read_source` | function | `build_information_read_source(*, config: Mapping[str, Any], state: Mapping[str, Any], event_schema_version: str, journal_head_sequence_u64: int, journal_head_event_id: str, journal_head_hash: str, journal_sha256: str) -> dict[str, Any]` |  |
| `validate_information_read_source` | function | `validate_information_read_source(value: Any) -> Mapping[str, Any]` |  |
| `build_information_read_request` | function | `build_information_read_request(*, view: str, actor_scope: str, source: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_information_read_request` | function | `validate_information_read_request(value: Any) -> Mapping[str, Any]` |  |
| `_public_message` | function | `_public_message(record: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_public_relay` | function | `_public_relay(record: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_public_lifecycle` | function | `_public_lifecycle(record: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_audit_record` | function | `_audit_record(wrapper: Mapping[str, Any], event_by_id: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]` |  |
| `build_information_read_projection` | function | `build_information_read_projection(*, state: Mapping[str, Any], events: Iterable[Mapping[str, Any]], request: Mapping[str, Any], current_source: Mapping[str, Any]) -> dict[str, Any]` |  |

## 文件级节点（@section）

| 节点标记 | 说明 |
|---|---|
| `@section:versions_contract_and_event_kinds` | P1 精确版本、合同与事件分类 |
| `@section:exact_record_shapes` | 八类 P1 记录的 exact-key 校验 |
| `@section:source_and_historical_context` | 已结算事实根与发生时居民上下文重算 |
| `@section:event_payload_contracts` | P1 事件载荷的 journal 层 exact 校验 |
| `@section:state_shell_and_read_views` | append-only P1 状态与分别构造的三种视图 |
