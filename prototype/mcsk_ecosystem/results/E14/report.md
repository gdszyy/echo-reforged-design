# E14 — Support, dissent, strategic compliance, exclusion and dissenting cooperation

Verdict: **PASS**

## Experiment purpose

Actors with event-citable private features and histories can support, oppose or strategically follow the same observed practice; bodies produce exclusion, while a read-only recognizer may certify only a repeated bidirectional recorded interaction boundary.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "interaction_loop": "repeat the same signal-response opportunity; do not prescribe the selected operation",
  "matched_control": "same source contact and response history with a spoken response but no body block",
  "practice": "mine threshold warning",
  "roles_selected_by_profile_predicate": {
    "dissenter": "p004",
    "entrant": "p001",
    "profiles": {
      "p001": {
        "ambiguity_tolerance_u64": 6,
        "choice_seed_u64": 1,
        "copy_precision_u64": 6,
        "effort_sensitivity_u64": 2,
        "response_assertiveness_u64": 4,
        "threshold_caution_u64": 4
      },
      "p002": {
        "ambiguity_tolerance_u64": 6,
        "choice_seed_u64": 2,
        "copy_precision_u64": 5,
        "effort_sensitivity_u64": 8,
        "response_assertiveness_u64": 2,
        "threshold_caution_u64": 4
      },
      "p003": {
        "ambiguity_tolerance_u64": 5,
        "choice_seed_u64": 5,
        "copy_precision_u64": 8,
        "effort_sensitivity_u64": 2,
        "response_assertiveness_u64": 1,
        "threshold_caution_u64": 4
      },
      "p004": {
        "ambiguity_tolerance_u64": 8,
        "choice_seed_u64": 4,
        "copy_precision_u64": 8,
        "effort_sensitivity_u64": 1,
        "response_assertiveness_u64": 7,
        "threshold_caution_u64": 1
      }
    },
    "selection_predicates": {
      "dissenter": "maximum response_assertiveness plus ambiguity_tolerance",
      "entrant": "minimum response_assertiveness plus ambiguity_tolerance among remaining actors",
      "strategic_actor": "maximum effort_sensitivity among remaining actors",
      "supporter": "maximum copy_precision then minimum response_assertiveness"
    },
    "strategic_actor": "p002",
    "supporter": "p003"
  },
  "seed": 20260722
}
```

## Run range

- Primary seed: `20260722`
- Tick range: `0..16`
- Event count: `170`
- Journal digest: `a7d4dd40efe9549482f5022d8ca71fc11d8e229ef80161e54ffa7abf4f4bdf2c`

## Key timeline

- tick 4: `candidates_generated` / `e000000051:2d5984d770bb5112` / actor `p003`
- tick 4: `action_settled` / `e000000054:0122458b11ec6968` / actor `p003`
- tick 4: `signal_emitted` / `e000000055:db5d0ca4f954569f` / actor `p003`
- tick 5: `candidates_generated` / `e000000061:810d54cd132272de` / actor `p004`
- tick 5: `action_settled` / `e000000064:d3d9e3ba8f7064cf` / actor `p004`
- tick 5: `signal_emitted` / `e000000065:dd628d8184924603` / actor `p004`
- tick 6: `candidates_generated` / `e000000071:c474a4f7b36d43cd` / actor `p004`
- tick 6: `action_settled` / `e000000074:b3000b5269fc3608` / actor `p004`
- tick 8: `candidates_generated` / `e000000086:1243ed938e8668fb` / actor `p002`
- tick 8: `action_settled` / `e000000089:67def37caf67e400` / actor `p002`
- tick 9: `candidates_generated` / `e000000096:52453b477c396457` / actor `p001`
- tick 9: `action_settled` / `e000000099:b52d71c1c98afade` / actor `p001`
- tick 9: `signal_emitted` / `e000000100:67e8eee3fcd6262f` / actor `p001`
- tick 10: `candidates_generated` / `e000000106:67e6f93be3d93cdb` / actor `p003`
- tick 10: `action_settled` / `e000000109:1d04a4214750ff80` / actor `p003`
- tick 10: `signal_emitted` / `e000000110:feb390d91c54f753` / actor `p003`
- tick 11: `candidates_generated` / `e000000116:cea4cba0c6e9612e` / actor `p001`
- tick 11: `action_settled` / `e000000119:334e2b3c25391815` / actor `p001`
- tick 11: `signal_emitted` / `e000000120:5bc14280c4513437` / actor `p001`
- tick 12: `candidates_generated` / `e000000126:c5b97b929ad67db5` / actor `p001`
- tick 12: `action_settled` / `e000000129:ae47fb959c030013` / actor `p001`
- tick 13: `candidates_generated` / `e000000135:db2407fe3aa61061` / actor `p001`
- tick 13: `action_settled` / `e000000138:d4ec38ef2b4772e4` / actor `p001`
- tick 13: `signal_emitted` / `e000000139:ef07a75b49a134dc` / actor `p001`
- tick 14: `candidates_generated` / `e000000145:50ddb3eec9342ba6` / actor `p004`
- tick 14: `action_settled` / `e000000148:ca21b6b6c06cb6c0` / actor `p004`
- tick 15: `candidates_generated` / `e000000155:d02345a5f4ddf232` / actor `p001`
- tick 15: `action_settled` / `e000000158:1ba8235f852e90d6` / actor `p001`
- tick 16: `candidates_generated` / `e000000165:934b8e908b1be632` / actor `p001`
- tick 16: `action_settled` / `e000000168:4d06e1aae7160ff6` / actor `p001`

## Person cases

### p001

第 0 时刻，居民 02的初始身体位置记录为矿区，身体位于公共空间。这只是可观察的物理初态。
第 15 时刻，居民 02对“穿过入口进入空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 15 时刻，居民 02通过物理入口矿井木门从空间外进入已开采矿室。这条记录不推断是否获得社会许可。
第 16 时刻，居民 02进入了一次形成普通候选并作出选择的决策时点。
第 16 时刻，居民 02通过观察当前物理情境记录了 2 条实际观察；当前目标为 离开空间：已开采矿室。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 16 时刻，居民 02把当前物理情境解释为离开空间：已开采矿室，记录的不确定度为 1。
第 16 时刻，居民 02私下准备在离开空间：已开采矿室情境中采取一项普通候选行动；准备记录引用了 2 条本人已知事件，响应预期未关联，私人立场未关联。准备不等于选择、尝试或公开支持。
第 16 时刻，居民 02为当前情境生成了 4 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 16 时刻，居民 02在当前决策中选择了“穿过入口离开空间”这一普通候选，同时保留了3 个未选候选的记录。
第 16 时刻，居民 02实际尝试了“穿过入口离开空间”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 16 时刻，居民 02对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 16 时刻，居民 02通过物理入口矿井木门从已开采矿室离开到空间外。这条记录不推断是否获得社会许可。

### p002

第 0 时刻，居民 03的初始身体位置记录为矿区，身体位于公共空间。这只是可观察的物理初态。
第 7 时刻，居民 03将已观察到的具体响应解释为“预期的实际响应为“他人以身体阻拦””。这是解释，不是对未来的保证。
第 7 时刻，居民 03针对已开采矿室首次记录了一项私人响应预期：“预期的实际响应为“他人以身体阻拦””，确信度为 6，依据 1 条已观察事件。预期不是他人知识、承诺或已经发生的响应。
第 8 时刻，居民 03进入了一次形成普通候选并作出选择的决策时点。
第 8 时刻，居民 03通过观察当前物理情境记录了 2 条实际观察；当前目标为 进入空间：已开采矿室。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 8 时刻，居民 03把当前物理情境解释为进入空间：已开采矿室，记录的不确定度为 1。
第 8 时刻，居民 03私下准备在进入空间：已开采矿室情境中遵循本人记住的版本；准备记录引用了 2 条本人已知事件，响应预期已关联，私人立场未关联。准备不等于选择、尝试或公开支持。
第 8 时刻，居民 03为当前情境生成了 6 个普通候选，其中有 1 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 8 时刻，居民 03在当前决策中选择了“发出物理信号”这一普通候选，同时保留了5 个未选候选的记录。
第 8 时刻，居民 03实际尝试了“发出物理信号”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 8 时刻，居民 03对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 8 时刻，居民 03实际作出了“在门槛前敲响警示铃”这一物理信号，用途记录为实践表达，接收目标是居民 02，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 6 时刻，居民 05对“把身体置于通路上”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 6 时刻，居民 05把身体置于矿井木门的访问路径上；当前阻拦者是居民 05。这是可造成硬阻止的身体事实。
第 8 时刻，居民 03对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 8 时刻，居民 03实际作出了“在门槛前敲响警示铃”这一物理信号，用途记录为实践表达，接收目标是居民 02，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 9 时刻，居民 02对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 9 时刻，居民 02实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为对进入请求的回应，接收目标是居民 04，并携带 1 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 10 时刻，居民 04对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 10 时刻，居民 04实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为对进入请求的回应，接收目标是居民 02，并携带 1 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 11 时刻，居民 02对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 11 时刻，居民 02实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为对进入请求的回应，接收目标是居民 04，并携带 1 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 12 时刻，居民 02对“穿过入口进入空间”的尝试结算为被拒绝，物理原因是有人以身体挡住入口。结算只判断物理执行结果，不评价社会正当性。
第 13 时刻，居民 02对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 13 时刻，居民 02实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为物理表达，接收目标是居民 05，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 14 时刻，居民 05对“把身体移出通路”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 14 时刻，居民 05移开了原先阻拦矿井木门的身体。这是可造成硬阻止的身体事实。
第 15 时刻，居民 02对“穿过入口进入空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 15 时刻，居民 02通过物理入口矿井木门从空间外进入已开采矿室。这条记录不推断是否获得社会许可。
第 16 时刻，居民 02对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 16 时刻，居民 02通过物理入口矿井木门从已开采矿室离开到空间外。这条记录不推断是否获得社会许可。

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 11,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 1,
    "repeated_multi_actor_operation_group_count": 1,
    "responding_actor_count": 2,
    "signal_linked_chain_count": 5
  },
  "event_count": 170,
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
  "tick": 16
}
```

