# prototype/mcsk_ecosystem/mcsk_ecosystem/model.py 函数索引

> 确定性生成 | 总行数: 1529 | 定义数: 19 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 2 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `default_config` | function | `default_config(*, seed: int=20260721, actor_count: int=20) -> dict[str, Any]` |  |
| `default_civilization_config` | function | `default_civilization_config(*, seed: int=20260722, actor_count: int=8) -> dict[str, Any]` |  |
| `default_world_step_config` | function | `default_world_step_config(*, seed: int=20260722, actor_count: int=8) -> dict[str, Any]` |  |
| `migrate_world_step_config_to_resident_action_v4` | function | `migrate_world_step_config_to_resident_action_v4(config: Mapping[str, Any], *, resident_action_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `migrate_world_step_config_to_resident_body_v5` | function | `migrate_world_step_config_to_resident_body_v5(config: Mapping[str, Any], *, resident_body_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `migrate_world_step_config_to_resident_ecology_v6` | function | `migrate_world_step_config_to_resident_ecology_v6(config: Mapping[str, Any], *, resident_body_contract: Mapping[str, Any], resident_ecology_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `migrate_world_step_config_to_resident_agency_v7` | function | `migrate_world_step_config_to_resident_agency_v7(config: Mapping[str, Any], *, resident_body_contract: Mapping[str, Any], resident_ecology_contract: Mapping[str, Any], resident_agency_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `migrate_resident_agency_config_to_resident_adult_v8` | function | `migrate_resident_agency_config_to_resident_adult_v8(config: Mapping[str, Any], *, resident_adult_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `migrate_resident_adult_config_to_resident_learning_v9` | function | `migrate_resident_adult_config_to_resident_learning_v9(config: Mapping[str, Any], *, resident_learning_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `migrate_resident_learning_config_to_resident_relation_v10` | function | `migrate_resident_learning_config_to_resident_relation_v10(config: Mapping[str, Any], *, resident_relation_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `migrate_resident_relation_config_to_resident_threat_v11` | function | `migrate_resident_relation_config_to_resident_threat_v11(config: Mapping[str, Any], *, resident_threat_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `migrate_resident_relation_config_to_resident_coordination_v12` | function | `migrate_resident_relation_config_to_resident_coordination_v12(config: Mapping[str, Any], *, resident_coordination_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `migrate_resident_relation_config_to_resident_parent_v13` | function | `migrate_resident_relation_config_to_resident_parent_v13(config: Mapping[str, Any], *, resident_threat_contract: Mapping[str, Any], resident_coordination_contract: Mapping[str, Any], resident_parent_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `migrate_resident_parent_config_to_information_v14` | function | `migrate_resident_parent_config_to_information_v14(config: Mapping[str, Any], *, resident_information_contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_game_read_metadata` | function | `_validate_game_read_metadata(value: Any, *, location_ids: list[str], civilization_spaces: Any) -> None` |  |
| `validate_config` | function | `validate_config(config: Mapping[str, Any]) -> None` | ⚠️ 巨型函数，见 @section 导航 |
| `build_initial_payload` | function | `build_initial_payload(config: Mapping[str, Any]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `build_initial_payload.<locals>.account` | nested_function | `build_initial_payload.<locals>.account(account_id: str, kind: str, owner_id: str, location_id: str \| None, **balances: int) -> dict[str, Any]` |  |
| `clone_config` | function | `clone_config(config: Mapping[str, Any]) -> dict[str, Any]` |  |
