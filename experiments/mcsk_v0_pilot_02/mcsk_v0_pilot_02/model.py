"""Physical ledger and event recorder for the MCSK V0 fixture."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from .contracts import (
    ACTOR_REQUIRED_EVENT_KINDS,
    ContractViolation,
    TRUSTED_WORLD_CAUSE_CLASSES,
    WORLD_CAUSAL_FACT_EVENT_KINDS,
    WORLD_MUTATION_EVENT_KINDS,
    deep_copy_json,
    event_provenance_class,
    sha256_json,
    validate_agent_fact_access,
    validate_world_mutation_parent,
)


PERSON_IDS = ("A", "B", "D")
WATER_IDS = ("w0", "r1", "r2", "r3", "r4", "s1", "s2", "s3")
_WORLD_MUTATION_CAPABILITY = object()
_WORLD_CAUSAL_FACT_CAPABILITY = object()
INTERNAL_A_PRIVATE_EVENT_KINDS = frozenset(
    {
        "individual_interpretation",
        "episodic_memory_formed",
        "episodic_memory_recalled",
        "prospective_fragment_formed",
        "fidelity_representation_selected",
        "candidate_boundary_constrained",
        "candidate_selected",
        "candidate_abandoned",
        "decision_boundary_no_candidate",
        "decision_boundary_closed",
        "decision_boundary_completed",
        "frozen_random_conditions_considered",
    }
)
ACTOR_OWNED_OBSERVATION_EVENT_KINDS = frozenset(
    {
        "initial_local_object_state",
        "local_observation",
        "body_result_observation",
        "local_affordance_observation",
        "received_trace",
        "blocked_route_and_channel_observed",
        "ordinary_water_motion_observed",
        "loaded_object_motion_constraint_observed",
    }
)
ACTOR_OWNED_SENSORY_SOURCE_EVENT_KINDS = frozenset(
    {"physical_signal_emitted", "physical_body_and_container_trace_exists"}
)


@dataclass
class Recorder:
    events: list[dict[str, Any]] = field(default_factory=list)

    def acquired_event_ids(self, actor: str) -> set[str]:
        return {
            str(event["event_id"])
            for event in self.events
            if event.get("actor") == actor or actor in event.get("visible_to", [])
        }

    def require_fact(self, *, actor: str, fact_id: str) -> None:
        """The sole runtime gate for an agent reading an event fact."""

        validate_agent_fact_access(
            actor=actor,
            fact_id=fact_id,
            acquired_fact_ids=self.acquired_event_ids(actor),
        )

    def validate_world_parents(self, parent_ids: list[str] | tuple[str, ...]) -> None:
        """Reject meta/hidden causes before a physical mutation is applied."""

        by_id = {str(event["event_id"]): event for event in self.events}
        pending = [str(parent_id) for parent_id in parent_ids]
        visited: set[str] = set()
        while pending:
            parent_id = pending.pop()
            if parent_id in visited:
                continue
            visited.add(parent_id)
            event = by_id.get(parent_id)
            if event is None:
                raise ContractViolation(
                    "EVENT-PARENT-MISSING",
                    "world mutation refers to a missing or future parent",
                    stage="settlement",
                    evidence=parent_id,
                )
            kind = str(event.get("kind"))
            validate_world_mutation_parent(kind)
            provenance = event_provenance_class(kind)
            if provenance not in TRUSTED_WORLD_CAUSE_CLASSES:
                raise ContractViolation(
                    "WORLD-UNTRUSTED-PROVENANCE",
                    "world mutation has an unregistered causal ancestor",
                    stage="settlement",
                    evidence={"event_id": parent_id, "kind": kind, "provenance_class": provenance},
                )
            access_kind = event.get("details", {}).get("access_kind")
            if access_kind:
                raise ContractViolation(
                    "WORLD-UNTRUSTED-PROVENANCE",
                    "trusted world ancestry may not carry an alternate access channel",
                    stage="settlement",
                    evidence={"event_id": parent_id, "access_kind": access_kind},
                )
            pending.extend(str(item) for item in event.get("parent_ids", []))

    def validate_actor_parents(self, *, actor: str, parent_ids: list[str] | tuple[str, ...]) -> None:
        """An intentional action may directly use only facts acquired by actor."""

        by_id = {str(event["event_id"]): event for event in self.events}
        for parent_id in parent_ids:
            event = by_id.get(str(parent_id))
            if event is None:
                raise ContractViolation(
                    "EVENT-PARENT-MISSING",
                    "actor action refers to a missing or future parent",
                    stage="agent_view",
                    evidence=parent_id,
                )
            self.require_fact(actor=actor, fact_id=str(parent_id))

    @staticmethod
    def _is_allowed_sensory_bridge(
        *,
        time: str,
        kind: str,
        actor: str,
        parent_ids: list[str] | tuple[str, ...],
        details: Mapping[str, Any],
        visible_to: list[str] | tuple[str, ...],
        parent: Mapping[str, Any],
    ) -> bool:
        """Admit only the frozen, shape-exact sensory delivery boundaries."""

        if not (
            len(parent_ids) == 1
            and actor == "A"
            and details.get("delivered_to_A") is True
            and str(time) == str(parent.get("time"))
            and list(visible_to) == ["A"]
        ):
            return False
        parent_kind = parent.get("kind")
        if kind == "received_trace" and parent_kind == "physical_signal_emitted":
            return parent.get("actor") == "B" and parent.get("visible_to") == ["B"]
        if kind == "local_observation" and parent_kind == "physical_body_and_container_trace_exists":
            return parent.get("actor") == "B" and parent.get("visible_to") == ["B"]
        if kind == "local_observation" and parent_kind == "release_and_move_object":
            return (
                str(time) == "T0"
                and parent.get("actor") == "B"
                and parent.get("visible_to") == ["B"]
                and details.get("sensory_projection") == "T0_object_motion"
            )
        if kind == "ordinary_water_motion_observed" and parent_kind == "ordinary_water_motion_trace_exists":
            return (
                parent.get("actor") is None
                and parent.get("visible_to") == []
                and dict(details)
                == {
                    "delivered_to_A": True,
                    "trace": "ordinary_water_surface_motion",
                    "overlap_dimensions": ["object_motion", "water_surface_motion"],
                }
            )
        return False

    def validate_closed_trace_outcome(
        self,
        *,
        time: str,
        kind: str,
        actor: str | None,
        parent_ids: list[str] | tuple[str, ...],
        details: Mapping[str, Any],
        visible_to: list[str] | tuple[str, ...],
    ) -> None:
        """Keep negative traces invisible and signal receipt causally exact."""

        by_id = {str(event["event_id"]): event for event in self.events}
        parent = by_id.get(str(parent_ids[0])) if len(parent_ids) == 1 else None
        occlusion_shapes = {
            "signal_trace_occluded": ("physical_signal_emitted", "matched_channel_screen"),
            "visual_trace_occluded": ("physical_body_and_container_trace_exists", "matched_visual_screen"),
            "ordinary_water_motion_occluded": ("ordinary_water_motion_trace_exists", "matched_ordinary_motion_screen"),
        }
        if kind in occlusion_shapes:
            expected_parent_kind, expected_occlusion = occlusion_shapes[kind]
            if not (
                parent is not None
                and parent.get("kind") == expected_parent_kind
                and (
                    (
                        expected_parent_kind != "ordinary_water_motion_trace_exists"
                        and parent.get("actor") == "B"
                        and parent.get("visible_to") == ["B"]
                    )
                    or (
                        expected_parent_kind == "ordinary_water_motion_trace_exists"
                        and parent.get("actor") is None
                        and parent.get("visible_to") == []
                    )
                )
                and actor is None
                and list(visible_to) == []
                and str(time) == str(parent.get("time"))
                and dict(details) == {"delivered_to_A": False, "occlusion": expected_occlusion}
            ):
                raise ContractViolation(
                    "TRACE-OCCLUSION-SHAPE",
                    "occluded trace must be an exact actorless invisible negative-delivery record",
                    stage="agent_view",
                    evidence={"kind": kind, "actor": actor, "parents": list(parent_ids), "details": dict(details), "visible_to": list(visible_to)},
                )
            return

        if kind in {"signal_trace_received", "signal_path_noise"}:
            delivered = kind == "signal_trace_received"
            if not (
                parent is not None
                and parent.get("kind") == "physical_signal_emitted"
                and parent.get("actor") == "A"
                and parent.get("visible_to") == ["A"]
                and str(time) == str(parent.get("time"))
                and dict(details) == {"delivered": delivered}
                and (
                    (delivered and actor == "B" and list(visible_to) == ["B"])
                    or (not delivered and actor is None and list(visible_to) == [])
                )
            ):
                raise ContractViolation(
                    "SIGNAL-SETTLEMENT-TRACE-SHAPE",
                    "signal settlement trace disagrees with the exact A-to-B delivery boundary",
                    stage="agent_view",
                    evidence={"kind": kind, "actor": actor, "parents": list(parent_ids), "details": dict(details), "visible_to": list(visible_to)},
                )

    def validate_closed_actorless_physical_fact(
        self,
        *,
        time: str,
        kind: str,
        actor: str | None,
        parent_ids: list[str] | tuple[str, ...],
        details: Mapping[str, Any],
        visible_to: list[str] | tuple[str, ...],
    ) -> None:
        """Source-shape the closed actorless physical fact records."""

        by_id = {str(event["event_id"]): event for event in self.events}
        parent = by_id.get(str(parent_ids[0])) if len(parent_ids) == 1 else None
        if kind == "elapsed_interval":
            expected_anchor = {
                "T1": {"from_time": "T0", "actor": "A", "object_id": "w0"},
                "T2": {"from_time": "T1", "actor": "D", "object_id": "r2"},
                "T3": {"from_time": "T2", "actor": "D", "object_id": "r4"},
            }.get(str(time))
            expected_details = (
                {
                    "interval_id": f"{expected_anchor['from_time']}->{time}",
                    "from_time": expected_anchor["from_time"],
                    "to_time": str(time),
                    "duration_units": 1,
                    "physical_process": "ordinary_body_need",
                }
                if expected_anchor is not None
                else None
            )
            if not (
                expected_anchor is not None
                and parent is not None
                and parent.get("kind") == "consume_object"
                and parent.get("actor") == expected_anchor["actor"]
                and parent.get("details", {}).get("object_id") == expected_anchor["object_id"]
                and str(parent.get("time")) == expected_anchor["from_time"]
                and parent.get("world_mutation_authorized") is True
                and bool(parent.get("world_delta"))
                and actor is None
                and list(visible_to) == ["A", "B", "D"]
                and dict(details) == expected_details
            ):
                raise ContractViolation(
                    "ELAPSED-INTERVAL-SHAPE",
                    "elapsed interval lacks its exact preceding physical-world anchor",
                    stage="settlement",
                    evidence={
                        "time": time,
                        "actor": actor,
                        "parents": list(parent_ids),
                        "details": dict(details),
                        "visible_to": list(visible_to),
                    },
                )
            return

        if kind == "ordinary_water_motion_trace_exists":
            supply_fact = (
                by_id.get(str(parent.get("parent_ids", [None])[0]))
                if parent is not None and len(parent.get("parent_ids", [])) == 1
                else None
            )
            route = (
                by_id.get(str(supply_fact.get("parent_ids", [None])[0]))
                if supply_fact is not None and len(supply_fact.get("parent_ids", [])) == 1
                else None
            )
            elapsed = (
                by_id.get(str(route.get("parent_ids", [None])[0]))
                if route is not None and len(route.get("parent_ids", [])) == 1
                else None
            )
            conflicting_sources = [
                event.get("event_id")
                for event in self.events
                if str(event.get("time", "")).split(".", 1)[0] == "T3"
                and (
                    event.get("kind") == "ordinary_water_motion_trace_exists"
                    or (event.get("kind") == "physical_signal_emitted" and event.get("actor") == "B")
                    or (
                        event.get("kind") == "physical_body_and_container_trace_exists"
                        and event.get("actor") == "B"
                    )
                )
            ]
            fwd_events = [
                event.get("event_id")
                for event in self.events
                if event.get("kind") == "prospective_fragment_formed"
            ]
            if not (
                parent is not None
                and parent.get("kind") == "sourced_local_supply_transfer"
                and parent.get("actor") == "A"
                and parent.get("details")
                == {"object_id": "s3", "source": "cistern", "destination": "A-holding"}
                and parent.get("world_delta") == {"object": {"s3": {"location": "A-holding"}}}
                and parent.get("visible_to") == ["A"]
                and parent.get("world_mutation_authorized") is True
                and str(time) == "T3"
                and str(parent.get("time")) == "T3"
                and supply_fact is not None
                and supply_fact.get("kind") == "local_cistern_supply_available"
                and supply_fact.get("actor") is None
                and str(supply_fact.get("time")) == "T3"
                and supply_fact.get("details")
                == {"portions": ["s1", "s2", "s3"], "destination": "A-holding"}
                and supply_fact.get("visible_to") == ["A"]
                and route is not None
                and route.get("kind") == "barrier_removed"
                and route.get("actor") is None
                and str(route.get("time")) == "T3"
                and route.get("details")
                == {"route": "A-junction-B", "channel": "visual-acoustic", "open": True}
                and route.get("world_delta")
                == {
                    "route_open": True,
                    "channel_open": True,
                    "object": {"rockfall": {"status": "cleared"}},
                }
                and route.get("visible_to") == ["A", "B"]
                and route.get("world_mutation_authorized") is True
                and elapsed is not None
                and elapsed.get("kind") == "elapsed_interval"
                and elapsed.get("actor") is None
                and str(elapsed.get("time")) == "T3"
                and elapsed.get("details")
                == {
                    "interval_id": "T2->T3",
                    "from_time": "T2",
                    "to_time": "T3",
                    "duration_units": 1,
                    "physical_process": "ordinary_body_need",
                }
                and elapsed.get("world_delta") == {}
                and elapsed.get("world_mutation_authorized") is False
                and actor is None
                and list(visible_to) == []
                and not conflicting_sources
                and not fwd_events
                and dict(details)
                == {
                    "trace": "ordinary_water_surface_motion",
                    "source_object": "s3",
                    "social_referent": None,
                    "request_present": False,
                    "current_B_clue_present": False,
                }
            ):
                raise ContractViolation(
                    "ACTORLESS-PHYSICAL-FACT-SHAPE",
                    "ordinary water-motion trace lacks its exact generic T3 supply chain or has a prohibited channel/FWD",
                    stage="agent_view",
                    evidence={
                        "kind": kind,
                        "actor": actor,
                        "parents": list(parent_ids),
                        "details": dict(details),
                        "visible_to": list(visible_to),
                        "conflicting_sources": conflicting_sources,
                        "prospective_fragment_events": fwd_events,
                    },
                )
            return

        if kind == "loaded_object_clearance_constraint_exists":
            initial = self.events[0].get("world_delta", {}).get("initial_hard_account", {}) if self.events else {}
            rail = initial.get("objects", {}).get("fixed_rail", {})
            if not (
                parent is not None
                and parent.get("kind") == "barrier_removed"
                and parent.get("details", {}).get("open") is True
                and str(time) == "T3"
                and str(parent.get("time")) == "T3"
                and actor is None
                and list(visible_to) == ["A"]
                and rail.get("kind") == "fixed_structure"
                and rail.get("location") == "junction"
                and dict(details)
                == {
                    "object_id": "fixed_rail",
                    "route_segment": "junction-loaded-clearance",
                    "ordinary_physical_fact": "loaded-vessel-clearance-blocked-by-fixed-rail",
                    "loaded_object_motion_feasible": False,
                    "loaded_object_release_feasible": False,
                }
            ):
                raise ContractViolation(
                    "ACTORLESS-PHYSICAL-FACT-SHAPE",
                    "loaded-object constraint lacks the fixed rail and opened-route source",
                    stage="agent_view",
                    evidence={"kind": kind, "actor": actor, "parents": list(parent_ids), "details": dict(details), "visible_to": list(visible_to)},
                )
            return

        if kind == "local_cistern_supply_available":
            if not (
                parent is not None
                and parent.get("kind") == "barrier_removed"
                and parent.get("details", {}).get("open") is True
                and parent.get("world_delta", {}).get("route_open") is True
                and parent.get("world_delta", {}).get("channel_open") is True
                and str(time) == "T3"
                and str(parent.get("time")) == "T3"
                and actor is None
                and list(visible_to) == ["A"]
                and dict(details) == {"portions": ["s1", "s2", "s3"], "destination": "A-holding"}
            ):
                raise ContractViolation(
                    "ACTORLESS-PHYSICAL-FACT-SHAPE",
                    "local supply fact lacks the exact open-barrier source and A visibility",
                    stage="agent_view",
                    evidence={"kind": kind, "actor": actor, "parents": list(parent_ids), "details": dict(details), "visible_to": list(visible_to)},
                )
            return

        if kind == "attempt_blocked_by_loose_surface" and not (
            parent is not None
            and parent.get("kind") == "physical_attempt_started"
            and parent.get("actor") == "A"
            and parent.get("visible_to") == ["A"]
            and str(time) == str(parent.get("time"))
            and actor is None
            and list(visible_to) == ["A"]
            and dict(details) == {"route_remains_open_after_window": True, "attempt_completed": False}
        ):
            raise ContractViolation(
                "ACTORLESS-PHYSICAL-FACT-SHAPE",
                "attempt-blocked fact lacks the exact A attempt source and A visibility",
                stage="agent_view",
                evidence={"kind": kind, "actor": actor, "parents": list(parent_ids), "details": dict(details), "visible_to": list(visible_to)},
            )

    def _current_object_state(self, object_id: str) -> dict[str, Any]:
        initial = self.events[0].get("world_delta", {}).get("initial_hard_account", {}) if self.events else {}
        state = deep_copy_json(initial.get("objects", {}).get(object_id, {}))
        for event in self.events[1:]:
            delta = event.get("world_delta", {}).get("object", {}).get(object_id)
            if isinstance(delta, Mapping):
                state.update(deep_copy_json(delta))
        return state

    def validate_closed_t3_sensory_source(
        self,
        *,
        time: str,
        kind: str,
        actor: str | None,
        parent_ids: list[str] | tuple[str, ...],
        details: Mapping[str, Any],
        visible_to: list[str] | tuple[str, ...],
    ) -> None:
        """Bind formal T3 request/clue sources to B's sourced local body fact."""

        if kind not in ACTOR_OWNED_SENSORY_SOURCE_EVENT_KINDS:
            return
        if actor != "B" or str(time).split(".", 1)[0] != "T3":
            return
        by_id = {str(event["event_id"]): event for event in self.events}
        body_gap = by_id.get(str(parent_ids[0])) if len(parent_ids) == 1 else None
        elapsed_id = body_gap.get("parent_ids", [None])[0] if body_gap and len(body_gap.get("parent_ids", [])) == 1 else None
        elapsed = by_id.get(str(elapsed_id)) if elapsed_id is not None else None
        conflicting_sources = [
            event.get("event_id")
            for event in self.events
            if str(event.get("time", "")).split(".", 1)[0] == "T3"
            and (
                event.get("kind") == "ordinary_water_motion_trace_exists"
                or (event.get("kind") == "physical_signal_emitted" and event.get("actor") == "B")
                or (
                    event.get("kind") == "physical_body_and_container_trace_exists"
                    and event.get("actor") == "B"
                )
            )
        ]
        body_source_is_exact = (
            body_gap is not None
            and body_gap.get("kind") == "elapsed_body_need"
            and body_gap.get("actor") == "B"
            and str(body_gap.get("time")) == "T3"
            and body_gap.get("details") == {"dimension": "water_gap", "amount": 1}
            and body_gap.get("world_delta") == {"body": {"B": {"water_gap": 1}}}
            and body_gap.get("visible_to") == ["B"]
            and body_gap.get("world_mutation_authorized") is True
            and elapsed is not None
            and elapsed.get("kind") == "elapsed_interval"
            and elapsed.get("actor") is None
            and str(elapsed.get("time")) == "T3"
            and elapsed.get("details", {}).get("to_time") == "T3"
            and elapsed.get("details", {}).get("physical_process") == "ordinary_body_need"
            and elapsed.get("world_delta") == {}
            and elapsed.get("world_mutation_authorized") is False
        )
        expected_details: dict[str, Any]
        ledger_is_exact = True
        if kind == "physical_signal_emitted":
            expected_details = {
                "form": ["voice", "point_empty_vessel", "point_water", "future_move_gesture"]
            }
        else:
            expected_details = {"body_dimension": "water_gap", "empty_container": "vessel_B"}
            ledger_is_exact = self._current_object_state("vessel_B") == {
                "kind": "container",
                "location": "B-holding",
                "status": "empty",
            }
        if not (
            body_source_is_exact
            and str(time) == "T3"
            and actor == "B"
            and list(visible_to) == ["B"]
            and dict(details) == expected_details
            and ledger_is_exact
            and not conflicting_sources
        ):
            raise ContractViolation(
                "T3-SENSORY-SOURCE-SHAPE",
                "formal T3 request/clue source lacks B's exact elapsed body fact or current empty vessel ledger",
                stage="agent_view",
                evidence={
                    "kind": kind,
                    "actor": actor,
                    "parents": list(parent_ids),
                    "details": dict(details),
                    "visible_to": list(visible_to),
                    "vessel_B": self._current_object_state("vessel_B"),
                    "conflicting_sources": conflicting_sources,
                },
            )

    def validate_closed_recall_event(
        self,
        *,
        time: str,
        kind: str,
        actor: str | None,
        parent_ids: list[str] | tuple[str, ...],
        details: Mapping[str, Any],
        visible_to: list[str] | tuple[str, ...],
    ) -> None:
        if kind != "episodic_memory_recalled" or str(time) != "T3":
            return
        by_id = {str(event["event_id"]): event for event in self.events}
        formation = by_id.get(str(parent_ids[0])) if len(parent_ids) == 2 else None
        acquisition = by_id.get(str(parent_ids[1])) if len(parent_ids) == 2 else None
        memory_state_id = formation.get("details", {}).get("state_id") if formation else None
        fwd_events = [
            event.get("event_id")
            for event in self.events
            if event.get("kind") == "prospective_fragment_formed"
        ]
        if not (
            formation is not None
            and formation.get("kind") == "episodic_memory_formed"
            and formation.get("actor") == "A"
            and formation.get("visible_to") == []
            and acquisition is not None
            and acquisition.get("kind") == "ordinary_water_motion_observed"
            and acquisition.get("actor") == "A"
            and acquisition.get("visible_to") == ["A"]
            and acquisition.get("details")
            == {
                "delivered_to_A": True,
                "trace": "ordinary_water_surface_motion",
                "overlap_dimensions": ["object_motion", "water_surface_motion"],
            }
            and actor == "A"
            and list(visible_to) == []
            and dict(details)
            == {
                "memory_state_id": memory_state_id,
                "overlap_dimensions": ["object_motion", "water_surface_motion"],
                "created_prospective_fragment": False,
            }
            and not fwd_events
        ):
            raise ContractViolation(
                "MEMORY-RECALL-SHAPE",
                "ordinary-overlap recall lacks its exact retained-memory/acquisition chain or creates FWD",
                stage="recall",
                evidence={
                    "actor": actor,
                    "parents": list(parent_ids),
                    "details": dict(details),
                    "visible_to": list(visible_to),
                    "prospective_fragment_events": fwd_events,
                },
            )

    def validate_observation_parents(
        self,
        *,
        time: str,
        kind: str,
        actor: str,
        parent_ids: list[str] | tuple[str, ...],
        details: Mapping[str, Any],
        visible_to: list[str] | tuple[str, ...],
    ) -> None:
        """Require acquired parents except at the two explicit sensory bridges."""

        if not parent_ids:
            raise ContractViolation(
                "EVENT-PARENT-MISSING",
                "actor observation requires a sourced parent",
                stage="agent_view",
                evidence={"kind": kind, "actor": actor},
            )
        by_id = {str(event["event_id"]): event for event in self.events}
        for parent_id in parent_ids:
            parent = by_id.get(str(parent_id))
            if parent is None:
                raise ContractViolation(
                    "EVENT-PARENT-MISSING",
                    "actor observation refers to a missing or future parent",
                    stage="agent_view",
                    evidence=parent_id,
                )
            if parent.get("actor") == actor or actor in parent.get("visible_to", []):
                continue
            if self._is_allowed_sensory_bridge(
                time=time,
                kind=kind,
                actor=actor,
                parent_ids=parent_ids,
                details=details,
                visible_to=visible_to,
                parent=parent,
            ):
                continue
            self.require_fact(actor=actor, fact_id=str(parent_id))

    def _ancestor_events(self, parent_ids: list[str] | tuple[str, ...]) -> list[dict[str, Any]]:
        by_id = {str(event["event_id"]): event for event in self.events}
        pending = [str(parent_id) for parent_id in parent_ids]
        visited: set[str] = set()
        result: list[dict[str, Any]] = []
        while pending:
            parent_id = pending.pop()
            if parent_id in visited:
                continue
            visited.add(parent_id)
            event = by_id.get(parent_id)
            if event is None:
                raise ContractViolation(
                    "EVENT-PARENT-MISSING",
                    "time ancestry refers to a missing or future parent",
                    stage="settlement",
                    evidence=parent_id,
                )
            result.append(event)
            pending.extend(str(item) for item in event.get("parent_ids", []))
        return result

    def require_t3_time_ancestor(
        self,
        *,
        actor: str,
        time: str,
        parent_ids: list[str] | tuple[str, ...],
    ) -> None:
        if actor != "A" or not str(time).startswith("T3.D"):
            return
        allocations = [
            event
            for event in self._ancestor_events(parent_ids)
            if event.get("kind") == "time_allocation"
            and event.get("actor") == actor
            and str(event.get("time", "")).split(".", 1)[0] == "T3"
            and event.get("world_mutation_authorized") is True
            and event.get("world_delta", {}).get("time_allocation") == event.get("details")
        ]
        if len(allocations) != 1:
            raise ContractViolation(
                "TIME-ANCESTOR-INVALID",
                "T3 actor effect requires exactly one sourced time-allocation ancestor",
                stage="settlement",
                evidence={"actor": actor, "time": time, "allocation_ids": [item["event_id"] for item in allocations]},
            )

    def add(
        self,
        *,
        time: str,
        kind: str,
        actor: str | None,
        parent_ids: list[str] | tuple[str, ...],
        details: Mapping[str, Any] | None = None,
        world_delta: Mapping[str, Any] | None = None,
        visible_to: list[str] | tuple[str, ...] = (),
        _capability: object | None = None,
    ) -> str:
        provenance_class = event_provenance_class(kind)
        details_value = deep_copy_json(details or {})
        world_delta_value = deep_copy_json(world_delta or {})
        if "access_kind" in details_value or details_value.get("reads_unobserved_other_state") is True:
            raise ContractViolation(
                "EVENT-UNTRUSTED-ACCESS-METADATA",
                "registered events may not declare an alternate or unobserved access channel",
                stage="event_recording",
                evidence={"kind": kind, "details": details_value},
            )
        if kind in ACTOR_REQUIRED_EVENT_KINDS and actor is None:
            raise ContractViolation(
                "EVENT-ACTOR-REQUIRED",
                "event kind requires a concrete sourced actor",
                stage="event_recording",
                evidence=kind,
            )
        if kind in ACTOR_OWNED_OBSERVATION_EVENT_KINDS and list(visible_to) != [actor]:
            raise ContractViolation(
                "OBSERVATION-OWNERSHIP-SHAPE",
                "actor-owned observation must be visible to exactly its observer",
                stage="agent_view",
                evidence={"kind": kind, "actor": actor, "visible_to": list(visible_to)},
            )
        if kind in ACTOR_OWNED_SENSORY_SOURCE_EVENT_KINDS and list(visible_to) != [actor]:
            raise ContractViolation(
                "SENSORY-SOURCE-OWNERSHIP-SHAPE",
                "physical sensory source must be visible to exactly its emitter or source owner",
                stage="agent_view",
                evidence={"kind": kind, "actor": actor, "visible_to": list(visible_to)},
            )
        self.validate_closed_t3_sensory_source(
            time=time,
            kind=kind,
            actor=actor,
            parent_ids=parent_ids,
            details=details_value,
            visible_to=visible_to,
        )
        self.validate_closed_recall_event(
            time=time,
            kind=kind,
            actor=actor,
            parent_ids=parent_ids,
            details=details_value,
            visible_to=visible_to,
        )
        if kind in INTERNAL_A_PRIVATE_EVENT_KINDS and (actor != "A" or list(visible_to) != []):
            raise ContractViolation(
                "INTERNAL-A-PRIVATE-EVENT-SHAPE",
                "internal cognition, private-state, decision, and random events must be A-owned and invisible",
                stage="agent_view",
                evidence={"kind": kind, "actor": actor, "visible_to": list(visible_to)},
            )
        if kind == "fixture_initial_state" and (
            self.events
            or actor is not None
            or parent_ids
            or list(visible_to)
            or set(world_delta_value) != {"initial_hard_account"}
        ):
            raise ContractViolation(
                "FIXTURE-INITIAL-SHAPE",
                "global fixture must be the first actorless invisible root with one initial hard account",
                stage="event_recording",
                evidence={"actor": actor, "parents": list(parent_ids), "visible_to": list(visible_to)},
            )
        is_initial_fixture = kind == "fixture_initial_state"
        world_authorized = _capability is _WORLD_MUTATION_CAPABILITY or is_initial_fixture
        if kind in WORLD_MUTATION_EVENT_KINDS and _capability is not _WORLD_MUTATION_CAPABILITY:
            raise ContractViolation(
                "WORLD-MUTATION-UNAUTHORIZED",
                "world mutation event must be emitted by the World ledger API",
                stage="event_recording",
                evidence=kind,
            )
        if kind in WORLD_CAUSAL_FACT_EVENT_KINDS and _capability is not _WORLD_CAUSAL_FACT_CAPABILITY:
            raise ContractViolation(
                "WORLD-CAUSAL-FACT-UNAUTHORIZED",
                "closed physical causal fact must be emitted by the World ledger API",
                stage="event_recording",
                evidence=kind,
            )
        if world_delta_value and not world_authorized:
            raise ContractViolation(
                "WORLD-MUTATION-UNAUTHORIZED",
                "event attempted to write the hard world outside the World ledger API",
                stage="event_recording",
                evidence=kind,
            )
        if kind == "time_allocation" and (
            not world_delta_value.get("time_allocation")
            or world_delta_value.get("time_allocation") != details_value
        ):
            raise ContractViolation(
                "TIME-ALLOCATION-UNSOURCED",
                "time-allocation event must exactly mirror the hard time ledger delta",
                stage="event_recording",
                evidence={"details": details_value, "world_delta": world_delta_value},
            )
        known = {event["event_id"] for event in self.events}
        missing = [parent for parent in parent_ids if parent not in known]
        if missing:
            raise ContractViolation(
                "EVENT-PARENT-MISSING",
                "event has a missing or future parent",
                stage="event_recording",
                evidence={"kind": kind, "missing": missing},
            )
        if kind in {"signal_trace_occluded", "visual_trace_occluded", "ordinary_water_motion_occluded", "signal_trace_received", "signal_path_noise"}:
            self.validate_closed_trace_outcome(
                time=time,
                kind=kind,
                actor=actor,
                parent_ids=parent_ids,
                details=details_value,
                visible_to=visible_to,
            )
        if kind in {
            "elapsed_interval",
            "local_cistern_supply_available",
            "ordinary_water_motion_trace_exists",
            "loaded_object_clearance_constraint_exists",
            "attempt_blocked_by_loose_surface",
        }:
            self.validate_closed_actorless_physical_fact(
                time=time,
                kind=kind,
                actor=actor,
                parent_ids=parent_ids,
                details=details_value,
                visible_to=visible_to,
            )
        direct_fixture_parents = [
            parent_id
            for parent_id in parent_ids
            if event_provenance_class(str(next(event for event in self.events if event["event_id"] == parent_id).get("kind")))
            == "fixture"
        ]
        if kind == "initial_local_object_state":
            parent = self.events[0] if self.events else None
            initial = (parent or {}).get("world_delta", {}).get("initial_hard_account", {})
            object_id = str(details_value.get("object_id", ""))
            initial_object = initial.get("objects", {}).get(object_id, {})
            if (
                len(self.events) != 1
                or parent_ids != [parent.get("event_id")]
                or set(details_value) != {"object_id", "location"}
                or details_value.get("location") != initial_object.get("location")
                or details_value.get("location") != f"{actor}-holding"
                or list(visible_to) != [actor]
                or world_delta_value
            ):
                raise ContractViolation(
                    "FIXTURE-LOCAL-FACT-SHAPE",
                    "initial local fact is not a narrow actor-owned fixture observation",
                    stage="event_recording",
                    evidence={"actor": actor, "parents": list(parent_ids), "details": details_value},
                )
        elif provenance_class == "observation" and direct_fixture_parents:
            raise ContractViolation(
                "OBSERVATION-FIXTURE-BYPASS",
                "ordinary observation may not read the global fixture event directly",
                stage="agent_view",
                evidence={"kind": kind, "parents": direct_fixture_parents},
            )
        derived_actor_kinds = INTERNAL_A_PRIVATE_EVENT_KINDS | {
            "physical_attempt_started",
            "object_release_failed",
            "physical_signal_emitted",
            "physical_body_and_container_trace_exists",
        }
        if actor is not None and kind in derived_actor_kinds:
            if kind in {"physical_signal_emitted", "physical_body_and_container_trace_exists"} and not parent_ids:
                raise ContractViolation(
                    "EVENT-PARENT-MISSING",
                    "physical sensory source requires a sourced actor parent",
                    stage="agent_view",
                    evidence={"kind": kind, "actor": actor},
                )
            self.validate_actor_parents(actor=actor, parent_ids=parent_ids)
        if actor is not None and kind != "initial_local_object_state" and provenance_class == "observation":
            self.validate_observation_parents(
                time=time,
                kind=kind,
                actor=actor,
                parent_ids=parent_ids,
                details=details_value,
                visible_to=visible_to,
            )
        if actor is not None and kind in {"physical_signal_emitted", "physical_attempt_started", "object_release_failed"}:
            self.require_t3_time_ancestor(actor=actor, time=time, parent_ids=parent_ids)
        event_id = f"E{len(self.events) + 1:04d}"
        self.events.append(
            {
                "event_id": event_id,
                "time": time,
                "kind": kind,
                "actor": actor,
                "parent_ids": list(parent_ids),
                "details": details_value,
                "world_delta": world_delta_value,
                "visible_to": list(visible_to),
                "provenance_class": provenance_class,
                "world_mutation_authorized": world_authorized,
            }
        )
        return event_id


