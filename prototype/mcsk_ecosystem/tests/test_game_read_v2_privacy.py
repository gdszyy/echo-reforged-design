from __future__ import annotations

import json
import unittest

from mcsk_ecosystem.game_read_v2 import (
    GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION,
    GAME_READ_V2_REQUEST_SCHEMA_VERSION,
    project_game_read_v2_evidence_page,
    project_game_read_v2_snapshot,
    source_for,
)
from mcsk_ecosystem.resident_joint_fixture import create_resident_joint_fixture


class GameReadV2PrivacyTests(unittest.TestCase):
    def test_unobserved_bystander_and_public_projection_do_not_receive_private_evidence(self) -> None:
        fixture = create_resident_joint_fixture()
        fixture.engine.advance(1)
        engine = fixture.engine
        source = source_for(
            config=engine.config,
            events=engine.journal.export(),
            state=engine.state,
        )

        def request(view: str, scope: str) -> dict:
            return {
                "schema_version": GAME_READ_V2_REQUEST_SCHEMA_VERSION,
                "view": view,
                "actor_scope": scope,
                "authorization": {
                    "schema_version": GAME_READ_V2_AUTHORIZATION_SCHEMA_VERSION,
                    "authorization_id": f"privacy:{view}:{scope}",
                    "view": view,
                    "actor_scope": scope,
                    "grant_source": "privacy-test",
                },
                "source": source,
                "approved_pack_refs": list(
                    fixture.integration_contract["execution"]["pack_refs"].values()
                ),
            }

        public = project_game_read_v2_snapshot(
            run_id="privacy-run",
            config=engine.config,
            events=engine.journal.export(),
            state=engine.state,
            request=request("public", "public"),
            integration_contract=fixture.integration_contract,
        )
        bystander = project_game_read_v2_snapshot(
            run_id="privacy-run",
            config=engine.config,
            events=engine.journal.export(),
            state=engine.state,
            request=request("self", "p000"),
            integration_contract=fixture.integration_contract,
        )
        public_text = json.dumps(public, sort_keys=True)
        bystander_text = json.dumps(bystander, sort_keys=True)
        self.assertNotIn("p007 distrusts p005 only in route information", public_text)
        self.assertNotIn("p007 distrusts p005 only in route information", bystander_text)
        self.assertNotIn("the unseen river-spirit favors drinking during cold strain", public_text)
        self.assertNotIn("the unseen river-spirit favors drinking during cold strain", bystander_text)

        page = project_game_read_v2_evidence_page(
            run_id="privacy-run",
            config=engine.config,
            events=engine.journal.export(),
            state=engine.state,
            request=request("self", "p000"),
            integration_contract=fixture.integration_contract,
            after_sequence=0,
            limit=100,
        )
        self.assertTrue(
            all(
                record.get("owner_actor_id") in {None, "p000"}
                for record in page["records"]
            )
        )


if __name__ == "__main__":
    unittest.main()
