# prototype/mcsk_ecosystem/mcsk_ecosystem/narrative.py 函数索引

> 确定性生成 | 总行数: 600 | 定义数: 17 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_prepare` | function | `_prepare(events: Any) -> tuple[list[dict[str, Any]], str, Any]` |  |
| `_as_of_tick` | function | `_as_of_tick(as_of: Any, events: Sequence[Mapping[str, Any]]) -> int` |  |
| `_person_visibility` | function | `_person_visibility(events: Sequence[Mapping[str, Any]], viewer_id: str, as_of_tick: int) -> tuple[dict[str, str], dict[str, Mapping[str, Any]]]` |  |
| `_world_visibility` | function | `_world_visibility(events: Sequence[Mapping[str, Any]], as_of_tick: int) -> tuple[dict[str, str], dict[str, Mapping[str, Any]]]` |  |
| `_short` | function | `_short(value: Any, *, limit: int=72) -> str` |  |
| `_belief_value_text` | function | `_belief_value_text(value: Any) -> str` |  |
| `_render_event` | function | `_render_event(event: Mapping[str, Any], *, viewer_id: str \| None) -> str` |  |
| `_evidence_chain` | function | `_evidence_chain(event: Mapping[str, Any], visible: Mapping[str, str], by_id: Mapping[str, Mapping[str, Any]], as_of_tick: int) -> list[str]` |  |
| `_claim_edges` | function | `_claim_edges(evidence_event_ids: Sequence[str], by_id: Mapping[str, Mapping[str, Any]]) -> list[dict[str, str]]` |  |
| `_build_claim` | function | `_build_claim(event: Mapping[str, Any], *, viewer_id: str \| None, visible: Mapping[str, str], by_id: Mapping[str, Mapping[str, Any]], as_of_tick: int) -> dict[str, Any]` |  |
| `_validate_claim` | function | `_validate_claim(supplied: Mapping[str, Any], *, viewer_id: str \| None, visible: Mapping[str, str], by_id: Mapping[str, Mapping[str, Any]], as_of_tick: int) -> dict[str, Any]` |  |
| `validate_story_claims` | function | `validate_story_claims(events: Any, claims: Iterable[Mapping[str, Any]], *, viewer_id: str \| None=None, as_of: Any=None) -> list[dict[str, Any]]` |  |
| `ground_claim` | function | `ground_claim(events: Any, claim: Mapping[str, Any], *, viewer_id: str \| None=None, as_of: Any=None) -> dict[str, Any]` |  |
| `_select_events` | function | `_select_events(candidates: Sequence[Mapping[str, Any]], max_claims: int) -> tuple[list[Mapping[str, Any]], int]` |  |
| `_story_result` | function | `_story_result(*, ordered: Sequence[Mapping[str, Any]], before_hash: str, getter: Any, as_of_tick: int, audience: Mapping[str, Any], visible: Mapping[str, str], by_id: Mapping[str, Mapping[str, Any]], candidates: Sequence[Mapping[str, Any]], viewer_id: str \| None, max_claims: int, claims: Iterable[Mapping[str, Any]] \| None) -> dict[str, Any]` |  |
| `world_story` | function | `world_story(events: Any, as_of: Any=None, *, max_claims: int=200, claims: Iterable[Mapping[str, Any]] \| None=None) -> dict[str, Any]` |  |
| `person_story` | function | `person_story(events: Any, viewer_id: str, as_of: Any=None, *, max_claims: int=200, claims: Iterable[Mapping[str, Any]] \| None=None) -> dict[str, Any]` |  |
