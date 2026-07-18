#!/usr/bin/env python3
"""Two-phase E0 preflight for the isolated DH-PILOT-02 experiment.

``before-freeze`` proves the pilot-01 baseline is unchanged, validates the
data-only protocol, inventories implementation hashes, and requires empty
formal output directories.  ``after-freeze`` repeats those checks and binds a
write-once formal manifest to the implementation/protocol/baseline evidence.
The tool never executes the engine and never reads V2 raw/result content.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


sys.dont_write_bytecode = True


EXPERIMENT_RELATIVE = Path("experiments/mcsk_v0_pilot_02")
DEFAULT_BASELINE = EXPERIMENT_RELATIVE / "frozen/pilot-01-baseline.json"
DEFAULT_BASELINE_SHA = EXPERIMENT_RELATIVE / "frozen/pilot-01-archive.sha256"
DEFAULT_PROTOCOL = EXPERIMENT_RELATIVE / "mcsk_v0_pilot_02/protocol.py"
DEFAULT_PROTOCOL_PREREGISTRATION = EXPERIMENT_RELATIVE / "frozen/protocol-preregistration.json"
DEFAULT_MANIFEST = EXPERIMENT_RELATIVE / "frozen/dh-pilot-02-v1.json"
CAPTURE_TOOL = EXPERIMENT_RELATIVE / "tools/capture_pilot01_baseline.py"
FREEZE_TOOL = EXPERIMENT_RELATIVE / "tools/freeze_protocol.py"
EXPECTED_BATCH_ID = "DH-PILOT-02-v1"
EXPECTED_COUNTS = {
    "formation": 32,
    "confirmation_superset": 2304,
    "negative_gates": 18,
    "total": 2354,
}
EXPECTED_RANDOM_SCALARS = 1024
EXPECTED_PAIR_EDGES = 1280
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
FORBIDDEN_GENERATOR_TOKENS = (
    "gratitude",
    "grateful",
    "repay",
    "repayment",
    "debt",
    "obligation",
    "morality",
    "virtue",
    "help_action",
    "social_score",
    "outcome_score",
    "reward_proxy",
    "感激",
    "报恩",
    "恩情",
    "偿还",
    "债务",
    "义务",
    "帮助动作",
)
FORBIDDEN_GENERATOR_PATH_PREFIXES = (
    "experiments/mcsk_v0/",
    "prototype/",
    "docs/narrative/",
    "docs/research/",
)


class PreflightError(RuntimeError):
    """A pre-execution hard gate failed."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_json(value: Any) -> str:
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return _sha256_bytes(canonical.encode("utf-8"))


