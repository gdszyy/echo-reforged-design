# E02 — World fact, local observation, false belief and correction

Verdict: **PASS**

## Experiment purpose

A subject can hold an evidence-bounded but wrong local belief, then revise it only after a later settled observation, without either belief writing world state.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "belief_key": "marker-present-in-own-reach",
  "controlled_physical_stimulus": "one marker",
  "observer": "p000"
}
```

## Run range

- Primary seed: `20260721`
- Tick range: `0..1`
- Event count: `22`
- Journal digest: `de13dd34bb73771eeb41d8ca251a41c6b267c63ec68d0671784e7ecf327e3f6c`

## Key timeline

- tick 1: `belief_updated` / `e000000005:e050f0728dbb85b1` / actor `p000`
- tick 1: `candidates_generated` / `e000000006:54b3597a5fbc7bbb` / actor `p000`
- tick 1: `action_settled` / `e000000009:73a09a52da36c109` / actor `p000`
- tick 1: `belief_updated` / `e000000013:c351a00bbce5bad8` / actor `p000`
- tick 1: `resource_transferred` / `e000000017:7199d8ea9375af16` / actor `system:environment`
- tick 1: `belief_updated` / `e000000021:f617e7bc6cd4173a` / actor `p000`

## Person cases

### p000

At tick 1, a decision boundary opened for p000.
第 1 时刻，居民 01在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了0 个未选候选的记录。
第 1 时刻，居民 01实际尝试了“留在原位”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 1 时刻，居民 01对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 1, a decision boundary opened for p000.
第 1 时刻，居民 01通过受控感知记录了 1 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 1 时刻，居民 01根据其观察记录形成了一份私人解释。
At tick 1, p000 updated belief "marker-present-in-own-reach" to false.
At tick 1, a decision boundary opened for p000.
第 1 时刻，居民 01通过受控感知记录了 1 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 1 时刻，居民 01根据其观察记录形成了一份私人解释。
At tick 1, p000 updated belief "marker-present-in-own-reach" to true.

## Whole-world story

At tick 0, the recorded world began with 6 actors across 5 locations.
第 1 时刻，居民 01对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 1, 1 units of marker moved from store:settlement to acct:p000 under controlled_physical_stimulus.

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 0,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 0,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 0
  },
  "event_count": 22,
  "movement_count": 0,
  "performance": {},
  "population": {
    "alive": 6,
    "alive_by_stage": {
      "capable": 4,
      "dependent": 2
    },
    "birth_event_ids": [],
    "born": 0,
    "dead": 0,
    "death_event_ids": [],
    "died": 0,
    "grew": 0,
    "growth_event_ids": [],
    "initial": 6,
    "total_recorded": 6
  },
  "resource_flow_event_counts": {
    "care": 0,
    "consumption": 0,
    "exchange": 0,
    "loss": 0,
    "other": 1,
    "production": 0
  },
  "tick": 1
}
```

## Invariant checks

- **PASS** `false-belief-recorded` — limited observation produced an explicitly uncertain false belief
- **PASS** `correction-cites-world-fact` — correction observes the settled marker transfer
- **PASS** `belief-revision-lineage` — corrected belief directly revises the earlier belief
- **PASS** `current-belief-corrected` — subject state contains the corrected belief
- **PASS** `beliefs-do-not-write-world` — only the settled physical transfer changed marker inventory
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit

Independent audit verdict: **PASS**.

## Failures and anomalies

- None.

## Inconclusive checks

- None.

## Conclusion

All declared checks and the independent invariant audit passed.

## Evidence boundary

The report establishes only facts, subject observations, explicit memory/Q joins, settled effects and repeated structures present in the archived ledger. It does not infer hidden motives, norms, institutions, relationship values or unrecorded population-wide causes. Event IDs are drill-down keys for the observer UI and `evidence.json`; the compressed raw ledger remains authoritative.

## Next step

Keep this experiment in the one-command regression and treat any future digest, invariant, privacy or grounding deviation as a failing result requiring a new evidence-backed run.
