"""Strict, source-bound game read v2 projection for resident reference worlds.

Unlike ``game_read.py``, this module consumes the frozen config-v10 world or
the explicitly integrated config-v13 parent world and produces separate
public, self, and audit DTO variants.  It is a pure read
adapter: no function writes the engine, reducer, journal, parameter packs, or
recognizers.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from copy import deepcopy
import re
from typing import Any

from .canonical import sha256_json
from .errors import ContractViolation
from .journal import EventJournal
from .model import validate_config
from .resident_action import (
    ACTOR_PRIVATE_STATE,
    OBSERVATION_CLAIM_BELIEF,
    READ_ONLY_INFERENCE,
    UNKNOWN_REDACTED,
    WORLD_SETTLED_FACT,
)
from .resident_body import CALIBRATION_MODE, HOLDOUT_MODE
from .resident_joint_fixture import (
    PACK_KINDS,
    RESIDENT_GAME_EXECUTION_SCHEMA_VERSION,
    RESIDENT_GAME_INTEGRATION_SCHEMA_VERSION,
    RESIDENT_GAME_PARAMETER_PACK_SCHEMA_VERSION,
    RESIDENT_PARENT_GAME_EXECUTION_SCHEMA_VERSION,
    RESIDENT_PARENT_GAME_INTEGRATION_SCHEMA_VERSION,
    RESIDENT_PARENT_GAME_PARAMETER_PACK_SCHEMA_VERSION,
)
from .resident_relation import (
    RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
    RESIDENT_RELATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
    build_relation_read_projection,
)
from .resident_coordination import (
    PACK_KIND_CERTIFICATE_WINDOW as PACK_KIND_COORDINATION_CERTIFICATE_WINDOW,
    build_coordination_read_projection,
)
from .resident_parent import (
    RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
    RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
    RESIDENT_PARENT_PROJECTION_SCHEMA_VERSION,
)
from .resident_threat import build_threat_read_projection
from .state import StateReducer


GAME_READ_V2_SCHEMA_VERSION = "mcsk-game-read-v2"
GAME_PROJECTION_V2_VERSION = "mcsk-game-projection-v2"
GAME_READ_V2_REQUEST_SCHEMA_VERSION = "mcsk-game-read-view-request-v2"
GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION = "mcsk-game-read-authorization-v2"
GAME_READ_V2_EVIDENCE_PAGE_SCHEMA_VERSION = "mcsk-game-evidence-page-v2"
GAME_READ_V2_EVIDENCE_DETAIL_SCHEMA_VERSION = "mcsk-game-evidence-detail-v2"
GAME_READ_V2_PROJECTION_BATCH_SCHEMA_VERSION = (
    "mcsk-game-read-projection-batch-v1"
)

PUBLIC_EXPLANATION_SCHEMA_VERSION = "mcsk-resident-explanation-public-v1"
SELF_EXPLANATION_SCHEMA_VERSION = "mcsk-resident-explanation-self-v1"
AUDIT_EXPLANATION_SCHEMA_VERSION = "mcsk-resident-explanation-audit-v1"
PUBLIC_EVIDENCE_SCHEMA_VERSION = "mcsk-evidence-public-v1"
SELF_EVIDENCE_SCHEMA_VERSION = "mcsk-evidence-self-v1"
AUDIT_EVIDENCE_SCHEMA_VERSION = "mcsk-evidence-audit-v1"
UNKNOWN_EVIDENCE_SCHEMA_VERSION = "mcsk-evidence-unknown-redacted-v1"

MAX_JSON_SAFE_INTEGER = (1 << 53) - 1
_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_VIEWS = frozenset({"public", "self", "audit"})

_REQUEST_FIELDS = frozenset(
    {"schema_version", "view", "actor_scope", "authorization", "source", "approved_pack_refs"}
)
_AUTHORIZATION_FIELDS = frozenset(
    {"schema_version", "authorization_id", "view", "actor_scope", "grant_source"}
)
_SOURCE_FIELDS = frozenset(
    {"config_hash", "head_sequence", "head_event_id", "head_event_hash", "state_hash"}
)
_PACK_REF_FIELDS = frozenset(
    {"pack_kind", "pack_id", "pack_version", "packet_id", "status", "content_sha256"}
)
_PACK_FIELDS = frozenset(
    {
        "schema_version",
        "pack_kind",
        "pack_id",
        "pack_version",
        "packet_id",
        "owner",
        "status",
        "source",
        "preregistration",
        "values",
        "content_sha256",
    }
)
_CONTRACT_FIELDS = frozenset({"schema_version", "parameter_registries", "execution"})
_EXECUTION_FIELDS = frozenset(
    {
        "schema_version",
        "mode",
        "fixture_set_id",
        "seed",
        "actor_count",
        "observation_window_ticks",
        "tolerance_u64",
        "stop_rule",
        "pack_refs",
    }
)
_SNAPSHOT_FIELDS = frozenset(
    {
        "schema_version",
        "projection_version",
        "run_id",
        "view",
        "actor_scope",
        "authorization_id",
        "approved_pack_refs",
        "source",
        "as_of_world_step",
        "world",
        "residents",
        "evidence_index",
        "recognizers",
    }
)
_RESIDENT_FIELDS = frozenset(
    {
        "actor_id",
        "display_name",
        "alive",
        "stage",
        "current_scene_id",
        "public_action",
        "explanation",
    }
)
_PUBLIC_EXPLANATION_FIELDS = frozenset(
    {"schema_version", "actor_id", "action_or_wait", "settlement", "why_status", "public_evidence_refs"}
)
_SELF_EXPLANATION_FIELDS = frozenset(
    set(_PUBLIC_EXPLANATION_FIELDS)
    | {
        "body",
        "needs",
        "goals",
        "candidates",
        "selected",
        "unselected",
        "knowledge",
        "beliefs",
        "relations",
        "private_evidence_refs",
    }
)
_AUDIT_EXPLANATION_FIELDS = frozenset(
    set(_SELF_EXPLANATION_FIELDS)
    | {"owner_actor_id", "causal_chain", "audit_evidence_refs", "unknowns"}
)
_WORLD_FIELDS = frozenset(
    {"selected_scene_id", "scenes", "public_actions", "resource_ledger", "public_claims"}
)
_SCENE_FIELDS = frozenset(
    {
        "scene_id",
        "display_name",
        "scene_type",
        "parent_scene_id",
        "exit_scene_ids",
        "occupant_actor_ids",
    }
)
_PUBLIC_ACTION_FIELDS = frozenset(
    {"operation", "status", "reason", "world_step", "event_id", "target_actor_id"}
)
_RESOURCE_ACCOUNT_FIELDS = frozenset(
    {"account_id", "account_kind", "owner_id", "location_id", "balances"}
)
_PUBLIC_CLAIM_FIELDS = frozenset(
    {
        "claim_event_id",
        "claimant_actor_id",
        "world_step",
        "statement",
        "truth_status",
        "source_event_ids",
    }
)
_EVIDENCE_INDEX_FIELDS = frozenset(
    {"visible_record_count", "partition_counts", "head_sequence", "head_state_hash"}
)
_RECOGNIZER_FIELDS = frozenset(
    {"recognizer_id", "display_name", "status", "source_event_ids", "write_authority"}
)
_EVIDENCE_DETAIL_FIELDS = frozenset(
    {
        "schema_version",
        "projection_version",
        "run_id",
        "view",
        "actor_scope",
        "authorization_id",
        "source",
        "record",
    }
)
_EVIDENCE_RECORD_COMMON_FIELDS = frozenset(
    {
        "schema_version",
        "evidence_id",
        "sequence",
        "tick",
        "kind",
        "semantic_partition",
        "source_event_ids",
        "payload_sha256",
    }
)
_PUBLIC_EVIDENCE_RECORD_FIELDS = frozenset(
    set(_EVIDENCE_RECORD_COMMON_FIELDS) | {"public_summary"}
)
_SELF_EVIDENCE_RECORD_FIELDS = frozenset(
    set(_EVIDENCE_RECORD_COMMON_FIELDS) | {"owner_actor_id", "self_detail"}
)
_AUDIT_EVIDENCE_RECORD_FIELDS = frozenset(
    set(_EVIDENCE_RECORD_COMMON_FIELDS)
    | {"scope", "owner_actor_id", "phase", "audit_payload"}
)
_PUBLIC_EVIDENCE_SUMMARY_FIELDS = frozenset(
    {
        "actor_id",
        "status",
        "reason",
        "contact_outcome",
        "response_kind",
        "proposal_id",
        "transition",
        "outcome_kind",
        "authorization_effect",
    }
)
_BATCH_SNAPSHOT_JOB_FIELDS = frozenset({"run_id", "request"})
_BATCH_EVIDENCE_DETAIL_JOB_FIELDS = frozenset(
    {"run_id", "request", "evidence_id"}
)
_PROJECTION_BATCH_FIELDS = frozenset(
    {
        "schema_version",
        "projection_version",
        "source",
        "snapshots",
        "evidence_details",
        "batch_hash",
    }
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _exact(value: Any, fields: frozenset[str], label: str) -> Mapping[str, Any]:
    _require(isinstance(value, Mapping), f"{label} must be an object")
    _require(frozenset(value) == fields, f"{label} fields must be exact: {sorted(fields)}")
    return value


def _identifier(value: Any, label: str) -> str:
    _require(
        isinstance(value, str) and bool(value) and value == value.strip(),
        f"{label} must be a non-empty canonical string",
    )
    return value


def _u64(value: Any, label: str) -> int:
    _require(
        isinstance(value, int)
        and not isinstance(value, bool)
        and 0 <= value <= MAX_JSON_SAFE_INTEGER,
        f"{label} must be a non-negative JSON-safe integer",
    )
    return value


def _sha256(value: Any, label: str) -> str:
    _require(
        isinstance(value, str) and _SHA256_PATTERN.fullmatch(value) is not None,
        f"{label} must be a lowercase SHA-256",
    )
    return value


def source_for(
    *, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any]
) -> dict[str, Any]:
    _require(bool(events), "game-read-v2 source requires a non-empty event ledger")
    head = events[-1]
    return {
        "config_hash": sha256_json(config),
        "head_sequence": head["sequence"],
        "head_event_id": head["event_id"],
        "head_event_hash": head["event_hash"],
        "state_hash": sha256_json(state),
    }


def validate_integration_contract(contract: Mapping[str, Any]) -> dict[str, Any]:
    selected = deepcopy(dict(_exact(contract, _CONTRACT_FIELDS, "integration contract")))
    lineage_versions = {
        RESIDENT_GAME_INTEGRATION_SCHEMA_VERSION: (
            RESIDENT_GAME_EXECUTION_SCHEMA_VERSION,
            RESIDENT_GAME_PARAMETER_PACK_SCHEMA_VERSION,
        ),
        RESIDENT_PARENT_GAME_INTEGRATION_SCHEMA_VERSION: (
            RESIDENT_PARENT_GAME_EXECUTION_SCHEMA_VERSION,
            RESIDENT_PARENT_GAME_PARAMETER_PACK_SCHEMA_VERSION,
        ),
    }
    _require(selected["schema_version"] in lineage_versions, "resident game integration schema version is unsupported")
    expected_execution_schema, expected_pack_schema = lineage_versions[
        selected["schema_version"]
    ]
    registries = selected["parameter_registries"]
    _require(isinstance(registries, Mapping) and set(registries) == set(PACK_KINDS), "integration registries are incomplete")
    execution = _exact(selected["execution"], _EXECUTION_FIELDS, "integration execution")
    _require(execution["schema_version"] == expected_execution_schema, "integration execution schema is unsupported")
    _require(execution["mode"] in {CALIBRATION_MODE, HOLDOUT_MODE}, "integration execution mode is unknown")
    _identifier(execution["fixture_set_id"], "integration fixture_set_id")
    _u64(execution["seed"], "integration seed")
    _require(execution["actor_count"] == 8, "Packet 8 first gate requires exactly eight actors")
    _require(execution["observation_window_ticks"] == 20, "Packet 8 observation window drifted")
    _require(execution["tolerance_u64"] == 0, "Packet 8 invariant tolerance must be zero")
    _identifier(execution["stop_rule"], "integration stop_rule")
    refs = execution["pack_refs"]
    _require(isinstance(refs, Mapping) and set(refs) == set(PACK_KINDS), "integration pack refs are incomplete")
    expected_status = "CALIBRATION_ONLY" if execution["mode"] == CALIBRATION_MODE else "PROPOSED_FOR_HOLDOUT"
    for kind in PACK_KINDS:
        packs = registries[kind]
        _require(isinstance(packs, list) and len(packs) == 2, f"{kind} registry must contain calibration and holdout packs")
        by_ref: dict[tuple[str, str, str], Mapping[str, Any]] = {}
        for raw_pack in packs:
            pack = _exact(raw_pack, _PACK_FIELDS, f"{kind} pack")
            _require(pack["schema_version"] == expected_pack_schema, f"{kind} pack schema is unsupported")
            _require(pack["pack_kind"] == kind and pack["packet_id"] == "M8", f"{kind} pack identity is invalid")
            digest = pack["content_sha256"]
            _sha256(digest, f"{kind} pack content_sha256")
            without_hash = {key: deepcopy(value) for key, value in pack.items() if key != "content_sha256"}
            _require(sha256_json(without_hash) == digest, f"{kind} pack content hash drifted")
            by_ref[(pack["pack_id"], pack["pack_version"], digest)] = pack
        ref = _exact(refs[kind], _PACK_REF_FIELDS, f"{kind} execution pack ref")
        _require(ref["pack_kind"] == kind and ref["packet_id"] == "M8", f"{kind} execution ref identity is invalid")
        pack = by_ref.get((ref["pack_id"], ref["pack_version"], ref["content_sha256"]))
        _require(pack is not None, f"{kind} execution ref is unknown")
        _require(ref["status"] == pack["status"] == expected_status, f"{kind} pack status/mode mismatch")
        preregistration = pack["preregistration"]
        _require(
            preregistration["mode"] == execution["mode"]
            and preregistration["fixture_set_id"] == execution["fixture_set_id"]
            and preregistration["seeds"] == [execution["seed"]]
            and preregistration["actor_count"] == execution["actor_count"]
            and preregistration["observation_window_ticks"] == execution["observation_window_ticks"]
            and preregistration["tolerance_u64"] == execution["tolerance_u64"]
            and preregistration["stop_rule"] == execution["stop_rule"],
            f"{kind} preregistration differs from execution",
        )
    return selected


def validate_game_read_v2_execution_seed_binding(
    *,
    config: Mapping[str, Any],
    integration_contract: Mapping[str, Any],
) -> None:
    """Fail closed when a parent-v2 M8 execution is not the loaded world.

    The legacy M8-v1 packs predate this cross-contract binding, so their
    historical semantics remain unchanged. Parent-v2 is an integrated
    lineage and must name the exact deterministic seed already committed by
    the authoritative config before a session or projection can begin.
    """

    if (
        integration_contract.get("schema_version")
        != RESIDENT_PARENT_GAME_INTEGRATION_SCHEMA_VERSION
    ):
        return
    execution = integration_contract.get("execution")
    _require(
        isinstance(execution, Mapping),
        "parent M8-v2 execution binding must be an object",
    )
    config_seed = config.get("seed")
    execution_seed = execution.get("seed")
    _u64(config_seed, "parent M8-v2 config seed")
    _u64(execution_seed, "parent M8-v2 execution seed")
    _require(
        execution_seed == config_seed,
        "parent M8-v2 execution seed differs from the authoritative config seed",
    )


def _validate_request(
    request: Mapping[str, Any], *, actor_ids: frozenset[str], contract: Mapping[str, Any]
) -> tuple[str, str, dict[str, Any]]:
    selected = deepcopy(dict(_exact(request, _REQUEST_FIELDS, "game-read-v2 request")))
    _require(selected["schema_version"] == GAME_READ_V2_REQUEST_SCHEMA_VERSION, "game-read-v2 request schema is unsupported")
    view = selected["view"]
    _require(view in _VIEWS, "game-read-v2 view is unknown")
    scope = _identifier(selected["actor_scope"], "actor_scope")
    if view == "public":
        _require(scope == "public", "public view requires public actor scope")
    elif view == "self":
        _require(scope in actor_ids, "self actor scope is unknown")
    else:
        _require(scope == "all", "audit view requires all actor scope")
    authorization = _exact(selected["authorization"], _AUTHORIZATION_FIELDS, "game-read-v2 authorization")
    _require(authorization["schema_version"] == GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION, "authorization schema is unsupported")
    _identifier(authorization["authorization_id"], "authorization_id")
    _identifier(authorization["grant_source"], "grant_source")
    _require(authorization["view"] == view and authorization["actor_scope"] == scope, "authorization does not match view and actor scope")
    _exact(selected["source"], _SOURCE_FIELDS, "game-read-v2 source")
    supplied_refs = selected["approved_pack_refs"]
    expected_refs = contract["execution"]["pack_refs"]
    _require(isinstance(supplied_refs, list) and len(supplied_refs) == len(PACK_KINDS), "approved_pack_refs must cover all M8 packs")
    supplied_by_kind: dict[str, Mapping[str, Any]] = {}
    for raw_ref in supplied_refs:
        ref = _exact(raw_ref, _PACK_REF_FIELDS, "approved pack ref")
        kind = ref["pack_kind"]
        _require(kind in PACK_KINDS and kind not in supplied_by_kind, "approved pack ref kind is unknown or duplicate")
        supplied_by_kind[kind] = ref
    _require(supplied_by_kind == expected_refs, "approved pack refs do not match the execution binding")
    return view, scope, selected


def _validate_source(
    source: Mapping[str, Any], *, config: Mapping[str, Any], events: Sequence[Mapping[str, Any]], state: Mapping[str, Any]
) -> None:
    expected = source_for(config=config, events=events, state=state)
    _validate_source_commitment(source, expected=expected)


def _validate_source_commitment(
    source: Mapping[str, Any], *, expected: Mapping[str, Any]
) -> None:
    for key in _SOURCE_FIELDS:
        if key in {"config_hash", "head_event_hash", "state_hash"}:
            _sha256(source[key], f"source.{key}")
        elif key == "head_sequence":
            _u64(source[key], "source.head_sequence")
        else:
            _identifier(source[key], f"source.{key}")
    _require(dict(source) == expected, "game-read-v2 source does not match the exact ledger/config/state head")


def _validate_inputs(
    *,
    config: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
    request: Mapping[str, Any],
    integration_contract: Mapping[str, Any],
) -> tuple[str, str, dict[str, Any], dict[str, Any]]:
    actor_ids, expected_event_schema, contract = _validate_world_contract(
        config=config,
        state=state,
        integration_contract=integration_contract,
    )
    view, scope, selected_request = _validate_request(
        request, actor_ids=actor_ids, contract=contract
    )
    _validate_source(
        selected_request["source"], config=config, events=events, state=state
    )
    _validate_replay(
        config=config,
        events=events,
        state=state,
        expected_event_schema=expected_event_schema,
    )
    return view, scope, selected_request, contract


def _validate_world_contract(
    *,
    config: Mapping[str, Any],
    state: Mapping[str, Any],
    integration_contract: Mapping[str, Any],
) -> tuple[frozenset[str], str, dict[str, Any]]:
    validate_config(config)
    lineage = {
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION: (
            RESIDENT_RELATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
            RESIDENT_RELATION_EVENT_SCHEMA_VERSION,
            RESIDENT_GAME_INTEGRATION_SCHEMA_VERSION,
        ),
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION: (
            RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION,
            RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
            RESIDENT_PARENT_GAME_INTEGRATION_SCHEMA_VERSION,
        ),
    }
    _require(config.get("schema_version") in lineage, "game-read-v2 supports only config-v10 or parent config-v13")
    expected_state_schema, expected_event_schema, expected_contract_schema = lineage[
        config["schema_version"]
    ]
    _require(state.get("schema_version") == expected_state_schema, "game-read-v2 state lineage differs from config")
    _require(state.get("config_hash") == sha256_json(config), "game-read-v2 state/config hash mismatch")
    contract = validate_integration_contract(integration_contract)
    _require(
        contract["schema_version"] == expected_contract_schema,
        "game-read-v2 integration pack lineage differs from the world config",
    )
    validate_game_read_v2_execution_seed_binding(
        config=config,
        integration_contract=contract,
    )
    actor_ids = frozenset(state.get("actors", {}))
    _require(len(actor_ids) == contract["execution"]["actor_count"] == 8, "joint fixture actor count is invalid")
    return actor_ids, expected_event_schema, contract


def _validate_replay(
    *,
    config: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
    expected_event_schema: str,
) -> None:
    journal = EventJournal.replay(events, cycle_ticks=config["cycle_ticks"], event_schema_version=expected_event_schema)
    replayed = StateReducer.replay(journal.export())
    _require(replayed.snapshot_hash() == sha256_json(state), "game-read-v2 state differs from event replay")


def _latest(events: Sequence[Mapping[str, Any]], kind: str, actor_id: str) -> Mapping[str, Any] | None:
    return next((event for event in reversed(events) if event.get("kind") == kind and event.get("actor_id") == actor_id), None)


def _public_action(events: Sequence[Mapping[str, Any]], actor_id: str) -> dict[str, Any] | None:
    event = _latest(events, "action_settled", actor_id)
    if event is None:
        return None
    payload = event["payload"]
    return {
        "operation": payload.get("operation"),
        "status": payload.get("status"),
        "reason": payload.get("reason"),
        "world_step": event["tick"],
        "event_id": event["event_id"],
        "target_actor_id": payload.get("physical_commitment", {}).get("target_actor_id"),
    }


def _belief_summaries(state: Mapping[str, Any], actor_id: str) -> list[dict[str, Any]]:
    rules = state["resident_learning"]["actors"][actor_id]["rules"]
    rows = []
    for rule_id, rule in sorted(rules.items()):
        rows.append(
            {
                "rule_id": rule_id,
                "epistemic_kind": rule["epistemic_kind"],
                "content": rule["content"],
                "confidence_u64": rule["confidence_u64"],
                "lifecycle_status": rule["lifecycle"]["status"],
                "source_event_ids": deepcopy(rule["source_summary"]["source_event_ids"]),
                "world_write_authority": False,
            }
        )
    return rows[:12]


def _private_explanation(
    *, actor_id: str, state: Mapping[str, Any], events: Sequence[Mapping[str, Any]], audit: bool
) -> dict[str, Any]:
    kinds = (
        "need_signals_derived",
        "goal_transitioned",
        "candidates_generated",
        "candidate_feasibility_assessed",
        "candidates_compared",
        "candidate_selected",
        "action_attempted",
        "action_settled",
    )
    chain = [event for kind in kinds if (event := _latest(events, kind, actor_id)) is not None]
    by_kind = {event["kind"]: event for event in chain}
    action = _public_action(events, actor_id)
    generated = by_kind.get("candidates_generated")
    compared = by_kind.get("candidates_compared")
    selected = by_kind.get("candidate_selected")
    owner_private_events = [
        event
        for event in events
        if event["scope"] == "private" and event["owner_actor_id"] == actor_id
    ]
    evidence_refs = [event["event_id"] for event in owner_private_events[-64:]]
    relation = build_relation_read_projection(
        audience_actor_id=actor_id,
        actor_relation_state=state["resident_relation"]["actors"][actor_id],
        events=events,
        recognizer_enabled=False,
    )
    social_evidence: dict[str, Any] = relation
    if "resident_threat" in state and "resident_coordination" in state:
        threat = build_threat_read_projection(
            state=state,
            audience_actor_id=actor_id,
            presentation_profile=(
                "abstract-expanded" if audit else "abstract-minimal"
            ),
        )
        coordination = build_coordination_read_projection(
            audience_actor_id=actor_id,
            events=events,
            certificate_pack=state["resident_coordination"]["selected_packs"][
                PACK_KIND_COORDINATION_CERTIFICATE_WINDOW
            ],
            recognizer_enabled=True,
        )
        social_evidence = {
            "schema_version": RESIDENT_PARENT_PROJECTION_SCHEMA_VERSION,
            "relation": relation,
            "threat": threat,
            "coordination": coordination,
            "authorization_effect": "none",
        }
    result = {
        "schema_version": AUDIT_EXPLANATION_SCHEMA_VERSION if audit else SELF_EXPLANATION_SCHEMA_VERSION,
        "actor_id": actor_id,
        "action_or_wait": None if selected is None else deepcopy(selected["payload"].get("candidate")),
        "settlement": action,
        "why_status": "FULL_CAUSAL_AUDIT" if audit else "ACTOR_PRIVATE_SELF_EVIDENCE",
        "public_evidence_refs": [] if action is None else [action["event_id"]],
        "body": deepcopy(state["resident_body"]["actors"][actor_id]),
        "needs": deepcopy(state["resident_agency"]["actors"][actor_id]["need_signals"]),
        "goals": deepcopy(state["resident_agency"]["actors"][actor_id]["goals"]),
        "candidates": [] if generated is None else deepcopy(generated["payload"]["candidates"]),
        "selected": None if selected is None else deepcopy(selected["payload"]),
        "unselected": {} if compared is None else deepcopy(compared["payload"]["comparison"]["preserved_unselected"]),
        "knowledge": deepcopy(state["resident_agency"]["actors"][actor_id]["knowledge_items"]),
        "beliefs": _belief_summaries(state, actor_id),
        "relations": social_evidence,
        "private_evidence_refs": evidence_refs,
    }
    if audit:
        result.update(
            {
                "owner_actor_id": actor_id,
                "causal_chain": [
                    {
                        "event_id": event["event_id"],
                        "kind": event["kind"],
                        "tick": event["tick"],
                        "scope": event["scope"],
                        "owner_actor_id": event["owner_actor_id"],
                        "evidence_type": event["evidence_type"],
                        "source_event_ids": deepcopy(event["parent_event_ids"]),
                    }
                    for event in list(
                        {
                            event["event_id"]: event
                            for event in [*chain, *owner_private_events[-24:]]
                        }.values()
                    )
                ],
                "audit_evidence_refs": [
                    event["event_id"]
                    for event in list(
                        {
                            event["event_id"]: event
                            for event in [*chain, *owner_private_events[-64:]]
                        }.values()
                    )
                ],
                "unknowns": [
                    {
                        "semantic_partition": UNKNOWN_REDACTED,
                        "reason_code": (
                            "MACRO_AUTHORITY_NOT_AUTHORIZED"
                            if "resident_parent" in state
                            else "M7B_NOT_AUTHORIZED"
                        ),
                        "requested_partition": (
                            "group-leadership-war-supernatural-world-authority"
                            if "resident_parent" in state
                            else "ritual-coordination-legitimacy-order"
                        ),
                    }
                ],
            }
        )
    return result


def _public_explanation(actor_id: str, action: Mapping[str, Any] | None) -> dict[str, Any]:
    return {
        "schema_version": PUBLIC_EXPLANATION_SCHEMA_VERSION,
        "actor_id": actor_id,
        "action_or_wait": None if action is None else {"operation": action["operation"], "status": action["status"]},
        "settlement": None if action is None else deepcopy(dict(action)),
        "why_status": "UNKNOWN_REDACTED" if action is None else "SETTLED_PUBLIC_EFFECT_ONLY",
        "public_evidence_refs": [] if action is None else [action["event_id"]],
    }


def _world_projection(
    *, config: Mapping[str, Any], state: Mapping[str, Any], events: Sequence[Mapping[str, Any]], view: str, scope: str
) -> dict[str, Any]:
    scenes: list[dict[str, Any]] = []
    for location in config["locations"]:
        scene_id = location["location_id"]
        scenes.append(
            {
                "scene_id": scene_id,
                "display_name": location["name"],
                "scene_type": "route" if scene_id.startswith("route:") else "persistent",
                "parent_scene_id": None,
                "exit_scene_ids": sorted(location["neighbors"]),
                "occupant_actor_ids": sorted(
                    actor_id
                    for actor_id, actor in state["actors"].items()
                    if actor["alive"] and actor["space_id"] is None and actor["location_id"] == scene_id
                ),
            }
        )
    for space_id, space in sorted(state["spaces"].items()):
        scenes.append(
            {
                "scene_id": space_id,
                "display_name": space["display_name"],
                "scene_type": "interior",
                "parent_scene_id": space["parent_location_id"],
                "exit_scene_ids": [space["parent_location_id"]],
                "occupant_actor_ids": sorted(
                    actor_id for actor_id, actor in state["actors"].items() if actor["alive"] and actor["space_id"] == space_id
                ),
            }
        )
    accounts = []
    for account_id, account in sorted(state["accounts"].items()):
        visible = account["account_kind"] != "actor" or view == "audit" or (view == "self" and account["owner_id"] == scope)
        if not visible:
            continue
        accounts.append(deepcopy(account))
    public_actions = [action for actor_id in sorted(state["actors"]) if (action := _public_action(events, actor_id)) is not None]
    claims = []
    for event in events:
        if event.get("scope") != "world" or event.get("kind") not in {
            "signal_emitted",
            "resident_coordination_proposal_recorded",
            "resident_coordination_response_claimed",
            "resident_affiliation_claim_recorded",
            "resident_coordination_outcome_recorded",
        }:
            continue
        payload = event.get("payload", {})
        statement = next((payload.get(key) for key in ("display_text", "message", "content") if isinstance(payload.get(key), str)), None)
        if statement is None and event["kind"] == "resident_coordination_proposal_recorded":
            proposal = payload.get("proposal", {})
            statement = (
                f"coordination proposal: {proposal.get('domain')} / "
                f"{proposal.get('presentation_kind')}"
            )
        elif statement is None and event["kind"].startswith("resident_coordination"):
            statement = f"coordination claim: {event['kind']}"
        elif statement is None and event["kind"] == "resident_affiliation_claim_recorded":
            statement = f"affiliation claim: {payload.get('transition')}"
        claims.append(
            {
                "claim_event_id": event["event_id"],
                "claimant_actor_id": event.get("actor_id"),
                "world_step": event["tick"],
                "statement": statement,
                "truth_status": "PUBLIC_CLAIM_NOT_SETTLED_TRUTH",
                "source_event_ids": deepcopy(event["parent_event_ids"]),
            }
        )
    return {
        "selected_scene_id": "settlement",
        "scenes": scenes,
        "public_actions": public_actions,
        "resource_ledger": accounts,
        "public_claims": claims,
    }


def _recognizers(events: Sequence[Mapping[str, Any]], *, parent_enabled: bool) -> list[dict[str, Any]]:
    if not parent_enabled:
        return [
            {
                "recognizer_id": "relation-reputation",
                "display_name": "关系证据（只读）",
                "status": "READ_ONLY_AVAILABLE",
                "source_event_ids": [],
                "write_authority": False,
            },
            *[
                {
                    "recognizer_id": name,
                    "display_name": name,
                    "status": "UNAVAILABLE_NOT_AUTHORIZED",
                    "source_event_ids": [],
                    "write_authority": False,
                }
                for name in ("religion", "ritual", "sacred", "legitimacy", "order")
            ],
        ]
    threat_sources = [
        event["event_id"]
        for event in events
        if event["scope"] == "world"
        and event["kind"]
        in {"resident_threat_contact_resolved", "resident_threat_response_settled"}
    ]
    coordination_sources = [
        event["event_id"]
        for event in events
        if event["scope"] == "world"
        and event["kind"].startswith("resident_coordination")
        or event["scope"] == "world"
        and event["kind"] == "resident_affiliation_claim_recorded"
    ]
    return [
        {
            "recognizer_id": "relation-reputation",
            "display_name": "关系证据（只读）",
            "status": "READ_ONLY_AVAILABLE",
            "source_event_ids": [],
            "write_authority": False,
        },
        {
            "recognizer_id": "threat-contact-evidence",
            "display_name": "威胁与接触证据（只读）",
            "status": "READ_ONLY_AVAILABLE",
            "source_event_ids": threat_sources,
            "write_authority": False,
        },
        {
            "recognizer_id": "coordination-evidence",
            "display_name": "协作与参与证据（只读）",
            "status": "READ_ONLY_AVAILABLE",
            "source_event_ids": coordination_sources,
            "write_authority": False,
        },
        *[
            {
                "recognizer_id": name,
                "display_name": name,
                "status": (
                    "READ_ONLY_AVAILABLE"
                    if name in {"ritual", "legitimacy", "order"}
                    else "UNAVAILABLE_NOT_AUTHORIZED"
                ),
                "source_event_ids": (
                    coordination_sources
                    if name in {"ritual", "legitimacy", "order"}
                    else []
                ),
                "write_authority": False,
            }
            for name in ("religion", "ritual", "sacred", "legitimacy", "order")
        ],
    ]


def validate_game_read_v2_snapshot(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    selected = deepcopy(dict(_exact(snapshot, _SNAPSHOT_FIELDS, "game-read-v2 snapshot")))
    _require(selected["schema_version"] == GAME_READ_V2_SCHEMA_VERSION, "snapshot schema version is unsupported")
    _require(selected["projection_version"] == GAME_PROJECTION_V2_VERSION, "snapshot projection version is unsupported")
    view = selected["view"]
    _require(view in _VIEWS, "snapshot view is unknown")
    scope = _identifier(selected["actor_scope"], "snapshot actor_scope")
    if view == "public":
        _require(scope == "public", "public snapshot actor scope is invalid")
    elif view == "audit":
        _require(scope == "all", "audit snapshot actor scope is invalid")
    source = _exact(selected["source"], _SOURCE_FIELDS, "snapshot source")
    _identifier(selected["run_id"], "snapshot run_id")
    _identifier(selected["authorization_id"], "snapshot authorization_id")
    _u64(selected["as_of_world_step"], "snapshot as_of_world_step")
    _sha256(source["state_hash"], "snapshot source state_hash")
    _u64(source["head_sequence"], "snapshot source head_sequence")
    _require(
        isinstance(selected["approved_pack_refs"], list)
        and len(selected["approved_pack_refs"]) == len(PACK_KINDS),
        "snapshot approved pack refs are incomplete",
    )
    pack_kinds = set()
    for raw_ref in selected["approved_pack_refs"]:
        ref = _exact(raw_ref, _PACK_REF_FIELDS, "snapshot approved pack ref")
        pack_kinds.add(ref["pack_kind"])
        _sha256(ref["content_sha256"], "snapshot approved pack content_sha256")
    _require(pack_kinds == set(PACK_KINDS), "snapshot approved pack kinds are incomplete")

    _require(isinstance(selected["residents"], list) and len(selected["residents"]) == 8, "snapshot must contain eight residents")
    actor_ids: set[str] = set()
    for resident in selected["residents"]:
        _exact(resident, _RESIDENT_FIELDS, "resident")
        actor_id = _identifier(resident["actor_id"], "resident actor_id")
        _require(actor_id not in actor_ids, "snapshot resident actor IDs must be unique")
        actor_ids.add(actor_id)
        explanation = resident["explanation"]
        schema = explanation.get("schema_version") if isinstance(explanation, Mapping) else None
        if schema == PUBLIC_EXPLANATION_SCHEMA_VERSION:
            _exact(explanation, _PUBLIC_EXPLANATION_FIELDS, "public explanation")
        elif schema == SELF_EXPLANATION_SCHEMA_VERSION:
            _require(view == "self" and resident["actor_id"] == selected["actor_scope"], "self explanation leaked outside actor scope")
            _exact(explanation, _SELF_EXPLANATION_FIELDS, "self explanation")
        elif schema == AUDIT_EXPLANATION_SCHEMA_VERSION:
            _require(view == "audit", "audit explanation leaked outside audit view")
            _exact(explanation, _AUDIT_EXPLANATION_FIELDS, "audit explanation")
        else:
            raise ContractViolation("resident explanation schema is unknown")
        if view == "public":
            _require(schema == PUBLIC_EXPLANATION_SCHEMA_VERSION, "public snapshot contains non-public explanation")

    world = _exact(selected["world"], _WORLD_FIELDS, "snapshot world")
    _identifier(world["selected_scene_id"], "snapshot selected_scene_id")
    _require(isinstance(world["scenes"], list), "snapshot scenes must be a list")
    for scene in world["scenes"]:
        _exact(scene, _SCENE_FIELDS, "snapshot scene")
        _identifier(scene["scene_id"], "snapshot scene_id")
        _require(isinstance(scene["occupant_actor_ids"], list), "scene occupants must be a list")
        _require(set(scene["occupant_actor_ids"]).issubset(actor_ids), "scene contains an unknown resident")
    _require(isinstance(world["public_actions"], list), "snapshot public_actions must be a list")
    for action in world["public_actions"]:
        _exact(action, _PUBLIC_ACTION_FIELDS, "snapshot public action")
        _u64(action["world_step"], "public action world_step")
    _require(isinstance(world["resource_ledger"], list), "snapshot resource_ledger must be a list")
    for account in world["resource_ledger"]:
        _exact(account, _RESOURCE_ACCOUNT_FIELDS, "snapshot resource account")
        _require(isinstance(account["balances"], Mapping), "resource account balances must be an object")
        for resource, amount in account["balances"].items():
            _identifier(resource, "resource balance key")
            _u64(amount, f"resource balance {resource}")
        if account["account_kind"] == "actor":
            _require(view != "public", "public snapshot contains an actor resource account")
            if view == "self":
                _require(account["owner_id"] == scope, "self snapshot contains another actor resource account")
    _require(isinstance(world["public_claims"], list), "snapshot public_claims must be a list")
    for claim in world["public_claims"]:
        _exact(claim, _PUBLIC_CLAIM_FIELDS, "snapshot public claim")
        _require(
            claim["truth_status"] == "PUBLIC_CLAIM_NOT_SETTLED_TRUTH",
            "public claim was promoted to settled truth",
        )
        _u64(claim["world_step"], "public claim world_step")
        _require(isinstance(claim["source_event_ids"], list), "public claim source IDs must be a list")

    evidence_index = _exact(
        selected["evidence_index"], _EVIDENCE_INDEX_FIELDS, "snapshot evidence_index"
    )
    _u64(evidence_index["visible_record_count"], "visible evidence count")
    _require(
        set(evidence_index["partition_counts"])
        == {WORLD_SETTLED_FACT, ACTOR_PRIVATE_STATE, OBSERVATION_CLAIM_BELIEF},
        "evidence partition counts are incomplete",
    )
    _require(
        evidence_index["head_sequence"] == source["head_sequence"]
        and evidence_index["head_state_hash"] == source["state_hash"],
        "evidence index source commitment differs from snapshot source",
    )

    _require(isinstance(selected["recognizers"], list), "snapshot recognizers must be a list")
    for recognizer in selected["recognizers"]:
        _exact(recognizer, _RECOGNIZER_FIELDS, "snapshot recognizer")
        _require(recognizer.get("write_authority") is False, "recognizer write authority must be false")
        _require(
            recognizer["status"] in {"READ_ONLY_AVAILABLE", "UNAVAILABLE_NOT_AUTHORIZED"},
            "recognizer status is unsupported",
        )
    return selected


def project_game_read_v2_snapshot(
    *,
    run_id: str,
    config: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
    request: Mapping[str, Any],
    integration_contract: Mapping[str, Any],
) -> dict[str, Any]:
    _identifier(run_id, "run_id")
    view, scope, selected_request, _contract = _validate_inputs(
        config=config,
        events=events,
        state=state,
        request=request,
        integration_contract=integration_contract,
    )
    return _project_game_read_v2_snapshot_validated(
        run_id=run_id,
        config=config,
        events=events,
        state=state,
        view=view,
        scope=scope,
        selected_request=selected_request,
    )


def _project_game_read_v2_snapshot_validated(
    *,
    run_id: str,
    config: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
    view: str,
    scope: str,
    selected_request: Mapping[str, Any],
) -> dict[str, Any]:
    residents = []
    for actor_id, actor in sorted(state["actors"].items()):
        action = _public_action(events, actor_id)
        if view == "audit":
            explanation = _private_explanation(actor_id=actor_id, state=state, events=events, audit=True)
        elif view == "self" and actor_id == scope:
            explanation = _private_explanation(actor_id=actor_id, state=state, events=events, audit=False)
        else:
            explanation = _public_explanation(actor_id, action)
        residents.append(
            {
                "actor_id": actor_id,
                "display_name": actor["display_name"],
                "alive": actor["alive"],
                "stage": actor["stage"],
                "current_scene_id": actor["space_id"] or actor["location_id"],
                "public_action": action,
                "explanation": explanation,
            }
        )
    visible_events = [
        event
        for event in events
        if event["scope"] == "world"
        or view == "audit"
        or (view == "self" and event["scope"] == "private" and event["owner_actor_id"] == scope)
    ]
    counts = Counter(event["evidence_type"] for event in visible_events)
    snapshot = {
        "schema_version": GAME_READ_V2_SCHEMA_VERSION,
        "projection_version": GAME_PROJECTION_V2_VERSION,
        "run_id": run_id,
        "view": view,
        "actor_scope": scope,
        "authorization_id": selected_request["authorization"]["authorization_id"],
        "approved_pack_refs": deepcopy(selected_request["approved_pack_refs"]),
        "source": deepcopy(selected_request["source"]),
        "as_of_world_step": state["tick"],
        "world": _world_projection(config=config, state=state, events=events, view=view, scope=scope),
        "residents": residents,
        "evidence_index": {
            "visible_record_count": len(visible_events),
            "partition_counts": {key: counts.get(key, 0) for key in (WORLD_SETTLED_FACT, ACTOR_PRIVATE_STATE, OBSERVATION_CLAIM_BELIEF)},
            "head_sequence": events[-1]["sequence"],
            "head_state_hash": selected_request["source"]["state_hash"],
        },
        "recognizers": _recognizers(
            events, parent_enabled="resident_parent" in state
        ),
    }
    return validate_game_read_v2_snapshot(snapshot)


def _event_visible(event: Mapping[str, Any], view: str, scope: str) -> bool:
    return (
        event["scope"] == "world"
        or view == "audit"
        or (view == "self" and event["scope"] == "private" and event["owner_actor_id"] == scope)
    )


def _evidence_record(event: Mapping[str, Any], view: str, scope: str) -> dict[str, Any]:
    common = {
        "evidence_id": event["event_id"],
        "sequence": event["sequence"],
        "tick": event["tick"],
        "kind": event["kind"],
        "semantic_partition": event["evidence_type"],
        "source_event_ids": deepcopy(event["parent_event_ids"]),
        "payload_sha256": sha256_json(event["payload"]),
    }
    if view == "audit":
        return {
            "schema_version": AUDIT_EVIDENCE_SCHEMA_VERSION,
            **common,
            "scope": event["scope"],
            "owner_actor_id": event["owner_actor_id"],
            "phase": event["phase"],
            "audit_payload": deepcopy(event["payload"]),
        }
    if view == "self" and event["scope"] == "private" and event["owner_actor_id"] == scope:
        return {
            "schema_version": SELF_EVIDENCE_SCHEMA_VERSION,
            **common,
            "owner_actor_id": scope,
            "self_detail": deepcopy(event["payload"]),
        }
    payload = event["payload"]
    contact = payload.get("contact", {})
    proposal = payload.get("proposal", {})
    return {
        "schema_version": PUBLIC_EVIDENCE_SCHEMA_VERSION,
        **common,
        "public_summary": {
            "actor_id": event.get("actor_id"),
            "status": payload.get("status"),
            "reason": payload.get("reason"),
            "contact_outcome": contact.get("outcome"),
            "response_kind": payload.get("response_kind"),
            "proposal_id": payload.get("proposal_id", proposal.get("proposal_id")),
            "transition": payload.get("transition"),
            "outcome_kind": payload.get("outcome_kind"),
            "authorization_effect": "none",
        },
    }


def validate_game_read_v2_evidence_detail(
    detail: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate one exact evidence-detail DTO without widening its view."""

    selected = deepcopy(
        dict(_exact(detail, _EVIDENCE_DETAIL_FIELDS, "game-read-v2 evidence detail"))
    )
    _require(
        selected["schema_version"] == GAME_READ_V2_EVIDENCE_DETAIL_SCHEMA_VERSION,
        "evidence detail schema version is unsupported",
    )
    _require(
        selected["projection_version"] == GAME_PROJECTION_V2_VERSION,
        "evidence detail projection version is unsupported",
    )
    _identifier(selected["run_id"], "evidence detail run_id")
    view = selected["view"]
    _require(view in _VIEWS, "evidence detail view is unknown")
    scope = _identifier(selected["actor_scope"], "evidence detail actor_scope")
    if view == "public":
        _require(scope == "public", "public evidence detail actor scope is invalid")
    elif view == "audit":
        _require(scope == "all", "audit evidence detail actor scope is invalid")
    _identifier(selected["authorization_id"], "evidence detail authorization_id")

    source = _exact(selected["source"], _SOURCE_FIELDS, "evidence detail source")
    _sha256(source["config_hash"], "evidence detail source config_hash")
    _u64(source["head_sequence"], "evidence detail source head_sequence")
    _identifier(source["head_event_id"], "evidence detail source head_event_id")
    _sha256(source["head_event_hash"], "evidence detail source head_event_hash")
    _sha256(source["state_hash"], "evidence detail source state_hash")

    record = selected["record"]
    _require(isinstance(record, Mapping), "evidence detail record must be an object")
    schema = record.get("schema_version")
    if schema == PUBLIC_EVIDENCE_SCHEMA_VERSION:
        _exact(record, _PUBLIC_EVIDENCE_RECORD_FIELDS, "public evidence record")
        _require(view != "audit", "audit evidence detail contains a public record")
        summary = _exact(
            record["public_summary"],
            _PUBLIC_EVIDENCE_SUMMARY_FIELDS,
            "public evidence summary",
        )
        _require(
            summary["authorization_effect"] == "none",
            "public evidence summary authorization effect must be none",
        )
    elif schema == SELF_EVIDENCE_SCHEMA_VERSION:
        _exact(record, _SELF_EVIDENCE_RECORD_FIELDS, "self evidence record")
        _require(view == "self", "self evidence detail leaked outside self view")
        _require(
            record["owner_actor_id"] == scope,
            "self evidence detail owner differs from actor scope",
        )
        _require(
            isinstance(record["self_detail"], Mapping),
            "self evidence detail payload must be an object",
        )
    elif schema == AUDIT_EVIDENCE_SCHEMA_VERSION:
        _exact(record, _AUDIT_EVIDENCE_RECORD_FIELDS, "audit evidence record")
        _require(view == "audit", "audit evidence detail leaked outside audit view")
        _identifier(record["scope"], "audit evidence record scope")
        owner_actor_id = record["owner_actor_id"]
        _require(
            owner_actor_id is None
            or (
                isinstance(owner_actor_id, str)
                and bool(owner_actor_id)
                and owner_actor_id == owner_actor_id.strip()
            ),
            "audit evidence owner_actor_id is invalid",
        )
        _identifier(record["phase"], "audit evidence record phase")
        _require(
            isinstance(record["audit_payload"], Mapping),
            "audit evidence payload must be an object",
        )
    else:
        raise ContractViolation("evidence detail record schema is unknown")

    _identifier(record["evidence_id"], "evidence detail evidence_id")
    _u64(record["sequence"], "evidence detail sequence")
    _u64(record["tick"], "evidence detail tick")
    _identifier(record["kind"], "evidence detail kind")
    _require(
        record["semantic_partition"]
        in {WORLD_SETTLED_FACT, ACTOR_PRIVATE_STATE, OBSERVATION_CLAIM_BELIEF},
        "evidence detail semantic partition is unsupported",
    )
    _require(
        isinstance(record["source_event_ids"], list),
        "evidence detail source IDs must be a list",
    )
    for source_event_id in record["source_event_ids"]:
        _identifier(source_event_id, "evidence detail source event ID")
    _sha256(record["payload_sha256"], "evidence detail payload_sha256")
    return selected


