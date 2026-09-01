# prototype/narrative_mvp/tests/test_runtime_invariants.py 函数索引

> 确定性生成 | 总行数: 450 | 定义数: 23 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `RuntimeNarrativeInvariantTests` | class | `class RuntimeNarrativeInvariantTests(unittest.TestCase)` |  |
| `RuntimeNarrativeInvariantTests.setUpClass` | method | `RuntimeNarrativeInvariantTests.setUpClass(cls) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_fixture_baseline_covers_two_cycles_and_10_to_15_event_types` | method | `RuntimeNarrativeInvariantTests.test_fixture_baseline_covers_two_cycles_and_10_to_15_event_types(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_same_journal_pack_and_seed_are_byte_identical_for_100_runs` | method | `RuntimeNarrativeInvariantTests.test_same_journal_pack_and_seed_are_byte_identical_for_100_runs(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_fact_graph_is_fully_rebuilt_from_each_event_journal` | method | `RuntimeNarrativeInvariantTests.test_fact_graph_is_fully_rebuilt_from_each_event_journal(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_planning_never_mutates_or_rehashes_the_event_journal` | method | `RuntimeNarrativeInvariantTests.test_planning_never_mutates_or_rehashes_the_event_journal(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_every_canonical_claim_cites_known_fact_ids` | method | `RuntimeNarrativeInvariantTests.test_every_canonical_claim_cites_known_fact_ids(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_required_pattern_facts_are_bound_or_cited` | method | `RuntimeNarrativeInvariantTests.test_required_pattern_facts_are_bound_or_cited(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_missing_causal_edge_is_never_upgraded_from_rumor` | method | `RuntimeNarrativeInvariantTests.test_missing_causal_edge_is_never_upgraded_from_rumor(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_explicit_heroic_causal_chain_remains_canonical` | method | `RuntimeNarrativeInvariantTests.test_explicit_heroic_causal_chain_remains_canonical(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_registered_edge_never_canonicalizes_uncertain_endpoint_facts` | method | `RuntimeNarrativeInvariantTests.test_registered_edge_never_canonicalizes_uncertain_endpoint_facts(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_removing_mining_belief_uses_safe_chronicle_without_rumor` | method | `RuntimeNarrativeInvariantTests.test_removing_mining_belief_uses_safe_chronicle_without_rumor(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_changing_seed_never_changes_rebuilt_facts` | method | `RuntimeNarrativeInvariantTests.test_changing_seed_never_changes_rebuilt_facts(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_no_solution_never_backfills_a_past_canonical_event` | method | `RuntimeNarrativeInvariantTests.test_no_solution_never_backfills_a_past_canonical_event(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_pattern_pack_refs_versions_slots_and_schemas_are_legal` | method | `RuntimeNarrativeInvariantTests.test_pattern_pack_refs_versions_slots_and_schemas_are_legal(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_pack_rejects_event_type_absent_from_event_record_contract` | method | `RuntimeNarrativeInvariantTests.test_pack_rejects_event_type_absent_from_event_record_contract(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_invalid_audience_belief_references_are_rejected` | method | `RuntimeNarrativeInvariantTests.test_invalid_audience_belief_references_are_rejected(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_invalid_audience_belief_references_are_rejected.<locals>.mutated_beliefs` | nested_function | `RuntimeNarrativeInvariantTests.test_invalid_audience_belief_references_are_rejected.<locals>.mutated_beliefs(kind: str) -> dict[str, object]` |  |
| `RuntimeNarrativeInvariantTests._assert_factual_chronicle_fallback_is_legal` | method | `RuntimeNarrativeInvariantTests._assert_factual_chronicle_fallback_is_legal(self, fixture: dict[str, object], result: dict[str, object]) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_no_match_uses_registered_factual_chronicle_without_inventing_past` | method | `RuntimeNarrativeInvariantTests.test_no_match_uses_registered_factual_chronicle_without_inventing_past(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_budget_exhaustion_uses_the_same_registered_fallback_contract` | method | `RuntimeNarrativeInvariantTests.test_budget_exhaustion_uses_the_same_registered_fallback_contract(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_fixed_node_budgets_always_terminate_within_budget` | method | `RuntimeNarrativeInvariantTests.test_fixed_node_budgets_always_terminate_within_budget(self) -> None` |  |
| `RuntimeNarrativeInvariantTests.test_dead_actor_future_backfill_is_rejected` | method | `RuntimeNarrativeInvariantTests.test_dead_actor_future_backfill_is_rejected(self) -> None` |  |
