# REQ-20260803-live-mining-world：实时矿场世界会话

状态：Done / Railway Published / Archived
负责人：Codex
最后更新：2026-08-03
归档日期：2026-08-03
当前里程碑：M6 完成

## 目标

把当前只到 World Step 4 的冻结矿场回放升级为按会话实时结算的可玩参考世界：用户控制一名角色提交合法意图，其余 7 名角色在每个 World Step 当下决策，服务端权威推进并写入事件账本，页面持续接收第 5、6、7……步，同时保留独立历史回放和原有冻结验收夹具。

## 范围

允许修改：

- 新增独立的实时矿场 session/service 层、版本化实时会话 API 与专项测试；
- 为一名玩家角色接入最小合法意图集：相邻移动与等待；其余角色继续由核心确定性决策链处理；
- `fixed_scene_v1` 增加实时/回放模式、玩家控制、服务端步状态和明确的运行/暂停/结束反馈；
- Railway 默认 factory 切换为实时矿场 service，同时保留冻结 `create_mine_world_service` 与 R4 factory；
- 更新核心/Game UI/Railway README、系统规范、治理入口、代码索引和实验 current evidence；
- 验证通过后非强制推送 GitHub `main`，并复验现有 Railway 公网服务。

不处理：

- 覆盖、重写或删除 `mcsk-r4-acceptance-v1`、`mcsk-mine-world-v1` 及其历史收据；
- 把浏览器动画、轮询时间或本地地图坐标变成模拟器真值；
- 多人共享世界、账户系统、正式认证、跨进程数据库持久化或 Railway 重启后的会话恢复；
- 自由文本指令、完整对话、交易、战斗、道路开闭、K3 72 人世界或 Godot production；
- 静默修改 `config-v1/v2` 或冻结的 `mcsk-game-read-v1` DTO；若需要新字段，使用独立版本化 live envelope。

## 必读入口

- `AGENTS.md`
- `.cursor/rules/global.md`
- `.cursor/rules/index_governance.md`
- `.cursor/rules/prototype.md`
- `.cursor/rules/auto_index/INDEX.md`
- `.cursor/rules/process_insights/index.md`
- `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md`
- `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-semantic-mining-world.md`
- `docs/systems/scene-node-world-step-movement.md`
- `docs/systems/world-step-movement-kernel-implementation-plan.md`
- `prototype/mcsk_ecosystem/README.md`
- `prototype/mcsk_game_ui/README.md`
- `prototype/mcsk_game_ui/fixed_scene_v1/README.md`

## 当前决定

- 这是新的 live session 路径，不把冻结 replay factory 原地解锁；
- 默认每个浏览器标签页拥有独立的单人会话，玩家角色固定为 `p003`；浏览器只保存版本化 session 引用，不保存权威世界状态；
- 页面打开且处于实时运行状态时，每 2 秒请求结算一个 World Step；请求只触发服务端权威计算，不允许客户端提交结果状态；
- 无玩家输入时自动使用“等待”，世界仍继续推进；移动只能选择服务端 snapshot 声明的相邻场景；
- step 请求必须带 expected world step 与幂等 request ID，重复请求不重复推进，过期/并发请求 fail closed；
- 会话先采用进程内存注册表：同一 Railway 进程内刷新可恢复；容器重启会话丢失是本版明确边界；
- 公网零参 factory 为 `mcsk_ecosystem.live_session:create_live_mine_world_service`：最多 6 个会话、idle TTL 600 秒、按上一步完成时间计算的最小 step 间隔 0.5 秒、每会话最多 180 个 World Steps；满载时回收无在途调用的 LRU 会话，若全部在途则 fail closed；
- create/step 幂等 receipt 以确定性压缩 JSON 保存在进程内；压缩只降低重复快照的内存压力，不构成磁盘持久化或跨进程恢复；
- 实时计算仍保持确定性 journal、reducer、state hash、父事件和 replay 证据；“实时”不等于绕过 World Step 屏障；
- 玩家暂停停止本标签页继续提交 step 请求；服务端没有后台时钟，页面明确显示“本页自动推进已暂停”，不把持有同一 session ID 的另一客户端也会受控说成全局权威暂停；
- live driver 只为 `p003` 注入服务端构造的 `wait` 或相邻 `move` directive，其余 7 人返回 `None`，继续经过普通候选生成与确定性选择；所有人仍通过同一 World Step 快照、prepare、attempt、resolver、settlement 与 fact 屏障；
- intent 只接受 exact `{kind: "wait"}` 或 `{kind: "move", to_scene_id: <movement exit>}`；客户端不得提交 actor、起点、结果、hash 或地图坐标；
- 冻结 API 合同为：`POST /api/live/sessions` 创建、`GET /api/live/sessions/{id}` 恢复、session-scoped `snapshot/events` 只读回放、`POST /api/live/sessions/{id}/steps` 单步结算；旧 `/api/game/*` 与旧 factory 保持不变；
- 幂等命中优先于 expected-step 校验；同 request ID 同 body 返回同一 receipt，同 ID 异 body、过期或并发 expected step 返回 `409`，非法意图返回 `422` 且必须零推进；
- 当前引擎没有整步异常回滚保证：所有可预见错误必须在 `advance(1)` 前校验；live step 可信边界内的内部异常统一返回专用 500 并将 session 标记 faulted，若 journal head 已变化也绝不假装回滚成功或盲目续跑。
- session 到达 World Step 180 或玩家生命周期结束后进入 `ended`；页面提供“新建矿场世界”创建独立 step-zero 会话，不改写已结束账本。

