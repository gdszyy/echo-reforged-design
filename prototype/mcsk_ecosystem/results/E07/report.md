# E07 — Narrative causal lineage and unsupported-story rejection

Verdict: **PASS**

## Experiment purpose

Every emitted sentence is canonically reconstructed from viewer-visible settled evidence; invented text, future claims and another subject's private claims fail closed.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "person_claim_limit": 30,
  "privacy_subject_count": 20,
  "ticks": 120,
  "world_claim_limit": 200
}
```

## Run range

- Primary seed: `20260721`
- Tick range: `0..120`
- Event count: `1179`
- Journal digest: `e99ec028eba8202049ecf7eeea6fca2f180b7b171c2b6a125fa5beebb83d9424`

## Key timeline

- tick 1: `belief_updated` / `e000000005:06c1b4be8f2d4e4d` / actor `p000`
- tick 1: `candidates_generated` / `e000000006:9f59ad7ce37c1bba` / actor `p000`
- tick 1: `action_settled` / `e000000009:646f88ba751a8864` / actor `p000`
- tick 2: `belief_updated` / `e000000014:2f5040242061596f` / actor `p001`
- tick 2: `candidates_generated` / `e000000015:e432ea4001cd6690` / actor `p001`
- tick 2: `action_settled` / `e000000018:e202f5747e660e2d` / actor `p001`
- tick 3: `belief_updated` / `e000000023:7fad0a8bb5b71478` / actor `p002`
- tick 3: `candidates_generated` / `e000000024:77e6c7b171a3e8b0` / actor `p002`
- tick 3: `action_settled` / `e000000027:ef7405c8e30fb332` / actor `p002`
- tick 4: `belief_updated` / `e000000032:7fcba516b299b88c` / actor `p003`
- tick 115: `candidates_generated` / `e000001126:750bb3792065bc48` / actor `p014`
- tick 115: `action_settled` / `e000001129:624063eba19752ed` / actor `p014`
- tick 116: `belief_updated` / `e000001134:c989165fce6fdb1d` / actor `p015`
- tick 116: `candidates_generated` / `e000001135:fe40f5c9bfdbd4d1` / actor `p015`
- tick 116: `action_settled` / `e000001138:dd048d1149fa1c54` / actor `p015`
- tick 117: `belief_updated` / `e000001143:e95f3998ef3f8046` / actor `p016`
- tick 117: `candidates_generated` / `e000001144:a8bf066d32e44e51` / actor `p016`
- tick 117: `action_settled` / `e000001147:c6d9c3cae980cdea` / actor `p016`
- tick 117: `resource_transferred` / `e000001148:1c11e4b24a7fface` / actor `p016`
- tick 118: `belief_updated` / `e000001153:5b13ebdf92ce913b` / actor `p017`
- tick 118: `candidates_generated` / `e000001154:b0fbf9c9f844ea7a` / actor `p017`
- tick 118: `action_settled` / `e000001157:f24f587f102a8500` / actor `p017`
- tick 119: `belief_updated` / `e000001162:93328323becf8592` / actor `p018`
- tick 119: `candidates_generated` / `e000001163:84350a02de004005` / actor `p018`
- tick 119: `action_settled` / `e000001166:21b70f33b5c6b96e` / actor `p018`
- tick 119: `resource_transferred` / `e000001167:94c63e5463da1989` / actor `p018`
- tick 120: `belief_updated` / `e000001172:cb6bddecf0f80578` / actor `p019`
- tick 120: `candidates_generated` / `e000001173:64e53f3ce7e5bf98` / actor `p019`
- tick 120: `action_settled` / `e000001176:eca099369c111a91` / actor `p019`
- tick 120: `resource_transferred` / `e000001177:780b22b6607faafb` / actor `p019`

## Person cases

### p000

At tick 1, a decision boundary opened for p000.
第 81 时刻，居民 01在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了0 个未选候选的记录。
第 81 时刻，居民 01实际尝试了“留在原位”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 81 时刻，居民 01对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 101, a decision boundary opened for p000.
第 101 时刻，居民 01通过已记录的感知方式记录了 4 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 101 时刻，居民 01根据其观察记录形成了一份私人解释。
At tick 101, p000 updated belief "situation-at:settlement" to {local_accessible_food=398, own_food=1, signal_present=false}.
第 101 时刻，居民 01为当前情境生成了 1 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 101 时刻，居民 01在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了0 个未选候选的记录。
第 101 时刻，居民 01实际尝试了“留在原位”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 101 时刻，居民 01对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。

### p001

At tick 2, a decision boundary opened for p001.
第 82 时刻，居民 02实际尝试了“留在原位”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 82 时刻，居民 02对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 102, a decision boundary opened for p001.
第 102 时刻，居民 02通过已记录的感知方式记录了 4 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 102 时刻，居民 02根据其观察记录形成了一份私人解释。
At tick 102, p001 updated belief "situation-at:settlement" to {local_accessible_food=398, own_food=1, signal_present=false}.
At tick 102, p001 recorded a source memory linked to perceived source p016.
第 102 时刻，居民 02为当前情境生成了 1 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 102 时刻，居民 02在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了0 个未选候选的记录。
第 102 时刻，居民 02实际尝试了“留在原位”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 102 时刻，居民 02对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。

## Whole-world story

At tick 0, the recorded world began with 20 actors across 5 locations.
At tick 109, 1 units of food moved from store:settlement to acct:p008 under food_relocation.
第 110 时刻，居民 10对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 111 时刻，居民 11对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 111, 1 units of food moved from store:settlement to acct:p010 under food_relocation.
第 112 时刻，居民 12对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 112, 1 units of food moved from store:settlement to acct:p011 under food_relocation.
第 113 时刻，居民 13对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 114 时刻，居民 14对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 114, 1 units of food moved from store:settlement to acct:p013 under food_relocation.
第 115 时刻，居民 15对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 116 时刻，居民 16对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 117 时刻，居民 17对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 117, 1 units of food moved from store:settlement to acct:p016 under food_relocation.
第 118 时刻，居民 18对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 119 时刻，居民 19对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 119, 1 units of food moved from store:settlement to acct:p018 under food_relocation.
第 120 时刻，居民 20对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 120, 1 units of food moved from acct:p019 to sink:consumed under food_consumption.
At tick 120, p019 changed last_consumed_tick from 60 to 120.

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 56,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 6,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 0
  },
  "event_count": 1179,
  "movement_count": 3,
  "performance": {},
  "population": {
    "alive": 20,
    "alive_by_stage": {
      "capable": 17,
      "dependent": 3
    },
    "birth_event_ids": [],
    "born": 0,
    "dead": 0,
    "death_event_ids": [],
    "died": 0,
    "grew": 1,
    "growth_event_ids": [
      "e000000710:ece202571bbf1d31"
    ],
    "initial": 20,
    "total_recorded": 20
  },
  "resource_flow_event_counts": {
    "care": 0,
    "consumption": 21,
    "exchange": 0,
    "loss": 1,
    "other": 20,
    "production": 12
  },
  "tick": 120
}
```

## Invariant checks

- **PASS** `world-story-grounded` — grounded world claims: 200
- **PASS** `all-person-stories-private` — validated subject-scoped stories: 20
- **PASS** `invented-text-rejected` — claim text or provenance does not match its recorded evidence: e000000000:389bf284d84d617b
- **PASS** `future-claim-rejected` — claim after as-of tick is rejected
- **PASS** `foreign-private-claim-rejected` — one actor cannot validate another actor's private sentence
- **PASS** `narrative-deterministic` — same settled input produces identical story artifact
- **PASS** `narrative-read-only` — story generation and rejection gates do not mutate the journal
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
