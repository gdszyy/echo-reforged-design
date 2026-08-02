# E05 — Birth, growth, care, death and population closure

Verdict: **PASS**

## Experiment purpose

A physically bounded population run produces explicit birth, growth, care and death chains; population arithmetic closes and each birth consumes recorded material.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "control": "birth interval outside the 720-tick run",
  "ticks": 720,
  "treatment": "birth interval 360 ticks"
}
```

## Run range

- Primary seed: `20260721`
- Tick range: `0..720`
- Event count: `7223`
- Journal digest: `41a340e8dd9540cc91caa642d1f14cf97229519738239509548b6b9dd0b0f4b5`

## Key timeline

- tick 1: `belief_updated` / `e000000005:739ca9725806e851` / actor `p000`
- tick 1: `candidates_generated` / `e000000006:b63a4f4ddf071b65` / actor `p000`
- tick 1: `action_settled` / `e000000009:d8fa161088cc3e49` / actor `p000`
- tick 2: `belief_updated` / `e000000014:6422c1677bf17a2b` / actor `p001`
- tick 2: `candidates_generated` / `e000000015:70fd00a0c20145f9` / actor `p001`
- tick 2: `action_settled` / `e000000018:7bfde03a3b9a0b78` / actor `p001`
- tick 3: `belief_updated` / `e000000023:582608b5e38e6c99` / actor `p002`
- tick 3: `candidates_generated` / `e000000024:2f57b5cc4542559a` / actor `p002`
- tick 3: `action_settled` / `e000000027:6b040b102009cbde` / actor `p002`
- tick 4: `belief_updated` / `e000000032:f79337722dfb10dd` / actor `p003`
- tick 715: `resource_transferred` / `e000007170:87ca3990a68200c8` / actor `p006`
- tick 716: `belief_updated` / `e000007175:aee442654163c641` / actor `p009`
- tick 716: `candidates_generated` / `e000007176:c42b9445d4b02142` / actor `p009`
- tick 716: `action_settled` / `e000007179:fe6a3ee59e0b8ef1` / actor `p009`
- tick 717: `belief_updated` / `e000007184:95c68edd1490d3f0` / actor `p016`
- tick 717: `candidates_generated` / `e000007185:dd6b25e920a176d5` / actor `p016`
- tick 717: `action_settled` / `e000007188:e633e29f0d11efe9` / actor `p016`
- tick 718: `belief_updated` / `e000007193:368701e4efcdc648` / actor `p017`
- tick 718: `candidates_generated` / `e000007194:19f68d98a1ad4381` / actor `p017`
- tick 718: `action_settled` / `e000007197:b80c65e2717dbe22` / actor `p017`
- tick 719: `belief_updated` / `e000007202:e8ecb3eada7484e1` / actor `p019`
- tick 719: `candidates_generated` / `e000007203:4d544bc366dd9c58` / actor `p019`
- tick 719: `action_settled` / `e000007206:fee398b1e79dc59f` / actor `p019`
- tick 719: `resource_transferred` / `e000007207:6fdfe554631c5c74` / actor `p019`
- tick 720: `actor_born` / `e000007212:98b578e4d24bfbfc` / actor `system:lifecycle`
- tick 720: `resource_transferred` / `e000007213:5724f4da25467d89` / actor `system:lifecycle`
- tick 720: `belief_updated` / `e000007217:f91d09221c32cc2a` / actor `p006`
- tick 720: `candidates_generated` / `e000007218:734df6bcd2e5f273` / actor `p006`
- tick 720: `action_settled` / `e000007221:efd069de4eb0d243` / actor `p006`
- tick 720: `resource_transferred` / `e000007222:702964d6856421f0` / actor `p006`

## Person cases

### p000

At tick 1, a decision boundary opened for p000.
第 701 时刻，居民 01对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 711, a decision boundary opened for p000.
第 711 时刻，居民 01通过已记录的感知方式记录了 4 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 711 时刻，居民 01根据其观察记录形成了一份私人解释。
At tick 711, p000 updated belief "situation-at:settlement" to {local_accessible_food=263, own_food=3, signal_present=false}.
第 711 时刻，居民 01为当前情境生成了 3 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 711 时刻，居民 01在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了2 个未选候选的记录。
第 711 时刻，居民 01实际尝试了“一项已记录的物理操作”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 711 时刻，居民 01对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 711, 1 units of food moved from acct:p000 to sink:consumed under food_consumption.
At tick 711, p000 changed last_consumed_tick from 645 to 711.

### p001

At tick 2, a decision boundary opened for p001.
第 702 时刻，居民 02对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 712, a decision boundary opened for p001.
第 712 时刻，居民 02通过已记录的感知方式记录了 4 条实际观察。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 712 时刻，居民 02根据其观察记录形成了一份私人解释。
At tick 712, p001 updated belief "situation-at:settlement" to {local_accessible_food=263, own_food=3, signal_present=false}.
第 712 时刻，居民 02为当前情境生成了 3 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 712 时刻，居民 02在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了2 个未选候选的记录。
第 712 时刻，居民 02实际尝试了“一项已记录的物理操作”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 712 时刻，居民 02对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 712, 1 units of food moved from acct:p001 to sink:consumed under food_consumption.
At tick 712, p001 changed last_consumed_tick from 646 to 712.

## Whole-world story

At tick 0, the recorded world began with 20 actors across 5 locations.
第 711 时刻，居民 01对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 711, 1 units of food moved from acct:p000 to sink:consumed under food_consumption.
At tick 711, p000 changed last_consumed_tick from 645 to 711.
第 712 时刻，居民 02对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 712, 1 units of food moved from acct:p001 to sink:consumed under food_consumption.
At tick 712, p001 changed last_consumed_tick from 646 to 712.
第 713 时刻，居民 03对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 714 时刻，居民 04对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 715 时刻，居民 07对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 715, 1 units of food moved from store:settlement to acct:p006 under food_relocation.
第 716 时刻，居民 10对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 717 时刻，居民 17对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 718 时刻，居民 18对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 719 时刻，居民 20对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 719, 1 units of food moved from env:outpost to acct:p019 under food_relocation.
At tick 720, actor p021 was recorded as born.
At tick 720, 2 units of food moved from store:settlement to sink:transformed under body_formation.
第 720 时刻，居民 07对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 720, 1 units of food moved from acct:p006 to acct:p021 under food_relocation.

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 422,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 7,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 0
  },
  "event_count": 7223,
  "movement_count": 3,
  "performance": {},
  "population": {
    "alive": 11,
    "alive_by_stage": {
      "capable": 10,
      "dependent": 1
    },
    "birth_event_ids": [
      "e000003619:9dc7d779ece1bc39",
      "e000007212:98b578e4d24bfbfc"
    ],
    "born": 2,
    "dead": 11,
    "death_event_ids": [
      "e000005111:3f1ec258ff202665",
      "e000005439:1eeabee2715c08c6",
      "e000005533:7ab2348831fccf85",
      "e000005840:77125476e71895c1",
      "e000006092:6cc2333e46b5940f",
      "e000006096:dba70955cba8d830",
      "e000006293:a4c3e72e8a92025b",
      "e000006570:3070f4d45a9532ae",
      "e000006706:d0a0016655796e74",
      "e000006728:807a38d61eb3d0f0",
      "e000006797:4ccc5941f7577f30"
    ],
    "died": 11,
    "grew": 5,
    "growth_event_ids": [
      "e000000710:9add1c36397bed11",
      "e000001280:7d46602eb64466bf",
      "e000001840:54e6ed0c6b65ff3e",
      "e000002402:1d5e5268b94a2fc7",
      "e000006015:2d0abcf0438fdead"
    ],
    "initial": 20,
    "total_recorded": 22
  },
  "resource_flow_event_counts": {
    "care": 0,
    "consumption": 192,
    "exchange": 0,
    "loss": 7,
    "other": 173,
    "production": 56
  },
  "tick": 720
}
```

## Invariant checks

- **PASS** `birth-present` — recorded births: 2
- **PASS** `growth-present` — recorded growth transitions: 5
- **PASS** `death-present` — recorded deaths: 11
- **PASS** `care-chain-present` — settled capable-to-dependent food transfers: 15
- **PASS** `birth-consumes-material` — each birth settlement has one body-formation food transfer
- **PASS** `population-equation` — initial + births - deaths equals living population
- **PASS** `birth-disabled-control` — population-ceiling control records no birth
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-birth-disabled-control-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
