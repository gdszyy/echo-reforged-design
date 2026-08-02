# prototype/mcsk_ecosystem/tests/test_civilization_recognition.py 函数索引

> 确定性生成 | 总行数: 591 | 定义数: 13 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_mine_engine` | function | `_mine_engine(*actor_ids: str) -> EcosystemEngine` |  |
| `_profile_selected_dissent_engine` | function | `_profile_selected_dissent_engine() -> tuple[EcosystemEngine, dict[str, object]]` |  |
| `_record_bidirectional_signal_chain` | function | `_record_bidirectional_signal_chain(engine: EcosystemEngine, actor_a: str, actor_b: str, *, break_observation_at_index: int \| None=None) -> list[dict[str, object]]` |  |
| `CivilizationRecognitionTests` | class | `class CivilizationRecognitionTests(unittest.TestCase)` |  |
| `CivilizationRecognitionTests.test_five_categories_are_evidence_bounded_and_read_only_under_disable_and_rename` | method | `CivilizationRecognitionTests.test_five_categories_are_evidence_bounded_and_read_only_under_disable_and_rename(self) -> None` |  |
| `CivilizationRecognitionTests.test_remote_one_way_unreceived_signals_do_not_create_a_cooperation_boundary` | method | `CivilizationRecognitionTests.test_remote_one_way_unreceived_signals_do_not_create_a_cooperation_boundary(self) -> None` |  |
| `CivilizationRecognitionTests.test_cooperation_requires_observed_links_and_ignores_unrelated_history` | method | `CivilizationRecognitionTests.test_cooperation_requires_observed_links_and_ignores_unrelated_history(self) -> None` |  |
| `CivilizationRecognitionTests.test_matching_current_claims_do_not_create_contested_control` | method | `CivilizationRecognitionTests.test_matching_current_claims_do_not_create_contested_control(self) -> None` |  |
| `CivilizationRecognitionTests.test_two_actor_dissent_is_inconclusive_and_withholds_private_counts` | method | `CivilizationRecognitionTests.test_two_actor_dissent_is_inconclusive_and_withholds_private_counts(self) -> None` |  |
| `CivilizationRecognitionTests.test_failed_child_access_is_attributed_to_active_ancestor_lock` | method | `CivilizationRecognitionTests.test_failed_child_access_is_attributed_to_active_ancestor_lock(self) -> None` |  |
| `CivilizationRecognitionTests.test_failed_child_access_matches_ancestor_closed_and_body_block_constraints` | method | `CivilizationRecognitionTests.test_failed_child_access_matches_ancestor_closed_and_body_block_constraints(self) -> None` |  |
| `CivilizationRecognitionTests.test_raw_event_arrays_require_hash_chain_and_state_replay` | method | `CivilizationRecognitionTests.test_raw_event_arrays_require_hash_chain_and_state_replay(self) -> None` |  |
| `CivilizationRecognitionTests.test_competing_claims_and_repeated_physical_denials_are_patterns_not_permissions` | method | `CivilizationRecognitionTests.test_competing_claims_and_repeated_physical_denials_are_patterns_not_permissions(self) -> None` |  |
