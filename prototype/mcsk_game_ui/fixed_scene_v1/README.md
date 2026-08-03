# MCSK Fixed Scene V1

`fixed_scene_v1` 是 `mcsk-game-read-v1` 的独立矿场世界应用。当前代码默认创建按请求实时
计算的单人会话；每个会话仍使用 5 个地表地点、2 个内部空间、8 名居民与 12 件原始物件。玩家首屏
以俯视微缩地图、真实出口拓扑、人物、容器内外物件、公开表达和按 World Step 合帧的故事
理解已发生的变化；原始场景卡、逐事件记录与 hash 默认收进开发者视图。应用使用 vanilla
HTML/CSS/JavaScript，不依赖构建链，也不复用或修改 `archive/observer_v1`。

## 证据边界

- 模拟器 journal/reducer 与游戏只读投影是人物位置、时间、行动结果、表达和物品归属的唯一真值。
- 页面只提交 exact `wait` 或相邻 `move` 意图；角色、起点、结算结果、journal 和 hash 都由服务端决定。
- 页面用 live session envelope 初始化，并按 sequence 读取 settled events；历史回放只使用 session-scoped GET。
- 场景切换、URL hash、回放速度、镜头和动画都只是本地表现状态；“暂停”只停止本标签页继续 POST step，不是跨客户端服务端锁。
- 中文人名、地点别名、地貌、图标和地图坐标来自 `world_presentation`，不会写回世界状态；
  `current_scene_id`、出口、行动、持有、容器、开合与移动进度仍只认服务端投影。
- 页面不调用 `/api/control`、旧 observer API 或逐事件详情接口；唯一 mutation route 是当前 live session 的单步 POST。
- 这是 Python 参考模拟器的验收 UI，不是 Godot production。

## 三层视图

- 世界视图：以石坳镇、北坡农田、板岩矿场、河湾、南方商站、雪松屋内和已采掘矿室构成
  可点击地图；道路完全由 `scene.exits` 生成，人物只出现在权威 `current_scene_id`。
- 判断视图：核对存活人口、唯一位置、出口数、门道数、物件状态与移动状态；明确提示 v1
  尚不能判断食物、矿石库存、职业、私人关系或动机。
- 开发者视图：保留原始 ID、事件、场景、hash 与分页状态，默认关闭。
- 实体检查器：8 名居民和 12 件物品都能下钻；袋/箱中的物件显示为“内含”，不会伪装成
  地面散物。展示称谓不等于永久职业。
- 故事按 World Step 合帧，但每句话仍来自公开 actor、scene、expression、reason 和实体变更；
  同一步发生的移动与警铃只并列叙述，不把 journal 顺序冒充因果。
- 手机断点保留同一张地图并使用流式底部检查器，不把 7 个地点堆成纵向卡片长页。

## 文件

```text
fixed_scene_v1/
├─ README.md
├─ browser_receipts/
│  ├─ R4.json
│  ├─ GAME_STAGE_20260803.json
│  ├─ SEMANTIC_MINE_WORLD_20260803.json
│  └─ LIVE_MINING_WORLD_20260803.json
├─ static/
│  ├─ index.html
│  ├─ app.js
│  └─ styles.css
└─ tests/
   ├─ fixed_scene_dom_harness.mjs
   └─ test_fixed_scene_ui.py
```

静态服务当前只允许根目录中的 `index.html`、`app.js` 和 `styles.css`。因此页面不使用
inline script/style、CDN、子资源目录、静态 URL query 或 SPA history fallback。

## API

页面直接读取 JSON，不接受旧 observer 的 `{view, data}` wrapper。实时路径为：

```text
POST /api/live/sessions
GET  /api/live/sessions/{session_id}
GET  /api/live/sessions/{session_id}/snapshot?step=0
GET  /api/live/sessions/{session_id}/events?after_sequence=<cursor>&limit=<limit>
POST /api/live/sessions/{session_id}/steps
```

浏览器只在本标签页 `sessionStorage` 保存版本化 session 引用；同一服务进程中刷新可恢复，
进程重启、idle 过期或 LRU 回收后会创建新会话，浏览器状态不会被当作权威恢复数据。
没有玩家输入时下一步提交 `wait`；UI 以两秒为正常调度周期，服务端仍会独立校验 expected
step、幂等 request ID 和 0.5 秒最小接受间隔。

实时历史回放从 step 0 开始。URL hash 只保存本地场景选择，不改变 snapshot step 或权威
投影。snapshot 的 `head_sequence` 是初始 cursor；events 允许可见 sequence
有间隔，但必须严格递增。`next_sequence` 表示该页已扫描到的最高 raw journal sequence，
因此可以晚于最后一条可见事件；空的最终页也可以把 cursor 推进到 head。整页的 schema、
run、before/after 和 cursor 全部校验成功后，客户端才提交该页并推进到
`next_sequence`。校验失败时页面停在最后一个已验证帧，不尝试
从动画、event kind、holder、location 或 space 推导替代状态。