## 影响面

代码：

- 核心：intent 注入边界、live session registry/service、server routes；
- UI：live bootstrap、step loop、玩家行动选择、实时/回放状态机；
- Railway：默认 live factory。

文档：

- 更新 World Step system docs、核心/Game UI/fixed-scene/Railway README 与 AGENTS 当前工作状态。

测试：

- 会话隔离、实时 step、NPC 当下决策、玩家 move/wait、非法目标、expected-step 并发、幂等重试、刷新恢复与只读事实；
- 旧 R4/冻结矿场 fixture 回归、UI live/replay 状态机、桌面/移动真实浏览器与公网连续跨过第 4 步；
- quick/full、E01～E15、索引与链接审计。

索引与进度账本：

- auto_index：涉及；`app.js` 已超过 2,000 行且有稳定 `@section`，阶段收口全量再生；
- 模块规范：涉及 live session/API/运行状态，必须同步 system docs；
- TODO/进度大盘：仓库无独立 TODO，由本 REQ 记录；
- process_insights：涉及实时会话、幂等推进或代码哈希新耦合时新增；
- 资产索引/manifest：核心/UI 源码变更会使实验 code hash 失效，收口时全量重建 E01～E15。

## 里程碑

- [x] M0 需求澄清：确认目标是实时计算，不是延长或循环预录回放
- [x] M1 方案确认：冻结 session、intent、step、幂等、恢复与 UI 状态合同
- [x] M2 核心实现：live session/service/API 与玩家最小意图完成
- [x] M3 UI 实现：实时/回放分离、玩家控制与明确状态完成
- [x] M4 验证完成：专项、quick/full、浏览器与公网跨过第 4 步
- [x] M5 索引与证据同步：auto index、system docs、E01～E15、链接与收据完成
- [x] M6 发布归档：GitHub main、Railway、清理、REQ 归档

## 验收标准

- 新会话从初始矿场状态开始，页面打开时不再下载一段预先结束的四步故事；
- 页面保持运行至少 12 秒后，权威 `as_of_world_step` 必须严格超过 4，且 head sequence/state hash 随已结算步骤变化；
- 玩家选择相邻地点后，服务端在下一个 World Step 校验并结算该意图；非法、非相邻或客户端伪造状态被拒绝且零推进；
- 无玩家输入时自动等待，其余 7 名角色仍各自获得当步决策机会；
- 相同 session/request ID 重试返回同一结果，不产生第二个 World Step；expected step 过期或并发冲突 fail closed；
- 两个 session 的 actor 位置、journal head 和 state hash 互不影响；刷新后使用原 session ID 继续当前进度；
- 本标签页暂停后不再提交 step，继续后从最后验证 head 进入下一步；回放只读已有 journal，不生成新事件，UI 不把该行为夸大为跨客户端全局暂停；
- 旧冻结矿场和 R4 acceptance 的 journal/replay/API 回归继续通过；
- 桌面 `1280×800` 与手机 `390×844` 可操作、无文档级横向溢出、console 无 error；
- 公网 Railway 能连续越过 World Step 4，并明确标注 Python reference、进程内会话和非 Godot 边界。

## 当前进度记录

