# experiments/mcsk_v0_pilot_05_readiness/tests/test_readiness.py 函数索引

> 确定性生成 | 总行数: 316 | 定义数: 23 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_read_json` | function | `_read_json(relative: str) -> dict[str, Any]` |  |
| `_json_bytes` | function | `_json_bytes(value: Any) -> bytes` |  |
| `_sidecar` | function | `_sidecar(digest: str, name: str) -> bytes` |  |
| `_relock_contract` | function | `_relock_contract(contract: dict[str, Any]) -> dict[str, bytes]` |  |
| `_relock_plan_and_contract` | function | `_relock_plan_and_contract(plan: dict[str, Any], contract: dict[str, Any]) -> dict[str, bytes]` |  |
| `ReadinessPackageTests` | class | `class ReadinessPackageTests(unittest.TestCase)` |  |
| `ReadinessPackageTests.setUpClass` | method | `ReadinessPackageTests.setUpClass(cls) -> None` |  |
| `ReadinessPackageTests.assert_validation_fails` | method | `ReadinessPackageTests.assert_validation_fails(self, result: dict[str, Any], check_prefix: str) -> None` |  |
| `ReadinessPackageTests.test_01_canonical_package_passes_independent_validation` | method | `ReadinessPackageTests.test_01_canonical_package_passes_independent_validation(self) -> None` |  |
| `ReadinessPackageTests.test_02_relocked_non_rule_plan_tamper_still_fails_exact_pin` | method | `ReadinessPackageTests.test_02_relocked_non_rule_plan_tamper_still_fails_exact_pin(self) -> None` |  |
| `ReadinessPackageTests.test_03_relocked_readiness_rule_tamper_still_fails_rule_pin` | method | `ReadinessPackageTests.test_03_relocked_readiness_rule_tamper_still_fails_rule_pin(self) -> None` |  |
| `ReadinessPackageTests.test_04_relocked_protected_source_tamper_still_fails_source_pin` | method | `ReadinessPackageTests.test_04_relocked_protected_source_tamper_still_fails_source_pin(self) -> None` |  |
| `ReadinessPackageTests.test_05_relocked_claim_source_mapping_cannot_swap_q_for_m` | method | `ReadinessPackageTests.test_05_relocked_claim_source_mapping_cannot_swap_q_for_m(self) -> None` |  |
| `ReadinessPackageTests.test_06_fake_parent_kinds_behavior_consumer_cannot_upgrade_metadata` | method | `ReadinessPackageTests.test_06_fake_parent_kinds_behavior_consumer_cannot_upgrade_metadata(self) -> None` |  |
| `ReadinessPackageTests.test_07_claim_consumer_trace_cannot_be_removed_or_rewritten` | method | `ReadinessPackageTests.test_07_claim_consumer_trace_cannot_be_removed_or_rewritten(self) -> None` |  |
| `ReadinessPackageTests.test_08_q_m_p_cannot_be_deleted_or_merged` | method | `ReadinessPackageTests.test_08_q_m_p_cannot_be_deleted_or_merged(self) -> None` |  |
| `ReadinessPackageTests.test_09_coordinated_parent_only_proxy_promotion_still_fails` | method | `ReadinessPackageTests.test_09_coordinated_parent_only_proxy_promotion_still_fails(self) -> None` |  |
| `ReadinessPackageTests.test_10_stored_conclusion_cannot_override_independent_derivation` | method | `ReadinessPackageTests.test_10_stored_conclusion_cannot_override_independent_derivation(self) -> None` |  |
| `ReadinessPackageTests.test_11_ready_authorization_cannot_be_broadened_after_relock` | method | `ReadinessPackageTests.test_11_ready_authorization_cannot_be_broadened_after_relock(self) -> None` |  |
| `ReadinessPackageTests.test_12_readiness_algorithm_exercises_all_three_branches` | method | `ReadinessPackageTests.test_12_readiness_algorithm_exercises_all_three_branches(self) -> None` |  |
| `ReadinessPackageTests.test_13_ready_tuple_cannot_drop_required_boolean_keys` | method | `ReadinessPackageTests.test_13_ready_tuple_cannot_drop_required_boolean_keys(self) -> None` |  |
| `ReadinessPackageTests.test_14_validator_import_graph_and_subprocess_are_independent` | method | `ReadinessPackageTests.test_14_validator_import_graph_and_subprocess_are_independent(self) -> None` |  |
| `ReadinessPackageTests.test_15_strict_json_rejects_duplicate_keys_and_nonfinite_values` | method | `ReadinessPackageTests.test_15_strict_json_rejects_duplicate_keys_and_nonfinite_values(self) -> None` |  |
