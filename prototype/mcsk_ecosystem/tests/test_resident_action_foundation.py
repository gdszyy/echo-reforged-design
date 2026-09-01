"""Packet 2 contracts for the opt-in resident-action foundation."""

from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.contracts import (
    EVENT_SCHEMA_VERSION_V1,
    RESIDENT_ACTION_EVENT_SCHEMA_VERSION,
    expected_event_evidence_type,
    validate_event_shape,
)
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation, ReplayViolation
from mcsk_ecosystem.journal import EventJournal
from mcsk_ecosystem.model import (
    RESIDENT_ACTION_CONFIG_SCHEMA_VERSION,
    default_civilization_config,
    default_world_step_config,
    migrate_world_step_config_to_resident_action_v4,
    validate_config,
)
from mcsk_ecosystem.resident_action import (
    ACTOR_PRIVATE_STATE,
    OBSERVATION_CLAIM_BELIEF,
    PARAMETER_STATUS_UNKNOWN,
    RESIDENT_ACTION_ACTOR_STATE_SCHEMA_VERSION,
    RESIDENT_ACTION_FOUNDATION_STATUS,
    RESIDENT_ACTION_STATE_SCHEMA_VERSION,
    WORLD_SETTLED_FACT,
    build_resident_action_contract,
    require_accepted_parameter_pack,
)
from mcsk_ecosystem.resident_action_fixture import create_empty_resident_action_fixture
from mcsk_ecosystem.state import (
    RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION,
    StateReducer,
)


