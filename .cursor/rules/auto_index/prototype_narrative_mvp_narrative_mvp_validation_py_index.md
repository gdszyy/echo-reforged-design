# prototype/narrative_mvp/narrative_mvp/validation.py 函数索引

> 确定性生成 | 总行数: 729 | 定义数: 15 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 2 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `load_schema` | function | `load_schema(name: str \| Path) -> dict[str, Any]` |  |
| `_issue` | function | `_issue(path: str, schema_path: str, code: str, message: str) -> dict[str, str]` |  |
| `_json_type_matches` | function | `_json_type_matches(value: Any, expected: str) -> bool` |  |
| `_escape_path_key` | function | `_escape_path_key(key: str) -> str` |  |
| `_resolve_pointer` | function | `_resolve_pointer(document: Any, fragment: str) -> Any` |  |
| `_resolve_ref` | function | `_resolve_ref(ref: str, root_document: Mapping[str, Any], base_directory: Path, cache: dict[Path, Mapping[str, Any]]) -> tuple[Any, Mapping[str, Any], Path, str]` |  |
| `collect_validation_errors` | function | `collect_validation_errors(instance: Any, schema: str \| Path \| Mapping[str, Any]) -> list[dict[str, str]]` | ⚠️ 巨型函数，见 @section 导航 |
| `collect_validation_errors.<locals>.visit` | nested_function | `collect_validation_errors.<locals>.visit(value: Any, current_schema: Any, path: str, schema_path: str, current_root: Mapping[str, Any], current_base: Path, target: MutableSequence[dict[str, str]]) -> None` |  |
| `validate_instance` | function | `validate_instance(instance: Any, schema: str \| Path \| Mapping[str, Any]) -> Any` |  |
| `_semantic_issue` | function | `_semantic_issue(path: str, code: str, message: str) -> dict[str, str]` |  |
| `_constraint_role_names` | function | `_constraint_role_names(constraint: Mapping[str, Any]) -> Iterable[str]` |  |
| `collect_pattern_pack_errors` | function | `collect_pattern_pack_errors(pack: Any) -> list[dict[str, str]]` | ⚠️ 巨型函数，见 @section 导航 |
| `collect_claim_provenance_errors` | function | `collect_claim_provenance_errors(result: Any) -> list[dict[str, str]]` |  |
| `validate_generation_result` | function | `validate_generation_result(result: Any) -> Any` |  |
| `validate_pattern_pack` | function | `validate_pattern_pack(pack: Any) -> Any` |  |
