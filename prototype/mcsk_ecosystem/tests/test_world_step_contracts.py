"""Causal and payload contracts for opt-in World Step resolution."""

from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.audit import run_audit
from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.contracts import (
    SCHEMA_VERSION,
    WORLD_FACT_KINDS,
    WORLD_MUTATION_KINDS,
    WORLD_STEP_MOVEMENT_SCHEMA_VERSION,
    expected_primary_action_fact_kind,
    validate_direct_parent_kinds,
    validate_event_semantics,
    validate_event_shape,
)
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.model import default_config, default_world_step_config
from mcsk_ecosystem.movement import directed_edge_id
from mcsk_ecosystem.state import StateReducer


TICK = 7
SNAPSHOT_HASH = "a" * 64
CONTEXT_HASH = "b" * 64
MOVEMENT_SCHEMA = WORLD_STEP_MOVEMENT_SCHEMA_VERSION
EDGE_ID = directed_edge_id("settlement", "field")


def selection(actor_id: str) -> dict[str, object]:
    commitment = {"operation": "remain", "target_actor_id": actor_id}
    return {
        "event_id": f"selection:{actor_id}",
        "kind": "candidate_selected",
        "tick": TICK,
        "actor_id": actor_id,
        "owner_actor_id": actor_id,
        "payload": {
            "decision_id": f"decision:{actor_id}:{TICK}",
            "candidate": {"signature": "remain-and-observe"},
            "physical_commitment": commitment,
            "body_effect_commitments": [],
        },
    }


def attempt(
    actor_id: str,
    *,
    admitted: bool,
    claims: list[dict[str, object]] | None = None,
) -> tuple[dict[str, object], dict[str, object]]:
    selection_event = selection(actor_id)
    commitment = selection_event["payload"]["physical_commitment"]
    supplied_claims = (
        [{"conflict_key": "object:shared", "mode": "exclusive", "amount_u64": 1}]
        if claims is None
        else claims
    )
    attempt_event = {
        "event_id": f"attempt:{actor_id}",
        "kind": "action_attempted",
        "tick": TICK,
        "actor_id": actor_id,
        "payload": {
            "decision_id": f"decision:{actor_id}:{TICK}",
            "candidate_signature": "remain-and-observe",
            "operation": "remain",
            "target_actor_id": actor_id,
            "affordance_snapshot_sha256": sha256_json(commitment),
            "feasible_at_attempt": admitted,
            "physical_commitment": commitment,
            "body_effect_commitments": [],
            "source_world_step": TICK,
            "source_snapshot_hash": SNAPSHOT_HASH,
            "world_step_context_commitment_sha256": CONTEXT_HASH,
            "physically_feasible_at_attempt": True,
            "physical_feasibility_reason": "physical-preconditions-met",
            "conflict_admitted": admitted,
            "conflict_claims": deepcopy(supplied_claims),
        },
    }
    return selection_event, attempt_event


def result_for(attempt_event: dict[str, object]) -> dict[str, object]:
    payload = attempt_event["payload"]
    admitted = payload["conflict_admitted"]
    return {
        "actor_id": attempt_event["actor_id"],
        "decision_id": payload["decision_id"],
        "attempt_event_id": attempt_event["event_id"],
        "physically_feasible_at_attempt": payload[
            "physically_feasible_at_attempt"
        ],
        "physical_reason": payload["physical_feasibility_reason"],
        "conflict_admitted": admitted,
        "conflict_reason": (
            "deterministic-rank-admitted"
            if admitted
            else "deterministic-rank-rejected"
        ),
        "conflict_claims": deepcopy(payload["conflict_claims"]),
    }


