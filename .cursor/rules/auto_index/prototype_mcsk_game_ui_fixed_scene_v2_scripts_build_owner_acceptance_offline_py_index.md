# prototype/mcsk_game_ui/fixed_scene_v2/scripts/build_owner_acceptance_offline.py 函数索引

> 确定性生成 | 总行数: 1136 | 定义数: 32 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_file_sha256` | function | `_file_sha256(path: Path) -> str` |  |
| `_event_ids` | function | `_event_ids(*values: Any) -> list[str]` |  |
| `_event_ids.<locals>.add` | nested_function | `_event_ids.<locals>.add(value: Any) -> None` |  |
| `_make_alert` | function | `_make_alert(*, kind: str, owner_actor_id: str \| None, severity: str, first_step: int, last_step: int, count: int, summary_code: str, evidence_event_ids: Sequence[str], details: Mapping[str, Any] \| None) -> dict[str, Any]` |  |
| `_latest_at_step` | function | `_latest_at_step(events: Sequence[Mapping[str, Any]], *, kind: str, actor_id: str, step: int) -> Mapping[str, Any] \| None` |  |
| `_active_domain` | function | `_active_domain(rows: Sequence[Mapping[str, Any]]) -> str` |  |
| `_tail_with_key` | function | `_tail_with_key(rows: Sequence[Mapping[str, Any]], key) -> list[Mapping[str, Any]]` |  |
| `classify_repeated_action` | function | `classify_repeated_action(*, actor_id: str, alive: bool, settlements: Sequence[Mapping[str, Any]]) -> dict[str, Any] \| None` |  |
| `_ordinary_boundary_facts` | function | `_ordinary_boundary_facts(*, events: Sequence[Mapping[str, Any]], actor_id: str, after_sequence: int, through_sequence: int) -> list[dict[str, Any]]` |  |
| `classify_consecutive_settle_failure` | function | `classify_consecutive_settle_failure(*, actor_id: str, settlements: Sequence[Mapping[str, Any]], events: Sequence[Mapping[str, Any]]) -> dict[str, Any] \| None` |  |
| `classify_consecutive_settle_failure.<locals>.failure_key` | nested_function | `classify_consecutive_settle_failure.<locals>.failure_key(event: Mapping[str, Any]) -> tuple[Any, Any, Any]` |  |
| `_material_resources_by_domain` | function | `_material_resources_by_domain(selected_pack: Mapping[str, Any]) -> dict[str, list[str]]` |  |
| `_actor_has_source_bound_consume_knowledge` | function | `_actor_has_source_bound_consume_knowledge(*, knowledge_items: Sequence[Mapping[str, Any]], actor_account_id: str, resource: str) -> tuple[bool, list[str]]` |  |
| `_current_has_source_bound_consume_candidate` | function | `_current_has_source_bound_consume_candidate(*, generated_event: Mapping[str, Any] \| None, actor_account_id: str, resource: str) -> tuple[bool, list[str]]` |  |
| `classify_held_resource_symptoms` | function | `classify_held_resource_symptoms(*, actor_id: str, alive: bool, actor_account_id: str, active_goals: Sequence[Mapping[str, Any]], balances: Mapping[str, int], resources_by_domain: Mapping[str, Sequence[str]], knowledge_items: Sequence[Mapping[str, Any]], generated_event: Mapping[str, Any] \| None, settlement_event: Mapping[str, Any] \| None, selected_pack_content_sha256: str, supporting_event_ids: Sequence[str], step: int) -> list[dict[str, Any]]` |  |
| `classify_urgent_goal_paused` | function | `classify_urgent_goal_paused(*, actor_id: str, alive: bool, needs: Sequence[Mapping[str, Any]], goals: Sequence[Mapping[str, Any]], emergency_horizon_ticks: int, step: int, supporting_event_ids: Sequence[str]) -> list[dict[str, Any]]` |  |
| `_account_totals` | function | `_account_totals(accounts: Sequence[Mapping[str, Any]], resources: Sequence[str]) -> dict[str, int]` |  |
| `classify_ledger_imbalance` | function | `classify_ledger_imbalance(*, initial_totals: Mapping[str, int], current_totals: Mapping[str, int], step: int, evidence_event_ids: Sequence[str]) -> tuple[dict[str, Any] \| None, dict[str, Any]]` |  |
| `_event_metadata` | function | `_event_metadata(event: Mapping[str, Any]) -> dict[str, Any]` |  |
| `classify_death_chain` | function | `classify_death_chain(*, death_event: Mapping[str, Any], events_by_id: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]` |  |
| `classify_death_chains_at_step` | function | `classify_death_chains_at_step(*, events: Sequence[Mapping[str, Any]], step: int) -> list[dict[str, Any]]` |  |
| `_diagnostics_for_frame` | function | `_diagnostics_for_frame(*, engine: EcosystemEngine, resources: Sequence[str], initial_totals: Mapping[str, int], world_initialized_event_id: str) -> tuple[list[dict[str, Any]], dict[str, Any]]` |  |
| `_resident_row` | function | `_resident_row(*, engine: EcosystemEngine, actor_id: str, step: int, resources: Sequence[str]) -> list[Any]` |  |
| `_frame` | function | `_frame(*, engine: EcosystemEngine, account_ids: Sequence[str], resources: Sequence[str], initial_totals: Mapping[str, int], world_initialized_event_id: str) -> list[Any]` |  |
| `_replay_at_step` | function | `_replay_at_step(*, config: Mapping[str, Any], events: Iterable[Mapping[str, Any]], step: int) -> EcosystemEngine` |  |
| `_resource_and_account_axes` | function | `_resource_and_account_axes(world_event: Mapping[str, Any]) -> tuple[list[str], list[str], dict[str, int]]` |  |
| `build_trace` | function | `build_trace(*, max_step: int, template_sha256: str) -> dict[str, Any]` |  |
| `build_trace.<locals>.capture` | nested_function | `build_trace.<locals>.capture(selected: EcosystemEngine) -> list[Any]` |  |
| `_replace_data` | function | `_replace_data(html: str, data: Mapping[str, Any]) -> str` |  |
| `_inject_diagnostics` | function | `_inject_diagnostics(html: str) -> str` |  |
| `_resolve_build_paths` | function | `_resolve_build_paths(*, template: Path, output: Path, replace_preview: bool) -> tuple[Path, Path]` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
