from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.analysis import (
    compute_metrics,
    detect_macro_patterns,
    independent_recompute,
)
from mcsk_ecosystem.canonical import canonical_json_bytes
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import NarrativeEvidenceError
from mcsk_ecosystem.model import default_config
from mcsk_ecosystem.narrative import person_story, world_story


class ObservationLayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        engine = EcosystemEngine.create(default_config(seed=7301, actor_count=4))
        engine.advance(100)
        cls.events = engine.journal.export()
        cls.state = engine.state

    def test_independent_metrics_match_authoritative_snapshot(self) -> None:
        metrics = compute_metrics(self.events, self.state)
        independent = independent_recompute(self.events)

        self.assertTrue(metrics["state_consistency"]["matches"])
        self.assertEqual(metrics["state_consistency"]["mismatch_count"], 0)
        self.assertEqual(metrics["population"], independent["population"])
        self.assertEqual(metrics["locations"], independent["locations"])
        self.assertEqual(
            metrics["resources"]["current"], independent["resources"]["current"]
        )
        self.assertGreater(
            metrics["resources"]["flows"]["all_transfers"]["event_count"], 0
        )
        self.assertGreater(metrics["movement"]["count"], 0)
        self.assertTrue(metrics["read_only"]["verified"])

    def test_macro_detector_off_and_label_rename_have_zero_input_delta(self) -> None:
        before = canonical_json_bytes(self.events)
        normal = detect_macro_patterns(self.events)
        disabled = detect_macro_patterns(self.events, enabled=False)
        renamed = detect_macro_patterns(
            self.events,
            label_overrides={"resource_flow_cluster": "Renamed presentation only"},
        )

        self.assertEqual(canonical_json_bytes(self.events), before)
        self.assertEqual(disabled["patterns"], [])
        self.assertTrue(disabled["read_only_verified"])
        self.assertGreater(normal["pattern_count"], 0)
        self.assertEqual(normal["input_hash_before"], renamed["input_hash_before"])
        self.assertEqual(normal["input_hash_after"], renamed["input_hash_after"])
        normal_semantics = [
            {key: value for key, value in pattern.items() if key != "label"}
            for pattern in normal["patterns"]
        ]
        renamed_semantics = [
            {key: value for key, value in pattern.items() if key != "label"}
            for pattern in renamed["patterns"]
        ]
        self.assertEqual(normal_semantics, renamed_semantics)
        self.assertTrue(
            any(
                pattern["label"] == "Renamed presentation only"
                for pattern in renamed["patterns"]
            )
        )

    def test_every_world_sentence_is_grounded_in_existing_events_and_edges(self) -> None:
        story = world_story(self.events, max_claims=60)
        by_id = {event["event_id"]: event for event in self.events}

        self.assertGreater(story["claim_count"], 0)
        self.assertFalse(story["provenance"]["private_payload_graph_embedded"])
        for sentence in story["sentences"]:
            self.assertEqual(len(sentence["event_ids"]), 1)
            primary = by_id[sentence["event_ids"][0]]
            self.assertEqual(primary["scope"], "world")
            for edge in sentence["causal_edges"]:
                self.assertIn(edge["cause_event_id"], by_id)
                self.assertIn(edge["effect_event_id"], by_id)
                self.assertIn(
                    edge["cause_event_id"],
                    by_id[edge["effect_event_id"]]["parent_event_ids"],
                )

    def test_fixed_text_with_real_event_but_changed_words_fails_closed(self) -> None:
        valid = world_story(self.events, max_claims=10)["sentences"][-1]
        invented = deepcopy(valid)
        invented["text"] = "A causally unsupported heroic outcome happened."

        with self.assertRaises(NarrativeEvidenceError):
            world_story(self.events, claims=[invented])

    def test_claim_without_evidence_fails_closed(self) -> None:
        unsupported = {
            "claim_id": "claim:none",
            "claim_kind": "event_statement",
            "text": "This sentence has no source.",
            "event_ids": [],
            "causal_edges": [],
            "tick_range": {"start_tick": 0, "end_tick": 0},
            "modality": "world_fact",
        }
        with self.assertRaises(NarrativeEvidenceError):
            world_story(self.events, claims=[unsupported])

    def test_future_claim_fails_closed(self) -> None:
        full = world_story(self.events, max_claims=200)
        future = next(
            sentence
            for sentence in full["sentences"]
            if sentence["tick_range"]["start_tick"] > 20
        )
        with self.assertRaises(NarrativeEvidenceError):
            world_story(self.events, as_of=20, claims=[future])

        bounded = world_story(self.events, as_of=20)
        self.assertTrue(
            all(
                sentence["tick_range"]["end_tick"] <= 20
                for sentence in bounded["sentences"]
            )
        )

    def test_observation_payload_cannot_smuggle_future_world_truth(self) -> None:
        tampered = deepcopy(self.events)
        observation = next(
            event
            for event in tampered
            if event["kind"] == "observation_recorded"
            and event["owner_actor_id"] == "p000"
        )
        future_world = next(
            event
            for event in tampered
            if event["scope"] == "world" and event["tick"] > observation["tick"]
        )
        observation["payload"]["observed_event_ids"] = [future_world["event_id"]]

        with self.assertRaises(NarrativeEvidenceError):
            person_story(tampered, "p000")

    def test_another_actors_private_claim_fails_closed(self) -> None:
        p000 = person_story(self.events, "p000", max_claims=80)
        private_event_ids = {
            event["event_id"]
            for event in self.events
            if event["scope"] == "private" and event["owner_actor_id"] == "p000"
        }
        p000_private_claim = next(
            sentence
            for sentence in p000["sentences"]
            if sentence["event_ids"][0] in private_event_ids
        )

        with self.assertRaises(NarrativeEvidenceError):
            person_story(self.events, "p001", claims=[p000_private_claim])

        p001 = person_story(self.events, "p001", max_claims=100)
        cited = {
            event_id
            for sentence in p001["sentences"]
            for event_id in sentence["event_ids"]
        }
        leaked_private = {
            event["event_id"]
            for event in self.events
            if event["scope"] == "private" and event["owner_actor_id"] != "p001"
        }
        self.assertTrue(cited.isdisjoint(leaked_private))

    def test_results_are_byte_deterministic_and_do_not_embed_payload_graphs(self) -> None:
        first_world = world_story(self.events, max_claims=40)
        second_world = world_story(self.events, max_claims=40)
        first_person = person_story(self.events, "p002", max_claims=40)
        second_person = person_story(self.events, "p002", max_claims=40)
        first_metrics = compute_metrics(self.events, self.state)
        second_metrics = compute_metrics(self.events, self.state)

        self.assertEqual(canonical_json_bytes(first_world), canonical_json_bytes(second_world))
        self.assertEqual(canonical_json_bytes(first_person), canonical_json_bytes(second_person))
        self.assertEqual(canonical_json_bytes(first_metrics), canonical_json_bytes(second_metrics))

        def keys(value):
            if isinstance(value, dict):
                for key, child in value.items():
                    yield key
                    yield from keys(child)
            elif isinstance(value, list):
                for child in value:
                    yield from keys(child)

        self.assertNotIn("payload", set(keys(first_world)))
        self.assertNotIn("payload", set(keys(first_person)))


if __name__ == "__main__":
    unittest.main()
