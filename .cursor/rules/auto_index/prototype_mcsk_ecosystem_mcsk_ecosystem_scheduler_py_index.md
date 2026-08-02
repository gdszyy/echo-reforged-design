# prototype/mcsk_ecosystem/mcsk_ecosystem/scheduler.py 函数索引

> 确定性生成 | 总行数: 485 | 定义数: 22 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_require_u64` | function | `_require_u64(value: Any, label: str, *, positive: bool=False) -> int` |  |
| `_require_world_counter` | function | `_require_world_counter(value: Any, label: str) -> int` |  |
| `_require_identifier` | function | `_require_identifier(value: Any, label: str) -> str` |  |
| `_require_sha256` | function | `_require_sha256(value: Any, label: str) -> str` |  |
| `_FrozenDict` | class | `class _FrozenDict(dict[str, Any])` |  |
| `_FrozenDict._immutable` | method | `_FrozenDict._immutable(*_args: Any, **_kwargs: Any) -> None` |  |
| `_FrozenDict.__deepcopy__` | method | `_FrozenDict.__deepcopy__(self, _memo: dict[int, Any]) -> _FrozenDict` |  |
| `_freeze_json` | function | `_freeze_json(value: Any, label: str, active_container_ids: set[int] \| None=None) -> Any` |  |
| `_copy_json_object` | function | `_copy_json_object(value: Any, label: str) -> Mapping[str, Any]` |  |
| `WorldStepContext` | class | `class WorldStepContext` |  |
| `WorldStepContext.__post_init__` | method | `WorldStepContext.__post_init__(self) -> None` |  |
| `WorldStepContext.commitment_sha256` | method | `WorldStepContext.commitment_sha256(self) -> str` |  |
| `ConflictClaim` | class | `class ConflictClaim` |  |
| `ConflictClaim.__post_init__` | method | `ConflictClaim.__post_init__(self) -> None` |  |
| `PreparedAction` | class | `class PreparedAction` |  |
| `PreparedAction.__post_init__` | method | `PreparedAction.__post_init__(self) -> None` |  |
| `PreparedAction.from_context` | method | `PreparedAction.from_context(cls, context: WorldStepContext, *, actor_id: str, decision_id: str, candidate_signature: str, physical_commitment: Mapping[str, Any], conflict_claims: Sequence[ConflictClaim]=()) -> PreparedAction` |  |
| `conflict_rank` | function | `conflict_rank(seed: int, world_step: int, conflict_key: str, actor_id: str) -> int` |  |
| `_validated_capacities` | function | `_validated_capacities(capacities: Mapping[str, int] \| None, required_keys: set[str]) -> dict[str, int]` |  |
| `rank_claims` | function | `rank_claims(context: WorldStepContext, prepared_actions: Sequence[PreparedAction], seed: int, capacities: Mapping[str, int] \| None=None) -> tuple[PreparedAction, ...]` |  |
| `rank_conflict_claimants` | function | `rank_conflict_claimants(context: WorldStepContext, prepared_actions: Sequence[PreparedAction], seed: int, capacities: Mapping[str, int] \| None=None) -> tuple[PreparedAction, ...]` |  |
