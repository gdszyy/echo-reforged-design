"""Pure contracts for the opt-in World Step scheduler.

This module deliberately does not import or mutate the engine, reducer, or
journal.  It establishes only the immutable preparation boundary and the
deterministic claim ranking needed by a later scheduler integration.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from .canonical import canonical_json_bytes, keyed_u64, sha256_json
from .errors import ContractViolation


MAX_U64 = (1 << 64) - 1
MAX_WORLD_STEP = (1 << 63) - 1
ConflictMode = Literal["exclusive", "capacity"]
CONFLICT_RANK_NAMESPACE = "world-step-conflict-rank-v1"
WORLD_STEP_CONTEXT_SCHEMA = "mcsk-world-step-context-v1"


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _require_u64(value: Any, label: str, *, positive: bool = False) -> int:
    _require(
        isinstance(value, int) and not isinstance(value, bool),
        f"{label} must be an integer",
    )
    _require(0 <= value <= MAX_U64, f"{label} must be an unsigned 64-bit integer")
    if positive:
        _require(value > 0, f"{label} must be positive")
    return value


def _require_world_counter(value: Any, label: str) -> int:
    _require(
        isinstance(value, int) and not isinstance(value, bool),
        f"{label} must be an integer",
    )
    _require(
        0 <= value <= MAX_WORLD_STEP,
        f"{label} must be between zero and the signed 63-bit journal limit",
    )
    return value


def _require_identifier(value: Any, label: str) -> str:
    _require(isinstance(value, str), f"{label} must be a string")
    _require(bool(value), f"{label} must not be empty")
    _require(value == value.strip(), f"{label} must not contain outer whitespace")
    return value


def _require_sha256(value: Any, label: str) -> str:
    _require_identifier(value, label)
    _require(
        len(value) == 64
        and value == value.lower()
        and all(character in "0123456789abcdef" for character in value),
        f"{label} must be a canonical lowercase SHA-256 hex digest",
    )
    return value


class _FrozenDict(dict[str, Any]):
    """JSON-serializable dict whose content cannot change after construction."""

    __slots__ = ()

    @staticmethod
    def _immutable(*_args: Any, **_kwargs: Any) -> None:
        raise TypeError("frozen JSON data cannot be mutated")

    __setitem__ = _immutable
    __delitem__ = _immutable
    clear = _immutable
    pop = _immutable
    popitem = _immutable
    setdefault = _immutable
    update = _immutable
    __ior__ = _immutable

    def __deepcopy__(self, _memo: dict[int, Any]) -> _FrozenDict:
        return self


def _freeze_json(
    value: Any,
    label: str,
    active_container_ids: set[int] | None = None,
) -> Any:
    active = set() if active_container_ids is None else active_container_ids
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, int):
        _require_u64(value, label)
        return value
    if isinstance(value, float):
        raise ContractViolation(f"{label} must not contain floating-point numbers")
    if isinstance(value, Mapping):
        marker = id(value)
        _require(marker not in active, f"{label} must not contain cycles")
        _require(
            all(isinstance(key, str) for key in value),
            f"{label} keys must be strings",
        )
        active.add(marker)
        try:
            return _FrozenDict(
                {
                    key: _freeze_json(value[key], f"{label}.{key}", active)
                    for key in sorted(value)
                }
            )
        finally:
            active.remove(marker)
    if isinstance(value, (list, tuple)):
        marker = id(value)
        _require(marker not in active, f"{label} must not contain cycles")
        active.add(marker)
        try:
            return tuple(
                _freeze_json(item, f"{label}[{index}]", active)
                for index, item in enumerate(value)
            )
        finally:
            active.remove(marker)
    raise ContractViolation(
        f"{label} must contain only canonical JSON values with integer numbers"
    )


def _copy_json_object(value: Any, label: str) -> Mapping[str, Any]:
    _require(isinstance(value, Mapping), f"{label} must be a mapping")
    frozen = _freeze_json(value, label)
    try:
        canonical_json_bytes(frozen)
    except (TypeError, ValueError) as exc:
        raise ContractViolation(f"{label} must be canonical JSON data") from exc
    return frozen


@dataclass(frozen=True)
class WorldStepContext:
    """Frozen public-world boundary shared by every prepared action in a step."""

    world_step: int
    source_tick: int
    world_snapshot_hash: str
    eligible_actor_ids: tuple[str, ...]
    time_event_id: str

    def __post_init__(self) -> None:
        _require_world_counter(self.world_step, "world_step")
        _require_world_counter(self.source_tick, "source_tick")
        _require_sha256(self.world_snapshot_hash, "world_snapshot_hash")
        _require(
            isinstance(self.eligible_actor_ids, Sequence)
            and not isinstance(self.eligible_actor_ids, (str, bytes, bytearray)),
            "eligible_actor_ids must be a sequence",
        )
        actor_ids = tuple(
            _require_identifier(actor_id, "eligible actor ID")
            for actor_id in self.eligible_actor_ids
        )
        _require(
            len(actor_ids) == len(set(actor_ids)),
            "eligible_actor_ids must not contain duplicates",
        )
        object.__setattr__(self, "eligible_actor_ids", tuple(sorted(actor_ids)))
        _require_identifier(self.time_event_id, "time_event_id")

    @property
    def commitment_sha256(self) -> str:
        """Hash every field that defines this preparation boundary."""

        return sha256_json(
            {
                "schema_version": WORLD_STEP_CONTEXT_SCHEMA,
                "world_step": self.world_step,
                "source_tick": self.source_tick,
                "world_snapshot_hash": self.world_snapshot_hash,
                "eligible_actor_ids": list(self.eligible_actor_ids),
                "time_event_id": self.time_event_id,
            }
        )


@dataclass(frozen=True)
class ConflictClaim:
    """One deterministic claim against an exclusive or capacity resource."""

    conflict_key: str
    mode: ConflictMode
    amount_u64: int

    def __post_init__(self) -> None:
        _require_identifier(self.conflict_key, "conflict_key")
        _require(
            isinstance(self.mode, str) and self.mode in {"exclusive", "capacity"},
            "conflict claim mode must be 'exclusive' or 'capacity'",
        )
        _require_u64(self.amount_u64, "amount_u64", positive=True)
        if self.mode == "exclusive":
            _require(
                self.amount_u64 == 1,
                "exclusive conflict claims must request exactly one unit",
            )


@dataclass(frozen=True)
class PreparedAction:
    """An actor-private decision prepared against one full World Step context."""

    actor_id: str
    decision_id: str
    source_snapshot_hash: str
    source_world_step: int
    source_time_event_id: str
    source_context_commitment_sha256: str
    candidate_signature: str
    physical_commitment: Mapping[str, Any]
    conflict_claims: tuple[ConflictClaim, ...]

    def __post_init__(self) -> None:
        _require_identifier(self.actor_id, "actor_id")
        _require_identifier(self.decision_id, "decision_id")
        _require_sha256(self.source_snapshot_hash, "source_snapshot_hash")
        _require_world_counter(self.source_world_step, "source_world_step")
        _require_identifier(self.source_time_event_id, "source_time_event_id")
        _require_sha256(
            self.source_context_commitment_sha256,
            "source_context_commitment_sha256",
        )
        _require_identifier(self.candidate_signature, "candidate_signature")
        object.__setattr__(
            self,
            "physical_commitment",
            _copy_json_object(self.physical_commitment, "physical_commitment"),
        )
        _require(
            isinstance(self.conflict_claims, Sequence)
            and not isinstance(self.conflict_claims, (str, bytes, bytearray)),
            "conflict_claims must be a sequence",
        )
        claims = tuple(self.conflict_claims)
        _require(
            all(isinstance(claim, ConflictClaim) for claim in claims),
            "conflict_claims must contain only ConflictClaim values",
        )
        keys = [claim.conflict_key for claim in claims]
        _require(
            len(keys) == len(set(keys)),
            "one prepared action cannot claim the same conflict_key twice",
        )
        object.__setattr__(
            self,
            "conflict_claims",
            tuple(
                sorted(
                    claims,
                    key=lambda claim: (
                        claim.conflict_key,
                        claim.mode,
                        claim.amount_u64,
                    ),
                )
            ),
        )

    @classmethod
    def from_context(
        cls,
        context: WorldStepContext,
        *,
        actor_id: str,
        decision_id: str,
        candidate_signature: str,
        physical_commitment: Mapping[str, Any],
        conflict_claims: Sequence[ConflictClaim] = (),
    ) -> PreparedAction:
        """Bind an action to every field of one validated World Step context."""

        _require(
            isinstance(context, WorldStepContext),
            "context must be WorldStepContext",
        )
        _require_identifier(actor_id, "actor_id")
        _require(
            actor_id in context.eligible_actor_ids,
            "prepared action actor must be eligible in its source context",
        )
        return cls(
            actor_id=actor_id,
            decision_id=decision_id,
            source_snapshot_hash=context.world_snapshot_hash,
            source_world_step=context.world_step,
            source_time_event_id=context.time_event_id,
            source_context_commitment_sha256=context.commitment_sha256,
            candidate_signature=candidate_signature,
            physical_commitment=physical_commitment,
            conflict_claims=tuple(conflict_claims),
        )


def conflict_rank(
    seed: int,
    world_step: int,
    conflict_key: str,
    actor_id: str,
) -> int:
    """Return the declared order-independent rank for one actor and claim."""

    _require_u64(seed, "seed")
    _require_world_counter(world_step, "world_step")
    _require_identifier(conflict_key, "conflict_key")
    _require_identifier(actor_id, "actor_id")
    return keyed_u64(
        seed,
        CONFLICT_RANK_NAMESPACE,
        world_step,
        conflict_key,
        actor_id,
    )


def _validated_capacities(
    capacities: Mapping[str, int] | None,
    required_keys: set[str],
) -> dict[str, int]:
    if capacities is None:
        supplied: dict[str, int] = {}
    else:
        _require(isinstance(capacities, Mapping), "capacities must be a mapping")
        supplied = dict(capacities)
    _require(
        all(isinstance(key, str) for key in supplied),
        "capacity conflict keys must be strings",
    )
    validated = {
        _require_identifier(key, "capacity conflict key"): _require_u64(
            value,
            f"capacity for {key}",
        )
        for key, value in supplied.items()
    }
    missing = sorted(required_keys - set(validated))
    _require(not missing, f"missing capacity for conflict keys: {missing}")
    return validated


def rank_claims(
    context: WorldStepContext,
    prepared_actions: Sequence[PreparedAction],
    seed: int,
    capacities: Mapping[str, int] | None = None,
) -> tuple[PreparedAction, ...]:
    """Rank claims and return actions whose every claim fits its allocation.

    Each conflict key is resolved independently.  Exclusive claims have an
    implicit capacity of one.  Capacity claims use the explicitly supplied
    capacity for their key.  Claimants are ranked only from stable declared
    inputs; input actor order is never consulted.  The returned actions are
    sorted by actor ID solely to stabilize later event publication order.

    This is intentionally not named ``resolve_conflicts``: R1 does not evaluate
    physical preconditions or settle world facts, so the result is only a
    deterministic admission calculation for the later settlement phase.
    """

    _require(isinstance(context, WorldStepContext), "context must be WorldStepContext")
    _require_u64(seed, "seed")
    _require(
        isinstance(prepared_actions, Sequence)
        and not isinstance(prepared_actions, (str, bytes, bytearray)),
        "prepared_actions must be a sequence",
    )
    actions = tuple(prepared_actions)
    _require(
        all(isinstance(action, PreparedAction) for action in actions),
        "prepared_actions must contain only PreparedAction values",
    )

    actor_ids = [action.actor_id for action in actions]
    _require(
        len(actor_ids) == len(set(actor_ids)),
        "prepared_actions must not contain duplicate actor actions",
    )
    _require(
        set(actor_ids) == set(context.eligible_actor_ids),
        "prepared_actions must cover exactly the eligible actors",
    )
    decision_ids = [action.decision_id for action in actions]
    _require(
        len(decision_ids) == len(set(decision_ids)),
        "prepared_actions must not contain duplicate decision IDs",
    )
    _require(
        all(
            action.source_snapshot_hash == context.world_snapshot_hash
            and action.source_world_step == context.world_step
            and action.source_time_event_id == context.time_event_id
            and action.source_context_commitment_sha256
            == context.commitment_sha256
            for action in actions
        ),
        "all prepared actions must reference the complete World Step context",
    )

    claims_by_key: dict[str, list[tuple[PreparedAction, ConflictClaim]]] = {}
    for action in actions:
        for claim in action.conflict_claims:
            claims_by_key.setdefault(claim.conflict_key, []).append((action, claim))

    modes_by_key = {
        conflict_key: {claim.mode for _, claim in claimants}
        for conflict_key, claimants in claims_by_key.items()
    }
    inconsistent = sorted(
        conflict_key
        for conflict_key, modes in modes_by_key.items()
        if len(modes) != 1
    )
    _require(
        not inconsistent,
        f"conflict keys cannot mix claim modes: {inconsistent}",
    )

    capacity_keys = {
        conflict_key
        for conflict_key, modes in modes_by_key.items()
        if modes == {"capacity"}
    }
    validated_capacities = _validated_capacities(capacities, capacity_keys)

    admitted_by_key: dict[str, set[str]] = {}
    for conflict_key in sorted(claims_by_key):
        claimants = claims_by_key[conflict_key]
        mode = claimants[0][1].mode
        available = 1 if mode == "exclusive" else validated_capacities[conflict_key]
        admitted: set[str] = set()
        ranked = sorted(
            claimants,
            key=lambda item: (
                conflict_rank(
                    seed,
                    context.world_step,
                    conflict_key,
                    item[0].actor_id,
                ),
                item[0].actor_id,
            ),
        )
        for action, claim in ranked:
            if claim.amount_u64 <= available:
                admitted.add(action.actor_id)
                available -= claim.amount_u64
        admitted_by_key[conflict_key] = admitted

    winners = [
        action
        for action in actions
        if all(
            action.actor_id in admitted_by_key[claim.conflict_key]
            for claim in action.conflict_claims
        )
    ]
    return tuple(sorted(winners, key=lambda action: action.actor_id))


def rank_conflict_claimants(
    context: WorldStepContext,
    prepared_actions: Sequence[PreparedAction],
    seed: int,
    capacities: Mapping[str, int] | None = None,
) -> tuple[PreparedAction, ...]:
    """Explicit spelling for the R1 claim-ranking phase."""

    return rank_claims(context, prepared_actions, seed, capacities)
