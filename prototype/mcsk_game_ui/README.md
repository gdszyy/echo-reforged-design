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

`observer_v1` 是冻结的研究/证据观察器，不是当前游戏界面的设计承诺，也不会被改写成新游戏壳。`fixed_scene_v1` 是独立活动应用：它用具象的矿区微缩地图同时呈现地点、真实出口拓扑、人物、物件、公开表达和人类可读故事，只消费 `mcsk-game-read-v1`，不复用 archive 页面，不调用旧 observer 或控制 API。地图坐标、地貌、中文别名和动画属于表现清单；原始事件与 hash 默认隐藏在开发者视图。

## 当前集成方式

历史观察器仍可由核心 HTTP 服务同源托管：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.service:create_civilization_demo_service --static-dir prototype/mcsk_game_ui/archive/observer_v1/static
```

当前公网矿场 UI 使用独立的 config-v3 完整矿区 fixture factory：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.service:create_mine_world_service --static-dir prototype/mcsk_game_ui/fixed_scene_v1/static
```

旧 `create_game_acceptance_service` 仍冻结保留，用于两居民、三场景、一物品的 R4 API 与
回放回归；它不再是公网默认世界，也没有被新 fixture 覆盖。

页面以 `GET /api/game/snapshot?step=0` 初始化，再按 raw journal cursor 轮询
`GET /api/game/events`；镜头、tab、动画、暂停和速度只属于表现层。核心 reducer/journal
仍是人物位置、物品关系、表达与时间的唯一真值。浏览器验收及边界见
[fixed_scene_v1 README](fixed_scene_v1/README.md) 与
[semantic mine-world receipt](fixed_scene_v1/browser_receipts/SEMANTIC_MINE_WORLD_20260803.json)；
旧三场景回归证据仍保留在 [R4 receipt](fixed_scene_v1/browser_receipts/R4.json)。当前公网发布与
收口结论见 [semantic mining-world archived REQ](work_items/archive/REQ-20260803-semantic-mining-world.md)。

这两个页面都由同源静态适配器托管，因此未引入双端口、CORS 或 CSP 例外。当前连接只证明
Python 参考实现的固定切片；Godot production、部署反向代理和正式游戏 shell 仍未实现。

## 验证

```text
node --check prototype/mcsk_game_ui/fixed_scene_v1/static/app.js
python -B -m unittest discover -s prototype/mcsk_game_ui/fixed_scene_v1/tests -p "test_*.py" -v
python -B prototype/mcsk_ecosystem/run.py verify quick
```

## 规则入口

- [场景节点、世界步与移动进度规范](../../docs/systems/scene-node-world-step-movement.md)
- [核心模拟器说明](../mcsk_ecosystem/README.md)
