# experiments/mcsk_v0/tools/verify_archive.py 函数索引

> 确定性生成 | 总行数: 1442 | 定义数: 53 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `VerificationError` | class | `class VerificationError(ValueError)` |  |
| `VerificationError.__init__` | method | `VerificationError.__init__(self, errors: str \| Iterable[str])` |  |
| `VerificationResult` | class | `class VerificationResult` |  |
| `VerificationResult.ok` | method | `VerificationResult.ok(self) -> bool` |  |
| `VerificationResult.as_dict` | method | `VerificationResult.as_dict(self) -> dict[str, Any]` |  |
| `sha256_bytes` | function | `sha256_bytes(data: bytes) -> str` |  |
| `sha256_file` | function | `sha256_file(path: Path) -> str` |  |
| `read_strict_utf8` | function | `read_strict_utf8(path: Path) -> str` |  |
| `_DuplicateJSONKey` | class | `class _DuplicateJSONKey(ValueError)` |  |
| `_json_object_without_duplicates` | function | `_json_object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]` |  |
| `_reject_json_constant` | function | `_reject_json_constant(value: str) -> None` |  |
| `parse_strict_json` | function | `parse_strict_json(text: str, path: Path \| None=None) -> Any` |  |
| `load_json` | function | `load_json(path: Path) -> Any` |  |
| `_raise_errors` | function | `_raise_errors(errors: list[str]) -> None` |  |
| `_resolved` | function | `_resolved(path: Path) -> Path` |  |
| `_is_within` | function | `_is_within(path: Path, root: Path) -> bool` |  |
| `_repo_relative` | function | `_repo_relative(path: Path, repo_root: Path) -> str` |  |
| `_cli_path` | function | `_cli_path(value: str \| os.PathLike[str], repo_root: Path) -> Path` |  |
| `_repo_path` | function | `_repo_path(value: str \| os.PathLike[str], repo_root: Path) -> Path` |  |
| `_archive_path` | function | `_archive_path(value: str \| os.PathLike[str], repo_root: Path, experiment_root: Path) -> Path` |  |
| `_log_path` | function | `_log_path(value: str \| os.PathLike[str], repo_root: Path, experiment_root: Path) -> Path` |  |
| `_canonical_protected_lines` | function | `_canonical_protected_lines(entries: Mapping[str, str]) -> str` |  |
| `parse_protected_manifest` | function | `parse_protected_manifest(path: Path) -> dict[str, str]` |  |
| `_nested_mapping` | function | `_nested_mapping(mapping: Mapping[str, Any], key: str) -> Mapping[str, Any]` |  |
| `_consistent_config_value` | function | `_consistent_config_value(candidates: Iterable[tuple[str, Any]], name: str, normalizer: Callable[[Any], Any]) -> Any` |  |
| `_normalize_roots` | function | `_normalize_roots(value: Any) -> tuple[str, ...]` |  |
| `_normalize_lower_sha256` | function | `_normalize_lower_sha256(value: Any) -> str` |  |
| `_normalize_nonnegative_int` | function | `_normalize_nonnegative_int(value: Any) -> int` |  |
| `_collect_protected_files` | function | `_collect_protected_files(repo_root: Path, roots: Sequence[str]) -> set[str]` |  |
| `verify_protected_paths` | function | `verify_protected_paths(repo_root: Path, protected_manifest_path: Path, archive_manifest: Mapping[str, Any] \| None=None) -> dict[str, Any]` |  |
| `verify_r7_hashes` | function | `verify_r7_hashes(repo_root: Path) -> dict[str, Any]` |  |
| `verify_k4_failure_ledger` | function | `verify_k4_failure_ledger(repo_root: Path, expected_count: int=41) -> dict[str, Any]` |  |
| `_iter_text_files` | function | `_iter_text_files(experiment_root: Path, report_path: Path) -> list[Path]` |  |
| `_inline_link_bodies` | function | `_inline_link_bodies(line: str) -> Iterable[str]` |  |
| `_markdown_targets` | function | `_markdown_targets(text: str) -> Iterable[tuple[int, str]]` |  |
| `_local_link_path` | function | `_local_link_path(target: str, document: Path, repo_root: Path) -> Path \| None` |  |
| `verify_text_archive` | function | `verify_text_archive(experiment_root: Path, report_path: Path, repo_root: Path) -> dict[str, Any]` |  |
| `_expected_log_entries` | function | `_expected_log_entries(manifest: Mapping[str, Any]) -> list[Any]` |  |
| `_parse_expected_log` | function | `_parse_expected_log(entry: Any, index: int, repo_root: Path, experiment_root: Path) -> tuple[str \| None, Path]` |  |
| `_status_is_entered` | function | `_status_is_entered(status: str) -> bool` |  |
| `verify_raw_logs` | function | `verify_raw_logs(manifest: Mapping[str, Any], repo_root: Path, experiment_root: Path) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_frozen_hash_entries` | function | `_frozen_hash_entries(value: Any) -> list[tuple[str, str]]` |  |
| `verify_frozen_file_hashes` | function | `verify_frozen_file_hashes(manifest: Mapping[str, Any], repo_root: Path, experiment_root: Path) -> dict[str, Any]` |  |
| `_experiment_root` | function | `_experiment_root(manifest: Mapping[str, Any], manifest_path: Path, repo_root: Path) -> Path` |  |
| `_canonical_formal_manifest_path` | function | `_canonical_formal_manifest_path(repo_root: Path) -> Path` |  |
| `_is_canonical_formal_manifest` | function | `_is_canonical_formal_manifest(manifest_path: Path, repo_root: Path) -> bool` |  |
| `verify_formal_manifest_contract` | function | `verify_formal_manifest_contract(manifest: Mapping[str, Any], manifest_path: Path, repo_root: Path) -> dict[str, Any]` |  |
| `verify_acceptance_artifacts` | function | `verify_acceptance_artifacts(manifest: Mapping[str, Any], manifest_path: Path, experiment_root: Path, repo_root: Path) -> dict[str, Any]` |  |
| `verify_acceptance_artifacts.<locals>.reject_incomplete_transaction` | nested_function | `verify_acceptance_artifacts.<locals>.reject_incomplete_transaction() -> None` |  |
| `_capture` | function | `_capture(result: VerificationResult, name: str, function: Callable[[], dict[str, Any]]) -> None` |  |
| `verify_archive` | function | `verify_archive(manifest_path: str \| os.PathLike[str], protected_manifest_path: str \| os.PathLike[str], report_path: str \| os.PathLike[str], repo_root: str \| os.PathLike[str]) -> VerificationResult` |  |
| `build_argument_parser` | function | `build_argument_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
