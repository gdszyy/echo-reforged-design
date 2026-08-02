# prototype/mcsk_ecosystem/mcsk_ecosystem/civilization.py 函数索引

> 确定性生成 | 总行数: 3061 | 定义数: 66 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 2 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `visible_object_projection` | function | `visible_object_projection(state: Mapping[str, Any], object_id: str) -> dict[str, Any]` |  |
| `visible_signal_projection` | function | `visible_signal_projection(signal: Mapping[str, Any]) -> dict[str, Any]` |  |
| `visible_object_obstruction` | function | `visible_object_obstruction(state: Mapping[str, Any], actor_id: str, object_id: str) -> str \| None` |  |
| `observable_world_payload` | function | `observable_world_payload(event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_object` | function | `_object(object_id: str, display_name: str, object_kind: str, *, mass_u64: int, capacity_u64: int=0, location_kind: str, location_id: str, custodian_actor_id: str \| None=None, open_: bool \| None=None, locked: bool \| None=None, key_object_id: str \| None=None, mark_tokens: Sequence[str]=(), trace_medium: str='none') -> dict[str, Any]` |  |
| `default_civilization_section` | function | `default_civilization_section(*, actor_count: int) -> dict[str, Any]` |  |
| `validate_civilization_config` | function | `validate_civilization_config(value: Any, *, actor_count: int, location_ids: Iterable[str], allow_empty_spaces: bool=False) -> None` |  |
| `validate_civilization_config.<locals>.configured_total_mass` | nested_function | `validate_civilization_config.<locals>.configured_total_mass(object_id: str) -> int` |  |
| `build_civilization_initial_payload` | function | `build_civilization_initial_payload(value: Mapping[str, Any], *, actors: Sequence[Mapping[str, Any]], accounts: Sequence[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `object_total_mass` | function | `object_total_mass(state: Mapping[str, Any], object_id: str, _seen: set[str] \| None=None) -> int` |  |
| `carried_object_mass` | function | `carried_object_mass(state: Mapping[str, Any], actor_id: str) -> int` |  |
| `carried_fungible_mass` | function | `carried_fungible_mass(state: Mapping[str, Any], actor_id: str) -> int` |  |
| `carried_mass` | function | `carried_mass(state: Mapping[str, Any], actor_id: str) -> int` |  |
| `_object_context` | function | `_object_context(state: Mapping[str, Any], object_id: str) -> dict[str, Any]` |  |
| `resolve_object_context` | function | `resolve_object_context(state: Mapping[str, Any], object_id: str) -> dict[str, Any]` |  |
| `_carrier_for_location` | function | `_carrier_for_location(state: Mapping[str, Any], location: Mapping[str, Any]) -> str \| None` |  |
| `_blocked_targets` | function | `_blocked_targets(state: Mapping[str, Any], actor_id: str) -> list[str]` |  |
| `_object_subtree_ids` | function | `_object_subtree_ids(state: Mapping[str, Any], object_id: str) -> set[str]` |  |
| `_actor_carried_object_ids` | function | `_actor_carried_object_ids(state: Mapping[str, Any], actor_id: str) -> set[str]` |  |
| `_external_motion_blocker` | function | `_external_motion_blocker(state: Mapping[str, Any], actor_id: str, moving_object_ids: set[str]) -> str \| None` |  |
| `body_blocks_released_by_actor_motion` | function | `body_blocks_released_by_actor_motion(state: Mapping[str, Any], actor_id: str) -> list[str]` |  |
| `actor_motion_has_external_body_block` | function | `actor_motion_has_external_body_block(state: Mapping[str, Any], actor_id: str) -> bool` |  |
| `_body_blocks_released_by_object_motion` | function | `_body_blocks_released_by_object_motion(state: Mapping[str, Any], object_id: str) -> list[str]` |  |
| `object_accessible` | function | `object_accessible(state: Mapping[str, Any], actor_id: str, object_id: str) -> tuple[bool, str]` |  |
| `deterministic_actor_profile` | function | `deterministic_actor_profile(seed: int, actor_id: str) -> dict[str, int]` |  |
| `_copy_operation_from_visible_source` | function | `_copy_operation_from_visible_source(operation: Mapping[str, Any], profile: Mapping[str, int]) -> tuple[str, dict[str, Any], dict[str, Any]]` |  |
| `_signal_reading` | function | `_signal_reading(signal: Mapping[str, Any] \| None) -> tuple[str, list[str]]` |  |
| `_parse_mark_tokens` | function | `_parse_mark_tokens(tokens: Sequence[str]) -> tuple[dict[str, str] \| None, dict[str, Any] \| None]` |  |
| `_candidate` | function | `_candidate(*, signature: str, primitive: str, operation_intent: str, local_change: str, expected_observable: str, target_actor_id: str) -> dict[str, Any]` |  |
| `CivilizationRuntime` | class | `class CivilizationRuntime` |  |
| `CivilizationRuntime.__init__` | method | `CivilizationRuntime.__init__(self, engine: 'EcosystemEngine') -> None` |  |
| `CivilizationRuntime.state` | method | `CivilizationRuntime.state(self) -> dict[str, Any]` |  |
| `CivilizationRuntime.bootstrap_initial_facts` | method | `CivilizationRuntime.bootstrap_initial_facts(self) -> None` |  |
| `CivilizationRuntime._space_occupants` | method | `CivilizationRuntime._space_occupants(self, space_id: str) -> list[str]` |  |
| `CivilizationRuntime._advance_time` | method | `CivilizationRuntime._advance_time(self) -> dict[str, Any]` |  |
| `CivilizationRuntime.elapse` | method | `CivilizationRuntime.elapse(self, ticks: int) -> None` |  |
| `CivilizationRuntime._boundary` | method | `CivilizationRuntime._boundary(self, actor_id: str, time_event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `CivilizationRuntime._object_visible_from_context` | method | `CivilizationRuntime._object_visible_from_context(self, object_id: str, *, location_id: str, space_id: str \| None) -> bool` |  |
| `CivilizationRuntime._event_visible_from_context` | method | `CivilizationRuntime._event_visible_from_context(self, actor_id: str, event: Mapping[str, Any], *, location_id: str, space_id: str \| None) -> bool` |  |
| `CivilizationRuntime._event_is_locally_visible` | method | `CivilizationRuntime._event_is_locally_visible(self, actor_id: str, event: Mapping[str, Any]) -> bool` |  |
| `CivilizationRuntime._actor_context_before_sequence` | method | `CivilizationRuntime._actor_context_before_sequence(self, actor_id: str, sequence: int) -> tuple[str, str \| None] \| None` |  |
| `CivilizationRuntime._event_was_locally_visible` | method | `CivilizationRuntime._event_was_locally_visible(self, actor_id: str, event: Mapping[str, Any]) -> bool` |  |
| `CivilizationRuntime._is_current_persistent_fact` | method | `CivilizationRuntime._is_current_persistent_fact(self, event_id: str) -> bool` |  |
| `CivilizationRuntime._observation` | method | `CivilizationRuntime._observation(self, actor_id: str, time_event: Mapping[str, Any], evidence_event_ids: Sequence[str], projection: Mapping[str, Any], *, perception_mode: str) -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `CivilizationRuntime._source_material` | method | `CivilizationRuntime._source_material(self, actor_id: str, *, source_object_id: str \| None, source_event_id: str \| None, cue: Mapping[str, str] \| None) -> tuple[str, str, str, list[str], dict[str, str], dict[str, Any], dict[str, Any]]` |  |
| `CivilizationRuntime.observe_practice_source` | method | `CivilizationRuntime.observe_practice_source(self, actor_id: str, *, source_object_id: str \| None=None, source_event_id: str \| None=None, cue: Mapping[str, str] \| None=None, response_event_id: str \| None=None) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `CivilizationRuntime.forget_practice` | method | `CivilizationRuntime.forget_practice(self, actor_id: str, fragment_id: str) -> dict[str, Any]` |  |
| `CivilizationRuntime._target_fact` | method | `CivilizationRuntime._target_fact(self, actor_id: str, target: Mapping[str, str]) -> tuple[str, dict[str, Any]]` |  |
| `CivilizationRuntime.form_claim` | method | `CivilizationRuntime.form_claim(self, actor_id: str, *, target: Mapping[str, str], assertion: Mapping[str, Any]) -> dict[str, Any]` |  |
| `CivilizationRuntime.record_response_expectation` | method | `CivilizationRuntime.record_response_expectation(self, actor_id: str, *, target: Mapping[str, str], expected_response: Mapping[str, Any], evidence_event_ids: Sequence[str], certainty_u64: int=6) -> dict[str, Any]` |  |
| `CivilizationRuntime._cue_key` | method | `CivilizationRuntime._cue_key(cue: Mapping[str, Any]) -> str` |  |
| `CivilizationRuntime._visible_object_obstruction` | method | `CivilizationRuntime._visible_object_obstruction(self, actor_id: str, object_id: str) -> str \| None` |  |
| `CivilizationRuntime._cue_evidence` | method | `CivilizationRuntime._cue_evidence(self, actor_id: str, cue: Mapping[str, Any]) -> tuple[list[str], dict[str, Any]]` |  |
| `CivilizationRuntime._active_practice_for_cue` | method | `CivilizationRuntime._active_practice_for_cue(self, actor_id: str, cue: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `CivilizationRuntime._resolve_practice_operation` | method | `CivilizationRuntime._resolve_practice_operation(self, actor_id: str, cue: Mapping[str, Any], template: Mapping[str, Any]) -> dict[str, Any]` |  |
| `CivilizationRuntime._direct_physical_spec` | method | `CivilizationRuntime._direct_physical_spec(self, actor_id: str, cue: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `CivilizationRuntime._candidate_for_spec` | method | `CivilizationRuntime._candidate_for_spec(self, actor_id: str, cue: Mapping[str, Any], mode: str, spec: Mapping[str, Any]) -> dict[str, Any]` |  |
| `CivilizationRuntime._decision_options` | method | `CivilizationRuntime._decision_options(self, actor_id: str, cue: Mapping[str, Any], memory: Mapping[str, Any] \| None, interpretation: Mapping[str, Any]) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, list[str]]]` |  |
| `CivilizationRuntime._decision_options.<locals>.add` | nested_function | `CivilizationRuntime._decision_options.<locals>.add(mode: str, spec: Mapping[str, Any]) -> None` |  |
| `CivilizationRuntime._prepared_mode` | method | `CivilizationRuntime._prepared_mode(self, actor_id: str, cue: Mapping[str, Any], memory: Mapping[str, Any] \| None, interpretation: Mapping[str, Any]) -> tuple[str, dict[str, Any] \| None, dict[str, Any] \| None, dict[str, Any]]` |  |
| `CivilizationRuntime.decide` | method | `CivilizationRuntime.decide(self, actor_id: str, cue: Mapping[str, Any]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `CivilizationRuntime._key_is_carried` | method | `CivilizationRuntime._key_is_carried(self, actor_id: str, key_object_id: str \| None) -> bool` |  |
| `CivilizationRuntime._portal_accessible` | method | `CivilizationRuntime._portal_accessible(self, actor_id: str, object_id: str) -> bool` |  |
| `CivilizationRuntime._operation_is_feasible` | method | `CivilizationRuntime._operation_is_feasible(self, actor_id: str, spec: Mapping[str, Any]) -> tuple[bool, str]` |  |
| `CivilizationRuntime._apply_operation` | method | `CivilizationRuntime._apply_operation(self, actor_id: str, tick: int, settlement_event_id: str, spec: Mapping[str, Any]) -> dict[str, Any] \| None` |  |

## 调用对象内部节点（@section）

| 所属调用对象 | 节点标记 | 说明 |
|---|---|---|
| `CivilizationRuntime.observe_practice_source` | `@section:practice_source_resolution` | 解析来源、证据、线索与可见操作 |
| `CivilizationRuntime.observe_practice_source` | `@section:practice_response_evidence` | 校验具体回应及其因果和可见内容 |
| `CivilizationRuntime.observe_practice_source` | `@section:practice_observation_record` | 推进时间并记录实践来源观察 |
| `CivilizationRuntime.observe_practice_source` | `@section:practice_interpretation_revision` | 根据画像与回应决定首次解释或修订 |
| `CivilizationRuntime.observe_practice_source` | `@section:practice_fragment_commitment` | 构造可追溯的私有实践片段 |
| `CivilizationRuntime.observe_practice_source` | `@section:practice_memory_persistence` | 记录、修订或保留实践记忆头 |
| `CivilizationRuntime.decide` | `@section:cue_observation_and_interpretation` | 获取当前线索证据并形成私有解释 |
| `CivilizationRuntime.decide` | `@section:mode_and_preparation` | 结合画像、记忆、立场与预期形成准备模式 |
| `CivilizationRuntime.decide` | `@section:ordinary_candidate_generation` | 生成普通候选及其物理承诺 |
| `CivilizationRuntime.decide` | `@section:profile_weighted_selection` | 按准备模式与稳定画像权重选择候选 |
| `CivilizationRuntime.decide` | `@section:physical_attempt_and_settlement` | 校验物理可行性并提交尝试与结算 |
| `CivilizationRuntime.decide` | `@section:settled_fact_publication` | 仅为完成的行动发布公开事实 |

## 文件级节点（@section）

| 节点标记 | 说明 |
|---|---|
| `@section:civilization_schema_and_taxonomy` | 文明层物体、空间、线索与画像字段 |
| `@section:visible_world_projection` | 可见物体、信号与世界事件投影 |
| `@section:default_physical_world_seed` | 默认物体、空间与居民位置种子 |
| `@section:civilization_config_validation` | 文明层配置、引用与容量校验 |
| `@section:physical_context_and_access` | 物体质量、承载关系、阻挡与可达性 |
| `@section:actor_profiles_and_source_parsing` | 居民画像、可见来源复制与标记解析 |
| `@section:runtime_bootstrap_and_visibility` | 文明运行时初始化、时钟与局部可见性 |
| `@section:practice_source_learning` | 实践来源观察、解释、修订与留存 |
| `@section:private_memory_claims_and_expectations` | 私有记忆、主张与回应预期管理 |
| `@section:cue_interpretation_and_candidates` | 场景线索证据、实践激活与行动候选 |
| `@section:civilization_decision_pipeline` | 文明层观察、准备、选择、尝试与结算 |
| `@section:physical_feasibility_and_fact_publication` | 文明行动的物理校验与公开事实发布 |
