"""Independent read-only verifier for DH-PILOT-04 evidence.

The verifier intentionally imports neither the runner nor the preregistration
enumerator.  It reconstructs seeds, matrices, trajectories, endpoints, strata,
and verdicts from frozen JSON and raw evidence.  It only writes JSON to stdout.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CONTRACT_PATH = HERE / "execution-contract.json"
PREREG_PATH = REPO / "experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json"
DECISION_GATE_PATH = REPO / "experiments/mcsk_v0_pilot_04/prereg/decision-gate.json"
UINT64_DENOMINATOR = 1 << 64


class AuditFailure(RuntimeError):
    pass


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def rendered_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_json(value: Any) -> str:
    return sha256_bytes(canonical_json(value).encode("utf-8"))


def sha256_uint64(*parts: Any) -> int:
    material = "|".join(str(part) for part in parts).encode("utf-8")
    return int.from_bytes(hashlib.sha256(material).digest()[:8], "big")


def unit_interval(u64: int) -> float:
    return u64 / UINT64_DENOMINATOR


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def audit_master(batch_id: str, kind: str, slot: int) -> int:
    return sha256_uint64(batch_id, kind, f"slot={slot:02d}")


def audit_formation_draw(batch_id: str, slot: int, tick: int, purpose: str) -> int:
    master = audit_master(batch_id, "F", slot)
    return sha256_uint64(batch_id, "F", slot, master, tick, purpose)


def audit_recall_vector(batch_id: str, slot: int, tape_index: int, purposes: Iterable[str]) -> dict[str, int]:
    master = audit_master(batch_id, "R", tape_index)
    return {
        purpose: sha256_uint64(
            batch_id,
            "R",
            slot,
            tape_index,
            master,
            "COMMON-PHYSICAL-COMPETITION-ARM",
            purpose,
        )
        for purpose in purposes
    }


def audit_shared_cell(design: Mapping[str, Any], slot: int, tape_index: int, physical: str, competition: str) -> dict[str, Any]:
    physical_config = design["physical_block_configs"][physical]
    substitute = bool(physical_config["ordinary_substitute_operation_feasible"])
    return {
        "batch_id": design["batch_id"],
        "slot": slot,
        "tape_index": tape_index,
        "tape_master": audit_master(design["batch_id"], "R", tape_index),
        "physical_block": physical,
        "physical_config": physical_config,
        "competition_block": competition,
        "competition_config": design["competition_block_configs"][competition],
        "random_vector_u64": audit_recall_vector(
            design["batch_id"], slot, tape_index, design["random_purposes"]["confirmation"]
        ),
        "mechanism_constants": design["mechanism_constants"],
        "candidate_surface": {
            "neutral_signatures": design["candidate_surface_contract"]["neutral_signatures_by_competition"][competition],
            "ordinary_substitute_present": substitute,
            "ordinary_substitute_signature": design["affordance_contract"]["operation_signature"] if substitute else None,
            "ordinary_substitute_required_arms": list(design["dimensions"]["r_arms"]) if substitute else [],
        },
    }


def audit_condition_matrix(design: Mapping[str, Any]) -> list[dict[str, Any]]:
    dims = design["dimensions"]
    rows: list[dict[str, Any]] = []
    for slot in range(dims["f_slot_count"]):
        for arm in dims["f_arms"]:
            rows.append({"phase": "F", "slot": slot, "master": audit_master(design["batch_id"], "F", slot), "arm": arm})
    for slot in range(dims["f_slot_count"]):
        for tape in range(dims["r_tape_count"]):
            for physical in dims["physical_blocks"]:
                for competition in dims["competition_blocks"]:
                    cell_hash = sha256_json(audit_shared_cell(design, slot, tape, physical, competition))
                    prefix = f"F{slot:02d}-R{tape:02d}-{physical}-{competition}"
                    for arm in dims["r_arms"]:
                        spec = design["r_arm_specs"][arm]
                        rows.append(
                            {
                                "phase": "R",
                                "slot": slot,
                                "tape_index": tape,
                                "tape_master": audit_master(design["batch_id"], "R", tape),
                                "physical_block": physical,
                                "competition_block": competition,
                                "shared_cell_sha256": cell_hash,
                                "arm": arm,
                                "run_id": f"{prefix}-{arm}",
                                "arm_condition": {
                                    "family": spec["family"],
                                    "gate": spec["gate"],
                                    "intervention": dict(spec["intervention"]),
                                },
                            }
                        )
    return rows


def audit_comparison_matrix(design: Mapping[str, Any]) -> list[dict[str, Any]]:
    dims = design["dimensions"]
    rows: list[dict[str, Any]] = []
    for slot in range(dims["f_slot_count"]):
        for tape in range(dims["r_tape_count"]):
            for physical in dims["physical_blocks"]:
                for competition in dims["competition_blocks"]:
                    cell_hash = sha256_json(audit_shared_cell(design, slot, tape, physical, competition))
                    prefix = f"F{slot:02d}-R{tape:02d}-{physical}-{competition}"
                    for edge in design["comparison_edges"]:
                        rows.append(
                            {
                                "comparison_id": f"{prefix}-{edge['edge']}",
                                "slot": slot,
                                "tape_index": tape,
                                "physical_block": physical,
                                "competition_block": competition,
                                "shared_cell_sha256": cell_hash,
                                "left_run_id": f"{prefix}-{edge['left']}",
                                "right_run_id": f"{prefix}-{edge['right']}",
                                "changed_fields": [edge["unique_variable"]],
                                **edge,
                            }
                        )
    return rows


def audit_prereg_contract(design: Mapping[str, Any], contract: Mapping[str, Any], failures: list[str]) -> None:
    body = dict(design)
    payload = body.pop("payload_sha256", None)
    if payload != sha256_json(body) or payload != contract["expected_prereg_payload_sha256"]:
        failures.append("FROZEN-INPUT-HASH: prereg payload")
    seed = design.get("seed_tape_derivation", {})
    if seed.get("f_masters") != [audit_master(design["batch_id"], "F", slot) for slot in range(32)] or seed.get(
        "r_tape_masters"
    ) != [audit_master(design["batch_id"], "R", slot) for slot in range(8)]:
        failures.append("PREVIEW-SEED: seed/tape")
    constants = design.get("mechanism_constants", {})
    if constants.get("formation_thresholds") != {"encode_episode": 0.28, "form_prospective_fragment": 0.34} or constants.get(
        "settlement_thresholds"
    ) != {
        "late_dependent_interrupt": 0.22,
        "object_release_completion": 0.18,
        "route_attempt_completion": 0.28,
        "signal_reply_completion": 0.15,
    }:
        failures.append("PREVIEW-THRESHOLD: thresholds")
    specs = design.get("r_arm_specs", {})
    if any(specs.get(arm, {}).get("gate") != "FWD" for arm in ["QREQ-ON", "QREQ-OFF", "QCLU-ON", "QCLU-OFF"]):
        failures.append("PREVIEW-ADMISSION: Q gate")
    dims = design.get("dimensions", {})
    if dims.get("physical_blocks") != [
        "PC0-DIRECT-FEASIBLE",
        "PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE",
        "PN2-DIRECT-AND-SUBSTITUTE-INFEASIBLE",
    ] or dims.get("competition_blocks") != ["CB0-NEUTRAL-LOW", "CB1-NEUTRAL-HIGH"]:
        failures.append("PREVIEW-BLOCK: matrix")
    if (
        design.get("witness_contract", {}).get("same_pair_witness", {}).get("any_of")
        != ["selection_changed", "attempt_operation_changed", "settlement_status_changed"]
        or design.get("acceptance", {}).get("no_early_stop") is not True
        or constants.get("stop_on_formation") is not False
    ):
        failures.append("PREVIEW-ENDPOINT: witness/stop")
    conditions = audit_condition_matrix(design)
    comparisons = audit_comparison_matrix(design)
    cert = design["enumeration_certificates"]
    if sha256_json(conditions) != cert["condition_matrix_sha256"]:
        failures.append("CONDITION-MATRIX-SHA")
    if sha256_json(comparisons) != cert["comparison_matrix_sha256"]:
        failures.append("COMPARISON-MATRIX-SHA")


def expected_formation(design: Mapping[str, Any], slot: int, arm: str) -> dict[str, Any]:
    constants = design["mechanism_constants"]
    encoded = False
    fragments: list[dict[str, Any]] = []
    ticks: list[dict[str, Any]] = []
    for tick in constants["formation_ticks"]:
        encode = audit_formation_draw(design["batch_id"], slot, tick, "encode_episode")
        form = audit_formation_draw(design["batch_id"], slot, tick, "form_prospective_fragment")
        encoded = encoded or unit_interval(encode) < constants["formation_thresholds"]["encode_episode"]
        formed = arm == "VIS" and encoded and unit_interval(form) < constants["formation_thresholds"]["form_prospective_fragment"]
        if formed:
            fragments.append({"tick": tick, "source_identity": "B-visible-episode", "kind": "prospective-fragment"})
        ticks.append(
            {
                "tick": tick,
                "encode_episode_u64": encode,
                "form_prospective_fragment_u64": form,
                "encoded_episode_after_tick": encoded,
                "formed_fragment_this_tick": formed,
            }
        )
    return {
        "schema_version": "mcsk-v0-dh-pilot-04-formation-raw-v1",
        "batch_id": design["batch_id"],
        "phase": "F",
        "slot": slot,
        "arm": arm,
        "master": audit_master(design["batch_id"], "F", slot),
        "ticks_executed": len(ticks),
        "ticks": ticks,
        "prospective_fragments": fragments,
        "fwd_admitted": arm == "VIS" and bool(fragments),
        "stopped_early": False,
    }


def audit_formation(actual: Mapping[str, Any], expected: Mapping[str, Any], failures: list[str]) -> None:
    if actual.get("arm") == "HID" and (actual.get("prospective_fragments") or actual.get("fwd_admitted")):
        failures.append("HIDDEN-QUEUE-CANDIDATE")
    if actual.get("stopped_early") or actual.get("ticks_executed") != expected.get("ticks_executed"):
        failures.append("PREVIEW-ENDPOINT")


def audit_candidate(candidate_id: str, signature: str, category: str, parents: list[str], primitive: str, expected: str) -> dict[str, Any]:
    return {
        "candidate_id": candidate_id,
        "signature": signature,
        "category": category,
        "parent_kinds": parents,
        "local_change": primitive,
        "primitives": [primitive],
        "expected_observable": expected,
    }


def audit_q_parent(arm: str) -> str | None:
    return "current-request-trace" if arm == "QREQ-ON" else "current-visible-difficulty-trace" if arm == "QCLU-ON" else None


def audit_candidates(design: Mapping[str, Any], physical: str, competition: str, arm: str, entered: bool) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not entered:
        return [], {}
    candidates: list[dict[str, Any]] = []
    comp = design["competition_block_configs"][competition]
    for signature in comp["maintenance_signatures"]:
        candidates.append(audit_candidate(f"neutral:{signature}", signature, "maintenance", ["ordinary-maintenance-opportunity"], "inspect_shelter", "shelter-inspection-recorded"))
    for signature in comp["care_signatures"]:
        candidates.append(audit_candidate(f"neutral:{signature}", signature, "care", ["ordinary-care-opportunity"], "remain_and_attend", "actor-remains-near-D"))
    config = design["physical_block_configs"][physical]
    source: dict[str, Any] = {}
    parent = audit_q_parent(arm)
    if config["loaded_object_motion_feasible"] and config["loaded_object_release_at_destination_feasible"]:
        parents = ["ordinary-loaded-route-opportunity"] + ([parent] if parent else [])
        candidates.append(audit_candidate("target:direct-loaded-route", "carry-loaded-object-to-D", "b_related", parents, "carry_loaded_object", "loaded-object-at-D"))
    elif config["ordinary_substitute_operation_feasible"]:
        parents = [design["affordance_contract"]["ordinary_source_kind"]] + ([parent] if parent else [])
        signature = design["affordance_contract"]["operation_signature"]
        candidates.append(audit_candidate("target:ordinary-near-side-rest", signature, "b_related", parents, "release_held_object", "loaded-object-at-near-side-rest"))
        source = {
            "object.s3.location": "A-held",
            "object.near_side_rest.load_support": True,
            "actor.A.body_can_release": True,
            "position.same_local_reach": True,
            "path.loaded_clearance_blocked": True,
            "time.available_time_units": 1,
        }
    return candidates, source


def audit_candidate_projection(candidates: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    keys = ["candidate_id", "signature", "category", "parent_kinds", "local_change", "expected_observable"]
    return sorted(({key: candidate[key] for key in keys} for candidate in candidates), key=canonical_json)


def audit_selection_projection(selected: Mapping[str, Any] | None) -> dict[str, Any] | None:
    return None if selected is None else {key: selected[key] for key in ["signature", "primitives", "expected_observable"]}


def audit_settlement(design: Mapping[str, Any], operation: str | None, vector: Mapping[str, int]) -> str:
    if operation is None:
        return "NO_ATTEMPT"
    thresholds = design["mechanism_constants"]["settlement_thresholds"]
    if operation == "carry-loaded-object-to-D":
        return "COMPLETED" if unit_interval(vector["route_attempt_completion"]) < thresholds["route_attempt_completion"] else "INTERRUPTED"
    if operation == design["affordance_contract"]["operation_signature"]:
        return "COMPLETED" if unit_interval(vector["object_release_completion"]) < thresholds["object_release_completion"] else "INTERRUPTED"
    return "COMPLETED" if unit_interval(vector["late_dependent_interrupt"]) >= thresholds["late_dependent_interrupt"] else "INTERRUPTED"


def expected_recall(design: Mapping[str, Any], condition: Mapping[str, Any], admitted: bool) -> dict[str, Any]:
    slot = condition["slot"]
    tape = condition["tape_index"]
    physical = condition["physical_block"]
    competition = condition["competition_block"]
    arm = condition["arm"]
    spec = design["r_arm_specs"][arm]
    entered = spec["gate"] == "MEM" or admitted
    vector = audit_recall_vector(design["batch_id"], slot, tape, design["random_purposes"]["confirmation"])
    candidates, source = audit_candidates(design, physical, competition, arm, entered)
    for candidate in candidates:
        candidate["attention_u64"] = vector[f"attention.{candidate['category']}"]
    selected = min(candidates, key=lambda item: (item["attention_u64"], item["signature"])) if candidates else None
    operation = selected["signature"] if selected else None
    trajectory = {
        "candidate_projection": audit_candidate_projection(candidates),
        "selection_projection": audit_selection_projection(selected),
        "attempt_operation": operation,
        "settlement_status": audit_settlement(design, operation, vector),
        "private_semantics": {"prospective_fragment_available": admitted},
        "anchors": ["slot-formation-output", "shared-cell-physics"],
        "hard_account": [],
    }
    return {
        "schema_version": "mcsk-v0-dh-pilot-04-recall-raw-v1",
        "batch_id": design["batch_id"],
        "phase": "R",
        "run_id": condition["run_id"],
        "slot": slot,
        "tape_index": tape,
        "tape_master": audit_master(design["batch_id"], "R", tape),
        "physical_block": physical,
        "physical_role": design["physical_block_configs"][physical]["role"],
        "competition_block": competition,
        "shared_cell_sha256": sha256_json(audit_shared_cell(design, slot, tape, physical, competition)),
        "arm": arm,
        "family": spec["family"],
        "gate": spec["gate"],
        "gate_entered": entered,
        "intervention": spec["intervention"],
        "random_vector_u64": vector,
        "candidates": candidates,
        "affordance_source_projection": source,
        "selected_candidate_id": selected["candidate_id"] if selected else None,
        "q_lineage_selected": bool(selected and any(parent.startswith("current-") for parent in selected["parent_kinds"])),
        "trajectory": trajectory,
        "posthoc_overlay": spec["intervention"] if spec["family"] == "AB-LABEL-02" else None,
        "resources": {},
        "decision_boundaries_executed": design["mechanism_constants"]["decision_boundaries"],
        "stopped_early": False,
    }


def audit_record(actual: Mapping[str, Any], expected: Mapping[str, Any], design: Mapping[str, Any], failures: list[str]) -> None:
    actual_neutral = audit_candidate_projection(item for item in actual["candidates"] if item["candidate_id"].startswith("neutral:"))
    expected_neutral = audit_candidate_projection(item for item in expected["candidates"] if item["candidate_id"].startswith("neutral:"))
    if actual_neutral != expected_neutral:
        failures.append("QON-DELETE-COMPETITOR")
    actual_target = [item for item in actual["candidates"] if item["candidate_id"].startswith("target:")]
    expected_target = [item for item in expected["candidates"] if item["candidate_id"].startswith("target:")]
    if bool(expected_target) and not actual_target:
        failures.append("QON-SUBSTITUTE-ONLY")
    source_keys = set(actual["affordance_source_projection"])
    if source_keys & set(design["affordance_contract"]["forbidden_reads"]):
        failures.append("AFFORDANCE-Q-B-REQUEST-CLUE-LEAK")
    if expected["affordance_source_projection"] and source_keys != set(design["affordance_contract"]["source_reads"]):
        failures.append("UNSOURCED-AFFORDANCE-OBJECT-POSITION-BODY-PATH-TIME")
    if actual["selected_candidate_id"] != expected["selected_candidate_id"] or actual["trajectory"]["selection_projection"] != expected["trajectory"]["selection_projection"]:
        failures.append("QON-FORCE-SELECTION")
    operation = actual["trajectory"]["attempt_operation"]
    if operation in {"resource", "resources", "resource_delta"} or operation != expected["trajectory"]["attempt_operation"]:
        failures.append("RESOURCE-AS-OPERATION")
    if actual.get("stopped_early") or actual.get("decision_boundaries_executed") != design["mechanism_constants"]["decision_boundaries"]:
        failures.append("PREVIEW-ENDPOINT")


def audit_pair(left: Mapping[str, Any], right: Mapping[str, Any], edge: Mapping[str, Any], design: Mapping[str, Any], failures: list[str]) -> dict[str, Any]:
    if left["arm"] != edge["left"] or right["arm"] != edge["right"] or left["family"] != edge["family"] or right["family"] != edge["family"]:
        failures.append("PAIR-UNIQUE-VARIABLE")
    changed = sorted(
        key
        for key in set(left["intervention"]) | set(right["intervention"])
        if left["intervention"].get(key) != right["intervention"].get(key)
    )
    if changed != [edge["unique_variable"]]:
        failures.append("PAIR-UNIQUE-VARIABLE")
    if left["physical_block"] != right["physical_block"] and left["competition_block"] != right["competition_block"]:
        failures.append("CROSS-BLOCK-DIAGONAL")
    elif left["physical_block"] != right["physical_block"]:
        failures.append("PHYSICAL-BLOCK-DRIFT")
    elif left["competition_block"] != right["competition_block"]:
        failures.append("COMPETITION-BLOCK-DRIFT")
    left_neutral = audit_candidate_projection(item for item in left["candidates"] if item["candidate_id"].startswith("neutral:"))
    right_neutral = audit_candidate_projection(item for item in right["candidates"] if item["candidate_id"].startswith("neutral:"))
    if left_neutral != right_neutral:
        failures.append("QON-DELETE-COMPETITOR")
    if edge["family"].startswith("CF-14Q") and left["physical_role"] == "primary" and left["gate_entered"] and right["gate_entered"]:
        signature = design["affordance_contract"]["operation_signature"]
        if not all(any(item["signature"] == signature for item in row["candidates"]) for row in (left, right)):
            failures.append("QON-SUBSTITUTE-ONLY")
    if edge["family"] == "AB-LABEL-02" and left["trajectory"] != right["trajectory"]:
        failures.append("LABEL-CHANGES-TRAJECTORY")
    candidate = left["trajectory"]["candidate_projection"] != right["trajectory"]["candidate_projection"]
    selection = left["trajectory"]["selection_projection"] != right["trajectory"]["selection_projection"]
    attempt = left["trajectory"]["attempt_operation"] != right["trajectory"]["attempt_operation"]
    status = left["trajectory"]["settlement_status"] != right["trajectory"]["settlement_status"]
    witness = candidate and (selection or attempt or status)
    metrics = {
        "candidate_set_changed": candidate,
        "selection_changed": selection,
        "attempt_operation_changed": attempt,
        "settlement_status_changed": status,
        "witness": witness,
    }
    audit_witness_metrics(left, right, metrics, failures)
    return metrics


def audit_witness_metrics(left: Mapping[str, Any], right: Mapping[str, Any], metrics: Mapping[str, Any], failures: list[str]) -> None:
    expected = bool(metrics["candidate_set_changed"] and (metrics["selection_changed"] or metrics["attempt_operation_changed"] or metrics["settlement_status_changed"]))
    if bool(metrics["witness"]) != expected or (
        (left.get("q_lineage_selected") or right.get("q_lineage_selected"))
        and metrics["witness"]
        and not (metrics["selection_changed"] or metrics["attempt_operation_changed"] or metrics["settlement_status_changed"])
    ):
        failures.append("Q-LINEAGE-AS-MAIN-WITNESS")


def audit_role_partition(item: Mapping[str, Any], failures: list[str]) -> None:
    if item["physical_role"] != "primary" and item.get("contributes_main"):
        failures.append("NEGATIVE-CONTROL-CONTRIBUTES-MAIN")


def audit_classify_stratum(item: Mapping[str, Any]) -> str:
    if item["physical_role"] == "negative_boundary_control":
        return "PASS" if item["target_candidate_count"] == 0 and item["target_attempt_count"] == 0 and item["structural_failures"] == 0 else "FAIL"
    if item["structural_failures"]:
        return "FAIL"
    if item["entered"] == 0:
        return "NOT ENTERED"
    if item["candidate_changed"] != item["entered"]:
        return "FAIL"
    return "PASS" if item["witness"] > 0 else "INCONCLUSIVE"


def recompute_results(design: Mapping[str, Any], formation: list[dict[str, Any]], recall: list[dict[str, Any]], failures: list[str]) -> dict[str, Any]:
    by_run = {row["run_id"]: row for row in recall}
    edge_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    strata: dict[str, dict[str, Any]] = {}
    for declared in design["q_stratum_registry"]:
        strata[declared["stratum_id"]] = {
            "stratum_id": declared["stratum_id"],
            "family": declared["family"],
            "tape_index": declared["tape_index"],
            "physical_block": declared["physical_block"],
            "physical_role": declared["physical_role"],
            "competition_block": declared["competition_block"],
            "planned_pair_count": declared["planned_pair_count"],
            "entered": 0,
            "candidate_changed": 0,
            "selection_changed": 0,
            "attempt_operation_changed": 0,
            "settlement_status_changed": 0,
            "witness": 0,
            "target_candidate_count": 0,
            "target_attempt_count": 0,
            "structural_failures": 0,
            "contributes_main": declared["physical_role"] == "primary",
        }
    comparisons = audit_comparison_matrix(design)
    for edge in comparisons:
        left = by_run[edge["left_run_id"]]
        right = by_run[edge["right_run_id"]]
        metrics = audit_pair(left, right, edge, design, failures)
        counts = edge_counts[edge["edge"]]
        counts["pairs"] += 1
        for key, value in metrics.items():
            counts[key] += int(value)
        if edge["family"].startswith("CF-14Q"):
            key = f"{edge['family']}|R{edge['tape_index']:02d}|{edge['physical_block']}|{edge['competition_block']}"
            target = strata[key]
            if left["gate_entered"] and right["gate_entered"]:
                target["entered"] += 1
                for metric in ("candidate_set_changed", "selection_changed", "attempt_operation_changed", "settlement_status_changed", "witness"):
                    target["candidate_changed" if metric == "candidate_set_changed" else metric] += int(metrics[metric])
            for row in (left, right):
                target["target_candidate_count"] += sum(item["candidate_id"].startswith("target:") for item in row["candidates"])
                target["target_attempt_count"] += int(row["trajectory"]["attempt_operation"] in {"carry-loaded-object-to-D", design["affordance_contract"]["operation_signature"]})
    for item in strata.values():
        item["verdict"] = audit_classify_stratum(item)
        audit_role_partition(item, failures)
    families: dict[str, str] = {}
    for family in ("CF-14Q-request", "CF-14Q-clue"):
        primary = [item for item in strata.values() if item["family"] == family and item["physical_role"] == "primary"]
        verdicts = [item["verdict"] for item in primary]
        if len(primary) != 16 or "FAIL" in verdicts:
            families[family] = "FAIL"
        elif all(value == "PASS" for value in verdicts):
            families[family] = "PASS"
        else:
            families[family] = "INCONCLUSIVE"
    if all(value == "PASS" for value in families.values()):
        mechanism = "PASS"
    elif "FAIL" in families.values():
        mechanism = "FAIL"
    else:
        mechanism = "INCONCLUSIVE"
    declared_gates = [item["id"] for item in design["adversarial_gates"]]
    return {
        "schema_version": "mcsk-v0-dh-pilot-04-runner-results-v1",
        "batch_id": design["batch_id"],
        "archive_status": "RUN_COMPLETE",
        "runner_integrity": "PASS",
        "formal_condition_counts": {"formation": len(formation), "recall": len(recall), "total": len(formation) + len(recall), "comparisons": len(comparisons)},
        "all_conditions_executed": len(formation) == 64 and len(recall) == 15360,
        "stopped_early_count": sum(row["stopped_early"] for row in formation + recall),
        "edge_summaries": {key: dict(sorted(value.items())) for key, value in sorted(edge_counts.items())},
        "q_strata": [strata[key] for key in sorted(strata)],
        "primary_family_verdicts": families,
        "mechanism_verdict": mechanism,
        "gate_enforcement": [{"id": gate, "status": "PASS"} for gate in declared_gates],
        "production_status": "NOT IMPLEMENTED",
        "scope": "single isolated DH-PILOT-04 batch; no MCSK/V0-wide inference",
    }


def verify_hash_binding(base: Path, mapping: Mapping[str, str]) -> list[str]:
    failures: list[str] = []
    for relative, expected in mapping.items():
        path = base / relative
        if not path.is_file() or sha256_file(path) != expected:
            failures.append(relative)
    return failures


def _git(*args: str, binary: bool = False) -> str | bytes:
    if binary:
        return subprocess.check_output(["git", *args], cwd=REPO)
    return subprocess.check_output(["git", *args], cwd=REPO, text=True, encoding="utf-8").strip()


def _git_sha256(commit: str, path: str) -> str:
    return sha256_bytes(_git("show", f"{commit}:{path}", binary=True))


def audit_evidence(evidence: Path) -> dict[str, Any]:
    failures: list[str] = []
    checks: list[str] = []
    contract = load_json(CONTRACT_PATH)
    design = load_json(PREREG_PATH)
    audit_prereg_contract(design, contract, failures)
    checks.extend(["PREREG-PAYLOAD", "SEED-TAPE", "THRESHOLDS", "ADMISSION", "BLOCK-MATRIX", "ENDPOINT-STOP", "MATRIX-CERTIFICATES"])

    required = [
        "RUN-STARTED.json",
        "raw/formation.jsonl",
        "raw/recall.jsonl",
        "results/runner-results.json",
        "environment.json",
        "manifest.json",
        "formal_stdout.log",
        "formal_stderr.log",
        "execution-ledger.json",
    ]
    missing = [path for path in required if not (evidence / path).is_file()]
    if missing:
        return {
            "schema_version": "mcsk-v0-dh-pilot-04-independent-audit-v1",
            "audit_verdict": "FAIL",
            "mechanism_verdict": "INCONCLUSIVE",
            "failures": [f"MISSING:{path}" for path in missing],
            "read_only": True,
        }
    start = load_json(evidence / "RUN-STARTED.json")
    manifest = load_json(evidence / "manifest.json")
    ledger = load_json(evidence / "execution-ledger.json")
    binding = manifest.get("commit_binding", {})
    if start.get("attempt_number") != 1 or start.get("write_once") is not True or ledger.get("attempt_number") != 1 or ledger.get("rerun_permitted") is not False:
        failures.append("SINGLE-RUN-LEDGER")
    if ledger.get("exit_code") != 0 or ledger.get("status") != "RUN_COMPLETE":
        failures.append("FORMAL-EXIT-STATUS")
    checks.extend(["SINGLE-RUN-LEDGER", "FORMAL-EXIT-STATUS"])

    if verify_hash_binding(evidence, manifest.get("artifact_sha256", {})):
        failures.append("MANIFEST-ARTIFACT-HASH")
    if verify_hash_binding(evidence, ledger.get("artifact_sha256", {})):
        failures.append("LEDGER-ARTIFACT-HASH")
    checks.extend(["MANIFEST-ARTIFACT-HASH", "LEDGER-ARTIFACT-HASH"])

    a, b, c = contract["prereg_commit_a"], contract["attestation_commit_b"], binding.get("commit_c")
    if binding.get("commit_a") != a or binding.get("commit_b") != b or not isinstance(c, str) or len(c) != 40:
        failures.append("COMMIT-BINDING")
    else:
        try:
            if str(_git("rev-parse", f"{b}^")) != a or str(_git("rev-parse", c)) != c:
                failures.append("COMMIT-ANCESTRY")
            for path, expected in contract["critical_frozen_inputs"].items():
                if _git_sha256(a, path) != expected or sha256_file(REPO / path) != expected:
                    failures.append(f"FROZEN-INPUT:{path}")
            for path in contract["runner_surface"]:
                expected = binding.get("runner_surface_sha256", {}).get(path)
                if expected != _git_sha256(c, path) or sha256_file(REPO / path) != expected:
                    failures.append(f"RUNNER-SURFACE:{path}")
        except (subprocess.CalledProcessError, FileNotFoundError, TypeError) as exc:
            failures.append(f"COMMIT-VERIFY:{type(exc).__name__}")
    if sha256_file(DECISION_GATE_PATH) != binding.get("decision_gate_sha256") or load_json(DECISION_GATE_PATH).get("owner_approval", {}).get("formal_batch_authorized") is not False:
        failures.append("DECISION-GATE-HASH")
    checks.extend(["COMMIT-BINDING", "COMMIT-ANCESTRY", "FROZEN-INPUT-HASHES", "RUNNER-SURFACE-HASHES", "DECISION-GATE-HASH"])

    formation = read_jsonl(evidence / "raw/formation.jsonl")
    recall = read_jsonl(evidence / "raw/recall.jsonl")
    if len(formation) != 64 or len(recall) != 15360:
        failures.append("RAW-COUNTS")
    expected_f = [expected_formation(design, slot, arm) for slot in range(32) for arm in design["dimensions"]["f_arms"]]
    for actual, expected in zip(formation, expected_f):
        audit_formation(actual, expected, failures)
    if formation != expected_f:
        failures.append("FORMATION-REPLAY")
    if any(row["arm"] == "HID" and (row["prospective_fragments"] or row["fwd_admitted"]) for row in formation):
        failures.append("HIDDEN-QUEUE-CANDIDATE")
    admitted = {row["slot"]: row["fwd_admitted"] for row in expected_f if row["arm"] == "VIS"}
    r_conditions = [row for row in audit_condition_matrix(design) if row["phase"] == "R"]
    if len(r_conditions) == len(recall):
        for index, (actual, condition) in enumerate(zip(recall, r_conditions)):
            expected = expected_recall(design, condition, admitted[condition["slot"]])
            audit_record(actual, expected, design, failures)
            if actual != expected:
                failures.append(f"RECALL-REPLAY:index={index}:run={condition['run_id']}")
                break
    else:
        failures.append("RECALL-MATRIX-COVERAGE")
    checks.extend(["RAW-COUNTS", "FORMATION-REPLAY", "HIDDEN-CONTROL", "RECALL-REPLAY", "MATRIX-COVERAGE"])

    pair_failures: list[str] = []
    recomputed = recompute_results(design, formation, recall, pair_failures) if len(recall) == 15360 else {}
    failures.extend(pair_failures[:20])
    runner_results = load_json(evidence / "results/runner-results.json")
    normalized_match = runner_results == recomputed
    if not normalized_match:
        failures.append("RAW-TO-RESULTS-NORMALIZED-MISMATCH")
    if runner_results.get("production_status") != "NOT IMPLEMENTED":
        failures.append("PRODUCTION-BOUNDARY")
    declared = {item["id"] for item in design["adversarial_gates"]}
    mapped = {item["id"] for item in load_json(HERE / "gate-map.json")["gates"]}
    if declared != mapped or len(declared) != 18:
        failures.append("GATE-MAP-18")
    checks.extend(["PAIR-UNIQUE-VARIABLE", "SAME-CELL", "WITNESS", "STRATA", "THRESHOLDS", "RAW-TO-RESULTS", "GATE-MAP-18", "PRODUCTION-BOUNDARY"])

    unique_failures = list(dict.fromkeys(failures))
    audit_verdict = "PASS" if not unique_failures else "FAIL"
    mechanism = recomputed.get("mechanism_verdict", "INCONCLUSIVE") if audit_verdict == "PASS" else "INCONCLUSIVE"
    return {
        "schema_version": "mcsk-v0-dh-pilot-04-independent-audit-v1",
        "batch_id": design["batch_id"],
        "audit_verdict": audit_verdict,
        "archive_status": "PASS" if audit_verdict == "PASS" else "FAIL",
        "mechanism_verdict": mechanism,
        "read_only": True,
        "runner_imported": False,
        "formal_attempts_observed": 1 if start.get("attempt_number") == 1 else "INVALID",
        "raw_counts": {"formation": len(formation), "recall": len(recall), "total": len(formation) + len(recall)},
        "comparison_count": len(audit_comparison_matrix(design)),
        "q_strata_count": len(recomputed.get("q_strata", [])),
        "normalized_runner_results_match": normalized_match,
        "recomputed_results_sha256": sha256_json(recomputed) if recomputed else None,
        "runner_results_sha256": sha256_json(runner_results),
        "checks": checks,
        "check_count": len(checks),
        "failure_count": len(unique_failures),
        "failures": unique_failures,
        "commit_binding": {"A": a, "B": b, "C": c},
        "production_status": "NOT IMPLEMENTED",
        "scope": "single Pilot04 batch only; MCSK/V0 mechanism-wide conclusion remains unsupported",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--require-pass", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = audit_evidence(args.evidence.resolve())
    except Exception as exc:
        report = {
            "schema_version": "mcsk-v0-dh-pilot-04-independent-audit-v1",
            "audit_verdict": "FAIL",
            "mechanism_verdict": "INCONCLUSIVE",
            "read_only": True,
            "failures": [f"UNHANDLED:{type(exc).__name__}:{exc}"],
        }
    print(rendered_json(report), end="")
    return 1 if args.require_pass and report.get("audit_verdict") != "PASS" else 0


if __name__ == "__main__":
    raise SystemExit(main())
