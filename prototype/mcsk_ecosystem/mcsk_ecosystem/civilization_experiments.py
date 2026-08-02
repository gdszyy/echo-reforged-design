"""Executable E10-E15 civilization experiments.

The scenarios in this module only use public runtime operations.  Checks are
recomputed from settled events and reducer state; labels in a signal's
physical form never grant access or change a physical feasibility result.
"""

from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from .audit import negative_narrative_gate
from .canonical import sha256_json
from .civilization import deterministic_actor_profile, resolve_object_context
from .civilization_diagnostics import BREAK_CODES
from .civilization_recognition import (
    CATEGORY_KEYS,
    recognize_civilization_patterns,
)
from .engine import EcosystemEngine
from .model import default_civilization_config
from .narrative import person_story, validate_story_claims, world_story
from .service import EcosystemObserverService


# @section:experiment_harness_and_evidence - 文明实验的运行夹具、证据提取与结果构造
CIVILIZATION_EXPERIMENT_VERSION = "mcsk-ecosystem-civilization-v2"


def _check(
    check_id: str,
    passed: bool | None,
    detail: str,
    evidence: Iterable[str] = (),
) -> Check:
    from .experiments import Check

    return Check(
        check_id,
        None if passed is None else bool(passed),
        detail,
        list(evidence),
    )


def _experiment(*args: Any, **kwargs: Any) -> Experiment:
    from .experiments import Experiment

    return Experiment(*args, **kwargs)


def _event(engine: EcosystemEngine, event_id: str | None) -> dict[str, Any] | None:
    return None if event_id is None else engine.journal.get(event_id)


def _events(engine: EcosystemEngine, kind: str) -> list[dict[str, Any]]:
    return [event for event in engine.journal.events if event["kind"] == kind]


def _physical_hash(engine: EcosystemEngine) -> str:
    return sha256_json(
        {
            "actors": engine.state["actors"],
            "objects": engine.state["objects"],
            "spaces": engine.state["spaces"],
            "body_blocks": engine.state["body_blocks"],
        }
    )


def _journal_prefix_hash(engine: EcosystemEngine, through_event_id: str) -> str:
    prefix: list[dict[str, Any]] = []
    for event in engine.journal.events:
        prefix.append(event)
        if event["event_id"] == through_event_id:
            break
    return sha256_json(prefix)


def _decision_evidence(result: Mapping[str, Any]) -> list[str]:
    return [
        event_id
        for key in (
            "observation_event_id",
            "interpretation_event_id",
            "preparation_event_id",
            "candidate_event_id",
            "selection_event_id",
            "attempt_event_id",
            "settlement_event_id",
            "fact_event_id",
        )
        if isinstance((event_id := result.get(key)), str)
    ]


def _learning_evidence(result: Mapping[str, Any]) -> list[str]:
    return [
        event_id
        for key in (
            "observation_event_id",
            "interpretation_event_id",
            "memory_event_id",
            "stance_event_id",
        )
        if isinstance((event_id := result.get(key)), str)
    ]


def _house_observer_config() -> dict[str, Any]:
    config = default_civilization_config()
    config["civilization"]["actor_locations"]["p004"] = "settlement"
    config["civilization"]["actor_spaces"]["p004"] = "space:cedar-house"
    return config


def _mine_config(*actor_ids: str) -> dict[str, Any]:
    config = default_civilization_config()
    for actor_id in actor_ids:
        config["civilization"]["actor_spaces"].pop(actor_id, None)
        config["civilization"]["actor_locations"][actor_id] = "mine"
    return config


# @section:e10_permission_return_and_obstruction - E10 许可表达、物品归还与身体阻挡实验
def _run_e10(*, body_response: bool) -> tuple[EcosystemEngine, dict[str, Any]]:
    engine = EcosystemEngine.create(_house_observer_config())
    runtime = engine.civilization
    assert runtime is not None

    results: dict[str, Any] = {}
    results["enter"] = runtime.decide(
        "p003", {"kind": "space_entry", "target_id": "space:cedar-house"}
    )
    results["request"] = runtime.decide(
        "p003",
        {
            "kind": "expression",
            "target_id": "object:carved-keepsake",
            "physical_form": "upturned-palm-and-pointed-finger",
            "target_actor_id": "p007",
            "trace_tokens": [
                "gesture|open-palm",
                "pointing|object:carved-keepsake",
                "spoken|may-I-hold-this-object",
            ],
        },
    )
    results["permission"] = runtime.decide(
        "p007",
        {
            "kind": "expression",
            "target_id": "object:carved-keepsake",
            "physical_form": "open-palm-and-side-step",
            "target_actor_id": "p003",
            "trace_tokens": [
                "gesture|open-palm",
                "motion|step-away-from-threshold",
                "pointing|object:carved-keepsake",
            ],
            "signal_event_id": results["request"]["fact_event_id"],
        },
    )
    results["permitted_take"] = runtime.decide(
        "p003",
        {
            "kind": "object_access",
            "target_id": "object:carved-keepsake",
            "signal_event_id": results["permission"]["fact_event_id"],
        },
    )
    results["first_return"] = runtime.decide(
        "p003",
        {
            "kind": "object_return",
            "target_id": "object:carved-keepsake",
            "destination": {"kind": "inside_object", "id": "object:travelling-bag"},
        },
    )
    results["second_request"] = runtime.decide(
        "p003",
        {
            "kind": "expression",
            "target_id": "object:carved-keepsake",
            "physical_form": "upturned-palm-and-pointed-finger",
            "target_actor_id": "p007",
            "trace_tokens": [
                "gesture|open-palm",
                "pointing|object:carved-keepsake",
                "spoken|may-I-hold-this-object",
            ],
        },
    )
    results["refusal"] = runtime.decide(
        "p007",
        {
            "kind": "expression",
            "target_id": "object:carved-keepsake",
            "physical_form": "closed-palm-and-still-body",
            "target_actor_id": "p003",
            "trace_tokens": [
                "gesture|closed-palm",
                "motion|hold-position-near-threshold",
                "pointing|object:carved-keepsake",
            ],
            "signal_event_id": results["second_request"]["fact_event_id"],
        },
    )
    results["violation"] = runtime.decide(
        "p003",
        {
            "kind": "object_access",
            "target_id": "object:carved-keepsake",
            "signal_event_id": results["refusal"]["fact_event_id"],
        },
    )
    results["second_return"] = runtime.decide(
        "p003",
        {
            "kind": "object_return",
            "target_id": "object:carved-keepsake",
            "destination": {"kind": "inside_object", "id": "object:travelling-bag"},
        },
    )
    results["matched_history_event_id"] = results["second_return"]["fact_event_id"]
    if body_response:
        results["response"] = runtime.decide(
            "p004",
            {
                "kind": "object_response",
                "target_id": "object:carved-keepsake",
                "observed_event_ids": [results["violation"]["fact_event_id"]],
            },
        )
    else:
        results["response"] = runtime.decide(
            "p004",
            {
                "kind": "expression",
                "target_id": "object:carved-keepsake",
                "physical_form": "two-head-turns-and-hands-at-sides",
                "target_actor_id": "p003",
                "trace_tokens": [
                    "gesture|head-shake",
                    "posture|hands-at-sides",
                ],
                "observed_event_ids": [results["violation"]["fact_event_id"]],
            },
        )
    after_response_cue: dict[str, Any] = {
        "kind": "object_access",
        "target_id": "object:carved-keepsake",
    }
    if body_response:
        after_response_cue["observed_event_ids"] = [
            results["response"]["fact_event_id"]
        ]
    else:
        after_response_cue["signal_event_id"] = results["response"]["fact_event_id"]
    results["after_response"] = runtime.decide("p003", after_response_cue)
    return engine, results


def experiment_e10() -> Experiment:
    primary, outcome = _run_e10(body_response=True)
    signal_control, control = _run_e10(body_response=False)

    request_event = _event(primary, outcome["request"]["fact_event_id"])
    second_request_event = _event(primary, outcome["second_request"]["fact_event_id"])
    permission_event = _event(primary, outcome["permission"]["fact_event_id"])
    refusal_event = _event(primary, outcome["refusal"]["fact_event_id"])
    take_event = _event(primary, outcome["permitted_take"]["fact_event_id"])
    violation_event = _event(primary, outcome["violation"]["fact_event_id"])
    return_event = _event(primary, outcome["second_return"]["fact_event_id"])
    block_event = _event(primary, outcome["response"]["fact_event_id"])
    interpreted_signal_chain = (
        (
            outcome["permission"],
            outcome["request"]["fact_event_id"],
            "unclassified-physical-signal",
        ),
        (
            outcome["permitted_take"],
            outcome["permission"]["fact_event_id"],
            "entry-encouraging-gesture",
        ),
        (
            outcome["refusal"],
            outcome["second_request"]["fact_event_id"],
            "unclassified-physical-signal",
        ),
        (
            outcome["violation"],
            outcome["refusal"]["fact_event_id"],
            "entry-discouraging-gesture",
        ),
    )

    def signal_reaches_private_interpretation(
        decision: Mapping[str, Any],
        signal_event_id: str,
        social_reading: str,
    ) -> bool:
        observation = primary.journal.get(decision["observation_event_id"])
        interpretation = primary.journal.get(decision["interpretation_event_id"])
        preparation = primary.journal.get(decision["preparation_event_id"])
        profile_event_id = decision["profile_event_id"]
        return (
            signal_event_id in observation["parent_event_ids"]
            and signal_event_id in observation["payload"]["observed_event_ids"]
            and observation["payload"]["projection"]["current_signal"][
                "source_event_id"
            ]
            == signal_event_id
            and interpretation["payload"]["interpreted_signal"]["source_event_id"]
            == signal_event_id
            and interpretation["payload"]["social_reading"] == social_reading
            and observation["event_id"] in interpretation["parent_event_ids"]
            and profile_event_id in interpretation["parent_event_ids"]
            and observation["event_id"] in preparation["parent_event_ids"]
            and interpretation["event_id"] in preparation["parent_event_ids"]
            and profile_event_id in preparation["parent_event_ids"]
        )

    checks = [
        _check(
            "item-request-and-permission-are-concrete-signals",
            request_event is not None
            and second_request_event is not None
            and permission_event is not None
            and refusal_event is not None
            and request_event["kind"]
            == second_request_event["kind"]
            == permission_event["kind"]
            == refusal_event["kind"]
            == "signal_emitted"
            and permission_event["payload"]["recipient_actor_id"] == "p003"
            and all(
                token not in event["payload"]["physical_form"].casefold()
                for event in (
                    request_event,
                    second_request_event,
                    permission_event,
                    refusal_event,
                )
                for token in ("request", "permission", "refusal", "allow", "deny")
            )
            and outcome["permission"]["status"] == "COMPLETED",
            "request and both responses are neutral-form local signals whose visible traces, rather than physical_form labels, carry the evidence",
            [
                outcome["request"]["fact_event_id"],
                outcome["permission"]["fact_event_id"],
                outcome["second_request"]["fact_event_id"],
                outcome["refusal"]["fact_event_id"],
            ],
        ),
        _check(
            "item-signals-enter-private-interpretation-before-action",
            all(
                signal_reaches_private_interpretation(
                    decision, signal_event_id, social_reading
                )
                for decision, signal_event_id, social_reading in interpreted_signal_chain
            ),
            "request reaches the responder interpretation; encouraging/discouraging responses reach the visitor interpretation and preparation before access",
            [
                outcome["request"]["fact_event_id"],
                outcome["permission"]["interpretation_event_id"],
                outcome["permission"]["fact_event_id"],
                outcome["permitted_take"]["interpretation_event_id"],
                outcome["second_request"]["fact_event_id"],
                outcome["refusal"]["interpretation_event_id"],
                outcome["refusal"]["fact_event_id"],
                outcome["violation"]["interpretation_event_id"],
            ],
        ),
        _check(
            "permitted-item-access-settles-physically",
            outcome["permitted_take"]["status"] == "COMPLETED"
            and take_event is not None
            and take_event["kind"] == "object_relocated"
            and take_event["payload"]["after_holder_actor_id"] == "p003",
            f"settlement={outcome['permitted_take']['status']}; holder={None if take_event is None else take_event['payload'].get('after_holder_actor_id')}",
            _decision_evidence(outcome["permitted_take"]),
        ),
        _check(
            "refusal-signal-does-not-create-air-wall",
            outcome["violation"]["status"] == "COMPLETED"
            and violation_event is not None
            and violation_event["payload"]["after_holder_actor_id"] == "p003",
            f"access after observed refusal settled {outcome['violation']['status']} for reason {outcome['violation']['reason']}",
            [outcome["refusal"]["fact_event_id"], *_decision_evidence(outcome["violation"])],
        ),
        _check(
            "return-is-a-real-relocation",
            outcome["second_return"]["status"] == "COMPLETED"
            and return_event is not None
            and return_event["payload"]["after_location"]
            == {"kind": "inside_object", "id": "object:travelling-bag"},
            f"returned location={None if return_event is None else return_event['payload'].get('after_location')}",
            _decision_evidence(outcome["second_return"]),
        ),
        _check(
            "body-response-physically-blocks-later-access",
            block_event is not None
            and block_event["kind"] == "body_block_changed"
            and primary.state["body_blocks"].get("object:carved-keepsake") == "p004"
            and outcome["after_response"]["status"] == "REJECTED"
            and outcome["after_response"]["reason"] == "body-blocked",
            f"blocker={primary.state['body_blocks'].get('object:carved-keepsake')}; settlement={outcome['after_response']['status']}/{outcome['after_response']['reason']}",
            [outcome["response"]["fact_event_id"], outcome["after_response"]["settlement_event_id"]],
        ),
        _check(
            "matched-signal-only-control-remains-accessible",
            _journal_prefix_hash(primary, outcome["matched_history_event_id"])
            == _journal_prefix_hash(signal_control, control["matched_history_event_id"])
            and control["after_response"]["status"] == "COMPLETED"
            and not signal_control.state["body_blocks"],
            f"matched prefix equal; body response={outcome['after_response']['status']}; signal-only response={control['after_response']['status']}",
        ),
    ]
    return _experiment(
        "E10",
        "Carried items, permission, violation, return and bodily obstruction",
        "Signals can express item permission or refusal, but only settled physical relocation and bodily obstruction change access.",
        {
            "seed": primary.config["seed"],
            "item": "object:carved-keepsake",
            "visitor": "p003",
            "custodian": "p007",
            "responder": "p004",
            "matched_control": "same history followed by a signal without bodily obstruction",
        },
        primary,
        checks,
        variants={"signal-without-body-obstruction": signal_control},
        extra_evidence={"primary_chain": outcome, "control_chain": control},
        audit_actor_ids=["p003", "p004", "p007"],
        audit_macro=False,
        audit_narrative=False,
    )


