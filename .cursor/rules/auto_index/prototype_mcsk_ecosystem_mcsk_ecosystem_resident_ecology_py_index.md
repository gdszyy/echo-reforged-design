# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_ecology.py 函数索引

> 确定性生成 | 总行数: 722 | 定义数: 27 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_exact` | function | `_exact(value: Any, fields: frozenset[str], label: str) -> Mapping[str, Any]` |  |
| `_identifier` | function | `_identifier(value: Any, label: str) -> str` |  |
| `_u64` | function | `_u64(value: Any, label: str, *, positive: bool=False) -> int` |  |
| `_i64` | function | `_i64(value: Any, label: str) -> int` |  |
| `_pack_identity` | function | `_pack_identity(pack: Mapping[str, Any]) -> tuple[str, str, str]` |  |
| `_pack_hash_material` | function | `_pack_hash_material(pack: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_preregistration` | function | `_validate_preregistration(value: Any) -> dict[str, Any]` |  |
| `_validate_location` | function | `_validate_location(value: Any, *, scale: int, label: str) -> dict[str, Any]` |  |
| `_validate_source` | function | `_validate_source(value: Any, *, resources: set[str] \| None) -> dict[str, Any]` |  |
| `_validate_recipe` | function | `_validate_recipe(value: Any, *, resources: set[str] \| None) -> dict[str, Any]` |  |
| `_validate_activity_rules` | function | `_validate_activity_rules(value: Any) -> dict[str, int]` |  |
| `_validate_loss_rule` | function | `_validate_loss_rule(value: Any, *, source_ids: set[str]) -> dict[str, Any]` |  |
| `_validate_values` | function | `_validate_values(value: Any, *, location_ids: set[str] \| None=None, resources: set[str] \| None=None) -> dict[str, Any]` |  |
| `build_resident_ecology_parameter_pack` | function | `build_resident_ecology_parameter_pack(*, pack_id: str, pack_version: str, owner: str, status: str, source: str, preregistration: Mapping[str, Any], values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_parameter_pack` | function | `_validate_parameter_pack(value: Any, *, location_ids: set[str] \| None=None, resources: set[str] \| None=None) -> dict[str, Any]` |  |
| `build_resident_ecology_contract` | function | `build_resident_ecology_contract(*, parameter_packs: Sequence[Mapping[str, Any]], execution: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_resident_ecology_contract` | function | `validate_resident_ecology_contract(value: Any, *, location_ids: Sequence[str] \| None=None, resources: Sequence[str] \| None=None, config_seed: int \| None=None) -> None` |  |
| `resolve_resident_ecology_pack` | function | `resolve_resident_ecology_pack(contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `pack_ref` | function | `pack_ref(pack: Mapping[str, Any]) -> dict[str, str]` |  |
| `location_thermal_contribution` | function | `location_thermal_contribution(location: Mapping[str, Any], *, modifier_scale_u64: int) -> int` |  |
| `source_by_id` | function | `source_by_id(pack: Mapping[str, Any], source_id: str) -> dict[str, Any] \| None` |  |
| `recipe_by_id` | function | `recipe_by_id(pack: Mapping[str, Any], recipe_id: str) -> dict[str, Any] \| None` |  |
| `deterministic_activity_risk` | function | `deterministic_activity_risk(*, pack: Mapping[str, Any], seed: int, tick: int, actor_id: str, activity_kind: str) -> bool` |  |
| `validate_resident_ecology_exposure` | function | `validate_resident_ecology_exposure(value: Any) -> None` |  |
| `validate_resource_transformation` | function | `validate_resource_transformation(value: Any) -> None` |  |
| `resource_ledger_snapshot` | function | `resource_ledger_snapshot(state: Mapping[str, Any]) -> dict[str, Any]` |  |
