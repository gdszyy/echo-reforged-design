#!/usr/bin/env python3
"""Read-only final verifier for the complete DH-PILOT-02 archive and report."""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import stat
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EXPERIMENT_ROOT.parents[1]
if str(EXPERIMENT_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT_ROOT))

from auditor import (  # noqa: E402
    ARTIFACT_NAMES,
    AuditFailure,
    audit_archive,
    build_e5_artifacts,
    load_strict_json,
    sha256_file,
)
from tools.e5_integrity import (  # noqa: E402
    BATCH_SUMMARY_NAMES,
    E5IntegrityError,
    require_no_recovery_state,
    require_results_inventory,
    validate_batch_summary_semantics,
)


CANONICAL_MANIFEST = (EXPERIMENT_ROOT / "frozen/dh-pilot-02-v1.json").resolve()
CANONICAL_NEGATIVE = (EXPERIMENT_ROOT / "frozen/negative-gates-v2.json").resolve()
CANONICAL_REPORT = (REPO_ROOT / "docs/theory/mcsk/runs/v0-dh-pilot-02.md").resolve()
PILOT01_REPORT = (REPO_ROOT / "docs/theory/mcsk/runs/v0-dh-pilot-01.md").resolve()
K5_NON_R7_READING = (REPO_ROOT / "docs/theory/mcsk/k5-owner-review-audit.md").resolve()
BASELINE_TOOL = EXPERIMENT_ROOT / "tools/capture_pilot01_baseline.py"
BASELINE = EXPERIMENT_ROOT / "frozen/pilot-01-baseline.json"
BASELINE_SHA = EXPERIMENT_ROOT / "frozen/pilot-01-archive.sha256"
PROTOCOL = EXPERIMENT_ROOT / "frozen/protocol-preregistration.json"
EXPECTED_PROTOCOL_FILE_SHA256 = "46e0844dfd515eb8e91a307e43d6ff5bd3848e0bb78539b716be1309cc9fdba8"
EXPECTED_PROTOCOL_PAYLOAD_SHA256 = "9d44ebacbc0d82ff705671eb1fd2b0650c0e95153c52a1203801a2e7b2b3c778"
EXPECTED_PROTOCOL_SOURCE_SHA256 = "822d59cad29fae33c60ed2240c4fe3ffcd1e00a55fdabc09d757259e0e721575"
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
CONFLICT_RE = re.compile(r"^(<<<<<<<|=======|>>>>>>>)", re.MULTILINE)
TABLE_SEPARATOR_RE = re.compile(r"^\s*\|(?:\s*:?-{3,}:?\s*\|){2,}\s*$", re.MULTILINE)

REQUIRED_REPORT_FRAGMENTS = (
    "归档完成判定",
    "机制判定",
    "最早失效点",
    "限制",
    "下一批建议",
    "硬账终表",
    "逐运行哈希",
    "第一批",
    "保持不变",
    "DH-PILOT-01",
    "PASS",
    "FAIL",
    "INCONCLUSIVE",
    "NOT ENTERED",
    "E0",
    "E1",
    "E2",
    "E3",
    "E4",
    "E5",
    "r7",
    "6/6",
    "K4",
    "K5",
    "41/41",
    "409",
    "30",
    "46",
    "2,354",
    "1,280",
    "1,024",
    "实验完成不等于机制通过",
    "生产实现",
)


class VerificationError(RuntimeError):
    """Final evidence does not reproduce exactly."""


def _load_baseline_tool() -> Any:
    name = f"mcsk_pilot02_baseline_check_{sha256_file(BASELINE_TOOL)[:12]}"
    spec = importlib.util.spec_from_file_location(name, BASELINE_TOOL)
    if spec is None or spec.loader is None:
        raise VerificationError("cannot load pilot-01 baseline checker")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    return module


def _verify_first_archive() -> dict[str, Any]:
    module = _load_baseline_tool()
    result = module.check(REPO_ROOT, BASELINE, BASELINE_SHA)
    if result.get("status") != "PASS" or result.get("file_count") != 450:
        raise VerificationError("pilot-01 read-only baseline failed")
    return result


