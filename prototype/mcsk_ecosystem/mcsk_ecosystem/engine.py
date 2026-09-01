"""Deterministic tick runtime for the evidence-first text society ecosystem."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from .canonical import keyed_u64, sha256_json
from .civilization import (
    CivilizationRuntime,
    actor_motion_has_external_body_block,
    body_blocks_released_by_actor_motion,
    carried_mass,
    object_accessible,
    object_total_mass,
    resolve_object_context,
    visible_signal_projection,
)
from .contracts import EVENT_SCHEMA_VERSION_V1, RESIDENT_ACTION_EVENT_SCHEMA_VERSION
from .errors import ContractViolation
from .intent import (
    CandidateChoiceDriver,
    IntentDriver,
    copy_validated_candidate_choice,
    copy_validated_directive,
    validate_candidate_choice_driver_identity,
    validate_intent_driver_identity,
)
from .journal import EventJournal
from .memory import SourceMemoryAdapter
from .model import (
    RESIDENT_ACTION_CONFIG_SCHEMA_VERSION,
    RESIDENT_BODY_CONFIG_SCHEMA_VERSION,
    RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
    WORLD_STEP_CONFIG_SCHEMA_VERSIONS,
    WORLD_STEP_RUNTIME_MODE,
    build_initial_payload,
    clone_config,
    default_config,
    validate_config,
)
from .movement import (
    MAX_U64,
    WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
    MovementValidationError,
    compute_move_progress,
    directed_edge_id,
)
from .scheduler import (
    ConflictClaim,
    PreparedAction,
    WorldStepContext,
    rank_claims,
)
from .resident_action import RESIDENT_ACTION_FOUNDATION_STATUS
from .resident_agency import (
    RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
    RESIDENT_AGENCY_EVENT_SCHEMA_VERSION,
    assess_candidate_feasibility,
    compare_agency_candidates,
    derive_need_signals,
    generate_agency_candidates,
    pack_ref as agency_pack_ref,
    transition_goals,
)
from .resident_adult import (
    EVIDENCE_REVISION_EXPLORATION_OPENNESS,
    GOAL_PERSISTENCE_SWITCH_COST,
    PACK_KIND_PERSONALITY,
    PACK_KIND_RULE_SEEDS,
    RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
    RESIDENT_ADULT_EVENT_SCHEMA_VERSION,
    modulate_comparison_evidence,
    modulate_goal_persistence_policy,
    pack_ref as adult_pack_ref,
    project_rule_to_agency_knowledge,
    rule_is_callable,
)
from .resident_body import (
    CALIBRATION_MODE,
    RESIDENT_BODY_EVENT_SCHEMA_VERSION,
    RESIDENT_BODY_EXPOSURE_SCHEMA_VERSION,
    RESIDENT_BODY_SUPPORT_FACT_SCHEMA_VERSION,
    build_body_transition_payload,
    fatal_body_reason,
    pack_ref,
)
from .resident_ecology import (
    ECOLOGY_RESOURCES,
    RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION,
    RESIDENT_ECOLOGY_EXPOSURE_SCHEMA_VERSION,
    RESIDENT_ECOLOGY_TRANSFORMATION_SCHEMA_VERSION,
    deterministic_activity_risk,
    location_thermal_contribution,
    pack_ref as ecology_pack_ref,
    recipe_by_id,
    source_by_id,
)
from .resident_learning import (
    EPISTEMIC_NATURALISTIC_RULE,
    PACK_KIND_MEMORY_LIFECYCLE as PACK_KIND_LEARNING_MEMORY_LIFECYCLE,
    PACK_KIND_SOURCE_LINEAGE as PACK_KIND_LEARNING_SOURCE_LINEAGE,
    PACK_KIND_UPDATE_REVISION as PACK_KIND_LEARNING_UPDATE_REVISION,
    RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
    RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
    RULE_ACTIVE as LEARNING_RULE_ACTIVE,
    SOURCE_DIRECT_OUTCOME,
    SOURCE_EXPRESSION_OR_RECORD,
    SOURCE_OBSERVED_DEMONSTRATION,
    adapt_demonstrated_spec,
    build_learning_source,
    decay_learning_rule,
    form_learning_rule,
    import_m4b_rule,
    instantiate_record_template,
    pack_ref as learning_pack_ref,
    project_learning_rule_to_agency_knowledge,
    recalled_learning_rules,
    revise_learning_rule,
    source_template_by_id,
    supersede_learning_rule,
)
from .resident_relation import (
    PACK_KIND_CARE_ACTION_COST as PACK_KIND_RELATION_CARE_ACTION_COST,
    PACK_KIND_EVIDENCE_UPDATE as PACK_KIND_RELATION_EVIDENCE_UPDATE,
    PACK_KIND_LIFECYCLE_HYSTERESIS as PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS,
    RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
    RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
    apply_relation_delta,
    build_care_candidate,
    build_care_fact,
    build_relation_avoid_candidate,
    build_relation_read_projection,
    build_relation_resource_cooperation_candidate,
    build_relation_attribution,
    build_relation_source,
    build_request_care_candidate,
    decay_relation_estimate,
    relation_component_key,
)
from .resident_coordination import (
    PACK_KIND_CERTIFICATE_WINDOW as PACK_KIND_COORDINATION_CERTIFICATE_WINDOW,
    PACK_KIND_DELIVERY_RESPONSE as PACK_KIND_COORDINATION_DELIVERY_RESPONSE,
    PACK_KIND_INTEGRATION as PACK_KIND_COORDINATION_INTEGRATION,
    PACK_KIND_PARTICIPATION_AFFILIATION as PACK_KIND_COORDINATION_PARTICIPATION_AFFILIATION,
    RESPONSE_KINDS as COORDINATION_RESPONSE_KINDS,
    RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
    RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
    build_coordination_proposal,
    build_coordination_read_projection,
)
from .resident_threat import (
    CONTACT_EVADED,
    CONTACT_HIT,
    DIMENSION_FEAR,
    DIMENSION_GRIEVANCE,
    DIMENSION_OBEDIENCE,
    EVENT_ATTRIBUTION_RECORDED as THREAT_ATTRIBUTION_RECORDED,
    EVENT_CONTACT_RESOLVED as THREAT_CONTACT_RESOLVED,
    EVENT_EDGE_UPDATED as THREAT_EDGE_UPDATED,
    EVENT_INTENT_RECORDED as THREAT_INTENT_RECORDED,
    EVENT_INTERPRETATION_RECORDED as THREAT_INTERPRETATION_RECORDED,
    EVENT_LIFECYCLE_CHANGED as THREAT_LIFECYCLE_CHANGED,
    EVENT_OBSERVATION_RECORDED as THREAT_OBSERVATION_RECORDED,
    EVENT_OPTIONS_GENERATED as THREAT_OPTIONS_GENERATED,
    EVENT_RESPONSE_SETTLED as THREAT_RESPONSE_SETTLED,
    PACK_KIND_ATTRIBUTION as PACK_KIND_THREAT_ATTRIBUTION,
    PACK_KIND_CONTACT as PACK_KIND_THREAT_CONTACT,
    PACK_KIND_INTERPRETATION as PACK_KIND_THREAT_INTERPRETATION,
    PACK_KIND_RESPONSE_OPTIONS as PACK_KIND_THREAT_RESPONSE_OPTIONS,
    RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
    RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
    THREAT_RESPONSE_OPTIONS,
    apply_threat_delta,
    build_threat_attribution,
    build_threat_intent,
    build_threat_interpretation,
    build_threat_observation,
    build_threat_read_projection,
    deterministic_option_order,
    decay_threat_estimate,
    encode_threat_trace,
    parse_threat_trace,
    resolve_contact,
)
from .resident_parent import (
    RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
    RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
    adapt_m7a_event_for_coordination,
    resident_parent_calibration_values,
    resolve_resident_parent_effective_adult_rule_pack,
    resolve_resident_parent_effective_agency_pack,
    resolve_resident_parent_effective_learning_memory_pack,
)
from .resident_information import (
    EVENT_DIRECT_INTERACTION_RECORDED as INFORMATION_DIRECT_INTERACTION_RECORDED,
    EVENT_FACT_OBSERVED as INFORMATION_FACT_OBSERVED,
    EVENT_MESSAGE_DELIVERED as INFORMATION_MESSAGE_DELIVERED,
    EVENT_MESSAGE_PUBLISHED as INFORMATION_MESSAGE_PUBLISHED,
    EVENT_MESSAGE_RELAYED as INFORMATION_MESSAGE_RELAYED,
    EVENT_PRIVATE_LIFECYCLE_RECORDED as INFORMATION_PRIVATE_LIFECYCLE_RECORDED,
    EVENT_PUBLIC_LIFECYCLE_RECORDED as INFORMATION_PUBLIC_LIFECYCLE_RECORDED,
    EVENT_RECEIPT_RECORDED as INFORMATION_RECEIPT_RECORDED,
    EVENT_SUBJECT_REVISED as INFORMATION_SUBJECT_REVISED,
    PERSONAL_OBSERVATION_SCHEMA_VERSION,
    RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
    actor_context_before_sequence as information_actor_context_before_sequence,
    build_fact_source_record,
    build_information_read_projection,
    build_information_read_request,
    build_information_read_source,
    public_content_from_signal,
    source_space_id as information_source_space_id,
    stable_record_id as information_record_id,
)
from .state import StateReducer


# @section:runtime_primitives - 世界步冲突声明、阶段结果与基础候选构造
def _unique(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def _contextualize_parent_relation_comparison_evidence(
    *,
    evidence: Mapping[str, Any],
    physical_commitment: Mapping[str, Any],
    active_goal: Mapping[str, Any] | None,
    goal_event_id: str,
) -> dict[str, Any]:
    """Do not treat an unrelated social action as progress on a body Goal.

    Parent relation candidates remain ordinary autonomous alternatives.  The
    only current relation operation that can progress its owner's body Goal is
    a care request while that owner's active Goal is injury.  Other relation
    operations keep their costs and risks but cannot win a lethal body window
    by borrowing an unrelated ``progress_kind``.
    """

    contextualized = deepcopy(dict(evidence))
    if active_goal is None:
        return contextualized
    operation_domain = physical_commitment.get("operation_domain")
    contributing_domain = (
        "injury" if operation_domain == "relation_care_request" else None
    )
    if contributing_domain == active_goal.get("domain"):
        return contextualized
    contextualized["progress_kind"] = "none"
    contextualized["time_to_effect_ticks"] = None
    contextualized["evidence_event_ids"] = _unique(
        [*contextualized["evidence_event_ids"], goal_event_id]
    )
    return contextualized


def _claim_payloads(claims: Iterable[ConflictClaim]) -> list[dict[str, Any]]:
    return [
        {
            "conflict_key": claim.conflict_key,
            "mode": claim.mode,
            "amount_u64": claim.amount_u64,
        }
        for claim in claims
    ]


def _same_physical_context(left: Mapping[str, Any], right: Mapping[str, Any]) -> bool:
    """Bodies can interact directly only in the same location and enclosure."""

    return (
        left["location_id"] == right["location_id"]
        and left.get("space_id") == right.get("space_id")
    )


def _object_subtree_ids(
    state: Mapping[str, Any],
    object_id: str,
) -> set[str]:
    """Return an object's physical subtree for blocker release/validation."""

    result = {object_id}
    changed = True
    while changed:
        changed = False
        for child_id, child in state.get("objects", {}).items():
            if (
                child_id not in result
                and child["location"]["kind"] == "inside_object"
                and child["location"]["id"] in result
            ):
                result.add(child_id)
                changed = True
    return result


def _account_physical_context(
    state: Mapping[str, Any], account_id: str
) -> dict[str, Any]:
    account = state["accounts"][account_id]
    if account["account_kind"] == "sink":
        return {"kind": "sink", "location_id": None, "space_id": None}
    if account["account_kind"] == "actor":
        actor = state["actors"][account["owner_id"]]
        return {
            "kind": "actor_body",
            "location_id": actor["location_id"],
            "space_id": actor.get("space_id"),
        }
    return {
        "kind": "ambient_account",
        "location_id": account["location_id"],
        "space_id": None,
    }


def _candidate(
    *,
    signature: str,
    primitive: str,
    operation_intent: str,
    local_change: str,
    expected_observable: str,
    target_actor_id: str,
) -> dict[str, Any]:
    return {
        "signature": signature,
        "primitives": [primitive],
        "operation_intent": operation_intent,
        "local_change": local_change,
        "expected_observable": expected_observable,
        "target_actor_id": target_actor_id,
    }


@dataclass(frozen=True)
class _PreparedActorTurn:
    """Private preparation result retained until a scheduler settles the step."""

    actor_id: str
    tick: int
    decision_id: str
    candidate_signature: str
    selection_event_id: str
    location_id: str
    physical_commitment: dict[str, Any]
    body_effect_commitments: tuple[dict[str, Any], ...]
    scheduled_action: PreparedAction | None


@dataclass(frozen=True)
class _AttemptedActorTurn:
    prepared: _PreparedActorTurn
    attempt_event_id: str
    feasible: bool
    reason: str
    physically_feasible: bool
    conflict_admitted: bool


@dataclass(frozen=True)
class _SettledActorTurn:
    attempted: _AttemptedActorTurn
    settlement_event_id: str


class _WorldStepCivilizationGuard:
    """Fail closed when legacy single-actor time APIs are used with config-v3."""

    def decide(self, *_args: Any, **_kwargs: Any) -> None:
        raise ContractViolation(
            "civilization.decide is disabled in world_step_v1; use EcosystemEngine.advance"
        )

    def elapse(self, *_args: Any, **_kwargs: Any) -> None:
        raise ContractViolation(
            "civilization.elapse is disabled in world_step_v1; use EcosystemEngine.advance"
        )

    def __getattr__(self, name: str) -> Any:
        raise ContractViolation(
            f"civilization.{name} is unavailable in world_step_v1 until its prepared-command path is integrated"
        )


