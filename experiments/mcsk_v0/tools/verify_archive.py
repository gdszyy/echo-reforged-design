#!/usr/bin/env python3
"""Verify an MCSK V0 evidence archive using only the Python standard library.

The verifier deliberately checks evidence identity and archive structure rather
than judging whether a social outcome is desirable.  It is importable for unit
tests and exposes a small CLI for the final archived verification command.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Iterable, Mapping, Sequence
from urllib.parse import unquote


SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
PROTECTED_ROW_RE = re.compile(r"^([0-9a-f]{64})  (.+)$")
LEDGER_ID_RE = re.compile(r"^\|\s*((?:AUD|NEG)-[A-Z0-9-]+)\s*\|")
CONFLICT_MARKER_RE = re.compile(r"^(?:<{7,}|\|{7,}|={7,}|>{7,})(?: .*)?$")
REFERENCE_LINK_RE = re.compile(r"^\s{0,3}\[(?!\^)[^\]\n]+\]:\s*(<[^>]+>|\S+)")
WINDOWS_ABSOLUTE_RE = re.compile(r"^[A-Za-z]:[\\/]")
URI_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")

UTF8_BOM = b"\xef\xbb\xbf"
ENTERED_REQUIRED_FIELDS = (
    "trajectory_hash",
    "hard_account",
    "anchors",
    "events",
    "candidates",
    "attempts",
    "settlements",
    "verdict",
)

MCSK_V0_EXPECTED_LOG_COUNTS = {
    "formation": 16,
    "confirmation_superset": 384,
    "formal": 400,
    "negative_gates": 9,
    "negative": 9,
    "total": 409,
}

EXPECTED_R7_FILES = frozenset(
    {
        "docs/theory/minimum-complete-society-kernel.md",
        "docs/theory/mcsk/k0-owner-decisions-evidence.md",
        "docs/theory/mcsk/k1-causal-kernel.md",
        "docs/theory/mcsk/k2-social-reproduction.md",
        "docs/theory/mcsk/k3-mining-town-slice.md",
        "docs/theory/mcsk/k4-verification-counterfactuals.md",
    }
)

DEFAULT_PROTECTED_ROOTS = (
    "prototype/**",
    "docs/narrative/story-generation.md",
    "docs/research/story-generation/**",
)


class VerificationError(ValueError):
    """A check failed with one or more independently useful diagnostics."""

    def __init__(self, errors: str | Iterable[str]):
        if isinstance(errors, str):
            normalized = (errors,)
        else:
            normalized = tuple(str(error) for error in errors)
        self.errors = normalized or ("verification failed",)
        super().__init__("; ".join(self.errors))


@dataclass
class VerificationResult:
    """Aggregate result returned by :func:`verify_archive`."""

    checks: dict[str, dict[str, Any]] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "checks": self.checks, "errors": self.errors}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def read_strict_utf8(path: Path) -> str:
    """Read *path* as UTF-8 while explicitly rejecting a UTF-8 BOM."""

    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise VerificationError(f"cannot read {path}: {exc}") from exc
    if raw.startswith(UTF8_BOM):
        raise VerificationError(f"UTF-8 BOM is forbidden: {path}")
    try:
        return raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise VerificationError(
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


def parse_strict_json(text: str, path: Path | None = None) -> Any:
    """Parse RFC-compatible JSON and reject duplicate object member names."""

    label = str(path) if path is not None else "<string>"
    try:
        return json.loads(
            text,
            object_pairs_hook=_json_object_without_duplicates,
            parse_constant=_reject_json_constant,
        )
    except json.JSONDecodeError as exc:
        raise VerificationError(
            f"invalid JSON: {label}:{exc.lineno}:{exc.colno}: {exc.msg}"
        ) from exc
    except (_DuplicateJSONKey, ValueError) as exc:
        raise VerificationError(f"invalid JSON: {label}: {exc}") from exc


def load_json(path: Path) -> Any:
    text = read_strict_utf8(path)
    return parse_strict_json(text, path)


def _raise_errors(errors: list[str]) -> None:
    if errors:
        raise VerificationError(errors)


def _resolved(path: Path) -> Path:
    return path.expanduser().resolve(strict=False)


def _is_within(path: Path, root: Path) -> bool:
    try:
        _resolved(path).relative_to(_resolved(root))
    except ValueError:
        return False
    return True


def _repo_relative(path: Path, repo_root: Path) -> str:
    try:
        return _resolved(path).relative_to(_resolved(repo_root)).as_posix()
    except ValueError as exc:
        raise VerificationError(f"path escapes repository: {path}") from exc


def _cli_path(value: str | os.PathLike[str], repo_root: Path) -> Path:
    path = Path(value)
    if not path.is_absolute() and not WINDOWS_ABSOLUTE_RE.match(str(value)):
        path = repo_root / path
    return _resolved(path)


def _repo_path(value: str | os.PathLike[str], repo_root: Path) -> Path:
    text = str(value).strip().replace("\\", "/")
    if not text:
        raise VerificationError("empty repository path")
    path = Path(text)
    if not path.is_absolute() and not WINDOWS_ABSOLUTE_RE.match(text):
        path = repo_root / PurePosixPath(text)
    path = _resolved(path)
    if not _is_within(path, repo_root):
        raise VerificationError(f"declared path escapes repository: {value}")
    return path


def _archive_path(
    value: str | os.PathLike[str], repo_root: Path, experiment_root: Path
) -> Path:
    """Resolve a frozen path that may be repository- or experiment-relative."""

    text = str(value).strip().replace("\\", "/")
    if not text:
        raise VerificationError("empty frozen file path")
    path = Path(text)
    if path.is_absolute() or WINDOWS_ABSOLUTE_RE.match(text):
        resolved = _resolved(path)
    else:
        repo_candidate = _resolved(repo_root / PurePosixPath(text))
        experiment_candidate = _resolved(experiment_root / PurePosixPath(text))
        first = PurePosixPath(text).parts[0] if PurePosixPath(text).parts else ""
        if first in {"experiments", "docs", "prototype"}:
            resolved = repo_candidate
        elif experiment_candidate.exists() and not repo_candidate.exists():
            resolved = experiment_candidate
        elif first in {"frozen", "raw", "raw_logs", "logs", "tools", "tests"}:
            resolved = experiment_candidate
        else:
            resolved = repo_candidate
    if not _is_within(resolved, repo_root):
        raise VerificationError(f"declared path escapes repository: {value}")
    return resolved


def _log_path(
    value: str | os.PathLike[str], repo_root: Path, experiment_root: Path
) -> Path:
    text = str(value).strip().replace("\\", "/")
    path = Path(text)
    if path.is_absolute() or WINDOWS_ABSOLUTE_RE.match(text):
        resolved = _resolved(path)
    elif PurePosixPath(text).parts and PurePosixPath(text).parts[0] == "experiments":
        resolved = _resolved(repo_root / PurePosixPath(text))
    else:
        resolved = _resolved(experiment_root / PurePosixPath(text))
    if not _is_within(resolved, experiment_root):
        raise VerificationError(f"raw log path escapes experiment root: {value}")
    return resolved


def _canonical_protected_lines(entries: Mapping[str, str]) -> str:
    ordered = sorted(entries, key=lambda item: item.casefold())
    return "\n".join(f"{entries[path]}  {path}" for path in ordered)


def parse_protected_manifest(path: Path) -> dict[str, str]:
    text = read_strict_utf8(path)
    entries: dict[str, str] = {}
    errors: list[str] = []
    observed_order: list[str] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line:
            errors.append(f"blank protected-manifest row: {path}:{line_number}")
            continue
        match = PROTECTED_ROW_RE.fullmatch(line)
        if not match:
            errors.append(f"malformed protected-manifest row: {path}:{line_number}")
            continue
        digest, raw_name = match.groups()
        normalized = raw_name.replace("\\", "/")
        pure = PurePosixPath(normalized)
        if (
            not normalized
            or normalized.startswith("/")
            or WINDOWS_ABSOLUTE_RE.match(normalized)
            or ".." in pure.parts
            or pure.as_posix() != normalized
        ):
            errors.append(
                f"protected-manifest path is not normalized repository-relative: "
                f"{path}:{line_number}: {raw_name!r}"
            )
            continue
        if normalized in entries:
            errors.append(f"duplicate protected-manifest path: {normalized}")
            continue
        entries[normalized] = digest
        observed_order.append(normalized)
    if not entries:
        errors.append(f"protected manifest has no entries: {path}")
    canonical_order = sorted(observed_order, key=str.casefold)
    if observed_order and observed_order != canonical_order:
        errors.append("protected manifest is not sorted by lowercase normalized path")
    _raise_errors(errors)
    return entries


def _nested_mapping(mapping: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = mapping.get(key)
    return value if isinstance(value, Mapping) else {}


def _consistent_config_value(
    candidates: Iterable[tuple[str, Any]],
    name: str,
    normalizer: Callable[[Any], Any],
) -> Any:
    normalized: list[tuple[str, Any]] = []
    errors: list[str] = []
    for source, value in candidates:
        if value is None:
            continue
        try:
            normalized.append((source, normalizer(value)))
        except (TypeError, ValueError, VerificationError) as exc:
            errors.append(f"invalid {name} in {source}: {exc}")
    if normalized:
        reference = normalized[0][1]
        conflicts = [(source, value) for source, value in normalized[1:] if value != reference]
        if conflicts:
            rendered = ", ".join(
                [f"{normalized[0][0]}={reference!r}"]
                + [f"{source}={value!r}" for source, value in conflicts]
            )
            errors.append(f"conflicting {name} declarations: {rendered}")
    _raise_errors(errors)
    return normalized[0][1] if normalized else None


def _normalize_roots(value: Any) -> tuple[str, ...]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise TypeError("must be a list")
    roots = [str(item) for item in value]
    if len(roots) != len(set(roots)):
        raise ValueError("must not contain duplicate roots")
    return tuple(sorted(roots, key=str.casefold))


def _normalize_lower_sha256(value: Any) -> str:
    if not isinstance(value, str) or not SHA256_RE.fullmatch(value):
        raise ValueError("must be a lowercase SHA-256")
    return value


def _normalize_nonnegative_int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise TypeError("must be a non-negative integer")
    return value


def _collect_protected_files(repo_root: Path, roots: Sequence[str]) -> set[str]:
    collected: set[str] = set()
    errors: list[str] = []
    for raw_pattern in roots:
        pattern = str(raw_pattern).strip().replace("\\", "/")
        if not pattern:
            errors.append("empty protected root pattern")
            continue
        if pattern.startswith("/") or WINDOWS_ABSOLUTE_RE.match(pattern) or ".." in PurePosixPath(pattern).parts:
            errors.append(f"protected root must be repository-relative: {pattern}")
            continue
        if pattern.endswith("/**"):
            root = _resolved(repo_root / PurePosixPath(pattern[:-3]))
            candidates = root.rglob("*") if root.exists() else ()
        elif any(character in pattern for character in "*?["):
            candidates = repo_root.glob(pattern)
        else:
            candidate = _resolved(repo_root / PurePosixPath(pattern))
            candidates = (candidate,) if candidate.exists() else ()
        for candidate in candidates:
            if candidate.is_file():
                if not _is_within(candidate, repo_root):
                    errors.append(f"protected file escapes repository: {candidate}")
                    continue
                collected.add(_repo_relative(candidate, repo_root))
    _raise_errors(errors)
    return collected


def verify_protected_paths(
    repo_root: Path,
    protected_manifest_path: Path,
    archive_manifest: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Verify protected file-set equality, individual hashes, and aggregate."""

    repo_root = _resolved(repo_root)
    protected_manifest_path = _resolved(protected_manifest_path)
    declared = parse_protected_manifest(protected_manifest_path)
    manifest = archive_manifest or {}

    baseline: Mapping[str, Any] = {}
    baseline_path = protected_manifest_path.with_name("environment-baseline.json")
    if baseline_path.is_file():
        loaded = load_json(baseline_path)
        if not isinstance(loaded, Mapping):
            raise VerificationError(f"environment baseline must be a JSON object: {baseline_path}")
        baseline = loaded

    nested = _nested_mapping(manifest, "protected_paths")
    roots_value = _consistent_config_value(
        (
            ("manifest.protected_roots", manifest.get("protected_roots")),
            ("manifest.protected_paths.protected_roots", nested.get("protected_roots")),
            ("manifest.protected_paths.roots", nested.get("roots")),
            ("environment-baseline.protected_roots", baseline.get("protected_roots")),
        ),
        "protected_roots",
        _normalize_roots,
    )
    if roots_value is None:
        roots = list(DEFAULT_PROTECTED_ROOTS)
    else:
        roots = list(roots_value)

    expected_aggregate = _consistent_config_value(
        (
            (
                "manifest.protected_manifest_aggregate_sha256",
                manifest.get("protected_manifest_aggregate_sha256"),
            ),
            (
                "manifest.protected_paths_aggregate_sha256",
                manifest.get("protected_paths_aggregate_sha256"),
            ),
            (
                "manifest.protected_paths.protected_manifest_aggregate_sha256",
                nested.get("protected_manifest_aggregate_sha256"),
            ),
            ("manifest.protected_paths.aggregate_sha256", nested.get("aggregate_sha256")),
            (
                "environment-baseline.protected_manifest_aggregate_sha256",
                baseline.get("protected_manifest_aggregate_sha256"),
            ),
        ),
        "protected manifest aggregate",
        _normalize_lower_sha256,
    )
    expected_count = _consistent_config_value(
        (
            ("manifest.protected_file_count", manifest.get("protected_file_count")),
            ("manifest.protected_paths.file_count", nested.get("file_count")),
            (
                "manifest.protected_paths.protected_file_count",
                nested.get("protected_file_count"),
            ),
            (
                "environment-baseline.protected_file_count",
                baseline.get("protected_file_count"),
            ),
        ),
        "protected_file_count",
        _normalize_nonnegative_int,
    )
    errors: list[str] = []
    if expected_aggregate is None:
        errors.append("protected manifest aggregate expectation is missing")

    actual_paths = _collect_protected_files(repo_root, roots)
    declared_paths = set(declared)
    for missing in sorted(declared_paths - actual_paths, key=str.casefold):
        errors.append(f"protected file missing: {missing}")
    for added in sorted(actual_paths - declared_paths, key=str.casefold):
        errors.append(f"unfrozen protected file present: {added}")

    actual_hashes: dict[str, str] = {}
    for relative_path in sorted(actual_paths, key=str.casefold):
        full_path = _repo_path(relative_path, repo_root)
        actual_hashes[relative_path] = sha256_file(full_path)
        expected_hash = declared.get(relative_path)
        if expected_hash is not None and expected_hash != actual_hashes[relative_path]:
            errors.append(
                f"protected hash mismatch: {relative_path}: "
                f"expected {expected_hash}, got {actual_hashes[relative_path]}"
            )

    declared_aggregate = sha256_bytes(_canonical_protected_lines(declared).encode("utf-8"))
    actual_aggregate = sha256_bytes(_canonical_protected_lines(actual_hashes).encode("utf-8"))
    if expected_aggregate is not None and SHA256_RE.fullmatch(str(expected_aggregate)):
        if declared_aggregate != expected_aggregate:
            errors.append(
                f"protected manifest aggregate mismatch: expected {expected_aggregate}, "
                f"got {declared_aggregate}"
            )
        if actual_aggregate != expected_aggregate:
            errors.append(
                f"protected current aggregate mismatch: expected {expected_aggregate}, "
                f"got {actual_aggregate}"
            )

    if expected_count is not None:
        if expected_count != len(declared):
            errors.append(
                f"protected_file_count mismatch: expected {expected_count}, "
                f"manifest has {len(declared)}"
            )
    _raise_errors(errors)
    return {
        "file_count": len(declared),
        "aggregate_sha256": declared_aggregate,
        "roots": roots,
    }