def resolution_bundle() -> tuple[
    dict[str, object],
    list[dict[str, object]],
    dict[str, object],
]:
    _selection_one, attempt_one = attempt("p001", admitted=True)
    _selection_two, attempt_two = attempt("p002", admitted=False)
    attempts = [attempt_one, attempt_two]
    time_event = {
        "event_id": "time:7",
        "kind": "time_advanced",
        "tick": TICK,
        "actor_id": "system:clock",
        "payload": {"to_tick": TICK},
    }
    payload = {
        "schema_version": "mcsk-world-step-resolution-v1",
        "world_step": TICK,
        "source_snapshot_hash": SNAPSHOT_HASH,
        "context_commitment_sha256": CONTEXT_HASH,
        "eligible_actor_ids": ["p001", "p002"],
        "attempt_event_ids": [item["event_id"] for item in attempts],
        "capacities": {},
        "results": [result_for(item) for item in attempts],
        "resolution_policy": "deterministic-claim-rank-v1",
    }
    resolver = {
        "event_id": "resolver:7",
        "kind": "world_step_resolved",
        "tick": TICK,
        "actor_id": "system:scheduler",
        "payload": payload,
    }
    return time_event, attempts, resolver


def shaped_resolver(
    time_event: dict[str, object],
    attempts: list[dict[str, object]],
    resolver: dict[str, object],
) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION,
        "event_id": resolver["event_id"],
        "sequence": 20,
        "cycle": 0,
        "tick": TICK,
        "phase": "settle",
        "kind": "world_step_resolved",
        "actor_id": "system:scheduler",
        "scope": "audit",
        "owner_actor_id": None,
        "location_id": None,
        "parent_event_ids": [
            time_event["event_id"],
            *(item["event_id"] for item in attempts),
        ],
        "payload": deepcopy(resolver["payload"]),
        "previous_event_hash": "0" * 64,
        "event_hash": "1" * 64,
    }


def settlement(
    attempt_event: dict[str, object],
    resolver: dict[str, object],
) -> dict[str, object]:
    attempted = attempt_event["payload"]
    completed = attempted["feasible_at_attempt"]
    return {
        "event_id": f"settlement:{attempt_event['actor_id']}",
        "kind": "action_settled",
        "tick": TICK,
        "actor_id": attempt_event["actor_id"],
        "payload": {
            "decision_id": attempted["decision_id"],
            "candidate_signature": attempted["candidate_signature"],
            "operation": attempted["operation"],
            "status": "COMPLETED" if completed else "REJECTED",
            "reason": (
                "physical-preconditions-met"
                if completed
                else "world-step-conflict-not-admitted"
            ),
            "physical_commitment": deepcopy(attempted["physical_commitment"]),
            "body_effect_commitments": deepcopy(
                attempted["body_effect_commitments"]
            ),
            "resolver_event_id": resolver["event_id"],
            "world_step_context_commitment_sha256": CONTEXT_HASH,
            "physically_feasible_at_attempt": attempted[
                "physically_feasible_at_attempt"
            ],
            "conflict_admitted": attempted["conflict_admitted"],
        },
    }


def pending_move(
    *,
    progress: int = 50,
    started_at: int = TICK,
    last_progress: int = TICK,
) -> dict[str, object]:
    return {
        "edge_id": EDGE_ID,
        "from_scene_id": "settlement",
        "to_scene_id": "field",
        "progress_work_u64": progress,
        "required_work_u64": 100,
        "started_at_world_step": started_at,
        "last_progress_world_step": last_progress,
    }


def movement_result(*, completed: bool) -> dict[str, object]:
    if completed:
        return {
            "status": "completed",
            "edge_id": EDGE_ID,
            "from_scene_id": "settlement",
            "to_scene_id": "field",
            "required_work_u64": 100,
            "previous_progress_work_u64": 50,
            "requested_work_u64": 125,
            "applied_work_u64": 50,
            "discarded_work_u64": 75,
            "next_progress_work_u64": 100,
            "remaining_work_u64": 0,
            "completed": True,
            "next_current_scene_id": "field",
            "next_pending_move": None,
        }
    return {
        "status": "progressed",
        "edge_id": EDGE_ID,
        "from_scene_id": "settlement",
        "to_scene_id": "field",
        "required_work_u64": 100,
        "previous_progress_work_u64": 0,
        "requested_work_u64": 50,
        "applied_work_u64": 50,
        "discarded_work_u64": 0,
        "next_progress_work_u64": 50,
        "remaining_work_u64": 50,
        "completed": False,
        "next_current_scene_id": "settlement",
        "next_pending_move": pending_move(),
    }


