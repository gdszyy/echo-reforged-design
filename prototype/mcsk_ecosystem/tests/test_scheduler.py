from __future__ import annotations

from itertools import permutations
import unittest
from unittest.mock import patch

from mcsk_ecosystem.canonical import keyed_u64
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.scheduler import (
    CONFLICT_RANK_NAMESPACE,
    MAX_U64,
    MAX_WORLD_STEP,
    ConflictClaim,
    PreparedAction,
    WorldStepContext,
    conflict_rank,
    rank_claims,
    rank_conflict_claimants,
)


SNAPSHOT_HASH = "a" * 64


def context(*actor_ids: str) -> WorldStepContext:
    return WorldStepContext(
        world_step=7,
        source_tick=19,
        world_snapshot_hash=SNAPSHOT_HASH,
        eligible_actor_ids=actor_ids,
        time_event_id="e-time-19",
    )


def action(
    actor_id: str,
    *claims: ConflictClaim,
    snapshot_hash: str = SNAPSHOT_HASH,
    source_context: WorldStepContext | None = None,
) -> PreparedAction:
    step = context(actor_id) if source_context is None else source_context
    prepared = PreparedAction.from_context(
        step,
        actor_id=actor_id,
        decision_id=f"decision:{actor_id}:7",
        candidate_signature=f"candidate:{actor_id}",
        physical_commitment={"operation": "take", "actor_id": actor_id},
        conflict_claims=claims,
    )
    if snapshot_hash == SNAPSHOT_HASH:
        return prepared
    return PreparedAction(
        actor_id=prepared.actor_id,
        decision_id=prepared.decision_id,
        source_snapshot_hash=snapshot_hash,
        source_world_step=prepared.source_world_step,
        source_time_event_id=prepared.source_time_event_id,
        source_context_commitment_sha256=prepared.source_context_commitment_sha256,
        candidate_signature=prepared.candidate_signature,
        physical_commitment=prepared.physical_commitment,
        conflict_claims=prepared.conflict_claims,
    )


