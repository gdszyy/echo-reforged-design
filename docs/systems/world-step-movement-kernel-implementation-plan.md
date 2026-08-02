# World Step 与移动进度内核实施方案

规范 ID：`REQ-20260729-world-step-movement-kernel`  
文档类型：技术实施与迁移方案  
文档状态：`CURRENT / R4 ACCEPTANCE EVIDENCE`  
实施状态：`R1 / R2 / R3 / R4 IMPLEMENTED IN PYTHON REFERENCE`；World Step、移动状态机、游戏只读投影与固定场景 UI 已接入  
负责人：Codex / 社会模拟器核心  
主要读者：核心开发、测试、游戏 UI 开发  
版本：v1.6（2026-08-02）

## 一句话结果

在不改写旧 `tick`、旧 `actor_moved` 和 E01～E15 历史语义的前提下，为模拟器新增一条显式 opt-in 的 World Step 执行路径，使所有居民基于同一步开始快照准备行动，并让慢速移动、暂停、取消和相邻到达成为可重放的核心事实。

## 当前允许与阻止的动作

R1～R3 已完成：

- 已用固定 digest、状态哈希和 replay 锁定旧调度、旧事件顺序；
- 已建立不修改公共世界的 `WorldStepContext`、`PreparedAction` 和确定性冲突排序契约；
- 已建立纯整数移动工作量计算契约，覆盖慢速、零投入、溢出、不跳点和重复投入保护；
- 已用 `config-v3 + runtime_mode=world_step_v1` 接入全员共同快照、集中解析和统一结算；
- 已让冲突失败者通过独立 lifecycle 链继续发生身体变化，并让同一步同内容信号以 sender-bound v2 身份并存；
- 已接入默认边工作量 100、每点 mobility 50 的纯整数移动计算，并以 `pending_move` 表达未完成单边移动；
- 已发布严格版本化的 `move_progressed`、`move_paused`、`move_cancelled` 与进度版 `actor_moved`，并由 reducer、journal 和独立 audit 重算；
- 已验证慢速两步、主要沟通暂停、冲突落选暂停、死亡前取消、高速溢出不跳点、event replay 与 snapshot resume。

R4 已完成：

- `mcsk-game-read-v1` snapshot/events 只读暴露已结算场景、人物、物品、表达和移动进度；
- `mcsk-r4-acceptance-v1` 用正式 config-v3、journal、reducer、contract 与 Audit 运行 A→R1→B 固定切片；
- 独立 `fixed_scene_v1` 从 step 0 snapshot 初始化并按 raw journal cursor 播放 events；
- 桌面 `1280×800` 与移动 `390×844` 真实浏览器验收已通过。

当前禁止：

- 把现有 `_advance_one()` 直接改成按顺序循环所有居民；
- 把现有 `tick` 直接重命名为 `world_step`；
- 改写旧 `config-v1/v2`、旧 `move` / `move_location` 或历史归档的业务含义；
- 让 v3 通过 legacy `CivilizationRuntime.decide()` / `elapse()` 单独推进时间；
- 在 R2 中接入或重构 Civilization 外部 cue 决策链；
- 让 UI 根据动画、坐标或旧 observer 接口自行推导移动真值；
- 把已实现的单边 `pending_move` 误报为整条 path/route 自动导航；
- 把 Python reference + fixed fixture 的 R4 验收宣称为 Godot production 或正式游戏 shell。

最危险的误读：v3 已实现单边移动进度与游戏只读投影，但 v1/v2 仍是 legacy 即时到达；v3 也没有整条路线队列、道路开闭事件、连续负重/地形减速或 Godot production。`world_step_resolved` 不表示整步已经具备进程崩溃后的原子回滚；`fixed_scene_v1` 接入的是 Python 权威 fixture，不是 UI 自造状态，也不是正式游戏运行时。

## 1. 当前证据