def _verify_protocol() -> dict[str, Any]:
    if sha256_file(PROTOCOL) != EXPECTED_PROTOCOL_FILE_SHA256:
        raise VerificationError("protocol preregistration file hash changed")
    snapshot = load_strict_json(PROTOCOL)
    if snapshot.get("snapshot_payload_sha256") != EXPECTED_PROTOCOL_PAYLOAD_SHA256:
        raise VerificationError("protocol preregistration payload hash changed")
    if snapshot.get("source", {}).get("sha256") != EXPECTED_PROTOCOL_SOURCE_SHA256:
        raise VerificationError("frozen protocol source hash changed")
    source_relative = snapshot.get("source", {}).get("path")
    if not isinstance(source_relative, str):
        raise VerificationError("frozen protocol source path is missing")
    source_path = (REPO_ROOT / source_relative).resolve()
    try:
        source_path.relative_to(EXPERIMENT_ROOT.resolve())
    except ValueError as exc:
        raise VerificationError("frozen protocol source path leaves the isolated experiment") from exc
    if not source_path.is_file() or sha256_file(source_path) != EXPECTED_PROTOCOL_SOURCE_SHA256:
        raise VerificationError("current protocol.py bytes differ from the preregistered source hash")
    expected = snapshot.get("expected_logs", {})
    random = snapshot.get("random_conditions", {})
    matrix = snapshot.get("matrix", {})
    if expected.get("total") != 2354 or matrix.get("pair_edge_total") != 1280 or random.get("total_scalars") != 1024:
        raise VerificationError("protocol frozen cardinalities changed")
    if len(expected.get("entries", [])) != 2354:
        raise VerificationError("protocol no longer contains all expected log entries")
    if len(expected.get("comparison_entries", [])) != 1280:
        raise VerificationError("protocol no longer contains all comparison entries")
    if len(random.get("named_scalar_certificates", {})) != 1024:
        raise VerificationError("protocol no longer contains all random scalar certificates")
    return {
        "status": "PASS",
        "file_sha256": EXPECTED_PROTOCOL_FILE_SHA256,
        "payload_sha256": EXPECTED_PROTOCOL_PAYLOAD_SHA256,
        "source_sha256": EXPECTED_PROTOCOL_SOURCE_SHA256,
        "raw_logs": 2354,
        "pair_edges": 1280,
        "random_scalars": 1024,
    }


def _expected_frozen_paths(manifest: Mapping[str, Any]) -> set[str]:
    paths: list[Path] = []
    for relative_root in ("mcsk_v0_pilot_02", "auditor", "tools", "tests"):
        root = EXPERIMENT_ROOT / relative_root
        if not root.is_dir():
            raise VerificationError(f"frozen implementation directory is missing: {root}")
        paths.extend(
            path
            for path in root.rglob("*.py")
            if path.is_file() and "__pycache__" not in path.parts and path.suffix.casefold() != ".pyc"
        )
    required = (
        EXPERIMENT_ROOT / "README.md",
        EXPERIMENT_ROOT / "auditor/README.md",
        PROTOCOL,
        BASELINE,
        BASELINE_SHA,
        CANONICAL_NEGATIVE,
    )
    missing = [path for path in required if not path.is_file()]
    if missing:
        raise VerificationError(f"required frozen implementation input is missing: {missing[0]}")
    paths.extend(required)
    return {
        path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
        for path in paths
    }


def _verify_frozen_files(manifest: Mapping[str, Any]) -> dict[str, Any]:
    mapping = manifest.get("frozen_file_hashes")
    if not isinstance(mapping, Mapping) or not mapping:
        raise VerificationError("formal manifest lacks frozen_file_hashes")
    expected_paths = _expected_frozen_paths(manifest)
    actual_paths = {str(relative).replace("\\", "/") for relative in mapping}
    if actual_paths != expected_paths:
        raise VerificationError(
            "formal frozen implementation set is not the exact closed file set: "
            f"missing={sorted(expected_paths - actual_paths)[:10]}, "
            f"extra={sorted(actual_paths - expected_paths)[:10]}"
        )
    allowed = EXPERIMENT_ROOT.resolve()
    for relative, digest in mapping.items():
        path = (REPO_ROOT / str(relative)).resolve()
        try:
            path.relative_to(allowed)
        except ValueError as exc:
            raise VerificationError(f"frozen path leaves V2 boundary: {relative}") from exc
        if (
            not isinstance(digest, str)
            or re.fullmatch(r"[0-9a-f]{64}", digest) is None
            or not path.is_file()
            or path.is_symlink()
            or sha256_file(path) != digest
        ):
            raise VerificationError(f"frozen implementation file changed: {relative}")
    for path in (CANONICAL_MANIFEST, CANONICAL_NEGATIVE, PROTOCOL, BASELINE, BASELINE_SHA):
        if path.stat().st_mode & WRITE_MASK:
            raise VerificationError(f"frozen evidence file is writable: {path.name}")
    return {
        "status": "PASS",
        "file_count": len(mapping),
        "exact_closed_set": True,
        "auditor_readme_bound": True,
    }


