# REQ-20260729-world-step-movement-kernel：World Step 与移动进度内核

状态：Done / R4 Accepted / Archived  
负责人：Codex  
最后更新：2026-08-02  
当前里程碑：M7（完成）

## 目标

在保留旧 tick、即时移动和实验语义的同时，以 `config-v3 + runtime_mode=world_step_v1` 新增显式 opt-in 的全体 World Step、移动进度状态机和游戏只读投影，并用三场景、两居民、一物品的垂直切片完成端到端验收。

## 范围

允许修改：

- `prototype/mcsk_ecosystem/mcsk_ecosystem/` 中的调度、移动、事件、reducer、service 与 server；
- 对应核心测试、实验归档与结果索引；
- `docs/systems/` 中的场景规则和实施方案；
- `prototype/mcsk_game_ui/` 中的固定 fixture 与后续新游戏应用。

不处理：

- 把旧 observer 改写成新游戏界面；
- 2D 坐标、朝向、碰撞、寻路网格和逐帧视线；
- 完整货币/销售/原子交易；
- 自由文本生成和完整情绪系统；
- 改写历史 Pilot/MCSK 结论。

## 必读入口

- `docs/systems/scene-node-world-step-movement.md`
- `docs/systems/world-step-movement-kernel-implementation-plan.md`
- `prototype/mcsk_ecosystem/README.md`
- `prototype/mcsk_game_ui/README.md`

仓库治理入口已经建立：`AGENTS.md`、`.cursor/rules/global.md`、`.cursor/rules/index_governance.md`、`docs/README.md` 与本需求专题 landing。仓库仍不存在 `TODO.md` 或 `docs/p0_interaction_optimization_todo.md`。

## 当前技术决定

- 新运行路径只由 `config-v3` 且 `runtime_mode="world_step_v1"` 启用；旧 `config-v1/v2` 永久保留 byte-exact legacy 语义；
- v3 中 `tick` 与 `world_step` 1:1：每完成一个 World Step 恰好推进一个 tick，不重命名或重解释旧 tick；
- 第 N 步的 eligible 集合只包含“步骤开始时已经存在，且 lifecycle 前置阶段后仍 alive”的 actor；第 N 步新生 actor 最早在 N+1 行动；
- lifecycle/environment 前置阶段结束后，先为 eligible actors 批量投递本步开始前已经存在的旧信号，再冻结公共世界投影；本步新信号最早 N+1 可见；
- R2 固定屏障为：全员 prepare → 全员 attempt → 单一 `world_step_resolved` → 全员 settlement → 全员 primary fact → 独立 lifecycle body effects；
- v3 信号身份必须纳入 `sender_actor_id`，允许同地同一步的不同居民发出相同形式的信号；v1/v2 继续使用原信号身份公式；
- v3 的 legacy `CivilizationRuntime.decide()` / `elapse()` 必须在写入任何事件前 fail closed；v3 时钟只由 World Step 调度器推进；
- R2 只接核心 `_actor_turn()` 自治链；Civilization 决策链本阶段不拆分，只增加 v3 入口门禁，完整 prepare/settle 拆分后置；
- 首版 resolver 采用基于冻结 claim/capacity 的确定性保守解析：不复用同一步释放的容量、不为后续失败回填、不追求最大可执行集合；
- v3 普通边默认工作量为 100，每点 `mobility_u64` 转换为 50 工作量；单步只作用当前相邻边，溢出不结转；
- v3 未完成移动用严格七字段 `pending_move` 表达；`move_progressed`、`move_paused`、`move_cancelled` 和进度版 `actor_moved` 都是版本化、可重算事件；
- 已有 pending 时，其他主要行动或移动落选发布 `move_paused` 并原样保留；死亡必须先发布 lifecycle `move_cancelled` 再 `actor_died`；
- legacy `actor_moved` 静态映射保留；v3 primary fact 按 movement result 动态选择 `move_progressed` 或 `actor_moved`；
- 先建立调度/移动纯契约与旧行为特征测试，再拆 prepare/settle；
- 不直接循环现有 `_actor_turn()`，不让后行动者看到同一步前序结果；
- 新 UI 只消费 `mcsk-game-read-v1` snapshot/events，不拼接旧 observer 或 mutation API；
- `fixed_scene_v1` 已连接正式 config-v3 验收 fixture；镜头、tab、速度与动画仍只属于 presentation state。

