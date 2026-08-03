# MCSK 文本社会生态系统

这是一个纯本地、确定性、事件溯源的文本社会生态实现。系统用同一条因果账本表达人物、物、容器、私人空间、实践传承和具体社会响应；识别器、narrative、实验 verdict 与 Web 都只读消费已结算事件，不能授予权限、改变选择或反写世界。

## 项目边界

本目录是社会模拟器核心，只保存状态、决策、结算、事件、服务接口、实验和核心测试。现有页面及其专属 UI 验收材料已迁至独立的 [MCSK Game UI 项目](../mcsk_game_ui/README.md)，核心仅通过显式静态目录适配它。

[场景节点、世界步与移动进度规范](../../docs/systems/scene-node-world-step-movement.md) 是场景化改造的目标契约。当前 config-v3 已能在固定地点图上执行全员共同快照、统一结算和单边移动进度；慢速角色留在起点累积工作，主要行动可暂停，死亡先取消，到达仍只跨一个相邻节点。R4 已新增严格只读的 `mcsk-game-read-v1` snapshot/events 投影、确定性三场景验收 fixture 与独立固定场景 UI。历史 frozen 公网基线另使用独立的 `mcsk-mine-world-v1` fixture，把同一 read contract 应用于 5 个地表地点、2 个内部空间、8 名居民和 12 件物品；当前仓库默认 live session factory 已完成 M4 Railway API、桌面与手机验收，原 frozen mine 与 R4 fixtures 继续保留为回归证据。

完整实施与验收边界见 [World Step 与移动进度内核实施方案](../../docs/systems/world-step-movement-kernel-implementation-plan.md) 和 [归档需求记录](work_items/archive/REQ-20260729-world-step-movement-kernel.md)。R1～R4 均已在 Python 参考实现完成；旧 config-v1/v2 保持 byte-exact，Godot production 仍未实现。

## 快速运行

以下命令均从仓库根目录执行，运行时只依赖 Python 标准库。

启动包含 E10–E15 报告与文明传承场景的本地观察界面：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.service:create_civilization_demo_service --static-dir prototype/mcsk_game_ui/archive/observer_v1/static
```

打开 `http://127.0.0.1:8000/`。服务仅适合可信本机环境。

启动 R4 固定三场景验收 UI：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.service:create_game_acceptance_service --static-dir prototype/mcsk_game_ui/fixed_scene_v1/static
```

启动当前按请求实时计算的具象矿场世界：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.live_session:create_live_mine_world_service --static-dir prototype/mcsk_game_ui/fixed_scene_v1/static
```

实时页面使用 `POST /api/live/sessions` 创建、`GET /api/live/sessions/{id}` 恢复、session-scoped
snapshot/events 只读回放，以及 `POST /api/live/sessions/{id}/steps` 单步提交 exact 玩家意图。
每个 accepted request 都在服务端计算一个新 World Step；本页暂停只停止本标签页继续提交，
刷新恢复只在同一进程且 session 未过期或被回收时成立。默认公网 factory 最多 6 sessions、
idle 600 秒、按上一步完成时间计算的最小 step 间隔 0.5 秒、每 session 180 World Steps；
满载时回收无在途调用的 LRU session，create/step 幂等 receipts 使用确定性压缩 JSON。

冻结的 `mcsk_ecosystem.service:create_mine_world_service` 与
`mcsk_ecosystem.service:create_game_acceptance_service` 继续保留，并仍通过旧
`GET /api/game/snapshot`、`GET /api/game/events` 和只读 `/api/control` 合同回归；live 路径
不会推进这些冻结 runs。events 的
`next_sequence` 是已扫描到的 raw journal sequence，允许 privacy/audit 事件形成可见间隔；UI
必须在整页 schema/run/cursor/before/after 校验成功后才提交状态。公开整数超过 JavaScript
安全范围、非法 ID、未知 world kind 或私有载荷都会 fail closed。

运行或读取实验：

```text
python -B prototype/mcsk_ecosystem/run.py experiments --all
python -B prototype/mcsk_ecosystem/run.py experiments E10 E11 E12 E13 E14 E15
python -B prototype/mcsk_ecosystem/run.py experiments status
python -B prototype/mcsk_ecosystem/run.py experiments index
```

