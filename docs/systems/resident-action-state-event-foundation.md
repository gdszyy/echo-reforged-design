# 居民行动状态/事件基础（Packet 2 / M2）

> 状态：`REFERENCE IMPLEMENTED / FOUNDATION_ONLY / M3 NOT AUTHORIZED`
> 日期：2026-08-04
> 对应请求：[REQ-20260804-resident-agency-system](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260804-resident-agency-system.md)
> 上游合同：[居民行动正式产品/系统合同](./resident-agency-system-diagnosis.md)
> 路线入口：[居民行动系统路线](./resident-agency-system-roadmap.md)

## 1. 已实现结果

Packet 2 在 Python 参考模拟器中建立了一条显式 opt-in 的基础版本链：

`mcsk-ecosystem-config-v4 → mcsk-ecosystem-state-v4 → mcsk-ecosystem-event-v2 → mcsk-resident-action-evidence-v1`

它只允许创建、回放、审计和恢复一个 `FOUNDATION_ONLY` 的 step-zero 居民行动世界。任何 `advance(ticks > 0)` 都会在写入事件、状态或 snapshot 之前失败。没有身体动态、Need/Goal、selector、学习、关系、社会行为、宗教系统、API 或 UI 被实现。

config-v1/v2/v3、event-v1、state-v1/v2/v3 与 `mcsk-game-read-v1` 保持原语义；v4 不接入 game-read-v1，也不能通过删字段或重解释 event-v2/state-v4 降级成 v3。

## 2. 权威责任与版本合同

| 数据 | 权威位置 | 合同 |
| --- | --- | --- |
| 居民行动版本、状态/事件/投影版本和参数登记 | config-v4 的 `resident_action` | exact fields；`foundation_status` 固定为 `FOUNDATION_ONLY` |
| 参数包身份与生命周期 | config-v4 parameter registry | 只登记 pack ID/version/packet/owner/status/source/content hash；不保存或推测实际参数值 |
| 居民基础状态 | state-v4 的 `resident_action.actors` | root/newborn 由 reducer 初始化；每名 actor 只有 schema、actor ID、初始化事件与空 record heads |
| 事件证据类型 | event-v2 的 `evidence_type` | 只能由 event kind 推导并校验，producer 不能自选 |
| 因果来源 | event 的 `parent_event_ids` | projection 只读映射为 source，不维护第二份可变来源 |
| 推断 | evidence projection 输入/输出 | 必须引用现有可见事件；不进入 event ledger、reducer、state hash 或后续选择 |

参数状态只允许 `UNKNOWN → CALIBRATION_ONLY → PROPOSED_FOR_HOLDOUT → ACCEPTED_FOR_NAMED_PACKET`，或进入 `REJECTED/HISTORY`。空 registry 是合法的 M2 基础；它不授权推进。`UNKNOWN` 不得携带 frozen content hash，其他状态必须携带 lowercase SHA-256。缺失、未知、版本/packet 不匹配或未接受的 pack 均 fail closed；没有 legacy/default fallback。

## 3. D6 三视角读取

内部纯函数 projection 要求调用者同时提交 exact `view`、`actor_scope`、外层签发且与二者一致的 authorization grant，以及 ledger head 和 state hash 组成的 exact source。它只消费 grant，不认证用户、不签发权限、不开放 HTTP，也不构成 production privacy 声明。

| View | Scope | 可见内容 |
| --- | --- | --- |
| `public` | `public` | 仅 world records；raw payload 在交付前置空；不返回 private/audit records |
| `self` | 一个现有 actor ID | world records 加该 actor 的 private records；不能读取其他 actor 或 audit records |
| `audit` | `all` | 全部 records 和 payload；每条保留 type、owner、tick、parents 与 payload hash |

未知 view、错误 scope、缺失或不匹配的 grant/source、额外 payload 字段、无法 replay 的 ledger、state/config hash 不匹配或未知 inference source 均拒绝。私有数据的删除发生在 projection 内部，不依赖前端遮罩。

## 4. D8 自然主义事实边界

event-v2 的权威 ledger 只使用三类：

- `WORLD/SETTLED FACT`
- `ACTOR-PRIVATE STATE`
- `OBSERVATION/CLAIM/BELIEF`

