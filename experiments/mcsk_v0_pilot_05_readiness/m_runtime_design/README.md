# M 运行时系统设计与参考实现

## 交付结论

这轮已经把 M 从“实验里的状态差异”转换成了一个可以接进主体决策链的系统：

> NPC 对自己亲历且能归因到具体对象的事件形成私人来源记忆；以后同一对象的当前请求或线索到达时，这段记忆可以让 NPC 多考虑一个现场本来就允许的普通动作候选。

它不是好感度、报恩、债务或关系系统，也不会强制 NPC 行动。M 的权限到“候选加入、选择尚未开始”为止；是否选择、能否执行、最后产生什么世界结果，都由通用决策和物理结算链负责。

当前状态：**系统设计完成、Python 标准库参考模型完成、生产 Godot 接入未实现**。仓库里没有现成的 Godot 主体决策循环、私有记忆存储或普通 affordance registry，因此本交付没有伪称已经接入生产。

## 玩家能理解的例子

1. B 曾把装水容器移到 A 能接触的位置，A 确实看见并把来源识别为 B。
2. A 形成一条只属于自己的具名来源记忆。
3. 后来 B 的搬运请求真实到达 A，现场也确实有可搬运容器。
4. M 让“为当前请求者准备容器”进入 A 的普通候选集合。
5. 该候选仍要和危险、饥饿、原任务等候选竞争；即使被选中，也可能因为路径或资源变化而失败。

如果 A 当时没认出 B、后来记忆不可调用、当前请求者不是 B、优先级不足，或者现场根本没有相应 affordance，就不会增加该候选。

参考示例的实际输出是：

| 同一当前请求与现场 | 私有状态 | pre-selection 候选 |
|---|---|---|
| A 识别了来源 B | 1 条可调用 B 来源记忆 | `inspect-current-request` + `prepare-loaded-object-for-current-q-actor` |
| A 不知道来源是谁 | 无具名来源记忆 | 仅 `inspect-current-request` |

两边的 current-Q 哈希和 decision-context 哈希相同。这个差异只证明 reference consumer 能改变候选语义，不是一次经验性 M 结论。

## 系统位置

```mermaid
flowchart LR
    W["世界 / 战斗结算事件"] --> O["主体感知与来源归因"]
    O --> S["三类 actor-private 因果账本"]
    X["普通记忆变化原因"] --> S
    S --> D["Decision snapshot builder"]
    Q["actor-scoped Q inbox"] --> I["首个边界原子 reservation"]
    I --> D
    A["普通 affordance"] --> D
    B["基础候选"] --> D
    D --> R["账本绑定的 memory reducer"]
    R --> M["Source memory × Q consumer"]
    M --> C
    D --> C["Candidate set builder"]
    C --> E["DecisionEnvelope"]
    E --> SI["SelectorInput"]
    E --> PT["PrivateTraceSidecar"]
    SI --> G["通用 selector / attempt / settlement"]
    PT --> T["私有 replay/debug sink"]
    G --> W
    W -. "已结算事件，只读" .-> N["Narrative MVP"]
```

M 只拥有图中的 consumer 权限。它不能创造角色本来没有的能力，不能调用 selector，不能直接写世界，也不能把“记忆来源”当作选择权重偷偷传给下游。

## 组件职责

| 组件 | 负责 | 不负责/禁止 |
|---|---|---|
| `ObservationAttributionPort` | 输出主体实际看见、实际归因的 `PerceivedSourceEvent` | 用世界隐藏真值替主体认人；静默纠正主体的错误归因 |
| `MemoryLifecycleService` | 形成、可调用性变化、普通优先级修订、遗忘事件；把每次变化承诺到实际原因记录 | 保存未来动作模板；用 LOD、剧情需要、实验条件或结果倒推记忆 |
| `ActorPrivateCausalStateStore` | 按 owner 保存感知、普通原因、记忆事件三类追加账本，给出完整原子前缀、revision 和 head commitment | 跨 NPC 串读；让调用方挑一段不完整账本却声称完整 |
| `SourceMemoryReducer` | 核对 owner/tick/cause commitment 后，从三类账本确定性归约当前状态 | 接受手工状态、伪造形成事件、未来事件或无账本父因的修改 |
| `ActorCurrentQInbox` | 为 recipient 在一个 decision 上原子预留首个未消费 Q，并提交一次性消费 | 把同一 Q 重放给另一主体或下一次决策 |
| `DecisionSnapshotBuilder` | 冻结 actor、decision、tick、Q reservation、affordance、base candidates 和完整账本前缀 | 结果产生后改输入；拼接不同 actor/decision/tick 的快照 |
| `SourceMemoryQJoinConsumer` | 只在内部使用 reducer 产出的状态，逐条检查并从普通 affordance 贡献候选 | 作为接收手工 `SourceMemoryState[]` 的生产入口；选择、尝试或结算动作 |
| `CandidateSetBuilder` | base + contribution 按六字段语义哈希排序去重 | 用重复记忆叠加权重；把 state ID 写进候选语义 |
| 通用选择/执行/结算链 | 正常竞争、尝试和世界结算 | 根据 M 来源开专用“必定帮助”分支 |
| `PrivateDecisionTraceSink` | 保存与 selector 输入物理分离的回放/调试 sidecar | 向 selector、玩家或其他 NPC 暴露私有 trace |
| 离线 M 验收层 | 比较固定输入产物并调用既有 K4 分类器 | 进入角色决策或把研究结论变成行为开关 |

