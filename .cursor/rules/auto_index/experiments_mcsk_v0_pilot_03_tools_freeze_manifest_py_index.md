# experiments/mcsk_v0_pilot_03/tools/freeze_manifest.py 函数索引

> 确定性生成 | 总行数: 625 | 定义数: 24 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `FreezeError` | class | `class FreezeError(RuntimeError)` |  |
| `_DuplicateJSONKey` | class | `class _DuplicateJSONKey(ValueError)` |  |
| `_reject_duplicate_keys` | function | `_reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]` |  |
| `_reject_constant` | function | `_reject_constant(value: str) -> None` |  |
| `_read_json` | function | `_read_json(path: Path) -> Any` |  |
| `_repo_relative` | function | `_repo_relative(path: Path) -> str` |  |
| `_is_hex` | function | `_is_hex(value: Any) -> bool` |  |
| `_serialized_json_bytes` | function | `_serialized_json_bytes(value: Any) -> bytes` |  |
| `_sha256_bytes` | function | `_sha256_bytes(value: bytes) -> str` |  |
| `_implementation_paths` | function | `_implementation_paths(extra: Iterable[Path]=()) -> list[Path]` |  |
| `_r7_fingerprints` | function | `_r7_fingerprints() -> dict[str, str]` |  |
| `_prior_baseline_binding` | function | `_prior_baseline_binding(baseline_path: Path, sha_manifest_path: Path) -> dict[str, Any]` |  |
| `_generator_visible` | function | `_generator_visible() -> dict[str, Any]` |  |
| `_protocol_binding` | function | `_protocol_binding(protocol_preregistration: Path) -> tuple[dict[str, Any], Mapping[str, Any]]` |  |
| `build_manifests` | function | `build_manifests(protocol_preregistration: Path, *, frozen_at: str, implementation_paths: Iterable[Path]=(), prior_baseline: Path=CANONICAL_PRIOR_BASELINE, prior_baseline_sha: Path=CANONICAL_PRIOR_BASELINE_SHA) -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `_write_json_once` | function | `_write_json_once(path: Path, value: Any) -> None` |  |
| `_stale_freeze_stages` | function | `_stale_freeze_stages(directory: Path) -> list[Path]` |  |
| `_remove_tree_readonly` | function | `_remove_tree_readonly(path: Path) -> None` |  |
| `_remove_tree_readonly.<locals>.onerror` | nested_function | `_remove_tree_readonly.<locals>.onerror(function: Any, target: str, _exc: Any) -> None` |  |
| `_pre_freeze_recovery_conflicts` | function | `_pre_freeze_recovery_conflicts(directory: Path) -> list[Path]` |  |
| `_commit_frozen_pair` | function | `_commit_frozen_pair(*, staged_negative: Path, staged_main: Path, negative_output: Path, output: Path, marker: Path, marker_value: Mapping[str, Any]) -> None` |  |
| `freeze` | function | `freeze(output: Path, negative_output: Path, *, protocol_preregistration: Path=CANONICAL_PROTOCOL, implementation_paths: Iterable[Path]=(), prior_baseline: Path=CANONICAL_PRIOR_BASELINE, prior_baseline_sha: Path=CANONICAL_PRIOR_BASELINE_SHA, frozen_at: str \| None=None) -> dict[str, Any]` |  |
| `build_argument_parser` | function | `build_argument_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
