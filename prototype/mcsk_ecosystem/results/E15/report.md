# E15 — Read-only recognition, grounded narrative, privacy and first-break inputs

Verdict: **PASS**

## Experiment purpose

Civilization recognition and narrative consume settled actor/world evidence without feeding back into choices; private views omit foreign versions, unsupported prose fails closed, and diagnostics receive explicit first-break expectations.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "diagnostic_consumer_enabled": true,
  "matched_control": "identical run with all read-only consumers disabled",
  "recognizer_consumer_enabled": true,
  "required_first_break_codes": [
    "NO_WORLD_OBJECT",
    "NO_ACCESS_AFFORDANCE",
    "NOT_OBSERVED",
    "NOT_INTERPRETED",
    "NOT_RETAINED",
    "NO_CANDIDATE",
    "NOT_SELECTED",
    "ATTEMPT_FAILED",
    "NO_SOCIAL_RESPONSE",
    "PATTERN_NOT_RECOGNIZED",
    "NARRATIVE_REJECTED",
    "UI_NOT_RENDERED"
  ],
  "roles_selected_by_physical_state_and_profile_predicate": {
    "critic": "p004",
    "custodian": "p007",
    "ignored_actor": "p002",
    "learner": "p005",
    "profiles": {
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
      },
      "p005": {
        "ambiguity_tolerance_u64": 3,
        "choice_seed_u64": 1,
        "copy_precision_u64": 4,
        "effort_sensitivity_u64": 6,
        "response_assertiveness_u64": 7,
        "threshold_caution_u64": 4
      },
      "p007": {
        "ambiguity_tolerance_u64": 4,
        "choice_seed_u64": 8,
        "copy_precision_u64": 8,
        "effort_sensitivity_u64": 3,
        "response_assertiveness_u64": 8,
        "threshold_caution_u64": 3
      }
    },
    "selection_predicates": {
      "critic": "maximum response_assertiveness plus ambiguity_tolerance among remaining actors",
      "custodian": "initial physical custodian of the cedar chest",
      "ignored_actor": "maximum effort_sensitivity among remaining actors",
      "learner": "minimum copy_precision then maximum effort_sensitivity among remaining actors",
      "visitor": "maximum copy_precision then minimum response_assertiveness among remaining actors"
    },
    "visitor": "p003"
  },
  "seed": 20260722
}
```

## Run range

- Primary seed: `20260722`
- Tick range: `0..40`
- Event count: `382`
- Journal digest: `df705141dbf3f851fe57cd20240c9cad4eae0bd8b85e3aa898557c59a40668f4`

## Key timeline

- tick 1: `candidates_generated` / `e000000036:3667f1abac6b5ce6` / actor `p007`
- tick 1: `action_settled` / `e000000039:3db7aa5dce557c17` / actor `p007`
- tick 2: `candidates_generated` / `e000000046:f14560d60e9f76da` / actor `p007`
- tick 2: `action_settled` / `e000000049:1ddfcc0027470360` / actor `p007`
- tick 4: `candidates_generated` / `e000000061:762538744d243091` / actor `p003`
- tick 4: `action_settled` / `e000000064:7f946fca037da0f8` / actor `p003`
- tick 6: `candidates_generated` / `e000000076:ca5f2764347dbe14` / actor `p003`
- tick 6: `action_settled` / `e000000079:93d3ee0f2309fde8` / actor `p003`
- tick 7: `candidates_generated` / `e000000086:51223f4e60c01c1b` / actor `p003`
- tick 7: `action_settled` / `e000000089:75b81a4e95d9c66d` / actor `p003`
- tick 33: `candidates_generated` / `e000000308:5ce513dc5b8563e1` / actor `p003`
- tick 33: `action_settled` / `e000000311:161116d8e038ddca` / actor `p003`
- tick 34: `candidates_generated` / `e000000318:5b67a899a309a004` / actor `p003`
- tick 34: `action_settled` / `e000000321:2430fda789fd8f70` / actor `p003`
- tick 35: `candidates_generated` / `e000000328:c50b4e9fbc48059f` / actor `p004`
- tick 35: `action_settled` / `e000000331:c997d0da2b128016` / actor `p004`
- tick 36: `candidates_generated` / `e000000338:393bfa5c3fbbcb86` / actor `p003`
- tick 36: `action_settled` / `e000000341:c59f8b91d19df278` / actor `p003`
- tick 37: `candidates_generated` / `e000000347:d43acbcf165b475f` / actor `p004`
- tick 37: `action_settled` / `e000000350:2866097b33506822` / actor `p004`
- tick 37: `signal_emitted` / `e000000351:850ecddfbc43c122` / actor `p004`
- tick 38: `candidates_generated` / `e000000357:cc89460044d214a4` / actor `p007`
- tick 38: `action_settled` / `e000000360:4dd53a697e439108` / actor `p007`
- tick 38: `signal_emitted` / `e000000361:956d5870bebf401c` / actor `p007`
- tick 39: `candidates_generated` / `e000000367:bf284d22d4a2f250` / actor `p004`
- tick 39: `action_settled` / `e000000370:b679430a9b0cc066` / actor `p004`
- tick 39: `signal_emitted` / `e000000371:ce9e5d4ad71cafe7` / actor `p004`
- tick 40: `candidates_generated` / `e000000377:251515b1b4a9f799` / actor `p007`
- tick 40: `action_settled` / `e000000380:30e20e05070e033a` / actor `p007`
- tick 40: `signal_emitted` / `e000000381:d5e40088364664eb` / actor `p007`

## Person cases

### p002

第 0 时刻，居民 03的初始身体位置记录为聚居地，身体位于公共空间。这只是可观察的物理初态。
第 22 时刻，居民 03把刚才观察到的来源解释为一个私人实践片段：情境是进入空间：已开采矿室，拟复用的普通操作是发出物理信号，本人形成的是按当时理解照原样复制。这是居民 03的解释，不是全体共享规则。
第 22 时刻，居民 03在私人记忆中首次保留一条实践片段：来源是物理标记，情境是进入空间：已开采矿室，可贡献的普通操作为 发出物理信号，确信度记录为 4。该记忆只属于居民 03，不会自动强制选择。
第 23 时刻，居民 03进入了一次形成普通候选并作出选择的决策时点。
第 23 时刻，居民 03通过观察当前物理情境记录了 2 条实际观察；当前目标为 进入空间：已开采矿室。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 23 时刻，居民 03把当前物理情境解释为进入空间：已开采矿室，记录的不确定度为 1。
第 23 时刻，居民 03私下准备在进入空间：已开采矿室情境中遵循本人记住的版本；准备记录引用了 2 条本人已知事件，响应预期未关联，私人立场未关联。准备不等于选择、尝试或公开支持。
第 23 时刻，居民 03为当前情境生成了 6 个普通候选，其中有 1 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 23 时刻，居民 03在当前决策中选择了“发出物理信号”这一普通候选，同时保留了5 个未选候选的记录。
第 23 时刻，居民 03实际尝试了“发出物理信号”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 23 时刻，居民 03对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 23 时刻，居民 03实际作出了“在门槛前敲响警示铃”这一物理信号，用途记录为实践表达，接收目标是现场未指定接收者，并携带 0 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。

### p003

第 0 时刻，居民 04的初始身体位置记录为聚居地，身体位于公共空间。这只是可观察的物理初态。
第 34 时刻，居民 04实际尝试了“穿过入口离开空间”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 34 时刻，居民 04对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 34 时刻，居民 04通过物理入口矿井木门从已开采矿室离开到空间外。这条记录不推断是否获得社会许可。
第 36 时刻，居民 04进入了一次形成普通候选并作出选择的决策时点。
第 36 时刻，居民 04通过观察当前物理情境记录了 2 条实际观察；当前目标为 进入空间：已开采矿室。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 36 时刻，居民 04把当前物理情境解释为进入空间：已开采矿室，记录的不确定度为 1。
第 36 时刻，居民 04私下准备在进入空间：已开采矿室情境中采取一项普通候选行动；准备记录引用了 2 条本人已知事件，响应预期未关联，私人立场未关联。准备不等于选择、尝试或公开支持。
第 36 时刻，居民 04为当前情境生成了 4 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 36 时刻，居民 04在当前决策中选择了“穿过入口进入空间”这一普通候选，同时保留了3 个未选候选的记录。
第 36 时刻，居民 04实际尝试了“穿过入口进入空间”；当时不满足物理前置条件。尝试事件不说明其动机或正当性。
第 36 时刻，居民 04对“穿过入口进入空间”的尝试结算为被拒绝，物理原因是有人以身体挡住入口。结算只判断物理执行结果，不评价社会正当性。

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 30 时刻，居民 04沿实际相邻路径从聚居地移动到矿区。这条记录只说明身体位置改变。
第 31 时刻，居民 04对“穿过入口进入空间”的尝试结算为被拒绝，物理原因是有人以身体挡住入口。结算只判断物理执行结果，不评价社会正当性。
第 32 时刻，居民 05对“把身体移出通路”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 32 时刻，居民 05移开了原先阻拦矿井木门的身体。这是可造成硬阻止的身体事实。
第 33 时刻，居民 04对“穿过入口进入空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 33 时刻，居民 04通过物理入口矿井木门从空间外进入已开采矿室。这条记录不推断是否获得社会许可。
第 34 时刻，居民 04对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 34 时刻，居民 04通过物理入口矿井木门从已开采矿室离开到空间外。这条记录不推断是否获得社会许可。
第 35 时刻，居民 05对“把身体置于通路上”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 35 时刻，居民 05把身体置于矿井木门的访问路径上；当前阻拦者是居民 05。这是可造成硬阻止的身体事实。
第 36 时刻，居民 04对“穿过入口进入空间”的尝试结算为被拒绝，物理原因是有人以身体挡住入口。结算只判断物理执行结果，不评价社会正当性。
第 37 时刻，居民 05对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 37 时刻，居民 05实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为实践表达，接收目标是居民 08，并携带 2 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 38 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 38 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为具体回应，接收目标是居民 05，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 39 时刻，居民 05对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 39 时刻，居民 05实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为具体回应，接收目标是居民 08，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。
第 40 时刻，居民 08对“发出物理信号”的尝试结算为完成，物理原因是执行所需的物理条件满足。结算只判断物理执行结果，不评价社会正当性。
第 40 时刻，居民 08实际作出了“一种可被现场感知的声音、身体或物体信号”这一物理信号，用途记录为具体回应，接收目标是居民 05，并携带 3 个可见痕迹标记。此句只确认公开表达发生，不把它扩展为群体共识。

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 28,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 3,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 6
  },
  "event_count": 382,
  "movement_count": 4,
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
  "tick": 40
}
```

