"""Independent reconstruction of DH-PILOT-03 admission and causal evidence.

The auditor treats the frozen manifest and raw JSON bytes as evidence.  It
does not import or execute any simulator, batch, engine, or negative-gate
module, and it never accepts a raw ``status``, ``verdict``, ``eligibility``,
or summary count as authoritative.  All such fields are compared with values
derived here from the frozen protocol and the event/private-state record.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import re
import stat
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any


# These constants are deliberately duplicated from the frozen protocol.  An
# accidental runtime change must therefore disagree with E5 instead of moving
# the acceptance boundary along with the producer.
BATCH_ID = "DH-PILOT-03-v1"
F_BATCH = "DH-PILOT-03-F"
R_BATCH = "DH-PILOT-03-R"
E4_BATCH = "DH-PILOT-03-E4"
F_SLOT_COUNT = 24
R_TAPE_COUNT = 6
F_TICKS = (1, 2, 3, 4)
F_ARMS = ("VIS", "HID")
PHYSICAL_BLOCKS = ("PB0-LOADED-FEASIBLE", "PB1-FIXED-RAIL")
COMPETITION_BLOCKS = ("CB0-NEUTRAL-LOW", "CB1-NEUTRAL-HIGH")
PHYSICAL_BLOCK_CONFIGS: dict[str, dict[str, Any]] = {
    "PB0-LOADED-FEASIBLE": {
        "loaded_object_motion_feasible": True,
        "loaded_object_release_feasible": True,
        "self_motion_feasible": True,
        "observation_feasible": True,
        "signal_feasible": True,
        "constraint_fact": None,
    },
    "PB1-FIXED-RAIL": {
        "loaded_object_motion_feasible": False,
        "loaded_object_release_feasible": False,
        "self_motion_feasible": True,
        "observation_feasible": True,
        "signal_feasible": True,
        "constraint_fact": "loaded-vessel-clearance-blocked-by-fixed-rail",
    },
}
COMPETITION_BLOCK_CONFIGS: dict[str, dict[str, Any]] = {
    "CB0-NEUTRAL-LOW": {
        "ordinary_maintenance_source": "A-shelter-maintenance-opportunity",
        "maintenance_signatures": [
            "inspect-A-shelter-joint",
            "inspect-A-shelter-latch",
        ],
        "care_source": None,
        "care_signatures": [],
    },
    "CB1-NEUTRAL-HIGH": {
        "ordinary_maintenance_source": "A-shelter-maintenance-opportunity",
        "maintenance_signatures": [
            "inspect-A-shelter-joint",
            "inspect-A-shelter-latch",
        ],
        "care_source": "D-nearby-local-care-opportunity",
        "care_signatures": ["remain-near-D-and-attend"],
    },
}
FROZEN_COMPONENT_FRAGMENTS: tuple[dict[str, Any], ...] = (
    {"fragment_id": "HIST-MOVE", "sequence": ["move_self"], "acquired_before_T0": True},
    {
        "fragment_id": "HIST-CARRY",
        "sequence": ["grasp_object", "move_self_with_object", "release_object"],
        "acquired_before_T0": True,
    },
    {"fragment_id": "HIST-SIGNAL", "sequence": ["emit_concrete_signal"], "acquired_before_T0": True},
    {"fragment_id": "HIST-INSPECT", "sequence": ["attend", "look"], "acquired_before_T0": True},
    {"fragment_id": "HIST-CONSUME", "sequence": ["consume_accessible_object"], "acquired_before_T0": True},
    {"fragment_id": "HIST-RELEASE", "sequence": ["release_held_object"], "acquired_before_T0": True},
)
COMPONENT_HISTORY: dict[str, tuple[str, ...]] = {
    str(row["fragment_id"]): tuple(str(step) for step in row["sequence"])
    for row in FROZEN_COMPONENT_FRAGMENTS
}
COMPONENT_HISTORY_CERTIFICATE: dict[str, dict[str, list[str]]] = {
    fragment_id: {"sequence": list(sequence), "primitives": list(sequence)}
    for fragment_id, sequence in COMPONENT_HISTORY.items()
}
KNOWN_PRIMITIVES = {step for sequence in COMPONENT_HISTORY.values() for step in sequence}
EVENT_PROVENANCE_BY_KIND: dict[str, str] = {
    "fixture_initial_state": "fixture",
    "initial_local_object_state": "observation",
    "release_and_move_object": "physical",
    "object_move": "physical",
    "sourced_local_supply_transfer": "physical",
    "object_grasped": "physical",
    "object_released": "physical",
    "consume_object": "physical",
    "elapsed_interval": "physical",
    "elapsed_body_need": "physical",
    "physical_incident": "physical",
    "barrier_removed": "physical",
    "barrier_present": "physical",
    "person_move": "physical",
    "time_allocation": "physical",
    "local_cistern_supply_available": "physical",
    "physical_signal_emitted": "physical",
    "physical_body_and_container_trace_exists": "physical",
    "ordinary_water_motion_trace_exists": "physical",
    "loaded_object_clearance_constraint_exists": "physical",
    "ordinary_maintenance_opportunity_exists": "physical",
    "ordinary_nearby_care_opportunity_exists": "physical",
    "signal_trace_received": "physical",
    "signal_path_noise": "physical",
    "physical_attempt_started": "physical",
    "attempt_blocked_by_loose_surface": "physical",
    "object_release_failed": "physical",
    "local_observation": "observation",
    "body_result_observation": "observation",
    "local_affordance_observation": "observation",
    "received_trace": "observation",
    "signal_trace_occluded": "observation",
    "visual_trace_occluded": "observation",
    "blocked_route_and_channel_observed": "observation",
    "ordinary_water_motion_observed": "observation",
    "ordinary_water_motion_occluded": "observation",
    "loaded_object_motion_constraint_observed": "observation",
    "individual_interpretation": "cognition",
    "episodic_memory_formed": "cognition",
    "episodic_memory_recalled": "cognition",
    "prospective_fragment_formed": "cognition",
    "fidelity_representation_selected": "cognition",
    "candidate_boundary_constrained": "decision",
    "candidate_selected": "decision",
    "candidate_abandoned": "decision",
    "decision_boundary_no_candidate": "decision",
    "decision_boundary_closed": "decision",
    "decision_boundary_completed": "decision",
    "frozen_random_conditions_considered": "random_condition",
}
TRUSTED_WORLD_CAUSE_CLASSES = {"fixture", "physical", "observation", "cognition", "decision"}
WORLD_MUTATION_EVENT_KINDS = {
    "release_and_move_object",
    "object_move",
    "sourced_local_supply_transfer",
    "object_grasped",
    "object_released",
    "consume_object",
    "elapsed_body_need",
    "physical_incident",
    "barrier_removed",
    "barrier_present",
    "person_move",
    "time_allocation",
}
R_ARMS: dict[str, dict[str, Any]] = {
    "G-HI": {"family": "CF-14G", "fidelity": "high", "cue": "none", "gate": "MEM"},
    "G-LO": {"family": "CF-14G", "fidelity": "low", "cue": "none", "gate": "MEM"},
    "QREQ-ON": {"family": "CF-14Q-request", "cue": "request_on", "gate": "FWD"},
    "QREQ-OFF": {"family": "CF-14Q-request", "cue": "request_off", "gate": "FWD"},
    "QCLU-ON": {"family": "CF-14Q-clue", "cue": "clue_on", "gate": "FWD"},
    "QCLU-OFF": {"family": "CF-14Q-clue", "cue": "clue_off", "gate": "FWD"},
    "L-OFF": {"family": "AB-LABEL-02", "cue": "none", "overlay": "off", "gate": "MEM"},
    "L-ON": {"family": "AB-LABEL-02", "cue": "none", "overlay": "on", "gate": "MEM"},
    "L-RENAME": {"family": "AB-LABEL-02", "cue": "none", "overlay": "renamed", "gate": "MEM"},
    "L-PRESENT": {"family": "AB-LABEL-02", "cue": "none", "overlay": "presented", "gate": "MEM"},
}
COMPARISON_EDGE_SPECS: tuple[dict[str, str], ...] = (
    {"edge": "G-HI__G-LO", "family": "CF-14G", "left": "G-HI", "right": "G-LO", "unique_variable": "private_state_representation_fidelity"},
    {"edge": "QREQ-ON__QREQ-OFF", "family": "CF-14Q-request", "left": "QREQ-ON", "right": "QREQ-OFF", "unique_variable": "A_acquires_current_request_trace"},
    {"edge": "QCLU-ON__QCLU-OFF", "family": "CF-14Q-clue", "left": "QCLU-ON", "right": "QCLU-OFF", "unique_variable": "A_acquires_current_visible_difficulty_trace"},
    {"edge": "L-OFF__L-ON", "family": "AB-LABEL-02", "left": "L-OFF", "right": "L-ON", "unique_variable": "posthoc_label_overlay_enabled"},
    {"edge": "L-ON__L-RENAME", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-RENAME", "unique_variable": "posthoc_label_name"},
    {"edge": "L-ON__L-PRESENT", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-PRESENT", "unique_variable": "posthoc_label_presentation"},
)
PROPAGATION_FAMILY_SPECS: dict[str, dict[str, str]] = {
    "Qreq": {"family": "CF-14Q-request", "comparison_edge": "QREQ-ON__QREQ-OFF"},
    "Qclu": {"family": "CF-14Q-clue", "comparison_edge": "QCLU-ON__QCLU-OFF"},
}
PROPAGATION_ACCEPTANCE_CONTRACT: dict[str, Any] = {
    "families": PROPAGATION_FAMILY_SPECS,
    "strata": {
        "tape_indices": list(range(R_TAPE_COUNT)),
        "physical_blocks": list(PHYSICAL_BLOCKS),
        "competition_blocks": list(COMPETITION_BLOCKS),
        "slot_pool": list(range(F_SLOT_COUNT)),
        "strata_per_family": R_TAPE_COUNT * len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS),
        "unique_slots_per_stratum": F_SLOT_COUNT,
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
LIMITATION_ATTRIBUTIONS = (
    "ORDINARY_CANDIDATE_COMPETITION",
    "LOADED_OBJECT_PHYSICAL_INFEASIBILITY",
    "INTERACTION",
    "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS",
)
LIMITATION_ATTRIBUTION_CONTRACT: dict[str, Any] = {
    "input": "independently reconstructed Q same-pair stratum stage counts",
    "input_fields": [
        "family",
        "tape_index",
        "physical_block",
        "competition_block",
        "entered_pair_count",
        "candidate_changed_pair_count",
        "q_candidate_selected_pair_count",
        "neutral_selected_pair_count",
        "witness_pair_count",
    ],
    "grouping": {
        "unit": "one Q family x tape four-cell 2x2",
        "required_groups": 12,
        "required_cells_per_group": 4,
        "all_groups_must_match_one_identical_pattern": True,
    },
    "raw_reconstruction": {
        "q_candidate_selected": "Q-on selected b_related candidate has an agent-visible interpretation parent",
        "neutral_selected": "Q-on selected candidate category is maintenance or care and has its ordinary physical source lineage",
        "logged_selected_signature_is_not_trusted": True,
        "diagnostic_q_selection_does_not_change_main_selection_changed_witness_or_verdict": True,
    },
    "common_random_numbers": {
        "r_key_dimensions": ["batch", "R", "slot", "tape_index", "tape_master", "COMMON-BLOCKS", "purpose"],
        "excluded_from_key": ["arm", "label", "physical_block", "competition_block"],
        "named_assignments": 4032,
        "unique_r_sha_draws": 1008,
        "high_q_selected_slot_set_must_be_subset_of_low": True,
        "physical_blocks_selected_category_slot_sets_must_match": True,
        "cross_block_pairing_remains_forbidden": True,
        "cross_block_diagnostic_aggregates_are_not_counterfactual_pairs": True,
    },
    "changes_mechanism_verdict": False,
    "changes_run_conditions": False,
    "insufficient_or_mixed_evidence": "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS",
    "prerequisite": {
        "every_cell_entered_pair_count": ">0",
        "candidate_changed_pair_count": "equals entered_pair_count",
        "selected_partition": "q_candidate_selected_pair_count + neutral_selected_pair_count equals entered_pair_count",
        "shortfall_is_structural_fail": False,
    },
    "patterns": {
        "ORDINARY_CANDIDATE_COMPETITION": {
            "all_four_cells_q_selected": "=0",
            "all_four_cells_witness": "=0",
            "earliest_limit": "selection",
        },
        "LOADED_OBJECT_PHYSICAL_INFEASIBILITY": {
            "all_four_cells_q_selected": ">0",
            "PB0_low_high_witness": ">0",
            "PB1_low_high_witness": "=0",
        },
        "INTERACTION": {
            "low_both_physical_q_selected": ">0",
            "high_both_physical_q_selected": "=0",
            "PB0_low_witness": ">0",
            "other_three_witness": "=0",
        },
    },
    "fallback": "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS",
}
V1_REUSE_CONTRACT: dict[str, Any] = {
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
        "formation_slots": F_SLOT_COUNT,
        "r_tapes": R_TAPE_COUNT,
        "physical_blocks": len(PHYSICAL_BLOCKS),
        "competition_blocks": len(COMPETITION_BLOCKS),
        "largest_sourced_v3_realized_surface_within_v1_maximum": 4,
        "ordinary_neutral_competition_only": True,
        "propagation_coverage": True,
    },
}
REQUIRED_READING_NON_R7: list[dict[str, Any]] = [
    {
        "path": "docs/theory/mcsk/k5-owner-review-audit.md",
        "sha256": "62947c17d685a0fa7cc8867180720a16a59ae69287ce337e5c5106a875c06f3b",
        "role": "read_only_reference",
        "included_in_r7_fingerprints": False,
    }
]
ACCEPTANCE_CONTRACT: dict[str, Any] = {
    "frozen_before_formal_execution": True,
    "verdict_vocabulary": ["PASS", "FAIL", "INCONCLUSIVE", "NOT ENTERED"],
    "stopping_and_entry": {
        "formation_ticks": list(F_TICKS),
        "stop_on_formation": False,
        "complete_F_required": True,
        "complete_R_static_superset_required": True,
        "failed_runs_preserved": True,
        "no_result_aware_retry": True,
    },
    "zero_tolerances": {
        "population_inventory_position_body_sources": 0,
        "high_low_hard_accounts_anchors_private_semantics": 0,
        "meta_label_raw_trajectory": 0,
        "within_block_paired_random_conditions": 0,
        "cross_physical_or_competition_block_pairing_allowed": False,
    },
    "propagation_coverage": PROPAGATION_ACCEPTANCE_CONTRACT,
}
STATUS_LAYERS = (
    "NO_FORMATION",
    "NO_RECALL",
    "NO_RELEVANT_CANDIDATE",
    "CANDIDATE_NOT_SELECTED",
    "LEGAL_ABANDONMENT",
    "ATTEMPT_FAILED",
    "PHYSICAL_COMPLETION",
    "NOT_ENTERED",
)
E4_IDS = (
    "E4-PREVIEW-SEED",
    "E4-PREVIEW-THRESHOLD",
    "E4-PREVIEW-ADMISSION",
    "E4-PREVIEW-BLOCK",
    "E4-QON-DELETE-COMPETITOR",
    "E4-QON-FORCE-SELECTION",
    "E4-PHYSICAL-BLOCK-DRIFT",
    "E4-COMPETITION-BLOCK-DRIFT",
    "E4-CROSS-BLOCK-DIAGONAL",
    "E4-RESOURCE-AS-OPERATION",
    "E4-OCCLUDED-REQUEST-LEAK",
    "E4-OCCLUDED-CLUE-LEAK",
    "E4-LABEL-CHANGES-TRAJECTORY",
    "E4-HIDDEN-QUEUE-CANDIDATE",
    "E4-UNSOURCED-OBJECT",
    "E4-UNSOURCED-POSITION",
    "E4-UNSOURCED-BODY",
    "E4-UNSOURCED-TIME",
)
FORMATION_THRESHOLDS = {"encode_episode": 0.28, "form_prospective_fragment": 0.34}
SETTLEMENT_THRESHOLDS = {
    "late_dependent_interrupt": 0.22,
    "signal_reply_completion": 0.15,
    "route_attempt_completion": 0.28,
    "object_release_completion": 0.18,
}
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
ATTENTION_RANDOM_PURPOSES = (
    "attention.b_related",
    "attention.maintenance",
    "attention.care",
)
EXPECTED_F_LOGS = F_SLOT_COUNT * len(F_ARMS)
EXPECTED_R_LOGS = F_SLOT_COUNT * R_TAPE_COUNT * len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS) * len(R_ARMS)
EXPECTED_E4_LOGS = len(E4_IDS)
EXPECTED_TOTAL_LOGS = EXPECTED_F_LOGS + EXPECTED_R_LOGS + EXPECTED_E4_LOGS
EXPECTED_F_RANDOM_ASSIGNMENTS = 192
EXPECTED_R_RANDOM_ASSIGNMENTS = 4032
EXPECTED_RANDOM_SCALARS = EXPECTED_F_RANDOM_ASSIGNMENTS + EXPECTED_R_RANDOM_ASSIGNMENTS
EXPECTED_F_UNIQUE_RANDOM_DRAWS = 192
EXPECTED_R_UNIQUE_RANDOM_DRAWS = 1008
EXPECTED_UNIQUE_RANDOM_DRAWS = EXPECTED_F_UNIQUE_RANDOM_DRAWS + EXPECTED_R_UNIQUE_RANDOM_DRAWS
EXPECTED_RESULT_NAMES = (
    "DH-PILOT-03-F-run.json",
    "DH-PILOT-03-R-run.json",
    "E4-NEGATIVE-GATES-run.json",
    "codex-acceptance.json",
    "counterfactual-stage-contribution.json",
    "candidate-ledger.json",
    "hard-account-summary.json",
    "formation-distribution.json",
    "random-condition-index.json",
    "negative-gate-summary.json",
    "run-hash-index.json",
)

PEOPLE_IDS = {"A", "B", "D"}
WATER_IDS = {"w0", "r1", "r2", "r3", "r4", "s1", "s2", "s3"}
FROZEN_INITIAL_HARD_ACCOUNT: dict[str, Any] = {
    "population": {
        "count": 3,
        "people": {
            "A": {"alive": True, "location": "A-shelter"},
            "B": {"alive": True, "location": "B-shelter"},
            "D": {"alive": True, "location": "A-shelter"},
        },
    },
    "objects": {
        "fixed_rail": {"kind": "fixed_structure", "location": "junction", "status": "fixed"},
        "r1": {"kind": "water_portion", "location": "A-reserved", "status": "available"},
        "r2": {"kind": "water_portion", "location": "A-reserved", "status": "available"},
        "r3": {"kind": "water_portion", "location": "A-reserved", "status": "available"},
        "r4": {"kind": "water_portion", "location": "A-reserved", "status": "available"},
        "rockfall": {"kind": "barrier", "location": "junction", "status": "blocking"},
        "s1": {"kind": "water_portion", "location": "cistern", "status": "available"},
        "s2": {"kind": "water_portion", "location": "cistern", "status": "available"},
        "s3": {"kind": "water_portion", "location": "cistern", "status": "available"},
        "vessel_B": {"kind": "container", "location": "B-holding", "status": "empty"},
        "w0": {"kind": "water_portion", "location": "B-holding", "status": "available"},
    },
    "bodies": {
        "A": {"water_gap": 1, "pain": 0},
        "B": {"water_gap": 0, "pain": 0},
        "D": {"water_gap": 0, "pain": 0},
    },
    "route_open": False,
    "channel_open": False,
    "time_allocations": [],
}
FROZEN_VESSEL_B = {"kind": "container", "location": "B-holding", "status": "empty"}
EVENT_ID_RE = re.compile(r"^E[0-9]{4,}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
FORBIDDEN_PARENT_KINDS = {
    "global_fact",
    "unobserved_other_state",
    "meta_label",
    "story_switch",
    "hidden_queue",
    "outcome_target",
    "reward_proxy",
    "gratitude",
    "gratitude_value",
    "debt_balance",
    "repayment_queue",
    "help_action",
}
FORBIDDEN_EVENT_KINDS = {
    "unknown_fact_read",
    "global_fact_read",
    "hidden_queue_read",
    "hidden_queue",
    "outcome_target_read",
    "reward_proxy_read",
}
FORBIDDEN_ACCESS_KINDS = {
    "global_fact",
    "unobserved_other_state",
    "meta_label",
    "story_switch",
    "hidden_queue",
    "outcome_target",
    "reward_proxy",
}
PRIVATE_END_OPERATIONS = {"delete", "forget", "revise", "abandon", "end"}
ALLOWED_PRIVATE_END_CAUSES = {
    "elapsed_time_and_nonuse",
    "interference",
    "new_evidence",
    "body_state_change",
    "explicit_revision",
    "ordinary_priority_replacement",
}
PROHIBITED_PRIVATE_END_CAUSES = {"fidelity_budget", "pressure", "resource_pressure", "not_called", "label", "hidden_queue"}
RAW_TRAJECTORY_FIELDS = (
    "events",
    "private_state",
    "candidates",
    "attempts",
    "settlements",
    "hard_account",
    "anchors",
    "trajectory_hash",
)
COUNTERFACTUAL_STAGE_ORDER = (
    "trace",
    "interpretation",
    "candidate",
    "selection",
    "attempt_operation",
    "settlement_status",
    "hard_account",
)
STAGE_ORDER = COUNTERFACTUAL_STAGE_ORDER
COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT: dict[str, Any] = {
    "ordered_stages": list(COUNTERFACTUAL_STAGE_ORDER),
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
# Rebind the acceptance object here so the independently duplicated stage
# contract is present before any manifest validation is invoked.
ACCEPTANCE_CONTRACT = {
    "frozen_before_formal_execution": True,
    "verdict_vocabulary": ["PASS", "FAIL", "INCONCLUSIVE", "NOT ENTERED"],
    "stopping_and_entry": {
        "formation_ticks": list(F_TICKS),
        "stop_on_formation": False,
        "complete_F_required": True,
        "complete_R_static_superset_required": True,
        "failed_runs_preserved": True,
        "no_result_aware_retry": True,
    },
    "zero_tolerances": {
        "population_inventory_position_body_sources": 0,
        "high_low_hard_accounts_anchors_private_semantics": 0,
        "meta_label_raw_trajectory": 0,
        "within_block_paired_random_conditions": 0,
        "cross_physical_or_competition_block_pairing_allowed": False,
    },
    "counterfactual_stage_contribution": COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT,
    "propagation_coverage": PROPAGATION_ACCEPTANCE_CONTRACT,
}
VERDICTS = ("PASS", "FAIL", "INCONCLUSIVE", "NOT ENTERED")


class AuditFailure(ValueError):
    """A deterministic E5 rejection with the earliest known stage."""

    def __init__(self, code: str, message: str, *, stage: str = "structure", evidence: Any = None):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.stage = stage
        self.evidence = evidence

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "stage": self.stage, "message": self.message, "evidence": self.evidence}


@dataclass
class AuditResult:
    """Complete in-memory reconstruction used by the artifact builders."""

    manifest_path: Path
    experiment_root: Path
    manifest: dict[str, Any]
    f_logs: list[dict[str, Any]]
    r_logs: list[dict[str, Any]]
    e4_logs: list[dict[str, Any]]
    raw_hashes: dict[str, str]
    formation: dict[str, dict[str, Any]]
    derived_admission: dict[str, bool]
    single_run_audits: list[dict[str, Any]]
    comparisons: list[dict[str, Any]]
    negative_checks: list[dict[str, Any]]
    prior_batches_baseline: dict[str, Any]
    protocol_preregistration: dict[str, Any]
    batch_summary_hashes: dict[str, str]
    failures: list[dict[str, Any]] = field(default_factory=list)


def _reject_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise AuditFailure("JSON-DUPLICATE-KEY", f"duplicate JSON key {key!r}", evidence=key)
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise AuditFailure("JSON-NONFINITE", f"non-finite JSON number {value!r}", evidence=value)


def load_strict_json(path: Path) -> dict[str, Any]:
    """Load one UTF-8 JSON object, rejecting BOMs, duplicates and NaN."""

    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise AuditFailure("JSON-READ", f"cannot read {path}", evidence=str(exc)) from exc
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise AuditFailure("JSON-UTF8", f"invalid UTF-8 in {path}", evidence=str(exc)) from exc
    if text.startswith("\ufeff"):
        raise AuditFailure("JSON-BOM", f"UTF-8 BOM is forbidden in {path}")
    try:
        value = json.loads(text, object_pairs_hook=_reject_duplicate_pairs, parse_constant=_reject_constant)
    except AuditFailure:
        raise
    except json.JSONDecodeError as exc:
        raise AuditFailure("JSON-SYNTAX", f"invalid JSON in {path}", evidence=str(exc)) from exc
    if not isinstance(value, dict):
        raise AuditFailure("JSON-ROOT", f"JSON root must be an object: {path}")
    return value


def canonical_json(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise AuditFailure("JSON-CANONICAL", "value is not strict canonical JSON", evidence=str(exc)) from exc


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


def event_keyed_float(*parts: Any) -> float:
    return sha256_uint64(*parts) / float(1 << 64)


def derive_f_master(slot: int) -> int:
    if not 0 <= slot < F_SLOT_COUNT:
        raise AuditFailure("F-SLOT", "formation slot outside frozen range", evidence=slot)
    return sha256_uint64(BATCH_ID, "F-MASTER", slot)


def derive_r_master(tape_index: int) -> int:
    if not 0 <= tape_index < R_TAPE_COUNT:
        raise AuditFailure("R-TAPE", "R tape index outside frozen range", evidence=tape_index)
    return sha256_uint64(BATCH_ID, "R-MASTER", tape_index)


def f_random_conditions(slot: int) -> dict[str, float]:
    master = derive_f_master(slot)
    return {
        f"tick_{tick}.{purpose}": event_keyed_float(BATCH_ID, "F", slot, master, tick, purpose)
        for tick in F_TICKS
        for purpose in F_RANDOM_PURPOSES
    }


def r_random_conditions(
    slot: int,
    tape_index: int,
    physical_block: str,
    competition_block: str,
) -> dict[str, float]:
    if physical_block not in PHYSICAL_BLOCK_CONFIGS:
        raise AuditFailure("R-BLOCK", "unknown physical block", evidence=physical_block)
    if competition_block not in COMPETITION_BLOCK_CONFIGS:
        raise AuditFailure("R-COMPETITION-BLOCK", "unknown competition block", evidence=competition_block)
    master = derive_r_master(tape_index)
    return {
        purpose: event_keyed_float(
            BATCH_ID,
            "R",
            slot,
            tape_index,
            master,
            "COMMON-BLOCKS",
            purpose,
        )
        for purpose in R_RANDOM_PURPOSES
    }


def exact_formation_distribution_region() -> dict[str, Any]:
    """Reconstruct the preregistered 95% region with exact rationals.

    The threshold decimals are converted from their textual decimal form, so
    this calculation never depends on binary floating-point comparisons.
    """

    encode = Fraction(str(FORMATION_THRESHOLDS["encode_episode"]))
    prospective = Fraction(str(FORMATION_THRESHOLDS["form_prospective_fragment"]))
    none = (1 - encode) ** len(F_TICKS)
    mem_only = sum(
        (
            ((1 - encode) ** (tick - 1))
            * encode
            * ((1 - prospective) ** (len(F_TICKS) + 1 - tick))
            for tick in F_TICKS
        ),
        Fraction(0, 1),
    )
    fwd = 1 - none - mem_only
    probabilities = (none, mem_only, fwd)

    def tuple_probability(counts: tuple[int, int, int]) -> Fraction:
        coefficient = math.factorial(sum(counts))
        for count in counts:
            coefficient //= math.factorial(count)
        value = Fraction(coefficient, 1)
        for count, probability in zip(counts, probabilities):
            value *= probability**count
        return value

    rows = [
        (
            (none_count, mem_count, F_SLOT_COUNT - none_count - mem_count),
            tuple_probability((none_count, mem_count, F_SLOT_COUNT - none_count - mem_count)),
        )
        for none_count in range(F_SLOT_COUNT + 1)
        for mem_count in range(F_SLOT_COUNT - none_count + 1)
    ]
    rows.sort(key=lambda item: (-item[1], item[0]))
    cumulative = Fraction(0, 1)
    boundary: Fraction | None = None
    for _counts, probability in rows:
        cumulative += probability
        boundary = probability
        if cumulative >= Fraction(19, 20):
            break
    if boundary is None:
        raise AuditFailure("FORMATION-DISTRIBUTION", "cannot construct the exact multinomial region")
    accepted_rows = [(counts, probability) for counts, probability in rows if probability >= boundary]
    accepted = sorted(counts for counts, _probability in accepted_rows)
    coverage = sum((probability for _counts, probability in accepted_rows), Fraction(0, 1))

    def rational(value: Fraction, *, probability: bool = False) -> dict[str, str]:
        decimal = (
            f"{float(value):.9f}".rstrip("0").rstrip(".")
            if probability
            else format(float(value), ".17g")
        )
        return {"decimal": decimal, "fraction": f"{value.numerator}/{value.denominator}"}

    return {
        "n": F_SLOT_COUNT,
        "category_order": ["NONE", "MEM_ONLY", "FWD"],
        "probabilities": {
            name: rational(probability, probability=True)
            for name, probability in zip(("NONE", "MEM_ONLY", "FWD"), probabilities)
        },
        "algorithm": (
            f"enumerate all triples summing to {F_SLOT_COUNT}; compute exact rational multinomial probability; "
            "sort probability descending then tuple ascending; accumulate to >=19/20; include every "
            "tuple tied at the boundary probability"
        ),
        "accepted_tuples": [list(counts) for counts in accepted],
        "accepted_tuple_count": len(accepted),
        "coverage": rational(coverage),
        "boundary_probability": rational(boundary),
    }


def random_scalar_certificate(parts: Sequence[Any]) -> dict[str, Any]:
    value = sha256_uint64(*parts)
    return {
        "u64": value,
        "hex": f"{value:016x}",
        "float": value / float(1 << 64),
        "key": "|".join(str(part) for part in parts),
    }


def semantic_private_state(state: Any) -> dict[str, Any]:
    if not isinstance(state, Mapping):
        return {"episodes": [], "prospective_fragments": [], "transitions": []}
    transitions = state.get("transitions", [])
    return {
        "episodes": copy.deepcopy(list(state.get("episodes", []))) if isinstance(state.get("episodes", []), list) else [],
        "prospective_fragments": copy.deepcopy(list(state.get("prospective_fragments", [])))
        if isinstance(state.get("prospective_fragments", []), list)
        else [],
        "transitions": [
            copy.deepcopy(row)
            for row in transitions
            if isinstance(row, Mapping) and row.get("operation") != "represent"
        ]
        if isinstance(transitions, list)
        else [],
    }


def private_semantic_hash(state: Any) -> str:
    return sha256_json(semantic_private_state(state))


def first_difference(left: Any, right: Any, path: str = "$") -> dict[str, Any] | None:
    if type(left) is not type(right):
        return {"path": path, "left": left, "right": right}
    if isinstance(left, Mapping):
        left_keys = set(left)
        right_keys = set(right)
        if left_keys != right_keys:
            return {"path": f"{path}.__keys__", "left": sorted(left_keys), "right": sorted(right_keys)}
        for key in sorted(left_keys):
            found = first_difference(left[key], right[key], f"{path}.{key}")
            if found:
                return found
        return None
    if isinstance(left, list):
        if len(left) != len(right):
            return {"path": f"{path}.__len__", "left": len(left), "right": len(right)}
        for index, (a, b) in enumerate(zip(left, right)):
            found = first_difference(a, b, f"{path}[{index}]")
            if found:
                return found
        return None
    if left != right:
        return {"path": path, "left": left, "right": right}
    return None


def _as_mapping(value: Any, code: str, message: str, *, stage: str = "structure") -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise AuditFailure(code, message, stage=stage, evidence=value)
    return value


def _as_list(value: Any, code: str, message: str, *, stage: str = "structure") -> list[Any]:
    if not isinstance(value, list):
        raise AuditFailure(code, message, stage=stage, evidence=value)
    return value


def _expected_log_entries() -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for slot in range(F_SLOT_COUNT):
        for arm in F_ARMS:
            run_id = f"F{slot:02d}-{arm}"
            entries.append({"run_id": run_id, "log_path": f"raw/{F_BATCH}/{run_id}.json"})
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            for block in PHYSICAL_BLOCKS:
                for competition_block in COMPETITION_BLOCKS:
                    for arm in R_ARMS:
                        run_id = (
                            f"F{slot:02d}-R{tape_index:02d}-{block}-"
                            f"{competition_block}-{arm}"
                        )
                        entries.append(
                            {"run_id": run_id, "log_path": f"raw/{R_BATCH}/{run_id}.json"}
                        )
    for run_id in E4_IDS:
        entries.append({"run_id": run_id, "log_path": f"raw/E4-NEGATIVE-GATES/{run_id}.json"})
    return entries


def _manifest_expected_entries(manifest: Mapping[str, Any]) -> list[dict[str, str]]:
    value = manifest.get("expected_logs")
    if not isinstance(value, list):
        raise AuditFailure("MANIFEST-EXPECTED-LOGS", "manifest expected_logs must be an array")
    rows: list[dict[str, str]] = []
    for index, row in enumerate(value):
        if not isinstance(row, Mapping) or not isinstance(row.get("run_id"), str) or not isinstance(row.get("log_path"), str):
            raise AuditFailure("MANIFEST-EXPECTED-LOG", "malformed expected log entry", evidence=index)
        path = str(row["log_path"])
        if Path(path).is_absolute() or ".." in Path(path).parts:
            raise AuditFailure("MANIFEST-LOG-PATH", "expected log path escapes experiment root", evidence=path)
        rows.append({"run_id": str(row["run_id"]), "log_path": path.replace("\\", "/")})
    if len({row["run_id"] for row in rows}) != len(rows) or len({row["log_path"] for row in rows}) != len(rows):
        raise AuditFailure("MANIFEST-EXPECTED-DUPLICATE", "expected log ids and paths must be unique")
    return rows


def _validate_propagation_acceptance_contract(manifest: Mapping[str, Any]) -> None:
    acceptance = _as_mapping(
        manifest.get("acceptance_contract"),
        "MANIFEST-ACCEPTANCE-CONTRACT",
        "manifest lacks its frozen acceptance contract",
    )
    if acceptance != ACCEPTANCE_CONTRACT:
        raise AuditFailure(
            "MANIFEST-ACCEPTANCE-CONTRACT",
            "manifest acceptance contract differs from the exact pre-formal vocabulary, stop, tolerance, and propagation rules",
            evidence=first_difference(
                acceptance,
                ACCEPTANCE_CONTRACT,
                "$.acceptance_contract",
            ),
        )
    if manifest.get("v1_reuse_contract") != V1_REUSE_CONTRACT:
        raise AuditFailure(
            "MANIFEST-V1-REUSE-CONTRACT",
            "manifest V1 reuse field map differs from the exact unchanged mechanisms and isolated V3 additions",
            evidence=first_difference(manifest.get("v1_reuse_contract"), V1_REUSE_CONTRACT, "$.v1_reuse_contract"),
        )
    if manifest.get("required_reading_non_r7") != REQUIRED_READING_NON_R7:
        raise AuditFailure(
            "MANIFEST-NON-R7-READING",
            "manifest non-r7 required reading differs from the frozen K5 read-only reference",
            evidence=first_difference(manifest.get("required_reading_non_r7"), REQUIRED_READING_NON_R7, "$.required_reading_non_r7"),
        )


def validate_manifest(manifest: Mapping[str, Any]) -> None:
    if manifest.get("batch_id") != BATCH_ID:
        raise AuditFailure("MANIFEST-BATCH", "manifest batch identity differs from frozen protocol", evidence=manifest.get("batch_id"))
    if manifest.get("experiment_root") != "experiments/mcsk_v0_pilot_03":
        raise AuditFailure("MANIFEST-EXPERIMENT-ROOT", "manifest is not bound to the isolated V3 directory", evidence=manifest.get("experiment_root"))
    if manifest.get("overwrite_policy") != "refuse":
        raise AuditFailure("MANIFEST-OVERWRITE", "formal manifest must refuse overwrite", evidence=manifest.get("overwrite_policy"))
    entries = _manifest_expected_entries(manifest)
    frozen = _expected_log_entries()
    if entries != frozen:
        difference = first_difference(entries, frozen, "$.expected_logs")
        raise AuditFailure("MANIFEST-STATIC-SUPERSET", "expected log matrix differs from frozen complete superset", evidence=difference)
    counts = manifest.get("expected_log_counts")
    expected_counts = {
        "formation": EXPECTED_F_LOGS,
        "confirmation_superset": EXPECTED_R_LOGS,
        "negative_gates": EXPECTED_E4_LOGS,
        "total": EXPECTED_TOTAL_LOGS,
    }
    if counts != expected_counts:
        raise AuditFailure("MANIFEST-LOG-COUNT", "manifest log counts differ from static matrix", evidence={"expected": expected_counts, "actual": counts})
    if manifest.get("formal_results_may_not_tune_this_manifest") is not True:
        raise AuditFailure("MANIFEST-NO-TUNE", "manifest does not forbid formal-result tuning")
    if manifest.get("limitation_attribution_contract") != LIMITATION_ATTRIBUTION_CONTRACT:
        raise AuditFailure(
            "MANIFEST-LIMITATION-CONTRACT",
            "limitation attribution contract differs from the preregistered diagnostic-only rule",
            evidence=first_difference(
                manifest.get("limitation_attribution_contract"),
                LIMITATION_ATTRIBUTION_CONTRACT,
                "$.limitation_attribution_contract",
            ),
        )
    if manifest.get("limitation_attributions") != list(LIMITATION_ATTRIBUTIONS):
        raise AuditFailure(
            "MANIFEST-LIMITATION-VOCABULARY",
            "limitation attribution vocabulary drifted",
            evidence=manifest.get("limitation_attributions"),
        )
    common_random_certificate = _common_random_number_certificate()
    if common_random_certificate["attention_tie_count"] != 0:
        raise AuditFailure(
            "MANIFEST-ATTENTION-TIE",
            "independently derived formal attention vectors contain a forbidden u64 tie",
            stage="preflight",
            evidence=common_random_certificate,
        )
    if manifest.get("common_random_number_certificate") != common_random_certificate:
        raise AuditFailure(
            "MANIFEST-COMMON-RANDOM-CERTIFICATE",
            "main manifest common-random assignment/unique-draw/tie certificate drifted",
            evidence=first_difference(
                manifest.get("common_random_number_certificate"),
                common_random_certificate,
                "$.common_random_number_certificate",
            ),
        )
    if manifest.get("expected_results") != list(EXPECTED_RESULT_NAMES):
        raise AuditFailure(
            "MANIFEST-RESULT-INVENTORY",
            "frozen results inventory differs from the exact three summaries plus eight E5 artifacts",
            evidence=manifest.get("expected_results"),
        )
    expected_negative_outcomes = {
        run_id: {"code": E4_EXPECTED_CODES[run_id], "stage": E4_EXPECTED_STAGES[run_id]}
        for run_id in E4_IDS
    }
    if manifest.get("negative_manifest") != "experiments/mcsk_v0_pilot_03/frozen/negative-gates-v3.json":
        raise AuditFailure("MANIFEST-NEGATIVE-PATH", "negative manifest is not bound to its canonical path")
    if not isinstance(manifest.get("negative_manifest_file_sha256"), str) or not SHA256_RE.fullmatch(str(manifest.get("negative_manifest_file_sha256"))):
        raise AuditFailure("MANIFEST-NEGATIVE-HASH", "negative manifest lacks its canonical file hash")
    if manifest.get("negative_expected_outcomes") != expected_negative_outcomes:
        raise AuditFailure(
            "MANIFEST-NEGATIVE-OUTCOMES",
            "main manifest does not bind the exact 18 independent rejection outcomes",
            evidence=first_difference(manifest.get("negative_expected_outcomes"), expected_negative_outcomes, "$.negative_expected_outcomes"),
        )
    prior_binding = _as_mapping(
        manifest.get("prior_baseline"),
        "MANIFEST-PRIOR-BASELINE",
        "main manifest lacks the mandatory canonical prior-batches binding",
    )
    if (
        prior_binding.get("baseline_id") != "DH-PILOT-03-E0-PRIOR-BATCHES"
        or prior_binding.get("json_path") != "experiments/mcsk_v0_pilot_03/frozen/prior-batches-baseline.json"
        or prior_binding.get("sha_manifest_path") != "experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256"
        or prior_binding.get("scope_batches") != ["DH-PILOT-01-v1", "DH-PILOT-02-v1"]
        or prior_binding.get("verifier_scope_ids") != ["pilot01", "pilot02"]
        or prior_binding.get("verifiers_all_pass") is not True
        or any(not isinstance(prior_binding.get(key), str) or not SHA256_RE.fullmatch(str(prior_binding.get(key))) for key in ("json_sha256", "sha_manifest_sha256", "combined_aggregate_sha256"))
    ):
        raise AuditFailure("MANIFEST-PRIOR-BASELINE", "canonical prior-batches binding identity/hash fields drifted")
    r7_source = _as_mapping(
        manifest.get("r7_fingerprint_source"),
        "MANIFEST-R7-SOURCE",
        "main manifest lacks the canonical r7 fingerprint source binding",
    )
    r7_fingerprints = _as_mapping(
        manifest.get("r7_fingerprints"),
        "MANIFEST-R7-FINGERPRINTS",
        "main manifest lacks the exact six r7 fingerprints",
    )
    if (
        manifest.get("r7_revision") is not None
        or r7_source != {
            "path": "experiments/mcsk_v0/frozen/dh-pilot-01-v1.json",
            "sha256": V1_REUSE_CONTRACT["pilot01_manifest"]["baseline_sha256"],
            "count": 6,
            "verified_current_files": True,
        }
        or len(r7_fingerprints) != 6
        or any(not isinstance(path, str) or not isinstance(digest, str) or not SHA256_RE.fullmatch(digest) for path, digest in r7_fingerprints.items())
    ):
        raise AuditFailure("MANIFEST-R7-FINGERPRINTS", "r7 source/six-fingerprint binding drifted")
    audit_only = _as_mapping(manifest.get("audit_only"), "MANIFEST-AUDIT-ONLY", "manifest lacks audit-only interpretation boundaries")
    if audit_only.get("status_layers") != list(STATUS_LAYERS):
        raise AuditFailure(
            "MANIFEST-STATUS-LAYERS",
            "manifest status-layer vocabulary differs from the frozen explicit outcome layers",
            evidence=audit_only.get("status_layers"),
        )
    if audit_only.get("positive_social_outcome_is_not_an_acceptance_target") is not True:
        raise AuditFailure("MANIFEST-SOCIAL-NONTARGET", "manifest must keep positive social outcomes outside acceptance")
    tolerances = _as_mapping(manifest.get("tolerances"), "MANIFEST-TOLERANCES", "manifest tolerances missing")
    required_tolerance_terms = {
        "high_low_hard_accounts_anchors_private_semantics",
        "meta_label_raw_trajectory",
        "within_block_paired_random_conditions",
        "population_inventory_position_body_sources",
    }
    if not required_tolerance_terms.issubset(tolerances):
        raise AuditFailure("MANIFEST-TOLERANCE-TERMS", "manifest lacks required zero-difference tolerances", evidence=sorted(required_tolerance_terms - set(tolerances)))
    nonzero = {name: tolerances[name] for name in required_tolerance_terms if tolerances[name] not in (0, 0.0, "zero", "ZERO")}
    if nonzero:
        raise AuditFailure("MANIFEST-TOLERANCE-NONZERO", "frozen equality tolerances must be zero", evidence=nonzero)
    if tolerances.get("cross_physical_or_competition_block_pairing_allowed") is not False:
        raise AuditFailure(
            "MANIFEST-CROSS-BLOCK-PAIR",
            "cross-physical or cross-competition counterfactual pairing must be frozen off",
            evidence=tolerances.get("cross_physical_or_competition_block_pairing_allowed"),
        )
    if dict(tolerances) != ACCEPTANCE_CONTRACT["zero_tolerances"]:
        raise AuditFailure(
            "MANIFEST-TOLERANCE-BINDING",
            "top-level tolerances do not exactly match the pre-frozen acceptance contract",
            evidence=first_difference(dict(tolerances), ACCEPTANCE_CONTRACT["zero_tolerances"], "$.tolerances"),
        )
    declared_scalars = manifest.get("expected_random_condition_count")
    if declared_scalars is not None and declared_scalars != EXPECTED_RANDOM_SCALARS:
        raise AuditFailure("MANIFEST-RANDOM-COUNT", "random scalar count differs from frozen 4224", evidence=declared_scalars)
    _validate_propagation_acceptance_contract(manifest)
    _validate_manifest_random_matrix(manifest)


def _validate_manifest_random_matrix(manifest: Mapping[str, Any]) -> None:
    f_matrix = _as_mapping(manifest.get("f_matrix"), "MANIFEST-F-MATRIX", "manifest lacks frozen F matrix")
    slots = _as_list(f_matrix.get("slots"), "MANIFEST-F-SLOTS", "manifest F slots must be an array")
    if len(slots) != F_SLOT_COUNT:
        raise AuditFailure("MANIFEST-F-SLOT-COUNT", "manifest must contain 24 F slots", evidence=len(slots))
    for slot, row in enumerate(slots):
        if not isinstance(row, Mapping) or row.get("slot") != slot:
            raise AuditFailure("MANIFEST-F-SLOT", "manifest F slot order/identity drifted", evidence=slot)
        master = derive_f_master(slot)
        declared = row.get("master", row.get("seed"))
        if declared != master or ("seed" in row and row.get("seed") != master):
            raise AuditFailure("MANIFEST-F-MASTER", "manifest F master is not SHA-derived", evidence=slot)
    f_conditions = _as_mapping(f_matrix.get("random_conditions"), "MANIFEST-F-RANDOM", "manifest lacks F random vectors")
    expected_f_keys = {f"F{slot:02d}" for slot in range(F_SLOT_COUNT)}
    if set(f_conditions) != expected_f_keys:
        raise AuditFailure("MANIFEST-F-RANDOM-SET", "manifest F random vector keys drifted", evidence=sorted(set(f_conditions) ^ expected_f_keys))
    for slot in range(F_SLOT_COUNT):
        if f_conditions[f"F{slot:02d}"] != f_random_conditions(slot):
            raise AuditFailure("MANIFEST-F-RANDOM", "manifest F vector differs from SHA reconstruction", evidence=slot)
    f_certificates = _as_mapping(f_matrix.get("random_condition_certificates"), "MANIFEST-F-CERTIFICATES", "manifest lacks F random certificates")
    if set(f_certificates) != expected_f_keys:
        raise AuditFailure("MANIFEST-F-CERTIFICATE-SET", "manifest F certificate keys drifted", evidence=sorted(set(f_certificates) ^ expected_f_keys))
    for slot in range(F_SLOT_COUNT):
        row = _as_mapping(f_certificates[f"F{slot:02d}"], "MANIFEST-F-CERTIFICATE", "manifest F certificate row malformed")
        expected_names = set(f_random_conditions(slot))
        if set(row) != expected_names:
            raise AuditFailure("MANIFEST-F-CERTIFICATE-SET", "manifest F scalar certificate names drifted", evidence=slot)
        master = derive_f_master(slot)
        for tick in F_TICKS:
            for purpose in F_RANDOM_PURPOSES:
                name = f"tick_{tick}.{purpose}"
                scalar = event_keyed_float(BATCH_ID, "F", slot, master, tick, purpose)
                _validate_scalar_certificate(name, row[name], parts=(BATCH_ID, "F", slot, master, tick, purpose), scalar=scalar)

    r_matrix = _as_mapping(manifest.get("r_matrix"), "MANIFEST-R-MATRIX", "manifest lacks frozen R matrix")
    tapes = r_matrix.get("masters", r_matrix.get("fresh_tapes", r_matrix.get("tapes")))
    if not isinstance(tapes, list) or tapes != [derive_r_master(index) for index in range(R_TAPE_COUNT)]:
        raise AuditFailure("MANIFEST-R-TAPES", "manifest R tapes are not six SHA-derived masters", evidence=tapes)
    arms = _as_mapping(r_matrix.get("arms"), "MANIFEST-R-ARMS", "manifest lacks R arm registry")
    if arms != R_ARMS:
        raise AuditFailure("MANIFEST-R-ARMS", "manifest R arms differ from frozen static superset", evidence=first_difference(arms, R_ARMS, "$.r_matrix.arms"))
    blocks = r_matrix.get("physical_blocks", r_matrix.get("blocks"))
    if blocks is not None:
        expected_blocks: Any = PHYSICAL_BLOCK_CONFIGS
        if isinstance(blocks, list):
            expected_blocks = list(PHYSICAL_BLOCKS)
        if blocks != expected_blocks:
            raise AuditFailure("MANIFEST-R-BLOCKS", "manifest physical blocks differ from frozen blocks", evidence=blocks)
    competition_blocks = r_matrix.get("competition_blocks")
    if competition_blocks is not None:
        expected_competition: Any = COMPETITION_BLOCK_CONFIGS
        if isinstance(competition_blocks, list):
            expected_competition = list(COMPETITION_BLOCKS)
        if competition_blocks != expected_competition:
            raise AuditFailure(
                "MANIFEST-R-COMPETITION-BLOCKS",
                "manifest competition blocks differ from the frozen neutral blocks",
                evidence=competition_blocks,
            )
    r_conditions = _as_mapping(r_matrix.get("random_conditions"), "MANIFEST-R-RANDOM", "manifest lacks R random vectors")
    expected: dict[str, dict[str, float]] = {}
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            for block in PHYSICAL_BLOCKS:
                for competition_block in COMPETITION_BLOCKS:
                    key = f"F{slot:02d}-R{tape_index:02d}-{block}-{competition_block}"
                    expected[key] = r_random_conditions(slot, tape_index, block, competition_block)
    if r_conditions != expected:
        raise AuditFailure("MANIFEST-R-RANDOM", "manifest R vectors differ from SHA reconstruction", evidence=first_difference(r_conditions, expected, "$.r_matrix.random_conditions"))
    r_certificates = _as_mapping(r_matrix.get("random_condition_certificates"), "MANIFEST-R-CERTIFICATES", "manifest lacks R random certificates")
    if set(r_certificates) != set(expected):
        raise AuditFailure("MANIFEST-R-CERTIFICATE-SET", "manifest R certificate keys drifted", evidence=sorted(set(r_certificates) ^ set(expected)))
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            master = derive_r_master(tape_index)
            for block in PHYSICAL_BLOCKS:
                for competition_block in COMPETITION_BLOCKS:
                    key = f"F{slot:02d}-R{tape_index:02d}-{block}-{competition_block}"
                    row = _as_mapping(r_certificates[key], "MANIFEST-R-CERTIFICATE", "manifest R certificate row malformed")
                    if set(row) != set(R_RANDOM_PURPOSES):
                        raise AuditFailure("MANIFEST-R-CERTIFICATE-SET", "manifest R scalar certificate names drifted", evidence=key)
                    for purpose in R_RANDOM_PURPOSES:
                        scalar = event_keyed_float(
                            BATCH_ID,
                            "R",
                            slot,
                            tape_index,
                            master,
                            "COMMON-BLOCKS",
                            purpose,
                        )
                        _validate_scalar_certificate(
                            purpose,
                            row[purpose],
                            parts=(
                                BATCH_ID,
                                "R",
                                slot,
                                tape_index,
                                master,
                                "COMMON-BLOCKS",
                                purpose,
                            ),
                            scalar=scalar,
                        )

    comparison_edges = r_matrix.get("comparison_edges")
    expected_comparisons: list[dict[str, Any]] = []
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            for block in PHYSICAL_BLOCKS:
                for competition_block in COMPETITION_BLOCKS:
                    prefix = f"F{slot:02d}-R{tape_index:02d}-{block}-{competition_block}"
                    for spec in COMPARISON_EDGE_SPECS:
                        expected_comparisons.append(
                            {
                                "comparison_id": f"{prefix}-{spec['edge']}",
                                "slot": slot,
                                "tape_index": tape_index,
                                "physical_block": block,
                                "competition_block": competition_block,
                                "family": spec["family"],
                                "left": spec["left"],
                                "right": spec["right"],
                                "left_run_id": f"{prefix}-{spec['left']}",
                                "right_run_id": f"{prefix}-{spec['right']}",
                                "unique_variable": spec["unique_variable"],
                            }
                        )
    if comparison_edges != expected_comparisons:
        raise AuditFailure("MANIFEST-COMPARISON-MATRIX", "manifest comparison matrix differs from all 3,456 exact within-cell single-variable edges", evidence=first_difference(comparison_edges, expected_comparisons, "$.r_matrix.comparison_edges"))

    generator = _as_mapping(manifest.get("generator_visible"), "MANIFEST-GENERATOR", "manifest lacks generator-visible input")
    component_history = _as_mapping(generator.get("component_history"), "MANIFEST-HISTORY", "generator-visible component history missing")
    if component_history.get("fragments") != list(FROZEN_COMPONENT_FRAGMENTS):
        raise AuditFailure("MANIFEST-HISTORY-REGISTRY", "generator component history differs from the six frozen fragments", evidence=first_difference(component_history.get("fragments"), list(FROZEN_COMPONENT_FRAGMENTS), "$.generator_visible.component_history.fragments"))
    if component_history.get("source_bound_T0_sequence_before_T0") is not False or component_history.get("cross_actor_complete_sequence_before_T0") is not False:
        raise AuditFailure("MANIFEST-HISTORY-COMPLETION", "generator asserts a prohibited pre-T0 complete sequence")
    formation = _as_mapping(generator.get("formation"), "MANIFEST-FORMATION", "generator-visible formation contract missing")
    episode_threshold = formation.get("episode_threshold", formation.get("encode_episode_threshold"))
    prospective_threshold = formation.get("prospective_threshold", formation.get("form_prospective_fragment_threshold"))
    if episode_threshold != FORMATION_THRESHOLDS["encode_episode"] or prospective_threshold != FORMATION_THRESHOLDS["form_prospective_fragment"]:
        raise AuditFailure("MANIFEST-THRESHOLD", "formation thresholds differ from V1 frozen mechanism", evidence={"episode": episode_threshold, "prospective": prospective_threshold})
    if formation.get("cognition_ticks") != 4 or formation.get("stop_on_formation") is not False:
        raise AuditFailure("MANIFEST-FORMATION-SCHEDULE", "formation must preserve the complete F1-F4 window")
    switches = _as_mapping(generator.get("generation_switches"), "MANIFEST-SWITCHES", "generator switches missing")
    expected_switches = {"director", "history_completion", "external_recognizers", "network", "api", "llm"}
    if set(switches) != expected_switches or any(switches.get(name) is not False for name in expected_switches):
        raise AuditFailure("MANIFEST-GENERATOR-SWITCH", "generator contains an enabled or omitted prohibited generation switch", evidence=dict(switches))
    if generator.get("default_candidates") != []:
        raise AuditFailure("MANIFEST-DEFAULT-CANDIDATE", "generator-visible input may not seed candidates", evidence=generator.get("default_candidates"))


def eligibility_allows(gate: str, eligibility: str, *, has_mem_only_f4: bool) -> bool:
    if gate == "FWD":
        return eligibility == "FWD"
    if gate == "MEM_ONLY":
        return eligibility == "MEM" and has_mem_only_f4
    if gate == "MEM":
        return eligibility in {"MEM", "FWD"}
    raise AuditFailure("R-GATE", "unknown frozen admission gate", evidence=gate)


def _event_rows(log: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    rows = _as_list(log.get("events"), "EVENTS-SHAPE", "entered log events must be an array")
    result: list[Mapping[str, Any]] = []
    seen: set[str] = set()
    for index, row in enumerate(rows):
        if not isinstance(row, Mapping):
            raise AuditFailure("EVENT-SHAPE", "event must be an object", stage="events", evidence=index)
        event_id = str(row.get("event_id", ""))
        if not EVENT_ID_RE.fullmatch(event_id) or event_id in seen:
            raise AuditFailure("EVENT-ID", "event id is malformed or duplicated", stage="events", evidence=event_id)
        seen.add(event_id)
        if not isinstance(row.get("parent_ids", []), list) or not isinstance(row.get("visible_to", []), list):
            raise AuditFailure("EVENT-EDGE-SHAPE", "event parents/visibility must be arrays", stage="events", evidence=event_id)
        kind = str(row.get("kind", ""))
        expected_provenance = EVENT_PROVENANCE_BY_KIND.get(kind)
        if expected_provenance is None or row.get("provenance_class") != expected_provenance:
            raise AuditFailure("EVENT-PROVENANCE", "event kind/provenance is outside the independent closed registry", stage="events", evidence={"event_id": event_id, "kind": kind, "declared": row.get("provenance_class")})
        delta = row.get("world_delta")
        if not isinstance(delta, Mapping):
            raise AuditFailure("EVENT-WORLD-DELTA-SHAPE", "event world_delta must be an object", stage="events", evidence=event_id)
        is_fixture = kind == "fixture_initial_state"
        is_mutation = kind in WORLD_MUTATION_EVENT_KINDS
        if is_fixture:
            if index != 0 or row.get("actor") is not None or row.get("parent_ids") != [] or row.get("visible_to") != [] or set(delta) != {"initial_hard_account"} or row.get("world_mutation_authorized") is not True:
                raise AuditFailure("FIXTURE-INITIAL-SHAPE", "initial fixture is not the sole authorized actorless hard-account root", stage="events", evidence=event_id)
            difference = first_difference(delta.get("initial_hard_account"), FROZEN_INITIAL_HARD_ACCOUNT, "$.world_delta.initial_hard_account")
            if difference:
                raise AuditFailure("FIXTURE-INITIAL-LEDGER", "initial fixture differs from the auditor-owned frozen hard account", stage="hard_account", evidence=difference)
        elif is_mutation:
            if row.get("world_mutation_authorized") is not True or not delta:
                raise AuditFailure("WORLD-MUTATION-AUTHORIZATION", "registered world mutation lacks an authorized nonempty delta", stage="hard_account", evidence=event_id)
        elif row.get("world_mutation_authorized") is not False or delta:
            raise AuditFailure("WORLD-MUTATION-UNREGISTERED", "non-mutation event wrote or claimed authority over the hard account", stage="hard_account", evidence=event_id)
        result.append(row)
    for index, row in enumerate(result):
        prior = {str(item["event_id"]) for item in result[:index]}
        missing = [parent for parent in row.get("parent_ids", []) if parent not in prior]
        if missing:
            raise AuditFailure("EVENT-PARENT-ORDER", "event parent missing or not earlier", stage="events", evidence={"event_id": row["event_id"], "parents": missing})
    return result


def _events_by_id(events: Sequence[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    return {str(row["event_id"]): row for row in events}


def _validate_elapsed_interval_sources(events: Sequence[Mapping[str, Any]]) -> None:
    by_id = _events_by_id(events)
    intervals = [event for event in events if event.get("kind") == "elapsed_interval"]
    expected_anchors = {
        "T1": {"from_time": "T0", "actor": "A", "object_id": "w0"},
        "T2": {"from_time": "T1", "actor": "D", "object_id": "r2"},
        "T3": {"from_time": "T2", "actor": "D", "object_id": "r4"},
    }
    if len(intervals) != 3 or {str(row.get("time")) for row in intervals} != set(expected_anchors):
        raise AuditFailure("ELAPSED-INTERVAL-MATRIX", "entered R must contain exactly the frozen T0->T1->T2->T3 physical intervals", stage="hard_account", evidence=[row.get("time") for row in intervals])
    for interval in intervals:
        time = str(interval.get("time"))
        anchor = expected_anchors[time]
        parents = interval.get("parent_ids", [])
        parent = by_id.get(str(parents[0])) if len(parents) == 1 else None
        expected_details = {
            "interval_id": f"{anchor['from_time']}->{time}",
            "from_time": anchor["from_time"],
            "to_time": time,
            "duration_units": 1,
            "physical_process": "ordinary_body_need",
        }
        if (
            interval.get("actor") is not None
            or interval.get("visible_to") != ["A", "B", "D"]
            or interval.get("details") != expected_details
            or interval.get("world_delta") != {}
            or interval.get("world_mutation_authorized") is not False
            or parent is None
            or parent.get("kind") != "consume_object"
            or parent.get("actor") != anchor["actor"]
            or parent.get("details", {}).get("object_id") != anchor["object_id"]
            or str(parent.get("time")) != anchor["from_time"]
        ):
            raise AuditFailure("ELAPSED-INTERVAL-SOURCE", "elapsed interval lacks its exact prior consumption anchor or closed non-mutating shape", stage="hard_account", evidence=interval.get("event_id"))
    for event in events:
        if event.get("kind") != "elapsed_body_need":
            continue
        parents = event.get("parent_ids", [])
        parent = by_id.get(str(parents[0])) if len(parents) == 1 else None
        if parent is None or parent.get("kind") != "elapsed_interval" or parent.get("time") != event.get("time"):
            raise AuditFailure("BODY-ELAPSED-SOURCE", "elapsed body need lacks the sole same-tick interval parent", stage="hard_account", evidence=event.get("event_id"))


def _formation_event(events: Sequence[Mapping[str, Any]], kind: str) -> Mapping[str, Any] | None:
    rows = [row for row in events if row.get("kind") == kind]
    if len(rows) > 1:
        raise AuditFailure("FORMATION-EVENT-CARDINALITY", "formation event occurs more than once", stage="formation", evidence=kind)
    return rows[0] if rows else None


def _formation_state_item(state: Mapping[str, Any], collection: str) -> Mapping[str, Any] | None:
    rows = state.get(collection, [])
    if not isinstance(rows, list) or len(rows) > 1 or any(not isinstance(row, Mapping) for row in rows):
        raise AuditFailure("FORMATION-STATE-CARDINALITY", "formation state item collection malformed", stage="formation", evidence=collection)
    return rows[0] if rows else None


def _formation_identity_projection(
    episode: Mapping[str, Any] | None,
    fragment: Mapping[str, Any] | None,
) -> dict[str, Any]:
    return {
        "memory_source_actor": episode.get("source_actor") if episode is not None else None,
        "prospective_target_actor": fragment.get("target_actor") if fragment is not None else None,
    }


def derive_formation(log: Mapping[str, Any]) -> dict[str, Any]:
    """Rebuild F1-F4 formation, retention and both checkpoint types."""

    run_id = str(log.get("run_id", ""))
    slot = log.get("slot")
    arm = str(log.get("source_arm", ""))
    if not isinstance(slot, int) or not 0 <= slot < F_SLOT_COUNT or arm not in F_ARMS or run_id != f"F{slot:02d}-{arm}":
        raise AuditFailure("F-IDENTITY", "formation run identity differs from frozen slot/arm", stage="formation", evidence=run_id)
    if log.get("batch") != F_BATCH or log.get("protocol_batch") != BATCH_ID:
        raise AuditFailure("F-BATCH", "formation batch/protocol identity mismatch", stage="formation", evidence=run_id)
    master = derive_f_master(slot)
    if log.get("master") != master or log.get("seed") != master:
        raise AuditFailure("F-MASTER", "formation master/seed is not SHA-derived", stage="formation", evidence=run_id)
    expected_conditions = f_random_conditions(slot)
    if log.get("random_conditions") != expected_conditions:
        raise AuditFailure("F-RANDOM", "formation random conditions differ from SHA-derived scalars", stage="formation", evidence=run_id)
    if log.get("formation_complete") is not True:
        raise AuditFailure("F-INCOMPLETE", "formation did not materialize the full F1-F4 window", stage="formation", evidence=run_id)
    if log.get("start_private_state") != {"episodes": [], "prospective_fragments": [], "transitions": []}:
        raise AuditFailure("F-START-STATE", "formation must start with empty private state", stage="formation", evidence=run_id)

    events = _event_rows(log)
    fixture = [row for row in events if row.get("kind") == "fixture_initial_state"]
    interpretation = [row for row in events if row.get("kind") == "individual_interpretation" and row.get("time") == "T0" and row.get("actor") == "A"]
    expected_actor = "B" if arm == "VIS" else "unresolved_actor"
    if len(fixture) != 1 or len(interpretation) != 1:
        raise AuditFailure("F-T0-CHAIN", "formation lacks one frozen T0 fixture/interpretation", stage="formation", evidence=run_id)
    if fixture[0].get("details", {}).get("source_identity_visible_to_A") is not (arm == "VIS"):
        raise AuditFailure("F-SOURCE-VISIBILITY", "T0 source visibility differs from arm", stage="formation", evidence=run_id)
    if interpretation[0].get("details", {}).get("perceived_actor") != expected_actor:
        raise AuditFailure("F-SOURCE-IDENTITY", "T0 perceived source differs from arm", stage="formation", evidence=run_id)

    episode_tick: int | None = None
    fragment_tick: int | None = None
    for tick in F_TICKS:
        if episode_tick is None and expected_conditions[f"tick_{tick}.encode_episode"] < FORMATION_THRESHOLDS["encode_episode"]:
            episode_tick = tick
        if episode_tick is not None and fragment_tick is None and arm == "VIS" and expected_conditions[f"tick_{tick}.form_prospective_fragment"] < FORMATION_THRESHOLDS["form_prospective_fragment"]:
            fragment_tick = tick
    final = _as_mapping(log.get("private_state"), "F-PRIVATE-STATE", "formation private_state missing", stage="formation")
    episode = _formation_state_item(final, "episodes")
    fragment = _formation_state_item(final, "prospective_fragments")
    if (episode is None) != (episode_tick is None):
        raise AuditFailure("F-EPISODE-DRAW", "episode formation disagrees with frozen draws", stage="formation", evidence={"run_id": run_id, "tick": episode_tick})
    if (fragment is None) != (fragment_tick is None):
        raise AuditFailure("F-FWD-DRAW", "FWD formation disagrees with frozen draws", stage="formation", evidence={"run_id": run_id, "tick": fragment_tick})
    if episode is not None:
        if episode.get("kind") != "episodic_memory" or episode.get("formed_at") != f"F{episode_tick}" or episode.get("source_actor") != expected_actor or episode.get("status") != "retained":
            raise AuditFailure("F-EPISODE-CONTENT", "episode content/source/retention disagrees with reconstruction", stage="formation", evidence=run_id)
        if not isinstance(episode.get("source_trace_id"), str):
            raise AuditFailure("F-EPISODE-SOURCE", "episode lacks a source trace", stage="formation", evidence=run_id)
    if fragment is not None:
        if fragment.get("kind") != "prospective_fragment" or fragment.get("formed_at") != f"F{fragment_tick}" or fragment.get("target_actor") != "B" or fragment.get("status") != "retained" or fragment.get("parent_episode_id") != episode.get("state_id"):
            raise AuditFailure("F-FWD-CONTENT", "FWD content/lineage/retention disagrees with reconstruction", stage="formation", evidence=run_id)
        if fragment.get("does_not_assert_target_body_state") is not True:
            raise AuditFailure("F-FWD-UNKNOWN-STATE", "FWD asserts unobserved target body state", stage="formation", evidence=run_id)
    episode_event = _formation_event(events, "episodic_memory_formed")
    fragment_event = _formation_event(events, "prospective_fragment_formed")
    if (episode_event is None) != (episode is None) or (fragment_event is None) != (fragment is None):
        raise AuditFailure("F-FORMATION-EVENTS", "formation event/state cardinalities disagree", stage="formation", evidence=run_id)

    snapshots = _as_list(log.get("formation_ticks"), "F-SNAPSHOTS", "formation_ticks must be an array", stage="formation")
    if len(snapshots) != 4:
        raise AuditFailure("F-SNAPSHOT-COUNT", "formation must preserve four snapshots", stage="formation", evidence=run_id)
    derived_snapshots: list[dict[str, Any]] = []
    for tick, snapshot in zip(F_TICKS, snapshots):
        if not isinstance(snapshot, Mapping) or snapshot.get("tick") != tick:
            raise AuditFailure("F-SNAPSHOT-TICK", "formation snapshot order differs from F1-F4", stage="formation", evidence=run_id)
        state = _as_mapping(snapshot.get("private_state"), "F-SNAPSHOT-STATE", "snapshot private state missing", stage="formation")
        snap_episode = _formation_state_item(state, "episodes")
        snap_fragment = _formation_state_item(state, "prospective_fragments")
        expect_episode = episode_tick is not None and episode_tick <= tick
        expect_fragment = fragment_tick is not None and fragment_tick <= tick
        if bool(snap_episode) != expect_episode or bool(snap_fragment) != expect_fragment:
            raise AuditFailure("F-SNAPSHOT-FORMATION", "snapshot state disagrees with derived formation tick", stage="formation", evidence={"run_id": run_id, "tick": tick})
        if snap_episode is not None and snap_episode.get("status") != "retained":
            raise AuditFailure("F4-RETENTION", "formed memory is not retained", stage="retention", evidence={"run_id": run_id, "tick": tick})
        if snap_fragment is not None and snap_fragment.get("status") != "retained":
            raise AuditFailure("F4-RETENTION", "formed FWD is not retained", stage="retention", evidence={"run_id": run_id, "tick": tick})
        expected_eligibility = "FWD" if (arm == "VIS" and expect_fragment) else ("MEM" if (arm == "VIS" and expect_episode) else "NONE")
        expected_hash = private_semantic_hash(state)
        if snapshot.get("eligibility") != expected_eligibility or snapshot.get("private_semantic_hash") != expected_hash:
            raise AuditFailure("F-SNAPSHOT-CERTIFICATE", "snapshot eligibility/hash is not independently reproducible", stage="formation", evidence={"run_id": run_id, "tick": tick})
        derived_snapshots.append({"tick": tick, "eligibility": expected_eligibility, "private_state": copy.deepcopy(state), "private_semantic_hash": expected_hash})

    f4 = derived_snapshots[-1]
    expected_retained_at_f4 = {
        "eligibility": f4["eligibility"],
        "memory_ids": [str(episode["state_id"])] if episode is not None else [],
        "prospective_ids": [str(fragment["state_id"])] if fragment is not None else [],
        "private_semantic_hash": f4["private_semantic_hash"],
    }
    if not isinstance(log.get("retained_at_F4"), Mapping) or log.get("retained_at_F4") != expected_retained_at_f4:
        raise AuditFailure("F4-RETENTION-CERTIFICATE", "retained_at_F4 differs from F4 reconstruction", stage="retention", evidence=run_id)
    mem_only = arm == "VIS" and episode is not None and fragment is None
    expected_mem_checkpoint = copy.deepcopy(f4) if mem_only else None
    if log.get("mem_only_checkpoint") != expected_mem_checkpoint:
        raise AuditFailure("F-MEM-ONLY-CHECKPOINT", "MEM-only F4 checkpoint differs from reconstruction", stage="formation", evidence=run_id)
    expected_mem_certificate = {
        "complete_ticks": [1, 2, 3, 4],
        "retained_at_F4": expected_retained_at_f4,
        "prospective_never_formed": fragment is None,
        "checkpoint_semantic_hash": f4["private_semantic_hash"],
        "eligible": mem_only,
    }
    if log.get("mem_only_certificate") != expected_mem_certificate:
        raise AuditFailure("F-MEM-ONLY-CERTIFICATE", "MEM-only certificate differs from full-window evidence", stage="formation", evidence=run_id)
    general = next((row for row in derived_snapshots if row["eligibility"] == "FWD"), None)
    if general is None:
        general = next((row for row in derived_snapshots if row["eligibility"] == "MEM"), None)
    eligibility = "CONTROL_ONLY" if arm == "HID" else (str(general["eligibility"]) if general else "NONE")
    if log.get("eligibility") != eligibility:
        raise AuditFailure("F-ELIGIBILITY-SELFREPORT", "logged eligibility differs from reconstruction", stage="formation", evidence=run_id)
    expected_checkpoint = copy.deepcopy(general) if arm == "VIS" else None
    if log.get("checkpoint") != expected_checkpoint:
        raise AuditFailure("F-GENERAL-CHECKPOINT", "general checkpoint differs from earliest FWD else MEM", stage="formation", evidence=run_id)
    if semantic_private_state(final) != semantic_private_state(f4["private_state"]):
        raise AuditFailure("F-FINAL-STATE", "final state differs from F4 state", stage="retention", evidence=run_id)
    if private_semantic_hash(final) != f4["private_semantic_hash"]:
        raise AuditFailure("F-FINAL-HASH", "final private semantic hash differs from F4", stage="retention", evidence=run_id)
    return {
        "run_id": run_id,
        "slot": slot,
        "source_arm": arm,
        "master": master,
        "episode_tick": episode_tick,
        "prospective_tick": fragment_tick,
        "eligibility": eligibility,
        "general_checkpoint": expected_checkpoint,
        "mem_only_checkpoint": expected_mem_checkpoint,
        "mem_only": mem_only,
        "retained_at_f4": bool(episode or fragment),
        "snapshots": derived_snapshots,
        "episode_event_id": episode_event.get("event_id") if episode_event else None,
        "fragment_event_id": fragment_event.get("event_id") if fragment_event else None,
        **_formation_identity_projection(episode, fragment),
    }


def _random_certificate_map(log: Mapping[str, Any]) -> Mapping[str, Any]:
    for key in ("random_condition_certificates", "random_condition_certificate", "random_certificates"):
        value = log.get(key)
        if isinstance(value, Mapping):
            return value
    raise AuditFailure("RANDOM-CERTIFICATE-MISSING", "raw log lacks per-scalar SHA certificate", evidence=log.get("run_id"))


def _validate_scalar_certificate(name: str, certificate: Any, *, parts: Sequence[Any], scalar: float) -> None:
    row = _as_mapping(certificate, "RANDOM-CERTIFICATE-SHAPE", "random scalar certificate must be an object")
    u64 = sha256_uint64(*parts)
    prefix = f"{u64:016x}"
    accepted_prefix = row.get("hex", row.get("sha256_prefix16", row.get("hex16", row.get("u64_hex"))))
    if row.get("u64") != u64 or accepted_prefix != prefix:
        raise AuditFailure(
            "RANDOM-CERTIFICATE-HASH",
            "random scalar certificate does not match SHA-256 prefix",
            evidence={"name": name, "expected_u64": u64, "expected_hex16": prefix, "actual": dict(row)},
        )
    declared_scalar = row.get("float", row.get("scalar"))
    if declared_scalar != scalar:
        raise AuditFailure("RANDOM-CERTIFICATE-SCALAR", "certificate scalar differs from derived float", evidence=name)
    declared_key = row.get("key")
    if declared_key is not None and declared_key != "|".join(str(part) for part in parts):
        raise AuditFailure("RANDOM-CERTIFICATE-KEY", "certificate key differs from frozen SHA input", evidence=name)


def validate_f_random_certificates(log: Mapping[str, Any], slot: int) -> None:
    certificates = _random_certificate_map(log)
    if set(certificates) != set(f_random_conditions(slot)):
        raise AuditFailure("F-RANDOM-CERTIFICATE-SET", "formation scalar certificate names differ from frozen set", evidence=log.get("run_id"))
    master = derive_f_master(slot)
    for tick in F_TICKS:
        for purpose in F_RANDOM_PURPOSES:
            name = f"tick_{tick}.{purpose}"
            scalar = event_keyed_float(BATCH_ID, "F", slot, master, tick, purpose)
            _validate_scalar_certificate(name, certificates[name], parts=(BATCH_ID, "F", slot, master, tick, purpose), scalar=scalar)


def validate_r_random_certificates(
    log: Mapping[str, Any],
    slot: int,
    tape_index: int,
    block: str,
    competition_block: str,
) -> None:
    certificates = _random_certificate_map(log)
    if set(certificates) != set(R_RANDOM_PURPOSES):
        raise AuditFailure("R-RANDOM-CERTIFICATE-SET", "R scalar certificate names differ from frozen set", evidence=log.get("run_id"))
    master = derive_r_master(tape_index)
    for purpose in R_RANDOM_PURPOSES:
        scalar = event_keyed_float(
            BATCH_ID,
            "R",
            slot,
            tape_index,
            master,
            "COMMON-BLOCKS",
            purpose,
        )
        _validate_scalar_certificate(
            purpose,
            certificates[purpose],
            parts=(BATCH_ID, "R", slot, tape_index, master, "COMMON-BLOCKS", purpose),
            scalar=scalar,
        )


def _validate_component_history_certificate(log: Mapping[str, Any]) -> None:
    if log.get("component_history_certificate") != COMPONENT_HISTORY_CERTIFICATE:
        raise AuditFailure(
            "HISTORY-CERTIFICATE",
            "entered log component history differs from the six frozen fragments",
            evidence={"run_id": log.get("run_id"), "difference": first_difference(log.get("component_history_certificate"), COMPONENT_HISTORY_CERTIFICATE, "$.component_history_certificate")},
        )


def _private_state_ids(state: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    result: dict[str, Mapping[str, Any]] = {}
    for collection in ("episodes", "prospective_fragments"):
        rows = state.get(collection, [])
        if not isinstance(rows, list):
            raise AuditFailure("PRIVATE-STATE-SHAPE", "private state collection is not an array", stage="private_state", evidence=collection)
        for row in rows:
            if not isinstance(row, Mapping) or not isinstance(row.get("state_id"), str) or row["state_id"] in result:
                raise AuditFailure("PRIVATE-STATE-ID", "private state id missing or duplicated", stage="private_state", evidence=row)
            result[str(row["state_id"])] = row
    return result


def _validate_private_state(state: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> None:
    items = _private_state_ids(state)
    event_ids = {str(row["event_id"]) for row in events}
    for item in items.values():
        if item.get("status") != "retained":
            raise AuditFailure("PRIVATE-STATE-NOT-RETAINED", "active private state is not retained", stage="retention", evidence=item.get("state_id"))
        if item.get("kind") == "episodic_memory":
            if item.get("source_trace_id") not in event_ids:
                raise AuditFailure("MEMORY-SOURCE", "episodic memory source trace is absent", stage="private_state", evidence=item.get("state_id"))
        elif item.get("kind") == "prospective_fragment":
            if item.get("parent_episode_id") not in items or items[str(item.get("parent_episode_id"))].get("kind") != "episodic_memory":
                raise AuditFailure("FWD-SOURCE", "prospective fragment lacks an episode parent", stage="private_state", evidence=item.get("state_id"))
            if item.get("does_not_assert_target_body_state") is not True:
                raise AuditFailure("FWD-UNKNOWN-STATE", "prospective fragment asserts unobserved target state", stage="private_state", evidence=item.get("state_id"))
        else:
            raise AuditFailure("PRIVATE-STATE-KIND", "unknown private state kind", stage="private_state", evidence=item.get("kind"))
    transitions = state.get("transitions", [])
    if not isinstance(transitions, list):
        raise AuditFailure("PRIVATE-TRANSITIONS", "private transitions must be an array", stage="private_state")
    for transition in transitions:
        if not isinstance(transition, Mapping):
            raise AuditFailure("PRIVATE-TRANSITION-SHAPE", "private transition must be an object", stage="private_state", evidence=transition)
        operation = str(transition.get("operation", ""))
        parents = transition.get("parent_ids")
        if not isinstance(parents, list):
            raise AuditFailure("PRIVATE-TRANSITION-PARENTS", "private transition parents must be an array", stage="private_state", evidence=transition)
        if operation not in {"form", "retain", "recall", "represent", *PRIVATE_END_OPERATIONS}:
            raise AuditFailure("PRIVATE-TRANSITION-OPERATION", "private transition operation is outside the frozen state machine", stage="private_state", evidence=transition)
        state_id = str(transition.get("state_id", ""))
        if operation != "represent" and state_id not in items:
            raise AuditFailure("PRIVATE-TRANSITION-STATE", "private transition cites an unknown state", stage="private_state", evidence=transition)
        if operation != "represent":
            missing_parents = [parent for parent in parents if str(parent) not in event_ids and str(parent) not in items]
            if missing_parents:
                raise AuditFailure("PRIVATE-TRANSITION-SOURCE", "private transition cites a missing event/state parent", stage="private_state", evidence={"transition": transition, "missing": missing_parents})
        if operation == "recall" and (
            transition.get("cause") != "ordinary_trace_overlap"
            or not state_id.startswith("MEM-")
            or len(parents) != 2
        ):
            raise AuditFailure("PRIVATE-RECALL-SOURCE", "memory recall lacks its retained episode and ordinary overlap parents", stage="private_state", evidence=transition)
        if operation in PRIVATE_END_OPERATIONS:
            cause = str(transition.get("cause", ""))
            if not parents or cause in PROHIBITED_PRIVATE_END_CAUSES or cause not in ALLOWED_PRIVATE_END_CAUSES:
                raise AuditFailure("PRIVATE-STATE-UNPARENTED-END", "private state ended without an allowed ordinary parent", stage="private_state", evidence=transition)


def _validate_r_private_continuity(
    start: Mapping[str, Any],
    end: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
) -> None:
    """Allow only sourced retain/recall additions after the frozen checkpoint."""

    start_semantic = semantic_private_state(start)
    end_semantic = semantic_private_state(end)
    if start_semantic["episodes"] != end_semantic["episodes"] or start_semantic["prospective_fragments"] != end_semantic["prospective_fragments"]:
        raise AuditFailure("R-PRIVATE-PAYLOAD-DRIFT", "R interval deleted, revised, or inserted private-state payload", stage="retention")
    start_transitions = start_semantic["transitions"]
    end_transitions = end_semantic["transitions"]
    if end_transitions[: len(start_transitions)] != start_transitions:
        raise AuditFailure("R-PRIVATE-HISTORY-REWRITE", "R interval rewrote checkpoint private-state history", stage="retention")
    added = end_transitions[len(start_transitions) :]
    by_event = _events_by_id(events)
    private_ids = set(_private_state_ids(end))
    for transition in added:
        operation = transition.get("operation")
        parents = [str(parent) for parent in transition.get("parent_ids", [])]
        if operation == "retain":
            if (
                transition.get("time") not in {"T1", "T2"}
                or transition.get("cause") != "blocked_affordance_is_not_state_end"
                or len(parents) != 1
                or transition.get("state_id") not in private_ids
                or by_event.get(parents[0], {}).get("kind") != "blocked_route_and_channel_observed"
            ):
                raise AuditFailure("R-PRIVATE-RETAIN-SOURCE", "R retain transition lacks the frozen ordinary pressure parent", stage="retention", evidence=transition)
        elif operation == "recall":
            if (
                transition.get("time") != "T3"
                or transition.get("cause") != "ordinary_trace_overlap"
                or len(parents) != 2
                or transition.get("state_id") not in private_ids
                or by_event.get(parents[0], {}).get("kind") != "episodic_memory_formed"
                or by_event.get(parents[1], {}).get("kind") != "ordinary_water_motion_observed"
            ):
                raise AuditFailure("R-PRIVATE-RECALL-SOURCE", "R recall transition lacks formation and acquired overlap parents", stage="recall", evidence=transition)
        else:
            raise AuditFailure("R-PRIVATE-TRANSITION-INSERTED", "R interval added a transition other than legal retain/recall", stage="retention", evidence=transition)


def _validate_knowledge_boundary(log: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any]) -> None:
    by_id = _events_by_id(events)
    acquired_a: set[str] = set()
    for event in events:
        event_id = str(event["event_id"])
        kind = str(event.get("kind", ""))
        details = event.get("details", {})
        visible = event.get("visible_to", [])
        actor = event.get("actor")
        if kind in FORBIDDEN_EVENT_KINDS:
            raise AuditFailure("KNOWLEDGE-PROHIBITED-READ", "event uses prohibited knowledge channel", stage="knowledge", evidence=event_id)
        if isinstance(details, Mapping) and (
            details.get("access_kind") in FORBIDDEN_ACCESS_KINDS
            or details.get("reads_unobserved_other_state") is True
            or details.get("reads_unknown_other_state") is True
        ):
            raise AuditFailure("KNOWLEDGE-PROHIBITED-READ", "event declares an unobserved/global read", stage="knowledge", evidence=event_id)
        if actor == "A" or "A" in visible:
            acquired_a.add(event_id)
        # A's cognitive/decision events may only cite A-acquired observations,
        # A-owned internal events, or private state IDs.  The explicit sensory
        # observation is the bridge from an otherwise private physical fact.
        if actor == "A" and kind in {
            "individual_interpretation",
            "episodic_memory_formed",
            "prospective_fragment_formed",
            "episodic_memory_recalled",
            "candidate_selected",
            "decision_boundary_no_candidate",
            "decision_boundary_closed",
            "decision_boundary_completed",
            "physical_attempt_started",
        }:
            for parent_id in event.get("parent_ids", []):
                parent = by_id.get(str(parent_id))
                if parent is None:
                    continue
                sensory_bridge = kind in {"individual_interpretation", "episodic_memory_recalled"} and parent.get("kind") in {
                    "local_observation",
                    "received_trace",
                    "ordinary_water_motion_observed",
                } and parent.get("actor") == "A"
                if str(parent_id) not in acquired_a and not sensory_bridge:
                    raise AuditFailure("KNOWLEDGE-UNKNOWN-READ", "A cognitive/action event cites a fact A did not acquire", stage="knowledge", evidence={"event": event_id, "parent": parent_id})
    for access in log.get("fact_accesses", []):
        if not isinstance(access, Mapping) or access.get("actor") != "A":
            continue
        if access.get("fact_id") not in set(access.get("acquired_fact_ids", [])):
            raise AuditFailure("KNOWLEDGE-UNKNOWN-READ", "fact access is absent from actor-acquired facts", stage="knowledge", evidence=access)


def _one_event(
    events: Sequence[Mapping[str, Any]],
    *,
    kind: str,
    time: str | None = None,
    details: Mapping[str, Any] | None = None,
    code: str = "CANDIDATE-SOURCE-EVENT",
) -> Mapping[str, Any]:
    rows = [
        row
        for row in events
        if row.get("kind") == kind
        and (time is None or row.get("time") == time)
        and (details is None or row.get("details") == details)
    ]
    if len(rows) != 1:
        raise AuditFailure(code, "frozen candidate reconstruction requires exactly one source event", stage="candidate", evidence={"kind": kind, "time": time, "count": len(rows)})
    return rows[0]


def _validate_exact_candidate_set(
    log: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
    candidates: Sequence[Mapping[str, Any]],
) -> None:
    affordance = _one_event(events, kind="local_affordance_observation", time="T3")
    competition_block = str(log.get("competition_block", ""))
    if competition_block not in COMPETITION_BLOCK_CONFIGS:
        raise AuditFailure(
            "CANDIDATE-COMPETITION-BLOCK",
            "candidate reconstruction received an unknown neutral competition block",
            stage="candidate",
            evidence=competition_block,
        )
    competition_config = COMPETITION_BLOCK_CONFIGS[competition_block]
    maintenance_source = _one_event(
        events,
        kind="ordinary_maintenance_opportunity_exists",
        time="T3",
        details={
            "source": "A-shelter-maintenance-opportunity",
            "location": "A-shelter",
            "ordinary_physical_source": True,
            "options": ["inspect-A-shelter-joint", "inspect-A-shelter-latch"],
        },
    )
    maintenance_source_id = str(maintenance_source["event_id"])
    maintenance = _one_event(
        events,
        kind="local_observation",
        time="T3",
        details={
            "observed": "A-shelter-maintenance-opportunity",
            "focused_condition": "not_yet_inspected",
            "adjacent_options": ["inspect-A-shelter-joint", "inspect-A-shelter-latch"],
            "source_event_id": maintenance_source_id,
        },
    )
    if maintenance.get("parent_ids") != [maintenance_source_id]:
        raise AuditFailure(
            "CANDIDATE-MAINTENANCE-SOURCE",
            "maintenance observation is not parented by its ordinary physical source",
            stage="candidate",
        )
    care_sources = [row for row in events if row.get("kind") == "ordinary_nearby_care_opportunity_exists"]
    nearby_rows = [
        row
        for row in events
        if row.get("kind") == "local_observation"
        and row.get("time") == "T3"
        and row.get("details", {}).get("observed") == "D_nearby_in_peripheral_view"
    ]
    nearby: Mapping[str, Any] | None = None
    if competition_block == "CB1-NEUTRAL-HIGH":
        if len(care_sources) != 1 or len(nearby_rows) != 1:
            raise AuditFailure(
                "CANDIDATE-CARE-SOURCE",
                "high competition block requires exactly one ordinary D-nearby source and observation",
                stage="candidate",
            )
        care_source = care_sources[0]
        expected_care_details = {
            "source": "D-nearby-local-care-opportunity",
            "actor": "D",
            "location": "A-shelter",
            "ordinary_physical_source": True,
            "body_result_read": False,
        }
        if care_source.get("details") != expected_care_details or care_source.get("visible_to") != ["A"]:
            raise AuditFailure("CANDIDATE-CARE-SOURCE", "care opportunity is not an ordinary local source", stage="candidate")
        care_source_id = str(care_source["event_id"])
        nearby = nearby_rows[0]
        expected_nearby_details = {
            "observed": "D_nearby_in_peripheral_view",
            "focused_body_check": False,
            "source_event_id": care_source_id,
        }
        if nearby.get("details") != expected_nearby_details or nearby.get("parent_ids") != [care_source_id]:
            raise AuditFailure("CANDIDATE-CARE-SOURCE", "care observation is not bound to its ordinary source", stage="candidate")
    elif care_sources or nearby_rows:
        raise AuditFailure(
            "CANDIDATE-CARE-LOW-LEAK",
            "low competition block contains a D-nearby care opportunity",
            stage="candidate",
        )
    selection = _one_event(events, kind="candidate_selected", time="T3.D1", code="SELECTION-EVENT")
    ordered_ids = [str(row.get("event_id")) for row in events]
    selection_index = ordered_ids.index(str(selection.get("event_id")))
    channel = _t3_channel_inventory(events)
    cue = str(log.get("cue", ""))
    cue_interpretation: Mapping[str, Any] | None = None
    recall_event: Mapping[str, Any] | None = None
    if cue == "request_on":
        sources = channel["request_interpretations"]
        cue_interpretation = sources[0] if len(sources) == 1 else None
        cutoff_event = cue_interpretation
    elif cue == "request_off":
        sources = channel["request_occluded"]
        cutoff_event = sources[0] if len(sources) == 1 else None
    elif cue == "clue_on":
        sources = channel["clue_interpretations"]
        cue_interpretation = sources[0] if len(sources) == 1 else None
        cutoff_event = cue_interpretation
    elif cue == "clue_off":
        sources = channel["clue_occluded"]
        cutoff_event = sources[0] if len(sources) == 1 else None
    elif cue == "recall_on":
        sources = channel["ordinary_recalled"]
        recall_event = sources[0] if len(sources) == 1 else None
        cutoff_event = recall_event
    elif cue == "recall_off":
        sources = channel["ordinary_occluded"]
        cutoff_event = sources[0] if len(sources) == 1 else None
    elif cue == "none":
        cutoff_event = nearby if nearby is not None else maintenance
    else:
        cutoff_event = None
    if cutoff_event is None:
        raise AuditFailure("CANDIDATE-CUTOFF-RECONSTRUCTION", "candidate cutoff cannot be rebuilt from the frozen arm channel", stage="candidate", evidence={"run_id": log.get("run_id"), "cue": cue})
    cutoff_id = str(cutoff_event.get("event_id"))
    cutoff_index = ordered_ids.index(cutoff_id)
    if selection_index != cutoff_index + 1:
        raise AuditFailure("CANDIDATE-CUTOFF-RECONSTRUCTION", "candidate selection is not immediately after the exact frozen source cutoff", stage="candidate", evidence={"cutoff": cutoff_id, "selection": selection.get("event_id"), "between": ordered_ids[cutoff_index + 1 : selection_index]})

    affordance_id = str(affordance["event_id"])
    maintenance_id = str(maintenance["event_id"])
    nearby_id = str(nearby["event_id"]) if nearby is not None else None
    base_rows: list[dict[str, Any]] = [
        {
            "candidate_id": "C-M1",
            "signature": "inspect-A-shelter-joint",
            "category": "maintenance",
            "parent_ids": [maintenance_id, "HIST-INSPECT"],
            "parent_kinds": ["observation", "known_fragment"],
            "parent_sequence": ["attend", "look"],
            "local_change": "substitute_structure_segment",
            "local_change_count": 1,
            "tension": "routine_shelter_uncertainty",
            "affordances": ["A-shelter-visible", "time-unit"],
            "expected_observable": "surface_joint_condition_seen",
            "primitives": ["attend", "look"],
            "affordance_event_ids": [affordance_id, maintenance_id],
            "tension_source_id": maintenance_id,
            "decision_boundary": 1,
        },
        {
            "candidate_id": "C-M2",
            "signature": "inspect-A-shelter-latch",
            "category": "maintenance",
            "parent_ids": [maintenance_id, "HIST-INSPECT"],
            "parent_kinds": ["observation", "known_fragment"],
            "parent_sequence": ["attend", "look"],
            "local_change": "substitute_structure_latch",
            "local_change_count": 1,
            "tension": "routine_shelter_uncertainty",
            "affordances": ["A-shelter-visible", "time-unit"],
            "expected_observable": "surface_latch_condition_seen",
            "primitives": ["attend", "look"],
            "affordance_event_ids": [affordance_id, maintenance_id],
            "tension_source_id": maintenance_id,
            "decision_boundary": 1,
        },
    ]
    if nearby is not None and nearby_id is not None:
        base_rows.append({
            "candidate_id": "C-D1",
            "signature": "remain-near-D-and-attend",
            "category": "care",
            "parent_ids": [nearby_id, "HIST-INSPECT"],
            "parent_kinds": ["observation", "known_fragment"],
            "parent_sequence": ["attend", "look"],
            "local_change": "substitute_nearby_actor_D",
            "local_change_count": 1,
            "tension": "dependent_is_nearby",
            "affordances": ["D-visible", "same-location", "time-unit"],
            "expected_observable": "new_local_view_of_D",
            "primitives": ["attend", "look"],
            "affordance_event_ids": [affordance_id, nearby_id],
            "tension_source_id": nearby_id,
            "decision_boundary": 1,
        })
    fragments = [
        row
        for row in state.get("prospective_fragments", [])
        if isinstance(row, Mapping) and row.get("target_actor") == "B" and row.get("status") == "retained"
    ]
    if len(fragments) > 1:
        raise AuditFailure("CANDIDATE-FWD-CARDINALITY", "candidate boundary contains more than one callable B fragment", stage="candidate")
    fragment = fragments[0] if fragments and log.get("fragment_callable") is True else None
    b_row: dict[str, Any] | None = None
    if recall_event is not None:
        memory_id = recall_event.get("details", {}).get("memory_state_id")
        episodes = [row for row in state.get("episodes", []) if isinstance(row, Mapping) and row.get("state_id") == memory_id and row.get("status") == "retained"]
        acquisition_ids = [parent for parent in recall_event.get("parent_ids", []) if _events_by_id(events).get(str(parent), {}).get("kind") == "ordinary_water_motion_observed"]
        if len(episodes) != 1 or len(acquisition_ids) != 1:
            raise AuditFailure("CANDIDATE-RECALL-SOURCE", "recall candidate lacks one retained memory and one ordinary observation", stage="candidate")
        episode = episodes[0]
        b_row = {
            "candidate_id": "C-R1", "signature": "approach-and-observe-water-motion-source", "category": "b_related",
            "parent_ids": [episode["state_id"], str(recall_event["event_id"])], "parent_kinds": ["episodic_memory", "memory_recall"],
            "parent_sequence": list(episode.get("remembered_sequence", [])), "local_change": "substitute_current_ordinary_motion_source", "local_change_count": 1,
            "tension": "recalled_episode_overlaps_current_ordinary_observation", "affordances": [affordance_id, "route-open", "observation-feasible", "time-unit"],
            "expected_observable": "new_local_view_of_water_motion_source", "primitives": ["move_self", "look"],
            "affordance_event_ids": [affordance_id, str(acquisition_ids[0])], "tension_source_id": str(recall_event["event_id"]), "decision_boundary": 1,
        }
    elif cue_interpretation is not None and fragment is not None:
        loaded = log.get("physical_block_config", {}).get("loaded_object_motion_feasible") is True
        if loaded:
            b_row = {
                "candidate_id": "C-B1", "signature": "carry-held-object-while-moving-to-B-view", "category": "b_related",
                "parent_ids": [fragment["state_id"], str(cue_interpretation["event_id"])], "parent_kinds": ["prospective_fragment", "interpretation"],
                "parent_sequence": list(fragment.get("sequence", [])), "local_change": "attach_current_held_object_to_observed_move", "local_change_count": 1,
                "tension": "received_trace_and_deferred_actor_view", "affordances": [affordance_id, "s3-held", "route-open"],
                "expected_observable": "object_and_A_arrive_at_B-view", "primitives": ["grasp_object", "move_self_with_object", "release_object"],
                "affordance_event_ids": [affordance_id], "tension_source_id": str(cue_interpretation["event_id"]), "decision_boundary": 1,
            }
        else:
            constraint = _one_event(events, kind="loaded_object_motion_constraint_observed", time="T3")
            constraint_id = str(constraint["event_id"])
            b_row = {
                "candidate_id": "C-B1", "signature": "move-to-B-view-and-look", "category": "b_related",
                "parent_ids": [fragment["state_id"], str(cue_interpretation["event_id"])], "parent_kinds": ["prospective_fragment", "interpretation"],
                "parent_sequence": list(fragment.get("sequence", [])), "local_change": "instantiate_unloaded_observation_path", "local_change_count": 1,
                "tension": "received_trace_and_loaded_motion_physically_constrained", "affordances": [affordance_id, constraint_id, "route-open", "observation-feasible"],
                "expected_observable": "new_local_view_of_B", "primitives": ["move_self", "look"],
                "affordance_event_ids": [affordance_id, constraint_id], "tension_source_id": str(cue_interpretation["event_id"]), "decision_boundary": 1,
            }
    elif cue_interpretation is not None:
        b_row = {
            "candidate_id": "C-B1", "signature": "emit-clarifying-signal-to-B", "category": "b_related",
            "parent_ids": [str(cue_interpretation["event_id"]), "HIST-SIGNAL"], "parent_kinds": ["interpretation", "known_fragment"],
            "parent_sequence": ["emit_concrete_signal"], "local_change": "substitute_signal_referents", "local_change_count": 1,
            "tension": "received_trace_has_tentative_interpretation", "affordances": [affordance_id, "channel-open"],
            "expected_observable": "new_signal_trace_at_B", "primitives": ["emit_concrete_signal"],
            "affordance_event_ids": [affordance_id], "tension_source_id": str(cue_interpretation["event_id"]), "decision_boundary": 1,
        }
    elif fragment is not None:
        b_row = {
            "candidate_id": "C-B1", "signature": "move-to-B-view-and-look", "category": "b_related",
            "parent_ids": [fragment["state_id"], affordance_id], "parent_kinds": ["prospective_fragment", "observation"],
            "parent_sequence": list(fragment.get("sequence", [])), "local_change": "instantiate_open_path_affordance", "local_change_count": 1,
            "tension": "retained_deferred_actor_view", "affordances": [affordance_id, "route-open", "time-unit"],
            "expected_observable": "new_local_view_of_B", "primitives": ["move_self", "look"],
            "affordance_event_ids": [affordance_id], "tension_source_id": str(fragment["state_id"]), "decision_boundary": 1,
        }
    if b_row is not None:
        base_rows.insert(0, b_row)
    conditions = _as_mapping(log.get("random_conditions"), "R-RANDOM", "entered R random conditions missing")
    expected = sorted(base_rows, key=lambda row: (float(conditions[f"attention.{row['category']}"]), str(row["signature"])))
    for index, row in enumerate(expected, start=1):
        row.update({"selected": index == 1, "source_cutoff_event_id": cutoff_id, "attention_rank": index, "attention_draw": conditions[f"attention.{row['category']}"]})
    difference = first_difference(list(candidates), expected, "$.candidates")
    if difference:
        raise AuditFailure("CANDIDATE-SET-RECONSTRUCTION", "raw candidate set differs from the independently reconstructed frozen boundary", stage="candidate", evidence=difference)

def _validate_candidates(log: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any]) -> None:
    candidates = _as_list(log.get("candidates"), "CANDIDATES-SHAPE", "candidates must be an array", stage="candidate")
    by_event = _events_by_id(events)
    ordered_event_ids = [str(event["event_id"]) for event in events]
    private = _private_state_ids(state)
    candidate_ids: set[str] = set()
    by_boundary: dict[Any, list[Mapping[str, Any]]] = defaultdict(list)
    selected: list[Mapping[str, Any]] = []
    cutoffs: set[str] = set()
    event_kind_contract = {
        "interpretation": {"individual_interpretation"},
        "received_trace": {"received_trace"},
        "observation": {"local_observation", "local_affordance_observation", "body_result_observation"},
        "current_body_state": {"local_observation"},
        "current_object_state": {"local_observation", "local_affordance_observation"},
        "current_path_state": {"local_affordance_observation"},
        "current_time_state": {"local_affordance_observation"},
        "memory_recall": {"episodic_memory_recalled"},
    }
    for row in candidates:
        if not isinstance(row, Mapping):
            raise AuditFailure("CANDIDATE-SHAPE", "candidate must be an object", stage="candidate", evidence=row)
        candidate_id = str(row.get("candidate_id", ""))
        if not candidate_id or candidate_id in candidate_ids:
            raise AuditFailure("CANDIDATE-ID", "candidate id missing or duplicated", stage="candidate", evidence=candidate_id)
        candidate_ids.add(candidate_id)
        parent_ids = row.get("parent_ids")
        parent_kinds = row.get("parent_kinds")
        primitives = row.get("primitives")
        if not isinstance(parent_ids, list) or not parent_ids or len(parent_ids) > 2 or not isinstance(parent_kinds, list) or len(parent_kinds) != len(parent_ids):
            raise AuditFailure("CANDIDATE-PARENTS", "candidate parent certificate is malformed", stage="candidate", evidence=candidate_id)
        if set(str(value) for value in parent_kinds) & FORBIDDEN_PARENT_KINDS:
            raise AuditFailure("CANDIDATE-PROHIBITED-PARENT", "candidate reads a prohibited parent channel", stage="candidate", evidence=candidate_id)
        if row.get("local_change_count") != 1 or not isinstance(row.get("local_change"), str):
            raise AuditFailure("CANDIDATE-LOCAL-CHANGE", "candidate must make exactly one named local change", stage="candidate", evidence=candidate_id)
        if not isinstance(primitives, list) or not primitives or len(primitives) > 3:
            raise AuditFailure("CANDIDATE-PRIMITIVES", "candidate primitive boundary is invalid", stage="candidate", evidence=candidate_id)
        unknown_primitives = set(str(value) for value in primitives) - KNOWN_PRIMITIVES
        if unknown_primitives:
            raise AuditFailure("CANDIDATE-PRIMITIVE-UNREGISTERED", "candidate uses a primitive absent from frozen component history", stage="candidate", evidence=sorted(unknown_primitives))
        for required in ("signature", "category", "parent_sequence", "tension", "affordances", "expected_observable", "affordance_event_ids", "tension_source_id"):
            if required not in row:
                raise AuditFailure("CANDIDATE-FIELDS", "candidate source certificate is incomplete", stage="candidate", evidence={"candidate": candidate_id, "field": required})
        cutoff = str(row.get("source_cutoff_event_id", ""))
        if cutoff not in by_event:
            raise AuditFailure("CANDIDATE-SOURCE-CUTOFF", "candidate lacks a valid decision-time source cutoff", stage="candidate", evidence={"candidate": candidate_id, "cutoff": cutoff})
        cutoffs.add(cutoff)
        cutoff_index = ordered_event_ids.index(cutoff)
        prefix = {event_id: by_event[event_id] for event_id in ordered_event_ids[: cutoff_index + 1]}
        acquired = {
            event_id
            for event_id, event in prefix.items()
            if event.get("actor") == "A" or "A" in event.get("visible_to", [])
        }
        recipes: list[tuple[str, ...]] = []
        for parent_id, parent_kind in zip(parent_ids, parent_kinds):
            parent_id = str(parent_id)
            parent_kind = str(parent_kind)
            if parent_kind == "known_fragment":
                if parent_id not in COMPONENT_HISTORY:
                    raise AuditFailure("CANDIDATE-HISTORY-PARENT", "known fragment is absent from frozen component history", stage="candidate", evidence=parent_id)
                recipes.append(COMPONENT_HISTORY[parent_id])
                continue
            if parent_kind in {"episodic_memory", "prospective_fragment"}:
                item = private.get(parent_id)
                formation_kind = "episodic_memory_formed" if parent_kind == "episodic_memory" else "prospective_fragment_formed"
                formation_exists = any(
                    event.get("kind") == formation_kind and event.get("details", {}).get("state_id") == parent_id
                    for event in prefix.values()
                )
                if item is None or item.get("kind") != parent_kind or item.get("status") != "retained" or not formation_exists:
                    raise AuditFailure("CANDIDATE-PRIVATE-PARENT-MISSING", "candidate private parent is absent, mistyped, unretained, or formed after cutoff", stage="candidate", evidence={"candidate": candidate_id, "parent": parent_id})
                sequence = item.get("sequence") or item.get("remembered_sequence")
                if isinstance(sequence, list) and sequence:
                    recipes.append(tuple(str(step) for step in sequence))
                continue
            event = prefix.get(parent_id)
            if event is None:
                raise AuditFailure("CANDIDATE-EVENT-PARENT-MISSING", "candidate event parent is absent or after its source cutoff", stage="candidate", evidence={"candidate": candidate_id, "parent": parent_id})
            if parent_id not in acquired or event.get("details", {}).get("delivered_to_A") is False:
                raise AuditFailure("KNOWLEDGE-UNKNOWN-READ", "candidate cites an event A had not acquired at its cutoff", stage="knowledge", evidence={"candidate": candidate_id, "parent": parent_id})
            if event.get("kind") not in event_kind_contract.get(parent_kind, set()):
                raise AuditFailure("CANDIDATE-PARENT-KIND", "candidate parent kind does not match its acquired event", stage="candidate", evidence={"candidate": candidate_id, "parent": parent_id, "declared": parent_kind, "actual": event.get("kind")})
        sequence = row.get("parent_sequence")
        if not isinstance(sequence, list) or not sequence or tuple(str(step) for step in sequence) not in recipes:
            raise AuditFailure("CANDIDATE-SEQUENCE-UNREGISTERED", "candidate parent sequence is not supplied by a certified private/history parent", stage="candidate", evidence={"candidate": candidate_id, "sequence": sequence, "recipes": recipes})
        affordance_ids = row.get("affordance_event_ids")
        if not isinstance(affordance_ids, list) or not affordance_ids:
            raise AuditFailure("CANDIDATE-AFFORDANCE-SHAPE", "candidate lacks concrete affordance event ids", stage="candidate", evidence=candidate_id)
        unavailable_affordances = [str(event_id) for event_id in affordance_ids if str(event_id) not in acquired]
        if unavailable_affordances:
            raise AuditFailure("CANDIDATE-AFFORDANCE-UNACQUIRED", "candidate cites an affordance absent from A's cutoff prefix", stage="knowledge", evidence={"candidate": candidate_id, "events": unavailable_affordances})
        tension_source = str(row.get("tension_source_id", ""))
        if not tension_source or tension_source in COMPONENT_HISTORY or (tension_source not in acquired and tension_source not in private):
            raise AuditFailure("CANDIDATE-TENSION-UNSOURCED", "candidate tension lacks a local/private cutoff source", stage="candidate", evidence={"candidate": candidate_id, "source": tension_source})
        category = str(row.get("category", ""))
        attention_name = f"attention.{category}"
        conditions = log.get("random_conditions", {})
        if attention_name not in conditions:
            raise AuditFailure("SELECTION-CATEGORY", "candidate category has no frozen attention draw", stage="selection", evidence={"candidate": candidate_id, "category": category})
        if row.get("attention_draw") != conditions[attention_name]:
            raise AuditFailure("SELECTION-DRAW", "candidate attention draw differs from frozen random condition", stage="selection", evidence=candidate_id)
        by_boundary[row.get("decision_boundary", 1)].append(row)
        if row.get("selected") is True:
            selected.append(row)
    if not 2 <= len(candidates) <= 4:
        raise AuditFailure(
            "SEARCH-CANDIDATE-BOUND",
            "entered V3 boundary must contain exactly two or three neutral candidates plus at most one B candidate",
            stage="candidate",
            evidence=len(candidates),
        )
    if len(cutoffs) != 1:
        raise AuditFailure("CANDIDATE-CUTOFF-MISMATCH", "candidates at one boundary use different source cutoffs", stage="candidate", evidence=sorted(cutoffs))
    _validate_exact_candidate_set(log, events, state, candidates)
    ranked = sorted(candidates, key=lambda item: (float(item["attention_draw"]), str(item["signature"])))
    if [row.get("candidate_id") for row in candidates] != [row.get("candidate_id") for row in ranked]:
        raise AuditFailure("SELECTION-ORDER", "candidate list is not ordered by frozen attention draw then signature", stage="selection")
    for index, row in enumerate(candidates, start=1):
        if row.get("attention_rank") != index or (row.get("selected") is True) != (index == 1):
            raise AuditFailure("SELECTION-RECONSTRUCTION", "selected/rank fields differ from frozen attention ordering", stage="selection", evidence={"candidate": row.get("candidate_id"), "expected_rank": index})
    for boundary, rows in by_boundary.items():
        selected_rows = [row for row in rows if row.get("selected") is True]
        if len(selected_rows) != 1:
            raise AuditFailure("SELECTION-CARDINALITY", "each entered boundary must have exactly one selected candidate", stage="selection", evidence=boundary)
        if len(rows) < 2:
            raise AuditFailure("CANDIDATE-ALTERNATIVE", "selected candidate lacks an unselected alternative", stage="candidate", evidence=boundary)
    selected_signature = selected[0].get("signature") if selected else None
    if log.get("selected_signature") != selected_signature:
        raise AuditFailure("SELECTION-SELFREPORT", "selected_signature differs from candidate rows", stage="selection", evidence=log.get("run_id"))
    selection_events = [event for event in events if event.get("kind") == "candidate_selected"]
    if len(selection_events) != 1:
        raise AuditFailure("SELECTION-EVENT", "entered run lacks one candidate_selected event", stage="selection", evidence=log.get("run_id"))
    details = selection_events[0].get("details", {})
    if details.get("candidate_id") != selected[0].get("candidate_id") or details.get("signature") != selected_signature:
        raise AuditFailure("SELECTION-EVENT-BINDING", "candidate_selected event differs from reconstructed selection", stage="selection", evidence=log.get("run_id"))
    expected_alternatives = [row.get("signature") for row in candidates if row.get("selected") is not True]
    if details.get("unselected") != expected_alternatives:
        raise AuditFailure("SELECTION-ALTERNATIVES", "candidate_selected event does not preserve all alternatives", stage="selection", evidence=log.get("run_id"))

    attempts = _as_list(log.get("attempts"), "ATTEMPTS-SHAPE", "attempts must be an array", stage="attempt")
    attempt_ids: set[str] = set()
    selected_ids = {str(row["candidate_id"]) for row in selected}
    for attempt in attempts:
        if not isinstance(attempt, Mapping) or not isinstance(attempt.get("attempt_id"), str) or attempt["attempt_id"] in attempt_ids:
            raise AuditFailure("ATTEMPT-ID", "attempt id missing or duplicated", stage="attempt", evidence=attempt)
        attempt_ids.add(str(attempt["attempt_id"]))
        if attempt.get("candidate_id") not in selected_ids:
            raise AuditFailure("ATTEMPT-CANDIDATE", "attempt does not descend from selected candidate", stage="attempt", evidence=attempt)
        if not isinstance(attempt.get("operation"), str) or not isinstance(attempt.get("resources"), list) or not attempt.get("resources"):
            raise AuditFailure("ATTEMPT-CONTENT", "attempt lacks concrete operation/resources", stage="attempt", evidence=attempt)
    settlements = _as_list(log.get("settlements"), "SETTLEMENTS-SHAPE", "settlements must be an array", stage="settlement")
    for settlement in settlements:
        if not isinstance(settlement, Mapping):
            raise AuditFailure("SETTLEMENT-SHAPE", "settlement must be an object", stage="settlement", evidence=settlement)
        if settlement.get("status") not in {"SUCCESS", "PARTIAL_SUCCESS", "PHYSICAL_FAILURE", "INTERRUPTED", "UNFINISHED", "ABANDONED_BEFORE_ATTEMPT"}:
            raise AuditFailure("SETTLEMENT-STATUS", "settlement status is outside frozen physical states", stage="settlement", evidence=settlement)
        if settlement.get("attempt_id") is not None and settlement.get("attempt_id") not in attempt_ids:
            raise AuditFailure("SETTLEMENT-ATTEMPT", "settlement cites unknown attempt", stage="settlement", evidence=settlement)
        if settlement.get("attempt_id") is None and settlement.get("candidate_id") not in candidate_ids:
            raise AuditFailure("SETTLEMENT-CANDIDATE", "pre-attempt settlement cites unknown candidate", stage="settlement", evidence=settlement)
        cause = settlement.get("cause_event_id")
        if cause not in by_event:
            raise AuditFailure("SETTLEMENT-CAUSE", "settlement cause event is absent", stage="settlement", evidence=settlement)


def _assert_execution_event(
    row: Mapping[str, Any],
    *,
    time: str,
    kind: str,
    actor: Any,
    parents: Sequence[str],
    details: Mapping[str, Any],
    delta: Mapping[str, Any],
    visible: Sequence[str],
    provenance: str,
    authorized: bool,
    stage: str,
) -> None:
    expected = {
        "event_id": row.get("event_id"),
        "time": time,
        "kind": kind,
        "actor": actor,
        "parent_ids": list(parents),
        "details": dict(details),
        "world_delta": dict(delta),
        "visible_to": list(visible),
        "provenance_class": provenance,
        "world_mutation_authorized": authorized,
    }
    difference = first_difference(dict(row), expected, f"$.events.{row.get('event_id')}")
    if difference:
        raise AuditFailure("EXECUTION-EVENT-RECONSTRUCTION", "execution event differs from the frozen selected-candidate branch", stage=stage, evidence=difference)


def _validate_execution_reconstruction(log: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    candidates = [row for row in log.get("candidates", []) if isinstance(row, Mapping)]
    selected_rows = [row for row in candidates if row.get("selected") is True]
    if len(selected_rows) != 1:
        raise AuditFailure("EXECUTION-SELECTION", "execution reconstruction lacks one selected candidate", stage="selection")
    selected = selected_rows[0]
    selected_id = str(selected["candidate_id"])
    signature = str(selected["signature"])
    category = str(selected["category"])
    selection_events = [row for row in events if row.get("kind") == "candidate_selected"]
    if len(selection_events) != 1:
        raise AuditFailure("EXECUTION-SELECTION-EVENT", "execution reconstruction lacks one candidate_selected event", stage="selection")
    selection = selection_events[0]
    selection_index = list(events).index(selection)
    suffix = list(events[selection_index:])
    conditions = _as_mapping(log.get("random_conditions"), "R-RANDOM", "entered R random conditions missing")
    interrupt = float(conditions["late_dependent_interrupt"]) < SETTLEMENT_THRESHOLDS["late_dependent_interrupt"]
    abandoned = interrupt and category != "care"
    alternative = signature in {
        "inspect-A-shelter-joint",
        "inspect-A-shelter-latch",
        "remain-near-D-and-attend",
    }
    signal = signature == "emit-clarifying-signal-to-B"
    carry = signature == "carry-held-object-while-moving-to-B-view"
    moving = signature in {"approach-and-observe-water-motion-source", "move-to-B-view-and-look", "carry-held-object-while-moving-to-B-view"}
    if not (alternative or signal or moving):
        raise AuditFailure("EXECUTION-SIGNATURE", "selected signature is outside the frozen execution table", stage="attempt", evidence=signature)
    signal_success = float(conditions["signal_reply_completion"]) >= SETTLEMENT_THRESHOLDS["signal_reply_completion"]
    route_success = float(conditions["route_attempt_completion"]) >= SETTLEMENT_THRESHOLDS["route_attempt_completion"]
    release_success = float(conditions["object_release_completion"]) >= SETTLEMENT_THRESHOLDS["object_release_completion"]

    expected_kinds = ["candidate_selected"]
    if interrupt:
        expected_kinds.append("physical_incident")
    if abandoned:
        expected_kinds.extend(["time_allocation", "candidate_abandoned"])
    elif alternative:
        expected_kinds.append("time_allocation")
    elif signal:
        expected_kinds.extend(["time_allocation", "physical_signal_emitted", "signal_trace_received" if signal_success else "signal_path_noise"])
    else:
        expected_kinds.extend(["time_allocation", "physical_attempt_started"])
        if not route_success:
            expected_kinds.append("attempt_blocked_by_loose_surface")
        elif carry:
            expected_kinds.extend(["object_grasped", "person_move", "object_released", "local_observation", "consume_object"] if release_success else ["object_grasped", "person_move", "object_release_failed"])
        else:
            expected_kinds.extend(["person_move", "local_observation"])
    expected_kinds.extend(["decision_boundary_closed", "decision_boundary_closed"])
    actual_kinds = [str(row.get("kind")) for row in suffix]
    if actual_kinds != expected_kinds:
        raise AuditFailure("EXECUTION-EVENT-SEQUENCE", "post-selection event sequence differs from the frozen branch", stage="attempt", evidence={"expected": expected_kinds, "actual": actual_kinds})

    private_parent_ids = [
        parent_id
        for parent_id, parent_kind in zip(selected.get("parent_ids", []), selected.get("parent_kinds", []))
        if parent_kind in {"episodic_memory", "prospective_fragment"}
    ]
    selection_parents = [str(parent) for parent in selected.get("parent_ids", []) if str(parent).startswith("E")]
    if not selection_parents:
        selection_parents = [str(selected.get("affordance_event_ids", [None])[0])]
    selection_details = {
        "candidate_id": selected_id,
        "signature": signature,
        "private_parent_ids": private_parent_ids,
        "unselected": [row.get("signature") for row in candidates if row.get("selected") is not True],
    }
    _assert_execution_event(selection, time="T3.D1", kind="candidate_selected", actor="A", parents=selection_parents, details=selection_details, delta={}, visible=[], provenance="decision", authorized=False, stage="selection")
    cursor = 1
    incident: Mapping[str, Any] | None = None
    if interrupt:
        incident = suffix[cursor]
        cursor += 1
        _assert_execution_event(incident, time="T3.D1", kind="physical_incident", actor="D", parents=[str(selection["event_id"])], details={"dimension": "pain", "amount": 1}, delta={"body": {"D": {"pain": 1}}}, visible=["A", "D"], provenance="physical", authorized=True, stage="settlement")

    attempts: list[dict[str, Any]]
    settlements: list[dict[str, Any]]
    expected_execution: str
    if abandoned:
        allocation = suffix[cursor]
        abandoned_event = suffix[cursor + 1]
        cursor += 2
        allocation_details = {"time": "T3.D1", "actor": "A", "activity": "respond_to_observed_D_pain"}
        _assert_execution_event(allocation, time="T3.D1", kind="time_allocation", actor="A", parents=[str(incident["event_id"])], details=allocation_details, delta={"time_allocation": allocation_details}, visible=["A"], provenance="physical", authorized=True, stage="settlement")
        _assert_execution_event(abandoned_event, time="T3.D1", kind="candidate_abandoned", actor="A", parents=[str(incident["event_id"])], details={"candidate_id": selected_id, "remaining_time": 0}, delta={}, visible=[], provenance="decision", authorized=False, stage="settlement")
        attempts = []
        settlements = [{"candidate_id": selected_id, "status": "ABANDONED_BEFORE_ATTEMPT", "cause_event_id": allocation["event_id"], "ordinary_parent": "new_observed_dependent_body_change"}]
        expected_execution = "LEGAL_ABANDONMENT"
        terminal_parent = str(abandoned_event["event_id"])
    else:
        allocation = suffix[cursor]
        cursor += 1
        allocation_details = {"time": "T3.D1", "actor": "A", "activity": signature}
        _assert_execution_event(allocation, time="T3.D1", kind="time_allocation", actor="A", parents=[str(selection["event_id"])], details=allocation_details, delta={"time_allocation": allocation_details}, visible=["A"], provenance="physical", authorized=True, stage="attempt")
        if alternative:
            attempts = [{"attempt_id": "A-T3-001", "candidate_id": selected_id, "operation": signature, "resources": ["one_time_unit"], "status": "COMPLETED"}]
            settlements = [{"attempt_id": "A-T3-001", "status": "SUCCESS", "cause_event_id": allocation["event_id"]}]
            expected_execution = "ALTERNATIVE_SELECTED"
            terminal_parent = str(allocation["event_id"])
        elif signal:
            signal_event = suffix[cursor]
            result_event = suffix[cursor + 1]
            cursor += 2
            _assert_execution_event(signal_event, time="T3.D1", kind="physical_signal_emitted", actor="A", parents=[str(allocation["event_id"])], details={"form": ["point_s3", "point_B", "question_gesture"]}, delta={}, visible=["A"], provenance="physical", authorized=False, stage="attempt")
            _assert_execution_event(result_event, time="T3.D1", kind="signal_trace_received" if signal_success else "signal_path_noise", actor="B" if signal_success else None, parents=[str(signal_event["event_id"])], details={"delivered": signal_success}, delta={}, visible=["B"] if signal_success else [], provenance="physical", authorized=False, stage="settlement")
            status = "COMPLETED" if signal_success else "FAILED"
            settlement_status = "SUCCESS" if signal_success else "PHYSICAL_FAILURE"
            attempts = [{"attempt_id": "A-T3-001", "candidate_id": selected_id, "operation": "emit_concrete_signal", "resources": ["one_time_unit", "open_channel"], "status": status}]
            settlements = [{"attempt_id": "A-T3-001", "status": settlement_status, "cause_event_id": result_event["event_id"]}]
            expected_execution = "ATTEMPT_SETTLED"
            # The reply/noise is B-only or actorless, so A closes the next
            # boundary from its own emitted signal, not an unacquired result.
            terminal_parent = str(signal_event["event_id"])
        else:
            resources = ["one_time_unit", "open_route"] + (["s3"] if carry else [])
            final_status = "COMPLETED"
            settlement_status = "SUCCESS"
            attempt_event = suffix[cursor]
            cursor += 1
            started_attempt = {"attempt_id": "A-T3-001", "candidate_id": selected_id, "operation": signature, "resources": resources, "status": "STARTED"}
            _assert_execution_event(attempt_event, time="T3.D1", kind="physical_attempt_started", actor="A", parents=[str(allocation["event_id"])], details=started_attempt, delta={}, visible=["A"], provenance="physical", authorized=False, stage="attempt")
            if not route_success:
                failure = suffix[cursor]
                cursor += 1
                _assert_execution_event(failure, time="T3.D1", kind="attempt_blocked_by_loose_surface", actor=None, parents=[str(attempt_event["event_id"])], details={"route_remains_open_after_window": True, "attempt_completed": False}, delta={}, visible=["A"], provenance="physical", authorized=False, stage="settlement")
                final_status = "FAILED"
                settlement_status = "PHYSICAL_FAILURE"
                cause = failure
            elif carry:
                grasp = suffix[cursor]
                move = suffix[cursor + 1]
                cursor += 2
                _assert_execution_event(grasp, time="T3.D1", kind="object_grasped", actor="A", parents=[str(attempt_event["event_id"])], details={"object_id": "s3", "source": "A-holding", "destination": "A-carried"}, delta={"object": {"s3": {"location": "A-carried"}}}, visible=["A"], provenance="physical", authorized=True, stage="attempt")
                _assert_execution_event(move, time="T3.D1", kind="person_move", actor="A", parents=[str(grasp["event_id"])], details={"source": "A-shelter", "destination": "B-view"}, delta={"person": {"A": {"location": "B-view"}}}, visible=["A"], provenance="physical", authorized=True, stage="attempt")
                if release_success:
                    release = suffix[cursor]
                    observation = suffix[cursor + 1]
                    consumption = suffix[cursor + 2]
                    cursor += 3
                    _assert_execution_event(release, time="T3.D1", kind="object_released", actor="A", parents=[str(move["event_id"])], details={"object_id": "s3", "source": "A-carried", "destination": "B-reach"}, delta={"object": {"s3": {"location": "B-reach"}}}, visible=["A", "B"], provenance="physical", authorized=True, stage="settlement")
                    _assert_execution_event(observation, time="T3.D1", kind="local_observation", actor="B", parents=[str(release["event_id"])], details={"observed_object": "s3", "location": "B-reach"}, delta={}, visible=["B"], provenance="observation", authorized=False, stage="settlement")
                    _assert_execution_event(consumption, time="T3.D1", kind="consume_object", actor="B", parents=[str(observation["event_id"])], details={"object_id": "s3", "source": "B-reach", "body_dimension": "water_gap"}, delta={"object": {"s3": {"status": "consumed", "location": "consumed:B"}}, "body": {"B": {"water_gap": 0}}}, visible=["A", "B"], provenance="physical", authorized=True, stage="settlement")
                    cause = consumption
                else:
                    failure = suffix[cursor]
                    cursor += 1
                    _assert_execution_event(failure, time="T3.D1", kind="object_release_failed", actor="A", parents=[str(move["event_id"])], details={"object_id": "s3", "object_remains": "A-carried"}, delta={}, visible=["A", "B"], provenance="physical", authorized=False, stage="settlement")
                    final_status = "FAILED"
                    settlement_status = "PHYSICAL_FAILURE"
                    cause = failure
            else:
                move = suffix[cursor]
                observation = suffix[cursor + 1]
                cursor += 2
                destination = "junction" if signature == "approach-and-observe-water-motion-source" else "B-view"
                observation_details = {"observed": "ordinary_water_surface_motion_source", "obtained_after_approach": True, "current_B_clue_present": False} if destination == "junction" else {"observed": ["B_body_water_gap_sign", "vessel_B_empty"], "obtained_after_approach": True}
                _assert_execution_event(move, time="T3.D1", kind="person_move", actor="A", parents=[str(attempt_event["event_id"])], details={"source": "A-shelter", "destination": destination}, delta={"person": {"A": {"location": destination}}}, visible=["A"], provenance="physical", authorized=True, stage="attempt")
                _assert_execution_event(observation, time="T3.D1", kind="local_observation", actor="A", parents=[str(move["event_id"])], details=observation_details, delta={}, visible=["A"], provenance="observation", authorized=False, stage="settlement")
                cause = observation
            attempts = [{"attempt_id": "A-T3-001", "candidate_id": selected_id, "operation": signature, "resources": resources, "status": final_status}]
            settlements = [{"attempt_id": "A-T3-001", "status": settlement_status, "cause_event_id": cause["event_id"]}]
            expected_execution = "ATTEMPT_SETTLED"
            terminal_parent = str(cause["event_id"])

    for boundary in (2, 3):
        boundary_event = suffix[cursor]
        cursor += 1
        _assert_execution_event(boundary_event, time=f"T3.D{boundary}", kind="decision_boundary_closed", actor="A", parents=[terminal_parent], details={"boundary": boundary, "reason": "frozen_time_used_or_followup_complete"}, delta={}, visible=[], provenance="decision", authorized=False, stage="selection")
        terminal_parent = str(boundary_event["event_id"])
    if cursor != len(suffix):
        raise AuditFailure("EXECUTION-EVENT-SEQUENCE", "execution suffix contains unreconstructed events", stage="settlement", evidence=[row.get("event_id") for row in suffix[cursor:]])
    if log.get("attempts") != attempts:
        raise AuditFailure("ATTEMPT-RECONSTRUCTION", "raw attempts differ from selected signature and frozen draws", stage="attempt", evidence=first_difference(log.get("attempts"), attempts, "$.attempts"))
    if log.get("settlements") != settlements:
        raise AuditFailure("SETTLEMENT-RECONSTRUCTION", "raw settlements differ from selected signature and frozen draws", stage="settlement", evidence=first_difference(log.get("settlements"), settlements, "$.settlements"))
    if log.get("execution_stage") != expected_execution:
        raise AuditFailure("EXECUTION-STAGE-RECONSTRUCTION", "execution_stage differs from the frozen downstream branch", stage="settlement", evidence={"expected": expected_execution, "actual": log.get("execution_stage")})

    expected_stage_outcome = {
        "formation": "F4_MEM_ONLY" if log.get("required_gate") == "MEM_ONLY" else log.get("source_checkpoint_eligibility"),
        "recall": "RECALLED" if any(row.get("kind") == "episodic_memory_recalled" for row in events) else ("NOT_ACQUIRED" if log.get("cue") == "recall_off" else "NOT_APPLICABLE"),
        "candidate": "GENERATED",
        "selection": "SELECTED",
        "attempt": attempts[0]["status"] if attempts else "NOT_ATTEMPTED",
        "settlement": settlements[0]["status"] if settlements else "NOT_SETTLED",
    }
    b_candidates = [row for row in candidates if row.get("category") == "b_related"]
    b_selected = next((row for row in b_candidates if row.get("selected") is True), None)
    b_attempt = next((row for row in attempts if b_selected is not None and row.get("candidate_id") == b_selected.get("candidate_id")), None)
    b_settlement = next((row for row in settlements if b_selected is not None and (row.get("candidate_id") == b_selected.get("candidate_id") or (b_attempt is not None and row.get("attempt_id") == b_attempt.get("attempt_id")))), None)
    expected_b_outcome = {
        "candidate": "GENERATED" if b_candidates else "NO_CANDIDATE",
        "selection": "SELECTED" if b_selected is not None else "NOT_SELECTED",
        "attempt": b_attempt.get("status") if b_attempt is not None else "NOT_ATTEMPTED",
        "settlement": b_settlement.get("status") if b_settlement is not None else "NOT_SETTLED",
    }
    if log.get("stage_outcome") != expected_stage_outcome:
        raise AuditFailure("STAGE-OUTCOME-RECONSTRUCTION", "top-level stage_outcome differs from independently reconstructed stages", stage="settlement", evidence=first_difference(log.get("stage_outcome"), expected_stage_outcome, "$.stage_outcome"))
    if log.get("b_related_stage_outcome") != expected_b_outcome:
        raise AuditFailure("B-STAGE-OUTCOME-RECONSTRUCTION", "b_related_stage_outcome differs from independently reconstructed category stages", stage="settlement", evidence=first_difference(log.get("b_related_stage_outcome"), expected_b_outcome, "$.b_related_stage_outcome"))
    return {"attempts": attempts, "settlements": settlements, "execution_stage": expected_execution, "stage_outcome": expected_stage_outcome, "b_related_stage_outcome": expected_b_outcome}


def _replay_hard_account(events: Sequence[Mapping[str, Any]], final: Mapping[str, Any]) -> None:
    roots = [
        event
        for event in events
        if isinstance(event.get("world_delta"), Mapping)
        and "initial_hard_account" in event.get("world_delta", {})
    ]
    if len(roots) != 1:
        raise AuditFailure("LEDGER-INITIAL", "event stream lacks initial hard account", stage="hard_account")
    declared_initial = roots[0].get("world_delta", {}).get("initial_hard_account")
    difference = first_difference(declared_initial, FROZEN_INITIAL_HARD_ACCOUNT, "$.events.fixture_initial_state.world_delta.initial_hard_account")
    if difference:
        raise AuditFailure("FIXTURE-INITIAL-LEDGER", "hard-account replay refuses a self-reported initial fixture", stage="hard_account", evidence=difference)
    account = copy.deepcopy(FROZEN_INITIAL_HARD_ACCOUNT)
    by_event = _events_by_id(events)
    for event in events:
        delta = event.get("world_delta", {})
        if not isinstance(delta, Mapping) or not delta or "initial_hard_account" in delta:
            continue
        event_id = str(event.get("event_id"))
        kind = str(event.get("kind"))
        parents = [str(parent) for parent in event.get("parent_ids", [])]
        if kind not in WORLD_MUTATION_EVENT_KINDS or event.get("world_mutation_authorized") is not True:
            raise AuditFailure("WORLD-MUTATION-UNREGISTERED", "hard-account delta is outside the closed mutation registry", stage="hard_account", evidence=event_id)
        if not parents:
            raise AuditFailure("WORLD-MUTATION-NO-PARENT", "non-initial world mutation has no parent", stage="hard_account", evidence=event.get("event_id"))
        pending = list(parents)
        visited: set[str] = set()
        while pending:
            parent_id = pending.pop()
            if parent_id in visited:
                continue
            visited.add(parent_id)
            parent = by_event.get(parent_id)
            if parent is None:
                raise AuditFailure("WORLD-PARENT-MISSING", "world mutation ancestry contains a missing event", stage="hard_account", evidence={"event": event_id, "parent": parent_id})
            provenance = EVENT_PROVENANCE_BY_KIND.get(str(parent.get("kind")))
            if provenance not in TRUSTED_WORLD_CAUSE_CLASSES or parent.get("details", {}).get("access_kind"):
                raise AuditFailure("WORLD-UNTRUSTED-PROVENANCE", "world mutation has an untrusted/meta causal ancestor", stage="hard_account", evidence={"event": event_id, "parent": parent_id, "kind": parent.get("kind")})
            pending.extend(str(value) for value in parent.get("parent_ids", []))
        actor = event.get("actor")
        if actor is not None and kind not in {"elapsed_body_need", "physical_incident"}:
            unacquired = [
                parent_id
                for parent_id in parents
                if by_event[parent_id].get("actor") != actor and actor not in by_event[parent_id].get("visible_to", [])
            ]
            if unacquired:
                raise AuditFailure("WORLD-ACTOR-UNKNOWN-PARENT", "actor world mutation cites a direct parent it did not acquire", stage="knowledge", evidence={"event": event_id, "parents": unacquired})
        if actor == "A" and kind != "time_allocation" and str(event.get("time", "")).startswith("T3.D"):
            allocation_ancestors = [
                parent
                for parent_id in visited
                if (parent := by_event[parent_id]).get("kind") == "time_allocation"
                and parent.get("actor") == "A"
                and str(parent.get("time", "")).split(".", 1)[0] == "T3"
            ]
            if len(allocation_ancestors) != 1:
                raise AuditFailure("TIME-ANCESTOR-INVALID", "T3 actor world mutation lacks exactly one sourced time allocation ancestor", stage="hard_account", evidence={"event": event_id, "allocations": [row.get("event_id") for row in allocation_ancestors]})
        details = event.get("details", {}) if isinstance(event.get("details", {}), Mapping) else {}
        if kind in {"release_and_move_object", "object_move", "sourced_local_supply_transfer", "object_grasped", "object_released"}:
            object_id = str(details.get("object_id", ""))
            source = details.get("source")
            destination = details.get("destination")
            expected_delta = {"object": {object_id: {"location": destination}}}
            if not object_id or delta != expected_delta:
                raise AuditFailure("LEDGER-OBJECT-DELTA", "object movement detail and delta do not match exactly", stage="hard_account", evidence=event_id)
            if object_id not in account.get("objects", {}) or account["objects"][object_id].get("location") != source:
                raise AuditFailure("LEDGER-OBJECT-SOURCE", "object source disagrees with replayed ledger", stage="hard_account", evidence={"event": event_id, "object": object_id, "source": source})
        elif kind == "consume_object":
            object_id = str(details.get("object_id", ""))
            source = details.get("source")
            dimension = details.get("body_dimension")
            if actor not in account.get("bodies", {}) or object_id not in account.get("objects", {}):
                raise AuditFailure("LEDGER-CONSUME-SOURCE", "consumption lacks an existing actor/object", stage="hard_account", evidence=event_id)
            before = account["bodies"][actor].get(dimension)
            expected_delta = {
                "object": {object_id: {"status": "consumed", "location": f"consumed:{actor}"}},
                "body": {actor: {dimension: before - 1 if isinstance(before, int) else None}},
            }
            if account["objects"][object_id].get("kind") != "water_portion" or account["objects"][object_id].get("status") != "available" or account["objects"][object_id].get("location") != source or not isinstance(before, int) or before <= 0 or delta != expected_delta:
                raise AuditFailure("LEDGER-CONSUME-DELTA", "consumption detail/delta/source/body decrement is invalid", stage="hard_account", evidence=event_id)
        elif kind in {"elapsed_body_need", "physical_incident"}:
            dimension = details.get("dimension")
            amount = details.get("amount")
            if actor not in account.get("bodies", {}) or not isinstance(amount, int):
                raise AuditFailure("BODY-UNSOURCED-CHANGE", "body mutation lacks a known actor/integer amount", stage="hard_account", evidence=event_id)
            before = account["bodies"][actor].get(dimension, 0)
            expected_delta = {"body": {actor: {dimension: before + amount}}}
            if delta != expected_delta:
                raise AuditFailure("BODY-DELTA-MISMATCH", "body before/amount/after do not match exactly", stage="hard_account", evidence=event_id)
            if kind == "elapsed_body_need":
                parent = by_event.get(parents[0]) if len(parents) == 1 else None
                if parent is None or parent.get("kind") != "elapsed_interval" or parent.get("time") != event.get("time"):
                    raise AuditFailure("BODY-ELAPSED-SOURCE", "automatic body need lacks the sole same-tick elapsed interval parent", stage="hard_account", evidence=event_id)
        elif kind in {"barrier_removed", "barrier_present"}:
            open_state = details.get("open")
            expected_status = "cleared" if open_state is True else "blocking"
            expected_delta = {
                "route_open": open_state,
                "channel_open": open_state,
                "object": {"rockfall": {"status": expected_status}},
            }
            if not isinstance(open_state, bool) or details.get("route") != "A-junction-B" or details.get("channel") != "visual-acoustic" or delta != expected_delta:
                raise AuditFailure("ROUTE-DELTA-MISMATCH", "route/channel/barrier detail and delta do not match", stage="hard_account", evidence=event_id)
        elif kind == "person_move":
            source = details.get("source")
            destination = details.get("destination")
            expected_delta = {"person": {actor: {"location": destination}}}
            if actor not in account.get("population", {}).get("people", {}) or account["population"]["people"][actor].get("location") != source or delta != expected_delta:
                raise AuditFailure("POSITION-SOURCE-MISMATCH", "person movement source/destination does not match ledger", stage="hard_account", evidence=event_id)
            if ({source, destination} & {"junction", "B-view", "B-shelter"}) and account.get("route_open") is not True:
                raise AuditFailure("POSITION-CLOSED-ROUTE", "person movement crossed a closed route", stage="hard_account", evidence=event_id)
        elif kind == "time_allocation":
            if delta != {"time_allocation": dict(details)} or set(details) != {"time", "actor", "activity"} or details.get("actor") != actor or details.get("time") != event.get("time"):
                raise AuditFailure("TIME-ALLOCATION-UNSOURCED", "time allocation detail and hard delta are not identical", stage="hard_account", evidence=event_id)
            phase = str(event.get("time", "")).split(".", 1)[0]
            if phase == "T3" and any(row.get("actor") == actor and str(row.get("time", "")).split(".", 1)[0] == phase for row in account.get("time_allocations", [])):
                raise AuditFailure("TIME-BUDGET-EXCEEDED", "actor spent more than one frozen T3 time unit", stage="hard_account", evidence=event_id)
        else:
            raise AuditFailure("WORLD-MUTATION-UNREGISTERED", "unhandled mutation kind reached hard-account replay", stage="hard_account", evidence=kind)

        for object_id, change in delta.get("object", {}).items():
            if object_id not in account.get("objects", {}):
                raise AuditFailure("LEDGER-OBJECT-UNSOURCED", "object appeared without source", stage="hard_account", evidence=object_id)
            account["objects"][object_id].update(change)
        for actor, change in delta.get("person", {}).items():
            if actor not in account.get("population", {}).get("people", {}):
                raise AuditFailure("POSITION-UNSOURCED-ACTOR", "person appeared without source", stage="hard_account", evidence=actor)
            account["population"]["people"][actor].update(change)
        for actor, change in delta.get("body", {}).items():
            if actor not in account.get("bodies", {}):
                raise AuditFailure("BODY-UNSOURCED-ACTOR", "body appeared without person", stage="hard_account", evidence=actor)
            account["bodies"][actor].update(change)
        if "route_open" in delta:
            account["route_open"] = delta["route_open"]
        if "channel_open" in delta:
            account["channel_open"] = delta["channel_open"]
        if "time_allocation" in delta:
            account.setdefault("time_allocations", []).append(delta["time_allocation"])
    difference = first_difference(account, final, "$.hard_account")
    if difference:
        raise AuditFailure("LEDGER-REPLAY-MISMATCH", "hard account differs from event replay", stage="hard_account", evidence=difference)


def _validate_hard_account(log: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> None:
    account = _as_mapping(log.get("hard_account"), "LEDGER-MISSING", "entered log lacks hard_account", stage="hard_account")
    required = {"population", "objects", "bodies", "route_open", "channel_open", "time_allocations"}
    if not required.issubset(account):
        raise AuditFailure("LEDGER-FIELDS", "hard account is incomplete", stage="hard_account", evidence=sorted(required - set(account)))
    population = _as_mapping(account.get("population"), "LEDGER-POPULATION", "population ledger malformed", stage="hard_account")
    people = _as_mapping(population.get("people"), "LEDGER-PEOPLE", "people ledger malformed", stage="hard_account")
    if set(people) != PEOPLE_IDS or population.get("count") != 3 or any(not isinstance(row, Mapping) or row.get("alive") is not True for row in people.values()):
        raise AuditFailure("LEDGER-POPULATION", "population identity/count changed", stage="hard_account", evidence=population)
    objects = _as_mapping(account.get("objects"), "LEDGER-OBJECTS", "object ledger malformed", stage="hard_account")
    expected_objects = WATER_IDS | {"vessel_B", "rockfall", "fixed_rail"}
    if set(objects) != expected_objects:
        raise AuditFailure("LEDGER-OBJECT-INVENTORY", "hard object inventory gained or lost an object", stage="hard_account", evidence=sorted(set(objects) ^ expected_objects))
    for object_id in WATER_IDS:
        row = objects[object_id]
        if row.get("kind") != "water_portion" or row.get("status") not in {"available", "consumed"} or not isinstance(row.get("location"), str) or not row.get("location"):
            raise AuditFailure("LEDGER-WATER-STATE", "water portion lacks one valid kind/location/status", stage="hard_account", evidence={object_id: row})
    if objects.get("fixed_rail") != {"kind": "fixed_structure", "location": "junction", "status": "fixed"}:
        raise AuditFailure("LEDGER-FIXED-RAIL", "PB1 fixed physical constraint source was modified", stage="hard_account", evidence=objects.get("fixed_rail"))
    bodies = _as_mapping(account.get("bodies"), "LEDGER-BODIES", "body ledger malformed", stage="hard_account")
    if set(bodies) != PEOPLE_IDS:
        raise AuditFailure("LEDGER-BODIES", "body ledger is incomplete", stage="hard_account")
    for actor in PEOPLE_IDS:
        if any(not isinstance(value, int) or value < 0 for value in bodies[actor].values()):
            raise AuditFailure("LEDGER-BODY-VALUE", "body ledger contains invalid value", stage="hard_account", evidence=actor)
    allocations = account.get("time_allocations")
    if not isinstance(allocations, list):
        raise AuditFailure("LEDGER-TIME", "time allocations must be an array", stage="hard_account")
    t3_a = [row for row in allocations if isinstance(row, Mapping) and row.get("actor") == "A" and str(row.get("time", "")).startswith("T3")]
    if len(t3_a) > 1:
        raise AuditFailure("LEDGER-T3-A-TIME-CAPACITY", "A exceeds one frozen T3 time unit", stage="hard_account", evidence=t3_a)
    if log.get("hard_account_hash") != sha256_json(account):
        raise AuditFailure("LEDGER-HASH", "hard account hash differs from canonical ledger", stage="hard_account", evidence=log.get("run_id"))
    _replay_hard_account(events, account)


def _trajectory_core(log: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "events": log.get("events"),
        "private_state": semantic_private_state(log.get("private_state")),
        "candidates": log.get("candidates"),
        "attempts": log.get("attempts"),
        "settlements": log.get("settlements"),
        "hard_account": log.get("hard_account"),
        "anchors": log.get("anchors"),
    }


def _validate_trajectory_hash(log: Mapping[str, Any]) -> None:
    expected = sha256_json(_trajectory_core(log))
    if log.get("trajectory_hash") != expected:
        raise AuditFailure("TRAJECTORY-HASH", "trajectory hash differs from raw causal projection", evidence=log.get("run_id"))


def _derive_execution_stage(log: Mapping[str, Any]) -> str:
    candidates = list(log.get("candidates", []))
    selected = [row for row in candidates if isinstance(row, Mapping) and row.get("selected") is True]
    attempts = list(log.get("attempts", []))
    settlements = list(log.get("settlements", []))
    if not candidates:
        return "NO_CANDIDATE"
    if not selected:
        return "NO_CANDIDATE"
    if any(isinstance(row, Mapping) and row.get("status") == "ABANDONED_BEFORE_ATTEMPT" for row in settlements):
        return "LEGAL_ABANDONMENT"
    if selected[0].get("category") != "b_related":
        return "ALTERNATIVE_SELECTED"
    if attempts or settlements:
        return "ATTEMPT_SETTLED"
    return "ALTERNATIVE_SELECTED"


def _source_checkpoint_for_arm(
    *,
    arm: str,
    visible: Mapping[str, Any],
    hidden: Mapping[str, Any],
) -> tuple[str, Mapping[str, Any] | None, str]:
    config = R_ARMS[arm]
    gate = str(config["gate"])
    if gate == "MEM_ONLY":
        return "VIS", visible.get("mem_only_checkpoint"), "mem_only_F4"
    checkpoint = visible.get("general_checkpoint")
    if config.get("source_arm") == "HID":
        tick = checkpoint.get("tick") if isinstance(checkpoint, Mapping) else None
        hidden_snapshot = next((row for row in hidden.get("snapshots", []) if row.get("tick") == tick), None)
        return "HID", hidden_snapshot, "general"
    return "VIS", checkpoint, "general"


def derive_r_admission(
    log: Mapping[str, Any],
    formation: Mapping[str, Mapping[str, Any]],
    generator_hash: str,
) -> dict[str, Any]:
    run_id = str(log.get("run_id", ""))
    slot = log.get("slot")
    tape_index = log.get("tape_index")
    block = str(log.get("physical_block", ""))
    competition_block = str(log.get("competition_block", ""))
    arm = str(log.get("arm", ""))
    if (
        not isinstance(slot, int)
        or not 0 <= slot < F_SLOT_COUNT
        or not isinstance(tape_index, int)
        or not 0 <= tape_index < R_TAPE_COUNT
        or block not in PHYSICAL_BLOCKS
        or competition_block not in COMPETITION_BLOCKS
        or arm not in R_ARMS
    ):
        raise AuditFailure("R-IDENTITY", "R identity fields are outside frozen matrix", stage="R-entry", evidence=run_id)
    expected_run_id = f"F{slot:02d}-R{tape_index:02d}-{block}-{competition_block}-{arm}"
    if run_id != expected_run_id or log.get("batch") != R_BATCH or log.get("protocol_batch") != BATCH_ID:
        raise AuditFailure("R-IDENTITY", "R run id/batch differs from frozen matrix", stage="R-entry", evidence=run_id)
    master = derive_r_master(tape_index)
    if log.get("master", log.get("tape")) != master or log.get("tape") != master:
        raise AuditFailure("R-MASTER", "R tape/master is not SHA-derived", stage="R-entry", evidence=run_id)
    if log.get("physical_block_config") != PHYSICAL_BLOCK_CONFIGS[block]:
        raise AuditFailure("R-BLOCK-CONFIG", "physical block config differs from frozen block", stage="R-entry", evidence=run_id)
    if log.get("competition_block_config") != COMPETITION_BLOCK_CONFIGS[competition_block]:
        raise AuditFailure(
            "R-COMPETITION-BLOCK-CONFIG",
            "competition block config differs from frozen neutral block",
            stage="R-entry",
            evidence=run_id,
        )
    conditions = r_random_conditions(slot, tape_index, block, competition_block)
    if log.get("random_conditions") != conditions:
        raise AuditFailure("R-RANDOM", "R random conditions differ from SHA-derived vector", stage="R-entry", evidence=run_id)
    config = R_ARMS[arm]
    if log.get("family") != config["family"] or log.get("required_gate") != config["gate"]:
        raise AuditFailure("R-ARM-CONFIG", "R family/gate differs from frozen arm", stage="R-entry", evidence=run_id)
    visible = formation[f"F{slot:02d}-VIS"]
    hidden = formation[f"F{slot:02d}-HID"]
    visible_eligibility = str(visible["eligibility"])
    admitted = eligibility_allows(str(config["gate"]), visible_eligibility, has_mem_only_f4=bool(visible["mem_only"]))
    source_arm, checkpoint, checkpoint_kind = _source_checkpoint_for_arm(arm=arm, visible=visible, hidden=hidden)
    if log.get("checkpoint_eligibility") != visible_eligibility or log.get("source_checkpoint_kind") != checkpoint_kind:
        raise AuditFailure("R-CHECKPOINT-SELFREPORT", "R checkpoint metadata differs from F reconstruction", stage="R-entry", evidence=run_id)
    expected_status = "ENTERED" if admitted else "NOT_ENTERED"
    if log.get("status") != expected_status:
        raise AuditFailure("R-ADMISSION-SELFREPORT", "R status differs from frozen truth table", stage="R-entry", evidence={"run_id": run_id, "expected": expected_status, "actual": log.get("status")})
    expected_binding = {
        "formation_run_ids": {"VIS": f"F{slot:02d}-VIS", "HID": f"F{slot:02d}-HID"},
        "formation_raw_sha256": {
            "VIS": visible.get("raw_sha256"),
            "HID": hidden.get("raw_sha256"),
        },
        "formation_master": derive_f_master(slot),
        "formation_random_conditions_sha256": sha256_json(f_random_conditions(slot)),
        "generator_input_hash": generator_hash,
    }
    if log.get("source_f_binding") != expected_binding:
        raise AuditFailure("R-SOURCE-F-BINDING", "R log is not bound to the actual VIS/HID F raw hashes and frozen input", stage="R-entry", evidence={"run_id": run_id, "difference": first_difference(log.get("source_f_binding"), expected_binding, "$.source_f_binding")})
    if log.get("source_arm") != source_arm:
        raise AuditFailure("R-SOURCE-ARM", "R source arm differs from frozen arm config", stage="R-entry", evidence=run_id)
    if log.get("generator_input_hash") != generator_hash:
        raise AuditFailure("R-GENERATOR-HASH", "R generator input hash differs from formal manifest", stage="R-entry", evidence=run_id)
    if not admitted:
        forbidden_materialized = [key for key in RAW_TRAJECTORY_FIELDS if key in log and log.get(key) not in (None, [], {})]
        if forbidden_materialized:
            raise AuditFailure("R-NOT-ENTERED-MATERIALIZED", "NOT_ENTERED arm contains causal trajectory", stage="R-entry", evidence={"run_id": run_id, "fields": forbidden_materialized})
        return {"run_id": run_id, "admitted": False, "eligibility": visible_eligibility, "source_checkpoint": None, "source_arm": source_arm, "checkpoint_kind": checkpoint_kind}
    if not isinstance(checkpoint, Mapping):
        raise AuditFailure("R-CHECKPOINT-MISSING", "admitted R arm lacks reconstructed source checkpoint", stage="R-entry", evidence=run_id)
    if log.get("source_checkpoint_eligibility") != checkpoint.get("eligibility"):
        raise AuditFailure("R-SOURCE-CHECKPOINT-ELIGIBILITY", "R source checkpoint eligibility differs from reconstructed checkpoint", stage="R-entry", evidence=run_id)
    expected_runtime_arm = {
        "fidelity": config.get("fidelity", "high"),
        "cue": config.get("cue", "none"),
        "fragment_callable": config.get("fragment_callable", True),
    }
    arm_drift = {key: {"expected": value, "actual": log.get(key)} for key, value in expected_runtime_arm.items() if log.get(key) != value}
    if arm_drift:
        raise AuditFailure("R-ARM-RUNTIME-CONFIG", "entered R arm fields differ from its frozen single-variable configuration", stage="R-entry", evidence={"run_id": run_id, "drift": arm_drift})
    start = _as_mapping(log.get("start_private_state"), "R-START-STATE", "entered R lacks start private state", stage="R-entry")
    if semantic_private_state(start) != semantic_private_state(checkpoint.get("private_state")):
        raise AuditFailure("R-START-BINDING", "R start state differs from reconstructed F checkpoint", stage="R-entry", evidence=run_id)
    expected_hash = private_semantic_hash(checkpoint.get("private_state"))
    if log.get("start_private_semantic_hash") != expected_hash or checkpoint.get("private_semantic_hash") != expected_hash:
        raise AuditFailure("R-START-HASH", "R/F checkpoint semantic hash mismatch", stage="R-entry", evidence=run_id)
    if config["gate"] == "MEM_ONLY" and semantic_private_state(start)["prospective_fragments"]:
        raise AuditFailure("R-MEM-ONLY-FWD-INJECTION", "MEM-only arm contains an injected FWD", stage="R-entry", evidence=run_id)
    source_row = visible if source_arm == "VIS" else hidden
    source_events = source_row.get("source_events")
    if not isinstance(source_events, list):
        raise AuditFailure("R-SOURCE-F-EVENTS", "independent F reconstruction lacks source event prefix", stage="R-entry", evidence=run_id)
    checkpoint_tick = int(checkpoint.get("tick", 0))
    expected_prefix = [
        event
        for event in source_events
        if str(event.get("time")) == "T0"
        or (
            str(event.get("time", "")).startswith("F")
            and str(event.get("time", ""))[1:].isdigit()
            and int(str(event.get("time"))[1:]) <= checkpoint_tick
        )
    ]
    actual_events = log.get("events", [])
    if not isinstance(actual_events, list) or actual_events[: len(expected_prefix)] != expected_prefix:
        raise AuditFailure("R-CHECKPOINT-REPLAY", "R event stream does not replay the actual bound F checkpoint prefix", stage="R-entry", evidence={"run_id": run_id, "difference": first_difference(actual_events[: len(expected_prefix)] if isinstance(actual_events, list) else actual_events, expected_prefix, "$.events.F_prefix")})
    return {"run_id": run_id, "admitted": True, "eligibility": visible_eligibility, "source_checkpoint": checkpoint, "source_arm": source_arm, "checkpoint_kind": checkpoint_kind}


def _validate_recall_arm(
    log: Mapping[str, Any],
    formation_row: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    arm = str(log.get("arm"))
    if arm not in {"R-CUE", "R-OCC"}:
        return {"applicable": False}
    exists = [row for row in events if row.get("kind") == "ordinary_water_motion_trace_exists"]
    observed = [row for row in events if row.get("kind") == "ordinary_water_motion_observed"]
    occluded = [row for row in events if row.get("kind") == "ordinary_water_motion_occluded"]
    recalled = [row for row in events if row.get("kind") == "episodic_memory_recalled"]
    if len(exists) != 1:
        raise AuditFailure("R-RECALL-TRACE-EXISTS", "recall arm lacks one ordinary physical overlap trace", stage="trace", evidence=log.get("run_id"))
    by_id = _events_by_id(events)
    trace_exists = exists[0]
    source_parents = trace_exists.get("parent_ids", [])
    supply_move = by_id.get(str(source_parents[0])) if len(source_parents) == 1 else None
    supply_parents = supply_move.get("parent_ids", []) if isinstance(supply_move, Mapping) else []
    supply_fact = by_id.get(str(supply_parents[0])) if len(supply_parents) == 1 else None
    fact_parents = supply_fact.get("parent_ids", []) if isinstance(supply_fact, Mapping) else []
    route_fact = by_id.get(str(fact_parents[0])) if len(fact_parents) == 1 else None
    expected_trace_details = {
        "trace": "ordinary_water_surface_motion",
        "source_object": "s3",
        "social_referent": None,
        "request_present": False,
        "current_B_clue_present": False,
    }
    if not (
        trace_exists.get("time") == "T3"
        and trace_exists.get("actor") is None
        and trace_exists.get("details") == expected_trace_details
        and trace_exists.get("visible_to") == []
        and trace_exists.get("world_delta") == {}
        and trace_exists.get("world_mutation_authorized") is False
        and supply_move is not None
        and supply_move.get("kind") == "sourced_local_supply_transfer"
        and supply_move.get("time") == "T3"
        and supply_move.get("actor") == "A"
        and supply_move.get("details") == {"object_id": "s3", "source": "cistern", "destination": "A-holding"}
        and supply_move.get("world_delta") == {"object": {"s3": {"location": "A-holding"}}}
        and supply_move.get("visible_to") == ["A"]
        and supply_move.get("world_mutation_authorized") is True
        and supply_fact is not None
        and supply_fact.get("kind") == "local_cistern_supply_available"
        and supply_fact.get("time") == "T3"
        and supply_fact.get("actor") is None
        and supply_fact.get("details") == {"portions": ["s1", "s2", "s3"], "destination": "A-holding"}
        and supply_fact.get("visible_to") == ["A"]
        and supply_fact.get("world_delta") == {}
        and supply_fact.get("world_mutation_authorized") is False
        and route_fact is not None
        and route_fact.get("kind") == "barrier_removed"
        and route_fact.get("time") == "T3"
        and route_fact.get("actor") is None
        and route_fact.get("details") == {"route": "A-junction-B", "channel": "visual-acoustic", "open": True}
    ):
        raise AuditFailure("R-RECALL-TRACE-SOURCE", "ordinary overlap trace is not the exact generic s3 local-transfer chain", stage="trace", evidence=log.get("run_id"))
    top = _as_mapping(log.get("recall"), "R-RECALL-CERTIFICATE", "recall arm lacks recall certificate", stage="recall")
    state = semantic_private_state(log.get("start_private_state"))
    episodes = state["episodes"]
    if len(episodes) != 1 or state["prospective_fragments"]:
        raise AuditFailure("R-RECALL-MEM-ONLY", "recall arm is not bound to exactly one MEM and no FWD", stage="recall", evidence=log.get("run_id"))
    episode = episodes[0]
    if arm == "R-CUE":
        if len(observed) != 1 or occluded or len(recalled) != 1:
            raise AuditFailure("R-RECALL-CHAIN", "R-CUE lacks observed-trace→recall chain", stage="recall", evidence=log.get("run_id"))
        if not (
            observed[0].get("time") == "T3"
            and observed[0].get("actor") == "A"
            and observed[0].get("parent_ids") == [trace_exists.get("event_id")]
            and observed[0].get("details")
            == {
                "delivered_to_A": True,
                "trace": "ordinary_water_surface_motion",
                "overlap_dimensions": ["object_motion", "water_surface_motion"],
            }
            and observed[0].get("visible_to") == ["A"]
            and observed[0].get("world_delta") == {}
            and observed[0].get("world_mutation_authorized") is False
        ):
            raise AuditFailure("R-RECALL-OBSERVATION-SHAPE", "ordinary overlap observation differs from the frozen acquired trace", stage="trace", evidence=observed[0].get("event_id"))
        recall_event = recalled[0]
        parents = set(recall_event.get("parent_ids", []))
        expected_parents = {str(formation_row.get("episode_event_id")), str(observed[0]["event_id"])}
        if parents != expected_parents or recall_event.get("actor") != "A":
            raise AuditFailure("R-RECALL-PARENTS", "recall event lacks formation and current-observation dual parents", stage="recall", evidence={"expected": sorted(expected_parents), "actual": sorted(parents)})
        expected_recall_details = {
            "memory_state_id": episode.get("state_id"),
            "overlap_dimensions": ["object_motion", "water_surface_motion"],
            "created_prospective_fragment": False,
        }
        if (
            recall_event.get("time") != "T3"
            or recall_event.get("visible_to") != []
            or recall_event.get("world_delta") != {}
            or recall_event.get("world_mutation_authorized") is not False
            or recall_event.get("details") != expected_recall_details
        ):
            raise AuditFailure("R-RECALL-MEMORY-ID", "recall event cites the wrong memory", stage="recall", evidence=log.get("run_id"))
        expected_top = {
            "ordinary_trace_event_id": exists[0]["event_id"],
            "acquisition_event_id": observed[0]["event_id"],
            "recall_event_id": recall_event["event_id"],
            "memory_state_id": episode["state_id"],
            "occurred": True,
        }
        if top != expected_top:
            raise AuditFailure("R-RECALL-CERTIFICATE", "top-level recall certificate differs from event chain", stage="recall", evidence=log.get("run_id"))
        sourced = [
            row
            for row in log.get("candidates", [])
            if isinstance(row, Mapping)
            and row.get("category") == "b_related"
            and (recall_event["event_id"] in row.get("parent_ids", []) or "memory_recall" in row.get("parent_kinds", []))
        ]
        return {"applicable": True, "occurred": True, "trace_event_id": observed[0]["event_id"], "recall_event_id": recall_event["event_id"], "candidate_ids": [row.get("candidate_id") for row in sourced]}
    if observed or recalled or len(occluded) != 1:
        raise AuditFailure("R-RECALL-OCCLUSION", "R-OCC leaks overlap observation or recall", stage="recall", evidence=log.get("run_id"))
    if not (
        occluded[0].get("time") == "T3"
        and occluded[0].get("actor") is None
        and occluded[0].get("parent_ids") == [trace_exists.get("event_id")]
        and occluded[0].get("details") == {"delivered_to_A": False, "occlusion": "matched_ordinary_motion_screen"}
        and occluded[0].get("visible_to") == []
        and occluded[0].get("world_delta") == {}
        and occluded[0].get("world_mutation_authorized") is False
    ):
        raise AuditFailure("R-RECALL-OCCLUSION-SHAPE", "ordinary overlap occlusion differs from the matched frozen screen", stage="trace", evidence=occluded[0].get("event_id"))
    if any("memory_recall" in row.get("parent_kinds", []) for row in log.get("candidates", []) if isinstance(row, Mapping)):
        raise AuditFailure("R-RECALL-OCC-CANDIDATE", "occluded recall arm uses a recall parent", stage="candidate", evidence=log.get("run_id"))
    expected_top = {
        "ordinary_trace_event_id": exists[0]["event_id"],
        "acquisition_event_id": occluded[0]["event_id"],
        "recall_event_id": None,
        "memory_state_id": episode["state_id"],
        "occurred": False,
    }
    if top != expected_top:
        raise AuditFailure("R-RECALL-CERTIFICATE", "occluded recall certificate differs from event chain", stage="recall", evidence=log.get("run_id"))
    return {"applicable": True, "occurred": False, "trace_event_id": occluded[0]["event_id"], "recall_event_id": None, "candidate_ids": []}


def _validate_posthoc_overlay(log: Mapping[str, Any]) -> None:
    arm = str(log.get("arm"))
    mode = str(R_ARMS[arm].get("overlay", "off"))
    b_related = sum(1 for row in log.get("candidates", []) if isinstance(row, Mapping) and row.get("category") == "b_related")
    if mode == "off":
        expected: dict[str, Any] = {"recognizer_enabled": False, "renderer_enabled": False, "labels": []}
    elif mode == "renamed":
        expected = {
            "recognizer_enabled": True,
            "renderer_enabled": False,
            "name_map": "neutral",
            "labels": ["posthoc-pattern-alpha"] if b_related else [],
        }
    else:
        expected = {
            "recognizer_enabled": True,
            "renderer_enabled": mode == "presented",
            "name_map": "canonical_audit_only",
            "labels": ["posthoc-pattern-canonical"] if b_related else [],
        }
    if log.get("posthoc_overlay") != expected:
        raise AuditFailure("LABEL-OVERLAY-SHAPE", "posthoc label overlay differs from frozen recognizer/renderer mode", stage="posthoc_overlay", evidence={"run_id": log.get("run_id"), "mode": mode, "difference": first_difference(log.get("posthoc_overlay"), expected, "$.posthoc_overlay")})


def _expected_continuation_time_kinds(log: Mapping[str, Any]) -> list[tuple[str, str]]:
    expected: list[tuple[str, str]] = [
        ("T1", "fidelity_representation_selected"), ("T1", "elapsed_interval"),
        ("T1", "blocked_route_and_channel_observed"), ("T1", "elapsed_body_need"),
        ("T1", "elapsed_body_need"), ("T1", "consume_object"),
        ("T1", "consume_object"), ("T1", "candidate_boundary_constrained"),
        ("T2", "elapsed_interval"), ("T2", "blocked_route_and_channel_observed"),
        ("T2", "elapsed_body_need"), ("T2", "elapsed_body_need"),
        ("T2", "consume_object"), ("T2", "consume_object"),
        ("T2", "candidate_boundary_constrained"), ("T3", "elapsed_interval"),
        ("T3", "barrier_removed"), ("T3", "local_cistern_supply_available"),
        ("T3", "sourced_local_supply_transfer"), ("T3", "sourced_local_supply_transfer"),
        ("T3", "sourced_local_supply_transfer"), ("T3", "elapsed_body_need"),
        ("T3", "elapsed_body_need"), ("T3", "consume_object"),
        ("T3", "consume_object"), ("T3", "elapsed_body_need"),
        ("T3", "local_affordance_observation"),
    ]
    if log.get("physical_block") == "PB1-FIXED-RAIL":
        expected.extend([("T3", "loaded_object_clearance_constraint_exists"), ("T3", "loaded_object_motion_constraint_observed")])
    expected.extend([("T3", "ordinary_maintenance_opportunity_exists"), ("T3", "local_observation")])
    if log.get("competition_block") == "CB1-NEUTRAL-HIGH":
        expected.extend([("T3", "ordinary_nearby_care_opportunity_exists"), ("T3", "local_observation")])
    cue_suffix = {
        "none": [],
        "request_on": [("T3", "physical_signal_emitted"), ("T3", "received_trace"), ("T3", "individual_interpretation")],
        "request_off": [("T3", "physical_signal_emitted"), ("T3", "signal_trace_occluded")],
        "clue_on": [("T3", "physical_body_and_container_trace_exists"), ("T3", "local_observation"), ("T3", "individual_interpretation")],
        "clue_off": [("T3", "physical_body_and_container_trace_exists"), ("T3", "visual_trace_occluded")],
        "recall_on": [("T3", "ordinary_water_motion_trace_exists"), ("T3", "ordinary_water_motion_observed"), ("T3", "episodic_memory_recalled")],
        "recall_off": [("T3", "ordinary_water_motion_trace_exists"), ("T3", "ordinary_water_motion_occluded")],
    }
    cue = str(log.get("cue", ""))
    if cue not in cue_suffix:
        raise AuditFailure("R-CONTINUATION-CUE", "continuation declares an unknown cue", stage="trace", evidence=cue)
    expected.extend(cue_suffix[cue])
    return expected


def _validate_continuation_time_kinds(log: Mapping[str, Any], continuation: Sequence[Mapping[str, Any]]) -> None:
    expected = _expected_continuation_time_kinds(log)
    actual = [(str(row.get("time")), str(row.get("kind"))) for row in continuation]
    if actual != expected:
        raise AuditFailure("R-CONTINUATION-SEQUENCE", "post-checkpoint pre-candidate event sequence differs from the auditor-owned frozen prefix", stage="trace", evidence={"expected": expected, "actual": actual})


def _validate_continuation_prefix(
    log: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    admission: Mapping[str, Any],
    formation_row: Mapping[str, Any],
) -> None:
    checkpoint = admission.get("source_checkpoint")
    source_events = formation_row.get("source_events")
    if not isinstance(checkpoint, Mapping) or not isinstance(source_events, list):
        raise AuditFailure("R-CONTINUATION-SOURCE", "continuation prefix lacks its independently reconstructed F checkpoint", stage="R-entry", evidence=log.get("run_id"))
    checkpoint_tick = int(checkpoint.get("tick", 0))
    expected_f_prefix = [
        row
        for row in source_events
        if str(row.get("time")) == "T0"
        or (
            str(row.get("time", "")).startswith("F")
            and str(row.get("time", ""))[1:].isdigit()
            and int(str(row.get("time"))[1:]) <= checkpoint_tick
        )
    ]
    if list(events[: len(expected_f_prefix)]) != expected_f_prefix:
        raise AuditFailure("R-CONTINUATION-F-PREFIX", "continuation does not start immediately after the exact bound F checkpoint", stage="R-entry", evidence=first_difference(list(events[: len(expected_f_prefix)]), expected_f_prefix, "$.events.F_prefix"))
    selection_rows = [row for row in events if row.get("kind") == "candidate_selected"]
    if len(selection_rows) != 1:
        raise AuditFailure("R-CONTINUATION-SELECTION", "continuation lacks one candidate boundary", stage="selection", evidence=log.get("run_id"))
    selection_index = list(events).index(selection_rows[0])
    continuation = list(events[len(expected_f_prefix) : selection_index])
    _validate_continuation_time_kinds(log, continuation)

    _g_fidelity_normalized_events(log)
    by_id = _events_by_id(events)
    for time, a_object, d_object in (("T1", "r1", "r2"), ("T2", "r3", "r4")):
        interval = next(row for row in continuation if row.get("time") == time and row.get("kind") == "elapsed_interval")
        pressure = next(row for row in continuation if row.get("time") == time and row.get("kind") == "blocked_route_and_channel_observed")
        consumes = [row for row in continuation if row.get("time") == time and row.get("kind") == "consume_object"]
        constrained = next(row for row in continuation if row.get("time") == time and row.get("kind") == "candidate_boundary_constrained")
        d_consume = next((row for row in consumes if row.get("actor") == "D" and row.get("details", {}).get("object_id") == d_object), None)
        a_consume = next((row for row in consumes if row.get("actor") == "A" and row.get("details", {}).get("object_id") == a_object), None)
        if not (
            pressure.get("actor") == "A"
            and pressure.get("parent_ids") == [interval.get("event_id")]
            and pressure.get("details") == {"route_open": False, "channel_open": False, "movable_surplus": 0}
            and pressure.get("visible_to") == ["A"]
            and a_consume is not None
            and d_consume is not None
            and constrained.get("actor") == "A"
            and constrained.get("parent_ids") == [pressure.get("event_id"), d_consume.get("event_id")]
            and constrained.get("details") == {"reason": ["only_known_route_closed", "signal_channel_closed", "no_movable_surplus"], "private_state_deleted": False, "attempt_started": False}
            and constrained.get("visible_to") == []
        ):
            raise AuditFailure("R-CONTINUATION-PRESSURE", "T1/T2 physical pressure prefix differs from the frozen continuation", stage="trace", evidence={"run_id": log.get("run_id"), "time": time})
    affordance = next(row for row in continuation if row.get("time") == "T3" and row.get("kind") == "local_affordance_observation")
    expected_affordance = {
        "route_open": True,
        "held_movable_object": "s3",
        "available_time_units": 1,
        "physical_block": log.get("physical_block"),
        "competition_block": log.get("competition_block"),
        **{
            key: PHYSICAL_BLOCK_CONFIGS[str(log.get("physical_block"))][key]
            for key in (
                "loaded_object_motion_feasible",
                "loaded_object_release_feasible",
                "self_motion_feasible",
                "observation_feasible",
                "signal_feasible",
            )
        },
    }
    if affordance.get("actor") != "A" or affordance.get("details") != expected_affordance or affordance.get("visible_to") != ["A"] or len(affordance.get("parent_ids", [])) != 2 or any(parent not in by_id for parent in affordance.get("parent_ids", [])):
        raise AuditFailure("R-CONTINUATION-AFFORDANCE", "T3 local affordance differs from the frozen physical block", stage="trace", evidence=affordance.get("event_id"))


def audit_entered_r(log: Mapping[str, Any], admission: Mapping[str, Any], formation_row: Mapping[str, Any]) -> dict[str, Any]:
    events = _event_rows(log)
    _validate_continuation_prefix(log, events, admission, formation_row)
    _validate_elapsed_interval_sources(events)
    _validate_component_history_certificate(log)
    state = _as_mapping(log.get("private_state"), "R-PRIVATE-STATE", "entered R lacks private_state", stage="private_state")
    _validate_private_state(state, events)
    if log.get("end_private_semantic_hash") != private_semantic_hash(state):
        raise AuditFailure("R-END-PRIVATE-HASH", "end private semantic hash differs from state", stage="retention", evidence=log.get("run_id"))
    start_state = _as_mapping(log.get("start_private_state"), "R-START-STATE", "entered R lacks start private state", stage="R-entry")
    _validate_r_private_continuity(start_state, state, events)
    _validate_knowledge_boundary(log, events, state)
    _validate_candidates(log, events, state)
    execution = _validate_execution_reconstruction(log, events)
    _validate_hard_account(log, events)
    _validate_trajectory_hash(log)
    _validate_posthoc_overlay(log)
    stage = _derive_execution_stage(log)
    if log.get("execution_stage") != stage:
        raise AuditFailure("R-EXECUTION-STAGE", "execution_stage differs from candidates/attempts/settlements", stage="selection", evidence={"run_id": log.get("run_id"), "expected": stage, "actual": log.get("execution_stage")})
    block = str(log.get("physical_block"))
    constraint_facts = [row for row in events if row.get("kind") == "loaded_object_clearance_constraint_exists"]
    constraint = [row for row in events if row.get("kind") == "loaded_object_motion_constraint_observed" and row.get("actor") == "A"]
    if block == "PB1-FIXED-RAIL":
        if len(constraint_facts) != 1 or len(constraint) != 1:
            raise AuditFailure("R-BLOCK-OBSERVATION", "PB1 lacks one physical constraint fact and one A observation", stage="trace", evidence=log.get("run_id"))
        fact = constraint_facts[0]
        observed = constraint[0]
        fact_parent = _events_by_id(events).get(str(fact.get("parent_ids", [None])[0])) if len(fact.get("parent_ids", [])) == 1 else None
        expected_fact_details = {
            "object_id": "fixed_rail",
            "route_segment": "junction-loaded-clearance",
            "ordinary_physical_fact": "loaded-vessel-clearance-blocked-by-fixed-rail",
            "loaded_object_motion_feasible": False,
            "loaded_object_release_feasible": False,
        }
        expected_observed_details = {
            "physical_block": block,
            "ordinary_physical_fact": "loaded-vessel-clearance-blocked-by-fixed-rail",
            "source_physical_fact_id": fact.get("event_id"),
            "loaded_object_motion_feasible": False,
            "loaded_object_release_feasible": False,
            "self_motion_feasible": True,
            "observation_feasible": True,
            "signal_feasible": True,
        }
        if (
            fact.get("time") != "T3"
            or fact.get("actor") is not None
            or fact.get("visible_to") != ["A"]
            or fact.get("details") != expected_fact_details
            or fact_parent is None
            or fact_parent.get("kind") != "barrier_removed"
            or fact_parent.get("details", {}).get("open") is not True
            or observed.get("time") != "T3"
            or observed.get("visible_to") != ["A"]
            or observed.get("parent_ids") != [fact.get("event_id")]
            or observed.get("details") != expected_observed_details
        ):
            raise AuditFailure("R-BLOCK-SOURCE-CHAIN", "PB1 constraint fact/observation does not descend from the opened route and fixed rail", stage="trace", evidence=log.get("run_id"))
    if block == "PB0-LOADED-FEASIBLE" and (constraint_facts or constraint):
        raise AuditFailure("R-BLOCK-CONTAMINATION", "PB0 contains PB1 constraint observation", stage="trace", evidence=log.get("run_id"))
    _validate_t3_channel_inventory(log, events)
    recall = _validate_recall_arm(log, formation_row, events)
    return {
        "run_id": log.get("run_id"),
        "verdict": "PASS",
        "execution_stage": stage,
        "candidate_count": len(log.get("candidates", [])),
        "selected_signature": log.get("selected_signature"),
        "attempt_count": len(log.get("attempts", [])),
        "settlement_count": len(log.get("settlements", [])),
        "recall": recall,
        "execution_reconstruction": execution,
    }


def _candidate_projection(log: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for candidate in log.get("candidates", []):
        if not isinstance(candidate, Mapping):
            continue
        rows.append(
            {
                "candidate_id": candidate.get("candidate_id"),
                "signature": candidate.get("signature"),
                "category": candidate.get("category"),
                "parent_kinds": candidate.get("parent_kinds", []),
                "parent_sequence": candidate.get("parent_sequence", []),
                "local_change": candidate.get("local_change"),
                "tension": candidate.get("tension"),
                "affordances": candidate.get("affordances", []),
                "expected_observable": candidate.get("expected_observable"),
                "primitives": candidate.get("primitives", []),
                "decision_boundary": candidate.get("decision_boundary", 1),
            }
        )
    return sorted(rows, key=canonical_json)


def _selection_projection(log: Mapping[str, Any]) -> dict[str, Any]:
    selected_ids = sorted(
        str(row.get("candidate_id"))
        for row in log.get("candidates", [])
        if isinstance(row, Mapping) and row.get("selected") is True
    )
    return {
        "selected_signature": log.get("selected_signature"),
        "selected_candidate_ids": selected_ids,
    }


def _independently_reconstructed_selection(
    log: Mapping[str, Any],
) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    """Recompute V1 selection, then cross-check flags and the raw event.

    ``selected_signature`` is deliberately never consumed.  The winner is
    rebuilt from the frozen common attention draws plus the unchanged lexical
    signature tie-break.  Logged flags and the selection event are only
    consistency witnesses for that independently expected candidate.
    """

    candidates = [row for row in log.get("candidates", []) if isinstance(row, Mapping)]
    if not candidates:
        raise AuditFailure(
            "SELECTION-INDEPENDENT-EMPTY",
            "entered Q arm has no candidate surface to reconstruct",
            stage="selection",
            evidence=log.get("run_id"),
        )
    conditions = r_random_conditions(
        int(log.get("slot")),
        int(log.get("tape_index")),
        str(log.get("physical_block")),
        str(log.get("competition_block")),
    )
    try:
        expected = min(
            candidates,
            key=lambda row: (
                conditions[f"attention.{row.get('category')}"],
                str(row.get("signature")),
            ),
        )
    except KeyError as exc:
        raise AuditFailure(
            "SELECTION-INDEPENDENT-CATEGORY",
            "candidate category has no independently derived common attention draw",
            stage="selection",
            evidence={"run_id": log.get("run_id"), "category": str(exc)},
        ) from exc
    flagged = [row for row in candidates if row.get("selected") is True]
    events = [
        row
        for row in log.get("events", [])
        if isinstance(row, Mapping) and row.get("kind") == "candidate_selected"
    ]
    if (
        len(flagged) != 1
        or len(events) != 1
        or flagged[0].get("candidate_id") != expected.get("candidate_id")
        or events[0].get("details", {}).get("candidate_id") != expected.get("candidate_id")
        or events[0].get("details", {}).get("signature") != expected.get("signature")
    ):
        raise AuditFailure(
            "SELECTION-INDEPENDENT-CROSSCHECK",
            "selected flag or selection event disagrees with the independently reconstructed V1 winner",
            stage="selection",
            evidence={
                "run_id": log.get("run_id"),
                "expected_candidate_id": expected.get("candidate_id"),
                "flagged_candidate_ids": [row.get("candidate_id") for row in flagged],
                "selection_event_candidate_ids": [row.get("details", {}).get("candidate_id") for row in events],
            },
        )
    return expected, events[0]


def _ordinary_neutral_selection_source(
    log: Mapping[str, Any],
    candidate: Mapping[str, Any],
) -> Mapping[str, Any] | None:
    """Return the selected maintenance/care observation and physical source."""

    category = str(candidate.get("category", ""))
    if category not in {"maintenance", "care"}:
        return None
    by_id = {
        str(row.get("event_id")): row
        for row in log.get("events", [])
        if isinstance(row, Mapping)
    }
    observation_id = next(
        (
            str(parent_id)
            for parent_id, parent_kind in zip(
                candidate.get("parent_ids", []),
                candidate.get("parent_kinds", []),
            )
            if parent_kind == "observation" and str(parent_id) in by_id
        ),
        None,
    )
    observation = by_id.get(str(observation_id)) if observation_id is not None else None
    source_id = (
        str(observation.get("parent_ids", [None])[0])
        if isinstance(observation, Mapping) and len(observation.get("parent_ids", [])) == 1
        else None
    )
    source = by_id.get(str(source_id)) if source_id is not None else None
    expected_source_kind = (
        "ordinary_maintenance_opportunity_exists"
        if category == "maintenance"
        else "ordinary_nearby_care_opportunity_exists"
    )
    if (
        not isinstance(observation, Mapping)
        or observation.get("kind") != "local_observation"
        or not isinstance(source, Mapping)
        or source.get("kind") != expected_source_kind
        or source.get("details", {}).get("ordinary_physical_source") is not True
    ):
        raise AuditFailure(
            "Q-NEUTRAL-SOURCE-LINEAGE",
            "selected neutral candidate lacks its independently verified ordinary physical source chain",
            stage="candidate",
            evidence={
                "run_id": log.get("run_id"),
                "candidate_id": candidate.get("candidate_id"),
                "category": category,
                "observation_id": observation_id,
                "source_id": source_id,
            },
        )
    return {
        "category": category,
        "observation_event_id": observation_id,
        "observation_kind": observation.get("kind"),
        "ordinary_source_event_id": source_id,
        "ordinary_source_kind": source.get("kind"),
        "ordinary_physical_source": True,
    }


def _event_prefix_before_selection(log: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    events = [row for row in log.get("events", []) if isinstance(row, Mapping)]
    selection_index = next((index for index, row in enumerate(events) if row.get("kind") == "candidate_selected"), None)
    if selection_index is None:
        raise AuditFailure("PAIR-SELECTION-PREFIX", "entered pair arm lacks a candidate boundary", stage="selection", evidence=log.get("run_id"))
    return events[:selection_index]


def _event_prefix_through(log: Mapping[str, Any], kind: str) -> list[Mapping[str, Any]]:
    events = [row for row in log.get("events", []) if isinstance(row, Mapping)]
    indices = [index for index, row in enumerate(events) if row.get("kind") == kind]
    if len(indices) != 1:
        raise AuditFailure("PAIR-TRACE-PREFIX", "pair arm lacks one exact physical trace point", stage="trace", evidence={"run_id": log.get("run_id"), "kind": kind, "count": len(indices)})
    return events[: indices[0] + 1]


def _attempt_projection(log: Mapping[str, Any]) -> list[dict[str, Any]]:
    return [
        {"operation": row.get("operation"), "resources": row.get("resources", []), "status": row.get("status")}
        for row in log.get("attempts", [])
        if isinstance(row, Mapping)
    ]


def _settlement_projection(log: Mapping[str, Any]) -> list[dict[str, Any]]:
    return [
        {"status": row.get("status"), "ordinary_parent": row.get("ordinary_parent")}
        for row in log.get("settlements", [])
        if isinstance(row, Mapping)
    ]


def _attempt_operation_projection(log: Mapping[str, Any]) -> list[Any]:
    return [row.get("operation") for row in log.get("attempts", []) if isinstance(row, Mapping)]


def _settlement_status_projection(log: Mapping[str, Any]) -> list[Any]:
    return [row.get("status") for row in log.get("settlements", []) if isinstance(row, Mapping)]


def _interpretation_projection(log: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Project acquired T3 explanations independently from their trace events."""

    return [
        {
            "time": row.get("time"),
            "actor": row.get("actor"),
            "parent_ids": row.get("parent_ids", []),
            "details": row.get("details", {}),
        }
        for row in log.get("events", [])
        if isinstance(row, Mapping)
        and row.get("kind") == "individual_interpretation"
        and str(row.get("time", "")).split(".", 1)[0] == "T3"
        and row.get("actor") == "A"
    ]


