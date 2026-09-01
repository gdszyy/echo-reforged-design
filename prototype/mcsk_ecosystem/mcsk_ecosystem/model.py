"""Versioned configuration and deterministic initial mining-settlement slice."""

from __future__ import annotations

from copy import deepcopy
import re
from typing import Any, Mapping

from .canonical import keyed_u64, sha256_json
from .errors import ContractViolation
from .resident_action import (
    RESIDENT_ACTION_CONFIG_SCHEMA_VERSION,
    validate_resident_action_contract,
)
from .resident_agency import (
    RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
    pack_ref as agency_pack_ref,
    resolve_resident_agency_pack,
    validate_resident_agency_contract,
)
from .resident_adult import (
    PACK_KIND_INTEGRATION,
    RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
    resolve_resident_adult_packs,
    validate_resident_adult_contract,
)
from .resident_body import (
    BODY_RESOURCE_FIELDS,
    RESIDENT_BODY_CONFIG_SCHEMA_VERSION,
    resolve_resident_body_pack,
    validate_resident_body_contract,
)
from .resident_ecology import (
    ECOLOGY_RESOURCES,
    RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
    resolve_resident_ecology_pack,
    validate_resident_ecology_contract,
)
from .resident_learning import (
    PACK_KIND_INTEGRATION as PACK_KIND_LEARNING_INTEGRATION,
    RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
    pack_ref as learning_pack_ref,
    resolve_resident_learning_packs,
    validate_resident_learning_contract,
)
from .resident_relation import (
    PACK_KIND_INTEGRATION as PACK_KIND_RELATION_INTEGRATION,
    RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
    resolve_resident_relation_packs,
    validate_resident_relation_contract,
)
from .resident_coordination import (
    PACK_KIND_INTEGRATION as PACK_KIND_COORDINATION_INTEGRATION,
    RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
    resolve_resident_coordination_packs,
    validate_resident_coordination_contract,
)
from .resident_threat import (
    PACK_KIND_INTEGRATION as PACK_KIND_THREAT_INTEGRATION,
    RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
    pack_ref as threat_pack_ref,
    resolve_resident_threat_packs,
    validate_resident_threat_contract,
)
from .resident_parent import (
    RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
    materialize_resident_parent_calibration_contracts,
    materialize_resident_parent_initial_fixture,
    validate_resident_parent_initial_fixture_binding,
    validate_resident_parent_contract,
)
from .resident_information import (
    RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    validate_resident_information_contract,
)


CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v1"
CIVILIZATION_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v2"
WORLD_STEP_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v3"
WORLD_STEP_RUNTIME_MODE = "world_step_v1"
GAME_READ_METADATA_SCHEMA_VERSION = "mcsk-game-scene-metadata-v1"
WORLD_STEP_CONFIG_SCHEMA_VERSIONS = frozenset(
    {
        WORLD_STEP_CONFIG_SCHEMA_VERSION,
        RESIDENT_ACTION_CONFIG_SCHEMA_VERSION,
        RESIDENT_BODY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
        RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }
)


_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")
_GAME_READ_METADATA_FIELDS = {
    "schema_version",
    "scenes",
    "expression_presentations",
    "scripted_intent_driver_id",
    "intent_script_sha256",
}
_GAME_READ_SCENE_FIELDS = {"scene_id", "scene_type"}
_EXPRESSION_PRESENTATION_FIELDS = {
    "physical_form",
    "speech_act",
    "display_text",
    "emoji",
    "emotion_hint",
}


def default_config(*, seed: int = 20260721, actor_count: int = 20) -> dict[str, Any]:
    """Return a bounded local ecology configuration with no social outcome labels."""

    return {
        "schema_version": CONFIG_SCHEMA_VERSION,
        "seed": seed,
        "cycle_ticks": 100,
        "actor_count": actor_count,
        "locations": [
            {"location_id": "settlement", "name": "Stone Hollow", "neighbors": ["field", "mine", "outpost"]},
            {"location_id": "field", "name": "North Field", "neighbors": ["settlement", "river"]},
            {"location_id": "mine", "name": "Slate Mine", "neighbors": ["settlement"]},
            {"location_id": "river", "name": "River Bend", "neighbors": ["field", "outpost"]},
            {"location_id": "outpost", "name": "South Outpost", "neighbors": ["settlement", "river"]},
        ],
        "rules": {
            "maturity_age_ticks": 240,
            "maximum_age_ticks": 50000,
            "consume_interval_ticks": 60,
            "stress_death_threshold": 8,
            "birth_interval_ticks": 360,
            "birth_population_ceiling": max(24, actor_count + 6),
            "birth_store_food_minimum": 8,
            "birth_food_cost": 2,
            "environment_loss_interval_ticks": 97,
            "signal_ttl_ticks": 80,
            "source_memory_priority_u64": 6,
            "source_memory_activation_threshold_u64": 5,
            "candidate_limit": 16,
        },
        "resources": ["food", "ore", "marker"],
        "initial_stocks": {
            "capable_actor_food": 3,
            "dependent_actor_food": 1,
            "field_food": 20000,
            "outpost_environment_food": 8000,
            "mine_ore": 10000,
            "settlement_store_food": 400,
            "settlement_store_marker": 20,
            "outpost_store_food": 20,
            "outpost_store_marker": 5,
        },
        "source_identity_visible": True,
    }


def default_civilization_config(*, seed: int = 20260722, actor_count: int = 8) -> dict[str, Any]:
    """Return the baseline ecology with the optional physical civilization layer.

    The added section contains bodies, objects, carriers and individual
    interpretation profiles.  It intentionally contains no owner, permission,
    consensus, institution or recognizer result fields.
    """

    from .civilization import default_civilization_section

    config = default_config(seed=seed, actor_count=max(8, actor_count))
    config["schema_version"] = CIVILIZATION_CONFIG_SCHEMA_VERSION
    config["civilization"] = default_civilization_section(actor_count=config["actor_count"])
    return config