def project_game_read_v2_evidence_page(
    *,
    run_id: str,
    config: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
    request: Mapping[str, Any],
    integration_contract: Mapping[str, Any],
    after_sequence: int,
    limit: int,
) -> dict[str, Any]:
    _identifier(run_id, "run_id")
    view, scope, selected_request, contract = _validate_inputs(
        config=config,
        events=events,
        state=state,
        request=request,
        integration_contract=integration_contract,
    )
    _u64(after_sequence, "after_sequence")
    maximum = next(
        pack
        for pack in contract["parameter_registries"]["read_v2_contract"]
        if pack["content_sha256"] == contract["execution"]["pack_refs"]["read_v2_contract"]["content_sha256"]
    )["values"]["page_limit_max_u64"]
    _require(isinstance(limit, int) and not isinstance(limit, bool) and 1 <= limit <= maximum, "evidence page limit is outside the approved pack")
    head_sequence = events[-1]["sequence"]
    _require(after_sequence <= head_sequence, "after_sequence is beyond the source head")
    records: list[dict[str, Any]] = []
    next_sequence = after_sequence
    for event in events:
        if event["sequence"] <= after_sequence:
            continue
        next_sequence = event["sequence"]
        if _event_visible(event, view, scope):
            records.append(_evidence_record(event, view, scope))
            if len(records) == limit:
                break
    page = {
        "schema_version": GAME_READ_V2_EVIDENCE_PAGE_SCHEMA_VERSION,
        "projection_version": GAME_PROJECTION_V2_VERSION,
        "run_id": run_id,
        "view": view,
        "actor_scope": scope,
        "authorization_id": selected_request["authorization"]["authorization_id"],
        "source": deepcopy(selected_request["source"]),
        "after_sequence": after_sequence,
        "next_sequence": next_sequence,
        "head_sequence": head_sequence,
        "head_world_step": state["tick"],
        "head_state_hash": selected_request["source"]["state_hash"],
        "has_more": next_sequence < head_sequence,
        "records": records,
    }
    page["page_hash"] = sha256_json(page)
    return page


