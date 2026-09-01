# prototype/mcsk_ecosystem/mcsk_ecosystem/live_mine_world.py 函数索引

> 确定性生成 | 总行数: 630 | 定义数: 27 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_candidate` | function | `_candidate(*, signature: str, primitive: str, operation_intent: str, local_change: str, expected_observable: str) -> dict[str, Any]` |  |
| `_require_live_engine` | function | `_require_live_engine(engine: Any) -> EcosystemEngine` |  |
| `_require_player_eligible_next_step` | function | `_require_player_eligible_next_step(engine: EcosystemEngine) -> Mapping[str, Any]` |  |
| `LivePlayerIntentDriver` | class | `class LivePlayerIntentDriver` |  |
| `LivePlayerIntentDriver.__init__` | method | `LivePlayerIntentDriver.__init__(self) -> None` |  |
| `LivePlayerIntentDriver.player_actor_id` | method | `LivePlayerIntentDriver.player_actor_id(self) -> str` |  |
| `LivePlayerIntentDriver.is_armed` | method | `LivePlayerIntentDriver.is_armed(self) -> bool` |  |
| `LivePlayerIntentDriver.armed_world_step` | method | `LivePlayerIntentDriver.armed_world_step(self) -> int \| None` |  |
| `LivePlayerIntentDriver.arm` | method | `LivePlayerIntentDriver.arm(self, *, world_step: int, directive: IntentDirective) -> None` |  |
| `LivePlayerIntentDriver.clear` | method | `LivePlayerIntentDriver.clear(self) -> None` |  |
| `LivePlayerIntentDriver.intent_for` | method | `LivePlayerIntentDriver.intent_for(self, *, actor_id: str, public_world_projection: Mapping[str, Any]) -> IntentDirective \| None` |  |
| `create_live_mine_world_intent_driver` | function | `create_live_mine_world_intent_driver() -> LivePlayerIntentDriver` |  |
| `build_live_mine_world_config` | function | `build_live_mine_world_config() -> dict[str, Any]` |  |
| `create_live_mine_world_engine` | function | `create_live_mine_world_engine() -> EcosystemEngine` |  |
| `build_live_player_intent_directive` | function | `build_live_player_intent_directive(engine: EcosystemEngine, intent: Mapping[str, Any]) -> IntentDirective` |  |
| `arm_live_player_intent` | function | `arm_live_player_intent(engine: EcosystemEngine, intent: Mapping[str, Any]) -> IntentDirective` |  |
| `advance_live_mine_world` | function | `advance_live_mine_world(engine: EcosystemEngine, intent: Mapping[str, Any]) -> dict[str, Any]` |  |
| `ResidentAgencyPlayerChoiceDriver` | class | `class ResidentAgencyPlayerChoiceDriver` |  |
| `ResidentAgencyPlayerChoiceDriver.__init__` | method | `ResidentAgencyPlayerChoiceDriver.__init__(self) -> None` |  |
| `ResidentAgencyPlayerChoiceDriver.is_armed` | method | `ResidentAgencyPlayerChoiceDriver.is_armed(self) -> bool` |  |
| `ResidentAgencyPlayerChoiceDriver.arm` | method | `ResidentAgencyPlayerChoiceDriver.arm(self, *, world_step: int, intent: Mapping[str, Any]) -> None` |  |
| `ResidentAgencyPlayerChoiceDriver.clear` | method | `ResidentAgencyPlayerChoiceDriver.clear(self) -> None` |  |
| `ResidentAgencyPlayerChoiceDriver.choice_for` | method | `ResidentAgencyPlayerChoiceDriver.choice_for(self, *, actor_id: str, public_world_projection: Mapping[str, Any], candidate_options: Sequence[Mapping[str, Any]]) -> CandidateChoiceDirective \| None` |  |
| `_require_resident_agency_live_engine` | function | `_require_resident_agency_live_engine(engine: Any) -> EcosystemEngine` |  |
| `_preflight_resident_agency_player_intent` | function | `_preflight_resident_agency_player_intent(engine: EcosystemEngine, intent: Mapping[str, Any]) -> None` |  |
| `create_resident_agency_live_engine` | function | `create_resident_agency_live_engine(*, mode: str=CALIBRATION_MODE, authorize_holdout: bool=False) -> EcosystemEngine` |  |
| `advance_resident_agency_live_world` | function | `advance_resident_agency_live_world(engine: EcosystemEngine, intent: Mapping[str, Any]) -> dict[str, Any]` |  |