def _verify_acceptance_integrity(
    rebuilt: Mapping[str, Mapping[str, Any]],
    result: Any,
) -> dict[str, Any]:
    acceptance = rebuilt["codex-acceptance.json"]
    archive_verdict = acceptance.get("archive_completion_verdict")
    mechanism_verdict = acceptance.get("mechanism_verdict")
    if archive_verdict != "PASS":
        raise VerificationError(
            f"archive completion/integrity verdict is not PASS: {archive_verdict!r}"
        )
    if mechanism_verdict not in {"PASS", "FAIL", "INCONCLUSIVE"}:
        raise VerificationError(f"mechanism verdict is outside the allowed final vocabulary: {mechanism_verdict!r}")
    if acceptance.get("codex_verdict") != mechanism_verdict:
        raise VerificationError("codex_verdict differs from the separately reported mechanism verdict")
    if acceptance.get("archive_integrity_failures") != []:
        raise VerificationError("archive completion PASS coexists with archive integrity failures")
    if acceptance.get("mechanism_failures") != result.failures:
        raise VerificationError("reported mechanism failures differ from independent comparison evidence")
    comparison_failures = [
        row for row in result.comparisons if row.get("verdict") == "FAIL"
    ]
    if acceptance.get("comparison_failures") != comparison_failures:
        raise VerificationError("reported comparison failures differ from independent reconstruction")
    if acceptance.get("raw_log_count") != 2354 or len(result.raw_hashes) != 2354:
        raise VerificationError("acceptance does not contain all 2,354 raw logs")
    expected_counts = {
        "formation": 32,
        "confirmation_superset": 2304,
        "negative_gates": 18,
    }
    if acceptance.get("raw_log_counts") != expected_counts:
        raise VerificationError("acceptance raw batch counts differ from the frozen 32/2,304/18 matrix")
    counterfactual = rebuilt["counterfactual-stage-contribution.json"]
    if counterfactual.get("pair_count") != 1280 or len(result.comparisons) != 1280:
        raise VerificationError("independent comparison reconstruction is not exactly 1,280 within-block edges")
    random_index = rebuilt["random-condition-index.json"]
    if random_index.get("scalar_count") != 1024 or len(random_index.get("conditions", {})) != 1024:
        raise VerificationError("random-condition artifact is not the complete 1,024-scalar index")
    run_hashes = rebuilt["run-hash-index.json"]
    if (
        run_hashes.get("raw_log_count") != 2354
        or len(run_hashes.get("raw_log_sha256_by_repo_relative_path", {})) != 2354
        or len(run_hashes.get("batch_summary_sha256_by_repo_relative_path", {})) != 3
    ):
        raise VerificationError("run-hash artifact is not the exact raw/summary hash inventory")
    negative = rebuilt["negative-gate-summary.json"]
    if negative.get("record_count") != 18 or negative.get("all_18_intercepted") is not True:
        raise VerificationError("negative-gate artifact does not independently pass all 18 injections")
    return {
        "status": "PASS",
        "archive_completion_verdict": archive_verdict,
        "mechanism_verdict": mechanism_verdict,
        "raw_logs": 2354,
        "pair_edges": 1280,
        "random_scalars": 1024,
    }