R7_ROW_RE = re.compile(
    r"^\| \[`([^`]+)`\]\(([^)]+)\) \| `([0-9a-f]{64})` \|"
)


def verify_r7_hashes(repo_root: Path) -> dict[str, Any]:
    """Parse K5's r7 table and verify the six current substantive files."""

    repo_root = _resolved(repo_root)
    k5_path = repo_root / "docs/theory/mcsk/k5-owner-review-audit.md"
    lines = read_strict_utf8(k5_path).splitlines()
    header = "| v0.9.6/r7 实质文件 | 当前 SHA-256 | 主标签 |"
    try:
        header_index = lines.index(header)
    except ValueError as exc:
        raise VerificationError(f"r7 fingerprint table header not found: {k5_path}") from exc

    rows: list[tuple[str, str, str]] = []
    errors: list[str] = []
    for line in lines[header_index + 2 :]:
        if not line.strip():
            break
        match = R7_ROW_RE.match(line)
        if not match:
            errors.append(f"malformed r7 fingerprint row: {line}")
            continue
        rows.append(match.groups())

    if len(rows) != 6:
        errors.append(f"r7 fingerprint table must contain 6 rows, found {len(rows)}")
    seen: set[str] = set()
    table_paths: set[str] = set()
    matches = 0
    for name, link, expected_hash in rows:
        linked = _resolved(k5_path.parent / Path(link.replace("/", os.sep)))
        try:
            relative = _repo_relative(linked, repo_root)
        except VerificationError as exc:
            errors.extend(exc.errors)
            continue
        if relative in seen:
            errors.append(f"duplicate r7 fingerprint path: {relative}")
            continue
        seen.add(relative)
        table_paths.add(relative)
        if not linked.is_file():
            errors.append(f"r7 substantive file missing: {relative}")
            continue
        actual_hash = sha256_file(linked)
        if actual_hash != expected_hash:
            errors.append(
                f"r7 hash mismatch: {relative}: expected {expected_hash}, got {actual_hash}"
            )
        else:
            matches += 1
        if Path(relative).name != name:
            errors.append(
                f"r7 table label/link mismatch: label {name}, link {relative}"
            )
    if table_paths != EXPECTED_R7_FILES:
        errors.append(
            "r7 substantive file set mismatch: "
            f"missing={sorted(EXPECTED_R7_FILES - table_paths)}, "
            f"unexpected={sorted(table_paths - EXPECTED_R7_FILES)}"
        )
    _raise_errors(errors)
    return {"file_count": len(rows), "matches": matches, "mismatches": 0}


