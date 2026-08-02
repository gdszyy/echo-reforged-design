from __future__ import annotations

import unittest
from types import SimpleNamespace

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.civilization import visible_object_projection
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import PrivacyViolation
from mcsk_ecosystem.experiments import Check
from mcsk_ecosystem.model import default_civilization_config
from mcsk_ecosystem.service import EcosystemObserverService, create_civilization_demo_service


class CivilizationServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = EcosystemEngine.create(default_civilization_config())
        runtime = self.engine.civilization
        assert runtime is not None
        runtime.observe_practice_source("p007", source_object_id="object:keepsake-response-record")
        runtime.form_claim(
            "p007",
            target={"kind": "object", "id": "object:carved-keepsake"},
            assertion={"control": "exclusive-use", "basis": "carried-and-kept"},
        )
        runtime.decide("p003", {"kind": "space_entry", "target_id": "space:cedar-house"})
        runtime.form_claim(
            "p003",
            target={"kind": "object", "id": "object:carved-keepsake"},
            assertion={"control": "shared-use", "basis": "reachable-object"},
        )
        self.service = EcosystemObserverService(self.engine)

    def commitment(self) -> tuple[str, str]:
        return self.engine.journal.digest(), sha256_json(self.engine.state)

    def test_audit_projection_separates_physical_facts_and_actor_versions(self) -> None:
        before = self.commitment()
        result = self.service.civilization_summary(None)
        self.assertEqual(self.commitment(), before)
        self.assertTrue(result["enabled"])
        self.assertTrue(result["recognition_is_read_only"])
        self.assertEqual(
            set(result["recognition"]["categories"]),
            {
                "contested_control_practice",
                "practice_transmission",
                "dissent_distribution",
                "exclusion_trajectory",
                "stable_cooperation_boundary",
            },
        )
        keepsake = next(item for item in result["physical"]["objects"] if item["object_id"] == "object:carved-keepsake")
        self.assertEqual(keepsake["actual_holder_actor_id"], "p007")
        self.assertEqual(keepsake["actual_custodian_actor_id"], "p007")
        self.assertTrue(keepsake["field_evidence_event_ids"])
        known_ids = {event["event_id"] for event in self.engine.journal.events}
        self.assertTrue(set(keepsake["evidence_event_ids"]).issubset(known_ids))
        seed_kinds = {
            self.engine.journal.get(event_id)["kind"]
            for event_id in keepsake["field_evidence_event_ids"][
                "identity_mass_capacity_kind"
            ]
        }
        self.assertEqual(seed_kinds, {"physical_object_seeded"})
        carrying = result["physical"]["carried_mass_by_actor"]["p007"]
        self.assertTrue(carrying["evidence_event_ids"])
        self.assertEqual(
            carrying["carried_mass_u64"],
            carrying["carried_object_mass_u64"]
            + carrying["carried_fungible_mass_u64"],
        )
        self.assertEqual(
            carrying["carried_object_mass_u64"],
            sum(component["mass_u64"] for component in carrying["components"]),
        )
        self.assertEqual(
            carrying["carried_fungible_mass_u64"],
            sum(
                component["amount_u64"]
                for component in carrying["fungible_components"]
            ),
        )
        self.assertIn("object:carved-keepsake", carrying["carried_object_ids"])
        self.assertNotIn("owner_id", repr(keepsake))
        private = {item["actor_id"]: item for item in result["actor_private_audit"]}
        self.assertEqual(len(private["p007"]["claim_versions"]), 1)
        self.assertEqual(len(private["p003"]["claim_versions"]), 1)
        self.assertNotEqual(
            private["p007"]["claim_versions"][0]["claim"],
            private["p003"]["claim_versions"][0]["claim"],
        )

    def test_subject_projection_never_contains_another_private_version(self) -> None:
        result = self.service.person_civilization("p003", None)
        self.assertTrue(result["other_actor_private_versions_omitted"])
        self.assertEqual(len(result["own_claim_versions"]), 1)
        self.assertNotIn("carried-and-kept", repr(result))
        self.assertNotIn("p007", repr(result["own_practice_memories"]))
        known = {event["event_id"] for event in self.engine.journal.export()}
        self.assertTrue(set(result["drilldown_event_ids"]).issubset(known))

    def test_as_of_replay_and_disabled_legacy_projection(self) -> None:
        at_zero = self.service.civilization_summary(0)
        self.assertTrue(at_zero["enabled"])
        self.assertEqual(at_zero["actor_private_audit"][0]["claim_versions"], [])
        legacy = EcosystemObserverService(EcosystemEngine.create()).civilization_summary(0)
        self.assertFalse(legacy["enabled"])

    def test_browser_demo_factory_exposes_the_executable_e15_world(self) -> None:
        service = create_civilization_demo_service()
        summary = service.civilization_summary(None)
        self.assertTrue(summary["enabled"])
        self.assertEqual(summary["run_id"], "E15-browser-demo")
        self.assertGreater(len(summary["physical"]["objects"]), 0)
        self.assertGreater(len(summary["physical"]["spaces"]), 0)
        self.assertTrue(
            all(
                item["field_evidence_event_ids"] and item["evidence_event_ids"]
                for item in summary["physical"]["spaces"]
            )
        )
        self.assertTrue(
            all(
                isinstance(item["source_identity_visible"], bool)
                for item in summary["physical"]["public_expressions"]
            )
        )
        self.assertTrue(summary["drilldown_event_ids"])
        self.assertTrue(service.person_civilization("p003", None)["other_actor_private_versions_omitted"])
        reports = {item["experiment_id"]: item for item in summary["experiment_reports"]}
        self.assertEqual(set(reports), {f"E{number}" for number in range(10, 16)})
        for run_id, report in reports.items():
            self.assertEqual(report["run_id"], run_id)
            self.assertTrue(report["artifact_integrity"]["verified"])
            self.assertTrue(report["report_hash"])
            self.assertTrue(report["manifest_hash"])
            self.assertTrue(report["sentences"])
            for sentence in report["sentences"]:
                self.assertTrue(sentence["evidence_event_ids"])
                self.assertEqual(
                    {reference["run_id"] for reference in sentence["evidence_refs"]},
                    {run_id},
                )

    def test_report_evidence_is_bound_to_one_run_and_subject_privacy(self) -> None:
        p007_claim_id = next(
            event["event_id"]
            for event in self.engine.journal.events
            if event["kind"] == "claim_version_recorded"
            and event["owner_actor_id"] == "p007"
        )
        first = SimpleNamespace(
            experiment_id="E10-test",
            title="first independent run",
            hypothesis="first ledger remains isolated",
            primary=self.engine,
            checks=[Check("first-private-evidence", True, "private evidence exists", [p007_claim_id])],
        )

        other_engine = EcosystemEngine.create(default_civilization_config())
        other_runtime = other_engine.civilization
        assert other_runtime is not None
        other_claim = other_runtime.form_claim(
            "p007",
            target={"kind": "object", "id": "object:carved-keepsake"},
            assertion={"control": "shared-use", "basis": "second-run-only"},
        )
        second = SimpleNamespace(
            experiment_id="E11-test",
            title="second independent run",
            hypothesis="second ledger remains isolated",
            primary=other_engine,
            checks=[
                Check(
                    "second-private-evidence",
                    True,
                    "a different private evidence record exists",
                    [other_claim["claim_event_id"]],
                )
            ],
        )
        service = EcosystemObserverService(self.engine)
        service.register_experiment_report(first)
        service.register_experiment_report(second)

        summary = service.civilization_summary(None)
        reports = {item["run_id"]: item for item in summary["experiment_reports"]}
        self.assertEqual(set(reports), {"E10-test", "E11-test"})
        reference = next(
            item
            for item in reports["E10-test"]["evidence_refs"]
            if item["event_id"] == p007_claim_id
        )
        detail = service.report_event_detail(
            reference["run_id"], reference["event_id"], "audit"
        )
        self.assertEqual(detail["run"]["run_id"], "E10-test")
        self.assertEqual(detail["requested_event"]["event_id"], p007_claim_id)
        self.assertFalse(detail["cross_run_fallback_used"])

        with self.assertRaises(KeyError):
            service.report_event_detail("E11-test", p007_claim_id, "audit")
        with self.assertRaises(KeyError):
            service.report_event_detail("missing-run", p007_claim_id, "audit")
        with self.assertRaises(KeyError):
            service.report_event_detail("E10-test", "e999999999:unknown", "audit")
        with self.assertRaises(PrivacyViolation):
            service.report_event_detail("E10-test", p007_claim_id, "subject:p003")

    def test_subject_drilldown_uses_tick_and_sequence_as_knowledge_boundary(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None
        moved = runtime.decide(
            "p007",
            {
                "kind": "object_return",
                "target_id": "object:travelling-bag",
                "destination": {"kind": "inside_space", "id": "space:cedar-house"},
            },
        )
        moved_event = engine.journal.get(moved["fact_event_id"])
        time_event = next(
            event
            for event in engine.journal.events
            if event["kind"] == "time_advanced" and event["tick"] == moved_event["tick"]
        )
        _boundary, later_observation = runtime._observation(
            "p000",
            time_event,
            [moved_event["event_id"]],
            {
                "target": {"kind": "object", "id": "object:travelling-bag"},
                "physical_state": visible_object_projection(
                    engine.state, "object:travelling-bag"
                ),
            },
            perception_mode="direct_target_inspection",
        )
        self.assertEqual(later_observation["tick"], moved_event["tick"])
        self.assertGreater(later_observation["sequence"], moved_event["sequence"])
        unrelated_world_event = next(
            event
            for event in engine.journal.events
            if event["kind"] == "physical_space_seeded"
            and event["location_id"] == "settlement"
        )
        _unrelated_boundary, unrelated_anchor = runtime._observation(
            "p000",
            time_event,
            [unrelated_world_event["event_id"]],
            {
                "target": {"kind": "space", "id": "space:cedar-house"},
                "physical_state": {"space_id": "space:cedar-house"},
            },
            perception_mode="direct_target_inspection",
        )

        service = EcosystemObserverService(engine)
        with self.assertRaises(PrivacyViolation):
            service.event_detail(moved_event["event_id"], "subject:p000")

        anchored_detail = service.event_detail(
            moved_event["event_id"],
            "subject:p000",
            knowledge_anchor_event_id=later_observation["event_id"],
        )
        self.assertEqual(
            anchored_detail["requested_event"]["visibility_basis"],
            "observed_world_fact",
        )
        self.assertTrue(
            anchored_detail["requested_event"]["payload"]["raw_world_payload_redacted"]
        )
        self.assertEqual(
            anchored_detail["knowledge_anchor"]["event_id"],
            later_observation["event_id"],
        )
        self.assertTrue(
            anchored_detail["knowledge_anchor"][
                "target_is_subject_visible_causal_ancestor"
            ]
        )
        self.assertNotIn("custodian_actor_id", repr(anchored_detail))

        other_subject_private_anchor = moved["observation_event_id"]
        with self.assertRaises(PrivacyViolation):
            service.event_detail(
                moved_event["event_id"],
                "subject:p000",
                knowledge_anchor_event_id=other_subject_private_anchor,
            )
        with self.assertRaises(PrivacyViolation):
            service.event_detail(
                time_event["event_id"],
                "subject:p000",
                knowledge_anchor_event_id=later_observation["event_id"],
            )
        with self.assertRaises(PrivacyViolation):
            service.event_detail(
                moved_event["event_id"],
                "subject:p000",
                knowledge_anchor_event_id=unrelated_anchor["event_id"],
            )

        observed_detail = service.event_detail(
            later_observation["event_id"], "subject:p000"
        )
        projected_move = next(
            event
            for event in observed_detail["causal_trace"]["events"]
            if event["event_id"] == moved_event["event_id"]
        )
        self.assertEqual(projected_move["visibility_basis"], "observed_world_fact")
        self.assertTrue(projected_move["payload"]["raw_world_payload_redacted"])
        self.assertNotIn("custodian_actor_id", repr(projected_move))

        participant_detail = service.event_detail(
            moved_event["event_id"], "subject:p007"
        )
        self.assertEqual(
            participant_detail["requested_event"]["visibility_basis"],
            "participant_record",
        )
        self.assertNotIn(
            "custodian_actor_id", repr(participant_detail["requested_event"])
        )

    def test_hidden_signal_sender_and_physical_key_bookkeeping_stay_redacted(self) -> None:
        config = default_civilization_config()
        config["source_identity_visible"] = False
        signal_engine = EcosystemEngine.create(config)
        signal_runtime = signal_engine.civilization
        assert signal_runtime is not None
        emitted = signal_runtime.decide(
            "p007",
            {
                "kind": "expression",
                "target_id": "p000",
                "physical_form": "hidden-source-tap",
                "target_actor_id": "p000",
                "operation_domain": "support",
            },
        )
        received = signal_runtime.decide(
            "p000",
            {
                "kind": "remain",
                "target_id": "p000",
                "signal_event_id": emitted["fact_event_id"],
            },
        )
        signal_service = EcosystemObserverService(signal_engine)
        signal_detail = signal_service.event_detail(
            received["observation_event_id"], "subject:p000"
        )
        projected_signal = next(
            event
            for event in signal_detail["causal_trace"]["events"]
            if event["event_id"] == emitted["fact_event_id"]
        )
        self.assertEqual(projected_signal["visibility_basis"], "observed_world_fact")
        self.assertNotIn("sender_actor_id", repr(projected_signal))
        self.assertNotIn("p007", repr(projected_signal))
        with self.assertRaises(PrivacyViolation):
            signal_service.event_detail(emitted["fact_event_id"], "subject:p000")

        object_engine = EcosystemEngine.create(default_civilization_config())
        object_runtime = object_engine.civilization
        assert object_runtime is not None
        exited = object_runtime.decide(
            "p007", {"kind": "space_exit", "target_id": "space:cedar-house"}
        )
        object_service = EcosystemObserverService(object_engine)
        object_detail = object_service.event_detail(
            exited["observation_event_id"], "subject:p007"
        )
        serialized = repr(object_detail)
        self.assertNotIn("key_object_id", serialized)
        self.assertNotIn("custodian_actor_id", serialized)


if __name__ == "__main__":
    unittest.main()