| 时间 | 阶段 | Codex 动作 | 结果 | 下一步 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-08-03 | Intake | 复现第 4 步停止并核对 fixture/service/UI | 确认是冻结四步回放，不是核心死锁 | 纠正产品运行模式 |
| 2026-08-03 | Planning | Owner 明确用户决策与运行应实时计算，并授权开始下一版本 | 新建 `REQ-20260803-live-mining-world` 与独立分支 | 并行审计 intent、service/server 与 UI 接口 |
| 2026-08-03 | M1 | 冻结单页会话、玩家意图、幂等 step、刷新恢复、只读回放与本地暂停合同 | 旧 fixture/DTO 不变；新 live API 与 UI 编排层可独立实现 | 并行实现 driver、session/API 与 UI |
| 2026-08-03 | M2 | 实现 live driver、独立 session engine、版本化 routes、并发/幂等/faulted last-good 与公网资源边界 | 聚焦 core/live session/server 测试通过；旧 frozen factory 与 `/api/game/*` 保持独立 | 接入 UI 状态机 |
| 2026-08-03 | M3 | 实现每页实时会话、两秒递归调度、等待/相邻移动、本页暂停、只读回放、刷新恢复、忙碌期下一步排队、慢结算可暂停与 ended 新建世界 | JavaScript 语法、Python UI 专项与 198 组确定性 DOM assertions 通过 | 进入 M4 全量与真实环境验证 |
| 2026-08-03 | M4-local | 用真实本地 HTTP 服务和独立浏览器完成桌面/手机交互验收；重建 E01～E15 并运行 status；全量重建代码索引 | 世界从第 4 步持续到第 49 步，玩家依次抵达北坡农田与河湾；暂停、回放、返回实时、刷新恢复均通过；两视口无横向溢出且 console 0 warning/error；实验 15/15、索引 32 files / 0 warning | 精确提交后在 clean tree 重跑 full，再部署公网 |
| 2026-08-03 | M4-gate | 首次 `verify full` 暴露 3 个治理闸门而非业务回归：根 README 的 M-runtime lock 需同步，Pilot05 明确拒绝 dirty worktree | artifact lock 已按新 README 字节重锁；M-runtime 67/67 与 independent 160/160 随即恢复 PASS；不放宽 validator | 将授权改动精确 stage/commit 后重跑 22/22 |
| 2026-08-03 | M4-clean | 将实现与阶段文档精确提交为 `020868b89e5b584a827dca45167f4b4c46103e1e`，在 clean worktree 重跑 full | `verify full` 22/22 PASS，Pilot05 clean-tree 闸门通过 | 部署该已验证源码到 Railway |
| 2026-08-03 | M4-public | Railway CLI 部署 `0e379ecb-7c17-4cfc-969b-e92e63dd3dfa` 成功，并对公网 API、桌面与手机页面做独立验收 | API 从 step 0 推进到 5、6，exact retry 完全幂等，玩家由 `settlement` 到 `field`；桌面跨越 step 4、移动、暂停 54→54、回放返回 head 54、刷新续接到 57；手机忙碌期移动到 `river` 的 step 66、ended step 67 后成功新建 step-zero 世界；两视口无横向溢出，console 0 warning/error | 冻结脱敏收据并重建最终实验 current evidence |
| 2026-08-03 | M5 | 冻结不含 session/run capability 的 live 浏览器收据，执行 quick、E01～E15 rebuild/status 与 full code index | quick 3/3 PASS；E01～E15 rebuild/status 15/15 PASS，33 manifests 统一 code hash `4ac3c1fec80a1fe7cca9be7844165da9644fdb367f2f8665b6dbf830db5ca00e`，index hash `479da19b713019c8c205835b49c7961bba25851873c2299f931db3191e1dafc3`；code index 32 files / 0 warnings | 精确提交证据，在 clean tree 重跑 full 后推送 main |
| 2026-08-03 | M6 | 提交证据闭环 `c998b99c306e7390478e7714400e4da5d1066bc3`，在 clean tree 重跑 full，刷新远端并验证快进关系后推送 GitHub `main`，等待对应 Railway 发布并检查静态入口 | `verify full` 22/22 PASS；`origin/main` 由 `98ae4b9…` 快进到 `c998b99…`；Railway deployment `21a4d93c-c222-4889-8b64-7e6a29e32496` 来源为 `main` / `c998b99…` 且 `SUCCESS`；`/`、`/app.js`、`/styles.css` 均 HTTP 200 | M6 完成，REQ 归档 |

M0～M6 均已完成。浏览器验收 deployment `0e379ecb…` 保留为真实 API、桌面与手机交互证据；`main` deployment `21a4d93c…` 证明同一实现与闭环证据已经从仓库默认分支成功发布。两者职责不同，不相互冒充。

## 收口清单

- [x] 无未归属临时文件
- [x] 无错误或过期文档留在活跃入口
- [x] 所有索引已更新或明确无需更新
- [x] 测试、浏览器与部署证据已记录
- [x] TODO/需求状态已同步或明确不涉及
- [x] 用户可从本卡理解实时/回放、权威/表现和持久化边界
