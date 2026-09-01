# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_ecology_fixture.py 函数索引

> 确定性生成 | 总行数: 650 | 定义数: 13 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `ecology_operation_spec` | function | `ecology_operation_spec(actor_id: str, operation: str, *, source_id: str \| None=None, to_location_id: str \| None=None, resource: str \| None=None, destination_account_id: str \| None=None, amount: int=1) -> dict[str, Any]` |  |
| `ResidentEcologyScriptDriver` | class | `class ResidentEcologyScriptDriver` |  |
| `ResidentEcologyScriptDriver.__init__` | method | `ResidentEcologyScriptDriver.__init__(self, schedule: Mapping[int, Mapping[str, Mapping[str, Any]]]) -> None` |  |
| `ResidentEcologyScriptDriver.intent_for` | method | `ResidentEcologyScriptDriver.intent_for(self, *, actor_id: str, public_world_projection: Mapping[str, Any]) -> IntentDirective` |  |
| `ResidentEcologyFixture` | class | `class ResidentEcologyFixture` |  |
| `_locations` | function | `_locations() -> list[dict[str, Any]]` |  |
| `_add_tools` | function | `_add_tools(source: dict[str, Any]) -> None` |  |
| `_source_config` | function | `_source_config(*, seed: int, driver: ResidentEcologyScriptDriver) -> dict[str, Any]` |  |
| `_body_values_for_m3b` | function | `_body_values_for_m3b(source: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_ecology_values` | function | `_ecology_values(*, shelter_capacity_u64: int=6, gather_risk_threshold_u64: int=3) -> dict[str, Any]` |  |
| `_ecology_values.<locals>.location` | nested_function | `_ecology_values.<locals>.location(ambient: int, *, insulation: int, capacity: int, rest: bool, warming: bool, transit: bool) -> dict[str, Any]` |  |
| `_pack_preregistration` | function | `_pack_preregistration(*, mode: str, fixture_id: str, seed: int) -> dict[str, Any]` |  |
| `create_resident_ecology_fixture` | function | `create_resident_ecology_fixture(*, mode: str=CALIBRATION_MODE, authorize_holdout: bool=False, schedule: Mapping[int, Mapping[str, Mapping[str, Any]]] \| None=None, shelter_capacity_u64: int=6, gather_risk_threshold_u64: int=3) -> ResidentEcologyFixture` |  |