完整机器契约见 [system-contract.json](./system-contract.json)，最小 consumer 策略见 [consumer-policy.json](./consumer-policy.json)。

## 数据与调用契约

### 1. 感知安全的来源输入

记忆形成只接收 `PerceivedSourceEvent`，不接收包含世界隐藏来源的权威事件对象。`source_identity_visible=false` 时，`perceived_source_actor_id` 必须是 `null`，并且不会“先形成再删除”一条来源记忆。

如果主体认错了人，系统保存的是主体自己的可追溯归因；后续只能通过新证据或主体修订事件改变，不能用全知真相静默覆盖。

### 2. 三账本重放，而非调用方布尔量或手工状态

形成与 current Q 是两个物理分开的阶段：

```text
PerceivedSourceEvent
  -> SOURCE_MEMORY_FORMED (cause = PERCEPTION + exact-record SHA-256 commitment)
  -> serialize / persist actor-private perception + memory-event ledgers
ordinary MemoryCauseRecord
  -> memory update event + exact-record SHA-256 commitment
  -> reduce at a later decision boundary
  -> CurrentQTrace arrives
  -> consumer derives formed_tick < q.tick
```

形成事件必须在同一 owner 的感知账本中找到精确记录；更新事件必须在同一 owner 的普通原因账本中找到精确记录。ID、owner、tick、派生 state ID 和 SHA-256 commitment 任一不一致，整个 snapshot 在贡献前失败。记忆更新允许的普通原因是时间流逝、未使用、干扰、新证据、身体状态变化或主体修订；`LOD_CHANGE`、`STORY_REQUIREMENT`、`OUTCOME` 和实验变体不是合法原因。

最小生命周期：

```mermaid
stateDiagram-v2
    [*] --> ABSENT
    ABSENT --> RETAINED_CALLABLE: 可识别来源的实际感知
    RETAINED_CALLABLE --> RETAINED_NOT_CALLABLE: 普通 callability 变化
    RETAINED_NOT_CALLABLE --> RETAINED_CALLABLE: 普通 callability 变化
    RETAINED_CALLABLE --> FORGOTTEN: retained=false + 普通父因
    RETAINED_NOT_CALLABLE --> FORGOTTEN: retained=false + 普通父因
    FORGOTTEN --> [*]
```

`FORGOTTEN` 是终态。后来有新证据时形成新的 state，不复活旧 state。

### 3. 当前 Q 的主体与决策绑定

`CurrentQTrace.actor_id` 表示接收者实际感知/归因的 Q 来源，不是世界隐藏真相。它还必须携带：

```text
recipient_actor_id == decision_context.actor_id
decision_id == decision_context.decision_id
boundary_sequence_u64 == 1
inbox_revision_u64 > 0
```

`kind` 只允许 `current_request` 或 `current_visible_clue`。实验变体、结果、社会标签和任意世界事件不能伪装成 Q 触发 M。

参考模型能拒绝跨主体、跨 decision 和非首边界输入，但纯函数不能阻止两个独立调用重复提交同一 trace。生产 `ActorCurrentQInbox` 必须在同一事务中 reservation + consume；这不是参考模型已经完成的能力。

### 4. Consumer 的唯一通过条件

对每条私有状态同时满足：

```text
owner_actor_id == decision_context.actor_id
AND formed_tick < current_q_trace.tick
AND retained
AND callable
AND source_event_id in allowed_source_event_ids
AND source_actor_id == current_q_trace.actor_id
AND priority_u64 >= activation_threshold_u64
AND affordance.operation_domain == current_q_trace.operation_domain
```

候选只能从 `ordinary_affordances` 复制出具体能力语义；记忆本身不携带动作模板。`target_actor_id` 只从当前 Q 复制，不从旧记忆或审计标签生成。

候选对下游只暴露六个字段：

