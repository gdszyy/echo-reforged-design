# DH-PILOT-05：M 目标选择与专项就绪复核

> 日期：2026-07-20
>
> Owner 选择：**M 为唯一 primary target**
>
> M-specific readiness 结论：**`NO_VALID_MEASUREMENT`**
>
> Proposal：**NOT AUTHORIZED / NOT CREATED**
>
> Pilot04 官方机制结论：**INCONCLUSIVE（不变）**
>
> Production：**NOT IMPLEMENTED**

## 1. Owner 决策已经生效

Owner 在当前线程明确回复“那就M”。本决策只选择下一阶段要证明的科学目标，不选择主体是否行动、是否帮助或形成何种社会结果。

- 唯一 primary target：M；
- Q 延后但不被否定；
- P 延后但不被否定；
- M 的严格命题是：在两臂收到相同当前 Q 的条件下，T0 来源记忆是否通过真实 consumer 对具体候选或更晚行为产生额外因果影响。

权威机器记录为 [owner-decision.json](../../../../experiments/mcsk_v0_pilot_05_readiness/owner-decision.json)，exact-byte SHA-256 为 `1d7f8db5004b5bfd67285080ea1f35b6d017cec7d98ec1502ef9139785cab0c9`。

该决策解决了原 readiness 包中的“目标不唯一”，但不自动证明 endpoint、可改维度或 falsifier 已经可用。

## 2. 为什么选择 M 后仍不能写 proposal

锁定判定规则要求同时满足：

1. 唯一权威目标；
2. 一个当前 raw/schema 中存在、且有完整 consumer chain 的合法 endpoint；
3. 一个 consumer-linked 可改维度；
4. 一个已具备执行前提的明确 falsifier；
5. 五类替代解释都有可执行的区分 contrast。

M 目前只通过第 1 项。其余条件不能通过“未来可以补一个字段”或“先把 proposal 写出来再说”绕过。

## 3. M 的当前 raw → consumer 链

| 阶段 | 当前存在的字段或函数 | 实际消费 | M 因果边界 |
|---|---|---|---|
| T0 formation | `prospective_fragments[].source_identity`、`fwd_admitted`；`simulate_formation` | 形成记录可写出 `B-visible-episode` | 只能完成 source-state manipulation check，不能证明后续使用 |
| formation → recall handoff | `execute_design` | 只从 VIS 行读取 `fwd_admitted` boolean | fragment identity、内容和 HID source history 在进入 recall 前被丢弃 |
| recall private record | `private_semantics.prospective_fragment_available` | 仅写入 trajectory；behavior consumers 为空 | diagnostic-only，不是 candidate input |
| candidate | `generate_candidates(design, physical, competition, arm, entered)` | 只读取物理块、竞争块、Q arm 和 entered | 没有 T0 source memory/private state 参数；没有 M arm 或 fixed-Q source-history join |
| selection | `min(attention_u64, signature)` | 不读 source memory | 无 M 路径 |
| attempt | `selected.signature → attempt_operation` | 不读 source memory | 无 M 路径 |
| settlement | operation + random vector + threshold | 不读 source memory | 无 M 路径 |

独立复核仍重建出 64 条 formation、15,360 条 recall；formation 为 VIS/HID 各 32，VIS admitted 17，HID fragments 0。recall family 中不存在 `CF-14M`。

## 4. Endpoint 审计

| 候选 endpoint | 当前状态 | 能否证明 M | 原因 |
|---|---|---|---|
| `M-SOURCE-STATE-MANIPULATION-CHECK` | prerequisite only | 否 | formation/source presence 单独是明确禁止的 proxy |
| `M-FIXED-Q-CONSUMER-DELTA` | unmeasurable in current data | 否 | 没有 M arm、fixed-Q source-history join 或 memory consumer |
| `M-FIXED-Q-CONSUMER-DELTA-FUTURE` | future design candidate | 否 | 当前 raw/schema 中不存在；不能倒灌成 Pilot04 evidence 或当前 endpoint |

因此，当前没有可由 M intervention 改变、并被 candidate/selection/attempt/settlement 消费的测量维度。

## 5. Falsifier 与替代解释

理论已经给出条件化 falsifier：若 T0 source state 操纵成功，在固定 Q 下通过 sensitivity-qualified consumer-active endpoint 仍为零，则可在预声明支持内证伪 M。

