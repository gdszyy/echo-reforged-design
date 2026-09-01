# experiments/mcsk_v0_pilot_02/tools/freeze_protocol.py 函数索引

> 确定性生成 | 总行数: 537 | 定义数: 20 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `ProtocolFreezeError` | class | `class ProtocolFreezeError(RuntimeError)` |  |
| `_sha256_file` | function | `_sha256_file(path: Path) -> str` |  |
| `_canonical_json_bytes` | function | `_canonical_json_bytes(value: Any) -> bytes` |  |
| `_portable_path` | function | `_portable_path(path: Path) -> str` |  |
| `_sha256_json` | function | `_sha256_json(value: Any) -> str` |  |
| `_sha256_uint64` | function | `_sha256_uint64(*parts: Any) -> int` |  |
| `_scalar_certificate` | function | `_scalar_certificate(*parts: Any) -> dict[str, Any]` |  |
| `_load_protocol` | function | `_load_protocol(protocol_path: Path) -> Any` |  |
| `_require_equal` | function | `_require_equal(label: str, actual: Any, expected: Any) -> None` |  |
| `_multinomial_probability` | function | `_multinomial_probability(counts: tuple[int, int, int]) -> Fraction` |  |
| `exact_multinomial_acceptance_region` | function | `exact_multinomial_acceptance_region() -> dict[str, Any]` |  |
| `_expected_master` | function | `_expected_master(kind: str, slot: int) -> int` |  |
| `_certificate_digest` | function | `_certificate_digest(certificates: Mapping[str, Mapping[str, Any]]) -> str` |  |
| `_validate_arm_matrix` | function | `_validate_arm_matrix(module: Any) -> dict[str, Any]` |  |
| `_validate_logs` | function | `_validate_logs(module: Any) -> dict[str, Any]` |  |
| `_validate_random_conditions` | function | `_validate_random_conditions(module: Any) -> dict[str, Any]` |  |
| `build_protocol_snapshot` | function | `build_protocol_snapshot(protocol_path: Path) -> dict[str, Any]` |  |
| `write_once` | function | `write_once(path: Path, value: Any) -> None` |  |
| `build_argument_parser` | function | `build_argument_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
