# experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/independent_validator.py 函数索引

> 确定性生成 | 总行数: 739 | 定义数: 19 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `ValidationFailure` | class | `class ValidationFailure(RuntimeError)` |  |
| `Checks` | class | `class Checks` |  |
| `Checks.__init__` | method | `Checks.__init__(self) -> None` |  |
| `Checks.expect` | method | `Checks.expect(self, condition: bool, check_id: str, detail: str='') -> None` |  |
| `_reject_constant` | function | `_reject_constant(value: str) -> None` |  |
| `_unique_object` | function | `_unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]` |  |
| `load_json_strict` | function | `load_json_strict(path: Path) -> Any` |  |
| `sha256_file` | function | `sha256_file(path: Path) -> str` |  |
| `_mapping` | function | `_mapping(value: Any, label: str) -> Mapping[str, Any]` |  |
| `_function_map` | function | `_function_map(tree: ast.AST) -> dict[str, ast.FunctionDef \| ast.AsyncFunctionDef]` |  |
| `_parameter_names` | function | `_parameter_names(node: ast.FunctionDef \| ast.AsyncFunctionDef) -> list[str]` |  |
| `_imports` | function | `_imports(tree: ast.AST) -> set[str]` |  |
| `_called_names` | function | `_called_names(tree: ast.AST) -> set[str]` |  |
| `_reachable_functions` | function | `_reachable_functions(functions: Mapping[str, ast.FunctionDef \| ast.AsyncFunctionDef], entry_name: str) -> dict[str, ast.FunctionDef \| ast.AsyncFunctionDef]` |  |
| `_literal_assignment` | function | `_literal_assignment(tree: ast.Module, name: str) -> Any` |  |
| `validate` | function | `validate(repo_root: Path) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_result` | function | `_result(checks: Checks) -> dict[str, Any]` |  |
| `_build_parser` | function | `_build_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
