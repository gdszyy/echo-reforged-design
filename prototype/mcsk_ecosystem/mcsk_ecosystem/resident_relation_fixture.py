"""Preregistered calibration/holdout fixtures for Packet 6 relations and care."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from .engine import EcosystemEngine
from .model import migrate_resident_learning_config_to_resident_relation_v10
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_body import (
    CALIBRATION_MODE,
    HOLDOUT_MODE,
    require_holdout_fixture_authorization,
)
from .resident_learning import pack_ref as learning_pack_ref
from .resident_learning import resolve_resident_learning_packs
from .resident_learning_fixture import create_resident_learning_fixture
from .resident_relation import (
    ACTIVE_RELATION_DIMENSIONS,
    PACK_KIND_CARE_ACTION_COST,
    PACK_KIND_EVIDENCE_UPDATE,
    PACK_KIND_INTEGRATION,
    PACK_KIND_LIFECYCLE_HYSTERESIS,
    PACK_KINDS,
    RESERVED_RELATION_DIMENSIONS,
    RESIDENT_RELATION_EXECUTION_SCHEMA_VERSION,
    SOURCE_STAGES,
    TRUST_DOMAINS,
    build_resident_relation_contract,
    build_resident_relation_parameter_pack,
    pack_ref,
)


CALIBRATION_FIXTURE_ID = "mcsk-resident-relation-calibration-v1"
HOLDOUT_FIXTURE_ID = "mcsk-resident-relation-holdout-v1"
CALIBRATION_SEED = 2026080505
HOLDOUT_SEED = 2026080595
OBSERVATION_WINDOW_TICKS = 20
STOP_RULE = "stop-after-six-relation-care-counterfactuals-replay-and-read-contract-draft"
RELATION_COUNTERFACTUAL_IDS = (
    "R01-injured-care-observed-vs-unobserved",
    "R02-opposite-domain-trust",
    "R03-care-opportunity-cost-and-risk",
    "R04-failed-rescue",
    "R05-misattribution-and-correction",
    "R06-decay-hysteresis-and-repair",
)


@dataclass(frozen=True)
class ResidentRelationFixture:
    fixture_id: str
    mode: str
    engine: EcosystemEngine


def relation_counterfactual_preregistration() -> list[dict[str, Any]]:
    """Return the frozen six-class Packet 6 counterfactual matrix."""

    return [
        {
            "counterfactual_id": RELATION_COUNTERFACTUAL_IDS[0],
            "left": "provider-has-explicit-injured-target-and-relation-lineage",
            "right": "provider-has-no-directed-relation-source",
            "expected": "only-left-generates-the-target-specific-care-candidate",
        },
        {
            "counterfactual_id": RELATION_COUNTERFACTUAL_IDS[1],
            "left": "care-willingness-success",
            "right": "route-information-failure",
            "expected": "same-directed-edge-has-opposite-domain-estimates",
        },
        {
            "counterfactual_id": RELATION_COUNTERFACTUAL_IDS[2],
            "left": "costed-care-selected",
            "right": "ordinary-self-action-preserved-unselected",
            "expected": "one-main-action-one-supply-fatigue-and-risk-are-explicit",
        },
        {
            "counterfactual_id": RELATION_COUNTERFACTUAL_IDS[3],
            "left": "registered-risk-draw-below-threshold",
            "right": "registered-risk-draw-at-or-above-threshold",
            "expected": "failed-rescue-consumes-supply-and-harms-provider-without-target-recovery",
        },
        {
            "counterfactual_id": RELATION_COUNTERFACTUAL_IDS[4],
            "left": "believed-target-receives-private-attribution",
            "right": "settled-actor-remains-world-fact",
            "expected": "correction-revises-believed-edge-with-source-lineage-no-retroactive-world-rewrite",
        },
        {
            "counterfactual_id": RELATION_COUNTERFACTUAL_IDS[5],
            "left": "weak-or-nonindependent-counterevidence",
            "right": "strong-independent-repair-evidence",
            "expected": "decay-tends-to-zero-and-hysteresis-yields-only-to-registered-repair",
        },
    ]


def _preregistration(*, mode: str, fixture_id: str, seed: int) -> dict[str, Any]:
    return {
        "mode": mode,
        "fixture_set_id": fixture_id,
        "seeds": [seed],
        "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
        "tolerance_u64": 0,
        "stop_rule": STOP_RULE,
    }


def _learning_packs_for_mode(
    v9_config: dict[str, Any], *, mode: str
) -> dict[str, dict[str, Any]]:
    packs_by_kind: dict[str, dict[str, Any]] = {}
    for kind, registry in v9_config["resident_learning"][
        "parameter_registries"
    ].items():
        matches = [
            pack
            for pack in registry["packs"]
            if pack["preregistration"]["mode"] == mode
        ]
        if len(matches) != 1:
            raise ValueError(
                f"resident learning upstream {kind} pack must resolve exactly once"
            )
        packs_by_kind[kind] = deepcopy(matches[0])
    return packs_by_kind


def _integration_values(
    v9_config: dict[str, Any], *, upstream_mode: str | None = None
) -> dict[str, Any]:
    upstream_packs = (
        resolve_resident_learning_packs(v9_config["resident_learning"])
        if upstream_mode is None
        else _learning_packs_for_mode(v9_config, mode=upstream_mode)
    )
    return {
        "upstream_learning_pack_refs": {
            kind: learning_pack_ref(pack)
            for kind, pack in upstream_packs.items()
        },
        "legacy_relation_migration": "disabled",
        "frozen_agency_policy": "m4a-feasibility-and-settlement-remain-authoritative",
        "frozen_learning_policy": "m5-rules-remain-actor-private-input-only",
        "frozen_body_resource_policy": "settled-world-facts-only",
        "reserved_dimension_write_policy": "forbidden-fail-closed",
        "reputation_state_policy": "forbidden-read-projection-only",
    }


def _evidence_update_values() -> dict[str, Any]:
    return {
        "writable_dimensions": sorted(ACTIVE_RELATION_DIMENSIONS),
        "reserved_dimensions": sorted(RESERVED_RELATION_DIMENSIONS),
        "trust_domains": sorted(TRUST_DOMAINS),
        "source_stages": sorted(SOURCE_STAGES),
        "root_independence_policy": "distinct-root-evidence-only",
        "unobserved_policy": "no-private-update-and-no-public-reputation",
        "attribution_policy": "owner-believed-version-never-settled-intent",
        "update_deltas_i64": {
            "closeness": {"care_received": 12, "care_refused": -8, "repair": 6},
            "trust_by_domain": {"success": 16, "failure": -14, "correction": -10},
            "dependency_by_resource_or_capability": {
                "support_received": 10,
                "support_unavailable": -4,
            },
            "recognition_by_context": {"observed_response": 8, "misattributed": -8},
            "reciprocity_history": {"help_received": 1, "help_given": 1},
        },
        "estimate_min_i64": -100,
        "estimate_max_i64": 100,
        "per_event_abs_cap_u64": 20,
    }


def _lifecycle_values() -> dict[str, Any]:
    return {
        "decay_interval_ticks": 4,
        "decay_delta_u64": 2,
        "decay_toward": "zero",
        "anchor_threshold_abs_u64": 40,
        "weak_counterevidence_abs_max_u64": 6,
        "weak_counterevidence_applied_abs_u64": 2,
        "strong_counterevidence_abs_min_u64": 12,
        "repair_independent_root_count_u64": 2,
        "source_capacity_u64": 64,
        "edge_capacity_u64": 24,
        "history_policy": "append-only",
        "online_tuning_policy": "forbidden-no-story-recognizer-or-acceptance-feedback",
    }


def _care_values() -> dict[str, Any]:
    return {
        "time_cost_ticks": 1,
        "basic_care_supply_u64": 1,
        "minimum_provider_action_u64": 1,
        "minimum_provider_labor_u64": 1,
        "provider_fatigue_u64": 3,
        "rescue_risk_modulus_u64": 100,
        "rescue_risk_threshold_u64": 20,
        "rescue_risk_injury_u64": 5,
        "rescue_risk_pain_u64": 8,
        "failed_attempt_consumes_supply": True,
        "require_same_location": True,
        "require_alive": True,
        "require_prior_rest": True,
        "require_target_injury": True,
        "request_visibility_policy": "local-observers-only",
        "opportunity_cost_policy": "one-main-action-no-second-role",
        "allowed_operations": [
            "request_care",
            "provide_basic_care",
            "transfer_resource",
            "approach_actor",
            "avoid_actor",
        ],
    }


def create_resident_relation_fixture(
    *, mode: str = CALIBRATION_MODE, authorize_holdout: bool = False
) -> ResidentRelationFixture:
    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident relation fixture mode is unknown")
    require_holdout_fixture_authorization(
        mode=mode, authorize_holdout=authorize_holdout
    )
    upstream = create_resident_learning_fixture(
        mode=mode,
        authorize_holdout=(mode == HOLDOUT_MODE and authorize_holdout),
    )
    pack_specs = (
        (
            "calibration",
            PARAMETER_STATUS_CALIBRATION_ONLY,
            CALIBRATION_MODE,
            CALIBRATION_FIXTURE_ID,
            CALIBRATION_SEED,
        ),
        (
            "holdout-proposal",
            PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
            HOLDOUT_MODE,
            HOLDOUT_FIXTURE_ID,
            HOLDOUT_SEED,
        ),
    )
    registries: dict[str, list[dict[str, Any]]] = {kind: [] for kind in PACK_KINDS}
    for suffix, status, pack_mode, fixture_id, seed in pack_specs:
        v9_config = upstream.engine.config
        values_by_kind = {
            PACK_KIND_INTEGRATION: _integration_values(
                v9_config, upstream_mode=pack_mode
            ),
            PACK_KIND_EVIDENCE_UPDATE: _evidence_update_values(),
            PACK_KIND_LIFECYCLE_HYSTERESIS: _lifecycle_values(),
            PACK_KIND_CARE_ACTION_COST: _care_values(),
        }
        for kind, values in values_by_kind.items():
            registries[kind].append(
                build_resident_relation_parameter_pack(
                    pack_kind=kind,
                    pack_id=f"m6-{kind}-{suffix}",
                    pack_version="v1",
                    owner="Echo Reforged M6 reference",
                    status=status,
                    source="REQ-20260804 Packet 6 preregistration",
                    preregistration=_preregistration(
                        mode=pack_mode, fixture_id=fixture_id, seed=seed
                    ),
                    values=values,
                )
            )
    selected_index = 0 if mode == CALIBRATION_MODE else 1
    fixture_id = CALIBRATION_FIXTURE_ID if mode == CALIBRATION_MODE else HOLDOUT_FIXTURE_ID
    seed = CALIBRATION_SEED if mode == CALIBRATION_MODE else HOLDOUT_SEED
    selected = {kind: packs[selected_index] for kind, packs in registries.items()}
    execution = {
        "schema_version": RESIDENT_RELATION_EXECUTION_SCHEMA_VERSION,
        "mode": mode,
        "fixture_set_id": fixture_id,
        "seed": seed,
        "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
        "tolerance_u64": 0,
        "stop_rule": STOP_RULE,
        "pack_refs": {kind: pack_ref(pack) for kind, pack in selected.items()},
    }
    contract = build_resident_relation_contract(
        registries=registries,
        execution=execution,
        config_seed=seed,
    )
    config = migrate_resident_learning_config_to_resident_relation_v10(
        deepcopy(upstream.engine.config),
        resident_relation_contract=contract,
    )
    return ResidentRelationFixture(
        fixture_id=fixture_id,
        mode=mode,
        engine=EcosystemEngine.create(config),
    )


__all__ = [
    "CALIBRATION_FIXTURE_ID",
    "CALIBRATION_SEED",
    "HOLDOUT_FIXTURE_ID",
    "HOLDOUT_SEED",
    "OBSERVATION_WINDOW_TICKS",
    "RELATION_COUNTERFACTUAL_IDS",
    "ResidentRelationFixture",
    "create_resident_relation_fixture",
    "relation_counterfactual_preregistration",
]
