from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.model import (
    CIVILIZATION_CONFIG_SCHEMA_VERSION,
    CONFIG_SCHEMA_VERSION,
    WORLD_STEP_CONFIG_SCHEMA_VERSION,
    WORLD_STEP_RUNTIME_MODE,
    build_initial_payload,
    clone_config,
    default_civilization_config,
    default_config,
    default_world_step_config,
    validate_config,
)


class WorldStepConfigTests(unittest.TestCase):
    def test_default_world_step_config_is_an_explicit_v3_gate(self) -> None:
        config = default_world_step_config(seed=73, actor_count=8)

        self.assertEqual(
            config["schema_version"],
            WORLD_STEP_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(config["runtime_mode"], WORLD_STEP_RUNTIME_MODE)
        self.assertEqual(config["seed"], 73)
        self.assertEqual(config["actor_count"], 8)
        self.assertIn("civilization", config)
        validate_config(config)

    def test_v3_config_fields_are_exact(self) -> None:
        config = default_world_step_config()
        expected = set(default_civilization_config()) | {
            "runtime_mode",
            "game_read",
        }
        self.assertEqual(set(config), expected)

        missing_mode = deepcopy(config)
        missing_mode.pop("runtime_mode")
        with self.assertRaises(ContractViolation):
            validate_config(missing_mode)

        missing_metadata = deepcopy(config)
        missing_metadata.pop("game_read")
        with self.assertRaises(ContractViolation):
            validate_config(missing_metadata)

        extra_field = {**config, "scheduler_hint": "world_step_v1"}
        with self.assertRaises(ContractViolation):
            validate_config(extra_field)

        v1_with_mode = {
            **default_config(),
            "runtime_mode": WORLD_STEP_RUNTIME_MODE,
        }
        with self.assertRaises(ContractViolation):
            validate_config(v1_with_mode)

        v2_with_mode = {
            **default_civilization_config(),
            "runtime_mode": WORLD_STEP_RUNTIME_MODE,
        }
        with self.assertRaises(ContractViolation):
            validate_config(v2_with_mode)

    def test_v3_rejects_every_undeclared_runtime_mode(self) -> None:
        config = default_world_step_config()
        for invalid in ("legacy", "world_step_v2", "", None, True):
            with self.subTest(runtime_mode=invalid):
                supplied = {**config, "runtime_mode": invalid}
                with self.assertRaises(ContractViolation):
                    validate_config(supplied)

    def test_clone_preserves_v3_and_is_deeply_independent(self) -> None:
        original = default_world_step_config(seed=91)
        cloned = clone_config(original)

        self.assertEqual(cloned, original)
        self.assertIsNot(cloned, original)
        self.assertEqual(
            cloned["schema_version"],
            WORLD_STEP_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(cloned["runtime_mode"], WORLD_STEP_RUNTIME_MODE)

        cloned["locations"][0]["name"] = "Changed only in clone"
        cloned["civilization"]["objects"][0]["display_name"] = "Changed object"
        self.assertNotEqual(
            cloned["locations"][0]["name"],
            original["locations"][0]["name"],
        )
        self.assertNotEqual(
            cloned["civilization"]["objects"][0]["display_name"],
            original["civilization"]["objects"][0]["display_name"],
        )

    def test_v3_initial_payload_keeps_civilization_state_and_hashes_config(self) -> None:
        config = default_world_step_config(seed=109)
        payload = build_initial_payload(config)

        self.assertEqual(
            set(payload),
            {
                "config_hash",
                "rules_hash",
                "actors",
                "locations",
                "accounts",
                "objects",
                "spaces",
                "actor_spaces",
                "runtime_mode",
            },
        )
        self.assertEqual(
            payload["runtime_mode"],
            WORLD_STEP_RUNTIME_MODE,
        )
        self.assertEqual(payload["config_hash"], sha256_json(config))
        self.assertEqual(payload["rules_hash"], sha256_json(config["rules"]))
        self.assertEqual(len(payload["actors"]), config["actor_count"])
        self.assertEqual(
            len(payload["objects"]),
            len(config["civilization"]["objects"]),
        )
        self.assertEqual(
            len(payload["spaces"]),
            len(config["civilization"]["spaces"]),
        )

    def test_v3_game_read_metadata_is_exact_and_part_of_config_hash(self) -> None:
        config = default_world_step_config(seed=131)
        metadata = config["game_read"]

        self.assertEqual(
            metadata["schema_version"],
            "mcsk-game-scene-metadata-v1",
        )
        expected_scene_ids = {
            location["location_id"] for location in config["locations"]
        } | {
            space["space_id"]
            for space in config["civilization"]["spaces"]
        }
        self.assertEqual(
            {row["scene_id"] for row in metadata["scenes"]},
            expected_scene_ids,
        )
        original_hash = build_initial_payload(config)["config_hash"]
        changed = deepcopy(config)
        changed["game_read"]["expression_presentations"][0][
            "display_text"
        ] = "A changed presentation."
        validate_config(changed)
        self.assertNotEqual(
            build_initial_payload(changed)["config_hash"],
            original_hash,
        )

    def test_v3_game_read_metadata_rejects_dangling_or_ambiguous_rows(self) -> None:
        config = default_world_step_config()
        invalid_configs = []

        duplicate_scene = deepcopy(config)
        duplicate_scene["game_read"]["scenes"].append(
            deepcopy(duplicate_scene["game_read"]["scenes"][0])
        )
        invalid_configs.append(duplicate_scene)

        unknown_scene = deepcopy(config)
        unknown_scene["game_read"]["scenes"][0]["scene_id"] = "unknown"
        invalid_configs.append(unknown_scene)

        extra_scene_field = deepcopy(config)
        extra_scene_field["game_read"]["scenes"][0]["display_name"] = "extra"
        invalid_configs.append(extra_scene_field)

        duplicate_form = deepcopy(config)
        duplicate_form["game_read"]["expression_presentations"].append(
            deepcopy(
                duplicate_form["game_read"]["expression_presentations"][0]
            )
        )
        invalid_configs.append(duplicate_form)

        empty_presentation = deepcopy(config)
        empty_presentation["game_read"]["expression_presentations"][0][
            "emoji"
        ] = ""
        invalid_configs.append(empty_presentation)

        hash_without_driver = deepcopy(config)
        hash_without_driver["game_read"]["intent_script_sha256"] = "a" * 64
        invalid_configs.append(hash_without_driver)

        driver_without_hash = deepcopy(config)
        driver_without_hash["game_read"][
            "scripted_intent_driver_id"
        ] = "driver-v1"
        invalid_configs.append(driver_without_hash)

        malformed_hash = deepcopy(config)
        malformed_hash["game_read"][
            "scripted_intent_driver_id"
        ] = "driver-v1"
        malformed_hash["game_read"]["intent_script_sha256"] = "A" * 64
        invalid_configs.append(malformed_hash)

        for invalid in invalid_configs:
            with self.subTest(game_read=invalid["game_read"]):
                with self.assertRaises(ContractViolation):
                    validate_config(invalid)

    def test_empty_civilization_spaces_are_allowed_only_in_v3(self) -> None:
        minimal_civilization = {
            "objects": [
                {
                    "object_id": "object:minimal-item",
                    "display_name": "minimal item",
                    "object_kind": "item",
                    "mass_u64": 1,
                    "capacity_u64": 0,
                    "location": {
                        "kind": "carried_by_actor",
                        "id": "p000",
                    },
                    "custodian_actor_id": "p000",
                    "open": None,
                    "locked": None,
                    "key_object_id": None,
                    "mark_tokens": [],
                    "trace_medium": "none",
                }
            ],
            "spaces": [],
            "actor_spaces": {},
            "actor_locations": {
                f"p{index:03d}": "settlement"
                for index in range(8)
            },
            "actor_capacities": {
                f"p{index:03d}": 4
                for index in range(8)
            },
        }
        v2 = default_civilization_config()
        v2["civilization"] = deepcopy(minimal_civilization)
        with self.assertRaises(ContractViolation):
            validate_config(v2)

        v3 = default_world_step_config()
        v3["civilization"] = deepcopy(minimal_civilization)
        v3["game_read"]["scenes"] = [
            row
            for row in v3["game_read"]["scenes"]
            if row["scene_id"]
            in {
                location["location_id"]
                for location in v3["locations"]
            }
        ]
        validate_config(v3)

    def test_legacy_factories_retain_their_schema_and_field_sets(self) -> None:
        v1 = default_config()
        v2 = default_civilization_config()

        self.assertEqual(v1["schema_version"], CONFIG_SCHEMA_VERSION)
        self.assertNotIn("runtime_mode", v1)
        self.assertNotIn("game_read", v1)
        self.assertEqual(
            v2["schema_version"],
            CIVILIZATION_CONFIG_SCHEMA_VERSION,
        )
        self.assertNotIn("runtime_mode", v2)
        self.assertNotIn("game_read", v2)
        validate_config(v1)
        validate_config(v2)


if __name__ == "__main__":
    unittest.main()
