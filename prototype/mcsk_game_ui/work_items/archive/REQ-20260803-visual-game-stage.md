# REQ-20260803-visual-game-stage：抽象 2D 微型世界游戏界面

状态：Done / Published / Archived
负责人：Codex
最后更新：2026-08-03
当前里程碑：M5 / Complete

## 目标

把当前固定场景验收页改造成普通用户一眼能理解的抽象 2D 微型世界：以场景舞台、人物、道路、移动、对话、物品交接和故事旁白为主要表达，同时保留只读事实边界与可折叠开发者视图，并更新现有 Railway 公网页面。

## 范围

允许修改：

- `prototype/mcsk_game_ui/fixed_scene_v1/static/` 的 HTML、CSS、JavaScript；
- fixed-scene 专项 DOM harness、Python 测试与浏览器收据；
- 本 REQ、Game UI/fixed-scene README、`AGENTS.md` 与 `.cursor/rules/prototype.md`；
- 经验证后的 GitHub `main` 快进推送与现有 Railway 自动部署。

不处理：

- 修改模拟器、journal/reducer、`mcsk-game-read-v1` schema 或 fixture；
- 把表现层动画、人物坐标或镜头状态写回为权威世界状态；
- 将 Python reference 表述为 Godot production；
- 新增写 API、账号系统、生产数据或多租户能力。

## 必读入口

- `AGENTS.md`
- `.cursor/rules/global.md`
- `.cursor/rules/index_governance.md`
- `.cursor/rules/prototype.md`
- `prototype/mcsk_game_ui/README.md`
- `prototype/mcsk_game_ui/fixed_scene_v1/README.md`
- `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md`

## 影响面

代码：重构固定场景的表现结构与视觉语义，不改变数据加载、验证和事件回放契约。

文档：更新当前界面定位、玩家视图与开发者视图边界。

测试：保留现有只读/确定性断言，新增游戏舞台、故事字幕、调试折叠与响应式结构断言；执行专项测试、`verify quick` 与公网浏览器验收。

索引与进度账本：

- auto_index：预计不涉及；`app.js` 当前低于 2,000 行，若跨越阈值则先增加稳定 `@section` 导航并运行索引生成器；
- 模块规范：涉及 Game UI/fixed-scene README 与 prototype 当前入口；
- process_insights：仅在发现可复用隐性耦合时更新；
- experiment manifest：UI 源码属于 code-hash inventory，若哈希变化则按仓库规则重建并核对 E01～E15。

## 里程碑

- [x] M0 需求确认：Owner 接受“抽象 2D 微型世界”方向
- [x] M1 方案确定：中央舞台、人物移动、对话/物品、底部时间轴、折叠调试视图
- [x] M2 实现完成：HTML/CSS/JS 与测试更新
- [x] M3 本地验证：专项测试、quick、桌面/移动浏览器通过
- [x] M4 证据同步：code hash/实验与 README 已更新（公网浏览器收据在发布后补齐）
- [x] M5 发布收口：推送 GitHub main、Railway Active、公网页面复验、REQ 归档

## 验收标准

- 首屏主要面积是可视化世界舞台，不是数据卡片或事件列表；
- 玩家能直接辨认三个地点、两名人物、道路、移动方向、携带物品与公开表达；
- 每个回放阶段都有一句人类可读故事旁白，底部可播放、暂停、重播、调速与查看进度；
- 技术 schema/hash/raw event 信息默认隐藏在可折叠开发者视图；
- 桌面与 `390×844` 移动视口无文档级横向溢出，键盘和触控可操作；
- 页面继续只读并播放到 sequence 156 / World Step 7，console error 为 0；
- GitHub main、Railway Active deployment 与公网 URL 对应最终提交。

## 当前进度记录

| 时间 | 阶段 | Codex 动作 | 结果 | 下一步 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-08-03 | Intake | 接受游戏化方向并读取仓库/UI/发布治理 | 复用现有同源 API 与 Railway，不改模拟器真值 | 审计现有 DOM/渲染器并实现视觉舞台 |
| 2026-08-03 | Implementation | 将技术页重构为三地点纸上剧场，增加人物/物件 token、公开表达气泡、故事卡、时间轴和手机底部控制；技术页折叠保留 | 只读数据加载、schema 校验与 controller 未变；app.js 已有稳定 `@section` 且现为 2,000+ 行 | 执行 quick、索引与实验刷新 |
| 2026-08-03 | Local browser | 真实 Chrome 检查桌面与手机断点并播放至 sequence 156 / World Step 7 | 地点顺序 A → R1 → B；最终两名人物分别在 R1/B；无横向溢出，console warning/error 0 | 固化证据并发布 |
| 2026-08-03 | Verification | 执行专项测试、`verify quick`、全量代码索引生成、`experiments --all` 与独立 `experiments status` | DOM harness 72 组；quick 的 278+22+5 tests 全绿；代码索引 29 indexed/31 skipped/0 warnings；E01～E15 全部 PASS；新 code hash `5548cd2acfcccb44e59c60f80111bf1a9a18d87d7c3a44bab2938e8167bb39c1` | 提交并等待 Railway Active |
| 2026-08-03 | Publication | 快进推送 content commit `c695a7e83d3ea022b0cc6a32e8ae1cb7fef62fed` 到 GitHub main，核对 Railway service 与公网页面 | Railway deployment `4b790447-9436-47a3-889c-ef313c72ce2e` 为 Active；桌面/手机公网回放至 sequence 156 / World Step 7，console warning/error 0 | 写入浏览器收据并封口 |
| 2026-08-03 | Evidence closure | 新增 `GAME_STAGE_20260803.json` 后再次运行 `experiments --all` 与 `experiments status` | E01～E15 全部 PASS；最终 code hash `109652e7151b036cde26cd7da630231d6d7eab67b4cd52ff722cbc3ec203d73f` | 归档并推送最终证据提交 |

## 收口清单

- [x] 无未归属临时文件
- [x] 无错误或过期活跃入口
- [x] auto index、模块文档与实验刷新已完成或明确不涉及
- [x] 专项、quick 与公网浏览器证据已记录
- [x] GitHub/Railway 外部状态已核对
- [x] REQ 已归档；最终证据提交在本卡归档后推送