def _repo_relative(path: Path, repo_root: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError as exc:
        raise PreflightError(f"path escapes repository: {path}") from exc


def _resolve(value: str | os.PathLike[str] | Path, repo_root: Path) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = repo_root / path
    resolved = path.resolve()
    try:
        resolved.relative_to(repo_root.resolve())
    except ValueError as exc:
        raise PreflightError(f"path escapes repository: {value}") from exc
    return resolved


def _read_json(path: Path) -> Any:
    try:
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raise PreflightError(f"UTF-8 BOM is forbidden: {path}")
        return json.loads(raw.decode("utf-8", errors="strict"))
    except PreflightError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PreflightError(f"cannot read strict JSON {path}: {exc}") from exc


def _load_tool(path: Path, label: str) -> Any:
    if not path.is_file():
        raise PreflightError(f"{label} tool missing: {path}")
    name = f"mcsk_pilot02_preflight_{label}_{_sha256_file(path)[:12]}"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise PreflightError(f"cannot import {label} tool: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise PreflightError(f"cannot load {label} tool: {exc}") from exc
    finally:
        sys.modules.pop(name, None)
    return module


def _baseline_check(repo_root: Path, baseline_path: Path, sha_manifest_path: Path) -> dict[str, Any]:
    module = _load_tool(repo_root / CAPTURE_TOOL, "baseline")
    try:
        result = module.check(repo_root, baseline_path, sha_manifest_path)
    except Exception as exc:
        raise PreflightError(f"pilot-01 baseline check failed: {exc}") from exc
    if result.get("status") != "PASS" or result.get("file_count") != 450:
        raise PreflightError("pilot-01 baseline did not return the frozen 450-file PASS")
    return result


def _protocol_check(repo_root: Path, protocol_path: Path) -> dict[str, Any]:
    module = _load_tool(repo_root / FREEZE_TOOL, "protocol")
    try:
        snapshot = module.build_protocol_snapshot(protocol_path)
    except Exception as exc:
        raise PreflightError(f"protocol freeze validation failed: {exc}") from exc
    if snapshot.get("batch_id") != EXPECTED_BATCH_ID:
        raise PreflightError("protocol snapshot batch identity mismatch")
    if not isinstance(snapshot.get("expected_logs"), Mapping):
        raise PreflightError("protocol expected-log snapshot malformed")
    for key, expected in EXPECTED_COUNTS.items():
        actual = snapshot["expected_logs"].get(key)
        if actual != expected:
            raise PreflightError(f"protocol expected-log {key}={actual!r}, expected {expected!r}")
    if snapshot["expected_logs"].get("total") != EXPECTED_COUNTS["total"]:
        raise PreflightError("protocol raw-log total mismatch")
    if snapshot["matrix"].get("pair_edge_total") != EXPECTED_PAIR_EDGES:
        raise PreflightError("protocol comparison-edge total mismatch")
    if snapshot["random_conditions"].get("total_scalars") != EXPECTED_RANDOM_SCALARS:
        raise PreflightError("protocol random-scalar total mismatch")
    preregistration_path = repo_root / DEFAULT_PROTOCOL_PREREGISTRATION
    frozen = _read_json(preregistration_path)
    if frozen != snapshot:
        raise PreflightError("write-once protocol preregistration differs from independent reconstruction")
    if preregistration_path.stat().st_mode & WRITE_MASK:
        raise PreflightError("protocol preregistration is writable")
    return snapshot


def _implementation_files(experiment_root: Path) -> list[Path]:
    files: list[Path] = []
    for relative in ("mcsk_v0_pilot_02", "auditor", "tools", "tests"):
        root = experiment_root / relative
        if root.is_dir():
            files.extend(
                path
                for path in root.rglob("*.py")
                if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
            )
    for readme in (experiment_root / "README.md", experiment_root / "auditor/README.md"):
        if not readme.is_file():
            raise PreflightError(f"required frozen README missing: {readme}")
        files.append(readme)
    ordered = sorted({path.resolve() for path in files}, key=lambda item: str(item).casefold())
    if not ordered:
        raise PreflightError("no V2 implementation files found")
    return ordered


def implementation_hashes(experiment_root: Path, repo_root: Path) -> dict[str, Any]:
    mapping = {
        _repo_relative(path, repo_root): _sha256_file(path)
        for path in _implementation_files(experiment_root)
    }
    canonical = "".join(f"{digest}  {path}\n" for path, digest in mapping.items()).encode("utf-8")
    return {
        "file_count": len(mapping),
        "aggregate_sha256": _sha256_bytes(canonical),
        "algorithm": "SHA-256 per file; casefold absolute-path ordered; '<sha256>  <repo-posix-path>\\n'",
        "files": mapping,
    }


def _directory_empty(path: Path) -> tuple[bool, list[str]]:
    if not path.exists():
        return True, []
    if not path.is_dir():
        return False, [path.name]
    entries = [item.relative_to(path).as_posix() for item in path.rglob("*") if item.is_file()]
    return not entries, sorted(entries)


def _formal_output_check(experiment_root: Path) -> dict[str, Any]:
    checked: dict[str, Any] = {}
    for relative in ("raw", "results", ".staging", ".batch-locks"):
        path = experiment_root / relative
        empty, entries = _directory_empty(path)
        if not empty:
            raise PreflightError(
                f"formal output/recovery directory is not empty before execution: {relative}: {entries[:5]}"
            )
        checked[relative] = {"status": "absent" if not path.exists() else "empty", "files": 0}
    return checked


def _runtime_static_isolation(experiment_root: Path) -> dict[str, Any]:
    runtime_root = experiment_root / "mcsk_v0_pilot_02"
    forbidden_literals = (
        "experiments/mcsk_v0/raw",
        "experiments/mcsk_v0/results",
        "codex-acceptance.json",
        "candidate-ledger.json",
        "hard-account-summary.json",
        "prototype/",
        "docs/narrative/story-generation.md",
        "docs/research/story-generation/",
    )
    forbidden_imports = {"openai", "requests", "httpx", "socket", "urllib3"}
    literal_hits: list[str] = []
    import_hits: list[str] = []
    checked = 0
    for path in sorted(runtime_root.rglob("*.py"), key=lambda item: str(item).casefold()):
        if "__pycache__" in path.parts:
            continue
        checked += 1
        text = path.read_text(encoding="utf-8")
        normalized = text.replace("\\", "/").casefold()
        for token in forbidden_literals:
            if token.casefold() in normalized:
                literal_hits.append(f"{path.name}:{token}")
        try:
            tree = ast.parse(text, filename=str(path))
        except SyntaxError as exc:
            raise PreflightError(f"runtime source is not valid Python: {path}:{exc.lineno}: {exc.msg}") from exc
        for node in ast.walk(tree):
            modules: list[str] = []
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module]
            for module in modules:
                root = module.split(".", 1)[0].casefold()
                if root in forbidden_imports:
                    import_hits.append(f"{path.name}:{module}")
    if literal_hits or import_hits:
        raise PreflightError(
            f"runtime source isolation failed: forbidden_paths={literal_hits[:5]}, network_imports={import_hits[:5]}"
        )
    return {
        "status": "PASS",
        "runtime_python_files": checked,
        "first_batch_raw_or_result_references": 0,
        "forbidden_scope_paths": 0,
        "network_or_llm_imports": 0,
    }


def _walk_strings(value: Any) -> Iterable[str]:
    if isinstance(value, Mapping):
        for key, item in value.items():
            yield str(key)
            yield from _walk_strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _walk_strings(item)
    elif isinstance(value, str):
        yield value


def _generator_isolation(manifest: Mapping[str, Any]) -> dict[str, Any]:
    generator = manifest.get("generator_visible")
    if not isinstance(generator, Mapping):
        raise PreflightError("formal manifest generator_visible must be an object")
    texts = list(_walk_strings(generator))
    folded = "\n".join(texts).casefold()
    hits = sorted(token for token in FORBIDDEN_GENERATOR_TOKENS if token.casefold() in folded)
    if hits:
        raise PreflightError(f"generator-visible target/social tokens found: {hits}")
    normalized_paths = [text.strip().replace("\\", "/").casefold() for text in texts]
    path_hits = sorted(
        text
        for text in normalized_paths
        if any(text.startswith(prefix.casefold()) for prefix in FORBIDDEN_GENERATOR_PATH_PREFIXES)
    )
    if path_hits:
        raise PreflightError(f"generator-visible forbidden path found: {path_hits[:5]}")
    switches = {
        "director": False,
        "history_completion": False,
        "external_recognizers": False,
        "network": False,
        "api": False,
        "llm": False,
    }
    if generator.get("generation_switches") != switches:
        raise PreflightError(
            "generator switches must be exactly the six frozen disabled channels: "
            f"{generator.get('generation_switches')!r}"
        )
    return {
        "status": "PASS",
        "forbidden_target_tokens": 0,
        "forbidden_paths": 0,
        "switches": switches,
        "generator_input_sha256": _sha256_json(generator),
    }


def _contains_scalar(value: Any, expected: str) -> bool:
    if isinstance(value, Mapping):
        return any(_contains_scalar(key, expected) or _contains_scalar(item, expected) for key, item in value.items())
    if isinstance(value, (list, tuple)):
        return any(_contains_scalar(item, expected) for item in value)
    return str(value) == expected


def _manifest_expected_logs(manifest: Mapping[str, Any], protocol_path: Path, repo_root: Path) -> None:
    module = _load_tool(repo_root / FREEZE_TOOL, "protocol_manifest_binding")
    runtime = module._load_protocol(protocol_path)  # data-only import; no engine/results
    expected = list(runtime.expected_log_entries()) + list(runtime.negative_log_entries())
    actual = manifest.get("expected_logs")
    if actual != expected:
        raise PreflightError("formal manifest expected_logs differ from the runtime static superset")
    ids = [row.get("run_id") for row in actual]
    paths = [row.get("log_path") for row in actual]
    if len(ids) != EXPECTED_COUNTS["total"] or len(ids) != len(set(ids)):
        raise PreflightError("formal manifest run IDs are missing, duplicated, or incomplete")
    if len(paths) != len(set(paths)):
        raise PreflightError("formal manifest raw paths are duplicated")
    for raw_path in paths:
        normalized = str(raw_path).replace("\\", "/")
        if normalized.startswith("/") or ".." in Path(normalized).parts:
            raise PreflightError(f"unsafe raw log path in formal manifest: {raw_path}")
        if not normalized.startswith("raw/"):
            raise PreflightError(f"raw log path leaves the V2 raw root: {raw_path}")


def _frozen_implementation_check(
    manifest: Mapping[str, Any], current: Mapping[str, Any]
) -> dict[str, Any]:
    frozen = manifest.get("frozen_file_hashes")
    if not isinstance(frozen, Mapping):
        raise PreflightError("formal manifest lacks frozen_file_hashes")
    missing = []
    changed = []
    for path, digest in current["files"].items():
        if path not in frozen:
            missing.append(path)
        elif frozen[path] != digest:
            changed.append(path)
    if missing or changed:
        raise PreflightError(
            f"formal implementation binding mismatch: missing={missing[:5]}, changed={changed[:5]}"
        )
    return {
        "status": "PASS",
        "implementation_files": current["file_count"],
        "aggregate_sha256": current["aggregate_sha256"],
        "frozen_mapping_entries": len(frozen),
    }


def _manifest_check(
    manifest_path: Path,
    manifest: Mapping[str, Any],
    protocol_path: Path,
    protocol_snapshot: Mapping[str, Any],
    baseline_path: Path,
    baseline: Mapping[str, Any],
    implementation: Mapping[str, Any],
    repo_root: Path,
) -> dict[str, Any]:
    if manifest.get("batch_id") != EXPECTED_BATCH_ID:
        raise PreflightError("formal manifest batch ID mismatch")
    if manifest.get("experiment_root") != EXPERIMENT_RELATIVE.as_posix():
        raise PreflightError("formal manifest experiment_root is not the isolated V2 directory")
    if manifest.get("overwrite_policy") != "refuse":
        raise PreflightError("formal manifest overwrite policy is not refuse")
    if manifest.get("formal_results_may_not_tune_this_manifest") is not True:
        raise PreflightError("formal manifest does not prohibit result-aware tuning")
    counts = manifest.get("expected_log_counts")
    if counts != EXPECTED_COUNTS:
        raise PreflightError(f"formal manifest expected_log_counts mismatch: {counts!r}")
    _manifest_expected_logs(manifest, protocol_path, repo_root)
    generator_check = _generator_isolation(manifest)
    implementation_check = _frozen_implementation_check(manifest, implementation)
    if manifest_path.stat().st_mode & WRITE_MASK:
        raise PreflightError("formal manifest is writable after freeze")

    baseline_aggregate = baseline.get("aggregate", {}).get("sha256")
    baseline_file_hash = _sha256_file(baseline_path)
    if not isinstance(baseline_aggregate, str):
        raise PreflightError("pilot-01 baseline aggregate is malformed")
    if not (_contains_scalar(manifest, baseline_aggregate) or _contains_scalar(manifest, baseline_file_hash)):
        raise PreflightError("formal manifest is not bound to the pilot-01 baseline hash")
    protocol_hash = protocol_snapshot.get("snapshot_payload_sha256")
    protocol_file_hash = _sha256_file(protocol_path)
    if not (_contains_scalar(manifest, str(protocol_hash)) or _contains_scalar(manifest, protocol_file_hash)):
        raise PreflightError("formal manifest is not bound to the runtime/protocol snapshot hash")
    return {
        "status": "PASS",
        "manifest": _repo_relative(manifest_path, repo_root),
        "manifest_sha256": _sha256_file(manifest_path),
        "expected_log_counts": dict(EXPECTED_COUNTS),
        "baseline_binding": "PASS",
        "protocol_binding": "PASS",
        "generator_isolation": generator_check,
        "implementation": implementation_check,
    }


def run_preflight(
    *,
    phase: str,
    repo_root: Path,
    baseline_path: Path,
    baseline_sha_path: Path,
    protocol_path: Path,
    manifest_path: Path | None,
) -> dict[str, Any]:
    experiment_root = repo_root / EXPERIMENT_RELATIVE
    if not experiment_root.is_dir():
        raise PreflightError(f"V2 experiment root missing: {experiment_root}")
    baseline_result = _baseline_check(repo_root, baseline_path, baseline_sha_path)
    protocol_snapshot = _protocol_check(repo_root, protocol_path)
    implementation = implementation_hashes(experiment_root, repo_root)
    outputs = _formal_output_check(experiment_root)
    checks: dict[str, Any] = {
        "pilot01_baseline_unchanged": baseline_result,
        "protocol_static_freeze": {
            "status": "PASS",
            "snapshot_payload_sha256": protocol_snapshot["snapshot_payload_sha256"],
            "f_slots": protocol_snapshot["matrix"]["f_slots"],
            "r_tapes": protocol_snapshot["matrix"]["r_tapes"],
            "physical_blocks": len(protocol_snapshot["matrix"]["physical_blocks"]),
            "r_arms": protocol_snapshot["matrix"]["arm_count_per_block"],
            "negative_gates": len(protocol_snapshot["negative_gate_ids"]),
            "raw_logs": protocol_snapshot["expected_logs"]["total"],
            "pair_edges": protocol_snapshot["matrix"]["pair_edge_total"],
            "random_scalars": protocol_snapshot["random_conditions"]["total_scalars"],
            "formation_acceptance_tuple_count": protocol_snapshot["formation_distribution"]["accepted_tuple_count"],
        },
        "implementation_hashes": implementation,
        "formal_output_directories": outputs,
        "runtime_static_isolation": _runtime_static_isolation(experiment_root),
        "protected_scope": {
            "status": "PASS",
            "pilot01_archive_and_report": "450/450 unchanged and read-only",
            "pilot01_protected_paths": "46/46 verified by verify_archive",
        },
    }
    if phase == "before-freeze":
        if manifest_path is not None and manifest_path.exists():
            raise PreflightError("before-freeze phase found an existing formal manifest")
    elif phase == "after-freeze":
        if manifest_path is None or not manifest_path.is_file():
            raise PreflightError("after-freeze phase requires an existing formal manifest")
        loaded = _read_json(manifest_path)
        if not isinstance(loaded, Mapping):
            raise PreflightError("formal manifest must be a JSON object")
        baseline_loaded = _read_json(baseline_path)
        if not isinstance(baseline_loaded, Mapping):
            raise PreflightError("pilot-01 baseline must be a JSON object")
        checks["formal_manifest"] = _manifest_check(
            manifest_path,
            loaded,
            protocol_path,
            protocol_snapshot,
            baseline_path,
            baseline_loaded,
            implementation,
            repo_root,
        )
    else:
        raise PreflightError(f"unknown preflight phase: {phase}")
    return {
        "schema_version": "mcsk-dh-pilot-02.preflight.v1",
        "batch_id": EXPECTED_BATCH_ID,
        "phase": phase,
        "engine_executed": False,
        "v2_results_read": False,
        "checks": checks,
        "verdict": "PASS",
    }


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("before-freeze", "after-freeze"), required=True)
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--baseline", default=DEFAULT_BASELINE.as_posix())
    parser.add_argument("--baseline-sha", default=DEFAULT_BASELINE_SHA.as_posix())
    parser.add_argument("--protocol", default=DEFAULT_PROTOCOL.as_posix())
    parser.add_argument(
        "--manifest",
        default=DEFAULT_MANIFEST.as_posix(),
        help="formal manifest (must be absent before freeze and present after freeze)",
    )
    parser.add_argument("--summary", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    try:
        result = run_preflight(
            phase=args.phase,
            repo_root=repo_root,
            baseline_path=_resolve(args.baseline, repo_root),
            baseline_sha_path=_resolve(args.baseline_sha, repo_root),
            protocol_path=_resolve(args.protocol, repo_root),
            manifest_path=_resolve(args.manifest, repo_root) if args.manifest else None,
        )
        if args.summary:
            checks = result["checks"]
            output: Any = {
                "verdict": result["verdict"],
                "phase": result["phase"],
                "pilot01_files": checks["pilot01_baseline_unchanged"]["file_count"],
                "implementation_files": checks["implementation_hashes"]["file_count"],
                "implementation_aggregate_sha256": checks["implementation_hashes"]["aggregate_sha256"],
                "raw_logs": checks["protocol_static_freeze"]["raw_logs"],
                "pair_edges": checks["protocol_static_freeze"]["pair_edges"],
                "random_scalars": checks["protocol_static_freeze"]["random_scalars"],
                "formal_outputs_empty": True,
            }
        else:
            output = result
    except PreflightError as exc:
        print(f"FAIL preflight: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
