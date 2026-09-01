from __future__ import annotations

from copy import deepcopy
import unittest
from unittest.mock import patch

from mcsk_ecosystem.errors import (
    ContractViolation,
    LiveSessionCapacityError,
    LiveSessionConflict,
)
from mcsk_ecosystem.resident_game_session import (
    RESIDENT_GAME_SESSION_SCHEMA_VERSION,
    ResidentGameService,
)


class ResidentGameSessionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = ResidentGameService(view="public", actor_scope="public")
        self.initial_request = self.service.initial_read_request()

    def create(self, request_id: str = "create-public") -> dict:
        return self.service.resident_create_session(
            request_id=request_id,
            read_request=deepcopy(self.initial_request),
        )

    def test_create_binds_exact_view_scope_grant_pack_and_source(self) -> None:
        envelope = self.create()

        self.assertEqual(envelope["schema_version"], RESIDENT_GAME_SESSION_SCHEMA_VERSION)
        self.assertEqual(envelope["snapshot"]["view"], "public")
        self.assertEqual(envelope["snapshot"]["actor_scope"], "public")
        self.assertEqual(envelope["read_request"], self.initial_request)
        self.assertEqual(envelope["source"], self.initial_request["source"])

    def test_missing_or_changed_binding_fails_before_session_creation(self) -> None:
        for field in (
            "view",
            "actor_scope",
            "authorization",
            "source",
            "approved_pack_refs",
        ):
            with self.subTest(field=field):
                invalid = deepcopy(self.initial_request)
                invalid.pop(field)
                with self.assertRaises(ContractViolation):
                    self.service.resident_create_session(
                        request_id=f"missing-{field}",
                        read_request=invalid,
                    )
        self.assertEqual(self.service.resident_session_count(), 0)

        wrong_grant = deepcopy(self.initial_request)
        wrong_grant["authorization"]["authorization_id"] = "wrong-grant"
        with self.assertRaises(ContractViolation):
            self.service.resident_create_session(
                request_id="wrong-grant",
                read_request=wrong_grant,
            )
        self.assertEqual(self.service.resident_session_count(), 0)

    def test_resume_and_evidence_require_current_exact_binding(self) -> None:
        created = self.create()
        session_id = created["session_id"]

        resumed = self.service.resident_resume_session(
            session_id,
            read_request=deepcopy(created["read_request"]),
        )
        self.assertEqual(resumed, created)

        wrong_scope = deepcopy(created["read_request"])
        wrong_scope["actor_scope"] = "p003"
        with self.assertRaises(ContractViolation):
            self.service.resident_resume_session(
                session_id,
                read_request=wrong_scope,
            )

        page = self.service.resident_evidence_page(
            session_id,
            read_request=deepcopy(created["read_request"]),
            after_sequence=0,
            limit=3,
        )
        self.assertEqual(len(page["records"]), 3)
        self.assertTrue(all("audit_payload" not in record for record in page["records"]))

        detail = self.service.resident_evidence_detail(
            session_id,
            read_request=deepcopy(created["read_request"]),
            evidence_id=page["records"][0]["evidence_id"],
        )
        self.assertNotIn("audit_payload", detail["record"])

    def test_one_step_is_autonomous_idempotent_and_source_bound(self) -> None:
        created = self.create()
        session_id = created["session_id"]
        before_source = deepcopy(created["source"])
        before_hash = before_source["state_hash"]

        receipt = self.service.resident_step_session(
            session_id,
            request_id="step-1",
            expected_world_step=0,
            read_request=deepcopy(created["read_request"]),
        )
        self.assertEqual(receipt["applied_world_step"], 1)
        self.assertNotEqual(receipt["to_source"]["state_hash"], before_hash)
        self.assertNotIn("intent", receipt)

        retry = self.service.resident_step_session(
            session_id,
            request_id="step-1",
            expected_world_step=0,
            read_request=deepcopy(created["read_request"]),
        )
        self.assertEqual(retry, receipt)

        with self.assertRaises(LiveSessionConflict):
            self.service.resident_step_session(
                session_id,
                request_id="step-1",
                expected_world_step=1,
                read_request=deepcopy(receipt["session"]["read_request"]),
            )

        with self.assertRaises(ContractViolation):
            self.service.resident_resume_session(
                session_id,
                read_request=deepcopy(created["read_request"]),
            )

    def test_post_write_projection_failure_faults_and_preserves_last_good(self) -> None:
        created = self.create()
        session_id = created["session_id"]
        with patch(
            "mcsk_ecosystem.resident_game_session.project_game_read_v2_snapshot",
            side_effect=ContractViolation("injected read-v2 projection failure"),
        ):
            with self.assertRaises(Exception):
                self.service.resident_step_session(
                    session_id,
                    request_id="fault-step",
                    expected_world_step=0,
                    read_request=deepcopy(created["read_request"]),
                )

        faulted = self.service.resident_faulted_session(session_id)
        self.assertEqual(faulted["lifecycle_state"], "faulted")
        self.assertEqual(faulted["world_step"], 0)
        self.assertEqual(faulted["source"], created["source"])

    def test_public_self_and_audit_factories_do_not_change_world_hash(self) -> None:
        services = (
            ResidentGameService(view="public", actor_scope="public"),
            ResidentGameService(view="self", actor_scope="p003"),
            ResidentGameService(view="audit", actor_scope="all"),
        )
        sources = []
        for index, service in enumerate(services):
            envelope = service.resident_create_session(
                request_id=f"view-{index}",
                read_request=service.initial_read_request(),
            )
            sources.append(envelope["source"])
        self.assertEqual(sources[0], sources[1])
        self.assertEqual(sources[1], sources[2])

    def test_step_interval_capacity_and_idle_ttl_are_enforced(self) -> None:
        now = [0.0]
        service = ResidentGameService(
            view="public",
            actor_scope="public",
            max_sessions=1,
            idle_ttl_seconds=10,
            clock=lambda: now[0],
        )
        initial = service.initial_read_request()
        first = service.resident_create_session(
            request_id="bounded-first",
            read_request=deepcopy(initial),
        )
        with self.assertRaises(LiveSessionCapacityError):
            service.resident_create_session(
                request_id="bounded-second",
                read_request=deepcopy(initial),
            )

        first_step = service.resident_step_session(
            first["session_id"],
            request_id="bounded-step-1",
            expected_world_step=0,
            read_request=deepcopy(first["read_request"]),
        )
        with self.assertRaisesRegex(LiveSessionConflict, "step interval"):
            service.resident_step_session(
                first["session_id"],
                request_id="bounded-step-2",
                expected_world_step=1,
                read_request=deepcopy(first_step["session"]["read_request"]),
            )
        now[0] = 2.0
        second_step = service.resident_step_session(
            first["session_id"],
            request_id="bounded-step-2",
            expected_world_step=1,
            read_request=deepcopy(first_step["session"]["read_request"]),
        )
        self.assertEqual(second_step["applied_world_step"], 2)

        now[0] = 12.0
        replacement = service.resident_create_session(
            request_id="bounded-second",
            read_request=deepcopy(initial),
        )
        self.assertNotEqual(replacement["session_id"], first["session_id"])


if __name__ == "__main__":
    unittest.main()
