# E01 — Determinism and same-seed replay

Verdict: **PASS**

## Experiment purpose

A fixed seed, configuration and initial state produce identical event bytes, snapshots, stories, metrics and replayed state.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "control": "independent identical run",
  "seed": 20260721,
  "snapshot_interval": 50,
  "ticks": 300
}
```

## Run range

- Primary seed: `20260721`
- Tick range: `0..300`
- Event count: `3024`
- Journal digest: `e525d07c119c7177c4108681fb1c9155dc53ea8e4ef784019d9771da5f4a4963`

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
- tick 295: `belief_updated` / `e000002971:f92da732d6c51f2d` / actor `p014`
- tick 295: `candidates_generated` / `e000002972:8304f4b88a764a1c` / actor `p014`
- tick 295: `action_settled` / `e000002975:c4f0ca85d0c9edc3` / actor `p014`
- tick 295: `resource_transferred` / `e000002976:9734e6b72528d3bd` / actor `p014`
- tick 296: `belief_updated` / `e000002981:5be0637b9d8ce883` / actor `p015`
- tick 296: `candidates_generated` / `e000002982:084da33a11737bf0` / actor `p015`
- tick 296: `action_settled` / `e000002985:db96f7e077dd68aa` / actor `p015`
- tick 297: `belief_updated` / `e000002990:6af5906126c9cdbf` / actor `p016`
- tick 297: `candidates_generated` / `e000002991:eee9693625c42f3c` / actor `p016`
- tick 297: `action_settled` / `e000002994:973246190ba62371` / actor `p016`
- tick 298: `belief_updated` / `e000002999:d9c82480bfd59908` / actor `p017`
- tick 298: `candidates_generated` / `e000003000:6f10e8504b54018e` / actor `p017`
- tick 298: `action_settled` / `e000003003:3de87e36aa93ef33` / actor `p017`
- tick 299: `belief_updated` / `e000003008:7e72bdfc555bdb68` / actor `p018`
- tick 299: `candidates_generated` / `e000003009:3f8f6e5803ac7bd9` / actor `p018`
- tick 299: `action_settled` / `e000003012:ba7ef23f2f19bf14` / actor `p018`
- tick 300: `belief_updated` / `e000003017:c72cd2afa6a0e8d6` / actor `p019`
- tick 300: `candidates_generated` / `e000003018:97e8e2a3a587b952` / actor `p019`
- tick 300: `action_settled` / `e000003021:5286b579113a2222` / actor `p019`
- tick 300: `resource_transferred` / `e000003022:b8f7989392bae510` / actor `p019`

## Person cases

### p000

At tick 1, a decision boundary opened for p000.
第 261 时刻，居民 01对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 261, 1 units of food moved from store:settlement to acct:p000 under food_relocation.
At tick 281, a decision boundary opened for p000.
第 281 时刻，居民 01通过已记录的感知方式记录了 4 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 281 时刻，居民 01根据其观察记录形成了一份私人解释。
At tick 281, p000 updated belief "situation-at:settlement" to {local_accessible_food=347, own_food=1, signal_present=false}.
第 281 时刻，居民 01为当前情境生成了 2 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 281 时刻，居民 01在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了1 个未选候选的记录。
第 281 时刻，居民 01实际尝试了“一项已记录的物理操作”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 281 时刻，居民 01对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 281, 1 units of food moved from store:settlement to acct:p000 under food_relocation.

### p001

At tick 2, a decision boundary opened for p001.
第 262 时刻，居民 02实际尝试了“一项已记录的物理操作”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 262 时刻，居民 02对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 262, 1 units of food moved from store:settlement to acct:p001 under food_relocation.
At tick 282, a decision boundary opened for p001.
第 282 时刻，居民 02通过已记录的感知方式记录了 4 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 282 时刻，居民 02根据其观察记录形成了一份私人解释。
At tick 282, p001 updated belief "situation-at:settlement" to {local_accessible_food=346, own_food=3, signal_present=false}.
第 282 时刻，居民 02为当前情境生成了 1 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 282 时刻，居民 02在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了0 个未选候选的记录。
第 282 时刻，居民 02实际尝试了“留在原位”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 282 时刻，居民 02对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。

## Whole-world story

At tick 0, the recorded world began with 20 actors across 5 locations.
第 288 时刻，居民 08对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 289 时刻，居民 09对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 290 时刻，居民 10对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 291, 1 units of food moved from acct:p014 to sink:loss under environmental_loss.
第 291 时刻，居民 11对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 291, 1 units of food moved from store:settlement to acct:p010 under food_relocation.
第 292 时刻，居民 12对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 292, 1 units of food moved from store:settlement to acct:p011 under food_relocation.
第 293 时刻，居民 13对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 294 时刻，居民 14对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 295 时刻，居民 15对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 295, 1 units of food moved from store:outpost to acct:p014 under food_relocation.
第 296 时刻，居民 16对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 297 时刻，居民 17对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 298 时刻，居民 18对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 299 时刻，居民 19对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 300 时刻，居民 20对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 300, 1 units of food moved from acct:p019 to sink:consumed under food_consumption.
At tick 300, p019 changed last_consumed_tick from 240 to 300.

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 192,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 7,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 0
  },
  "event_count": 3024,
  "movement_count": 3,
  "performance": {},
  "population": {
    "alive": 20,
    "alive_by_stage": {
      "capable": 20
    },
    "birth_event_ids": [],
    "born": 0,
    "dead": 0,
    "death_event_ids": [],
    "died": 0,
    "grew": 4,
    "growth_event_ids": [
      "e000000710:ece202571bbf1d31",
      "e000001280:9ced6c26da9223fc",
      "e000001840:3b8aedb6d27af1ab",
      "e000002402:bcea76d86dbb8424"
    ],
    "initial": 20,
    "total_recorded": 20
  },
  "resource_flow_event_counts": {
    "care": 0,
    "consumption": 81,
    "exchange": 0,
    "loss": 3,
    "other": 87,
    "production": 21
  },
  "tick": 300
}
```

## Invariant checks

- **PASS** `same-seed-ledger-bytes` — canonical JSONL bytes are identical
- **PASS** `same-seed-snapshots` — snapshot records are byte-semantically identical
- **PASS** `same-seed-state` — final state hashes are identical
- **PASS** `same-seed-story` — grounded story artifact is identical
- **PASS** `same-seed-metrics` — independent metrics are identical
- **PASS** `origin-replay-state` — origin replay reconstructs final state
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-same-seed-repeat-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
