# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_learning.py 函数索引

> 确定性生成 | 总行数: 1528 | 定义数: 31 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_non_empty_string` | function | `_non_empty_string(value: Any, label: str) -> str` |  |
| `_integer` | function | `_integer(value: Any, label: str) -> int` |  |
| `_u64` | function | `_u64(value: Any, label: str, *, maximum: int \| None=None) -> int` |  |
| `_string_list` | function | `_string_list(value: Any, label: str, *, allow_empty: bool=True) -> list[str]` |  |
| `_validate_preregistration` | function | `_validate_preregistration(value: Mapping[str, Any]) -> None` |  |
| `_validate_physical_spec` | function | `_validate_physical_spec(spec: Any, *, allow_placeholder: bool) -> None` |  |
| `_validate_record_template` | function | `_validate_record_template(value: Mapping[str, Any]) -> None` |  |
| `_validate_pack_values` | function | `_validate_pack_values(pack_kind: str, values: Mapping[str, Any]) -> None` |  |
| `build_resident_learning_parameter_pack` | function | `build_resident_learning_parameter_pack(*, pack_kind: str, pack_id: str, pack_version: str, owner: str, status: str, source: str, preregistration: Mapping[str, Any], values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `pack_ref` | function | `pack_ref(pack: Mapping[str, Any]) -> dict[str, str]` |  |
| `_resolve_pack` | function | `_resolve_pack(contract: Mapping[str, Any], pack_kind: str) -> dict[str, Any]` |  |
| `resolve_resident_learning_packs` | function | `resolve_resident_learning_packs(contract: Mapping[str, Any]) -> dict[str, dict[str, Any]]` |  |
| `validate_resident_learning_contract` | function | `validate_resident_learning_contract(contract: Mapping[str, Any], *, config_seed: int) -> None` |  |
| `build_resident_learning_contract` | function | `build_resident_learning_contract(*, registries: Mapping[str, Sequence[Mapping[str, Any]]], execution: Mapping[str, Any], config_seed: int) -> dict[str, Any]` |  |
| `validate_learning_source` | function | `validate_learning_source(value: Mapping[str, Any]) -> dict[str, Any]` |  |
| `build_learning_source` | function | `build_learning_source(*, source_id: str, stage: str, root_source_id: str, evidence_event_ids: Sequence[str], epistemic_kind: str, outcome: str, observed_actor_id: str \| None=None, carrier_object_id: str \| None=None, template_id: str \| None=None, failure_reason: str \| None=None, payload: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_replace_actor_placeholder` | function | `_replace_actor_placeholder(value: Any, actor_id: str) -> Any` |  |
| `instantiate_record_template` | function | `instantiate_record_template(template: Mapping[str, Any], *, actor_id: str) -> dict[str, Any]` |  |
| `adapt_demonstrated_spec` | function | `adapt_demonstrated_spec(spec: Mapping[str, Any], *, learner_actor_id: str, observed_actor_id: str) -> dict[str, Any]` |  |
| `adapt_demonstrated_spec.<locals>.retarget` | nested_function | `adapt_demonstrated_spec.<locals>.retarget(value: Any) -> Any` |  |
| `_rule_common_fields` | function | `_rule_common_fields(*, actor_id: str, rule_id: str, source_event_id: str, source: Mapping[str, Any], confidence_u64: int, tick: int, semantics: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_learning_rule` | function | `validate_learning_rule(value: Mapping[str, Any], *, confidence_scale_u64: int=100) -> dict[str, Any]` |  |
| `import_m4b_rule` | function | `import_m4b_rule(rule: Mapping[str, Any], *, actor_id: str, adult_rule_event_id: str, tick: int) -> dict[str, Any]` |  |
| `form_learning_rule` | function | `form_learning_rule(*, actor_id: str, rule_id: str, source_event_id: str, source: Mapping[str, Any], semantics: Mapping[str, Any], tick: int, update_pack: Mapping[str, Any]) -> dict[str, Any]` |  |
| `revise_learning_rule` | function | `revise_learning_rule(rule: Mapping[str, Any], *, source_event_id: str, source: Mapping[str, Any], tick: int, update_pack: Mapping[str, Any], contextual_failure: bool=False) -> tuple[dict[str, Any], str]` |  |
| `decay_learning_rule` | function | `decay_learning_rule(rule: Mapping[str, Any], *, tick: int, lifecycle_pack: Mapping[str, Any], update_pack: Mapping[str, Any]) -> tuple[dict[str, Any] \| None, str \| None]` |  |
| `supersede_learning_rule` | function | `supersede_learning_rule(rule: Mapping[str, Any], *, replacement_rule_id: str) -> dict[str, Any]` |  |
| `recalled_learning_rules` | function | `recalled_learning_rules(rules: Sequence[Mapping[str, Any]], *, actor_stage: str, location_id: str, active_goal_domain: str \| None, lifecycle_pack: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `project_learning_rule_to_agency_knowledge` | function | `project_learning_rule_to_agency_knowledge(rule: Mapping[str, Any], *, source_event_id: str) -> dict[str, Any]` |  |
| `source_template_by_id` | function | `source_template_by_id(source_pack: Mapping[str, Any], template_id: str) -> dict[str, Any]` |  |
