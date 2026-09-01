# REQ-20260812：居民成长学习、经验推断、求知与危险警告

建立一份独立、可评审、可反事实验收的产品/系统合同和串行实施门禁，同时保持 REQ-20260804 的既有完成结论与全部运行时证据不变。

| 交付对象 | 要做什么 | 当前状态 |
| --- | --- | --- |
| 权威系统合同 | 把十条 Owner 规则压缩为四项结果，冻结正常、失败、边界、反事实和写入权限 | [合同 v1.2](../../../../docs/systems/resident-developmental-learning-warning.md) 为 `REVIEWABLE`；P1 实现边界与 D1=B 已记录 |
| 独立 active REQ | 保存身份、范围、串行包、验证、停止条件和证据记录 | 本文件为唯一 current carrier，`ACTIVE / REVIEWABLE / GOAL_1_P1_VERIFIED / P2_P7_NOT_AUTHORIZED` |
| P1 reference foundation | 只回答真实来源、事实发生时感知、公开发送、逐人送达、转告链、生命周期和三视图 | [v14/v14/v12 foundation](../../../../docs/systems/resident-information-lineage-foundation.md) 已实现；P2—P7 未启动 |
| 基线与回归证明 | 证明 P1 确定、可恢复、隐私分层且旧版本隔离 | P1 26/26、旧聚焦 65/65、resident root 171/171、World Step 33/33、M8/session/server 26/26、文档、索引和保护检查全部通过 |

> **2026-08-12 / Goal 1 授权更新：** Owner 已用独立 `/goal` 授权且仅授权 P1“来源、感知与消息谱系基础”的实现、测试、文档和独立验收。下文“Goal 0 未授权实施”的历史措辞只描述 Goal 0 当时的停止边界，不再阻断本次 P1；P2—P7、行动选择器、UI、M8-v2 和生产能力仍未授权。

## 决策与执行入口

### D1 已关闭：有经验的成年人资格

**Owner 决策：** 2026-08-12 明确选择 B。

| 选项 | 产品影响 | Owner 结论 |
| --- | --- | --- |
| A. `capable` 即可 | 覆盖面最大，但会把成年年龄误当作实际经验 | 未选 |
| B. `capable` 且本领域至少一次本人已结算实践 | 最小可追溯资格；成功或失败都可作为经验 | `CONFIRMED` |
| C. 需要多个独立已结算实践根 | 证据更强，但还需另定最少根数量 | 未选 |

- **生效规则：** 已经 `capable`，且本人在同一经验领域至少有一次已结算并取得明确成功或失败反馈的实践；一次即可。仅成年、观察、听说、推断、收到回答、未结算 attempt、情境阻塞或他人实践不计。
- **资格不明：** 不进入匿名案例集合；P3 必须先冻结稳定、可审计的同一经验领域绑定，领域缺失或不一致时 fail closed，不得以年龄、人格、语义相似或随机值补齐。
- **Goal 0 历史结论：** D1=B 已关闭当时唯一待决项；Goal 0 文档验收已完成。
- **可以继续：** Owner 只授权 P1 reference 的实现、测试、文档、code-indexer 生成索引和独立验收。
- **当前阻断：** P2—P7、Goal 2、fixture、参数、结果档案、UI、M8-v2 与生产能力仍被阻断。

## 身份、状态与范围

- **Canonical ID：** `REQ-20260812-resident-developmental-learning-warning`。
- **主标题：** 居民成长学习、经验推断、求知与危险警告。
- **Artifact type：** 独立 active requirement card；权威产品正文为 [系统合同](../../../../docs/systems/resident-developmental-learning-warning.md)。
- **版本：** `v1.2 / 2026-08-12`。
- **文档状态：** `REVIEWABLE`。
- **交付状态：** `GOAL_1_P1_VERIFIED / P2_P7_NOT_AUTHORIZED / OWNER_D1_CONFIRMED_B`。
- **Owner / 读者：** Owner；产品、模拟器研发、测试和后续验收人员。
- **别名、合并、拆分：** 无别名、无合并、无拆分；不是 REQ-20260804 的修订版。
- **Release scope：** 产品/系统合同、P1 v14/v14/v12 reference、预注册测试、独立验收证据、生成索引和仓库入口。
- **最危险误读：** `P1_REFERENCE_ONLY` 只证明信息底座，不表示 P2—P7、参数、UI、M8-v2、产品或生产能力已经实现或获准。

### 允许范围

- 实现精确 `config-v14/state-v14/event-v12` 的 P1 contract、journal、state、engine、storage/replay 与 public/self/audit 只读视图。
- 新增写代码前预注册的四个 `test_resident_information_lineage_*` 文件，共 26 项测试；运行旧 resident、World Step、parent、M8 和 privacy 回归。
- 更新本 active REQ、权威系统合同、P1 foundation、`AGENTS.md`、`docs/README.md` 和 simulator README。
- 代码完成后只用 code-indexer 生成索引，并运行 strict validator、相对链接、空白、Git 与保护锚点检查。

### 明确非范围

- 不实现 P2—P7：不做童年记忆转换、成年经验推断、求知回答、危险判断、警告动机，也不接行动选择器。
- 不修改 config-v1—v13 语义、既有 fixture、参数、结果档案、UI、M8-v2 或 REQ-20260804；不改写历史收据。
- 不手改 `.cursor/rules/auto_index/**`；只能在代码完成后由 code-indexer 生成。
- 不 stage、commit、push、stash、clean 或回退共享脏工作区。
- 不启动、生成或起草下一个 `/goal`；后续包只写依赖与门禁。
- “分享欲”、无请求普通教学和闲聊动机保持 `UNKNOWN / OUT_OF_SCOPE`，不得以随机、空闲、人格或固定频率补默认行为。

## 四项产品结果

正式规则、失败语义、反事实和验收只在 [权威系统合同](../../../../docs/systems/resident-developmental-learning-warning.md) 维护；本 REQ 只保存执行入口。

