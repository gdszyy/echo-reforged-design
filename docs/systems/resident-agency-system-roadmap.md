# 居民行动系统：分阶段路线、并行边界与 Goal 提示词包

> 状态：`CURRENT / PARENT-v13 + M8-v2 INTEGRATED REFERENCE VERIFIED / STOP REACHED / 72-RAILWAY-GODOT-PRODUCTION NOT AUTHORIZED`
> 日期：2026-08-06
> 前置正式合同与证据附录：[居民行动正式产品/系统合同](./resident-agency-system-diagnosis.md)
> 对应请求：[REQ-20260804-resident-agency-system](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260804-resident-agency-system.md)
> 本文责任：把诊断拆成有依赖、可并行、可证伪的后续工作；记录 M2—M7B standalone 与 parent-v13/M8-v2 local reference 已完成，同时保持参数、72 人和 production Gate 不自动关闭。

## 0. 路线结论

不能从当前 live 世界直接跳到“72 人会自然形成领袖和社会”。最短可靠路径是：

1. 先冻结真相边界、身体/生态状态和可证伪夹具；
2. 让居民确实因失衡形成目标并离开原地；
3. 再让成人先验和带来源常识/信念改变候选与选择；
4. 再接通成功/失败、观察、表达和示范对规则/信念的修订；
5. 再让照料、信任、依赖和恐惧由事件更新；
6. 在此基础上并行实现“威胁/暴力”和“领导/群体”两个专题；符号/仪式作为后者的具名提案与逐人协调形态，不另建宗教状态机；
7. 最后接公开/主体/审计三种 read model 与可视化，并从 4—8 人机制夹具扩到 K3 压力规模。

`DECISION` D1—D8 均已按 diagnosis §8 逐项确认，并压缩为 diagnosis §2 的 R1—R4；本路线不复制第二套规则。D8 不新增 R5 或独立 packet：M2 承接事实/信念分区，M5 承接有来源信念与修订，M7B 承接公开仪式的逐人协调与局部合法性证据，M8 承接三视角读取和联合夹具。D7 明确禁止隐藏默认与同批调参/验收，所有实际算法和数值仍是后续具名 `UNKNOWN` Gate。每层必须有自己的单条件反事实、负向夹具、replay 证据和参数包状态。

## 1. 依赖 DAG

```mermaid
flowchart TD
    M0["M0 当前证据诊断与 Todo<br/>本轮"] --> M1["M1 Owner 决策与正式规则合同"]
    M1 --> M2["M2 权威状态/事件/迁移与夹具骨架"]
    M2 --> M3A["M3A 身体稳态与基础伤病"]
    M2 --> M3B["M3B 最小生态、资源与庇护支撑"]
    M2 --> M4A["M4A Need→Goal→Candidate→Choice"]
    M3A --> M4A
    M3B --> M4A
    M4A --> M4B["M4B 成人个性先验与初始常识"]
    M4B --> M5["M5 亲历/观察/表达/结果学习与信念修订"]
    M3A --> M6["M6 关系、照料、依赖与声誉证据"]
    M5 --> M6
    M6 --> M7A["M7A 威胁、暴力、恐惧与服从"]
    M6 --> M7B["M7B 提案、仪式、追随、领导与群体"]
    M7A --> M8["M8 联合矿镇、read-v2 与游戏判断界面"]
    M7B --> M8
    TEST["每一阶段同步建立 A13 反事实/负向夹具"] -.-> M2
    TEST -.-> M3A
    TEST -.-> M3B
    TEST -.-> M4A
    TEST -.-> M4B
    TEST -.-> M5
    TEST -.-> M6
    TEST -.-> M7A
    TEST -.-> M7B
```

串行关键路径是 `M1 → M2 → M3 → M4 → M5 → M6 → M7 → M8`。可并行部分：

- M3A 身体与 M3B 生态在 M2 合同冻结后可由不同 worktree 并行；
- M4B 完整 Goal 依赖 M4A 已冻结合同，必须后于 M4A 启动；
- M7A 威胁/暴力与 M7B 领导/群体可以并行，二者共同依赖 M6；
- D8 是跨 M2/M5/M7B/M8 的语义责任，不是可与这些基础并行启动的第 12 个 Goal；实际写入仍由被明确选择的既有 packet 在首个检查点冻结；
- 本 11 包不另设无合同的早期 UI 壳 Goal；完整 M7A/M7B 社会证据仍须在各自 packet 后才能进入联合 read。Owner 后续可显式授权一个边界缩减的 M8 本地 read 集成，但它必须把缺失 M7 父链标为 `UNKNOWN/REDACTED / NOT_AUTHORIZED`，不能用 UI 补写；Packet 8 已按此例外完成并停止。
- A13 测试不是最后一项，必须与每个阶段同批设计。

## 2. 工作包与退出闸门

### Worked example：同一个饥饿状态为什么可能产生不同动作

`PROPOSAL` 假设甲、乙的营养失衡完全相同：

- 甲亲眼看见林地有可食物，身体可移动，也记得一次成功采集规则；候选可包含采集。
- 乙不知道林地有食物，但看见熟人丙曾可靠提供食物；候选可包含向丙求助。
- 若乙同时看见持械者控制通路，他还可能等待、绕行或寻求共同移动。

比较的上游差异是知识、规则、关系和可达性，不是随机人格台词。三人仍须分别经过目标、候选、选择、尝试和结算；“饥饿”不会直接调用唯一动作。

### 证据范围与不能证明的内容

本路线只能规定未来工作的依赖、合同和验收。它不能证明任何 `PROPOSAL` 已经实现，不能证明给定参数一定产生有趣社会，也不能证明 4—8 人夹具通过后 72 人规模、Godot production 或 Railway 会自然通过。每个能力仍须由对应代码、fixture、回放、反事实和界面收据分别验收。

### D7 跨工作包参数 Gate

`DECISION` Packet 2—8 全部继承 diagnosis §8.7：任何影响世界、居民选择/学习或验收判定的算法与参数都必须进入具名、版本化责任注册表；状态只能按 `UNKNOWN → CALIBRATION_ONLY → PROPOSED_FOR_HOLDOUT → ACCEPTED_FOR_NAMED_PACKET` 或 `REJECTED/HISTORY` 推进。缺少或版本不匹配时新路径 fail closed，不能回退到隐藏常量、legacy 值、中点、零值或随机值。

