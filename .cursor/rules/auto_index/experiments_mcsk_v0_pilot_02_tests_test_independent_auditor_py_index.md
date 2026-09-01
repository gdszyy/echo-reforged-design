# experiments/mcsk_v0_pilot_02/tests/test_independent_auditor.py 函数索引

> 确定性生成 | 总行数: 241 | 定义数: 27 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `IndependentAuditorConsistencyTests` | class | `class IndependentAuditorConsistencyTests(unittest.TestCase)` |  |
| `IndependentAuditorConsistencyTests.setUpClass` | method | `IndependentAuditorConsistencyTests.setUpClass(cls) -> None` |  |
| `IndependentAuditorConsistencyTests._fresh_log` | method | `IndependentAuditorConsistencyTests._fresh_log(self) -> dict[str, Any]` |  |
| `IndependentAuditorConsistencyTests._prepare` | method | `IndependentAuditorConsistencyTests._prepare(self, log: dict[str, Any]) -> None` |  |
| `IndependentAuditorConsistencyTests._audit` | method | `IndependentAuditorConsistencyTests._audit(self, log: dict[str, Any]) -> dict[str, Any]` |  |
| `IndependentAuditorConsistencyTests._assert_rejected` | method | `IndependentAuditorConsistencyTests._assert_rejected(self, mutate: Callable[[dict[str, Any]], None]) -> None` |  |
| `IndependentAuditorConsistencyTests.test_rejects_incomplete_reported_unselected_alternatives` | method | `IndependentAuditorConsistencyTests.test_rejects_incomplete_reported_unselected_alternatives(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_rejects_incomplete_reported_unselected_alternatives.<locals>.mutate` | nested_function | `IndependentAuditorConsistencyTests.test_rejects_incomplete_reported_unselected_alternatives.<locals>.mutate(log: dict[str, Any]) -> None` |  |
| `IndependentAuditorConsistencyTests.test_rejects_self_inconsistent_execution_stage` | method | `IndependentAuditorConsistencyTests.test_rejects_self_inconsistent_execution_stage(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_reconstructs_top_level_stage_outcomes` | method | `IndependentAuditorConsistencyTests.test_reconstructs_top_level_stage_outcomes(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_reconstructs_top_level_stage_outcomes.<locals>.mutate` | nested_function | `IndependentAuditorConsistencyTests.test_reconstructs_top_level_stage_outcomes.<locals>.mutate(log: dict[str, Any]) -> None` |  |
| `IndependentAuditorConsistencyTests.test_reconstructs_settlement_status_from_cause_event` | method | `IndependentAuditorConsistencyTests.test_reconstructs_settlement_status_from_cause_event(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_reconstructs_settlement_cause_lineage` | method | `IndependentAuditorConsistencyTests.test_reconstructs_settlement_cause_lineage(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_reconstructs_settlement_cause_lineage.<locals>.mutate` | nested_function | `IndependentAuditorConsistencyTests.test_reconstructs_settlement_cause_lineage.<locals>.mutate(log: dict[str, Any]) -> None` |  |
| `IndependentAuditorConsistencyTests.test_reconstructs_attempt_operation_and_resources` | method | `IndependentAuditorConsistencyTests.test_reconstructs_attempt_operation_and_resources(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_reconstructs_attempt_operation_and_resources.<locals>.mutate` | nested_function | `IndependentAuditorConsistencyTests.test_reconstructs_attempt_operation_and_resources.<locals>.mutate(log: dict[str, Any]) -> None` |  |
| `IndependentAuditorConsistencyTests.test_reconstructs_complete_generated_candidate_set` | method | `IndependentAuditorConsistencyTests.test_reconstructs_complete_generated_candidate_set(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_reconstructs_complete_generated_candidate_set.<locals>.mutate` | nested_function | `IndependentAuditorConsistencyTests.test_reconstructs_complete_generated_candidate_set.<locals>.mutate(log: dict[str, Any]) -> None` |  |
| `IndependentAuditorConsistencyTests.test_reconstructs_candidate_semantic_fields` | method | `IndependentAuditorConsistencyTests.test_reconstructs_candidate_semantic_fields(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_reconstructs_candidate_semantic_fields.<locals>.mutate` | nested_function | `IndependentAuditorConsistencyTests.test_reconstructs_candidate_semantic_fields.<locals>.mutate(log: dict[str, Any]) -> None` |  |
| `IndependentAuditorConsistencyTests.test_rejects_extra_unsettled_attempt` | method | `IndependentAuditorConsistencyTests.test_rejects_extra_unsettled_attempt(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_rejects_extra_unsettled_attempt.<locals>.mutate` | nested_function | `IndependentAuditorConsistencyTests.test_rejects_extra_unsettled_attempt.<locals>.mutate(log: dict[str, Any]) -> None` |  |
| `IndependentAuditorConsistencyTests.test_rejects_duplicate_settlement_for_one_attempt` | method | `IndependentAuditorConsistencyTests.test_rejects_duplicate_settlement_for_one_attempt(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_rejects_duplicate_settlement_for_one_attempt.<locals>.mutate` | nested_function | `IndependentAuditorConsistencyTests.test_rejects_duplicate_settlement_for_one_attempt.<locals>.mutate(log: dict[str, Any]) -> None` |  |
| `IndependentAuditorConsistencyTests.test_rejects_unregistered_base_t3_observation_prefix` | method | `IndependentAuditorConsistencyTests.test_rejects_unregistered_base_t3_observation_prefix(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_rejects_unregistered_sourced_physical_prefix` | method | `IndependentAuditorConsistencyTests.test_rejects_unregistered_sourced_physical_prefix(self) -> None` |  |
| `IndependentAuditorConsistencyTests.test_clean_cf14p_pair_passes` | method | `IndependentAuditorConsistencyTests.test_clean_cf14p_pair_passes(self) -> None` |  |
