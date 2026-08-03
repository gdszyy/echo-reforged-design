# REQ-20260803-semantic-mining-world：具象完整矿场世界

状态：Done / Railway Published / Archived
负责人：Codex
最后更新：2026-08-03
归档日期：2026-08-03
当前里程碑：M5 完成

## 目标

把当前三场景、两居民、一物品的抽象验收页升级为一个可回放、可检查的具象矿场世界：展示 5 个地表地点、2 个内部空间、8 名居民与 12 件实体物件，以现实语义讲清移动、公开表达、携带和场景关系，同时保持 Python reference、只读投影和表现状态的证据边界，并更新现有 Railway 公网展示。

## 范围

允许修改：

- 新增独立 config-v3 完整矿场 fixture、只读 service factory 与专项测试；
- `prototype/mcsk_game_ui/fixed_scene_v1/` 当前应用的 HTML、CSS、JavaScript、测试与浏览器收据；
- Railway 启动 factory 与相关部署说明；
- 本 REQ、Game UI/core README、必要的系统文档、治理入口与生成代码索引；
- 验证通过后的 GitHub `main` 推送与现有 Railway 自动部署。

不处理：

- 覆盖或删除 `mcsk-r4-acceptance-v1` 三场景回归夹具；
- 把 K3 72 人、14 天、六路径纸面夹具冒充已运行世界；
- 修改 `mcsk-game-read-v1` 冻结 schema，或从 UI 猜测资源、职业、关系、动机和私有信息；
- 把地图坐标、人物动画、镜头、中文别名或故事句写回模拟器真值；
- 宣称 Godot production、连续 2D 物理、完整交易、道路开闭或 K3 宏观危机已实现。

## 必读入口

- `AGENTS.md`
- `.cursor/rules/global.md`
- `.cursor/rules/index_governance.md`
- `.cursor/rules/prototype.md`
- `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md`
- `docs/systems/scene-node-world-step-movement.md`
- `docs/systems/world-step-movement-kernel-implementation-plan.md`
- `prototype/mcsk_game_ui/README.md`
- `prototype/mcsk_game_ui/fixed_scene_v1/README.md`
- `docs/theory/mcsk/k3-mining-town-slice.md`

## 当前决定

- 第一版以 `default_world_step_config()` 的 CURRENT executable reference 为内容底盘：Stone Hollow、North Field、Slate Mine、River Bend、South Outpost、cedar house interior、worked mine chamber，8 名居民、12 件实体物品；
- 现有 R4 三场景夹具继续作为冻结 API/回放回归证据；新增独立 `mcsk-mine-world-v1` fixture 和 service factory；
- 页面默认使用“世界视图”，具象地图、建筑、道路、人物与物件优先；“判断视图”解释公开事实与因果，“开发者视图”继续默认关闭；
- 人名、地貌、建筑外观、地图位置和动态角色称谓属于 `world_presentation`，只能绑定稳定 ID，不建立职业、产权、许可或动机真值；
- `mcsk-game-read-v1` 当前足以承载任意数量的 scene/actor/object/expression；食物、矿石、伤势、关系和完整资源账后续需要版本化 read model，本需求不在 v1 中塞入额外字段；
- 公网运行保持 `allow_advance=False`，只回放确定性冻结结果。

## 影响面

代码：

- 核心新增矿场 fixture/service factory，不改 legacy config-v1/v2 和现有 acceptance fixture；
- UI 从固定三列线性舞台改成数据驱动地区地图、嵌套空间、实体检查器和故事合帧播放；
- Railway 切换为新矿场 factory。

文档：

- 更新 Game UI/fixed-scene/Railway README、AGENTS 当前工作状态与必要系统边界。

测试：

- 新矿场 fixture 的 7 scene / 8 actor / 12 object、确定性 replay、snapshot/events 与 read-only 门禁；
- UI 任意拓扑、地点选择、人物/物件、语义故事、判断/开发者视图、桌面和移动布局；
- quick/full、E01～E15、真实浏览器与公网部署验收。

索引与进度账本：

- auto_index：涉及；`app.js` 已超过 2,000 行且已有稳定 `@section`，核心新文件/修改文件完成后由仓库脚本全量重建；
- 模块规范：涉及 Game UI、prototype 与系统说明；
- TODO/进度大盘：仓库无独立 TODO，由本 REQ 记录；
- process_insights：若发现新耦合则补充；
- 资产索引/manifest：UI 源码与浏览器收据会影响实验 code hash，阶段收口重建 E01～E15。

## 里程碑

- [x] M0 需求澄清：确认不换皮，先做可运行的 7 场景、8 人、12 物完整矿场
- [x] M1 方案确认：独立 fixture/service、数据驱动地图、三层视图、保留 R4 回归夹具
- [x] M2 实现完成：核心 fixture、UI、Railway 包装和专项测试完成
- [x] M3 本地验证：专项、quick/full、桌面/移动真实浏览器通过
- [x] M4 索引与证据同步：auto index、模块文档、E01～E15 和收据同步
- [x] M5 发布收口：GitHub main、Railway Active、公网页面复验、REQ 归档

## 验收标准

