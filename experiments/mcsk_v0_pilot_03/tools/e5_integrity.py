"""Independent E5 archive/inventory checks shared by the formal tools.

This module deliberately consumes only the already reconstructed ``AuditResult``
surface.  It does not import the simulator or trust producer summary verdicts.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


F_BATCH = "DH-PILOT-03-F"
R_BATCH = "DH-PILOT-03-R"
E4_BATCH = "DH-PILOT-03-E4"
PROTOCOL_BATCH = "DH-PILOT-03-v1"
EXPECTED_F_LOGS = 48
EXPECTED_R_LOGS = 5760
EXPECTED_E4_LOGS = 18

BATCH_SUMMARY_NAMES = (
    "DH-PILOT-03-F-run.json",
    "DH-PILOT-03-R-run.json",
    "E4-NEGATIVE-GATES-run.json",
)
E5_TRANSACTION_MARKER = ".e5-pilot-03.transaction.json"
E5_STAGE_PREFIX = ".e5-pilot-03-"
FREEZE_TRANSACTION_MARKER = ".dh-pilot-03-freeze.transaction.json"
FREEZE_STAGE_PREFIX = ".dh-pilot-03-freeze-"


class E5IntegrityError(RuntimeError):
    """The independently reconstructed archive boundary is incomplete."""


def _reject_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise E5IntegrityError(f"duplicate JSON key in batch summary: {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise E5IntegrityError(f"non-finite JSON value in batch summary: {value!r}")


def _load_strict_json(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raise E5IntegrityError(f"UTF-8 BOM is forbidden: {path}")
        value = json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_reject_duplicate_pairs,
            parse_constant=_reject_constant,
        )
    except E5IntegrityError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise E5IntegrityError(f"cannot read strict batch summary {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise E5IntegrityError(f"batch summary root must be an object: {path}")
    return value


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verdict_counter(values: Sequence[str]) -> dict[str, int]:
    counts = Counter(values)
    return {
        "PASS": counts.get("PASS", 0),
        "FAIL": counts.get("FAIL", 0),
        "INCONCLUSIVE": counts.get("INCONCLUSIVE", 0),
        "NOT ENTERED": counts.get("NOT ENTERED", 0),
    }


def expected_batch_summary_cores(result: Any) -> dict[str, dict[str, Any]]:
    """Rebuild all producer summary semantics without using their counts."""

    formation = result.formation
    expected_f_ids = {
        f"F{slot:02d}-{arm}"
        for slot in range(24)
        for arm in ("VIS", "HID")
    }
    if not isinstance(formation, Mapping) or set(formation) != expected_f_ids:
        raise E5IntegrityError("independent formation matrix is not the exact 48-run matrix")
    eligibility = Counter(str(formation[run_id].get("eligibility")) for run_id in sorted(expected_f_ids))
    unknown_eligibility = set(eligibility) - {"FWD", "MEM", "NONE", "CONTROL_ONLY"}
    if unknown_eligibility:
        raise E5IntegrityError(f"independent formation contains unknown eligibility: {sorted(unknown_eligibility)}")
    f_verdicts: list[str] = []
    for run_id in sorted(expected_f_ids):
        row = formation[run_id]
        if run_id.endswith("-HID"):
            if row.get("eligibility") != "CONTROL_ONLY":
                raise E5IntegrityError(f"HID formation is not CONTROL_ONLY: {run_id}")
            f_verdicts.append("PASS")
        else:
            f_verdicts.append("INCONCLUSIVE" if row.get("eligibility") == "NONE" else "PASS")

    r_logs = list(result.r_logs)
    admissions = result.derived_admission
    if len(r_logs) != EXPECTED_R_LOGS:
        raise E5IntegrityError(f"independent R matrix has {len(r_logs)} rows, expected {EXPECTED_R_LOGS}")
    run_ids = [str(log.get("run_id")) for log in r_logs]
    if len(set(run_ids)) != EXPECTED_R_LOGS or set(admissions) != set(run_ids):
        raise E5IntegrityError("independent R admissions do not cover the exact R run matrix")
    r_verdicts: list[str] = []
    entered_by_family: Counter[str] = Counter()
    for log in r_logs:
        run_id = str(log.get("run_id"))
        if not bool(admissions[run_id]):
            r_verdicts.append("NOT ENTERED")
            continue
        candidates = log.get("candidates")
        if not isinstance(candidates, list):
            raise E5IntegrityError(f"entered R candidates are not an array: {run_id}")
        r_verdicts.append("PASS" if candidates else "INCONCLUSIVE")
        family = log.get("family")
        if not isinstance(family, str) or not family:
            raise E5IntegrityError(f"entered R family is missing: {run_id}")
        entered_by_family[family] += 1

    negative_checks = list(result.negative_checks)
    if len(negative_checks) != EXPECTED_E4_LOGS:
        raise E5IntegrityError(
            f"independent E4 matrix has {len(negative_checks)} rows, expected {EXPECTED_E4_LOGS}"
        )
    e4_ids = [str(row.get("run_id")) for row in negative_checks]
    if len(set(e4_ids)) != EXPECTED_E4_LOGS:
        raise E5IntegrityError("independent E4 run IDs are missing or duplicated")
    rejection_codes: dict[str, str] = {}
    e4_verdicts: list[str] = []
    for row in negative_checks:
        run_id = str(row.get("run_id"))
        code = row.get("expected_code")
        verdict = str(row.get("verdict"))
        if not isinstance(code, str) or not code:
            raise E5IntegrityError(f"independent E4 expected code is missing: {run_id}")
        rejection_codes[run_id] = code
        e4_verdicts.append(verdict)

    return {
        BATCH_SUMMARY_NAMES[0]: {
            "schema_version": 2,
            "batch": F_BATCH,
            "protocol_batch": PROTOCOL_BATCH,
            "entered_logs": EXPECTED_F_LOGS,
            "verdict_counts": _verdict_counter(f_verdicts),
            "eligibility_counts": {
                "FWD": eligibility.get("FWD", 0),
                "MEM": eligibility.get("MEM", 0),
                "NONE": eligibility.get("NONE", 0),
                "CONTROL_ONLY": eligibility.get("CONTROL_ONLY", 0),
            },
            "selection_rule": "all twenty-four SHA-derived slots and both identity projections; full F1-F4; no stopping",
        },
        BATCH_SUMMARY_NAMES[1]: {
            "schema_version": 2,
            "batch": R_BATCH,
            "protocol_batch": PROTOCOL_BATCH,
            "superset_logs": EXPECTED_R_LOGS,
            "verdict_counts_before_pair_audit": _verdict_counter(r_verdicts),
            "entered_by_family": dict(entered_by_family),
            "gating_rule": "complete static superset; absent frozen prerequisite is NOT_ENTERED; no cross-physical-or-competition-block pair",
        },
        BATCH_SUMMARY_NAMES[2]: {
            "schema_version": 2,
            "batch": E4_BATCH,
            "protocol_batch": PROTOCOL_BATCH,
            "logs": EXPECTED_E4_LOGS,
            "verdict_counts": {
                "PASS": e4_verdicts.count("PASS"),
                "FAIL": e4_verdicts.count("FAIL"),
            },
            "rejection_codes": rejection_codes,
        },
    }


def validate_batch_summary_semantics(result: Any, experiment_root: Path) -> dict[str, Any]:
    """Require exact summary fields/counts rebuilt from independent evidence."""

    expected = expected_batch_summary_cores(result)
    evidence: dict[str, Any] = {}
    repo_root = experiment_root.resolve().parents[1]
    for name in BATCH_SUMMARY_NAMES:
        path = (experiment_root / "results" / name).resolve()
        actual = _load_strict_json(path)
        claimed_hashes = actual.pop("raw_log_sha256", None)
        if not isinstance(claimed_hashes, Mapping):
            raise E5IntegrityError(f"batch summary lacks its raw SHA-256 index: {name}")
        if actual != expected[name]:
            differing = sorted(set(actual) ^ set(expected[name]))
            if not differing:
                differing = [
                    key
                    for key in expected[name]
                    if actual.get(key) != expected[name].get(key)
                ]
            raise E5IntegrityError(
                f"batch summary semantics differ from independent reconstruction: {name}: {differing[:5]}"
            )
        digest = _sha256_file(path)
        relative = path.relative_to(repo_root).as_posix()
        recorded = result.batch_summary_hashes.get(relative)
        if recorded != digest:
            raise E5IntegrityError(
                f"independent batch summary hash changed after reconstruction: {name}"
            )
        evidence[name] = {
            "status": "PASS",
            "sha256": digest,
            "raw_log_hashes": len(claimed_hashes),
        }
    return {"status": "PASS", "summary_count": len(evidence), "summaries": evidence}


def require_results_inventory(
    experiment_root: Path,
    artifact_names: Sequence[str],
    *,
    phase: str,
) -> dict[str, Any]:
    """Close the formal results root before and after the E5 transaction."""

    if phase not in {"PRE_E5", "FINAL"}:
        raise E5IntegrityError(f"unknown results inventory phase: {phase}")
    expected = set(BATCH_SUMMARY_NAMES)
    if phase == "FINAL":
        expected.update(str(name) for name in artifact_names)
    results_root = experiment_root / "results"
    if not results_root.is_dir():
        raise E5IntegrityError("formal results directory is missing")
    entries = list(results_root.iterdir())
    actual = {path.name for path in entries}
    if actual != expected:
        raise E5IntegrityError(
            "formal results inventory differs from the exact phase boundary: "
            f"missing={sorted(expected - actual)}, extra={sorted(actual - expected)}"
        )
    non_files = sorted(path.name for path in entries if not path.is_file() or path.is_symlink())
    if non_files:
        raise E5IntegrityError(f"formal results inventory contains non-regular entries: {non_files}")
    return {
        "status": "PASS",
        "phase": phase,
        "file_count": len(entries),
        "files": sorted(actual),
    }


def require_no_recovery_state(experiment_root: Path) -> dict[str, Any]:
    """Reject every stale batch/freeze/E5 transaction or staging boundary."""

    conflicts: list[str] = []
    for relative in (".staging", ".batch-locks"):
        path = experiment_root / relative
        if path.exists():
            conflicts.append(relative)
    frozen_root = experiment_root / "frozen"
    if (frozen_root / FREEZE_TRANSACTION_MARKER).exists():
        conflicts.append(f"frozen/{FREEZE_TRANSACTION_MARKER}")
    if frozen_root.is_dir():
        conflicts.extend(
            f"frozen/{path.name}"
            for path in frozen_root.iterdir()
            if path.name.startswith(FREEZE_STAGE_PREFIX)
        )
    results_root = experiment_root / "results"
    if (results_root / E5_TRANSACTION_MARKER).exists():
        conflicts.append(f"results/{E5_TRANSACTION_MARKER}")
    if results_root.is_dir():
        conflicts.extend(
            f"results/{path.name}"
            for path in results_root.iterdir()
            if path.name.startswith(E5_STAGE_PREFIX)
        )
    if conflicts:
        raise E5IntegrityError(
            "stale formal recovery state requires manual audit: " + ", ".join(sorted(set(conflicts)))
        )
    return {"status": "PASS", "stale_recovery_entries": 0}


__all__ = [
    "BATCH_SUMMARY_NAMES",
    "E5IntegrityError",
    "expected_batch_summary_cores",
    "require_no_recovery_state",
    "require_results_inventory",
    "validate_batch_summary_semantics",
]
