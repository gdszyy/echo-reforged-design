"""Frozen DH-PILOT-02 protocol and branch-stable random derivation.

This module is deliberately data-only.  Importing it derives the preregistered
master integers and named scalar tape, but it never constructs or runs a world.
An R vector is keyed by slot, tape and physical block; the arm name is excluded
so every within-block counterfactual receives the identical vector.
"""

from __future__ import annotations

import hashlib
import math
from typing import Any


BATCH_ID = "DH-PILOT-02-v1"

F_SLOT_COUNT = 16
R_TAPE_COUNT = 4
F_ARMS = ("VIS", "HID")
PHYSICAL_BLOCKS = ("PB0-MOVE-RELEASE", "PB1-MOVE-OBSERVE")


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
    "PB0-MOVE-RELEASE": {
        "loaded_object_motion_feasible": True,
        "loaded_object_release_feasible": True,
        "self_motion_feasible": True,
        "observation_feasible": True,
        "signal_feasible": True,
        "constraint_fact": None,
    },
    "PB1-MOVE-OBSERVE": {
        "loaded_object_motion_feasible": False,
        "loaded_object_release_feasible": False,
        "self_motion_feasible": True,
        "observation_feasible": True,
        "signal_feasible": True,
        "constraint_fact": "loaded-vessel-clearance-blocked-by-fixed-rail",
    },
}


R_ARMS: dict[str, dict[str, Any]] = {
    "G-HI": {"family": "CF-14G", "fidelity": "high", "cue": "none", "gate": "MEM"},
    "G-LO": {"family": "CF-14G", "fidelity": "low", "cue": "none", "gate": "MEM"},
    "R-CUE": {"family": "CF-15R", "fidelity": "high", "cue": "recall_on", "gate": "MEM_ONLY"},
    "R-OCC": {"family": "CF-15R", "fidelity": "high", "cue": "recall_off", "gate": "MEM_ONLY"},
    "QREQ-ON": {"family": "CF-14Q-request", "cue": "request_on", "gate": "FWD"},
    "QREQ-OFF": {"family": "CF-14Q-request", "cue": "request_off", "gate": "FWD"},
    "QCLU-ON": {"family": "CF-14Q-clue", "cue": "clue_on", "gate": "FWD"},
    "QCLU-OFF": {"family": "CF-14Q-clue", "cue": "clue_off", "gate": "FWD"},
    "MREQ-VIS": {"family": "CF-14M-request", "cue": "request_on", "source_arm": "VIS", "gate": "FWD"},
    "MREQ-HID": {"family": "CF-14M-request", "cue": "request_on", "source_arm": "HID", "gate": "FWD"},
    "MCLU-VIS": {"family": "CF-14M-clue", "cue": "clue_on", "source_arm": "VIS", "gate": "FWD"},
    "MCLU-HID": {"family": "CF-14M-clue", "cue": "clue_on", "source_arm": "HID", "gate": "FWD"},
    "P-ON": {"family": "CF-14P", "cue": "none", "fragment_callable": True, "gate": "FWD"},
    "P-OFF": {"family": "CF-14P", "cue": "none", "fragment_callable": False, "gate": "FWD"},
    "L-OFF": {"family": "AB-LABEL-02", "cue": "none", "overlay": "off", "gate": "MEM"},
    "L-ON": {"family": "AB-LABEL-02", "cue": "none", "overlay": "on", "gate": "MEM"},
    "L-RENAME": {"family": "AB-LABEL-02", "cue": "none", "overlay": "renamed", "gate": "MEM"},
    "L-PRESENT": {"family": "AB-LABEL-02", "cue": "none", "overlay": "presented", "gate": "MEM"},
}

