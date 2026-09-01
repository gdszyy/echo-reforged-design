# prototype/mcsk_ecosystem/mcsk_ecosystem/engine.py 函数索引

> 确定性生成 | 总行数: 9697 | 定义数: 124 | 语言: python
> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**

**巨型函数警告**：本文件包含 9 个实际范围超过 200 行的调用对象。

## 定义列表

> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。

| 限定名 | 类型 | 签名 | 备注 |
|---|---|---|---|
| `_unique` | function | `_unique(values: Iterable[str]) -> list[str]` |  |
| `_contextualize_parent_relation_comparison_evidence` | function | `_contextualize_parent_relation_comparison_evidence(*, evidence: Mapping[str, Any], physical_commitment: Mapping[str, Any], active_goal: Mapping[str, Any] \| None, goal_event_id: str) -> dict[str, Any]` |  |
| `_claim_payloads` | function | `_claim_payloads(claims: Iterable[ConflictClaim]) -> list[dict[str, Any]]` |  |
| `_same_physical_context` | function | `_same_physical_context(left: Mapping[str, Any], right: Mapping[str, Any]) -> bool` |  |
| `_object_subtree_ids` | function | `_object_subtree_ids(state: Mapping[str, Any], object_id: str) -> set[str]` |  |
| `_account_physical_context` | function | `_account_physical_context(state: Mapping[str, Any], account_id: str) -> dict[str, Any]` |  |
| `_candidate` | function | `_candidate(*, signature: str, primitive: str, operation_intent: str, local_change: str, expected_observable: str, target_actor_id: str) -> dict[str, Any]` |  |
| `_PreparedActorTurn` | class | `class _PreparedActorTurn` |  |
| `_AttemptedActorTurn` | class | `class _AttemptedActorTurn` |  |
| `_SettledActorTurn` | class | `class _SettledActorTurn` |  |
| `_WorldStepCivilizationGuard` | class | `class _WorldStepCivilizationGuard` |  |
| `_WorldStepCivilizationGuard.decide` | method | `_WorldStepCivilizationGuard.decide(self, *_args: Any, **_kwargs: Any) -> None` |  |
| `_WorldStepCivilizationGuard.elapse` | method | `_WorldStepCivilizationGuard.elapse(self, *_args: Any, **_kwargs: Any) -> None` |  |
| `_WorldStepCivilizationGuard.__getattr__` | method | `_WorldStepCivilizationGuard.__getattr__(self, name: str) -> Any` |  |
| `EcosystemEngine` | class | `class EcosystemEngine` |  |
| `EcosystemEngine.__init__` | method | `EcosystemEngine.__init__(self, *, config: Mapping[str, Any], journal: EventJournal, reducer: StateReducer, root_event_id: str, latest_time_event_id: str, snapshots: list[dict[str, Any]] \| None=None, intent_driver: IntentDriver \| None=None, candidate_choice_driver: CandidateChoiceDriver \| None=None) -> None` |  |
| `EcosystemEngine.create` | method | `EcosystemEngine.create(cls, config: Mapping[str, Any] \| None=None, *, intent_driver: IntentDriver \| None=None, candidate_choice_driver: CandidateChoiceDriver \| None=None) -> 'EcosystemEngine'` |  |
| `EcosystemEngine.from_events` | method | `EcosystemEngine.from_events(cls, config: Mapping[str, Any], events: Iterable[Mapping[str, Any]], *, intent_driver: IntentDriver \| None=None, candidate_choice_driver: CandidateChoiceDriver \| None=None) -> 'EcosystemEngine'` |  |
| `EcosystemEngine.current_tick` | method | `EcosystemEngine.current_tick(self) -> int` |  |
| `EcosystemEngine.state` | method | `EcosystemEngine.state(self) -> dict[str, Any]` |  |
| `EcosystemEngine.capture_snapshot` | method | `EcosystemEngine.capture_snapshot(self) -> dict[str, Any]` |  |
| `EcosystemEngine.advance` | method | `EcosystemEngine.advance(self, ticks: int=1, *, snapshot_interval: int=100) -> dict[str, Any]` |  |
| `EcosystemEngine._advance_in_place` | method | `EcosystemEngine._advance_in_place(self, ticks: int, *, snapshot_interval: int, capture_snapshots: bool) -> None` |  |
| `EcosystemEngine._validate_intent_driver_binding` | method | `EcosystemEngine._validate_intent_driver_binding(self) -> None` |  |
| `EcosystemEngine._validate_candidate_choice_driver_binding` | method | `EcosystemEngine._validate_candidate_choice_driver_binding(self) -> None` |  |
| `EcosystemEngine._bootstrap_agency_knowledge` | method | `EcosystemEngine._bootstrap_agency_knowledge(self) -> None` |  |
| `EcosystemEngine._bootstrap_adult_foundation` | method | `EcosystemEngine._bootstrap_adult_foundation(self) -> None` |  |
| `EcosystemEngine._effective_learning_memory_pack_and_ref` | method | `EcosystemEngine._effective_learning_memory_pack_and_ref(self) -> tuple[Mapping[str, Any], Mapping[str, Any]]` |  |
| `EcosystemEngine._bootstrap_learning_foundation` | method | `EcosystemEngine._bootstrap_learning_foundation(self) -> None` |  |
| `EcosystemEngine._commit` | method | `EcosystemEngine._commit(self, *, tick: int, phase: str, kind: str, actor_id: str, scope: str, parents: Iterable[str], payload: Mapping[str, Any], owner_actor_id: str \| None=None, location_id: str \| None=None) -> dict[str, Any]` |  |
| `EcosystemEngine.record_resident_relation_evidence` | method | `EcosystemEngine.record_resident_relation_evidence(self, *, owner_actor_id: str, target_actor_id: str, evidence_event_ids: Iterable[str], stage: str, root_source_id: str, observed_outcome: str, dimension: str, domain: str \| None, outcome_code: str, interpretation: str) -> dict[str, dict[str, Any]]` |  |
| `EcosystemEngine._coordination_proposal_record` | method | `EcosystemEngine._coordination_proposal_record(self, proposal_event_id: str) -> dict[str, Any]` |  |
| `EcosystemEngine.record_coordination_proposal` | method | `EcosystemEngine.record_coordination_proposal(self, *, proposer_actor_id: str, proposal_id: str, domain: str, presentation_kind: str, recipient_actor_ids: Iterable[str], requested_operations: Iterable[str], carrier_event_id: str, claim_text: str, success_observables: Iterable[str], failure_observables: Iterable[str], source_event_ids: Iterable[str]=(), active_from_tick: int \| None=None, expires_after_tick: int \| None=None, replaced_proposal_id: str \| None=None) -> dict[str, Any]` |  |
| `EcosystemEngine.record_coordination_response` | method | `EcosystemEngine.record_coordination_response(self, *, recipient_actor_id: str, proposal_event_id: str, delivery_event_id: str, response_world_evidence_event_id: str, response_kind: str, interpretation_code: str, public_commitment: str, forced_presence_only: bool=False, belief_head_event_ids: Iterable[str]=(), relation_head_event_ids: Iterable[str]=(), m7a_evidence_event_ids: Iterable[str]=()) -> dict[str, dict[str, Any]]` |  |
| `EcosystemEngine.record_coordination_participation` | method | `EcosystemEngine.record_coordination_participation(self, *, participant_actor_id: str, proposal_event_id: str, ordinary_action_settlement_event_id: str, ordinary_fact_event_ids: Iterable[str], cost_kind: str='main-action-time', cost_evidence_event_ids: Iterable[str]=()) -> dict[str, Any]` |  |
| `EcosystemEngine.record_affiliation_claim` | method | `EcosystemEngine.record_affiliation_claim(self, *, actor_id: str, proposal_event_id: str, transition: str, world_evidence_event_id: str, claim_text: str) -> dict[str, Any]` |  |
| `EcosystemEngine.record_coordination_outcome` | method | `EcosystemEngine.record_coordination_outcome(self, *, proposer_actor_id: str, proposal_event_id: str, outcome_kind: str, participation_event_ids: Iterable[str], world_evidence_event_ids: Iterable[str], claim_text: str) -> dict[str, Any]` |  |
| `EcosystemEngine._advance_one` | method | `EcosystemEngine._advance_one(self, tick: int) -> None` |  |
| `EcosystemEngine._effective_parent_location_affordance` | method | `EcosystemEngine._effective_parent_location_affordance(self, *, location_id: str, environment: Mapping[str, Any], field: str) -> bool` |  |
| `EcosystemEngine._decay_resident_relations` | method | `EcosystemEngine._decay_resident_relations(self, tick: int, time_event_id: str) -> None` |  |
| `EcosystemEngine._decay_resident_threat` | method | `EcosystemEngine._decay_resident_threat(self, tick: int, time_event_id: str) -> None` |  |
| `EcosystemEngine._public_world_projection` | method | `EcosystemEngine._public_world_projection(self) -> dict[str, Any]` |  |
| `EcosystemEngine._public_world_hash` | method | `EcosystemEngine._public_world_hash(self) -> str` |  |
| `EcosystemEngine.resident_relation_read_projection` | method | `EcosystemEngine.resident_relation_read_projection(self, *, audience_actor_id: str, recognizer_enabled: bool=False) -> dict[str, Any]` |  |
| `EcosystemEngine.record_resident_threat_intent` | method | `EcosystemEngine.record_resident_threat_intent(self, *, issuer_actor_id: str, target_actor_id: str, wording_token: str, resource: str='food', amount_u64: int=1, capability_object_id: str \| None=None) -> dict[str, Any]` |  |
| `EcosystemEngine.record_resident_threat_resource_observation` | method | `EcosystemEngine.record_resident_threat_resource_observation(self, *, observer_actor_id: str, target_actor_id: str, resource_event_id: str) -> dict[str, Any]` |  |
| `EcosystemEngine.resident_threat_read_projection` | method | `EcosystemEngine.resident_threat_read_projection(self, *, audience_actor_id: str, presentation_profile: str='abstract-minimal') -> dict[str, Any]` |  |
| `EcosystemEngine.resident_coordination_read_projection` | method | `EcosystemEngine.resident_coordination_read_projection(self, *, audience_actor_id: str, recognizer_enabled: bool=True, label_overrides: Mapping[str, str] \| None=None) -> dict[str, Any]` |  |
| `EcosystemEngine._require_resident_information` | method | `EcosystemEngine._require_resident_information(self) -> dict[str, Any]` |  |
| `EcosystemEngine._information_wrapper_by_event` | method | `EcosystemEngine._information_wrapper_by_event(collection: Mapping[str, Mapping[str, Any]], event_id: str) -> Mapping[str, Any] \| None` |  |
| `EcosystemEngine.record_resident_information_visual_observation` | method | `EcosystemEngine.record_resident_information_visual_observation(self, *, observer_actor_id: str, source_event_id: str) -> dict[str, Any]` |  |
| `EcosystemEngine._information_completed_signal` | method | `EcosystemEngine._information_completed_signal(self, signal_emitted_event_id: str, *, actor_id: str) -> tuple[dict[str, Any], dict[str, Any]]` |  |
| `EcosystemEngine._build_information_message_record` | method | `EcosystemEngine._build_information_message_record(*, sender_actor_id: str, signal: Mapping[str, Any], settlement: Mapping[str, Any], fact: Mapping[str, Any], direct_source_event_id: str, predecessor: Mapping[str, Any] \| None) -> dict[str, Any]` |  |
| `EcosystemEngine.record_resident_information_message` | method | `EcosystemEngine.record_resident_information_message(self, *, sender_actor_id: str, observation_event_id: str, signal_emitted_event_id: str) -> dict[str, Any]` |  |
| `EcosystemEngine.record_resident_information_delivery` | method | `EcosystemEngine.record_resident_information_delivery(self, *, message_event_id: str, signal_arrived_event_id: str) -> dict[str, Any]` |  |
| `EcosystemEngine.record_resident_information_receipt` | method | `EcosystemEngine.record_resident_information_receipt(self, *, delivery_event_id: str) -> dict[str, Any]` |  |
| `EcosystemEngine.record_resident_information_delivery_and_receipt` | method | `EcosystemEngine.record_resident_information_delivery_and_receipt(self, *, message_event_id: str, signal_arrived_event_id: str) -> dict[str, dict[str, Any]]` |  |
| `EcosystemEngine.record_resident_information_relay` | method | `EcosystemEngine.record_resident_information_relay(self, *, relay_actor_id: str, prior_receipt_event_id: str, signal_emitted_event_id: str) -> dict[str, Any]` |  |
| `EcosystemEngine.record_resident_information_direct_interaction` | method | `EcosystemEngine.record_resident_information_direct_interaction(self, *, basis_kind: str, source_event_ids: Iterable[str]) -> dict[str, Any]` |  |
| `EcosystemEngine.record_resident_information_lifecycle` | method | `EcosystemEngine.record_resident_information_lifecycle(self, *, subject_kind: str, subject_id: str, transition: str, reason_code: str, evidence_event_ids: Iterable[str]=(), new_subject_id: str \| None=None) -> dict[str, Any]` |  |
| `EcosystemEngine.resident_information_read_source` | method | `EcosystemEngine.resident_information_read_source(self) -> dict[str, Any]` |  |
| `EcosystemEngine.resident_information_read_request` | method | `EcosystemEngine.resident_information_read_request(self, *, view: str, actor_scope: str) -> dict[str, Any]` |  |
| `EcosystemEngine.resident_information_read_projection` | method | `EcosystemEngine.resident_information_read_projection(self, *, request: Mapping[str, Any]) -> dict[str, Any]` |  |
| `EcosystemEngine._advance_world_step_one` | method | `EcosystemEngine._advance_world_step_one(self, tick: int) -> None` |  |
| `EcosystemEngine._commit_world_step_resolution` | method | `EcosystemEngine._commit_world_step_resolution(self, *, context: WorldStepContext, time_event_id: str, attempted_turns: Iterable[_AttemptedActorTurn], capacities: Mapping[str, int]) -> dict[str, Any]` |  |
| `EcosystemEngine._publish_world_step_body_effects` | method | `EcosystemEngine._publish_world_step_body_effects(self, *, actor_id: str, tick: int, time_event_id: str, consumed: bool) -> None` |  |
| `EcosystemEngine._publish_resident_body_step` | method | `EcosystemEngine._publish_resident_body_step(self, *, actor_id: str, tick: int, time_event_id: str, ecology_exposure: Mapping[str, Any] \| None=None) -> None` |  |
| `EcosystemEngine._run_lifecycle` | method | `EcosystemEngine._run_lifecycle(self, tick: int, time_event_id: str) -> None` |  |
| `EcosystemEngine._lifecycle_fact` | method | `EcosystemEngine._lifecycle_fact(self, *, tick: int, condition: str, actor_id: str, fact_kind: str, fact_payload: Mapping[str, Any], parents: Iterable[str], location_id: str, additional_effect_commitments: Iterable[Mapping[str, Any]]=(), fact_parent_event_ids: Iterable[str]=()) -> dict[str, Any]` |  |
| `EcosystemEngine._run_environment_loss` | method | `EcosystemEngine._run_environment_loss(self, tick: int, time_event_id: str) -> None` |  |
| `EcosystemEngine._run_resident_ecology_loss` | method | `EcosystemEngine._run_resident_ecology_loss(self, tick: int, time_event_id: str) -> None` |  |
| `EcosystemEngine._publish_resident_ecology_exposure` | method | `EcosystemEngine._publish_resident_ecology_exposure(self, *, actor_id: str, tick: int, time_event_id: str) -> dict[str, Any] \| None` |  |
| `EcosystemEngine._actor_turn` | method | `EcosystemEngine._actor_turn(self, actor_id: str, tick: int, time_event_id: str) -> None` |  |
| `EcosystemEngine._prepare_actor_turn` | method | `EcosystemEngine._prepare_actor_turn(self, actor_id: str, tick: int, time_event_id: str, *, world_step_context: WorldStepContext \| None=None, signal_delivery_staged: bool=False, staged_signal: Mapping[str, Any] \| None=None, staged_arrival_event: Mapping[str, Any] \| None=None) -> _PreparedActorTurn \| None` | ⚠️ 巨型函数，见 @section 导航 |
| `EcosystemEngine._learning_semantics_from_spec` | method | `EcosystemEngine._learning_semantics_from_spec(self, *, actor_id: str, spec: Mapping[str, Any], semantic_prefix: str) -> dict[str, Any]` |  |
| `EcosystemEngine._learning_record_tokens` | method | `EcosystemEngine._learning_record_tokens(tokens: Iterable[str], prefixes: Mapping[str, str]) -> tuple[str, str, str] \| None` |  |
| `EcosystemEngine._commit_learning_source` | method | `EcosystemEngine._commit_learning_source(self, *, actor_id: str, tick: int, location_id: str, observation_event_id: str, evidence_parent_ids: Iterable[str], source: Mapping[str, Any]) -> dict[str, Any]` |  |
| `EcosystemEngine._apply_learning_source` | method | `EcosystemEngine._apply_learning_source(self, *, actor_id: str, tick: int, location_id: str, source_event: Mapping[str, Any], semantics: Mapping[str, Any] \| None, target_rule_id: str \| None=None, contextual_failure: bool=False) -> str \| None` |  |
| `EcosystemEngine._selected_learning_rule_from_settlement` | method | `EcosystemEngine._selected_learning_rule_from_settlement(self, settlement: Mapping[str, Any]) -> tuple[str \| None, str \| None]` |  |
| `EcosystemEngine._is_parent_seizure_supply_failure` | method | `EcosystemEngine._is_parent_seizure_supply_failure(settlement: Mapping[str, Any]) -> bool` |  |
| `EcosystemEngine._ingest_resident_learning` | method | `EcosystemEngine._ingest_resident_learning(self, *, actor_id: str, tick: int, location_id: str, observation_event: Mapping[str, Any]) -> None` | ⚠️ 巨型函数，见 @section 导航 |
| `EcosystemEngine._parent_calibration_pending_care_requests` | method | `EcosystemEngine._parent_calibration_pending_care_requests(self, *, actor_id: str, tick: int) -> dict[str, dict[str, Any]]` |  |
| `EcosystemEngine._relation_care_candidates` | method | `EcosystemEngine._relation_care_candidates(self, *, actor_id: str, tick: int, current_q_event: Mapping[str, Any] \| None=None, current_q_trace: Mapping[str, Any] \| None=None, pending_care_requests: Mapping[str, Mapping[str, Any]] \| None=None) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `EcosystemEngine._relation_care_candidates.<locals>.event_by_id` | nested_function | `EcosystemEngine._relation_care_candidates.<locals>.event_by_id(event_id: str) -> dict[str, Any] \| None` |  |
| `EcosystemEngine._relation_care_candidates.<locals>.known_target_location` | nested_function | `EcosystemEngine._relation_care_candidates.<locals>.known_target_location(component: Mapping[str, Any], target_actor_id: str) -> str \| None` |  |
| `EcosystemEngine._relation_care_candidates.<locals>.add_built` | nested_function | `EcosystemEngine._relation_care_candidates.<locals>.add_built(built: Mapping[str, Any] \| None) -> None` |  |
| `EcosystemEngine._parent_seizure_failure_feedback` | method | `EcosystemEngine._parent_seizure_failure_feedback(self, *, actor_id: str, candidate_signature: str, spec: Mapping[str, Any]) -> dict[str, Any] \| None` |  |
| `EcosystemEngine._parent_body_recovery_candidates` | method | `EcosystemEngine._parent_body_recovery_candidates(self, *, actor_id: str, tick: int, active_goal: Mapping[str, Any] \| None, goal_event_id: str, existing_signatures: Sequence[str], defer_for_startable_threat: bool) -> dict[str, Any]` |  |
| `EcosystemEngine._resident_threat_candidates` | method | `EcosystemEngine._resident_threat_candidates(self, *, actor_id: str, tick: int, observation_event: Mapping[str, Any]) -> dict[str, Any]` | ⚠️ 巨型函数，见 @section 导航 |
| `EcosystemEngine._resident_threat_candidates.<locals>.add` | nested_function | `EcosystemEngine._resident_threat_candidates.<locals>.add(*, signature: str, spec: Mapping[str, Any], target_actor_id: str, source_event_id: str, reason: str, risk_u64: int, uncertainty_u64: int=0, blocker_codes: Sequence[str]=(), additional_parent_event_ids: Sequence[str]=(), evidence_event_ids: Sequence[str]=()) -> None` |  |
| `EcosystemEngine._prepare_resident_agency_turn` | method | `EcosystemEngine._prepare_resident_agency_turn(self, *, actor_id: str, tick: int, location_id: str, observation_event: Mapping[str, Any], current_q_event: Mapping[str, Any] \| None, current_q_trace: Mapping[str, Any] \| None, world_step_context: WorldStepContext) -> _PreparedActorTurn` | ⚠️ 巨型函数，见 @section 导航 |
| `EcosystemEngine._commit_prepared_attempt` | method | `EcosystemEngine._commit_prepared_attempt(self, prepared: _PreparedActorTurn, *, world_step_context: WorldStepContext \| None=None, physically_feasible: bool \| None=None, physical_reason: str \| None=None, conflict_admitted: bool=True) -> _AttemptedActorTurn` |  |
| `EcosystemEngine._commit_attempt_settlement` | method | `EcosystemEngine._commit_attempt_settlement(self, attempted: _AttemptedActorTurn, *, world_step_context: WorldStepContext \| None=None, resolver_event_id: str \| None=None) -> _SettledActorTurn` |  |
| `EcosystemEngine._publish_settled_action` | method | `EcosystemEngine._publish_settled_action(self, settled: _SettledActorTurn, tick: int) -> bool` |  |
| `EcosystemEngine._publish_resident_attack_contact` | method | `EcosystemEngine._publish_resident_attack_contact(self, *, actor_id: str, tick: int, settlement_event_id: str, spec: Mapping[str, Any], forced_outcome: str \| None=None) -> dict[str, Any]` |  |
| `EcosystemEngine._publish_resident_threat_response` | method | `EcosystemEngine._publish_resident_threat_response(self, *, actor_id: str, issuer_actor_id: str, intent_id: str, response_kind: str, source_fact_event_ids: Iterable[str], resource: str \| None=None, amount_u64: int=0) -> dict[str, Any]` |  |
| `EcosystemEngine._record_resident_threat_attribution_chain` | method | `EcosystemEngine._record_resident_threat_attribution_chain(self, *, owner_actor_id: str, target_actor_id: str, source_event_id: str, observed_outcome: str, dimension: str, outcome_key: str) -> None` |  |
| `EcosystemEngine._observe_resident_threat_consequences` | method | `EcosystemEngine._observe_resident_threat_consequences(self, tick: int) -> None` |  |
| `EcosystemEngine._publish_move_paused` | method | `EcosystemEngine._publish_move_paused(self, *, actor_id: str, tick: int, settlement_event_id: str, pending_move: Mapping[str, Any], reason: str, occupied_by_operation: str, occupied_action_status: str) -> None` |  |
| `EcosystemEngine._planned_body_effects` | method | `EcosystemEngine._planned_body_effects(self, actor_id: str, tick: int, *, consumed: bool) -> list[dict[str, Any]]` |  |
| `EcosystemEngine._conflict_claims_for_operation` | method | `EcosystemEngine._conflict_claims_for_operation(self, actor_id: str, spec: Mapping[str, Any]) -> tuple[ConflictClaim, ...]` | ⚠️ 巨型函数，见 @section 导航 |
| `EcosystemEngine._conflict_claims_for_operation.<locals>.add` | nested_function | `EcosystemEngine._conflict_claims_for_operation.<locals>.add(claim: ConflictClaim) -> None` |  |
| `EcosystemEngine._world_step_claim_capacities` | method | `EcosystemEngine._world_step_claim_capacities(self, prepared_turns: Iterable[_PreparedActorTurn]) -> dict[str, int]` |  |
| `EcosystemEngine._world_step_claim_capacities.<locals>.set_capacity` | nested_function | `EcosystemEngine._world_step_claim_capacities.<locals>.set_capacity(key: str, value: int) -> None` |  |
| `EcosystemEngine._effective_body_capability` | method | `EcosystemEngine._effective_body_capability(self, actor_id: str, field: str) -> int` |  |
| `EcosystemEngine._effective_carry_capacity` | method | `EcosystemEngine._effective_carry_capacity(self, actor_id: str) -> int` |  |
| `EcosystemEngine._bind_physical_commitment` | method | `EcosystemEngine._bind_physical_commitment(self, actor_id: str, tick: int, supplied: Mapping[str, Any]) -> dict[str, Any]` |  |
| `EcosystemEngine._arrive_signal` | method | `EcosystemEngine._arrive_signal(self, actor_id: str, tick: int) -> tuple[dict[str, Any] \| None, dict[str, Any] \| None]` |  |
| `EcosystemEngine._build_observation` | method | `EcosystemEngine._build_observation(self, actor_id: str, signal: Mapping[str, Any] \| None, arrival_event: Mapping[str, Any] \| None) -> tuple[list[str], dict[str, Any], dict[str, Any] \| None]` |  |
| `EcosystemEngine._record_source_memory` | method | `EcosystemEngine._record_source_memory(self, *, actor_id: str, tick: int, observation_event: Mapping[str, Any], belief_event: Mapping[str, Any], source_transfer: Mapping[str, Any] \| None) -> dict[str, Any] \| None` |  |
| `EcosystemEngine._record_current_q` | method | `EcosystemEngine._record_current_q(self, *, actor_id: str, tick: int, signal: Mapping[str, Any] \| None, observation_event: Mapping[str, Any], interpretation_event: Mapping[str, Any]) -> tuple[dict[str, Any] \| None, dict[str, Any] \| None]` |  |
| `EcosystemEngine._build_candidates` | method | `EcosystemEngine._build_candidates(self, actor_id: str, tick: int, projection: Mapping[str, Any], q_trace: Mapping[str, Any] \| None) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], list[dict[str, Any]]]` | ⚠️ 巨型函数，见 @section 导航 |
| `EcosystemEngine._build_candidates.<locals>.add` | nested_function | `EcosystemEngine._build_candidates.<locals>.add(candidate: dict[str, Any], spec: dict[str, Any]) -> None` |  |
| `EcosystemEngine._select_candidate` | method | `EcosystemEngine._select_candidate(self, actor_id: str, tick: int, candidates: list[Mapping[str, Any]]) -> dict[str, Any]` |  |
| `EcosystemEngine._select_candidate.<locals>.band` | nested_function | `EcosystemEngine._select_candidate.<locals>.band(candidate: Mapping[str, Any]) -> int` |  |
| `EcosystemEngine._operation_is_feasible` | method | `EcosystemEngine._operation_is_feasible(self, actor_id: str, spec: Mapping[str, Any]) -> tuple[bool, str]` | ⚠️ 巨型函数，见 @section 导航 |
| `EcosystemEngine._apply_operation` | method | `EcosystemEngine._apply_operation(self, actor_id: str, tick: int, settlement_event_id: str, spec: Mapping[str, Any]) -> bool` | ⚠️ 巨型函数，见 @section 导航 |
| `EcosystemEngine._transfer_resource` | method | `EcosystemEngine._transfer_resource(self, *, tick: int, actor_id: str, settlement_event_id: str, resource: str, source_account_id: str, destination_account_id: str, amount: int, operation_domain: str, location_id: str \| None) -> dict[str, Any]` |  |
| `EcosystemEngine._update_body_after_turn` | method | `EcosystemEngine._update_body_after_turn(self, actor_id: str, tick: int, settlement_event_id: str, consumed: bool) -> None` |  |
| `EcosystemEngine._last_actor_fact` | method | `EcosystemEngine._last_actor_fact(self, actor_id: str) -> str` |  |
| `EcosystemEngine._last_account_fact` | method | `EcosystemEngine._last_account_fact(self, account_id: str) -> str` |  |
| `EcosystemEngine.record_resident_body_injury` | method | `EcosystemEngine.record_resident_body_injury(self, *, actor_id: str, magnitude_u64: int, direct_cause: str, cause_event_id: str) -> dict[str, Any]` |  |
| `EcosystemEngine.record_epistemic_observation` | method | `EcosystemEngine.record_epistemic_observation(self, *, actor_id: str, observed_event_id: str, projection: Mapping[str, Any], belief_key: str, belief_value: Any, certainty_u64: int) -> dict[str, Any]` |  |
| `EcosystemEngine.settle_environment_transfer` | method | `EcosystemEngine.settle_environment_transfer(self, *, source_account_id: str, destination_account_id: str, resource: str, amount: int, condition: str='declared-physical-relocation') -> dict[str, Any]` |  |

## 调用对象内部节点（@section）

| 所属调用对象 | 节点标记 | 说明 |
|---|---|---|
| `EcosystemEngine._prepare_actor_turn` | `@section:turn_signal_and_boundary` | 装载本步信号并建立私有决策边界 |
| `EcosystemEngine._prepare_actor_turn` | `@section:turn_observation_and_belief` | 生成观察、解释与局部情境信念 |
| `EcosystemEngine._prepare_actor_turn` | `@section:turn_memory_and_current_cue` | 记录来源记忆与当前信号线索 |
| `EcosystemEngine._prepare_actor_turn` | `@section:turn_candidate_envelope` | 汇集普通候选、记忆贡献与可供性 |
| `EcosystemEngine._prepare_actor_turn` | `@section:turn_candidate_commitments` | 绑定候选的物理承诺与身体效果承诺 |
| `EcosystemEngine._prepare_actor_turn` | `@section:turn_selection_and_schedule` | 选择候选并构造即时或世界步调度结果 |
| `EcosystemEngine._build_candidates` | `@section:survival_and_local_resource_candidates` | 构造进食、就地取食与资源采集候选 |
| `EcosystemEngine._build_candidates` | `@section:care_transfer_candidates` | 构造面向同场依赖者的资源转移候选 |
| `EcosystemEngine._build_candidates` | `@section:received_signal_candidates` | 构造查看请求与回应请求的可供性 |
| `EcosystemEngine._build_candidates` | `@section:shortage_expression_candidates` | 构造资源短缺的物理信号候选 |
| `EcosystemEngine._build_candidates` | `@section:adjacent_movement_candidates` | 构造基于相邻场景的移动候选 |
| `EcosystemEngine._build_candidates` | `@section:remain_fallback_candidate` | 保留原地观察的兜底候选 |

## 文件级节点（@section）

| 节点标记 | 说明 |
|---|---|
| `@section:runtime_primitives` | 世界步冲突声明、阶段结果与基础候选构造 |
| `@section:engine_bootstrap_and_replay` | 引擎创建、事件回放、快照与推进入口 |
| `@section:resident_relation_evidence_ports` | M6 私有来源、归因、边更新与只读投影 |
| `@section:resident_coordination_evidence_ports` | M7B person-authored, read-only evidence |
| `@section:resident_threat_ports` | M7A private intent and observer-scoped read draft |
| `@section:resident_information_ports` | P1 显式感知、消息、送达、转告、生命周期与只读视图 |
| `@section:world_step_barrier_pipeline` | 同步世界步的冻结快照、统一仲裁、结算与事实发布 |
| `@section:lifecycle_and_environment` | 生命周期结算与环境资源损耗 |
| `@section:actor_turn_pipeline` | 单居民行动的准备、尝试、结算与发布 |
| `@section:resident_learning_ingest_and_lifecycle` | M5 来源摄取、修订、衰退与历史保留 |
| `@section:resident_agency_prepare_chain` | M4A Need→Goal→candidate→feasibility→comparison |
| `@section:perception_memory_and_candidates` | 信号到达、观察、记忆与候选行动生成 |
| `@section:operation_feasibility_and_effects` | 行动物理校验、事实执行与身体副作用 |
| `@section:controlled_external_ports` | 受控观察与环境转移的外部接口 |