| 当前事实 | 代码证据 | 对实施的约束 |
|---|---|---|
| v1/v2 每个 tick 只让一名居民行动 | `engine.py::EcosystemEngine._advance_one()` 使用轮询 actor | 旧 tick 继续保持 legacy；v3 由 `_advance_world_step_one()` 全员调度 |
| 文明入口自己推进时间且只处理指定 actor | `civilization.py::CivilizationRuntime.decide()` | v1/v2 原样保留；v3 在零事件写入前 fail closed，完整拆分后置 |
| 候选生成后立即尝试和修改世界 | `_actor_turn()` 与 `decide()` | R2 先拆核心 `_actor_turn()`；Civilization 完整拆分后置 |
| v1/v2 移动选中后同 tick 立即到达；v3 按工作量推进 | legacy `actor_moved`；v3 `move_progressed` / 进度版 `actor_moved` | 两条明确版本并存，不能靠缺字段猜测或改写旧事实 |
| 信号在之后的 tick 才能到达 | `_arrive_signal()` 要求 emitted tick 小于当前 tick | 第一版 World Step 保留“下一步接收”，简短即时反应后置 |
| 旧 observer 接口不是游戏场景投影 | `/api/people`、`/api/civilization`、`/api/timeline` 保持历史用途；`/api/game/snapshot` 与 `/api/game/events` 独立存在 | fixed UI 只消费新 read model，不拼接旧接口 |

## 2. 技术选项与决定

需要回答的问题：怎样引入全体 World Step 和移动进度，同时保持现有实验与 replay 可解释？

| 选项 | 影响 | 结论 |
|---|---|---|
| A. 原地替换旧 tick 调度 | 改动最少，但所有生态频率、信号时序、事件数与历史结论一起变义 | 拒绝 |
| B. 新增 opt-in World Step 路径，旧配置继续 legacy | 有双路径迁移成本，但语义、回滚和对照最清楚 | 采用 |
| C. 只在 UI 里模拟移动进度 | 开发快，但动画会成为伪真值，无法审计暂停/取消 | 拒绝 |
| D. 先接移动事件，再决定时间语义 | 会把 `pending_move` 绑定到错误的 tick 单位 | 拒绝 |

技术决定：选择 B。旧 `config-v1/v2` 永久保留 byte-exact legacy 行为；新 World Step 只允许由 `config-v3` 且 `runtime_mode="world_step_v1"` 启用。v1/v2 不补默认 `runtime_mode`，v3 缺失或使用其他 mode 必须在运行前 fail closed，不做静默迁移。

### 2.1 v3 配置与时间合同

| 项 | v1/v2 | v3 `world_step_v1` |
|---|---|---|
| 启用方式 | 保持原 schema 与原入口 | `schema_version=config-v3` 且 `runtime_mode=world_step_v1` |
| 时间推进 | legacy `advance/decide/elapse` 原样 | 只能由 World Step 调度器推进 |
| tick / world_step | 只有旧 tick 语义 | 1:1；完成一步恰好增加一个 tick，`world_step == tick` |
| `CivilizationRuntime.decide/elapse` | byte-exact 保留 | 写任何事件前 fail closed |
| signal identity | 原公式 | 新公式必须纳入 `sender_actor_id` |
| 归档解释 | legacy reducer/contract | 明确记录 v3 mode，不允许降级伪装成 legacy |

决策负责人：社会模拟器核心实现负责人。  
所需输出：兼容测试、显式版本门禁、可重放事件、确定性冲突测试和游戏 read model fixture。  
 meanwhile 可继续工作：独立 UI 可基于 fixture 开始视觉壳与前端状态机，不得连接成生产真值。

## 3. 四个结果切片

| 结果切片 | 为什么存在 | 主要改动 | 完成时可观察结果 |
|---|---|---|---|
| R1 兼容调度地基 | 先把旧时间语义与新语义隔离 | 调度类型、旧行为特征测试、纯移动计算 | 新代码存在但旧 journal/replay 结果不变 |
| R2 全员准备与统一结算 | 防止同一步后行动者偷看前行动者结果 | config-v3 门禁、核心自治 actor chain、公共投影、事件屏障、保守 resolver | 每名合格居民基于同一投影准备一次，所有尝试集中解析后再结算 |
| R3 移动进度状态机 | 让慢速、暂停和取消成为核心事实 | edge work、`pending_move`、进度/暂停/取消/到达事件与 reducer | 标准、两步慢速、暂停保留、强制取消和不跳点可重放 |
| R4 游戏只读投影 | 让 UI 只消费权威状态 | `mcsk-game-read-v1` snapshot/events、固定 seed fixture | 独立 UI 能一次读取场景状态并增量播放已结算事件 |

