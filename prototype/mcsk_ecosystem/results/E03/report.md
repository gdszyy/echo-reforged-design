# E03 — Source memory with identified versus unknown source

Verdict: **PASS**

## Experiment purpose

With the same physical current request and affordance, source memory contributes only when prior source identity was actually visible; masked identity must not create or recover hidden provenance.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "control": "source_identity_visible=false",
  "current_q_tick": 13,
  "decision_actor": "p000",
  "treatment": "source_identity_visible=true"
}
```

## Run range

- Primary seed: `20260721`
- Tick range: `0..13`
- Event count: `152`
- Journal digest: `eba9dde4ed068c8d56a92626f6b56fc5e2f89c1e7fd3d5d608679eb516fe9e48`

## Key timeline

- tick 1: `actor_grew` / `e000000005:764c2234e8b4c977` / actor `system:lifecycle`
- tick 1: `belief_updated` / `e000000009:c50723c58ba90dfc` / actor `p000`
- tick 1: `candidates_generated` / `e000000010:1109e3d5fae88e42` / actor `p000`
- tick 1: `action_settled` / `e000000013:1d60962cbc0a2933` / actor `p000`
- tick 2: `belief_updated` / `e000000018:826ea7339029e1a5` / actor `p001`
- tick 2: `candidates_generated` / `e000000019:70f3fc3e638a26d8` / actor `p001`
- tick 2: `action_settled` / `e000000022:8ed28c8391a6a46e` / actor `p001`
- tick 2: `resource_transferred` / `e000000023:cb57cc19c003b19e` / actor `p001`
- tick 3: `belief_updated` / `e000000028:11d9555c19698b22` / actor `p002`
- tick 3: `candidates_generated` / `e000000029:a451d5e22e19bfe3` / actor `p002`
- tick 9: `action_settled` / `e000000101:fe7c9465e6db49f1` / actor `p002`
- tick 10: `actor_grew` / `e000000106:e9818b8dead40af3` / actor `system:lifecycle`
- tick 10: `belief_updated` / `e000000110:a34ae293ce069851` / actor `p003`
- tick 10: `candidates_generated` / `e000000111:3a33664b40a503f8` / actor `p003`
- tick 10: `action_settled` / `e000000114:53a18deee36c3504` / actor `p003`
- tick 10: `resource_transferred` / `e000000115:5313102b31c56dbe` / actor `p003`
- tick 11: `belief_updated` / `e000000121:84e7c0186db2fce0` / actor `p004`
- tick 11: `candidates_generated` / `e000000122:fec72311f5e59c5e` / actor `p004`
- tick 11: `action_settled` / `e000000125:7af95f4ccd30e3a6` / actor `p004`
- tick 11: `resource_transferred` / `e000000126:a1db77100f199c7a` / actor `p004`
- tick 12: `belief_updated` / `e000000132:75e05a41029091d1` / actor `p005`
- tick 12: `candidates_generated` / `e000000133:7f54ee9e6de264a4` / actor `p005`
- tick 12: `action_settled` / `e000000136:db52c2a6e63f57fa` / actor `p005`
- tick 12: `signal_emitted` / `e000000137:5ac56aab0e6a24bf` / actor `p005`
- tick 13: `signal_arrived` / `e000000140:9a96e2e922acfa07` / actor `system:channel`
- tick 13: `belief_updated` / `e000000144:798794a8d280a4a6` / actor `p000`
- tick 13: `current_q_received` / `e000000145:f18e348c5516b15c` / actor `p000`
- tick 13: `candidates_generated` / `e000000146:59fb3d7267c25ce4` / actor `p000`
- tick 13: `action_settled` / `e000000149:ccc7c7a68af3170f` / actor `p000`
- tick 13: `resource_transferred` / `e000000150:1379f144d9b0e62a` / actor `p000`

## Person cases

### p000

At tick 1, a decision boundary opened for p000.
At tick 13, a decision boundary opened for p000.
第 13 时刻，居民 01通过已记录的感知方式记录了 5 条实际观察；当前可感知信号是一种可被现场感知的声音、身体或物体信号；可辨认来源是居民 06。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 13 时刻，居民 01根据其观察记录形成了一份私人解释。
At tick 13, p000 updated belief "situation-at:settlement" to {local_accessible_food=0, own_food=4, signal_present=true}.
第 13 时刻，居民 01收到一个当前物理信号；该信号随后只能作为普通候选输入。
第 13 时刻，居民 01为当前情境生成了 4 个普通候选，其中有 1 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 13 时刻，居民 01在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了3 个未选候选的记录。
第 13 时刻，居民 01实际尝试了“一项已记录的物理操作”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 13 时刻，居民 01对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 13, 1 units of food moved from acct:p000 to acct:p005 under direct_material_exchange.
At tick 13, p000 changed stress from 0 to 1.

## Whole-world story

At tick 0, the recorded world began with 6 actors across 5 locations.
At tick 7, 3 units of food moved from store:settlement to acct:p000 under controlled_physical_stimulus.
At tick 7, 1 units of food moved from store:settlement to sink:loss under controlled_physical_stimulus.
At tick 7, 2 units of food moved from acct:p005 to sink:loss under controlled_physical_stimulus.
第 8 时刻，居民 02对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 9 时刻，居民 03对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 10, p000 changed stage from dependent to capable.
第 10 时刻，居民 04对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 10, 1 units of food moved from acct:p003 to sink:consumed under food_consumption.
At tick 10, p003 changed last_consumed_tick from 0 to 10.
第 11 时刻，居民 05对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 11, 1 units of food moved from acct:p004 to sink:consumed under food_consumption.
At tick 11, p004 changed last_consumed_tick from 0 to 11.
第 12 时刻，居民 06对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 12 时刻，居民 06实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 12, p005 changed stress from 0 to 1.
第 13 时刻，一个物理信号到达居民 01；可感知形态是“一种可被现场感知的声音、身体或物体信号”，可辨认来源是居民 06。
第 13 时刻，居民 01对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 13, 1 units of food moved from acct:p000 to acct:p005 under direct_material_exchange.
At tick 13, p000 changed stress from 0 to 1.

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 7,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 1,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 1
  },
  "event_count": 152,
  "movement_count": 0,
  "performance": {},
  "population": {
    "alive": 6,
    "alive_by_stage": {
      "capable": 6
    },
    "birth_event_ids": [],
    "born": 0,
    "dead": 0,
    "death_event_ids": [],
    "died": 0,
    "grew": 2,
    "growth_event_ids": [
      "e000000005:764c2234e8b4c977",
      "e000000106:e9818b8dead40af3"
    ],
    "initial": 6,
    "total_recorded": 6
  },
  "resource_flow_event_counts": {
    "care": 0,
    "consumption": 2,
    "exchange": 1,
    "loss": 2,
    "other": 3,
    "production": 1
  },
  "tick": 13
}
```

## Invariant checks

- **PASS** `physical-current-q-held-constant` — both variants receive the same physical signal and semantic commitment
- **PASS** `identified-memory-formed` — visible source identity forms one source-memory event
- **PASS** `unknown-memory-not-formed` — masked identity forms no hidden source memory
- **PASS** `candidate-semantic-delta` — only identified source memory contributes the matching candidate
- **PASS** `action-delta-after-selection` — selection and settled action differ only after the evidence-bounded candidate delta
- **PASS** `activated-memory-parent` — the contributing memory is an explicit private parent of candidate generation
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-identity-unknown-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
