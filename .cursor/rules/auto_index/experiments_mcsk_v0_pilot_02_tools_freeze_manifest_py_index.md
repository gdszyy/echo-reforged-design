# experiments/mcsk_v0_pilot_02/tools/freeze_manifest.py 函数索引

> 确定性生成 | 总行数: 617 | 定义数: 17 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `FreezeError` | class | `class FreezeError(RuntimeError)` |  |
| `_stale_freeze_stages` | function | `_stale_freeze_stages(directory: Path) -> list[Path]` |  |
| `_remove_tree_readonly` | function | `_remove_tree_readonly(path: Path) -> None` |  |
| `_remove_tree_readonly.<locals>.make_writable_and_retry` | nested_function | `_remove_tree_readonly.<locals>.make_writable_and_retry(function: Any, failed_path: str, _error: BaseException) -> None` |  |
| `_read_json` | function | `_read_json(path: Path) -> Any` |  |
| `_repo_relative` | function | `_repo_relative(path: Path) -> str` |  |
| `_implementation_paths` | function | `_implementation_paths() -> list[Path]` |  |
| `_baseline_bindings` | function | `_baseline_bindings() -> tuple[dict[str, str], dict[str, Any]]` |  |
| `_generator_visible` | function | `_generator_visible() -> dict[str, Any]` |  |
| `build_manifests` | function | `build_manifests(staged_negative: Path, *, frozen_at: str \| None=None) -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `_write_json_once` | function | `_write_json_once(path: Path, value: Any) -> None` |  |
| `_pre_freeze_recovery_conflicts` | function | `_pre_freeze_recovery_conflicts(experiment_root: Path) -> list[Path]` |  |
| `_unlink_readonly` | function | `_unlink_readonly(path: Path) -> None` |  |
| `_commit_frozen_pair` | function | `_commit_frozen_pair(*, staged_negative: Path, staged_main: Path, negative_output: Path, output: Path, marker: Path, marker_value: Mapping[str, Any]) -> None` |  |
| `freeze` | function | `freeze(output: Path, negative_output: Path) -> dict[str, Any]` |  |
| `build_argument_parser` | function | `build_argument_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
