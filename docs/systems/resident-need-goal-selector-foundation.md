# 居民 Need、Goal 与情境化选择参考切片

> 状态：`CURRENT / PACKET 4A M4A REFERENCE VERIFIED / STOP REACHED / M4B NOT AUTHORIZED`
> 日期：2026-08-05
> 对应请求：[REQ-20260804-resident-agency-system](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260804-resident-agency-system.md)
> 上游合同：[正式产品/系统合同](./resident-agency-system-diagnosis.md)、[M2 状态/事件基础](./resident-action-state-event-foundation.md)、[M3A 身体稳态](./resident-body-homeostasis-foundation.md)、[M3B 最小生态/资源](./resident-ecology-resource-foundation.md)

## 2026-08-07 验收修复补充：致死窗口抢占

当前 parent-v13 验收候选把 `time_to_harm_ticks <= emergency_horizon_ticks` 的 Need 作为可审计的致死窗口。Goal transition 在已阻塞与未阻塞 Need 的同一集合中，先按最短伤害窗口、再按冻结的 domain context order 选择紧急域；该紧急 Goal 可以暂停较长窗口的 injury、thermal 或 rest Goal，即使它自己当前因缺少已知 affordance 而 blocked，也必须保持 active 以暴露真实缺口。非紧急 blocked Goal 仍沿用原替换规则。

这不是 Maslow 层级、总 utility、actor 特判或“直接给动作答案”。当前八人 calibration 基线中，p000、p001、p005 在 hydration 伤害窗口 3/2/1 时已切到 hydration；UI trace-v3 又发现 p004/p007 的成人 persistence 曾把 hard emergency horizon 从 3 缩成 2。人格调节现已被 base horizon 硬下限约束，两人在 Step 33 hydration harm=3 时均 `resumed/active`，长期 thermal Goal 暂停。居民仍可能因为没有年龄适当、本人有来源的饮水知识而只剩 `remain`；该剩余现象属于待 Owner 校准闸门确认的 `CALIBRATION_ONLY` 内容/覆盖缺口，不能用 selector 参数、无限资源或 UI 文案掩盖。

## 1. 结论与证据边界

Packet 4A 已实现独立 opt-in 的 Python reference 路径：

`config-v7 → state-v7 → event-v5 → mcsk-resident-action-evidence-v4`

它把 live 居民的私有决策准备链扩展为：

`身体通道 → NeedSignal → Goal transition → 本人知识候选 → 主体已知可行性 → 情境化偏序 → selection → attempt → single resolver → settle`

这证明最小生存夹具中的行动和等待可以被具名解释，且需求变化首先进入 Need/Goal/候选，不只改变 UI。它不证明参数已被产品接受，不是 Godot production，不是公开 read-v2/API/UI，也不授权人格、通用学习、关系、暴力、领导、宗教或社会层。M4B 未授权。

旧 `config-v1—v6`、`mcsk-game-read-v1`、已发布 config-v3 live session 和历史 fixture 语义保持不变；v7 不 downcast 为旧版本。

## 2. 冻结接口

| 层 | 输入 | 输出 | 关键约束 |
| --- | --- | --- | --- |
| NeedSignal | 当前/前一身体通道、具名 body event、D7 need policy | domain、pressure、趋势、可接受范围、time-to-harm、可逆性、已知 blocker | 单通道反事实只改变对应 Need；不含动作或目标答案 |
| Goal | Need、前一 Goal、D7 goal policy | active/paused/completed/failed/replaced Goal 与具名 transition reason | 更紧迫可逆伤害可暂停并恢复原 Goal；已知阻塞可触发替换 |
| candidate | active Goal、本人 private knowledge、本人位置/账户 | 六个冻结语义字段、物理 spec、逐候选来源 | 只从本人知识/可供性产生；没有 goal/script/fixture/结果词泄漏；始终保留 remain |
| feasibility | 候选、subject-known 路径/余额/物/地点/能力/pending move | startable 或 known_blocked；blocker/uncertainty codes | 只过滤主体已知硬约束；未知权威余额仍可 startable，并留待 attempt 判定 |
| comparison | startable 集、Goal harm window、progress/time/reversibility/risk/uncertainty/opportunity evidence | pairwise relations、nondominated frontier、未选原因、可选 tie record | 不压成万能 utility；随机只解有来源 frontier 的未决，key 绑定 seed/step/actor/goal/frontier |
| player selection | 本轮 generated + startable candidates | 被引用 signature、`choice_source=player_input`、具名 reason | 不 append/force 候选；玩家与 NPC 共用上下游事件和 attempt/resolver/settle |

