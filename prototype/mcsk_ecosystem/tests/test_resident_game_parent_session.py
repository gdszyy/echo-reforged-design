from __future__ import annotations

from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.resident_game_session import (
    ResidentGameService,
    create_resident_self_p003_service,
)


class ResidentGameParentSessionTests(unittest.TestCase):
    def test_parent_factory_binds_v13_reads_social_evidence_and_steps_once(self) -> None:
        service = create_resident_self_p003_service()
        read_request = service.initial_read_request()

        self.assertEqual(read_request["view"], "self")
        self.assertEqual(read_request["actor_scope"], "p003")
        self.assertEqual(
            read_request["authorization"]["authorization_id"],
            "m8-parent-v13-self-p003-reference",
        )
        self.assertEqual(
            [ref["pack_version"] for ref in read_request["approved_pack_refs"]],
            ["v2", "v2", "v2", "v2"],
        )

        created = service.resident_create_session(
            request_id="parent-self-create",
            read_request=deepcopy(read_request),
        )
        self.assertEqual(created["world_step"], 8)
        self.assertEqual(created["source"], read_request["source"])
        session_ref = service._resident_template_contract["execution"][
            "pack_refs"
        ]["session_runtime"]
        session_pack = next(
            pack
            for pack in service._resident_template_contract[
                "parameter_registries"
            ]["session_runtime"]
            if pack["content_sha256"] == session_ref["content_sha256"]
        )
        self.assertEqual(
            session_pack["values"]["initial_reference_world_step_u64"],
            created["world_step"],
        )

        recognizers = {
            row["recognizer_id"]: row
            for row in created["snapshot"]["recognizers"]
        }
        self.assertEqual(len(recognizers), 8)
        for recognizer_id in (
            "threat-contact-evidence",
            "coordination-evidence",
            "ritual",
            "legitimacy",
            "order",
        ):
            self.assertEqual(
                recognizers[recognizer_id]["status"], "READ_ONLY_AVAILABLE"
            )
            self.assertFalse(recognizers[recognizer_id]["write_authority"])
        for recognizer_id in ("religion", "sacred"):
            self.assertEqual(
                recognizers[recognizer_id]["status"],
                "UNAVAILABLE_NOT_AUTHORIZED",
            )
            self.assertFalse(recognizers[recognizer_id]["write_authority"])

        resident = next(
            row
            for row in created["snapshot"]["residents"]
            if row["actor_id"] == "p003"
        )
        social = resident["explanation"]["relations"]
        self.assertEqual(
            social["schema_version"],
            "mcsk-resident-action-evidence-v10-draft",
        )
        self.assertEqual(social["authorization_effect"], "none")
        self.assertEqual(social["threat"]["audience_actor_id"], "p003")
        self.assertIsNone(social["threat"]["public_reputation"])
        self.assertIsNone(social["threat"]["recognition"])
        self.assertEqual(social["coordination"]["audience_actor_id"], "p003")
        self.assertEqual(social["coordination"]["authorization_effect"], "none")
        self.assertTrue(
            social["coordination"]["input_integrity"]["read_only_verified"]
        )

        receipt = service.resident_step_session(
            created["session_id"],
            request_id="parent-self-step-9",
            expected_world_step=8,
            read_request=deepcopy(created["read_request"]),
        )
        self.assertEqual(receipt["applied_world_step"], 9)
        self.assertEqual(receipt["from_source"], created["source"])
        self.assertNotEqual(
            receipt["to_source"]["state_hash"],
            receipt["from_source"]["state_hash"],
        )
        self.assertNotIn("intent", receipt)

        wrong_seed_contract = deepcopy(service._resident_template_contract)
        wrong_seed_contract["execution"]["seed"] = (
            service._resident_template_config["seed"] + 1
        )
        wrong_seed_template = SimpleNamespace(
            engine=SimpleNamespace(config=deepcopy(service._resident_template_config)),
            integration_contract=wrong_seed_contract,
        )
        with patch(
            "mcsk_ecosystem.resident_game_session.create_resident_parent_joint_fixture",
            return_value=wrong_seed_template,
        ), patch(
            "mcsk_ecosystem.resident_game_session.project_game_read_v2_snapshot"
        ) as projection:
            with self.assertRaisesRegex(
                ContractViolation,
                "execution seed differs from the authoritative config seed",
            ):
                ResidentGameService(
                    view="self",
                    actor_scope="p003",
                    lineage="parent-v13",
                )
            projection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
