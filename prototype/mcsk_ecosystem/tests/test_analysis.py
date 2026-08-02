from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.analysis import (
    _complete_response_chains,
    _relevant_ancestors,
    independent_recompute,
)
from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.model import default_civilization_config


def _event(
    sequence: int,
    kind: str,
    parents: list[str],
    *,
    actor_id: str = "p003",
    scope: str = "private",
    payload: dict | None = None,
) -> dict:
    return {
        "event_id": f"test:{sequence:03d}:{kind}",
        "sequence": sequence,
        "tick": sequence,
        "kind": kind,
        "actor_id": actor_id,
        "scope": scope,
        "owner_actor_id": actor_id if scope == "private" else None,
        "location_id": "settlement",
        "parent_event_ids": list(parents),
        "payload": {} if payload is None else deepcopy(payload),
    }


def _civilization_private_chain(
    memory_kind: str,
) -> tuple[list[dict], dict[str, dict]]:
    events: list[dict] = []

    def add(
        kind: str,
        parents: list[str],
        *,
        actor_id: str = "p003",
        scope: str = "private",
        payload: dict | None = None,
    ) -> dict:
        event = _event(
            len(events),
            kind,
            parents,
            actor_id=actor_id,
            scope=scope,
            payload=payload,
        )
        events.append(event)
        return event

    root = add("world_initialized", [], actor_id="system:world", scope="world")
    physical_actor = add(
        "physical_actor_seeded",
        [root["event_id"]],
        actor_id="system:world",
        scope="world",
    )
    profile = add("actor_profile_seeded", [physical_actor["event_id"]])

    prior_time = add(
        "time_advanced",
        [root["event_id"]],
        actor_id="system:clock",
        scope="world",
    )
    prior_observation = add(
        "observation_recorded",
        [physical_actor["event_id"]],
    )
    prior_interpretation = add(
        "interpretation_formed",
        [prior_observation["event_id"], profile["event_id"]],
    )
    prior_memory = add(
        "practice_memory_recorded",
        [prior_interpretation["event_id"], prior_time["event_id"]],
    )

    source_signal = add(
        "signal_emitted",
        [root["event_id"]],
        actor_id="p007",
        scope="world",
        payload={"operation_domain": "entry_response"},
    )
    signal_arrival = add(
        "signal_arrived",
        [source_signal["event_id"]],
        actor_id="system:channel",
        scope="world",
    )
    current_observation = add(
        "observation_recorded",
        [signal_arrival["event_id"]],
    )
    current_interpretation = add(
        "interpretation_formed",
        [
            current_observation["event_id"],
            profile["event_id"],
            prior_memory["event_id"],
        ],
    )
    if memory_kind == "practice_memory_recorded":
        active_memory = add(
            memory_kind,
            [current_interpretation["event_id"]],
        )
    else:
        active_memory = add(
            memory_kind,
            [
                current_interpretation["event_id"],
                prior_memory["event_id"],
                source_signal["event_id"],
            ],
        )

    prior_expectation = add(
        "response_expectation_recorded",
        [prior_observation["event_id"], prior_interpretation["event_id"]],
    )
    expectation = add(
        "response_expectation_recorded",
        [
            current_observation["event_id"],
            current_interpretation["event_id"],
            prior_expectation["event_id"],
        ],
    )
    prior_stance = add(
        "stance_recorded",
        [prior_interpretation["event_id"], prior_memory["event_id"]],
    )
    stance = add(
        "stance_recorded",
        [
            current_interpretation["event_id"],
            active_memory["event_id"],
            prior_stance["event_id"],
        ],
    )
    prepared = add(
        "action_prepared",
        [
            current_observation["event_id"],
            current_interpretation["event_id"],
            active_memory["event_id"],
            expectation["event_id"],
            stance["event_id"],
            profile["event_id"],
        ],
    )
    candidates = add(
        "candidates_generated",
        [prepared["event_id"], active_memory["event_id"], profile["event_id"]],
    )
    selection = add(
        "candidate_selected",
        [candidates["event_id"]],
        payload={"candidate": {"operation_intent": "entry_response"}},
    )
    attempt = add(
        "action_attempted",
        [selection["event_id"]],
        scope="world",
    )
    settlement = add(
        "action_settled",
        [attempt["event_id"]],
        scope="world",
    )
    effect = add(
        "actor_space_changed",
        [settlement["event_id"]],
        scope="world",
    )
    by_name = {
        "root": root,
        "physical_actor": physical_actor,
        "profile": profile,
        "prior_time": prior_time,
        "prior_memory": prior_memory,
        "source_signal": source_signal,
        "signal_arrival": signal_arrival,
        "current_observation": current_observation,
        "current_interpretation": current_interpretation,
        "active_memory": active_memory,
        "prior_expectation": prior_expectation,
        "expectation": expectation,
        "prior_stance": prior_stance,
        "stance": stance,
        "prepared": prepared,
        "candidates": candidates,
        "selection": selection,
        "attempt": attempt,
        "settlement": settlement,
        "effect": effect,
    }
    return events, by_name