Need、Goal、knowledge、feasibility、comparison 和 selection 均为 actor-private evidence；public projection 不交付 payload，self 只交付本人，audit 才可读取全部。reducer 保存各层 head，完整 event prefix 与 verified snapshot 均可重建。

## 3. D7 责任注册与 fail-closed

M4A 不复用 M3 参数作为隐藏默认，而是为 body integration、ecology integration 和 agency 分别建立新 pack。每个 pack 都具名、版本化、内容寻址，并精确绑定：

- `mode / fixture_set_id / seed / observation_window_ticks / tolerance_u64 / stop_rule / pack_ref`；
- need/goal/comparison policy、知识 seeds、comparison evidence、候选上限、remain reason vocabulary；
- signature-only player choice policy identity，明确无 candidate creation 或 attempt/settle bypass 权限。

校准分区是 `mcsk-resident-agency-calibration-v1 / seed 2026080502`；holdout 分区是 `mcsk-resident-agency-holdout-v1 / seed 2026080592`；观察窗均为 12 steps，tolerance 为 0。缺 pack、额外字段、hash drift、mode/seed/fixture/stop 不匹配或错误 choice driver 都在 World Step 首写前 fail closed。

两组值仍分别是 `CALIBRATION_ONLY` 与 `PROPOSED_FOR_HOLDOUT`，不是 `ACCEPTED_FOR_NAMED_PACKET`。

## 4. 最小生存反事实

- 饥饿、低温、伤势各单改一个身体量，只生成对应 Need；可接受身体状态不生成 active Need。
- 同一 nutrition Goal 下，拥有食物知识、资源采集知识、路径知识或无知识会产生不同候选集合；无已知可供性只产生具名 remain。
- 已知零余额、非相邻路径、缺工具先以具名 blocker 被硬过滤；未知余额保留 uncertainty，不被伪装成权威事实。
- 更紧迫 thermal Need 可暂停 nutrition Goal；解除后恢复相同 Goal ID；已知阻塞且存在 startable 竞争目标时可 replace。
- 所有未选项保留 `known_blocked:*`、`dominated:*` 或 `unresolved_tie_break` 原因。
- 玩家 wait 引用正常 `remain:observe-local`；玩家 move 必须引用本人已知路径生成的 startable move。未知路径在首写前拒绝。

## 5. 12-step 与 replay 收据

校准 golden（8 actors × 12 steps）冻结为 96 次 selection：

- operation：`remain 87 / consume_resource 5 / move 4`；
- 12 次玩家选择全部为 `player-requested-wait`；NPC remain 为 75，低于旧 v3 对照的 80；
- reason：`all-known-options-hard-blocked 43 / contextual-partial-order 9 / goal-not-actionable-this-step 12 / need-without-known-affordance 20 / player-requested-wait 12`。

holdout 在校准冻结后只验证预注册 invariant：96 selections、12 次 player wait、NPC remain 少于 80、全部选择有具名 reason；没有使用校准精确分布作为 holdout 判定。

验证结果：M4A 专项 28/28、M2—M3 聚焦 48/48、World Step/movement/core/旧 live/read 聚焦 149/149、ecosystem 391/391、`verify quick` 3/3、E01—E15 PASS。`verify full` 当次为 20/22：一项是历史 Pilot05 对同一 active REQ dirty worktree 的 scope gate；另一项是受锁目录中的一个可再生 `__pycache__`。精确移除该副产物后，M runtime 独立校验为 160/160 PASS，因此只剩历史 scope gate 未关闭。

event replay、same-seed canonical bytes、verified snapshot、public/self/audit 非写入投影均有专项覆盖。

## 6. 停止线与后续 Gate

本 Packet 在“最小生存夹具能解释行动和等待”处停止。以下内容没有实现或授权：

- 完整人格/成人先验、通用学习、规则修订与遗忘；
- 关系、照料、依赖、声誉、暴力、服从、领导、群体与制度；
- 公共 read-v2、service/server API、UI、Railway 或 Godot production；
- 完整天气/季节/作物/疾病系统；
- 将 calibration/holdout 数值提升为产品接受参数。

启动 M4B 或任何社会层必须由新的显式 Goal 授权，并先建立独立 checkpoint、责任注册、反事实、calibration/holdout 与回退计划。
