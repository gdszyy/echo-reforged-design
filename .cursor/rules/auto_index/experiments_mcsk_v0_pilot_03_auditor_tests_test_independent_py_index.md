# experiments/mcsk_v0_pilot_03/auditor/tests/test_independent.py 函数索引

> 确定性生成 | 总行数: 639 | 定义数: 42 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_q_rows` | function | `_q_rows(pattern: Mapping[Any, bool], *, q_selected_pattern: Mapping[Any, bool] \| None=None, entered: bool=True, resource_only: bool=False) -> list[dict[str, Any]]` |  |
| `_q_rows.<locals>.value` | nested_function | `_q_rows.<locals>.value(source: Mapping[Any, bool], family: str, tape: int, physical: str, competition: str, slot: int) -> bool` |  |
| `_coverage` | function | `_coverage(pattern: Mapping[Any, bool], **kwargs: Any) -> dict[str, Any]` |  |
| `FrozenCardinalityTests` | class | `class FrozenCardinalityTests(unittest.TestCase)` |  |
| `FrozenCardinalityTests.test_exact_dimensions_and_result_inventory` | method | `FrozenCardinalityTests.test_exact_dimensions_and_result_inventory(self) -> None` |  |
| `FrozenCardinalityTests.test_comparison_matrix_is_within_exact_cell` | method | `FrozenCardinalityTests.test_comparison_matrix_is_within_exact_cell(self) -> None` |  |
| `FrozenCardinalityTests.test_random_key_uses_common_blocks_and_excludes_arm_and_cell` | method | `FrozenCardinalityTests.test_random_key_uses_common_blocks_and_excludes_arm_and_cell(self) -> None` |  |
| `FrozenCardinalityTests.test_common_random_assignments_deduplicate_to_exact_1200_sha_keys` | method | `FrozenCardinalityTests.test_common_random_assignments_deduplicate_to_exact_1200_sha_keys(self) -> None` |  |
| `FrozenCardinalityTests.test_random_artifact_reconstructs_all_scalars` | method | `FrozenCardinalityTests.test_random_artifact_reconstructs_all_scalars(self) -> None` |  |
| `FrozenCardinalityTests.test_counterfactual_stage_order_is_exact` | method | `FrozenCardinalityTests.test_counterfactual_stage_order_is_exact(self) -> None` |  |
| `PropagationTests` | class | `class PropagationTests(unittest.TestCase)` |  |
| `PropagationTests.setUp` | method | `PropagationTests.setUp(self) -> None` |  |
| `PropagationTests.test_all_48_q_strata_pass_only_with_same_pair_witness` | method | `PropagationTests.test_all_48_q_strata_pass_only_with_same_pair_witness(self) -> None` |  |
| `PropagationTests.test_entered_candidate_change_without_downstream_witness_is_inconclusive` | method | `PropagationTests.test_entered_candidate_change_without_downstream_witness_is_inconclusive(self) -> None` |  |
| `PropagationTests.test_q_lineage_selection_is_diagnostic_only_and_not_a_main_witness` | method | `PropagationTests.test_q_lineage_selection_is_diagnostic_only_and_not_a_main_witness(self) -> None` |  |
| `PropagationTests.test_resource_difference_never_counts_as_attempt_operation` | method | `PropagationTests.test_resource_difference_never_counts_as_attempt_operation(self) -> None` |  |
| `PropagationTests.test_selection_flag_does_not_mutate_candidate_set_projection` | method | `PropagationTests.test_selection_flag_does_not_mutate_candidate_set_projection(self) -> None` |  |
| `PropagationTests.test_candidate_order_permutation_is_not_a_set_change` | method | `PropagationTests.test_candidate_order_permutation_is_not_a_set_change(self) -> None` |  |
| `PropagationTests.test_downstream_earliest_difference_skips_trace_and_interpretation` | method | `PropagationTests.test_downstream_earliest_difference_skips_trace_and_interpretation(self) -> None` |  |
| `PropagationTests.test_earliest_limitation_separates_last_candidate_from_missing_selection` | method | `PropagationTests.test_earliest_limitation_separates_last_candidate_from_missing_selection(self) -> None` |  |
| `PropagationTests.test_zero_entered_is_not_entered_not_fail` | method | `PropagationTests.test_zero_entered_is_not_entered_not_fail(self) -> None` |  |
| `PropagationTests.test_missing_slot_is_structural_fail` | method | `PropagationTests.test_missing_slot_is_structural_fail(self) -> None` |  |
| `LimitationAttributionTests` | class | `class LimitationAttributionTests(unittest.TestCase)` |  |
| `LimitationAttributionTests._attribution` | method | `LimitationAttributionTests._attribution(self, pattern: Mapping[Any, bool], q_selected_pattern: Mapping[Any, bool]) -> dict[str, Any]` |  |
| `LimitationAttributionTests.test_strict_physical_pattern` | method | `LimitationAttributionTests.test_strict_physical_pattern(self) -> None` |  |
| `LimitationAttributionTests.test_strict_competition_pattern` | method | `LimitationAttributionTests.test_strict_competition_pattern(self) -> None` |  |
| `LimitationAttributionTests.test_interaction` | method | `LimitationAttributionTests.test_interaction(self) -> None` |  |
| `LimitationAttributionTests.test_indeterminate_and_zero_entered` | method | `LimitationAttributionTests.test_indeterminate_and_zero_entered(self) -> None` |  |
| `LimitationAttributionTests.test_mixed_group_patterns_are_indeterminate` | method | `LimitationAttributionTests.test_mixed_group_patterns_are_indeterminate(self) -> None` |  |
| `LimitationAttributionTests.test_missing_stratum_is_indeterminate_not_reclassified` | method | `LimitationAttributionTests.test_missing_stratum_is_indeterminate_not_reclassified(self) -> None` |  |
| `LimitationAttributionTests.test_disjoint_q_selected_and_witness_slots_are_indeterminate` | method | `LimitationAttributionTests.test_disjoint_q_selected_and_witness_slots_are_indeterminate(self) -> None` |  |
| `PairAndNegativeGateTests` | class | `class PairAndNegativeGateTests(unittest.TestCase)` |  |
| `PairAndNegativeGateTests._pair_log` | method | `PairAndNegativeGateTests._pair_log(arm: str, *, physical: str, competition: str) -> dict[str, Any]` |  |
| `PairAndNegativeGateTests.test_cross_physical_and_competition_pairs_fail_at_fixture` | method | `PairAndNegativeGateTests.test_cross_physical_and_competition_pairs_fail_at_fixture(self) -> None` |  |
| `PairAndNegativeGateTests._negative_fixture` | method | `PairAndNegativeGateTests._negative_fixture() -> tuple[list[dict[str, Any]], dict[str, Any]]` |  |
| `PairAndNegativeGateTests.test_all_18_synthetic_negative_gates_are_rebuilt` | method | `PairAndNegativeGateTests.test_all_18_synthetic_negative_gates_are_rebuilt(self) -> None` |  |
| `PairAndNegativeGateTests.test_negative_code_and_manifest_outcome_tampering_is_rejected` | method | `PairAndNegativeGateTests.test_negative_code_and_manifest_outcome_tampering_is_rejected(self) -> None` |  |
| `IsolationTests` | class | `class IsolationTests(unittest.TestCase)` |  |
| `IsolationTests.test_report_labels_bind_exact_values_not_loose_literals` | method | `IsolationTests.test_report_labels_bind_exact_values_not_loose_literals(self) -> None` |  |
| `IsolationTests.test_auditor_and_e5_tools_never_import_formal_producers` | method | `IsolationTests.test_auditor_and_e5_tools_never_import_formal_producers(self) -> None` |  |
| `IsolationTests.test_tests_are_synthetic_and_do_not_open_formal_raw_roots` | method | `IsolationTests.test_tests_are_synthetic_and_do_not_open_formal_raw_roots(self) -> None` |  |
| `IsolationTests.test_formal_entrypoints_bootstrap_before_lazy_auditor_import` | method | `IsolationTests.test_formal_entrypoints_bootstrap_before_lazy_auditor_import(self) -> None` |  |
