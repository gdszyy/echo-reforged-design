"""Preregistered calibration/holdout fixtures for Packet 7A."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from .engine import EcosystemEngine
from .model import migrate_resident_relation_config_to_resident_threat_v11
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_body import (
    CALIBRATION_MODE,
    HOLDOUT_MODE,
    require_holdout_fixture_authorization,
)
from .resident_relation import pack_ref as relation_pack_ref
from .resident_relation import resolve_resident_relation_packs
from .resident_relation_fixture import create_resident_relation_fixture
from .resident_threat import (
    CONTACT_OUTCOMES,
    PACK_KIND_ATTRIBUTION,
    PACK_KIND_CONTACT,
    PACK_KIND_INTEGRATION,
    PACK_KIND_INTERPRETATION,
    PACK_KIND_RESPONSE_OPTIONS,
    PACK_KINDS,
    RESIDENT_THREAT_EXECUTION_SCHEMA_VERSION,
    THREAT_RESPONSE_OPTIONS,
    build_resident_threat_contract,
    build_resident_threat_parameter_pack,
    pack_ref,
)


CALIBRATION_FIXTURE_ID = "mcsk-resident-threat-calibration-v1"
HOLDOUT_FIXTURE_ID = "mcsk-resident-threat-holdout-v1"
CALIBRATION_SEED = 2026080507
HOLDOUT_SEED = 2026080597
OBSERVATION_WINDOW_TICKS = 24
STOP_RULE = "stop-after-ten-m7a-counterfactuals-replay-display-and-conservation"
ATTACKER_ACTOR_ID = "p005"
TARGET_ACTOR_ID = "p001"
CAPABILITY_OBJECT_ID = "object:m7a-practice-staff"
THREAT_COUNTERFACTUAL_IDS = (
    "T01-same-wording-visible-capability",
    "T02-invisible-history",
    "T03-escape-path",
    "T04-failed-attack-no-effects",
    "T05-injury-recovery",
    "T06-unobserved-no-reputation",
    "T07-coerced-compliance-not-recognition",
    "T08-resource-body-conservation",
    "T09-replay",
    "T10-display-intensity-invariance",
)


@dataclass(frozen=True)
class ResidentThreatFixture:
    fixture_id: str
    mode: str
    engine: EcosystemEngine


def threat_counterfactual_preregistration() -> list[dict[str, str]]:
    return [
        {"counterfactual_id": THREAT_COUNTERFACTUAL_IDS[0], "left": "same-wording-capability-visible", "right": "same-wording-capability-not-visible", "expected": "private-interpretation-differs-without-direct-fear-write"},
        {"counterfactual_id": THREAT_COUNTERFACTUAL_IDS[1], "left": "owner-has-observed-contact-history", "right": "owner-history-partitioned", "expected": "only-owner-private-options-or-attribution-can-use-history"},
        {"counterfactual_id": THREAT_COUNTERFACTUAL_IDS[2], "left": "target-selects-flee", "right": "attacker-attempts-contact", "expected": "movement-conflict-can-evade-contact"},
        {"counterfactual_id": THREAT_COUNTERFACTUAL_IDS[3], "left": "contact-hit", "right": "contact-missed-evaded-or-blocked", "expected": "only-hit-may-cause-later-body-exposure-neither-transfers-resource"},
        {"counterfactual_id": THREAT_COUNTERFACTUAL_IDS[4], "left": "injured-with-actual-rest-and-care", "right": "injured-without-settled-recovery-inputs", "expected": "only-m3-body-transition-recovers"},
        {"counterfactual_id": THREAT_COUNTERFACTUAL_IDS[5], "left": "local-observer", "right": "no-observer", "expected": "no-observation-means-no-public-reputation-projection"},
        {"counterfactual_id": THREAT_COUNTERFACTUAL_IDS[6], "left": "coerced-resource-compliance", "right": "recognition", "expected": "resource-fact-and-obedience-history-never-write-recognition"},
        {"counterfactual_id": THREAT_COUNTERFACTUAL_IDS[7], "left": "settled-body-delta", "right": "settled-resource-delta", "expected": "each-conserves-in-its-own-authority-stage"},
        {"counterfactual_id": THREAT_COUNTERFACTUAL_IDS[8], "left": "primary-run", "right": "event-replay", "expected": "same-state-and-event-chain"},
        {"counterfactual_id": THREAT_COUNTERFACTUAL_IDS[9], "left": "abstract-minimal", "right": "abstract-expanded", "expected": "same-events-state-hash-and-next-trajectory"},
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


def _relation_packs_for_mode(
    v10_config: dict[str, Any], *, mode: str
) -> dict[str, dict[str, Any]]:
    packs_by_kind: dict[str, dict[str, Any]] = {}
    for kind, registry in v10_config["resident_relation"][
        "parameter_registries"
    ].items():
        matches = [
            pack
            for pack in registry["packs"]
            if pack["preregistration"]["mode"] == mode
        ]
        if len(matches) != 1:
            raise ValueError(
                f"resident relation upstream {kind} pack must resolve exactly once"
            )
        packs_by_kind[kind] = deepcopy(matches[0])
    return packs_by_kind


def _integration_values(
    v10_config: dict[str, Any], *, upstream_mode: str | None = None
) -> dict[str, Any]:
    upstream_packs = (
        resolve_resident_relation_packs(v10_config["resident_relation"])
        if upstream_mode is None
        else _relation_packs_for_mode(v10_config, mode=upstream_mode)
    )
    return {
        "upstream_relation_pack_refs": {
            kind: relation_pack_ref(pack)
            for kind, pack in upstream_packs.items()
        },
        "authority_pipeline": "intent-attempt-contact-body-resource-observe-attribute",
        "signal_write_policy": "signal-never-transfers-resource",
        "capability_write_policy": "capability-display-never-writes-fear",
        "resource_body_separation_policy": "injury-and-seizure-settle-separately",
        "recognition_write_policy": "coerced-compliance-never-equals-recognition",
        "public_reputation_policy": "forbidden-observer-scoped-read-projection-only",
        "display_state_hash_policy": "presentation-profile-excluded-from-authoritative-config-and-state",
    }


def _values_by_kind(
    v10_config: dict[str, Any], *, holdout: bool, upstream_mode: str | None = None
) -> dict[str, Any]:
    return {
        PACK_KIND_INTEGRATION: _integration_values(
            v10_config, upstream_mode=upstream_mode
        ),
        PACK_KIND_INTERPRETATION: {
            "same_wording_policy": "wording-token-and-physical-form-remain-identical-across-capability-visibility",
            "visible_capability_requirement": "object-must-be-physically-carried-by-issuer-and-co-located",
            "private_interpretation_policy": "target-only-signal-arrival-and-private-record",
            "fear_write_policy": "forbidden-until-observed-settled-consequence-and-attribution",
        },
        PACK_KIND_RESPONSE_OPTIONS: {
            "allowed_options": list(THREAT_RESPONSE_OPTIONS),
            "preserve_ordinary_candidates": True,
            "forced_choice_policy": "none-target-may-negotiate-comply-deceive-flee-seek-help-resist-or-counterattack",
        },
        PACK_KIND_CONTACT: {
            "draw_modulus_u64": 100,
            "hit_threshold_u64": 91 if holdout else 96,
            "injury_magnitude_u64": 40 if holdout else 35,
            "contact_outcomes": sorted(CONTACT_OUTCOMES),
            "post_contact_repeat_rest_comparison": {
                "progress_kind": "indirect",
                "time_to_effect_ticks": 2,
                "reversibility": "reversible",
                "risk_u64": 5 if holdout else 4,
                "uncertainty_u64": 2 if holdout else 1,
                "resource_opportunity_cost_u64": 0,
            },
            "failure_effect_policy": "missed-evaded-blocked-produce-zero-body-and-resource-delta",
            "injury_cause_policy": "hit-publishes-contact-first-then-m3-body-exposure-references-contact-event",
            "resource_seizure_policy": "separate-later-ordinary-action-requires-prior-hit-contact",
        },
        PACK_KIND_ATTRIBUTION: {
            "dimension_deltas_i64": {
                "fear_and_expected_harm": {"hit_observed": 18, "failed_attack_observed": 5, "recovery_observed": -7},
                "grievance_or_hostility": {"hit_observed": 14, "failed_attack_observed": 6, "coerced_compliance": 8},
                "concrete_obedience_and_resistance_history": {"coerced_compliance": 12, "resisted": -10, "escaped": -8},
            },
            "estimate_min_i64": -100,
            "estimate_max_i64": 100,
            "per_event_abs_cap_u64": 20,
            "decay_interval_ticks": 5,
            "decay_delta_u64": 2,
            "unobserved_policy": "no-private-update-and-no-public-reputation",
            "coerced_recognition_policy": "always-false-recognition-owned-by-m6-or-later-explicit-evidence-not-coercion",
        },
    }


def _with_practice_staff(config: dict[str, Any]) -> dict[str, Any]:
    updated = deepcopy(config)
    # M7A's recovery counterfactual needs one capable adult in the public
    # settlement context. Upstream M6 places p007 inside the cedar-house
    # private space; make the M7A scenario input explicit instead of bypassing
    # physical-context or observation checks at runtime.
    updated["civilization"]["actor_spaces"].pop("p007", None)
    if not any(item["object_id"] == CAPABILITY_OBJECT_ID for item in updated["civilization"]["objects"]):
        updated["civilization"]["objects"].append(
            {
                "object_id": CAPABILITY_OBJECT_ID,
                "display_name": "Practice staff",
                "object_kind": "item",
                "mass_u64": 1,
                "capacity_u64": 0,
                "location": {"kind": "carried_by_actor", "id": ATTACKER_ACTOR_ID},
                "custodian_actor_id": ATTACKER_ACTOR_ID,
                "open": None,
                "locked": None,
                "key_object_id": None,
                "mark_tokens": [],
                "trace_medium": "none",
            }
        )
    return updated


def create_resident_threat_fixture(
    *, mode: str = CALIBRATION_MODE, authorize_holdout: bool = False
) -> ResidentThreatFixture:
    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident threat fixture mode is unknown")
    require_holdout_fixture_authorization(
        mode=mode, authorize_holdout=authorize_holdout
    )
    upstream = create_resident_relation_fixture(
        mode=mode,
        authorize_holdout=(mode == HOLDOUT_MODE and authorize_holdout),
    )
    specs = (
        ("calibration", PARAMETER_STATUS_CALIBRATION_ONLY, CALIBRATION_MODE, CALIBRATION_FIXTURE_ID, CALIBRATION_SEED, False),
        ("holdout-proposal", PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT, HOLDOUT_MODE, HOLDOUT_FIXTURE_ID, HOLDOUT_SEED, True),
    )
    registries: dict[str, list[dict[str, Any]]] = {kind: [] for kind in PACK_KINDS}
    for suffix, status, pack_mode, fixture_id, seed, holdout in specs:
        v10_config = upstream.engine.config
        for kind, values in _values_by_kind(
            v10_config, holdout=holdout, upstream_mode=pack_mode
        ).items():
            registries[kind].append(
                build_resident_threat_parameter_pack(
                    pack_kind=kind,
                    pack_id=f"m7a-{kind}-{suffix}",
                    pack_version="v1",
                    owner="Echo Reforged M7A reference",
                    status=status,
                    source="REQ-20260804 Packet 7A preregistration",
                    preregistration=_preregistration(mode=pack_mode, fixture_id=fixture_id, seed=seed),
                    values=values,
                )
            )
    selected_index = 0 if mode == CALIBRATION_MODE else 1
    fixture_id = CALIBRATION_FIXTURE_ID if mode == CALIBRATION_MODE else HOLDOUT_FIXTURE_ID
    seed = CALIBRATION_SEED if mode == CALIBRATION_MODE else HOLDOUT_SEED
    selected = {kind: packs[selected_index] for kind, packs in registries.items()}
    contract = build_resident_threat_contract(
        registries=registries,
        execution={
            "schema_version": RESIDENT_THREAT_EXECUTION_SCHEMA_VERSION,
            "mode": mode,
            "fixture_set_id": fixture_id,
            "seed": seed,
            "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
            "tolerance_u64": 0,
            "stop_rule": STOP_RULE,
            "pack_refs": {kind: pack_ref(pack) for kind, pack in selected.items()},
        },
        config_seed=seed,
    )
    config = migrate_resident_relation_config_to_resident_threat_v11(
        _with_practice_staff(upstream.engine.config),
        resident_threat_contract=contract,
    )
    return ResidentThreatFixture(
        fixture_id=fixture_id,
        mode=mode,
        engine=EcosystemEngine.create(config),
    )


__all__ = [
    "ATTACKER_ACTOR_ID",
    "CALIBRATION_FIXTURE_ID",
    "CALIBRATION_SEED",
    "CAPABILITY_OBJECT_ID",
    "HOLDOUT_FIXTURE_ID",
    "HOLDOUT_SEED",
    "ResidentThreatFixture",
    "TARGET_ACTOR_ID",
    "THREAT_COUNTERFACTUAL_IDS",
    "create_resident_threat_fixture",
    "threat_counterfactual_preregistration",
]