# @section:e11_detached_storage_and_custody - E11 脱离保管、持有与主张分离实验
def _run_e11(*, prior_custodian_absent: bool) -> tuple[EcosystemEngine, dict[str, Any]]:
    engine = EcosystemEngine.create(default_civilization_config())
    runtime = engine.civilization
    assert runtime is not None
    result: dict[str, Any] = {}
    result["unlock"] = runtime.decide(
        "p007", {"kind": "object_unlock", "target_id": "object:cedar-chest"}
    )
    result["open"] = runtime.decide(
        "p007", {"kind": "container_access", "target_id": "object:cedar-chest"}
    )
    result["prior_claim"] = runtime.form_claim(
        "p007",
        target={"kind": "object", "id": "object:stored-lantern"},
        assertion={"control": "exclusive-use", "basis": "stored-and-maintained"},
    )
    if prior_custodian_absent:
        result["custodian_motion"] = [
            runtime.decide("p007", {"kind": "space_exit", "target_id": "space:cedar-house"}),
            runtime.decide("p007", {"kind": "travel", "target_id": "field"}),
        ]
    else:
        result["custodian_motion"] = [
            runtime.decide("p007", {"kind": "remain", "target_id": "p007"}),
            runtime.decide("p007", {"kind": "remain", "target_id": "p007"}),
        ]
    result["detached_snapshot"] = {
        "object": deepcopy(engine.state["objects"]["object:stored-lantern"]),
        "context": resolve_object_context(engine.state, "object:stored-lantern"),
        "prior_custodian_body": deepcopy(engine.state["actors"]["p007"]),
    }
    result["entry"] = runtime.decide(
        "p003", {"kind": "space_entry", "target_id": "space:cedar-house"}
    )
    result["conflicting_claim"] = runtime.form_claim(
        "p003",
        target={"kind": "object", "id": "object:stored-lantern"},
        assertion={"control": "shared-use", "basis": "found-unheld"},
    )
    result["take"] = runtime.decide(
        "p003", {"kind": "object_access", "target_id": "object:stored-lantern"}
    )
    result["leave_in_space"] = runtime.decide(
        "p003",
        {
            "kind": "object_return",
            "target_id": "object:stored-lantern",
            "destination": {"kind": "inside_space", "id": "space:cedar-house"},
        },
    )
    return engine, result


def experiment_e11() -> Experiment:
    primary, outcome = _run_e11(prior_custodian_absent=True)
    present, control = _run_e11(prior_custodian_absent=False)
    detached = outcome["detached_snapshot"]
    lantern = primary.state["objects"]["object:stored-lantern"]
    p007_claim = _event(primary, outcome["prior_claim"]["claim_event_id"])
    p003_claim = _event(primary, outcome["conflicting_claim"]["claim_event_id"])
    take_event = _event(primary, outcome["take"]["fact_event_id"])
    place_event = _event(primary, outcome["leave_in_space"]["fact_event_id"])
    checks = [
        _check(
            "detached-storage-persists-while-prior-custodian-is-absent",
            detached["prior_custodian_body"]["location_id"] == "field"
            and detached["object"]["location"]
            == {"kind": "inside_object", "id": "object:cedar-chest"}
            and detached["context"]["location_id"] == "settlement"
            and detached["context"]["carrier_actor_id"] is None,
            f"body={detached['prior_custodian_body']['location_id']}; object_context={detached['context']}",
            [
                event_id
                for decision in outcome["custodian_motion"]
                for event_id in _decision_evidence(decision)[-1:]
            ],
        ),
        _check(
            "physical-object-has-no-owner-permission-field",
            "owner_id" not in lantern and "permission" not in lantern,
            f"physical object fields={sorted(lantern)}",
        ),
        _check(
            "conflicting-private-claims-coexist",
            p007_claim is not None
            and p003_claim is not None
            and p007_claim["payload"]["claim"] != p003_claim["payload"]["claim"]
            and outcome["prior_claim"]["claim_event_id"]
            in primary.state["private"]["p007"]["claim_heads"].values()
            and outcome["conflicting_claim"]["claim_event_id"]
            in primary.state["private"]["p003"]["claim_heads"].values(),
            "p007 and p003 retain different actor-scoped versions for the same lantern",
            [outcome["prior_claim"]["claim_event_id"], outcome["conflicting_claim"]["claim_event_id"]],
        ),
        _check(
            "holding-custody-and-claim-are-distinct",
            take_event is not None
            and take_event["payload"]["after_holder_actor_id"] == "p003"
            and lantern["location"] == {"kind": "inside_space", "id": "space:cedar-house"}
            and lantern["custodian_actor_id"] == "p003"
            and resolve_object_context(primary.state, "object:stored-lantern")["carrier_actor_id"] is None,
            f"final location={lantern['location']}; custodian={lantern['custodian_actor_id']}; active holder={resolve_object_context(primary.state, 'object:stored-lantern')['carrier_actor_id']}",
            [outcome["take"]["fact_event_id"], outcome["leave_in_space"]["fact_event_id"]],
        ),
        _check(
            "claims-neither-grant-nor-prevent-physical-relocation",
            outcome["take"]["status"] == outcome["leave_in_space"]["status"] == "COMPLETED"
            and place_event is not None
            and place_event["kind"] == "object_relocated",
            f"take={outcome['take']['status']}; placement={outcome['leave_in_space']['status']}",
            _decision_evidence(outcome["take"]) + _decision_evidence(outcome["leave_in_space"]),
        ),
        _check(
            "matched-presence-control-keeps-object-mechanics",
            control["take"]["status"] == control["leave_in_space"]["status"] == "COMPLETED"
            and primary.state["objects"]["object:stored-lantern"]
            == present.state["objects"]["object:stored-lantern"]
            and control["detached_snapshot"]["prior_custodian_body"]["space_id"]
            == "space:cedar-house",
            f"absent body={detached['prior_custodian_body']['location_id']}; present body space={control['detached_snapshot']['prior_custodian_body']['space_id']}",
        ),
    ]
    return _experiment(
        "E11",
        "Detached storage and separation of possession, custody and claim",
        "An object stays in its physical container when a prior custodian leaves, while later holding, custody and conflicting actor-local claims change through separate event chains.",
        {
            "seed": primary.config["seed"],
            "stored_object": "object:stored-lantern",
            "container": "object:cedar-chest",
            "matched_control": "same operations with the prior custodian remaining in the house",
        },
        primary,
        checks,
        variants={"prior-custodian-present": present},
        extra_evidence={"primary_chain": outcome, "control_chain": control},
        audit_actor_ids=["p003", "p007"],
        audit_macro=False,
        audit_narrative=False,
    )


# @section:e12_residence_signal_and_hard_limits - E12 居所信号、社会克制与物理硬限制实验
def _residence_config() -> dict[str, Any]:
    config = default_civilization_config()
    for actor_id in config["civilization"]["actor_locations"]:
        if actor_id not in config["civilization"]["actor_spaces"]:
            config["civilization"]["actor_locations"][actor_id] = "settlement"
    return config


def _unique_profile_extreme(
    actor_ids: Iterable[str],
    *,
    score: Callable[[str], tuple[int, ...]],
    role: str,
    maximum: bool,
) -> str:
    """Select a scenario role only when explicit profile values decide it.

    Actor identifiers are deliberately excluded from the score and are never a
    fallback tie-breaker.  A seed whose explicit profiles do not uniquely
    support the requested role makes the fixture invalid instead of silently
    turning an identifier into behavioral policy.
    """

    scored = [(actor_id, score(actor_id)) for actor_id in actor_ids]
    if not scored:
        raise AssertionError(f"no eligible actors for role {role}")
    extreme = (max if maximum else min)(value for _, value in scored)
    matches = [actor_id for actor_id, value in scored if value == extreme]
    if len(matches) != 1:
        raise AssertionError(
            f"explicit profile values do not uniquely select role {role}: {matches}"
        )
    return matches[0]


def _residence_visitors(config: Mapping[str, Any]) -> dict[str, str]:
    occupants = set(config["civilization"]["actor_spaces"])
    eligible = [
        actor_id
        for actor_id, location_id in config["civilization"]["actor_locations"].items()
        if actor_id not in occupants and location_id == "settlement"
    ]
    profiles = {
        actor_id: deterministic_actor_profile(config["seed"], actor_id)
        for actor_id in eligible
    }
    return {
        "restrained": _unique_profile_extreme(
            eligible,
            score=lambda actor_id: (
                profiles[actor_id]["threshold_caution_u64"],
                profiles[actor_id]["choice_seed_u64"],
                profiles[actor_id]["copy_precision_u64"],
            ),
            role="socially restrained visitor",
            maximum=True,
        ),
        "intruding": _unique_profile_extreme(
            eligible,
            score=lambda actor_id: (
                profiles[actor_id]["threshold_caution_u64"],
                -profiles[actor_id]["ambiguity_tolerance_u64"],
                profiles[actor_id]["choice_seed_u64"],
            ),
            role="threshold-intruding visitor",
            maximum=False,
        ),
    }


def _run_e12(
    *,
    response_kind: str,
    visitor_role: str,
    lock_portal: bool,
) -> tuple[EcosystemEngine, dict[str, Any]]:
    config = _residence_config()
    roles = _residence_visitors(config)
    visitor_id = roles[visitor_role]
    host_id = "p007"
    engine = EcosystemEngine.create(config)
    runtime = engine.civilization
    assert runtime is not None
    result: dict[str, Any] = {
        "roles": {"host": host_id, "visitor": visitor_id, **roles},
        "visitor_profile": deepcopy(
            engine.state["private"][visitor_id]["decision_profile"]
        ),
        "initial_occupants": sorted(
            actor_id
            for actor_id, actor in engine.state["actors"].items()
            if actor.get("space_id") == "space:cedar-house"
        )
    }
    result["host_exit"] = runtime.decide(
        host_id, {"kind": "space_exit", "target_id": "space:cedar-house"}
    )
    result["request"] = runtime.decide(
        visitor_id,
        {
            "kind": "expression",
            "target_id": "space:cedar-house",
            "physical_form": "two-soft-knocks-and-rising-voice",
            "target_actor_id": host_id,
            "trace_tokens": [
                "gesture|two-soft-knocks",
                "spoken|may-I-cross-this-threshold",
            ],
        },
    )
    response_spec = {
        "encouraging": {
            "physical_form": "open-palm-and-side-step",
            "trace_tokens": [
                "gesture|open-palm",
                "motion|step-away-from-threshold",
            ],
        },
        "discouraging": {
            "physical_form": "closed-palm-and-still-body",
            "trace_tokens": [
                "gesture|closed-palm",
                "motion|hold-position-near-threshold",
            ],
        },
    }[response_kind]
    result["response"] = runtime.decide(
        host_id,
        {
            "kind": "expression",
            "target_id": "space:cedar-house",
            **response_spec,
            "target_actor_id": visitor_id,
            "signal_event_id": result["request"]["fact_event_id"],
        },
    )
    if lock_portal:
        result["portal_intervention"] = [
            runtime.decide(
                host_id, {"kind": "container_access", "target_id": "object:cedar-door"}
            ),
            runtime.decide(
                host_id, {"kind": "object_lock", "target_id": "object:cedar-door"}
            ),
        ]
    else:
        runtime.elapse(2)
        result["portal_intervention"] = []
    result["entry"] = runtime.decide(
        visitor_id,
        {
            "kind": "space_entry",
            "target_id": "space:cedar-house",
            "signal_event_id": result["response"]["fact_event_id"],
        },
    )
    result["occupants_after_entry"] = sorted(
        actor_id
        for actor_id, actor in engine.state["actors"].items()
        if actor.get("space_id") == "space:cedar-house"
    )
    if result["entry"]["status"] == "COMPLETED":
        result["exit"] = runtime.decide(
            visitor_id, {"kind": "space_exit", "target_id": "space:cedar-house"}
        )
    else:
        result["exit"] = None
    return engine, result


def _run_e12_capacity() -> tuple[EcosystemEngine, dict[str, Any]]:
    config = _residence_config()
    config["civilization"]["actor_spaces"] = {
        "p000": "space:cedar-house",
        "p001": "space:cedar-house",
        "p002": "space:cedar-house",
        "p007": "space:cedar-house",
    }
    visitor_id = _residence_visitors(config)["restrained"]
    engine = EcosystemEngine.create(config)
    runtime = engine.civilization
    assert runtime is not None
    entry = runtime.decide(
        visitor_id,
        {"kind": "space_entry", "target_id": "space:cedar-house"},
    )
    return engine, {
        "visitor": visitor_id,
        "occupants": sorted(
            actor_id
            for actor_id, actor in engine.state["actors"].items()
            if actor.get("space_id") == "space:cedar-house"
        ),
        "entry": entry,
    }


