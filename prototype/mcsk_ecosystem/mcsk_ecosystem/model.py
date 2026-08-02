"""Versioned configuration and deterministic initial mining-settlement slice."""

from __future__ import annotations

from copy import deepcopy
import re
from typing import Any, Mapping

from .canonical import keyed_u64, sha256_json
from .errors import ContractViolation


CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v1"
CIVILIZATION_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v2"
WORLD_STEP_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v3"
WORLD_STEP_RUNTIME_MODE = "world_step_v1"
GAME_READ_METADATA_SCHEMA_VERSION = "mcsk-game-scene-metadata-v1"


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
        schema_version == WORLD_STEP_CONFIG_SCHEMA_VERSION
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
        if schema_version == WORLD_STEP_CONFIG_SCHEMA_VERSION
        else legacy_rules
    )
    if set(rules) != expected_rules:
        raise ContractViolation(f"rules fields must be exact: {sorted(expected_rules)}")
    if any(not isinstance(value, int) or isinstance(value, bool) or value <= 0 for value in rules.values()):
        raise ContractViolation("every rule value must be a positive integer")
    if schema_version == WORLD_STEP_CONFIG_SCHEMA_VERSION:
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
        WORLD_STEP_CONFIG_SCHEMA_VERSION,
    }:
        from .civilization import validate_civilization_config

        validate_civilization_config(
            config["civilization"],
            actor_count=config["actor_count"],
            location_ids=location_ids,
            allow_empty_spaces=(
                schema_version == WORLD_STEP_CONFIG_SCHEMA_VERSION
            ),
        )
    if schema_version == WORLD_STEP_CONFIG_SCHEMA_VERSION:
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
        if config["schema_version"] == WORLD_STEP_CONFIG_SCHEMA_VERSION:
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
    if config["schema_version"] == WORLD_STEP_CONFIG_SCHEMA_VERSION:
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
    payload = {
        "config_hash": sha256_json(config),
        "rules_hash": sha256_json(config["rules"]),
        "actors": actors,
        "locations": deepcopy(config["locations"]),
        "accounts": accounts,
    }
    if config["schema_version"] in {
        CIVILIZATION_CONFIG_SCHEMA_VERSION,
        WORLD_STEP_CONFIG_SCHEMA_VERSION,
    }:
        from .civilization import build_civilization_initial_payload

        payload.update(build_civilization_initial_payload(config["civilization"], actors=actors, accounts=accounts))
    if config["schema_version"] == WORLD_STEP_CONFIG_SCHEMA_VERSION:
        payload["runtime_mode"] = config["runtime_mode"]
    return payload


def clone_config(config: Mapping[str, Any]) -> dict[str, Any]:
    validate_config(config)
    return deepcopy(dict(config))
