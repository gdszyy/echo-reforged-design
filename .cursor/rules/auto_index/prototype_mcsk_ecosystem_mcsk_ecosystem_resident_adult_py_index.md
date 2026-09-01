# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_adult.py 函数索引

> 确定性生成 | 总行数: 1104 | 定义数: 22 | 语言: python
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
| `_contains_forbidden_social_answer` | function | `_contains_forbidden_social_answer(value: Mapping[str, Any]) -> str \| None` |  |
| `validate_adult_rule_seed` | function | `validate_adult_rule_seed(value: Mapping[str, Any], *, actor_id: str, confidence_scale_u64: int) -> dict[str, Any]` |  |
| `project_rule_to_agency_knowledge` | function | `project_rule_to_agency_knowledge(rule: Mapping[str, Any], *, actor_id: str, source_event_id: str) -> dict[str, Any]` |  |
| `rule_is_callable` | function | `rule_is_callable(rule: Mapping[str, Any], *, actor_stage: str, location_id: str, exploration_openness_u64: int, minimum_confidence_u64: int) -> tuple[bool, str, int]` |  |
| `assess_personality_responsibility` | function | `assess_personality_responsibility(responsibility: str, value_u64: int, context: Mapping[str, Any]) -> dict[str, Any]` |  |
| `modulate_comparison_evidence` | function | `modulate_comparison_evidence(priors: Mapping[str, int], evidence: Mapping[str, Any]) -> dict[str, Any]` |  |
| `modulate_goal_persistence_policy` | function | `modulate_goal_persistence_policy(persistence_u64: int, policy: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `_validate_preregistration` | function | `_validate_preregistration(value: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_pack_values` | function | `_validate_pack_values(pack_kind: str, values: Mapping[str, Any], *, actor_stages: Mapping[str, str] \| None) -> dict[str, Any]` |  |
| `build_adult_rule_from_knowledge` | function | `build_adult_rule_from_knowledge(*, actor_id: str, source_type: str, source_index: int, knowledge: Mapping[str, Any], confidence_u64: int, comparison_template: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_resident_adult_rule_values` | function | `validate_resident_adult_rule_values(values: Mapping[str, Any], *, actor_stages: Mapping[str, str] \| None=None) -> dict[str, Any]` |  |
| `build_resident_adult_parameter_pack` | function | `build_resident_adult_parameter_pack(*, pack_kind: str, pack_id: str, pack_version: str, owner: str, status: str, source: str, preregistration: Mapping[str, Any], values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `pack_ref` | function | `pack_ref(pack: Mapping[str, Any]) -> dict[str, str]` |  |
| `_resolve_pack` | function | `_resolve_pack(contract: Mapping[str, Any], pack_kind: str) -> dict[str, Any]` |  |
| `resolve_resident_adult_packs` | function | `resolve_resident_adult_packs(contract: Mapping[str, Any]) -> dict[str, dict[str, Any]]` |  |
| `validate_resident_adult_contract` | function | `validate_resident_adult_contract(contract: Mapping[str, Any], *, actor_stages: Mapping[str, str], config_seed: int) -> None` |  |
| `build_resident_adult_contract` | function | `build_resident_adult_contract(*, registries: Mapping[str, Sequence[Mapping[str, Any]]], execution: Mapping[str, Any], actor_stages: Mapping[str, str], config_seed: int) -> dict[str, Any]` |  |
