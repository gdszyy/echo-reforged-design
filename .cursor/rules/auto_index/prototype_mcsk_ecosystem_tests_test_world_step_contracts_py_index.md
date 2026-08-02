# prototype/mcsk_ecosystem/tests/test_world_step_contracts.py 函数索引

> 确定性生成 | 总行数: 720 | 定义数: 28 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `selection` | function | `selection(actor_id: str) -> dict[str, object]` |  |
| `attempt` | function | `attempt(actor_id: str, *, admitted: bool, claims: list[dict[str, object]] \| None=None) -> tuple[dict[str, object], dict[str, object]]` |  |
| `result_for` | function | `result_for(attempt_event: dict[str, object]) -> dict[str, object]` |  |
| `resolution_bundle` | function | `resolution_bundle() -> tuple[dict[str, object], list[dict[str, object]], dict[str, object]]` |  |
| `shaped_resolver` | function | `shaped_resolver(time_event: dict[str, object], attempts: list[dict[str, object]], resolver: dict[str, object]) -> dict[str, object]` |  |
| `settlement` | function | `settlement(attempt_event: dict[str, object], resolver: dict[str, object]) -> dict[str, object]` |  |
| `pending_move` | function | `pending_move(*, progress: int=50, started_at: int=TICK, last_progress: int=TICK) -> dict[str, object]` |  |
| `movement_result` | function | `movement_result(*, completed: bool) -> dict[str, object]` |  |
| `movement_settlement` | function | `movement_settlement(*, completed: bool, operation: str='move') -> dict[str, object]` |  |
| `movement_fact` | function | `movement_fact(kind: str, payload: dict[str, object], *, actor_id: str='p001', location_id: str='settlement') -> dict[str, object]` |  |
| `WorldStepResolverContractTests` | class | `class WorldStepResolverContractTests(unittest.TestCase)` |  |
| `WorldStepResolverContractTests.test_complete_resolver_has_audit_role_and_exact_causal_batch` | method | `WorldStepResolverContractTests.test_complete_resolver_has_audit_role_and_exact_causal_batch(self) -> None` |  |
| `WorldStepResolverContractTests.test_resolver_rejects_wrong_phase_scope_or_system_actor` | method | `WorldStepResolverContractTests.test_resolver_rejects_wrong_phase_scope_or_system_actor(self) -> None` |  |
| `WorldStepResolverContractTests.test_resolver_rejects_extra_fields_and_missing_actor_attempt` | method | `WorldStepResolverContractTests.test_resolver_rejects_extra_fields_and_missing_actor_attempt(self) -> None` |  |
| `WorldStepResolverContractTests.test_resolver_rejects_wrong_attempt_order_result_or_context` | method | `WorldStepResolverContractTests.test_resolver_rejects_wrong_attempt_order_result_or_context(self) -> None` |  |
| `WorldStepAttemptContractTests` | class | `class WorldStepAttemptContractTests(unittest.TestCase)` |  |
| `WorldStepAttemptContractTests.test_attempt_extension_is_complete_and_binds_combined_feasibility` | method | `WorldStepAttemptContractTests.test_attempt_extension_is_complete_and_binds_combined_feasibility(self) -> None` |  |
| `WorldStepAttemptContractTests.test_claim_shape_is_strict_and_amount_is_positive_u64` | method | `WorldStepAttemptContractTests.test_claim_shape_is_strict_and_amount_is_positive_u64(self) -> None` |  |
| `WorldStepSettlementContractTests` | class | `class WorldStepSettlementContractTests(unittest.TestCase)` |  |
| `WorldStepSettlementContractTests.test_settlement_requires_and_matches_its_resolver` | method | `WorldStepSettlementContractTests.test_settlement_requires_and_matches_its_resolver(self) -> None` |  |
| `WorldStepSettlementContractTests.test_legacy_config_v1_golden_remains_byte_exact` | method | `WorldStepSettlementContractTests.test_legacy_config_v1_golden_remains_byte_exact(self) -> None` |  |
| `WorldStepMovementFactContractTests` | class | `class WorldStepMovementFactContractTests(unittest.TestCase)` |  |
| `WorldStepMovementFactContractTests.test_dynamic_primary_fact_keeps_legacy_and_splits_world_step_move` | method | `WorldStepMovementFactContractTests.test_dynamic_primary_fact_keeps_legacy_and_splits_world_step_move(self) -> None` |  |
| `WorldStepMovementFactContractTests.test_progress_and_arrival_bind_exact_movement_results` | method | `WorldStepMovementFactContractTests.test_progress_and_arrival_bind_exact_movement_results(self) -> None` |  |
| `WorldStepMovementFactContractTests.test_pause_is_a_non_mutating_fact_bound_to_any_settled_status` | method | `WorldStepMovementFactContractTests.test_pause_is_a_non_mutating_fact_bound_to_any_settled_status(self) -> None` |  |
| `WorldStepMovementFactContractTests.test_action_and_lifecycle_cancellation_share_one_strict_payload` | method | `WorldStepMovementFactContractTests.test_action_and_lifecycle_cancellation_share_one_strict_payload(self) -> None` |  |
| `WorldStepMovementFactContractTests.test_movement_fact_roles_and_parent_kinds_are_registered` | method | `WorldStepMovementFactContractTests.test_movement_fact_roles_and_parent_kinds_are_registered(self) -> None` |  |
| `WorldStepMovementFactContractTests.test_journal_and_audit_close_an_incomplete_move_as_progress` | method | `WorldStepMovementFactContractTests.test_journal_and_audit_close_an_incomplete_move_as_progress(self) -> None` |  |
