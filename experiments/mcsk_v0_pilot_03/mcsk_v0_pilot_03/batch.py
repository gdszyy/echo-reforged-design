"""Isolated, overwrite-refusing DH-PILOT-03 batch orchestration.

No path, module, or output from another experiment is imported or opened here.
Formal batch functions are explicit entry points; importing this module is
data-only and never executes an F, R, or E4 condition.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Any, Iterator, Mapping

from .contracts import generator_view, read_json, sha256_file, sha256_json
from .engine import eligibility_allows, not_entered_r_log, run_confirmation, run_formation
from .negative import run_injection
from .posthoc import build_posthoc_overlay
from .protocol import (
    BATCH_ID,
    COMMON_RANDOM_NUMBER_CERTIFICATE,
    COMPETITION_BLOCKS,
    COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT,
    EXPECTED_E4_LOGS,
    EXPECTED_F_LOGS,
    EXPECTED_R_LOGS,
    F_ARMS,
    F_MASTERS,
    EXPECTED_RESULT_NAMES,
    LIMITATION_ATTRIBUTION_CONTRACT,
    LIMITATION_ATTRIBUTIONS,
    NEGATIVE_EXPECTED_OUTCOMES,
    NEGATIVE_GATES,
    PHYSICAL_BLOCKS,
    R_ARMS,
    R_MASTERS,
    expected_comparison_entries,
    expected_log_entries,
    expected_random_scalar_counts,
    expected_unique_random_draw_counts,
    f_random_condition_certificates,
    f_random_conditions,
    negative_log_entries,
    r_random_condition_certificates,
    r_random_conditions,
)


EXPERIMENT_ROOT = "experiments/mcsk_v0_pilot_03"
MANIFEST_HASH_FIELD = "manifest_payload_sha256"
MANIFEST_CONTRACT_HASH_FIELD = "manifest_contract_sha256"
SIMULATION_ARM_KEYS = {"fidelity", "cue", "source_arm", "fragment_callable", "gate"}
CANONICAL_PROTOCOL_PREREGISTRATION = {
    "path": "experiments/mcsk_v0_pilot_03/frozen/protocol-preregistration.json",
    "complete_expected_logs": EXPECTED_F_LOGS + EXPECTED_R_LOGS + EXPECTED_E4_LOGS,
    "complete_comparisons": len(expected_comparison_entries()),
    "complete_random_scalars": expected_random_scalar_counts()["total"],
    "complete_unique_sha_draws": expected_unique_random_draw_counts()["total"],
}
CANONICAL_NEGATIVE_MANIFEST = "experiments/mcsk_v0_pilot_03/frozen/negative-gates-v3.json"
CANONICAL_PRIOR_BASELINE = "experiments/mcsk_v0_pilot_03/frozen/prior-batches-baseline.json"
CANONICAL_PRIOR_BASELINE_SHA = "experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256"
NEGATIVE_MANIFEST_HASH_FIELD = "negative_manifest_payload_sha256"
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
FROZEN_SOURCE_DIRECTORIES = ("mcsk_v0_pilot_03", "tools", "tests", "auditor")
FROZEN_TOP_LEVEL_FILES = ("README.md",)
PREREGISTRATION_INTEGRITY = {
    "protocol_frozen_before_formal_engine_execution": True,
    "formal_conditions_previewed_before_protocol_freeze": False,
    "seed_selection_from_prior_or_preview_results": False,
    "threshold_or_stop_tuning": False,
    "failed_run_deletion": False,
    "comparison_across_physical_or_competition_blocks": False,
}
CANONICAL_PROPAGATION_FAMILIES = {
    "Qreq": {"family": "CF-14Q-request", "comparison_edge": "QREQ-ON__QREQ-OFF"},
    "Qclu": {"family": "CF-14Q-clue", "comparison_edge": "QCLU-ON__QCLU-OFF"},
}
CANONICAL_PROPAGATION_COVERAGE = {
    "families": CANONICAL_PROPAGATION_FAMILIES,
    "strata": {
        "tape_indices": list(range(len(R_MASTERS))),
        "physical_blocks": list(PHYSICAL_BLOCKS),
        "competition_blocks": list(COMPETITION_BLOCKS),
        "slot_pool": list(range(len(F_MASTERS))),
        "strata_per_family": len(R_MASTERS) * len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS),
        "unique_slots_per_stratum": len(F_MASTERS),
        "pairing": "same_slot_tape_physical_and_competition_block_only",
    },
    "same_pair_witness": {
        "all_of": ["candidate_set_changed"],
        "any_of": ["selection_changed", "attempt_operation_changed", "settlement_status_changed"],
        "success_required": False,
        "social_outcome_required": False,
    },
    "stratum_verdict": {
        "structural_fail": "FAIL",
        "zero_entered_pairs": "NOT ENTERED",
        "entered_without_witness": "INCONCLUSIVE",
        "one_or_more_same_pair_witnesses": "PASS",
    },
    "family_verdict": {
        "all_24_strata_pass": "PASS",
        "any_stratum_fail": "FAIL",
        "otherwise": "INCONCLUSIVE",
    },
}
CANONICAL_TOLERANCES = {
    "population_inventory_position_body_sources": 0,
    "high_low_hard_accounts_anchors_private_semantics": 0,
    "meta_label_raw_trajectory": 0,
    "within_block_paired_random_conditions": 0,
    "cross_physical_or_competition_block_pairing_allowed": False,
}
CANONICAL_ACCEPTANCE_CONTRACT = {
    "frozen_before_formal_execution": True,
    "verdict_vocabulary": ["PASS", "FAIL", "INCONCLUSIVE", "NOT ENTERED"],
    "stopping_and_entry": {
        "formation_ticks": [1, 2, 3, 4],
        "stop_on_formation": False,
        "complete_F_required": True,
        "complete_R_static_superset_required": True,
        "failed_runs_preserved": True,
        "no_result_aware_retry": True,
    },
    "zero_tolerances": CANONICAL_TOLERANCES,
    "counterfactual_stage_contribution": COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT,
    "propagation_coverage": CANONICAL_PROPAGATION_COVERAGE,
}
CANONICAL_V1_REUSE_CONTRACT = {
    "pilot01_manifest": {
        "path": "experiments/mcsk_v0/frozen/dh-pilot-01-v1.json",
        "baseline_sha256": "9fa119d6a8cb1590b29ae682024018ccff44c4253fee70aef80084b110a222d2",
    },
    "pilot01_engine": {
        "path": "experiments/mcsk_v0/mcsk_v0/engine.py",
        "baseline_sha256": "238f7b7fe8f9b08df29b85ab0540797e89ee7a73154ac419617d2e41f4c1a036",
    },
    "unchanged": {
        "formation": {
            "episode_threshold": 0.28,
            "prospective_threshold": 0.34,
            "cognition_ticks": 4,
            "stop_on_formation": False,
        },
        "candidate_boundary": {
            "decision_boundaries_T3": 3,
        "max_candidates_per_boundary": 6,
            "max_primitives_per_candidate": 3,
            "max_parent_sequences": 2,
            "local_changes_per_candidate": 1,
            "required_unselected_alternatives": 1,
            "selection": "lowest_frozen_attention_draw_among_generated_candidates",
            "numeric_result_evaluation": False,
        },
        "settlement_thresholds": {
            "late_dependent_interrupt": 0.22,
            "signal_reply_completion": 0.15,
            "route_attempt_completion": 0.28,
            "object_release_completion": 0.18,
        },
    },
    "v3_experiment_blocks": {
        "formation_slots": len(F_MASTERS),
        "r_tapes": len(R_MASTERS),
        "physical_blocks": len(PHYSICAL_BLOCKS),
        "competition_blocks": len(COMPETITION_BLOCKS),
        "largest_sourced_v3_realized_surface_within_v1_maximum": 4,
        "ordinary_neutral_competition_only": True,
        "propagation_coverage": True,
    },
}
CANONICAL_REQUIRED_READING_NON_R7 = [
    {
        "path": "docs/theory/mcsk/k5-owner-review-audit.md",
        "sha256": "62947c17d685a0fa7cc8867180720a16a59ae69287ce337e5c5106a875c06f3b",
        "role": "read_only_reference",
        "included_in_r7_fingerprints": False,
    }
]
CANONICAL_R7_FINGERPRINT_SOURCE = {
    "path": "experiments/mcsk_v0/frozen/dh-pilot-01-v1.json",
    "sha256": CANONICAL_V1_REUSE_CONTRACT["pilot01_manifest"]["baseline_sha256"],
    "count": 6,
    "verified_current_files": True,
}
CANONICAL_R7_FINGERPRINT_PATHS = (
    "docs/theory/minimum-complete-society-kernel.md",
    "docs/theory/mcsk/k0-owner-decisions-evidence.md",
    "docs/theory/mcsk/k1-causal-kernel.md",
    "docs/theory/mcsk/k2-social-reproduction.md",
    "docs/theory/mcsk/k3-mining-town-slice.md",
    "docs/theory/mcsk/k4-verification-counterfactuals.md",
)
CANONICAL_STATUS_LAYERS = [
    "NO_FORMATION",
    "NO_RECALL",
    "NO_RELEVANT_CANDIDATE",
    "CANDIDATE_NOT_SELECTED",
    "LEGAL_ABANDONMENT",
    "ATTEMPT_FAILED",
    "PHYSICAL_COMPLETION",
    "NOT_ENTERED",
]


def project_simulation_arm(arm_config: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in arm_config.items() if key in SIMULATION_ARM_KEYS}


def manifest_payload_sha256(manifest: Mapping[str, Any]) -> str:
    payload = dict(manifest)
    payload.pop(MANIFEST_HASH_FIELD, None)
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def manifest_contract_sha256(manifest: Mapping[str, Any]) -> str:
    """Hash the complete frozen manifest except its two self-identifying hashes."""

    payload = dict(manifest)
    payload.pop(MANIFEST_HASH_FIELD, None)
    payload.pop(MANIFEST_CONTRACT_HASH_FIELD, None)
    return sha256_json(payload)


def _ordered_equal(actual: Any, expected: Any) -> bool:
    if isinstance(actual, Mapping) and isinstance(expected, Mapping):
        return list(actual) == list(expected) and all(_ordered_equal(actual[key], expected[key]) for key in expected)
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _ordered_equal(left, right) for left, right in zip(actual, expected, strict=True)
        )
    return actual == expected


def _is_canonical_sha256(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def expected_frozen_inventory(repo_root: Path) -> list[str]:
    """Return the complete implementation/support inventory frozen for V3.

    The formal manifest cannot hash itself.  It does bind every implementation,
    test, independent-auditor and README file, plus the four write-once support
    files that exist independently of the main manifest.  Runtime recomputation
    therefore detects both missing frozen files and newly introduced source.
    """

    repo_root = repo_root.resolve()
    experiment_root = (repo_root / EXPERIMENT_ROOT).resolve()
    paths: set[Path] = set()
    for relative in FROZEN_SOURCE_DIRECTORIES:
        directory = experiment_root / relative
        if not directory.is_dir() or directory.is_symlink():
            raise RuntimeError(f"frozen source directory is unavailable or linked: {directory}")
        for path in directory.rglob("*"):
            if path.is_symlink():
                raise RuntimeError(f"symlink is forbidden in frozen source inventory: {path}")
            if not path.is_file() or "__pycache__" in path.parts or path.suffix.casefold() in {".pyc", ".pyo"}:
                continue
            paths.add(path.resolve())
    for relative in FROZEN_TOP_LEVEL_FILES:
        path = (experiment_root / relative).resolve()
        if not path.is_file() or path.is_symlink():
            raise RuntimeError(f"frozen top-level source is unavailable or linked: {path}")
        paths.add(path)
    for relative in (
        CANONICAL_PROTOCOL_PREREGISTRATION["path"],
        CANONICAL_PRIOR_BASELINE,
        CANONICAL_PRIOR_BASELINE_SHA,
        CANONICAL_NEGATIVE_MANIFEST,
    ):
        paths.add((repo_root / relative).resolve())

    inventory: list[str] = []
    for path in paths:
        try:
            relative = path.relative_to(repo_root).as_posix()
            path.relative_to(experiment_root)
        except ValueError as exc:
            raise RuntimeError(f"frozen inventory path escapes experiment root: {path}") from exc
        inventory.append(relative)
    return sorted(inventory)


def expected_f_matrix() -> dict[str, Any]:
    return {
        "slots": [
            {"slot": slot, "master": master, "arms": list(F_ARMS)}
            for slot, master in enumerate(F_MASTERS)
        ],
        "random_conditions": {
            f"F{slot:02d}": f_random_conditions(slot, master)
            for slot, master in enumerate(F_MASTERS)
        },
        "random_condition_certificates": {
            f"F{slot:02d}": f_random_condition_certificates(slot, master)
            for slot, master in enumerate(F_MASTERS)
        },
    }


def expected_r_matrix() -> dict[str, Any]:
    return {
        "masters": list(R_MASTERS),
        "physical_blocks": list(PHYSICAL_BLOCKS),
        "competition_blocks": list(COMPETITION_BLOCKS),
        "arms": R_ARMS,
        "random_conditions": {
            f"F{slot:02d}-R{tape_index:02d}-{block}-{competition}": r_random_conditions(slot, tape_index, master, block, competition)
            for slot in range(len(F_MASTERS))
            for tape_index, master in enumerate(R_MASTERS)
            for block in PHYSICAL_BLOCKS
            for competition in COMPETITION_BLOCKS
        },
        "random_condition_certificates": {
            f"F{slot:02d}-R{tape_index:02d}-{block}-{competition}": r_random_condition_certificates(slot, tape_index, master, block, competition)
            for slot in range(len(F_MASTERS))
            for tape_index, master in enumerate(R_MASTERS)
            for block in PHYSICAL_BLOCKS
            for competition in COMPETITION_BLOCKS
        },
        "comparison_edges": expected_comparison_entries(),
    }


def _validate_prior_baseline_binding(manifest: Mapping[str, Any]) -> Mapping[str, Any]:
    binding = manifest.get("prior_baseline")
    if not isinstance(binding, Mapping):
        raise RuntimeError("formal manifest mandatory prior-baseline binding is missing")
    exact = {
        "baseline_id": "DH-PILOT-03-E0-PRIOR-BATCHES",
        "json_path": CANONICAL_PRIOR_BASELINE,
        "sha_manifest_path": CANONICAL_PRIOR_BASELINE_SHA,
        "scope_batches": ["DH-PILOT-01-v1", "DH-PILOT-02-v1"],
        "verifier_scope_ids": ["pilot01", "pilot02"],
        "verifiers_all_pass": True,
    }
    if any(binding.get(key) != value for key, value in exact.items()):
        raise RuntimeError("formal manifest mandatory prior-baseline identity drifted")
    if set(binding) != {
        *exact,
        "json_sha256",
        "sha_manifest_sha256",
        "combined_aggregate_sha256",
    }:
        raise RuntimeError("formal manifest mandatory prior-baseline fields drifted")
    for key in ("json_sha256", "sha_manifest_sha256", "combined_aggregate_sha256"):
        if not _is_canonical_sha256(binding.get(key)):
            raise RuntimeError(f"formal manifest prior-baseline {key} is not canonical SHA-256")
    return binding


def validate_main_manifest(manifest: Mapping[str, Any]) -> dict[str, int]:
    if manifest.get("batch_id") != BATCH_ID:
        raise RuntimeError("frozen main manifest batch identity mismatch")
    if manifest.get("experiment_root") != EXPERIMENT_ROOT:
        raise RuntimeError("frozen main manifest experiment_root mismatch")
    if manifest.get("overwrite_policy") != "refuse":
        raise RuntimeError("formal overwrite policy must be refuse")
    if manifest.get("formal_results_may_not_tune_this_manifest") is not True:
        raise RuntimeError("formal manifest must prohibit result-aware tuning")
    claimed_hash = manifest.get(MANIFEST_HASH_FIELD)
    if not _is_canonical_sha256(claimed_hash):
        raise RuntimeError("frozen main manifest payload hash must be present as canonical 64-hex")
    if claimed_hash != manifest_payload_sha256(manifest):
        raise RuntimeError("frozen main manifest payload hash mismatch")
    claimed_contract = manifest.get(MANIFEST_CONTRACT_HASH_FIELD)
    if not _is_canonical_sha256(claimed_contract):
        raise RuntimeError("frozen main manifest contract hash must be present as canonical 64-hex")
    if claimed_contract != manifest_contract_sha256(manifest):
        raise RuntimeError("frozen main manifest contract hash mismatch")
    preregistration = manifest.get("protocol_preregistration")
    if not isinstance(preregistration, Mapping) or any(
        preregistration.get(key) != value for key, value in CANONICAL_PROTOCOL_PREREGISTRATION.items()
    ) or any(not _is_canonical_sha256(preregistration.get(key)) for key in ("file_sha256", "payload_sha256", "source_sha256")):
        raise RuntimeError("formal manifest is not bound to the canonical frozen protocol preregistration")
    if manifest.get("negative_manifest") != CANONICAL_NEGATIVE_MANIFEST:
        raise RuntimeError("formal manifest is not bound to the canonical negative manifest")
    if not _is_canonical_sha256(manifest.get("negative_manifest_file_sha256")):
        raise RuntimeError("formal manifest negative-manifest file hash is missing")
    if not _ordered_equal(manifest.get("negative_expected_outcomes"), NEGATIVE_EXPECTED_OUTCOMES):
        raise RuntimeError("formal manifest exact E4 code/stage outcomes mismatch")
    baseline = _validate_prior_baseline_binding(manifest)
    if not _ordered_equal(manifest.get("preregistration_integrity"), PREREGISTRATION_INTEGRITY):
        raise RuntimeError("formal manifest preregistration-integrity contract mismatch")
    if not _ordered_equal(manifest.get("acceptance_contract"), CANONICAL_ACCEPTANCE_CONTRACT):
        raise RuntimeError("formal manifest acceptance contract mismatch")
    if not _ordered_equal(manifest.get("v1_reuse_contract"), CANONICAL_V1_REUSE_CONTRACT):
        raise RuntimeError("formal manifest V1 reuse contract mismatch")
    if not _ordered_equal(manifest.get("required_reading_non_r7"), CANONICAL_REQUIRED_READING_NON_R7):
        raise RuntimeError("formal manifest non-r7 required reading mismatch")
    if not _ordered_equal(manifest.get("r7_fingerprint_source"), CANONICAL_R7_FINGERPRINT_SOURCE):
        raise RuntimeError("formal manifest r7 fingerprint source binding mismatch")
    fingerprints = manifest.get("r7_fingerprints")
    if (
        not isinstance(fingerprints, Mapping)
        or tuple(fingerprints) != CANONICAL_R7_FINGERPRINT_PATHS
        or any(not _is_canonical_sha256(value) for value in fingerprints.values())
    ):
        raise RuntimeError("formal manifest exact r7 6/6 fingerprint inventory mismatch")
    if manifest.get("r7_revision") is not None:
        raise RuntimeError("formal manifest r7 revision must preserve the V1 null declaration")
    if manifest.get("k4_permanent_failure_ledger") != {"expected_rows": 41, "expected_unique_ids": 41}:
        raise RuntimeError("formal manifest K4 permanent-failure ledger is not exactly 41/41")
    if not _ordered_equal(manifest.get("tolerances"), CANONICAL_TOLERANCES):
        raise RuntimeError("formal manifest top-level tolerances differ from acceptance contract")
    if not _ordered_equal(manifest.get("limitation_attribution_contract"), LIMITATION_ATTRIBUTION_CONTRACT):
        raise RuntimeError("formal manifest limitation-attribution contract mismatch")
    if manifest.get("limitation_attributions") != list(LIMITATION_ATTRIBUTIONS):
        raise RuntimeError("formal manifest limitation-attribution vocabulary mismatch")
    if not _ordered_equal(manifest.get("common_random_number_certificate"), COMMON_RANDOM_NUMBER_CERTIFICATE):
        raise RuntimeError("formal manifest common-random/tie certificate mismatch")
    if manifest.get("expected_results") != list(EXPECTED_RESULT_NAMES):
        raise RuntimeError("formal manifest result inventory mismatch")
    if manifest.get("formal_conditions_executed_at_freeze") is not False:
        raise RuntimeError("formal manifest lacks the pre-execution freeze certificate")
    audit_only = manifest.get("audit_only")
    if not isinstance(audit_only, Mapping) or audit_only.get("status_layers") != CANONICAL_STATUS_LAYERS:
        raise RuntimeError("formal manifest explicit status-layer vocabulary mismatch")
    if audit_only.get("positive_social_outcome_is_not_an_acceptance_target") is not True:
        raise RuntimeError("formal manifest must keep positive social outcomes outside acceptance")

    expected_all = expected_log_entries() + negative_log_entries()
    if manifest.get("expected_logs") != expected_all:
        raise RuntimeError("frozen expected_logs identity or order mismatch")
    counts = {
        "formation": EXPECTED_F_LOGS,
        "confirmation_superset": EXPECTED_R_LOGS,
        "negative_gates": EXPECTED_E4_LOGS,
        "total": EXPECTED_F_LOGS + EXPECTED_R_LOGS + EXPECTED_E4_LOGS,
    }
    if manifest.get("expected_log_counts") != counts:
        raise RuntimeError("frozen expected_log_counts mismatch")
    if not _ordered_equal(manifest.get("f_matrix"), expected_f_matrix()):
        raise RuntimeError("frozen F matrix or exact condition certificates mismatch")
    if not _ordered_equal(manifest.get("r_matrix"), expected_r_matrix()):
        raise RuntimeError("frozen R matrix, physical blocks, comparisons, or condition certificates mismatch")
    frozen_hashes = manifest.get("frozen_file_hashes")
    inventory = manifest.get("frozen_inventory")
    if not isinstance(frozen_hashes, Mapping) or not frozen_hashes:
        raise RuntimeError("frozen_file_hashes must be a non-empty mapping")
    if inventory != sorted(frozen_hashes):
        raise RuntimeError("frozen_inventory must exactly and canonically enumerate frozen_file_hashes")
    if any(not isinstance(path, str) or not _is_canonical_sha256(digest) for path, digest in frozen_hashes.items()):
        raise RuntimeError("frozen_file_hashes contains a malformed path or digest")
    required_bindings = {
        CANONICAL_PROTOCOL_PREREGISTRATION["path"]: preregistration["file_sha256"],
        CANONICAL_NEGATIVE_MANIFEST: manifest["negative_manifest_file_sha256"],
        CANONICAL_PRIOR_BASELINE: baseline["json_sha256"],
        CANONICAL_PRIOR_BASELINE_SHA: baseline["sha_manifest_sha256"],
    }
    if any(frozen_hashes.get(path) != digest for path, digest in required_bindings.items()):
        raise RuntimeError("frozen support-file hashes differ from their semantic bindings")
    generator_view(manifest)
    return counts


def validate_negative_manifest(main_manifest: Mapping[str, Any], negative_manifest: Mapping[str, Any]) -> None:
    if negative_manifest.get("schema_version") != "mcsk-dh-pilot-03.negative-manifest.v1":
        raise RuntimeError("negative manifest schema identity mismatch")
    if negative_manifest.get("batch_id") != "DH-PILOT-03-E4-v1":
        raise RuntimeError("negative manifest batch identity mismatch")
    if negative_manifest.get("protocol_batch") != BATCH_ID:
        raise RuntimeError("negative manifest protocol identity mismatch")
    if negative_manifest.get("experiment_root") != EXPERIMENT_ROOT:
        raise RuntimeError("negative manifest experiment_root mismatch")
    if negative_manifest.get("expected_logs") != negative_log_entries():
        raise RuntimeError("negative manifest expected-log matrix mismatch")
    expected_injections = [
        {"run_id": run_id, "expected": "rejected_at_earliest_contract"}
        for run_id in NEGATIVE_GATES
    ]
    if negative_manifest.get("injections") != expected_injections:
        raise RuntimeError("negative manifest injections mismatch")
    if not _ordered_equal(negative_manifest.get("expected_outcomes"), NEGATIVE_EXPECTED_OUTCOMES):
        raise RuntimeError("negative manifest exact E4 code/stage outcomes mismatch")
    if not _ordered_equal(main_manifest.get("negative_expected_outcomes"), NEGATIVE_EXPECTED_OUTCOMES):
        raise RuntimeError("main manifest exact E4 code/stage outcomes mismatch")
    if negative_manifest.get("overwrite_policy") != "refuse":
        raise RuntimeError("negative overwrite policy must be refuse")
    if negative_manifest.get("frozen_at") != main_manifest.get("frozen_at"):
        raise RuntimeError("main and negative manifest freeze timestamps differ")
    claimed_hash = negative_manifest.get(NEGATIVE_MANIFEST_HASH_FIELD)
    if not _is_canonical_sha256(claimed_hash):
        raise RuntimeError("negative manifest payload hash is missing")
    payload = dict(negative_manifest)
    payload.pop(NEGATIVE_MANIFEST_HASH_FIELD, None)
    if claimed_hash != sha256_json(payload):
        raise RuntimeError("negative manifest payload hash mismatch")
    main_negative = [
        entry
        for entry in main_manifest.get("expected_logs", [])
        if str(entry.get("log_path", "")).startswith("raw/E4-NEGATIVE-GATES/")
    ]
    if main_negative != negative_log_entries():
        raise RuntimeError("main and negative manifests are not bound to the same E4 logs")


def verify_frozen_files(manifest: Mapping[str, Any], repo_root: Path) -> None:
    """Verify the exact complete V3 source/support inventory and every hash."""

    validate_main_manifest(manifest)
    frozen_hashes = manifest.get("frozen_file_hashes")
    if not isinstance(frozen_hashes, Mapping):
        raise RuntimeError("frozen_file_hashes must be a mapping")
    expected_inventory = expected_frozen_inventory(repo_root)
    if manifest.get("frozen_inventory") != expected_inventory or list(frozen_hashes) != expected_inventory:
        raise RuntimeError("frozen implementation/support inventory is incomplete or contains an extra file")
    allowed_root = (repo_root / EXPERIMENT_ROOT).resolve()
    for relative, expected in frozen_hashes.items():
        path = (repo_root / str(relative)).resolve()
        try:
            path.relative_to(allowed_root)
        except ValueError as exc:
            raise RuntimeError(f"frozen file escapes isolated experiment root: {relative}") from exc
        if path.is_symlink() or not path.is_file() or not _is_canonical_sha256(expected):
            raise RuntimeError(f"invalid frozen file entry: {relative}")
        if sha256_file(path) != expected:
            raise RuntimeError(f"frozen file changed after preregistration: {relative}")
    for relative in (
        CANONICAL_PROTOCOL_PREREGISTRATION["path"],
        CANONICAL_NEGATIVE_MANIFEST,
        CANONICAL_PRIOR_BASELINE,
        CANONICAL_PRIOR_BASELINE_SHA,
    ):
        path = (repo_root / relative).resolve()
        if path.stat().st_mode & WRITE_MASK:
            raise RuntimeError(f"frozen support file must remain read-only: {relative}")

    source = manifest["r7_fingerprint_source"]
    pilot01_manifest_path = (repo_root / source["path"]).resolve()
    if not pilot01_manifest_path.is_file() or sha256_file(pilot01_manifest_path) != source["sha256"]:
        raise RuntimeError("canonical pilot-01 manifest no longer matches the r7 fingerprint source")
    pilot01_manifest = read_json(pilot01_manifest_path)
    fingerprints = manifest["r7_fingerprints"]
    if pilot01_manifest.get("r7_fingerprints") != fingerprints:
        raise RuntimeError("formal r7 fingerprints differ from canonical pilot-01 evidence")
    for relative, expected in fingerprints.items():
        path = (repo_root / relative).resolve()
        if not path.is_file() or sha256_file(path) != expected:
            raise RuntimeError(f"r7 fingerprint changed: {relative}")


def _write_staged_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


@contextlib.contextmanager
def _reserve_batch(*, experiment_root: Path, batch_key: str, final_raw_dir: Path, final_summary: Path) -> Iterator[None]:
    if final_raw_dir.exists() or final_summary.exists():
        raise FileExistsError("refusing partial or overwrite formal run")
    lock_root = experiment_root / ".batch-locks"
    try:
        lock_root.mkdir(parents=False, exist_ok=False)
    except FileExistsError as exc:
        raise FileExistsError("a formal batch lock/recovery boundary already exists") from exc
    lock_path = lock_root / f"{batch_key}.lock"
    try:
        with lock_path.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(
                {"state": "RESERVED", "batch": batch_key, "pid": os.getpid()},
                handle,
                ensure_ascii=False,
                sort_keys=True,
            )
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
    except FileExistsError as exc:
        raise FileExistsError(f"batch already reserved: {lock_path}") from exc
    succeeded = False
    try:
        if final_raw_dir.exists() or final_summary.exists():
            raise FileExistsError("refusing partial or overwrite formal run")
        yield
        succeeded = True
    except BaseException as exc:
        try:
            with lock_path.open("a", encoding="utf-8", newline="\n") as handle:
                json.dump(
                    {
                        "state": "FAILED",
                        "error_type": type(exc).__name__,
                        "message": str(exc),
                    },
                    handle,
                    ensure_ascii=False,
                    sort_keys=True,
                )
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException as marker_error:
            if hasattr(exc, "add_note"):
                exc.add_note(f"could not append FAILED lock record: {marker_error}")
        raise
    finally:
        partial_commit = final_raw_dir.exists() != final_summary.exists()
        if succeeded and not partial_commit:
            lock_path.unlink(missing_ok=True)
        try:
            lock_root.rmdir()
        except OSError:
            pass


class _StreamingBatchWriter:
    """Persist each formal record before advancing to the next condition."""

    def __init__(
        self,
        *,
        experiment_root: Path,
        batch_key: str,
        final_raw_dir: Path,
        final_summary: Path,
    ) -> None:
        self.batch_key = batch_key
        self.final_raw_dir = final_raw_dir
        self.final_summary = final_summary
        self.staging_root = experiment_root / ".staging"
        self.stage = self.staging_root / batch_key
        self.staged_raw = self.stage / "raw"
        self.staged_summary = self.stage / "summary.json"
        self.hashes: dict[str, str] = {}
        self.committed = False
        self.staging_root.mkdir(parents=False, exist_ok=False)
        self.stage.mkdir(parents=False, exist_ok=False)
        self.staged_raw.mkdir(parents=False, exist_ok=False)

    def write_record(self, run_id: str, record: Mapping[str, Any]) -> None:
        if run_id in self.hashes:
            raise RuntimeError(f"duplicate staged run id: {run_id}")
        path = self.staged_raw / f"{run_id}.json"
        _write_staged_json(path, record)
        self.hashes[run_id] = sha256_file(path)

    def mark_failed(self, exc: BaseException) -> None:
        failure_marker = self.stage / "FAILED.json"
        if failure_marker.exists():
            return
        try:
            _write_staged_json(
                failure_marker,
                {
                    "schema_version": "mcsk-dh-pilot-03.failed-batch.v1",
                    "state": "FAILED",
                    "batch": self.batch_key,
                    "error_type": type(exc).__name__,
                    "message": str(exc),
                    "persisted_raw_files": len(self.hashes),
                    "last_persisted_run_id": next(reversed(self.hashes), None),
                    "retry_forbidden": True,
                },
            )
        except BaseException:
            pass

    def commit(self, summary: Mapping[str, Any]) -> None:
        summary_value = dict(summary)
        summary_value["raw_log_sha256"] = dict(self.hashes)
        _write_staged_json(self.staged_summary, summary_value)
        if self.final_raw_dir.exists() or self.final_summary.exists():
            raise FileExistsError("formal output appeared during streaming staging")
        self.final_raw_dir.parent.mkdir(parents=True, exist_ok=True)
        self.final_summary.parent.mkdir(parents=True, exist_ok=True)
        self.staged_raw.rename(self.final_raw_dir)
        try:
            self.staged_summary.rename(self.final_summary)
        except BaseException:
            if self.final_raw_dir.exists() and not self.staged_raw.exists():
                try:
                    self.final_raw_dir.rename(self.staged_raw)
                except BaseException:
                    pass
            raise
        self.committed = True
        self.stage.rmdir()
        self.staging_root.rmdir()


@contextlib.contextmanager
def _streaming_batch(
    *,
    experiment_root: Path,
    batch_key: str,
    final_raw_dir: Path,
    final_summary: Path,
) -> Iterator[_StreamingBatchWriter]:
    with _reserve_batch(
        experiment_root=experiment_root,
        batch_key=batch_key,
        final_raw_dir=final_raw_dir,
        final_summary=final_summary,
    ):
        writer: _StreamingBatchWriter | None = None
        try:
            writer = _StreamingBatchWriter(
                experiment_root=experiment_root,
                batch_key=batch_key,
                final_raw_dir=final_raw_dir,
                final_summary=final_summary,
            )
            yield writer
            if not writer.committed:
                raise RuntimeError("formal batch exited without committing its streamed evidence")
        except BaseException as exc:
            if writer is not None:
                writer.mark_failed(exc)
            raise


def run_f_batch(*, manifest: Mapping[str, Any], experiment_root: Path) -> dict[str, Any]:
    validate_main_manifest(manifest)
    generator = generator_view(manifest)
    final_raw = experiment_root / "raw/DH-PILOT-03-F"
    final_summary = experiment_root / "results/DH-PILOT-03-F-run.json"
    with _streaming_batch(experiment_root=experiment_root, batch_key="DH-PILOT-03-F", final_raw_dir=final_raw, final_summary=final_summary) as writer:
        counts = {"PASS": 0, "FAIL": 0, "INCONCLUSIVE": 0, "NOT ENTERED": 0}
        eligibility_counts = {"FWD": 0, "MEM": 0, "NONE": 0, "CONTROL_ONLY": 0}
        for slot, master in enumerate(F_MASTERS):
            conditions = f_random_conditions(slot, master)
            certificates = f_random_condition_certificates(slot, master)
            for arm in F_ARMS:
                run_id = f"F{slot:02d}-{arm}"
                log = run_formation(
                    run_id=run_id,
                    slot=slot,
                    seed=master,
                    source_arm=arm,
                    conditions=conditions,
                    generator_config=generator,
                    condition_certificates=certificates,
                )
                writer.write_record(run_id, log)
                counts[log["verdict"]] += 1
                eligibility_counts[log["eligibility"]] += 1
        summary = {
            "schema_version": 2,
            "batch": "DH-PILOT-03-F",
            "protocol_batch": BATCH_ID,
            "entered_logs": len(writer.hashes),
            "verdict_counts": counts,
            "eligibility_counts": eligibility_counts,
            "selection_rule": "all twenty-four SHA-derived slots and both identity projections; full F1-F4; no stopping",
        }
        writer.commit(summary)
    return summary


def _committed_f_hashes(experiment_root: Path) -> dict[str, str]:
    summary = read_json(experiment_root / "results/DH-PILOT-03-F-run.json")
    expected_summary = {
        "schema_version": 2,
        "batch": "DH-PILOT-03-F",
        "protocol_batch": BATCH_ID,
        "entered_logs": EXPECTED_F_LOGS,
    }
    drift = {
        key: {"expected": value, "actual": summary.get(key)}
        for key, value in expected_summary.items()
        if summary.get(key) != value
    }
    if drift:
        raise RuntimeError(f"committed F summary identity mismatch: {drift}")
    hashes = summary.get("raw_log_sha256")
    expected_ids = {f"F{slot:02d}-{arm}" for slot in range(len(F_MASTERS)) for arm in F_ARMS}
    if not isinstance(hashes, Mapping) or set(hashes) != expected_ids:
        raise RuntimeError("committed F hash index is incomplete")
    raw_dir = experiment_root / "raw/DH-PILOT-03-F"
    if not raw_dir.is_dir() or {path.name for path in raw_dir.iterdir()} != {
        f"{run_id}.json" for run_id in expected_ids
    }:
        raise RuntimeError("committed F raw directory inventory is incomplete or contains uncommitted files")
    for run_id, claimed in hashes.items():
        path = raw_dir / f"{run_id}.json"
        if not _is_canonical_sha256(claimed) or not path.is_file() or sha256_file(path) != claimed:
            raise RuntimeError(f"committed F hash mismatch: {run_id}")
    return {str(key): str(value) for key, value in hashes.items()}


def _committed_r_hashes(experiment_root: Path) -> dict[str, str]:
    summary = read_json(experiment_root / "results/DH-PILOT-03-R-run.json")
    expected_summary = {
        "schema_version": 2,
        "batch": "DH-PILOT-03-R",
        "protocol_batch": BATCH_ID,
        "superset_logs": EXPECTED_R_LOGS,
    }
    drift = {
        key: {"expected": value, "actual": summary.get(key)}
        for key, value in expected_summary.items()
        if summary.get(key) != value
    }
    if drift:
        raise RuntimeError(f"committed R summary identity mismatch: {drift}")
    expected_ids = {
        f"F{slot:02d}-R{tape_index:02d}-{physical_block}-{competition_block}-{arm}"
        for slot in range(len(F_MASTERS))
        for tape_index in range(len(R_MASTERS))
        for physical_block in PHYSICAL_BLOCKS
        for competition_block in COMPETITION_BLOCKS
        for arm in R_ARMS
    }
    hashes = summary.get("raw_log_sha256")
    if not isinstance(hashes, Mapping) or set(hashes) != expected_ids:
        raise RuntimeError("committed R hash index is incomplete")
    raw_dir = experiment_root / "raw/DH-PILOT-03-R"
    if not raw_dir.is_dir() or {path.name for path in raw_dir.iterdir()} != {
        f"{run_id}.json" for run_id in expected_ids
    }:
        raise RuntimeError("committed R raw directory inventory is incomplete or contains uncommitted files")
    for run_id, claimed in hashes.items():
        path = raw_dir / f"{run_id}.json"
        if not _is_canonical_sha256(claimed) or not path.is_file() or sha256_file(path) != claimed:
            raise RuntimeError(f"committed R hash mismatch: {run_id}")
    return {str(key): str(value) for key, value in hashes.items()}


def _load_f_pair(
    experiment_root: Path,
    slot: int,
    committed_hashes: Mapping[str, str],
    generator_hash: str,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    visible = read_json(experiment_root / f"raw/DH-PILOT-03-F/F{slot:02d}-VIS.json")
    hidden = read_json(experiment_root / f"raw/DH-PILOT-03-F/F{slot:02d}-HID.json")
    master = F_MASTERS[slot]
    conditions = f_random_conditions(slot, master)
    for arm, log in (("VIS", visible), ("HID", hidden)):
        run_id = f"F{slot:02d}-{arm}"
        expected = {
            "run_id": run_id,
            "batch": "DH-PILOT-03-F",
            "protocol_batch": BATCH_ID,
            "status": "ENTERED",
            "slot": slot,
            "master": master,
            "source_arm": arm,
            "random_conditions": conditions,
            "generator_input_hash": generator_hash,
            "formation_complete": True,
        }
        drift = {key: {"expected": value, "actual": log.get(key)} for key, value in expected.items() if log.get(key) != value}
        if drift:
            raise RuntimeError(f"F-to-R source binding mismatch at {run_id}: {drift}")
    binding = {
        "formation_run_ids": {"VIS": f"F{slot:02d}-VIS", "HID": f"F{slot:02d}-HID"},
        "formation_raw_sha256": {
            "VIS": committed_hashes[f"F{slot:02d}-VIS"],
            "HID": committed_hashes[f"F{slot:02d}-HID"],
        },
        "formation_master": master,
        "formation_random_conditions_sha256": sha256_json(conditions),
        "generator_input_hash": generator_hash,
    }
    return visible, hidden, binding


def run_r_batch(*, manifest: Mapping[str, Any], experiment_root: Path) -> dict[str, Any]:
    validate_main_manifest(manifest)
    generator = generator_view(manifest)
    generator_hash = sha256_json(generator)
    final_raw = experiment_root / "raw/DH-PILOT-03-R"
    final_summary = experiment_root / "results/DH-PILOT-03-R-run.json"
    with _streaming_batch(experiment_root=experiment_root, batch_key="DH-PILOT-03-R", final_raw_dir=final_raw, final_summary=final_summary) as writer:
        committed = _committed_f_hashes(experiment_root)
        pairs = {slot: _load_f_pair(experiment_root, slot, committed, generator_hash) for slot in range(len(F_MASTERS))}
        counts = {"PASS": 0, "FAIL": 0, "INCONCLUSIVE": 0, "NOT ENTERED": 0}
        entered_by_family: dict[str, int] = {}
        for slot in range(len(F_MASTERS)):
            visible, hidden, source_binding = pairs[slot]
            for tape_index, master in enumerate(R_MASTERS):
                for physical_block in PHYSICAL_BLOCKS:
                    for competition_block in COMPETITION_BLOCKS:
                        conditions = r_random_conditions(slot, tape_index, master, physical_block, competition_block)
                        certificates = r_random_condition_certificates(slot, tape_index, master, physical_block, competition_block)
                        for arm, full_arm in R_ARMS.items():
                            run_id = f"F{slot:02d}-R{tape_index:02d}-{physical_block}-{competition_block}-{arm}"
                            gate = str(full_arm["gate"])
                            eligibility = str(visible.get("eligibility", "NONE"))
                            if eligibility_allows(eligibility, gate):
                                log = run_confirmation(
                                    run_id=run_id,
                                    slot=slot,
                                    tape=master,
                                    tape_index=tape_index,
                                    physical_block=physical_block,
                                    competition_block=competition_block,
                                    arm=arm,
                                    arm_config=project_simulation_arm(full_arm),
                                    visible_f_log=visible,
                                    hidden_f_log=hidden,
                                    conditions=conditions,
                                    generator_config=generator,
                                    condition_certificates=certificates,
                                )
                                log["family"] = full_arm["family"]
                            else:
                                log = not_entered_r_log(
                                    run_id=run_id,
                                    slot=slot,
                                    tape=master,
                                    tape_index=tape_index,
                                    physical_block=physical_block,
                                    competition_block=competition_block,
                                    arm=arm,
                                    family=str(full_arm["family"]),
                                    gate=gate,
                                    eligibility=eligibility,
                                    conditions=conditions,
                                    generator_input_hash=generator_hash,
                                    condition_certificates=certificates,
                                    source_arm=str(full_arm.get("source_arm", "VIS")),
                                )
                            if log["status"] != "NOT_ENTERED":
                                log["posthoc_overlay"] = build_posthoc_overlay(str(full_arm.get("overlay", "off")), log)
                                entered_by_family[log["family"]] = entered_by_family.get(log["family"], 0) + 1
                            log["source_f_binding"] = source_binding
                            writer.write_record(run_id, log)
                            counts[log["verdict"]] += 1
        summary = {
            "schema_version": 2,
            "batch": "DH-PILOT-03-R",
            "protocol_batch": BATCH_ID,
            "superset_logs": len(writer.hashes),
            "verdict_counts_before_pair_audit": counts,
            "entered_by_family": entered_by_family,
            "gating_rule": "complete static superset; absent frozen prerequisite is NOT_ENTERED; no cross-physical-or-competition-block pair",
        }
        writer.commit(summary)
    return summary


def run_e4_batch(
    *,
    manifest: Mapping[str, Any],
    negative_manifest: Mapping[str, Any],
    experiment_root: Path,
) -> dict[str, Any]:
    validate_main_manifest(manifest)
    validate_negative_manifest(manifest, negative_manifest)
    _committed_f_hashes(experiment_root)
    _committed_r_hashes(experiment_root)
    final_raw = experiment_root / "raw/E4-NEGATIVE-GATES"
    final_summary = experiment_root / "results/E4-NEGATIVE-GATES-run.json"
    with _streaming_batch(experiment_root=experiment_root, batch_key="DH-PILOT-03-E4", final_raw_dir=final_raw, final_summary=final_summary) as writer:
        counts = {"PASS": 0, "FAIL": 0}
        rejection_codes: dict[str, Any] = {}
        for run_id in NEGATIVE_GATES:
            log = run_injection(run_id)
            writer.write_record(run_id, log)
            counts[log["verdict"]] += 1
            rejection_codes[run_id] = (log.get("caught_violation") or log.get("observed_rejection") or {}).get("code")
        summary = {
            "schema_version": 2,
            "batch": "DH-PILOT-03-E4",
            "protocol_batch": BATCH_ID,
            "logs": len(writer.hashes),
            "verdict_counts": counts,
            "rejection_codes": rejection_codes,
        }
        writer.commit(summary)
    return summary