这四项不能合并为一次大改：R2 会改变调度边界，R3 会改变状态/事件，R4 会冻结外部接口，分别需要独立兼容与验收决策。

## 4. R1：兼容调度地基

### 4.1 必需结构

新增内部类型：

```text
WorldStepContext
  world_step
  source_tick
  world_snapshot_hash
  eligible_actor_ids
  time_event_id

PreparedAction
  actor_id
  decision_id
  source_snapshot_hash
  candidate_signature
  physical_commitment
  conflict_claims

ConflictClaim
  conflict_key
  mode                 # exclusive | capacity
  amount_u64
```

第一批类型只表达边界，不新增 journal kind，也不启用新的外部 API。

### 4.2 确定性冲突排序

冲突优先级必须由以下稳定输入推导：

```text
conflict_rank =
hash(seed, world_step, conflict_key, actor_id)
```

actor 列表排序只能稳定事件记录顺序，不能决定赢家。打乱输入 actor 顺序后，业务赢家和最终状态必须相同。

### 4.3 纯移动计算

R1 同时建立不写世界的整数移动函数：

```text
applied_work =
min(max(effective_mobility, 0), required_work - previous_progress)

next_progress =
previous_progress + applied_work

completed =
next_progress == required_work
```

它必须验证：

- 起点等于角色当前场景；
- 终点是相邻节点；
- 同一未完成移动不能静默换目标；
- 超出工作量的移动能力丢弃，不进入下一条边；
- 所有单位为非负整数，不使用浮点；
- 纯函数结果不直接修改 actor、物品或 journal。

### 4.4 R1 实施结果

R1 已新增：

- `mcsk_ecosystem/scheduler.py`：冻结世界步上下文、上下文承诺、Prepared Action、冲突 claim 与稳定排序；
- `mcsk_ecosystem/movement.py`：单条相邻边的纯整数移动进度计算；
- scheduler、movement 与 config-v1/v2 legacy golden 测试。

这批代码没有被 `engine.py`、`civilization.py`、reducer 或 journal 导入。当前运行时仍然是旧调度和即时移动；R1 只建立 R2/R3 可依赖的边界，不能解读为 World Step 已经上线。

## 5. R2：全员准备与统一结算

### 5.1 Eligible 集合

第 N 步进入 lifecycle 前先冻结“步骤开始时已存在”的 actor ID 集合：

```text
start_actor_ids_N =
  actor IDs present when World Step N begins

eligible_actor_ids_N =
  sorted(start_actor_ids_N ∩ actor IDs alive after lifecycle_N)
```

因此：

- 步骤开始已存在但在 lifecycle_N 死亡的 actor 不可行动；
- lifecycle_N 中出生的 actor 不在 `start_actor_ids_N`，最早在 N+1 行动；
- eligible 集合一旦建立，本步不因后续 actor 事实重新增删；
- actor 输入顺序不参与资格或冲突赢家判断，只允许用于稳定发布顺序。

### 5.2 公共投影与信号批量投递

新 World Step 的准备基线不是完整 reducer state hash，而是显式公共世界投影。该投影包含当前 tick、actor/位置/账户、signals、objects/spaces/body blocks 与公共 last-fact 引用；排除 actor-private 内容和每次私有 commit 都会改变的 journal head 字段。

冻结顺序：

1. 完成 lifecycle/environment 前置阶段并建立 eligible 集合；
2. 对 eligible actors 批量投递所有在本步开始前已经存在且仍有效的信号；
3. 完成全部旧信号 arrival/delivery 事件；
4. 冻结一次公共世界投影及其 SHA-256；
5. 所有 prepare 绑定同一个 `world_snapshot_hash`。

