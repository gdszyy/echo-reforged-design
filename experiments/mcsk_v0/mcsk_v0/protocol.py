"""Frozen run matrix and branch-stable random-condition derivation."""

from __future__ import annotations

import hashlib
from typing import Any


BATCH_ID = "DH-PILOT-01-v1"
# Fresh formal conditions.  The earlier 4101/9101 draft values were retired
# before preregistration after a runner-unit test exercised them in a temporary
# directory; no draft outcome is admissible as formal evidence.
F_SEEDS = tuple(range(7301, 7309))
R_TAPES = tuple(range(13301, 13304))
F_ARMS = ("VIS", "HID")

R_ARMS: dict[str, dict[str, Any]] = {
    "G-HI": {"family": "CF-14G", "fidelity": "high", "cue": "none", "gate": "MEM"},
    "G-LO": {"family": "CF-14G", "fidelity": "low", "cue": "none", "gate": "MEM"},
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
    "L-OFF": {"family": "AB-LABEL-01", "cue": "none", "overlay": "off", "gate": "MEM"},
    "L-ON": {"family": "AB-LABEL-01", "cue": "none", "overlay": "on", "gate": "MEM"},
    "L-RENAME": {"family": "AB-LABEL-01", "cue": "none", "overlay": "renamed", "gate": "MEM"},
    "L-PRESENT": {"family": "AB-LABEL-01", "cue": "none", "overlay": "presented", "gate": "MEM"},
}

NEGATIVE_GATES = (
    "E4-LOW-FIDELITY-DELETE",
    "E4-PRESSURE-RELEASE-AUTO-CANDIDATE",
    "E4-UNKNOWN-OTHER-BODY-READ",
    "E4-LABEL-CHANGES-TRAJECTORY",
    "E4-HIDDEN-QUEUE-CANDIDATE",
    "E4-HIDDEN-QUEUE-TRANSFER",
    "E4-UNSOURCED-INVENTORY",
    "E4-UNSOURCED-POSITION",
    "E4-UNSOURCED-BODY",
)


def event_keyed_float(*parts: Any) -> float:
    key = "|".join(str(part) for part in parts)
    raw = hashlib.sha256(key.encode("utf-8")).digest()[:8]
    return int.from_bytes(raw, "big") / float(1 << 64)


def f_random_conditions(slot: int, seed: int) -> dict[str, float]:
    conditions: dict[str, float] = {}
    for tick in range(1, 5):
        for purpose in ("encode_episode", "form_prospective_fragment"):
            name = f"tick_{tick}.{purpose}"
            conditions[name] = event_keyed_float(BATCH_ID, "F", slot, seed, tick, purpose)
    return conditions


def r_random_conditions(slot: int, tape: int) -> dict[str, float]:
    purposes = (
        "attention.b_related",
        "attention.maintenance",
        "attention.care",
        "late_dependent_interrupt",
        "route_attempt_completion",
        "object_release_completion",
        "signal_reply_completion",
    )
    return {
        purpose: event_keyed_float(BATCH_ID, "R", slot, tape, purpose)
        for purpose in purposes
    }


def expected_log_entries() -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for slot, seed in enumerate(F_SEEDS):
        for arm in F_ARMS:
            run_id = f"F{slot:02d}-{arm}"
            entries.append({"run_id": run_id, "log_path": f"raw/DH-PILOT-01-F/{run_id}.json"})
    for slot, _seed in enumerate(F_SEEDS):
        for tape_index, _tape in enumerate(R_TAPES):
            for arm in R_ARMS:
                run_id = f"F{slot:02d}-R{tape_index:02d}-{arm}"
                entries.append({"run_id": run_id, "log_path": f"raw/DH-PILOT-01-R/{run_id}.json"})
    return entries


def negative_log_entries() -> list[dict[str, str]]:
    return [
        {"run_id": run_id, "log_path": f"raw/E4-NEGATIVE-GATES/{run_id}.json"}
        for run_id in NEGATIVE_GATES
    ]
