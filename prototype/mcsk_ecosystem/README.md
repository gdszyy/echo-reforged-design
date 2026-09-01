# MCSK 文本社会生态系统

这是一个纯本地、确定性、事件溯源的文本社会生态实现。系统用同一条因果账本表达人物、物、容器、私人空间、实践传承和具体社会响应；识别器、narrative、实验 verdict 与 Web 都只读消费已结算事件，不能授予权限、改变选择或反写世界。

## 项目边界

本目录是社会模拟器核心，只保存状态、决策、结算、事件、服务接口、实验和核心测试。现有页面及其专属 UI 验收材料已迁至独立的 [MCSK Game UI 项目](../mcsk_game_ui/README.md)，核心仅通过显式静态目录适配它。

[场景节点、世界步与移动进度规范](../../docs/systems/scene-node-world-step-movement.md) 是场景化改造的目标契约。当前 config-v3 已能在固定地点图上执行全员共同快照、统一结算和单边移动进度；慢速角色留在起点累积工作，主要行动可暂停，死亡先取消，到达仍只跨一个相邻节点。R4 已新增严格只读的 `mcsk-game-read-v1` snapshot/events 投影、确定性三场景验收 fixture 与独立固定场景 UI。历史 frozen 公网基线另使用独立的 `mcsk-mine-world-v1` fixture，把同一 read contract 应用于 5 个地表地点、2 个内部空间、8 名居民和 12 件物品；当前仓库默认 live session factory 已完成 M4 Railway API、桌面与手机验收，原 frozen mine 与 R4 fixtures 继续保留为回归证据。

完整实施与验收边界见 [World Step 与移动进度内核实施方案](../../docs/systems/world-step-movement-kernel-implementation-plan.md) 和 [归档需求记录](work_items/archive/REQ-20260729-world-step-movement-kernel.md)。R1～R4 均已在 Python 参考实现完成；旧 config-v1/v2 保持 byte-exact，Godot production 仍未实现。

[居民行动状态/事件基础](../../docs/systems/resident-action-state-event-foundation.md) 另提供 opt-in `config-v4 → state-v4 → event-v2` Python 参考路径。它固定 D6/D7/D8 的版本、证据分区、参数登记与三视角内部投影合同，但状态为 `FOUNDATION_ONLY`：只支持 step-zero 初始化、replay、verified snapshot restore 和只读审计；任何正 tick 推进在零写入处失败。它没有身体、目标、selector、学习、关系、社会行为、API 或 UI，也不改变 config-v3 live/read-v1 路径。

[居民身体稳态参考切片](../../docs/systems/resident-body-homeostasis-foundation.md) 进一步提供独立 opt-in `config-v5 → state-v5 → event-v3` Python 参考路径。它只在预注册 scripted fixtures 中推进营养、饮水、热负荷、睡眠债、疲劳、疼痛、伤势和年龄，所有转换都在 World Step primary facts 后结算并引用直接父事件；能力 penalty 已接入移动 work/携带和已授权身体操作，死亡后其他居民继续。该参考切片已验证并停止，参数状态仅为 `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`；它没有 M4 selector、疾病、作物、关系、社会解释、service/UI 或 product-accepted 参数。

[居民最小生态与资源参考切片](../../docs/systems/resident-ecology-resource-foundation.md) 在新的 opt-in `config-v6 → state-v6 → event-v4` 路径组合冻结的 M3A body contract 与独立 M3B ecology registry。它只在预注册 scripted fixtures 中执行地点温度/暴露/保温/容量、有限食物/水/燃料、工具/labor/carry 可达采集、显式路线节点搬运、recipe 转化、确定性活动风险和显式损失；同一 actor 账户在路线节点只归为 `in_transit`，不复制库存。参数仍仅为 `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`；它没有资源再生、完整天气/季节、作物、疾病、M4 selector、service/UI 或 product-accepted 参数。

