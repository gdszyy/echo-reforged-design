"""Deterministic, fail-closed persistence for ecosystem runs.

The archive is deliberately boring: every authoritative input and derived
artifact has one fixed relative path, JSON is canonical, the two potentially
large ledgers use deterministic gzip, and ``manifest.json`` binds the exact
bytes of every other contract file.  Loading never trusts a snapshot merely
because its embedded hash is internally consistent; snapshots are compared to
an independent event reduction before they may accelerate replay.
"""

from __future__ import annotations

import gzip
import os
import re
import shutil
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .canonical import (
    canonical_json_bytes,
    canonical_json_line,
    canonical_jsonl_bytes,
    deterministic_gzip,
    sha256_bytes,
    sha256_json,
    strict_json_loads,
)
from .errors import ContractViolation, ReplayViolation
from .journal import EventJournal
from .model import build_initial_payload, validate_config
from .state import StateReducer
from .resident_information import (
    RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
)


ARCHIVE_SCHEMA_VERSION = "mcsk-ecosystem-run-archive-v1"
SNAPSHOT_SCHEMA_VERSION = "mcsk-ecosystem-snapshot-v1"
CHECKPOINT_SCHEMA_VERSION = "mcsk-ecosystem-checkpoint-v1"

# This mapping is part of the on-disk contract.  Keep names independent of a
# caller's platform so archives have identical manifest bytes on Windows and
# POSIX systems.
ARCHIVE_PATHS: dict[str, str] = {
    "config": "config.json",
    "initial_state": "initial_state.json",
    "events": "events.jsonl.gz",
    "snapshots": "snapshots.jsonl.gz",
    "metrics": "metrics.json",
    "anomalies": "anomalies.jsonl",
    "evidence": "evidence.json",
    "checkpoint": "checkpoint.json",
    "report": "report.md",
    "manifest": "manifest.json",
}

_HASH_RE = re.compile(r"^[0-9a-f]{64}$")
_SNAPSHOT_FIELDS = frozenset(
    {
        "schema_version",
        "sequence",
        "tick",
        "event_id",
        "event_hash",
        "state_hash",
        "state",
    }
)
_CHECKPOINT_FIELDS = frozenset(
    {
        "schema_version",
        "event_count",
        "sequence",
        "tick",
        "journal_head_event_id",
        "journal_head_hash",
        "ledger_hash",
        "state_hash",
        "metadata",
    }
)
_MANIFEST_FIELDS = frozenset(
    {
        "schema_version",
        "experiment_id",
        "version",
        "hypothesis",
        "variables",
        "seed",
        "initial_state",
        "initial_state_hash",
        "config",
        "config_hash",
        "code_hash",
        "rules_hash",
        "ledger_hash",
        "snapshot_hash",
        "event_count",
        "snapshot_count",
        "tick_range",
        "paths",
        "file_hashes",
        "checkpoint",
        "manifest_hash",
    }
)


