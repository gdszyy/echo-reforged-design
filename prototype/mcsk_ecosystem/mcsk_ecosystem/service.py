"""Evidence-preserving business adapter for the local Web observer.

The HTTP server deliberately knows nothing about the simulation.  This module
is the boundary that combines deterministic replay, independent analysis, and
grounded narrative into JSON-friendly read models.  Subject drill-downs use a
separate projection path: another actor's private records are never returned,
and an observed world event is represented by the observer's recorded
projection rather than by the authoritative world payload.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .analysis import compute_metrics, detect_macro_patterns
from .civilization import carried_mass, observable_world_payload, resolve_object_context
from .civilization_recognition import recognize_civilization_patterns
from .canonical import sha256_json
from .engine import EcosystemEngine
from .errors import ContractViolation, PrivacyViolation
from .game_read import project_game_events, project_game_snapshot
from .model import validate_config
from .narrative import person_story as render_person_story
from .narrative import world_story as render_world_story
from .storage import LoadedArchive, RunArchive


SERVICE_SCHEMA_VERSION = "mcsk-ecosystem-observer-service-v1"
MAX_COMPARE_TICK = 100_000


def _require_tick(value: Any, label: str = "tick") -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ContractViolation(f"{label} must be a non-negative integer")
    return value


def _event_ids(value: Any, known_ids: set[str]) -> list[str]:
    """Collect only real event IDs from a nested read model."""

    found: set[str] = set()

    def visit(item: Any) -> None:
        if isinstance(item, Mapping):
            for key, child in item.items():
                if key == "event_id" and isinstance(child, str) and child in known_ids:
                    found.add(child)
                elif (key == "event_ids" or key.endswith("_event_ids")) and isinstance(child, list):
                    found.update(entry for entry in child if isinstance(entry, str) and entry in known_ids)
                visit(child)
        elif isinstance(item, (list, tuple)):
            for child in item:
                visit(child)

    visit(value)
    return sorted(found)


def _numeric_delta(before: Any, after: Any) -> Any:
    """Return a compact recursive delta for stable quantitative projections."""

    if (
        isinstance(before, int)
        and not isinstance(before, bool)
        and isinstance(after, int)
        and not isinstance(after, bool)
    ):
        return after - before
    if isinstance(before, Mapping) and isinstance(after, Mapping):
        result: dict[str, Any] = {}
        for key in sorted(set(before).intersection(after)):
            child = _numeric_delta(before[key], after[key])
            if child not in ({}, 0, None):
                result[str(key)] = child
        return result
    return None


@dataclass(frozen=True)
class _Source:
    run_id: str
    config: dict[str, Any]
    events: tuple[dict[str, Any], ...]
    manifest: dict[str, Any] | None = None


@dataclass(frozen=True)
class _View:
    run_id: str
    tick: int
    config: dict[str, Any]
    events: tuple[dict[str, Any], ...]
    engine: EcosystemEngine
    manifest: dict[str, Any] | None

    @property
    def event_index(self) -> dict[str, dict[str, Any]]:
        return {event["event_id"]: event for event in self.events}


@dataclass(frozen=True)
class _ExperimentReport:
    """Immutable Web report plus the exact ledger that supports it."""

    run_id: str
    source: _Source
    payload: dict[str, Any]
    evidence_event_ids: frozenset[str]


class EcosystemObserverService:
    """Concrete implementation of :class:`server.ObserverService`.

    ``allow_advance`` is false for archived results.  It is intentionally not
    inferred from the presence of an engine: an archived run is reconstructed
    in an engine for replay but remains immutable unless a trusted caller
    explicitly constructs a resumable service.
    """

    def __init__(
        self,
        engine: EcosystemEngine | None = None,
        *,
        run_id: str = "live",
        allow_advance: bool = True,
        manifest: Mapping[str, Any] | None = None,
        archives: Mapping[str, str | Path | RunArchive] | None = None,
    ) -> None:
        if not isinstance(run_id, str) or not run_id:
            raise ContractViolation("run_id must be a non-empty string")
        if not isinstance(allow_advance, bool):
            raise ContractViolation("allow_advance must be boolean")
        self._engine = EcosystemEngine.create() if engine is None else engine
        validate_config(self._engine.config)
        self._run_id = run_id
        self._allow_advance = allow_advance
        self._manifest = None if manifest is None else deepcopy(dict(manifest))
        self._archives: dict[str, _Source] = {}
        self._experiment_reports: dict[str, _ExperimentReport] = {}
        for archive_id, archive in (archives or {}).items():
            self.register_archive(archive_id, archive)

    @classmethod
    def from_archive(
        cls,
        archive: str | Path | RunArchive,
        *,
        run_id: str | None = None,
        resumable: bool = False,
    ) -> "EcosystemObserverService":
        """Load a fully verified archive as the primary observer source."""

        loaded = (archive if isinstance(archive, RunArchive) else RunArchive(archive)).load()
        selected_id = run_id or loaded.manifest["experiment_id"]
        engine = EcosystemEngine.from_events(loaded.config, loaded.events)
        return cls(
            engine,
            run_id=selected_id,
            allow_advance=resumable,
            manifest=loaded.manifest,
        )

    def register_archive(
        self, run_id: str, archive: str | Path | RunArchive
    ) -> dict[str, Any]:
        """Attach a verified comparison source; this is not exposed over HTTP."""

        if not isinstance(run_id, str) or not run_id or run_id == self._run_id:
            raise ContractViolation("archive run_id must be non-empty and distinct from the primary run")
        loaded: LoadedArchive = (
            archive if isinstance(archive, RunArchive) else RunArchive(archive)
        ).load()
        source = _Source(
            run_id=run_id,
            config=deepcopy(loaded.config),
            events=tuple(deepcopy(list(loaded.events))),
            manifest=deepcopy(loaded.manifest),
        )
        self._archives[run_id] = source
        return deepcopy(loaded.manifest)

    def register_experiment_report(self, experiment: Any) -> dict[str, Any]:
        """Register a report against a private, immutable copy of its run.

        Event identifiers are not globally unique across deterministic runs.
        The report therefore publishes structured ``evidence_refs`` and keeps
        the supporting ledger under its own ``run_id``.  The corresponding
        drill-down method never searches the primary run or another report.
        """

        run_id = getattr(experiment, "experiment_id", None)
        engine = getattr(experiment, "primary", None)
        if not isinstance(run_id, str) or not run_id:
            raise ContractViolation("experiment report run_id must be a non-empty string")
        if run_id in self._experiment_reports:
            raise ContractViolation(f"experiment report run_id is already registered: {run_id}")
        if not isinstance(engine, EcosystemEngine):
            raise ContractViolation("experiment report primary must be an EcosystemEngine")

        source = _Source(
            run_id=run_id,
            config=deepcopy(engine.config),
            events=tuple(engine.journal.export()),
        )
        known_ids = {event["event_id"] for event in source.events}
        checks: list[dict[str, Any]] = []
        for check in getattr(experiment, "checks", ()):
            converter = getattr(check, "to_dict", None)
            if not callable(converter):
                raise ContractViolation("experiment report checks must provide to_dict()")
            item = deepcopy(converter())
            if not isinstance(item, dict):
                raise ContractViolation("experiment report check projection must be an object")
            item["evidence_event_ids"] = _event_ids(item, known_ids)
            item["evidence_refs"] = [
                {"run_id": run_id, "event_id": event_id}
                for event_id in item["evidence_event_ids"]
            ]
            checks.append(item)

        statuses = [item.get("status") for item in checks]
        if not statuses or any(status not in {"PASS", "FAIL", "INCONCLUSIVE"} for status in statuses):
            verdict = "INCONCLUSIVE"
        elif "FAIL" in statuses:
            verdict = "FAIL"
        elif "INCONCLUSIVE" in statuses:
            verdict = "INCONCLUSIVE"
        else:
            verdict = "PASS"

        story = render_world_story(source.events, max_claims=12)
        sentences: list[dict[str, Any]] = []
        for sentence in story["sentences"]:
            event_ids = _event_ids(sentence, known_ids)
            if not event_ids:
                continue
            projected = deepcopy(sentence)
            projected["evidence_event_ids"] = event_ids
            projected["evidence_refs"] = [
                {"run_id": run_id, "event_id": event_id}
                for event_id in event_ids
            ]
            sentences.append(projected)

        evidence_event_ids = sorted(
            set(_event_ids(checks, known_ids))
            | {event_id for sentence in sentences for event_id in sentence["evidence_event_ids"]}
        )
        journal_digest = engine.journal.digest()
        state_hash = engine.reducer.snapshot_hash()
        report_body = {
            "schema_version": "mcsk-ecosystem-web-experiment-report-v1",
            "experiment_id": run_id,
            "run_id": run_id,
            "title": str(getattr(experiment, "title", run_id)),
            "hypothesis": str(getattr(experiment, "hypothesis", "")),
            "verdict": verdict,
            "verdict_scope": "declared_runtime_checks",
            "natural_language_summary": (
                f"{run_id} 的 {len(checks)} 项运行时机制检查汇总为 {verdict}；"
                "以下句子仅陈述该独立运行账本中可逐条下钻的已结算事实。"
            ),
            "sentences": sentences,
            "checks": checks,
            "evidence_event_ids": evidence_event_ids,
            "evidence_refs": [
                {"run_id": run_id, "event_id": event_id}
                for event_id in evidence_event_ids
            ],
            "run_commitment": {
                "journal_digest": journal_digest,
                "state_hash": state_hash,
                "event_count": len(source.events),
                "tick": source.events[-1]["tick"],
                "head_event_id": source.events[-1]["event_id"],
                "head_event_hash": source.events[-1]["event_hash"],
            },
        }
        report_hash = sha256_json(report_body)
        manifest_body = {
            "schema_version": "mcsk-ecosystem-web-report-manifest-v1",
            "run_id": run_id,
            "report_hash": report_hash,
            "journal_digest": journal_digest,
            "state_hash": state_hash,
            "event_count": len(source.events),
            "tick": source.events[-1]["tick"],
        }
        manifest_hash = sha256_json(manifest_body)
        payload = {
            **report_body,
            "report_hash": report_hash,
            "manifest_hash": manifest_hash,
            "artifact_integrity": {
                "verified": True,
                "verification_kind": "runtime-replay-and-canonical-hash",
                "archive_verified": False,
                "report_hash": report_hash,
                "manifest_hash": manifest_hash,
                "manifest": manifest_body,
            },
        }
        registered = _ExperimentReport(
            run_id=run_id,
            source=source,
            payload=deepcopy(payload),
            evidence_event_ids=frozenset(evidence_event_ids),
        )
        # Replay the copied source before publishing the integrity flag.  This
        # proves the report is tied to a self-contained ledger, not the live
        # engine object passed by the caller.
        replayed = self._replay(source, None)
        if (
            replayed.engine.journal.digest() != journal_digest
            or replayed.engine.reducer.snapshot_hash() != state_hash
            or sha256_json(report_body) != report_hash
            or sha256_json(manifest_body) != manifest_hash
        ):
            raise ContractViolation("experiment report runtime integrity verification failed")
        self._experiment_reports[run_id] = registered
        return deepcopy(payload)

    def _experiment_report_index(self) -> list[dict[str, Any]]:
        return [
            deepcopy(self._experiment_reports[run_id].payload)
            for run_id in sorted(self._experiment_reports)
        ]

    def _live_commitment(self) -> tuple[int, str, str]:
        return (
            self._engine.current_tick,
            self._engine.journal.digest(),
            sha256_json(self._engine.state),
        )

    @contextmanager
    def _read_guard(self):
        before = self._live_commitment()
        try:
            yield
        finally:
            if self._live_commitment() != before:
                raise ContractViolation("observer read path modified the live ecosystem")

    def _primary_source(self) -> _Source:
        return _Source(
            run_id=self._run_id,
            config=deepcopy(self._engine.config),
            events=tuple(self._engine.journal.export()),
            manifest=deepcopy(self._manifest),
        )

    @staticmethod
    def _replay(source: _Source, tick: int | None) -> _View:
        last_tick = source.events[-1]["tick"]
        target = last_tick if tick is None else _require_tick(tick)
        if target > last_tick:
            raise ContractViolation(
                f"requested tick {target} is beyond run {source.run_id} at tick {last_tick}"
            )
        events = tuple(deepcopy(event) for event in source.events if event["tick"] <= target)
        if not events:
            raise ContractViolation("the selected run has no root event at this tick")
        replayed = EcosystemEngine.from_events(source.config, events)
        return _View(
            run_id=source.run_id,
            tick=target,
            config=deepcopy(source.config),
            events=events,
            engine=replayed,
            manifest=deepcopy(source.manifest),
        )

    def _view(self, tick: int | None) -> _View:
        return self._replay(self._primary_source(), tick)

    def game_snapshot(
        self,
        scene_id: str | None = None,
        step: int | None = None,
    ) -> dict[str, Any]:
        """Return the versioned game-facing projection at one World Step."""

        with self._read_guard():
            view = self._view(step)
            state = view.engine.reducer.snapshot()
            return project_game_snapshot(
                run_id=view.run_id,
                config=view.config,
                events=view.events,
                state=state,
                selected_scene_id=scene_id,
            )

    def game_events(
        self,
        after_sequence: int = 0,
        limit: int = 100,
    ) -> dict[str, Any]:
        """Return one raw-sequence cursor page of public game events."""

        with self._read_guard():
            source = self._primary_source()
            return project_game_events(
                run_id=source.run_id,
                config=source.config,
                events=source.events,
                after_sequence=after_sequence,
                limit=limit,
            )

    @staticmethod
    def _state_projection(view: _View) -> dict[str, Any]:
        metrics = compute_metrics(view.events, view.engine.reducer)
        macro = detect_macro_patterns(view.events)
        known = set(view.event_index)
        root_id = view.events[0]["event_id"]
        population_evidence = sorted(
            {root_id}
            | set(metrics["population"]["birth_event_ids"])
            | set(metrics["population"]["death_event_ids"])
            | set(metrics["population"]["growth_event_ids"])
        )
        movement_evidence = sorted(
            {root_id} | set(metrics["movement"]["evidence_event_ids"])
        )
        resource_evidence = sorted(
            {root_id} | set(metrics["resources"]["flows"]["all_transfers"]["evidence_event_ids"])
        )
        metrics["population"]["evidence_event_ids"] = population_evidence
        metrics["locations"]["evidence_event_ids"] = movement_evidence
        metrics["resources"]["evidence_event_ids"] = resource_evidence
        evidence = _event_ids({"metrics": metrics, "macro": macro}, known)
        return {
            "schema_version": SERVICE_SCHEMA_VERSION,
            "run": {
                "experiment_id": view.run_id,
                "seed": view.config["seed"],
                "config_hash": view.events[0]["payload"]["config_hash"],
                "manifest_hash": None if view.manifest is None else view.manifest.get("manifest_hash"),
            },
            "tick": view.tick,
            "as_of_tick": view.tick,
            "truth_scope": "settled_world_facts_with_explicit_audit_aggregates",
            "journal": {
                "event_count": len(view.events),
                "head_event_id": view.events[-1]["event_id"],
                "head_hash": view.events[-1]["event_hash"],
                "digest": view.engine.journal.digest(),
            },
            "state_hash": sha256_json(view.engine.state),
            "population": deepcopy(metrics["population"]),
            "locations": deepcopy(metrics["locations"]),
            "resources": deepcopy(metrics["resources"]),
            "movement": deepcopy(metrics["movement"]),
            "metrics": metrics,
            "macro_patterns": macro,
            "drilldown_event_ids": evidence,
        }

    def world_summary(self, tick: int | None) -> dict[str, Any]:
        with self._read_guard():
            return self._state_projection(self._view(tick))

    def world_story(self, tick: int | None) -> dict[str, Any]:
        with self._read_guard():
            view = self._view(tick)
            story = render_world_story(view.events, as_of=view.tick)
            story["run"] = {"experiment_id": view.run_id, "seed": view.config["seed"]}
            story["truth_scope"] = "settled_world_facts"
            story["drilldown_event_ids"] = _event_ids(story, set(view.event_index))
            story.pop("story_hash", None)
            story["story_hash"] = sha256_json(story)
            return story

    def people(self, tick: int | None) -> dict[str, Any]:
        with self._read_guard():
            view = self._view(tick)
            state = view.engine.state
            root_id = view.events[0]["event_id"]
            people: list[dict[str, Any]] = []
            for actor_id, actor in sorted(state["actors"].items()):
                account = state["accounts"][actor["account_id"]]
                evidence_id = state["last_fact_by_actor"].get(actor_id, root_id)
                people.append(
                    {
                        **deepcopy(actor),
                        "balances": deepcopy(account["balances"]),
                        "world_fact_evidence_event_ids": [evidence_id],
                    }
                )
            return {
                "schema_version": SERVICE_SCHEMA_VERSION,
                "run_id": view.run_id,
                "as_of_tick": view.tick,
                "truth_scope": "audit_world_facts_not_subject_knowledge",
                "people": people,
                "drilldown_event_ids": sorted(
                    {event_id for person in people for event_id in person["world_fact_evidence_event_ids"]}
                ),
            }

    @staticmethod
    def _civilization_audit_projection(view: _View) -> dict[str, Any]:
        state = view.engine.state
        if "objects" not in state:
            return {
                "schema_version": SERVICE_SCHEMA_VERSION,
                "run_id": view.run_id,
                "as_of_tick": view.tick,
                "enabled": False,
                "truth_scope": "civilization_layer_not_enabled",
                "physical": {"objects": [], "spaces": [], "public_expressions": []},
                "actor_private_audit": [],
                "drilldown_event_ids": [],
            }
        root_id = view.events[0]["event_id"]
        sequence_by_id = {
            event["event_id"]: event["sequence"] for event in view.events
        }

        def payload_contains(value: Any, reference: str) -> bool:
            if value == reference:
                return True
            if isinstance(value, Mapping):
                return any(payload_contains(child, reference) for child in value.values())
            if isinstance(value, (list, tuple)):
                return any(payload_contains(child, reference) for child in value)
            return False

        def physical_evidence(
            references: set[str], kinds: set[str]
        ) -> list[str]:
            return [
                event["event_id"]
                for event in view.events
                if event["scope"] == "world"
                and event["kind"] in kinds
                and any(payload_contains(event["payload"], reference) for reference in references)
            ]

        def ordered_union(*groups: list[str]) -> list[str]:
            return sorted(
                {event_id for group in groups for event_id in group},
                key=lambda event_id: sequence_by_id[event_id],
            )

        object_field_evidence: dict[str, dict[str, list[str]]] = {}
        objects: list[dict[str, Any]] = []
        for object_id, item in sorted(state["objects"].items()):
            location = item["location"]
            resolved_context = resolve_object_context(state, object_id)
            holder = resolved_context["carrier_actor_id"]
            context_refs = {object_id}
            context_object_id = object_id
            seen_context_objects = {object_id}
            while True:
                context_location = state["objects"][context_object_id]["location"]
                context_kind = context_location["kind"]
                context_ref = context_location["id"]
                context_refs.add(context_ref)
                if context_kind != "inside_object":
                    break
                if context_ref in seen_context_objects:
                    raise ContractViolation("object evidence context contains a containment cycle")
                seen_context_objects.add(context_ref)
                context_object_id = context_ref

            seed_evidence = physical_evidence(
                {object_id}, {"physical_object_seeded"}
            )
            relocation_evidence = physical_evidence(
                {object_id}, {"object_relocated"}
            )
            state_evidence = physical_evidence(
                {object_id}, {"object_state_changed"}
            )
            block_evidence = physical_evidence(
                {object_id}, {"body_block_changed"}
            )
            context_evidence = physical_evidence(
                context_refs,
                {
                    "physical_object_seeded",
                    "physical_actor_seeded",
                    "physical_space_seeded",
                    "object_relocated",
                    "actor_space_changed",
                },
            )
            fields = {
                "identity_mass_capacity_kind": seed_evidence,
                "physical_location_and_resolved_context": ordered_union(
                    seed_evidence, context_evidence
                ),
                "actual_holder_actor_id": ordered_union(
                    seed_evidence, context_evidence
                ),
                "actual_custodian_actor_id": ordered_union(
                    seed_evidence, relocation_evidence
                ),
                "open_locked_and_key": ordered_union(
                    seed_evidence, state_evidence
                ),
                "trace_medium_and_marks": seed_evidence,
                "body_blocker_actor_id": ordered_union(
                    seed_evidence, block_evidence
                ),
            }
            object_field_evidence[object_id] = fields
            object_evidence = ordered_union(*fields.values())
            if not object_evidence:
                object_evidence = [state["last_fact_by_object"].get(object_id, root_id)]
            objects.append(
                {
                    "object_id": object_id,
                    "display_name": item["display_name"],
                    "object_kind": item["object_kind"],
                    "mass_u64": item["mass_u64"],
                    "capacity_u64": item["capacity_u64"],
                    "physical_location": deepcopy(location),
                    "resolved_context": resolved_context,
                    "actual_holder_actor_id": holder,
                    "actual_custodian_actor_id": item["custodian_actor_id"],
                    "open": item["open"],
                    "locked": item["locked"],
                    "key_object_id": item["key_object_id"],
                    "trace_medium": item["trace_medium"],
                    "mark_tokens": deepcopy(item["mark_tokens"]),
                    "body_blocker_actor_id": state["body_blocks"].get(object_id),
                    "field_evidence_event_ids": deepcopy(fields),
                    "evidence_event_ids": object_evidence,
                }
            )
        spaces: list[dict[str, Any]] = []
        for space_id, space in sorted(state["spaces"].items()):
            portal = state["objects"][space["portal_object_id"]]
            occupants = sorted(
                actor_id
                for actor_id, actor in state["actors"].items()
                if actor["alive"] and actor.get("space_id") == space_id
            )
            space_seed_evidence = physical_evidence(
                {space_id}, {"physical_space_seeded"}
            )
            occupancy_evidence = physical_evidence(
                {space_id}, {"physical_actor_seeded", "actor_space_changed"}
            )
            portal_fields = object_field_evidence[space["portal_object_id"]]
            space_fields = {
                "identity_parent_capacity_portal": space_seed_evidence,
                "occupant_actor_ids": ordered_union(
                    space_seed_evidence, occupancy_evidence
                ),
                "portal_open_locked_and_blocker": ordered_union(
                    portal_fields["open_locked_and_key"],
                    portal_fields["body_blocker_actor_id"],
                ),
            }
            spaces.append(
                {
                    **deepcopy(space),
                    "occupant_actor_ids": occupants,
                    "portal_physical_state": {
                        "open": portal["open"],
                        "locked": portal["locked"],
                        "body_blocker_actor_id": state["body_blocks"].get(portal["object_id"]),
                    },
                    "field_evidence_event_ids": deepcopy(space_fields),
                    "evidence_event_ids": ordered_union(*space_fields.values()),
                }
            )
        expressions = [
            {
                "event_id": event["event_id"],
                "tick": event["tick"],
                "sender_actor_id": event["payload"].get("sender_actor_id"),
                "recipient_actor_id": event["payload"].get("recipient_actor_id"),
                "physical_form": event["payload"].get("physical_form"),
                "operation_domain": event["payload"].get("operation_domain"),
                "location_id": event["location_id"],
                "space_id": event["payload"].get("space_id"),
                "source_identity_visible": event["payload"].get(
                    "source_identity_visible"
                ),
                "evidence_event_ids": [event["event_id"]],
            }
            for event in view.events
            if event["kind"] == "signal_emitted"
        ]
        private_audit: list[dict[str, Any]] = []
        for actor_id, private in sorted(state["private"].items()):
            claims = [deepcopy(record) for records in private["claim_versions"].values() for record in records]
            memories = [deepcopy(record) for record in private["practice_memories"].values()]
            expectations = [deepcopy(record) for record in private["response_expectations"].values()]
            stances = [deepcopy(record) for record in private["stances"].values()]
            preparations = deepcopy(private["prepared_actions"])
            private_audit.append(
                {
                    "actor_id": actor_id,
                    "knowledge": {
                        "known_world_event_ids": deepcopy(private["known_world_event_ids"]),
                        "known_public_expressions": deepcopy(private["known_expressions"]),
                    },
                    "claim_versions": claims,
                    "practice_memories": memories,
                    "response_expectations": expectations,
                    "prepared_actions": preparations,
                    "stances": stances,
                    "evidence_event_ids": sorted(
                        {
                            *(record["event_id"] for record in claims),
                            *(record["event_id"] for record in memories),
                            *(record["event_id"] for record in expectations),
                            *(record["event_id"] for record in preparations),
                            *(record["event_id"] for record in stances),
                        }
                    ),
                }
            )
        carried_mass_by_actor: dict[str, dict[str, Any]] = {}
        for actor_id, actor in sorted(state["actors"].items()):
            capacity_evidence = physical_evidence(
                {actor_id}, {"physical_actor_seeded"}
            )
            components: list[dict[str, Any]] = []
            for object_id, item in sorted(state["objects"].items()):
                if resolve_object_context(state, object_id)["carrier_actor_id"] != actor_id:
                    continue
                component_evidence = ordered_union(
                    object_field_evidence[object_id]["identity_mass_capacity_kind"],
                    object_field_evidence[object_id][
                        "physical_location_and_resolved_context"
                    ],
                )
                components.append(
                    {
                        "object_id": object_id,
                        "mass_u64": item["mass_u64"],
                        "evidence_event_ids": component_evidence,
                    }
                )
            mass_evidence = ordered_union(
                *(component["evidence_event_ids"] for component in components)
            )
            account = state["accounts"][actor["account_id"]]
            fungible_evidence = [root_id]
            fungible_evidence.extend(
                physical_evidence(
                    {actor["account_id"]}, {"resource_transferred"}
                )
            )
            fungible_components = [
                {
                    "resource": resource,
                    "amount_u64": amount,
                    "evidence_event_ids": ordered_union(fungible_evidence),
                }
                for resource, amount in sorted(account["balances"].items())
            ]
            carrying_evidence = ordered_union(
                capacity_evidence, mass_evidence, fungible_evidence
            )
            carried_mass_by_actor[actor_id] = {
                "carried_mass_u64": carried_mass(state, actor_id),
                "carried_object_mass_u64": sum(
                    component["mass_u64"] for component in components
                ),
                "carried_fungible_mass_u64": sum(
                    component["amount_u64"] for component in fungible_components
                ),
                "carry_capacity_u64": actor["carry_capacity_u64"],
                "carried_object_ids": [
                    component["object_id"] for component in components
                ],
                "components": components,
                "fungible_components": fungible_components,
                "field_evidence_event_ids": {
                    "carried_mass_u64": ordered_union(
                        mass_evidence, fungible_evidence
                    ),
                    "carry_capacity_u64": capacity_evidence,
                },
                "evidence_event_ids": carrying_evidence,
            }
        evidence = sorted(
            {
                *(event_id for item in objects for event_id in item["evidence_event_ids"]),
                *(event_id for item in spaces for event_id in item["evidence_event_ids"]),
                *(item["event_id"] for item in expressions),
                *(event_id for item in private_audit for event_id in item["evidence_event_ids"]),
                *(
                    event_id
                    for item in carried_mass_by_actor.values()
                    for event_id in item["evidence_event_ids"]
                ),
            }
        )
        recognition = recognize_civilization_patterns(view.events, state, enabled=True)
        evidence = sorted(
            {
                *evidence,
                *(
                    event_id
                    for conclusions in recognition["categories"].values()
                    for conclusion in conclusions
                    for event_id in conclusion["evidence_event_ids"]
                ),
            }
        )
        return {
            "schema_version": SERVICE_SCHEMA_VERSION,
            "run_id": view.run_id,
            "as_of_tick": view.tick,
            "enabled": True,
            "truth_scope": "audit_world_facts_and_explicitly_partitioned_actor_private_records",
            "physical": {
                "objects": objects,
                "spaces": spaces,
                "public_expressions": expressions,
                "carried_mass_by_actor": carried_mass_by_actor,
            },
            "actor_private_audit": private_audit,
            "recognition": recognition,
            "recognition_is_read_only": recognition["input_integrity"]["read_only_verified"],
            "drilldown_event_ids": evidence,
        }

    def civilization_summary(self, tick: int | None) -> dict[str, Any]:
        with self._read_guard():
            result = self._civilization_audit_projection(self._view(tick))
            result["experiment_reports"] = self._experiment_report_index()
            result["experiment_report_scope"] = (
                "independent_run_ledgers_not_the_selected_primary_tick"
            )
            return result

    def person_civilization(self, actor_id: str, tick: int | None) -> dict[str, Any]:
        with self._read_guard():
            view = self._view(tick)
            state = view.engine.state
            actor = state["actors"].get(actor_id)
            if actor is None:
                raise KeyError(actor_id)
            if "objects" not in state:
                return {
                    "schema_version": SERVICE_SCHEMA_VERSION,
                    "run_id": view.run_id,
                    "as_of_tick": view.tick,
                    "enabled": False,
                    "knowledge_scope": "subject_available_records_only",
                    "actor_id": actor_id,
                    "drilldown_event_ids": [],
                }
            private = state["private"][actor_id]
            claims = [deepcopy(record) for records in private["claim_versions"].values() for record in records]
            memories = [deepcopy(record) for record in private["practice_memories"].values()]
            expectations = [deepcopy(record) for record in private["response_expectations"].values()]
            preparations = deepcopy(private["prepared_actions"])
            stances = [deepcopy(record) for record in private["stances"].values()]
            evidence = sorted(
                {
                    *private["observations"],
                    *(record["event_id"] for record in claims),
                    *(record["event_id"] for record in memories),
                    *(record["event_id"] for record in expectations),
                    *(record["event_id"] for record in preparations),
                    *(record["event_id"] for record in stances),
                }
            )
            return {
                "schema_version": SERVICE_SCHEMA_VERSION,
                "run_id": view.run_id,
                "as_of_tick": view.tick,
                "enabled": True,
                "knowledge_scope": "subject_available_records_only",
                "actor_id": actor_id,
                "own_body": {
                    "location_id": actor["location_id"],
                    "space_id": actor.get("space_id"),
                    "carried_mass_u64": carried_mass(state, actor_id),
                    "carry_capacity_u64": actor["carry_capacity_u64"],
                },
                "observations": deepcopy(private["observations"]),
                "known_world_event_ids": deepcopy(private["known_world_event_ids"]),
                "known_public_expressions": deepcopy(private["known_expressions"]),
                "own_claim_versions": claims,
                "own_practice_memories": memories,
                "own_response_expectations": expectations,
                "own_prepared_actions": preparations,
                "own_stances": stances,
                "other_actor_private_versions_omitted": True,
                "drilldown_event_ids": evidence,
            }

    @staticmethod
    def _safe_participant(
        event: Mapping[str, Any], actor_id: str
    ) -> bool:
        """Return true only when the raw public payload is subject-safe.

        Mere physical involvement is not enough.  A transfer into the actor's
        account, for example, can have a source identity that the actor has not
        perceived.  Such facts become available only through the actor's
        explicit observation projection below.  Self-authored facts and a
        signal-arrival payload (which already applies source-identity policy)
        are safe to expose directly.
        """

        if event.get("actor_id") == actor_id:
            return True
        payload = event.get("payload")
        if not isinstance(payload, Mapping):
            return False
        if payload.get("actor_id") == actor_id:
            return True
        born = payload.get("actor")
        if isinstance(born, Mapping) and born.get("actor_id") == actor_id:
            return True
        return (
            event.get("kind") == "signal_arrived"
            and payload.get("recipient_actor_id") == actor_id
        )

    @classmethod
    def _subject_access(
        cls,
        events: tuple[dict[str, Any], ...],
        actor_id: str,
        *,
        as_of_tick: int | None = None,
        as_of_position: tuple[int, int] | None = None,
    ) -> tuple[dict[str, str], dict[str, list[dict[str, Any]]]]:
        if as_of_tick is not None and as_of_position is not None:
            raise ContractViolation("subject access accepts only one temporal cutoff")
        if as_of_tick is not None:
            cutoff = _require_tick(as_of_tick, "subject as_of_tick")
            events = tuple(event for event in events if event["tick"] <= cutoff)
        elif as_of_position is not None:
            if not isinstance(as_of_position, tuple) or len(as_of_position) != 2:
                raise ContractViolation("subject as_of_position must be a (tick, sequence) tuple")
            cutoff_tick = _require_tick(as_of_position[0], "subject as_of_position tick")
            cutoff_sequence = _require_tick(
                as_of_position[1], "subject as_of_position sequence"
            )
            events = tuple(
                event
                for event in events
                if (event["tick"], event["sequence"])
                <= (cutoff_tick, cutoff_sequence)
            )
        access: dict[str, str] = {}
        projections: dict[str, list[dict[str, Any]]] = {}
        by_id = {event["event_id"]: event for event in events}
        observations: list[dict[str, Any]] = []
        for event in events:
            if event["scope"] == "private":
                if event["owner_actor_id"] == actor_id:
                    access[event["event_id"]] = "subject_record"
                    if event["kind"] == "observation_recorded":
                        observations.append(event)
            elif cls._safe_participant(event, actor_id):
                access[event["event_id"]] = "participant_record"
        for observation in observations:
            projection = observation["payload"].get("projection")
            for observed_id in observation["payload"].get("observed_event_ids", []):
                observed = by_id.get(observed_id)
                if observed is None or observed["scope"] != "world":
                    continue
                access.setdefault(observed_id, "observed_world_fact")
                projections.setdefault(observed_id, []).append(
                    {
                        "observation_event_id": observation["event_id"],
                        "projection": deepcopy(projection),
                    }
                )
        return access, projections

    @staticmethod
    def _filtered_person_story(
        events: tuple[dict[str, Any], ...], actor_id: str, tick: int
    ) -> dict[str, Any]:
        story = render_person_story(events, actor_id, as_of=tick)
        access, _projections = EcosystemObserverService._subject_access(events, actor_id)
        # The narrative engine is permitted to render an observed world fact,
        # but its generic world template may contain fields that were absent
        # from the actor's observation projection (for example a hidden source
        # account).  The service therefore presents the subject's own
        # observation/belief records and participant facts, and leaves the raw
        # observed fact available only through the projection-safe drill-down.
        retained = [
            sentence
            for sentence in story["sentences"]
            if sentence.get("event_ids")
            and access.get(sentence["event_ids"][0])
            in {"subject_record", "participant_record"}
        ]
        removed = len(story["sentences"]) - len(retained)
        story["sentences"] = retained
        story["text"] = "\n".join(sentence["text"] for sentence in retained)
        story["claim_count"] = len(retained)
        story["omitted_projection_only_event_count"] = removed
        story.pop("story_hash", None)
        story["story_hash"] = sha256_json(story)
        return story

    def person_story(self, actor_id: str, tick: int | None) -> dict[str, Any]:
        with self._read_guard():
            view = self._view(tick)
            actor = view.engine.state["actors"].get(actor_id)
            if actor is None:
                raise KeyError(actor_id)
            story = self._filtered_person_story(view.events, actor_id, view.tick)
            story["run"] = {"experiment_id": view.run_id, "seed": view.config["seed"]}
            story["knowledge_scope"] = "subject_available_records_only"
            story["drilldown_event_ids"] = _event_ids(story, set(view.event_index))
            story.pop("story_hash", None)
            story["story_hash"] = sha256_json(story)
            return story

    def timeline(self, from_tick: int, to_tick: int) -> dict[str, Any]:
        with self._read_guard():
            start = _require_tick(from_tick, "from_tick")
            end = _require_tick(to_tick, "to_tick")
            if end < start:
                raise ContractViolation("to_tick must be greater than or equal to from_tick")
            source = self._primary_source()
            available = source.events[-1]["tick"]
            effective_end = min(end, available)
            view = self._replay(source, effective_end)
            events = [
                {
                    "event_id": event["event_id"],
                    "sequence": event["sequence"],
                    "tick": event["tick"],
                    "cycle": event["cycle"],
                    "phase": event["phase"],
                    "kind": event["kind"],
                    "actor_id": event["actor_id"],
                    "scope": event["scope"],
                    "owner_actor_id": event["owner_actor_id"],
                    "location_id": event["location_id"],
                    "parent_event_ids": list(event["parent_event_ids"]),
                    "evidence_commitment_sha256": event["event_hash"],
                }
                for event in view.events
                if start <= event["tick"] <= end
            ]
            return {
                "schema_version": SERVICE_SCHEMA_VERSION,
                "run_id": view.run_id,
                "window": {"from_tick": start, "to_tick": end},
                "available_through_tick": available,
                "effective_to_tick": effective_end,
                "truth_scope": "audit_event_index_payloads_require_drilldown",
                "events": events,
                "event_count": len(events),
                "drilldown_event_ids": [event["event_id"] for event in events],
            }

    @staticmethod
    def _belief_records(view: _View, *, start_tick: int = 0) -> list[dict[str, Any]]:
        return [
            {
                "actor_id": event["owner_actor_id"],
                "belief_key": deepcopy(event["payload"].get("belief_key")),
                "value": deepcopy(event["payload"].get("value")),
                "certainty_u64": event["payload"].get("certainty_u64"),
                "event_id": event["event_id"],
                "tick": event["tick"],
                "truth_class": "subject_private_record_visible_to_audit",
            }
            for event in view.events
            if event["kind"] == "belief_updated" and event["tick"] >= start_tick
        ]

    @staticmethod
    def _action_records(view: _View, *, start_tick: int = 0) -> list[dict[str, Any]]:
        return [
            {
                "event_id": event["event_id"],
                "tick": event["tick"],
                "actor_id": event["actor_id"],
                "status": event["payload"].get("status"),
                "operation": event["payload"].get("operation"),
                "candidate_signature": event["payload"].get("candidate_signature"),
            }
            for event in view.events
            if event["kind"] == "action_settled" and event["tick"] >= start_tick
        ]

    @staticmethod
    def _interaction_records(view: _View, *, start_tick: int = 0) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for event in view.events:
            if event["tick"] < start_tick:
                continue
            if event["kind"] == "resource_transferred":
                records.append(
                    {
                        "event_id": event["event_id"],
                        "tick": event["tick"],
                        "kind": event["kind"],
                        "source_account_id": event["payload"].get("source_account_id"),
                        "destination_account_id": event["payload"].get("destination_account_id"),
                        "resource": event["payload"].get("resource"),
                        "amount": event["payload"].get("amount"),
                    }
                )
            elif event["kind"] in {"signal_emitted", "signal_arrived"}:
                records.append(
                    {
                        "event_id": event["event_id"],
                        "tick": event["tick"],
                        "kind": event["kind"],
                        "actor_id": event["actor_id"],
                        "recipient_actor_id": event["payload"].get("recipient_actor_id"),
                    }
                )
        return records

    @classmethod
    def _slice_payload(cls, view: _View, *, start_tick: int = 0) -> dict[str, Any]:
        summary = cls._state_projection(view)
        actions = cls._action_records(view, start_tick=start_tick)
        beliefs = cls._belief_records(view, start_tick=start_tick)
        interactions = cls._interaction_records(view, start_tick=start_tick)
        event_ids = sorted(
            set(summary["drilldown_event_ids"])
            | {item["event_id"] for item in actions}
            | {item["event_id"] for item in beliefs}
            | {item["event_id"] for item in interactions}
        )
        return {
            "as_of_tick": view.tick,
            "population": deepcopy(summary["metrics"]["population"]),
            "locations": deepcopy(summary["metrics"]["locations"]),
            "resources": deepcopy(summary["metrics"]["resources"]),
            "movement": deepcopy(summary["metrics"]["movement"]),
            "coordination_response": deepcopy(summary["metrics"]["coordination_response"]),
            "actions": actions,
            "belief_records": beliefs,
            "interaction_evidence": interactions,
            "macro_patterns": deepcopy(summary["macro_patterns"]),
            "drilldown_event_ids": event_ids,
        }

    def slice_view(
        self, tick: int | None, window: tuple[int, int] | None
    ) -> dict[str, Any]:
        with self._read_guard():
            if (tick is None) == (window is None):
                raise ContractViolation("slice requires exactly one of tick or window")
            if tick is not None:
                view = self._view(_require_tick(tick))
                return {
                    "schema_version": SERVICE_SCHEMA_VERSION,
                    "run_id": view.run_id,
                    "truth_scope": "audit_world_truth_and_labelled_subject_records",
                    "slice_kind": "point",
                    **self._slice_payload(view),
                }
            assert window is not None
            if (
                not isinstance(window, tuple)
                or len(window) != 2
            ):
                raise ContractViolation("window must be a (from_tick, to_tick) tuple")
            start = _require_tick(window[0], "from_tick")
            end = _require_tick(window[1], "to_tick")
            if end < start:
                raise ContractViolation("to_tick must be greater than or equal to from_tick")
            start_view = self._view(start)
            end_view = self._view(end)
            start_slice = self._slice_payload(start_view)
            end_slice = self._slice_payload(end_view, start_tick=start)
            window_events = [event for event in end_view.events if start <= event["tick"] <= end]
            counts = Counter(event["kind"] for event in window_events)
            return {
                "schema_version": SERVICE_SCHEMA_VERSION,
                "run_id": end_view.run_id,
                "truth_scope": "audit_world_truth_and_labelled_subject_records",
                "slice_kind": "window",
                "window": {"from_tick": start, "to_tick": end},
                "start": start_slice,
                "end": end_slice,
                "quantitative_delta": _numeric_delta(start_slice, end_slice),
                "window_event_counts_by_kind": {key: counts[key] for key in sorted(counts)},
                "window_event_ids": [event["event_id"] for event in window_events],
                "drilldown_event_ids": sorted(
                    set(start_slice["drilldown_event_ids"])
                    | set(end_slice["drilldown_event_ids"])
                    | {event["event_id"] for event in window_events}
                ),
            }

    @staticmethod
    def _audit_event_dto(event: Mapping[str, Any]) -> dict[str, Any]:
        result = deepcopy(dict(event))
        result["truth_class"] = {
            "world": "world_fact",
            "audit": "audit_process_record",
            "private": "subject_private_record_visible_to_audit",
        }[event["scope"]]
        return result

    @staticmethod
    def _subject_event_dto(
        event: Mapping[str, Any],
        mode: str,
        access: Mapping[str, str],
        projections: Mapping[str, list[dict[str, Any]]],
    ) -> dict[str, Any]:
        visible_parents = [
            parent_id for parent_id in event["parent_event_ids"] if parent_id in access
        ]
        base: dict[str, Any] = {
            "schema_version": event["schema_version"],
            "event_id": event["event_id"],
            "sequence": event["sequence"],
            "cycle": event["cycle"],
            "tick": event["tick"],
            "phase": event["phase"],
            "kind": event["kind"],
            "scope": event["scope"],
            "visibility_basis": mode,
            "parent_event_ids": visible_parents,
            "hidden_parent_count": len(event["parent_event_ids"]) - len(visible_parents),
            "evidence_commitment_sha256": event["event_hash"],
        }
        if mode == "observed_world_fact":
            base.update(
                {
                    "actor_id": None,
                    "owner_actor_id": None,
                    "location_id": None,
                    "payload": {
                        "raw_world_payload_redacted": True,
                        "subject_observation_projections": deepcopy(
                            projections.get(event["event_id"], [])
                        ),
                    },
                }
            )
        else:
            payload = (
                observable_world_payload(event)
                if event["scope"] == "world"
                else deepcopy(event["payload"])
            )
            base.update(
                {
                    "actor_id": event["actor_id"],
                    "owner_actor_id": event["owner_actor_id"],
                    "location_id": event["location_id"],
                    "payload": payload,
                }
            )
        return base

    def event_detail(
        self,
        event_id: str,
        viewer_mode: str,
        *,
        knowledge_anchor_event_id: str | None = None,
        _source: _Source | None = None,
    ) -> dict[str, Any]:
        with self._read_guard():
            view = self._view(None) if _source is None else self._replay(_source, None)
            by_id = view.event_index
            requested = by_id.get(event_id)
            if requested is None:
                raise KeyError(event_id)
            if viewer_mode == "audit":
                if knowledge_anchor_event_id is not None:
                    raise ContractViolation(
                        "knowledge_anchor_event_id is only valid for subject viewers"
                    )
                pending = [event_id]
                included: set[str] = set()
                while pending:
                    current = pending.pop()
                    if current in included:
                        continue
                    included.add(current)
                    pending.extend(by_id[current]["parent_event_ids"])
                ordered = [event for event in view.events if event["event_id"] in included]
                events = [self._audit_event_dto(event) for event in ordered]
                edges = [
                    {"cause_event_id": parent, "effect_event_id": event["event_id"]}
                    for event in ordered
                    for parent in event["parent_event_ids"]
                    if parent in included
                ]
                return {
                    "schema_version": SERVICE_SCHEMA_VERSION,
                    "viewer": {"mode": "audit"},
                    "truth_scope": "world_truth_plus_labelled_private_and_audit_records",
                    "requested_event": self._audit_event_dto(requested),
                    "causal_trace": {"events": events, "causal_edges": edges},
                    "drilldown_event_ids": [event["event_id"] for event in ordered],
                }
            if not isinstance(viewer_mode, str) or not viewer_mode.startswith("subject:"):
                raise ContractViolation("viewer_mode must be audit or subject:<actor_id>")
            actor_id = viewer_mode.removeprefix("subject:")
            if not actor_id or actor_id not in view.engine.state["actors"]:
                raise PrivacyViolation("unknown or unavailable subject viewer")
            if requested["scope"] == "private" and requested["owner_actor_id"] != actor_id:
                raise PrivacyViolation("another subject's private event is not visible")
            authorization_event = requested
            if knowledge_anchor_event_id is not None:
                authorization_event = by_id.get(knowledge_anchor_event_id)
                if authorization_event is None:
                    raise PrivacyViolation("the knowledge anchor is unavailable")
                if (
                    authorization_event["scope"] == "private"
                    and authorization_event["owner_actor_id"] != actor_id
                ):
                    raise PrivacyViolation("the knowledge anchor is unavailable")
            # Without an anchor, bind visibility to the requested event's exact
            # ledger position: a later private observation in the same tick
            # must not authorize an earlier fact.  A subject-only knowledge
            # anchor moves the cutoff to one already-visible event, but cannot
            # authorize an unrelated target.
            access, projections = self._subject_access(
                view.events,
                actor_id,
                as_of_position=(
                    authorization_event["tick"],
                    authorization_event["sequence"],
                ),
            )
            if (
                knowledge_anchor_event_id is not None
                and knowledge_anchor_event_id not in access
            ):
                raise PrivacyViolation("the knowledge anchor is unavailable")
            if knowledge_anchor_event_id is not None:
                safe_ancestors: set[str] = set()
                ancestor_pending = [knowledge_anchor_event_id]
                while ancestor_pending:
                    current = ancestor_pending.pop()
                    if current in safe_ancestors or current not in access:
                        continue
                    current_event = by_id.get(current)
                    if current_event is None:
                        continue
                    safe_ancestors.add(current)
                    ancestor_pending.extend(
                        parent
                        for parent in current_event["parent_event_ids"]
                        if parent in access
                    )
                if event_id not in safe_ancestors:
                    raise PrivacyViolation(
                        "the requested event is not a subject-visible causal ancestor "
                        "of the knowledge anchor"
                    )
            if event_id not in access:
                raise PrivacyViolation("the requested event was not available to this subject")
            pending = [event_id]
            included: set[str] = set()
            hidden_edges = 0
            while pending:
                current = pending.pop()
                if current in included:
                    continue
                included.add(current)
                for parent in by_id[current]["parent_event_ids"]:
                    if parent in access:
                        pending.append(parent)
                    else:
                        hidden_edges += 1
            ordered = [event for event in view.events if event["event_id"] in included]
            events = [
                self._subject_event_dto(event, access[event["event_id"]], access, projections)
                for event in ordered
            ]
            edges = [
                {"cause_event_id": parent, "effect_event_id": event["event_id"]}
                for event in ordered
                for parent in event["parent_event_ids"]
                if parent in included
            ]
            result = {
                "schema_version": SERVICE_SCHEMA_VERSION,
                "viewer": {"mode": "subject", "subject_id": actor_id},
                "knowledge_scope": "subject_available_records_only",
                "requested_event": self._subject_event_dto(
                    requested, access[event_id], access, projections
                ),
                "causal_trace": {"events": events, "causal_edges": edges},
                "redaction": {
                    "hidden_causal_edge_count": hidden_edges,
                    "other_subject_private_payloads_embedded": False,
                    "unobserved_world_payloads_embedded": False,
                },
                "drilldown_event_ids": [event["event_id"] for event in ordered],
            }
            if knowledge_anchor_event_id is not None:
                result["knowledge_anchor"] = {
                    "event_id": knowledge_anchor_event_id,
                    "authorization_tick": authorization_event["tick"],
                    "authorization_sequence": authorization_event["sequence"],
                    "visibility_basis": access[knowledge_anchor_event_id],
                    "target_is_subject_visible_causal_ancestor": True,
                }
            return result

    def report_event_detail(
        self,
        run_id: str,
        event_id: str,
        viewer_mode: str,
        knowledge_anchor_event_id: str | None = None,
    ) -> dict[str, Any]:
        """Resolve one report citation inside exactly one registered run.

        A raw event ID is insufficient because deterministic runs may contain
        identical IDs.  ``run_id`` is mandatory, no fallback search is
        performed.  A direct request must name an event published by that
        report.  A contextual subject drill-down may name a safe causal
        ancestor instead, but its knowledge anchor must be a published event
        from the same report.
        """

        with self._read_guard():
            if not isinstance(run_id, str) or not run_id:
                raise ContractViolation("report evidence run_id must be a non-empty string")
            report = self._experiment_reports.get(run_id)
            if report is None:
                raise KeyError(run_id)
            published_entry_id = (
                knowledge_anchor_event_id
                if knowledge_anchor_event_id is not None
                else event_id
            )
            if published_entry_id not in report.evidence_event_ids:
                raise KeyError(event_id)
            detail = self.event_detail(
                event_id,
                viewer_mode,
                knowledge_anchor_event_id=knowledge_anchor_event_id,
                _source=report.source,
            )
            detail["run"] = {
                "run_id": run_id,
                "journal_digest": report.payload["run_commitment"]["journal_digest"],
                "state_hash": report.payload["run_commitment"]["state_hash"],
            }
            detail["evidence_ref"] = {
                "run_id": run_id,
                "event_id": event_id,
                **(
                    {"knowledge_anchor_event_id": knowledge_anchor_event_id}
                    if knowledge_anchor_event_id is not None
                    else {}
                ),
            }
            detail["cross_run_fallback_used"] = False
            return detail

    def _source_for_operand(self, operand: Mapping[str, Any]) -> _Source:
        run_id = operand.get("experiment_id")
        seed = operand.get("seed")
        if run_id is not None and not isinstance(run_id, str):
            raise ContractViolation("comparison experiment_id must be a string or null")
        if seed is not None:
            _require_tick(seed, "seed")
        if run_id is None or run_id == self._run_id:
            source = self._primary_source()
        else:
            source = self._archives.get(run_id)
            if source is None:
                raise KeyError(run_id)
        if seed is None or seed == source.config["seed"]:
            return source
        if run_id is not None:
            raise ContractViolation("comparison seed does not match the selected archived run")
        # A seed-only selector denotes a deterministic counterfactual run using
        # the primary configuration with only the declared seed changed.
        config = deepcopy(source.config)
        config["seed"] = seed
        validate_config(config)
        target = operand.get("tick")
        if target is None:
            target = source.events[-1]["tick"]
        target = _require_tick(target)
        if target > MAX_COMPARE_TICK:
            raise ContractViolation(f"seed comparison tick exceeds {MAX_COMPARE_TICK}")
        engine = EcosystemEngine.create(config)
        engine.advance(target)
        return _Source(
            run_id=f"seed:{seed}",
            config=config,
            events=tuple(engine.journal.export()),
        )

    @staticmethod
    def _comparison_projection(view: _View) -> dict[str, Any]:
        metrics = compute_metrics(view.events, view.engine.reducer)
        story = render_world_story(view.events, as_of=view.tick)
        sentences = [sentence["text"] for sentence in story["sentences"]]
        projection = {
            "as_of_tick": view.tick,
            "state_hash": sha256_json(view.engine.state),
            "journal_digest": view.engine.journal.digest(),
            "population": deepcopy(metrics["population"]),
            "resources": deepcopy(metrics["resources"]),
            "movement": deepcopy(metrics["movement"]),
            "coordination_response": deepcopy(metrics["coordination_response"]),
            "story_semantics": sentences,
        }
        return {
            "run": {"experiment_id": view.run_id, "seed": view.config["seed"]},
            "projection": projection,
            "projection_hash": sha256_json(projection),
            "evidence_event_ids": _event_ids(
                {"metrics": metrics, "story": story}, set(view.event_index)
            ),
        }

    def compare(
        self, left: Mapping[str, Any], right: Mapping[str, Any]
    ) -> dict[str, Any]:
        with self._read_guard():
            for name, operand in (("left", left), ("right", right)):
                if not isinstance(operand, Mapping):
                    raise ContractViolation(f"{name} comparison operand must be an object")
                unknown = set(operand) - {"experiment_id", "seed", "tick"}
                if unknown:
                    raise ContractViolation(f"unknown {name} comparison fields: {sorted(unknown)}")
            left_source = self._source_for_operand(left)
            right_source = self._source_for_operand(right)
            left_view = self._replay(left_source, left.get("tick"))
            right_view = self._replay(right_source, right.get("tick"))
            left_projection = self._comparison_projection(left_view)
            right_projection = self._comparison_projection(right_view)
            differences = _numeric_delta(
                left_projection["projection"], right_projection["projection"]
            )
            return {
                "schema_version": SERVICE_SCHEMA_VERSION,
                "left": left_projection,
                "right": right_projection,
                "equivalent": (
                    left_projection["projection_hash"] == right_projection["projection_hash"]
                ),
                "quantitative_delta": differences,
                "delta": differences,
                "evidence_boundary": (
                    "Differences compare independently recomputed recorded metrics and grounded story "
                    "sentences; they do not infer unrecorded causes."
                ),
            }

    def control(self, action: str, value: int) -> dict[str, Any]:
        if action != "advance":
            raise ContractViolation(
                "only advance may mutate the service; seek/play/pause/speed are client-only"
            )
        ticks = _require_tick(value, "advance value")
        if ticks <= 0:
            raise ContractViolation("advance value must be positive")
        if not self._allow_advance:
            raise ContractViolation("this archived observer is read-only")
        before_tick = self._engine.current_tick
        state = self._engine.advance(ticks)
        return {
            "schema_version": SERVICE_SCHEMA_VERSION,
            "run_id": self._run_id,
            "action": "advance",
            "advanced": ticks,
            "from_tick": before_tick,
            "tick": self._engine.current_tick,
            "state_hash": sha256_json(state),
            "journal_head_event_id": self._engine.journal.export()[-1]["event_id"],
        }


def create_service() -> EcosystemObserverService:
    """Zero-argument live factory consumed by ``server._load_service``."""

    return EcosystemObserverService()


def create_civilization_demo_service() -> EcosystemObserverService:
    """Return the deterministic E15 world used for end-to-end Web inspection.

    The scenario is built through the same public runtime operations as the
    archived experiment.  Importing locally keeps the observer boundary free
    of experiment-registration cycles during normal engine startup.
    """

    from .civilization_experiments import CIVILIZATION_EXPERIMENTS

    experiments = {
        experiment_id: factory()
        for experiment_id, factory in sorted(CIVILIZATION_EXPERIMENTS.items())
    }
    service = EcosystemObserverService(
        experiments["E15"].primary,
        run_id="E15-browser-demo",
        allow_advance=True,
    )
    for experiment in experiments.values():
        service.register_experiment_report(experiment)
    return service


def create_game_acceptance_service() -> EcosystemObserverService:
    """Return the frozen seven-step R4 game-read acceptance run."""

    from .acceptance_fixture import ACCEPTANCE_FIXTURE_ID, create_acceptance_engine

    return EcosystemObserverService(
        create_acceptance_engine(through_step=7),
        run_id=ACCEPTANCE_FIXTURE_ID,
        allow_advance=False,
    )


def create_mine_world_service() -> EcosystemObserverService:
    """Return the frozen seven-scene executable mining-world game-read run."""

    from .mine_world_fixture import (
        MINE_WORLD_FINAL_STEP,
        MINE_WORLD_FIXTURE_ID,
        create_mine_world_engine,
    )

    return EcosystemObserverService(
        create_mine_world_engine(through_step=MINE_WORLD_FINAL_STEP),
        run_id=MINE_WORLD_FIXTURE_ID,
        allow_advance=False,
    )


def create_archive_service(
    archive: str | Path | RunArchive, *, resumable: bool = False
) -> EcosystemObserverService:
    """Explicit factory for a verified result archive."""

    return EcosystemObserverService.from_archive(archive, resumable=resumable)


__all__ = [
    "EcosystemObserverService",
    "SERVICE_SCHEMA_VERSION",
    "create_archive_service",
    "create_civilization_demo_service",
    "create_game_acceptance_service",
    "create_mine_world_service",
    "create_service",
]