不得在 actor prepare 之间穿插 signal arrival 或其他 world-scope 事实。本步 fact 阶段新发出的信号最早在 N+1 的批量投递阶段可见。

v3 signal ID 的确定性身份材料必须包含：

```text
sender_actor_id,
tick/world_step,
operation_domain,
physical_form,
trace_tokens,
recipient_actor_id,
location_id,
space_id
```

这样不同居民可以在同地同一步发出相同形式的信号而不冲突。v1/v2 的 signal ID 公式和历史事件校验保持不变。

### 5.3 固定事件屏障

新 World Step 的固定顺序：

```text
一个 time_advanced
→ 记录步骤开始 actor 集合
→ lifecycle/environment 前置阶段
→ 建立 eligible 集合（本步新生儿排除）
→ 批量投递旧信号
→ 冻结公共世界投影
→ 全体 eligible actor prepare
================ prepare barrier
→ 全体 action_attempted
================ attempt barrier
→ 单一 world_step_resolved
→ 全体 action_settled
================ settlement barrier
→ 全体 completed action primary facts
================ fact barrier
→ 独立 lifecycle body effects
→ 生成步末快照
```

硬边界：

- prepare 可写 actor-private 推理证据，但不得写公共世界事实；
- 所有 `PreparedAction.source_snapshot_hash` 必须相同；
- 所有 prepare 完成前不得写任何 `action_attempted`；
- 所有 attempt 完成前不得写 `world_step_resolved`；
- 每步恰好一个 `world_step_resolved`，它引用本步全部 attempt，并记录每个 decision 的物理/冲突解析结果；
- 每个 settlement 必须引用自己的 attempt 和同一个 `world_step_resolved`；
- 所有 settlement 写完后才能物化第一个 primary fact；
- primary fact 只允许来自 resolved 为成功的 settlement；
- lifecycle body effects 不再挂在某个 actor 的行动 settlement 后立即执行，而是在全部 primary facts 后通过独立 lifecycle 因果链统一发布；
- 同一步新发出的信号最早下一步被其他居民接收；
- v3 每个 World Step 恰好一个 `time_advanced`，且 tick/world_step 1:1。

### 5.4 首版 resolver：确定性但保守

首版 resolver 以冻结公共投影中的 exclusive claims 与 capacity 为唯一分配基线：

- 每个 claim 使用 `hash(seed, world_step, conflict_key, actor_id)` 排序；
- 一个行动必须赢得自己的全部 claims 才能被接纳；
- capacity 只使用步初冻结值，不把本步其他行动将释放的容量提前回收再分配；
- 某个已接纳行动后来因一致性校验失败时，不为落选行动补位；
- 不执行组合搜索，不保证接纳数、总效用或资源利用率最大；
- 输入 actor 顺序变化不得改变 winner、reason 或最终业务状态；
- 冲突落选者仍有 attempt、resolved outcome 和 rejected settlement，但不得产生成功 fact。

这是一项明确的首版产品/技术决定，不再把“最大可执行集合”作为 R2 验收目标。

### 5.5 核心接入与后置项

R2 只拆核心 `engine.py::_actor_turn()` 自治链。legacy `_actor_turn()` 可作为“prepare 后立即 attempt/settle/fact”的兼容 wrapper，v1/v2 事件 bytes、父链与状态哈希必须保持不变。

`CivilizationRuntime.decide(actor_id, cue)` 与 `elapse()`：

- v1/v2 完全保持 legacy 行为；
- v3 在生成 time/event/state 变化前 fail closed；
- Civilization 的 observation/options/selection/attempt/settle 完整拆分不属于 R2，待核心 World Step 稳定后单独实施；
- 新 World Step 不得调用 legacy `decide()` 模拟全员行动。

R2 的 `world_step_resolved` 是逻辑解析屏障，不是整步事务提交证明。进程中断、未预期异常或事实物化中途失败时的整步缓冲、原子提交、回滚与恢复协议属于后续加固；M3 不以“数据库式整步事务”作为已完成能力。

### 5.6 R2 实施结果

R2 已落地：

