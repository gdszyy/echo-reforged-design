# Railway Deployment Packaging

本目录只负责把 `fixed_scene_v1` 与冻结的
`create_mine_world_service` 打包为 Railway Web service。它不修改模拟器事件账本、
`mcsk-game-read-v1` contract 或 UI 权威边界，也不把 Python reference 晋级为 Godot production。
原 `create_game_acceptance_service` 继续保留为三场景 API/回放回归夹具，但不再作为公网默认内容。

## 当前发布

- 公网地址：<https://echo-reforged-design-production.up.railway.app/>
- Railway project：`agile-balance`（`de28faec-a2ea-4012-8302-7a1a5dba8db0`）
- Railway service：`echo-reforged-design`（`d09b189c-5d85-4f4c-bd86-2641ec483a99`）
- 成功 deployment：`7bcf536e-c3bd-4de0-bd67-3414e5d8d670`
- 来源：公开 GitHub 仓库 `gdszyy/echo-reforged-design` 的 `main`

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

- fixture 数据是确定性合成的完整矿场参考数据，不是用户或生产数据；
- `create_mine_world_service` 固定 `allow_advance=False`；`POST /api/control`
  会 fail closed，不能推进世界；
- 页面只使用 `GET /api/game/snapshot` 与 `GET /api/game/events`；
- 服务没有应用层公网认证、速率限制或多租户隔离，只适合展示该固定验收切片。

## 本地等价启动

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8766 --factory mcsk_ecosystem.service:create_mine_world_service --static-dir prototype/mcsk_game_ui/fixed_scene_v1/static
```

验收至少覆盖 `/`、`/api/game/snapshot?step=0`、events 分页、只读 control 拒绝、页面完整
播放与 console/响应式检查。