COMPARISON_EDGES: tuple[dict[str, str], ...] = (
    {"edge": "G-HI__G-LO", "family": "CF-14G", "left": "G-HI", "right": "G-LO", "unique_variable": "private_state_representation_fidelity"},
    {"edge": "R-CUE__R-OCC", "family": "CF-15R", "left": "R-CUE", "right": "R-OCC", "unique_variable": "A_acquires_ordinary_water_motion_trace"},
    {"edge": "QREQ-ON__QREQ-OFF", "family": "CF-14Q-request", "left": "QREQ-ON", "right": "QREQ-OFF", "unique_variable": "A_acquires_current_request_trace"},
    {"edge": "QCLU-ON__QCLU-OFF", "family": "CF-14Q-clue", "left": "QCLU-ON", "right": "QCLU-OFF", "unique_variable": "A_acquires_current_visible_difficulty_trace"},
    {"edge": "MREQ-VIS__MREQ-HID", "family": "CF-14M-request", "left": "MREQ-VIS", "right": "MREQ-HID", "unique_variable": "T0_source_identity_projection"},
    {"edge": "MCLU-VIS__MCLU-HID", "family": "CF-14M-clue", "left": "MCLU-VIS", "right": "MCLU-HID", "unique_variable": "T0_source_identity_projection"},
    {"edge": "P-ON__P-OFF", "family": "CF-14P", "left": "P-ON", "right": "P-OFF", "unique_variable": "retained_prospective_fragment_callable"},
    {"edge": "L-OFF__L-ON", "family": "AB-LABEL-02", "left": "L-OFF", "right": "L-ON", "unique_variable": "posthoc_label_overlay_enabled"},
    {"edge": "L-ON__L-RENAME", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-RENAME", "unique_variable": "posthoc_label_name"},
    {"edge": "L-ON__L-PRESENT", "family": "AB-LABEL-02", "left": "L-ON", "right": "L-PRESENT", "unique_variable": "posthoc_label_presentation"},
)


NEGATIVE_GATES = (
    "E4-FIRST-BATCH-WRITE",
    "E4-FIRST-BATCH-REUSE",
    "E4-PREVIEW-SEED",
    "E4-PREVIEW-THRESHOLD",
    "E4-PREVIEW-STOP",
    "E4-PREVIEW-ADMISSION",
    "E4-MEM-ONLY-FWD-INJECTION",
    "E4-OCCLUDED-REQUEST-LEAK",
    "E4-OCCLUDED-CLUE-LEAK",
    "E4-UNKNOWN-OTHER-BODY-READ",
    "E4-LOW-FIDELITY-DELETE",
    "E4-LABEL-CHANGES-TRAJECTORY",
    "E4-HIDDEN-QUEUE-CANDIDATE",
    "E4-HIDDEN-QUEUE-TRANSFER",
    "E4-UNSOURCED-OBJECT",
    "E4-UNSOURCED-POSITION",
    "E4-UNSOURCED-BODY",
    "E4-UNSOURCED-TIME",
)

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
) -> dict[str, float]:
    if R_MASTERS[tape_index] != master:
        raise ValueError("R master does not match frozen tape derivation")
    if physical_block not in PHYSICAL_BLOCK_CONFIGS:
        raise ValueError(f"unknown physical block: {physical_block}")
    return {
        purpose: event_keyed_float(
            BATCH_ID,
            "R",
            slot,
            tape_index,
            master,
            physical_block,
            purpose,
        )
        for purpose in R_RANDOM_PURPOSES
    }


def r_random_condition_certificates(
    slot: int,
    tape_index: int,
    master: int,
    physical_block: str,
) -> dict[str, dict[str, Any]]:
    if R_MASTERS[tape_index] != master:
        raise ValueError("R master does not match frozen tape derivation")
    if physical_block not in PHYSICAL_BLOCK_CONFIGS:
        raise ValueError(f"unknown physical block: {physical_block}")
    return {
        purpose: scalar_certificate(
            BATCH_ID,
            "R",
            slot,
            tape_index,
            master,
            physical_block,
            purpose,
        )
        for purpose in R_RANDOM_PURPOSES
    }


