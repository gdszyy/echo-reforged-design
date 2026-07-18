#!/usr/bin/env python3
"""Run one canonical frozen DH-PILOT-03 batch without overwriting evidence.

The bootstrap is deliberately standard-library-only.  No V3 runtime module is
imported until every write-once support artifact, self-hash and frozen source
hash has been independently checked.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import stat
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EXPERIMENT_ROOT.parents[1]
CANONICAL_MANIFEST = (EXPERIMENT_ROOT / "frozen/dh-pilot-03-v1.json").resolve()
CANONICAL_NEGATIVE = (EXPERIMENT_ROOT / "frozen/negative-gates-v3.json").resolve()
CANONICAL_PROTOCOL = (EXPERIMENT_ROOT / "frozen/protocol-preregistration.json").resolve()
CANONICAL_PROTOCOL_SOURCE = (EXPERIMENT_ROOT / "mcsk_v0_pilot_03/protocol.py").resolve()
CANONICAL_BASELINE = (EXPERIMENT_ROOT / "frozen/prior-batches-baseline.json").resolve()
CANONICAL_BASELINE_SHA = (EXPERIMENT_ROOT / "frozen/prior-batches-archive.sha256").resolve()
EXPERIMENT_RELATIVE = "experiments/mcsk_v0_pilot_03"
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
SOURCE_DIRECTORIES = ("mcsk_v0_pilot_03", "tools", "tests", "auditor")
SUPPORT_RELATIVES = (
    f"{EXPERIMENT_RELATIVE}/frozen/protocol-preregistration.json",
    f"{EXPERIMENT_RELATIVE}/frozen/prior-batches-baseline.json",
    f"{EXPERIMENT_RELATIVE}/frozen/prior-batches-archive.sha256",
    f"{EXPERIMENT_RELATIVE}/frozen/negative-gates-v3.json",
)
FROZEN_DIRECTORY_NAMES = {
    "protocol-preregistration.json",
    "prior-batches-baseline.json",
    "prior-batches-archive.sha256",
    "negative-gates-v3.json",
    "dh-pilot-03-v1.json",
}
EXPECTED_COUNTS = {
    "logs": {"formation": 48, "confirmation_superset": 5760, "negative_gates": 18, "total": 5826},
    "r_cells": 576,
    "comparisons": {"total": 3456, "q": 1152, "edges_per_cell": 6},
    "random_scalars": {"formation": 192, "confirmation": 4032, "total": 4224},
    "unique_sha_draws": {"formation": 192, "confirmation": 1008, "total": 1200},
    "results": 11,
}
EXPECTED_COMMON_RANDOM_CERTIFICATE = {
    "scheme": "SHA-256 common random numbers across the four physical-by-competition cells",
    "r_key_dimensions": ["batch", "R", "slot", "tape_index", "tape_master", "COMMON-BLOCKS", "purpose"],
    "excluded_from_r_key": ["arm", "label", "physical_block", "competition_block"],
    "named_scalar_assignments": EXPECTED_COUNTS["random_scalars"],
    "unique_sha_draws": EXPECTED_COUNTS["unique_sha_draws"],
    "r_slot_tape_vectors": 144,
    "r_cell_vector_assignments": 576,
    "r_common_vector_reuse_per_slot_tape": 4,
    "attention_dimensions": ["attention.b_related", "attention.maintenance", "attention.care"],
    "attention_vector_count": 144,
    "attention_pairwise_comparisons": 432,
    "attention_tie_count": 0,
    "v1_lexical_signature_tie_break_unchanged": True,
    "cross_block_pairing_forbidden": True,
}
E4_EXPECTED_OUTCOMES = {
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
EXPECTED_STAGE_CONTRACT = {
    "ordered_stages": ["trace", "interpretation", "candidate", "selection", "attempt_operation", "settlement_status", "hard_account"],
    "difference_fields": {
        "trace": "trace_changed",
        "interpretation": "interpretation_changed",
        "candidate": "candidate_set_changed",
        "selection": "selection_changed",
        "attempt_operation": "attempt_operation_changed",
        "settlement_status": "settlement_status_changed",
        "hard_account": "hard_account_changed",
    },
    "interpretation_independent_from_trace": True,
    "interpretation_evidence": "agent-visible interpretation events reconstructed from raw event lineage",
    "earliest_difference_rule": "first changed stage in ordered_stages after same-pair structural validation",
    "non_pass_limitation_locator": {
        "last_evidenced_stage_rule": "last changed stage in ordered_stages before the first missing required downstream stage",
        "first_missing_required_downstream_stage_rule": "immediate next ordered stage required to progress from the last evidenced stage",
        "candidate_only_example": {
            "candidate_set_changed": True,
            "selection_changed": False,
            "attempt_operation_changed": False,
            "settlement_status_changed": False,
            "last_evidenced_stage": "candidate",
            "first_missing_required_downstream_stage": "selection",
        },
    },
    "same_pair_scope": "same slot, tape, physical block, and competition block",
    "resource_only_difference_is_not_attempt_operation": True,
    "witness_rule": {
        "all_of": ["candidate_set_changed"],
        "any_of": ["selection_changed", "attempt_operation_changed", "settlement_status_changed"],
    },
}


class BootstrapError(RuntimeError):
    """Formal evidence or frozen code failed before runtime import."""


class _DuplicateKey(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKey(key)
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON constant: {value}")


def _strict_json(path: Path) -> Any:
    try:
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raise ValueError("UTF-8 BOM is forbidden")
        return json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, _DuplicateKey) as exc:
        raise BootstrapError(f"invalid strict UTF-8 JSON: {path}: {exc}") from exc


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_json(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(encoded)


def _hash_regular(path: Path) -> str:
    if path.is_symlink() or not path.is_file():
        raise BootstrapError(f"frozen path is not a regular non-symlink file: {path}")
    before = path.stat()
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    after = path.stat()
    if (
        before.st_size != after.st_size
        or before.st_mtime_ns != after.st_mtime_ns
        or getattr(before, "st_ino", None) != getattr(after, "st_ino", None)
    ):
        raise BootstrapError(f"file changed while it was being hashed: {path}")
    return digest.hexdigest()


def _is_sha(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(character in "0123456789abcdef" for character in value)


def _require_read_only(path: Path) -> None:
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & WRITE_MASK:
        raise BootstrapError(f"canonical frozen support file must be regular and read-only: {path}")


def _relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError as exc:
        raise BootstrapError(f"path escapes repository: {path}") from exc


def _expected_inventory() -> list[str]:
    paths: set[Path] = set()
    for relative in SOURCE_DIRECTORIES:
        directory = EXPERIMENT_ROOT / relative
        if directory.is_symlink() or not directory.is_dir():
            raise BootstrapError(f"frozen source directory is unavailable or linked: {directory}")
        for path in directory.rglob("*"):
            if path.is_symlink():
                raise BootstrapError(f"symlink is forbidden in frozen source inventory: {path}")
            if not path.is_file() or "__pycache__" in path.parts or path.suffix.casefold() in {".pyc", ".pyo"}:
                continue
            paths.add(path.resolve())
    readme = EXPERIMENT_ROOT / "README.md"
    if readme.is_symlink() or not readme.is_file():
        raise BootstrapError("experiment README is missing or linked")
    paths.add(readme.resolve())
    paths.update((REPO_ROOT / relative).resolve() for relative in SUPPORT_RELATIVES)
    inventory = sorted(_relative(path) for path in paths)
    if len(inventory) != len(set(inventory)):
        raise BootstrapError("duplicate path in independently rebuilt frozen inventory")
    return inventory


def _check_frozen_directory() -> None:
    frozen = EXPERIMENT_ROOT / "frozen"
    if frozen.is_symlink() or not frozen.is_dir():
        raise BootstrapError("canonical frozen directory is unavailable or linked")
    actual = {path.name for path in frozen.iterdir()}
    if actual != FROZEN_DIRECTORY_NAMES:
        raise BootstrapError(f"canonical frozen directory has missing/extra state: {sorted(actual)}")
    for path in frozen.iterdir():
        _require_read_only(path)


def _check_main_self_hashes(manifest: Mapping[str, Any]) -> None:
    if (
        manifest.get("schema_version") != "mcsk-dh-pilot-03.formal-manifest.v1"
        or manifest.get("batch_id") != "DH-PILOT-03-v1"
        or manifest.get("experiment_root") != EXPERIMENT_RELATIVE
        or manifest.get("overwrite_policy") != "refuse"
        or manifest.get("formal_conditions_executed_at_freeze") is not False
        or manifest.get("r7_revision") is not None
        or manifest.get("k4_permanent_failure_ledger") != {"expected_rows": 41, "expected_unique_ids": 41}
    ):
        raise BootstrapError("formal manifest identity or pre-execution certificate mismatch")
    payload_claim = manifest.get("manifest_payload_sha256")
    contract_claim = manifest.get("manifest_contract_sha256")
    if not _is_sha(payload_claim) or not _is_sha(contract_claim):
        raise BootstrapError("formal manifest self hashes are missing")
    payload = dict(manifest)
    payload.pop("manifest_payload_sha256", None)
    if _sha256_json(payload) != payload_claim:
        raise BootstrapError("formal manifest payload self-hash mismatch")
    contract = dict(payload)
    contract.pop("manifest_contract_sha256", None)
    if _sha256_json(contract) != contract_claim:
        raise BootstrapError("formal manifest contract self-hash mismatch")


def _check_inventory(manifest: Mapping[str, Any]) -> None:
    inventory = _expected_inventory()
    frozen_hashes = manifest.get("frozen_file_hashes")
    if (
        not isinstance(frozen_hashes, Mapping)
        or manifest.get("frozen_inventory") != inventory
        or list(frozen_hashes) != inventory
    ):
        raise BootstrapError("formal frozen inventory is not the exact independently rebuilt inventory")
    for relative, expected in frozen_hashes.items():
        if not _is_sha(expected):
            raise BootstrapError(f"malformed frozen digest: {relative}")
        path = (REPO_ROOT / str(relative)).resolve()
        try:
            path.relative_to(EXPERIMENT_ROOT.resolve())
        except ValueError as exc:
            raise BootstrapError(f"frozen path escapes isolated experiment: {relative}") from exc
        if _hash_regular(path) != expected:
            raise BootstrapError(f"frozen source/support file changed: {relative}")


def _check_protocol(manifest: Mapping[str, Any]) -> None:
    _require_read_only(CANONICAL_PROTOCOL)
    binding = manifest.get("protocol_preregistration")
    expected_binding = {
        "path": f"{EXPERIMENT_RELATIVE}/frozen/protocol-preregistration.json",
        "complete_expected_logs": 5826,
        "complete_comparisons": 3456,
        "complete_random_scalars": 4224,
        "complete_unique_sha_draws": 1200,
    }
    if not isinstance(binding, Mapping) or any(binding.get(key) != value for key, value in expected_binding.items()):
        raise BootstrapError("formal manifest protocol binding identity mismatch")
    if any(not _is_sha(binding.get(key)) for key in ("file_sha256", "payload_sha256", "source_sha256")):
        raise BootstrapError("formal manifest protocol binding hashes are missing")
    if _hash_regular(CANONICAL_PROTOCOL) != binding["file_sha256"]:
        raise BootstrapError("protocol snapshot file hash differs from main binding")
    snapshot = _strict_json(CANONICAL_PROTOCOL)
    if not isinstance(snapshot, Mapping):
        raise BootstrapError("protocol snapshot must be an object")
    payload = dict(snapshot)
    claimed_payload = payload.pop("payload_sha256", None)
    if claimed_payload != binding["payload_sha256"] or _sha256_json(payload) != claimed_payload:
        raise BootstrapError("protocol snapshot payload binding mismatch")
    if (
        snapshot.get("schema_version") != "mcsk-dh-pilot-03.protocol-snapshot.v1"
        or snapshot.get("batch_id") != "DH-PILOT-03-v1"
        or snapshot.get("formal_conditions_executed") is not False
        or snapshot.get("source_path") != f"{EXPERIMENT_RELATIVE}/mcsk_v0_pilot_03/protocol.py"
        or snapshot.get("source_sha256") != binding["source_sha256"]
        or _hash_regular(CANONICAL_PROTOCOL_SOURCE) != binding["source_sha256"]
        or snapshot.get("derived_counts") != EXPECTED_COUNTS
        or snapshot.get("negative_expected_outcomes") != E4_EXPECTED_OUTCOMES
        or snapshot.get("counterfactual_stage_contribution_contract") != EXPECTED_STAGE_CONTRACT
        or snapshot.get("common_random_number_certificate") != EXPECTED_COMMON_RANDOM_CERTIFICATE
        or manifest.get("common_random_number_certificate") != EXPECTED_COMMON_RANDOM_CERTIFICATE
        or manifest.get("protocol_snapshot_payload_sha256") != claimed_payload
    ):
        raise BootstrapError("protocol snapshot source/count/E4/stage contract drifted")


def _check_prior_baseline(manifest: Mapping[str, Any]) -> None:
    _require_read_only(CANONICAL_BASELINE)
    _require_read_only(CANONICAL_BASELINE_SHA)
    binding = manifest.get("prior_baseline")
    exact = {
        "baseline_id": "DH-PILOT-03-E0-PRIOR-BATCHES",
        "json_path": f"{EXPERIMENT_RELATIVE}/frozen/prior-batches-baseline.json",
        "sha_manifest_path": f"{EXPERIMENT_RELATIVE}/frozen/prior-batches-archive.sha256",
        "scope_batches": ["DH-PILOT-01-v1", "DH-PILOT-02-v1"],
        "verifier_scope_ids": ["pilot01", "pilot02"],
        "verifiers_all_pass": True,
    }
    if not isinstance(binding, Mapping) or set(binding) != {*exact, "json_sha256", "sha_manifest_sha256", "combined_aggregate_sha256"}:
        raise BootstrapError("formal manifest prior-baseline binding shape mismatch")
    if any(binding.get(key) != value for key, value in exact.items()) or any(
        not _is_sha(binding.get(key)) for key in ("json_sha256", "sha_manifest_sha256", "combined_aggregate_sha256")
    ):
        raise BootstrapError("formal manifest prior-baseline identity/hash mismatch")
    if _hash_regular(CANONICAL_BASELINE) != binding["json_sha256"] or _hash_regular(CANONICAL_BASELINE_SHA) != binding["sha_manifest_sha256"]:
        raise BootstrapError("prior-baseline file hash differs from main binding")
    baseline = _strict_json(CANONICAL_BASELINE)
    if not isinstance(baseline, Mapping):
        raise BootstrapError("prior baseline must be an object")
    scopes = baseline.get("scopes")
    verifier = baseline.get("verifier_runs")
    observations = verifier.get("observations") if isinstance(verifier, Mapping) else None
    combined = baseline.get("combined")
    invariants = baseline.get("prior_invariants")
    sha_bytes = CANONICAL_BASELINE_SHA.read_bytes()
    if sha_bytes.startswith(b"\xef\xbb\xbf"):
        raise BootstrapError("prior SHA manifest may not contain a UTF-8 BOM")
    try:
        sha_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise BootstrapError("prior SHA manifest is not strict UTF-8") from exc
    if (
        baseline.get("schema_version") != "mcsk-dh-pilot-03.prior-batches-baseline.v1"
        or baseline.get("baseline_id") != exact["baseline_id"]
        or not isinstance(scopes, list)
        or [row.get("scope_id") for row in scopes if isinstance(row, Mapping)] != ["pilot01", "pilot02"]
        or [row.get("batch_id") for row in scopes if isinstance(row, Mapping)] != exact["scope_batches"]
        or not isinstance(verifier, Mapping)
        or verifier.get("requested") is not True
        or verifier.get("execution_mode") != "subprocess"
        or verifier.get("all_pass") is not True
        or not isinstance(observations, list)
        or [row.get("scope_id") for row in observations if isinstance(row, Mapping)] != ["pilot01", "pilot02"]
        or any(not isinstance(row, Mapping) or row.get("verdict") != "PASS" or row.get("exit_code") != 0 for row in observations)
        or not isinstance(combined, Mapping)
        or combined.get("scope_count") != 2
        or combined.get("sha_manifest") != exact["sha_manifest_path"]
        or combined.get("aggregate_sha256") != binding["combined_aggregate_sha256"]
        or _sha256_bytes(sha_bytes) != binding["combined_aggregate_sha256"]
        or not isinstance(invariants, Mapping)
        or not isinstance(invariants.get("r7"), Mapping)
        or invariants["r7"].get("value") != "6/6"
        or not isinstance(invariants.get("k4"), Mapping)
        or invariants["k4"].get("value") != "41/41"
    ):
        raise BootstrapError("canonical prior baseline identity, verifier, aggregate, r7 or K4 evidence drifted")


def _check_negative(manifest: Mapping[str, Any]) -> Mapping[str, Any]:
    _require_read_only(CANONICAL_NEGATIVE)
    expected_relative = f"{EXPERIMENT_RELATIVE}/frozen/negative-gates-v3.json"
    if (
        manifest.get("negative_manifest") != expected_relative
        or manifest.get("negative_expected_outcomes") != E4_EXPECTED_OUTCOMES
        or not _is_sha(manifest.get("negative_manifest_file_sha256"))
        or _hash_regular(CANONICAL_NEGATIVE) != manifest.get("negative_manifest_file_sha256")
    ):
        raise BootstrapError("main manifest negative binding mismatch")
    negative = _strict_json(CANONICAL_NEGATIVE)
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
    if not isinstance(negative, Mapping) or set(negative) != expected_keys:
        raise BootstrapError("negative manifest exact field inventory mismatch")
    expected_logs = [
        {"run_id": run_id, "log_path": f"raw/E4-NEGATIVE-GATES/{run_id}.json"}
        for run_id in E4_EXPECTED_OUTCOMES
    ]
    expected_injections = [
        {"run_id": run_id, "expected": "rejected_at_earliest_contract"}
        for run_id in E4_EXPECTED_OUTCOMES
    ]
    payload = dict(negative)
    claimed = payload.pop("negative_manifest_payload_sha256", None)
    if (
        negative.get("schema_version") != "mcsk-dh-pilot-03.negative-manifest.v1"
        or negative.get("batch_id") != "DH-PILOT-03-E4-v1"
        or negative.get("protocol_batch") != "DH-PILOT-03-v1"
        or negative.get("frozen_at") != manifest.get("frozen_at")
        or negative.get("experiment_root") != EXPERIMENT_RELATIVE
        or negative.get("expected_logs") != expected_logs
        or negative.get("injections") != expected_injections
        or negative.get("expected_outcomes") != E4_EXPECTED_OUTCOMES
        or negative.get("overwrite_policy") != "refuse"
        or not _is_sha(claimed)
        or _sha256_json(payload) != claimed
    ):
        raise BootstrapError("negative manifest identity, matrix, outcome or payload hash mismatch")
    return negative


def bootstrap(manifest_path: Path) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    """Verify all frozen evidence before returning values to the runtime import."""

    manifest_path = manifest_path.resolve()
    if manifest_path != CANONICAL_MANIFEST:
        raise BootstrapError("formal batches require the canonical frozen DH-PILOT-03-v1 manifest")
    _check_frozen_directory()
    _require_read_only(manifest_path)
    manifest = _strict_json(manifest_path)
    if not isinstance(manifest, Mapping):
        raise BootstrapError("formal manifest must be an object")
    _check_main_self_hashes(manifest)
    _check_inventory(manifest)
    _check_protocol(manifest)
    _check_prior_baseline(manifest)
    negative = _check_negative(manifest)
    return manifest, negative


def _require_exact_json_directory(path: Path, expected_stems: set[str]) -> None:
    if path.is_symlink() or not path.is_dir():
        raise BootstrapError(f"formal phase directory is unavailable or linked: {path}")
    actual = {item.name for item in path.iterdir()}
    expected = {f"{stem}.json" for stem in expected_stems}
    if actual != expected or any(item.is_symlink() or not item.is_file() for item in path.iterdir()):
        raise BootstrapError(f"formal phase raw inventory mismatch: {path}")


def _formal_phase_check(batch: str) -> None:
    """Reject stale recovery state and enforce the exact F -> R -> E4 phase."""

    for relative in (".batch-locks", ".staging"):
        if (EXPERIMENT_ROOT / relative).exists():
            raise BootstrapError(f"unresolved global formal recovery state: {relative}")
    raw_root = EXPERIMENT_ROOT / "raw"
    results_root = EXPERIMENT_ROOT / "results"
    f_ids = {f"F{slot:02d}-{arm}" for slot in range(24) for arm in ("VIS", "HID")}
    r_ids = {
        f"F{slot:02d}-R{tape:02d}-{physical}-{competition}-{arm}"
        for slot in range(24)
        for tape in range(6)
        for physical in ("PB0-LOADED-FEASIBLE", "PB1-FIXED-RAIL")
        for competition in ("CB0-NEUTRAL-LOW", "CB1-NEUTRAL-HIGH")
        for arm in ("G-HI", "G-LO", "QREQ-ON", "QREQ-OFF", "QCLU-ON", "QCLU-OFF", "L-OFF", "L-ON", "L-RENAME", "L-PRESENT")
    }
    if batch == "F":
        if raw_root.exists() or results_root.exists():
            raise BootstrapError("F phase requires absent raw/results roots")
        return
    expected_raw_dirs = {"DH-PILOT-03-F"} if batch == "R" else {"DH-PILOT-03-F", "DH-PILOT-03-R"}
    expected_results = {"DH-PILOT-03-F-run.json"} if batch == "R" else {"DH-PILOT-03-F-run.json", "DH-PILOT-03-R-run.json"}
    if (
        raw_root.is_symlink()
        or not raw_root.is_dir()
        or {path.name for path in raw_root.iterdir()} != expected_raw_dirs
        or any(path.is_symlink() or not path.is_dir() for path in raw_root.iterdir())
        or results_root.is_symlink()
        or not results_root.is_dir()
        or {path.name for path in results_root.iterdir()} != expected_results
        or any(path.is_symlink() or not path.is_file() for path in results_root.iterdir())
    ):
        raise BootstrapError(f"{batch} phase predecessor inventory is incomplete, extra, or out of order")
    _require_exact_json_directory(raw_root / "DH-PILOT-03-F", f_ids)
    if batch == "E4":
        _require_exact_json_directory(raw_root / "DH-PILOT-03-R", r_ids)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--batch", required=True, choices=("F", "R", "E4"))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    try:
        manifest, negative_manifest = bootstrap(Path(args.manifest))
        _formal_phase_check(args.batch)
    except BootstrapError as exc:
        raise SystemExit(str(exc)) from exc

    # Runtime imports are intentionally below the complete standard-library
    # bootstrap.  A modified engine/runner/negative implementation cannot be
    # imported merely by invoking the formal command.
    if str(EXPERIMENT_ROOT) not in sys.path:
        sys.path.insert(0, str(EXPERIMENT_ROOT))
    from mcsk_v0_pilot_03.batch import (
        run_e4_batch,
        run_f_batch,
        run_r_batch,
        validate_negative_manifest,
        verify_frozen_files,
    )

    verify_frozen_files(manifest, REPO_ROOT)
    validate_negative_manifest(manifest, negative_manifest)
    if args.batch == "F":
        summary = run_f_batch(manifest=manifest, experiment_root=EXPERIMENT_ROOT)
    elif args.batch == "R":
        summary = run_r_batch(manifest=manifest, experiment_root=EXPERIMENT_ROOT)
    else:
        summary = run_e4_batch(
            manifest=manifest,
            negative_manifest=negative_manifest,
            experiment_root=EXPERIMENT_ROOT,
        )
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