def default_world_step_config(*, seed: int = 20260722, actor_count: int = 8) -> dict[str, Any]:
    """Return the civilization slice with the opt-in World Step runtime gate."""

    config = default_civilization_config(seed=seed, actor_count=actor_count)
    config["schema_version"] = WORLD_STEP_CONFIG_SCHEMA_VERSION
    config["runtime_mode"] = WORLD_STEP_RUNTIME_MODE
    config["rules"].update(
        {
            "default_edge_work_u64": 100,
            "mobility_work_unit_u64": 50,
        }
    )
    config["game_read"] = {
        "schema_version": GAME_READ_METADATA_SCHEMA_VERSION,
        "scenes": [
            *[
                {
                    "scene_id": location["location_id"],
                    "scene_type": "persistent",
                }
                for location in config["locations"]
            ],
            *[
                {
                    "scene_id": space["space_id"],
                    "scene_type": "persistent",
                }
                for space in config["civilization"]["spaces"]
            ],
        ],
        "expression_presentations": [
            {
                "physical_form": "three-short-stone-taps",
                "speech_act": "request",
                "display_text": "Food is needed here.",
                "emoji": "🪨",
                "emotion_hint": "urgent",
            }
        ],
        "scripted_intent_driver_id": None,
        "intent_script_sha256": None,
    }
    return config


