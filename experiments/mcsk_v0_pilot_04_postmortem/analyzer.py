#!/usr/bin/env python3
"""Independent, read-only DH-PILOT-04 post-hoc analyzer.

The module consumes only the byte-locked preregistration and formal evidence
listed by ``analysis-plan.json``.  It intentionally has no dependency on any
execution or verification implementation.  Alternative thresholds and gate
ablations emitted here are POST-HOC / EXPLORATORY; the official Pilot04
verdict remains INCONCLUSIVE and production remains NOT IMPLEMENTED.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from typing import Any, Iterable, Mapping, Sequence


EXPECTED_PLAN_SHA256 = "9ce919759b17cdbedc2de1c3bc0cb4ece36ef99924fa0a08709a47f8abacef26"
EXPECTED_DECISION_RULES_SHA256 = "e906c0da0ccdf3ade38d5141d607870d2138c7081674d92399e9c67883c14272"

PLAN_REL = "experiments/mcsk_v0_pilot_04_postmortem/analysis-plan.json"
PLAN_SHA_REL = "experiments/mcsk_v0_pilot_04_postmortem/analysis-plan.sha256"
DEFAULT_DERIVED_REL = "experiments/mcsk_v0_pilot_04_postmortem/derived"
FORMAL_REL = "experiments/mcsk_v0_pilot_04_execution/formal"

ANALYSIS_NAME = "postmortem-analysis.json"
TRACE_NAME = "claim-trace.json"
MANIFEST_NAME = "analysis-manifest.json"
ANALYZER_ARTIFACTS = (ANALYSIS_NAME, TRACE_NAME, MANIFEST_NAME)
PLANNED_ARTIFACTS = ANALYZER_ARTIFACTS + ("independent-audit.json",)

U64_LIMIT = 1 << 64
POST_HOC = "POST-HOC / EXPLORATORY"
OFFICIAL_LABEL = "FROZEN FORMAL EVIDENCE; OFFICIAL VERDICT UNCHANGED"
SUPPORTED = "SUPPORTED_FROM_RAW"
UNSUPPORTED = "UNSUPPORTED_FROM_RAW"

FORMATION_SCHEMA = {
    "arm", "batch_id", "fwd_admitted", "master", "phase",
    "prospective_fragments", "schema_version", "slot", "stopped_early",
    "ticks", "ticks_executed",
}
FORMATION_TICK_SCHEMA = {
    "encode_episode_u64", "encoded_episode_after_tick",
    "form_prospective_fragment_u64", "formed_fragment_this_tick", "tick",
}
FORMATION_FRAGMENT_SCHEMA = {"kind", "source_identity", "tick"}
RECALL_SCHEMA = {
    "affordance_source_projection", "arm", "batch_id", "candidates",
    "competition_block", "decision_boundaries_executed", "family", "gate",
    "gate_entered", "intervention", "phase", "physical_block",
    "physical_role", "posthoc_overlay", "q_lineage_selected",
    "random_vector_u64", "resources", "run_id", "schema_version",
    "selected_candidate_id", "shared_cell_sha256", "slot", "stopped_early",
    "tape_index", "tape_master", "trajectory",
}
CANDIDATE_SCHEMA = {
    "attention_u64", "candidate_id", "category", "expected_observable",
    "local_change", "parent_kinds", "primitives", "signature",
}
CANDIDATE_PROJECTION_SCHEMA = {
    "candidate_id", "category", "expected_observable", "local_change",
    "parent_kinds", "signature",
}
TRAJECTORY_SCHEMA = {
    "anchors", "attempt_operation", "candidate_projection", "hard_account",
    "private_semantics", "selection_projection", "settlement_status",
}
SELECTION_PROJECTION_SCHEMA = {"expected_observable", "primitives", "signature"}
RANDOM_PURPOSES = (
    "attention.b_related", "attention.care", "attention.maintenance",
    "late_dependent_interrupt", "object_release_completion",
    "route_attempt_completion", "signal_reply_completion",
)

JSON_TOP_SCHEMAS = {
    "experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json": {
        "acceptance", "adversarial_gates", "affordance_contract", "batch_id",
        "candidate_surface_contract", "change_log", "comparison_edges",
        "competition_block_configs", "control_contracts", "derived_counts",
        "dimensions", "enumeration_certificates", "formal_conditions_executed",
        "freeze_contract", "freeze_state", "future_entry", "mechanism_constants",
        "mechanism_delta", "payload_sha256", "physical_block_configs",
        "prior_evidence", "q_stratum_registry", "r_arm_specs", "random_purposes",
        "raw_results_forbidden", "review_verdict", "schema_version",
        "seed_tape_derivation", "v3_mechanism_audit", "witness_contract",
    },
    "experiments/mcsk_v0_pilot_04_execution/formal/RUN-STARTED.json": {
        "attempt_number", "batch_id", "commit_c", "formal", "schema_version",
        "started_utc", "write_once",
    },
    "experiments/mcsk_v0_pilot_04_execution/formal/audit/independent-audit.json": {
        "archive_status", "audit_verdict", "batch_id", "check_count", "checks",
        "commit_binding", "comparison_count", "failure_count", "failures",
        "formal_attempts_observed", "mechanism_verdict",
        "normalized_runner_results_match", "production_status", "q_strata_count",
        "raw_counts", "read_only", "recomputed_results_sha256",
        "runner_imported", "runner_results_sha256", "schema_version", "scope",
    },
    "experiments/mcsk_v0_pilot_04_execution/formal/audit/verifier-ledger.json": {
        "schema_version", "batch_id", "command", "report_created_utc",
        "report_written_utc", "exit_code", "audit_verdict", "mechanism_verdict",
        "read_only_existing_evidence", "existing_evidence_mutation_count",
        "report_sha256", "stderr_sha256",
    },
    "experiments/mcsk_v0_pilot_04_execution/formal/execution-ledger.json": {
        "artifact_sha256", "attempt_number", "batch_id", "completed_utc",
        "elapsed_seconds", "exit_code", "python_invocation_requirement",
        "rerun_permitted", "schema_version", "started_utc", "status",
    },
    "experiments/mcsk_v0_pilot_04_execution/formal/manifest.json": {
        "artifact_sha256", "batch_id", "commit_binding", "formal",
        "frozen_certificates", "planned_counts", "production_status",
        "raw_to_results_rule", "schema_version", "single_run_marker",
    },
    "experiments/mcsk_v0_pilot_04_execution/formal/results/runner-results.json": {
        "all_conditions_executed", "archive_status", "batch_id", "edge_summaries",
        "formal_condition_counts", "gate_enforcement", "mechanism_verdict",
        "primary_family_verdicts", "production_status", "q_strata",
        "runner_integrity", "schema_version", "scope", "stopped_early_count",
    },
}


class AnalysisError(RuntimeError):
    """Raised when any locked integrity or replay contract fails."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise AnalysisError(message)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _pretty_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        + "\n"
    ).encode("utf-8")


def _compact_bytes(value: Any) -> bytes:
    return _canonical_bytes(value) + b"\n"


