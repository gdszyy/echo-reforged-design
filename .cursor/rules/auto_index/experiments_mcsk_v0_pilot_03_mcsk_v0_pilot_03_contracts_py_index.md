# experiments/mcsk_v0_pilot_03/mcsk_v0_pilot_03/contracts.py 函数索引

> 确定性生成 | 总行数: 1081 | 定义数: 35 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `event_provenance_class` | function | `event_provenance_class(kind: str) -> str` |  |
| `ContractViolation` | class | `class ContractViolation(RuntimeError)` |  |
| `ContractViolation.__init__` | method | `ContractViolation.__init__(self, code: str, message: str, *, stage: str, evidence: Any=None)` |  |
| `ContractViolation.as_dict` | method | `ContractViolation.as_dict(self) -> dict[str, Any]` |  |
| `canonical_json` | function | `canonical_json(value: Any) -> str` |  |
| `sha256_json` | function | `sha256_json(value: Any) -> str` |  |
| `sha256_file` | function | `sha256_file(path: Path) -> str` |  |
| `deep_copy_json` | function | `deep_copy_json(value: Any) -> Any` |  |
| `_walk_strings` | function | `_walk_strings(value: Any, path: tuple[str, ...]=()) -> Iterable[tuple[tuple[str, ...], str]]` |  |
| `assert_generator_input_clean` | function | `assert_generator_input_clean(generator_visible: Mapping[str, Any]) -> None` |  |
| `assert_history_certificate` | function | `assert_history_certificate(generator_visible: Mapping[str, Any]) -> None` |  |
| `generator_view` | function | `generator_view(manifest: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_candidate` | function | `validate_candidate(candidate: Mapping[str, Any]) -> None` |  |
| `component_history_registry` | function | `component_history_registry(generator_visible: Mapping[str, Any]) -> dict[str, tuple[str, ...]]` |  |
| `component_history_certificate` | function | `component_history_certificate(generator_visible: Mapping[str, Any]) -> dict[str, dict[str, list[str]]]` |  |
| `frozen_component_history_certificate` | function | `frozen_component_history_certificate() -> dict[str, dict[str, list[str]]]` |  |
| `frozen_component_history_registry` | function | `frozen_component_history_registry() -> dict[str, tuple[str, ...]]` |  |
| `validate_private_state_lineage` | function | `validate_private_state_lineage(*, events: Iterable[Mapping[str, Any]], private_state: Mapping[str, Any], actor: str='A', cutoff_event_id: str \| None=None) -> set[str]` | ⚠️ 巨型函数，见 @section 导航 |
| `validate_private_state_lineage.<locals>.acquired` | nested_function | `validate_private_state_lineage.<locals>.acquired(event: Mapping[str, Any]) -> bool` |  |
| `validate_private_state_lineage.<locals>.exact_form_transition` | nested_function | `validate_private_state_lineage.<locals>.exact_form_transition(state_id: str, *, time: str, cause: str, parent_ids: list[str]) -> None` |  |
| `validate_candidate_source_certificate` | function | `validate_candidate_source_certificate(candidate: Mapping[str, Any], *, events: Iterable[Mapping[str, Any]], private_state: Mapping[str, Any], component_history: Mapping[str, Iterable[str]], actor: str='A') -> None` |  |
| `validate_private_transition` | function | `validate_private_transition(transition: Mapping[str, Any]) -> None` |  |
| `validate_agent_fact_access` | function | `validate_agent_fact_access(*, actor: str, fact_id: str, acquired_fact_ids: Iterable[str]) -> None` |  |
| `validate_world_mutation_parent` | function | `validate_world_mutation_parent(parent_kind: str) -> None` |  |
| `assert_meta_layer_no_trajectory_change` | function | `assert_meta_layer_no_trajectory_change(before: Any, after: Any) -> None` |  |
| `assert_archive_isolation` | function | `assert_archive_isolation(*, operation: str, active_batch: str, target_batch: str) -> None` |  |
| `assert_preregistered_value_unchanged` | function | `assert_preregistered_value_unchanged(*, field: str, frozen: Any, proposed: Any, source: str) -> None` |  |
| `assert_neutral_candidate_surface` | function | `assert_neutral_candidate_surface(*, expected_signatures: Iterable[str], actual_candidates: Iterable[Mapping[str, Any]]) -> None` |  |
| `assert_lowest_attention_selection` | function | `assert_lowest_attention_selection(candidates: Iterable[Mapping[str, Any]]) -> None` |  |
| `assert_same_pair_cell` | function | `assert_same_pair_cell(left: Mapping[str, Any], right: Mapping[str, Any]) -> None` |  |
| `assert_operation_witness_not_resource_spoof` | function | `assert_operation_witness_not_resource_spoof(left_attempt: Mapping[str, Any], right_attempt: Mapping[str, Any], *, claimed_changed: bool) -> None` |  |
| `assert_mem_only_checkpoint` | function | `assert_mem_only_checkpoint(private_state: Mapping[str, Any]) -> None` |  |
| `ensure_parent_ids_exist` | function | `ensure_parent_ids_exist(events: list[Mapping[str, Any]]) -> None` |  |
| `read_json` | function | `read_json(path: Path) -> Any` |  |
| `write_json_once` | function | `write_json_once(path: Path, value: Any) -> None` |  |