- `model.py`：严格的 config-v3 / `world_step_v1` 门禁与默认配置；
- `engine.py`：legacy 即时 wrapper、全员 prepare、attempt barrier、集中 resolver、settlement barrier、fact barrier 与独立 body lifecycle；
- `contracts.py`：`world_step_resolved`、World Step attempt/settlement 扩展与完整父链校验；
- `state.py`：legacy + sender-bound v2 信号身份兼容，以及 lifecycle 身体事实；
- `test_world_step_config.py`、`test_world_step_contracts.py`、`test_world_step_runtime.py`、`test_world_step_signal_identity.py`：25 条专项测试。

当前证据：

- config-v1/v2 五组固定 journal/state golden 原值通过；
- R2 专项 25/25；
- quick：核心 221/221、observer 22/22；
- v3 replay、恢复后续跑、actor mapping 顺序扰动、新生儿 N+1、同一步多人同内容信号和冲突失败者身体生命周期均通过。

R2 改动使其上一版 E01～E15 归档的 code hash 失效；R2 阶段随后完成了 15/15 PASS 重建。当时的 code hash 为 `3a816af356c36849f549c7f8f309859b4bbab057b5de7c103b225db4e02f91f8`，实验 index hash 为 `1f786001efe6fb6b47fcf4b70d90ee973af11c60160567f11be39cf113d29060`。这两个值只用于标识 R2 历史收据，R3 当前收据见下一节。

## 6. R3：移动进度事件与状态

目标状态：

```text
pending_move = null | {
  edge_id,
  from_scene_id,
  to_scene_id,
  progress_work_u64,
  required_work_u64,
  started_at_world_step,
  last_progress_world_step
}
```

第一版事件：

| 事件 | 状态结果 | 主要字段 |
|---|---|---|
| `move_progressed` | 创建或增加 `pending_move`，角色仍在起点 | schema、actor、完整 `movement_result`、operation domain |
| `move_paused` | 进度字节不变，记录主要行动占用或移动落选原因 | schema、pending、reason、occupied operation/status |
| `move_cancelled` | 清除进度，角色仍在起点或由强制事件另行移动 | schema、before pending、reason、operation domain |
| `actor_moved` | 达到 required work 后原子进入相邻终点并清除进度 | legacy v2 字段、schema、completed `movement_result` |

旧 `actor_moved` 继续允许 legacy immediate 形状；只有新 World Step 配置才要求进度父链。回放器必须能同时解释两种明确版本，禁止靠“字段碰巧缺失”猜测。

### 6.1 R3 实施结果

- v3 rules 显式增加 `default_edge_work_u64=100` 与 `mobility_work_unit_u64=50`，均限制为正 u64；v1/v2 rules 字段集合不变；
- v3 state schema 为 `mcsk-ecosystem-state-v3`，初始角色和新生儿都显式带 `pending_move=null`；
- 有向边 ID 由 `{from_scene_id,to_scene_id}` 的规范化 SHA-256 确定，方向相反时 ID 不同；
- World Step `move` commitment 冻结唯一 `movement_result`；未完成发布 `move_progressed`，完成直接发布进度版 `actor_moved`，不写临时 100/100 pending；
- 已有 pending 而本步完成其他主要行动，或移动因冲突/物理条件被拒绝时，发布非 mutation 的 `move_paused`，进度与 `last_progress_world_step` 原样保留；
- `move_cancelled` 是强取消；死亡路径必须先用 lifecycle settlement 取消，再发布 `actor_died`；
- 高 mobility 只应用当前边剩余工作，溢出写入 `discarded_work_u64`，不得进入下一条边；
- Contracts、Journal、Reducer 与 Audit 共享动态 primary fact 规则：v3 incomplete move 对应 `move_progressed`，completed move 对应 `actor_moved`，legacy 映射不变。

R3 明确未包含整条 route 队列、道路开闭事件、按负重/地形连续减速、Civilization 外部 cue planner 或游戏 read model；这些能力不得从单边 pending 反推。

R3 最终收据：

