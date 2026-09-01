# experiments/mcsk_v0_pilot_02/tests/test_transactions.py 函数索引

> 确定性生成 | 总行数: 294 | 定义数: 21 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_artifacts` | function | `_artifacts() -> dict[str, dict[str, object]]` |  |
| `BatchTransactionTests` | class | `class BatchTransactionTests(unittest.TestCase)` |  |
| `BatchTransactionTests.test_execution_failure_retains_failed_lock_and_refuses_retry` | method | `BatchTransactionTests.test_execution_failure_retains_failed_lock_and_refuses_retry(self) -> None` |  |
| `BatchTransactionTests.test_summary_rename_failure_rolls_back_and_preserves_stage` | method | `BatchTransactionTests.test_summary_rename_failure_rolls_back_and_preserves_stage(self) -> None` |  |
| `BatchTransactionTests.test_summary_rename_failure_rolls_back_and_preserves_stage.<locals>.fail_summary_rename` | nested_function | `BatchTransactionTests.test_summary_rename_failure_rolls_back_and_preserves_stage.<locals>.fail_summary_rename(path: Path, target: Path) -> Path` |  |
| `BatchTransactionTests.test_success_cleans_transaction_state_only_after_pair_commit` | method | `BatchTransactionTests.test_success_cleans_transaction_state_only_after_pair_commit(self) -> None` |  |
| `FreezeTransactionTests` | class | `class FreezeTransactionTests(unittest.TestCase)` |  |
| `FreezeTransactionTests.test_stale_freeze_stage_inventory_is_exact` | method | `FreezeTransactionTests.test_stale_freeze_stage_inventory_is_exact(self) -> None` |  |
| `FreezeTransactionTests.test_readonly_freeze_stage_cleanup` | method | `FreezeTransactionTests.test_readonly_freeze_stage_cleanup(self) -> None` |  |
| `FreezeTransactionTests.test_negative_then_main_failure_rolls_back_both_and_clears_marker` | method | `FreezeTransactionTests.test_negative_then_main_failure_rolls_back_both_and_clears_marker(self) -> None` |  |
| `FreezeTransactionTests.test_negative_then_main_failure_rolls_back_both_and_clears_marker.<locals>.fail_main_move` | nested_function | `FreezeTransactionTests.test_negative_then_main_failure_rolls_back_both_and_clears_marker.<locals>.fail_main_move(path: Path, target: Path) -> Path` |  |
| `FreezeTransactionTests.test_freeze_refuses_stale_batch_recovery_state` | method | `FreezeTransactionTests.test_freeze_refuses_stale_batch_recovery_state(self) -> None` |  |
| `E5TransactionTests` | class | `class E5TransactionTests(unittest.TestCase)` |  |
| `E5TransactionTests.test_results_inventory_is_exact_before_and_after_e5` | method | `E5TransactionTests.test_results_inventory_is_exact_before_and_after_e5(self) -> None` |  |
| `E5TransactionTests.test_recovery_checker_rejects_even_empty_stale_lock_directory` | method | `E5TransactionTests.test_recovery_checker_rejects_even_empty_stale_lock_directory(self) -> None` |  |
| `E5TransactionTests.test_success_is_complete_and_refuses_overwrite` | method | `E5TransactionTests.test_success_is_complete_and_refuses_overwrite(self) -> None` |  |
| `E5TransactionTests.test_stale_marker_and_stage_are_each_refused` | method | `E5TransactionTests.test_stale_marker_and_stage_are_each_refused(self) -> None` |  |
| `E5TransactionTests.test_rename_failure_rolls_back_all_targets` | method | `E5TransactionTests.test_rename_failure_rolls_back_all_targets(self) -> None` |  |
| `E5TransactionTests.test_rename_failure_rolls_back_all_targets.<locals>.fail_one_stage_move` | nested_function | `E5TransactionTests.test_rename_failure_rolls_back_all_targets.<locals>.fail_one_stage_move(path: Path, target: Path) -> Path` |  |
| `E5TransactionTests.test_uncertain_rollback_retains_marker_stage_and_partial_target` | method | `E5TransactionTests.test_uncertain_rollback_retains_marker_stage_and_partial_target(self) -> None` |  |
| `E5TransactionTests.test_uncertain_rollback_retains_marker_stage_and_partial_target.<locals>.fail_commit_and_rollback` | nested_function | `E5TransactionTests.test_uncertain_rollback_retains_marker_stage_and_partial_target.<locals>.fail_commit_and_rollback(path: Path, target: Path) -> Path` |  |
