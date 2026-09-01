# prototype/mcsk_game_ui/fixed_scene_v2/tests/test_owner_diagnostics_preview.py 函数索引

> 确定性生成 | 总行数: 498 | 定义数: 21 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `action_event` | function | `action_event(sequence: int, tick: int, signature: str, *, status: str='COMPLETED', reason: str='physical-preconditions-met') -> dict` |  |
| `OwnerDiagnosticClassifierTests` | class | `class OwnerDiagnosticClassifierTests(unittest.TestCase)` |  |
| `OwnerDiagnosticClassifierTests.assert_exact_alert` | method | `OwnerDiagnosticClassifierTests.assert_exact_alert(self, alert: dict, kind: str) -> None` |  |
| `OwnerDiagnosticClassifierTests.test_repeated_action_positive_and_nearby_negative` | method | `OwnerDiagnosticClassifierTests.test_repeated_action_positive_and_nearby_negative(self) -> None` |  |
| `OwnerDiagnosticClassifierTests.test_consecutive_failure_positive_boundary_and_nearby_negative` | method | `OwnerDiagnosticClassifierTests.test_consecutive_failure_positive_boundary_and_nearby_negative(self) -> None` |  |
| `OwnerDiagnosticClassifierTests._held_arguments` | method | `OwnerDiagnosticClassifierTests._held_arguments(self) -> dict` |  |
| `OwnerDiagnosticClassifierTests.test_held_resource_unused_positive_and_nearby_negative` | method | `OwnerDiagnosticClassifierTests.test_held_resource_unused_positive_and_nearby_negative(self) -> None` |  |
| `OwnerDiagnosticClassifierTests.test_missing_affordance_positive_and_nearby_negative` | method | `OwnerDiagnosticClassifierTests.test_missing_affordance_positive_and_nearby_negative(self) -> None` |  |
| `OwnerDiagnosticClassifierTests.test_urgent_goal_paused_positive_and_nearby_negative` | method | `OwnerDiagnosticClassifierTests.test_urgent_goal_paused_positive_and_nearby_negative(self) -> None` |  |
| `OwnerDiagnosticClassifierTests.test_ledger_imbalance_positive_and_nearby_negative` | method | `OwnerDiagnosticClassifierTests.test_ledger_imbalance_positive_and_nearby_negative(self) -> None` |  |
| `OwnerDiagnosticClassifierTests.test_death_chain_positive_and_nearby_negative` | method | `OwnerDiagnosticClassifierTests.test_death_chain_positive_and_nearby_negative(self) -> None` |  |
| `OwnerDiagnosticPreviewArtifactTests` | class | `class OwnerDiagnosticPreviewArtifactTests(unittest.TestCase)` |  |
| `OwnerDiagnosticPreviewArtifactTests.setUpClass` | method | `OwnerDiagnosticPreviewArtifactTests.setUpClass(cls) -> None` |  |
| `OwnerDiagnosticPreviewArtifactTests.test_exact_v3_audit_only_schema_and_current_terminal` | method | `OwnerDiagnosticPreviewArtifactTests.test_exact_v3_audit_only_schema_and_current_terminal(self) -> None` |  |
| `OwnerDiagnosticPreviewArtifactTests.test_full_source_accounts_resources_and_zero_residual` | method | `OwnerDiagnosticPreviewArtifactTests.test_full_source_accounts_resources_and_zero_residual(self) -> None` |  |
| `OwnerDiagnosticPreviewArtifactTests.test_current_hydration_symptoms_and_m7a_repeat_fix_are_visible` | method | `OwnerDiagnosticPreviewArtifactTests.test_current_hydration_symptoms_and_m7a_repeat_fix_are_visible(self) -> None` |  |
| `OwnerDiagnosticPreviewArtifactTests.test_current_death_chains_are_exact_and_source_bound` | method | `OwnerDiagnosticPreviewArtifactTests.test_current_death_chains_are_exact_and_source_bound(self) -> None` |  |
| `OwnerDiagnosticPreviewArtifactTests.test_protected_static_and_live_three_view_contract_are_byte_frozen` | method | `OwnerDiagnosticPreviewArtifactTests.test_protected_static_and_live_three_view_contract_are_byte_frozen(self) -> None` |  |
| `OwnerDiagnosticPreviewArtifactTests.test_template_output_guards_refuse_protected_and_existing_preview` | method | `OwnerDiagnosticPreviewArtifactTests.test_template_output_guards_refuse_protected_and_existing_preview(self) -> None` |  |
| `OwnerDiagnosticPreviewArtifactTests.test_preview_is_audit_only_offline_and_has_responsive_hooks` | method | `OwnerDiagnosticPreviewArtifactTests.test_preview_is_audit_only_offline_and_has_responsive_hooks(self) -> None` |  |
| `OwnerDiagnosticPreviewArtifactTests.test_inline_javascript_syntax_and_diagnostic_dom_interaction` | method | `OwnerDiagnosticPreviewArtifactTests.test_inline_javascript_syntax_and_diagnostic_dom_interaction(self) -> None` |  |
