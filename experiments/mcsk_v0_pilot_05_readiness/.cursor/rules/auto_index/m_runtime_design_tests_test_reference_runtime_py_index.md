# m_runtime_design\tests\test_reference_runtime.py 函数索引

> 自动生成于 2026-07-20 | 总行数: 837 | 函数数: 67 | 语言: python
> **本文件由 code-indexer 脚本自动生成，严禁手动编辑。**

## 函数列表

> 定位方式：在源文件中 `grep -n "函数名"` 即可跳转，行号不在此列出（行号随代码变化而失效）。

| 函数名 | 类型 | 签名 | 备注 |
|--------|------|------|------|
| RuntimeFixture | class | `RuntimeFixture()` |  |
| setUp | method | `setUp(self)` |  |
| formation | method | `formation(self, *, priority: int = 6)` |  |
| states | method | `states(self, *, priority: int = 6, updates: list[dict] | None = None)` |  |
| ordinary_cause | method | `ordinary_cause(self, *, event_id: str, cause_kind: str, tick: int, actor_id: str = "A")` |  |
| cause_records_for | method | `cause_records_for(self, events: list[dict])` |  |
| endpoint | method | `endpoint(self, **kwargs: object)` |  |
| ContractAndFormationTests | class | `ContractAndFormationTests()` |  |
| test_policy_is_valid_and_minimal | method | `test_policy_is_valid_and_minimal(self)` |  |
| test_reference_limits_are_frozen_not_caller_expandable | method | `test_reference_limits_are_frozen_not_caller_expandable(self)` |  |
| test_allowed_source_event_and_string_limits_fail_closed | method | `test_allowed_source_event_and_string_limits_fail_closed(self)` |  |
| test_visible_identity_forms_source_memory_with_perception_cause | method | `test_visible_identity_forms_source_memory_with_perception_cause(self)` |  |
| test_unknown_identity_never_forms_then_deletes_memory | method | `test_unknown_identity_never_forms_then_deletes_memory(self)` |  |
| test_masked_perception_cannot_carry_hidden_source_actor | method | `test_masked_perception_cannot_carry_hidden_source_actor(self)` |  |
| test_perception_rejects_hidden_truth_or_social_field | method | `test_perception_rejects_hidden_truth_or_social_field(self)` |  |
| test_current_q_rejects_experiment_or_social_field | method | `test_current_q_rejects_experiment_or_social_field(self)` |  |
| test_current_q_kind_is_frozen_to_request_or_visible_clue | method | `test_current_q_kind_is_frozen_to_request_or_visible_clue(self)` |  |
| test_memory_state_rejects_future_candidate_and_social_fields_even_without_q | method | `test_memory_state_rejects_future_candidate_and_social_fields_even_without_q(self)` |  |
| test_uint64_rejects_bool_negative_and_overflow | method | `test_uint64_rejects_bool_negative_and_overflow(self)` |  |
| test_strict_json_rejects_duplicate_key_and_nonfinite_number | method | `test_strict_json_rejects_duplicate_key_and_nonfinite_number(self)` |  |
| test_q_payload_digest_is_strict_and_affects_fixed_q_hash | method | `test_q_payload_digest_is_strict_and_affects_fixed_q_hash(self)` |  |
| test_current_q_is_bound_to_recipient_and_decision | method | `test_current_q_is_bound_to_recipient_and_decision(self)` |  |
| test_current_q_must_be_first_bound_boundary_with_positive_inbox_revision | method | `test_current_q_must_be_first_bound_boundary_with_positive_inbox_revision(self)` |  |
| MemoryReducerTests | class | `MemoryReducerTests()` |  |
| test_reducer_derives_callable_priority_and_revision | method | `test_reducer_derives_callable_priority_and_revision(self)` |  |
| test_input_event_order_is_normalized | method | `test_input_event_order_is_normalized(self)` |  |
| test_update_before_formation_is_rejected | method | `test_update_before_formation_is_rejected(self)` |  |
| test_update_tick_must_strictly_advance | method | `test_update_tick_must_strictly_advance(self)` |  |
| test_forgotten_memory_is_terminal | method | `test_forgotten_memory_is_terminal(self)` |  |
| test_lod_story_and_outcome_are_not_legal_memory_causes | method | `test_lod_story_and_outcome_are_not_legal_memory_causes(self)` |  |
| test_duplicate_event_and_duplicate_formation_are_rejected | method | `test_duplicate_event_and_duplicate_formation_are_rejected(self)` |  |
| test_memory_owner_cannot_change | method | `test_memory_owner_cannot_change(self)` |  |
| test_direct_update_without_formation_is_rejected | method | `test_direct_update_without_formation_is_rejected(self)` |  |
| test_formation_without_bound_perception_ledger_is_rejected | method | `test_formation_without_bound_perception_ledger_is_rejected(self)` |  |
| test_formation_payload_or_perception_commitment_tamper_is_rejected | method | `test_formation_payload_or_perception_commitment_tamper_is_rejected(self)` |  |
| test_update_without_bound_ordinary_cause_record_is_rejected | method | `test_update_without_bound_ordinary_cause_record_is_rejected(self)` |  |
| test_future_memory_update_cannot_enter_earlier_snapshot | method | `test_future_memory_update_cannot_enter_earlier_snapshot(self)` |  |
| ConsumerBehaviorTests | class | `ConsumerBehaviorTests()` |  |
| test_identified_source_adds_concrete_candidate_but_does_not_select | method | `test_identified_source_adds_concrete_candidate_but_does_not_select(self)` |  |
| test_priority_threshold_is_inclusive_and_below_threshold_is_valid_zero | method | `test_priority_threshold_is_inclusive_and_below_threshold_is_valid_zero(self)` |  |
| test_actor_event_owner_and_formation_time_mismatches_do_not_contribute | method | `test_actor_event_owner_and_formation_time_mismatches_do_not_contribute(self)` |  |
| test_cross_actor_private_state_injection_fails_closed_without_trace | method | `test_cross_actor_private_state_injection_fails_closed_without_trace(self)` |  |
| test_future_private_state_snapshot_fails_closed | method | `test_future_private_state_snapshot_fails_closed(self)` |  |
| test_noncallable_and_forgotten_states_remain_inspected_but_do_not_contribute | method | `test_noncallable_and_forgotten_states_remain_inspected_but_do_not_contribute(self)` |  |
| test_domain_mismatch_produces_no_candidate_with_state_trace | method | `test_domain_mismatch_produces_no_candidate_with_state_trace(self)` |  |
| test_no_current_q_or_not_arrived_preserves_base_candidates | method | `test_no_current_q_or_not_arrived_preserves_base_candidates(self)` |  |
| test_semantic_duplicates_are_unioned_while_provenance_traces_remain | method | `test_semantic_duplicates_are_unioned_while_provenance_traces_remain(self)` |  |
| test_duplicate_private_state_id_is_rejected | method | `test_duplicate_private_state_id_is_rejected(self)` |  |
| test_state_id_and_audit_parent_changes_do_not_change_candidate_semantics | method | `test_state_id_and_audit_parent_changes_do_not_change_candidate_semantics(self)` |  |
| test_memory_affordance_and_base_input_order_do_not_change_semantic_endpoint | method | `test_memory_affordance_and_base_input_order_do_not_change_semantic_endpoint(self)` |  |
| test_contribution_equal_to_existing_base_candidate_is_legal_semantic_zero | method | `test_contribution_equal_to_existing_base_candidate_is_legal_semantic_zero(self)` |  |
| test_inputs_are_not_mutated | method | `test_inputs_are_not_mutated(self)` |  |
| test_output_candidate_lists_do_not_alias_input_candidates | method | `test_output_candidate_lists_do_not_alias_input_candidates(self)` |  |
| test_limit_overflow_fails_closed_instead_of_truncating | method | `test_limit_overflow_fails_closed_instead_of_truncating(self)` |  |
| DeterminismAndBoundaryTests | class | `DeterminismAndBoundaryTests()` |  |
| test_example_is_two_phase_and_matches_expected_result | method | `test_example_is_two_phase_and_matches_expected_result(self)` |  |
| test_production_entry_replays_ledgers_before_contribution | method | `test_production_entry_replays_ledgers_before_contribution(self)` |  |
| test_production_entry_accepts_ledgers_not_prebuilt_private_states | method | `test_production_entry_accepts_ledgers_not_prebuilt_private_states(self)` |  |
| test_one_hundred_runs_are_byte_deterministic | method | `test_one_hundred_runs_are_byte_deterministic(self)` |  |
| test_global_random_state_is_unchanged | method | `test_global_random_state_is_unchanged(self)` |  |
| test_consumer_signature_has_no_experiment_or_random_inputs | method | `test_consumer_signature_has_no_experiment_or_random_inputs(self)` |  |
| test_runtime_ast_has_no_random_clock_environment_network_or_dynamic_execution | method | `test_runtime_ast_has_no_random_clock_environment_network_or_dynamic_execution(self)` |  |
| test_consumer_does_not_call_selector_attempt_settlement_or_storage | method | `test_consumer_does_not_call_selector_attempt_settlement_or_storage(self)` |  |
| test_candidate_projection_has_exactly_six_semantic_fields | method | `test_candidate_projection_has_exactly_six_semantic_fields(self)` |  |
| test_endpoint_explicitly_records_no_random_selection_or_world_mutation | method | `test_endpoint_explicitly_records_no_random_selection_or_world_mutation(self)` |  |
| test_endpoint_fields_match_the_machine_system_contract | method | `test_endpoint_fields_match_the_machine_system_contract(self)` |  |
| test_runtime_has_no_narrative_or_k4_dependency | method | `test_runtime_has_no_narrative_or_k4_dependency(self)` |  |
