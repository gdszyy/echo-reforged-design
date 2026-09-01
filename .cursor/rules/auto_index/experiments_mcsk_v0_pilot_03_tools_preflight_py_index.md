# experiments/mcsk_v0_pilot_03/tools/preflight.py 函数索引

> 确定性生成 | 总行数: 489 | 定义数: 21 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `PreflightError` | class | `class PreflightError(RuntimeError)` |  |
| `_DuplicateJSONKey` | class | `class _DuplicateJSONKey(ValueError)` |  |
| `_reject_duplicate_keys` | function | `_reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]` |  |
| `_reject_constant` | function | `_reject_constant(value: str) -> None` |  |
| `_sha256_file` | function | `_sha256_file(path: Path) -> str` |  |
| `_sha256_bytes` | function | `_sha256_bytes(value: bytes) -> str` |  |
| `_resolve` | function | `_resolve(value: str \| os.PathLike[str] \| Path, repo_root: Path) -> Path` |  |
| `_repo_relative` | function | `_repo_relative(path: Path, repo_root: Path) -> str` |  |
| `_read_json` | function | `_read_json(path: Path) -> Any` |  |
| `_load_tool` | function | `_load_tool(path: Path, label: str) -> Any` |  |
| `_protocol_check` | function | `_protocol_check(repo_root: Path, protocol_path: Path, snapshot_path: Path) -> dict[str, Any]` |  |
| `_runtime_static_isolation` | function | `_runtime_static_isolation(experiment_root: Path) -> dict[str, Any]` |  |
| `_runtime_static_isolation.<locals>.forbidden_module` | nested_function | `_runtime_static_isolation.<locals>.forbidden_module(module: str) -> bool` |  |
| `_formal_output_check` | function | `_formal_output_check(experiment_root: Path) -> dict[str, Any]` |  |
| `_baseline_check` | function | `_baseline_check(repo_root: Path, paths: Iterable[Path]) -> dict[str, Any]` |  |
| `_run_verifiers` | function | `_run_verifiers(repo_root: Path, commands: Iterable[str]) -> list[dict[str, Any]]` |  |
| `_manifest_check` | function | `_manifest_check(repo_root: Path, manifest_path: Path, baseline_evidence: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_frozen_phase_check` | function | `_frozen_phase_check(*, phase: str, experiment_root: Path) -> None` |  |
| `run_preflight` | function | `run_preflight(*, phase: str, repo_root: Path, protocol_path: Path, protocol_preregistration: Path, manifest_path: Path, baseline_paths: Iterable[Path]=(), verifier_commands: Iterable[str]=()) -> dict[str, Any]` |  |
| `build_argument_parser` | function | `build_argument_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
