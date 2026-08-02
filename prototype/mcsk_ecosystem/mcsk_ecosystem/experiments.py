"""Executable E01-E15 experiments and deterministic evidence reports."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
import json
from pathlib import Path
import tempfile
from typing import Any, Callable, Iterable, Mapping

from .analysis import compute_metrics, detect_macro_patterns
from .audit import negative_narrative_gate, run_audit
from .canonical import canonical_json_bytes, sha256_bytes, sha256_json
from .engine import EcosystemEngine
from .errors import NarrativeEvidenceError
from .model import default_config
from .narrative import person_story, validate_story_claims, world_story
from .state import StateReducer
from .storage import RunArchive, SaveBundle


EXPERIMENT_VERSION = "mcsk-ecosystem-civilization-v2"


@dataclass
class Check:
    check_id: str
    passed: bool | None
    detail: str
    evidence_event_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        status = "INCONCLUSIVE" if self.passed is None else ("PASS" if self.passed else "FAIL")
        return {
            "check_id": self.check_id,
            "status": status,
            "detail": self.detail,
            "evidence_event_ids": sorted(set(self.evidence_event_ids)),
        }


@dataclass
class Experiment:
    experiment_id: str
    title: str
    hypothesis: str
    variables: dict[str, Any]
    primary: EcosystemEngine
    checks: list[Check]
    variants: dict[str, EcosystemEngine] = field(default_factory=dict)
    extra_evidence: dict[str, Any] = field(default_factory=dict)
    # Compatibility-only local telemetry. Canonical builders intentionally
    # ignore this field so host timing can never enter historical evidence.
    performance: dict[str, Any] = field(default_factory=dict)
    audit_actor_ids: list[str] | None = None
    audit_macro: bool = True
    audit_narrative: bool = True


def _check(
    check_id: str,
    passed: bool | None,
    detail: str,
    evidence: Iterable[str] = (),
) -> Check:
    return Check(check_id, None if passed is None else bool(passed), detail, list(evidence))


def _aggregate_verdict(statuses: Iterable[str]) -> str:
    values = list(statuses)
    if not values:
        return "INCONCLUSIVE"
    if any(value not in {"PASS", "FAIL", "INCONCLUSIVE"} for value in values):
        return "FAIL"
    if any(value == "FAIL" for value in values):
        return "FAIL"
    if any(value == "INCONCLUSIVE" for value in values):
        return "INCONCLUSIVE"
    return "PASS"


def _count(engine: EcosystemEngine, kind: str) -> int:
    return sum(event["kind"] == kind for event in engine.journal.events)


def _events(engine: EcosystemEngine, kind: str) -> list[dict[str, Any]]:
    return [event for event in engine.journal.events if event["kind"] == kind]


def _event_summary(event: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "event_id": event["event_id"],
        "tick": event["tick"],
        "kind": event["kind"],
        "actor_id": event["actor_id"],
        "scope": event["scope"],
        "parent_event_ids": list(event["parent_event_ids"]),
    }


def _important_timeline(engine: EcosystemEngine, *, limit: int = 30) -> list[dict[str, Any]]:
    important = {
        "resource_transferred",
        "actor_moved",
        "actor_born",
        "actor_grew",
        "actor_died",
        "signal_emitted",
        "signal_arrived",
        "belief_updated",
        "source_memory_recorded",
        "current_q_received",
        "candidates_generated",
        "action_settled",
    }
    candidates = [event for event in engine.journal.events if event["kind"] in important]
    if len(candidates) <= limit:
        chosen = candidates
    else:
        head_count = max(1, limit // 3)
        chosen = [*candidates[:head_count], *candidates[-(limit - head_count) :]]
    return [_event_summary(event) for event in chosen]


def _person_cases(engine: EcosystemEngine, actor_ids: Iterable[str] | None = None) -> dict[str, Any]:
    ids = list(actor_ids or sorted(engine.state["actors"])[:2])
    return {
        actor_id: person_story(engine.journal, actor_id, max_claims=12)
        for actor_id in ids
        if actor_id in engine.state["actors"]
    }


def _json_block(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)


def _report(
    experiment: Experiment,
    *,
    verdict: str,
    checks: list[dict[str, Any]],
    audit: Mapping[str, Any],
    metrics: Mapping[str, Any],
    story: Mapping[str, Any],
    cases: Mapping[str, Any],
    timeline: list[dict[str, Any]],
) -> str:
    failures = [item for item in checks if item["status"] == "FAIL"]
    inconclusive = [item for item in checks if item["status"] == "INCONCLUSIVE"]
    population = metrics["population"]
    flows = metrics["resources"]["flows"]["classified"]
    quantitative = {
        "tick": experiment.primary.current_tick,
        "event_count": len(experiment.primary.journal),
        "population": population,
        "resource_flow_event_counts": {name: flows[name]["event_count"] for name in sorted(flows)},
        "movement_count": metrics["movement"]["count"],
        "coordination": {
            key: value
            for key, value in metrics["coordination_response"].items()
            if key != "evidence_event_ids"
        },
        # Wall-clock telemetry is intentionally non-canonical.  Reports are
        # archived historical evidence, so their performance slot must remain
        # deterministic even if a caller collected local timing information.
        "performance": {},
    }
    case_text = "\n\n".join(
        f"### {actor_id}\n\n{case['text'] or '(no eligible settled experience in this window)'}"
        for actor_id, case in cases.items()
    )
    timeline_rows = "\n".join(
        f"- tick {item['tick']}: `{item['kind']}` / `{item['event_id']}` / actor `{item['actor_id']}`"
        for item in timeline
    ) or "- No selected key event."
    check_rows = "\n".join(
        f"- **{item['status']}** `{item['check_id']}` — {item['detail']}"
        for item in checks
    )
    failure_text = "\n".join(
        f"- `{item['check_id']}`: {item['detail']}" for item in failures
    ) or "- None."
    if verdict == "PASS":
        conclusion = "All declared checks and the independent invariant audit passed."
    elif verdict == "INCONCLUSIVE":
        conclusion = "No declared check failed, but at least one expected mechanism lacked enough evidence; this experiment reaches no positive verdict."
    else:
        conclusion = "At least one declared check or independent invariant failed; this experiment does not support its hypothesis."
    return f"""# {experiment.experiment_id} — {experiment.title}