[居民 Need、Goal 与情境化选择参考切片](../../docs/systems/resident-need-goal-selector-foundation.md) 新增独立 opt-in `config-v7 → state-v7 → event-v5 → evidence projection v4` 路径。它复用冻结的 M3A/M3B 物理与身体事实，在 actor-private prepare 链中依次生成 NeedSignal、Goal、本人知识候选、subject-known feasibility 和 contextual partial order；玩家输入只引用本轮 generated + startable signature，不能 append/force candidate 或绕过 attempt/resolver/settle。该切片已按 calibration/holdout 验证并停止；参数未产品接受，M4B、通用学习、关系/社会层、公开 read/API/UI 均未授权。
[居民成人个性先验与初始规则参考切片](../../docs/systems/resident-adult-personality-rule-foundation.md) 新增独立 opt-in `config-v8 → state-v8 → event-v6 → evidence projection v5` 路径。它为初始 capable 成人装载显式六责任 prior 与四来源 RuleSeed；可调用规则才投影进冻结 M4A knowledge，个性只调节主观估计、规则阈值和 Goal 坚持，不直接创建或选择动作。dependent/newborn 边界保持无成人 seed；参数未产品接受，M5 学习/修订、关系、暴力、群体和公开 read/API/UI 均未授权。
[居民通用学习、来源谱系与规则/信念生命周期参考切片](../../docs/systems/resident-learning-rule-lifecycle-foundation.md) 新增独立 opt-in `config-v9 → state-v9 → event-v7 → evidence projection v6` 路径。它通过显式事件导入 v8 RuleSeed，只从本人的已结算结果、本人可见示范和本人可访问的有来源记录形成/修订 actor-private rule/belief；共同 root 不算独立印证，历史 append-only，active 规则只经冻结 M4A knowledge 投影贡献候选，不能绕过 capability/affordance 或产生超自然物理效果。参数未产品接受；该 Packet 当时停止在 M6 之前，M6 现由下述独立 reference 完成。
[居民关系证据与有成本照料参考切片](../../docs/systems/resident-relation-care-foundation.md) 新增独立 opt-in `config-v10 → state-v10 → event-v8 / M6_REFERENCE_ONLY` 路径。它保存 actor-private owner→target 分维度/领域关系证据，以来源→归因→edge→lifecycle 事件重放；照料、定向求助、具体物资合作与非暴力回避接入冻结 M4A 普通候选链，照料实际结算一主行动、物资、疲劳、风险与机会成本。声誉仅为 audience-scoped read draft，不写 state；M6 本身未接公开 read/API/UI，也未授权 M7A/M7B、攻击、领导、group state 或 production。

[居民威胁、攻击接触与强制后果参考切片](../../docs/systems/resident-threat-violence-foundation.md) 新增 standalone opt-in `config-v11 → state-v11 → event-v9 → evidence-v8-draft`。它把私人威胁意图/解释、普通回应候选、可失败攻击接触、M3 身体 exposure、之后独立资源结算与逐 observer 私有归因分开；signal、能力展示、contact、injury、资源和 recognition 不能互相越权写入。

[居民提案、参与与只读证书参考切片](../../docs/systems/resident-coordination-ritual-evidence-foundation.md) 新增 standalone opt-in `config-v12 → state-v12 → event-v10 → evidence-v9-draft`。提案、接收、解释、回应、普通动作投入和 affiliation claim 都逐人记录；领导、边界、公开仪式与合法性只从事件副本生成无总分证书，不创建 group actor 或 authority state。standalone v12 对非空 M7A 输入保持 fail closed。

[居民行动父级集成](../../docs/systems/resident-agency-parent-integration.md) 新增 opt-in `config-v13 → state-v13 → event-v11 → evidence-v10-draft`，以内容 hash 同时绑定 exact v11 M7A 与 v12 M7B。唯一 `mcsk-m7a-to-m7b-evidence-adapter-v1` 只接受父 event-v11 中公开、已结算且对当前 observer/party 可见的 contact/response；私有、旧版本、跨 owner 或无来源输入拒绝，`authorization_effect=none`。

[居民信息来源、感知与消息谱系参考底座](../../docs/systems/resident-information-lineage-foundation.md) 新增精确 opt-in `config-v14 → state-v14 → event-v12 / P1_REFERENCE_ONLY`。它只从 exact v13 parent 迁移，保存 settled fact root、事实发生时的个人观察、公开消息、逐人 delivery/receipt、ordered relay、真实直接交往证据和 append-only lifecycle，并分别构造 public/self/audit 只读视图。它不写知识、规则、能力、身体、库存、关系、Goal 或 selector，不修改 v1—v13、fixture、参数、结果、UI 或 M8-v2，也不授权 P2—P7。