## 影响面

代码：

- R1 已新增 `scheduler.py`、`movement.py`；
- R2 已修改 config/model 门禁、`engine.py` 核心自治链与 v3 legacy 命令 guard、`contracts.py`、`state.py`；没有改动巨型 `civilization.py`；
- R3 已修改移动事件、reducer、journal/audit 与核心自治移动链；R4 已新增 `game_read.py` 并扩展 `service.py` / `server.py` 只读接口；Civilization prepare/settle 拆分仍不属于本需求。

文档：

- 正式规则保留唯一产品真值；
- 新实施方案记录兼容迁移与技术阶段。

测试：

- 旧行为特征测试；
- 调度顺序扰动、冲突、移动进度与 replay；
- 游戏 snapshot/events 契约测试。

索引与进度账本：

- auto index：仓库内 AST code-indexer 与 4 个超过 2,000 行巨型文件的 `# @section` 已完成；R3 源码改动后的全量索引与健康审计已同步；
- 模块规范：涉及；同步两份 system 文档；
- TODO/进度大盘：仓库不存在，由本卡记录；
- process insights：若发现 tick/信号/代码哈希新陷阱则补充；
- 资产索引/manifest：浏览器 receipt 已进入游戏 UI 代码哈希 inventory；实验 manifest 只由正式 runner 重建。

## 工作区基线

当前 checkout 已包含 Owner 的未提交/未跟踪 M runtime、M target、MCSK ecosystem 和 UI 归档工作。`prototype/mcsk_ecosystem/` 本身尚未被 Git 跟踪，因此新 worktree 无法继承真实基线；本需求继续在当前工作区实施，禁止回退或清理无关改动。

R4 C0（2026-07-30）再次确认：分支为 `main`；根 README 与 MCSK 理论文档已有 tracked 修改，`.cursor/`、核心、UI、实验、system docs 与 scripts 仍大面积未跟踪。以上均按 Owner/既有工作保留，不执行 reset、clean、stash、迁移或广泛暂存。

R4 文件归属：

| 工作流 | 单写者路径 | 说明 |
|---|---|---|
| 游戏只读核心 | `mcsk_ecosystem/game_read.py`、必要的 `service.py` / `server.py` 与专项测试 | snapshot/events 契约、scene 映射、分页、privacy、read-only |
| 验收运行 | 新增 fixture/driver 模块与对应测试 | 所有结果必须经过正式 contract、journal、reducer 与 Audit |
| 独立 UI | `prototype/mcsk_game_ui/` 下新建非 archive 应用 | 不修改或复用 `archive/observer_v1/` |
| 集成收口 | 当前 REQ、系统文档、README、landing、生成索引与实验结果 | 由主集成线程统一修改和验证 |

## 里程碑

- [x] M0 需求澄清：Owner 确认场景、世界步、移动进度和交互打断规则
- [x] M1 方案确认：选择 opt-in 双路径，确定 R1～R4 和垂直切片
- [x] M2 R1 完成：兼容调度地基、纯移动计算和特征测试
- [x] M3 R2 完成：全员 prepare、冲突解析和统一 settle
- [x] M4 R3 完成：移动进度、暂停、取消和相邻到达事件
- [x] M5 R4 完成：游戏 read model、fixture 与独立 UI 接入
- [x] M6 验证与索引同步：quick/full、实验、文档和索引通过
- [x] M7 收口归档：临时文件清理、需求卡移入 archive

## 验收标准