每个后续 Goal 的首个检查点都必须先冻结：参数/算法候选、作用阶段、允许/不得变化项、单条件反事实、calibration/holdout fixture 与 seed 分区、观察窗、容差、停止、哈希和失败回退。校准包不能通过同批验收；holdout 打开后任何算法、值、fixture、seed、指标、容差或停止变化都须新版本重跑。实际值当前仍为 `UNKNOWN`，本路线不授权先填默认再开发。

### M0 当前证据诊断

状态：`COMPLETE / CURRENT-EVIDENCE BASELINE`

产物：

- active REQ 与 A01—A13 Todo；
- current-vs-target 覆盖矩阵；
- 统一模型草案；
- 本路线与提示词包。

退出条件：

- 文档标签区分 `CURRENT_EVIDENCE / DECISION / PROPOSAL / UNKNOWN`；
- 能解释 95.8% 等待和 live 第 68 步边界；
- 所有索引、相对链接、文档校验和 `git diff --check` 通过。

### M1 Owner 决策与正式规则合同

类型：串行 / 文档优先 / 不改运行时。

状态：`COMPLETE / REVIEWABLE CONTRACT / NO RUNTIME AUTHORIZATION`

`DECISION` D1—D8 的正式语义、被拒方案与仍为 `UNKNOWN` 的后续 Gate 统一见 diagnosis §8；四条 outcome-level 正式需求统一见 diagnosis §2。必要索引与最终文档审计已经完成；M1 现在只作为后续 packet 的合同前置，不在路线中另写第二套产品规则，也不自行授权任何 packet。

退出条件：

- 已形成 4 条 outcome-level 正式需求；
- 每条已有成功、失败、边界和单条件反事实；
- 没有未标注的数值、类型池或社会结局预设；
- diagnosis §2.6 已明确 D1—D8 均无 P1 提升，并列出继续后置的旧边界。

### M2 权威状态、事件和兼容合同

类型：串行基础。

状态：`COMPLETE / REFERENCE IMPLEMENTED / FOUNDATION_ONLY`

`CURRENT_EVIDENCE` Packet 2 已实现 opt-in `config-v4 → state-v4 → event-v2`、空参数 registry、step-zero reducer/replay/snapshot、零写入 advance gate 与内部 public/self/audit evidence projection。完整版本、迁移、负向合同和边界见 [居民行动状态/事件基础](./resident-action-state-event-foundation.md)。它没有授权或实现任何 M3 行为、生产认证、API/UI 或实际参数值。

`DECISION`（D6）状态/事件合同须支持同一 snapshot 的 public/self/audit 三种只读投影，并保持 `WORLD/SETTLED FACT`、`ACTOR-PRIVATE STATE`、`OBSERVATION/CLAIM/BELIEF`、`READ-ONLY INFERENCE`、`UNKNOWN/REDACTED` 的语义分区。无视角、无 actor scope、无来源或不获授权时 fail closed；私有数据必须在投影交付前移除，不能依赖前端遮罩。正式语义见 diagnosis §8.6；具体 DTO 与授权实现仍待后续技术/安全评估。

`PROPOSAL` 责任：

- 设计新的 opt-in config/state/event 版本，保留 config-v1/v2/v3 byte-exact 语义；
- 冻结 Body、Environment、NeedSignal、Goal、Rule、Personality、Relation 的事实责任；
- 规定被动演化、主动意图、尝试、结算、观察和学习的事件边界；
- 为 D8 冻结自然主义世界事实、actor-private belief、public claim、逐人接收痕迹与 read-only inference 的语义分区；不定义客观神圣性或超自然结算；
- 规定版本迁移、snapshot/replay、隐私与 read-model versioning；
- 先写 fixture schema 和 negative contracts，再写行为。

退出条件：

- 同一字段只有一个权威来源；
- 私有状态不能被另一居民或公开 UI 读取；
- 旧 fixture 与旧 read-v1 完整回归；
- 社会标签、故事、识别器开关不改变底层轨迹；
- 新字段无来源写入、重放不一致或精细度丢失均 fail closed。

### M3A 身体稳态与基础伤病

类型：可与 M3B 并行，集成时统一 World Step。

`CURRENT_EVIDENCE` Owner 已通过 Packet 3A `/goal` 授权并先完成首检查点；独立 opt-in `config-v5 → state-v5 → event-v3 → evidence projection v2` 参考实现、calibration/holdout fixtures、17 项专项测试、quick/full、E01—E15 与索引已于 2026-08-05 验证完成，完整边界见 [居民身体稳态参考切片](./resident-body-homeostasis-foundation.md)。这不代表参数已产品接受，也不自动授权任何后续 packet。

`DECISION` D2 采用 A 后的首批身体范围：

- 营养、饮水、热负荷、睡眠债/疲劳、疼痛/伤势、年龄、alive；
- 状态趋势、可接受区间、时间到伤害、能力惩罚和死亡；
- 食用、饮水、休息、取暖/降温、基础处理伤势；
- 暴露、劳动、搬运和受伤对能力的真实影响；
- 疾病（包括 bounded non-transmissible illness）、传染、公共卫生和专业医疗不进入首批，另立后续扩展。

退出条件：

- 每一身体变化有时间、原因和父事件；
- 低温、饥饿、疲劳和伤势会分别影响能力，不压回单一 stress；
- 玩家死亡不会让 live session 停在 alive-but-ineligible；
- 死亡后其他居民和世界可继续推进；
- 同初态只改单一身体通道能产生预注册差异。

### M3B 最小生态、资源与庇护支撑

类型：可与 M3A 并行，依赖 M2。

`CURRENT_EVIDENCE` Owner 已通过 Packet 3B `/goal` 授权并先完成首检查点；独立 opt-in `config-v6 → state-v6 → event-v4 → evidence projection v3` 参考实现、body/ecology 双 registry 的 calibration/holdout fixtures、15 项 M3B 专项、全量回归与 E01—E15 已于 2026-08-05 验证完成并停止，完整边界见 [居民最小生态与资源参考切片](./resident-ecology-resource-foundation.md)。这不代表参数已产品接受，也不授权 M4。

`DECISION` D2 采用 A 后的首批生态范围：