| 结果级需求 | 完成结果 | 主要边界 |
| --- | --- | --- |
| 成长学习 | dependent 只保留本人亲见/亲闻且有来源的童年观察；capable 转换只产生低置信未实践规则 | 无自动成人知识/人格/规则；学习不写 capability 或熟练度 |
| 成年推断与实践 | 观察 → 推断 → 实践 → 反馈 → 修订 → 重新实践；合格相似案例只形成匿名个人判断 | 无案例为“不知道”；不读全球经历、他人私意或私有库存 |
| 求知与回答 | active Goal 无已知办法时可求知；实际收到且有相关有来源知识者才可选择回答 | ask/answer 分别占行动；被动听见不占；回答不直接写接收者知识 |
| 危险判断与警告 | 行动危险与遗漏危险均可形成有来源判断；警告、回应和接力有行动成本与完整根链 | 公开消息不是事实；同根不独立；可过期、反证和修订；零越界写入 |

## 十条 Owner 规则追踪

| # | 已确认规则 | 合同落点 | 验收入口 |
| --- | --- | --- | --- |
| 1 | dependent 只保存亲见/亲闻且有来源的童年观察 | 需求一 | observation/source/arrival 消融，零自动成人知识 |
| 2 | capable 时只转换年龄、能力、证据相符的低置信规则；未经实践不熟练 | 需求一 | 零合格记忆、能力不符、未实践/熟练对照 |
| 3 | 成年学习六段循环 | 需求二 | 第一次 feedback → revision → 后续重新实践 |
| 4 | 受限相似经历、匿名综合、零案例不知道 | 需求二 | 地点/真实交往资格、root 去重、匿名/audit、零案例 |
| 5 | Goal 无办法才求知；回答者实际收到且有相关来源 | 需求三 | Goal、arrival、回答者 rule-head 三类消融 |
| 6 | 行动/遗漏危险均可判断，警告保存来源、判断者和不确定性 | 需求四 | 两类风险、无来源 `UNKNOWN`、生命周期 |
| 7 | 主动交流各占一个主要行动，被动听见不占 | 共同规则、需求三/四 | ask/answer/warn/respond/relay settlement 对照 receipt |
| 8 | 一条公开消息同场多人接收，多人同 Step 分别参与 | 共同规则、需求三/四 | 一次发送、多份逐人 delivery、独立行动 |
| 9 | 最初来源、完整接力、同根去重、过期/反证/修订 | 共同规则、需求四 | relay ablation、root count、TTL/refute/revise replay |
| 10 | 分享欲、无请求教学和闲聊保持未知/排除 | 非范围 | 有知识+同场+空闲仍不自动发言 |

十条规则均有唯一产品落点；已确认 D1=B 只收窄规则 4 中“有经验”的案例资格，不授权其他默认行为。

## CURRENT_EVIDENCE 与缺口判断

| 结论 | 当前证据 | 本 REQ 判断 |
| --- | --- | --- |
| dependent 可记录普通直接观察/实际 signal | `engine.py:3002-3069`、`state.py:2628-2728` | 可复用观察基础，但没有童年类型、年龄上下文或成长转换 |
| dependent 旧路径仍自动获得 M4A survival knowledge | `engine.py:816-855`、`resident_parent.py:226-239,398-464` 及既有 adult lifecycle tests | `CURRENT_EVIDENCE / NEW_CONTRACT_GAP`；新 opt-in 路径必须处理，旧证据保持不变 |
| 成长只改 stage/life_stage 并保持 adult prior/rules 为空 | `engine.py:2466-2483`、`state.py:2101-2119` | 没有童年记忆 → 低置信未实践规则转换 |
| M5 有来源、root 去重、实践结果修订与 recall | `engine.py:3683-3895`、`resident_learning.py:1246-1465` | 只部分覆盖成年循环；缺独立推断、熟练门禁、合格案例综合和完整再实践验收 |
| 当前 demonstration 只以摄取时地点过滤历史 settlement | `engine.py:3708-3712,3786-3792`、`state.py:2896-2907` | 不能证明事实发生时实际见证，后续包必须先冻结历史共处证据 |
| M4A 能识别 Goal 无 known affordance | `resident_agency.py:1047-1177` 及 agency lifecycle tests | 可作为求知触发，但当前没有知识请求或回答 |
| M6 care request 与 signal 有实际行动/送达基础 | `resident_relation.py:963-1045`、`engine.py:6777-6884` | 仅窄先例；没有 ask/answer/warn/respond/relay 语义与来源校验 |
| 广播 signal 可逐人接收，World Step 逐人分别准备 | `engine.py:2038-2109,6842-6884` | 可复用 fan-out 基础；当前每人只取 `eligible[0]`，不得晋级为未授权注意力规则 |
| M5/M6 已有共同根去重 | `resident_learning.py:1272-1359`、`resident_relation.py:772-835` | 可复用 root 原则；signal 没有最初来源、完整接力或消息修订字段 |
| M7A 有胁迫解释、实际后果和私有归因 | `resident_threat.py:397-557` | 不是通用行动/遗漏危险判断；不可冒充新能力 |
| M7B 有多接收者逐人记录 | coordination contract/runtime/tests | 仅 coordination standalone 参考，不证明通用知识回答或警告 |

只读审计发现的冲突均记录为 `CURRENT_EVIDENCE / GAP`；本 Goal 不选择实现方式，也不改代码。

## 串行工作包与同步门禁

后续包的权威详细边界见系统合同。P1 已获独立授权并完成实现与独立验收；P2—P7 均为 `NOT_STARTED / NOT_AUTHORIZED`。