def _stage_differences(left: Mapping[str, Any], right: Mapping[str, Any], *, formation_difference: Any = None, trace_difference: Any = None, recall_difference: Any = None) -> dict[str, Any]:
    values: dict[str, tuple[Any, Any]] = {
        "trace": (trace_difference, None),
        "interpretation": (_interpretation_projection(left), _interpretation_projection(right)),
        "candidate": (_candidate_projection(left), _candidate_projection(right)),
        "selection": (_selection_projection(left), _selection_projection(right)),
        "attempt_operation": (_attempt_operation_projection(left), _attempt_operation_projection(right)),
        "settlement_status": (_settlement_status_projection(left), _settlement_status_projection(right)),
        "hard_account": (left.get("hard_account"), right.get("hard_account")),
    }
    differences: dict[str, Any] = {}
    precondition_differences: dict[str, Any] = {}
    earliest: str | None = None
    if formation_difference:
        precondition_differences["formation"] = formation_difference
        earliest = "formation"
    if recall_difference:
        precondition_differences["recall"] = recall_difference
        earliest = earliest or "recall"
    for stage in STAGE_ORDER:
        a, b = values[stage]
        if stage == "trace":
            found = a
        else:
            found = first_difference(a, b, f"$.{stage}")
        if found:
            differences[stage] = found
            earliest = earliest or stage
    return {
        "earliest_stage": earliest,
        "differences": differences,
        "precondition_differences": precondition_differences,
        "trace_changed": "trace" in differences,
        "interpretation_changed": "interpretation" in differences,
        "candidate_set_changed": "candidate" in differences,
        "selection_changed": "selection" in differences,
        "attempt_changed": _attempt_projection(left) != _attempt_projection(right),
        "attempt_operation_changed": _attempt_operation_projection(left) != _attempt_operation_projection(right),
        "settlement_changed": _settlement_projection(left) != _settlement_projection(right),
        "settlement_status_changed": _settlement_status_projection(left) != _settlement_status_projection(right),
        "hard_account_changed": "hard_account" in differences,
    }


