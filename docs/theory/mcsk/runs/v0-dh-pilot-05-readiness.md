# DH-PILOT-05 测量预定义就绪决策包

> 完成日期：2026-07-20（definition plan / contract 于 2026-07-19 锁定）
>
> 证据级别：**THEORY / MEASUREMENT READINESS ONLY**
>
> 唯一就绪结论：**`OWNER_THEORY_DECISION_REQUIRED`**
>
> Pilot04 官方机制结论：**INCONCLUSIVE（不变）**
>
> Production：**NOT IMPLEMENTED**

## 1. 决策摘要

当前理论同时支持 Q、M、P 三个不可互换的科学目标，但没有权威来源选定其中一个作为下一目标。选择任一目标都会改变要证明的因果陈述，因此本包不替 Owner 静默选择。

- Q 只检验当前请求或可见线索是否改变具体候选；
- M 检验在相同 Q 已到达时，T0 来源记忆是否额外改变候选或行为；
- P 检验没有当前请求或需要线索时，保留的私人前瞻状态是否产生主动候选。

这不是 Pilot05 proposal，也不授权设计、预注册、冻结或正式运行。Owner 选择目标后，后续独立 goal 才可重新判断是否具备一个最早合法 endpoint、一个 consumer-linked 可改维度和一个明确 falsifier。

## 2. 定义锁与证据边界

本次先锁定义、后读取结果并完成测量合同：

| 锁 | 路径 | SHA-256 |
|---|---|---|
| 不可变 definition plan | [definition-plan.json](../../../../experiments/mcsk_v0_pilot_05_readiness/definition-plan.json) | `c5b5a5540fd9cf6385c1bd68eb5f463d2ebf42ce0a349bd13608fb6894f908e3` |
| definition plan sidecar | [definition-plan.sha256](../../../../experiments/mcsk_v0_pilot_05_readiness/definition-plan.sha256) | 与上行 exact bytes 一致 |
| readiness algorithm canonical digest | definition plan `readiness_algorithm` | `aa81131dc0e138ef32db00117ebd4bdf835b590c130ab60a4420222b4554d624` |
| measurement contract | [measurement-contract.json](../../../../experiments/mcsk_v0_pilot_05_readiness/measurement-contract.json) | `254e20cb6d00adb654119d28a830d7702f4ab0ab3550d3724501ba906f8c809a` |

Definition plan 在分析前完成 exact-byte 锁定，之后未修改。合同绑定 18 个理论、prereg、runner/verifier、raw、结果和独立审计来源的既有 SHA；Pilot01–04、Pilot04 formal、postmortem 派生证据及 K0–K5 均保持只读。

预检基线为 `main = origin/main = 89ad9fc9d1ec80c6c4ef9f3791735cc211e1974a`。本包没有执行 Pilot04 或 Pilot05 formal runner/verifier。

## 3. 什么才是可测量的 causal candidate

本包把 causal candidate 定义为：在具名决策边界，由普通、目标盲候选生成器产生的有界具体 signal/body/object/path/time 操作提案，并且可进入 selector 或后续 attempt mapping。

最小语义投影包括：

- `signature`；
- `primitives` 或 operation-intent mapping；
- `local_change`；
- `expected_observable`。

`candidate_id` 或 `category` 只有在实际下游 consumer 读取并改变具体操作意义时才可补充使用。`parent_kinds`、父标识和 source label 默认只是 lineage；只有实际代码 consumer 读取它，并由受控干预改变具体候选/选择/尝试/结算输出时，才能升级为机制贡献证据。

## 4. `parent_kinds` 的确定分类

确定分类是：**`CANDIDATE_SOURCE_RECORD`，在行为链上为 `DIAGNOSTIC_ONLY_AUDIT_METADATA`**。

[Pilot04 runner](../../../../experiments/mcsk_v0_pilot_04_execution/runner.py) 的真实读写链为：

1. `_candidate` 写入 `parent_kinds`；
2. `_q_parent` 根据 arm 返回 request/clue lineage string；
3. `generate_candidates` 把该 string 追加到本来就存在、语义字段完全相同的 target candidate；
4. `_candidate_projection` 将它暴露给官方 `candidate_set_changed` 审计；
5. selector 只读取 `(attention_u64, signature)`；
6. attempt 只读取 `selected.signature`；
7. `_settlement` 只读取 operation、共享随机向量和冻结阈值；
8. `q_lineage_selected` 是选择后的诊断记录，不创建 witness。

因此不存在 `parent_kinds → selection/attempt/settlement` 的行为 consumer。Pilot04 [§7 endpoint 契约](./v0-dh-pilot-04-prereg.md)也明确：包含 lineage 的 candidate projection 变化只证明上游候选记录不同，lineage-only 差异不得创建 selection change 或 witness。

