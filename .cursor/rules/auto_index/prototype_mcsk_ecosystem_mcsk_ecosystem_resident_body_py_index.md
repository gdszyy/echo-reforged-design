# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_body.py 函数索引

> 确定性生成 | 总行数: 1051 | 定义数: 29 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `require_holdout_fixture_authorization` | function | `require_holdout_fixture_authorization(*, mode: str, authorize_holdout: bool) -> None` |  |
| `_identifier` | function | `_identifier(value: Any, label: str) -> str` |  |
| `_u64` | function | `_u64(value: Any, label: str, *, positive: bool=False) -> int` |  |
| `_i64` | function | `_i64(value: Any, label: str) -> int` |  |
| `_validate_exact_mapping` | function | `_validate_exact_mapping(value: Any, fields: frozenset[str], label: str) -> Mapping[str, Any]` |  |
| `_pack_identity` | function | `_pack_identity(pack: Mapping[str, Any]) -> tuple[str, str, str]` |  |
| `pack_ref` | function | `pack_ref(pack: Mapping[str, Any]) -> dict[str, str]` |  |
| `_pack_hash_material` | function | `_pack_hash_material(pack: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_channels` | function | `_validate_channels(channels: Any, *, channel_max: int, thermal_abs_max: int, label: str) -> dict[str, int]` |  |
| `_validate_capability_values` | function | `_validate_capability_values(value: Any, label: str) -> dict[str, int]` |  |
| `_validate_preregistration` | function | `_validate_preregistration(value: Any) -> dict[str, Any]` |  |
| `_validate_values` | function | `_validate_values(value: Any) -> dict[str, Any]` |  |
| `build_resident_body_parameter_pack` | function | `build_resident_body_parameter_pack(*, pack_id: str, pack_version: str, owner: str, status: str, source: str, preregistration: Mapping[str, Any], values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_validate_parameter_pack` | function | `_validate_parameter_pack(value: Any) -> dict[str, Any]` |  |
| `build_resident_body_contract` | function | `build_resident_body_contract(*, parameter_packs: Sequence[Mapping[str, Any]], execution: Mapping[str, Any]) -> dict[str, Any]` |  |
| `validate_resident_body_contract` | function | `validate_resident_body_contract(value: Any, *, actor_ids: Sequence[str] \| None=None, location_ids: Sequence[str] \| None=None, config_seed: int \| None=None) -> None` |  |
| `resolve_resident_body_pack` | function | `resolve_resident_body_pack(contract: Mapping[str, Any]) -> dict[str, Any]` |  |
| `initial_support_state` | function | `initial_support_state() -> dict[str, Any]` |  |
| `_penalty_triggered` | function | `_penalty_triggered(rule: Mapping[str, Any], channels: Mapping[str, int]) -> bool` |  |
| `compute_capabilities` | function | `compute_capabilities(channels: Mapping[str, int], *, base_capabilities: Mapping[str, int], pack: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_clamp_channels` | function | `_clamp_channels(raw: Mapping[str, int], values: Mapping[str, Any]) -> dict[str, int]` |  |
| `_cause` | function | `_cause(event_id: str, cause_kind: str, contributions: Mapping[str, int]) -> dict[str, Any]` |  |
| `build_body_transition_payload` | function | `build_body_transition_payload(*, actor_id: str, body_state: Mapping[str, Any], pack: Mapping[str, Any], execution_mode: str, tick: int, time_event_id: str, location_id: str, action_facts: Sequence[Mapping[str, Any]], pending_exposures: Sequence[Mapping[str, Any]], external_causes: Sequence[Mapping[str, Any]]=()) -> dict[str, Any]` |  |
| `_validate_capability_vector` | function | `_validate_capability_vector(value: Any, label: str) -> dict[str, Any]` |  |
| `validate_body_transition_payload` | function | `validate_body_transition_payload(value: Any, *, body_state: Mapping[str, Any], pack: Mapping[str, Any], direct_parent_ids: set[str]) -> None` |  |
| `validate_resident_body_support_fact` | function | `validate_resident_body_support_fact(value: Any) -> None` |  |
| `validate_resident_body_exposure` | function | `validate_resident_body_exposure(value: Any) -> None` |  |
| `fatal_body_reason` | function | `fatal_body_reason(channels: Mapping[str, int], pack: Mapping[str, Any]) -> str \| None` |  |
