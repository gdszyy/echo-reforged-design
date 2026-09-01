"""Deterministic step-zero fixture for the Packet 2 resident-action foundation."""

from __future__ import annotations

from dataclasses import dataclass

from .engine import EcosystemEngine
from .model import (
    default_world_step_config,
    migrate_world_step_config_to_resident_action_v4,
)
from .resident_action import build_resident_action_contract


EMPTY_RESIDENT_ACTION_FIXTURE_ID = "mcsk-resident-action-empty-v1"


@dataclass(frozen=True)
class EmptyResidentActionFixture:
    fixture_id: str
    engine: EcosystemEngine


def create_empty_resident_action_fixture(
    *, seed: int = 20260804, actor_count: int = 8
) -> EmptyResidentActionFixture:
    """Create an explicit v4 foundation with no behavior parameter packs."""

    config = migrate_world_step_config_to_resident_action_v4(
        default_world_step_config(seed=seed, actor_count=actor_count),
        resident_action_contract=build_resident_action_contract(
            parameter_packs=[]
        ),
    )
    return EmptyResidentActionFixture(
        fixture_id=EMPTY_RESIDENT_ACTION_FIXTURE_ID,
        engine=EcosystemEngine.create(config),
    )


__all__ = [
    "EMPTY_RESIDENT_ACTION_FIXTURE_ID",
    "EmptyResidentActionFixture",
    "create_empty_resident_action_fixture",
]
