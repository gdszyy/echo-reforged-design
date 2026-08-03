# MCSK Fixed Scene V1

`fixed_scene_v1` 是 `mcsk-game-read-v1` 的独立、只读小世界剧场。玩家首屏以三个地点、
道路、人物、携带物、公开表达和故事旁白理解已发生的世界变化；原始场景卡、事件与 hash
默认收进折叠的开发者视图。它使用 vanilla HTML/CSS/JavaScript，不依赖构建链，也不
复用或修改 `archive/observer_v1`。

## 证据边界

- 模拟器 journal/reducer 与游戏只读投影是人物位置、时间、行动结果、表达和物品归属的唯一真值。
- 页面只能用 snapshot 初始化，再按 sequence 读取 settled events。
- 场景切换、URL hash、播放暂停、播放速度、镜头和动画都只是本地表现状态。
- 页面不调用 `/api/control`、旧 observer API 或逐事件详情接口。
- 这是 Python 参考模拟器的验收 UI，不是 Godot production。

## 玩家视图与开发者视图

- 玩家视图同时摆放 Origin、Route midpoint 与 Destination，不再要求先理解 tab 或事件表；
- 人物只出现在投影声明的 `current_scene_id`，携带物只跟随服务端 holder/location；
- 移动条、气泡、故事句、镜头和底部时间轴均是表现层，不参与结算；
- 故事句只改写当前公开 event kind、actor、scene、expression 和 reason，不补写私有动机；
- 手机断点使用纵向地图与固定底部播放卡，开发者视图仍默认关闭。

## 文件

```text
fixed_scene_v1/
├─ README.md
├─ browser_receipts/
│  ├─ R4.json
│  └─ GAME_STAGE_20260803.json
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

页面直接读取 JSON，不接受旧 observer 的 `{view, data}` wrapper：

```text
GET /api/game/snapshot?step=0
GET /api/game/events?after_sequence=<cursor>&limit=<limit>
```

固定验收回放从 step 0 开始。URL hash 只保存本地镜头选择，不改变 snapshot step 或权威
投影。snapshot 的 `head_sequence` 是初始 cursor；events 允许可见 sequence
有间隔，但必须严格递增。`next_sequence` 表示该页已扫描到的最高 raw journal sequence，
因此可以晚于最后一条可见事件；空的最终页也可以把 cursor 推进到 head。整页的 schema、
run、before/after 和 cursor 全部校验成功后，客户端才提交该页并推进到
`next_sequence`。校验失败时页面停在最后一个已验证帧，不尝试
从动画、event kind、holder、location 或 space 推导替代状态。

本地运行时，应使用核心项目提供的专用 config-v3 / `world_step_v1` 验收 fixture factory，
并显式注入本目录：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.service:create_game_acceptance_service --static-dir prototype/mcsk_game_ui/fixed_scene_v1/static
```

`create_game_acceptance_service` 必须保持为核心集成线程冻结的零参数 config-v3 fixture
factory；不得用 legacy 默认 service 或 E15 observer demo 冒充游戏 fixture。

## 专项验证

从仓库根目录执行：

```text
node --check prototype/mcsk_game_ui/fixed_scene_v1/static/app.js
python -B -m unittest discover -s prototype/mcsk_game_ui/fixed_scene_v1/tests -p "test_*.py" -v
```

DOM harness 使用测试专用的冻结 contract payload，覆盖三地点世界舞台、故事卡、默认折叠
开发者视图、慢速移动、对话暂停、逐节点到达、
公开表达、物品拾取、分页等价、重播/速度等价、暂停后继续的单播放链与负向
fail-closed，当前共 72 组断言。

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

可复现的容器入口位于 [Railway deployment packaging](../railway/README.md)。它只部署冻结
acceptance fixture 与本页面，使用 Railway 注入的 `PORT`，并保持 `allow_advance=False`。
公网部署仍是 Python reference 展示，不是 Godot production，也不提供应用层身份认证或
多租户安全边界。

当前只读公网演示：<https://echo-reforged-design-production.up.railway.app/>。2026-08-03
公网验收从 step 0 播放到 `sequence 156 / World Step 7`，run 为
`mcsk-r4-acceptance-v1`，console error 为 0；完整发布记录见
[REQ-20260803-github-railway-publish](../work_items/archive/REQ-20260803-github-railway-publish.md)。
