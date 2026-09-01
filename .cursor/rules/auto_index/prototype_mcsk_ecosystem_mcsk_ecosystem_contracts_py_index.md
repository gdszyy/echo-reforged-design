# prototype/mcsk_ecosystem/mcsk_ecosystem/contracts.py 函数索引

> 确定性生成 | 总行数: 4948 | 定义数: 25 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 2 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `expected_primary_action_fact_kind` | function | `expected_primary_action_fact_kind(settlement_payload: Mapping[str, Any]) -> str \| None` |  |
| `expected_event_evidence_type` | function | `expected_event_evidence_type(kind: str) -> str` |  |
| `_mapping_keys` | function | `_mapping_keys(value: Any) -> list[str]` |  |
| `_validate_naturalistic_settled_payload` | function | `_validate_naturalistic_settled_payload(event: Mapping[str, Any]) -> None` |  |
| `_observable_practice_response_payload` | function | `_observable_practice_response_payload(event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_trace_token_values` | function | `_trace_token_values(payload: Mapping[str, Any], prefix: str) -> list[str]` |  |
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_require_identifier` | function | `_require_identifier(value: Any, label: str) -> str` |  |
| `_require_canonical_sha256` | function | `_require_canonical_sha256(value: Any, label: str) -> str` |  |
| `_require_u64` | function | `_require_u64(value: Any, label: str, *, positive: bool=False) -> int` |  |
| `_require_world_step` | function | `_require_world_step(value: Any, label: str) -> int` |  |
| `_has_any_fields` | function | `_has_any_fields(payload: Mapping[str, Any], fields: frozenset[str]) -> bool` |  |
| `_validate_conflict_claims` | function | `_validate_conflict_claims(value: Any, label: str) -> list[Mapping[str, Any]]` |  |
| `_validate_world_step_attempt_payload` | function | `_validate_world_step_attempt_payload(payload: Mapping[str, Any]) -> bool` |  |
| `_validate_pending_move_payload` | function | `_validate_pending_move_payload(value: Any, label: str, *, event_tick: int) -> Mapping[str, Any]` |  |
| `_validate_movement_result_payload` | function | `_validate_movement_result_payload(value: Any, label: str, *, event_tick: int, expect_completed: bool) -> Mapping[str, Any]` |  |
| `_walk_strings` | function | `_walk_strings(value: Any, path: str='$') -> list[tuple[str, str]]` |  |
| `assert_no_forbidden_generative_semantics` | function | `assert_no_forbidden_generative_semantics(value: Any) -> None` |  |
| `validate_event_shape` | function | `validate_event_shape(event: Mapping[str, Any]) -> None` |  |
| `validate_direct_parent_kinds` | function | `validate_direct_parent_kinds(kind: str, parent_kinds: set[str]) -> None` |  |
| `_require_coordination_pack_ref` | function | `_require_coordination_pack_ref(value: Any, pack_kind: str) -> None` |  |
| `_validate_action_fact_commitment` | function | `_validate_action_fact_commitment(event: Mapping[str, Any], settlement: Mapping[str, Any]) -> None` | ⚠️ 巨型函数，见 @section 导航 |
| `_root_object_context` | function | `_root_object_context(root_payload: Mapping[str, Any], object_id: str) -> dict[str, Any]` |  |
| `_validate_world_step_resolution` | function | `_validate_world_step_resolution(event: Mapping[str, Any], parents: Sequence[Mapping[str, Any]]) -> None` |  |
| `validate_event_semantics` | function | `validate_event_semantics(event: Mapping[str, Any], parents: Sequence[Mapping[str, Any]]) -> None` | ⚠️ 巨型函数，见 @section 导航 |

## 调用对象内部节点（@section）

| 所属调用对象 | 节点标记 | 说明 |
|---|---|---|
| `validate_event_semantics` | `@section:clock_world_step_and_seed_events` | 时钟、世界步解析与初始物理事实 |
| `validate_event_semantics` | `@section:actor_profile_seed_events` | 居民决策画像的种子承诺 |
| `validate_event_semantics` | `@section:resident_learning_events` | M5 私有来源、规则版本与检索生命周期 |
| `validate_event_semantics` | `@section:resident_coordination_events` | M7B per-person evidence chains |
| `validate_event_semantics` | `@section:adult_prior_and_rule_seed_events` | M4B 成人先验、规则与纯调节评估 |
| `validate_event_semantics` | `@section:resident_relation_events` | M6 private source, attribution, edge, and lifecycle |
| `validate_event_semantics` | `@section:resident_threat_events` | M7A intent/contact/body/resource/observe/attribute separation |
| `validate_event_semantics` | `@section:observation_evidence_events` | 观察投影与直接证据约束 |
| `validate_event_semantics` | `@section:interpretation_evidence_events` | 私有解释与观察投影的一致性 |
| `validate_event_semantics` | `@section:belief_memory_and_current_cue_events` | 信念、来源记忆与当前线索约束 |
| `validate_event_semantics` | `@section:candidate_and_selection_events` | 候选集合、承诺与选择校验 |
| `validate_event_semantics` | `@section:action_attempt_and_settlement_events` | 行动尝试、世界步仲裁与结算绑定 |
| `validate_event_semantics` | `@section:world_mutation_and_signal_arrival_events` | 世界变更事实与信号到达校验 |
| `validate_event_semantics` | `@section:practice_memory_events` | 实践记忆记录、修订与遗忘 |
| `validate_event_semantics` | `@section:claims_expectations_and_preparation_events` | 主张、预期、准备与立场事件 |
| `validate_event_semantics` | `@section:lifecycle_and_environment_events` | 生命周期与环境尝试及结算 |

## 文件级节点（@section）

| 节点标记 | 说明 |
|---|---|
| `@section:event_schema_and_taxonomy` | 事件结构、种类与动作事实分类 |
| `@section:causal_parent_and_role_tables` | 事件父级、阶段、作用域与系统生产者约束 |
| `@section:observable_response_projection` | 可观察实践回应的公开投影 |
| `@section:semantic_guardrails_and_world_step_fields` | 禁止生成语义与世界步扩展字段 |
| `@section:event_envelope_validation` | 事件外壳、角色与直接父级校验 |
| `@section:physical_fact_commitment_validation` | 行动结算与物理事实承诺绑定 |
| `@section:world_step_resolution_validation` | 世界步解析结果与全部尝试的确定性校验 |
| `@section:event_causal_semantics` | 各事件类型的载荷与因果语义校验 |
