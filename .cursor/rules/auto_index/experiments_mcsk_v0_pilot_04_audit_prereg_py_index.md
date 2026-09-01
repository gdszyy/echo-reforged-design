# experiments/mcsk_v0_pilot_04/audit_prereg.py 函数索引

> 确定性生成 | 总行数: 1010 | 定义数: 26 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `DuplicateKeyError` | class | `class DuplicateKeyError(ValueError)` |  |
| `_strict_pairs` | function | `_strict_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]` |  |
| `read_json` | function | `read_json(path: Path) -> Any` |  |
| `canonical_json` | function | `canonical_json(value: Any) -> str` |  |
| `sha256_json` | function | `sha256_json(value: Any) -> str` |  |
| `sha256_file` | function | `sha256_file(path: Path) -> str` |  |
| `sha256_uint64` | function | `sha256_uint64(*parts: Any) -> int` |  |
| `_formation_random_certificates` | function | `_formation_random_certificates(manifest: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_r_random_vector` | function | `_r_random_vector(manifest: Mapping[str, Any], slot: int, tape_index: int) -> dict[str, int]` |  |
| `_r_unique_random_certificates` | function | `_r_unique_random_certificates(manifest: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_shared_cell_config` | function | `_shared_cell_config(manifest: Mapping[str, Any], slot: int, tape_index: int, physical: str, competition: str) -> dict[str, Any]` |  |
| `_shared_cell_records` | function | `_shared_cell_records(manifest: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_q_stratum_records` | function | `_q_stratum_records(manifest: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_condition_records` | function | `_condition_records(manifest: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_comparison_records` | function | `_comparison_records(manifest: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_derived_counts` | function | `_derived_counts(manifest: Mapping[str, Any]) -> dict[str, int]` |  |
| `_archive_aggregate` | function | `_archive_aggregate(repo_root: Path, experiment: str, report: str) -> tuple[int, str]` |  |
| `_forbidden_affordance_reads` | function | `_forbidden_affordance_reads(contract: Mapping[str, Any]) -> list[str]` |  |
| `_source_import_failures` | function | `_source_import_failures(path: Path) -> list[str]` |  |
| `_audit_scope` | function | `_audit_scope(quick: bool) -> tuple[str, list[str]]` |  |
| `_input_failure_result` | function | `_input_failure_result(*, manifest_path: Path, quick: bool, code: str, evidence: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_audit_loaded` | function | `_audit_loaded(*, repo_root: Path, manifest_path: Path, manifest: Mapping[str, Any], quick: bool=False) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_audit_loaded.<locals>.require` | nested_function | `_audit_loaded.<locals>.require(condition: bool, code: str, evidence: Any=None) -> None` |  |
| `audit` | function | `audit(*, repo_root: Path, manifest_path: Path, quick: bool=False) -> dict[str, Any]` |  |
| `default_repo_root` | function | `default_repo_root() -> Path` |  |
| `main` | function | `main(argv: list[str] \| None=None) -> int` |  |
