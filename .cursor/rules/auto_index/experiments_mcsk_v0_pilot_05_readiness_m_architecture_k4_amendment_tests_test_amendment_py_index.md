# experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/tests/test_amendment.py 函数索引

> 确定性生成 | 总行数: 355 | 定义数: 41 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_load_module` | function | `_load_module(name: str, path: Path)` |  |
| `_rule` | function | `_rule() -> dict` |  |
| `_base_evidence` | function | `_base_evidence(delta: bool=False) -> dict` |  |
| `ClassifierTruthTests` | class | `class ClassifierTruthTests(unittest.TestCase)` |  |
| `ClassifierTruthTests.test_01_all_zero_complete_support_is_scoped_falsifier` | method | `ClassifierTruthTests.test_01_all_zero_complete_support_is_scoped_falsifier(self) -> None` |  |
| `ClassifierTruthTests.test_02_any_projection_delta_is_not_falsified` | method | `ClassifierTruthTests.test_02_any_projection_delta_is_not_falsified(self) -> None` |  |
| `ClassifierTruthTests.test_03_each_support_gate_not_proved_is_inconclusive_even_with_delta` | method | `ClassifierTruthTests.test_03_each_support_gate_not_proved_is_inconclusive_even_with_delta(self) -> None` |  |
| `ClassifierTruthTests.test_04_each_integrity_not_proved_is_inconclusive` | method | `ClassifierTruthTests.test_04_each_integrity_not_proved_is_inconclusive(self) -> None` |  |
| `ClassifierTruthTests.test_05_each_explicit_integrity_breach_is_invalid` | method | `ClassifierTruthTests.test_05_each_explicit_integrity_breach_is_invalid(self) -> None` |  |
| `ClassifierTruthTests.test_06_breach_precedes_unproved_support` | method | `ClassifierTruthTests.test_06_breach_precedes_unproved_support(self) -> None` |  |
| `ClassifierTruthTests.test_07_synthetic_fixture_is_out_of_scope` | method | `ClassifierTruthTests.test_07_synthetic_fixture_is_out_of_scope(self) -> None` |  |
| `ClassifierTruthTests.test_08_pilot04_is_out_of_scope` | method | `ClassifierTruthTests.test_08_pilot04_is_out_of_scope(self) -> None` |  |
| `ClassifierTruthTests.test_09_q_and_p_are_out_of_scope` | method | `ClassifierTruthTests.test_09_q_and_p_are_out_of_scope(self) -> None` |  |
| `ClassifierTruthTests.test_10_wrong_amendment_identity_is_invalid` | method | `ClassifierTruthTests.test_10_wrong_amendment_identity_is_invalid(self) -> None` |  |
| `ClassifierIntegrityTests` | class | `class ClassifierIntegrityTests(unittest.TestCase)` |  |
| `ClassifierIntegrityTests.test_11_empty_support_cannot_falsify` | method | `ClassifierIntegrityTests.test_11_empty_support_cannot_falsify(self) -> None` |  |
| `ClassifierIntegrityTests.test_12_duplicate_predeclared_unit_id_is_schema_error` | method | `ClassifierIntegrityTests.test_12_duplicate_predeclared_unit_id_is_schema_error(self) -> None` |  |
| `ClassifierIntegrityTests.test_13_missing_or_extra_unit_contradicts_all_pass` | method | `ClassifierIntegrityTests.test_13_missing_or_extra_unit_contradicts_all_pass(self) -> None` |  |
| `ClassifierIntegrityTests.test_14_later_or_proxy_endpoint_is_invalid` | method | `ClassifierIntegrityTests.test_14_later_or_proxy_endpoint_is_invalid(self) -> None` |  |
| `ClassifierIntegrityTests.test_15_caller_supplied_boolean_delta_is_rejected` | method | `ClassifierIntegrityTests.test_15_caller_supplied_boolean_delta_is_rejected(self) -> None` |  |
| `ClassifierIntegrityTests.test_16_malformed_or_uppercase_projection_hash_is_schema_error` | method | `ClassifierIntegrityTests.test_16_malformed_or_uppercase_projection_hash_is_schema_error(self) -> None` |  |
| `ClassifierIntegrityTests.test_17_observation_schema_extra_field_is_invalid` | method | `ClassifierIntegrityTests.test_17_observation_schema_extra_field_is_invalid(self) -> None` |  |
| `ClassifierIntegrityTests.test_18_ineligible_or_inactive_all_pass_unit_is_invalid` | method | `ClassifierIntegrityTests.test_18_ineligible_or_inactive_all_pass_unit_is_invalid(self) -> None` |  |
| `ClassifierIntegrityTests.test_19_unit_order_does_not_change_verdict` | method | `ClassifierIntegrityTests.test_19_unit_order_does_not_change_verdict(self) -> None` |  |
| `ClassifierIntegrityTests.test_20_gate_inventory_or_status_drift_is_schema_error` | method | `ClassifierIntegrityTests.test_20_gate_inventory_or_status_drift_is_schema_error(self) -> None` |  |
| `ClassifierIntegrityTests.test_21_ineffective_rule_cannot_classify` | method | `ClassifierIntegrityTests.test_21_ineffective_rule_cannot_classify(self) -> None` |  |
| `ClassifierIntegrityTests.test_22_repeated_classification_is_deterministic` | method | `ClassifierIntegrityTests.test_22_repeated_classification_is_deterministic(self) -> None` |  |
| `ClassifierIntegrityTests.test_23_caller_cannot_delete_rule_gates_and_falsify` | method | `ClassifierIntegrityTests.test_23_caller_cannot_delete_rule_gates_and_falsify(self) -> None` |  |
| `ClassifierIntegrityTests.test_24_caller_cannot_replace_authorized_endpoint` | method | `ClassifierIntegrityTests.test_24_caller_cannot_replace_authorized_endpoint(self) -> None` |  |
| `ClassifierIntegrityTests.test_25_caller_cannot_rebind_owner_base_or_scope` | method | `ClassifierIntegrityTests.test_25_caller_cannot_rebind_owner_base_or_scope(self) -> None` |  |
| `IndependentValidatorTests` | class | `class IndependentValidatorTests(unittest.TestCase)` |  |
| `IndependentValidatorTests.test_23_canonical_independent_validation_passes` | method | `IndependentValidatorTests.test_23_canonical_independent_validation_passes(self) -> None` |  |
| `IndependentValidatorTests.test_24_rule_tamper_fails_exact_pin` | method | `IndependentValidatorTests.test_24_rule_tamper_fails_exact_pin(self) -> None` |  |
| `IndependentValidatorTests.test_25_owner_authorization_broadening_fails` | method | `IndependentValidatorTests.test_25_owner_authorization_broadening_fails(self) -> None` |  |
| `IndependentValidatorTests.test_26_assessment_fake_empirical_verdict_fails` | method | `IndependentValidatorTests.test_26_assessment_fake_empirical_verdict_fails(self) -> None` |  |
| `IndependentValidatorTests.test_27_classifier_fake_boolean_or_constant_result_fails_hash_and_ast` | method | `IndependentValidatorTests.test_27_classifier_fake_boolean_or_constant_result_fails_hash_and_ast(self) -> None` |  |
| `IndependentValidatorTests.test_28_base_k4_tamper_fails_history_pin` | method | `IndependentValidatorTests.test_28_base_k4_tamper_fails_history_pin(self) -> None` |  |
| `IndependentValidatorTests.test_29_pilot04_formal_inventory_deletion_fails` | method | `IndependentValidatorTests.test_29_pilot04_formal_inventory_deletion_fails(self) -> None` |  |
| `IndependentValidatorTests.test_30_locked_manifest_drift_fails` | method | `IndependentValidatorTests.test_30_locked_manifest_drift_fails(self) -> None` |  |
| `IndependentValidatorTests.test_31_duplicate_json_key_fails_strict_parser` | method | `IndependentValidatorTests.test_31_duplicate_json_key_fails_strict_parser(self) -> None` |  |
| `IndependentValidatorTests.test_32_validator_import_graph_is_independent` | method | `IndependentValidatorTests.test_32_validator_import_graph_is_independent(self) -> None` |  |
