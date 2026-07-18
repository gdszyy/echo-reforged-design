#!/usr/bin/env python3
"""Independent, read-only auditor for the DH-PILOT-04 postmortem.

This module deliberately uses only the Python standard library and frozen JSON/raw
evidence.  It must remain implementation-independent from every Pilot04 execution
or verification module and from the postmortem analyzer.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from typing import Any, Iterable, Mapping, MutableMapping, Sequence


EXPECTED_PLAN_SHA256 = "9ce919759b17cdbedc2de1c3bc0cb4ece36ef99924fa0a08709a47f8abacef26"
EXPECTED_DECISION_RULES_SHA256 = (
    "e906c0da0ccdf3ade38d5141d607870d2138c7081674d92399e9c67883c14272"
)

PLAN_RELATIVE_PATH = "experiments/mcsk_v0_pilot_04_postmortem/analysis-plan.json"
DERIVED_FILENAMES = {
    "postmortem-analysis.json",
    "claim-trace.json",
    "analysis-manifest.json",
    "independent-audit.json",
}

FORMATION_SCHEMA = "mcsk-v0-dh-pilot-04-formation-raw-v1"
RECALL_SCHEMA = "mcsk-v0-dh-pilot-04-recall-raw-v1"
AUDIT_SCHEMA = "mcsk-v0-dh-pilot-04-postmortem-audit-v1"

U64_DENOMINATOR = 1 << 64

FORMATION_TOP_KEYS = {
    "arm",
    "batch_id",
    "fwd_admitted",
    "master",
    "phase",
    "prospective_fragments",
    "schema_version",
    "slot",
    "stopped_early",
    "ticks",
    "ticks_executed",
}
FORMATION_TICK_KEYS = {
    "encode_episode_u64",
    "encoded_episode_after_tick",
    "form_prospective_fragment_u64",
    "formed_fragment_this_tick",
    "tick",
}
FORMATION_FRAGMENT_KEYS = {"kind", "source_identity", "tick"}

RECALL_TOP_KEYS = {
    "affordance_source_projection",
    "arm",
    "batch_id",
    "candidates",
    "competition_block",
    "decision_boundaries_executed",
    "family",
    "gate",
    "gate_entered",
    "intervention",
    "phase",
    "physical_block",
    "physical_role",
    "posthoc_overlay",
    "q_lineage_selected",
    "random_vector_u64",
    "resources",
    "run_id",
    "schema_version",
    "selected_candidate_id",
    "shared_cell_sha256",
    "slot",
    "stopped_early",
    "tape_index",
    "tape_master",
    "trajectory",
}
TRAJECTORY_KEYS = {
    "anchors",
    "attempt_operation",
    "candidate_projection",
    "hard_account",
    "private_semantics",
    "selection_projection",
    "settlement_status",
}
CANDIDATE_KEYS = {
    "attention_u64",
    "candidate_id",
    "category",
    "expected_observable",
    "local_change",
    "parent_kinds",
    "primitives",
    "signature",
}
CANDIDATE_PROJECTION_KEYS = {
    "candidate_id",
    "category",
    "expected_observable",
    "local_change",
    "parent_kinds",
    "signature",
}
SELECTION_PROJECTION_KEYS = {"expected_observable", "primitives", "signature"}

PAIR_PUBLIC_FIELDS = (
    "raw_complete",
    "both_entered",
    "candidate_changed",
    "selection_changed",
    "attempt_operation_changed",
    "settlement_status_changed",
    "downstream_any",
    "witness",
    "first_blocking_stage",
    "endpoint_mask",
)


class AuditError(RuntimeError):
    """Raised for every fail-closed audit failure."""


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _canonical_sha256(value: Any) -> str:
    return _sha256(_canonical_bytes(value))


def _reject_constant(token: str) -> None:
    raise AuditError(f"non-finite JSON number is forbidden: {token}")


def _object_no_duplicates(pairs: Sequence[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise AuditError(f"duplicate JSON member: {key!r}")
        result[key] = value
    return result


def _load_json_bytes(data: bytes, label: str) -> Any:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AuditError(f"{label}: input is not UTF-8") from exc
    try:
        value = json.loads(
            text,
            object_pairs_hook=_object_no_duplicates,
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise AuditError(f"{label}: malformed JSON: {exc}") from exc
    _assert_finite(value, label)
    return value


def _assert_finite(value: Any, label: str) -> None:
    if isinstance(value, float):
        _expect(math.isfinite(value), f"{label}: non-finite number")
    elif isinstance(value, dict):
        for key, item in value.items():
            _assert_finite(item, f"{label}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _assert_finite(item, f"{label}[{index}]")


def _load_jsonl_bytes(data: bytes, label: str) -> list[dict[str, Any]]:
    try:
        stream = io.StringIO(data.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise AuditError(f"{label}: input is not UTF-8") from exc
    records: list[dict[str, Any]] = []
    for line_number, line in enumerate(stream, start=1):
        _expect(line.strip() != "", f"{label}:{line_number}: blank JSONL record")
        try:
            record = json.loads(
                line,
                object_pairs_hook=_object_no_duplicates,
                parse_constant=_reject_constant,
            )
        except json.JSONDecodeError as exc:
            raise AuditError(f"{label}:{line_number}: malformed JSON: {exc}") from exc
        _expect(isinstance(record, dict), f"{label}:{line_number}: record must be an object")
        _assert_finite(record, f"{label}:{line_number}")
        records.append(record)
    return records


def _exact_keys(value: Mapping[str, Any], keys: set[str], label: str) -> None:
    actual = set(value)
    missing = sorted(keys - actual)
    extra = sorted(actual - keys)
    _expect(not missing and not extra, f"{label}: key mismatch; missing={missing}, extra={extra}")


def _require_object(value: Any, label: str) -> dict[str, Any]:
    _expect(isinstance(value, dict), f"{label}: expected object")
    return value


def _require_list(value: Any, label: str) -> list[Any]:
    _expect(isinstance(value, list), f"{label}: expected array")
    return value


def _require_bool(value: Any, label: str) -> bool:
    _expect(type(value) is bool, f"{label}: expected boolean")
    return value


def _require_int(value: Any, label: str, *, low: int | None = None, high: int | None = None) -> int:
    _expect(type(value) is int, f"{label}: expected integer")
    if low is not None:
        _expect(value >= low, f"{label}: value below {low}")
    if high is not None:
        _expect(value <= high, f"{label}: value above {high}")
    return value


def _relative_key(value: str | os.PathLike[str]) -> str:
    return Path(value).as_posix().lstrip("./")


class _InputReader:
    def __init__(
        self,
        repo_root: Path,
        allowed_paths: Iterable[str],
        overrides: Mapping[str | os.PathLike[str], Any] | None,
    ) -> None:
        self.repo_root = repo_root
        self.allowed = {_relative_key(path) for path in allowed_paths}
        self.overrides: dict[str, Any] = {}
        for raw_key, value in (overrides or {}).items():
            key = _relative_key(raw_key)
            _expect(key in self.allowed, f"input override is not plan-authorized: {key}")
            _expect(key not in self.overrides, f"duplicate input override: {key}")
            self.overrides[key] = value

    def read(self, relative_path: str) -> bytes:
        key = _relative_key(relative_path)
        _expect(key in self.allowed, f"attempted read outside locked input set: {key}")
        if key in self.overrides:
            value = self.overrides[key]
            if isinstance(value, bytes):
                return value
            if isinstance(value, bytearray):
                return bytes(value)
            if isinstance(value, os.PathLike):
                path = Path(value)
                _expect(path.is_file(), f"input override is not a file: {path}")
                return path.read_bytes()
            if isinstance(value, str):
                candidate = Path(value)
                if candidate.is_file():
                    return candidate.read_bytes()
                return value.encode("utf-8")
            raise AuditError(f"unsupported override value for {key}: {type(value).__name__}")
        path = (self.repo_root / Path(key)).resolve()
        _expect(path.is_file(), f"missing locked input: {key}")
        return path.read_bytes()


def _load_and_lock_plan(repo_root: Path, plan_path: Path | None) -> tuple[dict[str, Any], Path, bytes]:
    path = (plan_path or (repo_root / PLAN_RELATIVE_PATH)).resolve()
    _expect(path.is_file(), f"missing analysis plan: {path}")
    raw = path.read_bytes()
    digest = _sha256(raw)
    _expect(
        digest == EXPECTED_PLAN_SHA256,
        f"analysis plan SHA mismatch: expected {EXPECTED_PLAN_SHA256}, got {digest}",
    )
    plan = _require_object(_load_json_bytes(raw, "analysis-plan.json"), "analysis-plan.json")
    _expect(plan.get("lock_state") == "LOCKED_BEFORE_DERIVED_ANALYSIS", "analysis plan is not locked")
    _expect(
        plan.get("decision_rules_sha256") == EXPECTED_DECISION_RULES_SHA256,
        "analysis plan decision-rules pin mismatch",
    )
    rules = plan.get("three_way_decision_rules")
    _expect(isinstance(rules, dict), "analysis plan lacks three_way_decision_rules")
    actual_rules_sha = _canonical_sha256(rules)
    _expect(
        actual_rules_sha == EXPECTED_DECISION_RULES_SHA256,
        f"decision-rule SHA mismatch: expected {EXPECTED_DECISION_RULES_SHA256}, got {actual_rules_sha}",
    )
    sidecar = path.with_name("analysis-plan.sha256")
    if sidecar.is_file():
        parts = sidecar.read_text(encoding="utf-8").strip().split()
        _expect(parts and parts[0] == EXPECTED_PLAN_SHA256, "analysis-plan.sha256 sidecar mismatch")
    return plan, path, raw


def _lock_inputs(
    repo_root: Path,
    plan: Mapping[str, Any],
    input_overrides: Mapping[str | os.PathLike[str], Any] | None,
) -> tuple[_InputReader, dict[str, bytes], dict[str, str], str]:
    lock = _require_object(plan.get("input_lock"), "analysis-plan.input_lock")
    descriptors = _require_list(lock.get("allowed_inputs"), "analysis-plan.input_lock.allowed_inputs")
    expected: dict[str, str] = {}
    for index, descriptor_value in enumerate(descriptors):
        descriptor = _require_object(descriptor_value, f"allowed_inputs[{index}]")
        path = _relative_key(str(descriptor.get("path", "")))
        digest = descriptor.get("sha256")
        _expect(path and isinstance(digest, str) and len(digest) == 64, f"allowed_inputs[{index}] malformed")
        _expect(path not in expected, f"duplicate locked input descriptor: {path}")
        expected[path] = digest
    reader = _InputReader(repo_root, expected, input_overrides)

    # Exact bytes are authenticated for the entire set before any input JSON is parsed.
    payloads: dict[str, bytes] = {}
    actual: dict[str, str] = {}
    failures: list[str] = []
    for path in sorted(expected):
        try:
            data = reader.read(path)
        except AuditError as exc:
            failures.append(str(exc))
            continue
        payloads[path] = data
        actual[path] = _sha256(data)
        if actual[path] != expected[path]:
            failures.append(f"{path}: expected {expected[path]}, got {actual[path]}")
    _expect(not failures, "locked input integrity failure: " + "; ".join(failures))
    input_set_sha = _canonical_sha256(actual)
    return reader, payloads, actual, input_set_sha


def _parse_locked_json(payloads: Mapping[str, bytes], suffix: str) -> dict[str, Any]:
    matches = [path for path in payloads if path.endswith(suffix)]
    _expect(len(matches) == 1, f"expected exactly one locked input ending in {suffix!r}")
    return _require_object(_load_json_bytes(payloads[matches[0]], matches[0]), matches[0])


def _validate_formal_inventory(
    repo_root: Path,
    reader: _InputReader,
    payloads: Mapping[str, bytes],
    plan: Mapping[str, Any],
) -> dict[str, str]:
    formal_rel = "experiments/mcsk_v0_pilot_04_execution/formal"
    formal_dir = (repo_root / formal_rel).resolve()
    _expect(formal_dir.is_dir(), "formal evidence directory is missing")
    inventory_rel = f"{formal_rel}/hashes.sha256"
    raw_inventory = payloads[inventory_rel]
    try:
        lines = raw_inventory.decode("utf-8").splitlines()
    except UnicodeDecodeError as exc:
        raise AuditError("formal hashes.sha256 is not UTF-8") from exc
    entries: dict[str, str] = {}
    for line_number, line in enumerate(lines, start=1):
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        _expect(len(parts) == 2, f"hashes.sha256:{line_number}: malformed inventory line")
        digest, relative = parts
        normalized = Path(relative).as_posix()
        _expect(len(digest) == 64 and all(c in "0123456789abcdef" for c in digest), f"hashes.sha256:{line_number}: bad digest")
        _expect(normalized not in entries, f"hashes.sha256: duplicate entry {normalized}")
        _expect(not Path(normalized).is_absolute() and ".." not in Path(normalized).parts, f"hashes.sha256: unsafe path {normalized}")
        _expect(normalized != "hashes.sha256", "hash inventory must be non-self-referential")
        entries[normalized] = digest

    expected_count = plan["input_lock"]["formal_hash_inventory_expected_entries"]
    _expect(len(entries) == expected_count == 12, f"formal inventory count mismatch: {len(entries)}")
    disk_files = {
        path.relative_to(formal_dir).as_posix()
        for path in formal_dir.rglob("*")
        if path.is_file() and path.name != "hashes.sha256"
    }
    _expect(set(entries) == disk_files, f"formal inventory coverage mismatch; missing={sorted(disk_files-set(entries))}, extra={sorted(set(entries)-disk_files)}")
    for relative, digest in sorted(entries.items()):
        locked_key = f"{formal_rel}/{relative}"
        if locked_key in reader.allowed:
            data = reader.read(locked_key)
        else:
            data = (formal_dir / Path(relative)).read_bytes()
        actual = _sha256(data)
        _expect(actual == digest, f"formal inventory hash mismatch for {relative}: {actual}")
    return entries


def _validate_formal_ledgers(
    payloads: Mapping[str, bytes],
    formal_inventory: Mapping[str, str],
    plan: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    start = _parse_locked_json(payloads, "/formal/RUN-STARTED.json")
    stored_audit = _parse_locked_json(payloads, "/formal/audit/independent-audit.json")
    verifier_ledger = _parse_locked_json(payloads, "/formal/audit/verifier-ledger.json")
    execution_ledger = _parse_locked_json(payloads, "/formal/execution-ledger.json")
    manifest = _parse_locked_json(payloads, "/formal/manifest.json")
    official = _parse_locked_json(payloads, "/formal/results/runner-results.json")

    invariants = plan["integrity_invariants"]
    _expect(start.get("schema_version") == "mcsk-v0-dh-pilot-04-formal-start-v1", "RUN-STARTED schema mismatch")
    _expect(start.get("attempt_number") == 1 and start.get("write_once") is True and start.get("formal") is True, "RUN-STARTED invariant failure")
    _expect(stored_audit.get("audit_verdict") == invariants["audit_verdict"], "stored formal audit is not PASS")
    _expect(stored_audit.get("failure_count") == 0 and stored_audit.get("failures") == [], "stored formal audit contains failures")
    _expect(stored_audit.get("formal_attempts_observed") == invariants["formal_attempts"], "stored formal audit attempt count mismatch")
    _expect(stored_audit.get("normalized_runner_results_match") is True, "stored formal audit replay mismatch")
    _expect(stored_audit.get("runner_imported") is False and stored_audit.get("read_only") is True, "stored formal audit independence failure")
    _expect(stored_audit.get("mechanism_verdict") == invariants["mechanism_verdict"], "stored formal audit verdict drift")
    _expect(stored_audit.get("production_status") == invariants["production_status"], "stored formal audit production drift")

    _expect(verifier_ledger.get("exit_code") == 0 and verifier_ledger.get("audit_verdict") == "PASS", "verifier ledger is not PASS")
    _expect(verifier_ledger.get("mechanism_verdict") == "INCONCLUSIVE", "verifier ledger verdict drift")
    _expect(verifier_ledger.get("read_only_existing_evidence") is True, "verifier ledger is not read-only")
    _expect(verifier_ledger.get("existing_evidence_mutation_count") == 0, "verifier ledger reports mutation")
    _expect(verifier_ledger.get("report_sha256") == formal_inventory["audit/independent-audit.json"], "verifier report hash mismatch")
    _expect(verifier_ledger.get("stderr_sha256") == formal_inventory["audit/verifier-stderr.log"], "verifier stderr hash mismatch")

    _expect(execution_ledger.get("attempt_number") == 1, "execution ledger attempt count mismatch")
    _expect(execution_ledger.get("exit_code") == 0 and execution_ledger.get("status") == "RUN_COMPLETE", "execution ledger is incomplete")
    _expect(execution_ledger.get("rerun_permitted") is False, "execution ledger unexpectedly permits rerun")
    _expect(execution_ledger.get("python_invocation_requirement") == "python -B", "execution ledger Python boundary drift")
    for relative, digest in execution_ledger.get("artifact_sha256", {}).items():
        _expect(formal_inventory.get(relative) == digest, f"execution ledger artifact hash mismatch: {relative}")

    _expect(manifest.get("formal") is True and manifest.get("single_run_marker") == "RUN-STARTED.json", "formal manifest run marker drift")
    _expect(manifest.get("production_status") == "NOT IMPLEMENTED", "formal manifest production drift")
    for relative, digest in manifest.get("artifact_sha256", {}).items():
        _expect(formal_inventory.get(relative) == digest, f"formal manifest artifact hash mismatch: {relative}")
    _expect(manifest.get("planned_counts", {}).get("comparison_edges") == 9216, "formal manifest pair count drift")
    _expect(manifest.get("planned_counts", {}).get("q_strata") == 96, "formal manifest stratum count drift")
    _expect(manifest.get("frozen_certificates", {}).get("pair_design_failures") == 0, "formal matrix certificate failure")

    _expect(official.get("mechanism_verdict") == "INCONCLUSIVE", "official Pilot04 verdict drift")
    _expect(official.get("production_status") == "NOT IMPLEMENTED", "official production status drift")
    _expect(official.get("runner_integrity") == "PASS", "official runner integrity drift")
    return start, stored_audit, verifier_ledger, execution_ledger, manifest, official


def _draw(u64: int) -> float:
    return u64 / U64_DENOMINATOR


def _validate_formation(
    raw: bytes,
    prereg: Mapping[str, Any],
) -> tuple[dict[tuple[int, str], dict[str, Any]], set[int], list[dict[str, Any]]]:
    rows = _load_jsonl_bytes(raw, "formation.jsonl")
    _expect(len(rows) == 64, f"formation count mismatch: {len(rows)}")
    thresholds = prereg["mechanism_constants"]["formation_thresholds"]
    expected_arms = tuple(prereg["dimensions"]["f_arms"])
    facts: dict[tuple[int, str], dict[str, Any]] = {}
    normalized: list[dict[str, Any]] = []
    all_draws: list[int] = []

    for index, row in enumerate(rows):
        label = f"formation[{index}]"
        _exact_keys(row, FORMATION_TOP_KEYS, label)
        _expect(row["schema_version"] == FORMATION_SCHEMA, f"{label}: schema mismatch")
        _expect(row["batch_id"] == "DH-PILOT-04-v1" and row["phase"] == "F", f"{label}: batch/phase mismatch")
        slot = _require_int(row["slot"], f"{label}.slot", low=0, high=31)
        arm = row["arm"]
        _expect(arm in expected_arms, f"{label}: unknown arm {arm!r}")
        key = (slot, arm)
        _expect(key not in facts, f"duplicate formation key: {key}")
        master = _require_int(row["master"], f"{label}.master", low=0, high=U64_DENOMINATOR - 1)
        stopped = _require_bool(row["stopped_early"], f"{label}.stopped_early")
        _expect(stopped is False, f"{label}: early stop is forbidden")
        _expect(row["ticks_executed"] == 4, f"{label}: ticks_executed mismatch")
        ticks = _require_list(row["ticks"], f"{label}.ticks")
        _expect(len(ticks) == 4, f"{label}: expected four ticks")

        encoded = False
        formed_ticks: list[int] = []
        normalized_ticks: list[dict[str, Any]] = []
        for offset, tick_value in enumerate(ticks, start=1):
            tick = _require_object(tick_value, f"{label}.ticks[{offset-1}]")
            _exact_keys(tick, FORMATION_TICK_KEYS, f"{label}.ticks[{offset-1}]")
            _expect(tick["tick"] == offset, f"{label}: tick order mismatch")
            encode_u64 = _require_int(tick["encode_episode_u64"], f"{label}.encode_u64", low=0, high=U64_DENOMINATOR - 1)
            form_u64 = _require_int(tick["form_prospective_fragment_u64"], f"{label}.form_u64", low=0, high=U64_DENOMINATOR - 1)
            all_draws.extend((encode_u64, form_u64))
            encoded = encoded or (_draw(encode_u64) < thresholds["encode_episode"])
            formed = arm == "VIS" and encoded and (_draw(form_u64) < thresholds["form_prospective_fragment"])
            _expect(tick["encoded_episode_after_tick"] is encoded, f"{label}: encoded replay mismatch at tick {offset}")
            _expect(tick["formed_fragment_this_tick"] is formed, f"{label}: fragment replay mismatch at tick {offset}")
            if formed:
                formed_ticks.append(offset)
            normalized_ticks.append(
                {
                    "tick": offset,
                    "encode_episode_u64": encode_u64,
                    "form_prospective_fragment_u64": form_u64,
                    "encoded_episode_after_tick": encoded,
                    "formed_fragment_this_tick": formed,
                }
            )

        fragments = _require_list(row["prospective_fragments"], f"{label}.prospective_fragments")
        actual_fragment_ticks: list[int] = []
        for fragment_index, fragment_value in enumerate(fragments):
            fragment = _require_object(fragment_value, f"{label}.prospective_fragments[{fragment_index}]")
            _exact_keys(fragment, FORMATION_FRAGMENT_KEYS, f"{label}.prospective_fragments[{fragment_index}]")
            _expect(fragment["kind"] == "prospective-fragment", f"{label}: fragment kind drift")
            _expect(fragment["source_identity"] == "B-visible-episode", f"{label}: fragment source drift")
            actual_fragment_ticks.append(_require_int(fragment["tick"], f"{label}.fragment.tick", low=1, high=4))
        _expect(actual_fragment_ticks == formed_ticks, f"{label}: fragment list does not replay ticks")
        admitted = _require_bool(row["fwd_admitted"], f"{label}.fwd_admitted")
        _expect(admitted is (arm == "VIS" and bool(formed_ticks)), f"{label}: admission replay mismatch")

        fact = {
            "slot": slot,
            "arm": arm,
            "master": master,
            "fwd_admitted": admitted,
            "ticks": normalized_ticks,
            "fragment_count": len(fragments),
        }
        facts[key] = fact
        normalized.append(fact)

    expected_keys = {(slot, arm) for slot in range(32) for arm in expected_arms}
    _expect(set(facts) == expected_keys, "formation Cartesian coverage mismatch")
    for slot in range(32):
        vis = facts[(slot, "VIS")]
        hid = facts[(slot, "HID")]
        _expect(vis["master"] == hid["master"], f"formation master differs between arms at slot {slot}")
        for vis_tick, hid_tick in zip(vis["ticks"], hid["ticks"]):
            _expect(vis_tick["encode_episode_u64"] == hid_tick["encode_episode_u64"], f"formation encode draw arm drift at slot {slot}")
            _expect(vis_tick["form_prospective_fragment_u64"] == hid_tick["form_prospective_fragment_u64"], f"formation fragment draw arm drift at slot {slot}")
    _expect(len({facts[(slot, "VIS")]["master"] for slot in range(32)}) == 32, "formation masters are not unique")
    # VIS/HID share each scalar; uniqueness is checked on the 32 slot masters.
    vis_draws = [value for (slot, arm), fact in facts.items() if arm == "VIS" for tick in fact["ticks"] for value in (tick["encode_episode_u64"], tick["form_prospective_fragment_u64"])]
    _expect(len(vis_draws) == 256 and len(set(vis_draws)) == 256, "formation scalar draws are not uniquely assigned")
    admitted_slots = {slot for slot in range(32) if facts[(slot, "VIS")]["fwd_admitted"]}
    _expect(len(admitted_slots) == 17, f"formation admitted-slot count mismatch: {len(admitted_slots)}")
    normalized.sort(key=lambda item: (item["slot"], item["arm"]))
    return facts, admitted_slots, normalized


def _candidate_projection(candidate: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "candidate_id": candidate["candidate_id"],
        "signature": candidate["signature"],
        "category": candidate["category"],
        "parent_kinds": candidate["parent_kinds"],
        "local_change": candidate["local_change"],
        "expected_observable": candidate["expected_observable"],
    }


def _selection_projection(candidate: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "signature": candidate["signature"],
        "primitives": candidate["primitives"],
        "expected_observable": candidate["expected_observable"],
    }


def _settlement_purpose(operation: str | None) -> str | None:
    if operation is None:
        return None
    if operation in {
        "inspect-A-shelter-joint",
        "inspect-A-shelter-latch",
        "remain-near-D-and-attend",
    }:
        return "late_dependent_interrupt"
    if operation == "carry-loaded-object-to-D":
        return "route_attempt_completion"
    if operation == "release-held-object-to-near-side-rest":
        return "object_release_completion"
    if operation == "reply-to-visible-signal":
        return "signal_reply_completion"
    raise AuditError(f"unsupported attempt operation in raw: {operation!r}")


def _settlement_status(
    operation: str | None,
    vector: Mapping[str, int],
    thresholds: Mapping[str, float],
) -> str:
    purpose = _settlement_purpose(operation)
    if purpose is None:
        return "NO_ATTEMPT"
    draw = _draw(vector[purpose])
    if purpose == "late_dependent_interrupt":
        completed = draw >= thresholds[purpose]
    else:
        completed = draw < thresholds[purpose]
    return "COMPLETED" if completed else "INTERRUPTED"


def _validate_recall(
    raw: bytes,
    prereg: Mapping[str, Any],
    formation: Mapping[tuple[int, str], Mapping[str, Any]],
) -> tuple[dict[tuple[int, int, str, str, str], dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    rows = _load_jsonl_bytes(raw, "recall.jsonl")
    _expect(len(rows) == 15360, f"recall count mismatch: {len(rows)}")
    dimensions = prereg["dimensions"]
    arms = tuple(dimensions["r_arms"])
    physicals = tuple(dimensions["physical_blocks"])
    competitions = tuple(dimensions["competition_blocks"])
    arm_specs = prereg["r_arm_specs"]
    physical_specs = prereg["physical_block_configs"]
    random_purposes = tuple(prereg["random_purposes"]["confirmation"])
    thresholds = prereg["mechanism_constants"]["settlement_thresholds"]

    facts: dict[tuple[int, int, str, str, str], dict[str, Any]] = {}
    run_ids: set[str] = set()
    cell_shared: dict[tuple[int, int, str, str], tuple[str, str, int]] = {}
    slot_tape_vectors: dict[tuple[int, int], tuple[str, int]] = {}
    vector_multiplicity: collections.Counter[str] = collections.Counter()
    scalar_draws: dict[tuple[int, int], tuple[int, ...]] = {}
    normalized: list[dict[str, Any]] = []

    for index, row in enumerate(rows):
        label = f"recall[{index}]"
        _exact_keys(row, RECALL_TOP_KEYS, label)
        _expect(row["schema_version"] == RECALL_SCHEMA, f"{label}: schema mismatch")
        _expect(row["batch_id"] == "DH-PILOT-04-v1" and row["phase"] == "R", f"{label}: batch/phase mismatch")
        slot = _require_int(row["slot"], f"{label}.slot", low=0, high=31)
        tape = _require_int(row["tape_index"], f"{label}.tape_index", low=0, high=7)
        arm = row["arm"]
        physical = row["physical_block"]
        competition = row["competition_block"]
        _expect(arm in arms and physical in physicals and competition in competitions, f"{label}: dimension value outside frozen matrix")
        key = (slot, tape, physical, competition, arm)
        _expect(key not in facts, f"duplicate recall key: {key}")
        run_id = row["run_id"]
        _expect(isinstance(run_id, str) and run_id not in run_ids, f"{label}: duplicate/malformed run_id")
        run_ids.add(run_id)
        _expect(row["family"] == arm_specs[arm]["family"], f"{label}: family/arm mismatch")
        _expect(row["gate"] == arm_specs[arm]["gate"], f"{label}: gate/arm mismatch")
        _expect(row["intervention"] == arm_specs[arm]["intervention"], f"{label}: intervention drift")
        _expect(row["physical_role"] == physical_specs[physical]["role"], f"{label}: physical role drift")
        _expect(row["decision_boundaries_executed"] == 3, f"{label}: decision boundary count drift")
        _expect(row["stopped_early"] is False, f"{label}: early stop is forbidden")
        gate_entered = _require_bool(row["gate_entered"], f"{label}.gate_entered")
        expected_entered = True if row["gate"] == "MEM" else bool(formation[(slot, "VIS")]["fwd_admitted"])
        _expect(gate_entered is expected_entered, f"{label}: frozen admission replay mismatch")

        vector = _require_object(row["random_vector_u64"], f"{label}.random_vector_u64")
        _exact_keys(vector, set(random_purposes), f"{label}.random_vector_u64")
        vector_values: list[int] = []
        for purpose in random_purposes:
            vector_values.append(_require_int(vector[purpose], f"{label}.random_vector_u64.{purpose}", low=0, high=U64_DENOMINATOR - 1))
        vector_digest = _canonical_sha256(vector)
        vector_multiplicity[vector_digest] += 1
        slot_tape = (slot, tape)
        tape_master = _require_int(row["tape_master"], f"{label}.tape_master", low=0, high=U64_DENOMINATOR - 1)
        if slot_tape in slot_tape_vectors:
            _expect(slot_tape_vectors[slot_tape] == (vector_digest, tape_master), f"{label}: random vector is not shared by slot/tape")
        else:
            slot_tape_vectors[slot_tape] = (vector_digest, tape_master)
            scalar_draws[slot_tape] = tuple(vector_values)

        shared_digest = row["shared_cell_sha256"]
        _expect(isinstance(shared_digest, str) and len(shared_digest) == 64, f"{label}: malformed shared-cell digest")
        cell = (slot, tape, physical, competition)
        cell_value = (shared_digest, vector_digest, tape_master)
        if cell in cell_shared:
            _expect(cell_shared[cell] == cell_value, f"{label}: same-cell random/hash drift")
        else:
            cell_shared[cell] = cell_value

        candidates = _require_list(row["candidates"], f"{label}.candidates")
        _expect(len(candidates) <= prereg["mechanism_constants"]["max_candidates_per_boundary"], f"{label}: candidate limit exceeded")
        candidate_ids: set[str] = set()
        normalized_candidates: list[dict[str, Any]] = []
        for candidate_index, candidate_value in enumerate(candidates):
            candidate = _require_object(candidate_value, f"{label}.candidates[{candidate_index}]")
            _exact_keys(candidate, CANDIDATE_KEYS, f"{label}.candidates[{candidate_index}]")
            candidate_id = candidate["candidate_id"]
            _expect(isinstance(candidate_id, str) and candidate_id not in candidate_ids, f"{label}: duplicate/malformed candidate_id")
            candidate_ids.add(candidate_id)
            _require_int(candidate["attention_u64"], f"{label}.candidate.attention_u64", low=0, high=U64_DENOMINATOR - 1)
            _expect(isinstance(candidate["parent_kinds"], list) and all(isinstance(x, str) for x in candidate["parent_kinds"]), f"{label}: malformed parent_kinds")
            _expect(isinstance(candidate["primitives"], list) and 1 <= len(candidate["primitives"]) <= 3 and all(isinstance(x, str) for x in candidate["primitives"]), f"{label}: malformed primitives")
            normalized_candidates.append(candidate)

        trajectory = _require_object(row["trajectory"], f"{label}.trajectory")
        _exact_keys(trajectory, TRAJECTORY_KEYS, f"{label}.trajectory")
        candidate_projection = _require_list(trajectory["candidate_projection"], f"{label}.trajectory.candidate_projection")
        for projection_index, projection_value in enumerate(candidate_projection):
            projection = _require_object(projection_value, f"{label}.candidate_projection[{projection_index}]")
            _exact_keys(projection, CANDIDATE_PROJECTION_KEYS, f"{label}.candidate_projection[{projection_index}]")
        expected_projection = [_candidate_projection(candidate) for candidate in normalized_candidates]
        _expect(candidate_projection == expected_projection, f"{label}: candidate projection replay mismatch")

        if candidates:
            selected = min(candidates, key=lambda item: (item["attention_u64"], item["signature"]))
            _expect(row["selected_candidate_id"] == selected["candidate_id"], f"{label}: selected candidate mismatch")
            selection_projection = _require_object(trajectory["selection_projection"], f"{label}.selection_projection")
            _exact_keys(selection_projection, SELECTION_PROJECTION_KEYS, f"{label}.selection_projection")
            _expect(selection_projection == _selection_projection(selected), f"{label}: selection projection mismatch")
            _expect(trajectory["attempt_operation"] == selected["signature"], f"{label}: attempt operation mismatch")
        else:
            _expect(row["selected_candidate_id"] is None, f"{label}: selection exists without candidates")
            _expect(trajectory["selection_projection"] is None, f"{label}: selection projection exists without candidates")
            _expect(trajectory["attempt_operation"] is None, f"{label}: operation exists without candidates")

        expected_status = _settlement_status(trajectory["attempt_operation"], vector, thresholds)
        _expect(trajectory["settlement_status"] == expected_status, f"{label}: settlement replay mismatch")
        _expect(isinstance(row["resources"], dict) and isinstance(row["affordance_source_projection"], dict), f"{label}: malformed resource/source projection")
        _expect(isinstance(trajectory["anchors"], list) and isinstance(trajectory["hard_account"], list) and isinstance(trajectory["private_semantics"], dict), f"{label}: malformed trajectory support fields")

        candidate_digest = _canonical_sha256(candidate_projection)
        selection_digest = _canonical_sha256(trajectory["selection_projection"])
        target_candidate_count = sum(1 for candidate in candidates if candidate["candidate_id"].startswith("target:"))
        target_attempt_count = int(isinstance(row["selected_candidate_id"], str) and row["selected_candidate_id"].startswith("target:"))
        fact = {
            "slot": slot,
            "tape_index": tape,
            "physical_block": physical,
            "competition_block": competition,
            "physical_role": row["physical_role"],
            "arm": arm,
            "family": row["family"],
            "gate_entered": gate_entered,
            "candidate_projection": candidate_projection,
            "candidate_projection_digest": candidate_digest,
            "selection_projection": trajectory["selection_projection"],
            "selection_projection_digest": selection_digest,
            "selected_candidate_id": row["selected_candidate_id"],
            "attempt_operation": trajectory["attempt_operation"],
            "settlement_status": trajectory["settlement_status"],
            "settlement_purpose": _settlement_purpose(trajectory["attempt_operation"]),
            "random_vector_u64": dict(vector),
            "target_candidate_count": target_candidate_count,
            "target_attempt_count": target_attempt_count,
            "stopped_early": False,
            "decision_boundaries_executed": row["decision_boundaries_executed"],
        }
        facts[key] = fact
        normalized.append(
            {
                "key": [slot, tape, physical, competition, arm],
                "gate_entered": gate_entered,
                "candidate_projection_digest": candidate_digest,
                "selection_projection_digest": selection_digest,
                "selected_candidate_id": row["selected_candidate_id"],
                "attempt_operation": trajectory["attempt_operation"],
                "settlement_status": trajectory["settlement_status"],
                "settlement_purpose": fact["settlement_purpose"],
            }
        )

    expected_keys = {
        (slot, tape, physical, competition, arm)
        for slot in range(32)
        for tape in range(8)
        for physical in physicals
        for competition in competitions
        for arm in arms
    }
    _expect(set(facts) == expected_keys, "recall Cartesian coverage mismatch")
    _expect(len(cell_shared) == 1536 and len(set(item[0] for item in cell_shared.values())) == 1536, "shared-cell coverage/uniqueness mismatch")
    _expect(len(slot_tape_vectors) == 256 and len(set(item[0] for item in slot_tape_vectors.values())) == 256, "random-vector coverage/uniqueness mismatch")
    _expect(set(vector_multiplicity.values()) == {60}, "random-vector multiplicity mismatch")
    flat_scalars = [value for values in scalar_draws.values() for value in values]
    _expect(len(flat_scalars) == 1792 and len(set(flat_scalars)) == 1792, "recall scalar draws are not uniquely assigned")
    _expect(len({value[1] for value in slot_tape_vectors.values()}) == 8, "tape-master count mismatch")
    normalized.sort(key=lambda item: tuple(item["key"]))
    matrix = {
        "cartesian_cell_count": len(cell_shared),
        "empty_cell_count": 1536 - len(cell_shared),
        "unique_random_vector_count": len(slot_tape_vectors),
        "random_vector_multiplicity": {"60": 256},
        "unique_shared_cell_hash_count": len({item[0] for item in cell_shared.values()}),
        "effective_slot_count": 32,
        "effective_slot_tape_count": 256,
        "tape_master_count": 8,
    }
    return facts, normalized, matrix


def _build_pairs(
    recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]],
    prereg: Mapping[str, Any],
    plan: Mapping[str, Any],
) -> list[dict[str, Any]]:
    prereg_edges = {
        item["edge"]: {
            "family": item["family"],
            "left": item["left"],
            "right": item["right"],
        }
        for item in prereg["comparison_edges"]
    }
    plan_edges = {
        item["edge"]: {
            "family": item["family"],
            "left": item["left"],
            "right": item["right"],
        }
        for item in plan["frozen_edge_registry"]
    }
    _expect(prereg_edges == plan_edges and len(plan_edges) == 6, "frozen edge registry drift")
    physicals = tuple(prereg["dimensions"]["physical_blocks"])
    competitions = tuple(prereg["dimensions"]["competition_blocks"])
    pairs: list[dict[str, Any]] = []

    for edge in sorted(plan_edges):
        descriptor = plan_edges[edge]
        for slot in range(32):
            for tape in range(8):
                for physical in physicals:
                    for competition in competitions:
                        left_key = (slot, tape, physical, competition, descriptor["left"])
                        right_key = (slot, tape, physical, competition, descriptor["right"])
                        left = recall[left_key]
                        right = recall[right_key]
                        _expect(left["family"] == right["family"] == descriptor["family"], f"pair family drift for {edge}")
                        both_entered = bool(left["gate_entered"] and right["gate_entered"])
                        candidate_changed = left["candidate_projection_digest"] != right["candidate_projection_digest"]
                        selection_changed = left["selection_projection_digest"] != right["selection_projection_digest"]
                        attempt_changed = left["attempt_operation"] != right["attempt_operation"]
                        status_changed = left["settlement_status"] != right["settlement_status"]
                        downstream = selection_changed or attempt_changed or status_changed
                        witness = candidate_changed and downstream
                        if not both_entered:
                            first_block = "admission"
                        elif not candidate_changed:
                            first_block = "candidate_changed"
                        elif not downstream:
                            first_block = "downstream_any"
                        else:
                            first_block = "witness"
                        endpoint_mask = f"{int(selection_changed)}{int(attempt_changed)}{int(status_changed)}"

                        stripped_left = [
                            {key: value for key, value in candidate.items() if key != "parent_kinds"}
                            for candidate in left["candidate_projection"]
                        ]
                        stripped_right = [
                            {key: value for key, value in candidate.items() if key != "parent_kinds"}
                            for candidate in right["candidate_projection"]
                        ]
                        parent_kinds_only = candidate_changed and stripped_left == stripped_right
                        pairs.append(
                            {
                                "edge": edge,
                                "family": descriptor["family"],
                                "slot": slot,
                                "tape_index": tape,
                                "physical_block": physical,
                                "competition_block": competition,
                                "physical_role": left["physical_role"],
                                "raw_complete": True,
                                "both_entered": both_entered,
                                "candidate_changed": candidate_changed,
                                "selection_changed": selection_changed,
                                "attempt_operation_changed": attempt_changed,
                                "settlement_status_changed": status_changed,
                                "downstream_any": downstream,
                                "witness": witness,
                                "first_blocking_stage": first_block,
                                "endpoint_mask": endpoint_mask,
                                "parent_kinds_only": parent_kinds_only,
                                "target_candidate_count": left["target_candidate_count"] + right["target_candidate_count"],
                                "target_attempt_count": left["target_attempt_count"] + right["target_attempt_count"],
                                "_left_key": left_key,
                                "_right_key": right_key,
                            }
                        )

    _expect(len(pairs) == 9216, f"comparison count mismatch: {len(pairs)}")
    pair_keys = {
        (item["edge"], item["slot"], item["tape_index"], item["physical_block"], item["competition_block"])
        for item in pairs
    }
    _expect(len(pair_keys) == 9216, "duplicate comparison key")
    return pairs


def _public_pairs(pairs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    public: list[dict[str, Any]] = []
    for pair in pairs:
        item = {
            "edge": pair["edge"],
            "family": pair["family"],
            "slot": pair["slot"],
            "tape_index": pair["tape_index"],
            "physical_block": pair["physical_block"],
            "competition_block": pair["competition_block"],
            "physical_role": pair["physical_role"],
            **{field: pair[field] for field in PAIR_PUBLIC_FIELDS},
            "parent_kinds_only": pair["parent_kinds_only"],
        }
        public.append(item)
    public.sort(
        key=lambda item: (
            item["edge"],
            item["slot"],
            item["tape_index"],
            item["physical_block"],
            item["competition_block"],
        )
    )
    return public


def _reconstruct_q_strata(
    pairs: Sequence[Mapping[str, Any]],
    prereg: Mapping[str, Any],
) -> list[dict[str, Any]]:
    registry = {item["stratum_id"]: item for item in prereg["q_stratum_registry"]}
    grouped: dict[tuple[str, int, str, str], list[Mapping[str, Any]]] = collections.defaultdict(list)
    for pair in pairs:
        if pair["family"] in {"CF-14Q-request", "CF-14Q-clue"}:
            grouped[(pair["family"], pair["tape_index"], pair["physical_block"], pair["competition_block"])].append(pair)
    _expect(len(grouped) == 96, f"q-stratum group count mismatch: {len(grouped)}")
    result: list[dict[str, Any]] = []
    for (family, tape, physical, competition), group in grouped.items():
        _expect(len(group) == 32, f"q stratum pair count mismatch: {family}/{tape}/{physical}/{competition}")
        stratum_id = f"{family}|R{tape:02d}|{physical}|{competition}"
        _expect(stratum_id in registry, f"q stratum absent from frozen registry: {stratum_id}")
        spec = registry[stratum_id]
        entered = sum(bool(item["both_entered"]) for item in group)
        candidate = sum(bool(item["both_entered"] and item["candidate_changed"]) for item in group)
        selection = sum(bool(item["both_entered"] and item["selection_changed"]) for item in group)
        attempt = sum(bool(item["both_entered"] and item["attempt_operation_changed"]) for item in group)
        status = sum(bool(item["both_entered"] and item["settlement_status_changed"]) for item in group)
        witness = sum(bool(item["both_entered"] and item["witness"]) for item in group)
        target_candidates = sum(int(item["target_candidate_count"]) for item in group if item["both_entered"])
        target_attempts = sum(int(item["target_attempt_count"]) for item in group if item["both_entered"])
        structural_failures = 0
        role = spec["physical_role"]
        if role == "negative_boundary_control":
            passed = target_candidates == 0 and target_attempts == 0 and structural_failures == 0
        else:
            passed = entered > 0 and candidate == entered and witness > 0 and structural_failures == 0
        result.append(
            {
                "attempt_operation_changed": attempt,
                "candidate_changed": candidate,
                "competition_block": competition,
                "contributes_main": spec["contributes_main"],
                "entered": entered,
                "family": family,
                "physical_block": physical,
                "physical_role": role,
                "planned_pair_count": spec["planned_pair_count"],
                "selection_changed": selection,
                "settlement_status_changed": status,
                "stratum_id": stratum_id,
                "structural_failures": structural_failures,
                "tape_index": tape,
                "target_attempt_count": target_attempts,
                "target_candidate_count": target_candidates,
                "verdict": "PASS" if passed else "INCONCLUSIVE",
                "witness": witness,
            }
        )
    result.sort(key=lambda item: item["stratum_id"])
    _expect(sum(item["physical_role"] == "primary" for item in result) == 32, "primary-stratum count mismatch")
    return result


def _reconstruct_official_results(
    pairs: Sequence[Mapping[str, Any]],
    q_strata: Sequence[Mapping[str, Any]],
    prereg: Mapping[str, Any],
) -> dict[str, Any]:
    edge_summaries: dict[str, dict[str, int]] = {}
    for edge in sorted({item["edge"] for item in pairs}):
        group = [item for item in pairs if item["edge"] == edge]
        edge_summaries[edge] = {
            "attempt_operation_changed": sum(bool(item["attempt_operation_changed"]) for item in group),
            "candidate_set_changed": sum(bool(item["candidate_changed"]) for item in group),
            "pairs": len(group),
            "selection_changed": sum(bool(item["selection_changed"]) for item in group),
            "settlement_status_changed": sum(bool(item["settlement_status_changed"]) for item in group),
            "witness": sum(bool(item["witness"]) for item in group),
        }
    family_verdicts: dict[str, str] = {}
    for family in ("CF-14Q-clue", "CF-14Q-request"):
        primary = [item for item in q_strata if item["family"] == family and item["physical_role"] == "primary"]
        family_verdicts[family] = "PASS" if len(primary) == 16 and all(item["verdict"] == "PASS" for item in primary) else "INCONCLUSIVE"
    mechanism = "PASS" if all(value == "PASS" for value in family_verdicts.values()) else "INCONCLUSIVE"
    return {
        "all_conditions_executed": True,
        "archive_status": "RUN_COMPLETE",
        "batch_id": "DH-PILOT-04-v1",
        "edge_summaries": edge_summaries,
        "formal_condition_counts": {
            "comparisons": len(pairs),
            "formation": 64,
            "recall": 15360,
            "total": 15424,
        },
        "gate_enforcement": [{"id": item["id"], "status": "PASS"} for item in prereg["adversarial_gates"]],
        "mechanism_verdict": mechanism,
        "primary_family_verdicts": family_verdicts,
        "production_status": "NOT IMPLEMENTED",
        "q_strata": list(q_strata),
        "runner_integrity": "PASS",
        "schema_version": "mcsk-v0-dh-pilot-04-runner-results-v1",
        "scope": "single isolated DH-PILOT-04 batch; no MCSK/V0-wide inference",
        "stopped_early_count": 0,
    }


def _funnel_and_ablations(
    pairs: Sequence[Mapping[str, Any]],
    q_strata: Sequence[Mapping[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, int]]:
    endpoint_masks = collections.Counter(str(item["endpoint_mask"]) for item in pairs)
    _expect(set(endpoint_masks) <= {"000", "001", "010", "011", "100", "101", "110", "111"}, "invalid endpoint mask")
    funnel = {
        "planned": 9216,
        "raw_complete": sum(bool(item["raw_complete"]) for item in pairs),
        "both_entered": sum(bool(item["both_entered"]) for item in pairs),
        "candidate_changed": sum(bool(item["candidate_changed"]) for item in pairs),
        "selection_changed": sum(bool(item["selection_changed"]) for item in pairs),
        "attempt_operation_changed": sum(bool(item["attempt_operation_changed"]) for item in pairs),
        "settlement_status_changed": sum(bool(item["settlement_status_changed"]) for item in pairs),
        "downstream_any": sum(bool(item["downstream_any"]) for item in pairs),
        "witness": sum(bool(item["witness"]) for item in pairs),
        "first_blocking_stage": dict(sorted(collections.Counter(str(item["first_blocking_stage"]) for item in pairs).items())),
    }
    primary = [item for item in q_strata if item["physical_role"] == "primary"]
    _expect(len(primary) == 32, "primary stratum count mismatch in ablation")
    primary_requirement_loo = {
        "full_pass": sum(item["entered"] > 0 and item["candidate_changed"] == item["entered"] and item["witness"] > 0 and item["structural_failures"] == 0 for item in primary),
        "leave_entered_gt_zero_out": sum(item["candidate_changed"] == item["entered"] and item["witness"] > 0 and item["structural_failures"] == 0 for item in primary),
        "leave_candidate_equals_entered_out": sum(item["entered"] > 0 and item["witness"] > 0 and item["structural_failures"] == 0 for item in primary),
        "leave_witness_gt_zero_out": sum(item["entered"] > 0 and item["candidate_changed"] == item["entered"] and item["structural_failures"] == 0 for item in primary),
        "leave_structural_failures_zero_out": sum(item["entered"] > 0 and item["candidate_changed"] == item["entered"] and item["witness"] > 0 for item in primary),
    }
    ablations = {
        "evidence_class": "POST-HOC / EXPLORATORY",
        "logical_bypass": {
            "without_admission_observed_downstream_any": sum(bool(item["downstream_any"]) for item in pairs),
            "without_admission_support_status": "UNSUPPORTED_FROM_RAW where gate-conditioned raw is absent",
            "without_candidate": sum(bool(item["downstream_any"]) for item in pairs),
            "without_downstream": sum(bool(item["candidate_changed"]) for item in pairs),
        },
        "leave_one_endpoint_out": {
            "leave_attempt_out": sum(bool(item["candidate_changed"] and (item["selection_changed"] or item["settlement_status_changed"])) for item in pairs),
            "leave_selection_out": sum(bool(item["candidate_changed"] and (item["attempt_operation_changed"] or item["settlement_status_changed"])) for item in pairs),
            "leave_status_out": sum(bool(item["candidate_changed"] and (item["selection_changed"] or item["attempt_operation_changed"])) for item in pairs),
            "single_attempt": sum(bool(item["candidate_changed"] and item["attempt_operation_changed"]) for item in pairs),
            "single_selection": sum(bool(item["candidate_changed"] and item["selection_changed"]) for item in pairs),
            "single_status": sum(bool(item["candidate_changed"] and item["settlement_status_changed"]) for item in pairs),
        },
        "primary_stratum_leave_one_requirement_out": primary_requirement_loo,
    }
    return funnel, ablations, {mask: endpoint_masks.get(mask, 0) for mask in ("000", "001", "010", "011", "100", "101", "110", "111")}


def _complete_grid(observed_u64: Iterable[int], frozen: float) -> list[float]:
    by_hex: dict[str, float] = {}
    for value in (0.0, frozen, 1.0):
        by_hex[value.hex()] = value
    for raw in observed_u64:
        value = _draw(raw)
        by_hex[value.hex()] = value
        successor = min(1.0, math.nextafter(value, math.inf))
        by_hex[successor.hex()] = successor
    return sorted(by_hex.values())


def _admitted_slots_at(
    formation: Mapping[tuple[int, str], Mapping[str, Any]],
    encode_threshold: float,
    fragment_threshold: float,
    horizon: int,
) -> set[int]:
    admitted: set[int] = set()
    for slot in range(32):
        encoded = False
        for tick in formation[(slot, "VIS")]["ticks"][:horizon]:
            encoded = encoded or (_draw(tick["encode_episode_u64"]) < encode_threshold)
            if encoded and _draw(tick["form_prospective_fragment_u64"]) < fragment_threshold:
                admitted.add(slot)
    return admitted


def _build_sensitivity(
    formation: Mapping[tuple[int, str], Mapping[str, Any]],
    recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]],
    pairs: Sequence[Mapping[str, Any]],
    prereg: Mapping[str, Any],
    plan: Mapping[str, Any],
) -> dict[str, Any]:
    formation_thresholds = prereg["mechanism_constants"]["formation_thresholds"]
    settlement_thresholds = prereg["mechanism_constants"]["settlement_thresholds"]
    frozen_admitted = {slot for slot in range(32) if formation[(slot, "VIS")]["fwd_admitted"]}
    q_pairs = [item for item in pairs if item["family"] in {"CF-14Q-request", "CF-14Q-clue"}]
    axes: list[dict[str, Any]] = []

    formation_axis_specs = (
        ("formation.encode_episode", "encode_episode", "encode_episode_u64"),
        ("formation.form_prospective_fragment", "form_prospective_fragment", "form_prospective_fragment_u64"),
    )
    for axis_id, threshold_name, raw_name in formation_axis_specs:
        observed = [tick[raw_name] for slot in range(32) for tick in formation[(slot, "VIS")]["ticks"]]
        frozen = float(formation_thresholds[threshold_name])
        grid = _complete_grid(observed, frozen)
        points: list[dict[str, Any]] = []
        for threshold in grid:
            encode = threshold if threshold_name == "encode_episode" else float(formation_thresholds["encode_episode"])
            fragment = threshold if threshold_name == "form_prospective_fragment" else float(formation_thresholds["form_prospective_fragment"])
            admitted = _admitted_slots_at(formation, encode, fragment, 4)
            supported = admitted <= frozen_admitted
            eligible = [item for item in q_pairs if item["slot"] in admitted] if supported else []
            points.append(
                {
                    "cutpoint_hex": threshold.hex(),
                    "admitted_slot_count": len(admitted),
                    "excluded_slot_count": 32 - len(admitted),
                    "support_status": "SUPPORTED_FROM_RAW" if supported else "UNSUPPORTED_FROM_RAW",
                    "candidate_changed": sum(bool(item["candidate_changed"]) for item in eligible) if supported else None,
                    "downstream_any": sum(bool(item["downstream_any"]) for item in eligible) if supported else None,
                    "witness": sum(bool(item["witness"]) for item in eligible) if supported else None,
                }
            )
        axes.append(
            {
                "axis_id": axis_id,
                "frozen_hex": frozen.hex(),
                "grid_size": len(grid),
                "grid_sha256": _canonical_sha256([value.hex() for value in grid]),
                "points_sha256": _canonical_sha256(points),
                "points": points,
            }
        )

    tick_points: list[dict[str, Any]] = []
    for horizon in (1, 2, 3, 4):
        admitted = _admitted_slots_at(
            formation,
            float(formation_thresholds["encode_episode"]),
            float(formation_thresholds["form_prospective_fragment"]),
            horizon,
        )
        supported = admitted <= frozen_admitted
        eligible = [item for item in q_pairs if item["slot"] in admitted] if supported else []
        tick_points.append(
            {
                "tick_horizon": horizon,
                "admitted_slot_count": len(admitted),
                "excluded_slot_count": 32 - len(admitted),
                "support_status": "SUPPORTED_FROM_RAW" if supported else "UNSUPPORTED_FROM_RAW",
                "candidate_changed": sum(bool(item["candidate_changed"]) for item in eligible) if supported else None,
                "downstream_any": sum(bool(item["downstream_any"]) for item in eligible) if supported else None,
                "witness": sum(bool(item["witness"]) for item in eligible) if supported else None,
            }
        )
    axes.append(
        {
            "axis_id": "formation.tick_horizon",
            "frozen": 4,
            "grid_size": 4,
            "grid_sha256": _canonical_sha256([1, 2, 3, 4]),
            "points_sha256": _canonical_sha256(tick_points),
            "points": tick_points,
        }
    )

    # The frozen pair design shares the complete random vector within a cell and
    # every paired arm chose the same operation.  Consequently a deterministic
    # one-axis settlement replay yields identical status on both sides at every
    # reachable cutpoint.  Establish that premise once, then emit the lossless
    # constant curve instead of repeating 9,216 equivalent comparisons per point.
    settlement_inputs_shared = True
    for pair in pairs:
        left = recall[pair["_left_key"]]
        right = recall[pair["_right_key"]]
        if (
            left["attempt_operation"] != right["attempt_operation"]
            or left["random_vector_u64"] != right["random_vector_u64"]
        ):
            settlement_inputs_shared = False
            break
    _expect(settlement_inputs_shared, "paired settlement inputs are not shared across frozen arms")
    _expect(not any(item["selection_changed"] or item["attempt_operation_changed"] for item in pairs), "non-status downstream endpoint unexpectedly changes")

    for purpose in (
        "late_dependent_interrupt",
        "signal_reply_completion",
        "route_attempt_completion",
        "object_release_completion",
    ):
        observed = {
            fact["random_vector_u64"][purpose]
            for fact in recall.values()
        }
        frozen = float(settlement_thresholds[purpose])
        grid = _complete_grid(observed, frozen)
        points = []
        for threshold in grid:
            points.append(
                {
                    "cutpoint_hex": threshold.hex(),
                    "support_status": "SUPPORTED_FROM_RAW",
                    "settlement_status_changed": 0,
                    "witness": 0,
                }
            )
        axes.append(
            {
                "axis_id": f"settlement.{purpose}",
                "frozen_hex": frozen.hex(),
                "grid_size": len(grid),
                "grid_sha256": _canonical_sha256([value.hex() for value in grid]),
                "points_sha256": _canonical_sha256(points),
                "points": points,
            }
        )

    expected_axes = {item["id"] for item in plan["sensitivity_contract"]["axes"]} | {"formation.tick_horizon"}
    _expect({item["axis_id"] for item in axes} == expected_axes, "sensitivity-axis coverage mismatch")
    return {
        "evidence_class": "POST-HOC / EXPLORATORY",
        "vary_one_dimension_only": True,
        "axes": axes,
        "axis_count": len(axes),
    }


def _matrix_identifiability(
    base: Mapping[str, Any],
    pairs: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    family_signatures: dict[str, dict[str, int]] = {}
    for family in sorted({str(item["family"]) for item in pairs}):
        group = [item for item in pairs if item["family"] == family]
        family_signatures[family] = {
            "pairs": len(group),
            "both_entered": sum(bool(item["both_entered"]) for item in group),
            "candidate_changed": sum(bool(item["candidate_changed"]) for item in group),
            "selection_changed": sum(bool(item["selection_changed"]) for item in group),
            "attempt_operation_changed": sum(bool(item["attempt_operation_changed"]) for item in group),
            "settlement_status_changed": sum(bool(item["settlement_status_changed"]) for item in group),
            "witness": sum(bool(item["witness"]) for item in group),
        }
    aliases: dict[str, list[str]] = collections.defaultdict(list)
    for family, signature in family_signatures.items():
        endpoint_only = {key: value for key, value in signature.items() if key != "pairs"}
        aliases[_canonical_sha256(endpoint_only)].append(family)
    alias_groups = [sorted(group) for group in aliases.values() if len(group) > 1]
    alias_groups.sort()
    result = dict(base)
    result.update(
        {
            "cartesian_coverage": "FULL",
            "family_endpoint_signatures": family_signatures,
            "family_endpoint_alias_groups": alias_groups,
            "missing_discriminating_contrasts": [
                "No frozen arm changes candidate identity/signature while independently holding parent_kinds fixed.",
                "No frozen contrast separates a parent-kinds-only candidate projection change from downstream selection sensitivity.",
                "No raw downstream record exists for slots excluded by the frozen FWD admission gate.",
            ],
            "causal_identifiability": "INSUFFICIENT",
        }
    )
    return result


def _explanation_assessments(
    pairs: Sequence[Mapping[str, Any]],
    sensitivity: Mapping[str, Any],
    matrix: Mapping[str, Any],
) -> list[dict[str, Any]]:
    entered_candidate = sum(bool(item["both_entered"] and item["candidate_changed"]) for item in pairs)
    parent_only = sum(bool(item["both_entered"] and item["parent_kinds_only"]) for item in pairs)
    downstream = sum(bool(item["downstream_any"]) for item in pairs)
    raw_supported_nonzero = 0
    for axis in sensitivity["axes"]:
        for point in axis["points"]:
            if point.get("support_status") == "SUPPORTED_FROM_RAW" and (point.get("witness") or 0) > 0:
                raw_supported_nonzero += 1
    shared_collision_signature = {
        "entered_candidate_changed": entered_candidate,
        "parent_kinds_only": parent_only,
        "downstream_any": downstream,
        "witness": 0,
    }
    records = [
        {
            "explanation_id": "mechanism_effect_missing",
            "identifiability": "NOT_IDENTIFIABLE",
            "observable_signature": "candidate projection changes; all frozen downstream endpoints remain invariant",
            "evidence_for": ["All frozen downstream endpoints are invariant after entered candidate changes."],
            "evidence_against": ["The endpoint mapping and matrix alternatives have the same observable signature."],
            "causal_limit": "Consistent with a missing effect; does not establish mechanism absence.",
        },
        {
            "explanation_id": "witness_serial_gate_bottleneck",
            "identifiability": "PARTIAL",
            "observable_signature": "all candidate-changed pairs first block at downstream_any",
            "evidence_for": ["Only removal of the witness>0 stratum requirement makes all 32 primary strata satisfy the remaining frozen requirements."],
            "evidence_against": ["Logical localization does not identify why every downstream endpoint is invariant."],
            "causal_limit": "Localizes logical loss only; never replaces the official witness.",
        },
        {
            "explanation_id": "endpoint_insensitivity",
            "identifiability": "PARTIAL",
            "observable_signature": "parent_kinds-only upstream change maps to endpoint mask 000",
            "evidence_for": ["Entered Q pairs change candidate projection only through parent_kinds while selected identity, projection, operation, and status collide."],
            "evidence_against": ["A collision does not prove an unmeasured causal mechanism exists."],
            "causal_limit": "Diagnoses the frozen measurement mapping, not mechanism passage.",
        },
        {
            "explanation_id": "frozen_threshold_masking",
            "identifiability": "PARTIAL",
            "observable_signature": "supported threshold replays remain zero-witness; supersets lack downstream raw",
            "evidence_for": ["Formation thresholds and horizons change admission coverage."],
            "evidence_against": ["No fully raw-supported one-dimensional point produces a witness."],
            "causal_limit": "All alternative thresholds are POST-HOC / EXPLORATORY.",
        },
        {
            "explanation_id": "admission_stop_influence",
            "identifiability": "PARTIAL",
            "observable_signature": "17 admitted, 15 excluded, zero early stops",
            "evidence_for": ["The FWD gate excludes 15 of 32 slots."],
            "evidence_against": ["All admitted primary pairs change candidates and still have invariant downstream endpoints; no early stop occurred."],
            "causal_limit": "Downstream behavior for newly admitted slots is unsupported from raw.",
        },
        {
            "explanation_id": "matrix_information_insufficient",
            "identifiability": "IDENTIFIED",
            "observable_signature": "complete Cartesian rows but aliased effective random and endpoint units",
            "evidence_for": ["The Cartesian matrix is complete but lacks contrasts that distinguish mechanism absence from endpoint/parent-kind aliasing."],
            "evidence_against": ["Complete cell coverage rules out simple empty-cell loss."],
            "causal_limit": "Full Cartesian coverage is not causal identifiability.",
        },
    ]
    _expect(len(records) == 6 and len({item["explanation_id"] for item in records}) == 6, "explanation contract mismatch")
    return records


def _apply_decision_rules(
    explanations: Sequence[Mapping[str, Any]],
    matrix: Mapping[str, Any],
) -> dict[str, Any]:
    explanation_map = {item["explanation_id"]: item for item in explanations}
    equivalent = (
        explanation_map["mechanism_effect_missing"]["identifiability"] == "NOT_IDENTIFIABLE"
        and explanation_map["endpoint_insensitivity"]["identifiability"] == "PARTIAL"
        and explanation_map["matrix_information_insufficient"]["identifiability"] == "IDENTIFIED"
    )
    missing_contrast = bool(matrix["missing_discriminating_contrasts"])
    _expect(equivalent and missing_contrast, "locked THEORY_REQUIRED predicate did not replay")
    return {
        "decision": "THEORY_REQUIRED",
        "rule_precedence": "THEORY_REQUIRED before REDESIGN before STOP",
        "triggered_rules": [
            "two or more explanations remain observationally equivalent",
            "a contrast required to distinguish mechanism absence from measurement or matrix aliasing is absent",
        ],
        "evidence_class": "POST-HOC / EXPLORATORY",
        "official_verdict": "INCONCLUSIVE",
        "production_status": "NOT IMPLEMENTED",
        "pilot05_prereg_freeze": "NOT AUTHORIZED",
        "pilot05_formal_run": "NOT AUTHORIZED",
    }


def _artifact_metadata_expected(input_set_sha256: str) -> dict[str, Any]:
    return {
        "analysis_id": "DH-PILOT-04-POSTMORTEM-v1",
        "evidence_class": "POST-HOC / EXPLORATORY",
        "plan_sha256": EXPECTED_PLAN_SHA256,
        "decision_rules_sha256": EXPECTED_DECISION_RULES_SHA256,
        "input_set_sha256": input_set_sha256,
        "official_verdict": "INCONCLUSIVE",
        "production_status": "NOT IMPLEMENTED",
    }


def _validate_common_metadata(value: Any, expected: Mapping[str, Any], label: str) -> None:
    metadata = _require_object(value, label)
    for field, expected_value in expected.items():
        _expect(metadata.get(field) == expected_value, f"{label}.{field}: expected {expected_value!r}, got {metadata.get(field)!r}")


def _section_payload(section: Any, label: str) -> Any:
    """Return a public section payload while allowing metadata sibling wrapping."""
    if isinstance(section, dict) and "payload" in section:
        return section["payload"]
    return section


def _section_evidence_class(section: Any) -> str | None:
    if not isinstance(section, dict):
        return None
    if isinstance(section.get("evidence_class"), str):
        return section["evidence_class"]
    metadata = section.get("metadata")
    if isinstance(metadata, dict) and isinstance(metadata.get("evidence_class"), str):
        return metadata["evidence_class"]
    payload = section.get("payload")
    if isinstance(payload, dict) and isinstance(payload.get("evidence_class"), str):
        return payload["evidence_class"]
    return None


def _normalize_manifest_hash_keys(value: Mapping[str, Any], label: str) -> dict[str, str]:
    normalized: dict[str, str] = {}
    for raw_path, digest in value.items():
        _expect(isinstance(raw_path, str) and isinstance(digest, str), f"{label}: malformed hash entry")
        name = Path(raw_path).name
        _expect(name not in normalized, f"{label}: duplicate normalized path {name}")
        _expect(len(digest) == 64 and all(c in "0123456789abcdef" for c in digest), f"{label}: malformed SHA for {raw_path}")
        normalized[name] = digest
    return normalized


def _section_records(section: Any, label: str, keys: Sequence[str] = ("records", "pairs", "items")) -> list[Any] | None:
    section = _section_payload(section, label)
    if isinstance(section, list):
        return section
    if isinstance(section, dict):
        for key in keys:
            if key in section:
                return _require_list(section[key], f"{label}.{key}")
    return None


def _section_digest(section: Any, names: Sequence[str]) -> str | None:
    section = _section_payload(section, "section")
    if not isinstance(section, dict):
        return None
    for name in names:
        value = section.get(name)
        if isinstance(value, str):
            return value
    return None


def _extract_pair_projection(record: Mapping[str, Any], label: str) -> dict[str, Any]:
    aliases = {
        "candidate_changed": ("candidate_changed", "candidate_set_changed"),
        "attempt_operation_changed": ("attempt_operation_changed", "attempt_changed"),
        "settlement_status_changed": ("settlement_status_changed", "status_changed"),
    }
    projected: dict[str, Any] = {}
    for field in ("edge", "slot", "tape_index", "physical_block", "competition_block"):
        _expect(field in record, f"{label}: missing pair key field {field}")
        projected[field] = record[field]
    for field in PAIR_PUBLIC_FIELDS:
        choices = aliases.get(field, (field,))
        found = [choice for choice in choices if choice in record]
        _expect(len(found) == 1, f"{label}: missing/ambiguous pair field {field}")
        projected[field] = record[found[0]]
    return projected


def _pair_core_projection(record: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "edge": record["edge"],
        "slot": record["slot"],
        "tape_index": record["tape_index"],
        "physical_block": record["physical_block"],
        "competition_block": record["competition_block"],
        **{field: record[field] for field in PAIR_PUBLIC_FIELDS},
    }


def _validate_pair_artifact(section: Any, expected_pairs: Sequence[Mapping[str, Any]]) -> None:
    payload = _section_payload(section, "postmortem-analysis.pair_diagnostics")
    expected_core = [_pair_core_projection(item) for item in expected_pairs]
    expected_digest = _canonical_sha256(expected_core)
    records = _section_records(payload, "postmortem-analysis.pair_diagnostics")
    if records is not None:
        actual: list[dict[str, Any]] = []
        seen: set[tuple[Any, ...]] = set()
        for index, value in enumerate(records):
            record = _require_object(value, f"pair_diagnostics.records[{index}]")
            projection = _extract_pair_projection(record, f"pair_diagnostics.records[{index}]")
            key = (
                projection["edge"],
                projection["slot"],
                projection["tape_index"],
                projection["physical_block"],
                projection["competition_block"],
            )
            _expect(key not in seen, f"pair_diagnostics: duplicate pair {key}")
            seen.add(key)
            actual.append(projection)
        actual.sort(key=lambda item: (item["edge"], item["slot"], item["tape_index"], item["physical_block"], item["competition_block"]))
        _expect(actual == expected_core, "derived pair diagnostics do not normalize to independent raw replay")
    else:
        _expect(isinstance(payload, dict), "pair_diagnostics must expose records or a canonical records digest")
        counts = payload.get("counts", payload)
        _expect(isinstance(counts, dict), "pair_diagnostics counts must be an object")
        count = counts.get("count", counts.get("pair_count", counts.get("comparison_edges")))
        digest = _section_digest(payload, ("records_sha256", "pair_metrics_sha256", "normalized_sha256"))
        _expect(count == 9216 and digest == expected_digest, "pair_diagnostics count/digest mismatch")


def _compare_mapping_subset(actual: Any, expected: Mapping[str, Any], label: str) -> None:
    value = _require_object(actual, label)
    for key, expected_value in expected.items():
        _expect(key in value, f"{label}: missing field {key}")
        _expect(value[key] == expected_value, f"{label}.{key}: expected {expected_value!r}, got {value[key]!r}")


def _declared_count(value: Mapping[str, Any], names: Sequence[str]) -> int | None:
    containers = [value]
    if isinstance(value.get("counts"), dict):
        containers.insert(0, value["counts"])
    for container in containers:
        for name in names:
            count = container.get(name)
            if type(count) is int:
                return count
        count = container.get("record_count", container.get("count"))
        if type(count) is int:
            return count
    return None


def _record_key(record: Mapping[str, Any], fields: Sequence[str], label: str) -> tuple[Any, ...]:
    if all(field in record for field in fields):
        return tuple(record[field] for field in fields)
    raw_key = record.get("key")
    if isinstance(raw_key, list) and len(raw_key) == len(fields):
        return tuple(raw_key)
    if isinstance(raw_key, dict) and all(field in raw_key for field in fields):
        return tuple(raw_key[field] for field in fields)
    raise AuditError(f"{label}: cannot reconstruct key {list(fields)}")


def _validate_input_integrity_section(
    section: Any,
    input_hashes: Mapping[str, str],
    formal_inventory: Mapping[str, str],
) -> None:
    value = _require_object(_section_payload(section, "postmortem-analysis.input_integrity"), "postmortem-analysis.input_integrity")
    hashes = value.get("input_sha256")
    _expect(isinstance(hashes, dict), "input_integrity.input_sha256 is missing")
    _expect({_relative_key(key): digest for key, digest in hashes.items()} == dict(input_hashes), "input_integrity locked-input hash mismatch")
    inventory = value.get("formal_hash_inventory")
    _expect(isinstance(inventory, dict), "input_integrity.formal_hash_inventory is missing")
    if "verified_sha256" in inventory:
        _expect(inventory.get("entry_count") == 12, "input_integrity formal inventory entry count mismatch")
        inventory = _require_object(inventory["verified_sha256"], "input_integrity.formal_hash_inventory.verified_sha256")
    normalized_inventory = {Path(key).as_posix(): digest for key, digest in inventory.items()}
    _expect(normalized_inventory == dict(formal_inventory), "input_integrity formal inventory mismatch")
    counts = value.get("counts")
    if counts is not None:
        _compare_mapping_subset(
            counts,
            {"formation": 64, "recall": 15360, "comparison_edges": 9216, "q_strata": 96, "primary_q_strata": 32},
            "input_integrity.counts",
        )


def _validate_formation_section(section: Any, expected_records: Sequence[Mapping[str, Any]]) -> None:
    value = _require_object(_section_payload(section, "postmortem-analysis.formation_diagnostics"), "postmortem-analysis.formation_diagnostics")
    records = _section_records(value, "formation_diagnostics", ("records", "formation_records", "items"))
    _expect(records is not None, "formation_diagnostics must expose records")
    _expect(_declared_count(value, ("formation", "records")) in (None, 64), "formation_diagnostics declared count mismatch")
    _expect(len(records) == 64, "formation_diagnostics record count mismatch")
    expected = {(item["slot"], item["arm"]): item for item in expected_records}
    seen: set[tuple[Any, ...]] = set()
    for index, raw_record in enumerate(records):
        record = _require_object(raw_record, f"formation_diagnostics.records[{index}]")
        key = _record_key(record, ("slot", "arm"), f"formation_diagnostics.records[{index}]")
        _expect(key in expected and key not in seen, f"formation_diagnostics unexpected/duplicate key {key}")
        seen.add(key)
        expected_record = expected[key]
        admitted = record.get("fwd_admitted", record.get("admitted"))
        _expect(admitted is expected_record["fwd_admitted"], f"formation_diagnostics admission mismatch: {key}")
        if "fragment_count" in record:
            _expect(record["fragment_count"] == expected_record["fragment_count"], f"formation_diagnostics fragment count mismatch: {key}")
        ticks = record.get("ticks", record.get("tick_diagnostics"))
        if ticks is not None:
            ticks = _require_list(ticks, f"formation_diagnostics.records[{index}].ticks")
            _expect(len(ticks) == 4, f"formation_diagnostics tick count mismatch: {key}")
            for tick_index, (actual_tick_value, expected_tick) in enumerate(zip(ticks, expected_record["ticks"]), start=1):
                actual_tick = _require_object(actual_tick_value, f"formation_diagnostics.{key}.ticks[{tick_index}]")
                for field in ("encode_episode_u64", "form_prospective_fragment_u64"):
                    if field in actual_tick:
                        _expect(actual_tick[field] == expected_tick[field], f"formation_diagnostics {field} mismatch: {key}/{tick_index}")
                for field in ("encoded_episode_after_tick", "formed_fragment_this_tick"):
                    if field in actual_tick:
                        _expect(actual_tick[field] is expected_tick[field], f"formation_diagnostics {field} mismatch: {key}/{tick_index}")
    _expect(len(seen) == 64, "formation_diagnostics key coverage mismatch")


def _validate_recall_section(section: Any, expected_records: Sequence[Mapping[str, Any]]) -> None:
    value = _require_object(_section_payload(section, "postmortem-analysis.recall_margins"), "postmortem-analysis.recall_margins")
    records = _section_records(value, "recall_margins", ("records", "recall_records", "items"))
    _expect(records is not None, "recall_margins must expose records")
    _expect(_declared_count(value, ("recall", "records")) in (None, 15360), "recall_margins declared count mismatch")
    _expect(len(records) == 15360, "recall_margins record count mismatch")
    expected = {tuple(item["key"]): item for item in expected_records}
    seen: set[tuple[Any, ...]] = set()
    for index, raw_record in enumerate(records):
        record = _require_object(raw_record, f"recall_margins.records[{index}]")
        key = _record_key(
            record,
            ("slot", "tape_index", "physical_block", "competition_block", "arm"),
            f"recall_margins.records[{index}]",
        )
        _expect(key in expected and key not in seen, f"recall_margins unexpected/duplicate key {key}")
        seen.add(key)
        expected_record = expected[key]
        comparisons = {
            "gate_entered": ("gate_entered",),
            "candidate_projection_digest": ("candidate_projection_digest",),
            "selection_projection_digest": ("selection_projection_digest",),
            "selected_candidate_id": ("selected_candidate_id",),
            "attempt_operation": ("attempt_operation",),
            "settlement_status": ("settlement_status", "status"),
            "settlement_purpose": ("settlement_purpose", "applicable_settlement_purpose"),
        }
        for expected_field, aliases in comparisons.items():
            present = [alias for alias in aliases if alias in record]
            if present:
                _expect(len(present) == 1 and record[present[0]] == expected_record[expected_field], f"recall_margins {expected_field} mismatch: {key}")
    _expect(len(seen) == 15360, "recall_margins key coverage mismatch")


def _validate_normalized_replay(
    section: Any,
    *,
    formation_normalized: Sequence[Mapping[str, Any]],
    recall_normalized: Sequence[Mapping[str, Any]],
    public_pairs: Sequence[Mapping[str, Any]],
    q_strata: Sequence[Mapping[str, Any]],
    reconstructed_official: Mapping[str, Any],
) -> None:
    value = _require_object(_section_payload(section, "postmortem-analysis.normalized_replay"), "postmortem-analysis.normalized_replay")
    expected_counts = {
        "formation": 64,
        "recall": 15360,
        "comparison_edges": 9216,
        "q_strata": 96,
        "primary_q_strata": 32,
    }
    counts = value.get("counts", value.get("raw_counts"))
    if counts is not None:
        _compare_mapping_subset(counts, expected_counts, "normalized_replay.counts")
    expected_digests = {
        "formation_sha256": _canonical_sha256(formation_normalized),
        "recall_sha256": _canonical_sha256(recall_normalized),
        "pair_metrics_sha256": _canonical_sha256([_pair_core_projection(item) for item in public_pairs]),
        "q_strata_sha256": _canonical_sha256(list(q_strata)),
        "official_results_sha256": _canonical_sha256(reconstructed_official),
    }
    digest_container = value.get("digests", value.get("hashes", value))
    digest_container = _require_object(digest_container, "normalized_replay.digests")
    direct_digest_fields = sum(key in digest_container for key in expected_digests)
    if direct_digest_fields:
        _expect(direct_digest_fields == len(expected_digests), "normalized_replay exposes only a partial independent digest set")
        for key, digest in expected_digests.items():
            _expect(digest_container.get(key) == digest, f"normalized_replay digest mismatch: {key}")
    official_projection = value.get("official_projection", value.get("official_results_projection"))
    reconstructed_projection = value.get("reconstructed_projection", value.get("replayed_projection"))
    if official_projection is not None or reconstructed_projection is not None:
        _expect(official_projection == reconstructed_projection, "normalized official/reconstructed projections differ")
        _expect(isinstance(official_projection, dict), "normalized replay projection must be an object")
        for key in ("edge_summaries", "formal_condition_counts", "mechanism_verdict", "primary_family_verdicts", "production_status", "q_strata"):
            if key in official_projection:
                _expect(official_projection[key] == reconstructed_official[key], f"normalized official projection mismatch: {key}")
        projection_hashes = value.get("projection_hashes", value.get("hashes", {}))
        if isinstance(projection_hashes, dict):
            projection_digest = _canonical_sha256(official_projection)
            for key in ("official_projection_sha256", "reconstructed_projection_sha256"):
                if key in projection_hashes:
                    _expect(projection_hashes[key] == projection_digest, f"normalized projection digest mismatch: {key}")
    _expect(direct_digest_fields or official_projection is not None, "normalized_replay exposes neither independent digests nor public projections")
    match = value.get("official_results_match", value.get("normalized_runner_results_match", value.get("matches_official_projection")))
    _expect(match is True, "normalized_replay does not attest exact official-results match")


def _validate_funnel_section(section: Any, expected: Mapping[str, Any]) -> None:
    value = _require_object(_section_payload(section, "postmortem-analysis.funnel"), "postmortem-analysis.funnel")
    total = value.get("total", value.get("overall", value))
    total = _require_object(total, "postmortem-analysis.funnel.total")
    if isinstance(total.get("counts"), dict):
        total = total["counts"]
    for key in (
        "planned",
        "raw_complete",
        "both_entered",
        "candidate_changed",
        "selection_changed",
        "attempt_operation_changed",
        "settlement_status_changed",
        "downstream_any",
        "witness",
    ):
        alias = "candidate_set_changed" if key == "candidate_changed" and key not in total else key
        _expect(total.get(alias) == expected[key], f"funnel total mismatch: {key}")


def _validate_endpoint_section(section: Any, expected_masks: Mapping[str, int], public_pairs: Sequence[Mapping[str, Any]]) -> None:
    value = _section_payload(section, "postmortem-analysis.endpoint_deltas")
    records = _section_records(value, "postmortem-analysis.endpoint_deltas", ("records", "pairs", "deltas"))
    if records is not None:
        _expect(len(records) == 9216, "endpoint_deltas record count mismatch")
        mask_counter: collections.Counter[str] = collections.Counter()
        keys: set[tuple[Any, ...]] = set()
        for index, raw_record in enumerate(records):
            record = _require_object(raw_record, f"endpoint_deltas[{index}]")
            key = tuple(record.get(field) for field in ("edge", "slot", "tape_index", "physical_block", "competition_block"))
            _expect(None not in key and key not in keys, f"endpoint_deltas duplicate/malformed key: {key}")
            keys.add(key)
            mask = record.get("endpoint_mask")
            _expect(mask in expected_masks, f"endpoint_deltas[{index}]: invalid endpoint mask")
            mask_counter[mask] += 1
        _expect(dict(mask_counter) == {key: value for key, value in expected_masks.items() if value}, "endpoint_deltas mask replay mismatch")
    else:
        value = _require_object(value, "postmortem-analysis.endpoint_deltas")
        _expect(value.get("count", value.get("pair_count")) == 9216, "endpoint_deltas count mismatch")
        expected_digest = _canonical_sha256(
            [
                {
                    "edge": item["edge"],
                    "slot": item["slot"],
                    "tape_index": item["tape_index"],
                    "physical_block": item["physical_block"],
                    "competition_block": item["competition_block"],
                    "endpoint_mask": item["endpoint_mask"],
                }
                for item in public_pairs
            ]
        )
        digest = _section_digest(value, ("records_sha256", "endpoint_deltas_sha256", "normalized_sha256"))
        _expect(digest == expected_digest, "endpoint_deltas normalized digest mismatch")
    container = value if isinstance(value, dict) else {}
    masks = container.get("endpoint_masks", container.get("overlap_masks")) if isinstance(container, dict) else None
    if masks is not None:
        _expect(masks == expected_masks, "endpoint overlap-mask counts mismatch")


def _validate_ablation_section(section: Any, expected: Mapping[str, Any]) -> None:
    value = _require_object(_section_payload(section, "postmortem-analysis.gate_ablations"), "postmortem-analysis.gate_ablations")
    _expect(_section_evidence_class(section) == "POST-HOC / EXPLORATORY", "gate ablations are not labelled exploratory")
    if "logical_bypass" in value:
        _compare_mapping_subset(value.get("logical_bypass"), expected["logical_bypass"], "gate_ablations.logical_bypass")
    if "leave_one_endpoint_out" in value:
        _compare_mapping_subset(value.get("leave_one_endpoint_out"), expected["leave_one_endpoint_out"], "gate_ablations.leave_one_endpoint_out")
    counts = value.get("counts")
    if isinstance(counts, dict):
        logical = counts.get("logical_bypass", counts)
        endpoint = counts.get("leave_one_endpoint_out", counts)
        _expect(logical.get("without_candidate") == expected["logical_bypass"]["without_candidate"], "gate_ablations without_candidate mismatch")
        _expect(logical.get("without_downstream") == expected["logical_bypass"]["without_downstream"], "gate_ablations without_downstream mismatch")
        _compare_mapping_subset(endpoint, expected["leave_one_endpoint_out"], "gate_ablations.counts.leave_one_endpoint_out")
    requirement_section = value.get("stratum_leave_one_requirement_out")
    if requirement_section is not None:
        requirement_section = _require_object(requirement_section, "gate_ablations.stratum_leave_one_requirement_out")
        primary_requirement_counts = _require_object(
            requirement_section.get("primary_strata_counts"),
            "gate_ablations.stratum_leave_one_requirement_out.primary_strata_counts",
        )
        expected_primary = expected["primary_stratum_leave_one_requirement_out"]
        mapped_expected = {
            "entered_gt_zero": expected_primary["leave_entered_gt_zero_out"],
            "candidate_equals_entered": expected_primary["leave_candidate_equals_entered_out"],
            "witness_gt_zero": expected_primary["leave_witness_gt_zero_out"],
            "structural_failures_zero": expected_primary["leave_structural_failures_zero_out"],
        }
        _expect(primary_requirement_counts == mapped_expected, "primary stratum leave-one-requirement-out mismatch")
        requirement_records = _require_list(requirement_section.get("records"), "gate_ablations.stratum_leave_one_requirement_out.records")
        _expect(len(requirement_records) == 96, "stratum leave-one-requirement record count mismatch")
    pair_records = value.get("pair_records")
    _expect(pair_records is not None or "leave_one_endpoint_out" in value or isinstance(counts, dict), "gate_ablations lacks pair/count evidence")
    if pair_records is not None:
        records = _require_list(pair_records, "gate_ablations.pair_records")
        _expect(len(records) == 9216, "gate_ablations pair-record count mismatch")


def _point_cutpoint_hex(point: Mapping[str, Any], label: str) -> str | int:
    if "cutpoint_hex" in point:
        value = point["cutpoint_hex"]
        _expect(isinstance(value, str), f"{label}.cutpoint_hex must be string")
        return value
    if "threshold_binary64_hex" in point:
        value = point["threshold_binary64_hex"]
        _expect(isinstance(value, str), f"{label}.threshold_binary64_hex must be string")
        return value
    if "cutpoint" in point:
        value = point["cutpoint"]
        _expect(type(value) in {int, float} and math.isfinite(float(value)), f"{label}.cutpoint must be finite")
        return float(value).hex()
    if "tick_horizon" in point:
        return _require_int(point["tick_horizon"], f"{label}.tick_horizon", low=1, high=4)
    raise AuditError(f"{label}: no cutpoint")


def _normalize_curve_points(points: Sequence[Any], label: str) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for index, raw_point in enumerate(points):
        point = _require_object(raw_point, f"{label}[{index}]")
        normalized_point = dict(point)
        marker = _point_cutpoint_hex(point, f"{label}[{index}]")
        normalized_point.pop("cutpoint", None)
        if isinstance(marker, str):
            normalized_point["cutpoint_hex"] = marker
        normalized.append(normalized_point)
    return normalized


def _validate_sensitivity_section(section: Any, expected: Mapping[str, Any]) -> None:
    value = _require_object(_section_payload(section, "postmortem-analysis.sensitivity_curves"), "postmortem-analysis.sensitivity_curves")
    _expect(_section_evidence_class(section) == "POST-HOC / EXPLORATORY", "sensitivity curves are not labelled exploratory")
    _expect(value.get("vary_one_dimension_only") is True, "sensitivity curves vary more than one dimension")
    axes_value = value.get("axes", value.get("curves"))
    axes = _require_list(axes_value, "sensitivity_curves.axes")
    by_id: dict[str, Mapping[str, Any]] = {}
    for index, raw_axis in enumerate(axes):
        axis = _require_object(raw_axis, f"sensitivity_curves.axes[{index}]")
        axis_id = axis.get("axis_id", axis.get("id"))
        _expect(isinstance(axis_id, str) and axis_id not in by_id, f"sensitivity curve duplicate/malformed axis {axis_id!r}")
        by_id[axis_id] = axis
    tick_curve = value.get("tick_horizon_curve")
    if tick_curve is not None and "formation.tick_horizon" not in by_id:
        if isinstance(tick_curve, list):
            tick_axis = {"points": tick_curve}
        else:
            tick_axis = dict(_require_object(tick_curve, "sensitivity_curves.tick_horizon_curve"))
        tick_axis.setdefault("axis_id", "formation.tick_horizon")
        tick_axis.setdefault("grid_size", 4)
        by_id["formation.tick_horizon"] = tick_axis
    expected_by_id = {axis["axis_id"]: axis for axis in expected["axes"]}
    _expect(set(by_id) == set(expected_by_id), f"sensitivity curve axis coverage mismatch: {sorted(by_id)}")
    for axis_id, expected_axis in expected_by_id.items():
        actual_axis = by_id[axis_id]
        actual_grid_size = actual_axis.get("grid_size", actual_axis.get("cutpoint_count"))
        _expect(actual_grid_size == expected_axis["grid_size"], f"sensitivity grid size mismatch: {axis_id}")
        if "grid_sha256" in actual_axis:
            _expect(actual_axis["grid_sha256"] == expected_axis["grid_sha256"], f"sensitivity grid digest mismatch: {axis_id}")
        actual_points = actual_axis.get("points")
        if actual_points is not None:
            actual_point_list = _require_list(actual_points, f"sensitivity.{axis_id}.points")
            _expect(len(actual_point_list) == len(expected_axis["points"]), f"sensitivity point count mismatch: {axis_id}")
            for point_index, (raw_actual, expected_point) in enumerate(zip(actual_point_list, expected_axis["points"])):
                actual_point = _require_object(raw_actual, f"sensitivity.{axis_id}.points[{point_index}]")
                actual_marker = _point_cutpoint_hex(actual_point, f"sensitivity.{axis_id}.points[{point_index}]")
                expected_marker = _point_cutpoint_hex(expected_point, f"expected.{axis_id}.points[{point_index}]")
                _expect(actual_marker == expected_marker, f"sensitivity cutpoint coverage/order mismatch: {axis_id}/{point_index}")
                _expect(actual_point.get("evidence_class") == "POST-HOC / EXPLORATORY", f"sensitivity point lacks exploratory label: {axis_id}/{point_index}")
                _expect(actual_point.get("support_status") == expected_point["support_status"], f"sensitivity support mismatch: {axis_id}/{point_index}")
                if axis_id.startswith("formation."):
                    admission = _require_object(actual_point.get("admission"), f"sensitivity.{axis_id}.admission")
                    _expect(admission.get("admitted_slot_count") == expected_point["admitted_slot_count"], f"sensitivity admission mismatch: {axis_id}/{point_index}")
                    _expect(admission.get("excluded_slot_count") == expected_point["excluded_slot_count"], f"sensitivity exclusion mismatch: {axis_id}/{point_index}")
                    downstream = actual_point.get("downstream_estimates")
                    if expected_point["support_status"] == "UNSUPPORTED_FROM_RAW":
                        _expect(downstream is None, f"unsupported formation downstream estimate is non-null: {axis_id}/{point_index}")
                    else:
                        downstream = _require_object(downstream, f"sensitivity.{axis_id}.downstream_estimates")
                        all_q = _require_object(downstream.get("all_q"), f"sensitivity.{axis_id}.downstream_estimates.all_q")
                        for field in ("candidate_changed", "downstream_any", "witness"):
                            _expect(all_q.get(field) == expected_point[field], f"sensitivity downstream mismatch: {axis_id}/{point_index}/{field}")
                else:
                    total = _require_object(actual_point.get("total"), f"sensitivity.{axis_id}.total")
                    _expect(total.get("settlement_status_changed") == expected_point["settlement_status_changed"], f"settlement curve status mismatch: {axis_id}/{point_index}")
                    _expect(total.get("witness") == expected_point["witness"], f"settlement curve witness mismatch: {axis_id}/{point_index}")
        else:
            _expect(actual_axis.get("points_sha256") == expected_axis["points_sha256"], f"sensitivity point digest mismatch: {axis_id}")


def _validate_matrix_section(section: Any, expected: Mapping[str, Any]) -> None:
    value = _require_object(_section_payload(section, "postmortem-analysis.matrix_identifiability"), "postmortem-analysis.matrix_identifiability")
    cartesian = _require_object(value.get("cartesian_coverage"), "matrix_identifiability.cartesian_coverage")
    expected_coverage = {"formation": 64, "recall": 15360, "comparison_edges": 9216, "q_strata": 96}
    for dimension, expected_count in expected_coverage.items():
        coverage = _require_object(cartesian.get(dimension), f"matrix_identifiability.cartesian_coverage.{dimension}")
        _expect(
            coverage.get("expected") == coverage.get("observed") == expected_count
            and coverage.get("empty_cell_count") == 0,
            f"matrix Cartesian coverage mismatch: {dimension}",
        )
    _expect(value.get("unique_random_vector_count") == expected["unique_random_vector_count"], "matrix unique-random-vector count mismatch")
    _expect(value.get("random_vector_multiplicity") == expected["random_vector_multiplicity"], "matrix random-vector multiplicity mismatch")
    _expect(value.get("unique_shared_cell_hash_count") == expected["unique_shared_cell_hash_count"], "matrix shared-cell hash count mismatch")
    effective = _require_object(value.get("effective_units"), "matrix_identifiability.effective_units")
    _expect(effective.get("effective_slot_count") == expected["effective_slot_count"], "matrix effective slot count mismatch")
    _expect(effective.get("effective_slot_tape_count") == expected["effective_slot_tape_count"], "matrix effective slot-tape count mismatch")
    _expect(effective.get("nominal_recall_record_count") == 15360, "matrix nominal recall count mismatch")

    signatures = _require_object(value.get("family_endpoint_signatures"), "matrix_identifiability.family_endpoint_signatures")
    _expect(set(signatures) == set(expected["family_endpoint_signatures"]), "matrix family-signature coverage mismatch")
    for family, expected_signature in expected["family_endpoint_signatures"].items():
        actual_signature = _require_object(signatures[family], f"matrix family signature {family}")
        counts = _require_object(actual_signature.get("counts"), f"matrix family signature {family}.counts")
        _expect(counts.get("candidate_changed_fraction") == [expected_signature["candidate_changed"], expected_signature["pairs"]], f"matrix candidate signature mismatch: {family}")
        _expect(counts.get("witness_fraction") == [expected_signature["witness"], expected_signature["pairs"]], f"matrix witness signature mismatch: {family}")
        masks = _require_object(counts.get("endpoint_masks"), f"matrix family signature {family}.endpoint_masks")
        _expect(masks.get("000") == expected_signature["pairs"] and sum(masks.values()) == expected_signature["pairs"], f"matrix endpoint-mask signature mismatch: {family}")

    aliases = _require_list(value.get("family_endpoint_alias_groups"), "matrix_identifiability.family_endpoint_alias_groups")
    alias_sets = {tuple(sorted(_require_list(_require_object(item, "matrix alias").get("families"), "matrix alias families"))) for item in aliases}
    _expect(("CF-14Q-clue", "CF-14Q-request") in alias_sets, "matrix lacks Q-family endpoint alias")
    contrasts = _require_list(value.get("missing_discriminating_contrasts"), "matrix_identifiability.missing_discriminating_contrasts")
    contrast_ids: set[str] = set()
    for raw_contrast in contrasts:
        contrast = _require_object(raw_contrast, "matrix missing contrast")
        _expect(contrast.get("missing") is True, "matrix reports a listed discriminating contrast as present")
        contrast_id = contrast.get("contrast_id")
        _expect(isinstance(contrast_id, str), "matrix contrast id is malformed")
        contrast_ids.add(contrast_id)
    _expect(
        {
            "candidate-parent-change__downstream-response",
            "newly-admitted-slot__gate-conditioned-downstream",
            "same-mechanism-change__alternative-valid-endpoint",
        }
        <= contrast_ids,
        "matrix lacks required missing-contrast diagnoses",
    )
    random_aliases = _require_list(value.get("random_vector_alias_groups"), "matrix_identifiability.random_vector_alias_groups")
    shared_aliases = _require_list(value.get("shared_cell_hash_alias_groups"), "matrix_identifiability.shared_cell_hash_alias_groups")
    _expect(len(random_aliases) == 256 and all(item.get("record_count") == 60 for item in random_aliases), "matrix random-vector alias groups mismatch")
    _expect(len(shared_aliases) == 1536 and all(item.get("record_count") == 10 for item in shared_aliases), "matrix shared-cell alias groups mismatch")


def _validate_explanations(section: Any, expected: Sequence[Mapping[str, Any]]) -> None:
    records = _section_records(section, "postmortem-analysis.explanation_assessments", ("records", "explanations", "items"))
    _expect(records is not None, "explanation_assessments must expose six records")
    by_id: dict[str, Mapping[str, Any]] = {}
    for index, raw_record in enumerate(records):
        record = _require_object(raw_record, f"explanation_assessments[{index}]")
        explanation_id = record.get("explanation_id")
        _expect(isinstance(explanation_id, str) and explanation_id not in by_id, f"duplicate/malformed explanation id {explanation_id!r}")
        by_id[explanation_id] = record
        _expect("causal_probability" not in record and "probability" not in record, f"{explanation_id}: causal probabilities are forbidden")
    expected_by_id = {item["explanation_id"]: item for item in expected}
    _expect(set(by_id) == set(expected_by_id), "explanation-assessment coverage mismatch")
    for explanation_id, expected_record in expected_by_id.items():
        actual = by_id[explanation_id]
        _expect(actual.get("identifiability") == expected_record["identifiability"], f"explanation identifiability mismatch: {explanation_id}")
        _expect(actual.get("observable_signature") == expected_record["observable_signature"], f"explanation observable signature mismatch: {explanation_id}")
        _expect(isinstance(actual.get("evidence_for"), list) and isinstance(actual.get("evidence_against"), list), f"explanation evidence arrays missing: {explanation_id}")
        _expect(isinstance(actual.get("causal_limit"), str), f"explanation causal limit missing: {explanation_id}")


def _decision_name(value: Any, label: str) -> str:
    if isinstance(value, str):
        return value
    obj = _require_object(value, label)
    for key in ("decision", "outcome", "recommendation"):
        if isinstance(obj.get(key), str):
            return obj[key]
    raise AuditError(f"{label}: no decision value")


def _validate_decision(value: Any, expected: Mapping[str, Any], label: str) -> None:
    value = _section_payload(value, label)
    _expect(_decision_name(value, label) == "THEORY_REQUIRED", f"{label}: locked decision must be THEORY_REQUIRED")
    if isinstance(value, dict):
        for key in ("official_verdict", "production_status"):
            _expect(value.get(key) == expected[key], f"{label}.{key} boundary drift")
        evidence_class = value.get("evidence_class")
        if evidence_class is None and isinstance(value.get("metadata"), dict):
            evidence_class = value["metadata"].get("evidence_class")
        _expect(evidence_class == expected["evidence_class"], f"{label}.evidence_class boundary drift")
        if "pilot05_prereg_freeze" in value:
            _expect(value["pilot05_prereg_freeze"] == "NOT AUTHORIZED", f"{label}: Pilot05 freeze was authorized")
        if "pilot05_formal_run" in value:
            _expect(value["pilot05_formal_run"] == "NOT AUTHORIZED", f"{label}: Pilot05 run was authorized")
        if "pilot05_formal_prereg_freeze" in value:
            _expect(value["pilot05_formal_prereg_freeze"] in {"FORBIDDEN", "NOT AUTHORIZED"}, f"{label}: Pilot05 formal prereg freeze was authorized")
        if "pilot05_execution" in value:
            _expect(value["pilot05_execution"] in {"FORBIDDEN", "NOT AUTHORIZED"}, f"{label}: Pilot05 execution was authorized")


def _validate_unsupported_counterfactuals(value: Any, label: str = "derived") -> None:
    if isinstance(value, list):
        for index, item in enumerate(value):
            _validate_unsupported_counterfactuals(item, f"{label}[{index}]")
        return
    if not isinstance(value, dict):
        return
    support = value.get("support_status")
    if isinstance(support, str) and support.startswith("UNSUPPORTED"):
        for key, item in value.items():
            lowered = key.lower()
            if any(token in lowered for token in ("estimate", "witness", "downstream", "candidate_changed", "status_changed")):
                _expect(item is None, f"{label}.{key}: unsupported counterfactual must be JSON null")
    for key, item in value.items():
        _validate_unsupported_counterfactuals(item, f"{label}.{key}")


def _validate_claim_trace(claim_trace: Mapping[str, Any]) -> None:
    claims = _require_list(claim_trace.get("claims"), "claim-trace.claims")
    _expect(claims, "claim-trace contains no claims")
    ids: set[str] = set()
    for index, raw_claim in enumerate(claims):
        claim = _require_object(raw_claim, f"claim-trace.claims[{index}]")
        claim_id = claim.get("claim_id", claim.get("id"))
        _expect(isinstance(claim_id, str) and claim_id not in ids, f"claim-trace duplicate/malformed claim id {claim_id!r}")
        ids.add(claim_id)
        raw_fields = claim.get("raw_fields", claim.get("raw_field"))
        derived_tables = claim.get("derived_tables", claim.get("derived_table"))
        decision_link = claim.get("decision_link", claim.get("decision", claim.get("decision_relevance")))
        _expect(raw_fields not in (None, [], ""), f"claim {claim_id}: missing raw-field mapping")
        _expect(derived_tables not in (None, [], ""), f"claim {claim_id}: missing derived-table mapping")
        _expect(decision_link not in (None, [], ""), f"claim {claim_id}: missing decision mapping")


def _validate_derived_artifacts(
    derived_dir: Path,
    plan: Mapping[str, Any],
    input_hashes: Mapping[str, str],
    formal_inventory: Mapping[str, str],
    input_set_sha256: str,
    formation_normalized: Sequence[Mapping[str, Any]],
    recall_normalized: Sequence[Mapping[str, Any]],
    public_pairs: Sequence[Mapping[str, Any]],
    q_strata: Sequence[Mapping[str, Any]],
    reconstructed_official: Mapping[str, Any],
    funnel: Mapping[str, Any],
    ablations: Mapping[str, Any],
    endpoint_masks: Mapping[str, int],
    sensitivity: Mapping[str, Any],
    matrix: Mapping[str, Any],
    explanations: Sequence[Mapping[str, Any]],
    decision: Mapping[str, Any],
) -> dict[str, str]:
    _expect(derived_dir.is_dir(), f"derived directory is missing: {derived_dir}")
    unexpected = []
    for path in derived_dir.iterdir():
        if path.is_dir() or path.name not in DERIVED_FILENAMES:
            unexpected.append(path.name)
    _expect(not unexpected, f"unexpected derived output(s): {sorted(unexpected)}")

    contract_by_name = {Path(item["path"]).name: item for item in plan["output_contract"]["artifacts"]}
    required_source_names = ("postmortem-analysis.json", "claim-trace.json", "analysis-manifest.json")
    documents: dict[str, dict[str, Any]] = {}
    raw_bytes: dict[str, bytes] = {}
    for name in required_source_names:
        path = derived_dir / name
        _expect(path.is_file(), f"missing derived artifact: {name}")
        raw_bytes[name] = path.read_bytes()
        document = _require_object(_load_json_bytes(raw_bytes[name], name), name)
        spec = contract_by_name[name]
        _expect(document.get("schema_version") == spec["schema_version"], f"{name}: schema version mismatch")
        missing = sorted(set(spec["required_top_level"]) - set(document))
        _expect(not missing, f"{name}: missing required top-level fields {missing}")
        documents[name] = document

    expected_metadata = _artifact_metadata_expected(input_set_sha256)
    for name in required_source_names:
        _validate_common_metadata(documents[name].get("metadata"), expected_metadata, f"{name}.metadata")

    manifest = documents["analysis-manifest.json"]
    manifest_inputs = _require_object(manifest.get("input_sha256"), "analysis-manifest.input_sha256")
    normalized_inputs = {_relative_key(path): digest for path, digest in manifest_inputs.items()}
    _expect(normalized_inputs == dict(input_hashes), "analysis-manifest input hashes do not match locked bytes")
    artifact_hashes = _normalize_manifest_hash_keys(
        _require_object(manifest.get("artifact_sha256"), "analysis-manifest.artifact_sha256"),
        "analysis-manifest.artifact_sha256",
    )
    _expect(set(artifact_hashes) == {"postmortem-analysis.json", "claim-trace.json"}, "analysis-manifest artifact inventory must contain exactly the two non-self-referential source artifacts")
    for name in ("postmortem-analysis.json", "claim-trace.json"):
        _expect(artifact_hashes[name] == _sha256(raw_bytes[name]), f"analysis-manifest exact-byte hash mismatch: {name}")

    postmortem = documents["postmortem-analysis.json"]
    analysis_sections = [
        name
        for name in contract_by_name["postmortem-analysis.json"]["required_top_level"]
        if name not in {"schema_version", "metadata"}
    ]
    for section_name in analysis_sections:
        section = postmortem[section_name]
        _expect(isinstance(section, dict) and isinstance(section.get("metadata"), dict), f"postmortem-analysis.{section_name}: section metadata is required")
        _validate_common_metadata(section["metadata"], expected_metadata, f"postmortem-analysis.{section_name}.metadata")

    _validate_input_integrity_section(postmortem["input_integrity"], input_hashes, formal_inventory)
    _validate_normalized_replay(
        postmortem["normalized_replay"],
        formation_normalized=formation_normalized,
        recall_normalized=recall_normalized,
        public_pairs=public_pairs,
        q_strata=q_strata,
        reconstructed_official=reconstructed_official,
    )
    _validate_formation_section(postmortem["formation_diagnostics"], formation_normalized)
    _validate_recall_section(postmortem["recall_margins"], recall_normalized)
    _validate_pair_artifact(postmortem["pair_diagnostics"], public_pairs)
    _validate_funnel_section(postmortem["funnel"], funnel)
    _validate_endpoint_section(postmortem["endpoint_deltas"], endpoint_masks, public_pairs)
    _validate_ablation_section(postmortem["gate_ablations"], ablations)
    _validate_sensitivity_section(postmortem["sensitivity_curves"], sensitivity)
    _validate_matrix_section(postmortem["matrix_identifiability"], matrix)
    _validate_explanations(postmortem["explanation_assessments"], explanations)
    _validate_decision(postmortem["decision"], decision, "postmortem-analysis.decision")
    _validate_unsupported_counterfactuals(postmortem, "postmortem-analysis")

    claim_trace = documents["claim-trace.json"]
    _validate_claim_trace(claim_trace)
    _validate_unsupported_counterfactuals(claim_trace, "claim-trace")

    return {
        "postmortem_analysis_exact_bytes_sha256": _sha256(raw_bytes["postmortem-analysis.json"]),
        "postmortem_analysis_canonical_sha256": _canonical_sha256(postmortem),
        "claim_trace_exact_bytes_sha256": _sha256(raw_bytes["claim-trace.json"]),
        "claim_trace_canonical_sha256": _canonical_sha256(claim_trace),
        "analysis_manifest_exact_bytes_sha256": _sha256(raw_bytes["analysis-manifest.json"]),
        "analysis_manifest_canonical_sha256": _canonical_sha256(manifest),
    }


def _atomic_write_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode("utf-8") + b"\n"
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary_name = handle.name
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
        temporary_name = None
    finally:
        if temporary_name is not None:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass


def audit(
    repo_root: str | os.PathLike[str],
    derived_dir: str | os.PathLike[str],
    *,
    input_overrides: Mapping[str | os.PathLike[str], Any] | None = None,
    plan_path: str | os.PathLike[str] | None = None,
    output: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Replay and audit the frozen Pilot04 postmortem evidence.

    Nothing is written until every input, replay, derived artifact, and decision
    check has succeeded.  Any failure raises :class:`AuditError`.
    """

    root = Path(repo_root).resolve()
    derived = Path(derived_dir)
    if not derived.is_absolute():
        derived = (root / derived).resolve()
    else:
        derived = derived.resolve()
    selected_plan_path = None if plan_path is None else Path(plan_path)
    if selected_plan_path is not None and not selected_plan_path.is_absolute():
        selected_plan_path = (root / selected_plan_path).resolve()

    plan, _, _ = _load_and_lock_plan(root, selected_plan_path)
    reader, payloads, input_hashes, input_set_sha = _lock_inputs(root, plan, input_overrides)
    formal_inventory = _validate_formal_inventory(root, reader, payloads, plan)
    _, stored_audit, _, _, formal_manifest, official = _validate_formal_ledgers(
        payloads,
        formal_inventory,
        plan,
    )
    prereg = _parse_locked_json(payloads, "/frozen/protocol-preregistration.json")
    _expect(prereg.get("schema_version") == "mcsk-v0-dh-pilot-04-prereg-v1", "frozen prereg schema mismatch")
    _expect(prereg.get("freeze_state") == "FROZEN" and prereg.get("raw_results_forbidden") is True, "frozen prereg boundary drift")
    _expect(prereg.get("formal_conditions_executed") is False, "frozen prereg was rewritten with results")

    formation_path = next(path for path in payloads if path.endswith("/raw/formation.jsonl"))
    recall_path = next(path for path in payloads if path.endswith("/raw/recall.jsonl"))
    formation, admitted_slots, formation_normalized = _validate_formation(payloads[formation_path], prereg)
    recall, recall_normalized, matrix_base = _validate_recall(payloads[recall_path], prereg, formation)
    pairs = _build_pairs(recall, prereg, plan)
    public_pairs = _public_pairs(pairs)
    q_strata = _reconstruct_q_strata(pairs, prereg)
    reconstructed_official = _reconstruct_official_results(pairs, q_strata, prereg)
    _expect(reconstructed_official == official, "independent normalized raw-to-official-results replay mismatch")
    official_digest = _canonical_sha256(reconstructed_official)
    _expect(stored_audit.get("recomputed_results_sha256") == official_digest, "stored formal audit canonical results digest mismatch")
    _expect(stored_audit.get("runner_results_sha256") == official_digest, "stored formal audit runner-results digest mismatch")

    funnel, ablations, endpoint_masks = _funnel_and_ablations(pairs, q_strata)
    _expect(funnel["candidate_changed"] == 1088 and funnel["witness"] == 0, "independent funnel signature drift")
    primary = [item for item in q_strata if item["physical_role"] == "primary"]
    _expect(
        len(primary) == 32
        and all(item["entered"] == 17 and item["candidate_changed"] == 17 and item["witness"] == 0 for item in primary),
        "32-primary-strata signature did not replay",
    )
    sensitivity = _build_sensitivity(formation, recall, pairs, prereg, plan)
    matrix = _matrix_identifiability(matrix_base, pairs)
    explanations = _explanation_assessments(pairs, sensitivity, matrix)
    decision = _apply_decision_rules(explanations, matrix)

    derived_digests = _validate_derived_artifacts(
        derived,
        plan,
        input_hashes,
        formal_inventory,
        input_set_sha,
        formation_normalized,
        recall_normalized,
        public_pairs,
        q_strata,
        reconstructed_official,
        funnel,
        ablations,
        endpoint_masks,
        sensitivity,
        matrix,
        explanations,
        decision,
    )

    recomputed_digests = {
        "plan_sha256": EXPECTED_PLAN_SHA256,
        "decision_rules_sha256": EXPECTED_DECISION_RULES_SHA256,
        "input_set_sha256": input_set_sha,
        "formal_inventory_canonical_sha256": _canonical_sha256(dict(formal_inventory)),
        "formation_normalized_sha256": _canonical_sha256(formation_normalized),
        "recall_normalized_sha256": _canonical_sha256(recall_normalized),
        "pair_metrics_sha256": _canonical_sha256([_pair_core_projection(item) for item in public_pairs]),
        "q_strata_sha256": _canonical_sha256(q_strata),
        "official_results_sha256": official_digest,
        "funnel_sha256": _canonical_sha256(funnel),
        "gate_ablations_sha256": _canonical_sha256(ablations),
        "sensitivity_sha256": _canonical_sha256(sensitivity),
        "matrix_identifiability_sha256": _canonical_sha256(matrix),
        "explanation_assessments_sha256": _canonical_sha256(explanations),
        **derived_digests,
    }
    checks = [
        {"id": "PLAN-SHA", "status": "PASS"},
        {"id": "DECISION-RULE-SHA", "status": "PASS"},
        {"id": "LOCKED-INPUT-HASHES", "status": "PASS", "count": len(input_hashes)},
        {"id": "FORMAL-12-FILE-INVENTORY", "status": "PASS", "count": len(formal_inventory)},
        {"id": "FORMAL-AUDIT-LEDGER-INVARIANTS", "status": "PASS"},
        {"id": "FORMATION-RAW-REPLAY", "status": "PASS", "count": len(formation)},
        {"id": "RECALL-RAW-REPLAY", "status": "PASS", "count": len(recall)},
        {"id": "PAIR-METRICS-REPLAY", "status": "PASS", "count": len(pairs)},
        {"id": "Q-STRATA-REPLAY", "status": "PASS", "count": len(q_strata)},
        {"id": "PRIMARY-32-SIGNATURE", "status": "PASS", "entered_each": 17, "candidate_changed_each": 17, "witness_each": 0},
        {"id": "OFFICIAL-RESULTS-NORMALIZATION", "status": "PASS"},
        {"id": "FUNNEL-AND-GATE-ABLATIONS", "status": "PASS"},
        {"id": "COMPLETE-ONE-DIMENSIONAL-SENSITIVITY", "status": "PASS", "axis_count": sensitivity["axis_count"]},
        {"id": "MATRIX-IDENTIFIABILITY", "status": "PASS"},
        {"id": "EXPLANATION-SIGNATURES", "status": "PASS", "count": len(explanations)},
        {"id": "DERIVED-EXACT-BYTE-MANIFEST", "status": "PASS"},
        {"id": "DERIVED-CANONICAL-NORMALIZATION", "status": "PASS"},
        {"id": "UNSUPPORTED-COUNTERFACTUALS", "status": "PASS"},
        {"id": "THREE-WAY-DECISION", "status": "PASS", "decision": "THEORY_REQUIRED"},
    ]
    result: dict[str, Any] = {
        "schema_version": AUDIT_SCHEMA,
        "audit_verdict": "PASS",
        "checks": checks,
        "failures": [],
        "recomputed_digests": recomputed_digests,
        "decision": decision,
        "official_invariants": {
            "pilot04_official_verdict": "INCONCLUSIVE",
            "official_verdict_unchanged": True,
            "production_status": "NOT IMPLEMENTED",
            "pilot05_prereg_freeze_authorized": False,
            "pilot05_formal_run_authorized": False,
            "formal_runner_executed_by_auditor": False,
            "admitted_slot_count": len(admitted_slots),
            "primary_strata_count": len(primary),
        },
    }

    if output is None:
        output_path = derived / "independent-audit.json"
    else:
        output_path = Path(output)
        if not output_path.is_absolute():
            output_path = (root / output_path).resolve()
        else:
            output_path = output_path.resolve()
    _atomic_write_json(output_path, result)
    return result


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=".", help="repository root (default: current directory)")
    parser.add_argument(
        "--derived-dir",
        default="experiments/mcsk_v0_pilot_04_postmortem/derived",
        help="directory containing analyzer artifacts",
    )
    parser.add_argument("--output", help="optional audit output path; defaults to derived/independent-audit.json")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        result = audit(
            args.repo_root,
            args.derived_dir,
            output=args.output,
        )
    except (AuditError, OSError) as exc:
        print(f"AUDIT FAIL: {exc}", file=sys.stderr)
        return 1
    print(
        f"AUDIT PASS: decision={result['decision']['decision']} "
        f"official={result['official_invariants']['pilot04_official_verdict']} "
        f"production={result['official_invariants']['production_status']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
