from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.civilization import deterministic_actor_profile
from mcsk_ecosystem.civilization_recognition import (
    CATEGORY_KEYS,
    recognize_civilization_patterns,
)
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation, ReplayViolation
from mcsk_ecosystem.journal import EventJournal
from mcsk_ecosystem.model import default_civilization_config


def _mine_engine(*actor_ids: str) -> EcosystemEngine:
    config = default_civilization_config()
    for actor_id in actor_ids:
        config["civilization"]["actor_spaces"].pop(actor_id, None)
        config["civilization"]["actor_locations"][actor_id] = "mine"
    return EcosystemEngine.create(config)


def _profile_selected_dissent_engine() -> tuple[EcosystemEngine, dict[str, object]]:
    config = default_civilization_config()
    profiles = {
        f"p{index:03d}": deterministic_actor_profile(
            config["seed"], f"p{index:03d}"
        )
        for index in range(config["actor_count"])
    }
    opposers = [
        actor_id
        for actor_id, profile in profiles.items()
        if profile["response_assertiveness_u64"] >= 7
        and profile["ambiguity_tolerance_u64"] >= 7
    ]
    if not opposers:
        raise AssertionError("fixture seed has no profile-supported opposition branch")
    dissenter = max(
        opposers,
        key=lambda actor_id: (
            profiles[actor_id]["response_assertiveness_u64"]
            + profiles[actor_id]["ambiguity_tolerance_u64"],
            actor_id,
        ),
    )
    supporters = sorted(
        (
            actor_id
            for actor_id, profile in profiles.items()
            if actor_id != dissenter
            and not (
                profile["response_assertiveness_u64"] >= 7
                and profile["ambiguity_tolerance_u64"] >= 7
            )
        ),
        key=lambda actor_id: (
            -profiles[actor_id]["copy_precision_u64"],
            profiles[actor_id]["response_assertiveness_u64"],
            actor_id,
        ),
    )[:2]
    if len(supporters) != 2:
        raise AssertionError("fixture seed has fewer than two non-opposition profiles")
    for actor_id in (*supporters, dissenter):
        config["civilization"]["actor_spaces"].pop(actor_id, None)
        config["civilization"]["actor_locations"][actor_id] = "mine"
    return EcosystemEngine.create(config), {
        "dissenter": dissenter,
        "supporters": supporters,
        "profiles": {
            actor_id: deepcopy(profiles[actor_id])
            for actor_id in (*supporters, dissenter)
        },
    }


def _record_bidirectional_signal_chain(
    engine: EcosystemEngine,
    actor_a: str,
    actor_b: str,
    *,
    break_observation_at_index: int | None = None,
) -> list[dict[str, object]]:
    runtime = engine.civilization
    assert runtime is not None
    previous_signal_id: str | None = None
    decisions: list[dict[str, object]] = []
    for index, (sender, recipient) in enumerate(
        ((actor_a, actor_b), (actor_b, actor_a), (actor_a, actor_b), (actor_b, actor_a))
    ):
        cue: dict[str, object] = {
            "kind": "expression",
            "target_id": recipient,
            "physical_form": f"plain-work-gesture-{index + 1}",
            "target_actor_id": recipient,
            "operation_domain": "support",
        }
        if previous_signal_id is not None and index != break_observation_at_index:
            cue["signal_event_id"] = previous_signal_id
        decision = runtime.decide(sender, cue)
        decisions.append(decision)
        previous_signal_id = str(decision["fact_event_id"])
    return decisions


