#!/usr/bin/env python3
"""Capture or verify the immutable DH-PILOT-01 archive baseline.

The captured file set is deliberately narrower than the repository: every
regular content file below ``experiments/mcsk_v0`` plus the archived pilot-01
report.  Python bytecode/cache artifacts are excluded.  Capture is write-once;
subsequent invocations must use ``--check``.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Mapping, Sequence


sys.dont_write_bytecode = True


EXPECTED_FILE_COUNT = 450
EXPECTED_VERIFY_CHECKS = 9
EXPECTED_E5_SHA256 = {
    "candidate-ledger.json": "f768effd6d416e0ea9f11bbec08a14dff5f674f1866222848504ad0faa37cf0a",
    "codex-acceptance.json": "8bdec105c6b1b23269b182d324c7a6a68413392485a33207405de13ae2c22d19",
    "hard-account-summary.json": "2c1d3f70269ea6c06a40fb8a442ee260ce62f81dfaddd068213dbf89639ff42a",
}
ARCHIVE_ROOT = PurePosixPath("experiments/mcsk_v0")
REPORT_PATH = PurePosixPath("docs/theory/mcsk/runs/v0-dh-pilot-01.md")
VERIFY_PATH = PurePosixPath("experiments/mcsk_v0/tools/verify_archive.py")
MANIFEST_PATH = PurePosixPath("experiments/mcsk_v0/frozen/dh-pilot-01-v1.json")
PROTECTED_MANIFEST_PATH = PurePosixPath("experiments/mcsk_v0/frozen/protected-paths.sha256")
DEFAULT_BASELINE = PurePosixPath("experiments/mcsk_v0_pilot_02/frozen/pilot-01-baseline.json")
DEFAULT_SHA_MANIFEST = PurePosixPath("experiments/mcsk_v0_pilot_02/frozen/pilot-01-archive.sha256")
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


class BaselineError(RuntimeError):
    """The pilot-01 archive cannot be captured or no longer matches."""


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _repo_relative(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError as exc:
        raise BaselineError(f"path escapes repository: {path}") from exc


def _resolve_repo_path(value: str | os.PathLike[str], repo_root: Path) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = repo_root / path
    resolved = path.resolve()
    try:
        resolved.relative_to(repo_root.resolve())
    except ValueError as exc:
        raise BaselineError(f"path escapes repository: {value}") from exc
    return resolved


def _is_excluded(path: Path) -> bool:
    return "__pycache__" in path.parts or path.suffix.casefold() == ".pyc"


def enumerate_archive_files(repo_root: Path) -> list[Path]:
    archive = repo_root / ARCHIVE_ROOT
    report = repo_root / REPORT_PATH
    if not archive.is_dir():
        raise BaselineError(f"pilot-01 archive root missing: {archive}")
    if not report.is_file():
        raise BaselineError(f"pilot-01 report missing: {report}")
    files = [path for path in archive.rglob("*") if path.is_file() and not _is_excluded(path)]
    files.append(report)
    files.sort(key=lambda item: (_repo_relative(item, repo_root).casefold(), _repo_relative(item, repo_root)))
    relatives = [_repo_relative(path, repo_root) for path in files]
    if len(relatives) != len(set(relatives)):
        raise BaselineError("duplicate pilot-01 archive path after normalization")
    if len(files) != EXPECTED_FILE_COUNT:
        raise BaselineError(
            f"pilot-01 archive file count is {len(files)}, expected {EXPECTED_FILE_COUNT}"
        )
    return files


def _file_row(path: Path, repo_root: Path) -> dict[str, Any]:
    mode = path.stat().st_mode
    return {
        "path": _repo_relative(path, repo_root),
        "sha256": _sha256_file(path),
        "size": path.stat().st_size,
        "read_only": not bool(mode & WRITE_MASK),
        "mode_octal": f"{stat.S_IMODE(mode):04o}",
    }


def canonical_sha_manifest(rows: Iterable[Mapping[str, Any]]) -> bytes:
    ordered = sorted(rows, key=lambda row: (str(row["path"]).casefold(), str(row["path"])))
    text = "".join(f"{row['sha256']}  {row['path']}\n" for row in ordered)
    return text.encode("utf-8")


def _load_verifier(repo_root: Path) -> Any:
    verifier_path = repo_root / VERIFY_PATH
    if not verifier_path.is_file():
        raise BaselineError(f"pilot-01 verifier missing: {verifier_path}")
    name = f"mcsk_pilot01_archive_verifier_{_sha256_file(verifier_path)[:12]}"
    spec = importlib.util.spec_from_file_location(name, verifier_path)
    if spec is None or spec.loader is None:
        raise BaselineError(f"cannot import pilot-01 verifier: {verifier_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise BaselineError(f"cannot load pilot-01 verifier: {exc}") from exc
    finally:
        sys.modules.pop(name, None)
    return module


def run_pilot01_verifier(repo_root: Path) -> dict[str, Any]:
    module = _load_verifier(repo_root)
    result = module.verify_archive(
        manifest_path=repo_root / MANIFEST_PATH,
        protected_manifest_path=repo_root / PROTECTED_MANIFEST_PATH,
        report_path=repo_root / REPORT_PATH,
        repo_root=repo_root,
    )
    parsed = result.as_dict()
    if not parsed.get("ok"):
        raise BaselineError(
            "pilot-01 verify_archive failed: " + "; ".join(str(item) for item in parsed.get("errors", []))
        )
    checks = parsed.get("checks")
    if not isinstance(checks, Mapping) or len(checks) != EXPECTED_VERIFY_CHECKS:
        raise BaselineError(f"pilot-01 verifier returned {len(checks or {})} checks, expected 9")

    expected = {
        "raw_logs.actual_log_count": 409,
        "raw_logs.expected_log_count": 409,
        "frozen_file_hashes.file_count": 30,
        "frozen_file_hashes.matches": 30,
        "protected_paths.file_count": 46,
        "r7_hashes.file_count": 6,
        "r7_hashes.matches": 6,
        "k4_failure_ledger.row_count": 41,
        "k4_failure_ledger.unique_id_count": 41,
        "text_archive.text_file_count": 450,
        "acceptance_artifacts.artifacts": 3,
        "acceptance_artifacts.raw_log_count": 409,
    }
    for dotted, wanted in expected.items():
        section, field = dotted.split(".", 1)
        actual = checks.get(section, {}).get(field)
        if actual != wanted:
            raise BaselineError(f"pilot-01 verifier {dotted}={actual!r}, expected {wanted!r}")
    if checks["k4_failure_ledger"].get("duplicate_ids") != []:
        raise BaselineError("pilot-01 K4 ledger contains duplicate IDs")
    e5 = checks["acceptance_artifacts"].get("sha256")
    if e5 != EXPECTED_E5_SHA256:
        raise BaselineError(f"pilot-01 E5 SHA-256 mismatch: {e5!r}")
    return parsed


def build_baseline(repo_root: Path) -> tuple[dict[str, Any], bytes]:
    rows = [_file_row(path, repo_root) for path in enumerate_archive_files(repo_root)]
    writable = [row["path"] for row in rows if not row["read_only"]]
    if writable:
        preview = ", ".join(writable[:5])
        raise BaselineError(f"pilot-01 baseline contains writable files: {preview}")
    manifest_bytes = canonical_sha_manifest(rows)
    verification = run_pilot01_verifier(repo_root)
    baseline = {
        "schema_version": "mcsk-dh-pilot-02.pilot01-baseline.v1",
        "baseline_id": "DH-PILOT-01-ARCHIVE-E0",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "archive_root": ARCHIVE_ROOT.as_posix(),
            "report": REPORT_PATH.as_posix(),
            "excluded": ["**/__pycache__/**", "**/*.pyc"],
            "expected_file_count": EXPECTED_FILE_COUNT,
        },
        "aggregate": {
            "algorithm": "sha256",
            "canonicalization": "UTF-8 LF; casefold/path ordered; '<sha256>  <repo-posix-path>\\n'",
            "sha256": _sha256_bytes(manifest_bytes),
            "sha_manifest": DEFAULT_SHA_MANIFEST.as_posix(),
        },
        "file_count": len(rows),
        "read_only_file_count": sum(1 for row in rows if row["read_only"]),
        "all_files_read_only": all(row["read_only"] for row in rows),
        "files": rows,
        "verify_archive": {
            "tool": VERIFY_PATH.as_posix(),
            "manifest": MANIFEST_PATH.as_posix(),
            "protected_manifest": PROTECTED_MANIFEST_PATH.as_posix(),
            "report": REPORT_PATH.as_posix(),
            "result": verification,
        },
        "frozen_expectations": {
            "raw_logs": 409,
            "frozen_files": 30,
            "protected_files": 46,
            "r7_matches": "6/6",
            "k4_ledger": "41/41",
            "e5_sha256": dict(EXPECTED_E5_SHA256),
        },
    }
    return baseline, manifest_bytes


def _canonical_json(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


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
    except Exception:
        path.unlink(missing_ok=True)
        raise


def capture(repo_root: Path, baseline_path: Path, sha_manifest_path: Path) -> dict[str, Any]:
    if baseline_path.exists() or sha_manifest_path.exists():
        raise BaselineError("baseline capture is write-once; use --check for existing outputs")
    baseline, manifest_bytes = build_baseline(repo_root)
    baseline["aggregate"]["sha_manifest"] = _repo_relative(sha_manifest_path, repo_root)
    _write_once(sha_manifest_path, manifest_bytes)
    try:
        _write_once(baseline_path, _canonical_json(baseline))
    except Exception:
        sha_manifest_path.chmod(stat.S_IWRITE)
        sha_manifest_path.unlink(missing_ok=True)
        raise
    return baseline


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BaselineError(f"cannot read baseline JSON {path}: {exc}") from exc


def check(repo_root: Path, baseline_path: Path, sha_manifest_path: Path) -> dict[str, Any]:
    if not baseline_path.is_file() or not sha_manifest_path.is_file():
        raise BaselineError("captured pilot-01 baseline outputs are missing")
    frozen = _read_json(baseline_path)
    current, manifest_bytes = build_baseline(repo_root)
    recorded_rows = frozen.get("files") if isinstance(frozen, Mapping) else None
    if not isinstance(recorded_rows, list):
        raise BaselineError("captured baseline files list is malformed")
    if current["files"] != recorded_rows:
        recorded = {row.get("path"): row for row in recorded_rows if isinstance(row, Mapping)}
        observed = {row["path"]: row for row in current["files"]}
        changed = sorted(
            set(recorded) ^ set(observed)
            | {path for path in set(recorded) & set(observed) if recorded[path] != observed[path]}
        )
        raise BaselineError("pilot-01 archive baseline changed: " + ", ".join(changed[:10]))
    if sha_manifest_path.read_bytes() != manifest_bytes:
        raise BaselineError("pilot-01 archive SHA manifest differs from current archive")
    expected_aggregate = _sha256_bytes(manifest_bytes)
    if frozen.get("aggregate", {}).get("sha256") != expected_aggregate:
        raise BaselineError("captured aggregate SHA-256 is invalid")
    if frozen.get("file_count") != EXPECTED_FILE_COUNT or frozen.get("all_files_read_only") is not True:
        raise BaselineError("captured baseline count/read-only declaration is invalid")
    if frozen.get("verify_archive", {}).get("result") != current["verify_archive"]["result"]:
        raise BaselineError("pilot-01 verify_archive evidence changed")
    return {
        "status": "PASS",
        "file_count": EXPECTED_FILE_COUNT,
        "read_only_file_count": EXPECTED_FILE_COUNT,
        "aggregate_sha256": expected_aggregate,
        "verify_archive_checks": EXPECTED_VERIFY_CHECKS,
        "raw_logs": 409,
        "frozen_files": 30,
        "protected_files": 46,
        "r7": "6/6",
        "k4": "41/41",
        "e5_sha256": dict(EXPECTED_E5_SHA256),
    }


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--capture", action="store_true", help="write the baseline once")
    action.add_argument("--check", action="store_true", help="verify an existing baseline")
    parser.add_argument("--repo-root", default=".", help="repository root")
    parser.add_argument("--baseline", default=DEFAULT_BASELINE.as_posix())
    parser.add_argument("--sha-manifest", default=DEFAULT_SHA_MANIFEST.as_posix())
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    baseline_path = _resolve_repo_path(args.baseline, repo_root)
    sha_manifest_path = _resolve_repo_path(args.sha_manifest, repo_root)
    try:
        if args.capture:
            result = capture(repo_root, baseline_path, sha_manifest_path)
            summary = {
                "status": "PASS",
                "action": "captured",
                "baseline": _repo_relative(baseline_path, repo_root),
                "sha_manifest": _repo_relative(sha_manifest_path, repo_root),
                "file_count": result["file_count"],
                "aggregate_sha256": result["aggregate"]["sha256"],
            }
        else:
            summary = {"action": "checked", **check(repo_root, baseline_path, sha_manifest_path)}
    except BaselineError as exc:
        print(f"FAIL pilot-01 baseline: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