- [x] `config-v3 + runtime_mode=world_step_v1` 是新路径唯一门禁，非法或缺失组合 fail closed
- [x] `config-v1/v2` 的 journal bytes、digest、状态哈希和 legacy API 行为不被静默改义
- [x] 一个 World Step 只有一个时钟事件，且 `tick/world_step` 1:1
- [x] eligible 只含步骤开始已有且 lifecycle 后仍 alive 的居民；本步新生儿 N+1 才可行动
- [x] 旧信号批量投递后才冻结公共投影，每名 eligible 居民基于同一投影准备一次
- [x] 全员 prepare/attempt/settlement/fact 屏障和单一 `world_step_resolved` 顺序可由 journal 验证
- [x] 冲突结果确定且不依赖 actor 输入顺序
- [x] 首版 resolver 的保守容量、不回填和非最大集合语义有固定测试
- [x] v3 signal ID 纳入 sender，v1/v2 信号身份保持 byte-exact
- [x] v3 调用 legacy `decide/elapse` 在零事件写入下失败
- [x] 标准、慢速、暂停、取消和不跳点移动可重放
- [x] 游戏 snapshot/events 提供唯一 `current_scene_id` 真值
- [x] 三场景、两居民、一物品垂直切片端到端可观察
- [x] E01～E15 current 归档、quick 与新 R3 专项测试通过
- [x] 对外冻结游戏 API 前执行 `verify full`

## R2 非目标与后续加固

- `world_step_resolved` 是一次确定性业务解析记录，不等于整步已经具备数据库式原子提交；
- 进程中断、意外异常或事实物化中途失败时的整步缓冲、回滚和恢复协议属于后续事务性加固；
- R2 功能验收要求正常路径可重放、屏障顺序稳定并 fail closed，但不把“崩溃后自动撤销整步”误报为已完成；
- R2 不接 `CivilizationRuntime.decide()` 的外部 cue 路径，不在本阶段建设居民 cue planner。

## 当前进度记录