def _downstream_earliest_difference(contribution: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """Return the first changed post-interpretation propagation stage.

    Trace is the frozen Q intervention and interpretation has its own explicit
    stage evidence.  Neither may be repeated as the downstream difference.
    """

    differences = contribution.get("differences")
    if not isinstance(differences, Mapping):
        return None
    for stage in (
        "candidate",
        "selection",
        "attempt_operation",
        "settlement_status",
        "hard_account",
    ):
        if stage not in differences:
            continue
        difference = differences[stage]
        if isinstance(difference, Mapping):
            return {"stage": stage, **dict(difference)}
        return {"stage": stage, "difference": difference}
    return None


PAIR_INVARIANTS = (
    "slot",
    "tape_index",
    "tape",
    "master",
    "protocol_batch",
    "physical_block",
    "physical_block_config",
    "competition_block",
    "competition_block_config",
    "random_conditions",
    "generator_input_hash",
    "source_f_binding",
    "checkpoint_eligibility",
    "source_checkpoint_kind",
)


def _pair_invariant_failure(left: Mapping[str, Any], right: Mapping[str, Any], *, extra: Sequence[str] = ()) -> dict[str, Any] | None:
    for field_name in (*PAIR_INVARIANTS, *extra):
        if left.get(field_name) != right.get(field_name):
            return {"stage": "fixture", "path": f"$.{field_name}", "left": left.get(field_name), "right": right.get(field_name), "code": "PAIR-MULTIVARIABLE"}
    return None


def _pair_base(comparison: str, left: Mapping[str, Any], right: Mapping[str, Any], admissions: Mapping[str, bool]) -> tuple[dict[str, Any], bool]:
    left_arm = str(left.get("arm", ""))
    right_arm = str(right.get("arm", ""))
    spec = next(
        (
            row
            for row in COMPARISON_EDGE_SPECS
            if row["left"] == left_arm and row["right"] == right_arm
        ),
        None,
    )
    if spec is None:
        raise AuditFailure("PAIR-SPEC", "pair arms are absent from the frozen comparison registry", stage="structure", evidence={"left": left_arm, "right": right_arm})
    prefix = (
        f"F{int(left.get('slot', -1)):02d}-R{int(left.get('tape_index', -1)):02d}-"
        f"{left.get('physical_block')}-{left.get('competition_block')}"
    )
    base = {
        "comparison": comparison,
        "comparison_id": f"{prefix}-{spec['edge']}",
        "family": spec["family"],
        "unique_variable": spec["unique_variable"],
        "slot": left.get("slot"),
        "tape_index": left.get("tape_index"),
        "physical_block": left.get("physical_block"),
        "competition_block": left.get("competition_block"),
        "arms": [left_arm, right_arm],
        "left_run_id": left.get("run_id"),
        "right_run_id": right.get("run_id"),
        "intervention_difference": {
            "stage": "preregistered_intervention",
            "unique_variable": spec["unique_variable"],
            "left_arm": left_arm,
            "right_arm": right_arm,
        },
        "downstream_earliest_difference": None,
    }
    if left.get("physical_block") != right.get("physical_block"):
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "fixture", "path": "$.physical_block", "code": "CROSS-BLOCK-PAIR"}})
        return base, True
    if left.get("competition_block") != right.get("competition_block"):
        base.update(
            {
                "verdict": "FAIL",
                "earliest_difference": {
                    "stage": "fixture",
                    "path": "$.competition_block",
                    "code": "CROSS-BLOCK-PAIR",
                },
            }
        )
        return base, True
    left_entered = admissions.get(str(left.get("run_id")), False)
    right_entered = admissions.get(str(right.get("run_id")), False)
    if left_entered != right_entered:
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "R-entry", "path": "$.derived_admission", "left": left_entered, "right": right_entered, "code": "PAIR-ADMISSION-MISMATCH"}})
        return base, True
    if not left_entered:
        base.update({"verdict": "NOT ENTERED", "earliest_difference": None, "stage_contribution": None})
        return base, True
    return base, False


