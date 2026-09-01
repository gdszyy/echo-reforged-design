# experiments/mcsk_v0_pilot_03/mcsk_v0_pilot_03/engine.py 函数索引

> 确定性生成 | 总行数: 1992 | 定义数: 19 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 5 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_semantic_private_state` | function | `_semantic_private_state(state: Mapping[str, Any]) -> dict[str, Any]` |  |
| `private_semantic_hash` | function | `private_semantic_hash(state: Mapping[str, Any]) -> str` |  |
| `_append_private_transition` | function | `_append_private_transition(state: dict[str, Any], transition: dict[str, Any]) -> None` |  |
| `_validate_condition_vector` | function | `_validate_condition_vector(*, conditions: Mapping[str, float], expected_names: set[str], stage: str) -> None` |  |
| `create_t0` | function | `create_t0(*, source_visible: bool) -> tuple[World, Recorder, dict[str, Any], dict[str, Any]]` |  |
| `run_formation` | function | `run_formation(*, run_id: str, slot: int, seed: int, source_arm: str, conditions: Mapping[str, float], generator_config: Mapping[str, Any], condition_certificates: Mapping[str, Any] \| None=None) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_episode_event_parent` | function | `_episode_event_parent(recorder: Recorder) -> list[str]` |  |
| `_append_pressure_interval` | function | `_append_pressure_interval(*, world: World, recorder: Recorder, private_state: dict[str, Any], time: str, parcels: tuple[str, str], parent_id: str) -> str` |  |
| `_project_fidelity` | function | `_project_fidelity(private_state: dict[str, Any], fidelity: str) -> None` |  |
| `_prepare_t3` | function | `_prepare_t3(*, world: World, recorder: Recorder, private_state: dict[str, Any], cue: str, physical_block: str, competition_block: str, conditions: Mapping[str, float], parent_id: str) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `_validate_arm_channel_inventory` | function | `_validate_arm_channel_inventory(*, arm: str, cue: str, events: list[Mapping[str, Any]], private_state: Mapping[str, Any]) -> None` |  |
| `_make_candidate` | function | `_make_candidate(*, candidate_id: str, signature: str, category: str, parent_ids: list[str], parent_kinds: list[str], parent_sequence: list[str], local_change: str, tension: str, affordances: list[str], expected_observable: str, primitives: list[str], affordance_event_ids: list[str], tension_source_id: str, decision_boundary: int=1) -> dict[str, Any]` |  |
| `_generate_boundary_one_candidates` | function | `_generate_boundary_one_candidates(*, private_state: Mapping[str, Any], t3_view: Mapping[str, Any], fragment_callable: bool, conditions: Mapping[str, float], recorder: Recorder, component_history: Mapping[str, tuple[str, ...]]) -> list[dict[str, Any]]` | ⚠️ 巨型函数，见 @section 导航 |
| `_settle_selected_candidate` | function | `_settle_selected_candidate(*, selected: dict[str, Any], world: World, recorder: Recorder, candidates: list[dict[str, Any]], attempts: list[dict[str, Any]], settlements: list[dict[str, Any]], conditions: Mapping[str, float]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `eligibility_allows` | function | `eligibility_allows(checkpoint_eligibility: str, required_gate: str) -> bool` |  |
| `_category_stage_outcome` | function | `_category_stage_outcome(*, category: str, candidates: list[dict[str, Any]], attempts: list[dict[str, Any]], settlements: list[dict[str, Any]]) -> dict[str, Any]` |  |
| `not_entered_r_log` | function | `not_entered_r_log(*, run_id: str, slot: int, tape: int, tape_index: int, physical_block: str, competition_block: str, arm: str, family: str, gate: str, eligibility: str, conditions: Mapping[str, float], generator_input_hash: str, condition_certificates: Mapping[str, Any] \| None=None, source_arm: str='VIS') -> dict[str, Any]` |  |
| `_replay_formation_checkpoint` | function | `_replay_formation_checkpoint(*, recorder: Recorder, source_f_log: Mapping[str, Any], source_checkpoint: Mapping[str, Any]) -> None` |  |
| `run_confirmation` | function | `run_confirmation(*, run_id: str, slot: int, tape: int, tape_index: int, physical_block: str, competition_block: str, arm: str, arm_config: Mapping[str, Any], visible_f_log: Mapping[str, Any], hidden_f_log: Mapping[str, Any], conditions: Mapping[str, float], generator_config: Mapping[str, Any], condition_certificates: Mapping[str, Any] \| None=None) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
