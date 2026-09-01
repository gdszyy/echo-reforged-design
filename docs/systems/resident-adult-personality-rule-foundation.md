# 居民成人个性先验与初始规则参考切片

> 状态：`CURRENT / PACKET 4B M4B REFERENCE VERIFIED / STOP REACHED / M5 NOT AUTHORIZED`
> 日期：2026-08-05
> 对应请求：[REQ-20260804-resident-agency-system](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260804-resident-agency-system.md)
> 上游合同：[正式产品/系统合同](./resident-agency-system-diagnosis.md)、[Packet 4A Need/Goal/selector](./resident-need-goal-selector-foundation.md)

## 2026-08-07 验收修复补充

parent-v13 bootstrap 现在分别执行年龄适当的 M4A knowledge 装载与 M4B 成人 seed 装载，不再用互斥分支覆盖前者。初始 dependent `p000/p001` 保留各自有来源的 M4A 生存 knowledge，且在 Step 1 可通过普通候选、可行性、选择与结算链消费自有食物；两人的 M4B personality priors、adult RuleSeed 与 adult projected knowledge 仍严格为 0。后续 maturity 也不会静默补发成人 seed。

本修复不把全部成人知识复制给 dependent/newborn，也不把新的饮水、保温或照料 affordance 作为隐藏默认补入。长期轨迹中缺少其他年龄适当生存 affordance 仍是 `CALIBRATION_ONLY` 内容/覆盖问题，必须通过 Owner 预注册闸门后另行处理。

## 1. 结论与证据边界

Packet 4B 已实现独立 opt-in Python reference 路径：

`config-v8 → state-v8 → event-v6 → mcsk-resident-action-evidence-v5`

它在冻结的 M4A prepare 链之前，为初始 capable 成人显式装载六类相互独立的个性 prior 与四类带来源的初始 RuleSeed。RuleSeed 只有通过年龄、地点、置信和探索阈值的可调用性检查后，才投影为冻结的 M4A knowledge；个性只调节主观风险/不确定估计、规则调用阈值和 Goal 切换坚持，不直接创建或选择 action/candidate。

这证明“成人从 step 0 起存在可追溯差异和最低常识”可以与 ID、职业、显示名、人格类型池及社会答案分离。它不证明参数已获产品接受，不实现结果学习、规则修订、关系、承诺形成、暴力、群体、宗教、公开 read/API/UI、Godot production 或 M5。

## 2. 六类责任与作用边界

| 责任 | M4B 最小作用 | 禁止越界 |
| --- | --- | --- |
| 风险与不确定性容忍 | 调节候选比较中的主观 uncertainty | 不改 hard feasibility，不直接选动作 |
| 互惠合作敏感 | 纯 assessment：提高已有互惠证据显著性 | 无关系证据时不进入 survival candidate |
| 具名他人/承诺代价承担 | 纯 assessment：具名证据存在时调节可接受成本阈值 | 不生成承诺、义务或社会答案 |
| 伤害厌恶/升级阈值 | 调节候选比较中的主观 risk | 不实现暴力或伤害动作 |
| 目标坚持/切换成本 | 调节 M4A Goal 的 emergency switch horizon | 不覆盖 Need、blocker 或紧急硬边界 |
| 证据修订/有界探索 | 调节 source-backed RuleSeed 的最低可调用置信 | M4B 中冻结更新，不学习、不修订规则 |

每类责任均由显式 0..100 prior 表示，fixture 逐 actor 写入，不从 actor ID、ID 后缀、显示名、职业或社会标签派生。运行时不存在总 `personality score` 或人格/社会类型池。六类更新策略统一为 `frozen_for_m4b_no_runtime_update`；任何学习必须另开 M5。

2026-08-07 验收修复把 `goal_policy.emergency_horizon_ticks` 明确固定为人格调节的硬下限：较低 persistence 可以扩大非紧急切换窗口，较高 persistence 不得把该窗口缩到冻结 hard emergency boundary 以下。修复前 parent-v13 的 p004/p007 因成人 prior 把 3 缩成 2，导致 Step 33 hydration harm=3 仍 paused；修复后两人同一步均恢复 hydration active，长期 thermal paused。该修复不按 actor 分支、不改 Need 或 hard feasibility，也不引入总 utility。

## 3. RuleSeed 合同与四类来源

每条规则必须完整携带：`rule_id`、来源类型/引用/lineage、置信度、适用 domain/地点/年龄/前置条件、Goal contribution、physical plan fragment、预期 observable/failure、capability/affordance 要求、成本/风险/延迟和冻结 lifecycle。

唯一允许的初始来源为：

- `body_instinct`
- `ordinary_life_knowledge`
- `local_cultural_teaching`
- `prewindow_personal_experience`

运行时 event 不能伪造 pre-window 经历。含领导、服从、合法性、祭司、神圣、所有权、暴力、群体结果或人格类型等社会答案 token 的 RuleSeed 在 root 写入前失败。legacy practice 缺少上述完整字段，因此不自动迁移；legacy `_PROFILE_FIELDS` 与 `choice_seed_u64` 也不迁移、不兼容映射为人格。

## 4. 成人、dependent 与 newborn 边界

只有初始 `stage=capable` 且被 personality/rule packs 精确覆盖的 actor 收到 `adult_personality_seeded` 和 `adult_rules_seeded`。dependent 只获得空的年龄适配容器：无 prior、无成人规则、无成人 knowledge、无 pack ref。dependent 后续成长为 capable 也不会静默补发成人 seed；需要未来显式、版本化的迁移或初始化事件。

M3A 当前仍不授权正 tick 动态出生所需的 newborn body defaults，因此 Packet 4B 不声称实现动态出生。它只关闭“不自动授予成人知识”的初始 dependent 与 maturity 负边界。

## 5. D7 参数包与回放

M4B 新增三个互相独立、内容 hash 固定的 pack：`adult_m4a_integration`、`adult_personality_priors`、`adult_initial_rule_seeds`。每包均登记 owner/version/status/source/preregistration，并由 execution 精确绑定 `mode / fixture_set_id / seed / observation_window_ticks / tolerance / stop_rule / pack_refs`。

校准分区为 `mcsk-resident-adult-calibration-v1 / seed 2026080503`；holdout 分区为 `mcsk-resident-adult-holdout-v1 / seed 2026080593`；观察窗均为 12 steps、tolerance 为 0。状态分别保持 `CALIBRATION_ONLY` 与 `PROPOSED_FOR_HOLDOUT`，没有 `ACCEPTED` 或隐式默认。

成人 seed、RuleSeed 投影、personality assessment、M4A comparison 和后续 attempt/settle 都保留直接父事件。same-seed canonical bytes、event-prefix replay、verified snapshot 与 continuation 均可精确重建。

## 6. 验证收据与 Stop

- M4B 专项：16/16。
- calibration 与独立 holdout：各 12 steps、1800 events；六名显式成人均保持存活，holdout event replay 精确一致。
- 冻结 M4A：28/28；legacy E13/profile/civilization：43/43。
- ecosystem 全量：407/407；E01–E15 全部 PASS。
- 双情境单轴反事实覆盖六责任；显示名删除不改变机制 trace；choice seed 不存在于成人合同/状态；社会答案 RuleSeed fail closed。

Packet 4B 在此停止。M5 结果学习/规则修订、关系、暴力、领导、群体、宗教、公开 read/API/UI、发布与 production 均未授权；产品接受参数仍为 D7 下具名 `UNKNOWN` Gate。