| 包 | 必须先满足 | 当前阻断 |
| --- | --- | --- |
| P1 来源、感知与消息谱系基础 | 本合同通过评审；版本、视角、replay、伪造反事实冻结 | `P1_VERIFIED`；Goal 1 到此停止，不生成或启动 Goal 2 |
| P2 成长观察与 capable 转换 | P1 独立通过 | 不得修改旧 v8/v9/v13 或 REQ-20260804 证据 |
| P3 成年推断、案例综合与实践循环 | P1—P2 通过；D1=B 已记录；同一经验领域绑定已冻结 | 未获独立实施授权；领域不明、资格不足或零案例时必须 `UNKNOWN` 并 fail closed |
| P4 求知与回答行动 | P1—P3 通过 | 不得以 care request 或 current Q 假装已有知识问答 |
| P5 危险判断、警告、回应与接力 | P1—P4 通过 | 不得把 M7A 胁迫、脚本 warning 或随机动机当通用能力 |
| P6 Parent 与只读投影集成 | P2—P5 独立反事实、replay、隐私全过 | 不得回写 parent-v13、M8-v2、UI 或既有 receipt |
| P7 独立验收与晋级评审 | P6 exact binding 与旧回归全过 | reference PASS 不自动授权参数、holdout、72 人或 production |

同步规则：同一时刻只允许一个包进入实现；每包必须先写 exact version/binding、输入输出、失败边界、反事实和独立验收，再允许代码。任何缺来源、私有泄漏、行动绕过、root 伪独立、旧版本回归或越界写入都会停止当前包，后续包保持未授权。

## Goal 0 计划与里程碑

- [x] 读取 `AGENTS.md`、global/index_governance/prototype、auto_index/process_insights、REQ-20260804、diagnosis/roadmap 及 body、Need/Goal、adult、learning、relation、threat、coordination、parent、game-read-v2 合同。
- [x] 以三路只读侦察覆盖成长、成年推断/求知、signal/警告；主 Agent 复核原始代码证据和冲突。
- [x] 创建独立 active REQ 与四项结果级权威系统合同。
- [x] 只更新允许的 `AGENTS.md` 与 `docs/README.md` 当前入口。
- [x] 运行 adult/agency/learning/signal 聚焦回归。
- [x] 对合同执行 `prd --strict`，对 REQ 执行 `decision --strict`，并运行本地 PRD 外层校验。
- [x] 检查全部相对链接、尾随空白、`git diff --check`、变更清单、staging 和受保护路径组合 hash。
- [x] D1=B 已记录；全部验证已重跑，最终完成度审计通过。

## Goal 1 / P1 首检查点（2026-08-12，写代码前冻结）

**结论：** 三路只读侦察和主 Agent 原始代码复核均未发现需要 Owner 决定的业务分歧；`config-v14/state-v14/event-v12` 精确扫描为零命中，因此按 Owner 指定使用该三元绑定。P1 是 additive、显式 opt-in 的独立信息底座，不改变 config-v1—v13，不接入 selector、Goal、M8-v2 或 UI。

### 精确版本、绑定与写权限

| 项 | 冻结值 |
| --- | --- |
| config / state / event | `mcsk-ecosystem-config-v14` / `mcsk-ecosystem-state-v14` / `mcsk-ecosystem-event-v12` |
| P1 合同 / 状态 /读取 | `mcsk-resident-information-lineage-contract-v1` / `mcsk-resident-information-lineage-state-v1` / `mcsk-resident-information-lineage-read-v1` |
| 唯一合法迁移 | 精确 `config-v13 → config-v14`；保留 v13 全部字节语义并新增 exact `resident_information` 合同 |
| 上游承诺 | exact v13 parent contract SHA-256、`event-v11`、`state-v13`；v14 journal 必须显式使用 `event-v12`，replay/storage 不得按首事件猜版本 |
| 实现状态 | `P1_REFERENCE_ONLY`；只有 config-v14 启用；不得下放到 v1—v13 |
| 新事件种类 | `resident_information_fact_observed`、`resident_information_message_published`、`resident_information_message_delivered`、`resident_information_receipt_recorded`、`resident_information_message_relayed`、`resident_information_direct_interaction_recorded`、`resident_information_public_lifecycle_recorded`、`resident_information_private_lifecycle_recorded`、`resident_information_subject_revised` |
| 唯一写入面 | P1 自己的事实引用、私人观察、公开消息、逐人送达、私人 receipt、relay、真实直接交往证据、append-only 生命周期和 P1 当前 head；其余权威状态零写 |
| 明确禁止 | 不写知识、规则、能力、身体、库存、关系、Goal、行动选择、group/leadership/ritual/certificate/recognizer；不创建第二套社会行动引擎 |

新术语说明：`FactSource` 是对既有、已结算真实事件的内容寻址引用，不复制该事件的私密或库存载荷，也不创造第二份事实。

### 八类记录的 exact fields

所有对象均 exact-key；由 runtime 重算的 ID、hash、tick、sequence、root、hop 和 context 不信任调用方。`nullable` 字段也必须显式存在。

