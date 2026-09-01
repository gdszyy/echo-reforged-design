"""Preregistered Packet 7B calibration and holdout coordination fixtures."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from .canonical import sha256_json
from .engine import EcosystemEngine
from .model import migrate_resident_relation_config_to_resident_coordination_v12
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_body import (
    CALIBRATION_MODE,
    HOLDOUT_MODE,
    require_holdout_fixture_authorization,
)
from .resident_coordination import (
    AFFILIATION_TRANSITIONS,
    ORDINARY_OPERATIONS,
    PACK_KIND_CERTIFICATE_WINDOW,
    PACK_KIND_DELIVERY_RESPONSE,
    PACK_KIND_INTEGRATION,
    PACK_KIND_PARTICIPATION_AFFILIATION,
    PACK_KINDS,
    RESPONSE_KINDS,
    RESIDENT_COORDINATION_EXECUTION_SCHEMA_VERSION,
    build_resident_coordination_contract,
    build_resident_coordination_parameter_pack,
    pack_ref,
)
from .resident_relation import pack_ref as relation_pack_ref
from .resident_relation import resolve_resident_relation_packs
from .resident_relation_fixture import create_resident_relation_fixture


CALIBRATION_FIXTURE_ID = "mcsk-resident-coordination-calibration-v1"
HOLDOUT_FIXTURE_ID = "mcsk-resident-coordination-holdout-v1"
CALIBRATION_SEED = 2026080607
HOLDOUT_SEED = 2026080697
OBSERVATION_WINDOW_TICKS = 24
STOP_RULE = "stop-after-six-person-coordination-counterfactuals-conservation-replay-and-read-only-certificates"
FOCUS_ACTOR_IDS = ("p001", "p002", "p003", "p004", "p005", "p006")
FOUR_RESIDENT_RECIPIENT_ACTOR_IDS = ("p001", "p005", "p006", "p007")
TWO_ROUND_PROPOSER_ACTOR_ID = "p004"
COORDINATION_COUNTERFACTUAL_IDS = (
    "S03-private-vs-public-witness",
    "S04-visible-cost-vs-claim-only",
    "S05-ritual-vs-material-coordination",
    "S07-proposer-and-carrier-loss",
    "S08-compliance-vs-normative-acceptance",
    "S09-recognizer-disable-and-rename",
    "S10-naturalistic-truth-text-ablation",
)


@dataclass(frozen=True)
class ResidentCoordinationFixture:
    fixture_id: str
    mode: str
    focus_actor_ids: tuple[str, ...]
    engine: EcosystemEngine


@dataclass(frozen=True)
class ResidentCoordinationRoundEvidence:
    """One proposal round backed only by later ordinary person actions."""

    round_index: int
    proposal_event: dict[str, Any]
    response_action_events: dict[str, dict[str, Any]]
    response_chains: dict[str, dict[str, dict[str, Any]]]
    participation_settlement_events: dict[str, dict[str, Any]]
    participation_events: tuple[dict[str, Any], ...]
    outcome_event: dict[str, Any]
    proposal_tick: int
    action_tick: int
    participation_completion_tick: int
    participation_wait_ticks: int
    non_coordination_hash_before_proposal: str
    non_coordination_hash_after_proposal: str
    non_coordination_hash_before_person_evidence: str
    non_coordination_hash_after_response_evidence: str
    non_coordination_hash_before_participation_evidence: str
    non_coordination_hash_after_person_evidence: str


def coordination_counterfactual_preregistration() -> list[dict[str, str]]:
    return [
        {"counterfactual_id": COORDINATION_COUNTERFACTUAL_IDS[0], "change": "one-recipient-reception-only", "expected": "only-that-recipient-private-chain-and-audience-evidence-change"},
        {"counterfactual_id": COORDINATION_COUNTERFACTUAL_IDS[1], "change": "claim-only-vs-settled-ordinary-contribution", "expected": "only-settled-cost-supports-participation"},
        {"counterfactual_id": COORDINATION_COUNTERFACTUAL_IDS[2], "change": "remove-two-person-material-followthrough", "expected": "presentation-remains-but-governance-certificate-is-inconclusive"},
        {"counterfactual_id": COORDINATION_COUNTERFACTUAL_IDS[3], "change": "remove-proposer-or-carrier-with-and-without-alternative", "expected": "continuation-contestation-or-dissolution-follows-later-person-events"},
        {"counterfactual_id": COORDINATION_COUNTERFACTUAL_IDS[4], "change": "attendance-or-participation-vs-explicit-acceptance", "expected": "compliance-and-normative-acceptance-remain-separate"},
        {"counterfactual_id": COORDINATION_COUNTERFACTUAL_IDS[5], "change": "disable-or-rename-read-only-certificates", "expected": "event-bytes-state-hash-and-next-trajectory-remain-identical"},
        {"counterfactual_id": COORDINATION_COUNTERFACTUAL_IDS[6], "change": "change-only-symbolic-text-commitment", "expected": "no-resource-body-population-path-or-world-effect"},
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


def _values_by_kind(
    v10_config: dict[str, Any], *, upstream_mode: str | None = None
) -> dict[str, dict[str, Any]]:
    upstream_packs = (
        resolve_resident_relation_packs(v10_config["resident_relation"])
        if upstream_mode is None
        else _relation_packs_for_mode(v10_config, mode=upstream_mode)
    )
    return {
        PACK_KIND_INTEGRATION: {
            "upstream_relation_pack_refs": {
                kind: relation_pack_ref(pack)
                for kind, pack in upstream_packs.items()
            },
            "legacy_coordination_migration": "disabled",
            "allowed_ordinary_operations": sorted(ORDINARY_OPERATIONS),
            "upstream_belief_policy": "owner-private-head-reference-only",
            "upstream_relation_policy": "owner-private-directed-head-reference-only",
            "m7a_evidence_policy": "absent-until-versioned-event-adapter-fail-closed",
            "group_actor_policy": "forbidden-no-group-agent",
            "label_authorization_policy": "forbidden-labels-have-no-capability",
        },
        PACK_KIND_DELIVERY_RESPONSE: {
            "recipient_min_u64": 1,
            "recipient_max_u64": 5,
            "response_kinds": sorted(RESPONSE_KINDS),
            "per_recipient_delivery_policy": "separate-arrival-or-observation-required",
            "interpretation_policy": "owner-private-no-shared-belief",
            "duplicate_active_response_policy": "forbidden-unless-new-world-evidence",
            "cross_owner_private_parent_policy": "forbidden",
        },
        PACK_KIND_PARTICIPATION_AFFILIATION: {
            "main_actions_per_actor_per_world_step_u64": 1,
            "minimum_distinct_contributors_u64": 2,
            "minimum_repeat_distinct_ticks_u64": 2,
            "affiliation_transitions": sorted(AFFILIATION_TRANSITIONS),
            "history_policy": "append-only",
            "exit_motion_policy": "claim-does-not-move-actor",
        },
        PACK_KIND_CERTIFICATE_WINDOW: {
            "window_ticks_u64": 24,
            "leadership_min_delivered_proposals_u64": 2,
            "leadership_min_distinct_responders_u64": 2,
            "leadership_min_distinct_contributors_u64": 2,
            "leadership_min_settled_outcomes_u64": 2,
            "ritual_min_carriers_u64": 1,
            "ritual_min_receipts_u64": 2,
            "ritual_min_contributors_u64": 2,
            "boundary_min_participation_or_join_traces_u64": 2,
            "dimension_policy": "four-separate-evidence-dimensions-no-score",
            "recognizer_write_policy": "forbidden-read-only-copy-guarded",
            "private_payload_policy": "event-identifiers-only",
        },
    }


def create_resident_coordination_fixture(
    *, mode: str = CALIBRATION_MODE, authorize_holdout: bool = False
) -> ResidentCoordinationFixture:
    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident coordination fixture mode is unknown")
    require_holdout_fixture_authorization(
        mode=mode, authorize_holdout=authorize_holdout
    )
    upstream = create_resident_relation_fixture(
        mode=mode,
        authorize_holdout=(mode == HOLDOUT_MODE and authorize_holdout),
    )
    specs = (
        ("calibration", PARAMETER_STATUS_CALIBRATION_ONLY, CALIBRATION_MODE, CALIBRATION_FIXTURE_ID, CALIBRATION_SEED),
        ("holdout-proposal", PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT, HOLDOUT_MODE, HOLDOUT_FIXTURE_ID, HOLDOUT_SEED),
    )
    registries: dict[str, list[dict[str, Any]]] = {kind: [] for kind in PACK_KINDS}
    for suffix, status, pack_mode, fixture_id, seed in specs:
        values_by_kind = _values_by_kind(
            upstream.engine.config, upstream_mode=pack_mode
        )
        for kind, values in values_by_kind.items():
            registries[kind].append(
                build_resident_coordination_parameter_pack(
                    pack_kind=kind,
                    pack_id=f"m7b-{kind}-{suffix}",
                    pack_version="v1",
                    owner="Echo Reforged M7B reference",
                    status=status,
                    source="REQ-20260804 Packet 7B preregistration",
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
        "schema_version": RESIDENT_COORDINATION_EXECUTION_SCHEMA_VERSION,
        "mode": mode,
        "fixture_set_id": fixture_id,
        "seed": seed,
        "observation_window_ticks": OBSERVATION_WINDOW_TICKS,
        "tolerance_u64": 0,
        "stop_rule": STOP_RULE,
        "pack_refs": {kind: pack_ref(pack) for kind, pack in selected.items()},
    }
    contract = build_resident_coordination_contract(
        registries=registries,
        execution=execution,
        config_seed=seed,
    )
    config = migrate_resident_relation_config_to_resident_coordination_v12(
        deepcopy(upstream.engine.config),
        resident_coordination_contract=contract,
    )
    return ResidentCoordinationFixture(
        fixture_id=fixture_id,
        mode=mode,
        focus_actor_ids=FOCUS_ACTOR_IDS,
        engine=EcosystemEngine.create(config),
    )


def _latest_completed_action(
    engine: EcosystemEngine, *, actor_id: str, tick: int
) -> dict[str, Any]:
    matches = [
        event
        for event in engine.journal.export()
        if event["kind"] == "action_settled"
        and event["actor_id"] == actor_id
        and event["tick"] == tick
        and event["payload"].get("status") == "COMPLETED"
    ]
    if not matches:
        raise ValueError(
            f"resident coordination fixture requires {actor_id}'s completed action at tick {tick}"
        )
    return matches[-1]


def _first_action_after_sequence(
    engine: EcosystemEngine,
    *,
    actor_id: str,
    after_sequence: int,
    completed_only: bool,
    ordinary_only: bool = False,
) -> dict[str, Any] | None:
    matches = [
        event
        for event in engine.journal.export()
        if event["kind"] == "action_settled"
        and event["actor_id"] == actor_id
        and event["sequence"] > after_sequence
        and (
            not completed_only
            or event["payload"].get("status") == "COMPLETED"
        )
        and (
            not ordinary_only
            or event["payload"].get("operation") in ORDINARY_OPERATIONS
        )
    ]
    return matches[0] if matches else None


def _coordination_carrier(engine: EcosystemEngine) -> dict[str, Any]:
    matches = [
        event
        for event in engine.journal.export()
        if event["kind"] == "physical_object_seeded"
        and event["payload"]["object"]["object_id"] == "object:carved-keepsake"
    ]
    if len(matches) != 1:
        raise ValueError(
            "resident coordination fixture requires one carved-keepsake carrier"
        )
    return matches[0]


def _non_coordination_state_hash(engine: EcosystemEngine) -> str:
    """Exclude only append-only M7B evidence and journal-head metadata."""

    excluded = {
        "journal_head_event_id",
        "journal_head_hash",
        "resident_coordination",
    }
    return sha256_json(
        {
            key: deepcopy(value)
            for key, value in engine.state.items()
            if key not in excluded
        }
    )


def record_four_resident_coordination_round(
    engine: EcosystemEngine,
    *,
    round_index: int,
    proposal_id_prefix: str = "proposal:four-resident-evidence",
    proposer_actor_id: str = TWO_ROUND_PROPOSER_ACTOR_ID,
    recipient_actor_ids: Sequence[str] = FOUR_RESIDENT_RECIPIENT_ACTOR_IDS,
    m7a_evidence_event_ids_by_actor: Mapping[str, Sequence[str]] | None = None,
) -> ResidentCoordinationRoundEvidence:
    """Record four independent response/investment chains and one sourced outcome.

    The ritual presentation is only a public, object-carried claim.  Each
    response cites that person's first later ordinary settlement attempt,
    including a rejected attempt.  Participation separately requires the
    person's first later completed ordinary settlement.  This helper never
    creates a group actor, membership, command, or supernatural write path.
    """

    recipients = tuple(recipient_actor_ids)
    if (
        not isinstance(round_index, int)
        or isinstance(round_index, bool)
        or round_index <= 0
    ):
        raise ValueError("resident coordination round index must be positive")
    if (
        len(recipients) != 4
        or len(set(recipients)) != 4
        or proposer_actor_id in recipients
    ):
        raise ValueError(
            "resident coordination evidence requires four distinct non-proposer recipients"
        )
    m7a_by_actor = dict(m7a_evidence_event_ids_by_actor or {})
    if not set(m7a_by_actor).issubset(recipients):
        raise ValueError("M7A evidence may be attached only to named recipients")

    proposal_tick = engine.current_tick
    carrier = _coordination_carrier(engine)
    proposer_action = _latest_completed_action(
        engine, actor_id=proposer_actor_id, tick=proposal_tick
    )
    before_proposal = _non_coordination_state_hash(engine)
    proposal = engine.record_coordination_proposal(
        proposer_actor_id=proposer_actor_id,
        proposal_id=f"{proposal_id_prefix}:{round_index}",
        domain="settlement-care",
        presentation_kind="ritual",
        recipient_actor_ids=recipients,
        requested_operations=("remain", "move"),
        carrier_event_id=carrier["event_id"],
        source_event_ids=(proposer_action["event_id"],),
        claim_text=(
            f"Round {round_index}: meet by the keepsake and contribute one "
            "ordinary action."
        ),
        success_observables=("four-distinct-settled-actions",),
        failure_observables=("fewer-than-four-settled-actions",),
    )
    after_proposal = _non_coordination_state_hash(engine)

    engine.advance(1)
    action_tick = engine.current_tick
    before_person_evidence = _non_coordination_state_hash(engine)
    response_action_events: dict[str, dict[str, Any]] = {}
    response_chains: dict[str, dict[str, dict[str, Any]]] = {}
    for actor_id in recipients:
        action = _first_action_after_sequence(
            engine,
            actor_id=actor_id,
            after_sequence=proposal["sequence"],
            completed_only=False,
        )
        if action is None:
            raise ValueError(
                f"resident coordination response requires {actor_id}'s first later action"
            )
        response_action_events[actor_id] = action
        response_kind = "refuse" if actor_id == "p001" else "accept"
        response_chains[actor_id] = engine.record_coordination_response(
            recipient_actor_id=actor_id,
            proposal_event_id=proposal["event_id"],
            delivery_event_id=carrier["event_id"],
            response_world_evidence_event_id=action["event_id"],
            response_kind=response_kind,
            interpretation_code=f"round-{round_index}-private-{response_kind}",
            public_commitment=f"round:{round_index}:{actor_id}:{response_kind}",
            forced_presence_only=actor_id == "p001",
            m7a_evidence_event_ids=tuple(m7a_by_actor.get(actor_id, ())),
        )
    after_response_evidence = _non_coordination_state_hash(engine)

    participation_settlement_events = {
        actor_id: _first_action_after_sequence(
            engine,
            actor_id=actor_id,
            after_sequence=proposal["sequence"],
            completed_only=True,
            ordinary_only=True,
        )
        for actor_id in recipients
    }
    participation_wait_ticks = 0
    if any(event is None for event in participation_settlement_events.values()):
        engine.advance(1)
        participation_wait_ticks = 1
        participation_settlement_events = {
            actor_id: _first_action_after_sequence(
                engine,
                actor_id=actor_id,
                after_sequence=proposal["sequence"],
                completed_only=True,
                ordinary_only=True,
            )
            for actor_id in recipients
        }
    missing_participants = [
        actor_id
        for actor_id, event in participation_settlement_events.items()
        if event is None
    ]
    if missing_participants:
        raise ValueError(
            "resident coordination participation remained incomplete after one "
            f"bounded wait tick: {','.join(missing_participants)}"
        )

    before_participation_evidence = _non_coordination_state_hash(engine)
    participation_events: list[dict[str, Any]] = []
    for actor_id in recipients:
        settlement = participation_settlement_events[actor_id]
        if settlement is None:
            raise ValueError(
                f"resident coordination participation is missing for {actor_id}"
            )
        participation_events.append(
            engine.record_coordination_participation(
                participant_actor_id=actor_id,
                proposal_event_id=proposal["event_id"],
                ordinary_action_settlement_event_id=settlement["event_id"],
                ordinary_fact_event_ids=(),
                cost_kind="main-action-time",
            )
        )

    proposer_outcome_evidence = _first_action_after_sequence(
        engine,
        actor_id=proposer_actor_id,
        after_sequence=proposal["sequence"],
        completed_only=True,
        ordinary_only=True,
    )
    if proposer_outcome_evidence is None:
        raise ValueError(
            "resident coordination outcome requires the proposer's later completed action"
        )
    outcome = engine.record_coordination_outcome(
        proposer_actor_id=proposer_actor_id,
        proposal_event_id=proposal["event_id"],
        outcome_kind="completed",
        participation_event_ids=tuple(
            event["event_id"] for event in participation_events
        ),
        world_evidence_event_ids=(proposer_outcome_evidence["event_id"],),
        claim_text=(
            f"Round {round_index} completed through four cited ordinary actions."
        ),
    )
    after_person_evidence = _non_coordination_state_hash(engine)
    return ResidentCoordinationRoundEvidence(
        round_index=round_index,
        proposal_event=proposal,
        response_action_events=response_action_events,
        response_chains=response_chains,
        participation_settlement_events={
            actor_id: event
            for actor_id, event in participation_settlement_events.items()
            if event is not None
        },
        participation_events=tuple(participation_events),
        outcome_event=outcome,
        proposal_tick=proposal_tick,
        action_tick=action_tick,
        participation_completion_tick=engine.current_tick,
        participation_wait_ticks=participation_wait_ticks,
        non_coordination_hash_before_proposal=before_proposal,
        non_coordination_hash_after_proposal=after_proposal,
        non_coordination_hash_before_person_evidence=before_person_evidence,
        non_coordination_hash_after_response_evidence=after_response_evidence,
        non_coordination_hash_before_participation_evidence=before_participation_evidence,
        non_coordination_hash_after_person_evidence=after_person_evidence,
    )


def record_four_resident_two_round_evidence(
    engine: EcosystemEngine,
    *,
    proposal_id_prefix: str = "proposal:four-resident-evidence",
    proposer_actor_id: str = TWO_ROUND_PROPOSER_ACTOR_ID,
    recipient_actor_ids: Sequence[str] = FOUR_RESIDENT_RECIPIENT_ACTOR_IDS,
    m7a_evidence_event_ids_by_actor: Mapping[str, Sequence[str]] | None = None,
) -> tuple[ResidentCoordinationRoundEvidence, ResidentCoordinationRoundEvidence]:
    """Record two separated, deterministic four-resident evidence rounds."""

    first = record_four_resident_coordination_round(
        engine,
        round_index=1,
        proposal_id_prefix=proposal_id_prefix,
        proposer_actor_id=proposer_actor_id,
        recipient_actor_ids=recipient_actor_ids,
        m7a_evidence_event_ids_by_actor=m7a_evidence_event_ids_by_actor,
    )
    engine.advance(1)
    second = record_four_resident_coordination_round(
        engine,
        round_index=2,
        proposal_id_prefix=proposal_id_prefix,
        proposer_actor_id=proposer_actor_id,
        recipient_actor_ids=recipient_actor_ids,
        m7a_evidence_event_ids_by_actor=m7a_evidence_event_ids_by_actor,
    )
    return first, second


__all__ = [
    "CALIBRATION_FIXTURE_ID",
    "CALIBRATION_SEED",
    "COORDINATION_COUNTERFACTUAL_IDS",
    "FOCUS_ACTOR_IDS",
    "FOUR_RESIDENT_RECIPIENT_ACTOR_IDS",
    "HOLDOUT_FIXTURE_ID",
    "HOLDOUT_SEED",
    "OBSERVATION_WINDOW_TICKS",
    "ResidentCoordinationFixture",
    "ResidentCoordinationRoundEvidence",
    "TWO_ROUND_PROPOSER_ACTOR_ID",
    "coordination_counterfactual_preregistration",
    "create_resident_coordination_fixture",
    "record_four_resident_coordination_round",
    "record_four_resident_two_round_evidence",
]
