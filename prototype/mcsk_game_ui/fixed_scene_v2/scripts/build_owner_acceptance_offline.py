"""Build an isolated, audit-only resident diagnostics preview.

The browser renders a captured parent-v13 replay.  All diagnostics are derived
once in Python from replayed authoritative state, journal events, and the
selected M4A pack.  The generated browser has no simulator write path.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping, Sequence


APP_ROOT = Path(__file__).resolve().parents[1]
ECOSYSTEM_ROOT = Path(__file__).resolve().parents[3] / "mcsk_ecosystem"
sys.path.insert(0, str(ECOSYSTEM_ROOT))

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.resident_joint_fixture import (
    create_resident_parent_joint_fixture,
)


SCHEMA_VERSION = "mcsk-owner-acceptance-offline-trace-v3"
CALCULATION_MODE = "parent-v13-python-reference-captured-audit"
PROTECTED_FILENAME = "OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html"
PROTECTED_SHA256 = (
    "d6d6995003c00c433d5fc28c239695c1ccf56df67e16268e3caaedf7d0dcfdf7"
)
PREVIEW_PREFIX = "OWNER_ACCEPTANCE_DIAGNOSTICS_PREVIEW_"
BODY_CHANNELS = (
    "nutrition_u64",
    "hydration_u64",
    "fatigue_u64",
    "sleep_debt_u64",
    "injury_u64",
    "thermal_load_i64",
)
COUNT_CHANNELS = ("needs", "goals", "candidates", "knowledge", "beliefs")
PREFERRED_RESOURCES = (
    "ore",
    "water",
    "food",
    "fuel",
    "basic_care",
    "thermal_support",
    "marker",
)
ALERT_KINDS = (
    "repeated_action",
    "held_resource_unused",
    "missing_affordance",
    "urgent_goal_paused",
    "consecutive_settle_failure",
    "ledger_imbalance",
    "death_chain",
)
ALERT_FIELDS = frozenset(
    {
        "diagnostic_id",
        "kind",
        "owner_actor_id",
        "severity",
        "first_step",
        "last_step",
        "count",
        "summary_code",
        "evidence_event_ids",
        "details",
    }
)
CLAIM_KINDS = frozenset(
    {
        "signal_emitted",
        "resident_coordination_proposal_recorded",
        "resident_coordination_response_claimed",
        "resident_affiliation_claim_recorded",
        "resident_coordination_outcome_recorded",
    }
)
ORDINARY_BOUNDARY_KINDS = frozenset(
    {
        "demonstration_observed",
        "observation_recorded",
        "record_accessed",
        "resident_learning_source_recorded",
        "resource_transferred",
        "signal_arrived",
        "signal_emitted",
    }
)
DATA_START = "/* OWNER_DATA_START */"
DATA_END = "/* OWNER_DATA_END */"
DIAGNOSTIC_CSS_MARKER = "/* OWNER_DIAGNOSTICS_CSS_V1 */"
DIAGNOSTIC_HTML_MARKER = "<!-- OWNER_DIAGNOSTICS_DECK_V1 -->"
DIAGNOSTIC_JS_MARKER = "/* OWNER_DIAGNOSTICS_JS_V1 */"


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _event_ids(*values: Any) -> list[str]:
    result: list[str] = []

    def add(value: Any) -> None:
        if isinstance(value, str) and value and value not in result:
            result.append(value)
        elif isinstance(value, Mapping):
            for key in (
                "event_id",
                "source_event_id",
                "originating_need_event_id",
                "body_transition_event_id",
            ):
                add(value.get(key))
            for key in (
                "evidence_event_ids",
                "parent_event_ids",
                "progress_evidence_event_ids",
                "source_event_ids",
            ):
                add(value.get(key))
        elif isinstance(value, Iterable) and not isinstance(value, (str, bytes)):
            for item in value:
                add(item)

    for selected in values:
        add(selected)
    return result


def _make_alert(
    *,
    kind: str,
    owner_actor_id: str | None,
    severity: str,
    first_step: int,
    last_step: int,
    count: int,
    summary_code: str,
    evidence_event_ids: Sequence[str],
    details: Mapping[str, Any] | None,
) -> dict[str, Any]:
    if kind not in ALERT_KINDS:
        raise ValueError(f"unknown diagnostic kind: {kind}")
    identity = {
        "kind": kind,
        "owner_actor_id": owner_actor_id,
        "first_step": first_step,
        "last_step": last_step,
        "count": count,
        "summary_code": summary_code,
        "evidence_event_ids": list(evidence_event_ids),
        "details": None if details is None else deepcopy(dict(details)),
    }
    alert = {
        "diagnostic_id": f"diagnostic:{kind}:{sha256_json(identity)[:16]}",
        **identity,
        "severity": severity,
    }
    # Keep the serialized contract exact and stable.
    return {field: alert[field] for field in sorted(ALERT_FIELDS)}


def _latest_at_step(
    events: Sequence[Mapping[str, Any]],
    *,
    kind: str,
    actor_id: str,
    step: int,
) -> Mapping[str, Any] | None:
    return next(
        (
            event
            for event in reversed(events)
            if event.get("kind") == kind
            and event.get("actor_id") == actor_id
            and event.get("tick") == step
        ),
        None,
    )


def _active_domain(rows: Sequence[Mapping[str, Any]]) -> str:
    active = next((row for row in rows if row.get("status") == "active"), None)
    selected = active if active is not None else (rows[0] if rows else None)
    return "none" if selected is None else str(selected.get("domain", "none"))


def _tail_with_key(
    rows: Sequence[Mapping[str, Any]],
    key,
) -> list[Mapping[str, Any]]:
    if not rows:
        return []
    expected = key(rows[-1])
    tail: list[Mapping[str, Any]] = []
    for row in reversed(rows):
        if key(row) != expected:
            break
        tail.append(row)
    return list(reversed(tail))


def classify_repeated_action(
    *,
    actor_id: str,
    alive: bool,
    settlements: Sequence[Mapping[str, Any]],
) -> dict[str, Any] | None:
    """Flag an alive actor's current tail of the same settled signature."""

    if not alive or not settlements:
        return None
    tail = _tail_with_key(
        settlements,
        lambda event: event.get("payload", {}).get("candidate_signature"),
    )
    signature = tail[-1].get("payload", {}).get("candidate_signature")
    if not isinstance(signature, str) or len(tail) < 2:
        return None
    payload = tail[-1]["payload"]
    return _make_alert(
        kind="repeated_action",
        owner_actor_id=actor_id,
        severity="attention",
        first_step=int(tail[0]["tick"]),
        last_step=int(tail[-1]["tick"]),
        count=len(tail),
        summary_code="SAME_SETTLED_CANDIDATE_SIGNATURE_TAIL",
        evidence_event_ids=_event_ids(tail),
        details={
            "candidate_signature": signature,
            "operation": payload.get("operation"),
            "status": payload.get("status"),
            "reason": payload.get("reason"),
        },
    )


