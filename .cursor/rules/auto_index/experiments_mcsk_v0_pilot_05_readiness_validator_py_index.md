# experiments/mcsk_v0_pilot_05_readiness/validator.py 函数索引

> 确定性生成 | 总行数: 1097 | 定义数: 27 | 语言: python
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
| `canonical_bytes` | function | `canonical_bytes(value: Any) -> bytes` |  |
| `canonical_sha256` | function | `canonical_sha256(value: Any) -> str` |  |
| `_reject_constant` | function | `_reject_constant(value: str) -> Any` |  |
| `_unique_object` | function | `_unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]` |  |
| `load_json_bytes` | function | `load_json_bytes(data: bytes, label: str) -> Any` |  |
| `_safe_relative` | function | `_safe_relative(relative: str) -> str` |  |
| `read_relative` | function | `read_relative(repo: Path, relative: str, overrides: Mapping[str, bytes]) -> bytes` |  |
| `open_relative` | function | `open_relative(repo: Path, relative: str, overrides: Mapping[str, bytes]) -> BinaryIO` |  |
| `sha256_relative` | function | `sha256_relative(repo: Path, relative: str, overrides: Mapping[str, bytes]) -> str` |  |
| `parse_sha_sidecar` | function | `parse_sha_sidecar(data: bytes, expected_name: str) -> str` |  |
| `iter_jsonl` | function | `iter_jsonl(repo: Path, relative: str, overrides: Mapping[str, bytes]) -> Iterable[dict[str, Any]]` |  |
| `_function_sources` | function | `_function_sources(source: str) -> dict[str, str]` |  |
| `_selector_expression` | function | `_selector_expression(source: str) -> str \| None` |  |
| `_attempt_expression` | function | `_attempt_expression(source: str) -> str \| None` |  |
| `_strip_parent_kinds` | function | `_strip_parent_kinds(projection: Any) -> Any` |  |
| `_target_candidate` | function | `_target_candidate(record: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `derive_readiness` | function | `derive_readiness(active_targets: Sequence[str], authoritative_unique_target: str \| None, *, valid_endpoint: bool, unique_dimension: bool, explicit_falsifier: bool) -> str` |  |
| `_collect_allowed_conclusion_values` | function | `_collect_allowed_conclusion_values(value: Any, found: list[str]) -> None` |  |
| `_git_dirty_paths` | function | `_git_dirty_paths(repo: Path) -> list[str]` |  |
| `_is_protected` | function | `_is_protected(path: str) -> bool` |  |
| `validate` | function | `validate(repo_root: Path, *, overrides: Mapping[str, bytes] \| None=None) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_build_parser` | function | `_build_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
