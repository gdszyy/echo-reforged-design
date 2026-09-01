# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_coordination_fixture.py 函数索引

> 确定性生成 | 总行数: 572 | 定义数: 13 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `ResidentCoordinationFixture` | class | `class ResidentCoordinationFixture` |  |
| `ResidentCoordinationRoundEvidence` | class | `class ResidentCoordinationRoundEvidence` |  |
| `coordination_counterfactual_preregistration` | function | `coordination_counterfactual_preregistration() -> list[dict[str, str]]` |  |
| `_preregistration` | function | `_preregistration(*, mode: str, fixture_id: str, seed: int) -> dict[str, Any]` |  |
| `_relation_packs_for_mode` | function | `_relation_packs_for_mode(v10_config: dict[str, Any], *, mode: str) -> dict[str, dict[str, Any]]` |  |
| `_values_by_kind` | function | `_values_by_kind(v10_config: dict[str, Any], *, upstream_mode: str \| None=None) -> dict[str, dict[str, Any]]` |  |
| `create_resident_coordination_fixture` | function | `create_resident_coordination_fixture(*, mode: str=CALIBRATION_MODE, authorize_holdout: bool=False) -> ResidentCoordinationFixture` |  |
| `_latest_completed_action` | function | `_latest_completed_action(engine: EcosystemEngine, *, actor_id: str, tick: int) -> dict[str, Any]` |  |
| `_first_action_after_sequence` | function | `_first_action_after_sequence(engine: EcosystemEngine, *, actor_id: str, after_sequence: int, completed_only: bool, ordinary_only: bool=False) -> dict[str, Any] \| None` |  |
| `_coordination_carrier` | function | `_coordination_carrier(engine: EcosystemEngine) -> dict[str, Any]` |  |
| `_non_coordination_state_hash` | function | `_non_coordination_state_hash(engine: EcosystemEngine) -> str` |  |
| `record_four_resident_coordination_round` | function | `record_four_resident_coordination_round(engine: EcosystemEngine, *, round_index: int, proposal_id_prefix: str='proposal:four-resident-evidence', proposer_actor_id: str=TWO_ROUND_PROPOSER_ACTOR_ID, recipient_actor_ids: Sequence[str]=FOUR_RESIDENT_RECIPIENT_ACTOR_IDS, m7a_evidence_event_ids_by_actor: Mapping[str, Sequence[str]] \| None=None) -> ResidentCoordinationRoundEvidence` |  |
| `record_four_resident_two_round_evidence` | function | `record_four_resident_two_round_evidence(engine: EcosystemEngine, *, proposal_id_prefix: str='proposal:four-resident-evidence', proposer_actor_id: str=TWO_ROUND_PROPOSER_ACTOR_ID, recipient_actor_ids: Sequence[str]=FOUR_RESIDENT_RECIPIENT_ACTOR_IDS, m7a_evidence_event_ids_by_actor: Mapping[str, Sequence[str]] \| None=None) -> tuple[ResidentCoordinationRoundEvidence, ResidentCoordinationRoundEvidence]` |  |
