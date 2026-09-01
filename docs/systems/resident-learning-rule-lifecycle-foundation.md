# 居民通用学习、来源谱系与规则/信念生命周期参考切片

> 状态：`CURRENT / PACKET 5 M5 REFERENCE VERIFIED / STOP REACHED / M6 NOT AUTHORIZED`
> 日期：2026-08-05
> 对应请求：[REQ-20260804-resident-agency-system](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260804-resident-agency-system.md)
> 上游合同：[正式产品/系统合同](./resident-agency-system-diagnosis.md)、[Packet 4A Need/Goal/selector](./resident-need-goal-selector-foundation.md)、[Packet 4B 成人先验与初始规则](./resident-adult-personality-rule-foundation.md)

## 1. 结论与证据边界

Packet 5 已实现独立 opt-in Python reference 路径：

`config-v9 → state-v9 → event-v7 → mcsk-resident-action-evidence-v6`

初始 capable 成人的 M4B RuleSeed 先通过逐规则 `resident_rule_imported` 事件进入 append-only M5 历史；之后，居民只能从本人已结算结果、本人实际可见的他人示范或本人实际接触的有来源物理记录形成和修订规则。处于 `active`、满足本人适用域且位于显式检索上限内的规则，才投影为冻结 M4A knowledge；候选仍须经过原有 capability、affordance、路径、余额、attempt、resolver 与 settlement。

这证明有来源规则能对下一次实际选择产生可消融贡献，并能在 replay/snapshot 中保留形成、修订、替换和遗忘历史。它不证明参数已获产品接受，不是公开 read/API/UI，不是发布或 Godot production，也没有实现关系、照料、承诺、仪式协调、宗教组织、暴力、领导、群体或开放式 LLM 学习。M6 未授权。

## 2. 来源阶段与独立性

M5 只接受四种 exact source stage：

- `m4b_initial_seed`：由本人的 `adult_rules_seeded` 直接导入，禁止 silent state copy。
- `direct_outcome`：本人的 action settlement；他人结果不能冒充本人亲历。
- `observed_demonstration`：他人的可见 settlement；观察者和行动者必须位于同一可见物理上下文，且不读取行动者私意。
- `sourced_expression_or_record`：本人当前可访问的物理载体，并引用该物体当前事实；缺少来源 token 的普通痕迹不生成规则或信念。

独立印证按 `root_source_id` 去重。重复读取、同一记录的两个副本和共同根转述只增加接触史，不增加独立来源数或置信；不同根的实际证据才可独立贡献。legacy `SourceMemoryAdapter`/E03 与 civilization practice/E13 不自动迁移，继续作为只读兼容证据；未来迁移必须另建 versioned adapter 补齐完整适用域、结果、需求、成本和 lifecycle。

## 3. Rule/Belief 与生命周期

每条记录显式区分 `naturalistic_rule` 与 `symbolic_belief`，并保存 owner、内容、物理 plan、适用域、expected observables/failures、capability/affordance、cost/risk/delay、source summary、evidence history、confidence、last evidence/recall tick 和 lifecycle head。

生命周期为 `active | suppressed | superseded | forgotten`。历史只追加、不物理删除；`superseded` 和 `forgotten` 是终态，不会原地复活。失败修订有具名分支：`confidence-lowered`、`context-narrowed`、`exit-suppressed`、`interpretation-retained`；独立替代规则可产生 `alternative-superseded`。因此失败既不必统一清空，也不必统一强化信念。

自然规则和象征信念共享同一来源、更新、衰退、检索和停止责任。象征内容只能保存在 actor-private belief/lineage 中；它不能成为权威世界事实、能力、可供性、物理效果或 settlement 父因。压力本身不会创建象征信念。

## 4. D7 参数包与分区

M5 使用四个责任分离且内容 hash 固定的 pack：

| Pack | 唯一责任 |
| --- | --- |
| `learning_m4b_integration` | v8 RuleSeed 显式导入、冻结 M4A 投影和版本回退 |
| `learning_source_lineage` | source stage、可见性、root 去重与有来源记录模板 |
| `learning_memory_lifecycle` | 容量、检索上限、衰退、遗忘、导入 grace 和历史保留 |
| `learning_update_revision` | 形成置信、成功/失败更新、独立来源、分支和替代规则 |

calibration 分区为 `mcsk-resident-learning-calibration-v1 / seed 2026080504`；holdout 分区为 `mcsk-resident-learning-holdout-v1 / seed 2026080594`；观察窗均为 16 steps，tolerance 为 0。状态保持 `CALIBRATION_ONLY` 与 `PROPOSED_FOR_HOLDOUT`。故事、K3 路径、recognizer、UI、验收 verdict 和 holdout 结果均不能在线调参；缺 pack、hash/fixture/seed/window/stop 不匹配或未知来源在首个 v9 写入前 fail closed。

## 5. 反事实与可证伪贡献

最小 fixture 关闭了以下对照：

| 对照 | 已验证结果 |
| --- | --- |
| success | p004/p006 的有来源水规则在下一步生成并选中 `consume:water`；本人 settlement 成功后置信从 30 升至 50 |
| failure | 同一失败可分别降低置信、缩小情境、停用退出或保留象征解释；替代规则可 supersede 旧 head |
| unobserved / S01 | p003 未观察不更新；p002 只有无符号痕迹，不产生象征 source/rule；物质求生链仍存在 |
| source fork / S02 | p004 与 p006 压力相同，只因本人来源不同分别形成 `symbolic_belief` 与 `naturalistic_rule` |
| common source | p005 接触同根两副本后只有一个 root，置信保持 30；独立替代根另行形成并替换弱规则 |
| unavailable capability | 学到的候选仍被 `known_action_capability_unavailable` 硬阻断，不能 start 或 settle |
| source ablation | 移除物理记录载体后，p004 的 learned water candidate 消失 |
| S06 / lifecycle | 多失败分支均可追溯；superseded 历史保留，未召回的 active 规则按 pack 衰退并于 tick 11 进入 forgotten |

`resident_rule_recalled` 是 candidate generation 的直接父证据；删除来源载体后候选消失，证明差异不是故事标签、actor ID、职业、显示名、recognizer 或 UI 造成。所有学习效果只改变私有规则 head 和冻结 knowledge 投影，不直接写物理世界。

## 6. 验证收据与 Stop

- M5 专项：10/10，覆盖 v9/四 pack/24 条显式导入、同场可见 demonstration 与远程伪造拒绝、来源分叉、success revision、unobserved/unsigned、common-root、source ablation、capability gate、失败多分支、supersede/forget replay 与 verified snapshot/resume。
- calibration 与独立 holdout 均实际推进完整 16 steps，分别产生 2534 / 2537 events，state 均为 v9；参数状态仍未提升。
- resident 全组：102/102，覆盖 M1—M4B 冻结能力与 M5。
- legacy memory/civilization：21/21；E03/E13 目的、对照和历史 verdict 保持不变。
- ecosystem 全量：417/417；同次隔离实验重建 E01—E15 全部 PASS。
- event-prefix replay、continuous-vs-restored snapshot state/event bytes、终态历史保留和 forged remote demonstration fail-closed 均 PASS。

Packet 5 的 Stop 已成立：有来源规则对下一次选择产生实际且可消融的贡献，未观察者、共同源、不可用能力、跨主体私意和象征物理效果均未泄漏。到此停止；M6、关系与任何社会层必须由新的显式 Goal 授权。
