# experiments/mcsk_v0/tests/test_acceptance_audit.py 函数索引

> 确定性生成 | 总行数: 486 | 定义数: 34 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_load_module` | function | `_load_module(name: str, path: Path)` |  |
| `_formation_fixture` | function | `_formation_fixture(manifest: dict, eligibility: str) -> tuple[list[dict], dict[str, str]]` |  |
| `_r_log` | function | `_r_log(manifest: dict, f_logs: list[dict], raw_hashes: dict[str, str], *, arm: str, status: str, tape_index: int=0) -> dict` |  |
| `FrozenRGateAcceptanceTests` | class | `class FrozenRGateAcceptanceTests(unittest.TestCase)` |  |
| `FrozenRGateAcceptanceTests.setUp` | method | `FrozenRGateAcceptanceTests.setUp(self) -> None` |  |
| `FrozenRGateAcceptanceTests.verify` | method | `FrozenRGateAcceptanceTests.verify(self, f_logs: list[dict], r_logs: list[dict], raw_hashes: dict[str, str])` |  |
| `FrozenRGateAcceptanceTests.test_coordinated_double_not_entered_cannot_hide_fwd_eligible_pair` | method | `FrozenRGateAcceptanceTests.test_coordinated_double_not_entered_cannot_hide_fwd_eligible_pair(self) -> None` |  |
| `FrozenRGateAcceptanceTests.test_m_hidden_cannot_be_falsely_not_entered_when_visible_checkpoint_is_fwd` | method | `FrozenRGateAcceptanceTests.test_m_hidden_cannot_be_falsely_not_entered_when_visible_checkpoint_is_fwd(self) -> None` |  |
| `FrozenRGateAcceptanceTests.test_inverse_entered_status_cannot_bypass_fwd_gate_with_mem_checkpoint` | method | `FrozenRGateAcceptanceTests.test_inverse_entered_status_cannot_bypass_fwd_gate_with_mem_checkpoint(self) -> None` |  |
| `FrozenRGateAcceptanceTests.test_family_gate_and_entered_source_arm_are_bound_to_frozen_arm` | method | `FrozenRGateAcceptanceTests.test_family_gate_and_entered_source_arm_are_bound_to_frozen_arm(self) -> None` |  |
| `FrozenRGateAcceptanceTests.test_coordinated_none_and_checkpoint_deletion_cannot_hide_formed_state` | method | `FrozenRGateAcceptanceTests.test_coordinated_none_and_checkpoint_deletion_cannot_hide_formed_state(self) -> None` |  |
| `FrozenRGateAcceptanceTests.test_false_snapshot_and_declared_mem_fwd_are_independently_rejected` | method | `FrozenRGateAcceptanceTests.test_false_snapshot_and_declared_mem_fwd_are_independently_rejected(self) -> None` |  |
| `FrozenRGateAcceptanceTests.test_checkpoint_content_and_formation_event_lineage_are_bound` | method | `FrozenRGateAcceptanceTests.test_checkpoint_content_and_formation_event_lineage_are_bound(self) -> None` |  |
| `FrozenRGateAcceptanceTests.test_entered_r_binds_concrete_start_state_replay_and_final_continuity` | method | `FrozenRGateAcceptanceTests.test_entered_r_binds_concrete_start_state_replay_and_final_continuity(self) -> None` |  |
| `FrozenRGateAcceptanceTests.test_truthful_looking_start_metadata_cannot_hide_replay_or_full_state_difference` | method | `FrozenRGateAcceptanceTests.test_truthful_looking_start_metadata_cannot_hide_replay_or_full_state_difference(self) -> None` |  |
| `FrozenRGateAcceptanceTests.test_single_log_audit_enforces_formal_f_checkpoint_and_r_state_hash_contracts` | method | `FrozenRGateAcceptanceTests.test_single_log_audit_enforces_formal_f_checkpoint_and_r_state_hash_contracts(self) -> None` |  |
| `E4IndependentAcceptanceTests` | class | `class E4IndependentAcceptanceTests(unittest.TestCase)` |  |
| `E4IndependentAcceptanceTests.setUp` | method | `E4IndependentAcceptanceTests.setUp(self) -> None` |  |
| `E4IndependentAcceptanceTests.verify` | method | `E4IndependentAcceptanceTests.verify(self, logs: list[dict])` |  |
| `E4IndependentAcceptanceTests.test_exact_runtime_replay_and_frozen_rejection_objects_pass` | method | `E4IndependentAcceptanceTests.test_exact_runtime_replay_and_frozen_rejection_objects_pass(self) -> None` |  |
| `E4IndependentAcceptanceTests.test_coordinated_code_or_stage_and_anchor_tamper_fails_exact_replay` | method | `E4IndependentAcceptanceTests.test_coordinated_code_or_stage_and_anchor_tamper_fails_exact_replay(self) -> None` |  |
| `E4IndependentAcceptanceTests.test_same_code_injection_swap_and_negative_manifest_reorder_are_rejected` | method | `E4IndependentAcceptanceTests.test_same_code_injection_swap_and_negative_manifest_reorder_are_rejected(self) -> None` |  |
| `E4IndependentAcceptanceTests.test_genuine_replayed_negative_gate_failure_remains_archivable_as_fail` | method | `E4IndependentAcceptanceTests.test_genuine_replayed_negative_gate_failure_remains_archivable_as_fail(self) -> None` |  |
| `E4IndependentAcceptanceTests.test_e4_summary_semantics_are_recomputed_not_trusted` | method | `E4IndependentAcceptanceTests.test_e4_summary_semantics_are_recomputed_not_trusted(self) -> None` |  |
| `_artifacts` | function | `_artifacts() -> dict[str, dict]` |  |
| `E5ArtifactTransactionTests` | class | `class E5ArtifactTransactionTests(unittest.TestCase)` |  |
| `E5ArtifactTransactionTests.test_losing_exclusive_marker_race_cleans_only_its_own_stage` | method | `E5ArtifactTransactionTests.test_losing_exclusive_marker_race_cleans_only_its_own_stage(self) -> None` |  |
| `E5ArtifactTransactionTests.test_losing_exclusive_marker_race_cleans_only_its_own_stage.<locals>.competing_marker` | nested_function | `E5ArtifactTransactionTests.test_losing_exclusive_marker_race_cleans_only_its_own_stage.<locals>.competing_marker(path: Path, mode: str='r', *args, **kwargs)` |  |
| `E5ArtifactTransactionTests.test_marker_is_durable_before_first_move_and_removed_after_exact_commit` | method | `E5ArtifactTransactionTests.test_marker_is_durable_before_first_move_and_removed_after_exact_commit(self) -> None` |  |
| `E5ArtifactTransactionTests.test_marker_is_durable_before_first_move_and_removed_after_exact_commit.<locals>.assert_marker_then_rename` | nested_function | `E5ArtifactTransactionTests.test_marker_is_durable_before_first_move_and_removed_after_exact_commit.<locals>.assert_marker_then_rename(source: Path, target: Path)` |  |
| `E5ArtifactTransactionTests.test_ordinary_commit_failure_rolls_back_and_clears_marker` | method | `E5ArtifactTransactionTests.test_ordinary_commit_failure_rolls_back_and_clears_marker(self) -> None` |  |
| `E5ArtifactTransactionTests.test_ordinary_commit_failure_rolls_back_and_clears_marker.<locals>.fail_second_commit` | nested_function | `E5ArtifactTransactionTests.test_ordinary_commit_failure_rolls_back_and_clears_marker.<locals>.fail_second_commit(source: Path, target: Path)` |  |
| `E5ArtifactTransactionTests.test_failed_rollback_retains_auditable_marker_and_blocks_retry` | method | `E5ArtifactTransactionTests.test_failed_rollback_retains_auditable_marker_and_blocks_retry(self) -> None` |  |
| `E5ArtifactTransactionTests.test_failed_rollback_retains_auditable_marker_and_blocks_retry.<locals>.fail_commit_and_rollback` | nested_function | `E5ArtifactTransactionTests.test_failed_rollback_retains_auditable_marker_and_blocks_retry.<locals>.fail_commit_and_rollback(source: Path, target: Path)` |  |