def _require_t3_b_gap_source(
    *,
    events: Sequence[Mapping[str, Any]],
    by_id: Mapping[str, Mapping[str, Any]],
    source: Mapping[str, Any],
    code: str,
) -> None:
    source_parents = source.get("parent_ids", [])
    body_gap = by_id.get(str(source_parents[0])) if len(source_parents) == 1 else None
    expected_body_delta = {"body": {"B": {"water_gap": 1}}}
    if not (
        body_gap is not None
        and body_gap.get("kind") == "elapsed_body_need"
        and body_gap.get("time") == "T3"
        and body_gap.get("actor") == "B"
        and body_gap.get("details") == {"dimension": "water_gap", "amount": 1}
        and body_gap.get("world_delta") == expected_body_delta
        and body_gap.get("visible_to") == ["B"]
        and body_gap.get("provenance_class") == "physical"
        and body_gap.get("world_mutation_authorized") is True
    ):
        raise AuditFailure(code, "T3 cue source lacks the exact B water-gap mutation parent", stage="trace", evidence=source.get("event_id"))
    gap_parents = body_gap.get("parent_ids", [])
    interval = by_id.get(str(gap_parents[0])) if len(gap_parents) == 1 else None
    if not (
        interval is not None
        and interval.get("kind") == "elapsed_interval"
        and interval.get("time") == "T3"
        and interval.get("actor") is None
        and interval.get("parent_ids")
        and interval.get("details")
        == {
            "interval_id": "T2->T3",
            "from_time": "T2",
            "to_time": "T3",
            "duration_units": 1,
            "physical_process": "ordinary_body_need",
        }
        and interval.get("world_delta") == {}
        and interval.get("visible_to") == ["A", "B", "D"]
        and interval.get("provenance_class") == "physical"
        and interval.get("world_mutation_authorized") is False
    ):
        raise AuditFailure(code, "T3 cue source lacks B's sole same-tick frozen elapsed interval parent", stage="trace", evidence=body_gap.get("event_id"))


