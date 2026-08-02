from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.civilization_narrative import _actor_text, render_civilization_event
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import NarrativeEvidenceError
from mcsk_ecosystem.model import default_civilization_config, default_config
from mcsk_ecosystem.narrative import person_story, validate_story_claims, world_story


def _rich_civilization_engine() -> tuple[EcosystemEngine, dict[str, str]]:
    config = default_civilization_config()
    config["civilization"]["actor_locations"]["p004"] = "settlement"
    config["civilization"]["actor_spaces"]["p004"] = "space:cedar-house"
    engine = EcosystemEngine.create(config)
    runtime = engine.civilization
    assert runtime is not None

    learned = runtime.observe_practice_source(
        "p003", source_object_id="object:entry-record"
    )
    runtime.observe_practice_source("p003", source_object_id="object:entry-record")
    request = runtime.decide(
        "p003", {"kind": "space_entry", "target_id": "space:cedar-house"}
    )
    encouragement = runtime.decide(
        "p001",
        {
            "kind": "expression",
            "target_id": "p003",
            "physical_form": "open-palm-and-side-step",
            "target_actor_id": "p003",
            "operation_domain": "entry_response",
            "trace_tokens": [
                "gesture|open-palm",
                "motion|step-away-from-threshold",
            ],
            "signal_event_id": request["fact_event_id"],
        },
    )
    entered = runtime.decide(
        "p003",
        {
            "kind": "space_entry",
            "target_id": "space:cedar-house",
            "signal_event_id": encouragement["fact_event_id"],
        },
    )
    claim = runtime.form_claim(
        "p003",
        target={"kind": "space", "id": "space:cedar-house"},
        assertion={"control": "shared-use", "basis": "entered-through-open-door"},
    )
    expression = runtime.decide("p003", {"kind": "remain", "target_id": "p003"})
    expectation = runtime.record_response_expectation(
        "p003",
        target={"kind": "space", "id": "space:cedar-house"},
        expected_response={"physical_response": "refused_cooperation"},
        evidence_event_ids=[expression["fact_event_id"]],
    )
    relocated = runtime.decide(
        "p003", {"kind": "object_access", "target_id": "object:carved-keepsake"}
    )
    blocked = runtime.decide(
        "p004", {"kind": "object_response", "target_id": "object:carved-keepsake"}
    )
    state_changed = runtime.decide(
        "p007", {"kind": "object_unlock", "target_id": "object:cedar-chest"}
    )
    runtime.elapse(10)
    forgotten = runtime.forget_practice("p003", learned["fragment_id"])
    return engine, {
        "entry_fact": str(entered["fact_event_id"]),
        "claim": str(claim["claim_event_id"]),
        "expectation": str(expectation["expectation_event_id"]),
        "relocation_fact": str(relocated["fact_event_id"]),
        "block_fact": str(blocked["fact_event_id"]),
        "state_fact": str(state_changed["fact_event_id"]),
        "forgotten": str(forgotten["forget_event_id"]),
    }


def _response_revision_engine() -> tuple[EcosystemEngine, dict[str, str]]:
    config = default_civilization_config()
    for actor_id in ("p005", "p007"):
        config["civilization"]["actor_spaces"].pop(actor_id, None)
        config["civilization"]["actor_locations"][actor_id] = "mine"
    engine = EcosystemEngine.create(config)
    runtime = engine.civilization
    assert runtime is not None

    learned = runtime.observe_practice_source(
        "p005", source_object_id="object:mine-warning-mark"
    )
    prior_memory = engine.journal.get(learned["memory_event_id"])
    prior_form = str(
        prior_memory["payload"]["fragment"]["operation_template"]["physical_form"]
    )
    source_form = next(
        token.split("|", 1)[1]
        for token in engine.state["objects"]["object:mine-warning-mark"]["mark_tokens"]
        if token.startswith("signal|")
    )
    if prior_form == source_form:
        raise AssertionError("fixture learner must first retain an altered visible copy")
    attempt = runtime.decide(
        "p005", {"kind": "space_entry", "target_id": "space:mine-chamber"}
    )
    response = runtime.decide(
        "p007",
        {
            "kind": "expression",
            "target_id": "p005",
            "physical_form": "open-palm-response",
            "target_actor_id": "p005",
            "operation_domain": "concrete_response",
            "signal_event_id": attempt["fact_event_id"],
            "trace_tokens": [
                f"response-to|{attempt['fact_event_id']}",
                f"expected-form|{source_form}",
                f"observed-form|{prior_form}",
            ],
        },
    )
    revision = runtime.observe_practice_source(
        "p005",
        source_object_id="object:mine-warning-mark",
        response_event_id=response["fact_event_id"],
    )
    return engine, {
        "profile": str(learned["profile_event_id"]),
        "initial_memory": str(learned["memory_event_id"]),
        "preparation": str(attempt["preparation_event_id"]),
        "attempt_fact": str(attempt["fact_event_id"]),
        "response_fact": str(response["fact_event_id"]),
        "revision_memory": str(revision["memory_event_id"]),
    }


