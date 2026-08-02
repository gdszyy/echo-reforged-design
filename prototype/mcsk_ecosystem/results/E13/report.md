# E13 — Generic practice transmission, wrong copying and revision

Verdict: **PASS**

## Experiment purpose

A non-property mine-entry warning propagates only through observed traces or demonstrations into actor-local memories and ordinary candidates; absent contact, no memory candidate exists.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "matched_control": "identical seed, complete initial state and journal, physical conditions, all actor profiles and external schedule; the sole treatment assignment toggles direct source contact",
  "practice_carrier": "object:mine-warning-mark",
  "practice_cue": "space_entry:space:mine-chamber",
  "roles_selected_by_profile_predicate": {
    "critic": "p004",
    "learner": "p005",
    "literal_actor": "p000",
    "profiles": {
      "p000": {
        "ambiguity_tolerance_u64": 6,
        "choice_seed_u64": 8,
        "copy_precision_u64": 5,
        "effort_sensitivity_u64": 5,
        "response_assertiveness_u64": 8,
        "threshold_caution_u64": 8
      },
      "p004": {
        "ambiguity_tolerance_u64": 8,
        "choice_seed_u64": 4,
        "copy_precision_u64": 8,
        "effort_sensitivity_u64": 1,
        "response_assertiveness_u64": 7,
        "threshold_caution_u64": 1
      },
      "p005": {
        "ambiguity_tolerance_u64": 3,
        "choice_seed_u64": 1,
        "copy_precision_u64": 4,
        "effort_sensitivity_u64": 6,
        "response_assertiveness_u64": 7,
        "threshold_caution_u64": 4
      }
    },
    "selection_predicates": {
      "critic": "unique maximum (response_assertiveness plus ambiguity_tolerance, full explicit profile tuple); fail on a full-score tie",
      "learner": "unique minimum (copy_precision, negative effort_sensitivity, full explicit profile tuple); fail on a full-score tie",
      "literal_actor": "copy_precision >= 5, then unique maximum (threshold_caution, full explicit profile tuple); fail on a full-score tie"
    }
  },
  "seed": 20260722
}
```

## Run range

- Primary seed: `20260722`
- Tick range: `0..7`
- Event count: `80`
- Journal digest: `0e67507fca938385790c149e1c07a057a3c81315913a4385a5c80905312114ec`

## Key timeline

- tick 2: `candidates_generated` / `e000000041:f59fc47419a0c4f9` / actor `p005`
- tick 2: `action_settled` / `e000000044:be92a1ea22f7baa6` / actor `p005`
- tick 2: `signal_emitted` / `e000000045:d9433365fbd21c91` / actor `p005`
- tick 5: `candidates_generated` / `e000000060:1d6284f97af0d6e8` / actor `p004`
- tick 5: `action_settled` / `e000000063:f25615be72175941` / actor `p004`
- tick 5: `signal_emitted` / `e000000064:9d8dc174e0994e22` / actor `p004`
- tick 7: `candidates_generated` / `e000000075:f91dd1035bcc15bb` / actor `p005`
- tick 7: `action_settled` / `e000000078:eb18aebf198e424f` / actor `p005`
- tick 7: `signal_emitted` / `e000000079:dac53e338946b9b8` / actor `p005`

## Person cases

### p000

第 0 时刻，居民 01的初始身体位置记录为矿区，身体位于公共空间。这只是可观察的物理初态。
记录开始时，居民 01获得了一份由其物理初态直接派生并保持稳定的私人决策特征；这些可追溯特征只描述此人的差异，不构成共享规则或共同真相。

### p004

第 0 时刻，居民 05的初始身体位置记录为矿区，身体位于公共空间。这只是可观察的物理初态。
第 4 时刻，居民 05把刚才观察到的来源解释为一个私人实践片段：情境是进入空间：已开采矿室，拟复用的普通操作是发出物理信号，本人形成的是按当时理解照原样复制。这是居民 05的解释，不是全体共享规则。
第 4 时刻，居民 05在私人记忆中首次保留一条实践片段：来源是物理标记，情境是进入空间：已开采矿室，可贡献的普通操作为 发出物理信号，确信度记录为 4。该记忆只属于居民 05，不会自动强制选择。
第 5 时刻，居民 05进入了一次形成普通候选并作出选择的决策时点。
第 5 时刻，居民 05通过观察当前物理情境记录了 3 条实际观察；当前目标为 回应物理信号：已开采矿室；当前可感知信号是在门槛前敲出一次长铃声；可辨认来源是居民 06。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 5 时刻，居民 05把当前物理情境解释为回应物理信号：已开采矿室，记录的不确定度为 1。
第 5 时刻，居民 05私下准备在回应物理信号：已开采矿室情境中公开反对；准备记录引用了 3 条本人已知事件，响应预期未关联，私人立场未关联。准备不等于选择、尝试或公开支持。
第 5 时刻，居民 05为当前情境生成了 8 个普通候选，其中有 1 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 5 时刻，居民 05在当前决策中选择了“发出物理信号”这一普通候选，同时保留了7 个未选候选的记录。
第 5 时刻，居民 05实际尝试了“发出物理信号”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 5 时刻，居民 05对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 5 时刻，居民 05实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为具体回应，接收目标是居民 06，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 0 时刻，已开采矿室被记录在矿区，实际出入口是矿井木门，物理容量为 8。这条公开初态不列出空间内人物。这条空间记录不声明任何主体拥有排他权。
第 0 时刻，雕刻纪念物作为普通物品进入世界时的物理状态为：位于防水随身袋内部；实际保管者为 居民 08；质量 1、容量 0。这条物理记录本身不赋予访问权限。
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
第 2 时刻，居民 06对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 2 时刻，居民 06实际作出了“在门槛前敲出一次长铃声”这一物理信号，用途记录为实践表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 5 时刻，居民 05对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 5 时刻，居民 05实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为具体回应，接收目标是居民 06，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 7 时刻，居民 06对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 7 时刻，居民 06实际作出了“在门槛前敲响警示铃”这一物理信号，用途记录为实践表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。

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
    "signal_linked_chain_count": 2
  },
  "event_count": 80,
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

- **PASS** `generic-practice-chain-has-causal-parents` — physical marker -> observation -> interpretation -> private memory -> candidates -> selection -> attempt -> settlement -> observable signal -> another actor observation are directly linked
- **PASS** `practice-memory-is-an-ordinary-candidate-source` — candidate count=6; selected mode=follow
- **PASS** `wrong-copy-is-expressed-then-revised` — first=one-long-ring-threshold-bell; repeat-applied=False; revised=ring-threshold-bell
- **PASS** `other-actor-can-oppose-from-visible-conflict-and-private-state` — p004 observed the copied practice and emitted opposition; p002 then observed that causally descended response and revised the same-source memory with the response as a direct parent
- **PASS** `response-content-not-parent-topology-determines-revision` — a causally linked but content-compatible response remains a direct observed fact and does not restore the source form
- **PASS** `informed-and-uninformed-pair-differs-only-through-source-contact` — complete initial/config/physical/profile/journal and external schedule field diffs are empty; informed=follow; uninformed=ask; all treatment decisions descend from contact=True
- **PASS** `paired-journal-and-private-diffs-are-contact-scoped` — shared journal field diffs=0; treatment-only contact events=4; post-contact differing events=6; normalized private field diffs=40
- **PASS** `transmission-does-not-write-shared-rule-truth` — learning, opposition and revision changed private/event records and emitted signals without a shared rule or consensus state
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-literal-copy-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit
- **PASS** `variant-no-transmission-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit
- **PASS** `variant-non-corrective-response-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
