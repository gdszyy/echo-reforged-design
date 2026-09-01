# experiments/mcsk_v0_pilot_04_postmortem/auditor.py 函数索引

> 确定性生成 | 总行数: 2348 | 定义数: 76 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `AuditError` | class | `class AuditError(RuntimeError)` |  |
| `_expect` | function | `_expect(condition: bool, message: str) -> None` |  |
| `_sha256` | function | `_sha256(data: bytes) -> str` |  |
| `_canonical_bytes` | function | `_canonical_bytes(value: Any) -> bytes` |  |
| `_canonical_sha256` | function | `_canonical_sha256(value: Any) -> str` |  |
| `_reject_constant` | function | `_reject_constant(token: str) -> None` |  |
| `_object_no_duplicates` | function | `_object_no_duplicates(pairs: Sequence[tuple[str, Any]]) -> dict[str, Any]` |  |
| `_load_json_bytes` | function | `_load_json_bytes(data: bytes, label: str) -> Any` |  |
| `_assert_finite` | function | `_assert_finite(value: Any, label: str) -> None` |  |
| `_load_jsonl_bytes` | function | `_load_jsonl_bytes(data: bytes, label: str) -> list[dict[str, Any]]` |  |
| `_exact_keys` | function | `_exact_keys(value: Mapping[str, Any], keys: set[str], label: str) -> None` |  |
| `_require_object` | function | `_require_object(value: Any, label: str) -> dict[str, Any]` |  |
| `_require_list` | function | `_require_list(value: Any, label: str) -> list[Any]` |  |
| `_require_bool` | function | `_require_bool(value: Any, label: str) -> bool` |  |
| `_require_int` | function | `_require_int(value: Any, label: str, *, low: int \| None=None, high: int \| None=None) -> int` |  |
| `_relative_key` | function | `_relative_key(value: str \| os.PathLike[str]) -> str` |  |
| `_InputReader` | class | `class _InputReader` |  |
| `_InputReader.__init__` | method | `_InputReader.__init__(self, repo_root: Path, allowed_paths: Iterable[str], overrides: Mapping[str \| os.PathLike[str], Any] \| None) -> None` |  |
| `_InputReader.read` | method | `_InputReader.read(self, relative_path: str) -> bytes` |  |
| `_load_and_lock_plan` | function | `_load_and_lock_plan(repo_root: Path, plan_path: Path \| None) -> tuple[dict[str, Any], Path, bytes]` |  |
| `_lock_inputs` | function | `_lock_inputs(repo_root: Path, plan: Mapping[str, Any], input_overrides: Mapping[str \| os.PathLike[str], Any] \| None) -> tuple[_InputReader, dict[str, bytes], dict[str, str], str]` |  |
| `_parse_locked_json` | function | `_parse_locked_json(payloads: Mapping[str, bytes], suffix: str) -> dict[str, Any]` |  |
| `_validate_formal_inventory` | function | `_validate_formal_inventory(repo_root: Path, reader: _InputReader, payloads: Mapping[str, bytes], plan: Mapping[str, Any]) -> dict[str, str]` |  |
| `_validate_formal_ledgers` | function | `_validate_formal_ledgers(payloads: Mapping[str, bytes], formal_inventory: Mapping[str, str], plan: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]` |  |
| `_draw` | function | `_draw(u64: int) -> float` |  |
| `_validate_formation` | function | `_validate_formation(raw: bytes, prereg: Mapping[str, Any]) -> tuple[dict[tuple[int, str], dict[str, Any]], set[int], list[dict[str, Any]]]` |  |
| `_candidate_projection` | function | `_candidate_projection(candidate: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_selection_projection` | function | `_selection_projection(candidate: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_settlement_purpose` | function | `_settlement_purpose(operation: str \| None) -> str \| None` |  |
| `_settlement_status` | function | `_settlement_status(operation: str \| None, vector: Mapping[str, int], thresholds: Mapping[str, float]) -> str` |  |
| `_validate_recall` | function | `_validate_recall(raw: bytes, prereg: Mapping[str, Any], formation: Mapping[tuple[int, str], Mapping[str, Any]]) -> tuple[dict[tuple[int, int, str, str, str], dict[str, Any]], list[dict[str, Any]], dict[str, Any]]` |  |
| `_build_pairs` | function | `_build_pairs(recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]], prereg: Mapping[str, Any], plan: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_public_pairs` | function | `_public_pairs(pairs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` |  |
| `_reconstruct_q_strata` | function | `_reconstruct_q_strata(pairs: Sequence[Mapping[str, Any]], prereg: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_reconstruct_official_results` | function | `_reconstruct_official_results(pairs: Sequence[Mapping[str, Any]], q_strata: Sequence[Mapping[str, Any]], prereg: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_funnel_and_ablations` | function | `_funnel_and_ablations(pairs: Sequence[Mapping[str, Any]], q_strata: Sequence[Mapping[str, Any]]) -> tuple[dict[str, Any], dict[str, Any], dict[str, int]]` |  |
| `_complete_grid` | function | `_complete_grid(observed_u64: Iterable[int], frozen: float) -> list[float]` |  |
| `_admitted_slots_at` | function | `_admitted_slots_at(formation: Mapping[tuple[int, str], Mapping[str, Any]], encode_threshold: float, fragment_threshold: float, horizon: int) -> set[int]` |  |
| `_build_sensitivity` | function | `_build_sensitivity(formation: Mapping[tuple[int, str], Mapping[str, Any]], recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]], pairs: Sequence[Mapping[str, Any]], prereg: Mapping[str, Any], plan: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_matrix_identifiability` | function | `_matrix_identifiability(base: Mapping[str, Any], pairs: Sequence[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_explanation_assessments` | function | `_explanation_assessments(pairs: Sequence[Mapping[str, Any]], sensitivity: Mapping[str, Any], matrix: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_apply_decision_rules` | function | `_apply_decision_rules(explanations: Sequence[Mapping[str, Any]], matrix: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_artifact_metadata_expected` | function | `_artifact_metadata_expected(input_set_sha256: str) -> dict[str, Any]` |  |
| `_validate_common_metadata` | function | `_validate_common_metadata(value: Any, expected: Mapping[str, Any], label: str) -> None` |  |
| `_section_payload` | function | `_section_payload(section: Any, label: str) -> Any` |  |
| `_section_evidence_class` | function | `_section_evidence_class(section: Any) -> str \| None` |  |
| `_normalize_manifest_hash_keys` | function | `_normalize_manifest_hash_keys(value: Mapping[str, Any], label: str) -> dict[str, str]` |  |
| `_section_records` | function | `_section_records(section: Any, label: str, keys: Sequence[str]=('records', 'pairs', 'items')) -> list[Any] \| None` |  |
| `_section_digest` | function | `_section_digest(section: Any, names: Sequence[str]) -> str \| None` |  |
| `_extract_pair_projection` | function | `_extract_pair_projection(record: Mapping[str, Any], label: str) -> dict[str, Any]` |  |
| `_pair_core_projection` | function | `_pair_core_projection(record: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_pair_artifact` | function | `_validate_pair_artifact(section: Any, expected_pairs: Sequence[Mapping[str, Any]]) -> None` |  |
| `_compare_mapping_subset` | function | `_compare_mapping_subset(actual: Any, expected: Mapping[str, Any], label: str) -> None` |  |
| `_declared_count` | function | `_declared_count(value: Mapping[str, Any], names: Sequence[str]) -> int \| None` |  |
| `_record_key` | function | `_record_key(record: Mapping[str, Any], fields: Sequence[str], label: str) -> tuple[Any, ...]` |  |
| `_validate_input_integrity_section` | function | `_validate_input_integrity_section(section: Any, input_hashes: Mapping[str, str], formal_inventory: Mapping[str, str]) -> None` |  |
| `_validate_formation_section` | function | `_validate_formation_section(section: Any, expected_records: Sequence[Mapping[str, Any]]) -> None` |  |
| `_validate_recall_section` | function | `_validate_recall_section(section: Any, expected_records: Sequence[Mapping[str, Any]]) -> None` |  |
| `_validate_normalized_replay` | function | `_validate_normalized_replay(section: Any, *, formation_normalized: Sequence[Mapping[str, Any]], recall_normalized: Sequence[Mapping[str, Any]], public_pairs: Sequence[Mapping[str, Any]], q_strata: Sequence[Mapping[str, Any]], reconstructed_official: Mapping[str, Any]) -> None` |  |
| `_validate_funnel_section` | function | `_validate_funnel_section(section: Any, expected: Mapping[str, Any]) -> None` |  |
| `_validate_endpoint_section` | function | `_validate_endpoint_section(section: Any, expected_masks: Mapping[str, int], public_pairs: Sequence[Mapping[str, Any]]) -> None` |  |
| `_validate_ablation_section` | function | `_validate_ablation_section(section: Any, expected: Mapping[str, Any]) -> None` |  |
| `_point_cutpoint_hex` | function | `_point_cutpoint_hex(point: Mapping[str, Any], label: str) -> str \| int` |  |
| `_normalize_curve_points` | function | `_normalize_curve_points(points: Sequence[Any], label: str) -> list[dict[str, Any]]` |  |
| `_validate_sensitivity_section` | function | `_validate_sensitivity_section(section: Any, expected: Mapping[str, Any]) -> None` |  |
| `_validate_matrix_section` | function | `_validate_matrix_section(section: Any, expected: Mapping[str, Any]) -> None` |  |
| `_validate_explanations` | function | `_validate_explanations(section: Any, expected: Sequence[Mapping[str, Any]]) -> None` |  |
| `_decision_name` | function | `_decision_name(value: Any, label: str) -> str` |  |
| `_validate_decision` | function | `_validate_decision(value: Any, expected: Mapping[str, Any], label: str) -> None` |  |
| `_validate_unsupported_counterfactuals` | function | `_validate_unsupported_counterfactuals(value: Any, label: str='derived') -> None` |  |
| `_validate_claim_trace` | function | `_validate_claim_trace(claim_trace: Mapping[str, Any]) -> None` |  |
| `_validate_derived_artifacts` | function | `_validate_derived_artifacts(derived_dir: Path, plan: Mapping[str, Any], input_hashes: Mapping[str, str], formal_inventory: Mapping[str, str], input_set_sha256: str, formation_normalized: Sequence[Mapping[str, Any]], recall_normalized: Sequence[Mapping[str, Any]], public_pairs: Sequence[Mapping[str, Any]], q_strata: Sequence[Mapping[str, Any]], reconstructed_official: Mapping[str, Any], funnel: Mapping[str, Any], ablations: Mapping[str, Any], endpoint_masks: Mapping[str, int], sensitivity: Mapping[str, Any], matrix: Mapping[str, Any], explanations: Sequence[Mapping[str, Any]], decision: Mapping[str, Any]) -> dict[str, str]` |  |
| `_atomic_write_json` | function | `_atomic_write_json(path: Path, value: Mapping[str, Any]) -> None` |  |
| `audit` | function | `audit(repo_root: str \| os.PathLike[str], derived_dir: str \| os.PathLike[str], *, input_overrides: Mapping[str \| os.PathLike[str], Any] \| None=None, plan_path: str \| os.PathLike[str] \| None=None, output: str \| os.PathLike[str] \| None=None) -> dict[str, Any]` |  |
| `_build_parser` | function | `_build_parser() -> argparse.ArgumentParser` |  |
| `main` | function | `main(argv: Sequence[str] \| None=None) -> int` |  |
