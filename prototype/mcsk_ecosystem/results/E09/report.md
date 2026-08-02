# E09 — Long-run and stress test

Verdict: **PASS**

## Experiment purpose

The local runtime completes and independently reproduces a 20-actor, 10,000-tick ecology while preserving replay, conservation, story and metric invariants.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "actor_count": 20,
  "control": "independent identical 10,000-tick repeat",
  "snapshot_interval": 500,
  "ticks": 10000
}
```

## Run range

- Primary seed: `20260721`
- Tick range: `0..10000`
- Event count: `100635`
- Journal digest: `3024fa2332588fcc437aabab6a9a7ff674079d65b95e963c4af295b7f2206665`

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
- tick 9995: `belief_updated` / `e000100581:0f0c81bbda14998e` / actor `p010`
- tick 9995: `candidates_generated` / `e000100582:59eabe027fa64baf` / actor `p010`
- tick 9995: `action_settled` / `e000100585:ea1636f51fe20585` / actor `p010`
- tick 9995: `resource_transferred` / `e000100586:a3746d91eaa6dd48` / actor `p010`
- tick 9996: `belief_updated` / `e000100592:af599f9c3f48fbb0` / actor `p011`
- tick 9996: `candidates_generated` / `e000100593:c0cd6e547a537b53` / actor `p011`
- tick 9996: `action_settled` / `e000100596:20afdf7e18e8bee5` / actor `p011`
- tick 9996: `resource_transferred` / `e000100597:40a6a0f6e455cd53` / actor `p011`
- tick 9997: `belief_updated` / `e000100603:6a89aadc4a859e01` / actor `p012`
- tick 9997: `candidates_generated` / `e000100604:071a084b42b309c6` / actor `p012`
- tick 9997: `action_settled` / `e000100607:fb08282522a3bd3e` / actor `p012`
- tick 9998: `belief_updated` / `e000100612:1f5af1190b042b70` / actor `p013`
- tick 9998: `candidates_generated` / `e000100613:c2b473f0b6cac189` / actor `p013`
- tick 9998: `action_settled` / `e000100616:36ef2d8c9bcfa86c` / actor `p013`
- tick 9999: `belief_updated` / `e000100621:181f562e9c00c8ea` / actor `p014`
- tick 9999: `candidates_generated` / `e000100622:f2b4d71a83f5a0dc` / actor `p014`
- tick 9999: `action_settled` / `e000100625:974673638d4f22fa` / actor `p014`
- tick 10000: `belief_updated` / `e000100630:f736a1d4619eecf5` / actor `p015`
- tick 10000: `candidates_generated` / `e000100631:51c308848b65935a` / actor `p015`
- tick 10000: `action_settled` / `e000100634:c5e9a4c3bfea6ae5` / actor `p015`

## Person cases

### p000

At tick 1, a decision boundary opened for p000.
第 9961 时刻，居民 01对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 9985, a decision boundary opened for p000.
第 9985 时刻，居民 01通过已记录的感知方式记录了 4 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 9985 时刻，居民 01根据其观察记录形成了一份私人解释。
At tick 9985, p000 updated belief "situation-at:field" to {local_accessible_food=17551, own_food=3, signal_present=false}.
第 9985 时刻，居民 01为当前情境生成了 3 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 9985 时刻，居民 01在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了2 个未选候选的记录。
第 9985 时刻，居民 01实际尝试了“一项已记录的物理操作”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 9985 时刻，居民 01对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 9985, 1 units of food moved from acct:p000 to sink:consumed under food_consumption.
At tick 9985, p000 changed last_consumed_tick from 9913 to 9985.

### p001

At tick 2, a decision boundary opened for p001.
第 9962 时刻，居民 02对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 9986, a decision boundary opened for p001.
第 9986 时刻，居民 02通过已记录的感知方式记录了 4 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 9986 时刻，居民 02根据其观察记录形成了一份私人解释。
At tick 9986, p001 updated belief "situation-at:field" to {local_accessible_food=17551, own_food=3, signal_present=false}.
第 9986 时刻，居民 02为当前情境生成了 3 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 9986 时刻，居民 02在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了2 个未选候选的记录。
第 9986 时刻，居民 02实际尝试了“一项已记录的物理操作”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 9986 时刻，居民 02对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 9986, 1 units of food moved from acct:p001 to sink:consumed under food_consumption.
At tick 9986, p001 changed last_consumed_tick from 9914 to 9986.

## Whole-world story

At tick 0, the recorded world began with 20 actors across 5 locations.
At tick 9990, 1 units of food moved from acct:p005 to sink:consumed under food_consumption.
At tick 9990, p005 changed last_consumed_tick from 9918 to 9990.
At tick 9991, 1 units of food moved from acct:p005 to sink:loss under environmental_loss.
第 9991 时刻，居民 07对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 9991, 1 units of food moved from acct:p006 to sink:consumed under food_consumption.
At tick 9991, p006 changed last_consumed_tick from 9919 to 9991.
第 9992 时刻，居民 08对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 9993 时刻，居民 09对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 9994 时刻，居民 10对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 9995 时刻，居民 11对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 9995, 1 units of food moved from acct:p010 to sink:consumed under food_consumption.
At tick 9995, p010 changed last_consumed_tick from 9923 to 9995.
第 9996 时刻，居民 12对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 9996, 1 units of food moved from acct:p011 to sink:consumed under food_consumption.
At tick 9996, p011 changed last_consumed_tick from 9924 to 9996.
第 9997 时刻，居民 13对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 9998 时刻，居民 14对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 9999 时刻，居民 15对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 10000 时刻，居民 16对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 6793,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 7,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 1
  },
  "event_count": 100635,
  "movement_count": 30,
  "performance": {},
  "population": {
    "alive": 24,
    "alive_by_stage": {
      "capable": 24
    },
    "birth_event_ids": [
      "e000003619:3bf7ef89630cce76",
      "e000007249:8701ca27122c8f4f",
      "e000010878:adffe5752e6eb5a8",
      "e000014504:f6ec4ea2e6e2a68d",
      "e000018121:b67fd687813418a1"
    ],
    "born": 5,
    "dead": 1,
    "death_event_ids": [
      "e000021462:cefa95d820887ea7"
    ],
    "died": 1,
    "grew": 9,
    "growth_event_ids": [
      "e000000710:ece202571bbf1d31",
      "e000001280:9ced6c26da9223fc",
      "e000001840:3b8aedb6d27af1ab",
      "e000002402:bcea76d86dbb8424",
      "e000006039:489c5944c5873dc4",
      "e000009656:60bf5f6c5ef77a2a",
      "e000013285:cf21e76c838bed1b",
      "e000016937:b5038db5b161ee9b",
      "e000020579:4cc84e35632aedb2"
    ],
    "initial": 20,
    "total_recorded": 25
  },
  "resource_flow_event_counts": {
    "care": 0,
    "consumption": 3307,
    "exchange": 0,
    "loss": 103,
    "other": 444,
    "production": 3009
  },
  "tick": 10000
}
```

## Invariant checks

- **PASS** `twenty-actor-ten-thousand-ticks` — initial actors 20; final tick 10000
- **PASS** `living-ecology-at-final-tick` — living actors at tick 10,000: 24
- **PASS** `long-run-event-ledger` — long-run event count: 100635
- **PASS** `long-run-replay` — complete long-run origin replay matches final state
- **PASS** `long-run-repeat-ledger` — independent 10,000-tick repeat has identical event bytes
- **PASS** `long-run-repeat-snapshots` — independent 10,000-tick repeat has identical key snapshots
- **PASS** `long-run-repeat-story` — independent 10,000-tick repeat has identical grounded story
- **PASS** `long-run-repeat-metrics` — independent 10,000-tick repeat has identical independent metrics
- **PASS** `long-run-resource-conservation` — all resources remain conserved at tick 10,000
- **PASS** `long-run-population-equation` — population equation holds at tick 10,000
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-same-seed-long-repeat-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
