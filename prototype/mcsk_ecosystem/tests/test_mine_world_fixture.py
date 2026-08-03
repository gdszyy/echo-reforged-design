from __future__ import annotations

import unittest

from mcsk_ecosystem.audit import run_audit
from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.mine_world_fixture import (
    MINE_WORLD_ACTOR_IDS,
    MINE_WORLD_DRIVER_ID,
    MINE_WORLD_EXPRESSION_PRESENTATIONS,
    MINE_WORLD_FINAL_STEP,
    MINE_WORLD_FIXTURE_ID,
    MINE_WORLD_INTENT_SCRIPT,
    MINE_WORLD_INTENT_SCRIPT_SHA256,
    MINE_WORLD_LOCATION_IDS,
    MINE_WORLD_OBJECT_IDS,
    MINE_WORLD_SCENE_IDS,
    MINE_WORLD_SCENE_ROWS,
    MINE_WORLD_SPACE_IDS,
    MineWorldIntentDriver,
    build_mine_world_config,
    create_mine_world_engine,
    create_mine_world_intent_driver,
)
from mcsk_ecosystem.model import (
    WORLD_STEP_CONFIG_SCHEMA_VERSION,
    WORLD_STEP_RUNTIME_MODE,
    build_initial_payload,
    default_world_step_config,
)
from mcsk_ecosystem.service import create_mine_world_service


def _events(
    engine: EcosystemEngine,
    *,
    kind: str | None = None,
    tick: int | None = None,
    actor_id: str | None = None,
) -> list[dict]:
    return [
        event
        for event in engine.journal.export()
        if (kind is None or event["kind"] == kind)
        and (tick is None or event["tick"] == tick)
        and (actor_id is None or event["actor_id"] == actor_id)
    ]


def _is_ancestor(
    event_by_id: dict[str, dict],
    ancestor_event_id: str,
    descendant_event_id: str,
) -> bool:
    pending = [descendant_event_id]
    visited: set[str] = set()
    while pending:
        event_id = pending.pop()
        if event_id in visited:
            continue
        visited.add(event_id)
        if event_id == ancestor_event_id:
            return True
        pending.extend(event_by_id[event_id]["parent_event_ids"])
    return False


