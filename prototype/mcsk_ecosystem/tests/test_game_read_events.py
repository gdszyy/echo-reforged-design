from __future__ import annotations

from copy import deepcopy
import json
import unittest
from typing import Any

from mcsk_ecosystem.acceptance_fixture import (
    ACCEPTANCE_ITEM_ID,
    build_acceptance_config,
    create_acceptance_engine,
    create_acceptance_intent_driver,
)
from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.game_read import (
    GAME_PROJECTION_VERSION,
    GAME_READ_SCHEMA_VERSION,
    project_game_events,
    project_game_snapshot,
)
from mcsk_ecosystem.service import EcosystemObserverService, create_game_acceptance_service


PAGE_FIELDS = {
    "schema_version",
    "projection_version",
    "run_id",
    "after_sequence",
    "next_sequence",
    "head_sequence",
    "head_world_step",
    "head_state_hash",
    "has_more",
    "events",
}
EVENT_FIELDS = {
    "event_id",
    "sequence",
    "world_step",
    "phase",
    "kind",
    "actor_id",
    "scene_id",
    "scope",
    "parent_event_ids",
    "actor",
    "scene",
    "payload",
}
PAYLOAD_FIELDS = {"reason", "parent_events", "hidden_parent_count", "changes"}
CHANGE_FIELDS = {"entity_type", "entity_id", "before", "after"}


def nested_keys(value: Any) -> set[str]:
    result: set[str] = set()
    if isinstance(value, dict):
        result.update(value)
        for child in value.values():
            result.update(nested_keys(child))
    elif isinstance(value, list):
        for child in value:
            result.update(nested_keys(child))
    return result


class GameReadEventTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_acceptance_engine(7)
        self.events = tuple(self.engine.journal.export())
        self.service = EcosystemObserverService(
            self.engine,
            run_id="mcsk-r4-acceptance-v1",
            allow_advance=False,
        )

    def collect(self, limit: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        cursor = 0
        collected: list[dict[str, Any]] = []
        pages: list[dict[str, Any]] = []
        while True:
            page = self.service.game_events(after_sequence=cursor, limit=limit)
            pages.append(page)
            self.assertEqual(set(page), PAGE_FIELDS)
            self.assertEqual(page["after_sequence"], cursor)
            self.assertGreaterEqual(page["next_sequence"], cursor)
            self.assertEqual(
                page["has_more"],
                page["next_sequence"] < page["head_sequence"],
            )
            if not page["events"]:
                self.assertFalse(page["has_more"])
            collected.extend(page["events"])
            cursor = page["next_sequence"]
            if not page["has_more"]:
                break
        return collected, pages

    def test_page_sizes_concatenate_to_the_same_original_world_sequence(self) -> None:
        expected = [
            event
            for event in self.events
            if event["sequence"] > 0 and event["scope"] == "world"
        ]
        expected_ids = [event["event_id"] for event in expected]
        expected_sequences = [event["sequence"] for event in expected]

        baseline: list[dict[str, Any]] | None = None
        for limit in (1, 2, 200):
            with self.subTest(limit=limit):
                projected, pages = self.collect(limit)
                self.assertEqual(
                    [event["event_id"] for event in projected],
                    expected_ids,
                )
                self.assertEqual(
                    [event["sequence"] for event in projected],
                    expected_sequences,
                )
                self.assertEqual(
                    len({event["event_id"] for event in projected}),
                    len(projected),
                )
                self.assertTrue(
                    all(
                        left["sequence"] < right["sequence"]
                        for left, right in zip(projected, projected[1:])
                    )
                )
                self.assertEqual(pages[-1]["head_sequence"], self.events[-1]["sequence"])
                self.assertEqual(pages[-1]["head_world_step"], 7)
                self.assertEqual(
                    pages[-1]["head_state_hash"],
                    sha256_json(self.engine.reducer.snapshot()),
                )
                if baseline is None:
                    baseline = projected
                else:
                    self.assertEqual(projected, baseline)

    def test_raw_cursor_scans_private_audit_and_trailing_hidden_rows(self) -> None:
        # Sequence 2 is private, so one visible row after sequence 1 ends at
        # the next raw visible row, sequence 3.
        across_private = self.service.game_events(after_sequence=1, limit=1)
        self.assertEqual(
            [event["sequence"] for event in across_private["events"]],
            [3],
        )
        self.assertEqual(across_private["next_sequence"], 3)

        # A valid prefix ending at private sequence 26 proves both forms of
        # trailing hidden-row behavior.
        prefix = self.events[:27]
        final_nonempty = project_game_events(
            run_id="trailing-hidden",
            config=self.engine.config,
            events=prefix,
            after_sequence=13,
            limit=2,
        )
        self.assertEqual(
            [event["sequence"] for event in final_nonempty["events"]],
            [14],
        )
        self.assertEqual(final_nonempty["next_sequence"], 26)
        self.assertFalse(final_nonempty["has_more"])

        empty_hidden = project_game_events(
            run_id="trailing-hidden",
            config=self.engine.config,
            events=prefix,
            after_sequence=14,
            limit=2,
        )
        self.assertEqual(empty_hidden["events"], [])
        self.assertEqual(empty_hidden["next_sequence"], 26)
        self.assertFalse(empty_hidden["has_more"])

        at_head = project_game_events(
            run_id="trailing-hidden",
            config=self.engine.config,
            events=prefix,
            after_sequence=26,
            limit=2,
        )
        self.assertEqual(at_head["events"], [])
        self.assertEqual(at_head["next_sequence"], 26)
        self.assertFalse(at_head["has_more"])

    def test_cursor_limit_and_world_kind_drift_fail_closed(self) -> None:
        for after_sequence, limit in ((157, 1), (0, 0), (0, 201), (True, 1)):
            with self.subTest(after_sequence=after_sequence, limit=limit):
                with self.assertRaises(ContractViolation):
                    self.service.game_events(
                        after_sequence=after_sequence,
                        limit=limit,
                    )

        drifted = deepcopy(list(self.events))
        drifted[1]["kind"] = "future_world_fact"
        with self.assertRaisesRegex(ContractViolation, "not allowed by game read"):
            project_game_events(
                run_id="schema-drift",
                config=self.engine.config,
                events=drifted,
                after_sequence=0,
                limit=100,
            )

    def test_event_schema_changes_and_parent_summaries_are_self_contained(self) -> None:
        page = self.service.game_events(after_sequence=0, limit=200)
        by_sequence = {event["sequence"]: event for event in page["events"]}
        for event in page["events"]:
            self.assertEqual(set(event), EVENT_FIELDS)
            self.assertEqual(event["scope"], "world")
            self.assertEqual(set(event["payload"]), PAYLOAD_FIELDS)
            for change in event["payload"]["changes"]:
                self.assertEqual(set(change), CHANGE_FIELDS)
                self.assertIn(
                    change["entity_type"],
                    {"scene", "actor", "object", "public_expression"},
                )
        for world_step in range(1, 8):
            self.assertTrue(
                any(
                    event["world_step"] == world_step
                    and bool(event["payload"]["changes"])
                    for event in page["events"]
                ),
                f"acceptance world step {world_step} has no explicit public changes",
            )

        first_settlement = by_sequence[30]
        action_change = next(
            change
            for change in first_settlement["payload"]["changes"]
            if change["entity_type"] == "actor" and change["entity_id"] == "p000"
        )
        self.assertIsNone(action_change["before"]["current_action"])
        self.assertEqual(action_change["after"]["current_action"]["operation"], "move")
        self.assertEqual(action_change["after"]["current_action"]["event_id"], first_settlement["event_id"])

        first_progress = by_sequence[32]
        pending_change = next(
            change
            for change in first_progress["payload"]["changes"]
            if change["entity_type"] == "actor" and change["entity_id"] == "p000"
        )
        self.assertIsNone(pending_change["before"]["pending_move"])
        self.assertEqual(
            pending_change["after"]["pending_move"]["progress_work_u64"],
            50,
        )

        expression_event = by_sequence[33]
        expression_change = next(
            change
            for change in expression_event["payload"]["changes"]
            if change["entity_type"] == "public_expression"
        )
        self.assertIsNone(expression_change["before"])
        self.assertEqual(expression_change["after"]["speech_act"], "question")

        first_arrival = by_sequence[77]
        changed_types = {
            (change["entity_type"], change["entity_id"])
            for change in first_arrival["payload"]["changes"]
        }
        self.assertIn(("actor", "p000"), changed_types)
        self.assertIn(("scene", "A"), changed_types)
        self.assertIn(("scene", "R1"), changed_types)
        self.assertIn(("object", ACCEPTANCE_ITEM_ID), changed_types)
        actor_arrival = next(
            change
            for change in first_arrival["payload"]["changes"]
            if change["entity_type"] == "actor" and change["entity_id"] == "p000"
        )
        self.assertEqual(actor_arrival["before"]["current_scene_id"], "A")
        self.assertEqual(actor_arrival["after"]["current_scene_id"], "R1")

        handoff = by_sequence[118]
        object_change = next(
            change
            for change in handoff["payload"]["changes"]
            if change["entity_type"] == "object"
            and change["entity_id"] == ACCEPTANCE_ITEM_ID
        )
        self.assertEqual(object_change["before"]["holder_actor_id"], "p000")
        self.assertEqual(object_change["after"]["holder_actor_id"], "p001")
        self.assertEqual(object_change["after"]["custodian_actor_id"], "p001")
        self.assertEqual(
            handoff["payload"]["reason"],
            "object-reachable-and-capacity-available",
        )
        self.assertEqual(len(handoff["payload"]["parent_events"]), 1)
        parent = handoff["payload"]["parent_events"][0]
        self.assertEqual(parent["event_id"], handoff["parent_event_ids"][0])
        self.assertEqual(parent["kind"], "action_settled")
        self.assertNotIn("payload", parent)
        self.assertIsNotNone(parent["actor"])
        self.assertIsNotNone(parent["scene"])

        final_arrival = by_sequence[156]
        final_actor = next(
            change
            for change in final_arrival["payload"]["changes"]
            if change["entity_type"] == "actor" and change["entity_id"] == "p000"
        )
        self.assertEqual(final_actor["after"]["current_scene_id"], "B")

    def test_no_raw_private_audit_or_candidate_material_crosses_the_projection(self) -> None:
        page = self.service.game_events(after_sequence=0, limit=200)
        keys = nested_keys(page)
        for forbidden_key in (
            "owner_actor_id",
            "candidate_signature",
            "physical_commitment",
            "profile",
            "profile_commitment_sha256",
            "private_store_head_commitment_sha256",
            "source_snapshot_hash",
            "world_step_context_commitment_sha256",
            "event_hash",
            "previous_event_hash",
        ):
            self.assertNotIn(forbidden_key, keys)

        serialized = json.dumps(page, ensure_ascii=False, sort_keys=True)
        hidden_events = [
            event for event in self.events if event["scope"] in {"private", "audit"}
        ]
        for event in hidden_events:
            self.assertNotIn(event["event_id"], serialized)
            self.assertNotIn(event["event_hash"], serialized)
        for event in self.events:
            signature = event["payload"].get("candidate_signature")
            if isinstance(signature, str):
                self.assertNotIn(signature, serialized)

    def test_hidden_signal_sender_redacts_action_fact_parent_and_snapshot_action(self) -> None:
        config = build_acceptance_config()
        config["source_identity_visible"] = False
        engine = EcosystemEngine.create(
            config,
            intent_driver=create_acceptance_intent_driver(),
        )
        engine.advance(1)
        events = tuple(engine.journal.export())
        page = project_game_events(
            run_id="hidden-sender",
            config=engine.config,
            events=events,
            after_sequence=0,
            limit=200,
        )
        projected = {event["event_id"]: event for event in page["events"]}
        raw_signal = next(
            event
            for event in events
            if event["kind"] == "signal_emitted"
        )
        raw_settlement = next(
            event
            for event in events
            if event["event_id"] == raw_signal["parent_event_ids"][0]
        )
        raw_attempt = next(
            event
            for event in events
            if event["event_id"] in raw_settlement["parent_event_ids"]
            and event["kind"] == "action_attempted"
        )
        for raw_event in (raw_attempt, raw_settlement, raw_signal):
            dto = projected[raw_event["event_id"]]
            self.assertIsNone(dto["actor_id"])
            self.assertIsNone(dto["actor"])
            self.assertFalse(
                any(
                    change["entity_type"] == "actor"
                    and change["entity_id"] == "p001"
                    for change in dto["payload"]["changes"]
                )
            )

        signal_dto = projected[raw_signal["event_id"]]
        expression = next(
            change["after"]
            for change in signal_dto["payload"]["changes"]
            if change["entity_type"] == "public_expression"
        )
        self.assertIsNone(expression["sender_actor_id"])
        self.assertIsNone(
            signal_dto["payload"]["parent_events"][0]["actor_id"]
        )
        self.assertIsNone(
            signal_dto["payload"]["parent_events"][0]["actor"]
        )

        snapshot = project_game_snapshot(
            run_id="hidden-sender",
            config=engine.config,
            events=events,
            state=engine.reducer.snapshot(),
        )
        actors = {actor["actor_id"]: actor for actor in snapshot["actors"]}
        self.assertIsNone(actors["p001"]["current_action"])
        hidden_expression = snapshot["public_expressions"][0]
        self.assertIsNone(hidden_expression["sender_actor_id"])

    def test_factory_defaults_match_direct_service_page(self) -> None:
        factory_service = create_game_acceptance_service()
        default_page = factory_service.game_events()
        explicit_page = factory_service.game_events(after_sequence=0, limit=100)
        self.assertEqual(default_page, explicit_page)
        self.assertEqual(default_page["schema_version"], GAME_READ_SCHEMA_VERSION)
        self.assertEqual(default_page["projection_version"], GAME_PROJECTION_VERSION)

    def test_step_zero_snapshot_plus_pages_reconstructs_the_final_projection(self) -> None:
        initial = self.service.game_snapshot(step=0)
        current = {
            "scene": {item["scene_id"]: item for item in initial["scenes"]},
            "actor": {item["actor_id"]: item for item in initial["actors"]},
            "object": {item["object_id"]: item for item in initial["objects"]},
            "public_expression": {
                item["expression_id"]: item
                for item in initial["public_expressions"]
            },
        }
        cursor = initial["head_sequence"]
        while True:
            page = self.service.game_events(after_sequence=cursor, limit=2)
            for event in page["events"]:
                for change in event["payload"]["changes"]:
                    collection = current[change["entity_type"]]
                    self.assertEqual(collection.get(change["entity_id"]), change["before"])
                    if change["after"] is None:
                        collection.pop(change["entity_id"], None)
                    else:
                        collection[change["entity_id"]] = change["after"]
            cursor = page["next_sequence"]
            if not page["has_more"]:
                break

        final = self.service.game_snapshot(step=7)
        self.assertEqual(
            current["scene"],
            {item["scene_id"]: item for item in final["scenes"]},
        )
        self.assertEqual(
            current["actor"],
            {item["actor_id"]: item for item in final["actors"]},
        )
        self.assertEqual(
            current["object"],
            {item["object_id"]: item for item in final["objects"]},
        )
        self.assertEqual(
            current["public_expression"],
            {
                item["expression_id"]: item
                for item in final["public_expressions"]
            },
        )


if __name__ == "__main__":
    unittest.main()