- `verify quick`：核心 242/242、observer 22/22 PASS；
- R3 聚合专项：42/42 PASS；legacy 字节锁：7/7 PASS；
- E01～E15：33 份主/变体 manifest 使用同一 code hash，15/15 PASS；
- R3 历史 code hash：`2e4bec06001e0891f61dbdc36357cb4923c3585cc7890445d9d37005cc95ddc3`；
- R3 历史实验 index hash：`776ff1e5fdc93d5af99b18cfe7d5e73fdf380d5f394994b24a940dd0a7056fae`；
- 自动代码索引：26 indexed / 27 skipped / 0 warnings；repo index health：0 findings。

## 7. R4：游戏只读接口

不扩展旧 observer 页面成为游戏接口。新增 `mcsk-game-read-v1`：

### 7.1 `GET /api/game/snapshot?scene_id=&step=`

冻结顶层字段：

```text
schema_version, projection_version, run_id, as_of_world_step,
head_sequence, head_event_id, state_hash,
selected_scene_id, scenes[], actors[], objects[], public_expressions[]
```

关键对象：

- scene：`scene_id`、名称、persistent/route、exits、occupants、objects；
- actor：唯一 `current_scene_id`、`pending_move`、公开 current action；
- object：当前场景、持有者、容器、open/locked；
- expression：发送者、接收者、形式、speech act、展示文本、有效步。

`current_scene_id` 是游戏空间唯一真值。现有 `location_id + space_id` 只能作为迁移调试信息，不能成为 UI 判断人物位置的第二套规则。

### 7.2 `GET /api/game/events?after_sequence=&limit=`

冻结顶层字段为 `schema_version`、`projection_version`、`run_id`、`after_sequence`、
`next_sequence`、`head_sequence`、`head_world_step`、`head_state_hash`、`has_more` 与
`events[]`。首版使用轮询，不建设 WebSocket/SSE。

事件 envelope 必须带：

```text
event_id, sequence, world_step, phase, kind,
actor_id, scene_id, scope, parent_event_ids, payload
```

公开 payload 固定为 `reason`、`parent_events`、`hidden_parent_count` 与 `changes`；每个
change 携带 entity type/id 及完整 before/after DTO。UI 不得逐条 N+1 查询后再自行补全状态。

分页 cursor 绑定 raw journal sequence，而不是可见事件计数：private/audit 事件会形成 sequence
间隔；`next_sequence` 是本页扫描到的最高 raw sequence，空终页也可推进到 head；
`has_more` 当且仅当 `next_sequence < head_sequence`。world event kind 使用显式公开 allowlist，
未知 kind fail closed。actor-private/audit payload、隐藏 sender 与不可公开父事件不会进入输出。

### 7.3 R4 实施结果

- `game_read.py` 从 journal/reducer 生成 step snapshot 与 raw-cursor event pages；alive-only
  occupants、唯一 `current_scene_id`、typed movement/portal exits、JavaScript safe integer 与安全
  public ID 均严格校验；
- `service.py` 仅增加只读方法，`server.py` 只接受两条 GET 路由；其他 HTTP method 统一返回
  JSON 405，且不会调用 service；
- `game_read` projection/events/server 专项 23/23 PASS；R4 core/API/fixture 聚合 42/42 PASS；
- 事件页从 step 0 跨 privacy gap 重建到 final snapshot，最终 cursor/head 为 156，p000 位于 B；
- event page 当前按请求 replay 前缀，复杂度为 O(N)，适合冻结验收切片但不是大规模生产读取方案。

## 8. 第一条垂直切片

固定内容：

```text
常驻场景 A → 路线场景 R1 → 常驻场景 B
2 名居民
1 件可转移物品
```

已完整演示：

1. 甲开始慢速移动，第一步仍在 A；
2. 乙在下一步与甲完成主要对话，甲的移动暂停且进度保留；
3. 甲继续投入并进入 R1；
4. 甲发布一条公开表达；
5. 物品在可达和容量校验后发生真实转移；
6. UI 用 snapshot 初始化，用 events 增量播放全过程。