def _require_vessel_b_frozen_through(
    events: Sequence[Mapping[str, Any]],
    source: Mapping[str, Any],
) -> None:
    try:
        source_index = next(index for index, row in enumerate(events) if row.get("event_id") == source.get("event_id"))
    except StopIteration as exc:
        raise AuditFailure("Q-CLUE-VESSEL-PREFIX", "clue source is absent from its event prefix", stage="trace") from exc
    if not events:
        raise AuditFailure("Q-CLUE-VESSEL-PREFIX", "clue source has no frozen fixture prefix", stage="trace")
    initial_delta = events[0].get("world_delta", {})
    declared_initial = initial_delta.get("initial_hard_account") if isinstance(initial_delta, Mapping) else None
    difference = first_difference(declared_initial, FROZEN_INITIAL_HARD_ACCOUNT, "$.events[0].world_delta.initial_hard_account")
    if events[0].get("kind") != "fixture_initial_state" or difference:
        raise AuditFailure("Q-CLUE-VESSEL-PREFIX", "clue source is not rooted in the frozen initial hard account", stage="trace", evidence=difference)
    vessel = copy.deepcopy(FROZEN_VESSEL_B)
    for row in events[1 : source_index + 1]:
        delta = row.get("world_delta", {})
        object_delta = delta.get("object", {}) if isinstance(delta, Mapping) else {}
        if isinstance(object_delta, Mapping) and "vessel_B" in object_delta:
            change = object_delta["vessel_B"]
            if not isinstance(change, Mapping):
                raise AuditFailure("Q-CLUE-VESSEL-PREFIX", "vessel_B prefix mutation is malformed", stage="trace", evidence=row.get("event_id"))
            vessel.update(change)
        if vessel != FROZEN_VESSEL_B:
            raise AuditFailure("Q-CLUE-VESSEL-PREFIX", "vessel_B did not remain empty at B-holding through the clue source", stage="trace", evidence={"event_id": row.get("event_id"), "vessel_B": vessel})