def _ordinary_boundary_facts(
    *,
    events: Sequence[Mapping[str, Any]],
    actor_id: str,
    after_sequence: int,
    through_sequence: int,
) -> list[dict[str, Any]]:
    facts = []
    for event in events:
        if not (after_sequence < int(event["sequence"]) <= through_sequence):
            continue
        if event.get("kind") not in ORDINARY_BOUNDARY_KINDS:
            continue
        if event.get("scope") != "world" and event.get("owner_actor_id") != actor_id:
            continue
        # Metadata only: never expose another actor's private inventory payload.
        facts.append(
            {
                "event_id": event["event_id"],
                "kind": event["kind"],
                "tick": event["tick"],
                "scope": event["scope"],
                "owner_actor_id": event.get("owner_actor_id"),
            }
        )
    return facts


def classify_consecutive_settle_failure(
    *,
    actor_id: str,
    settlements: Sequence[Mapping[str, Any]],
    events: Sequence[Mapping[str, Any]],
) -> dict[str, Any] | None:
    """Flag the current identical non-completed settlement tail."""

    if not settlements:
        return None

    def failure_key(event: Mapping[str, Any]) -> tuple[Any, Any, Any]:
        payload = event.get("payload", {})
        return (
            payload.get("candidate_signature"),
            payload.get("status"),
            payload.get("reason"),
        )

    tail = _tail_with_key(settlements, failure_key)
    signature, status, reason = failure_key(tail[-1])
    if not isinstance(signature, str) or status == "COMPLETED" or len(tail) < 2:
        return None
    boundary = _ordinary_boundary_facts(
        events=events,
        actor_id=actor_id,
        after_sequence=int(tail[0]["sequence"]),
        through_sequence=int(tail[-1]["sequence"]),
    )
    return _make_alert(
        kind="consecutive_settle_failure",
        owner_actor_id=actor_id,
        severity="attention",
        first_step=int(tail[0]["tick"]),
        last_step=int(tail[-1]["tick"]),
        count=len(tail),
        summary_code="IDENTICAL_NON_COMPLETED_SETTLEMENT_TAIL",
        evidence_event_ids=_event_ids(tail, boundary),
        details={
            "candidate_signature": signature,
            "status": status,
            "reason": reason,
            "ordinary_new_evidence_boundary_facts": boundary,
            "target_private_inventory_read": False,
        },
    )


def _material_resources_by_domain(
    selected_pack: Mapping[str, Any],
) -> dict[str, list[str]]:
    mapping: dict[str, set[str]] = {}
    seeds = selected_pack.get("values", {}).get("knowledge_seeds_by_actor", {})
    for rows in seeds.values():
        for row in rows:
            spec = row.get("physical_spec", {})
            resource = spec.get("resource")
            if spec.get("operation") != "consume_resource" or not isinstance(resource, str):
                continue
            for domain in row.get("supports_domains", []):
                mapping.setdefault(str(domain), set()).add(resource)
    return {domain: sorted(resources) for domain, resources in sorted(mapping.items())}


def _actor_has_source_bound_consume_knowledge(
    *,
    knowledge_items: Sequence[Mapping[str, Any]],
    actor_account_id: str,
    resource: str,
) -> tuple[bool, list[str]]:
    matches = []
    for row in knowledge_items:
        spec = row.get("physical_spec", {})
        if (
            spec.get("operation") == "consume_resource"
            and spec.get("resource") == resource
            and spec.get("source_account_id") == actor_account_id
        ):
            matches.append(str(row.get("knowledge_id")))
    return bool(matches), matches


