from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.audit import negative_narrative_gate, run_audit
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.model import default_civilization_config
from mcsk_ecosystem.state import StateReducer


class AuditTests(unittest.TestCase):
    def test_full_audit_passes_and_is_read_only(self) -> None:
        engine = EcosystemEngine.create()
        engine.advance(40)
        before_events = engine.journal.digest()
        before_state = engine.reducer.snapshot_hash()
        result = run_audit(
            engine.journal,
            engine.reducer,
            cycle_ticks=engine.config["cycle_ticks"],
            story_claim_limit=20,
        )
        self.assertEqual(result["verdict"], "PASS")
        self.assertTrue(all(item["status"] == "PASS" for item in result["checks"]))
        self.assertEqual(engine.journal.digest(), before_events)
        self.assertEqual(engine.reducer.snapshot_hash(), before_state)

    def test_audit_detects_authoritative_state_mismatch(self) -> None:
        engine = EcosystemEngine.create()
        engine.advance(10)
        altered = deepcopy(engine.state)
        altered["actors"]["p000"]["location_id"] = "mine"
        result = run_audit(engine.journal, altered, cycle_ticks=engine.config["cycle_ticks"])
        statuses = {item["check_id"]: item["status"] for item in result["checks"]}
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(statuses["state-replay-equivalence"], "FAIL")
        self.assertEqual(statuses["independent-metric-recompute"], "FAIL")

    def test_unsupported_story_text_is_rejected(self) -> None:
        engine = EcosystemEngine.create()
        engine.advance(5)
        self.assertEqual(negative_narrative_gate(engine.journal)["status"], "PASS")

    def test_completed_settlement_without_its_committed_fact_fails_closure(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        runtime = engine.civilization
        assert runtime is not None
        result = runtime.decide(
            "p003", {"kind": "space_entry", "target_id": "space:cedar-house"}
        )
        settlement = engine.journal.get(result["settlement_event_id"])
        truncated = engine.journal.export()[: settlement["sequence"] + 1]
        reducer = StateReducer.replay(truncated)
        audit = run_audit(
            truncated,
            reducer,
            cycle_ticks=engine.config["cycle_ticks"],
            check_macro=False,
            check_narrative=False,
        )
        statuses = {item["check_id"]: item["status"] for item in audit["checks"]}
        self.assertEqual(audit["verdict"], "FAIL")
        self.assertEqual(statuses["settled-effect-cardinality-and-completeness"], "FAIL")

    def test_civilization_root_without_expanded_physical_seeds_fails_audit(self) -> None:
        engine = EcosystemEngine.create(default_civilization_config())
        root_only = [engine.journal.export()[0]]
        reducer = StateReducer.replay(root_only)
        audit = run_audit(
            root_only,
            reducer,
            cycle_ticks=engine.config["cycle_ticks"],
            check_macro=False,
            check_narrative=False,
        )
        statuses = {item["check_id"]: item["status"] for item in audit["checks"]}
        self.assertEqual(audit["verdict"], "FAIL")
        self.assertEqual(statuses["complete-root-physical-expansion"], "FAIL")


if __name__ == "__main__":
    unittest.main()
