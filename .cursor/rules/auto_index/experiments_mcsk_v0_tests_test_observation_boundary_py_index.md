# experiments/mcsk_v0/tests/test_observation_boundary.py 函数索引

> 确定性生成 | 总行数: 781 | 定义数: 26 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_event` | function | `_event(event_id: str, kind: str, *, actor: str \| None, parent_id: str, time: str, details: dict \| None=None, visible_to: list[str] \| None=None) -> dict` |  |
| `ObservationBoundaryTests` | class | `class ObservationBoundaryTests(unittest.TestCase)` |  |
| `ObservationBoundaryTests._confirmation` | method | `ObservationBoundaryTests._confirmation(arm: str, config: dict, *, conditions: dict \| None=None) -> dict` |  |
| `ObservationBoundaryTests.test_runtime_rejects_b_only_fixture_laundering_before_interpretation_and_memory` | method | `ObservationBoundaryTests.test_runtime_rejects_b_only_fixture_laundering_before_interpretation_and_memory(self) -> None` |  |
| `ObservationBoundaryTests.test_audit_rejects_complete_b_only_observation_interpretation_memory_chain` | method | `ObservationBoundaryTests.test_audit_rejects_complete_b_only_observation_interpretation_memory_chain(self) -> None` |  |
| `ObservationBoundaryTests.test_physical_sensory_sources_reject_unacquired_actor_parents` | method | `ObservationBoundaryTests.test_physical_sensory_sources_reject_unacquired_actor_parents(self) -> None` |  |
| `ObservationBoundaryTests.test_sensory_bridge_exceptions_require_exact_actor_delivery_time_and_visibility` | method | `ObservationBoundaryTests.test_sensory_bridge_exceptions_require_exact_actor_delivery_time_and_visibility(self) -> None` |  |
| `ObservationBoundaryTests.test_audit_independently_rejects_malformed_sensory_bridges` | method | `ObservationBoundaryTests.test_audit_independently_rejects_malformed_sensory_bridges(self) -> None` |  |
| `ObservationBoundaryTests.test_request_and_clue_delivery_bridges_remain_runtime_and_audit_valid` | method | `ObservationBoundaryTests.test_request_and_clue_delivery_bridges_remain_runtime_and_audit_valid(self) -> None` |  |
| `ObservationBoundaryTests.test_runtime_rejects_visible_occlusion_before_it_can_source_private_state` | method | `ObservationBoundaryTests.test_runtime_rejects_visible_occlusion_before_it_can_source_private_state(self) -> None` |  |
| `ObservationBoundaryTests.test_audit_rejects_visible_occlusion_interpretation_memory_chain` | method | `ObservationBoundaryTests.test_audit_rejects_visible_occlusion_interpretation_memory_chain(self) -> None` |  |
| `ObservationBoundaryTests.test_q_off_and_clue_off_occlusions_remain_invisible_and_valid` | method | `ObservationBoundaryTests.test_q_off_and_clue_off_occlusions_remain_invisible_and_valid(self) -> None` |  |
| `ObservationBoundaryTests.test_runtime_rejects_malformed_signal_receipt_and_noise` | method | `ObservationBoundaryTests.test_runtime_rejects_malformed_signal_receipt_and_noise(self) -> None` |  |
| `ObservationBoundaryTests.test_signal_attempt_receipt_and_noise_paths_remain_valid` | method | `ObservationBoundaryTests.test_signal_attempt_receipt_and_noise_paths_remain_valid(self) -> None` |  |
| `ObservationBoundaryTests.test_audit_independently_rejects_malformed_signal_receipt` | method | `ObservationBoundaryTests.test_audit_independently_rejects_malformed_signal_receipt(self) -> None` |  |
| `ObservationBoundaryTests.test_blocked_route_observation_cannot_be_actorless` | method | `ObservationBoundaryTests.test_blocked_route_observation_cannot_be_actorless(self) -> None` |  |
| `ObservationBoundaryTests.test_actorless_visible_physical_facts_require_exact_sources` | method | `ObservationBoundaryTests.test_actorless_visible_physical_facts_require_exact_sources(self) -> None` |  |
| `ObservationBoundaryTests.test_audit_independently_source_shapes_actorless_visible_physical_facts` | method | `ObservationBoundaryTests.test_audit_independently_source_shapes_actorless_visible_physical_facts(self) -> None` |  |
| `ObservationBoundaryTests.test_runtime_rejects_b_interpretation_before_a_memory_and_decision_laundering` | method | `ObservationBoundaryTests.test_runtime_rejects_b_interpretation_before_a_memory_and_decision_laundering(self) -> None` |  |
| `ObservationBoundaryTests.test_audit_rejects_full_b_interpretation_a_memory_decision_chain` | method | `ObservationBoundaryTests.test_audit_rejects_full_b_interpretation_a_memory_decision_chain(self) -> None` |  |
| `ObservationBoundaryTests.test_every_internal_kind_is_exactly_a_owned_and_invisible_at_runtime_and_audit` | method | `ObservationBoundaryTests.test_every_internal_kind_is_exactly_a_owned_and_invisible_at_runtime_and_audit(self) -> None` |  |
| `ObservationBoundaryTests.test_runtime_rejects_b_observation_visible_to_a_before_private_laundering` | method | `ObservationBoundaryTests.test_runtime_rejects_b_observation_visible_to_a_before_private_laundering(self) -> None` |  |
| `ObservationBoundaryTests.test_audit_rejects_full_b_observation_a_memory_candidate_chain` | method | `ObservationBoundaryTests.test_audit_rejects_full_b_observation_a_memory_candidate_chain(self) -> None` |  |
| `ObservationBoundaryTests.test_every_actor_owned_observation_is_visible_to_exactly_its_actor` | method | `ObservationBoundaryTests.test_every_actor_owned_observation_is_visible_to_exactly_its_actor(self) -> None` |  |
| `ObservationBoundaryTests.test_b_release_observation_remains_b_owned_and_valid` | method | `ObservationBoundaryTests.test_b_release_observation_remains_b_owned_and_valid(self) -> None` |  |
| `ObservationBoundaryTests.test_sensory_source_visible_to_other_cannot_feed_a_private_chain` | method | `ObservationBoundaryTests.test_sensory_source_visible_to_other_cannot_feed_a_private_chain(self) -> None` |  |