def verify_k4_failure_ledger(repo_root: Path, expected_count: int = 41) -> dict[str, Any]:
    """Assert K4 section 10 has exactly 41 rows and 41 unique IDs."""

    k4_path = _resolved(repo_root) / "docs/theory/mcsk/k4-verification-counterfactuals.md"
    lines = read_strict_utf8(k4_path).splitlines()
    start_heading = "## 10. 永久失败台账"
    end_heading = "## 11. 最早上游定位与重跑范围"
    errors: list[str] = []
    try:
        start = lines.index(start_heading)
        end = lines.index(end_heading, start + 1)
    except ValueError as exc:
        raise VerificationError(f"K4 permanent-ledger section boundary missing: {k4_path}") from exc
    section = lines[start + 1 : end]
    try:
        table_header = next(
            index for index, line in enumerate(section) if line.startswith("| 反例 ID |")
        )
    except StopIteration as exc:
        raise VerificationError(f"K4 permanent-ledger table header missing: {k4_path}") from exc
    data_rows: list[str] = []
    for line in section[table_header + 2 :]:
        if not line.startswith("|"):
            if data_rows:
                break
            continue
        data_rows.append(line)
    ids: list[str] = []
    for row_index, line in enumerate(data_rows, start=1):
        match = LEDGER_ID_RE.match(line)
        if match is None:
            errors.append(f"K4 ledger row {row_index} has an invalid ID cell: {line}")
        else:
            ids.append(match.group(1))
    counts: dict[str, int] = {}
    for failure_id in ids:
        counts[failure_id] = counts.get(failure_id, 0) + 1
    duplicates = sorted(key for key, count in counts.items() if count > 1)
    if len(data_rows) != expected_count:
        errors.append(
            f"K4 ledger row count must be {expected_count}, found {len(data_rows)}"
        )
    if len(counts) != expected_count:
        errors.append(f"K4 ledger unique-ID count must be {expected_count}, found {len(counts)}")
    if duplicates:
        errors.append(f"K4 ledger duplicate IDs: {duplicates}")
    _raise_errors(errors)
    return {
        "row_count": len(data_rows),
        "unique_id_count": len(counts),
        "duplicate_ids": duplicates,
        "audit_ids": sum(identifier.startswith("AUD-") for identifier in ids),
        "negative_ids": sum(identifier.startswith("NEG-") for identifier in ids),
    }