独立 raw 重建得到：

| 事实 | 重建值 |
|---|---:|
| formation records | 64（VIS 32 / HID 32） |
| VIS admitted | 17 |
| recall records | 15,360 |
| effective slot × tape random units | 256，每个复用 60 行 |
| Q planned pairs | 3,072 |
| both-entered Q pairs | 1,632 |
| official candidate changes | 1,088 |
| `parent_kinds`-only changes | 1,088 |
| semantic candidate / selection / attempt / status changes | 0 / 0 / 0 / 0 |
| primary Q planned / entered / candidate / downstream | 1,024 / 544 / 544 / 0 |

Q-request 与 Q-clue 各贡献 544 个 lineage-only candidate change。即使 target candidate 被选中，ON/OFF 仍只改变 lineage 和 `q_lineage_selected`，选中语义、operation 和 status 不变。

## 5. Q / M / P 的完整测量链

| 主张 | 理论来源 | raw → writer/consumer → candidate → selection → attempt → settlement | 当前可识别边界 |
|---|---|---|---|
| Q | [K3 §5.4](../k3-mining-town-slice.md)、[K4 §9.6](../k4-verification-counterfactuals.md) | arm/intervention → `_q_parent` → 同一 target 的 lineage；selector 不读 lineage；attempt/settlement 不读 lineage | 现有 raw 有合法的候选语义、选择、尝试和状态字段类，但本批只产生 lineage-only 差异，endpoint sensitivity 未合格；当前数据仍 INCONCLUSIVE |
| M | [K3 CF-14M](../k3-mining-town-slice.md)、[K4 CF-14M](../k4-verification-counterfactuals.md) | formation `source_identity`/fragment → `execute_design` 仅传播 VIS `fwd_admitted` → recall 只记录 availability；candidate/selector/attempt/settlement 均不读 T0 source memory | 没有固定 Q 的 T0 source-history contrast，也没有 consumer-active downstream arm；当前 raw 不可识别 M |
| P | [K3 CF-14P](../k3-mining-town-slice.md)、[K4 CF-14P](../k4-verification-counterfactuals.md) | fragment presence/availability 仅记录；Q-OFF 仍在外部排程 recall boundary 生成普通 affordance candidate；无 P callable/ablation 或 self-initiation marker | 无 no-request P contrast，无法区分主动启动与排程边界的普通候选；当前 raw 不可识别 P |

M 与 P 所需的新 endpoint 全部只标为 **`FUTURE_DESIGN_CANDIDATE`**，明确不是 Pilot04 evidence。

## 6. 合法 endpoint、禁止 proxy 与条件化 falsifier

| 主张 | 最早合法 endpoint | 明确禁止的 proxy | 何时零效应才可成为 falsifier |
|---|---|---|---|
| Q | 首个 post-arrival candidate semantic delta；其后才是 selection、attempt、secondary status delta | `parent_kinds`-only `candidate_set_changed`、`q_lineage_selected`、arm flag、fragment/admission、最终 help/social label | Q 到达已验证；同一 endpoint 对独立 positive control 敏感；两臂 raw 支持充分；threshold/matrix 替代解释已排除 |
| M | 固定 Q 下，由 altered T0-linked state 的实际 consumer 引起的 candidate 或更下游 delta | `source_identity`、fragment/admission、G equality、private-state presence、Q effect、后期社会结果 | source-state manipulation 成功，consumer-active endpoint 已证敏感，并在预声明支持内仍为零 |
| P | 第一 no-request boundary 上，由 retained state consumer 产生的 proactive candidate semantic delta | state presence、FWD admission、Q-OFF candidate、排程 recall 普通候选、后期 movement/help label | 自然形成/保持、选择性消融、no-Q、自启动 provenance 和 endpoint sensitivity 全部通过后仍为零 |

Pilot04 的现有零差异没有满足这些前提，因此不得被改写为 Q、M 或 P 的机制不存在证据。

## 7. 五个观测等价解释所缺的最小 contrast

| 解释 | Pilot04 能说什么 | 缺失的最小区分 contrast |
|---|---|---|
| mechanism effect absent | 与零 downstream 一致，但不可单独识别 | passed target manipulation + consumer-active 且独立完成 sensitivity qualification 的 endpoint |
| endpoint insensitive | `parent_kinds` 没有行为 consumer，获得部分支持 | 在同一 consumer input 上必须改变具体 candidate/operation 的 positive control |
| witness serial gate zeroing | leave-one-gate-out 只定位第一阻断层 | claim-specific stagewise endpoint 与 conjunctive witness 并列，且至少一个 endpoint 独立有效 |
| threshold/admission masking | 17/32 admitted；新准入 slot 没有 downstream raw | 预声明 admission/threshold 两侧都具备 gate-conditioned downstream records |
| matrix/random-vector aliasing | 256 个向量各复用 60 行，nominal rows 不是独立信息 | claim/family/block 独立键控的有效随机单元，或明确建模的 paired dependence structure |

