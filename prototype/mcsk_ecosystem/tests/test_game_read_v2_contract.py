from __future__ import annotations

from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.game_read_v2 import (
    AUDIT_EXPLANATION_SCHEMA_VERSION,
    GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION,
    GAME_READ_V2_PROJECTION_BATCH_SCHEMA_VERSION,
    GAME_READ_V2_REQUEST_SCHEMA_VERSION,
    GAME_READ_V2_SCHEMA_VERSION,
    PUBLIC_EXPLANATION_SCHEMA_VERSION,
    SELF_EXPLANATION_SCHEMA_VERSION,
    project_game_read_v2_batch,
    project_game_read_v2_evidence_detail,
    project_game_read_v2_evidence_page,
    project_game_read_v2_snapshot,
    source_for,
    validate_game_read_v2_evidence_detail,
    validate_game_read_v2_projection_batch,
    validate_game_read_v2_snapshot,
)
from mcsk_ecosystem.journal import EventJournal
from mcsk_ecosystem.resident_joint_fixture import create_resident_joint_fixture


class GameReadV2ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fixture = create_resident_joint_fixture()
        cls.fixture.engine.advance(1)
        cls.engine = cls.fixture.engine
        cls.events = cls.engine.journal.export()
        cls.state = cls.engine.state
        cls.source = source_for(
            config=cls.engine.config,
            events=cls.events,
            state=cls.state,
        )

    def request(self, view: str, scope: str) -> dict:
        return {
            "schema_version": GAME_READ_V2_REQUEST_SCHEMA_VERSION,
            "view": view,
            "actor_scope": scope,
            "authorization": {
                "schema_version": GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION,
                "authorization_id": f"local-reference:{view}:{scope}",
                "view": view,
                "actor_scope": scope,
                "grant_source": "test-pinned-reference-factory",
            },
            "source": deepcopy(self.source),
            "approved_pack_refs": list(
                deepcopy(self.fixture.integration_contract["execution"]["pack_refs"])
                .values()
            ),
        }

    def snapshot(self, view: str, scope: str) -> dict:
        return project_game_read_v2_snapshot(
            run_id="mcsk-resident-game-v2-test",
            config=self.engine.config,
            events=self.events,
            state=self.state,
            request=self.request(view, scope),
            integration_contract=self.fixture.integration_contract,
        )

    def test_public_self_and_audit_are_separate_exact_variants(self) -> None:
        # M8-v1 predates config-seed binding and remains byte-compatible.
        self.assertNotEqual(
            self.fixture.integration_contract["execution"]["seed"],
            self.engine.config["seed"],
        )
        public = self.snapshot("public", "public")
        self_view = self.snapshot("self", "p003")
        audit = self.snapshot("audit", "all")
        self.assertEqual(public["schema_version"], GAME_READ_V2_SCHEMA_VERSION)
        self.assertTrue(
            all(
                resident["explanation"]["schema_version"]
                == PUBLIC_EXPLANATION_SCHEMA_VERSION
                for resident in public["residents"]
            )
        )
        self_variants = {
            resident["actor_id"]: resident["explanation"]["schema_version"]
            for resident in self_view["residents"]
        }
        self.assertEqual(self_variants["p003"], SELF_EXPLANATION_SCHEMA_VERSION)
        self.assertTrue(
            all(
                schema == PUBLIC_EXPLANATION_SCHEMA_VERSION
                for actor_id, schema in self_variants.items()
                if actor_id != "p003"
            )
        )
        self.assertTrue(
            all(
                resident["explanation"]["schema_version"]
                == AUDIT_EXPLANATION_SCHEMA_VERSION
                for resident in audit["residents"]
            )
        )

        public_event = next(event for event in self.events if event["scope"] == "world")
        private_event = next(
            event
            for event in self.events
            if event["scope"] == "private" and event["owner_actor_id"] == "p004"
        )
        expected_details = [
            project_game_read_v2_evidence_detail(
                run_id="mcsk-resident-game-v2-test",
                config=self.engine.config,
                events=self.events,
                state=self.state,
                request=self.request("public", "public"),
                integration_contract=self.fixture.integration_contract,
                evidence_id=public_event["event_id"],
            ),
            project_game_read_v2_evidence_detail(
                run_id="mcsk-resident-game-v2-test",
                config=self.engine.config,
                events=self.events,
                state=self.state,
                request=self.request("audit", "all"),
                integration_contract=self.fixture.integration_contract,
                evidence_id=private_event["event_id"],
            ),
        ]
        original_replay = EventJournal.replay
        with patch(
            "mcsk_ecosystem.game_read_v2.EventJournal.replay",
            wraps=original_replay,
        ) as replay:
            batch = project_game_read_v2_batch(
                config=self.engine.config,
                events=self.events,
                state=self.state,
                integration_contract=self.fixture.integration_contract,
                snapshot_jobs=[
                    {
                        "run_id": "mcsk-resident-game-v2-test",
                        "request": self.request("public", "public"),
                    },
                    {
                        "run_id": "mcsk-resident-game-v2-test",
                        "request": self.request("self", "p003"),
                    },
                    {
                        "run_id": "mcsk-resident-game-v2-test",
                        "request": self.request("audit", "all"),
                    },
                ],
                evidence_detail_jobs=[
                    {
                        "run_id": "mcsk-resident-game-v2-test",
                        "request": self.request("public", "public"),
                        "evidence_id": public_event["event_id"],
                    },
                    {
                        "run_id": "mcsk-resident-game-v2-test",
                        "request": self.request("audit", "all"),
                        "evidence_id": private_event["event_id"],
                    },
                ],
            )
        self.assertEqual(replay.call_count, 1)
        self.assertEqual(
            batch["schema_version"],
            GAME_READ_V2_PROJECTION_BATCH_SCHEMA_VERSION,
        )
        self.assertEqual(batch["snapshots"], [public, self_view, audit])
        self.assertEqual(batch["evidence_details"], expected_details)
        self.assertEqual(validate_game_read_v2_projection_batch(batch), batch)
        without_hash = deepcopy(batch)
        batch_hash = without_hash.pop("batch_hash")
        self.assertEqual(sha256_json(without_hash), batch_hash)

    def test_public_has_no_private_motivation_and_self_is_actor_isolated(self) -> None:
        public_text = json.dumps(self.snapshot("public", "public"), sort_keys=True)
        for forbidden in (
            '"needs"',
            '"goals"',
            '"beliefs"',
            '"relations"',
            '"private_evidence_refs"',
            '"audit_payload"',
        ):
            self.assertNotIn(forbidden, public_text)
        self_view = self.snapshot("self", "p003")
        text = json.dumps(self_view, sort_keys=True)
        self.assertNotIn("the unseen river-spirit favors drinking during cold strain", text)
        own = next(row for row in self_view["residents"] if row["actor_id"] == "p003")
        self.assertEqual(own["explanation"]["actor_id"], "p003")
        self.assertTrue(own["explanation"]["needs"])

    def test_audit_marks_owner_source_time_and_symbolic_belief(self) -> None:
        audit = self.snapshot("audit", "all")
        p004 = next(row for row in audit["residents"] if row["actor_id"] == "p004")
        symbolic = [
            belief
            for belief in p004["explanation"]["beliefs"]
            if belief["epistemic_kind"] == "symbolic_belief"
        ]
        self.assertTrue(symbolic)
        self.assertTrue(all(item["world_write_authority"] is False for item in symbolic))
        chain = p004["explanation"]["causal_chain"]
        self.assertTrue(chain)
        for item in chain:
            self.assertIn("owner_actor_id", item)
            self.assertIn("source_event_ids", item)
            self.assertIn("tick", item)
            self.assertIn("evidence_type", item)
        self.assertEqual(
            p004["explanation"]["unknowns"][0]["reason_code"],
            "M7B_NOT_AUTHORIZED",
        )

    def test_evidence_pagination_is_hashed_and_private_detail_is_not_public(self) -> None:
        public_page = project_game_read_v2_evidence_page(
            run_id="mcsk-resident-game-v2-test",
            config=self.engine.config,
            events=self.events,
            state=self.state,
            request=self.request("public", "public"),
            integration_contract=self.fixture.integration_contract,
            after_sequence=0,
            limit=5,
        )
        expected_hash = public_page.pop("page_hash")
        self.assertEqual(sha256_json(public_page), expected_hash)
        public_page["page_hash"] = expected_hash
        self.assertEqual(public_page["has_more"], public_page["next_sequence"] < public_page["head_sequence"])
        self.assertTrue(public_page["records"])
        self.assertTrue(
            all(record["schema_version"] == "mcsk-evidence-public-v1" for record in public_page["records"])
        )
        self.assertNotIn("audit_payload", json.dumps(public_page, sort_keys=True))

    def test_private_evidence_detail_requires_matching_self_or_audit(self) -> None:
        private = next(
            event
            for event in self.events
            if event["scope"] == "private" and event["owner_actor_id"] == "p004"
        )
        kwargs = {
            "run_id": "mcsk-resident-game-v2-test",
            "config": self.engine.config,
            "events": self.events,
            "state": self.state,
            "integration_contract": self.fixture.integration_contract,
            "evidence_id": private["event_id"],
        }
        for request in (
            self.request("public", "public"),
            self.request("self", "p003"),
        ):
            with self.assertRaisesRegex(ContractViolation, "not visible"):
                project_game_read_v2_evidence_detail(request=request, **kwargs)
        audit = project_game_read_v2_evidence_detail(
            request=self.request("audit", "all"),
            **kwargs,
        )
        self.assertEqual(audit["record"]["schema_version"], "mcsk-evidence-audit-v1")
        self.assertEqual(audit["record"]["owner_actor_id"], "p004")
        self.assertEqual(validate_game_read_v2_evidence_detail(audit), audit)
        forged_detail = deepcopy(audit)
        forged_detail["unexpected"] = True
        with self.assertRaisesRegex(ContractViolation, "fields must be exact"):
            validate_game_read_v2_evidence_detail(forged_detail)

    def test_missing_or_mismatched_view_scope_source_authorization_or_pack_fails_closed(self) -> None:
        cases = []
        missing_view = self.request("public", "public")
        missing_view.pop("view")
        cases.append(missing_view)
        wrong_scope = self.request("self", "p003")
        wrong_scope["actor_scope"] = "p004"
        cases.append(wrong_scope)
        stale_source = self.request("audit", "all")
        stale_source["source"]["state_hash"] = "0" * 64
        cases.append(stale_source)
        wrong_auth = self.request("self", "p003")
        wrong_auth["authorization"]["actor_scope"] = "p004"
        cases.append(wrong_auth)
        missing_pack = self.request("public", "public")
        missing_pack["approved_pack_refs"].pop()
        cases.append(missing_pack)
        extra_payload = self.request("public", "public")
        extra_payload["unexpected"] = True
        cases.append(extra_payload)
        for request in cases:
            with self.subTest(request=request):
                with self.assertRaises(ContractViolation):
                    project_game_read_v2_snapshot(
                        run_id="mcsk-resident-game-v2-test",
                        config=self.engine.config,
                        events=self.events,
                        state=self.state,
                        request=request,
                        integration_contract=self.fixture.integration_contract,
                    )

        bad_batch_request = self.request("public", "public")
        bad_batch_request["authorization"]["view"] = "audit"
        with self.assertRaises(ContractViolation):
            project_game_read_v2_batch(
                config=self.engine.config,
                events=self.events,
                state=self.state,
                integration_contract=self.fixture.integration_contract,
                snapshot_jobs=[
                    {
                        "run_id": "bad-batch-request",
                        "request": bad_batch_request,
                    }
                ],
                evidence_detail_jobs=[],
            )

        tampered_events = deepcopy(self.events)
        tampered_events[-1]["payload"]["tampered"] = True
        with self.assertRaises(ContractViolation):
            project_game_read_v2_batch(
                config=self.engine.config,
                events=tampered_events,
                state=self.state,
                integration_contract=self.fixture.integration_contract,
                snapshot_jobs=[
                    {
                        "run_id": "tampered-event-batch",
                        "request": self.request("public", "public"),
                    }
                ],
                evidence_detail_jobs=[],
            )

        tampered_state = deepcopy(self.state)
        tampered_state["tick"] += 1
        tampered_state_request = self.request("public", "public")
        tampered_state_request["source"] = source_for(
            config=self.engine.config,
            events=self.events,
            state=tampered_state,
        )
        with self.assertRaisesRegex(ContractViolation, "state differs from event replay"):
            project_game_read_v2_batch(
                config=self.engine.config,
                events=self.events,
                state=tampered_state,
                integration_contract=self.fixture.integration_contract,
                snapshot_jobs=[
                    {
                        "run_id": "tampered-state-batch",
                        "request": tampered_state_request,
                    }
                ],
                evidence_detail_jobs=[],
            )

    def test_view_and_recognizer_projection_are_read_only(self) -> None:
        before_bytes = self.engine.journal.canonical_bytes()
        before_hash = self.engine.reducer.snapshot_hash()
        snapshots = [
            self.snapshot("public", "public"),
            self.snapshot("self", "p003"),
            self.snapshot("audit", "all"),
        ]
        self.assertEqual(self.engine.journal.canonical_bytes(), before_bytes)
        self.assertEqual(self.engine.reducer.snapshot_hash(), before_hash)
        self.assertEqual({item["source"]["state_hash"] for item in snapshots}, {before_hash})
        for snapshot in snapshots:
            self.assertTrue(
                all(recognizer["write_authority"] is False for recognizer in snapshot["recognizers"])
            )
            unavailable = {
                row["recognizer_id"]
                for row in snapshot["recognizers"]
                if row["status"] == "UNAVAILABLE_NOT_AUTHORIZED"
            }
            self.assertEqual(
                unavailable,
                {"religion", "ritual", "sacred", "legitimacy", "order"},
            )

    def test_strict_snapshot_validator_rejects_client_side_private_invention(self) -> None:
        public = self.snapshot("public", "public")
        forged = deepcopy(public)
        forged["residents"][0]["explanation"]["needs"] = []
        with self.assertRaisesRegex(ContractViolation, "fields must be exact"):
            validate_game_read_v2_snapshot(forged)

        actor_account = deepcopy(
            next(
                account
                for account in self.snapshot("audit", "all")["world"]["resource_ledger"]
                if account["account_kind"] == "actor"
            )
        )
        forged_account = deepcopy(public)
        forged_account["world"]["resource_ledger"].append(actor_account)
        with self.assertRaisesRegex(ContractViolation, "actor resource account"):
            validate_game_read_v2_snapshot(forged_account)

        forged_claim = deepcopy(public)
        forged_claim["world"]["public_claims"].append(
            {
                "claim_event_id": "claim:forged",
                "claimant_actor_id": "p004",
                "world_step": 1,
                "statement": "the mine is certainly safe",
                "truth_status": "SETTLED_TRUE",
                "source_event_ids": [],
            }
        )
        with self.assertRaisesRegex(ContractViolation, "promoted to settled truth"):
            validate_game_read_v2_snapshot(forged_claim)

        batch = {
            "schema_version": GAME_READ_V2_PROJECTION_BATCH_SCHEMA_VERSION,
            "projection_version": public["projection_version"],
            "source": deepcopy(public["source"]),
            "snapshots": [deepcopy(public)],
            "evidence_details": [],
        }
        batch["batch_hash"] = sha256_json(batch)
        self.assertEqual(validate_game_read_v2_projection_batch(batch), batch)
        forged_batch = deepcopy(batch)
        forged_batch["unexpected"] = True
        with self.assertRaisesRegex(ContractViolation, "fields must be exact"):
            validate_game_read_v2_projection_batch(forged_batch)
        wrong_batch_hash = deepcopy(batch)
        wrong_batch_hash["batch_hash"] = "0" * 64
        with self.assertRaisesRegex(ContractViolation, "batch hash drifted"):
            validate_game_read_v2_projection_batch(wrong_batch_hash)


if __name__ == "__main__":
    unittest.main()