[八人联合 game-read-v2 参考集成](../../docs/systems/resident-game-read-v2-integration.md) 保留历史 config-v10/M8-v1，并让三个具名 public/self(p003)/audit factory 默认使用 parent v13 + M8-v2。exact serializers、四包绑定 session、五个 POST 路由与独立 `fixed_scene_v2` 能推进普通 World Step、解释行动或等待并按视角下钻 M2—M7 证据；Owner Acceptance Playground 继续保留 2026-08-07 Step 0—35 首错回放，当前 live parent source 则已绑定通过验收的 `CALIBRATION_ONLY` overlay。独立八人运行到 absolute Step 100 时 8/8 存活并通过 26/26 Owner 预注册门槛；holdout 未读取或执行。public 不先构造 audit payload，adapter/certificate/recognizer/UI 都无写权；72 人、Railway、production identity、Godot production、group/leadership/religion/sacred authority 与产品参数晋级均未授权。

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

启动当前 parent v13/M8-v2 本地 public 八人判断页面：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.resident_game_session:create_resident_public_service --static-dir prototype/mcsk_game_ui/fixed_scene_v2/static
```

self(p003) 与 audit 必须分别显式改用 `create_resident_self_p003_service` 或 `create_resident_audit_service`，并让 URL hash 与 factory 对应；浏览器不能把 public factory 提权。v2 session 最多 8 个、idle 1,800 秒、step 间隔 2 秒、每 session 20 World Steps。create/resume/step/evidence 都重复 exact view/scope/grant/source/four-pack binding，只有 `POST .../steps` 能推进一个 World Step。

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
python -B -m unittest discover -s prototype/mcsk_ecosystem/tests -t prototype/mcsk_ecosystem -p "test_resident_*.py" -v
python -B -m prototype.mcsk_ecosystem.mcsk_ecosystem.resident_acceptance_audit --max-step 100 --apply-owner-thresholds
python -B prototype/mcsk_ecosystem/run.py verify quick
python -B prototype/mcsk_ecosystem/run.py verify full
node --check prototype/mcsk_game_ui/archive/observer_v1/static/app.js
node --check prototype/mcsk_game_ui/fixed_scene_v1/static/app.js
node --check prototype/mcsk_game_ui/fixed_scene_v2/static/app.js
python -B -m unittest discover -s prototype/mcsk_game_ui/fixed_scene_v2/tests -p "test_*.py" -v
```

首条命令是仓库根目录的 resident 专项入口；显式 `-t prototype/mcsk_ecosystem` 将本地包加入 discovery top-level，当前应真实收集并执行 171 项测试，其中原 145 项保持不减少，P1 预注册新增 26 项。`tests/__init__.py` 只让 discovery 起点可导入，不注入路径或隐藏失败。

第二条命令同样从仓库根运行；它只读测量当前 parent-v13 calibration，并应用 Owner 已确认的九类量化门槛，同时固定核对 Step 12 snapshot-resume、same-seed、final replay、event→state lineage、全资源守恒和逐人终态。`--mode HOLDOUT_ACCEPTANCE` 默认 fail closed，只有 calibration 冻结并取得单独授权后才能同时传入 `--authorize-holdout`；当前没有该授权，不要为观察结果提前打开 holdout。

`verify full` 还会运行 narrative MVP、M runtime 与历史 MCSK/Pilot 回归。

Packet 3A M3A 最终收据（2026-08-05）：专项 17/17、quick 348/348 + 22/22 + 6/6、full 22/22 suites、E01—E15 15/15、代码索引 33 indexed / 45 skipped / 0 warnings。该收据只证明 Python reference/evaluation；参数仍是 calibration/holdout 状态，M4 未获授权。

Packet 3B M3B 最终收据（2026-08-05）：新增专项 15/15、聚焦回归 69/69、ecosystem 全量 363/363、quick 363/363 + 22/22 + 6/6、E01—E15 正式重建与 status 15/15。full 为 21/22 suites，唯一失败是历史 Pilot-05 dirty-worktree scope gate 对同一 active REQ 尚未提交 tracked 结果的拒绝，不是 M3B 机制或回归失败。该收据只证明 Python reference/evaluation；参数仍是 calibration/holdout 状态，M4 未获授权。

