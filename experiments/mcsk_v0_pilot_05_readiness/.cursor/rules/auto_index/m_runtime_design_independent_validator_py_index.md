# m_runtime_design\independent_validator.py 函数索引

> 自动生成于 2026-07-20 | 总行数: 739 | 函数数: 18 | 语言: python
> **本文件由 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**: 本文件包含 1 个超过 200 行的函数，建议优先通过 `@section` 标记进行内部导航。

## 函数列表

> 定位方式：在源文件中 `grep -n "函数名"` 即可跳转，行号不在此列出（行号随代码变化而失效）。

| 函数名 | 类型 | 签名 | 备注 |
|--------|------|------|------|
| ValidationFailure | class | `ValidationFailure()` |  |
| Checks | class | `Checks()` |  |
| __init__ | method | `__init__(self)` |  |
| expect | method | `expect(self, condition: bool, check_id: str, detail: str = "")` |  |
| _reject_constant | function | `_reject_constant(value: str)` |  |
| _unique_object | function | `_unique_object(pairs: list[tuple[str, Any]])` |  |
| load_json_strict | function | `load_json_strict(path: Path)` |  |
| sha256_file | function | `sha256_file(path: Path)` |  |
| _mapping | function | `_mapping(value: Any, label: str)` |  |
| _function_map | function | `_function_map(tree: ast.AST)` |  |
| _parameter_names | function | `_parameter_names(node: ast.FunctionDef | ast.AsyncFunctionDef)` |  |
| _imports | function | `_imports(tree: ast.AST)` |  |
| _called_names | function | `_called_names(tree: ast.AST)` |  |
| _literal_assignment | function | `_literal_assignment(tree: ast.Module, name: str)` |  |
| validate | function | `validate(repo_root: Path)` | ⚠️ 巨型函数，见 @section 导航 |
| _result | function | `_result(checks: Checks)` |  |
| _build_parser | function | `_build_parser()` |  |
| main | function | `main(argv: Sequence[str] | None = None)` |  |