def _current_has_source_bound_consume_candidate(
    *,
    generated_event: Mapping[str, Any] | None,
    actor_account_id: str,
    resource: str,
) -> tuple[bool, list[str]]:
    if generated_event is None:
        return False, []
    payload = generated_event.get("payload", {})
    matches = []
    for signature, spec in payload.get("candidate_physical_commitments", {}).items():
        if (
            spec.get("operation") == "consume_resource"
            and spec.get("resource") == resource
            and spec.get("source_account_id") == actor_account_id
        ):
            matches.append(str(signature))
    return bool(matches), sorted(matches)


def classify_held_resource_symptoms(
    *,
    actor_id: str,
    alive: bool,
    actor_account_id: str,
    active_goals: Sequence[Mapping[str, Any]],
    balances: Mapping[str, int],
    resources_by_domain: Mapping[str, Sequence[str]],
    knowledge_items: Sequence[Mapping[str, Any]],
    generated_event: Mapping[str, Any] | None,
    settlement_event: Mapping[str, Any] | None,
    selected_pack_content_sha256: str,
    supporting_event_ids: Sequence[str],
    step: int,
) -> list[dict[str, Any]]:
    """Classify held material independently from actor knowledge."""

    if not alive:
        return []
    alerts: list[dict[str, Any]] = []
    settlement_payload = (
        {} if settlement_event is None else settlement_event.get("payload", {})
    )
    used_commitment = settlement_payload.get("physical_commitment", {})
    for goal in active_goals:
        domain = str(goal.get("domain"))
        for resource in resources_by_domain.get(domain, []):
            balance = int(balances.get(resource, 0))
            if balance <= 0:
                continue
            resource_used = (
                settlement_payload.get("status") == "COMPLETED"
                and used_commitment.get("source_account_id") == actor_account_id
                and used_commitment.get("resource") == resource
            )
            if resource_used:
                continue
            evidence = _event_ids(
                supporting_event_ids,
                goal,
                settlement_event,
                generated_event,
            )
            base_details = {
                "goal_id": goal.get("goal_id"),
                "goal_domain": domain,
                "estimated_time_to_harm": goal.get("horizon_or_deadline", {}).get(
                    "estimated_time_to_harm"
                ),
                "resource": resource,
                "held_balance_u64": balance,
                "settled_candidate_signature": settlement_payload.get(
                    "candidate_signature"
                ),
                "settled_status": settlement_payload.get("status"),
                "settled_reason": settlement_payload.get("reason"),
                "material_mapping_source": "selected_m4a_pack",
                "selected_pack_content_sha256": selected_pack_content_sha256,
            }
            alerts.append(
                _make_alert(
                    kind="held_resource_unused",
                    owner_actor_id=actor_id,
                    severity="attention",
                    first_step=step,
                    last_step=step,
                    count=1,
                    summary_code="ACTIVE_GOAL_MATERIAL_HELD_NOT_USED",
                    evidence_event_ids=evidence,
                    details=base_details,
                )
            )
            has_knowledge, knowledge_ids = _actor_has_source_bound_consume_knowledge(
                knowledge_items=knowledge_items,
                actor_account_id=actor_account_id,
                resource=resource,
            )
            has_candidate, candidate_signatures = (
                _current_has_source_bound_consume_candidate(
                    generated_event=generated_event,
                    actor_account_id=actor_account_id,
                    resource=resource,
                )
            )
            if not has_knowledge and not has_candidate:
                alerts.append(
                    _make_alert(
                        kind="missing_affordance",
                        owner_actor_id=actor_id,
                        severity="attention",
                        first_step=step,
                        last_step=step,
                        count=1,
                        summary_code="HELD_GOAL_MATERIAL_WITHOUT_SOURCE_BOUND_CONSUME_AFFORDANCE",
                        evidence_event_ids=evidence,
                        details={
                            **base_details,
                            "source_bound_consume_knowledge_ids": knowledge_ids,
                            "source_bound_consume_candidate_signatures": candidate_signatures,
                        },
                    )
                )
    return alerts


def classify_urgent_goal_paused(
    *,
    actor_id: str,
    alive: bool,
    needs: Sequence[Mapping[str, Any]],
    goals: Sequence[Mapping[str, Any]],
    emergency_horizon_ticks: int,
    step: int,
    supporting_event_ids: Sequence[str],
) -> list[dict[str, Any]]:
    if not alive:
        return []
    alerts = []
    goals_by_domain = {str(goal.get("domain")): goal for goal in goals}
    for need in needs:
        horizon = need.get("estimated_time_to_harm")
        if not isinstance(horizon, int) or horizon > emergency_horizon_ticks:
            continue
        domain = str(need.get("domain"))
        goal = goals_by_domain.get(domain)
        if goal is not None and goal.get("status") == "active":
            continue
        alerts.append(
            _make_alert(
                kind="urgent_goal_paused",
                owner_actor_id=actor_id,
                severity="urgent",
                first_step=step,
                last_step=step,
                count=1,
                summary_code="LETHAL_HORIZON_NEED_WITHOUT_MATCHING_ACTIVE_GOAL",
                evidence_event_ids=_event_ids(supporting_event_ids, need, goal),
                details={
                    "need_signal_id": need.get("signal_id"),
                    "domain": domain,
                    "estimated_time_to_harm": horizon,
                    "emergency_horizon_ticks": emergency_horizon_ticks,
                    "goal_id": None if goal is None else goal.get("goal_id"),
                    "goal_status": None if goal is None else goal.get("status"),
                    "goal_transition_reason": (
                        None if goal is None else goal.get("transition_reason")
                    ),
                },
            )
        )
    return alerts