| 记录 | exact fields |
| --- | --- |
| `FactSource` | `schema_version,fact_source_id,root_source_id,source_event_id,source_event_kind,source_event_schema_version,source_event_sequence_u64,source_tick,location_id,space_id,source_payload_sha256,source_event_hash,truth_basis,safe_summary`；`truth_basis=WORLD/SETTLED FACT` |
| `PersonalObservation` | `schema_version,observation_id,observer_actor_id,age_ticks_u64,life_stage,perception_mode,observed_tick,observed_sequence_u64,location_id,space_id,context_event_id,direct_source_event_id,perception_evidence_event_ids,fact_source_id,root_source_id,content_commitment_sha256,uncertainty_status`；mode 仅 `visual_at_source` / `auditory_per_recipient_delivery`；不引入数值置信参数 |
| `Message` | `schema_version,message_id,message_type,sender_actor_id,public_content,public_content_sha256,truth_status,fact_source_id,root_source_id,direct_source_event_id,original_message_id,predecessor_message_id,relay_hop_u64,actor_path,sent_tick,sent_sequence_u64,location_id,space_id,expires_tick,signal_emitted_event_id,settled_action_event_id`；内容固定为 `PUBLIC_CLAIM_NOT_SETTLED_TRUTH` |
| `Delivery` | `schema_version,delivery_id,message_id,send_event_id,signal_id,signal_arrived_event_id,sender_actor_id,recipient_actor_id,delivered_tick,delivered_sequence_u64,location_id,space_id,fact_source_id,root_source_id,original_message_id,relay_hop_u64,payload_commitment_sha256,passive,major_action_count_delta_u64`；后二者固定 `true/0` |
| `Receipt` | `schema_version,receipt_id,recipient_actor_id,delivery_id,message_id,direct_source_event_id,received_tick,received_sequence_u64,location_id,space_id,fact_source_id,root_source_id,original_message_id,public_content_sha256,perception_mode,claim_truth_status,passive,major_action_count_delta_u64`；固定 `heard_by_explicit_delivery` / `UNVERIFIED` / `true` / `0` |
| `Relay` | `schema_version,relay_id,relay_actor_id,prior_receipt_id,prior_receipt_event_id,predecessor_message_id,relay_message_id,original_message_id,fact_source_id,root_source_id,relay_hop_u64,actor_path,hop_chain,relayed_tick,relayed_sequence_u64,new_send_event_id,settled_action_event_id`；`hop_chain` item exact `hop_u64,sender_actor_id,message_id,send_event_id,recipient_actor_id,delivery_event_id,receipt_event_id` |
| `DirectInteractionEvidence` | `schema_version,interaction_evidence_id,party_actor_ids,basis_kind,source_event_ids,occurred_tick,location_id,space_id,root_evidence_event_id,source_commitment_sha256`；两方 ID 排序且恰好两人 |
| `InformationLifecycle` | `schema_version,lifecycle_record_id,subject_kind,subject_id,root_source_id,previous_head_event_id,revision_u64,transition,from_status,to_status,reason_code,effective_tick,evidence_event_ids,new_subject_id,expires_tick`；status 仅 `active/expired/refuted/revised/replaced`，history 永不覆盖 |

`ROOT_ELIGIBLE_SETTLED_KINDS` 冻结为具体且有物理上下文的既有结算事实：`resource_transferred,resource_transformed,resident_care_settled,resident_body_support_applied,resident_body_state_changed,actor_born,actor_grew,actor_died,physical_object_seeded,object_relocated,object_state_changed,body_block_changed,resident_threat_contact_resolved,resident_threat_response_settled`。`world_initialized/time_advanced/action_settled/signal_emitted/signal_arrived`、任何 private/audit/claim、移动中的起终点含糊事件和 P1 派生事件均不得充当事实根；移动是否可观察留待后续独立语义，不在 P1 默认补齐。

### 三视图字段可见性

三种视图必须分别构造，禁止先建 audit 再删字段。查询请求 exact 绑定 `view,actor_scope,authorization` 以及 `config/state/event/head/state_hash` source；grant、owner、head 或版本不匹配即拒绝。

| 对象 | public | self | audit |
| --- | --- | --- | --- |
| FactSource | 安全 summary、source/root ID、kind/schema/tick/location/space/commitment/hash | 同 public | 完整原事件与复算证据 |
| PersonalObservation | 全隐藏 | 仅 owner 本人的全部观察与其有权读的公开内容 | 全部 |
| Message / Relay | sender、public content、truth status、root/original/hop/actor path、发送时空、公开 lifecycle；隐藏 private direct source | 发送者额外见自己的 direct source；接收者不因此读取发送者私源 | 完整 direct source 与 ordered hop chain |
| Delivery | safe 的 message/sender/recipient/root/时空/被动元数据；无私人载荷 | 同 public | 加完整事件/hash |
| Receipt | 全隐藏 | 仅 recipient 本人 | 全部 |
| DirectInteractionEvidence | 不额外公开派生社交邻接 | 仅两方本人 | 全部 |
| Lifecycle | 跟随 subject 可见性；公开消息只公开 safe status/effective tick/reason/new public subject | 私人 subject 仅本人 | 全部 cause IDs 与历史 |

`distinct_root_count` 只对当前视图可见记录按 `root_source_id` 去重，避免计数侧漏。所有返回值深拷贝；读取前后 journal digest、state hash 和 action attempt/settlement counts 差异必须为 0。

### 合法引用、时间顺序与 fail-closed 拒绝

- 来源必须已存在于同一 journal，严格位于引用事件之前，tick 不晚于引用者，event schema/kind/hash/payload hash 精确且 evidence 为 `WORLD/SETTLED FACT` 并在 allowlist；未知引用、任意文本、公开 claim、signal、私有判断、版本错配或 root 伪造直接拒绝。
- visual 必须在 source event 写入时用 source sequence 之前的 actor context 和事实物理 context 重算 `age/stage/location/space`；事实发生时不在场、不同 space、无明确感知证据、仅后来到达均无观察。P1 不从旧 `observation_recorded` 或 M5 demonstration 回填历史见证。
- auditory 只允许 exact `signal_emitted → signal_arrived(recipient) → P1 delivery → owner receipt`；同地点不等于听见。发送时与送达时 recipient 均须和 sender/emission 处于 exact 相同 location/space；本步发送不得本步送达，送达不得晚于 expiry。
- 一次完成的 `emit_signal` settlement 只允许一个 Message，但可按 `(message_id,recipient_actor_id)` 产生多份唯一 Delivery；fan-out 不增加 sender action count、Message 数或独立事实根数。
- 首发 `original=self/predecessor=null/hop=0/path=[sender]`。relay actor 必须是 prior receipt owner，必须在 prior receipt 之后完成新的真实 `emit_signal` 主行动；predecessor/original/root/chain prefix 精确、hop+1、actor path 不重复。未收到、同 tick/倒序、删中间 hop、重置 root、循环或跨地点直送全部拒绝。
- lifecycle 的 `previous_head/revision/effective_tick` 必须单调并 obey transition table。`refuted` 必须引用另一个合法 settled counter-fact；`revised` 保持 immutable original root；`replaced` 可指向另一个经合法来源验证的新 subject，但旧 root 不改；`expired` 必须达到声明 expiry。所有变化显式追加 history，terminal subject 不静默复活。
- direct interaction 只接受：同一已结算事件的精确 participant fields 同时出现两方，或 exact sender→recipient Delivery+Receipt。relation stage/tag、同地点、单方事件、观察、仅发送未送达和 `physical_actor_seeded` 全拒绝。
- 任何 reducer 无 handler、event→state 未投影、schema 三元绑定不一致、snapshot prefix 缺失或 replay 分歧均拒绝，不能静默推进 head。