class SchedulerContractTests(unittest.TestCase):
    def test_context_canonicalizes_actor_record_order(self) -> None:
        value = context("p003", "p001", "p002")
        self.assertEqual(value.eligible_actor_ids, ("p001", "p002", "p003"))

    def test_context_rejects_invalid_u64_hash_and_actor_ids(self) -> None:
        valid = {
            "world_step": 1,
            "source_tick": 0,
            "world_snapshot_hash": SNAPSHOT_HASH,
            "eligible_actor_ids": ("p001",),
            "time_event_id": "e-time",
        }
        for field, invalid in (
            ("world_step", True),
            ("world_step", -1),
            ("world_step", MAX_WORLD_STEP + 1),
            ("source_tick", False),
            ("source_tick", MAX_WORLD_STEP + 1),
            ("world_snapshot_hash", "not-a-hash"),
            ("world_snapshot_hash", "A" * 64),
            ("eligible_actor_ids", ("p001", "p001")),
            ("eligible_actor_ids", (" ",)),
            ("eligible_actor_ids", "p001"),
            ("time_event_id", ""),
        ):
            with self.subTest(field=field, invalid=invalid):
                values = {**valid, field: invalid}
                with self.assertRaises(ContractViolation):
                    WorldStepContext(**values)
        boundary = WorldStepContext(
            **{
                **valid,
                "world_step": MAX_WORLD_STEP,
                "source_tick": MAX_WORLD_STEP,
            }
        )
        self.assertEqual(boundary.world_step, MAX_WORLD_STEP)
        self.assertEqual(boundary.source_tick, MAX_WORLD_STEP)

    def test_claim_rejects_ambiguous_or_non_integer_amounts(self) -> None:
        for values in (
            {"conflict_key": "", "mode": "exclusive", "amount_u64": 1},
            {"conflict_key": "object:x", "mode": "shared", "amount_u64": 1},
            {"conflict_key": "object:x", "mode": "capacity", "amount_u64": True},
            {"conflict_key": "object:x", "mode": "capacity", "amount_u64": 0},
            {"conflict_key": "object:x", "mode": "capacity", "amount_u64": MAX_U64 + 1},
            {"conflict_key": "object:x", "mode": "exclusive", "amount_u64": 2},
        ):
            with self.subTest(values=values):
                with self.assertRaises(ContractViolation):
                    ConflictClaim(**values)

    def test_prepared_action_copies_commitment_and_canonicalizes_claims(self) -> None:
        commitment = {"operation": "take", "nested": {"count": 1}}
        first = ConflictClaim("z", "capacity", 2)
        second = ConflictClaim("a", "exclusive", 1)
        prepared = PreparedAction(
            actor_id="p001",
            decision_id="decision:p001:7",
            source_snapshot_hash=SNAPSHOT_HASH,
            source_world_step=7,
            source_time_event_id="e-time-19",
            source_context_commitment_sha256=context("p001").commitment_sha256,
            candidate_signature="take:item",
            physical_commitment=commitment,
            conflict_claims=[first, second],
        )
        commitment["nested"]["count"] = 99
        self.assertEqual(prepared.physical_commitment["nested"]["count"], 1)
        with self.assertRaises(TypeError):
            prepared.physical_commitment["nested"]["count"] = 2
        self.assertEqual(
            tuple(claim.conflict_key for claim in prepared.conflict_claims),
            ("a", "z"),
        )
        rebuilt = PreparedAction(
            actor_id=prepared.actor_id,
            decision_id=prepared.decision_id,
            source_snapshot_hash=prepared.source_snapshot_hash,
            source_world_step=prepared.source_world_step,
            source_time_event_id=prepared.source_time_event_id,
            source_context_commitment_sha256=(
                prepared.source_context_commitment_sha256
            ),
            candidate_signature=prepared.candidate_signature,
            physical_commitment=prepared.physical_commitment,
            conflict_claims=prepared.conflict_claims,
        )
        self.assertEqual(
            rebuilt.physical_commitment,
            prepared.physical_commitment,
        )

    def test_prepared_action_rejects_duplicate_claim_and_non_json_commitment(self) -> None:
        duplicate = ConflictClaim("object:x", "exclusive", 1)
        with self.assertRaises(ContractViolation):
            PreparedAction(
                actor_id="p001",
                decision_id="decision:p001:7",
                source_snapshot_hash=SNAPSHOT_HASH,
                source_world_step=7,
                source_time_event_id="e-time-19",
                source_context_commitment_sha256=context("p001").commitment_sha256,
                candidate_signature="take:item",
                physical_commitment={"operation": "take"},
                conflict_claims=(duplicate, duplicate),
            )
        with self.assertRaises(ContractViolation):
            PreparedAction(
                actor_id="p001",
                decision_id="decision:p001:7",
                source_snapshot_hash=SNAPSHOT_HASH,
                source_world_step=7,
                source_time_event_id="e-time-19",
                source_context_commitment_sha256=context("p001").commitment_sha256,
                candidate_signature="take:item",
                physical_commitment={"invalid": object()},
                conflict_claims=(),
            )
        cycle: list[object] = []
        cycle.append(cycle)
        with self.assertRaises(ContractViolation):
            PreparedAction.from_context(
                context("p001"),
                actor_id="p001",
                decision_id="decision:p001:7",
                candidate_signature="take:item",
                physical_commitment={"cycle": cycle},
            )
        for invalid in (1.5, -1, MAX_U64 + 1):
            with self.subTest(invalid_physical_number=invalid):
                with self.assertRaises(ContractViolation):
                    PreparedAction.from_context(
                        context("p001"),
                        actor_id="p001",
                        decision_id="decision:p001:7",
                        candidate_signature="take:item",
                        physical_commitment={"amount": invalid},
                    )

    def test_factory_rejects_ineligible_actor_and_binds_complete_context(self) -> None:
        step = context("p001")
        prepared = action("p001", source_context=step)
        self.assertEqual(prepared.source_world_step, step.world_step)
        self.assertEqual(prepared.source_time_event_id, step.time_event_id)
        self.assertEqual(
            prepared.source_context_commitment_sha256,
            step.commitment_sha256,
        )
        with self.assertRaises(ContractViolation):
            action("p999", source_context=step)

    def test_rank_uses_only_declared_stable_inputs(self) -> None:
        self.assertEqual(
            conflict_rank(23, 7, "object:x", "p001"),
            keyed_u64(
                23,
                CONFLICT_RANK_NAMESPACE,
                7,
                "object:x",
                "p001",
            ),
        )
        for invalid_seed in (True, -1, MAX_U64 + 1):
            with self.assertRaises(ContractViolation):
                conflict_rank(invalid_seed, 7, "object:x", "p001")
        with self.assertRaises(ContractViolation):
            conflict_rank(23, MAX_WORLD_STEP + 1, "object:x", "p001")


