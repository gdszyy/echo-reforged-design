# Railway Deployment Packaging

本目录只负责把 `fixed_scene_v1` 与
`mcsk_ecosystem.live_session:create_live_mine_world_service` 打包为 Railway Web service。它不修改模拟器事件账本、
`mcsk-game-read-v1` contract 或 UI 权威边界，也不把 Python reference 晋级为 Godot production。
冻结的 `create_mine_world_service` 与 `create_game_acceptance_service` 继续保留为矿场/R4
API 与回放回归夹具；live factory 不会原地解锁或覆盖它们。

## 当前包装与已验证发布

- 公网地址：<https://echo-reforged-design-production.up.railway.app/>
- Railway project：`agile-balance`（`de28faec-a2ea-4012-8302-7a1a5dba8db0`）
- Railway service：`echo-reforged-design`（`d09b189c-5d85-4f4c-bd86-2641ec483a99`）
- 当前 live 浏览器验收 deployment：`0e379ecb-7c17-4cfc-969b-e92e63dd3dfa`（`SUCCESS`）
- 当前 live 验收源码：`020868b89e5b584a827dca45167f4b4c46103e1e`，分支 `codex/REQ-20260803-live-mining-world`
- GitHub `main` 证据闭环提交：`c998b99c306e7390478e7714400e4da5d1066bc3`
- `main` 对应 Railway deployment：`21a4d93c-c222-4889-8b64-7e6a29e32496`（`SUCCESS`）
- 历史 frozen baseline 提交：`d432f1faa856d8e18295adcc4a7bcbe61e37dd48`，来自公开仓库 `main`

当前仓库 Dockerfile 已切换到 live factory。M4 已在上面的分支来源 deployment 验证公网
跨越 World Step 4、exact retry、合法移动、刷新恢复、暂停、回放、ended 新世界，以及桌面/
手机响应式与 console。完整脱敏证据见
[live mining-world browser receipt](../fixed_scene_v1/browser_receipts/LIVE_MINING_WORLD_20260803.json)。
该 deployment 是实际浏览器验收对象；随后相同实现连同脱敏收据与 current evidence 由
`c998b99…` 快进进入 GitHub `main`，并在 `21a4d93c…` 成功发布。后者的 `/`、`/app.js`
与 `/styles.css` 均返回 HTTP 200。

## Railway 设置

从仓库根目录构建，并在 Railway service settings 中配置：

- Branch：`main`
- Dockerfile path：`prototype/mcsk_game_ui/railway/Dockerfile`
- Healthcheck path：`/`
- Start command：留空，使用 Dockerfile `CMD`
- Public target port：`8080`（Railway 当前向容器注入的 `PORT`）

容器只复制 Python 核心 package、`run.py`、fixed-scene 静态文件，以及核心适配器启动所需的
M reference runtime 与 consumer policy。它以非 root UID `65534` 运行，监听
`0.0.0.0:${PORT}`，没有第三方 Python 依赖。

## 公网边界

- 初始世界是确定性合成的完整矿场参考数据，不是用户或生产数据；每个 accepted live step
  都在请求时通过同一 World Step 内核计算，不读取预录未来帧；
- 页面使用 live create/resume、session-scoped snapshot/events 和单步 POST；本页暂停只停止
  当前标签页提交，服务端没有后台时钟；同一进程内可刷新恢复，重启后不可恢复；
- 公网零参 factory 最多 6 sessions、idle TTL 600 秒、按上一步完成时间计算的最小 step
  间隔 0.5 秒、每 session 最多 180 World Steps；满载时回收无在途调用的 LRU session，
  若全部在途则返回 capacity error；
- create/step 幂等 receipts 以确定性压缩 JSON 存于进程内；它们不是数据库或跨进程证据库；
- 达到 `ended` 后页面可创建新的独立矿场世界，不会重置或改写原 session journal；
- 冻结 `create_mine_world_service`/`create_game_acceptance_service`、旧 `/api/game/*` 与
  `/api/control` 保持回归合同，live activity 不能推进 frozen run；
- 服务没有应用层公网认证或多租户隔离；上述资源边界是 reference-service 防护，不是正式安全配额。

## 本地等价启动

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8766 --factory mcsk_ecosystem.live_session:create_live_mine_world_service --static-dir prototype/mcsk_game_ui/fixed_scene_v1/static
```

M4 已覆盖 `/`、live create/resume/step、session-scoped snapshot/events、跨越 World
Step 4、幂等/429/ended 新建、旧 frozen API 回归，以及桌面/手机 console 与响应式检查。
clean-tree `verify full` 为 22/22 PASS；收据加入后的 E01～E15 rebuild/status 已 15/15 PASS。
M6 已完成：精确证据提交已进入 GitHub `main`，对应 Railway deployment 成功，REQ 已归档。