class CivilizationAnalysisLineageTests(unittest.TestCase):
    def test_v2_private_heads_reach_current_observation_without_old_history_spines(
        self,
    ) -> None:
        for memory_kind in (
            "practice_memory_recorded",
            "practice_memory_revised",
        ):
            with self.subTest(memory_kind=memory_kind):
                events, chain = _civilization_private_chain(memory_kind)
                ancestors = _relevant_ancestors(
                    chain["settlement"],
                    {event["event_id"]: event for event in events},
                )
                ancestor_ids = {event["event_id"] for event in ancestors}
                expected = {
                    chain[name]["event_id"]
                    for name in (
                        "physical_actor",
                        "profile",
                        "source_signal",
                        "signal_arrival",
                        "current_observation",
                        "current_interpretation",
                        "active_memory",
                        "expectation",
                        "stance",
                        "prepared",
                        "candidates",
                        "selection",
                        "attempt",
                    )
                }
                self.assertTrue(expected.issubset(ancestor_ids))
                self.assertNotIn(chain["prior_time"]["event_id"], ancestor_ids)
                self.assertNotIn(chain["prior_expectation"]["event_id"], ancestor_ids)
                self.assertNotIn(chain["prior_stance"]["event_id"], ancestor_ids)
                if memory_kind == "practice_memory_revised":
                    self.assertNotIn(chain["prior_memory"]["event_id"], ancestor_ids)

                complete = _complete_response_chains(events)
                self.assertEqual(
                    [entry["settlement_event_id"] for entry in complete],
                    [chain["settlement"]["event_id"]],
                )
                self.assertEqual(
                    complete[0]["signal_event_id"],
                    chain["source_signal"]["event_id"],
                )

    def test_removing_candidate_preparation_parent_breaks_complete_chain(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None
        decision = runtime.decide(
            "p003",
            {
                "kind": "expression",
                "target_id": "p004",
                "target_actor_id": "p004",
                "physical_form": "three-neutral-taps",
            },
        )
        events = engine.journal.export()
        baseline = _complete_response_chains(events)
        self.assertIn(
            decision["settlement_event_id"],
            {entry["settlement_event_id"] for entry in baseline},
        )

        broken = deepcopy(events)
        candidate = next(
            event
            for event in broken
            if event["event_id"] == decision["candidate_event_id"]
        )
        candidate["parent_event_ids"] = [
            parent_id
            for parent_id in candidate["parent_event_ids"]
            if parent_id != decision["preparation_event_id"]
        ]
        broken_chains = _complete_response_chains(broken)
        self.assertNotIn(
            decision["settlement_event_id"],
            {entry["settlement_event_id"] for entry in broken_chains},
        )

    def test_direct_signal_parent_is_linked_and_unrelated_history_is_metamorphic(
        self,
    ) -> None:
        config = default_civilization_config()
        config["civilization"]["actor_locations"]["p004"] = "settlement"
        config["civilization"]["actor_spaces"].pop("p004", None)
        engine = EcosystemEngine.create(config)
        runtime = engine.civilization
        assert runtime is not None
        emitted = runtime.decide(
            "p003",
            {
                "kind": "expression",
                "target_id": "p004",
                "target_actor_id": "p004",
                "physical_form": "two-neutral-taps",
            },
        )
        response = runtime.decide(
            "p004",
            {
                "kind": "expression",
                "target_id": "p003",
                "target_actor_id": "p003",
                "physical_form": "one-neutral-tap",
                "signal_event_id": emitted["fact_event_id"],
            },
        )
        events = engine.journal.export()
        before_hash = sha256_json(events)
        baseline = independent_recompute(events)["coordination_response"]
        self.assertGreaterEqual(baseline["complete_individual_chain_count"], 2)
        self.assertGreaterEqual(baseline["signal_linked_chain_count"], 1)
        response_chain = next(
            entry
            for entry in _complete_response_chains(events)
            if entry["settlement_event_id"] == response["settlement_event_id"]
        )
        self.assertEqual(
            response_chain["signal_event_id"],
            emitted["fact_event_id"],
        )

        noisy = deepcopy(events)
        prior_time_id = engine.latest_time_event_id
        next_sequence = max(event["sequence"] for event in noisy) + 1
        next_tick = max(event["tick"] for event in noisy) + 1
        for offset in range(32):
            noise = _event(
                next_sequence + offset,
                "time_advanced",
                [prior_time_id],
                actor_id="system:clock",
                scope="world",
                payload={"to_tick": next_tick + offset},
            )
            noise["tick"] = next_tick + offset
            noisy.append(noise)
            prior_time_id = noise["event_id"]
        noisy_result = independent_recompute(noisy)["coordination_response"]

        self.assertEqual(noisy_result, baseline)
        self.assertEqual(sha256_json(events), before_hash)


if __name__ == "__main__":
    unittest.main()
