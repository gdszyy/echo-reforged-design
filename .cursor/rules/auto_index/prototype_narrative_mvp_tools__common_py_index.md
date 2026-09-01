# prototype/narrative_mvp/tools/_common.py 函数索引

> 确定性生成 | 总行数: 410 | 定义数: 27 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `fixture_paths` | function | `fixture_paths(names: Sequence[str] \| None=None) -> list[Path]` |  |
| `load_fixtures` | function | `load_fixtures(names: Sequence[str] \| None=None) -> list[dict[str, Any]]` |  |
| `generate_fixture` | function | `generate_fixture(fixture: Mapping[str, Any], *, pattern_pack: Mapping[str, Any] \| None=None, seed: int \| str \| None=None, node_budget: int \| None=None) -> dict[str, Any]` |  |
| `_records` | function | `_records(value: Any, key: str) -> list[dict[str, Any]]` |  |
| `graph_facts` | function | `graph_facts(graph: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `graph_causal_links` | function | `graph_causal_links(graph: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `graph_audience_beliefs` | function | `graph_audience_beliefs(graph: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `fact_by_id` | function | `fact_by_id(graph: Mapping[str, Any]) -> dict[str, dict[str, Any]]` |  |
| `belief_by_id` | function | `belief_by_id(graph: Mapping[str, Any]) -> dict[str, dict[str, Any]]` |  |
| `fact_ids_for_event_ids` | function | `fact_ids_for_event_ids(graph: Mapping[str, Any], event_ids: Iterable[str]) -> set[str]` |  |
| `bound_fact_ids` | function | `bound_fact_ids(result: Mapping[str, Any]) -> set[str]` |  |
| `cited_fact_ids` | function | `cited_fact_ids(result: Mapping[str, Any]) -> set[str]` |  |
| `event_ids_for_fact_ids` | function | `event_ids_for_fact_ids(graph: Mapping[str, Any], fact_ids: Iterable[str]) -> set[str]` |  |
| `causal_claims` | function | `causal_claims(result: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `causal_claim_event_pair` | function | `causal_claim_event_pair(claim: Mapping[str, Any], graph: Mapping[str, Any]) -> tuple[set[str], set[str]]` |  |
| `claim_projection` | function | `claim_projection(claim: Mapping[str, Any]) -> dict[str, Any]` |  |
| `fact_projection` | function | `fact_projection(fact: Mapping[str, Any]) -> dict[str, Any]` |  |
| `causal_link_projection` | function | `causal_link_projection(link: Mapping[str, Any]) -> dict[str, Any]` |  |
| `audience_belief_projection` | function | `audience_belief_projection(belief: Mapping[str, Any]) -> dict[str, Any]` |  |
| `rejection_projection` | function | `rejection_projection(rejection: Mapping[str, Any]) -> dict[str, Any]` |  |
| `seed_trace_projection` | function | `seed_trace_projection(trace: Any) -> Any` |  |
| `semantic_projection` | function | `semantic_projection(fixture: Mapping[str, Any], result: Mapping[str, Any]) -> dict[str, Any]` |  |
| `golden_path` | function | `golden_path(fixture: Mapping[str, Any]) -> Path` |  |
| `required_fact_coverage_errors` | function | `required_fact_coverage_errors(fixture: Mapping[str, Any], result: Mapping[str, Any]) -> list[str]` |  |
| `factual_claim_errors` | function | `factual_claim_errors(result: Mapping[str, Any]) -> list[str]` |  |
| `assert_byte_determinism` | function | `assert_byte_determinism(fixture: Mapping[str, Any], pattern_pack: Mapping[str, Any], runs: int) -> tuple[dict[str, Any], str]` |  |
| `rebuild_matches_result` | function | `rebuild_matches_result(fixture: Mapping[str, Any], result: Mapping[str, Any], pattern_pack: Mapping[str, Any]) -> bool` |  |