Verdict: **{verdict}**

## Experiment purpose

{experiment.hypothesis}

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{_json_block(experiment.variables)}
```

## Run range

- Primary seed: `{experiment.primary.config['seed']}`
- Tick range: `0..{experiment.primary.current_tick}`
- Event count: `{len(experiment.primary.journal)}`
- Journal digest: `{experiment.primary.journal.digest()}`

## Key timeline

{timeline_rows}

## Person cases

{case_text or 'No person case was selected.'}

## Whole-world story

{story['text'] or '(no eligible settled world fact in this window)'}

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{_json_block(quantitative)}
```

## Invariant checks

{check_rows}

Independent audit verdict: **{audit['verdict']}**.

## Failures and anomalies

{failure_text}

## Inconclusive checks

{chr(10).join(f"- `{item['check_id']}`: {item['detail']}" for item in inconclusive) or '- None.'}

## Conclusion

{conclusion}

## Evidence boundary

The report establishes only facts, subject observations, explicit memory/Q joins, settled effects and repeated structures present in the archived ledger. It does not infer hidden motives, norms, institutions, relationship values or unrecorded population-wide causes. Event IDs are drill-down keys for the observer UI and `evidence.json`; the compressed raw ledger remains authoritative.

## Next step

Keep this experiment in the one-command regression and treat any future digest, invariant, privacy or grounding deviation as a failing result requiring a new evidence-backed run.
"""


def _canonical_metric_document(
    experiment: Experiment,
    *,
    verdict: str,
    checks: list[dict[str, Any]],
    observations: Mapping[str, Any],
) -> dict[str, Any]:
    """Build archived metrics without committing host-dependent telemetry."""

    return {
        "schema_version": "mcsk-ecosystem-experiment-metrics-v1",
        "experiment_id": experiment.experiment_id,
        "verdict": verdict,
        "checks": deepcopy(checks),
        "observations": deepcopy(dict(observations)),
        "performance": {},
    }


def _variant_bundle(
    experiment: Experiment,
    name: str,
    engine: EcosystemEngine,
    audit: Mapping[str, Any],
    parent_verdict: str,
) -> SaveBundle:
    metrics = deepcopy(audit["metrics"])
    story = world_story(engine.journal, max_claims=12)
    timeline = _important_timeline(engine, limit=16)
    evidence = {
        "schema_version": "mcsk-ecosystem-variant-evidence-v1",
        "experiment_id": experiment.experiment_id,
        "variant": name,
        "journal_digest": engine.journal.digest(),
        "state_hash": engine.reducer.snapshot_hash(),
        "world_story": story,
        "key_timeline": timeline,
        "independent_audit": {
            "verdict": audit["verdict"],
            "checks": deepcopy(audit["checks"]),
            "anomalies": deepcopy(audit["anomalies"]),
        },
    }
    timeline_rows = "\n".join(
        f"- tick {item['tick']}: `{item['kind']}` / `{item['event_id']}` / actor `{item['actor_id']}`"
        for item in timeline
    ) or "- No selected key event."
    variant_report = f"""# {experiment.experiment_id} control variant — {name}

Parent experiment verdict: **{parent_verdict}**

This archive is the independently replayable matched-control or counterfactual input named `{name}`. It does not receive a standalone positive verdict; the parent report compares it with the primary run.

## Control identity

- Parent experiment: `{experiment.experiment_id}`
- Variant: `{name}`
- Fixed seed: `{engine.config['seed']}`
- Tick range: `0..{engine.current_tick}`
- Event count: `{len(engine.journal)}`
- Journal digest: `{engine.journal.digest()}`
- Final state hash: `{engine.reducer.snapshot_hash()}`
- Independent audit: **{audit['verdict']}**

## Declared variables

```json
{_json_block({**deepcopy(experiment.variables), 'variant': name})}
```

## Key timeline

{timeline_rows}

## Whole-world story

{story['text'] or '(no eligible settled world fact in this window)'}

## Independently recomputed metrics

```json
{_json_block(metrics)}
```

## Evidence boundary

