"""Goal 1/P1 separately built public, self, and audit read boundaries."""

from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.errors import ContractViolation

if __package__:
    from .test_resident_information_lineage_contract import (
        fresh_full_lineage_engine,
    )
else:
    from test_resident_information_lineage_contract import (
        fresh_full_lineage_engine,
    )


def _projection(engine, *, view: str, actor_scope: str) -> dict:
    request = engine.resident_information_read_request(
        view=view, actor_scope=actor_scope
    )
    return engine.resident_information_read_projection(request=request)


class ResidentInformationLineagePrivacyTests(unittest.TestCase):
    def test_public_view_exposes_claims_and_deliveries_without_private_records(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        projection = _projection(engine, view="public", actor_scope="public")
        records = projection["records"]
        self.assertEqual(projection["view"], "public")
        self.assertEqual(records["observations"], [])
        self.assertEqual(records["receipts"], [])
        self.assertEqual(records["direct_interactions"], [])
        self.assertGreater(len(records["messages"]), 0)
        self.assertGreater(len(records["deliveries"]), 0)
        self.assertTrue(
            all(
                "direct_source_event_id" not in message
                for message in records["messages"]
            )
        )
        self.assertTrue(
            all(
                "prior_receipt_id" not in relay
                and "prior_receipt_event_id" not in relay
                and "hop_chain" not in relay
                for relay in records["relays"]
            )
        )
        self.assertTrue(
            all("source_event" not in fact for fact in records["fact_sources"])
        )
        self.assertTrue(
            all(
                message["truth_status"] == "PUBLIC_CLAIM_NOT_SETTLED_TRUTH"
                for message in records["messages"]
            )
        )

    def test_self_view_adds_only_the_requesting_residents_private_information(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        projection = _projection(engine, view="self", actor_scope="p007")
        records = projection["records"]
        self.assertTrue(records["observations"])
        self.assertTrue(records["receipts"])
        self.assertTrue(
            all(
                record["observer_actor_id"] == "p007"
                for record in records["observations"]
            )
        )
        self.assertTrue(
            all(
                record["recipient_actor_id"] == "p007"
                for record in records["receipts"]
            )
        )
        self.assertTrue(
            all(
                "p007" in record["party_actor_ids"]
                for record in records["direct_interactions"]
            )
        )
        for message in records["messages"]:
            if message["sender_actor_id"] == "p007":
                self.assertIn("direct_source_event_id", message)
            else:
                self.assertNotIn("direct_source_event_id", message)
        self.assertFalse(
            any(
                record.get("observer_actor_id") == "p001"
                for record in records["observations"]
            )
        )

    def test_audit_view_can_recompute_every_p1_chain_without_unrelated_private_state(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        projection = _projection(engine, view="audit", actor_scope="all")
        records = projection["records"]
        information = engine.state["resident_information"]
        self.assertEqual(len(records["observations"]), len(information["observations"]))
        self.assertEqual(len(records["messages"]), len(information["messages"]))
        self.assertEqual(len(records["deliveries"]), len(information["deliveries"]))
        self.assertEqual(len(records["receipts"]), len(information["receipts"]))
        self.assertEqual(len(records["relays"]), len(information["relays"]))
        self.assertEqual(
            len(records["direct_interactions"]),
            len(information["direct_interactions"]),
        )
        self.assertTrue(
            all(
                fact["source_event"]["event_id"] == fact["source_event_id"]
                and fact["source_event"]["event_hash"] == fact["source_event_hash"]
                and fact["record_event"]["event_id"]
                in {
                    wrapper["event_id"]
                    for wrapper in information["fact_sources"].values()
                }
                for fact in records["fact_sources"]
            )
        )
        self.assertTrue(
            all(
                "prior_receipt_event_id" in relay and "hop_chain" in relay
                for relay in records["relays"]
            )
        )
        for collection_name in (
            "observations",
            "messages",
            "deliveries",
            "receipts",
            "relays",
            "direct_interactions",
        ):
            self.assertTrue(records[collection_name])
            self.assertTrue(
                all(
                    record["record_event"]["event_hash"]
                    == engine.journal.get(
                        record["record_event"]["event_id"]
                    )["event_hash"]
                    for record in records[collection_name]
                )
            )
        self.assertEqual(
            set(records),
            {
                "fact_sources",
                "observations",
                "messages",
                "deliveries",
                "receipts",
                "relays",
                "direct_interactions",
                "lifecycle_history",
                "current_status",
            },
        )
        self.assertNotIn("resident_learning", projection)
        self.assertNotIn("private", projection)
        self.assertNotIn("accounts", projection)

    def test_stale_forged_or_wrong_scope_read_requests_fail_closed(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        stale_request = engine.resident_information_read_request(
            view="public", actor_scope="public"
        )
        eligible = min(
            (
                wrapper["record"]
                for wrapper in engine.state["resident_information"][
                    "messages"
                ].values()
                if wrapper["record"]["expires_tick"] <= engine.current_tick
            ),
            key=lambda record: (record["expires_tick"], record["message_id"]),
        )
        engine.record_resident_information_lifecycle(
            subject_kind="message",
            subject_id=eligible["message_id"],
            transition="expire",
            reason_code="ttl-reached",
        )
        before = (sha256_json(engine.state), engine.journal.digest())
        with self.assertRaisesRegex(ContractViolation, "stale or forged"):
            engine.resident_information_read_projection(request=stale_request)

        forged = engine.resident_information_read_request(
            view="audit", actor_scope="all"
        )
        forged = deepcopy(forged)
        forged["source"]["state_sha256"] = "0" * 64
        with self.assertRaisesRegex(ContractViolation, "stale or forged"):
            engine.resident_information_read_projection(request=forged)

        wrong_actor = engine.resident_information_read_request(
            view="self", actor_scope="p999"
        )
        with self.assertRaisesRegex(ContractViolation, "unknown"):
            engine.resident_information_read_projection(request=wrong_actor)
        with self.assertRaisesRegex(ContractViolation, "actor scope"):
            engine.resident_information_read_request(
                view="public", actor_scope="p007"
            )
        self.assertEqual((sha256_json(engine.state), engine.journal.digest()), before)

        audit = _projection(engine, view="audit", actor_scope="all")
        lifecycle = audit["records"]["lifecycle_history"][-1]
        self.assertEqual(lifecycle["to_status"], "expired")
        self.assertEqual(
            lifecycle["record_event"]["kind"],
            "resident_information_public_lifecycle_recorded",
        )

    def test_all_read_views_are_deterministic_and_have_zero_authority_writes(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        before = {
            "state_sha256": sha256_json(engine.state),
            "reducer_hash": engine.reducer.snapshot_hash(),
            "journal_sha256": engine.journal.digest(),
            "journal_head_hash": engine.journal.head_hash,
            "event_count": len(engine.journal.export()),
        }
        cases = (
            ("public", "public"),
            ("self", "p007"),
            ("audit", "all"),
        )
        for view, actor_scope in cases:
            first = _projection(engine, view=view, actor_scope=actor_scope)
            second = _projection(engine, view=view, actor_scope=actor_scope)
            self.assertEqual(first, second)
            self.assertEqual(first["authority_effect"], "none")
        after = {
            "state_sha256": sha256_json(engine.state),
            "reducer_hash": engine.reducer.snapshot_hash(),
            "journal_sha256": engine.journal.digest(),
            "journal_head_hash": engine.journal.head_hash,
            "event_count": len(engine.journal.export()),
        }
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
