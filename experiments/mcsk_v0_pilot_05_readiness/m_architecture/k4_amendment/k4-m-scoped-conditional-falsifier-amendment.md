# K4 增补：Pilot05 / M 范围条件证伪规则

> 增补 ID：`K4-M-SCOPED-CONDITIONAL-FALSIFIER-2026-07-20-A1`
>
> 状态：**OWNER AUTHORIZED / EFFECTIVE（仅限本文件定义的范围）**
>
> 生效日期：2026-07-20
>
> 基础契约：[K4 v0.9.6/r7](../../../../docs/theory/mcsk/k4-verification-counterfactuals.md)，SHA-256 `c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02`

## 1. 权威与版本边界

Owner 在当前线程收到“是否授权严格的 M scoped conditional falsifier”这一明确决策后回复原文“授权”。权威机器记录见 [owner-authorization.json](./owner-authorization.json)。

本文件是 K4 的**窄范围权威增补层**，不是把活动 K4 文件静默改写成 r8：

- r7 六份实质文件及 K5 指纹保持原字节、原身份和原历史结论；
- 仅在未来 Pilot05 的 M 主目标、且本文件全部资格条件满足时，本增补优先于 K4 `CF-14M` 原有“零差异仍为 `INCONCLUSIVE`”口径；
- Q、P、其他 K4 反事实、四十一项永久失败、Pilot01–04 和全部既有结果继续按 r7 原文解释；
- 如果本增补没有明确覆盖某个问题，基础 K4 继续优先；不得由类推扩大本增补。

## 2. 唯一适用命题

本增补只判定以下 M 命题：在同一当前 Q 痕迹已经到达、其他非私人事实固定时，T0 来源身份形成并保留的普通私人状态，是否通过具名 consumer `join_source_memory_with_fixed_q`，对已资格化的 `M-FIXED-Q-CONSUMER-ACTIVE-CANDIDATE-SEMANTIC-DELTA` 产生额外因果差异。该 endpoint 位于首个 Q-on candidate boundary、随机与选择之前，只投影 `signature / primitives / operation_intent / local_change / expected_observable / target_actor_id`。

它不判定主体是否“感激”“报恩”或具有道德，也不把候选差异自动升级为选择、尝试、结算或社会结果。若未来要加入选择、尝试、结算或其他 later endpoint，必须先另行资格化并形成新的权威增补，不能由本文件类推取得资格。

## 3. 资格条件

只有下列条件全部为 `PASS`，才允许读取零/非零 endpoint matrix 并形成 M 范围判定：

| 类别 | 必须通过的条件 |
|---|---|
| 完整性 | 增补与 support 身份已冻结；无事后选择单位或 endpoint；endpoint 身份预声明；单位库存精确完整；污染披露、原始库存和报告完整，无篡改或选择性遗漏 |
| 可解释支持 | 唯一改变量确为 T0 来源身份；Q 痕迹逐字节/语义固定；source-state manipulation 成功；具名 consumer trace 实际存在；独立正控证明同一 endpoint 敏感；遮挡臂无替代来源污染；admission 有 raw 支持；threshold 处理预声明且有支持；random dependence 已预声明并正确处理；全部预声明 eligible units 完整可判 |
| 证据类别 | 只能使用未来、独立冻结的 Pilot05 M empirical batch；合成架构 fixture、Pilot04 raw/postmortem 或纸面示例均不合格 |

完整性出现明确违约、篡改、隐瞒污染或事后选择时记 `INVALID`。已经披露的替代来源污染、Q 不等、对角干预或其他 contrast failure 属于 M 贡献不可辨识，记 `INCONCLUSIVE`；伪称这些条件相等或隐瞒失败才是 `INVALID`。没有明确违约但任一资格条件未证明、未进入、缺支持或为未知时也记 `INCONCLUSIVE`。二者都不得解释为 M 被证伪。

机器输入若缺字段、重复 ID、使用非法状态或非 SHA-256 值，会在科学分类前作为 schema error 被拒绝；这种解析失败不伪装成四类科学 verdict。

## 4. 判定表

在 §3 全部通过且预声明 support 非空后，对每个预声明单位独立比较同一授权 endpoint 的左右 concrete semantic projection SHA-256；分类器只从两散列是否相等推导差异，不接受调用方提供的 delta 布尔值：

| 观测 | 唯一允许的结论 | 限制 |
|---|---|---|
| 全部单位 × 全部 endpoint 均为零差异 | `M_FALSIFIED_WITHIN_SUPPORT` | 只证伪该 support 内的 M 命题，不外推到 Q、P、MCSK 整体或所有环境 |
| 至少一个单位 × endpoint 有预声明差异 | `M_NOT_FALSIFIED_WITHIN_SUPPORT` | 只表示本批没有证伪 M；不是全局证明，也不自动证明行为或社会意义 |
| 任一资格条件未证明 | `INCONCLUSIVE` | 不得用零值、缺行、未进入或不敏感 endpoint 替代证伪 |
| 明确完整性违约、篡改或事后选择 | `INVALID` | 不形成支持或反对 M 的科学结论 |

判定顺序固定为：先查不合格证据类别与明确完整性违约，再查所有未证明条件，最后才读取完整 endpoint matrix。不得先看结果再决定 support、单位、endpoint、阈值、随机处理或停止条件。

## 5. 当前状态

本增补的生效只关闭“零效应能否在严格条件下成为 scoped falsifier”的治理缺口：

- M 技术架构仍为 `M_MEASUREMENT_ARCHITECTURE_QUALIFIED`；
- 本规则为 `K4_M_SCOPED_CONDITIONAL_FALSIFIER_EFFECTIVE`；
- 当前没有 Pilot05 empirical batch，因此当前**没有** `M_FALSIFIED_WITHIN_SUPPORT` 或 `M_NOT_FALSIFIED_WITHIN_SUPPORT` 结果；
- 现有合成零 fixture 只证明接口可以合法记录零，不满足 §3 的证据类别；
- Pilot05 proposal、preregistration、freeze、runner、formal execution、production、tag 与 release 均未由本授权创建或批准。

机器规则、纯函数分类器、当前评估和独立验证入口见[本目录 README](./README.md)。任何未来 proposal 仍须另获授权，并把 support、单位、endpoint、admission、threshold、random dependence、停止条件与完整报告规则在运行前冻结。
