# experiments/mcsk_v0_pilot_03/auditor/artifacts.py 函数索引

> 确定性生成 | 总行数: 1384 | 定义数: 27 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 2 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_counter` | function | `_counter(values: list[str]) -> dict[str, int]` |  |
| `_archive_completion_verdict` | function | `_archive_completion_verdict(result: AuditResult) -> str` |  |
| `_mechanism_verdict` | function | `_mechanism_verdict(result: AuditResult, formation_artifact: Mapping[str, Any], propagation_coverage: Mapping[str, Any]) -> str` |  |
| `_earliest_failure` | function | `_earliest_failure(result: AuditResult) -> Any` |  |
| `_earliest_limiting_point` | function | `_earliest_limiting_point(result: AuditResult, formation_artifact: Mapping[str, Any], propagation_coverage: Mapping[str, Any] \| None=None) -> Any` |  |
| `_repo_relative_manifest` | function | `_repo_relative_manifest(result: AuditResult) -> str` |  |
| `_formation_stage_status` | function | `_formation_stage_status(source_formation: Mapping[str, Any], *, log: Mapping[str, Any] \| None=None, admitted: bool=False) -> str` |  |
| `_formation_mechanism_layer` | function | `_formation_mechanism_layer(formation: Mapping[str, Any]) -> dict[str, str]` |  |
| `_recall_stage_status` | function | `_recall_stage_status(log: Mapping[str, Any], admitted: bool, source_formation: Mapping[str, Any]) -> str` |  |
| `_stage_outcome` | function | `_stage_outcome(log: Mapping[str, Any], admitted: bool, source_formation: Mapping[str, Any]) -> dict[str, Any]` |  |
| `build_candidate_ledger` | function | `build_candidate_ledger(result: AuditResult) -> dict[str, Any]` |  |
| `build_hard_account_summary` | function | `build_hard_account_summary(result: AuditResult) -> dict[str, Any]` |  |
| `_is_propagation_witness` | function | `_is_propagation_witness(row: Mapping[str, Any]) -> bool` |  |
| `build_propagation_coverage` | function | `build_propagation_coverage(result: AuditResult) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `build_limitation_attribution` | function | `build_limitation_attribution(propagation: Mapping[str, Any]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `build_counterfactual_summary` | function | `build_counterfactual_summary(result: AuditResult) -> dict[str, Any]` |  |
| `build_formation_distribution` | function | `build_formation_distribution(result: AuditResult) -> dict[str, Any]` |  |
| `build_random_condition_index` | function | `build_random_condition_index(result: AuditResult) -> dict[str, Any]` |  |
| `build_negative_summary` | function | `build_negative_summary(result: AuditResult) -> dict[str, Any]` |  |
| `build_run_hash_index` | function | `build_run_hash_index(result: AuditResult) -> dict[str, Any]` |  |
| `build_codex_acceptance` | function | `build_codex_acceptance(result: AuditResult, artifacts: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]` |  |
| `build_e5_artifacts` | function | `build_e5_artifacts(result: AuditResult) -> dict[str, dict[str, Any]]` |  |
| `_write_json_exclusive` | function | `_write_json_exclusive(path: Path, value: Mapping[str, Any]) -> None` |  |
| `_stale_e5_stages` | function | `_stale_e5_stages(output_dir: Path) -> list[Path]` |  |
| `_remove_tree_readonly` | function | `_remove_tree_readonly(path: Path) -> None` |  |
| `_remove_tree_readonly.<locals>.make_writable_and_retry` | nested_function | `_remove_tree_readonly.<locals>.make_writable_and_retry(function: Any, failed_path: str, _error: BaseException) -> None` |  |
| `write_artifacts_once` | function | `write_artifacts_once(output_dir: Path, artifacts: Mapping[str, Mapping[str, Any]]) -> None` |  |
