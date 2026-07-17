from __future__ import annotations

import sys

sys.dont_write_bytecode = True

from typing import Any

from mcsk_v0_pilot_03.contracts import FROZEN_COMPONENT_FRAGMENTS, deep_copy_json
from mcsk_v0_pilot_03.engine import run_confirmation, run_formation
from mcsk_v0_pilot_03.protocol import R_ARMS


GENERATOR: dict[str, Any] = {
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
    "component_history": {
        "fragments": deep_copy_json(FROZEN_COMPONENT_FRAGMENTS),
        "source_bound_T0_sequence_before_T0": False,
        "cross_actor_complete_sequence_before_T0": False,
    },
    "default_candidates": [],
}


def formation_conditions(*, episode: float = 0.0, prospective: float = 0.0) -> dict[str, float]:
    return {
        f"tick_{tick}.{purpose}": episode if purpose == "encode_episode" else prospective
        for tick in range(1, 5)
        for purpose in ("encode_episode", "form_prospective_fragment")
    }


def confirmation_conditions(**overrides: float) -> dict[str, float]:
    values = {
        "attention.b_related": 0.10,
        "attention.maintenance": 0.60,
        "attention.care": 0.70,
        "late_dependent_interrupt": 0.90,
        "route_attempt_completion": 0.90,
        "object_release_completion": 0.90,
        "signal_reply_completion": 0.90,
    }
    values.update(overrides)
    return values


def synthetic_f_pair() -> tuple[dict[str, Any], dict[str, Any]]:
    """Use deliberately non-formal identities and deterministic synthetic draws."""

    conditions = formation_conditions()
    visible = run_formation(
        run_id="SYNTHETIC-P03-VIS",
        slot=9001,
        seed=0x1234,
        source_arm="VIS",
        conditions=conditions,
        generator_config=GENERATOR,
    )
    hidden = run_formation(
        run_id="SYNTHETIC-P03-HID",
        slot=9001,
        seed=0x1234,
        source_arm="HID",
        conditions=conditions,
        generator_config=GENERATOR,
    )
    return visible, hidden


def synthetic_r(
    arm: str,
    visible: dict[str, Any],
    hidden: dict[str, Any],
    *,
    physical: str,
    competition: str,
    **draws: float,
) -> dict[str, Any]:
    return run_confirmation(
        run_id=f"SYNTHETIC-P03-{physical}-{competition}-{arm}",
        slot=9001,
        tape=0x5678,
        tape_index=9002,
        physical_block=physical,
        competition_block=competition,
        arm=arm,
        arm_config=R_ARMS[arm],
        visible_f_log=visible,
        hidden_f_log=hidden,
        conditions=confirmation_conditions(**draws),
        generator_config=GENERATOR,
    )
