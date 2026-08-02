"""Evidence-driven first-break diagnostics for civilization causal chains.

The diagnostic never treats a finished process as success.  A PASS requires
explicit evidence for every stage from a physical entity and access affordance
through observation, interpretation, retention, candidate contribution,
selection, settlement, another actor's concrete response, read-only pattern
recognition, accepted narrative, and rendered evidence links.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping, Sequence

from .canonical import sha256_json
from .civilization_recognition import (
    CATEGORY_KEYS,
    _decision_chains,
    _event_source,
    _finish_guard,
    _graph,
    _normalise_target,
    _ordered_evidence,
    _state_source,
    recognize_civilization_patterns,
)
from .errors import ContractViolation
from .errors import NarrativeEvidenceError
from .narrative import NARRATIVE_SCHEMA_VERSION, validate_story_claims
from .state import StateReducer


DIAGNOSTIC_SCHEMA_VERSION = "mcsk-civilization-first-break-v1"
UI_BROWSER_ARTIFACT_SCHEMA_VERSION = "mcsk-civilization-ui-browser-artifact-v1"
BROWSER_RECEIPT_SCHEMA_VERSION = "mcsk-civilization-browser-receipt-v1"

_NARRATIVE_ARTIFACT_FIELDS = frozenset(
    {
        "schema_version",
        "audience",
        "as_of_tick",
        "text",
        "sentences",
        "claim_count",
        "omitted_visible_event_count",
        "provenance",
        "story_hash",
    }
)
_NARRATIVE_PROVENANCE_FIELDS = frozenset(
    {
        "event_input_hash_before",
        "event_input_hash_after",
        "read_only_verified",
        "private_payload_graph_embedded",
    }
)
_WORLD_AUDIENCE_FIELDS = frozenset({"kind", "truth_scope"})
_PERSON_AUDIENCE_FIELDS = frozenset({"kind", "viewer_id", "knowledge_scope"})
_UI_ARTIFACT_FIELDS = frozenset(
    {
        "schema_version",
        "event_input_hash",
        "narrative_story_hash",
        "receipts",
        "evidence_event_ids",
        "artifact_hash",
    }
)
_BROWSER_RECEIPT_FIELDS = frozenset(
    {
        "schema_version",
        "producer",
        "viewport",
        "page_url",
        "event_input_hash",
        "narrative_story_hash",
        "visible_sentences",
        "visible_evidence_buttons",
        "evidence_drilldowns",
        "receipt_hash",
    }
)
_BROWSER_PRODUCER_FIELDS = frozenset({"kind", "name", "version"})
_BROWSER_VIEWPORT_FIELDS = frozenset({"width", "height", "device_scale_factor"})
_VISIBLE_SENTENCE_FIELDS = frozenset({"claim_id", "text"})
_VISIBLE_BUTTON_FIELDS = frozenset({"claim_id", "label", "evidence_event_ids"})
_DRILLDOWN_FIELDS = frozenset(
    {"claim_id", "clicked_evidence_event_ids", "visible_evidence_event_ids"}
)

BREAK_CODES = (
    "NO_WORLD_OBJECT",
    "NO_ACCESS_AFFORDANCE",
    "NOT_OBSERVED",
    "NOT_INTERPRETED",
    "NOT_RETAINED",
    "NO_CANDIDATE",
    "NOT_SELECTED",
    "ATTEMPT_FAILED",
    "NO_SOCIAL_RESPONSE",
    "PATTERN_NOT_RECOGNIZED",
    "NARRATIVE_REJECTED",
    "UI_NOT_RENDERED",
)

_STAGE_NAMES = {
    "NO_WORLD_OBJECT": "physical-world-entity",
    "NO_ACCESS_AFFORDANCE": "physical-access-affordance",
    "NOT_OBSERVED": "actor-observation",
    "NOT_INTERPRETED": "actor-interpretation",
    "NOT_RETAINED": "actor-private-retention",
    "NO_CANDIDATE": "ordinary-candidate-contribution",
    "NOT_SELECTED": "actor-selection",
    "ATTEMPT_FAILED": "attempt-settlement-and-world-effect",
    "NO_SOCIAL_RESPONSE": "other-actor-concrete-response",
    "PATTERN_NOT_RECOGNIZED": "read-only-pattern-recognition",
    "NARRATIVE_REJECTED": "evidence-bounded-narrative",
    "UI_NOT_RENDERED": "sentence-evidence-rendering",
}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _qualified(kind: str, identifier: str) -> str:
    return identifier if identifier.startswith(f"{kind}:") else f"{kind}:{identifier}"


def _world_entity_evidence(
    events: Sequence[Mapping[str, Any]],
    target: Mapping[str, str],
) -> tuple[list[str], list[Mapping[str, Any]]]:
    kind = target["kind"]
    target_id = target["id"]
    root = events[0]
    root_items = root["payload"].get("objects" if kind == "object" else "spaces", [])
    id_field = "object_id" if kind == "object" else "space_id"
    found_in_root = any(
        isinstance(item, Mapping) and item.get(id_field) == target_id
        for item in root_items if isinstance(root_items, list)
    )
    seed_kind = "physical_object_seeded" if kind == "object" else "physical_space_seeded"
    payload_field = "object" if kind == "object" else "space"
    seed_events = [
        event
        for event in events
        if event["kind"] == seed_kind
        and isinstance(event["payload"].get(payload_field), Mapping)
        and event["payload"][payload_field].get(id_field) == target_id
    ]
    evidence = ([root["event_id"]] if found_in_root else []) + [event["event_id"] for event in seed_events]
    return evidence, seed_events


def _access_affordance_evidence(
    events: Sequence[Mapping[str, Any]],
    target: Mapping[str, str],
    seed_events: Sequence[Mapping[str, Any]],
) -> tuple[list[str], str | None]:
    if not seed_events:
        return [], "The entity has no expanded physical seed fact that an actor can encounter."
    latest = seed_events[-1]
    if target["kind"] == "object":
        item = latest["payload"].get("object")
        if not isinstance(item, Mapping):
            return [], "The physical object seed lacks an object body."
        location = item.get("location")
        if not isinstance(location, Mapping) or not isinstance(location.get("kind"), str) or not isinstance(location.get("id"), str):
            return [], "The physical object has no concrete location/containment access path."
        return [latest["event_id"]], None

    space = latest["payload"].get("space")
    if not isinstance(space, Mapping) or not isinstance(space.get("portal_object_id"), str):
        return [], "The physical space has no portal reference."
    portal_id = space["portal_object_id"]
    portal_seeds = [
        event
        for event in events
        if event["kind"] == "physical_object_seeded"
        and isinstance(event["payload"].get("object"), Mapping)
        and event["payload"]["object"].get("object_id") == portal_id
    ]
    if not portal_seeds:
        return [latest["event_id"]], "The space portal has no physical object fact."
    portal = portal_seeds[-1]["payload"]["object"]
    if portal.get("object_kind") != "portal" or not isinstance(portal.get("open"), bool) or not isinstance(portal.get("locked"), bool):
        return [latest["event_id"], portal_seeds[-1]["event_id"]], "The portal lacks physical open/lock affordance state."
    return [latest["event_id"], portal_seeds[-1]["event_id"]], None


def _relevant_observations(
    events: Sequence[Mapping[str, Any]],
    *,
    actor_id: str,
    source_ref: str,
    world_evidence_ids: set[str],
) -> list[Mapping[str, Any]]:
    result: list[Mapping[str, Any]] = []
    for event in events:
        if event["kind"] != "observation_recorded" or event["actor_id"] != actor_id:
            continue
        payload = event["payload"]
        projection = payload.get("projection", {})
        observed = set(payload.get("observed_event_ids", []))
        source_matches = isinstance(projection, Mapping) and projection.get("source_ref") == source_ref
        if source_matches or observed.intersection(world_evidence_ids):
            result.append(event)
    return result


def _relevant_interpretations(
    events: Sequence[Mapping[str, Any]],
    observations: Sequence[Mapping[str, Any]],
    actor_id: str,
) -> list[Mapping[str, Any]]:
    observation_ids = {event["event_id"] for event in observations}
    return [
        event
        for event in events
        if event["kind"] == "interpretation_formed"
        and event["actor_id"] == actor_id
        and event["payload"].get("observation_event_id") in observation_ids
    ]


def _relevant_memories(
    events: Sequence[Mapping[str, Any]],
    interpretations: Sequence[Mapping[str, Any]],
    actor_id: str,
    source_ref: str,
) -> list[Mapping[str, Any]]:
    interpretation_ids = {event["event_id"] for event in interpretations}
    result: list[Mapping[str, Any]] = []
    for event in events:
        if event["kind"] not in {"practice_memory_recorded", "practice_memory_revised"}:
            continue
        if event["actor_id"] != actor_id:
            continue
        fragment = event["payload"].get("fragment", {})
        if fragment.get("source_ref") != source_ref:
            continue
        if interpretation_ids.intersection(event["parent_event_ids"]):
            result.append(event)
    return result


def _candidate_progress(chain: Mapping[str, Any]) -> tuple[int, int, int, int, int]:
    settlement = chain["settlement"]
    return (
        int(chain["selection"] is not None),
        int(chain["attempt"] is not None),
        int(settlement is not None),
        int(settlement is not None and settlement["payload"].get("status") == "COMPLETED"),
        len(chain["effects"]),
    )


def _prepared_observation(
    prepared: Mapping[str, Any] | None,
    by_id: Mapping[str, Mapping[str, Any]],
) -> Mapping[str, Any] | None:
    if prepared is None:
        return None
    interpretation = next(
        (
            by_id[parent_id]
            for parent_id in prepared["parent_event_ids"]
            if by_id[parent_id]["kind"] == "interpretation_formed"
        ),
        None,
    )
    if interpretation is None:
        return None
    observation = by_id.get(interpretation["payload"].get("observation_event_id"))
    return observation if observation is not None and observation["kind"] == "observation_recorded" else None


def _social_responses(
    chains: Sequence[Mapping[str, Any]],
    by_id: Mapping[str, Mapping[str, Any]],
    *,
    actor_id: str,
    cue_target_ref: str,
    effect_event_ids: set[str],
    after_sequence: int,
) -> list[dict[str, Any]]:
    responses: list[dict[str, Any]] = []
    for chain in chains:
        if chain["actor_id"] == actor_id or chain["target_ref"] != cue_target_ref:
            continue
        settlement = chain["settlement"]
        if settlement is None or settlement["sequence"] <= after_sequence:
            continue
        if settlement["payload"].get("status") != "COMPLETED" or not chain["effects"]:
            continue
        observation = _prepared_observation(chain["prepared"], by_id)
        if observation is None:
            continue
        observed_ids = set(observation["payload"].get("observed_event_ids", []))
        if not observed_ids.intersection(effect_event_ids):
            continue
        responses.append(
            {
                "actor_id": chain["actor_id"],
                "evidence_event_ids": [observation["event_id"], *chain["evidence_event_ids"]],
            }
        )
    return responses


def _recognition_scope_ref(pattern_category: str, expectation: Mapping[str, Any]) -> str | None:
    if pattern_category == "practice_transmission":
        return str(expectation["source_ref"])
    if pattern_category in {"contested_control_practice", "dissent_distribution", "exclusion_trajectory"}:
        if pattern_category == "contested_control_practice":
            return _normalise_target(expectation["world_target"])
        return _normalise_target({"kind": expectation["cue"]["kind"], "id": expectation["cue"]["target_id"]})
    return None


def _recognized_conclusion(
    recognition: Mapping[str, Any],
    pattern_category: str,
    expected_scope_ref: str | None,
    *,
    expected_actor_id: str,
    response_actor_ids: set[str],
) -> Mapping[str, Any] | None:
    categories = recognition.get("categories")
    if not isinstance(categories, Mapping):
        return None
    entries = categories.get(pattern_category)
    if not isinstance(entries, list):
        return None
    for entry in entries:
        if not isinstance(entry, Mapping) or entry.get("status") != "RECOGNIZED":
            continue
        if expected_scope_ref is not None and entry.get("scope_ref") != expected_scope_ref:
            continue
        if pattern_category == "stable_cooperation_boundary":
            participants = set(entry.get("findings", {}).get("participant_actor_ids", []))
            if expected_actor_id not in participants or not participants.intersection(response_actor_ids):
                continue
        return entry
    return None


def _hash_without(value: Mapping[str, Any], field: str) -> str:
    body = deepcopy(dict(value))
    body.pop(field, None)
    return sha256_json(body)


def _string_list(value: Any, *, nonempty: bool = True) -> list[str] | None:
    if not isinstance(value, list):
        return None
    if nonempty and not value:
        return None
    if any(not isinstance(item, str) or not item for item in value):
        return None
    if len(value) != len(set(value)):
        return None
    return list(value)


def _has_exact_fields(value: Any, fields: frozenset[str]) -> bool:
    return isinstance(value, Mapping) and set(value) == fields


def _narrative_artifact_evidence(
    artifact: Any,
    events: Sequence[Mapping[str, Any]],
    *,
    event_input_hash: str,
) -> tuple[bool, list[str], str, str | None, dict[str, Mapping[str, Any]]]:
    """Verify a native grounded story rather than trusting a status flag.

    The narrative module's native story is intentionally the artifact schema:
    its hash covers the sentences, audience and provenance, while
    ``validate_story_claims`` reconstructs every sentence byte-for-byte from
    the supplied ledger and applies the audience privacy boundary.
    """

    if not isinstance(artifact, Mapping):
        return False, [], "No native evidence-grounded narrative artifact was supplied.", None, {}
    if not _has_exact_fields(artifact, _NARRATIVE_ARTIFACT_FIELDS):
        return False, [], "The narrative artifact does not have the exact native story fields.", None, {}
    if artifact.get("schema_version") != NARRATIVE_SCHEMA_VERSION:
        return False, [], "The narrative artifact does not use the verifiable native story schema.", None, {}
    if artifact.get("rejected") is True or str(artifact.get("status", "")).upper() == "REJECTED":
        return False, [], "The narrative gate explicitly rejected the artifact.", None, {}

    story_hash = artifact.get("story_hash")
    if not isinstance(story_hash, str) or not story_hash:
        return False, [], "The narrative artifact lacks its canonical story hash.", None, {}
    if story_hash != _hash_without(artifact, "story_hash"):
        return False, [], "The narrative story hash does not match its sentences and provenance.", None, {}

    provenance = artifact.get("provenance")
    if not _has_exact_fields(provenance, _NARRATIVE_PROVENANCE_FIELDS):
        return False, [], "The narrative artifact lacks ledger provenance.", story_hash, {}
    if (
        provenance.get("event_input_hash_before") != event_input_hash
        or provenance.get("event_input_hash_after") != event_input_hash
        or provenance.get("read_only_verified") is not True
        or provenance.get("private_payload_graph_embedded") is not False
    ):
        return False, [], "The narrative artifact is not bound to the current input ledger.", story_hash, {}

    sentences = artifact.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        return False, [], "The narrative artifact has no sentence-level evidence mapping.", story_hash, {}
    claim_count = artifact.get("claim_count")
    if (
        not isinstance(claim_count, int)
        or isinstance(claim_count, bool)
        or claim_count != len(sentences)
    ):
        return False, [], "The narrative claim count does not match its sentence mapping.", story_hash, {}
    omitted_count = artifact.get("omitted_visible_event_count")
    if (
        not isinstance(omitted_count, int)
        or isinstance(omitted_count, bool)
        or omitted_count < 0
    ):
        return False, [], "The narrative omission count is invalid.", story_hash, {}
    texts = [sentence.get("text") for sentence in sentences if isinstance(sentence, Mapping)]
    if len(texts) != len(sentences) or any(not isinstance(text, str) or not text for text in texts):
        return False, [], "Every narrative sentence must contain non-empty natural language.", story_hash, {}
    if artifact.get("text") != "\n".join(texts):
        return False, [], "The narrative text is not the exact concatenation of its grounded sentences.", story_hash, {}

    audience = artifact.get("audience")
    if not isinstance(audience, Mapping):
        return False, [], "The narrative artifact lacks an auditable audience boundary.", story_hash, {}
    audience_kind = audience.get("kind")
    if audience_kind == "world_audit":
        if (
            not _has_exact_fields(audience, _WORLD_AUDIENCE_FIELDS)
            or audience.get("truth_scope") != "settled_world_facts"
        ):
            return False, [], "The world narrative audience boundary is malformed.", story_hash, {}
        viewer_id = None
    elif (
        audience_kind == "person"
        and _has_exact_fields(audience, _PERSON_AUDIENCE_FIELDS)
        and isinstance(audience.get("viewer_id"), str)
        and audience["viewer_id"]
        and audience.get("knowledge_scope") == "subject_available_only"
    ):
        viewer_id = str(audience["viewer_id"])
    else:
        return False, [], "The narrative audience is neither world-audit nor a concrete subject.", story_hash, {}

    as_of_tick = artifact.get("as_of_tick")
    if not isinstance(as_of_tick, int) or isinstance(as_of_tick, bool) or as_of_tick < 0:
        return False, [], "The narrative artifact lacks a valid as-of tick.", story_hash, {}
    try:
        validated = validate_story_claims(
            events,
            sentences,
            viewer_id=viewer_id,
            as_of=as_of_tick,
        )
    except (NarrativeEvidenceError, ContractViolation) as exc:
        return False, [], f"The narrative sentence grounding gate rejected the artifact: {exc}", story_hash, {}
    if validated != sentences:
        return False, [], "The narrative sentences differ from their canonical grounded forms.", story_hash, {}

    evidence: list[str] = []
    claims: dict[str, Mapping[str, Any]] = {}
    for sentence in validated:
        claim_id = sentence.get("claim_id")
        sentence_evidence = _string_list(sentence.get("evidence_event_ids"))
        event_ids = _string_list(sentence.get("event_ids"))
        if not isinstance(claim_id, str) or not claim_id or sentence_evidence is None or event_ids is None:
            return False, [], "Every sentence must map a claim ID and complete primary/evidence event IDs.", story_hash, {}
        if claim_id in claims:
            return False, [], "Narrative claim IDs must be unique.", story_hash, {}
        claims[claim_id] = sentence
        evidence.extend(sentence_evidence)
    ordered_evidence = list(dict.fromkeys(evidence))
    return (
        True,
        ordered_evidence,
        "Every narrative sentence was reconstructed from the current ledger with complete evidence.",
        story_hash,
        claims,
    )


def _browser_receipt_evidence(
    artifact: Any,
    *,
    event_input_hash: str,
    narrative_story_hash: str | None,
    narrative_claims: Mapping[str, Mapping[str, Any]],
) -> tuple[bool, list[str], str]:
    """Verify browser-observed sentence, button and click/drilldown receipts.

    A source scan or a caller-provided ``rendered`` boolean is deliberately
    insufficient.  Each receipt is a separately hashed observation produced
    by a browser driver and is tied to the exact narrative and ledger.
    """

    if not isinstance(artifact, Mapping):
        return False, [], "No independent browser receipt artifact was supplied."
    if not _has_exact_fields(artifact, _UI_ARTIFACT_FIELDS):
        return False, [], "The UI artifact does not have the exact browser bundle fields."
    if artifact.get("schema_version") != UI_BROWSER_ARTIFACT_SCHEMA_VERSION:
        return False, [], "The UI artifact is not an independent browser receipt bundle."
    if narrative_story_hash is None or artifact.get("narrative_story_hash") != narrative_story_hash:
        return False, [], "The UI artifact is not bound to the verified narrative hash."
    if artifact.get("event_input_hash") != event_input_hash:
        return False, [], "The UI artifact is not bound to the current input ledger."
    artifact_hash = artifact.get("artifact_hash")
    if not isinstance(artifact_hash, str) or artifact_hash != _hash_without(artifact, "artifact_hash"):
        return False, [], "The UI browser artifact hash is missing or invalid."

    receipts = artifact.get("receipts")
    if not isinstance(receipts, list) or not receipts:
        return False, [], "The UI artifact contains no browser interaction receipt."
    all_evidence: list[str] = []
    all_visible_claim_ids: set[str] = set()
    viewport_classes: set[str] = set()
    page_urls: set[str] = set()
    for receipt in receipts:
        if (
            not _has_exact_fields(receipt, _BROWSER_RECEIPT_FIELDS)
            or receipt.get("schema_version") != BROWSER_RECEIPT_SCHEMA_VERSION
        ):
            return False, all_evidence, "A browser receipt has an invalid schema."
        receipt_hash = receipt.get("receipt_hash")
        if not isinstance(receipt_hash, str) or receipt_hash != _hash_without(receipt, "receipt_hash"):
            return False, all_evidence, "A browser receipt hash is missing or invalid."
        if (
            receipt.get("narrative_story_hash") != narrative_story_hash
            or receipt.get("event_input_hash") != event_input_hash
        ):
            return False, all_evidence, "A browser receipt is stale or bound to a different narrative."
        producer = receipt.get("producer")
        if (
            not _has_exact_fields(producer, _BROWSER_PRODUCER_FIELDS)
            or producer.get("kind") != "independent-browser-driver"
            or not isinstance(producer.get("name"), str)
            or not producer["name"]
            or not isinstance(producer.get("version"), str)
            or not producer["version"]
        ):
            return False, all_evidence, "A browser receipt lacks an independent driver identity."
        viewport = receipt.get("viewport")
        if not _has_exact_fields(viewport, _BROWSER_VIEWPORT_FIELDS):
            return False, all_evidence, "A browser receipt lacks its viewport."
        width = viewport.get("width")
        height = viewport.get("height")
        scale = viewport.get("device_scale_factor")
        if (
            not isinstance(width, int)
            or isinstance(width, bool)
            or width < 240
            or not isinstance(height, int)
            or isinstance(height, bool)
            or height < 240
            or not isinstance(scale, (int, float))
            or isinstance(scale, bool)
            or scale <= 0
        ):
            return False, all_evidence, "A browser receipt viewport is invalid."
        if width <= 767:
            viewport_classes.add("mobile")
        elif width >= 1024:
            viewport_classes.add("desktop")
        else:
            viewport_classes.add("intermediate")
        page_url = receipt.get("page_url")
        if not isinstance(page_url, str) or not page_url.startswith(("http://", "https://")):
            return False, all_evidence, "A browser receipt lacks the tested page URL."
        page_urls.add(page_url)

        visible_sentences = receipt.get("visible_sentences")
        buttons = receipt.get("visible_evidence_buttons")
        drilldowns = receipt.get("evidence_drilldowns")
        if not isinstance(visible_sentences, list) or not visible_sentences:
            return False, all_evidence, "The browser receipt contains no actually visible narrative sentence."
        if not isinstance(buttons, list) or not isinstance(drilldowns, list):
            return False, all_evidence, "The browser receipt lacks visible buttons or click drilldowns."

        button_by_claim: dict[str, Mapping[str, Any]] = {}
        for button in buttons:
            if (
                not _has_exact_fields(button, _VISIBLE_BUTTON_FIELDS)
                or not isinstance(button.get("claim_id"), str)
            ):
                return False, all_evidence, "A visible evidence button lacks its narrative claim ID."
            if not isinstance(button.get("label"), str) or not button["label"]:
                return False, all_evidence, "A visible evidence button lacks a visible label."
            if button["claim_id"] in button_by_claim:
                return False, all_evidence, "A browser receipt duplicates a claim evidence button."
            button_by_claim[str(button["claim_id"])] = button

        drilldown_by_claim: dict[str, Mapping[str, Any]] = {}
        for drilldown in drilldowns:
            if (
                not _has_exact_fields(drilldown, _DRILLDOWN_FIELDS)
                or not isinstance(drilldown.get("claim_id"), str)
            ):
                return False, all_evidence, "A click drilldown lacks its narrative claim ID."
            if drilldown["claim_id"] in drilldown_by_claim:
                return False, all_evidence, "A browser receipt duplicates a claim drilldown."
            drilldown_by_claim[str(drilldown["claim_id"])] = drilldown

        seen_visible: set[str] = set()
        for visible in visible_sentences:
            if not _has_exact_fields(visible, _VISIBLE_SENTENCE_FIELDS):
                return False, all_evidence, "A visible sentence observation is malformed."
            claim_id = visible.get("claim_id")
            text = visible.get("text")
            claim = narrative_claims.get(str(claim_id)) if isinstance(claim_id, str) else None
            if claim is None or text != claim.get("text") or claim_id in seen_visible:
                return False, all_evidence, "A visible sentence does not exactly match a unique verified narrative claim."
            seen_visible.add(str(claim_id))
            expected_ids = _string_list(claim.get("evidence_event_ids"))
            button = button_by_claim.get(str(claim_id))
            drilldown = drilldown_by_claim.get(str(claim_id))
            if expected_ids is None or button is None or drilldown is None:
                return False, all_evidence, "A visible sentence lacks its visible evidence button or click result."
            button_ids = _string_list(button.get("evidence_event_ids"))
            clicked_ids = _string_list(drilldown.get("clicked_evidence_event_ids"))
            displayed_ids = _string_list(drilldown.get("visible_evidence_event_ids"))
            if button_ids != expected_ids or clicked_ids != expected_ids or displayed_ids != expected_ids:
                return False, all_evidence, "The visible button, click request and displayed drilldown do not expose the sentence's exact evidence IDs."
            all_evidence.extend(expected_ids)
        if set(button_by_claim) != seen_visible or set(drilldown_by_claim) != seen_visible:
            return False, all_evidence, "The browser receipt contains a button or drilldown without a matching visible sentence."
        all_visible_claim_ids.update(seen_visible)

    if len(page_urls) != 1:
        return False, all_evidence, "Desktop and mobile receipts do not cover the same tested page URL."
    if not {"desktop", "mobile"}.issubset(viewport_classes):
        return False, all_evidence, "The UI artifact lacks both desktop and mobile browser receipts."
    if all_visible_claim_ids != set(narrative_claims):
        return False, all_evidence, "The browser receipts do not cover every verified narrative sentence."

    supplied_evidence = _string_list(artifact.get("evidence_event_ids"))
    ordered_evidence = list(dict.fromkeys(all_evidence))
    if supplied_evidence is None or set(supplied_evidence) != set(ordered_evidence):
        return False, ordered_evidence, "The UI artifact evidence index does not exactly cover its browser receipts."
    return True, ordered_evidence, "Independent browser receipts observed sentences, evidence buttons and exact click drilldowns."


def _external_source(value: Any, label: str) -> tuple[Any, str | None, Any]:
    if value is None:
        return None, None, lambda: None
    _require(isinstance(value, Mapping), f"{label} result must be an object")
    before = sha256_json(value)
    return deepcopy(dict(value)), before, lambda: value


def diagnose_first_break(
    events: Any,
    expectation: Mapping[str, Any],
    state: Any = None,
    *,
    recognition: Mapping[str, Any] | None = None,
    narrative: Mapping[str, Any] | None = None,
    ui: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return the earliest unsupported stage in one expected causal chain.

    Required expectation fields are ``actor_id``, ``world_target`` (or
    ``target``) with ``kind`` object/space and ``id``, and ``cue`` with a
    concrete runtime cue ``kind`` and ``target_id``. ``source_ref`` defaults to
    the world target ID; ``pattern_category`` defaults to practice transmission.
    """

    _require(isinstance(expectation, Mapping), "expected causal chain must be an object")
    expected = deepcopy(dict(expectation))
    actor_id = expected.get("actor_id")
    world_target = expected.get("world_target", expected.get("target"))
    cue = expected.get("cue")
    _require(isinstance(actor_id, str) and actor_id, "expected chain actor_id is required")
    _require(isinstance(world_target, Mapping), "expected chain world_target is required")
    _require(world_target.get("kind") in {"object", "space"}, "world_target kind must be object or space")
    _require(isinstance(world_target.get("id"), str) and world_target["id"], "world_target ID is required")
    _require(isinstance(cue, Mapping), "expected chain cue is required")
    _require(isinstance(cue.get("kind"), str) and cue["kind"], "expected cue kind is required")
    _require(isinstance(cue.get("target_id"), str) and cue["target_id"], "expected cue target_id is required")
    expected["world_target"] = {"kind": world_target["kind"], "id": world_target["id"]}
    expected["cue"] = {"kind": cue["kind"], "target_id": cue["target_id"]}
    expected["source_ref"] = str(expected.get("source_ref", world_target["id"]))
    expected["pattern_category"] = str(expected.get("pattern_category", "practice_transmission"))
    _require(expected["pattern_category"] in CATEGORY_KEYS, "expected pattern category is invalid")

    working_events, event_before, event_getter = _event_source(events)
    working_state, state_before, state_getter = _state_source(state)
    replayed_state = StateReducer.replay(working_events).snapshot()
    state_matches_event_replay = (
        working_state is None
        or sha256_json(working_state) == sha256_json(replayed_state)
    )
    _require(
        state_matches_event_replay,
        "supplied state does not exactly match state recomputed from the event journal",
    )
    supplied_recognition, recognition_before, recognition_getter = _external_source(recognition, "recognition")
    supplied_narrative, narrative_before, narrative_getter = _external_source(narrative, "narrative")
    supplied_ui, ui_before, ui_getter = _external_source(ui, "ui")
    by_id, children, sequence_by_id = _graph(working_events)
    chains = _decision_chains(working_events, by_id, children)
    steps: list[dict[str, Any]] = []

    def satisfied(code: str, evidence: Sequence[str], reason: str) -> None:
        steps.append(
            {
                "code": code,
                "stage": _STAGE_NAMES[code],
                "status": "SATISFIED",
                "reason": reason,
                "evidence_event_ids": _ordered_evidence(set(evidence), sequence_by_id),
            }
        )

    def finish(first_break_code: str | None, reason: str, evidence: Sequence[str] = ()) -> dict[str, Any]:
        if first_break_code is not None:
            steps.append(
                {
                    "code": first_break_code,
                    "stage": _STAGE_NAMES[first_break_code],
                    "status": "BREAK",
                    "reason": reason,
                    "evidence_event_ids": _ordered_evidence(set(evidence), sequence_by_id),
                }
            )
        completed_codes = {step["code"] for step in steps}
        for code in BREAK_CODES:
            if code not in completed_codes:
                steps.append(
                    {
                        "code": code,
                        "stage": _STAGE_NAMES[code],
                        "status": "NOT_EVALUATED",
                        "reason": "An earlier causal break prevents evaluation of this stage.",
                        "evidence_event_ids": [],
                    }
                )
        event_after = _finish_guard(event_before, event_getter, "event")
        state_after = _finish_guard(state_before, state_getter, "state")
        recognition_after = _finish_guard(recognition_before, recognition_getter, "recognition")
        narrative_after = _finish_guard(narrative_before, narrative_getter, "narrative")
        ui_after = _finish_guard(ui_before, ui_getter, "ui")
        return {
            "schema_version": DIAGNOSTIC_SCHEMA_VERSION,
            "status": "PASS" if first_break_code is None else "FAIL",
            "first_break_code": first_break_code,
            "reason": reason,
            "expected_chain": deepcopy(expected),
            "steps": steps,
            "evidence_event_ids": _ordered_evidence(
                {event_id for step in steps for event_id in step["evidence_event_ids"]},
                sequence_by_id,
            ),
            "completion_is_not_evidence": True,
            "input_integrity": {
                "event_input_hash_before": event_before,
                "event_input_hash_after": event_after,
                "state_input_hash_before": state_before,
                "state_input_hash_after": state_after,
                "recognition_input_hash_before": recognition_before,
                "recognition_input_hash_after": recognition_after,
                "narrative_input_hash_before": narrative_before,
                "narrative_input_hash_after": narrative_after,
                "ui_input_hash_before": ui_before,
                "ui_input_hash_after": ui_after,
                "state_matches_event_replay": state_matches_event_replay,
                "read_only_verified": (
                    event_before == event_after
                    and state_before == state_after
                    and recognition_before == recognition_after
                    and narrative_before == narrative_after
                    and ui_before == ui_after
                ),
            },
        }

    entity_evidence, seed_events = _world_entity_evidence(working_events, expected["world_target"])
    if not entity_evidence:
        return finish("NO_WORLD_OBJECT", "The expected physical object/space does not exist in recorded world facts.")
    satisfied("NO_WORLD_OBJECT", entity_evidence, "The expected physical entity has a recorded world origin.")

    access_evidence, access_error = _access_affordance_evidence(
        working_events, expected["world_target"], seed_events
    )
    if access_error is not None:
        return finish("NO_ACCESS_AFFORDANCE", access_error, access_evidence)
    satisfied("NO_ACCESS_AFFORDANCE", access_evidence, "A concrete location/containment or portal path is recorded.")

    observations = _relevant_observations(
        working_events,
        actor_id=actor_id,
        source_ref=expected["source_ref"],
        world_evidence_ids=set(entity_evidence),
    )
    if not observations:
        return finish("NOT_OBSERVED", "The expected actor never recorded contact with the source/world evidence.", entity_evidence)
    satisfied("NOT_OBSERVED", [event["event_id"] for event in observations], "Actor-local observation evidence exists.")

    interpretations = _relevant_interpretations(working_events, observations, actor_id)
    if not interpretations:
        return finish(
            "NOT_INTERPRETED",
            "Observed evidence has no actor-private interpretation child.",
            [event["event_id"] for event in observations],
        )
    satisfied(
        "NOT_INTERPRETED",
        [event["event_id"] for event in interpretations],
        "An actor-private interpretation names the observation.",
    )

    memories = _relevant_memories(
        working_events, interpretations, actor_id, expected["source_ref"]
    )
    if not memories:
        return finish(
            "NOT_RETAINED",
            "The interpretation was not retained or revised as actor-private practice memory.",
            [event["event_id"] for event in interpretations],
        )
    memory_ids = {event["event_id"] for event in memories}
    satisfied("NOT_RETAINED", list(memory_ids), "A source-linked actor-private practice memory exists.")

    def contributed_signatures(chain: Mapping[str, Any]) -> set[str]:
        contributions = chain["candidate"]["payload"].get(
            "memory_candidate_contributions", {}
        )
        return {
            signature
            for memory_event_id in memory_ids
            for signature in contributions.get(memory_event_id, [])
        }

    relevant_chains = [
        chain
        for chain in chains
        if chain["actor_id"] == actor_id and bool(contributed_signatures(chain))
    ]
    if not relevant_chains:
        return finish(
            "NO_CANDIDATE",
            "Retained practice memory never contributed to an ordinary candidate set.",
            list(memory_ids),
        )
    primary = max(
        relevant_chains,
        key=lambda chain: (
            int(
                chain["selection"] is not None
                and chain["selection"]["payload"].get("candidate", {}).get("signature")
                in contributed_signatures(chain)
            ),
            _candidate_progress(chain),
            chain["candidate"]["sequence"],
        ),
    )
    satisfied(
        "NO_CANDIDATE",
        [primary["candidate"]["event_id"], *memory_ids],
        "The candidate set explicitly names activated practice memory and preserves alternatives.",
    )

    selected_signature = (
        None
        if primary["selection"] is None
        else primary["selection"]["payload"].get("candidate", {}).get("signature")
    )
    if primary["selection"] is None or selected_signature not in contributed_signatures(primary):
        return finish(
            "NOT_SELECTED",
            "No candidate contributed by the expected retained memory was selected.",
            [primary["candidate"]["event_id"]]
            + ([] if primary["selection"] is None else [primary["selection"]["event_id"]]),
        )
    satisfied(
        "NOT_SELECTED",
        [primary["selection"]["event_id"]],
        "The selected candidate is explicitly attributed to the expected retained memory.",
    )

    settlement = primary["settlement"]
    if primary["attempt"] is None:
        return finish("ATTEMPT_FAILED", "The selected candidate was never physically attempted.", [primary["selection"]["event_id"]])
    if settlement is None:
        return finish("ATTEMPT_FAILED", "The physical attempt has no settlement.", [primary["attempt"]["event_id"]])
    if settlement["payload"].get("status") != "COMPLETED":
        return finish(
            "ATTEMPT_FAILED",
            f"The physical attempt settled as {settlement['payload'].get('status')}: {settlement['payload'].get('reason')}",
            [primary["attempt"]["event_id"], settlement["event_id"]],
        )
    if not primary["effects"]:
        return finish(
            "ATTEMPT_FAILED",
            "The completed settlement produced no expected world-visible effect.",
            [primary["attempt"]["event_id"], settlement["event_id"]],
        )
    primary_effect_ids = {event["event_id"] for event in primary["effects"]}
    satisfied(
        "ATTEMPT_FAILED",
        [primary["attempt"]["event_id"], settlement["event_id"], *primary_effect_ids],
        "Attempt, completed settlement, and world-visible effect are all recorded.",
    )

    cue_target_ref = _normalise_target(
        {"kind": expected["cue"]["kind"], "id": expected["cue"]["target_id"]}
    )
    _require(cue_target_ref is not None, "expected cue cannot be normalized")
    responses = _social_responses(
        chains,
        by_id,
        actor_id=actor_id,
        cue_target_ref=cue_target_ref,
        effect_event_ids=primary_effect_ids,
        after_sequence=max(event["sequence"] for event in primary["effects"]),
    )
    if not responses:
        return finish(
            "NO_SOCIAL_RESPONSE",
            "No different actor observed the effect and completed a concrete signal/body/object response.",
            list(primary_effect_ids),
        )
    response_evidence = {
        event_id for response in responses for event_id in response["evidence_event_ids"]
    }
    satisfied(
        "NO_SOCIAL_RESPONSE",
        list(response_evidence),
        "A different actor observed the effect and produced a settled concrete response.",
    )

    event_input_hash = sha256_json(working_events)
    recomputed_recognition = recognize_civilization_patterns(
        working_events,
        None if working_state is None else replayed_state,
        enabled=True,
    )
    recognition_result = (
        recomputed_recognition if supplied_recognition is None else supplied_recognition
    )
    recognition_matches_recomputation = (
        supplied_recognition is None
        or sha256_json(supplied_recognition) == sha256_json(recomputed_recognition)
    )
    expected_scope = _recognition_scope_ref(expected["pattern_category"], expected)
    recognized = _recognized_conclusion(
        recognition_result,
        expected["pattern_category"],
        expected_scope,
        expected_actor_id=actor_id,
        response_actor_ids={response["actor_id"] for response in responses},
    )
    recognition_integrity = recognition_result.get("input_integrity", {})
    recognized_evidence = [] if recognized is None else list(recognized.get("evidence_event_ids", []))
    recognition_is_current = (
        recognition_matches_recomputation
        and isinstance(recognition_integrity, Mapping)
        and recognition_result.get("recognizer_enabled") is True
        and recognition_integrity.get("read_only_verified") is True
        and recognition_integrity.get("event_input_hash_before") == event_input_hash
        and recognition_integrity.get("event_input_hash_after") == event_input_hash
        and bool(recognized_evidence)
        and set(recognized_evidence).issubset(by_id)
    )
    if recognized is None or not recognition_is_current:
        return finish(
            "PATTERN_NOT_RECOGNIZED",
            "The supplied recognition (if any) did not exactly match a current read-only recomputation with a thresholded, evidence-backed conclusion for the expected category and scope.",
            list(response_evidence),
        )
    satisfied(
        "PATTERN_NOT_RECOGNIZED",
        recognized_evidence,
        "A thresholded read-only conclusion covers the expected source/target scope.",
    )

    (
        narrative_ok,
        narrative_evidence,
        narrative_reason,
        narrative_story_hash,
        narrative_claims,
    ) = _narrative_artifact_evidence(
        supplied_narrative,
        working_events,
        event_input_hash=event_input_hash,
    )
    if (
        not narrative_ok
        or not set(narrative_evidence).issubset(by_id)
        or not set(narrative_evidence).intersection(recognized_evidence)
    ):
        if narrative_ok:
            narrative_reason = "The narrative evidence is absent from the journal or disconnected from the recognized conclusion."
        return finish("NARRATIVE_REJECTED", narrative_reason, narrative_evidence)
    satisfied("NARRATIVE_REJECTED", narrative_evidence, narrative_reason)

    ui_ok, ui_evidence, ui_reason = _browser_receipt_evidence(
        supplied_ui,
        event_input_hash=event_input_hash,
        narrative_story_hash=narrative_story_hash,
        narrative_claims=narrative_claims,
    )
    if (
        not ui_ok
        or not set(ui_evidence).issubset(by_id)
        or not set(ui_evidence).intersection(narrative_evidence)
    ):
        if ui_ok:
            ui_reason = "The UI evidence is absent from the journal or disconnected from the accepted narrative."
        return finish("UI_NOT_RENDERED", ui_reason, ui_evidence)
    satisfied("UI_NOT_RENDERED", ui_evidence, ui_reason)
    return finish(
        None,
        "All twelve evidence gates were explicitly evaluated; process completion itself was not used as evidence.",
    )


__all__ = [
    "BROWSER_RECEIPT_SCHEMA_VERSION",
    "BREAK_CODES",
    "DIAGNOSTIC_SCHEMA_VERSION",
    "UI_BROWSER_ARTIFACT_SCHEMA_VERSION",
    "diagnose_first_break",
]
