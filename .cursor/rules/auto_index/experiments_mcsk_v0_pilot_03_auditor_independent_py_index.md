# experiments/mcsk_v0_pilot_03/auditor/independent.py 函数索引

> 确定性生成 | 总行数: 5503 | 定义数: 112 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 3 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `AuditFailure` | class | `class AuditFailure(ValueError)` |  |
| `AuditFailure.__init__` | method | `AuditFailure.__init__(self, code: str, message: str, *, stage: str='structure', evidence: Any=None)` |  |
| `AuditFailure.as_dict` | method | `AuditFailure.as_dict(self) -> dict[str, Any]` |  |
| `AuditResult` | class | `class AuditResult` |  |
| `_reject_duplicate_pairs` | function | `_reject_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]` |  |
| `_reject_constant` | function | `_reject_constant(value: str) -> None` |  |
| `load_strict_json` | function | `load_strict_json(path: Path) -> dict[str, Any]` |  |
| `canonical_json` | function | `canonical_json(value: Any) -> str` |  |
| `sha256_json` | function | `sha256_json(value: Any) -> str` |  |
| `sha256_file` | function | `sha256_file(path: Path) -> str` |  |
| `sha256_uint64` | function | `sha256_uint64(*parts: Any) -> int` |  |
| `event_keyed_float` | function | `event_keyed_float(*parts: Any) -> float` |  |
| `derive_f_master` | function | `derive_f_master(slot: int) -> int` |  |
| `derive_r_master` | function | `derive_r_master(tape_index: int) -> int` |  |
| `f_random_conditions` | function | `f_random_conditions(slot: int) -> dict[str, float]` |  |
| `r_random_conditions` | function | `r_random_conditions(slot: int, tape_index: int, physical_block: str, competition_block: str) -> dict[str, float]` |  |
| `exact_formation_distribution_region` | function | `exact_formation_distribution_region() -> dict[str, Any]` |  |
| `exact_formation_distribution_region.<locals>.tuple_probability` | nested_function | `exact_formation_distribution_region.<locals>.tuple_probability(counts: tuple[int, int, int]) -> Fraction` |  |
| `exact_formation_distribution_region.<locals>.rational` | nested_function | `exact_formation_distribution_region.<locals>.rational(value: Fraction, *, probability: bool=False) -> dict[str, str]` |  |
| `random_scalar_certificate` | function | `random_scalar_certificate(parts: Sequence[Any]) -> dict[str, Any]` |  |
| `semantic_private_state` | function | `semantic_private_state(state: Any) -> dict[str, Any]` |  |
| `private_semantic_hash` | function | `private_semantic_hash(state: Any) -> str` |  |
| `first_difference` | function | `first_difference(left: Any, right: Any, path: str='$') -> dict[str, Any] \| None` |  |
| `_as_mapping` | function | `_as_mapping(value: Any, code: str, message: str, *, stage: str='structure') -> Mapping[str, Any]` |  |
| `_as_list` | function | `_as_list(value: Any, code: str, message: str, *, stage: str='structure') -> list[Any]` |  |
| `_expected_log_entries` | function | `_expected_log_entries() -> list[dict[str, str]]` |  |
| `_manifest_expected_entries` | function | `_manifest_expected_entries(manifest: Mapping[str, Any]) -> list[dict[str, str]]` |  |
| `_validate_propagation_acceptance_contract` | function | `_validate_propagation_acceptance_contract(manifest: Mapping[str, Any]) -> None` |  |
| `validate_manifest` | function | `validate_manifest(manifest: Mapping[str, Any]) -> None` |  |
| `_validate_manifest_random_matrix` | function | `_validate_manifest_random_matrix(manifest: Mapping[str, Any]) -> None` |  |
| `eligibility_allows` | function | `eligibility_allows(gate: str, eligibility: str, *, has_mem_only_f4: bool) -> bool` |  |
| `_event_rows` | function | `_event_rows(log: Mapping[str, Any]) -> list[Mapping[str, Any]]` |  |
| `_events_by_id` | function | `_events_by_id(events: Sequence[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]` |  |
| `_validate_elapsed_interval_sources` | function | `_validate_elapsed_interval_sources(events: Sequence[Mapping[str, Any]]) -> None` |  |
| `_formation_event` | function | `_formation_event(events: Sequence[Mapping[str, Any]], kind: str) -> Mapping[str, Any] \| None` |  |
| `_formation_state_item` | function | `_formation_state_item(state: Mapping[str, Any], collection: str) -> Mapping[str, Any] \| None` |  |
| `_formation_identity_projection` | function | `_formation_identity_projection(episode: Mapping[str, Any] \| None, fragment: Mapping[str, Any] \| None) -> dict[str, Any]` |  |
| `derive_formation` | function | `derive_formation(log: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_random_certificate_map` | function | `_random_certificate_map(log: Mapping[str, Any]) -> Mapping[str, Any]` |  |
| `_validate_scalar_certificate` | function | `_validate_scalar_certificate(name: str, certificate: Any, *, parts: Sequence[Any], scalar: float) -> None` |  |
| `validate_f_random_certificates` | function | `validate_f_random_certificates(log: Mapping[str, Any], slot: int) -> None` |  |
| `validate_r_random_certificates` | function | `validate_r_random_certificates(log: Mapping[str, Any], slot: int, tape_index: int, block: str, competition_block: str) -> None` |  |
| `_validate_component_history_certificate` | function | `_validate_component_history_certificate(log: Mapping[str, Any]) -> None` |  |
| `_private_state_ids` | function | `_private_state_ids(state: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]` |  |
| `_validate_private_state` | function | `_validate_private_state(state: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> None` |  |
| `_validate_r_private_continuity` | function | `_validate_r_private_continuity(start: Mapping[str, Any], end: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> None` |  |
| `_validate_knowledge_boundary` | function | `_validate_knowledge_boundary(log: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any]) -> None` |  |
| `_one_event` | function | `_one_event(events: Sequence[Mapping[str, Any]], *, kind: str, time: str \| None=None, details: Mapping[str, Any] \| None=None, code: str='CANDIDATE-SOURCE-EVENT') -> Mapping[str, Any]` |  |
| `_validate_exact_candidate_set` | function | `_validate_exact_candidate_set(log: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any], candidates: Sequence[Mapping[str, Any]]) -> None` | ⚠️ 巨型函数，见 @section 导航 |
| `_validate_candidates` | function | `_validate_candidates(log: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any]) -> None` |  |
| `_assert_execution_event` | function | `_assert_execution_event(row: Mapping[str, Any], *, time: str, kind: str, actor: Any, parents: Sequence[str], details: Mapping[str, Any], delta: Mapping[str, Any], visible: Sequence[str], provenance: str, authorized: bool, stage: str) -> None` |  |
| `_validate_execution_reconstruction` | function | `_validate_execution_reconstruction(log: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_replay_hard_account` | function | `_replay_hard_account(events: Sequence[Mapping[str, Any]], final: Mapping[str, Any]) -> None` |  |
| `_validate_hard_account` | function | `_validate_hard_account(log: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> None` |  |
| `_trajectory_core` | function | `_trajectory_core(log: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_trajectory_hash` | function | `_validate_trajectory_hash(log: Mapping[str, Any]) -> None` |  |
| `_derive_execution_stage` | function | `_derive_execution_stage(log: Mapping[str, Any]) -> str` |  |
| `_source_checkpoint_for_arm` | function | `_source_checkpoint_for_arm(*, arm: str, visible: Mapping[str, Any], hidden: Mapping[str, Any]) -> tuple[str, Mapping[str, Any] \| None, str]` |  |
| `derive_r_admission` | function | `derive_r_admission(log: Mapping[str, Any], formation: Mapping[str, Mapping[str, Any]], generator_hash: str) -> dict[str, Any]` |  |
| `_validate_recall_arm` | function | `_validate_recall_arm(log: Mapping[str, Any], formation_row: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `_validate_posthoc_overlay` | function | `_validate_posthoc_overlay(log: Mapping[str, Any]) -> None` |  |
| `_expected_continuation_time_kinds` | function | `_expected_continuation_time_kinds(log: Mapping[str, Any]) -> list[tuple[str, str]]` |  |
| `_validate_continuation_time_kinds` | function | `_validate_continuation_time_kinds(log: Mapping[str, Any], continuation: Sequence[Mapping[str, Any]]) -> None` |  |
| `_validate_continuation_prefix` | function | `_validate_continuation_prefix(log: Mapping[str, Any], events: Sequence[Mapping[str, Any]], admission: Mapping[str, Any], formation_row: Mapping[str, Any]) -> None` |  |
| `audit_entered_r` | function | `audit_entered_r(log: Mapping[str, Any], admission: Mapping[str, Any], formation_row: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_candidate_projection` | function | `_candidate_projection(log: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_selection_projection` | function | `_selection_projection(log: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_independently_reconstructed_selection` | function | `_independently_reconstructed_selection(log: Mapping[str, Any]) -> tuple[Mapping[str, Any], Mapping[str, Any]]` |  |
| `_ordinary_neutral_selection_source` | function | `_ordinary_neutral_selection_source(log: Mapping[str, Any], candidate: Mapping[str, Any]) -> Mapping[str, Any] \| None` |  |
| `_event_prefix_before_selection` | function | `_event_prefix_before_selection(log: Mapping[str, Any]) -> list[Mapping[str, Any]]` |  |
| `_event_prefix_through` | function | `_event_prefix_through(log: Mapping[str, Any], kind: str) -> list[Mapping[str, Any]]` |  |
| `_attempt_projection` | function | `_attempt_projection(log: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_settlement_projection` | function | `_settlement_projection(log: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_attempt_operation_projection` | function | `_attempt_operation_projection(log: Mapping[str, Any]) -> list[Any]` |  |
| `_settlement_status_projection` | function | `_settlement_status_projection(log: Mapping[str, Any]) -> list[Any]` |  |
| `_interpretation_projection` | function | `_interpretation_projection(log: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `_stage_differences` | function | `_stage_differences(left: Mapping[str, Any], right: Mapping[str, Any], *, formation_difference: Any=None, trace_difference: Any=None, recall_difference: Any=None) -> dict[str, Any]` |  |
| `_downstream_earliest_difference` | function | `_downstream_earliest_difference(contribution: Mapping[str, Any]) -> Mapping[str, Any] \| None` |  |
| `_pair_invariant_failure` | function | `_pair_invariant_failure(left: Mapping[str, Any], right: Mapping[str, Any], *, extra: Sequence[str]=()) -> dict[str, Any] \| None` |  |
| `_pair_base` | function | `_pair_base(comparison: str, left: Mapping[str, Any], right: Mapping[str, Any], admissions: Mapping[str, bool]) -> tuple[dict[str, Any], bool]` |  |
| `_require_t3_b_gap_source` | function | `_require_t3_b_gap_source(*, events: Sequence[Mapping[str, Any]], by_id: Mapping[str, Mapping[str, Any]], source: Mapping[str, Any], code: str) -> None` |  |
| `_require_vessel_b_frozen_through` | function | `_require_vessel_b_frozen_through(events: Sequence[Mapping[str, Any]], source: Mapping[str, Any]) -> None` |  |
| `_cue_events` | function | `_cue_events(log: Mapping[str, Any], cue_kind: str) -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]], list[Mapping[str, Any]]]` |  |
| `_t3_channel_inventory` | function | `_t3_channel_inventory(events: Sequence[Mapping[str, Any]]) -> dict[str, list[Mapping[str, Any]]]` |  |
| `_validate_t3_channel_inventory` | function | `_validate_t3_channel_inventory(log: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> dict[str, list[str]]` |  |
| `_g_fidelity_normalized_events` | function | `_g_fidelity_normalized_events(log: Mapping[str, Any]) -> list[dict[str, Any]]` |  |
| `compare_cf14g` | function | `compare_cf14g(high: Mapping[str, Any], low: Mapping[str, Any], admissions: Mapping[str, bool]) -> dict[str, Any]` |  |
| `compare_cf15r` | function | `compare_cf15r(cue: Mapping[str, Any], occ: Mapping[str, Any], admissions: Mapping[str, bool]) -> dict[str, Any]` |  |
| `compare_cf14q` | function | `compare_cf14q(on: Mapping[str, Any], off: Mapping[str, Any], admissions: Mapping[str, bool], *, cue_kind: str) -> dict[str, Any]` |  |
| `_formation_source_projection` | function | `_formation_source_projection(log: Mapping[str, Any]) -> dict[str, Any]` |  |
| `compare_cf14m` | function | `compare_cf14m(visible: Mapping[str, Any], hidden: Mapping[str, Any], admissions: Mapping[str, bool], *, cue_kind: str) -> dict[str, Any]` |  |
| `compare_cf14p` | function | `compare_cf14p(on: Mapping[str, Any], off: Mapping[str, Any], admissions: Mapping[str, bool]) -> dict[str, Any]` |  |
| `compare_label_edge` | function | `compare_label_edge(left: Mapping[str, Any], right: Mapping[str, Any], admissions: Mapping[str, bool], *, edge: str) -> dict[str, Any]` |  |
| `compare_all_r` | function | `compare_all_r(r_logs: Sequence[Mapping[str, Any]], admissions: Mapping[str, bool]) -> list[dict[str, Any]]` |  |
| `audit_negative_logs` | function | `audit_negative_logs(logs: Sequence[Mapping[str, Any]], negative_manifest: Mapping[str, Any] \| None=None) -> list[dict[str, Any]]` |  |
| `_verify_manifest_payload_hash` | function | `_verify_manifest_payload_hash(manifest: Mapping[str, Any]) -> None` |  |
| `_verify_declared_file_hashes` | function | `_verify_declared_file_hashes(manifest: Mapping[str, Any], repo_root: Path) -> dict[str, str]` |  |
| `_expected_comparison_entries` | function | `_expected_comparison_entries() -> list[dict[str, Any]]` |  |
| `_named_random_certificates` | function | `_named_random_certificates() -> dict[str, dict[str, Any]]` |  |
| `_named_unique_random_certificates` | function | `_named_unique_random_certificates() -> dict[str, dict[str, Any]]` |  |
| `_common_random_number_certificate` | function | `_common_random_number_certificate() -> dict[str, Any]` |  |
| `_verify_protocol_preregistration` | function | `_verify_protocol_preregistration(manifest: Mapping[str, Any], repo_root: Path, frozen_hashes: Mapping[str, str]) -> dict[str, Any]` |  |
| `_verify_v1_reuse_field_map` | function | `_verify_v1_reuse_field_map(pilot01_manifest: Mapping[str, Any]) -> None` |  |
| `_verify_prior_batches_baseline` | function | `_verify_prior_batches_baseline(manifest: Mapping[str, Any], repo_root: Path, frozen_hashes: Mapping[str, str]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_raw_files_exact` | function | `_raw_files_exact(experiment_root: Path, entries: Sequence[Mapping[str, str]]) -> None` |  |
| `_verify_batch_summaries` | function | `_verify_batch_summaries(experiment_root: Path, repo_root: Path, entries: Sequence[Mapping[str, str]], raw_hashes: Mapping[str, str]) -> dict[str, str]` |  |
| `_load_negative_manifest` | function | `_load_negative_manifest(manifest: Mapping[str, Any], repo_root: Path) -> Mapping[str, Any] \| None` |  |
| `_audit_f_log` | function | `_audit_f_log(log: Mapping[str, Any], generator_hash: str) -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `_aggregate_verdict` | function | `_aggregate_verdict(values: Iterable[str]) -> str` |  |
| `_verify_f_only_recovery_state` | function | `_verify_f_only_recovery_state(experiment_root: Path) -> None` |  |
| `audit_formation_archive` | function | `audit_formation_archive(*, manifest_path: Path, experiment_root: Path \| None=None, repo_root: Path \| None=None) -> dict[str, Any]` |  |
| `audit_archive` | function | `audit_archive(*, manifest_path: Path, experiment_root: Path \| None=None, repo_root: Path \| None=None) -> AuditResult` |  |