```text
signature
primitives
operation_intent
local_change
expected_observable
target_actor_id
```

state ID、source event、memory revision、affordance ID 与 current-Q trace ID 全部留在私有 sidecar。多条记忆贡献相同语义时，候选只保留一份，所有来源 trace 仍保留。

最终返回值是两个不同类型的通道：`SelectorInput` 只包含 decision/actor/stage、六字段候选集合及其哈希；`PrivateTraceSidecar` 才包含记忆与 Q 谱系、谓词、输入哈希和边界状态。通用 selector 只允许接收前者。

### 5. 最小 API

```python
from reference_runtime import (
    assemble_decision_envelope,
    form_source_memory_event,
    reduce_source_memory_events,
)

formation = form_source_memory_event(perceived_event, priority_u64, consumer_policy)
memory_events = [] if formation is None else [formation]
states = reduce_source_memory_events(
    memory_events,
    perceived_source_events,
    ordinary_cause_records,
    decision_context["actor_id"],
    decision_context["tick"],
    consumer_policy,
)
envelope = assemble_decision_envelope(
    base_candidates,
    decision_context,
    current_q_trace,
    memory_events,
    perceived_source_events,
    ordinary_cause_records,
    consumer_policy,
)
selector_input = envelope["selector_input"]
private_trace = envelope["private_trace_sidecar"]
```

`join_source_memory_with_fixed_q` 和 `_assemble_from_reduced_states` 只用于纯 consumer/qualified-state 单元测试；生产映射不得用它们接收手工状态。参考入口会验证“调用方所给账本集合”内部自洽，但不能证明该集合是存储的完整原子前缀；生产调用必须由 actor-private store 连同 revision/head commitment 提供完整 snapshot。参考函数本身无时钟、全局随机、网络、环境变量、动态执行或写存储。

## 失败语义

| 情况 | 结果 |
|---|---|
| 没有 current Q / `arrived=false` | base candidates 原样进入 endpoint，状态为 `NO_ARRIVED_CURRENT_Q` |
| 来源身份未知 | 不形成具名来源记忆 |
| 某条记忆不合格 | 合法 SKIP；保留私有谓词 trace，不贡献候选 |
| domain 没有普通 affordance | 不贡献候选；不能凭记忆创造能力 |
| 多来源得到同一候选 | 语义 union 为一个；trace 保留全部来源 |
| 贡献与 base 已有候选相同 | 合法语义零差异；不能拿 lineage 冒充 delta |
| 形成/更新原因在账本中缺失、commitment 不同、owner 不同或来自未来 tick | 整个 snapshot 在 candidate contribution 前失败 |
| Q 的 recipient/decision/首边界/inbox revision 不匹配 | 整个 decision envelope 在 contribution 前失败 |
| 直接使用 qualified-state 测试 helper | sidecar 明示 `QUALIFIED_STATE_ONLY_REFERENCE_INTERNAL`，不得作为生产产物 |
| 缺/多字段、非法整数、重复 ID、无父因更新、越界或非法转移 | `RuntimeContractError`，fail closed，不输出半成品 |
| 生产中 M contributor 故障 | base 链可降级继续，但该 decision 标记 contributor unavailable，不能计入有效 M 证据 |

候选零差异不是运行错误。经验验收中的 `INVALID / INCONCLUSIVE / M_NOT_FALSIFIED_WITHIN_SUPPORT / M_FALSIFIED_WITHIN_SUPPORT` 仍由既有离线 K4 层在完整证据上判断，不能由 gameplay reference 自报。

## Godot 生产接入蓝图

仓库当前没有 `project.godot`、GDScript、NPC 决策循环或可直接修改的生产端口。本设计给出的接入顺序是：

1. 世界/机制原子结算器发布权威事件；感知系统为每个主体生成其实际可见的 attribution view。
2. NPC-owned private store 追加 perception、typed ordinary cause、memory lifecycle 三类账本，并在存档中携带 schema/policy version、store revision 和 head commitment。
3. `ActorCurrentQInbox` 在一个 decision 上原子 reservation 第一个未消费 Q；失败或成功路径都要按事务策略释放或提交，禁止双消费。
4. `AffordanceProvider` 从真实 world snapshot 和 operation registry 解析普通可执行操作；不允许手写测试 affordance 进入生产。
5. 决策引擎在 selector 前冻结一个 actor/decision/tick 一致的 snapshot，从完整账本前缀重放状态，再调用无状态 M contributor。
6. 通用候选 builder 做 semantic union，只把 `SelectorInput` 送给 selector；`PrivateTraceSidecar` 走独立私有通道。
7. 只有结算成功的世界变化进入 EventJournal；`prototype/narrative_mvp` 以后也只能只读消费这些已结算事件。

