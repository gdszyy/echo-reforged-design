# prototype/mcsk_ecosystem/mcsk_ecosystem/state.py 函数索引

> 确定性生成 | 总行数: 4731 | 定义数: 142 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_is_world_step_state` | function | `_is_world_step_state(state: Mapping[str, Any]) -> bool` |  |
| `_effective_carry_capacity` | function | `_effective_carry_capacity(state: Mapping[str, Any], actor_id: str) -> int` |  |
| `_validated_pending_move` | function | `_validated_pending_move(state: Mapping[str, Any], actor: Mapping[str, Any], value: Any) -> PendingMove` |  |
| `_recompute_movement_result` | function | `_recompute_movement_result(state: Mapping[str, Any], actor: Mapping[str, Any], value: Any, *, world_step: int) -> MoveProgressResult` |  |
| `_actor_private_shell` | function | `_actor_private_shell(*, include_decision_profile: bool=True) -> dict[str, Any]` |  |
| `_physical_context_for_location` | function | `_physical_context_for_location(state: Mapping[str, Any], location: Mapping[str, Any]) -> tuple[str, str \| None, str \| None]` |  |
| `_carrier_for_location` | function | `_carrier_for_location(state: Mapping[str, Any], location: Mapping[str, Any]) -> str \| None` |  |
| `_object_total_mass` | function | `_object_total_mass(state: Mapping[str, Any], object_id: str) -> int` |  |
| `_carried_mass` | function | `_carried_mass(state: Mapping[str, Any], actor_id: str) -> int` |  |
| `_blocked_targets` | function | `_blocked_targets(state: Mapping[str, Any], actor_id: str) -> list[str]` |  |
| `_object_subtree_ids` | function | `_object_subtree_ids(state: Mapping[str, Any], object_id: str) -> set[str]` |  |
| `_actor_carried_object_ids` | function | `_actor_carried_object_ids(state: Mapping[str, Any], actor_id: str) -> set[str]` |  |
| `_external_motion_blockers` | function | `_external_motion_blockers(state: Mapping[str, Any], actor_id: str, moving_object_ids: set[str]) -> list[str]` |  |
| `_actor_motion_release_targets` | function | `_actor_motion_release_targets(state: Mapping[str, Any], actor_id: str) -> list[str]` |  |
| `_object_motion_release_targets` | function | `_object_motion_release_targets(state: Mapping[str, Any], object_id: str) -> list[str]` |  |
| `_actor_can_reach_object` | function | `_actor_can_reach_object(state: Mapping[str, Any], actor: Mapping[str, Any], item: Mapping[str, Any]) -> bool` |  |
| `_object_is_accessible_to_actor` | function | `_object_is_accessible_to_actor(state: Mapping[str, Any], actor: Mapping[str, Any], object_id: str) -> bool` |  |
| `_object_visible_from_context` | function | `_object_visible_from_context(state: Mapping[str, Any], object_id: str, location_id: str, space_id: str \| None) -> bool` |  |
| `_event_visible_from_context` | function | `_event_visible_from_context(state: Mapping[str, Any], actor_id: str, event: Mapping[str, Any], location_id: str, space_id: str \| None) -> bool` |  |
| `_actor_context_before_sequence` | function | `_actor_context_before_sequence(state: Mapping[str, Any], events_by_id: Mapping[str, Mapping[str, Any]], actor_id: str, sequence: int) -> tuple[str, str \| None] \| None` |  |
| `_projection_contains_forbidden_world_bookkeeping` | function | `_projection_contains_forbidden_world_bookkeeping(value: Any) -> bool` |  |
| `_validate_civilization_projection_schema` | function | `_validate_civilization_projection_schema(payload: Mapping[str, Any], *, world_step: bool) -> None` |  |
| `_commitment_matches_decision_target` | function | `_commitment_matches_decision_target(state: Mapping[str, Any], commitment: Mapping[str, Any]) -> bool` |  |
| `_account_is_reachable` | function | `_account_is_reachable(state: Mapping[str, Any], actor: Mapping[str, Any], account: Mapping[str, Any]) -> bool` |  |
| `_account_physical_context` | function | `_account_physical_context(state: Mapping[str, Any], account: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_release_declared_body_blocks` | function | `_release_declared_body_blocks(state: dict[str, Any], expected: list[str], declared: Any, event_id: str) -> None` |  |
| `StateReducer` | class | `class StateReducer` |  |
| `StateReducer.__init__` | method | `StateReducer.__init__(self) -> None` |  |
| `StateReducer.apply` | method | `StateReducer.apply(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._record_actor_context` | method | `StateReducer._record_actor_context(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._context_before_sequence` | method | `StateReducer._context_before_sequence(self, actor_id: str, sequence: int) -> tuple[str, str \| None] \| None` |  |
| `StateReducer._initialize` | method | `StateReducer._initialize(self, payload: Mapping[str, Any], *, event_id: str) -> None` | ⚠️ 巨型函数，见 @section 导航 |
| `StateReducer._apply_time_advanced` | method | `StateReducer._apply_time_advanced(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resource_transferred` | method | `StateReducer._apply_resource_transferred(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resource_transformed` | method | `StateReducer._apply_resource_transformed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_ecology_exposure_recorded` | method | `StateReducer._apply_resident_ecology_exposure_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_actor_moved` | method | `StateReducer._apply_actor_moved(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_move_progressed` | method | `StateReducer._apply_move_progressed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_move_paused` | method | `StateReducer._apply_move_paused(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_move_cancelled` | method | `StateReducer._apply_move_cancelled(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_body_state_changed` | method | `StateReducer._apply_body_state_changed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_body_support_applied` | method | `StateReducer._apply_resident_body_support_applied(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_care_settled` | method | `StateReducer._apply_resident_care_settled(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_body_exposure_recorded` | method | `StateReducer._apply_resident_body_exposure_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_body_state_changed` | method | `StateReducer._apply_resident_body_state_changed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_actor_born` | method | `StateReducer._apply_actor_born(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_actor_grew` | method | `StateReducer._apply_actor_grew(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_actor_died` | method | `StateReducer._apply_actor_died(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_action_attempted` | method | `StateReducer._apply_action_attempted(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_signal_emitted` | method | `StateReducer._apply_signal_emitted(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_signal_arrived` | method | `StateReducer._apply_signal_arrived(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_physical_object_seeded` | method | `StateReducer._apply_physical_object_seeded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_physical_actor_seeded` | method | `StateReducer._apply_physical_actor_seeded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_physical_space_seeded` | method | `StateReducer._apply_physical_space_seeded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_object_relocated` | method | `StateReducer._apply_object_relocated(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_object_state_changed` | method | `StateReducer._apply_object_state_changed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_actor_space_changed` | method | `StateReducer._apply_actor_space_changed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_body_block_changed` | method | `StateReducer._apply_body_block_changed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_observation_recorded` | method | `StateReducer._apply_observation_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_interpretation_formed` | method | `StateReducer._apply_interpretation_formed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_actor_profile_seeded` | method | `StateReducer._apply_actor_profile_seeded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_adult_personality_seeded` | method | `StateReducer._apply_adult_personality_seeded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_adult_rules_seeded` | method | `StateReducer._apply_adult_rules_seeded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_adult_personality_assessed` | method | `StateReducer._apply_adult_personality_assessed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._learning_actor` | method | `StateReducer._learning_actor(self, event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `StateReducer._learning_memory_pack_and_ref` | method | `StateReducer._learning_memory_pack_and_ref(self) -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `StateReducer._require_learning_pack_ref` | method | `StateReducer._require_learning_pack_ref(self, supplied_ref: Mapping[str, Any], pack_kind: str) -> None` |  |
| `StateReducer._require_learning_pack_refs` | method | `StateReducer._require_learning_pack_refs(self, supplied_refs: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_rule_imported` | method | `StateReducer._apply_resident_rule_imported(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_learning_source_recorded` | method | `StateReducer._apply_resident_learning_source_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_rule_formed` | method | `StateReducer._apply_resident_rule_formed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_rule_revised` | method | `StateReducer._apply_resident_rule_revised(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_rule_lifecycle_changed` | method | `StateReducer._apply_resident_rule_lifecycle_changed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_rule_recalled` | method | `StateReducer._apply_resident_rule_recalled(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._relation_actor` | method | `StateReducer._relation_actor(self, event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `StateReducer._require_relation_pack_ref` | method | `StateReducer._require_relation_pack_ref(self, supplied_ref: Mapping[str, Any], pack_kind: str) -> None` |  |
| `StateReducer._apply_resident_relation_source_recorded` | method | `StateReducer._apply_resident_relation_source_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_relation_attribution_recorded` | method | `StateReducer._apply_resident_relation_attribution_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_relation_edge_updated` | method | `StateReducer._apply_resident_relation_edge_updated(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_relation_lifecycle_changed` | method | `StateReducer._apply_resident_relation_lifecycle_changed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._threat_actor` | method | `StateReducer._threat_actor(self, event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `StateReducer._apply_resident_threat_intent_recorded` | method | `StateReducer._apply_resident_threat_intent_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_threat_interpretation_recorded` | method | `StateReducer._apply_resident_threat_interpretation_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_threat_options_generated` | method | `StateReducer._apply_resident_threat_options_generated(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_attack_contact_resolved` | method | `StateReducer._apply_resident_attack_contact_resolved(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_threat_response_settled` | method | `StateReducer._apply_resident_threat_response_settled(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_threat_observation_recorded` | method | `StateReducer._apply_resident_threat_observation_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_threat_attribution_recorded` | method | `StateReducer._apply_resident_threat_attribution_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_threat_edge_updated` | method | `StateReducer._apply_resident_threat_edge_updated(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_threat_lifecycle_changed` | method | `StateReducer._apply_resident_threat_lifecycle_changed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._coordination_actor` | method | `StateReducer._coordination_actor(self, event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `StateReducer._apply_resident_coordination_proposal_recorded` | method | `StateReducer._apply_resident_coordination_proposal_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_coordination_received` | method | `StateReducer._apply_resident_coordination_received(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_coordination_interpreted` | method | `StateReducer._apply_resident_coordination_interpreted(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_coordination_response_claimed` | method | `StateReducer._apply_resident_coordination_response_claimed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_coordination_response_recorded` | method | `StateReducer._apply_resident_coordination_response_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_coordination_participation_recorded` | method | `StateReducer._apply_resident_coordination_participation_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_affiliation_claim_recorded` | method | `StateReducer._apply_resident_affiliation_claim_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_coordination_outcome_recorded` | method | `StateReducer._apply_resident_coordination_outcome_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_agency_knowledge_seeded` | method | `StateReducer._apply_agency_knowledge_seeded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_need_signals_derived` | method | `StateReducer._apply_need_signals_derived(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_goal_transitioned` | method | `StateReducer._apply_goal_transitioned(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_candidate_feasibility_assessed` | method | `StateReducer._apply_candidate_feasibility_assessed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_candidates_compared` | method | `StateReducer._apply_candidates_compared(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_belief_updated` | method | `StateReducer._apply_belief_updated(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_source_memory_recorded` | method | `StateReducer._apply_source_memory_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_memory_cause_recorded` | method | `StateReducer._apply_memory_cause_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_practice_memory_recorded` | method | `StateReducer._apply_practice_memory_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_practice_memory_revised` | method | `StateReducer._apply_practice_memory_revised(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_practice_memory_forgotten` | method | `StateReducer._apply_practice_memory_forgotten(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_claim_version_recorded` | method | `StateReducer._apply_claim_version_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_response_expectation_recorded` | method | `StateReducer._apply_response_expectation_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_action_prepared` | method | `StateReducer._apply_action_prepared(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_stance_recorded` | method | `StateReducer._apply_stance_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_current_q_received` | method | `StateReducer._apply_current_q_received(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_candidates_generated` | method | `StateReducer._apply_candidates_generated(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_candidate_selected` | method | `StateReducer._apply_candidate_selected(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._information_state` | method | `StateReducer._information_state(self) -> dict[str, Any]` |  |
| `StateReducer._information_prior_event` | method | `StateReducer._information_prior_event(self, event_id: str) -> dict[str, Any]` |  |
| `StateReducer._validated_information_fact_source` | method | `StateReducer._validated_information_fact_source(self, record: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `StateReducer._information_subject_key` | method | `StateReducer._information_subject_key(subject_kind: str, subject_id: str) -> str` |  |
| `StateReducer._information_subject` | method | `StateReducer._information_subject(self, subject_kind: str, subject_id: str) -> tuple[dict[str, Any], str, str, str \| None, int \| None]` |  |
| `StateReducer._store_information_fact_source` | method | `StateReducer._store_information_fact_source(self, information: dict[str, Any], record: Mapping[str, Any], event_id: str) -> None` |  |
| `StateReducer._apply_resident_information_fact_observed` | method | `StateReducer._apply_resident_information_fact_observed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._validate_information_signal_action` | method | `StateReducer._validate_information_signal_action(self, signal_event_id: str, settlement_event_id: str, actor_id: str) -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `StateReducer._expected_information_message` | method | `StateReducer._expected_information_message(self, *, sender_actor_id: str, signal: Mapping[str, Any], settlement: Mapping[str, Any], fact: Mapping[str, Any], direct_source_event_id: str, predecessor: Mapping[str, Any] \| None) -> dict[str, Any]` |  |
| `StateReducer._apply_resident_information_message_published` | method | `StateReducer._apply_resident_information_message_published(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_information_message_delivered` | method | `StateReducer._apply_resident_information_message_delivered(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_information_receipt_recorded` | method | `StateReducer._apply_resident_information_receipt_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_information_message_relayed` | method | `StateReducer._apply_resident_information_message_relayed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._information_co_parties` | method | `StateReducer._information_co_parties(source: Mapping[str, Any]) -> list[str] \| None` |  |
| `StateReducer._apply_resident_information_direct_interaction_recorded` | method | `StateReducer._apply_resident_information_direct_interaction_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_information_lifecycle` | method | `StateReducer._apply_information_lifecycle(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_information_public_lifecycle_recorded` | method | `StateReducer._apply_resident_information_public_lifecycle_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_information_private_lifecycle_recorded` | method | `StateReducer._apply_resident_information_private_lifecycle_recorded(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resident_information_subject_revised` | method | `StateReducer._apply_resident_information_subject_revised(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._private_owner` | method | `StateReducer._private_owner(self, event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `StateReducer.snapshot` | method | `StateReducer.snapshot(self) -> dict[str, Any]` |  |
| `StateReducer.snapshot_hash` | method | `StateReducer.snapshot_hash(self) -> str` |  |
| `StateReducer.from_verified_snapshot` | method | `StateReducer.from_verified_snapshot(cls, state: Mapping[str, Any], *, sequence: int, prior_events: Iterable[Mapping[str, Any]]) -> 'StateReducer'` |  |
| `StateReducer.replay` | method | `StateReducer.replay(cls, events: Iterable[Mapping[str, Any]], *, through_tick: int \| None=None) -> 'StateReducer'` |  |

## 文件级节点（@section）

| 节点标记 | 说明 |
|---|---|
| `@section:state_validation_and_physical_helpers` | 状态版本、移动、可达性与物理上下文纯函数 |
| `@section:reducer_dispatch_and_initialization` | 事件分派、根状态初始化与上下文历史 |
| `@section:time_resource_and_movement_reducers` | 时间、资源与 World Step 移动事实归约 |
| `@section:body_lifecycle_reducers` | legacy 身体、M3A 身体、出生、成长与死亡事实归约 |
| `@section:action_signal_and_physical_reducers` | 行动、信号与对象/空间物理事实归约 |
| `@section:private_evidence_and_memory_reducers` | 观察、解释、信念、记忆与决策私有状态 |
| `@section:resident_relation_reducers` | M6 私有来源、归因、边与生命周期归约 |
| `@section:resident_threat_reducers` | M7A private intent/evidence and public consequence heads |
| `@section:resident_coordination_reducers` | append-only M7B evidence, never group authority |
| `@section:resident_information_projection` | P1 来源、感知、消息、转告与生命周期状态 |
| `@section:snapshot_restore_and_replay` | 深拷贝快照、验证恢复与事件重放 |
