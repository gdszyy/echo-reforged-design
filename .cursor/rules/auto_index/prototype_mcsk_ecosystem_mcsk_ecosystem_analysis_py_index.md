# prototype/mcsk_ecosystem/mcsk_ecosystem/analysis.py 函数索引

> 确定性生成 | 总行数: 917 | 定义数: 21 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_event_source` | function | `_event_source(events: Any) -> tuple[list[dict[str, Any]], str, Any]` |  |
| `_finish_event_guard` | function | `_finish_event_guard(before_hash: str, getter: Any) -> str` |  |
| `_validate_analysis_events` | function | `_validate_analysis_events(events: Sequence[Mapping[str, Any]]) -> None` |  |
| `_amounts` | function | `_amounts() -> dict[str, int]` |  |
| `_add_amount` | function | `_add_amount(target: dict[str, int], resource: str, amount: int) -> None` |  |
| `_sorted_amounts` | function | `_sorted_amounts(value: Mapping[str, int]) -> dict[str, int]` |  |
| `_flow_class` | function | `_flow_class(payload: Mapping[str, Any]) -> str` |  |
| `_account_kind` | function | `_account_kind(account: Mapping[str, Any]) -> str` |  |
| `_current_resource_projection` | function | `_current_resource_projection(accounts: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_domain_from_event` | function | `_domain_from_event(event: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]) -> str` |  |
| `_relevant_ancestors` | function | `_relevant_ancestors(event: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]) -> list[Mapping[str, Any]]` |  |
| `_complete_response_chains` | function | `_complete_response_chains(events: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` |  |
| `_metric_core` | function | `_metric_core(events: Sequence[Mapping[str, Any]], actors: Mapping[str, Mapping[str, Any]], accounts: Mapping[str, Mapping[str, Any]], location_ids: Sequence[str], initial_actor_count: int, initial_resource_projection: Mapping[str, Any]) -> dict[str, Any]` |  |
| `independent_recompute` | function | `independent_recompute(events: Iterable[Mapping[str, Any]] \| Mapping[str, Any] \| Any) -> dict[str, Any]` |  |
| `_state_value` | function | `_state_value(state: Any) -> tuple[dict[str, Any], str, Any]` |  |
| `_comparison_projection` | function | `_comparison_projection(metrics: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_projection_from_state` | function | `_projection_from_state(state: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_diff` | function | `_diff(expected: Any, actual: Any, path: str='$') -> list[dict[str, Any]]` |  |
| `compute_metrics` | function | `compute_metrics(events: Any, state: Any) -> dict[str, Any]` |  |
| `_pattern` | function | `_pattern(pattern_id: str, label: str, chains: Sequence[Mapping[str, Any]], evidence_event_ids: Sequence[str], actor_ids: Sequence[str], discriminator: Mapping[str, Any]) -> dict[str, Any]` |  |
| `detect_macro_patterns` | function | `detect_macro_patterns(events: Any, *, enabled: bool=True, label_overrides: Mapping[str, str] \| None=None) -> dict[str, Any]` |  |