class ClaimRankingTests(unittest.TestCase):
    def test_exclusive_winner_is_independent_of_input_actor_order(self) -> None:
        claim = ConflictClaim("object:shared", "exclusive", 1)
        step = context("p003", "p001", "p002")
        actions = tuple(
            action(actor_id, claim, source_context=step)
            for actor_id in ("p003", "p001", "p002")
        )
        expected = min(
            (item.actor_id for item in actions),
            key=lambda actor_id: (
                conflict_rank(41, step.world_step, claim.conflict_key, actor_id),
                actor_id,
            ),
        )

        observed = {
            tuple(item.actor_id for item in rank_claims(step, ordering, 41))
            for ordering in permutations(actions)
        }
        self.assertEqual(observed, {(expected,)})

    def test_actor_id_breaks_an_artificial_rank_collision(self) -> None:
        claim = ConflictClaim("object:shared", "exclusive", 1)
        step = context("p003", "p001", "p002")
        actions = tuple(
            action(actor_id, claim, source_context=step)
            for actor_id in ("p003", "p001", "p002")
        )
        with patch("mcsk_ecosystem.scheduler.conflict_rank", return_value=7):
            observed = {
                tuple(item.actor_id for item in rank_claims(step, ordering, 41))
                for ordering in permutations(actions)
            }
        self.assertEqual(observed, {("p001",)})

    def test_capacity_allocation_is_explicit_and_order_independent(self) -> None:
        step = context("p003", "p001", "p002")
        actions = (
            action(
                "p003",
                ConflictClaim("gate:north", "capacity", 2),
                source_context=step,
            ),
            action(
                "p001",
                ConflictClaim("gate:north", "capacity", 2),
                source_context=step,
            ),
            action(
                "p002",
                ConflictClaim("gate:north", "capacity", 1),
                source_context=step,
            ),
        )
        ranked = sorted(
            actions,
            key=lambda item: (
                conflict_rank(73, step.world_step, "gate:north", item.actor_id),
                item.actor_id,
            ),
        )
        remaining = 3
        expected: list[str] = []
        for item in ranked:
            demand = item.conflict_claims[0].amount_u64
            if demand <= remaining:
                expected.append(item.actor_id)
                remaining -= demand

        observed = {
            tuple(
                item.actor_id
                for item in rank_claims(
                    step,
                    ordering,
                    73,
                    {"gate:north": 3},
                )
            )
            for ordering in permutations(actions)
        }
        self.assertEqual(observed, {tuple(sorted(expected))})

    def test_action_must_win_every_claim(self) -> None:
        shared_object = ConflictClaim("object:shared", "exclusive", 1)
        narrow_gate = ConflictClaim("gate:north", "capacity", 1)
        step = context("p001", "p002", "p003")
        actions = (
            action("p001", shared_object, narrow_gate, source_context=step),
            action("p002", shared_object, source_context=step),
            action("p003", narrow_gate, source_context=step),
        )
        result = rank_claims(
            step,
            actions,
            97,
            {"gate:north": 1},
        )
        accepted = {item.actor_id for item in result}

        object_winner = min(
            ("p001", "p002"),
            key=lambda actor_id: (
                conflict_rank(97, 7, "object:shared", actor_id),
                actor_id,
            ),
        )
        gate_winner = min(
            ("p001", "p003"),
            key=lambda actor_id: (
                conflict_rank(97, 7, "gate:north", actor_id),
                actor_id,
            ),
        )
        expected = {
            actor_id
            for actor_id, required_wins in {
                "p001": {object_winner, gate_winner},
                "p002": {object_winner},
                "p003": {gate_winner},
            }.items()
            if required_wins == {actor_id}
        }
        self.assertEqual(accepted, expected)

    def test_same_snapshot_cannot_replay_action_in_another_world_step(self) -> None:
        original = context("p001")
        prepared = action("p001", source_context=original)
        later = WorldStepContext(
            world_step=original.world_step + 1,
            source_tick=original.source_tick,
            world_snapshot_hash=original.world_snapshot_hash,
            eligible_actor_ids=original.eligible_actor_ids,
            time_event_id="e-time-20",
        )
        with self.assertRaises(ContractViolation):
            rank_claims(later, (prepared,), seed=5)

    def test_uncontested_actions_are_returned_in_stable_actor_order(self) -> None:
        step = context("p001", "p002", "p003")
        actions = tuple(
            action(actor_id, source_context=step)
            for actor_id in ("p003", "p001", "p002")
        )
        result = rank_conflict_claimants(
            step,
            actions,
            seed=5,
        )
        self.assertEqual(
            tuple(item.actor_id for item in result),
            ("p001", "p002", "p003"),
        )

    def test_resolution_fails_closed_at_scheduler_boundaries(self) -> None:
        exclusive = ConflictClaim("shared", "exclusive", 1)
        capacity = ConflictClaim("shared", "capacity", 1)
        valid_context = context("p001", "p002")
        valid_actions = (
            action("p001", exclusive, source_context=valid_context),
            action("p002", exclusive, source_context=valid_context),
        )

        cases = (
            (
                valid_context,
                (valid_actions[0], valid_actions[0]),
                1,
                None,
                "duplicate actor",
            ),
            (
                valid_context,
                (valid_actions[0],),
                1,
                None,
                "eligible coverage",
            ),
            (
                valid_context,
                (
                    valid_actions[0],
                    PreparedAction(
                        actor_id="p002",
                        decision_id=valid_actions[0].decision_id,
                        source_snapshot_hash=SNAPSHOT_HASH,
                        source_world_step=valid_context.world_step,
                        source_time_event_id=valid_context.time_event_id,
                        source_context_commitment_sha256=valid_context.commitment_sha256,
                        candidate_signature="other",
                        physical_commitment={},
                        conflict_claims=(exclusive,),
                    ),
                ),
                1,
                None,
                "duplicate decision",
            ),
            (
                valid_context,
                (
                    valid_actions[0],
                    action(
                        "p002",
                        exclusive,
                        snapshot_hash="b" * 64,
                        source_context=valid_context,
                    ),
                ),
                1,
                None,
                "snapshot mismatch",
            ),
            (
                valid_context,
                (
                    action("p001", exclusive, source_context=valid_context),
                    action("p002", capacity, source_context=valid_context),
                ),
                1,
                {"shared": 1},
                "mixed modes",
            ),
            (
                context("p001"),
                (
                    action(
                        "p001",
                        ConflictClaim("gate", "capacity", 1),
                        source_context=context("p001"),
                    ),
                ),
                1,
                None,
                "missing capacity",
            ),
            (
                context("p001"),
                (
                    action(
                        "p001",
                        ConflictClaim("gate", "capacity", 1),
                        source_context=context("p001"),
                    ),
                ),
                1,
                {"gate": True},
                "boolean capacity",
            ),
        )
        for step, actions, seed, capacities, label in cases:
            with self.subTest(label=label):
                with self.assertRaises(ContractViolation):
                    rank_claims(step, actions, seed, capacities)


if __name__ == "__main__":
    unittest.main()
