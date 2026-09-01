# experiments/mcsk_v0_pilot_04/tests/test_audit_prereg.py 函数索引

> 确定性生成 | 总行数: 315 | 定义数: 40 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `IndependentStaticAuditTests` | class | `class IndependentStaticAuditTests(unittest.TestCase)` |  |
| `IndependentStaticAuditTests.setUp` | method | `IndependentStaticAuditTests.setUp(self) -> None` |  |
| `IndependentStaticAuditTests.audit_mutation` | method | `IndependentStaticAuditTests.audit_mutation(self, mutator) -> set[str]` |  |
| `IndependentStaticAuditTests.audit_mutation.<locals>.substituted_read` | nested_function | `IndependentStaticAuditTests.audit_mutation.<locals>.substituted_read(path: Path)` |  |
| `IndependentStaticAuditTests.audit_decision_mutation` | method | `IndependentStaticAuditTests.audit_decision_mutation(self, mutator) -> set[str]` |  |
| `IndependentStaticAuditTests.audit_decision_mutation.<locals>.substituted_read` | nested_function | `IndependentStaticAuditTests.audit_decision_mutation.<locals>.substituted_read(path: Path)` |  |
| `IndependentStaticAuditTests.test_current_package_quick_audit_is_explicitly_partial` | method | `IndependentStaticAuditTests.test_current_package_quick_audit_is_explicitly_partial(self) -> None` |  |
| `IndependentStaticAuditTests.test_owner_approval_freezes_design_without_authorizing_batch` | method | `IndependentStaticAuditTests.test_owner_approval_freezes_design_without_authorizing_batch(self) -> None` |  |
| `IndependentStaticAuditTests.test_owner_approval_cannot_be_expanded_to_formal_execution` | method | `IndependentStaticAuditTests.test_owner_approval_cannot_be_expanded_to_formal_execution(self) -> None` |  |
| `IndependentStaticAuditTests.test_approved_design_cannot_return_to_mutable_state` | method | `IndependentStaticAuditTests.test_approved_design_cannot_return_to_mutable_state(self) -> None` |  |
| `IndependentStaticAuditTests.test_auditor_source_has_no_forbidden_import` | method | `IndependentStaticAuditTests.test_auditor_source_has_no_forbidden_import(self) -> None` |  |
| `IndependentStaticAuditTests.test_independent_count_reconstruction_matches` | method | `IndependentStaticAuditTests.test_independent_count_reconstruction_matches(self) -> None` |  |
| `IndependentStaticAuditTests.test_independent_condition_and_comparison_hashes_match` | method | `IndependentStaticAuditTests.test_independent_condition_and_comparison_hashes_match(self) -> None` |  |
| `IndependentStaticAuditTests.test_q_or_b_read_is_detected` | method | `IndependentStaticAuditTests.test_q_or_b_read_is_detected(self) -> None` |  |
| `IndependentStaticAuditTests.test_declared_ordinary_sources_are_clean` | method | `IndependentStaticAuditTests.test_declared_ordinary_sources_are_clean(self) -> None` |  |
| `IndependentStaticAuditTests.test_previewed_seed_mutation_is_rejected` | method | `IndependentStaticAuditTests.test_previewed_seed_mutation_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_q_on_only_substitute_is_rejected` | method | `IndependentStaticAuditTests.test_q_on_only_substitute_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_affordance_q_leak_is_rejected` | method | `IndependentStaticAuditTests.test_affordance_q_leak_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_unsourced_time_affordance_is_rejected` | method | `IndependentStaticAuditTests.test_unsourced_time_affordance_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_neutral_competitor_deletion_is_rejected` | method | `IndependentStaticAuditTests.test_neutral_competitor_deletion_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_neutral_competitor_deletion_is_rejected.<locals>.mutate` | nested_function | `IndependentStaticAuditTests.test_neutral_competitor_deletion_is_rejected.<locals>.mutate(value)` |  |
| `IndependentStaticAuditTests.test_q_reward_or_forced_selection_is_rejected` | method | `IndependentStaticAuditTests.test_q_reward_or_forced_selection_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_resource_spoof_endpoint_is_rejected` | method | `IndependentStaticAuditTests.test_resource_spoof_endpoint_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_label_candidate_generation_is_rejected` | method | `IndependentStaticAuditTests.test_label_candidate_generation_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_hidden_control_candidate_generation_is_rejected` | method | `IndependentStaticAuditTests.test_hidden_control_candidate_generation_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_cross_block_pair_shape_is_rejected` | method | `IndependentStaticAuditTests.test_cross_block_pair_shape_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_negative_control_main_contribution_is_rejected` | method | `IndependentStaticAuditTests.test_negative_control_main_contribution_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_negative_control_main_contribution_is_rejected.<locals>.mutate` | nested_function | `IndependentStaticAuditTests.test_negative_control_main_contribution_is_rejected.<locals>.mutate(value)` |  |
| `IndependentStaticAuditTests.test_preview_endpoint_unfreeze_is_rejected` | method | `IndependentStaticAuditTests.test_preview_endpoint_unfreeze_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_all_eighteen_adversarial_gates_are_exact` | method | `IndependentStaticAuditTests.test_all_eighteen_adversarial_gates_are_exact(self) -> None` |  |
| `IndependentStaticAuditTests.test_all_eighteen_adversarial_gates_have_live_mutation_enforcement` | method | `IndependentStaticAuditTests.test_all_eighteen_adversarial_gates_have_live_mutation_enforcement(self) -> None` |  |
| `IndependentStaticAuditTests.test_all_eighteen_adversarial_gates_have_live_mutation_enforcement.<locals>.remove_preview` | nested_function | `IndependentStaticAuditTests.test_all_eighteen_adversarial_gates_have_live_mutation_enforcement.<locals>.remove_preview(name)` |  |
| `IndependentStaticAuditTests.test_all_decision_gate_authoritative_fields_are_hash_bound` | method | `IndependentStaticAuditTests.test_all_decision_gate_authoritative_fields_are_hash_bound(self) -> None` |  |
| `IndependentStaticAuditTests.test_all_decision_gate_authoritative_fields_are_hash_bound.<locals>.tamper` | nested_function | `IndependentStaticAuditTests.test_all_decision_gate_authoritative_fields_are_hash_bound.<locals>.tamper(value, path)` |  |
| `IndependentStaticAuditTests.test_quick_require_ready_is_rejected_without_running_any_condition` | method | `IndependentStaticAuditTests.test_quick_require_ready_is_rejected_without_running_any_condition(self) -> None` |  |
| `IndependentStaticAuditTests.test_missing_and_invalid_manifest_return_structured_errors_without_traceback` | method | `IndependentStaticAuditTests.test_missing_and_invalid_manifest_return_structured_errors_without_traceback(self) -> None` |  |
| `IndependentStaticAuditTests.test_package_contains_no_raw_or_results_directory` | method | `IndependentStaticAuditTests.test_package_contains_no_raw_or_results_directory(self) -> None` |  |
| `IndependentStaticAuditTests.test_completed_baseline_commit_is_distinct_from_prereg_head` | method | `IndependentStaticAuditTests.test_completed_baseline_commit_is_distinct_from_prereg_head(self) -> None` |  |
| `IndependentStaticAuditTests.test_tampered_baseline_parent_is_rejected` | method | `IndependentStaticAuditTests.test_tampered_baseline_parent_is_rejected(self) -> None` |  |
| `IndependentStaticAuditTests.test_tampered_baseline_path_count_is_rejected` | method | `IndependentStaticAuditTests.test_tampered_baseline_path_count_is_rejected(self) -> None` |  |