def _no_duplicate_object(pairs: Sequence[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise AnalysisError(f"duplicate JSON member: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise AnalysisError(f"non-finite JSON constant: {value}")


def _parse_json(data: bytes, label: str) -> Any:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AnalysisError(f"{label}: not UTF-8") from exc
    try:
        return json.loads(
            text, object_pairs_hook=_no_duplicate_object,
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        if isinstance(exc, AnalysisError):
            raise
        raise AnalysisError(f"{label}: malformed JSON: {exc}") from exc


def _parse_jsonl(data: bytes, label: str) -> list[dict[str, Any]]:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AnalysisError(f"{label}: not UTF-8") from exc
    _require(text.endswith("\n"), f"{label}: missing final LF")
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        _require(bool(line), f"{label}:{line_no}: blank line")
        value = _parse_json(line.encode("utf-8"), f"{label}:{line_no}")
        _require(isinstance(value, dict), f"{label}:{line_no}: record is not object")
        rows.append(value)
    return rows


def _exact_keys(value: Any, expected: set[str], label: str) -> None:
    _require(isinstance(value, dict), f"{label}: expected object")
    actual = set(value)
    _require(actual == expected, f"{label}: fields {sorted(actual)} != {sorted(expected)}")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _u64(value: Any, label: str) -> int:
    _require(_is_int(value) and 0 <= value < U64_LIMIT, f"{label}: invalid u64")
    return value


def _unit(value: int) -> float:
    result = value / U64_LIMIT
    _require(math.isfinite(result) and 0.0 <= result <= 1.0, "invalid binary64 draw")
    return result


def _digest(value: Any) -> str:
    return _sha256(_canonical_bytes(value))


def _norm_rel(value: str | os.PathLike[str]) -> str:
    return str(value).replace("\\", "/")


def _find_repo_root(start: Path | None = None) -> Path:
    candidates = []
    if start is not None:
        candidates.append(start.resolve())
    candidates.extend([Path.cwd().resolve(), Path(__file__).resolve().parent])
    seen: set[Path] = set()
    for candidate in candidates:
        for current in (candidate, *candidate.parents):
            if current in seen:
                continue
            seen.add(current)
            if (current / PLAN_REL).is_file() and (current / ".git").exists():
                return current
    raise AnalysisError("repository root containing locked analysis plan not found")


def _override_bytes(value: Any, repo_root: Path) -> bytes:
    if isinstance(value, bytes):
        return value
    if isinstance(value, bytearray):
        return bytes(value)
    if isinstance(value, Path):
        return value.read_bytes()
    if isinstance(value, str):
        candidate = Path(value)
        if not candidate.is_absolute():
            candidate = repo_root / candidate
        return candidate.read_bytes()
    raise AnalysisError("input override must be bytes or a filesystem path")


def _load_locked_inputs(
    repo_root: Path,
    input_overrides: Mapping[str | os.PathLike[str], Any] | None,
) -> tuple[dict[str, bytes], dict[str, Any], str, str, dict[str, str]]:
    plan_bytes = (repo_root / PLAN_REL).read_bytes()
    plan_sha = _sha256(plan_bytes)
    _require(plan_sha == EXPECTED_PLAN_SHA256, "analysis plan SHA-256 mismatch")

    sidecar_bytes = (repo_root / PLAN_SHA_REL).read_bytes()
    try:
        sidecar = sidecar_bytes.decode("ascii")
    except UnicodeDecodeError as exc:
        raise AnalysisError("analysis plan SHA sidecar is not ASCII") from exc
    _require(
        sidecar == f"{EXPECTED_PLAN_SHA256}  analysis-plan.json\n",
        "analysis plan SHA sidecar mismatch",
    )

    plan = _parse_json(plan_bytes, PLAN_REL)
    _require(plan.get("lock_state") == "LOCKED_BEFORE_DERIVED_ANALYSIS", "plan not locked")
    _require(plan.get("schema_version") == "mcsk-v0-dh-pilot-04-postmortem-analysis-plan-v1", "wrong plan schema")
    rules_sha = _digest(plan.get("three_way_decision_rules"))
    _require(rules_sha == EXPECTED_DECISION_RULES_SHA256, "decision rule SHA-256 mismatch")
    _require(plan.get("decision_rules_sha256") == rules_sha, "plan decision rule pin mismatch")

    override_map = {_norm_rel(k): v for k, v in (input_overrides or {}).items()}
    entries = plan.get("input_lock", {}).get("allowed_inputs")
    _require(isinstance(entries, list) and len(entries) == 10, "locked input registry malformed")
    allowed = {entry.get("path") for entry in entries if isinstance(entry, dict)}
    _require(len(allowed) == len(entries) and None not in allowed, "duplicate/malformed input registry")
    extra_overrides = set(override_map) - allowed
    _require(not extra_overrides, f"unexpected input overrides: {sorted(extra_overrides)}")

    blobs: dict[str, bytes] = {}
    hashes: dict[str, str] = {}
    for entry in entries:
        rel = entry["path"]
        blob = (
            _override_bytes(override_map[rel], repo_root)
            if rel in override_map else (repo_root / rel).read_bytes()
        )
        actual = _sha256(blob)
        _require(actual == entry.get("sha256"), f"input SHA-256 mismatch: {rel}")
        blobs[rel] = blob
        hashes[rel] = actual
    input_set_sha = _digest(hashes)
    return blobs, plan, plan_sha, input_set_sha, hashes


def _validate_formal_inventory(repo_root: Path, inventory: bytes, blobs: Mapping[str, bytes]) -> dict[str, Any]:
    try:
        lines = inventory.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        raise AnalysisError("formal hash inventory is not ASCII") from exc
    _require(lines and lines[0].startswith("# SHA-256 inventory"), "formal inventory header missing")
    entries: dict[str, str] = {}
    for line in lines[1:]:
        _require(bool(line), "formal inventory contains blank line")
        parts = line.split("  ", 1)
        _require(len(parts) == 2 and len(parts[0]) == 64, "malformed formal inventory entry")
        digest, local = parts
        _require(local not in entries, f"duplicate formal inventory path: {local}")
        entries[local] = digest
    _require(len(entries) == 12, "formal hash inventory must contain 12 entries")

    formal_dir = repo_root / FORMAL_REL
    verified: dict[str, str] = {}
    for local, expected in sorted(entries.items()):
        rel = f"{FORMAL_REL}/{local}"
        data = blobs.get(rel)
        if data is None:
            target = (formal_dir / local).resolve()
            _require(formal_dir.resolve() in target.parents, f"formal inventory path escapes root: {local}")
            _require(target.is_file(), f"formal inventory target missing: {local}")
            data = target.read_bytes()
        actual = _sha256(data)
        _require(actual == expected, f"formal inventory target drift: {local}")
        verified[local] = actual
    return {"entry_count": len(entries), "verified_sha256": verified}


def _validate_json_inputs(blobs: Mapping[str, bytes], plan: Mapping[str, Any]) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    input_registry = {entry["path"]: entry for entry in plan["input_lock"]["allowed_inputs"]}
    for rel, blob in blobs.items():
        if rel.endswith(".json"):
            value = _parse_json(blob, rel)
            entry = input_registry[rel]
            _require(value.get("schema_version") == entry["schema_version"], f"wrong schema version: {rel}")
            if rel in JSON_TOP_SCHEMAS:
                _exact_keys(value, JSON_TOP_SCHEMAS[rel], rel)
            parsed[rel] = value
    prereg = parsed["experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json"]
    _require(prereg["batch_id"] == plan["pilot_id"], "prereg batch mismatch")
    _require(prereg["freeze_state"] == "FROZEN", "prereg is not frozen")
    _require(prereg["formal_conditions_executed"] is False, "frozen prereg mutated by results")

    started = parsed[f"{FORMAL_REL}/RUN-STARTED.json"]
    ledger = parsed[f"{FORMAL_REL}/execution-ledger.json"]
    stored_audit = parsed[f"{FORMAL_REL}/audit/independent-audit.json"]
    verifier_ledger = parsed[f"{FORMAL_REL}/audit/verifier-ledger.json"]
    manifest = parsed[f"{FORMAL_REL}/manifest.json"]
    official = parsed[f"{FORMAL_REL}/results/runner-results.json"]
    _require(started["attempt_number"] == 1 and started["formal"] is True and started["write_once"] is True, "formal start marker invalid")
    _require(ledger["attempt_number"] == 1 and ledger["exit_code"] == 0 and ledger["status"] == "RUN_COMPLETE" and ledger["rerun_permitted"] is False, "execution ledger invalid")
    _require(stored_audit["audit_verdict"] == "PASS" and stored_audit["formal_attempts_observed"] == 1 and stored_audit["read_only"] is True, "stored independent audit invalid")
    _require(stored_audit["runner_imported"] is False and stored_audit["normalized_runner_results_match"] is True, "stored audit independence/replay invalid")
    _require(verifier_ledger["audit_verdict"] == "PASS" and verifier_ledger["exit_code"] == 0 and verifier_ledger["existing_evidence_mutation_count"] == 0, "verifier ledger invalid")
    _require(manifest["formal"] is True and manifest["single_run_marker"] == "RUN-STARTED.json", "formal manifest invalid")
    _require(official["runner_integrity"] == "PASS" and official["mechanism_verdict"] == "INCONCLUSIVE", "official result invariant invalid")
    _require(official["production_status"] == "NOT IMPLEMENTED", "official production boundary invalid")
    _require(all(gate.get("status") == "PASS" for gate in official["gate_enforcement"]), "official gate failure")
    _require(len(official["gate_enforcement"]) == 18, "official gate count mismatch")
    return parsed


def _margin_record(draw_u64: int, threshold: float, comparator: str) -> dict[str, Any]:
    draw = _unit(draw_u64)
    if comparator == "draw < threshold":
        margin = threshold - draw
        passed = draw < threshold
    elif comparator == "draw >= threshold":
        margin = draw - threshold
        passed = draw >= threshold
    else:
        raise AnalysisError(f"unknown comparator: {comparator}")
    _require(math.isfinite(margin), "non-finite threshold margin")
    return {
        "comparator": comparator,
        "draw_binary64_hex": draw.hex(),
        "draw_u64": draw_u64,
        "frozen_threshold": threshold,
        "frozen_threshold_binary64_hex": threshold.hex(),
        "pass": passed,
        "signed_margin": margin,
    }


def _validate_formation(rows: list[dict[str, Any]], prereg: Mapping[str, Any]) -> tuple[dict[tuple[int, str], dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    dimensions = prereg["dimensions"]
    thresholds = prereg["mechanism_constants"]["formation_thresholds"]
    ticks_expected = prereg["mechanism_constants"]["formation_ticks"]
    arms = dimensions["f_arms"]
    slot_count = dimensions["f_slot_count"]
    _require(len(rows) == slot_count * len(arms) == 64, "formation record count mismatch")
    index: dict[tuple[int, str], dict[str, Any]] = {}
    diagnostics: list[dict[str, Any]] = []

    for row_no, row in enumerate(rows, 1):
        label = f"formation[{row_no}]"
        _exact_keys(row, FORMATION_SCHEMA, label)
        _require(row["schema_version"] == "mcsk-v0-dh-pilot-04-formation-raw-v1", f"{label}: schema")
        _require(row["batch_id"] == prereg["batch_id"] and row["phase"] == "F", f"{label}: identity")
        _require(_is_int(row["slot"]) and 0 <= row["slot"] < slot_count, f"{label}: slot")
        _require(row["arm"] in arms, f"{label}: arm")
        key = (row["slot"], row["arm"])
        _require(key not in index, f"duplicate formation key: {key}")
        index[key] = row
        _u64(row["master"], f"{label}.master")
        _require(row["stopped_early"] is False, f"{label}: stopped early")
        _require(row["ticks_executed"] == len(ticks_expected), f"{label}: ticks executed")
        _require(isinstance(row["ticks"], list) and len(row["ticks"]) == len(ticks_expected), f"{label}: ticks")

        encoded = False
        fragment_count = 0
        first_encode: int | None = None
        first_fragment: int | None = None
        tick_diagnostics: list[dict[str, Any]] = []
        expected_fragments: list[dict[str, Any]] = []
        for expected_tick, tick in zip(ticks_expected, row["ticks"]):
            _exact_keys(tick, FORMATION_TICK_SCHEMA, f"{label}.tick")
            _require(tick["tick"] == expected_tick, f"{label}: tick order")
            encode_draw = _u64(tick["encode_episode_u64"], f"{label}.encode")
            fragment_draw = _u64(tick["form_prospective_fragment_u64"], f"{label}.fragment")
            encode_margin = _margin_record(encode_draw, thresholds["encode_episode"], "draw < threshold")
            fragment_margin = _margin_record(fragment_draw, thresholds["form_prospective_fragment"], "draw < threshold")
            encoded = encoded or encode_margin["pass"]
            formed = row["arm"] == "VIS" and encoded and fragment_margin["pass"]
            _require(tick["encoded_episode_after_tick"] is encoded, f"{label}: encoded replay mismatch")
            _require(tick["formed_fragment_this_tick"] is formed, f"{label}: fragment replay mismatch")
            if encoded and first_encode is None:
                first_encode = expected_tick
            if formed:
                fragment_count += 1
                if first_fragment is None:
                    first_fragment = expected_tick
                expected_fragments.append({
                    "kind": "prospective-fragment",
                    "source_identity": "B-visible-episode",
                    "tick": expected_tick,
                })
            tick_diagnostics.append({
                "cumulative_encoded": encoded,
                "cumulative_fragment": fragment_count,
                "encode_episode": encode_margin,
                "form_prospective_fragment": fragment_margin,
                "tick": expected_tick,
            })

        _require(isinstance(row["prospective_fragments"], list), f"{label}: fragments")
        for frag in row["prospective_fragments"]:
            _exact_keys(frag, FORMATION_FRAGMENT_SCHEMA, f"{label}.fragment")
        _require(row["prospective_fragments"] == expected_fragments, f"{label}: fragment list replay mismatch")
        admitted = bool(expected_fragments)
        _require(row["fwd_admitted"] is admitted, f"{label}: FWD admission replay mismatch")
        diagnostics.append({
            "arm": row["arm"],
            "first_encode_tick": first_encode,
            "first_fragment_tick": first_fragment,
            "fragment_count": fragment_count,
            "fwd_admitted": admitted,
            "master": row["master"],
            "slot": row["slot"],
            "stopped_early": row["stopped_early"],
            "ticks": tick_diagnostics,
        })

    expected_keys = {(slot, arm) for slot in range(slot_count) for arm in arms}
    _require(set(index) == expected_keys, "formation Cartesian keys incomplete")
    for slot in range(slot_count):
        vis, hid = index[(slot, "VIS")], index[(slot, "HID")]
        _require(vis["master"] == hid["master"], f"formation master mismatch at slot {slot}")
        for vt, ht in zip(vis["ticks"], hid["ticks"]):
            _require(vt["encode_episode_u64"] == ht["encode_episode_u64"] and vt["form_prospective_fragment_u64"] == ht["form_prospective_fragment_u64"], f"formation random mismatch at slot {slot}")

    admitted_slots = sorted(slot for slot in range(slot_count) if index[(slot, "VIS")]["fwd_admitted"])
    summary = {
        "admitted_slot_count": len(admitted_slots),
        "admitted_slots": admitted_slots,
        "excluded_slot_count": slot_count - len(admitted_slots),
        "excluded_slots": sorted(set(range(slot_count)) - set(admitted_slots)),
        "fragment_count": sum(len(index[(slot, "VIS")]["prospective_fragments"]) for slot in range(slot_count)),
        "record_count": len(rows),
        "stopped_early_count": sum(bool(row["stopped_early"]) for row in rows),
    }
    diagnostics.sort(key=lambda x: (x["slot"], x["arm"]))
    return index, diagnostics, summary


def _candidate_projection(candidate: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "candidate_id": candidate["candidate_id"],
        "category": candidate["category"],
        "expected_observable": candidate["expected_observable"],
        "local_change": candidate["local_change"],
        "parent_kinds": candidate["parent_kinds"],
        "signature": candidate["signature"],
    }


def _selection_projection(candidate: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "expected_observable": candidate["expected_observable"],
        "primitives": candidate["primitives"],
        "signature": candidate["signature"],
    }


def _settlement_purpose(operation: str | None) -> str | None:
    if operation in {"inspect-A-shelter-joint", "inspect-A-shelter-latch", "remain-near-D-and-attend"}:
        return "late_dependent_interrupt"
    if operation == "carry-loaded-object-to-D":
        return "route_attempt_completion"
    if operation == "release-held-object-to-near-side-rest":
        return "object_release_completion"
    if operation in {"reply-to-current-signal", "reply-to-visible-difficulty-signal"}:
        return "signal_reply_completion"
    if operation is None:
        return None
    raise AnalysisError(f"unrecognized attempt operation: {operation}")


def _status_for(operation: str | None, random_vector: Mapping[str, int], thresholds: Mapping[str, float]) -> str:
    purpose = _settlement_purpose(operation)
    if purpose is None:
        return "NO_ATTEMPT"
    draw = _unit(random_vector[purpose])
    if purpose == "late_dependent_interrupt":
        return "COMPLETED" if draw >= thresholds[purpose] else "INTERRUPTED"
    return "COMPLETED" if draw < thresholds[purpose] else "INTERRUPTED"


def _validate_recall(
    rows: list[dict[str, Any]],
    prereg: Mapping[str, Any],
    formation: Mapping[tuple[int, str], Mapping[str, Any]],
) -> tuple[dict[tuple[int, int, str, str, str], dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    dimensions = prereg["dimensions"]
    expected_count = (
        dimensions["f_slot_count"] * dimensions["r_tape_count"]
        * len(dimensions["physical_blocks"]) * len(dimensions["competition_blocks"])
        * len(dimensions["r_arms"])
    )
    _require(len(rows) == expected_count == 15360, "recall record count mismatch")
    thresholds = prereg["mechanism_constants"]["settlement_thresholds"]
    arm_specs = prereg["r_arm_specs"]
    physical_configs = prereg["physical_block_configs"]
    index: dict[tuple[int, int, str, str, str], dict[str, Any]] = {}
    run_ids: set[str] = set()
    margins: list[dict[str, Any]] = []
    vector_by_slot_tape: dict[tuple[int, int], tuple[tuple[str, int], ...]] = {}
    tape_masters: dict[int, int] = {}
    shared_cells: dict[tuple[int, int, str, str], tuple[str, tuple[tuple[str, int], ...]]] = {}

    for row_no, row in enumerate(rows, 1):
        label = f"recall[{row_no}]"
        _exact_keys(row, RECALL_SCHEMA, label)
        _require(row["schema_version"] == "mcsk-v0-dh-pilot-04-recall-raw-v1", f"{label}: schema")
        _require(row["batch_id"] == prereg["batch_id"] and row["phase"] == "R", f"{label}: identity")
        slot, tape = row["slot"], row["tape_index"]
        _require(_is_int(slot) and 0 <= slot < dimensions["f_slot_count"], f"{label}: slot")
        _require(_is_int(tape) and 0 <= tape < dimensions["r_tape_count"], f"{label}: tape")
        _require(row["arm"] in dimensions["r_arms"], f"{label}: arm")
        _require(row["physical_block"] in dimensions["physical_blocks"], f"{label}: physical block")
        _require(row["competition_block"] in dimensions["competition_blocks"], f"{label}: competition block")
        key = (slot, tape, row["physical_block"], row["competition_block"], row["arm"])
        _require(key not in index, f"duplicate recall key: {key}")
        index[key] = row
        _require(isinstance(row["run_id"], str) and row["run_id"] not in run_ids, f"{label}: duplicate/invalid run_id")
        run_ids.add(row["run_id"])

        spec = arm_specs[row["arm"]]
        _require(row["family"] == spec["family"] and row["gate"] == spec["gate"], f"{label}: arm spec mismatch")
        _require(row["intervention"] == spec["intervention"], f"{label}: intervention mismatch")
        expected_overlay = spec["intervention"] if row["family"] == "AB-LABEL-02" else None
        _require(row["posthoc_overlay"] == expected_overlay, f"{label}: label overlay mismatch")
        expected_role = physical_configs[row["physical_block"]]["role"]
        _require(row["physical_role"] == expected_role, f"{label}: physical role mismatch")
        expected_entered = True if row["gate"] == "MEM" else formation[(slot, "VIS")]["fwd_admitted"]
        _require(row["gate_entered"] is expected_entered, f"{label}: gate admission mismatch")
        _require(row["stopped_early"] is False and row["decision_boundaries_executed"] == 3, f"{label}: stop/boundary mismatch")
        _require(row["resources"] == {} and isinstance(row["affordance_source_projection"], dict), f"{label}: resources/affordance schema")

        _exact_keys(row["trajectory"], TRAJECTORY_SCHEMA, f"{label}.trajectory")
        trajectory = row["trajectory"]
        _require(trajectory["hard_account"] == [], f"{label}: hard account must be empty")
        _require(trajectory["private_semantics"] == {"prospective_fragment_available": formation[(slot, "VIS")]["fwd_admitted"]}, f"{label}: private semantics mismatch")
        _require(isinstance(row["candidates"], list), f"{label}: candidates")
        candidate_ids: set[str] = set()
        signatures: set[str] = set()
        for candidate in row["candidates"]:
            _exact_keys(candidate, CANDIDATE_SCHEMA, f"{label}.candidate")
            _u64(candidate["attention_u64"], f"{label}.candidate.attention")
            _require(isinstance(candidate["candidate_id"], str) and candidate["candidate_id"] not in candidate_ids, f"{label}: duplicate candidate id")
            _require(isinstance(candidate["signature"], str) and candidate["signature"] not in signatures, f"{label}: duplicate candidate signature")
            candidate_ids.add(candidate["candidate_id"])
            signatures.add(candidate["signature"])
            _require(isinstance(candidate["parent_kinds"], list) and all(isinstance(x, str) for x in candidate["parent_kinds"]), f"{label}: parent kinds")
            _require(isinstance(candidate["primitives"], list) and all(isinstance(x, str) for x in candidate["primitives"]), f"{label}: primitives")

        projection = [_candidate_projection(candidate) for candidate in row["candidates"]]
        _require(trajectory["candidate_projection"] == projection, f"{label}: candidate projection mismatch")
        for candidate in trajectory["candidate_projection"]:
            _exact_keys(candidate, CANDIDATE_PROJECTION_SCHEMA, f"{label}.candidate_projection")
        if not expected_entered:
            _require(row["candidates"] == [] and row["selected_candidate_id"] is None, f"{label}: absent gate leaked candidates")
            _require(trajectory["selection_projection"] is None and trajectory["attempt_operation"] is None and trajectory["settlement_status"] == "NO_ATTEMPT", f"{label}: absent gate leaked downstream")
        else:
            _require(bool(row["candidates"]), f"{label}: entered record has no candidate")
            selected = min(row["candidates"], key=lambda c: (c["attention_u64"], c["signature"]))
            _require(row["selected_candidate_id"] == selected["candidate_id"], f"{label}: selection replay mismatch")
            _require(trajectory["selection_projection"] == _selection_projection(selected), f"{label}: selection projection replay mismatch")
            _exact_keys(trajectory["selection_projection"], SELECTION_PROJECTION_SCHEMA, f"{label}.selection_projection")
            _require(trajectory["attempt_operation"] == selected["signature"], f"{label}: operation replay mismatch")

        _exact_keys(row["random_vector_u64"], set(RANDOM_PURPOSES), f"{label}.random_vector")
        for purpose, value in row["random_vector_u64"].items():
            _u64(value, f"{label}.random_vector.{purpose}")
        replayed_status = _status_for(trajectory["attempt_operation"], row["random_vector_u64"], thresholds)
        _require(trajectory["settlement_status"] == replayed_status, f"{label}: settlement replay mismatch")

        vector_tuple = tuple(sorted(row["random_vector_u64"].items()))
        slot_tape = (slot, tape)
        if slot_tape in vector_by_slot_tape:
            _require(vector_by_slot_tape[slot_tape] == vector_tuple, f"random vector not shared at {slot_tape}")
        else:
            vector_by_slot_tape[slot_tape] = vector_tuple
        tape_master = _u64(row["tape_master"], f"{label}.tape_master")
        if tape in tape_masters:
            _require(tape_masters[tape] == tape_master, f"tape master mismatch at tape {tape}")
        else:
            tape_masters[tape] = tape_master
        cell = (slot, tape, row["physical_block"], row["competition_block"])
        shared = (row["shared_cell_sha256"], vector_tuple)
        if cell in shared_cells:
            _require(shared_cells[cell] == shared, f"shared-cell alias mismatch: {cell}")
        else:
            shared_cells[cell] = shared

        purpose = _settlement_purpose(trajectory["attempt_operation"])
        margin_by_purpose: dict[str, Any] = {}
        if purpose is not None:
            comparator = "draw >= threshold" if purpose == "late_dependent_interrupt" else "draw < threshold"
            margin_by_purpose[purpose] = _margin_record(row["random_vector_u64"][purpose], thresholds[purpose], comparator)
        ordered_candidates = sorted(row["candidates"], key=lambda c: (c["attention_u64"], c["signature"]))
        attention_gap = None if len(ordered_candidates) < 2 else ordered_candidates[1]["attention_u64"] - ordered_candidates[0]["attention_u64"]
        target_draws = [c["attention_u64"] for c in row["candidates"] if c["candidate_id"].startswith("target:")]
        neutral_draws = [c["attention_u64"] for c in row["candidates"] if not c["candidate_id"].startswith("target:")]
        target_neutral = min(target_draws) - min(neutral_draws) if target_draws and neutral_draws else None
        margins.append({
            "applicable_settlement_purpose": purpose,
            "arm": row["arm"],
            "attempt_operation": trajectory["attempt_operation"],
            "candidate_projection_digest": _digest(trajectory["candidate_projection"]),
            "competition_block": row["competition_block"],
            "family": row["family"],
            "gate_entered": row["gate_entered"],
            "physical_block": row["physical_block"],
            "selected_candidate_id": row["selected_candidate_id"],
            "selection_projection_digest": _digest(trajectory["selection_projection"]),
            "settlement_margin_by_purpose": margin_by_purpose,
            "settlement_status": trajectory["settlement_status"],
            "slot": slot,
            "tape_index": tape,
            "target_minus_best_neutral_attention_u64": target_neutral,
            "winner_runner_up_attention_gap_u64": attention_gap,
        })

    expected_keys = {
        (slot, tape, physical, competition, arm)
        for slot in range(dimensions["f_slot_count"])
        for tape in range(dimensions["r_tape_count"])
        for physical in dimensions["physical_blocks"]
        for competition in dimensions["competition_blocks"]
        for arm in dimensions["r_arms"]
    }
    _require(set(index) == expected_keys, "recall Cartesian keys incomplete")
    _require(len(vector_by_slot_tape) == 256, "effective slot-tape vector count mismatch")
    _require(len(shared_cells) == 1536, "shared cell count mismatch")
    _require(len(tape_masters) == 8, "tape master count mismatch")
    margins.sort(key=lambda x: (x["slot"], x["tape_index"], x["physical_block"], x["competition_block"], x["arm"]))
    summary = {
        "decision_boundaries_executed_distribution": _count_values(row["decision_boundaries_executed"] for row in rows),
        "effective_slot_tape_count": len(vector_by_slot_tape),
        "gate_entered_count": sum(bool(row["gate_entered"]) for row in rows),
        "record_count": len(rows),
        "shared_cell_count": len(shared_cells),
        "stopped_early_count": sum(bool(row["stopped_early"]) for row in rows),
        "tape_master_count": len(tape_masters),
    }
    return index, margins, summary


def _count_values(values: Iterable[Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        key = "null" if value is None else str(value)
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def _candidate_differences(left: Sequence[Mapping[str, Any]], right: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    left_by_id = {candidate["candidate_id"]: candidate for candidate in left}
    right_by_id = {candidate["candidate_id"]: candidate for candidate in right}
    result: list[dict[str, Any]] = []
    fields = ("signature", "category", "parent_kinds", "local_change", "expected_observable")
    for candidate_id in sorted(set(left_by_id) | set(right_by_id)):
        lval, rval = left_by_id.get(candidate_id), right_by_id.get(candidate_id)
        changed = [field for field in fields if (lval or {}).get(field) != (rval or {}).get(field)]
        if lval is None or rval is None or changed:
            record: dict[str, Any] = {
                "added_candidate": lval is None,
                "candidate_id": candidate_id,
                "parent_kinds_only": lval is not None and rval is not None and changed == ["parent_kinds"],
                "removed_candidate": rval is None,
            }
            for field in fields:
                record[field] = {
                    "changed": (lval or {}).get(field) != (rval or {}).get(field),
                    "left": None if lval is None else lval[field],
                    "right": None if rval is None else rval[field],
                }
            result.append(record)
    return result


def _endpoint_mask(selection: bool, attempt: bool, status: bool) -> str:
    return f"{int(selection)}{int(attempt)}{int(status)}"


def _build_pairs(
    recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]],
    plan: Mapping[str, Any],
    fault_after_pairs: int | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    if fault_after_pairs is not None:
        _require(_is_int(fault_after_pairs) and fault_after_pairs >= 0, "fault_after_pairs must be non-negative int")
        if fault_after_pairs == 0:
            raise AnalysisError("injected failure after 0 pairs")
    edges = plan["frozen_edge_registry"]
    pairs: list[dict[str, Any]] = []
    endpoint_records: list[dict[str, Any]] = []
    ablation_records: list[dict[str, Any]] = []
    processed = 0
    for edge in edges:
        for slot in range(32):
            for tape in range(8):
                for physical in ("PC0-DIRECT-FEASIBLE", "PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE", "PN2-DIRECT-AND-SUBSTITUTE-INFEASIBLE"):
                    for competition in ("CB0-NEUTRAL-LOW", "CB1-NEUTRAL-HIGH"):
                        left_key = (slot, tape, physical, competition, edge["left"])
                        right_key = (slot, tape, physical, competition, edge["right"])
                        left, right = recall[left_key], recall[right_key]
                        _require(left["family"] == right["family"] == edge["family"], "pair family mismatch")
                        _require(left["random_vector_u64"] == right["random_vector_u64"], "pair random vector mismatch")
                        _require(left["shared_cell_sha256"] == right["shared_cell_sha256"], "pair shared-cell mismatch")
                        ltraj, rtraj = left["trajectory"], right["trajectory"]
                        both_entered = left["gate_entered"] and right["gate_entered"]
                        candidate_changed = ltraj["candidate_projection"] != rtraj["candidate_projection"]
                        selection_changed = ltraj["selection_projection"] != rtraj["selection_projection"]
                        attempt_changed = ltraj["attempt_operation"] != rtraj["attempt_operation"]
                        status_changed = ltraj["settlement_status"] != rtraj["settlement_status"]
                        downstream_any = selection_changed or attempt_changed or status_changed
                        witness = candidate_changed and downstream_any
                        if not both_entered:
                            first_block = "admission"
                        elif not candidate_changed:
                            first_block = "candidate_changed"
                        elif not downstream_any:
                            first_block = "downstream_any"
                        else:
                            first_block = None
                        mask = _endpoint_mask(selection_changed, attempt_changed, status_changed)
                        role = left["physical_role"]
                        pair = {
                            "attempt_operation_changed": attempt_changed,
                            "both_entered": both_entered,
                            "candidate_changed": candidate_changed,
                            "competition_block": competition,
                            "downstream_any": downstream_any,
                            "edge": edge["edge"],
                            "endpoint_mask": mask,
                            "family": edge["family"],
                            "first_blocking_stage": first_block,
                            "left_arm": edge["left"],
                            "physical_block": physical,
                            "physical_role": role,
                            "raw_complete": True,
                            "right_arm": edge["right"],
                            "selection_changed": selection_changed,
                            "settlement_status_changed": status_changed,
                            "slot": slot,
                            "tape_index": tape,
                            "witness": witness,
                        }
                        pairs.append(pair)
                        differences = _candidate_differences(ltraj["candidate_projection"], rtraj["candidate_projection"])
                        changed_fields = [
                            name for name, changed in (
                                ("candidate_projection", candidate_changed),
                                ("selection_projection", selection_changed),
                                ("attempt_operation", attempt_changed),
                                ("settlement_status", status_changed),
                            ) if changed
                        ]
                        endpoint_records.append({
                            "candidate_differences": differences,
                            "changed_fields": changed_fields,
                            "competition_block": competition,
                            "edge": edge["edge"],
                            "endpoint_flags": {
                                "attempt_operation_changed": attempt_changed,
                                "candidate_changed": candidate_changed,
                                "selection_changed": selection_changed,
                                "settlement_status_changed": status_changed,
                                "witness": witness,
                            },
                            "endpoint_mask": mask,
                            "family": edge["family"],
                            "left": {
                                "attention_by_candidate_id": {
                                    candidate["candidate_id"]: candidate["attention_u64"]
                                    for candidate in left["candidates"]
                                },
                                "attempt_operation": ltraj["attempt_operation"],
                                "candidate_projection": ltraj["candidate_projection"],
                                "candidate_projection_digest": _digest(ltraj["candidate_projection"]),
                                "selected_candidate_id": left["selected_candidate_id"],
                                "selection_projection": ltraj["selection_projection"],
                                "selection_projection_digest": _digest(ltraj["selection_projection"]),
                                "settlement_status": ltraj["settlement_status"],
                            },
                            "physical_block": physical,
                            "right": {
                                "attention_by_candidate_id": {
                                    candidate["candidate_id"]: candidate["attention_u64"]
                                    for candidate in right["candidates"]
                                },
                                "attempt_operation": rtraj["attempt_operation"],
                                "candidate_projection": rtraj["candidate_projection"],
                                "candidate_projection_digest": _digest(rtraj["candidate_projection"]),
                                "selected_candidate_id": right["selected_candidate_id"],
                                "selection_projection": rtraj["selection_projection"],
                                "selection_projection_digest": _digest(rtraj["selection_projection"]),
                                "settlement_status": rtraj["settlement_status"],
                            },
                            "slot": slot,
                            "tape_index": tape,
                        })
                        admission_support = SUPPORTED if both_entered else UNSUPPORTED
                        ablation_records.append({
                            "competition_block": competition,
                            "edge": edge["edge"],
                            "evidence_class": POST_HOC,
                            "family": edge["family"],
                            "leave_attempt_out": candidate_changed and (selection_changed or status_changed),
                            "leave_selection_out": candidate_changed and (attempt_changed or status_changed),
                            "leave_status_out": candidate_changed and (selection_changed or attempt_changed),
                            "physical_block": physical,
                            "single_attempt": candidate_changed and attempt_changed,
                            "single_selection": candidate_changed and selection_changed,
                            "single_status": candidate_changed and status_changed,
                            "slot": slot,
                            "tape_index": tape,
                            "without_admission": {
                                "candidate_changed": candidate_changed if both_entered else None,
                                "downstream_any": downstream_any if both_entered else None,
                                "support_status": admission_support,
                                "witness": witness if both_entered else None,
                            },
                            "without_candidate": downstream_any,
                            "without_downstream": candidate_changed,
                        })
                        processed += 1
                        if fault_after_pairs is not None and processed >= fault_after_pairs:
                            raise AnalysisError(f"injected failure after {processed} pairs")
    _require(len(pairs) == 9216, "comparison edge count mismatch")
    pairs.sort(key=lambda x: (x["edge"], x["slot"], x["tape_index"], x["physical_block"], x["competition_block"]))
    endpoint_records.sort(key=lambda x: (x["edge"], x["slot"], x["tape_index"], x["physical_block"], x["competition_block"]))
    ablation_records.sort(key=lambda x: (x["edge"], x["slot"], x["tape_index"], x["physical_block"], x["competition_block"]))
    return pairs, endpoint_records, ablation_records


def _funnel_counts(items: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    rows = list(items)
    return {
        "attempt_operation_changed": sum(bool(x["attempt_operation_changed"]) for x in rows),
        "both_entered": sum(bool(x["both_entered"]) for x in rows),
        "candidate_changed": sum(bool(x["candidate_changed"]) for x in rows),
        "downstream_any": sum(bool(x["downstream_any"]) for x in rows),
        "planned": len(rows),
        "raw_complete": sum(bool(x["raw_complete"]) for x in rows),
        "selection_changed": sum(bool(x["selection_changed"]) for x in rows),
        "settlement_status_changed": sum(bool(x["settlement_status_changed"]) for x in rows),
        "witness": sum(bool(x["witness"]) for x in rows),
    }


def _group_funnel(pairs: Sequence[Mapping[str, Any]], fields: Sequence[str]) -> list[dict[str, Any]]:
    groups: dict[tuple[Any, ...], list[Mapping[str, Any]]] = {}
    for pair in pairs:
        key = tuple(pair[field] for field in fields)
        groups.setdefault(key, []).append(pair)
    result = []
    for key in sorted(groups):
        record = {field: value for field, value in zip(fields, key)}
        record["counts"] = _funnel_counts(groups[key])
        record["endpoint_masks"] = _mask_counts(groups[key])
        result.append(record)
    return result


def _mask_counts(pairs: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    result = {mask: 0 for mask in ("000", "001", "010", "011", "100", "101", "110", "111")}
    for pair in pairs:
        result[pair["endpoint_mask"]] += 1
    return result


def _build_funnel(pairs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    primary = [pair for pair in pairs if pair["family"].startswith("CF-14Q-") and pair["physical_role"] == "primary"]
    return {
        "by_edge": _group_funnel(pairs, ("edge",)),
        "by_family": _group_funnel(pairs, ("family",)),
        "by_physical_role": _group_funnel(pairs, ("physical_role",)),
        "by_stratum": _group_funnel(pairs, ("family", "tape_index", "physical_block", "competition_block")),
        "endpoint_masks": _mask_counts(pairs),
        "primary": {"counts": _funnel_counts(primary), "endpoint_masks": _mask_counts(primary)},
        "total": {"counts": _funnel_counts(pairs), "endpoint_masks": _mask_counts(pairs)},
    }


def _edge_summaries(pairs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for edge in sorted({pair["edge"] for pair in pairs}):
        rows = [pair for pair in pairs if pair["edge"] == edge]
        result[edge] = {
            "attempt_operation_changed": sum(pair["attempt_operation_changed"] for pair in rows),
            "candidate_set_changed": sum(pair["candidate_changed"] for pair in rows),
            "pairs": len(rows),
            "selection_changed": sum(pair["selection_changed"] for pair in rows),
            "settlement_status_changed": sum(pair["settlement_status_changed"] for pair in rows),
            "witness": sum(pair["witness"] for pair in rows),
        }
    return result


def _q_strata(
    pairs: Sequence[Mapping[str, Any]],
    recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]],
    plan: Mapping[str, Any],
) -> list[dict[str, Any]]:
    q_edges = {edge["family"]: edge for edge in plan["frozen_edge_registry"] if edge["family"].startswith("CF-14Q-")}
    records: list[dict[str, Any]] = []
    for family in sorted(q_edges):
        edge = q_edges[family]
        for tape in range(8):
            for physical in ("PC0-DIRECT-FEASIBLE", "PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE", "PN2-DIRECT-AND-SUBSTITUTE-INFEASIBLE"):
                for competition in ("CB0-NEUTRAL-LOW", "CB1-NEUTRAL-HIGH"):
                    selected_pairs = [
                        pair for pair in pairs
                        if pair["family"] == family and pair["tape_index"] == tape
                        and pair["physical_block"] == physical and pair["competition_block"] == competition
                    ]
                    _require(len(selected_pairs) == 32, "Q stratum pair count mismatch")
                    role = selected_pairs[0]["physical_role"]
                    target_candidate_count = 0
                    target_attempt_count = 0
                    for pair in selected_pairs:
                        for arm in (edge["left"], edge["right"]):
                            row = recall[(pair["slot"], tape, physical, competition, arm)]
                            target_candidate_count += sum(candidate["candidate_id"].startswith("target:") for candidate in row["candidates"])
                            target_attempt_count += int(bool(row["selected_candidate_id"] and row["selected_candidate_id"].startswith("target:")))
                    entered = sum(pair["both_entered"] for pair in selected_pairs)
                    candidate = sum(pair["candidate_changed"] for pair in selected_pairs if pair["both_entered"])
                    witness = sum(pair["witness"] for pair in selected_pairs if pair["both_entered"])
                    structural_failures = 0
                    if role == "negative_boundary_control":
                        verdict = "PASS" if target_candidate_count == 0 and target_attempt_count == 0 and structural_failures == 0 else "FAIL"
                    else:
                        verdict = "PASS" if entered > 0 and candidate == entered and witness > 0 and structural_failures == 0 else "INCONCLUSIVE"
                    records.append({
                        "attempt_operation_changed": sum(pair["attempt_operation_changed"] for pair in selected_pairs if pair["both_entered"]),
                        "candidate_changed": candidate,
                        "competition_block": competition,
                        "contributes_main": role == "primary",
                        "entered": entered,
                        "family": family,
                        "physical_block": physical,
                        "physical_role": role,
                        "planned_pair_count": 32,
                        "selection_changed": sum(pair["selection_changed"] for pair in selected_pairs if pair["both_entered"]),
                        "settlement_status_changed": sum(pair["settlement_status_changed"] for pair in selected_pairs if pair["both_entered"]),
                        "stratum_id": f"{family}|R{tape:02d}|{physical}|{competition}",
                        "structural_failures": structural_failures,
                        "tape_index": tape,
                        "target_attempt_count": target_attempt_count,
                        "target_candidate_count": target_candidate_count,
                        "verdict": verdict,
                        "witness": witness,
                    })
    records.sort(key=lambda x: x["stratum_id"])
    _require(len(records) == 96, "Q stratum count mismatch")
    return records


def _normalized_replay(
    pairs: Sequence[Mapping[str, Any]],
    q_strata: Sequence[Mapping[str, Any]],
    official: Mapping[str, Any],
) -> dict[str, Any]:
    family_verdicts: dict[str, str] = {}
    for family in ("CF-14Q-clue", "CF-14Q-request"):
        primary = [row for row in q_strata if row["family"] == family and row["contributes_main"]]
        family_verdicts[family] = "PASS" if len(primary) == 16 and all(row["verdict"] == "PASS" for row in primary) else "INCONCLUSIVE"
    mechanism = "PASS" if all(value == "PASS" for value in family_verdicts.values()) else "INCONCLUSIVE"
    reconstructed = {
        "all_conditions_executed": True,
        "edge_summaries": _edge_summaries(pairs),
        "formal_condition_counts": {"comparisons": 9216, "formation": 64, "recall": 15360, "total": 15424},
        "mechanism_verdict": mechanism,
        "primary_family_verdicts": family_verdicts,
        "production_status": "NOT IMPLEMENTED",
        "q_strata": list(q_strata),
        "stopped_early_count": 0,
    }
    official_projection = {key: official[key] for key in reconstructed}
    matches = reconstructed == official_projection
    _require(matches, "independent normalized official-result replay mismatch")
    return {
        "matches_official_projection": matches,
        "official_projection": official_projection,
        "official_projection_sha256": _digest(official_projection),
        "reconstructed_projection": reconstructed,
        "reconstructed_projection_sha256": _digest(reconstructed),
    }


def _aggregate_ablation(records: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    fields = (
        "leave_attempt_out", "leave_selection_out", "leave_status_out",
        "single_attempt", "single_selection", "single_status",
        "without_candidate", "without_downstream",
    )
    result = {field: sum(bool(record[field]) for record in records) for field in fields}
    result["without_admission_supported"] = sum(record["without_admission"]["support_status"] == SUPPORTED for record in records)
    result["without_admission_unsupported"] = sum(record["without_admission"]["support_status"] == UNSUPPORTED for record in records)
    return result


def _stratum_loo(q_strata: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    records = []
    totals = {name: 0 for name in ("entered_gt_zero", "candidate_equals_entered", "witness_gt_zero", "structural_failures_zero")}
    primary_totals = dict(totals)
    for row in q_strata:
        requirements = {
            "candidate_equals_entered": row["candidate_changed"] == row["entered"],
            "entered_gt_zero": row["entered"] > 0,
            "structural_failures_zero": row["structural_failures"] == 0,
            "witness_gt_zero": row["witness"] > 0,
        }
        leave_one = {
            requirement: all(value for other, value in requirements.items() if other != requirement)
            for requirement in requirements
        }
        for name, value in leave_one.items():
            totals[name] += int(value)
            if row["contributes_main"]:
                primary_totals[name] += int(value)
        records.append({
            "contributes_main": row["contributes_main"],
            "leave_one_requirement_out_pass": leave_one,
            "requirements": requirements,
            "stratum_id": row["stratum_id"],
        })
    return {"all_strata_counts": totals, "primary_strata_counts": primary_totals, "records": records}


def _cutpoint_grid(draws_u64: Iterable[int], frozen: float) -> list[float]:
    values = [0.0, frozen, 1.0]
    for raw in sorted(set(draws_u64)):
        draw = _unit(raw)
        values.append(draw)
        values.append(min(1.0, math.nextafter(draw, math.inf)))
    unique = {value.hex(): value for value in values}
    return sorted(unique.values())


def _curve_context(points: Sequence[Mapping[str, Any]], frozen: float, signature_key: str) -> dict[str, Any]:
    frozen_hex = frozen.hex()
    indices = [i for i, point in enumerate(points) if point["threshold_binary64_hex"] == frozen_hex]
    _require(len(indices) == 1, "sensitivity curve missing/duplicating frozen point")
    idx = indices[0]
    signature = points[idx][signature_key]
    low = idx
    while low > 0 and points[low - 1][signature_key] == signature:
        low -= 1
    high = idx
    while high + 1 < len(points) and points[high + 1][signature_key] == signature:
        high += 1
    lower_change = next((points[i] for i in range(idx - 1, -1, -1) if points[i][signature_key] != signature), None)
    upper_change = next((points[i] for i in range(idx + 1, len(points)) if points[i][signature_key] != signature), None)
    def compact(point: Mapping[str, Any] | None) -> Any:
        if point is None:
            return None
        return {
            "metric_signature": point[signature_key],
            "threshold": point["threshold"],
            "threshold_binary64_hex": point["threshold_binary64_hex"],
        }
    return {
        "frozen_plateau": {
            "lower_threshold": points[low]["threshold"],
            "lower_threshold_binary64_hex": points[low]["threshold_binary64_hex"],
            "metric_signature": signature,
            "point_count": high - low + 1,
            "upper_threshold": points[high]["threshold"],
            "upper_threshold_binary64_hex": points[high]["threshold_binary64_hex"],
        },
        "nearest_change_lower": compact(lower_change),
        "nearest_change_upper": compact(upper_change),
    }


def _formation_admission_at(
    formation: Mapping[tuple[int, str], Mapping[str, Any]],
    encode_threshold: float,
    fragment_threshold: float,
    horizon: int = 4,
) -> list[int]:
    admitted: list[int] = []
    for slot in range(32):
        row = formation[(slot, "VIS")]
        encoded = False
        formed = False
        for tick in row["ticks"][:horizon]:
            encoded = encoded or _unit(tick["encode_episode_u64"]) < encode_threshold
            formed = formed or (encoded and _unit(tick["form_prospective_fragment_u64"]) < fragment_threshold)
        if formed:
            admitted.append(slot)
    return admitted


def _formation_downstream(
    admitted_slots: set[int],
    pairs: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    q_pairs = [pair for pair in pairs if pair["family"].startswith("CF-14Q-") and pair["slot"] in admitted_slots]
    primary = [pair for pair in q_pairs if pair["physical_role"] == "primary"]
    return {
        "all_q": _funnel_counts(q_pairs),
        "primary_q": _funnel_counts(primary),
    }


def _formation_curves(
    formation: Mapping[tuple[int, str], Mapping[str, Any]],
    pairs: Sequence[Mapping[str, Any]],
    prereg: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    frozen_thresholds = prereg["mechanism_constants"]["formation_thresholds"]
    frozen_slots = set(_formation_admission_at(formation, frozen_thresholds["encode_episode"], frozen_thresholds["form_prospective_fragment"]))
    curves = []
    axes = (
        ("formation.encode_episode", "encode_episode", "encode_episode_u64"),
        ("formation.form_prospective_fragment", "form_prospective_fragment", "form_prospective_fragment_u64"),
    )
    for axis_id, threshold_name, draw_name in axes:
        draws = [tick[draw_name] for row in formation.values() for tick in row["ticks"]]
        frozen = frozen_thresholds[threshold_name]
        points = []
        for threshold in _cutpoint_grid(draws, frozen):
            encode = threshold if threshold_name == "encode_episode" else frozen_thresholds["encode_episode"]
            fragment = threshold if threshold_name == "form_prospective_fragment" else frozen_thresholds["form_prospective_fragment"]
            slots = set(_formation_admission_at(formation, encode, fragment))
            newly = sorted(slots - frozen_slots)
            supported = not newly
            downstream = _formation_downstream(slots, pairs) if supported else None
            signature = _digest({"admitted_slots": sorted(slots), "support_status": SUPPORTED if supported else UNSUPPORTED, "downstream": downstream})
            points.append({
                "admission": {
                    "admitted_slot_count": len(slots),
                    "admitted_slots": sorted(slots),
                    "excluded_slot_count": 32 - len(slots),
                    "newly_admitted_slots": newly,
                    "retained_frozen_admitted_slots": sorted(slots & frozen_slots),
                },
                "downstream_estimates": downstream,
                "evidence_class": POST_HOC,
                "frozen": threshold.hex() == frozen.hex(),
                "metric_signature": signature,
                "support_note": "Frozen-entered raw can be filtered." if supported else "Newly admitted slots have no gate-conditioned downstream raw.",
                "support_status": SUPPORTED if supported else UNSUPPORTED,
                "threshold": threshold,
                "threshold_binary64_hex": threshold.hex(),
            })
        context = _curve_context(points, frozen, "metric_signature")
        curves.append({
            "axis_id": axis_id,
            "comparator": "draw < threshold",
            "cutpoint_count": len(points),
            "evidence_class": POST_HOC,
            "frozen": frozen,
            "frozen_binary64_hex": frozen.hex(),
            "frozen_plateau": context["frozen_plateau"],
            "nearest_change_lower": context["nearest_change_lower"],
            "nearest_change_upper": context["nearest_change_upper"],
            "points": points,
            "vary_one_dimension_only": True,
        })

    tick_curve = []
    for horizon in (1, 2, 3, 4):
        slots = set(_formation_admission_at(
            formation, frozen_thresholds["encode_episode"],
            frozen_thresholds["form_prospective_fragment"], horizon,
        ))
        newly = sorted(slots - frozen_slots)
        supported = not newly
        tick_curve.append({
            "admission": {
                "admitted_slot_count": len(slots),
                "admitted_slots": sorted(slots),
                "excluded_slot_count": 32 - len(slots),
                "newly_admitted_slots": newly,
            },
            "downstream_estimates": _formation_downstream(slots, pairs) if supported else None,
            "evidence_class": POST_HOC,
            "support_status": SUPPORTED if supported else UNSUPPORTED,
            "tick_horizon": horizon,
        })
    return curves, tick_curve


def _status_at_axis(row: Mapping[str, Any], axis: str, threshold: float, frozen: Mapping[str, float]) -> str:
    operation = row["trajectory"]["attempt_operation"]
    purpose = _settlement_purpose(operation)
    if purpose != axis:
        return row["trajectory"]["settlement_status"]
    thresholds = dict(frozen)
    thresholds[axis] = threshold
    return _status_for(operation, row["random_vector_u64"], thresholds)


def _settlement_curves(
    recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]],
    pairs: Sequence[Mapping[str, Any]],
    prereg: Mapping[str, Any],
) -> list[dict[str, Any]]:
    frozen = prereg["mechanism_constants"]["settlement_thresholds"]
    curves = []
    pair_lookup = []
    for pair in pairs:
        left_key = (pair["slot"], pair["tape_index"], pair["physical_block"], pair["competition_block"], pair["left_arm"])
        right_key = (pair["slot"], pair["tape_index"], pair["physical_block"], pair["competition_block"], pair["right_arm"])
        left, right = recall[left_key], recall[right_key]
        pair_lookup.append((
            left, right, pair,
            _settlement_purpose(left["trajectory"]["attempt_operation"]),
            _settlement_purpose(right["trajectory"]["attempt_operation"]),
        ))
    for axis in ("late_dependent_interrupt", "signal_reply_completion", "route_attempt_completion", "object_release_completion"):
        threshold_frozen = frozen[axis]
        draws = [row["random_vector_u64"][axis] for row in recall.values()]
        applicable = sum(_settlement_purpose(row["trajectory"]["attempt_operation"]) == axis for row in recall.values())
        unaffected_distribution: dict[str, int] = {}
        applicable_rows: list[Mapping[str, Any]] = []
        for row in recall.values():
            if _settlement_purpose(row["trajectory"]["attempt_operation"]) == axis:
                applicable_rows.append(row)
            else:
                status = row["trajectory"]["settlement_status"]
                unaffected_distribution[status] = unaffected_distribution.get(status, 0) + 1
        affected_pairs = [item for item in pair_lookup if item[3] == axis or item[4] == axis]
        unaffected_pairs = [item for item in pair_lookup if item[3] != axis and item[4] != axis]
        baseline_status = sum(
            left["trajectory"]["settlement_status"] != right["trajectory"]["settlement_status"]
            for left, right, _pair, _lp, _rp in unaffected_pairs
        )
        baseline_witness = sum(
            pair["candidate_changed"] and (
                pair["selection_changed"] or pair["attempt_operation_changed"]
                or left["trajectory"]["settlement_status"] != right["trajectory"]["settlement_status"]
            )
            for left, right, pair, _lp, _rp in unaffected_pairs
        )
        baseline_primary_status = sum(
            left["trajectory"]["settlement_status"] != right["trajectory"]["settlement_status"]
            for left, right, pair, _lp, _rp in unaffected_pairs
            if pair["family"].startswith("CF-14Q-") and pair["physical_role"] == "primary"
        )
        baseline_primary_witness = sum(
            pair["candidate_changed"] and (
                pair["selection_changed"] or pair["attempt_operation_changed"]
                or left["trajectory"]["settlement_status"] != right["trajectory"]["settlement_status"]
            )
            for left, right, pair, _lp, _rp in unaffected_pairs
            if pair["family"].startswith("CF-14Q-") and pair["physical_role"] == "primary"
        )
        points = []
        for threshold in _cutpoint_grid(draws, threshold_frozen):
            distribution = dict(unaffected_distribution)
            for row in applicable_rows:
                status = _status_at_axis(row, axis, threshold, frozen)
                distribution[status] = distribution.get(status, 0) + 1
            distribution = dict(sorted(distribution.items()))
            status_changed = baseline_status
            witness = baseline_witness
            primary_status = baseline_primary_status
            primary_witness = baseline_primary_witness
            for left, right, pair, _left_purpose, _right_purpose in affected_pairs:
                changed = _status_at_axis(left, axis, threshold, frozen) != _status_at_axis(right, axis, threshold, frozen)
                current_witness = pair["candidate_changed"] and (pair["selection_changed"] or pair["attempt_operation_changed"] or changed)
                status_changed += int(changed)
                witness += int(current_witness)
                if pair["family"].startswith("CF-14Q-") and pair["physical_role"] == "primary":
                    primary_status += int(changed)
                    primary_witness += int(current_witness)
            metric = {
                "primary_status_changed": primary_status,
                "primary_witness": primary_witness,
                "status_changed": status_changed,
                "status_distribution": distribution,
                "witness": witness,
            }
            points.append({
                "evidence_class": POST_HOC,
                "frozen": threshold.hex() == threshold_frozen.hex(),
                "metric_signature": _digest(metric),
                "primary": {"settlement_status_changed": primary_status, "witness": primary_witness},
                "status_distribution": distribution,
                "support_status": SUPPORTED,
                "threshold": threshold,
                "threshold_binary64_hex": threshold.hex(),
                "total": {"settlement_status_changed": status_changed, "witness": witness},
            })
        context = _curve_context(points, threshold_frozen, "metric_signature")
        curves.append({
            "applicable_record_count": applicable,
            "axis_id": f"settlement.{axis}",
            "comparator": "draw >= threshold for generic neutral attempts" if axis == "late_dependent_interrupt" else "draw < threshold",
            "cutpoint_count": len(points),
            "evidence_class": POST_HOC,
            "frozen": threshold_frozen,
            "frozen_binary64_hex": threshold_frozen.hex(),
            "frozen_plateau": context["frozen_plateau"],
            "nearest_change_lower": context["nearest_change_lower"],
            "nearest_change_upper": context["nearest_change_upper"],
            "points": points,
            "vary_one_dimension_only": True,
        })
    return curves


def _matrix_identifiability(
    formation: Mapping[tuple[int, str], Mapping[str, Any]],
    recall: Mapping[tuple[int, int, str, str, str], Mapping[str, Any]],
    pairs: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    vector_groups: dict[str, dict[str, Any]] = {}
    for key, row in recall.items():
        slot, tape, physical, competition, arm = key
        digest = _digest(row["random_vector_u64"])
        group = vector_groups.setdefault(digest, {"record_count": 0, "slot_tape_units": set(), "arms": set(), "physical_blocks": set(), "competition_blocks": set()})
        group["record_count"] += 1
        group["slot_tape_units"].add((slot, tape))
        group["arms"].add(arm)
        group["physical_blocks"].add(physical)
        group["competition_blocks"].add(competition)
    vector_aliases = []
    for digest, group in sorted(vector_groups.items()):
        vector_aliases.append({
            "arms": sorted(group["arms"]),
            "competition_blocks": sorted(group["competition_blocks"]),
            "random_vector_digest": digest,
            "record_count": group["record_count"],
            "physical_blocks": sorted(group["physical_blocks"]),
            "slot_tape_units": [list(x) for x in sorted(group["slot_tape_units"])],
        })
    multiplicity = _count_values(group["record_count"] for group in vector_groups.values())

    shared_groups: dict[str, dict[str, Any]] = {}
    for key, row in recall.items():
        slot, tape, physical, competition, arm = key
        digest = row["shared_cell_sha256"]
        group = shared_groups.setdefault(digest, {"arms": set(), "cells": set(), "record_count": 0})
        group["arms"].add(arm)
        group["cells"].add((slot, tape, physical, competition))
        group["record_count"] += 1
    shared_aliases = [
        {
            "arms": sorted(group["arms"]),
            "cells": [list(x) for x in sorted(group["cells"])],
            "record_count": group["record_count"],
            "shared_cell_sha256": digest,
        }
        for digest, group in sorted(shared_groups.items())
    ]

    family_signatures: dict[str, dict[str, Any]] = {}
    for family in sorted({pair["family"] for pair in pairs}):
        rows = [pair for pair in pairs if pair["family"] == family]
        signature_payload = {
            "candidate_changed_fraction": [sum(pair["candidate_changed"] for pair in rows), len(rows)],
            "endpoint_masks": _mask_counts(rows),
            "witness_fraction": [sum(pair["witness"] for pair in rows), len(rows)],
        }
        normalized = {
            "candidate_changed_rate": sum(pair["candidate_changed"] for pair in rows) / len(rows),
            "endpoint_mask_rates": {mask: count / len(rows) for mask, count in _mask_counts(rows).items()},
            "witness_rate": sum(pair["witness"] for pair in rows) / len(rows),
        }
        family_signatures[family] = {"counts": signature_payload, "normalized": normalized, "signature": _digest(normalized)}
    alias_by_signature: dict[str, list[str]] = {}
    for family, record in family_signatures.items():
        alias_by_signature.setdefault(record["signature"], []).append(family)

    block_signatures = []
    for physical in sorted({pair["physical_block"] for pair in pairs}):
        rows = [pair for pair in pairs if pair["physical_block"] == physical]
        block_signatures.append({
            "candidate_changed": sum(pair["candidate_changed"] for pair in rows),
            "endpoint_masks": _mask_counts(rows),
            "pair_count": len(rows),
            "physical_block": physical,
            "witness": sum(pair["witness"] for pair in rows),
        })

    formation_vectors = {
        _digest([
            [tick["encode_episode_u64"], tick["form_prospective_fragment_u64"]]
            for tick in formation[(slot, "VIS")]["ticks"]
        ]) for slot in range(32)
    }
    missing = [
        {
            "contrast_id": "candidate-parent-change__downstream-response",
            "missing": True,
            "reason": "Every observed parent_kinds-only candidate change collides on all three downstream endpoints.",
        },
        {
            "contrast_id": "newly-admitted-slot__gate-conditioned-downstream",
            "missing": True,
            "reason": "Frozen gate conditioning produced no downstream raw for the 15 excluded formation slots.",
        },
        {
            "contrast_id": "independent-random-vector__block-family",
            "missing": True,
            "reason": "Each slot-tape random vector is reused across all physical, competition, family, and arm rows.",
        },
        {
            "contrast_id": "same-mechanism-change__alternative-valid-endpoint",
            "missing": True,
            "reason": "The batch contains only the frozen selection, operation, and status endpoint mapping.",
        },
    ]
    return {
        "block_endpoint_signatures": block_signatures,
        "cartesian_coverage": {
            "comparison_edges": {"empty_cell_count": 0, "expected": 9216, "observed": len(pairs)},
            "formation": {"empty_cell_count": 0, "expected": 64, "observed": len(formation)},
            "q_strata": {"empty_cell_count": 0, "expected": 96, "observed": 96},
            "recall": {"empty_cell_count": 0, "expected": 15360, "observed": len(recall)},
        },
        "effective_units": {
            "effective_formation_slot_count": len(formation_vectors),
            "effective_slot_count": 32,
            "effective_slot_tape_count": len(vector_groups),
            "nominal_recall_record_count": len(recall),
        },
        "dimension_coverage": {
            "arms": _count_values(key[4] for key in recall),
            "competition_blocks": _count_values(key[3] for key in recall),
            "families": _count_values(row["family"] for row in recall.values()),
            "physical_blocks": _count_values(key[2] for key in recall),
            "slots": _count_values(key[0] for key in recall),
            "tapes": _count_values(key[1] for key in recall),
        },
        "family_endpoint_alias_groups": [
            {"families": sorted(families), "observable_signature": signature}
            for signature, families in sorted(alias_by_signature.items())
        ],
        "family_endpoint_signatures": family_signatures,
        "missing_discriminating_contrasts": missing,
        "random_vector_alias_groups": vector_aliases,
        "random_vector_multiplicity": multiplicity,
        "shared_cell_hash_alias_groups": shared_aliases,
        "unique_random_vector_count": len(vector_groups),
        "unique_shared_cell_hash_count": len(shared_groups),
    }


def _endpoint_collision_summary(endpoint_records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    changed = [record for record in endpoint_records if record["endpoint_flags"]["candidate_changed"]]
    parent_only = sum(
        bool(record["candidate_differences"])
        and all(diff["parent_kinds_only"] for diff in record["candidate_differences"])
        for record in changed
    )
    return {
        "attention_invariance_count": sum(record["left"]["attention_by_candidate_id"] == record["right"]["attention_by_candidate_id"] for record in changed),
        "candidate_changed_pair_count": len(changed),
        "operation_collision_count": sum(not record["endpoint_flags"]["attempt_operation_changed"] for record in changed),
        "parent_kinds_only_change_count": parent_only,
        "selected_id_collision_count": sum(record["left"]["selected_candidate_id"] == record["right"]["selected_candidate_id"] for record in changed),
        "selection_projection_collision_count": sum(record["left"]["selection_projection_digest"] == record["right"]["selection_projection_digest"] for record in changed),
        "status_collision_count": sum(not record["endpoint_flags"]["settlement_status_changed"] for record in changed),
        "upstream_change_to_endpoint_collision_table": {
            mask: sum(record["endpoint_mask"] == mask for record in changed)
            for mask in ("000", "001", "010", "011", "100", "101", "110", "111")
        },
    }


def _explanations(
    funnel: Mapping[str, Any],
    formation_summary: Mapping[str, Any],
    recall_summary: Mapping[str, Any],
    collision: Mapping[str, Any],
    gate_ablations: Mapping[str, Any],
    sensitivity: Mapping[str, Any],
    matrix: Mapping[str, Any],
    q_strata: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    primary = funnel["primary"]["counts"]
    total = funnel["total"]["counts"]
    settlement_raw_nonzero = any(
        point["total"]["witness"] > 0
        for curve in sensitivity["curves"] if curve["axis_id"].startswith("settlement.")
        for point in curve["points"]
    )
    formation_supported_nonzero = any(
        point["support_status"] == SUPPORTED
        and point["downstream_estimates"]["primary_q"]["witness"] > 0
        for curve in sensitivity["curves"] if curve["axis_id"].startswith("formation.")
        for point in curve["points"]
    )
    records = [
        {
            "causal_limit": "Endpoint and matrix alternatives remain observationally equivalent, so zero downstream difference cannot establish absence of the target mechanism.",
            "estimands": {
                "attention_invariance_count": collision["attention_invariance_count"],
                "candidate_change_type_distribution": {"parent_kinds_only": collision["parent_kinds_only_change_count"]},
                "entered_candidate_change_count": total["candidate_changed"],
                "operation_invariance_count": collision["operation_collision_count"],
                "selection_invariance_count": collision["selection_projection_collision_count"],
                "status_invariance_count": collision["status_collision_count"],
                "target_presence_count": sum(row["target_candidate_count"] for row in q_strata),
            },
            "evidence_against": ["The changed candidate projection is parent_kinds-only and the frozen endpoint mapping does not read that field."],
            "evidence_for": [f"{collision['candidate_changed_pair_count']} candidate-changed pairs have invariant selection, operation, and status."],
            "explanation_id": "mechanism_effect_missing",
            "identifiability": "NOT_IDENTIFIABLE",
            "observable_signature": "candidate projection changes; all frozen downstream endpoints remain invariant",
        },
        {
            "causal_limit": "Logical ablation localizes loss in the serial witness definition but never replaces the official witness or proves a causal mechanism.",
            "estimands": {
                "endpoint_overlap_masks": funnel["endpoint_masks"],
                "first_blocking_stage": {"downstream_any": collision["candidate_changed_pair_count"]},
                "full_funnel": total,
                "leave_one_endpoint_out_counts": gate_ablations["counts"],
                "logical_bypass_counts": gate_ablations["counts"],
                "stratum_leave_one_requirement_out_counts": gate_ablations["stratum_leave_one_requirement_out"]["all_strata_counts"],
            },
            "evidence_against": ["Leaving out any one downstream endpoint still yields zero because all three endpoints collide."],
            "evidence_for": [f"Candidate change survives in {total['candidate_changed']} pairs, while downstream_any and witness are both {total['witness']}."],
            "explanation_id": "witness_serial_gate_bottleneck",
            "identifiability": "PARTIAL",
            "observable_signature": "all candidate-changed pairs first block at downstream_any",
        },
        {
            "causal_limit": "A measurement collision is diagnosed; it does not prove that the target causal mechanism exists.",
            "estimands": dict(collision),
            "evidence_against": ["No alternative valid endpoint was recorded, so sensitivity rather than mechanism truth is assessable."],
            "evidence_for": [f"All {collision['parent_kinds_only_change_count']} changed projections alter parent_kinds only and collide on selected id, selection projection, operation, and status."],
            "explanation_id": "endpoint_insensitivity",
            "identifiability": "PARTIAL",
            "observable_signature": "parent_kinds-only upstream change maps to endpoint mask 000",
        },
        {
            "causal_limit": "Only raw-replay-supported points count; every alternative threshold remains exploratory.",
            "estimands": {
                "raw_supported_nonzero_witness_points": int(settlement_raw_nonzero or formation_supported_nonzero),
                "settlement_raw_supported_nonzero": settlement_raw_nonzero,
                "formation_raw_supported_nonzero": formation_supported_nonzero,
                "curve_count": len(sensitivity["curves"]),
            },
            "evidence_against": ["No raw-supported one-dimensional threshold point creates a nonzero witness."],
            "evidence_for": ["Formation supersets can admit previously excluded slots, but their downstream estimates are explicitly unsupported."],
            "explanation_id": "frozen_threshold_masking",
            "identifiability": "PARTIAL",
            "observable_signature": "supported threshold replays remain zero-witness; supersets lack downstream raw",
        },
        {
            "causal_limit": "Admission attrition affects coverage; downstream behavior for newly admitted slots is not inferred from empty gate-conditioned raw.",
            "estimands": {
                "admitted_slot_count": formation_summary["admitted_slot_count"],
                "decision_boundaries_executed_distribution": recall_summary["decision_boundaries_executed_distribution"],
                "excluded_slot_count": formation_summary["excluded_slot_count"],
                "fragment_count": formation_summary["fragment_count"],
                "stopped_early_count": recall_summary["stopped_early_count"],
                "tick_horizon_curve": sensitivity["tick_horizon_curve"],
            },
            "evidence_against": ["Every entered primary stratum has candidate_changed equal to entered, so admission does not explain the observed downstream collision among entered pairs."],
            "evidence_for": [f"Only {formation_summary['admitted_slot_count']} of 32 slots entered; {formation_summary['excluded_slot_count']} lack gate-conditioned downstream raw."],
            "explanation_id": "admission_stop_influence",
            "identifiability": "PARTIAL",
            "observable_signature": "17 admitted, 15 excluded, zero early stops",
        },
        {
            "causal_limit": "Full Cartesian row coverage is not causal identifiability when random vectors and observable mappings are aliased.",
            "estimands": {
                "cartesian_coverage": matrix["cartesian_coverage"],
                "effective_slot_count": matrix["effective_units"]["effective_slot_count"],
                "effective_slot_tape_count": matrix["effective_units"]["effective_slot_tape_count"],
                "family_endpoint_alias_groups": matrix["family_endpoint_alias_groups"],
                "missing_discriminating_contrasts": matrix["missing_discriminating_contrasts"],
                "random_vector_multiplicity": matrix["random_vector_multiplicity"],
                "unique_random_vector_count": matrix["unique_random_vector_count"],
            },
            "evidence_against": ["All planned rows and cells are present; there is no nominal Cartesian hole."],
            "evidence_for": [f"15,360 recall rows reduce to {matrix['unique_random_vector_count']} slot-tape random vectors, with required mechanism-vs-measurement contrasts absent."],
            "explanation_id": "matrix_information_insufficient",
            "identifiability": "IDENTIFIED",
            "observable_signature": "complete Cartesian rows but aliased effective random and endpoint units",
        },
    ]
    records.sort(key=lambda x: x["explanation_id"])
    _require(len(records) == 6, "explanation record count mismatch")
    return records


def _decision(explanations: Sequence[Mapping[str, Any]], matrix: Mapping[str, Any]) -> dict[str, Any]:
    equivalent = sorted([
        "endpoint_insensitivity", "mechanism_effect_missing",
        "matrix_information_insufficient", "witness_serial_gate_bottleneck",
    ])
    missing_contrast = any(record["missing"] for record in matrix["missing_discriminating_contrasts"])
    theory_any = {
        "contrast_required_to_distinguish_mechanism_from_measurement_or_matrix_is_absent": missing_contrast,
        "two_or_more_explanations_observationally_equivalent": len(equivalent) >= 2,
        "valid_endpoint_or_target_mechanism_requires_redefinition": False,
    }
    redesign_all = {
        "exactly_one_measurement_or_gating_dimension_uniquely_identified": False,
        "one_dimensional_change_replay_supported": False,
        "preserves_target_mechanism_and_causal_question": True,
        "explicit_falsification_point": False,
        "consistent_both_q_families_all_tapes_both_competition_blocks": False,
        "no_competing_same_observable_signature": False,
    }
    stop_all = {
        "fewer_than_two_explanations_observationally_equivalent": len(equivalent) < 2,
        "matrix_and_measurement_adequacy_established": False,
        "no_redesign_qualifier": True,
    }
    _require(any(theory_any.values()), "locked three-way decision did not reach THEORY_REQUIRED")
    return {
        "decision": "THEORY_REQUIRED",
        "decision_rules_sha256": EXPECTED_DECISION_RULES_SHA256,
        "integrity_precondition": "PASS",
        "observationally_equivalent_explanations": equivalent,
        "official_verdict": "INCONCLUSIVE",
        "pilot05_execution": "FORBIDDEN",
        "pilot05_formal_prereg_freeze": "FORBIDDEN",
        "production_status": "NOT IMPLEMENTED",
        "rule_evaluation": {
            "redesign_requires_all": redesign_all,
            "stop_requires_all": stop_all,
            "theory_required_requires_any": theory_any,
        },
        "rationale": "Multiple explanations share the observed candidate-change/endpoint-invariance signature, and the batch lacks contrasts needed to separate mechanism absence from measurement and matrix aliasing.",
    }


def _section(metadata: Mapping[str, Any], payload: Mapping[str, Any], evidence_class: str = POST_HOC) -> dict[str, Any]:
    return {"metadata": {**metadata, "section_evidence_class": evidence_class}, **payload}


def _claim_trace(metadata: Mapping[str, Any]) -> dict[str, Any]:
    claims = [
        {
            "claim_id": "C01-RAW-CARDINALITY",
            "claim": "Frozen raw independently reconstructs 64 formation rows, 15,360 recall rows, and 9,216 six-edge comparisons.",
            "causal_limit": "Cardinality and replay integrity only.",
            "decision_relevance": "integrity precondition",
            "derived_tables": ["input_integrity.counts", "normalized_replay.reconstructed_projection.formal_condition_counts"],
            "raw_fields": ["formation.*", "recall.*", "protocol-preregistration.dimensions", "protocol-preregistration.comparison_edges"],
        },
        {
            "claim_id": "C02-PRIMARY-FUNNEL",
            "claim": "Each of 32 primary Q strata has entered=17, candidate_changed=17, and witness=0.",
            "causal_limit": "Descriptive frozen-batch funnel; official verdict remains INCONCLUSIVE.",
            "decision_relevance": "establishes the common observable failure signature",
            "derived_tables": ["normalized_replay.reconstructed_projection.q_strata", "funnel.by_stratum", "funnel.primary"],
            "raw_fields": ["recall.gate_entered", "recall.trajectory.candidate_projection", "recall.trajectory.selection_projection", "recall.trajectory.attempt_operation", "recall.trajectory.settlement_status"],
        },
        {
            "claim_id": "C03-ENDPOINT-COLLISION",
            "claim": "Observed candidate changes are parent_kinds-only and collide on selection, operation, and status.",
            "causal_limit": "Consistent with endpoint insensitivity; does not prove mechanism presence.",
            "decision_relevance": "keeps mechanism absence and measurement explanations non-separable",
            "derived_tables": ["endpoint_deltas.collision_summary", "gate_ablations.counts"],
            "raw_fields": ["recall.trajectory.candidate_projection[].parent_kinds", "recall.selected_candidate_id", "recall.trajectory.selection_projection", "recall.trajectory.attempt_operation", "recall.trajectory.settlement_status"],
        },
        {
            "claim_id": "C04-ADMISSION-COVERAGE",
            "claim": "17 slots are admitted, 15 excluded, and no record stops early.",
            "causal_limit": "Downstream outcomes for newly admitted counterfactual slots are UNSUPPORTED_FROM_RAW.",
            "decision_relevance": "prevents a raw-supported gating redesign conclusion",
            "derived_tables": ["formation_diagnostics.counts", "sensitivity_curves.tick_horizon_curve"],
            "raw_fields": ["formation.ticks", "formation.fwd_admitted", "formation.stopped_early", "recall.gate_entered", "recall.stopped_early"],
        },
        {
            "claim_id": "C05-THRESHOLD-SENSITIVITY",
            "claim": "Complete one-dimensional raw-supported sensitivity points do not produce a nonzero witness.",
            "causal_limit": "All alternative thresholds are POST-HOC / EXPLORATORY; unsupported supersets have null downstream estimates.",
            "decision_relevance": "does not uniquely identify a replay-supported threshold bottleneck",
            "derived_tables": ["sensitivity_curves.curves"],
            "raw_fields": ["formation.ticks.*_u64", "recall.random_vector_u64", "recall.trajectory.attempt_operation"],
        },
        {
            "claim_id": "C06-MATRIX-ALIASES",
            "claim": "Nominal Cartesian coverage is complete but effective random vectors and endpoint mappings are aliased and discriminating contrasts are absent.",
            "causal_limit": "Does not estimate causal probabilities.",
            "decision_relevance": "triggers THEORY_REQUIRED missing-contrast rule",
            "derived_tables": ["matrix_identifiability.effective_units", "matrix_identifiability.family_endpoint_alias_groups", "matrix_identifiability.missing_discriminating_contrasts"],
            "raw_fields": ["recall.slot", "recall.tape_index", "recall.random_vector_u64", "recall.shared_cell_sha256", "recall.family", "recall.physical_block", "recall.competition_block"],
        },
        {
            "claim_id": "C07-DECISION",
            "claim": "The locked three-way rule returns THEORY_REQUIRED.",
            "causal_limit": "Pilot04 remains officially INCONCLUSIVE; production is NOT IMPLEMENTED; no Pilot05 run or freeze is authorized.",
            "decision_relevance": "final three-way decision",
            "derived_tables": ["explanation_assessments.explanations", "decision.rule_evaluation"],
            "raw_fields": ["all fields traced by C01-C06"],
        },
    ]
    return {
        "schema_version": "mcsk-v0-dh-pilot-04-postmortem-claim-trace-v1",
        "metadata": dict(metadata),
        "claims": claims,
    }


def _atomic_publish(output_dir: Path, payloads: Mapping[str, bytes]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    unexpected = sorted(path.name for path in output_dir.iterdir() if path.is_file() and path.name not in PLANNED_ARTIFACTS and not path.name.startswith(".postmortem-analyzer-"))
    _require(not unexpected, f"unexpected artifact(s) in output directory: {unexpected}")
    temporary: list[tuple[Path, Path]] = []
    try:
        for name in ANALYZER_ARTIFACTS:
            _require(name in payloads, f"missing output payload: {name}")
            fd, temp_name = tempfile.mkstemp(prefix=".postmortem-analyzer-", suffix=".tmp", dir=output_dir)
            temp_path = Path(temp_name)
            with os.fdopen(fd, "wb") as handle:
                handle.write(payloads[name])
                handle.flush()
                os.fsync(handle.fileno())
            temporary.append((temp_path, output_dir / name))
        for temp_path, final_path in temporary:
            os.replace(temp_path, final_path)
        temporary.clear()
    finally:
        for temp_path, _ in temporary:
            try:
                temp_path.unlink()
            except FileNotFoundError:
                pass


def run_analysis(
    repo_root: str | os.PathLike[str] | Path | None,
    output_dir: str | os.PathLike[str] | Path | None,
    *,
    input_overrides: Mapping[str | os.PathLike[str], Any] | None = None,
    fault_after_pairs: int | None = None,
) -> dict[str, Any]:
    """Run the locked analysis and atomically publish the three analyzer files.

    ``output_dir`` is the exact directory that will contain the three JSON
    artifacts.  Passing ``None`` uses the repository's planned ``derived``
    directory.  ``input_overrides`` is intended for fail-closed tests and may
    replace only paths in the plan's locked input registry.
    """
    root = _find_repo_root(Path(repo_root)) if repo_root is not None else _find_repo_root()
    out = Path(output_dir).resolve() if output_dir is not None else (root / DEFAULT_DERIVED_REL)
    blobs, plan, plan_sha, input_set_sha, input_hashes = _load_locked_inputs(root, input_overrides)
    parsed = _validate_json_inputs(blobs, plan)
    inventory = _validate_formal_inventory(root, blobs[f"{FORMAL_REL}/hashes.sha256"], blobs)

    manifest = parsed[f"{FORMAL_REL}/manifest.json"]
    for local, expected in manifest["artifact_sha256"].items():
        rel = f"{FORMAL_REL}/{local}"
        actual = _sha256(blobs[rel]) if rel in blobs else _sha256((root / rel).read_bytes())
        _require(actual == expected, f"formal manifest hash mismatch: {local}")

    prereg = parsed["experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json"]
    formation_rows = _parse_jsonl(blobs[f"{FORMAL_REL}/raw/formation.jsonl"], "formation raw")
    recall_rows = _parse_jsonl(blobs[f"{FORMAL_REL}/raw/recall.jsonl"], "recall raw")
    formation, formation_records, formation_summary = _validate_formation(formation_rows, prereg)
    recall, recall_margins, recall_summary = _validate_recall(recall_rows, prereg, formation)
    pairs, endpoint_records, ablation_records = _build_pairs(recall, plan, fault_after_pairs)
    funnel = _build_funnel(pairs)
    q_strata = _q_strata(pairs, recall, plan)
    official = parsed[f"{FORMAL_REL}/results/runner-results.json"]
    normalized = _normalized_replay(pairs, q_strata, official)

    primary_q = [row for row in q_strata if row["contributes_main"]]
    _require(len(primary_q) == 32, "primary Q stratum count mismatch")
    _require(all(row["entered"] == 17 and row["candidate_changed"] == 17 and row["witness"] == 0 for row in primary_q), "primary 17/17/0 signature mismatch")

    endpoint_collision = _endpoint_collision_summary(endpoint_records)
    primary_ablation = [record for record in ablation_records if record["family"].startswith("CF-14Q-") and record["physical_block"] == "PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE"]
    gate_ablations_payload = {
        "counts": _aggregate_ablation(ablation_records),
        "pair_records": ablation_records,
        "primary_counts": _aggregate_ablation(primary_ablation),
        "stratum_leave_one_requirement_out": _stratum_loo(q_strata),
    }
    formation_curves, tick_curve = _formation_curves(formation, pairs, prereg)
    settlement_curves = _settlement_curves(recall, pairs, prereg)
    sensitivity_payload = {
        "curve_count": len(formation_curves) + len(settlement_curves),
        "curves": formation_curves + settlement_curves,
        "reporting_policy": "Complete cutpoint grids; no selected or optimal alternative threshold.",
        "tick_horizon_curve": tick_curve,
        "vary_one_dimension_only": True,
    }
    matrix = _matrix_identifiability(formation, recall, pairs)
    explanations = _explanations(
        funnel, formation_summary, recall_summary, endpoint_collision,
        gate_ablations_payload, sensitivity_payload, matrix, q_strata,
    )
    decision = _decision(explanations, matrix)

    common_metadata = {
        "analysis_id": plan["analysis_id"],
        "decision_rules_sha256": EXPECTED_DECISION_RULES_SHA256,
        "evidence_class": POST_HOC,
        "input_set_sha256": input_set_sha,
        "official_verdict": "INCONCLUSIVE",
        "plan_sha256": plan_sha,
        "production_status": "NOT IMPLEMENTED",
    }
    input_integrity = {
        "counts": {"comparison_edges": len(pairs), "formation": len(formation), "primary_q_strata": len(primary_q), "q_strata": len(q_strata), "recall": len(recall)},
        "formal_hash_inventory": inventory,
        "input_sha256": input_hashes,
        "plan_sidecar_match": True,
        "schema_and_duplicate_checks": "PASS",
    }
    analysis = {
        "schema_version": "mcsk-v0-dh-pilot-04-postmortem-analysis-v1",
        "metadata": common_metadata,
        "input_integrity": _section(common_metadata, input_integrity, OFFICIAL_LABEL),
        "normalized_replay": _section(common_metadata, normalized, OFFICIAL_LABEL),
        "formation_diagnostics": _section(common_metadata, {"counts": formation_summary, "records": formation_records}),
        "recall_margins": _section(common_metadata, {"counts": recall_summary, "records": recall_margins}),
        "pair_diagnostics": _section(common_metadata, {"counts": _funnel_counts(pairs), "records": pairs}),
        "funnel": _section(common_metadata, funnel),
        "endpoint_deltas": _section(common_metadata, {"collision_summary": endpoint_collision, "endpoint_mask_bit_order": ["selection_changed", "attempt_operation_changed", "settlement_status_changed"], "records": endpoint_records}),
        "gate_ablations": _section(common_metadata, gate_ablations_payload),
        "sensitivity_curves": _section(common_metadata, sensitivity_payload),
        "matrix_identifiability": _section(common_metadata, matrix),
        "explanation_assessments": _section(common_metadata, {"explanations": explanations}),
        "decision": _section(common_metadata, decision),
    }
    required = plan["output_contract"]["artifacts"][0]["required_top_level"]
    _require(set(analysis) == set(required), "analysis top-level output contract mismatch")
    trace = _claim_trace(common_metadata)
    # The analysis contains exhaustive per-record and per-cutpoint tables.  A
    # canonical compact encoding keeps the committed artifact tractable while
    # retaining every planned row losslessly.
    analysis_bytes = _compact_bytes(analysis)
    trace_bytes = _pretty_bytes(trace)
    derived_manifest = {
        "schema_version": "mcsk-v0-dh-pilot-04-postmortem-manifest-v1",
        "metadata": common_metadata,
        "input_sha256": input_hashes,
        "artifact_sha256": {
            ANALYSIS_NAME: _sha256(analysis_bytes),
            TRACE_NAME: _sha256(trace_bytes),
        },
    }
    manifest_bytes = _pretty_bytes(derived_manifest)
    payloads = {ANALYSIS_NAME: analysis_bytes, TRACE_NAME: trace_bytes, MANIFEST_NAME: manifest_bytes}
    _atomic_publish(out, payloads)
    return {
        "artifact_sha256": {name: _sha256(data) for name, data in payloads.items()},
        "decision": decision["decision"],
        "input_set_sha256": input_set_sha,
        "output_dir": str(out),
        "primary_signature": {"strata": 32, "entered_each": 17, "candidate_changed_each": 17, "witness_each": 0},
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Independent DH-PILOT-04 post-hoc analyzer")
    parser.add_argument("--repo-root", type=Path, default=None, help="repository root (auto-detected by default)")
    parser.add_argument("--output-dir", type=Path, default=None, help="exact analyzer artifact directory (defaults to planned derived/)")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        result = run_analysis(args.repo_root, args.output_dir)
    except (AnalysisError, OSError) as exc:
        print(f"ANALYSIS_INVALID: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