`status` 和 `index` 只读现有结果，不启动或推进生态。最新归档状态以 [机器可读索引](results/index.json) 和 [人类可读索引](results/README.md) 为准；本文不固化容易过期的 verdict、事件数或代码哈希。

运行回归与 JavaScript 语法检查：

```text
python -B prototype/mcsk_ecosystem/run.py verify quick
python -B prototype/mcsk_ecosystem/run.py verify full
node --check prototype/mcsk_game_ui/archive/observer_v1/static/app.js
node --check prototype/mcsk_game_ui/fixed_scene_v1/static/app.js
```

`verify full` 还会运行 narrative MVP、M runtime 与历史 MCSK/Pilot 回归。

## 已实现的纵向能力

- config-v3 的一个 tick 就是一个全员 World Step：居民基于共同快照准备，单一 resolver 统一裁决，所有 settlement 完成后才发布事实。
- v3 普通边工作量默认为 100，`mobility_u64` 每点折算 50；`pending_move`、`move_progressed`、`move_paused`、`move_cancelled` 和进度版 `actor_moved` 可 replay、Audit 和 snapshot resume。单步最多进入一个相邻节点，溢出不结转。
- `mcsk-game-read-v1` 一次返回唯一 `current_scene_id`、typed exits、alive-only occupants、物品持有/保管、公开行动与表达；events 使用显式公开 allowlist 和 raw-sequence 分页，不把 private/audit 事实泄漏给游戏 UI。
- `mcsk-r4-acceptance-v1` 以 7 个 World Steps 演示 A→R1→B、两居民、一物品、50/100 慢速移动、对话暂停保留、继续到达、公开表达与 reachable/capacity-checked pickup。该交接不是双边 give/accept、产权、许可或原子交易。
- `mcsk-mine-world-v1` 使用默认 config-v3 矿区配置的 5 个地表地点、2 个内部空间、8 名居民和 12 件物品，提供独立的确定性只读回放；中文人名、地貌、建筑、地图位置和角色称谓均为 UI 表现语义，不是职业、产权、许可或连续 2D 坐标真值。
- live mine path 为每个 session 创建新的 step-zero config-v3 engine；玩家只提交 `p003` 的 `wait` 或相邻 `move`，其余 7 人仍在该 World Step 当下经过普通候选与统一 resolver。版本化 session/step envelopes 不修改冻结的 `mcsk-game-read-v1` DTO。
- 物、容器和空间都有真实位置、实际持有/保管关系、访问路径和物理状态。随身物随身体移动并计入统一携带容量；离身存放物在人物离开后仍留在原处。
- 实际占有、权利主张、个人所知、对他人响应的预期、个人准备采取的行动和公开表达彼此独立。主张或 `owner_id` 不会直接产生权限或物理保护。
- 住处支持居住、共同居住、进入请求、允许、拒绝、未获许可进入、离开以及门锁/身体阻拦等真实物理约束。社会规则本身不是空气墙。
- 通用实践传承链为：历史痕迹/记录/示范 → 实际观察或接收 → 个体解释 → 私人记忆 → 普通候选贡献 → 选择 → 尝试/结算 → 他人响应 → 记忆修订。产权和矿区警示惯行共用这套底层。
- 实践记忆只贡献候选；人物仍可遵循、询问、修改、违反、反对或忽略。允许、阻拦、归还、拒绝协作、拒绝进入、排斥、支持和退出都必须由具体人物的信号、身体或物操作产生。
- 只读分析可从个人事件链识别产权惯行、实践传承、异议分布、排斥轨迹和稳定协作边界；关闭或改名识别器不会改变底层事件、状态或人物选择。
- narrative 使用完整自然语言，每句都绑定事件证据；无证据、未来事件或越过主体隐私边界的叙述会被拒绝。

## E01–E15 报告索引

