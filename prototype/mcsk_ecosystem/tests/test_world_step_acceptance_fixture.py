from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.acceptance_fixture import (
    ACCEPTANCE_ACTOR_IDS,
    ACCEPTANCE_DRIVER_ID,
    ACCEPTANCE_EXPRESSION_PRESENTATIONS,
    ACCEPTANCE_FINAL_STEP,
    ACCEPTANCE_INTENT_SCRIPT,
    ACCEPTANCE_INTENT_SCRIPT_SHA256,
    ACCEPTANCE_ITEM_ID,
    ACCEPTANCE_SCENE_IDS,
    ACCEPTANCE_SCENE_ROWS,
    AcceptanceIntentDriver,
    build_acceptance_config,
    create_acceptance_engine,
    create_acceptance_intent_driver,
)
from mcsk_ecosystem.audit import run_audit
from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation, ReplayViolation
from mcsk_ecosystem.intent import IntentDirective
from mcsk_ecosystem.journal import EventJournal
from mcsk_ecosystem.model import (
    build_initial_payload,
    default_civilization_config,
    validate_config,
)
from mcsk_ecosystem.movement import (
    WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
    directed_edge_id,
)
from mcsk_ecosystem.state import StateReducer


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


def _script_candidate(
    signature: str,
    actor_id: str,
    operation_intent: str,
) -> dict:
    return {
        "signature": signature,
        "primitives": ["fixture_test_primitive"],
        "operation_intent": operation_intent,
        "local_change": "attempt-test-object-relocation",
        "expected_observable": "test-object-relocation-settlement",
        "target_actor_id": actor_id,
    }


class _OneStepDriver:
    def __init__(self, rows: list[dict], driver_id: str) -> None:
        self.rows = deepcopy(rows)
        self.driver_id = driver_id
        self.script_sha256 = sha256_json(self.rows)
        self._by_actor = {
            row["actor_id"]: row for row in self.rows
        }

    def intent_for(
        self,
        *,
        actor_id: str,
        public_world_projection: dict,
    ) -> IntentDirective | None:
        if public_world_projection["tick"] != 1:
            return None
        row = self._by_actor.get(actor_id)
        if row is None:
            return None
        return IntentDirective(
            candidate=deepcopy(row["candidate"]),
            spec=deepcopy(row["spec"]),
        )


def _pickup_negative_case(
    *,
    p001_location: str,
    p001_capacity: int,
    object_mass: int,
) -> tuple[dict, _OneStepDriver]:
    rows = [
        {
            "actor_id": "p000",
            "candidate": _script_candidate(
                "negative:p000:remain",
                "p000",
                "remain-during-negative-pickup-case",
            ),
            "spec": {
                "operation": "remain",
                "target_actor_id": "p000",
            },
        },
        {
            "actor_id": "p001",
            "candidate": _script_candidate(
                "negative:p001:pickup",
                "p000",
                "attempt-negative-pickup-case",
            ),
            "spec": {
                "operation": "pick_up_object",
                "object_id": ACCEPTANCE_ITEM_ID,
                "target_actor_id": "p000",
            },
        },
    ]
    driver = _OneStepDriver(rows, "negative-pickup-driver-v1")
    config = build_acceptance_config()
    config["civilization"]["actor_locations"]["p001"] = p001_location
    config["civilization"]["actor_capacities"]["p001"] = p001_capacity
    config["civilization"]["objects"][0]["mass_u64"] = object_mass
    config["game_read"]["scripted_intent_driver_id"] = driver.driver_id
    config["game_read"]["intent_script_sha256"] = driver.script_sha256
    validate_config(config)
    return config, driver