class CivilizationNarrativePrivacyTests(unittest.TestCase):
    def test_raw_person_story_does_not_expose_unperceived_transfer_source(self) -> None:
        config = default_config(seed=77, actor_count=2)
        config["source_identity_visible"] = False
        engine = EcosystemEngine.create(config)
        engine.advance(1)
        transfer = engine.settle_environment_transfer(
            source_account_id="acct:p000",
            destination_account_id="acct:p001",
            resource="food",
            amount=1,
        )
        engine.advance(1)

        story = person_story(engine.journal, "p001", max_claims=500)
        validate_story_claims(engine.journal, story["sentences"], viewer_id="p001")
        transfer_id = transfer["fact_event_id"]
        self.assertNotIn("acct:p000", story["text"])
        self.assertTrue(
            all(sentence["event_ids"] != [transfer_id] for sentence in story["sentences"])
        )
        # The opaque world event ID may remain evidence for the subject's own
        # observation.  It is never rendered raw as a subject-facing sentence.
        self.assertTrue(
            any(
                transfer_id in sentence["evidence_event_ids"]
                for sentence in story["sentences"]
                if sentence["modality"] == "subject_record"
            )
        )

    def test_person_action_sentence_omits_unobserved_custodian_bookkeeping(self) -> None:
        config = default_civilization_config()
        chest = next(
            item
            for item in config["civilization"]["objects"]
            if item["object_id"] == "object:cedar-chest"
        )
        chest["open"] = True
        chest["locked"] = False
        config["civilization"]["actor_spaces"]["p003"] = "space:cedar-house"
        engine = EcosystemEngine.create(config)
        runtime = engine.civilization
        assert runtime is not None
        moved = runtime.decide(
            "p003", {"kind": "object_access", "target_id": "object:stored-lantern"}
        )
        self.assertEqual(moved["status"], "COMPLETED")

        person = person_story(engine.journal, "p003", max_claims=500)
        world = world_story(engine.journal, max_claims=500)
        person_sentence = next(
            sentence
            for sentence in person["sentences"]
            if sentence["event_ids"] == [moved["fact_event_id"]]
        )
        world_sentence = next(
            sentence
            for sentence in world["sentences"]
            if sentence["event_ids"] == [moved["fact_event_id"]]
        )
        validate_story_claims(engine.journal, [person_sentence], viewer_id="p003")
        validate_story_claims(engine.journal, [world_sentence])
        hidden_custodian_name = _actor_text("p007")
        self.assertNotIn(hidden_custodian_name, person_sentence["text"])
        self.assertIn(hidden_custodian_name, world_sentence["text"])
        self.assertNotEqual(person_sentence["text"], world_sentence["text"])

    def test_private_claim_and_practice_versions_are_owner_only(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None
        p007_claim = runtime.form_claim(
            "p007",
            target={"kind": "space", "id": "space:cedar-house"},
            assertion={"control": "exclusive-use", "private_marker": "only-p007"},
        )
        p000_claim = runtime.form_claim(
            "p000",
            target={"kind": "space", "id": "space:cedar-house"},
            assertion={"control": "shared-use", "private_marker": "only-p000"},
        )
        learned = runtime.observe_practice_source(
            "p003", source_object_id="object:entry-record"
        )

        p007 = person_story(engine.journal, "p007", max_claims=500)
        p000 = person_story(engine.journal, "p000", max_claims=500)
        p003 = person_story(engine.journal, "p003", max_claims=500)
        p004 = person_story(engine.journal, "p004", max_claims=500)
        self.assertIn("only-p007", p007["text"])
        self.assertNotIn("only-p000", p007["text"])
        self.assertIn("only-p000", p000["text"])
        self.assertNotIn("only-p007", p000["text"])
        self.assertNotIn(p000_claim["claim_event_id"], repr(p007["sentences"]))
        self.assertNotIn(p007_claim["claim_event_id"], repr(p000["sentences"]))
        self.assertIn(learned["memory_event_id"], repr(p003["sentences"]))
        self.assertNotIn(learned["memory_event_id"], repr(p004["sentences"]))

        events = engine.journal.export()
        foreign_private = {
            event["event_id"]
            for event in events
            if event["scope"] == "private" and event["owner_actor_id"] != "p007"
        }
        cited = {
            event_id
            for sentence in p007["sentences"]
            for field in ("event_ids", "evidence_event_ids")
            for event_id in sentence[field]
        }
        self.assertTrue(cited.isdisjoint(foreign_private))

    def test_actor_profile_is_private_human_readable_and_hides_runtime_ids(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        profile = next(
            event
            for event in engine.journal.events
            if event["kind"] == "actor_profile_seeded"
            and event["owner_actor_id"] == "p003"
        )
        owner_story = person_story(engine.journal, "p003", max_claims=500)
        other_story = person_story(engine.journal, "p004", max_claims=500)
        world = world_story(engine.journal, max_claims=500)
        validate_story_claims(
            engine.journal, owner_story["sentences"], viewer_id="p003"
        )
        sentence = next(
            item
            for item in owner_story["sentences"]
            if item["event_ids"] == [profile["event_id"]]
        )
        self.assertEqual(
            sentence["text"],
            render_civilization_event(profile, viewer_id="p003"),
        )
        self.assertIn(_actor_text("p003"), sentence["text"])
        self.assertIn("私人决策特征", sentence["text"])
        self.assertIn("不构成共享规则或共同真相", sentence["text"])
        for runtime_token in (
            "p003",
            profile["event_id"],
            "actor_profile_seeded",
            "copy_precision_u64",
            "choice_seed_u64",
            "profile_commitment_sha256",
        ):
            self.assertNotIn(runtime_token, sentence["text"])
        self.assertNotIn(profile["event_id"], repr(other_story["sentences"]))
        self.assertNotIn(profile["event_id"], repr(world["sentences"]))


class CivilizationNarrativeGroundingTests(unittest.TestCase):
    def test_response_revision_and_preparation_name_only_direct_parent_evidence(self) -> None:
        engine, ids = _response_revision_engine()
        story = person_story(engine.journal, "p005", max_claims=500)
        validate_story_claims(engine.journal, story["sentences"], viewer_id="p005")
        memory_sentence = next(
            sentence
            for sentence in story["sentences"]
            if sentence["event_ids"] == [ids["revision_memory"]]
        )
        preparation_sentence = next(
            sentence
            for sentence in story["sentences"]
            if sentence["event_ids"] == [ids["preparation"]]
        )
        revision_event = engine.journal.get(ids["revision_memory"])
        preparation_event = engine.journal.get(ids["preparation"])
        self.assertIn(ids["response_fact"], revision_event["parent_event_ids"])
        self.assertIn(ids["response_fact"], memory_sentence["evidence_event_ids"])
        self.assertIn("后来实际观察到的他人响应", memory_sentence["text"])
        self.assertNotIn(ids["response_fact"], memory_sentence["text"])
        self.assertIn(ids["profile"], preparation_event["parent_event_ids"])
        self.assertIn(ids["initial_memory"], preparation_event["parent_event_ids"])
        self.assertIn(ids["profile"], preparation_sentence["evidence_event_ids"])
        self.assertIn(
            ids["initial_memory"], preparation_sentence["evidence_event_ids"]
        )
        self.assertIn("遵循本人记住的版本", preparation_sentence["text"])
        self.assertIn("准备不等于选择、尝试或公开支持", preparation_sentence["text"])
        self.assertNotIn(ids["profile"], preparation_sentence["text"])
        self.assertNotIn(ids["initial_memory"], preparation_sentence["text"])

    def test_complex_sentences_expose_complete_visible_event_chains(self) -> None:
        engine, ids = _rich_civilization_engine()
        events = engine.journal.export()
        by_id = {event["event_id"]: event for event in events}
        person = person_story(engine.journal, "p003", max_claims=500)
        world = world_story(engine.journal, max_claims=500)
        validate_story_claims(engine.journal, person["sentences"], viewer_id="p003")
        validate_story_claims(engine.journal, world["sentences"])

        claim_sentence = next(
            sentence for sentence in person["sentences"] if sentence["event_ids"] == [ids["claim"]]
        )
        entry_sentence = next(
            sentence for sentence in world["sentences"] if sentence["event_ids"] == [ids["entry_fact"]]
        )
        self.assertGreaterEqual(len(claim_sentence["evidence_event_ids"]), 4)
        self.assertGreaterEqual(len(entry_sentence["evidence_event_ids"]), 3)
        for sentence in (claim_sentence, entry_sentence):
            self.assertIn(sentence["event_ids"][0], sentence["evidence_event_ids"])
            for edge in sentence["causal_edges"]:
                self.assertIn(edge["cause_event_id"], sentence["evidence_event_ids"])
                self.assertIn(edge["effect_event_id"], sentence["evidence_event_ids"])
                self.assertIn(
                    edge["cause_event_id"],
                    by_id[edge["effect_event_id"]]["parent_event_ids"],
                )

    def test_actual_events_have_chinese_separation_aware_prose(self) -> None:
        engine, _ids = _rich_civilization_engine()
        events = engine.journal.export()
        revision_engine, _revision_ids = _response_revision_engine()
        events.extend(revision_engine.journal.export())
        signal_engine = EcosystemEngine.create(default_civilization_config())
        signal_runtime = signal_engine.civilization
        assert signal_runtime is not None
        signal_runtime.decide("p003", {"kind": "remain", "target_id": "p003"})
        signal_engine.advance(1)
        events.extend(signal_engine.journal.export())

        required = {
            "physical_object_seeded",
            "physical_space_seeded",
            "object_relocated",
            "object_state_changed",
            "actor_space_changed",
            "body_block_changed",
            "actor_profile_seeded",
            "interpretation_formed",
            "practice_memory_recorded",
            "practice_memory_revised",
            "practice_memory_forgotten",
            "claim_version_recorded",
            "response_expectation_recorded",
            "action_prepared",
            "signal_emitted",
            "signal_arrived",
            "action_settled",
        }
        actual = {event["kind"] for event in events}
        self.assertTrue(required.issubset(actual))
        for kind in sorted(required):
            event = next(item for item in events if item["kind"] == kind)
            viewer_id = event["owner_actor_id"] if event["scope"] == "private" else None
            text = render_civilization_event(event, viewer_id=viewer_id)
            self.assertIsNotNone(text, kind)
            expected_prefix = (
                "记录开始时" if kind == "actor_profile_seeded" else "第 "
            )
            self.assertTrue(text.startswith(expected_prefix), (kind, text))
            self.assertNotIn("At tick", text)

        world_text = world_story(engine.journal, max_claims=500)["text"]
        person_text = person_story(engine.journal, "p003", max_claims=500)["text"]
        for technical in (
            "object:",
            "space:",
            "civilization:",
            "physical-preconditions-met",
            "direct_target_inspection",
            "current_physical_situation",
            "actor_profile_seeded",
            "copy_precision_u64",
            "profile_event_id",
            "p003",
            " tick",
        ):
            self.assertNotIn(technical, world_text + person_text)

    def test_motive_consensus_and_entitlement_prose_without_evidence_is_rejected(self) -> None:
        engine, ids = _rich_civilization_engine()
        story = person_story(engine.journal, "p003", max_claims=500)
        canonical = next(
            sentence for sentence in story["sentences"] if sentence["event_ids"] == [ids["claim"]]
        )
        self.assertIn("只证明居民 04写下了这个版本", canonical["text"])
        self.assertIn("不代表其他主体同意", canonical["text"])

        forged = deepcopy(canonical)
        forged["text"] = "居民 04 因为私心成为合法所有者，而且所有主体已经一致同意。"
        with self.assertRaises(NarrativeEvidenceError):
            validate_story_claims(
                engine.journal,
                [forged],
                viewer_id="p003",
            )


if __name__ == "__main__":
    unittest.main()
