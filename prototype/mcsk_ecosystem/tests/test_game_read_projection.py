from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.acceptance_fixture import (
    ACCEPTANCE_EXPRESSION_PRESENTATIONS,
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
    project_game_snapshot,
)
from mcsk_ecosystem.model import default_world_step_config, validate_config
from mcsk_ecosystem.service import (
    EcosystemObserverService,
    create_game_acceptance_service,
)


SNAPSHOT_FIELDS = {
    "schema_version",
    "projection_version",
    "run_id",
    "as_of_world_step",
    "head_sequence",
    "head_event_id",
    "state_hash",
    "selected_scene_id",
    "scenes",
    "actors",
    "objects",
    "public_expressions",
}
SCENE_FIELDS = {
    "scene_id",
    "display_name",
    "scene_type",
    "parent_scene_id",
    "exits",
    "occupant_actor_ids",
    "object_ids",
}
EXIT_FIELDS = {
    "exit_id",
    "to_scene_id",
    "exit_kind",
    "required_work_u64",
    "portal_object_id",
}
ACTOR_FIELDS = {
    "actor_id",
    "display_name",
    "alive",
    "stage",
    "body",
    "current_scene_id",
    "current_action",
    "pending_move",
}
OBJECT_FIELDS = {
    "object_id",
    "display_name",
    "object_kind",
    "current_scene_id",
    "holder_actor_id",
    "custodian_actor_id",
    "container_object_id",
    "open",
    "locked",
}
EXPRESSION_FIELDS = {
    "expression_id",
    "event_id",
    "world_step",
    "current_scene_id",
    "sender_actor_id",
    "recipient_actor_id",
    "speech_act",
    "display_text",
    "physical_form",
    "emoji",
    "emotion_hint",
    "expires_world_step",
}


