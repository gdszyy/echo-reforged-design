# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_acceptance_audit.py 函数索引

> 确定性生成 | 总行数: 4771 | 定义数: 55 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 7 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_CollectedAuditReport` | class | `class _CollectedAuditReport(dict[str, Any])` |  |
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_matching_events` | function | `_matching_events(events: Sequence[Mapping[str, Any]], *, kind: str, actor_id: str \| None=None, tick: int \| None=None) -> list[Mapping[str, Any]]` |  |
| `_exact_one_event` | function | `_exact_one_event(events: Sequence[Mapping[str, Any]], *, kind: str, actor_id: str \| None=None, tick: int \| None=None) -> Mapping[str, Any]` |  |
| `_ordered_unique` | function | `_ordered_unique(values: Sequence[str]) -> list[str]` |  |
| `_named_event_ids` | function | `_named_event_ids(value: Any) -> set[str]` |  |
| `_canonical_social_domain` | function | `_canonical_social_domain(operation: str, commitment: Mapping[str, Any]) -> str \| None` |  |
| `_adult_boundary_exact` | function | `_adult_boundary_exact(state: Mapping[str, Any]) -> bool` |  |
| `_pending_care_need_parent_ids` | function | `_pending_care_need_parent_ids(*, actor_id: str, tick: int, need_sequence: int, before_state: Mapping[str, Any], all_events_by_id: Mapping[str, Mapping[str, Any]]) -> list[str]` |  |
| `_validate_actor_step_chain` | function | `_validate_actor_step_chain(*, actor_id: str, tick: int, before_state: Mapping[str, Any], after_state: Mapping[str, Any], step_events: Sequence[Mapping[str, Any]], time_event: Mapping[str, Any], resolver_event: Mapping[str, Any], all_events_by_id: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_latest` | function | `_latest(events: Sequence[Mapping[str, Any]], *, kind: str, actor_id: str, tick: int \| None=None) -> Mapping[str, Any] \| None` |  |
| `_active_goal` | function | `_active_goal(actor_agency: Mapping[str, Any]) -> Mapping[str, Any] \| None` |  |
| `_domain_resource_index` | function | `_domain_resource_index(state: Mapping[str, Any]) -> dict[str, set[str]]` |  |
| `_account_totals` | function | `_account_totals(accounts: Sequence[Mapping[str, Any]]) -> dict[str, int]` |  |
| `_initial_resource_totals` | function | `_initial_resource_totals(events: Sequence[Mapping[str, Any]]) -> dict[str, int]` |  |
| `_current_resource_totals` | function | `_current_resource_totals(state: Mapping[str, Any]) -> dict[str, int]` |  |
| `_resource_residuals` | function | `_resource_residuals(initial: Mapping[str, int], current: Mapping[str, int]) -> dict[str, int]` |  |
| `_all_dead` | function | `_all_dead(state: Mapping[str, Any]) -> bool` |  |
| `_capture_before_step_audit_state` | function | `_capture_before_step_audit_state(state: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_engine_from_verified_snapshot` | function | `_engine_from_verified_snapshot(*, config: Mapping[str, Any], snapshot: Mapping[str, Any], prior_events: Sequence[Mapping[str, Any]]) -> EcosystemEngine` |  |
| `_selected_uses_resource` | function | `_selected_uses_resource(selected: Mapping[str, Any] \| None, resources: set[str], *, actor_id: str, source_account_id: str, goal: Mapping[str, Any], origins: Mapping[str, Mapping[str, Any]], commitments: Mapping[str, Mapping[str, Any]]) -> bool` |  |
| `_completed_uses_resource` | function | `_completed_uses_resource(selected: Mapping[str, Any] \| None, settled: Mapping[str, Any] \| None, step_events: Sequence[Mapping[str, Any]], resources: set[str], *, actor_id: str, source_account_id: str, goal: Mapping[str, Any], origins: Mapping[str, Mapping[str, Any]], commitments: Mapping[str, Mapping[str, Any]]) -> bool` |  |
| `_qualified_deferred_basic_care_preparation` | function | `_qualified_deferred_basic_care_preparation(*, actor_id: str, tick: int, account_id: str, held_basic_care_u64: int, raw_unused_row_sha256: str, lethal: bool, goal: Mapping[str, Any], generated: Mapping[str, Any], feasibility: Mapping[str, Any], selected: Mapping[str, Any], settled: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `_complete_deferred_basic_care_credit` | function | `_complete_deferred_basic_care_credit(*, preparation: Mapping[str, Any], tick: int, generated: Mapping[str, Any], feasibility: Mapping[str, Any], selected: Mapping[str, Any], settled: Mapping[str, Any], step_events: Sequence[Mapping[str, Any]]) -> dict[str, Any] \| None` |  |
| `_resource_unused_evidence_row` | function | `_resource_unused_evidence_row(*, actor_id: str, tick: int, goal: Mapping[str, Any], resources: set[str], balances_at_selection: Mapping[str, int], lethal: bool, generated: Mapping[str, Any], feasibility: Mapping[str, Any], selected: Mapping[str, Any], settled: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_account_balances_at_selection` | function | `_account_balances_at_selection(*, before_state: Mapping[str, Any], step_events: Sequence[Mapping[str, Any]], account_id: str, selection_sequence: int) -> dict[str, int]` |  |
| `_candidate_matches_active_goal` | function | `_candidate_matches_active_goal(*, signature: str, goal: Mapping[str, Any], origins: Mapping[str, Mapping[str, Any]], commitments: Mapping[str, Mapping[str, Any]]) -> bool` |  |
| `_has_named_blocked_repeat_exemption` | function | `_has_named_blocked_repeat_exemption(*, assessments: Mapping[str, Mapping[str, Any]], selected_signature: str \| None, active_goal_present: bool, candidate_signatures: Sequence[str] \| None=None) -> bool` |  |
| `_has_contract_recognized_new_evidence` | function | `_has_contract_recognized_new_evidence(events: Sequence[Mapping[str, Any]], *, actor_id: str, failure_settlement: Mapping[str, Any], before_sequence: int, retry_generated: Mapping[str, Any] \| None=None, candidate_signature: str \| None=None) -> bool` |  |
| `_failure_streak_metrics` | function | `_failure_streak_metrics(events: Sequence[Mapping[str, Any]], actor_ids: Sequence[str]) -> tuple[int, int]` |  |
| `_actor_audit_record` | function | `_actor_audit_record(*, state: Mapping[str, Any], events: Sequence[Mapping[str, Any]], actor_id: str) -> dict[str, Any]` |  |
| `_conservation_row` | function | `_conservation_row(*, state: Mapping[str, Any], initial_totals: Mapping[str, int], world_step: int) -> dict[str, Any]` |  |
| `_replay_bootstrap_with_step_conservation` | function | `_replay_bootstrap_with_step_conservation(events: Sequence[Mapping[str, Any]], *, initial_totals: Mapping[str, int]) -> tuple[StateReducer, list[dict[str, Any]]]` |  |
| `_validate_bootstrap_p000_step_one` | function | `_validate_bootstrap_p000_step_one(events: Sequence[Mapping[str, Any]], state: Mapping[str, Any]) -> bool` |  |
| `_validate_m7b_bootstrap` | function | `_validate_m7b_bootstrap(events: Sequence[Mapping[str, Any]], *, bootstrap_step: int, mode: str) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_validate_m7b_bootstrap.<locals>.one` | nested_function | `_validate_m7b_bootstrap.<locals>.one(kind: str) -> Mapping[str, Any]` |  |
| `_assert_contract_violation` | function | `_assert_contract_violation(callback: Any, *, message_fragment: str) -> None` |  |
| `_validate_m8_and_read_only_boundaries` | function | `_validate_m8_and_read_only_boundaries(*, fixture: Any, engine: EcosystemEngine, final_events: Sequence[Mapping[str, Any]], final_state: Mapping[str, Any]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_calibration_hydration_binding` | function | `_calibration_hydration_binding(state: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_calibration_hydration_binding.<locals>.thresholds` | nested_function | `_calibration_hydration_binding.<locals>.thresholds(pack: Mapping[str, Any]) -> dict[str, int]` |  |
| `_collect_run` | function | `_collect_run(*, mode: str, max_step: int, verify_same_seed: bool, authorize_holdout: bool) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_collect_run.<locals>.collect_step` | nested_function | `_collect_run.<locals>.collect_step(engine: EcosystemEngine, *, before_state: Mapping[str, Any], step_events: Sequence[Mapping[str, Any]]) -> None` | ⚠️ 巨型函数，见 @section 导航 |
| `_collect_run.<locals>.collect_step.<locals>.has_startable_for` | nested_function | `_collect_run.<locals>.collect_step.<locals>.has_startable_for(goal: Mapping[str, Any]) -> bool` |  |
| `_collect_run.<locals>.collect_step.<locals>.has_local_reachable_resource_for` | nested_function | `_collect_run.<locals>.collect_step.<locals>.has_local_reachable_resource_for(goal: Mapping[str, Any], resources: set[str]) -> bool` |  |
| `_collect_run.<locals>.advance_once` | nested_function | `_collect_run.<locals>.advance_once(engine: EcosystemEngine) -> list[dict[str, Any]]` |  |
| `_is_sha256` | function | `_is_sha256(value: Any) -> bool` |  |
| `_validate_owner_calibration_binding` | function | `_validate_owner_calibration_binding(report: Mapping[str, Any]) -> None` |  |
| `_validate_owner_resource_usage_evidence` | function | `_validate_owner_resource_usage_evidence(report: Mapping[str, Any], expected_actor_ids: Sequence[str]) -> None` | ⚠️ 巨型函数，见 @section 导航 |
| `_validate_owner_source_report` | function | `_validate_owner_source_report(report: Mapping[str, Any]) -> None` |  |
| `_validate_owner_actor_step_structure` | function | `_validate_owner_actor_step_structure(report: Mapping[str, Any], expected_actor_ids: Sequence[str]) -> None` |  |
| `_apply_owner_preregistration` | function | `_apply_owner_preregistration(report: Mapping[str, Any]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_apply_owner_preregistration.<locals>.add` | nested_function | `_apply_owner_preregistration.<locals>.add(check_id: str, *, passed: bool, observed: Any, requirement: str) -> None` |  |
| `collect_resident_parent_acceptance_audit` | function | `collect_resident_parent_acceptance_audit(*, mode: str=CALIBRATION_MODE, max_step: int=100, verify_same_seed: bool=True, authorize_holdout: bool=False, apply_owner_thresholds: bool=False) -> dict[str, Any]` |  |
| `_summary` | function | `_summary(report: Mapping[str, Any]) -> dict[str, Any]` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |

## 文件级节点（@section）

| 节点标记 | 说明 |
|---|---|
| `@section:acceptance-exact-chain-helpers` | Actor-step uniqueness, lineage, and age boundaries |
| `@section:acceptance-bootstrap-and-boundaries` | Absolute conservation, M7B, M8, privacy, and zero-write |
| `@section:acceptance-run-collector` | Independent absolute-Step trajectory and replay evidence |
| `@section:acceptance-owner-gate` | Frozen quantitative and exact-contract verdict |
