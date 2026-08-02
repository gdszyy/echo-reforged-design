# prototype/mcsk_ecosystem/mcsk_ecosystem/state.py 函数索引

> 确定性生成 | 总行数: 1952 | 定义数: 73 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_is_world_step_state` | function | `_is_world_step_state(state: Mapping[str, Any]) -> bool` |  |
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
| `StateReducer._initialize` | method | `StateReducer._initialize(self, payload: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_time_advanced` | method | `StateReducer._apply_time_advanced(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_resource_transferred` | method | `StateReducer._apply_resource_transferred(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_actor_moved` | method | `StateReducer._apply_actor_moved(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_move_progressed` | method | `StateReducer._apply_move_progressed(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_move_paused` | method | `StateReducer._apply_move_paused(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_move_cancelled` | method | `StateReducer._apply_move_cancelled(self, event: Mapping[str, Any]) -> None` |  |
| `StateReducer._apply_body_state_changed` | method | `StateReducer._apply_body_state_changed(self, event: Mapping[str, Any]) -> None` |  |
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
| `StateReducer._private_owner` | method | `StateReducer._private_owner(self, event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `StateReducer.snapshot` | method | `StateReducer.snapshot(self) -> dict[str, Any]` |  |
| `StateReducer.snapshot_hash` | method | `StateReducer.snapshot_hash(self) -> str` |  |
| `StateReducer.from_verified_snapshot` | method | `StateReducer.from_verified_snapshot(cls, state: Mapping[str, Any], *, sequence: int, prior_events: Iterable[Mapping[str, Any]]) -> 'StateReducer'` |  |
| `StateReducer.replay` | method | `StateReducer.replay(cls, events: Iterable[Mapping[str, Any]], *, through_tick: int \| None=None) -> 'StateReducer'` |  |