class CivilizationRecognitionTests(unittest.TestCase):
    def test_five_categories_are_evidence_bounded_and_read_only_under_disable_and_rename(self) -> None:
        engine, roles = _profile_selected_dissent_engine()
        runtime = engine.civilization
        assert runtime is not None
        dissenter = str(roles["dissenter"])
        supporter_a, supporter_b = [
            str(actor_id) for actor_id in roles["supporters"]
        ]

        for actor_id in (supporter_a, dissenter, supporter_b):
            runtime.observe_practice_source(
                actor_id, source_object_id="object:mine-warning-mark"
            )
        first_support = runtime.decide(
            supporter_a,
            {"kind": "space_entry", "target_id": "space:mine-chamber"},
        )
        opposition = runtime.decide(
            dissenter,
            {
                "kind": "signal_response",
                "target_id": "space:mine-chamber",
                "signal_event_id": first_support["fact_event_id"],
            },
        )
        second_support = runtime.decide(
            supporter_b,
            {"kind": "space_entry", "target_id": "space:mine-chamber"},
        )
        _record_bidirectional_signal_chain(
            engine, supporter_a, supporter_b
        )

        before_bytes = engine.journal.canonical_bytes()
        before_state = sha256_json(engine.state)
        before_selections = [
            deepcopy(event["payload"])
            for event in engine.journal.events
            if event["kind"] == "candidate_selected"
        ]

        enabled = recognize_civilization_patterns(engine.journal, engine.reducer)
        disabled = recognize_civilization_patterns(engine.journal, engine.reducer, enabled=False)
        renamed = recognize_civilization_patterns(
            engine.journal,
            engine.reducer,
            label_overrides={"practice_transmission": "Renamed display label only"},
        )
        relabelled_boundary = recognize_civilization_patterns(
            engine.journal,
            engine.reducer,
            label_overrides={
                "stable_cooperation_boundary": "Script claims a stable organization"
            },
        )

        self.assertEqual(tuple(enabled["categories"]), CATEGORY_KEYS)
        self.assertEqual(enabled["authorization_effect"], "none")
        self.assertEqual(
            enabled["category_summaries"]["practice_transmission"]["status"],
            "RECOGNIZED",
        )
        self.assertEqual(
            enabled["category_summaries"]["dissent_distribution"]["status"],
            "RECOGNIZED",
        )
        self.assertEqual(
            enabled["category_summaries"]["stable_cooperation_boundary"]["status"],
            "RECOGNIZED",
        )
        self.assertEqual(first_support["selected_mode"], "follow")
        self.assertEqual(second_support["selected_mode"], "follow")
        self.assertEqual(opposition["selected_mode"], "oppose")
        for decision in (first_support, opposition, second_support):
            preparation = engine.journal.get(str(decision["preparation_event_id"]))
            profile = engine.journal.get(str(decision["profile_event_id"]))
            self.assertEqual(profile["kind"], "actor_profile_seeded")
            self.assertEqual(profile["owner_actor_id"], preparation["actor_id"])
            self.assertIn(profile["event_id"], preparation["parent_event_ids"])
            self.assertEqual(
                preparation["payload"]["profile_event_id"], profile["event_id"]
            )
        self.assertFalse(
            any(event["kind"] == "stance_recorded" for event in engine.journal.events)
        )
        stable = next(
            item
            for item in enabled["categories"]["stable_cooperation_boundary"]
            if item["status"] == "RECOGNIZED"
        )
        stable_evidence = {
            event_id: engine.journal.get(event_id)
            for event_id in stable["evidence_event_ids"]
        }
        for event_id, event in stable_evidence.items():
            if event["kind"] != "signal_emitted":
                continue
            signal_id = event["payload"]["signal_id"]
            recipient = event["payload"]["recipient_actor_id"]
            self.assertTrue(
                any(
                    evidence["kind"] == "signal_arrived"
                    and evidence["payload"].get("signal_id") == signal_id
                    and evidence["payload"].get("recipient_actor_id") == recipient
                    for evidence in stable_evidence.values()
                )
                or any(
                    evidence["kind"] == "observation_recorded"
                    and evidence["owner_actor_id"] == recipient
                    and event_id in evidence["payload"].get("observed_event_ids", [])
                    for evidence in stable_evidence.values()
                )
            )
        self.assertTrue(
            all(
                item["input_integrity"]["read_only_verified"]
                for item in (enabled, disabled, renamed, relabelled_boundary)
            )
        )
        self.assertTrue(
            all(
                conclusion["status"] == "INCONCLUSIVE"
                for conclusions in disabled["categories"].values()
                for conclusion in conclusions
            )
        )
        self.assertEqual(
            renamed["categories"]["practice_transmission"][0]["label"],
            "Renamed display label only",
        )
        self.assertEqual(
            relabelled_boundary["category_summaries"]["stable_cooperation_boundary"],
            enabled["category_summaries"]["stable_cooperation_boundary"],
        )
        relabelled_stable = next(
            item
            for item in relabelled_boundary["categories"][
                "stable_cooperation_boundary"
            ]
            if item["status"] == "RECOGNIZED"
        )
        self.assertEqual(
            {
                key: value
                for key, value in relabelled_stable.items()
                if key != "label"
            },
            {key: value for key, value in stable.items() if key != "label"},
        )
        known_event_ids = {event["event_id"] for event in engine.journal.events}
        for conclusions in enabled["categories"].values():
            for conclusion in conclusions:
                self.assertTrue(conclusion["non_authorizing"])
                self.assertIsInstance(conclusion["threshold"], dict)
                self.assertTrue(set(conclusion["evidence_event_ids"]).issubset(known_event_ids))
                if conclusion["status"] == "INCONCLUSIVE":
                    self.assertTrue(conclusion["inconclusive_reason"])

        self.assertEqual(engine.journal.canonical_bytes(), before_bytes)
        self.assertEqual(sha256_json(engine.state), before_state)
        self.assertEqual(
            [event["payload"] for event in engine.journal.events if event["kind"] == "candidate_selected"],
            before_selections,
        )

    def test_remote_one_way_unreceived_signals_do_not_create_a_cooperation_boundary(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None
        for index in range(3):
            runtime.decide(
                "p000",
                {
                    "kind": "expression",
                    "target_id": "p001",
                    "physical_form": f"script-says-stable-cooperation-{index}",
                    "target_actor_id": "p001",
                    "operation_domain": "support",
                },
            )
        result = recognize_civilization_patterns(
            engine.journal,
            engine.state,
            label_overrides={
                "stable_cooperation_boundary": "Stable because the script says so"
            },
        )
        self.assertEqual(
            result["category_summaries"]["stable_cooperation_boundary"]["status"],
            "INCONCLUSIVE",
        )
        self.assertEqual(
            result["categories"]["stable_cooperation_boundary"][0]["observed"][
                "recorded_interaction_count"
            ],
            0,
        )

    def test_cooperation_requires_observed_links_and_ignores_unrelated_history(self) -> None:
        complete = _mine_engine("p003", "p007")
        _record_bidirectional_signal_chain(complete, "p003", "p007")
        complete_result = recognize_civilization_patterns(
            complete.journal, complete.reducer
        )
        certificate = next(
            item
            for item in complete_result["categories"][
                "stable_cooperation_boundary"
            ]
            if item["status"] == "RECOGNIZED"
        )

        broken = _mine_engine("p003", "p007")
        _record_bidirectional_signal_chain(
            broken,
            "p003",
            "p007",
            break_observation_at_index=2,
        )
        broken_result = recognize_civilization_patterns(
            broken.journal, broken.reducer
        )
        self.assertEqual(
            broken_result["category_summaries"]["stable_cooperation_boundary"][
                "status"
            ],
            "INCONCLUSIVE",
        )
        self.assertLess(
            broken_result["categories"]["stable_cooperation_boundary"][0][
                "observed"
            ]["recorded_interaction_count"],
            3,
        )

        runtime = complete.civilization
        assert runtime is not None
        runtime.decide("p000", {"kind": "remain", "target_id": "p000"})
        before_bytes = complete.journal.canonical_bytes()
        before_state = sha256_json(complete.state)
        extended_result = recognize_civilization_patterns(
            complete.journal, complete.reducer
        )
        extended_certificate = next(
            item
            for item in extended_result["categories"][
                "stable_cooperation_boundary"
            ]
            if item["status"] == "RECOGNIZED"
        )
        for field in ("scope_ref", "status", "evidence_event_ids", "observed", "findings"):
            self.assertEqual(extended_certificate[field], certificate[field])
        self.assertEqual(complete.journal.canonical_bytes(), before_bytes)
        self.assertEqual(sha256_json(complete.state), before_state)
        self.assertTrue(extended_result["input_integrity"]["read_only_verified"])

    def test_matching_current_claims_do_not_create_contested_control(self) -> None:
        engine = _mine_engine("p003", "p007")
        runtime = engine.civilization
        assert runtime is not None
        assertion = {"control": "shared-use", "basis": "same-current-version"}
        runtime.form_claim(
            "p003",
            target={"kind": "object", "id": "object:mine-warning-mark"},
            assertion=assertion,
        )
        runtime.form_claim(
            "p007",
            target={"kind": "object", "id": "object:mine-warning-mark"},
            assertion=assertion,
        )
        runtime.decide("p003", {"kind": "object_access", "target_id": "object:mine-warning-mark"})
        runtime.decide("p007", {"kind": "object_access", "target_id": "object:mine-warning-mark"})
        result = recognize_civilization_patterns(engine.journal, engine.state)
        self.assertEqual(
            result["category_summaries"]["contested_control_practice"]["status"],
            "INCONCLUSIVE",
        )

    def test_two_actor_dissent_is_inconclusive_and_withholds_private_counts(self) -> None:
        engine = _mine_engine("p004", "p007")
        runtime = engine.civilization
        assert runtime is not None
        runtime.observe_practice_source("p004", source_object_id="object:mine-warning-mark")
        runtime.observe_practice_source("p007", source_object_id="object:mine-warning-mark")
        p004 = runtime.decide(
            "p004", {"kind": "space_entry", "target_id": "space:mine-chamber"}
        )
        p007 = runtime.decide(
            "p007", {"kind": "space_entry", "target_id": "space:mine-chamber"}
        )
        self.assertEqual({p004["selected_mode"], p007["selected_mode"]}, {"follow", "oppose"})

        result = recognize_civilization_patterns(engine.journal, engine.state)
        entry = next(
            item
            for item in result["categories"]["dissent_distribution"]
            if item["scope_ref"] == "space:mine-chamber"
        )
        self.assertEqual(entry["status"], "INCONCLUSIVE")
        self.assertEqual(entry["threshold"]["minimum_distinct_actor_count"], 3)
        self.assertEqual(entry["findings"]["aggregate_stance_counts"], {})
        self.assertTrue(entry["findings"]["aggregate_stance_counts_withheld"])
        self.assertIsNone(entry["observed"]["distinct_stance_count"])
        self.assertIsNone(entry["observed"]["recorded_opposition_count"])
        self.assertIsNone(entry["observed"]["informed_stance_count"])

    def test_failed_child_access_is_attributed_to_active_ancestor_lock(self) -> None:
        config = default_civilization_config()
        config["civilization"]["actor_spaces"]["p003"] = "space:cedar-house"
        engine = EcosystemEngine.create(config)
        runtime = engine.civilization
        assert runtime is not None

        self.assertEqual(
            runtime.decide(
                "p007", {"kind": "object_unlock", "target_id": "object:cedar-chest"}
            )["status"],
            "COMPLETED",
        )
        self.assertEqual(
            runtime.decide(
                "p007", {"kind": "object_lock", "target_id": "object:cedar-chest"}
            )["status"],
            "COMPLETED",
        )
        for _ in range(2):
            denial = runtime.decide(
                "p003", {"kind": "object_access", "target_id": "object:stored-lantern"}
            )
            self.assertEqual((denial["status"], denial["reason"]), ("REJECTED", "container-locked"))

        result = recognize_civilization_patterns(engine.journal, engine.state)
        ancestor = next(
            item
            for item in result["categories"]["exclusion_trajectory"]
            if item["scope_ref"] == "object:cedar-chest"
        )
        self.assertEqual(ancestor["status"], "RECOGNIZED")
        self.assertEqual(ancestor["observed"]["concrete_denial_episode_count"], 2)
        self.assertIn("container-locked", ancestor["findings"]["physical_reasons"])
        self.assertEqual(
            ancestor["findings"]["attempt_target_refs"],
            ["object:stored-lantern"],
        )

    def test_failed_child_access_matches_ancestor_closed_and_body_block_constraints(self) -> None:
        closed_config = default_civilization_config()
        closed_config["civilization"]["actor_spaces"]["p003"] = "space:cedar-house"
        closed_engine = EcosystemEngine.create(closed_config)
        closed_runtime = closed_engine.civilization
        assert closed_runtime is not None
        closed_runtime.decide(
            "p007", {"kind": "object_unlock", "target_id": "object:cedar-chest"}
        )
        closed_runtime.decide(
            "p007", {"kind": "container_access", "target_id": "object:cedar-chest"}
        )
        closed_runtime.decide(
            "p007", {"kind": "container_access", "target_id": "object:cedar-chest"}
        )
        for _ in range(2):
            denial = closed_runtime.decide(
                "p003", {"kind": "object_access", "target_id": "object:stored-lantern"}
            )
            self.assertEqual((denial["status"], denial["reason"]), ("REJECTED", "container-closed"))
        closed_result = recognize_civilization_patterns(
            closed_engine.journal, closed_engine.state
        )
        closed_ancestor = next(
            item
            for item in closed_result["categories"]["exclusion_trajectory"]
            if item["scope_ref"] == "object:cedar-chest"
        )
        self.assertEqual(closed_ancestor["status"], "RECOGNIZED")
        self.assertIn("container-closed", closed_ancestor["findings"]["physical_reasons"])
        self.assertEqual(
            closed_ancestor["findings"]["attempt_target_refs"],
            ["object:stored-lantern"],
        )

        block_config = default_civilization_config()
        for actor_id in ("p003", "p004"):
            block_config["civilization"]["actor_locations"][actor_id] = "settlement"
            block_config["civilization"]["actor_spaces"][actor_id] = "space:cedar-house"
        block_engine = EcosystemEngine.create(block_config)
        block_runtime = block_engine.civilization
        assert block_runtime is not None
        block_runtime.decide(
            "p004", {"kind": "object_response", "target_id": "object:travelling-bag"}
        )
        for _ in range(2):
            denial = block_runtime.decide(
                "p003", {"kind": "object_access", "target_id": "object:carved-keepsake"}
            )
            self.assertEqual((denial["status"], denial["reason"]), ("REJECTED", "body-blocked"))
        block_result = recognize_civilization_patterns(block_engine.journal, block_engine.state)
        block_ancestor = next(
            item
            for item in block_result["categories"]["exclusion_trajectory"]
            if item["scope_ref"] == "object:travelling-bag"
        )
        self.assertEqual(block_ancestor["status"], "RECOGNIZED")
        self.assertIn("body-blocked", block_ancestor["findings"]["physical_reasons"])
        self.assertEqual(
            block_ancestor["findings"]["attempt_target_refs"],
            ["object:carved-keepsake"],
        )

    def test_raw_event_arrays_require_hash_chain_and_state_replay(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        tampered = engine.journal.export()
        tampered[-1]["payload"]["resolved_context"] = {"forged": True}
        with self.assertRaises((ContractViolation, ReplayViolation)):
            recognize_civilization_patterns(tampered)

        invalid_payload = deepcopy(engine.journal.export()[0]["payload"])
        invalid_payload["actors"].append(deepcopy(invalid_payload["actors"][0]))
        invalid_journal = EventJournal(cycle_ticks=engine.config["cycle_ticks"])
        invalid_root = invalid_journal.prepare(
            tick=0,
            phase="initial",
            kind="world_initialized",
            actor_id="system:world",
            scope="world",
            parent_event_ids=[],
            payload=invalid_payload,
            location_id=None,
        )
        invalid_journal.commit_prepared(invalid_root)
        with self.assertRaises(ContractViolation):
            recognize_civilization_patterns(
                invalid_journal.export(),
                cycle_ticks=engine.config["cycle_ticks"],
            )

    def test_competing_claims_and_repeated_physical_denials_are_patterns_not_permissions(self) -> None:
        config = default_civilization_config()
        config["civilization"]["actor_spaces"]["p004"] = "space:cedar-house"
        config["civilization"]["actor_locations"]["p004"] = "settlement"
        engine = EcosystemEngine.create(config)
        runtime = engine.civilization
        assert runtime is not None

        runtime.form_claim(
            "p007",
            target={"kind": "object", "id": "object:carved-keepsake"},
            assertion={"control": "exclusive-use", "basis": "carried-and-maintained"},
        )
        runtime.decide("p003", {"kind": "space_entry", "target_id": "space:cedar-house"})
        runtime.form_claim(
            "p003",
            target={"kind": "object", "id": "object:carved-keepsake"},
            assertion={"control": "shared-use", "basis": "reachable-without-holder-consent"},
        )
        runtime.decide("p003", {"kind": "object_access", "target_id": "object:carved-keepsake"})
        runtime.decide(
            "p003",
            {
                "kind": "object_return",
                "target_id": "object:carved-keepsake",
                "destination": {"kind": "inside_object", "id": "object:travelling-bag"},
            },
        )
        runtime.decide("p004", {"kind": "object_response", "target_id": "object:carved-keepsake"})
        runtime.decide("p003", {"kind": "object_access", "target_id": "object:carved-keepsake"})
        runtime.decide("p003", {"kind": "object_access", "target_id": "object:carved-keepsake"})

        result = recognize_civilization_patterns(engine.journal, engine.state)
        property_entries = result["categories"]["contested_control_practice"]
        exclusion_entries = result["categories"]["exclusion_trajectory"]
        self.assertTrue(any(item["status"] == "RECOGNIZED" for item in property_entries))
        self.assertTrue(any(item["status"] == "RECOGNIZED" for item in exclusion_entries))
        self.assertTrue(all(item["non_authorizing"] for item in property_entries + exclusion_entries))
        serialized = repr(result)
        self.assertNotIn("exclusive-use", serialized)
        self.assertNotIn("shared-use", serialized)


if __name__ == "__main__":
    unittest.main()