def _account_totals(
    accounts: Sequence[Mapping[str, Any]], resources: Sequence[str]
) -> dict[str, int]:
    return {
        resource: sum(
            int(account.get("balances", {}).get(resource, 0)) for account in accounts
        )
        for resource in resources
    }


def classify_ledger_imbalance(
    *,
    initial_totals: Mapping[str, int],
    current_totals: Mapping[str, int],
    step: int,
    evidence_event_ids: Sequence[str],
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    resources = sorted(set(initial_totals) | set(current_totals))
    residuals = {
        resource: int(current_totals.get(resource, 0))
        - int(initial_totals.get(resource, 0))
        for resource in resources
    }
    max_abs_residual = max((abs(value) for value in residuals.values()), default=0)
    summary = {
        "initial_totals": {key: int(initial_totals.get(key, 0)) for key in resources},
        "current_totals": {key: int(current_totals.get(key, 0)) for key in resources},
        "residuals": residuals,
        "max_abs_residual": max_abs_residual,
    }
    if max_abs_residual == 0:
        return None, summary
    alert = _make_alert(
        kind="ledger_imbalance",
        owner_actor_id=None,
        severity="integrity",
        first_step=step,
        last_step=step,
        count=sum(1 for value in residuals.values() if value != 0),
        summary_code="PER_RESOURCE_WORLD_ACCOUNT_TOTAL_RESIDUAL_NONZERO",
        evidence_event_ids=_event_ids(evidence_event_ids),
        details=summary,
    )
    return alert, summary


def _event_metadata(event: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "event_id": event["event_id"],
        "kind": event["kind"],
        "tick": event["tick"],
        "scope": event["scope"],
        "owner_actor_id": event.get("owner_actor_id"),
        "parent_event_ids": deepcopy(event.get("parent_event_ids", [])),
    }


def classify_death_chain(
    *,
    death_event: Mapping[str, Any],
    events_by_id: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    payload = death_event.get("payload", {})
    transition_id = payload.get("body_transition_event_id")
    transition = events_by_id.get(transition_id)
    direct_ids = _event_ids(death_event.get("parent_event_ids", []))
    transition_parent_ids = (
        [] if transition is None else _event_ids(transition.get("parent_event_ids", []))
    )
    legal_ancestry_ids = _event_ids(direct_ids, transition_parent_ids)
    legal_ancestry = [
        _event_metadata(events_by_id[event_id])
        for event_id in legal_ancestry_ids
        if event_id in events_by_id
    ]
    transition_payload = {} if transition is None else transition.get("payload", {})
    details = {
        "actor_died": {
            "event_id": death_event["event_id"],
            "reason": payload.get("reason"),
            "direct_cause": payload.get("direct_cause"),
            "body_transition_event_id": transition_id,
            "parent_event_ids": deepcopy(death_event.get("parent_event_ids", [])),
        },
        "body_transition": (
            None
            if transition is None
            else {
                "event_id": transition["event_id"],
                "parent_event_ids": deepcopy(transition.get("parent_event_ids", [])),
                "before_channels": deepcopy(transition_payload.get("before_channels")),
                "after_channels": deepcopy(transition_payload.get("after_channels")),
                "causes": deepcopy(transition_payload.get("causes", [])),
            }
        ),
        "legal_parent_ancestry": legal_ancestry,
    }
    evidence = _event_ids(death_event, transition, legal_ancestry)
    return _make_alert(
        kind="death_chain",
        owner_actor_id=str(payload.get("actor_id") or death_event.get("actor_id")),
        severity="terminal",
        first_step=int(death_event["tick"]),
        last_step=int(death_event["tick"]),
        count=1,
        summary_code="AUTHORITATIVE_ACTOR_DEATH_CAUSAL_CHAIN",
        evidence_event_ids=evidence,
        details=details,
    )


def classify_death_chains_at_step(
    *,
    events: Sequence[Mapping[str, Any]],
    step: int,
) -> list[dict[str, Any]]:
    events_by_id = {event["event_id"]: event for event in events}
    return [
        classify_death_chain(
            death_event=event,
            events_by_id=events_by_id,
        )
        for event in events
        if event.get("kind") == "actor_died" and event.get("tick") == step
    ]


def _diagnostics_for_frame(
    *,
    engine: EcosystemEngine,
    resources: Sequence[str],
    initial_totals: Mapping[str, int],
    world_initialized_event_id: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    state = engine.state
    events = engine.journal.events
    step = engine.current_tick
    selected_pack = state["resident_agency"]["selected_pack"]
    pack_hash = str(selected_pack["content_sha256"])
    resources_by_domain = _material_resources_by_domain(selected_pack)
    emergency_horizon = int(
        selected_pack["values"]["goal_policy"]["emergency_horizon_ticks"]
    )
    alerts: list[dict[str, Any]] = []
    for actor_id, actor in sorted(state["actors"].items()):
        agency = state["resident_agency"]["actors"][actor_id]
        account = state["accounts"][actor["account_id"]]
        settlements = [
            event
            for event in events
            if event.get("kind") == "action_settled"
            and event.get("actor_id") == actor_id
            and int(event["tick"]) <= step
        ]
        repeated = classify_repeated_action(
            actor_id=actor_id,
            alive=bool(actor["alive"]),
            settlements=settlements,
        )
        if repeated is not None:
            alerts.append(repeated)
        failure = classify_consecutive_settle_failure(
            actor_id=actor_id,
            settlements=settlements,
            events=events,
        )
        if failure is not None:
            alerts.append(failure)
        generated = _latest_at_step(
            events,
            kind="candidates_generated",
            actor_id=actor_id,
            step=step,
        )
        settlement = _latest_at_step(
            events,
            kind="action_settled",
            actor_id=actor_id,
            step=step,
        )
        need_event = _latest_at_step(
            events,
            kind="need_signals_derived",
            actor_id=actor_id,
            step=step,
        )
        goal_event = _latest_at_step(
            events,
            kind="goal_transitioned",
            actor_id=actor_id,
            step=step,
        )
        supporting_ids = _event_ids(need_event, goal_event, generated, settlement)
        active_goals = [
            goal for goal in agency["goals"] if goal.get("status") == "active"
        ]
        alerts.extend(
            classify_held_resource_symptoms(
                actor_id=actor_id,
                alive=bool(actor["alive"]),
                actor_account_id=actor["account_id"],
                active_goals=active_goals,
                balances=account["balances"],
                resources_by_domain=resources_by_domain,
                knowledge_items=agency["knowledge_items"],
                generated_event=generated,
                settlement_event=settlement,
                selected_pack_content_sha256=pack_hash,
                supporting_event_ids=supporting_ids,
                step=step,
            )
        )
        alerts.extend(
            classify_urgent_goal_paused(
                actor_id=actor_id,
                alive=bool(actor["alive"]),
                needs=agency["need_signals"],
                goals=agency["goals"],
                emergency_horizon_ticks=emergency_horizon,
                step=step,
                supporting_event_ids=supporting_ids,
            )
        )

    current_totals = _account_totals(list(state["accounts"].values()), resources)
    imbalance, conservation = classify_ledger_imbalance(
        initial_totals=initial_totals,
        current_totals=current_totals,
        step=step,
        evidence_event_ids=[world_initialized_event_id, events[-1]["event_id"]],
    )
    if imbalance is not None:
        alerts.append(imbalance)
    events_by_id = {event["event_id"]: event for event in events}
    alerts.extend(classify_death_chains_at_step(events=events, step=step))

    known_ids = set(events_by_id)
    for alert in alerts:
        if set(alert) != ALERT_FIELDS:
            raise ValueError("diagnostic fields drifted")
        if not set(alert["evidence_event_ids"]).issubset(known_ids):
            raise ValueError("diagnostic cites evidence outside the replayed journal")
    alerts.sort(
        key=lambda row: (
            row["kind"],
            "" if row["owner_actor_id"] is None else row["owner_actor_id"],
            row["diagnostic_id"],
        )
    )
    return alerts, conservation


def _resident_row(
    *,
    engine: EcosystemEngine,
    actor_id: str,
    step: int,
    resources: Sequence[str],
) -> list[Any]:
    state = engine.state
    events = engine.journal.events
    actor = state["actors"][actor_id]
    body = state["resident_body"]["actors"][actor_id]
    agency = state["resident_agency"]["actors"][actor_id]
    learning = state["resident_learning"]["actors"][actor_id]
    account = state["accounts"][actor["account_id"]]
    action = _latest_at_step(
        events,
        kind="action_settled",
        actor_id=actor_id,
        step=step,
    )
    generated = _latest_at_step(
        events,
        kind="candidates_generated",
        actor_id=actor_id,
        step=step,
    )
    candidates = [] if generated is None else generated["payload"].get("candidates", [])
    beliefs = [
        rule
        for rule in learning["rules"].values()
        if rule.get("epistemic_kind") == "symbolic_belief"
    ]
    scene_id = actor.get("space_id") or actor["location_id"]
    return [
        scene_id,
        None if action is None else action["payload"].get("operation"),
        None if action is None else action["payload"].get("status"),
        actor["alive"],
        actor.get("death_tick"),
        actor.get("death_reason"),
        [body["channels"][channel] for channel in BODY_CHANNELS],
        _active_domain(agency["need_signals"]),
        _active_domain(agency["goals"]),
        [
            len(agency["need_signals"]),
            len(agency["goals"]),
            len(candidates),
            len(agency["knowledge_items"]),
            len(beliefs),
        ],
        [account["balances"].get(resource, 0) for resource in resources],
    ]


def _frame(
    *,
    engine: EcosystemEngine,
    account_ids: Sequence[str],
    resources: Sequence[str],
    initial_totals: Mapping[str, int],
    world_initialized_event_id: str,
) -> list[Any]:
    state = engine.state
    events = engine.journal.events
    step = engine.current_tick
    actor_ids = sorted(state["actors"])
    head = events[-1]
    state_hash = sha256_json(state)
    diagnostics, conservation = _diagnostics_for_frame(
        engine=engine,
        resources=resources,
        initial_totals=initial_totals,
        world_initialized_event_id=world_initialized_event_id,
    )
    ledger = [
        [state["accounts"][account_id]["balances"].get(resource, 0) for resource in resources]
        for account_id in account_ids
    ]
    claim_count = sum(
        1
        for event in events
        if event.get("scope") == "world" and event.get("kind") in CLAIM_KINDS
    )
    alive_count = sum(1 for actor in state["actors"].values() if actor["alive"])
    source = {
        "config_hash": sha256_json(engine.config),
        "head_sequence": head["sequence"],
        "head_event_id": head["event_id"],
        "head_event_hash": head["event_hash"],
        "state_hash": state_hash,
    }
    # Slots 0-6 stay compatible with the protected presentation.  V3 appends
    # full source, Python diagnostics, and conservation at slots 7-9.
    return [
        step,
        head["sequence"],
        state_hash[:12],
        [
            _resident_row(
                engine=engine,
                actor_id=actor_id,
                step=step,
                resources=resources,
            )
            for actor_id in actor_ids
        ],
        ledger,
        claim_count,
        alive_count,
        source,
        diagnostics,
        conservation,
    ]


def _replay_at_step(
    *,
    config: Mapping[str, Any],
    events: Iterable[Mapping[str, Any]],
    step: int,
) -> EcosystemEngine:
    prefix = [deepcopy(event) for event in events if event["tick"] <= step]
    return EcosystemEngine.from_events(deepcopy(dict(config)), prefix)


def _resource_and_account_axes(
    world_event: Mapping[str, Any],
) -> tuple[list[str], list[str], dict[str, int]]:
    accounts = world_event["payload"]["accounts"]
    resources_present = {
        str(resource)
        for account in accounts
        for resource in account.get("balances", {})
    }
    resources = [resource for resource in PREFERRED_RESOURCES if resource in resources_present]
    resources.extend(sorted(resources_present - set(resources)))
    account_ids = sorted(str(account["account_id"]) for account in accounts)
    return resources, account_ids, _account_totals(accounts, resources)


def build_trace(*, max_step: int, template_sha256: str) -> dict[str, Any]:
    if max_step < 21 or max_step > 200:
        raise ValueError("max_step must be between 21 and 200")
    fixture = create_resident_parent_joint_fixture()
    engine = fixture.engine
    template_events = list(engine.journal.events)
    world_event = next(event for event in template_events if event["kind"] == "world_initialized")
    resources, account_ids, initial_totals = _resource_and_account_axes(world_event)

    def capture(selected: EcosystemEngine) -> list[Any]:
        return _frame(
            engine=selected,
            account_ids=account_ids,
            resources=resources,
            initial_totals=initial_totals,
            world_initialized_event_id=world_event["event_id"],
        )

    frames = [
        capture(
            _replay_at_step(
                config=engine.config,
                events=template_events,
                step=step,
            )
        )
        for step in range(0, engine.current_tick + 1)
    ]
    print(f"captured bootstrap steps 0-{engine.current_tick}", flush=True)
    terminal_reason = None
    while engine.current_tick < max_step:
        engine.advance(1)
        frames.append(capture(engine))
        if engine.current_tick % 5 == 0:
            print(
                f"computed step {engine.current_tick}; "
                f"alive={frames[-1][6]}; events={len(engine.journal.events)}",
                flush=True,
            )
        if frames[-1][6] == 0:
            terminal_reason = "all_residents_dead"
            break
    people = [
        [
            actor_id,
            engine.state["actors"][actor_id]["display_name"],
            engine.state["actors"][actor_id]["stage"],
        ]
        for actor_id in sorted(engine.state["actors"])
    ]
    diagnostic_counts = {kind: 0 for kind in ALERT_KINDS}
    for frame in frames:
        for alert in frame[8]:
            diagnostic_counts[alert["kind"]] += 1
    return {
        "schema_version": SCHEMA_VERSION,
        "calculation_mode": CALCULATION_MODE,
        "view": "audit",
        "actor_scope": "all",
        "write_authority": False,
        "authorization_effect": "none",
        "acceptance_status": "PRE_CALIBRATION_REMEDIATION_CANDIDATE_NOT_PRODUCT_ACCEPTANCE",
        "template_sha256": template_sha256,
        "requested_max_step": max_step,
        "terminal_step": frames[-1][0],
        "terminal_reason": terminal_reason,
        "people": people,
        "body": list(BODY_CHANNELS),
        "counts": list(COUNT_CHANNELS),
        "resources": resources,
        "accounts": account_ids,
        "initial_resource_totals": initial_totals,
        "diagnostic_kinds": list(ALERT_KINDS),
        "diagnostic_summary": diagnostic_counts,
        "frames": frames,
    }


def _replace_data(html: str, data: Mapping[str, Any]) -> str:
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    block = f"{DATA_START}\nvar D={encoded};\n{DATA_END}"
    if DATA_START not in html or DATA_END not in html:
        raise ValueError("template has no protected Owner data markers")
    start = html.index(DATA_START)
    end = html.index(DATA_END, start) + len(DATA_END)
    return f"{html[:start]}{block}{html[end:]}"


DIAGNOSTIC_CSS = r"""
/* OWNER_DIAGNOSTICS_CSS_V1 */
.diagnostic-deck{margin:14px 0;border-color:#765f35;background:linear-gradient(145deg,#18160f,#101b17)}
.diagnostic-title{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}.diagnostic-title h2{margin:0}.diagnostic-boundary{color:var(--amber);font-weight:800;text-align:right}
.diagnostic-summary{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:7px;margin:12px 0}.diagnostic-summary span{border:1px solid var(--line);border-radius:9px;padding:7px;overflow-wrap:anywhere}.diagnostic-summary b{display:block;color:var(--amber);font-size:18px}
.diagnostic-cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.diagnostic-card{border:1px solid #765f35;border-left:3px solid var(--amber);border-radius:10px;background:#111812;padding:10px;text-align:left;cursor:pointer;min-height:112px}.diagnostic-card[data-severity="urgent"],.diagnostic-card[data-severity="terminal"],.diagnostic-card[data-severity="integrity"]{border-left-color:var(--red)}.diagnostic-card:hover,.diagnostic-card:focus-visible{outline:2px solid var(--cyan);outline-offset:2px}.diagnostic-card strong,.diagnostic-card small{display:block}.diagnostic-card small{color:var(--muted);margin-top:4px;overflow-wrap:anywhere}.diagnostic-empty{color:var(--muted);border:1px dashed var(--line);border-radius:10px;padding:12px}.diagnostic-foot{margin:10px 0 0;color:var(--muted);font-size:12px}
@media(max-width:960px){.diagnostic-summary{grid-template-columns:repeat(4,1fr)}.diagnostic-cards{grid-template-columns:repeat(2,1fr)}}
@media(max-width:620px){.diagnostic-title{display:block}.diagnostic-boundary{text-align:left;margin-top:6px}.diagnostic-summary{grid-template-columns:repeat(2,1fr)}.diagnostic-cards{grid-template-columns:1fr}.diagnostic-card{min-height:44px;overflow-wrap:anywhere}}
""".strip()

DIAGNOSTIC_HTML = r"""
<!-- OWNER_DIAGNOSTICS_DECK_V1 -->
<section class="panel diagnostic-deck" id="diagnosticDeck" aria-label="异常诊断，只读，全员审计视角">
  <div class="diagnostic-title"><div><p class="kicker">异常诊断 / READ ONLY / AUDIT-ONLY</p><h2>权威轨迹异常诊断</h2></div><div class="diagnostic-boundary">校准前修复候选 · 非产品验收结论</div></div>
  <div id="diagnostics" aria-live="polite"></div>
</section>
""".strip()

DIAGNOSTIC_JS = r"""
/* OWNER_DIAGNOSTICS_JS_V1 */
var diagnosticNames={repeated_action:"重复动作",held_resource_unused:"资源在手未使用",missing_affordance:"缺少可供性",urgent_goal_paused:"紧迫目标暂停",consecutive_settle_failure:"连续结算失败",ledger_imbalance:"账本差额",death_chain:"死亡链"};
function diagnosticLocation(id){for(var i=0;i<FRAMES.length;i++){var alerts=FRAMES[i][8]||[];for(var j=0;j<alerts.length;j++){if(alerts[j].diagnostic_id===id)return{frameIndex:i,alert:alerts[j]}}}return null}
function selectDiagnostic(id){var found=diagnosticLocation(id);if(!found)return null;stop();index=found.frameIndex;if(found.alert.owner_actor_id){for(var i=0;i<D.people.length;i++){if(D.people[i][0]===found.alert.owner_actor_id){selected=i;break}}selectedScene=person(FRAMES[index],selected).scene}render();var deck=$("diagnosticDeck");if(deck&&typeof deck.scrollIntoView==="function")deck.scrollIntoView({block:"start"});return{frameIndex:index,actorId:found.alert.owner_actor_id,diagnosticId:id}}
function diagnosticDetail(alert){var d=alert.details||{},parts=[];if(d.candidate_signature)parts.push("signature="+d.candidate_signature);if(d.goal_domain)parts.push("Goal="+d.goal_domain);if(d.resource)parts.push("resource="+d.resource+" / held="+d.held_balance_u64);if(d.reason)parts.push("reason="+d.reason);if(d.settled_reason)parts.push("reason="+d.settled_reason);if(d.estimated_time_to_harm!=null)parts.push("harm horizon="+d.estimated_time_to_harm);if(d.actor_died)parts.push("cause="+d.actor_died.direct_cause);return parts.join(" · ")||"详情由 Python 权威诊断器生成"}
function renderDiagnostics(f){var alerts=f[8]||[],conservation=f[9]||{max_abs_residual:0},summary=D.diagnostic_summary||{},summaryHtml=(D.diagnostic_kinds||[]).map(function(kind){return '<span><b>'+esc(summary[kind]||0)+'</b>'+esc(diagnosticNames[kind]||kind)+'</span>'}).join(""),cards=alerts.map(function(alert){var owner=alert.owner_actor_id||"WORLD",steps=alert.first_step===alert.last_step?"S"+alert.last_step:"S"+alert.first_step+"–S"+alert.last_step,evidence=(alert.evidence_event_ids||[]).slice(0,3).join(", ")||"无";return '<button type="button" class="diagnostic-card" data-diagnostic-id="'+esc(alert.diagnostic_id)+'" data-severity="'+esc(alert.severity)+'"><strong>'+esc(diagnosticNames[alert.kind]||alert.kind)+' · '+esc(alert.severity)+'</strong><small>'+esc(owner)+' · '+esc(steps)+' · count '+esc(alert.count)+'</small><small>'+esc(alert.summary_code)+'</small><small>'+esc(diagnosticDetail(alert))+'</small><small>evidence '+esc(evidence)+'</small></button>'}).join("");$("diagnostics").innerHTML='<div class="diagnostic-summary">'+summaryHtml+'</div><div class="diagnostic-cards">'+(cards||'<div class="diagnostic-empty">当前帧没有诊断事件；这不构成产品验收 PASS。账本最大绝对差额 '+esc(conservation.max_abs_residual||0)+'</div>')+'</div><p class="diagnostic-foot">write_authority=false · authorization_effect=none · 浏览器仅渲染 Python 已计算结果，不生成阈值或世界事实。</p>';Array.prototype.forEach.call(document.querySelectorAll("[data-diagnostic-id]"),function(button){button.onclick=function(){selectDiagnostic(button.getAttribute("data-diagnostic-id"))}})}
(typeof globalThis!=="undefined"?globalThis:window).MCSKOwnerDiagnostics=Object.freeze({selectDiagnostic:selectDiagnostic,diagnosticLocation:diagnosticLocation,getCurrent:function(){return{frameIndex:index,actorId:D.people[selected][0],step:FRAMES[index][0]}}});
""".strip()


def _inject_diagnostics(html: str) -> str:
    if any(
        marker in html
        for marker in (
            DIAGNOSTIC_CSS_MARKER,
            DIAGNOSTIC_HTML_MARKER,
            DIAGNOSTIC_JS_MARKER,
        )
    ):
        raise ValueError("template already contains diagnostics preview markup")
    if "<div class=\"layout\">" not in html:
        raise ValueError("template layout anchor is missing")
    if "renderLedger(f);renderTimeline()}" not in html:
        raise ValueError("template render anchor is missing")
    script_anchor = "Array.prototype.forEach.call(document.querySelectorAll(\"#intervals button\")"
    if script_anchor not in html:
        raise ValueError("template interaction anchor is missing")
    selected = html.replace("</style>", f"{DIAGNOSTIC_CSS}\n</style>", 1)
    selected = selected.replace(
        '<div class="layout">',
        f"{DIAGNOSTIC_HTML}\n<div class=\"layout\">",
        1,
    )
    selected = selected.replace(
        "renderLedger(f);renderTimeline()}",
        "renderLedger(f);renderTimeline();renderDiagnostics(f)}",
        1,
    )
    return selected.replace(script_anchor, f"{DIAGNOSTIC_JS}\n{script_anchor}", 1)


def _resolve_build_paths(
    *,
    template: Path,
    output: Path,
    replace_preview: bool,
) -> tuple[Path, Path]:
    selected_template = template.resolve()
    selected_output = output.resolve()
    protected = (APP_ROOT / PROTECTED_FILENAME).resolve()
    if selected_template != protected:
        raise ValueError("--template must name the protected Owner baseline")
    if not selected_template.is_file():
        raise FileNotFoundError("protected Owner template does not exist")
    if selected_output == selected_template or selected_output == protected:
        raise ValueError("diagnostics output must never overwrite the protected Owner HTML")
    if selected_output.parent != APP_ROOT.resolve() or not selected_output.name.startswith(
        PREVIEW_PREFIX
    ):
        raise ValueError("diagnostics output must be an isolated fixed_scene_v2 preview")
    if selected_output.suffix.lower() != ".html":
        raise ValueError("diagnostics preview output must be HTML")
    if selected_output.exists() and not replace_preview:
        raise FileExistsError("diagnostics preview already exists; explicit preview replace required")
    if replace_preview and not selected_output.name.startswith(PREVIEW_PREFIX):
        raise ValueError("replace is authorized only for diagnostics previews")
    return selected_template, selected_output


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-step", type=int, default=100)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--replace-preview", action="store_true")
    arguments = parser.parse_args(argv)
    template, output = _resolve_build_paths(
        template=arguments.template,
        output=arguments.output,
        replace_preview=arguments.replace_preview,
    )
    before_hash = _file_sha256(template)
    if before_hash != PROTECTED_SHA256:
        raise ValueError("protected Owner template hash differs from the frozen T0 baseline")
    trace = build_trace(max_step=arguments.max_step, template_sha256=before_hash)
    html = template.read_text(encoding="utf-8")
    generated = _inject_diagnostics(_replace_data(html, trace))
    output.write_text(generated, encoding="utf-8", newline="\n")
    after_hash = _file_sha256(template)
    if after_hash != before_hash:
        raise RuntimeError("protected Owner template changed during preview generation")
    print(
        f"wrote isolated preview {output} with {len(trace['frames'])} frames; "
        f"terminal={trace['terminal_reason']}@{trace['terminal_step']}; "
        f"protected_sha256={after_hash}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
