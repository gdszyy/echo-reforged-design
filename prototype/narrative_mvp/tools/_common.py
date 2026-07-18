"""Shared, cwd-independent helpers for narrative MVP verification tools."""

from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


PROTOTYPE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROTOTYPE_ROOT.parents[1]
FIXTURE_ROOT = PROTOTYPE_ROOT / "fixtures"
GOLDEN_ROOT = PROTOTYPE_ROOT / "golden"
PACK_ROOT = PROTOTYPE_ROOT / "pattern_packs"
SCHEMA_ROOT = PROTOTYPE_ROOT / "schemas"

if str(PROTOTYPE_ROOT) not in sys.path:
    sys.path.insert(0, str(PROTOTYPE_ROOT))

from narrative_mvp import (  # noqa: E402  (path bootstrap is intentional)
    build_fact_graph,
    canonical_json_bytes,
    collect_claim_provenance_errors,
    generate,
    load_default_pattern_pack,
    load_json,
    validate_generation_result,
    validate_instance,
)


FACTUAL_MODALITIES = frozenset({"canonical"})
UNCERTAIN_CAUSAL_MODALITIES = frozenset({"rumor", "disputed"})
EXPECTED_FIXTURE_IDS = (
    "dead_actor_backfill_rejected",
    "heroic_defense",
    "mining_tragedy",
    "self_trace_next_cycle",
    "unfinished_migration",
)


def fixture_paths(names: Sequence[str] | None = None) -> list[Path]:
    """Return a deterministic fixture path list and reject missing names."""

    selected = tuple(names or EXPECTED_FIXTURE_IDS)
    paths = [FIXTURE_ROOT / f"{name}.json" for name in selected]
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError("missing fixture(s): " + ", ".join(missing))
    return paths


def load_fixtures(names: Sequence[str] | None = None) -> list[dict[str, Any]]:
    fixtures: list[dict[str, Any]] = []
    for path in fixture_paths(names):
        fixture = load_json(path)
        if fixture.get("fixture_id") != path.stem:
            raise ValueError(f"fixture_id does not match filename: {path}")
        validate_instance(fixture["event_log"], "event_journal.schema.json")
        fixtures.append(fixture)
    return fixtures


def generate_fixture(
    fixture: Mapping[str, Any],
    *,
    pattern_pack: Mapping[str, Any] | None = None,
    seed: int | str | None = None,
    node_budget: int | None = None,
) -> dict[str, Any]:
    """Generate one result without letting the engine retain fixture objects."""

    event_log = copy.deepcopy(fixture["event_log"])
    result = generate(
        event_log,
        pattern_pack=pattern_pack or load_default_pattern_pack(),
        seed=fixture["seed"] if seed is None else seed,
        node_budget=fixture["node_budget"] if node_budget is None else node_budget,
    )
    validate_generation_result(result)
    validate_instance(result["artifact"], "story_artifact.schema.json")
    return result


def _records(value: Any, key: str) -> list[dict[str, Any]]:
    if not isinstance(value, Mapping):
        return []
    raw = value.get(key, [])
    if isinstance(raw, Mapping):
        raw = list(raw.values())
    if not isinstance(raw, list):
        return []
    return [dict(item) for item in raw if isinstance(item, Mapping)]


def graph_facts(graph: Mapping[str, Any]) -> list[dict[str, Any]]:
    return _records(graph, "facts")


def graph_causal_links(graph: Mapping[str, Any]) -> list[dict[str, Any]]:
    return _records(graph, "causal_links")


def graph_audience_beliefs(graph: Mapping[str, Any]) -> list[dict[str, Any]]:
    return _records(graph, "audience_beliefs")


