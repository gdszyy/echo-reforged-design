# Railway Deployment Packaging

本目录只负责把 `fixed_scene_v1` 与冻结的
`create_game_acceptance_service` 打包为 Railway Web service。它不修改模拟器、事件账本、
R4 read contract 或 UI 权威边界，也不把 Python reference 晋级为 Godot production。

## Railway 设置

从仓库根目录构建，并在 Railway service settings 中配置：

- Branch：`main`
- Dockerfile path：`prototype/mcsk_game_ui/railway/Dockerfile`
- Healthcheck path：`/`
- Start command：留空，使用 Dockerfile `CMD`
- Public domain：部署健康后再生成

容器只复制 Python 核心 package、`run.py` 与 fixed-scene 静态文件。它以非 root UID
`65534` 运行，监听 `0.0.0.0:${PORT}`，没有第三方 Python 依赖。

## 公网边界

- fixture 数据是确定性合成验收数据，不是用户或生产数据；
- `create_game_acceptance_service` 固定 `allow_advance=False`；`POST /api/control`
  会 fail closed，不能推进世界；
- 页面只使用 `GET /api/game/snapshot` 与 `GET /api/game/events`；
- 服务没有应用层公网认证、速率限制或多租户隔离，只适合展示该固定验收切片。

## 本地等价启动

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8766 --factory mcsk_ecosystem.service:create_game_acceptance_service --static-dir prototype/mcsk_game_ui/fixed_scene_v1/static
```

验收至少覆盖 `/`、`/api/game/snapshot?step=0`、events 分页、只读 control 拒绝、页面完整
播放与 console/响应式检查。

