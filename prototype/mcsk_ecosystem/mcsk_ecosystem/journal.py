"""Append-only, hash-chained EventJournal with causal and privacy validation."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Iterable, Mapping

from .canonical import canonical_json_bytes, sha256_bytes, sha256_json
from .contracts import (
    EVENT_SCHEMA_VERSION_V1,
    EVENT_SCHEMA_VERSIONS,
    PRIVATE_KINDS,
    RESIDENT_ACTION_EVENT_SCHEMA_VERSION,
    ROOT_KINDS,
    WORLD_MUTATION_KINDS,
    expected_event_evidence_type,
    expected_primary_action_fact_kind,
    validate_direct_parent_kinds,
    validate_event_semantics,
    validate_event_shape,
)
from .errors import ContractViolation, ReplayViolation
from .resident_body import RESIDENT_BODY_EVENT_SCHEMA_VERSION
from .resident_ecology import RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION
from .resident_agency import RESIDENT_AGENCY_EVENT_SCHEMA_VERSION
from .resident_adult import RESIDENT_ADULT_EVENT_SCHEMA_VERSION
from .resident_learning import RESIDENT_LEARNING_EVENT_SCHEMA_VERSION
from .resident_relation import RESIDENT_RELATION_EVENT_SCHEMA_VERSION
from .resident_threat import RESIDENT_THREAT_EVENT_SCHEMA_VERSION
from .resident_coordination import RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION
from .resident_parent import RESIDENT_PARENT_EVENT_SCHEMA_VERSION
from .resident_information import (
    EVENT_DIRECT_INTERACTION_RECORDED as INFORMATION_DIRECT_INTERACTION_RECORDED,
    EVENT_MESSAGE_PUBLISHED as INFORMATION_MESSAGE_PUBLISHED,
    EVENT_MESSAGE_RELAYED as INFORMATION_MESSAGE_RELAYED,
    RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
)


ZERO_HASH = "0" * 64
MAX_TICK = (1 << 63) - 1


class EventJournal:
    """The sole append path for every authoritative and private causal event."""

    def __init__(
        self,
        *,
        cycle_ticks: int = 100,
        event_schema_version: str = EVENT_SCHEMA_VERSION_V1,
    ) -> None:
        if not isinstance(cycle_ticks, int) or isinstance(cycle_ticks, bool) or cycle_ticks <= 0:
            raise ContractViolation("cycle_ticks must be a positive integer")
        if event_schema_version not in EVENT_SCHEMA_VERSIONS:
            raise ContractViolation("unsupported journal event schema")
        self.cycle_ticks = cycle_ticks
        self.event_schema_version = event_schema_version
        self._events: list[dict[str, Any]] = []
        self._by_id: dict[str, dict[str, Any]] = {}
        self._by_kind: dict[str, list[dict[str, Any]]] = {}
        self._by_tick: dict[int, list[dict[str, Any]]] = {}
        self._children: dict[str, list[str]] = {}
        self._head_hash = ZERO_HASH

    @property
    def head_hash(self) -> str:
        return self._head_hash

    @property
    def events(self) -> tuple[dict[str, Any], ...]:
        return tuple(deepcopy(self._events))

    def __len__(self) -> int:
        return len(self._events)

    def get(self, event_id: str) -> dict[str, Any]:
        try:
            return deepcopy(self._by_id[event_id])
        except KeyError as exc:
            raise ContractViolation(f"unknown event: {event_id}") from exc

    def export_kind(
        self, kind: str, *, before_tick: int | None = None
    ) -> list[dict[str, Any]]:
        """Export only one event kind without copying the full journal."""

        if not isinstance(kind, str) or not kind:
            raise ContractViolation("journal export kind must be a non-empty string")
        if before_tick is not None and (
            not isinstance(before_tick, int)
            or isinstance(before_tick, bool)
            or before_tick < 0
        ):
            raise ContractViolation(
                "journal export before_tick must be a non-negative integer"
            )
        return [
            deepcopy(event)
            for event in self._by_kind.get(kind, ())
            if before_tick is None or event["tick"] < before_tick
        ]

    def export_kinds(
        self,
        kinds: Iterable[str],
        *,
        before_tick: int | None = None,
    ) -> list[dict[str, Any]]:
        """Export a small set of kinds in canonical journal order."""

        exact_kinds = set(kinds)
        if not exact_kinds or not all(
            isinstance(kind, str) and bool(kind) for kind in exact_kinds
        ):
            raise ContractViolation(
                "journal export kinds must be non-empty strings"
            )
        if before_tick is not None and (
            not isinstance(before_tick, int)
            or isinstance(before_tick, bool)
            or before_tick < 0
        ):
            raise ContractViolation(
                "journal export before_tick must be a non-negative integer"
            )
        events = [
            event
            for kind in exact_kinds
            for event in self._by_kind.get(kind, ())
            if before_tick is None or event["tick"] < before_tick
        ]
        return [
            deepcopy(event)
            for event in sorted(events, key=lambda event: event["sequence"])
        ]

    def export_tick(
        self,
        tick: int,
        *,
        kinds: Iterable[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Export one tick without copying the growing full journal."""

        if not isinstance(tick, int) or isinstance(tick, bool) or tick < 0:
            raise ContractViolation(
                "journal export tick must be a non-negative integer"
            )
        exact_kinds = None if kinds is None else set(kinds)
        if exact_kinds is not None and (
            not exact_kinds
            or not all(
                isinstance(kind, str) and bool(kind) for kind in exact_kinds
            )
        ):
            raise ContractViolation(
                "journal export tick kinds must be non-empty strings"
            )
        return [
            deepcopy(event)
            for event in self._by_tick.get(tick, ())
            if exact_kinds is None or event["kind"] in exact_kinds
        ]

    def children_of(self, event_id: str) -> list[str]:
        return list(self._children.get(event_id, ()))

    def append(
        self,
        *,
        tick: int,
        phase: str,
        kind: str,
        actor_id: str,
        scope: str,
        parent_event_ids: Iterable[str],
        payload: Mapping[str, Any],
        owner_actor_id: str | None = None,
        location_id: str | None = None,
    ) -> dict[str, Any]:
        event = self.prepare(
            tick=tick,
            phase=phase,
            kind=kind,
            actor_id=actor_id,
            scope=scope,
            parent_event_ids=parent_event_ids,
            payload=payload,
            owner_actor_id=owner_actor_id,
            location_id=location_id,
        )
        return self.commit_prepared(event)

    def prepare(
        self,
        *,
        tick: int,
        phase: str,
        kind: str,
        actor_id: str,
        scope: str,
        parent_event_ids: Iterable[str],
        payload: Mapping[str, Any],
        owner_actor_id: str | None = None,
        location_id: str | None = None,
    ) -> dict[str, Any]:
        """Build and validate the next event without mutating the journal."""

        sequence = len(self._events)
        parents = list(parent_event_ids)
        if not isinstance(tick, int) or isinstance(tick, bool) or tick < 0 or tick > MAX_TICK:
            raise ContractViolation("tick must be a signed-64 non-negative integer")
        if self._events and tick < self._events[-1]["tick"]:
            raise ContractViolation("journal time cannot move backwards")
        parent_records: list[dict[str, Any]] = []
        for parent_id in parents:
            parent = self._by_id.get(parent_id)
            if parent is None:
                raise ContractViolation(f"missing parent event: {parent_id}")
            if parent["sequence"] >= sequence or parent["tick"] > tick:
                raise ContractViolation(f"future or non-prior parent event: {parent_id}")
            parent_records.append(parent)
        validate_direct_parent_kinds(kind, {record["kind"] for record in parent_records})
        self._validate_private_lineage(
            kind=kind,
            actor_id=actor_id,
            scope=scope,
            owner_actor_id=owner_actor_id,
            parents=parent_records,
        )
        event_core: dict[str, Any] = {
            "schema_version": self.event_schema_version,
            "sequence": sequence,
            "cycle": tick // self.cycle_ticks,
            "tick": tick,
            "phase": phase,
            "kind": kind,
            "actor_id": actor_id,
            "scope": scope,
            "owner_actor_id": owner_actor_id,
            "location_id": location_id,
            "parent_event_ids": parents,
            "payload": deepcopy(dict(payload)),
            "previous_event_hash": self._head_hash,
        }
        if self.event_schema_version in {
            RESIDENT_ACTION_EVENT_SCHEMA_VERSION,
            RESIDENT_BODY_EVENT_SCHEMA_VERSION,
            RESIDENT_ECOLOGY_EVENT_SCHEMA_VERSION,
            RESIDENT_AGENCY_EVENT_SCHEMA_VERSION,
            RESIDENT_ADULT_EVENT_SCHEMA_VERSION,
            RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
            RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
            RESIDENT_THREAT_EVENT_SCHEMA_VERSION,
            RESIDENT_COORDINATION_EVENT_SCHEMA_VERSION,
            RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
            RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
        }:
            event_core["evidence_type"] = expected_event_evidence_type(kind)
        identity_hash = sha256_json(event_core)
        event_id = f"e{sequence:09d}:{identity_hash[:16]}"
        material = {"event_id": event_id, **event_core}
        event_hash = sha256_json(material)
        event = {**material, "event_hash": event_hash}
        validate_event_shape(event)
        validate_event_semantics(event, parent_records)
        self._validate_ledger_context(event, parent_records)
        return deepcopy(event)

    def commit_prepared(self, supplied: Mapping[str, Any]) -> dict[str, Any]:
        """Commit an unchanged prepared event after an external state preview passes."""

        event = deepcopy(dict(supplied))
        validate_event_shape(event)
        if event["schema_version"] != self.event_schema_version:
            raise ContractViolation("prepared event schema differs from its journal")
        sequence = len(self._events)
        if event["sequence"] != sequence:
            raise ContractViolation("prepared event sequence is stale")
        if event["previous_event_hash"] != self._head_hash:
            raise ContractViolation("prepared event head is stale")
        material = {key: value for key, value in event.items() if key != "event_hash"}
        if sha256_json(material) != event["event_hash"]:
            raise ContractViolation("prepared event was modified")
        core = {key: value for key, value in material.items() if key != "event_id"}
        if event["event_id"] != f"e{sequence:09d}:{sha256_json(core)[:16]}":
            raise ContractViolation("prepared event identity was modified")
        parents: list[dict[str, Any]] = []
        for parent_id in event["parent_event_ids"]:
            parent = self._by_id.get(parent_id)
            if parent is None:
                raise ContractViolation(f"prepared event parent became unavailable: {parent_id}")
            parents.append(parent)
        validate_direct_parent_kinds(event["kind"], {parent["kind"] for parent in parents})
        if self._events and event["tick"] < self._events[-1]["tick"]:
            raise ContractViolation("prepared event time moved backwards")
        if event["tick"] > MAX_TICK or event["cycle"] != event["tick"] // self.cycle_ticks:
            raise ContractViolation("prepared event tick/cycle is invalid")
        self._validate_private_lineage(
            kind=event["kind"],
            actor_id=event["actor_id"],
            scope=event["scope"],
            owner_actor_id=event["owner_actor_id"],
            parents=parents,
        )
        validate_event_semantics(event, parents)
        self._validate_ledger_context(event, parents)
        self._events.append(event)
        self._by_id[event["event_id"]] = event
        self._by_kind.setdefault(event["kind"], []).append(event)
        self._by_tick.setdefault(event["tick"], []).append(event)
        for parent_id in event["parent_event_ids"]:
            self._children.setdefault(parent_id, []).append(event["event_id"])
        self._head_hash = event["event_hash"]
        return deepcopy(event)

    def _validate_private_lineage(
        self,
        *,
        kind: str,
        actor_id: str,
        scope: str,
        owner_actor_id: str | None,
        parents: list[dict[str, Any]],
    ) -> None:
        if scope == "private" and owner_actor_id != actor_id:
            raise ContractViolation("a private event must be emitted by its owner actor")
        for parent in parents:
            if scope == "private" and parent["scope"] == "private" and parent["owner_actor_id"] != owner_actor_id:
                raise ContractViolation("cross-subject private parent access is forbidden")
            if scope != "private" and parent["scope"] == "private":
                private_direct_interaction = (
                    kind == INFORMATION_DIRECT_INTERACTION_RECORDED
                    and parent["kind"] == "resident_information_receipt_recorded"
                )
                if actor_id != parent["owner_actor_id"] and not private_direct_interaction:
                    raise ContractViolation("world/audit event cannot consume another actor's private state")
                if kind not in {
                    "action_attempted",
                    INFORMATION_MESSAGE_PUBLISHED,
                    INFORMATION_MESSAGE_RELAYED,
                    INFORMATION_DIRECT_INTERACTION_RECORDED,
                }:
                    raise ContractViolation(f"{kind} cannot directly consume private state")
        if kind in PRIVATE_KINDS and scope != "private":
            raise ContractViolation(f"{kind} must remain actor-private")

    def _validate_ledger_context(
        self, event: Mapping[str, Any], parents: list[dict[str, Any]]
    ) -> None:
        """Enforce single-use edges and time-local private-memory heads."""

        seed_identity: tuple[str, str] | None = None
        if event["kind"] == "physical_actor_seeded":
            actor = event["payload"].get("actor", {})
            seed_identity = (event["kind"], str(actor.get("actor_id")))
        elif event["kind"] == "physical_space_seeded":
            space = event["payload"].get("space", {})
            seed_identity = (event["kind"], str(space.get("space_id")))
        elif event["kind"] == "physical_object_seeded":
            item = event["payload"].get("object", {})
            seed_identity = (event["kind"], str(item.get("object_id")))
        if seed_identity is not None:
            seed_kind, identifier = seed_identity
            if any(
                prior["kind"] == seed_kind
                and str(
                    prior["payload"].get(
                        "actor" if seed_kind == "physical_actor_seeded" else
                        "space" if seed_kind == "physical_space_seeded" else
                        "object",
                        {},
                    ).get(
                        "actor_id" if seed_kind == "physical_actor_seeded" else
                        "space_id" if seed_kind == "physical_space_seeded" else
                        "object_id"
                    )
                ) == identifier
                for prior in self._events
            ):
                raise ContractViolation(
                    f"{seed_kind} may expand {identifier} only once"
                )

        single_use_parent = {
            "candidate_feasibility_assessed": "candidates_generated",
            "candidates_compared": "candidate_feasibility_assessed",
            "candidate_selected": "candidates_generated",
            "action_attempted": "candidate_selected",
            "action_settled": "action_attempted",
            "lifecycle_attempted": "lifecycle_condition_detected",
            "lifecycle_settled": "lifecycle_attempted",
            "environment_attempted": "environment_condition_detected",
            "environment_settled": "environment_attempted",
        }.get(event["kind"])
        if single_use_parent is not None:
            source = next(parent for parent in parents if parent["kind"] == single_use_parent)
            if any(
                self._by_id[child_id]["kind"] == event["kind"]
                for child_id in self._children.get(source["event_id"], ())
            ):
                raise ContractViolation(
                    f"{single_use_parent} may be consumed by {event['kind']} only once"
                )

        if event["kind"] == "candidates_generated":
            for memory_event_id in event["payload"].get("activated_memory_event_ids", []):
                memory = self._by_id.get(memory_event_id)
                if memory is None or memory["kind"] not in {
                    "practice_memory_recorded",
                    "practice_memory_revised",
                }:
                    continue
                invalidating = {
                    self._by_id[child_id]["kind"]
                    for child_id in self._children.get(memory_event_id, ())
                    if self._by_id[child_id]["kind"]
                    in {"practice_memory_revised", "practice_memory_forgotten"}
                }
                if invalidating:
                    raise ContractViolation(
                        "candidate generation cannot activate a revised-away or forgotten practice memory"
                    )

        if event["kind"] in {"practice_memory_revised", "practice_memory_forgotten"}:
            prior_field = (
                "revises_event_id"
                if event["kind"] == "practice_memory_revised"
                else "forgets_event_id"
            )
            prior_id = event["payload"].get(prior_field)
            if any(
                self._by_id[child_id]["kind"]
                in {"practice_memory_revised", "practice_memory_forgotten"}
                for child_id in self._children.get(prior_id, ())
            ):
                raise ContractViolation("practice memory head already has a revision or forgetting successor")

        if event["kind"] == "move_paused":
            settlement = next(
                parent for parent in parents if parent["kind"] == "action_settled"
            )
            if any(
                self._by_id[child_id]["kind"] == "move_paused"
                for child_id in self._children.get(settlement["event_id"], ())
            ):
                raise ContractViolation(
                    "action settlement may materialize its movement pause only once"
                )

        if event["kind"] in WORLD_MUTATION_KINDS:
            settlements = [
                parent
                for parent in parents
                if parent["kind"] in {"action_settled", "lifecycle_settled", "environment_settled"}
            ]
            if len(settlements) == 1:
                settlement = settlements[0]
                existing = [
                    self._by_id[child_id]
                    for child_id in self._children.get(settlement["event_id"], ())
                    if self._by_id[child_id]["kind"] in WORLD_MUTATION_KINDS
                ]
                if settlement["kind"] == "action_settled":
                    expected_primary = expected_primary_action_fact_kind(
                        settlement["payload"]
                    )
                    if event["kind"] == "body_state_changed":
                        if any(
                            item["kind"] == "body_state_changed"
                            and item["payload"] == event["payload"]
                            for item in existing
                        ):
                            raise ContractViolation("committed body side effect may be materialized only once")
                    elif expected_primary is not None and any(
                        item["kind"] != "body_state_changed" for item in existing
                    ):
                        raise ContractViolation("action settlement may materialize its primary fact only once")
                elif settlement["kind"] == "environment_settled":
                    if existing:
                        raise ContractViolation("environment settlement may materialize its transfer only once")
                else:
                    settled_payload = settlement["payload"]
                    primary_kind = settled_payload.get("primary_fact_kind")
                    primary_payload = settled_payload.get("primary_fact_payload")
                    if event["kind"] == primary_kind and event["payload"] == primary_payload:
                        if any(
                            item["kind"] == primary_kind and item["payload"] == primary_payload
                            for item in existing
                        ):
                            raise ContractViolation("lifecycle settlement may materialize its primary fact only once")
                    else:
                        if any(
                            item["kind"] == event["kind"]
                            and all(
                                item["payload"].get(field) == event["payload"].get(field)
                                for field in (
                                    "resource",
                                    "source_account_id",
                                    "destination_account_id",
                                    "amount",
                                    "operation_domain",
                                )
                            )
                            for item in existing
                        ):
                            raise ContractViolation("lifecycle committed side effect may be materialized only once")

        if event["kind"] == "signal_arrived":
            source = next(parent for parent in parents if parent["kind"] == "signal_emitted")
            recipient = event["payload"].get("recipient_actor_id")
            if any(
                self._by_id[child_id]["kind"] == "signal_arrived"
                and self._by_id[child_id]["payload"].get("recipient_actor_id") == recipient
                for child_id in self._children.get(source["event_id"], ())
            ):
                raise ContractViolation("a physical signal may arrive for the same actor only once")

    def export(self) -> list[dict[str, Any]]:
        return [deepcopy(event) for event in self._events]

    def export_from(self, start_sequence: int) -> list[dict[str, Any]]:
        """Return an immutable-copy slice without recopying the prior journal."""

        if (
            not isinstance(start_sequence, int)
            or isinstance(start_sequence, bool)
            or not 0 <= start_sequence <= len(self._events)
        ):
            raise ContractViolation("journal export start sequence is invalid")
        return [deepcopy(event) for event in self._events[start_sequence:]]

    def canonical_bytes(self) -> bytes:
        return b"".join(canonical_json_bytes(event) + b"\n" for event in self._events)

    def digest(self) -> str:
        return sha256_bytes(self.canonical_bytes())

    def trace(self, event_id: str) -> dict[str, Any]:
        if event_id not in self._by_id:
            raise ContractViolation(f"unknown event: {event_id}")
        visited: set[str] = set()
        pending = [event_id]
        edges: list[dict[str, str]] = []
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            event = self._by_id[current]
            for parent_id in event["parent_event_ids"]:
                edges.append({"cause_event_id": parent_id, "effect_event_id": current})
                pending.append(parent_id)
        ordered = sorted((self._by_id[item] for item in visited), key=lambda event: event["sequence"])
        return {"root_event_id": event_id, "events": deepcopy(ordered), "causal_edges": edges}

    @classmethod
    def replay(
        cls,
        events: Iterable[Mapping[str, Any]],
        *,
        cycle_ticks: int = 100,
        event_schema_version: str | None = None,
    ) -> "EventJournal":
        supplied_events = [deepcopy(dict(supplied)) for supplied in events]
        inferred_schema = (
            EVENT_SCHEMA_VERSION_V1
            if not supplied_events
            else supplied_events[0].get("schema_version")
        )
        selected_schema = (
            inferred_schema
            if event_schema_version is None
            else event_schema_version
        )
        journal = cls(
            cycle_ticks=cycle_ticks,
            event_schema_version=selected_schema,
        )
        for event in supplied_events:
            validate_event_shape(event)
            if event["schema_version"] != journal.event_schema_version:
                raise ReplayViolation("journal mixes or mismatches event schemas")
            expected_sequence = len(journal._events)
            if event["sequence"] != expected_sequence:
                raise ReplayViolation(f"sequence mismatch at {expected_sequence}")
            if event["previous_event_hash"] != journal._head_hash:
                raise ReplayViolation(f"hash-chain mismatch at sequence {expected_sequence}")
            if event["tick"] > MAX_TICK or event["cycle"] != event["tick"] // journal.cycle_ticks:
                raise ReplayViolation(f"invalid tick/cycle at sequence {expected_sequence}")
            if journal._events and event["tick"] < journal._events[-1]["tick"]:
                raise ReplayViolation(f"time moved backwards at sequence {expected_sequence}")
            parents = []
            for parent_id in event["parent_event_ids"]:
                parent = journal._by_id.get(parent_id)
                if parent is None:
                    raise ReplayViolation(f"missing replay parent: {parent_id}")
                if parent["tick"] > event["tick"]:
                    raise ReplayViolation(f"future replay parent: {parent_id}")
                parents.append(parent)
            validate_direct_parent_kinds(event["kind"], {parent["kind"] for parent in parents})
            journal._validate_private_lineage(
                kind=event["kind"],
                actor_id=event["actor_id"],
                scope=event["scope"],
                owner_actor_id=event["owner_actor_id"],
                parents=parents,
            )
            validate_event_semantics(event, parents)
            journal._validate_ledger_context(event, parents)
            material = {key: value for key, value in event.items() if key != "event_hash"}
            if sha256_json(material) != event["event_hash"]:
                raise ReplayViolation(f"event hash mismatch at sequence {expected_sequence}")
            core = {key: value for key, value in material.items() if key != "event_id"}
            identity_hash = sha256_json(core)
            if event["event_id"] != f"e{expected_sequence:09d}:{identity_hash[:16]}":
                raise ReplayViolation(f"event ID mismatch at sequence {expected_sequence}")
            journal._events.append(event)
            journal._by_id[event["event_id"]] = event
            journal._by_kind.setdefault(event["kind"], []).append(event)
            journal._by_tick.setdefault(event["tick"], []).append(event)
            for parent_id in event["parent_event_ids"]:
                journal._children.setdefault(parent_id, []).append(event["event_id"])
            journal._head_hash = event["event_hash"]
        if not journal._events or journal._events[0]["kind"] not in ROOT_KINDS:
            raise ReplayViolation("journal must begin with world_initialized")
        return journal
