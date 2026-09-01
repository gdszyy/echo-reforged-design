# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_adult_fixture.py 函数索引

> 确定性生成 | 总行数: 605 | 定义数: 9 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `ResidentAdultFixture` | class | `class ResidentAdultFixture` |  |
| `_preregistration` | function | `_preregistration(*, mode: str, fixture_id: str, seed: int) -> dict[str, Any]` |  |
| `_personality_values` | function | `_personality_values() -> dict[str, Any]` |  |
| `_rule_from_knowledge` | function | `_rule_from_knowledge(*, actor_id: str, source_type: str, source_index: int, knowledge: dict[str, Any], confidence_u64: int, comparison_template: dict[str, Any]) -> dict[str, Any]` |  |
| `_agency_pack_for_mode` | function | `_agency_pack_for_mode(v7_config: dict[str, Any], *, mode: str) -> dict[str, Any]` |  |
| `_rule_values` | function | `_rule_values(v7_config: dict[str, Any], *, upstream_mode: str \| None=None) -> dict[str, Any]` |  |
| `_calibration_rule_values` | function | `_calibration_rule_values(v7_config: dict[str, Any]) -> dict[str, Any]` |  |
| `_integration_values` | function | `_integration_values(v7_config: dict[str, Any], *, upstream_mode: str \| None=None) -> dict[str, Any]` |  |
| `create_resident_adult_fixture` | function | `create_resident_adult_fixture(*, mode: str=CALIBRATION_MODE, authorize_holdout: bool=False) -> ResidentAdultFixture` |  |
