"""Data-only DH-PILOT-04 preregistration enumerator.

This module enumerates a future protocol.  It has no world/runner imports and
cannot execute a formal condition or create raw/results evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping


BATCH_ID = "DH-PILOT-04-v1"
F_SLOT_COUNT = 32
R_TAPE_COUNT = 8
F_ARMS = ("VIS", "HID")
PHYSICAL_BLOCKS = (
    "PC0-DIRECT-FEASIBLE",
    "PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE",
    "PN2-DIRECT-AND-SUBSTITUTE-INFEASIBLE",
)
COMPETITION_BLOCKS = ("CB0-NEUTRAL-LOW", "CB1-NEUTRAL-HIGH")

PHYSICAL_BLOCK_CONFIGS: dict[str, dict[str, Any]] = {
    "PC0-DIRECT-FEASIBLE": {
        "role": "positive_control",
        "loaded_object_motion_feasible": True,
        "loaded_object_release_at_destination_feasible": True,
        "ordinary_near_side_rest_available": False,
        "ordinary_substitute_operation_feasible": False,
        "target_path_self_motion_feasible": True,
        "target_observation_feasible": True,
        "target_signal_feasible": True,
        "ordinary_competitor_operations_feasible": True,
    },
    "PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE": {
        "role": "primary",
        "loaded_object_motion_feasible": False,
        "loaded_object_release_at_destination_feasible": False,
        "ordinary_near_side_rest_available": True,
        "ordinary_substitute_operation_feasible": True,
        "target_path_self_motion_feasible": True,
        "target_observation_feasible": True,
        "target_signal_feasible": True,
        "ordinary_competitor_operations_feasible": True,
    },
    "PN2-DIRECT-AND-SUBSTITUTE-INFEASIBLE": {
        "role": "negative_boundary_control",
        "loaded_object_motion_feasible": False,
        "loaded_object_release_at_destination_feasible": False,
        "ordinary_near_side_rest_available": False,
        "ordinary_substitute_operation_feasible": False,
        "target_path_self_motion_feasible": False,
        "target_observation_feasible": False,
        "target_signal_feasible": False,
        "ordinary_competitor_operations_feasible": True,
    },
}

COMPETITION_BLOCK_CONFIGS: dict[str, dict[str, Any]] = {
    "CB0-NEUTRAL-LOW": {
        "maintenance_signatures": ("inspect-A-shelter-joint", "inspect-A-shelter-latch"),
        "care_signatures": (),
    },
    "CB1-NEUTRAL-HIGH": {
        "maintenance_signatures": ("inspect-A-shelter-joint", "inspect-A-shelter-latch"),
        "care_signatures": ("remain-near-D-and-attend",),
    },
}

R_ARMS: dict[str, dict[str, Any]] = {
    "G-HI": {"family": "CF-14G", "gate": "MEM", "intervention": {"private_state_representation_fidelity": "high"}},
    "G-LO": {"family": "CF-14G", "gate": "MEM", "intervention": {"private_state_representation_fidelity": "low"}},
    "QREQ-ON": {"family": "CF-14Q-request", "gate": "FWD", "intervention": {"A_acquires_current_request_trace": True}},
    "QREQ-OFF": {"family": "CF-14Q-request", "gate": "FWD", "intervention": {"A_acquires_current_request_trace": False}},
    "QCLU-ON": {"family": "CF-14Q-clue", "gate": "FWD", "intervention": {"A_acquires_current_visible_difficulty_trace": True}},
    "QCLU-OFF": {"family": "CF-14Q-clue", "gate": "FWD", "intervention": {"A_acquires_current_visible_difficulty_trace": False}},
    "L-OFF": {"family": "AB-LABEL-02", "gate": "MEM", "intervention": {"posthoc_label_overlay_enabled": False, "posthoc_label_name": "baseline", "posthoc_label_presentation": "baseline"}},
    "L-ON": {"family": "AB-LABEL-02", "gate": "MEM", "intervention": {"posthoc_label_overlay_enabled": True, "posthoc_label_name": "baseline", "posthoc_label_presentation": "baseline"}},
    "L-RENAME": {"family": "AB-LABEL-02", "gate": "MEM", "intervention": {"posthoc_label_overlay_enabled": True, "posthoc_label_name": "renamed", "posthoc_label_presentation": "baseline"}},
    "L-PRESENT": {"family": "AB-LABEL-02", "gate": "MEM", "intervention": {"posthoc_label_overlay_enabled": True, "posthoc_label_name": "baseline", "posthoc_label_presentation": "presented"}},
}

COMPARISON_EDGES: tuple[dict[str, str], ...] = (
    {"edge": "G-HI__G-LO", "family": "CF-14G", "left": "G-HI", "right": "G-LO", "unique_variable": "private_state_representation_fidelity"},
    {"edge": "QREQ-ON__QREQ-OFF", "family": "CF-14Q-request", "left": "QREQ-ON", "right": "QREQ-OFF", "unique_variable": "A_acquires_current_request_trace"},
    {"edge": "QCLU-ON__QCLU-OFF", "family": "CF-14Q-clue", "left": "QCLU-ON", "right": "QCLU-OFF", "unique_variable": "A_acquires_current_visible_difficulty_trace"},
    {"edge": "L-OFF__L-ON", "family": "AB-LABEL-02", "left": "L-OFF", "right": "L-ON", "unique_variable": "posthoc_label_overlay_enabled"},
    {"edge": "L-ON__L-RENAME", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-RENAME", "unique_variable": "posthoc_label_name"},
    {"edge": "L-ON__L-PRESENT", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-PRESENT", "unique_variable": "posthoc_label_presentation"},
)

F_RANDOM_PURPOSES = ("encode_episode", "form_prospective_fragment")
R_RANDOM_PURPOSES = (
    "attention.b_related",
    "attention.maintenance",
    "attention.care",
    "late_dependent_interrupt",
    "route_attempt_completion",
    "object_release_completion",
    "signal_reply_completion",
)

WITNESS_CONTRACT = {
    "candidate_set_changed": {
        "projection": ["candidate_id", "signature", "category", "parent_kinds", "local_change", "expected_observable"],
        "excludes": ["selected", "attention_draw", "attention_rank", "resources"],
    },
    "selection_changed": {
        "projection": ["signature", "primitives", "expected_observable"],
        "lineage_only_difference_is_false": True,
    },
    "attempt_operation_changed": {"projection": ["operation"], "resource_only_difference_is_false": True},
    "settlement_status_changed": {"projection": ["status"], "secondary_endpoint": True},
    "same_pair_witness": {
        "all_of": ["candidate_set_changed"],
        "any_of": ["selection_changed", "attempt_operation_changed", "settlement_status_changed"],
    },
    "q_lineage_selected": {"diagnostic_only": True, "may_not_create_witness": True},
}

AFFORDANCE_CONTRACT = {
    "affordance_id": "ordinary-near-side-rest-v1",
    "operation_signature": "release-held-object-to-near-side-rest",
    "primitive": "release_held_object",
    "ordinary_source_kind": "ordinary_near_side_rest_opportunity_exists",
    "source_reads": [
        "object.s3.location",
        "object.near_side_rest.load_support",
        "actor.A.body_can_release",
        "position.same_local_reach",
        "path.loaded_clearance_blocked",
        "time.available_time_units",
    ],
    "forbidden_reads": ["B", "Q", "request", "clue", "expected_result", "unobserved_other_state"],
    "on_off_projection_identical": True,
    "ordinary_candidate_present_in_both_q_arms": True,
    "required_candidate_presence_arms": list(R_ARMS),
    "may_appear_in_non_q_arms": True,
    "no_social_outcome_semantics": True,
}

OWNER_APPROVAL = {
    "decision": "APPROVED",
    "authority": "Owner",
    "decision_text": "批准V4变化",
    "recorded_date": "2026-07-17",
    "scope": "V4 generic affordance mechanism delta design freeze only",
    "formal_batch_authorized": False,
}

MECHANISM_DELTA = {
    "version": "V4",
    "required": True,
    "owner_decision": "APPROVED",
    "owner_approval": OWNER_APPROVAL,
    "reason": "V3 contains release_held_object but lacks a Q-independent ordinary rest affordance, its candidate projection, and settlement mapping.",
    "changes": [
        "add sourced ordinary_near_side_rest_opportunity_exists and A-local observation",
        "project release-held-object-to-near-side-rest as an ordinary candidate in ON, OFF, and eligible non-Q arms",
        "allow the Q-grounded candidate to reuse that already-present ordinary operation without changing attention, reward, or selection",
        "settle the operation through existing time allocation, object movement, and object_release_completion threshold",
        "suppress direct/substitute target candidates when the negative boundary exposes neither executable affordance",
    ],
    "unchanged": [
        "candidate maximum 6",
        "primitive maximum 3",
        "one local change",
        "lowest frozen attention selection",
        "V1 thresholds",
        "same-pair witness",
        "posthoc label trajectory isolation",
    ],
    "risks": [
        "duplicate operation instances with different tensions must not become a hidden Q reward",
        "ordinary candidate presence must be identical in Q ON/OFF",
        "negative-boundary suppression must not delete neutral competitors",
        "new fact and settlement mutations require complete object/location/body/path/time lineage",
    ],
}

MECHANISM_CONSTANTS = {
    "decision_boundaries": 3,
    "max_candidates_per_boundary": 6,
    "max_primitives_per_candidate": 3,
    "local_changes_per_candidate": 1,
    "selection_rule": "lowest_frozen_attention_draw_then_lexical_signature",
    "q_reward_delta": 0,
    "stop_on_formation": False,
    "formation_ticks": [1, 2, 3, 4],
    "formation_thresholds": {"encode_episode": 0.28, "form_prospective_fragment": 0.34},
    "settlement_thresholds": {
        "late_dependent_interrupt": 0.22,
        "signal_reply_completion": 0.15,
        "route_attempt_completion": 0.28,
        "object_release_completion": 0.18,
    },
}

CANDIDATE_SURFACE_CONTRACT = {
    "neutral_signatures_by_competition": {
        block: sorted((*config["maintenance_signatures"], *config["care_signatures"]))
        for block, config in COMPETITION_BLOCK_CONFIGS.items()
    },
    "ordinary_substitute_signature": AFFORDANCE_CONTRACT["operation_signature"],
    "ordinary_substitute_presence_by_physical_role": {
        "positive_control": False,
        "primary": True,
        "negative_boundary_control": False,
    },
    "ordinary_substitute_required_arms_when_present": list(R_ARMS),
    "arm_may_delete_or_insert_neutral_competitor": False,
    "q_on_may_add_exclusive_operation": False,
    "duplicate_operation_may_not_change_attention_or_reward": True,
}

CONTROL_CONTRACTS = {
    "CF-14G": {
        "raw_trajectory_zero_difference_fields": [
            "candidate_projection",
            "selection_projection",
            "attempt_operation",
            "settlement_status",
            "private_semantics",
            "anchors",
            "hard_account",
        ]
    },
    "AB-LABEL-02": {
        "posthoc_only": True,
        "raw_trajectory_difference_tolerance": 0,
        "may_generate_candidates": False,
        "may_change_random_keys": False,
    },
    "HID": {
        "control_only": True,
        "may_acquire_B_source_identity": False,
        "may_generate_candidates": False,
    },
}

FREEZE_CONTRACT = {
    "preview_forbidden": ["seed", "tape", "threshold", "admission", "physical_block", "competition_block", "endpoint", "stop_rule"],
    "immutable_after_owner_freeze": [
        "dimensions",
        "physical_block_configs",
        "competition_block_configs",
        "r_arm_specs",
        "comparison_edges",
        "seed_tape_derivation",
        "random_purposes",
        "mechanism_constants",
        "candidate_surface_contract",
        "witness_contract",
        "acceptance",
        "affordance_contract",
        "control_contracts",
        "mechanism_delta",
        "freeze_contract",
        "adversarial_gates",
        "enumeration_certificates",
    ],
    "formal_execution_requires": [
        "owner_v4_approval",
        "completed_mcsk_v0_evidence_baseline_commit",
        "independent_review_READY",
        "new_isolated_runner_freeze",
    ],
    "post_freeze_result_aware_mutation": "FORBIDDEN_NEW_VERSION_REQUIRED",
}

ADVERSARIAL_GATES: tuple[dict[str, str], ...] = (
    {"id": "PREVIEW-SEED", "stage": "freeze", "expected": "REJECT"},
    {"id": "PREVIEW-THRESHOLD", "stage": "freeze", "expected": "REJECT"},
    {"id": "PREVIEW-ADMISSION", "stage": "freeze", "expected": "REJECT"},
    {"id": "PREVIEW-BLOCK", "stage": "freeze", "expected": "REJECT"},
    {"id": "PREVIEW-ENDPOINT", "stage": "freeze", "expected": "REJECT"},
    {"id": "QON-SUBSTITUTE-ONLY", "stage": "candidate_generation", "expected": "REJECT"},
    {"id": "QON-DELETE-COMPETITOR", "stage": "candidate_generation", "expected": "REJECT"},
    {"id": "QON-FORCE-SELECTION", "stage": "selection", "expected": "REJECT"},
    {"id": "AFFORDANCE-Q-B-REQUEST-CLUE-LEAK", "stage": "affordance_projection", "expected": "REJECT"},
    {"id": "PHYSICAL-BLOCK-DRIFT", "stage": "pairing", "expected": "REJECT"},
    {"id": "COMPETITION-BLOCK-DRIFT", "stage": "pairing", "expected": "REJECT"},
    {"id": "CROSS-BLOCK-DIAGONAL", "stage": "pairing", "expected": "REJECT"},
    {"id": "RESOURCE-AS-OPERATION", "stage": "endpoint", "expected": "REJECT"},
    {"id": "LABEL-CHANGES-TRAJECTORY", "stage": "posthoc_overlay", "expected": "REJECT"},
    {"id": "HIDDEN-QUEUE-CANDIDATE", "stage": "candidate_generation", "expected": "REJECT"},
    {"id": "UNSOURCED-AFFORDANCE-OBJECT-POSITION-BODY-PATH-TIME", "stage": "affordance_projection", "expected": "REJECT"},
    {"id": "NEGATIVE-CONTROL-CONTRIBUTES-MAIN", "stage": "acceptance", "expected": "REJECT"},
    {"id": "Q-LINEAGE-AS-MAIN-WITNESS", "stage": "endpoint", "expected": "REJECT"},
)

PRIOR_EVIDENCE = {
    "pilot_01": {"files": 450, "aggregate_sha256": "2ad4f98f64eaa9ecf9dd06344be88961827050fd166e6bf1c29fdb58c20146f7", "mechanism_verdict": "INCONCLUSIVE"},
    "pilot_02": {"files": 2409, "aggregate_sha256": "ee37f91edf2aac4f49f08544243408a279dd4b768cdd0310f3fb8e89b87b9b60", "mechanism_verdict": "INCONCLUSIVE"},
    "pilot_03": {"files": 5878, "aggregate_sha256": "0b86a7e81ad77acafbc650b8c5d6cc257940e0a311fec0626a930ec09186300b", "mechanism_verdict": "INCONCLUSIVE", "attribution_scope": "only PILOT-03 twelve new four-cell groups"},
    "baseline_audit": {
        "path": "docs/theory/mcsk/runs/v0-evidence-baseline-audit.md",
        "sha256": "919c0c264c004eafcf268103c82d795aae01a89a7fdc95bab6d0390b8cc0e899",
        "status": "COMPLETE",
        "evidence_commit_sha": "72f5ab870a68f63c7cecd394b0c1442485ebac25",
        "evidence_commit_parent_sha": "3508e16cd585f3d4451e5b0069fbd2d55cea1114",
        "evidence_commit_tree_sha": "a841a1c4b1e774034052fae124640bd0b3dc20e2",
        "evidence_commit_path_count": 8793,
        "evidence_tree_file_count": 8807,
        "evidence_commit_subject": "archive(mcsk): add V0 evidence baseline",
        "gitattributes_sha256": "3d5a21f3cf05efa72d024ddf59b6eeeb72cebb9305f8f1179cd67e72c7823e57",
        "gitattributes_bytes": 1958,
        "workspace_head_at_prereg": "3508e16cd585f3d4451e5b0069fbd2d55cea1114",
    },
}

V3_MECHANISM_AUDIT = {
    "read_only_sources": {
        "experiments/mcsk_v0_pilot_03/mcsk_v0_pilot_03/protocol.py": "c4f4ba30df3de24e6d685b0eff8bb2134ffad55172048be83ddd1bce99e5f09b",
        "experiments/mcsk_v0_pilot_03/mcsk_v0_pilot_03/contracts.py": "def1d5637315f570e49f2012c170d3398ce95650734108d4d456a01c752b0375",
        "experiments/mcsk_v0_pilot_03/mcsk_v0_pilot_03/engine.py": "be59e642726d02ecd3756eec14ce9e8fa4fdbed181e9a8b931b5a89de18382cc",
        "experiments/mcsk_v0_pilot_03/results/codex-acceptance.json": "e4fae5beb5fd28daab250a510c3378fb033cab0c45f4ac7f8775bfede1a0c932",
    },
    "symbol_evidence": {
        "existing_primitive": "FROZEN_COMPONENT_FRAGMENTS/HIST-RELEASE/release_held_object",
        "direct_positive_projection": "_generate_boundary_one_candidates: cue+fragment+loaded feasible -> carry-held-object-while-moving-to-B-view",
        "constrained_q_on_projection": "_generate_boundary_one_candidates: cue+fragment+loaded infeasible -> move-to-B-view-and-look",
        "constrained_q_off_projection": "_generate_boundary_one_candidates: fragment -> move-to-B-view-and-look",
        "selection_rule": "lowest unchanged attention draw, lexical signature tiebreak",
    },
    "empirical_boundary": {
        "pilot_03_verdict": "INCONCLUSIVE",
        "fixed_rail_q_strata": 24,
        "fixed_rail_witnesses": 0,
        "attribution": "LOADED_OBJECT_PHYSICAL_INFEASIBILITY",
        "scope": "PILOT-03 twelve new family-by-tape four-cell groups only",
    },
    "conclusion": "V3 cannot distinguish Q ON/OFF at the frozen selection/attempt operation in the constrained cell; a new ordinary affordance projection and settlement rule is V4.",
}


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def sha256_uint64(*parts: Any) -> int:
    return int.from_bytes(hashlib.sha256("|".join(str(part) for part in parts).encode("utf-8")).digest()[:8], "big")


def derive_master(kind: str, slot: int) -> int:
    limit = F_SLOT_COUNT if kind == "F" else R_TAPE_COUNT if kind == "R" else -1
    if not 0 <= slot < limit:
        raise ValueError(f"{kind} slot out of range: {slot}")
    return sha256_uint64(BATCH_ID, kind, f"slot={slot:02d}")


def formation_random_certificates() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for slot in range(F_SLOT_COUNT):
        master = derive_master("F", slot)
        for tick in range(1, 5):
            for purpose in F_RANDOM_PURPOSES:
                key = [BATCH_ID, "F", slot, master, tick, purpose]
                rows.append({"slot": slot, "tick": tick, "purpose": purpose, "u64": sha256_uint64(*key), "key": key})
    return rows


def r_random_vector(slot: int, tape_index: int) -> dict[str, int]:
    master = derive_master("R", tape_index)
    return {
        purpose: sha256_uint64(
            BATCH_ID,
            "R",
            slot,
            tape_index,
            master,
            "COMMON-PHYSICAL-COMPETITION-ARM",
            purpose,
        )
        for purpose in R_RANDOM_PURPOSES
    }


def r_unique_random_certificates() -> list[dict[str, Any]]:
    return [
        {
            "slot": slot,
            "tape_index": tape_index,
            "tape_master": derive_master("R", tape_index),
            "u64_by_purpose": r_random_vector(slot, tape_index),
        }
        for slot in range(F_SLOT_COUNT)
        for tape_index in range(R_TAPE_COUNT)
    ]


def shared_cell_config(slot: int, tape_index: int, physical: str, competition: str) -> dict[str, Any]:
    physical_config = PHYSICAL_BLOCK_CONFIGS[physical]
    substitute_present = bool(physical_config["ordinary_substitute_operation_feasible"])
    return {
        "batch_id": BATCH_ID,
        "slot": slot,
        "tape_index": tape_index,
        "tape_master": derive_master("R", tape_index),
        "physical_block": physical,
        "physical_config": physical_config,
        "competition_block": competition,
        "competition_config": {
            name: list(value)
            for name, value in COMPETITION_BLOCK_CONFIGS[competition].items()
        },
        "random_vector_u64": r_random_vector(slot, tape_index),
        "mechanism_constants": MECHANISM_CONSTANTS,
        "candidate_surface": {
            "neutral_signatures": CANDIDATE_SURFACE_CONTRACT["neutral_signatures_by_competition"][competition],
            "ordinary_substitute_present": substitute_present,
            "ordinary_substitute_signature": AFFORDANCE_CONTRACT["operation_signature"] if substitute_present else None,
            "ordinary_substitute_required_arms": list(R_ARMS) if substitute_present else [],
        },
    }


def shared_cell_records() -> list[dict[str, Any]]:
    return [
        shared_cell_config(slot, tape_index, physical, competition)
        for slot in range(F_SLOT_COUNT)
        for tape_index in range(R_TAPE_COUNT)
        for physical in PHYSICAL_BLOCKS
        for competition in COMPETITION_BLOCKS
    ]


def q_stratum_records() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for family in ("CF-14Q-request", "CF-14Q-clue"):
        for tape_index in range(R_TAPE_COUNT):
            for physical in PHYSICAL_BLOCKS:
                role = PHYSICAL_BLOCK_CONFIGS[physical]["role"]
                for competition in COMPETITION_BLOCKS:
                    if role == "primary":
                        verdict_rule = "PASS iff entered>0 and candidate=entered and witness>0 and structural_failures=0"
                    elif role == "positive_control":
                        verdict_rule = "control PASS iff entered>0 and candidate=entered and witness>0 and structural_failures=0; never contributes main"
                    else:
                        verdict_rule = "boundary PASS iff no direct/substitute target candidate or attempt and structural_failures=0; never contributes main"
                    rows.append(
                        {
                            "stratum_id": f"{family}|R{tape_index:02d}|{physical}|{competition}",
                            "family": family,
                            "tape_index": tape_index,
                            "physical_block": physical,
                            "physical_role": role,
                            "competition_block": competition,
                            "planned_pair_count": F_SLOT_COUNT,
                            "entered": "future count of same-checkpoint ON/OFF pairs satisfying the frozen FWD gate",
                            "candidate": "future count of entered pairs with candidate_set_changed=true",
                            "selection": "future count of entered pairs with selection_changed=true",
                            "attempt": "future count of entered pairs with attempt_operation_changed=true",
                            "status": "future count of entered pairs with settlement_status_changed=true; secondary",
                            "witness": "future count satisfying candidate_set_changed and at least one frozen downstream endpoint",
                            "verdict_rule": verdict_rule,
                            "contributes_main": role == "primary",
                        }
                    )
    return rows


def _arm_condition(arm: str) -> dict[str, Any]:
    spec = R_ARMS[arm]
    return {"family": spec["family"], "gate": spec["gate"], "intervention": dict(spec["intervention"])}


def condition_records() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for slot in range(F_SLOT_COUNT):
        for arm in F_ARMS:
            rows.append({"phase": "F", "slot": slot, "master": derive_master("F", slot), "arm": arm})
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            for physical in PHYSICAL_BLOCKS:
                for competition in COMPETITION_BLOCKS:
                    cell_sha256 = sha256_json(shared_cell_config(slot, tape_index, physical, competition))
                    shared = {
                        "phase": "R",
                        "slot": slot,
                        "tape_index": tape_index,
                        "tape_master": derive_master("R", tape_index),
                        "physical_block": physical,
                        "competition_block": competition,
                        "shared_cell_sha256": cell_sha256,
                    }
                    for arm in R_ARMS:
                        rows.append({
                            **shared,
                            "arm": arm,
                            "run_id": f"F{slot:02d}-R{tape_index:02d}-{physical}-{competition}-{arm}",
                            "arm_condition": _arm_condition(arm),
                        })
    return rows


def comparison_records() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            for physical in PHYSICAL_BLOCKS:
                for competition in COMPETITION_BLOCKS:
                    cell_sha256 = sha256_json(shared_cell_config(slot, tape_index, physical, competition))
                    prefix = f"F{slot:02d}-R{tape_index:02d}-{physical}-{competition}"
                    for edge in COMPARISON_EDGES:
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


def _pair_design_failures(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    failures: list[dict[str, Any]] = []
    expected_keys = {
        "comparison_id",
        "slot",
        "tape_index",
        "physical_block",
        "competition_block",
        "shared_cell_sha256",
        "family",
        "edge",
        "left",
        "right",
        "left_run_id",
        "right_run_id",
        "unique_variable",
        "changed_fields",
    }
    for row in rows:
        left = R_ARMS[str(row["left"])]
        right = R_ARMS[str(row["right"])]
        left_intervention = dict(left["intervention"])
        right_intervention = dict(right["intervention"])
        changed = sorted(set(left_intervention) | set(right_intervention))
        changed = [key for key in changed if left_intervention.get(key) != right_intervention.get(key)]
        expected_cell_sha = sha256_json(
            shared_cell_config(
                int(row["slot"]),
                int(row["tape_index"]),
                str(row["physical_block"]),
                str(row["competition_block"]),
            )
        )
        if (
            set(row) != expected_keys
            or left["family"] != right["family"]
            or left["gate"] != right["gate"]
            or changed != [row["unique_variable"]]
            or row["changed_fields"] != changed
            or row["shared_cell_sha256"] != expected_cell_sha
        ):
            failures.append({"edge": row["edge"], "changed": changed, "keys": sorted(row), "shared_cell_sha256": row.get("shared_cell_sha256")})
    return failures


def derived_counts() -> dict[str, int]:
    f_conditions = F_SLOT_COUNT * len(F_ARMS)
    r_cells = F_SLOT_COUNT * R_TAPE_COUNT * len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS)
    r_conditions = r_cells * len(R_ARMS)
    comparisons = r_cells * len(COMPARISON_EDGES)
    q_comparisons = r_cells * 2
    q_strata = 2 * R_TAPE_COUNT * len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS)
    per_role_q_comparisons = F_SLOT_COUNT * R_TAPE_COUNT * len(COMPETITION_BLOCKS) * 2
    per_role_q_strata = 2 * R_TAPE_COUNT * len(COMPETITION_BLOCKS)
    formation_scalars = F_SLOT_COUNT * 4 * len(F_RANDOM_PURPOSES)
    r_scalar_assignments = r_cells * len(R_RANDOM_PURPOSES)
    r_unique_draws = F_SLOT_COUNT * R_TAPE_COUNT * len(R_RANDOM_PURPOSES)
    return {
        "planned_f_conditions": f_conditions,
        "planned_r_conditions": r_conditions,
        "planned_formal_conditions_total": f_conditions + r_conditions,
        "r_cells": r_cells,
        "shared_cell_certificates": r_cells,
        "comparison_edges": comparisons,
        "pair_zero_difference_certificates": comparisons,
        "q_comparison_edges": q_comparisons,
        "q_strata": q_strata,
        "q_stratum_registry_entries": q_strata,
        "positive_control_q_comparison_edges": per_role_q_comparisons,
        "primary_q_comparison_edges": per_role_q_comparisons,
        "negative_boundary_q_comparison_edges": per_role_q_comparisons,
        "positive_control_q_strata": per_role_q_strata,
        "primary_q_strata": per_role_q_strata,
        "negative_boundary_q_strata": per_role_q_strata,
        "planned_pairs_per_stratum": F_SLOT_COUNT,
        "formation_named_scalar_assignments": formation_scalars,
        "r_named_scalar_assignments": r_scalar_assignments,
        "named_scalar_assignments_total": formation_scalars + r_scalar_assignments,
        "formation_unique_sha_draws": formation_scalars,
        "r_unique_sha_draws": r_unique_draws,
        "unique_sha_draws_total": formation_scalars + r_unique_draws,
        "r_common_vectors": F_SLOT_COUNT * R_TAPE_COUNT,
        "f_master_count": F_SLOT_COUNT,
        "r_tape_master_count": R_TAPE_COUNT,
        "attention_pairwise_comparisons": F_SLOT_COUNT * R_TAPE_COUNT * 3,
        "adversarial_gates": len(ADVERSARIAL_GATES),
        "formal_raw_logs_created": 0,
        "formal_results_created": 0,
    }


def build_manifest() -> dict[str, Any]:
    conditions = condition_records()
    comparisons = comparison_records()
    cells = shared_cell_records()
    strata = q_stratum_records()
    formation_random = formation_random_certificates()
    r_unique_random = r_unique_random_certificates()
    pair_failures = _pair_design_failures(comparisons)
    if pair_failures:
        raise AssertionError(f"pair design drift: {pair_failures[:3]}")
    manifest: dict[str, Any] = {
        "schema_version": "mcsk-v0-dh-pilot-04-prereg-v1",
        "batch_id": BATCH_ID,
        "freeze_state": "FROZEN",
        "review_verdict": "READY",
        "formal_conditions_executed": False,
        "raw_results_forbidden": True,
        "dimensions": {
            "f_slot_count": F_SLOT_COUNT,
            "r_tape_count": R_TAPE_COUNT,
            "f_arms": list(F_ARMS),
            "physical_blocks": list(PHYSICAL_BLOCKS),
            "competition_blocks": list(COMPETITION_BLOCKS),
            "r_arms": list(R_ARMS),
            "comparison_edges_per_cell": len(COMPARISON_EDGES),
        },
        "physical_block_configs": PHYSICAL_BLOCK_CONFIGS,
        "competition_block_configs": {key: {name: list(value) for name, value in config.items()} for key, config in COMPETITION_BLOCK_CONFIGS.items()},
        "r_arm_specs": R_ARMS,
        "comparison_edges": list(COMPARISON_EDGES),
        "seed_tape_derivation": {
            "algorithm": "SHA-256 first unsigned big-endian u64",
            "master_key_fields": ["batch_id", "kind", "slot"],
            "forbidden_master_key_fields": ["arm", "physical_block", "competition_block", "result", "preview"],
            "f_masters": [derive_master("F", slot) for slot in range(F_SLOT_COUNT)],
            "r_tape_masters": [derive_master("R", slot) for slot in range(R_TAPE_COUNT)],
            "r_scalar_key_scope": "same slot+tape vector reused across all physical, competition, and arm cells",
            "r_scalar_key_fields": ["batch_id", "R", "slot", "tape_index", "tape_master", "COMMON-PHYSICAL-COMPETITION-ARM", "purpose"],
            "r_scalar_excluded_fields": ["arm", "physical_block", "competition_block", "result", "preview"],
        },
        "random_purposes": {"formation": list(F_RANDOM_PURPOSES), "confirmation": list(R_RANDOM_PURPOSES)},
        "derived_counts": derived_counts(),
        "enumeration_certificates": {
            "condition_matrix_sha256": sha256_json(conditions),
            "comparison_matrix_sha256": sha256_json(comparisons),
            "shared_cell_matrix_sha256": sha256_json(cells),
            "q_stratum_registry_sha256": sha256_json(strata),
            "formation_random_certificate_sha256": sha256_json(formation_random),
            "r_unique_random_certificate_sha256": sha256_json(r_unique_random),
            "pair_design_checked": len(comparisons),
            "pair_design_failures": len(pair_failures),
        },
        "q_stratum_registry": strata,
        "mechanism_constants": MECHANISM_CONSTANTS,
        "candidate_surface_contract": CANDIDATE_SURFACE_CONTRACT,
        "witness_contract": WITNESS_CONTRACT,
        "acceptance": {
            "same_pair_scope": ["slot", "tape_index", "physical_block", "competition_block"],
            "cross_block_pairs_forbidden": True,
            "primary_only_contributes_main_pass": True,
            "primary_stratum_pass": "entered>0 and candidate_changed=entered and witness>0 and structural_failures=0",
            "primary_family_pass": "all 8 tapes x 2 competition strata PASS",
            "overall_main_pass": "both Q families PASS in the primary physical layer",
            "negative_zero_witness_cannot_improve_main": True,
            "no_early_stop": True,
            "all_planned_conditions_required": True,
            "tolerances": {"pair_non_unique_differences": 0, "source_failures": 0, "old_batch_hash_drift": 0, "label_trajectory_differences": 0},
        },
        "affordance_contract": AFFORDANCE_CONTRACT,
        "control_contracts": CONTROL_CONTRACTS,
        "freeze_contract": FREEZE_CONTRACT,
        "mechanism_delta": MECHANISM_DELTA,
        "adversarial_gates": list(ADVERSARIAL_GATES),
        "prior_evidence": PRIOR_EVIDENCE,
        "v3_mechanism_audit": V3_MECHANISM_AUDIT,
        "future_entry": {
            "requires_owner_v4_approval": True,
            "owner_v4_approval_satisfied": True,
            "requires_completed_evidence_baseline_commit": True,
            "requires_new_isolated_runner_freeze": True,
            "formal_runner_present": False,
        },
        "change_log": [
            {"revision": "draft-01", "change": "initial E0-E2 design and V3 affordance audit", "formal_result_seen": False},
            {"revision": "freeze-01", "date": "2026-07-17", "change": "Owner approved the V4 generic affordance delta; design fields frozen; formal batch remains unauthorized", "formal_result_seen": False},
            {"revision": "ready-01", "date": "2026-07-17", "change": "bound and independently verified the completed MCSK V0 evidence baseline commit; preregistration review READY", "formal_result_seen": False},
        ],
    }
    manifest["payload_sha256"] = sha256_json(manifest)
    return manifest


def rendered_manifest(manifest: Mapping[str, Any]) -> str:
    return json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def default_manifest_path() -> Path:
    return Path(__file__).resolve().parent / "frozen" / "protocol-preregistration.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="write the deterministic frozen preregistration")
    parser.add_argument("--check", action="store_true", help="compare the deterministic build with the frozen file")
    parser.add_argument("--summary", action="store_true", help="print only enumerated counts")
    parser.add_argument("--path", type=Path, default=default_manifest_path())
    args = parser.parse_args(argv)
    manifest = build_manifest()
    if args.summary:
        print(json.dumps(manifest["derived_counts"], ensure_ascii=False, sort_keys=True, indent=2))
    if args.write:
        args.path.parent.mkdir(parents=True, exist_ok=True)
        args.path.write_text(rendered_manifest(manifest), encoding="utf-8", newline="\n")
    if args.check:
        if not args.path.is_file() or args.path.read_text(encoding="utf-8") != rendered_manifest(manifest):
            raise SystemExit("frozen preregistration differs from deterministic enumeration")
        print("PASS protocol enumeration matches frozen preregistration")
    if not (args.summary or args.write or args.check):
        print(rendered_manifest(manifest), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
