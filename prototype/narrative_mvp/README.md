# Echo Reforged narrative MVP

This directory is a Python-standard-library reference slice for deterministic,
non-AI runtime story generation. It is a design and verification prototype, not
a claim of Godot production integration.

## What the engine guarantees

- The EventJournal is input-only. `generate()` hashes it before and after
  planning and fails if its canonical bytes change.
- The FactGraph is rebuilt solely from journal events. There is exactly one
  source Fact per EventRecord in this slice.
- Authoritative causal links come only from an event's `cause_event_ids` or a
  versioned registered derived rule. Time adjacency never creates a causal edge.
- A causal claim is canonical only when that link exists and both endpoint
  Facts are canonical. An uncertain endpoint cannot be promoted by the link.
- Missing causal evidence may be rendered only from an EventRecord
  `audience_beliefs` entry whose ordered `about_event_ids` covers the cause then
  effect with `relation: "causes"`. The rebuilt AudienceBelief supplies the
  claim's `belief_ids`; the claim has no `causal_link_ids`. Without that lineage,
  the pattern is illegal and the engine falls back safely.
- Backfill output is a non-canonical, `future_only` proposal awaiting world
  simulation validation. It is never inserted into the journal.
- A proposal cannot resurrect, move, or complete an action for a recorded-dead
  actor. The engine returns `dead_actor_backfill_rejected` with death-Fact
  provenance instead.
- If no pattern has a legal binding, the result is a `factual_chronicle`. An
  unresolved migration remains an `unfinished_story`; neither fallback invents
  a past fact.
- `factual_chronicle@1.0.0` is declared in the pack's top-level
  `fallback_patterns` array with trigger `no_legal_pattern`. Fallback entries
  are reference-valid but are never considered by normal pattern search.
- Search has a positive fixed node budget and always reports visited nodes and
  `complete` or `node_budget_exhausted` termination.
- Selection uses SHA-256 indexing. It does not use global random state, the
  clock, network access, a model, `hash()`, or third-party packages.

## Public API

Set `PYTHONPATH=prototype/narrative_mvp` when importing directly from the repo.

```python
from narrative_mvp import (
    build_fact_graph,
    canonical_json_bytes,
    generate,
    load_default_pattern_pack,
    validate_instance,
    validate_pattern_pack,
)

pack = load_default_pattern_pack()
result = generate(event_journal, pack, seed=1101, node_budget=64)
```

`generate()` returns one canonical-JSON-serializable object. Machine-facing
fields are available both at the result boundary and within `artifact` where
appropriate:

- `pattern_ref` and `template_ref`, both versioned;
- `fact_bindings` and per-claim `modality`, `fact_ids`, `belief_ids`, and causal
  provenance;
- `media` (`ballad`, `stele`, or `gossip`) and `seed_trace`;
- `ruleset_hash`, `event_log_hash`, and `journal_hash_after`;
- reconstructed `fact_graph`, optional `proposal`, and `rejections`;
- `search`, including `nodes_expanded`, `visited_nodes`, `node_budget`, and
  `termination`.

`validate_instance(value, schema_name)` implements the focused Draft 2020-12
subset used by the bundled schemas and raises `SchemaValidationError` on a
violation. `validate_pattern_pack(pack)` adds semantic reference, version,
event-type, role, causal-rule, medium, and template-slot checks. Non-throwing
diagnostics are available through `collect_validation_errors()` and
`collect_pattern_pack_errors()`. `validate_generation_result()` additionally
checks that rumor/disputed claims cite rebuilt beliefs covering their facts and
causal direction, while canonical/unknown claims carry no belief IDs.
PatternPack event types may be a strict subset of the EventRecord event-type
enum, but any undeclared EventRecord type is rejected with
`pack_event_type_not_in_event_record`.

TypedDict views of EventRecord, EventAudienceBelief, Fact, CausalLink,
AudienceBelief, StoryPattern, BackfillProposal, StoryClaim, StoryArtifact, and
PatternPack live in `narrative_mvp.contracts`.
The JSON Schemas in `schemas/` remain the runtime contract authority.

## Bundled coverage

The `echo_reforged.core@1.0.0` PatternPack declares 15 event types and four
repo-native patterns:

- `heroic_defense@1.0.0`
- `mining_tragedy@1.0.0`
- `unfinished_migration@1.0.0`
- `self_trace_next_cycle@1.0.0`

Its three versioned templates are `echo.ballad`, `echo.stele`, and
`echo.gossip`, each at `1.0.0`. The self-trace pattern requires an authoritative
cycle-one death, a later relic whose payload explicitly references that death,
and a causally linked clue that references both records. The mining pattern
demonstrates mixed certainty: an adjacent mining/surge pair is rumor-only while
explicit surge/collapse/loss edges remain canonical.

An input belief and its rebuilt form use these exact shapes:

```json
{
  "audience_id": "settlement.blue_hollow",
  "about_event_ids": ["mt.e01", "mt.e02"],
  "relation": "causes",
  "modality": "believed",
  "confidence": 0.6
}
```

```json
{
  "belief_id": "belief:<24 hex chars>",
  "audience_id": "settlement.blue_hollow",
  "about_event_ids": ["mt.e01", "mt.e02"],
  "fact_ids": ["fact:mt.e01", "fact:mt.e02"],
  "relation": "causes",
  "modality": "believed",
  "confidence": 0.6,
  "source_event_id": "mt.e02"
}
```

The order is directional: the first referenced Fact is the proposed cause and
the later Fact is its proposed effect. A belief source may reference its own
event but may not reference an unknown event or one at a later cycle/tick.

The fallback contract is deliberately separate from `patterns`:

```json
{
  "id": "factual_chronicle",
  "version": "1.0.0",
  "outcome": "factual_chronicle",
  "trigger": "no_legal_pattern",
  "allowed_media": ["ballad", "stele", "gossip"],
  "template_slots": ["subject", "location", "event_summary"]
}
```

## Verification

From the repository root:

```text
python -m unittest discover -s prototype/narrative_mvp/tests -v
python prototype/narrative_mvp/tools/validate_packs.py --all
python prototype/narrative_mvp/tools/replay_fixtures.py --all --runs 100 --assert-golden
python prototype/narrative_mvp/tools/evaluate.py --all
git diff --check
```

The fixtures and semantic goldens deliberately omit rendered prose from their
review projection. They verify semantic bindings, claim modalities, causal
evidence, hashes, proposal decisions, and bounded-search behavior.

## Deliberate limits

This slice does not write to a world simulation, schedule a quest, authorize a
proposal, infer unstated social meaning, or provide localized final prose. It
uses a small versioned ontology rather than claiming universal story-pattern
coverage. Registered derived causal rules are supported by the engine, but the
bundled ruleset intentionally registers none.
