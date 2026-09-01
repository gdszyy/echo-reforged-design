from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.resident_learning import (
    EPISTEMIC_NATURALISTIC_RULE,
    EPISTEMIC_SYMBOLIC_BELIEF,
    OUTCOME_EXPOSURE,
    OUTCOME_FAILURE,
    PACK_KIND_SOURCE_LINEAGE,
    PACK_KIND_UPDATE_REVISION,
    SOURCE_DIRECT_OUTCOME,
    SOURCE_EXPRESSION_OR_RECORD,
    build_learning_source,
    form_learning_rule,
    instantiate_record_template,
    resolve_resident_learning_packs,
    revise_learning_rule,
    source_template_by_id,
)
from mcsk_ecosystem.resident_learning_fixture import (
    create_resident_learning_fixture,
)
from mcsk_ecosystem.state import StateReducer


class ResidentLearningFailureBranchTests(unittest.TestCase):
    def setUp(self) -> None:
        config = create_resident_learning_fixture().engine.config
        packs = resolve_resident_learning_packs(config["resident_learning"])
        self.source_pack = packs[PACK_KIND_SOURCE_LINEAGE]
        self.update_pack = packs[PACK_KIND_UPDATE_REVISION]

    def _source(
        self,
        source_id: str,
        *,
        stage: str,
        root: str,
        outcome: str,
        epistemic_kind: str,
        failure_reason: str | None = None,
    ) -> dict:
        return build_learning_source(
            source_id=source_id,
            stage=stage,
            root_source_id=root,
            evidence_event_ids=[f"event:{source_id}"],
            carrier_object_id=(
                "object:test-record"
                if stage == SOURCE_EXPRESSION_OR_RECORD
                else None
            ),
            template_id=(
                "symbolic-rest-belief"
                if epistemic_kind == EPISTEMIC_SYMBOLIC_BELIEF
                else None
            ),
            epistemic_kind=epistemic_kind,
            outcome=outcome,
            failure_reason=failure_reason,
            payload={"source_id": source_id},
        )

    def _semantics(self, *, symbolic: bool) -> dict:
        template_id = (
            "symbolic-rest-belief" if symbolic else "natural-rest-evidence"
        )
        return instantiate_record_template(
            source_template_by_id(self.source_pack, template_id),
            actor_id="p006",
        )

    def test_failure_has_retained_narrowed_lowered_and_exit_branches(self) -> None:
        base_source = self._source(
            "base-direct",
            stage=SOURCE_DIRECT_OUTCOME,
            root="root:base-direct",
            outcome=OUTCOME_EXPOSURE,
            epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
        )
        base = form_learning_rule(
            actor_id="p006",
            rule_id="rule:base",
            source_event_id="event:base-direct",
            source=base_source,
            semantics=self._semantics(symbolic=False),
            tick=1,
            update_pack=self.update_pack,
        )
        failure = self._source(
            "failure-default",
            stage=SOURCE_DIRECT_OUTCOME,
            root="root:failure-default",
            outcome=OUTCOME_FAILURE,
            epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
            failure_reason="attempt-rejected",
        )
        lowered, lowered_branch = revise_learning_rule(
            base,
            source_event_id="event:failure-default",
            source=failure,
            tick=2,
            update_pack=self.update_pack,
        )
        self.assertEqual(lowered_branch, "confidence-lowered")
        self.assertEqual(lowered["confidence_u64"], 35)

        narrowed, narrowed_branch = revise_learning_rule(
            base,
            source_event_id="event:failure-context",
            source=self._source(
                "failure-context",
                stage=SOURCE_DIRECT_OUTCOME,
                root="root:failure-context",
                outcome=OUTCOME_FAILURE,
                epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
                failure_reason="tool-unavailable",
            ),
            tick=2,
            update_pack=self.update_pack,
            contextual_failure=True,
        )
        self.assertEqual(narrowed_branch, "context-narrowed")
        self.assertIn(
            "exclude-context:tool-unavailable",
            narrowed["applicability"]["preconditions"],
        )

        weak_source = self._source(
            "weak-record",
            stage=SOURCE_EXPRESSION_OR_RECORD,
            root="root:weak-record",
            outcome=OUTCOME_EXPOSURE,
            epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
        )
        weak = form_learning_rule(
            actor_id="p006",
            rule_id="rule:weak",
            source_event_id="event:weak-record",
            source=weak_source,
            semantics=self._semantics(symbolic=False),
            tick=1,
            update_pack=self.update_pack,
        )
        exited, exited_branch = revise_learning_rule(
            weak,
            source_event_id="event:failure-exit",
            source=self._source(
                "failure-exit",
                stage=SOURCE_DIRECT_OUTCOME,
                root="root:failure-exit",
                outcome=OUTCOME_FAILURE,
                epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
                failure_reason="attempt-rejected",
            ),
            tick=2,
            update_pack=self.update_pack,
        )
        self.assertEqual(exited_branch, "exit-suppressed")
        self.assertEqual(exited["lifecycle"]["status"], "suppressed")

        symbolic_source = self._source(
            "symbolic-one",
            stage=SOURCE_EXPRESSION_OR_RECORD,
            root="root:symbolic-one",
            outcome=OUTCOME_EXPOSURE,
            epistemic_kind=EPISTEMIC_SYMBOLIC_BELIEF,
        )
        symbolic = form_learning_rule(
            actor_id="p006",
            rule_id="rule:symbolic",
            source_event_id="event:symbolic-one",
            source=symbolic_source,
            semantics=self._semantics(symbolic=True),
            tick=1,
            update_pack=self.update_pack,
        )
        symbolic_two, _ = revise_learning_rule(
            symbolic,
            source_event_id="event:symbolic-two",
            source=self._source(
                "symbolic-two",
                stage=SOURCE_EXPRESSION_OR_RECORD,
                root="root:symbolic-two",
                outcome=OUTCOME_EXPOSURE,
                epistemic_kind=EPISTEMIC_SYMBOLIC_BELIEF,
            ),
            tick=2,
            update_pack=self.update_pack,
        )
        retained, retained_branch = revise_learning_rule(
            symbolic_two,
            source_event_id="event:symbolic-failure",
            source=self._source(
                "symbolic-failure",
                stage=SOURCE_DIRECT_OUTCOME,
                root="root:symbolic-failure",
                outcome=OUTCOME_FAILURE,
                epistemic_kind=EPISTEMIC_SYMBOLIC_BELIEF,
                failure_reason="expected-relief-not-observed",
            ),
            tick=3,
            update_pack=self.update_pack,
        )
        self.assertEqual(retained_branch, "interpretation-retained")
        self.assertEqual(retained["epistemic_kind"], EPISTEMIC_SYMBOLIC_BELIEF)
        self.assertEqual(retained["content"], symbolic["content"])


