"""M8 public/self/audit projection over the integrated parent-v13 world."""

from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.game_read_v2 import (
    GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION,
    GAME_READ_V2_REQUEST_SCHEMA_VERSION,
    project_game_read_v2_batch,
    project_game_read_v2_evidence_detail,
    project_game_read_v2_evidence_page,
    project_game_read_v2_snapshot,
    source_for,
)
from mcsk_ecosystem.resident_joint_fixture import (
    PACK_KINDS,
    create_resident_parent_joint_fixture,
)


def _contract_with_execution_seed(contract: dict, seed: int) -> dict:
    """Return an internally valid v2 pack set bound to a counterfactual seed."""

    selected = deepcopy(contract)
    selected["execution"]["seed"] = seed
    for kind, ref in selected["execution"]["pack_refs"].items():
        pack = next(
            item
            for item in selected["parameter_registries"][kind]
            if item["pack_id"] == ref["pack_id"]
            and item["pack_version"] == ref["pack_version"]
        )
        pack["preregistration"]["seeds"] = [seed]
        pack["content_sha256"] = sha256_json(
            {key: value for key, value in pack.items() if key != "content_sha256"}
        )
        ref["content_sha256"] = pack["content_sha256"]
    return selected


class ParentGameReadV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        fixture = create_resident_parent_joint_fixture()
        cls.engine = fixture.engine
        cls.contract = fixture.integration_contract
        cls.config = cls.engine.config
        cls.events = cls.engine.journal.export()
        cls.state = deepcopy(cls.engine.state)
        cls.source = source_for(
            config=cls.config, events=cls.events, state=cls.state
        )

    def request(self, view: str, scope: str) -> dict:
        refs = self.contract["execution"]["pack_refs"]
        return {
            "schema_version": GAME_READ_V2_REQUEST_SCHEMA_VERSION,
            "view": view,
            "actor_scope": scope,
            "authorization": {
                "schema_version": GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION,
                "authorization_id": f"parent-test-{view}-{scope}",
                "view": view,
                "actor_scope": scope,
                "grant_source": "parent-local-reference-test",
            },
            "source": deepcopy(self.source),
            "approved_pack_refs": [deepcopy(refs[kind]) for kind in PACK_KINDS],
        }

    def snapshot(self, view: str, scope: str) -> dict:
        return project_game_read_v2_snapshot(
            run_id=f"parent-read:{view}:{scope}",
            config=self.config,
            events=self.events,
            state=self.state,
            request=self.request(view, scope),
            integration_contract=self.contract,
        )

    def test_public_exposes_only_public_m7_evidence_and_zero_authority_recognizers(self) -> None:
        snapshot = self.snapshot("public", "public")
        recognizers = {row["recognizer_id"]: row for row in snapshot["recognizers"]}
        self.assertEqual(
            recognizers["threat-contact-evidence"]["status"],
            "READ_ONLY_AVAILABLE",
        )
        self.assertEqual(
            recognizers["coordination-evidence"]["status"],
            "READ_ONLY_AVAILABLE",
        )
        self.assertTrue(all(row["write_authority"] is False for row in recognizers.values()))
        private_id = next(
            event["event_id"]
            for event in self.events
            if event["kind"] == "resident_coordination_interpreted"
        )
        with self.assertRaises(ContractViolation):
            project_game_read_v2_evidence_detail(
                run_id="parent-read:public:public",
                config=self.config,
                events=self.events,
                state=self.state,
                request=self.request("public", "public"),
                integration_contract=self.contract,
                evidence_id=private_id,
            )

    def test_self_is_owner_scoped_and_audit_has_full_adapter_payload(self) -> None:
        self_snapshot = self.snapshot("self", "p001")
        p001 = next(row for row in self_snapshot["residents"] if row["actor_id"] == "p001")
        p005 = next(row for row in self_snapshot["residents"] if row["actor_id"] == "p005")
        social = p001["explanation"]["relations"]
        self.assertEqual(
            social["schema_version"],
            "mcsk-resident-action-evidence-v10-draft",
        )
        self.assertEqual(social["authorization_effect"], "none")
        self.assertNotIn("threat", p005["explanation"].get("relations", {}))

        interpreted = next(
            event
            for event in self.events
            if event["kind"] == "resident_coordination_interpreted"
            and event["actor_id"] == "p001"
        )
        self_detail = project_game_read_v2_evidence_detail(
            run_id="parent-read:self:p001",
            config=self.config,
            events=self.events,
            state=self.state,
            request=self.request("self", "p001"),
            integration_contract=self.contract,
            evidence_id=interpreted["event_id"],
        )
        records = self_detail["record"]["self_detail"][
            "m7a_evidence_adapter_records"
        ]
        self.assertEqual(records[0]["authorization_effect"], "none")

        audit_detail = project_game_read_v2_evidence_detail(
            run_id="parent-read:audit:all",
            config=self.config,
            events=self.events,
            state=self.state,
            request=self.request("audit", "all"),
            integration_contract=self.contract,
            evidence_id=interpreted["event_id"],
        )
        self.assertEqual(
            audit_detail["record"]["audit_payload"], interpreted["payload"]
        )

        batch = project_game_read_v2_batch(
            config=self.config,
            events=self.events,
            state=self.state,
            integration_contract=self.contract,
            snapshot_jobs=[
                {
                    "run_id": "parent-read:public:public",
                    "request": self.request("public", "public"),
                },
                {
                    "run_id": "parent-read:self:p001",
                    "request": self.request("self", "p001"),
                },
                {
                    "run_id": "parent-read:audit:all",
                    "request": self.request("audit", "all"),
                },
            ],
            evidence_detail_jobs=[
                {
                    "run_id": "parent-read:self:p001",
                    "request": self.request("self", "p001"),
                    "evidence_id": interpreted["event_id"],
                },
                {
                    "run_id": "parent-read:audit:all",
                    "request": self.request("audit", "all"),
                    "evidence_id": interpreted["event_id"],
                },
            ],
        )
        self.assertEqual(batch["source"], self.source)
        self.assertEqual(batch["snapshots"][1], self_snapshot)
        self.assertEqual(batch["evidence_details"], [self_detail, audit_detail])
        self.assertEqual(
            [snapshot["view"] for snapshot in batch["snapshots"]],
            ["public", "self", "audit"],
        )

    def test_public_pagination_contains_safe_m7_summary_and_reads_are_pure(self) -> None:
        before_state = deepcopy(self.engine.state)
        before_events = self.engine.journal.export()
        first_m7_sequence = min(
            event["sequence"]
            for event in self.events
            if event["scope"] == "world"
            and (
                event["kind"].startswith("resident_threat")
                or event["kind"].startswith("resident_coordination")
            )
        )
        page = project_game_read_v2_evidence_page(
            run_id="parent-read:public:public",
            config=self.config,
            events=self.events,
            state=self.state,
            request=self.request("public", "public"),
            integration_contract=self.contract,
            after_sequence=max(0, first_m7_sequence - 1),
            limit=100,
        )
        public_m7 = [
            record
            for record in page["records"]
            if record["kind"].startswith("resident_threat")
            or record["kind"].startswith("resident_coordination")
        ]
        self.assertTrue(public_m7)
        self.assertTrue(
            all(
                record["schema_version"] == "mcsk-evidence-public-v1"
                and record["public_summary"]["authorization_effect"] == "none"
                for record in public_m7
            )
        )
        self.assertEqual(before_state, self.engine.state)
        self.assertEqual(before_events, self.engine.journal.export())

    def test_v10_and_v13_pack_lineages_cannot_be_crossed(self) -> None:
        wrong_seed_contract = _contract_with_execution_seed(
            self.contract,
            self.config["seed"] + 1,
        )
        with self.assertRaisesRegex(
            ContractViolation,
            "execution seed differs from the authoritative config seed",
        ):
            project_game_read_v2_snapshot(
                run_id="parent-read:wrong-execution-seed",
                config=self.config,
                events=self.events,
                state=self.state,
                request=self.request("public", "public"),
                integration_contract=wrong_seed_contract,
            )
        with self.assertRaisesRegex(
            ContractViolation,
            "execution seed differs from the authoritative config seed",
        ):
            project_game_read_v2_batch(
                config=self.config,
                events=self.events,
                state=self.state,
                integration_contract=wrong_seed_contract,
                snapshot_jobs=[
                    {
                        "run_id": "parent-read:wrong-execution-seed-batch",
                        "request": self.request("public", "public"),
                    }
                ],
                evidence_detail_jobs=[],
            )

        bad = deepcopy(self.contract)
        bad["schema_version"] = "mcsk-resident-game-read-v2-integration-v1"
        with self.assertRaises(ContractViolation):
            project_game_read_v2_snapshot(
                run_id="parent-read:bad-lineage",
                config=self.config,
                events=self.events,
                state=self.state,
                request=self.request("public", "public"),
                integration_contract=bad,
            )


if __name__ == "__main__":
    unittest.main()
