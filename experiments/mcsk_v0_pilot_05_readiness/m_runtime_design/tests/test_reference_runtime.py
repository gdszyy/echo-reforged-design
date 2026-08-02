from __future__ import annotations

import ast
import copy
import inspect
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

import example_replay  # noqa: E402
import reference_runtime as runtime  # noqa: E402


class RuntimeFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = runtime.load_json_strict(PACKAGE_ROOT / "consumer-policy.json")
        self.session = runtime.load_json_strict(PACKAGE_ROOT / "example-session.json")
        self.visible = copy.deepcopy(
            self.session["variants"]["identified_source"]["perceived_source_event"]
        )
        self.confirmation = copy.deepcopy(self.session["confirmation"])

    def formation(self, *, priority: int = 6) -> dict:
        formed = runtime.form_source_memory_event(self.visible, priority, self.policy)
        self.assertIsNotNone(formed)
        return formed

    def states(self, *, priority: int = 6, updates: list[dict] | None = None) -> list[dict]:
        events = [self.formation(priority=priority)]
        if updates:
            events.extend(updates)
        return self.reduce(events)

    def ordinary_cause(self, *, event_id: str, cause_kind: str, tick: int, actor_id: str = "A") -> dict:
        return {
            "cause_event_id": f"cause:{event_id}",
            "cause_kind": cause_kind,
            "actor_id": actor_id,
            "tick": tick,
            "semantic_payload_sha256": "0" * 64,
        }

    def cause_records_for(self, events: list[dict]) -> list[dict]:
        return [
            self.ordinary_cause(
                event_id=event["memory_event_id"],
                cause_kind=event["cause_kind"],
                tick=event["tick"],
                actor_id=event["owner_actor_id"],
            )
            for event in events
            if event["event_kind"] != "SOURCE_MEMORY_FORMED"
        ]

    def reduce(
        self,
        events: list[dict],
        *,
        perceptions: list[dict] | None = None,
        owner_actor_id: str = "A",
    ) -> list[dict]:
        return runtime.reduce_source_memory_events(
            events,
            [copy.deepcopy(self.visible)] if perceptions is None else perceptions,
            self.cause_records_for(events),
            owner_actor_id,
            self.confirmation["decision_context"]["tick"],
            self.policy,
        )

    def decision_envelope(
        self,
        *,
        states: list[dict] | object = ...,
        context: dict | None = None,
        current_q: dict | None | object = ...,
        base_candidates: list[dict] | None = None,
    ) -> dict:
        if current_q is ...:
            current_q = copy.deepcopy(self.confirmation["current_q_trace"])
        copied_base = copy.deepcopy(
            self.confirmation["base_candidates"] if base_candidates is None else base_candidates
        )
        copied_context = copy.deepcopy(
            self.confirmation["decision_context"] if context is None else context
        )
        copied_q = copy.deepcopy(current_q)
        if states is not ...:
            return runtime._assemble_from_reduced_states(
                copied_base,
                copied_context,
                copied_q,
                copy.deepcopy(states),
                self.policy,
            )
        formation = self.formation()
        return runtime.assemble_decision_envelope(
            copied_base,
            copied_context,
            copied_q,
            [formation],
            [copy.deepcopy(self.visible)],
            [],
            self.policy,
        )

    def endpoint(self, **kwargs: object) -> dict:
        envelope = self.decision_envelope(**kwargs)
        selector_input = envelope["selector_input"]
        sidecar = envelope["private_trace_sidecar"]
        return {
            **selector_input,
            **sidecar,
            "private_consumer_traces": sidecar["consumer_traces"],
        }


