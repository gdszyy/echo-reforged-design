# E06 — Multi-agent coordination and read-only macro recognition

Verdict: **PASS**

## Experiment purpose

Repeated multi-actor responses emerge from complete individual signal/decision/settlement chains, while detector enablement and labels have zero effect on the journal.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "controls": [
    "disabled",
    "presentation-label-renamed"
  ],
  "detector_treatment": "enabled",
  "ticks": 200
}
```

## Run range

- Primary seed: `20260721`
- Tick range: `0..200`
- Event count: `2563`
- Journal digest: `299baf95154f9c8a0ca2d5b0beb1e68f190bb3ce213ed3045f408109a206557c`

## Key timeline

- tick 1: `actor_grew` / `e000000005:9cb1fbc73a5adfb0` / actor `system:lifecycle`
- tick 1: `actor_grew` / `e000000009:e9c4ee79baa197f4` / actor `system:lifecycle`
- tick 1: `actor_grew` / `e000000013:2275be9b2226c8db` / actor `system:lifecycle`
- tick 1: `belief_updated` / `e000000017:3046037b16d55a1d` / actor `p000`
- tick 1: `candidates_generated` / `e000000018:35e926aca47d2c6c` / actor `p000`
- tick 1: `action_settled` / `e000000021:5ad0d8506ed983e4` / actor `p000`
- tick 2: `belief_updated` / `e000000026:e858a7ec05b6dcd3` / actor `p001`
- tick 2: `candidates_generated` / `e000000027:9268c2f6d3e08ac9` / actor `p001`
- tick 2: `action_settled` / `e000000030:5bf03d877cb2e37b` / actor `p001`
- tick 2: `resource_transferred` / `e000000031:0c5f854f06f2ac67` / actor `p001`
- tick 197: `current_q_received` / `e000002512:69168bdca59bc6c0` / actor `p001`
- tick 197: `candidates_generated` / `e000002513:80c79aa68035d77a` / actor `p001`
- tick 197: `action_settled` / `e000002516:aae3c930aabae461` / actor `p001`
- tick 197: `signal_emitted` / `e000002517:268f5d7dc5200660` / actor `p001`
- tick 198: `actor_died` / `e000002523:83768e891e511fa1` / actor `system:lifecycle`
- tick 198: `belief_updated` / `e000002527:50532a066fee0c74` / actor `p007`
- tick 198: `candidates_generated` / `e000002528:0b8747e12fd54e1e` / actor `p007`
- tick 198: `action_settled` / `e000002531:a29d7d5c5431eacc` / actor `p007`
- tick 198: `resource_transferred` / `e000002532:95c73a821c239107` / actor `p007`
- tick 199: `signal_arrived` / `e000002536:e64813a3d275d5b1` / actor `system:channel`
- tick 199: `belief_updated` / `e000002540:5c68bbcd771d77d5` / actor `p008`
- tick 199: `current_q_received` / `e000002541:444a99a6d2864c5d` / actor `p008`
- tick 199: `candidates_generated` / `e000002542:4f63556c304f2aa9` / actor `p008`
- tick 199: `action_settled` / `e000002545:9780965c6c658717` / actor `p008`
- tick 199: `signal_emitted` / `e000002546:2442ac7234433696` / actor `p008`
- tick 200: `actor_died` / `e000002552:985eee49d2558221` / actor `system:lifecycle`
- tick 200: `belief_updated` / `e000002556:96018d0dfa6b1f4d` / actor `p014`
- tick 200: `candidates_generated` / `e000002557:8a0c472f0098f54c` / actor `p014`
- tick 200: `action_settled` / `e000002560:8afb9fdcd4ae74ea` / actor `p014`
- tick 200: `resource_transferred` / `e000002561:790686b38b6dbfa6` / actor `p014`

## Person cases

### p000

At tick 1, a decision boundary opened for p000.
第 196 时刻，居民 01通过已记录的感知方式记录了 5 条实际观察；当前可感知信号是一种可被现场感知的声音、身体或物体信号；可辨认来源是居民 17。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 196 时刻，居民 01根据其观察记录形成了一份私人解释。
At tick 196, p000 updated belief "situation-at:settlement" to {local_accessible_food=0, own_food=0, signal_present=true}.
第 196 时刻，居民 01收到一个当前物理信号；该信号随后只能作为普通候选输入。
第 196 时刻，居民 01为当前情境生成了 4 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 196 时刻，居民 01在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了3 个未选候选的记录。
第 196 时刻，居民 01实际尝试了“发出物理信号”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 196 时刻，居民 01对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 196 时刻，居民 01实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 196, p000 changed stress from 7 to 8.
At tick 197, p000 was recorded dead for reason "accumulated-body-stress".

### p001

At tick 1, p001 changed stage from dependent to capable.
第 197 时刻，居民 02通过已记录的感知方式记录了 5 条实际观察；当前可感知信号是一种可被现场感知的声音、身体或物体信号；可辨认来源是居民 17。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 197 时刻，居民 02根据其观察记录形成了一份私人解释。
At tick 197, p001 updated belief "situation-at:settlement" to {local_accessible_food=0, own_food=0, signal_present=true}.
第 197 时刻，居民 02收到一个当前物理信号；该信号随后只能作为普通候选输入。
第 197 时刻，居民 02为当前情境生成了 4 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 197 时刻，居民 02在当前决策中选择了“一项已记录的物理操作”这一普通候选，同时保留了3 个未选候选的记录。
第 197 时刻，居民 02实际尝试了“发出物理信号”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 197 时刻，居民 02对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 197 时刻，居民 02实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 197, p001 changed stress from 7 to 8.
At tick 198, p001 was recorded dead for reason "accumulated-body-stress".

## Whole-world story

At tick 0, the recorded world began with 20 actors across 5 locations.
At tick 196, p000 changed stress from 7 to 8.
At tick 197, p000 was recorded dead for reason "accumulated-body-stress".
第 197 时刻，一个物理信号到达居民 02；可感知形态是“一种可被现场感知的声音、身体或物体信号”，可辨认来源是居民 17。
第 197 时刻，居民 02对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 197 时刻，居民 02实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 197, p001 changed stress from 7 to 8.
At tick 198, p001 was recorded dead for reason "accumulated-body-stress".
第 198 时刻，居民 08对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 198, 1 units of food moved from acct:p007 to sink:consumed under food_consumption.
At tick 198, p007 changed last_consumed_tick from 148 to 198.
At tick 198, p007 changed stress from 2 to 0.
第 199 时刻，一个物理信号到达居民 09；可感知形态是“一种可被现场感知的声音、身体或物体信号”，可辨认来源是居民 19。
第 199 时刻，居民 09对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 199 时刻，居民 09实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为一种具体现场表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
At tick 199, p008 changed stress from 7 to 8.
At tick 200, p008 was recorded dead for reason "accumulated-body-stress".
第 200 时刻，居民 15对“一项已记录的物理操作”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
At tick 200, 1 units of food moved from env:outpost to acct:p014 under food_relocation.
At tick 200, p014 changed stress from 1 to 2.

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 199,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 21,
    "repeated_multi_actor_operation_group_count": 5,
    "responding_actor_count": 13,
    "signal_linked_chain_count": 96
  },
  "event_count": 2563,
  "movement_count": 0,
  "performance": {},
  "population": {
    "alive": 12,
    "alive_by_stage": {
      "capable": 12
    },
    "birth_event_ids": [],
    "born": 0,
    "dead": 8,
    "death_event_ids": [
      "e000002330:48b4c3895c3ea346",
      "e000002358:bc2436982b07f69a",
      "e000002414:870df666b0842286",
      "e000002442:c046ddd39cc7dcb3",
      "e000002485:7c72bac7e6a38669",
      "e000002506:31368d49936497d3",
      "e000002523:83768e891e511fa1",
      "e000002552:985eee49d2558221"
    ],
    "died": 8,
    "grew": 4,
    "growth_event_ids": [
      "e000000005:9cb1fbc73a5adfb0",
      "e000000009:e9c4ee79baa197f4",
      "e000000013:2275be9b2226c8db",
      "e000000224:6921ce6b074d998a"
    ],
    "initial": 20,
    "total_recorded": 20
  },
  "resource_flow_event_counts": {
    "care": 0,
    "consumption": 52,
    "exchange": 0,
    "loss": 28,
    "other": 11,
    "production": 41
  },
  "tick": 200
}
```

## Invariant checks

- **PASS** `signal-linked-individual-chains` — complete signal-linked chains: 96
- **PASS** `multi-actor-response` — responding actors: 13; multi-actor signals: 21
- **PASS** `macro-pattern-detected` — read-only repeated structures: 23
- **PASS** `detector-off-zero-output` — disabled detector emits no pattern
- **PASS** `detector-does-not-change-input` — enabled and disabled detectors preserve identical input bytes
- **PASS** `label-ablation` — renaming presentation labels changes no detected structure or runtime input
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