def _iter_text_files(experiment_root: Path, report_path: Path) -> list[Path]:
    files: set[Path] = set()
    if experiment_root.is_dir():
        for path in experiment_root.rglob("*"):
            if not path.is_file():
                continue
            if "__pycache__" in path.parts or path.suffix.lower() in {".pyc", ".pyo"}:
                continue
            files.add(_resolved(path))
    if report_path.is_file():
        files.add(_resolved(report_path))
    return sorted(files, key=lambda item: str(item).casefold())


def _inline_link_bodies(line: str) -> Iterable[str]:
    """Yield inline-link bodies while honoring balanced destination parentheses."""

    cursor = 0
    while True:
        opener = line.find("](", cursor)
        if opener < 0:
            return
        if "[" not in line[:opener]:
            cursor = opener + 2
            continue
        depth = 1
        escaped = False
        for index in range(opener + 2, len(line)):
            character = line[index]
            if escaped:
                escaped = False
                continue
            if character == "\\":
                escaped = True
                continue
            if character == "(":
                depth += 1
            elif character == ")":
                depth -= 1
                if depth == 0:
                    yield line[opener + 2 : index]
                    cursor = index + 1
                    break
        else:
            return


def _markdown_targets(text: str) -> Iterable[tuple[int, str]]:
    fenced = False
    fence_character = ""
    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            character = stripped[0]
            if not fenced:
                fenced = True
                fence_character = character
            elif character == fence_character:
                fenced = False
                fence_character = ""
            continue
        if fenced:
            continue
        for raw_body in _inline_link_bodies(line):
            body = raw_body.strip()
            if body.startswith("<") and ">" in body:
                target = body[1 : body.index(">")]
            else:
                target = body.split(maxsplit=1)[0] if body else ""
            yield line_number, target
        reference = REFERENCE_LINK_RE.match(line)
        if reference:
            target = reference.group(1)
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1]
            yield line_number, target


def _local_link_path(target: str, document: Path, repo_root: Path) -> Path | None:
    target = unquote(target.strip())
    if not target or target.startswith("#"):
        return None
    if target.startswith("//"):
        return None
    if URI_SCHEME_RE.match(target) and not WINDOWS_ABSOLUTE_RE.match(target):
        return None
    path_part = target.split("#", 1)[0].split("?", 1)[0]
    if not path_part:
        return None
    candidate = Path(path_part)
    if not candidate.is_absolute() and not WINDOWS_ABSOLUTE_RE.match(path_part):
        candidate = document.parent / candidate
    candidate = _resolved(candidate)
    if not candidate.exists():
        without_line = re.sub(r":\d+(?::\d+)?$", "", str(candidate))
        if without_line != str(candidate):
            candidate = _resolved(Path(without_line))
    if not _is_within(candidate, repo_root):
        raise VerificationError(
            f"local Markdown link escapes repository: {document}: {target}"
        )
    return candidate


