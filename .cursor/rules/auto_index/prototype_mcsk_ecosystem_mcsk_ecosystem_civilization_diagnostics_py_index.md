# prototype/mcsk_ecosystem/mcsk_ecosystem/civilization_diagnostics.py 函数索引

> 确定性生成 | 总行数: 1036 | 定义数: 22 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 1 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_require` | function | `_require(condition: bool, message: str) -> None` |  |
| `_qualified` | function | `_qualified(kind: str, identifier: str) -> str` |  |
| `_world_entity_evidence` | function | `_world_entity_evidence(events: Sequence[Mapping[str, Any]], target: Mapping[str, str]) -> tuple[list[str], list[Mapping[str, Any]]]` |  |
| `_access_affordance_evidence` | function | `_access_affordance_evidence(events: Sequence[Mapping[str, Any]], target: Mapping[str, str], seed_events: Sequence[Mapping[str, Any]]) -> tuple[list[str], str \| None]` |  |
| `_relevant_observations` | function | `_relevant_observations(events: Sequence[Mapping[str, Any]], *, actor_id: str, source_ref: str, world_evidence_ids: set[str]) -> list[Mapping[str, Any]]` |  |
| `_relevant_interpretations` | function | `_relevant_interpretations(events: Sequence[Mapping[str, Any]], observations: Sequence[Mapping[str, Any]], actor_id: str) -> list[Mapping[str, Any]]` |  |
| `_relevant_memories` | function | `_relevant_memories(events: Sequence[Mapping[str, Any]], interpretations: Sequence[Mapping[str, Any]], actor_id: str, source_ref: str) -> list[Mapping[str, Any]]` |  |
| `_candidate_progress` | function | `_candidate_progress(chain: Mapping[str, Any]) -> tuple[int, int, int, int, int]` |  |
| `_prepared_observation` | function | `_prepared_observation(prepared: Mapping[str, Any] \| None, by_id: Mapping[str, Mapping[str, Any]]) -> Mapping[str, Any] \| None` |  |
| `_social_responses` | function | `_social_responses(chains: Sequence[Mapping[str, Any]], by_id: Mapping[str, Mapping[str, Any]], *, actor_id: str, cue_target_ref: str, effect_event_ids: set[str], after_sequence: int) -> list[dict[str, Any]]` |  |
| `_recognition_scope_ref` | function | `_recognition_scope_ref(pattern_category: str, expectation: Mapping[str, Any]) -> str \| None` |  |
| `_recognized_conclusion` | function | `_recognized_conclusion(recognition: Mapping[str, Any], pattern_category: str, expected_scope_ref: str \| None, *, expected_actor_id: str, response_actor_ids: set[str]) -> Mapping[str, Any] \| None` |  |
| `_hash_without` | function | `_hash_without(value: Mapping[str, Any], field: str) -> str` |  |
| `_string_list` | function | `_string_list(value: Any, *, nonempty: bool=True) -> list[str] \| None` |  |
| `_has_exact_fields` | function | `_has_exact_fields(value: Any, fields: frozenset[str]) -> bool` |  |
| `_narrative_artifact_evidence` | function | `_narrative_artifact_evidence(artifact: Any, events: Sequence[Mapping[str, Any]], *, event_input_hash: str) -> tuple[bool, list[str], str, str \| None, dict[str, Mapping[str, Any]]]` |  |
| `_browser_receipt_evidence` | function | `_browser_receipt_evidence(artifact: Any, *, event_input_hash: str, narrative_story_hash: str \| None, narrative_claims: Mapping[str, Mapping[str, Any]]) -> tuple[bool, list[str], str]` |  |
| `_external_source` | function | `_external_source(value: Any, label: str) -> tuple[Any, str \| None, Any]` |  |
| `diagnose_first_break` | function | `diagnose_first_break(events: Any, expectation: Mapping[str, Any], state: Any=None, *, recognition: Mapping[str, Any] \| None=None, narrative: Mapping[str, Any] \| None=None, ui: Mapping[str, Any] \| None=None) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `diagnose_first_break.<locals>.satisfied` | nested_function | `diagnose_first_break.<locals>.satisfied(code: str, evidence: Sequence[str], reason: str) -> None` |  |
| `diagnose_first_break.<locals>.finish` | nested_function | `diagnose_first_break.<locals>.finish(first_break_code: str \| None, reason: str, evidence: Sequence[str]=()) -> dict[str, Any]` |  |
| `diagnose_first_break.<locals>.contributed_signatures` | nested_function | `diagnose_first_break.<locals>.contributed_signatures(chain: Mapping[str, Any]) -> set[str]` |  |
