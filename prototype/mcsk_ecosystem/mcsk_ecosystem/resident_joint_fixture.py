"""Preregistered eight-resident integration fixtures for Packet 8.

The fixture composes the frozen config-v10 reference world with explicit,
source-bound M6 relation evidence.  It does not add M7 threat, group, ritual,
leadership, or authority mechanics.

The legacy constructor below remains config-v10 byte-compatible.  The parent
constructor composes the separately versioned M7A/M7B sources under config-v13
and a new M8 pack lineage; neither path authorizes production or macro actors.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from .canonical import sha256_json
from .engine import EcosystemEngine
from .errors import ContractViolation
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_agency_fixture import (
    CALIBRATION_SEED as PARENT_CONFIG_CALIBRATION_SEED,
    HOLDOUT_SEED as PARENT_CONFIG_HOLDOUT_SEED,
)
from .resident_body import (
    CALIBRATION_MODE,
    HOLDOUT_MODE,
    require_holdout_fixture_authorization,
)
from .resident_coordination_fixture import (
    record_four_resident_two_round_evidence,
)
from .resident_relation import SOURCE_DIRECT_INTERACTION
from .resident_relation_fixture import create_resident_relation_fixture
from .resident_parent_fixture import create_resident_parent_fixture
from .resident_threat import (
    EVENT_CONTACT_RESOLVED as THREAT_CONTACT_RESOLVED,
    EVENT_RESPONSE_SETTLED as THREAT_RESPONSE_SETTLED,
)
from .resident_threat_fixture import CAPABILITY_OBJECT_ID


RESIDENT_GAME_INTEGRATION_SCHEMA_VERSION = (
    "mcsk-resident-game-read-v2-integration-v1"
)
RESIDENT_GAME_PARAMETER_PACK_SCHEMA_VERSION = (
    "mcsk-resident-game-read-v2-parameter-pack-v1"
)
RESIDENT_GAME_EXECUTION_SCHEMA_VERSION = (
    "mcsk-resident-game-read-v2-execution-v1"
)
RESIDENT_PARENT_GAME_INTEGRATION_SCHEMA_VERSION = (
    "mcsk-resident-game-read-v2-integration-v2"
)
RESIDENT_PARENT_GAME_PARAMETER_PACK_SCHEMA_VERSION = (
    "mcsk-resident-game-read-v2-parameter-pack-v2"
)
RESIDENT_PARENT_GAME_EXECUTION_SCHEMA_VERSION = (
    "mcsk-resident-game-read-v2-execution-v2"
)

CALIBRATION_FIXTURE_ID = "mcsk-resident-joint-calibration-v1"
HOLDOUT_FIXTURE_ID = "mcsk-resident-joint-holdout-v1"
PARENT_CALIBRATION_FIXTURE_ID = "mcsk-resident-parent-joint-calibration-v2"
PARENT_HOLDOUT_FIXTURE_ID = "mcsk-resident-parent-joint-holdout-v2"
CALIBRATION_SEED = 2026080505
HOLDOUT_SEED = 2026080595
OBSERVATION_WINDOW_TICKS = 20
STOP_RULE = "stop-after-eight-resident-read-v2-browser-gate"

PACK_KIND_READ_CONTRACT = "read_v2_contract"
PACK_KIND_JOINT_FIXTURE = "joint_fixture_evidence"
PACK_KIND_SESSION_RUNTIME = "session_runtime"
PACK_KIND_UI_PERFORMANCE = "ui_performance"
PACK_KINDS = (
    PACK_KIND_READ_CONTRACT,
    PACK_KIND_JOINT_FIXTURE,
    PACK_KIND_SESSION_RUNTIME,
    PACK_KIND_UI_PERFORMANCE,
)


@dataclass(frozen=True)
class ResidentJointFixture:
    fixture_id: str
    mode: str
    engine: EcosystemEngine
    integration_contract: dict[str, Any]


def _preregistration(*, mode: str, fixture_id: str, seed: int) -> dict[str, Any]:
    return {
        "mode": mode,
        "fixture_set_id": fixture_id,
        "seeds": [seed],
        "actor_count": 8,
        "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
        "tolerance_u64": 0,
        "stop_rule": STOP_RULE,
    }


def _values(pack_kind: str) -> dict[str, Any]:
    if pack_kind == PACK_KIND_READ_CONTRACT:
        return {
            "views": ["audit", "public", "self"],
            "semantic_partitions": [
                "ACTOR-PRIVATE STATE",
                "OBSERVATION/CLAIM/BELIEF",
                "READ-ONLY INFERENCE",
                "UNKNOWN/REDACTED",
                "WORLD/SETTLED FACT",
            ],
            "page_limit_min_u64": 1,
            "page_limit_default_u64": 50,
            "page_limit_max_u64": 100,
            "audit_payload_policy": "audit-only-separate-serializer",
            "unknown_policy": "explicit-unknown-or-redacted-no-guess",
        }
    if pack_kind == PACK_KIND_JOINT_FIXTURE:
        return {
            "fixture_variants": [
                "J01-autonomous-action-wait-resource-body",
                "J02-directed-relation-care-success-failure",
                "J03-belief-claim-lie-unobserved",
                "J04-isolated-bystander-recognizer-ablation",
            ],
            "variant_preregistration": {
                "J01-autonomous-action-wait-resource-body": {
                    "driver": "ordinary-config-v10-world-step",
                    "expected": [
                        "selected-action-and-remain-are-both-visible",
                        "resource-and-body-effects-remain-source-bound",
                    ],
                },
                "J02-directed-relation-care-success-failure": {
                    "driver": "frozen-m6-care-contract",
                    "registered_risk_ticks": [1, 3],
                    "expected": [
                        "COMPLETED",
                        "FAILED_RESCUE",
                        "domain-specific-counterfactual-boundary",
                    ],
                },
                "J03-belief-claim-lie-unobserved": {
                    "driver": "frozen-read-v2-claim-boundary-and-owner-scope",
                    "expected": [
                        "public-claim-never-promoted-to-settled-truth",
                        "claim-truth-promotion-payload-is-rejected",
                        "unobserved-negative-does-not-cross-owner-boundary",
                    ],
                },
                "J04-isolated-bystander-recognizer-ablation": {
                    "driver": "read-only-projection",
                    "expected": [
                        "p000-has-no-seeded-directed-edge",
                        "recognizer-toggle-has-zero-state-hash-difference",
                    ],
                },
            },
            "actor_ids": [f"p{index:03d}" for index in range(8)],
            "isolated_bystander_actor_id": "p000",
            "self_acceptance_actor_id": "p003",
            "m7b_ritual_fixture_status": "UNAVAILABLE_NOT_AUTHORIZED",
            "k3_path_targeting": "forbidden",
        }
    if pack_kind == PACK_KIND_SESSION_RUNTIME:
        return {
            "persistence_mode": "process_memory",
            "step_interval_ms": 2_000,
            "max_world_steps": OBSERVATION_WINDOW_TICKS,
            "max_sessions": 8,
            "idle_ttl_seconds": 1_800,
            "single_step_timeout_ms": 10_000,
            "only_mutation_route": "resident-live-v2-step",
        }
    if pack_kind == PACK_KIND_UI_PERFORMANCE:
        return {
            "snapshot_ceiling_bytes": {
                "public": 256 * 1024,
                "self": 512 * 1024,
                "audit": 768 * 1024,
            },
            "evidence_page_ceiling_bytes": 512 * 1024,
            "evidence_detail_ceiling_bytes": 256 * 1024,
            "projection_timeout_ms": 5_000,
            "dom_transaction_timeout_ms": 2_000,
            "desktop_viewport": "1280x800",
            "mobile_viewport": "390x844",
        }
    raise ValueError(f"unknown Packet 8 pack kind: {pack_kind}")


def _pack(
    *,
    pack_kind: str,
    suffix: str,
    status: str,
    mode: str,
    fixture_id: str,
    seed: int,
) -> dict[str, Any]:
    pack = {
        "schema_version": RESIDENT_GAME_PARAMETER_PACK_SCHEMA_VERSION,
        "pack_kind": pack_kind,
        "pack_id": f"m8-{pack_kind}-{suffix}",
        "pack_version": "v1",
        "packet_id": "M8",
        "owner": "Echo Reforged Packet 8 reference",
        "status": status,
        "source": "REQ-20260804 Packet 8 First Checkpoint",
        "preregistration": _preregistration(
            mode=mode,
            fixture_id=fixture_id,
            seed=seed,
        ),
        "values": _values(pack_kind),
    }
    return {**pack, "content_sha256": sha256_json(pack)}


def pack_ref(pack: dict[str, Any]) -> dict[str, Any]:
    return {
        "pack_kind": pack["pack_kind"],
        "pack_id": pack["pack_id"],
        "pack_version": pack["pack_version"],
        "packet_id": pack["packet_id"],
        "status": pack["status"],
        "content_sha256": pack["content_sha256"],
    }


def build_resident_game_integration_contract(*, mode: str) -> dict[str, Any]:
    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident joint fixture mode is unknown")
    specs = (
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
    for suffix, status, pack_mode, fixture_id, seed in specs:
        for kind in PACK_KINDS:
            registries[kind].append(
                _pack(
                    pack_kind=kind,
                    suffix=suffix,
                    status=status,
                    mode=pack_mode,
                    fixture_id=fixture_id,
                    seed=seed,
                )
            )
    selected_index = 0 if mode == CALIBRATION_MODE else 1
    fixture_id = CALIBRATION_FIXTURE_ID if mode == CALIBRATION_MODE else HOLDOUT_FIXTURE_ID
    seed = CALIBRATION_SEED if mode == CALIBRATION_MODE else HOLDOUT_SEED
    selected = {kind: packs[selected_index] for kind, packs in registries.items()}
    return {
        "schema_version": RESIDENT_GAME_INTEGRATION_SCHEMA_VERSION,
        "parameter_registries": registries,
        "execution": {
            "schema_version": RESIDENT_GAME_EXECUTION_SCHEMA_VERSION,
            "mode": mode,
            "fixture_set_id": fixture_id,
            "seed": seed,
            "actor_count": 8,
            "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
            "tolerance_u64": 0,
            "stop_rule": STOP_RULE,
            "pack_refs": {kind: pack_ref(pack) for kind, pack in selected.items()},
        },
    }


def _parent_values(pack_kind: str) -> dict[str, Any]:
    values = deepcopy(_values(pack_kind))
    if pack_kind == PACK_KIND_READ_CONTRACT:
        values["parent_lineage"] = "config-v13-state-v13-event-v11"
        values["m7_visibility"] = (
            "public-world-facts-self-owner-private-audit-full-source-bound"
        )
    elif pack_kind == PACK_KIND_JOINT_FIXTURE:
        values["fixture_variants"].append(
            "J05-m7a-to-m7b-versioned-adapter-and-zero-authority"
        )
        values["variant_preregistration"][
            "J05-m7a-to-m7b-versioned-adapter-and-zero-authority"
        ] = {
            "driver": "parent-v13-public-settled-M7A-source",
            "expected": [
                "only-visible-public-M7A-consequences-enter-M7B-interpretation",
                "private-or-old-version-input-fails-closed",
                "labels-certificates-and-adapter-have-zero-write-authority",
            ],
        }
        values["m7b_ritual_fixture_status"] = (
            "READ_ONLY_REFERENCE_AVAILABLE_NO_AUTHORITY"
        )
        values["m7a_threat_fixture_status"] = (
            "READ_ONLY_REFERENCE_AVAILABLE_NO_REPUTATION_STATE"
        )
        values["parent_lineage"] = "config-v13-state-v13-event-v11"
    elif pack_kind == PACK_KIND_SESSION_RUNTIME:
        values["initial_reference_world_step_u64"] = 8
        values["lineage_policy"] = "parent-v13-default-legacy-v10-explicit"
    else:
        values["parent_projection_schema_version"] = (
            "mcsk-resident-action-evidence-v10-draft"
        )
    return values


def _parent_pack(
    *,
    pack_kind: str,
    suffix: str,
    status: str,
    mode: str,
    fixture_id: str,
    seed: int,
) -> dict[str, Any]:
    pack = {
        "schema_version": RESIDENT_PARENT_GAME_PARAMETER_PACK_SCHEMA_VERSION,
        "pack_kind": pack_kind,
        "pack_id": f"m8-parent-{pack_kind}-{suffix}",
        "pack_version": "v2",
        "packet_id": "M8",
        "owner": "Echo Reforged parent integration reference",
        "status": status,
        "source": "REQ-20260804 Parent Integration after M7A/M7B qualification",
        "preregistration": _preregistration(
            mode=mode,
            fixture_id=fixture_id,
            seed=seed,
        ),
        "values": _parent_values(pack_kind),
    }
    return {**pack, "content_sha256": sha256_json(pack)}


def build_resident_parent_game_integration_contract(
    *, mode: str, config_seed: int
) -> dict[str, Any]:
    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident parent joint fixture mode is unknown")
    expected_config_seed = (
        PARENT_CONFIG_CALIBRATION_SEED
        if mode == CALIBRATION_MODE
        else PARENT_CONFIG_HOLDOUT_SEED
    )
    if (
        not isinstance(config_seed, int)
        or isinstance(config_seed, bool)
        or config_seed != expected_config_seed
    ):
        raise ContractViolation(
            "resident parent M8-v2 seed must equal the selected parent config seed"
        )
    specs = (
        (
            "calibration",
            PARAMETER_STATUS_CALIBRATION_ONLY,
            CALIBRATION_MODE,
            PARENT_CALIBRATION_FIXTURE_ID,
            PARENT_CONFIG_CALIBRATION_SEED,
        ),
        (
            "holdout-proposal",
            PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
            HOLDOUT_MODE,
            PARENT_HOLDOUT_FIXTURE_ID,
            PARENT_CONFIG_HOLDOUT_SEED,
        ),
    )
    registries: dict[str, list[dict[str, Any]]] = {kind: [] for kind in PACK_KINDS}
    for suffix, status, pack_mode, fixture_id, seed in specs:
        for kind in PACK_KINDS:
            registries[kind].append(
                _parent_pack(
                    pack_kind=kind,
                    suffix=suffix,
                    status=status,
                    mode=pack_mode,
                    fixture_id=fixture_id,
                    seed=seed,
                )
            )
    selected_index = 0 if mode == CALIBRATION_MODE else 1
    selected = {kind: packs[selected_index] for kind, packs in registries.items()}
    fixture_id = (
        PARENT_CALIBRATION_FIXTURE_ID
        if mode == CALIBRATION_MODE
        else PARENT_HOLDOUT_FIXTURE_ID
    )
    return {
        "schema_version": RESIDENT_PARENT_GAME_INTEGRATION_SCHEMA_VERSION,
        "parameter_registries": registries,
        "execution": {
            "schema_version": RESIDENT_PARENT_GAME_EXECUTION_SCHEMA_VERSION,
            "mode": mode,
            "fixture_set_id": fixture_id,
            "seed": config_seed,
            "actor_count": 8,
            "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
            "tolerance_u64": 0,
            "stop_rule": STOP_RULE,
            "pack_refs": {kind: pack_ref(pack) for kind, pack in selected.items()},
        },
    }


def _actor_seed_event(engine: EcosystemEngine, actor_id: str) -> dict[str, Any]:
    return next(
        event
        for event in engine.journal.events
        if event["kind"] == "physical_actor_seeded"
        and event["payload"]["actor"]["actor_id"] == actor_id
    )


def _seed_joint_relation_evidence(engine: EcosystemEngine) -> None:
    target_seed = _actor_seed_event(engine, "p005")
    common = {
        "target_actor_id": "p005",
        "evidence_event_ids": [target_seed["event_id"]],
        "stage": SOURCE_DIRECT_INTERACTION,
    }
    engine.record_resident_relation_evidence(
        owner_actor_id="p007",
        root_source_id="m8-root:p007-p005-care-willingness",
        observed_outcome="p005 previously accepted concrete care",
        dimension="trust_by_domain",
        domain="care_willingness",
        outcome_code="success",
        interpretation="p005 is a specific care target for p007",
        **common,
    )
    engine.record_resident_relation_evidence(
        owner_actor_id="p007",
        root_source_id="m8-root:p007-p005-route-failure",
        observed_outcome="p005 route information failed",
        dimension="trust_by_domain",
        domain="route_information",
        outcome_code="failure",
        interpretation="p007 distrusts p005 only in route information",
        **common,
    )
    engine.record_resident_relation_evidence(
        owner_actor_id="p001",
        root_source_id="m8-root:p001-p005-resource-followthrough",
        observed_outcome="p005 needs a concrete care-supply transfer",
        dimension="trust_by_domain",
        domain="resource_followthrough",
        outcome_code="success",
        interpretation="p001 expects a concrete supply handoff to matter",
        **common,
    )


def _seed_parent_social_evidence(
    engine: EcosystemEngine,
    *,
    recipient_actor_ids: tuple[str, str, str, str] = (
        "p001",
        "p005",
        "p006",
        "p007",
    ),
) -> None:
    """Seed M7A evidence plus two four-resident M7B evidence rounds."""

    engine.record_resident_threat_intent(
        issuer_actor_id="p005",
        target_actor_id="p001",
        wording_token="yield-one-food",
        capability_object_id=CAPABILITY_OBJECT_ID,
    )
    engine.advance(4)
    candidates = [
        event
        for event in engine.journal.export()
        if event["kind"] in {THREAT_CONTACT_RESOLVED, THREAT_RESPONSE_SETTLED}
        and (
            event["kind"] == THREAT_CONTACT_RESOLVED
            and "p001" in event["payload"].get("observer_actor_ids", [])
            or event["kind"] == THREAT_RESPONSE_SETTLED
            and "p001"
            in {
                event["payload"].get("issuer_actor_id"),
                event["payload"].get("target_actor_id"),
            }
        )
    ]
    if not candidates:
        raise ContractViolation("parent joint fixture produced no p001-visible M7A fact")
    m7a_evidence = candidates[-1]
    record_four_resident_two_round_evidence(
        engine,
        proposal_id_prefix="proposal:parent-joint",
        recipient_actor_ids=recipient_actor_ids,
        m7a_evidence_event_ids_by_actor={
            "p001": (m7a_evidence["event_id"],)
        },
    )


def _seed_calibration_parent_care_evidence(engine: EcosystemEngine) -> None:
    """Add source-bound private care memories after the parent bootstrap.

    These records do not settle an action or prescribe an outcome.  They only
    make the existing M6 request/provide candidates available to ordinary
    post-bootstrap selection for named local residents.
    """

    # A finite local acquaintance graph.  p000 remains isolated and every
    # participating actor has at most three named care counterparts.  The
    # p007 -> p005 edge already comes from _seed_joint_relation_evidence().
    care_pairs = (
        ("p001", "p006"),
        ("p006", "p001"),
        ("p004", "p005"),
        ("p005", "p004"),
        ("p005", "p007"),
        ("p001", "p004"),
        ("p004", "p001"),
        ("p005", "p006"),
        ("p006", "p005"),
        ("p006", "p007"),
        ("p007", "p006"),
        ("p007", "p001"),
        ("p001", "p007"),
        ("p002", "p003"),
        ("p003", "p002"),
    )
    for owner_actor_id, target_actor_id in care_pairs:
        target_fact = _actor_seed_event(engine, target_actor_id)
        engine.record_resident_relation_evidence(
            owner_actor_id=owner_actor_id,
            target_actor_id=target_actor_id,
            evidence_event_ids=[target_fact["event_id"]],
            root_source_id=(
                f"parent-calibration-root:{owner_actor_id}-{target_actor_id}-care"
            ),
            stage=SOURCE_DIRECT_INTERACTION,
            observed_outcome="prior concrete local care willingness",
            dimension="trust_by_domain",
            domain="care_willingness",
            outcome_code="success",
            interpretation=(
                f"{target_actor_id} is a source-bound local care counterpart"
            ),
        )
    target_fact = _actor_seed_event(engine, "p005")
    engine.record_resident_relation_evidence(
        owner_actor_id="p004",
        target_actor_id="p005",
        evidence_event_ids=[target_fact["event_id"]],
        root_source_id="parent-calibration-root:p004-p005-care-supply",
        stage=SOURCE_DIRECT_INTERACTION,
        observed_outcome="prior concrete local care-supply followthrough",
        dimension="trust_by_domain",
        domain="resource_followthrough",
        outcome_code="success",
        interpretation="p005 is a source-bound finite care-supply counterpart",
    )


def create_resident_joint_fixture(
    *, mode: str = CALIBRATION_MODE, authorize_holdout: bool = False
) -> ResidentJointFixture:
    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident joint fixture mode is unknown")
    require_holdout_fixture_authorization(
        mode=mode, authorize_holdout=authorize_holdout
    )
    upstream = create_resident_relation_fixture(
        mode=mode, authorize_holdout=authorize_holdout
    )
    engine = upstream.engine
    _seed_joint_relation_evidence(engine)
    contract = build_resident_game_integration_contract(mode=mode)
    return ResidentJointFixture(
        fixture_id=contract["execution"]["fixture_set_id"],
        mode=mode,
        engine=engine,
        integration_contract=deepcopy(contract),
    )


def create_resident_parent_joint_fixture(
    *, mode: str = CALIBRATION_MODE, authorize_holdout: bool = False
) -> ResidentJointFixture:
    """Return the local v13 parent candidate with a watchable M7 evidence chain."""

    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident parent joint fixture mode is unknown")
    require_holdout_fixture_authorization(
        mode=mode, authorize_holdout=authorize_holdout
    )
    upstream = create_resident_parent_fixture(
        mode=mode, authorize_holdout=authorize_holdout
    )
    engine = upstream.engine
    _seed_joint_relation_evidence(engine)
    _seed_parent_social_evidence(
        engine,
        recipient_actor_ids=("p000", "p001", "p006", "p007")
        if mode == CALIBRATION_MODE
        else ("p001", "p005", "p006", "p007"),
    )
    if mode == CALIBRATION_MODE:
        _seed_calibration_parent_care_evidence(engine)
    contract = build_resident_parent_game_integration_contract(
        mode=mode,
        config_seed=engine.config["seed"],
    )
    session_ref = contract["execution"]["pack_refs"][PACK_KIND_SESSION_RUNTIME]
    session_pack = next(
        pack
        for pack in contract["parameter_registries"][PACK_KIND_SESSION_RUNTIME]
        if pack["content_sha256"] == session_ref["content_sha256"]
    )
    initial_world_step = session_pack["values"][
        "initial_reference_world_step_u64"
    ]
    if engine.current_tick > initial_world_step:
        raise ContractViolation(
            "parent joint bootstrap exceeded the M8 initial reference world step"
        )
    if engine.current_tick < initial_world_step:
        engine.advance(initial_world_step - engine.current_tick)
    return ResidentJointFixture(
        fixture_id=contract["execution"]["fixture_set_id"],
        mode=mode,
        engine=engine,
        integration_contract=deepcopy(contract),
    )


__all__ = [
    "CALIBRATION_FIXTURE_ID",
    "HOLDOUT_FIXTURE_ID",
    "OBSERVATION_WINDOW_TICKS",
    "PACK_KINDS",
    "RESIDENT_GAME_EXECUTION_SCHEMA_VERSION",
    "RESIDENT_GAME_INTEGRATION_SCHEMA_VERSION",
    "RESIDENT_GAME_PARAMETER_PACK_SCHEMA_VERSION",
    "RESIDENT_PARENT_GAME_EXECUTION_SCHEMA_VERSION",
    "RESIDENT_PARENT_GAME_INTEGRATION_SCHEMA_VERSION",
    "RESIDENT_PARENT_GAME_PARAMETER_PACK_SCHEMA_VERSION",
    "ResidentJointFixture",
    "build_resident_game_integration_contract",
    "build_resident_parent_game_integration_contract",
    "create_resident_joint_fixture",
    "create_resident_parent_joint_fixture",
    "pack_ref",
]
