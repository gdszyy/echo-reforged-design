from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.civilization_experiments import experiment_e13
from mcsk_ecosystem.contracts import (
    _observable_practice_response_payload,
    validate_event_semantics,
)
from mcsk_ecosystem.errors import ContractViolation


class CivilizationCausalContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        experiment = experiment_e13()
        cls.engine = experiment.primary
        cls.chain = experiment.extra_evidence["wrong_copy_and_revision_chain"]
        cls.revision = cls.engine.journal.get(
            cls.chain["second_learning"]["memory_event_id"]
        )
        cls.interpretation = cls.engine.journal.get(
            cls.chain["second_learning"]["interpretation_event_id"]
        )
        cls.observation = cls.engine.journal.get(
            cls.chain["second_learning"]["observation_event_id"]
        )
        cls.prior_memory = cls.engine.journal.get(
            cls.chain["first_learning"]["memory_event_id"]
        )
        cls.response = cls.engine.journal.get(
            cls.chain["social_response"]["fact_event_id"]
        )
        cls.prepared = cls.engine.journal.get(
            cls.chain["social_response"]["preparation_event_id"]
        )
        cls.profile = cls.engine.journal.get(
            cls.chain["social_response"]["profile_event_id"]
        )
        cls.physical_actor = cls.engine.journal.get(
            cls.profile["payload"]["physical_actor_event_id"]
        )

    @classmethod
    def parents(
        cls,
        event: dict,
        replacements: dict[str, dict] | None = None,
    ) -> list[dict]:
        replacements = replacements or {}
        return [
            replacements.get(event_id, cls.engine.journal.get(event_id))
            for event_id in event["parent_event_ids"]
        ]

    def assert_contract_rejects(
        self,
        event: dict,
        parents: list[dict],
        message: str,
    ) -> None:
        with self.assertRaisesRegex(ContractViolation, message):
            validate_event_semantics(event, parents)

    def test_valid_profile_interpretation_memory_and_preparation_contracts(self) -> None:
        for event in (
            self.profile,
            self.observation,
            self.interpretation,
            self.prior_memory,
            self.revision,
            self.prepared,
        ):
            validate_event_semantics(event, self.parents(event))

        # Parent order is not social meaning; the same explicit parent set must
        # validate identically under a harmless ordering metamorphism.
        validate_event_semantics(
            self.revision,
            list(reversed(self.parents(self.revision))),
        )

    def test_response_projection_rejects_wrong_receiver_and_missing_response_to(self) -> None:
        wrong_receiver = deepcopy(self.response)
        wrong_receiver["payload"]["recipient_actor_id"] = "p006"
        self.assert_contract_rejects(
            self.observation,
            self.parents(
                self.observation,
                {self.response["event_id"]: wrong_receiver},
            ),
            "address the observing learner",
        )

        no_response_to = deepcopy(self.response)
        no_response_to["payload"]["trace_tokens"] = [
            token
            for token in no_response_to["payload"]["trace_tokens"]
            if not token.startswith("response-to|")
        ]
        observation = deepcopy(self.observation)
        visible_response = observation["payload"]["projection"][
            "revision_response"
        ]
        visible_response["observable_payload"] = (
            _observable_practice_response_payload(no_response_to)
        )
        self.assert_contract_rejects(
            observation,
            self.parents(
                observation,
                {self.response["event_id"]: no_response_to},
            ),
            "visibly identify exactly one learner action",
        )

    def test_revision_rejects_old_or_absent_response_causal_breaks(self) -> None:
        old_response = deepcopy(self.response)
        old_response["tick"] -= 1
        self.assert_contract_rejects(
            self.revision,
            self.parents(
                self.revision,
                {self.response["event_id"]: old_response},
            ),
            "fresh other-actor signal",
        )

        without_response_parent = [
            parent
            for parent in self.parents(self.revision)
            if parent["event_id"] != self.response["event_id"]
        ]
        self.assert_contract_rejects(
            self.revision,
            without_response_parent,
            "exactly one direct visible signal response",
        )

        interpretation = deepcopy(self.interpretation)
        interpretation["parent_event_ids"].remove(
            self.prior_memory["event_id"]
        )
        self.assert_contract_rejects(
            self.revision,
            self.parents(
                self.revision,
                {self.interpretation["event_id"]: interpretation},
            ),
            "directly continue its cited prior memory",
        )

    def test_revision_basis_cannot_disagree_with_visible_response_content(self) -> None:
        revision = deepcopy(self.revision)
        interpretation = deepcopy(self.interpretation)
        assessment = deepcopy(revision["payload"]["revision_basis"])
        assessment["expected_forms"] = ["invented-unseen-form"]
        revision["payload"]["revision_basis"] = assessment
        revision["payload"]["fragment"]["revision_assessment"] = deepcopy(
            assessment
        )
        interpretation["payload"]["response_assessment"] = deepcopy(
            assessment
        )
        interpretation["payload"]["practice_interpretation"] = deepcopy(
            revision["payload"]["fragment"]
        )
        self.assert_contract_rejects(
            revision,
            self.parents(
                revision,
                {self.interpretation["event_id"]: interpretation},
            ),
            "content and fragment hashes do not agree",
        )

    def test_response_content_metamorphism_cannot_forge_an_unchanged_revision(self) -> None:
        revision = deepcopy(self.revision)
        interpretation = deepcopy(self.interpretation)
        response = deepcopy(self.response)
        prior_fragment = self.prior_memory["payload"]["fragment"]
        prior_operation = deepcopy(prior_fragment["operation_template"])
        prior_form = prior_operation["physical_form"]

        response["payload"]["trace_tokens"] = [
            token
            for token in response["payload"]["trace_tokens"]
            if not token.startswith(("expected-form|", "observed-form|"))
        ] + [
            f"expected-form|{prior_form}",
            f"observed-form|{prior_form}",
        ]
        assessment = deepcopy(revision["payload"]["revision_basis"])
        assessment["source_operation_sha256"] = sha256_json(prior_operation)
        assessment["response_projection_sha256"] = sha256_json(
            _observable_practice_response_payload(response)
        )
        assessment["expected_forms"] = [prior_form]
        assessment["observed_forms"] = [prior_form]

        fragment = deepcopy(prior_fragment)
        fragment["observed_tick"] = revision["tick"]
        fragment["interpretation_revision_u64"] += 1
        fragment["certainty_u64"] = min(
            8, fragment["certainty_u64"] + 2
        )
        fragment["interpretation_variant"] = "literal-copy"
        fragment["copy_basis"] = deepcopy(
            revision["payload"]["fragment"]["copy_basis"]
        )
        fragment["revision_assessment"] = deepcopy(assessment)
        revision["payload"]["fragment"] = fragment
        revision["payload"]["revision_basis"] = deepcopy(assessment)
        interpretation["payload"]["practice_interpretation"] = deepcopy(
            fragment
        )
        interpretation["payload"]["response_assessment"] = deepcopy(
            assessment
        )

        self.assert_contract_rejects(
            revision,
            self.parents(
                revision,
                {
                    self.interpretation["event_id"]: interpretation,
                    self.response["event_id"]: response,
                },
            ),
            "actual copy change",
        )

    def test_repeat_interpretation_cannot_be_relabelled_as_initial_memory(self) -> None:
        forged = deepcopy(self.prior_memory)
        forged["payload"] = {
            "interpretation_event_id": self.interpretation["event_id"],
            "fragment": deepcopy(
                self.interpretation["payload"]["practice_interpretation"]
            ),
        }
        forged["parent_event_ids"] = [self.interpretation["event_id"]]
        self.assert_contract_rejects(
            forged,
            [self.interpretation],
            "cannot be emitted from a prior or response revision",
        )

    def test_profile_lineage_and_factors_are_bound_at_each_direct_use(self) -> None:
        misplaced_profile = deepcopy(self.profile)
        misplaced_profile["location_id"] = "settlement"
        self.assert_contract_rejects(
            misplaced_profile,
            [self.physical_actor],
            "initial place and time",
        )

        interpretation = deepcopy(self.interpretation)
        interpretation["payload"]["profile_factors"][
            "copy_precision_u64"
        ] += 1
        self.assert_contract_rejects(
            interpretation,
            self.parents(interpretation),
            "profile factors must equal",
        )

        undeclared = deepcopy(self.interpretation)
        undeclared["payload"].pop("profile_event_id")
        undeclared["payload"].pop("profile_factors")
        self.assert_contract_rejects(
            undeclared,
            self.parents(undeclared),
            "must declare its direct actor profile parent",
        )

        prepared = deepcopy(self.prepared)
        prepared["payload"]["decision_basis"]["profile_factors"][
            "choice_seed_u64"
        ] = (
            prepared["payload"]["decision_basis"]["profile_factors"][
                "choice_seed_u64"
            ]
            % 8
        ) + 1
        prepared["payload"]["decision_basis_sha256"] = sha256_json(
            prepared["payload"]["decision_basis"]
        )
        self.assert_contract_rejects(
            prepared,
            self.parents(prepared),
            "decision basis must be reproducible",
        )

    def test_preparation_rejects_a_split_observation_interpretation_chain(self) -> None:
        interpretation = deepcopy(
            next(
                parent
                for parent in self.parents(self.prepared)
                if parent["kind"] == "interpretation_formed"
            )
        )
        interpretation["payload"]["observation_event_id"] = (
            self.observation["event_id"]
        )
        self.assert_contract_rejects(
            self.prepared,
            self.parents(
                self.prepared,
                {interpretation["event_id"]: interpretation},
            ),
            "one causal chain",
        )


if __name__ == "__main__":
    unittest.main()
