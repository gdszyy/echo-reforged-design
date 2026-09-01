# experiments/mcsk_v0_pilot_02/auditor/tests/test_independent.py 函数索引

> 确定性生成 | 总行数: 802 | 定义数: 70 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_event` | function | `_event(event_id: str, *, time: str, kind: str, actor=None, parents=None, details=None, visible=None, delta=None, provenance='physical', authorized=False)` |  |
| `_fixture` | function | `_fixture(event_id='E0001')` |  |
| `_t3_body_prefix` | function | `_t3_body_prefix(*, include_decoy=False)` |  |
| `StrictJsonTests` | class | `class StrictJsonTests(unittest.TestCase)` |  |
| `StrictJsonTests.test_duplicate_key_and_nonfinite_are_rejected` | method | `StrictJsonTests.test_duplicate_key_and_nonfinite_are_rejected(self) -> None` |  |
| `FrozenRandomTests` | class | `class FrozenRandomTests(unittest.TestCase)` |  |
| `FrozenRandomTests.test_master_derivation_uses_first_big_endian_sha64` | method | `FrozenRandomTests.test_master_derivation_uses_first_big_endian_sha64(self) -> None` |  |
| `FrozenRandomTests.test_explicit_gate_truth_table` | method | `FrozenRandomTests.test_explicit_gate_truth_table(self) -> None` |  |
| `FrozenRandomTests.test_exact_multinomial_region_is_at_least_95_percent` | method | `FrozenRandomTests.test_exact_multinomial_region_is_at_least_95_percent(self) -> None` |  |
| `FrozenRandomTests.test_pair_metadata_uses_exact_preregistered_edge_identity` | method | `FrozenRandomTests.test_pair_metadata_uses_exact_preregistered_edge_identity(self) -> None` |  |
| `FrozenRandomTests.test_no_formation_is_valid_evidence_but_inconclusive_mechanism` | method | `FrozenRandomTests.test_no_formation_is_valid_evidence_but_inconclusive_mechanism(self) -> None` |  |
| `FrozenRandomTests.test_formation_identity_projection_records_visible_hidden_and_absent_sources` | method | `FrozenRandomTests.test_formation_identity_projection_records_visible_hidden_and_absent_sources(self) -> None` |  |
| `FrozenRandomTests.test_hidden_control_layer_is_not_mislabeled_as_memory_mechanism_pass` | method | `FrozenRandomTests.test_hidden_control_layer_is_not_mislabeled_as_memory_mechanism_pass(self) -> None` |  |
| `FrozenRandomTests.test_comparison_failure_does_not_relabel_complete_archive` | method | `FrozenRandomTests.test_comparison_failure_does_not_relabel_complete_archive(self) -> None` |  |
| `FrozenRandomTests.test_earliest_limiting_point_is_not_mislabeled_as_failure` | method | `FrozenRandomTests.test_earliest_limiting_point_is_not_mislabeled_as_failure(self) -> None` |  |
| `PropagationCoverageTests` | class | `class PropagationCoverageTests(unittest.TestCase)` |  |
| `PropagationCoverageTests._rows` | method | `PropagationCoverageTests._rows(self, *, witness_strata=8, settlement=False, structural_fail=False)` |  |
| `PropagationCoverageTests._coverage` | method | `PropagationCoverageTests._coverage(self, **kwargs)` |  |
| `PropagationCoverageTests.test_all_downstream_zero_is_inconclusive` | method | `PropagationCoverageTests.test_all_downstream_zero_is_inconclusive(self) -> None` |  |
| `PropagationCoverageTests.test_seven_of_eight_strata_is_inconclusive` | method | `PropagationCoverageTests.test_seven_of_eight_strata_is_inconclusive(self) -> None` |  |
| `PropagationCoverageTests.test_all_eight_strata_is_pass_and_drives_mechanism` | method | `PropagationCoverageTests.test_all_eight_strata_is_pass_and_drives_mechanism(self) -> None` |  |
| `PropagationCoverageTests.test_failed_or_abandoned_settlement_status_can_be_witness` | method | `PropagationCoverageTests.test_failed_or_abandoned_settlement_status_can_be_witness(self) -> None` |  |
| `PropagationCoverageTests.test_downstream_witness_uses_attempt_operation_or_settlement_status_only` | method | `PropagationCoverageTests.test_downstream_witness_uses_attempt_operation_or_settlement_status_only(self) -> None` |  |
| `PropagationCoverageTests.test_structural_failure_forces_stratum_and_family_fail` | method | `PropagationCoverageTests.test_structural_failure_forces_stratum_and_family_fail(self) -> None` |  |
| `PropagationCoverageTests.test_duplicate_slot_and_missing_slot_is_structural_fail` | method | `PropagationCoverageTests.test_duplicate_slot_and_missing_slot_is_structural_fail(self) -> None` |  |
| `PropagationCoverageTests.test_generic_comparison_metadata_is_structural_fail` | method | `PropagationCoverageTests.test_generic_comparison_metadata_is_structural_fail(self) -> None` |  |
| `ManifestAcceptanceContractTests` | class | `class ManifestAcceptanceContractTests(unittest.TestCase)` |  |
| `ManifestAcceptanceContractTests._manifest` | method | `ManifestAcceptanceContractTests._manifest(self)` |  |
| `ManifestAcceptanceContractTests.test_exact_acceptance_v1_reuse_and_k5_contract_pass` | method | `ManifestAcceptanceContractTests.test_exact_acceptance_v1_reuse_and_k5_contract_pass(self) -> None` |  |
| `ManifestAcceptanceContractTests.test_each_adjacent_contract_drift_is_rejected` | method | `ManifestAcceptanceContractTests.test_each_adjacent_contract_drift_is_rejected(self) -> None` |  |
| `ManifestAcceptanceContractTests.test_v1_manifest_field_projection_and_mutation` | method | `ManifestAcceptanceContractTests.test_v1_manifest_field_projection_and_mutation(self) -> None` |  |
| `ManifestAcceptanceContractTests.test_final_report_requires_k5_non_r7_link_and_marker` | method | `ManifestAcceptanceContractTests.test_final_report_requires_k5_non_r7_link_and_marker(self) -> None` |  |
| `FormationOnlyCliTests` | class | `class FormationOnlyCliTests(unittest.TestCase)` |  |
| `FormationOnlyCliTests.test_empirical_inconclusive_keeps_zero_exit_when_archive_is_valid` | method | `FormationOnlyCliTests.test_empirical_inconclusive_keeps_zero_exit_when_archive_is_valid(self) -> None` |  |
| `FormationOnlyCliTests.test_empty_batch_and_freeze_recovery_remnants_are_rejected` | method | `FormationOnlyCliTests.test_empty_batch_and_freeze_recovery_remnants_are_rejected(self) -> None` |  |
| `ElapsedIntervalTests` | class | `class ElapsedIntervalTests(unittest.TestCase)` |  |
| `ElapsedIntervalTests._valid_events` | method | `ElapsedIntervalTests._valid_events(self)` |  |
| `ElapsedIntervalTests.test_exact_nonmutating_elapsed_chain_passes` | method | `ElapsedIntervalTests.test_exact_nonmutating_elapsed_chain_passes(self) -> None` |  |
| `ElapsedIntervalTests.test_body_gap_without_same_tick_interval_is_rejected` | method | `ElapsedIntervalTests.test_body_gap_without_same_tick_interval_is_rejected(self) -> None` |  |
| `CueBoundaryTests` | class | `class CueBoundaryTests(unittest.TestCase)` |  |
| `CueBoundaryTests.test_t0_local_observation_is_not_counted_as_t3_clue` | method | `CueBoundaryTests.test_t0_local_observation_is_not_counted_as_t3_clue(self) -> None` |  |
| `CueBoundaryTests.test_request_requires_exact_t3_physical_signal_parent` | method | `CueBoundaryTests.test_request_requires_exact_t3_physical_signal_parent(self) -> None` |  |
| `CueBoundaryTests.test_clue_rejects_vessel_mutation_in_source_prefix` | method | `CueBoundaryTests.test_clue_rejects_vessel_mutation_in_source_prefix(self) -> None` |  |
| `FrozenLedgerTests` | class | `class FrozenLedgerTests(unittest.TestCase)` |  |
| `FrozenLedgerTests.test_initial_fixture_is_not_self_reported` | method | `FrozenLedgerTests.test_initial_fixture_is_not_self_reported(self) -> None` |  |
| `ChannelPurityTests` | class | `class ChannelPurityTests(unittest.TestCase)` |  |
| `ChannelPurityTests._recall_fixture` | method | `ChannelPurityTests._recall_fixture(self)` |  |
| `ChannelPurityTests.test_exact_generic_cf15_chain_passes_and_social_flag_fails` | method | `ChannelPurityTests.test_exact_generic_cf15_chain_passes_and_social_flag_fails(self) -> None` |  |
| `ChannelPurityTests.test_recall_rejects_cross_request_at_t3_substep` | method | `ChannelPurityTests.test_recall_rejects_cross_request_at_t3_substep(self) -> None` |  |
| `ChannelPurityTests.test_none_channel_rejects_current_clue_source` | method | `ChannelPurityTests.test_none_channel_rejects_current_clue_source(self) -> None` |  |
| `LayeredOutcomeTests` | class | `class LayeredOutcomeTests(unittest.TestCase)` |  |
| `LayeredOutcomeTests.test_formation_and_recall_are_independent_from_candidate_classification` | method | `LayeredOutcomeTests.test_formation_and_recall_are_independent_from_candidate_classification(self) -> None` |  |
| `LayeredOutcomeTests.test_real_derived_mem_only_checkpoint_drives_cf15_recall_layers` | method | `LayeredOutcomeTests.test_real_derived_mem_only_checkpoint_drives_cf15_recall_layers(self) -> None` |  |
| `LayeredOutcomeTests.test_entered_hidden_reference_checkpoint_uses_actual_start_state` | method | `LayeredOutcomeTests.test_entered_hidden_reference_checkpoint_uses_actual_start_state(self) -> None` |  |
| `LayeredOutcomeTests.test_candidate_ledger_stage_counts_and_order_are_deterministic` | method | `LayeredOutcomeTests.test_candidate_ledger_stage_counts_and_order_are_deterministic(self) -> None` |  |
| `CandidateSelectionTests` | class | `class CandidateSelectionTests(unittest.TestCase)` |  |
| `CandidateSelectionTests._fixture` | method | `CandidateSelectionTests._fixture(self)` |  |
| `CandidateSelectionTests.test_selection_is_rebuilt_from_draw_then_signature` | method | `CandidateSelectionTests.test_selection_is_rebuilt_from_draw_then_signature(self) -> None` |  |
| `ExecutionReconstructionTests` | class | `class ExecutionReconstructionTests(unittest.TestCase)` |  |
| `ExecutionReconstructionTests._alternative_fixture` | method | `ExecutionReconstructionTests._alternative_fixture(self)` |  |
| `ExecutionReconstructionTests.test_exact_alternative_branch_passes` | method | `ExecutionReconstructionTests.test_exact_alternative_branch_passes(self) -> None` |  |
| `ExecutionReconstructionTests.test_downstream_self_reports_cannot_be_rewritten` | method | `ExecutionReconstructionTests.test_downstream_self_reports_cannot_be_rewritten(self) -> None` |  |
| `ContinuationClosureTests` | class | `class ContinuationClosureTests(unittest.TestCase)` |  |
| `ContinuationClosureTests._continuation` | method | `ContinuationClosureTests._continuation(self)` |  |
| `ContinuationClosureTests.test_extra_registered_observation_and_incident_are_rejected` | method | `ContinuationClosureTests.test_extra_registered_observation_and_incident_are_rejected(self) -> None` |  |
| `ContinuationClosureTests.test_pair_prefix_projection_exposes_one_arm_insertion` | method | `ContinuationClosureTests.test_pair_prefix_projection_exposes_one_arm_insertion(self) -> None` |  |
| `NegativeGateTests` | class | `class NegativeGateTests(unittest.TestCase)` |  |
| `NegativeGateTests.test_all_18_structured_injections_are_reconstructed` | method | `NegativeGateTests.test_all_18_structured_injections_are_reconstructed(self) -> None` |  |
| `ImportIsolationTests` | class | `class ImportIsolationTests(unittest.TestCase)` |  |
| `ImportIsolationTests.test_auditor_has_no_runtime_import` | method | `ImportIsolationTests.test_auditor_has_no_runtime_import(self) -> None` |  |
