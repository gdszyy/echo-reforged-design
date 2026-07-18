#!/usr/bin/env python3
"""E0 preflight for the frozen MCSK V0 experiment."""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import re
import sys
from pathlib import Path


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EXPERIMENT_ROOT.parents[1]
if str(EXPERIMENT_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT_ROOT))

from mcsk_v0 import engine  # noqa: E402
from mcsk_v0.batch import (  # noqa: E402
    project_simulation_arm,
    validate_main_manifest,
    validate_negative_manifest,
    verify_frozen_files,
)
from mcsk_v0.contracts import (  # noqa: E402
    FORBIDDEN_GENERATOR_TOKENS,
    generator_view,
    read_json,
    sha256_file,
    write_json_once,
)
from mcsk_v0.protocol import R_ARMS  # noqa: E402


LEDGER_ID_RE = re.compile(r"^\|\s*((?:AUD|NEG)-[A-Z0-9-]+)\s*\|")


def _protected_aggregate(path: Path) -> tuple[int, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    canonical = "\n".join(lines)
    return len(lines), hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _ledger_ids() -> list[str]:
    path = REPO_ROOT / "docs/theory/mcsk/k4-verification-counterfactuals.md"
    lines = path.read_text(encoding="utf-8").splitlines()
    start = lines.index("## 10. 永久失败台账")
    end = lines.index("## 11. 最早上游定位与重跑范围")
    ids: list[str] = []
    for line in lines[start:end]:
        match = LEDGER_ID_RE.match(line)
        if match:
            ids.append(match.group(1))
    return ids


def run_preflight(manifest_path: Path) -> dict:
    canonical_manifest = (EXPERIMENT_ROOT / "frozen/dh-pilot-01-v1.json").resolve()
    if manifest_path.resolve() != canonical_manifest:
        raise ValueError("E0 requires the canonical frozen DH-PILOT-01-v1 manifest path")
    manifest = read_json(manifest_path)
    matrix_counts = validate_main_manifest(manifest)
    negative_path = (REPO_ROOT / str(manifest["negative_manifest"])).resolve()
    canonical_negative = (EXPERIMENT_ROOT / "frozen/negative-gates-v1.json").resolve()
    if negative_path != canonical_negative:
        raise ValueError("negative manifest path is not the canonical frozen path")
    negative_manifest = read_json(negative_path)
    validate_negative_manifest(manifest, negative_manifest)
    generator = generator_view(manifest)
    checks: dict[str, dict] = {}

    expected = manifest.get("expected_logs", [])
    ids = [entry["run_id"] for entry in expected]
    paths = [entry["log_path"] for entry in expected]
    expected_counts = manifest["expected_log_counts"]
    if len(expected) != expected_counts["total"] or len(expected) != 409:
        raise ValueError(f"expected log count is not frozen at 409: {len(expected)}")
    if len(ids) != len(set(ids)) or len(paths) != len(set(paths)):
        raise ValueError("run ids or raw-log paths are duplicated")
    checks["static_run_superset"] = {
        "status": "PASS",
        "formation": matrix_counts["formation"],
        "confirmation_superset": matrix_counts["confirmation"],
        "negative_gates": matrix_counts["negative"],
        "count": len(expected),
    }

    random_values: list[float] = []
    for matrix_name in ("f_matrix", "r_matrix"):
        for conditions in manifest[matrix_name]["random_conditions"].values():
            random_values.extend(float(value) for value in conditions.values())
    if len(random_values) != 232 or any(value < 0.0 or value >= 1.0 for value in random_values):
        raise ValueError("frozen random conditions are missing or outside [0,1)")
    checks["complete_random_conditions"] = {"status": "PASS", "named_draws": len(random_values)}

    expected_r7_paths = {
        "docs/theory/minimum-complete-society-kernel.md",
        "docs/theory/mcsk/k0-owner-decisions-evidence.md",
        "docs/theory/mcsk/k1-causal-kernel.md",
        "docs/theory/mcsk/k2-social-reproduction.md",
        "docs/theory/mcsk/k3-mining-town-slice.md",
        "docs/theory/mcsk/k4-verification-counterfactuals.md",
    }
    if set(manifest.get("r7_fingerprints", {})) != expected_r7_paths:
        raise ValueError("r7 fingerprint file set is not exactly the frozen six files")
    for relative, expected_hash in manifest["r7_fingerprints"].items():
        actual = sha256_file(REPO_ROOT / relative)
        if actual != expected_hash:
            raise ValueError(f"r7 fingerprint mismatch: {relative}")
    checks["r7_six_fingerprints"] = {"status": "PASS", "matches": 6}

    ledger_ids = _ledger_ids()
    if len(ledger_ids) != 41 or len(set(ledger_ids)) != 41:
        raise ValueError(f"K4 ledger mismatch: {len(ledger_ids)} rows/{len(set(ledger_ids))} unique")
    checks["k4_permanent_failure_ledger"] = {"status": "PASS", "rows": 41, "unique": 41}

    protected_path = EXPERIMENT_ROOT / "frozen/protected-paths.sha256"
    count, aggregate = _protected_aggregate(protected_path)
    if count != manifest["protected_file_count"] or aggregate != manifest["protected_manifest_aggregate_sha256"]:
        raise ValueError("protected-path baseline does not match the frozen manifest")
    checks["protected_baseline"] = {"status": "PASS", "files": count, "aggregate": aggregate}

    verify_frozen_files(manifest, REPO_ROOT)
    checks["frozen_implementation"] = {"status": "PASS", "files": len(manifest["frozen_file_hashes"])}

    engine_source = inspect.getsource(engine)
    source_hits = [token for token in FORBIDDEN_GENERATOR_TOKENS if token.casefold() in engine_source.casefold()]
    if source_hits:
        raise ValueError(f"simulation engine contains audit-only target tokens: {source_hits}")
    if "posthoc_overlay" in engine_source or "recognizer_enabled" in engine_source:
        raise ValueError("simulation engine references the post-hoc overlay channel")
    if any("overlay" in inspect.signature(function).parameters for function in (engine.run_formation, engine.run_confirmation)):
        raise ValueError("simulation API exposes an audit overlay parameter")
    checks["engine_meta_isolation"] = {"status": "PASS", "audit_tokens_read": 0, "overlay_parameters": 0}

    forbidden_arm_keys = {"overlay", "family", "gate"}
    for arm_name, config in R_ARMS.items():
        projected = project_simulation_arm(config)
        if forbidden_arm_keys & set(projected):
            raise ValueError(f"arm projection leaks audit/gate metadata: {arm_name}")
    checks["arm_projection"] = {"status": "PASS", "arms": len(R_ARMS)}

    candidate_boundary = generator["candidate_boundary"]
    if candidate_boundary.get("numeric_result_evaluation") is not False:
        raise ValueError("numeric result evaluation is not explicitly disabled")
    checks["no_result_proxy"] = {"status": "PASS", "numeric_result_evaluation": False}

    raw_json = list((EXPERIMENT_ROOT / "raw").rglob("*.json")) if (EXPERIMENT_ROOT / "raw").exists() else []
    if raw_json:
        raise ValueError("formal raw logs already exist before E0 preflight")
    checks["formal_outputs_absent"] = {"status": "PASS", "raw_logs": 0}

    return {
        "schema_version": 1,
        "checkpoint": "E0",
        "manifest": manifest_path.relative_to(REPO_ROOT).as_posix(),
        "generator_input_hash": hashlib.sha256(json.dumps(generator, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(),
        "checks": checks,
        "verdict": "PASS",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    result = run_preflight(Path(args.manifest).resolve())
    if args.output:
        write_json_once(Path(args.output).resolve(), result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