| 时间 | 阶段 | Codex 动作 | 结果 | 下一步 |
|---|---|---|---|---|
| 2026-07-29 | Planning | 审查两套时间语义、即时移动链和 observer API | 确认不能原地替换或让 UI 伪造进度 | 实施 R1 |
| 2026-07-29 | Planning | 完成四阶段迁移方案与首条垂直切片 | 可进入兼容地基实现 | 新增 scheduler/movement 纯契约与测试 |
| 2026-07-29 | Implementing | 启动 R1 scheduler/movement 纯内核 | 不接现有 runtime，不改变 legacy 行为 | 专项测试与兼容验证 |
| 2026-07-29 | Implementing | 完成 R1 纯内核、五组 legacy golden、quick 与 E01～E15 重建 | R1 可执行但未接 runtime；旧系统行为保持不变 | 实施 R2 prepare/settle 拆分 |
| 2026-07-29 | Implementing | 冻结 R2 config-v3 门禁、eligible、信号批投递、事件屏障、保守 resolver 与核心链边界 | R2 语义已可实施；M3 仍未完成，整步事务性明确后置 | 实现 config-v3 门禁与核心自治 prepare/attempt/resolve/settle/fact 链 |
| 2026-07-29 | Implementing | 完成 R2 config-v3 运行时、三段结算屏障、集中 resolver、sender-bound signal v2 与独立身体 lifecycle | R2 专项 25/25、legacy golden 5/5、quick 核心 221/221 + observer 22/22；M3 完成 | 重建 E01～E15，并在导航门槛确认后实施 R3 |
| 2026-07-29 | Verifying | 在当前 R2 代码哈希下完整重建并逐档校验 E01～E15 | 15/15 PASS；完整索引与所有主/变体归档一致 | 已获准先治理 repo/code index，随后进入 R3 |
| 2026-07-29 | Index Sync | 建立仓库 L0–L5 入口、模块边界、主题 landing 与过程陷阱索引；审查 Python code-indexer | repo index 已落地；仓库内 AST indexer 7/7 通过，四个巨型文件已补标准 `# @section` | 全量再生索引并跑治理回归 |
| 2026-07-29 | Implementing | 并行实现 v3 配置/Reducer、事件合同/审计与 engine 移动纵切 | 单边进度、暂停、主动/强制取消、相邻到达、动态 primary fact 已接通；v1/v2 双路径保留 | 运行 R3 专项、Audit、恢复与 legacy 门禁 |
| 2026-07-29 | Verifying | 验证慢速两步、沟通暂停、冲突落选、死亡前取消、溢出不跳点、event replay 与 archive snapshot resume | R3 runtime 8/8、state/config 7/7、集成专项 38/38、legacy 字节锁 7/7 PASS | 重建 code index、E01～E15 并运行最终 quick |
| 2026-07-29 | Complete | 完成 R3 code index、E01～E15 全量重建/status、最终 quick 与文档收据 | 核心 242/242、observer 22/22、实验 15/15、索引健康 0 findings；R3 收口 | 进入 M5，实施 `mcsk-game-read-v1` 与固定三场景垂直切片 |
| 2026-08-02 | Implementing | 完成 `game_read.py`、service/server GET 路由、raw-cursor privacy 分页与严格公开 DTO | projection/events/server 23/23；core/API/fixture 聚合 42/42 PASS | 接通固定 fixture 与 UI |
| 2026-08-02 | Implementing | 完成 `mcsk-r4-acceptance-v1` 七步 fixture、intent driver、真实物品 pickup 与独立 `fixed_scene_v1` | 157 raw events、head 156；Audit 13/13；DOM harness 初始 59 组 PASS | 真实浏览器验收与终审 |
| 2026-08-02 | Verifying | 终审发现并修复“页内播放尚未结束时暂停后继续可重复 fetch”竞态，busy guard 保持到 `playPlan` 完成 | DOM harness 增至 65 组；UI unittest 5/5 PASS | 桌面/移动 smoke |
| 2026-08-02 | Verifying | 用真实 acceptance service 完成桌面 `1280×800` 与移动 `390×844` smoke | 两端均到 sequence 156 / step 7；暂停/继续、重播、4×、tab、表达、转移通过；0 overflow / 0 console warning/error | 最终验证与证据刷新 |
| 2026-08-02 | Index Sync | 用仓库内 AST indexer 全量再生函数索引并运行索引器回归 | 29 indexed / 31 skipped / 0 warnings；indexer 7/7 PASS | full、实验、repo/link health |
| 2026-08-02 | Verifying | 修复历史 M-runtime L2 入口锁和 Pilot05 后续交付范围识别后，从零重跑最终 full 与 quick | full 22/22 suites、820/820 tests；quick 3/3 suites，核心 278/278、observer 22/22、fixed-scene 5/5，全部 PASS | 实验与归档治理 |
| 2026-08-02 | Experiment Sync | 由正式 runner 串行执行 `experiments --all`、`status`、`index` | 三条权威重跑均 exit 0；E01～E15 15/15 PASS；33 manifests 统一当前 code hash | 归档后 repo/link/diff 健康闸门 |
| 2026-08-02 | Archive Audit | 将本卡移入 archive 后运行成熟仓 repo index 与全仓 Markdown 链接审计 | repo index health 0 findings；149 Markdown / 511 本地链接 / 0 missing；旧 active 路径与陈旧状态入口均为 0 | 最终 `git diff --check` 后封账 |
| 2026-08-02 | Complete | 执行最终差异卫生检查并逐项复核 R4 目标、边界与归档入口 | `git diff --check` exit 0；M0～M7 与全部验收闸门完成；需求卡封账归档 | 无；后续 production 工作须新建独立 REQ |

## 当前验证账

