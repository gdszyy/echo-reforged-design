# experiments/mcsk_v0_pilot_02/tools/preflight.py 函数索引

> 确定性生成 | 总行数: 573 | 定义数: 24 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `PreflightError` | class | `class PreflightError(RuntimeError)` |  |
| `_sha256_file` | function | `_sha256_file(path: Path) -> str` |  |
| `_sha256_bytes` | function | `_sha256_bytes(value: bytes) -> str` |  |
| `_sha256_json` | function | `_sha256_json(value: Any) -> str` |  |
| `_repo_relative` | function | `_repo_relative(path: Path, repo_root: Path) -> str` |  |
| `_resolve` | function | `_resolve(value: str \| os.PathLike[str] \| Path, repo_root: Path) -> Path` |  |
| `_read_json` | function | `_read_json(path: Path) -> Any` |  |
| `_load_tool` | function | `_load_tool(path: Path, label: str) -> Any` |  |
| `_baseline_check` | function | `_baseline_check(repo_root: Path, baseline_path: Path, sha_manifest_path: Path) -> dict[str, Any]` |  |
| `_protocol_check` | function | `_protocol_check(repo_root: Path, protocol_path: Path) -> dict[str, Any]` |  |
| `_implementation_files` | function | `_implementation_files(experiment_root: Path) -> list[Path]` |  |
| `implementation_hashes` | function | `implementation_hashes(experiment_root: Path, repo_root: Path) -> dict[str, Any]` |  |
| `_directory_empty` | function | `_directory_empty(path: Path) -> tuple[bool, list[str]]` |  |
| `_formal_output_check` | function | `_formal_output_check(experiment_root: Path) -> dict[str, Any]` |  |
| `_runtime_static_isolation` | function | `_runtime_static_isolation(experiment_root: Path) -> dict[str, Any]` |  |
| `_walk_strings` | function | `_walk_strings(value: Any) -> Iterable[str]` |  |
| `_generator_isolation` | function | `_generator_isolation(manifest: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_contains_scalar` | function | `_contains_scalar(value: Any, expected: str) -> bool` |  |
| `_manifest_expected_logs` | function | `_manifest_expected_logs(manifest: Mapping[str, Any], protocol_path: Path, repo_root: Path) -> None` |  |
| `_frozen_implementation_check` | function | `_frozen_implementation_check(manifest: Mapping[str, Any], current: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_manifest_check` | function | `_manifest_check(manifest_path: Path, manifest: Mapping[str, Any], protocol_path: Path, protocol_snapshot: Mapping[str, Any], baseline_path: Path, baseline: Mapping[str, Any], implementation: Mapping[str, Any], repo_root: Path) -> dict[str, Any]` |  |
| `run_preflight` | function | `run_preflight(*, phase: str, repo_root: Path, baseline_path: Path, baseline_sha_path: Path, protocol_path: Path, manifest_path: Path \| None) -> dict[str, Any]` |  |
| `build_argument_parser` | function | `build_argument_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
