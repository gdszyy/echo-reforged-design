# prototype/mcsk_ecosystem/tests/test_live_session.py 函数索引

> 确定性生成 | 总行数: 536 | 定义数: 26 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_Clock` | class | `class _Clock` |  |
| `_Clock.__init__` | method | `_Clock.__init__(self) -> None` |  |
| `_Clock.__call__` | method | `_Clock.__call__(self) -> float` |  |
| `LiveMiningWorldServiceTests` | class | `class LiveMiningWorldServiceTests(unittest.TestCase)` |  |
| `LiveMiningWorldServiceTests.create` | method | `LiveMiningWorldServiceTests.create(self, service: LiveMiningWorldService, request_id: str='create-1')` |  |
| `LiveMiningWorldServiceTests.commitment` | method | `LiveMiningWorldServiceTests.commitment(envelope)` |  |
| `LiveMiningWorldServiceTests.test_factory_preserves_frozen_surface_and_creates_real_step_zero` | method | `LiveMiningWorldServiceTests.test_factory_preserves_frozen_surface_and_creates_real_step_zero(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_create_retry_is_exact_and_distinct_requests_are_isolated` | method | `LiveMiningWorldServiceTests.test_create_retry_is_exact_and_distinct_requests_are_isolated(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_wait_advances_once_and_only_player_uses_live_override` | method | `LiveMiningWorldServiceTests.test_wait_advances_once_and_only_player_uses_live_override(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_move_is_authoritative_and_live_reads_are_read_only` | method | `LiveMiningWorldServiceTests.test_move_is_authoritative_and_live_reads_are_read_only(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_invalid_move_and_stale_expected_step_fail_without_progress` | method | `LiveMiningWorldServiceTests.test_invalid_move_and_stale_expected_step_fail_without_progress(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_step_retry_is_exact_and_request_id_reuse_conflicts` | method | `LiveMiningWorldServiceTests.test_step_retry_is_exact_and_request_id_reuse_conflicts(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_six_live_waits_cross_frozen_step_four_with_new_authoritative_heads` | method | `LiveMiningWorldServiceTests.test_six_live_waits_cross_frozen_step_four_with_new_authoritative_heads(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_concurrent_same_request_advances_once` | method | `LiveMiningWorldServiceTests.test_concurrent_same_request_advances_once(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_concurrent_same_request_advances_once.<locals>.call` | nested_function | `LiveMiningWorldServiceTests.test_concurrent_same_request_advances_once.<locals>.call() -> None` |  |
| `LiveMiningWorldServiceTests.test_concurrent_distinct_requests_admit_one_expected_head` | method | `LiveMiningWorldServiceTests.test_concurrent_distinct_requests_admit_one_expected_head(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_concurrent_distinct_requests_admit_one_expected_head.<locals>.call` | nested_function | `LiveMiningWorldServiceTests.test_concurrent_distinct_requests_admit_one_expected_head.<locals>.call(request_id: str) -> None` |  |
| `LiveMiningWorldServiceTests.test_registry_capacity_and_idle_expiry_are_bounded_without_timer` | method | `LiveMiningWorldServiceTests.test_registry_capacity_and_idle_expiry_are_bounded_without_timer(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_public_style_lru_eviction_prevents_a_stable_capacity_wedge` | method | `LiveMiningWorldServiceTests.test_public_style_lru_eviction_prevents_a_stable_capacity_wedge(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_rate_limit_and_world_step_cap_bound_a_live_session` | method | `LiveMiningWorldServiceTests.test_rate_limit_and_world_step_cap_bound_a_live_session(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_unexpected_step_failure_faults_session_but_semantic_rejection_does_not` | method | `LiveMiningWorldServiceTests.test_unexpected_step_failure_faults_session_but_semantic_rejection_does_not(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_post_advance_projection_failure_keeps_pre_step_last_good_envelope` | method | `LiveMiningWorldServiceTests.test_post_advance_projection_failure_keeps_pre_step_last_good_envelope(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_receipt_copy_failure_faults_with_pre_step_last_good` | method | `LiveMiningWorldServiceTests.test_receipt_copy_failure_faults_with_pre_step_last_good(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_receipt_copy_failure_faults_with_pre_step_last_good.<locals>.fail_receipt_copy` | nested_function | `LiveMiningWorldServiceTests.test_receipt_copy_failure_faults_with_pre_step_last_good.<locals>.fail_receipt_copy(value)` |  |
| `LiveMiningWorldServiceTests.test_outbound_copy_failure_faults_but_cached_retry_is_exact` | method | `LiveMiningWorldServiceTests.test_outbound_copy_failure_faults_but_cached_retry_is_exact(self) -> None` |  |
| `LiveMiningWorldServiceTests.test_outbound_copy_failure_faults_but_cached_retry_is_exact.<locals>.fail_outbound_copy` | nested_function | `LiveMiningWorldServiceTests.test_outbound_copy_failure_faults_but_cached_retry_is_exact.<locals>.fail_outbound_copy(value)` |  |
