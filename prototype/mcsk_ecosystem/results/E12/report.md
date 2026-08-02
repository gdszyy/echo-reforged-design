# E12 — Private residence, interpreted visitor signals, social restraint and hard limits

Verdict: **PASS**

## Experiment purpose

Concrete threshold signals can be interpreted as encouraging or discouraging without becoming an air wall: one actor stays out, another enters through the same open path, while a lock and full capacity remain independent hard limits.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "matched_controls": [
    "encouraging/open",
    "discouraging/open/contrary",
    "discouraging/physically-locked",
    "capacity-full"
  ],
  "responder": "p007",
  "seed": 20260722,
  "space": "space:cedar-house",
  "visitors_selected_by_profile_predicate": {
    "host": "p007",
    "intruding": "p004",
    "restrained": "p006",
    "visitor": "p006"
  }
}
```

## Run range

- Primary seed: `20260722`
- Tick range: `0..7`
- Event count: `81`
- Journal digest: `4284d49865d77ef2b88396915b25d4d51d9a9f5d2c55a74e183bde466d2f2fb9`

## Key timeline

- tick 1: `candidates_generated` / `e000000036:9505d627326b981a` / actor `p007`
- tick 1: `action_settled` / `e000000039:66a0720b15eede5a` / actor `p007`
- tick 2: `candidates_generated` / `e000000046:54bf7bc6c941c149` / actor `p006`
- tick 2: `action_settled` / `e000000049:cef1d2fd4363faba` / actor `p006`
- tick 2: `signal_emitted` / `e000000050:6131d2fbe92e8ca9` / actor `p006`
- tick 3: `candidates_generated` / `e000000056:a071ea83de4769e6` / actor `p007`
- tick 3: `action_settled` / `e000000059:cd028e82a2b5c171` / actor `p007`
- tick 3: `signal_emitted` / `e000000060:f86e71d50661eb69` / actor `p007`
- tick 6: `candidates_generated` / `e000000068:413eaeac0e669064` / actor `p006`
- tick 6: `action_settled` / `e000000071:f4fb00d5b468535a` / actor `p006`
- tick 7: `candidates_generated` / `e000000077:215dedd1e8855540` / actor `p006`
- tick 7: `action_settled` / `e000000080:0fe1c8211ca4b7f8` / actor `p006`

## Person cases

### p004

第 0 时刻，居民 05的初始身体位置记录为聚居地，身体位于公共空间。这只是可观察的物理初态。
记录开始时，居民 05获得了一份由其物理初态直接派生并保持稳定的私人决策特征；这些可追溯特征只描述此人的差异，不构成共享规则或共同真相。

### p006

第 0 时刻，居民 07的初始身体位置记录为聚居地，身体位于公共空间。这只是可观察的物理初态。
第 6 时刻，居民 07在当前决策中选择了“留在原位”这一普通候选，同时保留了3 个未选候选的记录。
第 6 时刻，居民 07实际尝试了“留在原位”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 6 时刻，居民 07对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 7 时刻，居民 07进入了一次形成普通候选并作出选择的决策时点。
第 7 时刻，居民 07通过观察当前物理情境记录了 2 条实际观察；当前目标为 离开空间：雪松屋内。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 7 时刻，居民 07把当前物理情境解释为离开空间：雪松屋内，记录的不确定度为 1。
第 7 时刻，居民 07私下准备在离开空间：雪松屋内情境中采取一项普通候选行动；准备记录引用了 2 条本人已知事件，响应预期未关联，私人立场未关联。准备不等于选择、尝试或公开支持。
第 7 时刻，居民 07为当前情境生成了 4 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 7 时刻，居民 07在当前决策中选择了“穿过入口离开空间”这一普通候选，同时保留了3 个未选候选的记录。
第 7 时刻，居民 07实际尝试了“穿过入口离开空间”；当时不满足物理前置条件。尝试事件不说明其动机或正当性。
第 7 时刻，居民 07对“穿过入口离开空间”的尝试结算为被拒绝，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 0 时刻，雪松储物箱作为容器进入世界时的物理状态为：位于雪松屋内内部；实际保管者为 居民 08；质量 4、容量 12；处于关闭状态；物理锁已锁定。这条物理记录本身不赋予访问权限。
第 0 时刻，雪松屋门作为出入口进入世界时的物理状态为：位于聚居地；实际保管者为 未指定；质量 0、容量 0；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 0 时刻，雪松屋门钥匙作为普通物品进入世界时的物理状态为：由居民 08实际携带；实际保管者为 居民 08；质量 1、容量 0。这条物理记录本身不赋予访问权限。
第 0 时刻，住处出入记录作为实物记录进入世界时的物理状态为：位于聚居地；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，手绘保管提示作为实物记录进入世界时的物理状态为：位于雪松屋内内部；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，矿区门槛警示铃作为固定设施进入世界时的物理状态为：位于矿区；实际保管者为 未指定；质量 0、容量 0。这条物理记录本身不赋予访问权限。
第 0 时刻，矿井木门作为出入口进入世界时的物理状态为：位于矿区；实际保管者为 未指定；质量 0、容量 0；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 0 时刻，矿区红色警示柱作为物理标记进入世界时的物理状态为：位于矿区；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，物品应对炭笔记录作为实物记录进入世界时的物理状态为：位于雪松屋内内部；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，离身存放的铜提灯作为普通物品进入世界时的物理状态为：位于雪松储物箱内部；实际保管者为 居民 08；质量 2、容量 0。这条物理记录本身不赋予访问权限。
第 0 时刻，防水随身袋作为容器进入世界时的物理状态为：由居民 08实际携带；实际保管者为 居民 08；质量 1、容量 5；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 1 时刻，居民 08对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 1 时刻，居民 08通过物理入口雪松屋门从雪松屋内离开到空间外。这条记录不推断是否获得社会许可。
第 2 时刻，居民 07对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 2 时刻，居民 07实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 08，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 3 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 3 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 07，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 6 时刻，居民 07对“留在原位”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 7 时刻，居民 07对“穿过入口离开空间”的尝试结算为被拒绝，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 3,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 1,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 1
  },
  "event_count": 81,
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
  "tick": 7
}
```

## Invariant checks

- **PASS** `private-space-has-real-portal-and-shared-occupancy` — initial occupants=['p000', 'p007']; portal=object:cedar-door
- **PASS** `entry-request-and-response-are-interpreted-signals` — request and response each cross sender decision, physical signal, receiver observation and actor-private interpretation
- **PASS** `same-open-path-can-produce-social-restraint` — mode=comply; settlement=COMPLETED; occupants=['p000']
- **PASS** `same-discouraging-signal-can-be-violated` — restrained=comply; contrary=violate; shared portal state=open/unlocked
- **PASS** `encouraging-response-is-followed-by-entry` — entry=COMPLETED/direct; portal matches restraint branch
- **PASS** `matched-physical-lock-branch-rejects-entry` — locked=True; settlement=REJECTED/portal-physically-locked
- **PASS** `space-capacity-remains-a-distinct-hard-limit` — occupants=['p000', 'p001', 'p002', 'p007']; settlement=REJECTED/space-capacity-insufficient
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-capacity-full-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit
- **PASS** `variant-discouraging-signal-physically-locked-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit
- **PASS** `variant-discouraging-signal-violated-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit
- **PASS** `variant-encouraging-signal-unlocked-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