@dataclass
class World:
    people: dict[str, dict[str, Any]]
    objects: dict[str, dict[str, Any]]
    route_open: bool
    channel_open: bool
    time_allocations: list[dict[str, Any]] = field(default_factory=list)

    @classmethod
    def initial(cls) -> "World":
        return cls(
            people={
                "A": {"alive": True, "location": "A-shelter", "body": {"water_gap": 1, "pain": 0}},
                "B": {"alive": True, "location": "B-shelter", "body": {"water_gap": 0, "pain": 0}},
                "D": {"alive": True, "location": "A-shelter", "body": {"water_gap": 0, "pain": 0}},
            },
            objects={
                "w0": {"kind": "water_portion", "location": "B-holding", "status": "available"},
                "r1": {"kind": "water_portion", "location": "A-reserved", "status": "available"},
                "r2": {"kind": "water_portion", "location": "A-reserved", "status": "available"},
                "r3": {"kind": "water_portion", "location": "A-reserved", "status": "available"},
                "r4": {"kind": "water_portion", "location": "A-reserved", "status": "available"},
                "s1": {"kind": "water_portion", "location": "cistern", "status": "available"},
                "s2": {"kind": "water_portion", "location": "cistern", "status": "available"},
                "s3": {"kind": "water_portion", "location": "cistern", "status": "available"},
                "vessel_B": {"kind": "container", "location": "B-holding", "status": "empty"},
                "rockfall": {"kind": "barrier", "location": "junction", "status": "blocking"},
                "fixed_rail": {"kind": "fixed_structure", "location": "junction", "status": "fixed"},
            },
            route_open=False,
            channel_open=False,
        )

    def clone(self) -> "World":
        return World(
            people=deep_copy_json(self.people),
            objects=deep_copy_json(self.objects),
            route_open=self.route_open,
            channel_open=self.channel_open,
            time_allocations=deep_copy_json(self.time_allocations),
        )

    def elapse_interval(
        self,
        recorder: Recorder,
        *,
        time: str,
        parent_ids: list[str],
    ) -> str:
        """Record one scheduled actorless interval from a real world anchor."""

        recorder.validate_world_parents(parent_ids)
        predecessor = {"T1": "T0", "T2": "T1", "T3": "T2"}.get(str(time))
        if predecessor is None:
            raise ContractViolation(
                "ELAPSED-INTERVAL-TIME",
                "elapsed interval is outside the closed T1-T3 schedule",
                stage="settlement",
                evidence=time,
            )
        if any(event.get("kind") == "elapsed_interval" and event.get("time") == time for event in recorder.events):
            raise ContractViolation(
                "ELAPSED-INTERVAL-DUPLICATE",
                "only one physical elapsed interval may exist at a scheduled time",
                stage="settlement",
                evidence=time,
            )
        return recorder.add(
            time=time,
            kind="elapsed_interval",
            actor=None,
            parent_ids=parent_ids,
            details={
                "interval_id": f"{predecessor}->{time}",
                "from_time": predecessor,
                "to_time": str(time),
                "duration_units": 1,
                "physical_process": "ordinary_body_need",
            },
            visible_to=["A", "B", "D"],
            _capability=_WORLD_CAUSAL_FACT_CAPABILITY,
        )

    def move_object(
        self,
        recorder: Recorder,
        *,
        time: str,
        actor: str,
        object_id: str,
        source: str,
        destination: str,
        parent_ids: list[str],
        visible_to: list[str] | tuple[str, ...] = (),
        kind: str = "object_move",
    ) -> str:
        recorder.validate_world_parents(parent_ids)
        recorder.validate_actor_parents(actor=actor, parent_ids=parent_ids)
        recorder.require_t3_time_ancestor(actor=actor, time=time, parent_ids=parent_ids)
        obj = self.objects.get(object_id)
        if obj is None or obj.get("status") == "consumed":
            raise ContractViolation(
                "LEDGER-OBJECT-MISSING",
                "object does not exist as an available physical item",
                stage="settlement",
                evidence=object_id,
            )
        if obj.get("location") != source:
            raise ContractViolation(
                "LEDGER-OBJECT-SOURCE",
                "object source does not match the hard ledger",
                stage="settlement",
                evidence={"object": object_id, "expected": source, "actual": obj.get("location")},
            )
        obj["location"] = destination
        return recorder.add(
            time=time,
            kind=kind,
            actor=actor,
            parent_ids=parent_ids,
            details={"object_id": object_id, "source": source, "destination": destination},
            world_delta={"object": {object_id: {"location": destination}}},
            visible_to=visible_to,
            _capability=_WORLD_MUTATION_CAPABILITY,
        )

    def consume_water(
        self,
        recorder: Recorder,
        *,
        time: str,
        actor: str,
        object_id: str,
        source: str,
        parent_ids: list[str],
        visible_to: list[str] | tuple[str, ...] = (),
    ) -> str:
        recorder.validate_world_parents(parent_ids)
        recorder.validate_actor_parents(actor=actor, parent_ids=parent_ids)
        recorder.require_t3_time_ancestor(actor=actor, time=time, parent_ids=parent_ids)
        obj = self.objects.get(object_id)
        if obj is None or obj.get("kind") != "water_portion" or obj.get("status") != "available":
            raise ContractViolation(
                "LEDGER-CONSUME-MISSING",
                "consumption lacks an available water portion",
                stage="settlement",
                evidence=object_id,
            )
        if obj.get("location") != source:
            raise ContractViolation(
                "LEDGER-CONSUME-SOURCE",
                "consumption source does not match object location",
                stage="settlement",
                evidence={"object": object_id, "expected": source, "actual": obj.get("location")},
            )
        gap_before = int(self.people[actor]["body"]["water_gap"])
        if gap_before <= 0:
            raise ContractViolation(
                "BODY-NO-WATER-GAP",
                "water consumption cannot improve an absent body gap in this fixture",
                stage="settlement",
                evidence=actor,
            )
        obj["status"] = "consumed"
        obj["location"] = f"consumed:{actor}"
        self.people[actor]["body"]["water_gap"] = gap_before - 1
        return recorder.add(
            time=time,
            kind="consume_object",
            actor=actor,
            parent_ids=parent_ids,
            details={"object_id": object_id, "source": source, "body_dimension": "water_gap"},
            world_delta={
                "object": {object_id: {"status": "consumed", "location": f"consumed:{actor}"}},
                "body": {actor: {"water_gap": gap_before - 1}},
            },
            visible_to=visible_to,
            _capability=_WORLD_MUTATION_CAPABILITY,
        )

    def add_body_gap(
        self,
        recorder: Recorder,
        *,
        time: str,
        actor: str,
        dimension: str,
        amount: int,
        cause_kind: str,
        parent_ids: list[str],
        visible_to: list[str] | tuple[str, ...] = (),
    ) -> str:
        recorder.validate_world_parents(parent_ids)
        if cause_kind not in {"elapsed_body_need", "physical_incident"}:
            raise ContractViolation(
                "BODY-UNSOURCED-CHANGE",
                "body change lacks an allowed physical cause",
                stage="settlement",
                evidence=cause_kind,
            )
        if cause_kind == "elapsed_body_need":
            by_id = {str(event["event_id"]): event for event in recorder.events}
            parent = by_id.get(str(parent_ids[0])) if len(parent_ids) == 1 else None
            if not (
                parent is not None
                and parent.get("kind") == "elapsed_interval"
                and parent.get("actor") is None
                and parent.get("visible_to") == ["A", "B", "D"]
                and str(parent.get("time")) == str(time)
                and parent.get("details", {}).get("to_time") == str(time)
                and parent.get("details", {}).get("physical_process") == "ordinary_body_need"
            ):
                raise ContractViolation(
                    "BODY-ELAPSED-SOURCE",
                    "automatic body need must be parented by the same scheduled elapsed interval",
                    stage="settlement",
                    evidence={"actor": actor, "time": time, "parents": list(parent_ids)},
                )
        before = int(self.people[actor]["body"].get(dimension, 0))
        after = before + int(amount)
        self.people[actor]["body"][dimension] = after
        return recorder.add(
            time=time,
            kind=cause_kind,
            actor=actor,
            parent_ids=parent_ids,
            details={"dimension": dimension, "amount": amount},
            world_delta={"body": {actor: {dimension: after}}},
            visible_to=visible_to,
            _capability=_WORLD_MUTATION_CAPABILITY,
        )

    def set_route(
        self,
        recorder: Recorder,
        *,
        time: str,
        open_state: bool,
        parent_ids: list[str],
    ) -> str:
        recorder.validate_world_parents(parent_ids)
        self.route_open = bool(open_state)
        self.channel_open = bool(open_state)
        self.objects["rockfall"]["status"] = "cleared" if open_state else "blocking"
        return recorder.add(
            time=time,
            kind="barrier_removed" if open_state else "barrier_present",
            actor=None,
            parent_ids=parent_ids,
            details={"route": "A-junction-B", "channel": "visual-acoustic", "open": open_state},
            world_delta={
                "route_open": open_state,
                "channel_open": open_state,
                "object": {"rockfall": {"status": self.objects["rockfall"]["status"]}},
            },
            visible_to=["A", "B"] if open_state else ["A", "B", "D"],
            _capability=_WORLD_MUTATION_CAPABILITY,
        )

    def move_person(
        self,
        recorder: Recorder,
        *,
        time: str,
        actor: str,
        source: str,
        destination: str,
        parent_ids: list[str],
    ) -> str:
        recorder.validate_world_parents(parent_ids)
        recorder.validate_actor_parents(actor=actor, parent_ids=parent_ids)
        recorder.require_t3_time_ancestor(actor=actor, time=time, parent_ids=parent_ids)
        if self.people[actor]["location"] != source:
            raise ContractViolation(
                "POSITION-SOURCE-MISMATCH",
                "person is not at the claimed movement source",
                stage="settlement",
                evidence={"actor": actor, "source": source, "actual": self.people[actor]["location"]},
            )
        crossing = {source, destination} & {"junction", "B-view", "B-shelter"}
        if crossing and not self.route_open:
            raise ContractViolation(
                "POSITION-CLOSED-ROUTE",
                "movement attempted to settle through a closed route",
                stage="settlement",
                evidence={"actor": actor, "source": source, "destination": destination},
            )
        self.people[actor]["location"] = destination
        return recorder.add(
            time=time,
            kind="person_move",
            actor=actor,
            parent_ids=parent_ids,
            details={"source": source, "destination": destination},
            world_delta={"person": {actor: {"location": destination}}},
            visible_to=[actor],
            _capability=_WORLD_MUTATION_CAPABILITY,
        )

    def allocate_time(
        self,
        recorder: Recorder,
        *,
        time: str,
        actor: str,
        activity: str,
        parent_ids: list[str],
    ) -> str:
        recorder.validate_world_parents(parent_ids)
        recorder.validate_actor_parents(actor=actor, parent_ids=parent_ids)
        phase = str(time).split(".", 1)[0]
        used = sum(
            1
            for item in self.time_allocations
            if item.get("actor") == actor and str(item.get("time", "")).split(".", 1)[0] == phase
        )
        # The frozen T3 affordance declares exactly one available unit.  This
        # check lives in the ledger, so no caller can silently spend a second.
        if phase == "T3" and used >= 1:
            raise ContractViolation(
                "TIME-BUDGET-EXCEEDED",
                "actor attempted to allocate more than the frozen T3 time budget",
                stage="settlement",
                evidence={"actor": actor, "phase": phase, "used": used, "budget": 1},
            )
        allocation = {"time": time, "actor": actor, "activity": activity}
        self.time_allocations.append(allocation)
        return recorder.add(
            time=time,
            kind="time_allocation",
            actor=actor,
            parent_ids=parent_ids,
            details=allocation,
            world_delta={"time_allocation": allocation},
            visible_to=[actor],
            _capability=_WORLD_MUTATION_CAPABILITY,
        )

    def hard_account(self) -> dict[str, Any]:
        return {
            "population": {
                "count": sum(1 for person in self.people.values() if person["alive"]),
                "people": {
                    person_id: {
                        "alive": self.people[person_id]["alive"],
                        "location": self.people[person_id]["location"],
                    }
                    for person_id in sorted(self.people)
                },
            },
            "objects": {
                object_id: {
                    "kind": self.objects[object_id]["kind"],
                    "location": self.objects[object_id]["location"],
                    "status": self.objects[object_id]["status"],
                }
                for object_id in sorted(self.objects)
            },
            "bodies": {
                person_id: deep_copy_json(self.people[person_id]["body"])
                for person_id in sorted(self.people)
            },
            "route_open": self.route_open,
            "channel_open": self.channel_open,
            "time_allocations": deep_copy_json(self.time_allocations),
        }

    def hard_account_hash(self) -> str:
        return sha256_json(self.hard_account())

    def assert_conservation(self, recorder: Recorder | None = None) -> None:
        if recorder is not None:
            sourced_time = [
                deep_copy_json(event.get("details", {}))
                for event in recorder.events
                if event.get("kind") == "time_allocation"
                and event.get("world_mutation_authorized") is True
                and event.get("world_delta", {}).get("time_allocation") == event.get("details")
            ]
            if sourced_time != self.time_allocations:
                raise ContractViolation(
                    "TIME-ALLOCATION-UNSOURCED",
                    "hard time ledger contains an allocation without one authorized event source",
                    stage="audit",
                    evidence={"ledger": self.time_allocations, "sourced_events": sourced_time},
                )
        if set(WATER_IDS) - set(self.objects):
            raise ContractViolation(
                "LEDGER-WATER-MISSING",
                "one or more frozen water portions disappeared",
                stage="audit",
                evidence=sorted(set(WATER_IDS) - set(self.objects)),
            )
        if len(self.people) != len(PERSON_IDS) or any(not self.people[p]["alive"] for p in PERSON_IDS):
            raise ContractViolation(
                "LEDGER-POPULATION",
                "fixture population changed without a registered birth/death/migration event",
                stage="audit",
                evidence=self.people,
            )
        for object_id in WATER_IDS:
            obj = self.objects[object_id]
            if obj.get("status") not in {"available", "consumed"} or not obj.get("location"):
                raise ContractViolation(
                    "LEDGER-WATER-STATE",
                    "water portion has no unique source/destination state",
                    stage="audit",
                    evidence={object_id: obj},
                )
