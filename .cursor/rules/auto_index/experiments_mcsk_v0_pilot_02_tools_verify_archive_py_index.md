# experiments/mcsk_v0_pilot_02/tools/verify_archive.py 函数索引

> 确定性生成 | 总行数: 550 | 定义数: 15 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `VerificationError` | class | `class VerificationError(RuntimeError)` |  |
| `_load_baseline_tool` | function | `_load_baseline_tool() -> Any` |  |
| `_verify_first_archive` | function | `_verify_first_archive() -> dict[str, Any]` |  |
| `_verify_protocol` | function | `_verify_protocol() -> dict[str, Any]` |  |
| `_expected_frozen_paths` | function | `_expected_frozen_paths(manifest: Mapping[str, Any]) -> set[str]` |  |
| `_verify_frozen_files` | function | `_verify_frozen_files(manifest: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_verify_acceptance_integrity` | function | `_verify_acceptance_integrity(rebuilt: Mapping[str, Mapping[str, Any]], result: Any) -> dict[str, Any]` |  |
| `_verify_artifacts` | function | `_verify_artifacts(manifest_path: Path) -> tuple[dict[str, Any], Any, dict[str, dict[str, Any]]]` |  |
| `_local_links` | function | `_local_links(report_path: Path, text: str) -> dict[str, Any]` |  |
| `_required_report_targets` | function | `_required_report_targets() -> set[str]` |  |
| `_verify_text` | function | `_verify_text(report_path: Path, *, fingerprints: Mapping[str, str], mechanism_verdict: str) -> dict[str, Any]` |  |
| `_report_fingerprints` | function | `_report_fingerprints(manifest: Mapping[str, Any], result: Any, rebuilt: Mapping[str, Mapping[str, Any]], artifact_check: Mapping[str, Any]) -> dict[str, str]` |  |
| `verify` | function | `verify(manifest_path: Path, report_path: Path) -> dict[str, Any]` |  |
| `build_argument_parser` | function | `build_argument_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
