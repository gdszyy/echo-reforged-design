# 居民信息来源、感知与消息谱系参考底座

P1 已建立一条显式 opt-in、可重放、可恢复且按视角隔离的信息证据链；它只回答信息从哪件真实事件开始、谁实际感知或收到、经过谁转告以及当前是否有效，不形成知识、判断、能力或行动动机。

## 当前实现与使用规则

- **实现身份：** `mcsk-resident-information-lineage-contract-v1`。
- **版本绑定：** `mcsk-ecosystem-config-v14 → mcsk-ecosystem-state-v14 → mcsk-ecosystem-event-v12`。
- **唯一迁移：** 精确 `config-v13 → config-v14`；v1—v13 不启用 P1，也不改变旧语义。
- **实现状态：** `P1_REFERENCE_ONLY / P1_VERIFIED`。
- **权威需求：** [REQ-20260812](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260812-resident-developmental-learning-warning.md) 与 [产品/系统合同](resident-developmental-learning-warning.md)。
- **后续边界：** P2—P7、童年记忆转换、成年经验推断、求知回答、危险判断、警告动机、行动选择器、UI、M8-v2 和生产接入均未授权。

“消息谱系”是信息从最初真实来源，经过发送、逐人送达和转告，到当前状态的完整可追溯链。

## 数据与事件边界

八类记录分别承担一种职责：

| 记录 | 只证明什么 |
| --- | --- |
| `FactSource` | 根来源是同一 journal 中更早存在、已结算且在允许清单内的真实事件 |
| `PersonalObservation` | 某居民在事实发生时以视觉实际感知，或通过本人逐人送达证据实际听见 |
| `Message` | 某居民完成一次普通 `emit_signal` 主行动并公开说过某项内容；内容仍是未验证主张 |
| `Delivery` | 一条既有消息通过一个精确 `signal_arrived` 事件送达某位居民；接收方行动增量固定为零 |
| `Receipt` | 指定居民被动收到指定 delivery；不表示相信、掌握或会执行 |
| `Relay` | 已收到上一跳的居民在更晚 tick 完成新的发送行动，并保留原消息、根来源和有序 hop chain |
| `DirectInteractionEvidence` | 两人共同参与同一合法结算事实，或具备精确 Delivery+Receipt；relation 标签和仅同地点不成立 |
| `InformationLifecycle` | 信息显式过期、被反证、修订或替代；历史 append-only，旧记录不被覆盖或复活 |

九类 P1 事件分别写入事实观察、公开消息、逐人送达、私人 receipt、relay、直接交往、公开生命周期、私人生命周期和 subject 修订。每个事件在 journal 层做 exact-key 校验，在 reducer 层重新核对来源、版本、时序、空间、owner、root、hop 与当前 lifecycle head；任一证据缺失即拒绝，不能猜测或只改展示结果。

