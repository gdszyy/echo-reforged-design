# experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/tests/test_reference_runtime.py 函数索引

> 确定性生成 | 总行数: 837 | 定义数: 70 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `RuntimeFixture` | class | `class RuntimeFixture(unittest.TestCase)` |  |
| `RuntimeFixture.setUp` | method | `RuntimeFixture.setUp(self) -> None` |  |
| `RuntimeFixture.formation` | method | `RuntimeFixture.formation(self, *, priority: int=6) -> dict` |  |
| `RuntimeFixture.states` | method | `RuntimeFixture.states(self, *, priority: int=6, updates: list[dict] \| None=None) -> list[dict]` |  |
| `RuntimeFixture.ordinary_cause` | method | `RuntimeFixture.ordinary_cause(self, *, event_id: str, cause_kind: str, tick: int, actor_id: str='A') -> dict` |  |
| `RuntimeFixture.cause_records_for` | method | `RuntimeFixture.cause_records_for(self, events: list[dict]) -> list[dict]` |  |
| `RuntimeFixture.reduce` | method | `RuntimeFixture.reduce(self, events: list[dict], *, perceptions: list[dict] \| None=None, owner_actor_id: str='A') -> list[dict]` |  |
| `RuntimeFixture.decision_envelope` | method | `RuntimeFixture.decision_envelope(self, *, states: list[dict] \| object=..., context: dict \| None=None, current_q: dict \| None \| object=..., base_candidates: list[dict] \| None=None) -> dict` |  |
| `RuntimeFixture.endpoint` | method | `RuntimeFixture.endpoint(self, **kwargs: object) -> dict` |  |
| `ContractAndFormationTests` | class | `class ContractAndFormationTests(RuntimeFixture)` |  |
| `ContractAndFormationTests.test_policy_is_valid_and_minimal` | method | `ContractAndFormationTests.test_policy_is_valid_and_minimal(self) -> None` |  |
| `ContractAndFormationTests.test_reference_limits_are_frozen_not_caller_expandable` | method | `ContractAndFormationTests.test_reference_limits_are_frozen_not_caller_expandable(self) -> None` |  |
| `ContractAndFormationTests.test_allowed_source_event_and_string_limits_fail_closed` | method | `ContractAndFormationTests.test_allowed_source_event_and_string_limits_fail_closed(self) -> None` |  |
| `ContractAndFormationTests.test_visible_identity_forms_source_memory_with_perception_cause` | method | `ContractAndFormationTests.test_visible_identity_forms_source_memory_with_perception_cause(self) -> None` |  |
| `ContractAndFormationTests.test_unknown_identity_never_forms_then_deletes_memory` | method | `ContractAndFormationTests.test_unknown_identity_never_forms_then_deletes_memory(self) -> None` |  |
| `ContractAndFormationTests.test_masked_perception_cannot_carry_hidden_source_actor` | method | `ContractAndFormationTests.test_masked_perception_cannot_carry_hidden_source_actor(self) -> None` |  |
| `ContractAndFormationTests.test_perception_rejects_hidden_truth_or_social_field` | method | `ContractAndFormationTests.test_perception_rejects_hidden_truth_or_social_field(self) -> None` |  |
| `ContractAndFormationTests.test_current_q_rejects_experiment_or_social_field` | method | `ContractAndFormationTests.test_current_q_rejects_experiment_or_social_field(self) -> None` |  |
| `ContractAndFormationTests.test_current_q_kind_is_frozen_to_request_or_visible_clue` | method | `ContractAndFormationTests.test_current_q_kind_is_frozen_to_request_or_visible_clue(self) -> None` |  |
| `ContractAndFormationTests.test_memory_state_rejects_future_candidate_and_social_fields_even_without_q` | method | `ContractAndFormationTests.test_memory_state_rejects_future_candidate_and_social_fields_even_without_q(self) -> None` |  |
| `ContractAndFormationTests.test_uint64_rejects_bool_negative_and_overflow` | method | `ContractAndFormationTests.test_uint64_rejects_bool_negative_and_overflow(self) -> None` |  |
| `ContractAndFormationTests.test_strict_json_rejects_duplicate_key_and_nonfinite_number` | method | `ContractAndFormationTests.test_strict_json_rejects_duplicate_key_and_nonfinite_number(self) -> None` |  |
| `ContractAndFormationTests.test_q_payload_digest_is_strict_and_affects_fixed_q_hash` | method | `ContractAndFormationTests.test_q_payload_digest_is_strict_and_affects_fixed_q_hash(self) -> None` |  |
| `ContractAndFormationTests.test_current_q_is_bound_to_recipient_and_decision` | method | `ContractAndFormationTests.test_current_q_is_bound_to_recipient_and_decision(self) -> None` |  |
| `ContractAndFormationTests.test_current_q_must_be_first_bound_boundary_with_positive_inbox_revision` | method | `ContractAndFormationTests.test_current_q_must_be_first_bound_boundary_with_positive_inbox_revision(self) -> None` |  |
| `MemoryReducerTests` | class | `class MemoryReducerTests(RuntimeFixture)` |  |
| `MemoryReducerTests.update` | method | `MemoryReducerTests.update(self, *, event_id: str, event_kind: str, tick: int, value: bool \| int, cause_kind: str='INTERFERENCE', state_id: str \| None=None, owner_actor_id: str='A') -> dict` |  |
| `MemoryReducerTests.test_reducer_derives_callable_priority_and_revision` | method | `MemoryReducerTests.test_reducer_derives_callable_priority_and_revision(self) -> None` |  |
| `MemoryReducerTests.test_input_event_order_is_normalized` | method | `MemoryReducerTests.test_input_event_order_is_normalized(self) -> None` |  |
| `MemoryReducerTests.test_update_before_formation_is_rejected` | method | `MemoryReducerTests.test_update_before_formation_is_rejected(self) -> None` |  |
| `MemoryReducerTests.test_update_tick_must_strictly_advance` | method | `MemoryReducerTests.test_update_tick_must_strictly_advance(self) -> None` |  |
| `MemoryReducerTests.test_forgotten_memory_is_terminal` | method | `MemoryReducerTests.test_forgotten_memory_is_terminal(self) -> None` |  |
| `MemoryReducerTests.test_lod_story_and_outcome_are_not_legal_memory_causes` | method | `MemoryReducerTests.test_lod_story_and_outcome_are_not_legal_memory_causes(self) -> None` |  |
| `MemoryReducerTests.test_duplicate_event_and_duplicate_formation_are_rejected` | method | `MemoryReducerTests.test_duplicate_event_and_duplicate_formation_are_rejected(self) -> None` |  |
| `MemoryReducerTests.test_memory_owner_cannot_change` | method | `MemoryReducerTests.test_memory_owner_cannot_change(self) -> None` |  |
| `MemoryReducerTests.test_direct_update_without_formation_is_rejected` | method | `MemoryReducerTests.test_direct_update_without_formation_is_rejected(self) -> None` |  |
| `MemoryReducerTests.test_formation_without_bound_perception_ledger_is_rejected` | method | `MemoryReducerTests.test_formation_without_bound_perception_ledger_is_rejected(self) -> None` |  |
| `MemoryReducerTests.test_formation_payload_or_perception_commitment_tamper_is_rejected` | method | `MemoryReducerTests.test_formation_payload_or_perception_commitment_tamper_is_rejected(self) -> None` |  |
| `MemoryReducerTests.test_update_without_bound_ordinary_cause_record_is_rejected` | method | `MemoryReducerTests.test_update_without_bound_ordinary_cause_record_is_rejected(self) -> None` |  |
| `MemoryReducerTests.test_future_memory_update_cannot_enter_earlier_snapshot` | method | `MemoryReducerTests.test_future_memory_update_cannot_enter_earlier_snapshot(self) -> None` |  |
| `ConsumerBehaviorTests` | class | `class ConsumerBehaviorTests(RuntimeFixture)` |  |
| `ConsumerBehaviorTests.test_identified_source_adds_concrete_candidate_but_does_not_select` | method | `ConsumerBehaviorTests.test_identified_source_adds_concrete_candidate_but_does_not_select(self) -> None` |  |
| `ConsumerBehaviorTests.test_priority_threshold_is_inclusive_and_below_threshold_is_valid_zero` | method | `ConsumerBehaviorTests.test_priority_threshold_is_inclusive_and_below_threshold_is_valid_zero(self) -> None` |  |
| `ConsumerBehaviorTests.test_actor_event_owner_and_formation_time_mismatches_do_not_contribute` | method | `ConsumerBehaviorTests.test_actor_event_owner_and_formation_time_mismatches_do_not_contribute(self) -> None` |  |
| `ConsumerBehaviorTests.test_cross_actor_private_state_injection_fails_closed_without_trace` | method | `ConsumerBehaviorTests.test_cross_actor_private_state_injection_fails_closed_without_trace(self) -> None` |  |
| `ConsumerBehaviorTests.test_future_private_state_snapshot_fails_closed` | method | `ConsumerBehaviorTests.test_future_private_state_snapshot_fails_closed(self) -> None` |  |
| `ConsumerBehaviorTests.test_noncallable_and_forgotten_states_remain_inspected_but_do_not_contribute` | method | `ConsumerBehaviorTests.test_noncallable_and_forgotten_states_remain_inspected_but_do_not_contribute(self) -> None` |  |
| `ConsumerBehaviorTests.test_domain_mismatch_produces_no_candidate_with_state_trace` | method | `ConsumerBehaviorTests.test_domain_mismatch_produces_no_candidate_with_state_trace(self) -> None` |  |
| `ConsumerBehaviorTests.test_no_current_q_or_not_arrived_preserves_base_candidates` | method | `ConsumerBehaviorTests.test_no_current_q_or_not_arrived_preserves_base_candidates(self) -> None` |  |
| `ConsumerBehaviorTests.test_semantic_duplicates_are_unioned_while_provenance_traces_remain` | method | `ConsumerBehaviorTests.test_semantic_duplicates_are_unioned_while_provenance_traces_remain(self) -> None` |  |
| `ConsumerBehaviorTests.test_duplicate_private_state_id_is_rejected` | method | `ConsumerBehaviorTests.test_duplicate_private_state_id_is_rejected(self) -> None` |  |
| `ConsumerBehaviorTests.test_state_id_and_audit_parent_changes_do_not_change_candidate_semantics` | method | `ConsumerBehaviorTests.test_state_id_and_audit_parent_changes_do_not_change_candidate_semantics(self) -> None` |  |
| `ConsumerBehaviorTests.test_memory_affordance_and_base_input_order_do_not_change_semantic_endpoint` | method | `ConsumerBehaviorTests.test_memory_affordance_and_base_input_order_do_not_change_semantic_endpoint(self) -> None` |  |
| `ConsumerBehaviorTests.test_contribution_equal_to_existing_base_candidate_is_legal_semantic_zero` | method | `ConsumerBehaviorTests.test_contribution_equal_to_existing_base_candidate_is_legal_semantic_zero(self) -> None` |  |
| `ConsumerBehaviorTests.test_inputs_are_not_mutated` | method | `ConsumerBehaviorTests.test_inputs_are_not_mutated(self) -> None` |  |
| `ConsumerBehaviorTests.test_output_candidate_lists_do_not_alias_input_candidates` | method | `ConsumerBehaviorTests.test_output_candidate_lists_do_not_alias_input_candidates(self) -> None` |  |
| `ConsumerBehaviorTests.test_limit_overflow_fails_closed_instead_of_truncating` | method | `ConsumerBehaviorTests.test_limit_overflow_fails_closed_instead_of_truncating(self) -> None` |  |
| `DeterminismAndBoundaryTests` | class | `class DeterminismAndBoundaryTests(RuntimeFixture)` |  |
| `DeterminismAndBoundaryTests.test_example_is_two_phase_and_matches_expected_result` | method | `DeterminismAndBoundaryTests.test_example_is_two_phase_and_matches_expected_result(self) -> None` |  |
| `DeterminismAndBoundaryTests.test_production_entry_replays_ledgers_before_contribution` | method | `DeterminismAndBoundaryTests.test_production_entry_replays_ledgers_before_contribution(self) -> None` |  |
| `DeterminismAndBoundaryTests.test_production_entry_accepts_ledgers_not_prebuilt_private_states` | method | `DeterminismAndBoundaryTests.test_production_entry_accepts_ledgers_not_prebuilt_private_states(self) -> None` |  |
| `DeterminismAndBoundaryTests.test_one_hundred_runs_are_byte_deterministic` | method | `DeterminismAndBoundaryTests.test_one_hundred_runs_are_byte_deterministic(self) -> None` |  |
| `DeterminismAndBoundaryTests.test_global_random_state_is_unchanged` | method | `DeterminismAndBoundaryTests.test_global_random_state_is_unchanged(self) -> None` |  |
| `DeterminismAndBoundaryTests.test_consumer_signature_has_no_experiment_or_random_inputs` | method | `DeterminismAndBoundaryTests.test_consumer_signature_has_no_experiment_or_random_inputs(self) -> None` |  |
| `DeterminismAndBoundaryTests.test_runtime_ast_has_no_random_clock_environment_network_or_dynamic_execution` | method | `DeterminismAndBoundaryTests.test_runtime_ast_has_no_random_clock_environment_network_or_dynamic_execution(self) -> None` |  |
| `DeterminismAndBoundaryTests.test_consumer_does_not_call_selector_attempt_settlement_or_storage` | method | `DeterminismAndBoundaryTests.test_consumer_does_not_call_selector_attempt_settlement_or_storage(self) -> None` |  |
| `DeterminismAndBoundaryTests.test_candidate_projection_has_exactly_six_semantic_fields` | method | `DeterminismAndBoundaryTests.test_candidate_projection_has_exactly_six_semantic_fields(self) -> None` |  |
| `DeterminismAndBoundaryTests.test_endpoint_explicitly_records_no_random_selection_or_world_mutation` | method | `DeterminismAndBoundaryTests.test_endpoint_explicitly_records_no_random_selection_or_world_mutation(self) -> None` |  |
| `DeterminismAndBoundaryTests.test_endpoint_fields_match_the_machine_system_contract` | method | `DeterminismAndBoundaryTests.test_endpoint_fields_match_the_machine_system_contract(self) -> None` |  |
| `DeterminismAndBoundaryTests.test_runtime_has_no_narrative_or_k4_dependency` | method | `DeterminismAndBoundaryTests.test_runtime_has_no_narrative_or_k4_dependency(self) -> None` |  |
