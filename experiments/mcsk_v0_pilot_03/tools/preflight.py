#!/usr/bin/env python3
"""E0 preflight for the isolated DH-PILOT-03 V3 experiment.

``before-freeze`` validates the protocol, source isolation, baselines, optional
archive-verifier commands, and empty formal outputs.  ``after-freeze`` repeats
those checks and validates the immutable formal manifest bindings.  No phase
executes an F, R, or E4 condition.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


sys.dont_write_bytecode = True

EXPERIMENT_RELATIVE = Path("experiments/mcsk_v0_pilot_03")
DEFAULT_PROTOCOL = EXPERIMENT_RELATIVE / "mcsk_v0_pilot_03/protocol.py"
DEFAULT_PROTOCOL_PREREGISTRATION = EXPERIMENT_RELATIVE / "frozen/protocol-preregistration.json"
DEFAULT_MANIFEST = EXPERIMENT_RELATIVE / "frozen/dh-pilot-03-v1.json"
DEFAULT_NEGATIVE = EXPERIMENT_RELATIVE / "frozen/negative-gates-v3.json"
DEFAULT_PRIOR_BASELINE = EXPERIMENT_RELATIVE / "frozen/prior-batches-baseline.json"
DEFAULT_PRIOR_BASELINE_SHA = EXPERIMENT_RELATIVE / "frozen/prior-batches-archive.sha256"
EXPECTED_BATCH_ID = "DH-PILOT-03-v1"
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


class PreflightError(RuntimeError):
    pass


class _DuplicateJSONKey(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise _DuplicateJSONKey(key)
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON constant: {value}")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _resolve(value: str | os.PathLike[str] | Path, repo_root: Path) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (repo_root / path).resolve()


def _repo_relative(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError as exc:
        raise PreflightError(f"path escapes repository: {path}") from exc


def _read_json(path: Path) -> Any:
    try:
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raise ValueError("UTF-8 BOM is forbidden")
        text = raw.decode("utf-8", errors="strict")
        return json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, _DuplicateJSONKey) as exc:
        raise PreflightError(f"strict UTF-8 JSON check failed: {path}") from exc


def _load_tool(path: Path, label: str) -> Any:
    spec = importlib.util.spec_from_file_location(label, path)
    if spec is None or spec.loader is None:
        raise PreflightError(f"cannot load {label}: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[label] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(label, None)
        raise
    return module


def _protocol_check(repo_root: Path, protocol_path: Path, snapshot_path: Path) -> dict[str, Any]:
    if protocol_path != _resolve(DEFAULT_PROTOCOL, repo_root) or snapshot_path != _resolve(DEFAULT_PROTOCOL_PREREGISTRATION, repo_root):
        raise PreflightError("preflight requires canonical protocol source and snapshot paths")
    if not snapshot_path.is_file():
        raise PreflightError("canonical protocol preregistration is mandatory before preflight")
    if snapshot_path.is_symlink() or snapshot_path.stat().st_mode & WRITE_MASK:
        raise PreflightError("protocol preregistration must be a regular read-only file")
    freeze_tool = _load_tool(repo_root / EXPERIMENT_RELATIVE / "tools/freeze_protocol.py", "mcsk_pilot03_preflight_protocol")
    rebuilt = freeze_tool.build_protocol_snapshot(protocol_path)
    result = {
        "source": _repo_relative(protocol_path, repo_root),
        "source_sha256": _sha256_file(protocol_path),
        "derived_counts": rebuilt["derived_counts"],
        "payload_sha256": rebuilt["payload_sha256"],
    }
    snapshot = _read_json(snapshot_path)
    if snapshot != rebuilt:
        raise PreflightError("protocol preregistration differs from independently rebuilt snapshot")
    result["snapshot"] = _repo_relative(snapshot_path, repo_root)
    result["snapshot_file_sha256"] = _sha256_file(snapshot_path)
    return result


def _runtime_static_isolation(experiment_root: Path) -> dict[str, Any]:
    runtime_root = experiment_root / "mcsk_v0_pilot_03"
    files = sorted(runtime_root.glob("*.py"))
    forbidden_imports: list[dict[str, str]] = []
    strict_utf8: dict[str, str] = {}
    for path in files:
        raw = path.read_bytes()
        try:
            source = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise PreflightError(f"runtime source is not strict UTF-8: {path}") from exc
        strict_utf8[path.name] = _sha256_bytes(raw)
        tree = ast.parse(source, filename=str(path))
        for node in ast.walk(tree):
            modules: list[str] = []
            if isinstance(node, ast.Import):
                modules.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.append(node.module)
            for module in modules:
                if module == "mcsk_v0" or module.startswith("mcsk_v0.") or module.startswith("mcsk_v0_pilot_01") or module.startswith("mcsk_v0_pilot_02"):
                    forbidden_imports.append({"file": path.name, "module": module})
    if forbidden_imports:
        raise PreflightError(f"runtime imports old experiment code: {forbidden_imports}")

    engine_source = (runtime_root / "engine.py").read_text(encoding="utf-8")
    engine_tree = ast.parse(engine_source)
    forbidden_parameters = {"label", "overlay", "expected_result", "expected_outcome"}
    leaks: list[dict[str, Any]] = []
    for node in ast.walk(engine_tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names = {argument.arg for argument in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]}
            hit = sorted(names & forbidden_parameters)
            if hit:
                leaks.append({"function": node.name, "parameters": hit})
    if leaks:
        raise PreflightError(f"trajectory generator exposes label/result inputs: {leaks}")
    forbidden_generator_tokens = {"label", "overlay", "expected_result", "expected_outcome", "old_result", "prior_result"}
    generator_reads: list[dict[str, Any]] = []
    for node in ast.walk(engine_tree):
        value: str | None = None
        if isinstance(node, ast.Name):
            value = node.id
        elif isinstance(node, ast.Attribute):
            value = node.attr
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            value = node.value
        if value in forbidden_generator_tokens or (value is not None and value.startswith("expected_result")):
            generator_reads.append({"line": getattr(node, "lineno", None), "token": value})
    if generator_reads:
        raise PreflightError(f"trajectory generator reads forbidden label/expected-result tokens: {generator_reads[:5]}")

    independent_files = sorted((experiment_root / "auditor").rglob("*.py")) + [
        experiment_root / "tools/audit_results.py",
        experiment_root / "tools/e5_integrity.py",
        experiment_root / "tools/audit_formation.py",
        experiment_root / "tools/verify_archive.py",
    ]
    forbidden_auditor_imports: list[dict[str, Any]] = []
    independent_hashes: dict[str, str] = {}

    def forbidden_module(module: str) -> bool:
        normalized = module.lstrip(".")
        return (
            normalized in {
                "batch",
                "engine",
                "negative",
                "run_batch",
                "mcsk_v0_pilot_03.batch",
                "mcsk_v0_pilot_03.engine",
                "mcsk_v0_pilot_03.negative",
                "tools.run_batch",
            }
            or normalized.startswith("mcsk_v0_pilot_01")
            or normalized.startswith("mcsk_v0_pilot_02")
            or normalized == "mcsk_v0"
            or normalized.startswith("mcsk_v0.")
        )

    for path in independent_files:
        if not path.is_file():
            raise PreflightError(f"independent auditor source is unavailable: {path}")
        raw = path.read_bytes()
        try:
            source = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise PreflightError(f"independent auditor source is not strict UTF-8: {path}") from exc
        relative = path.relative_to(experiment_root).as_posix()
        independent_hashes[relative] = _sha256_bytes(raw)
        tree = ast.parse(source, filename=str(path))
        for node in ast.walk(tree):
            modules: list[str] = []
            if isinstance(node, ast.Import):
                modules.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.append(node.module)
            elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "import_module"
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                modules.append(node.args[0].value)
            for module in modules:
                if forbidden_module(module):
                    forbidden_auditor_imports.append({"file": relative, "line": getattr(node, "lineno", None), "module": module})
    if forbidden_auditor_imports:
        raise PreflightError(f"independent auditor imports a producer/old runtime: {forbidden_auditor_imports}")
    return {
        "runtime_files": len(files),
        "strict_utf8_sha256": strict_utf8,
        "old_imports": 0,
        "generator_parameter_leaks": 0,
        "generator_forbidden_reads": 0,
        "independent_auditor_files": len(independent_files),
        "independent_auditor_sha256": dict(sorted(independent_hashes.items())),
        "independent_producer_or_old_runtime_imports": 0,
    }


def _formal_output_check(experiment_root: Path) -> dict[str, Any]:
    for name in ("raw", "results"):
        path = experiment_root / name
        if path.exists():
            raise PreflightError(f"formal output directory must not exist before execution: {name}")
    transaction_artifacts = [
        path.relative_to(experiment_root).as_posix()
        for path in (
            experiment_root / ".batch-locks",
            experiment_root / ".staging",
            experiment_root / "frozen/.dh-pilot-03-freeze.transaction.json",
        )
        if path.exists()
    ]
    frozen = experiment_root / "frozen"
    if frozen.is_dir():
        transaction_artifacts.extend(
            path.relative_to(experiment_root).as_posix()
            for path in frozen.iterdir()
            if path.name.startswith(".dh-pilot-03-freeze-")
        )
    transaction_artifacts.sort()
    if transaction_artifacts:
        raise PreflightError(f"stale formal transaction artifacts exist: {transaction_artifacts}")
    return {"raw_files": 0, "result_files": 0, "transaction_artifacts": []}


def _baseline_check(repo_root: Path, paths: Iterable[Path]) -> dict[str, Any]:
    supplied = list(paths)
    if supplied:
        raise PreflightError("ad-hoc --baseline paths are forbidden; use the canonical captured prior baseline")
    baseline = _resolve(DEFAULT_PRIOR_BASELINE, repo_root)
    sha_manifest = _resolve(DEFAULT_PRIOR_BASELINE_SHA, repo_root)
    for path in (baseline, sha_manifest):
        if path.is_symlink() or not path.is_file() or path.stat().st_mode & WRITE_MASK:
            raise PreflightError(f"canonical prior baseline support must be regular and read-only: {path}")
    capture_tool = _load_tool(
        repo_root / EXPERIMENT_RELATIVE / "tools/capture_prior_baselines.py",
        "mcsk_pilot03_preflight_prior_baseline",
    )
    try:
        recomputed = capture_tool.check(
            repo_root,
            run_verifiers=False,
            verifier_timeout_seconds=300.0,
        )
    except Exception as exc:
        raise PreflightError(f"canonical prior baseline recomputation failed: {exc}") from exc
    recorded = _read_json(baseline)
    verifier = recorded.get("verifier_runs", {}) if isinstance(recorded, Mapping) else {}
    observations = verifier.get("observations", []) if isinstance(verifier, Mapping) else []
    if (
        verifier.get("requested") is not True
        or verifier.get("execution_mode") != "subprocess"
        or verifier.get("all_pass") is not True
        or [row.get("scope_id") for row in observations if isinstance(row, Mapping)] != ["pilot01", "pilot02"]
        or any(not isinstance(row, Mapping) or row.get("verdict") != "PASS" or row.get("exit_code") != 0 for row in observations)
    ):
        raise PreflightError("canonical prior baseline lacks two recorded PASS verifier exits")
    return {
        "json": {"path": _repo_relative(baseline, repo_root), "sha256": _sha256_file(baseline)},
        "sha_manifest": {"path": _repo_relative(sha_manifest, repo_root), "sha256": _sha256_file(sha_manifest)},
        "combined": recomputed["combined"],
        "prior_invariants": recomputed["prior_invariants"],
        "recorded_verifier_scope_ids": ["pilot01", "pilot02"],
        "recorded_verifiers_all_pass": True,
    }


def _run_verifiers(repo_root: Path, commands: Iterable[str]) -> list[dict[str, Any]]:
    evidence: list[dict[str, Any]] = []
    for command in commands:
        completed = subprocess.run(
            command,
            cwd=repo_root,
            shell=True,
            text=True,
            encoding="utf-8",
            errors="strict",
            capture_output=True,
            check=False,
        )
        row = {
            "command": command,
            "returncode": completed.returncode,
            "stdout_sha256": _sha256_bytes(completed.stdout.encode("utf-8")),
            "stderr_sha256": _sha256_bytes(completed.stderr.encode("utf-8")),
        }
        evidence.append(row)
        if completed.returncode != 0:
            raise PreflightError(f"archive verifier failed: {row}")
    return evidence


def _manifest_check(repo_root: Path, manifest_path: Path, baseline_evidence: Mapping[str, Any]) -> dict[str, Any]:
    experiment_root = repo_root / EXPERIMENT_RELATIVE
    if manifest_path != _resolve(DEFAULT_MANIFEST, repo_root):
        raise PreflightError("after-freeze preflight requires the canonical formal manifest")
    if not manifest_path.is_file():
        raise PreflightError(f"formal manifest is unavailable: {manifest_path}")
    if manifest_path.stat().st_mode & WRITE_MASK:
        raise PreflightError("formal manifest must be read-only")
    runner = _load_tool(experiment_root / "tools/run_batch.py", "mcsk_pilot03_preflight_bootstrap")
    try:
        manifest, negative_manifest = runner.bootstrap(manifest_path)
    except Exception as exc:
        raise PreflightError(f"stdlib-only formal bootstrap failed: {exc}") from exc
    if str(experiment_root) not in sys.path:
        sys.path.insert(0, str(experiment_root))
    from mcsk_v0_pilot_03.batch import validate_main_manifest, validate_negative_manifest, verify_frozen_files
    from mcsk_v0_pilot_03.protocol import EXPECTED_RESULT_NAMES

    counts = validate_main_manifest(manifest)
    verify_frozen_files(manifest, repo_root)
    validate_negative_manifest(manifest, negative_manifest)
    bound = manifest.get("prior_baseline", {})
    expected_baseline = baseline_evidence["json"]
    expected_sha = baseline_evidence["sha_manifest"]
    if (
        not isinstance(bound, Mapping)
        or bound.get("json_path") != expected_baseline["path"]
        or bound.get("json_sha256") != expected_baseline["sha256"]
        or bound.get("sha_manifest_path") != expected_sha["path"]
        or bound.get("sha_manifest_sha256") != expected_sha["sha256"]
        or bound.get("combined_aggregate_sha256") != baseline_evidence["combined"]["aggregate_sha256"]
        or bound.get("verifiers_all_pass") is not True
    ):
        raise PreflightError("formal manifest mandatory prior_baseline binding differs from canonical evidence")
    if manifest.get("expected_results") != list(EXPECTED_RESULT_NAMES):
        raise PreflightError("formal result inventory drifted")
    return {
        "path": _repo_relative(manifest_path, repo_root),
        "file_sha256": _sha256_file(manifest_path),
        "counts": counts,
        "frozen_files": len(manifest["frozen_file_hashes"]),
        "baseline_bindings": 2,
        "expected_results": len(EXPECTED_RESULT_NAMES),
    }


def _frozen_phase_check(*, phase: str, experiment_root: Path) -> None:
    frozen = experiment_root / "frozen"
    if frozen.is_symlink() or not frozen.is_dir():
        raise PreflightError("canonical frozen directory is unavailable or linked")
    actual = {path.name for path in frozen.iterdir()}
    expected = {
        "protocol-preregistration.json",
        "prior-batches-baseline.json",
        "prior-batches-archive.sha256",
    }
    if phase == "after-freeze":
        expected |= {"dh-pilot-03-v1.json", "negative-gates-v3.json"}
    if actual != expected:
        raise PreflightError(f"{phase} frozen directory inventory mismatch: {sorted(actual)}")


def run_preflight(
    *,
    phase: str,
    repo_root: Path,
    protocol_path: Path,
    protocol_preregistration: Path,
    manifest_path: Path,
    baseline_paths: Iterable[Path] = (),
    verifier_commands: Iterable[str] = (),
) -> dict[str, Any]:
    if phase not in {"before-freeze", "after-freeze"}:
        raise PreflightError(f"unknown preflight phase: {phase}")
    repo_root = repo_root.resolve()
    experiment_root = _resolve(EXPERIMENT_RELATIVE, repo_root)
    protocol_path = _resolve(protocol_path, repo_root)
    snapshot_path = _resolve(protocol_preregistration, repo_root)
    manifest_path = _resolve(manifest_path, repo_root)
    if manifest_path != _resolve(DEFAULT_MANIFEST, repo_root):
        raise PreflightError("preflight requires the canonical formal manifest path")
    baseline_evidence = _baseline_check(repo_root, baseline_paths)
    _frozen_phase_check(phase=phase, experiment_root=experiment_root)
    checks: dict[str, Any] = {
        "protocol": _protocol_check(repo_root, protocol_path, snapshot_path),
        "runtime_isolation": _runtime_static_isolation(experiment_root),
        "formal_outputs": _formal_output_check(experiment_root),
        "prior_baseline": baseline_evidence,
        "archive_verifiers": _run_verifiers(repo_root, verifier_commands),
    }
    if phase == "before-freeze":
        if manifest_path.exists():
            raise PreflightError("before-freeze phase refuses a pre-existing formal manifest")
    else:
        checks["manifest"] = _manifest_check(repo_root, manifest_path, baseline_evidence)
    return {
        "schema_version": "mcsk-dh-pilot-03.preflight.v1",
        "batch_id": EXPECTED_BATCH_ID,
        "phase": phase,
        "formal_conditions_executed": False,
        "checks": checks,
    }


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("before-freeze", "after-freeze"), required=True)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--protocol-preregistration", type=Path, default=DEFAULT_PROTOCOL_PREREGISTRATION)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--baseline", action="append", type=Path, default=[])
    parser.add_argument("--verifier-command", action="append", default=[])
    parser.add_argument("--summary", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    report = run_preflight(
        phase=args.phase,
        repo_root=args.repo_root,
        protocol_path=args.protocol,
        protocol_preregistration=args.protocol_preregistration,
        manifest_path=args.manifest,
        baseline_paths=args.baseline,
        verifier_commands=args.verifier_command,
    )
    if args.summary:
        counts = report["checks"]["protocol"]["derived_counts"]
        print(json.dumps({"phase": report["phase"], "counts": counts, "baseline_files": 2, "verifiers": len(report["checks"]["archive_verifiers"])}, sort_keys=True))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