- 食物、水、燃料、住所保温/容量、可采集资源；
- 支撑热负荷反事实所需的最低限度环境温度/暴露，不实现完整天气、昼夜或季节系统；
- 可达采集、搬运和必要生产的时间、工具、体力与受伤风险；
- 环境存量、持有、在途、消费、转化和损失守恒。

`DEFERRED` 完整天气/季节和作物播种—维护—损伤—死亡—收获—腐坏生命周期不进入首个切片；后续扩展仍需独立范围合同。

退出条件：

- “仓库增加”总能追到环境减少、生产转化或实际转入；
- 住所只通过空间、温度、燃料和实际进入影响身体；
- 最低限度环境温度只通过具体地点/暴露进入身体，不直接写宏观繁荣；
- 至少有一个严寒/庇护单条件反事实、一个不可达资源失败和一个恢复路径。

### M4A 需求、目标与统一选择器

类型：串行关键路径。

状态：`COMPLETE / REFERENCE VERIFIED / CALIBRATION-HOLDOUT ONLY / STOP REACHED`

`CURRENT_EVIDENCE` Owner 已通过 Packet 4A `/goal` 授权并先完成只读 checkpoint；独立 opt-in `config-v7 → state-v7 → event-v5 → evidence projection v4` 已把 NeedSignal、Goal lifecycle、本人知识候选、subject-known feasibility、情境化偏序和 signature-only player choice 接入统一 World Step。专项、12-step calibration/holdout、event replay、verified snapshot、三视角隐私和旧版本回归均已验证，完整边界见 [居民 Need、Goal 与情境化选择参考切片](./resident-need-goal-selector-foundation.md)。参数仍仅为 `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`；公开 read-v2/UI、学习和社会层未实现。M4B 后续增量见下一节，不回改本冻结合同。

`DECISION` D1 采用 A 后的责任边界：

- 从身体、承诺、关系和可见环境生成 NeedSignal；
- 建立可暂停、替换、完成和失败的临时 Goal；
- 只从本人知道的规则、物、人物、路径和可供性生成候选；
- 先做硬可行性过滤，再做临近不可逆伤害与多目标比较；
- 保留未选替代和比较依据；有界探索/tie-break 只使用 D7 下显式版本化的参数包，不得暗设统一权重或隐藏默认；
- 玩家与 NPC 使用同一候选—尝试—结算链，玩家只替换选择来源。

退出条件：

- 相同饥饿但不同知识/关系/能力可产生求助、取食、移动或等待；
- 无目标词、脚本签名或结果代理泄题；
- `remain` 必须有明确理由，而不是无候选时的不可解释黑洞；
- 需求改变会在正确上游首先改变 Need/Goal，而不是 UI 文案；
- World Step 全员共同快照与统一 resolver 不退化。

### M4B 成人个性先验与初始常识

类型：串行；依赖 M4A 已冻结合同。

状态：`COMPLETE / REFERENCE VERIFIED / CALIBRATION-HOLDOUT ONLY / STOP REACHED`

`CURRENT_EVIDENCE` Owner 已通过 Packet 4B `/goal` 授权并先完成 legacy profile/practice、M4A 接口、新生儿边界和双情境单轴反事实的只读 checkpoint；独立 opt-in `config-v8 → state-v8 → event-v6 → evidence projection v5` 已实现显式六责任成人 prior、四来源 RuleSeed、callability gate 与冻结 M4A 投影。calibration/holdout、same-seed bytes、event replay、verified snapshot continuation、显示名不变式、adult/dependent/maturity 分区和旧版本回归均已验证，完整边界见 [居民成人个性先验与初始规则参考切片](./resident-adult-personality-rule-foundation.md)。参数仍仅为 `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`；M5、关系、暴力、群体和公开 read/API/UI 未授权。

`DECISION` D3 采用 A 后的责任边界：

- 只实现 diagnosis §8.3 已确认的六类最小责任先验；M4B 候选字段、0..100 范围、显式 fixture 分布与冻结更新已由独立 calibration/holdout pack 关闭，但仍未提升为产品接受参数；
- 个性只调节估计、阈值、记忆显著性、目标坚持和学习速率，不直接选动作；
- 成人常识分为身体本能、普通生活知识、本地文化教导和个人经历；
- 每条预置规则仍有来源类型、置信和适用域；
- 不预写“好人/暴徒/领袖/服从者”等人格或社会结果类型。

退出条件：

- 同一状态只改单一人格轴，至少在两个情境中产生可解释且非同义的影响；
- 删除人格显示名不改变机制；
- 不同成人拥有真实规则差异，但都具备最低生存可行动性；
- 初始常识不包含目标社会答案或全局真相；
- 新出生居民不自动继承成人全部知识。

### M5 通用规则学习与修订

类型：依赖 M4A/M4B。

`CURRENT_EVIDENCE` Owner 已通过 Packet 5 `/goal` 授权并先完成 SourceMemoryAdapter/E03、civilization practice/E13、M4A/M4B、来源独立性和 lifecycle 的只读 checkpoint；独立 opt-in `config-v9 → state-v9 → event-v7 → evidence projection v6` 已实现 direct outcome、visible demonstration、sourced record 与 M4B import 四阶段来源，root-source 去重，naturalistic rule/symbolic belief 共责，append-only active/suppressed/superseded/forgotten lifecycle，以及到冻结 M4A knowledge 的窄投影。专项、resident 全组、legacy、全仓、E01—E15、source ablation、event replay 和 verified snapshot continuation 均已验证，完整边界见[居民通用学习、来源谱系与规则/信念生命周期参考切片](./resident-learning-rule-lifecycle-foundation.md)。参数仍仅为 `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`；M5 当时停止在 M6 之前，M6 现由后续独立 Goal 完成并验证。

`PROPOSAL` 责任：

- 统一亲历结果、观察示范、表达/记录和来源谱系；
- 让自然/超自然解释遵守同一来源、适用域、置信、反证和生命周期；需求压力不得直接创建统一信念；
- 区分成功、失败、副作用、未观察、共同源和独立来源；
- 规则可增加/降低情境置信、缩小适用域、被替代、停用调用或普通遗忘；
- 高代价失败提高显著性，但不无来源重写全部人格；
- 学习者仍须具备复制动作的身体、工具、路径和理解条件。

退出条件：

