#!/usr/bin/env python3
"""Capture or check the immutable DH-PILOT-01/02 archive baseline.

The default ``--summary`` action is read-only and does not execute either old
verifier.  ``--write`` is explicit and write-once.  ``--check`` independently
re-enumerates and re-hashes both prior archives and their reports.  The old
verifiers are subprocesses only when ``--run-verifiers`` is also supplied;
this module never imports either prior runtime, result builder, or verifier.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Mapping, Sequence


sys.dont_write_bytecode = True


SCHEMA_VERSION = "mcsk-dh-pilot-03.prior-batches-baseline.v1"
BASELINE_ID = "DH-PILOT-03-E0-PRIOR-BATCHES"
DEFAULT_BASELINE = PurePosixPath(
    "experiments/mcsk_v0_pilot_03/frozen/prior-batches-baseline.json"
)
DEFAULT_SHA_MANIFEST = PurePosixPath(
    "experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256"
)
PILOT01_MANIFEST = PurePosixPath("experiments/mcsk_v0/frozen/dh-pilot-01-v1.json")
K4_LEDGER = PurePosixPath("docs/theory/mcsk/k4-verification-counterfactuals.md")
EXCLUDED_PATTERNS = ("**/__pycache__/**", "**/*.pyc", "**/*.pyo")
UTF8_BOM = b"\xef\xbb\xbf"
K4_ID_RE = re.compile(r"^\|\s*((?:AUD|NEG)-[A-Z0-9-]+)\s*\|", re.MULTILINE)


class BaselineError(RuntimeError):
    """A prior archive cannot be captured or no longer matches its baseline."""


@dataclass(frozen=True)
class ScopeSpec:
    scope_id: str
    batch_id: str
    archive_root: PurePosixPath
    report: PurePosixPath
    expected_file_count: int
    expected_aggregate_sha256: str
    verifier_argv: tuple[str, ...]
    report_markers: tuple[str, ...]
    reported_verdicts: Mapping[str, str]


SCOPES = (
    ScopeSpec(
        scope_id="pilot01",
        batch_id="DH-PILOT-01-v1",
        archive_root=PurePosixPath("experiments/mcsk_v0"),
        report=PurePosixPath("docs/theory/mcsk/runs/v0-dh-pilot-01.md"),
        expected_file_count=450,
        expected_aggregate_sha256=(
            "2ad4f98f64eaa9ecf9dd06344be88961827050fd166e6bf1c29fdb58c20146f7"
        ),
        verifier_argv=(
            "python",
            "experiments/mcsk_v0/tools/verify_archive.py",
            "--manifest",
            "experiments/mcsk_v0/frozen/dh-pilot-01-v1.json",
            "--protected-manifest",
            "experiments/mcsk_v0/frozen/protected-paths.sha256",
            "--report",
            "docs/theory/mcsk/runs/v0-dh-pilot-01.md",
            "--repo-root",
            ".",
        ),
        report_markers=("Codex 总判定：**INCONCLUSIVE**",),
        reported_verdicts={
            "final_verifier": "PASS",
            "archive_completion": "NOT_SEPARATELY_REPORTED",
            "mechanism": "INCONCLUSIVE",
        },
    ),
    ScopeSpec(
        scope_id="pilot02",
        batch_id="DH-PILOT-02-v1",
        archive_root=PurePosixPath("experiments/mcsk_v0_pilot_02"),
        report=PurePosixPath("docs/theory/mcsk/runs/v0-dh-pilot-02.md"),
        expected_file_count=2409,
        expected_aggregate_sha256=(
            "ee37f91edf2aac4f49f08544243408a279dd4b768cdd0310f3fb8e89b87b9b60"
        ),
        verifier_argv=(
            "python",
            "experiments/mcsk_v0_pilot_02/tools/verify_archive.py",
            "--manifest",
            "experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json",
            "--report",
            "docs/theory/mcsk/runs/v0-dh-pilot-02.md",
        ),
        report_markers=(
            "归档完成判定：**PASS**",
            "机制判定：**INCONCLUSIVE**",
        ),
        reported_verdicts={
            "final_verifier": "PASS",
            "archive_completion": "PASS",
            "mechanism": "INCONCLUSIVE",
        },
    ),
)


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode(
        "utf-8"
    )


def _repo_relative(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError as exc:
        raise BaselineError(f"path escapes repository: {path}") from exc


def _repo_path(relative: PurePosixPath, repo_root: Path) -> Path:
    resolved = (repo_root / Path(relative.as_posix())).resolve()
    try:
        resolved.relative_to(repo_root.resolve())
    except ValueError as exc:
        raise BaselineError(f"configured path escapes repository: {relative.as_posix()}") from exc
    return resolved


def _is_excluded(path: Path) -> bool:
    return any(part.casefold() == "__pycache__" for part in path.parts) or (
        path.suffix.casefold() in {".pyc", ".pyo"}
    )


def _path_sort_key(path: str) -> tuple[str, str]:
    return path.casefold(), path


def _read_strict_utf8(path: Path) -> str:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise BaselineError(f"cannot read {path}: {exc}") from exc
    if raw.startswith(UTF8_BOM):
        raise BaselineError(f"UTF-8 BOM is forbidden: {path}")
    try:
        return raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise BaselineError(
            f"not strict UTF-8: {path} (byte {exc.start}: {exc.reason})"
        ) from exc


class _DuplicateJSONKey(ValueError):
    pass


def _json_object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateJSONKey(f"duplicate object key {key!r}")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON constant {value}")


def _load_json(path: Path) -> Any:
    try:
        return json.loads(
            _read_strict_utf8(path),
            object_pairs_hook=_json_object_without_duplicates,
            parse_constant=_reject_json_constant,
        )
    except (json.JSONDecodeError, _DuplicateJSONKey, ValueError) as exc:
        raise BaselineError(f"invalid strict JSON {path}: {exc}") from exc


def _enumerate_scope_files(spec: ScopeSpec, repo_root: Path) -> list[Path]:
    archive_root = _repo_path(spec.archive_root, repo_root)
    report_path = _repo_path(spec.report, repo_root)
    if not archive_root.is_dir():
        raise BaselineError(f"prior archive root missing: {archive_root}")
    if not report_path.is_file():
        raise BaselineError(f"prior report missing: {report_path}")

    files: list[Path] = []
    for path in archive_root.rglob("*"):
        if path.is_symlink():
            raise BaselineError(f"symlink is forbidden in prior archive scope: {path}")
        if path.is_file() and not _is_excluded(path):
            files.append(path)
    if report_path.is_symlink():
        raise BaselineError(f"symlink is forbidden for prior report: {report_path}")
    files.append(report_path)
    files.sort(key=lambda path: _path_sort_key(_repo_relative(path, repo_root)))

    relative_paths = [_repo_relative(path, repo_root) for path in files]
    if len(relative_paths) != len(set(relative_paths)):
        raise BaselineError(f"duplicate canonical path in {spec.scope_id} scope")
    return files


def _file_row(path: Path, repo_root: Path) -> dict[str, Any]:
    before = path.stat()
    if not stat.S_ISREG(before.st_mode):
        raise BaselineError(f"not a regular file: {path}")
    digest = _sha256_file(path)
    after = path.stat()
    if (
        before.st_size != after.st_size
        or before.st_mtime_ns != after.st_mtime_ns
        or getattr(before, "st_ino", None) != getattr(after, "st_ino", None)
    ):
        raise BaselineError(f"file changed while hashing: {path}")
    return {
        "path": _repo_relative(path, repo_root),
        "size": before.st_size,
        "sha256": digest,
    }


def canonical_sha_manifest(rows: Iterable[Mapping[str, Any]]) -> bytes:
    ordered = sorted(rows, key=lambda row: _path_sort_key(str(row["path"])))
    return "".join(
        f"{row['sha256']}  {row['path']}\n" for row in ordered
    ).encode("utf-8")


def _validate_report_verdicts(spec: ScopeSpec, repo_root: Path) -> None:
    report_path = _repo_path(spec.report, repo_root)
    report_text = _read_strict_utf8(report_path)
    missing = [marker for marker in spec.report_markers if marker not in report_text]
    if missing:
        raise BaselineError(
            f"{spec.scope_id} report no longer preserves declared verdict marker: {missing[0]!r}"
        )


def _build_scope(spec: ScopeSpec, repo_root: Path) -> dict[str, Any]:
    _validate_report_verdicts(spec, repo_root)
    rows = [_file_row(path, repo_root) for path in _enumerate_scope_files(spec, repo_root)]
    manifest_bytes = canonical_sha_manifest(rows)
    aggregate = _sha256_bytes(manifest_bytes)
    if len(rows) != spec.expected_file_count:
        raise BaselineError(
            f"{spec.scope_id} canonical file count is {len(rows)}, "
            f"expected {spec.expected_file_count}"
        )
    if aggregate != spec.expected_aggregate_sha256:
        raise BaselineError(
            f"{spec.scope_id} canonical aggregate is {aggregate}, "
            f"expected {spec.expected_aggregate_sha256}"
        )
    return {
        "scope_id": spec.scope_id,
        "batch_id": spec.batch_id,
        "archive_root": spec.archive_root.as_posix(),
        "report": spec.report.as_posix(),
        "excluded": list(EXCLUDED_PATTERNS),
        "file_count": len(rows),
        "aggregate_sha256": aggregate,
        "files": rows,
        "reported_verdicts": dict(spec.reported_verdicts),
        "final_verifier": {
            "expected_verdict": "PASS",
            "argv": list(spec.verifier_argv),
            "canonical_command": " ".join(spec.verifier_argv),
            "execution_policy": "subprocess_only_when_--run-verifiers_is_explicit",
        },
    }


def _validate_r7_k4(repo_root: Path) -> dict[str, Any]:
    manifest_path = _repo_path(PILOT01_MANIFEST, repo_root)
    manifest = _load_json(manifest_path)
    if not isinstance(manifest, Mapping):
        raise BaselineError("pilot-01 manifest must be a JSON object")

    fingerprints = manifest.get("r7_fingerprints")
    if not isinstance(fingerprints, Mapping) or len(fingerprints) != 6:
        raise BaselineError("pilot-01 r7 fingerprint set is not exactly six files")
    matched = 0
    for relative, expected in sorted(
        fingerprints.items(), key=lambda item: _path_sort_key(str(item[0]))
    ):
        if not isinstance(relative, str) or not isinstance(expected, str):
            raise BaselineError("pilot-01 r7 fingerprint row is malformed")
        path = _repo_path(PurePosixPath(relative), repo_root)
        if not path.is_file() or _sha256_file(path) != expected:
            raise BaselineError(f"r7 fingerprint mismatch: {relative}")
        matched += 1

    ledger_contract = manifest.get("k4_permanent_failure_ledger")
    if not isinstance(ledger_contract, Mapping):
        raise BaselineError("pilot-01 K4 ledger contract is missing")
    expected_rows = ledger_contract.get("expected_rows")
    expected_unique = ledger_contract.get("expected_unique_ids")
    if expected_rows != 41 or expected_unique != 41:
        raise BaselineError("pilot-01 K4 ledger contract is not 41/41")
    ledger_text = _read_strict_utf8(_repo_path(K4_LEDGER, repo_root))
    identifiers = K4_ID_RE.findall(ledger_text)
    if len(identifiers) != expected_rows or len(set(identifiers)) != expected_unique:
        raise BaselineError(
            f"K4 ledger is {len(identifiers)}/{len(set(identifiers))}, expected 41/41"
        )
    return {
        "r7": {"expected": 6, "matched": matched, "value": f"{matched}/6"},
        "k4": {
            "expected_rows": expected_rows,
            "rows": len(identifiers),
            "unique_rows": len(set(identifiers)),
            "value": f"{len(identifiers)}/{len(set(identifiers))}",
        },
    }


def build_baseline_core(repo_root: Path) -> tuple[dict[str, Any], bytes]:
    scopes = [_build_scope(spec, repo_root) for spec in SCOPES]
    combined_rows = [row for scope in scopes for row in scope["files"]]
    combined_paths = [str(row["path"]) for row in combined_rows]
    if len(combined_paths) != len(set(combined_paths)):
        raise BaselineError("prior archive scopes overlap after canonical path normalization")
    manifest_bytes = canonical_sha_manifest(combined_rows)
    core = {
        "schema_version": SCHEMA_VERSION,
        "baseline_id": BASELINE_ID,
        "canonicalization": {
            "hash_algorithm": "sha256",
            "content_scope": "every regular file under each archive root plus its report",
            "excluded": list(EXCLUDED_PATTERNS),
            "path_format": "repository-relative POSIX",
            "path_order": "casefold then exact",
            "sha_manifest_encoding": "UTF-8 LF",
            "sha_manifest_line": "<sha256>  <repo-relative-posix-path>\\n",
            "file_row_fields": ["path", "size", "sha256"],
        },
        "scopes": scopes,
        "combined": {
            "scope_count": len(scopes),
            "file_count": len(combined_rows),
            "aggregate_sha256": _sha256_bytes(manifest_bytes),
            "sha_manifest": DEFAULT_SHA_MANIFEST.as_posix(),
        },
        "prior_invariants": _validate_r7_k4(repo_root),
    }
    return core, manifest_bytes


def _run_one_verifier(
    spec: ScopeSpec, repo_root: Path, timeout_seconds: float
) -> dict[str, Any]:
    command = [sys.executable, *spec.verifier_argv[1:]]
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["PYTHONUTF8"] = "1"
    try:
        completed = subprocess.run(
            command,
            cwd=repo_root,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=timeout_seconds,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise BaselineError(f"cannot execute {spec.scope_id} final verifier: {exc}") from exc
    verdict = "PASS" if completed.returncode == 0 else "FAIL"
    result = {
        "scope_id": spec.scope_id,
        "verdict": verdict,
        "exit_code": completed.returncode,
        "stdout_bytes": len(completed.stdout),
        "stdout_sha256": _sha256_bytes(completed.stdout),
        "stderr_bytes": len(completed.stderr),
        "stderr_sha256": _sha256_bytes(completed.stderr),
    }
    if verdict != "PASS":
        stderr = completed.stderr.decode("utf-8", errors="replace").strip()
        raise BaselineError(
            f"{spec.scope_id} final verifier returned {completed.returncode}: {stderr[:500]}"
        )
    return result


def run_prior_verifiers(repo_root: Path, timeout_seconds: float) -> dict[str, Any]:
    observations = [
        _run_one_verifier(spec, repo_root, timeout_seconds) for spec in SCOPES
    ]
    return {
        "requested": True,
        "execution_mode": "subprocess",
        "all_pass": all(row["verdict"] == "PASS" for row in observations),
        "observations": observations,
    }


def _not_run_verifiers() -> dict[str, Any]:
    return {
        "requested": False,
        "execution_mode": "NOT_RUN",
        "all_pass": "NOT_RUN",
        "observations": [],
    }


def _write_once(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    except FileExistsError as exc:
        raise BaselineError(f"refusing to overwrite frozen baseline output: {path}") from exc
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        path.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    except BaseException:
        try:
            path.chmod(stat.S_IRUSR | stat.S_IWUSR)
            path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _canonical_outputs(repo_root: Path) -> tuple[Path, Path]:
    return (
        _repo_path(DEFAULT_BASELINE, repo_root),
        _repo_path(DEFAULT_SHA_MANIFEST, repo_root),
    )


def capture(
    repo_root: Path, *, run_verifiers: bool, verifier_timeout_seconds: float
) -> dict[str, Any]:
    baseline_path, sha_manifest_path = _canonical_outputs(repo_root)
    if baseline_path.exists() or sha_manifest_path.exists():
        raise BaselineError("prior baseline capture is write-once; use --check")
    core, manifest_bytes = build_baseline_core(repo_root)
    document = {
        **core,
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "verifier_runs": (
            run_prior_verifiers(repo_root, verifier_timeout_seconds)
            if run_verifiers
            else _not_run_verifiers()
        ),
    }
    _write_once(sha_manifest_path, manifest_bytes)
    try:
        _write_once(baseline_path, _canonical_json_bytes(document))
    except BaseException:
        try:
            sha_manifest_path.chmod(stat.S_IRUSR | stat.S_IWUSR)
            sha_manifest_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return document


def _changed_scope_paths(
    recorded_scopes: Any, current_scopes: list[Mapping[str, Any]]
) -> list[str]:
    recorded_rows: dict[str, Mapping[str, Any]] = {}
    if isinstance(recorded_scopes, list):
        for scope in recorded_scopes:
            if not isinstance(scope, Mapping) or not isinstance(scope.get("files"), list):
                continue
            for row in scope["files"]:
                if isinstance(row, Mapping) and isinstance(row.get("path"), str):
                    recorded_rows[str(row["path"])] = row
    current_rows = {
        str(row["path"]): row
        for scope in current_scopes
        for row in scope["files"]
    }
    return sorted(
        set(recorded_rows) ^ set(current_rows)
        | {
            path
            for path in set(recorded_rows) & set(current_rows)
            if recorded_rows[path] != current_rows[path]
        },
        key=_path_sort_key,
    )


def _validate_recorded_verifier_runs(value: Any) -> None:
    if not isinstance(value, Mapping):
        raise BaselineError("captured verifier_runs is malformed")
    requested = value.get("requested")
    observations = value.get("observations")
    if not isinstance(requested, bool) or not isinstance(observations, list):
        raise BaselineError("captured verifier_runs request/observations are malformed")
    if requested:
        expected_ids = [spec.scope_id for spec in SCOPES]
        observed_ids = [
            row.get("scope_id") for row in observations if isinstance(row, Mapping)
        ]
        if observed_ids != expected_ids or any(
            not isinstance(row, Mapping)
            or row.get("verdict") != "PASS"
            or row.get("exit_code") != 0
            for row in observations
        ):
            raise BaselineError("captured prior verifier observations are not two PASS exits")
        if value.get("all_pass") is not True or value.get("execution_mode") != "subprocess":
            raise BaselineError("captured prior verifier execution declaration is invalid")
    elif observations or value.get("all_pass") != "NOT_RUN" or value.get("execution_mode") != "NOT_RUN":
        raise BaselineError("captured non-execution verifier declaration is invalid")


def check(
    repo_root: Path, *, run_verifiers: bool, verifier_timeout_seconds: float
) -> dict[str, Any]:
    baseline_path, sha_manifest_path = _canonical_outputs(repo_root)
    if not baseline_path.is_file() or not sha_manifest_path.is_file():
        raise BaselineError("captured prior baseline outputs are missing")
    frozen = _load_json(baseline_path)
    if not isinstance(frozen, Mapping):
        raise BaselineError("captured prior baseline must be a JSON object")
    allowed_keys = {
        "schema_version",
        "baseline_id",
        "captured_at_utc",
        "canonicalization",
        "scopes",
        "combined",
        "prior_invariants",
        "verifier_runs",
    }
    if set(frozen) != allowed_keys:
        raise BaselineError("captured prior baseline top-level fields changed")
    if not isinstance(frozen.get("captured_at_utc"), str):
        raise BaselineError("captured_at_utc is missing")
    _validate_recorded_verifier_runs(frozen.get("verifier_runs"))

    current, manifest_bytes = build_baseline_core(repo_root)
    for key in (
        "schema_version",
        "baseline_id",
        "canonicalization",
        "scopes",
        "combined",
        "prior_invariants",
    ):
        if frozen.get(key) != current[key]:
            if key == "scopes":
                changed = _changed_scope_paths(frozen.get("scopes"), current["scopes"])
                detail = ", ".join(changed[:10]) or "scope metadata/verdicts"
                raise BaselineError(f"prior archive baseline changed: {detail}")
            raise BaselineError(f"captured prior baseline {key} differs from recomputation")
    if sha_manifest_path.read_bytes() != manifest_bytes:
        raise BaselineError("prior-batches SHA manifest differs from current archives")

    current_runs = (
        run_prior_verifiers(repo_root, verifier_timeout_seconds)
        if run_verifiers
        else _not_run_verifiers()
    )
    recorded_runs = frozen["verifier_runs"]
    if run_verifiers and recorded_runs.get("requested") is True:
        if recorded_runs.get("observations") != current_runs.get("observations"):
            raise BaselineError("prior final verifier output evidence changed")
    return {
        "status": "PASS",
        "action": "checked",
        "scopes": [
            {
                "scope_id": scope["scope_id"],
                "file_count": scope["file_count"],
                "aggregate_sha256": scope["aggregate_sha256"],
                "reported_verdicts": scope["reported_verdicts"],
            }
            for scope in current["scopes"]
        ],
        "combined": current["combined"],
        "prior_invariants": current["prior_invariants"],
        "verifier_runs": current_runs,
        "outputs_written": False,
    }


def summary(
    repo_root: Path, *, run_verifiers: bool, verifier_timeout_seconds: float
) -> dict[str, Any]:
    core, _manifest_bytes = build_baseline_core(repo_root)
    return {
        "status": "PASS",
        "action": "summary",
        "scopes": [
            {
                "scope_id": scope["scope_id"],
                "file_count": scope["file_count"],
                "aggregate_sha256": scope["aggregate_sha256"],
                "reported_verdicts": scope["reported_verdicts"],
                "canonical_verifier_command": scope["final_verifier"]["canonical_command"],
            }
            for scope in core["scopes"]
        ],
        "combined": core["combined"],
        "prior_invariants": core["prior_invariants"],
        "verifier_runs": (
            run_prior_verifiers(repo_root, verifier_timeout_seconds)
            if run_verifiers
            else _not_run_verifiers()
        ),
        "outputs_written": False,
    }


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--summary",
        action="store_true",
        help="recompute and print prior identities without writing (default)",
    )
    action.add_argument(
        "--write",
        action="store_true",
        help="write the two canonical frozen outputs once; refuses overwrite",
    )
    action.add_argument(
        "--check",
        action="store_true",
        help="recompute and compare an existing canonical frozen baseline",
    )
    parser.add_argument("--repo-root", default=".", help="repository root")
    parser.add_argument(
        "--run-verifiers",
        action="store_true",
        help="explicitly run both old final verifiers as isolated subprocesses",
    )
    parser.add_argument(
        "--verifier-timeout-seconds",
        type=float,
        default=600.0,
        help="per-verifier timeout used only with --run-verifiers (default: 600)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    if args.verifier_timeout_seconds <= 0:
        print("FAIL prior-batches baseline: verifier timeout must be positive", file=sys.stderr)
        return 1
    try:
        if args.write:
            document = capture(
                repo_root,
                run_verifiers=args.run_verifiers,
                verifier_timeout_seconds=args.verifier_timeout_seconds,
            )
            result: dict[str, Any] = {
                "status": "PASS",
                "action": "written",
                "baseline": DEFAULT_BASELINE.as_posix(),
                "sha_manifest": DEFAULT_SHA_MANIFEST.as_posix(),
                "scopes": [
                    {
                        "scope_id": scope["scope_id"],
                        "file_count": scope["file_count"],
                        "aggregate_sha256": scope["aggregate_sha256"],
                    }
                    for scope in document["scopes"]
                ],
                "combined": document["combined"],
                "verifier_runs": document["verifier_runs"],
                "outputs_written": True,
            }
        elif args.check:
            result = check(
                repo_root,
                run_verifiers=args.run_verifiers,
                verifier_timeout_seconds=args.verifier_timeout_seconds,
            )
        else:
            result = summary(
                repo_root,
                run_verifiers=args.run_verifiers,
                verifier_timeout_seconds=args.verifier_timeout_seconds,
            )
    except (BaselineError, OSError) as exc:
        print(f"FAIL prior-batches baseline: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