fixture 使用 7 个 World Steps、157 条 raw journal events（head sequence 156）；最终 p000 在 B、
p001 在 R1，物品 holder/custodian 均为 p001。表达是 p000 对 p001 的 targeted offer，随后由
p001 独立执行 reachable/capacity-checked pickup；这不是双边 give/accept、产权、许可或原子交易。

这条切片不包含货币、报价、原子交易、自由文本生成、完整情绪、坐标、碰撞、朝向或视线。

## 9. 分期验收

### R1 验收

- 旧配置 journal 事件业务字节、digest 与 replay 等价；
- legacy `advance/decide/elapse` 行为有特征测试；
- 纯冲突排序不受 actor 输入顺序影响；
- 纯移动函数覆盖标准、慢速、零投入、溢出和换目标拒绝；
- 当前 E01～E15 在新 code hash 下重建并通过。

### R2 验收

- 只有 `config-v3 + runtime_mode=world_step_v1` 能进入新路径，非法组合零事件 fail closed；
- v1/v2 legacy golden 的 journal bytes、digest、状态哈希和 replay 不变；
- 一个 World Step 恰好一个 `time_advanced`；
- v3 的 `tick == world_step`，每步只各增加一；
- eligible 等于“步骤开始已有且 lifecycle 后仍 alive”，本步新生儿直到 N+1 才 prepare；
- 所有旧信号 delivery 早于公共投影冻结，prepare 间没有 world-scope delivery；
- 每名合格居民恰好一次 prepare；
- 所有准备引用同一个公共投影哈希；
- journal 可验证 prepare barrier、attempt barrier、单一 `world_step_resolved`、settlement barrier、fact barrier 与独立 lifecycle body effects；
- 多人争抢同一有限资源只有一个确定性容量赢家；
- 交换 actor 输入顺序不改变业务结果；
- 保守 resolver 不复用同一步释放容量、不回填后续失败者，也不宣称最大可执行集合；
- 冲突失败者不产生成功事实。
- v3 两名 actor 的相同形式信号具有不同且可重放的 signal ID；v1/v2 signal ID 不变；
- v3 `CivilizationRuntime.decide/elapse` 在零事件、零状态变化下 fail closed。

### R3 验收

- 标准一边一步到达；
- 50/100 两步到达；
- 普通交互暂停并保留；
- 强制取消清零；
- 高速不跳点且溢出不结转；
- A→R1→B 必须依次经过 R1；
- replay、snapshot restore 与 continuation 等价。

实施结论：以上 R3 条目均已由运行时、reducer/contract 负向测试、独立 Audit、event replay 和归档 snapshot resume 覆盖。道路关闭作为强制取消的具体触发源不属于本阶段；已覆盖的强制源为死亡。

### R4 验收

- snapshot 一次返回场景可渲染真值；
- events 分页无遗漏、无重复、顺序稳定；
- subject/privacy 边界不因游戏投影泄漏；
- 固定 seed fixture 与 API 输出一致；
- UI 改动画或镜头不改变核心状态哈希。

实施结论：以上 R4 条目已由 API 专项、7-step fixture replay/Audit、65 组 DOM harness
断言与真实浏览器覆盖。桌面 `1280×800` 和移动 `390×844` 均播放到 sequence 156 / World
Step 7，无横向溢出或 console warning/error；暂停后继续保持单一播放链。UI 的场景选择、
速度和镜头只修改 presentation fingerprint，不修改 authoritative fingerprint 或核心 state hash。

R4 最终验证收据（2026-08-02）：

- `verify quick`：3/3 suites PASS；核心 278/278、历史 observer 22/22、fixed-scene UI 5/5；
- `verify full`：22/22 suites、820/820 tests PASS，包含 narrative MVP、M runtime 与历史 MCSK/Pilot 守卫；
- `experiments --all`、`experiments status`、`experiments index` 三条权威串行重跑均退出 0，E01～E15 为 15/15 PASS；
- 33 份 manifest（15 主档、18 variants）统一使用 code hash `3f929e746d670cbea32bbe552e754d8937cc4510e29d693e3607110212aa0ab4`，无缺失或 runner warning；
- 当前实验 index hash 为 `8b49153196006393abdcd61531ece62e4bdc342e078c9bf7b2a067af3d07ad27`；
- 自动代码索引为 29 indexed / 31 skipped / 0 warnings，索引器回归 7/7 PASS；
- 成熟仓库 index health 为 0 findings；149 个 Markdown 中检查 511 个本地链接，0 缺失；
- 真实浏览器事实冻结在 `prototype/mcsk_game_ui/fixed_scene_v1/browser_receipts/R4.json`。