- 只有实际接触示范与结果的人发生相应更新；
- 第一次失败和后续纠正会改变第二次相同 Q 的候选或排序；
- 未观察、不可复制、共同源转述和伪成功各有负向对照；
- 旧规则历史保留，active/suppressed/superseded/forgotten 可 replay；
- legacy E03/E13 的有效证据不被删除，并明确迁移或兼容边界。

### M6 关系、照料、依赖与声誉证据

类型：依赖身体、agency 和学习。

`CURRENT_EVIDENCE` Owner 已通过 Packet 6 `/goal` 授权并先完成 relation/care First Checkpoint；独立 opt-in `config-v10 → state-v10 → event-v8 / M6_REFERENCE_ONLY` 已实现 actor-private directed/domain-scoped relation source→attribution→edge→lifecycle，照料/求助/资源合作/非暴力回避到冻结 M4A 普通候选链的窄适配，有成本 `resident_care_settled`，误归因纠正、衰减/迟滞/修复，以及 audience-scoped read-only reputation draft。专项 9/9 与 M3—M5/read/analysis 相关回归 53/53 PASS；same-seed、event replay、verified snapshot continuation、recognizer-off 与无人观察无公开声誉均已验证。完整边界见[居民关系证据与有成本照料参考切片](./resident-relation-care-foundation.md)。参数仍仅为 `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`；Packet 6 当时停止在 M7A/M7B 之前，当前独立 M7 与 parent 集成状态见后续两节。

`PROPOSAL` 责任：

- 建立 actor→actor、按领域、带来源的亲近、信任、依赖、恐惧、敌意、认可、互惠和服从史；
- 更新依据本人观察/相信的版本，物质后果仍依据实际结算；
- 照料进入普通候选并承担时间、食物、物资、风险和机会成本；
- 声誉是特定受众网络中的来源评价集合，不是被评价者全局属性；
- 重大背叛、长期履约、误解、反证、遗忘和修复具有迟滞。

退出条件：

- 同一人可在不同领域被不同居民持有相反信任；
- 无人看见的善举不产生公开声誉；
- 失败但可见的救援可改变关系，不自动改善伤势；
- 照料不依赖 family/care 标签授权；
- 单一 `relationship_score` 或无来源 gratitude/debt 不能进入状态。

### M7A 威胁、暴力、恐惧与服从

类型：与 M7B 并行；依赖 M6 与身体伤害。

状态：`M7A-v11 REFERENCE VERIFIED / PARENT-v13 INTEGRATED / STOP REACHED`

`CURRENT_EVIDENCE` standalone `config-v11/state-v11/event-v9/evidence-v8-draft` 已验证 threat intent、逐人解释/回应、可失败 contact、M3 body exposure、之后独立资源结算、observation/attribution/decay 与抽象 read profile。parent v13 只经具名 zero-authority adapter 把公开 settled contact/response 交给合法 observer/party 的 M7B interpretation；完整边界见 [M7A 参考合同](./resident-threat-violence-foundation.md) 与 [父级集成合同](./resident-agency-parent-integration.md)。原下列 `PROPOSAL` 列表保留为方案形成历史；当前只以正式 reference 合同声称已实现范围。

`DECISION`（D4）固定的责任；正式语义以 diagnosis §8.4 为准：

- 权威记录分离 intent、attempt、接触/失败、身体/物资后果、观察与逐主体归因；各视角按 D6 A 最小披露；
- 默认 read/UI 只抽象呈现该视角可观察后果，不要求解剖级伤势、写实血腥内容或 UI 美术；
- 只改展示强度不得改变结算、关系更新、回放或状态哈希；信号、武器与社会标签不得直接伤害或强制服从。

`PROPOSAL` 的其余 M7A 责任：

- 分离要求/威胁信号、接收解释、可见伤害能力、历史、可信度和 target 预期；
- 候选包括协商、服从、欺骗、逃离、求援、抵抗与可能攻击；
- 武器/人数/位置改变物理能力，不直接写 fear 或 obedience；
- 强制服从、认可和合法性保持分离。

退出条件：

- 同样措辞只有在可见能力或历史不同时才产生预注册差异；
- 威胁信号不能直接转移资源；
- target 有替代路径时可逃离或拒绝；
- 被迫照做不会自动增加认可；
- 伤害和资源夺取分别守恒并可追到尝试/结算。

### M7B 提案、公开仪式、追随、领导与群体

类型：与 M7A 并行；依赖 M6。

状态：`M7B-v12 REFERENCE VERIFIED / PARENT-v13 INTEGRATED / STOP REACHED`

`CURRENT_EVIDENCE` standalone `config-v12/state-v12/event-v10/evidence-v9-draft` 已验证逐人 proposal/delivery/interpretation/response、普通动作 participation、join/exit/outside 与 leadership/boundary/ritual/legitimacy 只读证书。没有 group actor、leader state、总分或标签写权；standalone 对非空 M7A 输入 fail closed，parent 只接受 exact adapter record。完整边界见 [M7B 参考合同](./resident-coordination-ritual-evidence-foundation.md) 与 [父级集成合同](./resident-agency-parent-integration.md)。原下列 `PROPOSAL` 列表保留为方案形成历史。

`DECISION`（D5）M7B 先以 4—6 名具名成人作为群体机制 gate；它必须覆盖提案者、至少两名实际投入者，以及可拒绝、退出或保持在外的主体。通过条件不是形成某个群体名称，而是逐人链、共同结算和只读证书均可证伪；正式规模合同见 diagnosis §8.5。

`PROPOSAL` 责任：

- 用提案、逐人接收/解释、响应、投入、执行、反对和退出表达协调；
- 把符号和公开仪式表示为有具体载体、提案者、参与者、见证者、时间/物资/风险成本及成功/失败结果的普通行动链；
- 权力能力、实际服从、认可/合法性和治理能力分开；
- 成员资格记录具体承诺、参与、收益、退出成本和实际退出；
- 领导是对具体人群、领域和时间窗的只读关系证书；
- 群体/领导/制度 recognizer 关闭或改名不改变轨迹；
- 共同知识、神圣性、解释权、合法性和秩序只能由逐人的接收/响应/结算证据只读派生；到场不等于相信或认可。

退出条件：