class ResidentActionConfigContractTests(unittest.TestCase):
    def test_explicit_v3_to_v4_migration_is_exact_and_does_not_mutate_v3(self) -> None:
        source = default_world_step_config(seed=101, actor_count=8)
        source_before = deepcopy(source)
        contract = build_resident_action_contract(parameter_packs=[])

        migrated = migrate_world_step_config_to_resident_action_v4(
            source,
            resident_action_contract=contract,
        )

        self.assertEqual(source, source_before)
        self.assertEqual(
            migrated["schema_version"],
            RESIDENT_ACTION_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(set(migrated), set(source) | {"resident_action"})
        self.assertEqual(migrated["resident_action"], contract)
        self.assertEqual(
            migrated["resident_action"]["foundation_status"],
            RESIDENT_ACTION_FOUNDATION_STATUS,
        )
        self.assertEqual(
            migrated["resident_action"]["parameter_registry"]["packs"],
            [],
        )
        validate_config(migrated)

    def test_migration_rejects_legacy_sources_and_requires_an_exact_contract(self) -> None:
        with self.assertRaisesRegex(ContractViolation, "config-v3"):
            migrate_world_step_config_to_resident_action_v4(
                default_civilization_config(seed=101, actor_count=8),
                resident_action_contract=build_resident_action_contract(
                    parameter_packs=[]
                ),
            )

        invalid = build_resident_action_contract(parameter_packs=[])
        invalid["unexpected"] = True
        with self.assertRaises(ContractViolation):
            migrate_world_step_config_to_resident_action_v4(
                default_world_step_config(seed=101, actor_count=8),
                resident_action_contract=invalid,
            )

    def test_parameter_registry_has_no_implicit_accepted_pack(self) -> None:
        unknown = {
            "pack_id": "packet-3a-body",
            "pack_version": "v0",
            "packet_id": "M3A",
            "owner": "UNASSIGNED",
            "status": PARAMETER_STATUS_UNKNOWN,
            "source": "UNKNOWN",
            "content_sha256": None,
        }
        contract = build_resident_action_contract(parameter_packs=[unknown])

        with self.assertRaisesRegex(ContractViolation, "accepted"):
            require_accepted_parameter_pack(
                contract,
                {
                    "pack_id": "packet-3a-body",
                    "pack_version": "v0",
                    "packet_id": "M3A",
                },
            )
        with self.assertRaisesRegex(ContractViolation, "registered"):
            require_accepted_parameter_pack(
                contract,
                {
                    "pack_id": "missing",
                    "pack_version": "v1",
                    "packet_id": "M3A",
                },
            )


class ResidentActionRuntimeFoundationTests(unittest.TestCase):
    def test_empty_fixture_uses_v4_state_and_v2_events_with_empty_actor_heads(self) -> None:
        fixture = create_empty_resident_action_fixture(seed=101, actor_count=8)
        engine = fixture.engine
        events = engine.journal.export()
        state = engine.state

        self.assertEqual(fixture.fixture_id, "mcsk-resident-action-empty-v1")
        self.assertEqual(
            engine.config["schema_version"],
            RESIDENT_ACTION_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(
            state["schema_version"],
            RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION,
        )
        self.assertTrue(events)
        self.assertTrue(
            all(
                event["schema_version"] == RESIDENT_ACTION_EVENT_SCHEMA_VERSION
                for event in events
            )
        )
        for event in events:
            self.assertEqual(
                event["evidence_type"],
                expected_event_evidence_type(event["kind"]),
            )
            if event["kind"] != "world_initialized":
                self.assertTrue(event["parent_event_ids"])

        foundation = state["resident_action"]
        self.assertEqual(
            foundation["schema_version"],
            RESIDENT_ACTION_STATE_SCHEMA_VERSION,
        )
        self.assertEqual(
            set(foundation["actors"]),
            set(state["actors"]),
        )
        for actor_id, actor_state in foundation["actors"].items():
            self.assertEqual(
                actor_state,
                {
                    "schema_version": RESIDENT_ACTION_ACTOR_STATE_SCHEMA_VERSION,
                    "actor_id": actor_id,
                    "initialized_by_event_id": events[0]["event_id"],
                    "record_heads": {},
                },
            )

    def test_foundation_only_advance_fails_before_any_write(self) -> None:
        engine = create_empty_resident_action_fixture(seed=101, actor_count=8).engine
        before_bytes = engine.journal.canonical_bytes()
        before_digest = engine.journal.digest()
        before_state = engine.reducer.snapshot_hash()
        before_snapshots = deepcopy(engine.snapshots)

        with self.assertRaisesRegex(ContractViolation, "FOUNDATION_ONLY"):
            engine.advance(1)

        self.assertEqual(engine.journal.canonical_bytes(), before_bytes)
        self.assertEqual(engine.journal.digest(), before_digest)
        self.assertEqual(engine.reducer.snapshot_hash(), before_state)
        self.assertEqual(engine.snapshots, before_snapshots)

    def test_event_replay_and_verified_step_zero_snapshot_restore_are_exact(self) -> None:
        fixture = create_empty_resident_action_fixture(seed=101, actor_count=8)
        engine = fixture.engine
        events = engine.journal.export()
        restored_engine = EcosystemEngine.from_events(engine.config, events)

        self.assertEqual(
            restored_engine.journal.canonical_bytes(),
            engine.journal.canonical_bytes(),
        )
        self.assertEqual(restored_engine.state, engine.state)

        snapshot = engine.capture_snapshot()
        restored_reducer = StateReducer.from_verified_snapshot(
            snapshot["state"],
            sequence=snapshot["sequence"],
            prior_events=events,
        )
        self.assertEqual(restored_reducer.snapshot_hash(), snapshot["state_hash"])
        self.assertEqual(
            restored_reducer.snapshot()["schema_version"],
            RESIDENT_ACTION_ECOSYSTEM_STATE_SCHEMA_VERSION,
        )

    def test_v2_event_type_is_derived_and_mixed_schema_replay_fails_closed(self) -> None:
        engine = create_empty_resident_action_fixture(seed=101, actor_count=8).engine
        events = engine.journal.export()
        forged = deepcopy(events[0])
        forged["evidence_type"] = ACTOR_PRIVATE_STATE
        with self.assertRaisesRegex(ContractViolation, "evidence"):
            validate_event_shape(forged)

        mixed = deepcopy(events)
        mixed[1].pop("evidence_type")
        mixed[1]["schema_version"] = EVENT_SCHEMA_VERSION_V1
        with self.assertRaises(ReplayViolation):
            EventJournal.replay(mixed, cycle_ticks=engine.config["cycle_ticks"])

    def test_d8_evidence_partition_and_world_authority_fields_fail_closed(self) -> None:
        self.assertEqual(
            expected_event_evidence_type("body_state_changed"),
            WORLD_SETTLED_FACT,
        )
        self.assertEqual(
            expected_event_evidence_type("belief_updated"),
            OBSERVATION_CLAIM_BELIEF,
        )
        self.assertEqual(
            expected_event_evidence_type("signal_emitted"),
            OBSERVATION_CLAIM_BELIEF,
        )

        engine = create_empty_resident_action_fixture(seed=101, actor_count=8).engine
        forged = deepcopy(engine.journal.export()[0])
        forged["payload"]["objective_supernatural_effect"] = True
        with self.assertRaisesRegex(ContractViolation, "naturalistic"):
            validate_event_shape(forged)

    def test_config_v1_v2_v3_and_v3_state_event_bytes_remain_frozen(self) -> None:
        v3 = default_world_step_config(seed=101, actor_count=8)
        self.assertEqual(
            sha256_json(v3),
            "fa4bb9d7a9aaaa356268bd836727077463ee6044160183c4829be8e8d34772d2",
        )
        engine = EcosystemEngine.create(v3)
        self.assertEqual(
            engine.journal.digest(),
            "88de6ae45f02edba1fc1bd739182b293bc7dae8c57348909234ace1a63bc786f",
        )
        self.assertEqual(
            sha256_json(engine.state),
            "0c65cd40ae605f0c65a44d8f3400eb1df80823d34b69ebfa63dbfd50a093663d",
        )
        self.assertTrue(
            all(
                event["schema_version"] == EVENT_SCHEMA_VERSION_V1
                and "evidence_type" not in event
                for event in engine.journal.export()
            )
        )
        engine.advance(1)
        self.assertEqual(
            engine.journal.digest(),
            "7d417617a410a98d343a2d306349b6818e7405b9b47646d79929898aeb909ef9",
        )
        self.assertEqual(
            sha256_json(engine.state),
            "f0efe2bdb76b9053fa9f2b0002ebce2adea364b9e374f5283ea50904a30cd456",
        )


if __name__ == "__main__":
    unittest.main()
