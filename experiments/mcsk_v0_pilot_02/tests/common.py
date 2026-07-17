from __future__ import annotations

from typing import Any

from mcsk_v0_pilot_02.contracts import FROZEN_COMPONENT_FRAGMENTS, deep_copy_json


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


def f_conditions(*, episode: float = 0.99, prospective: float = 0.99) -> dict[str, float]:
    values: dict[str, float] = {}
    for tick in range(1, 5):
        values[f"tick_{tick}.encode_episode"] = episode
        values[f"tick_{tick}.form_prospective_fragment"] = prospective
    return values


def r_conditions(**overrides: float) -> dict[str, float]:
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
