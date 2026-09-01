# experiments/mcsk_v0/mcsk_v0/audit.py 函数索引

> 确定性生成 | 总行数: 2399 | 定义数: 60 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_difference` | function | `_difference(stage: str, path: str, left: Any, right: Any, *, code: str \| None=None) -> dict[str, Any]` |  |
| `_failure` | function | `_failure(comparison: str, difference: Mapping[str, Any], *, arms: Iterable[str]=(), slot: Any=None, tape: Any=None, message: str \| None=None) -> dict[str, Any]` |  |
| `_semantic_private_state` | function | `_semantic_private_state(state: Any) -> dict[str, Any]` |  |
| `private_semantic_hash_from_log` | function | `private_semantic_hash_from_log(state: Any) -> str` |  |
| `_formation_tick` | function | `_formation_tick(value: Any, *, field: str) -> int` |  |
| `derive_formation_checkpoint` | function | `derive_formation_checkpoint(log: Mapping[str, Any]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `validate_r_private_state_contract` | function | `validate_r_private_state_contract(log: Mapping[str, Any], *, source_checkpoint: Mapping[str, Any] \| None=None) -> dict[str, Any]` |  |
| `_first_deep_difference` | function | `_first_deep_difference(left: Any, right: Any, path: str='$') -> dict[str, Any] \| None` |  |
| `_structural_failure` | function | `_structural_failure(log: Any, stage: str, code: str, message: str, evidence: Any=None) -> dict[str, Any]` |  |
| `_validate_event_shape` | function | `_validate_event_shape(events: Any) -> list[Mapping[str, Any]]` |  |
| `_event_ancestors` | function | `_event_ancestors(event: Mapping[str, Any], event_by_id: Mapping[str, Mapping[str, Any]]) -> list[Mapping[str, Any]]` |  |
| `_audit_allows_sensory_bridge` | function | `_audit_allows_sensory_bridge(event: Mapping[str, Any], parent: Mapping[str, Any]) -> bool` |  |
| `_validate_closed_trace_outcome_shape` | function | `_validate_closed_trace_outcome_shape(event: Mapping[str, Any], event_by_id: Mapping[str, Mapping[str, Any]]) -> None` |  |
| `_validate_closed_actorless_physical_fact_shape` | function | `_validate_closed_actorless_physical_fact_shape(event: Mapping[str, Any], event_by_id: Mapping[str, Mapping[str, Any]]) -> None` |  |
| `_validate_observation_parent_access` | function | `_validate_observation_parent_access(event: Mapping[str, Any], event_by_id: Mapping[str, Mapping[str, Any]]) -> None` |  |
| `_validate_event_provenance_access_and_time` | function | `_validate_event_provenance_access_and_time(events: list[Mapping[str, Any]]) -> None` |  |
| `_replay_hard_account` | function | `_replay_hard_account(events: list[Mapping[str, Any]], final: Mapping[str, Any]) -> None` |  |
| `_validate_hard_account` | function | `_validate_hard_account(log: Mapping[str, Any], events: list[Mapping[str, Any]]) -> None` |  |
| `_validate_lineage_and_access` | function | `_validate_lineage_and_access(log: Mapping[str, Any], events: list[Mapping[str, Any]]) -> None` |  |
| `_verify_trajectory_hash` | function | `_verify_trajectory_hash(log: Mapping[str, Any]) -> None` |  |
| `audit_single_log` | function | `audit_single_log(log: Mapping[str, Any]) -> dict[str, Any]` |  |
| `stage_outcome` | function | `stage_outcome(log: Mapping[str, Any], *, category: str='b_related') -> dict[str, Any]` |  |
| `_aggregate_verdicts` | function | `_aggregate_verdicts(verdicts: Iterable[str]) -> str` |  |
| `_formation_time` | function | `_formation_time(log: Mapping[str, Any], key: str, *, actor: str) -> Any` |  |
| `_hidden_b_contamination` | function | `_hidden_b_contamination(log: Mapping[str, Any]) -> bool` |  |
| `summarize_formation_logs` | function | `summarize_formation_logs(logs: Iterable[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_prepare_pair` | function | `_prepare_pair(comparison: str, left: Mapping[str, Any], right: Mapping[str, Any]) -> tuple[dict[str, Any], bool]` |  |
| `_paired_field_difference` | function | `_paired_field_difference(left: Mapping[str, Any], right: Mapping[str, Any], fields: Iterable[str]) -> dict[str, Any] \| None` |  |
| `_top_level_allowlist_difference` | function | `_top_level_allowlist_difference(left: Mapping[str, Any], right: Mapping[str, Any], *, allowed_fields: Iterable[str]=(), normalizers: Mapping[str, Any] \| None=None) -> dict[str, Any] \| None` |  |
| `_top_level_allowlist_difference.<locals>.projection` | nested_function | `_top_level_allowlist_difference.<locals>.projection(log: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_events` | function | `_events(log: Mapping[str, Any]) -> list[Mapping[str, Any]]` |  |
| `_event_index` | function | `_event_index(events: list[Mapping[str, Any]], event_id: Any) -> int \| None` |  |
| `_first_kind_index` | function | `_first_kind_index(events: list[Mapping[str, Any]], kinds: set[str]) -> int` |  |
| `_event_prefix_difference` | function | `_event_prefix_difference(left_events: list[Mapping[str, Any]], right_events: list[Mapping[str, Any]], *, left_stop: int, right_stop: int, normalizer: Any \| None=None) -> dict[str, Any] \| None` |  |
| `_physical_prefix` | function | `_physical_prefix(events: list[Mapping[str, Any]], stop: int) -> list[dict[str, Any]]` |  |
| `_physical_prefix_difference` | function | `_physical_prefix_difference(left: Mapping[str, Any], right: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `_normalized_m_event` | function | `_normalized_m_event(event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_normalized_m_event_stream` | function | `_normalized_m_event_stream(events: list[Mapping[str, Any]], stop: int) -> list[dict[str, Any]]` |  |
| `_normalized_m_anchors` | function | `_normalized_m_anchors(value: Any) -> Any` |  |
| `_normalized_m_private_state` | function | `_normalized_m_private_state(value: Any, events: list[Mapping[str, Any]] \| None=None) -> dict[str, Any]` |  |
| `_normalized_m_private_state.<locals>.normalize_transition` | nested_function | `_normalized_m_private_state.<locals>.normalize_transition(item: Any) -> Any` |  |
| `_q_uniqueness_difference` | function | `_q_uniqueness_difference(on: Mapping[str, Any], off: Mapping[str, Any], *, cue_kind: str, chain: Mapping[str, Mapping[str, Any]]) -> dict[str, Any] \| None` |  |
| `_m_uniqueness_difference` | function | `_m_uniqueness_difference(visible: Mapping[str, Any], hidden: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `_p_uniqueness_difference` | function | `_p_uniqueness_difference(on: Mapping[str, Any], off: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `_first_candidate` | function | `_first_candidate(log: Mapping[str, Any]) -> Mapping[str, Any] \| None` |  |
| `_b_candidates` | function | `_b_candidates(log: Mapping[str, Any]) -> list[Mapping[str, Any]]` |  |
| `_candidate_projection` | function | `_candidate_projection(candidate: Mapping[str, Any]) -> dict[str, Any]` |  |
| `compare_cf14g` | function | `compare_cf14g(high: Mapping[str, Any], low: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_cue_kind` | function | `_cue_kind(comparison: str, log: Mapping[str, Any]) -> str` |  |
| `_cue_chain` | function | `_cue_chain(log: Mapping[str, Any], cue_kind: str) -> dict[str, Mapping[str, Any]] \| None` |  |
| `_occlusion_present` | function | `_occlusion_present(log: Mapping[str, Any], cue_kind: str) -> bool` |  |
| `compare_cf14q` | function | `compare_cf14q(on: Mapping[str, Any], off: Mapping[str, Any], *, cue_kind: str \| None=None) -> dict[str, Any]` |  |
| `_formation_projection` | function | `_formation_projection(log: Mapping[str, Any]) -> dict[str, Any]` |  |
| `compare_cf14m` | function | `compare_cf14m(visible: Mapping[str, Any], hidden: Mapping[str, Any], *, cue_kind: str \| None=None) -> dict[str, Any]` |  |
| `compare_cf14p` | function | `compare_cf14p(on: Mapping[str, Any], off: Mapping[str, Any]) -> dict[str, Any]` |  |
| `compare_ab_label_edge` | function | `compare_ab_label_edge(left: Mapping[str, Any], right: Mapping[str, Any], *, edge: str) -> dict[str, Any]` |  |
| `compare_ab_label` | function | `compare_ab_label(off: Mapping[str, Any], on: Mapping[str, Any], renamed: Mapping[str, Any], presented: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_missing_comparison` | function | `_missing_comparison(comparison: str, slot: Any, tape: Any, arms: Iterable[str]) -> dict[str, Any]` |  |
| `summarize_confirmation_logs` | function | `summarize_confirmation_logs(logs: Iterable[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `summarize_experiment` | function | `summarize_experiment(f_logs: Iterable[Mapping[str, Any]], r_logs: Iterable[Mapping[str, Any]]) -> dict[str, Any]` |  |