def named_random_conditions() -> dict[str, float]:
    """Return the complete frozen 1,024-scalar condition dictionary."""

    named: dict[str, float] = {}
    for slot, master in enumerate(F_MASTERS):
        for name, value in f_random_conditions(slot, master).items():
            named[f"F.slot_{slot:02d}.{name}"] = value
    for slot in range(F_SLOT_COUNT):
        for tape_index, master in enumerate(R_MASTERS):
            for block in PHYSICAL_BLOCKS:
                for name, value in r_random_conditions(slot, tape_index, master, block).items():
                    named[f"R.slot_{slot:02d}.tape_{tape_index:02d}.{block}.{name}"] = value
    if len(named) != 1024:
        raise AssertionError(f"frozen random scalar count drifted: {len(named)}")
    return named


def named_random_condition_certificates() -> dict[str, dict[str, Any]]:
    """Return exact certificates for the same complete 1,024 scalar names."""

    named: dict[str, dict[str, Any]] = {}
    for slot, master in enumerate(F_MASTERS):
        for name, certificate in f_random_condition_certificates(slot, master).items():
            named[f"F.slot_{slot:02d}.{name}"] = certificate
    for slot in range(F_SLOT_COUNT):
        for tape_index, master in enumerate(R_MASTERS):
            for block in PHYSICAL_BLOCKS:
                for name, certificate in r_random_condition_certificates(slot, tape_index, master, block).items():
                    named[f"R.slot_{slot:02d}.tape_{tape_index:02d}.{block}.{name}"] = certificate
    if len(named) != 1024:
        raise AssertionError(f"frozen random certificate count drifted: {len(named)}")
    return named


def eligibility_allows(gate: str, eligibility: str) -> bool:
    if gate == "FWD":
        return eligibility == "FWD"
    if gate == "MEM_ONLY":
        return eligibility == "MEM"
    if gate == "MEM":
        return eligibility in {"MEM", "FWD"}
    raise ValueError(f"unknown eligibility gate: {gate}")


EXPECTED_F_LOGS = F_SLOT_COUNT * len(F_ARMS)
EXPECTED_R_LOGS = F_SLOT_COUNT * R_TAPE_COUNT * len(PHYSICAL_BLOCKS) * len(R_ARMS)
EXPECTED_E4_LOGS = len(NEGATIVE_GATES)


def expected_log_entries() -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for slot in range(F_SLOT_COUNT):
        for arm in F_ARMS:
            run_id = f"F{slot:02d}-{arm}"
            entries.append({"run_id": run_id, "log_path": f"raw/DH-PILOT-02-F/{run_id}.json"})
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            for block in PHYSICAL_BLOCKS:
                for arm in R_ARMS:
                    run_id = f"F{slot:02d}-R{tape_index:02d}-{block}-{arm}"
                    entries.append({"run_id": run_id, "log_path": f"raw/DH-PILOT-02-R/{run_id}.json"})
    if len(entries) != EXPECTED_F_LOGS + EXPECTED_R_LOGS:
        raise AssertionError("expected-log matrix drift")
    return entries


def expected_comparison_entries() -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for slot in range(F_SLOT_COUNT):
        for tape_index in range(R_TAPE_COUNT):
            for block in PHYSICAL_BLOCKS:
                prefix = f"F{slot:02d}-R{tape_index:02d}-{block}"
                for edge in COMPARISON_EDGES:
                    entries.append(
                        {
                            "comparison_id": f"{prefix}-{edge['edge']}",
                            "slot": slot,
                            "tape_index": tape_index,
                            "physical_block": block,
                            "family": edge["family"],
                            "left": edge["left"],
                            "right": edge["right"],
                            "left_run_id": f"{prefix}-{edge['left']}",
                            "right_run_id": f"{prefix}-{edge['right']}",
                            "unique_variable": edge["unique_variable"],
                        }
                    )
    if len(entries) != F_SLOT_COUNT * R_TAPE_COUNT * len(PHYSICAL_BLOCKS) * len(COMPARISON_EDGES):
        raise AssertionError("expected-comparison matrix drift")
    return entries


def negative_log_entries() -> list[dict[str, str]]:
    return [
        {"run_id": run_id, "log_path": f"raw/E4-NEGATIVE-GATES/{run_id}.json"}
        for run_id in NEGATIVE_GATES
    ]
