"""Read-only metrics and evidence-bounded macro-pattern detection.

The functions in this module deliberately do not import the simulation engine.
They consume only journal-shaped JSON values and, for :func:`compute_metrics`,
an already materialised state snapshot.  All outputs are canonical-JSON-safe
and contain event identifiers rather than raw private payloads.
"""

from __future__ import annotations

from collections import defaultdict, deque
from copy import deepcopy
from typing import Any, Iterable, Mapping, Sequence

from .canonical import sha256_json
from .contracts import WORLD_FACT_KINDS, WORLD_MUTATION_KINDS
from .errors import ContractViolation


ANALYSIS_SCHEMA_VERSION = "mcsk-ecosystem-analysis-v1"

_FLOW_CLASSES = ("production", "consumption", "loss", "care", "exchange", "other")
_CHAIN_KINDS = frozenset(
    {
        "signal_emitted",
        "signal_arrived",
        "observation_recorded",
        "interpretation_formed",
        "practice_memory_recorded",
        "practice_memory_revised",
        "response_expectation_recorded",
        "stance_recorded",
        "actor_profile_seeded",
        "action_prepared",
        "candidates_generated",
        "candidate_selected",
        "action_attempted",
        "action_settled",
    }
).union(WORLD_FACT_KINDS)


def _event_source(events: Any) -> tuple[list[dict[str, Any]], str, Any]:
    """Return a private working copy, its hash, and a callable current view."""

    if hasattr(events, "export") and callable(events.export):
        getter = events.export
        supplied = getter()
    elif isinstance(events, Mapping):
        if "events" not in events or not isinstance(events["events"], (list, tuple)):
            raise ContractViolation("event mapping must contain an events array")
        getter = lambda: events["events"]
        supplied = getter()
    elif isinstance(events, (list, tuple)):
        getter = lambda: events
        supplied = events
    else:
        supplied = list(events)
        getter = lambda: supplied
    before_hash = sha256_json(supplied)
    working = deepcopy(list(supplied))
    _validate_analysis_events(working)
    working.sort(key=lambda item: (item["sequence"], item["tick"], item["event_id"]))
    return working, before_hash, getter


def _finish_event_guard(before_hash: str, getter: Any) -> str:
    after_hash = sha256_json(getter())
    if after_hash != before_hash:
        raise ContractViolation("analysis input changed while a read-only projection was running")
    return after_hash


def _validate_analysis_events(events: Sequence[Mapping[str, Any]]) -> None:
    if not events:
        raise ContractViolation("analysis requires a non-empty event journal")
    required = {
        "event_id",
        "sequence",
        "tick",
        "kind",
        "actor_id",
        "scope",
        "owner_actor_id",
        "location_id",
        "parent_event_ids",
        "payload",
    }
    seen: set[str] = set()
    previous_sequence = -1
    for event in sorted(events, key=lambda item: item.get("sequence", -1)):
        if not isinstance(event, Mapping) or not required.issubset(event):
            raise ContractViolation("event is missing analysis-required fields")
        event_id = event["event_id"]
        if not isinstance(event_id, str) or not event_id or event_id in seen:
            raise ContractViolation(f"invalid or duplicate analysis event ID: {event_id!r}")
        if not isinstance(event["sequence"], int) or isinstance(event["sequence"], bool):
            raise ContractViolation("event sequence must be an integer")
        if event["sequence"] <= previous_sequence:
            raise ContractViolation("event sequences must be strictly increasing")
        if not isinstance(event["tick"], int) or isinstance(event["tick"], bool) or event["tick"] < 0:
            raise ContractViolation("event tick must be a non-negative integer")
        if not isinstance(event["payload"], Mapping) or not isinstance(event["parent_event_ids"], list):
            raise ContractViolation("event payload/parents have invalid types")
        seen.add(event_id)
        previous_sequence = event["sequence"]
    if events[0]["kind"] != "world_initialized":
        raise ContractViolation("analysis journal must begin with world_initialized")
    by_id = {event["event_id"]: event for event in events}
    for event in events:
        for parent_id in event["parent_event_ids"]:
            parent = by_id.get(parent_id)
            if parent is None:
                raise ContractViolation(f"analysis event has missing parent: {parent_id}")
            if parent["sequence"] >= event["sequence"] or parent["tick"] > event["tick"]:
                raise ContractViolation(f"analysis event has non-prior parent: {parent_id}")


def _amounts() -> dict[str, int]:
    return {}


