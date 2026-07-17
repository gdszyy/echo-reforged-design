"""Regression tests for the non-AI runtime story-generation invariants."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path


PROTOTYPE_ROOT = Path(__file__).resolve().parents[1]
TOOLS_ROOT = PROTOTYPE_ROOT / "tools"
for path in (PROTOTYPE_ROOT, TOOLS_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from _common import (  # noqa: E402
    UNCERTAIN_CAUSAL_MODALITIES,
    assert_byte_determinism,
    belief_by_id,
    bound_fact_ids,
    causal_claim_event_pair,
    causal_claims,
    cited_fact_ids,
    event_ids_for_fact_ids,
    fact_by_id,
    factual_claim_errors,
    generate_fixture,
    graph_audience_beliefs,
    graph_causal_links,
    graph_facts,
    load_fixtures,
    rebuild_matches_result,
    required_fact_coverage_errors,
)
from narrative_mvp import (  # noqa: E402
    EventJournalError,
    PatternPackValidationError,
    canonical_json_bytes,
    collect_pattern_pack_errors,
    load_default_pattern_pack,
    sha256,
    validate_instance,
    validate_pattern_pack,
)


class RuntimeNarrativeInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pack = load_default_pattern_pack()
        cls.fixtures = {item["fixture_id"]: item for item in load_fixtures()}
        cls.results = {
            fixture_id: generate_fixture(fixture, pattern_pack=cls.pack)
            for fixture_id, fixture in cls.fixtures.items()
        }

    def test_fixture_baseline_covers_two_cycles_and_10_to_15_event_types(self) -> None:
        event_types = {
            event["event_type"]
            for fixture in self.fixtures.values()
            for event in fixture["event_log"]["events"]
        }
        cycles = {
            event["cycle"]
            for fixture in self.fixtures.values()
            for event in fixture["event_log"]["events"]
        }
        self.assertEqual(5, len(self.fixtures))
        self.assertGreaterEqual(len(event_types), 10)
        self.assertLessEqual(len(event_types), 15)
        self.assertEqual({1, 2}, cycles)

    def test_same_journal_pack_and_seed_are_byte_identical_for_100_runs(self) -> None:
        for fixture in self.fixtures.values():
            with self.subTest(fixture=fixture["fixture_id"]):
                baseline, _ = assert_byte_determinism(fixture, self.pack, 100)
                self.assertEqual(
                    canonical_json_bytes(self.results[fixture["fixture_id"]]),
                    canonical_json_bytes(baseline),
                )

    def test_fact_graph_is_fully_rebuilt_from_each_event_journal(self) -> None:
        for fixture_id, fixture in self.fixtures.items():
            with self.subTest(fixture=fixture_id):
                result = self.results[fixture_id]
                self.assertTrue(rebuild_matches_result(fixture, result, self.pack))
                journal_event_ids = {
                    event["event_id"] for event in fixture["event_log"]["events"]
                }
                rebuilt_event_ids = {
                    fact["event_id"] for fact in graph_facts(result["fact_graph"])
                }
                self.assertEqual(journal_event_ids, rebuilt_event_ids)

    def test_planning_never_mutates_or_rehashes_the_event_journal(self) -> None:
        for fixture_id, fixture in self.fixtures.items():
            with self.subTest(fixture=fixture_id):
                before = copy.deepcopy(fixture["event_log"])
                before_bytes = canonical_json_bytes(before)
                result = generate_fixture(fixture, pattern_pack=self.pack)
                self.assertEqual(before_bytes, canonical_json_bytes(fixture["event_log"]))
                self.assertEqual(sha256(before_bytes), result["event_log_hash"])
                self.assertEqual(result["event_log_hash"], result["journal_hash_after"])

    def test_every_canonical_claim_cites_known_fact_ids(self) -> None:
        for fixture_id, result in self.results.items():
            with self.subTest(fixture=fixture_id):
                self.assertEqual([], factual_claim_errors(result))
                all_fact_ids = set(fact_by_id(result["fact_graph"]))
                self.assertLessEqual(cited_fact_ids(result), all_fact_ids)

    def test_required_pattern_facts_are_bound_or_cited(self) -> None:
        for fixture_id, fixture in self.fixtures.items():
            with self.subTest(fixture=fixture_id):
                self.assertEqual(
                    [], required_fact_coverage_errors(fixture, self.results[fixture_id])
                )

    def test_missing_causal_edge_is_never_upgraded_from_rumor(self) -> None:
        result = self.results["mining_tragedy"]
        beliefs = belief_by_id(result["fact_graph"])
        matches = []
        for claim in causal_claims(result):
            causes, effects = causal_claim_event_pair(claim, result["fact_graph"])
            if "mt.e01" in causes and "mt.e02" in effects:
                matches.append(claim)
        self.assertTrue(matches, "mining->surge attribution must remain inspectable")
        for claim in matches:
            self.assertIn(claim["modality"], UNCERTAIN_CAUSAL_MODALITIES)
            self.assertEqual([], claim.get("causal_link_ids", []))
            self.assertTrue(claim["belief_ids"])
            cause_fact_id = claim["cause_fact_ids"][0]
            effect_fact_id = claim["effect_fact_ids"][0]
            for belief_id in claim["belief_ids"]:
                self.assertIn(belief_id, beliefs)
                belief = beliefs[belief_id]
                self.assertEqual("causes", belief["relation"])
                self.assertLess(
                    belief["fact_ids"].index(cause_fact_id),
                    belief["fact_ids"].index(effect_fact_id),
                )
                self.assertEqual(
                    ["mt.e01", "mt.e02"], belief["about_event_ids"]
                )
                self.assertEqual("mt.e02", belief["source_event_id"])

    def test_explicit_heroic_causal_chain_remains_canonical(self) -> None:
        result = self.results["heroic_defense"]
        links = {
            (link["cause_event_id"], link["effect_event_id"]): link
            for link in graph_causal_links(result["fact_graph"])
        }
        self.assertIn(("hd.e02", "hd.e03"), links)
        self.assertIn(("hd.e03", "hd.e04"), links)
        linked_claims = [
            claim for claim in causal_claims(result) if claim.get("causal_link_ids")
        ]
        self.assertTrue(linked_claims)
        self.assertTrue(all(claim["modality"] == "canonical" for claim in linked_claims))
        self.assertTrue(all(claim["belief_ids"] == [] for claim in linked_claims))

    def test_registered_edge_never_canonicalizes_uncertain_endpoint_facts(self) -> None:
        fixture = copy.deepcopy(self.fixtures["mining_tragedy"])
        surge = fixture["event_log"]["events"][1]
        collapse = fixture["event_log"]["events"][2]
        surge["claim_modality"] = "rumor"
        collapse["audience_beliefs"] = [
            {
                "audience_id": "settlement.blue_hollow",
                "about_event_ids": ["mt.e02", "mt.e03"],
                "relation": "causes",
                "modality": "believed",
                "confidence": 0.6,
            }
        ]

        result = generate_fixture(fixture, pattern_pack=self.pack)
        self.assertEqual("mining_tragedy", result["pattern_ref"]["id"])
        facts = fact_by_id(result["fact_graph"])
        target_claims = []
        for claim in causal_claims(result):
            endpoint_modalities = {
                facts[fact_id]["modality"] for fact_id in claim["fact_ids"]
            }
            if endpoint_modalities != {"canonical"}:
                self.assertNotEqual("canonical", claim["modality"])
            if claim["cause_fact_ids"] == ["fact:mt.e02"] and claim[
                "effect_fact_ids"
            ] == ["fact:mt.e03"]:
                target_claims.append(claim)

        self.assertEqual(1, len(target_claims))
        self.assertIn(target_claims[0]["modality"], UNCERTAIN_CAUSAL_MODALITIES)
        self.assertTrue(target_claims[0]["belief_ids"])
        self.assertEqual([], target_claims[0]["causal_link_ids"])

    def test_removing_mining_belief_uses_safe_chronicle_without_rumor(self) -> None:
        fixture = copy.deepcopy(self.fixtures["mining_tragedy"])
        fixture["event_log"]["events"][1].pop("audience_beliefs")
        result = generate_fixture(fixture, pattern_pack=self.pack)
        self.assertEqual("factual_chronicle", result["pattern_ref"]["id"])
        self.assertEqual([], graph_audience_beliefs(result["fact_graph"]))
        self.assertFalse(
            any(
                claim["kind"] == "causal_attribution"
                and claim["modality"] in UNCERTAIN_CAUSAL_MODALITIES
                for claim in result["claims"]
            )
        )
        self._assert_factual_chronicle_fallback_is_legal(fixture, result)

    def test_changing_seed_never_changes_rebuilt_facts(self) -> None:
        for fixture_id, fixture in self.fixtures.items():
            expected_graph = canonical_json_bytes(self.results[fixture_id]["fact_graph"])
            expected_journal_hash = self.results[fixture_id]["event_log_hash"]
            for seed in range(10):
                with self.subTest(fixture=fixture_id, seed=seed):
                    result = generate_fixture(fixture, pattern_pack=self.pack, seed=seed)
                    self.assertEqual(expected_graph, canonical_json_bytes(result["fact_graph"]))
                    self.assertEqual(expected_journal_hash, result["event_log_hash"])
                    self.assertEqual([], factual_claim_errors(result))

    def test_no_solution_never_backfills_a_past_canonical_event(self) -> None:
        fixture = self.fixtures["dead_actor_backfill_rejected"]
        result = self.results["dead_actor_backfill_rejected"]
        journal_event_ids = {
            event["event_id"] for event in fixture["event_log"]["events"]
        }
        graph_event_ids = {fact["event_id"] for fact in graph_facts(result["fact_graph"])}
        self.assertEqual(journal_event_ids, graph_event_ids)
        self.assertNotIn(
            "migration_arrived", {fact["predicate"] for fact in graph_facts(result["fact_graph"])}
        )
        proposal = result["proposal"]
        self.assertIsNotNone(proposal)
        self.assertEqual("future_only", proposal["temporal_scope"])
        self.assertFalse(proposal["canonical"])
        self.assertEqual("rejected", proposal["status"])

    def test_pattern_pack_refs_versions_slots_and_schemas_are_legal(self) -> None:
        self.assertIs(self.pack, validate_pattern_pack(self.pack))
        self.assertIs(
            self.pack, validate_instance(self.pack, "pattern_pack.schema.json")
        )
        patterns = {item["id"]: item for item in self.pack["patterns"]}
        templates = {
            (item["id"], item["version"]): item for item in self.pack["templates"]
        }
        for fixture_id, result in self.results.items():
            with self.subTest(fixture=fixture_id):
                self.assertIs(
                    result,
                    validate_instance(result, "generation_result.schema.json"),
                )
                self.assertIs(
                    result["artifact"],
                    validate_instance(
                        result["artifact"], "story_artifact.schema.json"
                    ),
                )
                pattern_ref = result["pattern_ref"]
                self.assertEqual(self.pack["pack_id"], pattern_ref["pack_id"])
                self.assertEqual(self.pack["version"], pattern_ref["pack_version"])
                pattern = patterns[pattern_ref["id"]]
                self.assertEqual(pattern["version"], pattern_ref["version"])
                template_ref = result["template_ref"]
                template = templates[(template_ref["id"], template_ref["version"])]
                self.assertEqual(result["media"], template["medium"])
                self.assertLessEqual(
                    set(template["required_slots"]), set(pattern["template_slots"])
                )

    def test_pack_rejects_event_type_absent_from_event_record_contract(self) -> None:
        incompatible = copy.deepcopy(self.pack)
        incompatible["event_types"] = [
            "fabricated_runtime_event"
            if event_type == "settlement_founded"
            else event_type
            for event_type in incompatible["event_types"]
        ]
        errors = collect_pattern_pack_errors(incompatible)
        self.assertIn(
            "pack_event_type_not_in_event_record",
            {error["code"] for error in errors},
        )
        with self.assertRaises(PatternPackValidationError) as context:
            validate_pattern_pack(incompatible)
        self.assertIn(
            "pack_event_type_not_in_event_record",
            {issue["code"] for issue in context.exception.issues},
        )

    def test_invalid_audience_belief_references_are_rejected(self) -> None:
        def mutated_beliefs(kind: str) -> dict[str, object]:
            fixture = copy.deepcopy(self.fixtures["mining_tragedy"])
            beliefs = fixture["event_log"]["events"][1]["audience_beliefs"]
            if kind == "unknown_belief_about_event":
                beliefs[0]["about_event_ids"] = ["mt.e01", "mt.missing"]
            elif kind == "future_belief_about_event":
                beliefs[0]["about_event_ids"] = ["mt.e01", "mt.e03"]
            elif kind == "causal_belief_requires_two_events":
                beliefs[0]["about_event_ids"] = ["mt.e01"]
            elif kind == "duplicate_audience_belief":
                beliefs.append(copy.deepcopy(beliefs[0]))
            return fixture

        for expected_code in (
            "unknown_belief_about_event",
            "future_belief_about_event",
            "causal_belief_requires_two_events",
            "duplicate_audience_belief",
        ):
            with self.subTest(code=expected_code):
                with self.assertRaises(EventJournalError) as context:
                    generate_fixture(
                        mutated_beliefs(expected_code), pattern_pack=self.pack
                    )
                self.assertIn(
                    expected_code,
                    {issue["code"] for issue in context.exception.issues},
                )

    def _assert_factual_chronicle_fallback_is_legal(
        self, fixture: dict[str, object], result: dict[str, object]
    ) -> None:
        fallback_by_ref = {
            (item["id"], item["version"]): item
            for item in self.pack["fallback_patterns"]
        }
        templates = {
            (item["id"], item["version"]): item for item in self.pack["templates"]
        }
        pattern_ref = result["pattern_ref"]
        fallback_key = (pattern_ref["id"], pattern_ref["version"])
        self.assertIn(fallback_key, fallback_by_ref)
        fallback = fallback_by_ref[fallback_key]
        self.assertEqual("factual_chronicle", fallback["id"])
        self.assertEqual("no_legal_pattern", fallback["trigger"])
        self.assertEqual(fallback["outcome"], result["outcome"])
        self.assertEqual(self.pack["pack_id"], pattern_ref["pack_id"])
        self.assertEqual(self.pack["version"], pattern_ref["pack_version"])
        self.assertIs(
            fallback,
            validate_instance(fallback, "fallback_pattern.schema.json"),
        )
        self.assertIs(
            result,
            validate_instance(result, "generation_result.schema.json"),
        )

        template_ref = result["template_ref"]
        template = templates[(template_ref["id"], template_ref["version"])]
        self.assertIn(result["media"], fallback["allowed_media"])
        self.assertEqual(result["media"], template["medium"])
        self.assertLessEqual(
            set(template["required_slots"]), set(fallback["template_slots"])
        )

        event_log = fixture["event_log"]
        expected_event_ids = {event["event_id"] for event in event_log["events"]}
        graph_facts_by_id = fact_by_id(result["fact_graph"])
        actual_event_ids = {
            fact["event_id"] for fact in graph_facts_by_id.values()
        }
        self.assertEqual(expected_event_ids, actual_event_ids)
        self.assertEqual(
            set(graph_facts_by_id), set(result["fact_bindings"]["chronicle"])
        )
        self.assertEqual(set(graph_facts_by_id), cited_fact_ids(result))
        self.assertEqual([], factual_claim_errors(result))
        self.assertIsNone(result["proposal"])
        self.assertEqual([], result["rejections"])
        self.assertEqual(result["event_log_hash"], result["journal_hash_after"])
        self.assertEqual(sha256(event_log), result["event_log_hash"])

    def test_no_match_uses_registered_factual_chronicle_without_inventing_past(
        self,
    ) -> None:
        fixture = {
            "fixture_id": "fallback_settlement_only",
            "seed": 6606,
            "node_budget": 64,
            "event_log": {
                "journal_id": "journal.fallback_settlement_only",
                "schema_version": "1.0.0",
                "events": [
                    {
                        "event_id": "fb.e01",
                        "cycle": 1,
                        "tick": 1,
                        "event_type": "settlement_founded",
                        "actor_ids": ["settlement.quiet_lamp"],
                        "location_id": "tile.quiet_lamp",
                        "cause_event_ids": [],
                        "payload": {
                            "settlement_id": "settlement.quiet_lamp"
                        },
                    }
                ],
            },
        }
        before = canonical_json_bytes(fixture["event_log"])
        result = generate_fixture(fixture, pattern_pack=self.pack)
        self.assertEqual(before, canonical_json_bytes(fixture["event_log"]))
        self.assertEqual("complete", result["termination"])
        self._assert_factual_chronicle_fallback_is_legal(fixture, result)

    def test_budget_exhaustion_uses_the_same_registered_fallback_contract(
        self,
    ) -> None:
        fixture = self.fixtures["heroic_defense"]
        result = generate_fixture(fixture, pattern_pack=self.pack, node_budget=1)
        self.assertEqual("node_budget_exhausted", result["termination"])
        self.assertEqual(1, result["nodes_expanded"])
        self._assert_factual_chronicle_fallback_is_legal(fixture, result)

    def test_fixed_node_budgets_always_terminate_within_budget(self) -> None:
        for fixture_id, fixture in self.fixtures.items():
            for budget in (1, 2, 4):
                with self.subTest(fixture=fixture_id, budget=budget):
                    result = generate_fixture(
                        fixture, pattern_pack=self.pack, node_budget=budget
                    )
                    self.assertLessEqual(result["nodes_expanded"], budget)
                    self.assertLessEqual(result["search"]["nodes_expanded"], budget)
                    self.assertEqual(budget, result["node_budget"])
                    self.assertIn(
                        result["termination"], {"complete", "node_budget_exhausted"}
                    )

    def test_dead_actor_future_backfill_is_rejected(self) -> None:
        result = self.results["dead_actor_backfill_rejected"]
        proposal = result["proposal"]
        self.assertEqual("rejected", proposal["status"])
        self.assertIn("actor.scout.iren", proposal["actor_ids"])
        self.assertIn(
            "dead_actor_backfill_rejected", proposal["rejection_codes"]
        )
        self.assertTrue(
            any(
                item.get("code", item.get("rejection_code"))
                == "dead_actor_backfill_rejected"
                for item in result["rejections"]
            )
        )


if __name__ == "__main__":
    unittest.main()