def movement_settlement(
    *,
    completed: bool,
    operation: str = "move",
) -> dict[str, object]:
    if operation == "move":
        result = movement_result(completed=completed)
        commitment = {
            "operation": "move",
            "from_location_id": "settlement",
            "to_location_id": "field",
            "target_actor_id": "p001",
            "movement_schema_version": MOVEMENT_SCHEMA,
            "movement_result": result,
        }
    else:
        commitment = {
            "operation": "cancel_move",
            "target_actor_id": "p001",
            "movement_schema_version": MOVEMENT_SCHEMA,
            "before_pending_move": pending_move(
                started_at=TICK - 1,
                last_progress=TICK - 1,
            ),
            "reason": "actor-requested",
            "operation_domain": "body_movement",
        }
    return {
        "event_id": f"settlement:p001:{operation}",
        "kind": "action_settled",
        "tick": TICK,
        "actor_id": "p001",
        "location_id": "settlement",
        "payload": {
            "decision_id": f"decision:p001:{TICK}",
            "candidate_signature": operation,
            "operation": operation,
            "status": "COMPLETED",
            "reason": "physical-preconditions-met",
            "physical_commitment": commitment,
            "body_effect_commitments": [],
            "resolver_event_id": f"resolver:{TICK}",
            "world_step_context_commitment_sha256": CONTEXT_HASH,
            "physically_feasible_at_attempt": True,
            "conflict_admitted": True,
        },
    }


def movement_fact(
    kind: str,
    payload: dict[str, object],
    *,
    actor_id: str = "p001",
    location_id: str = "settlement",
) -> dict[str, object]:
    return {
        "event_id": f"fact:{kind}:{actor_id}",
        "kind": kind,
        "tick": TICK,
        "actor_id": actor_id,
        "location_id": location_id,
        "payload": payload,
    }


class WorldStepResolverContractTests(unittest.TestCase):
    def test_complete_resolver_has_audit_role_and_exact_causal_batch(self) -> None:
        time_event, attempts, resolver = resolution_bundle()

        validate_event_shape(shaped_resolver(time_event, attempts, resolver))
        validate_direct_parent_kinds(
            "world_step_resolved",
            {"time_advanced", "action_attempted"},
        )
        validate_event_semantics(resolver, [time_event, *attempts])

    def test_resolver_rejects_wrong_phase_scope_or_system_actor(self) -> None:
        time_event, attempts, resolver = resolution_bundle()
        valid = shaped_resolver(time_event, attempts, resolver)
        for field, invalid_value in (
            ("phase", "attempt"),
            ("scope", "world"),
            ("actor_id", "system:clock"),
        ):
            with self.subTest(field=field):
                invalid = deepcopy(valid)
                invalid[field] = invalid_value
                with self.assertRaises(ContractViolation):
                    validate_event_shape(invalid)

    def test_resolver_rejects_extra_fields_and_missing_actor_attempt(self) -> None:
        time_event, attempts, resolver = resolution_bundle()
        resolver["payload"]["unexpected"] = True
        with self.assertRaisesRegex(ContractViolation, "fields must be exact"):
            validate_event_semantics(resolver, [time_event, *attempts])

        time_event, attempts, resolver = resolution_bundle()
        with self.assertRaisesRegex(
            ContractViolation,
            "cover every eligible actor",
        ):
            validate_event_semantics(resolver, [time_event, attempts[0]])

    def test_resolver_rejects_wrong_attempt_order_result_or_context(self) -> None:
        mutations = (
            lambda attempts, resolver: resolver["payload"].update(
                {"attempt_event_ids": list(reversed(resolver["payload"]["attempt_event_ids"]))}
            ),
            lambda attempts, resolver: resolver["payload"]["results"][0].update(
                {"decision_id": "decision:wrong"}
            ),
            lambda attempts, resolver: attempts[1]["payload"].update(
                {"source_snapshot_hash": "c" * 64}
            ),
        )
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                time_event, attempts, resolver = resolution_bundle()
                mutate(attempts, resolver)
                with self.assertRaises(ContractViolation):
                    validate_event_semantics(resolver, [time_event, *attempts])