这些 contrast 是可辨识性要求，不是 Pilot05 设计。

## 8. 就绪规则的独立应用

锁定规则按顺序要求：

1. 若两个以上 Q/M/P 目标仍有理论支持、且没有权威唯一选择，必须交给 Owner；
2. 只有目标已唯一确定但不存在合法 endpoint 时，才进入“无有效测量”分支；
3. 只有唯一目标、最早合法 endpoint、consumer-linked 可改维度和明确 falsifier 全部唯一固定，才进入设计就绪分支。

当前事实是 Q/M/P 三项都在，`authoritative_unique_target = null`。目标歧义在规则中优先，所以唯一结论为 **`OWNER_THEORY_DECISION_REQUIRED`**。

这不表示没有任何可用字段：Q 的 concrete candidate/selection/attempt/status 字段类可以合法承载差异；只是 Pilot04 实际变化被限制在 lineage，M/P 又缺少必要 contrast。字段便利性不能代替目标权威选择。

## 9. Owner 的互斥选择

| 选择 | 会证明什么 | 放弃或不会证明什么 | 建议 |
|---|---|---|---|
| Q | 当前实际收到的 request 或 visible clue 是否改变第一 post-arrival concrete candidate | 不归因于 T0 source memory；不检验 no-request proactive path；request/clue 仍须分开报告 | 不推荐作为“延迟行动”主目标 |
| M | 在同一 Q 到达时，T0 source memory 是否额外改变 candidate 或 behavior | 不证明 no-request proactive generation，也不把 Q-only responsiveness 当主目标 | **证据支持的推荐项** |
| P | 保留的私人状态是否在无 request/need clue 时产生 proactive concrete candidate | 不检验 Q-conditioned response 或 fixed-Q memory increment | 当前 schema 缺口最大 |

推荐 M 的理由是它最直接区分“延迟来源记忆影响”与“普通当前线索响应”。该推荐不是 Owner 决策，也不授权任何 Pilot05 proposal、freeze 或 run。

## 10. 仅提议、不应用的理论补丁

本包记录以下潜在 K0–K5 修订点，状态均为 `PROPOSED_ONLY_NOT_APPLIED`：

1. Owner 决策后，在 K0/K5 记录唯一 Q/M/P target 及未授权的两个主张；
2. 在 K3/K4 明确 Q-request 与 Q-visible-clue 必须分开报告；
3. 在 K3/K4 解决 P 是 candidate-only 即可，还是还要求 selection/attempt 的口径差异；
4. 在 K4 明确 manipulation、sensitivity、admission 与 matrix 条件何时允许零效应升级为 scoped falsifier。

本次没有应用这些补丁，也没有改动 K0–K5。

## 11. 独立验证与抗篡改结果

[独立 validator](../../../../experiments/mcsk_v0_pilot_05_readiness/validator.py) 不导入、不调用 Pilot04 runner/verifier、旧 analyzer 或 auditor。它以 AST 检查真实 consumer，并直接流式读取冻结 raw 重建上表计数。

| 检查 | 结果 |
|---|---|
| canonical independent validation | **PASS，340 checks，0 errors** |
| formal runner executed by validator | **false** |
| definition plan / readiness rule / source exact pins | **PASS** |
| Q/M/P trace、endpoint、proxy、falsifier、五解释 | **PASS** |
| Pilot04 official verdict / production / authorization boundaries | **PASS** |
| [抗篡改与三分支测试](../../../../experiments/mcsk_v0_pilot_05_readiness/tests/test_readiness.py) | **15/15 PASS** |

测试覆盖：重锁后的 plan/rule/source bytes 与 Q→M source mapping 篡改、伪造 `parent_kinds` behavior consumer、改写 claim consumer trace、删除/合并 Q/M/P、协同 proxy 升格、stored conclusion 覆盖、授权边界扩大、ready tuple 缺键、三种 readiness 分支、独立 import/subprocess graph、重复 key 与非有限 JSON。

## 12. 最终授权边界

本包只完成“理论 → 测量预定义”与 Owner 决策准备。明确未授权且未创建：

- Pilot05 proposal；
- Pilot05 preregistration 或 freeze；
- Pilot05 runner、seed、tape、matrix、threshold、witness、formal/raw/results；
- Pilot04 或 Pilot05 formal execution；
- production implementation；
- tag 或 release。

Pilot04 官方 **INCONCLUSIVE**、postmortem 的 **POST-HOC / EXPLORATORY** 属性以及 production **NOT IMPLEMENTED** 均保持不变。