def verify_text_archive(
    experiment_root: Path, report_path: Path, repo_root: Path
) -> dict[str, Any]:
    """Check UTF-8, BOM, JSON, links, and conflict markers for archive text."""

    experiment_root = _resolved(experiment_root)
    report_path = _resolved(report_path)
    repo_root = _resolved(repo_root)
    errors: list[str] = []
    if not experiment_root.is_dir():
        errors.append(f"experiment root missing: {experiment_root}")
    if not report_path.is_file():
        errors.append(f"report file missing: {report_path}")
    files = _iter_text_files(experiment_root, report_path)
    json_count = 0
    markdown_count = 0
    link_count = 0
    for path in files:
        try:
            text = read_strict_utf8(path)
        except VerificationError as exc:
            errors.extend(exc.errors)
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            if CONFLICT_MARKER_RE.fullmatch(line):
                errors.append(f"conflict marker: {path}:{line_number}: {line}")
        if path.suffix.lower() == ".json":
            json_count += 1
            try:
                parse_strict_json(text, path)
            except VerificationError as exc:
                errors.extend(exc.errors)
        if path.suffix.lower() == ".md":
            markdown_count += 1
            for line_number, target in _markdown_targets(text):
                link_count += 1
                try:
                    linked = _local_link_path(target, path, repo_root)
                except VerificationError as exc:
                    errors.extend(exc.errors)
                    continue
                if linked is not None and not linked.exists():
                    errors.append(
                        f"broken local Markdown link: {path}:{line_number}: {target}"
                    )
    _raise_errors(errors)
    return {
        "text_file_count": len(files),
        "json_file_count": json_count,
        "markdown_file_count": markdown_count,
        "local_link_count": link_count,
    }


def _expected_log_entries(manifest: Mapping[str, Any]) -> list[Any]:
    expected = manifest.get("expected_logs")
    if isinstance(expected, list):
        return expected
    if isinstance(expected, int) and not isinstance(expected, bool):
        runs = manifest.get("runs")
        if not isinstance(runs, list):
            raise VerificationError(
                "integer expected_logs requires a concrete manifest.runs list"
            )
        if len(runs) != expected:
            raise VerificationError(
                f"expected_logs={expected}, but runs contains {len(runs)} entries"
            )
        return runs
    raise VerificationError("manifest.expected_logs must be a list")


def _parse_expected_log(
    entry: Any, index: int, repo_root: Path, experiment_root: Path
) -> tuple[str | None, Path]:
    run_id: str | None = None
    raw_path: Any = None
    if isinstance(entry, str):
        if "/" in entry or "\\" in entry or Path(entry).suffix:
            raw_path = entry
        else:
            run_id = entry
            raw_path = f"raw/{entry}.json"
    elif isinstance(entry, Mapping):
        candidate_id = entry.get("run_id") or entry.get("id")
        if candidate_id is not None:
            run_id = str(candidate_id)
        for key in (
            "log_path",
            "raw_log_path",
            "raw_path",
            "raw_log",
            "output_path",
            "artifact_path",
            "path",
            "file",
        ):
            if key in entry and entry[key] is not None:
                raw_path = entry[key]
                break
        if raw_path is None and run_id:
            raw_path = f"raw/{run_id}.json"
    else:
        raise VerificationError(
            f"expected_logs[{index}] must be a string or object, got {type(entry).__name__}"
        )
    if raw_path is None:
        raise VerificationError(f"expected_logs[{index}] has no raw-log path or run_id")
    if run_id is not None and not run_id.strip():
        raise VerificationError(f"expected_logs[{index}] has an empty run_id")
    return run_id, _log_path(str(raw_path), repo_root, experiment_root)


def _status_is_entered(status: str) -> bool:
    return status.strip() == "ENTERED"