class WorldStepAttemptContractTests(unittest.TestCase):
    def test_attempt_extension_is_complete_and_binds_combined_feasibility(self) -> None:
        selection_event, attempt_event = attempt("p001", admitted=True)
        validate_event_semantics(attempt_event, [selection_event])

        partial = deepcopy(attempt_event)
        partial["payload"].pop("conflict_claims")
        with self.assertRaisesRegex(ContractViolation, "must be complete"):
            validate_event_semantics(partial, [selection_event])

        contradicted = deepcopy(attempt_event)
        contradicted["payload"]["feasible_at_attempt"] = False
        with self.assertRaisesRegex(
            ContractViolation,
            "must equal physical feasibility and conflict admission",
        ):
            validate_event_semantics(contradicted, [selection_event])

    def test_claim_shape_is_strict_and_amount_is_positive_u64(self) -> None:
        invalid_claims = (
            [
                {
                    "conflict_key": "object:shared",
                    "mode": "exclusive",
                    "amount_u64": 1,
                    "unexpected": True,
                }
            ],
            [
                {
                    "conflict_key": "object:shared",
                    "mode": "exclusive",
                    "amount_u64": 0,
                }
            ],
            [
                {
                    "conflict_key": "object:shared",
                    "mode": "unknown",
                    "amount_u64": 1,
                }
            ],
        )
        for claims in invalid_claims:
            with self.subTest(claims=claims):
                selection_event, attempt_event = attempt(
                    "p001",
                    admitted=True,
                    claims=claims,
                )
                with self.assertRaises(ContractViolation):
                    validate_event_semantics(attempt_event, [selection_event])


class WorldStepSettlementContractTests(unittest.TestCase):
    def test_settlement_requires_and_matches_its_resolver(self) -> None:
        time_event, attempts, resolver = resolution_bundle()
        validate_event_semantics(resolver, [time_event, *attempts])
        settled = settlement(attempts[0], resolver)

        validate_direct_parent_kinds(
            "action_settled",
            {"action_attempted", "world_step_resolved"},
        )
        validate_event_semantics(settled, [attempts[0], resolver])

        for mutation, parents in (
            (
                lambda item: item["payload"].update(
                    {"resolver_event_id": "resolver:wrong"}
                ),
                [attempts[0], resolver],
            ),
            (
                lambda item: item["payload"].update(
                    {"world_step_context_commitment_sha256": "c" * 64}
                ),
                [attempts[0], resolver],
            ),
            (lambda _item: None, [attempts[0]]),
        ):
            with self.subTest(mutation=mutation):
                invalid = deepcopy(settled)
                mutation(invalid)
                with self.assertRaises(ContractViolation):
                    validate_event_semantics(invalid, parents)

    def test_legacy_config_v1_golden_remains_byte_exact(self) -> None:
        engine = EcosystemEngine.create(default_config(seed=101, actor_count=3))
        engine.advance(3, snapshot_interval=2)

        self.assertEqual(
            engine.journal.digest(),
            "13196f4d766afd5a7eec3d3528720b1a1e5902e17d5b00f510564ee1cddc631b",
        )


