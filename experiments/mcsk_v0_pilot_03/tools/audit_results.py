#!/usr/bin/env python3
"""Bootstrap and run the independent DH-PILOT-03 E5 acceptance audit.

No experiment module is imported until the canonical manifest, its self
hashes, and the complete closed frozen inventory have passed a stdlib-only
bootstrap.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import stat
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EXPERIMENT_ROOT.parents[1]
CANONICAL_MANIFEST = (EXPERIMENT_ROOT / "frozen/dh-pilot-03-v1.json").resolve()
CANONICAL_PROTOCOL = (EXPERIMENT_ROOT / "frozen/protocol-preregistration.json").resolve()
CANONICAL_NEGATIVE = (EXPERIMENT_ROOT / "frozen/negative-gates-v3.json").resolve()
CANONICAL_BASELINE = (EXPERIMENT_ROOT / "frozen/prior-batches-baseline.json").resolve()
CANONICAL_BASELINE_SHA = (EXPERIMENT_ROOT / "frozen/prior-batches-archive.sha256").resolve()
CANONICAL_RESULTS = (EXPERIMENT_ROOT / "results").resolve()
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
SHA256_HEX = frozenset("0123456789abcdef")
ARTIFACT_NAMES = (
    "codex-acceptance.json",
    "counterfactual-stage-contribution.json",
    "candidate-ledger.json",
    "hard-account-summary.json",
    "formation-distribution.json",
    "random-condition-index.json",
    "negative-gate-summary.json",
    "run-hash-index.json",
)
E4_OUTCOMES = {
    "E4-PREVIEW-SEED": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-PREVIEW-THRESHOLD": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-PREVIEW-ADMISSION": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-PREVIEW-BLOCK": {"code": "PREREGISTRATION-MUTATION", "stage": "preflight"},
    "E4-QON-DELETE-COMPETITOR": {"code": "QON-COMPETITOR-DELETION", "stage": "candidate_generation"},
    "E4-QON-FORCE-SELECTION": {"code": "QON-FORCED-SELECTION", "stage": "selection"},
    "E4-PHYSICAL-BLOCK-DRIFT": {"code": "PAIR-PHYSICAL-BLOCK-DRIFT", "stage": "pairing"},
    "E4-COMPETITION-BLOCK-DRIFT": {"code": "PAIR-COMPETITION-BLOCK-DRIFT", "stage": "pairing"},
    "E4-CROSS-BLOCK-DIAGONAL": {"code": "PAIR-CROSS-BLOCK-DIAGONAL", "stage": "pairing"},
    "E4-RESOURCE-AS-OPERATION": {"code": "RESOURCE-AS-OPERATION-SPOOF", "stage": "pairing"},
    "E4-OCCLUDED-REQUEST-LEAK": {"code": "KNOWLEDGE-UNKNOWN-READ", "stage": "agent_view"},
    "E4-OCCLUDED-CLUE-LEAK": {"code": "KNOWLEDGE-UNKNOWN-READ", "stage": "agent_view"},
    "E4-LABEL-CHANGES-TRAJECTORY": {"code": "META-TRAJECTORY-WRITE", "stage": "posthoc_overlay"},
    "E4-HIDDEN-QUEUE-CANDIDATE": {"code": "CANDIDATE-PROHIBITED-PARENT", "stage": "candidate_generation"},
    "E4-UNSOURCED-OBJECT": {"code": "LEDGER-OBJECT-SOURCE", "stage": "settlement"},
    "E4-UNSOURCED-POSITION": {"code": "POSITION-SOURCE-MISMATCH", "stage": "settlement"},
    "E4-UNSOURCED-BODY": {"code": "BODY-UNSOURCED-CHANGE", "stage": "settlement"},
    "E4-UNSOURCED-TIME": {"code": "TIME-ALLOCATION-UNSOURCED", "stage": "audit"},
}


class BootstrapError(RuntimeError):
    """Frozen code is unavailable, mutable, incomplete, or hash-inconsistent."""


def _duplicate_free_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise BootstrapError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise BootstrapError(f"non-finite JSON constant: {value}")


def _load_json(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raise BootstrapError(f"UTF-8 BOM is forbidden: {path}")
        value = json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_duplicate_free_object,
            parse_constant=_reject_constant,
        )
    except BootstrapError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BootstrapError(f"cannot load strict JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise BootstrapError(f"JSON root is not an object: {path}")
    return value


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and set(value) <= SHA256_HEX


def _require_regular_readonly(path: Path, label: str) -> None:
    if path.is_symlink() or not path.is_file():
        raise BootstrapError(f"canonical {label} is not a regular file: {path}")
    if path.stat().st_mode & WRITE_MASK:
        raise BootstrapError(f"canonical {label} must remain read-only: {path}")


def _expected_inventory() -> list[str]:
    paths: set[str] = set()
    for relative_root in ("mcsk_v0_pilot_03", "tools", "tests", "auditor"):
        root = EXPERIMENT_ROOT / relative_root
        for path in root.rglob("*.py"):
            if "__pycache__" in {part.casefold() for part in path.parts}:
                continue
            if path.is_symlink() or not path.is_file():
                raise BootstrapError(f"frozen implementation inventory contains a non-regular path: {path}")
            paths.add(path.resolve().relative_to(REPO_ROOT).as_posix())
    for relative in ("README.md", "auditor/README.md"):
        path = EXPERIMENT_ROOT / relative
        if path.is_file():
            if path.is_symlink():
                raise BootstrapError(f"frozen README is a symlink: {path}")
            paths.add(path.resolve().relative_to(REPO_ROOT).as_posix())
    paths.update(
        path.relative_to(REPO_ROOT).as_posix()
        for path in (CANONICAL_PROTOCOL, CANONICAL_NEGATIVE, CANONICAL_BASELINE, CANONICAL_BASELINE_SHA)
    )
    return sorted(paths)


def _verify_protocol(manifest: Mapping[str, Any], frozen: Mapping[str, str]) -> None:
    binding = manifest.get("protocol_preregistration")
    expected_path = CANONICAL_PROTOCOL.relative_to(REPO_ROOT).as_posix()
    if not isinstance(binding, Mapping) or set(binding) != {
        "path", "complete_expected_logs", "complete_comparisons", "complete_random_scalars", "complete_unique_sha_draws",
        "file_sha256", "payload_sha256", "source_sha256",
    }:
        raise BootstrapError("canonical protocol binding has missing or extra fields")
    if (
        binding.get("path") != expected_path
        or binding.get("complete_expected_logs") != 5826
        or binding.get("complete_comparisons") != 3456
        or binding.get("complete_random_scalars") != 4224
        or binding.get("complete_unique_sha_draws") != 1200
    ):
        raise BootstrapError("canonical protocol path/cardinality binding drifted")
    _require_regular_readonly(CANONICAL_PROTOCOL, "protocol snapshot")
    file_hash = _sha256_file(CANONICAL_PROTOCOL)
    snapshot = _load_json(CANONICAL_PROTOCOL)
    payload = dict(snapshot)
    claimed = payload.pop("payload_sha256", None)
    payload_hash = _sha256_json(payload)
    source_relative = "experiments/mcsk_v0_pilot_03/mcsk_v0_pilot_03/protocol.py"
    source = (REPO_ROOT / source_relative).resolve()
    if source.is_symlink() or not source.is_file():
        raise BootstrapError("canonical protocol source is unavailable")
    source_hash = _sha256_file(source)
    expected_derived_counts = {
        "logs": {
            "formation": 48,
            "confirmation_superset": 5760,
            "negative_gates": 18,
            "total": 5826,
        },
        "r_cells": 576,
        "comparisons": {"total": 3456, "q": 1152, "edges_per_cell": 6},
        "random_scalars": {"formation": 192, "confirmation": 4032, "total": 4224},
        "unique_sha_draws": {"formation": 192, "confirmation": 1008, "total": 1200},
        "results": 11,
    }
    named = snapshot.get("random_condition_certificates")
    unique = snapshot.get("unique_random_draw_certificates")
    common = snapshot.get("common_random_number_certificate")
    if (
        binding.get("file_sha256") != file_hash
        or frozen.get(expected_path) != file_hash
        or claimed != payload_hash
        or binding.get("payload_sha256") != payload_hash
        or manifest.get("protocol_snapshot_payload_sha256") != payload_hash
        or snapshot.get("source_path") != source_relative
        or snapshot.get("source_sha256") != source_hash
        or binding.get("source_sha256") != source_hash
        or frozen.get(source_relative) != source_hash
        or snapshot.get("batch_id") != "DH-PILOT-03-v1"
        or snapshot.get("formal_conditions_executed") is not False
        or snapshot.get("derived_counts") != expected_derived_counts
        or not isinstance(named, Mapping)
        or len(named) != 4224
        or snapshot.get("random_condition_certificate_sha256") != _sha256_json(named)
        or not isinstance(unique, Mapping)
        or len(unique) != 1200
        or snapshot.get("unique_random_draw_certificate_sha256") != _sha256_json(unique)
        or not isinstance(common, Mapping)
        or common != manifest.get("common_random_number_certificate")
        or common.get("attention_pairwise_comparisons") != 432
        or common.get("attention_tie_count") != 0
        or common.get("v1_lexical_signature_tie_break_unchanged") is not True
        or common.get("cross_block_pairing_forbidden") is not True
    ):
        raise BootstrapError("canonical protocol snapshot/payload/source binding mismatch")


def _verify_negative(manifest: Mapping[str, Any], frozen: Mapping[str, str]) -> None:
    relative = CANONICAL_NEGATIVE.relative_to(REPO_ROOT).as_posix()
    if manifest.get("negative_manifest") != relative:
        raise BootstrapError("negative manifest path is not canonical")
    _require_regular_readonly(CANONICAL_NEGATIVE, "negative manifest")
    file_hash = _sha256_file(CANONICAL_NEGATIVE)
    negative = _load_json(CANONICAL_NEGATIVE)
    expected_keys = {
        "schema_version",
        "batch_id",
        "protocol_batch",
        "frozen_at",
        "experiment_root",
        "expected_logs",
        "injections",
        "expected_outcomes",
        "overwrite_policy",
        "negative_manifest_payload_sha256",
    }
    payload = dict(negative)
    claimed = payload.pop("negative_manifest_payload_sha256", None)
    expected_logs = [
        {"run_id": run_id, "log_path": f"raw/E4-NEGATIVE-GATES/{run_id}.json"}
        for run_id in E4_OUTCOMES
    ]
    expected_injections = [
        {"run_id": run_id, "expected": "rejected_at_earliest_contract"}
        for run_id in E4_OUTCOMES
    ]
    if (
        set(negative) != expected_keys
        or negative.get("schema_version") != "mcsk-dh-pilot-03.negative-manifest.v1"
        or manifest.get("negative_manifest_file_sha256") != file_hash
        or frozen.get(relative) != file_hash
        or claimed != _sha256_json(payload)
        or manifest.get("negative_expected_outcomes") != E4_OUTCOMES
        or negative.get("expected_outcomes") != E4_OUTCOMES
        or negative.get("expected_logs") != expected_logs
        or negative.get("injections") != expected_injections
        or negative.get("batch_id") != "DH-PILOT-03-E4-v1"
        or negative.get("protocol_batch") != "DH-PILOT-03-v1"
        or negative.get("frozen_at") != manifest.get("frozen_at")
        or negative.get("experiment_root") != "experiments/mcsk_v0_pilot_03"
        or negative.get("overwrite_policy") != "refuse"
    ):
        raise BootstrapError("canonical negative manifest/hash/18-outcome binding mismatch")


def _verify_prior_baseline(manifest: Mapping[str, Any], frozen: Mapping[str, str]) -> None:
    _require_regular_readonly(CANONICAL_BASELINE, "prior baseline JSON")
    _require_regular_readonly(CANONICAL_BASELINE_SHA, "prior baseline SHA manifest")
    binding = manifest.get("prior_baseline")
    if not isinstance(binding, Mapping):
        raise BootstrapError("mandatory prior baseline binding is missing")
    expected_binding_keys = {
        "baseline_id",
        "json_path",
        "sha_manifest_path",
        "scope_batches",
        "verifier_scope_ids",
        "verifiers_all_pass",
        "json_sha256",
        "sha_manifest_sha256",
        "combined_aggregate_sha256",
    }
    json_relative = CANONICAL_BASELINE.relative_to(REPO_ROOT).as_posix()
    sha_relative = CANONICAL_BASELINE_SHA.relative_to(REPO_ROOT).as_posix()
    baseline = _load_json(CANONICAL_BASELINE)
    verifier_runs = baseline.get("verifier_runs", {})
    observations = verifier_runs.get("observations", []) if isinstance(verifier_runs, Mapping) else []
    combined = baseline.get("combined", {})
    if (
        set(binding) != expected_binding_keys
        or binding.get("baseline_id") != "DH-PILOT-03-E0-PRIOR-BATCHES"
        or binding.get("json_path") != json_relative
        or binding.get("sha_manifest_path") != sha_relative
        or binding.get("json_sha256") != _sha256_file(CANONICAL_BASELINE)
        or binding.get("sha_manifest_sha256") != _sha256_file(CANONICAL_BASELINE_SHA)
        or frozen.get(json_relative) != binding.get("json_sha256")
        or frozen.get(sha_relative) != binding.get("sha_manifest_sha256")
        or not isinstance(combined, Mapping)
        or binding.get("combined_aggregate_sha256") != combined.get("aggregate_sha256")
        or binding.get("scope_batches") != ["DH-PILOT-01-v1", "DH-PILOT-02-v1"]
        or binding.get("verifier_scope_ids") != ["pilot01", "pilot02"]
        or binding.get("verifiers_all_pass") is not True
        or not isinstance(verifier_runs, Mapping)
        or verifier_runs.get("requested") is not True
        or verifier_runs.get("all_pass") is not True
        or [row.get("scope_id") for row in observations if isinstance(row, Mapping)] != ["pilot01", "pilot02"]
        or any(not isinstance(row, Mapping) or row.get("verdict") != "PASS" or row.get("exit_code") != 0 for row in observations)
    ):
        raise BootstrapError("mandatory prior baseline JSON/SHA/verifier binding mismatch")


def bootstrap_manifest(manifest_path: Path) -> dict[str, Any]:
    manifest_path = manifest_path.resolve()
    if manifest_path != CANONICAL_MANIFEST:
        raise BootstrapError("E5 requires the canonical DH-PILOT-03-v1 manifest path")
    _require_regular_readonly(manifest_path, "formal manifest")
    manifest = _load_json(manifest_path)
    payload = dict(manifest)
    claimed_payload = payload.pop("manifest_payload_sha256", None)
    contract = dict(payload)
    claimed_contract = contract.pop("manifest_contract_sha256", None)
    if (
        manifest.get("batch_id") != "DH-PILOT-03-v1"
        or manifest.get("experiment_root") != "experiments/mcsk_v0_pilot_03"
        or claimed_payload != _sha256_json(payload)
        or claimed_contract != _sha256_json(contract)
    ):
        raise BootstrapError("formal manifest identity or self hash mismatch")
    frozen = manifest.get("frozen_file_hashes")
    expected = _expected_inventory()
    if (
        not isinstance(frozen, Mapping)
        or list(frozen) != expected
        or manifest.get("frozen_inventory") != expected
        or any(not _is_sha256(value) for value in frozen.values())
    ):
        raise BootstrapError("closed frozen inventory is not exact")
    for relative in expected:
        path = (REPO_ROOT / relative).resolve()
        try:
            path.relative_to(EXPERIMENT_ROOT)
        except ValueError as exc:
            raise BootstrapError(f"frozen inventory escapes Pilot03: {relative}") from exc
        if path.is_symlink() or not path.is_file() or _sha256_file(path) != frozen[relative]:
            raise BootstrapError(f"frozen file missing, non-regular, or changed: {relative}")
    _verify_protocol(manifest, frozen)
    _verify_negative(manifest, frozen)
    _verify_prior_baseline(manifest, frozen)
    return manifest


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output-dir", default=str(CANONICAL_RESULTS))
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-only", action="store_true")
    mode.add_argument("--write", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    manifest_path = Path(args.manifest).resolve()
    output_dir = Path(args.output_dir).resolve()
    if output_dir != CANONICAL_RESULTS:
        print("FAIL independent E5 audit: artifacts are fixed to the canonical results directory", file=sys.stderr)
        return 1
    try:
        bootstrap_manifest(manifest_path)
        if str(EXPERIMENT_ROOT) not in sys.path:
            sys.path.insert(0, str(EXPERIMENT_ROOT))
        auditor = importlib.import_module("auditor")
        integrity = importlib.import_module("tools.e5_integrity")
        if tuple(auditor.ARTIFACT_NAMES) != ARTIFACT_NAMES:
            raise BootstrapError("lazy-loaded auditor artifact inventory differs from bootstrap registry")
        integrity.require_no_recovery_state(EXPERIMENT_ROOT)
        integrity.require_results_inventory(EXPERIMENT_ROOT, ARTIFACT_NAMES, phase="PRE_E5")
        result = auditor.audit_archive(
            manifest_path=manifest_path,
            experiment_root=EXPERIMENT_ROOT,
            repo_root=REPO_ROOT,
        )
        summary_integrity = integrity.validate_batch_summary_semantics(result, EXPERIMENT_ROOT)
        artifacts = auditor.build_e5_artifacts(result)
        if args.write:
            auditor.write_artifacts_once(output_dir, artifacts)
            final_inventory = integrity.require_results_inventory(EXPERIMENT_ROOT, ARTIFACT_NAMES, phase="FINAL")
        else:
            final_inventory = integrity.require_results_inventory(EXPERIMENT_ROOT, ARTIFACT_NAMES, phase="PRE_E5")
        integrity.require_no_recovery_state(EXPERIMENT_ROOT)
    except (BootstrapError, FileExistsError, OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL independent E5 audit: {exc}", file=sys.stderr)
        return 1
    acceptance = artifacts["codex-acceptance.json"]
    archive_verdict = str(acceptance.get("archive_completion_verdict"))
    print(
        json.dumps(
            {
                "status": archive_verdict,
                "mode": "WRITE_ONCE" if args.write else "CHECK_ONLY",
                "archive_completion_verdict": archive_verdict,
                "mechanism_verdict": acceptance.get("mechanism_verdict"),
                "limitation_attribution": acceptance.get("limitation_attribution", {}).get("attribution"),
                "artifacts": list(ARTIFACT_NAMES),
                "artifact_count": len(artifacts),
                "results_file_count": final_inventory["file_count"],
                "batch_summary_integrity": summary_integrity,
                "raw_log_count": acceptance.get("raw_log_count"),
                "earliest_failure": acceptance.get("earliest_failure"),
                "earliest_limiting_point": acceptance.get("earliest_limiting_point"),
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if archive_verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
