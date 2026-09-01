# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_relation.py 函数索引

> 确定性生成 | 总行数: 1471 | 定义数: 27 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_non_empty_string` | function | `_non_empty_string(value: Any, label: str) -> str` |  |
| `_integer` | function | `_integer(value: Any, label: str) -> int` |  |
| `_u64` | function | `_u64(value: Any, label: str) -> int` |  |
| `_unique_strings` | function | `_unique_strings(value: Any, label: str, *, allow_empty: bool=False) -> list[str]` |  |
| `_validate_preregistration` | function | `_validate_preregistration(value: Mapping[str, Any]) -> None` |  |
| `_validate_pack_values` | function | `_validate_pack_values(pack_kind: str, values: Mapping[str, Any]) -> None` |  |
| `build_resident_relation_parameter_pack` | function | `build_resident_relation_parameter_pack(*, pack_kind: str, pack_id: str, pack_version: str, owner: str, status: str, source: str, preregistration: Mapping[str, Any], values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `pack_ref` | function | `pack_ref(pack: Mapping[str, Any]) -> dict[str, str]` |  |
| `_resolve_pack` | function | `_resolve_pack(contract: Mapping[str, Any], pack_kind: str) -> dict[str, Any]` |  |
| `resolve_resident_relation_packs` | function | `resolve_resident_relation_packs(contract: Mapping[str, Any]) -> dict[str, dict[str, Any]]` |  |
| `validate_resident_relation_contract` | function | `validate_resident_relation_contract(contract: Mapping[str, Any], *, config_seed: int) -> None` |  |
| `build_resident_relation_contract` | function | `build_resident_relation_contract(*, registries: Mapping[str, Sequence[Mapping[str, Any]]], execution: Mapping[str, Any], config_seed: int) -> dict[str, Any]` |  |
| `initial_relation_actor_state` | function | `initial_relation_actor_state() -> dict[str, Any]` |  |
| `validate_relation_source` | function | `validate_relation_source(value: Mapping[str, Any]) -> dict[str, Any]` |  |
| `build_relation_source` | function | `build_relation_source(*, source_id: str, owner_actor_id: str, target_actor_id: str, stage: str, root_source_id: str, evidence_event_ids: Sequence[str], observed_outcome: str, domain: str, payload: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_relation_attribution` | function | `validate_relation_attribution(value: Mapping[str, Any]) -> dict[str, Any]` |  |
| `build_relation_attribution` | function | `build_relation_attribution(*, attribution_id: str, owner_actor_id: str, target_actor_id: str, dimension: str, domain: str \| None, interpretation: str, source_event_id: str, root_source_id: str, delta_i64: int, strength_u64: int) -> dict[str, Any]` |  |
| `relation_component_key` | function | `relation_component_key(dimension: str, domain: str \| None) -> str` |  |
| `apply_relation_delta` | function | `apply_relation_delta(*, before_estimate_i64: int, attribution: Mapping[str, Any], evidence_pack: Mapping[str, Any], lifecycle_pack: Mapping[str, Any], prior_root_source_ids: Sequence[str]) -> dict[str, Any]` |  |
| `decay_relation_estimate` | function | `decay_relation_estimate(*, before_estimate_i64: int, lifecycle_pack: Mapping[str, Any]) -> int` |  |
| `build_care_candidate` | function | `build_care_candidate(*, provider_actor_id: str, target_actor_id: str, provider_account_id: str, relation_event_id: str, relation_component_key_value: str, relation_estimate_i64: int, care_pack: Mapping[str, Any], known_context: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `build_request_care_candidate` | function | `build_request_care_candidate(*, requester_actor_id: str, target_actor_id: str, relation_event_id: str, relation_component_key_value: str, relation_estimate_i64: int, care_pack: Mapping[str, Any], known_context: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `build_relation_resource_cooperation_candidate` | function | `build_relation_resource_cooperation_candidate(*, provider_actor_id: str, target_actor_id: str, provider_account_id: str, target_account_id: str, relation_event_id: str, relation_component_key_value: str, relation_estimate_i64: int, care_pack: Mapping[str, Any], known_context: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `build_relation_avoid_candidate` | function | `build_relation_avoid_candidate(*, actor_id: str, target_actor_id: str, from_location_id: str, to_location_id: str, relation_event_id: str, relation_component_key_value: str, relation_estimate_i64: int, care_pack: Mapping[str, Any], known_context: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `build_care_fact` | function | `build_care_fact(*, seed: int, tick: int, provider_actor_id: str, target_actor_id: str, location_id: str, source_account_id: str, source_before_u64: int, destination_account_id: str, destination_before_u64: int, provider_channels: Mapping[str, int], target_channels: Mapping[str, int], body_operation_values: Mapping[str, int], body_channel_max_u64: int, care_pack: Mapping[str, Any], relation_event_id: str) -> dict[str, Any]` |  |
| `build_relation_read_projection` | function | `build_relation_read_projection(*, audience_actor_id: str, actor_relation_state: Mapping[str, Any], events: Sequence[Mapping[str, Any]], recognizer_enabled: bool=False) -> dict[str, Any]` |  |
