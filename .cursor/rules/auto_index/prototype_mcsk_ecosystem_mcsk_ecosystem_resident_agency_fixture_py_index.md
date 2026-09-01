# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_agency_fixture.py 函数索引

> 确定性生成 | 总行数: 795 | 定义数: 13 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `ResidentAgencyFixture` | class | `class ResidentAgencyFixture` |  |
| `_preregistration` | function | `_preregistration(*, mode: str, fixture_id: str, seed: int) -> dict[str, Any]` |  |
| `_source` | function | `_source(*, seed: int) -> dict[str, Any]` |  |
| `_body_values` | function | `_body_values(source: dict[str, Any]) -> dict[str, Any]` |  |
| `_calibration_body_values` | function | `_calibration_body_values(source: dict[str, Any]) -> dict[str, Any]` |  |
| `_calibration_ecology_values` | function | `_calibration_ecology_values() -> dict[str, Any]` |  |
| `_consume` | function | `_consume(actor_id: str, resource: str, operation_domain: str) -> dict[str, Any]` |  |
| `_gather` | function | `_gather(actor_id: str, *, source_id: str, account_id: str, resource: str) -> dict[str, Any]` |  |
| `_knowledge_seed` | function | `_knowledge_seed(*, actor_id: str, knowledge_id: str, supports_domains: list[str], physical_spec: dict[str, Any]) -> dict[str, Any]` |  |
| `_agency_values` | function | `_agency_values(source: dict[str, Any]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_calibration_agency_values` | function | `_calibration_agency_values(source: dict[str, Any]) -> dict[str, Any]` |  |
| `create_resident_agency_fixture` | function | `create_resident_agency_fixture(*, mode: str=CALIBRATION_MODE, authorize_holdout: bool=False) -> ResidentAgencyFixture` |  |
| `create_resident_agency_fixture.<locals>.execution` | nested_function | `create_resident_agency_fixture.<locals>.execution(schema_version: str, selected_pack: dict[str, Any], ref: dict[str, str]) -> dict[str, Any]` |  |