但当前缺少该 falsifier 的执行前提：

- target manipulation 没有与 fixed Q downstream join；
- 没有 consumer-active endpoint；
- 没有同一 consumer input 的独立 sensitivity control；
- 没有 M-specific gate-conditioned downstream rows；
- 没有 M contrast 或独立 M effective units。

所以当前无法区分机制效应缺失、endpoint 不敏感、witness 串联归零、准入遮蔽和 matrix aliasing。任何当前零差异都只能保持非证伪状态。

## 6. M-specific ready tuple

| 条件 | 结果 |
|---|---|
| authoritative unique target | **true** |
| one valid current endpoint | **false** |
| one consumer-linked modifiable dimension | **false** |
| one explicit operational falsifier | **false** |
| executable contrasts for all alternatives | **false** |

依据锁定的 fail-closed 顺序，唯一当前结论为 **`NO_VALID_MEASUREMENT`**。

机器评估见 [m-target-assessment.json](../../../../experiments/mcsk_v0_pilot_05_readiness/m-target-assessment.json)，exact-byte SHA-256 为 `a0994f011fb624cd2267d8bb02c27c50ba22aab6f11fabff867996a41c1906f8`。

## 7. 独立验证

[m_target_validator.py](../../../../experiments/mcsk_v0_pilot_05_readiness/m_target_validator.py) 不导入或执行 Pilot04 runner/verifier、原 readiness validator、postmortem analyzer/auditor。它只读检查锁定字节、runner AST、prereg arm inventory 和 formal raw schema。

| 验证 | 结果 |
|---|---|
| M-specific validator | **PASS：68 checks，0 errors** |
| M target tamper tests | **PASS：10/10** |
| formal runner executed | **false** |

篡改测试覆盖：Owner target 替换、授权扩大、伪造 runner memory consumer、future endpoint 升格、ready tuple 全真、结论与 proposal 权限篡改、独立 import/subprocess graph、重复 key 与非有限 JSON。

## 8. 治理记录与 r7 指纹

本选择是 Pilot05 测量目标治理，不是 r7 理论内容修订。K0 属于 r7 六文件指纹之一，因此不通过修改 K0 来追写运行决策；K5 虽不属于该六文件指纹，仍受原 readiness validator 的工作树零差异保护。因此权威 Owner 记录保存在独立 exact-byte decision artifact，并由本运行报告和两级 README 索引，不改写 K0–K5。

因此：

- r7 的 K0–K5 内容和六文件 SHA 不变；
- Pilot04 frozen/raw/results/formal、runner/verifier 和历史报告不变；
- 原 readiness 包保持为 Owner 决策前的历史判定；
- 本报告只记录 Owner 决策后的 M 专项复核。

## 9. 下一边界

在重新评估 M readiness 之前，需要另行授权一个“测量架构”任务，先解决：consumer-active T0-linked private-state input、fixed-Q M contrast、最早 concrete endpoint 和独立 sensitivity control。

本轮没有创建或授权：

- Pilot05 proposal；
- Pilot05 preregistration 或 freeze；
- Pilot05 runner、seed、tape、matrix、threshold、witness、formal/raw/results；
- Pilot04 或 Pilot05 formal execution；
- production implementation；
- tag 或 release。

## 10. 授权后的 M 测量架构

Owner 随后以原文“授权”批准上一节所述的窄范围 measurement-architecture 任务。该授权只允许在独立、非 formal、合成接口环境中补齐并资格化 M 的 consumer chain；不授权修改 Pilot04、r7 K0–K5、production、proposal、prereg、freeze 或 formal execution。

当前技术结论为 **`M_MEASUREMENT_ARCHITECTURE_QUALIFIED`**：

1. 私人状态只保存 T0 来源事件、来源主体和普通 `priority_u64`，不预写未来 Q 候选、报恩任务或社会标签；
2. `join_source_memory_with_fixed_q(decision_context, current_q_trace, retained_private_states, spec)` 不读取 arm、visibility、mask 或 hidden truth；
3. consumer 真实读取 `source_event_id`、`source_actor_id`、`priority_u64`，再与同一 Q 和共同 ordinary affordance 联接；
4. 唯一资格化 endpoint 是随机与选择之前的首个 Q-on concrete candidate-semantic projection，字段固定为 `signature / primitives / operation_intent / local_change / expected_observable / target_actor_id`；
5. 主 M 合成 fixture 记录到一个合法零差异，但架构 PASS 不依赖 target 是零还是有差异；该 fixture 不是 M 实证；
6. 独立 C 正控跨过预声明阈值并改变同一 endpoint；X 无关状态与 state-ID 置换均不改变 endpoint。