- 4—6 人任务至少需要两人真实投入；
- 一个命令不能移动或消费其他人的资源；
- 移除提案者后，追随可能消散、替代或制度化，结果由底层条件产生；
- 非成员可以拒绝、谈判、离开或加入；
- group/leader 标签没有状态转移权限；
- 固定压力但移除符号来源时不得自动生成崇拜；固定仪式但移除实际投入时不得生成稳定秩序；religion/ritual/sacred/legitimacy/order recognizer 消融不改 event ledger 或 state hash。

### M8 联合矿镇、read-v2 与游戏判断界面

类型：串行集成阶段；完整社会证据依赖 M7A/M7B，当前完成 Owner 显式授权的本地八人 parent reference。

状态：`M8-v2 LOCAL INTEGRATED REFERENCE VERIFIED / STOP REACHED / 72-PRODUCTION NOT AUTHORIZED`

`CURRENT_EVIDENCE` 历史 config-v10/M8-v1 仍作为回归层保留；当前具名 factory 已完成 parent config-v13/M8-v2 八人 `mcsk-game-read-v2`、source/grant/four-pack-bound session/service、`fixed_scene_v2` 与桌面/移动 public/self/audit 收据。relation/threat-contact/coordination/ritual/legitimacy/order 只读可用，religion/sacred 未授权；全部 adapter/certificate/recognizer 均无写权。完整接口、验证和停止线见 [父级集成合同](./resident-agency-parent-integration.md) 与 [八人 game-read-v2 集成](./resident-game-read-v2-integration.md)。

`DECISION`（D5）M8 使用 4—8 人联合夹具；只有 M7B 4—6 人机制 gate 与该联合 gate 的成功/失败/边界/反事实、守恒、replay、隐私和 recognizer 消融全部通过，才允许另开 72 人 K3 压力扩展。72 人不要求命中六条人工路径，不证明首次形成，也不等于 production/release。

`DECISION`（D6）M8 的 read-v2 必须把 public/self/audit 实现为同一快照的三种证据投影，而不是三份真相或同一完整 payload 的界面遮罩。public 不含私意；self 只增加指定 actor 当时拥有的私有理由/知识；audit 可读完整因果责任但逐项标明类型、所有者、来源、时点、推断和未知。视图选择不改变 state hash；账号到视角的授权映射未关闭前不得进入 production。

`PROPOSAL` 责任：

- 新建版本化 read model，不修改 `mcsk-game-read-v1`；
- 展示身体需要、目标来源、候选/未选理由、资源账、规则证据、关系互动与伤害链；
- 在获授权视角中区分自然主义世界事实、主体超自然信念、公开主张、逐人见证与只读神圣性/合法性/秩序推断，不在前端补写共同知识；
- 先接 4—8 人联合机制矿镇，再扩 K3 72 人压力规模；
- K3 六路径只作为比较基准，不能预写为自治结果；
- 地图、动画和角色称谓仍是表现层，不改 state hash。

退出条件：

- 页面能回答“为什么做、为什么没做、知道什么、缺什么、谁影响了他”；
- 私有动机不泄漏到公共视角；
- 首批资源、人口、伤亡和在途状态可对账；作物只在后续扩展获批并形成权威状态后加入，不以占位字段通过；
- 72 人扩展只有在小夹具全通过后进行；
- 桌面和移动验收、API fail-closed、replay/hash、旧页面回归全部通过。

## 3. 并行执行与写权限

后续代码阶段采用以下固定所有权：

| 工作流 | 推荐写范围 | 并行限制 |
| --- | --- | --- |
| Contract / state | versioned config、state、event contracts、migration tests | 单独 worktree；合入前其他实现只读 |
| Body / ecology | 身体与环境独占模块、专项 fixtures | M2 冻结后可并行，不能同时改 shared reducer |
| Agency / learning | need、goal、rule、selector、learning 模块 | selector 单一 owner |
| Relations / social | relation、care、threat、proposal/ritual 或 group 独占模块 | M7A/M7B 分 worktree，共享 schema 先冻结；不另建宗教写权 |
| Read model / UI | 新 read version 与 UI | 不得猜字段；只消费已冻结 DTO |
| Experiments / audit | fixtures、counterfactuals、recognizers | recognizer 保持只读，不进入 selector |
| Parent integration | shared reducer、service factory、文档、最终测试 | 只有父任务拥有整合写权 |

每个代码 Goal 开始前必须：

1. 建 current REQ 与独立 `codex/REQ-*` 分支/worktree；
2. 读取 AGENTS、prototype rules、auto index 和本诊断；
3. 冻结 staged file list 与唯一写 owner；
4. 先跑相关旧回归；
5. 在实现前登记新 config/event/read-model 版本与回退策略。

## 4. Copy-ready Goal 提示词包

使用方法：

- 本提示词包只提供 `/goal`；仓库核对、文件所有权、依赖、风险与验证设计是每个 Goal 的首个检查点，不再作为另一个可同时启动的命令。
- 一次只启动一个串行 Goal；只有依赖图明确标记 parallel、共享合同已经冻结且写入范围隔离的 Goal，才可在独立 worktree 同时启动。
- 首个检查点必须先把执行计划、写入范围、回退和验证方案记录到当前 REQ；若发现未决阻塞，就停在计划检查点，不进入实现。
- 每个 Goal 独立完成或明确阻塞，并在自己的阶段边界停止，不自动启动下一 Goal。
- 下列 Goal 均小于 4000 字符；如仓库事实变化，以当前索引和 REQ 为准。

### Packet 1：Owner 决策与正式规则合同

```text
/goal
Outcome：把居民行动诊断转成可实施但仍可证伪的正式产品/系统合同，得到 Owner 可逐项确认的 D1—D8 决策包和 3—4 条 outcome-level 需求。
Scope：只改当前 REQ、居民行动诊断/路线及必要索引；不改代码、fixture、API、UI、历史证据。
Constraints：区分 DECISION/CURRENT_EVIDENCE/PROPOSAL/UNKNOWN；马斯洛不默认固定金字塔；权威世界保持自然主义而居民可持有有来源的超自然信念；不使用好人/暴徒/领袖类型池、万能 utility、全局关系分或宗教/社会标签赋能；未确认参数保持 UNKNOWN。
Required reading：AGENTS.md、prototype rules、docs/README.md、resident-agency-system-diagnosis.md、symbolic-meaning-ritual-order-evidence.md、MCSK P0、K1、K2、framework §5/§7/§8/§14。
First checkpoint：先只读核对当前 REQ、D1—D8、证据标签、目标文档、依赖、风险、验证与停止边界；把执行计划写入当前 REQ，确认无未决阻塞后才进入逐项决策，不得改运行时代码。
Verification：每条需求有成功/失败/边界/反事实；旧 P0/P1 边界变更被显式记录；相对链接、文档 validator、git diff --check 通过。
Iteration：每次只解决一个 material decision；记录 Owner 原话、影响和安全默认。
Stop：D1—D8 已确认或明确保留为不阻塞的 Owner gate；不得开始实现。
```

