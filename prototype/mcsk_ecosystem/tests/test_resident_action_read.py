"""Three-view, source-bound resident-action evidence projections."""

from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.game_read import project_game_snapshot
from mcsk_ecosystem.resident_action import READ_ONLY_INFERENCE
from mcsk_ecosystem.resident_action_fixture import create_empty_resident_action_fixture
from mcsk_ecosystem.resident_action_read import (
    RESIDENT_ACTION_AUTHORIZATION_SCHEMA_VERSION,
    RESIDENT_ACTION_VIEW_REQUEST_SCHEMA_VERSION,
    project_resident_action_evidence,
)


class ResidentActionReadContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = create_empty_resident_action_fixture(seed=101, actor_count=8)
        self.engine = self.fixture.engine
        self.events = self.engine.journal.export()
        self.state = self.engine.state

    def request(self, view: str, actor_scope: str) -> dict:
        head = self.events[-1]
        return {
            "schema_version": RESIDENT_ACTION_VIEW_REQUEST_SCHEMA_VERSION,
            "view": view,
            "actor_scope": actor_scope,
            "authorization": {
                "schema_version": RESIDENT_ACTION_AUTHORIZATION_SCHEMA_VERSION,
                "authorization_id": f"grant:{view}:{actor_scope}",
                "view": view,
                "actor_scope": actor_scope,
            },
            "source": {
                "head_sequence": head["sequence"],
                "head_event_id": head["event_id"],
                "head_event_hash": head["event_hash"],
                "state_hash": sha256_json(self.state),
            },
        }

    def project(self, view: str, actor_scope: str, *, inferences: list | None = None) -> dict:
        return project_resident_action_evidence(
            config=self.engine.config,
            events=self.events,
            state=self.state,
            request=self.request(view, actor_scope),
            inferences=[] if inferences is None else inferences,
        )

    def test_public_omits_private_and_audit_payloads_before_delivery(self) -> None:
        projection = self.project("public", "public")

        self.assertTrue(projection["records"])
        self.assertTrue(
            all(record["scope"] == "world" for record in projection["records"])
        )
        self.assertTrue(
            all(record["payload"] is None for record in projection["records"])
        )
        self.assertNotIn("private", projection)
        self.assertNotIn("audit", projection)

    def test_self_adds_only_the_scoped_actors_private_records(self) -> None:
        projection = self.project("self", "p000")
        private_records = [
            record for record in projection["records"] if record["scope"] == "private"
        ]

        self.assertTrue(private_records)
        self.assertTrue(
            all(record["owner_actor_id"] == "p000" for record in private_records)
        )
        self.assertTrue(all(record["payload"] is not None for record in private_records))
        self.assertFalse(
            any(record["owner_actor_id"] == "p001" for record in private_records)
        )

    def test_audit_retains_type_owner_source_time_and_payload(self) -> None:
        projection = self.project("audit", "all")

        self.assertEqual(len(projection["records"]), len(self.events))
        for record in projection["records"]:
            self.assertEqual(
                set(record),
                {
                    "event_id",
                    "sequence",
                    "tick",
                    "kind",
                    "scope",
                    "owner_actor_id",
                    "evidence_type",
                    "semantic_partition",
                    "source_event_ids",
                    "payload_sha256",
                    "payload",
                },
            )
            self.assertIsNotNone(record["payload"])
            self.assertTrue(record["evidence_type"])
            self.assertIsInstance(record["source_event_ids"], list)

    def test_unknown_view_scope_source_or_authorization_fails_closed(self) -> None:
        cases = []
        unknown_view = self.request("public", "public")
        unknown_view["view"] = "omniscient"
        cases.append(unknown_view)
        wrong_scope = self.request("self", "p000")
        wrong_scope["actor_scope"] = "missing"
        wrong_scope["authorization"]["actor_scope"] = "missing"
        cases.append(wrong_scope)
        missing_source = self.request("public", "public")
        missing_source.pop("source")
        cases.append(missing_source)
        missing_auth = self.request("public", "public")
        missing_auth.pop("authorization")
        cases.append(missing_auth)
        mismatched_auth = self.request("self", "p000")
        mismatched_auth["authorization"]["actor_scope"] = "p001"
        cases.append(mismatched_auth)
        mismatched_source = self.request("audit", "all")
        mismatched_source["source"]["state_hash"] = "0" * 64
        cases.append(mismatched_source)

        for request in cases:
            with self.subTest(request=request):
                with self.assertRaises(ContractViolation):
                    project_resident_action_evidence(
                        config=self.engine.config,
                        events=self.events,
                        state=self.state,
                        request=request,
                        inferences=[],
                    )

    def test_payload_and_inference_sources_are_exact_and_fail_closed(self) -> None:
        extra = self.request("public", "public")
        extra["unexpected"] = True
        with self.assertRaises(ContractViolation):
            project_resident_action_evidence(
                config=self.engine.config,
                events=self.events,
                state=self.state,
                request=extra,
                inferences=[],
            )

        inference = {
            "inference_id": "inference:unknown-source",
            "inference_kind": "ritual-order",
            "owner_actor_id": None,
            "visibility": "public",
            "source_event_ids": ["missing"],
            "statement": {"status": "UNKNOWN"},
        }
        with self.assertRaisesRegex(ContractViolation, "source"):
            self.project("public", "public", inferences=[inference])

    def test_read_only_inference_and_recognizer_off_do_not_change_ledger_or_state(self) -> None:
        root = self.events[0]
        inference = {
            "inference_id": "inference:ritual-order:empty",
            "inference_kind": "ritual-order",
            "owner_actor_id": None,
            "visibility": "public",
            "source_event_ids": [root["event_id"]],
            "statement": {"status": "UNKNOWN", "reason": "no-action-records"},
        }
        before_events = self.engine.journal.canonical_bytes()
        before_hash = self.engine.reducer.snapshot_hash()

        enabled = self.project("audit", "all", inferences=[inference])
        disabled = self.project("audit", "all", inferences=[])

        self.assertEqual(len(enabled["inferences"]), 1)
        self.assertEqual(
            enabled["inferences"][0]["semantic_partition"],
            READ_ONLY_INFERENCE,
        )
        self.assertEqual(disabled["inferences"], [])
        self.assertEqual(self.engine.journal.canonical_bytes(), before_events)
        self.assertEqual(self.engine.reducer.snapshot_hash(), before_hash)
        self.assertEqual(enabled["state_hash"], disabled["state_hash"])

    def test_game_read_v1_remains_frozen_to_config_and_state_v3(self) -> None:
        with self.assertRaisesRegex(ContractViolation, "config-v3"):
            project_game_snapshot(
                run_id="resident-action-v4",
                config=self.engine.config,
                events=self.events,
                state=self.state,
            )


if __name__ == "__main__":
    unittest.main()
