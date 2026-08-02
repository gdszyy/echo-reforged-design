"""Independent invariant, privacy, causality, and narrative acceptance audit."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Iterable, Mapping

from .analysis import compute_metrics, detect_macro_patterns
from .canonical import sha256_json
from .civilization import (
    carried_mass,
    object_accessible,
    object_total_mass,
    observable_world_payload,
    resolve_object_context,
    visible_object_obstruction,
    visible_object_projection,
    visible_signal_projection,
)
from .contracts import (
    WORLD_MUTATION_KINDS,
    expected_primary_action_fact_kind,
)
from .errors import ContractViolation, NarrativeEvidenceError
from .journal import EventJournal
from .narrative import person_story, validate_story_claims, world_story
from .state import StateReducer


def _check(check_id: str, passed: bool, detail: str, evidence: Iterable[str] = ()) -> dict[str, Any]:
    return {
        "check_id": check_id,
        "status": "PASS" if passed else "FAIL",
        "detail": detail,
        "evidence_event_ids": sorted(set(evidence)),
    }


def _one_parent(event: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]], kind: str) -> Mapping[str, Any] | None:
    matches = [by_id[parent_id] for parent_id in event["parent_event_ids"] if by_id[parent_id]["kind"] == kind]
    return matches[0] if len(matches) == 1 else None


def _validate_local_projection(
    event: Mapping[str, Any], state: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]
) -> list[str]:
    """Return projection mismatch descriptions for runtime-produced observations."""

    payload = event["payload"]
    if payload.get("perception_mode") == "controlled-sensor" and "objects" not in state:
        return []
    if payload.get("perception_mode") in {
        "direct_practice_source_contact",
        "direct_target_inspection",
        "observed_concrete_response",
        "current_physical_situation",
    }:
        return _validate_civilization_projection(event, state, by_id)
    projection = payload.get("projection")
    if not isinstance(projection, Mapping):
        return ["projection is not an object"]
    actor = state["actors"].get(event["owner_actor_id"])
    if actor is None:
        return ["observer is absent from state"]
    account = state["accounts"][actor["account_id"]]
    location_id = actor["location_id"]
    accessible_food = 0
    accessible_ore = 0
    for local in state["accounts"].values():
        if (
            actor.get("space_id") is None
            and local["location_id"] == location_id
            and local["account_kind"] in {"location", "environment"}
        ):
            accessible_food += local["balances"].get("food", 0)
            accessible_ore += local["balances"].get("ore", 0)
    dependents = [
        actor_id
        for actor_id, other in sorted(state["actors"].items())
        if actor_id != event["owner_actor_id"]
        and other["alive"]
        and other["stage"] == "dependent"
        and other["location_id"] == location_id
        and other.get("space_id") == actor.get("space_id")
        and state["accounts"][other["account_id"]]["balances"].get("food", 0) == 0
    ]
    expected = {
        "actor_id": event["owner_actor_id"],
        "location_id": location_id,
        "own_food": account["balances"].get("food", 0),
        "own_ore": account["balances"].get("ore", 0),
        "local_accessible_food": accessible_food,
        "local_accessible_ore": accessible_ore,
        "own_stress": actor["stress"],
        "nearby_dependents_without_food": dependents,
    }
    mismatches = [f"{key}: expected {value!r}, got {projection.get(key)!r}" for key, value in expected.items() if projection.get(key) != value]
    arrivals = [
        by_id[parent_id]
        for parent_id in event["parent_event_ids"]
        if by_id[parent_id]["kind"] == "signal_arrived"
    ]
    if len(arrivals) > 1:
        mismatches.append("observation has more than one current signal arrival")
    expected_signal = None
    if len(arrivals) == 1:
        arrived = arrivals[0]["payload"]
        expected_signal = {
            field: deepcopy(arrived.get(field))
            for field in (
                "signal_id",
                "operation_domain",
                "physical_form",
                "semantic_payload_sha256",
                "trace_tokens",
                "source_identity_visible",
                "perceived_source_actor_id",
                "emitted_tick",
                "expires_tick",
                "location_id",
                "space_id",
            )
        }
    if projection.get("current_signal") != expected_signal:
        mismatches.append(
            f"current_signal: expected {expected_signal!r}, got {projection.get('current_signal')!r}"
        )
    return mismatches


def _validate_civilization_projection(
    event: Mapping[str, Any], state: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]
) -> list[str]:
    """Independently recompute a v2 actor-local physical projection."""

    payload = event["payload"]
    projection = payload.get("projection")
    if not isinstance(projection, Mapping):
        return ["projection is not an object"]
    actor_id = event["owner_actor_id"]
    actor = state["actors"].get(actor_id)
    if actor is None:
        return ["observer is absent from state"]
    mode = payload.get("perception_mode")
    mismatches: list[str] = []

    def mismatch(key: str, expected: Any, actual: Any) -> None:
        if actual != expected:
            mismatches.append(f"{key}: expected {expected!r}, got {actual!r}")

    if mode == "current_physical_situation":
        mismatch("actor_location_id", actor["location_id"], projection.get("actor_location_id"))
        mismatch("actor_space_id", actor.get("space_id"), projection.get("actor_space_id"))
        mismatch("carried_mass_u64", carried_mass(state, actor_id), projection.get("carried_mass_u64"))
        mismatch("carry_capacity_u64", actor["carry_capacity_u64"], projection.get("carry_capacity_u64"))
        cue = projection.get("cue")
        if not isinstance(cue, Mapping):
            return [*mismatches, "cue is not an object"]
        kind = cue.get("kind")
        target_id = cue.get("target_id")
        if kind in {
            "object_access",
            "object_return",
            "object_response",
            "container_access",
            "object_lock",
            "object_unlock",
            "body_block",
            "body_unblock",
        } and target_id in state.get("objects", {}):
            obstruction_id = visible_object_obstruction(state, actor_id, target_id)
            if state["objects"][target_id]["object_kind"] == "portal":
                accessible = obstruction_id is not None
                reason = (
                    "object-in-physical-reach"
                    if accessible
                    else "object-not-in-physical-reach"
                )
            else:
                accessible, reason = object_accessible(state, actor_id, target_id)
            mismatch(
                "target_object",
                visible_object_projection(state, target_id) if accessible else None,
                projection.get("target_object"),
            )
            mismatch(
                "resolved_context",
                resolve_object_context(state, target_id) if accessible else None,
                projection.get("resolved_context"),
            )
            mismatch("physically_accessible", accessible, projection.get("physically_accessible"))
            mismatch("access_reason", reason, projection.get("access_reason"))
            mismatch(
                "access_obstruction_object",
                None if accessible or obstruction_id is None else visible_object_projection(state, obstruction_id),
                projection.get("access_obstruction_object"),
            )
            mismatch(
                "body_blocker_actor_id",
                None if obstruction_id is None else state["body_blocks"].get(obstruction_id),
                projection.get("body_blocker_actor_id"),
            )
        elif kind in {"space_entry", "space_exit", "signal_response"} and target_id in state.get("spaces", {}):
            space = state["spaces"][target_id]
            portal_id = space["portal_object_id"]
            occupants = sorted(
                item_id
                for item_id, item in state["actors"].items()
                if item["alive"] and item.get("space_id") == target_id
            ) if actor.get("space_id") == target_id else []
            mismatch("target_space", space, projection.get("target_space"))
            mismatch("portal", visible_object_projection(state, portal_id), projection.get("portal"))
            mismatch("occupant_actor_ids", occupants, projection.get("occupant_actor_ids"))
            mismatch("body_blocker_actor_id", state["body_blocks"].get(portal_id), projection.get("body_blocker_actor_id"))
        elif kind == "travel":
            mismatch("destination_location_id", target_id, projection.get("destination_location_id"))
            mismatch(
                "adjacent",
                target_id in state["locations"][actor["location_id"]]["neighbors"],
                projection.get("adjacent"),
            )
        expected_signal = None
        cue_signal_id = cue.get("signal_event_id")
        if cue_signal_id is not None:
            source = by_id.get(cue_signal_id)
            if (
                source is None
                or source["kind"] != "signal_emitted"
                or cue_signal_id not in event["parent_event_ids"]
            ):
                mismatches.append("cue signal is not one direct emitted-signal parent")
            else:
                expected_signal = {
                    **visible_signal_projection(source["payload"]),
                    "source_event_id": source["event_id"],
                }
        mismatch("current_signal", expected_signal, projection.get("current_signal"))
        return mismatches

    if mode == "direct_practice_source_contact":
        source_ref = projection.get("source_ref")
        if source_ref in state.get("objects", {}):
            item = state["objects"][source_ref]
            mismatch("source_kind", item["trace_medium"], projection.get("source_kind"))
            mismatch("visible_mark_tokens", item["mark_tokens"], projection.get("visible_mark_tokens"))
            mismatch("carrier_context", resolve_object_context(state, source_ref), projection.get("carrier_context"))
        elif source_ref in by_id:
            source = by_id[source_ref]
            mismatch("observed_kind", source["kind"], projection.get("observed_kind"))
            mismatch("observable_payload", observable_world_payload(source), projection.get("observable_payload"))
        else:
            mismatches.append("practice source is absent from state and event input")
        response_projection = projection.get("revision_response")
        if response_projection is not None:
            response_id = response_projection.get("event_id") if isinstance(response_projection, Mapping) else None
            response = by_id.get(response_id)
            if response is None:
                mismatches.append("revision response projection has no source event")
            else:
                mismatch("revision_response.kind", response["kind"], response_projection.get("kind"))
                identity_visible = (
                    response["kind"] != "signal_emitted"
                    or response["payload"].get("source_identity_visible") is True
                )
                mismatch(
                    "revision_response.actor_identity_visible",
                    identity_visible,
                    response_projection.get("actor_identity_visible"),
                )
                mismatch(
                    "revision_response.actor_id",
                    response["actor_id"] if identity_visible else None,
                    response_projection.get("actor_id"),
                )
                mismatch(
                    "revision_response.observable_payload",
                    observable_world_payload(response),
                    response_projection.get("observable_payload"),
                )
        return mismatches

    if mode == "direct_target_inspection":
        target = projection.get("target")
        if not isinstance(target, Mapping):
            return ["inspection target is not an object"]
        target_id = target.get("id")
        if target.get("kind") == "object" and target_id in state.get("objects", {}):
            mismatch("physical_state", visible_object_projection(state, target_id), projection.get("physical_state"))
        elif target.get("kind") == "space" and target_id in state.get("spaces", {}):
            mismatch("physical_state", state["spaces"][target_id], projection.get("physical_state"))
            occupants = sorted(
                item_id
                for item_id, item in state["actors"].items()
                if item["alive"] and item.get("space_id") == target_id
            ) if actor.get("space_id") == target_id else []
            mismatch("occupant_actor_ids", occupants, projection.get("occupant_actor_ids"))
        elif target.get("kind") == "signal" and target_id in state.get("signals", {}):
            mismatch("physical_state", visible_signal_projection(state["signals"][target_id]), projection.get("physical_state"))
        else:
            mismatches.append("inspection target is absent from local state")
        return mismatches

    if mode == "observed_concrete_response":
        observed = projection.get("observed_response_event_ids")
        mismatch("observed_response_event_ids", payload.get("observed_event_ids"), observed)
        for event_id in observed or []:
            if event_id not in by_id or event_id not in event["parent_event_ids"]:
                mismatches.append(f"observed response is not a direct available parent: {event_id}")
        return mismatches

    return [f"unsupported civilization perception mode: {mode}"]


def run_audit(
    events: EventJournal | Iterable[Mapping[str, Any]],
    state: StateReducer | Mapping[str, Any],
    *,
    cycle_ticks: int = 100,
    story_claim_limit: int = 60,
    narrative_actor_ids: Iterable[str] | None = None,
    check_macro: bool = True,
    check_narrative: bool = True,
) -> dict[str, Any]:
    """Run acceptance invariants without mutating the journal or supplied state."""

    supplied_events = events.export() if isinstance(events, EventJournal) else [deepcopy(dict(item)) for item in events]
    supplied_state = state.snapshot() if hasattr(state, "snapshot") else deepcopy(dict(state))
    input_event_hash = sha256_json(supplied_events)
    input_state_hash = sha256_json(supplied_state)
    checks: list[dict[str, Any]] = []
    anomalies: list[dict[str, Any]] = []

    try:
        journal = EventJournal.replay(supplied_events, cycle_ticks=cycle_ticks)
        replayed = StateReducer.replay(journal.export())
        checks.append(
            _check(
                "journal-replay",
                True,
                "event schema, hash chain, parent closure, time order, privacy lineage and semantic references replayed",
                [journal.export()[-1]["event_id"]],
            )
        )
        state_match = replayed.snapshot_hash() == sha256_json(supplied_state)
        checks.append(_check("state-replay-equivalence", state_match, "replayed state equals supplied state"))
        if not state_match:
            anomalies.append({"code": "STATE_REPLAY_MISMATCH"})
    except Exception as exc:
        checks.append(_check("journal-replay", False, f"{type(exc).__name__}: {exc}"))
        anomalies.append({"code": "JOURNAL_REPLAY_REJECTED", "exception_type": type(exc).__name__, "message": str(exc)})
        return {
            "schema_version": "mcsk-ecosystem-audit-v1",
            "verdict": "FAIL",
            "checks": checks,
            "anomalies": anomalies,
            "input_event_hash_before": input_event_hash,
            "input_event_hash_after": sha256_json(supplied_events),
            "input_state_hash_before": input_state_hash,
            "input_state_hash_after": sha256_json(supplied_state),
        }

    ordered = journal.export()
    by_id = {event["event_id"]: event for event in ordered}

    root_payload = ordered[0]["payload"]
    civilization_seed_errors: list[str] = []
    has_civilization_root = all(
        field in root_payload for field in ("objects", "spaces", "actor_spaces")
    )
    seed_specs = (
        (
            "physical_actor_seeded",
            "actor",
            "actor_id",
            {item["actor_id"] for item in root_payload.get("actors", [])},
        ),
        (
            "physical_space_seeded",
            "space",
            "space_id",
            {item["space_id"] for item in root_payload.get("spaces", [])},
        ),
        (
            "physical_object_seeded",
            "object",
            "object_id",
            {item["object_id"] for item in root_payload.get("objects", [])},
        ),
    )
    seed_evidence: list[str] = []
    for kind, payload_field, id_field, expected_ids in seed_specs:
        actual = [event for event in ordered if event["kind"] == kind]
        seed_evidence.extend(event["event_id"] for event in actual)
        actual_ids = {
            event["payload"].get(payload_field, {}).get(id_field)
            for event in actual
        }
        required_ids = expected_ids if has_civilization_root else set()
        if actual_ids != required_ids or len(actual) != len(required_ids):
            civilization_seed_errors.append(
                f"{kind}: expected {sorted(required_ids)}, got {sorted(str(item) for item in actual_ids)}"
            )
    checks.append(
        _check(
            "complete-root-physical-expansion",
            not civilization_seed_errors,
            "every root actor, space and object has exactly one citable tick-zero physical seed"
            if not civilization_seed_errors
            else "; ".join(civilization_seed_errors),
            seed_evidence,
        )
    )
    anomalies.extend(
        {"code": "INCOMPLETE_ROOT_PHYSICAL_EXPANSION", "detail": item}
        for item in civilization_seed_errors
    )

    local_mismatches: list[dict[str, Any]] = []
    incremental = StateReducer()
    for event in ordered:
        if event["kind"] == "observation_recorded" and incremental.state is not None:
            for message in _validate_local_projection(event, incremental.state, by_id):
                local_mismatches.append({"event_id": event["event_id"], "message": message})
        incremental.apply(event)
    checks.append(
        _check(
            "local-observation-boundary",
            not local_mismatches,
            "runtime observations equal own/local state at their event boundary"
            if not local_mismatches
            else f"{len(local_mismatches)} local projection mismatches",
            [item["event_id"] for item in local_mismatches],
        )
    )
    anomalies.extend({"code": "LOCAL_OBSERVATION_MISMATCH", **item} for item in local_mismatches)

    chain_errors: list[dict[str, str]] = []
    settlement_ids: list[str] = []
    for settlement in (event for event in ordered if event["kind"] == "action_settled"):
        settlement_ids.append(settlement["event_id"])
        attempt = _one_parent(settlement, by_id, "action_attempted")
        selection = None if attempt is None else _one_parent(attempt, by_id, "candidate_selected")
        candidates = None if selection is None else _one_parent(selection, by_id, "candidates_generated")
        belief = None if candidates is None else _one_parent(candidates, by_id, "belief_updated")
        prepared = None if candidates is None else _one_parent(candidates, by_id, "action_prepared")
        decision_state = belief if belief is not None else prepared
        interpretation = None if decision_state is None else _one_parent(decision_state, by_id, "interpretation_formed")
        observation = None if interpretation is None else _one_parent(interpretation, by_id, "observation_recorded")
        boundary = None if observation is None else _one_parent(observation, by_id, "decision_boundary_opened")
        if any(
            item is None
            for item in (attempt, selection, candidates, decision_state, interpretation, observation, boundary)
        ):
            chain_errors.append({"event_id": settlement["event_id"], "message": "incomplete decision ancestry"})
    checks.append(
        _check(
            "complete-individual-causal-chain",
            not chain_errors,
            f"{len(settlement_ids)} settlements have observation→private decision state→candidate→selection→attempt ancestry",
            settlement_ids if not chain_errors else [item["event_id"] for item in chain_errors],
        )
    )
    anomalies.extend({"code": "INCOMPLETE_ACTION_CHAIN", **item} for item in chain_errors)

    mutation_errors: list[str] = []
    for event in ordered:
        if event["kind"] not in WORLD_MUTATION_KINDS:
            continue
        parents = [by_id[parent_id] for parent_id in event["parent_event_ids"]]
        if not any(
            parent["kind"] in {"action_settled", "lifecycle_settled", "environment_settled"}
            and parent["payload"].get("status") == "COMPLETED"
            for parent in parents
        ):
            mutation_errors.append(event["event_id"])
    checks.append(
        _check(
            "settlement-before-world-mutation",
            not mutation_errors,
            "every authoritative mutation has a completed direct settlement parent",
            mutation_errors,
        )
    )

    children_by_id: dict[str, list[Mapping[str, Any]]] = {}
    for candidate in ordered:
        for parent_id in candidate["parent_event_ids"]:
            children_by_id.setdefault(parent_id, []).append(candidate)
    closure_errors: list[dict[str, str]] = []
    for settlement in (
        event
        for event in ordered
        if event["kind"] in {"action_settled", "lifecycle_settled", "environment_settled"}
    ):
        actual = [
            child
            for child in children_by_id.get(settlement["event_id"], [])
            if child["kind"] in WORLD_MUTATION_KINDS
        ]
        status = settlement["payload"].get("status")
        if status != "COMPLETED":
            if actual:
                closure_errors.append(
                    {"event_id": settlement["event_id"], "message": "rejected settlement has world effects"}
                )
            continue
        if settlement["kind"] == "action_settled":
            expected_primary = expected_primary_action_fact_kind(
                settlement["payload"]
            )
            primary = [child for child in actual if child["kind"] != "body_state_changed"]
            body = [child["payload"] for child in actual if child["kind"] == "body_state_changed"]
            expected_body = settlement["payload"].get("body_effect_commitments", [])
            if (
                (expected_primary is None and primary)
                or (expected_primary is not None and len(primary) != 1)
                or (primary and primary[0]["kind"] != expected_primary)
                or sorted(map(sha256_json, body)) != sorted(map(sha256_json, expected_body))
            ):
                closure_errors.append(
                    {"event_id": settlement["event_id"], "message": "action effects do not close its settled commitments"}
                )
        elif settlement["kind"] == "environment_settled":
            if len(actual) != 1 or actual[0]["kind"] != "resource_transferred":
                closure_errors.append(
                    {"event_id": settlement["event_id"], "message": "environment settlement lacks exactly one transfer"}
                )
        else:
            expected_primary_kind = settlement["payload"].get("primary_fact_kind")
            expected_primary_payload = settlement["payload"].get("primary_fact_payload")
            primary = [
                child
                for child in actual
                if child["kind"] == expected_primary_kind
                and child["payload"] == expected_primary_payload
            ]
            additional = settlement["payload"].get("additional_effect_commitments", [])
            remaining = [child for child in actual if child not in primary]
            effect_fields = (
                "resource",
                "source_account_id",
                "destination_account_id",
                "amount",
                "operation_domain",
            )
            actual_effects = sorted(
                sha256_json({field: child["payload"].get(field) for field in effect_fields})
                for child in remaining
            )
            expected_effects = sorted(
                sha256_json({field: item.get(field) for field in effect_fields})
                for item in additional
            )
            if len(primary) != 1 or actual_effects != expected_effects:
                closure_errors.append(
                    {"event_id": settlement["event_id"], "message": "lifecycle effects do not close its settled commitments"}
                )
    checks.append(
        _check(
            "settled-effect-cardinality-and-completeness",
            not closure_errors,
            "every completed settlement materializes each committed effect exactly once"
            if not closure_errors
            else f"{len(closure_errors)} settlements have missing, duplicate, or unexpected effects",
            [item["event_id"] for item in closure_errors],
        )
    )
    anomalies.extend({"code": "SETTLED_EFFECT_CLOSURE_FAILED", **item} for item in closure_errors)

    q_keys = [(event["owner_actor_id"], event["payload"].get("signal_id")) for event in ordered if event["kind"] == "current_q_received"]
    q_unique = len(q_keys) == len(set(q_keys))
    checks.append(_check("current-q-exactly-once", q_unique, f"{len(q_keys)} current Q arrivals are owner/signal unique"))

    physical_errors: list[str] = []
    if "objects" in supplied_state:
        for actor_id, actor in supplied_state["actors"].items():
            space_id = actor.get("space_id")
            if space_id is not None:
                space = supplied_state["spaces"].get(space_id)
                if space is None or actor["location_id"] != space["parent_location_id"]:
                    physical_errors.append(f"actor-context:{actor_id}")
            if carried_mass(supplied_state, actor_id) > actor["carry_capacity_u64"]:
                physical_errors.append(f"actor-capacity:{actor_id}")
        for space_id, space in supplied_state["spaces"].items():
            occupants = sum(
                actor["alive"] and actor.get("space_id") == space_id
                for actor in supplied_state["actors"].values()
            )
            if occupants > space["capacity_u64"]:
                physical_errors.append(f"space-capacity:{space_id}")
        for object_id, item in supplied_state["objects"].items():
            if item["object_kind"] == "container":
                contents = sum(
                    object_total_mass(supplied_state, child_id)
                    for child_id, child in supplied_state["objects"].items()
                    if child["location"] == {"kind": "inside_object", "id": object_id}
                )
                if contents > item["capacity_u64"]:
                    physical_errors.append(f"container-capacity:{object_id}")
        blockers_seen: set[str] = set()
        for target_id, blocker_id in supplied_state["body_blocks"].items():
            blocker = supplied_state["actors"].get(blocker_id)
            target = supplied_state["objects"].get(target_id)
            if blocker is None or not blocker["alive"] or target is None:
                physical_errors.append(f"body-block-existence:{target_id}")
                continue
            if blocker_id in blockers_seen:
                physical_errors.append(f"body-block-multiplicity:{blocker_id}")
            blockers_seen.add(blocker_id)
            context = resolve_object_context(supplied_state, target_id)
            attached = {
                space_id
                for space_id, space in supplied_state["spaces"].items()
                if space["portal_object_id"] == target_id
            }
            reachable = blocker["location_id"] == context["location_id"] and (
                blocker.get("space_id") == context["space_id"]
                or (target["object_kind"] == "portal" and blocker.get("space_id") in {None, *attached})
            )
            if not reachable:
                physical_errors.append(f"body-block-context:{target_id}")
    checks.append(
        _check(
            "civilization-physical-consistency",
            not physical_errors,
            "enclosure positions, capacities and blocking bodies are physically consistent"
            if not physical_errors
            else f"physical mismatches: {physical_errors}",
        )
    )
    anomalies.extend({"code": "PHYSICAL_STATE_MISMATCH", "detail": item} for item in physical_errors)

    metrics = compute_metrics(journal, supplied_state)
    checks.append(
        _check(
            "independent-metric-recompute",
            metrics["state_consistency"]["matches"] and metrics["read_only"]["verified"],
            "independent event reconstruction matches authoritative snapshot and is read-only",
        )
    )
    initial_totals = metrics["resources"]["initial"]["total_by_resource"]
    current_totals = metrics["resources"]["current"]["total_by_resource"]
    checks.append(_check("resource-conservation", initial_totals == current_totals, "all resource transfers conserve total inventory"))
    population = metrics["population"]
    population_ok = (
        population["initial"] + population["born"] == population["total_recorded"]
        and population["total_recorded"] - population["died"] == population["alive"]
    )
    checks.append(_check("population-conservation", population_ok, "initial + births - deaths equals living population"))

    if check_macro:
        macro = detect_macro_patterns(journal)
        macro_off = detect_macro_patterns(journal, enabled=False)
        macro_read_only = (
            macro["read_only_verified"]
            and macro_off["read_only_verified"]
            and macro["input_hash_before"] == macro_off["input_hash_before"]
            and macro_off["pattern_count"] == 0
        )
        checks.append(_check("macro-read-only", macro_read_only, "macro detection can be disabled without changing its event input"))
    else:
        macro = {
            "schema_version": "mcsk-ecosystem-macro-patterns-v1",
            "detector_enabled": False,
            "pattern_count": 0,
            "patterns": [],
            "profile_note": "omitted from this audit profile; E06 executes the metamorphic macro gates",
        }

    if check_narrative:
        narrative_errors: list[dict[str, str]] = []
        try:
            world = world_story(journal, max_claims=story_claim_limit)
            validate_story_claims(journal, world["sentences"])
            if not world["provenance"]["read_only_verified"]:
                raise NarrativeEvidenceError("world story did not prove read-only input")
            living_or_recorded = (
                sorted(supplied_state["actors"])
                if narrative_actor_ids is None
                else sorted(set(narrative_actor_ids))
            )
            if any(actor_id not in supplied_state["actors"] for actor_id in living_or_recorded):
                raise NarrativeEvidenceError("narrative audit requested an unknown actor")
            for actor_id in living_or_recorded:
                story = person_story(journal, actor_id, max_claims=story_claim_limit)
                validate_story_claims(journal, story["sentences"], viewer_id=actor_id)
                foreign_private_ids = {
                    event["event_id"]
                    for event in ordered
                    if event["scope"] == "private"
                    and event["owner_actor_id"] != actor_id
                }
                cited_ids = {
                    event_id
                    for sentence in story["sentences"]
                    for field in ("event_ids", "evidence_event_ids")
                    for event_id in sentence.get(field, [])
                }
                if cited_ids.intersection(foreign_private_ids):
                    raise NarrativeEvidenceError(
                        f"person story crossed another subject's private boundary: {actor_id}"
                    )
                if not story["provenance"]["read_only_verified"] or story["provenance"]["private_payload_graph_embedded"]:
                    raise NarrativeEvidenceError(f"unsafe person story provenance: {actor_id}")
            narrative_detail = f"world story and {len(living_or_recorded)} subject-scoped stories are canonically grounded"
        except Exception as exc:
            narrative_errors.append({"exception_type": type(exc).__name__, "message": str(exc)})
            narrative_detail = f"{type(exc).__name__}: {exc}"
        checks.append(_check("narrative-grounding-and-privacy", not narrative_errors, narrative_detail))
        anomalies.extend({"code": "NARRATIVE_AUDIT_FAILURE", **item} for item in narrative_errors)

    event_hash_after = sha256_json(supplied_events)
    state_hash_after = sha256_json(supplied_state)
    read_only = event_hash_after == input_event_hash and state_hash_after == input_state_hash
    checks.append(_check("audit-read-only", read_only, "audit did not mutate event or state inputs"))
    verdict = "PASS" if all(item["status"] == "PASS" for item in checks) else "FAIL"
    return {
        "schema_version": "mcsk-ecosystem-audit-v1",
        "verdict": verdict,
        "checks": checks,
        "anomalies": anomalies,
        "metrics": metrics,
        "macro_patterns": macro,
        "input_event_hash_before": input_event_hash,
        "input_event_hash_after": event_hash_after,
        "input_state_hash_before": input_state_hash,
        "input_state_hash_after": state_hash_after,
    }


def negative_narrative_gate(events: EventJournal | Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Prove that a cited real event cannot authorize invented prose."""

    story = world_story(events, max_claims=10)
    if not story["sentences"]:
        raise ContractViolation("negative narrative gate requires at least one world claim")
    forged = deepcopy(story["sentences"][0])
    forged["text"] = forged["text"] + " Unsupported causal conclusion."
    try:
        validate_story_claims(events, [forged])
    except NarrativeEvidenceError as exc:
        return {"status": "PASS", "rejection": type(exc).__name__, "message": str(exc)}
    return {"status": "FAIL", "message": "forged prose was accepted"}


__all__ = ["negative_narrative_gate", "run_audit"]
