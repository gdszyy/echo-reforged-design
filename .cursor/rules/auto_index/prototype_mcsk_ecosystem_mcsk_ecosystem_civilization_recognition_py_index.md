# prototype/mcsk_ecosystem/mcsk_ecosystem/civilization_recognition.py 函数索引

> 确定性生成 | 总行数: 1368 | 定义数: 29 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_event_source` | function | `_event_source(events: Any, *, cycle_ticks: int \| None=None) -> tuple[list[dict[str, Any]], str, Any]` |  |
| `_state_source` | function | `_state_source(state: Any) -> tuple[dict[str, Any] \| None, str \| None, Any]` |  |
| `_validate_events` | function | `_validate_events(events: Sequence[Mapping[str, Any]]) -> None` |  |
| `_finish_guard` | function | `_finish_guard(before_hash: str \| None, getter: Any, label: str) -> str \| None` |  |
| `_graph` | function | `_graph(events: Sequence[Mapping[str, Any]]) -> tuple[dict[str, Mapping[str, Any]], dict[str, list[Mapping[str, Any]]], dict[str, int]]` |  |
| `_ordered_evidence` | function | `_ordered_evidence(event_ids: Sequence[str] \| set[str], sequence_by_id: Mapping[str, int]) -> list[str]` |  |
| `_world_ancestry` | function | `_world_ancestry(event: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]) -> set[str]` |  |
| `_direct_child` | function | `_direct_child(children: Mapping[str, Sequence[Mapping[str, Any]]], event_id: str, kind: str) -> Mapping[str, Any] \| None` |  |
| `_prepared_parent` | function | `_prepared_parent(candidate_event: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]) -> Mapping[str, Any] \| None` |  |
| `_normalise_target` | function | `_normalise_target(target: Mapping[str, Any] \| None) -> str \| None` |  |
| `_decision_chains` | function | `_decision_chains(events: Sequence[Mapping[str, Any]], by_id: Mapping[str, Mapping[str, Any]], children: Mapping[str, Sequence[Mapping[str, Any]]]) -> list[dict[str, Any]]` |  |
| `_conclusion` | function | `_conclusion(*, category: str, label: str, scope_ref: str, status: str, evidence_event_ids: Sequence[str], threshold: Mapping[str, Any], observed: Mapping[str, Any], inconclusive_reason: str \| None, findings: Mapping[str, Any], ordinal: int) -> dict[str, Any]` |  |
| `_portal_aliases` | function | `_portal_aliases(events: Sequence[Mapping[str, Any]]) -> dict[str, str]` |  |
| `_property_conclusions` | function | `_property_conclusions(events: Sequence[Mapping[str, Any]], chains: Sequence[Mapping[str, Any]], by_id: Mapping[str, Mapping[str, Any]], sequence_by_id: Mapping[str, int], label: str) -> list[dict[str, Any]]` |  |
| `_memory_source_evidence` | function | `_memory_source_evidence(memory: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]) -> tuple[list[str], Mapping[str, Any] \| None, Mapping[str, Any] \| None]` |  |
| `_transmission_conclusions` | function | `_transmission_conclusions(events: Sequence[Mapping[str, Any]], chains: Sequence[Mapping[str, Any]], by_id: Mapping[str, Mapping[str, Any]], sequence_by_id: Mapping[str, int], label: str) -> list[dict[str, Any]]` |  |
| `_transmission_conclusions.<locals>.selected_memory_contribution` | nested_function | `_transmission_conclusions.<locals>.selected_memory_contribution(chain: Mapping[str, Any]) -> bool` |  |
| `_dissent_conclusions` | function | `_dissent_conclusions(events: Sequence[Mapping[str, Any]], by_id: Mapping[str, Mapping[str, Any]], sequence_by_id: Mapping[str, int], label: str) -> list[dict[str, Any]]` |  |
| `_effect_target_refs` | function | `_effect_target_refs(event: Mapping[str, Any], portal_aliases: Mapping[str, str]) -> set[str]` |  |
| `_object_constraint_refs_at` | function | `_object_constraint_refs_at(events: Sequence[Mapping[str, Any]], target_ref: str, *, before_sequence: int) -> list[str]` |  |
| `_exclusion_conclusions` | function | `_exclusion_conclusions(events: Sequence[Mapping[str, Any]], chains: Sequence[Mapping[str, Any]], sequence_by_id: Mapping[str, int], label: str) -> list[dict[str, Any]]` |  |
| `_exclusion_conclusions.<locals>.active_response` | nested_function | `_exclusion_conclusions.<locals>.active_response(target_refs: Sequence[str], settlement: Mapping[str, Any], requester_actor_id: str) -> tuple[Mapping[str, Any], str] \| None` |  |
| `_account_actor_map` | function | `_account_actor_map(events: Sequence[Mapping[str, Any]]) -> dict[str, str]` |  |
| `_cooperation_interactions` | function | `_cooperation_interactions(events: Sequence[Mapping[str, Any]]) -> dict[tuple[str, str], list[dict[str, Any]]]` |  |
| `_stable_boundary_conclusions` | function | `_stable_boundary_conclusions(events: Sequence[Mapping[str, Any]], sequence_by_id: Mapping[str, int], label: str) -> list[dict[str, Any]]` |  |
| `_disabled_conclusions` | function | `_disabled_conclusions(labels: Mapping[str, str]) -> dict[str, list[dict[str, Any]]]` |  |
| `_category_summary` | function | `_category_summary(conclusions: Sequence[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `recognize_civilization_patterns` | function | `recognize_civilization_patterns(events: Any, state: Any=None, *, enabled: bool=True, label_overrides: Mapping[str, str] \| None=None, cycle_ticks: int \| None=None) -> dict[str, Any]` |  |