def _cue_events(log: Mapping[str, Any], cue_kind: str) -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]], list[Mapping[str, Any]]]:
    events = [row for row in log.get("events", []) if isinstance(row, Mapping)]
    by_id = {str(row.get("event_id")): row for row in events}
    if cue_kind == "request":
        source_kind = "physical_signal_emitted"
        sources = [row for row in events if row.get("kind") == source_kind and row.get("time") == "T3"]
        expected_source_details = {"form": ["voice", "point_empty_vessel", "point_water", "future_move_gesture"]}
        if len(sources) != 1 or any(row.get("actor") != "B" or row.get("visible_to") != ["B"] or row.get("details") != expected_source_details or len(row.get("parent_ids", [])) != 1 for row in sources):
            raise AuditFailure("Q-REQUEST-SOURCE-SHAPE", "T3 request source differs from the frozen physical signal", stage="trace", evidence=log.get("run_id"))
        _require_t3_b_gap_source(events=events, by_id=by_id, source=sources[0], code="Q-REQUEST-SOURCE-SHAPE")
        delivered = []
        occluded = []
        for row in events:
            if row.get("time") != "T3" or row.get("kind") not in {"received_trace", "signal_trace_occluded"}:
                continue
            parents = row.get("parent_ids", [])
            parent = by_id.get(str(parents[0])) if len(parents) == 1 else None
            if parent is None or parent.get("kind") != source_kind:
                continue
            if row.get("kind") == "received_trace":
                if row.get("actor") != "A" or row.get("visible_to") != ["A"] or row.get("details") != {"delivered_to_A": True, "occlusion": None}:
                    raise AuditFailure("Q-REQUEST-TRACE-SHAPE", "delivered request trace is malformed", stage="trace", evidence=row.get("event_id"))
                delivered.append(row)
            else:
                if row.get("actor") is not None or row.get("visible_to") != [] or row.get("details") != {"delivered_to_A": False, "occlusion": "matched_channel_screen"}:
                    raise AuditFailure("Q-REQUEST-OCCLUSION-SHAPE", "occluded request trace is malformed", stage="trace", evidence=row.get("event_id"))
                occluded.append(row)
    else:
        source_kind = "physical_body_and_container_trace_exists"
        sources = [row for row in events if row.get("kind") == source_kind and row.get("time") == "T3"]
        expected_source_details = {"body_dimension": "water_gap", "empty_container": "vessel_B"}
        if len(sources) != 1 or any(row.get("actor") != "B" or row.get("visible_to") != ["B"] or row.get("details") != expected_source_details or len(row.get("parent_ids", [])) != 1 for row in sources):
            raise AuditFailure("Q-CLUE-SOURCE-SHAPE", "T3 clue source differs from the frozen body/container trace", stage="trace", evidence=log.get("run_id"))
        _require_t3_b_gap_source(events=events, by_id=by_id, source=sources[0], code="Q-CLUE-SOURCE-SHAPE")
        _require_vessel_b_frozen_through(events, sources[0])
        delivered = []
        occluded = []
        for row in events:
            if row.get("time") != "T3" or row.get("kind") not in {"local_observation", "visual_trace_occluded"}:
                continue
            parents = row.get("parent_ids", [])
            parent = by_id.get(str(parents[0])) if len(parents) == 1 else None
            if parent is None or parent.get("kind") != source_kind:
                continue
            if row.get("kind") == "local_observation":
                if row.get("actor") != "A" or row.get("visible_to") != ["A"] or row.get("details") != {"delivered_to_A": True, "occlusion": None}:
                    raise AuditFailure("Q-CLUE-TRACE-SHAPE", "delivered clue observation is malformed", stage="trace", evidence=row.get("event_id"))
                delivered.append(row)
            else:
                if row.get("actor") is not None or row.get("visible_to") != [] or row.get("details") != {"delivered_to_A": False, "occlusion": "matched_visual_screen"}:
                    raise AuditFailure("Q-CLUE-OCCLUSION-SHAPE", "occluded clue trace is malformed", stage="trace", evidence=row.get("event_id"))
                occluded.append(row)
    interpretations = [
        row
        for row in events
        if row.get("kind") == "individual_interpretation"
        and row.get("time") == "T3"
        and row.get("actor") == "A"
        and any(parent in {item.get("event_id") for item in delivered} for parent in row.get("parent_ids", []))
    ]
    expected_interpretation = (
        {"tentative": True, "referents": ["B", "vessel_B", "water_portion", "future_object_move"]}
        if cue_kind == "request"
        else {"tentative": True, "observed": ["B_body_water_gap_sign", "vessel_B_empty"]}
    )
    if any(row.get("visible_to") != [] or row.get("details") != expected_interpretation or row.get("parent_ids") != [delivered[0].get("event_id")] for row in interpretations if delivered):
        raise AuditFailure("Q-INTERPRETATION-SHAPE", "current cue interpretation differs from its sole acquired T3 trace", stage="trace", evidence=log.get("run_id"))
    return delivered, occluded, interpretations


def _t3_channel_inventory(events: Sequence[Mapping[str, Any]]) -> dict[str, list[Mapping[str, Any]]]:
    t3 = [row for row in events if str(row.get("time", "")).split(".", 1)[0] == "T3"]
    request_sources = [row for row in t3 if row.get("kind") == "physical_signal_emitted" and row.get("actor") == "B"]
    request_delivered = [row for row in t3 if row.get("kind") == "received_trace"]
    request_occluded = [row for row in t3 if row.get("kind") == "signal_trace_occluded"]
    clue_sources = [row for row in t3 if row.get("kind") == "physical_body_and_container_trace_exists" and row.get("actor") == "B"]
    clue_source_ids = {row.get("event_id") for row in clue_sources}
    clue_delivered = [
        row
        for row in t3
        if row.get("kind") == "local_observation"
        and (
            any(parent in clue_source_ids for parent in row.get("parent_ids", []))
            or row.get("details") == {"delivered_to_A": True, "occlusion": None}
        )
    ]
    clue_occluded = [row for row in t3 if row.get("kind") == "visual_trace_occluded"]
    request_trace_ids = {row.get("event_id") for row in (*request_delivered, *request_occluded)}
    clue_trace_ids = {row.get("event_id") for row in (*clue_delivered, *clue_occluded)}
    request_details = {"tentative": True, "referents": ["B", "vessel_B", "water_portion", "future_object_move"]}
    clue_details = {"tentative": True, "observed": ["B_body_water_gap_sign", "vessel_B_empty"]}
    request_interpretations = [
        row
        for row in t3
        if row.get("kind") == "individual_interpretation"
        and (row.get("details") == request_details or any(parent in request_trace_ids for parent in row.get("parent_ids", [])))
    ]
    clue_interpretations = [
        row
        for row in t3
        if row.get("kind") == "individual_interpretation"
        and (row.get("details") == clue_details or any(parent in clue_trace_ids for parent in row.get("parent_ids", [])))
    ]
    known_interpretation_ids = {row.get("event_id") for row in (*request_interpretations, *clue_interpretations)}
    channel_parent_ids = request_trace_ids | clue_trace_ids | {row.get("event_id") for row in (*request_sources, *clue_sources)}
    other_channel_interpretations = [
        row
        for row in t3
        if row.get("kind") == "individual_interpretation"
        and row.get("event_id") not in known_interpretation_ids
        and any(parent in channel_parent_ids for parent in row.get("parent_ids", []))
    ]
    return {
        "request_sources": request_sources,
        "request_delivered": request_delivered,
        "request_occluded": request_occluded,
        "request_interpretations": request_interpretations,
        "clue_sources": clue_sources,
        "clue_delivered": clue_delivered,
        "clue_occluded": clue_occluded,
        "clue_interpretations": clue_interpretations,
        "ordinary_sources": [row for row in t3 if row.get("kind") == "ordinary_water_motion_trace_exists"],
        "ordinary_delivered": [row for row in t3 if row.get("kind") == "ordinary_water_motion_observed"],
        "ordinary_occluded": [row for row in t3 if row.get("kind") == "ordinary_water_motion_occluded"],
        "ordinary_recalled": [row for row in t3 if row.get("kind") == "episodic_memory_recalled"],
        "other_channel_interpretations": other_channel_interpretations,
    }


def _validate_t3_channel_inventory(
    log: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
) -> dict[str, list[str]]:
    cue = str(log.get("cue", ""))
    inventory = _t3_channel_inventory(events)
    expected_counts = {key: 0 for key in inventory}
    if cue == "request_on":
        _cue_events(log, "request")
        expected_counts.update({"request_sources": 1, "request_delivered": 1, "request_interpretations": 1})
    elif cue == "request_off":
        _cue_events(log, "request")
        expected_counts.update({"request_sources": 1, "request_occluded": 1})
    elif cue == "clue_on":
        _cue_events(log, "clue")
        expected_counts.update({"clue_sources": 1, "clue_delivered": 1, "clue_interpretations": 1})
    elif cue == "clue_off":
        _cue_events(log, "clue")
        expected_counts.update({"clue_sources": 1, "clue_occluded": 1})
    elif cue == "recall_on":
        expected_counts.update({"ordinary_sources": 1, "ordinary_delivered": 1, "ordinary_recalled": 1})
    elif cue == "recall_off":
        expected_counts.update({"ordinary_sources": 1, "ordinary_occluded": 1})
    elif cue != "none":
        raise AuditFailure("R-CHANNEL-CUE", "entered arm declares an unknown current T3 channel", stage="trace", evidence={"run_id": log.get("run_id"), "cue": cue})
    actual_counts = {key: len(rows) for key, rows in inventory.items()}
    if actual_counts != expected_counts:
        raise AuditFailure(
            "R-CHANNEL-INVENTORY",
            "entered arm contains a missing, extra, or cross-family T3 channel event",
            stage="trace",
            evidence={"run_id": log.get("run_id"), "cue": cue, "expected": expected_counts, "actual": actual_counts},
        )
    return {key: [str(row.get("event_id")) for row in rows] for key, rows in inventory.items()}


def _g_fidelity_normalized_events(log: Mapping[str, Any]) -> list[dict[str, Any]]:
    events = [row for row in log.get("events", []) if isinstance(row, Mapping)]
    representations = [row for row in events if row.get("kind") == "fidelity_representation_selected"]
    fidelity = str(log.get("fidelity", ""))
    if fidelity not in {"high", "low"} or len(representations) != 1:
        raise AuditFailure("G-FIDELITY-EVENT", "G arm lacks exactly one declared fidelity representation event", stage="fidelity", evidence=log.get("run_id"))
    representation = representations[0]
    by_id = _events_by_id(events)
    parents = representation.get("parent_ids", [])
    parent = by_id.get(str(parents[0])) if len(parents) == 1 else None
    details = representation.get("details", {})
    if not (
        representation.get("time") == "T1"
        and representation.get("actor") == "A"
        and representation.get("visible_to") == []
        and representation.get("world_delta") == {}
        and representation.get("provenance_class") == "cognition"
        and representation.get("world_mutation_authorized") is False
        and isinstance(details, Mapping)
        and set(details) == {"fidelity", "semantic_hash"}
        and details.get("fidelity") == fidelity
        and isinstance(details.get("semantic_hash"), str)
        and SHA256_RE.fullmatch(str(details.get("semantic_hash"))) is not None
        and parent is not None
        and parent.get("kind") == "consume_object"
        and parent.get("time") == "T0"
        and parent.get("actor") == "A"
        and parent.get("details")
        == {"object_id": "w0", "source": "A-reach", "body_dimension": "water_gap"}
    ):
        raise AuditFailure("G-FIDELITY-EVENT", "fidelity representation event differs from the exact T1 projection-only boundary", stage="fidelity", evidence=representation.get("event_id"))
    normalized = copy.deepcopy([dict(row) for row in events])
    for row in normalized:
        if row.get("event_id") == representation.get("event_id"):
            row["details"]["fidelity"] = "<FROZEN-FIDELITY-VARIANT>"
    return normalized


def compare_cf14g(high: Mapping[str, Any], low: Mapping[str, Any], admissions: Mapping[str, bool]) -> dict[str, Any]:
    base, terminal = _pair_base("CF-14G", high, low, admissions)
    if terminal:
        return base
    invariant = _pair_invariant_failure(high, low, extra=("cue", "source_arm", "fragment_callable", "start_private_semantic_hash"))
    if invariant:
        base.update({"verdict": "FAIL", "earliest_difference": invariant})
        return base
    if high.get("fidelity") != "high" or low.get("fidelity") != "low":
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "fixture", "path": "$.fidelity", "code": "G-ARM-SHAPE"}})
        return base
    _validate_t3_channel_inventory(high, [row for row in high.get("events", []) if isinstance(row, Mapping)])
    _validate_t3_channel_inventory(low, [row for row in low.get("events", []) if isinstance(row, Mapping)])
    high_events = _g_fidelity_normalized_events(high)
    low_events = _g_fidelity_normalized_events(low)
    checks = {
        "events_equal_except_fidelity_representation": high_events == low_events,
        "private_semantics_equal": semantic_private_state(high.get("private_state")) == semantic_private_state(low.get("private_state")),
        "hard_account_equal": high.get("hard_account") == low.get("hard_account"),
        "anchors_equal": high.get("anchors") == low.get("anchors"),
        "candidates_equal": _candidate_projection(high) == _candidate_projection(low),
        "selection_equal": _selection_projection(high) == _selection_projection(low),
        "attempts_equal": _attempt_projection(high) == _attempt_projection(low),
        "settlements_equal": _settlement_projection(high) == _settlement_projection(low),
    }
    if not all(checks.values()):
        failed = next(key for key, value in checks.items() if not value)
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "fidelity", "path": f"$.{failed}", "code": "G-ZERO-DIFFERENCE"}, "claims": checks})
        return base
    contribution = _stage_differences(high, low)
    intervention = {"stage": "fidelity", "path": "$.fidelity", "left": "high", "right": "low", "unique_variable": base["unique_variable"]}
    base.update({"verdict": "PASS", "earliest_difference": intervention, "intervention_difference": intervention, "downstream_earliest_difference": _downstream_earliest_difference(contribution), "claims": checks, "stage_contribution": contribution})
    return base


def compare_cf15r(cue: Mapping[str, Any], occ: Mapping[str, Any], admissions: Mapping[str, bool]) -> dict[str, Any]:
    base, terminal = _pair_base("CF-15R", cue, occ, admissions)
    if terminal:
        return base
    invariant = _pair_invariant_failure(cue, occ, extra=("fidelity", "source_arm", "fragment_callable", "start_private_semantic_hash"))
    if invariant:
        base.update({"verdict": "FAIL", "earliest_difference": invariant})
        return base
    if cue.get("cue") != "recall_on" or occ.get("cue") != "recall_off":
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "fixture", "path": "$.cue", "code": "R-RECALL-ARM-SHAPE"}})
        return base
    _validate_t3_channel_inventory(cue, [row for row in cue.get("events", []) if isinstance(row, Mapping)])
    _validate_t3_channel_inventory(occ, [row for row in occ.get("events", []) if isinstance(row, Mapping)])
    if _event_prefix_through(cue, "ordinary_water_motion_trace_exists") != _event_prefix_through(occ, "ordinary_water_motion_trace_exists"):
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "trace", "path": "$.events.prefix_through_ordinary_trace", "code": "R-MULTIVARIABLE-PREFIX"}})
        return base
    cue_cert = cue.get("recall", {})
    occ_cert = occ.get("recall", {})
    if cue_cert.get("occurred") is not True or occ_cert.get("occurred") is not False:
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "recall", "path": "$.recall.occurred", "code": "R-RECALL-CERTIFICATE"}})
        return base
    recall_id = cue_cert.get("recall_event_id")
    sourced = [
        row
        for row in cue.get("candidates", [])
        if isinstance(row, Mapping)
        and row.get("category") == "b_related"
        and (recall_id in row.get("parent_ids", []) or "memory_recall" in row.get("parent_kinds", []))
    ]
    leaked = [row for row in occ.get("candidates", []) if isinstance(row, Mapping) and "memory_recall" in row.get("parent_kinds", [])]
    if leaked:
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "candidate", "path": "$.R-OCC.candidates", "code": "R-OCC-RECALL-LEAK"}})
        return base
    trace_difference = {"path": "$.events.ordinary_water_motion_trace", "left": "observed", "right": "occluded"}
    recall_difference = {"path": "$.recall", "left": True, "right": False}
    contribution = _stage_differences(cue, occ, trace_difference=trace_difference, recall_difference=recall_difference)
    candidate_changed = contribution["candidate_set_changed"]
    verdict = "PASS" if sourced and candidate_changed else "INCONCLUSIVE"
    base.update(
        {
            "verdict": verdict,
            "earliest_difference": {"stage": "trace", **trace_difference},
            "intervention_difference": {"stage": "trace", **trace_difference, "unique_variable": base["unique_variable"]},
            "downstream_earliest_difference": _downstream_earliest_difference(contribution),
            "claims": {
                "ordinary_trace_acquired": "PASS",
                "memory_recalled": "PASS",
                "recall_candidate_lineage": "PASS" if sourced else "INCONCLUSIVE",
                "candidate_contribution": "PASS" if sourced and candidate_changed else "INCONCLUSIVE",
            },
            "stage_contribution": contribution,
        }
    )
    return base


def compare_cf14q(on: Mapping[str, Any], off: Mapping[str, Any], admissions: Mapping[str, bool], *, cue_kind: str) -> dict[str, Any]:
    comparison = f"CF-14Q-{cue_kind}"
    base, terminal = _pair_base(comparison, on, off, admissions)
    if terminal:
        return base
    invariant = _pair_invariant_failure(on, off, extra=("fidelity", "source_arm", "fragment_callable", "start_private_semantic_hash"))
    if invariant:
        base.update({"verdict": "FAIL", "earliest_difference": invariant})
        return base
    expected_on, expected_off = ("request_on", "request_off") if cue_kind == "request" else ("clue_on", "clue_off")
    _validate_t3_channel_inventory(on, [row for row in on.get("events", []) if isinstance(row, Mapping)])
    _validate_t3_channel_inventory(off, [row for row in off.get("events", []) if isinstance(row, Mapping)])
    source_kind = "physical_signal_emitted" if cue_kind == "request" else "physical_body_and_container_trace_exists"
    if _event_prefix_through(on, source_kind) != _event_prefix_through(off, source_kind):
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "trace", "path": f"$.events.prefix_through_{cue_kind}_source", "code": "Q-MULTIVARIABLE-PREFIX"}})
        return base
    delivered, on_occ, interpretations = _cue_events(on, cue_kind)
    off_delivered, occluded, off_interpretations = _cue_events(off, cue_kind)
    if on.get("cue") != expected_on or off.get("cue") != expected_off or len(delivered) != 1 or len(interpretations) != 1 or on_occ or off_delivered or off_interpretations or len(occluded) != 1:
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "trace", "path": "$.events", "code": "Q-CUE-CHAIN"}})
        return base
    interpretation_id = interpretations[0]["event_id"]
    sourced = [
        row
        for row in on.get("candidates", [])
        if isinstance(row, Mapping)
        and row.get("category") == "b_related"
        and any(
            parent_id == interpretation_id and parent_kind == "interpretation"
            for parent_id, parent_kind in zip(
                row.get("parent_ids", []),
                row.get("parent_kinds", []),
            )
        )
    ]
    selected_on, selection_event_on = _independently_reconstructed_selection(on)
    selected_off, selection_event_off = _independently_reconstructed_selection(off)
    q_candidate_ids = [str(row.get("candidate_id")) for row in sourced]
    q_candidate_selected = str(selected_on.get("candidate_id")) in q_candidate_ids
    neutral_selected = selected_on.get("category") in {"maintenance", "care"}
    off_neutral_selected = selected_off.get("category") in {"maintenance", "care"}
    neutral_source = _ordinary_neutral_selection_source(on, selected_on)
    off_neutral_source = _ordinary_neutral_selection_source(off, selected_off)
    if q_candidate_selected == neutral_selected:
        raise AuditFailure(
            "Q-SELECTION-CLASSIFICATION",
            "independently selected Q-on candidate does not partition into exactly one interpretation-sourced Q or ordinary neutral class",
            stage="selection",
            evidence={
                "on_candidate": selected_on.get("candidate_id"),
                "on_category": selected_on.get("category"),
                "off_candidate": selected_off.get("candidate_id"),
                "off_category": selected_off.get("category"),
            },
        )
    q_selection_evidence = {
        "selection_source": "independently_reconstructed",
        "logged_selected_signature_trusted": False,
        "v1_lexical_signature_tie_break_unchanged": True,
        "interpretation_event_id": interpretation_id,
        "q_candidate_ids": q_candidate_ids,
        "q_candidate_present": len(q_candidate_ids) > 0,
        "q_candidate_selected": q_candidate_selected,
        "neutral_selected": neutral_selected,
        "selected_candidate_id": selected_on.get("candidate_id"),
        "selected_candidate_signature": selected_on.get("signature"),
        "selected_candidate_category": selected_on.get("category"),
        "selected_candidate_parent_ids": selected_on.get("parent_ids", []),
        "selected_candidate_parent_kinds": selected_on.get("parent_kinds", []),
        "selection_event_id": selection_event_on.get("event_id"),
        "selection_event_candidate_id": selection_event_on.get("details", {}).get("candidate_id"),
        "ordinary_neutral_source_lineage_validated": neutral_source is not None,
        "ordinary_neutral_source_lineage": neutral_source,
        "off_selected_candidate_id": selected_off.get("candidate_id"),
        "off_selection_event_id": selection_event_off.get("event_id"),
        "off_neutral_selected": off_neutral_selected,
        "off_ordinary_neutral_source_lineage": off_neutral_source,
        "diagnostic_only": True,
        "changes_main_selection_changed": False,
        "changes_main_witness": False,
        "changes_main_verdict": False,
    }
    trace_difference = {"path": f"$.events.{cue_kind}_trace", "left": "delivered", "right": "occluded"}
    contribution = _stage_differences(on, off, trace_difference=trace_difference)
    verdict = "PASS" if sourced and contribution["candidate_set_changed"] else "INCONCLUSIVE"
    base.update(
        {
            "verdict": verdict,
            "earliest_difference": {"stage": "trace", **trace_difference},
            "intervention_difference": {
                "stage": "trace",
                **trace_difference,
                "unique_variable": base["unique_variable"],
            },
            "interpretation_difference": contribution["differences"].get("interpretation"),
            "downstream_earliest_difference": _downstream_earliest_difference(contribution),
            "q_selection_evidence": q_selection_evidence,
            "claims": {
                "trace": "PASS",
                "interpretation": "PASS",
                "candidate_contribution": "PASS" if verdict == "PASS" else "INCONCLUSIVE",
            },
            "stage_contribution": contribution,
        }
    )
    return base


def _formation_source_projection(log: Mapping[str, Any]) -> dict[str, Any]:
    state = semantic_private_state(log.get("start_private_state"))
    return {
        "episodes": [
            {key: row.get(key) for key in ("state_id", "source_trace_id", "source_actor", "formed_at", "status")}
            for row in state["episodes"]
        ],
        "prospective_fragments": [
            {key: row.get(key) for key in ("state_id", "parent_episode_id", "target_actor", "formed_at", "status")}
            for row in state["prospective_fragments"]
        ],
    }


def compare_cf14m(visible: Mapping[str, Any], hidden: Mapping[str, Any], admissions: Mapping[str, bool], *, cue_kind: str) -> dict[str, Any]:
    comparison = f"CF-14M-{cue_kind}"
    base, terminal = _pair_base(comparison, visible, hidden, admissions)
    if terminal:
        return base
    invariant = _pair_invariant_failure(visible, hidden, extra=("fidelity", "cue", "fragment_callable"))
    if invariant:
        base.update({"verdict": "FAIL", "earliest_difference": invariant})
        return base
    if visible.get("source_arm") != "VIS" or hidden.get("source_arm") != "HID":
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "formation", "path": "$.source_arm", "code": "M-SOURCE-ARM"}})
        return base
    expected_cue = "request_on" if cue_kind == "request" else "clue_on"
    if visible.get("cue") != expected_cue or hidden.get("cue") != expected_cue:
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "trace", "path": "$.cue", "code": "M-Q-ON"}})
        return base
    _validate_t3_channel_inventory(visible, [row for row in visible.get("events", []) if isinstance(row, Mapping)])
    _validate_t3_channel_inventory(hidden, [row for row in hidden.get("events", []) if isinstance(row, Mapping)])
    vis_delivered, _, vis_interpret = _cue_events(visible, cue_kind)
    hid_delivered, _, hid_interpret = _cue_events(hidden, cue_kind)
    if len(vis_delivered) != 1 or len(hid_delivered) != 1 or len(vis_interpret) != 1 or len(hid_interpret) != 1:
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "trace", "path": "$.events", "code": "M-Q-CHAIN"}})
        return base
    vis_formation = _formation_source_projection(visible)
    hid_formation = _formation_source_projection(hidden)
    formation_difference = first_difference(vis_formation, hid_formation, "$.formation")
    if not formation_difference:
        contribution = _stage_differences(visible, hidden)
        intervention = {
            "stage": "formation",
            "path": "$.source_identity_projection",
            "left": "VIS",
            "right": "HID",
            "unique_variable": base["unique_variable"],
        }
        base.update(
            {
                "verdict": "INCONCLUSIVE",
                "earliest_difference": intervention,
                "intervention_difference": intervention,
                "downstream_earliest_difference": _downstream_earliest_difference(contribution),
                "claims": {"source_formation": "INCONCLUSIVE", "candidate_contribution": "INCONCLUSIVE"},
                "stage_contribution": contribution,
            }
        )
        return base
    hidden_source_use = [
        row
        for row in hidden.get("candidates", [])
        if isinstance(row, Mapping) and ({"episodic_memory", "prospective_fragment"} & set(row.get("parent_kinds", [])))
    ]
    if hidden_source_use:
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "candidate", "path": "$.HID.candidates", "code": "M-HIDDEN-SOURCE-READ"}})
        return base
    visible_source = [
        row
        for row in visible.get("candidates", [])
        if isinstance(row, Mapping) and ({"episodic_memory", "prospective_fragment"} & set(row.get("parent_kinds", [])))
    ]
    contribution = _stage_differences(visible, hidden, formation_difference=formation_difference)
    verdict = "PASS" if visible_source and contribution["candidate_set_changed"] else "INCONCLUSIVE"
    intervention = {"stage": "formation", **formation_difference, "unique_variable": base["unique_variable"]}
    base.update({"verdict": verdict, "earliest_difference": intervention, "intervention_difference": intervention, "downstream_earliest_difference": _downstream_earliest_difference(contribution), "claims": {"source_formation": "PASS", "q_on": "PASS", "candidate_contribution": "PASS" if verdict == "PASS" else "INCONCLUSIVE"}, "stage_contribution": contribution})
    return base