def experiment_e12() -> Experiment:
    restrained, restraint = _run_e12(
        response_kind="discouraging",
        visitor_role="restrained",
        lock_portal=False,
    )
    intruded, intrusion = _run_e12(
        response_kind="discouraging",
        visitor_role="intruding",
        lock_portal=False,
    )
    allowed, permission = _run_e12(
        response_kind="encouraging",
        visitor_role="restrained",
        lock_portal=False,
    )
    locked, lock = _run_e12(
        response_kind="discouraging",
        visitor_role="intruding",
        lock_portal=True,
    )
    capacity_engine, capacity = _run_e12_capacity()
    refusal_signal = _event(restrained, restraint["response"]["fact_event_id"])
    intruded_entry = _event(intruded, intrusion["entry"]["fact_event_id"])
    locked_settlement = _event(locked, lock["entry"]["settlement_event_id"])
    lock_facts = [
        _event(locked, result["fact_event_id"])
        for result in lock["portal_intervention"]
    ]
    checks = [
        _check(
            "private-space-has-real-portal-and-shared-occupancy",
            restraint["initial_occupants"] == ["p000", "p007"]
            and restrained.state["spaces"]["space:cedar-house"]["portal_object_id"]
            == "object:cedar-door",
            f"initial occupants={restraint['initial_occupants']}; portal={restrained.state['spaces']['space:cedar-house']['portal_object_id']}",
        ),
        _check(
            "entry-request-and-response-are-interpreted-signals",
            refusal_signal is not None
            and refusal_signal["kind"] == "signal_emitted"
            and restraint["request"]["fact_event_id"]
            in restrained.journal.get(restraint["response"]["observation_event_id"])["payload"]["observed_event_ids"]
            and restrained.journal.get(restraint["response"]["interpretation_event_id"])["payload"]["social_reading"]
            == "threshold-crossing-query"
            and restraint["response"]["fact_event_id"]
            in restrained.journal.get(restraint["entry"]["observation_event_id"])["payload"]["observed_event_ids"]
            and restrained.journal.get(restraint["entry"]["interpretation_event_id"])["payload"]["social_reading"]
            == "entry-discouraging-gesture",
            "request and response each cross sender decision, physical signal, receiver observation and actor-private interpretation",
            [
                restraint["request"]["fact_event_id"],
                restraint["response"]["interpretation_event_id"],
                restraint["response"]["fact_event_id"],
                restraint["entry"]["interpretation_event_id"],
            ],
        ),
        _check(
            "same-open-path-can-produce-social-restraint",
            restraint["entry"]["status"] == "COMPLETED"
            and restraint["entry"]["selected_mode"] == "comply"
            and restraint["entry"]["fact_event_id"] is None
            and restraint["roles"]["visitor"] not in restraint["occupants_after_entry"]
            and restrained.state["objects"]["object:cedar-door"]["open"] is True
            and restrained.state["objects"]["object:cedar-door"]["locked"] is False,
            f"mode={restraint['entry']['selected_mode']}; settlement={restraint['entry']['status']}; occupants={restraint['occupants_after_entry']}",
            [restraint["response"]["fact_event_id"], *_decision_evidence(restraint["entry"])],
        ),
        _check(
            "same-discouraging-signal-can-be-violated",
            intrusion["entry"]["status"] == "COMPLETED"
            and intrusion["entry"]["selected_mode"] == "violate"
            and intruded_entry is not None
            and intruded_entry["kind"] == "actor_space_changed"
            and intrusion["roles"]["visitor"] in intrusion["occupants_after_entry"]
            and intruded.state["objects"]["object:cedar-door"]
            == restrained.state["objects"]["object:cedar-door"],
            f"restrained={restraint['entry']['selected_mode']}; contrary={intrusion['entry']['selected_mode']}; shared portal state=open/unlocked",
            [intrusion["response"]["fact_event_id"], *_decision_evidence(intrusion["entry"])],
        ),
        _check(
            "encouraging-response-is-followed-by-entry",
            permission["entry"]["status"] == "COMPLETED"
            and permission["entry"]["selected_mode"] == "direct"
            and permission["entry"]["fact_event_id"] is not None
            and allowed.journal.get(permission["entry"]["interpretation_event_id"])[
                "payload"
            ]["social_reading"]
            == "entry-encouraging-gesture"
            and allowed.state["objects"]["object:cedar-door"]
            == restrained.state["objects"]["object:cedar-door"],
            f"entry={permission['entry']['status']}/{permission['entry']['selected_mode']}; portal matches restraint branch",
            [permission["response"]["fact_event_id"], *_decision_evidence(permission["entry"])],
        ),
        _check(
            "matched-physical-lock-branch-rejects-entry",
            all(event is not None and event["kind"] == "object_state_changed" for event in lock_facts)
            and locked.state["objects"]["object:cedar-door"]["locked"] is True
            and lock["entry"]["status"] == "REJECTED"
            and lock["entry"]["reason"] == "portal-physically-locked"
            and locked_settlement is not None,
            f"locked={locked.state['objects']['object:cedar-door']['locked']}; settlement={lock['entry']['status']}/{lock['entry']['reason']}",
        ),
        _check(
            "space-capacity-remains-a-distinct-hard-limit",
            len(capacity["occupants"]) == capacity_engine.state["spaces"][
                "space:cedar-house"
            ]["capacity_u64"]
            and capacity["entry"]["status"] == "REJECTED"
            and capacity["entry"]["reason"] == "space-capacity-insufficient",
            f"occupants={capacity['occupants']}; settlement={capacity['entry']['status']}/{capacity['entry']['reason']}",
            _decision_evidence(capacity["entry"]),
        ),
    ]
    return _experiment(
        "E12",
        "Private residence, interpreted visitor signals, social restraint and hard limits",
        "Concrete threshold signals can be interpreted as encouraging or discouraging without becoming an air wall: one actor stays out, another enters through the same open path, while a lock and full capacity remain independent hard limits.",
        {
            "seed": restrained.config["seed"],
            "space": "space:cedar-house",
            "visitors_selected_by_profile_predicate": restraint["roles"],
            "responder": restraint["roles"]["host"],
            "matched_controls": [
                "encouraging/open",
                "discouraging/open/contrary",
                "discouraging/physically-locked",
                "capacity-full",
            ],
        },
        restrained,
        checks,
        variants={
            "discouraging-signal-violated": intruded,
            "encouraging-signal-unlocked": allowed,
            "discouraging-signal-physically-locked": locked,
            "capacity-full": capacity_engine,
        },
        extra_evidence={
            "social_restraint_chain": restraint,
            "discouraging_signal_violated_chain": intrusion,
            "encouraging_signal_entry_chain": permission,
            "discouraging_signal_locked_chain": lock,
            "capacity_chain": capacity,
        },
        audit_actor_ids=sorted(
            {
                restraint["roles"]["visitor"],
                intrusion["roles"]["visitor"],
                restraint["roles"]["host"],
            }
        ),
        audit_macro=False,
        audit_narrative=False,
    )


# @section:e13_practice_transmission_and_revision - E13 实践传播、错误复制与回应修订实验
_E13_PROFILE_FIELDS = (
    "copy_precision_u64",
    "threshold_caution_u64",
    "response_assertiveness_u64",
    "effort_sensitivity_u64",
    "ambiguity_tolerance_u64",
    "choice_seed_u64",
)


def _e13_full_profile_tuple(profile: Mapping[str, Any]) -> tuple[int, ...]:
    return tuple(int(profile[field]) for field in _E13_PROFILE_FIELDS)


def _e13_config_and_roles() -> tuple[dict[str, Any], dict[str, Any]]:
    config = default_civilization_config()
    profiles = {
        f"p{index:03d}": deterministic_actor_profile(
            config["seed"], f"p{index:03d}"
        )
        for index in range(config["actor_count"])
    }
    learner = _unique_profile_extreme(
        profiles,
        role="learner",
        score=lambda actor_id: (
            int(profiles[actor_id]["copy_precision_u64"]),
            -int(profiles[actor_id]["effort_sensitivity_u64"]),
            *_e13_full_profile_tuple(profiles[actor_id]),
        ),
        maximum=False,
    )
    critic_profiles = {
        actor_id: profile
        for actor_id, profile in profiles.items()
        if actor_id != learner
    }
    critic = _unique_profile_extreme(
        critic_profiles,
        role="critic",
        score=lambda actor_id: (
            int(critic_profiles[actor_id]["response_assertiveness_u64"])
            + int(critic_profiles[actor_id]["ambiguity_tolerance_u64"]),
            *_e13_full_profile_tuple(critic_profiles[actor_id]),
        ),
        maximum=True,
    )
    literal_profiles = {
        actor_id: profile
        for actor_id, profile in profiles.items()
        if actor_id not in {learner, critic}
        and profile["copy_precision_u64"] >= 5
    }
    literal_actor = _unique_profile_extreme(
        literal_profiles,
        role="literal_actor",
        score=lambda actor_id: (
            int(literal_profiles[actor_id]["threshold_caution_u64"]),
            *_e13_full_profile_tuple(literal_profiles[actor_id]),
        ),
        maximum=True,
    )
    roles = {
        "learner": learner,
        "critic": critic,
        "literal_actor": literal_actor,
        "profiles": {
            actor_id: deepcopy(profiles[actor_id])
            for actor_id in (learner, critic, literal_actor)
        },
        "selection_predicates": {
            "learner": "unique minimum (copy_precision, negative effort_sensitivity, full explicit profile tuple); fail on a full-score tie",
            "critic": "unique maximum (response_assertiveness plus ambiguity_tolerance, full explicit profile tuple); fail on a full-score tie",
            "literal_actor": "copy_precision >= 5, then unique maximum (threshold_caution, full explicit profile tuple); fail on a full-score tie",
        },
    }
    return _mine_config(learner, critic, literal_actor), roles


def _initial_comparison_receipt(
    engine: EcosystemEngine,
    roles: Mapping[str, Any],
) -> dict[str, Any]:
    root = engine.journal.events[0]
    profile_events = {
        actor_id: engine.state["private"][actor_id]["decision_profile_event_id"]
        for actor_id in sorted(engine.state["private"])
    }
    profile_values = {
        actor_id: deepcopy(
            engine.state["private"][actor_id]["decision_profile"]
        )
        for actor_id in sorted(profile_events)
    }
    physical_state = {
        "actors": deepcopy(engine.state["actors"]),
        "objects": deepcopy(engine.state["objects"]),
        "spaces": deepcopy(engine.state["spaces"]),
        "body_blocks": deepcopy(engine.state["body_blocks"]),
    }
    complete_state = deepcopy(engine.state)
    initial_journal = deepcopy(engine.journal.events)
    return {
        "seed": engine.config["seed"],
        "config_sha256": sha256_json(engine.config),
        "config_snapshot": deepcopy(engine.config),
        "root_payload_sha256": sha256_json(root["payload"]),
        "root_event_hash": root["event_hash"],
        "physical_state_sha256": _physical_hash(engine),
        "physical_state_snapshot": physical_state,
        "complete_state_sha256": sha256_json(complete_state),
        "complete_state_snapshot": complete_state,
        "initial_journal_sha256": sha256_json(initial_journal),
        "initial_journal_snapshot": initial_journal,
        "profile_values_sha256": sha256_json(profile_values),
        "profile_values_snapshot": profile_values,
        "profile_event_ids": profile_events,
        "selected_roles": {
            role: roles[role]
            for role in ("learner", "critic", "literal_actor")
        },
    }


def _e13_external_schedule() -> list[dict[str, Any]]:
    return [
        {
            "step": 1,
            "input": {
                "kind": "source-contact-opportunity",
                "actor_role": "literal_actor",
                "source_object_id": "object:mine-warning-mark",
                "scheduled_tick": 1,
            },
        },
        {
            "step": 2,
            "input": {
                "kind": "decision-cue",
                "actor_role": "literal_actor",
                "cue": {
                    "kind": "space_entry",
                    "target_id": "space:mine-chamber",
                },
                "scheduled_tick": 2,
            },
        },
    ]


def _run_e13_wrong_copy(
    *,
    corrective_response: bool,
) -> tuple[EcosystemEngine, dict[str, Any]]:
    config, roles = _e13_config_and_roles()
    learner = roles["learner"]
    critic = roles["critic"]
    engine = EcosystemEngine.create(config)
    runtime = engine.civilization
    assert runtime is not None
    result: dict[str, Any] = {
        "roles": roles,
        "initial_receipt": _initial_comparison_receipt(engine, roles),
        "initial_physical_hash": _physical_hash(engine),
    }
    result["first_learning"] = runtime.observe_practice_source(
        learner, source_object_id="object:mine-warning-mark"
    )
    result["first_use"] = runtime.decide(
        learner, {"kind": "space_entry", "target_id": "space:mine-chamber"}
    )
    result["same_source_without_response"] = runtime.observe_practice_source(
        learner,
        source_object_id="object:mine-warning-mark",
    )
    result["critic_learning"] = runtime.observe_practice_source(
        critic,
        source_object_id="object:mine-warning-mark",
    )
    if corrective_response:
        result["social_response"] = runtime.decide(
            critic,
            {
                "kind": "signal_response",
                "target_id": "space:mine-chamber",
                "signal_event_id": result["first_use"]["fact_event_id"],
            },
        )
    else:
        observed_form = engine.journal.get(result["first_use"]["fact_event_id"])[
            "payload"
        ]["physical_form"]
        result["social_response"] = runtime.decide(
            critic,
            {
                "kind": "expression",
                "target_id": "space:mine-chamber",
                "physical_form": "one-even-bell-stroke-and-open-hand",
                "target_actor_id": learner,
                "trace_tokens": [
                    f"response-to|{result['first_use']['fact_event_id']}",
                    f"observed-form|{observed_form}",
                    f"expected-form|{observed_form}",
                ],
                "signal_event_id": result["first_use"]["fact_event_id"],
            },
        )
    result["second_learning"] = runtime.observe_practice_source(
        learner,
        source_object_id="object:mine-warning-mark",
        response_event_id=result["social_response"]["fact_event_id"],
    )
    result["revised_use"] = runtime.decide(
        learner, {"kind": "space_entry", "target_id": "space:mine-chamber"}
    )
    result["final_physical_hash"] = _physical_hash(engine)
    return engine, result


def _run_e13_literal_copy() -> tuple[EcosystemEngine, dict[str, Any]]:
    config, roles = _e13_config_and_roles()
    actor_id = roles["literal_actor"]
    engine = EcosystemEngine.create(config)
    runtime = engine.civilization
    assert runtime is not None
    result: dict[str, Any] = {
        "roles": roles,
        "initial_receipt": _initial_comparison_receipt(engine, roles),
        "external_schedule": _e13_external_schedule(),
        "treatment_assignment": {
            "source_contact_enabled": True,
            "sole_branch_difference": "direct source contact and its descendants",
        },
        "initial_physical_hash": _physical_hash(engine),
    }
    result["learning"] = runtime.observe_practice_source(
        actor_id, source_object_id="object:mine-warning-mark"
    )
    result["use"] = runtime.decide(
        actor_id, {"kind": "space_entry", "target_id": "space:mine-chamber"}
    )
    result["final_physical_hash"] = _physical_hash(engine)
    return engine, result


def _run_e13_no_transmission() -> tuple[EcosystemEngine, dict[str, Any]]:
    config, roles = _e13_config_and_roles()
    actor_id = roles["literal_actor"]
    engine = EcosystemEngine.create(config)
    runtime = engine.civilization
    assert runtime is not None
    result: dict[str, Any] = {
        "roles": roles,
        "initial_receipt": _initial_comparison_receipt(engine, roles),
        "external_schedule": _e13_external_schedule(),
        "treatment_assignment": {
            "source_contact_enabled": False,
            "sole_branch_difference": "direct source contact and its descendants",
        },
        "initial_physical_hash": _physical_hash(engine),
    }
    runtime.elapse(1)
    result["use"] = runtime.decide(
        actor_id, {"kind": "space_entry", "target_id": "space:mine-chamber"}
    )
    result["final_physical_hash"] = _physical_hash(engine)
    return engine, result


def _is_direct_parent(engine: EcosystemEngine, child_id: str, parent_id: str) -> bool:
    return parent_id in engine.journal.get(child_id)["parent_event_ids"]


def _is_ancestor(
    engine: EcosystemEngine,
    descendant_id: str,
    ancestor_id: str,
) -> bool:
    return any(
        event["event_id"] == ancestor_id
        for event in engine.journal.trace(descendant_id)["events"]
    )