### Packet 2：权威状态、版本与夹具骨架

```text
/goal
Outcome：建立一个 opt-in、可 replay、可审计的居民行动状态/事件基础，使后续身体、目标、学习和关系工作不会破坏旧语义。
Scope：按首个检查点确认的执行计划修改 versioned config/state/event contracts、reducer、migration/snapshot tests 和文档；不实现完整身体动态、selector、社会行为或 UI。
Constraints：遵守 D6 A 的三视角语义分区、D7 A 的参数注册/状态生命周期与 D8 A 的自然主义事实边界；config-v1/v2/v3 与 game-read-v1 保持回归；字段单一权威；超自然内容只可为 actor-private belief/public claim/read-only inference；无 view/scope/source/authorization 或显式注册的参数包/状态时 fail closed；私有数据不得靠前端遮罩；宗教/社会标签/recognizer/story 无写权；不填实际默认值；无 broad staging；不手改 auto_index。
Required reading：AGENTS.md、prototype rules、auto index、active REQ、diagnosis/roadmap、World Step movement spec/plan、model.py、state.py、contracts.py、engine.py、game_read.py。
First checkpoint：先只读核对 schema ownership、版本依赖、迁移/回退、独占文件清单、负向合同与回归矩阵；把执行计划写入当前 REQ，确认接口无未决阻塞后才修改合同。
Verification：新旧 schema contract、event parents、snapshot resume、byte-exact legacy、public 无私意、self actor 隔离、audit 类型/来源、事实/超自然信念/主张/推断分区、unknown view/scope/source fail-closed、payload negative、view-only state-hash 零差异、recognizer-off 与 git diff 检查通过。
Iteration：最小 schema→reducer→events→fixture→migration；每步先测试后扩字段。
Stop：基础合同与最小空行为 fixture 通过；不要进入 M3。
```

### Packet 3A：身体稳态与基础伤病

```text
/goal
Outcome：让具体身体随时间、环境和实际消费/休息/受伤发生可追溯变化，并真正限制行动、恢复或死亡。
Scope：只实现已批准的 M3A 状态、被动演化、基础身体操作、fixtures/tests 和系统文档；不做作物、通用目标选择、关系或社会解释。
Constraints：遵守 D7 A，只用显式 CALIBRATION_ONLY/PROPOSED_FOR_HOLDOUT 参数包并分离校准/验收；不压成单一 stress；每次变化有父事件；World Step 同步结算不退化；玩家死亡后世界可继续；旧 lifecycle fixtures 保留；疾病、传染、公共卫生和专业医疗均不进入首批；无隐藏速率/阈值默认。
Required reading：active REQ、diagnosis/roadmap、M2 contract、K2 §3—§5、engine lifecycle/body effects、live_mine_world eligibility、movement spec。
First checkpoint：先只读核对 M2 冻结合同、现有 stress/consume/lifecycle/live eligibility、各身体通道父因、能力影响、隐私和反事实；把切片顺序、写入范围与回归计划记入当前 REQ 后才实现。
Verification：每通道单条件反事实、能力 penalty、恢复/死亡、alive-but-ineligible 回归、snapshot/replay、旧 tests、git diff/check。
Iteration：先营养/饮水→热负荷→睡眠/疲劳→伤势/恢复→年龄/死亡；任何通道失败先修最早上游。
Stop：M3A fixtures 全通过并记录限制；不进入 M4。
```

### Packet 3B：最小生态、资源与庇护支撑

```text
/goal
Outcome：建立支撑首个生存切片的最小可生存世界，使食物、水、燃料、庇护和可达采集成为真实供给与风险，而不是静态装饰。
Scope：只实现 D2 A 已批准的 M3B 最小环境/资源动态、动作、fixtures/tests 和文档；通过 M2/M3A 冻结接口交互；不做完整天气/季节、作物生命周期、人格、学习、关系或领导。
Constraints：遵守 D7 A，只用显式参数包并分离校准/holdout；环境/库存/在途/消费/转化/损失守恒；建筑标签无效果；最低限度环境温度只经地点/暴露/身体起效；旧 food/ore/marker 回归；不得用静态作物或季节标签假装后置范围已实现；无隐藏容量/风险默认。
Required reading：active REQ、diagnosis/roadmap、M2/M3A contracts、K2 §5、K3 资源边界、model/engine accounts、movement spec。
First checkpoint：先只读核对 M2/M3A 接口、资源账户、时间尺度、旧 food/ore/marker 语义和各生态反事实；把守恒规则、独占文件、切片顺序与回退记入当前 REQ 后才实现。
Verification：严寒与庇护、资源不可达、采集/搬运风险、恢复、无来源增量、snapshot/replay 和旧回归；确认疾病、完整天气/季节与作物状态零越界写入。
Iteration：先最低限度环境温度/住所/燃料→水→可达采集/搬运→风险与损失；逐层守恒。
Stop：最小生态能持续运行并通过反事实；不开始 agency。
```

### Packet 4A：Need→Goal→Candidate→Choice

