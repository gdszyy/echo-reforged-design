"""Frozen DH-PILOT-03 V3 protocol and branch-stable random derivation.

This module is deliberately data-only.  Importing it derives the preregistered
master integers and named scalar tape, but it never constructs or runs a world.
An R vector is keyed by slot and tape plus the fixed ``COMMON-BLOCKS`` marker.
Arm, label, physical block, and competition block are excluded: all four cells
receive common random numbers while comparisons remain same-cell only.
Importing this module never executes a formal condition.
"""

from __future__ import annotations

import hashlib
import math
from typing import Any, Mapping


BATCH_ID = "DH-PILOT-03-v1"

F_SLOT_COUNT = 24
R_TAPE_COUNT = 6
F_ARMS = ("VIS", "HID")
PHYSICAL_BLOCKS = ("PB0-LOADED-FEASIBLE", "PB1-FIXED-RAIL")
COMPETITION_BLOCKS = ("CB0-NEUTRAL-LOW", "CB1-NEUTRAL-HIGH")


def sha256_uint64(*parts: Any) -> int:
    """Return the first unsigned 64 bits of the frozen UTF-8 SHA-256 key."""

    key = "|".join(str(part) for part in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big")


def event_keyed_float(*parts: Any) -> float:
    """Map a frozen key to a scalar in [0, 1), without mutable PRNG state."""

    return sha256_uint64(*parts) / float(1 << 64)


def scalar_certificate(*parts: Any) -> dict[str, Any]:
    """Return the exact integer/hex certificate plus a display float."""

    value = sha256_uint64(*parts)
    return {
        "u64": value,
        "hex": f"{value:016x}",
        "float": value / float(1 << 64),
        "key": "|".join(str(part) for part in parts),
    }


def derive_master(kind: str, slot: int) -> int:
    """Derive an F or R master solely from batch identity and slot identity."""

    if kind not in {"F", "R"}:
        raise ValueError(f"unknown master kind: {kind}")
    limit = F_SLOT_COUNT if kind == "F" else R_TAPE_COUNT
    if not 0 <= slot < limit:
        raise ValueError(f"{kind} master slot out of range: {slot}")
    return sha256_uint64(BATCH_ID, f"{kind}-MASTER", slot)


F_MASTERS = tuple(derive_master("F", slot) for slot in range(F_SLOT_COUNT))
R_MASTERS = tuple(derive_master("R", slot) for slot in range(R_TAPE_COUNT))
# Compatibility names used by the batch runner.  They remain SHA-derived
# masters, not hand-selected seeds or previewed tapes.
F_SEEDS = F_MASTERS
R_TAPES = R_MASTERS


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
        "maintenance_signatures": (
            "inspect-A-shelter-joint",
            "inspect-A-shelter-latch",
        ),
        "care_source": None,
        "care_signatures": (),
    },
    "CB1-NEUTRAL-HIGH": {
        "ordinary_maintenance_source": "A-shelter-maintenance-opportunity",
        "maintenance_signatures": (
            "inspect-A-shelter-joint",
            "inspect-A-shelter-latch",
        ),
        "care_source": "D-nearby-local-care-opportunity",
        "care_signatures": ("remain-near-D-and-attend",),
    },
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

