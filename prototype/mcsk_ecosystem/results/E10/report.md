# E10 — Carried items, permission, violation, return and bodily obstruction

Verdict: **PASS**

## Experiment purpose

Signals can express item permission or refusal, but only settled physical relocation and bodily obstruction change access.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "custodian": "p007",
  "item": "object:carved-keepsake",
  "matched_control": "same history followed by a signal without bodily obstruction",
  "responder": "p004",
  "seed": 20260722,
  "visitor": "p003"
}
```

## Run range

- Primary seed: `20260722`
- Tick range: `0..11`
- Event count: `140`
- Journal digest: `171f1eafafc483015d98d78a8418b267e2ffd401b107c0b14dd4b9b44b8c1b81`

## Key timeline

- tick 1: `candidates_generated` / `e000000036:d18545b5f950e0e6` / actor `p003`
- tick 1: `action_settled` / `e000000039:01162e288f242fe9` / actor `p003`
- tick 2: `candidates_generated` / `e000000046:4acf7c3386bfb9cc` / actor `p003`
- tick 2: `action_settled` / `e000000049:dc2b5f834e29087b` / actor `p003`
- tick 2: `signal_emitted` / `e000000050:05d16410a32f9e2b` / actor `p003`
- tick 3: `candidates_generated` / `e000000056:eeaf6f756bb22545` / actor `p007`
- tick 3: `action_settled` / `e000000059:62f3beee0255b30e` / actor `p007`
- tick 3: `signal_emitted` / `e000000060:f9846982028c3c78` / actor `p007`
- tick 4: `candidates_generated` / `e000000066:da62dd57385edfd2` / actor `p003`
- tick 4: `action_settled` / `e000000069:b24ce497f0b93521` / actor `p003`
- tick 5: `candidates_generated` / `e000000076:c247b7028071041e` / actor `p003`
- tick 5: `action_settled` / `e000000079:b4cf6507d66feb0c` / actor `p003`
- tick 6: `candidates_generated` / `e000000086:34bbaa4fe42f3d61` / actor `p003`
- tick 6: `action_settled` / `e000000089:1403db57ae9925d2` / actor `p003`
- tick 6: `signal_emitted` / `e000000090:0927cfd47fd9f53c` / actor `p003`
- tick 7: `candidates_generated` / `e000000096:5815c063ae4b040a` / actor `p007`
- tick 7: `action_settled` / `e000000099:6964dde8bdd16ae1` / actor `p007`
- tick 7: `signal_emitted` / `e000000100:bd62b7667c3787f6` / actor `p007`
- tick 8: `candidates_generated` / `e000000106:70ff89d21e5efc4f` / actor `p003`
- tick 8: `action_settled` / `e000000109:ae7e95a6306f3a42` / actor `p003`
- tick 9: `candidates_generated` / `e000000116:1d94e029f1e5e26a` / actor `p003`
- tick 9: `action_settled` / `e000000119:b29c1d419214e1fd` / actor `p003`
- tick 10: `candidates_generated` / `e000000126:191e9b14e25a0cf8` / actor `p004`
- tick 10: `action_settled` / `e000000129:7612c49097d8f2f2` / actor `p004`
- tick 11: `candidates_generated` / `e000000136:cbcaf22f6869eb7b` / actor `p003`
- tick 11: `action_settled` / `e000000139:8dc38858f5e0be93` / actor `p003`

## Person cases

### p003

第 0 时刻，居民 04的初始身体位置记录为聚居地，身体位于公共空间。这只是可观察的物理初态。
第 9 时刻，居民 04实际尝试了“把所持物体放到可达位置”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 9 时刻，居民 04对“把所持物体放到可达位置”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 9 时刻，居民 04实际移动了雕刻纪念物：从“由居民 04实际携带”变为“位于防水随身袋内部”；可见的实际持有者从居民 04变为居民 08。人物视角不据此展开未被观察投影传递的账本保管信息，也不推断权利归属。
第 11 时刻，居民 04进入了一次形成普通候选并作出选择的决策时点。
第 11 时刻，居民 04通过观察当前物理情境记录了 1 条实际观察；当前目标为 接触或取放物体：雕刻纪念物；目标不在身体可及范围内；物理可达性记录为有人以身体挡住物品访问路径。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 11 时刻，居民 04把当前物理情境解释为接触或取放物体：雕刻纪念物，记录的不确定度为 1。
第 11 时刻，居民 04私下准备在接触或取放物体：雕刻纪念物情境中采取一项普通候选行动；准备记录引用了 1 条本人已知事件，响应预期未关联，私人立场未关联。准备不等于选择、尝试或公开支持。
第 11 时刻，居民 04为当前情境生成了 4 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 11 时刻，居民 04在当前决策中选择了“拿起并携带物体”这一普通候选，同时保留了3 个未选候选的记录。
第 11 时刻，居民 04实际尝试了“拿起并携带物体”；当时不满足物理前置条件。尝试事件不说明其动机或正当性。
第 11 时刻，居民 04对“拿起并携带物体”的尝试结算为被拒绝，物理原因是有人以身体挡住物品访问路径。结算只判断物理执行结果，不评价社会正当性。

### p004

第 0 时刻，居民 05的初始身体位置记录为聚居地，身体位于雪松屋内内。这只是可观察的物理初态。
记录开始时，居民 05获得了一份由其物理初态直接派生并保持稳定的私人决策特征；这些可追溯特征只描述此人的差异，不构成共享规则或共同真相。
第 10 时刻，居民 05进入了一次形成普通候选并作出选择的决策时点。
第 10 时刻，居民 05通过观察当前物理情境记录了 2 条实际观察；当前目标为 对物体接触作出响应：雕刻纪念物；目标在身体可及范围内；物理可达性记录为物体在身体可及范围内。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 10 时刻，居民 05把当前物理情境解释为对物体接触作出响应：雕刻纪念物，记录的不确定度为 1。
第 10 时刻，居民 05私下准备在对物体接触作出响应：雕刻纪念物情境中公开反对；准备记录引用了 2 条本人已知事件，响应预期未关联，私人立场未关联。准备不等于选择、尝试或公开支持。
第 10 时刻，居民 05为当前情境生成了 5 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 10 时刻，居民 05在当前决策中选择了“把身体置于通路上”这一普通候选，同时保留了4 个未选候选的记录。
第 10 时刻，居民 05实际尝试了“把身体置于通路上”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 10 时刻，居民 05对“把身体置于通路上”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 10 时刻，居民 05把身体置于雕刻纪念物的访问路径上；当前阻拦者是居民 05。这是可造成硬阻止的身体事实。

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 2 时刻，居民 04对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 2 时刻，居民 04实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 08，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 3 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 3 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 04，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 4 时刻，居民 04对“拿起并携带物体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 4 时刻，居民 04实际移动了雕刻纪念物：从“位于防水随身袋内部”变为“由居民 04实际携带”；实际持有者从居民 08变为居民 04，账本保管者从居民 08变为居民 04。这只陈述物理持有和保管变化。
第 5 时刻，居民 04对“把所持物体放到可达位置”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 5 时刻，居民 04实际移动了雕刻纪念物：从“由居民 04实际携带”变为“位于防水随身袋内部”；实际持有者从居民 04变为居民 08，账本保管者从居民 04变为居民 08。这只陈述物理持有和保管变化。
第 6 时刻，居民 04对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 6 时刻，居民 04实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 08，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 7 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 7 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 04，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 8 时刻，居民 04对“拿起并携带物体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 8 时刻，居民 04实际移动了雕刻纪念物：从“位于防水随身袋内部”变为“由居民 04实际携带”；实际持有者从居民 08变为居民 04，账本保管者从居民 08变为居民 04。这只陈述物理持有和保管变化。
第 9 时刻，居民 04对“把所持物体放到可达位置”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 9 时刻，居民 04实际移动了雕刻纪念物：从“由居民 04实际携带”变为“位于防水随身袋内部”；实际持有者从居民 04变为居民 08，账本保管者从居民 04变为居民 08。这只陈述物理持有和保管变化。
第 10 时刻，居民 05对“把身体置于通路上”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 10 时刻，居民 05把身体置于雕刻纪念物的访问路径上；当前阻拦者是居民 05。这是可造成硬阻止的身体事实。
第 11 时刻，居民 04对“拿起并携带物体”的尝试结算为被拒绝，物理原因是有人以身体挡住物品访问路径。结算只判断物理执行结果，不评价社会正当性。

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 10,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 1,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 4
  },
  "event_count": 140,
  "movement_count": 0,
  "performance": {},
  "population": {
    "alive": 8,
    "alive_by_stage": {
      "capable": 6,
      "dependent": 2
    },
    "birth_event_ids": [],
    "born": 0,
    "dead": 0,
    "death_event_ids": [],
    "died": 0,
    "grew": 0,
    "growth_event_ids": [],
    "initial": 8,
    "total_recorded": 8
  },
  "resource_flow_event_counts": {
    "care": 0,
    "consumption": 0,
    "exchange": 0,
    "loss": 0,
    "other": 0,
    "production": 0
  },
  "tick": 11
}
```

## Invariant checks

- **PASS** `item-request-and-permission-are-concrete-signals` — request and both responses are neutral-form local signals whose visible traces, rather than physical_form labels, carry the evidence
- **PASS** `item-signals-enter-private-interpretation-before-action` — request reaches the responder interpretation; encouraging/discouraging responses reach the visitor interpretation and preparation before access
- **PASS** `permitted-item-access-settles-physically` — settlement=COMPLETED; holder=p003
- **PASS** `refusal-signal-does-not-create-air-wall` — access after observed refusal settled COMPLETED for reason object-reachable-and-capacity-available
- **PASS** `return-is-a-real-relocation` — returned location={'kind': 'inside_object', 'id': 'object:travelling-bag'}
- **PASS** `body-response-physically-blocks-later-access` — blocker=p004; settlement=REJECTED/body-blocked
- **PASS** `matched-signal-only-control-remains-accessible` — matched prefix equal; body response=REJECTED; signal-only response=COMPLETED
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-signal-without-body-obstruction-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