Packet 4A M4A 最终收据（2026-08-05）：专项 28/28、M2—M3 聚焦 48/48、World Step/movement/core/旧 live/read 聚焦 149/149、ecosystem 391/391、quick 391/391 + 22/22 + 6/6。12-step calibration golden 为 96 selections（remain 87 / consume 5 / move 4；12 player wait；NPC remain 75），holdout 仅按预注册 invariant PASS；event replay、verified snapshot、same-seed bytes 和三视角隐私均 PASS。E01—E15 正式重建/status overall PASS；索引 38/55/0 且二次生成零漂移。full 当次为 20/22：除历史 Pilot-05 dirty-worktree scope gate 外，一个可再生 `__pycache__` 触发 M runtime inventory gate；精确移除后该独立校验 160/160 PASS，只剩历史 scope gate 未关闭。参数仍是 calibration/holdout 状态，M4B 未获授权。
Packet 4B M4B 最终收据（2026-08-05）：专项 16/16、冻结 M4A 28/28、旧 E13/profile/civilization 43/43、ecosystem 407/407，E01—E15 全部 PASS。calibration/holdout 各推进 12 steps、1800 events；六名显式成人保持存活，holdout event replay 精确一致。六责任双情境单轴反事实、显式 prior 交换、显示名删除、choice-seed 排除、adult/dependent/maturity 分区、same-seed bytes、verified snapshot continuation 均 PASS。参数仍是 `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`；M5、学习、关系、暴力、群体和公开 read/API/UI 未获授权。

Packet 5 M5 最终收据（2026-08-05）：专项 10/10、resident 全组 102/102、legacy memory/civilization 21/21、ecosystem 417/417；同次隔离实验重建 E01—E15 全部 PASS。calibration/holdout 均实际推进完整 16-step 预注册窗口，分别产生 2534/2537 events；同场可见 demonstration 与远程伪造拒绝、同压力不同来源的 naturalistic/symbolic 分叉、有来源规则改变下一次实际选择、unsigned/unobserved/common-root/unavailable-capability/source-ablation 负向对照、失败多分支、supersede/forget event replay 与 verified snapshot continuation 均 PASS。参数仍是 `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`；该收据的历史 stop 位于 M6 之前。

Packet 6 M6 最终收据（2026-08-05）：专项 9/9，body/agency/adult/learning/analysis/read 相关回归 53/53（140.586s），quick 426/426 + 22/22 + 6/6，E01—E15 rebuild/status 15/15 overall PASS；full 21/22，唯一历史 Pilot05 readiness `WORKTREE-SCOPE` 例外被原样保留。六类反事实、相反领域信任、照料机会成本、失败救援、误归因纠正、衰减/迟滞/修复、privacy/source lineage、无人观察无公开声誉、recognizer on/off 零写入、same-seed bytes、event replay 与 verified snapshot continuation 均已验证；求助、资源合作、非暴力回避与照料均进入 ordinary candidate chain，资源合作与回避均有普通 selector 实际选择/结算证据。代码索引 43/63/0 且二次生成 drift 0。参数仍是 `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`；M7A/M7B、攻击、领导、群体和公开 read/API/UI 未授权。

Packet 8 M8-v1 历史收据（2026-08-06）继续保留 config-v10/M2—M6 的聚焦 25/25、fixed_scene_v2 5/5、本地三视角与 `PASS_LOCAL_REFERENCE_ONLY` 结论；旧 receipt 不回写 M7A/M7B。

父级 v13 + M8-v2 最终收据（2026-08-06）：M7A 9/9、M7B 3/3、parent 4/4；threat/coordination/parent/read/fixture/legacy+parent session/server 联合聚焦 46/46；fixed_scene_v2 5/5 与 Node syntax/DOM harness PASS；quick 472/472 + 22/22 + frozen fixed_scene-v1 6/6；E01—E15 rebuild/status 15/15 overall PASS。full 有效 21/22，M runtime 单个缓存副产物定点清理后 independent validator 160/160，唯一剩余为历史 Pilot05 `WORKTREE-SCOPE` 对受保护 dirty worktree 的预期拒绝。索引 50/77/0、52 个生成物二次组合 hash drift 0。收据见 [parent browser receipt](../mcsk_game_ui/fixed_scene_v2/browser_receipts/RESIDENT_GAME_READ_V2_PARENT_20260806.json)；结果 `PASS_LOCAL_INTEGRATED_REFERENCE_ONLY`，未进入 72 人、Railway、Godot 或 production。

