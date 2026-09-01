# experiments/mcsk_v0/tests/test_audit.py 函数索引

> 确定性生成 | 总行数: 682 | 定义数: 30 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `hard_account` | function | `hard_account() -> dict` |  |
| `private_fwd` | function | `private_fwd() -> dict` |  |
| `private_memory_only` | function | `private_memory_only() -> dict` |  |
| `private_hidden` | function | `private_hidden() -> dict` |  |
| `event` | function | `event(event_id: str, kind: str, *, actor='A', parents=None, details=None, visible=None, delta=None, time='T3') -> dict` |  |
| `candidate` | function | `candidate(candidate_id: str, signature: str, category: str, parent_ids: list[str], parent_kinds: list[str], *, selected=False, rank=1, parent_sequence=None, primitives=None) -> dict` |  |
| `maintenance_candidate` | function | `maintenance_candidate(*, selected=True) -> dict` |  |
| `base_r` | function | `base_r(arm: str, *, state=None, candidates=None) -> dict` |  |
| `add_cue` | function | `add_cue(log: dict, cue_kind: str, *, delivered: bool) -> str \| None` |  |
| `mutate_initial_b_pain` | function | `mutate_initial_b_pain(log: dict) -> None` |  |
| `b_private_candidate` | function | `b_private_candidate(parent_event: str, *, signature='carry-held-object', selected=True) -> dict` |  |
| `b_hidden_candidate` | function | `b_hidden_candidate(parent_event='E0005', *, selected=True) -> dict` |  |
| `base_f` | function | `base_f(source_arm: str, state: dict, eligibility: str) -> dict` |  |
| `SingleLogAuditTests` | class | `class SingleLogAuditTests(unittest.TestCase)` |  |
| `SingleLogAuditTests.test_structure_parent_conservation_and_forbidden_access` | method | `SingleLogAuditTests.test_structure_parent_conservation_and_forbidden_access(self) -> None` |  |
| `SingleLogAuditTests.test_history_certificate_is_exact_and_observation_is_acquired` | method | `SingleLogAuditTests.test_history_certificate_is_exact_and_observation_is_acquired(self) -> None` |  |
| `SingleLogAuditTests.test_entered_r_rejects_second_t3_time_allocation` | method | `SingleLogAuditTests.test_entered_r_rejects_second_t3_time_allocation(self) -> None` |  |
| `SingleLogAuditTests.test_audit_rejects_unacquired_world_parent_time_bypass_and_renamed_meta` | method | `SingleLogAuditTests.test_audit_rejects_unacquired_world_parent_time_bypass_and_renamed_meta(self) -> None` |  |
| `SingleLogAuditTests.test_audit_rejects_phantom_time_actorless_effect_fake_history_and_future_source` | method | `SingleLogAuditTests.test_audit_rejects_phantom_time_actorless_effect_fake_history_and_future_source(self) -> None` |  |
| `SingleLogAuditTests.test_stage_outcome_taxonomy` | method | `SingleLogAuditTests.test_stage_outcome_taxonomy(self) -> None` |  |
| `ComparatorTests` | class | `class ComparatorTests(unittest.TestCase)` |  |
| `ComparatorTests.test_formation_vis_hid_summary` | method | `ComparatorTests.test_formation_vis_hid_summary(self) -> None` |  |
| `ComparatorTests.test_g_retention_pass_behavior_can_be_inconclusive` | method | `ComparatorTests.test_g_retention_pass_behavior_can_be_inconclusive(self) -> None` |  |
| `ComparatorTests.test_q_request_and_clue_trace_interpretation_candidate` | method | `ComparatorTests.test_q_request_and_clue_trace_interpretation_candidate(self) -> None` |  |
| `ComparatorTests.test_m_source_formation_and_q_on_lineage` | method | `ComparatorTests.test_m_source_formation_and_q_on_lineage(self) -> None` |  |
| `ComparatorTests.test_p_fragment_callable_changes_b_candidate_not_state` | method | `ComparatorTests.test_p_fragment_callable_changes_b_candidate_not_state(self) -> None` |  |
| `ComparatorTests.test_q_rejects_unknown_nonallowed_top_level_difference` | method | `ComparatorTests.test_q_rejects_unknown_nonallowed_top_level_difference(self) -> None` |  |
| `ComparatorTests.test_q_m_p_reject_replay_valid_physical_fixture_tampering` | method | `ComparatorTests.test_q_m_p_reject_replay_valid_physical_fixture_tampering(self) -> None` |  |
| `ComparatorTests.test_ab_all_three_edges_raw_equal` | method | `ComparatorTests.test_ab_all_three_edges_raw_equal(self) -> None` |  |
| `ComparatorTests.test_all_not_entered_is_aggregate_inconclusive` | method | `ComparatorTests.test_all_not_entered_is_aggregate_inconclusive(self) -> None` |  |
