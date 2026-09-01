# experiments/mcsk_v0/tools/audit_results.py 函数索引

> 确定性生成 | 总行数: 635 | 定义数: 10 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_frozen_gate_allows` | function | `_frozen_gate_allows(checkpoint_eligibility: str, required_gate: str) -> bool` |  |
| `_load_expected` | function | `_load_expected(manifest: Mapping[str, Any], experiment_root: Path=EXPERIMENT_ROOT) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]` |  |
| `_verify_run_summary_hashes` | function | `_verify_run_summary_hashes(groups: Mapping[str, list[Mapping[str, Any]]], manifest: Mapping[str, Any], experiment_root: Path=EXPERIMENT_ROOT) -> dict[str, Any]` |  |
| `_verify_f_to_r_bindings` | function | `_verify_f_to_r_bindings(manifest: Mapping[str, Any], f_logs: list[Mapping[str, Any]], r_logs: list[Mapping[str, Any]], raw_hashes: Mapping[str, str]) -> dict[str, Any]` |  |
| `_verify_e4_records` | function | `_verify_e4_records(manifest: Mapping[str, Any], negative_manifest: Mapping[str, Any], e4_logs: list[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_candidate_ledger` | function | `_candidate_ledger(r_logs: list[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_hard_account_summary` | function | `_hard_account_summary(f_logs: list[Mapping[str, Any]], r_logs: list[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `build_acceptance_artifacts` | function | `build_acceptance_artifacts(*, manifest_path: Path, manifest: Mapping[str, Any], experiment_root: Path=EXPERIMENT_ROOT, repo_root: Path=REPO_ROOT) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]` |  |
| `_write_artifacts_once` | function | `_write_artifacts_once(experiment_root: Path, artifacts: Mapping[str, Mapping[str, Any]]) -> None` |  |
| `main` | function | `main() -> int` |  |