Owner Acceptance Playground 补件收据（2026-08-06）：同一 `fixed_scene_v2` 增加 2/4/8 秒、3/5/Stop、单步/重新开局、相邻 verified envelope 洞察与 21 点本地轨迹；真实 public 三步连播自动暂停、self/audit 单步合法身体差分、desktop/mobile 无横向溢出、移动控件 44 px、三视图 console warning/error=0。补件复跑 UI 5/5、quick 472/472 + 22/22 + 6/6、E01—E15 15/15 与索引 50/76/0、52 files drift 0；见 [Owner Playground receipt](../mcsk_game_ui/fixed_scene_v2/browser_receipts/RESIDENT_GAME_READ_V2_PLAYGROUND_20260806.json)。结果 `PASS_LOCAL_OWNER_ACCEPTANCE_PLAYGROUND_ONLY / READY_FOR_OWNER_REVIEW`，不是 Goal `ACCEPTED`，未进入 72 人、Railway、Godot 或 production。

2026-08-07 九项验收修复的校准前证据：最新 hard-emergency-floor 与 M8/UI exact binding 状态下，仓库根 resident 专项 145/145（581.312s）、额外 game-read-v2 13/13、fixed_scene_v2 20/20、三个 Node syntax check 及 quick `473 + 22 + 6` 全部 PASS；quick 中 E01—E15 在临时目录重建为 15/15 overall PASS。独立只读 `mcsk-resident-parent-acceptance-audit-v2` 的 same-seed、Step 12 resume、final replay、27 次 event→state lineage 与逐资源守恒均 exact，并补齐含 bootstrap 的 exact failure streak、逐人 action family/count、remain/rest、互动与学习指标；完整报告 hash 为 `3198df34255c62811c66e9df455052d3a6647934b76eb4feda742fba84714f91`。未调参基线仍在 Step 35 全员死亡。该证据关闭修复 1—4、6—9 的自动化面，不关闭第 5 项、Owner Phase 5 量化门槛、fresh desktop/mobile 视觉或最终八人 100 Step acceptance。

2026-08-11 九项验收修复最终本地收据：Owner 确认量化预注册并授权合理的 `CALIBRATION_ONLY` 微调后，parent-only overlay-v3 在不改 base/holdout/死亡规则的前提下补齐有限资源、年龄适当生存知识、庇护/热支持/恢复和长期记忆；hydration base 60 保持不变，parent effective Need/Goal 为 59。独立 `mcsk-resident-parent-acceptance-audit-v5` 运行至 absolute Step 100，8/8 存活、死亡 0、26/26 Owner 门槛 PASS；same-seed、Step 12 snapshot-backed resume、final replay、Step 1—100 lineage、逐资源守恒、逐人审计、M7B/M8/privacy/zero-write 均 exact，报告内部 hash `bc6deef8553397b886673be4e2be62435c102d41f39505c15e335fc72d6ee8c3`。仓库根 resident 145/145（376.900s）、M8 聚焦 26/26、fixed_scene_v2 20/20、三个 Node syntax、quick `473 + 22 + 6`、E01—E15 rebuild/status 15/15，以及保留原 Git 历史的独立 clean clone `verify full` 22/22（726.8s）全部 PASS；full 日志 SHA-256 为 `310e45f8084537414fd8a8179a2201b8c4a161047a3f532a817f429c5fa6da43`。experiment code hash `e0d8a0edb9a85d1e8806b9f044304f0a7ac758215e9a2692c986ce18f70c5781`、index hash `4221579510cc29832c1a77e7c5279c9cc0accc595966efbb646bd2f8e03c30ee`。repository-local code-indexer 最终为 54 indexed / 71 skipped / 0 warnings，连续二次生成 drift 0。holdout 未读取或执行，视觉仍 `PROVISIONAL`，本收据不是产品参数、72 人、Railway 或 Godot production 接受。

