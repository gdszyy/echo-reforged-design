# REQ-20260803-github-railway-publish：现有 GitHub 仓库与 Railway 发布

状态：Done / Railway Published / Archived
负责人：Codex
最后更新：2026-08-03
完成里程碑：M5

## 目标与边界

将 Owner 已确认的完整工作区以明确文件清单发布到现有公开 GitHub 仓库
`gdszyy/echo-reforged-design` 的 `main` 分支，并把 `fixed_scene_v1` 与冻结的
`create_game_acceptance_service` 部署到 Railway。

该部署是无应用层认证的 Python reference 固定验收切片，不是 Godot production，
不提供生产数据、写 API、多租户隔离或生产安全承诺。fixture 保持
`allow_advance=False`，页面只消费 settled snapshot/events。

## 发布结果

| 项目 | 结果 |
| :--- | :--- |
| GitHub 仓库 | `https://github.com/gdszyy/echo-reforged-design`（public，default branch `main`） |
| 首次完整发布提交 | `92d9f05` — `feat(mcsk): publish R4 reference and Railway packaging` |
| Railway 依赖修复提交 | `e24378e` — `fix(railway): include runtime policy dependencies` |
| Railway project | `agile-balance` / `de28faec-a2ea-4012-8302-7a1a5dba8db0` |
| Railway service | `echo-reforged-design` / `d09b189c-5d85-4f4c-bd86-2641ec483a99` |
| 成功 deployment | `7bcf536e-c3bd-4de0-bd67-3414e5d8d670` |
| 公网地址 | `https://echo-reforged-design-production.up.railway.app/` |
| 构建设置 | Dockerfile builder；`/prototype/mcsk_game_ui/railway/Dockerfile` |
| 运行设置 | branch `main`；healthcheck `/`；容器监听 Railway 注入的 `PORT=8080`；public target port `8080` |

Railway 控制台入口：
`https://railway.com/project/de28faec-a2ea-4012-8302-7a1a5dba8db0/service/d09b189c-5d85-4f4c-bd86-2641ec483a99`

## 验收证据

- 发布前 staged tree 共 515 个文件；未暂存与未跟踪文件均为 0；缓存、两个联调空日志和机器临时文件未发布。
- 凭据特征扫描为 0；最大单文件低于 GitHub 100 MB 限制；远端更新使用共同基线上的 fast-forward push，没有 force push。
- 发布包装没有改变实验 code-hash inventory；代码哈希保持
  `3f929e746d670cbea32bbe552e754d8937cc4510e29d693e3607110212aa0ab4`，无需重建 E01～E15。
- 发布前 `verify quick` 通过：core 278/278、observer 22/22、fixed-scene 5/5。
- 本地等价 HTTP smoke：`/` 200；snapshot/events 扫描到 raw head 156；写控制请求 fail closed，前后 state hash/head 不变。
- Railway 初次默认 Railpack 构建失败后，显式切换 Dockerfile builder；首次容器因缺少 M reference runtime/policy 健康检查失败，补齐两个只读依赖后 deployment `7bcf536e` 为 `Active`。
- Railway deploy log 确认容器监听 `0.0.0.0:8080`；public target port 修正为 `8080` 后公网首页正常返回。
- 公网浏览器从 step 0 播放到 `sequence 156 / World Step 7`，run 为
  `mcsk-r4-acceptance-v1`，snapshot anchor hash 与 server available-head hash 一致，console error 为 0。
- 公开页面的响应式与交互基线仍由 2026-08-02 的 `1280×800` / `390×844`
  canonical browser receipt 覆盖；本次公网默认视口无横向溢出或 console error。

## 里程碑

- [x] M0 远端身份：Owner 确认更新现有公开仓库
- [x] M1 发布准备：Railway 包装、敏感文件与缓存排除、本地验证完成
- [x] M2 GitHub：明确文件清单提交并快进推送到 `main`
- [x] M3 Railway：project/service 从 GitHub `main` 构建成功并生成域名
- [x] M4 公网验收：首页完整回放、只读状态与 console 检查通过
- [x] M5 收口：部署证据写回、需求卡归档并推送最终治理提交

## 影响与索引判断

- 模拟器规则、journal/reducer、R4 API、UI 运行时代码、历史 verdict 与 manifest 未修改。
- 仅修改 Docker 发布包装和治理文档；auto index 不涉及，未手工修改自动索引。
- Python reference、固定 fixture、无公网认证与非 Godot production 边界保持不变。