机器包位于 [`m_architecture/`](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/)，关键 exact-byte SHA-256 为：

| 对象 | SHA-256 |
|---|---|
| [`architecture-spec.json`](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture-spec.json) | `e63bcfa7b6b748d8fc9c7d01d05ae6d3faf2d990344e1d6de9468c46bc572208` |
| [`architecture.py`](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture.py) | `f658daf1837f4cac1c86a9f35022d8eb3abfade0216b9c91b0c1694eb2f908c9` |
| [`architecture-assessment.json`](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture-assessment.json) | `2971c2c7fa29a31f228c38cfde833089ca3dea34888e67cd1c34e7b139ae254f` |
| [`independent_validator.py`](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/independent_validator.py) | `8e2939a7d2c729c8e59fbba7c9fd532474a4ef6fe4d5b83041ff0f46c1e028e7` |

验证结果：reference qualification **PASS 31/31**；独立 validator **PASS 86 checks / 0 errors**；对抗测试 **PASS 26/26**；独立 validator 未导入或执行 reference module、Pilot04 runner/verifier 或 formal surface，并确认 Pilot04 formal 13 文件库存前后完全一致。

### 10.1 授权前的唯一治理决策（历史快照）

技术可测性不再是阻塞后，K4 r7 仍把合格条件下的零效应保留为 `INCONCLUSIVE`；readiness 契约中的 `PROPOSED-K4-CONDITIONAL-FALSIFIERS` 也仍是 `PROPOSED_ONLY_NOT_APPLIED`。所以在下一次 Owner 回复之前，该层的整体结论曾为 **`OWNER_THEORY_GOVERNANCE_DECISION_REQUIRED`**，Pilot05 proposal 未创建、未授权。

当时提交 Owner 的唯一决策是：是否授权把 K4 改为严格的 scoped conditional falsifier——只有 source-state manipulation、fixed-Q、consumer trace、独立 endpoint sensitivity、admission/threshold、random dependence 和完整预声明单位全部通过时，预声明 support 内所有 M endpoint 为零才可判 `M_FALSIFIED_WITHIN_SUPPORT`；任一前提缺失仍为 `INCONCLUSIVE`。该决策不能由测量架构授权自动代行。

## 11. K4/M 条件证伪增补已授权并生效

Owner 随后针对 §10.1 的明确决策回复原文“授权”。本次只授权所选 M 目标的未来 Pilot05 判定规则；不授权 Q/P、Pilot04 重分类、proposal、preregistration、freeze、formal execution 或 production。

为保全历史证据，没有直接修改 K4/K5 或 r7 六文件。当前权威模型是 **r7 base + M-only scoped overlay**：

- r7 K4 SHA-256 继续为 `c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02`；
- 历史 measurement contract 的 `PROPOSED_ONLY_NOT_APPLIED` 继续表示当时快照；
- 新增补只在未来 Pilot05 M evidence 预绑定它、且全部资格门通过时，覆盖 CF-14M 的默认 zero → `INCONCLUSIVE` 映射；
- 其他问题一律回落到 r7，不建立完整 r8 基线。

增补的固定判定顺序为：

| 条件 | 结论 |
|---|---|
| 明确完整性违约、隐瞒、篡改或事后选择 | `INVALID` |
| 无明确违约，但任一科学资格条件未证明 | `INCONCLUSIVE` |
| 全门通过，至少一个合法 endpoint projection SHA 不同 | `M_NOT_FALSIFIED_WITHIN_SUPPORT` |
| 全门通过，完整非空 support 内全部 projection SHA 相同 | `M_FALSIFIED_WITHIN_SUPPORT` |

唯一授权 endpoint 是 `M-FIXED-Q-CONSUMER-ACTIVE-CANDIDATE-SEMANTIC-DELTA`，位于首个 Q-on candidate boundary、pre-random、pre-selection。分类器从左右 concrete semantic projection SHA-256 独立推导差异，不接受调用方布尔 delta；later behavior endpoint 必须另行资格化和授权。

权威包位于 [`k4_amendment/`](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/)：