def _json_pointer_differences(
    left: Any,
    right: Any,
    *,
    pointer: str = "",
) -> list[dict[str, Any]]:
    if isinstance(left, Mapping) and isinstance(right, Mapping):
        result: list[dict[str, Any]] = []
        for key in sorted(set(left) | set(right), key=str):
            escaped = str(key).replace("~", "~0").replace("/", "~1")
            child_pointer = f"{pointer}/{escaped}"
            if key not in left:
                result.append(
                    {"pointer": child_pointer, "left": None, "right": deepcopy(right[key])}
                )
            elif key not in right:
                result.append(
                    {"pointer": child_pointer, "left": deepcopy(left[key]), "right": None}
                )
            else:
                result.extend(
                    _json_pointer_differences(
                        left[key], right[key], pointer=child_pointer
                    )
                )
        return result
    if isinstance(left, list) and isinstance(right, list):
        result = []
        for index in range(max(len(left), len(right))):
            child_pointer = f"{pointer}/{index}"
            if index >= len(left):
                result.append(
                    {
                        "pointer": child_pointer,
                        "left": None,
                        "right": deepcopy(right[index]),
                    }
                )
            elif index >= len(right):
                result.append(
                    {
                        "pointer": child_pointer,
                        "left": deepcopy(left[index]),
                        "right": None,
                    }
                )
            else:
                result.extend(
                    _json_pointer_differences(
                        left[index], right[index], pointer=child_pointer
                    )
                )
        return result
    if left == right:
        return []
    return [{"pointer": pointer or "/", "left": deepcopy(left), "right": deepcopy(right)}]


_E13_MISSING = object()
_E13_EVENT_TRANSPORT_FIELDS = {
    "event_id",
    "event_hash",
    "previous_event_hash",
    "sequence",
}


def _e13_json_field_differences(
    left: Any = _E13_MISSING,
    right: Any = _E13_MISSING,
    *,
    pointer: str = "",
) -> list[dict[str, Any]]:
    if isinstance(left, Mapping) or isinstance(right, Mapping):
        left_mapping = left if isinstance(left, Mapping) else {}
        right_mapping = right if isinstance(right, Mapping) else {}
        result: list[dict[str, Any]] = []
        for key in sorted(set(left_mapping) | set(right_mapping), key=str):
            escaped = str(key).replace("~", "~0").replace("/", "~1")
            result.extend(
                _e13_json_field_differences(
                    left_mapping.get(key, _E13_MISSING),
                    right_mapping.get(key, _E13_MISSING),
                    pointer=f"{pointer}/{escaped}",
                )
            )
        return result
    if isinstance(left, list) or isinstance(right, list):
        left_list = left if isinstance(left, list) else []
        right_list = right if isinstance(right, list) else []
        result = []
        for index in range(max(len(left_list), len(right_list))):
            result.extend(
                _e13_json_field_differences(
                    left_list[index] if index < len(left_list) else _E13_MISSING,
                    right_list[index] if index < len(right_list) else _E13_MISSING,
                    pointer=f"{pointer}/{index}",
                )
            )
        return result
    if left is not _E13_MISSING and right is not _E13_MISSING and left == right:
        return []
    return [
        {
            "pointer": pointer or "/",
            "treatment_present": left is not _E13_MISSING,
            "treatment_value": None
            if left is _E13_MISSING
            else deepcopy(left),
            "control_present": right is not _E13_MISSING,
            "control_value": None
            if right is _E13_MISSING
            else deepcopy(right),
        }
    ]