def _add_amount(target: dict[str, int], resource: str, amount: int) -> None:
    target[resource] = target.get(resource, 0) + amount


def _sorted_amounts(value: Mapping[str, int]) -> dict[str, int]:
    return {key: value[key] for key in sorted(value)}


def _flow_class(payload: Mapping[str, Any]) -> str:
    domain = str(payload.get("operation_domain", "")).casefold()
    source = str(payload.get("source_account_id", "")).casefold()
    destination = str(payload.get("destination_account_id", "")).casefold()
    if destination.startswith("sink:consumed") or "consum" in domain:
        return "consumption"
    if destination.startswith("sink:loss") or any(token in domain for token in ("loss", "decay", "spoil")):
        return "loss"
    if any(token in domain for token in ("care", "support", "provision")):
        return "care"
    if any(token in domain for token in ("exchange", "trade", "swap")):
        return "exchange"
    if source.startswith("env:") or any(
        token in domain for token in ("produc", "gather", "harvest", "extract", "mining")
    ):
        return "production"
    return "other"


def _account_kind(account: Mapping[str, Any]) -> str:
    kind = account.get("account_kind")
    return kind if isinstance(kind, str) and kind else "unknown"


def _current_resource_projection(accounts: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    by_kind: dict[str, dict[str, int]] = defaultdict(dict)
    total: dict[str, int] = {}
    for account_id in sorted(accounts):
        account = accounts[account_id]
        kind = _account_kind(account)
        balances = account.get("balances", {})
        if not isinstance(balances, Mapping):
            raise ContractViolation(f"account balances are invalid: {account_id}")
        for resource, amount in balances.items():
            if not isinstance(amount, int) or isinstance(amount, bool) or amount < 0:
                raise ContractViolation(f"invalid resource balance in account {account_id}")
            _add_amount(total, str(resource), amount)
            _add_amount(by_kind[kind], str(resource), amount)
    return {
        "total_by_resource": _sorted_amounts(total),
        "by_account_kind": {
            kind: _sorted_amounts(by_kind[kind]) for kind in sorted(by_kind)
        },
    }


def _domain_from_event(event: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]) -> str:
    pending = deque([event])
    visited: set[str] = set()
    while pending:
        current = pending.popleft()
        current_id = str(current["event_id"])
        if current_id in visited:
            continue
        visited.add(current_id)
        payload = current.get("payload", {})
        if isinstance(payload, Mapping):
            domain = payload.get("operation_domain")
            if isinstance(domain, str) and domain:
                return domain
            candidate = payload.get("candidate")
            if isinstance(candidate, Mapping):
                for key in ("operation_domain", "operation_intent"):
                    value = candidate.get(key)
                    if isinstance(value, str) and value:
                        return value
        if current["kind"] in {"time_advanced", "world_initialized"}:
            continue
        for parent_id in current["parent_event_ids"]:
            parent = by_id.get(parent_id)
            if parent is not None:
                pending.append(parent)
    return "unspecified"