def _verify_artifacts(manifest_path: Path) -> tuple[dict[str, Any], Any, dict[str, dict[str, Any]]]:
    result = audit_archive(
        manifest_path=manifest_path,
        experiment_root=EXPERIMENT_ROOT,
        repo_root=REPO_ROOT,
    )
    summary_integrity = validate_batch_summary_semantics(result, EXPERIMENT_ROOT)
    rebuilt = build_e5_artifacts(result)
    integrity = _verify_acceptance_integrity(rebuilt, result)
    hashes: dict[str, str] = {}
    for name in ARTIFACT_NAMES:
        path = EXPERIMENT_ROOT / "results" / name
        if not path.is_file():
            raise VerificationError(f"E5 artifact missing: {name}")
        existing = load_strict_json(path)
        if existing != rebuilt[name]:
            raise VerificationError(f"E5 artifact differs from independent rebuild: {name}")
        expected_bytes = (
            json.dumps(
                rebuilt[name],
                ensure_ascii=False,
                sort_keys=False,
                indent=2,
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
        if path.read_bytes() != expected_bytes:
            raise VerificationError(f"E5 artifact bytes differ from the deterministic writer: {name}")
        hashes[name] = sha256_file(path)
    return {
        "status": "PASS",
        "artifact_count": len(ARTIFACT_NAMES),
        "artifact_sha256": hashes,
        "raw_log_count": len(result.raw_hashes),
        "archive_completion_verdict": integrity["archive_completion_verdict"],
        "mechanism_verdict": integrity["mechanism_verdict"],
        "codex_verdict": rebuilt["codex-acceptance.json"].get("codex_verdict"),
        "batch_summary_integrity": summary_integrity,
    }, result, rebuilt


def _local_links(report_path: Path, text: str) -> dict[str, Any]:
    checked = 0
    resolved_targets: set[str] = set()
    for raw_target in LINK_RE.findall(text):
        target = raw_target.strip()
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target = target.strip("<>").split("#", 1)[0]
        if not target:
            continue
        resolved = (report_path.parent / target).resolve()
        try:
            resolved.relative_to(REPO_ROOT.resolve())
        except ValueError as exc:
            raise VerificationError(f"report link leaves repository: {raw_target}") from exc
        if not resolved.exists():
            raise VerificationError(f"report local link is broken: {raw_target}")
        checked += 1
        resolved_targets.add(resolved.as_posix())
    return {
        "status": "PASS",
        "checked": checked,
        "resolved_targets": sorted(resolved_targets),
    }


def _required_report_targets() -> set[str]:
    targets = {
        EXPERIMENT_ROOT / "results" / name
        for name in (*BATCH_SUMMARY_NAMES, *ARTIFACT_NAMES)
    }
    targets.update(
        {
            EXPERIMENT_ROOT / "raw/DH-PILOT-02-F",
            EXPERIMENT_ROOT / "raw/DH-PILOT-02-R",
            EXPERIMENT_ROOT / "raw/E4-NEGATIVE-GATES",
            CANONICAL_MANIFEST,
            CANONICAL_NEGATIVE,
            PROTOCOL,
            BASELINE,
            BASELINE_SHA,
            PILOT01_REPORT,
            K5_NON_R7_READING,
        }
    )
    return {path.resolve().as_posix() for path in targets}


def _verify_text(
    report_path: Path,
    *,
    fingerprints: Mapping[str, str],
    mechanism_verdict: str,
) -> dict[str, Any]:
    if not report_path.is_file():
        raise VerificationError("pilot-02 report is missing")
    paths = [
        path
        for path in EXPERIMENT_ROOT.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and path.suffix.casefold() in {".py", ".json", ".md", ".sha256"}
    ]
    paths.append(report_path)
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise VerificationError(f"non-UTF-8 text file: {path}") from exc
        if "\ufffd" in text:
            raise VerificationError(f"replacement character in text file: {path}")
        if CONFLICT_RE.search(text):
            raise VerificationError(f"merge conflict marker in text file: {path}")
    report_text = report_path.read_text(encoding="utf-8", errors="strict")
    links = _local_links(report_path, report_text)
    missing_fragments = [fragment for fragment in REQUIRED_REPORT_FRAGMENTS if fragment not in report_text]
    if missing_fragments:
        raise VerificationError(
            f"report lacks required completion/interpretation content: {missing_fragments[:5]}"
        )
    if "non-r7" not in report_text:
        raise VerificationError("report does not identify K5 as a non-r7 required reading")
    if re.search(r"归档完成判定[^\n]{0,160}PASS", report_text) is None:
        raise VerificationError("report does not state archive completion PASS separately")
    if re.search(
        rf"机制判定[^\n]{{0,160}}{re.escape(mechanism_verdict)}",
        report_text,
    ) is None:
        raise VerificationError("report mechanism verdict differs from independent E5")
    table_count = len(TABLE_SEPARATOR_RE.findall(report_text))
    if table_count < 3:
        raise VerificationError("report must contain at least three auditable Markdown tables")
    required_targets = _required_report_targets()
    linked_targets = set(links["resolved_targets"])
    missing_targets = sorted(required_targets - linked_targets)
    if missing_targets:
        preview = [Path(path).name for path in missing_targets[:8]]
        raise VerificationError(f"report lacks required local evidence links: {preview}")
    malformed_fingerprints = {
        label: digest
        for label, digest in fingerprints.items()
        if re.fullmatch(r"[0-9a-f]{64}", digest) is None
    }
    if malformed_fingerprints:
        raise VerificationError(f"final verifier constructed malformed fingerprints: {malformed_fingerprints}")
    missing_fingerprints = [
        label
        for label, digest in fingerprints.items()
        if label not in report_text or digest not in report_text
    ]
    if missing_fingerprints:
        raise VerificationError(
            f"report lacks required named SHA-256 fingerprints: {missing_fingerprints[:8]}"
        )
    return {
        "status": "PASS",
        "text_files": len(paths),
        "local_links": links["checked"],
        "required_evidence_links": len(required_targets),
        "markdown_tables": table_count,
        "named_fingerprints": len(fingerprints),
    }


def _report_fingerprints(
    manifest: Mapping[str, Any],
    result: Any,
    rebuilt: Mapping[str, Mapping[str, Any]],
    artifact_check: Mapping[str, Any],
) -> dict[str, str]:
    fingerprints: dict[str, str] = {
        "dh-pilot-02-v1.json": sha256_file(CANONICAL_MANIFEST),
        "negative-gates-v2.json": sha256_file(CANONICAL_NEGATIVE),
        "protocol-preregistration.json": EXPECTED_PROTOCOL_FILE_SHA256,
        "protocol_payload_sha256": EXPECTED_PROTOCOL_PAYLOAD_SHA256,
        "protocol_source_sha256": EXPECTED_PROTOCOL_SOURCE_SHA256,
        "pilot-01-baseline.json": sha256_file(BASELINE),
        "pilot-01-archive.sha256": sha256_file(BASELINE_SHA),
        "pilot01_archive_aggregate_sha256": str(result.pilot01_baseline.get("aggregate_sha256")),
        "manifest_payload_sha256": str(manifest.get("manifest_payload_sha256")),
        "raw_log_aggregate_sha256": str(rebuilt["run-hash-index.json"].get("aggregate_sha256")),
        "batch_summary_aggregate_sha256": str(
            rebuilt["run-hash-index.json"].get("batch_summary_aggregate_sha256")
        ),
        "random_conditions_sha256": str(
            rebuilt["random-condition-index.json"].get("conditions_sha256")
        ),
    }
    for name, digest in artifact_check.get("artifact_sha256", {}).items():
        fingerprints[str(name)] = str(digest)
    for relative, digest in result.batch_summary_hashes.items():
        fingerprints[Path(str(relative)).name] = str(digest)
    return dict(sorted(fingerprints.items()))


def verify(manifest_path: Path, report_path: Path) -> dict[str, Any]:
    if manifest_path.resolve() != CANONICAL_MANIFEST or report_path.resolve() != CANONICAL_REPORT:
        raise VerificationError("verification inputs must be the canonical manifest and report")
    manifest = load_strict_json(manifest_path)
    recovery = require_no_recovery_state(EXPERIMENT_ROOT)
    results_inventory = require_results_inventory(
        EXPERIMENT_ROOT,
        ARTIFACT_NAMES,
        phase="FINAL",
    )
    checks: dict[str, Any] = {
        "pilot01_archive": _verify_first_archive(),
        "protocol_preregistration": _verify_protocol(),
        "frozen_implementation": _verify_frozen_files(manifest),
        "recovery_state": recovery,
        "results_inventory": results_inventory,
    }
    artifacts, result, rebuilt = _verify_artifacts(manifest_path)
    checks["independent_e5"] = artifacts
    checks["negative_gates"] = {
        "status": "PASS" if all(row.get("verdict") == "PASS" for row in result.negative_checks) else "FAIL",
        "records": len(result.negative_checks),
    }
    if checks["negative_gates"] != {"status": "PASS", "records": 18}:
        raise VerificationError("not all 18 negative gates were independently verified")
    fingerprints = _report_fingerprints(manifest, result, rebuilt, artifacts)
    checks["text_archive"] = _verify_text(
        report_path,
        fingerprints=fingerprints,
        mechanism_verdict=str(artifacts["mechanism_verdict"]),
    )
    checks["reported_fingerprints"] = {
        "status": "PASS",
        "count": len(fingerprints),
        "sha256": fingerprints,
    }
    checks["r7_k4"] = {
        "status": "PASS",
        "r7": checks["pilot01_archive"]["r7"],
        "k4": checks["pilot01_archive"]["k4"],
    }
    return {
        "schema_version": "mcsk-dh-pilot-02.final-verification.v1",
        "ok": True,
        "archive_completion_verdict": artifacts["archive_completion_verdict"],
        "mechanism_verdict": artifacts["mechanism_verdict"],
        "checks": checks,
    }


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--report", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    try:
        result = verify(Path(args.manifest), Path(args.report))
    except (VerificationError, E5IntegrityError, AuditFailure, OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL final verification: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
