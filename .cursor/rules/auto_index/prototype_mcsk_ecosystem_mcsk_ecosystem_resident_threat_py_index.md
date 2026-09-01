# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_threat.py 函数索引

> 确定性生成 | 总行数: 638 | 定义数: 25 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_string` | function | `_string(value: Any, label: str) -> str` |  |
| `_integer` | function | `_integer(value: Any, label: str) -> int` |  |
| `_u64` | function | `_u64(value: Any, label: str) -> int` |  |
| `_strings` | function | `_strings(value: Any, label: str, *, allow_empty: bool=False) -> list[str]` |  |
| `_validate_preregistration` | function | `_validate_preregistration(value: Mapping[str, Any]) -> None` |  |
| `_validate_pack_values` | function | `_validate_pack_values(kind: str, values: Mapping[str, Any]) -> None` |  |
| `build_resident_threat_parameter_pack` | function | `build_resident_threat_parameter_pack(*, pack_kind: str, pack_id: str, pack_version: str, owner: str, status: str, source: str, preregistration: Mapping[str, Any], values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `pack_ref` | function | `pack_ref(pack: Mapping[str, Any]) -> dict[str, str]` |  |
| `resolve_resident_threat_packs` | function | `resolve_resident_threat_packs(contract: Mapping[str, Any]) -> dict[str, dict[str, Any]]` |  |
| `validate_resident_threat_contract` | function | `validate_resident_threat_contract(contract: Mapping[str, Any], *, config_seed: int) -> None` |  |
| `build_resident_threat_contract` | function | `build_resident_threat_contract(*, registries: Mapping[str, Sequence[Mapping[str, Any]]], execution: Mapping[str, Any], config_seed: int) -> dict[str, Any]` |  |
| `initial_threat_actor_state` | function | `initial_threat_actor_state() -> dict[str, Any]` |  |
| `build_threat_intent` | function | `build_threat_intent(*, intent_id: str, issuer_actor_id: str, target_actor_id: str, wording_token: str, demand_kind: str, resource: str, amount_u64: int, capability_object_id: str \| None) -> dict[str, Any]` |  |
| `encode_threat_trace` | function | `encode_threat_trace(intent: Mapping[str, Any], *, capability_visible: bool) -> list[str]` |  |
| `parse_threat_trace` | function | `parse_threat_trace(tokens: Sequence[str]) -> dict[str, Any] \| None` |  |
| `build_threat_interpretation` | function | `build_threat_interpretation(*, interpretation_id: str, target_actor_id: str, issuer_actor_id: str, signal_event_id: str, trace: Mapping[str, Any]) -> dict[str, Any]` |  |
| `resolve_contact` | function | `resolve_contact(*, seed: int, tick: int, attacker_actor_id: str, target_actor_id: str, action_event_id: str, intent_id: str, contact_pack: Mapping[str, Any], forced_outcome: str \| None=None) -> dict[str, Any]` |  |
| `build_threat_observation` | function | `build_threat_observation(*, observation_id: str, owner_actor_id: str, subject_actor_id: str, source_event_id: str, root_source_id: str, observed_outcome: str) -> dict[str, Any]` |  |
| `build_threat_attribution` | function | `build_threat_attribution(*, attribution_id: str, owner_actor_id: str, target_actor_id: str, source_event_id: str, root_source_id: str, dimension: str, outcome_key: str, attribution_pack: Mapping[str, Any]) -> dict[str, Any]` |  |
| `apply_threat_delta` | function | `apply_threat_delta(*, before_estimate_i64: int, attribution: Mapping[str, Any], attribution_pack: Mapping[str, Any]) -> dict[str, Any]` |  |
| `decay_threat_estimate` | function | `decay_threat_estimate(*, before_estimate_i64: int, attribution_pack: Mapping[str, Any]) -> int` |  |
| `build_threat_read_projection` | function | `build_threat_read_projection(*, state: Mapping[str, Any], audience_actor_id: str, presentation_profile: str='abstract-minimal') -> dict[str, Any]` |  |
| `validate_resident_threat_event` | function | `validate_resident_threat_event(kind: str, payload: Mapping[str, Any]) -> None` |  |
| `deterministic_option_order` | function | `deterministic_option_order(*, seed: int, actor_id: str, signal_event_id: str) -> list[str]` |  |
