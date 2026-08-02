# m_runtime_design\reference_runtime.py 函数索引

> 自动生成于 2026-07-20 | 总行数: 946 | 函数数: 32 | 语言: python
> **本文件由 code-indexer 脚本自动生成，严禁手动编辑。**

## 函数列表

> 定位方式：在源文件中 `grep -n "函数名"` 即可跳转，行号不在此列出（行号随代码变化而失效）。

| 函数名 | 类型 | 签名 | 备注 |
|--------|------|------|------|
| RuntimeContractError | class | `RuntimeContractError()` |  |
| _reject_constant | function | `_reject_constant(value: str)` |  |
| _unique_object | function | `_unique_object(pairs: list[tuple[str, Any]])` |  |
| load_json_strict | function | `load_json_strict(path: Path)` |  |
| canonical_json_bytes | function | `canonical_json_bytes(value: Any)` |  |
| sha256_json | function | `sha256_json(value: Any)` |  |
| _require | function | `_require(condition: bool, message: str)` |  |
| _require_exact_fields | function | `_require_exact_fields(value: Mapping[str, Any], expected: set[str], label: str)` |  |
| _require_nonempty_string | function | `_require_nonempty_string(value: Any, label: str)` |  |
| _require_u64 | function | `_require_u64(value: Any, label: str)` |  |
| _require_tick | function | `_require_tick(value: Any, label: str)` |  |
| _require_sha256 | function | `_require_sha256(value: Any, label: str)` |  |
| validate_consumer_policy | function | `validate_consumer_policy(policy: Mapping[str, Any])` |  |
| _validate_perceived_event | function | `_validate_perceived_event(perceived_event: Mapping[str, Any])` |  |
| _source_memory_identity | function | `_source_memory_identity(perceived_event: Mapping[str, Any])` |  |
| _validate_memory_cause_record | function | `_validate_memory_cause_record(cause_record: Mapping[str, Any])` |  |
| form_source_memory_event | function | `form_source_memory_event(perceived_event: Mapping[str, Any], priority_u64: int, consumer_policy: Mapping[)` |  |
| make_memory_update_event | function | `make_memory_update_event(*, memory_event_id: str, event_kind: str, state_id: str, owner_actor_id: str, ca)` |  |
| _validate_memory_event | function | `_validate_memory_event(event: Mapping[str, Any])` |  |
| reduce_source_memory_events | function | `reduce_source_memory_events(memory_events: Sequence[Mapping[str, Any]], perceived_source_events: Sequence[Ma)` |  |
| _validate_memory_state | function | `_validate_memory_state(state: Mapping[str, Any], consumer_policy: Mapping[str, Any])` |  |
| _validate_affordance | function | `_validate_affordance(affordance: Mapping[str, Any], consumer_policy: Mapping[str, Any])` |  |
| _validate_decision_context | function | `_validate_decision_context(context: Mapping[str, Any], consumer_policy: Mapping[str, Any])` |  |
| _canonical_decision_context | function | `_canonical_decision_context(context: Mapping[str, Any], consumer_policy: Mapping[str, Any])` |  |
| _validate_current_q_trace | function | `_validate_current_q_trace(current_q_trace: Mapping[str, Any], context: Mapping[str, Any], *, require_arriv)` |  |
| semantic_projection | function | `semantic_projection(candidate: Mapping[str, Any], consumer_policy: Mapping[str, Any])` |  |
| join_source_memory_with_fixed_q | function | `join_source_memory_with_fixed_q(decision_context: Mapping[str, Any], current_q_trace: Mapping[str, Any], retaine)` |  |
| _assemble_from_reduced_states | function | `_assemble_from_reduced_states(base_candidates: Sequence[Mapping[str, Any]], decision_context: Mapping[str, Any)` |  |
| _canonical_memory_provenance | function | `_canonical_memory_provenance(memory_events: Sequence[Mapping[str, Any]], perceived_source_events: Sequence[Ma)` |  |
| assemble_decision_envelope | function | `assemble_decision_envelope(base_candidates: Sequence[Mapping[str, Any]], decision_context: Mapping[str, Any)` |  |
| _build_parser | function | `_build_parser()` |  |
| main | function | `main(argv: Sequence[str] | None = None)` |  |