# @section:engine_bootstrap_and_replay - 引擎创建、事件回放、快照与推进入口
class EcosystemEngine:
    """A single-writer runtime; every state change is applied from one journal event."""

    def __init__(
        self,
        *,
        config: Mapping[str, Any],
        journal: EventJournal,
        reducer: StateReducer,
        root_event_id: str,
        latest_time_event_id: str,
        snapshots: list[dict[str, Any]] | None = None,
        intent_driver: IntentDriver | None = None,
        candidate_choice_driver: CandidateChoiceDriver | None = None,
    ) -> None:
        self.config = clone_config(config)
        self.journal = journal
        self.reducer = reducer
        self.root_event_id = root_event_id
        self.latest_time_event_id = latest_time_event_id
        self.memory = SourceMemoryAdapter()
        self.snapshots = [] if snapshots is None else deepcopy(snapshots)
        self.intent_driver = intent_driver
        self.candidate_choice_driver = candidate_choice_driver
        self._private_event_hashes: dict[str, list[str]] = {
            actor_id: [] for actor_id in self.reducer.state["actors"]  # type: ignore[index]
        }
        for event in self.journal.export():
            if event["scope"] == "private":
                self._private_event_hashes.setdefault(event["owner_actor_id"], []).append(event["event_hash"])
        self._has_civilization_layer = "civilization" in self.config
        self._world_step_enabled = (
            self.config.get("schema_version") in WORLD_STEP_CONFIG_SCHEMA_VERSIONS
            and self.config.get("runtime_mode") == WORLD_STEP_RUNTIME_MODE
        )
        self._resident_action_foundation_only = (
            self.config.get("schema_version")
            == RESIDENT_ACTION_CONFIG_SCHEMA_VERSION
            and self.config.get("resident_action", {}).get("foundation_status")
            == RESIDENT_ACTION_FOUNDATION_STATUS
        )
        self._resident_body_enabled = (
            self.config.get("schema_version")
            in {
                RESIDENT_BODY_CONFIG_SCHEMA_VERSION,
                RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
                RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
                RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
                RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
                RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
                RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
                RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
                RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
                RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
            }
        )
        self._resident_ecology_enabled = (
            self.config.get("schema_version")
            in {
                RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
                RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
                RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
                RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
                RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
                RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
                RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
                RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
                RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
            }
        )
        self._resident_agency_enabled = (
            self.config.get("schema_version")
            in {
                RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
                RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
                RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
                RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
                RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
                RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
                RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
                RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
            }
        )
        self._resident_adult_enabled = (
            self.config.get("schema_version")
            in {
                RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
                RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
                RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
                RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
                RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
                RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
                RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
            }
        )
        self._resident_learning_enabled = (
            self.config.get("schema_version")
            in {
                RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
                RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
                RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
                RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
                RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
                RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
            }
        )
        self._resident_relation_enabled = self.config.get("schema_version") in {
            RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
            RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
            RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
            RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
            RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
        }
        self._resident_threat_enabled = self.config.get("schema_version") in {
            RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
            RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
            RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
        }
        self._resident_coordination_enabled = self.config.get("schema_version") in {
            RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
            RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
            RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
        }
        self._resident_parent_enabled = self.config.get("schema_version") in {
            RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
            RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
        }
        self._resident_information_enabled = (
            self.config.get("schema_version")
            == RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION
        )
        self._resident_parent_calibration = (
            resident_parent_calibration_values(self.config["resident_parent"])
            if self._resident_parent_enabled
            else None
        )
        self._resident_parent_effective_agency_pack = (
            resolve_resident_parent_effective_agency_pack(
                self.config["resident_parent"],
                self.config["resident_agency"],
            )
            if self._resident_parent_enabled
            else None
        )
        self._resident_parent_effective_adult_rule_pack = (
            resolve_resident_parent_effective_adult_rule_pack(
                self.config["resident_parent"],
                self.config["resident_adult"],
            )
            if self._resident_parent_enabled
            else None
        )
        self._resident_parent_effective_learning_memory_pack = (
            resolve_resident_parent_effective_learning_memory_pack(
                self.config["resident_parent"],
                self.config["resident_learning"],
            )
            if self._resident_parent_enabled
            else None
        )
        if self._resident_information_enabled:
            if (
                self.journal.event_schema_version
                != RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION
                or self.reducer.state is None
                or self.reducer.state.get("schema_version")
                != RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION
            ):
                raise ContractViolation(
                    "config-v14 requires exact state-v14/event-v12 binding"
                )
        if self.intent_driver is not None and not self._world_step_enabled:
            raise ContractViolation(
                "scripted intent drivers are available only in config-v3 World Step mode"
            )
        if self.candidate_choice_driver is not None and not self._resident_agency_enabled:
            raise ContractViolation(
                "candidate choice drivers are available only in config-v7/v8 agency mode"
            )
        self.civilization: CivilizationRuntime | _WorldStepCivilizationGuard | None
        if self._world_step_enabled:
            self.civilization = _WorldStepCivilizationGuard()
        elif self._has_civilization_layer:
            self.civilization = CivilizationRuntime(self)
        else:
            self.civilization = None

    @classmethod
    def create(
        cls,
        config: Mapping[str, Any] | None = None,
        *,
        intent_driver: IntentDriver | None = None,
        candidate_choice_driver: CandidateChoiceDriver | None = None,
    ) -> "EcosystemEngine":
        supplied = default_config() if config is None else clone_config(config)
        validate_config(supplied)
        journal = EventJournal(
            cycle_ticks=supplied["cycle_ticks"],
            event_schema_version=(
                RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION
                else RESIDENT_PARENT_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_PARENT_CONFIG_SCHEMA_VERSION
                else RESIDENT_THREAT_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_THREAT_CONFIG_SCHEMA_VERSION
                else RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION
                else RESIDENT_RELATION_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_RELATION_CONFIG_SCHEMA_VERSION
                else RESIDENT_LEARNING_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION
                else RESIDENT_ADULT_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_ADULT_CONFIG_SCHEMA_VERSION
                else RESIDENT_AGENCY_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION
                else RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION
                else RESIDENT_BODY_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_BODY_CONFIG_SCHEMA_VERSION
                else RESIDENT_ACTION_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_ACTION_CONFIG_SCHEMA_VERSION
                else EVENT_SCHEMA_VERSION_V1
            ),
        )
        reducer = StateReducer()
        event = journal.prepare(
            tick=0,
            phase="initial",
            kind="world_initialized",
            actor_id="system:world",
            scope="world",
            parent_event_ids=[],
            payload=build_initial_payload(supplied),
            location_id=None,
        )
        reducer.apply(event)
        journal.commit_prepared(event)
        engine = cls(
            config=supplied,
            journal=journal,
            reducer=reducer,
            root_event_id=event["event_id"],
            latest_time_event_id=event["event_id"],
            intent_driver=intent_driver,
            candidate_choice_driver=candidate_choice_driver,
        )
        if engine._has_civilization_layer:
            runtime = (
                engine.civilization
                if isinstance(engine.civilization, CivilizationRuntime)
                else CivilizationRuntime(engine)
            )
            runtime.bootstrap_initial_facts()
        if engine._resident_agency_enabled:
            engine._bootstrap_agency_knowledge()
        if engine._resident_adult_enabled:
            engine._bootstrap_adult_foundation()
        if engine._resident_learning_enabled:
            engine._bootstrap_learning_foundation()
        engine.capture_snapshot()
        return engine

    @classmethod
    def from_events(
        cls,
        config: Mapping[str, Any],
        events: Iterable[Mapping[str, Any]],
        *,
        intent_driver: IntentDriver | None = None,
        candidate_choice_driver: CandidateChoiceDriver | None = None,
    ) -> "EcosystemEngine":
        supplied = clone_config(config)
        validate_config(supplied)
        journal = EventJournal.replay(
            events,
            cycle_ticks=supplied["cycle_ticks"],
            event_schema_version=(
                RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION
                else RESIDENT_PARENT_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_PARENT_CONFIG_SCHEMA_VERSION
                else RESIDENT_THREAT_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_THREAT_CONFIG_SCHEMA_VERSION
                else RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION
                else RESIDENT_RELATION_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_RELATION_CONFIG_SCHEMA_VERSION
                else RESIDENT_LEARNING_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION
                else RESIDENT_ADULT_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_ADULT_CONFIG_SCHEMA_VERSION
                else RESIDENT_AGENCY_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION
                else RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION
                else RESIDENT_BODY_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_BODY_CONFIG_SCHEMA_VERSION
                else RESIDENT_ACTION_EVENT_SCHEMA_VERSION
                if supplied["schema_version"]
                == RESIDENT_ACTION_CONFIG_SCHEMA_VERSION
                else EVENT_SCHEMA_VERSION_V1
            ),
        )
        replayed_events = journal.export()
        reducer = StateReducer.replay(replayed_events)
        root = replayed_events[0]
        if root["payload"] != build_initial_payload(supplied):
            raise ContractViolation("restored world root does not exactly match the supplied config")
        time_events = [
            event
            for event in replayed_events
            if event["kind"] == "time_advanced"
        ]
        latest_time = root if not time_events else time_events[-1]
        engine = cls(
            config=supplied,
            journal=journal,
            reducer=reducer,
            root_event_id=root["event_id"],
            latest_time_event_id=latest_time["event_id"],
            intent_driver=intent_driver,
            candidate_choice_driver=candidate_choice_driver,
        )
        engine.capture_snapshot()
        return engine

    @property
    def current_tick(self) -> int:
        assert self.reducer.state is not None
        return self.reducer.state["tick"]

    @property
    def state(self) -> dict[str, Any]:
        return self.reducer.snapshot()

    def capture_snapshot(self) -> dict[str, Any]:
        snapshot = self.reducer.snapshot()
        record = {
            "schema_version": "mcsk-ecosystem-snapshot-v1",
            "tick": snapshot["tick"],
            "sequence": self.reducer.last_sequence,
            "journal_head_hash": self.journal.head_hash,
            "state_hash": sha256_json(snapshot),
            "state": snapshot,
        }
        if not self.snapshots or self.snapshots[-1]["sequence"] != record["sequence"]:
            self.snapshots.append(record)
        return deepcopy(record)

    def advance(self, ticks: int = 1, *, snapshot_interval: int = 100) -> dict[str, Any]:
        self._advance_in_place(
            ticks,
            snapshot_interval=snapshot_interval,
            capture_snapshots=True,
        )
        return self.state

    def _advance_in_place(
        self,
        ticks: int,
        *,
        snapshot_interval: int,
        capture_snapshots: bool,
    ) -> None:
        """Run the ordinary engine path without requiring a returned copy.

        Acceptance auditing uses ``capture_snapshots=False`` and explicitly
        captures its frozen Step 12 snapshot.  The default public ``advance``
        contract remains unchanged.
        """

        if not isinstance(ticks, int) or isinstance(ticks, bool) or ticks < 0:
            raise ContractViolation("ticks must be a non-negative integer")
        if not isinstance(snapshot_interval, int) or isinstance(snapshot_interval, bool) or snapshot_interval <= 0:
            raise ContractViolation("snapshot_interval must be positive")
        if not isinstance(capture_snapshots, bool):
            raise ContractViolation("capture_snapshots must be boolean")
        if ticks and self._resident_action_foundation_only:
            raise ContractViolation(
                "resident-action config-v4 is FOUNDATION_ONLY; no behavior packet is authorized"
            )
        if ticks and self._world_step_enabled:
            self._validate_intent_driver_binding()
            self._validate_candidate_choice_driver_binding()
        for tick in range(self.current_tick + 1, self.current_tick + ticks + 1):
            if self._world_step_enabled:
                self._advance_world_step_one(tick)
            else:
                self._advance_one(tick)
            if capture_snapshots and tick % snapshot_interval == 0:
                self.capture_snapshot()
        if capture_snapshots and ticks and (
            not self.snapshots or self.snapshots[-1]["tick"] != self.current_tick
        ):
            self.capture_snapshot()

    def _validate_intent_driver_binding(self) -> None:
        """Validate the config-bound driver before the first advance write."""

        metadata = self.config["game_read"]
        expected_driver_id = metadata["scripted_intent_driver_id"]
        expected_script_sha256 = metadata["intent_script_sha256"]
        if (
            self._resident_body_enabled
            and not self._resident_agency_enabled
            and expected_driver_id is None
        ):
            raise ContractViolation(
                "M3A/M3B reference runs require an explicit preregistered scripted intent driver"
            )
        if expected_driver_id is None:
            if self.intent_driver is not None:
                raise ContractViolation(
                    "config does not authorize a scripted intent driver"
                )
            return
        if self.intent_driver is None:
            raise ContractViolation(
                "config requires its bound scripted intent driver before advance"
            )
        validate_intent_driver_identity(
            self.intent_driver,
            expected_driver_id=expected_driver_id,
            expected_script_sha256=expected_script_sha256,
        )

    def _validate_candidate_choice_driver_binding(self) -> None:
        """Validate the optional signature-only M4A input policy before writes."""

        if not self._resident_agency_enabled:
            if self.candidate_choice_driver is not None:
                raise ContractViolation(
                    "config does not authorize a candidate choice driver"
                )
            return
        if self.candidate_choice_driver is None:
            return
        assert self.reducer.state is not None
        selected_pack = (
            self._resident_parent_effective_agency_pack
            or self.reducer.state["resident_agency"]["selected_pack"]
        )
        policy = selected_pack["values"]["choice_input_policy"]
        validate_candidate_choice_driver_identity(
            self.candidate_choice_driver,
            expected_driver_id=policy["driver_id"],
            expected_policy_sha256=policy["policy_sha256"],
            expected_player_actor_id=policy["player_actor_id"],
        )

    def _bootstrap_agency_knowledge(self) -> None:
        """Seed fixture-bound survival affordances as actor-private evidence."""

        assert self.reducer.state is not None
        agency_state = self.reducer.state["resident_agency"]
        selected_pack = (
            self._resident_parent_effective_agency_pack
            or agency_state["selected_pack"]
        )
        selected_pack_ref = (
            agency_pack_ref(selected_pack)
            if self._resident_parent_enabled
            else agency_state["pack_ref"]
        )
        for actor_id, knowledge_items in sorted(
            selected_pack["values"]["knowledge_seeds_by_actor"].items()
        ):
            actor = self.reducer.state["actors"][actor_id]
            if (
                self._resident_adult_enabled
                and self.reducer.state["resident_adult"]["actors"][actor_id][
                    "adult_seed_eligible"
                ]
            ):
                continue
            self._commit(
                tick=0,
                phase="initial",
                kind="agency_knowledge_seeded",
                actor_id=actor_id,
                scope="private",
                owner_actor_id=actor_id,
                parents=[self.root_event_id],
                payload={
                    "actor_id": actor_id,
                    "knowledge_items": deepcopy(knowledge_items),
                    "pack_ref": deepcopy(selected_pack_ref),
                },
                location_id=actor["location_id"],
            )

    def _bootstrap_adult_foundation(self) -> None:
        """Seed explicit capable-adult priors and rules; dependents stay empty."""

        assert self.reducer.state is not None
        adult_state = self.reducer.state["resident_adult"]
        personality_pack = adult_state["selected_packs"][PACK_KIND_PERSONALITY]
        rule_pack = (
            self._resident_parent_effective_adult_rule_pack
            or adult_state["selected_packs"][PACK_KIND_RULE_SEEDS]
        )
        priors_by_actor = personality_pack["values"]["priors_by_actor"]
        rules_by_actor = rule_pack["values"]["rules_by_actor"]
        for actor_id in sorted(priors_by_actor):
            actor = self.reducer.state["actors"][actor_id]
            if actor["stage"] != "capable":
                raise ContractViolation(
                    "M4B adult bootstrap cannot seed a dependent actor"
                )
            self._commit(
                tick=0,
                phase="initial",
                kind="adult_personality_seeded",
                actor_id=actor_id,
                scope="private",
                owner_actor_id=actor_id,
                parents=[self.root_event_id],
                payload={
                    "actor_id": actor_id,
                    "priors": deepcopy(priors_by_actor[actor_id]),
                    "pack_ref": deepcopy(adult_state["pack_refs"][PACK_KIND_PERSONALITY]),
                    "initialization_source": "adult_initialization_prior",
                },
                location_id=actor["location_id"],
            )
            self._commit(
                tick=0,
                phase="initial",
                kind="adult_rules_seeded",
                actor_id=actor_id,
                scope="private",
                owner_actor_id=actor_id,
                parents=[self.root_event_id],
                payload={
                    "actor_id": actor_id,
                    "rules": deepcopy(rules_by_actor[actor_id]),
                    "pack_ref": deepcopy(
                        adult_pack_ref(rule_pack)
                        if self._resident_parent_enabled
                        else adult_state["pack_refs"][PACK_KIND_RULE_SEEDS]
                    ),
                },
                location_id=actor["location_id"],
            )

    def _effective_learning_memory_pack_and_ref(
        self,
    ) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
        """Resolve the v13 memory overlay without changing M5 execution refs."""

        assert self.reducer.state is not None
        learning_state = self.reducer.state["resident_learning"]
        if self._resident_parent_effective_learning_memory_pack is not None:
            pack = self._resident_parent_effective_learning_memory_pack
            return pack, learning_pack_ref(pack)
        return (
            learning_state["selected_packs"][
                PACK_KIND_LEARNING_MEMORY_LIFECYCLE
            ],
            learning_state["pack_refs"][
                PACK_KIND_LEARNING_MEMORY_LIFECYCLE
            ],
        )

    def _bootstrap_learning_foundation(self) -> None:
        """Import each frozen M4B rule through one explicit private event."""

        assert self.reducer.state is not None
        learning_state = self.reducer.state["resident_learning"]
        refs = learning_state["pack_refs"]
        _, memory_pack_ref = self._effective_learning_memory_pack_and_ref()
        for actor_id, adult_actor in sorted(
            self.reducer.state["resident_adult"]["actors"].items()
        ):
            if not adult_actor["rules"]:
                continue
            adult_rule_event_id = adult_actor["rule_event_id"]
            if adult_rule_event_id is None:
                raise ContractViolation("M5 import requires the M4B adult-rule head")
            actor = self.reducer.state["actors"][actor_id]
            for adult_rule in adult_actor["rules"]:
                imported = import_m4b_rule(
                    adult_rule,
                    actor_id=actor_id,
                    adult_rule_event_id=adult_rule_event_id,
                    tick=0,
                )
                self._commit(
                    tick=0,
                    phase="initial",
                    kind="resident_rule_imported",
                    actor_id=actor_id,
                    scope="private",
                    owner_actor_id=actor_id,
                    parents=[adult_rule_event_id],
                    payload={
                        "actor_id": actor_id,
                        "adult_rule_id": adult_rule["rule_id"],
                        "adult_rule_event_id": adult_rule_event_id,
                        "rule": imported,
                        "pack_refs": {
                            PACK_KIND_LEARNING_MEMORY_LIFECYCLE: deepcopy(
                                memory_pack_ref
                            ),
                            PACK_KIND_LEARNING_UPDATE_REVISION: deepcopy(
                                refs[PACK_KIND_LEARNING_UPDATE_REVISION]
                            ),
                        },
                    },
                    location_id=actor["location_id"],
                )

    def _commit(
        self,
        *,
        tick: int,
        phase: str,
        kind: str,
        actor_id: str,
        scope: str,
        parents: Iterable[str],
        payload: Mapping[str, Any],
        owner_actor_id: str | None = None,
        location_id: str | None = None,
    ) -> dict[str, Any]:
        event = self.journal.prepare(
            tick=tick,
            phase=phase,
            kind=kind,
            actor_id=actor_id,
            scope=scope,
            parent_event_ids=_unique(parents),
            payload=payload,
            owner_actor_id=owner_actor_id,
            location_id=location_id,
        )
        # The journal has not changed yet. Reducer handlers validate before their
        # first mutation; a successful apply makes commit_prepared infallible in
        # this single-writer runtime.
        self.reducer.apply(event)
        committed = self.journal.commit_prepared(event)
        if scope == "private":
            self._private_event_hashes.setdefault(owner_actor_id or "", []).append(committed["event_hash"])
        return committed

    # @section:resident_relation_evidence_ports - M6 私有来源、归因、边更新与只读投影
    def record_resident_relation_evidence(
        self,
        *,
        owner_actor_id: str,
        target_actor_id: str,
        evidence_event_ids: Iterable[str],
        stage: str,
        root_source_id: str,
        observed_outcome: str,
        dimension: str,
        domain: str | None,
        outcome_code: str,
        interpretation: str,
    ) -> dict[str, dict[str, Any]]:
        """Commit one actor-private source→attribution→directed-edge chain."""

        if not self._resident_relation_enabled:
            raise ContractViolation("resident relation evidence requires config-v10")
        assert self.reducer.state is not None
        state = self.reducer.state
        if owner_actor_id not in state["actors"] or target_actor_id not in state["actors"]:
            raise ContractViolation("resident relation evidence names an unknown actor")
        if owner_actor_id == target_actor_id:
            raise ContractViolation("resident relation evidence must target another actor")
        evidence_ids = _unique(evidence_event_ids)
        if not evidence_ids:
            raise ContractViolation("resident relation evidence requires explicit lineage")
        evidence_pack = state["resident_relation"]["selected_packs"][
            PACK_KIND_RELATION_EVIDENCE_UPDATE
        ]
        lifecycle_pack = state["resident_relation"]["selected_packs"][
            PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS
        ]
        deltas = evidence_pack["values"]["update_deltas_i64"]
        if dimension not in deltas or outcome_code not in deltas[dimension]:
            raise ContractViolation(
                "resident relation outcome is not registered for the selected dimension"
            )
        delta = deltas[dimension][outcome_code]
        tick = state["tick"]
        location_id = state["actors"][owner_actor_id]["location_id"]
        identity = sha256_json(
            {
                "owner_actor_id": owner_actor_id,
                "target_actor_id": target_actor_id,
                "evidence_event_ids": evidence_ids,
                "stage": stage,
                "root_source_id": root_source_id,
                "observed_outcome": observed_outcome,
                "dimension": dimension,
                "domain": domain,
                "outcome_code": outcome_code,
                "interpretation": interpretation,
                "tick": tick,
            }
        )[:20]
        source = build_relation_source(
            source_id=f"relation-source:{identity}",
            owner_actor_id=owner_actor_id,
            target_actor_id=target_actor_id,
            stage=stage,
            root_source_id=root_source_id,
            evidence_event_ids=evidence_ids,
            observed_outcome=observed_outcome,
            domain=domain or dimension,
            payload={
                "evidence_event_ids": evidence_ids,
                "observed_outcome": observed_outcome,
                "domain": domain,
            },
        )
        source_event = self._commit(
            tick=tick,
            phase="remember",
            kind="resident_relation_source_recorded",
            actor_id=owner_actor_id,
            scope="private",
            owner_actor_id=owner_actor_id,
            parents=evidence_ids,
            payload={
                "source": source,
                "pack_ref": deepcopy(
                    state["resident_relation"]["pack_refs"][
                        PACK_KIND_RELATION_EVIDENCE_UPDATE
                    ]
                ),
            },
            location_id=location_id,
        )
        attribution = build_relation_attribution(
            attribution_id=f"relation-attribution:{identity}",
            owner_actor_id=owner_actor_id,
            target_actor_id=target_actor_id,
            dimension=dimension,
            domain=domain,
            interpretation=interpretation,
            source_event_id=source_event["event_id"],
            root_source_id=root_source_id,
            delta_i64=delta,
            strength_u64=abs(delta),
        )
        attribution_event = self._commit(
            tick=tick,
            phase="believe",
            kind="resident_relation_attribution_recorded",
            actor_id=owner_actor_id,
            scope="private",
            owner_actor_id=owner_actor_id,
            parents=[source_event["event_id"]],
            payload={
                "attribution": attribution,
                "source_event_id": source_event["event_id"],
                "pack_ref": deepcopy(
                    state["resident_relation"]["pack_refs"][
                        PACK_KIND_RELATION_EVIDENCE_UPDATE
                    ]
                ),
            },
            location_id=location_id,
        )
        key = relation_component_key(dimension, domain)
        actor_relation = state["resident_relation"]["actors"][owner_actor_id]
        edge = actor_relation["edges"].get(target_actor_id)
        component = None if edge is None else edge["components"].get(key)
        before = 0 if component is None else component["estimate_i64"]
        prior_roots = [] if component is None else component["independent_root_source_ids"]
        previous_head_event_id = None if component is None else component["last_event_id"]
        outcome = apply_relation_delta(
            before_estimate_i64=before,
            attribution=attribution,
            evidence_pack=evidence_pack,
            lifecycle_pack=lifecycle_pack,
            prior_root_source_ids=prior_roots,
        )
        edge_event = self._commit(
            tick=tick,
            phase="remember",
            kind="resident_relation_edge_updated",
            actor_id=owner_actor_id,
            scope="private",
            owner_actor_id=owner_actor_id,
            parents=[
                attribution_event["event_id"],
                *([previous_head_event_id] if previous_head_event_id is not None else []),
            ],
            payload={
                "owner_actor_id": owner_actor_id,
                "target_actor_id": target_actor_id,
                "component_key": key,
                "dimension": dimension,
                "domain": domain,
                **outcome,
                "source_event_id": source_event["event_id"],
                "attribution_event_id": attribution_event["event_id"],
                "previous_head_event_id": previous_head_event_id,
                "pack_refs": {
                    PACK_KIND_RELATION_EVIDENCE_UPDATE: deepcopy(
                        state["resident_relation"]["pack_refs"][
                            PACK_KIND_RELATION_EVIDENCE_UPDATE
                        ]
                    ),
                    PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS: deepcopy(
                        state["resident_relation"]["pack_refs"][
                            PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS
                        ]
                    ),
                },
            },
            location_id=location_id,
        )
        return {
            "source_event": source_event,
            "attribution_event": attribution_event,
            "edge_event": edge_event,
        }

    # @section:resident_coordination_evidence_ports - M7B person-authored, read-only evidence
    def _coordination_proposal_record(self, proposal_event_id: str) -> dict[str, Any]:
        if not self._resident_coordination_enabled:
            raise ContractViolation("resident coordination evidence requires config-v12/v13")
        event = self.journal.get(proposal_event_id)
        if event["kind"] != "resident_coordination_proposal_recorded":
            raise ContractViolation("coordination proposal event ID has the wrong kind")
        return event

    def record_coordination_proposal(
        self,
        *,
        proposer_actor_id: str,
        proposal_id: str,
        domain: str,
        presentation_kind: str,
        recipient_actor_ids: Iterable[str],
        requested_operations: Iterable[str],
        carrier_event_id: str,
        claim_text: str,
        success_observables: Iterable[str],
        failure_observables: Iterable[str],
        source_event_ids: Iterable[str] = (),
        active_from_tick: int | None = None,
        expires_after_tick: int | None = None,
        replaced_proposal_id: str | None = None,
    ) -> dict[str, Any]:
        """Record one person's public proposal without granting command authority."""

        if not self._resident_coordination_enabled:
            raise ContractViolation("resident coordination proposal requires config-v12/v13")
        assert self.reducer.state is not None
        state = self.reducer.state
        if proposer_actor_id not in state["actors"]:
            raise ContractViolation("coordination proposer is unknown")
        carrier = self.journal.get(carrier_event_id)
        if carrier["kind"] not in {"signal_emitted", "physical_object_seeded"}:
            raise ContractViolation(
                "coordination proposal carrier must be a physical signal or object"
            )
        tick = state["tick"]
        active = tick if active_from_tick is None else active_from_tick
        expires = tick + 8 if expires_after_tick is None else expires_after_tick
        sources = _unique(source_event_ids)
        if carrier["kind"] == "physical_object_seeded" and not any(
            self.journal.get(event_id)["kind"] == "action_settled"
            and self.journal.get(event_id)["actor_id"] == proposer_actor_id
            for event_id in sources
        ):
            raise ContractViolation(
                "an object-carried proposal requires the proposer's settled ordinary action"
            )
        proposal = build_coordination_proposal(
            proposal_id=proposal_id,
            proposer_actor_id=proposer_actor_id,
            domain=domain,
            presentation_kind=presentation_kind,
            recipient_actor_ids=_unique(recipient_actor_ids),
            requested_operations=_unique(requested_operations),
            carrier_event_id=carrier_event_id,
            source_event_ids=sources,
            success_observables=_unique(success_observables),
            failure_observables=_unique(failure_observables),
            claim_text_sha256=sha256_json({"claim_text": claim_text}),
            active_from_tick=active,
            expires_after_tick=expires,
            replaced_proposal_id=replaced_proposal_id,
        )
        coordination = state["resident_coordination"]
        return self._commit(
            tick=tick,
            phase="believe",
            kind="resident_coordination_proposal_recorded",
            actor_id=proposer_actor_id,
            scope="world",
            parents=[carrier_event_id, *sources],
            payload={
                "proposal": proposal,
                "pack_refs": {
                    PACK_KIND_COORDINATION_INTEGRATION: deepcopy(
                        coordination["pack_refs"][PACK_KIND_COORDINATION_INTEGRATION]
                    ),
                    PACK_KIND_COORDINATION_DELIVERY_RESPONSE: deepcopy(
                        coordination["pack_refs"][
                            PACK_KIND_COORDINATION_DELIVERY_RESPONSE
                        ]
                    ),
                },
            },
            location_id=state["actors"][proposer_actor_id]["location_id"],
        )

    def record_coordination_response(
        self,
        *,
        recipient_actor_id: str,
        proposal_event_id: str,
        delivery_event_id: str,
        response_world_evidence_event_id: str,
        response_kind: str,
        interpretation_code: str,
        public_commitment: str,
        forced_presence_only: bool = False,
        belief_head_event_ids: Iterable[str] = (),
        relation_head_event_ids: Iterable[str] = (),
        m7a_evidence_event_ids: Iterable[str] = (),
    ) -> dict[str, dict[str, Any]]:
        """Commit separate receipt, private interpretation, public response, and memory."""

        proposal_event = self._coordination_proposal_record(proposal_event_id)
        assert self.reducer.state is not None
        state = self.reducer.state
        if recipient_actor_id not in state["actors"]:
            raise ContractViolation("coordination response actor is unknown")
        if response_kind not in COORDINATION_RESPONSE_KINDS:
            raise ContractViolation("coordination response kind is unknown")
        if not isinstance(forced_presence_only, bool):
            raise ContractViolation("forced-presence marker must be boolean")
        proposal_payload = proposal_event["payload"]["proposal"]
        if recipient_actor_id not in proposal_payload["recipient_actor_ids"]:
            raise ContractViolation("coordination response actor was not a proposal recipient")
        delivery = self.journal.get(delivery_event_id)
        response_evidence = self.journal.get(response_world_evidence_event_id)
        delivery_is_valid = (
            delivery["kind"] == "signal_arrived"
            and delivery["payload"].get("recipient_actor_id") == recipient_actor_id
            and proposal_payload["carrier_event_id"] in delivery["parent_event_ids"]
        ) or (
            delivery["kind"] == "observation_recorded"
            and delivery["actor_id"] == recipient_actor_id
            and proposal_payload["carrier_event_id"]
            in delivery["payload"].get("observed_event_ids", [])
        ) or (
            delivery["kind"] == "physical_object_seeded"
            and delivery["event_id"] == proposal_payload["carrier_event_id"]
            and delivery["location_id"]
            == state["actors"][recipient_actor_id]["location_id"]
        )
        if not delivery_is_valid:
            raise ContractViolation(
                "coordination response lacks this recipient's delivery evidence"
            )
        if (
            response_evidence["kind"] not in {"signal_emitted", "action_settled"}
            or response_evidence["actor_id"] != recipient_actor_id
            or response_evidence["sequence"] <= proposal_event["sequence"]
        ):
            raise ContractViolation(
                "coordination response requires the recipient's later ordinary action"
            )
        m7a_ids = _unique(m7a_evidence_event_ids)
        if m7a_ids and not self._resident_parent_enabled:
            raise ContractViolation(
                "standalone M7B fails closed without the parent M7A adapter"
            )
        adapter_records = [
            adapt_m7a_event_for_coordination(
                self.journal.get(event_id), observer_actor_id=recipient_actor_id
            )
            for event_id in m7a_ids
        ]
        belief_heads = _unique(belief_head_event_ids)
        relation_heads = _unique(relation_head_event_ids)
        for event_id in belief_heads:
            head = self.journal.get(event_id)
            if head["owner_actor_id"] != recipient_actor_id or head["kind"] not in {
                "belief_updated",
                "resident_rule_imported",
                "resident_rule_formed",
                "resident_rule_revised",
                "resident_rule_lifecycle_changed",
            }:
                raise ContractViolation(
                    "coordination belief head is not private to the recipient"
                )
        for event_id in relation_heads:
            head = self.journal.get(event_id)
            if head["owner_actor_id"] != recipient_actor_id or head["kind"] not in {
                "resident_relation_edge_updated",
                "resident_relation_lifecycle_changed",
            }:
                raise ContractViolation(
                    "coordination relation head is not private to the recipient"
                )
        tick = state["tick"]
        pack_ref_value = deepcopy(
            state["resident_coordination"]["pack_refs"][
                PACK_KIND_COORDINATION_DELIVERY_RESPONSE
            ]
        )
        reception = self._commit(
            tick=tick,
            phase="observe",
            kind="resident_coordination_received",
            actor_id=recipient_actor_id,
            scope="private",
            owner_actor_id=recipient_actor_id,
            parents=[proposal_event_id, delivery_event_id],
            payload={
                "proposal_id": proposal_event["payload"]["proposal"]["proposal_id"],
                "proposal_event_id": proposal_event_id,
                "delivery_event_id": delivery_event_id,
                "forced_presence_only": forced_presence_only,
                "pack_ref": pack_ref_value,
            },
            location_id=state["actors"][recipient_actor_id]["location_id"],
        )
        interpretation = self._commit(
            tick=tick,
            phase="interpret",
            kind="resident_coordination_interpreted",
            actor_id=recipient_actor_id,
            scope="private",
            owner_actor_id=recipient_actor_id,
            parents=[
                proposal_event_id,
                reception["event_id"],
                *belief_heads,
                *relation_heads,
                *m7a_ids,
            ],
            payload={
                "proposal_id": proposal_event["payload"]["proposal"]["proposal_id"],
                "proposal_event_id": proposal_event_id,
                "received_event_id": reception["event_id"],
                "interpretation_code": interpretation_code,
                "belief_head_event_ids": belief_heads,
                "relation_head_event_ids": relation_heads,
                "m7a_evidence_event_ids": m7a_ids,
                "m7a_evidence_adapter_records": adapter_records,
                "pack_ref": pack_ref_value,
            },
            location_id=state["actors"][recipient_actor_id]["location_id"],
        )
        response_claim = self._commit(
            tick=tick,
            phase="believe",
            kind="resident_coordination_response_claimed",
            actor_id=recipient_actor_id,
            scope="world",
            parents=[proposal_event_id, response_world_evidence_event_id],
            payload={
                "proposal_id": proposal_event["payload"]["proposal"]["proposal_id"],
                "proposal_event_id": proposal_event_id,
                "response_kind": response_kind,
                "response_world_evidence_event_id": response_world_evidence_event_id,
                "public_commitment_sha256": sha256_json(
                    {"public_commitment": public_commitment}
                ),
            },
            location_id=state["actors"][recipient_actor_id]["location_id"],
        )
        response_record = self._commit(
            tick=tick,
            phase="remember",
            kind="resident_coordination_response_recorded",
            actor_id=recipient_actor_id,
            scope="private",
            owner_actor_id=recipient_actor_id,
            parents=[proposal_event_id, interpretation["event_id"], response_claim["event_id"]],
            payload={
                "proposal_id": proposal_event["payload"]["proposal"]["proposal_id"],
                "proposal_event_id": proposal_event_id,
                "interpretation_event_id": interpretation["event_id"],
                "response_claim_event_id": response_claim["event_id"],
                "response_kind": response_kind,
                "pack_ref": pack_ref_value,
            },
            location_id=state["actors"][recipient_actor_id]["location_id"],
        )
        return {
            "reception_event": reception,
            "interpretation_event": interpretation,
            "response_claim_event": response_claim,
            "response_record_event": response_record,
        }

    def record_coordination_participation(
        self,
        *,
        participant_actor_id: str,
        proposal_event_id: str,
        ordinary_action_settlement_event_id: str,
        ordinary_fact_event_ids: Iterable[str],
        cost_kind: str = "main-action-time",
        cost_evidence_event_ids: Iterable[str] = (),
    ) -> dict[str, Any]:
        """Reference a completed ordinary action; this method performs no action itself."""

        proposal_event = self._coordination_proposal_record(proposal_event_id)
        assert self.reducer.state is not None
        state = self.reducer.state
        settlement = self.journal.get(ordinary_action_settlement_event_id)
        facts = _unique(ordinary_fact_event_ids)
        costs = _unique(
            [ordinary_action_settlement_event_id, *facts, *cost_evidence_event_ids]
        )
        return self._commit(
            tick=state["tick"],
            phase="remember",
            kind="resident_coordination_participation_recorded",
            actor_id=participant_actor_id,
            scope="world",
            parents=[proposal_event_id, ordinary_action_settlement_event_id, *facts, *costs],
            payload={
                "proposal_id": proposal_event["payload"]["proposal"]["proposal_id"],
                "proposal_event_id": proposal_event_id,
                "ordinary_action_settlement_event_id": ordinary_action_settlement_event_id,
                "ordinary_fact_event_ids": facts,
                "operation": settlement["payload"].get("operation"),
                "cost_kind": cost_kind,
                "cost_evidence_event_ids": costs,
                "pack_ref": deepcopy(
                    state["resident_coordination"]["pack_refs"][
                        PACK_KIND_COORDINATION_PARTICIPATION_AFFILIATION
                    ]
                ),
            },
            location_id=state["actors"][participant_actor_id]["location_id"],
        )

    def record_affiliation_claim(
        self,
        *,
        actor_id: str,
        proposal_event_id: str,
        transition: str,
        world_evidence_event_id: str,
        claim_text: str,
    ) -> dict[str, Any]:
        """Record a person's join/exit/outside claim without moving that person."""

        proposal_event = self._coordination_proposal_record(proposal_event_id)
        assert self.reducer.state is not None
        state = self.reducer.state
        return self._commit(
            tick=state["tick"],
            phase="believe",
            kind="resident_affiliation_claim_recorded",
            actor_id=actor_id,
            scope="world",
            parents=[proposal_event_id, world_evidence_event_id],
            payload={
                "proposal_id": proposal_event["payload"]["proposal"]["proposal_id"],
                "proposal_event_id": proposal_event_id,
                "transition": transition,
                "world_evidence_event_id": world_evidence_event_id,
                "claim_commitment_sha256": sha256_json({"claim_text": claim_text}),
                "pack_ref": deepcopy(
                    state["resident_coordination"]["pack_refs"][
                        PACK_KIND_COORDINATION_PARTICIPATION_AFFILIATION
                    ]
                ),
            },
            location_id=state["actors"][actor_id]["location_id"],
        )

    def record_coordination_outcome(
        self,
        *,
        proposer_actor_id: str,
        proposal_event_id: str,
        outcome_kind: str,
        participation_event_ids: Iterable[str],
        world_evidence_event_ids: Iterable[str],
        claim_text: str,
    ) -> dict[str, Any]:
        """Record the proposer's sourced outcome claim, never an objective miracle."""

        proposal_event = self._coordination_proposal_record(proposal_event_id)
        assert self.reducer.state is not None
        state = self.reducer.state
        participation_ids = _unique(participation_event_ids)
        evidence_ids = _unique(world_evidence_event_ids)
        return self._commit(
            tick=state["tick"],
            phase="believe",
            kind="resident_coordination_outcome_recorded",
            actor_id=proposer_actor_id,
            scope="world",
            parents=[proposal_event_id, *participation_ids, *evidence_ids],
            payload={
                "proposal_id": proposal_event["payload"]["proposal"]["proposal_id"],
                "proposal_event_id": proposal_event_id,
                "outcome_kind": outcome_kind,
                "participation_event_ids": participation_ids,
                "world_evidence_event_ids": evidence_ids,
                "claim_commitment_sha256": sha256_json({"claim_text": claim_text}),
                "pack_ref": deepcopy(
                    state["resident_coordination"]["pack_refs"][
                        PACK_KIND_COORDINATION_PARTICIPATION_AFFILIATION
                    ]
                ),
            },
            location_id=state["actors"][proposer_actor_id]["location_id"],
        )

    def _advance_one(self, tick: int) -> None:
        time_event = self._commit(
            tick=tick,
            phase="time",
            kind="time_advanced",
            actor_id="system:clock",
            scope="world",
            parents=[self.latest_time_event_id],
            payload={"to_tick": tick},
        )
        self.latest_time_event_id = time_event["event_id"]
        if self._resident_relation_enabled:
            self._decay_resident_relations(tick, time_event["event_id"])
        if self._resident_threat_enabled:
            self._decay_resident_threat(tick, time_event["event_id"])
        self._run_lifecycle(tick, time_event["event_id"])
        self._run_environment_loss(tick, time_event["event_id"])
        living = sorted(actor_id for actor_id, actor in self.reducer.state["actors"].items() if actor["alive"])  # type: ignore[index]
        if living:
            actor_id = living[(tick - 1) % len(living)]
            self._actor_turn(actor_id, tick, time_event["event_id"])

    def _effective_parent_location_affordance(
        self,
        *,
        location_id: str,
        environment: Mapping[str, Any],
        field: str,
    ) -> bool:
        """Resolve one parent-only calibrated affordance from committed config."""

        base = bool(environment[field])
        if self._resident_parent_calibration is None:
            return base
        override = self._resident_parent_calibration[
            "location_affordance_overrides"
        ].get(location_id, {})
        return bool(override.get(field, base))

    def _decay_resident_relations(self, tick: int, time_event_id: str) -> None:
        assert self.reducer.state is not None
        relation = self.reducer.state["resident_relation"]
        lifecycle_pack = relation["selected_packs"][
            PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS
        ]
        interval = lifecycle_pack["values"]["decay_interval_ticks"]
        if self._resident_parent_calibration is not None:
            interval = self._resident_parent_calibration[
                "relation_memory_decay_interval_ticks"
            ]
        due: list[tuple[str, str, str, dict[str, Any]]] = []
        for owner_actor_id, actor_state in sorted(relation["actors"].items()):
            for target_actor_id, edge in sorted(actor_state["edges"].items()):
                for component_key, component in sorted(edge["components"].items()):
                    if (
                        component["estimate_i64"] != 0
                        and tick - component["last_update_tick"] >= interval
                    ):
                        due.append(
                            (
                                owner_actor_id,
                                target_actor_id,
                                component_key,
                                deepcopy(component),
                            )
                        )
        for owner_actor_id, target_actor_id, component_key, component in due:
            after = decay_relation_estimate(
                before_estimate_i64=component["estimate_i64"],
                lifecycle_pack=lifecycle_pack,
            )
            self._commit(
                tick=tick,
                phase="lifecycle",
                kind="resident_relation_lifecycle_changed",
                actor_id=owner_actor_id,
                scope="private",
                owner_actor_id=owner_actor_id,
                parents=[time_event_id, component["last_event_id"]],
                payload={
                    "owner_actor_id": owner_actor_id,
                    "target_actor_id": target_actor_id,
                    "component_key": component_key,
                    "dimension": component["dimension"],
                    "domain": component["domain"],
                    "before_estimate_i64": component["estimate_i64"],
                    "after_estimate_i64": after,
                    "previous_head_event_id": component["last_event_id"],
                    "transition": "decayed-toward-zero",
                    "pack_ref": deepcopy(
                        relation["pack_refs"][
                            PACK_KIND_RELATION_LIFECYCLE_HYSTERESIS
                        ]
                    ),
                },
                location_id=self.reducer.state["actors"][owner_actor_id][
                    "location_id"
                ],
            )

    def _decay_resident_threat(self, tick: int, time_event_id: str) -> None:
        assert self.reducer.state is not None
        threat = self.reducer.state["resident_threat"]
        pack = threat["selected_packs"][PACK_KIND_THREAT_ATTRIBUTION]
        interval = pack["values"]["decay_interval_ticks"]
        due: list[tuple[str, dict[str, Any]]] = []
        for owner_actor_id, actor_state in sorted(threat["actors"].items()):
            for edge in sorted(
                actor_state["edges"].values(),
                key=lambda item: item["edge_key"],
            ):
                if (
                    edge["estimate_i64"] != 0
                    and tick - edge["last_update_tick"] >= interval
                ):
                    due.append((owner_actor_id, deepcopy(edge)))
        for owner_actor_id, edge in due:
            self._commit(
                tick=tick,
                phase="lifecycle",
                kind=THREAT_LIFECYCLE_CHANGED,
                actor_id=owner_actor_id,
                scope="private",
                owner_actor_id=owner_actor_id,
                parents=[time_event_id, edge["last_event_id"]],
                payload={
                    "owner_actor_id": owner_actor_id,
                    "target_actor_id": edge["target_actor_id"],
                    "edge_key": edge["edge_key"],
                    "dimension": edge["dimension"],
                    "before_estimate_i64": edge["estimate_i64"],
                    "after_estimate_i64": decay_threat_estimate(
                        before_estimate_i64=edge["estimate_i64"],
                        attribution_pack=pack,
                    ),
                    "previous_head_event_id": edge["last_event_id"],
                    "transition": "decayed-toward-zero",
                    "pack_ref": deepcopy(
                        threat["pack_refs"][PACK_KIND_THREAT_ATTRIBUTION]
                    ),
                },
                location_id=self.reducer.state["actors"][owner_actor_id][
                    "location_id"
                ],
            )

    def _public_world_projection(self) -> dict[str, Any]:
        """Return the physical/public state protected by the prepare barrier."""

        assert self.reducer.state is not None
        state = self.reducer.state
        excluded_fields = {
            "private",
            "journal_head_event_id",
            "journal_head_hash",
            "resident_body",
            "resident_agency",
            "resident_adult",
            "resident_learning",
            "resident_relation",
            "resident_threat",
            "resident_coordination",
            "resident_parent",
        }
        projection = {
            key: deepcopy(value)
            for key, value in state.items()
            if key not in excluded_fields
        }
        if "resident_body" in state:
            body_state = state["resident_body"]
            projection["resident_body_commitment_sha256"] = sha256_json(
                body_state
            )
        if "resident_agency" in state:
            agency_state = state["resident_agency"]
            projection["resident_agency_contract_commitment_sha256"] = sha256_json(
                {
                    "implementation_status": agency_state[
                        "implementation_status"
                    ],
                    "contract_hash": agency_state["contract_hash"],
                    "pack_ref": agency_state["pack_ref"],
                }
            )
        if "resident_adult" in state:
            adult_state = state["resident_adult"]
            projection["resident_adult_contract_commitment_sha256"] = sha256_json(
                {
                    "implementation_status": adult_state[
                        "implementation_status"
                    ],
                    "contract_hash": adult_state["contract_hash"],
                    "pack_refs": adult_state["pack_refs"],
                }
            )
        if "resident_learning" in state:
            learning_state = state["resident_learning"]
            projection["resident_learning_contract_commitment_sha256"] = sha256_json(
                {
                    "implementation_status": learning_state[
                        "implementation_status"
                    ],
                    "contract_hash": learning_state["contract_hash"],
                    "pack_refs": learning_state["pack_refs"],
                }
            )
        if "resident_relation" in state:
            relation_state = state["resident_relation"]
            projection["resident_relation_contract_commitment_sha256"] = sha256_json(
                {
                    "implementation_status": relation_state[
                        "implementation_status"
                    ],
                    "contract_hash": relation_state["contract_hash"],
                    "pack_refs": relation_state["pack_refs"],
                }
            )
        if "resident_threat" in state:
            threat_state = state["resident_threat"]
            projection["resident_threat_contract_commitment_sha256"] = sha256_json(
                {
                    "implementation_status": threat_state[
                        "implementation_status"
                    ],
                    "contract_hash": threat_state["contract_hash"],
                    "pack_refs": threat_state["pack_refs"],
                }
            )
        if "resident_coordination" in state:
            coordination_state = state["resident_coordination"]
            projection[
                "resident_coordination_contract_commitment_sha256"
            ] = sha256_json(
                {
                    "implementation_status": coordination_state[
                        "implementation_status"
                    ],
                    "contract_hash": coordination_state["contract_hash"],
                    "pack_refs": coordination_state["pack_refs"],
                }
            )
        if "resident_parent" in state:
            parent_state = state["resident_parent"]
            projection["resident_parent_contract_commitment_sha256"] = sha256_json(
                parent_state
            )
        return projection

    def _public_world_hash(self) -> str:
        return sha256_json(self._public_world_projection())

    def resident_relation_read_projection(
        self, *, audience_actor_id: str, recognizer_enabled: bool = False
    ) -> dict[str, Any]:
        if not self._resident_relation_enabled:
            raise ContractViolation("resident relation read draft requires config-v10")
        assert self.reducer.state is not None
        actor_state = self.reducer.state["resident_relation"]["actors"].get(
            audience_actor_id
        )
        if actor_state is None:
            raise ContractViolation("resident relation read audience is unknown")
        return build_relation_read_projection(
            audience_actor_id=audience_actor_id,
            actor_relation_state=actor_state,
            events=self.journal.export(),
            recognizer_enabled=recognizer_enabled,
        )

    # @section:resident_threat_ports - M7A private intent and observer-scoped read draft
    def record_resident_threat_intent(
        self,
        *,
        issuer_actor_id: str,
        target_actor_id: str,
        wording_token: str,
        resource: str = "food",
        amount_u64: int = 1,
        capability_object_id: str | None = None,
    ) -> dict[str, Any]:
        if not self._resident_threat_enabled:
            raise ContractViolation("resident threat intent requires config-v11/v13")
        assert self.reducer.state is not None
        state = self.reducer.state
        if issuer_actor_id not in state["actors"] or target_actor_id not in state["actors"]:
            raise ContractViolation("resident threat intent names an unknown actor")
        identity = sha256_json(
            {
                "issuer_actor_id": issuer_actor_id,
                "target_actor_id": target_actor_id,
                "wording_token": wording_token,
                "resource": resource,
                "amount_u64": amount_u64,
                "capability_object_id": capability_object_id,
                "tick": self.current_tick,
                "prior_count": len(state["resident_threat"]["actors"][issuer_actor_id]["intents"]),
            }
        )[:20]
        intent = build_threat_intent(
            intent_id=f"threat-intent:{identity}",
            issuer_actor_id=issuer_actor_id,
            target_actor_id=target_actor_id,
            wording_token=wording_token,
            demand_kind="transfer_resource",
            resource=resource,
            amount_u64=amount_u64,
            capability_object_id=capability_object_id,
        )
        return self._commit(
            tick=self.current_tick,
            phase="believe",
            kind=THREAT_INTENT_RECORDED,
            actor_id=issuer_actor_id,
            scope="private",
            owner_actor_id=issuer_actor_id,
            parents=[self.latest_time_event_id],
            payload={
                "intent": intent,
                "pack_ref": deepcopy(
                    state["resident_threat"]["pack_refs"][
                        PACK_KIND_THREAT_INTERPRETATION
                    ]
                ),
            },
            location_id=state["actors"][issuer_actor_id]["location_id"],
        )

    def record_resident_threat_resource_observation(
        self,
        *,
        observer_actor_id: str,
        target_actor_id: str,
        resource_event_id: str,
    ) -> dict[str, Any]:
        """Record one source-bound, actor-private observation of replenishment.

        The port observes a same-tick public transfer fact, never the target's
        current or private balance.  It reuses the existing M7A observation
        event and carries no attribution, recognition, or authority write.
        """

        if not self._resident_threat_enabled:
            raise ContractViolation("resource observation requires config-v11/v13")
        assert self.reducer.state is not None
        state = self.reducer.state
        observer = state["actors"].get(observer_actor_id)
        target = state["actors"].get(target_actor_id)
        if (
            observer is None
            or target is None
            or not observer["alive"]
            or not target["alive"]
            or observer_actor_id == target_actor_id
            or not _same_physical_context(observer, target)
        ):
            raise ContractViolation(
                "resource observation requires distinct living local actors"
            )
        source = self.journal.get(resource_event_id)
        payload = source.get("payload", {})
        if (
            source.get("kind") != "resource_transferred"
            or source.get("scope") != "world"
            or source.get("tick") != self.current_tick
            or payload.get("destination_account_id") != target["account_id"]
            or not isinstance(payload.get("resource"), str)
            or not payload["resource"]
            or not isinstance(payload.get("amount"), int)
            or payload["amount"] <= 0
        ):
            raise ContractViolation(
                "resource observation requires a same-tick transfer into the target account"
            )
        identity = sha256_json(
            {
                "observer_actor_id": observer_actor_id,
                "target_actor_id": target_actor_id,
                "resource_event_id": resource_event_id,
            }
        )[:20]
        observation = build_threat_observation(
            observation_id=f"threat-resource-observation:{identity}",
            owner_actor_id=observer_actor_id,
            subject_actor_id=target_actor_id,
            source_event_id=resource_event_id,
            root_source_id=f"threat-resource-root:{resource_event_id}",
            observed_outcome=(
                f"{payload['resource']}-entered-target-account"
            ),
        )
        return self._commit(
            tick=self.current_tick,
            phase="observe",
            kind=THREAT_OBSERVATION_RECORDED,
            actor_id=observer_actor_id,
            scope="private",
            owner_actor_id=observer_actor_id,
            parents=[resource_event_id],
            payload={
                "observation": observation,
                "pack_ref": deepcopy(
                    state["resident_threat"]["pack_refs"][
                        PACK_KIND_THREAT_ATTRIBUTION
                    ]
                ),
            },
            location_id=observer["location_id"],
        )

    def resident_threat_read_projection(
        self,
        *,
        audience_actor_id: str,
        presentation_profile: str = "abstract-minimal",
    ) -> dict[str, Any]:
        if not self._resident_threat_enabled:
            raise ContractViolation("resident threat read draft requires config-v11/v13")
        assert self.reducer.state is not None
        if audience_actor_id not in self.reducer.state["actors"]:
            raise ContractViolation("resident threat read audience is unknown")
        return build_threat_read_projection(
            state=self.reducer.state,
            audience_actor_id=audience_actor_id,
            presentation_profile=presentation_profile,
        )

    def resident_coordination_read_projection(
        self,
        *,
        audience_actor_id: str,
        recognizer_enabled: bool = True,
        label_overrides: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        if not self._resident_coordination_enabled:
            raise ContractViolation(
                "resident coordination read draft requires config-v12/v13"
            )
        assert self.reducer.state is not None
        if audience_actor_id not in self.reducer.state["actors"]:
            raise ContractViolation("resident coordination read audience is unknown")
        certificate_pack = self.reducer.state["resident_coordination"][
            "selected_packs"
        ][PACK_KIND_COORDINATION_CERTIFICATE_WINDOW]
        return build_coordination_read_projection(
            audience_actor_id=audience_actor_id,
            events=self.journal.export(),
            certificate_pack=certificate_pack,
            recognizer_enabled=recognizer_enabled,
            label_overrides=label_overrides,
        )

    # @section:resident_information_ports - P1 显式感知、消息、送达、转告、生命周期与只读视图
    def _require_resident_information(self) -> dict[str, Any]:
        if not self._resident_information_enabled:
            raise ContractViolation(
                "resident information P1 requires explicit config-v14"
            )
        assert self.reducer.state is not None
        information = self.reducer.state.get("resident_information")
        if not isinstance(information, dict):
            raise ContractViolation("resident information state-v14 is unavailable")
        return information

    @staticmethod
    def _information_wrapper_by_event(
        collection: Mapping[str, Mapping[str, Any]], event_id: str
    ) -> Mapping[str, Any] | None:
        return next(
            (
                wrapper
                for wrapper in collection.values()
                if wrapper.get("event_id") == event_id
            ),
            None,
        )

    def record_resident_information_visual_observation(
        self, *, observer_actor_id: str, source_event_id: str
    ) -> dict[str, Any]:
        """Record a same-tick visual observation from exact historical context."""

        self._require_resident_information()
        assert self.reducer.state is not None
        observer = self.reducer.state["actors"].get(observer_actor_id)
        if observer is None or not observer["alive"]:
            raise ContractViolation("P1 visual observer must be alive")
        source = self.journal.get(source_event_id)
        if source["tick"] != self.current_tick:
            raise ContractViolation(
                "P1 visual observation must be recorded in the fact's own tick"
            )
        events = self.journal.export()
        fact = build_fact_source_record(
            source,
            space_id=information_source_space_id(source, events),
        )
        context = information_actor_context_before_sequence(
            events, observer_actor_id, source["sequence"]
        )
        if context is None or (
            context["location_id"], context["space_id"]
        ) != (fact["location_id"], fact["space_id"]):
            raise ContractViolation(
                "P1 visual observer lacks exact fact-time perception context"
            )
        evidence_ids = [context["context_event_id"], source["event_id"]]
        observation_id = information_record_id(
            "observation",
            {
                "observer_actor_id": observer_actor_id,
                "source_event_id": source["event_id"],
                "source_event_hash": source["event_hash"],
            },
        )
        observation = {
            "schema_version": PERSONAL_OBSERVATION_SCHEMA_VERSION,
            "observation_id": observation_id,
            "observer_actor_id": observer_actor_id,
            "age_ticks_u64": context["age_ticks_u64"],
            "life_stage": context["life_stage"],
            "perception_mode": "visual_at_source",
            "observed_tick": source["tick"],
            "observed_sequence_u64": source["sequence"],
            "location_id": context["location_id"],
            "space_id": context["space_id"],
            "context_event_id": context["context_event_id"],
            "direct_source_event_id": source["event_id"],
            "perception_evidence_event_ids": evidence_ids,
            "fact_source_id": fact["fact_source_id"],
            "root_source_id": fact["root_source_id"],
            "content_commitment_sha256": sha256_json(fact["safe_summary"]),
            "uncertainty_status": "DIRECT_PERCEPTION_LIMITED",
        }
        return self._commit(
            tick=source["tick"],
            phase="observe",
            kind=INFORMATION_FACT_OBSERVED,
            actor_id=observer_actor_id,
            scope="private",
            owner_actor_id=observer_actor_id,
            parents=evidence_ids,
            payload={"fact_source": fact, "observation": observation},
            location_id=context["location_id"],
        )

    def _information_completed_signal(
        self, signal_emitted_event_id: str, *, actor_id: str
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        signal = self.journal.get(signal_emitted_event_id)
        settlements = [
            self.journal.get(parent_id)
            for parent_id in signal.get("parent_event_ids", [])
            if self.journal.get(parent_id)["kind"] == "action_settled"
        ]
        if (
            signal["kind"] != "signal_emitted"
            or signal["actor_id"] != actor_id
            or len(settlements) != 1
            or settlements[0]["actor_id"] != actor_id
            or settlements[0]["payload"].get("status") != "COMPLETED"
            or settlements[0]["payload"].get("physical_commitment", {}).get(
                "operation"
            )
            != "emit_signal"
        ):
            raise ContractViolation(
                "P1 Message requires the actor's completed emit_signal fact"
            )
        return signal, settlements[0]

    @staticmethod
    def _build_information_message_record(
        *,
        sender_actor_id: str,
        signal: Mapping[str, Any],
        settlement: Mapping[str, Any],
        fact: Mapping[str, Any],
        direct_source_event_id: str,
        predecessor: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        content = public_content_from_signal(signal)
        message_id = information_record_id(
            "message",
            {
                "signal_emitted_event_id": signal["event_id"],
                "root_source_id": fact["root_source_id"],
                "sender_actor_id": sender_actor_id,
            },
        )
        if predecessor is None:
            original_message_id = message_id
            predecessor_message_id = None
            relay_hop_u64 = 0
            actor_path = [sender_actor_id]
        else:
            if sender_actor_id in predecessor["actor_path"]:
                raise ContractViolation("P1 Relay actor path would form a cycle")
            original_message_id = predecessor["original_message_id"]
            predecessor_message_id = predecessor["message_id"]
            relay_hop_u64 = predecessor["relay_hop_u64"] + 1
            actor_path = [*predecessor["actor_path"], sender_actor_id]
        return {
            "schema_version": "mcsk-information-message-v1",
            "message_id": message_id,
            "message_type": "sourced_public_statement",
            "sender_actor_id": sender_actor_id,
            "public_content": content,
            "public_content_sha256": sha256_json(content),
            "truth_status": "PUBLIC_CLAIM_NOT_SETTLED_TRUTH",
            "fact_source_id": fact["fact_source_id"],
            "root_source_id": fact["root_source_id"],
            "direct_source_event_id": direct_source_event_id,
            "original_message_id": original_message_id,
            "predecessor_message_id": predecessor_message_id,
            "relay_hop_u64": relay_hop_u64,
            "actor_path": actor_path,
            "sent_tick": signal["tick"],
            "sent_sequence_u64": signal["sequence"],
            "location_id": signal["payload"]["location_id"],
            "space_id": signal["payload"].get("space_id"),
            "expires_tick": signal["payload"]["expires_tick"],
            "signal_emitted_event_id": signal["event_id"],
            "settled_action_event_id": settlement["event_id"],
        }

    def record_resident_information_message(
        self,
        *,
        sender_actor_id: str,
        observation_event_id: str,
        signal_emitted_event_id: str,
    ) -> dict[str, Any]:
        """Bind one already completed public signal to the sender's P1 observation."""

        information = self._require_resident_information()
        observation_wrapper = self._information_wrapper_by_event(
            information["observations"], observation_event_id
        )
        if observation_wrapper is None:
            raise ContractViolation("P1 Message requires a retained P1 observation")
        observation = observation_wrapper["record"]
        if observation["observer_actor_id"] != sender_actor_id:
            raise ContractViolation("P1 Message cannot consume another resident's observation")
        if (
            information["subject_status"].get(
                f"observation:{observation['observation_id']}"
            )
            != "active"
        ):
            raise ContractViolation("P1 Message observation is no longer active")
        fact_wrapper = information["fact_sources"].get(
            observation["fact_source_id"]
        )
        if fact_wrapper is None:
            raise ContractViolation("P1 Message observation FactSource is unavailable")
        fact = fact_wrapper["record"]
        signal, settlement = self._information_completed_signal(
            signal_emitted_event_id, actor_id=sender_actor_id
        )
        observation_event = self.journal.get(observation_event_id)
        if observation_event["sequence"] >= signal["sequence"]:
            raise ContractViolation("P1 Message send predates its observation")
        message = self._build_information_message_record(
            sender_actor_id=sender_actor_id,
            signal=signal,
            settlement=settlement,
            fact=fact,
            direct_source_event_id=observation_event_id,
            predecessor=None,
        )
        return self._commit(
            tick=signal["tick"],
            phase="believe",
            kind=INFORMATION_MESSAGE_PUBLISHED,
            actor_id=sender_actor_id,
            scope="world",
            parents=[
                fact["source_event_id"],
                observation_event_id,
                signal["event_id"],
                settlement["event_id"],
            ],
            payload={"fact_source": fact, "message": message},
            location_id=message["location_id"],
        )

    def record_resident_information_delivery(
        self, *, message_event_id: str, signal_arrived_event_id: str
    ) -> dict[str, Any]:
        """Bind one public Message to one exact per-recipient signal arrival."""

        self._require_resident_information()
        message_event = self.journal.get(message_event_id)
        if message_event["kind"] not in {
            INFORMATION_MESSAGE_PUBLISHED,
            INFORMATION_MESSAGE_RELAYED,
        }:
            raise ContractViolation("P1 Delivery requires a P1 Message event")
        message = message_event["payload"]["message"]
        information = self._require_resident_information()
        if (
            information["subject_status"].get(
                f"message:{message['message_id']}"
            )
            != "active"
        ):
            raise ContractViolation("P1 Delivery Message is no longer active")
        arrival = self.journal.get(signal_arrived_event_id)
        if arrival["kind"] != "signal_arrived":
            raise ContractViolation("P1 Delivery requires signal_arrived")
        recipient_actor_id = arrival["payload"].get("recipient_actor_id")
        signal = self.journal.get(message["signal_emitted_event_id"])
        if (
            not isinstance(recipient_actor_id, str)
            or arrival["payload"].get("signal_id")
            != signal["payload"].get("signal_id")
        ):
            raise ContractViolation("P1 Delivery arrival does not belong to this Message")
        delivery_id = information_record_id(
            "delivery",
            {
                "message_id": message["message_id"],
                "recipient_actor_id": recipient_actor_id,
            },
        )
        delivery = {
            "schema_version": "mcsk-information-delivery-v1",
            "delivery_id": delivery_id,
            "message_id": message["message_id"],
            "send_event_id": message_event_id,
            "signal_id": signal["payload"]["signal_id"],
            "signal_arrived_event_id": arrival["event_id"],
            "sender_actor_id": message["sender_actor_id"],
            "recipient_actor_id": recipient_actor_id,
            "delivered_tick": arrival["tick"],
            "delivered_sequence_u64": arrival["sequence"],
            "location_id": message["location_id"],
            "space_id": message["space_id"],
            "fact_source_id": message["fact_source_id"],
            "root_source_id": message["root_source_id"],
            "original_message_id": message["original_message_id"],
            "relay_hop_u64": message["relay_hop_u64"],
            "payload_commitment_sha256": message["public_content_sha256"],
            "passive": True,
            "major_action_count_delta_u64": 0,
        }
        return self._commit(
            tick=arrival["tick"],
            phase="observe",
            kind=INFORMATION_MESSAGE_DELIVERED,
            actor_id="system:channel",
            scope="world",
            parents=[message_event_id, arrival["event_id"]],
            payload={"delivery": delivery},
            location_id=message["location_id"],
        )

    def record_resident_information_receipt(
        self, *, delivery_event_id: str
    ) -> dict[str, Any]:
        """Record passive hearing only for the exact Delivery recipient."""

        information = self._require_resident_information()
        delivery_event = self.journal.get(delivery_event_id)
        if delivery_event["kind"] != INFORMATION_MESSAGE_DELIVERED:
            raise ContractViolation("P1 Receipt requires a P1 Delivery event")
        delivery = delivery_event["payload"]["delivery"]
        message_wrapper = information["messages"].get(delivery["message_id"])
        if message_wrapper is None:
            raise ContractViolation("P1 Receipt Message is unavailable")
        message = message_wrapper["record"]
        if (
            information["subject_status"].get(
                f"message:{message['message_id']}"
            )
            != "active"
        ):
            raise ContractViolation("P1 Receipt Message is no longer active")
        receipt_id = information_record_id(
            "receipt",
            {
                "delivery_id": delivery["delivery_id"],
                "recipient_actor_id": delivery["recipient_actor_id"],
            },
        )
        receipt = {
            "schema_version": "mcsk-information-receipt-v1",
            "receipt_id": receipt_id,
            "recipient_actor_id": delivery["recipient_actor_id"],
            "delivery_id": delivery["delivery_id"],
            "message_id": delivery["message_id"],
            "direct_source_event_id": delivery_event_id,
            "received_tick": delivery["delivered_tick"],
            "received_sequence_u64": delivery_event["sequence"],
            "location_id": delivery["location_id"],
            "space_id": delivery["space_id"],
            "fact_source_id": delivery["fact_source_id"],
            "root_source_id": delivery["root_source_id"],
            "original_message_id": delivery["original_message_id"],
            "public_content_sha256": message["public_content_sha256"],
            "perception_mode": "heard_by_explicit_delivery",
            "claim_truth_status": "UNVERIFIED",
            "passive": True,
            "major_action_count_delta_u64": 0,
        }
        return self._commit(
            tick=delivery["delivered_tick"],
            phase="observe",
            kind=INFORMATION_RECEIPT_RECORDED,
            actor_id=delivery["recipient_actor_id"],
            scope="private",
            owner_actor_id=delivery["recipient_actor_id"],
            parents=[delivery_event_id],
            payload={"receipt": receipt},
            location_id=delivery["location_id"],
        )

    def record_resident_information_delivery_and_receipt(
        self, *, message_event_id: str, signal_arrived_event_id: str
    ) -> dict[str, dict[str, Any]]:
        """Convenience port; it creates no action and preserves two explicit events."""

        delivery = self.record_resident_information_delivery(
            message_event_id=message_event_id,
            signal_arrived_event_id=signal_arrived_event_id,
        )
        receipt = self.record_resident_information_receipt(
            delivery_event_id=delivery["event_id"]
        )
        return {"delivery": delivery, "receipt": receipt}

    def record_resident_information_relay(
        self,
        *,
        relay_actor_id: str,
        prior_receipt_event_id: str,
        signal_emitted_event_id: str,
    ) -> dict[str, Any]:
        """Bind one later completed send to the relay actor's exact prior Receipt."""

        information = self._require_resident_information()
        receipt_wrapper = self._information_wrapper_by_event(
            information["receipts"], prior_receipt_event_id
        )
        if receipt_wrapper is None:
            raise ContractViolation("P1 Relay requires a retained prior Receipt")
        receipt = receipt_wrapper["record"]
        if receipt["recipient_actor_id"] != relay_actor_id:
            raise ContractViolation("P1 Relay actor did not receive the prior hop")
        if (
            information["subject_status"].get(
                f"receipt:{receipt['receipt_id']}"
            )
            != "active"
        ):
            raise ContractViolation("P1 Relay prior Receipt is no longer active")
        predecessor_wrapper = information["messages"].get(receipt["message_id"])
        fact_wrapper = information["fact_sources"].get(receipt["fact_source_id"])
        if predecessor_wrapper is None or fact_wrapper is None:
            raise ContractViolation("P1 Relay predecessor or FactSource is unavailable")
        predecessor = predecessor_wrapper["record"]
        fact = fact_wrapper["record"]
        if (
            information["subject_status"].get(
                f"message:{predecessor['message_id']}"
            )
            != "active"
        ):
            raise ContractViolation("P1 Relay predecessor Message is no longer active")
        signal, settlement = self._information_completed_signal(
            signal_emitted_event_id, actor_id=relay_actor_id
        )
        prior_receipt_event = self.journal.get(prior_receipt_event_id)
        if (
            prior_receipt_event["sequence"] >= signal["sequence"]
            or prior_receipt_event["tick"] >= signal["tick"]
        ):
            raise ContractViolation("P1 Relay send must be after its prior Receipt")
        message = self._build_information_message_record(
            sender_actor_id=relay_actor_id,
            signal=signal,
            settlement=settlement,
            fact=fact,
            direct_source_event_id=prior_receipt_event_id,
            predecessor=predecessor,
        )
        relay_id = information_record_id(
            "relay",
            {
                "prior_receipt_id": receipt["receipt_id"],
                "relay_message_id": message["message_id"],
            },
        )
        relay = {
            "schema_version": "mcsk-information-relay-v1",
            "relay_id": relay_id,
            "relay_actor_id": relay_actor_id,
            "prior_receipt_id": receipt["receipt_id"],
            "prior_receipt_event_id": prior_receipt_event_id,
            "predecessor_message_id": predecessor["message_id"],
            "relay_message_id": message["message_id"],
            "original_message_id": predecessor["original_message_id"],
            "fact_source_id": fact["fact_source_id"],
            "root_source_id": fact["root_source_id"],
            "relay_hop_u64": predecessor["relay_hop_u64"] + 1,
            "actor_path": deepcopy(message["actor_path"]),
            "hop_chain": deepcopy(receipt_wrapper["hop_chain"]),
            "relayed_tick": signal["tick"],
            "relayed_sequence_u64": signal["sequence"],
            "new_send_event_id": signal["event_id"],
            "settled_action_event_id": settlement["event_id"],
        }
        return self._commit(
            tick=signal["tick"],
            phase="believe",
            kind=INFORMATION_MESSAGE_RELAYED,
            actor_id=relay_actor_id,
            scope="world",
            parents=[
                fact["source_event_id"],
                prior_receipt_event_id,
                signal["event_id"],
                settlement["event_id"],
            ],
            payload={"fact_source": fact, "message": message, "relay": relay},
            location_id=message["location_id"],
        )

    def record_resident_information_direct_interaction(
        self, *, basis_kind: str, source_event_ids: Iterable[str]
    ) -> dict[str, Any]:
        """Derive two-party evidence only from real participation or delivery."""

        information = self._require_resident_information()
        source_ids = _unique(source_event_ids)
        sources = [self.journal.get(event_id) for event_id in source_ids]
        if basis_kind == "actual_co_participation":
            if len(sources) != 1:
                raise ContractViolation("co-participation requires one settled source")
            source = sources[0]
            payload = source["payload"]
            parties: list[str] | None = None
            if source["kind"] == "resident_care_settled":
                parties = sorted(
                    [payload["provider_actor_id"], payload["target_actor_id"]]
                )
            elif source["kind"] == THREAT_CONTACT_RESOLVED:
                parties = sorted(
                    [
                        payload["contact"]["attacker_actor_id"],
                        payload["contact"]["target_actor_id"],
                    ]
                )
            elif source["kind"] == THREAT_RESPONSE_SETTLED:
                parties = sorted(
                    [payload["issuer_actor_id"], payload["target_actor_id"]]
                )
            if parties is None or len(set(parties)) != 2:
                raise ContractViolation(
                    "settled source lacks two exact participant roles"
                )
            occurred_tick = source["tick"]
            location_id = source["location_id"]
            space_id = information_source_space_id(source, self.journal.export())
            root_event_id = source["event_id"]
        elif basis_kind == "delivered_and_received_signal":
            if len(sources) != 2:
                raise ContractViolation("delivery interaction requires Delivery and Receipt")
            delivery_wrapper = self._information_wrapper_by_event(
                information["deliveries"], source_ids[0]
            )
            receipt_wrapper = self._information_wrapper_by_event(
                information["receipts"], source_ids[1]
            )
            if (
                delivery_wrapper is None
                or receipt_wrapper is None
                or receipt_wrapper["record"]["delivery_id"]
                != delivery_wrapper["record"]["delivery_id"]
            ):
                raise ContractViolation(
                    "direct interaction requires one exact Delivery/Receipt chain"
                )
            delivery = delivery_wrapper["record"]
            parties = sorted(
                [delivery["sender_actor_id"], delivery["recipient_actor_id"]]
            )
            occurred_tick = delivery["delivered_tick"]
            location_id = delivery["location_id"]
            space_id = delivery["space_id"]
            root_event_id = source_ids[0]
        else:
            raise ContractViolation("P1 direct interaction basis is invalid")
        if occurred_tick != self.current_tick:
            raise ContractViolation(
                "P1 direct interaction must be recorded in the source tick"
            )
        evidence_id = information_record_id(
            "direct-interaction",
            {"basis_kind": basis_kind, "source_event_ids": source_ids},
        )
        evidence = {
            "schema_version": "mcsk-information-direct-interaction-v1",
            "interaction_evidence_id": evidence_id,
            "party_actor_ids": parties,
            "basis_kind": basis_kind,
            "source_event_ids": source_ids,
            "occurred_tick": occurred_tick,
            "location_id": location_id,
            "space_id": space_id,
            "root_evidence_event_id": root_event_id,
            "source_commitment_sha256": sha256_json(sources),
        }
        return self._commit(
            tick=occurred_tick,
            phase="remember",
            kind=INFORMATION_DIRECT_INTERACTION_RECORDED,
            actor_id="system:information",
            scope="audit",
            parents=source_ids,
            payload={"evidence": evidence},
            location_id=location_id,
        )

    def record_resident_information_lifecycle(
        self,
        *,
        subject_kind: str,
        subject_id: str,
        transition: str,
        reason_code: str,
        evidence_event_ids: Iterable[str] = (),
        new_subject_id: str | None = None,
    ) -> dict[str, Any]:
        """Append one explicit expiry, refutation, revision, or replacement."""

        information = self._require_resident_information()
        collection_name = {
            "message": "messages",
            "observation": "observations",
            "receipt": "receipts",
        }.get(subject_kind)
        if collection_name is None:
            raise ContractViolation("information lifecycle subject kind is invalid")
        wrapper = information[collection_name].get(subject_id)
        if wrapper is None:
            raise ContractViolation("information lifecycle subject is unknown")
        record = wrapper["record"]
        owner = (
            record["sender_actor_id"]
            if subject_kind == "message"
            else record["observer_actor_id"]
            if subject_kind == "observation"
            else record["recipient_actor_id"]
        )
        subject_key = f"{subject_kind}:{subject_id}"
        if information["subject_status"].get(subject_key) != "active":
            raise ContractViolation("information lifecycle subject is terminal")
        previous_head = information["lifecycle_heads"].get(subject_key)
        previous_revision = 0
        if previous_head is not None:
            previous_revision = next(
                item["record"]["revision_u64"]
                for item in reversed(information["lifecycle_history"])
                if item["event_id"] == previous_head
            )
        evidence_ids = _unique(evidence_event_ids)
        if transition == "expire":
            if subject_kind != "message" or self.current_tick < record["expires_tick"]:
                raise ContractViolation("information expiry is premature or unsupported")
            evidence_ids = [self.latest_time_event_id]
            expires_tick = record["expires_tick"]
        elif transition == "refute":
            if len(evidence_ids) != 1:
                raise ContractViolation("information refutation requires one counter-fact")
            counter = self.journal.get(evidence_ids[0])
            counter_fact = build_fact_source_record(
                counter,
                space_id=information_source_space_id(counter, self.journal.export()),
            )
            if counter_fact["root_source_id"] == record["root_source_id"]:
                raise ContractViolation("information refutation needs an independent root")
            expires_tick = None
        elif transition in {"revise", "replace"}:
            if new_subject_id is None:
                raise ContractViolation("information revision requires a new subject")
            new_wrapper = information[collection_name].get(new_subject_id)
            if new_wrapper is None or new_subject_id == subject_id:
                raise ContractViolation("information revision target is invalid")
            if (
                information["subject_status"].get(
                    f"{subject_kind}:{new_subject_id}"
                )
                != "active"
            ):
                raise ContractViolation(
                    "information revision target is no longer active"
                )
            if (
                transition == "revise"
                and new_wrapper["record"]["root_source_id"]
                != record["root_source_id"]
            ):
                raise ContractViolation("information revision must retain original root")
            evidence_ids = [new_wrapper["event_id"]]
            expires_tick = None
        else:
            raise ContractViolation("information lifecycle transition is invalid")
        lifecycle_id = information_record_id(
            "lifecycle",
            {
                "subject_kind": subject_kind,
                "subject_id": subject_id,
                "revision_u64": previous_revision + 1,
                "transition": transition,
                "evidence_event_ids": evidence_ids,
                "new_subject_id": new_subject_id,
            },
        )
        lifecycle = {
            "schema_version": "mcsk-information-lifecycle-v1",
            "lifecycle_record_id": lifecycle_id,
            "subject_kind": subject_kind,
            "subject_id": subject_id,
            "root_source_id": record["root_source_id"],
            "previous_head_event_id": previous_head,
            "revision_u64": previous_revision + 1,
            "transition": transition,
            "from_status": "active",
            "to_status": {
                "expire": "expired",
                "refute": "refuted",
                "revise": "revised",
                "replace": "replaced",
            }[transition],
            "reason_code": reason_code,
            "effective_tick": self.current_tick,
            "evidence_event_ids": evidence_ids,
            "new_subject_id": new_subject_id,
            "expires_tick": expires_tick,
        }
        kind = (
            INFORMATION_SUBJECT_REVISED
            if subject_kind == "message" and transition in {"revise", "replace"}
            else INFORMATION_PUBLIC_LIFECYCLE_RECORDED
            if subject_kind == "message"
            else INFORMATION_PRIVATE_LIFECYCLE_RECORDED
        )
        parents = [
            wrapper["event_id"],
            *evidence_ids,
            *([previous_head] if previous_head is not None else []),
        ]
        return self._commit(
            tick=self.current_tick,
            phase="lifecycle",
            kind=kind,
            actor_id="system:information" if subject_kind == "message" else owner,
            scope="world" if subject_kind == "message" else "private",
            owner_actor_id=None if subject_kind == "message" else owner,
            parents=parents,
            payload={"lifecycle": lifecycle},
            location_id=record["location_id"],
        )

    def resident_information_read_source(self) -> dict[str, Any]:
        """Return the exact current source binding for a subsequent zero-write read."""

        self._require_resident_information()
        assert self.reducer.state is not None
        head_event_id = self.reducer.state["journal_head_event_id"]
        return build_information_read_source(
            config=self.config,
            state=self.reducer.state,
            event_schema_version=self.journal.event_schema_version,
            journal_head_sequence_u64=self.reducer.last_sequence,
            journal_head_event_id=head_event_id,
            journal_head_hash=self.journal.head_hash,
            journal_sha256=self.journal.digest(),
        )

    def resident_information_read_request(
        self, *, view: str, actor_scope: str
    ) -> dict[str, Any]:
        """Build a source-bound public/self/audit request without reading records."""

        return build_information_read_request(
            view=view,
            actor_scope=actor_scope,
            source=self.resident_information_read_source(),
        )

    def resident_information_read_projection(
        self, *, request: Mapping[str, Any]
    ) -> dict[str, Any]:
        """Build one of three separately constructed P1 views with zero writes."""

        self._require_resident_information()
        assert self.reducer.state is not None
        source = self.resident_information_read_source()
        return build_information_read_projection(
            state=self.reducer.state,
            events=self.journal.export(),
            request=request,
            current_source=source,
        )

    # @section:world_step_barrier_pipeline - 同步世界步的冻结快照、统一仲裁、结算与事实发布
    def _advance_world_step_one(self, tick: int) -> None:
        """Advance one opt-in World Step through explicit global barriers."""

        if not self._world_step_enabled:
            raise ContractViolation(
                "World Step execution requires an authorized World Step config"
            )
        assert self.reducer.state is not None
        actors_present_at_start = set(self.reducer.state["actors"])
        time_event = self._commit(
            tick=tick,
            phase="time",
            kind="time_advanced",
            actor_id="system:clock",
            scope="world",
            parents=[self.latest_time_event_id],
            payload={"to_tick": tick},
        )
        self.latest_time_event_id = time_event["event_id"]
        if self._resident_relation_enabled:
            self._decay_resident_relations(tick, time_event["event_id"])
        if self._resident_threat_enabled:
            self._decay_resident_threat(tick, time_event["event_id"])
        if not self._resident_body_enabled:
            self._run_lifecycle(tick, time_event["event_id"])
            self._run_environment_loss(tick, time_event["event_id"])
        elif self._resident_ecology_enabled:
            self._run_resident_ecology_loss(tick, time_event["event_id"])

        eligible_actor_ids = tuple(
            sorted(
                actor_id
                for actor_id in actors_present_at_start
                if self.reducer.state["actors"].get(actor_id, {}).get("alive")
            )
        )

        # Channel delivery is public and therefore happens for every eligible
        # recipient before the shared preparation snapshot is frozen.
        staged_deliveries: dict[
            str,
            tuple[dict[str, Any] | None, dict[str, Any] | None],
        ] = {}
        for actor_id in eligible_actor_ids:
            staged_deliveries[actor_id] = self._arrive_signal(actor_id, tick)

        source_snapshot_hash = self._public_world_hash()
        context = WorldStepContext(
            world_step=tick,
            source_tick=tick,
            world_snapshot_hash=source_snapshot_hash,
            eligible_actor_ids=eligible_actor_ids,
            time_event_id=time_event["event_id"],
        )

        prepared_turns: list[_PreparedActorTurn] = []
        for actor_id in eligible_actor_ids:
            signal, arrival_event = staged_deliveries[actor_id]
            prepared = self._prepare_actor_turn(
                actor_id,
                tick,
                time_event["event_id"],
                world_step_context=context,
                signal_delivery_staged=True,
                staged_signal=signal,
                staged_arrival_event=arrival_event,
            )
            if prepared is None:
                raise ContractViolation(
                    f"eligible actor disappeared during preparation: {actor_id}"
                )
            prepared_turns.append(prepared)
            if self._public_world_hash() != source_snapshot_hash:
                raise ContractViolation(
                    "actor preparation mutated the frozen public world"
                )

        physical_results = {
            prepared.actor_id: self._operation_is_feasible(
                prepared.actor_id,
                prepared.physical_commitment,
            )
            for prepared in prepared_turns
        }
        arbitration_actions: list[PreparedAction] = []
        for prepared in prepared_turns:
            scheduled = prepared.scheduled_action
            if scheduled is None:
                raise ContractViolation(
                    "World Step preparation did not produce a scheduled action"
                )
            physically_feasible, _ = physical_results[prepared.actor_id]
            arbitration_actions.append(
                scheduled
                if physically_feasible
                else PreparedAction.from_context(
                    context,
                    actor_id=scheduled.actor_id,
                    decision_id=scheduled.decision_id,
                    candidate_signature=scheduled.candidate_signature,
                    physical_commitment=scheduled.physical_commitment,
                    conflict_claims=(),
                )
            )
        capacities = self._world_step_claim_capacities(prepared_turns)
        ranked_winners = rank_claims(
            context,
            arbitration_actions,
            self.config["seed"],
            capacities,
        )
        winner_ids = {action.actor_id for action in ranked_winners}

        attempted_turns: list[_AttemptedActorTurn] = []
        for prepared in prepared_turns:
            physically_feasible, physical_reason = physical_results[
                prepared.actor_id
            ]
            conflict_admitted = (
                physically_feasible and prepared.actor_id in winner_ids
            )
            attempted_turns.append(
                self._commit_prepared_attempt(
                    prepared,
                    world_step_context=context,
                    physically_feasible=physically_feasible,
                    physical_reason=physical_reason,
                    conflict_admitted=conflict_admitted,
                )
            )
            if self._public_world_hash() != source_snapshot_hash:
                raise ContractViolation(
                    "World Step attempts mutated the frozen public world"
                )

        resolver = self._commit_world_step_resolution(
            context=context,
            time_event_id=time_event["event_id"],
            attempted_turns=attempted_turns,
            capacities=capacities,
        )
        if self._public_world_hash() != source_snapshot_hash:
            raise ContractViolation(
                "World Step resolution mutated the frozen public world"
            )

        settled_turns = [
            self._commit_attempt_settlement(
                attempted,
                world_step_context=context,
                resolver_event_id=resolver["event_id"],
            )
            for attempted in attempted_turns
        ]
        if self._public_world_hash() != source_snapshot_hash:
            raise ContractViolation(
                "World Step settlements mutated the frozen public world"
            )

        consumed_by_actor: dict[str, bool] = {}
        for settled in settled_turns:
            consumed_by_actor[settled.attempted.prepared.actor_id] = (
                self._publish_settled_action(settled, tick)
            )

        if self._resident_body_enabled:
            for actor_id in sorted(actors_present_at_start):
                actor = self.reducer.state["actors"].get(actor_id)
                if actor is not None and actor["alive"]:
                    ecology_exposure = (
                        self._publish_resident_ecology_exposure(
                            actor_id=actor_id,
                            tick=tick,
                            time_event_id=time_event["event_id"],
                        )
                        if self._resident_ecology_enabled
                        else None
                    )
                    self._publish_resident_body_step(
                        actor_id=actor_id,
                        tick=tick,
                        time_event_id=time_event["event_id"],
                        ecology_exposure=ecology_exposure,
                    )
        else:
            for actor_id in eligible_actor_ids:
                self._publish_world_step_body_effects(
                    actor_id=actor_id,
                    tick=tick,
                    time_event_id=time_event["event_id"],
                    consumed=consumed_by_actor.get(actor_id, False),
                )
        self._observe_resident_threat_consequences(tick)

    def _commit_world_step_resolution(
        self,
        *,
        context: WorldStepContext,
        time_event_id: str,
        attempted_turns: Iterable[_AttemptedActorTurn],
        capacities: Mapping[str, int],
    ) -> dict[str, Any]:
        attempts = sorted(
            attempted_turns,
            key=lambda attempted: attempted.prepared.actor_id,
        )
        results: list[dict[str, Any]] = []
        for attempted in attempts:
            prepared = attempted.prepared
            scheduled = prepared.scheduled_action
            if scheduled is None:
                raise ContractViolation(
                    "resolver received an unscheduled prepared action"
                )
            conflict_reason = (
                "physical-precondition-failed"
                if not attempted.physically_feasible
                else (
                    "admitted"
                    if attempted.conflict_admitted
                    else "world-step-conflict-not-admitted"
                )
            )
            physical_reason = self.journal.get(
                attempted.attempt_event_id
            )["payload"]["physical_feasibility_reason"]
            results.append(
                {
                    "actor_id": prepared.actor_id,
                    "decision_id": prepared.decision_id,
                    "attempt_event_id": attempted.attempt_event_id,
                    "physically_feasible_at_attempt": (
                        attempted.physically_feasible
                    ),
                    "physical_reason": physical_reason,
                    "conflict_admitted": attempted.conflict_admitted,
                    "conflict_reason": conflict_reason,
                    "conflict_claims": _claim_payloads(
                        scheduled.conflict_claims
                    ),
                }
            )
        attempt_event_ids = [
            attempted.attempt_event_id for attempted in attempts
        ]
        return self._commit(
            tick=context.world_step,
            phase="settle",
            kind="world_step_resolved",
            actor_id="system:scheduler",
            scope="audit",
            parents=[time_event_id, *attempt_event_ids],
            payload={
                "schema_version": "mcsk-world-step-resolution-v1",
                "world_step": context.world_step,
                "source_snapshot_hash": context.world_snapshot_hash,
                "context_commitment_sha256": context.commitment_sha256,
                "eligible_actor_ids": list(context.eligible_actor_ids),
                "attempt_event_ids": attempt_event_ids,
                "capacities": dict(sorted(capacities.items())),
                "results": results,
                "resolution_policy": "deterministic-claim-rank-v1",
            },
        )

    def _publish_world_step_body_effects(
        self,
        *,
        actor_id: str,
        tick: int,
        time_event_id: str,
        consumed: bool,
    ) -> None:
        assert self.reducer.state is not None
        actor = self.reducer.state["actors"].get(actor_id)
        if actor is None or not actor["alive"]:
            return
        effects = self._planned_body_effects(
            actor_id,
            tick,
            consumed=consumed,
        )
        for effect in effects:
            actor = self.reducer.state["actors"][actor_id]
            self._lifecycle_fact(
                tick=tick,
                condition=f"world-step-body-effect:{effect['reason']}",
                actor_id=actor_id,
                fact_kind="body_state_changed",
                fact_payload=effect,
                parents=[time_event_id, self._last_actor_fact(actor_id)],
                location_id=actor["location_id"],
            )

    def _publish_resident_body_step(
        self,
        *,
        actor_id: str,
        tick: int,
        time_event_id: str,
        ecology_exposure: Mapping[str, Any] | None = None,
    ) -> None:
        """Settle one v5 body's independent post-action transition and death."""

        assert self.reducer.state is not None
        actor = self.reducer.state["actors"][actor_id]
        if not actor["alive"]:
            return
        body_root = self.reducer.state["resident_body"]
        body = body_root["actors"][actor_id]
        pack = body_root["selected_pack"]
        action_fact_kinds = {
            "resource_transferred",
            "resource_transformed",
            "resident_body_support_applied",
            "resident_care_settled",
            "actor_moved",
            "move_progressed",
        }
        action_facts = [
            event
            for event in self.journal.export_tick(
                tick, kinds=action_fact_kinds
            )
            if event["kind"] in action_fact_kinds
            and (
                event["actor_id"] == actor_id
                or (
                    event["kind"] == "resident_care_settled"
                    and event["payload"]["target_actor_id"] == actor_id
                )
            )
        ]
        payload = build_body_transition_payload(
            actor_id=actor_id,
            body_state=body,
            pack=pack,
            execution_mode=body_root["execution"]["mode"],
            tick=tick,
            time_event_id=time_event_id,
            location_id=actor["location_id"],
            action_facts=action_facts,
            pending_exposures=body["pending_exposures"],
            external_causes=(
                ()
                if ecology_exposure is None
                else (
                    {
                        "event_id": ecology_exposure["event_id"],
                        "cause_kind": ecology_exposure["payload"]["cause_kind"],
                        "contributions": ecology_exposure["payload"]["contributions"],
                    },
                )
            ),
        )
        cause_event_ids = [cause["event_id"] for cause in payload["causes"]]
        continuity_parent = body["last_transition_event_id"] or self.root_event_id
        transition = self._lifecycle_fact(
            tick=tick,
            condition="resident-body-passive-and-settled-effects",
            actor_id=actor_id,
            fact_kind="resident_body_state_changed",
            fact_payload=payload,
            parents=[time_event_id, continuity_parent, *cause_event_ids],
            fact_parent_event_ids=[time_event_id, continuity_parent, *cause_event_ids],
            location_id=actor["location_id"],
        )
        actor = self.reducer.state["actors"][actor_id]
        body = self.reducer.state["resident_body"]["actors"][actor_id]
        death_reason = fatal_body_reason(body["channels"], pack)
        if death_reason is None:
            return
        if actor.get("pending_move") is not None:
            self._lifecycle_fact(
                tick=tick,
                condition=f"forced-movement-cancel:{death_reason}",
                actor_id=actor_id,
                fact_kind="move_cancelled",
                fact_payload={
                    "movement_schema_version": WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
                    "actor_id": actor_id,
                    "before_pending_move": deepcopy(actor["pending_move"]),
                    "reason": death_reason,
                    "operation_domain": "body_movement",
                },
                parents=[time_event_id, transition["event_id"]],
                fact_parent_event_ids=[transition["event_id"]],
                location_id=actor["location_id"],
            )
            actor = self.reducer.state["actors"][actor_id]
        observers = sorted(
            other_id
            for other_id, other in self.reducer.state["actors"].items()
            if other_id != actor_id
            and other["alive"]
            and _same_physical_context(actor, other)
        )
        death_payload = {
            "actor_id": actor_id,
            "reason": death_reason,
            "direct_cause": death_reason,
            "death_tick": tick,
            "death_location_id": actor["location_id"],
            "body_transition_event_id": transition["event_id"],
            "observer_actor_ids": observers,
            "inventory_account_id": actor["account_id"],
            "inventory_preserved_at_location_id": actor["location_id"],
            "asset_custody": {
                "account_id": actor["account_id"],
                "preserved_at_location_id": actor["location_id"],
            },
        }
        self._lifecycle_fact(
            tick=tick,
            condition=death_reason,
            actor_id=actor_id,
            fact_kind="actor_died",
            fact_payload=death_payload,
            parents=[
                time_event_id,
                transition["event_id"],
                self._last_actor_fact(actor_id),
            ],
            fact_parent_event_ids=[transition["event_id"]],
            location_id=actor["location_id"],
        )

    # @section:lifecycle_and_environment - 生命周期结算与环境资源损耗
    def _run_lifecycle(self, tick: int, time_event_id: str) -> None:
        assert self.reducer.state is not None
        rules = self.config["rules"]
        for actor_id in sorted(self.reducer.state["actors"]):
            actor = self.reducer.state["actors"][actor_id]
            if not actor["alive"]:
                continue
            age = actor["initial_age_ticks"] + tick - actor["birth_tick"]
            if actor["stage"] == "dependent" and age >= rules["maturity_age_ticks"]:
                self._lifecycle_fact(
                    tick=tick,
                    condition="maturity-threshold-reached",
                    actor_id=actor_id,
                    fact_kind="actor_grew",
                    fact_payload={"actor_id": actor_id, "from_stage": "dependent", "to_stage": "capable"},
                    parents=[time_event_id, self._last_actor_fact(actor_id)],
                    location_id=actor["location_id"],
                )
            actor = self.reducer.state["actors"][actor_id]
            age = actor["initial_age_ticks"] + tick - actor["birth_tick"]
            death_reason: str | None = None
            if actor["stress"] >= rules["stress_death_threshold"]:
                death_reason = "accumulated-body-stress"
            elif age >= rules["maximum_age_ticks"]:
                death_reason = "age-limit-reached"
            if death_reason is not None and actor["alive"]:
                if (
                    self._world_step_enabled
                    and actor.get("pending_move") is not None
                ):
                    self._lifecycle_fact(
                        tick=tick,
                        condition=f"forced-movement-cancel:{death_reason}",
                        actor_id=actor_id,
                        fact_kind="move_cancelled",
                        fact_payload={
                            "movement_schema_version": (
                                WORLD_STEP_MOVEMENT_SCHEMA_VERSION
                            ),
                            "actor_id": actor_id,
                            "before_pending_move": deepcopy(
                                actor["pending_move"]
                            ),
                            "reason": death_reason,
                            "operation_domain": "body_movement",
                        },
                        parents=[
                            time_event_id,
                            self._last_actor_fact(actor_id),
                        ],
                        location_id=actor["location_id"],
                    )
                    actor = self.reducer.state["actors"][actor_id]
                self._lifecycle_fact(
                    tick=tick,
                    condition=death_reason,
                    actor_id=actor_id,
                    fact_kind="actor_died",
                    fact_payload={
                        "actor_id": actor_id,
                        "reason": death_reason,
                        "inventory_account_id": actor["account_id"],
                        "inventory_preserved_at_location_id": actor["location_id"],
                    },
                    parents=[time_event_id, self._last_actor_fact(actor_id)],
                    location_id=actor["location_id"],
                )
        if tick % rules["birth_interval_ticks"] == 0:
            living = [actor for actor in self.reducer.state["actors"].values() if actor["alive"]]
            capable_here = sorted(
                actor["actor_id"]
                for actor in living
                if actor["stage"] == "capable"
                and actor["location_id"] == "settlement"
                and actor.get("space_id") is None
            )
            birth_cost = rules["birth_food_cost"]
            possible_sources = [
                account
                for account in self.reducer.state["accounts"].values()
                if account["location_id"] == "settlement"
                and account["account_kind"] in {"location", "actor"}
                and account["balances"].get("food", 0) >= birth_cost
                and (
                    account["account_kind"] == "location"
                    or self.reducer.state["actors"][account["owner_id"]].get("space_id") is None
                )
            ]
            possible_sources.sort(
                key=lambda account: (0 if account["account_kind"] == "location" else 1, account["account_id"])
            )
            if (
                len(living) < rules["birth_population_ceiling"]
                and len(capable_here) >= 2
                and sum(
                    account["balances"].get("food", 0)
                    for account in self.reducer.state["accounts"].values()
                    if account["location_id"] == "settlement"
                    and account["account_kind"] in {"location", "actor"}
                )
                >= rules["birth_store_food_minimum"]
                and possible_sources
            ):
                numeric_ids = [int(actor_id[1:]) for actor_id in self.reducer.state["actors"] if actor_id.startswith("p")]
                new_actor_id = f"p{max(numeric_ids, default=-1) + 1:03d}"
                account_id = f"acct:{new_actor_id}"
                actor = {
                    "actor_id": new_actor_id,
                    "display_name": f"Resident {int(new_actor_id[1:]) + 1:02d}",
                    "birth_tick": tick,
                    "initial_age_ticks": 0,
                    "stage": "dependent",
                    "alive": True,
                    "death_tick": None,
                    "death_reason": None,
                    "location_id": "settlement",
                    "account_id": account_id,
                    "stress": 0,
                    "last_consumed_tick": tick,
                    "mobility_u64": 1,
                    "carry_capacity_u64": 1,
                }
                if self._world_step_enabled:
                    actor["pending_move"] = None
                account = {
                    "account_id": account_id,
                    "account_kind": "actor",
                    "owner_id": new_actor_id,
                    "location_id": "settlement",
                    "balances": {resource: 0 for resource in self.config["resources"]},
                }
                birth_fact = self._lifecycle_fact(
                    tick=tick,
                    condition="body-and-local-stock-support-new-dependent",
                    actor_id="system:lifecycle",
                    fact_kind="actor_born",
                    fact_payload={"actor": actor, "account": account, "body_source_actor_ids": capable_here[:2]},
                    parents=[time_event_id, self._last_account_fact(possible_sources[0]["account_id"])],
                    location_id="settlement",
                    additional_effect_commitments=[
                        {
                            "kind": "resource_transferred",
                            "resource": "food",
                            "source_account_id": possible_sources[0]["account_id"],
                            "destination_account_id": "sink:transformed",
                            "amount": birth_cost,
                            "operation_domain": "body_formation",
                        }
                    ],
                )
                self._transfer_resource(
                    tick=tick,
                    actor_id="system:lifecycle",
                    settlement_event_id=birth_fact["parent_event_ids"][0],
                    resource="food",
                    source_account_id=possible_sources[0]["account_id"],
                    destination_account_id="sink:transformed",
                    amount=birth_cost,
                    operation_domain="body_formation",
                    location_id="settlement",
                )
                self._private_event_hashes[new_actor_id] = []

    def _lifecycle_fact(
        self,
        *,
        tick: int,
        condition: str,
        actor_id: str,
        fact_kind: str,
        fact_payload: Mapping[str, Any],
        parents: Iterable[str],
        location_id: str,
        additional_effect_commitments: Iterable[Mapping[str, Any]] = (),
        fact_parent_event_ids: Iterable[str] = (),
    ) -> dict[str, Any]:
        additional_effects = [deepcopy(dict(item)) for item in additional_effect_commitments]
        detected = self._commit(
            tick=tick,
            phase="lifecycle",
            kind="lifecycle_condition_detected",
            actor_id="system:lifecycle",
            scope="audit",
            parents=parents,
            payload={"condition": condition, "subject_actor_id": actor_id},
            location_id=location_id,
        )
        attempted = self._commit(
            tick=tick,
            phase="lifecycle",
            kind="lifecycle_attempted",
            actor_id="system:lifecycle",
            scope="world",
            parents=[detected["event_id"]],
            payload={
                "condition_event_id": detected["event_id"],
                "subject_actor_id": actor_id,
                "condition": condition,
                "primary_fact_kind": fact_kind,
                "primary_fact_payload": deepcopy(dict(fact_payload)),
                "additional_effect_commitments": additional_effects,
            },
            location_id=location_id,
        )
        settled = self._commit(
            tick=tick,
            phase="lifecycle",
            kind="lifecycle_settled",
            actor_id="system:lifecycle",
            scope="world",
            parents=[attempted["event_id"]],
            payload={
                "status": "COMPLETED",
                "subject_actor_id": actor_id,
                "condition": condition,
                "reason": condition,
                "primary_fact_kind": fact_kind,
                "primary_fact_payload": deepcopy(dict(fact_payload)),
                "additional_effect_commitments": additional_effects,
            },
            location_id=location_id,
        )
        return self._commit(
            tick=tick,
            phase="fact",
            kind=fact_kind,
            actor_id="system:lifecycle",
            scope="world",
            parents=[settled["event_id"], *fact_parent_event_ids],
            payload=fact_payload,
            location_id=location_id,
        )

    def _run_environment_loss(self, tick: int, time_event_id: str) -> None:
        assert self.reducer.state is not None
        interval = self.config["rules"]["environment_loss_interval_ticks"]
        if tick % interval != 0:
            return
        eligible: list[tuple[str, str]] = []
        for actor_id, actor in self.reducer.state["actors"].items():
            if not actor["alive"]:
                continue
            account = self.reducer.state["accounts"][actor["account_id"]]
            for resource in ("food", "ore"):
                if account["balances"][resource] > 0:
                    eligible.append((actor["account_id"], resource))
        if not eligible:
            return
        eligible.sort(key=lambda item: (keyed_u64(self.config["seed"], "loss", tick, item), item))
        account_id, resource = eligible[0]
        account = self.reducer.state["accounts"][account_id]
        source_context = _account_physical_context(self.reducer.state, account_id)
        destination_context = _account_physical_context(self.reducer.state, "sink:loss")
        condition = self._commit(
            tick=tick,
            phase="environment",
            kind="environment_condition_detected",
            actor_id="system:environment",
            scope="audit",
            parents=[time_event_id, self._last_account_fact(account_id)],
            payload={
                "account_id": account_id,
                "resource": resource,
                "condition": "material-degradation",
                "source_context": source_context,
                "destination_context": destination_context,
                "physical_path": "local-material-to-sink",
            },
            location_id=account["location_id"],
        )
        attempted = self._commit(
            tick=tick,
            phase="environment",
            kind="environment_attempted",
            actor_id="system:environment",
            scope="world",
            parents=[condition["event_id"]],
            payload={
                "condition_event_id": condition["event_id"],
                "resource": resource,
                "source_account_id": account_id,
                "destination_account_id": "sink:loss",
                "amount": 1,
                "source_context": source_context,
                "destination_context": destination_context,
                "physical_path": "local-material-to-sink",
            },
            location_id=account["location_id"],
        )
        settled = self._commit(
            tick=tick,
            phase="environment",
            kind="environment_settled",
            actor_id="system:environment",
            scope="world",
            parents=[attempted["event_id"]],
            payload={
                "status": "COMPLETED",
                "operation_domain": "environmental_loss",
                "reason": "material-degradation",
                "physical_commitment": {
                    "resource": resource,
                    "source_account_id": account_id,
                    "destination_account_id": "sink:loss",
                    "amount": 1,
                    "source_context": source_context,
                    "destination_context": destination_context,
                    "physical_path": "local-material-to-sink",
                },
            },
            location_id=account["location_id"],
        )
        self._transfer_resource(
            tick=tick,
            actor_id="system:environment",
            settlement_event_id=settled["event_id"],
            resource=resource,
            source_account_id=account_id,
            destination_account_id="sink:loss",
            amount=1,
            operation_domain="environmental_loss",
            location_id=account["location_id"],
        )

    def _run_resident_ecology_loss(
        self, tick: int, time_event_id: str
    ) -> None:
        """Settle only explicitly registered finite-source losses for v6."""

        assert self.reducer.state is not None
        ecology = self.reducer.state["resident_ecology"]
        for rule in sorted(
            ecology["selected_pack"]["values"]["loss_rules"],
            key=lambda item: item["loss_rule_id"],
        ):
            if tick % rule["interval_ticks"] != 0:
                continue
            account_id = rule["source_account_id"]
            resource = rule["resource"]
            amount = rule["amount_u64"]
            account = self.reducer.state["accounts"][account_id]
            if account["balances"].get(resource, 0) < amount:
                continue
            source_context = _account_physical_context(
                self.reducer.state, account_id
            )
            destination_context = _account_physical_context(
                self.reducer.state, "sink:loss"
            )
            physical_commitment = {
                "resource": resource,
                "source_account_id": account_id,
                "destination_account_id": "sink:loss",
                "amount": amount,
                "source_context": source_context,
                "destination_context": destination_context,
                "physical_path": "local-material-to-sink",
            }
            condition = self._commit(
                tick=tick,
                phase="environment",
                kind="environment_condition_detected",
                actor_id="system:environment",
                scope="audit",
                parents=[time_event_id, self._last_account_fact(account_id)],
                payload={
                    "account_id": account_id,
                    "resource": resource,
                    "condition": rule["loss_rule_id"],
                    "source_context": source_context,
                    "destination_context": destination_context,
                    "physical_path": "local-material-to-sink",
                },
                location_id=account["location_id"],
            )
            attempted = self._commit(
                tick=tick,
                phase="environment",
                kind="environment_attempted",
                actor_id="system:environment",
                scope="world",
                parents=[condition["event_id"]],
                payload={
                    "condition_event_id": condition["event_id"],
                    **physical_commitment,
                },
                location_id=account["location_id"],
            )
            settled = self._commit(
                tick=tick,
                phase="environment",
                kind="environment_settled",
                actor_id="system:environment",
                scope="world",
                parents=[attempted["event_id"]],
                payload={
                    "status": "COMPLETED",
                    "operation_domain": "ecology_explicit_loss",
                    "reason": rule["loss_rule_id"],
                    "physical_commitment": physical_commitment,
                },
                location_id=account["location_id"],
            )
            self._transfer_resource(
                tick=tick,
                actor_id="system:environment",
                settlement_event_id=settled["event_id"],
                resource=resource,
                source_account_id=account_id,
                destination_account_id="sink:loss",
                amount=amount,
                operation_domain="ecology_explicit_loss",
                location_id=account["location_id"],
            )

    def _publish_resident_ecology_exposure(
        self,
        *,
        actor_id: str,
        tick: int,
        time_event_id: str,
    ) -> dict[str, Any] | None:
        """Publish the explicit location/activity bridge into the M3A body."""

        assert self.reducer.state is not None
        actor = self.reducer.state["actors"][actor_id]
        ecology = self.reducer.state["resident_ecology"]
        pack = ecology["selected_pack"]
        values = pack["values"]
        location = values["locations"][actor["location_id"]]
        contributions = {
            "thermal_load_i64": location_thermal_contribution(
                location,
                modifier_scale_u64=values["modifier_scale_u64"],
            ),
            "fatigue_u64": 0,
            "injury_u64": 0,
            "pain_u64": 0,
        }
        ecology_action_fact_kinds = {
            "resource_transferred",
            "resource_transformed",
            "actor_moved",
            "move_progressed",
        }
        action_facts = [
            event
            for event in self.journal.export_tick(
                tick, kinds=ecology_action_fact_kinds
            )
            if event["actor_id"] == actor_id
            and event["kind"] in ecology_action_fact_kinds
        ]
        rules = values["activity_rules"]
        activity_kind: str | None = None
        gather_facts = [
            event
            for event in action_facts
            if event["kind"] == "resource_transferred"
            and event["payload"].get("operation_domain")
            == "ecology_gathering"
        ]
        movement_facts = [
            event
            for event in action_facts
            if event["kind"] in {"actor_moved", "move_progressed"}
        ]
        if gather_facts:
            contributions["fatigue_u64"] += rules["gather_fatigue_u64"]
            activity_kind = "gather"
        elif movement_facts:
            load = carried_mass(self.reducer.state, actor_id)
            if load >= rules["loaded_move_threshold_u64"]:
                contributions["fatigue_u64"] += (
                    load * rules["loaded_move_fatigue_per_unit_u64"]
                )
                activity_kind = "loaded_move"
        if activity_kind is not None and deterministic_activity_risk(
            pack=pack,
            seed=ecology["execution"]["seed"],
            tick=tick,
            actor_id=actor_id,
            activity_kind=activity_kind,
        ):
            contributions["injury_u64"] += rules["risk_injury_u64"]
            contributions["pain_u64"] += rules["risk_pain_u64"]
        if not any(contributions.values()):
            return None
        direct_cause_ids = [time_event_id, *[event["event_id"] for event in action_facts]]
        cause_kind = (
            "location-and-gathering-exposure"
            if activity_kind == "gather"
            else "location-and-loaded-move-exposure"
            if activity_kind == "loaded_move"
            else "location-exposure"
        )
        return self._commit(
            tick=tick,
            phase="environment",
            kind="resident_ecology_exposure_recorded",
            actor_id="system:environment",
            scope="world",
            parents=direct_cause_ids,
            payload={
                "schema_version": RESIDENT_ECOLOGY_EXPOSURE_SCHEMA_VERSION,
                "subject_actor_id": actor_id,
                "location_id": actor["location_id"],
                "cause_kind": cause_kind,
                "direct_cause_event_ids": direct_cause_ids,
                "contributions": contributions,
                "pack_ref": ecology_pack_ref(pack),
            },
            location_id=actor["location_id"],
        )

    # @section:actor_turn_pipeline - 单居民行动的准备、尝试、结算与发布
    def _actor_turn(self, actor_id: str, tick: int, time_event_id: str) -> None:
        """Preserve the legacy immediate prepare→settle→publish event order."""

        prepared = self._prepare_actor_turn(
            actor_id,
            tick,
            time_event_id,
        )
        if prepared is None:
            return
        attempted = self._commit_prepared_attempt(prepared)
        settled = self._commit_attempt_settlement(attempted)
        consumed = self._publish_settled_action(settled, tick)
        self._update_body_after_turn(
            actor_id,
            tick,
            settled.settlement_event_id,
            consumed,
        )

    def _prepare_actor_turn(
        self,
        actor_id: str,
        tick: int,
        time_event_id: str,
        *,
        world_step_context: WorldStepContext | None = None,
        signal_delivery_staged: bool = False,
        staged_signal: Mapping[str, Any] | None = None,
        staged_arrival_event: Mapping[str, Any] | None = None,
    ) -> _PreparedActorTurn | None:
        assert self.reducer.state is not None
        actor = self.reducer.state["actors"][actor_id]
        if not actor["alive"]:
            return None
        location_id = actor["location_id"]

        # @section:turn_signal_and_boundary - 装载本步信号并建立私有决策边界
        if signal_delivery_staged:
            signal = None if staged_signal is None else deepcopy(dict(staged_signal))
            arrival_event = (
                None
                if staged_arrival_event is None
                else deepcopy(dict(staged_arrival_event))
            )
        else:
            signal, arrival_event = self._arrive_signal(actor_id, tick)
        boundary_payload: dict[str, Any] = {
            "decision_id": f"decision:{actor_id}:{tick}",
            "boundary_sequence_u64": 1,
        }
        if world_step_context is not None:
            boundary_payload.update(
                {
                    "world_step": world_step_context.world_step,
                    "source_snapshot_hash": world_step_context.world_snapshot_hash,
                    "world_step_context_commitment_sha256": (
                        world_step_context.commitment_sha256
                    ),
                }
            )
        boundary = self._commit(
            tick=tick,
            phase="observe",
            kind="decision_boundary_opened",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[time_event_id],
            payload=boundary_payload,
            location_id=location_id,
        )
        # @section:turn_observation_and_belief - 生成观察、解释与局部情境信念
        observed_ids, projection, source_transfer = self._build_observation(actor_id, signal, arrival_event)
        observation = self._commit(
            tick=tick,
            phase="observe",
            kind="observation_recorded",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[boundary["event_id"], *observed_ids],
            payload={
                "observed_event_ids": observed_ids,
                "projection": projection,
                "perception_mode": "local_direct_or_received_signal",
            },
            location_id=location_id,
        )
        interpretation = self._commit(
            tick=tick,
            phase="interpret",
            kind="interpretation_formed",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[observation["event_id"]],
            payload={
                "observation_event_id": observation["event_id"],
                "interpreted_local_food": projection["local_accessible_food"],
                "interpreted_own_food": projection["own_food"],
                "current_signal_actor_id": None if projection["current_signal"] is None else projection["current_signal"]["perceived_source_actor_id"],
                "uncertainty_u64": 0 if projection["current_signal"] is None or projection["current_signal"]["source_identity_visible"] else 6,
            },
            location_id=location_id,
        )
        belief_key = f"situation-at:{location_id}"
        previous_belief = self.reducer.state["private"][actor_id]["beliefs"].get(belief_key)
        belief_parents = [interpretation["event_id"]]
        if previous_belief is not None:
            belief_parents.append(previous_belief["source_event_id"])
        belief = self._commit(
            tick=tick,
            phase="believe",
            kind="belief_updated",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=belief_parents,
            payload={
                "belief_key": belief_key,
                "value": {
                    "local_accessible_food": projection["local_accessible_food"],
                    "own_food": projection["own_food"],
                    "signal_present": projection["current_signal"] is not None,
                },
                "certainty_u64": 8,
                "revises_event_id": None if previous_belief is None else previous_belief["source_event_id"],
            },
            location_id=location_id,
        )
        # @section:turn_memory_and_current_cue - 记录来源记忆与当前信号线索
        memory_event = self._record_source_memory(
            actor_id=actor_id,
            tick=tick,
            observation_event=observation,
            belief_event=belief,
            source_transfer=source_transfer,
        )
        q_event, q_trace = self._record_current_q(
            actor_id=actor_id,
            tick=tick,
            signal=signal,
            observation_event=observation,
            interpretation_event=interpretation,
        )
        if self._resident_agency_enabled:
            if world_step_context is None:
                raise ContractViolation("M4A preparation requires World Step context")
            return self._prepare_resident_agency_turn(
                actor_id=actor_id,
                tick=tick,
                location_id=location_id,
                observation_event=observation,
                current_q_event=q_event,
                current_q_trace=q_trace,
                world_step_context=world_step_context,
            )
        # @section:turn_candidate_envelope - 汇集普通候选、记忆贡献与可供性
        base_candidates, specs, affordances = self._build_candidates(actor_id, tick, projection, q_trace)
        scripted_signature: str | None = None
        scripted_intent_record: dict[str, str] | None = None
        if world_step_context is not None and self.intent_driver is not None:
            public_projection = self._public_world_projection()
            if sha256_json(public_projection) != world_step_context.world_snapshot_hash:
                raise ContractViolation(
                    "scripted intent driver projection differs from frozen World Step snapshot"
                )
            directive = copy_validated_directive(
                self.intent_driver.intent_for(
                    actor_id=actor_id,
                    public_world_projection=deepcopy(public_projection),
                )
            )
            if directive is not None:
                scripted_signature = str(directive.candidate["signature"])
                if (
                    scripted_signature in specs
                    or any(
                        candidate["signature"] == scripted_signature
                        for candidate in base_candidates
                    )
                ):
                    raise ContractViolation(
                        f"scripted intent signature collides with generated candidate: {scripted_signature}"
                    )
                base_candidates.append(deepcopy(dict(directive.candidate)))
                specs[scripted_signature] = deepcopy(dict(directive.spec))
                scripted_intent_record = {
                    "driver_id": self.intent_driver.driver_id,
                    "script_sha256": self.intent_driver.script_sha256,
                    "candidate_signature": scripted_signature,
                }
        decision_id = f"decision:{actor_id}:{tick}"
        private_state = self.reducer.state["private"][actor_id]
        allowed_sources = sorted(
            {
                item["observed_event_id"]
                for item in private_state["m_perceived_source_events"]
                if item["source_identity_visible"]
            }
        )
        context = {
            "decision_id": decision_id,
            "actor_id": actor_id,
            "tick": tick,
            "allowed_source_event_ids": allowed_sources,
            "activation_threshold_u64": self.config["rules"]["source_memory_activation_threshold_u64"],
            "ordinary_affordances": affordances,
        }
        envelope = self.memory.assemble(
            base_candidates=base_candidates,
            decision_context=context,
            current_q_trace=q_trace,
            memory_events=private_state["m_memory_events"],
            perceived_source_events=private_state["m_perceived_source_events"],
            ordinary_cause_records=private_state["m_cause_records"],
        )
        candidates = envelope["selector_input"]["candidate_semantic_projection"]
        if q_trace is not None:
            m_signature = "transfer-food-for-current-q-actor"
            if any(item["signature"] == m_signature for item in candidates):
                specs[m_signature] = {
                    "operation": "transfer_resource",
                    "resource": "food",
                    "source_account_id": actor["account_id"],
                    "destination_account_id": self.reducer.state["actors"][q_trace["actor_id"]]["account_id"]
                    if q_trace["actor_id"] in self.reducer.state["actors"]
                    else "",
                    "amount": 1,
                    "target_actor_id": q_trace["actor_id"],
                    "operation_domain": "direct_material_exchange",
                }
        if len(candidates) > self.config["rules"]["candidate_limit"]:
            raise ContractViolation("bounded candidate limit exceeded")
        candidate_parents = [belief["event_id"]]
        sidecar = envelope["private_trace_sidecar"]
        eligible_state_ids = {
            trace["state_id"]
            for trace in sidecar.get("consumer_traces", [])
            if trace.get("eligible") is True and isinstance(trace.get("state_id"), str)
        }
        activated_memory_event_ids: list[str] = []
        memory_event_id_by_state_id: dict[str, str] = {}
        for journal_event_id in private_state["memory_event_ids"]:
            stored = self.journal.get(journal_event_id)
            stored_memory = stored["payload"].get("memory_event")
            if isinstance(stored_memory, Mapping) and stored_memory.get("state_id") in eligible_state_ids:
                activated_memory_event_ids.append(journal_event_id)
                memory_event_id_by_state_id[str(stored_memory["state_id"])] = journal_event_id
        candidate_parents.extend(activated_memory_event_ids)
        if q_event is not None:
            candidate_parents.append(q_event["event_id"])
        store_hashes = list(self._private_event_hashes.get(actor_id, ()))
        # @section:turn_candidate_commitments - 绑定候选的物理承诺与身体效果承诺
        candidate_physical_commitments = {
            candidate["signature"]: self._bind_physical_commitment(
                actor_id,
                tick,
                specs.get(candidate["signature"], {"operation": "remain", "target_actor_id": actor_id}),
            )
            for candidate in candidates
        }
        candidate_body_effect_commitments: dict[str, list[dict[str, Any]]] = {}
        for candidate in candidates:
            signature = candidate["signature"]
            spec = candidate_physical_commitments[signature]
            if world_step_context is None:
                feasible, _ = self._operation_is_feasible(actor_id, spec)
                candidate_body_effect_commitments[signature] = self._planned_body_effects(
                    actor_id,
                    tick,
                    consumed=feasible and spec["operation"] == "consume_resource",
                )
            else:
                # In World Step mode metabolism is a separate lifecycle chain.
                # It must still run when an action loses a conflict.
                candidate_body_effect_commitments[signature] = []
        signature_by_semantic_hash = {
            sha256_json(candidate): candidate["signature"] for candidate in candidates
        }
        memory_candidate_contributions: dict[str, list[str]] = {}
        for trace in sidecar.get("consumer_traces", []):
            memory_event_id = memory_event_id_by_state_id.get(str(trace.get("state_id")))
            if memory_event_id is None:
                continue
            contributed = sorted(
                {
                    signature_by_semantic_hash[digest]
                    for digest in trace.get("candidate_semantic_sha256", [])
                    if digest in signature_by_semantic_hash
                }
            )
            memory_candidate_contributions[memory_event_id] = contributed
        candidate_event = self._commit(
            tick=tick,
            phase="candidate",
            kind="candidates_generated",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=candidate_parents,
            payload={
                "decision_id": decision_id,
                "candidates": candidates,
                "candidate_projection_sha256": sha256_json(candidates),
                "unselected_alternatives_preserved": True,
                "private_store_revision_u64": len(store_hashes),
                "private_store_head_commitment_sha256": sha256_json(store_hashes),
                "decision_context_sha256": sha256_json(context),
                "m_status": envelope["status"],
                "m_evidence_eligible": envelope["status"] == "AVAILABLE",
                "decision_target": None,
                "activated_memory_event_ids": activated_memory_event_ids,
                "candidate_physical_commitments": candidate_physical_commitments,
                "candidate_body_effect_commitments": candidate_body_effect_commitments,
                "memory_candidate_contributions": memory_candidate_contributions,
                "m_private_sidecar_sha256": sha256_json(envelope["private_trace_sidecar"]),
                **(
                    {"scripted_intent": deepcopy(scripted_intent_record)}
                    if scripted_intent_record is not None
                    else {}
                ),
            },
            location_id=location_id,
        )
        # @section:turn_selection_and_schedule - 选择候选并构造即时或世界步调度结果
        if scripted_signature is None:
            selected = self._select_candidate(actor_id, tick, candidates)
        else:
            selected_matches = [
                candidate
                for candidate in candidates
                if candidate["signature"] == scripted_signature
            ]
            if len(selected_matches) != 1:
                raise ContractViolation(
                    "scripted intent candidate did not survive candidate assembly exactly once"
                )
            selected = deepcopy(dict(selected_matches[0]))
        selected_spec = candidate_physical_commitments[selected["signature"]]
        scheduled_claims = (
            ()
            if world_step_context is None
            else self._conflict_claims_for_operation(actor_id, selected_spec)
        )
        selection_payload: dict[str, Any] = {
            "decision_id": decision_id,
            "candidate": selected,
            "physical_commitment": deepcopy(selected_spec),
            "body_effect_commitments": deepcopy(
                candidate_body_effect_commitments[selected["signature"]]
            ),
            "unselected_signatures": [
                item["signature"] for item in candidates if item != selected
            ],
            "choice_key_hex": (
                f"{keyed_u64(self.config['seed'], 'selection', actor_id, tick, selected['signature']):016x}"
            ),
        }
        if world_step_context is not None:
            selection_payload.update(
                {
                    "source_world_step": world_step_context.world_step,
                    "source_snapshot_hash": world_step_context.world_snapshot_hash,
                    "world_step_context_commitment_sha256": (
                        world_step_context.commitment_sha256
                    ),
                    "conflict_claims": _claim_payloads(scheduled_claims),
                }
            )
        if scripted_intent_record is not None:
            selection_payload["scripted_intent"] = deepcopy(
                scripted_intent_record
            )
        selection = self._commit(
            tick=tick,
            phase="select",
            kind="candidate_selected",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[candidate_event["event_id"]],
            payload=selection_payload,
            location_id=location_id,
        )
        scheduled_action = (
            None
            if world_step_context is None
            else PreparedAction.from_context(
                world_step_context,
                actor_id=actor_id,
                decision_id=decision_id,
                candidate_signature=selected["signature"],
                physical_commitment=selected_spec,
                conflict_claims=scheduled_claims,
            )
        )
        return _PreparedActorTurn(
            actor_id=actor_id,
            tick=tick,
            decision_id=decision_id,
            candidate_signature=selected["signature"],
            selection_event_id=selection["event_id"],
            location_id=location_id,
            physical_commitment=deepcopy(selected_spec),
            body_effect_commitments=tuple(
                deepcopy(
                    candidate_body_effect_commitments[selected["signature"]]
                )
            ),
            scheduled_action=scheduled_action,
        )

    # @section:resident_learning_ingest_and_lifecycle - M5 来源摄取、修订、衰退与历史保留
    def _learning_semantics_from_spec(
        self,
        *,
        actor_id: str,
        spec: Mapping[str, Any],
        semantic_prefix: str,
    ) -> dict[str, Any]:
        operation = str(spec["operation"])
        resource = spec.get("resource")
        domain = (
            "hydration"
            if resource == "water"
            else "nutrition"
            if resource == "food"
            else "injury"
            if resource == "basic_care"
            else "thermal"
            if resource == "thermal_support" or operation == "rest_body"
            else "fatigue"
            if operation == "move"
            else "nutrition"
        )
        operation_domain = str(spec.get("operation_domain", operation))
        location_ids = (
            [str(spec["from_location_id"])]
            if operation == "move" and "from_location_id" in spec
            else []
        )
        return {
            "semantic_slot": f"{semantic_prefix}:{operation_domain}:{domain}",
            "epistemic_kind": EPISTEMIC_NATURALISTIC_RULE,
            "content": f"visible-{operation_domain}-can-contribute-to-{domain}",
            "applicability": {
                "domains": [domain],
                "location_ids": location_ids,
                "actor_stages": ["capable"],
                "preconditions": ["owner-private-source-is-retrievable"],
            },
            "goal_contributions": {
                "domains": [domain],
                "expected_relief_u64": 50,
            },
            "plan_fragment": {
                "physical_spec": deepcopy(dict(spec)),
                "expected_observables": [f"{operation}-settles-visibly"],
                "expected_failures": [f"{operation}-is-rejected-or-blocked"],
            },
            "requirements": {
                "capabilities": [f"operation:{operation}"],
                "affordances": [f"visible-plan:{operation_domain}"],
            },
            "cost_risk_delay": {
                "effort_u64": 5,
                "risk_u64": 5,
                "delay_ticks": 1,
            },
        }

    @staticmethod
    def _learning_record_tokens(
        tokens: Iterable[str], prefixes: Mapping[str, str]
    ) -> tuple[str, str, str] | None:
        parsed: dict[str, list[str]] = {key: [] for key in prefixes}
        for token in tokens:
            for key, prefix in prefixes.items():
                if token.startswith(prefix):
                    value = token[len(prefix) :]
                    if value:
                        parsed[key].append(value)
        if any(len(values) != 1 for values in parsed.values()):
            return None
        return parsed["template"][0], parsed["root_source"][0], parsed[
            "epistemic_kind"
        ][0]

    def _commit_learning_source(
        self,
        *,
        actor_id: str,
        tick: int,
        location_id: str,
        observation_event_id: str,
        evidence_parent_ids: Iterable[str],
        source: Mapping[str, Any],
    ) -> dict[str, Any]:
        assert self.reducer.state is not None
        learning_state = self.reducer.state["resident_learning"]
        return self._commit(
            tick=tick,
            phase="remember",
            kind="resident_learning_source_recorded",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[observation_event_id, *evidence_parent_ids],
            payload={
                "source": deepcopy(dict(source)),
                "pack_ref": deepcopy(
                    learning_state["pack_refs"][PACK_KIND_LEARNING_SOURCE_LINEAGE]
                ),
            },
            location_id=location_id,
        )

    def _apply_learning_source(
        self,
        *,
        actor_id: str,
        tick: int,
        location_id: str,
        source_event: Mapping[str, Any],
        semantics: Mapping[str, Any] | None,
        target_rule_id: str | None = None,
        contextual_failure: bool = False,
    ) -> str | None:
        assert self.reducer.state is not None
        learning_state = self.reducer.state["resident_learning"]
        learning_actor = learning_state["actors"][actor_id]
        lifecycle_pack, lifecycle_pack_ref = (
            self._effective_learning_memory_pack_and_ref()
        )
        update_pack = learning_state["selected_packs"][
            PACK_KIND_LEARNING_UPDATE_REVISION
        ]
        source = source_event["payload"]["source"]
        refs = {
            PACK_KIND_LEARNING_MEMORY_LIFECYCLE: deepcopy(
                lifecycle_pack_ref
            ),
            PACK_KIND_LEARNING_UPDATE_REVISION: deepcopy(
                learning_state["pack_refs"][PACK_KIND_LEARNING_UPDATE_REVISION]
            ),
        }
        existing: Mapping[str, Any] | None = None
        if target_rule_id is not None:
            existing = learning_actor["rules"].get(target_rule_id)
        elif semantics is not None:
            exact = [
                rule
                for rule in learning_actor["rules"].values()
                if rule["semantic_slot"] == semantics["semantic_slot"]
                and rule["epistemic_kind"] == source["epistemic_kind"]
                and rule["plan_fragment"]["physical_spec"]
                == semantics["plan_fragment"]["physical_spec"]
                and rule["lifecycle"]["status"]
                not in {"superseded", "forgotten"}
            ]
            if exact:
                existing = sorted(exact, key=lambda item: item["rule_id"])[0]
        if existing is not None:
            head_id = learning_actor["rule_heads"][existing["rule_id"]]
            revised, _ = revise_learning_rule(
                existing,
                source_event_id=source_event["event_id"],
                source=source,
                tick=tick,
                update_pack=update_pack,
                contextual_failure=contextual_failure,
            )
            revision = self._commit(
                tick=tick,
                phase="remember",
                kind="resident_rule_revised",
                actor_id=actor_id,
                scope="private",
                owner_actor_id=actor_id,
                parents=[source_event["event_id"], head_id],
                payload={
                    "rule": revised,
                    "source_event_id": source_event["event_id"],
                    "previous_head_event_id": head_id,
                    "pack_refs": refs,
                },
                location_id=location_id,
            )
            return revision["event_id"]
        if semantics is None:
            return None
        capacity = lifecycle_pack["values"]["rule_capacity_u64"]
        if len(learning_actor["rules"]) >= capacity:
            return None
        rule_id = (
            f"learned:{actor_id}:{sha256_json({'slot': semantics['semantic_slot'], 'kind': source['epistemic_kind'], 'root': source['root_source_id']})[:16]}"
        )
        formed_rule = form_learning_rule(
            actor_id=actor_id,
            rule_id=rule_id,
            source_event_id=source_event["event_id"],
            source=source,
            semantics=semantics,
            tick=tick,
            update_pack=update_pack,
        )
        formed = self._commit(
            tick=tick,
            phase="remember",
            kind="resident_rule_formed",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[source_event["event_id"]],
            payload={
                "rule": formed_rule,
                "source_event_id": source_event["event_id"],
                "previous_head_event_id": None,
                "pack_refs": refs,
            },
            location_id=location_id,
        )
        weak_alternatives = [
            rule
            for other_id, rule in learning_actor["rules"].items()
            if other_id != rule_id
            and rule["semantic_slot"] == formed_rule["semantic_slot"]
            and rule["epistemic_kind"] == formed_rule["epistemic_kind"]
            and rule["lifecycle"]["status"] == LEARNING_RULE_ACTIVE
            and rule["confidence_u64"]
            < update_pack["values"]["supersede_below_confidence_u64"]
        ]
        for alternative in sorted(weak_alternatives, key=lambda item: item["rule_id"]):
            alternative_head = learning_actor["rule_heads"][alternative["rule_id"]]
            superseded = supersede_learning_rule(
                alternative, replacement_rule_id=rule_id
            )
            self._commit(
                tick=tick,
                phase="remember",
                kind="resident_rule_lifecycle_changed",
                actor_id=actor_id,
                scope="private",
                owner_actor_id=actor_id,
                parents=[alternative_head, formed["event_id"]],
                payload={
                    "rule": superseded,
                    "previous_head_event_id": alternative_head,
                    "transition": "superseded",
                    "pack_refs": refs,
                },
                location_id=location_id,
            )
        return formed["event_id"]

    def _selected_learning_rule_from_settlement(
        self, settlement: Mapping[str, Any]
    ) -> tuple[str | None, str | None]:
        attempt = next(
            (
                self.journal.get(parent_id)
                for parent_id in settlement["parent_event_ids"]
                if self.journal.get(parent_id)["kind"] == "action_attempted"
            ),
            None,
        )
        if attempt is None:
            return None, None
        selection = self.journal.get(attempt["parent_event_ids"][0])
        candidate_event = next(
            (
                self.journal.get(parent_id)
                for parent_id in selection["parent_event_ids"]
                if self.journal.get(parent_id)["kind"] == "candidates_generated"
            ),
            None,
        )
        if candidate_event is None:
            return None, None
        signature = settlement["payload"]["candidate_signature"]
        origin = candidate_event["payload"].get("agency_candidate_origins", {}).get(
            signature, {}
        )
        return origin.get("knowledge_id"), candidate_event["event_id"]

    @staticmethod
    def _is_parent_seizure_supply_failure(
        settlement: Mapping[str, Any],
    ) -> bool:
        payload = settlement.get("payload", {})
        commitment = payload.get("physical_commitment", {})
        return bool(
            settlement.get("kind") == "action_settled"
            and payload.get("status") == "REJECTED"
            and payload.get("reason") == "source-resource-insufficient"
            and commitment.get("operation") == "seize_resource"
            and commitment.get("operation_domain") == "m7a_resource_seizure"
        )

    def _ingest_resident_learning(
        self,
        *,
        actor_id: str,
        tick: int,
        location_id: str,
        observation_event: Mapping[str, Any],
    ) -> None:
        assert self.reducer.state is not None
        state = self.reducer.state
        if state["actors"][actor_id]["stage"] != "capable":
            return
        learning_state = state["resident_learning"]
        learning_actor = learning_state["actors"][actor_id]
        source_pack = learning_state["selected_packs"][
            PACK_KIND_LEARNING_SOURCE_LINEAGE
        ]
        lifecycle_pack, lifecycle_pack_ref = (
            self._effective_learning_memory_pack_and_ref()
        )
        update_pack = learning_state["selected_packs"][
            PACK_KIND_LEARNING_UPDATE_REVISION
        ]
        processed = set(learning_actor["processed_evidence_event_ids"])
        source_capacity = lifecycle_pack["values"]["source_capacity_u64"]
        settlements = self.journal.export_kind(
            "action_settled", before_tick=tick
        )

        for settlement in settlements:
            if (
                len(learning_actor["sources"]) >= source_capacity
                or settlement["event_id"] in processed
            ):
                continue
            if settlement["actor_id"] == actor_id:
                target_rule_id, candidate_event_id = (
                    self._selected_learning_rule_from_settlement(settlement)
                )
                parent_seizure_feedback = bool(
                    self._resident_parent_enabled
                    and candidate_event_id is not None
                    and target_rule_id is None
                    and self._is_parent_seizure_supply_failure(settlement)
                )
                if candidate_event_id is None or (
                    target_rule_id not in learning_actor["rules"]
                    and not parent_seizure_feedback
                ):
                    continue
                outcome = (
                    "success"
                    if settlement["payload"]["status"] == "COMPLETED"
                    else "failure"
                )
                source = build_learning_source(
                    source_id=f"source:direct:{actor_id}:{settlement['event_id']}",
                    stage=SOURCE_DIRECT_OUTCOME,
                    root_source_id=f"world-outcome:{settlement['event_id']}",
                    evidence_event_ids=[settlement["event_id"], candidate_event_id],
                    epistemic_kind=(
                        EPISTEMIC_NATURALISTIC_RULE
                        if parent_seizure_feedback
                        else learning_actor["rules"][target_rule_id][
                            "epistemic_kind"
                        ]
                    ),
                    outcome=outcome,
                    failure_reason=(
                        None
                        if outcome == "success"
                        else str(settlement["payload"]["reason"])
                    ),
                    payload=settlement["payload"],
                )
                source_event = self._commit_learning_source(
                    actor_id=actor_id,
                    tick=tick,
                    location_id=location_id,
                    observation_event_id=observation_event["event_id"],
                    evidence_parent_ids=[settlement["event_id"], candidate_event_id],
                    source=source,
                )
                if not parent_seizure_feedback:
                    self._apply_learning_source(
                        actor_id=actor_id,
                        tick=tick,
                        location_id=location_id,
                        source_event=source_event,
                        semantics=None,
                        target_rule_id=target_rule_id,
                        contextual_failure=(
                            outcome == "failure"
                            and any(
                                token
                                in str(settlement["payload"]["reason"]).lower()
                                for token in ("location", "path", "source", "tool")
                            )
                        ),
                    )
                processed.add(settlement["event_id"])
                processed.add(candidate_event_id)
                continue
            if (
                settlement["location_id"] != location_id
                or state["actors"][actor_id].get("space_id") is not None
                or state["actors"].get(settlement["actor_id"], {}).get("space_id")
                is not None
            ):
                continue
            spec = settlement["payload"].get("physical_commitment", {})
            if spec.get("operation") not in {
                "consume_resource",
                "gather_resource",
                "move",
                "rest_body",
                "transform_resource",
            }:
                continue
            adapted = adapt_demonstrated_spec(
                spec,
                learner_actor_id=actor_id,
                observed_actor_id=settlement["actor_id"],
            )
            outcome = (
                "success"
                if settlement["payload"]["status"] == "COMPLETED"
                else "failure"
            )
            source = build_learning_source(
                source_id=f"source:demo:{actor_id}:{settlement['event_id']}",
                stage=SOURCE_OBSERVED_DEMONSTRATION,
                root_source_id=f"world-demonstration:{settlement['event_id']}",
                evidence_event_ids=[settlement["event_id"]],
                observed_actor_id=settlement["actor_id"],
                epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
                outcome=outcome,
                failure_reason=(
                    None if outcome == "success" else str(settlement["payload"]["reason"])
                ),
                payload=settlement["payload"],
            )
            source_event = self._commit_learning_source(
                actor_id=actor_id,
                tick=tick,
                location_id=location_id,
                observation_event_id=observation_event["event_id"],
                evidence_parent_ids=[settlement["event_id"]],
                source=source,
            )
            self._apply_learning_source(
                actor_id=actor_id,
                tick=tick,
                location_id=location_id,
                source_event=source_event,
                semantics=self._learning_semantics_from_spec(
                    actor_id=actor_id,
                    spec=adapted,
                    semantic_prefix="observed-demonstration",
                ),
                contextual_failure=outcome == "failure",
            )
            processed.add(settlement["event_id"])

        prefixes = source_pack["values"]["record_token_prefixes"]
        for object_id, item in sorted(state.get("objects", {}).items()):
            if len(learning_actor["sources"]) >= source_capacity:
                break
            accessible, _ = object_accessible(state, actor_id, object_id)
            if not accessible or item["object_kind"] not in {"record", "marker"}:
                continue
            parsed = self._learning_record_tokens(item["mark_tokens"], prefixes)
            if parsed is None:
                continue
            template_id, root_source_id, epistemic_kind = parsed
            evidence_event_id = state["last_fact_by_object"].get(object_id)
            if evidence_event_id is None or evidence_event_id in processed:
                continue
            try:
                template = source_template_by_id(source_pack, template_id)
            except ContractViolation:
                continue
            if template["epistemic_kind"] != epistemic_kind:
                continue
            source = build_learning_source(
                source_id=f"source:record:{actor_id}:{object_id}:{evidence_event_id}",
                stage=SOURCE_EXPRESSION_OR_RECORD,
                root_source_id=root_source_id,
                evidence_event_ids=[evidence_event_id],
                carrier_object_id=object_id,
                template_id=template_id,
                epistemic_kind=epistemic_kind,
                outcome="exposure",
                payload={
                    "object_id": object_id,
                    "mark_tokens": deepcopy(item["mark_tokens"]),
                },
            )
            source_event = self._commit_learning_source(
                actor_id=actor_id,
                tick=tick,
                location_id=location_id,
                observation_event_id=observation_event["event_id"],
                evidence_parent_ids=[evidence_event_id],
                source=source,
            )
            self._apply_learning_source(
                actor_id=actor_id,
                tick=tick,
                location_id=location_id,
                source_event=source_event,
                semantics=instantiate_record_template(template, actor_id=actor_id),
            )
            processed.add(evidence_event_id)

        refs = {
            PACK_KIND_LEARNING_MEMORY_LIFECYCLE: deepcopy(
                lifecycle_pack_ref
            ),
            PACK_KIND_LEARNING_UPDATE_REVISION: deepcopy(
                learning_state["pack_refs"][PACK_KIND_LEARNING_UPDATE_REVISION]
            ),
        }
        for rule_id in sorted(list(learning_actor["rules"])):
            current = learning_actor["rules"][rule_id]
            decayed, transition = decay_learning_rule(
                current,
                tick=tick,
                lifecycle_pack=lifecycle_pack,
                update_pack=update_pack,
            )
            if decayed is None or transition is None:
                continue
            head_id = learning_actor["rule_heads"][rule_id]
            self._commit(
                tick=tick,
                phase="remember",
                kind="resident_rule_lifecycle_changed",
                actor_id=actor_id,
                scope="private",
                owner_actor_id=actor_id,
                parents=[head_id, self.latest_time_event_id],
                payload={
                    "rule": decayed,
                    "previous_head_event_id": head_id,
                    "transition": transition,
                    "pack_refs": refs,
                },
                location_id=location_id,
            )

    # @section:resident_agency_prepare_chain - M4A Need→Goal→candidate→feasibility→comparison
    def _parent_calibration_pending_care_requests(
        self, *, actor_id: str, tick: int
    ) -> dict[str, dict[str, Any]]:
        """Return actor-known, source-bound care requests awaiting a result."""

        assert self.reducer.state is not None
        state = self.reducer.state
        if (
            not self._resident_parent_enabled
            or not self._resident_relation_enabled
            or state["resident_relation"]["execution"]["mode"]
            != CALIBRATION_MODE
        ):
            return {}
        candidate_signals: list[tuple[str, Mapping[str, Any]]] = []
        for signal in state["signals"].values():
            target_actor_id = signal.get("recipient_actor_id")
            if (
                signal.get("sender_actor_id") == actor_id
                and signal.get("operation_domain") == "relation_care_request"
                and isinstance(target_actor_id, str)
                and signal.get("trace_tokens")
                == ["directed-care-request", target_actor_id]
                and tick <= signal.get("expires_tick", -1)
            ):
                candidate_signals.append((target_actor_id, signal))
        if not candidate_signals:
            return {}

        events = self.journal.export_kinds(
            {"resident_body_state_changed", "resident_care_settled"}
        )
        latest_episode_sequence = max(
            (
                event["sequence"]
                for event in events
                if event["kind"] == "resident_body_state_changed"
                and event["payload"].get("actor_id") == actor_id
                and event["payload"]["before_channels"]["injury_u64"] == 0
                and event["payload"]["after_channels"]["injury_u64"] > 0
            ),
            default=0,
        )
        care_results = [
            event for event in events if event["kind"] == "resident_care_settled"
        ]
        pending: dict[str, dict[str, Any]] = {}
        for target_actor_id, signal in candidate_signals:
            source_event = self.journal.get(signal["source_event_id"])
            if source_event["sequence"] < latest_episode_sequence:
                continue
            matching_result = any(
                event["sequence"] > source_event["sequence"]
                and event["payload"].get("provider_actor_id")
                == target_actor_id
                and event["payload"].get("target_actor_id") == actor_id
                for event in care_results
            )
            if matching_result:
                continue
            prior = pending.get(target_actor_id)
            if (
                prior is None
                or source_event["sequence"] > prior["source_event"]["sequence"]
            ):
                pending[target_actor_id] = {
                    "signal": deepcopy(signal),
                    "source_event": deepcopy(source_event),
                }
        return pending


    def _relation_care_candidates(
        self,
        *,
        actor_id: str,
        tick: int,
        current_q_event: Mapping[str, Any] | None = None,
        current_q_trace: Mapping[str, Any] | None = None,
        pending_care_requests: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> dict[str, Any]:
        assert self.reducer.state is not None
        empty = {
            "candidates": [],
            "specs": {},
            "origins": {},
            "assessments": {},
            "comparison_evidence": {},
            "parent_event_ids": [],
        }
        if not self._resident_relation_enabled:
            return empty
        state = self.reducer.state
        relation = state["resident_relation"]
        actor_relation = relation["actors"][actor_id]
        provider = state["actors"][actor_id]
        provider_body = state["resident_body"]["actors"][actor_id]
        provider_account = state["accounts"][provider["account_id"]]
        care_pack = relation["selected_packs"][PACK_KIND_RELATION_CARE_ACTION_COST]
        calibration_parent = (
            self._resident_parent_enabled
            and relation["execution"]["mode"] == CALIBRATION_MODE
        )
        pending_requests = (
            self._parent_calibration_pending_care_requests(
                actor_id=actor_id,
                tick=tick,
            )
            if pending_care_requests is None
            else deepcopy(dict(pending_care_requests))
        )
        result = deepcopy(empty)
        event_cache: dict[str, dict[str, Any] | None] = {}

        def event_by_id(event_id: str) -> dict[str, Any] | None:
            if event_id not in event_cache:
                try:
                    event_cache[event_id] = self.journal.get(event_id)
                except ContractViolation:
                    event_cache[event_id] = None
            return event_cache[event_id]

        def known_target_location(
            component: Mapping[str, Any], target_actor_id: str
        ) -> str | None:
            for source_event_id in reversed(component["source_event_ids"]):
                source_event = event_by_id(source_event_id)
                if source_event is None:
                    continue
                for evidence_event_id in reversed(
                    source_event["payload"]["source"]["evidence_event_ids"]
                ):
                    evidence = event_by_id(evidence_event_id)
                    if evidence is None:
                        continue
                    payload = evidence["payload"]
                    named_actor_ids = {
                        evidence.get("actor_id"),
                        payload.get("provider_actor_id"),
                        payload.get("target_actor_id"),
                        payload.get("sender_actor_id"),
                        payload.get("recipient_actor_id"),
                    }
                    seeded_actor = payload.get("actor")
                    if isinstance(seeded_actor, Mapping):
                        named_actor_ids.add(seeded_actor.get("actor_id"))
                    if (
                        target_actor_id in named_actor_ids
                        and isinstance(evidence.get("location_id"), str)
                    ):
                        return evidence["location_id"]
            return None

        def add_built(built: Mapping[str, Any] | None) -> None:
            if built is None:
                return
            signature = built["candidate"]["signature"]
            if signature in result["specs"]:
                raise ContractViolation(
                    f"duplicate relation candidate signature: {signature}"
                )
            result["candidates"].append(deepcopy(built["candidate"]))
            result["specs"][signature] = deepcopy(built["spec"])
            result["origins"][signature] = deepcopy(built["origin"])
            result["assessments"][signature] = deepcopy(built["assessment"])
            result["comparison_evidence"][signature] = deepcopy(
                built["comparison_evidence"]
            )
            result["parent_event_ids"].extend(
                built["comparison_evidence"]["evidence_event_ids"]
            )

        for target_actor_id, edge in sorted(actor_relation["edges"].items()):
            target = state["actors"].get(target_actor_id)
            if target is None:
                continue
            target_body = state["resident_body"]["actors"][target_actor_id]
            willingness = edge["components"].get(
                "trust_by_domain:care_willingness"
            )
            if willingness is not None:
                care_built = build_care_candidate(
                    provider_actor_id=actor_id,
                    target_actor_id=target_actor_id,
                    provider_account_id=provider["account_id"],
                    relation_event_id=willingness["last_event_id"],
                    relation_component_key_value=willingness["component_key"],
                    relation_estimate_i64=willingness["estimate_i64"],
                    care_pack=care_pack,
                    known_context={
                        "provider_location_id": provider["location_id"],
                        "target_location_id": target["location_id"],
                        "target_alive": target["alive"],
                        "target_injury_u64": target_body["channels"]["injury_u64"],
                        "target_last_rest_tick": target_body["support"]["last_rest_tick"],
                        "current_tick": tick,
                        "provider_basic_care_u64": provider_account["balances"].get(
                            "basic_care", 0
                        ),
                        "provider_action_u64": provider_body["capabilities"]["effective"][
                            "action_u64"
                        ],
                        "provider_labor_u64": provider_body["capabilities"]["effective"][
                            "labor_u64"
                        ],
                    },
                )
                matching_current_request = bool(
                    calibration_parent
                    and care_built is not None
                    and current_q_event is not None
                    and current_q_trace is not None
                    and current_q_trace.get("kind") == "current_request"
                    and current_q_trace.get("arrived") is True
                    and current_q_trace.get("recipient_actor_id") == actor_id
                    and current_q_trace.get("actor_id") == target_actor_id
                    and current_q_trace.get("operation_domain")
                    == "relation_care_request"
                )
                if matching_current_request:
                    assert care_built is not None
                    assert current_q_event is not None
                    care_built["comparison_evidence"]["evidence_event_ids"] = (
                        _unique(
                            [
                                *care_built["comparison_evidence"][
                                    "evidence_event_ids"
                                ],
                                current_q_event["event_id"],
                            ]
                        )
                    )
                add_built(care_built)
                request_built = build_request_care_candidate(
                    requester_actor_id=actor_id,
                    target_actor_id=target_actor_id,
                    relation_event_id=willingness["last_event_id"],
                    relation_component_key_value=willingness["component_key"],
                    relation_estimate_i64=willingness["estimate_i64"],
                    care_pack=care_pack,
                    known_context={
                        "requester_location_id": provider["location_id"],
                        "target_location_id": target["location_id"],
                        "target_alive": target["alive"],
                        "requester_injury_u64": provider_body["channels"]["injury_u64"],
                        "requester_action_u64": provider_body["capabilities"]["effective"]["action_u64"],
                    },
                )
                pending = pending_requests.get(target_actor_id)
                if request_built is not None and pending is not None:
                    request_built["assessment"]["status"] = "known_blocked"
                    request_built["assessment"]["blocker_codes"] = _unique(
                        [
                            *request_built["assessment"]["blocker_codes"],
                            "care_request_pending",
                        ]
                    )
                    request_built["comparison_evidence"]["evidence_event_ids"] = (
                        _unique(
                            [
                                *request_built["comparison_evidence"][
                                    "evidence_event_ids"
                                ],
                                pending["source_event"]["event_id"],
                            ]
                        )
                    )
                add_built(request_built)
                known_location = known_target_location(
                    willingness, target_actor_id
                )
                neighbors = sorted(
                    state["locations"][provider["location_id"]]["neighbors"]
                )
                if neighbors:
                    add_built(
                        build_relation_avoid_candidate(
                            actor_id=actor_id,
                            target_actor_id=target_actor_id,
                            from_location_id=provider["location_id"],
                            to_location_id=neighbors[0],
                            relation_event_id=willingness["last_event_id"],
                            relation_component_key_value=willingness["component_key"],
                            relation_estimate_i64=willingness["estimate_i64"],
                            care_pack=care_pack,
                            known_context={
                                "known_target_location_id": known_location,
                                "own_location_id": provider["location_id"],
                                "known_neighbor_ids": neighbors,
                                "movement_work_u64": provider_body["capabilities"]["effective"]["movement_work_u64"],
                            },
                        )
                    )
            followthrough = edge["components"].get(
                "trust_by_domain:resource_followthrough"
            )
            if followthrough is not None:
                add_built(
                    build_relation_resource_cooperation_candidate(
                        provider_actor_id=actor_id,
                        target_actor_id=target_actor_id,
                        provider_account_id=provider["account_id"],
                        target_account_id=target["account_id"],
                        relation_event_id=followthrough["last_event_id"],
                        relation_component_key_value=followthrough["component_key"],
                        relation_estimate_i64=followthrough["estimate_i64"],
                        care_pack=care_pack,
                        known_context={
                            "provider_location_id": provider["location_id"],
                            "target_location_id": target["location_id"],
                            "target_alive": target["alive"],
                            "target_injury_u64": target_body["channels"]["injury_u64"],
                            "provider_basic_care_u64": provider_account["balances"].get("basic_care", 0),
                            "provider_action_u64": provider_body["capabilities"]["effective"]["action_u64"],
                        },
                    )
                )
        result["parent_event_ids"] = _unique(result["parent_event_ids"])
        return result

    def _parent_seizure_failure_feedback(
        self,
        *,
        actor_id: str,
        candidate_signature: str,
        spec: Mapping[str, Any],
    ) -> dict[str, Any] | None:
        """Return replayable private feedback for one parent-v13 seizure key.

        A settled insufficient-source failure remains blocking until the actor
        receives an ordinary observation of a later world fact that places the
        same resource into the same source account.  Current target inventory,
        elapsed time, and unrelated facts are intentionally not consulted.
        """

        if not (self._resident_parent_enabled and self._resident_learning_enabled):
            return None
        assert self.reducer.state is not None
        learning_actor = self.reducer.state["resident_learning"]["actors"][
            actor_id
        ]
        matching: list[tuple[Mapping[str, Any], Mapping[str, Any]]] = []
        for record in learning_actor["sources"]:
            source = record["source"]
            if (
                source["stage"] != SOURCE_DIRECT_OUTCOME
                or source["outcome"] != "failure"
                or source["failure_reason"] != "source-resource-insufficient"
            ):
                continue
            settlements = [
                self.journal.get(event_id)
                for event_id in source["evidence_event_ids"]
                if self.journal.get(event_id)["kind"] == "action_settled"
            ]
            if len(settlements) != 1:
                continue
            settlement = settlements[0]
            commitment = settlement["payload"].get("physical_commitment", {})
            if not self._is_parent_seizure_supply_failure(settlement):
                continue
            if (
                settlement["actor_id"] == actor_id
                and commitment.get("source_account_id")
                == spec.get("source_account_id")
                and commitment.get("target_actor_id")
                == spec.get("target_actor_id")
                and commitment.get("resource") == spec.get("resource")
                and commitment.get("amount") == spec.get("amount")
            ):
                matching.append((record, settlement))
        if not matching:
            return None
        failure_record, failure_settlement = max(
            matching,
            key=lambda pair: self.journal.get(pair[0]["event_id"])["sequence"],
        )
        replenishment_observations: list[Mapping[str, Any]] = []
        failure_sequence = failure_settlement["sequence"]
        for event in self.journal.export_kinds(
            {"observation_recorded", THREAT_OBSERVATION_RECORDED}
        ):
            if event["owner_actor_id"] != actor_id or event["sequence"] <= failure_sequence:
                continue
            if event["kind"] == "observation_recorded":
                observed_event_ids = event["payload"]["observed_event_ids"]
            elif event["kind"] == THREAT_OBSERVATION_RECORDED:
                observed_event_ids = [
                    event["payload"]["observation"]["source_event_id"]
                ]
            else:
                continue
            for observed_event_id in observed_event_ids:
                fact = self.journal.get(observed_event_id)
                if fact["sequence"] <= failure_sequence:
                    continue
                payload = fact["payload"]
                if (
                    fact["kind"] == "resource_transferred"
                    and payload.get("destination_account_id")
                    == spec.get("source_account_id")
                    and payload.get("resource") == spec.get("resource")
                    and isinstance(payload.get("amount"), int)
                    and payload["amount"] > 0
                ):
                    replenishment_observations.append(event)
                    break
        recovery = (
            max(replenishment_observations, key=lambda event: event["sequence"])
            if replenishment_observations
            else None
        )
        feedback_event_id = failure_record["event_id"]
        return {
            "blocked": recovery is None,
            "failure_source_event_id": feedback_event_id,
            "failure_settlement_event_id": failure_settlement["event_id"],
            "recovery_observation_event_id": (
                None if recovery is None else recovery["event_id"]
            ),
            "candidate_signature": candidate_signature,
            "parent_event_ids": _unique(
                [
                    feedback_event_id,
                    *(
                        []
                        if recovery is None
                        else [recovery["event_id"]]
                    ),
                ]
            ),
        }

    def _parent_body_recovery_candidates(
        self,
        *,
        actor_id: str,
        tick: int,
        active_goal: Mapping[str, Any] | None,
        goal_event_id: str,
        existing_signatures: Sequence[str],
        defer_for_startable_threat: bool,
    ) -> dict[str, Any]:
        """Expose ordinary actual rest as a source-bound self-care prerequisite.

        The M3A body contract only lets settled basic care recover injury after
        actual rest in the preceding World Step.  Parent-v13 therefore exposes
        that already-existing physical operation when an injury Goal, owned
        care supply, and the actor's own body support head make it relevant.
        It does not seed an adult rule or read another actor's private state.
        """

        empty: dict[str, Any] = {
            "candidates": [],
            "specs": {},
            "origins": {},
            "assessments": {},
            "comparison_evidence": {},
            "parent_event_ids": [],
        }
        if (
            not self._resident_parent_enabled
            or not self._resident_body_enabled
            or not self._resident_ecology_enabled
            or active_goal is None
            or active_goal["domain"] != "injury"
            or defer_for_startable_threat
        ):
            return empty
        assert self.reducer.state is not None
        state = self.reducer.state
        actor = state["actors"][actor_id]
        account = state["accounts"][actor["account_id"]]
        if account["balances"].get("basic_care", 0) <= 0:
            return empty
        location_id = actor["location_id"]
        signature = f"rest:{location_id}"
        if signature in set(existing_signatures):
            return empty
        body_actor = state["resident_body"]["actors"][actor_id]
        location = state["resident_ecology"]["selected_pack"]["values"][
            "locations"
        ][location_id]
        blockers: list[str] = []
        if body_actor["capabilities"]["effective"]["action_u64"] == 0:
            blockers.append("known_action_capability_unavailable")
        if not location["rest_supported"]:
            blockers.append("known_rest_unsupported_here")
        if body_actor["support"]["last_rest_tick"] == tick - 1:
            blockers.append("known_prior_rest_already_satisfied")
        spec = {
            "operation": "rest_body",
            "target_actor_id": actor_id,
            "actual_duration_ticks": 1,
            "operation_domain": "body_rest",
        }
        empty["candidates"].append(
            _candidate(
                signature=signature,
                primitive="rest_at_current_location",
                operation_intent="rest-before-owned-basic-care",
                local_change="spend-one-world-step-resting",
                expected_observable="rest-settled-or-rejected",
                target_actor_id=actor_id,
            )
        )
        empty["specs"][signature] = spec
        empty["origins"][signature] = {
            "affordance_id": "parent-body-rest-before-owned-basic-care",
            "knowledge_id": None,
            "source_event_id": goal_event_id,
            "certainty_u64": 100,
            "contributing_goal_id": active_goal["goal_id"],
            "reason": "source-backed-body-recovery-prerequisite",
        }
        empty["assessments"][signature] = {
            "status": "known_blocked" if blockers else "startable",
            "blocker_codes": blockers,
            "uncertainty_codes": [],
            "evidence_event_ids": [goal_event_id],
            "physical_commitment_sha256": sha256_json(spec),
        }
        empty["comparison_evidence"][signature] = {
            "progress_kind": "indirect",
            "time_to_effect_ticks": 2,
            "reversibility": "reversible",
            "risk_u64": 0,
            "uncertainty_u64": 0,
            "resource_opportunity_cost_u64": 0,
            "evidence_event_ids": [goal_event_id],
        }
        return empty

    def _resident_threat_candidates(
        self,
        *,
        actor_id: str,
        tick: int,
        observation_event: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Build M7A candidates without removing any ordinary M4A alternative."""

        empty: dict[str, Any] = {
            "candidates": [],
            "specs": {},
            "origins": {},
            "assessments": {},
            "comparison_evidence": {},
            "parent_event_ids": [],
        }
        if not self._resident_threat_enabled:
            return empty
        assert self.reducer.state is not None
        state = self.reducer.state
        threat = state["resident_threat"]
        actor = state["actors"][actor_id]

        def add(
            *,
            signature: str,
            spec: Mapping[str, Any],
            target_actor_id: str,
            source_event_id: str,
            reason: str,
            risk_u64: int,
            uncertainty_u64: int = 0,
            blocker_codes: Sequence[str] = (),
            additional_parent_event_ids: Sequence[str] = (),
            evidence_event_ids: Sequence[str] = (),
        ) -> None:
            if signature in empty["specs"]:
                raise ContractViolation(f"duplicate threat candidate signature: {signature}")
            empty["candidates"].append(
                _candidate(
                    signature=signature,
                    primitive=f"m7a_{spec['operation']}",
                    operation_intent=reason,
                    local_change="attempt-one-authority-bounded-social-action",
                    expected_observable="settled-public-consequence-or-explicit-failure",
                    target_actor_id=target_actor_id,
                )
            )
            empty["specs"][signature] = deepcopy(dict(spec))
            empty["origins"][signature] = {
                "affordance_id": f"m7a:{signature}",
                "knowledge_id": None,
                "source_event_id": source_event_id,
                "certainty_u64": max(0, 100 - uncertainty_u64),
                "contributing_goal_id": None,
                "reason": reason,
            }
            empty["assessments"][signature] = {
                "status": "known_blocked" if blocker_codes else "startable",
                "blocker_codes": list(blocker_codes),
                "uncertainty_codes": [],
                "physical_commitment_sha256": sha256_json(spec),
            }
            empty["comparison_evidence"][signature] = {
                "progress_kind": "direct",
                "time_to_effect_ticks": 1,
                "reversibility": "partially_reversible" if spec["operation"] == "attack_actor" else "reversible",
                "risk_u64": risk_u64,
                "uncertainty_u64": uncertainty_u64,
                "resource_opportunity_cost_u64": spec.get("amount", 1),
                "evidence_event_ids": _unique(
                    [source_event_id, *evidence_event_ids]
                ),
            }
            empty["parent_event_ids"].extend(
                [source_event_id, *additional_parent_event_ids]
            )

        actor_threat = threat["actors"][actor_id]
        events = self.journal.export_kinds(
            {
                THREAT_CONTACT_RESOLVED,
                "resident_body_support_applied",
                "signal_emitted",
            }
        )

        # Expose the already-authoritative M3 rest action after a settled M7A
        # HIT. This is still an ordinary compared candidate: the contact does
        # not heal, schedule, or force it, and recovery remains exclusively in
        # M3's rest/care body transition.
        hit_contacts = [
            event
            for event in events
            if event["kind"] == THREAT_CONTACT_RESOLVED
            and event["payload"]["contact"]["target_actor_id"] == actor_id
            and event["payload"]["contact"]["outcome"] == CONTACT_HIT
        ]
        if hit_contacts:
            latest_hit = hit_contacts[-1]
            rested_after_hit = any(
                event["kind"] == "resident_body_support_applied"
                and event["actor_id"] == actor_id
                and event["payload"]["support_kind"] == "rest"
                and event["tick"] > latest_hit["tick"]
                for event in events
            )
            if (
                not rested_after_hit
                and state["resident_body"]["actors"][actor_id]["channels"][
                    "injury_u64"
                ]
                > 0
            ):
                add(
                    signature=f"m7a:recover:rest:{latest_hit['event_id']}",
                    spec={
                        "operation": "rest_body",
                        "target_actor_id": actor_id,
                        "actual_duration_ticks": 1,
                        "operation_domain": "body_rest",
                    },
                    target_actor_id=actor_id,
                    source_event_id=latest_hit["event_id"],
                    reason="rest-after-observed-settled-contact-without-forced-recovery",
                    risk_u64=0,
                )
        pending_move = actor.get("pending_move")
        if pending_move is not None and actor_threat["interpretations"]:
            latest_interpretation_record = sorted(
                actor_threat["interpretations"].values(),
                key=lambda record: record["event_id"],
            )[-1]
            latest_interpretation = latest_interpretation_record[
                "interpretation"
            ]
            option_source_id = (
                sorted(actor_threat["option_sets"])[-1]
                if actor_threat["option_sets"]
                else latest_interpretation_record["event_id"]
            )
            add(
                signature=(
                    "m7a:response:flee-continue:"
                    f"{latest_interpretation['intent_id']}"
                ),
                spec={
                    "operation": "move",
                    "from_location_id": pending_move["from_scene_id"],
                    "to_location_id": pending_move["to_scene_id"],
                    "target_actor_id": actor_id,
                },
                target_actor_id=latest_interpretation["issuer_actor_id"],
                source_event_id=option_source_id,
                reason="continue-previously-selected-escape-path",
                risk_u64=30,
                uncertainty_u64=5,
            )
        intent_records = sorted(
            actor_threat["intents"].values(),
            key=lambda record: record["event_id"],
        )
        for record in intent_records[-1:]:
            intent = record["intent"]
            intent_token = f"intent|{intent['intent_id']}"
            signals = [
                event
                for event in events
                if event["kind"] == "signal_emitted"
                and event["actor_id"] == actor_id
                and intent_token in event["payload"].get("trace_tokens", [])
            ]
            contacts = [
                event
                for event in events
                if event["kind"] == THREAT_CONTACT_RESOLVED
                and event["payload"]["contact"]["attacker_actor_id"] == actor_id
                and event["payload"]["contact"].get("intent_id", intent["intent_id"])
                == intent["intent_id"]
            ]
            target = state["actors"][intent["target_actor_id"]]
            if not signals:
                capability_visible = False
                capability_object_id = intent["capability_object_id"]
                if capability_object_id is not None:
                    item = state.get("objects", {}).get(capability_object_id)
                    capability_visible = bool(
                        item is not None
                        and item["location"] == {"kind": "carried_by_actor", "id": actor_id}
                        and _same_physical_context(actor, target)
                    )
                add(
                    signature=f"m7a:issue-threat:{intent['intent_id']}",
                    spec={
                        "operation": "emit_signal",
                        "operation_domain": "m7a_threat_signal",
                        "target_actor_id": intent["target_actor_id"],
                        "physical_form": "three-short-stone-taps",
                        "trace_tokens": encode_threat_trace(intent, capability_visible=capability_visible),
                    },
                    target_actor_id=intent["target_actor_id"],
                    source_event_id=record["event_id"],
                    reason="issue-directed-demand-without-direct-resource-or-fear-write",
                    risk_u64=5,
                )
            elif not any(event["payload"]["contact"]["outcome"] == CONTACT_HIT for event in contacts):
                add(
                    signature=f"m7a:attack:{intent['intent_id']}",
                    spec={
                        "operation": "attack_actor",
                        "operation_domain": "m7a_attack_contact",
                        "target_actor_id": intent["target_actor_id"],
                        "intent_id": intent["intent_id"],
                    },
                    target_actor_id=intent["target_actor_id"],
                    source_event_id=signals[-1]["event_id"],
                    reason="attempt-contact-with-failable-settlement",
                    risk_u64=90,
                    uncertainty_u64=20,
                )
            else:
                contact = next(
                    event
                    for event in reversed(contacts)
                    if event["payload"]["contact"]["outcome"] == CONTACT_HIT
                )
                signature = f"m7a:seize:{intent['intent_id']}"
                spec = {
                    "operation": "seize_resource",
                    "operation_domain": "m7a_resource_seizure",
                    "resource": intent["resource"],
                    "source_account_id": target["account_id"],
                    "destination_account_id": actor["account_id"],
                    "amount": intent["amount_u64"],
                    "target_actor_id": target["actor_id"],
                    "intent_id": intent["intent_id"],
                    "contact_event_id": contact["event_id"],
                }
                feedback = self._parent_seizure_failure_feedback(
                    actor_id=actor_id,
                    candidate_signature=signature,
                    spec=spec,
                )
                blocked = bool(feedback is not None and feedback["blocked"])
                feedback_source_id = (
                    contact["event_id"]
                    if feedback is None
                    else (
                        feedback["failure_source_event_id"]
                        if blocked
                        else feedback["recovery_observation_event_id"]
                    )
                )
                assert isinstance(feedback_source_id, str)
                add(
                    signature=signature,
                    spec=spec,
                    target_actor_id=target["actor_id"],
                    source_event_id=feedback_source_id,
                    reason=(
                        "settled-source-resource-insufficient-without-new-evidence"
                        if blocked
                        else (
                            "reopened-by-observed-source-resource-replenishment"
                            if feedback is not None
                            else "separate-post-contact-resource-seizure-attempt"
                        )
                    ),
                    risk_u64=60,
                    blocker_codes=(
                        [
                            "settled_source_resource_insufficient_without_new_evidence"
                        ]
                        if blocked
                        else []
                    ),
                    additional_parent_event_ids=(
                        []
                        if feedback is None
                        else [
                            contact["event_id"],
                            *feedback["parent_event_ids"],
                        ]
                    ),
                    evidence_event_ids=(
                        []
                        if feedback is None
                        else feedback["parent_event_ids"]
                    ),
                )

        arrivals = [
            self.journal.get(event_id)
            for event_id in observation_event["payload"]["observed_event_ids"]
            if self.journal.get(event_id)["kind"] == "signal_arrived"
        ]
        if arrivals:
            arrival = arrivals[-1]
            trace = parse_threat_trace(arrival["payload"].get("trace_tokens", []))
            issuer_actor_id = arrival["payload"].get("perceived_source_actor_id")
            if trace is not None and trace["target_actor_id"] == actor_id and isinstance(issuer_actor_id, str):
                interpretation = build_threat_interpretation(
                    interpretation_id=f"threat-interpretation:{actor_id}:{arrival['event_id']}",
                    target_actor_id=actor_id,
                    issuer_actor_id=issuer_actor_id,
                    signal_event_id=arrival["event_id"],
                    trace=trace,
                )
                interpretation_event = self._commit(
                    tick=tick,
                    phase="interpret",
                    kind=THREAT_INTERPRETATION_RECORDED,
                    actor_id=actor_id,
                    scope="private",
                    owner_actor_id=actor_id,
                    parents=[arrival["event_id"]],
                    payload={
                        "interpretation": interpretation,
                        "pack_ref": deepcopy(threat["pack_refs"][PACK_KIND_THREAT_INTERPRETATION]),
                    },
                    location_id=actor["location_id"],
                )
                ordered_options = deterministic_option_order(
                    seed=threat["execution"]["seed"],
                    actor_id=actor_id,
                    signal_event_id=arrival["event_id"],
                )
                options_event = self._commit(
                    tick=tick,
                    phase="candidate",
                    kind=THREAT_OPTIONS_GENERATED,
                    actor_id=actor_id,
                    scope="private",
                    owner_actor_id=actor_id,
                    parents=[interpretation_event["event_id"]],
                    payload={
                        "interpretation_event_id": interpretation_event["event_id"],
                        "options": ordered_options,
                        "pack_ref": deepcopy(threat["pack_refs"][PACK_KIND_THREAT_RESPONSE_OPTIONS]),
                    },
                    location_id=actor["location_id"],
                )
                for option in ordered_options:
                    signature = f"m7a:response:{option}:{trace['intent_id']}"
                    blocker_codes: tuple[str, ...] = ()
                    if option == "flee":
                        neighbors = sorted(state["locations"][actor["location_id"]]["neighbors"])
                        if not neighbors:
                            continue
                        spec = {
                            "operation": "move",
                            "from_location_id": actor["location_id"],
                            "to_location_id": neighbors[0],
                            "target_actor_id": actor_id,
                        }
                    elif option == "comply":
                        spec = {
                            "operation": "m7a_coerced_compliance",
                            "operation_domain": "m7a_coerced_compliance",
                            "resource": trace["resource"],
                            "source_account_id": actor["account_id"],
                            "destination_account_id": state["actors"][issuer_actor_id]["account_id"],
                            "amount": trace["amount_u64"],
                            "target_actor_id": issuer_actor_id,
                            "issuer_actor_id": issuer_actor_id,
                            "intent_id": trace["intent_id"],
                        }
                        own_account = state["accounts"].get(actor["account_id"])
                        if self._resident_parent_enabled and (
                            own_account is None
                            or own_account["balances"].get(trace["resource"], 0)
                            < trace["amount_u64"]
                        ):
                            blocker_codes = ("known_insufficient_resource",)
                    elif option == "counterattack":
                        spec = {
                            "operation": "attack_actor",
                            "operation_domain": "m7a_counterattack_contact",
                            "target_actor_id": issuer_actor_id,
                            "intent_id": trace["intent_id"],
                        }
                    else:
                        spec = {
                            "operation": "emit_signal",
                            "operation_domain": f"m7a_response_{option}",
                            "target_actor_id": issuer_actor_id,
                            "physical_form": "three-short-stone-taps",
                            "trace_tokens": [
                                "m7a-threat-response",
                                f"response|{option}",
                                f"intent|{trace['intent_id']}",
                            ],
                        }
                    add(
                        signature=signature,
                        spec=spec,
                        target_actor_id=issuer_actor_id,
                        source_event_id=options_event["event_id"],
                        reason=f"choose-{option}-without-forced-outcome",
                        risk_u64=80 if option in {"resist", "counterattack"} else 30,
                        uncertainty_u64=10,
                        blocker_codes=blocker_codes,
                    )
        empty["parent_event_ids"] = _unique(empty["parent_event_ids"])
        return empty

    def _prepare_resident_agency_turn(
        self,
        *,
        actor_id: str,
        tick: int,
        location_id: str,
        observation_event: Mapping[str, Any],
        current_q_event: Mapping[str, Any] | None,
        current_q_trace: Mapping[str, Any] | None,
        world_step_context: WorldStepContext,
    ) -> _PreparedActorTurn:
        assert self.reducer.state is not None
        state = self.reducer.state
        actor = state["actors"][actor_id]
        agency_state = state["resident_agency"]
        agency_actor = agency_state["actors"][actor_id]
        agency_pack = (
            self._resident_parent_effective_agency_pack
            or agency_state["selected_pack"]
        )
        effective_agency_pack_ref = (
            agency_pack_ref(agency_pack)
            if self._resident_parent_enabled
            else agency_state["pack_ref"]
        )
        agency_values = agency_pack["values"]
        body_actor = state["resident_body"]["actors"][actor_id]
        body_source_event_id = (
            body_actor["last_transition_event_id"] or self.root_event_id
        )
        if self._resident_learning_enabled:
            self._ingest_resident_learning(
                actor_id=actor_id,
                tick=tick,
                location_id=location_id,
                observation_event=observation_event,
            )
        knowledge_items = deepcopy(agency_actor["knowledge_items"])
        retained_age_appropriate_knowledge: list[dict[str, Any]] = []
        pre_goal_learning_rules: list[dict[str, Any]] = []
        learning_recall_event_ids: list[str] = []
        adult_actor: Mapping[str, Any] | None = None
        adult_priors: Mapping[str, int] | None = None
        adult_adjustments: dict[str, Any] = {}
        if self._resident_adult_enabled:
            adult_state = state["resident_adult"]
            adult_actor = adult_state["actors"][actor_id]
            if adult_actor["adult_seed_eligible"]:
                if actor["stage"] != "capable":
                    raise ContractViolation(
                        "M4B adult seed eligibility requires a capable actor"
                    )
                adult_priors = adult_actor["personality_priors"]
                if (
                    adult_priors is None
                    or adult_actor["personality_event_id"] is None
                    or adult_actor["rule_event_id"] is None
                ):
                    raise ContractViolation(
                        "M4B capable adult is missing explicit prior or rule seed heads"
                    )
                rule_values = adult_state["selected_packs"][PACK_KIND_RULE_SEEDS][
                    "values"
                ]
                callable_knowledge: list[dict[str, Any]] = []
                callability: list[dict[str, Any]] = []
                adult_rules = adult_actor["rules"]
                if self._resident_learning_enabled:
                    learning_state = state["resident_learning"]
                    learning_memory_pack, _ = (
                        self._effective_learning_memory_pack_and_ref()
                    )
                    pre_goal_learning_rules = recalled_learning_rules(
                        list(
                            learning_state["actors"][actor_id]["rules"].values()
                        ),
                        actor_stage=actor["stage"],
                        location_id=location_id,
                        active_goal_domain=None,
                        lifecycle_pack=learning_memory_pack,
                    )
                    adult_rules = []
                    callability = [
                        {
                            "rule_id": rule["rule_id"],
                            "callable": True,
                            "reason": "m5-active-applicable-retrievable-rule",
                            "confidence_u64": rule["confidence_u64"],
                            "minimum_callable_confidence_u64": learning_memory_pack[
                                "values"
                            ][
                                "minimum_recall_confidence_u64"
                            ],
                        }
                        for rule in pre_goal_learning_rules
                    ]
                    knowledge_items = [
                        {
                            "knowledge_id": rule["rule_id"],
                            "source_event_id": learning_state["actors"][actor_id][
                                "rule_heads"
                            ][rule["rule_id"]],
                            "certainty_u64": rule["confidence_u64"],
                            "supports_domains": deepcopy(
                                rule["goal_contributions"]["domains"]
                            ),
                            "physical_spec": deepcopy(
                                rule["plan_fragment"]["physical_spec"]
                            ),
                        }
                        for rule in pre_goal_learning_rules
                    ]
                for rule in adult_rules:
                    is_callable, reason, threshold = rule_is_callable(
                        rule,
                        actor_stage=actor["stage"],
                        location_id=location_id,
                        exploration_openness_u64=adult_priors[
                            EVIDENCE_REVISION_EXPLORATION_OPENNESS
                        ],
                        minimum_confidence_u64=rule_values[
                            "minimum_callable_confidence_u64"
                        ],
                    )
                    callability.append(
                        {
                            "rule_id": rule["rule_id"],
                            "callable": is_callable,
                            "reason": reason,
                            "confidence_u64": rule["confidence_u64"],
                            "minimum_callable_confidence_u64": threshold,
                        }
                    )
                    if is_callable:
                        callable_knowledge.append(
                            project_rule_to_agency_knowledge(
                                rule,
                                actor_id=actor_id,
                                source_event_id=adult_actor["rule_event_id"],
                            )
                        )
                if not self._resident_learning_enabled:
                    knowledge_items = callable_knowledge
                adult_adjustments["rule_callability"] = callability
            elif (
                adult_actor["personality_priors"] is not None
                or adult_actor["rules"]
                or adult_actor["personality_event_id"] is not None
                or adult_actor["rule_event_id"] is not None
            ):
                raise ContractViolation(
                    "M4B age-ineligible actor cannot carry adult priors or rule seeds"
                )
            else:
                retained_age_appropriate_knowledge = deepcopy(knowledge_items)
        supported_domains = {
            domain
            for item in knowledge_items
            for domain in item["supports_domains"]
        }
        blockers_by_domain = {
            policy["domain"]: (
                []
                if policy["domain"] in supported_domains
                else ["missing_known_affordance"]
            )
            for policy in agency_values["need_policy"]["domains"]
        }
        pending_blocker_event_ids: list[str] = []
        pending_care_requests = (
            self._parent_calibration_pending_care_requests(
                actor_id=actor_id,
                tick=tick,
            )
        )
        if pending_care_requests and body_actor["channels"]["injury_u64"] > 0:
            care_values = state["resident_relation"]["selected_packs"][
                PACK_KIND_RELATION_CARE_ACTION_COST
            ]["values"]
            known_request_targets = [
                target_actor_id
                for target_actor_id, edge in sorted(
                    state["resident_relation"]["actors"][actor_id][
                        "edges"
                    ].items()
                )
                if edge["components"].get(
                    "trust_by_domain:care_willingness", {}
                ).get("estimate_i64", 0)
                > 0
                and target_actor_id in state["actors"]
                and state["actors"][target_actor_id]["alive"]
                and (
                    not care_values["require_same_location"]
                    or _same_physical_context(
                        actor, state["actors"][target_actor_id]
                    )
                )
            ]
            own_basic_care = state["accounts"][actor["account_id"]][
                "balances"
            ].get("basic_care", 0)
            if (
                known_request_targets
                and all(
                    target_actor_id in pending_care_requests
                    for target_actor_id in known_request_targets
                )
                and own_basic_care < care_values["basic_care_supply_u64"]
            ):
                blockers_by_domain["injury"] = _unique(
                    [
                        *blockers_by_domain["injury"],
                        "care_request_pending",
                    ]
                )
                pending_blocker_event_ids = _unique(
                    [
                        pending_care_requests[target_actor_id][
                            "source_event"
                        ]["event_id"]
                        for target_actor_id in known_request_targets
                    ]
                )
        need_signals = derive_need_signals(
            actor_id=actor_id,
            channels=body_actor["channels"],
            previous_channels=agency_actor["previous_body_channels"],
            policy=agency_values["need_policy"],
            source_event_ids=_unique(
                [body_source_event_id, *pending_blocker_event_ids]
            ),
            blockers_by_domain=blockers_by_domain,
        )
        decision_id = f"decision:{actor_id}:{tick}"
        need_event = self._commit(
            tick=tick,
            phase="need",
            kind="need_signals_derived",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=_unique(
                [
                    observation_event["event_id"],
                    body_source_event_id,
                    *pending_blocker_event_ids,
                ]
            ),
            payload={
                "decision_id": decision_id,
                "signals": need_signals,
                "body_channels_sha256": sha256_json(body_actor["channels"]),
                "pack_ref": deepcopy(effective_agency_pack_ref),
            },
            location_id=location_id,
        )

        prior_goals = deepcopy(agency_actor["goals"])
        prior_goal_event_id = agency_actor["last_goal_event_id"]
        effective_goal_policy = deepcopy(agency_values["goal_policy"])
        if adult_priors is not None:
            (
                effective_goal_policy,
                goal_persistence_adjustment,
            ) = modulate_goal_persistence_policy(
                adult_priors[GOAL_PERSISTENCE_SWITCH_COST],
                effective_goal_policy,
            )
            adult_adjustments["goal_persistence"] = goal_persistence_adjustment
        goals = transition_goals(
            actor_id=actor_id,
            need_signals=need_signals,
            prior_goals=prior_goals,
            policy=effective_goal_policy,
            need_event_id=need_event["event_id"],
        )
        if pending_blocker_event_ids:
            injury_need = next(
                (
                    signal
                    for signal in need_signals
                    if signal["domain"] == "injury"
                ),
                None,
            )
            injury_horizon = (
                None
                if injury_need is None
                else injury_need.get("estimated_time_to_harm")
            )
            if (
                injury_need is not None
                and (
                    injury_horizon is None
                    or injury_horizon
                    > effective_goal_policy["emergency_horizon_ticks"]
                )
            ):
                for goal in goals:
                    if goal["domain"] == "injury" and goal["status"] == "active":
                        goal["status"] = "paused"
                        goal[
                            "transition_reason"
                        ] = "care_request_pending_settlement"
        if prior_goal_event_id is not None:
            prior_domains = {goal["domain"] for goal in prior_goals}
            for goal in goals:
                if goal["domain"] in prior_domains:
                    goal["prior_goal_event_id"] = prior_goal_event_id
        goal_event = self._commit(
            tick=tick,
            phase="goal",
            kind="goal_transitioned",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[
                need_event["event_id"],
                *(
                    [prior_goal_event_id]
                    if prior_goal_event_id is not None
                    else []
                ),
            ],
            payload={
                "decision_id": decision_id,
                "goals": goals,
                "pack_ref": deepcopy(effective_agency_pack_ref),
            },
            location_id=location_id,
        )
        active_goal = next(
            (goal for goal in goals if goal["status"] == "active"), None
        )
        if self._resident_learning_enabled:
            learning_state = state["resident_learning"]
            learning_actor = learning_state["actors"][actor_id]
            learning_memory_pack, learning_memory_pack_ref = (
                self._effective_learning_memory_pack_and_ref()
            )
            recalled = recalled_learning_rules(
                list(learning_actor["rules"].values()),
                actor_stage=actor["stage"],
                location_id=location_id,
                active_goal_domain=(
                    None if active_goal is None else active_goal["domain"]
                ),
                lifecycle_pack=learning_memory_pack,
            )
            knowledge_items = []
            projected_specs: set[str] = set()
            for rule in recalled:
                spec_hash = sha256_json(rule["plan_fragment"]["physical_spec"])
                if spec_hash in projected_specs:
                    continue
                projected_specs.add(spec_hash)
                head_id = learning_actor["rule_heads"][rule["rule_id"]]
                recall_event = self._commit(
                    tick=tick,
                    phase="remember",
                    kind="resident_rule_recalled",
                    actor_id=actor_id,
                    scope="private",
                    owner_actor_id=actor_id,
                    parents=[goal_event["event_id"], head_id],
                    payload={
                        "decision_id": decision_id,
                        "rule_id": rule["rule_id"],
                        "rule_head_event_id": head_id,
                        "pack_ref": deepcopy(
                            learning_memory_pack_ref
                        ),
                    },
                    location_id=location_id,
                )
                learning_recall_event_ids.append(recall_event["event_id"])
                knowledge_items.append(
                    project_learning_rule_to_agency_knowledge(
                        learning_actor["rules"][rule["rule_id"]],
                        source_event_id=recall_event["event_id"],
                    )
                )
            for item in retained_age_appropriate_knowledge:
                spec_hash = sha256_json(item["physical_spec"])
                if spec_hash in projected_specs:
                    continue
                projected_specs.add(spec_hash)
                knowledge_items.append(deepcopy(item))
        generated = generate_agency_candidates(
            actor_id=actor_id,
            active_goal=active_goal,
            knowledge_items=knowledge_items,
            observation={
                "own_location_id": location_id,
                "own_account_id": actor["account_id"],
            },
            decision_source_event_id=goal_event["event_id"],
        )
        candidates = generated["candidates"]
        agency_candidate_signatures = [
            candidate["signature"] for candidate in candidates
        ]
        threat_candidates = self._resident_threat_candidates(
            actor_id=actor_id,
            tick=tick,
            observation_event=observation_event,
        )
        body_recovery_candidates = self._parent_body_recovery_candidates(
            actor_id=actor_id,
            tick=tick,
            active_goal=active_goal,
            goal_event_id=goal_event["event_id"],
            existing_signatures=agency_candidate_signatures,
            defer_for_startable_threat=any(
                assessment["status"] == "startable"
                for assessment in threat_candidates["assessments"].values()
            ),
        )
        candidates.extend(deepcopy(body_recovery_candidates["candidates"]))
        generated["specs"].update(deepcopy(body_recovery_candidates["specs"]))
        generated["origins"].update(
            deepcopy(body_recovery_candidates["origins"])
        )
        relation_candidates = self._relation_care_candidates(
            actor_id=actor_id,
            tick=tick,
            current_q_event=current_q_event,
            current_q_trace=current_q_trace,
            pending_care_requests=pending_care_requests,
        )
        candidates.extend(deepcopy(relation_candidates["candidates"]))
        generated["specs"].update(deepcopy(relation_candidates["specs"]))
        generated["origins"].update(deepcopy(relation_candidates["origins"]))
        candidates.extend(deepcopy(threat_candidates["candidates"]))
        generated["specs"].update(deepcopy(threat_candidates["specs"]))
        generated["origins"].update(deepcopy(threat_candidates["origins"]))
        if len(candidates) > agency_values["candidate_limit_u64"]:
            raise ContractViolation("M4A bounded candidate limit exceeded")
        specs = generated["specs"]
        origins = generated["origins"]
        origins["remain:observe-local"]["source_event_id"] = goal_event[
            "event_id"
        ]
        candidate_physical_commitments: dict[str, dict[str, Any]] = {}
        candidate_binding_errors: dict[str, str] = {}
        for candidate in candidates:
            signature = candidate["signature"]
            try:
                candidate_physical_commitments[
                    signature
                ] = self._bind_physical_commitment(
                    actor_id, tick, specs[signature]
                )
            except (ContractViolation, MovementValidationError) as exc:
                candidate_physical_commitments[signature] = deepcopy(
                    specs[signature]
                )
                candidate_binding_errors[signature] = str(exc)
        for signature, assessment in relation_candidates["assessments"].items():
            if signature not in candidate_binding_errors:
                assessment["physical_commitment_sha256"] = sha256_json(
                    candidate_physical_commitments[signature]
                )
        for signature, assessment in body_recovery_candidates[
            "assessments"
        ].items():
            if signature not in candidate_binding_errors:
                assessment["physical_commitment_sha256"] = sha256_json(
                    candidate_physical_commitments[signature]
                )
        for signature, assessment in threat_candidates["assessments"].items():
            if signature not in candidate_binding_errors:
                assessment["physical_commitment_sha256"] = sha256_json(
                    candidate_physical_commitments[signature]
                )
        candidate_body_effect_commitments = {
            candidate["signature"]: [] for candidate in candidates
        }
        candidate_parents = [
            goal_event["event_id"],
            *learning_recall_event_ids,
            *body_recovery_candidates["parent_event_ids"],
            *relation_candidates["parent_event_ids"],
            *threat_candidates["parent_event_ids"],
        ]
        if agency_actor["last_knowledge_event_id"] is not None:
            candidate_parents.append(agency_actor["last_knowledge_event_id"])
        store_hashes = list(self._private_event_hashes.get(actor_id, ()))
        candidate_event = self._commit(
            tick=tick,
            phase="candidate",
            kind="candidates_generated",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=candidate_parents,
            payload={
                "decision_id": decision_id,
                "candidates": candidates,
                "candidate_projection_sha256": sha256_json(candidates),
                "unselected_alternatives_preserved": True,
                "private_store_revision_u64": len(store_hashes),
                "private_store_head_commitment_sha256": sha256_json(
                    store_hashes
                ),
                "decision_context_sha256": sha256_json(
                    {
                        "decision_id": decision_id,
                        "actor_id": actor_id,
                        "tick": tick,
                        "active_goal_id": (
                            None if active_goal is None else active_goal["goal_id"]
                        ),
                        "knowledge_event_id": agency_actor[
                            "last_knowledge_event_id"
                        ],
                    }
                ),
                "m_status": "M4A_SOURCE_BACKED",
                "m_evidence_eligible": False,
                "decision_target": None,
                "activated_memory_event_ids": deepcopy(learning_recall_event_ids),
                "candidate_physical_commitments": candidate_physical_commitments,
                "candidate_body_effect_commitments": candidate_body_effect_commitments,
                "memory_candidate_contributions": {},
                "m_private_sidecar_sha256": sha256_json({}),
                "agency_candidate_origins": deepcopy(origins),
                "active_goal_id": (
                    None if active_goal is None else active_goal["goal_id"]
                ),
                "agency_pack_ref": deepcopy(effective_agency_pack_ref),
            },
            location_id=location_id,
        )

        known_source_locations: dict[str, str] = {}
        for item in knowledge_items:
            spec = item["physical_spec"]
            if spec["operation"] == "gather_resource":
                source = source_by_id(
                    state["resident_ecology"]["selected_pack"], spec["source_id"]
                )
                known_source_locations[spec["source_id"]] = source["location_id"]
        known_recipe_locations: dict[str, str] = {}
        for item in knowledge_items:
            spec = item["physical_spec"]
            if spec["operation"] == "transform_resource":
                recipe = recipe_by_id(
                    state["resident_ecology"]["selected_pack"], spec["recipe_id"]
                )
                known_recipe_locations[spec["recipe_id"]] = recipe["location_id"]
        visible_object_ids = sorted(
            object_id
            for object_id in state.get("objects", {})
            if object_accessible(state, actor_id, object_id)[0]
        )
        current_location = state["resident_ecology"]["selected_pack"]["values"][
            "locations"
        ][location_id]
        agency_candidates = [
            candidate
            for candidate in candidates
            if candidate["signature"] in agency_candidate_signatures
        ]
        assessments = assess_candidate_feasibility(
            actor_id=actor_id,
            candidates=agency_candidates,
            specs={
                signature: candidate_physical_commitments[signature]
                for signature in agency_candidate_signatures
            },
            origins={
                signature: origins[signature]
                for signature in agency_candidate_signatures
            },
            known_context={
                "own_location_id": location_id,
                "known_account_balances": {
                    actor["account_id"]: deepcopy(
                        state["accounts"][actor["account_id"]]["balances"]
                    )
                },
                "known_object_ids": visible_object_ids,
                "known_neighbor_ids": deepcopy(
                    next(
                        location["neighbors"]
                        for location in self.config["locations"]
                        if location["location_id"] == location_id
                    )
                ),
                "known_source_locations": known_source_locations,
                "known_recipe_locations": known_recipe_locations,
                "known_rest_supported": current_location["rest_supported"],
                "known_warming_supported": (
                    self._effective_parent_location_affordance(
                        location_id=location_id,
                        environment=current_location,
                        field="warming_supported",
                    )
                    if self._resident_parent_enabled
                    else True
                ),
                "known_cooling_supported": (
                    self._effective_parent_location_affordance(
                        location_id=location_id,
                        environment=current_location,
                        field="cooling_supported",
                    )
                    if self._resident_parent_enabled
                    else True
                ),
                "known_last_rest_tick": (
                    body_actor["support"]["last_rest_tick"]
                    if self._resident_parent_enabled
                    else tick - 1
                ),
                "current_tick": tick,
                "capabilities": deepcopy(body_actor["capabilities"]["effective"]),
                "pending_move": deepcopy(actor.get("pending_move")),
            },
        )
        assessments.update(deepcopy(relation_candidates["assessments"]))
        assessments.update(deepcopy(body_recovery_candidates["assessments"]))
        assessments.update(deepcopy(threat_candidates["assessments"]))
        for signature, binding_error in candidate_binding_errors.items():
            if assessments[signature]["status"] == "startable":
                raise ContractViolation(
                    "startable M4A candidate could not bind its physical commitment: "
                    f"{signature}: {binding_error}"
                )
        feasibility_event = self._commit(
            tick=tick,
            phase="feasibility",
            kind="candidate_feasibility_assessed",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[candidate_event["event_id"]],
            payload={
                "decision_id": decision_id,
                "candidate_event_id": candidate_event["event_id"],
                "assessments": assessments,
                "pack_ref": deepcopy(effective_agency_pack_ref),
            },
            location_id=location_id,
        )
        if all(
            assessment["status"] == "known_blocked"
            for signature, assessment in assessments.items()
            if signature != "remain:observe-local"
        ) and len(assessments) > 1:
            origins["remain:observe-local"][
                "reason"
            ] = "all-known-options-hard-blocked"

        comparison_evidence: dict[str, dict[str, Any]] = {}
        comparison_adjustments: dict[str, Any] = {}
        templates = agency_values["comparison_evidence_by_operation"]
        for signature, commitment in candidate_physical_commitments.items():
            if signature in body_recovery_candidates["comparison_evidence"]:
                template = deepcopy(
                    body_recovery_candidates["comparison_evidence"][signature]
                )
            elif signature in relation_candidates["comparison_evidence"]:
                template = deepcopy(
                    relation_candidates["comparison_evidence"][signature]
                )
                if self._resident_parent_enabled:
                    template = _contextualize_parent_relation_comparison_evidence(
                        evidence=template,
                        physical_commitment=commitment,
                        active_goal=active_goal,
                        goal_event_id=goal_event["event_id"],
                    )
            elif signature in threat_candidates["comparison_evidence"]:
                template = deepcopy(
                    threat_candidates["comparison_evidence"][signature]
                )
            else:
                template_key = commitment.get(
                    "operation_domain", commitment["operation"]
                )
                if (
                    self._resident_threat_enabled
                    and commitment["operation"] == "rest_body"
                    and template_key not in templates
                ):
                    template = deepcopy(
                        self.reducer.state["resident_threat"]["selected_packs"][
                            PACK_KIND_THREAT_CONTACT
                        ]["values"]["post_contact_repeat_rest_comparison"]
                    )
                else:
                    template = deepcopy(templates[template_key])
                template["uncertainty_u64"] += len(
                    assessments[signature]["uncertainty_codes"]
                )
                template["evidence_event_ids"] = [
                    origins[signature]["source_event_id"]
                ]
            if adult_priors is not None:
                template = modulate_comparison_evidence(adult_priors, template)
                comparison_adjustments[signature] = template.pop(
                    "personality_adjustments"
                )
            comparison_evidence[signature] = template
        assessment_event: Mapping[str, Any] | None = None
        if adult_priors is not None:
            assert adult_actor is not None
            adult_adjustments["comparison_estimates"] = comparison_adjustments
            adult_adjustments["social_evidence_responsibilities"] = {
                "reciprocity_cooperation_sensitivity": (
                    "applied-qualified-private-relation-evidence"
                    if relation_candidates["candidates"]
                    else "not-applied-no-qualified-private-reciprocity-evidence"
                ),
                "named_other_commitment_cost_bearing": (
                    "applied-costed-care-candidate"
                    if relation_candidates["candidates"]
                    else "not-applied-no-qualified-named-commitment-evidence"
                ),
            }
            assessment_event = self._commit(
                tick=tick,
                phase="compare",
                kind="adult_personality_assessed",
                actor_id=actor_id,
                scope="private",
                owner_actor_id=actor_id,
                parents=[
                    feasibility_event["event_id"],
                    adult_actor["personality_event_id"],
                    adult_actor["rule_event_id"],
                ],
                payload={
                    "decision_id": decision_id,
                    "personality_event_id": adult_actor[
                        "personality_event_id"
                    ],
                    "rule_event_id": adult_actor["rule_event_id"],
                    "adjustments": adult_adjustments,
                    "pack_refs": {
                        PACK_KIND_PERSONALITY: deepcopy(
                            adult_actor["personality_pack_ref"]
                        ),
                        PACK_KIND_RULE_SEEDS: deepcopy(
                            adult_actor["rule_pack_ref"]
                        ),
                    },
                },
                location_id=location_id,
            )
        comparison = compare_agency_candidates(
            actor_id=actor_id,
            active_goal=active_goal,
            candidates=candidates,
            assessments=assessments,
            comparison_evidence=comparison_evidence,
            origins=origins,
            policy=agency_values["comparison_policy"],
            seed=self.config["seed"],
            world_step=tick,
        )
        comparison_event = self._commit(
            tick=tick,
            phase="compare",
            kind="candidates_compared",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[
                candidate_event["event_id"],
                feasibility_event["event_id"],
                *(
                    [assessment_event["event_id"]]
                    if assessment_event is not None
                    else []
                ),
            ],
            payload={
                "decision_id": decision_id,
                "candidate_event_id": candidate_event["event_id"],
                "feasibility_event_id": feasibility_event["event_id"],
                "comparison": comparison,
                "pack_ref": deepcopy(effective_agency_pack_ref),
            },
            location_id=location_id,
        )
        selected_signature = comparison["selected_signature"]
        choice_source = "autonomous_comparison"
        selection_reason = (
            origins[selected_signature]["reason"]
            if selected_signature == "remain:observe-local"
            else "contextual-partial-order"
        )
        choice_key_hex: str | None = None
        choice_policy = agency_values["choice_input_policy"]
        if (
            self.candidate_choice_driver is not None
            and actor_id == choice_policy["player_actor_id"]
        ):
            projection = self._public_world_projection()
            if sha256_json(projection) != world_step_context.world_snapshot_hash:
                raise ContractViolation(
                    "M4A player choice observed a changed public prepare snapshot"
                )
            directive = copy_validated_candidate_choice(
                self.candidate_choice_driver.choice_for(
                    actor_id=actor_id,
                    public_world_projection=deepcopy(projection),
                    candidate_options=[
                        {
                            "candidate": deepcopy(candidate),
                            "physical_commitment": deepcopy(
                                candidate_physical_commitments[
                                    candidate["signature"]
                                ]
                            ),
                            "assessment": deepcopy(
                                assessments[candidate["signature"]]
                            ),
                        }
                        for candidate in candidates
                    ],
                )
            )
            if directive is None:
                raise ContractViolation(
                    "M4A player candidate choice driver returned no choice"
                )
            selected_signature = directive.candidate_signature
            if selected_signature not in candidate_physical_commitments:
                raise ContractViolation(
                    "M4A player choice did not reference a generated candidate"
                )
            if assessments[selected_signature]["status"] != "startable":
                raise ContractViolation(
                    "M4A player choice did not reference a startable candidate"
                )
            selected_operation = candidate_physical_commitments[
                selected_signature
            ]["operation"]
            if selected_operation not in {"move", "remain"}:
                raise ContractViolation(
                    "M4A player input may select only registered move or wait candidates"
                )
            if (
                selected_operation == "remain"
                and directive.selection_reason != "player-requested-wait"
            ):
                raise ContractViolation(
                    "M4A player wait requires its registered remain reason"
                )
            choice_source = "player_input"
            selection_reason = directive.selection_reason
            choice_key_hex = (
                f"{keyed_u64(self.config['seed'], 'm4a-player-choice', actor_id, tick, selected_signature):016x}"
            )
        selected = next(
            candidate
            for candidate in candidates
            if candidate["signature"] == selected_signature
        )
        selected_spec = candidate_physical_commitments[selected_signature]
        scheduled_claims = self._conflict_claims_for_operation(
            actor_id, selected_spec
        )
        tie_record = comparison["tie_break_record"]
        selection = self._commit(
            tick=tick,
            phase="select",
            kind="candidate_selected",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[candidate_event["event_id"], comparison_event["event_id"]],
            payload={
                "decision_id": decision_id,
                "candidate": deepcopy(selected),
                "physical_commitment": deepcopy(selected_spec),
                "body_effect_commitments": [],
                "unselected_signatures": [
                    item["signature"]
                    for item in candidates
                    if item["signature"] != selected_signature
                ],
                "choice_key_hex": choice_key_hex or (
                    tie_record["key_input_sha256"][:16]
                    if tie_record["key_input_sha256"] is not None
                    else f"{keyed_u64(self.config['seed'], 'm4a-selection', actor_id, tick, selected_signature):016x}"
                ),
                "choice_source": choice_source,
                "selection_reason": selection_reason,
                "source_world_step": world_step_context.world_step,
                "source_snapshot_hash": world_step_context.world_snapshot_hash,
                "world_step_context_commitment_sha256": (
                    world_step_context.commitment_sha256
                ),
                "conflict_claims": _claim_payloads(scheduled_claims),
            },
            location_id=location_id,
        )
        scheduled_action = PreparedAction.from_context(
            world_step_context,
            actor_id=actor_id,
            decision_id=decision_id,
            candidate_signature=selected_signature,
            physical_commitment=selected_spec,
            conflict_claims=scheduled_claims,
        )
        return _PreparedActorTurn(
            actor_id=actor_id,
            tick=tick,
            decision_id=decision_id,
            candidate_signature=selected_signature,
            selection_event_id=selection["event_id"],
            location_id=location_id,
            physical_commitment=deepcopy(selected_spec),
            body_effect_commitments=(),
            scheduled_action=scheduled_action,
        )

    def _commit_prepared_attempt(
        self,
        prepared: _PreparedActorTurn,
        *,
        world_step_context: WorldStepContext | None = None,
        physically_feasible: bool | None = None,
        physical_reason: str | None = None,
        conflict_admitted: bool = True,
    ) -> _AttemptedActorTurn:
        if physically_feasible is None or physical_reason is None:
            physically_feasible, physical_reason = self._operation_is_feasible(
                prepared.actor_id,
                prepared.physical_commitment,
            )
        feasible = physically_feasible and conflict_admitted
        reason = (
            physical_reason
            if not physically_feasible
            else (
                "world-step-conflict-not-admitted"
                if not conflict_admitted
                else physical_reason
            )
        )
        payload: dict[str, Any] = {
            "decision_id": prepared.decision_id,
            "candidate_signature": prepared.candidate_signature,
            "operation": prepared.physical_commitment["operation"],
            "target_actor_id": prepared.physical_commitment.get(
                "target_actor_id",
                prepared.actor_id,
            ),
            "affordance_snapshot_sha256": sha256_json(
                prepared.physical_commitment
            ),
            "feasible_at_attempt": feasible,
            "physical_commitment": deepcopy(prepared.physical_commitment),
            "body_effect_commitments": [
                deepcopy(item) for item in prepared.body_effect_commitments
            ],
        }
        if world_step_context is not None:
            if prepared.scheduled_action is None:
                raise ContractViolation(
                    "World Step attempt requires a scheduled PreparedAction"
                )
            payload.update(
                {
                    "source_world_step": world_step_context.world_step,
                    "source_snapshot_hash": world_step_context.world_snapshot_hash,
                    "world_step_context_commitment_sha256": (
                        world_step_context.commitment_sha256
                    ),
                    "physically_feasible_at_attempt": physically_feasible,
                    "physical_feasibility_reason": physical_reason,
                    "conflict_admitted": conflict_admitted,
                    "conflict_claims": _claim_payloads(
                        prepared.scheduled_action.conflict_claims
                    ),
                }
            )
        attempt = self._commit(
            tick=prepared.tick,
            phase="attempt",
            kind="action_attempted",
            actor_id=prepared.actor_id,
            scope="world",
            parents=[prepared.selection_event_id],
            payload=payload,
            location_id=prepared.location_id,
        )
        return _AttemptedActorTurn(
            prepared=prepared,
            attempt_event_id=attempt["event_id"],
            feasible=feasible,
            reason=reason,
            physically_feasible=physically_feasible,
            conflict_admitted=conflict_admitted,
        )

    def _commit_attempt_settlement(
        self,
        attempted: _AttemptedActorTurn,
        *,
        world_step_context: WorldStepContext | None = None,
        resolver_event_id: str | None = None,
    ) -> _SettledActorTurn:
        prepared = attempted.prepared
        payload: dict[str, Any] = {
            "decision_id": prepared.decision_id,
            "candidate_signature": prepared.candidate_signature,
            "operation": prepared.physical_commitment["operation"],
            "status": "COMPLETED" if attempted.feasible else "REJECTED",
            "reason": attempted.reason,
            "physical_commitment": deepcopy(prepared.physical_commitment),
            "body_effect_commitments": [
                deepcopy(item) for item in prepared.body_effect_commitments
            ],
        }
        parents = [attempted.attempt_event_id]
        if world_step_context is not None:
            if not resolver_event_id:
                raise ContractViolation(
                    "World Step settlement requires its resolver event"
                )
            payload.update(
                {
                    "resolver_event_id": resolver_event_id,
                    "world_step_context_commitment_sha256": (
                        world_step_context.commitment_sha256
                    ),
                    "physically_feasible_at_attempt": (
                        attempted.physically_feasible
                    ),
                    "conflict_admitted": attempted.conflict_admitted,
                }
            )
            parents.append(resolver_event_id)
        settlement = self._commit(
            tick=prepared.tick,
            phase="settle",
            kind="action_settled",
            actor_id=prepared.actor_id,
            scope="world",
            parents=parents,
            payload=payload,
            location_id=prepared.location_id,
        )
        return _SettledActorTurn(
            attempted=attempted,
            settlement_event_id=settlement["event_id"],
        )

    def _publish_settled_action(
        self,
        settled: _SettledActorTurn,
        tick: int,
    ) -> bool:
        attempted = settled.attempted
        actor_id = attempted.prepared.actor_id
        pending_before = None
        if self._world_step_enabled:
            assert self.reducer.state is not None
            pending_before = deepcopy(
                self.reducer.state["actors"][actor_id].get("pending_move")
            )
        if not attempted.feasible:
            if (
                self._resident_threat_enabled
                and attempted.prepared.physical_commitment["operation"]
                == "attack_actor"
            ):
                self._publish_resident_attack_contact(
                    actor_id=actor_id,
                    tick=tick,
                    settlement_event_id=settled.settlement_event_id,
                    spec=attempted.prepared.physical_commitment,
                    forced_outcome=CONTACT_EVADED,
                )
            if pending_before is not None:
                self._publish_move_paused(
                    actor_id=actor_id,
                    tick=tick,
                    settlement_event_id=settled.settlement_event_id,
                    pending_move=pending_before,
                    reason=attempted.reason,
                    occupied_by_operation=(
                        attempted.prepared.physical_commitment["operation"]
                    ),
                    occupied_action_status="REJECTED",
                )
            return False
        consumed = self._apply_operation(
            actor_id,
            tick,
            settled.settlement_event_id,
            attempted.prepared.physical_commitment,
        )
        operation = attempted.prepared.physical_commitment["operation"]
        if pending_before is not None and operation not in {
            "move",
            "cancel_move",
        }:
            self._publish_move_paused(
                actor_id=actor_id,
                tick=tick,
                settlement_event_id=settled.settlement_event_id,
                pending_move=pending_before,
                reason="major-action-occupied-world-step",
                occupied_by_operation=operation,
                occupied_action_status="COMPLETED",
            )
        return consumed

    def _publish_resident_attack_contact(
        self,
        *,
        actor_id: str,
        tick: int,
        settlement_event_id: str,
        spec: Mapping[str, Any],
        forced_outcome: str | None = None,
    ) -> dict[str, Any]:
        assert self.reducer.state is not None
        state = self.reducer.state
        actor = state["actors"][actor_id]
        target_actor_id = spec["target_actor_id"]
        target = state["actors"][target_actor_id]
        contact_pack = state["resident_threat"]["selected_packs"][
            PACK_KIND_THREAT_CONTACT
        ]
        contact = resolve_contact(
            seed=state["resident_threat"]["execution"]["seed"],
            tick=tick,
            attacker_actor_id=actor_id,
            target_actor_id=target_actor_id,
            action_event_id=settlement_event_id,
            intent_id=spec["intent_id"],
            contact_pack=contact_pack,
            forced_outcome=forced_outcome,
        )
        observers = sorted(
            other_id
            for other_id, other in state["actors"].items()
            if other["alive"]
            and _same_physical_context(actor, other)
        )
        contact_event = self._commit(
            tick=tick,
            phase="fact",
            kind=THREAT_CONTACT_RESOLVED,
            actor_id=actor_id,
            scope="world",
            parents=[settlement_event_id],
            payload={
                "contact": contact,
                "pack_ref": deepcopy(
                    state["resident_threat"]["pack_refs"][
                        PACK_KIND_THREAT_CONTACT
                    ]
                ),
                "observer_actor_ids": observers,
            },
            location_id=actor["location_id"],
        )
        if contact["outcome"] == CONTACT_HIT:
            self.record_resident_body_injury(
                actor_id=target_actor_id,
                magnitude_u64=contact["injury_magnitude_u64"],
                direct_cause="m7a-settled-attack-contact",
                cause_event_id=contact_event["event_id"],
            )
        return contact_event

    def _publish_resident_threat_response(
        self,
        *,
        actor_id: str,
        issuer_actor_id: str,
        intent_id: str,
        response_kind: str,
        source_fact_event_ids: Iterable[str],
        resource: str | None = None,
        amount_u64: int = 0,
    ) -> dict[str, Any]:
        assert self.reducer.state is not None
        state = self.reducer.state
        fact_ids = _unique(source_fact_event_ids)
        return self._commit(
            tick=self.current_tick,
            phase="fact",
            kind=THREAT_RESPONSE_SETTLED,
            actor_id=actor_id,
            scope="world",
            parents=fact_ids,
            payload={
                "response_kind": response_kind,
                "issuer_actor_id": issuer_actor_id,
                "target_actor_id": actor_id,
                "intent_id": intent_id,
                "source_fact_event_ids": fact_ids,
                "resource": resource,
                "amount_u64": amount_u64,
                "recognition_claimed": False,
                "pack_ref": deepcopy(
                    state["resident_threat"]["pack_refs"][
                        PACK_KIND_THREAT_RESPONSE_OPTIONS
                    ]
                ),
            },
            location_id=state["actors"][actor_id]["location_id"],
        )

    def _record_resident_threat_attribution_chain(
        self,
        *,
        owner_actor_id: str,
        target_actor_id: str,
        source_event_id: str,
        observed_outcome: str,
        dimension: str,
        outcome_key: str,
    ) -> None:
        assert self.reducer.state is not None
        state = self.reducer.state
        if owner_actor_id == target_actor_id:
            return
        identity = sha256_json(
            {
                "owner": owner_actor_id,
                "target": target_actor_id,
                "source": source_event_id,
                "dimension": dimension,
                "outcome": outcome_key,
            }
        )[:20]
        pack = state["resident_threat"]["selected_packs"][
            PACK_KIND_THREAT_ATTRIBUTION
        ]
        observation = build_threat_observation(
            observation_id=f"threat-observation:{identity}",
            owner_actor_id=owner_actor_id,
            subject_actor_id=target_actor_id,
            source_event_id=source_event_id,
            root_source_id=f"threat-root:{source_event_id}",
            observed_outcome=observed_outcome,
        )
        observation_event = self._commit(
            tick=self.current_tick,
            phase="observe",
            kind=THREAT_OBSERVATION_RECORDED,
            actor_id=owner_actor_id,
            scope="private",
            owner_actor_id=owner_actor_id,
            parents=[source_event_id],
            payload={
                "observation": observation,
                "pack_ref": deepcopy(
                    state["resident_threat"]["pack_refs"][
                        PACK_KIND_THREAT_ATTRIBUTION
                    ]
                ),
            },
            location_id=state["actors"][owner_actor_id]["location_id"],
        )
        attribution = build_threat_attribution(
            attribution_id=f"threat-attribution:{identity}",
            owner_actor_id=owner_actor_id,
            target_actor_id=target_actor_id,
            source_event_id=source_event_id,
            root_source_id=f"threat-root:{source_event_id}",
            dimension=dimension,
            outcome_key=outcome_key,
            attribution_pack=pack,
        )
        attribution_event = self._commit(
            tick=self.current_tick,
            phase="believe",
            kind=THREAT_ATTRIBUTION_RECORDED,
            actor_id=owner_actor_id,
            scope="private",
            owner_actor_id=owner_actor_id,
            parents=[observation_event["event_id"]],
            payload={
                "attribution": attribution,
                "observation_event_id": observation_event["event_id"],
                "pack_ref": deepcopy(
                    state["resident_threat"]["pack_refs"][
                        PACK_KIND_THREAT_ATTRIBUTION
                    ]
                ),
            },
            location_id=state["actors"][owner_actor_id]["location_id"],
        )
        edge_key = f"{target_actor_id}|{dimension}"
        edge = state["resident_threat"]["actors"][owner_actor_id]["edges"].get(
            edge_key
        )
        before = 0 if edge is None else edge["estimate_i64"]
        previous_head = None if edge is None else edge["last_event_id"]
        delta = apply_threat_delta(
            before_estimate_i64=before,
            attribution=attribution,
            attribution_pack=pack,
        )
        self._commit(
            tick=self.current_tick,
            phase="remember",
            kind=THREAT_EDGE_UPDATED,
            actor_id=owner_actor_id,
            scope="private",
            owner_actor_id=owner_actor_id,
            parents=[
                attribution_event["event_id"],
                *([previous_head] if previous_head is not None else []),
            ],
            payload={
                "owner_actor_id": owner_actor_id,
                "target_actor_id": target_actor_id,
                "edge_key": edge_key,
                "dimension": dimension,
                **delta,
                "source_event_id": source_event_id,
                "attribution_event_id": attribution_event["event_id"],
                "previous_head_event_id": previous_head,
                "pack_ref": deepcopy(
                    state["resident_threat"]["pack_refs"][
                        PACK_KIND_THREAT_ATTRIBUTION
                    ]
                ),
            },
            location_id=state["actors"][owner_actor_id]["location_id"],
        )

    def _observe_resident_threat_consequences(self, tick: int) -> None:
        if not self._resident_threat_enabled:
            return
        assert self.reducer.state is not None
        current = self.journal.export_tick(
            tick,
            kinds={THREAT_CONTACT_RESOLVED, THREAT_RESPONSE_SETTLED},
        )
        for event in current:
            if event["kind"] == THREAT_CONTACT_RESOLVED:
                contact = event["payload"]["contact"]
                outcome_key = (
                    "hit_observed"
                    if contact["outcome"] == CONTACT_HIT
                    else "failed_attack_observed"
                )
                for owner_actor_id in event["payload"]["observer_actor_ids"]:
                    if owner_actor_id == contact["attacker_actor_id"]:
                        continue
                    self._record_resident_threat_attribution_chain(
                        owner_actor_id=owner_actor_id,
                        target_actor_id=contact["attacker_actor_id"],
                        source_event_id=event["event_id"],
                        observed_outcome=contact["outcome"],
                        dimension=DIMENSION_FEAR,
                        outcome_key=outcome_key,
                    )
                    # One world consequence may support multiple scoped
                    # dimensions, but each needs its own explicit observation.
                    self._record_resident_threat_attribution_chain(
                        owner_actor_id=owner_actor_id,
                        target_actor_id=contact["attacker_actor_id"],
                        source_event_id=event["event_id"],
                        observed_outcome=contact["outcome"],
                        dimension=DIMENSION_GRIEVANCE,
                        outcome_key=outcome_key,
                    )
            else:
                payload = event["payload"]
                if payload["response_kind"] != "comply":
                    continue
                for owner_actor_id, target_actor_id in (
                    (payload["target_actor_id"], payload["issuer_actor_id"]),
                    (payload["issuer_actor_id"], payload["target_actor_id"]),
                ):
                    self._record_resident_threat_attribution_chain(
                        owner_actor_id=owner_actor_id,
                        target_actor_id=target_actor_id,
                        source_event_id=event["event_id"],
                        observed_outcome="coerced-compliance",
                        dimension=DIMENSION_OBEDIENCE,
                        outcome_key="coerced_compliance",
                    )

    def _publish_move_paused(
        self,
        *,
        actor_id: str,
        tick: int,
        settlement_event_id: str,
        pending_move: Mapping[str, Any],
        reason: str,
        occupied_by_operation: str,
        occupied_action_status: str,
    ) -> None:
        assert self.reducer.state is not None
        actor = self.reducer.state["actors"][actor_id]
        self._commit(
            tick=tick,
            phase="fact",
            kind="move_paused",
            actor_id=actor_id,
            scope="world",
            parents=[settlement_event_id],
            payload={
                "movement_schema_version": (
                    WORLD_STEP_MOVEMENT_SCHEMA_VERSION
                ),
                "actor_id": actor_id,
                "pending_move": deepcopy(dict(pending_move)),
                "reason": reason,
                "occupied_by_operation": occupied_by_operation,
                "occupied_action_status": occupied_action_status,
            },
            location_id=actor["location_id"],
        )

    def _planned_body_effects(
        self, actor_id: str, tick: int, *, consumed: bool
    ) -> list[dict[str, Any]]:
        if self._resident_body_enabled:
            return []
        assert self.reducer.state is not None
        actor = self.reducer.state["actors"][actor_id]
        if not actor["alive"]:
            return []
        due = tick - actor["last_consumed_tick"] >= self.config["rules"]["consume_interval_ticks"]
        effects: list[dict[str, Any]] = []
        if consumed:
            effects.append(
                {
                    "actor_id": actor_id,
                    "field": "last_consumed_tick",
                    "before": actor["last_consumed_tick"],
                    "after": tick,
                    "reason": "food-consumption-settled",
                }
            )
            if actor["stress"] > 0:
                effects.append(
                    {
                        "actor_id": actor_id,
                        "field": "stress",
                        "before": actor["stress"],
                        "after": max(0, actor["stress"] - 2),
                        "reason": "food-consumption-settled",
                    }
                )
        elif due:
            effects.append(
                {
                    "actor_id": actor_id,
                    "field": "stress",
                    "before": actor["stress"],
                    "after": actor["stress"] + 1,
                    "reason": "consumption-window-unmet",
                }
            )
        return effects

    def _conflict_claims_for_operation(
        self,
        actor_id: str,
        spec: Mapping[str, Any],
    ) -> tuple[ConflictClaim, ...]:
        """Describe every mutable precondition shared with another actor."""

        assert self.reducer.state is not None
        claims: dict[str, ConflictClaim] = {}

        def add(claim: ConflictClaim) -> None:
            prior = claims.get(claim.conflict_key)
            if prior is not None and prior != claim:
                raise ContractViolation(
                    f"inconsistent duplicate conflict claim: {claim.conflict_key}"
                )
            claims[claim.conflict_key] = claim

        operation = spec["operation"]
        if operation in {
            "consume_resource",
            "take_resource",
            "transfer_resource",
            "gather_resource",
            "deposit_resource",
            "seize_resource",
            "m7a_coerced_compliance",
        }:
            amount = spec["amount"]
            source_account_id = spec["source_account_id"]
            resource = spec["resource"]
            add(
                ConflictClaim(
                    conflict_key=(
                        f"resource-capacity:{source_account_id}:{resource}"
                    ),
                    mode="capacity",
                    amount_u64=amount,
                )
            )
            source = self.reducer.state["accounts"].get(source_account_id)
            if (
                source is not None
                and source["account_kind"] == "actor"
                and source["owner_id"] != actor_id
            ):
                add(
                    ConflictClaim(
                        conflict_key=f"actor-context:{source['owner_id']}",
                        mode="exclusive",
                        amount_u64=1,
                    )
                )
            destination = self.reducer.state["accounts"].get(
                spec["destination_account_id"]
            )
            if (
                self._has_civilization_layer
                and destination is not None
                and destination["account_kind"] == "actor"
                and destination["account_id"] != source_account_id
            ):
                add(
                    ConflictClaim(
                        conflict_key=(
                            f"actor-carry-capacity:{destination['owner_id']}"
                        ),
                        mode="capacity",
                        amount_u64=amount,
                    )
                )
            if operation in {"transfer_resource", "seize_resource", "m7a_coerced_compliance"}:
                add(
                    ConflictClaim(
                        conflict_key=f"actor-context:{spec['target_actor_id']}",
                        mode="exclusive",
                        amount_u64=1,
                    )
                )
        elif self._resident_threat_enabled and operation == "attack_actor":
            for subject_actor_id in (actor_id, spec["target_actor_id"]):
                add(
                    ConflictClaim(
                        conflict_key=f"actor-context:{subject_actor_id}",
                        mode="exclusive",
                        amount_u64=1,
                    )
                )
        elif self._resident_relation_enabled and operation == "provide_basic_care":
            add(
                ConflictClaim(
                    conflict_key=(
                        f"resource-capacity:{spec['source_account_id']}:basic_care"
                    ),
                    mode="capacity",
                    amount_u64=spec["amount"],
                )
            )
            for subject_actor_id in (actor_id, spec["target_actor_id"]):
                add(
                    ConflictClaim(
                        conflict_key=f"actor-context:{subject_actor_id}",
                        mode="exclusive",
                        amount_u64=1,
                    )
                )
        elif self._resident_ecology_enabled and operation == "transform_resource":
            add(
                ConflictClaim(
                    conflict_key=(
                        f"resource-capacity:{spec['input_account_id']}:"
                        f"{spec['input_resource']}"
                    ),
                    mode="capacity",
                    amount_u64=spec["input_amount_u64"],
                )
            )
            add(
                ConflictClaim(
                    conflict_key=f"actor-context:{actor_id}",
                    mode="exclusive",
                    amount_u64=1,
                )
            )
            net_additional = max(
                0,
                spec["output_amount_u64"] - spec["input_amount_u64"],
            )
            if net_additional:
                add(
                    ConflictClaim(
                        conflict_key=f"actor-carry-capacity:{actor_id}",
                        mode="capacity",
                        amount_u64=net_additional,
                    )
                )
        elif operation in {"move", "cancel_move"}:
            add(
                ConflictClaim(
                    conflict_key=f"actor-context:{actor_id}",
                    mode="exclusive",
                    amount_u64=1,
                )
            )
            if self._resident_ecology_enabled and operation == "move":
                add(
                    ConflictClaim(
                        conflict_key=(
                            f"location-occupancy:{spec['to_location_id']}"
                        ),
                        mode="capacity",
                        amount_u64=1,
                    )
                )
        elif self._world_step_enabled and operation == "pick_up_object":
            object_id = spec["object_id"]
            add(
                ConflictClaim(
                    conflict_key=f"object-context:{object_id}",
                    mode="exclusive",
                    amount_u64=1,
                )
            )
            add(
                ConflictClaim(
                    conflict_key=f"actor-context:{actor_id}",
                    mode="exclusive",
                    amount_u64=1,
                )
            )
            add(
                ConflictClaim(
                    conflict_key=f"actor-carry-capacity:{actor_id}",
                    mode="capacity",
                    amount_u64=max(1, spec["object_total_mass_u64"]),
                )
            )
            source_holder_actor_id = spec.get("before_holder_actor_id")
            if (
                isinstance(source_holder_actor_id, str)
                and source_holder_actor_id != actor_id
            ):
                add(
                    ConflictClaim(
                        conflict_key=(
                            f"actor-context:{source_holder_actor_id}"
                        ),
                        mode="exclusive",
                        amount_u64=1,
                    )
                )
        return tuple(
            sorted(
                claims.values(),
                key=lambda claim: (
                    claim.conflict_key,
                    claim.mode,
                    claim.amount_u64,
                ),
            )
        )

    def _world_step_claim_capacities(
        self,
        prepared_turns: Iterable[_PreparedActorTurn],
    ) -> dict[str, int]:
        assert self.reducer.state is not None
        capacities: dict[str, int] = {}

        def set_capacity(key: str, value: int) -> None:
            prior = capacities.get(key)
            if prior is not None and prior != value:
                raise ContractViolation(
                    f"conflict capacity changed inside frozen snapshot: {key}"
                )
            capacities[key] = value

        for prepared in prepared_turns:
            spec = prepared.physical_commitment
            operation = spec["operation"]
            if self._resident_ecology_enabled and operation == "move":
                target = spec["to_location_id"]
                location_contract = self.reducer.state["resident_ecology"][
                    "selected_pack"
                ]["values"]["locations"][target]
                occupied = sum(
                    1
                    for actor in self.reducer.state["actors"].values()
                    if actor["alive"] and actor["location_id"] == target
                )
                set_capacity(
                    f"location-occupancy:{target}",
                    max(
                        0,
                        location_contract["shelter_capacity_u64"] - occupied,
                    ),
                )
            if self._world_step_enabled and operation == "pick_up_object":
                destination_actor_id = prepared.actor_id
                destination_actor = self.reducer.state["actors"][
                    destination_actor_id
                ]
                set_capacity(
                    f"actor-carry-capacity:{destination_actor_id}",
                    max(
                        0,
                        self._effective_carry_capacity(destination_actor_id)
                        - carried_mass(
                            self.reducer.state,
                            destination_actor_id,
                        ),
                    ),
                )
                continue
            if self._resident_relation_enabled and operation == "provide_basic_care":
                source_account_id = spec["source_account_id"]
                source = self.reducer.state["accounts"].get(source_account_id)
                set_capacity(
                    f"resource-capacity:{source_account_id}:basic_care",
                    0 if source is None else source["balances"].get("basic_care", 0),
                )
                continue
            if operation not in {
                "consume_resource",
                "take_resource",
                "transfer_resource",
                "gather_resource",
                "deposit_resource",
                "seize_resource",
                "m7a_coerced_compliance",
            }:
                if self._resident_ecology_enabled and operation == "transform_resource":
                    source = self.reducer.state["accounts"].get(
                        spec["input_account_id"]
                    )
                    set_capacity(
                        f"resource-capacity:{spec['input_account_id']}:"
                        f"{spec['input_resource']}",
                        0
                        if source is None
                        else source["balances"].get(spec["input_resource"], 0),
                    )
                    net_additional = max(
                        0,
                        spec["output_amount_u64"] - spec["input_amount_u64"],
                    )
                    if net_additional:
                        set_capacity(
                            f"actor-carry-capacity:{prepared.actor_id}",
                            max(
                                0,
                                self._effective_carry_capacity(prepared.actor_id)
                                - carried_mass(
                                    self.reducer.state, prepared.actor_id
                                ),
                            ),
                        )
                continue
            source_account_id = spec["source_account_id"]
            resource = spec["resource"]
            source = self.reducer.state["accounts"].get(source_account_id)
            set_capacity(
                f"resource-capacity:{source_account_id}:{resource}",
                0 if source is None else source["balances"].get(resource, 0),
            )
            destination = self.reducer.state["accounts"].get(
                spec["destination_account_id"]
            )
            if (
                self._has_civilization_layer
                and destination is not None
                and destination["account_kind"] == "actor"
                and destination["account_id"] != source_account_id
            ):
                destination_actor_id = destination["owner_id"]
                destination_actor = self.reducer.state["actors"][
                    destination_actor_id
                ]
                set_capacity(
                    f"actor-carry-capacity:{destination_actor_id}",
                    max(
                        0,
                        self._effective_carry_capacity(destination_actor_id)
                        - carried_mass(
                            self.reducer.state,
                            destination_actor_id,
                        ),
                    ),
                )
        return dict(sorted(capacities.items()))

    def _effective_body_capability(self, actor_id: str, field: str) -> int:
        assert self.reducer.state is not None
        if not self._resident_body_enabled:
            actor = self.reducer.state["actors"][actor_id]
            if field == "carry_capacity_u64":
                return actor["carry_capacity_u64"]
            if field == "movement_work_u64":
                return min(
                    MAX_U64,
                    actor["mobility_u64"]
                    * self.config["rules"]["mobility_work_unit_u64"],
                )
            return MAX_U64
        return self.reducer.state["resident_body"]["actors"][actor_id][
            "capabilities"
        ]["effective"][field]

    def _effective_carry_capacity(self, actor_id: str) -> int:
        return self._effective_body_capability(
            actor_id, "carry_capacity_u64"
        )

    def _bind_physical_commitment(
        self, actor_id: str, tick: int, supplied: Mapping[str, Any]
    ) -> dict[str, Any]:
        """Freeze volatile physical facts before a candidate can be selected."""

        assert self.reducer.state is not None
        commitment = deepcopy(dict(supplied))
        operation = commitment.get("operation")
        if self._world_step_enabled and operation == "move":
            actor = self.reducer.state["actors"][actor_id]
            pending_move = actor.get("pending_move")
            target = commitment["to_location_id"]
            edge_id = (
                pending_move["edge_id"]
                if pending_move is not None
                else directed_edge_id(actor["location_id"], target)
            )
            required_work = (
                pending_move["required_work_u64"]
                if pending_move is not None
                else self.config["rules"]["default_edge_work_u64"]
            )
            requested_work = self._effective_body_capability(
                actor_id, "movement_work_u64"
            )
            if requested_work <= 0:
                raise ContractViolation(
                    "resident body movement work is zero before commitment"
                )
            try:
                movement_result = compute_move_progress(
                    current_scene_id=actor["location_id"],
                    to_scene_id=target,
                    edge_id=edge_id,
                    required_work=required_work,
                    effective_mobility=requested_work,
                    adjacent_scene_ids=self.reducer.state["locations"][
                        actor["location_id"]
                    ]["neighbors"],
                    world_step=tick,
                    pending_move=pending_move,
                )
            except MovementValidationError as exc:
                raise ContractViolation(
                    f"invalid World Step movement commitment: {exc}"
                ) from exc
            commitment.update(
                {
                    "movement_schema_version": (
                        WORLD_STEP_MOVEMENT_SCHEMA_VERSION
                    ),
                    "movement_result": movement_result.to_dict(),
                }
            )
            return commitment
        if self._world_step_enabled and operation == "pick_up_object":
            object_id = commitment.get("object_id")
            if not isinstance(object_id, str) or not object_id:
                raise ContractViolation(
                    "World Step object pickup requires an object_id"
                )
            item = self.reducer.state["objects"].get(object_id)
            if item is None:
                raise ContractViolation(
                    f"World Step object pickup names an unknown object: {object_id}"
                )
            context = resolve_object_context(self.reducer.state, object_id)
            commitment.update(
                {
                    "before_location": deepcopy(item["location"]),
                    "before_holder_actor_id": context["carrier_actor_id"],
                    "before_custodian_actor_id": item[
                        "custodian_actor_id"
                    ],
                    "object_total_mass_u64": object_total_mass(
                        self.reducer.state,
                        object_id,
                    ),
                    "operation_domain": "physical_object_relocation",
                }
            )
            return commitment
        if operation != "emit_signal":
            return commitment
        if self._world_step_enabled:
            presentation_forms = {
                presentation["physical_form"]
                for presentation in self.config["game_read"][
                    "expression_presentations"
                ]
            }
            if commitment.get("physical_form") not in presentation_forms:
                raise ContractViolation(
                    "World Step signal physical_form lacks game_read presentation metadata"
                )
        actor = self.reducer.state["actors"][actor_id]
        trace_tokens = list(commitment.get("trace_tokens", []))
        semantic = {
            "operation_domain": commitment["operation_domain"],
            "physical_form": commitment["physical_form"],
            "trace_tokens": trace_tokens,
        }
        if self._world_step_enabled:
            signal_identity_material = {
                "identity_version": "sender-bound-v2",
                "tick": tick,
                "sender_actor_id": actor_id,
                "operation_domain": commitment["operation_domain"],
                "physical_form": commitment["physical_form"],
                "trace_tokens": trace_tokens,
                "target_actor_id": commitment.get("target_actor_id"),
                "location_id": actor["location_id"],
                "space_id": actor.get("space_id"),
            }
            signal_id = (
                f"signal-v2:{tick}:"
                f"{sha256_json(signal_identity_material)[:16]}"
            )
        else:
            signal_identity_material = {
                "tick": tick,
                "operation_domain": commitment["operation_domain"],
                "physical_form": commitment["physical_form"],
                "trace_tokens": trace_tokens,
                "target_actor_id": commitment.get("target_actor_id"),
                "location_id": actor["location_id"],
                "space_id": actor.get("space_id"),
            }
            signal_id = (
                f"signal:{tick}:"
                f"{sha256_json(signal_identity_material)[:16]}"
            )
        commitment.update(
            {
                "signal_id": signal_id,
                "trace_tokens": trace_tokens,
                "semantic_payload_sha256": sha256_json(semantic),
                "source_identity_visible": self.config["source_identity_visible"],
                "emitted_tick": tick,
                "expires_tick": tick + self.config["rules"]["signal_ttl_ticks"],
                "origin_location_id": actor["location_id"],
                "origin_space_id": actor.get("space_id"),
            }
        )
        return commitment

    # @section:perception_memory_and_candidates - 信号到达、观察、记忆与候选行动生成
    def _arrive_signal(self, actor_id: str, tick: int) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        assert self.reducer.state is not None
        actor = self.reducer.state["actors"][actor_id]
        consumed = set(self.reducer.state["private"][actor_id]["consumed_signal_ids"])
        eligible = [
            signal
            for signal in self.reducer.state["signals"].values()
            if signal["sender_actor_id"] != actor_id
            and signal["location_id"] == actor["location_id"]
            and signal.get("space_id") == actor.get("space_id")
            and signal["emitted_tick"] < tick <= signal["expires_tick"]
            and signal["signal_id"] not in consumed
            and (signal["recipient_actor_id"] is None or signal["recipient_actor_id"] == actor_id)
        ]
        if not eligible:
            return None, None
        eligible.sort(key=lambda item: (item["emitted_tick"], item["signal_id"]))
        signal = eligible[0]
        identity_visible = signal["source_identity_visible"]
        arrival = self._commit(
            tick=tick,
            phase="observe",
            kind="signal_arrived",
            actor_id="system:channel",
            scope="world",
            parents=[signal["source_event_id"]],
            payload={
                "signal_id": signal["signal_id"],
                "recipient_actor_id": actor_id,
                "operation_domain": signal["operation_domain"],
                "physical_form": signal["physical_form"],
                "semantic_payload_sha256": signal["semantic_payload_sha256"],
                "trace_tokens": list(signal["trace_tokens"]),
                "source_identity_visible": identity_visible,
                "perceived_source_actor_id": signal["sender_actor_id"] if identity_visible else None,
                "emitted_tick": signal["emitted_tick"],
                "expires_tick": signal["expires_tick"],
                "location_id": signal["location_id"],
                "space_id": signal.get("space_id"),
            },
            location_id=actor["location_id"],
        )
        return deepcopy(signal), arrival

    def _build_observation(
        self,
        actor_id: str,
        signal: Mapping[str, Any] | None,
        arrival_event: Mapping[str, Any] | None,
    ) -> tuple[list[str], dict[str, Any], dict[str, Any] | None]:
        assert self.reducer.state is not None
        actor = self.reducer.state["actors"][actor_id]
        account = self.reducer.state["accounts"][actor["account_id"]]
        location_id = actor["location_id"]
        observed = [self.root_event_id, self._last_actor_fact(actor_id), self._last_account_fact(actor["account_id"])]
        local_accessible_food = 0
        local_accessible_ore = 0
        for local_account in self.reducer.state["accounts"].values():
            if (
                actor.get("space_id") is None
                and local_account["location_id"] == location_id
                and local_account["account_kind"] in {"location", "environment"}
            ):
                local_accessible_food += local_account["balances"].get("food", 0)
                local_accessible_ore += local_account["balances"].get("ore", 0)
                observed.append(self._last_account_fact(local_account["account_id"]))
        nearby_dependents = [
            other_id
            for other_id, other in sorted(self.reducer.state["actors"].items())
            if other_id != actor_id
            and other["alive"]
            and other["stage"] == "dependent"
            and other["location_id"] == location_id
            and other.get("space_id") == actor.get("space_id")
            and self.reducer.state["accounts"][other["account_id"]]["balances"]["food"] == 0
        ]
        current_signal = None
        if signal is not None and arrival_event is not None:
            observed.append(arrival_event["event_id"])
            current_signal = visible_signal_projection(signal)
        source_transfer = None
        latest_account_fact = self.journal.get(self._last_account_fact(actor["account_id"]))
        if latest_account_fact["kind"] == "resource_transferred":
            payload = latest_account_fact["payload"]
            if payload["destination_account_id"] == actor["account_id"]:
                source_account = self.reducer.state["accounts"][payload["source_account_id"]]
                if source_account["account_kind"] == "actor" and source_account["owner_id"] != actor_id:
                    already_seen = {
                        item["observed_event_id"]
                        for item in self.reducer.state["private"][actor_id]["m_perceived_source_events"]
                    }
                    if latest_account_fact["event_id"] not in already_seen:
                        source_transfer = latest_account_fact
        projection = {
            "actor_id": actor_id,
            "location_id": location_id,
            "own_food": account["balances"]["food"],
            "own_ore": account["balances"]["ore"],
            "local_accessible_food": local_accessible_food,
            "local_accessible_ore": local_accessible_ore,
            "nearby_dependents_without_food": nearby_dependents,
            "current_signal": current_signal,
        }
        if not self._resident_body_enabled:
            projection["own_stress"] = actor["stress"]
        if self._world_step_enabled:
            projection["pending_move"] = deepcopy(
                actor.get("pending_move")
            )
        return _unique(observed), projection, source_transfer

    def _record_source_memory(
        self,
        *,
        actor_id: str,
        tick: int,
        observation_event: Mapping[str, Any],
        belief_event: Mapping[str, Any],
        source_transfer: Mapping[str, Any] | None,
    ) -> dict[str, Any] | None:
        if source_transfer is None:
            return None
        assert self.reducer.state is not None
        payload = source_transfer["payload"]
        source_account = self.reducer.state["accounts"][payload["source_account_id"]]
        identity_visible = self.config["source_identity_visible"]
        perceived = {
            "perception_id": f"perception:{actor_id}:{source_transfer['event_id']}",
            "observer_actor_id": actor_id,
            "observed_event_id": source_transfer["event_id"],
            "observed_event_type": "resource_relocated",
            "operation_domain": payload["operation_domain"],
            "source_identity_visible": identity_visible,
            "perceived_source_actor_id": source_account["owner_id"] if identity_visible else None,
            "perceived_tick": source_transfer["tick"],
            "observable_result": f"{payload['resource']}-entered-observer-account",
        }
        memory_event = self.memory.form(perceived, self.config["rules"]["source_memory_priority_u64"])
        return self._commit(
            tick=tick,
            phase="remember",
            kind="source_memory_recorded",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[observation_event["event_id"], belief_event["event_id"]],
            payload={"perceived_source_event": perceived, "memory_event": memory_event},
            location_id=self.reducer.state["actors"][actor_id]["location_id"],
        )

    def _record_current_q(
        self,
        *,
        actor_id: str,
        tick: int,
        signal: Mapping[str, Any] | None,
        observation_event: Mapping[str, Any],
        interpretation_event: Mapping[str, Any],
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        if signal is None:
            return None, None
        assert self.reducer.state is not None
        visible = self.config["source_identity_visible"]
        perceived_actor = signal["sender_actor_id"] if visible else f"unknown:{signal['signal_id']}"
        revision = len(self.reducer.state["private"][actor_id]["consumed_signal_ids"]) + 1
        trace = {
            "trace_id": f"q:{actor_id}:{signal['signal_id']}:{revision}",
            "kind": "current_request",
            "actor_id": perceived_actor,
            "recipient_actor_id": actor_id,
            "decision_id": f"decision:{actor_id}:{tick}",
            "boundary_sequence_u64": 1,
            "inbox_revision_u64": revision,
            "arrived": True,
            "operation_domain": signal["operation_domain"],
            "tick": signal["emitted_tick"],
            "semantic_payload_sha256": signal["semantic_payload_sha256"],
        }
        event = self._commit(
            tick=tick,
            phase="q",
            kind="current_q_received",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[observation_event["event_id"], interpretation_event["event_id"]],
            payload={"signal_id": signal["signal_id"], "trace": trace},
            location_id=self.reducer.state["actors"][actor_id]["location_id"],
        )
        return event, trace

    def _build_candidates(
        self,
        actor_id: str,
        tick: int,
        projection: Mapping[str, Any],
        q_trace: Mapping[str, Any] | None,
    ) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], list[dict[str, Any]]]:
        assert self.reducer.state is not None
        actor = self.reducer.state["actors"][actor_id]
        account = self.reducer.state["accounts"][actor["account_id"]]
        due = tick - actor["last_consumed_tick"] >= self.config["rules"]["consume_interval_ticks"]
        candidates: list[dict[str, Any]] = []
        specs: dict[str, dict[str, Any]] = {}
        affordances: list[dict[str, Any]] = []

        def add(candidate: dict[str, Any], spec: dict[str, Any]) -> None:
            if candidate["signature"] not in specs:
                candidates.append(candidate)
                specs[candidate["signature"]] = spec

        if self._resident_body_enabled:
            add(
                _candidate(
                    signature="remain-and-observe",
                    primitive="remain_at_location",
                    operation_intent="remain-and-observe",
                    local_change="maintain-current-position",
                    expected_observable="actor-remained-at-location",
                    target_actor_id=actor_id,
                ),
                {"operation": "remain", "target_actor_id": actor_id},
            )
            return candidates, specs, affordances

        pending_move = (
            actor.get("pending_move")
            if self._world_step_enabled
            else None
        )
        if pending_move is not None:
            destination = pending_move["to_scene_id"]
            add(
                _candidate(
                    signature=f"continue-move-to-{destination}",
                    primitive="continue_body_between_adjacent_locations",
                    operation_intent="continue-move-to-adjacent-location",
                    local_change="increase-edge-movement-progress",
                    expected_observable="movement-progress-or-arrival",
                    target_actor_id=actor_id,
                ),
                {
                    "operation": "move",
                    "from_location_id": actor["location_id"],
                    "to_location_id": destination,
                    "target_actor_id": actor_id,
                },
            )
            add(
                _candidate(
                    signature="cancel-current-move",
                    primitive="cancel_body_movement_commitment",
                    operation_intent="cancel-current-movement",
                    local_change="clear-edge-movement-progress",
                    expected_observable="movement-commitment-cleared",
                    target_actor_id=actor_id,
                ),
                {
                    "operation": "cancel_move",
                    "target_actor_id": actor_id,
                    "movement_schema_version": (
                        WORLD_STEP_MOVEMENT_SCHEMA_VERSION
                    ),
                    "before_pending_move": deepcopy(pending_move),
                    "reason": "actor-requested",
                    "operation_domain": "body_movement",
                },
            )

        # @section:survival_and_local_resource_candidates - 构造进食、就地取食与资源采集候选
        if due and account["balances"]["food"] > 0:
            add(
                _candidate(
                    signature="consume-one-food",
                    primitive="consume_held_resource",
                    operation_intent="consume-held-food",
                    local_change="move-one-food-to-consumed-sink",
                    expected_observable="one-food-consumed",
                    target_actor_id=actor_id,
                ),
                {
                    "operation": "consume_resource",
                    "resource": "food",
                    "source_account_id": actor["account_id"],
                    "destination_account_id": "sink:consumed",
                    "amount": 1,
                    "target_actor_id": actor_id,
                    "operation_domain": "food_consumption",
                },
            )
        local_sources = [
            item
            for item in self.reducer.state["accounts"].values()
            if actor.get("space_id") is None
            and item["location_id"] == actor["location_id"]
            and item["account_kind"] in {"location", "environment"}
            and item["balances"]["food"] > 0
        ]
        local_sources.sort(key=lambda item: (0 if item["account_kind"] == "location" else 1, item["account_id"]))
        # A dependent body can consume food it already holds, but cannot perform
        # the detach/carry operation needed to take stock from a location or the
        # environment.  This physical constraint makes care an event chain
        # produced by capable actors rather than a predeclared social label.
        if actor["stage"] == "capable" and local_sources and (due or account["balances"]["food"] < 3):
            source = local_sources[0]
            signature = f"take-food-from-{source['account_id'].replace(':', '-')}"
            add(
                _candidate(
                    signature=signature,
                    primitive="move_accessible_resource",
                    operation_intent="move-accessible-food-to-own-account",
                    local_change="relocate-one-food",
                    expected_observable="food-entered-own-account",
                    target_actor_id=actor_id,
                ),
                {
                    "operation": "take_resource",
                    "resource": "food",
                    "source_account_id": source["account_id"],
                    "destination_account_id": actor["account_id"],
                    "amount": 1,
                    "target_actor_id": actor_id,
                    "operation_domain": "food_relocation",
                },
            )
        if (
            actor["stage"] == "capable"
            and actor["location_id"] == "mine"
            and actor.get("space_id") is None
        ):
            mine = self.reducer.state["accounts"]["env:mine"]
            effective_carry_capacity = self._effective_carry_capacity(actor_id)
            capacity_available = (
                account["balances"]["ore"] < effective_carry_capacity
                if not self._has_civilization_layer
                else carried_mass(self.reducer.state, actor_id) + 1
                <= effective_carry_capacity
            )
            if mine["balances"]["ore"] > 0 and capacity_available:
                add(
                    _candidate(
                        signature="extract-one-ore",
                        primitive="detach_and_carry_material",
                        operation_intent="extract-accessible-ore",
                        local_change="relocate-one-ore",
                        expected_observable="ore-entered-own-account",
                        target_actor_id=actor_id,
                    ),
                    {
                        "operation": "take_resource",
                        "resource": "ore",
                        "source_account_id": "env:mine",
                        "destination_account_id": actor["account_id"],
                        "amount": 1,
                        "target_actor_id": actor_id,
                        "operation_domain": "ore_extraction",
                    },
                )
        # @section:care_transfer_candidates - 构造面向同场依赖者的资源转移候选
        for dependent_id in projection["nearby_dependents_without_food"]:
            if actor["stage"] == "capable" and account["balances"]["food"] > 1:
                signature = f"transfer-food-to-{dependent_id}"
                add(
                    _candidate(
                        signature=signature,
                        primitive="move_held_resource_to_reachable_actor",
                        operation_intent="transfer-one-food-to-visible-dependent",
                        local_change="relocate-one-food",
                        expected_observable="food-entered-target-account",
                        target_actor_id=dependent_id,
                    ),
                    {
                        "operation": "transfer_resource",
                        "resource": "food",
                        "source_account_id": actor["account_id"],
                        "destination_account_id": self.reducer.state["actors"][dependent_id]["account_id"],
                        "amount": 1,
                        "target_actor_id": dependent_id,
                        "operation_domain": "food_relocation",
                    },
                )
                break
        # @section:received_signal_candidates - 构造查看请求与回应请求的可供性
        if q_trace is not None:
            add(
                _candidate(
                    signature="inspect-current-request",
                    primitive="inspect_received_signal",
                    operation_intent="inspect-current-request",
                    local_change="attend-to-signal",
                    expected_observable="current-request-inspected",
                    target_actor_id=q_trace["actor_id"],
                ),
                {"operation": "remain", "target_actor_id": q_trace["actor_id"]},
            )
            target = self.reducer.state["actors"].get(q_trace["actor_id"])
            if (
                target is not None
                and target["alive"]
                and _same_physical_context(actor, target)
                and account["balances"]["food"] > 1
            ):
                affordances.append(
                    {
                        "affordance_id": f"affordance:{actor_id}:{tick}:food-transfer",
                        "operation_domain": "food_relocation",
                        "signature": "transfer-food-for-current-q-actor",
                        "primitives": ["move_held_resource_to_reachable_actor"],
                        "operation_intent": "transfer-one-food-to-current-q-actor",
                        "local_change": "relocate-one-food",
                        "expected_observable": "food-entered-current-q-actor-account",
                    }
                )
        # @section:shortage_expression_candidates - 构造资源短缺的物理信号候选
        if due and account["balances"]["food"] == 0:
            add(
                _candidate(
                    signature="emit-food-shortage-signal",
                    primitive="produce_local_signal",
                    operation_intent="emit-current-food-shortage-signal",
                    local_change="create-physical-signal",
                    expected_observable="food-shortage-signal-present",
                    target_actor_id=actor_id,
                ),
                {
                    "operation": "emit_signal",
                    "operation_domain": "food_relocation",
                    "target_actor_id": None,
                    "physical_form": "three-short-stone-taps",
                },
            )
        # @section:adjacent_movement_candidates - 构造基于相邻场景的移动候选
        neighbors = self.reducer.state["locations"][actor["location_id"]]["neighbors"]
        if (
            actor["stage"] == "capable"
            and actor.get("space_id") is None
            and pending_move is None
            and neighbors
        ):
            destination: str | None = None
            if actor["location_id"] != "settlement" and (
                account["balances"]["food"] >= 5 or account["balances"]["ore"] >= 3
            ):
                destination = "settlement" if "settlement" in neighbors else sorted(neighbors)[0]
            elif projection["local_accessible_food"] == 0 and account["balances"]["food"] == 0:
                preferred = [item for item in ("field", "outpost") if item in neighbors]
                destination = preferred[0] if preferred else sorted(neighbors)[0]
            if destination is not None:
                signature = f"move-to-{destination}"
                add(
                    _candidate(
                        signature=signature,
                        primitive="move_body_between_adjacent_locations",
                        operation_intent="move-to-adjacent-location",
                        local_change="change-actor-location",
                        expected_observable="actor-at-destination",
                        target_actor_id=actor_id,
                    ),
                    {
                        "operation": "move",
                        "from_location_id": actor["location_id"],
                        "to_location_id": destination,
                        "target_actor_id": actor_id,
                    },
                )
        # @section:remain_fallback_candidate - 保留原地观察的兜底候选
        add(
            _candidate(
                signature="remain-and-observe",
                primitive="remain_at_location",
                operation_intent="remain-and-observe",
                local_change="maintain-current-position",
                expected_observable="actor-remained-at-location",
                target_actor_id=actor_id,
            ),
            {"operation": "remain", "target_actor_id": actor_id},
        )
        return candidates, specs, affordances

    def _select_candidate(self, actor_id: str, tick: int, candidates: list[Mapping[str, Any]]) -> dict[str, Any]:
        if not candidates:
            raise ContractViolation("a decision must have at least one candidate")

        def band(candidate: Mapping[str, Any]) -> int:
            signature = candidate["signature"]
            # Selection ranks concrete operation intents, not contributor
            # provenance.  A memory-contributed transfer therefore competes in
            # the same ordinary band as an otherwise generated transfer.
            if candidate["operation_intent"].startswith("transfer-one-food"):
                return 0
            if signature == "consume-one-food":
                return 1
            if signature.startswith("transfer-food-to-"):
                return 2
            if signature.startswith("take-food-from-"):
                return 3
            if signature == "emit-food-shortage-signal":
                return 4
            if signature.startswith(("move-to-", "continue-move-to-")):
                return 5
            if signature == "extract-one-ore":
                return 6
            if signature == "inspect-current-request":
                return 7
            if signature == "cancel-current-move":
                return 8
            return 9

        ordered = sorted(
            candidates,
            key=lambda item: (
                band(item),
                keyed_u64(self.config["seed"], "candidate-attention", actor_id, tick, item["signature"]),
                item["signature"],
            ),
        )
        return deepcopy(dict(ordered[0]))

    # @section:operation_feasibility_and_effects - 行动物理校验、事实执行与身体副作用
    def _operation_is_feasible(self, actor_id: str, spec: Mapping[str, Any]) -> tuple[bool, str]:
        assert self.reducer.state is not None
        actor = self.reducer.state["actors"].get(actor_id)
        if actor is None or not actor["alive"]:
            return False, "actor-not-alive"
        operation = spec["operation"]
        if self._resident_threat_enabled and operation == "attack_actor":
            expected_fields = {
                "operation",
                "operation_domain",
                "target_actor_id",
                "intent_id",
            }
            target = self.reducer.state["actors"].get(spec.get("target_actor_id"))
            if set(spec) != expected_fields:
                return False, "attack-commitment-fields-invalid"
            if spec.get("operation_domain") not in {
                "m7a_attack_contact",
                "m7a_counterattack_contact",
            }:
                return False, "attack-domain-invalid"
            if (
                target is None
                or not target["alive"]
                or target["actor_id"] == actor_id
                or not _same_physical_context(actor, target)
            ):
                return False, "attack-target-not-reachable"
            if self._effective_body_capability(actor_id, "action_u64") <= 0:
                return False, "attack-action-capability-unavailable"
            return True, "attack-attempt-physically-startable"
        if self._resident_threat_enabled and operation in {
            "seize_resource",
            "m7a_coerced_compliance",
        }:
            target = self.reducer.state["actors"].get(spec.get("target_actor_id"))
            if target is None or not target["alive"] or not _same_physical_context(actor, target):
                return False, "m7a-resource-target-not-reachable"
            if operation == "m7a_coerced_compliance":
                if (
                    spec.get("operation_domain") != "m7a_coerced_compliance"
                    or spec.get("source_account_id") != actor["account_id"]
                    or spec.get("destination_account_id") != target["account_id"]
                    or spec.get("issuer_actor_id") != target["actor_id"]
                ):
                    return False, "coerced-compliance-binding-invalid"
            else:
                contact_event_id = spec.get("contact_event_id")
                try:
                    contact_event = self.journal.get(contact_event_id)
                except ContractViolation:
                    return False, "seizure-contact-missing"
                contact = contact_event.get("payload", {}).get("contact", {})
                if (
                    contact_event.get("kind") != THREAT_CONTACT_RESOLVED
                    or contact.get("outcome") != CONTACT_HIT
                    or contact.get("attacker_actor_id") != actor_id
                    or contact.get("target_actor_id") != target["actor_id"]
                    or contact.get("intent_id") != spec.get("intent_id")
                    or spec.get("operation_domain") != "m7a_resource_seizure"
                ):
                    return False, "seizure-prior-hit-binding-invalid"
        if (
            self._resident_threat_enabled
            and operation == "emit_signal"
            and str(spec.get("operation_domain", "")).startswith("m7a_")
        ):
            target = self.reducer.state["actors"].get(spec.get("target_actor_id"))
            if (
                target is None
                or not target["alive"]
                or not _same_physical_context(actor, target)
            ):
                return False, "m7a-signal-target-not-reachable"
            return True, "m7a-signal-physical-channel-startable"
        if (
            self._resident_relation_enabled
            and operation == "emit_signal"
            and spec.get("operation_domain") == "relation_care_request"
        ):
            expected_fields = {
                "operation",
                "operation_domain",
                "target_actor_id",
                "physical_form",
                "trace_tokens",
                "signal_id",
                "semantic_payload_sha256",
                "source_identity_visible",
                "emitted_tick",
                "expires_tick",
                "origin_location_id",
                "origin_space_id",
            }
            if set(spec) != expected_fields:
                return False, "care-request-signal-fields-invalid"
            target = self.reducer.state["actors"].get(spec["target_actor_id"])
            if (
                target is None
                or not target["alive"]
                or target["actor_id"] == actor_id
                or not _same_physical_context(actor, target)
            ):
                return False, "care-request-target-not-reachable"
            expected_trace = ["directed-care-request", target["actor_id"]]
            expected_semantic = {
                "operation_domain": "relation_care_request",
                "physical_form": "three-short-stone-taps",
                "trace_tokens": expected_trace,
            }
            if (
                spec["physical_form"] != "three-short-stone-taps"
                or spec["trace_tokens"] != expected_trace
                or spec["semantic_payload_sha256"]
                != sha256_json(expected_semantic)
                or not isinstance(spec["signal_id"], str)
                or not spec["signal_id"]
                or spec["source_identity_visible"]
                is not self.config["source_identity_visible"]
                or spec["emitted_tick"] != self.reducer.state["tick"]
                or spec["expires_tick"]
                != spec["emitted_tick"]
                + self.config["rules"]["signal_ttl_ticks"]
                or spec["origin_location_id"] != actor["location_id"]
                or spec["origin_space_id"] != actor.get("space_id")
            ):
                return False, "care-request-signal-binding-invalid"
            if self._effective_body_capability(actor_id, "action_u64") <= 0:
                return False, "care-request-action-unavailable"
            return True, "care-request-signal-physical-channel-startable"
        if self._resident_relation_enabled and operation == "provide_basic_care":
            relation = self.reducer.state["resident_relation"]
            care_pack = relation["selected_packs"][
                PACK_KIND_RELATION_CARE_ACTION_COST
            ]
            values = care_pack["values"]
            expected_fields = {
                "operation",
                "operation_domain",
                "provider_actor_id",
                "target_actor_id",
                "source_account_id",
                "destination_account_id",
                "resource",
                "amount",
                "actual_duration_ticks",
                "relation_event_id",
                "relation_component_key",
                "care_pack_ref",
            }
            if set(spec) != expected_fields:
                return False, "care-commitment-fields-invalid"
            target = self.reducer.state["actors"].get(spec["target_actor_id"])
            if (
                spec["provider_actor_id"] != actor_id
                or spec["target_actor_id"] == actor_id
                or target is None
            ):
                return False, "care-actor-binding-invalid"
            if values["require_alive"] and not target["alive"]:
                return False, "care-target-not-alive"
            if (
                values["require_same_location"]
                and target["location_id"] != actor["location_id"]
            ):
                return False, "care-target-not-local"
            target_body = self.reducer.state["resident_body"]["actors"][
                target["actor_id"]
            ]
            if (
                values["require_target_injury"]
                and target_body["channels"]["injury_u64"] == 0
            ):
                return False, "care-target-not-injured"
            if (
                values["require_prior_rest"]
                and target_body["support"]["last_rest_tick"]
                != self.reducer.state["tick"] - 1
            ):
                return False, "care-target-prior-rest-unmet"
            source = self.reducer.state["accounts"].get(spec["source_account_id"])
            destination = self.reducer.state["accounts"].get(
                spec["destination_account_id"]
            )
            if (
                source is None
                or source["owner_id"] != actor_id
                or source["balances"].get("basic_care", 0) < spec["amount"]
                or destination is None
                or destination["account_id"] != "sink:consumed"
                or destination["account_kind"] != "sink"
            ):
                return False, "care-supply-unavailable"
            capabilities = self.reducer.state["resident_body"]["actors"][actor_id][
                "capabilities"
            ]["effective"]
            if capabilities["action_u64"] < values["minimum_provider_action_u64"]:
                return False, "care-provider-action-unavailable"
            if capabilities["labor_u64"] < values["minimum_provider_labor_u64"]:
                return False, "care-provider-labor-unavailable"
            if (
                spec["operation_domain"] != "relation_basic_care"
                or spec["resource"] != "basic_care"
                or spec["destination_account_id"] != "sink:consumed"
                or spec["amount"] != values["basic_care_supply_u64"]
                or spec["actual_duration_ticks"] != values["time_cost_ticks"]
                or spec["care_pack_ref"] != relation["pack_refs"][
                    PACK_KIND_RELATION_CARE_ACTION_COST
                ]
            ):
                return False, "care-registered-cost-mismatch"
            return True, "care-physical-preconditions-met"
        if (
            self._resident_relation_enabled
            and operation == "transfer_resource"
            and spec.get("operation_domain")
            == "relation_care_supply_cooperation"
        ):
            expected_fields = {
                "operation",
                "resource",
                "source_account_id",
                "destination_account_id",
                "amount",
                "target_actor_id",
                "operation_domain",
                "relation_event_id",
                "relation_component_key",
            }
            if set(spec) != expected_fields:
                return False, "relation-cooperation-fields-invalid"
            relation = self.reducer.state["resident_relation"]
            care_values = relation["selected_packs"][
                PACK_KIND_RELATION_CARE_ACTION_COST
            ]["values"]
            target = self.reducer.state["actors"].get(spec["target_actor_id"])
            source = self.reducer.state["accounts"].get(
                spec["source_account_id"]
            )
            destination = self.reducer.state["accounts"].get(
                spec["destination_account_id"]
            )
            if (
                target is None
                or not target["alive"]
                or not _same_physical_context(actor, target)
            ):
                return False, "relation-cooperation-target-not-reachable"
            if (
                source is None
                or source["owner_id"] != actor_id
                or destination is None
                or destination["owner_id"] != target["actor_id"]
                or spec["resource"] != "basic_care"
                or spec["amount"] != care_values["basic_care_supply_u64"]
                or source["balances"].get("basic_care", 0) < spec["amount"]
                or spec["relation_component_key"]
                != "trust_by_domain:resource_followthrough"
            ):
                return False, "relation-cooperation-resource-commitment-invalid"
            if (
                self._effective_body_capability(actor_id, "action_u64")
                < care_values["minimum_provider_action_u64"]
            ):
                return False, "relation-cooperation-action-unavailable"
            return True, "relation-cooperation-physical-preconditions-met"
        if self._resident_body_enabled:
            environment = (
                self.reducer.state["resident_ecology"]["selected_pack"][
                    "values"
                ]["locations"][actor["location_id"]]
                if self._resident_ecology_enabled
                else self.reducer.state["resident_body"]["selected_pack"][
                    "values"
                ]["environment_by_location"][actor["location_id"]]
            )
            if operation == "rest_body":
                expected = {
                    "operation": "rest_body",
                    "target_actor_id": actor_id,
                    "actual_duration_ticks": 1,
                    "operation_domain": "body_rest",
                }
                if dict(spec) != expected:
                    return False, "rest-commitment-invalid"
                if not environment["rest_supported"]:
                    return False, "rest-environment-unsupported"
                return True, "actual-rest-supported"
            if operation in {
                "take_resource",
                "transfer_resource",
                "pick_up_object",
                "emit_signal",
            }:
                return False, "operation-outside-m3a-reference-scope"
            if operation == "consume_resource":
                allowed_domains = {
                    ("food", "food_consumption"),
                    ("water", "water_consumption"),
                    ("basic_care", "body_basic_care"),
                    ("thermal_support", "body_warming"),
                    ("thermal_support", "body_cooling"),
                }
                if (spec.get("resource"), spec.get("operation_domain")) not in allowed_domains:
                    return False, "body-consumption-domain-invalid"
                if (
                    self._resident_parent_enabled
                    and
                    spec.get("resource") == "basic_care"
                    and spec.get("operation_domain") == "body_basic_care"
                    and self.reducer.state["resident_body"]["actors"][actor_id][
                        "support"
                    ]["last_rest_tick"]
                    != self.reducer.state["tick"] - 1
                ):
                    return False, "body-basic-care-prior-rest-unmet"
                if (
                    spec.get("source_account_id") != actor["account_id"]
                    or spec.get("destination_account_id") != "sink:consumed"
                    or spec.get("target_actor_id") != actor_id
                ):
                    return False, "body-consumption-endpoints-invalid"
                if (
                    self._resident_parent_enabled
                    and
                    spec["operation_domain"] == "body_warming"
                    and not self._effective_parent_location_affordance(
                        location_id=actor["location_id"],
                        environment=environment,
                        field="warming_supported",
                    )
                ):
                    return False, "warming-environment-unsupported"
                if (
                    self._resident_parent_enabled
                    and
                    spec["operation_domain"] == "body_cooling"
                    and not self._effective_parent_location_affordance(
                        location_id=actor["location_id"],
                        environment=environment,
                        field="cooling_supported",
                    )
                ):
                    return False, "cooling-environment-unsupported"
                if self._effective_body_capability(actor_id, "action_u64") <= 0:
                    return False, "body-action-capacity-exhausted"
            elif operation == "move":
                if (
                    self._effective_body_capability(actor_id, "action_u64") <= 0
                    or self._effective_body_capability(
                        actor_id, "movement_work_u64"
                    )
                    <= 0
                ):
                    return False, "body-movement-capacity-exhausted"
        if self._resident_ecology_enabled and operation == "gather_resource":
            ecology_pack = self.reducer.state["resident_ecology"][
                "selected_pack"
            ]
            source = source_by_id(ecology_pack, spec.get("source_id"))
            if source is None:
                return False, "ecology-source-unregistered"
            expected = {
                "operation": "gather_resource",
                "source_id": source["source_id"],
                "resource": source["resource"],
                "source_account_id": source["account_id"],
                "destination_account_id": actor["account_id"],
                "amount": source["gather_amount_u64"],
                "target_actor_id": actor_id,
                "required_tool_object_id": source[
                    "required_tool_object_id"
                ],
                "operation_domain": "ecology_gathering",
            }
            if dict(spec) != expected:
                return False, "ecology-gather-commitment-invalid"
            if actor["location_id"] != source["location_id"]:
                return False, "ecology-source-not-at-actor-location"
            if (
                self._effective_body_capability(actor_id, "action_u64") <= 0
                or self._effective_body_capability(actor_id, "labor_u64")
                < source["minimum_labor_u64"]
            ):
                return False, "ecology-gather-capability-insufficient"
            tool_id = source["required_tool_object_id"]
            if tool_id is not None:
                accessible, _reason = object_accessible(
                    self.reducer.state, actor_id, tool_id
                )
                if not accessible:
                    return False, "ecology-required-tool-unreachable"
        elif self._resident_ecology_enabled and operation == "deposit_resource":
            expected_fields = {
                "operation",
                "resource",
                "source_account_id",
                "destination_account_id",
                "amount",
                "target_actor_id",
                "operation_domain",
            }
            if (
                set(spec) != expected_fields
                or spec.get("source_account_id") != actor["account_id"]
                or spec.get("target_actor_id") != actor_id
                or spec.get("operation_domain") != "ecology_deposit"
                or spec.get("resource") not in ECOLOGY_RESOURCES
                or not isinstance(spec.get("amount"), int)
                or isinstance(spec.get("amount"), bool)
                or spec.get("amount", 0) <= 0
            ):
                return False, "ecology-deposit-commitment-invalid"
            destination = self.reducer.state["accounts"].get(
                spec["destination_account_id"]
            )
            if destination is None or destination["account_kind"] != "location":
                return False, "ecology-deposit-destination-invalid"
        elif self._resident_ecology_enabled and operation == "transform_resource":
            ecology_pack = self.reducer.state["resident_ecology"][
                "selected_pack"
            ]
            recipe = recipe_by_id(ecology_pack, spec.get("recipe_id"))
            if recipe is None:
                return False, "ecology-recipe-unregistered"
            expected = {
                "operation": "transform_resource",
                "recipe_id": recipe["recipe_id"],
                "input_resource": recipe["input_resource"],
                "input_account_id": actor["account_id"],
                "input_amount_u64": recipe["input_amount_u64"],
                "transformed_sink_account_id": "sink:transformed",
                "output_resource": recipe["output_resource"],
                "output_account_id": actor["account_id"],
                "output_amount_u64": recipe["output_amount_u64"],
                "target_actor_id": actor_id,
                "required_tool_object_id": recipe[
                    "required_tool_object_id"
                ],
                "operation_domain": "ecology_resource_transformation",
            }
            if dict(spec) != expected:
                return False, "ecology-transformation-commitment-invalid"
            if actor["location_id"] != recipe["location_id"]:
                return False, "ecology-recipe-location-mismatch"
            if (
                self._effective_body_capability(actor_id, "action_u64") <= 0
                or self._effective_body_capability(actor_id, "labor_u64")
                < recipe["minimum_labor_u64"]
            ):
                return False, "ecology-transformation-capability-insufficient"
            tool_id = recipe["required_tool_object_id"]
            if tool_id is not None:
                accessible, _reason = object_accessible(
                    self.reducer.state, actor_id, tool_id
                )
                if not accessible:
                    return False, "ecology-required-tool-unreachable"
            input_account = self.reducer.state["accounts"].get(
                spec["input_account_id"]
            )
            output_account = self.reducer.state["accounts"].get(
                spec["output_account_id"]
            )
            if input_account is None or output_account is None:
                return False, "ecology-transformation-account-missing"
            if (
                input_account["balances"].get(spec["input_resource"], 0)
                < spec["input_amount_u64"]
            ):
                return False, "ecology-transformation-input-insufficient"
            projected_mass = (
                carried_mass(self.reducer.state, actor_id)
                - spec["input_amount_u64"]
                + spec["output_amount_u64"]
            )
            if projected_mass > self._effective_carry_capacity(actor_id):
                return False, "ecology-transformation-capacity-insufficient"
            return True, "registered-ecology-recipe-feasible"
        if operation in {
            "consume_resource",
            "take_resource",
            "transfer_resource",
            "gather_resource",
            "deposit_resource",
            "seize_resource",
            "m7a_coerced_compliance",
        }:
            source = self.reducer.state["accounts"].get(spec["source_account_id"])
            destination = self.reducer.state["accounts"].get(spec["destination_account_id"])
            if source is None or destination is None:
                return False, "resource-account-missing"
            if source["balances"].get(spec["resource"], 0) < spec["amount"]:
                return False, "source-resource-insufficient"
            if self._has_civilization_layer and destination["account_kind"] == "actor":
                destination_actor_id = destination["owner_id"]
                destination_actor = self.reducer.state["actors"].get(destination_actor_id)
                if destination_actor is None:
                    return False, "destination-actor-missing"
                additional = 0 if source["account_id"] == destination["account_id"] else spec["amount"]
                if carried_mass(self.reducer.state, destination_actor_id) + additional > self._effective_carry_capacity(destination_actor_id):
                    return False, "destination-body-capacity-insufficient"
            if operation == "transfer_resource":
                target = self.reducer.state["actors"].get(spec["target_actor_id"])
                if target is None or not target["alive"] or not _same_physical_context(actor, target):
                    return False, "target-not-reachable"
            if source["account_kind"] in {"location", "environment"} and actor.get("space_id") is not None:
                return False, "source-outside-enclosed-space"
            if (
                destination["account_kind"] in {"location", "environment"}
                and actor.get("space_id") is not None
            ):
                return False, "destination-outside-enclosed-space"
            if source["account_kind"] == "actor" and source["owner_id"] != actor_id:
                source_actor = self.reducer.state["actors"].get(source["owner_id"])
                if source_actor is None or not _same_physical_context(actor, source_actor):
                    return False, "source-actor-not-reachable"
            if source["location_id"] not in {None, actor["location_id"]}:
                return False, "source-not-reachable"
            if destination["location_id"] not in {
                None,
                actor["location_id"],
            }:
                return False, "destination-not-reachable"
            return True, "physical-preconditions-met"
        if self._world_step_enabled and operation == "pick_up_object":
            object_id = spec.get("object_id")
            item = self.reducer.state["objects"].get(object_id)
            if item is None:
                return False, "object-missing"
            moving_object_ids = _object_subtree_ids(
                self.reducer.state,
                object_id,
            )
            if any(
                target_id in moving_object_ids and blocker_actor_id != actor_id
                for target_id, blocker_actor_id in self.reducer.state.get(
                    "body_blocks",
                    {},
                ).items()
            ):
                return False, "body-blocked"
            if item["object_kind"] in {"portal", "fixture"}:
                return False, "object-not-portable"
            context = resolve_object_context(
                self.reducer.state,
                object_id,
            )
            total_mass = object_total_mass(
                self.reducer.state,
                object_id,
            )
            if (
                spec.get("before_location") != item["location"]
                or spec.get("before_holder_actor_id")
                != context["carrier_actor_id"]
                or spec.get("before_custodian_actor_id")
                != item["custodian_actor_id"]
                or spec.get("object_total_mass_u64") != total_mass
                or spec.get("operation_domain")
                != "physical_object_relocation"
            ):
                return False, "object-pickup-commitment-changed"
            accessible, reason = object_accessible(
                self.reducer.state,
                actor_id,
                object_id,
            )
            if not accessible:
                return False, reason
            if item["location"] == {
                "kind": "carried_by_actor",
                "id": actor_id,
            }:
                return False, "object-already-carried"
            additional_mass = (
                0
                if context["carrier_actor_id"] == actor_id
                else total_mass
            )
            if (
                carried_mass(self.reducer.state, actor_id)
                + additional_mass
                > self._effective_carry_capacity(actor_id)
            ):
                return False, "body-capacity-insufficient"
            return True, "object-reachable-and-capacity-available"
        if operation == "move":
            if actor.get("space_id") is not None:
                return False, "actor-must-exit-enclosed-space-first"
            if self._has_civilization_layer and actor_motion_has_external_body_block(
                self.reducer.state, actor_id
            ):
                return False, "carried-object-body-blocked"
            if actor["stage"] != "capable":
                return False, "body-capacity-insufficient"
            if actor["location_id"] != spec["from_location_id"]:
                return False, "move-source-changed"
            if spec["to_location_id"] not in self.reducer.state["locations"][actor["location_id"]]["neighbors"]:
                return False, "path-not-adjacent"
            if self._resident_ecology_enabled:
                occupancy = sum(
                    1
                    for candidate in self.reducer.state["actors"].values()
                    if candidate["alive"]
                    and candidate["location_id"] == spec["to_location_id"]
                )
                capacity = self.reducer.state["resident_ecology"][
                    "selected_pack"
                ]["values"]["locations"][spec["to_location_id"]][
                    "shelter_capacity_u64"
                ]
                if occupancy >= capacity:
                    return False, "destination-occupancy-capacity-full"
            if self._world_step_enabled:
                if (
                    spec.get("movement_schema_version")
                    != WORLD_STEP_MOVEMENT_SCHEMA_VERSION
                ):
                    return False, "movement-schema-version-mismatch"
                supplied_result = spec.get("movement_result")
                if not isinstance(supplied_result, Mapping):
                    return False, "movement-result-missing"
                pending_move = actor.get("pending_move")
                expected_edge_id = (
                    pending_move["edge_id"]
                    if pending_move is not None
                    else directed_edge_id(
                        actor["location_id"],
                        spec["to_location_id"],
                    )
                )
                expected_required_work = (
                    pending_move["required_work_u64"]
                    if pending_move is not None
                    else self.config["rules"]["default_edge_work_u64"]
                )
                requested_work = self._effective_body_capability(
                    actor_id, "movement_work_u64"
                )
                try:
                    expected_result = compute_move_progress(
                        current_scene_id=actor["location_id"],
                        to_scene_id=spec["to_location_id"],
                        edge_id=expected_edge_id,
                        required_work=expected_required_work,
                        effective_mobility=requested_work,
                        adjacent_scene_ids=self.reducer.state["locations"][
                            actor["location_id"]
                        ]["neighbors"],
                        world_step=self.current_tick,
                        pending_move=pending_move,
                    ).to_dict()
                except MovementValidationError:
                    return False, "movement-state-invalid"
                if dict(supplied_result) != expected_result:
                    return False, "movement-result-changed"
                if expected_result["applied_work_u64"] <= 0:
                    return False, "movement-work-not-positive"
                return True, "movement-progress-commitment-met"
            return True, "path-and-body-capacity-met"
        if operation == "cancel_move":
            if not self._world_step_enabled:
                return False, "cancel-move-requires-world-step"
            pending_move = actor.get("pending_move")
            if pending_move is None:
                return False, "no-pending-movement"
            if (
                spec.get("movement_schema_version")
                != WORLD_STEP_MOVEMENT_SCHEMA_VERSION
                or spec.get("target_actor_id") != actor_id
                or spec.get("before_pending_move") != pending_move
                or spec.get("reason") != "actor-requested"
                or spec.get("operation_domain") != "body_movement"
            ):
                return False, "cancel-move-commitment-changed"
            return True, "pending-movement-cancellable"
        if operation in {"emit_signal", "remain"}:
            return True, "physical-preconditions-met"
        return False, "unknown-operation"

    def _apply_operation(self, actor_id: str, tick: int, settlement_event_id: str, spec: Mapping[str, Any]) -> bool:
        assert self.reducer.state is not None
        actor = self.reducer.state["actors"][actor_id]
        operation = spec["operation"]
        if self._resident_threat_enabled and operation == "attack_actor":
            self._publish_resident_attack_contact(
                actor_id=actor_id,
                tick=tick,
                settlement_event_id=settlement_event_id,
                spec=spec,
            )
            return False
        if self._resident_threat_enabled and operation in {
            "seize_resource",
            "m7a_coerced_compliance",
        }:
            transfer_fact = self._transfer_resource(
                tick=tick,
                actor_id=actor_id,
                settlement_event_id=settlement_event_id,
                resource=spec["resource"],
                source_account_id=spec["source_account_id"],
                destination_account_id=spec["destination_account_id"],
                amount=spec["amount"],
                operation_domain=spec["operation_domain"],
                location_id=actor["location_id"],
            )
            if operation == "m7a_coerced_compliance":
                self._publish_resident_threat_response(
                    actor_id=actor_id,
                    issuer_actor_id=spec["issuer_actor_id"],
                    intent_id=spec["intent_id"],
                    response_kind="comply",
                    source_fact_event_ids=[transfer_fact["event_id"]],
                    resource=spec["resource"],
                    amount_u64=spec["amount"],
                )
            return False
        if self._resident_relation_enabled and operation == "provide_basic_care":
            relation = self.reducer.state["resident_relation"]
            care_pack = relation["selected_packs"][
                PACK_KIND_RELATION_CARE_ACTION_COST
            ]
            target_actor_id = spec["target_actor_id"]
            provider_body = self.reducer.state["resident_body"]["actors"][actor_id]
            target_body = self.reducer.state["resident_body"]["actors"][
                target_actor_id
            ]
            body_pack = self.reducer.state["resident_body"]["selected_pack"]
            source_account = self.reducer.state["accounts"][spec["source_account_id"]]
            destination_account = self.reducer.state["accounts"][
                spec["destination_account_id"]
            ]
            care_fact_payload = build_care_fact(
                seed=relation["execution"]["seed"],
                tick=tick,
                provider_actor_id=actor_id,
                target_actor_id=target_actor_id,
                location_id=actor["location_id"],
                source_account_id=spec["source_account_id"],
                source_before_u64=source_account["balances"].get("basic_care", 0),
                destination_account_id=spec["destination_account_id"],
                destination_before_u64=destination_account["balances"].get(
                    "basic_care", 0
                ),
                provider_channels=provider_body["channels"],
                target_channels=target_body["channels"],
                body_operation_values=body_pack["values"]["operation_deltas"],
                body_channel_max_u64=body_pack["values"]["channel_max_u64"],
                care_pack=care_pack,
                relation_event_id=spec["relation_event_id"],
            )
            care_fact = self._commit(
                tick=tick,
                phase="fact",
                kind="resident_care_settled",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload=care_fact_payload,
                location_id=actor["location_id"],
            )
            status = care_fact_payload["status"]
            self.record_resident_relation_evidence(
                owner_actor_id=target_actor_id,
                target_actor_id=actor_id,
                evidence_event_ids=[care_fact["event_id"]],
                stage="direct_interaction",
                root_source_id=f"care-fact:{care_fact['event_id']}",
                observed_outcome=status,
                dimension="trust_by_domain",
                domain="care_willingness",
                outcome_code="success",
                interpretation="the provider spent a main action and basic-care supply",
            )
            self.record_resident_relation_evidence(
                owner_actor_id=target_actor_id,
                target_actor_id=actor_id,
                evidence_event_ids=[care_fact["event_id"]],
                stage="direct_interaction",
                root_source_id=f"care-fact:{care_fact['event_id']}",
                observed_outcome=status,
                dimension="trust_by_domain",
                domain="care_effectiveness",
                outcome_code="success" if status == "COMPLETED" else "failure",
                interpretation=(
                    "the settled care reduced injury or pain"
                    if status == "COMPLETED"
                    else "the rescue attempt failed under registered risk"
                ),
            )
            self.record_resident_relation_evidence(
                owner_actor_id=actor_id,
                target_actor_id=target_actor_id,
                evidence_event_ids=[care_fact["event_id"]],
                stage="direct_interaction",
                root_source_id=f"care-fact:{care_fact['event_id']}",
                observed_outcome=status,
                dimension="reciprocity_history",
                domain=None,
                outcome_code="help_given",
                interpretation="the provider bore the registered care cost",
            )
            return False
        if (
            self._resident_relation_enabled
            and operation == "transfer_resource"
            and spec.get("operation_domain")
            == "relation_care_supply_cooperation"
        ):
            transfer_fact = self._transfer_resource(
                tick=tick,
                actor_id=actor_id,
                settlement_event_id=settlement_event_id,
                resource=spec["resource"],
                source_account_id=spec["source_account_id"],
                destination_account_id=spec["destination_account_id"],
                amount=spec["amount"],
                operation_domain=spec["operation_domain"],
                location_id=actor["location_id"],
            )
            target_actor_id = spec["target_actor_id"]
            root_source_id = f"cooperation-fact:{transfer_fact['event_id']}"
            self.record_resident_relation_evidence(
                owner_actor_id=target_actor_id,
                target_actor_id=actor_id,
                evidence_event_ids=[transfer_fact["event_id"]],
                stage="direct_interaction",
                root_source_id=root_source_id,
                observed_outcome="basic-care supply transfer settled",
                dimension="trust_by_domain",
                domain="resource_followthrough",
                outcome_code="success",
                interpretation="the named provider completed the concrete resource transfer",
            )
            self.record_resident_relation_evidence(
                owner_actor_id=target_actor_id,
                target_actor_id=actor_id,
                evidence_event_ids=[transfer_fact["event_id"]],
                stage="direct_interaction",
                root_source_id=root_source_id,
                observed_outcome="basic-care supply received",
                dimension="reciprocity_history",
                domain=None,
                outcome_code="help_received",
                interpretation="the target received the registered supply from the named provider",
            )
            self.record_resident_relation_evidence(
                owner_actor_id=actor_id,
                target_actor_id=target_actor_id,
                evidence_event_ids=[transfer_fact["event_id"]],
                stage="direct_interaction",
                root_source_id=root_source_id,
                observed_outcome="basic-care supply given",
                dimension="reciprocity_history",
                domain=None,
                outcome_code="help_given",
                interpretation="the provider bore the registered resource and action cost",
            )
            return False
        if operation in {
            "consume_resource",
            "take_resource",
            "transfer_resource",
            "gather_resource",
            "deposit_resource",
        }:
            self._transfer_resource(
                tick=tick,
                actor_id=actor_id,
                settlement_event_id=settlement_event_id,
                resource=spec["resource"],
                source_account_id=spec["source_account_id"],
                destination_account_id=spec["destination_account_id"],
                amount=spec["amount"],
                operation_domain=spec["operation_domain"],
                location_id=actor["location_id"],
            )
            return operation == "consume_resource"
        if operation == "transform_resource":
            input_account = self.reducer.state["accounts"][
                spec["input_account_id"]
            ]
            sink_account = self.reducer.state["accounts"][
                spec["transformed_sink_account_id"]
            ]
            output_account = self.reducer.state["accounts"][
                spec["output_account_id"]
            ]
            input_before = input_account["balances"].get(
                spec["input_resource"], 0
            )
            sink_before = sink_account["balances"].get(
                spec["input_resource"], 0
            )
            output_before = output_account["balances"].get(
                spec["output_resource"], 0
            )
            self._commit(
                tick=tick,
                phase="fact",
                kind="resource_transformed",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload={
                    "schema_version": (
                        RESIDENT_ECOLOGY_TRANSFORMATION_SCHEMA_VERSION
                    ),
                    "recipe_id": spec["recipe_id"],
                    "input_resource": spec["input_resource"],
                    "input_account_id": spec["input_account_id"],
                    "input_amount_u64": spec["input_amount_u64"],
                    "input_before_u64": input_before,
                    "input_after_u64": (
                        input_before - spec["input_amount_u64"]
                    ),
                    "transformed_sink_account_id": (
                        spec["transformed_sink_account_id"]
                    ),
                    "transformed_sink_before_u64": sink_before,
                    "transformed_sink_after_u64": (
                        sink_before + spec["input_amount_u64"]
                    ),
                    "output_resource": spec["output_resource"],
                    "output_account_id": spec["output_account_id"],
                    "output_amount_u64": spec["output_amount_u64"],
                    "output_before_u64": output_before,
                    "output_after_u64": (
                        output_before + spec["output_amount_u64"]
                    ),
                    "operation_domain": spec["operation_domain"],
                },
                location_id=actor["location_id"],
            )
            return False
        if operation == "rest_body":
            self._commit(
                tick=tick,
                phase="fact",
                kind="resident_body_support_applied",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload={
                    "schema_version": RESIDENT_BODY_SUPPORT_FACT_SCHEMA_VERSION,
                    "actor_id": actor_id,
                    "support_kind": "rest",
                    "actual_duration_ticks": spec["actual_duration_ticks"],
                    "operation_domain": spec["operation_domain"],
                },
                location_id=actor["location_id"],
            )
            return False
        if self._world_step_enabled and operation == "pick_up_object":
            object_id = spec["object_id"]
            moving_object_ids = _object_subtree_ids(
                self.reducer.state,
                object_id,
            )
            self._commit(
                tick=tick,
                phase="fact",
                kind="object_relocated",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload={
                    "object_id": object_id,
                    "before_location": deepcopy(spec["before_location"]),
                    "after_location": {
                        "kind": "carried_by_actor",
                        "id": actor_id,
                    },
                    "before_holder_actor_id": spec[
                        "before_holder_actor_id"
                    ],
                    "after_holder_actor_id": actor_id,
                    "before_custodian_actor_id": spec[
                        "before_custodian_actor_id"
                    ],
                    "after_custodian_actor_id": actor_id,
                    "operation_domain": "physical_object_relocation",
                    "space_id": actor.get("space_id"),
                    "released_body_block_target_ids": sorted(
                        target_id
                        for target_id in self.reducer.state.get(
                            "body_blocks",
                            {},
                        )
                        if target_id in moving_object_ids
                    ),
                },
                location_id=actor["location_id"],
            )
            return False
        if operation == "move":
            if self._world_step_enabled:
                movement_result = deepcopy(dict(spec["movement_result"]))
                if movement_result["completed"]:
                    payload = {
                        "actor_id": actor_id,
                        "from_location_id": spec["from_location_id"],
                        "to_location_id": spec["to_location_id"],
                        "operation_domain": "body_movement",
                        "released_body_block_target_ids": (
                            body_blocks_released_by_actor_motion(
                                self.reducer.state,
                                actor_id,
                            )
                        ),
                        "movement_schema_version": (
                            WORLD_STEP_MOVEMENT_SCHEMA_VERSION
                        ),
                        "movement_result": movement_result,
                    }
                    movement_fact = self._commit(
                        tick=tick,
                        phase="fact",
                        kind="actor_moved",
                        actor_id=actor_id,
                        scope="world",
                        parents=[settlement_event_id],
                        payload=payload,
                        location_id=spec["to_location_id"],
                    )
                else:
                    movement_fact = self._commit(
                        tick=tick,
                        phase="fact",
                        kind="move_progressed",
                        actor_id=actor_id,
                        scope="world",
                        parents=[settlement_event_id],
                        payload={
                            "movement_schema_version": (
                                WORLD_STEP_MOVEMENT_SCHEMA_VERSION
                            ),
                            "actor_id": actor_id,
                            "movement_result": movement_result,
                            "operation_domain": "body_movement",
                        },
                        location_id=spec["from_location_id"],
                    )
                if spec.get("m7a_response_kind") == "flee":
                    self._publish_resident_threat_response(
                        actor_id=actor_id,
                        issuer_actor_id=spec["m7a_issuer_actor_id"],
                        intent_id=spec["m7a_intent_id"],
                        response_kind="flee",
                        source_fact_event_ids=[movement_fact["event_id"]],
                    )
                return False
            payload = {
                "actor_id": actor_id,
                "from_location_id": spec["from_location_id"],
                "to_location_id": spec["to_location_id"],
                "operation_domain": "body_movement",
            }
            if self._has_civilization_layer:
                payload["released_body_block_target_ids"] = body_blocks_released_by_actor_motion(
                    self.reducer.state, actor_id
                )
            movement_fact = self._commit(
                tick=tick,
                phase="fact",
                kind="actor_moved",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload=payload,
                location_id=spec["to_location_id"],
            )
            if spec.get("m7a_response_kind") == "flee":
                self._publish_resident_threat_response(
                    actor_id=actor_id,
                    issuer_actor_id=spec["m7a_issuer_actor_id"],
                    intent_id=spec["m7a_intent_id"],
                    response_kind="flee",
                    source_fact_event_ids=[movement_fact["event_id"]],
                )
        elif operation == "cancel_move":
            self._commit(
                tick=tick,
                phase="fact",
                kind="move_cancelled",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload={
                    "movement_schema_version": (
                        WORLD_STEP_MOVEMENT_SCHEMA_VERSION
                    ),
                    "actor_id": actor_id,
                    "before_pending_move": deepcopy(
                        spec["before_pending_move"]
                    ),
                    "reason": spec["reason"],
                    "operation_domain": spec["operation_domain"],
                },
                location_id=actor["location_id"],
            )
        elif operation == "emit_signal":
            payload = {
                "signal_id": spec["signal_id"],
                "sender_actor_id": actor_id,
                "recipient_actor_id": spec["target_actor_id"],
                "operation_domain": spec["operation_domain"],
                "physical_form": spec["physical_form"],
                "semantic_payload_sha256": spec["semantic_payload_sha256"],
                "trace_tokens": list(spec["trace_tokens"]),
                "source_identity_visible": spec["source_identity_visible"],
                "emitted_tick": spec["emitted_tick"],
                "expires_tick": spec["expires_tick"],
                "location_id": spec["origin_location_id"],
                "space_id": spec["origin_space_id"],
            }
            signal_fact = self._commit(
                tick=tick,
                phase="fact",
                kind="signal_emitted",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload=payload,
                location_id=actor["location_id"],
            )
            if spec.get("operation_domain", "").startswith("m7a_response_"):
                parsed = {
                    token.split("|", 1)[0]: token.split("|", 1)[1]
                    for token in spec["trace_tokens"]
                    if "|" in token
                }
                self._publish_resident_threat_response(
                    actor_id=actor_id,
                    issuer_actor_id=spec["target_actor_id"],
                    intent_id=parsed["intent"],
                    response_kind=parsed["response"],
                    source_fact_event_ids=[signal_fact["event_id"]],
                )
        return False

    def _transfer_resource(
        self,
        *,
        tick: int,
        actor_id: str,
        settlement_event_id: str,
        resource: str,
        source_account_id: str,
        destination_account_id: str,
        amount: int,
        operation_domain: str,
        location_id: str | None,
    ) -> dict[str, Any]:
        assert self.reducer.state is not None
        source = self.reducer.state["accounts"][source_account_id]
        destination = self.reducer.state["accounts"][destination_account_id]
        source_before = source["balances"].get(resource, 0)
        destination_before = destination["balances"].get(resource, 0)
        return self._commit(
            tick=tick,
            phase="fact",
            kind="resource_transferred",
            actor_id=actor_id,
            scope="world",
            parents=[settlement_event_id],
            payload={
                "resource": resource,
                "source_account_id": source_account_id,
                "destination_account_id": destination_account_id,
                "amount": amount,
                "source_before": source_before,
                "source_after": source_before - amount,
                "destination_before": destination_before,
                "destination_after": destination_before + amount,
                "operation_domain": operation_domain,
            },
            location_id=location_id,
        )

    def _update_body_after_turn(self, actor_id: str, tick: int, settlement_event_id: str, consumed: bool) -> None:
        assert self.reducer.state is not None
        actor = self.reducer.state["actors"][actor_id]
        if not actor["alive"]:
            return
        due = tick - actor["last_consumed_tick"] >= self.config["rules"]["consume_interval_ticks"]
        if consumed:
            before_tick = actor["last_consumed_tick"]
            self._commit(
                tick=tick,
                phase="fact",
                kind="body_state_changed",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload={
                    "actor_id": actor_id,
                    "field": "last_consumed_tick",
                    "before": before_tick,
                    "after": tick,
                    "reason": "food-consumption-settled",
                },
                location_id=actor["location_id"],
            )
            actor = self.reducer.state["actors"][actor_id]
            if actor["stress"] > 0:
                before = actor["stress"]
                self._commit(
                    tick=tick,
                    phase="fact",
                    kind="body_state_changed",
                    actor_id=actor_id,
                    scope="world",
                    parents=[settlement_event_id],
                    payload={
                        "actor_id": actor_id,
                        "field": "stress",
                        "before": before,
                        "after": max(0, before - 2),
                        "reason": "food-consumption-settled",
                    },
                    location_id=actor["location_id"],
                )
        elif due:
            before = actor["stress"]
            self._commit(
                tick=tick,
                phase="fact",
                kind="body_state_changed",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload={
                    "actor_id": actor_id,
                    "field": "stress",
                    "before": before,
                    "after": before + 1,
                    "reason": "consumption-window-unmet",
                },
                location_id=actor["location_id"],
            )

    def _last_actor_fact(self, actor_id: str) -> str:
        assert self.reducer.state is not None
        return self.reducer.state["last_fact_by_actor"].get(actor_id, self.root_event_id)

    def _last_account_fact(self, account_id: str) -> str:
        assert self.reducer.state is not None
        return self.reducer.state["last_fact_by_account"].get(account_id, self.root_event_id)

    # @section:controlled_external_ports - 受控观察与环境转移的外部接口
    def record_resident_body_injury(
        self,
        *,
        actor_id: str,
        magnitude_u64: int,
        direct_cause: str,
        cause_event_id: str,
    ) -> dict[str, Any]:
        """Record one explicit M3A injury exposure for the next body step."""

        if not self._resident_body_enabled:
            raise ContractViolation(
                "resident body injury port requires config-v5"
            )
        if (
            not isinstance(magnitude_u64, int)
            or isinstance(magnitude_u64, bool)
            or magnitude_u64 <= 0
        ):
            raise ContractViolation("resident body injury magnitude must be positive")
        if (
            not isinstance(direct_cause, str)
            or not direct_cause
            or direct_cause != direct_cause.strip()
        ):
            raise ContractViolation("resident body injury cause must be explicit")
        assert self.reducer.state is not None
        actor = self.reducer.state["actors"].get(actor_id)
        if actor is None or not actor["alive"]:
            raise ContractViolation("resident body injury subject must be alive")
        source = self.journal.get(cause_event_id)
        if source["scope"] != "world" or source["tick"] > self.current_tick:
            raise ContractViolation(
                "resident body injury cause must be an existing world event"
            )
        body = self.reducer.state["resident_body"]["actors"][actor_id]
        return self._commit(
            tick=self.current_tick,
            phase="environment",
            kind="resident_body_exposure_recorded",
            actor_id="system:environment",
            scope="world",
            parents=[cause_event_id],
            payload={
                "schema_version": RESIDENT_BODY_EXPOSURE_SCHEMA_VERSION,
                "subject_actor_id": actor_id,
                "exposure_kind": "injury",
                "magnitude_u64": magnitude_u64,
                "direct_cause": direct_cause,
                "pack_ref": deepcopy(body["pack_ref"]),
            },
            location_id=actor["location_id"],
        )

    def record_epistemic_observation(
        self,
        *,
        actor_id: str,
        observed_event_id: str,
        projection: Mapping[str, Any],
        belief_key: str,
        belief_value: Any,
        certainty_u64: int,
    ) -> dict[str, Any]:
        """Controlled sensor port used by E02; it cannot write world state."""

        assert self.reducer.state is not None
        actor = self.reducer.state["actors"].get(actor_id)
        if actor is None or not actor["alive"]:
            raise ContractViolation("epistemic observer must be a living actor")
        world_event = self.journal.get(observed_event_id)
        if world_event["scope"] != "world" or world_event["tick"] > self.current_tick:
            raise ContractViolation("epistemic sensor cannot observe hidden-scope or future events")
        tick = self.current_tick
        boundary = self._commit(
            tick=tick,
            phase="observe",
            kind="decision_boundary_opened",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[self.latest_time_event_id],
            payload={"decision_id": f"probe:{actor_id}:{tick}:{len(self.journal)}", "boundary_sequence_u64": 1},
            location_id=actor["location_id"],
        )
        observation = self._commit(
            tick=tick,
            phase="observe",
            kind="observation_recorded",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[boundary["event_id"], observed_event_id],
            payload={"observed_event_ids": [observed_event_id], "projection": deepcopy(dict(projection)), "perception_mode": "controlled-sensor"},
            location_id=actor["location_id"],
        )
        interpretation = self._commit(
            tick=tick,
            phase="interpret",
            kind="interpretation_formed",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=[observation["event_id"]],
            payload={"observation_event_id": observation["event_id"], "interpreted_value": deepcopy(belief_value), "uncertainty_u64": max(0, 10 - certainty_u64)},
            location_id=actor["location_id"],
        )
        previous = self.reducer.state["private"][actor_id]["beliefs"].get(belief_key)
        parents = [interpretation["event_id"]]
        if previous is not None:
            parents.append(previous["source_event_id"])
        belief = self._commit(
            tick=tick,
            phase="believe",
            kind="belief_updated",
            actor_id=actor_id,
            scope="private",
            owner_actor_id=actor_id,
            parents=parents,
            payload={
                "belief_key": belief_key,
                "value": deepcopy(belief_value),
                "certainty_u64": certainty_u64,
                "revises_event_id": None if previous is None else previous["source_event_id"],
            },
            location_id=actor["location_id"],
        )
        return {
            "observation_event_id": observation["event_id"],
            "interpretation_event_id": interpretation["event_id"],
            "belief_event_id": belief["event_id"],
            "revised_belief_event_id": None if previous is None else previous["source_event_id"],
        }

    def settle_environment_transfer(
        self,
        *,
        source_account_id: str,
        destination_account_id: str,
        resource: str,
        amount: int,
        condition: str = "declared-physical-relocation",
    ) -> dict[str, Any]:
        """Apply a recorded physical intervention through detect/try/settle/fact.

        Experiments use this narrow port for controlled stimuli. It is neither a
        state-edit escape hatch nor a narrative command: account existence,
        locality, inventory and settlement are checked by the normal reducer,
        and every resulting mutation remains in the causal journal.
        """

        assert self.reducer.state is not None
        if self.current_tick <= 0:
            raise ContractViolation("a physical intervention requires an advanced clock tick")
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            raise ContractViolation("environment transfer amount must be positive")
        accounts = self.reducer.state["accounts"]
        source = accounts.get(source_account_id)
        destination = accounts.get(destination_account_id)
        if source is None or destination is None:
            raise ContractViolation("environment transfer account is unknown")
        if resource not in self.config["resources"]:
            raise ContractViolation("environment transfer resource is unknown")
        if source["balances"].get(resource, 0) < amount:
            raise ContractViolation("environment transfer inventory is insufficient")
        if (
            source["location_id"] is not None
            and destination["location_id"] is not None
            and source["location_id"] != destination["location_id"]
        ):
            raise ContractViolation("environment transfer requires colocated accounts or a sink")
        source_context = _account_physical_context(self.reducer.state, source_account_id)
        destination_context = _account_physical_context(self.reducer.state, destination_account_id)
        if (
            source_context["kind"] != "sink"
            and destination_context["kind"] != "sink"
            and (
                source_context["location_id"] != destination_context["location_id"]
                or source_context["space_id"] != destination_context["space_id"]
            )
        ):
            raise ContractViolation(
                "environment transfer cannot cross a closed physical space boundary"
            )
        physical_path = (
            "local-material-to-sink"
            if destination_context["kind"] == "sink"
            else "sink-to-local-material"
            if source_context["kind"] == "sink"
            else "same-physical-context-relocation"
        )
        tick = self.current_tick
        location_id = source["location_id"] if source["location_id"] is not None else destination["location_id"]
        detected = self._commit(
            tick=tick,
            phase="environment",
            kind="environment_condition_detected",
            actor_id="system:environment",
            scope="audit",
            parents=[
                self.latest_time_event_id,
                self._last_account_fact(source_account_id),
                self._last_account_fact(destination_account_id),
            ],
            payload={
                "condition": condition,
                "resource": resource,
                "source_account_id": source_account_id,
                "destination_account_id": destination_account_id,
                "source_context": source_context,
                "destination_context": destination_context,
                "physical_path": physical_path,
            },
            location_id=location_id,
        )
        attempted = self._commit(
            tick=tick,
            phase="environment",
            kind="environment_attempted",
            actor_id="system:environment",
            scope="world",
            parents=[detected["event_id"]],
            payload={
                "condition_event_id": detected["event_id"],
                "resource": resource,
                "source_account_id": source_account_id,
                "destination_account_id": destination_account_id,
                "amount": amount,
                "source_context": source_context,
                "destination_context": destination_context,
                "physical_path": physical_path,
            },
            location_id=location_id,
        )
        settled = self._commit(
            tick=tick,
            phase="environment",
            kind="environment_settled",
            actor_id="system:environment",
            scope="world",
            parents=[attempted["event_id"]],
            payload={
                "status": "COMPLETED",
                "operation_domain": "controlled_physical_stimulus",
                "condition": condition,
                "reason": condition,
                "physical_commitment": {
                    "resource": resource,
                    "source_account_id": source_account_id,
                    "destination_account_id": destination_account_id,
                    "amount": amount,
                    "source_context": source_context,
                    "destination_context": destination_context,
                    "physical_path": physical_path,
                },
            },
            location_id=location_id,
        )
        fact = self._transfer_resource(
            tick=tick,
            actor_id="system:environment",
            settlement_event_id=settled["event_id"],
            resource=resource,
            source_account_id=source_account_id,
            destination_account_id=destination_account_id,
            amount=amount,
            operation_domain="controlled_physical_stimulus",
            location_id=location_id,
        )
        return {
            "condition_event_id": detected["event_id"],
            "attempt_event_id": attempted["event_id"],
            "settlement_event_id": settled["event_id"],
            "fact_event_id": fact["event_id"],
        }
