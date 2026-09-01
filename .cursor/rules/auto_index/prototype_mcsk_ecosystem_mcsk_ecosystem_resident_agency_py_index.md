# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_agency.py 函数索引

> 确定性生成 | 总行数: 2266 | 定义数: 38 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_integer` | function | `_integer(value: Any, label: str) -> int` |  |
| `_non_empty_string` | function | `_non_empty_string(value: Any, label: str) -> str` |  |
| `validate_need_policy` | function | `validate_need_policy(policy: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_condition_relation` | function | `_condition_relation(*, value: int, acceptable_min: int, acceptable_max: int) -> str` |  |
| `_pressure_is_active` | function | `_pressure_is_active(*, value: int, domain: Mapping[str, Any]) -> bool` |  |
| `_distance_and_harm_rate` | function | `_distance_and_harm_rate(*, value: int, rate: int, domain: Mapping[str, Any]) -> tuple[int, int]` |  |
| `_estimated_time_to_harm` | function | `_estimated_time_to_harm(*, value: int, rate: int, domain: Mapping[str, Any]) -> int \| None` |  |
| `_trend_toward_harm` | function | `_trend_toward_harm(*, value: int, rate: int, domain: Mapping[str, Any]) -> str` |  |
| `derive_need_signals` | function | `derive_need_signals(*, actor_id: str, channels: Mapping[str, Any], previous_channels: Mapping[str, Any] \| None, policy: Mapping[str, Any], source_event_ids: Sequence[str], blockers_by_domain: Mapping[str, Sequence[str]]) -> list[dict[str, Any]]` |  |
| `validate_goal_policy` | function | `validate_goal_policy(policy: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_need_signal_for_goal` | function | `_validate_need_signal_for_goal(value: Mapping[str, Any], *, actor_id: str) -> None` |  |
| `_goal_id` | function | `_goal_id(actor_id: str, need_signal: Mapping[str, Any]) -> str` |  |
| `_goal_record` | function | `_goal_record(*, actor_id: str, need_signal: Mapping[str, Any], target: Mapping[str, Any], need_event_id: str, status: str, transition_reason: str, prior: Mapping[str, Any] \| None) -> dict[str, Any]` |  |
| `_need_horizon` | function | `_need_horizon(value: Mapping[str, Any]) -> int \| None` |  |
| `transition_goals` | function | `transition_goals(*, actor_id: str, need_signals: Sequence[Mapping[str, Any]], prior_goals: Sequence[Mapping[str, Any]], policy: Mapping[str, Any], need_event_id: str) -> list[dict[str, Any]]` | ⚠️ 巨型函数，见 @section 导航 |
| `_validate_active_goal` | function | `_validate_active_goal(value: Mapping[str, Any], *, actor_id: str) -> None` |  |
| `_candidate_from_spec` | function | `_candidate_from_spec(*, actor_id: str, spec: Mapping[str, Any], observation: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_remain_candidate` | function | `_remain_candidate(actor_id: str) -> dict[str, Any]` |  |
| `generate_agency_candidates` | function | `generate_agency_candidates(*, actor_id: str, active_goal: Mapping[str, Any] \| None, knowledge_items: Sequence[Mapping[str, Any]], observation: Mapping[str, Any], decision_source_event_id: str \| None=None) -> dict[str, Any]` |  |
| `_validate_known_context` | function | `_validate_known_context(value: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_known_balance_status` | function | `_known_balance_status(*, context: Mapping[str, Any], account_id: str, resource: str, amount: int, blockers: list[str], uncertainties: list[str]) -> None` |  |
| `assess_candidate_feasibility` | function | `assess_candidate_feasibility(*, actor_id: str, candidates: Sequence[Mapping[str, Any]], specs: Mapping[str, Mapping[str, Any]], origins: Mapping[str, Mapping[str, Any]], known_context: Mapping[str, Any]) -> dict[str, dict[str, Any]]` |  |
| `validate_comparison_policy` | function | `validate_comparison_policy(policy: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_comparison_evidence` | function | `_validate_comparison_evidence(value: Mapping[str, Any], *, signature: str) -> dict[str, Any]` |  |
| `_harm_window_fit` | function | `_harm_window_fit(evidence: Mapping[str, Any], horizon: int \| None) -> bool` |  |
| `_pairwise_relation` | function | `_pairwise_relation(*, left: Mapping[str, Any], right: Mapping[str, Any], harm_horizon: int \| None, goal_horizon: int \| None, emergency_horizon: int) -> tuple[str, str]` |  |
| `compare_agency_candidates` | function | `compare_agency_candidates(*, actor_id: str, active_goal: Mapping[str, Any] \| None, candidates: Sequence[Mapping[str, Any]], assessments: Mapping[str, Mapping[str, Any]], comparison_evidence: Mapping[str, Mapping[str, Any]], origins: Mapping[str, Mapping[str, Any]], policy: Mapping[str, Any], seed: int, world_step: int) -> dict[str, Any]` |  |
| `_validate_preregistration` | function | `_validate_preregistration(value: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_comparison_template_key` | function | `_comparison_template_key(spec: Mapping[str, Any]) -> str` |  |
| `_validate_agency_values` | function | `_validate_agency_values(value: Mapping[str, Any], *, actor_ids: Sequence[str] \| None) -> dict[str, Any]` |  |
| `validate_resident_agency_values` | function | `validate_resident_agency_values(value: Mapping[str, Any], *, actor_ids: Sequence[str] \| None=None) -> dict[str, Any]` |  |
| `build_resident_agency_parameter_pack` | function | `build_resident_agency_parameter_pack(*, pack_id: str, pack_version: str, owner: str, status: str, source: str, preregistration: Mapping[str, Any], values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_parameter_pack` | function | `_validate_parameter_pack(pack: Mapping[str, Any], *, actor_ids: Sequence[str] \| None=None) -> dict[str, Any]` |  |
| `pack_ref` | function | `pack_ref(pack: Mapping[str, Any]) -> dict[str, str]` |  |
| `build_resident_agency_contract` | function | `build_resident_agency_contract(*, parameter_packs: Sequence[Mapping[str, Any]], execution: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_resident_agency_contract` | function | `validate_resident_agency_contract(contract: Mapping[str, Any], *, actor_ids: Sequence[str] \| None=None, config_seed: int \| None=None) -> dict[str, Any]` |  |
| `resolve_resident_agency_pack` | function | `resolve_resident_agency_pack(contract: Mapping[str, Any]) -> dict[str, Any]` |  |

## 文件级节点（@section）

| 节点标记 | 说明 |
|---|---|
| `@section:need_signal_contract` | exact NeedSignal policy and pure body-pressure derivation |
| `@section:goal_lifecycle_contract` | persistent goal creation, pause, replace, resume, and completion |
| `@section:actor_local_candidate_generation` | source-backed physical affordances without target leakage |
| `@section:subject_known_feasibility` | hard blockers known by the actor before authoritative attempt |
| `@section:contextual_partial_order` | pairwise dominance and bounded source-backed tie resolution |
| `@section:parameter_registry_and_contract` | D7 preregistered packs, execution binding, and fail-closed resolution |