class GameReadProjectionTests(unittest.TestCase):
    def test_exact_schema_default_selection_and_final_acceptance_state(self) -> None:
        snapshot = create_game_acceptance_service().game_snapshot()

        self.assertEqual(set(snapshot), SNAPSHOT_FIELDS)
        self.assertEqual(snapshot["schema_version"], GAME_READ_SCHEMA_VERSION)
        self.assertEqual(snapshot["projection_version"], GAME_PROJECTION_VERSION)
        self.assertEqual(snapshot["run_id"], "mcsk-r4-acceptance-v1")
        self.assertEqual(snapshot["as_of_world_step"], 7)
        self.assertEqual(snapshot["selected_scene_id"], "A")
        self.assertEqual([scene["scene_id"] for scene in snapshot["scenes"]], ["A", "B", "R1"])

        for scene in snapshot["scenes"]:
            self.assertEqual(set(scene), SCENE_FIELDS)
            for exit_record in scene["exits"]:
                self.assertEqual(set(exit_record), EXIT_FIELDS)
                if exit_record["exit_kind"] == "movement":
                    self.assertGreater(exit_record["required_work_u64"], 0)
                    self.assertIsNone(exit_record["portal_object_id"])
                else:
                    self.assertEqual(exit_record["exit_kind"], "portal")
                    self.assertEqual(exit_record["required_work_u64"], 0)
                    self.assertIsNotNone(exit_record["portal_object_id"])
        for actor in snapshot["actors"]:
            self.assertEqual(set(actor), ACTOR_FIELDS)
            self.assertEqual(set(actor["body"]), {"stress", "carry_capacity_u64"})
        for item in snapshot["objects"]:
            self.assertEqual(set(item), OBJECT_FIELDS)
        for expression in snapshot["public_expressions"]:
            self.assertEqual(set(expression), EXPRESSION_FIELDS)

        actors = {actor["actor_id"]: actor for actor in snapshot["actors"]}
        self.assertEqual(actors["p000"]["current_scene_id"], "B")
        self.assertEqual(actors["p001"]["current_scene_id"], "R1")
        self.assertEqual(actors["p000"]["current_action"]["operation"], "move")
        self.assertEqual(actors["p001"]["current_action"]["operation"], "remain")
        self.assertIsNone(actors["p000"]["pending_move"])
        self.assertIsNone(actors["p001"]["pending_move"])

        self.assertEqual(len(snapshot["objects"]), 1)
        item = snapshot["objects"][0]
        self.assertEqual(item["object_id"], ACCEPTANCE_ITEM_ID)
        self.assertEqual(item["holder_actor_id"], "p001")
        self.assertEqual(item["custodian_actor_id"], "p001")
        self.assertEqual(item["current_scene_id"], "R1")

        presentations = {
            row["physical_form"]: row for row in ACCEPTANCE_EXPRESSION_PRESENTATIONS
        }
        self.assertEqual(len(snapshot["public_expressions"]), 3)
        for expression in snapshot["public_expressions"]:
            presentation = presentations[expression["physical_form"]]
            for field in ("speech_act", "display_text", "emoji", "emotion_hint"):
                self.assertEqual(expression[field], presentation[field])

    def test_explicit_scene_selects_without_filtering_and_unknown_is_key_error(self) -> None:
        service = create_game_acceptance_service()
        selected = service.game_snapshot(scene_id="R1", step=0)
        self.assertEqual(selected["selected_scene_id"], "R1")
        self.assertEqual([scene["scene_id"] for scene in selected["scenes"]], ["A", "B", "R1"])
        with self.assertRaises(KeyError):
            service.game_snapshot(scene_id="missing")

    def test_every_historical_step_uses_the_exact_reducer_view_and_head(self) -> None:
        service = create_game_acceptance_service()
        for world_step in range(8):
            with self.subTest(world_step=world_step):
                snapshot = service.game_snapshot(step=world_step)
                expected = create_acceptance_engine(world_step)
                expected_events = expected.journal.export()
                expected_state = expected.reducer.snapshot()
                self.assertEqual(snapshot["as_of_world_step"], world_step)
                self.assertEqual(snapshot["head_sequence"], expected_events[-1]["sequence"])
                self.assertEqual(snapshot["head_event_id"], expected_events[-1]["event_id"])
                self.assertEqual(snapshot["state_hash"], sha256_json(expected_state))

    def test_locations_spaces_and_typed_portal_exits_share_one_catalog(self) -> None:
        engine = EcosystemEngine.create(default_world_step_config())
        service = EcosystemObserverService(engine, run_id="space-probe", allow_advance=False)
        snapshot = service.game_snapshot(step=0)
        scenes = {scene["scene_id"]: scene for scene in snapshot["scenes"]}
        expected_ids = set(engine.reducer.state["locations"]) | set(engine.reducer.state["spaces"])
        self.assertEqual(set(scenes), expected_ids)
        for space_id, space in engine.reducer.state["spaces"].items():
            parent_id = space["parent_location_id"]
            self.assertEqual(scenes[space_id]["parent_scene_id"], parent_id)
            self.assertEqual(len(scenes[space_id]["exits"]), 1)
            outward = scenes[space_id]["exits"][0]
            self.assertEqual(outward["exit_kind"], "portal")
            self.assertEqual(outward["to_scene_id"], parent_id)
            self.assertEqual(outward["required_work_u64"], 0)
            self.assertEqual(outward["portal_object_id"], space["portal_object_id"])
            inward = next(
                exit_record
                for exit_record in scenes[parent_id]["exits"]
                if exit_record["to_scene_id"] == space_id
            )
            self.assertEqual(inward["exit_kind"], "portal")
            self.assertEqual(inward["portal_object_id"], space["portal_object_id"])

    def test_scene_namespace_collision_fails_closed_even_if_base_config_accepts_it(self) -> None:
        config = default_world_step_config()
        space = config["civilization"]["spaces"][0]
        old_space_id = space["space_id"]
        collision_id = space["parent_location_id"]
        space["space_id"] = collision_id
        for actor_id, space_id in list(config["civilization"]["actor_spaces"].items()):
            if space_id == old_space_id:
                config["civilization"]["actor_spaces"][actor_id] = collision_id
        for item in config["civilization"]["objects"]:
            if item["location"] == {"kind": "inside_space", "id": old_space_id}:
                item["location"]["id"] = collision_id
        config["game_read"]["scenes"] = [
            row for row in config["game_read"]["scenes"] if row["scene_id"] != old_space_id
        ]
        validate_config(config)
        engine = EcosystemEngine.create(config)
        with self.assertRaisesRegex(ContractViolation, "scene IDs collide"):
            project_game_snapshot(
                run_id="collision",
                config=engine.config,
                events=tuple(engine.journal.export()),
                state=engine.reducer.snapshot(),
            )

    def test_shared_portal_dangling_object_and_actor_context_fail_closed(self) -> None:
        portal_config = default_world_step_config()
        first, second = portal_config["civilization"]["spaces"][:2]
        second["parent_location_id"] = first["parent_location_id"]
        second["portal_object_id"] = first["portal_object_id"]
        for actor_id, space_id in portal_config["civilization"]["actor_spaces"].items():
            if space_id == second["space_id"]:
                portal_config["civilization"]["actor_locations"][actor_id] = first[
                    "parent_location_id"
                ]
        validate_config(portal_config)
        portal_engine = EcosystemEngine.create(portal_config)
        with self.assertRaisesRegex(ContractViolation, "portal .* is shared"):
            project_game_snapshot(
                run_id="portal-conflict",
                config=portal_engine.config,
                events=tuple(portal_engine.journal.export()),
                state=portal_engine.reducer.snapshot(),
            )

        engine = create_acceptance_engine(0)
        events = tuple(engine.journal.export())
        broken_object_state = engine.reducer.snapshot()
        broken_object_state["objects"][ACCEPTANCE_ITEM_ID]["location"] = {
            "kind": "at_location",
            "id": "missing",
        }
        with self.assertRaisesRegex(ContractViolation, "dangling location"):
            project_game_snapshot(
                run_id="broken-object",
                config=engine.config,
                events=events,
                state=broken_object_state,
            )

        space_engine = EcosystemEngine.create(default_world_step_config())
        broken_actor_state = space_engine.reducer.snapshot()
        actor_id = next(
            actor_id
            for actor_id, actor in broken_actor_state["actors"].items()
            if actor.get("space_id") is not None
        )
        actor = broken_actor_state["actors"][actor_id]
        actor["location_id"] = next(
            location_id
            for location_id in broken_actor_state["locations"]
            if location_id
            != broken_actor_state["spaces"][actor["space_id"]]["parent_location_id"]
        )
        with self.assertRaisesRegex(ContractViolation, "space/location context conflicts"):
            project_game_snapshot(
                run_id="broken-actor",
                config=space_engine.config,
                events=tuple(space_engine.journal.export()),
                state=broken_actor_state,
            )

    def test_metadata_version_coverage_and_used_expression_form_fail_closed(self) -> None:
        engine = create_acceptance_engine(7)
        events = tuple(engine.journal.export())
        state = engine.reducer.snapshot()

        wrong_version = deepcopy(engine.config)
        wrong_version["game_read"]["schema_version"] = "future"
        with self.assertRaises(ContractViolation):
            project_game_snapshot(
                run_id="wrong-version",
                config=wrong_version,
                events=events,
                state=state,
            )

        incomplete = deepcopy(engine.config)
        incomplete["game_read"]["scenes"].pop()
        with self.assertRaises(ContractViolation):
            project_game_snapshot(
                run_id="incomplete",
                config=incomplete,
                events=events,
                state=state,
            )

        unknown_form_state = deepcopy(state)
        next(iter(unknown_form_state["signals"].values()))[
            "physical_form"
        ] = "uncatalogued-form"
        with self.assertRaisesRegex(ContractViolation, "missing presentation metadata"):
            project_game_snapshot(
                run_id="unknown-form",
                config=engine.config,
                events=events,
                state=unknown_form_state,
            )

    def test_success_and_error_reads_preserve_the_live_commitment(self) -> None:
        engine = create_acceptance_engine(7)
        service = EcosystemObserverService(
            engine,
            run_id="read-only-probe",
            allow_advance=False,
        )

        def commitment() -> tuple[int, str, str]:
            return (
                engine.current_tick,
                engine.journal.digest(),
                sha256_json(engine.reducer.snapshot()),
            )

        before = commitment()
        service.game_snapshot()
        service.game_events()
        self.assertEqual(commitment(), before)
        with self.assertRaises(KeyError):
            service.game_snapshot(scene_id="missing")
        self.assertEqual(commitment(), before)
        with self.assertRaises(ContractViolation):
            service.game_snapshot(step=8)
        self.assertEqual(commitment(), before)
        with self.assertRaises(ContractViolation):
            service.game_events(after_sequence=157)
        self.assertEqual(commitment(), before)
        with self.assertRaises(ContractViolation):
            service.game_events(limit=201)
        self.assertEqual(commitment(), before)

    def test_dead_actors_remain_in_catalog_but_not_scene_occupants(self) -> None:
        config = build_acceptance_config()
        config["rules"]["maximum_age_ticks"] = 2
        engine = EcosystemEngine.create(
            config,
            intent_driver=create_acceptance_intent_driver(),
        )
        engine.advance(2)
        snapshot = project_game_snapshot(
            run_id="death-probe",
            config=engine.config,
            events=tuple(engine.journal.export()),
            state=engine.reducer.snapshot(),
        )
        dead_actor_ids = {
            actor["actor_id"] for actor in snapshot["actors"] if not actor["alive"]
        }
        self.assertTrue(dead_actor_ids)
        occupant_ids = {
            actor_id
            for scene in snapshot["scenes"]
            for actor_id in scene["occupant_actor_ids"]
        }
        self.assertTrue(dead_actor_ids.isdisjoint(occupant_ids))
        self.assertTrue(
            all(
                actor["current_scene_id"] in {
                    scene["scene_id"] for scene in snapshot["scenes"]
                }
                for actor in snapshot["actors"]
            )
        )

    def test_wire_numbers_above_javascript_safe_integer_fail_closed(self) -> None:
        config = build_acceptance_config()
        config["rules"]["default_edge_work_u64"] = (1 << 53)
        validate_config(config)
        engine = EcosystemEngine.create(
            config,
            intent_driver=create_acceptance_intent_driver(),
        )
        with self.assertRaisesRegex(ContractViolation, "JSON-safe"):
            project_game_snapshot(
                run_id="unsafe-edge",
                config=engine.config,
                events=tuple(engine.journal.export()),
                state=engine.reducer.snapshot(),
            )

        valid_engine = create_acceptance_engine(0)
        unsafe_state = valid_engine.reducer.snapshot()
        unsafe_state["actors"]["p000"]["stress"] = 1 << 53
        with self.assertRaisesRegex(ContractViolation, "JSON-safe"):
            project_game_snapshot(
                run_id="unsafe-body",
                config=valid_engine.config,
                events=tuple(valid_engine.journal.export()),
                state=unsafe_state,
            )

    def test_public_scene_ids_reject_plain_object_prototype_keys(self) -> None:
        config = build_acceptance_config()
        for location in config["locations"]:
            if location["location_id"] == "A":
                location["location_id"] = "__proto__"
            location["neighbors"] = [
                "__proto__" if neighbor_id == "A" else neighbor_id
                for neighbor_id in location["neighbors"]
            ]
        for actor_id, location_id in config["civilization"]["actor_locations"].items():
            if location_id == "A":
                config["civilization"]["actor_locations"][actor_id] = "__proto__"
        for scene in config["game_read"]["scenes"]:
            if scene["scene_id"] == "A":
                scene["scene_id"] = "__proto__"
        validate_config(config)

        engine = create_acceptance_engine(0)
        with self.assertRaisesRegex(ContractViolation, "public ID"):
            project_game_snapshot(
                run_id="prototype-key",
                config=config,
                events=tuple(engine.journal.export()),
                state=engine.reducer.snapshot(),
            )


if __name__ == "__main__":
    unittest.main()
