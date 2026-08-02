# prototype/mcsk_ecosystem/mcsk_ecosystem/audit.py 函数索引

> 确定性生成 | 总行数: 746 | 定义数: 7 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_check` | function | `_check(check_id: str, passed: bool, detail: str, evidence: Iterable[str]=()) -> dict[str, Any]` |  |
| `_one_parent` | function | `_one_parent(event: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]], kind: str) -> Mapping[str, Any] \| None` |  |
| `_validate_local_projection` | function | `_validate_local_projection(event: Mapping[str, Any], state: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]) -> list[str]` |  |
| `_validate_civilization_projection` | function | `_validate_civilization_projection(event: Mapping[str, Any], state: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]) -> list[str]` |  |
| `_validate_civilization_projection.<locals>.mismatch` | nested_function | `_validate_civilization_projection.<locals>.mismatch(key: str, expected: Any, actual: Any) -> None` |  |
| `run_audit` | function | `run_audit(events: EventJournal \| Iterable[Mapping[str, Any]], state: StateReducer \| Mapping[str, Any], *, cycle_ticks: int=100, story_claim_limit: int=60, narrative_actor_ids: Iterable[str] \| None=None, check_macro: bool=True, check_narrative: bool=True) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `negative_narrative_gate` | function | `negative_narrative_gate(events: EventJournal \| Iterable[Mapping[str, Any]]) -> dict[str, Any]` |  |
