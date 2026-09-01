"""Eight-resident parent fixture combining qualified M7A and M7B contracts."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from .engine import EcosystemEngine
from .model import (
    migrate_resident_relation_config_to_resident_parent_v13,
    validate_config,
)
from .resident_body import (
    CALIBRATION_MODE,
    HOLDOUT_MODE,
    require_holdout_fixture_authorization,
)
from .resident_coordination_fixture import create_resident_coordination_fixture
from .resident_parent import (
    build_resident_parent_calibration_overlay,
    build_resident_parent_contract,
)
from .resident_relation import RESIDENT_RELATION_CONFIG_SCHEMA_VERSION
from .resident_threat_fixture import create_resident_threat_fixture


CALIBRATION_FIXTURE_ID = "mcsk-resident-parent-calibration-v1"
HOLDOUT_FIXTURE_ID = "mcsk-resident-parent-holdout-v1"
FOCUS_ACTOR_IDS = tuple(f"p{index:03d}" for index in range(8))


@dataclass(frozen=True)
class ResidentParentFixture:
    fixture_id: str
    mode: str
    focus_actor_ids: tuple[str, ...]
    engine: EcosystemEngine


def create_resident_parent_fixture(
    *, mode: str = CALIBRATION_MODE, authorize_holdout: bool = False
) -> ResidentParentFixture:
    """Build config-v13 from one exact M6 base and both source contracts."""

    if mode not in {CALIBRATION_MODE, HOLDOUT_MODE}:
        raise ValueError("resident parent fixture mode is unknown")
    require_holdout_fixture_authorization(
        mode=mode, authorize_holdout=authorize_holdout
    )
    threat_fixture = create_resident_threat_fixture(
        mode=mode, authorize_holdout=authorize_holdout
    )
    coordination_fixture = create_resident_coordination_fixture(
        mode=mode, authorize_holdout=authorize_holdout
    )

    # Recover the exact M6 source from M7A's opt-in config.  Its explicit
    # practice-staff scenario input is retained; only the M7A envelope is
    # removed before the parent migration reattaches both content-hashed
    # source contracts under the v13 lineage.
    base_config = deepcopy(threat_fixture.engine.config)
    threat_contract = deepcopy(base_config.pop("resident_threat"))
    base_config["schema_version"] = RESIDENT_RELATION_CONFIG_SCHEMA_VERSION
    validate_config(base_config)
    coordination_contract = deepcopy(
        coordination_fixture.engine.config["resident_coordination"]
    )
    parent_contract = build_resident_parent_contract(
        config_seed=base_config["seed"],
        resident_threat_contract=threat_contract,
        resident_coordination_contract=coordination_contract,
        calibration_overlay=(
            build_resident_parent_calibration_overlay(
                resident_body_contract=base_config["resident_body"],
                resident_ecology_contract=base_config["resident_ecology"],
                resident_agency_contract=base_config["resident_agency"],
                resident_adult_contract=base_config["resident_adult"],
                resident_learning_contract=base_config["resident_learning"],
            )
            if mode == CALIBRATION_MODE
            else None
        ),
    )
    config = migrate_resident_relation_config_to_resident_parent_v13(
        base_config,
        resident_threat_contract=threat_contract,
        resident_coordination_contract=coordination_contract,
        resident_parent_contract=parent_contract,
    )
    fixture_id = (
        CALIBRATION_FIXTURE_ID
        if mode == CALIBRATION_MODE
        else HOLDOUT_FIXTURE_ID
    )
    return ResidentParentFixture(
        fixture_id=fixture_id,
        mode=mode,
        focus_actor_ids=FOCUS_ACTOR_IDS,
        engine=EcosystemEngine.create(config),
    )


__all__ = [
    "CALIBRATION_FIXTURE_ID",
    "FOCUS_ACTOR_IDS",
    "HOLDOUT_FIXTURE_ID",
    "ResidentParentFixture",
    "create_resident_parent_fixture",
]