def project_game_read_v2_evidence_detail(
    *,
    run_id: str,
    config: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
    request: Mapping[str, Any],
    integration_contract: Mapping[str, Any],
    evidence_id: str,
) -> dict[str, Any]:
    _identifier(run_id, "run_id")
    _identifier(evidence_id, "evidence_id")
    view, scope, selected_request, _contract = _validate_inputs(
        config=config,
        events=events,
        state=state,
        request=request,
        integration_contract=integration_contract,
    )
    return _project_game_read_v2_evidence_detail_validated(
        run_id=run_id,
        events=events,
        view=view,
        scope=scope,
        selected_request=selected_request,
        evidence_id=evidence_id,
    )


def _project_game_read_v2_evidence_detail_validated(
    *,
    run_id: str,
    events: Sequence[Mapping[str, Any]],
    view: str,
    scope: str,
    selected_request: Mapping[str, Any],
    evidence_id: str,
) -> dict[str, Any]:
    event = next((item for item in events if item["event_id"] == evidence_id), None)
    _require(event is not None, "evidence ID is unknown")
    _require(_event_visible(event, view, scope), "evidence is not visible in this view and actor scope")
    detail = {
        "schema_version": GAME_READ_V2_EVIDENCE_DETAIL_SCHEMA_VERSION,
        "projection_version": GAME_PROJECTION_V2_VERSION,
        "run_id": run_id,
        "view": view,
        "actor_scope": scope,
        "authorization_id": selected_request["authorization"]["authorization_id"],
        "source": deepcopy(selected_request["source"]),
        "record": _evidence_record(event, view, scope),
    }
    return validate_game_read_v2_evidence_detail(detail)


