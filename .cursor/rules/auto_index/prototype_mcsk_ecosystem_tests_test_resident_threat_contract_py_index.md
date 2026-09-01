# prototype/mcsk_ecosystem/tests/test_resident_threat_contract.py 函数索引

> 确定性生成 | 总行数: 637 | 定义数: 15 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_events` | function | `_events(engine: EcosystemEngine, kind: str) -> list[dict]` |  |
| `_m7a_transfers` | function | `_m7a_transfers(engine: EcosystemEngine) -> list[dict]` |  |
| `_resource_total` | function | `_resource_total(state: dict, resource: str) -> int` |  |
| `_advance_until` | function | `_advance_until(engine: EcosystemEngine, predicate, *, maximum_steps: int=8) -> None` |  |
| `ResidentThreatContractTests` | class | `class ResidentThreatContractTests(unittest.TestCase)` |  |
| `ResidentThreatContractTests.setUpClass` | method | `ResidentThreatContractTests.setUpClass(cls) -> None` |  |
| `ResidentThreatContractTests.test_v11_v9_and_separate_calibration_holdout_packs_are_fail_closed` | method | `ResidentThreatContractTests.test_v11_v9_and_separate_calibration_holdout_packs_are_fail_closed(self) -> None` |  |
| `ResidentThreatContractTests.test_same_wording_capability_visibility_changes_only_private_interpretation` | method | `ResidentThreatContractTests.test_same_wording_capability_visibility_changes_only_private_interpretation(self) -> None` |  |
| `ResidentThreatContractTests.test_private_options_and_observed_history_do_not_leak_to_remote_actor` | method | `ResidentThreatContractTests.test_private_options_and_observed_history_do_not_leak_to_remote_actor(self) -> None` |  |
| `ResidentThreatContractTests.test_flee_candidate_and_evaded_contact_have_zero_body_resource_effect` | method | `ResidentThreatContractTests.test_flee_candidate_and_evaded_contact_have_zero_body_resource_effect(self) -> None` |  |
| `ResidentThreatContractTests.test_hit_body_exposure_and_later_seizure_are_separate_and_conserving` | method | `ResidentThreatContractTests.test_hit_body_exposure_and_later_seizure_are_separate_and_conserving(self) -> None` |  |
| `ResidentThreatContractTests.test_injury_recovers_only_after_settled_rest_and_basic_care` | method | `ResidentThreatContractTests.test_injury_recovers_only_after_settled_rest_and_basic_care(self) -> None` |  |
| `ResidentThreatContractTests.test_coerced_compliance_transfers_resource_without_recognition` | method | `ResidentThreatContractTests.test_coerced_compliance_transfers_resource_without_recognition(self) -> None` |  |
| `ResidentThreatContractTests.test_replay_and_display_profile_do_not_change_state_or_next_trajectory` | method | `ResidentThreatContractTests.test_replay_and_display_profile_do_not_change_state_or_next_trajectory(self) -> None` |  |
| `ResidentThreatContractTests.test_observation_attribution_chain_is_private_and_source_bound` | method | `ResidentThreatContractTests.test_observation_attribution_chain_is_private_and_source_bound(self) -> None` |  |