## 10. 迁移、回滚与证据

- 新运行只能由 `config-v3 + runtime_mode=world_step_v1` 显式启用；v1/v2 不注入 mode 默认值；
- 回滚是新建或恢复 v1/v2 legacy run，不是在同一 v3 归档上切换 mode 并重解释事件；
- 已写入的新 World Step 归档不能用 legacy reducer 伪装加载；
- v3 直接调用 legacy `decide/elapse` 必须在写任何事件前失败；
- 任何参与代码哈希的改动都会使当前 E01～E15 失去 current 状态，阶段结束前必须重建；
- 旧实验结果保留其历史解释，不用新调度结果回写旧结论；
- `verify quick`、新专项测试、E01～E15 status/index 是每阶段最低验证；
- 本次 R4 已在冻结游戏 read API 前执行并通过 `verify full`；后续任何新 public contract 仍须重复该门禁。

## 11. 待技术评估

| 问题 | 当前证据 | 要求输出 | 影响 | 不阻塞的工作 |
|---|---|---|---|---|
| 整步事务与崩溃恢复 | 当前 journal/reducer 是逐事件单写入，没有整步回滚边界 | 事件缓冲/预检/commit marker/恢复协议对比与故障注入证据 | World Step 生产加固 | R2 正常路径、屏障与 replay |
| 边工作量更正后保留绝对值还是比例 | R3 已冻结每条 pending 的绝对 required work，但没有边更正事件 | 更正/补偿事件示例 | 后续道路/地图版本迁移 | 当前固定工作量运行 |
| 内部 space 如何映射唯一 scene | R4 顶层 fixture 已由显式 `game_read.scenes` 映射唯一 scene；一般 location + space 仍是双字段 | broader migration mapping 与冲突检查 | 后续嵌套场景/生产迁移 | 当前顶层路线场景切片与 R4 API |

入口容量首版采用确定性保守 resolver、出生者 N+1 才 eligible 已是 v1.2 决定，不再列为待评估。表中评估不重新打开已经确认的 World Step、移动和事件屏障规则。

## 12. 版本记录

| 版本 | 日期 | 语义变化 |
|---|---|---|
| v1.0 | 2026-07-29 | 确定 opt-in 双路径迁移、四个结果切片、游戏 read model 边界与首条垂直切片 |
| v1.1 | 2026-07-29 | 记录 R1 纯调度/移动内核、legacy golden 与当前代码哈希实验重建完成；生产运行语义仍保持 legacy |
| v1.2 | 2026-07-29 | 冻结 config-v3/world_step_v1、tick 1:1、N+1 新生儿、旧信号批投递、五段事件屏障、v3 sender signal ID、legacy v3 fail-closed、核心链限定与保守 resolver；整步事务性后置 |
| v1.3 | 2026-07-29 | 完成 R2 运行时、事件合同、信号 v2、独立身体生命周期、顺序扰动与 replay 验收；记录 R3 前的巨型文件导航维护门槛 |
| v1.4 | 2026-07-29 | 完成 R3 单边工作量、pending、暂停、强制取消、相邻到达、动态 primary fact、replay/snapshot continuation 与 legacy byte-exact 验收；下一阶段转入 R4 |
| v1.5 | 2026-07-29 | 写入 R3 最终 quick、E01～E15、code/index hash 与 repo/code index 收据；明确 R2 哈希仅为历史收据 |
| v1.6 | 2026-08-02 | 完成 R4 `mcsk-game-read-v1`、raw-cursor privacy 分页、确定性三场景 fixture、独立 fixed-scene UI 与桌面/移动浏览器验收；保留 Godot、动态路线、道路关闭、连续减速、完整交易及 O(N) event replay 限制 |
