# E11 — Detached storage and separation of possession, custody and claim

Verdict: **PASS**

## Experiment purpose

An object stays in its physical container when a prior custodian leaves, while later holding, custody and conflicting actor-local claims change through separate event chains.

## Control design

Variables and variant boundaries are recorded in `manifest.json` and `evidence.json`. Narrative, metrics, detector labels and verdict computation consume settled events read-only and never feed the runtime.

```json
{
  "container": "object:cedar-chest",
  "matched_control": "same operations with the prior custodian remaining in the house",
  "seed": 20260722,
  "stored_object": "object:stored-lantern"
}
```

## Run range

- Primary seed: `20260722`
- Tick range: `0..9`
- Event count: `111`
- Journal digest: `ac632427ac0dd401b1d666eb497c170b002066f7fc370607b656239260ebd10e`

## Key timeline

- tick 1: `candidates_generated` / `e000000036:a2d9eb28237247be` / actor `p007`
- tick 1: `action_settled` / `e000000039:c61d0794801c3820` / actor `p007`
- tick 2: `candidates_generated` / `e000000046:c237ec7052aa93f9` / actor `p007`
- tick 2: `action_settled` / `e000000049:8174420d4da5528e` / actor `p007`
- tick 4: `candidates_generated` / `e000000061:e00944a4c63bbd08` / actor `p007`
- tick 4: `action_settled` / `e000000064:8aa9c71fda6c244b` / actor `p007`
- tick 5: `candidates_generated` / `e000000071:a90fce17bfa93272` / actor `p007`
- tick 5: `action_settled` / `e000000074:87bfc6c606257da8` / actor `p007`
- tick 5: `actor_moved` / `e000000075:bb428d90377a92c9` / actor `p007`
- tick 6: `candidates_generated` / `e000000081:6b5cd38243d60f0a` / actor `p003`
- tick 6: `action_settled` / `e000000084:5a8939c2ad020b3a` / actor `p003`
- tick 8: `candidates_generated` / `e000000096:6cafc5d9424db04f` / actor `p003`
- tick 8: `action_settled` / `e000000099:a4d6985c8a350351` / actor `p003`
- tick 9: `candidates_generated` / `e000000106:de98e9a8bd115768` / actor `p003`
- tick 9: `action_settled` / `e000000109:2af13d783113ba58` / actor `p003`

## Person cases

### p003

第 0 时刻，居民 04的初始身体位置记录为聚居地，身体位于公共空间。这只是可观察的物理初态。
第 8 时刻，居民 04对“拿起并携带物体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 8 时刻，居民 04实际移动了离身存放的铜提灯：从“位于雪松储物箱内部”变为“由居民 04实际携带”；可见的实际持有者从无人变为居民 04。人物视角不据此展开未被观察投影传递的账本保管信息，也不推断权利归属。
第 9 时刻，居民 04进入了一次形成普通候选并作出选择的决策时点。
第 9 时刻，居民 04通过观察当前物理情境记录了 1 条实际观察；当前目标为 归还或重新放置物体：离身存放的铜提灯；目标在身体可及范围内；物理可达性记录为物体在身体可及范围内。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 9 时刻，居民 04把当前物理情境解释为归还或重新放置物体：离身存放的铜提灯，记录的不确定度为 1。
第 9 时刻，居民 04私下准备在归还或重新放置物体：离身存放的铜提灯情境中采取一项普通候选行动；准备记录引用了 1 条本人已知事件，响应预期未关联，私人立场未关联。准备不等于选择、尝试或公开支持。
第 9 时刻，居民 04为当前情境生成了 4 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 9 时刻，居民 04在当前决策中选择了“把所持物体放到可达位置”这一普通候选，同时保留了3 个未选候选的记录。
第 9 时刻，居民 04实际尝试了“把所持物体放到可达位置”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 9 时刻，居民 04对“把所持物体放到可达位置”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 9 时刻，居民 04实际移动了离身存放的铜提灯：从“由居民 04实际携带”变为“位于雪松屋内内部”；可见的实际持有者从居民 04变为无人。人物视角不据此展开未被观察投影传递的账本保管信息，也不推断权利归属。

### p007

第 0 时刻，居民 08的初始身体位置记录为聚居地，身体位于雪松屋内内。这只是可观察的物理初态。
第 4 时刻，居民 08对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 4 时刻，居民 08通过物理入口雪松屋门从雪松屋内离开到空间外。这条记录不推断是否获得社会许可。
第 5 时刻，居民 08进入了一次形成普通候选并作出选择的决策时点。
第 5 时刻，居民 08通过观察当前物理情境记录了 1 条实际观察；当前目标为 移动到另一地点。句子只复述该主体的观察投影，不展开未感知的世界字段。
第 5 时刻，居民 08把当前物理情境解释为移动到另一地点，记录的不确定度为 1。
第 5 时刻，居民 08私下准备在移动到另一地点情境中采取一项普通候选行动；准备记录引用了 1 条本人已知事件，响应预期未关联，私人立场未关联。准备不等于选择、尝试或公开支持。
第 5 时刻，居民 08为当前情境生成了 4 个普通候选，其中有 0 条本人实践记忆参与贡献。候选仍可被选择、修改、反对或忽略。
第 5 时刻，居民 08在当前决策中选择了“沿相邻路径移动身体”这一普通候选，同时保留了3 个未选候选的记录。
第 5 时刻，居民 08实际尝试了“沿相邻路径移动身体”；当时满足物理前置条件。尝试事件不说明其动机或正当性。
第 5 时刻，居民 08对“沿相邻路径移动身体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 5 时刻，居民 08沿实际相邻路径从聚居地移动到田野。这条记录只说明身体位置改变。

