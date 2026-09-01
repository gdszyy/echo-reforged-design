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
├─ fixed_scene_v2/        # parent v13 / M8-v2 本地八人 mcsk-game-read-v2 判断页面
│  ├─ browser_receipts/   # 三视角与桌面/移动脱敏收据
│  ├─ static/
│  └─ tests/
├─ archive/
│  └─ observer_v1/       # 迁移自核心项目的现有社会观察器归档
└─ work_items/
   ├─ active/            # 正在推进的需求卡
   └─ archive/           # 已收口需求卡
```

`observer_v1` 是冻结的研究/证据观察器，不是当前游戏界面的设计承诺，也不会被改写成新游戏壳。`fixed_scene_v1` 是已发布的 config-v3 独立应用：它用具象的矿区微缩地图同时呈现地点、真实出口拓扑、人物、物件、公开表达和人类可读故事；实时模式只向独立 live session 提交玩家意图，历史模式只消费 `mcsk-game-read-v1`，不复用 archive 页面，不调用旧 observer 或控制 API。`fixed_scene_v2` 是另一个本地 reference/evaluation 应用：当前具名 factory 消费 parent config-v13/M8-v2 的 source-bound `mcsk-game-read-v2`，legacy config-v10/M8-v1 仍作为回归层保留。两个版本不互相覆盖。地图坐标、地貌、中文别名和动画属于表现清单；原始事件与 hash 默认隐藏在开发者视图。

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
成功发布。这里归档的是旧 config-v3 live UI 的 REQ；居民行动总 REQ 仍保持 active，以记录 Packet 8 的本地 Stop 和后续未授权边界。

这些页面都由同源静态适配器托管，因此未引入双端口、CORS 或 CSP 例外。公网零参 factory
限制为 6 sessions、idle 600 秒、按上一步完成时间计算的最小 step 间隔 0.5 秒、每 session
180 World Steps；容量满时回收无在途调用的 LRU session，幂等 receipts 使用确定性压缩
JSON。当前连接仍只证明 Python 参考实现；Godot production、正式认证、跨进程持久化和
正式游戏 shell 仍未实现。

### Parent v13 / M8-v2 本地八人判断页面

`fixed_scene_v2` 从暂停状态启动，显示 8 名居民、5 个地点、4 条路线、单居民 inspector、行动/等待解释、资源/身体/关系/信念/claim/M7A/M7B 分区、world timeline 与 evidence page/detail。当前 live 页面绑定已通过独立八人 100 Step 验收的 parent-v13 `CALIBRATION_ONLY` source；根目录的 Owner Acceptance Playground 则保留为 2026-08-07 无服务器首错历史，单文件 HTML 内嵌当时从 Step 0 到 Step 35 全员死亡的 36 帧轨迹，只把当前 step 的 `action_settled` 显示为本回合动作，并把连续相同行动压缩为区间。public、self(p003)、audit 各由独立本地 factory 提供单一 grant；URL hash 不能提权。服务端在构造 payload 前核对 exact view、actor scope、authorization、source 和四个 approved M8-v2 pack refs；public 不先生成 audit payload 再遮罩，self 不读取其他 actor 私意。

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.resident_game_session:create_resident_public_service --static-dir prototype/mcsk_game_ui/fixed_scene_v2/static
```

self 与 audit 分别改用 `create_resident_self_p003_service` 与 `create_resident_audit_service`。服务页面唯一的世界写入口是具名 v2 `steps` POST；离线 HTML 则完全只读，只有配套 launcher 会显式调用本地 Python 引擎重建捕获轨迹。选人、动画、暂停、观看速率、本地轨迹、地图、adapter、certificate 与 recognizer 都是 view-only。relation/threat-contact/coordination/ritual/legitimacy/order 在当前 source window 为只读可用，religion/sacred 仍未授权；全部 `write_authority=false`，公开 claim 不得晋升 settled truth。详细合同见 [parent integration](../../docs/systems/resident-agency-parent-integration.md) 与 [M8-v2 integration](../../docs/systems/resident-game-read-v2-integration.md)，历史脱敏验收见 [parent game-read-v2 receipt](fixed_scene_v2/browser_receipts/RESIDENT_GAME_READ_V2_PARENT_20260806.json) 与 [Owner Playground receipt](fixed_scene_v2/browser_receipts/RESIDENT_GAME_READ_V2_PLAYGROUND_20260806.json)。当前 live parent 在独立 audit-v5 中达到 Step 100、8/8 存活并通过 26/26 Owner 门槛；视觉复看仍 pending，且没有进行 holdout、72 人、Railway、Godot、production identity、产品参数接受或 production promotion。

## 验证

```text
node --check prototype/mcsk_game_ui/fixed_scene_v1/static/app.js
python -B -m unittest discover -s prototype/mcsk_game_ui/fixed_scene_v1/tests -p "test_*.py" -v
node --check prototype/mcsk_game_ui/fixed_scene_v2/static/app.js
python -B -m unittest discover -s prototype/mcsk_game_ui/fixed_scene_v2/tests -p "test_*.py" -v
python -B prototype/mcsk_ecosystem/run.py verify quick
```

## 规则入口

- [场景节点、世界步与移动进度规范](../../docs/systems/scene-node-world-step-movement.md)
- [核心模拟器说明](../mcsk_ecosystem/README.md)