| 对象 | exact-byte SHA-256 |
|---|---|
| [Owner 授权记录](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/owner-authorization.json) | `0839fca6557ea6457b4d367d668bd6e96a904b695bf84410d3c234abe1fdbfd1` |
| [权威增补文本](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/k4-m-scoped-conditional-falsifier-amendment.md) | `8c1c4424f328611ea1635645cf9130943e11612c44ba235fdc53aba5e2084ad8` |
| [机器规则](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/m-scoped-falsifier-rule.json) | `38773e17d4149fc5c76dbf246a7f98ea933d82daf7a57f5ccb7c6373237804e6` |
| [纯函数分类器](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/classifier.py) | `57bdab0dc75fc8db76b5069f45ef6ab031217f57f4815a33436c082690f76450` |
| [当前评估](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/amendment-assessment.json) | `b6dfac8494176ab9e4466b895432335759f70921bc1dc1d12b1144eed8352596` |
| [锁定清单](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/locked-hashes.sha256) | `52d300eb5699a48860b2dad7527b75287544da3baad01f345fe68c8f4930cce7` |
| [独立 validator](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/independent_validator.py) | `e642ca102a6067fca5ae6303464723d359f17bc79be47b11da3a4911d10536c0` |
| [对抗测试](../../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/tests/test_amendment.py) | `bf18c2c71359ef72c3735a1d9df3a6435ce8cdc25d7f87deccc5365924f4fbc6` |

独立 validator 未导入或执行 classifier、architecture 或 formal module，独立重建四类真值表并锁住 Pilot04 13 文件库存，结果 **PASS 117/117**；对抗测试 **PASS 35/35**，包含伪造 rule gate 清单、替换授权 endpoint、重绑定 Owner/r7/scope 三类攻击。旧 architecture validator **PASS 86/86**、旧 architecture tests **26/26**、M-target validator **68/68**、原 readiness validator **340/340**、两组旧 readiness tests 合计 **25/25**、Pilot04 postmortem tests **10/10**，历史层均保持原结论。

当前结论为 **`K4_M_SCOPED_CONDITIONAL_FALSIFIER_EFFECTIVE`**。这不是 M 实证 verdict：没有 Pilot05 empirical batch，合成零 fixture 不具资格；Pilot04 官方 `INCONCLUSIVE` 不变。此前的 `READY_FOR_SEPARATE_PILOT05_PROPOSAL_DECISION` 只记录当时治理边界，不再作为要求 Owner 审批内部推进步骤的协作入口；后续工作按交付物完成后复盘。

## 12. M 运行时系统设计交付

Owner 随后明确要求停止提交难以转化为系统意义的“授权”问题：Codex 自行记录设计决策，直接交付可评审成品，再根据交付复盘。该项目级工作方式已写入 [collaboration-norm.json](../../../../experiments/mcsk_v0_pilot_05_readiness/collaboration-norm.json)。

本轮已把 §10 的合成 consumer endpoint 转化为独立、可执行的 [M runtime system design](../../../../experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/README.md)。其游戏意义是：

> NPC 对自己亲历且能归因到具体对象的事件形成私人来源记忆；以后同一对象的当前请求或线索到达时，该记忆可以让 NPC 多考虑一个现场本来就允许的普通动作候选。

这不是感激、报恩、债务、义务、道德或关系分数；它也不保证 NPC 选择、执行或成功完成该动作。系统权限固定在 `FIRST_Q_ON_CANDIDATE_BOUNDARY_PRE_RANDOM_PRE_SELECTION`，选择、尝试、结算和世界写入继续由通用链负责。

### 12.1 运行时链路与关键修正

```text
主体实际感知/来源归因
→ 感知 / typed ordinary cause / 记忆事件三类 actor-private 账本
→ current Q inbox 的 actor + decision + first-boundary reservation
→ 完整账本前缀 + current Q + affordance + base candidates 的原子快照
→ cause commitment 核对与确定性 reducer
→ join_source_memory_with_fixed_q
→ 六字段 candidate semantic union
→ SelectorInput / PrivateTraceSidecar 分路
→ 通用 selector / attempt / settlement（reference 边界之外）
```

相对合成 architecture，运行时 reference 做了九项实质修正：