## Invariant checks

- **PASS** `civilization-observer-is-read-only-and-drillable` — summary evidence=170; digest unchanged=True; state unchanged=True
- **PASS** `subject-private-projection-does-not-leak-other-claims` — p003 own claim visible=True; leaked to p007=False
- **PASS** `natural-language-claims-remain-evidence-valid` — world sentences=82; p003 sentences=97
- **PASS** `natural-language-hides-runtime-identifiers` — primary prose uses human names for people, objects, spaces, actions and physical reasons while IDs remain in evidence fields
- **PASS** `desktop-and-mobile-browser-receipts-bind-sentences-to-clicked-evidence` — the independent browser artifact must pass the diagnostic's exact desktop/mobile sentence, button, click and drilldown checks; source inspection alone is rejected
- **PASS** `unsupported-narrative-is-rejected` — claim text or provenance does not match its recorded evidence: e000000000:275a5baad4cdfec5
- **PASS** `diagnostic-input-covers-required-first-break-vocabulary` — runtime registry matches all 12 required codes; concrete diagnostic inputs=13
- **PASS** `read-only-consumers-cannot-change-runtime` — enabling observer, narrative, recognizer and diagnostic reads on one run leaves event bytes, final state and actor selection identical to the untouched repeat
- **PASS** `installed-recognizer-is-read-only-and-evidence-bearing` — succeeded=True; read_only=True; recognized=5/5; cited events=113
- **PASS** `installed-diagnostics-report-the-first-evidenced-break-read-only` — expected/observed=[('missing-object', 'NO_WORLD_OBJECT', 'NO_WORLD_OBJECT'), ('world-object-without-seeded-affordance', 'NO_ACCESS_AFFORDANCE', 'NO_ACCESS_AFFORDANCE'), ('unobserved-existing-practice', 'NOT_OBSERVED', 'NOT_OBSERVED'), ('observed-but-not-interpreted', 'NOT_INTERPRETED', 'NOT_INTERPRETED'), ('interpreted-but-not-retained', 'NOT_RETAINED', 'NOT_RETAINED'), ('retained-without-candidates', 'NO_CANDIDATE', 'NO_CANDIDATE'), ('candidate-generated-not-selected', 'NOT_SELECTED', 'NOT_SELECTED'), ('selected-not-attempted', 'ATTEMPT_FAILED', 'ATTEMPT_FAILED'), ('completed-action-without-other-response', 'NO_SOCIAL_RESPONSE', 'NO_SOCIAL_RESPONSE'), ('recognized-chain-with-rejected-narrative', 'NARRATIVE_REJECTED', 'NARRATIVE_REJECTED'), ('accepted-narrative-without-rendered-links', 'UI_NOT_RENDERED', 'UI_NOT_RENDERED'), ('recognizer-disabled', 'PATTERN_NOT_RECOGNIZED', 'PATTERN_NOT_RECOGNIZED'), ('complete-evidence-chain', None, None)]
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-read-only-consumers-disabled-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