| 验证面 | 结果 |
|---|---|
| 本实施方案结构校验 | `decision --strict` PASS；0 errors / 0 warnings |
| R1 专项测试 | scheduler 14、movement 20、legacy compatibility 5；合计 39/39 PASS |
| R2 专项测试 | config 6、contracts 8、runtime 7、signal identity 4；合计 25/25 PASS |
| R3 专项测试 | runtime 8、state/config 7、world-step contracts 14、R2 runtime 7、config 6；聚合矩阵 42/42 PASS |
| R3 独立证据 | progress/pause/arrival Audit PASS；event replay 与 archive snapshot resume continuation byte-exact |
| R3 `verify quick`（历史） | 核心 242/242、observer 22/22 PASS |
| R3 E01～E15（历史） | 15/15 PASS；33 份主/变体 manifest 统一 code hash `2e4bec06001e0891f61dbdc36357cb4923c3585cc7890445d9d37005cc95ddc3` |
| R3 实验索引（历史） | PASS；index hash `776ff1e5fdc93d5af99b18cfe7d5e73fdf380d5f394994b24a940dd0a7056fae` |
| R3 自动代码索引（历史） | 仓库内 AST indexer 7/7 PASS；四个 >2,000 行文件已补 `# @section`；R3 全量再生 26 indexed / 27 skipped / 0 warnings，repo index health 0 findings |
| R4 game read/API | projection/events/server 23/23；R4 core/API/fixture 聚合 42/42 PASS；未知 kind、private gap、safe integer/ID、405 均 fail closed |
| R4 fixture | 7 World Steps、157 raw events、head 156；journal/reducer replay、step-2 restore/continuation byte-exact；Audit 13/13 PASS |
| R4 UI | Python unittest 5/5；DOM harness 65 组断言；pause/resume 维持单一播放链 |
| R4 真实浏览器 | `1280×800` + `390×844`；到 sequence 156 / step 7；0 horizontal overflow、0 console warning/error；收据 `fixed_scene_v1/browser_receipts/R4.json` |
| R4 自动代码索引 | 29 indexed / 31 skipped / 0 warnings；仓库内 indexer 7/7 PASS |
| R4 `verify quick` | 3/3 suites PASS；核心 278/278、历史 observer 22/22、fixed-scene UI 5/5 |
| R4 `verify full` | 22/22 suites、820/820 tests PASS；包含 narrative MVP、M runtime 与历史 MCSK/Pilot 守卫 |
| R4 E01～E15 | `experiments --all` 与 `status` 均 exit 0；15/15 PASS；33 manifests（15 主档 + 18 variants）统一 code hash `3f929e746d670cbea32bbe552e754d8937cc4510e29d693e3607110212aa0ab4`，0 missing / 0 runner warnings |
| R4 实验索引 | `experiments index` exit 0；index hash `8b49153196006393abdcd61531ece62e4bdc342e078c9bf7b2a067af3d07ad27` |
| 历史 M-runtime/Pilot 守卫 | 根 L2 README 入口重锁，不改变受保护设计/validator 语义；M-runtime 67/67 + independent 160/160 PASS，最终 full 一并通过 |
| R4 repo index health | mature upgrade scan 正确识别现有治理面；`audit_index_health` 0 findings，未执行 injection |
| R4 Markdown links | 149 个 Markdown、511 个本地链接、0 missing；active REQ 路径引用与陈旧入口均为 0 |
| R4 diff hygiene | `git diff --check` exit 0；仅报告工作区既有 LF→CRLF 提示，无 whitespace error |

## R4 已知边界

- fixture 的物品交接是表达之后由另一居民独立执行的 reachable/capacity-checked pickup，不是双边 give/accept、产权、许可或原子交易；
- events 分页每次从账本前缀重放以建立投影，复杂度为 O(N)；足以支持固定验收切片，但不是生产规模分页实现；
- 本卡证明 Python reference 的 R4 接口与固定 UI；不证明 Godot production、动态路线、道路开闭、连续地形/负重减速或完整交易已经实现。

## 收口清单

- [x] 无未归属临时文件
- [x] 无错误/过期文档留在活跃入口
- [x] 所有索引已更新或明确无需更新
- [x] 测试与实验重建证据已记录
- [x] 用户可从本卡看懂当前阶段、剩余工作和实现边界
- [x] 归档路径、repo index health 与 Markdown 本地链接通过
- [x] `git diff --check` 通过后封账
