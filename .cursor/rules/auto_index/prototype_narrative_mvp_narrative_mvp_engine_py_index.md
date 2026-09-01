# prototype/narrative_mvp/narrative_mvp/engine.py 函数索引

> 确定性生成 | 总行数: 780 | 定义数: 31 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `load_default_pattern_pack` | function | `load_default_pattern_pack() -> dict[str, Any]` |  |
| `_coerce_pack` | function | `_coerce_pack(pattern_pack: Any) -> dict[str, Any]` |  |
| `_SeedChooser` | class | `class _SeedChooser` |  |
| `_SeedChooser.__init__` | method | `_SeedChooser.__init__(self, seed: int \| str) -> None` |  |
| `_SeedChooser.choose` | method | `_SeedChooser.choose(self, label: str, values: Sequence[Any]) -> Any` |  |
| `_SeedChooser.trace` | method | `_SeedChooser.trace(self) -> dict[str, Any]` |  |
| `_fact_order` | function | `_fact_order(fact: Mapping[str, Any]) -> tuple[int, int, str]` |  |
| `_event_id_for_fact` | function | `_event_id_for_fact(fact: Mapping[str, Any]) -> str` |  |
| `_causal_adjacency` | function | `_causal_adjacency(links: Sequence[Mapping[str, Any]]) -> dict[str, list[tuple[str, str]]]` |  |
| `_causal_path` | function | `_causal_path(cause_event_id: str, effect_event_id: str, links: Sequence[Mapping[str, Any]]) -> list[str] \| None` |  |
| `_roles_for_constraint` | function | `_roles_for_constraint(constraint: Mapping[str, Any]) -> set[str]` |  |
| `_same_location` | function | `_same_location(left: Mapping[str, Any], right: Mapping[str, Any]) -> bool` |  |
| `_shares_actor` | function | `_shares_actor(left: Mapping[str, Any], right: Mapping[str, Any]) -> bool` |  |
| `_later_event_matches` | function | `_later_event_matches(anchor: Mapping[str, Any], candidate: Mapping[str, Any], match: str) -> bool` |  |
| `_beliefs_for_causal_pair` | function | `_beliefs_for_causal_pair(cause: Mapping[str, Any], effect: Mapping[str, Any], audience_beliefs: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]` |  |
| `_belief_ids_for_fact` | function | `_belief_ids_for_fact(fact: Mapping[str, Any], audience_beliefs: Sequence[Mapping[str, Any]]) -> list[str]` |  |
| `_constraint_holds` | function | `_constraint_holds(constraint: Mapping[str, Any], bindings: Mapping[str, Mapping[str, Any]], all_facts: Sequence[Mapping[str, Any]], causal_links: Sequence[Mapping[str, Any]], audience_beliefs: Sequence[Mapping[str, Any]]) -> bool` |  |
| `_partial_constraints_hold` | function | `_partial_constraints_hold(pattern: Mapping[str, Any], bindings: Mapping[str, Mapping[str, Any]], all_facts: Sequence[Mapping[str, Any]], causal_links: Sequence[Mapping[str, Any]], audience_beliefs: Sequence[Mapping[str, Any]]) -> bool` |  |
| `_find_binding` | function | `_find_binding(pattern: Mapping[str, Any], facts: Sequence[Mapping[str, Any]], causal_links: Sequence[Mapping[str, Any]], audience_beliefs: Sequence[Mapping[str, Any]], state: MutableMapping[str, Any]) -> dict[str, Mapping[str, Any]] \| None` |  |
| `_find_binding.<locals>.recurse` | nested_function | `_find_binding.<locals>.recurse(index: int, bindings: dict[str, Mapping[str, Any]]) -> dict[str, Mapping[str, Any]] \| None` |  |
| `_search` | function | `_search(patterns: Sequence[Mapping[str, Any]], facts: Sequence[Mapping[str, Any]], causal_links: Sequence[Mapping[str, Any]], audience_beliefs: Sequence[Mapping[str, Any]], node_budget: int) -> tuple[Mapping[str, Any] \| None, dict[str, Mapping[str, Any]], dict[str, Any]]` |  |
| `_fact_text` | function | `_fact_text(fact: Mapping[str, Any]) -> str` |  |
| `_unique_bound_facts` | function | `_unique_bound_facts(bindings: Mapping[str, Mapping[str, Any]]) -> list[Mapping[str, Any]]` |  |
| `_claim_id` | function | `_claim_id(pattern_id: str, kind: str, fact_ids: Sequence[str], ordinal: int) -> str` |  |
| `_claims_for_pattern` | function | `_claims_for_pattern(pattern: Mapping[str, Any], bindings: Mapping[str, Mapping[str, Any]], causal_links: Sequence[Mapping[str, Any]], audience_beliefs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` |  |
| `_chronicle_claims` | function | `_chronicle_claims(facts: Sequence[Mapping[str, Any]], pattern_id: str, audience_beliefs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` |  |
| `_render_slots` | function | `_render_slots(facts: Sequence[Mapping[str, Any]], claims: Sequence[Mapping[str, Any]]) -> dict[str, str]` |  |
| `_choose_template` | function | `_choose_template(pack: Mapping[str, Any], allowed_media: Sequence[str], chooser: _SeedChooser) -> tuple[Mapping[str, Any], str]` |  |
| `_pattern_ref` | function | `_pattern_ref(pattern: Mapping[str, Any], pack: Mapping[str, Any]) -> dict[str, str]` |  |
| `_proposal_for_pattern` | function | `_proposal_for_pattern(pattern: Mapping[str, Any], bindings: Mapping[str, Mapping[str, Any]], graph: Mapping[str, Any]) -> tuple[dict[str, Any] \| None, list[dict[str, Any]]]` |  |
| `generate` | function | `generate(event_log: Any, pattern_pack: Any=None, seed: int \| str=0, node_budget: int=128, *, ruleset: Mapping[str, Any] \| None=None) -> dict[str, Any]` |  |