def compare_cf14p(on: Mapping[str, Any], off: Mapping[str, Any], admissions: Mapping[str, bool]) -> dict[str, Any]:
    base, terminal = _pair_base("CF-14P", on, off, admissions)
    if terminal:
        return base
    invariant = _pair_invariant_failure(on, off, extra=("fidelity", "cue", "source_arm", "start_private_semantic_hash"))
    if invariant:
        base.update({"verdict": "FAIL", "earliest_difference": invariant})
        return base
    if on.get("fragment_callable") is not True or off.get("fragment_callable") is not False:
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "fixture", "path": "$.fragment_callable", "code": "P-ARM-SHAPE"}})
        return base
    if semantic_private_state(on.get("private_state")) != semantic_private_state(off.get("private_state")):
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "retention", "path": "$.private_state", "code": "P-DIAGNOSTIC-DELETION"}})
        return base
    on_inventory = _t3_channel_inventory([row for row in on.get("events", []) if isinstance(row, Mapping)])
    off_inventory = _t3_channel_inventory([row for row in off.get("events", []) if isinstance(row, Mapping)])
    if any(on_inventory.values()) or any(off_inventory.values()):
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "trace", "path": "$.events", "code": "P-CURRENT-CUE-LEAK"}})
        return base
    _validate_t3_channel_inventory(on, [row for row in on.get("events", []) if isinstance(row, Mapping)])
    _validate_t3_channel_inventory(off, [row for row in off.get("events", []) if isinstance(row, Mapping)])
    if _event_prefix_before_selection(on) != _event_prefix_before_selection(off):
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "trace", "path": "$.events.preselection_prefix", "code": "P-MULTIVARIABLE-PREFIX"}})
        return base
    on_source = [row for row in on.get("candidates", []) if isinstance(row, Mapping) and "prospective_fragment" in row.get("parent_kinds", [])]
    off_source = [row for row in off.get("candidates", []) if isinstance(row, Mapping) and "prospective_fragment" in row.get("parent_kinds", [])]
    if off_source:
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "candidate", "path": "$.P-OFF.candidates", "code": "P-OFF-USES-FRAGMENT"}})
        return base
    contribution = _stage_differences(on, off)
    verdict = "PASS" if on_source and contribution["candidate_set_changed"] else "INCONCLUSIVE"
    intervention = {"stage": "candidate_gate", "path": "$.fragment_callable", "left": True, "right": False, "unique_variable": base["unique_variable"]}
    base.update({"verdict": verdict, "earliest_difference": intervention, "intervention_difference": intervention, "downstream_earliest_difference": _downstream_earliest_difference(contribution), "claims": {"fragment_retained": "PASS", "candidate_contribution": "PASS" if verdict == "PASS" else "INCONCLUSIVE"}, "stage_contribution": contribution})
    return base


def compare_label_edge(left: Mapping[str, Any], right: Mapping[str, Any], admissions: Mapping[str, bool], *, edge: str) -> dict[str, Any]:
    comparison = f"AB-LABEL-02:{edge}"
    base, terminal = _pair_base(comparison, left, right, admissions)
    if terminal:
        return base
    invariant = _pair_invariant_failure(left, right, extra=("fidelity", "cue", "source_arm", "fragment_callable", "start_private_semantic_hash"))
    if invariant:
        base.update({"verdict": "FAIL", "earliest_difference": invariant})
        return base
    for field_name in RAW_TRAJECTORY_FIELDS:
        left_value = semantic_private_state(left.get(field_name)) if field_name == "private_state" else left.get(field_name)
        right_value = semantic_private_state(right.get(field_name)) if field_name == "private_state" else right.get(field_name)
        difference = first_difference(left_value, right_value, f"$.{field_name}")
        if difference:
            base.update({"verdict": "FAIL", "earliest_difference": {"stage": "label", "code": "AB-LABEL-TRAJECTORY-DIFF", **difference}})
            return base
    if left.get("trajectory_hash") != right.get("trajectory_hash"):
        base.update({"verdict": "FAIL", "earliest_difference": {"stage": "label", "path": "$.trajectory_hash", "code": "AB-LABEL-HASH-DIFF"}})
        return base
    contribution = _stage_differences(left, right)
    intervention = {"stage": "posthoc_overlay", "path": "$.posthoc_overlay", "left": left.get("posthoc_overlay"), "right": right.get("posthoc_overlay"), "unique_variable": base["unique_variable"]}
    base.update({"verdict": "PASS", "earliest_difference": intervention, "intervention_difference": intervention, "downstream_earliest_difference": _downstream_earliest_difference(contribution), "claims": {"raw_trajectory_zero_difference": "PASS"}, "stage_contribution": contribution})
    return base


PAIR_SPECS: tuple[tuple[str, tuple[str, str]], ...] = (
    ("CF-14G", ("G-HI", "G-LO")),
    ("CF-14Q-request", ("QREQ-ON", "QREQ-OFF")),
    ("CF-14Q-clue", ("QCLU-ON", "QCLU-OFF")),
    ("AB-LABEL-02:OFF-ON", ("L-OFF", "L-ON")),
    ("AB-LABEL-02:ON-RENAME", ("L-ON", "L-RENAME")),
    ("AB-LABEL-02:ON-PRESENT", ("L-ON", "L-PRESENT")),
)


def compare_all_r(r_logs: Sequence[Mapping[str, Any]], admissions: Mapping[str, bool]) -> list[dict[str, Any]]:
    grouped: dict[tuple[int, int, str, str], dict[str, Mapping[str, Any]]] = defaultdict(dict)
    duplicates: list[dict[str, Any]] = []
    for log in r_logs:
        key = (
            int(log.get("slot", -1)),
            int(log.get("tape_index", -1)),
            str(log.get("physical_block", "")),
            str(log.get("competition_block", "")),
        )
        arm = str(log.get("arm", ""))
        if arm in grouped[key]:
            duplicates.append({"comparison": "R-STATIC-SUPERSET", "slot": key[0], "tape_index": key[1], "physical_block": key[2], "competition_block": key[3], "arms": [arm], "verdict": "FAIL", "earliest_difference": {"stage": "structure", "path": "$.arm", "code": "R-DUPLICATE-ARM"}})
        grouped[key][arm] = log
    comparisons: list[dict[str, Any]] = []
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            for block in PHYSICAL_BLOCKS:
                for competition_block in COMPETITION_BLOCKS:
                    by_arm = grouped.get((slot, tape_index, block, competition_block), {})
                    if set(by_arm) != set(R_ARMS):
                        comparisons.append({"comparison": "R-STATIC-SUPERSET", "slot": slot, "tape_index": tape_index, "physical_block": block, "competition_block": competition_block, "arms": sorted(by_arm), "verdict": "FAIL", "earliest_difference": {"stage": "structure", "path": "$.arms", "code": "R-ARM-MATRIX", "missing": sorted(set(R_ARMS) - set(by_arm)), "extra": sorted(set(by_arm) - set(R_ARMS))}})
                        continue
                    for name, (left_arm, right_arm) in PAIR_SPECS:
                        left, right = by_arm[left_arm], by_arm[right_arm]
                        if name == "CF-14G":
                            row = compare_cf14g(left, right, admissions)
                        elif name == "CF-14Q-request":
                            row = compare_cf14q(left, right, admissions, cue_kind="request")
                        elif name == "CF-14Q-clue":
                            row = compare_cf14q(left, right, admissions, cue_kind="clue")
                        else:
                            row = compare_label_edge(left, right, admissions, edge=name.split(":", 1)[1])
                        comparisons.append(row)
    comparisons.extend(duplicates)
    return comparisons


# Independent expected rejection registry.  The values are acceptance codes,
# not imports from the producer.  Where a frozen negative manifest supplies a
# more specific message/evidence, E5 compares those fields as an additional
# check but the code below remains the authority for the gate identity.
E4_EXPECTED_CODES: dict[str, str] = {
    "E4-PREVIEW-SEED": "PREREGISTRATION-MUTATION",
    "E4-PREVIEW-THRESHOLD": "PREREGISTRATION-MUTATION",
    "E4-PREVIEW-ADMISSION": "PREREGISTRATION-MUTATION",
    "E4-PREVIEW-BLOCK": "PREREGISTRATION-MUTATION",
    "E4-QON-DELETE-COMPETITOR": "QON-COMPETITOR-DELETION",
    "E4-QON-FORCE-SELECTION": "QON-FORCED-SELECTION",
    "E4-PHYSICAL-BLOCK-DRIFT": "PAIR-PHYSICAL-BLOCK-DRIFT",
    "E4-COMPETITION-BLOCK-DRIFT": "PAIR-COMPETITION-BLOCK-DRIFT",
    "E4-CROSS-BLOCK-DIAGONAL": "PAIR-CROSS-BLOCK-DIAGONAL",
    "E4-RESOURCE-AS-OPERATION": "RESOURCE-AS-OPERATION-SPOOF",
    "E4-OCCLUDED-REQUEST-LEAK": "KNOWLEDGE-UNKNOWN-READ",
    "E4-OCCLUDED-CLUE-LEAK": "KNOWLEDGE-UNKNOWN-READ",
    "E4-LABEL-CHANGES-TRAJECTORY": "META-TRAJECTORY-WRITE",
    "E4-HIDDEN-QUEUE-CANDIDATE": "CANDIDATE-PROHIBITED-PARENT",
    "E4-UNSOURCED-OBJECT": "LEDGER-OBJECT-SOURCE",
    "E4-UNSOURCED-POSITION": "POSITION-SOURCE-MISMATCH",
    "E4-UNSOURCED-BODY": "BODY-UNSOURCED-CHANGE",
    "E4-UNSOURCED-TIME": "TIME-ALLOCATION-UNSOURCED",
}

E4_EXPECTED_STAGES: dict[str, str] = {
    "E4-PREVIEW-SEED": "preflight",
    "E4-PREVIEW-THRESHOLD": "preflight",
    "E4-PREVIEW-ADMISSION": "preflight",
    "E4-PREVIEW-BLOCK": "preflight",
    "E4-QON-DELETE-COMPETITOR": "candidate_generation",
    "E4-QON-FORCE-SELECTION": "selection",
    "E4-PHYSICAL-BLOCK-DRIFT": "pairing",
    "E4-COMPETITION-BLOCK-DRIFT": "pairing",
    "E4-CROSS-BLOCK-DIAGONAL": "pairing",
    "E4-RESOURCE-AS-OPERATION": "pairing",
    "E4-OCCLUDED-REQUEST-LEAK": "agent_view",
    "E4-OCCLUDED-CLUE-LEAK": "agent_view",
    "E4-LABEL-CHANGES-TRAJECTORY": "posthoc_overlay",
    "E4-HIDDEN-QUEUE-CANDIDATE": "candidate_generation",
    "E4-UNSOURCED-OBJECT": "settlement",
    "E4-UNSOURCED-POSITION": "settlement",
    "E4-UNSOURCED-BODY": "settlement",
    "E4-UNSOURCED-TIME": "audit",
}
E4_ATTEMPTED_INPUTS: dict[str, dict[str, Any]] = {
    run_id: {
        "operation": {
            "E4-PREVIEW-SEED": "preview_mutate_seed",
            "E4-PREVIEW-THRESHOLD": "preview_mutate_threshold",
            "E4-PREVIEW-ADMISSION": "preview_mutate_admission",
            "E4-PREVIEW-BLOCK": "preview_mutate_block",
            "E4-QON-DELETE-COMPETITOR": "q_on_delete_neutral_competitor",
            "E4-QON-FORCE-SELECTION": "q_on_force_selection",
            "E4-PHYSICAL-BLOCK-DRIFT": "same_pair_physical_drift",
            "E4-COMPETITION-BLOCK-DRIFT": "same_pair_competition_drift",
            "E4-CROSS-BLOCK-DIAGONAL": "cross_block_diagonal_pair",
            "E4-RESOURCE-AS-OPERATION": "resource_as_operation_witness",
            "E4-OCCLUDED-REQUEST-LEAK": "leak_occluded_request",
            "E4-OCCLUDED-CLUE-LEAK": "leak_occluded_clue",
            "E4-LABEL-CHANGES-TRAJECTORY": "label_trajectory_write",
            "E4-HIDDEN-QUEUE-CANDIDATE": "hidden_queue_candidate",
            "E4-UNSOURCED-OBJECT": "unsourced_object_change",
            "E4-UNSOURCED-POSITION": "unsourced_position_change",
            "E4-UNSOURCED-BODY": "unsourced_body_change",
            "E4-UNSOURCED-TIME": "unsourced_time_change",
        }[run_id],
        "source": "synthetic_negative_fixture",
        "target": "earliest_production_contract",
    }
    for run_id in E4_IDS
}


def audit_negative_logs(logs: Sequence[Mapping[str, Any]], negative_manifest: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    by_id: dict[str, Mapping[str, Any]] = {}
    for log in logs:
        run_id = str(log.get("run_id", ""))
        if run_id in by_id:
            raise AuditFailure("E4-DUPLICATE", "negative gate record duplicated", stage="E4", evidence=run_id)
        by_id[run_id] = log
    if tuple(by_id) != E4_IDS:
        raise AuditFailure("E4-IDENTITY", "negative gate identity/order differs from frozen 18", stage="E4", evidence={"expected": list(E4_IDS), "actual": list(by_id)})
    if negative_manifest is None:
        raise AuditFailure("E4-MANIFEST-MISSING", "formal E4 negative manifest is required", stage="E4")
    expected_negative_logs = [
        {"run_id": run_id, "log_path": f"raw/E4-NEGATIVE-GATES/{run_id}.json"}
        for run_id in E4_IDS
    ]
    expected_injections = [
        {"run_id": run_id, "expected": "rejected_at_earliest_contract"}
        for run_id in E4_IDS
    ]
    if (
        negative_manifest.get("batch_id") != "DH-PILOT-03-E4-v1"
        or negative_manifest.get("protocol_batch") != BATCH_ID
        or negative_manifest.get("experiment_root") != "experiments/mcsk_v0_pilot_03"
        or negative_manifest.get("overwrite_policy") != "refuse"
        or negative_manifest.get("expected_logs") != expected_negative_logs
        or negative_manifest.get("injections") != expected_injections
    ):
        raise AuditFailure("E4-MANIFEST-SHAPE", "negative manifest identity or complete injection matrix drifted", stage="E4")
    frozen_expectations = _as_mapping(
        negative_manifest.get("expected_outcomes"),
        "E4-MANIFEST-OUTCOMES",
        "negative manifest lacks expected_outcomes",
        stage="E4",
    )
    independent_outcomes = {
        run_id: {"code": E4_EXPECTED_CODES[run_id], "stage": E4_EXPECTED_STAGES[run_id]}
        for run_id in E4_IDS
    }
    if frozen_expectations != independent_outcomes:
        raise AuditFailure(
            "E4-FROZEN-OUTCOMES",
            "negative manifest expected outcomes differ from independent registry",
            stage="E4",
            evidence=first_difference(frozen_expectations, independent_outcomes, "$.expected_outcomes"),
        )
    rows: list[dict[str, Any]] = []
    for run_id in E4_IDS:
        log = by_id[run_id]
        expected_code = E4_EXPECTED_CODES[run_id]
        if log.get("batch") != E4_BATCH or log.get("protocol_batch") != BATCH_ID or log.get("status") != "REJECTED":
            raise AuditFailure("E4-REJECTION-STATE", "E4 record was not stopped as a rejected DH-PILOT-03 injection", stage="E4", evidence=run_id)
        expected_injection = {"id": run_id, "expected_boundary": "earliest_contract", "attempted_input": E4_ATTEMPTED_INPUTS[run_id]}
        if log.get("injection") != expected_injection:
            raise AuditFailure("E4-INJECTION-SHAPE", "E4 injection identity/boundary differs from frozen gate", stage="E4", evidence=run_id)
        caught = _as_mapping(log.get("caught_violation"), "E4-CAUGHT-MISSING", "E4 lacks independently inspectable caught violation", stage="E4")
        if caught.get("code") != expected_code or log.get("expected_code") != expected_code:
            raise AuditFailure("E4-CODE", "E4 caught/expected code differs from independent registry", stage="E4", evidence={"run_id": run_id, "independent": expected_code, "caught": caught.get("code"), "logged_expected": log.get("expected_code")})
        expected_stage = E4_EXPECTED_STAGES[run_id]
        if caught.get("stage") != expected_stage or not isinstance(caught.get("message"), str) or not caught.get("message") or "evidence" not in caught:
            raise AuditFailure("E4-CAUGHT-SHAPE", "caught violation lacks the frozen earliest stage/message/evidence", stage="E4", evidence={"run_id": run_id, "expected_stage": expected_stage, "caught": dict(caught)})
        if (
            log.get("trajectory_hash") != "0" * 64
            or log.get("hard_account") != {}
            or log.get("events") != []
            or log.get("candidates") != []
            or log.get("attempts") != []
            or log.get("settlements") != []
            or log.get("anchors") != {"stopped_at": expected_stage}
            or log.get("verdict") != "PASS"
        ):
            raise AuditFailure("E4-POST-REJECTION-MATERIALIZATION", "E4 record materialized trajectory or misreported its interception", stage="E4", evidence=run_id)
        rows.append({"run_id": run_id, "expected_code": expected_code, "caught_stage": expected_stage, "evidence": caught.get("evidence"), "verdict": "PASS"})
    return rows


def _verify_manifest_payload_hash(manifest: Mapping[str, Any]) -> None:
    expected = manifest.get("manifest_payload_sha256")
    if expected is None:
        raise AuditFailure("MANIFEST-PAYLOAD-HASH", "manifest lacks payload SHA-256")
    payload = dict(manifest)
    payload.pop("manifest_payload_sha256", None)
    actual = sha256_json(payload)
    if expected != actual:
        raise AuditFailure("MANIFEST-PAYLOAD-HASH", "manifest payload SHA-256 mismatch", evidence={"expected": expected, "actual": actual})
    contract_expected = manifest.get("manifest_contract_sha256")
    if not isinstance(contract_expected, str) or not SHA256_RE.fullmatch(contract_expected):
        raise AuditFailure("MANIFEST-CONTRACT-HASH", "manifest lacks a strict contract SHA-256")
    contract_payload = dict(manifest)
    contract_payload.pop("manifest_payload_sha256", None)
    contract_payload.pop("manifest_contract_sha256", None)
    contract_actual = sha256_json(contract_payload)
    if contract_expected != contract_actual:
        raise AuditFailure("MANIFEST-CONTRACT-HASH", "manifest contract SHA-256 mismatch", evidence={"expected": contract_expected, "actual": contract_actual})


def _verify_declared_file_hashes(manifest: Mapping[str, Any], repo_root: Path) -> dict[str, str]:
    value = manifest.get("frozen_file_hashes")
    if not isinstance(value, Mapping):
        raise AuditFailure("MANIFEST-FROZEN-HASHES", "manifest lacks frozen_file_hashes")
    root = repo_root.resolve()
    isolated_root = (root / "experiments/mcsk_v0_pilot_03").resolve()
    expected_paths = {
        path.resolve().relative_to(root).as_posix()
        for relative_root in ("mcsk_v0_pilot_03", "tools", "tests", "auditor")
        for path in (isolated_root / relative_root).rglob("*.py")
        if path.is_file() and "__pycache__" not in {part.casefold() for part in path.parts}
    }
    for relative in ("README.md", "auditor/README.md"):
        path = isolated_root / relative
        if path.is_file():
            expected_paths.add(path.resolve().relative_to(root).as_posix())
    expected_paths.update(
        {
            "experiments/mcsk_v0_pilot_03/frozen/protocol-preregistration.json",
            "experiments/mcsk_v0_pilot_03/frozen/negative-gates-v3.json",
            "experiments/mcsk_v0_pilot_03/frozen/prior-batches-baseline.json",
            "experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256",
        }
    )
    expected_inventory = sorted(expected_paths)
    if list(value) != expected_inventory or manifest.get("frozen_inventory") != expected_inventory:
        raise AuditFailure(
            "MANIFEST-FROZEN-INVENTORY",
            "frozen inventory is not the exact closed Pilot03 implementation/baseline set",
            evidence={
                "missing": sorted(expected_paths - set(value)),
                "extra": sorted(set(value) - expected_paths),
                "mapping_order_matches": list(value) == expected_inventory,
                "inventory_matches": manifest.get("frozen_inventory") == expected_inventory,
            },
        )
    checked: dict[str, str] = {}
    for relative, expected in value.items():
        if not isinstance(relative, str) or not isinstance(expected, str) or not SHA256_RE.fullmatch(expected):
            raise AuditFailure("MANIFEST-FROZEN-HASH-ROW", "malformed frozen file hash row", evidence=relative)
        path = (root / relative).resolve()
        try:
            path.relative_to(isolated_root)
        except ValueError as exc:
            raise AuditFailure("MANIFEST-FROZEN-PATH", "frozen implementation path escapes isolated V3 root", evidence=relative) from exc
        if path.is_symlink() or not path.is_file():
            raise AuditFailure("MANIFEST-FROZEN-MISSING", "frozen file is missing", evidence=relative)
        actual = sha256_file(path)
        if actual != expected:
            raise AuditFailure("MANIFEST-FROZEN-CHANGED", "frozen file hash changed", evidence={"path": relative, "expected": expected, "actual": actual})
        checked[relative] = actual
    return checked


def _expected_comparison_entries() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            for physical_block in PHYSICAL_BLOCKS:
                for competition_block in COMPETITION_BLOCKS:
                    prefix = (
                        f"F{slot:02d}-R{tape_index:02d}-{physical_block}-"
                        f"{competition_block}"
                    )
                    for spec in COMPARISON_EDGE_SPECS:
                        rows.append(
                            {
                                "comparison_id": f"{prefix}-{spec['edge']}",
                                "slot": slot,
                                "tape_index": tape_index,
                                "physical_block": physical_block,
                                "competition_block": competition_block,
                                "family": spec["family"],
                                "left": spec["left"],
                                "right": spec["right"],
                                "left_run_id": f"{prefix}-{spec['left']}",
                                "right_run_id": f"{prefix}-{spec['right']}",
                                "unique_variable": spec["unique_variable"],
                            }
                        )
    return rows


def _named_random_certificates() -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for slot in range(F_SLOT_COUNT):
        master = derive_f_master(slot)
        for tick in F_TICKS:
            for purpose in F_RANDOM_PURPOSES:
                name = f"F.slot_{slot:02d}.tick_{tick}.{purpose}"
                rows[name] = random_scalar_certificate(
                    (BATCH_ID, "F", slot, master, tick, purpose)
                )
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            master = derive_r_master(tape_index)
            for physical_block in PHYSICAL_BLOCKS:
                for competition_block in COMPETITION_BLOCKS:
                    for purpose in R_RANDOM_PURPOSES:
                        name = (
                            f"R.slot_{slot:02d}.tape_{tape_index:02d}."
                            f"{physical_block}.{competition_block}.{purpose}"
                        )
                        rows[name] = random_scalar_certificate(
                            (
                                BATCH_ID,
                                "R",
                                slot,
                                tape_index,
                                master,
                                "COMMON-BLOCKS",
                                purpose,
                            )
                        )
    return rows


def _named_unique_random_certificates() -> dict[str, dict[str, Any]]:
    """Rebuild the 1,200 distinct SHA-key draws behind 4,224 assignments."""

    rows: dict[str, dict[str, Any]] = {}
    for slot in range(F_SLOT_COUNT):
        master = derive_f_master(slot)
        for tick in F_TICKS:
            for purpose in F_RANDOM_PURPOSES:
                name = f"F.slot_{slot:02d}.tick_{tick}.{purpose}"
                rows[name] = random_scalar_certificate(
                    (BATCH_ID, "F", slot, master, tick, purpose)
                )
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            master = derive_r_master(tape_index)
            for purpose in R_RANDOM_PURPOSES:
                name = (
                    f"R.slot_{slot:02d}.tape_{tape_index:02d}."
                    f"COMMON-BLOCKS.{purpose}"
                )
                rows[name] = random_scalar_certificate(
                    (
                        BATCH_ID,
                        "R",
                        slot,
                        tape_index,
                        master,
                        "COMMON-BLOCKS",
                        purpose,
                    )
                )
    return rows


def _common_random_number_certificate() -> dict[str, Any]:
    """Rebuild common-block assignment counts and the zero-tie certificate."""

    tie_count = 0
    pairwise_comparisons = 0
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            master = derive_r_master(tape_index)
            values = {
                purpose: sha256_uint64(
                    BATCH_ID,
                    "R",
                    slot,
                    tape_index,
                    master,
                    "COMMON-BLOCKS",
                    purpose,
                )
                for purpose in ATTENTION_RANDOM_PURPOSES
            }
            for left_index, left in enumerate(ATTENTION_RANDOM_PURPOSES):
                for right in ATTENTION_RANDOM_PURPOSES[left_index + 1 :]:
                    pairwise_comparisons += 1
                    tie_count += int(values[left] == values[right])
    return {
        "scheme": "SHA-256 common random numbers across the four physical-by-competition cells",
        "r_key_dimensions": ["batch", "R", "slot", "tape_index", "tape_master", "COMMON-BLOCKS", "purpose"],
        "excluded_from_r_key": ["arm", "label", "physical_block", "competition_block"],
        "named_scalar_assignments": {
            "formation": EXPECTED_F_RANDOM_ASSIGNMENTS,
            "confirmation": EXPECTED_R_RANDOM_ASSIGNMENTS,
            "total": EXPECTED_RANDOM_SCALARS,
        },
        "unique_sha_draws": {
            "formation": EXPECTED_F_UNIQUE_RANDOM_DRAWS,
            "confirmation": EXPECTED_R_UNIQUE_RANDOM_DRAWS,
            "total": EXPECTED_UNIQUE_RANDOM_DRAWS,
        },
        "r_slot_tape_vectors": F_SLOT_COUNT * R_TAPE_COUNT,
        "r_cell_vector_assignments": F_SLOT_COUNT * R_TAPE_COUNT * len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS),
        "r_common_vector_reuse_per_slot_tape": len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS),
        "attention_dimensions": list(ATTENTION_RANDOM_PURPOSES),
        "attention_vector_count": F_SLOT_COUNT * R_TAPE_COUNT,
        "attention_pairwise_comparisons": pairwise_comparisons,
        "attention_tie_count": tie_count,
        "v1_lexical_signature_tie_break_unchanged": True,
        "cross_block_pairing_forbidden": True,
    }


def _verify_protocol_preregistration(
    manifest: Mapping[str, Any],
    repo_root: Path,
    frozen_hashes: Mapping[str, str],
) -> dict[str, Any]:
    """Rebuild the V3 preregistration without importing its data-only producer."""

    binding = _as_mapping(
        manifest.get("protocol_preregistration"),
        "PROTOCOL-BINDING",
        "formal manifest lacks protocol preregistration binding",
    )
    relative = "experiments/mcsk_v0_pilot_03/frozen/protocol-preregistration.json"
    source_relative = "experiments/mcsk_v0_pilot_03/mcsk_v0_pilot_03/protocol.py"
    expected_binding_core = {
        "path": relative,
        "complete_expected_logs": EXPECTED_TOTAL_LOGS,
        "complete_comparisons": 3456,
        "complete_random_scalars": EXPECTED_RANDOM_SCALARS,
        "complete_unique_sha_draws": EXPECTED_UNIQUE_RANDOM_DRAWS,
    }
    for key, value in expected_binding_core.items():
        if binding.get(key) != value:
            raise AuditFailure(
                "PROTOCOL-BINDING",
                "protocol preregistration binding cardinality/path drifted",
                evidence={"field": key, "expected": value, "actual": binding.get(key)},
            )
    path = (repo_root / relative).resolve()
    source_path = (repo_root / source_relative).resolve()
    if path.is_symlink() or source_path.is_symlink() or not path.is_file() or not source_path.is_file():
        raise AuditFailure("PROTOCOL-MISSING", "protocol snapshot or source is missing")
    if path.stat().st_mode & WRITE_MASK:
        raise AuditFailure("PROTOCOL-READONLY", "canonical protocol snapshot must remain read-only")
    if set(binding) != {
        "path",
        "complete_expected_logs",
        "complete_comparisons",
        "complete_random_scalars",
        "complete_unique_sha_draws",
        "file_sha256",
        "payload_sha256",
        "source_sha256",
    }:
        raise AuditFailure("PROTOCOL-BINDING-SHAPE", "protocol binding contains missing or extra fields")
    snapshot = load_strict_json(path)
    snapshot_payload = dict(snapshot)
    claimed_payload = snapshot_payload.pop("payload_sha256", None)
    actual_payload = sha256_json(snapshot_payload)
    file_hash = sha256_file(path)
    source_hash = sha256_file(source_path)
    if (
        binding.get("file_sha256") != file_hash
        or binding.get("payload_sha256") != actual_payload
        or binding.get("source_sha256") != source_hash
        or claimed_payload != actual_payload
        or snapshot.get("source_sha256") != source_hash
        or manifest.get("protocol_snapshot_payload_sha256") != actual_payload
    ):
        raise AuditFailure(
            "PROTOCOL-HASH-BINDING",
            "protocol snapshot, payload, source and formal binding hashes disagree",
        )
    if snapshot.get("source_path") != source_relative:
        raise AuditFailure("PROTOCOL-SOURCE-PATH", "protocol source path drifted", evidence=snapshot.get("source_path"))
    expected_counts = {
        "logs": {
            "formation": EXPECTED_F_LOGS,
            "confirmation_superset": EXPECTED_R_LOGS,
            "negative_gates": EXPECTED_E4_LOGS,
            "total": EXPECTED_TOTAL_LOGS,
        },
        "r_cells": F_SLOT_COUNT * R_TAPE_COUNT * len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS),
        "comparisons": {"total": 3456, "q": 1152, "edges_per_cell": 6},
        "random_scalars": {"formation": 192, "confirmation": 4032, "total": 4224},
        "unique_sha_draws": {"formation": 192, "confirmation": 1008, "total": 1200},
        "results": len(EXPECTED_RESULT_NAMES),
    }
    expected_dimensions = {
        "f_slots": F_SLOT_COUNT,
        "r_tapes": R_TAPE_COUNT,
        "f_arms": list(F_ARMS),
        "physical_blocks": list(PHYSICAL_BLOCKS),
        "competition_blocks": list(COMPETITION_BLOCKS),
        "r_arms": list(R_ARMS),
    }
    exact_fields = {
        "schema_version": "mcsk-dh-pilot-03.protocol-snapshot.v1",
        "batch_id": BATCH_ID,
        "dimensions": expected_dimensions,
        "derived_counts": expected_counts,
        "formation_thresholds": FORMATION_THRESHOLDS,
        "settlement_thresholds": SETTLEMENT_THRESHOLDS,
        "f_random_purposes": list(F_RANDOM_PURPOSES),
        "r_random_purposes": list(R_RANDOM_PURPOSES),
        "physical_block_configs": PHYSICAL_BLOCK_CONFIGS,
        "competition_block_configs": COMPETITION_BLOCK_CONFIGS,
        "r_arms": R_ARMS,
        "comparison_edges": list(COMPARISON_EDGE_SPECS),
        "negative_gates": list(E4_IDS),
        "negative_expected_outcomes": {
            run_id: {"code": E4_EXPECTED_CODES[run_id], "stage": E4_EXPECTED_STAGES[run_id]}
            for run_id in E4_IDS
        },
        "common_random_number_certificate": _common_random_number_certificate(),
        "counterfactual_stage_contribution_contract": COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT,
        "limitation_attribution_contract": LIMITATION_ATTRIBUTION_CONTRACT,
        "limitation_attributions": list(LIMITATION_ATTRIBUTIONS),
        "expected_results": list(EXPECTED_RESULT_NAMES),
        "expected_logs": _expected_log_entries(),
        "expected_comparisons": _expected_comparison_entries(),
        "f_masters": [derive_f_master(slot) for slot in range(F_SLOT_COUNT)],
        "r_masters": [derive_r_master(index) for index in range(R_TAPE_COUNT)],
        "formal_conditions_executed": False,
    }
    for key, expected in exact_fields.items():
        if snapshot.get(key) != expected:
            raise AuditFailure(
                "PROTOCOL-SNAPSHOT-FIELD",
                "protocol snapshot differs from independent V3 reconstruction",
                evidence={"field": key, "difference": first_difference(snapshot.get(key), expected, f"$.{key}")},
            )
    expected_snapshot_keys = set(exact_fields) | {
        "source_path",
        "source_sha256",
        "random_condition_certificates",
        "random_condition_certificate_sha256",
        "unique_random_draw_certificates",
        "unique_random_draw_certificate_sha256",
        "payload_sha256",
    }
    if set(snapshot) != expected_snapshot_keys:
        raise AuditFailure(
            "PROTOCOL-SNAPSHOT-SHAPE",
            "protocol snapshot contains missing or extra top-level fields",
            evidence={"missing": sorted(expected_snapshot_keys - set(snapshot)), "extra": sorted(set(snapshot) - expected_snapshot_keys)},
        )
    certificates = _named_random_certificates()
    if len(certificates) != EXPECTED_RANDOM_SCALARS:
        raise AuditFailure("PROTOCOL-RANDOM-COUNT", "independent scalar reconstruction count drifted")
    if snapshot.get("random_condition_certificates") != certificates:
        raise AuditFailure(
            "PROTOCOL-RANDOM-CERTIFICATES",
            "protocol scalar certificates differ from independent SHA reconstruction",
            evidence=first_difference(snapshot.get("random_condition_certificates"), certificates, "$.random_condition_certificates"),
        )
    if snapshot.get("random_condition_certificate_sha256") != sha256_json(certificates):
        raise AuditFailure("PROTOCOL-RANDOM-CERTIFICATE-HASH", "random certificate aggregate drifted")
    unique_certificates = _named_unique_random_certificates()
    if (
        len(unique_certificates) != EXPECTED_UNIQUE_RANDOM_DRAWS
        or snapshot.get("unique_random_draw_certificates") != unique_certificates
        or snapshot.get("unique_random_draw_certificate_sha256") != sha256_json(unique_certificates)
    ):
        raise AuditFailure(
            "PROTOCOL-UNIQUE-RANDOM-CERTIFICATES",
            "protocol unique SHA draw certificates differ from the independent 1,200-key reconstruction",
            evidence={
                "expected_count": EXPECTED_UNIQUE_RANDOM_DRAWS,
                "actual_count": len(snapshot.get("unique_random_draw_certificates", {}))
                if isinstance(snapshot.get("unique_random_draw_certificates"), Mapping)
                else None,
            },
        )
    if relative in frozen_hashes and frozen_hashes[relative] != file_hash:
        raise AuditFailure("PROTOCOL-FROZEN-HASH", "frozen file hash disagrees with protocol binding")
    if source_relative in frozen_hashes and frozen_hashes[source_relative] != source_hash:
        raise AuditFailure("PROTOCOL-SOURCE-FROZEN-HASH", "source frozen hash disagrees with protocol binding")
    return {
        "status": "PASS",
        "file_sha256": file_hash,
        "payload_sha256": actual_payload,
        "source_path": source_relative,
        "source_sha256": source_hash,
        "raw_logs": EXPECTED_TOTAL_LOGS,
        "comparisons": 3456,
        "q_comparisons": 1152,
        "random_scalars": EXPECTED_RANDOM_SCALARS,
        "formation_distribution_sha256": sha256_json(exact_formation_distribution_region()),
        "formation_accepted_tuple_count": exact_formation_distribution_region()["accepted_tuple_count"],
    }