class ContractAndFormationTests(RuntimeFixture):
    def test_policy_is_valid_and_minimal(self) -> None:
        runtime.validate_consumer_policy(self.policy)
        self.assertEqual(
            set(self.policy),
            {
                "schema_version",
                "policy_id",
                "consumer_id",
                "state_kind",
                "endpoint_stage",
                "candidate_semantic_fields",
                "limits",
            },
        )

    def test_reference_limits_are_frozen_not_caller_expandable(self) -> None:
        expanded = copy.deepcopy(self.policy)
        for name in expanded["limits"]:
            expanded["limits"][name] = 10**12
        with self.assertRaisesRegex(runtime.RuntimeContractError, "policy limit drift"):
            runtime.validate_consumer_policy(expanded)

    def test_allowed_source_event_and_string_limits_fail_closed(self) -> None:
        context = copy.deepcopy(self.confirmation["decision_context"])
        context["allowed_source_event_ids"] = [
            f"event:{index}"
            for index in range(self.policy["limits"]["max_allowed_source_event_ids"] + 1)
        ]
        with self.assertRaisesRegex(runtime.RuntimeContractError, "allowed_source_event_ids limit exceeded"):
            self.endpoint(context=context)
        current_q = copy.deepcopy(self.confirmation["current_q_trace"])
        current_q["trace_id"] = "q" * (self.policy["limits"]["max_string_characters"] + 1)
        with self.assertRaisesRegex(runtime.RuntimeContractError, "frozen string limit"):
            self.endpoint(current_q=current_q)

    def test_visible_identity_forms_source_memory_with_perception_cause(self) -> None:
        event = self.formation()
        self.assertEqual(event["owner_actor_id"], "A")
        self.assertEqual(event["payload"]["source_actor_id"], "B")
        self.assertEqual(event["cause_event_id"], self.visible["perception_id"])
        self.assertEqual(event["cause_kind"], "PERCEPTION")

    def test_unknown_identity_never_forms_then_deletes_memory(self) -> None:
        unknown = copy.deepcopy(
            self.session["variants"]["identity_unknown"]["perceived_source_event"]
        )
        self.assertIsNone(runtime.form_source_memory_event(unknown, 6, self.policy))
        self.assertEqual(
            runtime.reduce_source_memory_events([], [unknown], [], "A", 4, self.policy),
            [],
        )

    def test_masked_perception_cannot_carry_hidden_source_actor(self) -> None:
        masked = copy.deepcopy(self.visible)
        masked["source_identity_visible"] = False
        with self.assertRaisesRegex(runtime.RuntimeContractError, "must not carry"):
            runtime.form_source_memory_event(masked, 6, self.policy)

    def test_perception_rejects_hidden_truth_or_social_field(self) -> None:
        for forbidden in ("hidden_truth", "social_label"):
            with self.subTest(forbidden=forbidden):
                observation = copy.deepcopy(self.visible)
                observation[forbidden] = "B"
                with self.assertRaisesRegex(runtime.RuntimeContractError, "field drift"):
                    runtime.form_source_memory_event(observation, 6, self.policy)

    def test_current_q_rejects_experiment_or_social_field(self) -> None:
        for forbidden in ("arm", "identity_mask", "hidden_truth", "result", "social_label"):
            with self.subTest(forbidden=forbidden):
                current_q = copy.deepcopy(self.confirmation["current_q_trace"])
                current_q[forbidden] = "forbidden"
                with self.assertRaisesRegex(runtime.RuntimeContractError, "field drift"):
                    self.endpoint(current_q=current_q)

    def test_current_q_kind_is_frozen_to_request_or_visible_clue(self) -> None:
        for forbidden_kind in ("experiment_variant", "outcome", "social_label", "arbitrary_event"):
            with self.subTest(kind=forbidden_kind):
                current_q = copy.deepcopy(self.confirmation["current_q_trace"])
                current_q["kind"] = forbidden_kind
                with self.assertRaisesRegex(runtime.RuntimeContractError, "unsupported current Q kind"):
                    self.endpoint(current_q=current_q)
        visible_clue = copy.deepcopy(self.confirmation["current_q_trace"])
        visible_clue["kind"] = "current_visible_clue"
        self.assertEqual(self.endpoint(current_q=visible_clue)["consumer_status"], "CONTRIBUTED")

    def test_memory_state_rejects_future_candidate_and_social_fields_even_without_q(self) -> None:
        for forbidden in ("candidate_template", "future_response", "gratitude", "debt", "social_label"):
            with self.subTest(forbidden=forbidden):
                states = self.states()
                states[0][forbidden] = "forbidden"
                with self.assertRaisesRegex(runtime.RuntimeContractError, "field drift"):
                    self.endpoint(states=states, current_q=None)

    def test_uint64_rejects_bool_negative_and_overflow(self) -> None:
        for invalid in (True, -1, 2**64):
            with self.subTest(invalid=invalid):
                with self.assertRaises(runtime.RuntimeContractError):
                    runtime.form_source_memory_event(self.visible, invalid, self.policy)

    def test_strict_json_rejects_duplicate_key_and_nonfinite_number(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            duplicate = Path(directory) / "duplicate.json"
            duplicate.write_text('{"a":1,"a":2}', encoding="utf-8")
            with self.assertRaisesRegex(runtime.RuntimeContractError, "duplicate JSON key"):
                runtime.load_json_strict(duplicate)
            nonfinite = Path(directory) / "nonfinite.json"
            nonfinite.write_text('{"a":NaN}', encoding="utf-8")
            with self.assertRaisesRegex(runtime.RuntimeContractError, "non-finite"):
                runtime.load_json_strict(nonfinite)

    def test_q_payload_digest_is_strict_and_affects_fixed_q_hash(self) -> None:
        endpoint = self.endpoint()
        changed = copy.deepcopy(self.confirmation["current_q_trace"])
        changed["semantic_payload_sha256"] = "0" * 64
        changed_endpoint = self.endpoint(current_q=changed)
        self.assertNotEqual(
            endpoint["current_q_trace_sha256"], changed_endpoint["current_q_trace_sha256"]
        )
        changed["semantic_payload_sha256"] = "ABC"
        with self.assertRaisesRegex(runtime.RuntimeContractError, "64-character"):
            self.endpoint(current_q=changed)

    def test_current_q_is_bound_to_recipient_and_decision(self) -> None:
        wrong_recipient = copy.deepcopy(self.confirmation["current_q_trace"])
        wrong_recipient["recipient_actor_id"] = "X"
        with self.assertRaisesRegex(runtime.RuntimeContractError, "recipient must equal"):
            self.endpoint(current_q=wrong_recipient)
        replayed = copy.deepcopy(self.confirmation["current_q_trace"])
        replayed["decision_id"] = "decision:A:later"
        with self.assertRaisesRegex(runtime.RuntimeContractError, "decision binding mismatch"):
            self.endpoint(current_q=replayed)

    def test_current_q_must_be_first_bound_boundary_with_positive_inbox_revision(self) -> None:
        later_boundary = copy.deepcopy(self.confirmation["current_q_trace"])
        later_boundary["boundary_sequence_u64"] = 2
        with self.assertRaisesRegex(runtime.RuntimeContractError, "first qualified boundary"):
            self.endpoint(current_q=later_boundary)
        invalid_revision = copy.deepcopy(self.confirmation["current_q_trace"])
        invalid_revision["inbox_revision_u64"] = 0
        with self.assertRaisesRegex(runtime.RuntimeContractError, "revision must be positive"):
            self.endpoint(current_q=invalid_revision)


class MemoryReducerTests(RuntimeFixture):
    def update(
        self,
        *,
        event_id: str,
        event_kind: str,
        tick: int,
        value: bool | int,
        cause_kind: str = "INTERFERENCE",
        state_id: str | None = None,
        owner_actor_id: str = "A",
    ) -> dict:
        formation = self.formation()
        cause_record = self.ordinary_cause(
            event_id=event_id,
            cause_kind=cause_kind,
            tick=tick,
            actor_id=owner_actor_id,
        )
        return runtime.make_memory_update_event(
            memory_event_id=event_id,
            event_kind=event_kind,
            state_id=formation["state_id"] if state_id is None else state_id,
            owner_actor_id=owner_actor_id,
            cause_record=cause_record,
            value=value,
        )

    def test_reducer_derives_callable_priority_and_revision(self) -> None:
        formation = self.formation()
        events = [
            formation,
            self.update(event_id="memory-update:callability", event_kind="CALLABILITY_CHANGED", tick=2, value=False),
            self.update(event_id="memory-update:priority", event_kind="PRIORITY_CHANGED", tick=3, value=9, cause_kind="NEW_EVIDENCE"),
        ]
        state = self.reduce(events)[0]
        self.assertFalse(state["callable"])
        self.assertEqual(state["priority_u64"], 9)
        self.assertEqual(state["revision"], 3)
        self.assertEqual(state["last_cause_kind"], "NEW_EVIDENCE")

    def test_input_event_order_is_normalized(self) -> None:
        formation = self.formation()
        update = self.update(
            event_id="memory-update:callability",
            event_kind="CALLABILITY_CHANGED",
            tick=2,
            value=False,
        )
        forward = self.reduce([formation, update])
        reversed_input = self.reduce([update, formation])
        self.assertEqual(runtime.canonical_json_bytes(forward), runtime.canonical_json_bytes(reversed_input))

    def test_update_before_formation_is_rejected(self) -> None:
        update = self.update(
            event_id="memory-update:early",
            event_kind="CALLABILITY_CHANGED",
            tick=0,
            value=False,
        )
        with self.assertRaisesRegex(runtime.RuntimeContractError, "precedes formation"):
            self.reduce([self.formation(), update])

    def test_update_tick_must_strictly_advance(self) -> None:
        update = self.update(
            event_id="memory-update:same-tick",
            event_kind="CALLABILITY_CHANGED",
            tick=1,
            value=False,
        )
        with self.assertRaisesRegex(runtime.RuntimeContractError, "tick must advance"):
            self.reduce([self.formation(), update])

    def test_forgotten_memory_is_terminal(self) -> None:
        forgotten = self.update(
            event_id="memory-update:forgotten",
            event_kind="RETENTION_CHANGED",
            tick=2,
            value=False,
            cause_kind="NON_USE",
        )
        restore = self.update(
            event_id="memory-update:restore",
            event_kind="RETENTION_CHANGED",
            tick=3,
            value=True,
            cause_kind="NEW_EVIDENCE",
        )
        with self.assertRaisesRegex(runtime.RuntimeContractError, "cannot be restored"):
            self.reduce([self.formation(), forgotten, restore])

    def test_lod_story_and_outcome_are_not_legal_memory_causes(self) -> None:
        for cause in ("LOD_CHANGE", "STORY_REQUIREMENT", "OUTCOME", "EVALUATION_VARIANT"):
            with self.subTest(cause=cause):
                with self.assertRaisesRegex(runtime.RuntimeContractError, "unsupported ordinary memory cause"):
                    self.update(
                        event_id=f"memory-update:{cause}",
                        event_kind="RETENTION_CHANGED",
                        tick=2,
                        value=False,
                        cause_kind=cause,
                    )

    def test_duplicate_event_and_duplicate_formation_are_rejected(self) -> None:
        formation = self.formation()
        with self.assertRaisesRegex(runtime.RuntimeContractError, "duplicate memory_event_id"):
            self.reduce([formation, copy.deepcopy(formation)])
        second = copy.deepcopy(formation)
        second["memory_event_id"] = "memory-event:second-formation"
        with self.assertRaisesRegex(runtime.RuntimeContractError, "not perception-derived"):
            self.reduce([formation, second])

    def test_memory_owner_cannot_change(self) -> None:
        update = self.update(
            event_id="memory-update:wrong-owner",
            event_kind="CALLABILITY_CHANGED",
            tick=2,
            value=False,
            owner_actor_id="X",
        )
        with self.assertRaisesRegex(runtime.RuntimeContractError, "ordinary cause ledger owner mismatch"):
            self.reduce([self.formation(), update])

    def test_direct_update_without_formation_is_rejected(self) -> None:
        update = self.update(
            event_id="memory-update:orphan",
            event_kind="CALLABILITY_CHANGED",
            tick=2,
            value=False,
        )
        with self.assertRaisesRegex(runtime.RuntimeContractError, "precedes formation"):
            self.reduce([update])

    def test_formation_without_bound_perception_ledger_is_rejected(self) -> None:
        formation = self.formation()
        with self.assertRaisesRegex(runtime.RuntimeContractError, "missing from perception ledger"):
            self.reduce([formation], perceptions=[])

    def test_formation_payload_or_perception_commitment_tamper_is_rejected(self) -> None:
        payload_tamper = self.formation()
        payload_tamper["payload"]["source_actor_id"] = "X"
        with self.assertRaisesRegex(runtime.RuntimeContractError, "does not match perception"):
            self.reduce([payload_tamper])
        commitment_tamper = self.formation()
        commitment_tamper["cause_commitment_sha256"] = "0" * 64
        with self.assertRaisesRegex(runtime.RuntimeContractError, "commitment mismatch"):
            self.reduce([commitment_tamper])

    def test_update_without_bound_ordinary_cause_record_is_rejected(self) -> None:
        update = self.update(
            event_id="memory-update:missing-cause",
            event_kind="CALLABILITY_CHANGED",
            tick=2,
            value=False,
        )
        with self.assertRaisesRegex(runtime.RuntimeContractError, "missing from ordinary cause ledger"):
            runtime.reduce_source_memory_events(
                [self.formation(), update],
                [self.visible],
                [],
                "A",
                4,
                self.policy,
            )

    def test_future_memory_update_cannot_enter_earlier_snapshot(self) -> None:
        future = self.update(
            event_id="memory-update:future",
            event_kind="PRIORITY_CHANGED",
            tick=100,
            value=9,
            cause_kind="NEW_EVIDENCE",
        )
        with self.assertRaisesRegex(runtime.RuntimeContractError, "future ordinary cause"):
            self.reduce([self.formation(), future])


class ConsumerBehaviorTests(RuntimeFixture):
    def test_identified_source_adds_concrete_candidate_but_does_not_select(self) -> None:
        endpoint = self.endpoint()
        signatures = {item["signature"] for item in endpoint["candidate_semantic_projection"]}
        self.assertEqual(
            signatures,
            {"inspect-current-request", "prepare-loaded-object-for-current-q-actor"},
        )
        emitted = next(
            item
            for item in endpoint["candidate_semantic_projection"]
            if item["signature"] == "prepare-loaded-object-for-current-q-actor"
        )
        self.assertEqual(emitted["target_actor_id"], self.confirmation["current_q_trace"]["actor_id"])
        self.assertEqual(endpoint["selection_status"], "NOT_STARTED_OUTSIDE_REFERENCE_BOUNDARY")
        self.assertEqual(endpoint["world_mutation_status"], "NOT_STARTED_OUTSIDE_REFERENCE_BOUNDARY")

    def test_priority_threshold_is_inclusive_and_below_threshold_is_valid_zero(self) -> None:
        at_threshold = self.states(priority=5)
        below = self.states(priority=4)
        self.assertEqual(self.endpoint(states=at_threshold)["consumer_status"], "CONTRIBUTED")
        below_endpoint = self.endpoint(states=below)
        self.assertEqual(below_endpoint["consumer_status"], "NO_ELIGIBLE_CONTRIBUTION")
        trace = below_endpoint["private_consumer_traces"][0]
        self.assertFalse(trace["predicates"]["priority_at_or_above_threshold"])

    def test_actor_event_owner_and_formation_time_mismatches_do_not_contribute(self) -> None:
        mutations = {
            "source_actor_id": "X",
            "source_event_id": "OTHER-EVENT",
            "formed_tick": self.confirmation["current_q_trace"]["tick"],
        }
        predicate = {
            "source_actor_id": "source_actor_matches_q",
            "source_event_id": "source_event_allowed",
            "formed_tick": "formed_before_q",
        }
        for field, value in mutations.items():
            with self.subTest(field=field):
                states = self.states()
                states[0][field] = value
                if field == "formed_tick":
                    states[0]["last_updated_tick"] = value
                endpoint = self.endpoint(states=states)
                self.assertEqual(endpoint["consumer_status"], "NO_ELIGIBLE_CONTRIBUTION")
                self.assertFalse(endpoint["private_consumer_traces"][0]["predicates"][predicate[field]])

    def test_cross_actor_private_state_injection_fails_closed_without_trace(self) -> None:
        states = self.states()
        states[0]["owner_actor_id"] = "X"
        with self.assertRaisesRegex(runtime.RuntimeContractError, "owner isolation breach"):
            self.decision_envelope(states=states)

    def test_future_private_state_snapshot_fails_closed(self) -> None:
        states = self.states()
        states[0]["last_updated_tick"] = 100
        with self.assertRaisesRegex(runtime.RuntimeContractError, "future decision tick"):
            self.decision_envelope(states=states)

    def test_noncallable_and_forgotten_states_remain_inspected_but_do_not_contribute(self) -> None:
        for field in ("callable", "retained"):
            with self.subTest(field=field):
                states = self.states()
                states[0][field] = False
                if field == "retained":
                    states[0]["callable"] = False
                endpoint = self.endpoint(states=states)
                self.assertEqual(endpoint["consumer_status"], "NO_ELIGIBLE_CONTRIBUTION")
                self.assertFalse(endpoint["private_consumer_traces"][0]["predicates"][field])

    def test_domain_mismatch_produces_no_candidate_with_state_trace(self) -> None:
        context = copy.deepcopy(self.confirmation["decision_context"])
        context["ordinary_affordances"][0]["operation_domain"] = "path_observation"
        endpoint = self.endpoint(context=context)
        self.assertEqual(endpoint["consumer_status"], "NO_ELIGIBLE_CONTRIBUTION")
        trace = endpoint["private_consumer_traces"][0]
        self.assertFalse(trace["eligible"])
        self.assertFalse(trace["predicates"]["affordance_domain_matches"])
        self.assertEqual(trace["matched_affordance_ids"], [])

    def test_no_current_q_or_not_arrived_preserves_base_candidates(self) -> None:
        without_q = self.endpoint(current_q=None)
        not_arrived = copy.deepcopy(self.confirmation["current_q_trace"])
        not_arrived["arrived"] = False
        not_arrived_endpoint = self.endpoint(current_q=not_arrived)
        for endpoint in (without_q, not_arrived_endpoint):
            self.assertEqual(endpoint["consumer_status"], "NO_ARRIVED_CURRENT_Q")
            self.assertEqual(len(endpoint["candidate_semantic_projection"]), 1)
            self.assertEqual(endpoint["private_consumer_traces"], [])

    def test_semantic_duplicates_are_unioned_while_provenance_traces_remain(self) -> None:
        states = self.states()
        duplicate = copy.deepcopy(states[0])
        duplicate["state_id"] = "source-memory:independent-provenance"
        duplicate["last_cause_event_id"] = "perception:independent"
        endpoint = self.endpoint(states=[states[0], duplicate])
        self.assertEqual(len(endpoint["candidate_semantic_projection"]), 2)
        self.assertEqual(len(endpoint["private_consumer_traces"]), 2)
        hashes = [trace["candidate_semantic_sha256"] for trace in endpoint["private_consumer_traces"]]
        self.assertEqual(hashes[0], hashes[1])

    def test_duplicate_private_state_id_is_rejected(self) -> None:
        state = self.states()[0]
        with self.assertRaisesRegex(runtime.RuntimeContractError, "duplicate private state_id"):
            self.endpoint(states=[state, copy.deepcopy(state)])

    def test_state_id_and_audit_parent_changes_do_not_change_candidate_semantics(self) -> None:
        original = self.states()
        renamed = copy.deepcopy(original)
        renamed[0]["state_id"] = "source-memory:renamed"
        renamed[0]["last_cause_event_id"] = "cause:renamed"
        left = self.endpoint(states=original)
        right = self.endpoint(states=renamed)
        self.assertEqual(
            left["candidate_semantic_projection_sha256"],
            right["candidate_semantic_projection_sha256"],
        )
        self.assertNotEqual(left["private_consumer_traces"], right["private_consumer_traces"])

    def test_memory_affordance_and_base_input_order_do_not_change_semantic_endpoint(self) -> None:
        states = self.states()
        second = copy.deepcopy(states[0])
        second["state_id"] = "source-memory:second"
        second["source_event_id"] = "T0-WATER-MOVE-02"
        context = copy.deepcopy(self.confirmation["decision_context"])
        context["allowed_source_event_ids"].append("T0-WATER-MOVE-02")
        affordance = copy.deepcopy(context["ordinary_affordances"][0])
        affordance["affordance_id"] = "ordinary-loaded-object-release"
        affordance["signature"] = "release-loaded-object-for-current-q-actor"
        affordance["primitives"] = ["release_loaded_object"]
        affordance["operation_intent"] = "release-object-for-current-q-actor"
        affordance["local_change"] = "release_loaded_object"
        affordance["expected_observable"] = "loaded-object-released-for-current-q-actor"
        context["ordinary_affordances"].append(affordance)
        base = copy.deepcopy(self.confirmation["base_candidates"])
        base.append(
            {
                "signature": "wait-at-current-position",
                "primitives": ["wait"],
                "operation_intent": "wait",
                "local_change": "consume_wait_tick",
                "expected_observable": "actor-waited",
                "target_actor_id": "B",
            }
        )
        forward = self.endpoint(states=[states[0], second], context=context, base_candidates=base)
        reversed_context = copy.deepcopy(context)
        reversed_context["ordinary_affordances"].reverse()
        reversed_context["allowed_source_event_ids"].reverse()
        reversed_endpoint = self.endpoint(
            states=[second, states[0]],
            context=reversed_context,
            base_candidates=list(reversed(base)),
        )
        self.assertEqual(
            forward["candidate_semantic_projection_sha256"],
            reversed_endpoint["candidate_semantic_projection_sha256"],
        )
        self.assertEqual(forward["decision_context_sha256"], reversed_endpoint["decision_context_sha256"])
        self.assertEqual(
            forward["base_candidate_semantic_projection_sha256"],
            reversed_endpoint["base_candidate_semantic_projection_sha256"],
        )
        self.assertEqual(forward["private_consumer_traces"], reversed_endpoint["private_consumer_traces"])

    def test_contribution_equal_to_existing_base_candidate_is_legal_semantic_zero(self) -> None:
        affordance = self.confirmation["decision_context"]["ordinary_affordances"][0]
        duplicate_base = {
            "signature": affordance["signature"],
            "primitives": copy.deepcopy(affordance["primitives"]),
            "operation_intent": affordance["operation_intent"],
            "local_change": affordance["local_change"],
            "expected_observable": affordance["expected_observable"],
            "target_actor_id": self.confirmation["current_q_trace"]["actor_id"],
        }
        with_memory = self.endpoint(base_candidates=[duplicate_base])
        without_memory = self.endpoint(states=[], base_candidates=[duplicate_base])
        self.assertEqual(
            with_memory["candidate_semantic_projection_sha256"],
            without_memory["candidate_semantic_projection_sha256"],
        )
        self.assertEqual(len(with_memory["private_consumer_traces"]), 1)

    def test_inputs_are_not_mutated(self) -> None:
        base = copy.deepcopy(self.confirmation["base_candidates"])
        context = copy.deepcopy(self.confirmation["decision_context"])
        current_q = copy.deepcopy(self.confirmation["current_q_trace"])
        states = self.states()
        before = runtime.canonical_json_bytes([base, context, current_q, states])
        endpoint = runtime._assemble_from_reduced_states(base, context, current_q, states, self.policy)
        after = runtime.canonical_json_bytes([base, context, current_q, states])
        self.assertEqual(before, after)
        sidecar = endpoint["private_trace_sidecar"]
        self.assertEqual(sidecar["input_sha256_before"], sidecar["input_sha256_after"])

    def test_output_candidate_lists_do_not_alias_input_candidates(self) -> None:
        base = copy.deepcopy(self.confirmation["base_candidates"])
        original = copy.deepcopy(base)
        envelope = runtime._assemble_from_reduced_states(
            base,
            copy.deepcopy(self.confirmation["decision_context"]),
            copy.deepcopy(self.confirmation["current_q_trace"]),
            self.states(),
            self.policy,
        )
        selector_candidates = envelope["selector_input"]["candidate_semantic_projection"]
        inspect_candidate = next(
            candidate for candidate in selector_candidates if candidate["signature"] == "inspect-current-request"
        )
        self.assertIsNot(inspect_candidate["primitives"], base[0]["primitives"])
        inspect_candidate["primitives"].append("output-only-mutation")
        self.assertEqual(base, original)

    def test_limit_overflow_fails_closed_instead_of_truncating(self) -> None:
        base = self.confirmation["base_candidates"] * (
            self.policy["limits"]["max_base_candidates"] + 1
        )
        with self.assertRaisesRegex(runtime.RuntimeContractError, "base candidate limit exceeded"):
            runtime._assemble_from_reduced_states(
                base,
                self.confirmation["decision_context"],
                self.confirmation["current_q_trace"],
                self.states(),
                self.policy,
            )


class DeterminismAndBoundaryTests(RuntimeFixture):
    def test_example_is_two_phase_and_matches_expected_result(self) -> None:
        result = example_replay.run_reference_session(self.session, self.policy)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(
            result["evidence_boundary"],
            "REFERENCE_DEMONSTRATION_ONLY_NOT_EMPIRICAL_M_EVIDENCE",
        )
        self.assertEqual(result["variants"]["identified_source"]["memory_event_count"], 1)
        self.assertEqual(result["variants"]["identity_unknown"]["memory_event_count"], 0)

    def test_production_entry_replays_ledgers_before_contribution(self) -> None:
        envelope = self.decision_envelope()
        sidecar = envelope["private_trace_sidecar"]
        self.assertEqual(
            sidecar["memory_provenance_status"],
            "SUPPLIED_LEDGER_REPLAY_VERIFIED",
        )
        self.assertRegex(sidecar["memory_provenance_sha256"], r"^[0-9a-f]{64}$")
        qualified_only = self.decision_envelope(states=self.states())
        qualified_sidecar = qualified_only["private_trace_sidecar"]
        self.assertEqual(
            qualified_sidecar["memory_provenance_status"],
            "QUALIFIED_STATE_ONLY_REFERENCE_INTERNAL",
        )
        self.assertIsNone(qualified_sidecar["memory_provenance_sha256"])

    def test_production_entry_accepts_ledgers_not_prebuilt_private_states(self) -> None:
        parameters = list(inspect.signature(runtime.assemble_decision_envelope).parameters)
        self.assertEqual(
            parameters,
            [
                "base_candidates",
                "decision_context",
                "current_q_trace",
                "memory_events",
                "perceived_source_events",
                "ordinary_cause_records",
                "consumer_policy",
            ],
        )
        self.assertNotIn("retained_private_states", parameters)

    def test_one_hundred_runs_are_byte_deterministic(self) -> None:
        expected = runtime.canonical_json_bytes(
            example_replay.run_reference_session(self.session, self.policy)
        )
        for _ in range(100):
            self.assertEqual(
                runtime.canonical_json_bytes(
                    example_replay.run_reference_session(self.session, self.policy)
                ),
                expected,
            )

    def test_global_random_state_is_unchanged(self) -> None:
        random.seed(7701)
        before = random.getstate()
        self.endpoint()
        after = random.getstate()
        self.assertEqual(before, after)

    def test_consumer_signature_has_no_experiment_or_random_inputs(self) -> None:
        parameters = list(inspect.signature(runtime.join_source_memory_with_fixed_q).parameters)
        self.assertEqual(
            parameters,
            [
                "decision_context",
                "current_q_trace",
                "retained_private_states",
                "consumer_policy",
            ],
        )
        forbidden = {
            "arm",
            "variant",
            "visibility",
            "mask",
            "hidden_truth",
            "result",
            "social_label",
            "seed",
            "rng",
        }
        self.assertTrue(forbidden.isdisjoint(parameters))

    def test_runtime_ast_has_no_random_clock_environment_network_or_dynamic_execution(self) -> None:
        source = (PACKAGE_ROOT / "reference_runtime.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        banned_import_roots = {
            "random",
            "secrets",
            "time",
            "uuid",
            "os",
            "socket",
            "subprocess",
            "requests",
            "urllib",
            "http",
        }
        imports: set[str] = set()
        calls: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module.split(".")[0])
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    calls.add(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    calls.add(node.func.attr)
        self.assertTrue(banned_import_roots.isdisjoint(imports))
        self.assertTrue({"eval", "exec", "compile", "__import__", "hash"}.isdisjoint(calls))

    def test_consumer_does_not_call_selector_attempt_settlement_or_storage(self) -> None:
        tree = ast.parse(inspect.getsource(runtime.join_source_memory_with_fixed_q))
        call_names: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    call_names.add(node.func.id.lower())
                elif isinstance(node.func, ast.Attribute):
                    call_names.add(node.func.attr.lower())
        forbidden_fragments = ("select", "attempt", "settle", "write", "save", "publish", "emit_event")
        self.assertFalse(
            any(fragment in call for call in call_names for fragment in forbidden_fragments),
            call_names,
        )

    def test_candidate_projection_has_exactly_six_semantic_fields(self) -> None:
        endpoint = self.endpoint()
        expected = set(self.policy["candidate_semantic_fields"])
        for candidate in endpoint["candidate_semantic_projection"]:
            self.assertEqual(set(candidate), expected)

    def test_endpoint_explicitly_records_no_random_selection_or_world_mutation(self) -> None:
        endpoint = self.endpoint()
        self.assertFalse(endpoint["randomness_used"])
        self.assertFalse(endpoint["selection_performed"])
        self.assertFalse(endpoint["world_mutation_performed"])

    def test_endpoint_fields_match_the_machine_system_contract(self) -> None:
        contract = runtime.load_json_strict(PACKAGE_ROOT / "system-contract.json")
        envelope = self.decision_envelope()
        envelope_fields = set(contract["data_contracts"]["DecisionEnvelope"]["exact_fields"])
        selector_fields = set(contract["data_contracts"]["SelectorInput"]["exact_fields"])
        sidecar_fields = set(contract["data_contracts"]["PrivateTraceSidecar"]["exact_fields"])
        self.assertEqual(set(envelope), envelope_fields)
        self.assertEqual(set(envelope["selector_input"]), selector_fields)
        self.assertEqual(set(envelope["private_trace_sidecar"]), sidecar_fields)
        self.assertNotIn("consumer_traces", envelope["selector_input"])
        self.assertIn("consumer_traces", envelope["private_trace_sidecar"])

    def test_runtime_has_no_narrative_or_k4_dependency(self) -> None:
        source = (PACKAGE_ROOT / "reference_runtime.py").read_text(encoding="utf-8").lower()
        self.assertNotIn("narrative_mvp", source)
        self.assertNotIn("k4_amendment", source)
        self.assertNotIn("architecture.py", source)


if __name__ == "__main__":
    unittest.main()
