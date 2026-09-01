# prototype/mcsk_ecosystem/mcsk_ecosystem/resident_coordination.py 函数索引

> 确定性生成 | 总行数: 819 | 定义数: 18 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_non_empty_string` | function | `_non_empty_string(value: Any, label: str) -> str` |  |
| `_u64` | function | `_u64(value: Any, label: str) -> int` |  |
| `_unique_strings` | function | `_unique_strings(value: Any, label: str, *, allow_empty: bool=False) -> list[str]` |  |
| `_validate_preregistration` | function | `_validate_preregistration(value: Mapping[str, Any]) -> None` |  |
| `_validate_pack_values` | function | `_validate_pack_values(pack_kind: str, values: Mapping[str, Any]) -> None` |  |
| `build_resident_coordination_parameter_pack` | function | `build_resident_coordination_parameter_pack(*, pack_kind: str, pack_id: str, pack_version: str, owner: str, status: str, source: str, preregistration: Mapping[str, Any], values: Mapping[str, Any]) -> dict[str, Any]` |  |
| `pack_ref` | function | `pack_ref(pack: Mapping[str, Any]) -> dict[str, str]` |  |
| `_resolve_pack` | function | `_resolve_pack(contract: Mapping[str, Any], pack_kind: str) -> dict[str, Any]` |  |
| `resolve_resident_coordination_packs` | function | `resolve_resident_coordination_packs(contract: Mapping[str, Any]) -> dict[str, dict[str, Any]]` |  |
| `validate_resident_coordination_contract` | function | `validate_resident_coordination_contract(contract: Mapping[str, Any], *, config_seed: int) -> None` |  |
| `build_resident_coordination_contract` | function | `build_resident_coordination_contract(*, registries: Mapping[str, Sequence[Mapping[str, Any]]], execution: Mapping[str, Any], config_seed: int) -> dict[str, Any]` |  |
| `initial_coordination_actor_state` | function | `initial_coordination_actor_state() -> dict[str, Any]` |  |
| `build_coordination_proposal` | function | `build_coordination_proposal(*, proposal_id: str, proposer_actor_id: str, domain: str, presentation_kind: str, recipient_actor_ids: Sequence[str], requested_operations: Sequence[str], carrier_event_id: str \| None, source_event_ids: Sequence[str], success_observables: Sequence[str], failure_observables: Sequence[str], claim_text_sha256: str, active_from_tick: int, expires_after_tick: int, replaced_proposal_id: str \| None=None) -> dict[str, Any]` |  |
| `validate_coordination_proposal` | function | `validate_coordination_proposal(value: Mapping[str, Any]) -> dict[str, Any]` |  |
| `_event_input` | function | `_event_input(events: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], str]` |  |
| `_certificate` | function | `_certificate(*, key: str, label: str, status: str, scope_ref: str, evidence_event_ids: Sequence[str], findings: Mapping[str, Any]) -> dict[str, Any]` |  |
| `build_coordination_read_projection` | function | `build_coordination_read_projection(*, audience_actor_id: str, events: Sequence[Mapping[str, Any]], certificate_pack: Mapping[str, Any], recognizer_enabled: bool=True, label_overrides: Mapping[str, str] \| None=None) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
