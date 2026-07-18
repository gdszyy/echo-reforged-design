"""Audit-only recognizer and renderer, isolated from the simulation engine."""

from __future__ import annotations

from typing import Any, Mapping

from .contracts import assert_meta_layer_no_trajectory_change, deep_copy_json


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


def _raw_projection(log: Mapping[str, Any]) -> dict[str, Any]:
    return {field: deep_copy_json(log.get(field)) for field in RAW_TRAJECTORY_FIELDS}


def build_posthoc_overlay(mode: str, frozen_log: Mapping[str, Any]) -> dict[str, Any]:
    before = _raw_projection(frozen_log)
    if mode == "off":
        overlay = {"recognizer_enabled": False, "renderer_enabled": False, "labels": []}
    else:
        candidate_count = sum(
            1
            for item in frozen_log.get("candidates", [])
            if item.get("category") == "b_related"
        )
        if mode == "renamed":
            labels = ["posthoc-pattern-alpha"] if candidate_count else []
            overlay = {
                "recognizer_enabled": True,
                "renderer_enabled": False,
                "name_map": "neutral",
                "labels": labels,
            }
        else:
            labels = ["感激/报恩/品行（仅后置审计称谓）"] if candidate_count else []
            overlay = {
                "recognizer_enabled": True,
                "renderer_enabled": mode == "presented",
                "name_map": "canonical_audit_only",
                "labels": labels,
            }
    assert_meta_layer_no_trajectory_change(before, _raw_projection(frozen_log))
    return overlay