def verify_raw_logs(
    manifest: Mapping[str, Any], repo_root: Path, experiment_root: Path
) -> dict[str, Any]:
    """Verify expected raw-log cardinality and the minimum evidence schema."""

    entries = _expected_log_entries(manifest)
    errors: list[str] = []
    archive_config = _nested_mapping(manifest, "archive")
    declared_count = manifest.get("expected_log_count")
    if declared_count is None:
        declared_count = manifest.get("expected_logs_count")
    if declared_count is None:
        declared_count = archive_config.get("expected_log_count")
    if declared_count is not None:
        if (
            isinstance(declared_count, bool)
            or not isinstance(declared_count, int)
            or declared_count < 0
        ):
            errors.append("expected_log_count must be a non-negative integer")
        elif declared_count != len(entries):
            errors.append(
                f"expected_log_count mismatch: declared {declared_count}, "
                f"expected_logs has {len(entries)} entries"
            )
    parsed: list[tuple[str | None, Path]] = []
    for index, entry in enumerate(entries):
        try:
            parsed.append(_parse_expected_log(entry, index, repo_root, experiment_root))
        except VerificationError as exc:
            errors.extend(exc.errors)

    count_contract = manifest.get("expected_log_counts")
    if count_contract is not None:
        if not isinstance(count_contract, Mapping):
            errors.append("expected_log_counts must be an object")
        else:
            normalized_counts: dict[str, int] = {}
            for key, value in count_contract.items():
                if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                    errors.append(
                        f"expected_log_counts.{key} must be a non-negative integer"
                    )
                    continue
                normalized_counts[str(key)] = value
                frozen_value = MCSK_V0_EXPECTED_LOG_COUNTS.get(str(key))
                if frozen_value is not None and value != frozen_value:
                    errors.append(
                        f"expected_log_counts.{key} must be {frozen_value}, got {value}"
                    )
            if "total" in normalized_counts and normalized_counts["total"] != len(entries):
                errors.append(
                    f"expected_log_counts.total={normalized_counts['total']}, "
                    f"but expected_logs has {len(entries)} entries"
                )
            formation_count = sum(
                "DH-PILOT-01-F" in path.as_posix() for _, path in parsed
            )
            confirmation_count = sum(
                "DH-PILOT-01-R" in path.as_posix() for _, path in parsed
            )
            negative_count = sum(
                "E4-NEGATIVE-GATES" in path.as_posix() for _, path in parsed
            )
            observed_counts = {
                "formation": formation_count,
                "confirmation_superset": confirmation_count,
                "formal": formation_count + confirmation_count,
                "negative_gates": negative_count,
                "negative": negative_count,
                "total": len(parsed),
            }
            for key, expected_value in normalized_counts.items():
                if key in observed_counts and observed_counts[key] != expected_value:
                    errors.append(
                        f"expected_log_counts.{key}={expected_value}, "
                        f"but expected_logs paths classify as {observed_counts[key]}"
                    )

    expected_paths = [path for _, path in parsed]
    duplicate_paths = sorted(
        {
            str(path)
            for path in expected_paths
            if expected_paths.count(path) > 1
        }
    )
    if duplicate_paths:
        errors.append(f"duplicate expected raw-log paths: {duplicate_paths}")

    expected_ids = [run_id for run_id, _ in parsed if run_id is not None]
    duplicate_expected_ids = sorted(
        {run_id for run_id in expected_ids if expected_ids.count(run_id) > 1}
    )
    if duplicate_expected_ids:
        errors.append(f"duplicate expected run_ids: {duplicate_expected_ids}")

    raw_dir_value = (
        manifest.get("raw_log_dir")
        or manifest.get("raw_logs_dir")
        or archive_config.get("raw_log_dir")
    )
    if raw_dir_value is not None:
        try:
            raw_dir = _log_path(str(raw_dir_value), repo_root, experiment_root)
        except VerificationError as exc:
            errors.extend(exc.errors)
            raw_dir = experiment_root / "raw"
    else:
        raw_dir = experiment_root / "raw"
        if expected_paths and not all(_is_within(path, raw_dir) for path in expected_paths):
            common = Path(os.path.commonpath([str(path.parent) for path in expected_paths]))
            raw_dir = common if _is_within(common, experiment_root) else experiment_root / "raw"

    actual_paths = (
        {_resolved(path) for path in raw_dir.rglob("*.json") if path.is_file()}
        if raw_dir.is_dir()
        else set()
    )
    expected_set = set(expected_paths)
    if len(actual_paths) != len(entries):
        errors.append(
            f"raw-log cardinality mismatch: expected {len(entries)}, found {len(actual_paths)}"
        )
    for missing in sorted(expected_set - actual_paths, key=lambda path: str(path).casefold()):
        errors.append(f"expected raw log missing: {missing}")
    for unexpected in sorted(actual_paths - expected_set, key=lambda path: str(path).casefold()):
        errors.append(f"unexpected raw log: {unexpected}")

    entered_count = 0
    not_entered_count = 0
    observed_ids: set[str] = set()
    for expected_id, path in parsed:
        if not path.is_file():
            continue
        try:
            record = load_json(path)
        except VerificationError as exc:
            errors.extend(exc.errors)
            continue
        if not isinstance(record, Mapping):
            errors.append(f"raw log must be a JSON object: {path}")
            continue
        run_id = record.get("run_id")
        status = record.get("status")
        if not isinstance(run_id, str) or not run_id.strip():
            errors.append(f"raw log has no non-empty run_id: {path}")
        else:
            if expected_id is not None and run_id != expected_id:
                errors.append(
                    f"raw log run_id mismatch: {path}: expected {expected_id}, got {run_id}"
                )
            if run_id in observed_ids:
                errors.append(f"duplicate raw-log run_id: {run_id}")
            observed_ids.add(run_id)
        if not isinstance(status, str) or not status.strip():
            errors.append(f"raw log has no non-empty status: {path}")
            continue
        is_formal_log = any(
            family in path.as_posix()
            for family in ("DH-PILOT-01-F", "DH-PILOT-01-R")
        )
        if is_formal_log and status.strip() not in {"ENTERED", "NOT_ENTERED"}:
            errors.append(
                f"invalid formal raw-log status: {path}: {status!r}; "
                "expected ENTERED or NOT_ENTERED"
            )
        if _status_is_entered(status):
            entered_count += 1
            missing_fields = [
                field_name
                for field_name in ENTERED_REQUIRED_FIELDS
                if field_name not in record or record[field_name] is None
            ]
            if missing_fields:
                errors.append(
                    f"entered raw log missing fields: {path}: {missing_fields}"
                )
            trajectory_hash = record.get("trajectory_hash")
            if trajectory_hash is not None and (
                not isinstance(trajectory_hash, str)
                or not SHA256_RE.fullmatch(trajectory_hash)
            ):
                errors.append(
                    f"entered raw log has invalid lowercase trajectory_hash: {path}"
                )
            for list_field in ("events", "candidates", "attempts", "settlements"):
                if list_field in record and not isinstance(record[list_field], list):
                    errors.append(f"entered raw log field {list_field} must be a list: {path}")
            if "hard_account" in record and not isinstance(record["hard_account"], Mapping):
                errors.append(f"entered raw log hard_account must be an object: {path}")
            if "anchors" in record and not isinstance(record["anchors"], (list, Mapping)):
                errors.append(f"entered raw log anchors must be a list or object: {path}")
        else:
            not_entered_count += 1
    _raise_errors(errors)
    return {
        "expected_log_count": len(entries),
        "actual_log_count": len(actual_paths),
        "entered_count": entered_count,
        "not_entered_count": not_entered_count,
    }


def _frozen_hash_entries(value: Any) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    errors: list[str] = []
    if isinstance(value, Mapping):
        iterable: Iterable[tuple[Any, Any]] = value.items()
        for raw_path, raw_hash in iterable:
            if isinstance(raw_hash, Mapping):
                raw_hash = raw_hash.get("sha256") or raw_hash.get("hash")
            entries.append((str(raw_path), str(raw_hash) if raw_hash is not None else ""))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            if isinstance(item, str):
                match = re.fullmatch(r"([0-9a-f]{64})  (.+)", item)
                if not match:
                    errors.append(f"frozen_file_hashes[{index}] is malformed")
                else:
                    entries.append((match.group(2), match.group(1)))
            elif isinstance(item, Mapping):
                raw_path = item.get("path") or item.get("file") or item.get("relative_path")
                raw_hash = item.get("sha256") or item.get("hash")
                if raw_path is None or raw_hash is None:
                    errors.append(
                        f"frozen_file_hashes[{index}] needs path/file and sha256/hash"
                    )
                else:
                    entries.append((str(raw_path), str(raw_hash)))
            else:
                errors.append(
                    f"frozen_file_hashes[{index}] must be a string or object"
                )
    else:
        errors.append("frozen_file_hashes must be an object or list")
    _raise_errors(errors)
    return entries