The ledger, snapshots, checkpoint, metrics and evidence in this directory belong to this variant itself. Parent checks and their PASS/FAIL/INCONCLUSIVE verdict remain in `../../report.md` and `../../evidence.json`; they are not copied from the primary run into this control report.
"""
    return SaveBundle.from_runtime(
        experiment_id=f"{experiment.experiment_id}:{name}",
        version=EXPERIMENT_VERSION,
        hypothesis=experiment.hypothesis,
        variables={**deepcopy(experiment.variables), "variant": name},
        config=engine.config,
        journal=engine.journal,
        reducer=engine.reducer,
        snapshots=engine.snapshots,
        metrics=metrics,
        anomalies=audit["anomalies"],
        evidence=evidence,
        report=variant_report,
        metadata={
            "parent_experiment_id": experiment.experiment_id,
            "parent_verdict": parent_verdict,
            "independent_audit_verdict": audit["verdict"],
            "variant": name,
        },
    )


def _variant_audit(experiment: Experiment, engine: EcosystemEngine) -> dict[str, Any]:
    actor_ids = experiment.audit_actor_ids
    if actor_ids is None:
        actor_ids = sorted(engine.state["actors"])[:3]
    else:
        actor_ids = [actor_id for actor_id in actor_ids if actor_id in engine.state["actors"]]
    return run_audit(
        engine.journal,
        engine.reducer,
        cycle_ticks=engine.config["cycle_ticks"],
        story_claim_limit=20,
        narrative_actor_ids=actor_ids,
        check_macro=experiment.audit_macro,
        check_narrative=experiment.audit_narrative,
    )


def finalize_experiment(experiment: Experiment, output_root: Path) -> dict[str, Any]:
    audit_ids = experiment.audit_actor_ids
    if audit_ids is None:
        audit_ids = sorted(experiment.primary.state["actors"])[:3]
    audit = run_audit(
        experiment.primary.journal,
        experiment.primary.reducer,
        cycle_ticks=experiment.primary.config["cycle_ticks"],
        story_claim_limit=20,
        narrative_actor_ids=audit_ids,
        check_macro=experiment.audit_macro,
        check_narrative=experiment.audit_narrative,
    )
    custom_checks = [item.to_dict() for item in experiment.checks]
    custom_checks.append(
        {
            "check_id": "independent-full-audit",
            "status": audit["verdict"],
            "detail": "configured independent event, state, privacy, causality and conservation audit",
            "evidence_event_ids": [],
        }
    )
    variant_audits = {
        name: _variant_audit(experiment, engine)
        for name, engine in sorted(experiment.variants.items())
    }
    custom_checks.extend(
        {
            "check_id": f"variant-{name}-independent-full-audit",
            "status": variant_audit["verdict"],
            "detail": "matched-control archive passed its own independent event, state, privacy, causality and conservation audit",
            "evidence_event_ids": [],
        }
        for name, variant_audit in variant_audits.items()
    )
    verdict = _aggregate_verdict(item["status"] for item in custom_checks)
    metrics = audit["metrics"]
    story = world_story(experiment.primary.journal, max_claims=20)
    cases = _person_cases(experiment.primary, audit_ids[:2])
    timeline = _important_timeline(experiment.primary)
    report = _report(
        experiment,
        verdict=verdict,
        checks=custom_checks,
        audit=audit,
        metrics=metrics,
        story=story,
        cases=cases,
        timeline=timeline,
    )

    root = output_root / experiment.experiment_id
    variant_index: dict[str, Any] = {}
    for name, engine in sorted(experiment.variants.items()):
        variant_path = root / "variants" / name
        manifest = RunArchive(variant_path).write(
            _variant_bundle(experiment, name, engine, variant_audits[name], verdict),
            overwrite=True,
        )
        RunArchive(variant_path).verify()
        variant_index[name] = {
            "path": f"variants/{name}",
            "manifest_hash": manifest["manifest_hash"],
            "journal_digest": engine.journal.digest(),
            "state_hash": engine.reducer.snapshot_hash(),
            "tick": engine.current_tick,
            "event_count": len(engine.journal),
        }

    evidence = {
        "schema_version": "mcsk-ecosystem-experiment-evidence-v1",
        "experiment_id": experiment.experiment_id,
        "verdict": verdict,
        "checks": custom_checks,
        "audit_checks": audit["checks"],
        "audit_anomalies": audit["anomalies"],
        "key_timeline": timeline,
        "person_cases": cases,
        "world_story": story,
        "macro_patterns": audit["macro_patterns"],
        "variants": variant_index,
        "extra": deepcopy(experiment.extra_evidence),
    }
    metric_document = _canonical_metric_document(
        experiment,
        verdict=verdict,
        checks=custom_checks,
        observations=metrics,
    )
    anomalies = [
        {"code": "EXPERIMENT_CHECK_FAILED", "check_id": item["check_id"], "detail": item["detail"]}
        for item in custom_checks
        if item["status"] == "FAIL"
    ] + [
        {"code": "EXPERIMENT_CHECK_INCONCLUSIVE", "check_id": item["check_id"], "detail": item["detail"]}
        for item in custom_checks
        if item["status"] == "INCONCLUSIVE"
    ] + list(audit["anomalies"])
    bundle = SaveBundle.from_runtime(
        experiment_id=experiment.experiment_id,
        version=EXPERIMENT_VERSION,
        hypothesis=experiment.hypothesis,
        variables=experiment.variables,
        config=experiment.primary.config,
        journal=experiment.primary.journal,
        reducer=experiment.primary.reducer,
        snapshots=experiment.primary.snapshots,
        metrics=metric_document,
        anomalies=anomalies,
        evidence=evidence,
        report=report,
        metadata={
            "verdict": verdict,
            "title": experiment.title,
            "variant_index": variant_index,
            "audit_actor_ids": audit_ids,
        },
    )
    manifest = RunArchive(root).write(bundle, overwrite=True)
    verified = RunArchive(root).verify()
    return {
        "experiment_id": experiment.experiment_id,
        "title": experiment.title,
        "verdict": verdict,
        "path": experiment.experiment_id,
        "manifest_hash": manifest["manifest_hash"],
        "verified_manifest_hash": verified["manifest_hash"],
        "journal_digest": experiment.primary.journal.digest(),
        "tick": experiment.primary.current_tick,
        "event_count": len(experiment.primary.journal),
        "failed_checks": [item["check_id"] for item in custom_checks if item["status"] == "FAIL"],
        "inconclusive_checks": [item["check_id"] for item in custom_checks if item["status"] == "INCONCLUSIVE"],
        "variants": variant_index,
    }


def experiment_e01() -> Experiment:
    config = default_config()
    left = EcosystemEngine.create(config)
    right = EcosystemEngine.create(config)
    left.advance(300, snapshot_interval=50)
    right.advance(300, snapshot_interval=50)
    replayed = EcosystemEngine.from_events(config, left.journal.export())
    left_story = world_story(left.journal, max_claims=30)
    right_story = world_story(right.journal, max_claims=30)
    left_metrics = compute_metrics(left.journal, left.state)
    right_metrics = compute_metrics(right.journal, right.state)
    checks = [
        _check("same-seed-ledger-bytes", left.journal.canonical_bytes() == right.journal.canonical_bytes(), "canonical JSONL bytes are identical"),
        _check("same-seed-snapshots", left.snapshots == right.snapshots, "snapshot records are byte-semantically identical"),
        _check("same-seed-state", left.reducer.snapshot_hash() == right.reducer.snapshot_hash(), "final state hashes are identical"),
        _check("same-seed-story", left_story == right_story, "grounded story artifact is identical"),
        _check("same-seed-metrics", canonical_json_bytes(left_metrics) == canonical_json_bytes(right_metrics), "independent metrics are identical"),
        _check("origin-replay-state", replayed.reducer.snapshot_hash() == left.reducer.snapshot_hash(), "origin replay reconstructs final state"),
    ]
    return Experiment(
        "E01",
        "Determinism and same-seed replay",
        "A fixed seed, configuration and initial state produce identical event bytes, snapshots, stories, metrics and replayed state.",
        {"seed": config["seed"], "ticks": 300, "snapshot_interval": 50, "control": "independent identical run"},
        left,
        checks,
        variants={"same-seed-repeat": right},
        extra_evidence={
            "repeat_digest": right.journal.digest(),
            "replayed_state_hash": replayed.reducer.snapshot_hash(),
            "story_hash": left_story["story_hash"],
        },
    )


def experiment_e02() -> Experiment:
    engine = EcosystemEngine.create(default_config(actor_count=6))
    engine.advance(1)
    wrong = engine.record_epistemic_observation(
        actor_id="p000",
        observed_event_id=engine.root_event_id,
        projection={"visible_patch": "partial-shelf", "marker_presence_detected": False},
        belief_key="marker-present-in-own-reach",
        belief_value=False,
        certainty_u64=4,
    )
    transfer = engine.settle_environment_transfer(
        source_account_id="store:settlement",
        destination_account_id="acct:p000",
        resource="marker",
        amount=1,
        condition="E02-marker-placed-in-observer-reach",
    )
    corrected = engine.record_epistemic_observation(
        actor_id="p000",
        observed_event_id=transfer["fact_event_id"],
        projection={"own_marker_count": 1, "marker_presence_detected": True},
        belief_key="marker-present-in-own-reach",
        belief_value=True,
        certainty_u64=10,
    )
    private = engine.state["private"]["p000"]
    checks = [
        _check("false-belief-recorded", engine.journal.get(wrong["belief_event_id"])["payload"]["value"] is False, "limited observation produced an explicitly uncertain false belief", [wrong["belief_event_id"]]),
        _check("correction-cites-world-fact", transfer["fact_event_id"] in engine.journal.get(corrected["observation_event_id"])["payload"]["observed_event_ids"], "correction observes the settled marker transfer", [transfer["fact_event_id"], corrected["observation_event_id"]]),
        _check("belief-revision-lineage", corrected["revised_belief_event_id"] == wrong["belief_event_id"], "corrected belief directly revises the earlier belief", [wrong["belief_event_id"], corrected["belief_event_id"]]),
        _check("current-belief-corrected", private["beliefs"]["marker-present-in-own-reach"]["value"] is True, "subject state contains the corrected belief"),
        _check("beliefs-do-not-write-world", engine.state["accounts"]["acct:p000"]["balances"]["marker"] == 1, "only the settled physical transfer changed marker inventory", [transfer["settlement_event_id"], transfer["fact_event_id"]]),
    ]
    return Experiment(
        "E02",
        "World fact, local observation, false belief and correction",
        "A subject can hold an evidence-bounded but wrong local belief, then revise it only after a later settled observation, without either belief writing world state.",
        {"observer": "p000", "belief_key": "marker-present-in-own-reach", "controlled_physical_stimulus": "one marker"},
        engine,
        checks,
        extra_evidence={"wrong_chain": wrong, "physical_transfer": transfer, "correction_chain": corrected},
        audit_actor_ids=["p000"],
    )


def _e03_engine(identity_visible: bool) -> EcosystemEngine:
    config = default_config(actor_count=6)
    config["source_identity_visible"] = identity_visible
    config["rules"].update(
        {
            "maturity_age_ticks": 10,
            "maximum_age_ticks": 1000,
            "consume_interval_ticks": 10,
            "birth_interval_ticks": 1000,
            "birth_population_ceiling": 6,
        }
    )
    config["initial_stocks"].update(
        {
            "dependent_actor_food": 0,
            "field_food": 0,
            "outpost_environment_food": 0,
            "settlement_store_food": 5,
            "outpost_store_food": 0,
        }
    )
    engine = EcosystemEngine.create(config)
    engine.advance(7)
    engine.settle_environment_transfer(
        source_account_id="store:settlement",
        destination_account_id="acct:p000",
        resource="food",
        amount=3,
        condition="E03-recipient-affordance",
    )
    remaining_store = engine.state["accounts"]["store:settlement"]["balances"]["food"]
    engine.settle_environment_transfer(
        source_account_id="store:settlement",
        destination_account_id="sink:loss",
        resource="food",
        amount=remaining_store,
        condition="E03-remove-shared-stock",
    )
    source_food = engine.state["accounts"]["acct:p005"]["balances"]["food"]
    engine.settle_environment_transfer(
        source_account_id="acct:p005",
        destination_account_id="sink:loss",
        resource="food",
        amount=source_food,
        condition="E03-source-shortage-stimulus",
    )
    engine.advance(6)
    return engine


def experiment_e03() -> Experiment:
    identified = _e03_engine(True)
    unknown = _e03_engine(False)
    identified_candidates = next(
        event for event in identified.journal.events
        if event["kind"] == "candidates_generated" and event["actor_id"] == "p000" and event["tick"] == 13
    )
    unknown_candidates = next(
        event for event in unknown.journal.events
        if event["kind"] == "candidates_generated" and event["actor_id"] == "p000" and event["tick"] == 13
    )
    identified_signatures = {item["signature"] for item in identified_candidates["payload"]["candidates"]}
    unknown_signatures = {item["signature"] for item in unknown_candidates["payload"]["candidates"]}
    identified_attempt = next(event for event in identified.journal.events if event["kind"] == "action_attempted" and event["actor_id"] == "p000" and event["tick"] == 13)
    unknown_attempt = next(event for event in unknown.journal.events if event["kind"] == "action_attempted" and event["actor_id"] == "p000" and event["tick"] == 13)
    identified_q = next(event for event in identified.journal.events if event["kind"] == "current_q_received" and event["actor_id"] == "p000" and event["tick"] == 13)
    unknown_q = next(event for event in unknown.journal.events if event["kind"] == "current_q_received" and event["actor_id"] == "p000" and event["tick"] == 13)
    checks = [
        _check("physical-current-q-held-constant", identified_q["payload"]["signal_id"] == unknown_q["payload"]["signal_id"] and identified_q["payload"]["trace"]["semantic_payload_sha256"] == unknown_q["payload"]["trace"]["semantic_payload_sha256"], "both variants receive the same physical signal and semantic commitment", [identified_q["event_id"]]),
        _check("identified-memory-formed", len(identified.state["private"]["p000"]["m_memory_events"]) == 1, "visible source identity forms one source-memory event"),
        _check("unknown-memory-not-formed", unknown.state["private"]["p000"]["m_memory_events"] == [], "masked identity forms no hidden source memory"),
        _check("candidate-semantic-delta", "transfer-food-for-current-q-actor" in identified_signatures and "transfer-food-for-current-q-actor" not in unknown_signatures, "only identified source memory contributes the matching candidate", [identified_candidates["event_id"], unknown_candidates["event_id"]]),
        _check("action-delta-after-selection", identified_attempt["payload"]["candidate_signature"] == "transfer-food-for-current-q-actor" and unknown_attempt["payload"]["candidate_signature"] != "transfer-food-for-current-q-actor", "selection and settled action differ only after the evidence-bounded candidate delta", [identified_attempt["event_id"], unknown_attempt["event_id"]]),
        _check("activated-memory-parent", bool(identified_candidates["payload"]["activated_memory_event_ids"]), "the contributing memory is an explicit private parent of candidate generation", identified_candidates["payload"]["activated_memory_event_ids"] + [identified_candidates["event_id"]]),
    ]
    return Experiment(
        "E03",
        "Source memory with identified versus unknown source",
        "With the same physical current request and affordance, source memory contributes only when prior source identity was actually visible; masked identity must not create or recover hidden provenance.",
        {"treatment": "source_identity_visible=true", "control": "source_identity_visible=false", "decision_actor": "p000", "current_q_tick": 13},
        identified,
        checks,
        variants={"identity-unknown": unknown},
        extra_evidence={
            "identified_candidate_signatures": sorted(identified_signatures),
            "unknown_candidate_signatures": sorted(unknown_signatures),
            "identified_candidate_event_id": identified_candidates["event_id"],
            "unknown_candidate_event_id": unknown_candidates["event_id"],
        },
        audit_actor_ids=["p000"],
    )


def _resource_config(*, scarce: bool) -> dict[str, Any]:
    config = default_config(actor_count=20)
    config["rules"].update(
        {
            "consume_interval_ticks": 10,
            "environment_loss_interval_ticks": 7,
            "stress_death_threshold": 6,
            "birth_interval_ticks": 1000,
            "birth_population_ceiling": 20,
            "maturity_age_ticks": 20,
            "maximum_age_ticks": 50000,
        }
    )
    if scarce:
        config["initial_stocks"].update(
            {
                "capable_actor_food": 1,
                "dependent_actor_food": 0,
                "field_food": 40,
                "outpost_environment_food": 15,
                "mine_ore": 30,
                "settlement_store_food": 4,
                "outpost_store_food": 0,
            }
        )
    return config


def experiment_e04() -> Experiment:
    scarce = EcosystemEngine.create(_resource_config(scarce=True))
    abundant = EcosystemEngine.create(_resource_config(scarce=False))
    scarce.advance(300)
    abundant.advance(300)
    metrics = compute_metrics(scarce.journal, scarce.state)
    control_metrics = compute_metrics(abundant.journal, abundant.state)
    flows = metrics["resources"]["flows"]["classified"]
    scarce_signals = _count(scarce, "signal_emitted")
    control_signals = _count(abundant, "signal_emitted")
    scarce_deaths = metrics["population"]["died"]
    control_deaths = control_metrics["population"]["died"]
    checks = [
        _check("production-flow-present", flows["production"]["event_count"] > 0, "environment-to-actor extraction/harvest events are present", flows["production"]["evidence_event_ids"][:5]),
        _check("consumption-flow-present", flows["consumption"]["event_count"] > 0, "actor-to-consumed-sink events are present", flows["consumption"]["evidence_event_ids"][:5]),
        _check("loss-flow-present", flows["loss"]["event_count"] > 0, "environmental degradation moves inventory to the loss sink", flows["loss"]["evidence_event_ids"][:5]),
        _check("shortage-signal-feedback", scarce_signals > control_signals, f"scarce signals {scarce_signals} exceed abundant control {control_signals}"),
        _check("shortage-movement-feedback", metrics["movement"]["count"] > 0, "agents move after local accessible food reaches zero", metrics["movement"]["evidence_event_ids"][:5]),
        _check("shortage-body-feedback", scarce_deaths > control_deaths, f"scarce deaths {scarce_deaths} exceed abundant control {control_deaths}"),
        _check("resource-conserved", metrics["resources"]["initial"]["total_by_resource"] == metrics["resources"]["current"]["total_by_resource"], "production, consumption and loss are relocations across conserved accounts"),
    ]
    return Experiment(
        "E04",
        "Production, consumption, material loss and shortage feedback",
        "Reducing initial accessible food while holding rules and seed fixed increases observable shortage responses, while every production, consumption and loss effect remains a conserved settled transfer.",
        {"ticks": 300, "treatment": "scarce initial stocks", "control": "abundant initial stocks", "held_constant": ["seed", "rules", "actors", "locations"]},
        scarce,
        checks,
        variants={"abundant-control": abundant},
        extra_evidence={"scarce_signal_count": scarce_signals, "control_signal_count": control_signals, "scarce_deaths": scarce_deaths, "control_deaths": control_deaths},
    )


def experiment_e05() -> Experiment:
    config = default_config()
    config["rules"]["maximum_age_ticks"] = 1000
    primary = EcosystemEngine.create(config)
    no_birth_config = deepcopy(config)
    no_birth_config["rules"]["birth_interval_ticks"] = 1000
    control = EcosystemEngine.create(no_birth_config)
    primary.advance(720)
    control.advance(720)
    metrics = compute_metrics(primary.journal, primary.state)
    care = metrics["care"]
    birth_costs = [event for event in primary.journal.events if event["kind"] == "resource_transferred" and event["payload"].get("operation_domain") == "body_formation"]
    checks = [
        _check("birth-present", metrics["population"]["born"] > 0, f"recorded births: {metrics['population']['born']}", metrics["population"]["birth_event_ids"]),
        _check("growth-present", metrics["population"]["grew"] > 0, f"recorded growth transitions: {metrics['population']['grew']}", metrics["population"]["growth_event_ids"]),
        _check("death-present", metrics["population"]["died"] > 0, f"recorded deaths: {metrics['population']['died']}", metrics["population"]["death_event_ids"]),
        _check("care-chain-present", care["transfer_event_count"] > 0, f"settled capable-to-dependent food transfers: {care['transfer_event_count']}", care["evidence_event_ids"][:10]),
        _check("birth-consumes-material", len(birth_costs) == metrics["population"]["born"], "each birth settlement has one body-formation food transfer", [event["event_id"] for event in birth_costs]),
        _check("population-equation", metrics["population"]["initial"] + metrics["population"]["born"] - metrics["population"]["died"] == metrics["population"]["alive"], "initial + births - deaths equals living population"),
        _check("birth-disabled-control", _count(control, "actor_born") == 0, "population-ceiling control records no birth"),
    ]
    return Experiment(
        "E05",
        "Birth, growth, care, death and population closure",
        "A physically bounded population run produces explicit birth, growth, care and death chains; population arithmetic closes and each birth consumes recorded material.",
        {"ticks": 720, "treatment": "birth interval 360 ticks", "control": "birth interval outside the 720-tick run"},
        primary,
        checks,
        variants={"birth-disabled-control": control},
        extra_evidence={"birth_cost_event_ids": [event["event_id"] for event in birth_costs]},
    )


def _coordination_config() -> dict[str, Any]:
    config = default_config(actor_count=20)
    config["rules"].update(
        {
            "consume_interval_ticks": 10,
            "environment_loss_interval_ticks": 7,
            "stress_death_threshold": 8,
            "birth_interval_ticks": 1000,
            "birth_population_ceiling": 20,
            "maturity_age_ticks": 20,
            "maximum_age_ticks": 50000,
        }
    )
    config["initial_stocks"].update(
        {
            "capable_actor_food": 2,
            "dependent_actor_food": 0,
            "field_food": 100,
            "outpost_environment_food": 50,
            "mine_ore": 100,
            "settlement_store_food": 10,
            "outpost_store_food": 0,
        }
    )
    return config


def experiment_e06() -> Experiment:
    engine = EcosystemEngine.create(_coordination_config())
    engine.advance(200)
    metrics = compute_metrics(engine.journal, engine.state)
    enabled = detect_macro_patterns(engine.journal)
    disabled = detect_macro_patterns(engine.journal, enabled=False)
    renamed = detect_macro_patterns(
        engine.journal,
        label_overrides={pattern["pattern_id"]: f"presentation:{pattern['pattern_id']}" for pattern in enabled["patterns"]},
    )
    enabled_structure = [{key: value for key, value in pattern.items() if key != "label"} for pattern in enabled["patterns"]]
    renamed_structure = [{key: value for key, value in pattern.items() if key != "label"} for pattern in renamed["patterns"]]
    coordination = metrics["coordination_response"]
    checks = [
        _check("signal-linked-individual-chains", coordination["signal_linked_chain_count"] > 0, f"complete signal-linked chains: {coordination['signal_linked_chain_count']}", coordination["evidence_event_ids"][:20]),
        _check("multi-actor-response", coordination["responding_actor_count"] >= 2 and coordination["multi_actor_signal_count"] > 0, f"responding actors: {coordination['responding_actor_count']}; multi-actor signals: {coordination['multi_actor_signal_count']}"),
        _check("macro-pattern-detected", enabled["pattern_count"] > 0, f"read-only repeated structures: {enabled['pattern_count']}"),
        _check("detector-off-zero-output", disabled["pattern_count"] == 0 and disabled["patterns"] == [], "disabled detector emits no pattern"),
        _check("detector-does-not-change-input", enabled["input_hash_before"] == enabled["input_hash_after"] == disabled["input_hash_before"] == disabled["input_hash_after"], "enabled and disabled detectors preserve identical input bytes"),
        _check("label-ablation", enabled_structure == renamed_structure and renamed["input_hash_before"] == enabled["input_hash_before"], "renaming presentation labels changes no detected structure or runtime input"),
    ]
    return Experiment(
        "E06",
        "Multi-agent coordination and read-only macro recognition",
        "Repeated multi-actor responses emerge from complete individual signal/decision/settlement chains, while detector enablement and labels have zero effect on the journal.",
        {"ticks": 200, "detector_treatment": "enabled", "controls": ["disabled", "presentation-label-renamed"]},
        engine,
        checks,
        extra_evidence={"enabled_patterns": enabled, "disabled_patterns": disabled, "renamed_patterns": renamed},
    )


def experiment_e07() -> Experiment:
    engine = EcosystemEngine.create()
    engine.advance(120)
    before_digest = engine.journal.digest()
    world = world_story(engine.journal, max_claims=200)
    world_repeat = world_story(engine.journal, max_claims=200)
    actors = sorted(engine.state["actors"])
    person_results = {actor_id: person_story(engine.journal, actor_id, max_claims=30) for actor_id in actors}
    negative = negative_narrative_gate(engine.journal)
    future_rejected = False
    future_claim_id: str | None = None
    future_claim = next((claim for claim in world["sentences"] if claim["tick_range"]["end_tick"] > 30), None)
    if future_claim is not None:
        future_claim_id = future_claim["claim_id"]
        try:
            validate_story_claims(engine.journal, [future_claim], as_of=30)
        except NarrativeEvidenceError:
            future_rejected = True
    by_id = {event["event_id"]: event for event in engine.journal.events}
    foreign_claim = next(
        (
            claim
            for claim in person_results[actors[1]]["sentences"]
            if by_id[claim["event_ids"][0]]["scope"] == "private"
        ),
        None,
    )
    privacy_rejected = False
    if foreign_claim is not None:
        try:
            validate_story_claims(engine.journal, [foreign_claim], viewer_id=actors[0])
        except NarrativeEvidenceError:
            privacy_rejected = True
    all_grounded = True
    for actor_id, story in person_results.items():
        validate_story_claims(engine.journal, story["sentences"], viewer_id=actor_id)
        all_grounded = all_grounded and story["provenance"]["read_only_verified"]
    checks = [
        _check("world-story-grounded", validate_story_claims(engine.journal, world["sentences"]) == world["sentences"], f"grounded world claims: {world['claim_count']}"),
        _check("all-person-stories-private", all_grounded, f"validated subject-scoped stories: {len(person_results)}"),
        _check("invented-text-rejected", negative["status"] == "PASS", negative["message"]),
        _check("future-claim-rejected", future_rejected, "claim after as-of tick is rejected" if future_rejected else "no future rejection was observed"),
        _check("foreign-private-claim-rejected", privacy_rejected, "one actor cannot validate another actor's private sentence"),
        _check("narrative-deterministic", world == world_repeat, "same settled input produces identical story artifact"),
        _check("narrative-read-only", engine.journal.digest() == before_digest, "story generation and rejection gates do not mutate the journal"),
    ]
    return Experiment(
        "E07",
        "Narrative causal lineage and unsupported-story rejection",
        "Every emitted sentence is canonically reconstructed from viewer-visible settled evidence; invented text, future claims and another subject's private claims fail closed.",
        {"ticks": 120, "world_claim_limit": 200, "person_claim_limit": 30, "privacy_subject_count": len(actors)},
        engine,
        checks,
        extra_evidence={"negative_gate": negative, "future_claim_id": future_claim_id, "foreign_claim_id": None if foreign_claim is None else foreign_claim["claim_id"], "person_story_hashes": {actor_id: story["story_hash"] for actor_id, story in person_results.items()}},
        audit_actor_ids=actors,
    )


def experiment_e08() -> Experiment:
    config = default_config()
    continuous = EcosystemEngine.create(config)
    continuous.advance(200, snapshot_interval=100)

    staged = EcosystemEngine.create(config)
    staged.advance(80, snapshot_interval=20)
    with tempfile.TemporaryDirectory(prefix="mcsk-e08-") as temporary:
        archive = RunArchive(Path(temporary) / "checkpoint")
        bundle = SaveBundle.from_runtime(
            experiment_id="E08-checkpoint",
            version=EXPERIMENT_VERSION,
            hypothesis="checkpoint equivalence fixture",
            variables={"split_tick": 80},
            config=config,
            journal=staged.journal,
            reducer=staged.reducer,
            snapshots=staged.snapshots,
            metrics=compute_metrics(staged.journal, staged.state),
            evidence={"split_tick": 80},
            report="# E08 checkpoint fixture\n",
        )
        archive.write(bundle)
        archive.verify()
        slice_result = archive.replay(through_tick=37)
        slice_origin = StateReducer.replay(archive.load_events(through_tick=37))
        loaded = archive.load()
        restored = EcosystemEngine.from_events(config, loaded.events)
    restored.advance(120, snapshot_interval=100)

    fine = EcosystemEngine.create(config)
    fine.advance(200, snapshot_interval=1)
    continuous_story = world_story(continuous.journal, max_claims=30)
    restored_story = world_story(restored.journal, max_claims=30)
    continuous_metrics = compute_metrics(continuous.journal, continuous.state)
    restored_metrics = compute_metrics(restored.journal, restored.state)
    checks = [
        _check("save-restore-ledger-equivalence", continuous.journal.canonical_bytes() == restored.journal.canonical_bytes(), "continuous and checkpoint-restored event bytes are identical"),
        _check("save-restore-state-equivalence", continuous.reducer.snapshot_hash() == restored.reducer.snapshot_hash(), "continuous and restored final state hashes are identical"),
        _check("save-restore-story-equivalence", continuous_story == restored_story, "continuous and restored grounded stories are identical"),
        _check("save-restore-metric-equivalence", canonical_json_bytes(continuous_metrics) == canonical_json_bytes(restored_metrics), "continuous and restored independent metrics are identical"),
        _check("arbitrary-time-slice-equivalence", slice_result.reducer.snapshot_hash() == slice_origin.snapshot_hash() and slice_result.through_tick == 37, "snapshot-assisted tick-37 replay equals origin replay"),
        _check("fine-coarse-behavior-equivalence", fine.journal.canonical_bytes() == continuous.journal.canonical_bytes() and fine.reducer.snapshot_hash() == continuous.reducer.snapshot_hash(), "snapshot interval 1 versus 100 changes only stored snapshot density"),
    ]
    return Experiment(
        "E08",
        "Save/restore, arbitrary time slice and fine/coarse equivalence",
        "Checkpoint restore and snapshot granularity cannot change event bytes, final state, grounded story or independent metrics; an arbitrary past tick reconstructs identically from snapshot and origin.",
        {"total_ticks": 200, "split_tick": 80, "slice_tick": 37, "fine_snapshot_interval": 1, "coarse_snapshot_interval": 100},
        continuous,
        checks,
        variants={"restored-continuation": restored, "fine-snapshots": fine},
        extra_evidence={"slice_state_hash": slice_result.reducer.snapshot_hash(), "slice_snapshot_sequence": slice_result.snapshot_sequence},
    )


def experiment_e09() -> Experiment:
    config = default_config(actor_count=20)
    primary = EcosystemEngine.create(config)
    primary.advance(10_000, snapshot_interval=500)
    repeat = EcosystemEngine.create(config)
    repeat.advance(10_000, snapshot_interval=500)
    story = world_story(primary.journal, max_claims=40)
    repeat_story = world_story(repeat.journal, max_claims=40)
    metrics = compute_metrics(primary.journal, primary.state)
    repeat_metrics = compute_metrics(repeat.journal, repeat.state)
    checks = [
        _check("twenty-actor-ten-thousand-ticks", primary.config["actor_count"] >= 20 and primary.current_tick == 10_000, f"initial actors {primary.config['actor_count']}; final tick {primary.current_tick}"),
        _check("living-ecology-at-final-tick", metrics["population"]["alive"] >= 20, f"living actors at tick 10,000: {metrics['population']['alive']}"),
        _check("long-run-event-ledger", len(primary.journal) > 10_000, f"long-run event count: {len(primary.journal)}"),
        _check("long-run-replay", EcosystemEngine.from_events(config, primary.journal.export()).reducer.snapshot_hash() == primary.reducer.snapshot_hash(), "complete long-run origin replay matches final state"),
        _check("long-run-repeat-ledger", primary.journal.canonical_bytes() == repeat.journal.canonical_bytes(), "independent 10,000-tick repeat has identical event bytes"),
        _check("long-run-repeat-snapshots", primary.snapshots == repeat.snapshots, "independent 10,000-tick repeat has identical key snapshots"),
        _check("long-run-repeat-story", story == repeat_story, "independent 10,000-tick repeat has identical grounded story"),
        _check("long-run-repeat-metrics", canonical_json_bytes(metrics) == canonical_json_bytes(repeat_metrics), "independent 10,000-tick repeat has identical independent metrics"),
        _check("long-run-resource-conservation", metrics["resources"]["initial"]["total_by_resource"] == metrics["resources"]["current"]["total_by_resource"], "all resources remain conserved at tick 10,000"),
        _check("long-run-population-equation", metrics["population"]["initial"] + metrics["population"]["born"] - metrics["population"]["died"] == metrics["population"]["alive"], "population equation holds at tick 10,000"),
    ]
    return Experiment(
        "E09",
        "Long-run and stress test",
        "The local runtime completes and independently reproduces a 20-actor, 10,000-tick ecology while preserving replay, conservation, story and metric invariants.",
        {"actor_count": 20, "ticks": 10000, "snapshot_interval": 500, "control": "independent identical 10,000-tick repeat"},
        primary,
        checks,
        variants={"same-seed-long-repeat": repeat},
        extra_evidence={"repeat_digest": repeat.journal.digest(), "story_hash": story["story_hash"], "repeat_story_hash": repeat_story["story_hash"]},
        audit_actor_ids=sorted(primary.state["actors"])[:3],
        audit_macro=False,
        audit_narrative=False,
    )


EXPERIMENTS: dict[str, Callable[[], Experiment]] = {
    "E01": experiment_e01,
    "E02": experiment_e02,
    "E03": experiment_e03,
    "E04": experiment_e04,
    "E05": experiment_e05,
    "E06": experiment_e06,
    "E07": experiment_e07,
    "E08": experiment_e08,
    "E09": experiment_e09,
}

# Imported only after the shared Experiment/Check contracts and legacy builders
# exist, avoiding a partial-module cycle while keeping one canonical registry.
from .civilization_experiments import CIVILIZATION_EXPERIMENTS

EXPERIMENTS.update(CIVILIZATION_EXPERIMENTS)


def _write_index(output_root: Path, results: list[dict[str, Any]]) -> dict[str, Any]:
    body = {
        "schema_version": "mcsk-ecosystem-experiment-index-v1",
        "version": EXPERIMENT_VERSION,
        "verdict": _aggregate_verdict(item["verdict"] for item in results) if results else "INCONCLUSIVE",
        "experiment_count": len(results),
        "results": results,
    }
    index = {**body, "index_hash": sha256_json(body)}
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "index.json").write_bytes(canonical_json_bytes(index) + b"\n")
    rows = "\n".join(
        f"- [{item['experiment_id']} — {item['title']}]({item['path']}/report.md): **{item['verdict']}**, ticks `{item['tick']}`, events `{item['event_count']}`"
        for item in results
    )
    (output_root / "README.md").write_text(
        f"# MCSK ecosystem experiment index\n\nOverall verdict: **{index['verdict']}**\n\n{rows}\n",
        encoding="utf-8",
        newline="\n",
    )
    return index


def run_experiments(
    output_root: str | Path,
    experiment_ids: Iterable[str] | None = None,
    *,
    progress: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    selected = list(EXPERIMENTS) if experiment_ids is None else [item.upper() for item in experiment_ids]
    unknown = [item for item in selected if item not in EXPERIMENTS]
    if unknown:
        raise ValueError(f"unknown experiment IDs: {unknown}")
    root = Path(output_root)
    results: list[dict[str, Any]] = []
    for experiment_id in selected:
        if progress is not None:
            progress(f"{experiment_id} RUNNING")
        experiment = EXPERIMENTS[experiment_id]()
        result = finalize_experiment(experiment, root)
        results.append(result)
        if progress is not None:
            progress(f"{experiment_id} {result['verdict']}")
    return _write_index(root, results)


__all__ = ["EXPERIMENTS", "EXPERIMENT_VERSION", "finalize_experiment", "run_experiments"]