def validate_game_read_v2_projection_batch(
    batch: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate the exact wrapper around byte-compatible v2 DTOs."""

    selected = deepcopy(
        dict(_exact(batch, _PROJECTION_BATCH_FIELDS, "game-read-v2 projection batch"))
    )
    _require(
        selected["schema_version"] == GAME_READ_V2_PROJECTION_BATCH_SCHEMA_VERSION,
        "projection batch schema version is unsupported",
    )
    _require(
        selected["projection_version"] == GAME_PROJECTION_V2_VERSION,
        "projection batch version is unsupported",
    )
    source = _exact(selected["source"], _SOURCE_FIELDS, "projection batch source")
    _sha256(source["config_hash"], "projection batch source config_hash")
    _u64(source["head_sequence"], "projection batch source head_sequence")
    _identifier(source["head_event_id"], "projection batch source head_event_id")
    _sha256(source["head_event_hash"], "projection batch source head_event_hash")
    _sha256(source["state_hash"], "projection batch source state_hash")

    _require(
        isinstance(selected["snapshots"], list),
        "projection batch snapshots must be a list",
    )
    _require(
        isinstance(selected["evidence_details"], list),
        "projection batch evidence_details must be a list",
    )
    _require(
        bool(selected["snapshots"] or selected["evidence_details"]),
        "projection batch must contain at least one job",
    )
    for snapshot in selected["snapshots"]:
        validated_snapshot = validate_game_read_v2_snapshot(snapshot)
        _require(
            validated_snapshot["source"] == source,
            "projection batch snapshot source differs from the batch source",
        )
    for detail in selected["evidence_details"]:
        validated_detail = validate_game_read_v2_evidence_detail(detail)
        _require(
            validated_detail["source"] == source,
            "projection batch evidence source differs from the batch source",
        )
    _sha256(selected["batch_hash"], "projection batch hash")
    without_hash = {
        key: deepcopy(value)
        for key, value in selected.items()
        if key != "batch_hash"
    }
    _require(
        sha256_json(without_hash) == selected["batch_hash"],
        "projection batch hash drifted",
    )
    return selected


def project_game_read_v2_batch(
    *,
    config: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    state: Mapping[str, Any],
    integration_contract: Mapping[str, Any],
    snapshot_jobs: Sequence[Mapping[str, Any]],
    evidence_detail_jobs: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Project many exact DTOs after one complete journal/state replay.

    The function copies and seals one authoritative input set for the whole
    call. Every job still validates its exact request, grant, actor scope,
    source, and M8 pack refs before the single replay occurs. No caller can
    supply a prevalidated boolean or bypass the replay gate.
    """

    _require(isinstance(config, Mapping), "projection batch config must be an object")
    _require(
        isinstance(events, Sequence) and not isinstance(events, (str, bytes)),
        "projection batch events must be a sequence",
    )
    _require(isinstance(state, Mapping), "projection batch state must be an object")
    _require(
        isinstance(integration_contract, Mapping),
        "projection batch integration contract must be an object",
    )
    _require(
        isinstance(snapshot_jobs, Sequence)
        and not isinstance(snapshot_jobs, (str, bytes)),
        "projection batch snapshot_jobs must be a sequence",
    )
    _require(
        isinstance(evidence_detail_jobs, Sequence)
        and not isinstance(evidence_detail_jobs, (str, bytes)),
        "projection batch evidence_detail_jobs must be a sequence",
    )

    selected_config = deepcopy(dict(config))
    selected_events = deepcopy(list(events))
    selected_state = deepcopy(dict(state))
    selected_integration_contract = deepcopy(dict(integration_contract))
    actor_ids, expected_event_schema, contract = _validate_world_contract(
        config=selected_config,
        state=selected_state,
        integration_contract=selected_integration_contract,
    )
    expected_source = source_for(
        config=selected_config,
        events=selected_events,
        state=selected_state,
    )

    selected_snapshot_jobs: list[tuple[str, str, str, dict[str, Any]]] = []
    for raw_job in snapshot_jobs:
        job = _exact(raw_job, _BATCH_SNAPSHOT_JOB_FIELDS, "snapshot batch job")
        run_id = _identifier(job["run_id"], "snapshot batch run_id")
        view, scope, selected_request = _validate_request(
            job["request"], actor_ids=actor_ids, contract=contract
        )
        _validate_source_commitment(
            selected_request["source"], expected=expected_source
        )
        selected_snapshot_jobs.append((run_id, view, scope, selected_request))

    selected_detail_jobs: list[tuple[str, str, str, dict[str, Any], str]] = []
    for raw_job in evidence_detail_jobs:
        job = _exact(
            raw_job,
            _BATCH_EVIDENCE_DETAIL_JOB_FIELDS,
            "evidence-detail batch job",
        )
        run_id = _identifier(job["run_id"], "evidence-detail batch run_id")
        evidence_id = _identifier(job["evidence_id"], "evidence-detail batch evidence_id")
        view, scope, selected_request = _validate_request(
            job["request"], actor_ids=actor_ids, contract=contract
        )
        _validate_source_commitment(
            selected_request["source"], expected=expected_source
        )
        selected_detail_jobs.append(
            (run_id, view, scope, selected_request, evidence_id)
        )

    _require(
        bool(selected_snapshot_jobs or selected_detail_jobs),
        "projection batch must contain at least one job",
    )
    _validate_replay(
        config=selected_config,
        events=selected_events,
        state=selected_state,
        expected_event_schema=expected_event_schema,
    )

    snapshots = [
        _project_game_read_v2_snapshot_validated(
            run_id=run_id,
            config=selected_config,
            events=selected_events,
            state=selected_state,
            view=view,
            scope=scope,
            selected_request=selected_request,
        )
        for run_id, view, scope, selected_request in selected_snapshot_jobs
    ]
    evidence_details = [
        _project_game_read_v2_evidence_detail_validated(
            run_id=run_id,
            events=selected_events,
            view=view,
            scope=scope,
            selected_request=selected_request,
            evidence_id=evidence_id,
        )
        for run_id, view, scope, selected_request, evidence_id in selected_detail_jobs
    ]
    batch = {
        "schema_version": GAME_READ_V2_PROJECTION_BATCH_SCHEMA_VERSION,
        "projection_version": GAME_PROJECTION_V2_VERSION,
        "source": expected_source,
        "snapshots": snapshots,
        "evidence_details": evidence_details,
    }
    batch["batch_hash"] = sha256_json(batch)
    return validate_game_read_v2_projection_batch(batch)


def unknown_redacted_evidence(*, reason_code: str, requested_partition: str) -> dict[str, Any]:
    return {
        "schema_version": UNKNOWN_EVIDENCE_SCHEMA_VERSION,
        "semantic_partition": UNKNOWN_REDACTED,
        "reason_code": _identifier(reason_code, "unknown reason_code"),
        "requested_partition": _identifier(requested_partition, "unknown requested_partition"),
    }


__all__ = [
    "AUDIT_EXPLANATION_SCHEMA_VERSION",
    "GAME_PROJECTION_V2_VERSION",
    "GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION",
    "GAME_READ_V2_PROJECTION_BATCH_SCHEMA_VERSION",
    "GAME_READ_V2_REQUEST_SCHEMA_VERSION",
    "GAME_READ_V2_SCHEMA_VERSION",
    "project_game_read_v2_batch",
    "project_game_read_v2_evidence_detail",
    "project_game_read_v2_evidence_page",
    "project_game_read_v2_snapshot",
    "source_for",
    "unknown_redacted_evidence",
    "validate_game_read_v2_execution_seed_binding",
    "validate_game_read_v2_evidence_detail",
    "validate_game_read_v2_projection_batch",
    "validate_game_read_v2_snapshot",
    "validate_integration_contract",
]
