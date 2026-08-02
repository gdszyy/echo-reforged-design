# prototype/mcsk_ecosystem/mcsk_ecosystem/civilization_experiments.py 函数索引

> 确定性生成 | 总行数: 3287 | 定义数: 50 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 3 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_check` | function | `_check(check_id: str, passed: bool \| None, detail: str, evidence: Iterable[str]=()) -> Check` |  |
| `_experiment` | function | `_experiment(*args: Any, **kwargs: Any) -> Experiment` |  |
| `_event` | function | `_event(engine: EcosystemEngine, event_id: str \| None) -> dict[str, Any] \| None` |  |
| `_events` | function | `_events(engine: EcosystemEngine, kind: str) -> list[dict[str, Any]]` |  |
| `_physical_hash` | function | `_physical_hash(engine: EcosystemEngine) -> str` |  |
| `_journal_prefix_hash` | function | `_journal_prefix_hash(engine: EcosystemEngine, through_event_id: str) -> str` |  |
| `_decision_evidence` | function | `_decision_evidence(result: Mapping[str, Any]) -> list[str]` |  |
| `_learning_evidence` | function | `_learning_evidence(result: Mapping[str, Any]) -> list[str]` |  |
| `_house_observer_config` | function | `_house_observer_config() -> dict[str, Any]` |  |
| `_mine_config` | function | `_mine_config(*actor_ids: str) -> dict[str, Any]` |  |
| `_run_e10` | function | `_run_e10(*, body_response: bool) -> tuple[EcosystemEngine, dict[str, Any]]` |  |
| `experiment_e10` | function | `experiment_e10() -> Experiment` |  |
| `experiment_e10.<locals>.signal_reaches_private_interpretation` | nested_function | `experiment_e10.<locals>.signal_reaches_private_interpretation(decision: Mapping[str, Any], signal_event_id: str, social_reading: str) -> bool` |  |
| `_run_e11` | function | `_run_e11(*, prior_custodian_absent: bool) -> tuple[EcosystemEngine, dict[str, Any]]` |  |
| `experiment_e11` | function | `experiment_e11() -> Experiment` |  |
| `_residence_config` | function | `_residence_config() -> dict[str, Any]` |  |
| `_unique_profile_extreme` | function | `_unique_profile_extreme(actor_ids: Iterable[str], *, score: Callable[[str], tuple[int, ...]], role: str, maximum: bool) -> str` |  |
| `_residence_visitors` | function | `_residence_visitors(config: Mapping[str, Any]) -> dict[str, str]` |  |
| `_run_e12` | function | `_run_e12(*, response_kind: str, visitor_role: str, lock_portal: bool) -> tuple[EcosystemEngine, dict[str, Any]]` |  |
| `_run_e12_capacity` | function | `_run_e12_capacity() -> tuple[EcosystemEngine, dict[str, Any]]` |  |
| `experiment_e12` | function | `experiment_e12() -> Experiment` |  |
| `_e13_full_profile_tuple` | function | `_e13_full_profile_tuple(profile: Mapping[str, Any]) -> tuple[int, ...]` |  |
| `_e13_config_and_roles` | function | `_e13_config_and_roles() -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `_initial_comparison_receipt` | function | `_initial_comparison_receipt(engine: EcosystemEngine, roles: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_e13_external_schedule` | function | `_e13_external_schedule() -> list[dict[str, Any]]` |  |
| `_run_e13_wrong_copy` | function | `_run_e13_wrong_copy(*, corrective_response: bool) -> tuple[EcosystemEngine, dict[str, Any]]` |  |
| `_run_e13_literal_copy` | function | `_run_e13_literal_copy() -> tuple[EcosystemEngine, dict[str, Any]]` |  |
| `_run_e13_no_transmission` | function | `_run_e13_no_transmission() -> tuple[EcosystemEngine, dict[str, Any]]` |  |
| `_is_direct_parent` | function | `_is_direct_parent(engine: EcosystemEngine, child_id: str, parent_id: str) -> bool` |  |
| `_is_ancestor` | function | `_is_ancestor(engine: EcosystemEngine, descendant_id: str, ancestor_id: str) -> bool` |  |
| `_json_pointer_differences` | function | `_json_pointer_differences(left: Any, right: Any, *, pointer: str='') -> list[dict[str, Any]]` |  |
| `_e13_json_field_differences` | function | `_e13_json_field_differences(left: Any=_E13_MISSING, right: Any=_E13_MISSING, *, pointer: str='') -> list[dict[str, Any]]` |  |
| `_e13_replace_event_references` | function | `_e13_replace_event_references(value: Any, event_reference_map: Mapping[str, str]) -> Any` |  |
| `_e13_normalize_event` | function | `_e13_normalize_event(event: Mapping[str, Any], event_reference_map: Mapping[str, str]) -> dict[str, Any]` |  |
| `_e13_normalized_branch` | function | `_e13_normalized_branch(engine: EcosystemEngine, outcome: Mapping[str, Any], *, contact_enabled: bool) -> dict[str, Any]` |  |
| `experiment_e13` | function | `experiment_e13() -> Experiment` | ⚠️ 巨型函数，见 @section 导航 |
| `_e14_config_and_roles` | function | `_e14_config_and_roles() -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `_run_signal_interaction_loop` | function | `_run_signal_interaction_loop(runtime: Any, *, initial_signal_event_id: str, target_space_id: str, rounds: int) -> list[dict[str, Any]]` |  |
| `_run_e14` | function | `_run_e14(*, physical_exclusion: bool) -> tuple[EcosystemEngine, dict[str, Any]]` |  |
| `_contains_forbidden_social_score` | function | `_contains_forbidden_social_score(value: Any) -> bool` |  |
| `experiment_e14` | function | `experiment_e14() -> Experiment` | ⚠️ 巨型函数，见 @section 导航 |
| `_load_e15_browser_artifact` | function | `_load_e15_browser_artifact() -> dict[str, Any] \| None` |  |
| `_e15_browser_narrative` | function | `_e15_browser_narrative(engine: EcosystemEngine, evidence_event_id: str) -> dict[str, Any]` |  |
| `_e15_config_and_roles` | function | `_e15_config_and_roles() -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `_run_e15_world` | function | `_run_e15_world() -> tuple[EcosystemEngine, dict[str, Any]]` |  |
| `_collect_known_event_ids` | function | `_collect_known_event_ids(value: Any, known_ids: set[str]) -> list[str]` |  |
| `_collect_known_event_ids.<locals>.visit` | nested_function | `_collect_known_event_ids.<locals>.visit(item: Any) -> None` |  |
| `_optional_read_only_consumer` | function | `_optional_read_only_consumer(engine: EcosystemEngine, *, module_name: str, function_name: str, args: tuple[Any, ...], kwargs: Mapping[str, Any] \| None=None) -> dict[str, Any]` |  |
| `_diagnostic_inputs` | function | `_diagnostic_inputs(outcome: Mapping[str, Any], root_event_id: str) -> list[dict[str, Any]]` |  |
| `experiment_e15` | function | `experiment_e15() -> Experiment` | ⚠️ 巨型函数，见 @section 导航 |