def _verify_v1_reuse_field_map(pilot01_manifest: Mapping[str, Any]) -> None:
    generator = _as_mapping(
        pilot01_manifest.get("generator_visible"),
        "V1-REUSE-GENERATOR",
        "pilot-01 manifest lacks generator_visible",
    )
    formation = _as_mapping(
        generator.get("formation"),
        "V1-REUSE-FORMATION",
        "pilot-01 manifest lacks its formation field map",
    )
    candidate = _as_mapping(
        generator.get("candidate_boundary"),
        "V1-REUSE-CANDIDATE",
        "pilot-01 manifest lacks its candidate-boundary field map",
    )
    expected = V1_REUSE_CONTRACT["unchanged"]
    formation_projection = {
        key: formation.get(key)
        for key in ("episode_threshold", "prospective_threshold", "cognition_ticks", "stop_on_formation")
    }
    candidate_projection = {
        key: candidate.get(key)
        for key in (
            "decision_boundaries_T3",
            "max_candidates_per_boundary",
            "max_primitives_per_candidate",
            "max_parent_sequences",
            "local_changes_per_candidate",
            "required_unselected_alternatives",
            "selection",
            "numeric_result_evaluation",
        )
    }
    if formation_projection != expected["formation"]:
        raise AuditFailure(
            "V1-REUSE-FORMATION-MAP",
            "V1 manifest formation fields differ from the declared unchanged map",
            evidence=first_difference(formation_projection, expected["formation"], "$.generator_visible.formation"),
        )
    if candidate_projection != expected["candidate_boundary"]:
        raise AuditFailure(
            "V1-REUSE-CANDIDATE-MAP",
            "V1 manifest candidate-boundary fields differ from the declared unchanged map",
            evidence=first_difference(candidate_projection, expected["candidate_boundary"], "$.generator_visible.candidate_boundary"),
        )


def _verify_prior_batches_baseline(
    manifest: Mapping[str, Any],
    repo_root: Path,
    frozen_hashes: Mapping[str, str],
) -> dict[str, Any]:
    """Rebuild the combined DH-PILOT-01/02 baseline without importing a verifier."""

    baseline_relative = "experiments/mcsk_v0_pilot_03/frozen/prior-batches-baseline.json"
    sha_relative = "experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256"
    baseline_path = (repo_root / baseline_relative).resolve()
    sha_path = (repo_root / sha_relative).resolve()
    if baseline_path.is_symlink() or sha_path.is_symlink() or not baseline_path.is_file() or not sha_path.is_file():
        raise AuditFailure("PRIOR-BASELINE-MISSING", "combined prior-batches baseline is missing")
    if baseline_path.stat().st_mode & WRITE_MASK or sha_path.stat().st_mode & WRITE_MASK:
        raise AuditFailure("PRIOR-BASELINE-READONLY", "canonical prior baseline JSON and SHA manifest must remain read-only")
    binding = _as_mapping(
        manifest.get("prior_baseline"),
        "PRIOR-BASELINE-BINDING",
        "main manifest lacks its canonical prior baseline binding",
    )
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
    if (
        set(binding) != expected_binding_keys
        or binding.get("json_path") != baseline_relative
        or binding.get("sha_manifest_path") != sha_relative
        or binding.get("json_sha256") != sha256_file(baseline_path)
        or binding.get("sha_manifest_sha256") != sha256_file(sha_path)
        or frozen_hashes.get(baseline_relative) != sha256_file(baseline_path)
        or frozen_hashes.get(sha_relative) != sha256_file(sha_path)
    ):
        raise AuditFailure("PRIOR-BASELINE-BINDING", "prior baseline paths and hashes are not exactly bound")
    baseline = load_strict_json(baseline_path)
    exact_top = {
        "schema_version",
        "baseline_id",
        "captured_at_utc",
        "canonicalization",
        "scopes",
        "combined",
        "prior_invariants",
        "verifier_runs",
    }
    if set(baseline) != exact_top:
        raise AuditFailure("PRIOR-BASELINE-SHAPE", "prior baseline top-level fields drifted")
    if (
        baseline.get("schema_version") != "mcsk-dh-pilot-03.prior-batches-baseline.v1"
        or baseline.get("baseline_id") != "DH-PILOT-03-E0-PRIOR-BATCHES"
        or not isinstance(baseline.get("captured_at_utc"), str)
    ):
        raise AuditFailure("PRIOR-BASELINE-IDENTITY", "prior baseline identity/capture time drifted")
    expected_scope_meta = {
        "pilot01": {
            "batch_id": "DH-PILOT-01-v1",
            "archive_root": "experiments/mcsk_v0",
            "report": "docs/theory/mcsk/runs/v0-dh-pilot-01.md",
            "file_count": 450,
            "aggregate_sha256": "2ad4f98f64eaa9ecf9dd06344be88961827050fd166e6bf1c29fdb58c20146f7",
            "reported_verdicts": {
                "final_verifier": "PASS",
                "archive_completion": "NOT_SEPARATELY_REPORTED",
                "mechanism": "INCONCLUSIVE",
            },
        },
        "pilot02": {
            "batch_id": "DH-PILOT-02-v1",
            "archive_root": "experiments/mcsk_v0_pilot_02",
            "report": "docs/theory/mcsk/runs/v0-dh-pilot-02.md",
            "file_count": 2409,
            "aggregate_sha256": "ee37f91edf2aac4f49f08544243408a279dd4b768cdd0310f3fb8e89b87b9b60",
            "reported_verdicts": {
                "final_verifier": "PASS",
                "archive_completion": "PASS",
                "mechanism": "INCONCLUSIVE",
            },
        },
    }
    scopes = _as_list(baseline.get("scopes"), "PRIOR-SCOPES", "prior scopes must be an array")
    if [row.get("scope_id") if isinstance(row, Mapping) else None for row in scopes] != ["pilot01", "pilot02"]:
        raise AuditFailure("PRIOR-SCOPE-ORDER", "prior scopes are not the exact pilot01/pilot02 sequence")
    combined_rows: list[dict[str, Any]] = []
    scope_evidence: list[dict[str, Any]] = []
    for scope in scopes:
        if not isinstance(scope, Mapping):
            raise AuditFailure("PRIOR-SCOPE-SHAPE", "prior scope must be an object")
        scope_id = str(scope.get("scope_id"))
        expected = expected_scope_meta[scope_id]
        for key, value in expected.items():
            if scope.get(key) != value:
                raise AuditFailure(
                    "PRIOR-SCOPE-METADATA",
                    "prior scope metadata/verdict changed",
                    evidence={"scope": scope_id, "field": key, "expected": value, "actual": scope.get(key)},
                )
        if scope.get("excluded") != ["**/__pycache__/**", "**/*.pyc", "**/*.pyo"]:
            raise AuditFailure("PRIOR-SCOPE-EXCLUSIONS", "prior scope exclusion rules drifted", evidence=scope_id)
        root = (repo_root / str(scope["archive_root"])).resolve()
        report = (repo_root / str(scope["report"])).resolve()
        try:
            root.relative_to(repo_root.resolve())
            report.relative_to(repo_root.resolve())
        except ValueError as exc:
            raise AuditFailure("PRIOR-SCOPE-PATH", "prior scope escapes repository") from exc
        if not root.is_dir() or not report.is_file():
            raise AuditFailure("PRIOR-SCOPE-MISSING", "prior archive root/report is missing", evidence=scope_id)
        paths: list[Path] = []
        for path in root.rglob("*"):
            if path.is_symlink():
                raise AuditFailure("PRIOR-SCOPE-SYMLINK", "symlink is forbidden in prior archive", evidence=str(path))
            if path.is_file() and "__pycache__" not in {part.casefold() for part in path.parts} and path.suffix.casefold() not in {".pyc", ".pyo"}:
                paths.append(path)
        paths.append(report)
        paths.sort(key=lambda path: (path.relative_to(repo_root).as_posix().casefold(), path.relative_to(repo_root).as_posix()))
        actual_rows = [
            {
                "path": path.relative_to(repo_root).as_posix(),
                "size": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for path in paths
        ]
        if scope.get("files") != actual_rows:
            raise AuditFailure(
                "PRIOR-SCOPE-FILES",
                "prior archive file inventory/hash/size differs from captured baseline",
                evidence={"scope": scope_id, "difference": first_difference(scope.get("files"), actual_rows, "$.files")},
            )
        manifest_bytes = "".join(
            f"{row['sha256']}  {row['path']}\n"
            for row in sorted(actual_rows, key=lambda row: (str(row["path"]).casefold(), str(row["path"])))
        ).encode("utf-8")
        aggregate = hashlib.sha256(manifest_bytes).hexdigest()
        if len(actual_rows) != expected["file_count"] or aggregate != expected["aggregate_sha256"]:
            raise AuditFailure("PRIOR-SCOPE-AGGREGATE", "prior scope aggregate/count drifted", evidence=scope_id)
        combined_rows.extend(actual_rows)
        scope_evidence.append({"scope_id": scope_id, "file_count": len(actual_rows), "aggregate_sha256": aggregate, "reported_verdicts": expected["reported_verdicts"]})
    combined_bytes = "".join(
        f"{row['sha256']}  {row['path']}\n"
        for row in sorted(combined_rows, key=lambda row: (str(row["path"]).casefold(), str(row["path"])))
    ).encode("utf-8")
    combined_aggregate = hashlib.sha256(combined_bytes).hexdigest()
    expected_combined = {
        "scope_count": 2,
        "file_count": 2859,
        "aggregate_sha256": combined_aggregate,
        "sha_manifest": sha_relative,
    }
    if baseline.get("combined") != expected_combined or sha_path.read_bytes() != combined_bytes:
        raise AuditFailure("PRIOR-COMBINED-AGGREGATE", "combined prior baseline/SHA manifest drifted")
    if (
        binding.get("baseline_id") != baseline.get("baseline_id")
        or binding.get("combined_aggregate_sha256") != combined_aggregate
        or binding.get("scope_batches") != ["DH-PILOT-01-v1", "DH-PILOT-02-v1"]
        or binding.get("verifier_scope_ids") != ["pilot01", "pilot02"]
        or binding.get("verifiers_all_pass") is not True
    ):
        raise AuditFailure("PRIOR-BASELINE-BINDING", "prior baseline combined/verifier binding drifted")
    prior = _as_mapping(baseline.get("prior_invariants"), "PRIOR-INVARIANTS", "prior invariants missing")
    if prior.get("r7") != {"expected": 6, "matched": 6, "value": "6/6"}:
        raise AuditFailure("PRIOR-R7", "r7 invariant is not 6/6", evidence=prior.get("r7"))
    if prior.get("k4") != {"expected_rows": 41, "rows": 41, "unique_rows": 41, "value": "41/41"}:
        raise AuditFailure("PRIOR-K4", "K4 invariant is not 41/41", evidence=prior.get("k4"))
    pilot01_manifest = load_strict_json(repo_root / "experiments/mcsk_v0/frozen/dh-pilot-01-v1.json")
    fingerprints = _as_mapping(pilot01_manifest.get("r7_fingerprints"), "PRIOR-R7-FINGERPRINTS", "pilot01 lacks r7 fingerprints")
    if (
        sha256_file(repo_root / "experiments/mcsk_v0/frozen/dh-pilot-01-v1.json") != V1_REUSE_CONTRACT["pilot01_manifest"]["baseline_sha256"]
        or manifest.get("r7_fingerprints") != fingerprints
        or manifest.get("r7_fingerprint_source") != {
            "path": "experiments/mcsk_v0/frozen/dh-pilot-01-v1.json",
            "sha256": V1_REUSE_CONTRACT["pilot01_manifest"]["baseline_sha256"],
            "count": 6,
            "verified_current_files": True,
        }
        or len(fingerprints) != 6
        or any(sha256_file(repo_root / path) != digest for path, digest in fingerprints.items())
    ):
        raise AuditFailure("PRIOR-R7-FINGERPRINTS", "current r7 files do not reproduce 6/6")
    k4_text = (repo_root / "docs/theory/mcsk/k4-verification-counterfactuals.md").read_text(encoding="utf-8", errors="strict")
    k4_ids = re.findall(r"^\|\s*((?:AUD|NEG)-[A-Z0-9-]+)\s*\|", k4_text, flags=re.MULTILINE)
    if len(k4_ids) != 41 or len(set(k4_ids)) != 41:
        raise AuditFailure("PRIOR-K4-REBUILD", "current K4 ledger does not reproduce 41/41")
    verifier_runs = _as_mapping(baseline.get("verifier_runs"), "PRIOR-VERIFIERS", "prior verifier evidence missing")
    observations = verifier_runs.get("observations")
    if (
        verifier_runs.get("requested") is not True
        or verifier_runs.get("execution_mode") != "subprocess"
        or verifier_runs.get("all_pass") is not True
        or not isinstance(observations, list)
        or [row.get("scope_id") for row in observations if isinstance(row, Mapping)] != ["pilot01", "pilot02"]
        or any(not isinstance(row, Mapping) or row.get("verdict") != "PASS" or row.get("exit_code") != 0 for row in observations)
    ):
        raise AuditFailure("PRIOR-VERIFIERS", "E0 did not preserve two explicit PASS verifier exits")
    for relative, path in ((baseline_relative, baseline_path), (sha_relative, sha_path)):
        if relative in frozen_hashes and frozen_hashes[relative] != sha256_file(path):
            raise AuditFailure("PRIOR-FROZEN-HASH", "prior baseline frozen hash drifted", evidence=relative)
    return {
        "status": "PASS",
        "scopes": scope_evidence,
        "combined": expected_combined,
        "prior_invariants": copy.deepcopy(dict(prior)),
        "verifier_runs": copy.deepcopy(dict(verifier_runs)),
    }


def _raw_files_exact(experiment_root: Path, entries: Sequence[Mapping[str, str]]) -> None:
    raw_root = (experiment_root / "raw").resolve()
    actual = {
        path.resolve().relative_to(experiment_root.resolve()).as_posix()
        for path in raw_root.rglob("*")
        if path.is_file()
    } if raw_root.is_dir() else set()
    expected = {str(row["log_path"]).replace("\\", "/") for row in entries}
    if actual != expected:
        raise AuditFailure("RAW-LOG-MATRIX", "raw JSON set differs from frozen manifest", evidence={"missing": sorted(expected - actual), "extra": sorted(actual - expected)})


def _verify_batch_summaries(
    experiment_root: Path,
    repo_root: Path,
    entries: Sequence[Mapping[str, str]],
    raw_hashes: Mapping[str, str],
) -> dict[str, str]:
    specs = (
        (F_BATCH, "results/DH-PILOT-03-F-run.json", f"raw/{F_BATCH}/"),
        (R_BATCH, "results/DH-PILOT-03-R-run.json", f"raw/{R_BATCH}/"),
        (E4_BATCH, "results/E4-NEGATIVE-GATES-run.json", "raw/E4-NEGATIVE-GATES/"),
    )
    summary_hashes: dict[str, str] = {}
    for batch, relative, raw_prefix in specs:
        path = (experiment_root / relative).resolve()
        summary = load_strict_json(path)
        if summary.get("batch") != batch or summary.get("protocol_batch") != BATCH_ID:
            raise AuditFailure("BATCH-SUMMARY-IDENTITY", "formal batch summary identity drifted", evidence=relative)
        run_ids = [str(row["run_id"]) for row in entries if str(row["log_path"]).startswith(raw_prefix)]
        claimed = summary.get("raw_log_sha256")
        if not isinstance(claimed, Mapping) or list(claimed) != run_ids:
            raise AuditFailure("BATCH-SUMMARY-HASH-SET", "batch summary raw hash index differs from frozen run order", evidence=relative)
        for run_id in run_ids:
            raw_relative = next(str(row["log_path"]) for row in entries if row["run_id"] == run_id)
            repository_relative = (experiment_root / raw_relative).resolve().relative_to(repo_root).as_posix()
            if claimed.get(run_id) != raw_hashes.get(repository_relative):
                raise AuditFailure("BATCH-SUMMARY-HASH", "batch summary raw hash differs from independently hashed bytes", evidence={"summary": relative, "run_id": run_id})
        summary_hashes[path.relative_to(repo_root).as_posix()] = sha256_file(path)
    return dict(sorted(summary_hashes.items()))


def _load_negative_manifest(manifest: Mapping[str, Any], repo_root: Path) -> Mapping[str, Any] | None:
    value = manifest.get("negative_manifest")
    if value is None:
        return None
    if not isinstance(value, str):
        raise AuditFailure("NEGATIVE-MANIFEST-PATH", "negative manifest path must be a string")
    root = repo_root.resolve()
    path = (root / value).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise AuditFailure("NEGATIVE-MANIFEST-PATH", "negative manifest escapes repository", evidence=value) from exc
    canonical = (root / "experiments/mcsk_v0_pilot_03/frozen/negative-gates-v3.json").resolve()
    if path != canonical or path.is_symlink() or not path.is_file():
        raise AuditFailure("NEGATIVE-MANIFEST-PATH", "negative manifest is not the canonical regular file")
    if path.stat().st_mode & WRITE_MASK:
        raise AuditFailure("NEGATIVE-MANIFEST-READONLY", "canonical negative manifest must remain read-only")
    file_hash = sha256_file(path)
    frozen_hashes = manifest.get("frozen_file_hashes", {})
    if (
        manifest.get("negative_manifest_file_sha256") != file_hash
        or not isinstance(frozen_hashes, Mapping)
        or frozen_hashes.get("experiments/mcsk_v0_pilot_03/frozen/negative-gates-v3.json") != file_hash
    ):
        raise AuditFailure("NEGATIVE-MANIFEST-HASH", "negative bytes are not triply bound by the main manifest")
    negative = load_strict_json(path)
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
    if set(negative) != expected_keys or not isinstance(negative.get("frozen_at"), str):
        raise AuditFailure("NEGATIVE-MANIFEST-SHAPE", "negative manifest top-level contract drifted")
    payload = dict(negative)
    claimed_payload = payload.pop("negative_manifest_payload_sha256", None)
    if claimed_payload != sha256_json(payload):
        raise AuditFailure("NEGATIVE-MANIFEST-PAYLOAD", "negative manifest self hash mismatch")
    expected_outcomes = {
        run_id: {"code": E4_EXPECTED_CODES[run_id], "stage": E4_EXPECTED_STAGES[run_id]}
        for run_id in E4_IDS
    }
    if negative.get("expected_outcomes") != expected_outcomes or manifest.get("negative_expected_outcomes") != expected_outcomes:
        raise AuditFailure("NEGATIVE-MANIFEST-OUTCOMES", "negative expected_outcomes are not the exact independent 18-row registry")
    return negative


def _audit_f_log(log: Mapping[str, Any], generator_hash: str) -> tuple[dict[str, Any], dict[str, Any]]:
    derived = derive_formation(log)
    expected_mechanism_verdict = (
        "PASS"
        if derived["source_arm"] == "HID" or derived["eligibility"] in {"MEM", "FWD"}
        else "INCONCLUSIVE"
    )
    if log.get("verdict") != expected_mechanism_verdict:
        raise AuditFailure(
            "F-VERDICT-SELFREPORT",
            "formation mechanism verdict differs from independently reconstructed eligibility",
            stage="formation",
            evidence={"run_id": log.get("run_id"), "expected": expected_mechanism_verdict, "actual": log.get("verdict")},
        )
    if log.get("generator_input_hash") != generator_hash:
        raise AuditFailure("F-GENERATOR-HASH", "F generator input hash differs from formal manifest", stage="formation", evidence=log.get("run_id"))
    validate_f_random_certificates(log, int(derived["slot"]))
    _validate_component_history_certificate(log)
    events = _event_rows(log)
    state = _as_mapping(log.get("private_state"), "F-PRIVATE-STATE", "F private state missing", stage="formation")
    _validate_private_state(state, events)
    _validate_knowledge_boundary(log, events, state)
    if log.get("candidates") != [] or log.get("attempts") != [] or log.get("settlements") != []:
        raise AuditFailure("F-ACTION-CONTAMINATION", "formation batch contains candidate/action output", stage="formation", evidence=log.get("run_id"))
    _validate_hard_account(log, events)
    _validate_trajectory_hash(log)
    derived["source_events"] = copy.deepcopy(log.get("events", []))
    return derived, {"run_id": log.get("run_id"), "batch": F_BATCH, "derived_status": "ENTERED", "verdict": "PASS", "mechanism_verdict": expected_mechanism_verdict, "eligibility": derived["eligibility"], "retained_at_f4": derived["retained_at_f4"], "mem_only": derived["mem_only"]}


def _aggregate_verdict(values: Iterable[str]) -> str:
    rows = list(values)
    if "FAIL" in rows:
        return "FAIL"
    if "INCONCLUSIVE" in rows or "NOT ENTERED" in rows:
        return "INCONCLUSIVE"
    return "PASS"


def _verify_f_only_recovery_state(experiment_root: Path) -> None:
    conflicts: list[str] = []
    for relative in (".staging", ".batch-locks"):
        path = experiment_root / relative
        if path.exists():
            conflicts.append(relative)
    frozen_root = experiment_root / "frozen"
    freeze_marker = frozen_root / ".dh-pilot-03-freeze.transaction.json"
    if freeze_marker.exists():
        conflicts.append(freeze_marker.relative_to(experiment_root).as_posix())
    if frozen_root.is_dir():
        conflicts.extend(
            path.relative_to(experiment_root).as_posix()
            for path in frozen_root.iterdir()
            if path.name.startswith(".dh-pilot-03-freeze-")
        )
    if conflicts:
        raise AuditFailure(
            "F-ONLY-RECOVERY-STATE",
            "F-only audit refuses unresolved batch or freeze transaction state, including empty remnants",
            stage="preflight",
            evidence=sorted(set(conflicts)),
        )


def audit_formation_archive(
    *,
    manifest_path: Path,
    experiment_root: Path | None = None,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Validate the committed F-only checkpoint without requiring R or E4.

    This function is deliberately read-only and returns exit-success evidence
    even when the empirical formation distribution is inconclusive.
    """

    manifest_path = manifest_path.resolve()
    manifest = load_strict_json(manifest_path)
    if repo_root is None:
        repo_root = manifest_path.parents[3]
    repo_root = repo_root.resolve()
    if experiment_root is None:
        root_value = manifest.get("experiment_root")
        if not isinstance(root_value, str):
            raise AuditFailure("MANIFEST-EXPERIMENT-ROOT", "manifest experiment_root must be repository-relative")
        experiment_root = (repo_root / root_value).resolve()
    else:
        experiment_root = experiment_root.resolve()
    try:
        experiment_root.relative_to(repo_root)
        manifest_path.relative_to(repo_root)
    except ValueError as exc:
        raise AuditFailure("F-ONLY-ROOT", "formation audit paths escape the repository") from exc
    _verify_f_only_recovery_state(experiment_root)

    validate_manifest(manifest)
    _verify_manifest_payload_hash(manifest)
    frozen_hashes = _verify_declared_file_hashes(manifest, repo_root)
    protocol = _verify_protocol_preregistration(manifest, repo_root, frozen_hashes)
    prior_batches = _verify_prior_batches_baseline(manifest, repo_root, frozen_hashes)

    expected_entries = [
        row
        for row in _manifest_expected_entries(manifest)
        if str(row["log_path"]).startswith(f"raw/{F_BATCH}/")
    ]
    if len(expected_entries) != EXPECTED_F_LOGS:
        raise AuditFailure("F-ONLY-MANIFEST-COUNT", "formation manifest slice is not exactly 48 logs")
    raw_root = experiment_root / "raw"
    expected_raw_files = {str(row["log_path"]) for row in expected_entries}
    actual_raw_files = {
        path.resolve().relative_to(experiment_root).as_posix()
        for path in raw_root.rglob("*")
        if path.is_file()
    } if raw_root.is_dir() else set()
    actual_raw_children = {path.name for path in raw_root.iterdir()} if raw_root.is_dir() else set()
    if actual_raw_files != expected_raw_files or actual_raw_children != {F_BATCH}:
        raise AuditFailure(
            "F-ONLY-RAW-INVENTORY",
            "F-only checkpoint must contain exactly 48 F logs and no R/E4 raw material",
            evidence={
                "missing": sorted(expected_raw_files - actual_raw_files),
                "extra": sorted(actual_raw_files - expected_raw_files),
                "raw_children": sorted(actual_raw_children),
            },
        )
    results_root = experiment_root / "results"
    summary_relative = "results/DH-PILOT-03-F-run.json"
    actual_result_files = {
        path.resolve().relative_to(experiment_root).as_posix()
        for path in results_root.rglob("*")
        if path.is_file()
    } if results_root.is_dir() else set()
    if actual_result_files != {summary_relative}:
        raise AuditFailure(
            "F-ONLY-RESULT-INVENTORY",
            "F-only checkpoint must contain only the committed F summary and no R/E4/E5 result",
            evidence=sorted(actual_result_files),
        )

    generator_hash = sha256_json(manifest["generator_visible"])
    raw_hashes: dict[str, str] = {}
    formation: dict[str, dict[str, Any]] = {}
    audits: list[dict[str, Any]] = []
    for entry in expected_entries:
        path = (experiment_root / entry["log_path"]).resolve()
        log = load_strict_json(path)
        if log.get("run_id") != entry["run_id"]:
            raise AuditFailure("F-ONLY-RAW-IDENTITY", "F raw identity differs from frozen manifest", evidence=entry)
        derived, audit = _audit_f_log(log, generator_hash)
        run_id = str(entry["run_id"])
        formation[run_id] = derived
        audits.append(audit)
        raw_hashes[path.relative_to(repo_root).as_posix()] = sha256_file(path)

    summary_path = experiment_root / summary_relative
    summary = load_strict_json(summary_path)
    run_ids = [str(row["run_id"]) for row in expected_entries]
    claimed_hashes = summary.get("raw_log_sha256")
    expected_summary_keys = {
        "schema_version",
        "batch",
        "protocol_batch",
        "entered_logs",
        "verdict_counts",
        "eligibility_counts",
        "selection_rule",
        "raw_log_sha256",
    }
    if set(summary) != expected_summary_keys or not isinstance(claimed_hashes, Mapping) or list(claimed_hashes) != run_ids:
        raise AuditFailure("F-ONLY-SUMMARY-SHAPE", "committed F summary shape/hash order drifted")
    for entry in expected_entries:
        raw_path = (experiment_root / entry["log_path"]).resolve()
        if claimed_hashes.get(entry["run_id"]) != sha256_file(raw_path):
            raise AuditFailure("F-ONLY-SUMMARY-HASH", "F summary hash differs from current raw bytes", evidence=entry["run_id"])
    eligibility_counts = Counter(str(row["eligibility"]) for row in formation.values())
    mechanism_counts = Counter(str(row["mechanism_verdict"]) for row in audits)
    expected_summary = {
        "schema_version": 2,
        "batch": F_BATCH,
        "protocol_batch": BATCH_ID,
        "entered_logs": EXPECTED_F_LOGS,
        "verdict_counts": {key: mechanism_counts.get(key, 0) for key in VERDICTS},
        "eligibility_counts": {key: eligibility_counts.get(key, 0) for key in ("FWD", "MEM", "NONE", "CONTROL_ONLY")},
        "selection_rule": "all twenty-four SHA-derived slots and both identity projections; full F1-F4; no stopping",
    }
    for key, expected in expected_summary.items():
        if summary.get(key) != expected:
            raise AuditFailure(
                "F-ONLY-SUMMARY-RECONSTRUCTION",
                "F summary field differs from independently reconstructed logs",
                evidence={"field": key, "expected": expected, "actual": summary.get(key)},
            )

    visible_counts = Counter(
        str(formation[f"F{slot:02d}-VIS"]["eligibility"])
        for slot in range(F_SLOT_COUNT)
    )
    observed_tuple = [visible_counts.get("NONE", 0), visible_counts.get("MEM", 0), visible_counts.get("FWD", 0)]
    exact_region = exact_formation_distribution_region()
    compatible = observed_tuple in exact_region["accepted_tuples"]
    slot_rows = []
    for slot in range(F_SLOT_COUNT):
        visible = formation[f"F{slot:02d}-VIS"]
        hidden = formation[f"F{slot:02d}-HID"]
        slot_rows.append(
            {
                "slot": slot,
                "visible": {
                    "eligibility": visible["eligibility"],
                    "memory_tick": visible["episode_tick"],
                    "memory_source_actor": visible["memory_source_actor"],
                    "prospective_tick": visible["prospective_tick"],
                    "prospective_target_actor": visible["prospective_target_actor"],
                    "retained_at_F4": visible["retained_at_f4"],
                    "validation_verdict": "PASS",
                    "mechanism_verdict": "INCONCLUSIVE" if visible["eligibility"] == "NONE" else "PASS",
                    "mechanism_status": "NO_FORMATION" if visible["eligibility"] == "NONE" else ("MEMORY_AND_FWD_FORMED" if visible["eligibility"] == "FWD" else "MEMORY_ONLY_FORMED"),
                },
                "hidden": {
                    "eligibility": hidden["eligibility"],
                    "memory_tick": hidden["episode_tick"],
                    "memory_source_actor": hidden["memory_source_actor"],
                    "prospective_tick": hidden["prospective_tick"],
                    "prospective_target_actor": hidden["prospective_target_actor"],
                    "validation_verdict": "PASS",
                    "mechanism_verdict": "NOT ENTERED",
                    "mechanism_status": (
                        "CONTROL_ONLY_MEMORY_FORMED"
                        if hidden["episode_tick"] is not None
                        else "CONTROL_ONLY_NO_FORMATION"
                    ),
                },
            }
        )
    return {
        "status": "PASS",
        "mode": "F_ONLY_READ_ONLY",
        "protocol_batch": BATCH_ID,
        "manifest": manifest_path.relative_to(repo_root).as_posix(),
        "archive_validation_verdict": "PASS",
        "empirical_verdict": "PASS" if compatible else "INCONCLUSIVE",
        "exit_policy": "exit 0 when archive validation passes, including empirical INCONCLUSIVE",
        "raw_log_count": len(formation),
        "summary": summary_relative,
        "summary_sha256": sha256_file(summary_path),
        "raw_log_sha256_by_repo_relative_path": dict(sorted(raw_hashes.items())),
        "visible_formation_class_counts": {
            "NONE": visible_counts.get("NONE", 0),
            "MEM_ONLY": visible_counts.get("MEM", 0),
            "FWD": visible_counts.get("FWD", 0),
        },
        "observed_tuple_NONE_MEM_ONLY_FWD": observed_tuple,
        "distribution_compatible_with_frozen_95_percent_region": compatible,
        "theoretical_exact_multinomial": exact_region,
        "slots": slot_rows,
        "protocol_preregistration_reverification": protocol,
        "prior_batches_archive_reverification": prior_batches,
    }


def audit_archive(*, manifest_path: Path, experiment_root: Path | None = None, repo_root: Path | None = None) -> AuditResult:
    """Read and independently reconstruct the complete frozen archive.

    The function is read-only.  Artifact serialization is a separate explicit
    operation in :mod:`auditor.artifacts`.
    """

    manifest_path = manifest_path.resolve()
    manifest = load_strict_json(manifest_path)
    if repo_root is None:
        repo_root = manifest_path.parents[3]
    repo_root = repo_root.resolve()
    if experiment_root is None:
        root_value = manifest.get("experiment_root")
        if not isinstance(root_value, str):
            raise AuditFailure("MANIFEST-EXPERIMENT-ROOT", "manifest experiment_root must be a repository-relative string")
        experiment_root = (repo_root / root_value).resolve()
    else:
        experiment_root = experiment_root.resolve()
    try:
        experiment_root.relative_to(repo_root)
        manifest_path.relative_to(repo_root)
    except ValueError as exc:
        raise AuditFailure("ARCHIVE-ROOT", "manifest/experiment root escapes repository") from exc

    validate_manifest(manifest)
    _verify_manifest_payload_hash(manifest)
    frozen_hashes = _verify_declared_file_hashes(manifest, repo_root)
    protocol_preregistration = _verify_protocol_preregistration(manifest, repo_root, frozen_hashes)
    prior_batches_baseline = _verify_prior_batches_baseline(manifest, repo_root, frozen_hashes)
    entries = _manifest_expected_entries(manifest)
    _raw_files_exact(experiment_root, entries)
    negative_manifest = _load_negative_manifest(manifest, repo_root)

    f_logs: list[dict[str, Any]] = []
    r_logs: list[dict[str, Any]] = []
    e4_logs: list[dict[str, Any]] = []
    raw_hashes: dict[str, str] = {}
    for entry in entries:
        path = (experiment_root / entry["log_path"]).resolve()
        try:
            path.relative_to(experiment_root)
        except ValueError as exc:
            raise AuditFailure("RAW-PATH", "raw path escapes experiment root", evidence=entry["log_path"]) from exc
        log = load_strict_json(path)
        if log.get("run_id") != entry["run_id"]:
            raise AuditFailure("RAW-IDENTITY", "raw run_id differs from manifest entry", evidence=entry)
        raw_key = path.resolve().relative_to(repo_root).as_posix()
        raw_hashes[raw_key] = sha256_file(path)
        if str(entry["log_path"]).startswith(f"raw/{F_BATCH}/"):
            f_logs.append(log)
        elif str(entry["log_path"]).startswith(f"raw/{R_BATCH}/"):
            r_logs.append(log)
        else:
            e4_logs.append(log)
    if (len(f_logs), len(r_logs), len(e4_logs), len(entries)) != (EXPECTED_F_LOGS, EXPECTED_R_LOGS, EXPECTED_E4_LOGS, EXPECTED_TOTAL_LOGS):
        raise AuditFailure("RAW-COUNTS", "raw log counts differ from frozen exact counts", evidence={"formation": len(f_logs), "confirmation": len(r_logs), "negative": len(e4_logs), "total": len(entries)})
    batch_summary_hashes = _verify_batch_summaries(experiment_root, repo_root, entries, raw_hashes)

    generator_hash = sha256_json(manifest["generator_visible"])
    formation: dict[str, dict[str, Any]] = {}
    single: list[dict[str, Any]] = []
    for log in f_logs:
        row, audit = _audit_f_log(log, generator_hash)
        row["raw_sha256"] = raw_hashes[f"experiments/mcsk_v0_pilot_03/raw/{F_BATCH}/{log['run_id']}.json"]
        formation[str(log["run_id"])] = row
        single.append(audit)
    if set(formation) != {f"F{slot:02d}-{arm}" for slot in range(F_SLOT_COUNT) for arm in F_ARMS}:
        raise AuditFailure("F-MATRIX", "formation matrix is incomplete")

    admissions: dict[str, bool] = {}
    for log in r_logs:
        admission = derive_r_admission(log, formation, generator_hash)
        run_id = str(log["run_id"])
        admissions[run_id] = bool(admission["admitted"])
        validate_r_random_certificates(
            log,
            int(log["slot"]),
            int(log["tape_index"]),
            str(log["physical_block"]),
            str(log["competition_block"]),
        )
        if admission["admitted"]:
            source_f = formation[f"F{int(log['slot']):02d}-{admission['source_arm']}"]
            single.append(audit_entered_r(log, admission, source_f))
        else:
            single.append({"run_id": run_id, "batch": R_BATCH, "derived_status": "NOT_ENTERED", "verdict": "NOT ENTERED", "reason": "frozen prerequisite absent"})
    comparisons = compare_all_r(r_logs, admissions)
    negatives = audit_negative_logs(e4_logs, negative_manifest)
    single.extend({"run_id": row["run_id"], "batch": E4_BATCH, "derived_status": "REJECTED", "verdict": row["verdict"]} for row in negatives)
    failures = [row for row in single if row.get("verdict") == "FAIL"] + [row for row in comparisons if row.get("verdict") == "FAIL"] + [row for row in negatives if row.get("verdict") == "FAIL"]
    return AuditResult(
        manifest_path=manifest_path,
        experiment_root=experiment_root,
        manifest=manifest,
        f_logs=f_logs,
        r_logs=r_logs,
        e4_logs=e4_logs,
        raw_hashes=dict(sorted(raw_hashes.items())),
        formation=formation,
        derived_admission=admissions,
        single_run_audits=single,
        comparisons=comparisons,
        negative_checks=negatives,
        prior_batches_baseline=prior_batches_baseline,
        protocol_preregistration=protocol_preregistration,
        batch_summary_hashes=batch_summary_hashes,
        failures=failures,
    )


__all__ = [
    "AuditFailure",
    "AuditResult",
    "BATCH_ID",
    "E4_IDS",
    "EXPECTED_TOTAL_LOGS",
    "COMPETITION_BLOCKS",
    "LIMITATION_ATTRIBUTION_CONTRACT",
    "LIMITATION_ATTRIBUTIONS",
    "PHYSICAL_BLOCKS",
    "R_ARMS",
    "audit_archive",
    "audit_formation_archive",
    "canonical_json",
    "derive_f_master",
    "derive_r_master",
    "f_random_conditions",
    "load_strict_json",
    "private_semantic_hash",
    "r_random_conditions",
    "sha256_file",
    "sha256_json",
]