def migrate_world_step_config_to_resident_action_v4(
    config: Mapping[str, Any],
    *,
    resident_action_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Create a new step-zero v4 config from an exact v3 config.

    This is deliberately not an archive/state migration.  The supplied v3
    value is validated and left untouched; callers must provide the complete
    Packet 2 contract explicitly so no behavior values can appear by default.
    """

    validate_config(config)
    if config.get("schema_version") != WORLD_STEP_CONFIG_SCHEMA_VERSION:
        raise ContractViolation(
            "resident-action migration requires an exact config-v3 source"
        )
    validate_resident_action_contract(resident_action_contract)
    migrated = deepcopy(dict(config))
    migrated["schema_version"] = RESIDENT_ACTION_CONFIG_SCHEMA_VERSION
    migrated["resident_action"] = deepcopy(dict(resident_action_contract))
    validate_config(migrated)
    return migrated


def migrate_world_step_config_to_resident_body_v5(
    config: Mapping[str, Any],
    *,
    resident_body_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Create a new M3A reference run from an exact config-v3 source.

    v4 remains a frozen FOUNDATION_ONLY contract and is intentionally not an
    in-place migration source.  The caller supplies the complete body contract
    and every executable value; this function adds no parameter defaults.
    """

    validate_config(config)
    if config.get("schema_version") != WORLD_STEP_CONFIG_SCHEMA_VERSION:
        raise ContractViolation(
            "resident-body migration requires an exact config-v3 source"
        )
    actor_ids = [f"p{index:03d}" for index in range(config["actor_count"])]
    location_ids = [item["location_id"] for item in config["locations"]]
    validate_resident_body_contract(
        resident_body_contract,
        actor_ids=actor_ids,
        location_ids=location_ids,
        config_seed=config["seed"],
    )
    if not BODY_RESOURCE_FIELDS.issubset(config["resources"]):
        raise ContractViolation(
            "config-v5 requires explicit food/water/basic_care/thermal_support resources"
        )
    migrated = deepcopy(dict(config))
    migrated["schema_version"] = RESIDENT_BODY_CONFIG_SCHEMA_VERSION
    migrated["resident_body"] = deepcopy(dict(resident_body_contract))
    validate_config(migrated)
    return migrated


def migrate_world_step_config_to_resident_ecology_v6(
    config: Mapping[str, Any],
    *,
    resident_body_contract: Mapping[str, Any],
    resident_ecology_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Create a new M3B reference run from an exact config-v3 source.

    M3B embeds the frozen M3A body contract and adds an independent ecology
    registry.  Neither v4 nor v5 is downcast or mutated, and no ecology value
    is synthesized here.
    """

    validate_config(config)
    if config.get("schema_version") != WORLD_STEP_CONFIG_SCHEMA_VERSION:
        raise ContractViolation(
            "resident-ecology migration requires an exact config-v3 source"
        )
    actor_ids = [f"p{index:03d}" for index in range(config["actor_count"])]
    location_ids = [item["location_id"] for item in config["locations"]]
    validate_resident_body_contract(
        resident_body_contract,
        actor_ids=actor_ids,
        location_ids=location_ids,
        config_seed=config["seed"],
    )
    validate_resident_ecology_contract(
        resident_ecology_contract,
        location_ids=location_ids,
        resources=config["resources"],
        config_seed=config["seed"],
    )
    if not (BODY_RESOURCE_FIELDS | ECOLOGY_RESOURCES).issubset(
        config["resources"]
    ):
        raise ContractViolation(
            "config-v6 requires explicit body and ecology resources"
        )
    migrated = deepcopy(dict(config))
    migrated["schema_version"] = RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION
    migrated["resident_body"] = deepcopy(dict(resident_body_contract))
    migrated["resident_ecology"] = deepcopy(dict(resident_ecology_contract))
    validate_config(migrated)
    return migrated


def migrate_world_step_config_to_resident_agency_v7(
    config: Mapping[str, Any],
    *,
    resident_body_contract: Mapping[str, Any],
    resident_ecology_contract: Mapping[str, Any],
    resident_agency_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Create one opt-in M4A run from an exact config-v3 source."""

    validate_config(config)
    if config.get("schema_version") != WORLD_STEP_CONFIG_SCHEMA_VERSION:
        raise ContractViolation(
            "resident-agency migration requires an exact config-v3 source"
        )
    actor_ids = [f"p{index:03d}" for index in range(config["actor_count"])]
    location_ids = [item["location_id"] for item in config["locations"]]
    validate_resident_body_contract(
        resident_body_contract,
        actor_ids=actor_ids,
        location_ids=location_ids,
        config_seed=config["seed"],
    )
    validate_resident_ecology_contract(
        resident_ecology_contract,
        location_ids=location_ids,
        resources=config["resources"],
        config_seed=config["seed"],
    )
    validate_resident_agency_contract(
        resident_agency_contract,
        actor_ids=actor_ids,
        config_seed=config["seed"],
    )
    if not (BODY_RESOURCE_FIELDS | ECOLOGY_RESOURCES).issubset(config["resources"]):
        raise ContractViolation(
            "config-v7 requires explicit body and ecology resources"
        )
    migrated = deepcopy(dict(config))
    migrated["schema_version"] = RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION
    migrated["resident_body"] = deepcopy(dict(resident_body_contract))
    migrated["resident_ecology"] = deepcopy(dict(resident_ecology_contract))
    migrated["resident_agency"] = deepcopy(dict(resident_agency_contract))
    validate_config(migrated)
    return migrated


def migrate_resident_agency_config_to_resident_adult_v8(
    config: Mapping[str, Any],
    *,
    resident_adult_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Create one opt-in M4B run from an exact, validated config-v7 source."""

    validate_config(config)
    if config.get("schema_version") != RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION:
        raise ContractViolation(
            "resident-adult migration requires an exact config-v7 source"
        )
    dependent_count = max(2, min(4, config["actor_count"] // 5))
    actor_stages = {
        f"p{index:03d}": "dependent" if index < dependent_count else "capable"
        for index in range(config["actor_count"])
    }
    validate_resident_adult_contract(
        resident_adult_contract,
        actor_stages=actor_stages,
        config_seed=config["seed"],
    )
    selected_adult_packs = resolve_resident_adult_packs(resident_adult_contract)
    selected_agency_pack = resolve_resident_agency_pack(config["resident_agency"])
    upstream_ref = selected_adult_packs[PACK_KIND_INTEGRATION]["values"][
        "upstream_agency_pack_ref"
    ]
    if upstream_ref != agency_pack_ref(selected_agency_pack):
        raise ContractViolation(
            "resident-adult integration pack differs from the selected M4A pack"
        )
    migrated = deepcopy(dict(config))
    migrated["schema_version"] = RESIDENT_ADULT_CONFIG_SCHEMA_VERSION
    migrated["resident_adult"] = deepcopy(dict(resident_adult_contract))
    validate_config(migrated)
    return migrated


def migrate_resident_adult_config_to_resident_learning_v9(
    config: Mapping[str, Any],
    *,
    resident_learning_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Create one opt-in M5 run from an exact, validated config-v8 source."""

    validate_config(config)
    if config.get("schema_version") != RESIDENT_ADULT_CONFIG_SCHEMA_VERSION:
        raise ContractViolation(
            "resident-learning migration requires an exact config-v8 source"
        )
    validate_resident_learning_contract(
        resident_learning_contract, config_seed=config["seed"]
    )
    selected_learning_packs = resolve_resident_learning_packs(
        resident_learning_contract
    )
    selected_adult_packs = resolve_resident_adult_packs(config["resident_adult"])
    expected_adult_refs = {
        kind: {
            "pack_kind": kind,
            "pack_id": pack["pack_id"],
            "pack_version": pack["pack_version"],
            "packet_id": pack["packet_id"],
        }
        for kind, pack in selected_adult_packs.items()
    }
    if selected_learning_packs[PACK_KIND_LEARNING_INTEGRATION]["values"][
        "upstream_adult_pack_refs"
    ] != expected_adult_refs:
        raise ContractViolation(
            "resident-learning integration pack differs from selected M4B packs"
        )
    migrated = deepcopy(dict(config))
    migrated["schema_version"] = RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION
    migrated["resident_learning"] = deepcopy(dict(resident_learning_contract))
    validate_config(migrated)
    return migrated


def migrate_resident_learning_config_to_resident_relation_v10(
    config: Mapping[str, Any],
    *,
    resident_relation_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Create one opt-in M6 run from an exact, validated config-v9 source."""

    validate_config(config)
    if config.get("schema_version") != RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION:
        raise ContractViolation(
            "resident-relation migration requires an exact config-v9 source"
        )
    validate_resident_relation_contract(
        resident_relation_contract,
        config_seed=resident_relation_contract["execution"]["seed"],
    )
    selected_relation_packs = resolve_resident_relation_packs(
        resident_relation_contract
    )
    selected_learning_packs = resolve_resident_learning_packs(
        config["resident_learning"]
    )
    expected_learning_refs = {
        kind: learning_pack_ref(pack)
        for kind, pack in selected_learning_packs.items()
    }
    if selected_relation_packs[PACK_KIND_RELATION_INTEGRATION]["values"][
        "upstream_learning_pack_refs"
    ] != expected_learning_refs:
        raise ContractViolation(
            "resident-relation integration pack differs from selected M5 packs"
        )
    migrated = deepcopy(dict(config))
    migrated["schema_version"] = RESIDENT_RELATION_CONFIG_SCHEMA_VERSION
    migrated["resident_relation"] = deepcopy(dict(resident_relation_contract))
    validate_config(migrated)
    return migrated


def migrate_resident_relation_config_to_resident_threat_v11(
    config: Mapping[str, Any],
    *,
    resident_threat_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Create one opt-in M7A run from an exact, validated config-v10 source."""

    validate_config(config)
    if config.get("schema_version") != RESIDENT_RELATION_CONFIG_SCHEMA_VERSION:
        raise ContractViolation(
            "resident-threat migration requires an exact config-v10 source"
        )
    validate_resident_threat_contract(
        resident_threat_contract,
        config_seed=resident_threat_contract["execution"]["seed"],
    )
    selected_threat_packs = resolve_resident_threat_packs(
        resident_threat_contract
    )
    selected_relation_packs = resolve_resident_relation_packs(
        config["resident_relation"]
    )
    expected_relation_refs = {
        kind: threat_pack_ref(pack)
        for kind, pack in selected_relation_packs.items()
    }
    if selected_threat_packs[PACK_KIND_THREAT_INTEGRATION]["values"][
        "upstream_relation_pack_refs"
    ] != expected_relation_refs:
        raise ContractViolation(
            "resident-threat integration pack differs from selected M6 packs"
        )
    migrated = deepcopy(dict(config))
    migrated["schema_version"] = RESIDENT_THREAT_CONFIG_SCHEMA_VERSION
    migrated["resident_threat"] = deepcopy(dict(resident_threat_contract))
    validate_config(migrated)
    return migrated


def migrate_resident_relation_config_to_resident_coordination_v12(
    config: Mapping[str, Any],
    *,
    resident_coordination_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Create one opt-in M7B run from an exact, validated config-v10 source."""

    validate_config(config)
    if config.get("schema_version") != RESIDENT_RELATION_CONFIG_SCHEMA_VERSION:
        raise ContractViolation(
            "resident-coordination migration requires an exact config-v10 source"
        )
    validate_resident_coordination_contract(
        resident_coordination_contract,
        config_seed=resident_coordination_contract["execution"]["seed"],
    )
    selected_coordination_packs = resolve_resident_coordination_packs(
        resident_coordination_contract
    )
    selected_relation_packs = resolve_resident_relation_packs(
        config["resident_relation"]
    )
    expected_relation_refs = {
        kind: {
            "pack_kind": str(pack["pack_kind"]),
            "pack_id": str(pack["pack_id"]),
            "pack_version": str(pack["pack_version"]),
            "packet_id": str(pack["packet_id"]),
        }
        for kind, pack in selected_relation_packs.items()
    }
    if selected_coordination_packs[PACK_KIND_COORDINATION_INTEGRATION]["values"][
        "upstream_relation_pack_refs"
    ] != expected_relation_refs:
        raise ContractViolation(
            "resident-coordination integration pack differs from selected M6 packs"
        )
    migrated = deepcopy(dict(config))
    migrated["schema_version"] = RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION
    migrated["resident_coordination"] = deepcopy(
        dict(resident_coordination_contract)
    )
    validate_config(migrated)
    return migrated


def migrate_resident_relation_config_to_resident_parent_v13(
    config: Mapping[str, Any],
    *,
    resident_threat_contract: Mapping[str, Any],
    resident_coordination_contract: Mapping[str, Any],
    resident_parent_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Create the non-downcast M7A+M7B parent lineage from exact config-v10."""

    validate_config(config)
    if config.get("schema_version") != RESIDENT_RELATION_CONFIG_SCHEMA_VERSION:
        raise ContractViolation(
            "resident parent migration requires an exact config-v10 source"
        )
    validate_resident_parent_contract(
        resident_parent_contract,
        config_seed=config["seed"],
        resident_threat_contract=resident_threat_contract,
        resident_coordination_contract=resident_coordination_contract,
    )
    migrated = deepcopy(dict(config))
    if resident_parent_contract["calibration_overlay"] is not None:
        materialized = materialize_resident_parent_calibration_contracts(
            resident_parent_contract=resident_parent_contract,
            resident_body_contract=migrated["resident_body"],
            resident_ecology_contract=migrated["resident_ecology"],
            resident_agency_contract=migrated["resident_agency"],
            resident_adult_contract=migrated["resident_adult"],
            resident_learning_contract=migrated["resident_learning"],
        )
        migrated.update(materialized)
        migrated["civilization"] = materialize_resident_parent_initial_fixture(
            resident_parent_contract,
            migrated["civilization"],
        )
    migrated["schema_version"] = RESIDENT_PARENT_CONFIG_SCHEMA_VERSION
    migrated["resident_threat"] = deepcopy(dict(resident_threat_contract))
    migrated["resident_coordination"] = deepcopy(
        dict(resident_coordination_contract)
    )
    migrated["resident_parent"] = deepcopy(dict(resident_parent_contract))
    validate_config(migrated)
    return migrated


def migrate_resident_parent_config_to_information_v14(
    config: Mapping[str, Any],
    *,
    resident_information_contract: Mapping[str, Any],
) -> dict[str, Any]:
    """Add P1 only to one exact config-v13 parent world."""

    validate_config(config)
    if config.get("schema_version") != RESIDENT_PARENT_CONFIG_SCHEMA_VERSION:
        raise ContractViolation(
            "resident information migration requires an exact config-v13 source"
        )
    validate_resident_information_contract(
        resident_information_contract,
        resident_parent_contract=config["resident_parent"],
    )
    migrated = deepcopy(dict(config))
    migrated["schema_version"] = RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION
    migrated["resident_information"] = deepcopy(
        dict(resident_information_contract)
    )
    validate_config(migrated)
    return migrated


def _validate_game_read_metadata(
    value: Any,
    *,
    location_ids: list[str],
    civilization_spaces: Any,
) -> None:
    if not isinstance(value, Mapping) or set(value) != _GAME_READ_METADATA_FIELDS:
        raise ContractViolation(
            f"game_read fields must be exact: {sorted(_GAME_READ_METADATA_FIELDS)}"
        )
    if value["schema_version"] != GAME_READ_METADATA_SCHEMA_VERSION:
        raise ContractViolation(
            f"game_read schema_version must be {GAME_READ_METADATA_SCHEMA_VERSION!r}"
        )
    scenes = value["scenes"]
    if not isinstance(scenes, list):
        raise ContractViolation("game_read scenes must be a list")
    scene_ids: list[str] = []
    for scene in scenes:
        if not isinstance(scene, Mapping) or set(scene) != _GAME_READ_SCENE_FIELDS:
            raise ContractViolation("game_read scene fields are invalid")
        if not isinstance(scene["scene_id"], str) or not scene["scene_id"]:
            raise ContractViolation("game_read scene ID is invalid")
        if scene["scene_type"] not in {"persistent", "route"}:
            raise ContractViolation("game_read scene type is invalid")
        scene_ids.append(scene["scene_id"])
    if len(scene_ids) != len(set(scene_ids)):
        raise ContractViolation("game_read scene IDs must be unique")
    space_ids = (
        [
            space["space_id"]
            for space in civilization_spaces
            if isinstance(space, Mapping) and isinstance(space.get("space_id"), str)
        ]
        if isinstance(civilization_spaces, list)
        else []
    )
    expected_scene_ids = set(location_ids) | set(space_ids)
    if set(scene_ids) != expected_scene_ids or len(scene_ids) != len(expected_scene_ids):
        raise ContractViolation(
            "game_read scenes must exactly cover config locations and civilization spaces"
        )

    presentations = value["expression_presentations"]
    if not isinstance(presentations, list):
        raise ContractViolation("game_read expression presentations must be a list")
    physical_forms: list[str] = []
    for presentation in presentations:
        if (
            not isinstance(presentation, Mapping)
            or set(presentation) != _EXPRESSION_PRESENTATION_FIELDS
        ):
            raise ContractViolation("game_read expression presentation fields are invalid")
        if not all(
            isinstance(presentation[field], str) and presentation[field]
            for field in _EXPRESSION_PRESENTATION_FIELDS
        ):
            raise ContractViolation(
                "game_read expression presentation values must be non-empty strings"
            )
        physical_forms.append(presentation["physical_form"])
    if len(physical_forms) != len(set(physical_forms)):
        raise ContractViolation(
            "game_read expression presentation physical_form values must be unique"
        )

    driver_id = value["scripted_intent_driver_id"]
    script_hash = value["intent_script_sha256"]
    if driver_id is None:
        if script_hash is not None:
            raise ContractViolation(
                "intent_script_sha256 must be null when no scripted driver is configured"
            )
    else:
        if not isinstance(driver_id, str) or not driver_id:
            raise ContractViolation("scripted_intent_driver_id is invalid")
        if (
            not isinstance(script_hash, str)
            or _SHA256_PATTERN.fullmatch(script_hash) is None
        ):
            raise ContractViolation("intent_script_sha256 must be a lowercase sha256")


def validate_config(config: Mapping[str, Any]) -> None:
    required = {
        "schema_version",
        "seed",
        "cycle_ticks",
        "actor_count",
        "locations",
        "rules",
        "resources",
        "initial_stocks",
        "source_identity_visible",
    }
    schema_version = config.get("schema_version")
    expected_by_schema = {
        CONFIG_SCHEMA_VERSION: required,
        CIVILIZATION_CONFIG_SCHEMA_VERSION: required | {"civilization"},
        WORLD_STEP_CONFIG_SCHEMA_VERSION: required
        | {"civilization", "runtime_mode", "game_read"},
        RESIDENT_ACTION_CONFIG_SCHEMA_VERSION: required
        | {
            "civilization",
            "runtime_mode",
            "game_read",
            "resident_action",
        },
        RESIDENT_BODY_CONFIG_SCHEMA_VERSION: required
        | {
            "civilization",
            "runtime_mode",
            "game_read",
            "resident_body",
        },
        RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION: required
        | {
            "civilization",
            "runtime_mode",
            "game_read",
            "resident_body",
            "resident_ecology",
        },
        RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION: required
        | {
            "civilization",
            "runtime_mode",
            "game_read",
            "resident_body",
            "resident_ecology",
            "resident_agency",
        },
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION: required
        | {
            "civilization",
            "runtime_mode",
            "game_read",
            "resident_body",
            "resident_ecology",
            "resident_agency",
            "resident_adult",
        },
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION: required
        | {
            "civilization",
            "runtime_mode",
            "game_read",
            "resident_body",
            "resident_ecology",
            "resident_agency",
            "resident_adult",
            "resident_learning",
        },
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION: required
        | {
            "civilization",
            "runtime_mode",
            "game_read",
            "resident_body",
            "resident_ecology",
            "resident_agency",
            "resident_adult",
            "resident_learning",
            "resident_relation",
        },
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION: required
        | {
            "civilization",
            "runtime_mode",
            "game_read",
            "resident_body",
            "resident_ecology",
            "resident_agency",
            "resident_adult",
            "resident_learning",
            "resident_relation",
            "resident_threat",
        },
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION: required
        | {
            "civilization",
            "runtime_mode",
            "game_read",
            "resident_body",
            "resident_ecology",
            "resident_agency",
            "resident_adult",
            "resident_learning",
            "resident_relation",
            "resident_coordination",
        },
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION: required
        | {
            "civilization",
            "runtime_mode",
            "game_read",
            "resident_body",
            "resident_ecology",
            "resident_agency",
            "resident_adult",
            "resident_learning",
            "resident_relation",
            "resident_threat",
            "resident_coordination",
            "resident_parent",
        },
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION: required
        | {
            "civilization",
            "runtime_mode",
            "game_read",
            "resident_body",
            "resident_ecology",
            "resident_agency",
            "resident_adult",
            "resident_learning",
            "resident_relation",
            "resident_threat",
            "resident_coordination",
            "resident_parent",
            "resident_information",
        },
    }
    expected = expected_by_schema.get(
        schema_version,
        required | {"civilization"},
    )
    if set(config) != expected:
        raise ContractViolation(f"config fields must be exact: {sorted(expected)}")
    if schema_version not in expected_by_schema:
        raise ContractViolation("unsupported ecosystem config")
    if (
        schema_version in WORLD_STEP_CONFIG_SCHEMA_VERSIONS
        and config["runtime_mode"] != WORLD_STEP_RUNTIME_MODE
    ):
        raise ContractViolation(
            f"runtime_mode must be {WORLD_STEP_RUNTIME_MODE!r}"
        )
    for field in ("seed", "cycle_ticks", "actor_count"):
        value = config[field]
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise ContractViolation(f"{field} must be a positive integer")
    if config["actor_count"] < 2:
        raise ContractViolation("at least two actors are required")
    location_ids = [item["location_id"] for item in config["locations"]]
    if len(location_ids) != len(set(location_ids)) or not location_ids:
        raise ContractViolation("locations must have unique IDs")
    for location in config["locations"]:
        if set(location) != {"location_id", "name", "neighbors"}:
            raise ContractViolation("location fields are invalid")
        if any(neighbor not in location_ids for neighbor in location["neighbors"]):
            raise ContractViolation("location neighbor is unknown")
    if not isinstance(config["source_identity_visible"], bool):
        raise ContractViolation("source_identity_visible must be boolean")
    resources = config["resources"]
    if not isinstance(resources, list) or len(resources) != len(set(resources)) or not resources:
        raise ContractViolation("resources must be a unique non-empty list")
    expected_stocks = {
        "capable_actor_food",
        "dependent_actor_food",
        "field_food",
        "outpost_environment_food",
        "mine_ore",
        "settlement_store_food",
        "settlement_store_marker",
        "outpost_store_food",
        "outpost_store_marker",
    }
    stocks = config["initial_stocks"]
    if not isinstance(stocks, Mapping) or set(stocks) != expected_stocks:
        raise ContractViolation(f"initial_stocks fields must be exact: {sorted(expected_stocks)}")
    if any(not isinstance(value, int) or isinstance(value, bool) or value < 0 for value in stocks.values()):
        raise ContractViolation("initial stock values must be non-negative integers")
    rules = config["rules"]
    legacy_rules = {
        "maturity_age_ticks",
        "maximum_age_ticks",
        "consume_interval_ticks",
        "stress_death_threshold",
        "birth_interval_ticks",
        "birth_population_ceiling",
        "birth_store_food_minimum",
        "birth_food_cost",
        "environment_loss_interval_ticks",
        "signal_ttl_ticks",
        "source_memory_priority_u64",
        "source_memory_activation_threshold_u64",
        "candidate_limit",
    }
    world_step_rules = legacy_rules | {
        "default_edge_work_u64",
        "mobility_work_unit_u64",
    }
    expected_rules = (
        world_step_rules
        if schema_version in WORLD_STEP_CONFIG_SCHEMA_VERSIONS
        else legacy_rules
    )
    if set(rules) != expected_rules:
        raise ContractViolation(f"rules fields must be exact: {sorted(expected_rules)}")
    if any(not isinstance(value, int) or isinstance(value, bool) or value <= 0 for value in rules.values()):
        raise ContractViolation("every rule value must be a positive integer")
    if schema_version in WORLD_STEP_CONFIG_SCHEMA_VERSIONS:
        from .movement import MAX_U64

        for field in ("default_edge_work_u64", "mobility_work_unit_u64"):
            if rules[field] > MAX_U64:
                raise ContractViolation(f"{field} must fit in u64")
    if rules["maturity_age_ticks"] >= rules["maximum_age_ticks"]:
        raise ContractViolation("maturity must precede maximum age")
    if rules["source_memory_activation_threshold_u64"] > rules["source_memory_priority_u64"]:
        raise ContractViolation("the default source memory must be able to reach its activation threshold")
    if schema_version in {
        CIVILIZATION_CONFIG_SCHEMA_VERSION,
        *WORLD_STEP_CONFIG_SCHEMA_VERSIONS,
    }:
        from .civilization import validate_civilization_config

        validate_civilization_config(
            config["civilization"],
            actor_count=config["actor_count"],
            location_ids=location_ids,
            allow_empty_spaces=(
                schema_version in WORLD_STEP_CONFIG_SCHEMA_VERSIONS
            ),
        )
    if schema_version in WORLD_STEP_CONFIG_SCHEMA_VERSIONS:
        _validate_game_read_metadata(
            config["game_read"],
            location_ids=location_ids,
            civilization_spaces=config["civilization"]["spaces"],
        )
        stock_location_requirements = {
            "field_food": "field",
            "outpost_environment_food": "outpost",
            "mine_ore": "mine",
            "settlement_store_food": "settlement",
            "settlement_store_marker": "settlement",
            "outpost_store_food": "outpost",
            "outpost_store_marker": "outpost",
        }
        for stock_field, location_id in stock_location_requirements.items():
            if stocks[stock_field] > 0 and location_id not in location_ids:
                raise ContractViolation(
                    f"positive {stock_field} requires location {location_id!r}"
                )
    if schema_version == RESIDENT_ACTION_CONFIG_SCHEMA_VERSION:
        validate_resident_action_contract(config["resident_action"])
    if schema_version in {
        RESIDENT_BODY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
        RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        if not BODY_RESOURCE_FIELDS.issubset(resources):
            raise ContractViolation(
                "config-v5 requires explicit food/water/basic_care/thermal_support resources"
            )
        validate_resident_body_contract(
            config["resident_body"],
            actor_ids=[f"p{index:03d}" for index in range(config["actor_count"])],
            location_ids=location_ids,
            config_seed=config["seed"],
        )
        for pack in config["resident_body"]["parameter_registry"]["packs"]:
            if (
                pack["values"]["death_thresholds"]["age_at_or_above_ticks"]
                != rules["maximum_age_ticks"]
            ):
                raise ContractViolation(
                    "every body pack age-death threshold must equal the explicit config rule"
                )
            for actor_id, profile in pack["values"]["actor_profiles"].items():
                if (
                    profile["base_capabilities"]["carry_capacity_u64"]
                    != config["civilization"]["actor_capacities"][actor_id]
                ):
                    raise ContractViolation(
                        "body base carry capacity must equal the explicit civilization body capacity"
                    )
    if schema_version in {
        RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
        RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        if not (BODY_RESOURCE_FIELDS | ECOLOGY_RESOURCES).issubset(resources):
            raise ContractViolation(
                "config-v6 requires explicit body and ecology resources"
            )
        validate_resident_ecology_contract(
            config["resident_ecology"],
            location_ids=location_ids,
            resources=resources,
            config_seed=config["seed"],
        )
        for body_pack in config["resident_body"]["parameter_registry"]["packs"]:
            if any(
                environment["thermal_delta_i64"] != 0
                for environment in body_pack["values"]["environment_by_location"].values()
            ):
                raise ContractViolation(
                    "config-v6 body environment thermal deltas must be zero; ecology owns location exposure"
                )
    if schema_version in {
        RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        validate_resident_agency_contract(
            config["resident_agency"],
            actor_ids=[f"p{index:03d}" for index in range(config["actor_count"])],
            config_seed=config["seed"],
        )
    if schema_version in {
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        dependent_count = max(2, min(4, config["actor_count"] // 5))
        actor_stages = {
            f"p{index:03d}": "dependent" if index < dependent_count else "capable"
            for index in range(config["actor_count"])
        }
        validate_resident_adult_contract(
            config["resident_adult"],
            actor_stages=actor_stages,
            config_seed=config["seed"],
        )
        selected_adult_packs = resolve_resident_adult_packs(
            config["resident_adult"]
        )
        if selected_adult_packs[PACK_KIND_INTEGRATION]["values"][
            "upstream_agency_pack_ref"
        ] != agency_pack_ref(resolve_resident_agency_pack(config["resident_agency"])):
            raise ContractViolation(
                "config-v8 adult integration must reference its selected M4A pack"
            )
    if schema_version in {
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        validate_resident_learning_contract(
            config["resident_learning"], config_seed=config["seed"]
        )
        selected_learning_packs = resolve_resident_learning_packs(
            config["resident_learning"]
        )
        expected_adult_refs = {
            kind: {
                "pack_kind": kind,
                "pack_id": pack["pack_id"],
                "pack_version": pack["pack_version"],
                "packet_id": pack["packet_id"],
            }
            for kind, pack in selected_adult_packs.items()
        }
        if selected_learning_packs[PACK_KIND_LEARNING_INTEGRATION]["values"][
            "upstream_adult_pack_refs"
        ] != expected_adult_refs:
            raise ContractViolation(
                "config-v9 learning integration must reference selected M4B packs"
            )
    if schema_version in {
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        validate_resident_relation_contract(
            config["resident_relation"], config_seed=config["seed"]
        )
        selected_relation_packs = resolve_resident_relation_packs(
            config["resident_relation"]
        )
        expected_learning_refs = {
            kind: learning_pack_ref(pack)
            for kind, pack in selected_learning_packs.items()
        }
        if selected_relation_packs[PACK_KIND_RELATION_INTEGRATION]["values"][
            "upstream_learning_pack_refs"
        ] != expected_learning_refs:
            raise ContractViolation(
                "config-v10 relation integration must reference selected M5 packs"
            )
    if schema_version in {
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        validate_resident_threat_contract(
            config["resident_threat"], config_seed=config["seed"]
        )
        selected_threat_packs = resolve_resident_threat_packs(
            config["resident_threat"]
        )
        expected_relation_refs = {
            kind: threat_pack_ref(pack)
            for kind, pack in selected_relation_packs.items()
        }
        if selected_threat_packs[PACK_KIND_THREAT_INTEGRATION]["values"][
            "upstream_relation_pack_refs"
        ] != expected_relation_refs:
            raise ContractViolation(
                "config-v11 threat integration must reference selected M6 packs"
            )
    if schema_version in {
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        validate_resident_coordination_contract(
            config["resident_coordination"], config_seed=config["seed"]
        )
        selected_coordination_packs = resolve_resident_coordination_packs(
            config["resident_coordination"]
        )
        expected_relation_refs = {
            kind: {
                "pack_kind": str(pack["pack_kind"]),
                "pack_id": str(pack["pack_id"]),
                "pack_version": str(pack["pack_version"]),
                "packet_id": str(pack["packet_id"]),
            }
            for kind, pack in selected_relation_packs.items()
        }
        if selected_coordination_packs[PACK_KIND_COORDINATION_INTEGRATION][
            "values"
        ]["upstream_relation_pack_refs"] != expected_relation_refs:
            raise ContractViolation(
                "config-v12 coordination integration must reference selected M6 packs"
            )
    if schema_version in {
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        validate_resident_parent_contract(
            config["resident_parent"],
            config_seed=config["seed"],
            resident_threat_contract=config["resident_threat"],
            resident_coordination_contract=config["resident_coordination"],
            resident_body_contract=config["resident_body"],
            resident_ecology_contract=config["resident_ecology"],
            resident_agency_contract=config["resident_agency"],
            resident_adult_contract=config["resident_adult"],
            resident_learning_contract=config["resident_learning"],
            require_materialized_calibration=(
                config["resident_parent"]["calibration_overlay"] is not None
            ),
        )
        validate_resident_parent_initial_fixture_binding(
            config["resident_parent"], config["civilization"]
        )
    if schema_version == RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION:
        validate_resident_information_contract(
            config["resident_information"],
            resident_parent_contract=config["resident_parent"],
        )


def build_initial_payload(config: Mapping[str, Any]) -> dict[str, Any]:
    validate_config(config)
    seed = config["seed"]
    resources = list(config["resources"])
    stocks = config["initial_stocks"]
    actors: list[dict[str, Any]] = []
    accounts: list[dict[str, Any]] = []
    location_cycle = ["settlement", "settlement", "field", "mine", "outpost"]
    dependent_count = max(2, min(4, config["actor_count"] // 5))
    for index in range(config["actor_count"]):
        actor_id = f"p{index:03d}"
        if index < dependent_count:
            # Keep the declared stage physically consistent even in compact
            # experiment configurations with a short maturity horizon.
            initial_age = min(index * 55, config["rules"]["maturity_age_ticks"] - 1)
            stage = "dependent"
            location_id = "settlement"
        else:
            maturity = config["rules"]["maturity_age_ticks"]
            # Seed the baseline in the earlier third of capable life so a
            # 10,000-tick acceptance run is a living ecology rather than a
            # clock that continues after every initial body has aged out.
            available_age_span = max(1, (config["rules"]["maximum_age_ticks"] - maturity) // 3)
            initial_age = maturity + (keyed_u64(seed, "initial-age", actor_id) % available_age_span)
            stage = "capable"
            location_id = location_cycle[index % len(location_cycle)]
        account_id = f"acct:{actor_id}"
        actor = {
            "actor_id": actor_id,
            "display_name": f"Resident {index + 1:02d}",
            "birth_tick": 0,
            "initial_age_ticks": initial_age,
            "stage": stage,
            "alive": True,
            "death_tick": None,
            "death_reason": None,
            "location_id": location_id,
            "account_id": account_id,
            "stress": 0,
            "last_consumed_tick": 0,
            "mobility_u64": 2 if stage == "capable" else 1,
            "carry_capacity_u64": 3 if stage == "capable" else 1,
        }
        if config["schema_version"] in WORLD_STEP_CONFIG_SCHEMA_VERSIONS:
            actor["pending_move"] = None
        actors.append(actor)
        balances = {resource: 0 for resource in resources}
        balances["food"] = (
            stocks["capable_actor_food"] if stage == "capable" else stocks["dependent_actor_food"]
        )
        accounts.append(
            {
                "account_id": account_id,
                "account_kind": "actor",
                "owner_id": actor_id,
                "location_id": location_id,
                "balances": balances,
            }
        )

    def account(account_id: str, kind: str, owner_id: str, location_id: str | None, **balances: int) -> dict[str, Any]:
        complete = {resource: 0 for resource in resources}
        complete.update(balances)
        return {
            "account_id": account_id,
            "account_kind": kind,
            "owner_id": owner_id,
            "location_id": location_id,
            "balances": complete,
        }

    configured_location_ids = {
        location["location_id"] for location in config["locations"]
    }
    ambient_accounts = [
        account("env:field", "environment", "field", "field", food=stocks["field_food"]),
        account(
            "env:outpost",
            "environment",
            "outpost",
            "outpost",
            food=stocks["outpost_environment_food"],
        ),
        account("env:mine", "environment", "mine", "mine", ore=stocks["mine_ore"]),
        account(
            "store:settlement",
            "location",
            "settlement",
            "settlement",
            food=stocks["settlement_store_food"],
            marker=stocks["settlement_store_marker"],
        ),
        account(
            "store:outpost",
            "location",
            "outpost",
            "outpost",
            food=stocks["outpost_store_food"],
            marker=stocks["outpost_store_marker"],
        ),
    ]
    if config["schema_version"] in WORLD_STEP_CONFIG_SCHEMA_VERSIONS:
        accounts.extend(
            item
            for item in ambient_accounts
            if item["location_id"] in configured_location_ids
        )
    else:
        accounts.extend(ambient_accounts)
    accounts.extend(
        [
            account("sink:consumed", "sink", "consumed", None),
            account("sink:loss", "sink", "loss", None),
            account("sink:transformed", "sink", "transformed", None),
        ]
    )
    if config["schema_version"] in {
        RESIDENT_BODY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
        RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        selected_pack = resolve_resident_body_pack(config["resident_body"])
        profiles = selected_pack["values"]["actor_profiles"]
        accounts_by_id = {item["account_id"]: item for item in accounts}
        for actor in actors:
            actor_id = actor["actor_id"]
            profile = profiles[actor_id]
            if profile["initial_channels"]["age_ticks"] != actor["initial_age_ticks"]:
                raise ContractViolation(
                    f"body profile age must equal config-derived initial age: {actor_id}"
                )
            expected_food = (
                stocks["capable_actor_food"]
                if actor["stage"] == "capable"
                else stocks["dependent_actor_food"]
            )
            if profile["initial_body_resources"]["food"] != expected_food:
                raise ContractViolation(
                    f"body profile food must equal the explicit legacy stock field: {actor_id}"
                )
            actor["carry_capacity_u64"] = profile["base_capabilities"][
                "carry_capacity_u64"
            ]
            account_record = accounts_by_id[actor["account_id"]]
            for resource, amount in profile["initial_body_resources"].items():
                account_record["balances"][resource] = amount
    if config["schema_version"] in {
        RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
        RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        selected_ecology_pack = resolve_resident_ecology_pack(
            config["resident_ecology"]
        )
        account_ids = {item["account_id"] for item in accounts}
        for source in selected_ecology_pack["values"]["sources"]:
            if source["account_id"] in account_ids:
                raise ContractViolation(
                    f"ecology source account duplicates an initialized account: {source['account_id']}"
                )
            accounts.append(
                account(
                    source["account_id"],
                    "environment",
                    source["source_id"],
                    source["location_id"],
                    **{source["resource"]: source["initial_amount_u64"]},
                )
            )
            account_ids.add(source["account_id"])
    payload = {
        "config_hash": sha256_json(config),
        "rules_hash": sha256_json(config["rules"]),
        "actors": actors,
        "locations": deepcopy(config["locations"]),
        "accounts": accounts,
    }
    if config["schema_version"] in {
        CIVILIZATION_CONFIG_SCHEMA_VERSION,
        *WORLD_STEP_CONFIG_SCHEMA_VERSIONS,
    }:
        from .civilization import build_civilization_initial_payload

        payload.update(build_civilization_initial_payload(config["civilization"], actors=actors, accounts=accounts))
    if config["schema_version"] in WORLD_STEP_CONFIG_SCHEMA_VERSIONS:
        payload["runtime_mode"] = config["runtime_mode"]
    if config["schema_version"] == RESIDENT_ACTION_CONFIG_SCHEMA_VERSION:
        payload["resident_action"] = deepcopy(config["resident_action"])
    if config["schema_version"] in {
        RESIDENT_BODY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
        RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        payload["resident_body"] = deepcopy(config["resident_body"])
    if config["schema_version"] in {
        RESIDENT_ECOLOGY_CONFIG_SCHEMA_VERSION,
        RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        payload["resident_ecology"] = deepcopy(config["resident_ecology"])
    if config["schema_version"] in {
        RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        payload["resident_agency"] = deepcopy(config["resident_agency"])
    if config["schema_version"] in {
        RESIDENT_ADULT_CONFIG_SCHEMA_VERSION,
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        payload["resident_adult"] = deepcopy(config["resident_adult"])
    if config["schema_version"] in {
        RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION,
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        payload["resident_learning"] = deepcopy(config["resident_learning"])
    if config["schema_version"] in {
        RESIDENT_RELATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        payload["resident_relation"] = deepcopy(config["resident_relation"])
    if config["schema_version"] in {
        RESIDENT_THREAT_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        payload["resident_threat"] = deepcopy(config["resident_threat"])
    if config["schema_version"] in {
        RESIDENT_COORDINATION_CONFIG_SCHEMA_VERSION,
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        payload["resident_coordination"] = deepcopy(
            config["resident_coordination"]
        )
    if config["schema_version"] in {
        RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
        RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    }:
        payload["resident_parent"] = deepcopy(config["resident_parent"])
    if config["schema_version"] == RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION:
        payload["resident_information"] = deepcopy(
            config["resident_information"]
        )
    return payload


def clone_config(config: Mapping[str, Any]) -> dict[str, Any]:
    validate_config(config)
    return deepcopy(dict(config))
