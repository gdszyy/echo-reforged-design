# experiments/mcsk_v0_pilot_03/tools/capture_prior_baselines.py 函数索引

> 确定性生成 | 总行数: 729 | 定义数: 33 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `BaselineError` | class | `class BaselineError(RuntimeError)` |  |
| `ScopeSpec` | class | `class ScopeSpec` |  |
| `_sha256_bytes` | function | `_sha256_bytes(value: bytes) -> str` |  |
| `_sha256_file` | function | `_sha256_file(path: Path) -> str` |  |
| `_canonical_json_bytes` | function | `_canonical_json_bytes(value: Any) -> bytes` |  |
| `_repo_relative` | function | `_repo_relative(path: Path, repo_root: Path) -> str` |  |
| `_repo_path` | function | `_repo_path(relative: PurePosixPath, repo_root: Path) -> Path` |  |
| `_is_excluded` | function | `_is_excluded(path: Path) -> bool` |  |
| `_path_sort_key` | function | `_path_sort_key(path: str) -> tuple[str, str]` |  |
| `_read_strict_utf8` | function | `_read_strict_utf8(path: Path) -> str` |  |
| `_DuplicateJSONKey` | class | `class _DuplicateJSONKey(ValueError)` |  |
| `_json_object_without_duplicates` | function | `_json_object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]` |  |
| `_reject_json_constant` | function | `_reject_json_constant(value: str) -> None` |  |
| `_load_json` | function | `_load_json(path: Path) -> Any` |  |
| `_enumerate_scope_files` | function | `_enumerate_scope_files(spec: ScopeSpec, repo_root: Path) -> list[Path]` |  |
| `_file_row` | function | `_file_row(path: Path, repo_root: Path) -> dict[str, Any]` |  |
| `canonical_sha_manifest` | function | `canonical_sha_manifest(rows: Iterable[Mapping[str, Any]]) -> bytes` |  |
| `_validate_report_verdicts` | function | `_validate_report_verdicts(spec: ScopeSpec, repo_root: Path) -> None` |  |
| `_build_scope` | function | `_build_scope(spec: ScopeSpec, repo_root: Path) -> dict[str, Any]` |  |
| `_validate_r7_k4` | function | `_validate_r7_k4(repo_root: Path) -> dict[str, Any]` |  |
| `build_baseline_core` | function | `build_baseline_core(repo_root: Path) -> tuple[dict[str, Any], bytes]` |  |
| `_run_one_verifier` | function | `_run_one_verifier(spec: ScopeSpec, repo_root: Path, timeout_seconds: float) -> dict[str, Any]` |  |
| `run_prior_verifiers` | function | `run_prior_verifiers(repo_root: Path, timeout_seconds: float) -> dict[str, Any]` |  |
| `_not_run_verifiers` | function | `_not_run_verifiers() -> dict[str, Any]` |  |
| `_write_once` | function | `_write_once(path: Path, content: bytes) -> None` |  |
| `_canonical_outputs` | function | `_canonical_outputs(repo_root: Path) -> tuple[Path, Path]` |  |
| `capture` | function | `capture(repo_root: Path, *, run_verifiers: bool, verifier_timeout_seconds: float) -> dict[str, Any]` |  |
| `_changed_scope_paths` | function | `_changed_scope_paths(recorded_scopes: Any, current_scopes: list[Mapping[str, Any]]) -> list[str]` |  |
| `_validate_recorded_verifier_runs` | function | `_validate_recorded_verifier_runs(value: Any) -> None` |  |
| `check` | function | `check(repo_root: Path, *, run_verifiers: bool, verifier_timeout_seconds: float) -> dict[str, Any]` |  |
| `summary` | function | `summary(repo_root: Path, *, run_verifiers: bool, verifier_timeout_seconds: float) -> dict[str, Any]` |  |
| `build_argument_parser` | function | `build_argument_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
