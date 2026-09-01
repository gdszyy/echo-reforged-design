# experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/independent_validator.py 函数索引

> 确定性生成 | 总行数: 671 | 定义数: 21 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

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
| `_safe_path` | function | `_safe_path(repo: Path, relative: str) -> Path` |  |
| `_read` | function | `_read(repo: Path, relative: str, overrides: Mapping[str, bytes \| None] \| None) -> bytes` |  |
| `_formal_snapshot` | function | `_formal_snapshot(repo: Path, overrides: Mapping[str, bytes \| None] \| None) -> dict[str, str]` |  |
| `_pilot05_paths` | function | `_pilot05_paths(repo: Path, overrides: Mapping[str, bytes \| None] \| None) -> set[str]` |  |
| `_find_patch` | function | `_find_patch(contract: Mapping[str, Any], patch_id: str) -> Mapping[str, Any] \| None` |  |
| `_manifest_payload` | function | `_manifest_payload() -> bytes` |  |
| `_classifier_ast_checks` | function | `_classifier_ast_checks(payload: bytes, checks: Checks) -> None` |  |
| `_valid_hash` | function | `_valid_hash(value: Any) -> bool` |  |
| `_independent_classify` | function | `_independent_classify(evidence: Mapping[str, Any], rule: Mapping[str, Any]) -> str` |  |
| `_truth_case` | function | `_truth_case(rule: Mapping[str, Any], delta: bool=False) -> dict[str, Any]` |  |
| `validate` | function | `validate(repo_root: str \| Path, overrides: Mapping[str, bytes \| None] \| None=None) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_build_parser` | function | `_build_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
