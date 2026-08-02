# E08 — Save/restore, arbitrary time slice and fine/coarse equivalence

Verdict: **PASS**

## Experiment purpose

Checkpoint restore and snapshot granularity cannot change event bytes, final state, grounded story or independent metrics; an arbitrary past tick reconstructs identically from snapshot and origin.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "coarse_snapshot_interval": 100,
  "fine_snapshot_interval": 1,
  "slice_tick": 37,
  "split_tick": 80,
  "total_ticks": 200
}
```

## Run range

- Primary seed: `20260721`
- Tick range: `0..200`
- Event count: `2013`
- Journal digest: `380bc773d8d77cc747a0fe34051c44ce051e4bcc670cae38ae22a504593fc825`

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
- tick 196: `belief_updated` / `e000001963:0888eb545f1666de` / actor `p015`
- tick 196: `candidates_generated` / `e000001964:2b444b1b8315fe33` / actor `p015`
- tick 196: `action_settled` / `e000001967:0162e9bba12b9686` / actor `p015`
- tick 196: `resource_transferred` / `e000001968:4e0f4373ec485b0c` / actor `p015`
- tick 197: `belief_updated` / `e000001974:d93936457f595b14` / actor `p016`
- tick 197: `candidates_generated` / `e000001975:6900d54d34645224` / actor `p016`
- tick 197: `action_settled` / `e000001978:40badbfb410b1773` / actor `p016`
- tick 197: `resource_transferred` / `e000001979:fb113f941d01397f` / actor `p016`
- tick 198: `belief_updated` / `e000001985:2e724431c1cd8246` / actor `p017`
- tick 198: `candidates_generated` / `e000001986:c51b4e4d849a49cc` / actor `p017`
- tick 198: `action_settled` / `e000001989:24a08bef387fb671` / actor `p017`
- tick 198: `resource_transferred` / `e000001990:9e1bfe5d96918955` / actor `p017`
- tick 199: `belief_updated` / `e000001996:c16b56f6a41a4ae5` / actor `p018`
- tick 199: `candidates_generated` / `e000001997:8e2089fb671699f7` / actor `p018`
- tick 199: `action_settled` / `e000002000:ce840dc63f466b87` / actor `p018`
- tick 199: `resource_transferred` / `e000002001:5de16b6db7d65434` / actor `p018`
- tick 200: `belief_updated` / `e000002007:ee3d14761c46e392` / actor `p019`
- tick 200: `candidates_generated` / `e000002008:17e923fd5955e75d` / actor `p019`
- tick 200: `action_settled` / `e000002011:95763bd1f73c718b` / actor `p019`
- tick 200: `resource_transferred` / `e000002012:6fd68069df2b5fe1` / actor `p019`

## Person cases

### p000

At tick 1, a decision boundary opened for p000.
第 161 时刻，居民 01对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 181, a decision boundary opened for p000.
第 181 时刻，居民 01通过已记录的感知方式记录了 4 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 181 时刻，居民 01根据其观察记录形成了一份私人解释。
At tick 181, p000 updated belief "situation-at:settlement" to {local_accessible_food=374, own_food=1, signal_present=false}.
第 181 时刻，居民 01为当前情境生成了 2 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 181 时刻，居民 01在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了1 个未选候选的记录。
第 181 时刻，居民 01实际尝试了“一项已记录的物理操作”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 181 时刻，居民 01对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 181, 1 units of food moved from acct:p000 to sink:consumed under food_consumption.
At tick 181, p000 changed last_consumed_tick from 121 to 181.

### p001

At tick 2, a decision boundary opened for p001.
At tick 182, a decision boundary opened for p001.
第 182 时刻，居民 02通过已记录的感知方式记录了 4 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 182 时刻，居民 02根据其观察记录形成了一份私人解释。
At tick 182, p001 updated belief "situation-at:settlement" to {local_accessible_food=374, own_food=1, signal_present=false}.
第 182 时刻，居民 02为当前情境生成了 2 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 182 时刻，居民 02在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了1 个未选候选的记录。
第 182 时刻，居民 02实际尝试了“一项已记录的物理操作”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 182 时刻，居民 02对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 182, 1 units of food moved from acct:p001 to sink:consumed under food_consumption.
At tick 182, p001 changed last_consumed_tick from 122 to 182.
At tick 185, p001 changed stage from dependent to capable.

## Whole-world story

At tick 0, the recorded world began with 20 actors across 5 locations.
At tick 194, 1 units of food moved from acct:p013 to sink:consumed under food_consumption.
At tick 194, p013 changed last_consumed_tick from 134 to 194.
第 195 时刻，居民 15对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 195, 1 units of food moved from acct:p014 to sink:consumed under food_consumption.
At tick 195, p014 changed last_consumed_tick from 135 to 195.
第 196 时刻，居民 16对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 196, 1 units of food moved from acct:p015 to sink:consumed under food_consumption.
At tick 196, p015 changed last_consumed_tick from 136 to 196.
第 197 时刻，居民 17对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 197, 1 units of food moved from acct:p016 to sink:consumed under food_consumption.
At tick 197, p016 changed last_consumed_tick from 137 to 197.
第 198 时刻，居民 18对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 198, 1 units of food moved from acct:p017 to sink:consumed under food_consumption.
At tick 198, p017 changed last_consumed_tick from 138 to 198.
第 199 时刻，居民 19对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 199, 1 units of food moved from acct:p018 to sink:consumed under food_consumption.
At tick 199, p018 changed last_consumed_tick from 139 to 199.
第 200 时刻，居民 20对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 200, 1 units of food moved from store:outpost to acct:p019 under food_relocation.

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 119,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 7,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 0
  },
  "event_count": 2013,
  "movement_count": 3,
  "performance": {},
  "population": {
    "alive": 20,
    "alive_by_stage": {
      "capable": 19,
      "dependent": 1
    },
    "birth_event_ids": [],
    "born": 0,
    "dead": 0,
    "death_event_ids": [],
    "died": 0,
    "grew": 3,
    "growth_event_ids": [
      "e000000710:ece202571bbf1d31",
      "e000001280:9ced6c26da9223fc",
      "e000001840:3b8aedb6d27af1ab"
    ],
    "initial": 20,
    "total_recorded": 20
  },
  "resource_flow_event_counts": {
    "care": 0,
    "consumption": 54,
    "exchange": 0,
    "loss": 2,
    "other": 47,
    "production": 15
  },
  "tick": 200
}
```

## Invariant checks

- **PASS** `save-restore-ledger-equivalence` — continuous and checkpoint-restored event bytes are identical
- **PASS** `save-restore-state-equivalence` — continuous and restored final state hashes are identical
- **PASS** `save-restore-story-equivalence` — continuous and restored grounded stories are identical
- **PASS** `save-restore-metric-equivalence` — continuous and restored independent metrics are identical
- **PASS** `arbitrary-time-slice-equivalence` — snapshot-assisted tick-37 replay equals origin replay
- **PASS** `fine-coarse-behavior-equivalence` — snapshot interval 1 versus 100 changes only stored snapshot density
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-fine-snapshots-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit
- **PASS** `variant-restored-continuation-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