def verify_frozen_file_hashes(
    manifest: Mapping[str, Any], repo_root: Path, experiment_root: Path
) -> dict[str, Any]:
    """Compare optional frozen_file_hashes entries with current file bytes."""

    if "frozen_file_hashes" not in manifest:
        return {"file_count": 0, "status": "not declared"}
    raw_entries = _frozen_hash_entries(manifest["frozen_file_hashes"])
    errors: list[str] = []
    seen: set[Path] = set()
    matches = 0
    for raw_path, expected_hash in raw_entries:
        try:
            path = _archive_path(raw_path, repo_root, experiment_root)
        except VerificationError as exc:
            errors.extend(exc.errors)
            continue
        if path in seen:
            errors.append(f"duplicate frozen_file_hashes path: {raw_path}")
            continue
        seen.add(path)
        if not SHA256_RE.fullmatch(expected_hash):
            errors.append(
                f"invalid lowercase frozen SHA-256 for {raw_path}: {expected_hash}"
            )
            continue
        if not path.is_file():
            errors.append(f"frozen file missing: {raw_path}")
            continue
        actual_hash = sha256_file(path)
        if actual_hash != expected_hash:
            errors.append(
                f"frozen hash mismatch: {raw_path}: expected {expected_hash}, got {actual_hash}"
            )
        else:
            matches += 1
    _raise_errors(errors)
    return {"file_count": len(raw_entries), "matches": matches}


def _experiment_root(
    manifest: Mapping[str, Any], manifest_path: Path, repo_root: Path
) -> Path:
    declared = manifest.get("experiment_root") or manifest.get("archive_root")
    if declared is not None:
        return _repo_path(str(declared), repo_root)
    if manifest_path.parent.name.lower() == "frozen":
        return _resolved(manifest_path.parent.parent)
    return _resolved(manifest_path.parent)


def _canonical_formal_manifest_path(repo_root: Path) -> Path:
    return _resolved(
        repo_root / "experiments/mcsk_v0/frozen/dh-pilot-01-v1.json"
    )


def _is_canonical_formal_manifest(manifest_path: Path, repo_root: Path) -> bool:
    """Identify the formal preregistration by its immutable archive location.

    This intentionally does not trust ``batch_id`` or any other manifest field:
    those fields are precisely what the code-anchored validator must check.
    """

    return _resolved(manifest_path) == _canonical_formal_manifest_path(repo_root)


def verify_formal_manifest_contract(
    manifest: Mapping[str, Any], manifest_path: Path, repo_root: Path
) -> dict[str, Any]:
    """Run the experiment's code-anchored validator for the canonical manifest."""

    if not _is_canonical_formal_manifest(manifest_path, repo_root):
        return {"required": False, "reason": "non-canonical manifest path"}

    package_root = _resolved(repo_root / "experiments/mcsk_v0/mcsk_v0")
    init_path = package_root / "__init__.py"
    batch_path = package_root / "batch.py"
    missing = [str(path) for path in (init_path, batch_path) if not path.is_file()]
    if missing:
        raise VerificationError(
            f"formal manifest contract validator code missing: {missing}"
        )

    # Load under an archive-specific package name so a verifier embedded in a
    # test process cannot accidentally reuse a cached mcsk_v0 package from a
    # different repository root.
    package_name = (
        "_mcsk_archive_contract_"
        + sha256_bytes(str(package_root).encode("utf-8"))[:12]
    )
    package_spec = importlib.util.spec_from_file_location(
        package_name,
        init_path,
        submodule_search_locations=[str(package_root)],
    )
    batch_name = f"{package_name}.batch"
    batch_spec = importlib.util.spec_from_file_location(batch_name, batch_path)
    if (
        package_spec is None
        or package_spec.loader is None
        or batch_spec is None
        or batch_spec.loader is None
    ):
        raise VerificationError(
            f"cannot load formal manifest contract validator: {batch_path}"
        )

    package_module = importlib.util.module_from_spec(package_spec)
    batch_module = importlib.util.module_from_spec(batch_spec)
    sys.modules[package_name] = package_module
    sys.modules[batch_name] = batch_module
    try:
        package_spec.loader.exec_module(package_module)
        batch_spec.loader.exec_module(batch_module)
        counts = batch_module.validate_main_manifest(manifest)
    except Exception as exc:
        raise VerificationError(
            f"canonical formal manifest fails code-anchored validation: {exc}"
        ) from exc
    finally:
        for loaded_name in tuple(sys.modules):
            if loaded_name == package_name or loaded_name.startswith(package_name + "."):
                sys.modules.pop(loaded_name, None)

    return {
        "required": True,
        "validator": _repo_relative(batch_path, repo_root),
        "expected_log_counts": counts,
    }