```text
/goal
Outcome：把 live 居民从资源阈值反射器升级为可解释的目标驱动主体；需求变化首先改变目标和候选，而不是只改 UI。
Scope：实现 M4A need/goal/selector、必要事件与 tests；复用 M2—M3；暂不实现完整人格、通用学习、关系、暴力或领导。
Constraints：遵守 D7 A 的责任注册、calibration/holdout 和缺包 fail-closed；候选只来自本人知识/可供性；无目标词/脚本泄题；先硬约束再情境化偏序，不压成万能 utility；保留未选项；随机只处理有来源候选间未决；remain 有具名原因；玩家只替换选择输入，不能绕过 attempt/settle。
Required reading：active REQ、diagnosis §4/§6、roadmap、M2—M3 contracts、K1 §2.2/§6、framework §5、engine candidate/select、live intent。
First checkpoint：先只读核对身体/生态冻结合同、World Step resolver、live intent 与等待证据，定义 NeedSignal→Goal→候选→可行性→比较的接口和反事实；把实施与回退计划记入当前 REQ 后才改 selector。
Verification：饥饿/低温/伤势单改量、同需求不同知识/路径、无可供性、goal pause/replace、player/NPC same-chain、12-step wait 分布回归、snapshot/replay。
Iteration：Need→Goal→candidate→feasibility→comparison→live integration；每层记录首个失败。
Stop：最小生存夹具能解释行动和等待；不进入学习/社会层。
```

### Packet 4B：成人个性与初始常识

```text
/goal
Outcome：让成年居民从 step 0 起具有可追溯、可区分但不预定社会结局的个性先验和最低生活常识。
Scope：实现已批准的人格先验、成人 rule seed、events/config/tests 和 M4A 集成；不实现结果学习、关系、暴力或群体。
Constraints：遵守 D7 A，六类责任的表示/分布/更新只经显式参数包与独立 holdout 关闭；只实现 D3 A 六类责任；个性只调节估计/阈值/显著性/坚持/更新，不直接输出动作；无人格/社会类型池或 personality score；每条规则有来源/置信/适用域；新生儿不自动获得成人知识；legacy profile/practice 需显式迁移或兼容，choice seed 不得冒充人格或隐式默认。
Required reading：diagnosis §6.5—§6.6、roadmap、M4A contract、civilization profile/practice、K1 §2.3—§2.5、framework §14。
First checkpoint：先只读审计 legacy `_PROFILE_FIELDS`、practice fragment 与 M4A 接口，核对 D3 六类责任、四类规则来源、新生儿边界和双情境单轴反事实；把表示评估、迁移、兼容与删字段条件记入当前 REQ 后才实现。
Verification：单轴多情境反事实、不同成人最低生存、删除显示名不改机制、无社会答案 seed、snapshot/replay、旧 E13/profile tests。
Iteration：先规则来源→最小轴→M4A 接入→成人 fixture→新生儿边界；轴不能证伪就移除。
Stop：成人差异可解释且不靠 ID/职业/社会类型；不做 M5。
```

### Packet 5：通用学习与规则修订

```text
/goal
Outcome：让居民能从本人实际取得的结果、他人可见示范与有来源表达中形成、修订、停用或遗忘通用规则/信念，并在下一次选择中产生可证伪贡献。
Scope：实现 M5 learning/revision、source lineage、rule/belief lifecycle、fixtures/tests 和文档；D8 只允许自然/超自然解释共享同一学习责任，不实现关系、仪式协调、宗教组织、暴力、领导或开放式 LLM 学习。
Constraints：遵守 D7 A 与 D8 A，记忆/学习容量、更新、衰退、检索和停止均须显式参数包、来源阶段与 calibration/holdout；压力不自动生成信仰；不能读取他人私意；共同源不算独立印证；未观察者不更新；规则/信念历史不物理删除；学习不绕过能力/可供性或产生超自然物理效果；不以故事/K3/recognizer/验收结果在线调参；旧 E03/E13 证据保留。
Required reading：diagnosis §6.6—§6.7/§6.10/§8.8、symbolic evidence §2—§5、M4 contracts、K1 §2.4/§4、K4 H-12、memory.py、civilization practice、contracts 禁用项。
First checkpoint：先只读核对 legacy SourceMemoryAdapter/E13、来源独立性和规则/信念生命周期，预注册 success/failure/unobserved/common-source/unavailable-capability 及 S01/S02/S06 对照；把迁移、消融、写入范围与验证顺序记入当前 REQ 后才实现。
Verification：既有五组对照、同压力不同来源的信念分叉、无符号来源不生成象征候选、失败多分支、第二次候选差异、supersede/forget replay、source ablation、snapshot/resume、旧回归。
Iteration：亲历→观察→来源→修订→遗忘；每类只加一个最小 fixture。
Stop：规则对选择有实际贡献且无全知泄漏；不做社会关系。
```

### Packet 6：关系与有成本照料

```text
/goal
Outcome：让照料、求助、合作和回避由具体关系证据进入普通目标选择，并承担真实时间、物资、风险和机会成本。
Scope：实现已批准的 relation evidence、care actions、更新/衰减/迟滞、fixtures/tests 和 read-contract draft；不实现攻击、领导或 group state。
Constraints：遵守 D7 A，关系/照料更新、衰退与迟滞只经显式参数包和独立 holdout；无万能 relationship_score；声誉不是全局属性；关系依据本人经历/相信版本，身体资源依据结算；care/family 标签无授权；无人观察不造公开声誉。
Required reading：diagnosis §6.8、roadmap M6、M3—M5 contracts、K1 §7、K2 §4、framework §7、analysis care 边界。
First checkpoint：先只读冻结 actor→actor 关系维度、事实/观察/归因/声誉边界和照料动作成本，预注册受伤照料等六类反事实；把合同、写入范围、隐私与回退计划记入当前 REQ 后才实现。
Verification：六类反事实、领域相反信任、照料机会成本、失败救援、误归因、privacy/source lineage、recognizer-off、snapshot/replay。
Iteration：relation event→care candidate→outcome attribution→reputation projection；先个体边后网络摘要。
Stop：关系能解释选择且不成为宏观魔法；再拆 M7A/M7B。
```

### Packet 7A：威胁、暴力与恐惧