class MineWorldFixtureTests(unittest.TestCase):
    def test_config_freezes_the_full_default_mining_world(self) -> None:
        config = build_mine_world_config()
        baseline = default_world_step_config(seed=20260803, actor_count=8)
        payload = build_initial_payload(config)

        self.assertEqual(config["schema_version"], WORLD_STEP_CONFIG_SCHEMA_VERSION)
        self.assertEqual(config["runtime_mode"], WORLD_STEP_RUNTIME_MODE)
        self.assertEqual(config["actor_count"], 8)
        self.assertEqual(
            tuple(row["location_id"] for row in config["locations"]),
            MINE_WORLD_LOCATION_IDS,
        )
        self.assertEqual(
            tuple(row["space_id"] for row in config["civilization"]["spaces"]),
            MINE_WORLD_SPACE_IDS,
        )
        self.assertEqual(
            tuple(row["object_id"] for row in config["civilization"]["objects"]),
            MINE_WORLD_OBJECT_IDS,
        )
        self.assertEqual(
            tuple(sorted(config["civilization"]["actor_locations"])),
            MINE_WORLD_ACTOR_IDS,
        )
        self.assertEqual(len(MINE_WORLD_SCENE_IDS), 7)
        self.assertEqual(len(MINE_WORLD_ACTOR_IDS), 8)
        self.assertEqual(len(MINE_WORLD_OBJECT_IDS), 12)
        self.assertEqual(config["locations"], baseline["locations"])
        self.assertEqual(config["civilization"], baseline["civilization"])
        self.assertEqual(
            tuple(config["game_read"]["scenes"]),
            MINE_WORLD_SCENE_ROWS,
        )
        self.assertEqual(
            tuple(config["game_read"]["expression_presentations"]),
            MINE_WORLD_EXPRESSION_PRESENTATIONS,
        )
        self.assertEqual(
            config["game_read"]["scripted_intent_driver_id"],
            MINE_WORLD_DRIVER_ID,
        )
        self.assertEqual(
            config["game_read"]["intent_script_sha256"],
            MINE_WORLD_INTENT_SCRIPT_SHA256,
        )
        self.assertEqual(
            MINE_WORLD_INTENT_SCRIPT_SHA256,
            sha256_json(MINE_WORLD_INTENT_SCRIPT),
        )
        self.assertEqual(len(MINE_WORLD_INTENT_SCRIPT), 32)
        self.assertEqual(
            {
                (row["world_step"], row["actor_id"])
                for row in MINE_WORLD_INTENT_SCRIPT
            },
            {
                (world_step, actor_id)
                for world_step in range(1, MINE_WORLD_FINAL_STEP + 1)
                for actor_id in MINE_WORLD_ACTOR_IDS
            },
        )
        self.assertEqual(payload["config_hash"], sha256_json(config))
        self.assertEqual(
            tuple(actor["display_name"] for actor in payload["actors"]),
            tuple(f"Resident {index:02d}" for index in range(1, 9)),
        )

    def test_movement_warning_and_acknowledgement_are_real_public_facts(self) -> None:
        checkpoints = {
            0: ("settlement", "settlement"),
            1: ("mine", "settlement"),
            2: ("mine", "mine"),
            3: ("mine", "mine"),
            4: ("mine", "mine"),
        }
        initial_objects = create_mine_world_engine(0).state["objects"]
        for world_step, expected_locations in checkpoints.items():
            with self.subTest(world_step=world_step):
                engine = create_mine_world_engine(world_step)
                self.assertEqual(
                    engine.state["actors"]["p003"]["location_id"],
                    expected_locations[0],
                )
                self.assertEqual(
                    engine.state["actors"]["p005"]["location_id"],
                    expected_locations[1],
                )

        engine = create_mine_world_engine()
        exported = engine.journal.export()
        event_by_id = {event["event_id"]: event for event in exported}
        moved = _events(engine, kind="actor_moved")
        self.assertEqual(
            [
                (
                    event["tick"],
                    event["actor_id"],
                    event["payload"]["from_location_id"],
                    event["payload"]["to_location_id"],
                )
                for event in moved
            ],
            [
                (1, "p003", "settlement", "mine"),
                (2, "p005", "settlement", "mine"),
            ],
        )

        emitted = _events(engine, kind="signal_emitted")
        self.assertEqual(
            [
                (
                    event["tick"],
                    event["actor_id"],
                    event["payload"]["recipient_actor_id"],
                    event["payload"]["physical_form"],
                    event["location_id"],
                )
                for event in emitted
            ],
            [
                (1, "p004", "p003", "ring-threshold-bell", "mine"),
                (
                    2,
                    "p003",
                    "p004",
                    "spoken-threshold-acknowledgement",
                    "mine",
                ),
                (3, "p004", "p005", "ring-threshold-bell", "mine"),
                (
                    4,
                    "p005",
                    "p004",
                    "spoken-threshold-acknowledgement",
                    "mine",
                ),
            ],
        )
        arrivals = _events(engine, kind="signal_arrived")
        self.assertEqual(
            [
                (
                    event["tick"],
                    event["payload"]["recipient_actor_id"],
                    event["payload"]["physical_form"],
                )
                for event in arrivals
            ],
            [
                (2, "p003", "ring-threshold-bell"),
                (3, "p004", "spoken-threshold-acknowledgement"),
                (4, "p005", "ring-threshold-bell"),
            ],
        )
        first_bell, first_ack, second_bell, second_ack = emitted
        first_move = moved[0]
        first_bell_arrival = arrivals[0]
        second_bell_arrival = arrivals[2]
        self.assertEqual(first_move["tick"], first_bell["tick"])
        self.assertFalse(
            _is_ancestor(
                event_by_id,
                first_move["event_id"],
                first_bell["event_id"],
            )
        )
        self.assertFalse(
            _is_ancestor(
                event_by_id,
                first_bell["event_id"],
                first_move["event_id"],
            )
        )
        self.assertTrue(
            _is_ancestor(
                event_by_id,
                first_bell["event_id"],
                first_ack["event_id"],
            )
        )
        self.assertTrue(
            _is_ancestor(
                event_by_id,
                second_bell["event_id"],
                second_ack["event_id"],
            )
        )
        self.assertTrue(
            _is_ancestor(
                event_by_id,
                first_bell_arrival["event_id"],
                first_ack["event_id"],
            )
        )
        self.assertTrue(
            _is_ancestor(
                event_by_id,
                second_bell_arrival["event_id"],
                second_ack["event_id"],
            )
        )
        self.assertEqual(engine.state["objects"], initial_objects)
        self.assertEqual(_events(engine, kind="object_relocated"), [])

        selections = {
            (event["tick"], event["actor_id"]): event
            for event in _events(engine, kind="candidate_selected")
        }
        for row in MINE_WORLD_INTENT_SCRIPT:
            selected = selections[(row["world_step"], row["actor_id"])]
            self.assertEqual(
                selected["payload"]["candidate"]["signature"],
                row["candidate"]["signature"],
            )
            self.assertEqual(
                selected["payload"]["scripted_intent"]["driver_id"],
                MINE_WORLD_DRIVER_ID,
            )
            self.assertEqual(
                selected["payload"]["scripted_intent"]["script_sha256"],
                MINE_WORLD_INTENT_SCRIPT_SHA256,
            )
        settlements = _events(engine, kind="action_settled")
        self.assertEqual(len(settlements), 32)
        self.assertTrue(
            all(event["payload"]["status"] == "COMPLETED" for event in settlements)
        )
        self.assertEqual(len(_events(engine, kind="world_step_resolved")), 4)

        audit = run_audit(
            exported,
            engine.state,
            check_macro=False,
            check_narrative=False,
        )
        self.assertEqual(audit["verdict"], "PASS")
        self.assertEqual(audit["anomalies"], [])

    def test_fixture_is_deterministic_replayable_and_driver_bound(self) -> None:
        left = create_mine_world_engine()
        right = create_mine_world_engine()
        self.assertEqual(left.current_tick, MINE_WORLD_FINAL_STEP)
        self.assertEqual(left.journal.export()[-1]["sequence"], 306)
        self.assertEqual(left.journal.canonical_bytes(), right.journal.canonical_bytes())
        self.assertEqual(left.reducer.snapshot_hash(), right.reducer.snapshot_hash())

        replayed = EcosystemEngine.from_events(left.config, left.journal.export())
        self.assertEqual(replayed.reducer.snapshot_hash(), left.reducer.snapshot_hash())
        replay_bytes = replayed.journal.canonical_bytes()
        with self.assertRaises(ContractViolation):
            replayed.advance(1)
        self.assertEqual(replayed.journal.canonical_bytes(), replay_bytes)

        partial = create_mine_world_engine(2)
        continued = EcosystemEngine.from_events(
            partial.config,
            partial.journal.export(),
            intent_driver=create_mine_world_intent_driver(),
        )
        continued.advance(MINE_WORLD_FINAL_STEP - 2)
        self.assertEqual(
            continued.journal.canonical_bytes(),
            left.journal.canonical_bytes(),
        )
        self.assertEqual(
            continued.reducer.snapshot_hash(),
            left.reducer.snapshot_hash(),
        )

        missing = EcosystemEngine.create(build_mine_world_config())
        missing_bytes = missing.journal.canonical_bytes()
        missing_hash = missing.reducer.snapshot_hash()
        with self.assertRaises(ContractViolation):
            missing.advance(1)
        self.assertEqual(missing.journal.canonical_bytes(), missing_bytes)
        self.assertEqual(missing.reducer.snapshot_hash(), missing_hash)

        class MismatchedDriver(MineWorldIntentDriver):
            driver_id = "mismatched-mine-driver-v1"

        mismatched = EcosystemEngine.create(
            build_mine_world_config(),
            intent_driver=MismatchedDriver(),
        )
        before = mismatched.journal.canonical_bytes()
        with self.assertRaises(ContractViolation):
            mismatched.advance(1)
        self.assertEqual(mismatched.journal.canonical_bytes(), before)

        for invalid in (-1, 5, True):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ContractViolation):
                    create_mine_world_engine(invalid)

    def test_zero_arg_service_projects_every_entity_and_is_read_only(self) -> None:
        service = create_mine_world_service()
        initial = service.game_snapshot(scene_id="settlement", step=0)
        final = service.game_snapshot(scene_id="mine")

        self.assertEqual(final["run_id"], MINE_WORLD_FIXTURE_ID)
        self.assertEqual(final["as_of_world_step"], MINE_WORLD_FINAL_STEP)
        self.assertEqual(final["head_sequence"], 306)
        self.assertEqual(final["selected_scene_id"], "mine")
        self.assertEqual(len(final["scenes"]), 7)
        self.assertEqual(len(final["actors"]), 8)
        self.assertEqual(len(final["objects"]), 12)
        self.assertEqual(len(final["public_expressions"]), 4)
        self.assertEqual(
            {scene["scene_id"] for scene in final["scenes"]},
            set(MINE_WORLD_SCENE_IDS),
        )
        scenes = {scene["scene_id"]: scene for scene in final["scenes"]}
        self.assertEqual(scenes["settlement"]["display_name"], "Stone Hollow")
        self.assertEqual(scenes["mine"]["display_name"], "Slate Mine")
        self.assertEqual(
            scenes["space:cedar-house"]["parent_scene_id"],
            "settlement",
        )
        self.assertEqual(
            scenes["space:mine-chamber"]["parent_scene_id"],
            "mine",
        )
        actors = {actor["actor_id"]: actor for actor in final["actors"]}
        initial_actors = {
            actor["actor_id"]: actor for actor in initial["actors"]
        }
        self.assertEqual(initial_actors["p003"]["current_scene_id"], "settlement")
        self.assertEqual(initial_actors["p005"]["current_scene_id"], "settlement")
        self.assertEqual(actors["p003"]["current_scene_id"], "mine")
        self.assertEqual(actors["p004"]["current_scene_id"], "mine")
        self.assertEqual(actors["p005"]["current_scene_id"], "mine")
        self.assertEqual(
            actors["p000"]["current_scene_id"],
            "space:cedar-house",
        )
        self.assertEqual(
            actors["p007"]["current_scene_id"],
            "space:cedar-house",
        )
        objects = {item["object_id"]: item for item in final["objects"]}
        self.assertEqual(set(objects), set(MINE_WORLD_OBJECT_IDS))
        self.assertEqual(objects["object:mine-gate"]["object_kind"], "portal")
        self.assertEqual(objects["object:mine-bell"]["object_kind"], "fixture")
        self.assertEqual(objects["object:mine-bell"]["current_scene_id"], "mine")
        self.assertEqual(
            objects["object:stored-lantern"]["container_object_id"],
            "object:cedar-chest",
        )
        self.assertEqual(objects["object:cedar-key"]["holder_actor_id"], "p007")

        cursor = 0
        projected: list[dict] = []
        while True:
            page = service.game_events(after_sequence=cursor, limit=7)
            projected.extend(page["events"])
            cursor = page["next_sequence"]
            if not page["has_more"]:
                break
        self.assertEqual(cursor, final["head_sequence"])
        self.assertEqual(page["head_world_step"], MINE_WORLD_FINAL_STEP)
        self.assertEqual(page["head_state_hash"], final["state_hash"])
        self.assertTrue(any(event["kind"] == "actor_moved" for event in projected))
        self.assertTrue(any(event["kind"] == "signal_emitted" for event in projected))

        before = (
            final["head_sequence"],
            final["head_event_id"],
            final["state_hash"],
        )
        service.game_snapshot()
        service.game_events()
        after_snapshot = service.game_snapshot()
        after = (
            after_snapshot["head_sequence"],
            after_snapshot["head_event_id"],
            after_snapshot["state_hash"],
        )
        self.assertEqual(after, before)
        with self.assertRaisesRegex(ContractViolation, "read-only"):
            service.control("advance", 1)
        after_rejection = service.game_snapshot()
        self.assertEqual(
            (
                after_rejection["head_sequence"],
                after_rejection["head_event_id"],
                after_rejection["state_hash"],
            ),
            before,
        )


if __name__ == "__main__":
    unittest.main()
