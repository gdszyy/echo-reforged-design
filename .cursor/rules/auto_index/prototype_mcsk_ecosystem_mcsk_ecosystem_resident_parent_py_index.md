# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_parent.py 函数索引

> 确定性生成 | 总行数: 1630 | 定义数: 32 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_find_pack` | function | `_find_pack(packs: Any, reference: Mapping[str, Any], *, label: str) -> dict[str, Any]` |  |
| `_consume` | function | `_consume(actor_id: str, resource: str, operation_domain: str) -> dict[str, Any]` |  |
| `_gather` | function | `_gather(actor_id: str, *, source_id: str, account_id: str, resource: str) -> dict[str, Any]` |  |
| `_knowledge_seed` | function | `_knowledge_seed(*, actor_id: str, knowledge_id: str, supports_domains: list[str], physical_spec: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_parent_body_values` | function | `_parent_body_values(base_values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_parent_ecology_values` | function | `_parent_ecology_values(base_values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_parent_agency_values` | function | `_parent_agency_values(base_values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_parent_adult_rule_values` | function | `_parent_adult_rule_values(base_values: Mapping[str, Any], *, agency_values: Mapping[str, Any]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_parent_adult_rule_values.<locals>.append_resource_rule` | nested_function | `_parent_adult_rule_values.<locals>.append_resource_rule(actor_id: str, *, resource: str, source_index: int, template_key: str) -> None` |  |
| `_parent_learning_memory_values` | function | `_parent_learning_memory_values(base_values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_build_effective_pack_set` | function | `_build_effective_pack_set(*, base_body_pack: Mapping[str, Any], base_ecology_pack: Mapping[str, Any], base_agency_pack: Mapping[str, Any], base_adult_rule_pack: Mapping[str, Any], base_learning_memory_pack: Mapping[str, Any]) -> dict[str, dict[str, Any]]` |  |
| `_base_pack_set` | function | `_base_pack_set(*, resident_body_contract: Mapping[str, Any], resident_ecology_contract: Mapping[str, Any], resident_agency_contract: Mapping[str, Any], resident_adult_contract: Mapping[str, Any], resident_learning_contract: Mapping[str, Any]) -> dict[str, dict[str, Any]]` |  |
| `_pack_reference` | function | `_pack_reference(label: str, pack: Mapping[str, Any]) -> dict[str, str]` |  |
| `_pack_commitment` | function | `_pack_commitment(label: str, *, base_pack: Mapping[str, Any], effective_pack: Mapping[str, Any]) -> dict[str, Any]` |  |
| `build_resident_parent_calibration_overlay` | function | `build_resident_parent_calibration_overlay(*, resident_body_contract: Mapping[str, Any], resident_ecology_contract: Mapping[str, Any], resident_agency_contract: Mapping[str, Any], resident_adult_contract: Mapping[str, Any], resident_learning_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_resident_parent_calibration_overlay` | function | `validate_resident_parent_calibration_overlay(overlay: Mapping[str, Any]) -> None` |  |
| `_append_exact_pack` | function | `_append_exact_pack(packs: list[dict[str, Any]], pack: Mapping[str, Any], reference: Mapping[str, Any], *, label: str) -> None` |  |
| `materialize_resident_parent_calibration_contracts` | function | `materialize_resident_parent_calibration_contracts(*, resident_parent_contract: Mapping[str, Any], resident_body_contract: Mapping[str, Any], resident_ecology_contract: Mapping[str, Any], resident_agency_contract: Mapping[str, Any], resident_adult_contract: Mapping[str, Any], resident_learning_contract: Mapping[str, Any]) -> dict[str, dict[str, Any]]` |  |
| `validate_resident_parent_calibration_bindings` | function | `validate_resident_parent_calibration_bindings(contract: Mapping[str, Any], *, resident_body_contract: Mapping[str, Any], resident_ecology_contract: Mapping[str, Any], resident_agency_contract: Mapping[str, Any], resident_adult_contract: Mapping[str, Any], resident_learning_contract: Mapping[str, Any], require_materialized: bool) -> None` |  |
| `_resolve_effective_pack` | function | `_resolve_effective_pack(contract: Mapping[str, Any], source_contract: Mapping[str, Any], *, label: str) -> dict[str, Any]` |  |
| `resolve_resident_parent_effective_agency_pack` | function | `resolve_resident_parent_effective_agency_pack(contract: Mapping[str, Any], resident_agency_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `resolve_resident_parent_effective_adult_rule_pack` | function | `resolve_resident_parent_effective_adult_rule_pack(contract: Mapping[str, Any], resident_adult_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `resolve_resident_parent_effective_learning_memory_pack` | function | `resolve_resident_parent_effective_learning_memory_pack(contract: Mapping[str, Any], resident_learning_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `resident_parent_calibration_values` | function | `resident_parent_calibration_values(contract: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `materialize_resident_parent_initial_fixture` | function | `materialize_resident_parent_initial_fixture(contract: Mapping[str, Any], civilization: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_resident_parent_initial_fixture_binding` | function | `validate_resident_parent_initial_fixture_binding(contract: Mapping[str, Any], civilization: Mapping[str, Any]) -> None` |  |
| `build_resident_parent_contract` | function | `build_resident_parent_contract(*, config_seed: int, resident_threat_contract: Mapping[str, Any], resident_coordination_contract: Mapping[str, Any], calibration_overlay: Mapping[str, Any] \| None=None) -> dict[str, Any]` |  |
| `validate_resident_parent_contract` | function | `validate_resident_parent_contract(contract: Mapping[str, Any], *, config_seed: int, resident_threat_contract: Mapping[str, Any], resident_coordination_contract: Mapping[str, Any], resident_body_contract: Mapping[str, Any] \| None=None, resident_ecology_contract: Mapping[str, Any] \| None=None, resident_agency_contract: Mapping[str, Any] \| None=None, resident_adult_contract: Mapping[str, Any] \| None=None, resident_learning_contract: Mapping[str, Any] \| None=None, require_materialized_calibration: bool=False) -> None` |  |
| `adapt_m7a_event_for_coordination` | function | `adapt_m7a_event_for_coordination(event: Mapping[str, Any], *, observer_actor_id: str) -> dict[str, Any]` |  |
| `validate_m7a_coordination_adapter_record` | function | `validate_m7a_coordination_adapter_record(value: Mapping[str, Any], *, source_event: Mapping[str, Any], observer_actor_id: str) -> None` |  |
| `parent_contract_commitment` | function | `parent_contract_commitment(contract: Mapping[str, Any]) -> dict[str, Any]` |  |
