# experiments/mcsk_v0_pilot_04_postmortem/analyzer.py 函数索引

> 确定性生成 | 总行数: 1932 | 定义数: 59 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `AnalysisError` | class | `class AnalysisError(RuntimeError)` |  |
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_sha256` | function | `_sha256(data: bytes) -> str` |  |
| `_canonical_bytes` | function | `_canonical_bytes(value: Any) -> bytes` |  |
| `_pretty_bytes` | function | `_pretty_bytes(value: Any) -> bytes` |  |
| `_compact_bytes` | function | `_compact_bytes(value: Any) -> bytes` |  |
| `_no_duplicate_object` | function | `_no_duplicate_object(pairs: Sequence[tuple[str, Any]]) -> dict[str, Any]` |  |
| `_reject_constant` | function | `_reject_constant(value: str) -> None` |  |
| `_parse_json` | function | `_parse_json(data: bytes, label: str) -> Any` |  |
| `_parse_jsonl` | function | `_parse_jsonl(data: bytes, label: str) -> list[dict[str, Any]]` |  |
| `_exact_keys` | function | `_exact_keys(value: Any, expected: set[str], label: str) -> None` |  |
| `_is_int` | function | `_is_int(value: Any) -> bool` |  |
| `_u64` | function | `_u64(value: Any, label: str) -> int` |  |
| `_unit` | function | `_unit(value: int) -> float` |  |
| `_digest` | function | `_digest(value: Any) -> str` |  |
| `_norm_rel` | function | `_norm_rel(value: str \| os.PathLike[str]) -> str` |  |
| `_find_repo_root` | function | `_find_repo_root(start: Path \| None=None) -> Path` |  |
| `_override_bytes` | function | `_override_bytes(value: Any, repo_root: Path) -> bytes` |  |
| `_load_locked_inputs` | function | `_load_locked_inputs(repo_root: Path, input_overrides: Mapping[str \| os.PathLike[str], Any] \| None) -> tuple[dict[str, bytes], dict[str, Any], str, str, dict[str, str]]` |  |
| `_validate_formal_inventory` | function | `_validate_formal_inventory(repo_root: Path, inventory: bytes, blobs: Mapping[str, bytes]) -> dict[str, Any]` |  |
| `_validate_json_inputs` | function | `_validate_json_inputs(blobs: Mapping[str, bytes], plan: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_margin_record` | function | `_margin_record(draw_u64: int, threshold: float, comparator: str) -> dict[str, Any]` |  |
| `_validate_formation` | function | `_validate_formation(rows: list[dict[str, Any]], prereg: Mapping[str, Any]) -> tuple[dict[tuple[int, str], dict[str, Any]], list[dict[str, Any]], dict[str, Any]]` |  |
| `_candidate_projection` | function | `_candidate_projection(candidate: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_selection_projection` | function | `_selection_projection(candidate: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_settlement_purpose` | function | `_settlement_purpose(operation: str \| None) -> str \| None` |  |
| `_status_for` | function | `_status_for(operation: str \| None, random_vector: Mapping[str, int], thresholds: Mapping[str, float]) -> str` |  |
| `_validate_recall` | function | `_validate_recall(rows: list[dict[str, Any]], prereg: Mapping[str, Any], formation: Mapping[tuple[int, str], Mapping[str, Any]]) -> tuple[dict[tuple[int, int, str, str, str], dict[str, Any]], list[dict[str, Any]], dict[str, Any]]` |  |
| `_count_values` | function | `_count_values(values: Iterable[Any]) -> dict[str, int]` |  |
| `_candidate_differences` | function | `_candidate_differences(left: Sequence[Mapping[str, Any]], right: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` |  |
| `_endpoint_mask` | function | `_endpoint_mask(selection: bool, attempt: bool, status: bool) -> str` |  |
| `_build_pairs` | function | `_build_pairs(recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]], plan: Mapping[str, Any], fault_after_pairs: int \| None) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]` |  |
| `_funnel_counts` | function | `_funnel_counts(items: Iterable[Mapping[str, Any]]) -> dict[str, int]` |  |
| `_group_funnel` | function | `_group_funnel(pairs: Sequence[Mapping[str, Any]], fields: Sequence[str]) -> list[dict[str, Any]]` |  |
| `_mask_counts` | function | `_mask_counts(pairs: Iterable[Mapping[str, Any]]) -> dict[str, int]` |  |
| `_build_funnel` | function | `_build_funnel(pairs: Sequence[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_edge_summaries` | function | `_edge_summaries(pairs: Sequence[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_q_strata` | function | `_q_strata(pairs: Sequence[Mapping[str, Any]], recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]], plan: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_normalized_replay` | function | `_normalized_replay(pairs: Sequence[Mapping[str, Any]], q_strata: Sequence[Mapping[str, Any]], official: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_aggregate_ablation` | function | `_aggregate_ablation(records: Sequence[Mapping[str, Any]]) -> dict[str, int]` |  |
| `_stratum_loo` | function | `_stratum_loo(q_strata: Sequence[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_cutpoint_grid` | function | `_cutpoint_grid(draws_u64: Iterable[int], frozen: float) -> list[float]` |  |
| `_curve_context` | function | `_curve_context(points: Sequence[Mapping[str, Any]], frozen: float, signature_key: str) -> dict[str, Any]` |  |
| `_curve_context.<locals>.compact` | nested_function | `_curve_context.<locals>.compact(point: Mapping[str, Any] \| None) -> Any` |  |
| `_formation_admission_at` | function | `_formation_admission_at(formation: Mapping[tuple[int, str], Mapping[str, Any]], encode_threshold: float, fragment_threshold: float, horizon: int=4) -> list[int]` |  |
| `_formation_downstream` | function | `_formation_downstream(admitted_slots: set[int], pairs: Sequence[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_formation_curves` | function | `_formation_curves(formation: Mapping[tuple[int, str], Mapping[str, Any]], pairs: Sequence[Mapping[str, Any]], prereg: Mapping[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]` |  |
| `_status_at_axis` | function | `_status_at_axis(row: Mapping[str, Any], axis: str, threshold: float, frozen: Mapping[str, float]) -> str` |  |
| `_settlement_curves` | function | `_settlement_curves(recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]], pairs: Sequence[Mapping[str, Any]], prereg: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_matrix_identifiability` | function | `_matrix_identifiability(formation: Mapping[tuple[int, str], Mapping[str, Any]], recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]], pairs: Sequence[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_endpoint_collision_summary` | function | `_endpoint_collision_summary(endpoint_records: Sequence[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_explanations` | function | `_explanations(funnel: Mapping[str, Any], formation_summary: Mapping[str, Any], recall_summary: Mapping[str, Any], collision: Mapping[str, Any], gate_ablations: Mapping[str, Any], sensitivity: Mapping[str, Any], matrix: Mapping[str, Any], q_strata: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` |  |
| `_decision` | function | `_decision(explanations: Sequence[Mapping[str, Any]], matrix: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_section` | function | `_section(metadata: Mapping[str, Any], payload: Mapping[str, Any], evidence_class: str=POST_HOC) -> dict[str, Any]` |  |
| `_claim_trace` | function | `_claim_trace(metadata: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_atomic_publish` | function | `_atomic_publish(output_dir: Path, payloads: Mapping[str, bytes]) -> None` |  |
| `run_analysis` | function | `run_analysis(repo_root: str \| os.PathLike[str] \| Path \| None, output_dir: str \| os.PathLike[str] \| Path \| None, *, input_overrides: Mapping[str \| os.PathLike[str], Any] \| None=None, fault_after_pairs: int \| None=None) -> dict[str, Any]` |  |
| `_parser` | function | `_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
