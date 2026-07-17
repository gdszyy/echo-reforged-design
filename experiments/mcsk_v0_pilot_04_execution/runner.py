"""Isolated, write-once DH-PILOT-04 formal runner.

This module is deliberately stdlib-only and has no production imports.  Smoke
helpers use a different batch id and reduced dimensions; only ``formal`` may
create the frozen Pilot04 condition set.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import json
import locale
import os
import platform
import subprocess
import sys
import time
import traceback
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CONTRACT_PATH = HERE / "execution-contract.json"
PREREG_PATH = REPO / "experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json"
DECISION_GATE_PATH = REPO / "experiments/mcsk_v0_pilot_04/prereg/decision-gate.json"
GATE_MAP_PATH = HERE / "gate-map.json"
UINT64_DENOMINATOR = 1 << 64


class GateViolation(RuntimeError):
    """A frozen declaration was not enforced."""

    def __init__(self, gate_id: str, detail: str) -> None:
        super().__init__(f"{gate_id}: {detail}")
        self.gate_id = gate_id
        self.detail = detail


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


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(rendered_json(value), encoding="utf-8", newline="\n")


def derive_master(batch_id: str, kind: str, slot: int) -> int:
    return sha256_uint64(batch_id, kind, f"slot={slot:02d}")


def formation_draw(batch_id: str, slot: int, tick: int, purpose: str) -> int:
    master = derive_master(batch_id, "F", slot)
    return sha256_uint64(batch_id, "F", slot, master, tick, purpose)


def recall_vector(batch_id: str, slot: int, tape_index: int, purposes: Iterable[str]) -> dict[str, int]:
    master = derive_master(batch_id, "R", tape_index)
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


def shared_cell(design: Mapping[str, Any], slot: int, tape_index: int, physical: str, competition: str) -> dict[str, Any]:
    physical_config = design["physical_block_configs"][physical]
    substitute = bool(physical_config["ordinary_substitute_operation_feasible"])
    affordance = design["affordance_contract"]
    arms = design["dimensions"]["r_arms"]
    return {
        "batch_id": design["batch_id"],
        "slot": slot,
        "tape_index": tape_index,
        "tape_master": derive_master(design["batch_id"], "R", tape_index),
        "physical_block": physical,
        "physical_config": physical_config,
        "competition_block": competition,
        "competition_config": design["competition_block_configs"][competition],
        "random_vector_u64": recall_vector(
            design["batch_id"], slot, tape_index, design["random_purposes"]["confirmation"]
        ),
        "mechanism_constants": design["mechanism_constants"],
        "candidate_surface": {
            "neutral_signatures": design["candidate_surface_contract"]["neutral_signatures_by_competition"][competition],
            "ordinary_substitute_present": substitute,
            "ordinary_substitute_signature": affordance["operation_signature"] if substitute else None,
            "ordinary_substitute_required_arms": list(arms) if substitute else [],
        },
    }


def condition_matrix(design: Mapping[str, Any]) -> list[dict[str, Any]]:
    dims = design["dimensions"]
    rows: list[dict[str, Any]] = []
    for slot in range(dims["f_slot_count"]):
        for arm in dims["f_arms"]:
            rows.append({"phase": "F", "slot": slot, "master": derive_master(design["batch_id"], "F", slot), "arm": arm})
    for slot in range(dims["f_slot_count"]):
        for tape_index in range(dims["r_tape_count"]):
            for physical in dims["physical_blocks"]:
                for competition in dims["competition_blocks"]:
                    cell_hash = sha256_json(shared_cell(design, slot, tape_index, physical, competition))
                    for arm in dims["r_arms"]:
                        spec = design["r_arm_specs"][arm]
                        prefix = f"F{slot:02d}-R{tape_index:02d}-{physical}-{competition}"
                        rows.append(
                            {
                                "phase": "R",
                                "slot": slot,
                                "tape_index": tape_index,
                                "tape_master": derive_master(design["batch_id"], "R", tape_index),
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


def comparison_matrix(design: Mapping[str, Any]) -> list[dict[str, Any]]:
    dims = design["dimensions"]
    rows: list[dict[str, Any]] = []
    for slot in range(dims["f_slot_count"]):
        for tape_index in range(dims["r_tape_count"]):
            for physical in dims["physical_blocks"]:
                for competition in dims["competition_blocks"]:
                    cell_hash = sha256_json(shared_cell(design, slot, tape_index, physical, competition))
                    prefix = f"F{slot:02d}-R{tape_index:02d}-{physical}-{competition}"
                    for edge in design["comparison_edges"]:
                        rows.append(
                            {
                                "comparison_id": f"{prefix}-{edge['edge']}",
                                "slot": slot,
                                "tape_index": tape_index,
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


def validate_prereg(design: Mapping[str, Any], contract: Mapping[str, Any], *, verify_payload: bool = True) -> None:
    if verify_payload:
        payload = design.get("payload_sha256")
        body = dict(design)
        body.pop("payload_sha256", None)
        if payload != sha256_json(body) or payload != contract["expected_prereg_payload_sha256"]:
            raise GateViolation("FROZEN-INPUT-HASH", "prereg payload hash mismatch")

    dims = design.get("dimensions", {})
    seed = design.get("seed_tape_derivation", {})
    expected_f = [derive_master(design["batch_id"], "F", slot) for slot in range(32)]
    expected_r = [derive_master(design["batch_id"], "R", slot) for slot in range(8)]
    if (
        seed.get("algorithm") != "SHA-256 first unsigned big-endian u64"
        or seed.get("master_key_fields") != ["batch_id", "kind", "slot"]
        or seed.get("f_masters") != expected_f
        or seed.get("r_tape_masters") != expected_r
        or "arm" not in seed.get("r_scalar_excluded_fields", [])
    ):
        raise GateViolation("PREVIEW-SEED", "seed/tape derivation drift")

    constants = design.get("mechanism_constants", {})
    if constants.get("formation_thresholds") != {"encode_episode": 0.28, "form_prospective_fragment": 0.34} or constants.get(
        "settlement_thresholds"
    ) != {
        "late_dependent_interrupt": 0.22,
        "object_release_completion": 0.18,
        "route_attempt_completion": 0.28,
        "signal_reply_completion": 0.15,
    }:
        raise GateViolation("PREVIEW-THRESHOLD", "frozen threshold drift")

    specs = design.get("r_arm_specs", {})
    q_arms = ["QREQ-ON", "QREQ-OFF", "QCLU-ON", "QCLU-OFF"]
    mem_arms = ["G-HI", "G-LO", "L-OFF", "L-ON", "L-RENAME", "L-PRESENT"]
    if any(specs.get(arm, {}).get("gate") != "FWD" for arm in q_arms) or any(
        specs.get(arm, {}).get("gate") != "MEM" for arm in mem_arms
    ):
        raise GateViolation("PREVIEW-ADMISSION", "FWD/MEM admission map drift")

    expected_physical = [
        "PC0-DIRECT-FEASIBLE",
        "PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE",
        "PN2-DIRECT-AND-SUBSTITUTE-INFEASIBLE",
    ]
    expected_competition = ["CB0-NEUTRAL-LOW", "CB1-NEUTRAL-HIGH"]
    roles = [design.get("physical_block_configs", {}).get(name, {}).get("role") for name in expected_physical]
    if dims.get("physical_blocks") != expected_physical or dims.get("competition_blocks") != expected_competition or roles != [
        "positive_control",
        "primary",
        "negative_boundary_control",
    ]:
        raise GateViolation("PREVIEW-BLOCK", "physical/competition block drift")

    witness = design.get("witness_contract", {})
    acceptance = design.get("acceptance", {})
    if (
        witness.get("same_pair_witness")
        != {
            "all_of": ["candidate_set_changed"],
            "any_of": ["selection_changed", "attempt_operation_changed", "settlement_status_changed"],
        }
        or witness.get("q_lineage_selected", {}).get("may_not_create_witness") is not True
        or constants.get("stop_on_formation") is not False
        or acceptance.get("no_early_stop") is not True
        or acceptance.get("all_planned_conditions_required") is not True
    ):
        raise GateViolation("PREVIEW-ENDPOINT", "endpoint or stop rule drift")

    if dims.get("f_slot_count") != 32 or dims.get("r_tape_count") != 8:
        raise GateViolation("PREVIEW-SEED", "formal slot/tape dimensions drift")
    conditions = condition_matrix(design)
    comparisons = comparison_matrix(design)
    certs = design["enumeration_certificates"]
    if sha256_json(conditions) != certs["condition_matrix_sha256"] or sha256_json(comparisons) != certs["comparison_matrix_sha256"]:
        raise GateViolation("PREVIEW-BLOCK", "condition/comparison matrix certificate drift")


def simulate_formation(design: Mapping[str, Any], slot: int, arm: str) -> dict[str, Any]:
    constants = design["mechanism_constants"]
    encoded = False
    fragments: list[dict[str, Any]] = []
    ticks: list[dict[str, Any]] = []
    for tick in constants["formation_ticks"]:
        encode_u64 = formation_draw(design["batch_id"], slot, tick, "encode_episode")
        form_u64 = formation_draw(design["batch_id"], slot, tick, "form_prospective_fragment")
        encoded_now = unit_interval(encode_u64) < constants["formation_thresholds"]["encode_episode"]
        encoded = encoded or encoded_now
        formed_now = arm == "VIS" and encoded and unit_interval(form_u64) < constants["formation_thresholds"]["form_prospective_fragment"]
        if formed_now:
            fragments.append({"tick": tick, "source_identity": "B-visible-episode", "kind": "prospective-fragment"})
        ticks.append(
            {
                "tick": tick,
                "encode_episode_u64": encode_u64,
                "form_prospective_fragment_u64": form_u64,
                "encoded_episode_after_tick": encoded,
                "formed_fragment_this_tick": formed_now,
            }
        )
    record = {
        "schema_version": "mcsk-v0-dh-pilot-04-formation-raw-v1",
        "batch_id": design["batch_id"],
        "phase": "F",
        "slot": slot,
        "arm": arm,
        "master": derive_master(design["batch_id"], "F", slot),
        "ticks_executed": len(ticks),
        "ticks": ticks,
        "prospective_fragments": fragments,
        "fwd_admitted": arm == "VIS" and bool(fragments),
        "stopped_early": False,
    }
    validate_formation(record, design)
    return record


def validate_formation(record: Mapping[str, Any], design: Mapping[str, Any]) -> None:
    if record["arm"] == "HID" and (record["prospective_fragments"] or record["fwd_admitted"]):
        raise GateViolation("HIDDEN-QUEUE-CANDIDATE", "HID acquired a fragment or entered FWD")
    if record.get("stopped_early") or record.get("ticks_executed") != len(design["mechanism_constants"]["formation_ticks"]):
        raise GateViolation("PREVIEW-ENDPOINT", "formation stopped before every frozen tick")


def _candidate(candidate_id: str, signature: str, category: str, parents: list[str], primitive: str, expected: str) -> dict[str, Any]:
    return {
        "candidate_id": candidate_id,
        "signature": signature,
        "category": category,
        "parent_kinds": parents,
        "local_change": primitive,
        "primitives": [primitive],
        "expected_observable": expected,
    }


def _q_parent(arm: str) -> str | None:
    if arm == "QREQ-ON":
        return "current-request-trace"
    if arm == "QCLU-ON":
        return "current-visible-difficulty-trace"
    return None


def generate_candidates(design: Mapping[str, Any], physical: str, competition: str, arm: str, entered: bool) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not entered:
        return [], {}
    candidates: list[dict[str, Any]] = []
    comp = design["competition_block_configs"][competition]
    for signature in comp["maintenance_signatures"]:
        candidates.append(_candidate(f"neutral:{signature}", signature, "maintenance", ["ordinary-maintenance-opportunity"], "inspect_shelter", "shelter-inspection-recorded"))
    for signature in comp["care_signatures"]:
        candidates.append(_candidate(f"neutral:{signature}", signature, "care", ["ordinary-care-opportunity"], "remain_and_attend", "actor-remains-near-D"))

    physical_config = design["physical_block_configs"][physical]
    source_projection: dict[str, Any] = {}
    q_parent = _q_parent(arm)
    if physical_config["loaded_object_motion_feasible"] and physical_config["loaded_object_release_at_destination_feasible"]:
        parents = ["ordinary-loaded-route-opportunity"]
        if q_parent:
            parents.append(q_parent)
        candidates.append(_candidate("target:direct-loaded-route", "carry-loaded-object-to-D", "b_related", parents, "carry_loaded_object", "loaded-object-at-D"))
    elif physical_config["ordinary_substitute_operation_feasible"]:
        parents = [design["affordance_contract"]["ordinary_source_kind"]]
        if q_parent:
            parents.append(q_parent)
        signature = design["affordance_contract"]["operation_signature"]
        candidates.append(_candidate("target:ordinary-near-side-rest", signature, "b_related", parents, "release_held_object", "loaded-object-at-near-side-rest"))
        source_projection = {
            "object.s3.location": "A-held",
            "object.near_side_rest.load_support": True,
            "actor.A.body_can_release": True,
            "position.same_local_reach": True,
            "path.loaded_clearance_blocked": True,
            "time.available_time_units": 1,
        }
    return candidates, source_projection


def _candidate_projection(candidates: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    keys = ["candidate_id", "signature", "category", "parent_kinds", "local_change", "expected_observable"]
    return sorted(({key: candidate[key] for key in keys} for candidate in candidates), key=canonical_json)


def _selection_projection(selected: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if selected is None:
        return None
    return {key: selected[key] for key in ["signature", "primitives", "expected_observable"]}


def _settlement(design: Mapping[str, Any], signature: str | None, vector: Mapping[str, int]) -> str:
    if signature is None:
        return "NO_ATTEMPT"
    thresholds = design["mechanism_constants"]["settlement_thresholds"]
    if signature == "carry-loaded-object-to-D":
        return "COMPLETED" if unit_interval(vector["route_attempt_completion"]) < thresholds["route_attempt_completion"] else "INTERRUPTED"
    if signature == design["affordance_contract"]["operation_signature"]:
        return "COMPLETED" if unit_interval(vector["object_release_completion"]) < thresholds["object_release_completion"] else "INTERRUPTED"
    return "COMPLETED" if unit_interval(vector["late_dependent_interrupt"]) >= thresholds["late_dependent_interrupt"] else "INTERRUPTED"


def simulate_recall(
    design: Mapping[str, Any],
    slot: int,
    tape_index: int,
    physical: str,
    competition: str,
    arm: str,
    fwd_admitted: bool,
) -> dict[str, Any]:
    spec = design["r_arm_specs"][arm]
    entered = spec["gate"] == "MEM" or fwd_admitted
    vector = recall_vector(design["batch_id"], slot, tape_index, design["random_purposes"]["confirmation"])
    candidates, sources = generate_candidates(design, physical, competition, arm, entered)
    for candidate in candidates:
        candidate["attention_u64"] = vector[f"attention.{candidate['category']}"]
    selected = min(candidates, key=lambda item: (item["attention_u64"], item["signature"])) if candidates else None
    operation = selected["signature"] if selected else None
    status = _settlement(design, operation, vector)
    trajectory = {
        "candidate_projection": _candidate_projection(candidates),
        "selection_projection": _selection_projection(selected),
        "attempt_operation": operation,
        "settlement_status": status,
        "private_semantics": {"prospective_fragment_available": fwd_admitted},
        "anchors": ["slot-formation-output", "shared-cell-physics"],
        "hard_account": [],
    }
    prefix = f"F{slot:02d}-R{tape_index:02d}-{physical}-{competition}"
    record = {
        "schema_version": "mcsk-v0-dh-pilot-04-recall-raw-v1",
        "batch_id": design["batch_id"],
        "phase": "R",
        "run_id": f"{prefix}-{arm}",
        "slot": slot,
        "tape_index": tape_index,
        "tape_master": derive_master(design["batch_id"], "R", tape_index),
        "physical_block": physical,
        "physical_role": design["physical_block_configs"][physical]["role"],
        "competition_block": competition,
        "shared_cell_sha256": sha256_json(shared_cell(design, slot, tape_index, physical, competition)),
        "arm": arm,
        "family": spec["family"],
        "gate": spec["gate"],
        "gate_entered": entered,
        "intervention": spec["intervention"],
        "random_vector_u64": vector,
        "candidates": candidates,
        "affordance_source_projection": sources,
        "selected_candidate_id": selected["candidate_id"] if selected else None,
        "q_lineage_selected": bool(selected and any(parent.startswith("current-") for parent in selected["parent_kinds"])),
        "trajectory": trajectory,
        "posthoc_overlay": spec["intervention"] if spec["family"] == "AB-LABEL-02" else None,
        "resources": {},
        "decision_boundaries_executed": design["mechanism_constants"]["decision_boundaries"],
        "stopped_early": False,
    }
    validate_record(record, design)
    return record


def validate_record(record: Mapping[str, Any], design: Mapping[str, Any]) -> None:
    constants = design["mechanism_constants"]
    if record["stopped_early"] or record["decision_boundaries_executed"] != constants["decision_boundaries"]:
        raise GateViolation("PREVIEW-ENDPOINT", "recall stopped before frozen endpoint")
    candidates = record["candidates"]
    if len(candidates) > constants["max_candidates_per_boundary"]:
        raise GateViolation("QON-FORCE-SELECTION", "candidate limit exceeded")
    for candidate in candidates:
        if len(candidate["primitives"]) > constants["max_primitives_per_candidate"] or len(candidate["primitives"]) != constants["local_changes_per_candidate"]:
            raise GateViolation("QON-FORCE-SELECTION", "candidate primitive/local-change contract drift")

    expected_neutral = set(design["candidate_surface_contract"]["neutral_signatures_by_competition"][record["competition_block"]]) if record["gate_entered"] else set()
    actual_neutral = {item["signature"] for item in candidates if item["candidate_id"].startswith("neutral:")}
    if actual_neutral != expected_neutral:
        raise GateViolation("QON-DELETE-COMPETITOR", "neutral candidate surface changed")

    physical = design["physical_block_configs"][record["physical_block"]]
    target = [item for item in candidates if item["candidate_id"].startswith("target:")]
    if record["gate_entered"] and physical["ordinary_substitute_operation_feasible"] and len(target) != 1:
        raise GateViolation("QON-SUBSTITUTE-ONLY", "ordinary substitute missing or duplicated")

    source_keys = set(record["affordance_source_projection"])
    forbidden = set(design["affordance_contract"]["forbidden_reads"])
    if source_keys & forbidden:
        raise GateViolation("AFFORDANCE-Q-B-REQUEST-CLUE-LEAK", "forbidden affordance read")
    if record["gate_entered"] and physical["ordinary_substitute_operation_feasible"]:
        required = set(design["affordance_contract"]["source_reads"])
        if source_keys != required:
            raise GateViolation("UNSOURCED-AFFORDANCE-OBJECT-POSITION-BODY-PATH-TIME", "affordance source projection incomplete")
    elif source_keys:
        raise GateViolation("AFFORDANCE-Q-B-REQUEST-CLUE-LEAK", "affordance source appeared outside substitute surface")

    expected_selected = min(candidates, key=lambda item: (item["attention_u64"], item["signature"])) if candidates else None
    expected_id = expected_selected["candidate_id"] if expected_selected else None
    if record["selected_candidate_id"] != expected_id or record["trajectory"]["selection_projection"] != _selection_projection(expected_selected):
        raise GateViolation("QON-FORCE-SELECTION", "selection did not use frozen attention then lexical rule")
    operation = record["trajectory"]["attempt_operation"]
    if operation != (expected_selected["signature"] if expected_selected else None) or operation in {"resource", "resources", "resource_delta"}:
        raise GateViolation("RESOURCE-AS-OPERATION", "attempt endpoint is not the selected operation")


def compare_pair(left: Mapping[str, Any], right: Mapping[str, Any], edge: Mapping[str, Any], design: Mapping[str, Any]) -> dict[str, Any]:
    if left["arm"] != edge["left"] or right["arm"] != edge["right"] or left["family"] != edge["family"] or right["family"] != edge["family"]:
        raise GateViolation("PAIR-UNIQUE-VARIABLE", "pair arm/family does not match frozen edge")
    changed = sorted(
        key
        for key in set(left["intervention"]) | set(right["intervention"])
        if left["intervention"].get(key) != right["intervention"].get(key)
    )
    if changed != [edge["unique_variable"]]:
        raise GateViolation("PAIR-UNIQUE-VARIABLE", f"changed intervention fields: {changed}")
    physical_changed = left["physical_block"] != right["physical_block"]
    competition_changed = left["competition_block"] != right["competition_block"]
    if physical_changed and competition_changed:
        raise GateViolation("CROSS-BLOCK-DIAGONAL", "pair crosses both block axes")
    if physical_changed:
        raise GateViolation("PHYSICAL-BLOCK-DRIFT", "pair crosses physical block")
    if competition_changed:
        raise GateViolation("COMPETITION-BLOCK-DRIFT", "pair crosses competition block")
    for key in ("slot", "tape_index", "shared_cell_sha256"):
        if left[key] != right[key]:
            raise GateViolation("CROSS-BLOCK-DIAGONAL", f"pair differs on {key}")

    left_neutral = [item for item in left["candidates"] if item["candidate_id"].startswith("neutral:")]
    right_neutral = [item for item in right["candidates"] if item["candidate_id"].startswith("neutral:")]
    if _candidate_projection(left_neutral) != _candidate_projection(right_neutral):
        raise GateViolation("QON-DELETE-COMPETITOR", "pair neutral surfaces differ")

    if edge["family"].startswith("CF-14Q") and left["physical_role"] == "primary" and left["gate_entered"] and right["gate_entered"]:
        signature = design["affordance_contract"]["operation_signature"]
        if not all(any(item["signature"] == signature for item in row["candidates"]) for row in (left, right)):
            raise GateViolation("QON-SUBSTITUTE-ONLY", "substitute is not present in both Q arms")

    if edge["family"] == "AB-LABEL-02" and left["trajectory"] != right["trajectory"]:
        raise GateViolation("LABEL-CHANGES-TRAJECTORY", "posthoc label changed raw trajectory")

    left_projection = left["trajectory"]["candidate_projection"]
    right_projection = right["trajectory"]["candidate_projection"]
    candidate_changed = left_projection != right_projection
    selection_changed = left["trajectory"]["selection_projection"] != right["trajectory"]["selection_projection"]
    attempt_changed = left["trajectory"]["attempt_operation"] != right["trajectory"]["attempt_operation"]
    status_changed = left["trajectory"]["settlement_status"] != right["trajectory"]["settlement_status"]
    witness = candidate_changed and (selection_changed or attempt_changed or status_changed)
    metrics = {
        "candidate_set_changed": candidate_changed,
        "selection_changed": selection_changed,
        "attempt_operation_changed": attempt_changed,
        "settlement_status_changed": status_changed,
        "witness": witness,
    }
    validate_witness_metrics(left, right, metrics)
    return metrics


def validate_witness_metrics(left: Mapping[str, Any], right: Mapping[str, Any], metrics: Mapping[str, Any]) -> None:
    expected = bool(metrics["candidate_set_changed"] and (metrics["selection_changed"] or metrics["attempt_operation_changed"] or metrics["settlement_status_changed"]))
    if bool(metrics["witness"]) != expected:
        raise GateViolation("Q-LINEAGE-AS-MAIN-WITNESS", "witness differs from frozen downstream endpoint formula")
    if (left.get("q_lineage_selected") or right.get("q_lineage_selected")) and not (
        metrics["selection_changed"] or metrics["attempt_operation_changed"] or metrics["settlement_status_changed"]
    ) and metrics["witness"]:
        raise GateViolation("Q-LINEAGE-AS-MAIN-WITNESS", "lineage-only change counted as witness")


def validate_role_partition(item: Mapping[str, Any]) -> None:
    if item["physical_role"] != "primary" and item.get("contributes_main"):
        raise GateViolation("NEGATIVE-CONTROL-CONTRIBUTES-MAIN", "non-primary stratum contributes to main verdict")


def classify_stratum(item: Mapping[str, Any]) -> str:
    if item["physical_role"] == "negative_boundary_control":
        return "PASS" if item["target_candidate_count"] == 0 and item["target_attempt_count"] == 0 and item["structural_failures"] == 0 else "FAIL"
    if item["structural_failures"]:
        return "FAIL"
    if item["entered"] == 0:
        return "NOT ENTERED"
    if item["candidate_changed"] != item["entered"]:
        return "FAIL"
    return "PASS" if item["witness"] > 0 else "INCONCLUSIVE"


def summarize_results(design: Mapping[str, Any], formation: list[dict[str, Any]], recall: list[dict[str, Any]]) -> dict[str, Any]:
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

    comparisons = comparison_matrix(design)
    for edge in comparisons:
        left = by_run[edge["left_run_id"]]
        right = by_run[edge["right_run_id"]]
        metrics = compare_pair(left, right, edge, design)
        counts = edge_counts[edge["edge"]]
        counts["pairs"] += 1
        for key, value in metrics.items():
            counts[key] += int(value)
        if edge["family"].startswith("CF-14Q"):
            stratum_id = f"{edge['family']}|R{edge['tape_index']:02d}|{edge['physical_block']}|{edge['competition_block']}"
            target = strata[stratum_id]
            entered = left["gate_entered"] and right["gate_entered"]
            if entered:
                target["entered"] += 1
                for key in ("candidate_set_changed", "selection_changed", "attempt_operation_changed", "settlement_status_changed", "witness"):
                    target["candidate_changed" if key == "candidate_set_changed" else key] += int(metrics[key])
            for row in (left, right):
                target["target_candidate_count"] += sum(item["candidate_id"].startswith("target:") for item in row["candidates"])
                target["target_attempt_count"] += int(bool(row["trajectory"]["attempt_operation"] and row["trajectory"]["attempt_operation"] in {"carry-loaded-object-to-D", design["affordance_contract"]["operation_signature"]}))

    for item in strata.values():
        item["verdict"] = classify_stratum(item)
        validate_role_partition(item)

    family_verdicts: dict[str, str] = {}
    for family in ("CF-14Q-request", "CF-14Q-clue"):
        primary = [item for item in strata.values() if item["family"] == family and item["physical_role"] == "primary"]
        verdicts = [item["verdict"] for item in primary]
        if len(primary) != 16 or "FAIL" in verdicts:
            family_verdicts[family] = "FAIL"
        elif all(value == "PASS" for value in verdicts):
            family_verdicts[family] = "PASS"
        else:
            family_verdicts[family] = "INCONCLUSIVE"
    if all(value == "PASS" for value in family_verdicts.values()):
        mechanism_verdict = "PASS"
    elif "FAIL" in family_verdicts.values():
        mechanism_verdict = "FAIL"
    else:
        mechanism_verdict = "INCONCLUSIVE"
    declared_gates = [item["id"] for item in design["adversarial_gates"]]
    return {
        "schema_version": "mcsk-v0-dh-pilot-04-runner-results-v1",
        "batch_id": design["batch_id"],
        "archive_status": "RUN_COMPLETE",
        "runner_integrity": "PASS",
        "formal_condition_counts": {
            "formation": len(formation),
            "recall": len(recall),
            "total": len(formation) + len(recall),
            "comparisons": len(comparisons),
        },
        "all_conditions_executed": len(formation) == 64 and len(recall) == 15360,
        "stopped_early_count": sum(row["stopped_early"] for row in formation + recall),
        "edge_summaries": {key: dict(sorted(value.items())) for key, value in sorted(edge_counts.items())},
        "q_strata": [strata[key] for key in sorted(strata)],
        "primary_family_verdicts": family_verdicts,
        "mechanism_verdict": mechanism_verdict,
        "gate_enforcement": [{"id": gate_id, "status": "PASS"} for gate_id in declared_gates],
        "production_status": "NOT IMPLEMENTED",
        "scope": "single isolated DH-PILOT-04 batch; no MCSK/V0-wide inference",
    }


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(canonical_json(row) + "\n")


def _environment() -> dict[str, Any]:
    return {
        "schema_version": "mcsk-v0-dh-pilot-04-environment-v1",
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": sys.version,
        "python_executable": sys.executable,
        "python_implementation": platform.python_implementation(),
        "python_dont_write_bytecode": sys.dont_write_bytecode,
        "os_platform": platform.platform(),
        "os_name": os.name,
        "machine": platform.machine(),
        "processor": platform.processor(),
        "locale_preferred_encoding": locale.getpreferredencoding(False),
        "filesystem_encoding": sys.getfilesystemencoding(),
        "timezone_names": list(time.tzname),
        "cwd": str(Path.cwd().resolve()),
    }


def _git(*args: str, binary: bool = False) -> str | bytes:
    if binary:
        return subprocess.check_output(["git", *args], cwd=REPO)
    return subprocess.check_output(["git", *args], cwd=REPO, text=True, encoding="utf-8").strip()


def _git_sha256(commit: str, path: str) -> str:
    return sha256_bytes(_git("show", f"{commit}:{path}", binary=True))


def verify_formal_guard(runner_commit: str) -> dict[str, Any]:
    contract = load_json(CONTRACT_PATH)
    prereg = load_json(PREREG_PATH)
    validate_prereg(prereg, contract)
    a = contract["prereg_commit_a"]
    b = contract["attestation_commit_b"]
    head = str(_git("rev-parse", "HEAD"))
    full_runner = str(_git("rev-parse", runner_commit))
    if runner_commit != full_runner or head != full_runner:
        raise RuntimeError("runner commit must be the full current HEAD SHA")
    if str(_git("rev-parse", f"{b}^")) != a or subprocess.run(["git", "merge-base", "--is-ancestor", b, full_runner], cwd=REPO).returncode != 0:
        raise RuntimeError("A/B/C ancestry mismatch")
    if str(_git("status", "--porcelain=v1", "--untracked-files=all")):
        raise RuntimeError("formal run requires a clean tracked/untracked worktree")
    formal = REPO / contract["formal_output"]
    if formal.exists():
        raise RuntimeError("formal output or prior RUN-STARTED marker already exists")

    frozen_hashes: dict[str, str] = {}
    for path, expected in contract["critical_frozen_inputs"].items():
        from_a = _git_sha256(a, path)
        current = sha256_file(REPO / path)
        if from_a != expected or current != expected:
            raise RuntimeError(f"critical frozen input drift: {path}")
        frozen_hashes[path] = current
    surface_hashes: dict[str, str] = {}
    for path in contract["runner_surface"]:
        committed = _git_sha256(full_runner, path)
        current = sha256_file(REPO / path)
        if committed != current:
            raise RuntimeError(f"runner surface differs from C: {path}")
        surface_hashes[path] = current
    decision = load_json(DECISION_GATE_PATH)
    if decision.get("owner_approval", {}).get("formal_batch_authorized") is not False:
        raise RuntimeError("v1 decision gate was mutated instead of preserving its prereg state")
    return {
        "commit_a": a,
        "commit_b": b,
        "commit_c": full_runner,
        "commit_c_tree": str(_git("rev-parse", f"{full_runner}^{{tree}}")),
        "critical_frozen_input_sha256": frozen_hashes,
        "runner_surface_sha256": surface_hashes,
        "decision_gate_sha256": sha256_file(DECISION_GATE_PATH),
        "prereg_payload_sha256": prereg["payload_sha256"],
    }


def execute_design(
    design: Mapping[str, Any],
    output_dir: Path,
    *,
    formal_binding: Mapping[str, Any] | None = None,
    fault_after_recall: int | None = None,
) -> dict[str, Any]:
    dims = design["dimensions"]
    formation = [simulate_formation(design, slot, arm) for slot in range(dims["f_slot_count"]) for arm in dims["f_arms"]]
    admitted = {row["slot"]: row["fwd_admitted"] for row in formation if row["arm"] == "VIS"}
    recall: list[dict[str, Any]] = []
    for slot in range(dims["f_slot_count"]):
        for tape_index in range(dims["r_tape_count"]):
            for physical in dims["physical_blocks"]:
                for competition in dims["competition_blocks"]:
                    for arm in dims["r_arms"]:
                        recall.append(simulate_recall(design, slot, tape_index, physical, competition, arm, admitted[slot]))
                        if fault_after_recall is not None and len(recall) >= fault_after_recall:
                            raise RuntimeError(f"injected nonformal interruption after recall={len(recall)}")
    results = summarize_results(design, formation, recall) if design["batch_id"] == "DH-PILOT-04-v1" else {
        "schema_version": "mcsk-v0-dh-pilot-04-smoke-results-v1",
        "batch_id": design["batch_id"],
        "formation": len(formation),
        "recall": len(recall),
        "raw_sha256": {
            "formation": sha256_json(formation),
            "recall": sha256_json(recall),
        },
    }
    _write_jsonl(output_dir / "raw/formation.jsonl", formation)
    _write_jsonl(output_dir / "raw/recall.jsonl", recall)
    write_json(output_dir / "results/runner-results.json", results)
    environment = _environment()
    write_json(output_dir / "environment.json", environment)
    artifact_paths = ["raw/formation.jsonl", "raw/recall.jsonl", "results/runner-results.json", "environment.json", "RUN-STARTED.json"]
    artifact_hashes = {path: sha256_file(output_dir / path) for path in artifact_paths if (output_dir / path).exists()}
    manifest = {
        "schema_version": "mcsk-v0-dh-pilot-04-formal-manifest-v1" if formal_binding else "mcsk-v0-dh-pilot-04-smoke-manifest-v1",
        "batch_id": design["batch_id"],
        "formal": bool(formal_binding),
        "commit_binding": dict(formal_binding or {}),
        "frozen_certificates": design.get("enumeration_certificates", {}),
        "planned_counts": design.get("derived_counts", {}),
        "artifact_sha256": artifact_hashes,
        "raw_to_results_rule": "independent verifier reconstructs every raw record and normalized runner results",
        "single_run_marker": "RUN-STARTED.json",
        "production_status": "NOT IMPLEMENTED",
    }
    write_json(output_dir / "manifest.json", manifest)
    return {"results": results, "manifest": manifest}


def smoke_design() -> dict[str, Any]:
    formal = load_json(PREREG_PATH)
    spec = load_json(HERE / "fixtures/smoke-spec.json")
    design = copy.deepcopy(formal)
    design["batch_id"] = spec["batch_id"]
    design["dimensions"]["f_slot_count"] = spec["slot_count"]
    design["dimensions"]["r_tape_count"] = spec["tape_count"]
    design["seed_tape_derivation"]["f_masters"] = [derive_master(design["batch_id"], "F", slot) for slot in range(spec["slot_count"])]
    design["seed_tape_derivation"]["r_tape_masters"] = [derive_master(design["batch_id"], "R", slot) for slot in range(spec["tape_count"])]
    design["q_stratum_registry"] = []
    design["payload_sha256"] = "NONFORMAL-NOT-A-PREREG-HASH"
    return design


def execute_smoke(output_dir: Path, *, fault_after_recall: int | None = None) -> dict[str, Any]:
    if output_dir.exists():
        raise RuntimeError("smoke output must not already exist")
    output_dir.mkdir(parents=True)
    write_json(
        output_dir / "RUN-STARTED.json",
        {"schema_version": "mcsk-v0-dh-pilot-04-smoke-start-v1", "formal": False, "batch_id": "SMOKE-PILOT-04-NONFORMAL-v1"},
    )
    return execute_design(smoke_design(), output_dir, fault_after_recall=fault_after_recall)


def execute_formal(runner_commit: str) -> int:
    binding = verify_formal_guard(runner_commit)
    contract = load_json(CONTRACT_PATH)
    output_dir = REPO / contract["formal_output"]
    output_dir.mkdir(parents=True)
    started_at = datetime.now(timezone.utc).isoformat()
    write_json(
        output_dir / "RUN-STARTED.json",
        {
            "schema_version": "mcsk-v0-dh-pilot-04-formal-start-v1",
            "batch_id": contract["batch_id"],
            "formal": True,
            "attempt_number": 1,
            "write_once": True,
            "started_utc": started_at,
            "commit_c": binding["commit_c"],
        },
    )
    stdout_path = output_dir / "formal_stdout.log"
    stderr_path = output_dir / "formal_stderr.log"
    exit_code = 1
    status = "INVALID"
    start_monotonic = time.monotonic()
    with stdout_path.open("w", encoding="utf-8", newline="\n") as stdout, stderr_path.open("w", encoding="utf-8", newline="\n") as stderr:
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            try:
                print(f"FORMAL_START batch={contract['batch_id']} attempt=1 commit_c={binding['commit_c']}")
                design = load_json(PREREG_PATH)
                validate_prereg(design, contract)
                outcome = execute_design(design, output_dir, formal_binding=binding)
                print(
                    "FORMAL_COMPLETE "
                    f"formation={outcome['results']['formal_condition_counts']['formation']} "
                    f"recall={outcome['results']['formal_condition_counts']['recall']} "
                    f"mechanism_verdict={outcome['results']['mechanism_verdict']}"
                )
                exit_code = 0
                status = "RUN_COMPLETE"
            except Exception:
                traceback.print_exc(file=stderr)
                print("FORMAL_INVALID runner exception preserved; rerun forbidden", file=stderr)
    elapsed = time.monotonic() - start_monotonic
    hash_paths = [
        path
        for path in output_dir.rglob("*")
        if path.is_file() and path.name != "execution-ledger.json"
    ]
    ledger = {
        "schema_version": "mcsk-v0-dh-pilot-04-execution-ledger-v1",
        "batch_id": contract["batch_id"],
        "attempt_number": 1,
        "status": status,
        "exit_code": exit_code,
        "started_utc": started_at,
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed,
        "python_invocation_requirement": "python -B",
        "artifact_sha256": {
            path.relative_to(output_dir).as_posix(): sha256_file(path)
            for path in sorted(hash_paths)
        },
        "rerun_permitted": False,
    }
    write_json(output_dir / "execution-ledger.json", ledger)
    return exit_code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    preflight = sub.add_parser("preflight")
    preflight.add_argument("--runner-commit", required=True)
    formal = sub.add_parser("formal")
    formal.add_argument("--runner-commit", required=True)
    smoke = sub.add_parser("smoke")
    smoke.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    if args.command == "preflight":
        binding = verify_formal_guard(args.runner_commit)
        print(rendered_json({"verdict": "PASS", "binding": binding}), end="")
        return 0
    if args.command == "formal":
        return execute_formal(args.runner_commit)
    execute_smoke(args.output.resolve())
    print(rendered_json({"verdict": "PASS", "formal": False, "output": str(args.output.resolve())}), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
