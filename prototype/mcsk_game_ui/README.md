# MCSK Game UI

这是社会模拟器的独立游戏表现层项目。它与 `prototype/mcsk_ecosystem/` 核心模拟器分开维护：

- 核心项目负责世界状态、角色决策、事件、结算、只读查询和控制 API；
- 本项目负责场景画面、人物表现、对话与操作界面、观察工具以及 UI 验收材料；
- UI 动画、镜头和临时显示状态不得反向成为模拟器真值；
- 跨项目集成必须通过明确 API、事件或启动参数，不得把页面源码重新放回核心包。

## 项目结构

```text
prototype/mcsk_game_ui/
├─ README.md
├─ fixed_scene_v1/        # 当前 mcsk-game-read-v1 具象矿场 UI
│  ├─ browser_receipts/   # 桌面/移动真实浏览器收据
│  ├─ static/
│  └─ tests/
├─ archive/
│  └─ observer_v1/       # 迁移自核心项目的现有社会观察器归档
└─ work_items/
   ├─ active/            # 正在推进的需求卡
   └─ archive/           # 已收口需求卡
```

`observer_v1` 是冻结的研究/证据观察器，不是当前游戏界面的设计承诺，也不会被改写成新游戏壳。`fixed_scene_v1` 是独立活动应用：它用具象的矿区微缩地图同时呈现地点、真实出口拓扑、人物、物件、公开表达和人类可读故事；实时模式只向独立 live session 提交玩家意图，历史模式只消费 `mcsk-game-read-v1`，不复用 archive 页面，不调用旧 observer 或控制 API。地图坐标、地貌、中文别名和动画属于表现清单；原始事件与 hash 默认隐藏在开发者视图。

## 当前集成方式

历史观察器仍可由核心 HTTP 服务同源托管：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.service:create_civilization_demo_service --static-dir prototype/mcsk_game_ui/archive/observer_v1/static
```

当前仓库的矿场 UI 默认使用按请求实时计算的 session factory：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.live_session:create_live_mine_world_service --static-dir prototype/mcsk_game_ui/fixed_scene_v1/static
```

旧 `mcsk_ecosystem.service:create_mine_world_service` 仍冻结保留 7/8/12 四步矿场，
`create_game_acceptance_service` 仍冻结保留两居民、三场景、一物品的 R4 API 与回放回归；
两者都没有被 live path 解锁或覆盖。

页面通过 `POST /api/live/sessions` 创建会话，以 session GET 恢复、snapshot/events 只读
回放，并仅向 `POST /api/live/sessions/{id}/steps` 提交 exact `wait` 或相邻 `move`。服务端
在请求时计算一个新 World Step；镜头、tab、动画和回放速度只属于表现层。“暂停”只停止
本标签页自动提交，刷新仅在同一服务进程且 session 未过期/回收时恢复。核心 reducer/journal
仍是人物位置、物品关系、表达与时间的唯一真值；ended 页面可新建独立世界。当前 live
边界与发布记录见 [fixed_scene_v1 README](fixed_scene_v1/README.md) 和
[archived live REQ](work_items/archive/REQ-20260803-live-mining-world.md)。分支提交 `020868b…` 已由
Railway deployment `0e379ecb-7c17-4cfc-969b-e92e63dd3dfa` 在公网完成 API、桌面与手机验收，
证据冻结在 [live mining-world receipt](fixed_scene_v1/browser_receipts/LIVE_MINING_WORLD_20260803.json)。
上一 frozen mine 公网证据见
[semantic mine-world receipt](fixed_scene_v1/browser_receipts/SEMANTIC_MINE_WORLD_20260803.json)；
旧三场景回归证据仍保留在 [R4 receipt](fixed_scene_v1/browser_receipts/R4.json)。收据加入后的
E01～E15 rebuild/status 已 15/15 PASS；证据提交 `c998b99…` 在 clean tree 通过 full 22/22，
已进入 GitHub `main`，并由 Railway deployment `21a4d93c-c222-4889-8b64-7e6a29e32496`
成功发布。M6 已完成，REQ 已归档。

这些页面都由同源静态适配器托管，因此未引入双端口、CORS 或 CSP 例外。公网零参 factory
限制为 6 sessions、idle 600 秒、按上一步完成时间计算的最小 step 间隔 0.5 秒、每 session
180 World Steps；容量满时回收无在途调用的 LRU session，幂等 receipts 使用确定性压缩
JSON。当前连接仍只证明 Python 参考实现；Godot production、正式认证、跨进程持久化和
正式游戏 shell 仍未实现。

## 验证

```text
node --check prototype/mcsk_game_ui/fixed_scene_v1/static/app.js
python -B -m unittest discover -s prototype/mcsk_game_ui/fixed_scene_v1/tests -p "test_*.py" -v
python -B prototype/mcsk_ecosystem/run.py verify quick
```

## 规则入口

- [场景节点、世界步与移动进度规范](../../docs/systems/scene-node-world-step-movement.md)
- [核心模拟器说明](../mcsk_ecosystem/README.md)