class StorageViolation(ReplayViolation):
    """Raised when an archive is malformed, inconsistent, or tampered with."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise StorageViolation(message)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_hash(value: Any, label: str) -> str:
    _require(isinstance(value, str) and _HASH_RE.fullmatch(value) is not None, f"{label} must be a SHA-256 hex digest")
    return value


def _canonical_document(value: Any) -> bytes:
    return canonical_json_line(value)


def _normalise_report(value: str) -> str:
    _require(isinstance(value, str), "report must be text")
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    if value and not value.endswith("\n"):
        value += "\n"
    return value


def _strict_document(data: bytes, label: str) -> Any:
    try:
        value = strict_json_loads(data)
    except (UnicodeDecodeError, ValueError, TypeError) as exc:
        raise StorageViolation(f"{label} is not strict JSON: {exc}") from exc
    _require(data == _canonical_document(value), f"{label} is not canonical JSON")
    return value


def _strict_jsonl(data: bytes, label: str) -> list[Any]:
    if not data:
        return []
    _require(data.endswith(b"\n"), f"{label} must end with a newline")
    result: list[Any] = []
    for line_number, line in enumerate(data.splitlines(), start=1):
        _require(bool(line), f"{label} contains a blank line at {line_number}")
        try:
            result.append(strict_json_loads(line))
        except (UnicodeDecodeError, ValueError, TypeError) as exc:
            raise StorageViolation(f"{label} line {line_number} is not strict JSON: {exc}") from exc
    _require(data == canonical_jsonl_bytes(result), f"{label} is not canonical JSONL")
    return result


def _strict_gzip_jsonl(data: bytes, label: str) -> tuple[bytes, list[Any]]:
    try:
        payload = gzip.decompress(data)
    except (gzip.BadGzipFile, EOFError, OSError) as exc:
        raise StorageViolation(f"{label} is not a valid gzip stream") from exc
    _require(data == deterministic_gzip(payload), f"{label} is not deterministic gzip (mtime must be zero)")
    return payload, _strict_jsonl(payload, label)


def _same_json(left: Any, right: Any) -> bool:
    try:
        return canonical_json_bytes(left) == canonical_json_bytes(right)
    except (TypeError, ValueError):
        return False


def _replay_config_bound_journal(
    events: Iterable[Mapping[str, Any]], config: Mapping[str, Any]
) -> EventJournal:
    """Bind config-v14 to event-v12 instead of trusting the first event."""

    event_schema_version = (
        RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION
        if config.get("schema_version")
        == RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION
        else None
    )
    return EventJournal.replay(
        events,
        cycle_ticks=config["cycle_ticks"],
        event_schema_version=event_schema_version,
    )


def _default_code_hash() -> str:
    """Bind every executable, test, UI and external runtime input we ship."""

    return sha256_json(_code_hash_inventory())


def _code_hash_inventory() -> list[dict[str, str]]:
    """Return the deterministic repository-relative source commitment.

    Experiments are not current merely because the importable package stayed
    unchanged.  Their certificate also depends on the launcher, regression
    tests, both game-facing browser surfaces and the two read-only M-runtime
    inputs exercised by ``verify full``.
    """

    package_root = Path(__file__).resolve().parent
    project_root = package_root.parent
    repository_root = project_root.parents[1]
    observer_root = (
        repository_root
        / "prototype"
        / "mcsk_game_ui"
        / "archive"
        / "observer_v1"
    )
    fixed_scene_root = (
        repository_root
        / "prototype"
        / "mcsk_game_ui"
        / "fixed_scene_v1"
    )
    game_ui_sources = [
        path
        for source_root in (
            observer_root / "static",
            observer_root / "tests",
            observer_root / "scripts",
            observer_root / "browser_receipts",
            fixed_scene_root / "static",
            fixed_scene_root / "tests",
            fixed_scene_root / "scripts",
            fixed_scene_root / "browser_receipts",
        )
        for path in source_root.rglob("*")
        if path.suffix in {".css", ".html", ".js", ".json", ".mjs", ".py"}
    ]
    discovered = [
        *package_root.rglob("*.py"),
        *project_root.joinpath("tests").rglob("*.py"),
        *game_ui_sources,
    ]
    declared = [
        project_root / "run.py",
        repository_root
        / "experiments"
        / "mcsk_v0_pilot_05_readiness"
        / "m_runtime_design"
        / "reference_runtime.py",
        repository_root
        / "experiments"
        / "mcsk_v0_pilot_05_readiness"
        / "m_runtime_design"
        / "consumer-policy.json",
    ]
    paths = sorted(
        {path.resolve() for path in (*discovered, *declared)},
        key=lambda item: item.relative_to(repository_root).as_posix(),
    )
    entries: list[dict[str, str]] = []
    for path in paths:
        _require(
            path.is_file() and not path.is_symlink(),
            f"code-hash source is missing or unsafe: {path}",
        )
        entries.append(
            {
                "path": path.relative_to(repository_root).as_posix(),
                "sha256": sha256_bytes(path.read_bytes()),
            }
        )
    return entries


@dataclass(frozen=True)
class SnapshotRecord:
    """A state plus its exact journal position and commitment."""

    sequence: int
    tick: int
    event_id: str
    event_hash: str
    state_hash: str
    state: Mapping[str, Any]
    schema_version: str = SNAPSHOT_SCHEMA_VERSION

    @classmethod
    def create(cls, state: Mapping[str, Any], event: Mapping[str, Any]) -> "SnapshotRecord":
        state_copy = deepcopy(dict(state))
        return cls(
            sequence=event["sequence"],
            tick=event["tick"],
            event_id=event["event_id"],
            event_hash=event["event_hash"],
            state_hash=sha256_json(state_copy),
            state=state_copy,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "sequence": self.sequence,
            "tick": self.tick,
            "event_id": self.event_id,
            "event_hash": self.event_hash,
            "state_hash": self.state_hash,
            "state": deepcopy(dict(self.state)),
        }


def snapshot_record(state: Mapping[str, Any], event: Mapping[str, Any]) -> dict[str, Any]:
    """Return the canonical mapping accepted by :class:`SaveBundle`."""

    return SnapshotRecord.create(state, event).to_dict()


@dataclass(frozen=True)
class SaveBundle:
    """All inputs needed to create one immutable run archive."""

    experiment_id: str
    version: str
    hypothesis: str
    variables: Mapping[str, Any]
    seed: int
    config: Mapping[str, Any]
    events: Sequence[Mapping[str, Any]] | EventJournal
    initial_state: Mapping[str, Any] | None = None
    snapshots: Sequence[Mapping[str, Any] | SnapshotRecord] = ()
    metrics: Mapping[str, Any] = field(default_factory=dict)
    anomalies: Sequence[Mapping[str, Any]] = ()
    evidence: Mapping[str, Any] = field(default_factory=dict)
    report: str = ""
    code_hash: str | None = None
    rules_hash: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_runtime(
        cls,
        *,
        experiment_id: str,
        version: str,
        hypothesis: str,
        variables: Mapping[str, Any],
        config: Mapping[str, Any],
        journal: EventJournal,
        reducer: StateReducer | None = None,
        snapshots: Sequence[Mapping[str, Any] | SnapshotRecord] = (),
        metrics: Mapping[str, Any] | None = None,
        anomalies: Sequence[Mapping[str, Any]] = (),
        evidence: Mapping[str, Any] | None = None,
        report: str = "",
        code_hash: str | None = None,
        rules_hash: str | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> "SaveBundle":
        events = journal.export()
        if reducer is not None:
            _require(events, "cannot checkpoint an empty journal")
            expected = StateReducer.replay(events)
            _require(
                reducer.state is not None and expected.snapshot_hash() == reducer.snapshot_hash(),
                "supplied reducer does not match the complete journal",
            )
        return cls(
            experiment_id=experiment_id,
            version=version,
            hypothesis=hypothesis,
            variables=variables,
            seed=config["seed"],
            config=config,
            events=events,
            initial_state=events[0]["payload"] if events else None,
            snapshots=snapshots,
            metrics={} if metrics is None else metrics,
            anomalies=anomalies,
            evidence={} if evidence is None else evidence,
            report=report,
            code_hash=code_hash,
            rules_hash=rules_hash,
            metadata={} if metadata is None else metadata,
        )


@dataclass(frozen=True)
class LoadedArchive:
    manifest: dict[str, Any]
    config: dict[str, Any]
    initial_state: dict[str, Any]
    events: tuple[dict[str, Any], ...]
    snapshots: tuple[dict[str, Any], ...]
    metrics: dict[str, Any]
    anomalies: tuple[dict[str, Any], ...]
    evidence: dict[str, Any]
    report: str
    checkpoint: dict[str, Any]


@dataclass(frozen=True)
class ReplayResult:
    journal: EventJournal
    reducer: StateReducer
    through_tick: int
    snapshot_sequence: int | None
    manifest: dict[str, Any]

    @property
    def state(self) -> dict[str, Any]:
        return self.reducer.snapshot()


@dataclass(frozen=True)
class ResumePoint:
    journal: EventJournal
    reducer: StateReducer
    metadata: dict[str, Any]
    manifest: dict[str, Any]

    def __iter__(self):
        """Permit ``journal, reducer, metadata = archive.resume()``."""

        yield self.journal
        yield self.reducer
        yield deepcopy(self.metadata)


def _event_list(value: Sequence[Mapping[str, Any]] | EventJournal) -> list[dict[str, Any]]:
    source: Iterable[Mapping[str, Any]] = value.export() if isinstance(value, EventJournal) else value
    return [deepcopy(dict(event)) for event in source]


def _snapshot_list(
    value: Sequence[Mapping[str, Any] | SnapshotRecord], events: Sequence[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for item in value:
        if isinstance(item, SnapshotRecord):
            result.append(item.to_dict())
        else:
            supplied = deepcopy(dict(item))
            # EcosystemEngine.capture_snapshot intentionally keeps a compact
            # in-memory record.  Enrich it with the already verified event
            # identity before it crosses the persistence boundary.
            runtime_fields = {
                "schema_version",
                "tick",
                "sequence",
                "journal_head_hash",
                "state_hash",
                "state",
            }
            if set(supplied) == runtime_fields:
                sequence = supplied["sequence"]
                _require(_is_int(sequence) and 0 <= sequence < len(events), "runtime snapshot sequence is invalid")
                event = events[sequence]
                _require(
                    supplied["journal_head_hash"] == event["event_hash"],
                    "runtime snapshot head does not match its journal event",
                )
                supplied = {
                    "schema_version": supplied["schema_version"],
                    "sequence": sequence,
                    "tick": supplied["tick"],
                    "event_id": event["event_id"],
                    "event_hash": event["event_hash"],
                    "state_hash": supplied["state_hash"],
                    "state": supplied["state"],
                }
            result.append(supplied)
    return result


def _validate_events(events: list[dict[str, Any]], config: Mapping[str, Any]) -> tuple[EventJournal, StateReducer]:
    _require(bool(events), "archive journal cannot be empty")
    cycle_ticks = config["cycle_ticks"]
    previous_tick = -1
    for sequence, event in enumerate(events):
        tick = event.get("tick")
        _require(_is_int(tick) and tick >= previous_tick, f"journal tick moved backwards at sequence {sequence}")
        _require(event.get("cycle") == tick // cycle_ticks, f"event cycle mismatch at sequence {sequence}")
        previous_tick = tick
    try:
        journal = _replay_config_bound_journal(events, config)
        reducer = StateReducer.replay(events)
    except (ContractViolation, ReplayViolation, KeyError, TypeError, ValueError) as exc:
        raise StorageViolation(f"journal validation failed: {exc}") from exc
    return journal, reducer


def _validate_snapshot_shape(snapshot: Mapping[str, Any]) -> None:
    _require(set(snapshot) == _SNAPSHOT_FIELDS, f"snapshot fields must be exact: {sorted(_SNAPSHOT_FIELDS)}")
    _require(snapshot["schema_version"] == SNAPSHOT_SCHEMA_VERSION, "unsupported snapshot schema")
    _require(_is_int(snapshot["sequence"]) and snapshot["sequence"] >= 0, "snapshot sequence is invalid")
    _require(_is_int(snapshot["tick"]) and snapshot["tick"] >= 0, "snapshot tick is invalid")
    _require(isinstance(snapshot["event_id"], str) and bool(snapshot["event_id"]), "snapshot event_id is invalid")
    _require_hash(snapshot["event_hash"], "snapshot event_hash")
    _require_hash(snapshot["state_hash"], "snapshot state_hash")
    _require(isinstance(snapshot["state"], dict), "snapshot state must be an object")
    _require(sha256_json(snapshot["state"]) == snapshot["state_hash"], "snapshot embedded state hash mismatch")


def _validate_snapshots(
    snapshots: list[dict[str, Any]], events: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], StateReducer]:
    _require(bool(snapshots), "archive must contain at least the final checkpoint snapshot")
    previous_sequence = -1
    by_sequence: dict[int, dict[str, Any]] = {}
    for snapshot in snapshots:
        _validate_snapshot_shape(snapshot)
        sequence = snapshot["sequence"]
        _require(sequence > previous_sequence, "snapshots must have unique increasing sequences")
        _require(sequence < len(events), "snapshot points beyond the journal")
        previous_sequence = sequence
        by_sequence[sequence] = snapshot

    reducer = StateReducer()
    for event in events:
        try:
            reducer.apply(event)
        except (ContractViolation, ReplayViolation, KeyError, TypeError, ValueError) as exc:
            raise StorageViolation(f"state replay failed at sequence {event.get('sequence')}: {exc}") from exc
        snapshot = by_sequence.get(event["sequence"])
        if snapshot is None:
            continue
        _require(snapshot["tick"] == event["tick"], "snapshot tick does not match its event")
        _require(snapshot["event_id"] == event["event_id"], "snapshot event_id does not match its event")
        _require(snapshot["event_hash"] == event["event_hash"], "snapshot event_hash does not match its event")
        replayed = reducer.snapshot()
        _require(snapshot["state_hash"] == sha256_json(replayed), "snapshot does not match event replay")
        _require(_same_json(snapshot["state"], replayed), "snapshot state differs from event replay")

    _require(snapshots[-1]["sequence"] == len(events) - 1, "final journal event must have a checkpoint snapshot")
    return snapshots, reducer


def _prepare_bundle(bundle: SaveBundle) -> tuple[dict[str, bytes], dict[str, Any]]:
    for label, value in (
        ("experiment_id", bundle.experiment_id),
        ("version", bundle.version),
        ("hypothesis", bundle.hypothesis),
    ):
        _require(isinstance(value, str) and bool(value.strip()), f"{label} must be non-empty text")
    _require(isinstance(bundle.variables, Mapping), "variables must be an object")
    _require(_is_int(bundle.seed) and bundle.seed >= 0, "seed must be a non-negative integer")
    _require(isinstance(bundle.config, Mapping), "config must be an object")
    config = deepcopy(dict(bundle.config))
    try:
        validate_config(config)
    except (ContractViolation, KeyError, TypeError, ValueError) as exc:
        raise StorageViolation(f"invalid archive config: {exc}") from exc
    _require(config["seed"] == bundle.seed, "bundle seed does not match config seed")

    events = _event_list(bundle.events)
    journal, final_reducer = _validate_events(events, config)
    initial_state = deepcopy(dict(bundle.initial_state)) if bundle.initial_state is not None else deepcopy(events[0]["payload"])
    _require(_same_json(initial_state, events[0]["payload"]), "initial_state must equal the world_initialized payload")
    config_hash = sha256_json(config)
    rules_hash = sha256_json(config["rules"])
    if bundle.rules_hash is not None:
        _require_hash(bundle.rules_hash, "rules_hash")
        _require(bundle.rules_hash == rules_hash, "supplied rules_hash does not match config rules")
    root_payload = events[0]["payload"]
    _require(
        _same_json(root_payload, build_initial_payload(config)),
        "world_initialized payload does not exactly match the validated config",
    )
    _require(root_payload.get("config_hash") == config_hash, "world_initialized config_hash does not match config")
    _require(root_payload.get("rules_hash") == rules_hash, "world_initialized rules_hash does not match config")

    snapshots = _snapshot_list(bundle.snapshots, events)
    final_event = events[-1]
    final_state = final_reducer.snapshot()
    final_record = snapshot_record(final_state, final_event)
    final_sequences = [item.get("sequence") for item in snapshots if isinstance(item, Mapping)]
    if final_event["sequence"] not in final_sequences:
        snapshots.append(final_record)
    snapshots.sort(key=lambda item: item.get("sequence", -1))
    snapshots, checked_reducer = _validate_snapshots(snapshots, events)
    _require(checked_reducer.snapshot_hash() == final_reducer.snapshot_hash(), "checkpoint reducer mismatch")

    _require(isinstance(bundle.metrics, Mapping), "metrics must be an object")
    _require(isinstance(bundle.anomalies, Sequence) and not isinstance(bundle.anomalies, (str, bytes, bytearray)), "anomalies must be a sequence")
    anomalies = [deepcopy(dict(item)) for item in bundle.anomalies]
    _require(isinstance(bundle.evidence, Mapping), "evidence must be an object")
    _require(isinstance(bundle.metadata, Mapping), "checkpoint metadata must be an object")
    metrics = deepcopy(dict(bundle.metrics))
    evidence = deepcopy(dict(bundle.evidence))
    metadata = deepcopy(dict(bundle.metadata))

    event_payload = canonical_jsonl_bytes(events)
    snapshot_payload = canonical_jsonl_bytes(snapshots)
    ledger_hash = sha256_bytes(event_payload)
    snapshot_hash = sha256_bytes(snapshot_payload)
    current_code_hash = _default_code_hash()
    code_hash = current_code_hash if bundle.code_hash is None else bundle.code_hash
    _require_hash(code_hash, "code_hash")
    _require(
        code_hash == current_code_hash,
        "supplied code_hash does not match the current experiment source tree",
    )

    checkpoint = {
        "schema_version": CHECKPOINT_SCHEMA_VERSION,
        "event_count": len(events),
        "sequence": final_event["sequence"],
        "tick": final_event["tick"],
        "journal_head_event_id": final_event["event_id"],
        "journal_head_hash": journal.head_hash,
        "ledger_hash": ledger_hash,
        "state_hash": final_reducer.snapshot_hash(),
        "metadata": metadata,
    }
    report = _normalise_report(bundle.report)
    artifacts: dict[str, bytes] = {
        ARCHIVE_PATHS["config"]: _canonical_document(config),
        ARCHIVE_PATHS["initial_state"]: _canonical_document(initial_state),
        ARCHIVE_PATHS["events"]: deterministic_gzip(event_payload),
        ARCHIVE_PATHS["snapshots"]: deterministic_gzip(snapshot_payload),
        ARCHIVE_PATHS["metrics"]: _canonical_document(metrics),
        ARCHIVE_PATHS["anomalies"]: canonical_jsonl_bytes(anomalies),
        ARCHIVE_PATHS["evidence"]: _canonical_document(evidence),
        ARCHIVE_PATHS["checkpoint"]: _canonical_document(checkpoint),
        ARCHIVE_PATHS["report"]: report.encode("utf-8"),
    }
    file_hashes = {path: sha256_bytes(data) for path, data in sorted(artifacts.items())}
    manifest_body: dict[str, Any] = {
        "schema_version": ARCHIVE_SCHEMA_VERSION,
        "experiment_id": bundle.experiment_id,
        "version": bundle.version,
        "hypothesis": bundle.hypothesis,
        "variables": deepcopy(dict(bundle.variables)),
        "seed": bundle.seed,
        "initial_state": initial_state,
        "initial_state_hash": sha256_json(initial_state),
        "config": config,
        "config_hash": config_hash,
        "code_hash": code_hash,
        "rules_hash": rules_hash,
        "ledger_hash": ledger_hash,
        "snapshot_hash": snapshot_hash,
        "event_count": len(events),
        "snapshot_count": len(snapshots),
        "tick_range": {"first": events[0]["tick"], "last": events[-1]["tick"]},
        "paths": deepcopy(ARCHIVE_PATHS),
        "file_hashes": file_hashes,
        "checkpoint": {
            "event_count": checkpoint["event_count"],
            "sequence": checkpoint["sequence"],
            "tick": checkpoint["tick"],
            "journal_head_event_id": checkpoint["journal_head_event_id"],
            "journal_head_hash": checkpoint["journal_head_hash"],
            "state_hash": checkpoint["state_hash"],
        },
    }
    manifest = {**manifest_body, "manifest_hash": sha256_json(manifest_body)}
    artifacts[ARCHIVE_PATHS["manifest"]] = _canonical_document(manifest)
    return artifacts, manifest


def _atomic_write(path: Path, data: bytes, *, overwrite: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        raise FileExistsError(f"refusing to overwrite archive artifact: {path}")
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists() and not overwrite:
            raise FileExistsError(f"refusing to overwrite archive artifact: {path}")
        os.replace(temporary, path)
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


class RunArchive:
    """Write, verify, replay, and resume one deterministic run directory."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)

    def path(self, key: str) -> Path:
        try:
            relative = ARCHIVE_PATHS[key]
        except KeyError as exc:
            raise KeyError(f"unknown archive path key: {key}") from exc
        return self.root / relative

    @property
    def manifest_path(self) -> Path:
        return self.path("manifest")

    def write(self, bundle: SaveBundle, *, overwrite: bool = False) -> dict[str, Any]:
        """Write an archive once; replacement requires explicit ``overwrite=True``."""

        _require(isinstance(overwrite, bool), "overwrite must be boolean")
        artifacts, manifest = _prepare_bundle(bundle)
        root = self.root.absolute()
        if not overwrite:
            if root.exists():
                raise FileExistsError(f"refusing to overwrite run archive: {root}")
            root.parent.mkdir(parents=True, exist_ok=True)
            staging = Path(tempfile.mkdtemp(prefix=f".{root.name}.staging-", dir=root.parent))
            try:
                for relative, data in sorted(artifacts.items(), key=lambda item: (item[0] == ARCHIVE_PATHS["manifest"], item[0])):
                    _atomic_write(staging / relative, data, overwrite=False)
                if root.exists():
                    raise FileExistsError(f"refusing to overwrite run archive: {root}")
                os.rename(staging, root)
            finally:
                if staging.exists():
                    shutil.rmtree(staging)
        else:
            _require(not root.is_symlink(), "archive root may not be a symbolic link")
            root.mkdir(parents=True, exist_ok=True)
            for relative, data in sorted(artifacts.items(), key=lambda item: (item[0] == ARCHIVE_PATHS["manifest"], item[0])):
                _atomic_write(root / relative, data, overwrite=True)
        return deepcopy(manifest)

    # A named alias makes checkpoint intent clear at engine call sites.
    def save_checkpoint(self, bundle: SaveBundle, *, overwrite: bool = False) -> dict[str, Any]:
        return self.write(bundle, overwrite=overwrite)

    checkpoint = save_checkpoint

    def _read_contract_files(self) -> tuple[dict[str, Any], dict[str, bytes]]:
        root = self.root.absolute()
        _require(root.is_dir(), f"archive directory does not exist: {root}")
        _require(not root.is_symlink(), "archive root may not be a symbolic link")
        allowed_entries = set(ARCHIVE_PATHS.values()) | {"variants"}
        for entry in root.iterdir():
            _require(not entry.is_symlink(), f"archive entry may not be a symbolic link: {entry.name}")
            _require(entry.name in allowed_entries, f"unexpected archive entry: {entry.name}")
            if entry.name == "variants":
                _require(entry.is_dir(), "archive variants entry must be a directory")
            else:
                _require(entry.is_file(), f"archive contract entry must be a file: {entry.name}")
        manifest_path = root / ARCHIVE_PATHS["manifest"]
        _require(manifest_path.is_file() and not manifest_path.is_symlink(), "manifest.json is missing or unsafe")
        manifest_bytes = manifest_path.read_bytes()
        manifest = _strict_document(manifest_bytes, ARCHIVE_PATHS["manifest"])
        self._validate_manifest_shape(manifest)
        expected_paths = set(ARCHIVE_PATHS.values()) - {ARCHIVE_PATHS["manifest"]}
        _require(set(manifest["file_hashes"]) == expected_paths, "manifest file_hashes do not match the archive path contract")
        artifacts: dict[str, bytes] = {}
        for relative in sorted(expected_paths):
            path = root / relative
            _require(path.is_file() and not path.is_symlink(), f"archive artifact is missing or unsafe: {relative}")
            data = path.read_bytes()
            expected_hash = _require_hash(manifest["file_hashes"][relative], f"file hash for {relative}")
            _require(sha256_bytes(data) == expected_hash, f"archive artifact hash mismatch: {relative}")
            artifacts[relative] = data
        return manifest, artifacts

    @staticmethod
    def _validate_manifest_shape(manifest: Any) -> None:
        _require(isinstance(manifest, dict), "manifest must be an object")
        _require(set(manifest) == _MANIFEST_FIELDS, f"manifest fields must be exact: {sorted(_MANIFEST_FIELDS)}")
        _require(manifest["schema_version"] == ARCHIVE_SCHEMA_VERSION, "unsupported archive schema")
        for field_name in ("experiment_id", "version", "hypothesis"):
            value = manifest[field_name]
            _require(isinstance(value, str) and bool(value.strip()), f"manifest {field_name} is invalid")
        _require(isinstance(manifest["variables"], dict), "manifest variables must be an object")
        _require(_is_int(manifest["seed"]) and manifest["seed"] >= 0, "manifest seed is invalid")
        _require(isinstance(manifest["initial_state"], dict), "manifest initial_state must be an object")
        _require(isinstance(manifest["config"], dict), "manifest config must be an object")
        for hash_field in (
            "initial_state_hash",
            "config_hash",
            "code_hash",
            "rules_hash",
            "ledger_hash",
            "snapshot_hash",
            "manifest_hash",
        ):
            _require_hash(manifest[hash_field], f"manifest {hash_field}")
        _require(_is_int(manifest["event_count"]) and manifest["event_count"] > 0, "manifest event_count is invalid")
        _require(_is_int(manifest["snapshot_count"]) and manifest["snapshot_count"] > 0, "manifest snapshot_count is invalid")
        tick_range = manifest["tick_range"]
        _require(isinstance(tick_range, dict) and set(tick_range) == {"first", "last"}, "manifest tick_range is invalid")
        _require(_is_int(tick_range["first"]) and _is_int(tick_range["last"]), "manifest tick range values are invalid")
        _require(0 <= tick_range["first"] <= tick_range["last"], "manifest tick range is backwards")
        _require(manifest["paths"] == ARCHIVE_PATHS, "manifest paths do not match the archive contract")
        _require(isinstance(manifest["file_hashes"], dict), "manifest file_hashes must be an object")
        _require(isinstance(manifest["checkpoint"], dict), "manifest checkpoint must be an object")
        body = {key: value for key, value in manifest.items() if key != "manifest_hash"}
        _require(sha256_json(body) == manifest["manifest_hash"], "manifest commitment mismatch")

    def _load_verified(self, *, require_current_code: bool = True) -> LoadedArchive:
        _require(isinstance(require_current_code, bool), "require_current_code must be boolean")
        manifest, artifacts = self._read_contract_files()
        if require_current_code:
            _require(
                manifest["code_hash"] == _default_code_hash(),
                "archive code_hash does not match the current package source",
            )
        config = _strict_document(artifacts[ARCHIVE_PATHS["config"]], ARCHIVE_PATHS["config"])
        initial_state = _strict_document(artifacts[ARCHIVE_PATHS["initial_state"]], ARCHIVE_PATHS["initial_state"])
        metrics = _strict_document(artifacts[ARCHIVE_PATHS["metrics"]], ARCHIVE_PATHS["metrics"])
        evidence = _strict_document(artifacts[ARCHIVE_PATHS["evidence"]], ARCHIVE_PATHS["evidence"])
        checkpoint = _strict_document(artifacts[ARCHIVE_PATHS["checkpoint"]], ARCHIVE_PATHS["checkpoint"])
        event_payload, event_values = _strict_gzip_jsonl(artifacts[ARCHIVE_PATHS["events"]], ARCHIVE_PATHS["events"])
        snapshot_payload, snapshot_values = _strict_gzip_jsonl(
            artifacts[ARCHIVE_PATHS["snapshots"]], ARCHIVE_PATHS["snapshots"]
        )
        anomaly_values = _strict_jsonl(artifacts[ARCHIVE_PATHS["anomalies"]], ARCHIVE_PATHS["anomalies"])
        try:
            report = artifacts[ARCHIVE_PATHS["report"]].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise StorageViolation("report.md is not UTF-8") from exc
        _require(report == _normalise_report(report), "report.md must use canonical LF line endings")

        _require(isinstance(config, dict), "config.json must contain an object")
        try:
            validate_config(config)
        except (ContractViolation, KeyError, TypeError, ValueError) as exc:
            raise StorageViolation(f"archived config is invalid: {exc}") from exc
        _require(isinstance(initial_state, dict), "initial_state.json must contain an object")
        _require(isinstance(metrics, dict), "metrics.json must contain an object")
        _require(isinstance(evidence, dict), "evidence.json must contain an object")
        _require(all(isinstance(item, dict) for item in anomaly_values), "every anomaly must be an object")
        _require(all(isinstance(item, dict) for item in event_values), "every event must be an object")
        _require(all(isinstance(item, dict) for item in snapshot_values), "every snapshot must be an object")

        _require(_same_json(config, manifest["config"]), "config.json differs from manifest config")
        _require(_same_json(initial_state, manifest["initial_state"]), "initial_state.json differs from manifest initial_state")
        _require(config["seed"] == manifest["seed"], "manifest seed differs from config")
        _require(sha256_json(config) == manifest["config_hash"], "manifest config_hash mismatch")
        _require(sha256_json(config["rules"]) == manifest["rules_hash"], "manifest rules_hash mismatch")
        _require(sha256_json(initial_state) == manifest["initial_state_hash"], "manifest initial_state_hash mismatch")
        _require(sha256_bytes(event_payload) == manifest["ledger_hash"], "manifest ledger_hash mismatch")
        _require(sha256_bytes(snapshot_payload) == manifest["snapshot_hash"], "manifest snapshot_hash mismatch")
        _require(len(event_values) == manifest["event_count"], "manifest event_count mismatch")
        _require(len(snapshot_values) == manifest["snapshot_count"], "manifest snapshot_count mismatch")

        events = [deepcopy(item) for item in event_values]
        snapshots = [deepcopy(item) for item in snapshot_values]
        journal, reducer = _validate_events(events, config)
        _require(_same_json(initial_state, events[0]["payload"]), "archive initial_state differs from the root event")
        _require(
            _same_json(events[0]["payload"], build_initial_payload(config)),
            "archive world_initialized payload does not exactly match the validated config",
        )
        _require(events[0]["payload"].get("config_hash") == manifest["config_hash"], "root event config_hash mismatch")
        _require(events[0]["payload"].get("rules_hash") == manifest["rules_hash"], "root event rules_hash mismatch")
        snapshots, snapshot_reducer = _validate_snapshots(snapshots, events)
        _require(snapshot_reducer.snapshot_hash() == reducer.snapshot_hash(), "final snapshot reducer mismatch")
        _require(journal.digest() == manifest["ledger_hash"], "journal digest mismatch")
        _require(
            manifest["tick_range"] == {"first": events[0]["tick"], "last": events[-1]["tick"]},
            "manifest tick_range mismatch",
        )
        self._validate_checkpoint(checkpoint, manifest, events, reducer)
        # Loading is an acceptance boundary, not merely a hash check.  The
        # independent audit closes completed settlements and recomputes every
        # runtime observation projection before archived private data can be
        # served or resumed.
        from .audit import run_audit

        semantic_audit = run_audit(
            journal,
            reducer,
            cycle_ticks=config["cycle_ticks"],
            check_macro=False,
            check_narrative=False,
        )
        _require(
            semantic_audit["verdict"] == "PASS",
            "archive failed independent causal, projection, or settlement-closure audit",
        )

        return LoadedArchive(
            manifest=deepcopy(manifest),
            config=deepcopy(config),
            initial_state=deepcopy(initial_state),
            events=tuple(deepcopy(events)),
            snapshots=tuple(deepcopy(snapshots)),
            metrics=deepcopy(metrics),
            anomalies=tuple(deepcopy(anomaly_values)),
            evidence=deepcopy(evidence),
            report=report,
            checkpoint=deepcopy(checkpoint),
        )

    @staticmethod
    def _validate_checkpoint(
        checkpoint: Any,
        manifest: Mapping[str, Any],
        events: list[dict[str, Any]],
        reducer: StateReducer,
    ) -> None:
        _require(isinstance(checkpoint, dict), "checkpoint must be an object")
        _require(set(checkpoint) == _CHECKPOINT_FIELDS, f"checkpoint fields must be exact: {sorted(_CHECKPOINT_FIELDS)}")
        _require(checkpoint["schema_version"] == CHECKPOINT_SCHEMA_VERSION, "unsupported checkpoint schema")
        _require(isinstance(checkpoint["metadata"], dict), "checkpoint metadata must be an object")
        for field_name in ("event_count", "sequence", "tick"):
            _require(_is_int(checkpoint[field_name]) and checkpoint[field_name] >= 0, f"checkpoint {field_name} is invalid")
        for field_name in ("journal_head_hash", "ledger_hash", "state_hash"):
            _require_hash(checkpoint[field_name], f"checkpoint {field_name}")
        final_event = events[-1]
        expected = {
            "event_count": len(events),
            "sequence": final_event["sequence"],
            "tick": final_event["tick"],
            "journal_head_event_id": final_event["event_id"],
            "journal_head_hash": final_event["event_hash"],
            "ledger_hash": manifest["ledger_hash"],
            "state_hash": reducer.snapshot_hash(),
        }
        for field_name, value in expected.items():
            _require(checkpoint[field_name] == value, f"checkpoint {field_name} commitment mismatch")
        _require(
            manifest["checkpoint"]
            == {
                "event_count": checkpoint["event_count"],
                "sequence": checkpoint["sequence"],
                "tick": checkpoint["tick"],
                "journal_head_event_id": checkpoint["journal_head_event_id"],
                "journal_head_hash": checkpoint["journal_head_hash"],
                "state_hash": checkpoint["state_hash"],
            },
            "manifest checkpoint summary mismatch",
        )

    def verify(self, *, require_current_code: bool = True) -> dict[str, Any]:
        """Verify bytes, causal replay, snapshots, checkpoint and source binding.

        ``require_current_code=False`` is an explicit historical-inspection
        escape hatch. Normal loading, replay and resume always require the
        archive to have been produced by the current package source.
        """

        return deepcopy(
            self._load_verified(require_current_code=require_current_code).manifest
        )

    def load(self) -> LoadedArchive:
        """Return archive data only after complete fail-closed verification."""

        return self._load_verified()

    @staticmethod
    def _target_tick(loaded: LoadedArchive, through_tick: int | None) -> int:
        last_tick = loaded.events[-1]["tick"]
        if through_tick is None:
            return last_tick
        _require(_is_int(through_tick) and through_tick >= 0, "through_tick must be a non-negative integer")
        _require(through_tick <= last_tick, f"through_tick {through_tick} is beyond archived time {last_tick}")
        return through_tick

    def load_events(self, *, through_tick: int | None = None) -> list[dict[str, Any]]:
        loaded = self._load_verified()
        target = self._target_tick(loaded, through_tick)
        return [deepcopy(event) for event in loaded.events if event["tick"] <= target]

    def replay(self, *, through_tick: int | None = None) -> ReplayResult:
        """Rebuild through an arbitrary non-future tick using a verified snapshot."""

        loaded = self._load_verified()
        target = self._target_tick(loaded, through_tick)
        events = [deepcopy(event) for event in loaded.events if event["tick"] <= target]
        _require(bool(events), "no root event exists at the requested tick")
        journal = _replay_config_bound_journal(events, loaded.config)

        final_sequence = events[-1]["sequence"]
        eligible = [item for item in loaded.snapshots if item["sequence"] <= final_sequence and item["tick"] <= target]
        selected = max(eligible, key=lambda item: item["sequence"]) if eligible else None
        if selected is None:
            reducer = StateReducer.replay(events)
            snapshot_sequence = None
        else:
            # _load_verified independently replayed and checked this exact state.
            reducer = StateReducer.from_verified_snapshot(
                selected["state"],
                sequence=selected["sequence"],
                prior_events=events[: selected["sequence"] + 1],
            )
            for event in events[selected["sequence"] + 1 :]:
                reducer.apply(event)
            snapshot_sequence = selected["sequence"]

        # Keep a second pure-from-origin reduction as the final equivalence gate.
        origin_reducer = StateReducer.replay(events)
        _require(reducer.snapshot_hash() == origin_reducer.snapshot_hash(), "snapshot-assisted replay diverged from event replay")
        _require(reducer.last_sequence == final_sequence, "replay stopped at the wrong journal sequence")
        _require(reducer.snapshot()["tick"] <= target, "replay admitted a future event")
        return ReplayResult(
            journal=journal,
            reducer=reducer,
            through_tick=target,
            snapshot_sequence=snapshot_sequence,
            manifest=deepcopy(loaded.manifest),
        )

    def resume(self) -> ResumePoint:
        """Return a fully verified journal/reducer pair ready for continuation."""

        loaded = self._load_verified()
        target = loaded.checkpoint["tick"]
        events = [deepcopy(event) for event in loaded.events]
        journal = _replay_config_bound_journal(events, loaded.config)
        final_snapshot = loaded.snapshots[-1]
        reducer = StateReducer.from_verified_snapshot(
            final_snapshot["state"],
            sequence=final_snapshot["sequence"],
            prior_events=events,
        )
        # The snapshot was already compared with a pure reduction in _load_verified.
        _require(reducer.snapshot_hash() == loaded.checkpoint["state_hash"], "resume state commitment mismatch")
        _require(journal.head_hash == loaded.checkpoint["journal_head_hash"], "resume journal commitment mismatch")
        _require(reducer.snapshot()["tick"] == target, "resume checkpoint tick mismatch")
        return ResumePoint(
            journal=journal,
            reducer=reducer,
            metadata=deepcopy(loaded.checkpoint["metadata"]),
            manifest=deepcopy(loaded.manifest),
        )


__all__ = [
    "ARCHIVE_PATHS",
    "ARCHIVE_SCHEMA_VERSION",
    "CHECKPOINT_SCHEMA_VERSION",
    "SNAPSHOT_SCHEMA_VERSION",
    "LoadedArchive",
    "ReplayResult",
    "ResumePoint",
    "RunArchive",
    "SaveBundle",
    "SnapshotRecord",
    "StorageViolation",
    "snapshot_record",
]
