# scripts/generate_code_index.py 函数索引

> 确定性生成 | 总行数: 914 | 定义数: 36 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `IndexingError` | class | `class IndexingError(RuntimeError)` |  |
| `_normalise_whitespace` | function | `_normalise_whitespace(value: str) -> str` |  |
| `_markdown_cell` | function | `_markdown_cell(value: object) -> str` |  |
| `_relative_key` | function | `_relative_key(path: Path, repo: Path) -> str` |  |
| `_same_relative_path` | function | `_same_relative_path(left: object, right: str) -> bool` |  |
| `_safe_resolve` | function | `_safe_resolve(repo: Path, candidate: Path) -> Path` |  |
| `_atomic_write_text` | function | `_atomic_write_text(path: Path, text: str) -> None` |  |
| `_atomic_write_json` | function | `_atomic_write_json(path: Path, value: Mapping[str, Any]) -> None` |  |
| `_PythonSymbolCollector` | class | `class _PythonSymbolCollector(ast.NodeVisitor)` |  |
| `_PythonSymbolCollector.__init__` | method | `_PythonSymbolCollector.__init__(self) -> None` |  |
| `_PythonSymbolCollector._qualified_name` | method | `_PythonSymbolCollector._qualified_name(self, simple_name: str, kind: str) -> str` |  |
| `_PythonSymbolCollector._callable_type` | method | `_PythonSymbolCollector._callable_type(self) -> str` |  |
| `_PythonSymbolCollector._visit_callable` | method | `_PythonSymbolCollector._visit_callable(self, node: ast.FunctionDef \| ast.AsyncFunctionDef, *, is_async: bool) -> None` |  |
| `_PythonSymbolCollector.visit_FunctionDef` | method | `_PythonSymbolCollector.visit_FunctionDef(self, node: ast.FunctionDef) -> None` |  |
| `_PythonSymbolCollector.visit_AsyncFunctionDef` | method | `_PythonSymbolCollector.visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None` |  |
| `_PythonSymbolCollector.visit_ClassDef` | method | `_PythonSymbolCollector.visit_ClassDef(self, node: ast.ClassDef) -> None` |  |
| `extract_python_symbols` | function | `extract_python_symbols(source: str, filename: str='<source>') -> list[dict[str, Any]]` |  |
| `_strip_line_strings_and_comments` | function | `_strip_line_strings_and_comments(line: str) -> str` |  |
| `_braced_end` | function | `_braced_end(lines: Sequence[str], start_index: int) -> int` |  |
| `extract_generic_symbols` | function | `extract_generic_symbols(source: str, language: str) -> list[dict[str, Any]]` |  |
| `FunctionExtractor` | class | `class FunctionExtractor` |  |
| `FunctionExtractor.extract` | method | `FunctionExtractor.extract(filepath: str \| os.PathLike[str], lang: str) -> list[dict[str, Any]]` |  |
| `_sections_from_source` | function | `_sections_from_source(source: str, language: str) -> list[dict[str, Any]]` |  |
| `_associate_sections` | function | `_associate_sections(sections: Iterable[dict[str, Any]], symbols: Sequence[dict[str, Any]]) -> list[dict[str, Any]]` |  |
| `extract_sections` | function | `extract_sections(filepath: str \| os.PathLike[str], lang: str \| None=None, symbols: Sequence[dict[str, Any]] \| None=None) -> list[dict[str, Any]]` |  |
| `analyse_file` | function | `analyse_file(filepath: Path, language: str, mega_function_lines: int=MEGA_FUNC_LINE_THRESHOLD) -> dict[str, Any]` |  |
| `_safe_index_name` | function | `_safe_index_name(relative_path: str) -> str` |  |
| `generate_file_index` | function | `generate_file_index(relative_path: str, symbols: Sequence[dict[str, Any]], sections: Sequence[dict[str, Any]], total_lines: int, language: str, mega_function_lines: int=MEGA_FUNC_LINE_THRESHOLD) -> str` |  |
| `_collect_source_files` | function | `_collect_source_files(repo: Path, src_dirs: Sequence[str] \| None) -> list[Path]` |  |
| `_result_entry` | function | `_result_entry(relative_path: str, analysis: Mapping[str, Any], index_path: Path, repo: Path) -> dict[str, Any]` |  |
| `generate_summary_index` | function | `generate_summary_index(results: Mapping[str, Sequence[Mapping[str, Any]]]) -> str` |  |
| `_load_existing_meta` | function | `_load_existing_meta(path: Path) -> dict[str, Any]` |  |
| `_merge_single_file_meta` | function | `_merge_single_file_meta(existing: dict[str, Any], relative_path: str, update: Mapping[str, Sequence[Mapping[str, Any]]]) -> dict[str, Any]` |  |
| `scan_repo` | function | `scan_repo(repo_path: str \| os.PathLike[str], line_threshold: int=DEFAULT_LINE_THRESHOLD, func_threshold: int=DEFAULT_FUNC_THRESHOLD, target_file: str \| None=None, force: bool=False, src_dirs: Sequence[str] \| None=None, mega_function_lines: int=MEGA_FUNC_LINE_THRESHOLD, warn_no_section_lines: int=WARN_NO_SECTION_THRESHOLD) -> dict[str, list[dict[str, Any]]]` |  |
| `_build_parser` | function | `_build_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