推荐的生产映射：感知端用 typed signal adapter；私有记忆用 NPC-owned service/resource + append-only transitions；M contributor 用 selector 前的 stateless decision plugin；trace 用与玩家状态隔离的 replay/debug channel。

## 生产实现前仍需补齐的真实缺口

这些不是需要 Owner 逐条“授权”的内部节点，而是下一轮实现必须完成并据成品复盘的工作：

- 普通 `MemoryPriorityPolicy`：决定 `priority_u64` 如何由事件显著性、主体注意和普通衰减产生；禁止读取未来 Q、社会标签或实验结果。
- `EligibleSourceEventQuery`：从当前 Q 与主体私有事件索引产生 `allowed_source_event_ids`，不能由测试 fixture 手填后直接升格生产。
- `OperationRegistry / AffordanceProvider`：把真实世界状态和机制原子解析成 `ordinary_affordances`。
- actor-private 存储、并发快照、存档迁移与 LOD 行为等价。
- 账本完整性事务：`store_revision/head_commitment` 必须和 decision snapshot 原子绑定；当前 reference 只证明所给集合自洽，不能证明调用方没有漏给已存在事件。
- typed `EventJournal -> MemoryCauseRecord` 唯一生产链和分类审计；当前 reference 能核对 opaque cause commitment，但不能证明上游没有把 LOD/剧情/结果原因错标成 `NEW_EVIDENCE`。
- `ActorCurrentQInbox` 的一次性 reservation/consume；当前 reference 校验绑定字段，但不能跨独立调用阻止重放。
- Godot 的类型路由/telemetry privacy gate：确保 `PrivateTraceSidecar` 不会因共享对象、日志或序列化配置进入 selector/player payload。
- 通用 NPC selector/attempt/settlement 接口及候选上限下的公平性/饥饿测试。
- 玩家可感知信号：如果 NPC 要表达“我记得”，这句话本身也必须走普通信号候选与实际结算。
- Python 契约与未来 Godot 类型/规范 JSON 的 conformance 测试及真实 NPC 密度性能测试。

参考限制是版本化的安全上限，不是最终调优值：最多 1024 个 memory events、1024 个 allowed source-event IDs、256 个当前私有状态、128 个普通 affordances、256 个 base candidates、512 个最终候选、每个候选 16 个 primitives、任一字符串 1024 个字符。溢出会 fail closed，不会静默截断，也不能由调用方放大。

## 产物入口

| 文件 | 用途 |
|---|---|
| [system-contract.json](./system-contract.json) | 系统意义、组件、数据、生命周期、失败语义、Godot 映射、验收标准和 `MRT-01`～`MRT-10` 决策节点 |
| [consumer-policy.json](./consumer-policy.json) | consumer 唯一允许读取的最小冻结策略与资源上限 |
| [reference_runtime.py](./reference_runtime.py) | 感知安全的形成事件、三账本绑定归约、纯 candidate consumer 与双通道 pre-selection envelope |
| [example-session.json](./example-session.json) | B 移动水容器、A 识别/未识别来源、同一 current Q 的两阶段示例 |
| [example_replay.py](./example_replay.py) | serialize/reload 后再确认 current Q 的可执行演示；只作 reference，不作 empirical evidence |
| [tests/](./tests/) | 契约、生命周期、账本血缘、Q 绑定、行为、去重、确定性、越权与独立校验器篡改测试 |
| [独立校验器](./independent_validator.py) | 不导入或执行 reference 的结构、AST、锁定哈希与历史边界审计 |
| [设计评估](./design-assessment.json) | 最终验证状态、证据和已知限制 |
| [函数索引](../.cursor/rules/auto_index/INDEX.md) | 由 `code-indexer` 自动生成的函数签名入口 |

## 验证

从仓库根目录运行：

```powershell
python -B experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/reference_runtime.py --validate-policy
python -B experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/example_replay.py --require-pass
python -B -m unittest discover -s experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/tests -p "test_*.py" -v
python -B experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/independent_validator.py --repo-root . --require-pass
```

随后还要运行既有 M architecture、K4 overlay、M target、readiness 与历史证据回归。最终状态和实际计数以 [design-assessment.json](./design-assessment.json) 为准。

## 迭代方式

本交付按项目的 [交付驱动协作规范](../collaboration-norm.json) 完成：Codex 自行记录可逆设计选择并交付完整成品；Owner 根据游戏意义、接口和验证结果复盘；复盘结论再进入下一轮设计/实现。内部证据措辞不再被包装成 Owner 微授权问题。