2026-08-12 Goal 1/P1 最终本地收据：精确 opt-in `config-v14/state-v14/event-v12` 信息谱系 reference 已通过 P1 26/26、仓库根 resident 171/171、旧聚焦 65/65、World Step 33/33、M8/session/server 26/26；完整 replay、中途 snapshot、RunArchive checkpoint、event→state、三视图隐私与 zero-write 均 exact。repository-local code-indexer 连续两次为 55 indexed / 75 skipped / 0 warnings，119 个生成文件组合 hash `844823ba8fe4b04fa8bf59df494dfa9f711b64679cca27d640d5c41cbf40f953` 且 drift 0；合同、REQ、foundation strict/outer、链接、空白、Git 与保护锚点全部通过。结果为 `P1_REFERENCE_ONLY / P1_VERIFIED`；P2—P7、Goal 2、selector、fixture、参数、结果、UI、M8-v2 与 production 未生成、未启动、未授权。

2026-08-12 Goal 1/P1 当前实验证据重建收据：重建前 `experiments status` 以 exit 1 正确拒绝旧 E01 `code_hash=e0d8a0edb9a85d1e8806b9f044304f0a7ac758215e9a2692c986ce18f70c5781` 与当前源码不一致；该旧指纹、旧 `index_hash=4221579510cc29832c1a77e7c5279c9cc0accc595966efbb646bd2f8e03c30ee` 和 `2026-08-11` 结论继续保留为历史证据。冻结当前 `148` 个输入后，quick 为 `499 + 22 + 6`、正式 E01—E15 rebuild/status 为 `15/15 PASS`；`15` 个主归档和 `18` 个 variants 共 `33/33` manifest 均绑定当前 `code_hash=abc68c1bc0126d8d79636bc6167ff1c71c46ebb3e55b2c0a6536a59c0a475495`，新 `index_hash=429c0956e7530c8d02886e8b8325009e4fd6018ab45eb23a1b706cf22f5828bc`。同字节、保留历史的独立 clean clone 通过 `verify full 22/22`，运行前后 clean，日志 SHA-256 为 `7b35632e53e7f15b00e58fcef5815b2687bcc6bd851dab36748c93d80acc1d5d`；随后 P1 精确复跑 `26/26 PASS`（123.478s），仓库根 resident `171/171 PASS`（461.203s）。repository-local code-indexer 连续两次为 `55 indexed / 75 skipped / 0 warnings`，121 个生成文件组合 SHA-256 `a5a48f8d10cd07879b6dfc9bd5c7bd724bbc2950eef3389e23673e917e7314f3` 且 drift 0。共享工作区未 stage、commit、stash、clean 或回退。本收据只刷新 P1 当前实验对应，不改变 fixture、参数、UI、M8-v2、REQ-20260804、旧结论或 P2—P7 授权状态。

## 已实现的纵向能力

