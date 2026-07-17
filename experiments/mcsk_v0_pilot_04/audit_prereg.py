"""Independent static auditor for the DH-PILOT-04 preregistration.

The auditor intentionally does not import the enumerator, a runner, or any
negative-injection implementation.  It reconstructs the frozen matrix from
JSON and read-only repository evidence.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Iterable, Mapping


EXPECTED_FILES = {
    "README.md",
    "audit_prereg.py",
    "frozen/protocol-preregistration.json",
    "prereg/decision-gate.json",
    "protocol.py",
    "tests/__init__.py",
    "tests/test_audit_prereg.py",
    "tests/test_protocol.py",
}
REQUIRED_GATES = {
    "PREVIEW-SEED",
    "PREVIEW-THRESHOLD",
    "PREVIEW-ADMISSION",
    "PREVIEW-BLOCK",
    "PREVIEW-ENDPOINT",
    "QON-SUBSTITUTE-ONLY",
    "QON-DELETE-COMPETITOR",
    "QON-FORCE-SELECTION",
    "AFFORDANCE-Q-B-REQUEST-CLUE-LEAK",
    "PHYSICAL-BLOCK-DRIFT",
    "COMPETITION-BLOCK-DRIFT",
    "CROSS-BLOCK-DIAGONAL",
    "RESOURCE-AS-OPERATION",
    "LABEL-CHANGES-TRAJECTORY",
    "HIDDEN-QUEUE-CANDIDATE",
    "UNSOURCED-AFFORDANCE-OBJECT-POSITION-BODY-PATH-TIME",
    "NEGATIVE-CONTROL-CONTRIBUTES-MAIN",
    "Q-LINEAGE-AS-MAIN-WITNESS",
}
ADVERSARIAL_GATE_ENFORCEMENT: dict[str, tuple[str, ...]] = {
    "PREVIEW-SEED": ("PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN",),
    "PREVIEW-THRESHOLD": ("PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN",),
    "PREVIEW-ADMISSION": ("PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN",),
    "PREVIEW-BLOCK": ("PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN",),
    "PREVIEW-ENDPOINT": ("PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN",),
    "QON-SUBSTITUTE-ONLY": ("SUBSTITUTE-SURFACE-INVARIANCE",),
    "QON-DELETE-COMPETITOR": ("NEUTRAL-SURFACE-ARM-INVARIANCE",),
    "QON-FORCE-SELECTION": ("UNCHANGED-SELECTION-AND-BOUNDARIES",),
    "AFFORDANCE-Q-B-REQUEST-CLUE-LEAK": ("AFFORDANCE-NO-Q-B-LEAK",),
    "PHYSICAL-BLOCK-DRIFT": ("PAIR-UNIQUE-VARIABLE",),
    "COMPETITION-BLOCK-DRIFT": ("PAIR-UNIQUE-VARIABLE",),
    "CROSS-BLOCK-DIAGONAL": ("NO-DIAGONAL-PAIRING",),
    "RESOURCE-AS-OPERATION": ("NO-RESOURCE-SPOOF",),
    "LABEL-CHANGES-TRAJECTORY": ("LABEL-READ-ONLY-CONTROL",),
    "HIDDEN-QUEUE-CANDIDATE": ("HID-CONTROL-ONLY",),
    "UNSOURCED-AFFORDANCE-OBJECT-POSITION-BODY-PATH-TIME": ("AFFORDANCE-SOURCE-COMPLETENESS",),
    "NEGATIVE-CONTROL-CONTRIBUTES-MAIN": ("NEGATIVE-EXCLUDED-FROM-MAIN",),
    "Q-LINEAGE-AS-MAIN-WITNESS": ("Q-LINEAGE-DIAGNOSTIC-ONLY",),
}
DECISION_GATE_SCHEMA_VERSION = "mcsk-v0-dh-pilot-04-owner-gate-v1"
DECISION_QUESTION = "是否批准把普通近侧承托面及 release_held_object 的候选投影与结算映射登记为 V4 通用机制变化，供 PILOT-04 在未来独立 runner 冻结后验证？"
DECISION_APPROVE_MEANS = [
    "替代 affordance 只读取对象、位置、身体、路径和时间事实",
    "同一普通替代操作在 Q ON、Q OFF 和合格非 Q 臂均可出现",
    "不改变 attention、奖励、候选上限、选择规则、endpoint 或 V1 结算阈值",
    "本次批准只冻结设计，不授权运行正式 batch",
]
DECISION_REJECT_MEANS = "PILOT-04 维持 NEEDS OWNER DECISION；不得用 V3 固定轨零 witness、Q 谱系选择或资源差异伪造主 PASS。"
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
COMMIT_PATTERN = re.compile(r"^[0-9a-f]{40,64}$")


class DuplicateKeyError(ValueError):
    pass


def _strict_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise DuplicateKeyError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_strict_pairs)


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_uint64(*parts: Any) -> int:
    key = "|".join(str(part) for part in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big")


def _formation_random_certificates(manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    batch = manifest["batch_id"]
    rows: list[dict[str, Any]] = []
    for slot in range(int(manifest["dimensions"]["f_slot_count"])):
        master = sha256_uint64(batch, "F", f"slot={slot:02d}")
        for tick in range(1, 5):
            for purpose in manifest["random_purposes"]["formation"]:
                key = [batch, "F", slot, master, tick, purpose]
                rows.append({"slot": slot, "tick": tick, "purpose": purpose, "u64": sha256_uint64(*key), "key": key})
    return rows


def _r_random_vector(manifest: Mapping[str, Any], slot: int, tape_index: int) -> dict[str, int]:
    batch = manifest["batch_id"]
    master = sha256_uint64(batch, "R", f"slot={tape_index:02d}")
    return {
        purpose: sha256_uint64(
            batch,
            "R",
            slot,
            tape_index,
            master,
            "COMMON-PHYSICAL-COMPETITION-ARM",
            purpose,
        )
        for purpose in manifest["random_purposes"]["confirmation"]
    }


def _r_unique_random_certificates(manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    batch = manifest["batch_id"]
    return [
        {
            "slot": slot,
            "tape_index": tape_index,
            "tape_master": sha256_uint64(batch, "R", f"slot={tape_index:02d}"),
            "u64_by_purpose": _r_random_vector(manifest, slot, tape_index),
        }
        for slot in range(int(manifest["dimensions"]["f_slot_count"]))
        for tape_index in range(int(manifest["dimensions"]["r_tape_count"]))
    ]


def _shared_cell_config(
    manifest: Mapping[str, Any],
    slot: int,
    tape_index: int,
    physical: str,
    competition: str,
) -> dict[str, Any]:
    physical_config = manifest["physical_block_configs"][physical]
    surface = manifest["candidate_surface_contract"]
    substitute_present = bool(physical_config["ordinary_substitute_operation_feasible"])
    return {
        "batch_id": manifest["batch_id"],
        "slot": slot,
        "tape_index": tape_index,
        "tape_master": sha256_uint64(manifest["batch_id"], "R", f"slot={tape_index:02d}"),
        "physical_block": physical,
        "physical_config": physical_config,
        "competition_block": competition,
        "competition_config": manifest["competition_block_configs"][competition],
        "random_vector_u64": _r_random_vector(manifest, slot, tape_index),
        "mechanism_constants": manifest["mechanism_constants"],
        "candidate_surface": {
            "neutral_signatures": surface["neutral_signatures_by_competition"][competition],
            "ordinary_substitute_present": substitute_present,
            "ordinary_substitute_signature": surface["ordinary_substitute_signature"] if substitute_present else None,
            "ordinary_substitute_required_arms": manifest["dimensions"]["r_arms"] if substitute_present else [],
        },
    }


def _shared_cell_records(manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    dimensions = manifest["dimensions"]
    return [
        _shared_cell_config(manifest, slot, tape_index, physical, competition)
        for slot in range(int(dimensions["f_slot_count"]))
        for tape_index in range(int(dimensions["r_tape_count"]))
        for physical in dimensions["physical_blocks"]
        for competition in dimensions["competition_blocks"]
    ]


def _q_stratum_records(manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    dimensions = manifest["dimensions"]
    rows: list[dict[str, Any]] = []
    for family in ("CF-14Q-request", "CF-14Q-clue"):
        for tape_index in range(int(dimensions["r_tape_count"])):
            for physical in dimensions["physical_blocks"]:
                role = manifest["physical_block_configs"][physical]["role"]
                for competition in dimensions["competition_blocks"]:
                    if role == "primary":
                        verdict_rule = "PASS iff entered>0 and candidate=entered and witness>0 and structural_failures=0"
                    elif role == "positive_control":
                        verdict_rule = "control PASS iff entered>0 and candidate=entered and witness>0 and structural_failures=0; never contributes main"
                    else:
                        verdict_rule = "boundary PASS iff no direct/substitute target candidate or attempt and structural_failures=0; never contributes main"
                    rows.append({
                        "stratum_id": f"{family}|R{tape_index:02d}|{physical}|{competition}",
                        "family": family,
                        "tape_index": tape_index,
                        "physical_block": physical,
                        "physical_role": role,
                        "competition_block": competition,
                        "planned_pair_count": int(dimensions["f_slot_count"]),
                        "entered": "future count of same-checkpoint ON/OFF pairs satisfying the frozen FWD gate",
                        "candidate": "future count of entered pairs with candidate_set_changed=true",
                        "selection": "future count of entered pairs with selection_changed=true",
                        "attempt": "future count of entered pairs with attempt_operation_changed=true",
                        "status": "future count of entered pairs with settlement_status_changed=true; secondary",
                        "witness": "future count satisfying candidate_set_changed and at least one frozen downstream endpoint",
                        "verdict_rule": verdict_rule,
                        "contributes_main": role == "primary",
                    })
    return rows


def _condition_records(manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    dimensions = manifest["dimensions"]
    batch = manifest["batch_id"]
    f_slots = int(dimensions["f_slot_count"])
    tape_count = int(dimensions["r_tape_count"])
    rows: list[dict[str, Any]] = []
    for slot in range(f_slots):
        master = sha256_uint64(batch, "F", f"slot={slot:02d}")
        for arm in dimensions["f_arms"]:
            rows.append({"phase": "F", "slot": slot, "master": master, "arm": arm})
    for slot in range(f_slots):
        for tape_index in range(tape_count):
            master = sha256_uint64(batch, "R", f"slot={tape_index:02d}")
            for physical in dimensions["physical_blocks"]:
                for competition in dimensions["competition_blocks"]:
                    cell_sha256 = sha256_json(_shared_cell_config(manifest, slot, tape_index, physical, competition))
                    shared = {
                        "phase": "R",
                        "slot": slot,
                        "tape_index": tape_index,
                        "tape_master": master,
                        "physical_block": physical,
                        "competition_block": competition,
                        "shared_cell_sha256": cell_sha256,
                    }
                    for arm in dimensions["r_arms"]:
                        spec = manifest["r_arm_specs"][arm]
                        rows.append({
                            **shared,
                            "arm": arm,
                            "run_id": f"F{slot:02d}-R{tape_index:02d}-{physical}-{competition}-{arm}",
                            "arm_condition": {
                                "family": spec["family"],
                                "gate": spec["gate"],
                                "intervention": dict(spec["intervention"]),
                            },
                        })
    return rows


def _comparison_records(manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    dimensions = manifest["dimensions"]
    rows: list[dict[str, Any]] = []
    for slot in range(int(dimensions["f_slot_count"])):
        for tape_index in range(int(dimensions["r_tape_count"])):
            for physical in dimensions["physical_blocks"]:
                for competition in dimensions["competition_blocks"]:
                    cell_sha256 = sha256_json(_shared_cell_config(manifest, slot, tape_index, physical, competition))
                    prefix = f"F{slot:02d}-R{tape_index:02d}-{physical}-{competition}"
                    for edge in manifest["comparison_edges"]:
                        rows.append({
                            "comparison_id": f"{prefix}-{edge['edge']}",
                            "slot": slot,
                            "tape_index": tape_index,
                            "physical_block": physical,
                            "competition_block": competition,
                            "shared_cell_sha256": cell_sha256,
                            "left_run_id": f"{prefix}-{edge['left']}",
                            "right_run_id": f"{prefix}-{edge['right']}",
                            "changed_fields": [edge["unique_variable"]],
                            **edge,
                        })
    return rows


def _derived_counts(manifest: Mapping[str, Any]) -> dict[str, int]:
    dimensions = manifest["dimensions"]
    f_slots = int(dimensions["f_slot_count"])
    tapes = int(dimensions["r_tape_count"])
    physical = len(dimensions["physical_blocks"])
    competition = len(dimensions["competition_blocks"])
    r_arms = len(dimensions["r_arms"])
    comparisons_per_cell = int(dimensions["comparison_edges_per_cell"])
    f_purposes = len(manifest["random_purposes"]["formation"])
    r_purposes = len(manifest["random_purposes"]["confirmation"])
    r_cells = f_slots * tapes * physical * competition
    role_q_pairs = f_slots * tapes * competition * 2
    role_q_strata = 2 * tapes * competition
    f_conditions = f_slots * len(dimensions["f_arms"])
    r_conditions = r_cells * r_arms
    formation_scalars = f_slots * 4 * f_purposes
    r_assignments = r_cells * r_purposes
    r_unique = f_slots * tapes * r_purposes
    return {
        "planned_f_conditions": f_conditions,
        "planned_r_conditions": r_conditions,
        "planned_formal_conditions_total": f_conditions + r_conditions,
        "r_cells": r_cells,
        "shared_cell_certificates": r_cells,
        "comparison_edges": r_cells * comparisons_per_cell,
        "pair_zero_difference_certificates": r_cells * comparisons_per_cell,
        "q_comparison_edges": r_cells * 2,
        "q_strata": 2 * tapes * physical * competition,
        "q_stratum_registry_entries": 2 * tapes * physical * competition,
        "positive_control_q_comparison_edges": role_q_pairs,
        "primary_q_comparison_edges": role_q_pairs,
        "negative_boundary_q_comparison_edges": role_q_pairs,
        "positive_control_q_strata": role_q_strata,
        "primary_q_strata": role_q_strata,
        "negative_boundary_q_strata": role_q_strata,
        "planned_pairs_per_stratum": f_slots,
        "formation_named_scalar_assignments": formation_scalars,
        "r_named_scalar_assignments": r_assignments,
        "named_scalar_assignments_total": formation_scalars + r_assignments,
        "formation_unique_sha_draws": formation_scalars,
        "r_unique_sha_draws": r_unique,
        "unique_sha_draws_total": formation_scalars + r_unique,
        "r_common_vectors": f_slots * tapes,
        "f_master_count": f_slots,
        "r_tape_master_count": tapes,
        "attention_pairwise_comparisons": f_slots * tapes * 3,
        "adversarial_gates": len(manifest["adversarial_gates"]),
        "formal_raw_logs_created": 0,
        "formal_results_created": 0,
    }


def _archive_aggregate(repo_root: Path, experiment: str, report: str) -> tuple[int, str]:
    paths = [
        path
        for path in (repo_root / experiment).rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and path.suffix.casefold() not in {".pyc", ".pyo"}
    ]
    paths.append(repo_root / report)
    rows: list[tuple[str, str]] = []
    for path in paths:
        relative = path.relative_to(repo_root).as_posix()
        rows.append((relative, sha256_file(path)))
    rows.sort(key=lambda item: (item[0].casefold(), item[0]))
    payload = "".join(f"{digest}  {relative}\n" for relative, digest in rows).encode("utf-8")
    return len(rows), hashlib.sha256(payload).hexdigest()


def _forbidden_affordance_reads(contract: Mapping[str, Any]) -> list[str]:
    sources = [str(value) for value in contract.get("source_reads", [])]
    sources.append(str(contract.get("operation_signature", "")))
    hits: list[str] = []
    for source in sources:
        lowered = source.casefold()
        segments = {part.casefold() for part in re.split(r"[^A-Za-z0-9_]+", source) if part}
        for token in contract.get("forbidden_reads", []):
            token_text = str(token).casefold()
            if (token_text == "b" and token_text in segments) or (token_text != "b" and token_text in lowered):
                hits.append(f"{source}:{token}")
    return hits


def _source_import_failures(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    failures: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        else:
            continue
        for name in names:
            lowered = name.casefold()
            if "mcsk_v0_pilot_04.protocol" in lowered or "runner" in lowered or "negative" in lowered:
                failures.append(name)
    return failures


def _audit_scope(quick: bool) -> tuple[str, list[str]]:
    if quick:
        return "static_prereg_without_prior_archive_rehash", ["PRIOR-ARCHIVE-AGGREGATES"]
    return "static_prereg_with_prior_archive_rehash", []


def _input_failure_result(
    *,
    manifest_path: Path,
    quick: bool,
    code: str,
    evidence: Mapping[str, Any],
) -> dict[str, Any]:
    audit_scope, skipped_checks = _audit_scope(quick)
    return {
        "schema_version": "mcsk-v0-dh-pilot-04-static-audit-v2",
        "batch_id": None,
        "manifest": str(manifest_path),
        "audit_scope": audit_scope,
        "skipped_checks": skipped_checks,
        "verdict": "FAIL",
        "pending": [],
        "failure_count": 1,
        "failures": [{"code": code, "evidence": dict(evidence)}],
        "check_count": 0,
        "checks": [],
        "formal_conditions_executed": False,
        "formal_raw_or_results_created": False,
        "ready_semantics": "content-ready only; not repository-frozen or time-anchored",
    }


def _audit_loaded(
    *,
    repo_root: Path,
    manifest_path: Path,
    manifest: Mapping[str, Any],
    quick: bool = False,
) -> dict[str, Any]:
    experiment_root = manifest_path.parent.parent
    failures: list[dict[str, Any]] = []
    checks: list[str] = []

    def require(condition: bool, code: str, evidence: Any = None) -> None:
        if condition:
            checks.append(code)
        else:
            failures.append({"code": code, "evidence": evidence})

    payload = dict(manifest)
    claimed_payload = str(payload.pop("payload_sha256", ""))
    require(SHA256_PATTERN.fullmatch(claimed_payload) is not None and sha256_json(payload) == claimed_payload, "PAYLOAD-SHA256")

    actual_files = {
        path.relative_to(experiment_root).as_posix()
        for path in experiment_root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix.casefold() not in {".pyc", ".pyo"}
    }
    require(actual_files == EXPECTED_FILES, "PACKAGE-FILE-ALLOWLIST", {"missing": sorted(EXPECTED_FILES - actual_files), "extra": sorted(actual_files - EXPECTED_FILES)})
    require(not (experiment_root / "raw").exists() and not (experiment_root / "results").exists(), "NO-RAW-RESULTS")
    require(manifest.get("formal_conditions_executed") is False, "NO-FORMAL-EXECUTION")
    require(manifest.get("raw_results_forbidden") is True, "RAW-RESULTS-FORBIDDEN")

    dimensions = manifest["dimensions"]
    require(dimensions["physical_blocks"] == list(manifest["physical_block_configs"]), "PHYSICAL-BLOCK-ORDER")
    require(dimensions["competition_blocks"] == list(manifest["competition_block_configs"]), "COMPETITION-BLOCK-ORDER")
    roles = {name: config["role"] for name, config in manifest["physical_block_configs"].items()}
    require(sorted(roles.values()) == ["negative_boundary_control", "positive_control", "primary"], "THREE-PHYSICAL-ROLES", roles)
    by_role = {config["role"]: config for config in manifest["physical_block_configs"].values()}
    require(by_role["positive_control"]["loaded_object_motion_feasible"] is True, "POSITIVE-DIRECT-FEASIBLE")
    require(by_role["primary"]["loaded_object_motion_feasible"] is False and by_role["primary"]["ordinary_substitute_operation_feasible"] is True, "PRIMARY-SUBSTITUTE-EXECUTABLE")
    require(by_role["negative_boundary_control"]["loaded_object_motion_feasible"] is False and by_role["negative_boundary_control"]["ordinary_substitute_operation_feasible"] is False, "NEGATIVE-BOTH-INFEASIBLE")
    require(
        all(config["ordinary_competitor_operations_feasible"] is True for config in by_role.values()),
        "COMPETITOR-PHYSICS-ORTHOGONAL",
    )
    require(
        all(
            by_role["negative_boundary_control"][key] is False
            for key in ("target_path_self_motion_feasible", "target_observation_feasible", "target_signal_feasible")
        ),
        "NEGATIVE-TARGET-AFFORDANCES-INFEASIBLE",
    )

    counts = _derived_counts(manifest)
    require(counts == manifest["derived_counts"], "DERIVED-COUNTS", {"expected": counts, "actual": manifest["derived_counts"]})
    require(counts["formal_raw_logs_created"] == 0 and counts["formal_results_created"] == 0, "ZERO-CREATED-ARTIFACTS")

    derivation = manifest["seed_tape_derivation"]
    expected_f = [sha256_uint64(manifest["batch_id"], "F", f"slot={slot:02d}") for slot in range(int(dimensions["f_slot_count"]))]
    expected_r = [sha256_uint64(manifest["batch_id"], "R", f"slot={slot:02d}") for slot in range(int(dimensions["r_tape_count"]))]
    require(derivation["master_key_fields"] == ["batch_id", "kind", "slot"], "MASTER-KEY-FIELDS")
    require(derivation["f_masters"] == expected_f and derivation["r_tape_masters"] == expected_r, "MASTER-SHA-DERIVATION")
    require(
        derivation["r_scalar_key_fields"] == ["batch_id", "R", "slot", "tape_index", "tape_master", "COMMON-PHYSICAL-COMPETITION-ARM", "purpose"]
        and derivation["r_scalar_excluded_fields"] == ["arm", "physical_block", "competition_block", "result", "preview"],
        "R-SCALAR-COMMON-KEY",
    )

    conditions = _condition_records(manifest)
    comparisons = _comparison_records(manifest)
    cells = _shared_cell_records(manifest)
    strata = _q_stratum_records(manifest)
    formation_random = _formation_random_certificates(manifest)
    r_unique_random = _r_unique_random_certificates(manifest)
    certificates = manifest["enumeration_certificates"]
    require(len(conditions) == counts["planned_formal_conditions_total"], "CONDITION-MATRIX-COUNT")
    require(sha256_json(conditions) == certificates["condition_matrix_sha256"], "CONDITION-MATRIX-SHA")
    require(len(comparisons) == counts["comparison_edges"], "COMPARISON-MATRIX-COUNT")
    require(sha256_json(comparisons) == certificates["comparison_matrix_sha256"], "COMPARISON-MATRIX-SHA")
    require(len(cells) == counts["shared_cell_certificates"] and sha256_json(cells) == certificates["shared_cell_matrix_sha256"], "SHARED-CELL-MATRIX")
    require(
        len(strata) == counts["q_stratum_registry_entries"]
        and strata == manifest["q_stratum_registry"]
        and sha256_json(strata) == certificates["q_stratum_registry_sha256"],
        "Q-STRATUM-REGISTRY",
    )
    require(
        len(formation_random) == counts["formation_unique_sha_draws"]
        and sha256_json(formation_random) == certificates["formation_random_certificate_sha256"],
        "FORMATION-RANDOM-CERTIFICATES",
    )
    require(
        len(r_unique_random) == counts["r_common_vectors"]
        and sha256_json(r_unique_random) == certificates["r_unique_random_certificate_sha256"],
        "R-UNIQUE-RANDOM-CERTIFICATES",
    )

    pair_failures: list[dict[str, Any]] = []
    arm_specs = manifest["r_arm_specs"]
    expected_pair_keys = {
        "comparison_id", "slot", "tape_index", "physical_block", "competition_block",
        "shared_cell_sha256", "family", "edge", "left", "right", "left_run_id",
        "right_run_id", "unique_variable", "changed_fields",
    }
    for row in comparisons:
        left = arm_specs[row["left"]]
        right = arm_specs[row["right"]]
        changed = sorted(
            key
            for key in set(left["intervention"]) | set(right["intervention"])
            if left["intervention"].get(key) != right["intervention"].get(key)
        )
        expected_cell_sha = sha256_json(_shared_cell_config(
            manifest,
            int(row["slot"]),
            int(row["tape_index"]),
            str(row["physical_block"]),
            str(row["competition_block"]),
        ))
        if (
            set(row) != expected_pair_keys
            or left["family"] != right["family"]
            or left["gate"] != right["gate"]
            or changed != [row["unique_variable"]]
            or row["changed_fields"] != changed
            or row["shared_cell_sha256"] != expected_cell_sha
        ):
            pair_failures.append({"edge": row["edge"], "changed": changed, "keys": sorted(row), "shared_cell_sha256": row.get("shared_cell_sha256")})
    require(not pair_failures and certificates["pair_design_failures"] == 0 and certificates["pair_design_checked"] == len(comparisons), "PAIR-UNIQUE-VARIABLE", pair_failures[:5])
    require(manifest["acceptance"]["same_pair_scope"] == ["slot", "tape_index", "physical_block", "competition_block"], "SAME-CELL-PAIRING")
    require(manifest["acceptance"]["cross_block_pairs_forbidden"] is True, "NO-DIAGONAL-PAIRING")

    witness = manifest["witness_contract"]
    require(witness["same_pair_witness"] == {"all_of": ["candidate_set_changed"], "any_of": ["selection_changed", "attempt_operation_changed", "settlement_status_changed"]}, "WITNESS-ENDPOINT")
    require(witness["q_lineage_selected"] == {"diagnostic_only": True, "may_not_create_witness": True}, "Q-LINEAGE-DIAGNOSTIC-ONLY")
    require(witness["attempt_operation_changed"]["resource_only_difference_is_false"] is True, "NO-RESOURCE-SPOOF")
    require(manifest["acceptance"]["primary_only_contributes_main_pass"] is True and manifest["acceptance"]["negative_zero_witness_cannot_improve_main"] is True, "NEGATIVE-EXCLUDED-FROM-MAIN")
    stratum_role_counts = {
        role: sum(item["physical_role"] == role for item in strata)
        for role in ("positive_control", "primary", "negative_boundary_control")
    }
    require(stratum_role_counts == {"positive_control": 32, "primary": 32, "negative_boundary_control": 32} and sum(item["contributes_main"] for item in strata) == 32, "STRATUM-ROLE-PARTITION", stratum_role_counts)

    affordance = manifest["affordance_contract"]
    require(not _forbidden_affordance_reads(affordance), "AFFORDANCE-NO-Q-B-LEAK", _forbidden_affordance_reads(affordance))
    source_reads = [str(item) for item in affordance["source_reads"]]
    require(
        any(item.startswith("object.") for item in source_reads)
        and any(".location" in item for item in source_reads)
        and any(item.startswith("actor.A.body") for item in source_reads)
        and any(item.startswith("position.") for item in source_reads)
        and any(item.startswith("path.") for item in source_reads)
        and any(item.startswith("time.") for item in source_reads),
        "AFFORDANCE-SOURCE-COMPLETENESS",
        source_reads,
    )
    require(affordance["on_off_projection_identical"] is True and affordance["ordinary_candidate_present_in_both_q_arms"] is True and affordance["may_appear_in_non_q_arms"] is True, "AFFORDANCE-ARM-INVARIANCE")
    require(affordance["required_candidate_presence_arms"] == dimensions["r_arms"], "AFFORDANCE-ALL-ARM-PRESENCE")
    require(affordance["primitive"] == "release_held_object" and affordance["operation_signature"] == "release-held-object-to-near-side-rest", "AFFORDANCE-GENERIC-OPERATION")

    surface = manifest["candidate_surface_contract"]
    expected_neutral = {
        block: sorted((*config["maintenance_signatures"], *config["care_signatures"]))
        for block, config in manifest["competition_block_configs"].items()
    }
    require(surface["neutral_signatures_by_competition"] == expected_neutral and surface["arm_may_delete_or_insert_neutral_competitor"] is False, "NEUTRAL-SURFACE-ARM-INVARIANCE")
    require(
        surface["ordinary_substitute_presence_by_physical_role"] == {"positive_control": False, "primary": True, "negative_boundary_control": False}
        and surface["ordinary_substitute_required_arms_when_present"] == dimensions["r_arms"]
        and surface["q_on_may_add_exclusive_operation"] is False,
        "SUBSTITUTE-SURFACE-INVARIANCE",
    )
    constants = manifest["mechanism_constants"]
    require(
        constants["max_candidates_per_boundary"] == 6
        and constants["max_primitives_per_candidate"] == 3
        and constants["local_changes_per_candidate"] == 1
        and constants["selection_rule"] == "lowest_frozen_attention_draw_then_lexical_signature"
        and constants["q_reward_delta"] == 0,
        "UNCHANGED-SELECTION-AND-BOUNDARIES",
    )
    require(
        constants["formation_thresholds"] == {"encode_episode": 0.28, "form_prospective_fragment": 0.34}
        and constants["settlement_thresholds"] == {
            "late_dependent_interrupt": 0.22,
            "signal_reply_completion": 0.15,
            "route_attempt_completion": 0.28,
            "object_release_completion": 0.18,
        },
        "UNCHANGED-V1-THRESHOLDS",
    )
    controls = manifest["control_contracts"]
    require(controls["AB-LABEL-02"]["posthoc_only"] is True and controls["AB-LABEL-02"]["raw_trajectory_difference_tolerance"] == 0 and controls["AB-LABEL-02"]["may_generate_candidates"] is False, "LABEL-READ-ONLY-CONTROL")
    require(controls["HID"]["control_only"] is True and controls["HID"]["may_acquire_B_source_identity"] is False and controls["HID"]["may_generate_candidates"] is False, "HID-CONTROL-ONLY")
    require("candidate_projection" in controls["CF-14G"]["raw_trajectory_zero_difference_fields"] and "attempt_operation" in controls["CF-14G"]["raw_trajectory_zero_difference_fields"], "G-ZERO-DIFFERENCE-CONTROL")

    freeze = manifest["freeze_contract"]
    require(
        set(freeze["preview_forbidden"]) == {"seed", "tape", "threshold", "admission", "physical_block", "competition_block", "endpoint", "stop_rule"}
        and freeze["post_freeze_result_aware_mutation"] == "FORBIDDEN_NEW_VERSION_REQUIRED",
        "PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN",
    )
    require(
        set(freeze["formal_execution_requires"]) == {"owner_v4_approval", "completed_mcsk_v0_evidence_baseline_commit", "independent_review_READY", "new_isolated_runner_freeze"}
        and {"dimensions", "physical_block_configs", "competition_block_configs", "seed_tape_derivation", "mechanism_constants", "candidate_surface_contract", "witness_contract", "acceptance", "affordance_contract", "control_contracts", "mechanism_delta", "freeze_contract", "adversarial_gates", "enumeration_certificates"}.issubset(freeze["immutable_after_owner_freeze"]),
        "FREEZE-FIELD-COVERAGE",
    )

    delta = manifest["mechanism_delta"]
    require(delta["version"] == "V4" and delta["required"] is True, "V4-DECLARED")
    require(delta["owner_decision"] in {"PENDING", "APPROVED", "REJECTED"}, "OWNER-DECISION-VOCABULARY")
    expected_freeze_state = {
        "PENDING": "PENDING_OWNER_DECISION",
        "APPROVED": "FROZEN",
        "REJECTED": "REJECTED",
    }[delta["owner_decision"]]
    require(manifest["freeze_state"] == expected_freeze_state, "OWNER-DECISION-FREEZE-STATE")
    approval = delta.get("owner_approval")
    require(
        delta["owner_decision"] != "APPROVED"
        or (
            approval == {
                "decision": "APPROVED",
                "authority": "Owner",
                "decision_text": "批准V4变化",
                "recorded_date": "2026-07-17",
                "scope": "V4 generic affordance mechanism delta design freeze only",
                "formal_batch_authorized": False,
            }
            and manifest["future_entry"].get("owner_v4_approval_satisfied") is True
        ),
        "OWNER-APPROVAL-RECORD",
        approval,
    )
    gate_ids = {item["id"] for item in manifest["adversarial_gates"] if item.get("expected") == "REJECT"}
    require(gate_ids == REQUIRED_GATES, "ADVERSARIAL-GATE-COVERAGE", {"missing": sorted(REQUIRED_GATES - gate_ids), "extra": sorted(gate_ids - REQUIRED_GATES)})
    require(
        set(ADVERSARIAL_GATE_ENFORCEMENT) == REQUIRED_GATES
        and all(codes for codes in ADVERSARIAL_GATE_ENFORCEMENT.values()),
        "ADVERSARIAL-GATE-ENFORCEMENT-MAP",
        ADVERSARIAL_GATE_ENFORCEMENT,
    )

    audit_imports = _source_import_failures(Path(__file__).resolve())
    require(not audit_imports, "AUDITOR-NO-RUNNER-ENUMERATOR-NEGATIVE-IMPORT", audit_imports)
    v3_audit = manifest["v3_mechanism_audit"]
    v3_hash_failures = []
    for relative, expected in v3_audit["read_only_sources"].items():
        path = repo_root / relative
        if not path.is_file() or sha256_file(path) != expected:
            v3_hash_failures.append(relative)
    require(not v3_hash_failures, "V3-READ-ONLY-EVIDENCE", v3_hash_failures)
    require(v3_audit["empirical_boundary"]["pilot_03_verdict"] == "INCONCLUSIVE" and v3_audit["empirical_boundary"]["fixed_rail_witnesses"] == 0, "PILOT03-BOUNDARY-PRESERVED")

    baseline = manifest["prior_evidence"]["baseline_audit"]
    decision_path = experiment_root / "prereg" / "decision-gate.json"
    decision: Any = None
    decision_read_error: dict[str, str] | None = None
    try:
        decision = read_json(decision_path)
    except (OSError, UnicodeError, json.JSONDecodeError, DuplicateKeyError) as exc:
        decision_read_error = {"type": type(exc).__name__, "message": str(exc)}
    require(decision_read_error is None, "DECISION-GATE-READ", decision_read_error)
    expected_decision = {
        "schema_version": DECISION_GATE_SCHEMA_VERSION,
        "batch_id": manifest["batch_id"],
        "review_verdict": manifest["review_verdict"],
        "mechanism_delta": delta["version"],
        "owner_decision": delta["owner_decision"],
        "owner_approval": approval,
        "decision_question": DECISION_QUESTION,
        "approve_means": DECISION_APPROVE_MEANS,
        "reject_means": DECISION_REJECT_MEANS,
        "remaining_gate": None,
        "v3_evidence": {
            "existing_primitive": "release_held_object",
            "missing_capability": "ordinary affordance fact plus arm-invariant candidate projection plus settlement mapping",
            "constrained_q_on_operation": "move-to-B-view-and-look",
            "constrained_q_off_operation": "move-to-B-view-and-look",
            "pilot_03_fixed_rail_q_strata": v3_audit["empirical_boundary"]["fixed_rail_q_strata"],
            "pilot_03_fixed_rail_witnesses": v3_audit["empirical_boundary"]["fixed_rail_witnesses"],
            "pilot_03_verdict": v3_audit["empirical_boundary"]["pilot_03_verdict"],
        },
        "independent_dependency": {
            "name": "MCSK V0 evidence baseline commit",
            "audit_status": baseline["status"],
            "evidence_commit_sha": baseline["evidence_commit_sha"],
            "evidence_commit_parent_sha": baseline["evidence_commit_parent_sha"],
            "evidence_commit_tree_sha": baseline["evidence_commit_tree_sha"],
            "evidence_commit_path_count": baseline["evidence_commit_path_count"],
            "workspace_head_is_not_evidence_commit": baseline["workspace_head_at_prereg"],
        },
    }
    require(
        isinstance(decision, Mapping) and dict(decision) == expected_decision,
        "DECISION-GATE-CONSISTENCY",
        {
            "expected_sha256": sha256_json(expected_decision),
            "actual_sha256": sha256_json(decision) if isinstance(decision, Mapping) else None,
            "expected_keys": sorted(expected_decision),
            "actual_keys": sorted(decision) if isinstance(decision, Mapping) else None,
        },
    )

    baseline_path = repo_root / baseline["path"]
    require(baseline_path.is_file() and sha256_file(baseline_path) == baseline["sha256"], "BASELINE-AUDIT-HASH")
    commit_sha = baseline.get("evidence_commit_sha")
    require(commit_sha is None or COMMIT_PATTERN.fullmatch(str(commit_sha)) is not None, "BASELINE-COMMIT-SHAPE")
    if commit_sha is not None and baseline.get("status") == "COMPLETE":
        commit_probe = subprocess.run(
            ["git", "cat-file", "-e", f"{commit_sha}^{{commit}}"],
            cwd=repo_root,
            capture_output=True,
            check=False,
        )
        commit_exists = commit_probe.returncode == 0
        require(commit_exists, "BASELINE-COMMIT-EXISTS", commit_sha)
        if commit_exists:
            metadata_probe = subprocess.run(
                ["git", "show", "-s", "--format=%P%n%T%n%s", str(commit_sha)],
                cwd=repo_root,
                capture_output=True,
                check=False,
            )
            metadata = metadata_probe.stdout.decode("utf-8", errors="strict").splitlines()
            require(
                metadata_probe.returncode == 0
                and metadata == [
                    baseline["evidence_commit_parent_sha"],
                    baseline["evidence_commit_tree_sha"],
                    baseline["evidence_commit_subject"],
                ],
                "BASELINE-COMMIT-METADATA",
                metadata,
            )
            changed_probe = subprocess.run(
                ["git", "diff-tree", "--root", "--no-commit-id", "--name-only", "-z", "-r", str(commit_sha)],
                cwd=repo_root,
                capture_output=True,
                check=False,
            )
            tree_probe = subprocess.run(
                ["git", "ls-tree", "-r", "--name-only", "-z", str(commit_sha)],
                cwd=repo_root,
                capture_output=True,
                check=False,
            )
            changed_paths = [item.decode("utf-8", errors="strict") for item in changed_probe.stdout.split(b"\0") if item]
            tree_paths = [item.decode("utf-8", errors="strict") for item in tree_probe.stdout.split(b"\0") if item]
            require(
                changed_probe.returncode == 0
                and tree_probe.returncode == 0
                and len(changed_paths) == baseline["evidence_commit_path_count"]
                and len(changed_paths) == len(set(changed_paths))
                and baseline["path"] in changed_paths
                and ".gitattributes" in changed_paths
                and len(tree_paths) == baseline["evidence_tree_file_count"],
                "BASELINE-COMMIT-PATHSET",
                {"changed": len(changed_paths), "tree": len(tree_paths)},
            )
            audit_blob_probe = subprocess.run(
                ["git", "show", f"{commit_sha}:{baseline['path']}"],
                cwd=repo_root,
                capture_output=True,
                check=False,
            )
            attributes_blob_probe = subprocess.run(
                ["git", "show", f"{commit_sha}:.gitattributes"],
                cwd=repo_root,
                capture_output=True,
                check=False,
            )
            audit_blob = audit_blob_probe.stdout
            attributes_blob = attributes_blob_probe.stdout
            require(
                audit_blob_probe.returncode == 0
                and hashlib.sha256(audit_blob).hexdigest() == baseline["sha256"],
                "BASELINE-COMMIT-AUDIT-BLOB",
            )
            require(
                attributes_blob_probe.returncode == 0
                and len(attributes_blob) == baseline["gitattributes_bytes"]
                and hashlib.sha256(attributes_blob).hexdigest() == baseline["gitattributes_sha256"],
                "BASELINE-COMMIT-GITATTRIBUTES",
            )

    if not quick:
        archive_specs = {
            "pilot_01": ("experiments/mcsk_v0", "docs/theory/mcsk/runs/v0-dh-pilot-01.md"),
            "pilot_02": ("experiments/mcsk_v0_pilot_02", "docs/theory/mcsk/runs/v0-dh-pilot-02.md"),
            "pilot_03": ("experiments/mcsk_v0_pilot_03", "docs/theory/mcsk/runs/v0-dh-pilot-03.md"),
        }
        archive_failures = []
        for key, (experiment, report) in archive_specs.items():
            count, digest = _archive_aggregate(repo_root, experiment, report)
            expected = manifest["prior_evidence"][key]
            if count != expected["files"] or digest != expected["aggregate_sha256"]:
                archive_failures.append({"batch": key, "count": count, "digest": digest})
        require(not archive_failures, "PRIOR-ARCHIVE-AGGREGATES", archive_failures)

    strict_files = [repo_root / "docs/theory/mcsk/runs/v0-dh-pilot-04-prereg.md"] + [
        path
        for path in experiment_root.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and path.suffix.casefold() not in {".pyc", ".pyo"}
    ]
    encoding_failures = []
    conflict_failures = []
    for path in strict_files:
        try:
            raw = path.read_bytes()
            if raw.startswith(b"\xef\xbb\xbf"):
                encoding_failures.append(f"{path}:BOM")
            text = raw.decode("utf-8", errors="strict")
            if re.search(r"^(<<<<<<<|=======|>>>>>>>)", text, flags=re.MULTILINE):
                conflict_failures.append(str(path))
        except UnicodeError as exc:
            encoding_failures.append(f"{path}:{exc}")
    require(not encoding_failures, "STRICT-UTF8", encoding_failures)
    require(not conflict_failures, "NO-CONFLICT-MARKERS", conflict_failures)

    prereg_doc = repo_root / "docs/theory/mcsk/runs/v0-dh-pilot-04-prereg.md"
    prereg_text = prereg_doc.read_text(encoding="utf-8")
    counts_match = re.search(
        r"<!-- PILOT04_ENUMERATED_COUNTS_BEGIN -->\s*```json\s*(\{.*?\})\s*```\s*<!-- PILOT04_ENUMERATED_COUNTS_END -->",
        prereg_text,
        flags=re.DOTALL,
    )
    documented_counts = json.loads(counts_match.group(1)) if counts_match else None
    require(documented_counts == manifest["derived_counts"], "DOC-ENUMERATED-COUNTS", documented_counts)
    require(
        manifest["payload_sha256"] in prereg_text
        and all(str(value) in prereg_text for key, value in certificates.items() if key.endswith("sha256")),
        "DOC-CERTIFICATES",
    )

    link_failures: list[dict[str, str]] = []
    for markdown in (prereg_doc, experiment_root / "README.md"):
        text = markdown.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            local_target = target.split("#", 1)[0]
            if local_target and not (markdown.parent / local_target).resolve().exists():
                link_failures.append({"source": str(markdown.relative_to(repo_root)), "target": target})
    require(not link_failures, "LOCAL-LINKS", link_failures)

    pending: list[str] = []
    if delta["owner_decision"] != "APPROVED":
        pending.append("V4_OWNER_APPROVAL")
    if commit_sha is None or baseline.get("status") != "COMPLETE":
        pending.append("MCSK_V0_EVIDENCE_BASELINE_COMMIT")
    if manifest["future_entry"]["formal_runner_present"] is not False:
        failures.append({"code": "FUTURE-RUNNER-PRESENT", "evidence": manifest["future_entry"]})

    computed_review_verdict = "FAIL" if failures else "NEEDS OWNER DECISION" if pending else "READY"
    require(
        computed_review_verdict == manifest.get("review_verdict"),
        "DECLARED-REVIEW-VERDICT",
        {"computed": computed_review_verdict, "declared": manifest.get("review_verdict")},
    )
    if failures and failures[-1]["code"] == "DECLARED-REVIEW-VERDICT":
        computed_review_verdict = "FAIL"
    if failures:
        verdict = "FAIL"
    elif pending:
        verdict = "NEEDS OWNER DECISION"
    elif quick:
        verdict = "PARTIAL"
    else:
        verdict = computed_review_verdict
    audit_scope, skipped_checks = _audit_scope(quick)
    return {
        "schema_version": "mcsk-v0-dh-pilot-04-static-audit-v2",
        "batch_id": manifest["batch_id"],
        "manifest": str(manifest_path),
        "audit_scope": audit_scope,
        "skipped_checks": skipped_checks,
        "verdict": verdict,
        "computed_full_review_verdict": computed_review_verdict,
        "pending": pending,
        "failure_count": len(failures),
        "failures": failures,
        "check_count": len(checks),
        "checks": checks,
        "formal_conditions_executed": False,
        "formal_raw_or_results_created": False,
        "ready_semantics": "content-ready only; not repository-frozen or time-anchored",
    }


def audit(
    *,
    repo_root: Path,
    manifest_path: Path,
    quick: bool = False,
) -> dict[str, Any]:
    try:
        manifest = read_json(manifest_path)
    except FileNotFoundError as exc:
        return _input_failure_result(
            manifest_path=manifest_path,
            quick=quick,
            code="MANIFEST-NOT-FOUND",
            evidence={"type": type(exc).__name__, "message": str(exc)},
        )
    except (UnicodeError, json.JSONDecodeError, DuplicateKeyError) as exc:
        return _input_failure_result(
            manifest_path=manifest_path,
            quick=quick,
            code="MANIFEST-INVALID-JSON",
            evidence={"type": type(exc).__name__, "message": str(exc)},
        )
    except OSError as exc:
        return _input_failure_result(
            manifest_path=manifest_path,
            quick=quick,
            code="MANIFEST-READ-ERROR",
            evidence={"type": type(exc).__name__, "message": str(exc)},
        )
    if not isinstance(manifest, Mapping):
        return _input_failure_result(
            manifest_path=manifest_path,
            quick=quick,
            code="MANIFEST-SCHEMA",
            evidence={"type": type(manifest).__name__, "message": "manifest root must be an object"},
        )
    try:
        return _audit_loaded(
            repo_root=repo_root,
            manifest_path=manifest_path,
            manifest=manifest,
            quick=quick,
        )
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        return _input_failure_result(
            manifest_path=manifest_path,
            quick=quick,
            code="MANIFEST-SCHEMA",
            evidence={"type": type(exc).__name__, "message": str(exc)},
        )
    except (OSError, UnicodeError, json.JSONDecodeError, DuplicateKeyError) as exc:
        return _input_failure_result(
            manifest_path=manifest_path,
            quick=quick,
            code="AUDIT-INPUT-ERROR",
            evidence={"type": type(exc).__name__, "message": str(exc)},
        )


def default_repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=default_repo_root())
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--quick", action="store_true", help="skip the 338 MiB prior-archive rehash")
    parser.add_argument("--require-ready", action="store_true")
    args = parser.parse_args(argv)
    repo_root = args.repo_root.resolve()
    manifest_path = args.manifest or repo_root / "experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json"
    result = audit(repo_root=repo_root, manifest_path=manifest_path.resolve(), quick=args.quick)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    if result["verdict"] == "FAIL":
        return 1
    if args.require_ready and result["verdict"] != "READY":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
