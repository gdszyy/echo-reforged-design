# experiments/mcsk_v0_pilot_04/protocol.py 函数索引

> 确定性生成 | 总行数: 743 | 定义数: 19 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `canonical_json` | function | `canonical_json(value: Any) -> str` |  |
| `sha256_json` | function | `sha256_json(value: Any) -> str` |  |
| `sha256_uint64` | function | `sha256_uint64(*parts: Any) -> int` |  |
| `derive_master` | function | `derive_master(kind: str, slot: int) -> int` |  |
| `formation_random_certificates` | function | `formation_random_certificates() -> list[dict[str, Any]]` |  |
| `r_random_vector` | function | `r_random_vector(slot: int, tape_index: int) -> dict[str, int]` |  |
| `r_unique_random_certificates` | function | `r_unique_random_certificates() -> list[dict[str, Any]]` |  |
| `shared_cell_config` | function | `shared_cell_config(slot: int, tape_index: int, physical: str, competition: str) -> dict[str, Any]` |  |
| `shared_cell_records` | function | `shared_cell_records() -> list[dict[str, Any]]` |  |
| `q_stratum_records` | function | `q_stratum_records() -> list[dict[str, Any]]` |  |
| `_arm_condition` | function | `_arm_condition(arm: str) -> dict[str, Any]` |  |
| `condition_records` | function | `condition_records() -> list[dict[str, Any]]` |  |
| `comparison_records` | function | `comparison_records() -> list[dict[str, Any]]` |  |
| `_pair_design_failures` | function | `_pair_design_failures(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]` |  |
| `derived_counts` | function | `derived_counts() -> dict[str, int]` |  |
| `build_manifest` | function | `build_manifest() -> dict[str, Any]` |  |
| `rendered_manifest` | function | `rendered_manifest(manifest: Mapping[str, Any]) -> str` |  |
| `default_manifest_path` | function | `default_manifest_path() -> Path` |  |
| `main` | function | `main(argv: list[str] \| None=None) -> int` |  |