- Packet 4A 的 config-v7/state-v7/event-v5/evidence projection v4 只使用显式 M4A integration/agency packs；Need/Goal/knowledge/feasibility/comparison 都是 actor-private reducer state，比较先硬约束再情境偏序，保留未选原因，随机只处理 source-backed frontier 未决。独立 v7 reference live factory 不接公开 service/UI。
- Packet 4B 的 config-v8/state-v8/event-v6/evidence projection v5 只使用显式 adult integration/personality/rule packs；成人先验不从 ID、职业、显示名或 legacy choice seed 派生，RuleSeed 带来源/置信/适用域且生命周期冻结。只有 callable rule 投影到 M4A，personality assessment 无 action/candidate 创建权，独立 v8 reference fixture 不接公开 service/UI。
- Packet 5 的 config-v9/state-v9/event-v7/evidence projection v6 只使用显式 learning integration/source/memory/update packs；来源以 direct outcome、visible demonstration、sourced record 和 M4B import 分区，root 去重与 actor-private visibility fail closed。active/applicable/retrieved rule 才投影到冻结 M4A，lifecycle history 不删除，独立 v9 reference fixture 不接公开 service/UI。
- Packet 6 的 config-v10/state-v10/event-v8 保存 source-bound actor-private directed/domain relation edge 与照料成本；standalone v11 M7A 和 v12 M7B 分别保存威胁后果与逐人协调证据；parent v13 只经显式、source-bound、zero-authority adapter 合并两者。P1 v14 在 exact parent 上追加独立信息谱系状态和三视图，但不接 selector 或 M8-v2。M8-v2 `mcsk-game-read-v2` 仍只通过原 exact serializer 投影给本地八人 session/UI，不新增 selector、authority 或结算捷径。
- `mcsk-game-read-v2` 的 public/self/audit payload 分别构造；evidence page 使用 raw-sequence cursor 和 canonical page hash。缺 binding、错 owner、错 variant、public claim truth promotion、audit payload leakage、stale step 或 payload-negative 均 fail closed。
- Packet 3B 的 config-v6/state-v6/event-v4/evidence projection v3 只使用显式 body/ecology calibration/holdout packs；地点热暴露、住所容量、有限 food/water/fuel、可达采集、路线搬运、recipe、风险、损失、七类资源账本、snapshot/replay 和零越界写入已由专项 fixtures 覆盖。v6 fixture driver 是测试输入，不是 Need/Goal/selector。
- Packet 3A 的 config-v5/state-v5/event-v3 只使用显式 calibration/holdout packs；逐 actor 身体通道、逐来源 delta、capability vector、actual consume/rest/warm/cool/basic-care、controlled injury、recovery/death、snapshot/replay 和 evidence projection v2 已由专项 fixtures 覆盖。v5 fixture driver 是测试输入，不是 Need/Goal/selector。
- Packet 2 的 `mcsk-resident-action-empty-v1` fixture 使用 config-v4/state-v4/event-v2 建立空居民行动基础；event evidence type 由 kind 唯一推导，参数包只登记 identity/lifecycle/source/hash，不包含实际值，缺失或未接受的 pack 无默认 fallback。
- `mcsk-resident-action-evidence-v1` 是无 HTTP 路由的内部纯投影：public 在交付前移除 private/audit，self 只读本 actor 私有记录，audit 保留 type/owner/source/time；缺 view/scope/grant/source 或来源不一致时 fail closed，inference/recognizer 切换不改变 ledger 或 state hash。
- config-v3 的一个 tick 就是一个全员 World Step：居民基于共同快照准备，单一 resolver 统一裁决，所有 settlement 完成后才发布事实。
- v3 普通边工作量默认为 100，`mobility_u64` 每点折算 50；`pending_move`、`move_progressed`、`move_paused`、`move_cancelled` 和进度版 `actor_moved` 可 replay、Audit 和 snapshot resume。单步最多进入一个相邻节点，溢出不结转。
- `mcsk-game-read-v1` 一次返回唯一 `current_scene_id`、typed exits、alive-only occupants、物品持有/保管、公开行动与表达；events 使用显式公开 allowlist 和 raw-sequence 分页，不把 private/audit 事实泄漏给游戏 UI。
- `mcsk-r4-acceptance-v1` 以 7 个 World Steps 演示 A→R1→B、两居民、一物品、50/100 慢速移动、对话暂停保留、继续到达、公开表达与 reachable/capacity-checked pickup。该交接不是双边 give/accept、产权、许可或原子交易。
- `mcsk-mine-world-v1` 使用默认 config-v3 矿区配置的 5 个地表地点、2 个内部空间、8 名居民和 12 件物品，提供独立的确定性只读回放；中文人名、地貌、建筑、地图位置和角色称谓均为 UI 表现语义，不是职业、产权、许可或连续 2D 坐标真值。
- live mine path 为每个 session 创建新的 step-zero config-v3 engine；玩家可行动时只提交 `p003` 的 `wait` 或相邻 `move`，alive-but-next-step-ineligible 或死亡后只能以 observer `wait` 让世界继续，不生成伪玩家 attempt；其余居民仍在该 World Step 当下经过普通候选与统一 resolver。版本化 session/step envelopes 不修改冻结的 `mcsk-game-read-v1` DTO。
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
- M3A—M8 参数均未进入产品接受状态。M7A/M7B 只在 standalone 与 parent local reference 中实现；group actor、领导/成员资格写权、宗教/神圣 state、仪式/合法性/秩序写权、战争/国家、疾病/传染/公共卫生/专业医疗、资源再生、完整天气/季节、作物生命周期和 72 人规模验证仍未实现或未授权。
- `fixed_scene_v2` 的 session 只存在于单进程内，限制为 8 sessions、1,800 秒 idle、20 World Steps；本地 grant metadata 不是 production authentication，browser receipt 也不证明公网隔离、Railway 或 production readiness。
- 浏览器实测覆盖本机 Chromium 桌面与 `390×844` 移动视口；不等同于跨浏览器兼容、公网部署或辅助技术认证。