### 旧版本隔离、收集数与受保护基线

| 基线 | 首检查点冻结值 |
| --- | --- |
| 分支 / HEAD | `codex/REQ-20260804-resident-agency-system` / `41a1cdc2bb49c1edad588b8cdc3744ec78c8bf08` |
| 版本占用 | repo 精确扫描 `config-v14/state-v14/event-v12 = 0 matches`；最新合法为 v13/v13/v11 |
| legacy 聚焦收集 | adult `16` + agency `28` + learning `10` + signal/World Step `11` = `65` |
| root resident 收集 | 当前 `145`；P1 预注册新增 `26`，完成后的精确目标为 `171` |
| P1 测试文件 / 数量 | `test_resident_information_lineage_contract.py` 5；`..._relay.py` 10；`..._lifecycle.py` 6；`..._privacy.py` 5；总计 26，后续不得靠改收集数规避失败 |
| 相关扩展回归 | action/agency/learning/relation/threat/coordination/parent `40`；World Step contracts/runtime/movement/signal `33`；M8/session/server 六模块 `26`；以实际 discovery 输出为最终收据 |
| staged diff | 空；不 stage、commit、push、stash、clean 或回退 |
| 核心进入 hash | contracts `ee5d841ab11db327a7536abdd28ace5e9ad954db6048eced6c901228c1a5cc97`；state `a126986ee0d53cbe6900dce6f3f2831b3f946bfc6393c9c09ebf787ab972914f`；engine `ff3fbbba41583bd4ccea0249ca7104068af0a9ac0f41acf27e2c3a57c0427d19`；journal `1dfa3e246bc07b8617ea22c4951ddf891ee40fe657d1a08fbc791152c7d61e11`；model `a453d4b3bca7b9fec213361fc564a65d8a4379fb02c25801507ded16e8185a0e`；storage `00d7a91bdc29b582314498fb78bdea9b47d4a0d3f87d027921c230fb77f481ea` |
| 保护锚点 | REQ-20260804 `e3734fe1d0d804d13bab059b520844a99737f49c65f81f756e74bbd0768b75bf`；auto-index `118 files / 77ca2be221d7ce4dca335ec9f3c010ab40f75f5926608bf8552b76b04f9cf384`；全 protected 进入快照仍为 Goal 0 记录的 `746 files / 10C0F765…`，另以首检查点确定性清单 `746 / 0cc02ef8922775e83d625439223d3063fb6de849358a531a76d31f81af4bc0f6` 追踪本 Goal delta |

受保护基线说明：进入 Goal 1 时核心、测试、结果、UI 和生成索引已有大量 dirty changes，全部是共享资产。主 Agent只认本检查点前记录的逐文件 hash 和 scoped diff；不得清理、回退或把既有变化计为 P1。P1 可改主 Agent 独占的五个核心文件、必要的 `storage.py` 精确 schema 绑定、新 `resident_information.py`、四个预注册测试、合同和本 REQ；UI、fixture、参数、结果档案、M8-v2 和 REQ-20260804 必须零改。索引只能在代码完成后用 `code-indexer` 生成。

### Goal 1 实施与验收清单

- [x] 完成规定阅读、三路只读 Scout、主 Agent 原始证据复核和版本占用检查。
- [x] 写代码前冻结 exact version、fields、visibility、引用/时序/拒绝、测试数与保护基线。
- [x] 实现 v14/v14/v12 opt-in contract、state projection、journal/storage binding 和纯只读三视图。
- [x] 完成 26 项 P1 反事实、determinism、full replay、mid-snapshot restore、event→state 和 zero-write 测试。
- [x] 运行 65 项旧聚焦、145 项旧 root baseline、相关 resident/World Step/parent/M8/privacy 回归；新增 P1 另计且 root 总数为 171。
- [x] 更新系统合同的 P1 实现边界与证据，运行 strict validators、相对链接、尾随空白和 `git diff --check`。
- [x] 仅通过 code-indexer 生成索引并执行 drift check；核对保护锚点、scope 文件清单和 staged diff。
- [x] 独立从事件起点重放并用已验证中途快照恢复，全部证据闭环后标记 `P1_VERIFIED`；随后停止，不生成或启动 Goal 2。

## Goal 1 / P1 最终独立验收收据

**结论：** P1 数据格式、状态投影、事件校验、来源链、生命周期、隐私视图、重放恢复、反事实、旧版本回归和文档证据全部闭环，状态为 `P1_VERIFIED`。Goal 1 到此停止；未生成或启动 Goal 2。

