# experiments/mcsk_v0_pilot_03/tools/freeze_protocol.py 函数索引

> 确定性生成 | 总行数: 732 | 定义数: 23 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `ProtocolFreezeError` | class | `class ProtocolFreezeError(RuntimeError)` |  |
| `_DuplicateJSONKey` | class | `class _DuplicateJSONKey(ValueError)` |  |
| `_reject_duplicate_keys` | function | `_reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]` |  |
| `_reject_constant` | function | `_reject_constant(value: str) -> None` |  |
| `_strict_json` | function | `_strict_json(path: Path) -> Any` |  |
| `_canonical_json_bytes` | function | `_canonical_json_bytes(value: Any) -> bytes` |  |
| `_sha256_json` | function | `_sha256_json(value: Any) -> str` |  |
| `_sha256_file` | function | `_sha256_file(path: Path) -> str` |  |
| `_require_e0_prior_baseline` | function | `_require_e0_prior_baseline() -> None` |  |
| `_sha256_uint64` | function | `_sha256_uint64(*parts: Any) -> int` |  |
| `_independent_certificate` | function | `_independent_certificate(*parts: Any) -> dict[str, Any]` |  |
| `_independent_random_certificates` | function | `_independent_random_certificates(f_masters: Sequence[int], r_masters: Sequence[int]) -> dict[str, dict[str, Any]]` |  |
| `_independent_unique_random_certificates` | function | `_independent_unique_random_certificates(f_masters: Sequence[int], r_masters: Sequence[int]) -> dict[str, dict[str, Any]]` |  |
| `_portable_path` | function | `_portable_path(path: Path) -> str` |  |
| `_load_protocol` | function | `_load_protocol(protocol_path: Path) -> Any` |  |
| `_require_equal` | function | `_require_equal(label: str, actual: Any, expected: Any) -> None` |  |
| `derive_counts` | function | `derive_counts(module: Any) -> dict[str, Any]` |  |
| `_validate_protocol` | function | `_validate_protocol(module: Any) -> dict[str, Any]` |  |
| `build_protocol_snapshot` | function | `build_protocol_snapshot(protocol_path: Path) -> dict[str, Any]` |  |
| `write_once` | function | `write_once(path: Path, value: Any) -> None` |  |
| `_formal_state_conflicts` | function | `_formal_state_conflicts() -> list[Path]` |  |
| `build_argument_parser` | function | `build_argument_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