def fact_by_id(graph: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    return {fact["fact_id"]: fact for fact in graph_facts(graph)}


def belief_by_id(graph: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        belief["belief_id"]: belief for belief in graph_audience_beliefs(graph)
    }


def fact_ids_for_event_ids(
    graph: Mapping[str, Any], event_ids: Iterable[str]
) -> set[str]:
    wanted = set(event_ids)
    return {
        fact["fact_id"]
        for fact in graph_facts(graph)
        if fact.get("event_id") in wanted
    }


def bound_fact_ids(result: Mapping[str, Any]) -> set[str]:
    bindings = result.get("fact_bindings", {})
    if not isinstance(bindings, Mapping):
        return set()
    return {
        fact_id
        for values in bindings.values()
        if isinstance(values, list)
        for fact_id in values
        if isinstance(fact_id, str)
    }


def cited_fact_ids(result: Mapping[str, Any]) -> set[str]:
    return {
        fact_id
        for claim in result.get("claims", [])
        if isinstance(claim, Mapping)
        for fact_id in claim.get("fact_ids", [])
        if isinstance(fact_id, str)
    }


def event_ids_for_fact_ids(
    graph: Mapping[str, Any], fact_ids: Iterable[str]
) -> set[str]:
    index = fact_by_id(graph)
    return {
        index[fact_id]["event_id"]
        for fact_id in fact_ids
        if fact_id in index and "event_id" in index[fact_id]
    }


def causal_claims(result: Mapping[str, Any]) -> list[dict[str, Any]]:
    claims = result.get("claims", [])
    return [
        dict(claim)
        for claim in claims
        if isinstance(claim, Mapping)
        and (
            claim.get("kind") == "causal_attribution"
            or claim.get("relation") == "caused"
            or claim.get("cause_fact_ids")
            or claim.get("effect_fact_ids")
        )
    ]


def causal_claim_event_pair(
    claim: Mapping[str, Any], graph: Mapping[str, Any]
) -> tuple[set[str], set[str]]:
    """Resolve a causal claim to event ids, supporting the public aliases."""

    cause_ids = claim.get("cause_fact_ids", [])
    effect_ids = claim.get("effect_fact_ids", [])
    if not cause_ids or not effect_ids:
        cited = list(claim.get("fact_ids", []))
        if len(cited) >= 2:
            cause_ids = cited[:1]
            effect_ids = cited[1:]
    return (
        event_ids_for_fact_ids(graph, cause_ids),
        event_ids_for_fact_ids(graph, effect_ids),
    )


def claim_projection(claim: Mapping[str, Any]) -> dict[str, Any]:
    """Drop rendered prose while retaining every claim-level semantic field."""

    keys = (
        "claim_id",
        "kind",
        "modality",
        "fact_ids",
        "cause_fact_ids",
        "effect_fact_ids",
        "causal_link_ids",
        "belief_ids",
        "relation",
    )
    return {key: copy.deepcopy(claim[key]) for key in keys if key in claim}


def fact_projection(fact: Mapping[str, Any]) -> dict[str, Any]:
    keys = ("fact_id", "event_id", "predicate", "cycle", "tick", "modality")
    return {key: copy.deepcopy(fact[key]) for key in keys if key in fact}


def causal_link_projection(link: Mapping[str, Any]) -> dict[str, Any]:
    keys = (
        "causal_link_id",
        "cause_event_id",
        "effect_event_id",
        "cause_fact_ids",
        "effect_fact_ids",
        "authority",
        "rule_ref",
    )
    return {key: copy.deepcopy(link[key]) for key in keys if key in link}


def audience_belief_projection(belief: Mapping[str, Any]) -> dict[str, Any]:
    keys = (
        "belief_id",
        "audience_id",
        "about_event_ids",
        "fact_ids",
        "relation",
        "modality",
        "confidence",
        "source_event_id",
    )
    return {key: copy.deepcopy(belief[key]) for key in keys if key in belief}


def rejection_projection(rejection: Mapping[str, Any]) -> dict[str, Any]:
    """Keep structured rejection evidence and omit explanatory prose."""

    keys = (
        "code",
        "rejection_code",
        "proposal_id",
        "actor_id",
        "actor_ids",
        "source_fact_ids",
    )
    return {key: copy.deepcopy(rejection[key]) for key in keys if key in rejection}


def seed_trace_projection(trace: Any) -> Any:
    """Retain reproducibility evidence without copying selected template prose."""

    if not isinstance(trace, Mapping):
        return copy.deepcopy(trace)
    decisions = []
    for decision in trace.get("decisions", []):
        if not isinstance(decision, Mapping):
            continue
        decisions.append(
            {
                key: copy.deepcopy(decision[key])
                for key in (
                    "label",
                    "candidate_count",
                    "selected_index",
                    "digest_prefix",
                )
                if key in decision
            }
        )
    return {
        "algorithm": trace.get("algorithm"),
        "seed": copy.deepcopy(trace.get("seed")),
        "decisions": decisions,
    }


def semantic_projection(
    fixture: Mapping[str, Any], result: Mapping[str, Any]
) -> dict[str, Any]:
    """Return a reviewable, prose-free semantic golden representation."""

    graph = result.get("fact_graph", {})
    proposal = result.get("proposal")
    return {
        "fixture_id": fixture["fixture_id"],
        "outcome": result.get("outcome"),
        "pattern_ref": copy.deepcopy(result.get("pattern_ref")),
        "fact_bindings": copy.deepcopy(result.get("fact_bindings")),
        "claims": [
            claim_projection(claim)
            for claim in result.get("claims", [])
            if isinstance(claim, Mapping)
        ],
        "template_ref": copy.deepcopy(result.get("template_ref")),
        "media": result.get("media"),
        "seed_trace": seed_trace_projection(result.get("seed_trace")),
        "ruleset_hash": result.get("ruleset_hash"),
        "event_log_hash": result.get("event_log_hash"),
        "journal_hash_after": result.get("journal_hash_after"),
        "fact_graph": {
            "facts": [fact_projection(fact) for fact in graph_facts(graph)],
            "causal_links": [
                causal_link_projection(link) for link in graph_causal_links(graph)
            ],
            "audience_beliefs": [
                audience_belief_projection(belief)
                for belief in graph_audience_beliefs(graph)
            ],
        },
        "proposal": copy.deepcopy(proposal),
        "rejections": [
            rejection_projection(item)
            for item in result.get("rejections", [])
            if isinstance(item, Mapping)
        ],
        "search": copy.deepcopy(result.get("search")),
    }


def golden_path(fixture: Mapping[str, Any]) -> Path:
    return GOLDEN_ROOT / f"{fixture['fixture_id']}.semantic.json"


def required_fact_coverage_errors(
    fixture: Mapping[str, Any], result: Mapping[str, Any]
) -> list[str]:
    graph = result["fact_graph"]
    required_events = set(
        fixture.get("expectations", {}).get("required_fact_event_ids", [])
    )
    trace_fact_ids = bound_fact_ids(result) | cited_fact_ids(result)
    proposal = result.get("proposal")
    if isinstance(proposal, Mapping):
        trace_fact_ids.update(proposal.get("source_fact_ids", []))
    for rejection in result.get("rejections", []):
        if isinstance(rejection, Mapping):
            trace_fact_ids.update(rejection.get("source_fact_ids", []))
    available_events = event_ids_for_fact_ids(graph, trace_fact_ids)
    missing = sorted(required_events - available_events)
    if missing:
        return ["required event facts are neither bound nor cited: " + ", ".join(missing)]
    return []


def factual_claim_errors(result: Mapping[str, Any]) -> list[str]:
    valid_fact_ids = set(fact_by_id(result["fact_graph"]))
    errors: list[str] = []
    for claim in result.get("claims", []):
        if not isinstance(claim, Mapping):
            errors.append("claim is not an object")
            continue
        fact_ids = claim.get("fact_ids", [])
        if claim.get("modality") in FACTUAL_MODALITIES and not fact_ids:
            errors.append(f"canonical claim {claim.get('claim_id')} has no fact_ids")
        unknown = sorted(set(fact_ids) - valid_fact_ids)
        if unknown:
            errors.append(
                f"claim {claim.get('claim_id')} cites unknown fact_ids: {unknown}"
            )
    for issue in collect_claim_provenance_errors(result):
        errors.append(
            f"{issue.get('code', 'claim_provenance_error')} at "
            f"{issue.get('path', '$')}"
        )
    return errors


def assert_byte_determinism(
    fixture: Mapping[str, Any], pattern_pack: Mapping[str, Any], runs: int
) -> tuple[dict[str, Any], str]:
    """Generate *runs* consecutive results and require byte identity."""

    if runs < 1:
        raise ValueError("runs must be at least 1")
    baseline_result: dict[str, Any] | None = None
    baseline_bytes: bytes | None = None
    for run_index in range(runs):
        result = generate_fixture(fixture, pattern_pack=pattern_pack)
        payload = canonical_json_bytes(result)
        if baseline_bytes is None:
            baseline_result = result
            baseline_bytes = payload
        elif payload != baseline_bytes:
            raise AssertionError(
                f"{fixture['fixture_id']}: run {run_index + 1} differs byte-for-byte"
            )
    assert baseline_result is not None and baseline_bytes is not None
    import hashlib

    return baseline_result, hashlib.sha256(baseline_bytes).hexdigest()


def rebuild_matches_result(
    fixture: Mapping[str, Any], result: Mapping[str, Any], pattern_pack: Mapping[str, Any]
) -> bool:
    ruleset = pattern_pack.get("ruleset")
    rebuilt = build_fact_graph(copy.deepcopy(fixture["event_log"]), ruleset=ruleset)
    return canonical_json_bytes(rebuilt) == canonical_json_bytes(result["fact_graph"])