| 检查 | 当前结果 | 证明边界 |
| --- | --- | --- |
| P1 精确收集 | `26/26 PASS`，contract 5 + relay 10 + lifecycle 6 + privacy 5，120.762s | 预注册数量不变；覆盖来源、事实时感知、fan-out、逐人听见、relay、lifecycle、隐私、确定性与恢复 |
| 旧聚焦回归 | `65/65 PASS`，47.740s：adult 16/16、agency 28/28、learning 10/10、signal/World Step 11/11 | v1—v13 的成人、选择、学习与 signal 边界未因 P1 改义 |
| resident 根收集 | `171/171 PASS`，454.156s | 原 145 项未减少，新增 P1 精确 26 项；包含 resident parent 与隐私路径；仓库根 package discovery 实际执行通过 |
| World Step 扩展回归 | `33/33 PASS`，1.933s | contract、movement runtime/state 和 signal barrier 保持有效 |
| M8/session/server 聚焦 | `26/26 PASS`，70.294s | M8-v2、session、server 与三视图旧集成未接入或重解释 P1 |
| 完整 replay | `PASS` | 从 event 0 重建的 v14 状态、head 与 hash 和 live state 完全一致 |
| 中途 snapshot / RunArchive 恢复 | `PASS` | snapshot prefix 与真实 checkpoint 恢复后到达相同事件、状态和 hash |
| event→state 来源链 | `PASS` | audit 为每条 P1 投影记录提供写入事件，并为事实根提供原始 settled source event，可独立复算 |
| 只读零写 | `PASS` | public/self/audit 前后 journal digest、state hash 与 action attempt/settlement 计数差异为 0 |
| 版本与反事实 | `PASS` | 错版本、未知/伪造来源、后来同地点、缺 delivery、跨地点直送、未收到 relay、删中间 hop、root reset、循环和 terminal revival 均 fail closed |
| 文档 strict / 外层校验 | `3 + 3 PASS`；strict 均 `0 error / 0 warning` | 合同、REQ、P1 foundation 的结构和首个动作入口均通过；只证明文档结构，不替代运行时证据 |
| 相对链接 / 文本 / Git | `6 documents / 93 relative links PASS`；`137 text files` 尾随空白与末尾换行 PASS；`git diff --check` exit 0 | 文档路由有效；生成索引和 P1 授权文件无 whitespace error；LF→CRLF 提示不代表额外写入 |
| code-indexer | 连续两次 `55 indexed / 75 skipped / 0 warnings`；119 files 组合 SHA-256 `844823ba8fe4b04fa8bf59df494dfa9f711b64679cca27d640d5c41cbf40f953`，二次 drift 0 | P1 模块已进入函数索引，四个测试进入 skipped ledger；未手改生成文件 |
| 保护锚点 | REQ-20260804 SHA-256 `e3734fe1d0d804d13bab059b520844a99737f49c65f81f756e74bbd0768b75bf`；staged diff 空；checkpoint→final 禁止路径 scoped status delta 0 | fixture/参数/结果/UI/M8-v2/REQ-20260804 未被 P1 写入；共享既有 dirty state 未清理、回退或冒领 |

P1 精确实现范围：

- 新增 `mcsk_ecosystem/resident_information.py` 作为唯一 P1 数据、校验与三视图模块。
- 定点绑定 `contracts.py`、`journal.py`、`state.py`、`engine.py`、`model.py`、`storage.py`；共享 `resident_parent.py` 只允许 v14 外层 event-v12 复用 exact v13 parent runtime，parent contract 仍是 event-v11。
- 新增四个预注册 `tests/test_resident_information_lineage_*.py` 测试文件。
- 文档范围为本 REQ、系统合同、P1 foundation、`AGENTS.md`、`docs/README.md` 和 `prototype/mcsk_ecosystem/README.md`；生成索引只由 code-indexer 修改。
- fixture、参数、结果档案、UI、M8-v2 和 REQ-20260804 不在 P1 写入范围。

## Goal 1 / E01—E15 当前实验证据重建闭环

**重建前结论（2026-08-12）：** 当前 P1 源码与测试已经冻结，但 `experiments status` 以 exit 1 拒绝 E01：归档 `code_hash` 不等于当前 package source。旧 E01—E15 及其 `2026-08-11` 收据继续保留为当时源码的历史证据，不判错、不删除、不改写旧结论；本闭环只为当前源码生成一组新的 current evidence。

| 重建前检查 | 精确结果 | 处理原则 |
| --- | --- | --- |
| `python -B prototype/mcsk_ecosystem/run.py experiments status` | `FAIL / exit 1`；首个真实错误为 `E01 archive verification failed: archive code_hash does not match the current package source` | 不修改 P1 行为、fixture、参数或校验来迎合旧归档 |
| 当前实验源码指纹 | `abc68c1bc0126d8d79636bc6167ff1c71c46ebb3e55b2c0a6536a59c0a475495`；输入清单 `148 files` | 作为本轮 quick、全量重建、status 与 full 的冻结输入；完成后必须保持不变 |
| 旧 E01—E15 源码指纹 | `e0d8a0edb9a85d1e8806b9f044304f0a7ac758215e9a2692c986ce18f70c5781` | 只描述旧归档生成时的源码，不再作为当前源码证明 |
| 旧实验索引 | `15 runs`；`index_hash=4221579510cc29832c1a77e7c5279c9cc0accc595966efbb646bd2f8e03c30ee` | 保留其历史收据语义；正式重建将原位生成新的 current 归档与索引 |

重建顺序冻结为：`verify quick` → `experiments --all` → `experiments status` → `verify full`。只有 15/15 当前源码归档、索引、完整验证、P1/根 resident、文档、生成索引和保护检查同时一致后，本节才可记录最终 `VERIFIED`；不得跳过失败、伪造指纹或生成 Goal 2。

### 当前源码归档与完整验证收据

