# prototype/mcsk_ecosystem/tests/test_civilization_experiments.py 函数索引

> 确定性生成 | 总行数: 939 | 定义数: 20 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_assert_decision_chain` | function | `_assert_decision_chain(test: unittest.TestCase, engine, decision: dict, *, expected_signal_event_id: str \| None=None) -> None` |  |
| `CivilizationExperimentRegistryTests` | class | `class CivilizationExperimentRegistryTests(unittest.TestCase)` |  |
| `CivilizationExperimentRegistryTests.test_verdict_aggregation_never_promotes_empty_or_unknown_input` | method | `CivilizationExperimentRegistryTests.test_verdict_aggregation_never_promotes_empty_or_unknown_input(self) -> None` |  |
| `CivilizationExperimentRegistryTests.test_registry_exposes_e10_through_e15_as_executable_experiments` | method | `CivilizationExperimentRegistryTests.test_registry_exposes_e10_through_e15_as_executable_experiments(self) -> None` |  |
| `CivilizationExperimentRegistryTests.test_declared_check_evidence_resolves_in_its_explicit_ledger_scope` | method | `CivilizationExperimentRegistryTests.test_declared_check_evidence_resolves_in_its_explicit_ledger_scope(self) -> None` |  |
| `CivilizationExperimentRegistryTests.test_builders_are_deterministic` | method | `CivilizationExperimentRegistryTests.test_builders_are_deterministic(self) -> None` |  |
| `CivilizationExperimentScenarioTests` | class | `class CivilizationExperimentScenarioTests(unittest.TestCase)` |  |
| `CivilizationExperimentScenarioTests.test_e10_recomputes_signal_violation_return_and_body_block` | method | `CivilizationExperimentScenarioTests.test_e10_recomputes_signal_violation_return_and_body_block(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e10_neutral_signals_flow_through_actor_interpretation` | method | `CivilizationExperimentScenarioTests.test_e10_neutral_signals_flow_through_actor_interpretation(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e11_keeps_detached_storage_and_actor_claims_separate` | method | `CivilizationExperimentScenarioTests.test_e11_keeps_detached_storage_and_actor_claims_separate(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e12_request_and_response_are_interpreted_signal_chains` | method | `CivilizationExperimentScenarioTests.test_e12_request_and_response_are_interpreted_signal_chains(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e12_open_path_social_choices_and_hard_limits_remain_distinct` | method | `CivilizationExperimentScenarioTests.test_e12_open_path_social_choices_and_hard_limits_remain_distinct(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e13_revision_requires_corrective_response_content` | method | `CivilizationExperimentScenarioTests.test_e13_revision_requires_corrective_response_content(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e13_matched_control_proves_only_contact_descendants_differ` | method | `CivilizationExperimentScenarioTests.test_e13_matched_control_proves_only_contact_descendants_differ(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e13_role_selection_uses_profiles_and_rejects_identity_ties` | method | `CivilizationExperimentScenarioTests.test_e13_role_selection_uses_profiles_and_rejects_identity_ties(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e14_profile_based_support_opposition_and_strategic_choice` | method | `CivilizationExperimentScenarioTests.test_e14_profile_based_support_opposition_and_strategic_choice(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e14_body_exclusion_differs_from_signal_and_can_be_released` | method | `CivilizationExperimentScenarioTests.test_e14_body_exclusion_differs_from_signal_and_can_be_released(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e14_generic_loop_has_three_tick_bidirectional_certificate` | method | `CivilizationExperimentScenarioTests.test_e14_generic_loop_has_three_tick_bidirectional_certificate(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e15_runs_recognition_narrative_privacy_and_first_break_diagnostics` | method | `CivilizationExperimentScenarioTests.test_e15_runs_recognition_narrative_privacy_and_first_break_diagnostics(self) -> None` |  |
| `CivilizationExperimentScenarioTests.test_e15_cooperation_is_profile_selected_and_receiver_driven` | method | `CivilizationExperimentScenarioTests.test_e15_cooperation_is_profile_selected_and_receiver_driven(self) -> None` |  |