- 公网页面不再以 A/R1/B、Origin/Route midpoint/Destination 为主世界；
- 首屏能辨认石坳镇、北坡农田、板岩矿场、河湾、南方商站，以及雪松屋和已采掘矿室两个内部空间；
- 8 名居民与 12 件物品全部可从地图或检查器访问，角色只出现在权威 `current_scene_id`；
- 道路由权威 scene exits 绘制，内部空间通过 portal 关系嵌套，不使用一条硬编码横线冒充拓扑；
- 角色卡使用现实语言说明地点、公开行动、携带物、身体压力和移动进度，不虚构职业或私人动机；
- 玩家事件按 World Step/故事节点合帧，原始逐事件历史保留在默认关闭的开发者视图；
- 地图坐标、镜头、播放速度和动画不改变 state hash；页面不调用 mutation endpoint；
- 桌面 `1280×800` 与移动 `390×844` 无文档级横向溢出，地图、人物、检查器与播放控制可操作；
- 现有三场景 acceptance 回归继续通过；新矿场 fixture、quick/full、E01～E15 与公网 smoke 通过。

## 当前进度记录

| 时间 | 阶段 | Codex 动作 | 结果 | 下一步 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-08-03 | Intake | 区分三场景验收、7 场景可执行矿场、K3 72 人纸面夹具 | 确认不能直接拼接或换皮 | 建立独立 REQ/分支 |
| 2026-08-03 | Planning | 冻结 7 场景/8 人/12 物件第一版与三层视图 | M0/M1 完成 | 并行实现核心 fixture 与 UI |
| 2026-08-03 | Implementing | 创建 `codex/REQ-20260803-semantic-mining-world` 分支和本卡 | 独立工作流已建立 | 实现 M2 |
| 2026-08-03 | Implementing | 新增 `mcsk-mine-world-v1`、零参数只读 service 与专项回归 | 7 scene / 8 actor / 12 object；World Step 4；head sequence 306；核心相关 43 项通过 | 收口地图、检查器与三层视图 |
| 2026-08-03 | Implementing | 完成具象拓扑地图、实体检查器、三层视图、World Step 故事合帧与播放并发修复 | DOM 131 组、UI 5/5、矿场专项 4/4、独立兼容性审计 76/76 通过 | 执行仓库级验证 |
| 2026-08-03 | Verifying | 桌面 `1280×800` 与移动 `390×844` 真实浏览器验收 | 7 场景、8 角色、12 唯一物件、7 条无向出口边；无横向溢出或 console warning/error | 刷新实验与索引 |
| 2026-08-03 | Verifying | 全量重建 E01～E15、实验状态与索引，并执行 `verify quick` | 15/15、33 manifests、统一 code hash `da9432c1571f6cb79b124c7b85daf8938b6460a16235e7bae4877b1bb11a36d8`；quick 3/3 PASS（282+22+5 tests） | 提交后在干净工作区执行 `verify full` |
| 2026-08-03 | Verifying | 在提交 `aeb4620` 的干净工作区执行 `verify full` | 首轮 21/22：前置 M-runtime 步骤生成 `__pycache__`，独立封装闸门按设计拒绝；删除该可再生缓存并向所有子进程传递 `PYTHONDONTWRITEBYTECODE=1` 后，同一代码 22/22 PASS，独立检查 160/160 | 推送 GitHub main 并等待 Railway |
| 2026-08-03 | Publishing | 推送实现与验证证据到 GitHub `main`，等待现有 Railway GitHub 自动部署 | 公网页面切换为 `mcsk-mine-world-v1`，显示 7 场景、8 角色、12 物件，head sequence 306 / World Step 4 | 执行真实公网交互复验 |
| 2026-08-03 | Verifying | 在公网页面实际点击人物、切换三层视图并检查桌面/手机布局 | 首次验收发现相邻人物气泡覆盖罗克按钮中心；命中目标为 `p005` 气泡而非 `p004`，因此未收口 | 修复气泡输入命中并补回归测试 |
| 2026-08-03 | Verifying | 为 `.actor-bubble` 增加 `pointer-events: none`，补精确 CSS 回归，并按最终代码哈希刷新 E01～E15 | UI 6/6、DOM 131 组、实验 15/15、33 manifests 零漂移；最终代码哈希 `d2c16b961a6342ad44145479041587d7e726311d262da5a532cc503fc018ed11` | 在干净提交上执行最终 full verification |
| 2026-08-03 | Closing | 在提交 `d432f1f` 上执行最终 `verify full`，推送 GitHub `main` 并重新验收 Railway | 22/22 PASS，独立检查 160/160；桌面 `1280×800` 与手机 `390×844` 均为 7/8/12、7 条去重道路、无横向溢出；罗克实际点击成功，三层视图可切换，console 日志 0 | 归档完成，无剩余发布工作 |

## 收口清单

- [x] 无未归属临时文件
- [x] 无错误或过期文档留在活跃入口
- [x] 所有索引已更新或明确无需更新
- [x] 测试、浏览器与部署证据已记录
- [x] TODO/需求状态已同步或明确不涉及
- [x] 用户可从本卡理解当前阶段、证据边界、剩余工作和发布状态