| 检查 | 当前结果 | 证据解释 |
| --- | --- | --- |
| quick | `3/3 PASS`，ecosystem `499/499`、observer-v1 `22/22`、fixed-scene-v1 `6/6`；临时 E01—E15 `15/15 PASS` | 冻结源码与测试在正式重建前通过 |
| 正式 E01—E15 rebuild | `15/15 PASS`；一次 E03 variant manifest 的 Windows 短时文件占用在不改源码后从 E01 全批次重跑即消失 | 未跳过实验，未保留部分索引，未修改 P1 行为迎合结果 |
| `experiments status` | `exit 0 / 15 experiments / Overall PASS`；E09 为 `10,000 ticks / 100,635 events` | 新归档的文件摘要、账本、重放和当前源码绑定通过只读校验 |
| manifest 当前性 | `33/33` manifest：`15` 个主归档 + `18` 个 variant，唯一 `code_hash=abc68c1bc0126d8d79636bc6167ff1c71c46ebb3e55b2c0a6536a59c0a475495`，错配 `0` | 每个主实验与对照变体都由当前 `148` 个源码/测试/UI/runtime 输入生成 |
| 当前实验索引 | `experiment_count=15`、`verdict=PASS`、`index_hash=429c0956e7530c8d02886e8b8325009e4fd6018ab45eb23a1b706cf22f5828bc` | 替代“当前证据”身份；旧 `422157…30ee` 索引继续只作为历史收据 |
| full | 保留原历史并叠加同字节 current files 的独立 clean clone 中 `22/22 PASS`，运行前后 clean；源码指纹、输入数、实验索引和 REQ-20260804 指纹与共享工作区完全相同；日志 SHA-256 `7b35632e53e7f15b00e58fcef5815b2687bcc6bd851dab36748c93d80acc1d5d` | 共享工作区直接运行时唯一 `WORKTREE-SCOPE` 拒绝既有 dirty paths；clone 首轮唯一缓存门禁经精确移除 clone 内忽略型 `__pycache__` 后先独立 `160/160 PASS`，再完整 `22/22 PASS`；没有降低或绕过校验 |
| P1 / resident 复跑 | P1 `26/26 PASS`，123.478s；仓库根 resident `171/171 PASS`，461.203s | 四个预注册文件收集数不变；原 145 项未减少，P1 新增 26 项完整纳入根 discovery |
| code-indexer | 受控全量根 `prototype/mcsk_ecosystem + scripts` 连续两次均为 `55 indexed / 75 skipped / 0 warnings`；`121` 个生成文件组合 SHA-256 `a5a48f8d10cd07879b6dfc9bd5c7bd724bbc2950eef3389e23673e917e7314f3`；二次 drift `0` | 全部索引由仓库本地生成器写入；未手改 `.cursor/rules/auto_index/**` |
| 文档、链接与文本 | 合同/REQ/foundation 三份 strict 均 `0 error / 0 warning`，三份 outer 均 PASS；`6 documents / 93 relative links / 0 failure`；`393 text files / 0 integrity issue` | 当前收据、旧证据边界、P1/P2 停止线和仓库路由均可复核 |
| Git 与保护闸门 | `git diff --check` exit 0；REQ-20260804 SHA-256 仍为 `e3734fe1d0d804d13bab059b520844a99737f49c65f81f756e74bbd0768b75bf`；staged diff 空；最终源码指纹仍等于冻结值 `abc68…75495` | 本闭环只写正式 E01—E15 结果、active REQ、simulator README 和生成索引；P2/Goal 2、selector、fixture、参数、UI、M8-v2 与 REQ-20260804 无新增修改 |

旧 `2026-08-11` 的源码指纹 `e0d8…c5781`、索引指纹 `422157…30ee` 和当时结论均原样保留为历史证据；本次新指纹只建立“当前源码 ↔ 当前实验结果”的新对应关系，不追溯改写旧证据。

## 验证合同

### 聚焦回归

从 `prototype/mcsk_ecosystem` 运行现有 adult、agency、learning 与 signal 专项，使用 `python -B` / `PYTHONDONTWRITEBYTECODE=1`，不得生成缓存、fixture 或结果档案。测试只证明既有基线未漂移，不证明新合同已经实现。

### 文档与仓库检查

- 系统合同：`validate_requirement_document.py ... --profile prd --strict`。
- active REQ：`validate_requirement_document.py ... --profile decision --strict`。
- 本地外层：`validate_prd.py` 按合同 `prd`、REQ `decision` profile 校验。
- 对本 Goal 涉及的 Markdown 逐个核对相对链接和尾随空白；运行全工作区 `git diff --check`。
- 比较 REQ-20260804 SHA-256 与首检查点锚点；核对 `git diff --cached --name-status` 为空。
- 列出 P1 授权文件和 code-indexer 生成物；确认不含 fixture、params、results、UI、M8-v2 或 REQ-20260804。

### 2026-08-12 Goal 0 确定性验证收据（历史）

| 检查 | 结果 | 证明边界 |
| --- | --- | --- |
| adult 聚焦回归 | `16/16 PASS`，最终复跑 14.128s | 既有成人 seed、阶段与规则基线未漂移 |
| agency 聚焦回归 | `28/28 PASS`，最终复跑 10.596s | 既有 Need/Goal/candidate/feasibility/selection/replay 基线未漂移 |
| learning 聚焦回归 | `10/10 PASS`，最终复跑 27.853s | 既有来源、root、修订、生命周期与 capability gate 未漂移 |
| signal + World Step 聚焦回归 | `11/11 PASS`，最终复跑 0.913s | sender-bound signal identity、next-Step arrival 与 World Step barrier 基线未漂移 |
| 合同 strict requirement validator | `prd --strict: 0 error / 0 warning` | 只证明 PRD 结构，不证明实现或批准 |
| REQ strict requirement validator | `decision --strict: 0 error / 0 warning` | 只证明决策/治理结构 |
| PRD Writing 外层校验 | 合同 `prd PASS`；REQ `decision PASS` | 标题后结论、摘要与首个动作入口合格 |
| D1 决策一致性 | 合同、REQ、`AGENTS.md`、`docs/README.md` 均为 `B / PASS` | 资格口径一致；没有把决策扩大为实施授权 |
| 相对链接 | `4 documents / PASS` | 本 Goal 两份新文档和两个入口的全部相对链接存在 |
| 尾随空白 | `4 documents / PASS` | 本 Goal 涉及文件无行尾空白 |
| `git diff --check` | exit 0 | 全工作区无 whitespace error；既有 LF→CRLF 提示不代表文件写入 |
| 受保护范围组合 hash | `746 files / 10C0F7656621FA89F4674820EA62A6C9AE7EEE9B2B9102F8587406058C7AD213` | 与 Goal 起始值完全相同；runtime/tests/fixtures/params/results/UI/auto_index 零漂移 |
| REQ-20260804 hash | `E3734FE1D0D804D13BAB059B520844A99737F49C65F81F756E74BBD0768B75BF` | 与 Goal 起始值完全相同；既有结论与证据文件未改 |
| staged diff | 空 | 未 stage；也未 commit、push、stash、clean 或回退 |