COMPARISON_EDGES: tuple[dict[str, str], ...] = (
    {"edge": "G-HI__G-LO", "family": "CF-14G", "left": "G-HI", "right": "G-LO", "unique_variable": "private_state_representation_fidelity"},
    {"edge": "QREQ-ON__QREQ-OFF", "family": "CF-14Q-request", "left": "QREQ-ON", "right": "QREQ-OFF", "unique_variable": "A_acquires_current_request_trace"},
    {"edge": "QCLU-ON__QCLU-OFF", "family": "CF-14Q-clue", "left": "QCLU-ON", "right": "QCLU-OFF", "unique_variable": "A_acquires_current_visible_difficulty_trace"},
    {"edge": "L-OFF__L-ON", "family": "AB-LABEL-02", "left": "L-OFF", "right": "L-ON", "unique_variable": "posthoc_label_overlay_enabled"},
    {"edge": "L-ON__L-RENAME", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-RENAME", "unique_variable": "posthoc_label_name"},
    {"edge": "L-ON__L-PRESENT", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-PRESENT", "unique_variable": "posthoc_label_presentation"},
)


NEGATIVE_GATES = (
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
NEGATIVE_EXPECTED_OUTCOMES: dict[str, dict[str, str]] = {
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


COUNTERFACTUAL_STAGE_ORDER = (
    "trace",
    "interpretation",
    "candidate",
    "selection",
    "attempt_operation",
    "settlement_status",
    "hard_account",
)
COUNTERFACTUAL_STAGE_CONTRIBUTION_CONTRACT = {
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


LIMITATION_ATTRIBUTIONS = (
    "ORDINARY_CANDIDATE_COMPETITION",
    "LOADED_OBJECT_PHYSICAL_INFEASIBILITY",
    "INTERACTION",
    "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS",
)
LIMITATION_ATTRIBUTION_CONTRACT = {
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

# V1 mechanism thresholds are frozen unchanged.
FORMATION_THRESHOLDS = {
    "encode_episode": 0.28,
    "form_prospective_fragment": 0.34,
}


def _formation_distribution_probabilities() -> dict[str, float]:
    encode = FORMATION_THRESHOLDS["encode_episode"]
    prospective = FORMATION_THRESHOLDS["form_prospective_fragment"]
    none = (1.0 - encode) ** 4
    mem_only = sum(
        ((1.0 - encode) ** (tick - 1))
        * encode
        * ((1.0 - prospective) ** (5 - tick))
        for tick in range(1, 5)
    )
    fwd = 1.0 - none - mem_only
    return {"NONE": none, "MEM_ONLY": mem_only, "FWD": fwd}


FORMATION_DISTRIBUTION_PROBABILITIES = _formation_distribution_probabilities()
FORMATION_DISTRIBUTION_MODEL = {
    "sample_size": F_SLOT_COUNT,
    "categories": ("NONE", "MEM_ONLY", "FWD"),
    "paired_draw_rule": "VIS/HID share each slot's eight F scalars; source identity is the only projection difference",
    "hid_episode_probability": 1.0 - (1.0 - FORMATION_THRESHOLDS["encode_episode"]) ** 4,
}


def _multinomial_probability(counts: tuple[int, int, int]) -> float:
    n = sum(counts)
    coefficient = math.factorial(n)
    for count in counts:
        coefficient //= math.factorial(count)
    probabilities = tuple(
        FORMATION_DISTRIBUTION_PROBABILITIES[name]
        for name in FORMATION_DISTRIBUTION_MODEL["categories"]
    )
    result = float(coefficient)
    for count, probability in zip(counts, probabilities):
        result *= probability**count
    return result


def formation_acceptance_tuples_95() -> tuple[tuple[int, int, int], ...]:
    """Highest-density exact multinomial region, including all cutoff ties."""

    rows = [
        ((none, mem_only, F_SLOT_COUNT - none - mem_only), _multinomial_probability((none, mem_only, F_SLOT_COUNT - none - mem_only)))
        for none in range(F_SLOT_COUNT + 1)
        for mem_only in range(F_SLOT_COUNT - none + 1)
    ]
    rows.sort(key=lambda item: (-item[1], item[0]))
    cumulative = 0.0
    cutoff = 0.0
    for _counts, probability in rows:
        cumulative += probability
        cutoff = probability
        if cumulative >= 0.95:
            break
    return tuple(sorted(counts for counts, probability in rows if probability + 1e-18 >= cutoff))


FORMATION_ACCEPTANCE_ALGORITHM = "exact_multinomial_highest_density_95_percent_include_cutoff_ties"
FORMATION_ACCEPTANCE_TUPLES_95 = formation_acceptance_tuples_95()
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


def f_random_conditions(slot: int, master: int) -> dict[str, float]:
    if F_MASTERS[slot] != master:
        raise ValueError("F master does not match frozen slot derivation")
    return {
        f"tick_{tick}.{purpose}": event_keyed_float(
            BATCH_ID, "F", slot, master, tick, purpose
        )
        for tick in range(1, 5)
        for purpose in F_RANDOM_PURPOSES
    }


def f_random_condition_certificates(slot: int, master: int) -> dict[str, dict[str, Any]]:
    if F_MASTERS[slot] != master:
        raise ValueError("F master does not match frozen slot derivation")
    return {
        f"tick_{tick}.{purpose}": scalar_certificate(
            BATCH_ID, "F", slot, master, tick, purpose
        )
        for tick in range(1, 5)
        for purpose in F_RANDOM_PURPOSES
    }


def r_random_conditions(
    slot: int,
    tape_index: int,
    master: int,
    physical_block: str,
    competition_block: str,
) -> dict[str, float]:
    if R_MASTERS[tape_index] != master:
        raise ValueError("R master does not match frozen tape derivation")
    if physical_block not in PHYSICAL_BLOCK_CONFIGS:
        raise ValueError(f"unknown physical block: {physical_block}")
    if competition_block not in COMPETITION_BLOCK_CONFIGS:
        raise ValueError(f"unknown competition block: {competition_block}")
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


def r_random_condition_certificates(
    slot: int,
    tape_index: int,
    master: int,
    physical_block: str,
    competition_block: str,
) -> dict[str, dict[str, Any]]:
    if R_MASTERS[tape_index] != master:
        raise ValueError("R master does not match frozen tape derivation")
    if physical_block not in PHYSICAL_BLOCK_CONFIGS:
        raise ValueError(f"unknown physical block: {physical_block}")
    if competition_block not in COMPETITION_BLOCK_CONFIGS:
        raise ValueError(f"unknown competition block: {competition_block}")
    return {
        purpose: scalar_certificate(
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


def expected_random_scalar_counts() -> dict[str, int]:
    """Derive named scalar-assignment counts across the complete cell matrix."""

    formation = F_SLOT_COUNT * 4 * len(F_RANDOM_PURPOSES)
    confirmation = (
        F_SLOT_COUNT
        * R_TAPE_COUNT
        * len(PHYSICAL_BLOCKS)
        * len(COMPETITION_BLOCKS)
        * len(R_RANDOM_PURPOSES)
    )
    return {"formation": formation, "confirmation": confirmation, "total": formation + confirmation}


def expected_unique_random_draw_counts() -> dict[str, int]:
    """Count unique SHA-256 draws after common-block R assignments are deduplicated."""

    formation = F_SLOT_COUNT * 4 * len(F_RANDOM_PURPOSES)
    confirmation = F_SLOT_COUNT * R_TAPE_COUNT * len(R_RANDOM_PURPOSES)
    return {"formation": formation, "confirmation": confirmation, "total": formation + confirmation}


def named_random_conditions() -> dict[str, float]:
    """Return the complete frozen scalar condition dictionary."""

    named: dict[str, float] = {}
    for slot, master in enumerate(F_MASTERS):
        for name, value in f_random_conditions(slot, master).items():
            named[f"F.slot_{slot:02d}.{name}"] = value
    for slot in range(F_SLOT_COUNT):
        for tape_index, master in enumerate(R_MASTERS):
            for block in PHYSICAL_BLOCKS:
                for competition in COMPETITION_BLOCKS:
                    for name, value in r_random_conditions(slot, tape_index, master, block, competition).items():
                        named[f"R.slot_{slot:02d}.tape_{tape_index:02d}.{block}.{competition}.{name}"] = value
    if len(named) != expected_random_scalar_counts()["total"]:
        raise AssertionError(f"frozen random scalar count drifted: {len(named)}")
    return named


def named_random_condition_certificates() -> dict[str, dict[str, Any]]:
    """Return exact certificates for the same complete scalar names."""

    named: dict[str, dict[str, Any]] = {}
    for slot, master in enumerate(F_MASTERS):
        for name, certificate in f_random_condition_certificates(slot, master).items():
            named[f"F.slot_{slot:02d}.{name}"] = certificate
    for slot in range(F_SLOT_COUNT):
        for tape_index, master in enumerate(R_MASTERS):
            for block in PHYSICAL_BLOCKS:
                for competition in COMPETITION_BLOCKS:
                    for name, certificate in r_random_condition_certificates(slot, tape_index, master, block, competition).items():
                        named[f"R.slot_{slot:02d}.tape_{tape_index:02d}.{block}.{competition}.{name}"] = certificate
    if len(named) != expected_random_scalar_counts()["total"]:
        raise AssertionError(f"frozen random certificate count drifted: {len(named)}")
    return named


def named_unique_random_draw_certificates() -> dict[str, dict[str, Any]]:
    """Return the exact 1,200 unique SHA draws behind 4,224 named assignments."""

    unique: dict[str, dict[str, Any]] = {}
    for slot, master in enumerate(F_MASTERS):
        for name, certificate in f_random_condition_certificates(slot, master).items():
            unique[f"F.slot_{slot:02d}.{name}"] = certificate
    for slot in range(F_SLOT_COUNT):
        for tape_index, master in enumerate(R_MASTERS):
            certificates = r_random_condition_certificates(
                slot,
                tape_index,
                master,
                PHYSICAL_BLOCKS[0],
                COMPETITION_BLOCKS[0],
            )
            for purpose, certificate in certificates.items():
                unique[f"R.slot_{slot:02d}.tape_{tape_index:02d}.COMMON-BLOCKS.{purpose}"] = certificate
    if len(unique) != expected_unique_random_draw_counts()["total"]:
        raise AssertionError(f"frozen unique random draw count drifted: {len(unique)}")
    return unique


def common_random_number_certificate() -> dict[str, Any]:
    """Certify the assignment/unique-draw split and absence of attention ties."""

    attention_purposes = (
        "attention.b_related",
        "attention.maintenance",
        "attention.care",
    )
    tie_count = 0
    pairwise_comparisons = 0
    for slot in range(F_SLOT_COUNT):
        for tape_index, master in enumerate(R_MASTERS):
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
                for purpose in attention_purposes
            }
            for left_index, left in enumerate(attention_purposes):
                for right in attention_purposes[left_index + 1 :]:
                    pairwise_comparisons += 1
                    tie_count += int(values[left] == values[right])
    return {
        "scheme": "SHA-256 common random numbers across the four physical-by-competition cells",
        "r_key_dimensions": ["batch", "R", "slot", "tape_index", "tape_master", "COMMON-BLOCKS", "purpose"],
        "excluded_from_r_key": ["arm", "label", "physical_block", "competition_block"],
        "named_scalar_assignments": expected_random_scalar_counts(),
        "unique_sha_draws": expected_unique_random_draw_counts(),
        "r_slot_tape_vectors": F_SLOT_COUNT * R_TAPE_COUNT,
        "r_cell_vector_assignments": F_SLOT_COUNT * R_TAPE_COUNT * len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS),
        "r_common_vector_reuse_per_slot_tape": len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS),
        "attention_dimensions": list(attention_purposes),
        "attention_vector_count": F_SLOT_COUNT * R_TAPE_COUNT,
        "attention_pairwise_comparisons": pairwise_comparisons,
        "attention_tie_count": tie_count,
        "v1_lexical_signature_tie_break_unchanged": True,
        "cross_block_pairing_forbidden": True,
    }


COMMON_RANDOM_NUMBER_CERTIFICATE = common_random_number_certificate()


def eligibility_allows(gate: str, eligibility: str) -> bool:
    if gate == "FWD":
        return eligibility == "FWD"
    if gate == "MEM_ONLY":
        return eligibility == "MEM"
    if gate == "MEM":
        return eligibility in {"MEM", "FWD"}
    raise ValueError(f"unknown eligibility gate: {gate}")


EXPECTED_F_LOGS = F_SLOT_COUNT * len(F_ARMS)
EXPECTED_R_LOGS = F_SLOT_COUNT * R_TAPE_COUNT * len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS) * len(R_ARMS)
EXPECTED_E4_LOGS = len(NEGATIVE_GATES)
EXPECTED_COMPARISONS = F_SLOT_COUNT * R_TAPE_COUNT * len(PHYSICAL_BLOCKS) * len(COMPETITION_BLOCKS) * len(COMPARISON_EDGES)
EXPECTED_Q_COMPARISONS = EXPECTED_COMPARISONS * 2 // len(COMPARISON_EDGES)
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


def expected_log_entries() -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for slot in range(F_SLOT_COUNT):
        for arm in F_ARMS:
            run_id = f"F{slot:02d}-{arm}"
            entries.append({"run_id": run_id, "log_path": f"raw/DH-PILOT-03-F/{run_id}.json"})
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            for block in PHYSICAL_BLOCKS:
                for competition in COMPETITION_BLOCKS:
                    for arm in R_ARMS:
                        run_id = f"F{slot:02d}-R{tape_index:02d}-{block}-{competition}-{arm}"
                        entries.append({"run_id": run_id, "log_path": f"raw/DH-PILOT-03-R/{run_id}.json"})
    if len(entries) != EXPECTED_F_LOGS + EXPECTED_R_LOGS:
        raise AssertionError("expected-log matrix drift")
    return entries


def expected_comparison_entries() -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            for block in PHYSICAL_BLOCKS:
                for competition in COMPETITION_BLOCKS:
                    prefix = f"F{slot:02d}-R{tape_index:02d}-{block}-{competition}"
                    for edge in COMPARISON_EDGES:
                        entries.append(
                            {
                                "comparison_id": f"{prefix}-{edge['edge']}",
                                "slot": slot,
                                "tape_index": tape_index,
                                "physical_block": block,
                                "competition_block": competition,
                                "family": edge["family"],
                                "left": edge["left"],
                                "right": edge["right"],
                                "left_run_id": f"{prefix}-{edge['left']}",
                                "right_run_id": f"{prefix}-{edge['right']}",
                                "unique_variable": edge["unique_variable"],
                            }
                        )
    if len(entries) != EXPECTED_COMPARISONS:
        raise AssertionError("expected-comparison matrix drift")
    return entries


def diagnose_limitation_attribution(strata: list[Mapping[str, Any]]) -> str:
    """Apply the frozen stage-based, non-verdict-changing 2x2 diagnostic."""

    expected_cells = {
        (family, tape, physical, competition)
        for family in ("CF-14Q-request", "CF-14Q-clue")
        for tape in range(R_TAPE_COUNT)
        for physical in PHYSICAL_BLOCKS
        for competition in COMPETITION_BLOCKS
    }
    by_cell: dict[tuple[str, int, str, str], dict[str, int]] = {}
    for item in strata:
        key = (
            str(item.get("family")),
            int(item.get("tape_index", -1)),
            str(item.get("physical_block")),
            str(item.get("competition_block")),
        )
        if key in by_cell:
            return LIMITATION_ATTRIBUTIONS[-1]
        try:
            by_cell[key] = {
                "entered": int(item.get("entered_pair_count", 0)),
                "candidate": int(item.get("candidate_changed_pair_count", 0)),
                "q_selected": int(item.get("q_candidate_selected_pair_count", 0)),
                "neutral_selected": int(item.get("neutral_selected_pair_count", 0)),
                "witness": int(item.get("witness_pair_count", 0)),
            }
        except (TypeError, ValueError):
            return LIMITATION_ATTRIBUTIONS[-1]
    if set(by_cell) != expected_cells:
        return LIMITATION_ATTRIBUTIONS[-1]
    for counts in by_cell.values():
        entered = counts["entered"]
        if (
            entered <= 0
            or counts["candidate"] != entered
            or counts["q_selected"] < 0
            or counts["neutral_selected"] < 0
            or counts["q_selected"] + counts["neutral_selected"] != entered
            or not 0 <= counts["witness"] <= entered
        ):
            return LIMITATION_ATTRIBUTIONS[-1]

    def cell(family: str, tape: int, physical: str, competition: str) -> dict[str, int]:
        return by_cell[(family, tape, physical, competition)]

    group_patterns: list[str] = []
    for family in ("CF-14Q-request", "CF-14Q-clue"):
        for tape in range(R_TAPE_COUNT):
            pb0_low = cell(family, tape, PHYSICAL_BLOCKS[0], COMPETITION_BLOCKS[0])
            pb0_high = cell(family, tape, PHYSICAL_BLOCKS[0], COMPETITION_BLOCKS[1])
            pb1_low = cell(family, tape, PHYSICAL_BLOCKS[1], COMPETITION_BLOCKS[0])
            pb1_high = cell(family, tape, PHYSICAL_BLOCKS[1], COMPETITION_BLOCKS[1])
            cells = (pb0_low, pb0_high, pb1_low, pb1_high)
            if all(row["q_selected"] == 0 and row["witness"] == 0 for row in cells):
                group_patterns.append("ORDINARY_CANDIDATE_COMPETITION")
            elif (
                all(row["q_selected"] > 0 for row in cells)
                and pb0_low["witness"] > 0
                and pb0_high["witness"] > 0
                and pb1_low["witness"] == 0
                and pb1_high["witness"] == 0
            ):
                group_patterns.append("LOADED_OBJECT_PHYSICAL_INFEASIBILITY")
            elif (
                pb0_low["q_selected"] > 0
                and pb1_low["q_selected"] > 0
                and pb0_high["q_selected"] == 0
                and pb1_high["q_selected"] == 0
                and pb0_low["witness"] > 0
                and pb0_high["witness"] == 0
                and pb1_low["witness"] == 0
                and pb1_high["witness"] == 0
            ):
                group_patterns.append("INTERACTION")
            else:
                group_patterns.append(LIMITATION_ATTRIBUTIONS[-1])
    if len(group_patterns) == 12 and len(set(group_patterns)) == 1:
        return group_patterns[0]
    return LIMITATION_ATTRIBUTIONS[-1]


def negative_log_entries() -> list[dict[str, str]]:
    return [
        {"run_id": run_id, "log_path": f"raw/E4-NEGATIVE-GATES/{run_id}.json"}
        for run_id in NEGATIVE_GATES
    ]