class WorldStepMovementFactContractTests(unittest.TestCase):
    def test_dynamic_primary_fact_keeps_legacy_and_splits_world_step_move(self) -> None:
        self.assertEqual(
            expected_primary_action_fact_kind(
                {"physical_commitment": {"operation": "move"}}
            ),
            "actor_moved",
        )
        self.assertEqual(
            expected_primary_action_fact_kind(
                movement_settlement(completed=False)["payload"]
            ),
            "move_progressed",
        )
        self.assertEqual(
            expected_primary_action_fact_kind(
                movement_settlement(completed=True)["payload"]
            ),
            "actor_moved",
        )
        self.assertEqual(
            expected_primary_action_fact_kind(
                movement_settlement(
                    completed=False,
                    operation="cancel_move",
                )["payload"]
            ),
            "move_cancelled",
        )

    def test_progress_and_arrival_bind_exact_movement_results(self) -> None:
        progressed_settlement = movement_settlement(completed=False)
        progressed_result = movement_result(completed=False)
        progressed = movement_fact(
            "move_progressed",
            {
                "movement_schema_version": MOVEMENT_SCHEMA,
                "actor_id": "p001",
                "movement_result": progressed_result,
                "operation_domain": "body_movement",
            },
        )
        validate_event_semantics(progressed, [progressed_settlement])

        arrival_settlement = movement_settlement(completed=True)
        arrival_result = movement_result(completed=True)
        arrived = movement_fact(
            "actor_moved",
            {
                "actor_id": "p001",
                "from_location_id": "settlement",
                "to_location_id": "field",
                "operation_domain": "body_movement",
                "released_body_block_target_ids": [],
                "movement_schema_version": MOVEMENT_SCHEMA,
                "movement_result": arrival_result,
            },
            location_id="field",
        )
        validate_event_semantics(arrived, [arrival_settlement])

        invalid = deepcopy(progressed)
        invalid["payload"]["movement_result"]["discarded_work_u64"] = 1
        with self.assertRaisesRegex(
            ContractViolation,
            "discarded work",
        ):
            validate_event_semantics(invalid, [progressed_settlement])

    def test_pause_is_a_non_mutating_fact_bound_to_any_settled_status(self) -> None:
        self.assertIn("move_paused", WORLD_FACT_KINDS)
        self.assertNotIn("move_paused", WORLD_MUTATION_KINDS)
        for status in ("COMPLETED", "REJECTED"):
            with self.subTest(status=status):
                occupied = movement_settlement(completed=True)
                occupied["payload"]["operation"] = "emit_signal"
                occupied["payload"]["physical_commitment"] = {
                    "operation": "emit_signal"
                }
                occupied["payload"]["status"] = status
                occupied["payload"]["reason"] = (
                    "physical-preconditions-met"
                    if status == "COMPLETED"
                    else "world-step-conflict-not-admitted"
                )
                paused = movement_fact(
                    "move_paused",
                    {
                        "movement_schema_version": MOVEMENT_SCHEMA,
                        "actor_id": "p001",
                        "pending_move": pending_move(
                            started_at=TICK - 1,
                            last_progress=TICK - 1,
                        ),
                        "reason": "major-action-occupied-world-step",
                        "occupied_by_operation": "emit_signal",
                        "occupied_action_status": status,
                    },
                )
                validate_event_semantics(paused, [occupied])

                forged = deepcopy(paused)
                forged["payload"]["occupied_action_status"] = (
                    "REJECTED" if status == "COMPLETED" else "COMPLETED"
                )
                with self.assertRaisesRegex(
                    ContractViolation,
                    "occupied status",
                ):
                    validate_event_semantics(forged, [occupied])

    def test_action_and_lifecycle_cancellation_share_one_strict_payload(self) -> None:
        cancel_settlement = movement_settlement(
            completed=False,
            operation="cancel_move",
        )
        payload = {
            "movement_schema_version": MOVEMENT_SCHEMA,
            "actor_id": "p001",
            "before_pending_move": pending_move(
                started_at=TICK - 1,
                last_progress=TICK - 1,
            ),
            "reason": "actor-requested",
            "operation_domain": "body_movement",
        }
        cancelled = movement_fact("move_cancelled", deepcopy(payload))
        validate_event_semantics(cancelled, [cancel_settlement])

        lifecycle_settlement = {
            "event_id": "lifecycle-settlement:p001:death-cancel",
            "kind": "lifecycle_settled",
            "tick": TICK,
            "actor_id": "system:lifecycle",
            "location_id": "settlement",
            "payload": {
                "status": "COMPLETED",
                "subject_actor_id": "p001",
                "condition": "pending-move-cancelled-before-death",
                "reason": "pending-move-cancelled-before-death",
                "primary_fact_kind": "move_cancelled",
                "primary_fact_payload": deepcopy(payload),
                "additional_effect_commitments": [],
            },
        }
        forced = movement_fact(
            "move_cancelled",
            deepcopy(payload),
            actor_id="system:lifecycle",
        )
        validate_event_semantics(forced, [lifecycle_settlement])

        wrong_subject = deepcopy(lifecycle_settlement)
        wrong_subject["payload"]["subject_actor_id"] = "p002"
        with self.assertRaisesRegex(ContractViolation, "subject mismatch"):
            validate_event_semantics(forced, [wrong_subject])

    def test_movement_fact_roles_and_parent_kinds_are_registered(self) -> None:
        for kind, actor_id in (
            ("move_progressed", "p001"),
            ("move_paused", "p001"),
            ("move_cancelled", "system:lifecycle"),
        ):
            shaped = {
                "schema_version": SCHEMA_VERSION,
                "event_id": f"shaped:{kind}",
                "sequence": 21,
                "cycle": 0,
                "tick": TICK,
                "phase": "fact",
                "kind": kind,
                "actor_id": actor_id,
                "scope": "world",
                "owner_actor_id": None,
                "location_id": "settlement",
                "parent_event_ids": ["settlement:parent"],
                "payload": {},
                "previous_event_hash": "0" * 64,
                "event_hash": "1" * 64,
            }
            validate_event_shape(shaped)
        validate_direct_parent_kinds("move_progressed", {"action_settled"})
        validate_direct_parent_kinds("move_paused", {"action_settled"})
        validate_direct_parent_kinds("move_cancelled", {"lifecycle_settled"})

    def test_journal_and_audit_close_an_incomplete_move_as_progress(self) -> None:
        config = default_world_step_config(seed=101, actor_count=12)
        config["rules"]["mobility_work_unit_u64"] = 25
        engine = EcosystemEngine.create(config)
        engine.advance(4)
        progressed = next(
            event
            for event in engine.journal.events
            if event["kind"] == "move_progressed"
        )

        audit = run_audit(
            engine.journal,
            engine.reducer,
            cycle_ticks=engine.config["cycle_ticks"],
            check_macro=False,
            check_narrative=False,
        )
        self.assertEqual(audit["verdict"], "PASS")

        with self.assertRaisesRegex(ContractViolation, "only once"):
            engine.journal.append(
                tick=progressed["tick"],
                phase="fact",
                kind="move_progressed",
                actor_id=progressed["actor_id"],
                scope="world",
                parent_event_ids=progressed["parent_event_ids"],
                payload=progressed["payload"],
                location_id=progressed["location_id"],
            )

        truncated = engine.journal.export()[: progressed["sequence"]]
        truncated_reducer = StateReducer.replay(truncated)
        incomplete = run_audit(
            truncated,
            truncated_reducer,
            cycle_ticks=engine.config["cycle_ticks"],
            check_macro=False,
            check_narrative=False,
        )
        statuses = {
            item["check_id"]: item["status"]
            for item in incomplete["checks"]
        }
        self.assertEqual(
            statuses["settled-effect-cardinality-and-completeness"],
            "FAIL",
        )


if __name__ == "__main__":
    unittest.main()