精确字段、合法事实种类、状态转换和拒绝条件已在 [REQ 首检查点](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260812-resident-developmental-learning-warning.md#goal-1--p1-首检查点2026-08-12写代码前冻结) 写代码前冻结；实现不得另行放宽。

## 来源、感知与传播规则

- 事实根按源事件内容寻址，保存 event、payload 与来源承诺；任意文本、signal、公开主张、私人判断、未知事件和错版本不能冒充事实。
- 视觉观察以源事件 sequence 之前的历史居民上下文与事实物理上下文复算年龄、阶段、地点和空间；后来到场不能补成历史目击。
- 听见只来自精确 `signal_emitted → signal_arrived(recipient) → Delivery → Receipt`；仅同地点没有接收记录。
- 一次发送只生成一个 Message，可产生多份逐人 Delivery；它不增加发送者行动数，也不增加独立来源数。
- relay 必须晚于上一跳 receipt，转告者必须就是 receipt owner；original、root、predecessor、hop、actor path 和完整 hop chain 均由状态重算，删除中间一跳、重置根或形成循环都会拒绝。
- direct interaction 只由双方真实参与或送达/接收证明；relation stage、标签、同地点和单方事件没有替代权。
- `expired/refuted/revised/replaced` 均追加显式历史。反证需要另一个合法 settled counter-fact；修订保留原根；替代可以指向新合法 subject，但不能改写旧根。

## 三种只读视图

三种视图从权威 P1 状态分别构造，不先生成 audit 再删字段。请求必须精确绑定 config/state/event/head/state hash、视角、actor scope 与授权。

| 视图 | 可见内容 | 明确隐藏 |
| --- | --- | --- |
| public | 安全事实摘要、公开消息与 relay、逐人送达的安全元数据、公开 subject 的生命周期 | 私人观察、私人 receipt、私人直接来源、直接交往派生邻接和私人载荷 |
| self | public 内容，加请求者自己的观察/receipt/消息私源，以及本人参与的直接交往与私人生命周期 | 其他居民的观察、receipt、私源和私人状态 |
| audit | 全部 P1 记录、原始源事件、每条投影记录的写入事件与 hash、完整有序 hop chain | 与 P1 无关的他人私人 Goal、库存、规则、判断或关系状态 |

所有返回值均深拷贝；读取前后的 journal digest、权威 state hash、action attempt 与 settlement 数必须完全一致。

## 确定性、重放与恢复

- v14 journal 固定使用 event-v12；加载、完整 replay 和 checkpoint resume 不根据首事件猜版本。
- 相同输入生成相同事件序列、状态、state hash、read payload 与 read hash。
- reducer 从事件起点重建的状态必须与 live state 完全一致；中途 state snapshot 和真实 RunArchive checkpoint 恢复必须到达同一最终状态。
- audit 视图为每一条 P1 投影记录提供对应写入事件，并为每个事实根提供完整源事件，因此 event→state 来源链可独立复算。

## 验收覆盖

预注册的 26 项 P1 测试保持精确收集数：

| 测试组 | 数量 | 覆盖 |
| --- | ---: | --- |
| contract | 5 | v14 opt-in、事实发生时观察、感知消融、伪造来源拒绝、真实直接交往 |
| relay | 10 | World Step 逐人 fan-out、听见、跨地点拒绝、严格时序、有序接力、删中间跳、循环/root 伪造、determinism |
| lifecycle | 6 | 过期、反证、修订、替代、terminal/owner/root 反例、完整 replay 与中途保存恢复 |
| privacy | 5 | public/self/audit 隔离、audit 可复算、伪造/stale 请求拒绝、全视图零写与确定性 |

最终测试时长、文档校验、生成索引与保护锚点收据统一记录在 [active REQ](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260812-resident-developmental-learning-warning.md#goal-1--p1-最终独立验收收据)。

## 证据范围、证明限制与剩余缺口

当前实现证据只证明 Python deterministic reference 中的 P1 数据格式、校验、投影、隐私、重放和恢复。它不能证明 P2—P7、开放环境中的完整听觉物理、产品参数、72 人规模、Railway、Godot、UI 或 production 已实现、已接受或可上线。

剩余缺口均在本 Goal 外：童年观察到成年规则的转换、成年案例综合与实践循环、求知请求与回答、危险判断与警告动机、selector/Parent 产品接入及后续独立晋级评审。P1 本身没有待决策或需要确认的业务语义；如未来授权后续包，必须重新冻结该包的 exact binding、权限、反事实和验收，不能从本次 PASS 推导默认值。

## 实现入口与停止边界

- P1 独立合同、记录校验和三视图：`prototype/mcsk_ecosystem/mcsk_ecosystem/resident_information.py`。
- 版本、journal、reducer、engine 与恢复绑定：同目录的 `contracts.py`、`journal.py`、`state.py`、`engine.py`、`model.py`、`storage.py` 和共享 `resident_parent.py`。
- 反事实与验收：`prototype/mcsk_ecosystem/tests/test_resident_information_lineage_*.py`。

本实现到 P1 即停止。它不自动写入知识、规则、能力、身体、库存、关系、Goal 或行动选择，不创建第二套社会行动引擎，也不授权 P2 或生成 Goal 2。