```text
/goal
Outcome：建立可失败、可逃离、可抵抗且可追溯的威胁—暴力—恐惧—服从闭环，不把信号或武器变成强制按钮。
Scope：只实现 M7A 专属状态/动作/fixtures/tests；使用 M6 relation 与 M3 body；不实现 leader/group recognizer 或 UI 美术。
Constraints：遵守 D4 A、D6 A 与 D7 A：权威层分离 intent/attempt/contact/body/resource/observe/attribute，默认 read/UI 抽象且非写实，展示配置不改变状态哈希；分区私有意图、公开后果和审计记录；信号不直接转移资源，武力能力不直接写 fear，被迫服从不等于认可，伤害/夺取分别结算；伤势/可信度/恢复/内容参数只经显式包与独立 holdout 关闭，当前保持 UNKNOWN。
Required reading：diagnosis §6.8—§6.9、M3/M6 contracts、K1 §6—§8、K2 §9、framework §8.2/§10.5。
First checkpoint：在独立 worktree 先只读冻结要求/威胁解释、候选回应、攻击结算链及与 M7B 的共享 schema；把文件所有权、风险、回退和反事实计划记入当前 REQ，确认共享合同无阻塞后才实现。
Verification：同措辞能力可见性对照、不可见历史、逃离路径、攻击失败不产生伤害/转移、伤势恢复、无人观察不形成公开声誉、被迫服从/认可分离、resource/body conservation、replay；只改展示强度时事件账、状态哈希与后续轨迹相同。
Iteration：threat interpretation→options→attack settlement→fear/attribution；任何直接宏观写入立即停止。
Stop：M7A 独立通过并输出共享接口；不合并 M7B 语义。
```

### Packet 7B：领导与群体

```text
/goal
Outcome：让局部领导、公开仪式、合法性证据和群体边界从重复的逐人协调、投入、成功/失败和退出中被识别，而不是由头衔、符号或 group agent 直接行动。
Scope：实现 M7B proposal/ritual/participation/join/exit evidence、4—6 人协调 fixture、只读 certificates/tests；仪式只由普通动作与真实成本组成，不实现客观神迹、完整宗教组织、祭司特权、战争、国家、全局合法性或 UI。
Constraints：遵守 D5 A、D7 A 与 D8 A；首领/解释者意图只是一个人的意图；命令或仪式不能移动他人；membership/priest/sacred/legitimacy 不授予能力；每人分别接收/解释/参与/拒绝/退出；被迫到场不等于相信或认可；recognizer rename/off 不改变轨迹；不按凝聚/合法性/领导总分切换；本 Goal 不进入 72 人。
Required reading：diagnosis §6.9—§6.10/§8.8、symbolic evidence §2—§6、M5/M6 contracts、K1 §8、K2 §9、framework §8、civilization recognizer 边界。
First checkpoint：在独立 worktree 先只读冻结提案/符号→逐人接收/解释→响应→普通动作投入→结算→退出链、权威/合法性维度和只读证书，并核对与 M5/M6/M7A 的共享 belief/relation/authority evidence；把文件所有权、回退与夹具计划记入当前 REQ 后才实现。
Verification：多人共同任务、S03—S05/S07—S10、竞争提案者、提案者/载体移除、非成员拒绝/加入/退出、至少两人真实投入、certificate/ritual/sacred/order 消融、资源/身体/人口守恒、snapshot/replay；加入完全因果隔离旁观者时焦点链不变。
Iteration：proposal→responses→participation→repeat→certificate；先无暴力合作，再接 M7A 证据。
Stop：4—6 人夹具通过且标签无因果权；等待父任务集成。
```

### Packet 8：read-v2、可视化与联合矿镇

```text
/goal
Outcome：交付一个可实时运行、可作为游戏观看、又能判断居民为何行动或等待的矿镇页面；每个解释都能下钻到允许公开的证据。
Scope：实现 read-v2、service adapter、UI、联合 4—8 人 fixture/session、tests/browser receipts 和文档；小夹具通过后才允许另开 72 人扩展。
Constraints：遵守 D5 A、D6 A、D7 A 与 D8 A；4—8 人联合 gate 的参数/seed/窗口/容差/性能包须显式注册并与 holdout 隔离；保留 read-v1；完整 audit payload 不交付给 public/self 后再遮罩；世界事实、主体超自然信念、公开主张、逐人见证和只读推断不得混写；无 view/actor scope/source/authorization/approved pack 即 fail closed；UI 不猜真值、不反写世界或补共同知识；recognizer 标明 read-only；地图/动画不改 state hash；K3 路径不是调参或脚本目标；授权映射未关闭且本 Goal 不进入 72 人或 production。
Required reading：diagnosis/roadmap、symbolic evidence、M2—M7 contracts、game_read.py、fixed_scene UI README/app validator、K3 evidence boundary、UI project rules。
First checkpoint：先只读核对 M2—M7 冻结 DTO，冻结 game-read-v2 三视角、严格 validator、4—8 人集成边界、桌面/移动验收和旧 v1 回归；把接口、文件所有权、回退和浏览器收据计划记入当前 REQ 后才实现。
Verification：为什么做/没做、资源/身体/关系/信念/仪式证据、4—8 人成功/失败/边界/反事实、因果隔离旁观者、public 无私意、self actor 隔离、audit 类型/来源/时点、事实/信念/主张/推断分区、UNKNOWN/REDACTED、谎言与未观察负向、payload negative、view-only hash 零差异、religion/ritual/sacred/legitimacy/order recognizer off/rename、API fail-closed、pagination/hash、desktop 1280×800、mobile 390×844、old fixtures/full regression。
Iteration：DTO→server tests→UI shell→one resident inspector→world timeline→browser acceptance；字段缺失回到 contract，不在前端补写。
Stop：4—8 人联合页面和收据通过；72 人、Railway 和 production promotion 必须另开 Goal。
```

## 5. 总体验收与停止规则

整个项目只有同时满足以下条件，才可以说“居民行动模型闭环”，不能以页面好看或单一实验 PASS 替代：

- 身体/生态会在无人下命令时被动演化；
- 失衡能形成目标并改变候选；
- 个性和规则差异有单条件反事实；
- 规则能因本人实际取得的结果被修订；
- 关系依据经历/归因更新并影响下一选择；
- 照料、威胁、暴力和协调都有真实成本与失败；
- 领导和群体只从逐人行动重算，标签关闭不改世界；
- 权威世界事实与居民超自然信念分区；压力不自动生成宗教，公开仪式逐人接收并真实结算，神圣性/合法性/秩序识别器关闭不改世界；
- 每一步可 replay、可审计、守恒、隐私安全；
- `DECISION`（D6）UI 能按 public/self/audit 视角解释“为什么”，但不会泄漏角色不知道的真相或把审计推断伪装成事实；
- `DECISION`（D5）4—6 人机制与 4—8 人联合夹具通过后，72 人独立压力扩展仍保持同一语义；
- Python reference、Godot production、实验 PASS 和 Railway 页面分别报告，不互相冒充。