## Whole-world story

第 0 时刻，世界开始记录 8 位人物、5 个公共地点、12 件实体物品和2 个可进入空间。后续社会识别只从实际事件链只读产生。
第 0 时刻，矿井木门作为出入口进入世界时的物理状态为：位于矿区；实际保管者为 未指定；质量 0、容量 0；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 0 时刻，矿区红色警示柱作为物理标记进入世界时的物理状态为：位于矿区；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，物品应对炭笔记录作为实物记录进入世界时的物理状态为：位于雪松屋内内部；实际保管者为 未指定；质量 0、容量 0；带有 2 个可见痕迹标记。这条物理记录本身不赋予访问权限。
第 0 时刻，离身存放的铜提灯作为普通物品进入世界时的物理状态为：位于雪松储物箱内部；实际保管者为 居民 08；质量 2、容量 0。这条物理记录本身不赋予访问权限。
第 0 时刻，防水随身袋作为容器进入世界时的物理状态为：由居民 08实际携带；实际保管者为 居民 08；质量 1、容量 5；处于打开状态；物理锁未锁定。这条物理记录本身不赋予访问权限。
第 1 时刻，居民 08对“用匹配钥匙解锁物体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 1 时刻，居民 08把雪松储物箱的物理锁状态从是 改为 否。只有这项物理状态能够直接影响后续可达性。
第 2 时刻，居民 08对“打开物体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 2 时刻，居民 08把雪松储物箱的打开状态从否 改为 是。只有这项物理状态能够直接影响后续可达性。
第 4 时刻，居民 08对“穿过入口离开空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 4 时刻，居民 08通过物理入口雪松屋门从雪松屋内离开到空间外。这条记录不推断是否获得社会许可。
第 5 时刻，居民 08对“沿相邻路径移动身体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 5 时刻，居民 08沿实际相邻路径从聚居地移动到田野。这条记录只说明身体位置改变。
第 6 时刻，居民 04对“穿过入口进入空间”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 6 时刻，居民 04通过物理入口雪松屋门从空间外进入雪松屋内。这条记录不推断是否获得社会许可。
第 8 时刻，居民 04对“拿起并携带物体”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 8 时刻，居民 04实际移动了离身存放的铜提灯：从“位于雪松储物箱内部”变为“由居民 04实际携带”；实际持有者从无人变为居民 04，账本保管者从居民 08变为居民 04。这只陈述物理持有和保管变化。
第 9 时刻，居民 04对“把所持物体放到可达位置”的尝试结算为完成，物理原因是一项已记录的物理条件。结算只判断物理执行结果，不评价社会正当性。
第 9 时刻，居民 04实际移动了离身存放的铜提灯：从“由居民 04实际携带”变为“位于雪松屋内内部”；实际持有者从居民 04变为无人，账本保管者从居民 04变为居民 04。这只陈述物理持有和保管变化。

Every sentence above is emitted by the grounding gate and carries its event IDs and direct causal edges in `evidence.json`.

## Quantitative results

```json
{
  "coordination": {
    "complete_individual_chain_count": 7,
    "confidence_boundary": "Individual counts require explicit observation, candidate, selection, attempt, settlement, and world-effect ancestry; signal-linked counts additionally require an explicit signal ancestor. Shared motive or institution is not inferred.",
    "multi_actor_signal_count": 0,
    "repeated_multi_actor_operation_group_count": 0,
    "responding_actor_count": 0,
    "signal_linked_chain_count": 0
  },
  "event_count": 111,
  "movement_count": 1,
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
  "tick": 9
}
```

## Invariant checks

- **PASS** `detached-storage-persists-while-prior-custodian-is-absent` — body=field; object_context={'location_id': 'settlement', 'space_id': 'space:cedar-house', 'carrier_actor_id': None, 'container_chain': ['object:cedar-chest']}
- **PASS** `physical-object-has-no-owner-permission-field` — physical object fields=['capacity_u64', 'custodian_actor_id', 'display_name', 'key_object_id', 'location', 'locked', 'mark_tokens', 'mass_u64', 'object_id', 'object_kind', 'open', 'trace_medium']
- **PASS** `conflicting-private-claims-coexist` — p007 and p003 retain different actor-scoped versions for the same lantern
- **PASS** `holding-custody-and-claim-are-distinct` — final location={'kind': 'inside_space', 'id': 'space:cedar-house'}; custodian=p003; active holder=None
- **PASS** `claims-neither-grant-nor-prevent-physical-relocation` — take=COMPLETED; placement=COMPLETED
- **PASS** `matched-presence-control-keeps-object-mechanics` — absent body=field; present body space=space:cedar-house
- **PASS** `independent-full-audit` — configured independent event, state, privacy, causality and conservation audit
- **PASS** `variant-prior-custodian-present-independent-full-audit` — matched-control archive passed its own independent event, state, privacy, causality and conservation audit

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
