# REQ-20260803-github-railway-publish：GitHub 新仓与 Railway 发布

状态：Implementing / GitHub Publish  
负责人：Codex  
最后更新：2026-08-03  
当前里程碑：M2（提交并推送现有 origin/main）

## 目标

将当前完整、已验收的工作区以明确文件清单发布到现有公开 GitHub 仓库 `gdszyy/echo-reforged-design` 的 `main` 分支，并把 `fixed_scene_v1` 与冻结 acceptance service 以可复现、只读的方式部署到 Railway，留下远端 commit、deployment 与公网浏览器验收证据。

## 范围

允许修改：

- 本发布需求卡、`AGENTS.md`、`.cursor/rules/prototype.md` 与游戏 UI README；
- `prototype/mcsk_game_ui/` 下的 Railway/Docker 发布包装，不修改冻结 observer；
- Git 分支、明确暂存清单、提交、远端与用户授权的新 GitHub 仓库；
- 现有 GitHub `origin` 的 `main` 分支，以及用户 Railway workspace 中为本需求新建的 project/service/domain 与部署设置。

不处理：

- 把当前 Python reference 或 fixed-scene UI 表述为 Godot production；
- 修改模拟器规则、journal/reducer、R4 API 契约、历史 experiment verdict 或 manifest；
- 上传凭据、Token、私钥、`.env`、Python cache、临时日志或其他机器本地文件；
- force push、改写远端历史或删除现有 GitHub/Railway 项目。

## 必读入口

- `AGENTS.md`
- `.cursor/rules/global.md`
- `.cursor/rules/index_governance.md`
- `.cursor/rules/prototype.md`
- `prototype/mcsk_game_ui/fixed_scene_v1/README.md`
- `prototype/mcsk_ecosystem/README.md`
- `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md`

## 已确认基线

- 当前分支为 `main`，HEAD `436c26aadc01d76dae0ea7d25252a3208d9bcb0a`；工作区包含 Owner 已确认要发布的大量 tracked/untracked R4 内容；
- Owner 于 2026-08-03 明确改为直接更新现有公开 `gdszyy/echo-reforged-design`；采用共同基线上的 fast-forward push，不 force push；
- GitHub connector 身份为 `gdszyy`，对当前 origin 有 admin/push 权限；Railway 已登录 `gdszyy's Projects` workspace；
- 可见文件约 9,402 个，tracked 8,865 个；最大单文件约 54.6 MB，未发现 GitHub/云密钥或私钥特征；
- 30 个未跟踪 Python cache 文件必须排除，不属于发布内容；
- acceptance fixture 为纯合成数据，factory 固定 `allow_advance=False`；公开页面仍是验收参考，不是生产服务。

## 影响面

代码：

- 计划只新增容器启动包装，不改模拟器或 UI 运行时代码；Dockerfile 放在 `prototype/mcsk_game_ui/` 已治理范围内。

文档：

- 本 REQ、AGENTS/prototype 入口与 fixed-scene 部署说明；成功后记录 GitHub/Railway URL 与 commit。

测试：

- 敏感文件/超限文件审计；`verify quick`；容器或等价本地启动 smoke；Railway `/`、snapshot/events、公网页面与 console 检查；远端 main SHA 核对。

索引与进度账本：

- auto_index：不涉及，除非后续修改 indexed Python source；
- 模块规范：涉及 prototype 发布边界，不改变 World Step 产品语义；
- process_insights：只有发现可复用部署陷阱时更新；
- experiment manifest：计划不涉及；若 code-hash inventory 变化则必须重建 E01～E15。

## 里程碑

- [x] M0 远端身份：Owner 确认使用现有公开 `gdszyy/echo-reforged-design`
- [x] M1 发布准备：Railway 包装、敏感文件/缓存排除与本地验证完成
- [ ] M2 GitHub：明确清单提交并快进推送到现有远端 `main`
- [ ] M3 Railway：新 project/service 从新 GitHub 仓库部署成功并生成域名
- [ ] M4 公网验收：首页、snapshot/events、桌面/移动交互与 console 通过
- [ ] M5 收口：部署证据写回、REQ 归档、最终 commit 推送并核对远端 main

## 验收标准

- 仓库归属、名称、visibility 与 default branch 明确，远端 `main` 指向最终本地 commit；
- 所有用户授权的源码、文档、实验与验收证据进入新仓；cache、秘密与临时文件不进入 Git；
- Railway 从新 GitHub 仓库构建，启动命令绑定 `0.0.0.0:$PORT`，根路径和 game-read API 返回 200；
- `/api/control` 不能推进冻结 fixture，部署不增加写 API；
- 公网页面能播放到 sequence 156 / World Step 7，且无横向溢出或 console error；
- 文档继续明确 Python reference、固定 fixture、无公网认证与非 Godot production 边界。

## 当前进度记录

| 时间 | 阶段 | Codex 动作 | 结果 | 下一步 |
| :--- | :--- | :--- | :--- | :--- |
| 2026-08-03 | Intake | 读取仓库与发布治理，审计 Git/账号/文件/服务暴露面 | 本地与两个平台均可访问；同名新仓冲突，等待仓库身份选择 | Owner 确认新仓名和 visibility |
| 2026-08-03 | Planning | 新增 game-UI 范围内的非 root Docker 包装和子项目 cache ignore；执行等价 HTTP smoke | `/` 200，snapshot/events head 156；control 400 且 state hash/head 不变；服务停止后 0 响应 | GitHub 新仓身份确认后提交推送 |
| 2026-08-03 | Verifying | 重算 code hash 并运行 `verify quick` | code hash 保持 `3f929e746d670cbea32bbe552e754d8937cc4510e29d693e3607110212aa0ab4`；核心 278/278、observer 22/22、fixed-scene 5/5 PASS，无需重建 E01～E15 | 更新现有仓并部署 |
| 2026-08-03 | Implementing | Owner 选择直接更新现有公开 `gdszyy/echo-reforged-design`；创建本地治理分支 | 不新建仓库、不 force push；提交后将 `HEAD` 快进推送到远端 `main` | 审核 staged tree、提交与推送 |

## 收口清单

- [x] 无未归属临时文件或 cache 被提交（提交前仍须复核 staged tree）
- [x] 无秘密、超限文件或意外本机数据被上传（提交前仍须复核 staged tree）
- [ ] GitHub 与 Railway 外部状态有可复核 URL/ID/SHA
- [ ] 相关测试和公网浏览器证据已记录
- [ ] 索引、模块文档与实验刷新已更新或明确不涉及
- [ ] 需求卡归档且最终证据已推送到新仓 `main`