class WorldStepAcceptanceFixtureTests(unittest.TestCase):
    def test_fixture_has_exact_compact_world_and_hash_bound_metadata(self) -> None:
        config = build_acceptance_config()
        payload = build_initial_payload(config)

        self.assertEqual(config["actor_count"], 2)
        self.assertEqual(
            tuple(location["location_id"] for location in config["locations"]),
            ACCEPTANCE_SCENE_IDS,
        )
        self.assertEqual(
            tuple(config["game_read"]["scenes"]),
            ACCEPTANCE_SCENE_ROWS,
        )
        self.assertEqual(config["civilization"]["spaces"], [])
        self.assertEqual(len(config["civilization"]["objects"]), 1)
        self.assertEqual(
            config["civilization"]["objects"][0]["object_id"],
            ACCEPTANCE_ITEM_ID,
        )
        self.assertEqual(
            set(config["civilization"]["actor_locations"]),
            set(ACCEPTANCE_ACTOR_IDS),
        )
        self.assertEqual(
            sum(
                amount
                for account in payload["accounts"]
                for amount in account["balances"].values()
            ),
            0,
        )
        self.assertEqual(
            {
                account["account_kind"]
                for account in payload["accounts"]
            },
            {"actor", "sink"},
        )
        self.assertEqual(
            config["game_read"]["scripted_intent_driver_id"],
            ACCEPTANCE_DRIVER_ID,
        )
        self.assertEqual(
            config["game_read"]["intent_script_sha256"],
            ACCEPTANCE_INTENT_SCRIPT_SHA256,
        )
        self.assertEqual(
            ACCEPTANCE_INTENT_SCRIPT_SHA256,
            sha256_json(ACCEPTANCE_INTENT_SCRIPT),
        )
        self.assertEqual(payload["config_hash"], sha256_json(config))
        self.assertEqual(
            tuple(config["game_read"]["expression_presentations"]),
            ACCEPTANCE_EXPRESSION_PRESENTATIONS,
        )
        self.assertTrue(
            all(
                all(isinstance(value, str) and value for value in row.values())
                for row in config["game_read"]["expression_presentations"]
            )
        )

    def test_seven_step_checkpoints_preserve_pause_and_do_not_skip_work(self) -> None:
        expected = {
            0: ("A", None, "A", None, "p000"),
            1: ("A", 50, "A", None, "p000"),
            2: ("A", 50, "A", 50, "p000"),
            3: ("R1", None, "R1", None, "p000"),
            4: ("R1", None, "R1", None, "p000"),
            5: ("R1", None, "R1", None, "p001"),
            6: ("R1", 50, "R1", None, "p001"),
            7: ("B", None, "R1", None, "p001"),
        }
        for world_step, checkpoint in expected.items():
            with self.subTest(world_step=world_step):
                engine = create_acceptance_engine(world_step)
                p000 = engine.state["actors"]["p000"]
                p001 = engine.state["actors"]["p001"]
                item = engine.state["objects"][ACCEPTANCE_ITEM_ID]
                self.assertEqual(p000["location_id"], checkpoint[0])
                self.assertEqual(
                    None
                    if p000["pending_move"] is None
                    else p000["pending_move"]["progress_work_u64"],
                    checkpoint[1],
                )
                self.assertEqual(p001["location_id"], checkpoint[2])
                self.assertEqual(
                    None
                    if p001["pending_move"] is None
                    else p001["pending_move"]["progress_work_u64"],
                    checkpoint[3],
                )
                self.assertEqual(item["location"]["id"], checkpoint[4])
                if world_step >= 1:
                    self.assertEqual(p000["stage"], "capable")
                    self.assertEqual(p001["stage"], "capable")

        engine = create_acceptance_engine()
        pause = _events(engine, kind="move_paused", tick=2, actor_id="p000")
        self.assertEqual(len(pause), 1)
        self.assertEqual(
            pause[0]["payload"],
            {
                "movement_schema_version": (
                    WORLD_STEP_MOVEMENT_SCHEMA_VERSION
                ),
                "actor_id": "p000",
                "pending_move": {
                    "edge_id": directed_edge_id("A", "R1"),
                    "from_scene_id": "A",
                    "to_scene_id": "R1",
                    "progress_work_u64": 50,
                    "required_work_u64": 100,
                    "started_at_world_step": 1,
                    "last_progress_world_step": 1,
                },
                "reason": "major-action-occupied-world-step",
                "occupied_by_operation": "emit_signal",
                "occupied_action_status": "COMPLETED",
            },
        )
        self.assertEqual(
            _events(engine, kind="move_progressed", tick=2, actor_id="p000"),
            [],
        )
        p000_arrival = _events(
            engine,
            kind="actor_moved",
            tick=3,
            actor_id="p000",
        )[0]
        self.assertEqual(
            p000_arrival["payload"]["movement_result"][
                "previous_progress_work_u64"
            ],
            50,
        )
        self.assertEqual(
            p000_arrival["payload"]["movement_result"][
                "applied_work_u64"
            ],
            50,
        )

    def test_scripted_candidates_use_the_full_pipeline_and_signal_ancestry(self) -> None:
        engine = create_acceptance_engine()
        exported = engine.journal.export()
        event_by_id = {event["event_id"]: event for event in exported}
        selected = {
            (event["tick"], event["actor_id"]): event
            for event in exported
            if event["kind"] == "candidate_selected"
        }
        for row in ACCEPTANCE_INTENT_SCRIPT:
            event = selected[(row["world_step"], row["actor_id"])]
            self.assertEqual(
                event["payload"]["candidate"]["signature"],
                row["candidate"]["signature"],
            )
            self.assertEqual(
                event["payload"]["scripted_intent"],
                {
                    "driver_id": ACCEPTANCE_DRIVER_ID,
                    "script_sha256": ACCEPTANCE_INTENT_SCRIPT_SHA256,
                    "candidate_signature": row["candidate"]["signature"],
                },
            )

        self.assertEqual(
            len(_events(engine, kind="action_attempted")),
            2 * ACCEPTANCE_FINAL_STEP,
        )
        self.assertEqual(
            len(_events(engine, kind="world_step_resolved")),
            ACCEPTANCE_FINAL_STEP,
        )
        settlements = _events(engine, kind="action_settled")
        self.assertEqual(len(settlements), 2 * ACCEPTANCE_FINAL_STEP)
        self.assertTrue(
            all(event["payload"]["status"] == "COMPLETED" for event in settlements)
        )

        emitted = {
            event["payload"]["physical_form"]: event
            for event in _events(engine, kind="signal_emitted")
        }
        self.assertEqual(
            set(emitted),
            {"spoken-question", "spoken-reply", "open-hand-handoff"},
        )
        arrivals = {
            event["payload"]["physical_form"]: event
            for event in _events(engine, kind="signal_arrived")
        }
        self.assertEqual(
            set(arrivals),
            {"spoken-question", "spoken-reply", "open-hand-handoff"},
        )
        for physical_form in emitted:
            self.assertTrue(
                _is_ancestor(
                    event_by_id,
                    emitted[physical_form]["event_id"],
                    arrivals[physical_form]["event_id"],
                )
            )
        self.assertTrue(
            _is_ancestor(
                event_by_id,
                arrivals["spoken-question"]["event_id"],
                emitted["spoken-reply"]["event_id"],
            )
        )
        relocation = _events(engine, kind="object_relocated")
        self.assertEqual(len(relocation), 1)
        self.assertTrue(
            _is_ancestor(
                event_by_id,
                arrivals["open-hand-handoff"]["event_id"],
                relocation[0]["event_id"],
            )
        )
        self.assertEqual(
            relocation[0]["payload"],
            {
                "object_id": ACCEPTANCE_ITEM_ID,
                "before_location": {
                    "kind": "carried_by_actor",
                    "id": "p000",
                },
                "after_location": {
                    "kind": "carried_by_actor",
                    "id": "p001",
                },
                "before_holder_actor_id": "p000",
                "after_holder_actor_id": "p001",
                "before_custodian_actor_id": "p000",
                "after_custodian_actor_id": "p001",
                "operation_domain": "physical_object_relocation",
                "space_id": None,
                "released_body_block_target_ids": [],
            },
        )
        pickup_attempt = next(
            event
            for event in _events(
                engine,
                kind="action_attempted",
                tick=5,
                actor_id="p001",
            )
            if event["payload"]["operation"] == "pick_up_object"
        )
        commitment = pickup_attempt["payload"]["physical_commitment"]
        self.assertEqual(
            {
                "before_location": commitment["before_location"],
                "before_holder_actor_id": commitment[
                    "before_holder_actor_id"
                ],
                "object_total_mass_u64": commitment[
                    "object_total_mass_u64"
                ],
            },
            {
                "before_location": {
                    "kind": "carried_by_actor",
                    "id": "p000",
                },
                "before_holder_actor_id": "p000",
                "object_total_mass_u64": 1,
            },
        )
        self.assertEqual(
            {
                claim["conflict_key"]
                for claim in pickup_attempt["payload"]["conflict_claims"]
            },
            {
                f"object-context:{ACCEPTANCE_ITEM_ID}",
                "actor-context:p000",
                "actor-context:p001",
                "actor-carry-capacity:p001",
            },
        )

    def test_fixture_is_byte_deterministic_replayable_and_auditable(self) -> None:
        left = create_acceptance_engine()
        right = create_acceptance_engine()

        self.assertEqual(
            left.journal.canonical_bytes(),
            right.journal.canonical_bytes(),
        )
        self.assertEqual(
            left.reducer.snapshot_hash(),
            right.reducer.snapshot_hash(),
        )
        self.assertEqual(
            left.config["game_read"],
            right.config["game_read"],
        )

        replayed = EcosystemEngine.from_events(
            left.config,
            left.journal.export(),
        )
        self.assertEqual(
            replayed.reducer.snapshot_hash(),
            left.reducer.snapshot_hash(),
        )
        replay_bytes = replayed.journal.canonical_bytes()
        with self.assertRaises(ContractViolation):
            replayed.advance(1)
        self.assertEqual(replayed.journal.canonical_bytes(), replay_bytes)

        audit = run_audit(
            left.journal.export(),
            left.state,
            check_macro=False,
            check_narrative=False,
        )
        self.assertEqual(audit["verdict"], "PASS")
        self.assertEqual(audit["anomalies"], [])
        self.assertTrue(
            all(check["status"] == "PASS" for check in audit["checks"])
        )

    def test_event_replay_and_step_two_snapshot_continuation_are_byte_exact(self) -> None:
        complete = create_acceptance_engine()
        partial = create_acceptance_engine(2)
        prefix = partial.journal.export()

        event_replayed = EcosystemEngine.from_events(
            partial.config,
            prefix,
            intent_driver=create_acceptance_intent_driver(),
        )
        event_replayed.advance(ACCEPTANCE_FINAL_STEP - 2)
        self.assertEqual(
            event_replayed.journal.canonical_bytes(),
            complete.journal.canonical_bytes(),
        )

        snapshot = partial.capture_snapshot()
        restored_journal = EventJournal.replay(
            prefix,
            cycle_ticks=partial.config["cycle_ticks"],
        )
        restored_reducer = StateReducer.from_verified_snapshot(
            snapshot["state"],
            sequence=snapshot["sequence"],
            prior_events=prefix,
        )
        time_events = [
            event for event in prefix if event["kind"] == "time_advanced"
        ]
        restored = EcosystemEngine(
            config=partial.config,
            journal=restored_journal,
            reducer=restored_reducer,
            root_event_id=prefix[0]["event_id"],
            latest_time_event_id=time_events[-1]["event_id"],
            snapshots=[snapshot],
            intent_driver=create_acceptance_intent_driver(),
        )
        restored.advance(ACCEPTANCE_FINAL_STEP - 2)
        self.assertEqual(
            restored.journal.canonical_bytes(),
            complete.journal.canonical_bytes(),
        )
        self.assertEqual(
            restored.reducer.snapshot_hash(),
            complete.reducer.snapshot_hash(),
        )

    def test_missing_or_mismatched_required_driver_writes_nothing_on_advance(self) -> None:
        config = build_acceptance_config()
        missing = EcosystemEngine.create(config)
        missing_bytes = missing.journal.canonical_bytes()
        missing_state_hash = missing.reducer.snapshot_hash()
        with self.assertRaises(ContractViolation):
            missing.advance(1)
        self.assertEqual(missing.journal.canonical_bytes(), missing_bytes)
        self.assertEqual(missing.reducer.snapshot_hash(), missing_state_hash)

        class MismatchedDriver(AcceptanceIntentDriver):
            driver_id = "mismatched-driver-v1"

        class MismatchedHashDriver(AcceptanceIntentDriver):
            script_sha256 = "0" * 64

        for driver in (MismatchedDriver(), MismatchedHashDriver()):
            with self.subTest(driver=type(driver).__name__):
                mismatched = EcosystemEngine.create(
                    config,
                    intent_driver=driver,
                )
                mismatched_bytes = mismatched.journal.canonical_bytes()
                mismatched_state_hash = mismatched.reducer.snapshot_hash()
                with self.assertRaises(ContractViolation):
                    mismatched.advance(1)
                self.assertEqual(
                    mismatched.journal.canonical_bytes(),
                    mismatched_bytes,
                )
                self.assertEqual(
                    mismatched.reducer.snapshot_hash(),
                    mismatched_state_hash,
                )

    def test_scripted_driver_is_rejected_outside_config_v3(self) -> None:
        with self.assertRaises(ContractViolation):
            EcosystemEngine.create(
                default_civilization_config(),
                intent_driver=create_acceptance_intent_driver(),
            )

    def test_driver_receives_a_detached_public_projection(self) -> None:
        class MutatingProbeDriver(AcceptanceIntentDriver):
            def intent_for(
                self,
                *,
                actor_id: str,
                public_world_projection: dict,
            ) -> IntentDirective | None:
                result = super().intent_for(
                    actor_id=actor_id,
                    public_world_projection=public_world_projection,
                )
                public_world_projection["actors"].clear()
                public_world_projection["locations"].clear()
                return result

        engine = EcosystemEngine.create(
            build_acceptance_config(),
            intent_driver=MutatingProbeDriver(),
        )
        engine.advance(1)
        self.assertEqual(set(engine.state["actors"]), set(ACCEPTANCE_ACTOR_IDS))
        self.assertEqual(
            set(engine.state["locations"]),
            set(ACCEPTANCE_SCENE_IDS),
        )

    def test_unreachable_and_over_capacity_pickups_reject_without_fact(self) -> None:
        cases = (
            {
                "name": "unreachable",
                "p001_location": "B",
                "p001_capacity": 4,
                "object_mass": 1,
                "reason": "object-not-in-physical-reach",
            },
            {
                "name": "capacity",
                "p001_location": "A",
                "p001_capacity": 1,
                "object_mass": 2,
                "reason": "body-capacity-insufficient",
            },
        )
        for case in cases:
            with self.subTest(case=case["name"]):
                config, driver = _pickup_negative_case(
                    p001_location=case["p001_location"],
                    p001_capacity=case["p001_capacity"],
                    object_mass=case["object_mass"],
                )
                engine = EcosystemEngine.create(
                    config,
                    intent_driver=driver,
                )
                engine.advance(1)
                settlement = _events(
                    engine,
                    kind="action_settled",
                    tick=1,
                    actor_id="p001",
                )[0]
                self.assertEqual(settlement["payload"]["status"], "REJECTED")
                self.assertEqual(
                    settlement["payload"]["reason"],
                    case["reason"],
                )
                self.assertEqual(
                    _events(engine, kind="object_relocated"),
                    [],
                )
                item = engine.state["objects"][ACCEPTANCE_ITEM_ID]
                self.assertEqual(
                    item["location"],
                    {"kind": "carried_by_actor", "id": "p000"},
                )
                self.assertEqual(item["custodian_actor_id"], "p000")

    def test_object_relocation_replay_tamper_fails_closed(self) -> None:
        engine = create_acceptance_engine()
        tampered = engine.journal.export()
        relocation = next(
            event
            for event in tampered
            if event["kind"] == "object_relocated"
        )
        relocation["payload"]["after_holder_actor_id"] = "p000"

        with self.assertRaises((ContractViolation, ReplayViolation)):
            EcosystemEngine.from_events(engine.config, tampered)


if __name__ == "__main__":
    unittest.main()