## Invariant checks

- **PASS** `support-dissent-and-strategic-branches-use-explicit-private-bases` — supporter=p003/follow; dissenter=p004/oppose; roles came from recorded neutral feature predicates
- **PASS** `strategic-compliance-uses-private-response-expectation` — costly-response branch=follow; signal-only branch=violate
- **PASS** `exclusion-is-produced-by-a-concrete-body` — blocker=p004; entrant=p001; settlement=REJECTED/portal-body-blocked
- **PASS** `dissenter-can-select-release-after-interpreted-request` — the blocker observed and interpreted a concrete request, selected among ordinary candidates, stepped away, and the entrant then crossed and exited
- **PASS** `generic-interaction-loop-produces-complete-bidirectional-chains` — the experiment only repeats a signal-response opportunity; each actor observes the prior signal and independently prepares, generates candidates, selects, settles and emits the next concrete response
- **PASS** `stable-boundary-has-read-only-recognition-certificate` — status=RECOGNIZED; observed={'stable_pair_count': 1, 'boundary_actor_count': 2, 'recorded_interaction_count': 3, 'distinct_tick_count': 3}
- **PASS** `matched-signal-only-response-does-not-exclude` — body response=REJECTED; signal-only response=COMPLETED
- **PASS** `no-preloaded-social-score-drives-the-boundary` — no gratitude, debt, morality, relationship-score or social-score field exists in config or state
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-spoken-response-without-exclusion-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
