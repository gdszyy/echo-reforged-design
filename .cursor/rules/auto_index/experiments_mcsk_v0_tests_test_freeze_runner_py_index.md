# experiments/mcsk_v0/tests/test_freeze_runner.py 函数索引

> 确定性生成 | 总行数: 339 | 定义数: 21 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `sealed_manifests` | function | `sealed_manifests() -> tuple[dict, dict]` |  |
| `reseal` | function | `reseal(main: dict) -> None` |  |
| `FrozenManifestContractTests` | class | `class FrozenManifestContractTests(unittest.TestCase)` |  |
| `FrozenManifestContractTests.test_exact_matrix_identity_order_keys_and_values_are_required` | method | `FrozenManifestContractTests.test_exact_matrix_identity_order_keys_and_values_are_required(self) -> None` |  |
| `FrozenManifestContractTests.test_component_history_is_the_exact_registered_fragment_schema` | method | `FrozenManifestContractTests.test_component_history_is_the_exact_registered_fragment_schema(self) -> None` |  |
| `FrozenManifestContractTests.test_full_preregistration_cannot_be_rewritten_and_resealed` | method | `FrozenManifestContractTests.test_full_preregistration_cannot_be_rewritten_and_resealed(self) -> None` |  |
| `FrozenManifestContractTests.test_retired_draft_conditions_are_disclosed_and_distinct` | method | `FrozenManifestContractTests.test_retired_draft_conditions_are_disclosed_and_distinct(self) -> None` |  |
| `FrozenManifestContractTests.test_payload_hash_and_nonempty_complete_frozen_mapping_are_required` | method | `FrozenManifestContractTests.test_payload_hash_and_nonempty_complete_frozen_mapping_are_required(self) -> None` |  |
| `FrozenManifestContractTests.test_negative_manifest_is_strictly_bound_to_main` | method | `FrozenManifestContractTests.test_negative_manifest_is_strictly_bound_to_main(self) -> None` |  |
| `AtomicBatchTests` | class | `class AtomicBatchTests(unittest.TestCase)` |  |
| `AtomicBatchTests.test_generation_failure_leaves_no_partial_raw_or_summary` | method | `AtomicBatchTests.test_generation_failure_leaves_no_partial_raw_or_summary(self) -> None` |  |
| `AtomicBatchTests.test_generation_failure_leaves_no_partial_raw_or_summary.<locals>.fail_on_second` | nested_function | `AtomicBatchTests.test_generation_failure_leaves_no_partial_raw_or_summary.<locals>.fail_on_second(**_kwargs)` |  |
| `AtomicBatchTests.test_summary_conflict_refuses_before_generation` | method | `AtomicBatchTests.test_summary_conflict_refuses_before_generation(self) -> None` |  |
| `AtomicBatchTests.test_summary_commit_failure_rolls_raw_directory_back` | method | `AtomicBatchTests.test_summary_commit_failure_rolls_raw_directory_back(self) -> None` |  |
| `AtomicBatchTests.test_summary_commit_failure_rolls_raw_directory_back.<locals>.controlled_rename` | nested_function | `AtomicBatchTests.test_summary_commit_failure_rolls_raw_directory_back.<locals>.controlled_rename(source: Path, target: Path)` |  |
| `AtomicBatchTests.test_e4_requires_bound_manifests_and_commits_exactly_nine_once` | method | `AtomicBatchTests.test_e4_requires_bound_manifests_and_commits_exactly_nine_once(self) -> None` |  |
| `AtomicBatchTests.test_f_and_r_commit_exact_static_cardinality_with_frozen_gates` | method | `AtomicBatchTests.test_f_and_r_commit_exact_static_cardinality_with_frozen_gates(self) -> None` |  |
| `AtomicBatchTests.test_f_and_r_commit_exact_static_cardinality_with_frozen_gates.<locals>.fake_formation` | nested_function | `AtomicBatchTests.test_f_and_r_commit_exact_static_cardinality_with_frozen_gates.<locals>.fake_formation(**kwargs)` |  |
| `AtomicBatchTests.test_f_and_r_commit_exact_static_cardinality_with_frozen_gates.<locals>.fake_confirmation` | nested_function | `AtomicBatchTests.test_f_and_r_commit_exact_static_cardinality_with_frozen_gates.<locals>.fake_confirmation(**kwargs)` |  |
| `AtomicBatchTests.test_r_rejects_jointly_rehashed_f_source_identity_tamper` | method | `AtomicBatchTests.test_r_rejects_jointly_rehashed_f_source_identity_tamper(self) -> None` |  |
| `AtomicBatchTests.test_r_rejects_jointly_rehashed_f_source_identity_tamper.<locals>.fake_formation` | nested_function | `AtomicBatchTests.test_r_rejects_jointly_rehashed_f_source_identity_tamper.<locals>.fake_formation(**kwargs)` |  |
