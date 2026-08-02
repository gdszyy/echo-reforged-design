"""Deterministic tick runtime for the evidence-first text society ecosystem."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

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
from .errors import ContractViolation
from .intent import (
    IntentDriver,
    copy_validated_directive,
    validate_intent_driver_identity,
)
from .journal import EventJournal
from .memory import SourceMemoryAdapter
from .model import (
    WORLD_STEP_CONFIG_SCHEMA_VERSION,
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
    ) -> None:
        self.config = clone_config(config)
        self.journal = journal
        self.reducer = reducer
        self.root_event_id = root_event_id
        self.latest_time_event_id = latest_time_event_id
        self.memory = SourceMemoryAdapter()
        self.snapshots = [] if snapshots is None else deepcopy(snapshots)
        self.intent_driver = intent_driver
        self._private_event_hashes: dict[str, list[str]] = {
            actor_id: [] for actor_id in self.reducer.state["actors"]  # type: ignore[index]
        }
        for event in self.journal.export():
            if event["scope"] == "private":
                self._private_event_hashes.setdefault(event["owner_actor_id"], []).append(event["event_hash"])
        self._has_civilization_layer = "civilization" in self.config
        self._world_step_enabled = (
            self.config.get("schema_version") == WORLD_STEP_CONFIG_SCHEMA_VERSION
            and self.config.get("runtime_mode") == WORLD_STEP_RUNTIME_MODE
        )
        if self.intent_driver is not None and not self._world_step_enabled:
            raise ContractViolation(
                "scripted intent drivers are available only in config-v3 World Step mode"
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
    ) -> "EcosystemEngine":
        supplied = default_config() if config is None else clone_config(config)
        validate_config(supplied)
        journal = EventJournal(cycle_ticks=supplied["cycle_ticks"])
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
        )
        if engine._has_civilization_layer:
            runtime = (
                engine.civilization
                if isinstance(engine.civilization, CivilizationRuntime)
                else CivilizationRuntime(engine)
            )
            runtime.bootstrap_initial_facts()
        engine.capture_snapshot()
        return engine

    @classmethod
    def from_events(
        cls,
        config: Mapping[str, Any],
        events: Iterable[Mapping[str, Any]],
        *,
        intent_driver: IntentDriver | None = None,
    ) -> "EcosystemEngine":
        supplied = clone_config(config)
        validate_config(supplied)
        journal = EventJournal.replay(events, cycle_ticks=supplied["cycle_ticks"])
        reducer = StateReducer.replay(journal.export())
        root = journal.export()[0]
        if root["payload"] != build_initial_payload(supplied):
            raise ContractViolation("restored world root does not exactly match the supplied config")
        time_events = [event for event in journal.export() if event["kind"] == "time_advanced"]
        latest_time = root if not time_events else time_events[-1]
        engine = cls(
            config=supplied,
            journal=journal,
            reducer=reducer,
            root_event_id=root["event_id"],
            latest_time_event_id=latest_time["event_id"],
            intent_driver=intent_driver,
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
        if not isinstance(ticks, int) or isinstance(ticks, bool) or ticks < 0:
            raise ContractViolation("ticks must be a non-negative integer")
        if not isinstance(snapshot_interval, int) or isinstance(snapshot_interval, bool) or snapshot_interval <= 0:
            raise ContractViolation("snapshot_interval must be positive")
        if ticks and self._world_step_enabled:
            self._validate_intent_driver_binding()
        for tick in range(self.current_tick + 1, self.current_tick + ticks + 1):
            if self._world_step_enabled:
                self._advance_world_step_one(tick)
            else:
                self._advance_one(tick)
            if tick % snapshot_interval == 0:
                self.capture_snapshot()
        if ticks and (not self.snapshots or self.snapshots[-1]["tick"] != self.current_tick):
            self.capture_snapshot()
        return self.state

    def _validate_intent_driver_binding(self) -> None:
        """Validate the config-bound driver before the first advance write."""

        metadata = self.config["game_read"]
        expected_driver_id = metadata["scripted_intent_driver_id"]
        expected_script_sha256 = metadata["intent_script_sha256"]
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
        self._run_lifecycle(tick, time_event["event_id"])
        self._run_environment_loss(tick, time_event["event_id"])
        living = sorted(actor_id for actor_id, actor in self.reducer.state["actors"].items() if actor["alive"])  # type: ignore[index]
        if living:
            actor_id = living[(tick - 1) % len(living)]
            self._actor_turn(actor_id, tick, time_event["event_id"])

    def _public_world_projection(self) -> dict[str, Any]:
        """Return the physical/public state protected by the prepare barrier."""

        projection = self.reducer.snapshot()
        for private_or_chain_field in (
            "private",
            "journal_head_event_id",
            "journal_head_hash",
        ):
            projection.pop(private_or_chain_field, None)
        return projection

    def _public_world_hash(self) -> str:
        return sha256_json(self._public_world_projection())

    # @section:world_step_barrier_pipeline - 同步世界步的冻结快照、统一仲裁、结算与事实发布
    def _advance_world_step_one(self, tick: int) -> None:
        """Advance one opt-in World Step through explicit global barriers."""

        if not self._world_step_enabled:
            raise ContractViolation(
                "World Step execution requires config-v3 world_step_v1"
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
        self._run_lifecycle(tick, time_event["event_id"])
        self._run_environment_loss(tick, time_event["event_id"])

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

        for actor_id in eligible_actor_ids:
            self._publish_world_step_body_effects(
                actor_id=actor_id,
                tick=tick,
                time_event_id=time_event["event_id"],
                consumed=consumed_by_actor.get(actor_id, False),
            )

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
            parents=[settled["event_id"]],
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
            if operation == "transfer_resource":
                add(
                    ConflictClaim(
                        conflict_key=f"actor-context:{spec['target_actor_id']}",
                        mode="exclusive",
                        amount_u64=1,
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
            if self._world_step_enabled and operation == "pick_up_object":
                destination_actor_id = prepared.actor_id
                destination_actor = self.reducer.state["actors"][
                    destination_actor_id
                ]
                set_capacity(
                    f"actor-carry-capacity:{destination_actor_id}",
                    max(
                        0,
                        destination_actor["carry_capacity_u64"]
                        - carried_mass(
                            self.reducer.state,
                            destination_actor_id,
                        ),
                    ),
                )
                continue
            if operation not in {
                "consume_resource",
                "take_resource",
                "transfer_resource",
            }:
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
                        destination_actor["carry_capacity_u64"]
                        - carried_mass(
                            self.reducer.state,
                            destination_actor_id,
                        ),
                    ),
                )
        return dict(sorted(capacities.items()))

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
            requested_work = min(
                MAX_U64,
                actor["mobility_u64"]
                * self.config["rules"]["mobility_work_unit_u64"],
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
            "own_stress": actor["stress"],
            "nearby_dependents_without_food": nearby_dependents,
            "current_signal": current_signal,
        }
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
            capacity_available = (
                account["balances"]["ore"] < actor["carry_capacity_u64"]
                if not self._has_civilization_layer
                else carried_mass(self.reducer.state, actor_id) + 1 <= actor["carry_capacity_u64"]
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
        if operation in {"consume_resource", "take_resource", "transfer_resource"}:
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
                if carried_mass(self.reducer.state, destination_actor_id) + additional > destination_actor["carry_capacity_u64"]:
                    return False, "destination-body-capacity-insufficient"
            if operation == "transfer_resource":
                target = self.reducer.state["actors"].get(spec["target_actor_id"])
                if target is None or not target["alive"] or not _same_physical_context(actor, target):
                    return False, "target-not-reachable"
            if source["account_kind"] in {"location", "environment"} and actor.get("space_id") is not None:
                return False, "source-outside-enclosed-space"
            if source["account_kind"] == "actor" and source["owner_id"] != actor_id:
                source_actor = self.reducer.state["actors"].get(source["owner_id"])
                if source_actor is None or not _same_physical_context(actor, source_actor):
                    return False, "source-actor-not-reachable"
            if source["location_id"] not in {None, actor["location_id"]}:
                return False, "source-not-reachable"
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
                > actor["carry_capacity_u64"]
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
                requested_work = min(
                    MAX_U64,
                    actor["mobility_u64"]
                    * self.config["rules"]["mobility_work_unit_u64"],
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
        if operation in {"consume_resource", "take_resource", "transfer_resource"}:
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
                    self._commit(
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
                    self._commit(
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
            self._commit(
                tick=tick,
                phase="fact",
                kind="actor_moved",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload=payload,
                location_id=spec["to_location_id"],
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
            self._commit(
                tick=tick,
                phase="fact",
                kind="signal_emitted",
                actor_id=actor_id,
                scope="world",
                parents=[settlement_event_id],
                payload=payload,
                location_id=actor["location_id"],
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
