"""Pure integer movement computation for the opt-in world-step runtime.

This module deliberately does not know about actors, reducers, journals, or
events.  It validates one adjacent-edge movement commitment and returns the
proposed next values for a later settlement layer to apply atomically.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from .canonical import sha256_json


MAX_U64 = (1 << 64) - 1
MAX_WORLD_STEP = (1 << 63) - 1
WORLD_STEP_MOVEMENT_SCHEMA_VERSION = "mcsk-world-step-movement-v1"


def directed_edge_id(from_scene_id: str, to_scene_id: str) -> str:
    """Return the deterministic identity of one directed adjacent edge."""

    source = _require_identifier(from_scene_id, "from_scene_id")
    target = _require_identifier(to_scene_id, "to_scene_id")
    if source == target:
        raise MovementValidationError("directed edge must connect two different scenes")
    return (
        "edge-v1:"
        + sha256_json(
            {
                "from_scene_id": source,
                "to_scene_id": target,
            }
        )
    )


class MovementValidationError(ValueError):
    """Raised when a movement request or pending commitment is inconsistent."""


def _require_identifier(value: object, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise MovementValidationError(f"{field} must be a non-empty string")
    return value


def _require_u64(value: object, field: str, *, positive: bool = False) -> int:
    # bool is an int subclass, but accepting it would make serialized work
    # units ambiguous.
    if isinstance(value, bool) or not isinstance(value, int):
        raise MovementValidationError(f"{field} must be an integer")
    minimum = 1 if positive else 0
    if value < minimum or value > MAX_U64:
        qualifier = "positive " if positive else "non-negative "
        raise MovementValidationError(f"{field} must be a {qualifier}u64")
    return value


def _require_world_step(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise MovementValidationError(f"{field} must be an integer")
    if value < 0 or value > MAX_WORLD_STEP:
        raise MovementValidationError(
            f"{field} must be between 0 and {MAX_WORLD_STEP}"
        )
    return value


@dataclass(frozen=True)
class PendingMove:
    """An unfinished commitment to one adjacent scene edge."""

    edge_id: str
    from_scene_id: str
    to_scene_id: str
    progress_work_u64: int
    required_work_u64: int
    started_at_world_step: int
    last_progress_world_step: int

    def __post_init__(self) -> None:
        _require_identifier(self.edge_id, "pending_move.edge_id")
        from_scene_id = _require_identifier(
            self.from_scene_id, "pending_move.from_scene_id"
        )
        to_scene_id = _require_identifier(
            self.to_scene_id, "pending_move.to_scene_id"
        )
        if from_scene_id == to_scene_id:
            raise MovementValidationError(
                "pending_move must connect two different scenes"
            )

        progress = _require_u64(
            self.progress_work_u64, "pending_move.progress_work_u64"
        )
        required = _require_u64(
            self.required_work_u64,
            "pending_move.required_work_u64",
            positive=True,
        )
        if progress >= required:
            raise MovementValidationError(
                "pending_move progress must be below required work"
            )

        started = _require_world_step(
            self.started_at_world_step, "pending_move.started_at_world_step"
        )
        last_progress = _require_world_step(
            self.last_progress_world_step,
            "pending_move.last_progress_world_step",
        )
        if last_progress < started:
            raise MovementValidationError(
                "pending_move last progress step cannot precede its start"
            )

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "PendingMove":
        """Construct from the required state fields without retaining aliases."""

        if not isinstance(value, Mapping):
            raise MovementValidationError(
                "pending_move must be a PendingMove or mapping"
            )
        required_fields = {
            "edge_id",
            "from_scene_id",
            "to_scene_id",
            "progress_work_u64",
            "required_work_u64",
            "started_at_world_step",
            "last_progress_world_step",
        }
        missing = sorted(required_fields - set(value))
        if missing:
            raise MovementValidationError(
                f"pending_move is missing fields: {', '.join(missing)}"
            )
        return cls(**{field: value[field] for field in required_fields})

    def to_dict(self) -> dict[str, str | int]:
        """Return a JSON-serializable state value."""

        return {
            "edge_id": self.edge_id,
            "from_scene_id": self.from_scene_id,
            "to_scene_id": self.to_scene_id,
            "progress_work_u64": self.progress_work_u64,
            "required_work_u64": self.required_work_u64,
            "started_at_world_step": self.started_at_world_step,
            "last_progress_world_step": self.last_progress_world_step,
        }


@dataclass(frozen=True)
class MoveProgressResult:
    """Serializable proposal produced for one actor in one world step."""

    status: str
    edge_id: str
    from_scene_id: str
    to_scene_id: str
    required_work_u64: int
    previous_progress_work_u64: int
    requested_work_u64: int
    applied_work_u64: int
    discarded_work_u64: int
    next_progress_work_u64: int
    remaining_work_u64: int
    completed: bool
    next_current_scene_id: str
    next_pending_move: PendingMove | None

    def to_dict(self) -> dict[str, Any]:
        """Return primitives only, suitable for strict JSON serialization."""

        return {
            "status": self.status,
            "edge_id": self.edge_id,
            "from_scene_id": self.from_scene_id,
            "to_scene_id": self.to_scene_id,
            "required_work_u64": self.required_work_u64,
            "previous_progress_work_u64": self.previous_progress_work_u64,
            "requested_work_u64": self.requested_work_u64,
            "applied_work_u64": self.applied_work_u64,
            "discarded_work_u64": self.discarded_work_u64,
            "next_progress_work_u64": self.next_progress_work_u64,
            "remaining_work_u64": self.remaining_work_u64,
            "completed": self.completed,
            "next_current_scene_id": self.next_current_scene_id,
            "next_pending_move": (
                None
                if self.next_pending_move is None
                else self.next_pending_move.to_dict()
            ),
        }


def _coerce_pending_move(
    value: PendingMove | Mapping[str, Any] | None,
) -> PendingMove | None:
    if value is None or isinstance(value, PendingMove):
        return value
    return PendingMove.from_mapping(value)


def _validated_neighbors(values: Iterable[str]) -> frozenset[str]:
    if isinstance(values, (str, bytes)) or not isinstance(values, Iterable):
        raise MovementValidationError(
            "adjacent_scene_ids must be an iterable of scene identifiers"
        )
    neighbors: set[str] = set()
    for value in values:
        neighbors.add(_require_identifier(value, "adjacent_scene_ids item"))
    return frozenset(neighbors)


def compute_move_progress(
    *,
    current_scene_id: str,
    to_scene_id: str,
    edge_id: str,
    required_work: int,
    effective_mobility: int,
    adjacent_scene_ids: Iterable[str],
    world_step: int,
    pending_move: PendingMove | Mapping[str, Any] | None = None,
) -> MoveProgressResult:
    """Compute one step of work toward one adjacent scene.

    A zero-work first request creates a ``proposed`` commitment.  Zero work on
    an existing commitment leaves that commitment byte-for-byte unchanged.
    Finishing an edge changes only the proposed ``next_current_scene_id`` and
    clears the proposed pending value; callers remain responsible for atomic
    state/event settlement.
    """

    source = _require_identifier(current_scene_id, "current_scene_id")
    target = _require_identifier(to_scene_id, "to_scene_id")
    edge = _require_identifier(edge_id, "edge_id")
    required = _require_u64(required_work, "required_work", positive=True)
    requested = _require_u64(effective_mobility, "effective_mobility")
    step = _require_world_step(world_step, "world_step")
    if source == target:
        raise MovementValidationError(
            "movement target must differ from current scene"
        )

    neighbors = _validated_neighbors(adjacent_scene_ids)
    if target not in neighbors:
        raise MovementValidationError(
            f"scene {target!r} is not adjacent to {source!r}"
        )

    existing = _coerce_pending_move(pending_move)
    if existing is not None:
        if existing.from_scene_id != source:
            raise MovementValidationError(
                "pending_move origin differs from current scene"
            )
        if existing.to_scene_id != target:
            raise MovementValidationError(
                "an unfinished movement cannot silently change target"
            )
        if existing.edge_id != edge:
            raise MovementValidationError(
                "an unfinished movement cannot silently change edge"
            )
        if existing.required_work_u64 != required:
            raise MovementValidationError(
                "an unfinished movement cannot silently change required work"
            )
        if existing.started_at_world_step > step:
            raise MovementValidationError(
                "pending_move cannot start after the requested world step"
            )
        if existing.last_progress_world_step > step:
            raise MovementValidationError(
                "pending_move cannot contain progress from a future world step"
            )
        if requested > 0 and step <= existing.last_progress_world_step:
            raise MovementValidationError(
                "movement work cannot be applied twice in one world step"
            )
        previous = existing.progress_work_u64
        started_at = existing.started_at_world_step
    else:
        previous = 0
        started_at = step

    remaining = required - previous
    applied = min(requested, remaining)
    discarded = requested - applied
    next_progress = previous + applied
    remaining_after = required - next_progress
    completed = next_progress == required

    if completed:
        status = "completed"
        next_pending = None
        next_scene = target
    elif existing is None:
        status = "proposed" if applied == 0 else "progressed"
        next_pending = PendingMove(
            edge_id=edge,
            from_scene_id=source,
            to_scene_id=target,
            progress_work_u64=next_progress,
            required_work_u64=required,
            started_at_world_step=started_at,
            # For a zero-work proposal this records the step at which the
            # commitment was established, not a claim of positive distance.
            last_progress_world_step=step,
        )
        next_scene = source
    elif applied == 0:
        status = "unchanged"
        # Return a fresh value even though the source dataclass is immutable.
        # That keeps the pure boundary safe if callers later adopt a mutable
        # state representation.
        next_pending = PendingMove.from_mapping(existing.to_dict())
        next_scene = source
    else:
        status = "progressed"
        next_pending = PendingMove(
            edge_id=edge,
            from_scene_id=source,
            to_scene_id=target,
            progress_work_u64=next_progress,
            required_work_u64=required,
            started_at_world_step=started_at,
            last_progress_world_step=step,
        )
        next_scene = source

    return MoveProgressResult(
        status=status,
        edge_id=edge,
        from_scene_id=source,
        to_scene_id=target,
        required_work_u64=required,
        previous_progress_work_u64=previous,
        requested_work_u64=requested,
        applied_work_u64=applied,
        discarded_work_u64=discarded,
        next_progress_work_u64=next_progress,
        remaining_work_u64=remaining_after,
        completed=completed,
        next_current_scene_id=next_scene,
        next_pending_move=next_pending,
    )