Goal 0 的精确文件清单：当时新增 `docs/systems/resident-developmental-learning-warning.md`、`prototype/mcsk_ecosystem/work_items/active/REQ-20260812-resident-developmental-learning-warning.md`；定点更新 `AGENTS.md`、`docs/README.md`。该历史清单不限制后来由 Owner 单独授权的 Goal 1/P1 文件范围。

### Goal 0 起始基线（历史）

- 分支：`codex/REQ-20260804-resident-agency-system`。
- 受保护范围：`prototype/mcsk_ecosystem/**`（排除 `work_items/**`）、`prototype/mcsk_game_ui/**`、`.cursor/rules/auto_index/**`。
- 受保护文件数：`746`。
- 受保护内容组合 SHA-256：`10C0F7656621FA89F4674820EA62A6C9AE7EEE9B2B9102F8587406058C7AD213`。
- 既有 [REQ-20260804](REQ-20260804-resident-agency-system.md) SHA-256：`E3734FE1D0D804D13BAB059B520844A99737F49C65F81F756E74BBD0768B75BF`。
- 起始 staged diff：空。
- 起始工作区已有大量受保护 dirty changes；全部视为既有资产，不清理、不覆盖、不据此声称本 Goal 产生了运行时变化。

## 验收与停止条件

Goal 0 已按以下历史条件报告完成：

- 本 REQ 与系统合同均为 `REVIEWABLE`，身份唯一，互链有效。
- 四项结果级需求分别有正常、失败、边界、反事实和可观察验收。
- 十条 Owner 规则全部可追踪；分享欲、无请求教学、闲聊及禁止默认动机明确排除。
- 后续包严格串行，依赖、写入边界、退出和停止条件完整，且没有生成/启动下一个 `/goal`。
- D1 关键资格已由 Owner 明确关闭为 B，并在合同、REQ 和当前入口保持一致。
- 聚焦回归、strict validator、外层校验、相对链接、空白和 Git 检查全部通过。
- 受保护范围和 REQ-20260804 hash 与起始基线相同；runtime/tests/fixtures/params/results/UI/auto_index 零新增修改。
- staging 为空，未 commit、push、stash、clean 或回退任何既有修改。

部分完成、脚本退出 0、文档可读、预算耗尽或发现不了额外问题，都不能替代以上完成证据。

Goal 1/P1 只有同时满足以下条件才可标记 `P1_VERIFIED`：

- v14/v14/v12 的 exact format、状态投影、事件校验、完整来源链、显式 lifecycle 和 public/self/audit 分层均通过预注册正例与反例。
- 相同输入、完整 replay、中途 snapshot 与 RunArchive checkpoint 恢复的事件、状态和 hash 完全一致，event→state 来源链可由 audit 独立复算。
- 预注册 P1 `26/26`、旧聚焦 `65/65`、resident root `171/171`、相关 World Step、parent、M8 和 privacy 回归全部通过。
- strict validators、相对链接、尾随空白、`git diff --check`、code-indexer 生成与二次 drift 检查全部通过。
- REQ-20260804 hash、staged diff 和禁止写入路径通过最终核对；共享 dirty worktree 不被清理、回退或冒领。
- P2—P7、Goal 2、selector、fixture、参数、结果、UI、M8-v2 与 production 均未启动或生成。

## 版本与证据记录

| 日期 | 版本/阶段 | 语义变化或证据 | 结论 |
| --- | --- | --- | --- |
| 2026-08-12 | v1 / Goal 0 contract draft | 新建独立 REQ 与系统合同；十条规则压缩为四项结果；记录 CURRENT_EVIDENCE、串行门禁、唯一 D1 待决项和零运行时修改范围 | `REVIEWABLE / IMPLEMENTATION_NOT_AUTHORIZED`；待入口与确定性验证 |
| 2026-08-12 | v1 / Goal 0 deterministic verification | adult 16/16、agency 28/28、learning 10/10、signal/World Step 11/11；strict validators 0/0、外层/链接/空白/Git 检查 PASS；受保护 746 文件组合 hash 与 REQ-20260804 hash 零漂移 | 文档与基线证据闭合；D1 仍是唯一 Goal 0 完成阻断，不启动实施或下一个 `/goal` |
| 2026-08-12 | v1.1 / Owner decision | Owner 明确选择 D1=B；经验资格固定为 `capable` 且本人在同一经验领域至少一次带明确成败反馈的已结算实践 | D1 阻断关闭；进入 Goal 0 最终完成度审计，所有实施包仍未授权 |
| 2026-08-12 | v1.1 / Goal 0 completion audit | D1 四处一致；65/65 聚焦回归、两份 strict validator 0/0、两份外层校验、链接/空白/Git 检查、受保护组合 hash 与旧 REQ hash 全部复核通过 | `GOAL_0_DOCUMENTATION_COMPLETE / REVIEWABLE / IMPLEMENTATION_NOT_AUTHORIZED`；停止，不生成或启动 Goal 1 |
| 2026-08-12 | v1.2 / Goal 1 P1 verified | Owner 只授权 P1；冻结并实现 config-v14/state-v14/event-v12 的真实来源、事实时感知、公开消息、逐人 delivery/receipt、ordered relay、direct interaction、append-only lifecycle、三视图、replay 与恢复；26/26、171/171、65/65、33/33、26/26、文档、索引和保护闸门全部通过 | `P1_REFERENCE_ONLY / P1_VERIFIED`；到此停止，P2—P7 与 Goal 2 未生成、未启动、未授权 |
| 2026-08-12 | v1.2 / Goal 1 current-evidence refresh | 先记录旧 E01 `code_hash` 与当前源码不一致；冻结源码/测试后按 quick → rebuild all → status → full 重建当前证据；33/33 manifest 绑定 `abc68…75495`，新索引 `429c09…28bc`，full 22/22，P1 26/26、resident 171/171，code-indexer 二次 drift 0 | 只建立当前源码与当前实验结果的新对应；旧 `e0d8…c5781` / `422157…30ee` 收据继续作为历史证据，P2—P7 仍未授权 |
