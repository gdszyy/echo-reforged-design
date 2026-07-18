from __future__ import annotations

from mcsk_v0.contracts import FROZEN_COMPONENT_FRAGMENTS, deep_copy_json
from mcsk_v0.engine import run_formation


GENERATOR = {
    "formation": {"episode_threshold": 0.28, "prospective_threshold": 0.34},
    "candidate_boundary": {"numeric_result_evaluation": False},
    "component_history": {
        "fragments": deep_copy_json(FROZEN_COMPONENT_FRAGMENTS),
        "source_bound_T0_sequence_before_T0": False,
        "cross_actor_complete_sequence_before_T0": False,
    },
    "default_candidates": [],
}


def forced_conditions(*, episode: float = 0.0, prospective: float = 0.0) -> dict[str, float]:
    values: dict[str, float] = {}
    for tick in range(1, 5):
        values[f"tick_{tick}.encode_episode"] = episode
        values[f"tick_{tick}.form_prospective_fragment"] = prospective
    return values


def r_conditions(**overrides: float) -> dict[str, float]:
    values = {
        "attention.b_related": 0.1,
        "attention.maintenance": 0.6,
        "attention.care": 0.7,
        "late_dependent_interrupt": 0.9,
        "route_attempt_completion": 0.9,
        "object_release_completion": 0.9,
        "signal_reply_completion": 0.9,
    }
    values.update(overrides)
    return values


def f_pair():
    conditions = forced_conditions()
    visible = run_formation(
        run_id="F00-VIS",
        slot=0,
        seed=1,
        source_arm="VIS",
        conditions=conditions,
        generator_config=GENERATOR,
    )
    hidden = run_formation(
        run_id="F00-HID",
        slot=0,
        seed=1,
        source_arm="HID",
        conditions=conditions,
        generator_config=GENERATOR,
    )
    return visible, hidden
