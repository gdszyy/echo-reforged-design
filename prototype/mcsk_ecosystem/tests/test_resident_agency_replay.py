from __future__ import annotations

import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.resident_action_read import (
    RESIDENT_ACTION_AUTHORIZATION_SCHEMA_VERSION,
    RESIDENT_ACTION_VIEW_REQUEST_SCHEMA_VERSION,
    project_resident_action_evidence,
)
from mcsk_ecosystem.resident_agency import (
    RESIDENT_AGENCY_PROJECTION_SCHEMA_VERSION,
)
from mcsk_ecosystem.resident_agency_fixture import create_resident_agency_fixture
from mcsk_ecosystem.state import StateReducer


def _request(events: list[dict], state: dict, view: str, actor_scope: str) -> dict:
    head = events[-1]
    return {
        "schema_version": RESIDENT_ACTION_VIEW_REQUEST_SCHEMA_VERSION,
        "view": view,
        "actor_scope": actor_scope,
        "authorization": {
            "schema_version": RESIDENT_ACTION_AUTHORIZATION_SCHEMA_VERSION,
            "authorization_id": f"grant:m4a:{view}:{actor_scope}",
            "view": view,
            "actor_scope": actor_scope,
        },
        "source": {
            "head_sequence": head["sequence"],
            "head_event_id": head["event_id"],
            "head_event_hash": head["event_hash"],
            "state_hash": sha256_json(state),
        },
    }


class ResidentAgencyReplayTests(unittest.TestCase):
    def test_event_replay_and_verified_snapshot_are_exact(self) -> None:
        engine = create_resident_agency_fixture().engine
        engine.advance(3)
        events = engine.journal.export()
        snapshot = engine.capture_snapshot()

        restored = EcosystemEngine.from_events(engine.config, events)
        self.assertEqual(restored.state, engine.state)
        self.assertEqual(restored.journal.canonical_bytes(), engine.journal.canonical_bytes())
        self.assertEqual(restored.journal.digest(), engine.journal.digest())

        reducer = StateReducer.from_verified_snapshot(
            snapshot["state"],
            sequence=snapshot["sequence"],
            prior_events=events,
        )
        self.assertEqual(reducer.snapshot_hash(), snapshot["state_hash"])
        self.assertEqual(reducer.snapshot(), engine.state)

    def test_same_seed_same_config_produces_byte_equivalent_agency_events(self) -> None:
        left = create_resident_agency_fixture().engine
        right = create_resident_agency_fixture().engine
        left.advance(3)
        right.advance(3)

        self.assertEqual(left.config, right.config)
        self.assertEqual(left.state, right.state)
        self.assertEqual(left.journal.canonical_bytes(), right.journal.canonical_bytes())

    def test_public_self_audit_views_preserve_private_agency_boundary(self) -> None:
        engine = create_resident_agency_fixture().engine
        engine.advance(1)
        events = engine.journal.export()
        state = engine.state
        journal_before = engine.journal.canonical_bytes()
        state_before = engine.reducer.snapshot_hash()

        projections = {
            view: project_resident_action_evidence(
                config=engine.config,
                events=events,
                state=state,
                request=_request(events, state, view, scope),
                inferences=[],
            )
            for view, scope in (
                ("public", "public"),
                ("self", "p003"),
                ("audit", "all"),
            )
        }
        public = projections["public"]
        own = projections["self"]
        audit = projections["audit"]
        self.assertEqual(public["schema_version"], RESIDENT_AGENCY_PROJECTION_SCHEMA_VERSION)
        self.assertIsNone(public["agency_state"])
        self.assertFalse(
            any(record["scope"] == "private" for record in public["records"])
        )
        self.assertEqual(own["agency_state"]["actor_id"], "p003")
        self.assertTrue(
            any(
                record["kind"] == "goal_transitioned"
                and record["owner_actor_id"] == "p003"
                and record["payload"] is not None
                for record in own["records"]
            )
        )
        self.assertFalse(
            any(
                record["scope"] == "private"
                and record["owner_actor_id"] != "p003"
                for record in own["records"]
            )
        )
        self.assertEqual(set(audit["agency_state"]), set(state["actors"]))
        self.assertEqual(engine.journal.canonical_bytes(), journal_before)
        self.assertEqual(engine.reducer.snapshot_hash(), state_before)


if __name__ == "__main__":
    unittest.main()