def _relevant_ancestors(
    event: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]
) -> list[Mapping[str, Any]]:
    pending = list(event["parent_event_ids"])
    visited: set[str] = set()
    found: list[Mapping[str, Any]] = []
    while pending:
        current_id = pending.pop()
        if current_id in visited:
            continue
        visited.add(current_id)
        current = by_id.get(current_id)
        if current is None:
            continue
        kind = current["kind"]
        if kind in _CHAIN_KINDS:
            found.append(current)
        # Follow only the causal ports needed for one decision/action lineage.
        # In particular, belief revisions and the clock form long historical
        # spines that are evidence for their own updates, not for every later
        # action.  Pruning those branches keeps 10k-tick analysis bounded.
        if kind in {"time_advanced", "world_initialized"}:
            continue
        allowed_parent_kinds: set[str] | None
        if kind == "action_settled":
            allowed_parent_kinds = {"action_attempted"}
        elif kind == "action_attempted":
            allowed_parent_kinds = {"candidate_selected"}
        elif kind == "candidate_selected":
            allowed_parent_kinds = {"candidates_generated"}
        elif kind == "candidates_generated":
            allowed_parent_kinds = {
                "belief_updated",
                "current_q_received",
                "source_memory_recorded",
                "decision_boundary_opened",
                "action_prepared",
                "practice_memory_recorded",
                "practice_memory_revised",
            }
        elif kind == "action_prepared":
            allowed_parent_kinds = {
                "observation_recorded",
                "interpretation_formed",
                "practice_memory_recorded",
                "practice_memory_revised",
                "response_expectation_recorded",
                "stance_recorded",
                "actor_profile_seeded",
            }
        elif kind == "belief_updated":
            allowed_parent_kinds = {"interpretation_formed"}
        elif kind == "current_q_received":
            allowed_parent_kinds = {"observation_recorded", "interpretation_formed"}
        elif kind == "source_memory_recorded":
            allowed_parent_kinds = {"observation_recorded", "belief_updated"}
        elif kind in {"practice_memory_recorded", "practice_memory_revised"}:
            # Follow the current retained version's interpretation, not its
            # previous-memory spine.  The latter can span the whole run and is
            # not needed to establish this decision's observation ancestry.
            allowed_parent_kinds = {"interpretation_formed"}
        elif kind == "response_expectation_recorded":
            # A current expectation cites its own observation/interpretation.
            # Prior expectation revisions remain intentionally pruned.
            allowed_parent_kinds = {
                "observation_recorded",
                "interpretation_formed",
            }
        elif kind == "stance_recorded":
            # Keep the evidence and current retained practice that formed this
            # stance, but do not traverse an arbitrarily long prior-stance
            # revision history.
            allowed_parent_kinds = {
                "interpretation_formed",
                "practice_memory_recorded",
                "practice_memory_revised",
            }
        elif kind == "actor_profile_seeded":
            allowed_parent_kinds = {"physical_actor_seeded"}
        elif kind == "interpretation_formed":
            allowed_parent_kinds = {
                "observation_recorded",
                "actor_profile_seeded",
            }
        elif kind == "observation_recorded":
            allowed_parent_kinds = {"signal_emitted", "signal_arrived"}
        elif kind == "signal_arrived":
            allowed_parent_kinds = {"signal_emitted"}
        elif kind == "signal_emitted":
            allowed_parent_kinds = set()
        else:
            allowed_parent_kinds = None
        for parent_id in current["parent_event_ids"]:
            parent = by_id.get(parent_id)
            if parent is not None and (
                allowed_parent_kinds is None or parent["kind"] in allowed_parent_kinds
            ):
                pending.append(parent_id)
    return sorted(found, key=lambda item: item["sequence"])


