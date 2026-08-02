# prototype/mcsk_ecosystem/tests/test_cli.py 函数索引

> 确定性生成 | 总行数: 415 | 定义数: 25 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `VerificationInventoryTests` | class | `class VerificationInventoryTests(unittest.TestCase)` |  |
| `VerificationInventoryTests.test_quick_profile_covers_core_and_both_game_ui_suites` | method | `VerificationInventoryTests.test_quick_profile_covers_core_and_both_game_ui_suites(self) -> None` |  |
| `VerificationInventoryTests.test_full_profile_covers_every_required_regression_surface` | method | `VerificationInventoryTests.test_full_profile_covers_every_required_regression_surface(self) -> None` |  |
| `VerificationInventoryTests.test_verification_runs_without_bytecode_and_reports_failure` | method | `VerificationInventoryTests.test_verification_runs_without_bytecode_and_reports_failure(self) -> None` |  |
| `VerificationInventoryTests.test_verification_runs_without_bytecode_and_reports_failure.<locals>.fake_runner` | nested_function | `VerificationInventoryTests.test_verification_runs_without_bytecode_and_reports_failure.<locals>.fake_runner(command: list[str], **kwargs: object) -> SimpleNamespace` |  |
| `ServiceFactoryTests` | class | `class ServiceFactoryTests(unittest.TestCase)` |  |
| `ServiceFactoryTests.test_default_factory_contract_is_stable` | method | `ServiceFactoryTests.test_default_factory_contract_is_stable(self) -> None` |  |
| `ServiceFactoryTests.test_factory_is_loaded_only_when_requested` | method | `ServiceFactoryTests.test_factory_is_loaded_only_when_requested(self) -> None` |  |
| `ExperimentCommandTests` | class | `class ExperimentCommandTests(unittest.TestCase)` |  |
| `ExperimentCommandTests._write_index` | method | `ExperimentCommandTests._write_index(self, root: Path, verdict: str='PASS', *, variants: dict[str, list[str]] \| None=None) -> dict[Path, SimpleNamespace]` |  |
| `ExperimentCommandTests._archive_factory` | method | `ExperimentCommandTests._archive_factory(archives: dict[Path, SimpleNamespace])` |  |
| `ExperimentCommandTests._archive_factory.<locals>.factory` | nested_function | `ExperimentCommandTests._archive_factory.<locals>.factory(path: str \| Path) -> SimpleNamespace` |  |
| `ExperimentCommandTests.test_status_and_index_are_read_only_index_operations` | method | `ExperimentCommandTests.test_status_and_index_are_read_only_index_operations(self) -> None` |  |
| `ExperimentCommandTests.test_status_rejects_an_index_without_a_verified_archive` | method | `ExperimentCommandTests.test_status_rejects_an_index_without_a_verified_archive(self) -> None` |  |
| `ExperimentCommandTests.test_status_requires_the_exact_e01_through_e15_suite` | method | `ExperimentCommandTests.test_status_requires_the_exact_e01_through_e15_suite(self) -> None` |  |
| `ExperimentCommandTests.test_status_verifies_variant_archive_and_primary_variant_commitments` | method | `ExperimentCommandTests.test_status_verifies_variant_archive_and_primary_variant_commitments(self) -> None` |  |
| `ExperimentCommandTests.test_status_rejects_an_undeclared_variant_directory` | method | `ExperimentCommandTests.test_status_rejects_an_undeclared_variant_directory(self) -> None` |  |
| `ExperimentCommandTests.test_status_crosschecks_variant_facts_against_the_verified_archive` | method | `ExperimentCommandTests.test_status_crosschecks_variant_facts_against_the_verified_archive(self) -> None` |  |
| `ExperimentCommandTests.test_missing_index_is_a_concise_cli_error` | method | `ExperimentCommandTests.test_missing_index_is_a_concise_cli_error(self) -> None` |  |
| `ExperimentCommandTests.test_malformed_index_fails_closed` | method | `ExperimentCommandTests.test_malformed_index_fails_closed(self) -> None` |  |
| `ExperimentCommandTests.test_index_hash_is_required_and_verified` | method | `ExperimentCommandTests.test_index_hash_is_required_and_verified(self) -> None` |  |
| `ExperimentCommandTests.test_generated_index_persists_its_self_commitment` | method | `ExperimentCommandTests.test_generated_index_persists_its_self_commitment(self) -> None` |  |
| `ExperimentCommandTests.test_selected_experiments_delegate_to_existing_runner` | method | `ExperimentCommandTests.test_selected_experiments_delegate_to_existing_runner(self) -> None` |  |
| `ExperimentCommandTests.test_selected_experiments_delegate_to_existing_runner.<locals>.fake_run` | nested_function | `ExperimentCommandTests.test_selected_experiments_delegate_to_existing_runner.<locals>.fake_run(output_root: Path, selected: list[str] \| None, *, progress)` |  |
| `ExperimentCommandTests.test_all_and_ids_fail_closed_instead_of_choosing_silently` | method | `ExperimentCommandTests.test_all_and_ids_fail_closed_instead_of_choosing_silently(self) -> None` |  |
