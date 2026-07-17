"""Typed views of the JSON contracts.

These types are documentation/static-checking aids.  Runtime authority remains
the bundled Draft 2020-12 schemas plus semantic validation in ``validation``.
"""

from __future__ import annotations

from typing import Any, Literal, NotRequired, TypedDict


ClaimModality = Literal["canonical", "rumor", "disputed", "unknown"]
Medium = Literal["ballad", "stele", "gossip"]
StoryOutcome = Literal["story", "unfinished_story", "factual_chronicle"]
BeliefRelation = Literal["causes", "associated_with"]


class EventAudienceBelief(TypedDict):
    audience_id: str
    about_event_ids: list[str]
    relation: BeliefRelation
    modality: Literal["believed", "doubted", "unknown"]
    confidence: NotRequired[float]


class EventRecord(TypedDict):
    event_id: str
    cycle: int
    tick: int
    event_type: str
    actor_ids: list[str]
    location_id: str | None
    cause_event_ids: list[str]
    payload: dict[str, Any]
    claim_modality: NotRequired[ClaimModality]
    audience_beliefs: NotRequired[list[EventAudienceBelief]]


class Fact(TypedDict):
    fact_id: str
    event_id: str
    predicate: str
    cycle: int
    tick: int
    actor_ids: list[str]
    location_id: str | None
    modality: ClaimModality
    data: dict[str, Any]


class Ref(TypedDict):
    id: str
    version: str


class CausalLink(TypedDict):
    causal_link_id: str
    cause_event_id: str
    effect_event_id: str
    cause_fact_ids: list[str]
    effect_fact_ids: list[str]
    authority: Literal["explicit_event_reference", "registered_derived_rule"]
    rule_ref: Ref | None


class AudienceBelief(TypedDict):
    belief_id: str
    audience_id: str
    about_event_ids: list[str]
    fact_ids: list[str]
    relation: BeliefRelation
    modality: Literal["believed", "doubted", "unknown"]
    confidence: float
    source_event_id: str


class StoryPattern(TypedDict):
    id: str
    version: str
    priority: int
    outcome: Literal["story", "unfinished_story"]
    roles: list[dict[str, Any]]
    constraints: list[dict[str, Any]]
    allowed_media: list[Medium]
    template_slots: list[str]
    proposal: dict[str, Any] | None


class FallbackPattern(TypedDict):
    id: str
    version: str
    outcome: Literal["factual_chronicle"]
    trigger: Literal["no_legal_pattern"]
    allowed_media: list[Medium]
    template_slots: list[str]


class BackfillProposal(TypedDict):
    proposal_id: str
    proposal_type: Literal["task", "clue", "encounter"]
    temporal_scope: Literal["future_only"]
    status: Literal["pending_simulation_validation", "rejected"]
    canonical: Literal[False]
    pattern_ref: Ref
    source_fact_ids: list[str]
    actor_ids: list[str]
    not_before: dict[str, int]
    requires_simulation_validation: Literal[True]
    constraints: list[str]
    rejection_codes: list[str]


class StoryClaim(TypedDict):
    claim_id: str
    kind: Literal["event_fact", "causal_attribution", "record_gap"]
    text: str
    modality: ClaimModality
    fact_ids: list[str]
    causal_link_ids: list[str]
    belief_ids: list[str]
    cause_fact_ids: list[str]
    effect_fact_ids: list[str]
    relation: str | None


class StoryArtifact(TypedDict):
    artifact_id: str
    outcome: StoryOutcome
    pattern_ref: dict[str, str]
    fact_bindings: dict[str, list[str]]
    claims: list[StoryClaim]
    template_ref: Ref
    medium: Medium
    title: str
    text: str
    seed_trace: dict[str, Any]
    ruleset_hash: str
    event_log_hash: str


class PatternPack(TypedDict):
    schema_version: str
    pack_id: str
    version: str
    event_types: list[str]
    ruleset: dict[str, Any]
    patterns: list[StoryPattern]
    fallback_patterns: list[FallbackPattern]
    templates: list[dict[str, Any]]