def _complete_response_chains(events: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    by_id = {event["event_id"]: event for event in events}
    children: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for event in events:
        for parent_id in event["parent_event_ids"]:
            children[parent_id].append(event)
    chains: list[dict[str, Any]] = []
    for settlement in events:
        if settlement["kind"] != "action_settled":
            continue
        ancestors = _relevant_ancestors(settlement, by_id)
        kinds = {event["kind"] for event in ancestors}
        required = {
            "observation_recorded",
            "candidates_generated",
            "candidate_selected",
            "action_attempted",
        }
        if not required.issubset(kinds):
            continue
        effects = [
            child
            for child in children.get(settlement["event_id"], [])
            if child["kind"] in WORLD_MUTATION_KINDS and child["scope"] == "world"
        ]
        if not effects:
            continue
        signals = [event for event in ancestors if event["kind"] == "signal_emitted"]
        # When present, pick the nearest recorded signal.  The general action
        # chain remains useful for movement/resource patterns even when no
        # signal was in that actor's available evidence.
        signal = max(signals, key=lambda item: item["sequence"]) if signals else None
        evidence = [
            event
            for event in ancestors
            if event["kind"]
            in {
                "signal_emitted",
                "signal_arrived",
                "observation_recorded",
                "candidates_generated",
                "candidate_selected",
                "action_attempted",
            }
        ] + [settlement] + effects
        evidence_ids = [
            event["event_id"]
            for event in sorted({event["event_id"]: event for event in evidence}.values(), key=lambda item: item["sequence"])
        ]
        chains.append(
            {
                "signal_event_id": None if signal is None else signal["event_id"],
                "actor_id": settlement["actor_id"],
                "settlement_event_id": settlement["event_id"],
                "world_effect_event_ids": [event["event_id"] for event in sorted(effects, key=lambda item: item["sequence"])],
                "world_effect_kinds": [event["kind"] for event in sorted(effects, key=lambda item: item["sequence"])],
                "operation_domain": _domain_from_event(settlement, by_id),
                "start_tick": min(event["tick"] for event in evidence),
                "end_tick": max(event["tick"] for event in evidence),
                "evidence_event_ids": evidence_ids,
            }
        )
    return sorted(chains, key=lambda item: (item["end_tick"], item["settlement_event_id"]))


def _metric_core(
    events: Sequence[Mapping[str, Any]],
    actors: Mapping[str, Mapping[str, Any]],
    accounts: Mapping[str, Mapping[str, Any]],
    location_ids: Sequence[str],
    initial_actor_count: int,
    initial_resource_projection: Mapping[str, Any],
) -> dict[str, Any]:
    sequence_by_id = {event["event_id"]: event["sequence"] for event in events}
    alive = {actor_id: actor for actor_id, actor in actors.items() if actor.get("alive") is True}
    stages: dict[str, int] = {}
    for actor in alive.values():
        stage = str(actor.get("stage", "unknown"))
        stages[stage] = stages.get(stage, 0) + 1
    alive_by_location: dict[str, int] = {location_id: 0 for location_id in location_ids}
    all_by_location: dict[str, int] = {location_id: 0 for location_id in location_ids}
    for actor in actors.values():
        location = str(actor.get("location_id", "unknown"))
        all_by_location[location] = all_by_location.get(location, 0) + 1
        if actor.get("alive") is True:
            alive_by_location[location] = alive_by_location.get(location, 0) + 1

    birth_ids = [event["event_id"] for event in events if event["kind"] == "actor_born"]
    death_ids = [event["event_id"] for event in events if event["kind"] == "actor_died"]
    growth_ids = [event["event_id"] for event in events if event["kind"] == "actor_grew"]
    movement_events = [event for event in events if event["kind"] == "actor_moved"]
    routes: dict[str, int] = {}
    for event in movement_events:
        payload = event["payload"]
        route = f"{payload.get('from_location_id', '?')}->{payload.get('to_location_id', '?')}"
        routes[route] = routes.get(route, 0) + 1

    all_flows = {"event_count": 0, "amount_by_resource": _amounts(), "evidence_event_ids": []}
    classified: dict[str, dict[str, Any]] = {
        flow_class: {"event_count": 0, "amount_by_resource": _amounts(), "evidence_event_ids": []}
        for flow_class in _FLOW_CLASSES
    }
    domains: dict[str, dict[str, Any]] = {}
    for event in events:
        if event["kind"] != "resource_transferred":
            continue
        payload = event["payload"]
        resource = str(payload.get("resource", "unknown"))
        amount = payload.get("amount")
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            raise ContractViolation(f"invalid resource transfer amount: {event['event_id']}")
        flow_class = _flow_class(payload)
        domain = str(payload.get("operation_domain", "unspecified"))
        all_flows["event_count"] += 1
        _add_amount(all_flows["amount_by_resource"], resource, amount)
        all_flows["evidence_event_ids"].append(event["event_id"])
        classified[flow_class]["event_count"] += 1
        _add_amount(classified[flow_class]["amount_by_resource"], resource, amount)
        classified[flow_class]["evidence_event_ids"].append(event["event_id"])
        domain_record = domains.setdefault(
            domain, {"event_count": 0, "amount_by_resource": {}, "evidence_event_ids": []}
        )
        domain_record["event_count"] += 1
        _add_amount(domain_record["amount_by_resource"], resource, amount)
        domain_record["evidence_event_ids"].append(event["event_id"])
    all_flows["amount_by_resource"] = _sorted_amounts(all_flows["amount_by_resource"])
    for record in classified.values():
        record["amount_by_resource"] = _sorted_amounts(record["amount_by_resource"])
    for record in domains.values():
        record["amount_by_resource"] = _sorted_amounts(record["amount_by_resource"])

    chains = _complete_response_chains(events)
    by_signal: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for chain in chains:
        if chain["signal_event_id"] is not None:
            by_signal[chain["signal_event_id"]].append(chain)
    multi_actor = {
        signal_id: entries
        for signal_id, entries in by_signal.items()
        if len({entry["actor_id"] for entry in entries}) >= 2
    }
    coordination_evidence = sorted(
        {
            evidence_id
            for entries in multi_actor.values()
            for entry in entries
            for evidence_id in entry["evidence_event_ids"]
        },
        key=lambda event_id: sequence_by_id[event_id],
    )
    care_chains = [
        chain
        for chain in chains
        if any(
            token in chain["operation_domain"].casefold()
            for token in ("care", "support", "provision", "dependent")
        )
    ]
    by_operation: dict[tuple[str, tuple[str, ...]], list[dict[str, Any]]] = defaultdict(list)
    for chain in chains:
        by_operation[
            (chain["operation_domain"], tuple(sorted(chain["world_effect_kinds"])))
        ].append(chain)
    repeated_multi_actor = {
        key: entries
        for key, entries in by_operation.items()
        if len(entries) >= 2 and len({entry["actor_id"] for entry in entries}) >= 2
    }
    repeated_operation_evidence = {
        evidence_id
        for entries in repeated_multi_actor.values()
        for chain in entries
        for evidence_id in chain["evidence_event_ids"]
    }
    coordination_evidence = sorted(
        set(coordination_evidence).union(repeated_operation_evidence),
        key=lambda event_id: sequence_by_id[event_id],
    )
    care_transfer_ids = sorted(
        set(classified["care"]["evidence_event_ids"]).union(
            effect_id
            for chain in care_chains
            for effect_id, effect_kind in zip(
                chain["world_effect_event_ids"], chain["world_effect_kinds"]
            )
            if effect_kind == "resource_transferred"
        ),
        key=lambda event_id: sequence_by_id[event_id],
    )
    care_evidence = sorted(
        set(care_transfer_ids).union(
            evidence_id for chain in care_chains for evidence_id in chain["evidence_event_ids"]
        ),
        key=lambda event_id: sequence_by_id[event_id],
    )

    return {
        "schema_version": ANALYSIS_SCHEMA_VERSION,
        "as_of_tick": max(event["tick"] for event in events),
        "event_count": len(events),
        "population": {
            "initial": initial_actor_count,
            "total_recorded": len(actors),
            "alive": len(alive),
            "dead": len(actors) - len(alive),
            "born": len(birth_ids),
            "died": len(death_ids),
            "grew": len(growth_ids),
            "alive_by_stage": {key: stages[key] for key in sorted(stages)},
            "birth_event_ids": birth_ids,
            "death_event_ids": death_ids,
            "growth_event_ids": growth_ids,
        },
        "locations": {
            "location_count": len(location_ids),
            "known_location_ids": list(location_ids),
            "alive_population": {key: alive_by_location[key] for key in sorted(alive_by_location)},
            "all_recorded_population": {key: all_by_location[key] for key in sorted(all_by_location)},
        },
        "resources": {
            "initial": deepcopy(dict(initial_resource_projection)),
            "current": _current_resource_projection(accounts),
            "flows": {
                "all_transfers": all_flows,
                "classified": {key: classified[key] for key in _FLOW_CLASSES},
                "by_operation_domain": {key: domains[key] for key in sorted(domains)},
            },
        },
        "movement": {
            "count": len(movement_events),
            "routes": {key: routes[key] for key in sorted(routes)},
            "evidence_event_ids": [event["event_id"] for event in movement_events],
        },
        "care": {
            "settled_response_chain_count": len(care_chains),
            "transfer_event_count": len(care_transfer_ids),
            "evidence_event_ids": care_evidence,
            "confidence_boundary": (
                "Counts only explicit care/support/provision domains or a settled candidate whose recorded "
                "operation intent names material provision to a dependent; motive and relationship are not inferred."
            ),
        },
        "coordination_response": {
                "complete_individual_chain_count": len(chains),
                "signal_linked_chain_count": sum(len(entries) for entries in by_signal.values()),
            "multi_actor_signal_count": len(multi_actor),
            "repeated_multi_actor_operation_group_count": len(repeated_multi_actor),
            "responding_actor_count": len(
                {entry["actor_id"] for entries in multi_actor.values() for entry in entries}
            ),
            "evidence_event_ids": coordination_evidence,
            "confidence_boundary": (
                "Individual counts require explicit observation, candidate, selection, attempt, settlement, "
                "and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. "
                "Shared motive or institution is not inferred."
            ),
        },
    }


def independent_recompute(events: Iterable[Mapping[str, Any]] | Mapping[str, Any] | Any) -> dict[str, Any]:
    """Independently reconstruct aggregate state and metrics from journal facts.

    This implementation intentionally does not call :class:`StateReducer`.
    Before/after fields in mutation events are checked while the local
    reconstruction is advanced, giving callers an independent comparison path.
    """

    ordered, before_hash, getter = _event_source(events)
    root_payload = ordered[0]["payload"]
    for key in ("actors", "accounts", "locations"):
        if key not in root_payload or not isinstance(root_payload[key], list):
            raise ContractViolation(f"world_initialized lacks {key}")
    actors = {actor["actor_id"]: deepcopy(actor) for actor in root_payload["actors"]}
    accounts = {account["account_id"]: deepcopy(account) for account in root_payload["accounts"]}
    if len(actors) != len(root_payload["actors"]) or len(accounts) != len(root_payload["accounts"]):
        raise ContractViolation("world_initialized has duplicate actor/account IDs")
    initial_actor_count = len(actors)
    initial_resources = _current_resource_projection(accounts)

    for event in ordered[1:]:
        payload = event["payload"]
        kind = event["kind"]
        if kind == "resource_transferred":
            source = accounts.get(payload.get("source_account_id"))
            destination = accounts.get(payload.get("destination_account_id"))
            if source is None or destination is None:
                raise ContractViolation(f"transfer references unknown account: {event['event_id']}")
            resource = payload.get("resource")
            amount = payload.get("amount")
            if not isinstance(resource, str) or not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
                raise ContractViolation(f"invalid transfer payload: {event['event_id']}")
            source_before = source["balances"].get(resource, 0)
            destination_before = destination["balances"].get(resource, 0)
            if payload.get("source_before") != source_before or payload.get("destination_before") != destination_before:
                raise ContractViolation(f"independent transfer before-value mismatch: {event['event_id']}")
            if source_before < amount:
                raise ContractViolation(f"independent transfer underflow: {event['event_id']}")
            source_after = source_before - amount
            destination_after = destination_before + amount
            if payload.get("source_after") != source_after or payload.get("destination_after") != destination_after:
                raise ContractViolation(f"independent transfer after-value mismatch: {event['event_id']}")
            source["balances"][resource] = source_after
            destination["balances"][resource] = destination_after
        elif kind == "actor_moved":
            actor = actors.get(payload.get("actor_id"))
            if actor is None or actor.get("location_id") != payload.get("from_location_id"):
                raise ContractViolation(f"independent move source mismatch: {event['event_id']}")
            actor["location_id"] = payload.get("to_location_id")
        elif kind == "actor_born":
            actor = deepcopy(payload.get("actor"))
            account = deepcopy(payload.get("account"))
            if not isinstance(actor, Mapping) or not isinstance(account, Mapping):
                raise ContractViolation(f"invalid birth payload: {event['event_id']}")
            actor_id = actor.get("actor_id")
            account_id = account.get("account_id")
            if actor_id in actors or account_id in accounts:
                raise ContractViolation(f"birth overwrites existing state: {event['event_id']}")
            actors[str(actor_id)] = dict(actor)
            accounts[str(account_id)] = dict(account)
        elif kind == "actor_grew":
            actor = actors.get(payload.get("actor_id"))
            if actor is None or actor.get("stage") != payload.get("from_stage"):
                raise ContractViolation(f"independent growth source mismatch: {event['event_id']}")
            actor["stage"] = payload.get("to_stage")
        elif kind == "actor_died":
            actor = actors.get(payload.get("actor_id"))
            if actor is None or actor.get("alive") is not True:
                raise ContractViolation(f"independent death source mismatch: {event['event_id']}")
            actor["alive"] = False
            actor["death_tick"] = event["tick"]
            actor["death_reason"] = payload.get("reason")

    result = _metric_core(
        ordered,
        actors,
        accounts,
        sorted(str(location["location_id"]) for location in root_payload["locations"]),
        initial_actor_count,
        initial_resources,
    )
    after_hash = _finish_event_guard(before_hash, getter)
    result["read_only"] = {
        "event_input_hash_before": before_hash,
        "event_input_hash_after": after_hash,
        "verified": before_hash == after_hash,
    }
    return result


def _state_value(state: Any) -> tuple[dict[str, Any], str, Any]:
    if hasattr(state, "snapshot") and callable(state.snapshot):
        getter = state.snapshot
        supplied = getter()
    elif isinstance(state, Mapping):
        getter = lambda: state
        supplied = state
    else:
        raise ContractViolation("state must be a mapping or expose snapshot()")
    before_hash = sha256_json(supplied)
    return deepcopy(dict(supplied)), before_hash, getter


def _comparison_projection(metrics: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "population": {
            "total_recorded": metrics["population"]["total_recorded"],
            "alive": metrics["population"]["alive"],
            "dead": metrics["population"]["dead"],
            "alive_by_stage": metrics["population"]["alive_by_stage"],
        },
        "locations": metrics["locations"],
        "resources_current": metrics["resources"]["current"],
    }


def _projection_from_state(state: Mapping[str, Any]) -> dict[str, Any]:
    actors = state.get("actors")
    accounts = state.get("accounts")
    locations = state.get("locations")
    if not isinstance(actors, Mapping) or not isinstance(accounts, Mapping) or not isinstance(locations, Mapping):
        raise ContractViolation("state snapshot lacks actors/accounts/locations mappings")
    alive = {actor_id: actor for actor_id, actor in actors.items() if actor.get("alive") is True}
    stages: dict[str, int] = {}
    alive_by_location: dict[str, int] = {str(location_id): 0 for location_id in locations}
    all_by_location: dict[str, int] = {str(location_id): 0 for location_id in locations}
    for actor in actors.values():
        location = str(actor.get("location_id", "unknown"))
        all_by_location[location] = all_by_location.get(location, 0) + 1
        if actor.get("alive") is True:
            alive_by_location[location] = alive_by_location.get(location, 0) + 1
            stage = str(actor.get("stage", "unknown"))
            stages[stage] = stages.get(stage, 0) + 1
    return {
        "population": {
            "total_recorded": len(actors),
            "alive": len(alive),
            "dead": len(actors) - len(alive),
            "alive_by_stage": {key: stages[key] for key in sorted(stages)},
        },
        "locations": {
            "location_count": len(locations),
            "known_location_ids": sorted(str(location_id) for location_id in locations),
            "alive_population": {key: alive_by_location[key] for key in sorted(alive_by_location)},
            "all_recorded_population": {key: all_by_location[key] for key in sorted(all_by_location)},
        },
        "resources_current": _current_resource_projection(accounts),
    }


def _diff(expected: Any, actual: Any, path: str = "$") -> list[dict[str, Any]]:
    if isinstance(expected, Mapping) and isinstance(actual, Mapping):
        differences: list[dict[str, Any]] = []
        for key in sorted(set(expected).union(actual)):
            child_path = f"{path}.{key}"
            if key not in expected:
                differences.append({"path": child_path, "independent": None, "state": deepcopy(actual[key])})
            elif key not in actual:
                differences.append({"path": child_path, "independent": deepcopy(expected[key]), "state": None})
            else:
                differences.extend(_diff(expected[key], actual[key], child_path))
        return differences
    if expected != actual:
        return [{"path": path, "independent": deepcopy(expected), "state": deepcopy(actual)}]
    return []


def compute_metrics(events: Any, state: Any) -> dict[str, Any]:
    """Return event-derived metrics plus an explicit snapshot comparison."""

    supplied_state, state_before, state_getter = _state_value(state)
    result = independent_recompute(events)
    event_before = result["read_only"]["event_input_hash_before"]
    independent_projection = _comparison_projection(result)
    state_projection = _projection_from_state(supplied_state)
    mismatches = _diff(independent_projection, state_projection)
    state_after = sha256_json(state_getter())
    if state_after != state_before:
        raise ContractViolation("state input changed while metrics were being computed")
    event_after = result["read_only"]["event_input_hash_after"]
    if event_after != event_before:
        raise ContractViolation("event input changed while metrics were being computed")
    result["state_consistency"] = {
        "matches": not mismatches,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "compared_projection_hash": sha256_json(independent_projection),
        "state_projection_hash": sha256_json(state_projection),
    }
    result["read_only"]["state_input_hash_before"] = state_before
    result["read_only"]["state_input_hash_after"] = state_after
    result["read_only"]["verified"] = (
        event_before == event_after and state_before == state_after
    )
    return result


def _pattern(
    pattern_id: str,
    label: str,
    chains: Sequence[Mapping[str, Any]],
    evidence_event_ids: Sequence[str],
    actor_ids: Sequence[str],
    discriminator: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "pattern_id": pattern_id,
        "label": label,
        "window": {
            "start_tick": min(chain["start_tick"] for chain in chains),
            "end_tick": max(chain["end_tick"] for chain in chains),
        },
        "actor_ids": sorted(set(actor_ids)),
        "complete_chain_count": len(chains),
        "evidence_event_ids": list(evidence_event_ids),
        "discriminator": deepcopy(dict(discriminator)),
        "confidence": {
            "level": "recorded_chain_only",
            "boundary": (
                "The detector reports repeated recorded event ancestry only; it does not infer motive, "
                "norm, institution, relationship value, or an unrecorded population-wide cause."
            ),
        },
    }


def detect_macro_patterns(
    events: Any,
    *,
    enabled: bool = True,
    label_overrides: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Detect neutral repeated structures from complete individual chains.

    ``enabled=False`` disables output only.  ``label_overrides`` changes only
    presentation labels.  Both modes hash the input before and after so a test
    can prove that detector configuration never feeds back into the journal.
    """

    if not isinstance(enabled, bool):
        raise ContractViolation("macro detector enabled flag must be boolean")
    overrides = dict(label_overrides or {})
    if any(not isinstance(key, str) or not isinstance(value, str) or not value for key, value in overrides.items()):
        raise ContractViolation("macro pattern label overrides must be non-empty strings")
    ordered, before_hash, getter = _event_source(events)
    default_labels = {
        "signal_response_cluster": "Repeated signal-linked responses",
        "resource_flow_cluster": "Repeated settled resource flow",
        "movement_destination_cluster": "Repeated settled movement destination",
    }
    unknown_overrides = set(overrides) - set(default_labels)
    if unknown_overrides:
        raise ContractViolation(f"unknown macro pattern label override(s): {sorted(unknown_overrides)}")
    labels = {**default_labels, **overrides}
    patterns: list[dict[str, Any]] = []
    if enabled:
        chains = _complete_response_chains(ordered)
        by_signal: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for chain in chains:
            if chain["signal_event_id"] is not None:
                by_signal[chain["signal_event_id"]].append(chain)
        sequence_by_id = {event["event_id"]: event["sequence"] for event in ordered}
        for signal_id in sorted(by_signal, key=lambda item: sequence_by_id[item]):
            entries = by_signal[signal_id]
            actors = {entry["actor_id"] for entry in entries}
            if len(actors) < 2:
                continue
            evidence = sorted(
                {event_id for entry in entries for event_id in entry["evidence_event_ids"]},
                key=lambda item: sequence_by_id[item],
            )
            patterns.append(
                _pattern(
                    "signal_response_cluster",
                    labels["signal_response_cluster"],
                    entries,
                    evidence,
                    sorted(actors),
                    {"signal_event_id": signal_id},
                )
            )

        resource_groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        movement_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        by_id = {event["event_id"]: event for event in ordered}
        for chain in chains:
            for effect_id in chain["world_effect_event_ids"]:
                effect = by_id[effect_id]
                if effect["kind"] == "resource_transferred":
                    resource_groups[
                        (str(effect["payload"].get("operation_domain", "unspecified")), str(effect["payload"].get("resource", "unknown")))
                    ].append(chain)
                elif effect["kind"] == "actor_moved":
                    movement_groups[str(effect["payload"].get("to_location_id", "unknown"))].append(chain)
        for (domain, resource), entries in sorted(resource_groups.items()):
            actors = {entry["actor_id"] for entry in entries}
            if len(entries) < 3 or len(actors) < 2:
                continue
            evidence = sorted(
                {event_id for entry in entries for event_id in entry["evidence_event_ids"]},
                key=lambda item: sequence_by_id[item],
            )
            patterns.append(
                _pattern(
                    "resource_flow_cluster",
                    labels["resource_flow_cluster"],
                    entries,
                    evidence,
                    sorted(actors),
                    {"operation_domain": domain, "resource": resource},
                )
            )
        for destination, entries in sorted(movement_groups.items()):
            actors = {entry["actor_id"] for entry in entries}
            if len(entries) < 2 or len(actors) < 2:
                continue
            evidence = sorted(
                {event_id for entry in entries for event_id in entry["evidence_event_ids"]},
                key=lambda item: sequence_by_id[item],
            )
            patterns.append(
                _pattern(
                    "movement_destination_cluster",
                    labels["movement_destination_cluster"],
                    entries,
                    evidence,
                    sorted(actors),
                    {"to_location_id": destination},
                )
            )
        patterns.sort(
            key=lambda item: (
                item["window"]["start_tick"],
                item["window"]["end_tick"],
                item["pattern_id"],
                sha256_json(item["discriminator"]),
            )
        )
    after_hash = _finish_event_guard(before_hash, getter)
    return {
        "schema_version": "mcsk-ecosystem-macro-patterns-v1",
        "detector_enabled": enabled,
        "patterns": patterns,
        "pattern_count": len(patterns),
        "input_hash_before": before_hash,
        "input_hash_after": after_hash,
        "read_only_verified": before_hash == after_hash,
    }


__all__ = ["compute_metrics", "independent_recompute", "detect_macro_patterns"]
