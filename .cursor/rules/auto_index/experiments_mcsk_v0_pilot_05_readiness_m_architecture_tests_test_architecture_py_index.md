# experiments/mcsk_v0_pilot_05_readiness/m_architecture/tests/test_architecture.py 函数索引

> 确定性生成 | 总行数: 254 | 定义数: 31 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_load_module` | function | `_load_module(name: str, path: Path)` |  |
| `_spec` | function | `_spec() -> dict` |  |
| `_assessment` | function | `_assessment() -> dict` |  |
| `ArchitectureBehaviorTests` | class | `class ArchitectureBehaviorTests(unittest.TestCase)` |  |
| `ArchitectureBehaviorTests.test_01_canonical_reference_qualification_passes` | method | `ArchitectureBehaviorTests.test_01_canonical_reference_qualification_passes(self) -> None` |  |
| `ArchitectureBehaviorTests.test_02_target_delta_is_an_outcome_not_a_qualification_gate` | method | `ArchitectureBehaviorTests.test_02_target_delta_is_an_outcome_not_a_qualification_gate(self) -> None` |  |
| `ArchitectureBehaviorTests.test_03_consumer_signature_has_no_arm_or_hidden_truth_input` | method | `ArchitectureBehaviorTests.test_03_consumer_signature_has_no_arm_or_hidden_truth_input(self) -> None` |  |
| `ArchitectureBehaviorTests.test_04_target_arm_unknown_q_payload_is_rejected` | method | `ArchitectureBehaviorTests.test_04_target_arm_unknown_q_payload_is_rejected(self) -> None` |  |
| `ArchitectureBehaviorTests.test_05_masked_independent_source_contamination_fails` | method | `ArchitectureBehaviorTests.test_05_masked_independent_source_contamination_fails(self) -> None` |  |
| `ArchitectureBehaviorTests.test_06_future_q_candidate_hidden_in_private_state_is_rejected` | method | `ArchitectureBehaviorTests.test_06_future_q_candidate_hidden_in_private_state_is_rejected(self) -> None` |  |
| `ArchitectureBehaviorTests.test_07_positive_control_must_change_concrete_semantics` | method | `ArchitectureBehaviorTests.test_07_positive_control_must_change_concrete_semantics(self) -> None` |  |
| `ArchitectureBehaviorTests.test_08_irrelevant_actor_cannot_leak_into_endpoint` | method | `ArchitectureBehaviorTests.test_08_irrelevant_actor_cannot_leak_into_endpoint(self) -> None` |  |
| `ArchitectureBehaviorTests.test_09_state_id_permutation_cannot_change_semantics` | method | `ArchitectureBehaviorTests.test_09_state_id_permutation_cannot_change_semantics(self) -> None` |  |
| `ArchitectureBehaviorTests.test_10_private_state_order_does_not_change_candidate_projection` | method | `ArchitectureBehaviorTests.test_10_private_state_order_does_not_change_candidate_projection(self) -> None` |  |
| `ArchitectureBehaviorTests.test_11_target_arm_order_does_not_change_qualification` | method | `ArchitectureBehaviorTests.test_11_target_arm_order_does_not_change_qualification(self) -> None` |  |
| `ArchitectureBehaviorTests.test_12_strict_json_rejects_duplicate_and_nonfinite` | method | `ArchitectureBehaviorTests.test_12_strict_json_rejects_duplicate_and_nonfinite(self) -> None` |  |
| `IndependentValidatorTests` | class | `class IndependentValidatorTests(unittest.TestCase)` |  |
| `IndependentValidatorTests.test_13_canonical_independent_validation_passes` | method | `IndependentValidatorTests.test_13_canonical_independent_validation_passes(self) -> None` |  |
| `IndependentValidatorTests.test_14_spec_tamper_fails_exact_pin` | method | `IndependentValidatorTests.test_14_spec_tamper_fails_exact_pin(self) -> None` |  |
| `IndependentValidatorTests.test_15_source_fake_arm_consumer_fails_hash_and_ast` | method | `IndependentValidatorTests.test_15_source_fake_arm_consumer_fails_hash_and_ast(self) -> None` |  |
| `IndependentValidatorTests.test_16_assessment_authorization_broadening_fails` | method | `IndependentValidatorTests.test_16_assessment_authorization_broadening_fails(self) -> None` |  |
| `IndependentValidatorTests.test_17_formal_inventory_deletion_fails` | method | `IndependentValidatorTests.test_17_formal_inventory_deletion_fails(self) -> None` |  |
| `IndependentValidatorTests.test_18_formal_inventory_addition_fails` | method | `IndependentValidatorTests.test_18_formal_inventory_addition_fails(self) -> None` |  |
| `IndependentValidatorTests.test_19_forbidden_pilot05_artifact_path_fails` | method | `IndependentValidatorTests.test_19_forbidden_pilot05_artifact_path_fails(self) -> None` |  |
| `IndependentValidatorTests.test_20_sidecar_whitespace_or_filename_drift_fails` | method | `IndependentValidatorTests.test_20_sidecar_whitespace_or_filename_drift_fails(self) -> None` |  |
| `IndependentValidatorTests.test_21_validator_import_graph_is_independent` | method | `IndependentValidatorTests.test_21_validator_import_graph_is_independent(self) -> None` |  |
| `IndependentValidatorTests.test_22_current_k4_authority_cannot_be_promoted_in_spec` | method | `IndependentValidatorTests.test_22_current_k4_authority_cannot_be_promoted_in_spec(self) -> None` |  |
| `IndependentValidatorTests.test_23_repeated_qualification_is_byte_deterministic` | method | `IndependentValidatorTests.test_23_repeated_qualification_is_byte_deterministic(self) -> None` |  |
| `IndependentValidatorTests.test_24_proxy_endpoint_promotion_fails_qualification` | method | `IndependentValidatorTests.test_24_proxy_endpoint_promotion_fails_qualification(self) -> None` |  |
| `IndependentValidatorTests.test_25_formal_inventory_content_tamper_fails` | method | `IndependentValidatorTests.test_25_formal_inventory_content_tamper_fails(self) -> None` |  |
| `IndependentValidatorTests.test_26_stored_governance_conclusion_cannot_override_derivation` | method | `IndependentValidatorTests.test_26_stored_governance_conclusion_cannot_override_derivation(self) -> None` |  |
