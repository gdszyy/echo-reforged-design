# experiments/mcsk_v0_pilot_05_readiness/m_architecture/independent_validator.py 函数索引

> 确定性生成 | 总行数: 579 | 定义数: 23 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `ValidationFailure` | class | `class ValidationFailure(RuntimeError)` |  |
| `Checks` | class | `class Checks` |  |
| `Checks.__init__` | method | `Checks.__init__(self) -> None` |  |
| `Checks.expect` | method | `Checks.expect(self, condition: bool, code: str, detail: str='') -> None` |  |
| `_sha256` | function | `_sha256(payload: bytes) -> str` |  |
| `_reject_constant` | function | `_reject_constant(value: str) -> None` |  |
| `_object_pairs` | function | `_object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]` |  |
| `_load_json` | function | `_load_json(payload: bytes, label: str) -> dict[str, Any]` |  |
| `_canonical` | function | `_canonical(value: Any) -> bytes` |  |
| `_json_sha` | function | `_json_sha(value: Any) -> str` |  |
| `_safe_path` | function | `_safe_path(repo: Path, relative: str) -> Path` |  |
| `_read` | function | `_read(repo: Path, relative: str, overrides: Mapping[str, bytes \| None] \| None) -> bytes` |  |
| `_formal_snapshot` | function | `_formal_snapshot(repo: Path, overrides: Mapping[str, bytes \| None] \| None) -> dict[str, str]` |  |
| `_pilot05_paths` | function | `_pilot05_paths(repo: Path, overrides: Mapping[str, bytes \| None] \| None) -> set[str]` |  |
| `_semantic` | function | `_semantic(candidate: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_state` | function | `_validate_state(state: Mapping[str, Any], spec: Mapping[str, Any]) -> None` |  |
| `_reconstruct_arm` | function | `_reconstruct_arm(common: Mapping[str, Any], arm: Mapping[str, Any], spec: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_reconstruct_pair` | function | `_reconstruct_pair(pair: Mapping[str, Any], spec: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_find_patch` | function | `_find_patch(value: Any, patch_id: str) -> dict[str, Any] \| None` |  |
| `_source_ast_checks` | function | `_source_ast_checks(source: bytes, checks: Checks) -> None` |  |
| `validate` | function | `validate(repo_root: str \| Path, overrides: Mapping[str, bytes \| None] \| None=None) -> dict[str, Any]` |  |
| `_build_parser` | function | `_build_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
