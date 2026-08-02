# E04 — Production, consumption, material loss and shortage feedback

Verdict: **PASS**

## Experiment purpose

Reducing initial accessible food while holding rules and seed fixed increases observable shortage responses, while every production, consumption and loss effect remains a conserved settled transfer.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "control": "abundant initial stocks",
  "held_constant": [
    "seed",
    "rules",
    "actors",
    "locations"
  ],
  "ticks": 300,
  "treatment": "scarce initial stocks"
}
```

## Run range

- Primary seed: `20260721`
- Tick range: `0..300`
- Event count: `3152`
- Journal digest: `38666df8930a77194b92314558247cf921f6e0b300e8235caded8d4c2c1727dc`

## Key timeline

- tick 1: `actor_grew` / `e000000005:05c0e44d98a75ad6` / actor `system:lifecycle`
- tick 1: `actor_grew` / `e000000009:e0dbc69b0590b92d` / actor `system:lifecycle`
- tick 1: `actor_grew` / `e000000013:bef048aa81b4badb` / actor `system:lifecycle`
- tick 1: `belief_updated` / `e000000017:b6855ef9be333b26` / actor `p000`
- tick 1: `candidates_generated` / `e000000018:94331aac0d5318fa` / actor `p000`
- tick 1: `action_settled` / `e000000021:4f0172780a08560f` / actor `p000`
- tick 2: `belief_updated` / `e000000026:56ac4d346581401b` / actor `p001`
- tick 2: `candidates_generated` / `e000000027:55c14848d6c5f886` / actor `p001`
- tick 2: `action_settled` / `e000000030:85ce0a08c4566942` / actor `p001`
- tick 2: `resource_transferred` / `e000000031:96010656dfb98b27` / actor `p001`
- tick 244: `signal_arrived` / `e000003052:7cdc788ffeb050c0` / actor `system:channel`
- tick 244: `belief_updated` / `e000003056:793681f4cc981f89` / actor `p017`
- tick 244: `current_q_received` / `e000003057:1e709725b8e94bc3` / actor `p017`
- tick 244: `candidates_generated` / `e000003058:dad7fef79520345c` / actor `p017`
- tick 244: `action_settled` / `e000003061:05b585c6febb367a` / actor `p017`
- tick 244: `signal_emitted` / `e000003062:c91a8e3e252a0d9b` / actor `p017`
- tick 245: `actor_died` / `e000003068:7959a096698a937b` / actor `system:lifecycle`
- tick 245: `signal_arrived` / `e000003069:53b838d4ed79bd42` / actor `system:channel`
- tick 245: `belief_updated` / `e000003073:21f289bd34214fc0` / actor `p007`
- tick 245: `current_q_received` / `e000003074:928242e4fa16710f` / actor `p007`
- tick 245: `candidates_generated` / `e000003075:47341e2db53989c5` / actor `p007`
- tick 245: `action_settled` / `e000003078:2d57cf3892868e8d` / actor `p007`
- tick 245: `signal_emitted` / `e000003079:d0c4fbd949683165` / actor `p007`
- tick 246: `signal_arrived` / `e000003082:3f53a46ce8d12863` / actor `system:channel`
- tick 246: `belief_updated` / `e000003086:2ee7f145548823e5` / actor `p007`
- tick 246: `current_q_received` / `e000003087:53da4626b4494dc8` / actor `p007`
- tick 246: `candidates_generated` / `e000003088:51237f8a96c8e284` / actor `p007`
- tick 246: `action_settled` / `e000003091:23f079f38c50ba60` / actor `p007`
- tick 246: `signal_emitted` / `e000003092:eecd28a573ed81d6` / actor `p007`
- tick 247: `actor_died` / `e000003098:84164cc74b068049` / actor `system:lifecycle`

## Person cases

### p000

At tick 1, a decision boundary opened for p000.
第 121 时刻，居民 01通过已记录的感知方式记录了 4 条实际观察；当前可感知信号是一种可被现场感知的声音、身体或物体信号；可辨认来源是居民 02。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 121 时刻，居民 01根据其观察记录形成了一份私人解释。
At tick 121, p000 updated belief "situation-at:settlement" to {local_accessible_food=0, own_food=0, signal_present=true}.
第 121 时刻，居民 01收到一个当前物理信号；该信号随后只能作为普通候选输入。
第 121 时刻，居民 01为当前情境生成了 4 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 121 时刻，居民 01在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了3 个未选候选的记录。
第 121 时刻，居民 01实际尝试了“发出物理信号”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 121 时刻，居民 01对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 121 时刻，居民 01实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 121, p000 changed stress from 5 to 6.
At tick 122, p000 was recorded dead for reason "accumulated-body-stress".

### p001

At tick 1, p001 changed stage from dependent to capable.
第 129 时刻，居民 02通过已记录的感知方式记录了 5 条实际观察；当前可感知信号是一种可被现场感知的声音、身体或物体信号；可辨认来源是居民 11。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 129 时刻，居民 02根据其观察记录形成了一份私人解释。
At tick 129, p001 updated belief "situation-at:settlement" to {local_accessible_food=0, own_food=0, signal_present=true}.
第 129 时刻，居民 02收到一个当前物理信号；该信号随后只能作为普通候选输入。
第 129 时刻，居民 02为当前情境生成了 4 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 129 时刻，居民 02在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了3 个未选候选的记录。
第 129 时刻，居民 02实际尝试了“发出物理信号”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 129 时刻，居民 02对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 129 时刻，居民 02实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 129, p001 changed stress from 5 to 6.
At tick 130, p001 was recorded dead for reason "accumulated-body-stress".

## Whole-world story

At tick 0, the recorded world began with 20 actors across 5 locations.
At tick 243, p012 was recorded dead for reason "accumulated-body-stress".
第 243 时刻，一个物理信号到达居民 08；可感知形态是“一种可被现场感知的声音、身体或物体信号”，可辨认来源是居民 20。
第 243 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 243 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 243, p007 changed stress from 3 to 4.
第 244 时刻，一个物理信号到达居民 18；可感知形态是“一种可被现场感知的声音、身体或物体信号”，可辨认来源是居民 13。
第 244 时刻，居民 18对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 244 时刻，居民 18实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 244, p017 changed stress from 5 to 6.
At tick 245, p017 was recorded dead for reason "accumulated-body-stress".
第 245 时刻，一个物理信号到达居民 08；可感知形态是“一种可被现场感知的声音、身体或物体信号”，可辨认来源是居民 13。
第 245 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 245 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 245, p007 changed stress from 4 to 5.
第 246 时刻，一个物理信号到达居民 08；可感知形态是“一种可被现场感知的声音、身体或物体信号”，可辨认来源是居民 18。
第 246 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 246 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 246, p007 changed stress from 5 to 6.
At tick 247, p007 was recorded dead for reason "accumulated-body-stress".

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 230,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 29,
    "repeated_multi_actor_operation_group_count": 6,
    "responding_actor_count": 19,
    "signal_linked_chain_count": 112
  },
  "event_count": 3152,
  "movement_count": 10,
  "performance": {},
  "population": {
    "alive": 0,
    "alive_by_stage": {},
    "birth_event_ids": [],
    "born": 0,
    "dead": 20,
    "death_event_ids": [
      "e000001544:5702749d41a6273f",
      "e000001585:2636a395810cf1f1",
      "e000001602:68b9536f9da8a6c4",
      "e000001634:eda0c81852f68105",
      "e000001661:a10e624caa22bfd7",
      "e000001678:03c3f97622a1cbf2",
      "e000001735:1f57bb1a44d32dfd",
      "e000001752:94722634c4438174",
      "e000001832:1c8c76b149a0b633",
      "e000001871:6279b65fb6267b0e",
      "e000001928:959e422af7d1423c",
      "e000001945:0fbe98f7d305f682",
      "e000001962:9e3437e036a266a6",
      "e000002113:281d99dc64d5c288",
      "e000002143:9844f0188da686cc",
      "e000002280:3599a202db59e1a9",
      "e000002353:5ff8708b16557d12",
      "e000003038:db8a0cb5e9a0d32a",
      "e000003068:7959a096698a937b",
      "e000003098:84164cc74b068049"
    ],
    "died": 20,
    "grew": 4,
    "growth_event_ids": [
      "e000000005:05c0e44d98a75ad6",
      "e000000009:e0dbc69b0590b92d",
      "e000000013:bef048aa81b4badb",
      "e000000223:f5cf49305d45aa61"
    ],
    "initial": 20,
    "total_recorded": 20
  },
  "resource_flow_event_counts": {
    "care": 0,
    "consumption": 45,
    "exchange": 0,
    "loss": 31,
    "other": 4,
    "production": 56
  },
  "tick": 300
}
```

## Invariant checks

- **PASS** `production-flow-present` — environment-to-actor extraction/harvest events are present
- **PASS** `consumption-flow-present` — actor-to-consumed-sink events are present
- **PASS** `loss-flow-present` — environmental degradation moves inventory to the loss sink
- **PASS** `shortage-signal-feedback` — scarce signals 115 exceed abundant control 18
- **PASS** `shortage-movement-feedback` — agents move after local accessible food reaches zero
- **PASS** `shortage-body-feedback` — scarce deaths 20 exceed abundant control 3
- **PASS** `resource-conserved` — production, consumption and loss are relocations across conserved accounts
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-abundant-control-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