| 实验 | 覆盖内容 | 报告 |
|---|---|---|
| E01–E09 | 确定性、观察/信念/记忆、资源与人口、协调识别、叙述谱系、保存恢复、切片/LOD 与 10,000-tick 长期运行 | [总索引](results/README.md) |
| E10 | 随身物品、许可、违反、归还和身体/物理阻拦 | [报告](results/E10/report.md) |
| E11 | 离身存放、物主缺席，以及保管、占有和主张分离 | [报告](results/E11/report.md) |
| E12 | 私人住处、访客、拒绝、闯入、共同居住、离开及门锁对照 | [报告](results/E12/report.md) |
| E13 | 有/无传承、知情/不知情、正确/错误复制与修订，并以矿区警示证明底层可复用 | [报告](results/E13/report.md) |
| E14 | 认可者、异议者、策略性服从、排斥及异议者稳定协作 | [报告](results/E14/report.md) |
| E15 | 只读识别、自然语言、隐私、无证据拒绝、逐句下钻和首个因果缺口诊断 | [报告](results/E15/report.md) |

每个生成后的主归档包含 manifest、配置、初态、压缩原始账本、快照、指标、异常、证据、检查点和报告；`variants/` 保存匹配对照或同 seed 重跑。manifest 绑定代码与产物摘要，加载时会重新校验账本、快照和文件哈希。

缺口诊断按因果链返回第一个断点：`NO_WORLD_OBJECT`、`NO_ACCESS_AFFORDANCE`、`NOT_OBSERVED`、`NOT_INTERPRETED`、`NOT_RETAINED`、`NO_CANDIDATE`、`NOT_SELECTED`、`ATTEMPT_FAILED`、`NO_SOCIAL_RESPONSE`、`PATTERN_NOT_RECOGNIZED`、`NARRATIVE_REJECTED` 或 `UI_NOT_RENDERED`。

## Web 实测

本地文明演示已在真实浏览器中检查：

- 桌面 `1280×800`：自然语言实践句完整渲染；三个证据按钮逐一打开后，弹窗中的事件 ID 与句子绑定的三个事件精确一致。
- 移动 `390×844`：同一句子和证据链可操作，页面没有文档级横向溢出，证据弹窗在窄屏可读、可关闭。
- 主体视图：人物只能看到自己的私人依据和实际可观察投影；另一人物的私人主张依据未进入页面，并显示“其他人物的私有记录未被载入”的边界说明。
- E10–E15 报告中的证据按钮使用 `run_id + event_id` 读取对应实验的不可变账本，不会回退到当前实时世界中的同名事件。

浏览器收据验证的是渲染与交互，不替代实验归档和完整回归。

R4 固定场景 UI 另以真实浏览器验证：桌面 `1280×800` 与移动 `390×844` 均从 step 0
播放到 sequence 156 / World Step 7；暂停/继续、重播、4×、三个场景 tab、逐节点到达、
公开表达和物品转移可见，无横向溢出或 console warning/error。收据见
[R4 browser receipt](../mcsk_game_ui/fixed_scene_v1/browser_receipts/R4.json)。

## 隐私与因果边界

所有状态变化都必须带父事件、主体、时间、原因和结算。主体页面不能沿父因边读取另一主体的私有载荷；审计视图可读世界真值，但会明确标为审计内容。普通 GET、指标、识别、叙述和 verdict 均只读；旧控制面只有显式 `advance`，live 控制面只有 session-scoped step POST，两者都必须通过内核事件链执行。

## 已知限制

- Web 服务不提供公网身份认证、TLS 或多租户安全边界；主体隔离是应用层和因果层隔离，不是针对本机管理员的加密隔离。
- 运行时是单进程确定性参考实现，不提供分布式多写者、跨机器共识或热备切换。
- live session 仅保存在进程内；重启、600 秒 idle 过期、容量 LRU 回收或达到 180 World Steps 都会结束该引用的继续推进能力，页面只能创建新的独立世界，不能从浏览器状态恢复权威账本。
- narrative 是有限、版本化、证据约束的自然语言模板，优先保证可追溯与隐私，不追求开放式文学表达。
- 只读识别结果表示账本中可复算的重复结构和响应链，不证明人物共享动机、合法性、制度真值或全体共识。
- E09 的 20 主体、10,000 ticks 基线只约束固定配置、seed 和初态，不是对任意配置或无限时长的稳定性保证。
- 浏览器实测覆盖本机 Chromium 桌面与 `390×844` 移动视口；不等同于跨浏览器兼容、公网部署或辅助技术认证。