1. consumer 只接收最小冻结 `ConsumerPolicy`，不再接收带 fixtures/arm metadata 的整份 architecture spec；
2. `formed_before_q` 由 formation tick 与 current-Q tick 推导，不信任调用方布尔量；
3. 来源身份只从主体的 perception-safe attribution 进入，身份未知时 actor ID 必须为 `null`，且不会先形成再删除记忆；
4. formation/update 必须用 SHA-256 绑定到所给 actor-scoped 感知或普通原因账本；owner、tick、派生 ID、commitment 任一不一致都会在 contribution 前失败；
5. 保持、不可调用、优先级变化和遗忘都由带普通父因的追加事件归约；LOD、剧情需要、实验条件或结果不是合法记忆修改原因；
6. ledger-bound reference 入口只接收三类账本，不接收手工 `SourceMemoryState[]`；裸状态合成只保留为明确的测试内部 helper；
7. current Q 绑定 recipient actor、decision ID、first boundary sequence 与 inbox revision；Q 来源仍是接收主体的感知/归因，不是隐藏真相；
8. `SelectorInput` 与 `PrivateTraceSidecar` 物理分离，selector 无私有 trace 字段；候选 list 复制避免输入/输出别名；
9. candidate semantics 按六字段 canonical SHA 排序去重，固定资源上限不可由调用方放大；state ID、重复记忆和 audit metadata 不改变候选语义或权重。

### 12.2 可执行示例

固定例中，B 在 T0 把装水容器移到 A 可接触的位置；T3 同一个 B 的搬运请求到达，现场存在普通载物 affordance：

| 形成阶段 | 保留状态 | 相同 current Q 下的候选 |
|---|---|---|
| A 识别来源为 B | 1 条 retained/callable B 来源记忆 | `inspect-current-request` + `prepare-loaded-object-for-current-q-actor` |
| A 不知道来源身份 | 无 source-linked state | 仅 `inspect-current-request` |

两边 current-Q SHA 与 decision-context SHA 完全相同。reference 在形成后先 canonical serialize/reload，再进入 current-Q 确认阶段，避免用一个 `form_and_consume` 捷径伪造跨时保持。这个差异只是系统能力演示，不是 empirical M evidence。

### 12.3 交付与验证

| 产物 | 状态 |
|---|---|
| [人类系统设计](../../../../experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/README.md) | 组件、数据、生命周期、API、失败语义、Godot 映射和真实缺口已完成 |
| [机器系统契约](../../../../experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/system-contract.json) | `MRT-01`～`MRT-10` 决策节点、三账本血缘、Q inbox 绑定、双通道 envelope 与生产边界已记录 |
| [最小 consumer policy](../../../../experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/consumer-policy.json) | 无 arm/mask/hidden truth/result/social-label 输入；有限资源上限 fail closed |
| [reference runtime](../../../../experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/reference_runtime.py) | Python standard library；无全局随机、时钟、环境、网络或写存储 |
| [两阶段示例](../../../../experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/example-session.json) | 8/8 checks **PASS** |
| [契约与对抗测试](../../../../experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/tests/) | 67/67 **PASS**；含 11 项 validator 篡改反测 |
| [独立 validator](../../../../experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/independent_validator.py) | 不导入/执行 reference；candidate-tree 自审、package inventory exact lock；160/160 **PASS** |
| [设计评估](../../../../experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/design-assessment.json) | **`REFERENCE_SYSTEM_DESIGN_COMPLETE_PRODUCTION_NOT_IMPLEMENTED`** |

### 12.4 生产边界

仓库没有 `project.godot`、GDScript、NPC 决策循环、actor-private store、Q inbox 或 world-backed affordance registry。因此本交付是 implementation-grade contract + executable reference，不是 production integration。reference 只能证明所给账本内部自洽，不能证明它是 store 的完整原子前缀；能核对原因记录与标签，不能证明上游没有把 LOD/剧情/结果错标为合法原因；能校验 Q 绑定字段，不能跨调用保证 exactly-once。生产实现仍需补齐 revision/head-bound 原子账本快照、typed EventJournal 原因分类器、Q reservation/consume 事务、普通 memory-priority policy、eligible-source-event query、机制原子/世界状态到 affordance 的解析、selector/sidecar 隐私路由、通用 NPC selector/attempt/settlement，以及 Python ↔ Godot conformance 与真实密度性能测试。

`prototype/narrative_mvp` 保持只读故事生成器，不承载 M 私人状态或决策；未来最多单向消费通用结算链已经写出的权威世界事件。