def verify_acceptance_artifacts(
    manifest: Mapping[str, Any],
    manifest_path: Path,
    experiment_root: Path,
    repo_root: Path,
) -> dict[str, Any]:
    """Require E5 artifacts and independently recompute their exact content."""

    transaction_marker = experiment_root / "results/.e5-acceptance.transaction.json"

    def reject_incomplete_transaction() -> None:
        if transaction_marker.exists() or transaction_marker.is_symlink():
            raise VerificationError(
                "incomplete or uncertain E5 acceptance transaction marker exists: "
                f"{transaction_marker}"
            )

    # Check on both sides of the artifact read/recompute window.  The marker is
    # also the writer's lock, so this fails closed if verification overlaps an
    # incomplete three-file commit.
    reject_incomplete_transaction()

    if (
        manifest.get("batch_id") != "DH-PILOT-01-v1"
        and not _is_canonical_formal_manifest(manifest_path, repo_root)
    ):
        return {"required": False, "reason": "non-formal fixture"}
    artifact_names = (
        "codex-acceptance.json",
        "candidate-ledger.json",
        "hard-account-summary.json",
    )
    artifact_paths = {name: experiment_root / "results" / name for name in artifact_names}
    missing = [str(path) for path in artifact_paths.values() if not path.is_file()]
    if missing:
        raise VerificationError(f"required E5 acceptance artifact missing: {missing}")

    audit_module_path = experiment_root / "tools/audit_results.py"
    if not audit_module_path.is_file():
        raise VerificationError(f"acceptance recomputation tool missing: {audit_module_path}")
    module_name = f"mcsk_acceptance_recompute_{sha256_bytes(str(audit_module_path).encode())[:12]}"
    spec = importlib.util.spec_from_file_location(module_name, audit_module_path)
    if spec is None or spec.loader is None:
        raise VerificationError(f"cannot load acceptance recomputation tool: {audit_module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
        computed = module.build_acceptance_artifacts(
            manifest_path=manifest_path,
            manifest=manifest,
            experiment_root=experiment_root,
            repo_root=repo_root,
        )
    except Exception as exc:
        raise VerificationError(f"independent E5 recomputation failed: {exc}") from exc
    finally:
        sys.modules.pop(module_name, None)

    errors: list[str] = []
    hashes: dict[str, str] = {}
    for name, expected in zip(artifact_names, computed, strict=True):
        path = artifact_paths[name]
        actual = load_json(path)
        if actual != expected:
            errors.append(f"E5 artifact differs from independent recomputation: {path}")
        hashes[name] = sha256_file(path)
    _raise_errors(errors)
    reject_incomplete_transaction()
    acceptance = computed[0]
    return {
        "required": True,
        "artifacts": len(artifact_names),
        "raw_log_count": acceptance.get("raw_log_count"),
        "codex_verdict": acceptance.get("codex_verdict"),
        "sha256": hashes,
    }


def _capture(
    result: VerificationResult,
    name: str,
    function: Callable[[], dict[str, Any]],
) -> None:
    try:
        result.checks[name] = function()
    except VerificationError as exc:
        result.checks[name] = {"ok": False, "error_count": len(exc.errors)}
        result.errors.extend(f"{name}: {error}" for error in exc.errors)
    except (OSError, ValueError, TypeError) as exc:
        result.checks[name] = {"ok": False, "error_count": 1}
        result.errors.append(f"{name}: unexpected verification error: {exc}")


def verify_archive(
    manifest_path: str | os.PathLike[str],
    protected_manifest_path: str | os.PathLike[str],
    report_path: str | os.PathLike[str],
    repo_root: str | os.PathLike[str],
) -> VerificationResult:
    """Run all archive checks and return every diagnostic without early exit."""

    repo = _resolved(Path(repo_root))
    manifest_file = _cli_path(manifest_path, repo)
    protected_file = _cli_path(protected_manifest_path, repo)
    report_file = _cli_path(report_path, repo)
    result = VerificationResult()

    manifest: Mapping[str, Any] | None = None
    try:
        loaded = load_json(manifest_file)
        if not isinstance(loaded, Mapping):
            raise VerificationError(f"archive manifest must be a JSON object: {manifest_file}")
        manifest = loaded
        result.checks["manifest"] = {"path": _repo_relative(manifest_file, repo)}
    except VerificationError as exc:
        result.checks["manifest"] = {"ok": False, "error_count": len(exc.errors)}
        result.errors.extend(f"manifest: {error}" for error in exc.errors)

    manifest_for_checks = manifest or {}
    if _is_canonical_formal_manifest(manifest_file, repo):
        # The canonical path fixes the archive root even when a damaged or
        # adversarial manifest rewrites its self-declared experiment_root.
        experiment = _resolved(repo / "experiments/mcsk_v0")
    else:
        try:
            experiment = _experiment_root(manifest_for_checks, manifest_file, repo)
        except VerificationError as exc:
            result.errors.extend(f"manifest: {error}" for error in exc.errors)
            experiment = manifest_file.parent.parent if manifest_file.parent.name == "frozen" else manifest_file.parent

    _capture(
        result,
        "protected_paths",
        lambda: verify_protected_paths(repo, protected_file, manifest),
    )
    _capture(result, "r7_hashes", lambda: verify_r7_hashes(repo))
    _capture(result, "k4_failure_ledger", lambda: verify_k4_failure_ledger(repo))
    _capture(
        result,
        "text_archive",
        lambda: verify_text_archive(experiment, report_file, repo),
    )
    if manifest is not None:
        _capture(
            result,
            "formal_manifest_contract",
            lambda: verify_formal_manifest_contract(manifest, manifest_file, repo),
        )
        _capture(
            result,
            "raw_logs",
            lambda: verify_raw_logs(manifest, repo, experiment),
        )
        _capture(
            result,
            "frozen_file_hashes",
            lambda: verify_frozen_file_hashes(manifest, repo, experiment),
        )
        _capture(
            result,
            "acceptance_artifacts",
            lambda: verify_acceptance_artifacts(manifest, manifest_file, experiment, repo),
        )
    else:
        result.checks["formal_manifest_contract"] = {
            "ok": False,
            "skipped": "invalid manifest",
        }
        result.checks["raw_logs"] = {"ok": False, "skipped": "invalid manifest"}
        result.checks["frozen_file_hashes"] = {
            "ok": False,
            "skipped": "invalid manifest",
        }
        result.checks["acceptance_artifacts"] = {
            "ok": False,
            "skipped": "invalid manifest",
        }
    return result


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="frozen experiment manifest JSON")
    parser.add_argument(
        "--protected-manifest", required=True, help="protected-path SHA-256 manifest"
    )
    parser.add_argument("--report", required=True, help="archived Markdown result report")
    parser.add_argument("--repo-root", required=True, help="repository root")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    result = verify_archive(
        manifest_path=args.manifest,
        protected_manifest_path=args.protected_manifest,
        report_path=args.report,
        repo_root=args.repo_root,
    )
    if result.ok:
        print(f"PASS verify_archive: {len(result.checks)} checks")
        for name, details in result.checks.items():
            print(f"  {name}: {json.dumps(details, ensure_ascii=False, sort_keys=True)}")
        return 0
    print(
        f"FAIL verify_archive: {len(result.errors)} error(s)",
        file=sys.stderr,
    )
    for error in result.errors:
        print(f"  - {error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