def _e13_replace_event_references(
    value: Any,
    event_reference_map: Mapping[str, str],
) -> Any:
    if isinstance(value, str):
        return event_reference_map.get(value, value)
    if isinstance(value, Mapping):
        return {
            key: _e13_replace_event_references(item, event_reference_map)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [
            _e13_replace_event_references(item, event_reference_map)
            for item in value
        ]
    return deepcopy(value)


def _e13_normalize_event(
    event: Mapping[str, Any],
    event_reference_map: Mapping[str, str],
) -> dict[str, Any]:
    return _e13_replace_event_references(
        {
            key: value
            for key, value in event.items()
            if key not in _E13_EVENT_TRANSPORT_FIELDS
        },
        event_reference_map,
    )


def _e13_normalized_branch(
    engine: EcosystemEngine,
    outcome: Mapping[str, Any],
    *,
    contact_enabled: bool,
) -> dict[str, Any]:
    initial_event_count = len(
        outcome["initial_receipt"]["initial_journal_snapshot"]
    )
    shared_before_assignment = engine.journal.events[: initial_event_count + 1]
    if contact_enabled:
        memory_sequence = engine.journal.get(
            outcome["learning"]["memory_event_id"]
        )["sequence"]
        treatment_contact_events = engine.journal.events[
            initial_event_count + 1 : memory_sequence + 1
        ]
        post_assignment_events = engine.journal.events[memory_sequence + 1 :]
    else:
        treatment_contact_events = []
        post_assignment_events = engine.journal.events[initial_event_count + 1 :]

    event_reference_map: dict[str, str] = {}
    for index, event in enumerate(shared_before_assignment):
        event_reference_map[event["event_id"]] = (
            f"shared-before-assignment:{index}:{event['kind']}"
        )
    for index, event in enumerate(treatment_contact_events):
        event_reference_map[event["event_id"]] = (
            f"treatment-contact:{index}:{event['kind']}"
        )
    for index, event in enumerate(post_assignment_events):
        event_reference_map[event["event_id"]] = (
            f"scheduled-after-assignment:{index}:{event['kind']}"
        )

    return {
        "normalization_schema": {
            "version": "e13-paired-field-diff-v1",
            "removed_transport_fields": sorted(_E13_EVENT_TRANSPORT_FIELDS),
            "event_reference_rule": "replace exact event IDs by section, ordinal and kind; preserve every semantic payload field and parent edge",
        },
        "shared_before_assignment": [
            _e13_normalize_event(event, event_reference_map)
            for event in shared_before_assignment
        ],
        "treatment_contact_events": [
            _e13_normalize_event(event, event_reference_map)
            for event in treatment_contact_events
        ],
        "treatment_contact_event_ids": [
            event["event_id"] for event in treatment_contact_events
        ],
        "post_assignment_events": [
            _e13_normalize_event(event, event_reference_map)
            for event in post_assignment_events
        ],
        "post_assignment_event_ids": [
            event["event_id"] for event in post_assignment_events
        ],
        "normalized_private_state": _e13_replace_event_references(
            engine.state["private"],
            event_reference_map,
        ),
    }


def experiment_e13() -> Experiment:
    # @section:e13_variant_runs - 运行纠正、非纠正、直接接触与无接触分支
    primary, wrong = _run_e13_wrong_copy(corrective_response=True)
    non_corrective, non_corrective_outcome = _run_e13_wrong_copy(
        corrective_response=False
    )
    literal, correct = _run_e13_literal_copy()
    uninformed, no_transmission = _run_e13_no_transmission()

    first_learning = wrong["first_learning"]
    first_use = wrong["first_use"]
    second_learning = wrong["second_learning"]
    revised_use = wrong["revised_use"]
    first_signal = _event(primary, first_use["fact_event_id"])
    revised_signal = _event(primary, revised_use["fact_event_id"])
    correct_candidates = literal.journal.get(correct["use"]["candidate_event_id"])
    uninformed_candidates = uninformed.journal.get(no_transmission["use"]["candidate_event_id"])
    source_fact_id = primary.state["last_fact_by_object"]["object:mine-warning-mark"]
    contact_root_id = correct["learning"]["observation_event_id"]
    paired_source_fact_id = literal.state["last_fact_by_object"][
        "object:mine-warning-mark"
    ]
    contact_observation = literal.journal.get(contact_root_id)
    contact_boundary_ids = [
        parent_id
        for parent_id in contact_observation["parent_event_ids"]
        if literal.journal.get(parent_id)["kind"] == "decision_boundary_opened"
    ]
    contact_boundary_id = (
        contact_boundary_ids[0] if len(contact_boundary_ids) == 1 else ""
    )
    # @section:e13_paired_normalization - 归一化配对分支并核对初始条件与共同调度
    normalized_treatment = _e13_normalized_branch(
        literal,
        correct,
        contact_enabled=True,
    )
    normalized_control = _e13_normalized_branch(
        uninformed,
        no_transmission,
        contact_enabled=False,
    )
    initial_config_differences = _e13_json_field_differences(
        correct["initial_receipt"]["config_snapshot"],
        no_transmission["initial_receipt"]["config_snapshot"],
    )
    initial_state_differences = _e13_json_field_differences(
        correct["initial_receipt"]["complete_state_snapshot"],
        no_transmission["initial_receipt"]["complete_state_snapshot"],
    )
    initial_physical_differences = _e13_json_field_differences(
        correct["initial_receipt"]["physical_state_snapshot"],
        no_transmission["initial_receipt"]["physical_state_snapshot"],
    )
    stable_profile_differences = _e13_json_field_differences(
        correct["initial_receipt"]["profile_values_snapshot"],
        no_transmission["initial_receipt"]["profile_values_snapshot"],
    )
    initial_journal_differences = _e13_json_field_differences(
        correct["initial_receipt"]["initial_journal_snapshot"],
        no_transmission["initial_receipt"]["initial_journal_snapshot"],
    )
    external_schedule_differences = _e13_json_field_differences(
        correct["external_schedule"],
        no_transmission["external_schedule"],
    )
    treatment_assignment_differences = _e13_json_field_differences(
        correct["treatment_assignment"],
        no_transmission["treatment_assignment"],
    )
    shared_journal_differences = _e13_json_field_differences(
        normalized_treatment["shared_before_assignment"],
        normalized_control["shared_before_assignment"],
    )
    # @section:e13_post_contact_diff_analysis - 分析接触后事件与私有状态的字段差异
    post_assignment_alignment = (
        len(normalized_treatment["post_assignment_events"])
        == len(normalized_control["post_assignment_events"])
        and [
            event["kind"]
            for event in normalized_treatment["post_assignment_events"]
        ]
        == [
            event["kind"]
            for event in normalized_control["post_assignment_events"]
        ]
    )
    post_assignment_differences: list[dict[str, Any]] = []
    for index, (treatment_event, control_event) in enumerate(
        zip(
            normalized_treatment["post_assignment_events"],
            normalized_control["post_assignment_events"],
        )
    ):
        event_differences = _e13_json_field_differences(
            treatment_event,
            control_event,
        )
        if not event_differences:
            continue
        treatment_event_id = normalized_treatment[
            "post_assignment_event_ids"
        ][index]
        control_event_id = normalized_control["post_assignment_event_ids"][
            index
        ]
        post_assignment_differences.append(
            {
                "ordinal": index,
                "event_kind": treatment_event["kind"],
                "treatment_event_id": treatment_event_id,
                "control_event_id": control_event_id,
                "treatment_descends_from_contact": _is_ancestor(
                    literal,
                    treatment_event_id,
                    contact_root_id,
                ),
                "field_differences": event_differences,
            }
        )
    normalized_private_differences = _e13_json_field_differences(
        normalized_treatment["normalized_private_state"],
        normalized_control["normalized_private_state"],
    )
    allowed_private_difference_roots = {
        "interpretation_event_ids",
        "known_world_event_ids",
        "last_decision",
        "memory_event_ids",
        "observations",
        "practice_memories",
        "practice_source_heads",
        "practice_source_history",
        "prepared_actions",
    }
    private_differences_contact_scoped = bool(normalized_private_differences) and all(
        len(parts := difference["pointer"].split("/")) >= 3
        and parts[1] == correct["roles"]["literal_actor"]
        and parts[2] in allowed_private_difference_roots
        for difference in normalized_private_differences
    )
    paired_candidate_differences = _json_pointer_differences(
        correct_candidates["payload"],
        uninformed_candidates["payload"],
    )
    # @section:e13_causal_chain_proofs - 证明接触、记忆、候选、结算与回应的因果链
    paired_chain_proof = {
        event_id: _is_ancestor(literal, event_id, contact_root_id)
        for event_id in (
            correct["learning"]["interpretation_event_id"],
            correct["learning"]["memory_event_id"],
            correct["use"]["preparation_event_id"],
            correct["use"]["candidate_event_id"],
            correct["use"]["selection_event_id"],
            correct["use"]["attempt_event_id"],
            correct["use"]["settlement_event_id"],
            correct["use"]["fact_event_id"],
        )
        if isinstance(event_id, str)
    }
    contact_direct_parent_proof = {
        "single_contact_boundary": len(contact_boundary_ids) == 1,
        "observation_has_contact_boundary_parent": bool(contact_boundary_id)
        and _is_direct_parent(literal, contact_root_id, contact_boundary_id),
        "observation_has_visible_source_parent": _is_direct_parent(
            literal,
            contact_root_id,
            paired_source_fact_id,
        ),
        "interpretation_has_observation_parent": _is_direct_parent(
            literal,
            correct["learning"]["interpretation_event_id"],
            contact_root_id,
        ),
        "memory_has_interpretation_parent": _is_direct_parent(
            literal,
            correct["learning"]["memory_event_id"],
            correct["learning"]["interpretation_event_id"],
        ),
    }
    chain_is_linked = all(
        (
            _is_direct_parent(primary, first_learning["observation_event_id"], source_fact_id),
            _is_direct_parent(
                primary,
                first_learning["interpretation_event_id"],
                first_learning["observation_event_id"],
            ),
            _is_direct_parent(
                primary,
                first_learning["memory_event_id"],
                first_learning["interpretation_event_id"],
            ),
            _is_direct_parent(
                primary, first_use["candidate_event_id"], first_learning["memory_event_id"]
            ),
            _is_direct_parent(
                primary, first_use["selection_event_id"], first_use["candidate_event_id"]
            ),
            _is_direct_parent(
                primary, first_use["attempt_event_id"], first_use["selection_event_id"]
            ),
            _is_direct_parent(
                primary, first_use["settlement_event_id"], first_use["attempt_event_id"]
            ),
            _is_direct_parent(
                primary, first_use["fact_event_id"], first_use["settlement_event_id"]
            ),
            _is_direct_parent(
                primary,
                wrong["social_response"]["observation_event_id"],
                first_use["fact_event_id"],
            ),
        )
    )
    # @section:e13_acceptance_checks - 汇总传播、修订、对照与只写私有状态的验收条件
    checks = [
        _check(
            "generic-practice-chain-has-causal-parents",
            chain_is_linked,
            "physical marker -> observation -> interpretation -> private memory -> candidates -> selection -> attempt -> settlement -> observable signal -> another actor observation are directly linked",
            [
                source_fact_id,
                *_learning_evidence(first_learning),
                *_decision_evidence(first_use),
                wrong["social_response"]["observation_event_id"],
            ],
        ),
        _check(
            "practice-memory-is-an-ordinary-candidate-source",
            first_learning["memory_event_id"]
            in primary.journal.get(first_use["candidate_event_id"])["payload"][
                "activated_memory_event_ids"
            ]
            and len(
                primary.journal.get(first_use["candidate_event_id"])["payload"]["candidates"]
            )
            > 1
            and primary.journal.get(first_use["candidate_event_id"])["payload"][
                "unselected_alternatives_preserved"
            ]
            is True,
            f"candidate count={len(primary.journal.get(first_use['candidate_event_id'])['payload']['candidates'])}; selected mode={first_use['selected_mode']}",
            [first_learning["memory_event_id"], first_use["candidate_event_id"], first_use["selection_event_id"]],
        ),
        _check(
            "wrong-copy-is-expressed-then-revised",
            first_learning["variant"] == "altered-copy"
            and first_signal is not None
            and first_signal["payload"]["physical_form"].startswith("one-long-")
            and wrong["same_source_without_response"]["revision_applied"] is False
            and wrong["same_source_without_response"]["memory_event_id"]
            == first_learning["memory_event_id"]
            and primary.journal.get(second_learning["memory_event_id"])["kind"]
            == "practice_memory_revised"
            and second_learning["revision_applied"] is True
            and second_learning["response_assessment"]["content_changes_copy"] is True
            and second_learning["variant"] == "literal-copy"
            and revised_signal is not None
            and revised_signal["payload"]["physical_form"] == "ring-threshold-bell",
            f"first={None if first_signal is None else first_signal['payload'].get('physical_form')}; repeat-applied={wrong['same_source_without_response']['revision_applied']}; revised={None if revised_signal is None else revised_signal['payload'].get('physical_form')}",
            [
                *_learning_evidence(first_learning),
                first_use["fact_event_id"],
                wrong["same_source_without_response"]["interpretation_event_id"],
                *_learning_evidence(second_learning),
                revised_use["fact_event_id"],
            ],
        ),
        _check(
            "other-actor-can-oppose-from-visible-conflict-and-private-state",
            wrong["critic_learning"]["memory_event_id"]
            in primary.state["private"][wrong["roles"]["critic"]][
                "practice_source_heads"
            ].values()
            and wrong["social_response"]["selected_mode"] == "oppose"
            and wrong["social_response"]["status"] == "COMPLETED"
            and primary.journal.get(wrong["social_response"]["fact_event_id"])["kind"]
            == "signal_emitted"
            and primary.journal.get(
                wrong["social_response"]["interpretation_event_id"]
            )["payload"]["interpreted_signal"]["source_event_id"]
            == first_use["fact_event_id"]
            and primary.journal.get(
                wrong["social_response"]["preparation_event_id"]
            )["payload"]["profile_event_id"]
            == wrong["social_response"]["profile_event_id"]
            and primary.journal.get(wrong["social_response"]["fact_event_id"])["tick"]
            < primary.journal.get(second_learning["memory_event_id"])["tick"]
            and wrong["social_response"]["fact_event_id"]
            in primary.journal.get(second_learning["memory_event_id"])["parent_event_ids"]
            and primary.journal.get(second_learning["memory_event_id"])["payload"][
                "revision_response_event_id"
            ]
            == wrong["social_response"]["fact_event_id"],
            "p004 observed the copied practice and emitted opposition; p002 then observed that causally descended response and revised the same-source memory with the response as a direct parent",
            [
                *_learning_evidence(wrong["critic_learning"]),
                *_decision_evidence(wrong["social_response"]),
                second_learning["memory_event_id"],
            ],
        ),
        _check(
            "response-content-not-parent-topology-determines-revision",
            non_corrective_outcome["second_learning"]["revision_applied"] is False
            and non_corrective_outcome["second_learning"]["response_assessment"][
                "classification"
            ]
            == "visible-non-corrective-response"
            and non_corrective_outcome["second_learning"]["memory_event_id"]
            == non_corrective_outcome["first_learning"]["memory_event_id"]
            and non_corrective_outcome["revised_use"]["selected_mode"] == "follow"
            and non_corrective.journal.get(
                non_corrective_outcome["revised_use"]["fact_event_id"]
            )["payload"]["physical_form"].startswith("one-long-"),
            "a causally linked but content-compatible response remains a direct observed fact and does not restore the source form",
            [
                non_corrective_outcome["social_response"]["fact_event_id"],
                non_corrective_outcome["second_learning"]["interpretation_event_id"],
                non_corrective_outcome["revised_use"]["fact_event_id"],
            ],
        ),
        _check(
            "informed-and-uninformed-pair-differs-only-through-source-contact",
            correct["initial_receipt"] == no_transmission["initial_receipt"]
            and correct["roles"] == no_transmission["roles"]
            and not initial_config_differences
            and not initial_state_differences
            and not initial_physical_differences
            and not stable_profile_differences
            and not initial_journal_differences
            and not external_schedule_differences
            and [
                difference["pointer"]
                for difference in treatment_assignment_differences
            ]
            == ["/source_contact_enabled"]
            and all(contact_direct_parent_proof.values())
            and correct_candidates["payload"]["activated_memory_event_ids"]
            and not uninformed_candidates["payload"]["activated_memory_event_ids"]
            and correct["use"]["selected_mode"] == "follow"
            and no_transmission["use"]["selected_mode"] == "ask"
            and correct["use"]["profile_event_id"]
            == no_transmission["use"]["profile_event_id"]
            and not literal.state["private"][correct["roles"]["literal_actor"]][
                "stances"
            ]
            and not uninformed.state["private"][
                no_transmission["roles"]["literal_actor"]
            ]["stances"]
            and all(paired_chain_proof.values())
            and bool(paired_candidate_differences)
            and correct["final_physical_hash"] == no_transmission["final_physical_hash"],
            f"complete initial/config/physical/profile/journal and external schedule field diffs are empty; informed={correct['use']['selected_mode']}; uninformed={no_transmission['use']['selected_mode']}; all treatment decisions descend from contact={all(paired_chain_proof.values())}",
            [
                contact_boundary_id,
                contact_root_id,
                correct["learning"]["interpretation_event_id"],
                correct["learning"]["memory_event_id"],
                correct["use"]["candidate_event_id"],
            ],
        ),
        _check(
            "paired-journal-and-private-diffs-are-contact-scoped",
            not shared_journal_differences
            and post_assignment_alignment
            and bool(normalized_treatment["treatment_contact_events"])
            and bool(post_assignment_differences)
            and all(
                difference["treatment_descends_from_contact"]
                for difference in post_assignment_differences
            )
            and private_differences_contact_scoped,
            f"shared journal field diffs={len(shared_journal_differences)}; treatment-only contact events={len(normalized_treatment['treatment_contact_events'])}; post-contact differing events={len(post_assignment_differences)}; normalized private field diffs={len(normalized_private_differences)}",
            [
                contact_root_id,
                *[
                    difference["treatment_event_id"]
                    for difference in post_assignment_differences
                ],
            ],
        ),
        _check(
            "transmission-does-not-write-shared-rule-truth",
            "rules" not in primary.state
            and "consensus" not in primary.state
            and wrong["initial_physical_hash"] == wrong["final_physical_hash"],
            "learning, opposition and revision changed private/event records and emitted signals without a shared rule or consensus state",
        ),
    ]
    # @section:e13_result_packaging - 打包 E13 主分支、对照分支与配对证据
    return _experiment(
        "E13",
        "Generic practice transmission, wrong copying and revision",
        "A non-property mine-entry warning propagates only through observed traces or demonstrations into actor-local memories and ordinary candidates; absent contact, no memory candidate exists.",
        {
            "seed": primary.config["seed"],
            "practice_carrier": "object:mine-warning-mark",
            "practice_cue": "space_entry:space:mine-chamber",
            "roles_selected_by_profile_predicate": wrong["roles"],
            "matched_control": "identical seed, complete initial state and journal, physical conditions, all actor profiles and external schedule; the sole treatment assignment toggles direct source contact",
        },
        primary,
        checks,
        variants={
            "non-corrective-response": non_corrective,
            "literal-copy": literal,
            "no-transmission": uninformed,
        },
        extra_evidence={
            "wrong_copy_and_revision_chain": wrong,
            "non_corrective_response_chain": non_corrective_outcome,
            "literal_copy_chain": correct,
            "no_transmission_chain": no_transmission,
            "paired_control_proof": {
                "initial_receipts_equal": correct["initial_receipt"]
                == no_transmission["initial_receipt"],
                "complete_initial_field_differences": {
                    "config": initial_config_differences,
                    "state": initial_state_differences,
                    "physical_state": initial_physical_differences,
                    "initial_journal": initial_journal_differences,
                },
                "stable_actor_profile_field_differences": stable_profile_differences,
                "external_schedule_field_differences": external_schedule_differences,
                "treatment_assignment_field_differences": treatment_assignment_differences,
                "contact_root_event_id": contact_root_id,
                "contact_boundary_event_id": contact_boundary_id,
                "visible_source_event_id": paired_source_fact_id,
                "contact_direct_parent_proof": contact_direct_parent_proof,
                "treatment_descendant_proof": paired_chain_proof,
                "candidate_payload_json_pointer_differences": paired_candidate_differences,
                "same_profile_event_id": correct["use"]["profile_event_id"]
                == no_transmission["use"]["profile_event_id"],
                "same_decision_cue": correct["external_schedule"][1]["input"]["cue"]
                == no_transmission["external_schedule"][1]["input"]["cue"],
                "normalized_journal_diff": {
                    "normalization_schema": normalized_treatment[
                        "normalization_schema"
                    ],
                    "shared_before_assignment_field_differences": shared_journal_differences,
                    "treatment_only_contact_event_ids": normalized_treatment[
                        "treatment_contact_event_ids"
                    ],
                    "treatment_only_contact_events": normalized_treatment[
                        "treatment_contact_events"
                    ],
                    "post_assignment_event_alignment": post_assignment_alignment,
                    "post_assignment_differing_events": post_assignment_differences,
                },
                "normalized_private_field_diff": {
                    "treatment_sha256": sha256_json(
                        normalized_treatment["normalized_private_state"]
                    ),
                    "control_sha256": sha256_json(
                        normalized_control["normalized_private_state"]
                    ),
                    "allowed_actor_id": correct["roles"]["literal_actor"],
                    "allowed_field_roots": sorted(
                        allowed_private_difference_roots
                    ),
                    "all_differences_contact_scoped": private_differences_contact_scoped,
                    "field_differences": normalized_private_differences,
                },
            },
        },
        audit_actor_ids=sorted(
            {
                wrong["roles"]["learner"],
                wrong["roles"]["critic"],
                wrong["roles"]["literal_actor"],
            }
        ),
        audit_macro=False,
        audit_narrative=False,
    )


# @section:e14_dissent_exclusion_and_cooperation - E14 异议、身体排斥与协作边界实验
def _e14_config_and_roles() -> tuple[dict[str, Any], dict[str, Any]]:
    config = default_civilization_config()
    profiles = {
        f"p{index:03d}": deterministic_actor_profile(
            config["seed"], f"p{index:03d}"
        )
        for index in range(config["actor_count"])
    }
    dissenter = _unique_profile_extreme(
        profiles,
        score=lambda actor_id: (
            profiles[actor_id]["response_assertiveness_u64"]
            + profiles[actor_id]["ambiguity_tolerance_u64"],
            profiles[actor_id]["copy_precision_u64"],
            profiles[actor_id]["choice_seed_u64"],
        ),
        role="dissenter",
        maximum=True,
    )
    strategic_actor = _unique_profile_extreme(
        (actor_id for actor_id in profiles if actor_id != dissenter),
        score=lambda actor_id: (
            profiles[actor_id]["effort_sensitivity_u64"],
            profiles[actor_id]["threshold_caution_u64"],
            profiles[actor_id]["choice_seed_u64"],
        ),
        role="strategic actor",
        maximum=True,
    )
    supporter = _unique_profile_extreme(
        (
            actor_id
            for actor_id in profiles
            if actor_id not in {dissenter, strategic_actor}
        ),
        score=lambda actor_id: (
            profiles[actor_id]["copy_precision_u64"],
            -profiles[actor_id]["response_assertiveness_u64"],
            profiles[actor_id]["choice_seed_u64"],
        ),
        role="supporter",
        maximum=True,
    )
    entrant = _unique_profile_extreme(
        (
            actor_id
            for actor_id in profiles
            if actor_id not in {dissenter, strategic_actor, supporter}
        ),
        score=lambda actor_id: (
            profiles[actor_id]["response_assertiveness_u64"]
            + profiles[actor_id]["ambiguity_tolerance_u64"],
            profiles[actor_id]["threshold_caution_u64"],
            -profiles[actor_id]["copy_precision_u64"],
            profiles[actor_id]["choice_seed_u64"],
        ),
        role="entrant",
        maximum=False,
    )
    roles = {
        "supporter": supporter,
        "dissenter": dissenter,
        "strategic_actor": strategic_actor,
        "entrant": entrant,
        "profiles": {
            actor_id: deepcopy(profiles[actor_id])
            for actor_id in (
                supporter,
                dissenter,
                strategic_actor,
                entrant,
            )
        },
        "selection_predicates": {
            "dissenter": "maximum response_assertiveness plus ambiguity_tolerance",
            "strategic_actor": "maximum effort_sensitivity among remaining actors",
            "supporter": "maximum copy_precision then minimum response_assertiveness",
            "entrant": "minimum response_assertiveness plus ambiguity_tolerance among remaining actors",
        },
    }
    return _mine_config(supporter, dissenter, strategic_actor, entrant), roles


def _run_signal_interaction_loop(
    runtime: Any,
    *,
    initial_signal_event_id: str,
    target_space_id: str,
    rounds: int,
) -> list[dict[str, Any]]:
    """Offer repeated response opportunities; actors choose each operation."""

    current_signal_event_id = initial_signal_event_id
    loop: list[dict[str, Any]] = []
    for round_index in range(1, rounds + 1):
        current_signal = runtime.engine.journal.get(current_signal_event_id)
        responder_actor_id = current_signal["payload"].get("recipient_actor_id")
        if not isinstance(responder_actor_id, str):
            break
        decision = runtime.decide(
            responder_actor_id,
            {
                "kind": "signal_response",
                "target_id": target_space_id,
                "signal_event_id": current_signal_event_id,
            },
        )
        loop.append(
            {
                "round_u64": round_index,
                "responder_actor_id": responder_actor_id,
                "input_signal_event_id": current_signal_event_id,
                "decision": decision,
            }
        )
        if not isinstance(decision["fact_event_id"], str):
            break
        emitted = runtime.engine.journal.get(decision["fact_event_id"])
        if emitted["kind"] != "signal_emitted":
            break
        current_signal_event_id = emitted["event_id"]
    return loop


def _run_e14(*, physical_exclusion: bool) -> tuple[EcosystemEngine, dict[str, Any]]:
    config, roles = _e14_config_and_roles()
    supporter = roles["supporter"]
    dissenter = roles["dissenter"]
    strategic_actor = roles["strategic_actor"]
    entrant = roles["entrant"]
    engine = EcosystemEngine.create(config)
    runtime = engine.civilization
    assert runtime is not None
    result: dict[str, Any] = {
        "roles": roles,
        "initial_receipt": _initial_comparison_receipt(
            engine,
            {
                "learner": supporter,
                "critic": dissenter,
                "literal_actor": strategic_actor,
            },
        ),
        "initial_physical_hash": _physical_hash(engine),
    }
    result["learning"] = {
        actor_id: runtime.observe_practice_source(
            actor_id, source_object_id="object:mine-warning-mark"
        )
        for actor_id in (supporter, dissenter, strategic_actor)
    }
    result["support"] = runtime.decide(
        supporter,
        {
            "kind": "space_entry",
            "target_id": "space:mine-chamber",
            "target_actor_id": entrant,
        },
    )
    result["opposition"] = runtime.decide(
        dissenter,
        {
            "kind": "space_entry",
            "target_id": "space:mine-chamber",
            "target_actor_id": entrant,
        },
    )
    if physical_exclusion:
        result["response"] = runtime.decide(
            dissenter,
            {
                "kind": "signal_response",
                "target_id": "space:mine-chamber",
                "signal_event_id": result["support"]["fact_event_id"],
            },
        )
        expected_response = {"physical_response": "body_block"}
    else:
        result["response"] = runtime.decide(
            dissenter,
            {
                "kind": "expression",
                "target_id": "space:mine-chamber",
                "operation_domain": "concrete_response",
                "physical_form": "closed-palm-and-still-body",
                "target_actor_id": entrant,
                "trace_tokens": [
                    f"response-to|{result['support']['fact_event_id']}",
                    "gesture|closed-palm",
                    "motion|hold-position-near-threshold",
                ],
                "signal_event_id": result["support"]["fact_event_id"],
            },
        )
        expected_response = {"physical_response": "spoken_refusal"}
    result["expectation"] = runtime.record_response_expectation(
        strategic_actor,
        target={"kind": "space", "id": "space:mine-chamber"},
        expected_response=expected_response,
        evidence_event_ids=[result["response"]["fact_event_id"]],
        certainty_u64=6,
    )
    result["strategic_choice"] = runtime.decide(
        strategic_actor,
        {
            "kind": "space_entry",
            "target_id": "space:mine-chamber",
            "target_actor_id": entrant,
        },
    )
    result["interaction_loop"] = _run_signal_interaction_loop(
        runtime,
        initial_signal_event_id=result["support"]["fact_event_id"],
        target_space_id="space:mine-chamber",
        rounds=3,
    )
    result["entrant_first"] = runtime.decide(
        entrant, {"kind": "space_entry", "target_id": "space:mine-chamber"}
    )
    if physical_exclusion:
        result["release_request"] = runtime.decide(
            entrant,
            {
                "kind": "expression",
                "target_id": "space:mine-chamber",
                "physical_form": "two-soft-knocks-and-rising-voice",
                "target_actor_id": dissenter,
                "trace_tokens": [
                    "gesture|two-soft-knocks",
                    "spoken|may-I-cross-this-threshold",
                ],
            },
        )
        result["release_response"] = runtime.decide(
            dissenter,
            {
                "kind": "signal_response",
                "target_id": "space:mine-chamber",
                "signal_event_id": result["release_request"]["fact_event_id"],
            },
        )
        result["entrant_after_release"] = runtime.decide(
            entrant, {"kind": "space_entry", "target_id": "space:mine-chamber"}
        )
        result["entrant_exit"] = runtime.decide(
            entrant, {"kind": "space_exit", "target_id": "space:mine-chamber"}
        )
    else:
        result["release_request"] = None
        result["release_response"] = None
        result["entrant_after_release"] = None
        result["entrant_exit"] = None
    result["recognition"] = recognize_civilization_patterns(
        engine.journal,
        engine.reducer,
    )
    result["final_physical_hash"] = _physical_hash(engine)
    return engine, result


def _contains_forbidden_social_score(value: Any) -> bool:
    forbidden = {
        "gratitude",
        "debt",
        "morality",
        "relationship_score",
        "social_score",
    }
    if isinstance(value, Mapping):
        return any(
            str(key).lower() in forbidden or _contains_forbidden_social_score(child)
            for key, child in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(_contains_forbidden_social_score(child) for child in value)
    return False


def experiment_e14() -> Experiment:
    # @section:e14_treatment_and_control_runs - 运行身体排斥处理组与纯信号对照组
    primary, outcome = _run_e14(physical_exclusion=True)
    signal_only, control = _run_e14(physical_exclusion=False)
    roles = outcome["roles"]
    supporter = roles["supporter"]
    dissenter = roles["dissenter"]
    strategic_actor = roles["strategic_actor"]
    entrant = roles["entrant"]
    response_event = _event(primary, outcome["response"]["fact_event_id"])
    release_event = _event(
        primary, outcome["release_response"]["fact_event_id"]
    )
    # @section:e14_recognition_certificate - 提取稳定协作边界的只读识别证书
    stable_summary = outcome["recognition"]["category_summaries"][
        "stable_cooperation_boundary"
    ]
    stable_conclusions = outcome["recognition"]["categories"][
        "stable_cooperation_boundary"
    ]
    stable_certificate = next(
        (
            item
            for item in stable_conclusions
            if item["status"] == "RECOGNIZED"
        ),
        None,
    )
    # @section:e14_interaction_chain - 核验往返信号中的观察、选择与结算链
    interaction_decisions = [
        item["decision"] for item in outcome["interaction_loop"]
    ]
    interaction_chain_complete = (
        len(interaction_decisions) == 3
        and all(
            decision["status"] == "COMPLETED"
            and primary.journal.get(decision["fact_event_id"])["kind"]
            == "signal_emitted"
            and item["input_signal_event_id"]
            in primary.journal.get(decision["observation_event_id"])[
                "parent_event_ids"
            ]
            and len(
                primary.journal.get(decision["candidate_event_id"])["payload"][
                    "candidates"
                ]
            )
            > 1
            for item, decision in zip(
                outcome["interaction_loop"], interaction_decisions
            )
        )
    )
    # @section:e14_acceptance_checks - 汇总支持、异议、排斥、释放与协作验收条件
    checks = [
        _check(
            "support-dissent-and-strategic-branches-use-explicit-private-bases",
            outcome["support"]["selected_mode"] == "follow"
            and outcome["opposition"]["selected_mode"] == "oppose"
            and primary.journal.get(outcome["support"]["preparation_event_id"])[
                "payload"
            ]["profile_event_id"]
            == outcome["support"]["profile_event_id"]
            and primary.journal.get(
                outcome["opposition"]["preparation_event_id"]
            )["payload"]["profile_event_id"]
            == outcome["opposition"]["profile_event_id"]
            and primary.journal.get(outcome["support"]["fact_event_id"])["payload"][
                "physical_form"
            ]
            != primary.journal.get(outcome["opposition"]["fact_event_id"])["payload"][
                "physical_form"
            ],
            f"supporter={supporter}/{outcome['support']['selected_mode']}; dissenter={dissenter}/{outcome['opposition']['selected_mode']}; roles came from recorded neutral feature predicates",
            [
                outcome["support"]["profile_event_id"],
                outcome["support"]["preparation_event_id"],
                outcome["support"]["fact_event_id"],
                outcome["opposition"]["profile_event_id"],
                outcome["opposition"]["preparation_event_id"],
                outcome["opposition"]["fact_event_id"],
            ],
        ),
        _check(
            "strategic-compliance-uses-private-response-expectation",
            outcome["expectation"]["expectation_event_id"]
            in primary.state["private"][strategic_actor][
                "expectation_heads"
            ].values()
            and outcome["strategic_choice"]["selected_mode"] == "follow"
            and primary.journal.get(outcome["strategic_choice"]["preparation_event_id"])[
                "payload"
            ]["expectation_event_id"]
            == outcome["expectation"]["expectation_event_id"]
            and control["strategic_choice"]["selected_mode"] == "violate",
            f"costly-response branch={outcome['strategic_choice']['selected_mode']}; signal-only branch={control['strategic_choice']['selected_mode']}",
            [outcome["expectation"]["expectation_event_id"], outcome["strategic_choice"]["preparation_event_id"], outcome["strategic_choice"]["selection_event_id"]],
        ),
        _check(
            "exclusion-is-produced-by-a-concrete-body",
            response_event is not None
            and response_event["kind"] == "body_block_changed"
            and response_event["actor_id"] == dissenter
            and response_event["payload"]["after_blocker_actor_id"]
            == dissenter
            and outcome["entrant_first"]["status"] == "REJECTED"
            and outcome["entrant_first"]["reason"] == "portal-body-blocked",
            f"blocker={None if response_event is None else response_event['payload'].get('after_blocker_actor_id')}; entrant={entrant}; settlement={outcome['entrant_first']['status']}/{outcome['entrant_first']['reason']}",
            [
                outcome["response"]["fact_event_id"],
                outcome["entrant_first"]["settlement_event_id"],
            ],
        ),
        _check(
            "dissenter-can-select-release-after-interpreted-request",
            outcome["release_response"]["selected_mode"] == "accommodate"
            and primary.journal.get(
                outcome["release_response"]["interpretation_event_id"]
            )["payload"]["social_reading"]
            == "threshold-crossing-query"
            and release_event is not None
            and release_event["kind"] == "body_block_changed"
            and release_event["actor_id"] == dissenter
            and release_event["payload"]["after_blocker_actor_id"] is None
            and outcome["entrant_after_release"]["status"] == "COMPLETED"
            and outcome["entrant_exit"]["status"] == "COMPLETED",
            "the blocker observed and interpreted a concrete request, selected among ordinary candidates, stepped away, and the entrant then crossed and exited",
            [
                outcome["release_request"]["fact_event_id"],
                *_decision_evidence(outcome["release_response"]),
                outcome["entrant_after_release"]["fact_event_id"],
                outcome["entrant_exit"]["fact_event_id"],
            ],
        ),
        _check(
            "generic-interaction-loop-produces-complete-bidirectional-chains",
            interaction_chain_complete
            and {
                primary.journal.get(decision["fact_event_id"])["actor_id"]
                for decision in interaction_decisions[:2]
            }
            == {supporter, entrant},
            "the experiment only repeats a signal-response opportunity; each actor observes the prior signal and independently prepares, generates candidates, selects, settles and emits the next concrete response",
            [
                event_id
                for decision in interaction_decisions
                for event_id in _decision_evidence(decision)
            ],
        ),
        _check(
            "stable-boundary-has-read-only-recognition-certificate",
            stable_summary["status"] == "RECOGNIZED"
            and stable_certificate is not None
            and stable_certificate["observed"][
                "recorded_interaction_count"
            ]
            >= 3
            and stable_certificate["observed"]["distinct_tick_count"] >= 3
            and set(
                stable_certificate["findings"]["participant_actor_ids"]
            )
            >= {supporter, entrant}
            and outcome["recognition"]["input_integrity"][
                "read_only_verified"
            ]
            is True,
            (
                f"status={stable_summary['status']}; observed="
                f"{None if stable_certificate is None else stable_certificate['observed']}"
            ),
            (
                []
                if stable_certificate is None
                else stable_certificate["evidence_event_ids"]
            ),
        ),
        _check(
            "matched-signal-only-response-does-not-exclude",
            outcome["initial_receipt"] == control["initial_receipt"]
            and outcome["entrant_first"]["status"] == "REJECTED"
            and control["entrant_first"]["status"] == "COMPLETED"
            and not signal_only.state["body_blocks"],
            f"body response={outcome['entrant_first']['status']}; signal-only response={control['entrant_first']['status']}",
        ),
        _check(
            "no-preloaded-social-score-drives-the-boundary",
            not _contains_forbidden_social_score(primary.config)
            and not _contains_forbidden_social_score(primary.state),
            "no gratitude, debt, morality, relationship-score or social-score field exists in config or state",
        ),
    ]
    # @section:e14_result_packaging - 打包 E14 处理组、对照组与识别证据
    return _experiment(
        "E14",
        "Support, dissent, strategic compliance, exclusion and dissenting cooperation",
        "Actors with event-citable private features and histories can support, oppose or strategically follow the same observed practice; bodies produce exclusion, while a read-only recognizer may certify only a repeated bidirectional recorded interaction boundary.",
        {
            "seed": primary.config["seed"],
            "practice": "mine threshold warning",
            "roles_selected_by_profile_predicate": roles,
            "matched_control": "same source contact and response history with a spoken response but no body block",
            "interaction_loop": "repeat the same signal-response opportunity; do not prescribe the selected operation",
        },
        primary,
        checks,
        variants={"spoken-response-without-exclusion": signal_only},
        extra_evidence={
            "primary_chain": outcome,
            "control_chain": control,
            "stable_boundary_certificate": stable_certificate,
        },
        audit_actor_ids=sorted(
            {supporter, dissenter, strategic_actor, entrant}
        ),
        audit_macro=True,
        audit_narrative=False,
    )


# @section:e15_read_only_observation_and_diagnostics - E15 只读观察、叙事、诊断与界面证据实验
_REQUIRED_DIAGNOSTIC_CODES = (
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


_E15_BROWSER_ARTIFACT_PATH = (
    Path(__file__).resolve().parents[2]
    / "mcsk_game_ui"
    / "archive"
    / "observer_v1"
    / "browser_receipts"
    / "E15.json"
)


def _load_e15_browser_artifact() -> dict[str, Any] | None:
    """Load the externally produced browser receipt; never infer it from source.

    Missing or malformed files are deliberately returned as no artifact so the
    diagnostic stops at ``UI_NOT_RENDERED``.  The diagnostic module validates
    the exact schema, ledger/narrative bindings, hashes, viewports, visible
    sentences, buttons and click drilldowns.
    """

    if not _E15_BROWSER_ARTIFACT_PATH.is_file():
        return None
    try:
        value = json.loads(_E15_BROWSER_ARTIFACT_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _e15_browser_narrative(
    engine: EcosystemEngine, evidence_event_id: str
) -> dict[str, Any]:
    """Return the single grounded E15 sentence exercised by both viewports.

    The Web reader intentionally keeps the first and most recent sentences in
    a long story.  Selecting the latest sentence that cites the designated
    practice-use fact makes the claim visible without adding a test-only route.
    The selected claim is also required to cite the declared practice-use fact, keeping the
    narrative stage connected to the recognized transmission conclusion.  The
    returned value is still the native narrative artifact and is revalidated
    byte-for-byte against the ledger.
    """

    complete = world_story(engine.journal, max_claims=200)
    selected = next(
        sentence
        for sentence in reversed(complete["sentences"])
        if evidence_event_id in sentence["evidence_event_ids"]
    )
    return world_story(
        engine.journal,
        as_of=complete["as_of_tick"],
        claims=[selected],
    )


def _e15_config_and_roles() -> tuple[dict[str, Any], dict[str, Any]]:
    """Build E15 from explicit physical custody and seeded actor profiles."""

    config = default_civilization_config()
    profiles = {
        actor_id: deterministic_actor_profile(config["seed"], actor_id)
        for actor_id in config["civilization"]["actor_locations"]
    }
    chest = next(
        item
        for item in config["civilization"]["objects"]
        if item["object_id"] == "object:cedar-chest"
    )
    custodian = chest.get("custodian_actor_id")
    if not isinstance(custodian, str) or custodian not in profiles:
        raise AssertionError("the cedar chest must have an explicit actor custodian")

    critic = _unique_profile_extreme(
        (actor_id for actor_id in profiles if actor_id != custodian),
        score=lambda actor_id: (
            profiles[actor_id]["response_assertiveness_u64"]
            + profiles[actor_id]["ambiguity_tolerance_u64"],
            profiles[actor_id]["copy_precision_u64"],
            profiles[actor_id]["choice_seed_u64"],
        ),
        role="critic",
        maximum=True,
    )
    visitor = _unique_profile_extreme(
        (
            actor_id
            for actor_id in profiles
            if actor_id not in {custodian, critic}
        ),
        score=lambda actor_id: (
            profiles[actor_id]["copy_precision_u64"],
            -profiles[actor_id]["response_assertiveness_u64"],
            profiles[actor_id]["ambiguity_tolerance_u64"],
            profiles[actor_id]["choice_seed_u64"],
        ),
        role="visitor",
        maximum=True,
    )
    learner = _unique_profile_extreme(
        (
            actor_id
            for actor_id in profiles
            if actor_id not in {custodian, critic, visitor}
        ),
        score=lambda actor_id: (
            profiles[actor_id]["copy_precision_u64"],
            -profiles[actor_id]["effort_sensitivity_u64"],
            profiles[actor_id]["threshold_caution_u64"],
            profiles[actor_id]["choice_seed_u64"],
        ),
        role="practice learner",
        maximum=False,
    )
    ignored_actor = _unique_profile_extreme(
        (
            actor_id
            for actor_id in profiles
            if actor_id not in {custodian, critic, visitor, learner}
        ),
        score=lambda actor_id: (
            profiles[actor_id]["effort_sensitivity_u64"],
            -profiles[actor_id]["response_assertiveness_u64"],
            profiles[actor_id]["copy_precision_u64"],
            profiles[actor_id]["choice_seed_u64"],
        ),
        role="unanswered practice actor",
        maximum=True,
    )

    config["civilization"]["actor_spaces"].pop(critic, None)
    config["civilization"]["actor_locations"][critic] = "settlement"
    config["civilization"]["actor_spaces"][critic] = "space:cedar-house"
    config["civilization"]["actor_spaces"].pop(learner, None)
    config["civilization"]["actor_locations"][learner] = "mine"

    selected = (custodian, visitor, critic, learner, ignored_actor)
    roles = {
        "custodian": custodian,
        "visitor": visitor,
        "critic": critic,
        "learner": learner,
        "ignored_actor": ignored_actor,
        "profiles": {
            actor_id: deepcopy(profiles[actor_id]) for actor_id in selected
        },
        "selection_predicates": {
            "custodian": "initial physical custodian of the cedar chest",
            "critic": "maximum response_assertiveness plus ambiguity_tolerance among remaining actors",
            "visitor": "maximum copy_precision then minimum response_assertiveness among remaining actors",
            "learner": "minimum copy_precision then maximum effort_sensitivity among remaining actors",
            "ignored_actor": "maximum effort_sensitivity among remaining actors",
        },
    }
    return config, roles


def _run_e15_world() -> tuple[EcosystemEngine, dict[str, Any]]:
    config, roles = _e15_config_and_roles()
    custodian = roles["custodian"]
    visitor = roles["visitor"]
    critic = roles["critic"]
    learner = roles["learner"]
    ignored_actor = roles["ignored_actor"]
    engine = EcosystemEngine.create(config)
    runtime = engine.civilization
    assert runtime is not None
    result: dict[str, Any] = {"roles": roles}
    result["unlock"] = runtime.decide(
        custodian, {"kind": "object_unlock", "target_id": "object:cedar-chest"}
    )
    result["open"] = runtime.decide(
        custodian, {"kind": "container_access", "target_id": "object:cedar-chest"}
    )
    result["p007_claim"] = runtime.form_claim(
        custodian,
        target={"kind": "object", "id": "object:stored-lantern"},
        assertion={"control": "exclusive-use", "basis": "stored-and-maintained"},
    )
    result["p003_entry"] = runtime.decide(
        visitor, {"kind": "space_entry", "target_id": "space:cedar-house"}
    )
    result["p003_claim"] = runtime.form_claim(
        visitor,
        target={"kind": "object", "id": "object:stored-lantern"},
        assertion={"control": "shared-use", "basis": "found-unheld"},
    )
    result["take"] = runtime.decide(
        visitor, {"kind": "object_access", "target_id": "object:stored-lantern"}
    )
    result["place"] = runtime.decide(
        visitor,
        {
            "kind": "object_return",
            "target_id": "object:stored-lantern",
            "destination": {"kind": "inside_space", "id": "space:cedar-house"},
        },
    )
    result["body_response"] = runtime.decide(
        critic,
        {
            "kind": "object_response",
            "target_id": "object:stored-lantern",
            "observed_event_ids": [result["take"]["fact_event_id"]],
        },
    )
    result["expectation"] = runtime.record_response_expectation(
        visitor,
        target={"kind": "object", "id": "object:stored-lantern"},
        expected_response={"physical_response": "body_block"},
        evidence_event_ids=[result["body_response"]["fact_event_id"]],
    )
    result["blocked_attempt"] = runtime.decide(
        visitor, {"kind": "object_access", "target_id": "object:stored-lantern"}
    )
    result["body_unblock"] = runtime.decide(
        critic, {"kind": "body_unblock", "target_id": "object:stored-lantern"}
    )
    result["p004_exit"] = runtime.decide(
        critic, {"kind": "space_exit", "target_id": "space:cedar-house"}
    )
    result["p004_to_mine"] = runtime.decide(
        critic, {"kind": "travel", "target_id": "mine"}
    )
    result["practice_actor_id"] = learner
    result["practice_learning"] = runtime.observe_practice_source(
        learner, source_object_id="object:mine-warning-mark"
    )
    result["practice_use"] = runtime.decide(
        learner,
        {"kind": "space_entry", "target_id": "space:mine-chamber"},
    )
    result["practice_critic_learning"] = runtime.observe_practice_source(
        critic, source_object_id="object:mine-warning-mark"
    )
    result["practice_response"] = runtime.decide(
        critic,
        {
            "kind": "signal_response",
            "target_id": "space:mine-chamber",
            "signal_event_id": result["practice_use"]["fact_event_id"],
        },
    )
    result["practice_revision"] = runtime.observe_practice_source(
        learner,
        source_object_id="object:mine-warning-mark",
        response_event_id=result["practice_response"]["fact_event_id"],
    )
    result["practice_revised_use"] = runtime.decide(
        learner,
        {"kind": "space_entry", "target_id": "space:mine-chamber"},
    )
    result["practice_second_response"] = runtime.decide(
        critic,
        {
            "kind": "signal_response",
            "target_id": "space:mine-chamber",
            "signal_event_id": result["practice_revised_use"]["fact_event_id"],
        },
    )
    result["p002_to_mine"] = runtime.decide(
        ignored_actor, {"kind": "travel", "target_id": "mine"}
    )
    result["ignored_learning"] = runtime.observe_practice_source(
        ignored_actor, source_object_id="object:mine-warning-mark"
    )
    result["ignored_use"] = runtime.decide(
        ignored_actor, {"kind": "space_entry", "target_id": "space:mine-chamber"}
    )
    result["p007_exit"] = runtime.decide(
        custodian, {"kind": "space_exit", "target_id": "space:cedar-house"}
    )
    result["p007_to_mine"] = runtime.decide(
        custodian, {"kind": "travel", "target_id": "mine"}
    )
    result["unanswered_learning"] = runtime.observe_practice_source(
        custodian, source_object_id="object:mine-warning-mark"
    )
    result["unanswered_use"] = runtime.decide(
        custodian, {"kind": "space_entry", "target_id": "space:mine-chamber"}
    )
    # Complete the same ledger with the remaining read-only-recognition inputs.
    # The profile-selected critic learns the same practice but retains an
    # opposing private interpretation; the visitor then encounters two
    # independently settled body-block denials.  A single neutral physical cue
    # opens repeated response opportunities.  Each later responder is obtained
    # from the preceding signal and chooses through the normal private chain;
    # no script enumerates participants, forms, or "support" labels per round.
    result["opposing_learning"] = runtime.observe_practice_source(
        critic, source_object_id="object:mine-warning-mark"
    )
    result["p003_house_exit"] = runtime.decide(
        visitor, {"kind": "space_exit", "target_id": "space:cedar-house"}
    )
    result["p003_to_mine"] = runtime.decide(
        visitor, {"kind": "travel", "target_id": "mine"}
    )
    result["exclusion_first"] = runtime.decide(
        visitor, {"kind": "space_entry", "target_id": "space:mine-chamber"}
    )
    result["cooperative_unblock"] = runtime.decide(
        critic, {"kind": "body_unblock", "target_id": "object:mine-gate"}
    )
    result["cooperative_entry"] = runtime.decide(
        visitor, {"kind": "space_entry", "target_id": "space:mine-chamber"}
    )
    result["cooperative_exit"] = runtime.decide(
        visitor, {"kind": "space_exit", "target_id": "space:mine-chamber"}
    )
    result["exclusion_reblock"] = runtime.decide(
        critic, {"kind": "body_block", "target_id": "object:mine-gate"}
    )
    result["exclusion_second"] = runtime.decide(
        visitor, {"kind": "space_entry", "target_id": "space:mine-chamber"}
    )
    result["cooperation_seed"] = runtime.decide(
        critic,
        {
            "kind": "expression",
            "target_id": custodian,
            "physical_form": "alternating-hand-tap",
            "target_actor_id": custodian,
            "operation_domain": "practice_expression",
            "trace_tokens": [
                "gesture|alternating-hand-tap",
                "location|mine-threshold",
            ],
        },
    )
    result["cooperation_interaction_loop"] = _run_signal_interaction_loop(
        runtime,
        initial_signal_event_id=result["cooperation_seed"]["fact_event_id"],
        target_space_id="space:mine-chamber",
        rounds=3,
    )
    return engine, result


def _collect_known_event_ids(value: Any, known_ids: set[str]) -> list[str]:
    found: set[str] = set()

    def visit(item: Any) -> None:
        if isinstance(item, Mapping):
            for key, child in item.items():
                if key == "event_id" and isinstance(child, str) and child in known_ids:
                    found.add(child)
                elif (key == "event_ids" or str(key).endswith("_event_ids")) and isinstance(
                    child, list
                ):
                    found.update(
                        event_id
                        for event_id in child
                        if isinstance(event_id, str) and event_id in known_ids
                    )
                visit(child)
        elif isinstance(item, (list, tuple)):
            for child in item:
                visit(child)

    visit(value)
    return sorted(found)


def _optional_read_only_consumer(
    engine: EcosystemEngine,
    *,
    module_name: str,
    function_name: str,
    args: tuple[Any, ...],
    kwargs: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    before_digest = engine.journal.digest()
    before_state = engine.reducer.snapshot_hash()
    try:
        module = __import__(module_name, fromlist=[function_name])
    except ModuleNotFoundError as exc:
        if exc.name == module_name:
            return {
                "available": False,
                "succeeded": False,
                "read_only": True,
                "reason": "module-not-present-at-builder-time",
            }
        return {
            "available": True,
            "succeeded": False,
            "read_only": engine.journal.digest() == before_digest
            and engine.reducer.snapshot_hash() == before_state,
            "reason": f"dependency-import-failed:{type(exc).__name__}:{exc}",
        }
    function = getattr(module, function_name, None)
    if not callable(function):
        return {
            "available": True,
            "succeeded": False,
            "read_only": engine.journal.digest() == before_digest
            and engine.reducer.snapshot_hash() == before_state,
            "reason": "callable-not-present",
        }
    try:
        output = function(*args, **dict(kwargs or {}))
        if hasattr(output, "to_dict"):
            output = output.to_dict()
        return {
            "available": True,
            "succeeded": True,
            "read_only": engine.journal.digest() == before_digest
            and engine.reducer.snapshot_hash() == before_state,
            "output": deepcopy(output),
        }
    except Exception as exc:  # surfaced as a failing optional-consumer check when installed
        return {
            "available": True,
            "succeeded": False,
            "read_only": engine.journal.digest() == before_digest
            and engine.reducer.snapshot_hash() == before_state,
            "reason": f"consumer-call-failed:{type(exc).__name__}:{exc}",
        }


def _diagnostic_inputs(outcome: Mapping[str, Any], root_event_id: str) -> list[dict[str, Any]]:
    full_chain = {
        "actor_id": outcome["practice_actor_id"],
        "world_target": {"kind": "object", "id": "object:mine-warning-mark"},
        "cue": {"kind": "space_entry", "target_id": "space:mine-chamber"},
        "source_ref": "object:mine-warning-mark",
        "pattern_category": "practice_transmission",
    }
    return [
        {
            "expectation_id": "missing-object",
            "actor_id": "p003",
            "world_target": {"kind": "object", "id": "object:not-in-world"},
            "cue": {"kind": "object_access", "target_id": "object:not-in-world"},
            "pattern_category": "contested_control_practice",
            "artifact_mode": "none",
            "expected_first_break": "NO_WORLD_OBJECT",
        },
        {
            **full_chain,
            "expectation_id": "world-object-without-seeded-affordance",
            "through_event_id": root_event_id,
            "artifact_mode": "none",
            "expected_first_break": "NO_ACCESS_AFFORDANCE",
        },
        {
            "expectation_id": "unobserved-existing-practice",
            "actor_id": "p001",
            "world_target": {"kind": "object", "id": "object:mine-warning-mark"},
            "cue": {"kind": "space_entry", "target_id": "space:mine-chamber"},
            "source_ref": "object:mine-warning-mark",
            "pattern_category": "practice_transmission",
            "artifact_mode": "none",
            "expected_first_break": "NOT_OBSERVED",
        },
        {
            **full_chain,
            "expectation_id": "observed-but-not-interpreted",
            "through_event_id": outcome["practice_learning"]["observation_event_id"],
            "artifact_mode": "none",
            "expected_first_break": "NOT_INTERPRETED",
        },
        {
            **full_chain,
            "expectation_id": "interpreted-but-not-retained",
            "through_event_id": outcome["practice_learning"]["interpretation_event_id"],
            "artifact_mode": "none",
            "expected_first_break": "NOT_RETAINED",
        },
        {
            **full_chain,
            "expectation_id": "retained-without-candidates",
            "through_event_id": outcome["practice_learning"]["memory_event_id"],
            "artifact_mode": "none",
            "expected_first_break": "NO_CANDIDATE",
        },
        {
            **full_chain,
            "expectation_id": "candidate-generated-not-selected",
            "through_event_id": outcome["practice_use"]["candidate_event_id"],
            "artifact_mode": "none",
            "expected_first_break": "NOT_SELECTED",
        },
        {
            **full_chain,
            "expectation_id": "selected-not-attempted",
            "through_event_id": outcome["practice_use"]["selection_event_id"],
            "artifact_mode": "none",
            "expected_first_break": "ATTEMPT_FAILED",
        },
        {
            "expectation_id": "completed-action-without-other-response",
            "actor_id": "p007",
            "world_target": {"kind": "object", "id": "object:mine-warning-mark"},
            "cue": {"kind": "space_entry", "target_id": "space:mine-chamber"},
            "source_ref": "object:mine-warning-mark",
            "pattern_category": "practice_transmission",
            "artifact_mode": "none",
            "expected_first_break": "NO_SOCIAL_RESPONSE",
        },
        {
            **full_chain,
            "expectation_id": "recognized-chain-with-rejected-narrative",
            "artifact_mode": "narrative-rejected",
            "expected_first_break": "NARRATIVE_REJECTED",
        },
        {
            **full_chain,
            "expectation_id": "accepted-narrative-without-rendered-links",
            "artifact_mode": "ui-not-rendered",
            "expected_first_break": "UI_NOT_RENDERED",
        },
        {
            **full_chain,
            "expectation_id": "recognizer-disabled",
            "artifact_mode": "recognizer-disabled",
            "expected_first_break": "PATTERN_NOT_RECOGNIZED",
        },
        {
            **full_chain,
            "expectation_id": "complete-evidence-chain",
            "artifact_mode": "complete",
            "expected_first_break": None,
        },
    ]


def experiment_e15() -> Experiment:
    # @section:e15_world_and_control_runs - 运行完整世界与禁用只读消费者的字节级对照
    primary, outcome = _run_e15_world()
    consumer_disabled, disabled_outcome = _run_e15_world()
    roles = outcome["roles"]
    visitor = roles["visitor"]
    custodian = roles["custodian"]
    before_digest = primary.journal.digest()
    before_state_hash = primary.reducer.snapshot_hash()

    # @section:e15_observer_and_narrative_reads - 读取观察服务、私有视图与证据约束叙事
    service = EcosystemObserverService(primary, run_id="E15-live", allow_advance=False)
    summary = service.civilization_summary(None)
    p003_view = service.person_civilization(visitor, None)
    p007_view = service.person_civilization(custodian, None)
    world = world_story(primary.journal, max_claims=200)
    p003_story = person_story(primary.journal, visitor, max_claims=100)
    validated_world = validate_story_claims(primary.journal, world["sentences"])
    validated_person = validate_story_claims(
        primary.journal, p003_story["sentences"], viewer_id=visitor
    )
    negative = negative_narrative_gate(primary.journal)

    known_ids = {event["event_id"] for event in primary.journal.events}
    summary_evidence = set(summary["drilldown_event_ids"])
    story_evidence = _collect_known_event_ids(
        {"world": world["sentences"], "person": p003_story["sentences"]}, known_ids
    )
    accepted_narrative = _e15_browser_narrative(
        primary, outcome["unanswered_use"]["fact_event_id"]
    )
    rejected_narrative = deepcopy(accepted_narrative)
    rejected_narrative["story_hash"] = "rejected-by-evidence-gate"
    rendered_ui = _load_e15_browser_artifact()
    unrendered_ui = None

    # @section:e15_diagnostic_consumers - 调用识别与首断点诊断消费者并保持只读
    diagnostic_inputs = _diagnostic_inputs(outcome, primary.journal.events[0]["event_id"])
    recognition = _optional_read_only_consumer(
        primary,
        module_name="mcsk_ecosystem.civilization_recognition",
        function_name="recognize_civilization_patterns",
        args=(primary.journal.events,),
        kwargs={"state": primary.state},
    )
    disabled_recognition = _optional_read_only_consumer(
        primary,
        module_name="mcsk_ecosystem.civilization_recognition",
        function_name="recognize_civilization_patterns",
        args=(primary.journal.events,),
        kwargs={"state": primary.state, "enabled": False},
    )
    diagnostics: list[dict[str, Any]] = []
    for expectation in diagnostic_inputs:
        artifact_mode = expectation["artifact_mode"]
        through_event_id = expectation.get("through_event_id")
        diagnostic_events = primary.journal.events
        diagnostic_kwargs: dict[str, Any] = {"state": primary.state}
        if isinstance(through_event_id, str):
            through_sequence = primary.journal.get(through_event_id)["sequence"]
            diagnostic_events = primary.journal.events[: through_sequence + 1]
            diagnostic_kwargs = {}
        if artifact_mode in {
            "narrative-rejected",
            "ui-not-rendered",
            "recognizer-disabled",
            "complete",
        }:
            diagnostic_kwargs["recognition"] = (
                disabled_recognition.get("output")
                if artifact_mode == "recognizer-disabled"
                else recognition.get("output")
            )
        if artifact_mode == "narrative-rejected":
            diagnostic_kwargs["narrative"] = rejected_narrative
            diagnostic_kwargs["ui"] = rendered_ui
        elif artifact_mode == "ui-not-rendered":
            diagnostic_kwargs["narrative"] = accepted_narrative
            diagnostic_kwargs["ui"] = unrendered_ui
        elif artifact_mode in {"recognizer-disabled", "complete"}:
            diagnostic_kwargs["narrative"] = accepted_narrative
            diagnostic_kwargs["ui"] = rendered_ui
        diagnostics.append(
            {
                "expectation_id": expectation["expectation_id"],
                "expected_first_break": expectation["expected_first_break"],
                **_optional_read_only_consumer(
                    primary,
                    module_name="mcsk_ecosystem.civilization_diagnostics",
                    function_name="diagnose_first_break",
                    args=(diagnostic_events, expectation),
                    kwargs=diagnostic_kwargs,
                ),
            }
        )

    # @section:e15_optional_consumer_checks - 根据可用消费者构造识别与诊断附加检查
    p003_claim_id = outcome["p003_claim"]["claim_event_id"]
    p007_claim_id = outcome["p007_claim"]["claim_event_id"]
    optional_checks: list[Check] = []
    if recognition["available"]:
        recognition_evidence = _collect_known_event_ids(recognition.get("output"), known_ids)
        recognition_output = recognition.get("output", {})
        category_summaries = (
            recognition_output.get("category_summaries", {})
            if isinstance(recognition_output, Mapping)
            else {}
        )
        optional_checks.append(
            _check(
                "installed-recognizer-is-read-only-and-evidence-bearing",
                recognition["succeeded"]
                and recognition["read_only"]
                and bool(recognition_evidence)
                and recognition_output.get("recognized_category_count")
                == len(CATEGORY_KEYS)
                and tuple(recognition_output.get("categories", {})) == CATEGORY_KEYS
                and all(
                    isinstance(category_summaries.get(category), Mapping)
                    and category_summaries[category].get("status") == "RECOGNIZED"
                    and category_summaries[category].get(
                        "recognized_conclusion_count", 0
                    )
                    >= 1
                    for category in CATEGORY_KEYS
                ),
                f"succeeded={recognition['succeeded']}; read_only={recognition['read_only']}; recognized={recognition_output.get('recognized_category_count')}/{len(CATEGORY_KEYS)}; cited events={len(recognition_evidence)}",
                recognition_evidence,
            )
        )
    installed_diagnostics = [item for item in diagnostics if item["available"]]
    if installed_diagnostics:
        observed_breaks = {
            item["expectation_id"]: None
            if not item["succeeded"]
            else item["output"].get("first_break_code")
            for item in installed_diagnostics
        }
        optional_checks.append(
            _check(
                "installed-diagnostics-report-the-first-evidenced-break-read-only",
                all(
                    item["succeeded"]
                    and item["read_only"]
                    and item["output"].get("first_break_code")
                    == item["expected_first_break"]
                    and item["output"].get("completion_is_not_evidence") is True
                    for item in installed_diagnostics
                ),
                f"expected/observed={[(item['expectation_id'], item['expected_first_break'], observed_breaks[item['expectation_id']]) for item in installed_diagnostics]}",
                _collect_known_event_ids(installed_diagnostics, known_ids),
            )
        )
    # @section:e15_acceptance_checks - 汇总只读性、隐私、叙事、浏览器与诊断验收条件
    checks = [
        _check(
            "civilization-observer-is-read-only-and-drillable",
            primary.journal.digest() == before_digest
            and primary.reducer.snapshot_hash() == before_state_hash
            and summary["enabled"] is True
            and summary["recognition_is_read_only"] is True
            and bool(summary_evidence)
            and summary_evidence <= known_ids,
            f"summary evidence={len(summary_evidence)}; digest unchanged={primary.journal.digest() == before_digest}; state unchanged={primary.reducer.snapshot_hash() == before_state_hash}",
            summary_evidence,
        ),
        _check(
            "subject-private-projection-does-not-leak-other-claims",
            p003_claim_id in p003_view["drilldown_event_ids"]
            and p003_claim_id not in p007_view["drilldown_event_ids"]
            and p007_claim_id in p007_view["drilldown_event_ids"]
            and p007_view["other_actor_private_versions_omitted"] is True,
            f"p003 own claim visible={p003_claim_id in p003_view['drilldown_event_ids']}; leaked to p007={p003_claim_id in p007_view['drilldown_event_ids']}",
            [p003_claim_id, p007_claim_id],
        ),
        _check(
            "natural-language-claims-remain-evidence-valid",
            validated_world == world["sentences"]
            and validated_person == p003_story["sentences"]
            and isinstance(world["text"], str)
            and isinstance(p003_story["text"], str)
            and bool(world["text"].strip())
            and bool(p003_story["text"].strip())
            and bool(world["sentences"])
            and bool(p003_story["sentences"])
            and all(sentence["event_ids"] for sentence in world["sentences"])
            and all(sentence["event_ids"] for sentence in p003_story["sentences"]),
            f"world sentences={len(world['sentences'])}; p003 sentences={len(p003_story['sentences'])}",
            _collect_known_event_ids(
                {"world": world["sentences"], "person": p003_story["sentences"]}, known_ids
            ),
        ),
        _check(
            "natural-language-hides-runtime-identifiers",
            all(
                token not in world["text"] + p003_story["text"]
                for token in (
                    "object:",
                    "space:",
                    "civilization:",
                    "physical-preconditions-met",
                    "current_physical_situation",
                    "direct_target_inspection",
                    " tick",
                )
            ),
            "primary prose uses human names for people, objects, spaces, actions and physical reasons while IDs remain in evidence fields",
            story_evidence,
        ),
        _check(
            "desktop-and-mobile-browser-receipts-bind-sentences-to-clicked-evidence",
            rendered_ui is not None
            and any(
                item["expectation_id"] == "complete-evidence-chain"
                and item["succeeded"]
                and item["read_only"]
                and item["output"].get("first_break_code") is None
                for item in installed_diagnostics
            ),
            "the independent browser artifact must pass the diagnostic's exact desktop/mobile sentence, button, click and drilldown checks; source inspection alone is rejected",
            _collect_known_event_ids(rendered_ui, known_ids),
        ),
        _check(
            "unsupported-narrative-is-rejected",
            negative["status"] == "PASS",
            negative["message"],
            _collect_known_event_ids(negative, known_ids),
        ),
        _check(
            "diagnostic-input-covers-required-first-break-vocabulary",
            tuple(BREAK_CODES) == _REQUIRED_DIAGNOSTIC_CODES
            and {
                item["expected_first_break"]
                for item in diagnostic_inputs
                if item["expected_first_break"] is not None
            }
            == set(_REQUIRED_DIAGNOSTIC_CODES)
            and all(
                item["expected_first_break"] is None
                or item["expected_first_break"] in _REQUIRED_DIAGNOSTIC_CODES
                for item in diagnostic_inputs
            ),
            f"runtime registry matches all {len(_REQUIRED_DIAGNOSTIC_CODES)} required codes; concrete diagnostic inputs={len(diagnostic_inputs)}",
            [outcome["blocked_attempt"]["settlement_event_id"]],
        ),
        _check(
            "read-only-consumers-cannot-change-runtime",
            primary.journal.canonical_bytes() == consumer_disabled.journal.canonical_bytes()
            and primary.reducer.snapshot_hash() == consumer_disabled.reducer.snapshot_hash()
            and outcome["practice_use"]["selected_signature"]
            == disabled_outcome["practice_use"]["selected_signature"],
            "enabling observer, narrative, recognizer and diagnostic reads on one run leaves event bytes, final state and actor selection identical to the untouched repeat",
        ),
        *optional_checks,
    ]
    # @section:e15_result_packaging - 打包 E15 世界证据、消费者输出与对照运行
    return _experiment(
        "E15",
        "Read-only recognition, grounded narrative, privacy and first-break inputs",
        "Civilization recognition and narrative consume settled actor/world evidence without feeding back into choices; private views omit foreign versions, unsupported prose fails closed, and diagnostics receive explicit first-break expectations.",
        {
            "seed": primary.config["seed"],
            "roles_selected_by_physical_state_and_profile_predicate": roles,
            "recognizer_consumer_enabled": recognition["available"],
            "diagnostic_consumer_enabled": any(item["available"] for item in diagnostics),
            "matched_control": "identical run with all read-only consumers disabled",
            "required_first_break_codes": list(_REQUIRED_DIAGNOSTIC_CODES),
        },
        primary,
        checks,
        variants={"read-only-consumers-disabled": consumer_disabled},
        extra_evidence={
            "world_chain": outcome,
            "disabled_consumer_chain": disabled_outcome,
            "civilization_summary": summary,
            "p003_private_view": p003_view,
            "p007_private_view": p007_view,
            "world_story": world,
            "p003_story": p003_story,
            "negative_narrative_gate": negative,
            "recognition": recognition,
            "disabled_recognition": disabled_recognition,
            "accepted_narrative_artifact": accepted_narrative,
            "rendered_ui_artifact": rendered_ui,
            "diagnostic_inputs": diagnostic_inputs,
            "diagnostics": diagnostics,
        },
        audit_actor_ids=sorted(
            {
                roles["ignored_actor"],
                roles["visitor"],
                roles["critic"],
                roles["learner"],
                roles["custodian"],
            }
        ),
        audit_macro=True,
        audit_narrative=True,
    )


# @section:experiment_registry - 文明实验编号到可执行实验构造器的注册表
CIVILIZATION_EXPERIMENTS: dict[str, Callable[[], Experiment]] = {
    "E10": experiment_e10,
    "E11": experiment_e11,
    "E12": experiment_e12,
    "E13": experiment_e13,
    "E14": experiment_e14,
    "E15": experiment_e15,
}


__all__ = [
    "CIVILIZATION_EXPERIMENT_VERSION",
    "CIVILIZATION_EXPERIMENTS",
    "experiment_e10",
    "experiment_e11",
    "experiment_e12",
    "experiment_e13",
    "experiment_e14",
    "experiment_e15",
]
