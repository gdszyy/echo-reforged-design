"""Preregistered calibration/holdout fixtures for Packet 5 learning."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from .engine import EcosystemEngine
from .model import migrate_resident_adult_config_to_resident_learning_v9
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_adult import pack_ref as adult_pack_ref
from .resident_adult import resolve_resident_adult_packs
from .resident_adult_fixture import create_resident_adult_fixture
from .resident_body import (
    CALIBRATION_MODE,
    HOLDOUT_MODE,
    require_holdout_fixture_authorization,
)
from .resident_learning import (
    EPISTEMIC_NATURALISTIC_RULE,
    EPISTEMIC_SYMBOLIC_BELIEF,
    PACK_KIND_INTEGRATION,
    PACK_KIND_MEMORY_LIFECYCLE,
    PACK_KIND_SOURCE_LINEAGE,
    PACK_KIND_UPDATE_REVISION,
    PACK_KINDS,
    RESIDENT_LEARNING_EXECUTION_SCHEMA_VERSION,
    SOURCE_DIRECT_OUTCOME,
    SOURCE_EXPRESSION_OR_RECORD,
    SOURCE_M4B_INITIAL_SEED,
    SOURCE_OBSERVED_DEMONSTRATION,
    build_resident_learning_contract,
    build_resident_learning_parameter_pack,
    pack_ref,
)


CALIBRATION_FIXTURE_ID = "mcsk-resident-learning-calibration-v1"
HOLDOUT_FIXTURE_ID = "mcsk-resident-learning-holdout-v1"
CALIBRATION_SEED = 2026080504
HOLDOUT_SEED = 2026080594
OBSERVATION_WINDOW_TICKS = 16
STOP_RULE = "stop-after-rule-contribution-no-omniscience-and-no-social-relations"


@dataclass(frozen=True)
class ResidentLearningFixture:
    fixture_id: str
    mode: str
    engine: EcosystemEngine


def _preregistration(*, mode: str, fixture_id: str, seed: int) -> dict[str, Any]:
    return {
        "mode": mode,
        "fixture_set_id": fixture_id,
        "seeds": [seed],
        "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
        "tolerance_u64": 0,
        "stop_rule": STOP_RULE,
    }


def _record_template(
    *,
    template_id: str,
    semantic_slot: str,
    epistemic_kind: str,
    content: str,
) -> dict[str, Any]:
    return {
        "template_id": template_id,
        "semantic_slot": semantic_slot,
        "epistemic_kind": epistemic_kind,
        "content": content,
        "domains": ["thermal"],
        "physical_spec_template": {
            "operation": "consume_resource",
            "resource": "water",
            "source_account_id": "acct:$actor",
            "destination_account_id": "sink:consumed",
            "amount": 1,
            "target_actor_id": "$actor",
            "operation_domain": "water_consumption",
        },
        "expected_observables": ["owned-water-transfer-settles"],
        "expected_failures": ["owned-water-unavailable-or-unreachable"],
        "requirements": {
            "capabilities": ["operation:consume_resource"],
            "affordances": ["owned-water"],
        },
        "cost_risk_delay": {
            "effort_u64": 1,
            "risk_u64": 1,
            "delay_ticks": 1,
        },
    }


def _adult_packs_for_mode(
    v8_config: dict[str, Any], *, mode: str
) -> dict[str, dict[str, Any]]:
    packs_by_kind: dict[str, dict[str, Any]] = {}
    for kind, registry in v8_config["resident_adult"][
        "parameter_registries"
    ].items():
        matches = [
            pack
            for pack in registry["packs"]
            if pack["preregistration"]["mode"] == mode
        ]
        if len(matches) != 1:
            raise ValueError(
                f"resident adult upstream {kind} pack must resolve exactly once"
            )
        packs_by_kind[kind] = deepcopy(matches[0])
    return packs_by_kind


def _integration_values(
    v8_config: dict[str, Any], *, upstream_mode: str | None = None
) -> dict[str, Any]:
    upstream_packs = (
        resolve_resident_adult_packs(v8_config["resident_adult"])
        if upstream_mode is None
        else _adult_packs_for_mode(v8_config, mode=upstream_mode)
    )
    return {
        "upstream_adult_pack_refs": {
            kind: adult_pack_ref(pack)
            for kind, pack in upstream_packs.items()
        },
        "m4b_import_policy": "explicit-per-rule-private-import-event",
        "legacy_source_memory_migration": "disabled-explicit-adapter-required",
        "legacy_practice_migration": "disabled-explicit-adapter-required",
        "projection_semantics": "active-applicable-retrieved-rule-to-frozen-m4a-knowledge-only",
        "capability_affordance_policy": "existing-m4a-feasibility-remains-authoritative",
        "supernatural_world_effect_policy": "forbidden-private-belief-has-physical-plan-only",
    }


def _source_values() -> dict[str, Any]:
    common_alternative = _record_template(
        template_id="common-root-food-alternative",
        semantic_slot="common-root-rest-copy",
        epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
        content="an independent alternative mark recommends eating during bodily strain",
    )
    common_alternative["physical_spec_template"].update(
        {
            "resource": "food",
            "operation_domain": "food_consumption",
        }
    )
    common_alternative["expected_observables"] = ["owned-food-transfer-settles"]
    common_alternative["expected_failures"] = [
        "owned-food-unavailable-or-unreachable"
    ]
    common_alternative["requirements"]["affordances"] = ["owned-food"]
    return {
        "source_stages": [
            SOURCE_DIRECT_OUTCOME,
            SOURCE_OBSERVED_DEMONSTRATION,
            SOURCE_EXPRESSION_OR_RECORD,
            SOURCE_M4B_INITIAL_SEED,
        ],
        "root_independence_policy": "distinct-root-evidence-only",
        "retelling_policy": "shared-root-does-not-count-as-independent-confirmation",
        "unobserved_policy": "no-private-update",
        "visible_demonstration_policy": "same-physical-context-world-facts-only-no-private-intent",
        "record_token_prefixes": {
            "template": "learning-template|",
            "root_source": "root-source|",
            "epistemic_kind": "epistemic-kind|",
        },
        "record_templates": [
            _record_template(
                template_id="natural-rest-evidence",
                semantic_slot="thermal-rest-explanation",
                epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
                content="drinking while cold can preserve bodily capacity",
            ),
            _record_template(
                template_id="symbolic-rest-belief",
                semantic_slot="thermal-rest-explanation",
                epistemic_kind=EPISTEMIC_SYMBOLIC_BELIEF,
                content="the unseen river-spirit favors drinking during cold strain",
            ),
            _record_template(
                template_id="common-root-rest-copy",
                semantic_slot="common-root-rest-copy",
                epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
                content="copied marks recommend drinking during bodily strain",
            ),
            common_alternative,
        ],
    }


def _memory_values() -> dict[str, Any]:
    return {
        "rule_capacity_u64": 24,
        "source_capacity_u64": 64,
        "retrieval_limit_u64": 8,
        "minimum_recall_confidence_u64": 20,
        "decay_interval_ticks": 3,
        "decay_delta_u64": 15,
        "forget_below_confidence_u64": 11,
        "import_grace_ticks": 6,
        "history_policy": "append-only-never-physical-delete",
        "terminal_policy": "superseded-and-forgotten-never-reactivate",
        "formation_stop_policy": "stop-at-rule-capacity",
        "retrieval_stop_policy": "stop-after-ranked-retrieval-limit",
    }


def _update_values() -> dict[str, Any]:
    return {
        "confidence_scale_u64": 100,
        "initial_confidence_by_stage": {
            SOURCE_DIRECT_OUTCOME: 60,
            SOURCE_OBSERVED_DEMONSTRATION: 50,
            SOURCE_EXPRESSION_OR_RECORD: 30,
            SOURCE_M4B_INITIAL_SEED: 60,
        },
        "success_delta_u64": 15,
        "failure_delta_u64": 25,
        "independent_source_bonus_u64": 5,
        "common_source_delta_u64": 0,
        "suppression_below_confidence_u64": 20,
        "supersede_below_confidence_u64": 35,
        "failure_branch_order": [
            "interpretation_retained",
            "context_narrowed",
            "confidence_lowered",
            "exit_suppressed",
            "alternative_superseded",
        ],
        "online_tuning_policy": "forbidden-no-story-k3-recognizer-or-acceptance-feedback",
    }


def _learning_record(
    object_id: str,
    display_name: str,
    *,
    location_id: str,
    template_id: str,
    root_source_id: str,
    epistemic_kind: str | None,
) -> dict[str, Any]:
    tokens = [
        f"learning-template|{template_id}",
        f"root-source|{root_source_id}",
    ]
    if epistemic_kind is not None:
        tokens.append(f"epistemic-kind|{epistemic_kind}")
    return {
        "object_id": object_id,
        "display_name": display_name,
        "object_kind": "record",
        "mass_u64": 0,
        "capacity_u64": 0,
        "location": {"kind": "at_location", "id": location_id},
        "custodian_actor_id": None,
        "open": None,
        "locked": None,
        "key_object_id": None,
        "mark_tokens": tokens,
        "trace_medium": "record",
    }


def _add_preregistered_records(config: dict[str, Any]) -> None:
    config["civilization"]["objects"].extend(
        [
            _learning_record(
                "object:m5-natural-rest-record",
                "plain rest observation record",
                location_id="mine",
                template_id="natural-rest-evidence",
                root_source_id="m5-root:natural-rest",
                epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
            ),
            _learning_record(
                "object:m5-common-food-alternative",
                "independent alternative food note",
                location_id="settlement",
                template_id="common-root-food-alternative",
                root_source_id="m5-root:independent-food-alternative",
                epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
            ),
            _learning_record(
                "object:m5-symbolic-rest-record",
                "river-spirit rest saying",
                location_id="outpost",
                template_id="symbolic-rest-belief",
                root_source_id="m5-root:symbolic-rest",
                epistemic_kind=EPISTEMIC_SYMBOLIC_BELIEF,
            ),
            _learning_record(
                "object:m5-common-rest-original",
                "first copied rest note",
                location_id="settlement",
                template_id="common-root-rest-copy",
                root_source_id="m5-root:shared-copy",
                epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
            ),
            _learning_record(
                "object:m5-common-rest-retelling",
                "second copied rest note",
                location_id="settlement",
                template_id="common-root-rest-copy",
                root_source_id="m5-root:shared-copy",
                epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
            ),
            _learning_record(
                "object:m5-unsigned-symbolic-marks",
                "unattributed decorative marks",
                location_id="field",
                template_id="symbolic-rest-belief",
                root_source_id="m5-root:unsigned-marks",
                epistemic_kind=None,
            ),
        ]
    )


def create_resident_learning_fixture(
    *, mode: str = CALIBRATION_MODE, authorize_holdout: bool = False
) -> ResidentLearningFixture:
    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident learning fixture mode is unknown")
    require_holdout_fixture_authorization(
        mode=mode, authorize_holdout=authorize_holdout
    )
    upstream = create_resident_adult_fixture(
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
    registries: dict[str, list[dict[str, Any]]] = {
        kind: [] for kind in PACK_KINDS
    }
    for suffix, status, pack_mode, fixture_id, seed in pack_specs:
        v8_config = upstream.engine.config
        values_by_kind = {
            PACK_KIND_INTEGRATION: _integration_values(
                v8_config, upstream_mode=pack_mode
            ),
            PACK_KIND_SOURCE_LINEAGE: _source_values(),
            PACK_KIND_MEMORY_LIFECYCLE: _memory_values(),
            PACK_KIND_UPDATE_REVISION: _update_values(),
        }
        for kind, values in values_by_kind.items():
            registries[kind].append(
                build_resident_learning_parameter_pack(
                    pack_kind=kind,
                    pack_id=f"m5-{kind}-{suffix}",
                    pack_version="v1",
                    owner="Echo Reforged M5 reference",
                    status=status,
                    source="REQ-20260804 Packet 5 preregistration",
                    preregistration=_preregistration(
                        mode=pack_mode, fixture_id=fixture_id, seed=seed
                    ),
                    values=values,
                )
            )
    selected_index = 0 if mode == CALIBRATION_MODE else 1
    fixture_id = (
        CALIBRATION_FIXTURE_ID if mode == CALIBRATION_MODE else HOLDOUT_FIXTURE_ID
    )
    seed = CALIBRATION_SEED if mode == CALIBRATION_MODE else HOLDOUT_SEED
    selected = {kind: packs[selected_index] for kind, packs in registries.items()}
    execution = {
        "schema_version": RESIDENT_LEARNING_EXECUTION_SCHEMA_VERSION,
        "mode": mode,
        "fixture_set_id": fixture_id,
        "seed": seed,
        "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
        "tolerance_u64": 0,
        "stop_rule": STOP_RULE,
        "pack_refs": {kind: pack_ref(pack) for kind, pack in selected.items()},
    }
    contract = build_resident_learning_contract(
        registries=registries,
        execution=execution,
        config_seed=seed,
    )
    v8_config = deepcopy(upstream.engine.config)
    _add_preregistered_records(v8_config)
    config = migrate_resident_adult_config_to_resident_learning_v9(
        v8_config, resident_learning_contract=contract
    )
    return ResidentLearningFixture(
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
    "ResidentLearningFixture",
    "create_resident_learning_fixture",
]