class ResidentLearningReplayLifecycleTests(unittest.TestCase):
    def test_supersede_forget_replay_and_snapshot_resume_are_exact(self) -> None:
        continuous = create_resident_learning_fixture().engine
        continuous.advance(41)
        p005 = continuous.state["resident_learning"]["actors"]["p005"]
        common_rules = [
            rule
            for rule in p005["rules"].values()
            if rule["semantic_slot"] == "common-root-rest-copy"
        ]
        self.assertEqual(
            {rule["lifecycle"]["status"] for rule in common_rules},
            {"superseded", "forgotten"},
        )
        self.assertTrue(
            any(
                item["kind"] == "resident_rule_lifecycle_changed"
                and item["rule"]["lifecycle"]["status"] == "forgotten"
                for item in p005["rule_history"]
            )
        )

        replayed = EcosystemEngine.from_events(
            deepcopy(continuous.config), continuous.journal.export()
        )
        self.assertEqual(replayed.state, continuous.state)
        self.assertEqual(
            replayed.journal.canonical_bytes(), continuous.journal.canonical_bytes()
        )

        prefix_events = [
            event for event in continuous.journal.export() if event["tick"] <= 5
        ]
        prefix = EcosystemEngine.from_events(
            deepcopy(continuous.config), prefix_events
        )
        snapshot = prefix.capture_snapshot()
        verified = StateReducer.from_verified_snapshot(
            snapshot["state"],
            sequence=snapshot["sequence"],
            prior_events=prefix_events,
        )
        self.assertEqual(verified.snapshot_hash(), snapshot["state_hash"])
        prefix.advance(continuous.current_tick - prefix.current_tick)
        self.assertEqual(prefix.state, continuous.state)
        self.assertEqual(
            prefix.journal.canonical_bytes(), continuous.journal.canonical_bytes()
        )


if __name__ == "__main__":
    unittest.main()