## 调用对象内部节点（@section）

| 所属调用对象 | 节点标记 | 说明 |
|---|---|---|
| `experiment_e13` | `@section:e13_variant_runs` | 运行纠正、非纠正、直接接触与无接触分支 |
| `experiment_e13` | `@section:e13_paired_normalization` | 归一化配对分支并核对初始条件与共同调度 |
| `experiment_e13` | `@section:e13_post_contact_diff_analysis` | 分析接触后事件与私有状态的字段差异 |
| `experiment_e13` | `@section:e13_causal_chain_proofs` | 证明接触、记忆、候选、结算与回应的因果链 |
| `experiment_e13` | `@section:e13_acceptance_checks` | 汇总传播、修订、对照与只写私有状态的验收条件 |
| `experiment_e13` | `@section:e13_result_packaging` | 打包 E13 主分支、对照分支与配对证据 |
| `experiment_e14` | `@section:e14_treatment_and_control_runs` | 运行身体排斥处理组与纯信号对照组 |
| `experiment_e14` | `@section:e14_recognition_certificate` | 提取稳定协作边界的只读识别证书 |
| `experiment_e14` | `@section:e14_interaction_chain` | 核验往返信号中的观察、选择与结算链 |
| `experiment_e14` | `@section:e14_acceptance_checks` | 汇总支持、异议、排斥、释放与协作验收条件 |
| `experiment_e14` | `@section:e14_result_packaging` | 打包 E14 处理组、对照组与识别证据 |
| `experiment_e15` | `@section:e15_world_and_control_runs` | 运行完整世界与禁用只读消费者的字节级对照 |
| `experiment_e15` | `@section:e15_observer_and_narrative_reads` | 读取观察服务、私有视图与证据约束叙事 |
| `experiment_e15` | `@section:e15_diagnostic_consumers` | 调用识别与首断点诊断消费者并保持只读 |
| `experiment_e15` | `@section:e15_optional_consumer_checks` | 根据可用消费者构造识别与诊断附加检查 |
| `experiment_e15` | `@section:e15_acceptance_checks` | 汇总只读性、隐私、叙事、浏览器与诊断验收条件 |
| `experiment_e15` | `@section:e15_result_packaging` | 打包 E15 世界证据、消费者输出与对照运行 |

## 文件级节点（@section）

| 节点标记 | 说明 |
|---|---|
| `@section:experiment_harness_and_evidence` | 文明实验的运行夹具、证据提取与结果构造 |
| `@section:e10_permission_return_and_obstruction` | E10 许可表达、物品归还与身体阻挡实验 |
| `@section:e11_detached_storage_and_custody` | E11 脱离保管、持有与主张分离实验 |
| `@section:e12_residence_signal_and_hard_limits` | E12 居所信号、社会克制与物理硬限制实验 |
| `@section:e13_practice_transmission_and_revision` | E13 实践传播、错误复制与回应修订实验 |
| `@section:e14_dissent_exclusion_and_cooperation` | E14 异议、身体排斥与协作边界实验 |
| `@section:e15_read_only_observation_and_diagnostics` | E15 只读观察、叙事、诊断与界面证据实验 |
| `@section:experiment_registry` | 文明实验编号到可执行实验构造器的注册表 |