本地运行当前矿场世界时，应使用独立的 live session factory，并
显式注入本目录：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.live_session:create_live_mine_world_service --static-dir prototype/mcsk_game_ui/fixed_scene_v1/static
```

`mcsk_ecosystem.service:create_mine_world_service` 仍保持冻结的 7/8/12、四步矿场 read factory；
`mcsk_ecosystem.service:create_game_acceptance_service` 仍保持冻结的两居民、三场景、一物品 R4 回归 factory。
两者继续由自动化测试覆盖，没有被 live 路径覆盖或删除。不得用 legacy 默认 service、
E15 observer demo 或未实现的 K3 72 人纸面夹具冒充当前游戏世界。

## 专项验证

从仓库根目录执行：

```text
node --check prototype/mcsk_game_ui/fixed_scene_v1/static/app.js
python -B -m unittest discover -s prototype/mcsk_game_ui/fixed_scene_v1/tests -p "test_*.py" -v
```

DOM harness 同时覆盖旧三场景 payload 与 7 scene / 8 actor / 12 object 矿场 payload：
真实出口 SVG、全实体检查器、容器内物、三层视图、World Step 故事合帧、默认石坳镇、
200-event 分页、重播/速度等价、暂停后继续的单播放链、气泡点击命中与负向 fail-closed，
最终共 198 组断言，Python UI 测试 6/6。结算进行中仍可把行动明确排给下一步，修订号保证
它不会被当前 in-flight 请求覆盖；慢结算期间也可暂停，当前请求完成校验后不再提交下一步。
该聚焦证据已通过；clean-tree `verify full` 为 22/22 PASS，真实浏览器与 Railway live
部署的 M4 验收也已完成。

实时控制器会在本页运行时递归提交单步请求；暂停后不再提交，继续前重新核对最后验证
head。达到服务端 180 World Steps 上限或玩家生命周期结束时，页面显示 `ended` 并提供
“新建矿场世界”，创建独立 step-zero 会话而不重写旧 journal。

2026-08-03 已用真实 `create_mine_world_service` 完成本地浏览器验收：桌面
`1280×800` 与移动 `390×844` 都渲染 7 个场景、8 名居民、12 件唯一物件和 7 条去重
出口边；世界/判断/开发者视图、角色下钻、从 step 0 重播、暂停、继续到 World Step 4
均通过，控制台 warning/error 为 0，两个视口都没有文档级横向溢出。完整证据见
[semantic mine-world browser receipt](browser_receipts/SEMANTIC_MINE_WORLD_20260803.json)。

2026-08-03 已用 `create_live_mine_world_service` 完成本地与 Railway 公网验收。本地世界运行至
step 49；公网 API 从 step 0 推进到 5、6，重复请求返回完全相同的 receipt，玩家由
`settlement` 合法移动到 `field`。公网桌面 `1280×800` 在忙碌期排队移动，暂停于 step 54
保持稳定，只读回放返回同一 head，刷新续接到 step 57；手机 `390×844` 在 `applying`
阶段排队移动到 `river` 的 step 66，玩家生命周期结束于 step 67 后成功创建 step-zero 新世界。
两端均保留 7 场景、8 角色、12 件唯一物件，无文档级横向溢出，console warning/error 为
0。浏览器验收 deployment 为 `0e379ecb-7c17-4cfc-969b-e92e63dd3dfa`，来源提交为
`020868b89e5b584a827dca45167f4b4c46103e1e`；完整脱敏证据见
[live mining-world browser receipt](browser_receipts/LIVE_MINING_WORLD_20260803.json)。
证据闭环提交 `c998b99c306e7390478e7714400e4da5d1066bc3` 随后在 clean tree 通过
`verify full` 22/22，快进进入 GitHub `main`，并由 Railway deployment
`21a4d93c-c222-4889-8b64-7e6a29e32496` 成功发布；REQ 已归档。

2026-08-02 已用真实 `create_game_acceptance_service` 执行浏览器 smoke：桌面
`1280×800` 与移动 `390×844` 均从 step 0 播放到 sequence 156 / World Step 7；暂停、
继续、从 snapshot 重播、4× 速度、三个场景 tab、逐节点到达、R1 公开表达与物品转移均
可见；两种视口都无文档级横向溢出或 console warning/error。完整只读收据见
[R4 browser receipt](browser_receipts/R4.json)。

2026-08-03 的抽象小世界改版已在现有 Railway 公网服务完成桌面与 `390×844` 手机验收：
三个地点按 Origin → Route midpoint → Destination 排列，故事回放至 World Step 7，底部
播放卡在手机视口可见，开发者视图默认关闭，且两种视口均无横向溢出或 console
warning/error。完整证据见
[visual game-stage browser receipt](browser_receipts/GAME_STAGE_20260803.json)。

## Railway 发布包装

可复现的容器入口位于 [Railway deployment packaging](../railway/README.md)。当前仓库包装默认
使用 `mcsk_ecosystem.live_session:create_live_mine_world_service` 与本页面；旧 frozen mine
和 acceptance factories 继续留在回归面，且旧 `/api/game/*`/`/api/control` 合同不变。
公网 factory 限制为 6 个 session、idle 600 秒、step 最小间隔 0.5 秒、每 session 180
World Steps；满载时回收无在途调用的 LRU session，幂等 receipts 使用确定性压缩 JSON。
公网部署仍是 Python reference 展示，不是 Godot production，也不提供应用层身份认证或
多租户安全边界。

当前公网 live 地址：<https://echo-reforged-design-production.up.railway.app/>。上一已验证的只读
frozen 基线仍保留为历史证据：2026-08-03
历史验收确认 run 为 `mcsk-mine-world-v1`，可回放至 `sequence 306 / World Step 4`；桌面
`1280×800` 与手机 `390×844` 均显示 7 场景、8 角色、12 物件和 7 条去重道路，无文档级
横向溢出。罗克人物按钮已用真实点击打开检查器，世界/判断/开发者视图均可切换，console
日志为 0。实现提交为 `d432f1f`；完整收口记录见
[REQ-20260803-semantic-mining-world](../work_items/archive/REQ-20260803-semantic-mining-world.md)。
该历史收据只证明 frozen baseline；当前 live factory 使用上面的独立 live receipt。
