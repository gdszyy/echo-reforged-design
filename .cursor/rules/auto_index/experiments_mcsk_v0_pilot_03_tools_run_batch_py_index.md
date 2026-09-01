# experiments/mcsk_v0_pilot_03/tools/run_batch.py 函数索引

> 确定性生成 | 总行数: 547 | 定义数: 23 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `BootstrapError` | class | `class BootstrapError(RuntimeError)` |  |
| `_DuplicateKey` | class | `class _DuplicateKey(ValueError)` |  |
| `_reject_duplicate_keys` | function | `_reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]` |  |
| `_reject_constant` | function | `_reject_constant(value: str) -> None` |  |
| `_strict_json` | function | `_strict_json(path: Path) -> Any` |  |
| `_sha256_bytes` | function | `_sha256_bytes(value: bytes) -> str` |  |
| `_sha256_json` | function | `_sha256_json(value: Any) -> str` |  |
| `_hash_regular` | function | `_hash_regular(path: Path) -> str` |  |
| `_is_sha` | function | `_is_sha(value: Any) -> bool` |  |
| `_require_read_only` | function | `_require_read_only(path: Path) -> None` |  |
| `_relative` | function | `_relative(path: Path) -> str` |  |
| `_expected_inventory` | function | `_expected_inventory() -> list[str]` |  |
| `_check_frozen_directory` | function | `_check_frozen_directory() -> None` |  |
| `_check_main_self_hashes` | function | `_check_main_self_hashes(manifest: Mapping[str, Any]) -> None` |  |
| `_check_inventory` | function | `_check_inventory(manifest: Mapping[str, Any]) -> None` |  |
| `_check_protocol` | function | `_check_protocol(manifest: Mapping[str, Any]) -> None` |  |
| `_check_prior_baseline` | function | `_check_prior_baseline(manifest: Mapping[str, Any]) -> None` |  |
| `_check_negative` | function | `_check_negative(manifest: Mapping[str, Any]) -> Mapping[str, Any]` |  |
| `bootstrap` | function | `bootstrap(manifest_path: Path) -> tuple[Mapping[str, Any], Mapping[str, Any]]` |  |
| `_require_exact_json_directory` | function | `_require_exact_json_directory(path: Path, expected_stems: set[str]) -> None` |  |
| `_formal_phase_check` | function | `_formal_phase_check(batch: str) -> None` |  |
| `build_argument_parser` | function | `build_argument_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
