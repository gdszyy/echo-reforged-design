#!/usr/bin/env python3
"""Evaluate fixture, pattern, media, citation, causality, and planning coverage."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from typing import Any, Mapping

from _common import (
    FACTUAL_MODALITIES,
    UNCERTAIN_CAUSAL_MODALITIES,
    belief_by_id,
    causal_claim_event_pair,
    causal_claims,
    factual_claim_errors,
    generate_fixture,
    load_default_pattern_pack,
    load_fixtures,
    required_fact_coverage_errors,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", required=True)
    return parser


def _rejection_codes(result: Mapping[str, Any]) -> set[str]:
    proposal = result.get("proposal") or {}
    codes = set(proposal.get("rejection_codes", []))
    for item in result.get("rejections", []):
        if not isinstance(item, Mapping):
            continue
        code = item.get("code", item.get("rejection_code"))
        if isinstance(code, str):
            codes.add(code)
    return codes


def evaluate_all() -> dict[str, Any]:
    pack = load_default_pattern_pack()
    fixtures = load_fixtures()
    errors: list[str] = []
    event_types: set[str] = set()
    cycles: set[int] = set()
    pattern_ids: set[str] = set()
    media: set[str] = set()
    canonical_claims = 0
    cited_canonical_claims = 0
    causal_guard_checks = 0
    causal_guard_violations = 0
    belief_provenance_checks = 0
    belief_provenance_violations = 0
    canonical_causal_claims = 0
    canonical_causal_belief_violations = 0
    beliefless_safe_fallback_checks = 0
    rejected_dead_actor_proposals = 0
    budget_checks = 0
    fixture_reports: list[dict[str, Any]] = []

    for fixture in fixtures:
        for event in fixture["event_log"]["events"]:
            event_types.add(event["event_type"])
            cycles.add(event["cycle"])
        result = generate_fixture(fixture, pattern_pack=pack)
        pattern_ids.add(result["pattern_ref"]["id"])
        media.add(result["media"])
        expected_pattern = fixture["expectations"]["pattern_id"]
        if result["pattern_ref"]["id"] != expected_pattern:
            errors.append(
                f"{fixture['fixture_id']}: expected pattern {expected_pattern}, "
                f"got {result['pattern_ref']['id']}"
            )
        errors.extend(
            f"{fixture['fixture_id']}: {item}"
            for item in required_fact_coverage_errors(fixture, result)
        )
        errors.extend(
            f"{fixture['fixture_id']}: {item}"
            for item in factual_claim_errors(result)
        )
        for claim in result["claims"]:
            if claim.get("modality") in FACTUAL_MODALITIES:
                canonical_claims += 1
                if claim.get("fact_ids"):
                    cited_canonical_claims += 1
            if (
                claim.get("kind") == "causal_attribution"
                and claim.get("modality") == "canonical"
            ):
                canonical_causal_claims += 1
                if claim.get("belief_ids"):
                    canonical_causal_belief_violations += 1

        if fixture["fixture_id"] == "mining_tragedy":
            pair_found = False
            beliefs = belief_by_id(result["fact_graph"])
            for claim in causal_claims(result):
                causes, effects = causal_claim_event_pair(claim, result["fact_graph"])
                if "mt.e01" in causes and "mt.e02" in effects:
                    pair_found = True
                    causal_guard_checks += 1
                    if (
                        claim.get("modality") not in UNCERTAIN_CAUSAL_MODALITIES
                        or claim.get("causal_link_ids")
                    ):
                        causal_guard_violations += 1
                    belief_provenance_checks += 1
                    cause_fact_id = claim.get("cause_fact_ids", [None])[0]
                    effect_fact_id = claim.get("effect_fact_ids", [None])[0]
                    belief_ids = claim.get("belief_ids", [])
                    valid_beliefs = [
                        beliefs[belief_id]
                        for belief_id in belief_ids
                        if belief_id in beliefs
                    ]
                    provenance_valid = (
                        bool(belief_ids)
                        and len(valid_beliefs) == len(belief_ids)
                        and any(
                            belief.get("relation") == "causes"
                            and cause_fact_id in belief.get("fact_ids", [])
                            and effect_fact_id in belief.get("fact_ids", [])
                            and belief["fact_ids"].index(cause_fact_id)
                            < belief["fact_ids"].index(effect_fact_id)
                            for belief in valid_beliefs
                        )
                    )
                    if not provenance_valid:
                        belief_provenance_violations += 1
            if not pair_found:
                errors.append(
                    "mining_tragedy: missing machine-readable mt.e01->mt.e02 causal attribution"
                )
            beliefless = copy.deepcopy(fixture)
            beliefless["event_log"]["events"][1].pop("audience_beliefs", None)
            beliefless_result = generate_fixture(beliefless, pattern_pack=pack)
            if (
                beliefless_result["pattern_ref"]["id"] == "factual_chronicle"
                and not any(
                    claim.get("kind") == "causal_attribution"
                    and claim.get("modality") in UNCERTAIN_CAUSAL_MODALITIES
                    for claim in beliefless_result["claims"]
                )
            ):
                beliefless_safe_fallback_checks += 1
            else:
                errors.append(
                    "mining_tragedy: removing belief did not force safe factual_chronicle fallback"
                )

        if fixture["fixture_id"] == "dead_actor_backfill_rejected":
            proposal = result.get("proposal") or {}
            codes = _rejection_codes(result)
            if (
                proposal.get("status") == "rejected"
                and "dead_actor_backfill_rejected" in codes
            ):
                rejected_dead_actor_proposals += 1
            else:
                errors.append(
                    "dead_actor_backfill_rejected: missing structured rejected proposal"
                )

        bounded = generate_fixture(fixture, pattern_pack=pack, node_budget=1)
        if (
            bounded["nodes_expanded"] <= 1
            and bounded["search"]["nodes_expanded"] <= 1
            and bounded["termination"]
            in {"complete", "node_budget_exhausted"}
        ):
            budget_checks += 1
        else:
            errors.append(f"{fixture['fixture_id']}: node budget was exceeded")

        fixture_reports.append(
            {
                "fixture_id": fixture["fixture_id"],
                "event_count": len(fixture["event_log"]["events"]),
                "pattern_id": result["pattern_ref"]["id"],
                "media": result["media"],
                "outcome": result["outcome"],
                "nodes_expanded": result["nodes_expanded"],
                "node_budget": result["node_budget"],
            }
        )

    if len(fixtures) < 5:
        errors.append(f"fixture coverage below 5: {len(fixtures)}")
    if not 10 <= len(event_types) <= 15:
        errors.append(f"event-type coverage must be 10-15, got {len(event_types)}")
    if len(cycles) < 2:
        errors.append(f"cycle coverage below 2: {sorted(cycles)}")
    if len(pattern_ids) < 4:
        errors.append(f"pattern coverage below 4: {sorted(pattern_ids)}")
    if media != {"ballad", "stele", "gossip"}:
        errors.append(f"media coverage incomplete: {sorted(media)}")
    if canonical_claims == 0 or cited_canonical_claims != canonical_claims:
        errors.append(
            f"canonical fact citation coverage {cited_canonical_claims}/{canonical_claims}"
        )
    if causal_guard_checks < 1 or causal_guard_violations:
        errors.append(
            f"causal guard checks={causal_guard_checks}, violations={causal_guard_violations}"
        )
    if belief_provenance_checks < 1 or belief_provenance_violations:
        errors.append(
            "belief provenance checks="
            f"{belief_provenance_checks}, violations={belief_provenance_violations}"
        )
    if canonical_causal_claims < 1 or canonical_causal_belief_violations:
        errors.append(
            "canonical causal belief checks="
            f"{canonical_causal_claims}, violations={canonical_causal_belief_violations}"
        )
    if beliefless_safe_fallback_checks != 1:
        errors.append(
            f"beliefless safe fallback checks={beliefless_safe_fallback_checks}/1"
        )
    if rejected_dead_actor_proposals < 1:
        errors.append("dead actor proposal rejection coverage below 1")
    if budget_checks != len(fixtures):
        errors.append(f"budget checks {budget_checks}/{len(fixtures)}")

    return {
        "ok": not errors,
        "thresholds": {
            "fixture_count_min": 5,
            "event_type_count_range": [10, 15],
            "cycle_count_min": 2,
            "pattern_count_min": 4,
            "required_media": ["ballad", "gossip", "stele"],
            "canonical_fact_citation_ratio": 1.0,
            "dead_actor_rejection_min": 1,
        },
        "metrics": {
            "fixture_count": len(fixtures),
            "event_count": sum(len(f["event_log"]["events"]) for f in fixtures),
            "event_types": sorted(event_types),
            "event_type_count": len(event_types),
            "cycles": sorted(cycles),
            "cycle_count": len(cycles),
            "patterns": sorted(pattern_ids),
            "pattern_count": len(pattern_ids),
            "media": sorted(media),
            "canonical_claims": canonical_claims,
            "cited_canonical_claims": cited_canonical_claims,
            "canonical_fact_citation_ratio": (
                cited_canonical_claims / canonical_claims if canonical_claims else 0.0
            ),
            "causal_guard_checks": causal_guard_checks,
            "causal_guard_violations": causal_guard_violations,
            "belief_provenance_checks": belief_provenance_checks,
            "belief_provenance_violations": belief_provenance_violations,
            "canonical_causal_claims": canonical_causal_claims,
            "canonical_causal_belief_violations": canonical_causal_belief_violations,
            "beliefless_safe_fallback_checks": beliefless_safe_fallback_checks,
            "dead_actor_proposals_rejected": rejected_dead_actor_proposals,
            "budget_checks_passed": budget_checks,
        },
        "fixtures": fixture_reports,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    build_parser().parse_args(argv)
    try:
        report = evaluate_all()
    except Exception as exc:
        report = {"ok": False, "errors": [str(exc)]}
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