`READ-ONLY INFERENCE` 和 `UNKNOWN/REDACTED` 只属于读取语义，不能成为 reducer 输入。settled fact payload 会拒绝客观超自然效果，以及 religion、ritual、sacred、leader、group、legitimacy、order、recognizer 或 story 写权字段。居民未来可以持有有来源的私人超自然信念，也可以发布可观察信号/主张；这些内容不会被提升为物理世界事实。

## 5. 迁移、回退与恢复

- v3→v4 只用于显式新 run。调用者必须提交完整 resident-action contract；迁移不修改输入 v3 config，也不接受 v1/v2。
- 不迁移既有 state/event archive。v4 的回退方式是保留/恢复原 v3 run，或显式新建 v3 run。
- event-v2 ledger 不允许与 event-v1 混合；evidence type 被篡改时 replay 拒绝。
- step-zero state 可以从 event ledger byte-exact replay，也可以从绑定 prior event prefix、sequence、schema 和 hash 的 verified snapshot 恢复。
- `FOUNDATION_ONLY` 推进失败前后 journal bytes/digest、state hash 与 snapshot list 不变。

## 6. 规则、横向比较与验收场景

核心规则是：只有显式 v4 contract 可以触发 v4 初始化；只有 schema、parents、evidence type、parameter status 和 source 全部匹配时才接受 replay/projection；`FOUNDATION_ONLY` 永远不能推进正 tick。以下横向比较是版本选择与回退的唯一读法：

| 场景 | v1/v2/v3 | v4 foundation | 验收结果 |
| --- | --- | --- | --- |
| 正常 | 继续使用 event-v1 和原 reducer/read 合同 | 用 event-v2 建立空 action state，replay 与 step-zero snapshot 相同 | 两条版本链各自确定且不混合 |
| 边界 | game-read-v1 只接受 v3 | public/self/audit 必须带 exact grant/source；positive advance 拒绝 | 拒绝前后 ledger、state hash 和 snapshot list 不变 |
| 更正/回退 | 保留或显式新建原 v3 run | 不修改 v4 archive，不 downcast；回到独立 v3 run | 历史事件不被新 reducer 重解释 |
| 负向 | v3+event-v2 或 legacy+resident contract | v4+event-v1、伪造 type、未知 pack/source/view/scope | 全部 fail closed，不产生部分写入或私有泄漏 |

验收示例：用 `mcsk-resident-action-empty-v1` 创建 8 名 actor 的 step-zero world；从完整 event-v2 ledger replay 和从 verified snapshot restore 必须得到同一 state hash；随后调用 `advance(1)` 必须失败，并保持 journal bytes、digest、state hash 和 snapshot list 完全不变。

### 验收证据与停止边界

专项 16 tests、相关新旧合同 78 tests 与核心全量 331 tests 已通过；`verify quick` 的 core/observer/fixed-scene 3/3 suites 通过。覆盖 config/state/event exact contract、event parents、step-zero replay、snapshot resume、v3 固定 hash/digest、既有 v1/v2 golden、public 无私意、self actor 隔离、audit 类型/来源/时点、D8 分区、unknown view/scope/source/grant、payload negative、view/recognizer 切换 state-hash 零差异，以及 game-read-v1 对 v4 的 fail-closed。正式 E01—E15 重建及只读 `status` 也均为 overall PASS。

`verify full` 的 22 个 suites 中 21 PASS；唯一失败是 Pilot-05 的历史 worktree-scope assertion，它直接拒绝本 Goal 与任务开始前已存在的 tracked dirty paths，未报告 Packet 2 合同断言失败。该环境例外未通过清理、stash、stage 或改写历史 validator 绕过，并记录在当前 REQ 的完成收据中。

本阶段在基础合同和 `mcsk-resident-action-empty-v1` 空行为 fixture 通过后停止。证据范围明确：上述 PASS 只证明 Packet 2 的 Python reference foundation；不能证明 Godot production、认证授权、正式 API/UI、居民会主动行动，或 M3 及后续社会能力已经实现。全部实际算法、参数值、production authorization 与后续 packet 选择继续为 `UNKNOWN`，需要后续 Goal 和对应 Owner/技术评估。
