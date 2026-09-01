# REQ-20260804-resident-agency-system：居民动机、常识学习与社会秩序模型

状态：Acceptance Remediation Complete / CALIBRATION_ONLY Eight-Resident 100-Step Owner-Preregistration PASS / Holdout Unread / Core + Parent Integration Verified / UI Diagnostics Automated Verified / Visual Provisional / Product-Parameter Acceptance Not Authorized / 72-person-Railway-Godot-Production Not Authorized
负责人：Codex
最后更新：2026-08-11
当前里程碑：Nine-Issue Remediation COMPLETE / Phase 5 CALIBRATION_ONLY 100-Step PASS / Holdout Unread / Phase 6 Automated Verified / Visual Provisional
分支：`codex/REQ-20260804-resident-agency-system`

## 一句话目标

形成一套可证伪、可分阶段实现的居民行动模型：居民因生理与社会失衡产生目标，依据带来源与可信度的常识/规则/象征解释选择行动，在结果与他人示范中修正规则与信念，并由持续互动形成信任、照料、威慑、领导、公开仪式与群体协作；权威世界事实保持自然主义，合法性与秩序只从逐人响应和实际结算派生；同时精确说明当前设计与 Python 参考实现已经覆盖和尚未覆盖的部分。

## 本轮产物类型与状态

Packet 1 的主产物是 `REVIEWABLE` 状态的正式产品/系统合同；同一正文保留 current-evidence 诊断、D1—D8 决策包和技术提案附录，路线只负责后续依赖与 packet 入口。`REVIEWABLE` 不代表已批准开发、已经实现、已发布或获准进入 production。

`DECISION / COMPLETION` Owner 于 2026-08-04 显式启动的 roadmap Packet 2 已按 First Checkpoint 完成：opt-in config/state/event、reducer、内部证据投影、空行为 fixture、迁移/snapshot 测试和必要文档均已通过。当前在基础合同边界停止，不进入 M3。

`DECISION / COMPLETION` Owner 于 2026-08-04 以新 `/goal` 显式启动 roadmap Packet 3A；M3A 身体稳态参考切片已于 2026-08-05 完成实现、回归、实验重建、索引与限制记录。Packet 2 的 M2 冻结合同保持不变；本完成不进入 M3B、M4 或 production。

`DECISION / COMPLETION` Owner 于 2026-08-05 以新 `/goal` 显式启动 roadmap Packet 3B；M3B 已按 First Checkpoint 固定的守恒、版本、独占文件、切片顺序、回退和反事实完成 Python reference/evaluation 实现与验证。当前已在 M3B Stop 边界停止；不进入 M4、agency、API/UI、Godot production 或发布。

`DECISION / COMPLETION` Owner 于 2026-08-05 以新 `/goal` 显式启动 roadmap Packet 4A；M4A 已按 First Checkpoint 的接口、反事实、责任注册、实施/回退方案和 Stop 完成独立 v7 Python reference/evaluation 实现与验证。NeedSignal、Goal、主体知识候选、主体已知硬可行性、情境化偏序、必要事件/replay/tests 和 signature-only v7 reference live seam 均已关闭；当前停止，不进入 M4B、公开 read/API/UI 或任何社会层。

`DECISION / AUTHORIZATION` Owner 于 2026-08-05 以新 `/goal` 显式启动 roadmap Packet 4B。本 Packet 只授权 D3 A 六类成人个性责任、四类成人初始 rule source、events/config/tests 与冻结 M4A 的显式集成；First Checkpoint 必须先记录 legacy 表示评估、迁移/兼容、新生儿边界、双情境单轴反事实和删轴条件，随后才能开始实现。M5 结果学习/规则修订、关系、暴力、群体、公开 read/API/UI 与 production 仍未授权。
`DECISION / COMPLETION` Packet 4B 已按 First Checkpoint 完成独立 v8 Python reference/evaluation 实现与验证：六责任显式 prior、四来源完整 RuleSeed、成人/依赖者分区、可调用规则到冻结 M4A 的投影、只调节估计/阈值/坚持的 personality assessment、event/reducer/snapshot/replay/tests 和 calibration/holdout 均已关闭。当前停止在 M5 之前；学习/规则修订、关系、暴力、群体、公开 read/API/UI、production 与产品接受参数仍未授权。

`DECISION / AUTHORIZATION` Owner 于 2026-08-05 以 roadmap Packet 5 的完整 `/goal` 显式启动 M5。本 Packet 只授权本人实际结果、本人实际取得的他人示范、本人实际接触的有来源表达/记录、共同根来源去重、规则/信念形成与 lifecycle，以及对下一次冻结 M4A 候选的有来源贡献；不授权关系、照料、承诺、仪式协调、宗教组织、暴力、领导、群体、开放式 LLM 学习、公开 read/API/UI 或 production。First Checkpoint 已完成 legacy/M4 只读核对并在下文预注册迁移、参数包、对照、消融、写入范围和验证顺序；实现只能在该记录之后开始。

`DECISION / COMPLETION` Packet 5 已按 First Checkpoint 完成独立 v9 Python reference/evaluation 实现与验证：v8 RuleSeed 显式导入、本人 direct outcome、本人可见 demonstration、本人可访问 sourced record、root-source 去重、naturalistic rule/symbolic belief 共责、append-only active/suppressed/superseded/forgotten lifecycle、到冻结 M4A 的窄投影、failure 多分支、source ablation、event replay 与 verified snapshot continuation 均已关闭。有来源规则已对下一次实际选择产生可消融贡献；未观察者、共同源、不可用能力、跨主体私意和象征物理效果均零泄漏。当前停止在 M6 之前；关系、社会层、公开 read/API/UI、production 与产品接受参数未授权。

`DECISION / AUTHORIZATION` Owner 于 2026-08-05 以 roadmap Packet 6 的完整 `/goal` 显式启动 M6。本 Packet 只授权 actor→actor、分领域、有来源的非暴力关系证据，照料/求助/合作/回避候选，有真实时间/物资/能力/风险/机会成本的基础照料，关系更新/衰减/迟滞、六类反事实、fixtures/tests 与 read-contract draft；不授权攻击、威胁/强制、领导、group state、仪式协调、公开 read/API/UI 或 production。

`DECISION / CHECKPOINT` Packet 6 First Checkpoint 已完成 diagnosis §6.8、roadmap M6、M3A—M5 contracts、K1 §7、K2 §4、framework §7 与 `analysis.py` care confidence boundary 的只读冻结；下文已预注册关系维度、事实/观察/归因/声誉分区、照料动作成本、D7 packs/partitions、六类反事实、写入/只读范围、隐私、验证顺序与版本隔离回退。44 项上游只读基线测试 PASS；无实现级外部 blocker。运行时代码尚未在本 checkpoint 修改，实现只能在本记录之后按 `relation event → care candidate → outcome attribution → reputation projection` 逐层进入。

`DECISION / COMPLETION` Packet 6 已在 First Checkpoint 之后完成独立 v10 Python reference/evaluation 实现与验证：actor-private source→attribution→directed/domain edge→decay/hysteresis，照料/定向求助/具体物资合作/非暴力回避进入冻结 M4A 普通候选链，`resident_care_settled` 结算真实物资、疲劳、风险与机会成本，误归因纠正和 audience-scoped read-only reputation draft 均保持事实/相信/隐私分区。专项 9/9、相关回归 53/53、quick 426/426 + 22/22 + 6/6、E01—E15 rebuild/status 全部 PASS；full 21/22，唯一历史 `pilot05-readiness-unittest` 因受保护 dirty worktree 的 `WORKTREE-SCOPE` gate 拒绝，不是 M6 机制失败。当前 Stop 成立；M7A 与 M7B 仅拆分为后续独立 Goal，均未授权。

`DECISION / AUTHORIZATION` Owner 于 2026-08-06 以 roadmap Packet 8 的完整 `/goal` 显式启动 read-v2、service adapter、独立 UI、4—8 人联合 fixture/session、tests/browser receipts 与文档。本 Goal 只消费已经冻结的 M2—M6/config-v4—v10 权威事实和 evidence projection v1—v7 responsibility，不回改上游 selector、身体、生态、成人先验、学习或关系算法；M7A/M7B 仍未授权，因此攻击/威胁/强制、提案→逐人响应→共同投入、仪式协调、领导、group state 与合法性/秩序正向证书不得由本包补写。D8 的象征信念、公开主张、逐人见证与 recognizer 边界可被读取；缺少 M7B 父链的“仪式证据”只能返回具名 `UNKNOWN/REDACTED / NOT_AUTHORIZED`，不能用 UI 文案冒充已发生仪式。

`DECISION / CHECKPOINT` Packet 8 First Checkpoint 已完成只读核对并在下文冻结 `mcsk-game-read-v2` 三视角、source/grant/pack 绑定、严格服务端与浏览器 validator、8 人联合 gate、独占文件、回退、桌面/移动收据和旧 v1 回归计划。只读基线为 game-read/live-session/server/resident-action-read/M6 relation 72/72 PASS，fixed-scene 6/6 PASS，`node --check` PASS。另以冻结 calibration v10 普通推进 20 World Steps 得到 2,989 events、8 人关系边仍为空，证明联合 fixture 必须显式提供已登记来源/场景，不能把 actor ID、UI 标签或空关系运行当作关系/仪式证据。无实现级 blocker；运行时代码在本 checkpoint 写回前未为 Packet 8 修改。

`DECISION / COMPLETION` Packet 8 已在 First Checkpoint 之后完成独立本地 M8 reference/evaluation 集成：新增 source-bound 八人 calibration fixture、四包及隔离 holdout proposal、`mcsk-game-read-v2` exact public/self(p003)/audit serializers、session/service adapter、五个具名 POST 路由与独立 `fixed_scene_v2`。public 不先生成 audit payload 再遮罩；self 只读 p003；audit 保留 type/owner/source/tick；事实、私意、主张/信念、只读推断和 `UNKNOWN/REDACTED` 分区保持不混写。J01—J04、claim truth-promotion 拒绝、未观察负向 owner 隔离、raw-sequence pagination/canonical hash、payload negative、view-only hash 零差异及桌面/移动真实浏览器 gate 均通过。聚焦 25/25、fixed_scene_v2 5/5、quick 451/451 + 22/22 + fixed_scene-v1 6/6、E01—E15 rebuild/status 15/15 overall PASS；full 21/22 唯一为历史 Pilot05 `WORKTREE-SCOPE` 对受保护 dirty worktree 的拒绝。code-indexer 为 46 indexed / 70 skipped / 0 warnings，52 个生成物二次 hash drift 0。当前 Stop 成立；授权映射仍未关闭，本 Goal 不进入 72 人、Railway、production、M7A 或 M7B。

`DECISION / AUTHORIZATION` Owner 于 2026-08-06 显式启动父任务集成验收：在不 reset、stash、清理、覆盖或写入两个隔离 worktree 的前提下，把 main 的 M2—M6/M8 与 M7A、M7B 语义合并为新的 opt-in 父版本；重新验证 M7A→M7B→M8 的同轨 evidence lineage、三视角隐私、fixed_scene_v2、replay/snapshot/守恒/消融与全套治理收据。该授权只允许 `INTEGRATED_REFERENCE_VERIFIED` 候选，不授权 72 人、Railway、Godot、production 或产品参数提升。

`DECISION / CHECKPOINT` 父任务 First Checkpoint 已严格只读完成。共同 M6 捕获提交、main/M7A/M7B dirty/untracked 文件、正式合同、专项测试、真实 semantic diff、版本/event/read 冲突与逐文件 ownership 已在下节冻结；checkpoint 前未修改 runtime、UI、docs、results 或任一隔离 worktree。无外部 blocker，但 M7A/M7B 的冲突版本不能直接复制或 cherry-pick，必须按 `版本合同 → event ownership/adapter → settlement → evidence projection → read-v2 → UI` 逐层语义合并。

`DECISION / COMPLETION` 父任务已完成 v11 M7A、重编号 v12 M7B 与 v13/M8-v2 的语义合并和本地验收。standalone v11/v12 保持独立；v13 以内容 hash 绑定两份合同，唯一 `mcsk-m7a-to-m7b-evidence-adapter-v1` 只接受公开、已结算、observer/party 可见的 event-v11 contact/response，私有/旧版本/跨 owner 输入 fail closed。当前具名 read-v2 factory、session 与 fixed_scene_v2 默认使用 parent v13；legacy config-v10/M8-v1、game-read-v1、fixed_scene-v1 和全部历史收据继续回归。联合聚焦 46/46、UI 5/5、quick 472/472 + 22/22 + 6/6、E01—E15 15/15 与真实 public/self/audit desktop/mobile gate 均 PASS；full 有效 21/22，唯一剩余为历史 Pilot05 `WORKTREE-SCOPE`。当前 Stop 成立。

`DECISION / AUTHORIZATION` Owner 于 2026-08-06 在接受当前 Goal 前要求一个“可玩的 playground 来观看、洞察”。本补件复用现有 `fixed_scene_v2`、parent-v13/M8-v2 与八人/20-step session，不新建第二条世界线；授权仅限本地观察控制、合法视角内的变化摘要、浏览器内轨迹和验收材料。唯一世界写入口继续是原具名 `POST .../steps`；不授权玩家指定 actor intent、改 selector/settlement、命中脚本结局、72 人、Railway、Godot、production identity 或参数提升。

`DECISION / CHECKPOINT` Playground T0 已只读冻结：仓库 HEAD `41a1cdc2bb49c1edad588b8cdc3744ec78c8bf08`；既有 181 个 dirty/untracked 路径、staged=0 与两个隔离 M7 worktree 保持不变。页面基线是 `fixed_scene_v2` 的 public/self(p003)/audit 三个单 grant factory，现有单步、固定 2 秒连续推进、暂停/恢复、居民 inspector、timeline/evidence detail 与 desktop/mobile parent receipt。补件只改 `fixed_scene_v2` 页面/测试及必要 REQ/docs/index/receipt；服务端 read/session schema、v1 页面、parent runtime、实验语义与历史 receipt 保持冻结。

`DECISION / COMPLETION` Owner Acceptance Playground 补件已完成并停在 Owner 试玩入口：`fixed_scene_v2` 新增 2/4/8 秒观看、3/5/Stop 短程连播、单步/重新开局，以及由相邻 verified envelope 派生的动作/位置/账本/身体/evidence partition 洞察和 21 点本标签页轨迹；未新增 backend route、actor intent 或第二条 runtime。真实浏览器 public 以 2 秒连播 3 步后自动暂停于 step 8，self/audit 各推进至 step 6 并显示合法身体差分；三视图 desktop/mobile 无横向溢出，移动分段控件 44 px，warning/error console 为 0。fixed_scene-v2 5/5、quick 472/472 + 22/22 + 6/6、E01—E15 rebuild/status 15/15 overall PASS；code-indexer 50/76/0、52 生成物二次 drift 0，`git diff --check` PASS。最终 dirty 状态为 174 个已登记 runtime/tests/results/docs/index/REQ/UI/process-insight 路径、staged=0；两个隔离 M7 worktree 的 HEAD/分支保持不变。独立脱敏收据为 `RESIDENT_GAME_READ_V2_PLAYGROUND_20260806.json`，结果 `PASS_LOCAL_OWNER_ACCEPTANCE_PLAYGROUND_ONLY`。这只表示 `READY_FOR_OWNER_REVIEW`；Owner 尚未接受 Goal，72 人/Railway/Godot/production 仍未授权。

`DECISION / COMPLETION` Owner 在试玩前报告本地服务入口 `ERR_CONNECTION_REFUSED` 并要求直接交付 HTML；因此新增 `fixed_scene_v2/OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html`。该单文件不需要端口、服务进程、网络或外部资源，内嵌由当前 `ResidentGameService(view=audit, lineage=parent-v13)` 确定性生成并压缩的 Step 5—20 共 16 帧，保留 2/4/8 秒、3/5/到末尾、单步、重来、选人、相邻帧洞察、资源摘要与轨迹跳转。它是只读 captured audit replay，不新增 runtime、route 或写权限，也不把离线播放冒充 live simulation、真实浏览器 `file://` gate、Goal 接受、72 人、Railway、Godot 或 production 证据。

`DECISION / CHECKPOINT` Owner 对首版离线页给出“节点太少、全是英文、游戏化不足”三项真实体验反馈。本轮在同一单文件中把地图由占用地点列表扩为完整 10 地点连接网络，同时保留 16 个 Step 5—20 时间节点；新增地点选择/邻接信息、中文居民别名、阶段/动作/Need/Goal/资源/账本完整显示字典、角色状态面板、回合战报、图标化资源卡、选中态和空格/右方向/R 快捷键。原 16 帧 parent-v13 audit 数据、只读权限及模拟器边界未修改。Node 语法、离线 DOM 交互（10 地点/8 居民/16 回合、选地点/选居民、单步、重来、5 步连播、跳至 Step 20）、可见英文泄漏清单与外部请求检查均 PASS；该根目录单文件不在现有实验 code-hash inventory 中，因此未重建 E01—E15。自动化浏览器安全策略拒绝接管已打开的 `file://` 标签页，故本轮视觉证据明确保持 `PROVISIONAL`，等待 Owner 刷新复看；Goal 仍未接受，72 人、Railway、Godot、production 仍未授权。

`DECISION / AUTHORIZATION` Owner 在复看中文游戏化离线页后指出：第 5—20 步内各居民几乎持续重复原地观察、休整身体等相同行动，要求更长观察期，并明确询问后续步骤能否由模拟器自行计算。本轮因此授权诊断并修复阻止 parent-v13 八人夹具长程普通 World Step 的真实运行缺口，随后为 Owner 验收提供长于 20 步的权威推演入口；不得用前端随机动作、复制帧或另写简化规则冒充 Python 参考引擎计算。

`DECISION / CHECKPOINT` 长程扩展 T0 仍为仓库 HEAD `41a1cdc2bb49c1edad588b8cdc3744ec78c8bf08`、目标路径均属于既有 untracked resident-agency 工作、staged=0。只读探针确认 World Step 本身不等于固定现实秒；动作重复不仅是播放间隔问题。直接让真实 parent-v13 引擎越过 M8 冻结的 20-step Stop 后，Step 21—24 可继续结算，到 Step 25 时 p007 首次从休整/观察候选转选 `provide_basic_care`，resolver 因 `_world_step_claim_capacities()` 未为该已声明的 `resource-capacity:acct:p007:basic_care` 提供冻结容量而 fail closed。候选的 source-bound 关系证据、提供者余额、目标伤势、可行性和 conflict claim 均存在；缺口位于 resolver capacity assembly，而不是应删除该照料候选。实施顺序冻结为：先补齐照料来源容量并新增 Step-25/单步与批量等价回归，再运行更长 horizon 找出下一真实边界；现有 20-step M8 pack、具名 factory、历史 receipt 与 offline captured replay 保持原义。纯 `file://` 单文件不能执行仓库中的 Python 引擎，后续若提供真正“自行计算”必须是显式 opt-in 的本地权威运行入口并保留离线降级，不能把预生成帧标为 live。72 人、Railway、Godot、production、产品参数提升仍未授权。

`DECISION / COMPLETION` 长程权威验收补件已完成，但结果明确不支持接受 Goal。resolver 已为 `provide_basic_care` 登记与 conflict claim 完全一致的来源账户 `basic_care` 冻结容量，并以专项回归覆盖；真实 parent-v13 引擎因此越过 Step 25，按普通 World Step 从第 0 步继续计算到第 35 步全员死亡终局。8 人分别在 Step 13（2 人，致命热负荷）、Step 25（2 人，营养耗尽）、Step 27（1 人，水分耗尽）和 Step 35（3 人，水分耗尽）死亡；轨迹中存在 move/transfer/gather/consume/attack/seize/signal/rest/care 等真实结算，但未形成可持续生态。旧离线页把“最近一次公开动作”持续显示为当前动作的语义错误已修复：新 `OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html` 只显示本回合 `action_settled`，无动作与死亡显式区分，连续相同行动按区间压缩；地图补齐 11 个地点，时间轴为 Step 0—35 共 36 个权威节点。`START_OWNER_ACCEPTANCE_PLAYGROUND.cmd` 可在无端口服务条件下调用同一 Python 引擎重新计算（默认最多 Step 60，若全员死亡则提前停止）再打开 HTML；浏览器本身仍只读，不伪造 live 计算。HTML Node DOM/runtime/schema 检查、relation/care 10/10、quick 三组 overall PASS、E01—E15 正式 rebuild/status 15/15 overall PASS、repository-local code-indexer 110 indexed / 156 skipped 且二次生成 drift 0；4 条既有实验大文件缺少 `@section` 的索引警告保持透明。自动化浏览器仍受安全策略限制，视觉收据保持 `PROVISIONAL`，等待 Owner 刷新实玩。下一产品步骤应是独立授权的长程校准/生态可持续性工作，聚焦 Need→Goal→候选→资源可达性→身体衰减闭环；不能以播放器速度或前端随机化替代。72 人、Railway、Godot、production 与参数产品化仍未授权。

`DECISION / AUTHORIZATION` Owner 于 2026-08-07 以新 `/goal` 授权对长轨迹审计发现的九项问题进行实现修复、覆盖补齐、只读 UI 诊断和独立八人 100 Step 再验收，并要求使用 subagent 分工。主 Agent 保留 `engine.py`、`state.py`、共享 resident runtime、parent joint、合同、全量测试与最终证据所有权；三个 Scout 仅只读侦察，Worker D/E/F 分别限定为 M8 seed、根测试入口和 M7B fixture/tests，均被明确告知共享仓库、不得回退用户或其他 Agent 修改、不得越过授权路径。

`HISTORY / ACCEPTANCE REMEDIATION PRE-CALIBRATION CANDIDATE` 九项中的 1—4、6—9 当时已形成实现和专项反事实：dependent 保留年龄适当 M4A 生存知识且成人 prior/rule 为 0；settled seize failure 在无新证据时阻止相同重试，只有 actor 后续观察到同源公开 transfer 才恢复；致死 Need 抢占较长 Goal，且成人 persistence 不得缩短冻结 hard emergency horizon；care success/failure 都从 source 进入 `sink:consumed` 且 request-care 经普通 signal 结算；M8-v2 execution seed exact 绑定实际 config seed 并在 projection/session 前 fail closed；父轨迹包含两轮、四接收者 receive/interpret/respond/invest，certificate/recognizer 零写；仓库根 package top-level 已补齐；fixed_scene_v2 已生成 audit-only 隔离诊断预览并保持 live public/self/audit schema 不变。当时 parent fixture 从 Step 8 开始，M7B 事件计数为 2/8/8/8/8/8/2；根规定命令实际运行 `Ran 145 tests in 581.312s / OK`。当时第 5 项仍未通过：未改 calibration 的八人基线在 Step 35 全员死亡。该段只保留为进入 Phase 5 前的历史。

`EVIDENCE / FIRST WRONG NODE` 修复后 calibration 基线的死亡分布为：p002/p003 Step 13 thermal；p000/p001/p005 Step 27 hydration；p004/p006/p007 Step 35 hydration。七类资源全账户初末守恒差额均为 0；早期人工探针曾得到 Need 无候选 53.571%、资源在手未使用 75%，现仅作为审计器建立前的定位历史。p000/p001/p005 在 hydration harm horizon 3/2/1 时 Goal 已 active 且各持 water=1，但本人知识没有饮水 affordance。首错因此是 `CALIBRATION_ONLY` 内容/覆盖，不是 hydration Goal 继续被暂停，也不是可以用 UI、无限资源或死亡放宽掩盖的算法问题。

`HISTORY / READ-ONLY ACCEPTANCE AUDITOR V2`：audit-v2 当时只消费真实 parent-v13 journal/state/config 并固定返回 `MEASUREMENT_ONLY_OWNER_THRESHOLDS_NOT_APPLIED`；它不评估建议门槛、不调参、不写 UI/runtime，且 holdout 在没有显式 `authorize_holdout` 时 fail closed。v2 补齐每人 operation counts/family 与 `remain+rest` 占比，并把 failure streak 的合法恢复严格限定为本人观察到同资源进入同 source account 的公开 transfer；无关 observation 不再重置 streak，范围覆盖 parent 全 journal（含 bootstrap）。首次 UI trace-v3 反向发现 M4B 高 Goal persistence 把 M4A 的 hard emergency horizon 从 3 缩为 2；共享修复把冻结 base horizon 设为人格调节的硬下限。该版本请求 Step 100 时仍在 Step 35 全员死亡，same-seed、Step 12 resume、final replay、27 个增量 World Step 的 lineage 与守恒均 exact。v2 报告 SHA-256 `3198df34255c62811c66e9df455052d3a6647934b76eb4feda742fba84714f91`、终态 state `c82ba7dc6d65f413b62df8bbeef093ef9ccfef240055a3949c87e8c0c0a4c668`、v1 `ca978885…233f` 与更早 `084d9080…0da9` 只保留为历史基线；当前结论以 audit-v5 为准。

## 2026-08-07 Phase 5 量化预注册

状态：`OWNER CONFIRMED / EFFECTIVE / CALIBRATION_ONLY WRITE AUTHORIZED / HOLDOUT READ NOT AUTHORIZED`

以下门槛同时约束 calibration 调整和最终未污染 holdout 的独立 100 Step 验收。Owner 确认后只允许改 `CALIBRATION_ONLY` 内容，不改 `PROPOSED_FOR_HOLDOUT`、死亡规则、权威算法或脚本结果；本次确认不授权读取或执行 holdout，最终 holdout 启封仍需单独、显式授权。

| 指标 | 冻结计算口径 | Owner 确认门槛 | 校准前 audit-v2 基线 |
| --- | --- | --- | --- |
| 100 Step survivor | parent bootstrap 完成后使用独立引擎推进至 absolute World Step 100；逐人以 authoritative death/state 为准 | 8/8 存活；允许死亡 0 | `0/8`；Step 35 全员死亡，未通过 |
| 连续失败 | parent 全 journal（含 bootstrap）中同 actor、operation/signature、settled status/reason，且其间没有合同认可的新证据 | identical failure 最长 1；任意 rejection streak 最长 2 | `1 / 1`，通过 |
| Need 无候选率 | post-bootstrap actor-step 中 active Goal 没有 goal-matching、startable、non-remain candidate 的比例 | 全体 ≤10%；当 harm horizon ≤3 且具名相关资源在手或本地合法可达时为 0% | `52.2727%`；lethal `6/6` 无候选，未通过 |
| 资源在手未使用率 | active Need 的具名相关资源已在本人账户，但本步未选择可结算的相关使用/照料动作 | 全体 ≤5%；harm horizon ≤3 时为 0% | `66.6667%`；lethal `6/6` 未使用，未通过 |
| 守恒差额 | 每个 World Step 及终态，按 resource 对全部普通账户与具名 sink 做 `Σafter-Σbefore` | 每种资源、每步、终态最大绝对差额 0 | `0`，通过 |
| 动作多样性 | post-bootstrap settled ordinary operations；按 cohort 与 actor 分别计数 | cohort ≥5 个 operation family；每人 ≥2 个年龄适当 family；至少 4 人 ≥3；`remain + rest` 占比 ≤70% | cohort `5`、逐人 `1/1/1/1/2/4/2/5`、≥3 者 2 人、remain+rest `56.0811%`；部分未通过 |
| 重复动作 | 同 actor 连续 settled signature；只有所有替代均具名 blocked 才可豁免 | 非豁免同 signature actor-step 占比 ≤10% | `37.1622%`，未通过 |
| 互动触发 | bootstrap M7B 不计，只计之后 actor↔actor ordinary settled/social evidence | 至少 4 人触发；至少 2 个 interaction domain；actor-step 比例 2%—25% | 2 人、2 domains、`3.3784%`；人数未通过 |
| 学习触发 | bootstrap seed 不计，只计之后本人 direct outcome/visible demonstration/sourced record 进入 M5 | 至少 4 人触发；actor-step source 比例 5%—60% | 4 人、`53.3784%`，通过 |

`DECISION / AUTHORIZATION`：Owner 于 2026-08-07 在主 Agent 明确列出上述九项门槛并给出确认语句“确认 Phase 5 预注册门槛，授权仅修改 CALIBRATION_ONLY”后回复“按照你的推荐来”。该回复按其直接上下文记录为完整确认上述量化门槛，并且只授权修改 `CALIBRATION_ONLY` 内容/数值。授权不包含读取或执行 `PROPOSED_FOR_HOLDOUT`、污染 holdout、增加无限资源、放宽死亡、修改权威算法、写脚本剧情、用 fixture/UI 掩盖失败，亦不扩大 72 人、Railway、Godot、production 或产品参数接受范围。校准从 Step 35 失败基线的首个错误节点开始；最终 holdout 启封仍需 Owner 单独、显式授权。

`DECISION / AUTHORIZATION CLARIFICATION`：Owner 于 2026-08-11 回复“同意，就按这个做。我还授权你所有合理微调参权限”。该补充授权允许主 Agent在上述已确认门槛和边界内组合调整具名 parent-v13 `CALIBRATION_ONLY` 内容/数值，不再要求每个小数值逐项停下确认；它不改变 holdout 未授权、死亡标准、有限资源、无脚本结果、无产品参数接受、无 72 人/Railway/Godot/production 的边界。

`PREREGISTERED HOLDOUT GUARD / BEFORE CALIBRATION WRITE`：本轮不实例化、不运行 acceptance holdout。首个校准切片修改前，holdout 共用的原始 `_agency_values` 函数源码块为 11,075 字符，UTF-8 SHA-256 `1cf33d7e04dc04b9fb5ca522eb80139f6d4c2cb664b4f6b30f781535eb7ee01d`。新增饮水 affordance 必须位于独立 calibration wrapper，并且该原始函数源码 hash、`PROPOSED_FOR_HOLDOUT` 分支和 holdout seed/fixture ID 保持 exact；任何漂移立即回退该校准切片并按 blocker 处理。

`PREREGISTERED HOLDOUT GUARD / THERMAL PATH SLICE`：补避寒路径前，holdout 共用的原始 `_rule_values` 函数源码块为 2,820 字符，UTF-8 SHA-256 `18a7ae97b5d6a9f129eebcd2b3e18c9cecd9ada90fd05d58122b92f83e510035`。p002/p003 的具名相邻避寒路径只允许由 calibration rule wrapper 追加；原 `_rule_values`、holdout 分支及死亡/温度算法必须保持 exact。

`PREREGISTERED HOLDOUT GUARD / FINITE EMERGENCY WARMTH SLICE`：首个 outpost 到达反事实证明 p003 在 thermal=-99 时还缺一个可结算的具名热支持动作。修改前，holdout 共用的原始 `_body_values` 函数源码块为 618 字符，UTF-8 SHA-256 `3e43fb5accd454ac805a295cd1957367dd01dfe7484bf665e1f5837ed5291b45`。本切片只允许在 calibration body wrapper 为 p002/p003 各放入 1 单位有限 `thermal_support`，并在 calibration adult wrapper 增加仅 outpost 可调用的 source-accounted `body_warming` RuleSeed；资源必须进入 `sink:consumed`，不改 holdout、死亡阈值、环境热算法或 resolver。

最终 acceptance 还必须同时满足 same-seed exact、final replay exact、Step 12 snapshot-resume exact、event→state lineage exact、逐人身体/库存/Need/Goal/知识/候选/结算/学习/关系/死亡复核，以及 public/self/audit、certificate/recognizer 零写边界；单测变绿不构成完成。

### 2026-08-11 Phase 5 最终验收

`IMPLEMENTATION / CALIBRATION_ONLY`：parent-only overlay-v3 在不改 standalone base、`PROPOSED_FOR_HOLDOUT`、holdout seed/fixture、死亡规则或权威算法的前提下，补齐有限且扣账的 settlement/outpost food/water、有限 thermal support、年龄适当 consume/gather/warm/care 知识、具名路线/庇护/恢复/能力代价和较长学习记忆。nutrition Need/Goal 有效阈值为 51；hydration base Need/Goal 仍为 60，parent effective 值为 59，并由 base/effective refs、content hashes 与 binding hash `31be9089d70fd10f34d1e8da76c130d3ed76c226428fc1f03bb1b84a0aa78063` fail closed 绑定。没有增加无限资源、没有读取 target 私有库存、没有 actor 特判必胜路径。

`INDEPENDENT ACCEPTANCE / PASS`：命令 `python -B -m mcsk_ecosystem.resident_acceptance_audit --max-step 100 --apply-owner-thresholds` 在独立进程中运行 329.2 秒，真实达到 absolute Step 100，返回 `OWNER_PREREGISTRATION_PASS` 与 26/26 checks。完整报告内部 SHA-256 为 `bc6deef8553397b886673be4e2be62435c102d41f39505c15e335fc72d6ee8c3`，文件 SHA-256 为 `2c7167395458901568aa553096cd7ac34b35d46d3d3cd5b9d42dbec07745a82a`；config `797c286d8a24d21b246c716117dd64c82737e984e037911aea2bde06632c3a88`，终态 state `f2592e507c1d232c29a5e71d25224a91df828fbe297fa362251d57c7f162f736`，head sequence 18590，holdout accessed=`false`。

| Owner 门槛 | 最终结果 | 判定 |
| --- | --- | --- |
| 100 Step survivor | 8/8 alive；死亡 0 | PASS |
| 连续失败 | identical failure 最大 1；rejection 最大 1 | PASS |
| Need/紧迫 Goal | active Goal 无候选率 0；紧迫 Goal 暂停 0；致死相关无候选 0 | PASS |
| 资源在手未使用 | raw 10；四条 exact“先休息、下一步本人消耗 basic-care”证据抵扣；adjusted `6/173 = 3.4682%`；致死未使用 0 | PASS |
| 守恒 | Step 1—100 和终态七资源最大绝对差额 0 | PASS |
| 动作多样性 | cohort 8 类；每人 4—6 类；8 人均 ≥3；`remain+rest=52.9891%` | PASS |
| 重复动作 | 非豁免 `9/736 = 1.2228%` | PASS |
| 互动 | 7 人；care/threat-contact 两域；`39/736 = 5.2989%` | PASS |
| 学习 | 6 人；`152/736 = 20.6522%` | PASS |

四条 basic-care 抵扣链分别为 p003 Step 64→65、p000 69→70、p004 72→73、p006 88→89；每条均要求同 actor、同 injury Goal、当前 care 只因 `known_prior_rest_unmet` 阻塞、`rest_body` 完成、下一 Step 本人 basic-care startable/selected/completed，且账户从本人 `1→0` 精确转入 `sink:consumed`。任何缺字段、跨 actor/Goal、非相邻 Step、未完成休息、错误 source/sink 或账本不一致均不能抵扣。

| 居民 | 年龄边界与终态复核摘要 |
| --- | --- |
| p000 | dependent；成人 prior/rule=0；Step 1 exact consume-owned-food；alive；hydration Goal active；4 类动作 |
| p001 | dependent；成人 prior/rule=0；alive；关系证据存在但无成人知识注入；4 类动作 |
| p002 | capable；alive；成人规则与学习来源保留；5 类动作，含 ordinary care |
| p003 | capable；alive；injury Goal 因待结算 care request 具名暂停且非致死；5 类动作 |
| p004 | capable；alive；hydration active；6 类动作，含 transfer/rest/care 链 |
| p005 | capable；alive；原 Step 6—21 连续 seize failure 消失；新公开补给可恢复同 signature；6 类动作 |
| p006 | capable；alive；hydration active；5 类动作，含 exact rest→self-care 链 |
| p007 | capable；alive；hydration 抢占非致死 injury Goal；4 类动作 |

`EXACTNESS / BOUNDARIES`：independent same-seed、real Step 12 verified snapshot、snapshot-backed resume、resumed trajectory、final event replay、Step 1—100 event→state lineage、736 条 post-bootstrap actor-step decision→settlement 链与八人逐项记录均 exact。M7B 为两轮、四接收者 p000/p001/p006/p007，各 receive/interpret/respond/invest 2 次；M8 seed mismatch 在 session/projection 前 fail closed；public/self/audit privacy exact；certificate/recognizer 的 state-hash 差异为 0。

## 2026-08-07 Phase 6 只读诊断字段合同

状态：`FROZEN FOR LOCAL IMPLEMENTATION / READ-ONLY / NO CALIBRATION AUTHORITY / ISOLATED PREVIEW ONLY`

Phase 5 的 Owner 门槛未确认期间，calibration 与 holdout 继续冻结；Phase 6 只实现不依赖门槛取值的描述性诊断。只读 T0 证明 live `game_read_v2` 使用 exact-object validator，向 snapshot 直接增加字段会同时改变三视图与 M8 commitments，并不是本阶段最小增量。因此当前合同固定为新的 `mcsk-owner-acceptance-offline-trace-v3` audit-only captured projection；legacy config-v10/M8-v1 与当前 parent-v13 public/self/audit live snapshot、projection version、session/API 字段全部保持原样。诊断输入只能是已经通过 replay/source gate 的 journal、state、selected parameter pack 和事件 parent lineage，输出固定 `write_authority=false / authorization_effect=none`，不得进入 candidate、comparison、settlement、state reducer 或 acceptance PASS/FAIL。

| 诊断 | 机械触发口径 | public | self | audit |
| --- | --- | --- | --- | --- |
| `repeated_action` | 存活 actor 当前连续至少 2 次相同 settled candidate signature | live DTO 不增加字段 | live DTO 不增加字段 | trace-v3：operation/signature/count 与 world event refs |
| `held_resource_unused` | active Goal 的 selected pack 具名 material resource 在本人账户大于 0，但当前 settled action 未使用该资源；是否缺本人 affordance 由下一条单独解释 | live DTO 不增加字段 | live DTO 不增加字段 | trace-v3：八人 audit records |
| `missing_affordance` | active Goal 的 selected pack 具名 material resource 在本人账户大于 0，但本人知识/当前候选没有该 source-bound consume affordance | live DTO 不增加字段 | live DTO 不增加字段 | trace-v3 only；不得冒充本人知识 |
| `urgent_goal_paused` | Need harm horizon ≤ frozen emergency horizon，但同域 Goal 不为 active | live DTO 不增加字段 | live DTO 不增加字段 | trace-v3：八人 audit records |
| `consecutive_settle_failure` | 当前连续至少 2 次相同 signature/status/reason 且 status 非 `COMPLETED` | live DTO 不增加字段 | live DTO 不增加字段 | trace-v3：settled world facts 与合法新证据边界 |
| `ledger_imbalance` | 当前全账户逐资源总量与 `world_initialized` 初始总量差异非 0 | live DTO 不增加字段 | live DTO 不增加字段 | trace-v3：全部 actor/env/store/sink、七资源；同时显示最大绝对差额，正常为 0 |
| `death_chain` | 已有公开 `actor_died` fact | live world fact 维持原样 | live world fact 维持原样 | trace-v3：death/body transition/parent ancestry exact |

每条 alert 固定携带 kind、owner、severity、first/last step、count、summary code、合法 evidence refs 和一套 exact nullable detail fields；不使用未确认的 100 Step 预注册阈值。builder 在生成 trace 时一次性从权威输入计算并嵌入，页面只渲染，不在 JavaScript 或 HTML 中重算第二套业务口径。新增页面必须是 `OWNER_ACCEPTANCE_DIAGNOSTICS_PREVIEW_20260807.html` 隔离预览；builder 必须要求显式 template/output、拒绝 template=output、默认拒绝覆盖既有输出，并在前后核对受保护 `OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html` SHA-256 `d6d6995003c00c433d5fc28c239695c1ccf56df67e16268e3caaedf7d0dcfdf7` 不变。PC `1280×800`、Mobile `390×844`、键盘/触控、无横向溢出，以及 public/self live DTO 不出现 private diagnostic keys/actor accounts 的负向隐私均通过后，仍只可标记本地 `PROVISIONAL/READY`，不得覆盖或发布。

`EVIDENCE / PHASE 6 AUTOMATED VERIFIED` 2026-08-07 隔离预览按当时修复后的 parent-v13 重生成，SHA-256 为 `1e55318cc3d045593b6198d84f60cb1f31c292b531ce7540d38b9921027974a0`，source 为 config `1e0d63…a8491`、terminal Step 35、head sequence 5151。七类 alert 计数为 153/9/6/0/0/0/8；p004/p007 不再出现 urgent Goal paused，p005 不再出现连续 seize settle failure，每帧逐资源账本残差为 0。diagnostics 专项 15/15、fixed_scene_v2 全套 20/20 与三个 Node syntax check PASS；受保护 Owner HTML SHA-256 `d6d699…dcfdf7`、launcher SHA-256 `224152…1f2a` 及 static index/styles 均未变。该预览作为首错历史保留；当前 live source 已更新到 audit-v5 通过的 calibration。fresh desktop/mobile 视觉检查仍因 in-app browser 安全策略拒绝 `file://` 而未取得，不使用旧在线收据替代，故 UI 实现/自动化 verified、视觉仍为 `PROVISIONAL`。

## Owner Acceptance Playground Addendum

### 迭代清单

| 区域 | 分类 | 目标行为 | 权威边界 |
| --- | --- | --- | --- |
| parent-v13 / M8-v2 / 三视角 | `PRESERVE` | 原 exact binding、privacy、evidence provenance 与 20-step Stop 全部保留 | 不改服务端 schema、selector、settlement 或授权映射 |
| 地图、居民 inspector、账本、recognizer、timeline/detail | `PRESERVE` | 原内容、视觉层级与 evidence drilldown 不丢失 | UI 不补写缺失事实或私意 |
| Playground 控制台 | `ADD` | 暂停/继续、单步、观察速度、短程连播与重新开局可直接操作 | 每次推进仍只提交一个普通 World Step；速率不越过服务端 2 秒 gate |
| 洞察台 | `ADD` | 按当前合法 DTO 显示本步动作/位置/资源/身体/证据变化、所选居民轨迹与本地观察日志 | public 不推断私有动机；self 只看 p003；audit 保留 owner/source |
| 浏览器本地轨迹 | `ADD` | 仅保存本标签页已验证 session envelope 的短窗口摘要，支持对比而非伪造 replay | 不写回 journal/state，不跨进程持久化，不冒充服务端 snapshot restore |
| actor intent、脚本目标、72 人、Railway、Godot、production | `OUT_OF_SCOPE` | 不实现 | 后续必须另行明确授权 |

### 补件里程碑

- [x] T0 基线、dirty ownership、PC `1280×800` / Mobile `390×844` 与三视角矩阵冻结。
- [x] Playground 控制台、合法差异摘要与本地轨迹完成。
- [x] DOM/单元测试覆盖播放速率、短程连播、只读指纹、三视角隐私与 Stop。
- [x] focused UI、quick、E01—E15 rebuild/status、code index 与 `git diff --check` 通过或精确记录既有治理例外。
- [x] public/self/audit 的 PC/Mobile 真实浏览器回读完成，并新增独立 playground receipt；不覆盖历史 receipt。
- [x] README、M8-v2 集成文档、REQ 状态与最终验收入口同步。

### 页面迭代证据状态

当前为 `READY_FOR_OWNER_REVIEW`：parent-v13 技术基线和 Playground 补件均已完成真实浏览器 gate；当前只等待 Owner 实际试玩并决定接受、提出调整或拒绝。该状态不等于 `ACCEPTED`。

当前允许的 M7 范围仅限已验证的 local reference：v11 私人威胁/解释/回应、公开 contact、M3 身体接线、之后独立资源结算与逐人归因；v12 逐人提案/接收/解释/回应/普通动作投入/affiliation claim 和只读证书；v13 的显式零授权 adapter 与 M8-v2 三视角读取。仍禁止 group actor、领导/成员资格写权、宗教/神圣 state、仪式/合法性/秩序写权、战争/国家、报复/战斗系统扩展、作物生命周期、完整天气/昼夜/季节、疾病/传染/公共卫生/专业医疗、开放式 LLM 学习、72 人、Railway、Godot production 与 production promotion；也禁止人格/社会类型池、总 `personality score`、万能 `relationship_score`、被评价者持有的全局声誉、family/care/职业/显示标签授权、社会答案 seed、无人观察自动公开声誉，以及使用 `ACCEPTED`、legacy/default/隐式参数。M3A—M8 calibration/holdout 结果不得写成产品定值、发布或 production 事实；config-v1—v12、`mcsk-game-read-v1` 与历史归档不得改义。

D1—D8 已逐项关闭并压缩为正式合同 R1—R4；D8 只关闭自然主义事实、主体超自然信念、公开仪式和派生秩序的语义边界，不授权宗教运行实现。M3A—M8 的候选参数包继续保持 `CALIBRATION_ONLY` / `PROPOSED_FOR_HOLDOUT`。M6-v10、M7A-v11、M7B-v12 与 parent-v13 都使用责任分离、内容 hash 固定的具名合同；关系、威胁后果、逐人协调、只读证书、fixture/seed/观察窗和判定只可经各自独立 calibration/holdout 分区运行。任何产品接受值、M8 之后算法、72 人与 production authorization 仍是 D7 下的具名 `UNKNOWN` Gate。

最危险误读：把“马斯洛需求层次”直接硬编码成一条固定金字塔，把居民的超自然信念写成权威世界事实，把需要压力写成必然产生宗教，或把领导、信任、群体、暴力、祭司、神圣性、合法性、秩序当成可直接施加于世界的宏观变量，而不是由个体状态、可行行动、信息、关系记忆和结算事实逐步产生的结果。

## 已确认的 Owner 方向（DECISION）

1. 成年居民初始化时必须有可行动的先验个性与基础常识；不能要求所有人从婴儿重新成长后才具有差异。
2. 居民需要生理与心理/社会动机，并围绕一个或多个临时目标维持相对可接受的平衡状态。
3. 饥饿、冷热、伤病、衰老与死亡，以及食物、庇护、采集/生产风险，必须能够改变行动选择和可行动性。
4. 常识/规则既有预置部分，也有从观察、交流、模仿、成功与重大失败中形成或修订的部分。
5. 个性应影响合作、自利、利他、风险、暴力与学习倾向，并通过他人可观察的历史形成印象。
6. 信任、依赖、照料、威慑、威望、信誉、领导与团体行动应由个体互动与证据形成，不能由 UI 或全局标签直接宣布。
7. 本轮先完成完整诊断、统一模型、依赖路线与多个可执行 Goal 提示词包，再决定实现顺序；计划核对属于每个 Goal 的首个检查点。
8. Packet 1 总括原话：`全部采用推荐方案`。为保留逐项证据和语义差异，每轮仍只写回一个 material decision；尚未形成明确推荐或推荐语义发生变化的 Gate 不提前视为已确认。
9. D8 后续 Owner 原话：`符号崇拜->投射需求->建立稳固秩序，把这一套也调研后融入进去`；在调研汇报后确认 `可以 继续开始落地`。本次“落地”只授权把调研写入正式语义合同、支持证据、既有 roadmap 与当前 REQ，不越过已存在的 No Runtime Work/packet Goal gate。

D1—D8 的采用/拒绝方案、影响、安全默认和仍为 `UNKNOWN` 的后续 Gate 集中记录在诊断文档 §8；本 REQ 不以实现细节暗中填入实际算法或数值。

## 概念与证据 Todo

| ID | 模型域 | 必须回答的问题 | 当前标签 | 依赖 |
| --- | --- | --- | --- | --- |
| A01 | 生理稳态 | 饥饿、口渴、体温、睡眠、疲劳、疼痛、健康、伤病、衰老、死亡如何变化并限制行动？ | 已诊断：当前部分覆盖 | 无 |
| A02 | 生态与供给 | 食物、水、燃料、庇护、采集、作物生长/维护/死亡、季节与环境危险如何成为真实世界状态？ | M3B 参考切片已覆盖有限供给/庇护/可达采集/风险；作物与完整季节后置 | A01 |
| A03 | 动机与目标 | 需求失衡如何产生紧迫度、临时目标、候选计划和可结算行动；多目标如何权衡？ | M4A v7 reference 已验证并作为 M4B/M5 冻结上游 | A01～A02 |
| A04 | 个性先验 | 合作/自利/利他、风险、暴力、依恋、服从、探索、学习等倾向如何初始化、成长和保持差异？ | M4B v8 reference 已验证六责任显式 prior、双情境单轴反事实、adult/dependent 边界；M5 只消费 learning responsibility，不引入人格类型池 | A03 |
| A05 | 常识/规则 | 一条常识或自然/超自然解释包含哪些条件、符号、动作、预期结果、成本、风险、置信度、适用环境与来源？哪些必须预置？ | M5 v9 reference 已验证完整 rule/belief、来源谱系、callability、M4A 投影与 append-only lifecycle | A02～A04 |
| A06 | 学习与修订 | 亲历、观察、示范、表达、成功、失败和重大危险如何形成、强化、削弱、替换或遗忘规则？ | M5 v9 reference 已验证 direct/observed/record source、success/failure、common-root、supersede/forget 与下一次选择贡献；legacy E03/E13 保留 | A05 |
| A07 | 关系与社会记忆 | 信任、信誉、亲密/依赖、恐惧、感激、敌意、债务如何从事件更新，并影响下一次选择？ | M6-v10 已验证非暴力分领域边；M7A-v11/parent-v13 已验证 fear/grievance/obedience 的逐 owner 来源与衰减；无全局关系/声誉 state | A04～A06 |
| A08 | 威胁与暴力 | 武力能力、暴力倾向、威胁可信度、伤害记忆、安全需求、服从、反抗与资源夺取如何闭环？ | M7A-v11/parent-v13 local reference 已验证 intent→signal→interpret→response→attempt/contact→body/独立资源→observe/attribute；无战争/报复宏观变量 | A01、A04、A07 |
| A09 | 领导与群体 | 威慑、威望、信誉、能力、共识、公开仪式与承诺如何产生局部领导/合法性；群体成员资格、协作、互助与退出如何形成？ | M7B-v12/parent-v13 已验证逐人提案/回应/投入/claim 与只读领导/边界/仪式/合法性证书；无 group actor、领导或成员资格写权 | A07～A08 |
| A10 | 照料与生命周期 | 受伤/生病/幼年/老年依赖如何触发照料；照料成本、亲密关系、互惠与遗弃后果如何结算？ | 已诊断：食物照料部分覆盖；动机/病伤照料缺失 | A01、A07 |
| A11 | 统一行动函数 | 个体如何在需求、个性、规则、关系、资源、可行性和不确定性之间生成/排序候选，又不退化成万能效用分？ | 已诊断：只有事务管线；已有可证伪模型草案 | A01～A10 |
| A12 | 证据与可视化 | 哪些状态属于权威世界/私有信念/公开主张与关系/只读推断/表现层；UI 如何让人判断动机与因果而不泄露私有真值？ | M8-v2 public/self/audit exact serializers、source/grant/pack binding、M7 evidence provenance 与 desktop/mobile receipt 已验证；D8 超自然信念仍不等于世界事实 | A01～A11 |
| A13 | 验证夹具 | 用哪些最小场景分别证伪生存、学习、照料、威胁、领导/群体和符号/仪式模型；哪些指标证明“有动机”而非脚本？ | M2—M7 standalone fixtures 与 parent 八人 joint fixture 已覆盖预注册反事实、replay/privacy/守恒/read-only ablation；72 人独立 gate 未启动 | A01～A12 |

## 并行工作流与依赖

| 工作流 | 类型 | 产出 | 写权限 |
| --- | --- | --- | --- |
| W1 原始设计/理论恢复 | parallel / read-only | 需求、个性、常识、学习、关系、领导等已有设计与证据边界 | 无 |
| W2 当前运行时能力审计 | parallel / read-only | 状态、候选、生命周期、资源、学习、关系、冲突的代码级覆盖矩阵 | 无 |
| W3 实验与 UI 证据审计 | parallel / read-only | E01～E15、Pilot、K3、read model/UI 实际可证明与不可证明内容 | 无 |
| W4 统一模型与差距综合 | serial / integration | 当前覆盖率、缺口、对象/状态/事件模型、决策账本 | 由主任务独占文档 |
| W5 路线与 Goal 提示词包 | serial after W4 | 依赖 DAG、分阶段验收、每阶段 copy-ready Goal | 由主任务独占文档 |

## 必读入口

- `AGENTS.md`
- `.cursor/rules/global.md`
- `.cursor/rules/index_governance.md`
- `.cursor/rules/prototype.md`
- `.cursor/rules/auto_index/INDEX.md`
- `.cursor/rules/process_insights/index.md`
- `docs/README.md`
- `docs/theory/minimum-complete-society-kernel.md`
- `docs/theory/social-emergence-simulation-framework.md`
- `docs/theory/mcsk/README.md`
- `prototype/mcsk_ecosystem/README.md`

## 本轮交付入口

- [当前证据诊断与统一模型](../../../../docs/systems/resident-agency-system-diagnosis.md)
- [分阶段路线与 Goal 提示词包](../../../../docs/systems/resident-agency-system-roadmap.md)
- [符号意义—仪式—合法性研究证据与形式机制](../../../../docs/systems/symbolic-meaning-ritual-order-evidence.md)
- [M7A 威胁、接触与强制后果参考合同](../../../../docs/systems/resident-threat-violence-foundation.md)
- [M7B 提案、参与与只读证书参考合同](../../../../docs/systems/resident-coordination-ritual-evidence-foundation.md)
- [M7A/M7B 父级 v13 集成合同与收据](../../../../docs/systems/resident-agency-parent-integration.md)
- [M8-v2 八人 game-read-v2 集成与浏览器边界](../../../../docs/systems/resident-game-read-v2-integration.md)

## 范围

允许修改：本 REQ、`AGENTS.md`、`.cursor/rules/prototype.md`、`docs/README.md`，以及本请求新建的居民行动模型诊断/路线/支持证据文档。

不处理：运行时代码、冻结实验结果、历史归档、UI/部署、未经 Owner 确认的具体数值权重与正式 release 范围。

以上“范围”是 Packet 1 的历史边界。Packet 2、Packet 3A、Packet 3B、Packet 4A、Packet 4B、Packet 5、Packet 6 与 Packet 8 已分别完成；当前父任务只授权 M7A/M7B/M8 的联合参考集成和验收。72 人、Railway、Godot、production promotion、战争/国家/完整宗教组织与产品参数提升仍不在本 Goal。

## Parent Integration First Checkpoint：三工作区、版本谱系与语义合并边界

### 只读基线与 dirty ownership

| 载体 | branch / HEAD | 工作树事实 | 本父任务归属 |
| --- | --- | --- | --- |
| main | `codex/REQ-20260804-resident-agency-system` / `41a1cdc` | 166 个 dirty/untracked 路径；其中 78 个文件与 M6 捕获提交字节相同，69 个为 M8 文档/server/results 变化，19 个为 M8 新 read-v2/session/UI 文件 | 唯一集成 writer；保留全部既有 owner/M2—M8 内容 |
| M7A | `codex/REQ-20260804-resident-agency-system-m7a` / `de9b63d` | 五个共享核心文件有 1,454 行 semantic 增量；独占 `resident_threat.py`、fixture、test、正式合同与生成索引 | 只读来源；不得写、清理、覆盖或直接合并工作树 |
| M7B | `codex/REQ-20260804-resident-agency-system-m7b` / `de9b63d` | 五个共享核心文件有 1,315 行 semantic 增量；独占 `resident_coordination.py`、fixture、test、正式合同与生成索引 | 只读来源；不得写、清理、覆盖或直接合并工作树 |
| 共同基线 | `de9b63dd3418ee3b5e20c6462b4ef39be83f0b63` | 从 main 的 M6 dirty 状态建立的隔离捕获提交；main 的 `contracts.py/model.py/state.py/engine.py/journal.py` 当前 hash 与该提交逐文件相同 | 所有共享 core hunks 的唯一三方语义基准 |

main 中相对 M6 的独占 M8 writer 为 `server.py`、`game_read_v2.py`、`resident_joint_fixture.py`、`resident_game_session.py`、五组 ecosystem tests、`fixed_scene_v2/**`、M8 合同/入口和 E01—E15 结果。M7A/M7B 共同修改的 `contracts.py`、`model.py`、`state.py`、`engine.py`、`journal.py` 必须由 main 逐 hunk 合并。两边生成索引不逐文件合并；父任务源码收口后只由 repository-local code-indexer 全量重建。

### 冲突矩阵与冻结谱系

| 责任 | main/M8 当前 | M7A 隔离实现 | M7B 隔离实现 | 父任务决定 |
| --- | --- | --- | --- | --- |
| config/state/event | `v10/v10/v8` | `v11/v11/v9` | 冲突地同为 `v11/v11/v9` | 保留 M7A=`v11/v11/v9`；M7B 改为独立 `v12/v12/v10`；联合父版=`v13/v13/v11` |
| 进入路径 | exact v10 M6 | exact v10→M7A | exact v10→M7B | v11、v12 均从 exact v10 分叉；v13 从 exact v10 同时绑定两份内容 hash 固定合同，禁止 v11/v12 snapshot/event downcast |
| action evidence draft | M6 relation `v7-draft`；M8 game-read-v2 | M7A `v8-draft` + social-evidence-v1 | 冲突地同为 `v8-draft` | M7A 保留 v8；M7B 使用 v9；父版使用 v10，并由 read-v2 明确识别 v10/v13 两条输入 |
| M7A→M7B | 不存在 | 输出逐人 source-bound threat/coercion/obedience evidence | 非空 `m7a_evidence_event_ids` 一律拒绝 | 新增 `mcsk-m7a-to-m7b-evidence-adapter-v1`；仅 v13/event-v11、具名允许 kind、合法 owner/observer/source lineage 可通过，未知 kind/label/跨 owner 一律 fail closed |
| read-v2 | 只接受 config-v10/state-v10/event-v8，ritual/legitimacy 为 `UNAVAILABLE_NOT_AUTHORIZED` | 仅内部 threat read draft | 仅内部只读 certificates | 保留 v10 M8 路径；新增 v13 父路径，public 只见 world facts/certificates，self 只见本人私有 M7，audit 可见全 owner/type/source/tick；旧 read-v1/fixed_scene-v1 不变 |
| 世界写权限 | M2—M6 settlement | attack contact→M3 body；seizure/compliance 独立资源结算 | proposal/response/participation/certificate 零物理写入 | v13 只复用既有 settlement；adapter/certificate/recognizer/label 永无 body/resource/move/population 写权限 |

### 文件 ownership、实施顺序与停止条件

- M7A 独占来源文件复制为 main 新文件后，只做父版兼容的最小版本/adapter 改动；M7B 同理。正式合同保留 standalone 历史结论，并新增父版集成合同，不把两个隔离 REQ 直接拼成第二、第三 canonical REQ。
- shared core 只有 main 一个 writer；先合入 M7A settlement 链，再合入重编号后的 M7B evidence ports，最后新增 v13 dispatch/root/reducer。任何一步不得修改 v1—v10 构造、canonical bytes 或旧 `game-read-v1`/UI 路由。
- M8 的 `server.py`、session 和 fixed_scene_v2 在 core/replay 通过前保持原语义；随后只接 versioned v13 fixture/read DTO，不用预渲染数据或 UI 标签制造 M7 evidence。
- 第一责任层若失败即停在该层修复：版本合同 → event ownership/adapter → settlement → evidence projection → read-v2 → UI。禁止改写故事结果、固定动作脚本、放宽 validator、删除历史收据或从证书反向写世界以换取绿测。
- 若 v13 无法同时 replay 两类事件、M7A evidence 无法以合法 owner/source 接入 M7B，或 dirty ownership 与上述 hash 基线不再一致，停止为精确 blocker；不得强行宣布 `Integrated Reference Verified`。

## Parent Integration Completion：v13、M8-v2 与 Stop

### 语义合并结果

- standalone M7A 固定为 `config-v11/state-v11/event-v9/evidence-v8-draft`；standalone M7B 从冲突 v11 重编号为 `config-v12/state-v12/event-v10/evidence-v9-draft`；两者都从 exact v10 分叉且保持独立 replay/snapshot/fixture。
- parent 固定为 `config-v13/state-v13/event-v11/evidence-v10-draft`，以 `mcsk-resident-agency-parent-integration-v1` 同时记录两份 source contract 的 exact version 与 content hash。v13 reducer/dispatch 复用原责任 validator，不允许 snapshot/event downcast。
- `mcsk-m7a-to-m7b-evidence-adapter-v1` 只接受父 event-v11 中公开 settled contact/response；interpretation owner 必须是 contact observer 或 response party。适配 receipt exact 保存 source ID/kind/schema、visibility basis、canonical commitment 与 `authorization_effect=none`；private、old/unversioned、unknown、跨 owner 或 commitment 漂移均在写入前拒绝。
- M7B coordination record 对每条非空 M7A evidence 做一对一 adapter 校验；standalone v12 继续只允许空输入。certificate/recognizer/label 仍只读，不能创建 group/leader/legitimacy/religion/sacred/war state，也不能写身体、资源、移动或人口。

### M8-v2、UI 与版本兼容

- legacy `mcsk-resident-game-read-v2-integration-v1`、config-v10 fixture/session/serializer tests 与旧 browser receipt 原样保留；新的 `...integration-v2` 与四个 v2 packs 只绑定 parent v13。
- 三个具名 public/self(p003)/audit factory 默认 parent-v13；direct class legacy default 保持 config-v10，避免静默改变旧调用。read-v2 exact validator 明确允许两条 lineage，并拒绝 v1/v2 pack 交叉绑定。
- public 只见 safe public M7 consequence/certificate summary；self 只增加 p003 私有 M7A/M7B；audit 保留全 owner/type/scope/phase/source/tick 与 adapter lineage。relation/threat-contact/coordination/ritual/legitimacy/order 为只读可用，religion/sacred 未授权，八个 recognizer 全部 `write_authority=false`。
- fixed_scene_v2 显示 parent version lineage、M7A/M7B sections 与 evidence provenance；选人、暂停、动画、recognizer rename/hide、drawer review 均不改变 source/state hash。

### 验证与停止

| Gate | 当前证据 |
| --- | --- |
| Standalone / parent core | M7A 9/9、M7B 3/3、parent adapter/replay 4/4 PASS |
| 联合集成聚焦 | threat、coordination、parent、read contract/privacy/parent、fixture、legacy/parent session、server 46/46 PASS |
| UI | fixed_scene_v2 5/5、Node syntax 与 DOM harness PASS |
| quick | ecosystem 472/472、observer-v1 22/22、fixed_scene-v1 6/6 PASS |
| experiments | E01—E15 正式 rebuild 与随后只读 status 均为 15/15 overall PASS |
| full | 有效 21/22；M runtime 单个可再生 `__pycache__` 已定点清理并由 independent validator 160/160 复验；唯一剩余为历史 Pilot05 `WORKTREE-SCOPE` 对受保护 dirty worktree 的预期拒绝 |
| browser | `RESIDENT_GAME_READ_V2_PARENT_20260806.json` = `PASS_LOCAL_INTEGRATED_REFERENCE_ONLY`；public/self/audit、desktop `1280×800`、mobile `390×844` 无 overflow 或 console warning/error；一次 step 5→6，view-only hash 零差异 |
| index | repository-local code-indexer 50 indexed / 77 skipped / 0 warnings；52 个生成物二次组合 SHA-256 `8c3d6fc3145c7dd032c12666b381073ffbe96c25983c0df9528b6ec1b7dd9cc0`，drift 0 |

父任务 Stop 已达到。两个隔离 worktree 保持只读，未 reset、stash、清理、覆盖、stage、commit 或 push。本完成不关闭 72 人、Railway、Godot、production identity/deployment、产品参数接受、group/leadership/religion/sacred/war authorization mapping。

## Packet 8 First Checkpoint：game-read-v2、联合矿镇与判断界面

### 授权、代次解释与只读基线

- `DECISION` 本 Goal 授权 roadmap Packet 8 的 4—8 人参考集成；首个联合世界固定为 8 名 actor，满足 D5 A 的小联合范围。它不是 72 人 K3 压力扩展，也不以命中 K3 六条纸面路径作为成功条件或调参目标。
- `DECISION` 本节所说“M2—M7 冻结 DTO”按已实现 evidence projection 代次读取：M2=`evidence-v1`、M3A=`v2`、M3B=`v3`、M4A=`v4`、M4B=`v5`、M5=`v6`、M6 relation draft=`v7-draft`。它不表示 roadmap 的 M7A/M7B 已实现或获授权。
- `CURRENT_EVIDENCE` `resident_action_read.py` 只执行 config-v4—v7 的 v1—v4 projection；config-v8/v9 的 projection identifiers 只有冻结合同，config-v10 只有 `build_relation_read_projection()` 的 audience-scoped draft。Packet 8 必须新建组合 read adapter，不能扩义旧 adapter 或把完整 v10 state 直接序列化给浏览器。
- `CURRENT_EVIDENCE` `game_read.py` 与 `fixed_scene_v1` 严格冻结在 config-v3/state-v3/event-v1、`mcsk-game-read-v1` 和 `mcsk-game-projection-v1`；旧 snapshot/events、raw-sequence pagination、live session envelopes、静态 UI 与历史 receipts 保持原语义和回归入口。
- `BASELINE` 2026-08-06 只读运行 `test_game_read_projection/events/server`、`test_live_mine_world/session/session_server`、`test_resident_action_read` 与 `test_resident_relation_contract` 共 72 tests，72/72 PASS；Node syntax 与 fixed-scene DOM/CSS/README 六项为 6/6 PASS。负向注入投影错误导致 session faulted 的两段日志是预期用例，不是失败。

### `mcsk-game-read-v2` 请求、source、grant 与 pack 绑定

纯 adapter 输入固定为 exact `mcsk-game-read-view-request-v2`，字段只能是：

```text
schema_version
view
actor_scope
authorization
source
approved_pack_refs
```

- `view` 只允许 `public | self | audit`；`public→actor_scope=public`、`self→一个现有 actor_id`、`audit→actor_scope=all`。
- `authorization` exact fields 为 `schema_version / authorization_id / view / actor_scope / grant_source`。adapter 只消费外层 service 已验证 grant，不认证用户、不签发 grant；view/scope 任一不一致即拒绝。
- `source` exact fields 为 `config_hash / head_sequence / head_event_id / head_event_hash / state_hash`。它必须与同一可 replay event prefix、config 和 reducer state 同时一致；缺 source、stale/mixed source、伪 hash 或跨 run source 均 fail closed。
- `approved_pack_refs` 必须精确覆盖本次 execution binding 要求的 M8 四种 pack，并逐项匹配 `pack_kind / pack_id / pack_version / packet_id / status / content_sha256`。这里的“approved”只表示该 calibration 或 proposed-holdout execution 已显式绑定，不把状态提升为产品 `ACCEPTED`。
- exact fields、canonical non-empty ID、JSON-safe integer、lowercase SHA-256、唯一列表、已知 enum 和无额外字段在任何投影计算前验证；没有 legacy/default/零值/区间中点 fallback。

### 三视角 snapshot DTO

顶层 exact fields 冻结为：

```text
schema_version = mcsk-game-read-v2
projection_version = mcsk-game-projection-v2
run_id
view
actor_scope
authorization_id
approved_pack_refs
source
as_of_world_step
world
residents
evidence_index
recognizers
```

`world` exact fields 为 `selected_scene_id / scenes / public_actions / resource_ledger / public_claims`；它只含当前视角获准的 settled projection，不等于把 audit world state 全量公开。`residents[]` 的公共外壳 exact fields 为 `actor_id / display_name / alive / stage / current_scene_id / public_action / explanation`，其中 `explanation` 必须是以下三种互斥 variant 之一：

| Variant | exact 责任 | 强制边界 |
| --- | --- | --- |
| `mcsk-resident-explanation-public-v1` | `schema_version / actor_id / action_or_wait / settlement / why_status / public_evidence_refs` | 不存在 body/Need/Goal/candidate/rule/belief/relation/private payload 字段；动机不可公开时 `why_status=UNKNOWN_REDACTED` |
| `mcsk-resident-explanation-self-v1` | public 字段 + `body / needs / goals / candidates / selected / unselected / knowledge / beliefs / relations / private_evidence_refs` | 只能出现在唯一 `actor_id==actor_scope` 的 resident；其他人仍用 public variant |
| `mcsk-resident-explanation-audit-v1` | self 字段 + `owner_actor_id / causal_chain / audit_evidence_refs / unknowns` | audit 可覆盖全部 actor，但每个值仍保留 owner/type/source/tick；未知值不得由全局状态猜写 |

`action_or_wait` 必须直接来自本轮 `candidate_selected → action_attempted → action_settled` 或具名 remain 链；`unselected` 只消费 `known_blocked:* / dominated:* / unresolved_tie_break` 等冻结上游原因。字段缺失回到 contract/adapter 修复，前端不得从 operation、结果、地点、动画或角色称谓推测 Goal/动机。

### evidence pagination、detail 与语义分区

同一 view request/source 绑定三个纯读取结果：snapshot、raw-sequence evidence page 与单 evidence detail。page exact fields 为 `schema_version / projection_version / run_id / view / actor_scope / authorization_id / source / after_sequence / next_sequence / head_sequence / head_world_step / head_state_hash / has_more / page_hash / records`；cursor 允许因不可见事件产生间隔，但必须严格前进，`has_more` 必须精确等于 `next_sequence < head_sequence`，整页 canonical hash 校验通过后才可提交。

records 不共享一份 audit payload 后再遮罩，而是服务端分别构造 exact variant：

| evidence variant | 可含字段 | 禁止内容 |
| --- | --- | --- |
| `mcsk-evidence-public-v1` | ID/sequence/tick/kind/semantic partition/source IDs/payload hash/public summary | 无 owner-private detail、raw payload 或 audit-only parents |
| `mcsk-evidence-self-v1` | public 元数据 + matching owner/self detail | 非 actor_scope 私意、他人 belief/rule/relation/observation |
| `mcsk-evidence-audit-v1` | scope/owner/type/phase/source/time/raw payload 与 payload hash | 无来源推断、把 claim/belief 写成 world fact |
| `mcsk-evidence-inference-v1` | recognizer ID/source IDs/statement/`write_authority=false` | reducer/state/selector/pack feedback |
| `mcsk-evidence-unknown-redacted-v1` | reason code、requested partition、可公开 source commitment | 猜测内容、隐藏 audit payload、伪造共同知识 |

语义映射固定如下：

- `WORLD/SETTLED FACT`：资源、身体、位置、attempt/settlement 等权威事实；public 仍只显示获准摘要。
- `ACTOR-PRIVATE STATE`：Need/Goal/candidate/comparison/personality/rule/relation 等；self 只读本人，audit 保留 owner。
- `OBSERVATION/CLAIM/BELIEF` 继续细分为 `actor_observation / actor_witness / public_claim / naturalistic_belief / symbolic_belief`。公开主张只证明“谁在何时以何载体声称什么”，不把内容升级为事实；symbolic belief 必须标明 actor/source/confidence 且无 world-write effect。
- `READ-ONLY INFERENCE` 必须携带全部可见 source IDs、recognizer ID 和 `write_authority=false`。
- `UNKNOWN/REDACTED` 用于缺失、未授权或当前视角不可见；public 不得借此携带可逆推出私意的 payload/hash 外内容。

逐人 witness 只在该 actor 的 self 或 audit 出现；未观察者、远程伪造、共同根转述与“谎言内容和世界事实不一致”都不能成为 settled fact。public/self/audit 三次读取、recognizer on/off/rename、地图、动画、相机、tab 和回放速度前后，journal bytes、state hash 与下一步轨迹必须零差异。

### recognizer 与 M7 未授权边界

- 顶层 `recognizers[]` exact fields 为 `recognizer_id / display_name / status / source_event_ids / write_authority`；`write_authority` 永远为 `false`。
- M6 relation reputation recognizer 只能 audience-scoped、只读；开关或改名只改变返回说明。
- `religion / ritual / sacred / legitimacy / order` 在本 Goal 的 integration registry 固定 `status=UNAVAILABLE_NOT_AUTHORIZED`。页面可以解释为何没有证书并下钻到 D8/M7B 缺口，不得生成正向 ritual/group/order 事件、候选、state 或证书。
- 若后续实现发现必须新增提案、参与、仪式投入、领导、group 或服从因果，立即停止并另开 M7A/M7B Goal；不得借 read-v2、fixture seed 或 UI 脚本实现。

### 4—8 人联合 gate 与 D7 A packs

首个 gate 使用 exact 8 actor 的 config-v10 世界，并登记四类责任分离 pack；每类都有 calibration 与独立 proposed-holdout 版本：

| Pack kind | 唯一责任 | Calibration | Holdout proposal |
| --- | --- | --- | --- |
| `read_v2_contract` | DTO、view/scope、semantic mapping、pagination/hash、negative payload | fixture `mcsk-resident-joint-calibration-v1` / world seed `2026080505` | fixture `mcsk-resident-joint-holdout-v1` / world seed `2026080595` |
| `joint_fixture_evidence` | 8 人具名 source/variant、成功/失败/边界/反事实和隔离旁观者 | 同 calibration partition | 同 holdout partition，禁止复用 calibration exact distribution |
| `session_runtime` | one-step advance、20-step window、idempotency、TTL、rate/limit 与 faulted last-good boundary | `CALIBRATION_ONLY` | `PROPOSED_FOR_HOLDOUT` |
| `ui_performance` | snapshot/page/detail byte ceiling、projection/step/DOM timeout、desktop/mobile receipt gate | `CALIBRATION_ONLY` | `PROPOSED_FOR_HOLDOUT` |

共同预注册值：actor count `8`、observation window `20 World Steps`、semantic/hash/privacy/conservation tolerance `0`、evidence page `1..100`（default 50）、snapshot ceiling public/self/audit `256/512/768 KiB`、page/detail ceiling `512/256 KiB`、single-step timeout `10,000 ms`、projection timeout `5,000 ms`、DOM transactional apply timeout `2,000 ms`。这些只是本 M8 gate 候选值，不是 production SLA 或产品参数；任何变更必须生成新 pack/version/hash，不能读取 holdout 结果后原地调参。

联合 fixture variants 固定为：

1. `J01 autonomous-action-wait-resource-body`：为什么做/没做、Need/Goal/candidate/unselected、资源与身体结算。
2. `J02 directed-relation-care-success-failure`：具名关系来源、同一普通比较、照料机会成本、成功/失败救援、误归因纠正与无人观察无声誉。
3. `J03 belief-claim-lie-unobserved`：naturalistic/symbolic belief、公开 claim 与 settled fact 分区；说谎不改世界，未观察者不更新。
4. `J04 isolated-bystander-recognizer-ablation`：加入完全因果隔离旁观者时焦点链不变；relation recognizer on/off/rename 和五个 M7B recognizer unavailable/rename 均不改 ledger/state hash。

不存在正向 ritual coordination fixture；该验证项在本 Goal 必须以 `UNKNOWN/REDACTED / M7B_NOT_AUTHORIZED` 通过负向边界，而不是伪造成功。任一 variant 缺 source、actor scope、grant、pack、物理父因或可 replay ledger 时在首个 read/session 输出前失败。

### service adapter 与 API 边界

新路径独立于旧 `/api/game/*` 与 `/api/live/sessions*`：

```text
POST /api/resident-live/v2/sessions
POST /api/resident-live/v2/sessions/{session_id}/resume
POST /api/resident-live/v2/sessions/{session_id}/steps
POST /api/resident-live/v2/sessions/{session_id}/evidence
POST /api/resident-live/v2/sessions/{session_id}/evidence/{evidence_id}
```

- create 只创建一个绑定 `view + actor_scope + authorization + approved_pack_refs` 的 v10 session；resume/step/evidence 必须重复提交 exact binding 与 last known source。缺字段、额外字段、跨 session/run/source、stale step、重复 request ID 不同内容或尝试切换 view/scope 均拒绝。
- 只有 `steps` 推进恰好一个普通 v10 World Step；请求不含 actor intent、K3 path、故事目标或选择脚本。pause/replay/inspector/evidence drilldown 不调用 steps。
- public、self 和 audit 使用三个独立、单 grant 的本地 reference factory；浏览器只收到当前 factory 对应的 grant，不能从 public/self 切换取得 audit。该结构只证明 reference fail-closed，不声称 production identity/auth mapping 已关闭。
- service 在投影错误发生于任何 world write 之后时进入 `faulted` 并只保留 last-good verified envelope；发生于首写前的 request/pack/source 错误保持 journal/state/session head 不变。

### 独占文件、实施顺序与回退

Packet 8 独占写入：

- 新建 core：`mcsk_ecosystem/game_read_v2.py`、`resident_joint_fixture.py`、`resident_game_session.py`。
- shared server 单一 writer：只在 `mcsk_ecosystem/server.py` 增加具名 v2 protocol/routes/error mapping；不改旧 route 行为。
- 新建 tests：`test_game_read_v2_contract.py`、`test_game_read_v2_privacy.py`、`test_resident_joint_fixture.py`、`test_resident_game_session.py`、`test_resident_game_server.py`。
- 新建 UI：`prototype/mcsk_game_ui/fixed_scene_v2/{README.md,static/index.html,static/app.js,static/styles.css,tests/*,browser_receipts/*}`；不修改或复用 `archive/observer_v1`，不把 v2 条件塞进 `fixed_scene_v1`。
- durable docs/entry sync：本 REQ、新建 `docs/systems/resident-game-read-v2-integration.md`，以及确有状态变化的 `AGENTS.md`、`.cursor/rules/prototype.md`、`docs/README.md`、ecosystem/UI README；auto index 只由 code-indexer 生成。

继续冻结且本 Goal 不改义：`game_read.py`、`resident_action_read.py`、`live_session.py`、`fixed_scene_v1/**`、config-v1—v10/state-v1—v10/event-v1—v8、M2—M6 parameter algorithms、E01—E15 历史 verdict、K3 纸面路径。若实现必须修改这些冻结模块，先回到本合同登记具体接口缺口；不得在前端补字段。

实施顺序固定为 `DTO + server-side validator/tests → service/session tests → UI shell + JS validator → one resident inspector → world timeline/evidence pagination → browser acceptance`。每层先写负向测试；字段缺失回 contract，不在前端推断。

回退是删除/停用独立 v2 factory/routes/static entry 并继续使用 `create_live_mine_world_service + fixed_scene_v1`；无 config/state/event migration、无 archive downcast、无 v1 fixture 重写。v2 session 不可恢复时新建独立 v2 run，不能拿 v1 session 或完整 audit payload作 fallback。

### 桌面/移动与浏览器收据计划

- 本地分别启动 public、self(p003) 与 audit 单 grant factory；不部署 Railway。
- 桌面 `1280×800` 与移动 `390×844` 均验收：8 人/地点/资源可见范围、实时 step/pause/resume、一个居民 inspector、why/why-not 下钻、world timeline、evidence page/detail、UNKNOWN/REDACTED、无横向溢出、console warning/error=0。
- public 收据检查无 private key/token/Need/Goal/belief/relation raw detail；self 只出现 p003 私有链；audit 每条含 type/owner/source/tick，且 public/self 响应 canonical scan 不包含 audit-only payload。
- 收据同时记录 source/state/page hash、before/after view-only hash 零差异、recognizer off/rename、谎言与未观察负向、payload extra/missing/unknown enum、stale cursor/source、wrong grant/scope/pack、旧 v1 页面与 fixtures 回归。
- 机器可读收据目标为 `fixed_scene_v2/browser_receipts/RESIDENT_GAME_READ_V2_20260806.json`；只记录脱敏的本地 reference 证据、命令/视口/断言/console/overflow/hash，不记录 grant secret、完整 audit payload 或 production 身份映射。

### First Checkpoint 退出判定

本 checkpoint 已满足：required reading、M2—M7 DTO 代次核对、v1/UI 基线、三视角与 validator、8 人 gate packs/variants、API、文件所有权、回退和收据计划均已写回；无 runtime implementation 在记录前发生。下一步允许只从 DTO/server tests 开始。Packet 8 最终 Stop 仍是 8 人联合页面与本地桌面/移动收据全部通过；不进入 72 人、Railway 或 production promotion。

## Packet 6 First Checkpoint：有向关系证据与有成本照料

### 授权、只读基线与版本进入决定

- `DECISION` 本 Goal 精确匹配 roadmap Packet 6，现授权 M6。上游 `config-v9 → state-v9 → event-v7 / M5_REFERENCE_ONLY` 保持冻结；M6 使用新的 opt-in `config-v10 → state-v10 → event-v8 / M6_REFERENCE_ONLY`，显式组合 v9 的 actor-private rule/belief、M4A Need/Goal/candidate/subject-known feasibility/comparison、M3A body 与 M3B resource/ecology settlement。v1—v9 不 downcast、不自动升级、不改变 canonical bytes。
- `CURRENT_EVIDENCE` v9 ordinary candidate 只允许本人 consume/gather/move/rest/transform，且 knowledge `target_actor_id` 必须等于 owner；legacy v3 的 visible-dependent food transfer 和 `analysis.py` 的 care 分类只证明显式资源流/已结算 operation chain。`analysis.py` 明确不推断动机或关系，因此两者均不授权 M6 的社会候选、关系写回或 family/care 标签赋能。
- `CURRENT_EVIDENCE` M3A 基础照料只在实际 `basic_care` 消耗且目标前一 tick actual rest 时恢复 injury/pain；照料物资、身体恢复与死亡继续只按世界结算。M6 不复制第二套 health/care 数值，而用具名跨主体 care fact 把 provider 的已结算行动和物资流接入目标的冻结 M3A transition。
- `CURRENT_EVIDENCE` M4B 已为互惠敏感与具名他人/承诺代价承担保留 pure assessment 接口，但 v9 明确记录 `not-applied-no-qualified-private-*evidence`。M6 只在有具名 actor-private relation/request source 时调用这些既有责任；无证据时继续零贡献，personality 不创建关系、目标或动作。
- `CURRENT_EVIDENCE` 可执行 `resident_action_read.py` 目前只接受 config-v4—v7；v8/v9 的 projection identifiers 只存在于各 packet contract。M6 交付因此是 versioned read-contract draft，不声称 v8—v10 read adapter、read-v2、HTTP、UI、认证或 production privacy 已实现；required privacy 通过 event scope/owner/source、state partition、draft projection vectors 与 recognizer-off 零写入验证。
- `BASELINE` 在 `prototype/mcsk_ecosystem` 以 `python -B` 运行 body channels/lifecycle、agency selection、adult integration、learning contract/integration/lifecycle、analysis 和 resident-action read 共 44 项测试，44/44 PASS；无源码、manifest、cache 或实现写入。

### actor→actor 关系维度与 M6 可写边界

每条关系边的 owner 是观察/相信该版本的主体，key 为 `owner_actor_id → target_actor_id`；方向不可交换，任一维度都必须携带 domain/context、source event、root lineage、观察/归因版本、tick 与 head history。状态中禁止单一 `relationship_score`、无来源 gratitude/debt、目标人物持有的公共 reputation 或全图共享关系向量。

| 冻结维度 | M6 状态 | 本 Packet 的允许作用 | M6 禁止写入/推断 |
| --- | --- | --- | --- |
| `closeness` | active / directed | 只由具名陪伴、照料努力、共同经历的本人版本形成；可贡献接近、求助或承担成本的比较证据 | family/血缘/同住标签直接赋值 |
| `trust_by_domain` | active / domain-scoped | `care_willingness`、`care_effectiveness`、`resource_followthrough`、`route_information`、`resource_honesty` 分域保存；只影响匹配领域 | 跨域传播、全局 trust、把客观成功等同所有人信任 |
| `dependency_by_resource_or_capability` | active / scoped | 只记录本人相信的具体资源/能力依赖，可贡献求助对象、合作或退出成本 | 依赖标签直接转移资源、能力或位置 |
| `recognition_by_context` | active / non-leadership | 只记录具体照料/资源/路线能力的本人认可版本 | leader、资格、代表权、命令权或全局威望 |
| `reciprocity_history` | active / append-only | 记录实际给予、请求、履行、拒绝和可见失败的具名历史；可被 M4B 互惠责任评估 | 聚合 debt/gratitude 分、自动要求回报 |
| `fear_and_expected_harm` | reserved for M7A | schema 名称仅用于负向保留域 | M6 任何 state/event/candidate/update 写入 |
| `grievance_or_hostility` | reserved for M7A | schema 名称仅用于负向保留域 | 报复、敌意动作或伤害意图写入 |
| `concrete_obedience_and_resistance_history` | reserved for M7A/M7B | schema 名称仅用于负向保留域 | 服从、命令、强制、成员或群体写入 |

`DECISION` M6 的“回避”只可由匹配领域的低信任/失败史、本人知道的替代路径和普通风险/机会成本共同贡献现有 move/remain 比较；它不是 fear、敌意或 threat 模型。若实现需要读取/写入后三个 reserved 维度，立即停止并拆 M7A/M7B，不以 M6 名义扩展。

### 事实、观察、归因、关系与声誉分区

```text
settled world fact
  → actor-local observation/received source
  → actor-private attribution version
  → directed relation evidence/head
  → ordinary goal/candidate/comparison contribution
  → attempt/resolver/settle
  → actor-local outcome observation and next attribution
  → read-only audience-scoped reputation projection
```

1. `WORLD/SETTLED FACT` 只保存实际 request signal、attempt/settlement、resource transfer、care support、body transition、location/time 与失败原因；事实不保存“善意”“家人”“可信”“声誉好”等解释。
2. `OBSERVATION/CLAIM/BELIEF` 保存某主体实际观察、收到或从物理记录取得的版本；未观察、未到达、无 carrier/source 的主体不更新。外部公开页面可见不等于世界内居民观察。
3. `ACTOR-PRIVATE ATTRIBUTION` 保存 owner 对“谁、在哪个领域、因何结果负责”的可错版本，引用其 observation/source；错误归因可以改变 owner→target 边，但不能改写身体、资源或事故真值。更正追加新 head，不覆盖旧解释。
4. `DIRECTED RELATION` 只保存 owner 的逐维度/逐领域 evidence、estimate/head 与 append-only history；候选只能读取行动者自己的版本，不能读取 target 私意、audit 真值或其他 observer 的边。
5. `EXPRESSED EVALUATION` 只有主体实际外显并被具体受众接收后，才可成为接收者的新 sourced input；表达本身不等于相信、共同知识或已纠正。
6. `REPUTATION PROJECTION` 是冻结轨迹后的 read-only、audience-scoped source collection：逐条展开 evaluator→target、domain/context、source/root、形成/接收时点、公开性与争议。它不进入 reducer、state hash、relation update、candidate 或 online tuning；无人观察且无人表达的照料只保留物质后果和参与者私有版本，不生成公开声誉。

### 照料、求助、合作与回避的普通动作成本

| 候选/动作 | 形成所需主体证据 | 权威结算与真实成本 | 禁止捷径 |
| --- | --- | --- | --- |
| `request_assistance` | 本人 injury/need + 具名可达对象 + 自己对该对象匹配领域的 relation source | 占用一个主行动/一个 World Step；实际外显定向 request；可能失败、被忽略或目标不可达 | UI/family/care 标签直接通知或移动他人 |
| `provide_basic_care` | provider 实际观察/收到 target 的需要 + 具名物理 care affordance；relation/personality 只贡献比较 | provider 与 target 同场、均 alive；provider 实耗 1 `basic_care`、占一个主行动且满足 action/labor gate；target 只有前一 tick actual rest 才按冻结 M3A pack 恢复；provider 承担 pack-bound fatigue/settled rescue risk | 免费恢复、意图直接治疗、职业/家属标签绕过资源/能力/settle |
| `transfer_care_resource` / request response | 实际 request/need source + provider 自己持有物 + 匹配领域 relation evidence | 普通 source→target account transfer；占一个主行动，受余额、同场、carry/action 和 resolver 约束；同时失去替代消费/采集/移动机会 | 关系值直接造物或远程转移 |
| relation-guided `approach/avoid` | 自己的 directed edge + target 的本人已知位置/路径 + 当前 Goal/替代项 | 复用逐相邻节点 move/remain、身体 movement work、时间与地点风险；关系只提供来源化比较证据 | fear/group/leader 标签传送、锁定或强制逃离 |

`care_action_cost` pack 必须 exact 保存：`time_cost_ticks=1`、`basic_care_supply_u64=1`、provider 最低 action/labor、provider fatigue、rescue risk modulus/threshold/injury/pain、失败是否消耗 supply、同场/alive/rest/target-injury gates、request visibility/arrival、允许 operation registry 和 opportunity-cost evidence。任何值只能从所选 pack 读取；candidate name、family/care label、显示名、职业、actor ID、analysis classifier、recognizer 或代码常量没有授权。

### D7 A 参数包、独立分区与生命周期

v10 新增四个责任分离、内容 hash 固定的 pack；每包各有 `CALIBRATION_ONLY` 与 `PROPOSED_FOR_HOLDOUT`，同一 execution 只能按 mode/fixture/seed/window/stop 精确选择一份，不能把结果批反写参数。

| Pack | 唯一责任 | 必须 exact 登记 | 绝不能改变 |
| --- | --- | --- | --- |
| `relation_m5_integration` | v9 source/rule、M4A/M4B assessment 与 M3 settlement 的版本接线 | selected upstream refs、legacy relation migration=`none`、reserved-dimension write policy、fallback/rollback | v1—v9 bytes、M4A hard feasibility、M5 rule lifecycle |
| `relation_evidence_update` | source→attribution→逐维度/领域 edge update | writable/reserved dimension registry、domain registry、source stages、root dedupe、每种 care/cooperation/failure/misattribution/correction evidence 的 signed per-dimension delta 与 per-event cap | 身体/资源事实、其他领域、他人 edge、全局 reputation |
| `relation_lifecycle_hysteresis` | head 衰减、反向证据迟滞与 append-only history | scale/bounds、decay interval/delta/toward-neutral、anchor threshold、weak/strong counterevidence gate、repair independent-root count、capacity/history/terminal policy | 删除旧 evidence、跨 0 隐式跳变、online tuning、recognizer write |
| `care_action_cost` | request/care/transfer/approach/avoid 的物理、能力、风险与机会成本 | 上节全部 exact 值、allowed operations、candidate/settlement gates、risk key 与 failure material policy | 免费恢复、标签授权、relation 直接写 body/resource、攻击/强制 |

- calibration：`mcsk-resident-relation-calibration-v1 / seed 2026080505`；holdout：`mcsk-resident-relation-holdout-v1 / seed 2026080595`；观察窗均为 20 World Steps、tolerance `0`、stop 为 `stop-after-six-relation-care-counterfactuals-replay-and-read-contract-draft`。holdout 打开后任何算法、字段、值、fixture、seed、window、判定或 stop 改动必须新版本全量重跑。
- 初始 relation state 为空，不从 family、同住、职业、显示名、actor ID、M4B profile、legacy practice、analysis care count 或 fixture story token 生成初值。fixture 所需的 pre-window 版本也必须通过具名 source/attribution events 导入，不允许直接 seed 一个边值。
- per-dimension estimate 可以是 pack-bound 的独立有界量，但没有跨维度汇总；更新必须保存 before/after/delta、dimension/domain、source/root、attribution head 和 pack ref。decay 只把对应 head 向中性移动且不删除 history；弱反向证据受迟滞，强直接证据可突破，负向后的修复必须满足独立 root 数，所有具体阈值只存在于 pack。
- 缺包、额外/缺失字段、hash/fixture/seed/window/stop mismatch、未知 source stage/domain/dimension、shared-root 伪独立、cross-owner parent、reserved-dimension write、global reputation state、label authorization 或 legacy/default fallback 均在 root/首个 v10 写入前 fail closed。

### 六类预注册反事实与全局不变量

| ID | 唯一关键改变量 | 最早必须变化 | 必须保持/失败判定 |
| --- | --- | --- | --- |
| R01 受伤照料 | 同体况/关系/资源/路径只改 provider 是否实际观察 target injury/request | provider observation→care Goal/contribution→candidate | 未观察也生成相同 care；target body 在 settle 前变化；care/family label 改轨迹即失败 |
| R02 领域相反信任 | 同一 A→B 只替换 `care_effectiveness` 与 `resource_honesty` 的相反来源史 | 匹配领域的 relation head→对应求助/合作/回避 comparison | 另一领域或 B→A 同步变化；万能 trust/relationship score 即失败 |
| R03 机会成本与风险 | 同一 care need 只改 provider 是否持有稀缺 supply、替代采集收益或 pack-bound rescue risk arm | feasibility/comparison→selected candidate→provider settlement/exposure | provider 同 step 又采集/休息/移动；无扣物、无耗时、风险只改文案即失败 |
| R04 失败救援 | 同一可见 rescue attempt 只改 authoritative settle success/failure（主体可有 stale belief） | settlement/body fact→各 observer attribution→各自 edge | 失败自动改善伤势；所有人同归因；可见努力无 history；物质失败被主观版本覆盖即失败 |
| R05 误归因与更正 | 同一 world accident 只改 A 实际取得的含混 source/后续 correction source | A attribution→A→B matching-domain head；更正追加新 head | world fact/body/resource 或未观察者 edge 改变；旧归因被覆盖；无 source 仍确定解释即失败 |
| R06 衰减、迟滞与修复 | 同一 edge 只改 elapsed ticks、弱反证/强直接证据或独立 repair roots | relation lifecycle head→下一次匹配 comparison | history 删除、单次含混传闻瞬时归零、多份 shared-root 冒充修复或其他维度漂移即失败 |

全局 invariant：public/self/audit draft vectors 只改变合法返回字段，不改变 ledger/state/next trajectory；self 只见自己的 outgoing edge 与 source，不能见他人的 private edge；删除 source parent 后解释降为 UNKNOWN/缺席；无人观察的成功照料无公开 reputation；关闭/改名 relation/reputation/care recognizer 后 event bytes、state hash、selection 与 settlement 零差异；same-seed canonical bytes、event-prefix replay、verified snapshot/continuation 必须一致。

### 独占写入、实施顺序、read draft 与回退

- 新增预计：`mcsk_ecosystem/resident_relation.py`、`mcsk_ecosystem/resident_relation_fixture.py`、聚焦 `tests/test_resident_relation_*` 与 `docs/systems/resident-relation-care-foundation.md`。`contracts.py`、`model.py`、`state.py`、`engine.py`、`journal.py` 只允许新增 v10/version dispatch、event-v8、relation reducer/snapshot、M5/M4 窄接线、跨主体 care settlement 与 body fact routing；超过 2,000 行的既有文件已有稳定 `@section`，新增逻辑必须补稳定 section。
- `resident_agency.py`、`resident_adult.py`、`resident_learning.py`、`resident_ecology.py`、legacy `memory.py`/civilization、`analysis.py`、game-read/service/server/UI、results/archive 保持只读。若跨主体 care 无法在不改义 v5 的条件下复用 `resident_body.py`，只允许增加 event-v8/v10 专用 support adapter，并先在本节补最小理由；不得改 v5—v9 transition 结果或参数。
- read-contract draft 定义 `mcsk-resident-action-evidence-v7-draft` 的 public/self/audit 字段、source/UNKNOWN/REDACTED、outgoing-edge ownership 与 read-only reputation collection；本 Packet 不把 draft 接入 `resident_action_read.py`、service/server/game-read/UI，不声明 v8/v9 projection gap 已关闭。M8 进入前必须另做 versioned implementation/authorization review。
- 实施顺序固定为 `v10 contract/negative tests → relation source/attribution/edge reducer → care/request candidate adapter → physical care attempt/settle/body-resource cost → outcome attribution/update → decay/hysteresis → read-contract draft/reputation projection vectors → replay/snapshot/privacy/recognizer-off`。每层先制造 focused first failure，再做最小修复；不得用下游故事结果反补上游参数。
- 验证顺序固定为 R01—R06 → candidate/selection/settlement 与 opportunity ledger → domain inversion/failed rescue/misattribution → decay/hysteresis → privacy/source lineage/reputation draft → recognizer-off → same-seed/event replay/verified snapshot continuation → M3—M5/legacy/analysis 回归 → ecosystem quick/full → E01—E15 rebuild/status → code-indexer/forbidden scan/`git diff --check`。
- 回退只允许停用 v10 并继续 byte-exact v1—v9；不得 downcast v10 snapshot/event、自动换另一 pack、删除 relation history、把 read inference 写回 edge、清理 protected dirty baseline或 broad stage。Stop 只在 directed relation evidence 对普通选择有可消融解释力、care 同时结算时间/物资/能力/风险/机会成本、六类反事实及 replay/privacy 全通过且不存在宏观 reputation/relationship 魔法时成立；随后停止并分别拆 M7A 与 M7B。

### Packet 6 完成回执（2026-08-05）

- `REFERENCE VERIFIED` 新增 opt-in `config-v10 → state-v10 → event-v8 / M6_REFERENCE_ONLY`；v1—v9 不自动迁移、不 downcast。初始 relation state 为空，五个 active 非暴力维度与三个 M7 reserved 域由四个 exact D7 pack 管理；calibration/holdout 分别为 `2026080505 / 2026080595`、20 World Steps、tolerance 0，状态仍仅是 `CALIBRATION_ONLY` / `PROPOSED_FOR_HOLDOUT`。
- `RELATION / PRIVACY` 四个 owner-private event kinds 实现 source→attribution→edge→lifecycle；key 为 `(owner, target, dimension, domain)`，不同领域与反向边互不传播。跨 owner 私有父事件、保留维度、shared-root 伪独立和 caller 伪造 after 值均 fail closed；误归因只改相信的边，更正追加新 head，不改世界事实。无人观察无 reputation projection，recognizer on/off 前后 journal/state 精确不变。
- `ORDINARY CHOICE` `provide_basic_care`、`request-care`、`cooperate-care-supply` 与 `avoid` 均携带具体 edge head 进入冻结 M4A `candidates_generated → feasibility → comparison → selection`。求助复用定向 `emit_signal`，物资合作复用 `transfer_resource`，回避只复用有来源位置与已知相邻路径的 `move`；实际反事实中回避由同一 selector 选中，未创建 fear、attack、leadership 或 group state。
- `CARE SETTLEMENT` care 候选同时登记一主行动、1 tick、1 `basic_care`、provider action/labor、fatigue、rescue risk 和未选普通行动。`resident_care_settled` 原子保存 provider/target/body/resource before/after 与 `COMPLETED / FAILED_RESCUE`；失败仍耗物并伤及 provider，target 不虚假恢复。照料事实同时成为 provider 与 target 后续 body transition 的显式父事件；关系解释不能写 body/resource。
- `LIFECYCLE / READ DRAFT` edge 按独立 pack 向零衰减，弱反证阻尼、强反证需独立 root 修复，历史 append-only。`mcsk-resident-action-evidence-v7-draft` 只提供 audience outgoing edge 与其实际 observation lineage 可支持的 reputation collection；未接入 `resident_action_read.py`、service/server/UI，不声称 public API 已实现。
- `COUNTERFACTUALS` R01 target-specific relation lineage vs no edge、R02 同一边相反领域信任、R03 普通比较与机会成本、R04 失败救援、R05 误归因/更正、R06 衰减/迟滞/修复全部具名通过；同时覆盖 source lineage、cross-owner privacy、reserved dimension、recognizer-off、same-seed canonical bytes、event replay 与 verified snapshot continuation。
- `VERIFICATION` M6 专项 9/9；body/agency/adult/learning/analysis/read 相关回归 53/53（140.586s）；`verify quick` 为 ecosystem 426/426 + observer 22/22 + fixed-scene 6/6；正式 E01—E15 rebuild 与随后只读 status 均为 15/15 overall PASS。`verify full` 为 21/22；唯一失败是历史 Pilot-05 canonical readiness 的 `WORKTREE-SCOPE` 对当前受保护 dirty paths 的预期拒绝，单独复验该 suite 为 24/25，其余 architecture/amendment/机制套件均 PASS，未清理或绕过 gate。
- `INDEX / AUDIT` repository-local code-indexer 以 ecosystem + fixed-scene + scripts 三根全量生成 43 indexed / 63 skipped / 0 warnings；49 个生成文件第二次全量生成 hash drift 0。禁区扫描命中仅为模块 docstring、reserved registry、负向 validator/tests 与文档边界；没有 universal relationship/reputation state、M7 write、family/care 标签授权或 public read 接线。`git diff --check` PASS；未 stage、commit、push 或 broad stage。
- `STOP` directed relation evidence 已能可消融解释照料、求助、合作和回避候选/选择，物质后果仍只由结算写入，network reputation 仍是只读 audience projection，不存在宏观社会魔法。Packet 6 在 M6 reference 边界停止；M7A（threat/violence）与 M7B（proposal/leadership/group）必须分别由新 Goal 做 First Checkpoint，当前均未授权。

## Packet 5 First Checkpoint：通用学习、来源谱系与规则/信念生命周期

### 授权、只读基线与进入决定

- `DECISION` 本 Goal 精确匹配 roadmap Packet 5，现授权 M5。上游 `config-v8 → state-v8 → event-v6 → projection-v5 / M4B_REFERENCE_ONLY` 保持冻结；M5 使用新的 opt-in `config-v9 → state-v9 → event-v7 → mcsk-resident-action-evidence-v6 / M5_REFERENCE_ONLY`，显式组合 v8 的 adult RuleSeed、Need/Goal、candidate、subject-known feasibility、comparison、attempt/resolver/settle 和自然主义事实。v1—v8 不 downcast、不自动升级、不改变 canonical bytes。
- `CURRENT_EVIDENCE` 只读审计和基线执行已覆盖 `memory.py::SourceMemoryAdapter`、Pilot-05 reference runtime/consumer policy、E03 identified-vs-unknown source、E13 practice observation/copy/correction/forget、M4A selector 与 M4B full RuleSeed/callability。只读测试结果：memory adapter 4/4、civilization experiments/E13 17/17、M4B 16/16、M4A 28/28 PASS；首次从仓库根目录启动因模块路径缺失在 test collection 失败，改从 `prototype/mcsk_ecosystem` 重跑后全部通过，未产生实现或证据写入。
- `CURRENT_EVIDENCE` legacy `SourceMemoryAdapter` 只证明“可见来源身份形成 source memory，并在固定 Q 到达时于 selection 前贡献普通候选”：形成需 perception-safe input，owner/source/tick/hash 绑定，capacity/callability/priority/forgotten terminal 与 contributor-unavailable/base-only 均 fail closed。它不是通用规则/信念库，没有适用域、预期成功/失败、共同根来源独立性、通用结果修订或 M4A RuleSeed 生命周期。
- `CURRENT_EVIDENCE` E13 只证明可见记录/示范形成 actor-private practice fragment、错误复制、具体可见纠正回应驱动 literal revision、elapsed-time forgetting 与后续普通候选差异。它的 revision 只认预注册物理 form 对照；同一来源无纠正回应不修订，non-corrective response 不修订。它不处理一般 success/failure、副作用、独立来源计数、自然/超自然信念共责或 M4A rule schema。
- `CURRENT_EVIDENCE` M4B RuleSeed 已具备 owner、四类初始来源、lineage、confidence、applicability、Goal contribution、physical plan、observable/failure、capability/affordance、cost/risk/delay，但只接受 `active + frozen_for_m4b_no_runtime_update`。因此 First Checkpoint 后没有产品语义 blocker；进入决定是新建 v9 M5 state/event/pack，不修改 legacy adapter、civilization practice 或 v8 RuleSeed 合同。

### 迁移、来源与 lifecycle 合同

1. v9 root 只通过新的 `resident_learning` contract 进入。每名 capable 成人的 v8 RuleSeed 由具名 `resident_rule_imported` 私有事件逐条导入 M5 历史；导入事件直接引用本人的 `adult_rules_seeded`，保留原 rule ID/source/lineage/content，并把更新责任切换到具名 M5 pack。没有 silent state copy、legacy/default fallback 或原地改写 v8 event。
2. `SourceMemoryAdapter`/E03 和 civilization practice/E13 不自动迁移。未来若迁移，必须另有 versioned adapter 补齐完整 rule/belief 字段、root lineage、独立性、适用域、expected outcomes/failures、requirements、cost/risk/delay 与 lifecycle；本 Packet 只把 E03/E13 作为只读兼容回归和可复用证据，不修改其历史 verdict。
3. M5 source stage exact 为 `direct_outcome`、`observed_demonstration`、`sourced_expression_or_record` 和 `m4b_initial_seed`。每次输入保存 observer/owner、实际取得的 source event、可见投影、root evidence IDs、transport/copy IDs、tick、location、source actor/object（若可见）与 interpretation version；接收者不得读取发送者私意、audit 释义或他人 private parent。
4. 独立印证只按 root evidence ID 去重：同一记录副本、共同证人、循环转述和重复读取只增加接触史，不增加 independent-root count；不同实际结果或独立根证据才可增加独立来源。来源不完整时保留争议/共同源标记，不伪造精确独立度。
5. 每条 M5 rule/belief 保留 `naturalistic_rule | symbolic_belief`、epistemic content、完整 M4B 行动责任、source lineage、confidence-by-context、evidence history、last evidence/call tick 和 `active | suppressed | superseded | forgotten` lifecycle。`forgotten` 与 `superseded` 不再进入可调用集合且不可原地复活；任何历史均不物理删除。symbolic belief 与 naturalistic rule 使用同一更新/衰退/检索责任，但 symbolic content 永远不能成为 world fact、physical effect、能力或 settlement 父因。
6. 只有 `active + actor-private + applicable + within retrieval limit` 的记录可投影为冻结 M4A knowledge；投影 source event 是当前 rule head。M4A candidate generation、subject-known feasibility、authoritative attempt/resolver/settle 继续拥有能力/工具/路径/余额硬边界。不可复制示范可以留下 suppressed evidence/history，但不得产生 startable 候选。

### D7 A 参数包、分区与停止

- v9 新增四个互相独立、内容 hash 固定的 pack：`learning_m4b_integration`、`learning_source_lineage`、`learning_memory_lifecycle`、`learning_update_revision`。它们分别登记 v8 import/回退，允许 source stage/可见性/root 去重/表达模板，容量/检索/衰退/遗忘/历史保留，以及 success/failure/副作用/独立来源/重大失败/替代规则的更新与分支。所有会影响形成、置信、调用、停用、衰退、检索和停止的数值均只能来自所选 pack。
- calibration 分区固定为 `mcsk-resident-learning-calibration-v1 / seed 2026080504`；holdout 分区固定为 `mcsk-resident-learning-holdout-v1 / seed 2026080594`；观察窗 16 steps、tolerance 0、source scan/retrieval/capacity/每步学习事件上限和 stop rule 全部显式登记。状态分别为 `CALIBRATION_ONLY` 与 `PROPOSED_FOR_HOLDOUT`，holdout 打开后改算法、值、fixture、seed、window、判定或 stop 必须新版本重跑；不得提升为产品参数。
- 故事、K3 路径、recognizer、UI、玩家停留、验收 verdict 和 holdout 结果均不进入 pack 更新或在线状态。缺 pack、hash/fixture/seed/window/stop 不匹配、未知 source stage、越容量/检索/scan 上限、跨 actor private parent、无实际来源、伪独立 root、symbolic world effect 或 legacy fallback 均在首个 v9 写入前 fail closed。

### 预注册对照、消融与最小 fixture

| ID | 唯一关键改变量 | 最早必须比较 | 失败判定 |
| --- | --- | --- | --- |
| L01 success | 同一已调用 rule 的本人 settlement 成功/匹配控制 | outcome source→evidence/confidence→下一次 rule head/candidate | 未结算或他人结果更新本人；成功无任何可证伪贡献 |
| L02 failure | 同一 rule 的本人 attempt 成功/失败，其他输入固定 | failure evidence→置信/适用域/lifecycle→第二次候选或排序 | 失败无变化；重大失败无来源删除全部规则/人格 |
| L03 unobserved | 同一示范只改 learner 是否实际取得可见 fact | observer source record→rule formation→首个依赖候选 | 未观察者更新；只看终局不比较首个候选 |
| L04 common source | 同内容两副本共享 root / 第二条独立 root | root 去重、independent count、confidence/revision | 副本数或复述次数被算独立印证 |
| L05 unavailable capability | 同一可见示范只改 learner capability/affordance | formed/suppressed state、projection 与 feasibility | 学习绕过能力；不可复制规则成为 startable/settled action |
| S01 | 固定压力，只移除可接触 symbolic record/template | symbolic source/rule/candidate 缺席，普通求生候选仍可存在 | 压力直接创建象征信念或候选 |
| S02 | 同一压力，只改两人的 actor-private source history | 不同 symbolic belief/confidence 或一人无形成；下一候选可分叉 | 后台共享教义/全局语义同步更新 |
| S06 | 同一可见失败，分别只改投入、替代来源、source credibility 或退出路径 | confidence-lowered/context-narrowed/superseded/suppressed 等具名可追溯分支 | 所有人统一清空或统一强化；关系/仪式标签参与分支 |

亲历、观察、来源表达、修订、遗忘各只新增一个最小 fixture；同一 fixture 可以含一条匹配 control，但不得复制多个故事变体。`source ablation` 分别关闭 direct/observation/expression stage，比较最早 source record、rule head、candidate 和 selection；开放臂没有预注册候选时只记 `INCONCLUSIVE`。关闭臂不得伪造来源，两个臂最终物理状态相同也不抹掉较早的来源贡献。

### 独占写入、验证顺序与回退

- 新增文件预计为 `resident_learning.py`、`resident_learning_fixture.py`、聚焦 `test_resident_learning_*` 与 `resident-learning-rule-lifecycle-foundation.md`。`contracts.py`、`model.py`、`state.py`、`engine.py`、`journal.py` 只允许新增 v9/version dispatch、M5 event/reducer/snapshot、v8 explicit import、source ingestion 与冻结 M4A 的窄投影接线；这些超过 2,000 行的文件已存在稳定 `@section` 导航。
- `memory.py`、Pilot-05 reference runtime/policy、`civilization.py` practice、`civilization_experiments.py` E13、`resident_adult.py` v8 RuleSeed、`resident_agency.py` M4A 算法、game-read/service/server/UI 和 archive 保持只读。E01—E15 只在源码闭合后由正式 runner 因 code hash 重建 manifest/evidence，不改写历史实验目的、对照或 verdict 语义。
- 实施顺序固定为 `v9 contract/negative tests → v8 explicit import → direct outcome → observed demonstration → sourced record/symbolic belief → revision/supersede → decay/suppress/forget → replay/snapshot`。每一层先跑 focused first-failure，失败只修当前层，不提前增加下一类 fixture。
- 验证顺序固定为：L01—L05 与 S01/S02/S06；第二次 candidate/selection 差异；supersede/forget event-prefix replay；source-stage ablation；same-seed canonical bytes；verified snapshot/resume；public/self/audit 隐私与 recognizer-off 零写入；旧 memory/E03/E13/profile/M4A/M4B；ecosystem quick/full；E01—E15 rebuild/status；code index、forbidden scan 与 `git diff --check`。
- 回退只允许停用 v9 并继续使用 byte-exact v1—v8。不得 downcast v9 snapshot/event、把 failed pack 自动换成另一包、删除 rule history 或清理当前 dirty baseline。Stop 只在有来源 rule/belief 对下一次选择产生实际、可消融贡献，且未观察者/共同源/不可用能力/象征物理效果/跨主体私意全部零泄漏时成立；到此停止，不进入 M6 或任何社会关系。

### Packet 5 完成回执（2026-08-05）

- `REFERENCE VERIFIED` 新增 opt-in `config-v9 → state-v9 → event-v7 → mcsk-resident-action-evidence-v6 / M5_REFERENCE_ONLY`。六名 capable 成人的四条 v8 RuleSeed 均通过 `resident_rule_imported` 导入，共 24 条；v1—v8 不自动升级、不 downcast，legacy SourceMemoryAdapter/E03 与 civilization practice/E13 不迁移、不改义。
- `SOURCE / LEARNING` `direct_outcome`、`observed_demonstration`、`sourced_expression_or_record` 与 `m4b_initial_seed` 四阶段均有 exact owner/visibility/root lineage。p004/p006 在相同压力下仅因本人来源不同分别形成 symbolic/naturalistic 规则，并在下一步都实际选择来源支持的 water candidate；本人成功 settlement 使置信 30→50。p002 unsigned、p003 unobserved 不形成象征规则；p005 同根两副本不增加独立印证，独立替代根可 supersede 弱规则。
- `LIFECYCLE / BOUNDARY` success、confidence-lowered、context-narrowed、exit-suppressed、interpretation-retained、alternative-superseded 与 pack-driven forgotten 均由事件重放；旧 head 不物理删除，terminal head 不原地复活。移除 record carrier 后 learned candidate 消失；capability 为零时同候选被 `known_action_capability_unavailable` 硬阻断；forged remote demonstration 在 reducer 首写处拒绝；symbolic belief 无 world fact、能力或超自然 settlement 写权。
- `D7` 四包 `learning_m4b_integration / learning_source_lineage / learning_memory_lifecycle / learning_update_revision` 均具名 owner/version/status/source/preregistration/hash。calibration 为 `mcsk-resident-learning-calibration-v1 / 2026080504`，holdout 为 `mcsk-resident-learning-holdout-v1 / 2026080594`，观察窗 16 steps、tolerance 0；值仅为 `CALIBRATION_ONLY` / `PROPOSED_FOR_HOLDOUT`。
- `VERIFICATION` M5 专项 10/10；resident 全组 102/102；legacy memory/civilization 21/21；ecosystem 全量 417/417；同次隔离 E01—E15 重建全部 PASS。calibration/holdout 均实际推进 16 steps，分别产生 2534/2537 events；同场可见 demonstration/远程伪造拒绝、event-prefix replay、continuous-vs-restored snapshot state/event bytes、source ablation、supersede/forget 和旧 M1—M4B 全部通过。
- `STOP` 有来源规则已对下一次实际选择产生可消融贡献，且未观察者、共同源、不可用能力、跨主体私意、symbolic world effect、story/K3/recognizer/验收在线调参均无泄漏。Packet 5 在 M5 reference 边界停止；不进入 M6、关系或任何社会层。

## Packet 4B First Checkpoint：成人个性先验与初始常识

### 授权、只读基线与进入决定

- `DECISION` Owner 的 2026-08-05 新 `/goal` 精确匹配 roadmap Packet 4B，现显式授权 M4B；上游 M4A 保持 `config-v7 → state-v7 → event-v5 → projection-v4 / M4A_REFERENCE_ONLY` 冻结，不把 v7 原地扩写成人格或 RuleLibrary。M4B 采用新的 opt-in `config-v8 → state-v8 → event-v6 → projection-v5 / M4B_REFERENCE_ONLY` 组合 v7 的身体、生态、Need、Goal、candidate、feasibility、comparison、attempt 与 settle 语义；旧 config-v1—v7 不 downcast、不自动升级、不改变 canonical bytes。
- `CURRENT_EVIDENCE` 只读审计覆盖 `civilization.py::_PROFILE_FIELDS`、profile 直接使用点、practice observation/interpretation/memory fragment、`contracts.py` 的 legacy exact validation、M4A `knowledge_seeds_by_actor`、candidate/feasibility/comparison/selection 接口、agency reducer heads 和生命周期 birth/maturity 路径。旧 civilization/profile/practice 合同基线 43/43 PASS，M4A 专项 28/28 PASS；均以 `python -B` 运行，无源码或结果产物写入。
- `DECISION` 无实现级外部 blocker。First Checkpoint 后顺序固定为 `四类 rule source/完整 RuleSeed → 六责任最小 prior 表示与纯调节器 → v8 事件/reducer/snapshot → M4A 显式知识投影与 Goal/comparison 接入 → 成人 fixture → 新生儿边界 → calibration/holdout`。任何责任若不能在两个非同义情境中显示专属最早上游差异，先移除该候选轴表示并在同一责任内重设计；不得用额外文案、ID hash 或 choice seed 伪造通过。

### Legacy `_PROFILE_FIELDS` 表示评估与迁移结论

| legacy 字段 | 现有实际因果用途 | 对 D3 六责任的覆盖判断 | M4B 处理 |
| --- | --- | --- | --- |
| `copy_precision_u64` | 以可见形式复杂度决定 literal/altered copy；修订时引用直接 profile parent | 只覆盖特定可见复制精度，不等于一般证据修订或探索开放度 | 保持 legacy exact；不直接迁移。未来显式 adapter 只能把它作为有来源的窄证据，不能填充整条 D3 责任 |
| `threshold_caution_u64` | 对 discouraging cue 选择 comply/violate，无记忆时选择 ask/direct | 混合风险、规则遵循和社会线索，不是独立风险/不确定性先验 | 保持兼容，不映射为新风险轴 |
| `response_assertiveness_u64` | 对 object/signal response 直接切换 oppose/accommodate | 直接选择社会 mode，违反“个性只调节估计/阈值、不输出动作”的 M4B 边界 | 明确拒绝迁移 |
| `effort_sensitivity_u64` | 在已知 costly response 时参与 follow/violate 分支 | 混合成本、实践记忆和服从结果，不能代表目标坚持或具名承诺代价承担 | 明确拒绝迁移 |
| `ambiguity_tolerance_u64` | 调节 signal interpretation uncertainty，并与 assertiveness 联合切换 mode | 只部分覆盖不确定性估计，且现有用途与社会 mode 耦合 | 不自动迁移；若未来 adapter 使用，只能保留“解释不确定性”的窄来源 |
| `choice_seed_u64` | 只为候选平局提供 keyed deterministic ordering | 是随机输入，不是人格、估计或阈值 | 从 v8 personality/rule schema 永久排除；不得作为 fallback、默认、分布种子或迁移输入 |

`deterministic_actor_profile(seed, actor_id)` 以 ID 作为生成材料，虽然旧 metamorphic test 已证明“相同 profile、不同 ID”得到相同规范化结果，但这种生成方式仍不满足 M4B 的显式分布责任。v8 的每名成人 prior 值必须逐 actor 写入具名 pack，pack 同时登记 assignment/distribution evidence；运行时仅按 actor key 查找已登记值，不从 ID、ID 后缀、显示名、职业或社会标签计算。交换两名成人的显式 prior 应交换相应上游估计差异；只改 ID/显示名而保持 prior/rules 不变时机制轨迹必须不变。

### Practice fragment、完整 RuleSeed 与 M4A 投影

Legacy practice fragment 当前有 `source_ref/source_kind/source_event_id/observed_tick`、物理 cue、`operation_template`、`certainty_u64`、copy/revision basis、profile parent 与 callable 状态；它能证明局部观察—解释—记忆—候选贡献，却缺少完整规则所需的适用域/前置条件、目标贡献、预期可观察成功与失败、能力/可供性、成本/风险/延迟、按情境置信及完整 lifecycle。结论如下：

1. v8 `AdultRuleSeed` 至少显式保存 `rule_id`、`source={type, ref, lineage}`、`confidence_u64`、`applicability={domains, preconditions}`、`goal_contributions`、`plan_fragment={physical_spec, expected_observables, expected_failures}`、`requirements`、`cost_risk_delay` 和 `lifecycle`。本 Packet 只允许 `active` 成人初始规则；强化、削弱、supersede、forget 或结果更新属于 M5，运行时必须拒绝。
2. 四类来源 exact 为 `body_instinct`、`ordinary_life_knowledge`、`local_cultural_teaching`、`prewindow_personal_experience`。前三类引用具名 pack source；最后一类只能声明“世界观察窗前的个人来源记录”，不得伪造 step 0 之后的亲历事件、成功史、关系或承诺。每条规则独立带来源、置信和适用域，不能靠 actor profile 或共享全局 RuleLibrary 补全。
3. 成人最低规则只含可结算的身体/生活/本地物理知识，例如食用已知可食资源、在具名来源采集、沿本人已知相邻路径移动、使用具名可供性休息/保温。seed 和 rule 文本/ID/物理 spec 均不得包含 leader、group、obedience、legitimacy、ownership、priest、sacred、violence outcome 或其他目标社会答案，也不得读取 recognizer、故事、holdout verdict 或全局真相。
4. v8 只把“active + 当前适用 + 本人所有”的 RuleSeed 显式投影为冻结 M4A 输入：`knowledge_id=rule_id`、`source_event_id=adult_rules_seeded`、`certainty_u64=confidence_u64`、`supports_domains=goal_contributions.domains`、`physical_spec=plan_fragment.physical_spec`。候选仍由 M4A generator 生成，known hard feasibility 仍先于 comparison，player 仍只能引用 generated + startable signature，attempt/resolver/settle 不变。
5. 不提供 silent legacy practice migration。未来若要迁移，必须另有 versioned adapter/event，并由调用方补齐 applicability、goal contribution、expected outcomes/failures、requirements 和 cost/risk/delay；缺任一项 fail closed。M4B fresh v8 fixture 不读取 legacy profile/practice，旧 E13/profile tests 只作为兼容回归。

### D3 六责任的最小表示、双情境反事实与删轴条件

v8 不建人格标签、类型池或聚合 `personality score`。每名成人只有六个具名 responsibility record；每条记录的值、方向、允许作用阶段和 `update_policy=frozen_for_m4b_no_runtime_update` 全部来自选中的 personality pack。调节器只能输出可追溯的估计、显著性、候选门槛或 Goal 切换参数，不能返回 action/signature、创建知识/可供性、改变 hard feasibility 或绕过 settlement。

| D3 责任 | 本 Packet 唯一允许作用 | calibration 情境 A | 非同义情境 B | 必须保持不变 |
| --- | --- | --- | --- | --- |
| 风险与不确定性容忍 | 调节已知风险与未知结果的主观估计/进入门槛 | nutrition：已知食物与不确定采集结果比较 | thermal：快速但暴露不确定与较慢已知保温比较 | 资源、路径、能力、权威风险事实和 candidate 集来源 |
| 互惠合作敏感性 | 只调节“已有互惠证据”在估计中的显著性；无证据时零贡献 | 已见对等共同劳动的 assessment-only 上下文 | 已见资源往返的 assessment-only 上下文 | 不创建他人候选、关系、债务、承诺或合作结果；不进入成人生存 rule seed |
| 对具名他人或承诺的代价承担 | 只调节已有 named-person/commitment evidence 对可接受成本阈值的影响 | 具名他人的明确求助证据上下文 | 本人已外显承诺证据上下文 | 不生成承诺、关系、义务、声誉或 transfer action；无 evidence 时零贡献 |
| 伤害厌恶与冲突升级门槛 | 调节身体伤害严重度/不可逆性的估计和进入门槛 | 同一采集收益下不同已知受伤严重度 | 同一路径收益下不同不可逆暴露风险 | 不实现攻击、威胁、服从或暴力 settlement；不改变权威伤害事实 |
| 目标坚持与切换成本 | 调节 M4A Goal pause/replace/resume 的保持与切换门槛 | nutrition Goal 遇到短暂 thermal 干扰 | thermal Goal 遇到可逆 nutrition 干扰 | NeedSignal、hard blocker、Goal ID/父因和紧急硬边界 |
| 证据修订与有界探索开放度 | 调节 seed rule 置信显著性与低证据候选进入门槛；不写回学习结果 | 弱反例下是否继续调用一条初始生活规则的只读估计 | 新地点下是否允许一条有来源但低置信 affordance 进入候选 | RuleSeed 原始置信/来源不变；无在线 revision、forget、无限搜索或新规则创建 |

互惠与具名承诺两类在 M4B 只以 pure assessment counterfactual 证明估计/阈值责任，因本 Packet 明确不实现关系、承诺形成或社会行动；这些 assessment 不能进入普通成人 survival rule seed，也不能产生 candidate。若后续 M6 提供合格 actor-private evidence，才可沿相同调节接口接入，不得回改本批 holdout。

每类均固定世界、其余五类 prior、规则、候选、随机输入和显示字段，只改该类显式值；最早差异必须发生在该类登记的 estimate/salience/threshold/Goal transition，且两个情境不能只是改名或重复同一物理例。出现以下任一情况即删除当前候选轴表示并回到同一 D3 责任重设计：两个情境均无专属最早差异；与另一轴消融结果相同；只改变事件文案/显示名/choice hash；直接改变动作或 hard feasibility；方向不单调且 pack 未声明；只在校准 seed/actor ID/职业/社会类型上成立。不得以删除候选轴为由丢失 D3 已确认的产品责任；找不到可证伪表示时 M4B 停止并保持该责任 `UNKNOWN`。

### 新生儿、兼容、回退与独占写入

- 成人初始化 gate 只读取权威 actor lifecycle：step 0 `stage=capable` 且达到配置 maturity 的初始居民才可收到 `adult_initialization_prior` 和成人 rules。`dependent` 初始居民与运行中 `actor_born` 不收到成人 personality/rule/knowledge 事件，不复制父母/照料者 pack 行、legacy profile、practice memory、关系或社会身份；reducer 只建立显式空的 age-appropriate v8 actor container。
- `actor_grew` 不得静默补成人常识。由 dependent 成为 capable 后若要初始化，必须由未来具名 pack/event 和独立成长 Gate 明确授权；本 Packet 保持无成人 rules，并以 remain/无已知可供性等既有可解释边界处理，不使用中点、父母值或 ID 派生 fallback。
- v8 缺 integration/personality/rule pack、actor coverage/成人分区错误、source/置信/适用域缺失、hash/fixture/seed/window/stop 不匹配、出现 legacy/default/choice-seed fallback 或社会答案 seed 时，必须在 root/首写前 fail closed。回退是停用 v8 并继续使用 byte-exact v1—v7，不是 downcast v8 snapshot/event。
- M4B 新增文件预计为 `resident_adult.py`、`resident_adult_fixture.py` 与聚焦 tests；`contracts.py`、`model.py`、`state.py`、`engine.py`、`journal.py` 仅允许新增 v8/version dispatch、事件校验、reducer/snapshot 与冻结 M4A 的窄接线。`civilization.py`、legacy profile/practice、M4A pure Need/Goal/candidate/feasibility/comparison 算法、game-read/service/server/UI、results 和 archive 保持只读；若必须改变冻结路径，先在本 REQ 记录新 blocker 而不是直接修改。

### 预注册验证、迁移/删除 Gate 与 Stop

- calibration 与 holdout 各使用独立 fixture set、seed、12-step 观察窗、零容差、内容 hash 与 stop rule；holdout 打开后任何 prior/rule/阈值/fixture 改动必须新版本重跑。所有值只可处于 `CALIBRATION_ONLY` 或 `PROPOSED_FOR_HOLDOUT`，不提升为产品默认。
- 验证至少覆盖：六责任逐项双情境单轴/消融；不同显式 prior/rules 的成人都能完成最低 nutrition/thermal 生存链；交换 ID 或删除/改显示名而保持 causal pack 不变时机制等价；seed 无社会答案；choice seed 缺失仍可运行且不得被读取；adult/dependent/newborn 分区；same-seed bytes、event-prefix replay、verified snapshot continuation；旧 E13/profile/civilization contracts；v1—v7 与 M4A 全回归。
- Stop 只在成人差异能由具名 prior/rule/source/estimate/threshold/Goal 父因解释、不同成人不靠 ID/职业/社会类型且最低生存可行动、新生儿未获成人知识、六责任候选表示均通过删轴 Gate 后成立。停止时不进入 M5，不实现任何结果学习、关系、暴力、群体、public read/API/UI 或 production。

## Packet 4A First Checkpoint：Need、Goal 与情境化 Selector

### 只读核对、基线与进入决定

- `CURRENT_EVIDENCE` M2 `config-v4 → state-v4 → event-v2 → evidence projection v1` 仍是正 tick 零写入的 `FOUNDATION_ONLY`；M3A `config-v5 → state-v5 → event-v3 → projection v2` 和 M3B `config-v6 → state-v6 → event-v4 → projection v3` 是互不改义的 reference slices。v5/v6 的未脚本化主体只生成 `remain`，scripted driver 直接追加并强选 candidate/spec；它不是 Need/Goal/selector。M4A 不在 v4/v5/v6 原位加字段或改变冻结 fixture，而采用 opt-in `config-v7 → state-v7 → event-v5 → evidence projection v4`，从 exact config-v3 显式建立新 run，复用冻结 M3 body/ecology 的验证器、物理 operation 和结算语义。
- `CURRENT_EVIDENCE` 当前 `_build_candidates` 对 v5/v6 直接返回单一 `remain`；v3 的自主候选是 food due/take/care/shortage/mine/move/remain 的资源阈值分支，`_select_candidate` 再以固定 band 和 stable hash 选中。代码没有 NeedSignal、持续 Goal、主体已知 feasibility 或 pairwise comparison。fresh v3 live 连续 12 次玩家 `wait` 已于本 checkpoint 独立复算：96 次选择 = 80 次 NPC `remain-and-observe` + 12 次玩家 wait + 3 次 `extract-one-ore` + 1 次 move，即 92/96（95.8%）表现为等待；相关 live/read/body/ecology 冻结合同 31/31 PASS。
- `CURRENT_EVIDENCE` World Step resolver 的权威顺序保持 `time → ecology loss → all prepare → all attempt → single resolver → all settlement → all primary facts → exposure/body`。prepare 共享同一 frozen public snapshot；resolver 只按已提交物理 claim、容量和 deterministic conflict rank 结算，不做 max utility、不 backfill、也不因同 step 释放容量而重排。M4A 只能替换 prepare 内的认知/选择上游，不能移动 attempt/settle/fact/body 屏障。
- `CURRENT_EVIDENCE` reducer 已把 actor-private observation/belief/memory/last decision 写入 deterministic snapshot，并可由完整 event prefix 或 verified snapshot continuation 恢复；当前 candidate/selection 事件已将语义候选、物理承诺、body effects 和选择绑定到 attempt。M4A 的 Need/Goal/feasibility/comparison 必须沿这条 private reducer/replay 边界新增，不得另建 UI/session 真值。
- `CURRENT_EVIDENCE` `mcsk-game-read-v1` 的实现与负向测试都 exact 拒绝非 config/state v3；current live session/API 也以该 DTO 为冻结合同。M4A 不放宽 `game_read.py`，不把 v7 悄悄伪装成 v3，也不改当前 public live session。所谓 live integration 仅指新增独立 v7 reference live factory 复用同一玩家 intent 入口；公开 read-v2/UI/API 仍是后续具名 Gate。
- `DECISION` 当前 branch `codex/REQ-20260804-resident-agency-system` 与 canonical REQ 一致。dirty baseline 全部属于同一 active REQ 的 Packet 2/3A/3B、生成索引或正式实验重建，作为 protected baseline 原样保留；不 reset/clean/stash/broad stage。无外部 blocker，进入顺序固定为 `Need → Goal → candidate → feasibility → comparison → live integration`，每层先制造并记录第一个预期失败，再做最小修复。

### v7 接口与单一责任链

```text
frozen own body + actor-local evidence
  -> need_signals_derived
  -> goal_transitioned
  -> candidates_generated
  -> candidate_feasibility_assessed
  -> candidates_compared
  -> candidate_selected
  -> action_attempted
  -> world_step_resolved
  -> action_settled
  -> primary facts / ecology exposure / body transition
```

| 层 | v7 最小接口/状态 | 权威输入 | 必须保留的解释与反事实 | 禁止退化 |
| --- | --- | --- | --- | --- |
| `NeedSignal` | `signal_id, actor_id, domain, current_condition, acceptable_range, direction_and_rate, estimated_time_to_harm, reversibility, certainty_and_evidence, currently_blocked_by, source_event_ids` | 本人 frozen body、上一 body transition/root、本人当前可见证据、agency pack | nutrition/thermal/injury 单改量首先只改变对应 NeedSignal；每项值和 blocker 可追父事件 | 直接输出动作；读取 UI；总 stress/health；目标词或 fixture 结果代理 |
| `Goal` | `goal_id, actor_id, status, target_condition, originating_need_event_id, horizon_or_deadline, progress_evidence_event_ids, competing_goal_ids, transition_reason, prior_goal_event_id, abandon_pause_replace_conditions` | 当前 NeedSignals + reducer 中本人 goal head/history | `active/paused/completed/failed/replaced` 均有具名原因；同一未结束 goal 跨 step 保持 ID；紧急可逆/不可逆条件可 pause/replace，条件解除可 resume | 每 tick 无条件重建；候选或 UI 反写目标；把所有 need 压成 utility |
| candidate | 复用六个冻结语义字段和每 signature 物理/body commitment；v7 另记 `origin_evidence_event_ids, affordance_id, contributing_goal_id` | 本人的 seeded survival-affordance knowledge、已观察对象/资源/相邻路径、本人当前能力/持有物 | 相同 Need/Goal 因知识或已知路径不同生成不同集合；signature 只描述物理 primitive/本地对象或路径 | 全局资源/路径、隐藏结果、target/goal/holdout/script/tick 词、玩家凭空注入 candidate |
| feasibility | 每 candidate 为 `startable | known_blocked`，记录 `blocker_codes, evidence_event_ids, uncertainty` | 只用主体已知的 body/tool/resource/time/path/当前位置与 blocker | 已知不可开始项先隔离但仍保留为未选证据；主体误以为可行而世界实际不可行时允许进入 attempt 后由 resolver/settlement 失败 | 用权威全图替主体预知；软规范当物理锁；失败前偷偷删掉来源候选 |
| comparison | `context_id, feasible_signatures, pairwise_relations, nondominated_frontier, preserved_unselected, unresolved_signatures, tie_break_record` | 当前 Goal、need harm horizon/reversibility、候选 progress/time/risk/uncertainty/resource opportunity evidence | 先硬约束；再按情境逐对比较，记录每一胜负/不可比理由；至少保留一个未选项；只在 source-backed frontier 仍不可比时 keyed tie-break | 万能 scalar/utility；random 扩候选、补路径或保证结果；丢弃未选项 |
| selection/live | `choice_source = autonomous_comparison | player_input`；玩家 input 只引用已生成且 startable 的 signature | 同一 candidate/feasibility/comparison chain；alive/action eligibility | player 与 NPC 都产生同一上游事件并进入同一 attempt/resolver/settle；玩家 wait 有 `player-requested-wait` 选择理由 | append/force 新 candidate；玩家绕过 attempt/settle；死亡玩家伪造 action |

首批 actor knowledge 只允许 fixture-bound、带来源的 survival affordance seeds：本人知道的具名资源源、可消费的本人库存、具名工具、相邻路径、地点可执行的 rest/warm/transform primitive。它不是 M4B RuleLibrary，不支持学习、观察后泛化、规则修订、关系或社会常识；缺 seed/来源/hash 在 root 前失败。`remain` 不是无来源 fallback：只可由 `need-without-known-affordance`、`all-known-options-hard-blocked`、`goal-not-actionable-this-step`、`pending-movement` 或玩家 `player-requested-wait` 等 exact reason 产生，并保留被阻塞/未选候选。

### D7 A 责任注册与参数分区

M4A 创建三组内容 hash 独立的 v7 packs；每组各有 `CALIBRATION_ONLY` 与 `PROPOSED_FOR_HOLDOUT`，共享 execution partition 但不得共享 pack ID/hash。M3A/M3B 已打开的 pack 不增补 fixture/seed，避免把新批次追写进冻结 preregistration。

| 责任 ID | 唯一 owner / stage / effect | 明示输入与禁止影响 | calibration / holdout | 迁移与回退 |
| --- | --- | --- | --- | --- |
| `m4a-body-integration-v1` | Body adapter / post-primary facts / 只计算 frozen M3 channels/capabilities | v7 actor/location/resource profile；禁止 goal/selection 写 body | `mcsk-resident-agency-calibration-v1` / `2026080502`；`mcsk-resident-agency-holdout-v1` / `2026080592` | 新 pack/version；不改 M3A/M3B pack，不 downcast state-v7 |
| `m4a-ecology-integration-v1` | Ecology adapter / authoritative feasibility+post-fact exposure / 只计算 frozen M3B resource/location/risk | v7 source/tool/path/location/recipe/loss；禁止读取 need/goal 或 selector rank | 同上、两分区 seed 不重叠 | 失败 pack 进 `REJECTED/HISTORY`；显式恢复独立 v6 run |
| `m4a-agency-v1` | Agency / prepare-private / Need、Goal、knowledge、feasibility、comparison、tie-break | exact acceptable ranges、harm horizons、reversibility、goal transition、candidate primitive registry、blocker vocabulary、contextual pairwise policy、tie-break domain、knowledge seeds；禁止 world mutation、UI/read、人格/学习/关系/社会字段 | 同上；12-step window、tolerance `0`、stop `stop-after-m4a-survival-counterfactuals-and-wait-distribution` | holdout 打开后任何算法/值/fixture/seed/window/stop 变化必须新版本全量重跑；无 legacy/default fallback |

所有 pack 必填 `pack_id/version/owner/status/source/content_hash/preregistration/values`，execution 必填 `mode/fixture_set_id/seed/observation_window_ticks/tolerance_u64/stop_rule/pack_ref`。需要阈值、harm horizon、comparison policy 或 tie-break identity 不确定时保持 `UNKNOWN` 并拒绝启动，而不是取 legacy 值、零值、区间中点或代码默认。random key 固定含 `execution seed + world_step + actor_id + active_goal_id + sorted frontier signatures`，只解有来源且 startable 的 nondominated frontier；同 snapshot/config/seed 重放必须 byte-equivalent。

### 反事实、等待分布与逐层首败

| 顺序 | 单一关键改变量 | 必须先变化/保持不变 | 失败信号 |
| --- | --- | --- | --- |
| 1 Need | 同 actor/location/knowledge/seed 仅改 nutrition、thermal_load 或 injury 一个通道 | 对应 NeedSignal 的 condition/rate/harm horizon 先变；其他 Need、Goal/candidate 在不越 transition 条件时保持 | selector 先变；无 need event；非目标 need 漂移 |
| 2 Goal | nutrition goal active 后只让 thermal harm horizon 越过具名紧急边界，再解除 | nutrition `paused`、thermal 新 `active`；解除后 thermal complete/pause 且 nutrition resume，均引用 prior head 和具名原因 | 每 tick 换 ID；无 pause/replace 原因；万能 rank |
| 3 candidate | 保持同 body/need/goal，只改本人知道的 source/path/tool affordance | 只增删由该证据支持的物理候选；不知道者不能远程生成；无 affordance 时只有具名 remain/blocked evidence | actor ID/fixture/tick/目标词决定脚本；全图泄露 |
| 4 feasibility | 保持候选，只改本人已知 tool/path/capability blocker；另做 stale belief | known blocker 先标 `known_blocked`；stale belief 仍可 start/attempt，实际失败由 resolver/settlement 说明 | 权威真值替主体预知；被阻塞项无记录；失败也产生 fact |
| 5 comparison | 保持 startable 集，只改 harm horizon/reversibility/progress/risk/uncertainty 中一个情境证据 | pairwise relation 与理由局部变化；不相关 pair 保持；仍不可比才 keyed tie-break；至少一个未选项保留 | 单一 utility 分；random 选 blocked/无来源项；未选项消失 |
| 6 live | 相同 v7 state/candidates 分别用 NPC autonomous 与玩家 input 选同一 signature | choice source 不同，Need→Goal→candidate→feasibility→comparison 和 attempt→settle 链结构相同；玩家输入不新增 signature | player bypass；脚本 candidate；UI 改 goal/body |
| 7 12-step/replay | v3 control 与 v7 reference live 都连续 12 次玩家 wait | v3 control exact 保持 `80 NPC remain + 12 player wait + 3 take + 1 move`；v7 恰有 96 selections、12 player-requested wait，所有 NPC remain 有具名 reason，且 NPC remain 少于 80；calibration 冻结后记录完整分布 golden，holdout 只按预注册 invariant 验证 | 旧 v3 bytes 漂移；v7 remain 无因；以目标词/脚本追数；snapshot/replay 分叉 |

逐层首败登记从本 checkpoint 起是强制收据；测试先红、修复后绿，不把下游失败当上游补丁理由：

| 层 | 首个预期失败测试/证据 | checkpoint 状态 | 完成时必须回填 |
| --- | --- | --- | --- |
| Need | `test_resident_agency_need.py`：单通道无法形成 NeedSignal | `FIRST FAIL 2026-08-05`：3 个测试在 collection 时以 `ModuleNotFoundError: mcsk_ecosystem.resident_agency` 失败；selector untouched | `FIXED`：新增 exact pure Need policy/derivation；nutrition/thermal/injury 单改量、acceptable no-signal、determinism/detachment 3/3 PASS |
| Goal | `test_resident_agency_goal.py`：无持久 goal head/pause/replace | `FIRST FAIL 2026-08-05`：3 个测试在 collection 时以 `ImportError: cannot import name transition_goals` 失败；Need 3/3 仍 PASS | `FIXED`：新增 exact goal policy 与持久 lifecycle；pause/resume same ID、known-blocker replace、determinism/detachment 3/3 PASS（Need+Goal 6/6） |
| candidate | `test_resident_agency_candidates.py`：v6 仅 remain/旧 v3 阈值分支 | `FIRST FAIL 2026-08-05`：3 个测试在 collection 时以 `ImportError: cannot import name generate_agency_candidates` 失败；Need+Goal 6/6 仍 PASS | `FIXED`：actor-local knowledge/path 产生不同物理候选、无知识仅具名 remain、无 goal/script/fixture 语义泄漏，3/3 PASS（累计 9/9） |
| feasibility | `test_resident_agency_feasibility.py`：无主体已知 blocker 事件 | `FIRST FAIL 2026-08-05`：3 个测试在 collection 时以 `ImportError: cannot import name assess_candidate_feasibility` 失败；上游 9/9 仍 PASS | `FIXED`：known zero/path/tool 具名阻塞、unknown balance 保持 startable、全候选保留/detached 3/3 PASS（累计 12/12） |
| comparison | `test_resident_agency_selection.py`：固定 band/hash，无 pairwise evidence | `FIRST FAIL 2026-08-05`：3 个测试在 collection 时以 `ImportError: cannot import name compare_agency_candidates` 失败；上游 12/12 仍 PASS | `FIXED 2026-08-05`：先 subject-known hard filter，再以 harm window/progress/time/reversibility/risk/uncertainty/resource opportunity 建 contextual partial order；只对有来源的 nondominated frontier keyed tie-break，未选项逐项保留原因；3/3 PASS，Need→comparison 累计 15/15 PASS |
| v7 contract/event | `test_resident_agency_contract.py`：无 config-v7/event-v5/state-v7/pack binding | `FIRST FAIL 2026-08-05`：3/3 在 root reducer 以 `ContractViolation: world_initialized payload fields are invalid` 失败；journal 尚未提交 root；root 修复后的首个 lifecycle fail 为 comparison direct parent 未注册 | `FIXED 2026-08-05`：独立 config-v7/state-v7/event-v5/projection-v4、calibration/holdout exact pack、Need/Goal/knowledge/feasibility/comparison private reducer head 和 selection→attempt/settle 父链已接通；contract 3/3 + lifecycle 2/2 PASS，全部 M4A 专项累计 20/20 PASS |
| live/replay | `test_resident_agency_live.py`：current driver append+force candidate | `FIRST FAIL 2026-08-05`：新建 3 个 same-chain/移动来源/12-step wait 测试，collection 以 `ImportError: cannot import name advance_resident_agency_live_world` 失败；未写 journal | `FIXED 2026-08-05`：choice policy 进入 D7 pack，玩家 wait/move 只引用本轮 generated + startable signature，invalid path 首写前拒绝，随后仍进统一 attempt/resolver/settle；calibration exact golden 与 holdout invariant、event replay、verified snapshot、same-seed bytes、public/self/audit 全部 PASS；live 5/5 + replay 3/3，M4A 累计 28/28 PASS |

`CALIBRATION FREEZE 2026-08-05`：`mcsk-resident-agency-calibration-v1 / seed 2026080502 / 12 steps` 已冻结；96 selections = `remain 87 + consume_resource 5 + move 4`，其中玩家 `player-requested-wait` 12、NPC remain 75；选择理由 exact 为 `all-known-options-hard-blocked 43 / contextual-partial-order 9 / goal-not-actionable-this-step 12 / need-without-known-affordance 20 / player-requested-wait 12`。对应 golden test PASS；从此点起不得修改 M4A 算法、pack values、calibration fixture/seed/window/stop，只能按预注册 invariant 打开 holdout 或修复不改变语义的证据/文档问题。

### 独占写入、实施顺序与回退

| 主题 | Packet 4A 唯一写入路径 | 限制 |
| --- | --- | --- |
| v7 config/packs | `mcsk_ecosystem/model.py`、新增 `mcsk_ecosystem/resident_agency.py` | v1—v6 factory/migration bytes 冻结；三组责任 pack exact、缺包 fail closed |
| event/replay/privacy | `mcsk_ecosystem/contracts.py`、`mcsk_ecosystem/journal.py`、`mcsk_ecosystem/resident_action_read.py` | event-v5/projection-v4 只服务 v7；Need/Goal/knowledge/compare actor-private；v1—v4 负向合同不放宽 |
| reducer/World Step | `mcsk_ecosystem/state.py`、`mcsk_ecosystem/engine.py` | 只在 prepare 内插入 M4A 链；resolver/settlement/primary facts/ecology/body 顺序不变；source >2,000 行依既有 `@section` 定点修改 |
| player choice seam | `mcsk_ecosystem/intent.py`、`mcsk_ecosystem/live_mine_world.py` | 保留 v3 `IntentDirective` 兼容；v7 choice input 只引用正常候选；`live_session.py`、`game_read.py`/v1 DTO 只读 |
| fixtures/tests | 新增 `mcsk_ecosystem/resident_agency_fixture.py`、`tests/test_resident_agency_*.py`；必要时定点扩展 frozen-version/core/world-step/live tests | 不改 M3 fixture 预期；calibration/holdout 先后隔离；禁止脚本目标词 |
| durable docs/index | 本 REQ、新增 `docs/systems/resident-need-goal-selector-foundation.md`，完成时定点同步 roadmap、README、AGENTS/prototype/docs/process insight；`.cursor/rules/auto_index/**` 只由 code-indexer | 不声明产品接受/production，不手改 generated index，不 broad stage |

实施只按 `Need → Goal → candidate → feasibility → comparison → live integration` 串行开 Gate；每层先加单条件/负向/replay 测试并登记首败，再最小实现，再复跑所有已完成层。任何一层失败只回到最早责任，不以 selector 权重、额外 candidate 或 UI 文案补偿。完成验证顺序为 M4A 专项 → M2/M3A/M3B + world-step/core/movement/live frozen tests → 12-step v3/v7 distribution → same-seed event replay + verified snapshot continuation → quick/full/experiment 限制检查 → code-indexer → forbidden-scope/target-word scan → `git diff --check` 与逐文件 diff。

回退以版本隔离完成：未发布 v7 run/fixture 可放弃，运行显式恢复独立 v6 ecology reference 或 v3 live；绝不 downcast event-v5/state-v7 archive，不把失败 v7 pack 的值回填旧版本，也不清理同 REQ protected baseline。若某层未过，只撤销该层尚未接受的 v7 专属实现/fixture，已通过的上游事件合同和冻结 v1—v6 不动。Stop 仅在最小生存 calibration/holdout fixture 能逐 actor 解释非 remain 与每个 remain、玩家/NPC same-chain、12-step distribution、snapshot/replay 和旧回归全部通过后成立；随后停止，不进入学习、人格、关系、社会、暴力或领导层。

## Packet 3B First Checkpoint：最小生态、资源与庇护支撑

### 只读核对结论与进入决定

- `CURRENT_EVIDENCE` M2 的 `config-v4 → state-v4 → event-v2 → evidence projection v1` 仍是零行为 `FOUNDATION_ONLY`；M3A 的 `config-v5 → state-v5 → event-v3 → evidence projection v2` 是 exact-field 的 `M3A_REFERENCE_ONLY`。v5 正 tick 只接受预注册 scripted body 操作，明确拒绝 `take_resource`、`transfer_resource` 和一般采集。M3B 不在 v4/v5 内追加字段或重解释既有 event/state，而采用新的 opt-in `config-v6 → state-v6 → event-v4 → evidence projection v3` 组合层；v6 从 exact config-v3 显式创建新 run，同时嵌入未改义的 M3A body contract 和独立 M3B ecology contract。
- `CURRENT_EVIDENCE` World Step 的共同屏障保持：每步恰好一个 `time_advanced`，`tick == world_step`，全员基于同一冻结 public snapshot prepare/attempt，经单一 resolver、全体 settlement、全体 primary facts 后，才发布 v6 的地点暴露/劳动/风险结果并进入 M3A body transition。一个 World Step 不是现实秒；M3B 的采集时间、损失间隔、热暴露、风险窗口和 fixture 观察窗都必须以显式整数 tick 登记，不能读取 legacy `consume_interval_ticks=60`、`environment_loss_interval_ticks=97` 或 `cycle_ticks=100` 作为 fallback。
- `CURRENT_EVIDENCE` M3A 身体接口已能消费实际 `food`、`water`、`thermal_support`，处理实际 rest/basic-care/movement、逐通道 capability 和 injury exposure。M3B 只通过这些已结算事实、actor 的真实 `location_id`、显式地点暴露和直接父事件影响身体；不直接写 nutrition/hydration/thermal/fatigue/injury，不修改 base capability，也不从建筑名、职业、天气/季节标签或 UI 推断效果。
- `CURRENT_EVIDENCE` 现有账户只保存非负整数余额，`resource_transferred` 同时核对 source/destination before/after 并原子减一端加一端。账户种类已有 environment、location、actor 与 consumed/loss/transformed sinks；v3 的 actor account 随 actor 移动，移动必须逐相邻节点且未完成时仍在起点。M3B 保留这份单一余额权威：所谓“在途”是 actor 持有物进入显式路线节点后的互斥审计分类，不复制第二份余额，也不创建无地点途中状态。
- `CURRENT_EVIDENCE` legacy food/ore/marker 语义必须保持：food 可由同场 location/environment 转入 actor、由 actor 转入 `sink:consumed`，dependent 只能消费自身持有；ore 只在 mine 从 `env:mine` 实际转入 actor 并受携带容量限制；marker 只是普通可数物，默认 selector 不消费/生产它，E02 仅以同物理上下文的已结算转移让观察者修正信念。legacy 环境损失每 97 tick 只从存活 actor 的 food/ore 选一单位移入 `sink:loss`，marker 不参与；v5 不运行该 loss。v6 必须用自己的显式 loss pack，不改这些旧语义。
- `DECISION` v6 fixture 不使用静态作物或季节占位：legacy `field_food`/`outpost_environment_food` 字段为兼容保留但在 M3B fixture 置零，首批食物使用具名有限野外食物源；水、燃料和矿物也来自具名有限 environment account。没有资源再生、降雨补水、作物成熟或季节事件。最小生态只需在预注册窗口内持续推进、结算供给/风险/恢复并保持账本闭合，不冒充无限可再生生态。
- `DECISION` v6 的最低限度温度是 fixture-bound 的地点物理输入：每个地点完整声明环境温度/暴露、保温、占用容量与是否可执行燃料转化；身体 pack 的被动热量字段在 v6 中不充当第二环境真值。v6 先发布地点/暴露事实，再把该事实作为 body transition 的直接原因。住所效果要求 actor 实际进入具名地点且通过容量 resolver；删除或改名 building/shelter 显示标签不得改变轨迹。燃料必须先实际采集/搬运并经显式 recipe 转为 `thermal_support`，再由已结算 body warming 消耗；“进入住所”不清零热负荷。
- `DECISION` D7 A 由两组责任分离的完整包执行：body-integration 与 ecology 各有 `CALIBRATION_ONLY` 和 `PROPOSED_FOR_HOLDOUT`，两组共享同一 execution partition 但 pack ID/hash 独立，fixture/seed 不重叠。每个地点容量、每个源存量、采集量/工具/最低 labor、recipe、损失间隔/量、风险条件/roll/magnitude、观察窗、容差和 stop rule 均为 exact 必填；缺失、额外字段、跨批绑定或 hash 漂移在 root event 前失败。此授权允许提出参考候选值，不把任何值提升为 `ACCEPTED_FOR_NAMED_PACKET`。
- `NO BLOCKER` Owner 当前 Goal 已明确选择 D2 A 的 M3B 并关闭实施授权。当前 dirty baseline 均属于同一 active REQ 的 Packet 2/3A、生成索引或正式实验重建；全部保留，不 reset/clean/stash/broad stage。M4 selector、疾病、完整天气/季节、作物、人格、学习、关系、领导、service/server/game-read/UI 和 production 继续由具名 gate 阻塞。

### 资源账户、转化与守恒合同

| 状态/流 | v6 单一权威 | 必须证明 | 禁止退化 |
| --- | --- | --- | --- |
| 环境存量 | 具名 environment account + 具体 location | 初值、当前余额、最后事实；采集后环境等量减少 | source 标签直接给 actor 加库存；隐藏再生 |
| 持有库存 | location/actor account | 实际持有人/地点、非负余额、可达性和携带容量 | 仓库/职业/建筑标签产出；远程取物 |
| 在途库存 | actor account 的同一余额 + actor 所在显式路线节点/pending movement 的只读分类 | 离开源地、逐节点位置、携带者、抵达前未进入目的地 | 第二份 cargo 余额；动画坐标；截止日自动抵达 |
| 消费 | `sink:consumed` | 只能由已结算 consume 转入且 sink 单调不减 | 只改身体不扣资源；从 sink 取回 |
| 转化 | `resource_transformed` + 具名 recipe + `sink:transformed` 输入账 + 具名输出账户 | 所有 input before/after、recipe 比率、output before/after 同一原子 fact 重算；输出只能来自本 fact | 免费 thermal support；多 primary fact 半完成；任意输出 resource |
| 损失 | 显式 ecology condition/attempt/settlement + `sink:loss` | pack-bound tick/对象/量、source 同量减少、loss sink 同量增加 | 复用 legacy 97 tick；无事件扣减；负库存 |

对每种资源 `r`，非转化流满足 `Σall_accounts(r)` 在 transfer/consume/loss 前后不变，因为 consumed/loss 也是账户；转化另按 recipe 做逐项流量复核：`closing_available(r) = opening_available(r) + transform_output(r) - transform_input(r) - consumed(r) - lost(r)`，且 environment→inventory、inventory→route actor、route actor→destination 都只是账户间转移。任何可用库存增加若不能追到环境减少、同一 recipe 输出或实际转入即失败；M3B 不实现 sink recovery、边界注入或资源再生。

### 反事实、切片顺序与逐层 Gate

| 顺序 | 首批机制与唯一关键改变量 | 必须观察到 | 失败信号 |
| --- | --- | --- | --- |
| 1 温度/住所/燃料 | 同 actor/body/seed 只改实际地点暴露、住所容量或一单位 fuel 是否完成转化/消费 | 露天严寒累积；实际进入有保温的地点后恶化减慢；有燃料时通过 settled transform+consume 向 0 恢复 | 屋内外无差；改 building label 改轨迹；无燃料取暖；进入即清零 |
| 2 水 | 只改具名 water source 是否同场可达或 actor 是否实际饮用 | 可达采集使源减/actor 增；drink 使 actor 减/consumed 增并改善 hydration | 远程取水；无扣账恢复；无源补水 |
| 3 可达采集/搬运 | 只改路径、工具、effective labor/carry 或路线节点 | 采集占一个主行动且经 resolver；源减、actor 增；携物逐节点移动并在路线节点归为在途，抵达/交付后才进仓 | 无工具/无 labor/超容量仍成功；跳点；目的地提前增加 |
| 4 风险与损失 | 只改 pack-bound 风险条件/roll 或 loss condition | 采集/负重移动风险只在具名已结算行动后形成 exposure/body 后果；损失从 source 进入 loss sink | 风险默认或 actor 顺序决定；失败也获益；无事件扣资源 |

每层先写 calibration/holdout 的成功、失败、边界、单条件反事实和守恒负向测试，再补最小实现；每层完成后复跑 M2/M3A、movement、food/ore/marker 与 snapshot/replay 专项。若失败，只修最早的 config/pack→可达性/capability→attempt/resolver→primary fact→ecology exposure→body transition→projection 层，不跨层添加补偿规则。疾病、完整天气/季节和作物状态在 config/state/event 中出现任何权威写入即整包失败。

### 独占文件、只读边界与回退

| 主题 | Packet 3B 唯一写入路径 | 限制 |
| --- | --- | --- |
| v6 config/pack | `mcsk_ecosystem/model.py`、新增 `mcsk_ecosystem/resident_ecology.py` | v1—v5 factory/migration bytes 冻结；v6 body/ecology packs 全显式且仅用于 prereg fixtures |
| event/replay/privacy | `mcsk_ecosystem/contracts.py`、`mcsk_ecosystem/journal.py`、`mcsk_ecosystem/resident_action_read.py` | event-v4/projection-v3 只服务 v6；不得放宽 event-v1/v2/v3 和 projection-v1/v2 负向合同 |
| reducer/World Step/body adapter | `mcsk_ecosystem/state.py`、`mcsk_ecosystem/engine.py`、仅在必须保留 v5 byte-exact 的兼容入口处定点扩展 `mcsk_ecosystem/resident_body.py` | v6 在 all-primary-facts 后加 ecology exposure，再调用冻结 body 语义；v3/v4/v5 屏障与输出不变 |
| fixtures/tests | 新增 `mcsk_ecosystem/resident_ecology_fixture.py`、`tests/test_resident_ecology_*.py`；必要时定点扩展已有 config/contracts/body/movement/core tests | calibration/holdout fixture+seed 隔离；旧 fixtures 不改预期，只复跑 |
| durable docs | 本 REQ、新增 `docs/systems/resident-ecology-resource-foundation.md`；完成时定点同步 roadmap、ecosystem README、AGENTS/prototype/docs 入口 | 只声明 M3B Python reference/evaluation 事实；不进入 M4/production |
| generated index/evidence | `.cursor/rules/auto_index/**` 仅由 `scripts/generate_code_index.py`；`results/**` 仅由正式 runner | 不手改、不 broad stage；按 runtime/tests/docs/index/results 分组审计 |

`movement.py`、`civilization.py`、`game_read.py`/`mcsk-game-read-v1`、live/service/server/UI、历史 work item/归档和理论 K2/K3 均只读。若专项测试证明必须扩大路径，先在本节登记原因、最小新增路径和兼容影响再改；不能以便利为由顺手接 agency 或公开接口。

回退以版本隔离完成：失败的 calibration pack 进入 `REJECTED/HISTORY`；holdout 打开后任何算法、值、fixture、seed、观察窗、容差或 stop rule 变化必须新版本重跑。运行回退是放弃/删除未发布 v6 run 并显式恢复独立 v5 body-only 或 v3 legacy run，不 downcast event-v4/state-v6 archive，不用旧值填补缺包。每一切片可只撤销尚未通过的 v6 专属模块/fixture，已冻结 v1—v5、Owner dirty baseline、历史结果和 M3A 收据不动。

### 验证与停止边界

验证顺序固定为：M3B 新专项 → M2/M3A 专项 → core/world-step/movement/snapshot/replay/legacy golden → `verify quick` → `verify full` → E01—E15 正式重建/status → code-indexer → forbidden-scope scan → `git diff --check` 与逐文件 diff。专项必须覆盖严寒/住所/燃料、资源不可达、工具/labor/carry、采集与搬运风险、饮水/取暖恢复、转化/消费/损失、无来源增量、in-transit 不重复、同 seed replay、verified snapshot continuation、food/ore/marker 原语义、building-label 消融，以及 disease/weather/season/crop 权威字段和事件零写入。

Stop 只在 calibration/holdout 两组均按预注册持续推进到观察窗、所有 M3B 反事实与逐资源账本通过、snapshot/replay 和旧回归通过、文档/索引/实验限制同步完成时成立。Stop 后不创建 Need/Goal/selector，不开始 agency，也不把参考参数提升为产品接受或 production。

### Packet 3B 完成回执（2026-08-05）

- `COMPLETE` 新增 opt-in `config-v6 → state-v6 → event-v4 → evidence projection v3`，仅在显式 M3B reference fixture 中将冻结 M3A body contract 与独立 ecology contract 组合；v1—v5、projection-v1/v2 与 `mcsk-game-read-v1` 未迁移或改义。
- `COMPLETE` body-integration 与 ecology 各有内容 hash 独立的 `CALIBRATION_ONLY` / `PROPOSED_FOR_HOLDOUT` packs；calibration fixture/seed `mcsk-resident-ecology-calibration-v1` / `2026080501` 与 holdout `mcsk-resident-ecology-holdout-v1` / `2026080591` 隔离，缺包、额外字段、跨批绑定或 hash 漂移在 root event 前 fail closed。
- `COMPLETE` 有限野外 food/water/fuel sources、地点温度/暴露/保温/容量、燃料转化、真实消费/恢复、可达采集、工具/labor/carry、逐节点搬运、行动风险和显式损失均以已结算事实生效。building/shelter 显示标签没有写权；温度只经实际地点/暴露事实进入 body transition。
- `COMPLETE` environment/inventory/in-transit/location/consumed/transformed/loss 互斥分类和逐资源账本已覆盖；in-transit 复用 actor 的单一余额并以实际路线节点归类，不创建第二份 cargo。所有可用增量只能追到环境减量、同一 atomic recipe 输出或实际转入；无 regen/sink recovery/隐式注入。
- `COMPLETE` M3B 专项 15/15、M2/M3A/M3B/world-step/core 聚焦回归 69/69、ecosystem 全量 363/363 PASS；`verify quick` 为 ecosystem 363/363 + observer 22/22 + fixed-scene 6/6 PASS。snapshot restore/continuation、event replay、同 seed 确定性、food/ore/marker 旧语义与建筑标签消融均在上述证据中。
- `VERIFICATION` 正式 `experiments --all` 重建与随后只读 `experiments status` 均为 E01—E15 overall PASS。`verify full` 为 21/22 suites；唯一失败是历史 `pilot05-readiness-unittest` 的 dirty-worktree scope gate 看到同一 active REQ 已跟踪的 `results/**`/历史 baseline 变更，其他 Pilot 架构/修订套件及 M3B 机制、守恒、replay 均 PASS；未清理、隐藏或改写 Owner baseline 来绕过该历史 gate。
- `VERIFICATION` forbidden-scope 负向契约确认 disease、完整 weather/season 与 crop 没有 config/state/event 权威写入；legacy field/outpost food 在 M3B fixture 为零，不用静态作物或季节标签冒充后置范围。
- `COMPLETE` 耐久合同见 `docs/systems/resident-ecology-resource-foundation.md`；repository-local code-indexer 以 ecosystem + fixed-scene + scripts roots 全量再生为 35 indexed / 47 skipped / 0 warnings，无手改 `auto_index` 或 broad staging。
- `STOP` 最小生态已按 calibration/holdout 预注册窗口持续运行并通过严寒/庇护、不可达资源、采集/搬运风险、恢复、无来源增量和 replay 反事实。本 Goal 不创建 Need/Goal/selector，不开始 agency；M4 未获授权。

## Packet 3A First Checkpoint：身体稳态参考切片

### 只读核对结论与进入决定

- `CURRENT_EVIDENCE` Packet 2 的 `config-v4 → state-v4 → event-v2 → mcsk-resident-action-evidence-v1` 是 `FOUNDATION_ONLY` 冻结合同：step zero 可初始化/replay/snapshot/read，任何正 tick 在首条写入前失败。M3A 不在 v4 内追加行为，也不把旧 archive 就地迁移；采用 opt-in `config-v5 → state-v5 → event-v3 → evidence projection v2` 新 run，v1—v4 的 bytes、hash、allowlist 与推进语义保持原样。
- `CURRENT_EVIDENCE` 现有 `stress`、`last_consumed_tick`、`stress_death_threshold` 与 maturity/age death 属于 v1—v3 legacy 生命周期；`consume_resource` 只会按固定周期把 `stress` 加一或减二。它们没有饮水、热负荷、睡眠、疲劳、疼痛、伤势等独立通道，也没有通道级因果或能力贡献，不能作为 M3A 的隐藏初始化或 fallback。
- `CURRENT_EVIDENCE` World Step v3 已冻结同步屏障：time → lifecycle/environment → eligible → signal → frozen public projection → all prepare/attempt → one resolver → all settle → all primary facts → independent body effects。M3A 保持“所有 primary fact 之后统一结算身体与死亡”的屏障，不把 resident 顺序、selector 或 UI 顺序变成权威；失败只回到最早的事实/参数/父链责任。
- `CURRENT_EVIDENCE` movement 的当前能力只取 legacy `mobility_u64`，carry 只取 actor 根字段，labor 没有 M3A 权威端口。M3A 将能力拆为 `movement/carry/labor/action` 四个派生能力及逐通道 penalty 明细；只有 v5 feasibility/binding 消费这些值，旧 movement fixture 不改义。
- `CURRENT_EVIDENCE` live mine 的 prevalidation 把“玩家可否选择动作”与“世界可否继续”混为一体：玩家虽仍 alive 但下一步将越过 stress/age 阈值时，helper 会在 engine lifecycle 前拒绝；session 也把玩家死亡当成世界结束。M3A 同时修复这个既有 seam：不可行动或已死亡玩家只能发出 observer `wait` 继续世界，不再伪造玩家 attempt；其他居民、时间、replay 继续推进。v3 lifecycle 数值与旧 fixture 保持不变。
- `CURRENT_EVIDENCE` 当前 event-v2 projection 的 public 会移除 private/audit raw payload，self 只显示自身 private payload，audit 显示全部。M3A 的身体精确值属于 actor-private state；public 只看到自然主义外显事实和 redacted event metadata，self 只看到自身身体 before/after/父因，audit 可看全部。切换视角不得改变 ledger/state hash/后续轨迹。
- `DECISION` 身体通道保持独立：`nutrition`、`hydration`、`thermal_load`、`sleep_debt`、`fatigue`、`pain`、`injury`、`age_ticks`、`alive`；不新增总 `stress`、`health`、疾病或社会解释。每个通道变化都由一条具名 transition event 记录 `before/after/delta/cause`，并直接引用本 step 的时间、环境、已结算消费/休息/照料/受伤事实；死亡是独立不可逆 fact，并引用最后的身体 transition。
- `DECISION` 基础身体操作只复用/扩展 World Step 的显式 intent→attempt→settlement→fact：真实消耗食物/水、rest、warm/cool、basic care，以及测试专用的环境/伤害受控输入端口。恢复必须同时满足已结算事实、实际物资/休息/时间和显式参数；缺资源、错误场景、能力不足或缺 pack 均 fail closed 且不能产生伪恢复。
- `DECISION` D7 A 以两份完整、显式、有内容 hash 的参数包执行：`CALIBRATION_ONLY` 只绑定 preregistered calibration fixture/seeds；`PROPOSED_FOR_HOLDOUT` 只绑定不重叠的 holdout fixture/seeds。M3A 不接受 `UNKNOWN`、`ACCEPTED`、legacy rule、零值、区间中点或代码默认；config 必须显式声明 mode、fixture set、seed、观察窗、容差与 stop rule，mismatch 在 root event 前失败。
- `NO BLOCKER` 当前 Owner Goal 已关闭 M3A 的实施授权；所有写入和验收都可在下列独占边界内完成。D6 production identity/auth/retention、M3A 产品参数接受、M3B 生态、M4 selector 和后续能力仍是具名 gate，不由本 checkpoint 推断。

### 状态、父因、能力与隐私合同

| 责任 | M3A 单一权威 | 必须保留的可证伪信息 | 禁止退化 |
| --- | --- | --- | --- |
| 参数 | config-v5 resident body registry + execution binding | pack id/version/status/content hash、fixture/mode/seed/window/tolerance/stop rule | legacy/default/implicit rate、同批 calibration+holdout |
| 身体状态 | state-v5 actor-private body record | 各通道独立值、上次变化 tick、最近 transition event | 单一 stress/health、UI 副本 |
| 被动演化 | post-primary-fact body transition | tick、环境采样、实际操作 facts、before/after、changed channels、direct parents | actor 顺序、未结算 intent、无父变化 |
| 能力限制 | body state + pack 派生的 capability vector | movement/carry/labor/action 值与逐通道 penalty | 万能 utility、隐藏阈值、修改 legacy base mobility |
| 恢复/受伤 | 已结算 rest/consume/temperature/basic-care/injury fact | 实际消费量、rest 条件、support/supply、injury source、elapsed time | 免费治疗、疾病/专业医疗、口头 claim 直接写身体 |
| 死亡 | alive flag + irreversible death fact | time/place/direct cause/body transition/parents；玩家与 NPC 同规则 | 删除世界、终止 replay、复活默认 |
| 读取 | evidence projection v2 | public redacted；self own exact body；audit all exact + source | public 泄露、recognizer/story 改权威状态 |

### 切片顺序、独占写入范围与回退

实施顺序固定为：`营养/饮水 → 热负荷 → 睡眠/疲劳 → 伤势/恢复 → 年龄/死亡`。每一切片先写单条件反事实和负向测试，再补最小实现；失败时只修最早上游，不跨切片加补偿规则。

| 主题 | Packet 3A 唯一写入路径 | 限制 |
| --- | --- | --- |
| v5 config/pack | `mcsk_ecosystem/model.py`、新增 `mcsk_ecosystem/resident_body.py` | v1—v4 factory/migration bytes 冻结；完整显式 packs 只用于 prereg fixtures |
| event/replay/privacy | `mcsk_ecosystem/contracts.py`、`mcsk_ecosystem/journal.py`、`mcsk_ecosystem/resident_action_read.py` | event-v3/projection-v2 只服务 v5；不得放宽 v1/v2 的既有负向合同 |
| reducer/World Step | `mcsk_ecosystem/state.py`、`mcsk_ecosystem/engine.py` | v5 独立 body path；同步结算屏障和 v3/v4 语义冻结 |
| live eligibility seam | `mcsk_ecosystem/live_mine_world.py`、`mcsk_ecosystem/live_session.py` | 只分离 player intent eligibility 与 world continuation；不改 legacy lifecycle 数值/读 DTO |
| fixtures/tests | 新增 `mcsk_ecosystem/resident_body_fixture.py`、`tests/test_resident_body_*.py`；必要时定点扩展现有 live/lifecycle tests | calibration/holdout seed/fixture 分离；旧 lifecycle fixtures 只读保留并复跑 |
| durable docs | 本 REQ、新增 `docs/systems/resident-body-homeostasis-foundation.md`，必要时定点更新 roadmap、ecosystem README、AGENTS/prototype/docs 入口 | 只声明 M3A reference/evaluation 事实与限制；不进入 M3B/M4 |
| generated index/evidence | `.cursor/rules/auto_index/**` 仅由 `scripts/generate_code_index.py`；结果文件只由正式 runner | 不手改、不 broad stage，generated diff 按 topic 核对 |

`civilization.py`、`game_read.py`/`mcsk-game-read-v1` DTO、service/server/UI、作物/关系/学习/社会/宗教模块、历史 REQ 与归档结果均只读。若测试证明必须扩大范围，先在本 REQ 登记理由与最小新增路径；回退方式是删除 opt-in v5 run/fixture 并继续使用未改义的 v3 或冻结 v4，而不是 downcast 新 archive。

### 预注册 fixture 与回归计划

| 验证面 | calibration | holdout / acceptance | 失败信号 |
| --- | --- | --- | --- |
| 单通道反事实 | 每次只改变 food、water、temperature、sleep/rest、labor、injury、care、age 中一个条件 | 不同 fixture id/seed 重放同一 invariant | 非目标通道无父变化、方向错误、参数跨集使用 |
| 能力 penalty | 单独提高 fatigue/injury/pain/thermal 等，核对贡献与 feasibility | 组合条件只验证已预注册关系，不调参 | 单 stress、隐藏 clamp/threshold、旧 mobility 被写回 |
| 恢复/死亡 | 真实资源消耗+休息+时间恢复；不可逆 death | 边界 tick、缺供给、玩家死亡后其他居民继续 | 免费恢复、alive-but-ineligible 卡死、世界随玩家终止 |
| 父链/守恒 | 每个 changed channel 都可追到 time/environment/settled fact | body/death/recovery 全链 replay | orphan transition、intent 直接改状态、消费不守恒 |
| privacy | public/self/audit 同一 snapshot/event source | view 切换 hash/trajectory 不变 | public exact body 泄露、self 越权、read model 写回 |
| persistence | step-zero、逐步、终局 snapshot + event replay | byte-exact replay/state hash/head 一致 | event schema 混用、snapshot 恢复漂移 |
| legacy | 现有 lifecycle/stress/movement/live/game-read fixtures | quick/full + 既有 E01—E15 status | v1—v4 digest/schema/行为漂移 |

验证顺序：新增 M3A 专项 tests → 现有 lifecycle/live/movement/snapshot/replay tests → `verify quick` → `verify full` → 正式实验 status/必要的 runner → code-indexer → `git diff --check` 与逐文件 diff。Stop 仅在两组预注册 fixture、所有 M3A tests、旧回归和文档/索引限制记录都完成时成立；本 Goal 明确停止在 M3A，不创建 M4 selector、目标或社会解释。

### Packet 3A 完成回执（2026-08-05）

- `COMPLETE` config-v5/state-v5/event-v3/evidence-projection-v2 只在显式 M3A reference fixture 中启用；config-v4 继续正 tick 零写入，v1—v4 与 `mcsk-game-read-v1` 未迁移或改义。
- `COMPLETE` calibration `mcsk-resident-body-calibration-v1` / seed `2026080401` 与 holdout `mcsk-resident-body-holdout-v1` / seed `2026080491` 均实际推进；每次执行只消费与 mode/status/preregistration 完全匹配的 pack。`ACCEPTED`、`UNKNOWN`、跨分区 seed/fixture、缺字段或 hash 漂移继续 fail closed。
- `COMPLETE` nutrition、hydration、thermal、sleep debt、fatigue、pain、injury、age 八通道保持独立；单条件反事实、八通道逐项 capability penalty、真实 movement work、实际 food/water/thermal/basic-care transfer、actual rest、受控 injury、支持恢复、fatal injury 与 age death 均有专项证据，不存在单一 M3A `stress` 写回。
- `COMPLETE` 每个 body transition 保存 before/after/delta、逐 source contribution、capability before/after，并直接引用同 step time、前一 transition、action facts/exposure 与 lifecycle settlement；Reducer 从 pack、当前 state 和直接父事件完整重算，伪造来源不能 replay。
- `COMPLETE` World Step 顺序保持 all prepare → all attempt → single resolver → all settlement → all primary fact → per-body transition/death；玩家 alive-but-next-step-ineligible 或死亡后只接受 observer `wait`，不伪造玩家 attempt，其他居民与世界继续。
- `COMPLETE` public/self/audit 分区、event replay、verified snapshot restore/continuation、不可逆 death、死亡前 pending move cancel、账户/资产保留及 legacy lifecycle/live/movement 回归已覆盖。
- M3A 专项：17/17 PASS；最终 `verify quick`：ecosystem 348/348、observer 22/22、fixed-scene 6/6；最终 `verify full`：22/22 suites PASS。历史 Pilot05 scope 使用一次性替代 Git index 隔离后续授权路径，历史验证器与真实 index 均未修改。
- 正式 `experiments --all` 后只读 `experiments status`：E01—E15 15/15 PASS；current code hash `5a538b9d32aa25d7edf592a4b35e673abb92548702d692113019a61c6671f3a4`，experiment index hash `143fca4818777a57680c071168fbfc163d76c680690677d4b84cb9e3983e7a64`。
- code-indexer full scan：33 indexed / 45 skipped / 0 warnings；`state.py` 已补 7 个稳定 `# @section` 导航。最终 `git diff --check` exit 0；仅有 Git 的 LF→CRLF 工作区提示，无 whitespace error。
- `STOP` 本 Goal 在 M3A reference/evaluation 收口。疾病、传染、公共卫生、专业医疗、作物/完整生态、Need/Goal/通用 selector、关系、社会解释、宗教运行、read-v2 API/UI、Godot production 与 Railway 均未进入；M4 未获授权。

## Packet 2 First Checkpoint：权威状态、事件与兼容骨架

### 只读核对结论与进入决定

- `CURRENT_EVIDENCE` 当前分支、REQ identity 和 roadmap Packet 2 一致；Owner 本轮 `/goal` 已显式选择 M2，因此 Packet 1 的 No Runtime Work gate 被当前基础合同授权取代，但只对本节列出的 M2 文件和验收生效。
- `CURRENT_EVIDENCE` `model.py` 是 config-v1/v2/v3 的唯一 schema/initial-payload owner；`contracts.py` + `journal.py` 共同拥有事件 schema、父链、scope、hash/replay；`state.py` 是 reducer/state/snapshot owner；`engine.py` 是 config→journal/reducer bootstrap 和唯一写入口；`game_read.py` 冻结 `mcsk-game-read-v1` 且当前只接受 config/state v3。
- `CURRENT_EVIDENCE` v1/v2/v3 事件都使用 `mcsk-ecosystem-event-v1`；state 依 root shape 分为 v1/v2/v3。EventJournal 当前把 event-v1 写死，storage 通过 EventJournal/StateReducer replay 校验，不另拥有事件语义。M2 必须同时处理 Journal 的版本选择，不能只在 payload 中暗示新版本。
- `CURRENT_EVIDENCE` World Step 的迁移/回退先例禁止同一归档切 mode 或用 legacy reducer 重解释新事件；当前 snapshot resume 依赖 verified state + 完整 prior event prefix，能够承接新 state/event 版本而无需改变 snapshot envelope v1。
- `DECISION` 采用显式 `config-v4 → state-v4 → event-v2` 依赖链。v4 从一份已验证的 v3 config 显式迁移得到，保留 `world_step_v1`，但新居民行动部分固定为 `FOUNDATION_ONLY`；没有后续具名且获准的行为 packet 时，`advance()` 必须在写入任何事件前失败，不能运行 legacy selector 作为 fallback。
- `DECISION` event-v2 只给现有事件增加由 event kind 唯一推导并校验的证据分类；生产者不能自选类型。ledger 只允许 `WORLD/SETTLED FACT`、`ACTOR-PRIVATE STATE` 与 `OBSERVATION/CLAIM/BELIEF` 三类权威记录；`READ-ONLY INFERENCE` 和 `UNKNOWN/REDACTED` 只属于读取投影，不能成为 reducer 输入。
- `DECISION` D7 注册表在 config-v4 中只登记 pack identity/version/packet/owner/status/source/content hash，不在本包保存或发明实际参数值。缺 pack、未知 pack、版本/packet 不匹配或非允许状态时 fail closed；空注册表是合法的 M2 空基础，但不授权任何行为推进。
- `DECISION` D6 在 M2 只实现纯内部 evidence projection contract：请求必须同时给出 view、actor scope、由上层签发的显式 authorization grant 和精确 snapshot/event source；M2 只验证/消费 grant，不签发身份、不开放 HTTP、不声称 production auth。public 不返回 raw private/audit payload；self 只增加该 actor 的 private records；audit 才能读完整 payload 且每条保留 type/owner/source/time。
- `DECISION` D8 的自然主义边界由 event-v2 负向合同固化：settled fact 不接受客观超自然效果或 religion/ritual/sacred/leader/group/legitimacy/order 写权字段；居民私有信念、物理公开信号/主张和读取时推断只按各自分区存在。recognizer、story 和标签不会进入 reducer。
- `NO BLOCKER` D6 的账号/认证/保留期仍阻塞 production API/UI，但不阻塞上述内部 grant-consumer 合同；实际参数、完整 DTO、身体/selector/学习/关系算法仍为具名 `UNKNOWN`，由 `FOUNDATION_ONLY` 零写入门禁隔离。没有需要 Owner 本轮补充的接口决定，可以进入最小实现。

### 版本依赖与兼容矩阵

| Config | State | Event | Read | 推进语义 | 回退/兼容 |
| --- | --- | --- | --- | --- | --- |
| v1 | state-v1 | event-v1 | legacy observer | 单 actor legacy tick | journal bytes/digest/state hash 冻结 |
| v2 | state-v2 | event-v1 | legacy civilization read | 单 actor/civilization legacy | journal bytes/digest/state hash/API 冻结 |
| v3 + `world_step_v1` | state-v3 | event-v1 | `mcsk-game-read-v1` | 已验收 World Step/移动 | 全部既有 fixture、live 与 read-v1 原样回归 |
| v4 + `world_step_v1` + `FOUNDATION_ONLY` | state-v4 | event-v2 | 内部 resident-action evidence projection v1；不接 game-read-v1 | 只允许 step-zero 初始化、replay、snapshot restore 和读取；推进零写入失败 | 只能显式新建 v4 run；不能把 v4 archive 降级解释为 v3 |

### Schema ownership 与字段单一权威

| 数据 | 唯一权威 | 派生/只读责任 | 禁止重复 |
| --- | --- | --- | --- |
| resident-action config 与 parameter registry | config-v4 root payload | state 保存签名副本/commitment；projection 只读 | engine 常量、legacy rule、UI 默认不得补值 |
| event evidence type | event-v2 中由 kind 确定的签名字段 | projection 映射为 D6 语义分区 | producer/payload/recognizer 不得另写类型 |
| actor foundation state | state-v4 reducer，由 root/newborn 父事件初始化 | public/self/audit 只读 | config、read model 和 story 不另存可变副本 |
| causal source | `parent_event_ids` | projection 仅重命名为 source 引用并校验存在性 | payload 不再维护第二份 source list |
| inference | projection 输入/输出，必须引用现有 source events | 可按授权过滤 | 不进入 journal、state hash、selector 或关系更新 |

### 独占文件清单

| 主题 | 当前 Goal 唯一写入路径 | 说明 |
| --- | --- | --- |
| config/migration | `mcsk_ecosystem/model.py`、新增 `mcsk_ecosystem/resident_action.py` | config-v4、显式 v3→v4 新 run 迁移、注册表/状态 gate；不改 v1/v2/v3 factory bytes |
| event/replay | `mcsk_ecosystem/contracts.py`、`mcsk_ecosystem/journal.py` | event-v2 evidence type、自然主义负向合同、按 config 选择/回放 schema；event-v1 默认保持 |
| reducer/bootstrap | `mcsk_ecosystem/state.py`、`mcsk_ecosystem/engine.py` | state-v4、空 actor foundation/newborn、v4 step-zero 与 zero-write advance gate |
| read-only evidence | 新增 `mcsk_ecosystem/resident_action_read.py` | public/self/audit + explicit grant/source；无 service/server/UI 路由 |
| fixture/tests | 新增 `mcsk_ecosystem/resident_action_fixture.py`、`tests/test_resident_action_foundation.py`、`tests/test_resident_action_read.py` | 空行为、负向、replay/snapshot/migration/view/recognizer-off；现有 legacy tests 只读复跑 |
| durable docs | 本 REQ、新增 `docs/systems/resident-action-state-event-foundation.md`、必要时定点更新 roadmap、ecosystem README、AGENTS/prototype/docs 入口 | 只记录已通过的 M2 基础事实；不宣布 M3 能力 |
| generated evidence | `.cursor/rules/auto_index/**` 仅由 `scripts/generate_code_index.py`；`prototype/mcsk_ecosystem/results/**` 仅由正式 experiment runner | 不手改、不 broad stage；按 topic 检查 generated diff |

`game_read.py`、`service.py`、`server.py`、`live_mine_world.py`、`civilization.py`、UI、历史 REQ/实验报告和 Railway 全部只读；只有测试暴露无法绕开的 M2 合同缺口时，先回写本 REQ 再扩大清单。

### 迁移、回退与失败原子性

1. v3→v4 迁移函数必须要求调用者显式提交完整 resident-action contract；不提供默认参数包，不修改输入 config，不接受 v1/v2，也不迁移已有 state/event archive。
2. v4 是新 run 的 step-zero foundation。fallback 是保留/恢复原 v3 run 或新建 v3 run；禁止删除 v4 字段后把 event-v2/state-v4 伪装成 v3。
3. v4 config 与 root payload、event-v2/state-v4 不匹配时 replay/from-events/snapshot source 校验失败。snapshot envelope 暂保 v1，因为它已绑定 state schema/hash、sequence 和 journal head；若测试证明无法区分再登记新版本，不预先扩字段。
4. v4 `advance(ticks>0)` 在任何 `time_advanced` 前拒绝；失败前后 journal bytes、digest、state hash、snapshot list 均一致。M2 不实现整步事务、M3 参数包激活或 selector fallback。

### 负向合同与回归矩阵

| 验证面 | 正向证据 | 必须失败且零写入/零泄漏 |
| --- | --- | --- |
| schema | v4 exact fields、state-v4、event-v2 exact evidence type | 额外/缺失字段、v4+event-v1、v3+event-v2、伪造 evidence type |
| parameter gate | 注册表 exact、状态生命周期可验证、空基础可创建 | 缺 registry/status、未知/mismatched pack、UNKNOWN 当 accepted、隐藏 default/fallback |
| parents/replay | bootstrap 父链、event-v2 journal replay、reducer hash 一致 | 缺父、跨 actor private parent、未知 source、混合 event schema |
| migration/snapshot | 显式 v3→v4 新 run；step-zero snapshot restore 等价 | v1/v2 迁移、in-place archive/downcast、snapshot head/hash/schema 不符 |
| public/self/audit | public 无 raw private/audit payload；self 仅 own private；audit 有 type/owner/source/time | 未知 view、错误 actor scope、缺/mismatch grant、缺/mismatch source、self 读他人 |
| D8 分区 | settled fact / private belief / public signal-claim / inference 各在允许分区 | 客观超自然或社会/宗教标签写权、inference 进入 event/reducer、无来源 inference |
| read-only | 切换 view/authorization/inference 只改 DTO | state hash、ledger、后续轨迹因 view/recognizer/story 改变 |
| legacy | 固定 v1/v2 digests/state hashes、v3 World Step/read-v1 tests | 任何 byte/schema/allowlist/fixture 漂移 |

### 迭代、验证、停止

1. 先新增失败测试冻结 config-v4/state-v4/event-v2 exact contract 与 v1/v2/v3 golden；再实现 schema。
2. 再用失败测试冻结 reducer root/newborn、zero-write advance 与 event parents；再实现 reducer/bootstrap。
3. 再冻结 public/self/audit request/grant/source/payload negative、D8 分区与 read-only hash；再实现纯投影。
4. 最后建立空行为 fixture、显式 migration、event replay、verified snapshot restore，运行专项→quick→full→E01—E15/status→index/diff。任一步失败只修最早责任，不扩展 M3 字段。
5. Stop：基础合同、空 fixture、legacy/game-read-v1、replay/snapshot、三视角负向和 recognizer-off 全部通过，文档/索引/实验状态同步后停止。不要启动 M3A/M3B/M4A。

首检查点基线：相关 62 tests PASS（config、legacy scheduler、World Step contracts/movement、game-read-v1、storage）；`git diff --check` exit 0。一次 quick 基线在 60 秒工具上限内运行到核心套件中段且未见断言失败，但因 timeout 不能记为 PASS，阶段收口须以足够时限重跑完整 quick/full。

### Packet 2 完成收据

- `CURRENT_EVIDENCE` 已实现并冻结 `config-v4 → state-v4 → event-v2 → mcsk-resident-action-evidence-v1`，v4 固定 `FOUNDATION_ONLY`；空参数 registry 可初始化，positive-tick advance 在任何事件/state/snapshot 写入前拒绝。
- `CURRENT_EVIDENCE` 新增 `mcsk-resident-action-empty-v1`：8 actor step-zero state/event 可 byte-exact replay，并可从 verified snapshot 恢复；event type 由 kind 推导，混合 schema、伪造 evidence type、无父链/未知 source 和不匹配 config/state 均 fail closed。
- `CURRENT_EVIDENCE` public 在交付前剔除 private/audit 并置空 world raw payload；self 只增加 scoped actor 的 private payload；audit 保留 type/owner/tick/source/payload hash。未知 view/scope、缺/mismatch grant/source、payload extra、跨主体 inference source 均拒绝；view/recognizer/inference 开关前后 ledger bytes 与 state hash 相同。
- `CURRENT_EVIDENCE` D8 负向合同不允许 settled fact 承担客观超自然效果或 religion/ritual/sacred/leader/group/legitimacy/order/recognizer/story 写权；belief/signal/claim 与 read-only inference 保持独立语义分区。
- `VERIFICATION` 新增 16 tests PASS；相关新旧合同 78 tests PASS；`verify quick` 3/3 suites PASS（core 331、observer 22、fixed scene 6）。`verify full` 的 22 个 suites 中 21 PASS；唯一 `pilot05-readiness-unittest` 是历史 worktree-scope assertion，它直接拒绝本轮和任务开始前已有的 tracked dirty paths，未暴露 schema/reducer/read 回归。按治理要求未清理、stash、stage 或修改该历史 validator。
- `VERIFICATION` 正式 `experiments --all` 与随后只读 `experiments status` 均为 E01—E15 overall PASS；结果归档只由 runner 更新。code-indexer 以既有 ecosystem + fixed-scene + scripts roots 全量再生为 32 indexed / 41 skipped / 0 warnings，无手改 auto_index。
- `STOP` Packet 2 在 M2 foundation 与空行为 fixture 完成处停止。没有进入 M3A/M3B/M4A，没有激活参数包，也没有修改 game-read-v1、service/server/UI 或 Railway。

## Packet 1 First Checkpoint：执行计划与进入条件

### 只读核对结论

- `CURRENT_EVIDENCE` 当前分支为 `codex/REQ-20260804-resident-agency-system`，与本 REQ 的 canonical ID 和写入范围一致。
- `CURRENT_EVIDENCE` 现有正式入口没有相互竞争：本 REQ 负责状态、Owner 原话、决策账与语义变更记录；[诊断文档](../../../../docs/systems/resident-agency-system-diagnosis.md) 将在决策闭合后成为唯一正式产品/系统合同正文，保留 current-vs-target 证据为附录；[路线文档](../../../../docs/systems/resident-agency-system-roadmap.md) 只承载依赖、实施包和停止条件，不复制正式规则正文。
- `CURRENT_EVIDENCE` MCSK v0.9.6/r7 是当前唯一 P0 工作理论入口；K1 固定局部信息、目标盲候选、尝试/结算和关系归因；K2 固定身体/照料/物质守恒与社会模式只读识别；framework §5/§7/§8/§14 只提供 S 级候选骨架与量化护栏，不是已定公式或运行实现。
- `DECISION` 本轮 Owner 原话已经排除：`马斯洛不默认固定金字塔`；`不使用好人/暴徒/领袖类型池、万能 utility、全局关系分或社会/宗教标签赋能`；`未确认参数保持 UNKNOWN`；`不得开始实现`。D1 已采用 A 情境化偏序，D2 已采用 A 基础多通道闭环，D3 已采用 A 六类最小责任先验，D4 已采用 A 因果细粒度权威层 + 抽象默认展示，D5 已采用 A 小机制 → 小联合 → 72 人独立压力扩展，D6 已采用 A 三视角证据分区 + 最小披露，D7 已采用 A 责任注册表 + 预注册校准/holdout 分离，D8 已采用 A 自然主义事实 + 有来源的超自然信念 + 宗教中立机制。D7 的治理确认和 D8 的语义确认均不等于任何实际算法、数值或运行实现已经确认。
- `CURRENT_EVIDENCE` 工作树已有本主题的治理、诊断、路线和 process insight 改动；Packet 1 保留这些 Owner/既有改动。本 checkpoint 只写本 REQ，后续每轮只修改本 REQ、受该项决定影响的诊断/路线，以及确有状态变化时的必要索引。
- 未发现会阻塞合同文档写回的身份、权威、依赖、证据标签或写入范围冲突。D1—D8 已是关闭的 Owner gate；未确认的实现内容继续标为 `UNKNOWN`，不得用安全默认替代决定。

### 目标文档与单一事实责任

| 载体 | Packet 1 责任 | 当前状态 | 完成后的状态 | 禁止重复的内容 |
| --- | --- | --- | --- | --- |
| 本 REQ | Owner 原话、D1—D8 决策账、影响、P0/P1 语义变化、验证收据和停止记录 | `DECISIONS RECORDED / CONTRACT REVIEWABLE / NO RUNTIME WORK` | 当前状态；不等于实现授权 | 不复制完整合同正文 |
| resident-agency-system-diagnosis.md | current evidence 附录 + 唯一正式产品/系统合同正文 + 4 条 outcome-level 需求 | `REVIEWABLE / OWNER DECISIONS RECORDED / NO RUNTIME WORK` | 当前状态；不等于实现或批准开发 | 不复制 roadmap 的任务清单 |
| resident-agency-system-roadmap.md | 合同确定后的依赖 DAG、实施包入口、阶段 gate 和 stop rule | `CURRENT / CONTRACT-ALIGNED IMPLEMENTATION ROADMAP / NOT AUTHORIZED` | 当前状态；后续 Goal 仍须显式选择 packet | 不另建第二套产品规则 |
| symbolic-meaning-ritual-order-evidence.md | D8 研究证据、现实案例、形式机制和 S01—S10 | `REVIEWABLE SUPPORT / NO RUNTIME IMPLEMENTATION` | 当前状态；支持合同但不是第二正文 | 不自行授权 schema、参数或 packet |
| docs/README.md 等必要索引 | 仅路由当前状态和 canonical carrier | `CURRENT / L2` | 只在文档状态发生语义变化时更新 | 不展开 D1—D8 或验收正文 |

### D1—D8 决策轮计划

每轮只处理一项 material decision，并在进入下一项前把 Owner 原话、采用/拒绝/保留、影响、安全默认和被替代解释写回本 REQ。若 Owner 只关闭部分问题，其余部分继续为 `UNKNOWN`。

| 顺序 | Gate | 本轮开始前的准确状态 | 本项必须关闭的产品问题 | 未确认时的安全处理 |
| ---: | --- | --- | --- | --- |
| 1 | D1 需求排序 | `DECISION`：采用 A 情境化偏序；拒绝默认固定金字塔和万能 utility；算法与参数仍归 D7 `UNKNOWN` | 已关闭：临近不可逆伤害、个人承诺/关系目标、可行性与替代目标进入非单一维度统治的情境比较 | D1 无剩余 gate；仍不写统一权重、唯一动作或未确认参数 |
| 2 | D2 首个生存切片 | `DECISION`：采用 A 基础多通道闭环；B/C 为当前版本拒绝的 `HISTORY` | 已关闭：首版身体/生态通道属于旧 P0 具体化，不提升旧 P1 | 疾病、完整天气/季节和作物生命周期后置；所有参数仍归 D7 |
| 3 | D3 个性字段 | `DECISION`：采用 A 六类最小责任先验；B/C 为当前版本拒绝的 `HISTORY` | 已关闭：语义责任、成人初始化、新生儿边界、慢变和删除条件 | 表示、分布、更新量、继承/变异及 legacy 映射仍归 D7/技术评估 |
| 4 | D4 暴力表现粒度 | `DECISION`：采用 A 因果细粒度权威层 + 抽象默认展示；B/C 为当前版本拒绝的 `HISTORY` | 已关闭：权威层分离意图、尝试、接触/失败、身体/物资后果、观察与归因；默认展示不写实、不泄密 | 三类视角可见性现由 D6 A 固定；伤势分类、数值、内容分级与美术规范归 D7 或后续设计 |
| 5 | D5 首个群体规模 | `DECISION`：采用 A 小机制 → 小联合 → 72 人独立压力扩展；B/C 为当前版本拒绝的 `HISTORY` | 已关闭：4—6 人 M7B 机制 gate、4—8 人 M8 联合 gate、72 人独立扩展及失败归因 | 种子、观察窗、性能预算、统计阈值和扩展步长归 D7；release/production 仍未授权 |
| 6 | D6 私有动机展示 | `DECISION`：采用 A 三视角证据分区 + 最小披露；B/C 为当前版本拒绝的 `HISTORY` | 已关闭：public/self/audit 的证据类别、推断标记、UNKNOWN/REDACTED 和 fail-closed 语义 | 授权映射、认证、保留/删除、缓存/日志、DTO 与 UI 归后续技术/安全评估；未关闭前不声称 production privacy |
| 7 | D7 数值与学习算法 | `DECISION`：采用 A 责任注册表 + 预注册校准/holdout 分离；B/C 为当前版本拒绝的 `HISTORY` | 已关闭：参数责任、状态生命周期、pilot/holdout 隔离、失败/回退与缺参数 fail-closed | 所有实际算法/数值、范围/分布、seed/窗口/容差和性能门槛保持具名 `UNKNOWN`，在后续 packet 逐项关闭 |
| 8 | D8 符号意义与秩序边界 | `DECISION`：采用 A 自然主义事实 + 有来源超自然信念 + 宗教中立机制；B 为 `OUT_OF_SCOPE`，C 为当前版本拒绝的 `HISTORY` | 已关闭：世界事实/主体信念/公开主张/逐人仪式/派生秩序分区，不新增 R5 或独立宗教系统 | 字段、算法、参数和首个实现 packet 仍为 `UNKNOWN`；完整宗教组织、神职特权与超自然结算继续后置 |

### 合同压缩与旧边界变更

1. `COMPLETED` D1—D8 已全部确认，并压缩为 diagnosis §2 的 R1—R4；四条分别覆盖有目的行动、学习/关系、涌现协调和可解释/参数治理。
2. `COMPLETED` 每条需求在同一节写明业务/玩家结果、当前条件、所需系统行为、主要责任区域、成功、失败、边界、单条件反事实、证据标签和仍为 `UNKNOWN` 的实现参数。
3. `COMPLETED` 正式正文只有 diagnosis §2 一处；A01—A13、代码路径、理论来源、技术提案和历史证据保留在同文件附录，roadmap 不复制第二套规则。
4. `COMPLETED` diagnosis §2.6 与各 D 决策账显式登记 P0/P1 变化：D1—D8 均为旧 P0/验证/证据治理的具体化，无 P1 提升。疾病、传染病、公共卫生、专业医疗、完整天气/季节和作物生命周期，以及完整宗教组织、神职特权、正典、仪式权力与超自然真实结算继续后置。

### 风险、验证、回退与停止边界

- 主要风险：把 S 级理论或 `PROPOSAL` 提升为 `DECISION`；把实验 PASS 写成运行/生产证据；以类型池、万能分数、全局关系值或 leader/group 标签产生因果；泄漏私有动机；让安全默认变成隐藏参数；把旧 P1/P2 无记录塞入新 P0；让路线成为第二份合同。
- 每个决策轮的最小验证：只检查本轮语义差异、相对链接和标签一致性；运行 requirement validator；执行 `git diff --check`；确认变更路径仍只在授权文档范围。文档 validator PASS 只证明结构，不证明 Owner 批准、实现、发布或 production。
- 最终文档验证：本 REQ 使用 `decision --strict`；正式合同正文使用 `prd --strict`；路线只在发生实质变更时按适用 profile 校验；另行核对全部相对链接和 3—4 条需求的成功/失败/边界/反事实完整性。
- 文档回退只用定向补丁撤销本轮新增语义，不使用 `git reset`、不覆盖现有未提交工作、不改历史证据。
- `HISTORY` First Checkpoint 当时停止在 D1 之前；随后每轮只关闭一个 D。`CURRENT STOP` D1—D8 和 R1—R4 已完成，本请求只做 D8 证据/合同/路线写回、链接/validator/`git diff --check` 与状态记录，仍不得进入代码、fixture、API、UI 或参数实现。

## Packet 1 D1 决策账

| 字段 | 当前记录 |
| --- | --- |
| Decision ID | `D1 需求排序` |
| Owner 原话 | “马斯洛不默认固定金字塔”；“不使用……万能 utility”；“未确认参数保持 UNKNOWN”；`D1 采用 A` |
| 已确认 | 采用 A 情境化偏序；固定马斯洛金字塔与万能总效用已拒绝；任何单一维度不自动统治所有情境；参数不能由实现者暗设 |
| 仍需决定 | D1 内无；向量、规则引擎、排序算法、公式、阈值、权重、精度、探索和 tie-break 参数归 D7，继续为 `UNKNOWN` |
| 决策包 | [diagnosis §8.1：D1 多目标比较](../../../../docs/systems/resident-agency-system-diagnosis.md#81-d1-决策包多个可行目标如何比较) |
| 采用方案 | `DECISION`：A 情境化偏序；B/C 对当前版本为 `HISTORY / REJECTED` |
| P0/P1 影响 | `DECISION`：`旧 P0 的具体化 / 无 P0→P1 优先级变化`；不提升疾病、教育、法律或其他 P1/P2 内容 |
| 模型影响 | 比较链保存逐项证据、所选目标与未选替代；只用主体认知版本比较，世界结算可以证明其判断错误 |
| 受阻动作 | D1 不再阻塞合同语义；D7 下仍为 `UNKNOWN` 的具名参数包和本请求的 No Runtime Work 边界继续阻塞 schema、selector、参数与运行时实现 |
| 安全边界 | 不把 A 压成统一分数；不暗设 D7 参数；不以 leader/group/人格显示标签改变轨迹 |
| 被替代解释 | “A 只是推荐默认、D1 整体 UNKNOWN”已被 Owner 决定替代；B/C 只保留为决策历史，不与 A 并列生效 |

D1 决策轮已按 Owner 原话关闭 D1，并记录 `Confirmed / Corrected or rejected / Effect / Still unknown`。该轮依照一次只解决一个 material decision 的约束，在进入 D2 前停止。

## Packet 1 D2 决策账

| 字段 | 当前记录 |
| --- | --- |
| Decision ID | `D2 首个生存切片` |
| Gate 状态 | `CONFIRMED / DECISION EFFECTIVE FOR PACKET 1` |
| Owner 原话 | “饥饿、冷热、伤病、衰老与死亡，以及食物、庇护、采集/生产风险，必须能够改变行动选择和可行动性”；`全部采用推荐方案` |
| 已确认 | 采用 A 基础多通道闭环；身体/资源变化必须有具体因果；未确认参数保持 `UNKNOWN`；不得开始实现 |
| 仍需决定 | D2 内无；后续疾病与完整作物扩展的版本、时机和合同未由 D2 决定 |
| 决策包 | [diagnosis §8.2：D2 首个生存切片](../../../../docs/systems/resident-agency-system-diagnosis.md#82-d2-决策包首个可独立验收的生存切片) |
| 采用方案 | `DECISION`：A 基础多通道闭环；B/C 对当前首个切片为 `HISTORY / REJECTED` |
| P0/P1 影响 | `DECISION`：`旧 P0 的具体化 / 无 P0→P1 优先级变化`；疾病和完整作物范围继续后置 |
| 模型影响 | 首批 Body/Environment/Ecology 范围按 A 固定；身体通道分离，恢复和物质变化有父因，死亡后世界继续 |
| 受阻动作 | D2 不再阻塞首批范围语义；D7 下仍为 `UNKNOWN` 的具名参数包和 No Runtime Work 边界继续阻塞 schema、fixture、API、UI、参数与运行时实现 |
| 安全边界 | 不把身体压成单一 stress；不把疾病或完整作物周期偷带入首批；不暗设 D7 参数 |
| 被替代解释 | “D2 整体 UNKNOWN / blocked-on-D2”已被 Owner 决定替代；B/C 只保留为决策历史，不与 A 并列生效 |

本轮已按 Owner 总括原话关闭 D2，并记录 `Confirmed / Corrected or rejected / Effect / Still unknown` 和旧 P0/P1 变化。依照一次只解决一个 material decision 的约束，本轮不进入 D3；完成本项 validator、链接与 `git diff --check` 后停止。

## Packet 1 D3 决策账

| 字段 | 当前记录 |
| --- | --- |
| Decision ID | `D3 个性字段` |
| Gate 状态 | `CONFIRMED / DECISION EFFECTIVE FOR PACKET 1` |
| Owner 原话 | “成年居民初始化时必须有可行动的先验个性”；“个性应影响合作、自利、利他、风险、暴力与学习倾向”；`全部采用推荐方案` |
| 已确认 | 采用 A 六类最小责任先验；禁止人格/社会类型池；成人从 step 0 有来源先验；新生儿不复制成人知识/身份；先验慢变且不可直接选动作 |
| 仍需决定 | D3 内无；字段表示、范围/分布、相关性、继承/变异、更新条件/幅度和 legacy 映射归 D7 或后续技术评估 |
| 决策包 | [diagnosis §8.3：D3 成人个性先验](../../../../docs/systems/resident-agency-system-diagnosis.md#83-d3-决策包成人个性先验的最小责任集合) |
| 采用方案 | `DECISION`：A 六类最小责任先验；B/C 对当前版本为 `HISTORY / REJECTED` |
| 六类责任 | 风险/不确定性；互惠合作；具名他人/承诺代价承担；伤害厌恶/冲突升级；目标坚持/切换；证据修订/有界探索 |
| P0/P1 影响 | `DECISION`：`旧 P0 个体化主体责任的具体化 / 无 P0→P1 优先级变化`；不引入完整发展心理、精神疾病或社会类型学 |
| 模型影响 | PersonalityPriors 只调节估计、门槛、目标保持和学习更新；不能创建知识/能力/资源/关系，不能绕过 attempt/settle |
| 受阻动作 | D3 不再阻塞个性产品语义；D7 下仍为 `UNKNOWN` 的具名参数包和 No Runtime Work 边界继续阻塞 schema、fixture、参数与运行时实现 |
| 安全边界 | 单轴须在两个情境有非同义贡献；无贡献/重叠/只改文案即删除；choice seed 不冒充人格；显示标签无因果权 |
| 被替代解释 | “八组候选轴就是最终字段表”与“D3 最终轴整体 UNKNOWN”被替代；具体技术表示仍保持 `UNKNOWN` |

本轮已按 Owner 总括原话关闭 D3，并记录 `Confirmed / Corrected or rejected / Effect / Still unknown`。依照一次只解决一个 material decision 的约束，本轮不进入 D4；完成本项 validator、链接与 `git diff --check` 后停止。

## Packet 1 D4 决策账

| 字段 | 当前记录 |
| --- | --- |
| Decision ID | `D4 暴力因果事实与默认展示粒度` |
| Gate 状态 | `CONFIRMED / DECISION EFFECTIVE FOR PACKET 1` |
| Owner 原话 | `全部采用推荐方案` |
| 已确认 | 采用 A 因果细粒度权威层 + 抽象默认展示；内容安全不删除因果事实；显示配置不得反向改变权威轨迹 |
| 仍需决定 | D4 内无；视角可见性与推断标记现由 D6 A 关闭；伤势分类/部位/严重度、数值、阈值、内容分级、文案与美术规范归 D7 或后续内容设计 |
| 决策包 | [diagnosis §8.4：D4 暴力因果事实与默认展示](../../../../docs/systems/resident-agency-system-diagnosis.md#84-d4-决策包暴力因果事实与默认展示粒度) |
| 采用方案 | `DECISION`：A 因果细粒度权威层 + 抽象默认展示；B/C 对当前版本为 `HISTORY / REJECTED` |
| P0/P1 影响 | `DECISION`：`旧 P0 的 attempt/settle、身体伤害和主体归因责任的具体化 / 无 P0→P1 优先级变化`；详细残疾/医疗、完整战争、解剖级伤势和写实暴力表现继续后置 |
| 模型影响 | 权威链分离 intent、attempt、contact/settle、body/resource、observe/attribute；默认 read/UI 只派生该视角可观察的抽象后果 |
| 受阻动作 | D4 不再阻塞因果与默认展示语义；D7 下仍为 `UNKNOWN` 的具名参数包和 No Runtime Work 边界继续阻塞 schema、fixture、API、UI、参数与运行时实现 |
| 安全边界 | 信号/武器/标签不直接伤害或强制服从；失败不补伤害/转移；私有意图不默认公开；只改展示不改状态哈希 |
| 被替代解释 | “抽象展示必须使用粗粒度权威事实”和“需要解剖/写实展示才可审计”均被替代；B/C 只保留为决策历史 |

本轮已按 Owner 总括原话关闭 D4，并记录 `Confirmed / Corrected or rejected / Effect / Still unknown` 和旧 P0/P1 变化。依照一次只解决一个 material decision 的约束，本轮不进入 D5；完成本项 validator、链接与 `git diff --check` 后停止。

## Packet 1 D5 决策账

| 字段 | 当前记录 |
| --- | --- |
| Decision ID | `D5 首个群体规模与 72 人进入条件` |
| Gate 状态 | `CONFIRMED / DECISION EFFECTIVE FOR PACKET 1` |
| Owner 原话 | `全部采用推荐方案` |
| 已确认 | 采用 A 小机制 → 小联合 → 72 人独立压力扩展；4—6 人 M7B 与 4—8 人 M8 gate 通过后才允许另开 72 人 Goal；K3 不作自治结果脚本 |
| 仍需决定 | D5 内无；种子/运行数、观察窗、性能预算、统计阈值、扩展步长、硬件、近似策略归 D7/技术评估；release/production gate 另议 |
| 决策包 | [diagnosis §8.5：D5 首个群体规模](../../../../docs/systems/resident-agency-system-diagnosis.md#85-d5-决策包首个群体规模与-72-人进入条件) |
| 采用方案 | `DECISION`：A 小机制 → 小联合 → 72 人独立压力扩展；B/C 对当前版本为 `HISTORY / REJECTED` |
| P0/P1 影响 | `DECISION`：`旧 P0 验证责任与进入顺序的具体化 / 无 P0→P1 优先级变化`；不提升战争、国家、完整法律/司法、公共品或全局合法性 |
| 模型影响 | 4—6 人定位群体机制，4—8 人验证跨域闭环，72 人验证成熟模式/规模一致性；规模增加不得启用 group agent、全局分数、共享信念或批量服从 |
| 失败归因 | 小 gate 失败即机制/合同失败并停止；小 gate 通过而 72 人破坏语义/守恒/隐私/replay/标签不变性，先判规模/集成失败并缩小复现；仅性能不足为规模就绪失败 |
| 受阻动作 | D5 不再阻塞规模顺序；D7 下仍为 `UNKNOWN` 的具名参数包和 No Runtime Work 边界继续阻塞 schema、fixture、API、UI、参数与运行时实现 |
| 安全边界 | 72 人不证明首次形成、不要求命中六路径、不成为世界正典或 production 代理；因果隔离旁观者不改变焦点链 |
| 被替代解释 | “直接 72 人首验”和“小夹具通过即可永久免除规模验证”被替代；B/C 只保留为决策历史 |

本轮已按 Owner 总括原话关闭 D5，并记录 `Confirmed / Corrected or rejected / Effect / Still unknown`、旧 P0/P1 变化与规模失败归因。依照一次只解决一个 material decision 的约束，本轮不进入 D6；完成本项 validator、链接与 `git diff --check` 后停止。

## Packet 1 D6 决策账

| 字段 | 当前记录 |
| --- | --- |
| Decision ID | `D6 三视角证据分区与最小披露` |
| Gate 状态 | `CONFIRMED / DECISION EFFECTIVE FOR PACKET 1` |
| Owner 原话 | `全部采用推荐方案` |
| 已确认 | 采用 A 三视角证据分区 + 最小披露；public/self/audit 从同一 snapshot 派生；事实、私有状态、观察/信念、推断、UNKNOWN/REDACTED 不可混写；无权限/来源时 fail closed |
| 仍需决定 | D6 内无；具体 DTO/字段、账号/角色授权、认证、保留/删除、缓存、日志、导出、分页、审计访问记录、错误码与 UI 布局归后续技术/安全评估；推断数值归 D7 |
| 决策包 | [diagnosis §8.6：D6 三视角证据分区](../../../../docs/systems/resident-agency-system-diagnosis.md#86-d6-决策包三视角证据分区与最小披露) |
| 采用方案 | `DECISION`：A 三视角证据分区 + 最小披露；B/C 对当前版本为 `HISTORY / REJECTED` |
| P0/P1 影响 | `DECISION`：`旧 P0 的局部信息、三层隔离、来源谱系和只读识别责任的具体化 / 无 P0→P1 优先级变化`；不提升账号系统、持久化审计仓、跨用户权限或合规留存 |
| 模型影响 | public 只见获准发布的 observable；self 只增加该 actor 当时拥有的私有理由/知识；audit 可核对全链但逐项标明 owner/source/time/type；视图不反写世界 |
| 受阻动作 | D6 不再阻塞视角语义；D7 下仍为 `UNKNOWN` 的具名参数包和 No Runtime Work 边界继续阻塞 schema、fixture、API、UI、参数与运行时实现；授权映射未定阻塞 production privacy 声明 |
| 安全边界 | 不在客户端遮罩完整 audit payload；无 scope/身份/来源/权限即 fail closed；外部公开页面不等于居民全图知情；缺失理由保持 UNKNOWN |
| 被替代解释 | “公开 + 全知 debug 足够”和“所有视角共享解释 DTO/文案”被替代；B/C 只保留为决策历史 |

本轮已按 Owner 总括原话关闭 D6，并记录 `Confirmed / Corrected or rejected / Effect / Still unknown`、旧 P0/P1 变化与 production privacy 阻塞项。依照一次只解决一个 material decision 的约束，本轮不进入 D7；完成本项 validator、链接与 `git diff --check` 后停止。

## Packet 1 D7 决策账

| 字段 | 当前记录 |
| --- | --- |
| Decision ID | `D7 参数、学习算法与安全默认` |
| Gate 状态 | `CONFIRMED / GOVERNANCE DECISION EFFECTIVE FOR PACKET 1` |
| Owner 原话 | “不使用……万能 utility”；“未确认参数保持 UNKNOWN”；`全部采用推荐方案` |
| 已确认 | 采用 A 责任注册表 + 预注册校准/holdout 分离；参数包按 UNKNOWN→CALIBRATION_ONLY→PROPOSED_FOR_HOLDOUT→ACCEPTED_FOR_NAMED_PACKET 或 REJECTED/HISTORY 治理；缺包 fail closed |
| 仍需决定 | D7 治理内无；所有实际算法、字段表示、数值、单位/范围、分布、更新函数/速率、预算、tie-break、seed/运行数、窗口、统计容差、性能/硬件、内容/授权实现和 release/production Gate 保持具名 `UNKNOWN` |
| 决策包 | [diagnosis §8.7：D7 参数与学习算法](../../../../docs/systems/resident-agency-system-diagnosis.md#87-d7-决策包参数学习算法与安全默认) |
| 采用方案 | `DECISION`：A 责任注册表 + 预注册校准/holdout 分离；B/C 对当前版本为 `HISTORY / REJECTED` |
| P0/P1 影响 | `DECISION`：`旧 P0 验证、目标盲有界探索和参数预注册责任的具体化 / 无 P0→P1 优先级变化`；不提升疾病、结构化教育、完整法律/战争、复杂金融、国家或 LLM 人物 |
| 模型影响 | 每个算法/参数具名登记 owner/version/status、作用阶段、单位/范围/方向、来源、反事实、批次、失败/回退和 legacy 影响；显示/识别/元参数无世界写权 |
| 受阻动作 | D7 治理语义不再阻塞正式合同；所有 UNKNOWN 参数包和本请求的 No Runtime Work 边界继续阻塞 schema、fixture、API、UI、实际参数选择与运行时实现 |
| 安全边界 | 不用隐藏默认/中点/零值/legacy fallback；不以故事、K3 路径、recognizer 或验收结果在线调参；同 seed replay；holdout 打开后改动必须新版本重跑 |
| 被替代解释 | “专家合理默认”和“统一可学习目标在线自调”被替代；B/C 只保留为决策历史；校准 PASS 不等于正式验收或 production |

D7 已按 Owner 总括原话关闭，并记录 `Confirmed / Corrected or rejected / Effect / Still unknown`、旧 P0/P1 变化、参数包生命周期与 fail-closed。随后已在独立轮次完成 R1—R4 合同压缩；本请求只剩最终 validator、链接与 `git diff --check`，之后停止在实现之前。

## Packet 1 D8 决策账

| 字段 | 当前记录 |
| --- | --- |
| Decision ID | `D8 自然主义世界事实、超自然信念与公开仪式边界` |
| Gate 状态 | `CONFIRMED / SEMANTIC CONTRACT EFFECTIVE / NO RUNTIME AUTHORIZATION` |
| Owner 原话 | `符号崇拜->投射需求->建立稳固秩序，把这一套也调研后融入进去`；调研汇报后 `可以 继续开始落地` |
| 已确认 | 采用 A 自然主义事实 + 有来源超自然信念 + 宗教中立机制；居民可以相信超自然解释，世界不确认其客观效力；公开仪式逐人接收、响应并真实结算；合法性/秩序只读派生；不新增 R5 或独立宗教系统 |
| 仍需决定 | 最终字段/事件、文化初始内容、信念形成/修订、显著性、传播/公共性、仪式计划、解释权/合法性/秩序 recognizer、参数/fixture/seed/容差、read DTO/UI 以及首个实现 packet 均为 `UNKNOWN` |
| 决策包 | [diagnosis §8.8：D8 自然主义事实与公开仪式边界](../../../../docs/systems/resident-agency-system-diagnosis.md#88-d8-决策包自然主义世界事实超自然信念与公开仪式边界) |
| 支持证据 | [符号意义—仪式—合法性研究证据与形式机制](../../../../docs/systems/symbolic-meaning-ritual-order-evidence.md)；只支持语义边界和夹具设计，不证明运行实现或普遍因果 |
| 采用方案 | `DECISION`：A；B 客观超自然结算为 `OUT_OF_SCOPE`；C 纯 UI/叙事装饰为 `HISTORY / REJECTED FOR CURRENT VERSION` |
| P0/P1 影响 | `DECISION`：`旧 P0 信念/来源/逐人协调/只读识别责任的具体化 / 无 P0→P1 优先级变化`；完整宗教组织、神职特权、固定正典、仪式权力、神迹/超自然真实结算继续后置 |
| 模型影响 | D8 横向压入 R1—R4；M2 承接事实/信念分区，M5 承接有来源信念与修订，M7B 承接公开仪式/局部合法性证据，M8 承接三视角 read/UI；现有 11 个 Goal 不新增独立宗教 packet |
| 受阻动作 | D8 语义不再阻塞合同评审；D7 参数包、packet 选择和 No Runtime Work 边界继续阻塞 schema、fixture、API、UI 与运行实现 |
| 安全边界 | 压力不自动生成宗教；信念不创造物理效果；到场/服从不等于相信/认可；公开不等于共同知识；priest/sacred/ritual/legitimacy/order 标签或 recognizer 无写权 |
| 被替代解释 | “恐惧→崇拜→稳定”固定公式、客观神迹结算、纯 UI 宗教皮肤和独立宗教总分均被替代；研究相关性不冒充产品参数或社会科学定律 |

D8 已按后续 Owner 原话关闭并写回 R1—R4、旧 P0/P1 登记、既有 roadmap 责任和支持证据。它没有改写 D1—D7 的历史原话，也没有授权运行时代码；完成文档验证后继续停止在明确选择下一个 packet 之前。

## 里程碑

- [x] M0a 建立 REQ、分支、Goal 与概念 Todo
- [x] M0b 完成原始设计、运行时、实验/UI 三路证据盘点
- [x] M1 完成 current-vs-target 覆盖矩阵与危险误读诊断
- [x] M2 完成统一居民行动模型、对象/状态/事件与决策账本草案
- [x] M3 完成依赖路线、并行边界、分阶段验收与 Goal 提示词包
- [x] M4 完成文档校验、链接/索引同步、Git diff 审计与阶段交付
- [x] Packet 1a 逐项确认并写回 D1—D8
- [x] Packet 1b 压缩为 R1—R4 正式产品/系统合同，并登记旧 P0/P1 边界
- [x] Packet 1c 同步必要索引并完成最终严格文档审计
- [x] Packet 1d 完成 D8 研究证据、合同增量、既有 roadmap 承接与无运行时越界审计
- [x] Packet 2a 完成 schema ownership、版本依赖、迁移/回退、独占文件与负向矩阵首检查点
- [x] Packet 2b 完成 opt-in config-v4/state-v4/event-v2、reducer、zero-write gate 与空行为 fixture
- [x] Packet 2c 完成 public/self/audit 内部证据投影、D7 registry gate 与 D8 自然主义负向合同
- [x] Packet 2d 完成专项/quick/实验回归、snapshot/replay、文档、生成索引与 diff 审计，并停止在 M3 前
- [x] Packet 3A 完成 config-v5/state-v5/event-v3 身体稳态参考切片、专项/全量回归、实验/索引同步并停止在 M3B/M4 前
- [x] Packet 3B First Checkpoint 完成 M2/M3A 接口、资源账户、时间尺度、legacy food/ore/marker 与生态反事实只读核对
- [x] Packet 3B-1 完成最低限度环境温度、住所/容量、燃料转化与严寒反事实
- [x] Packet 3B-2 完成水源、采集/饮用与恢复反事实
- [x] Packet 3B-3 完成可达采集、工具/labor/carry、逐节点搬运与在途复核
- [x] Packet 3B-4 完成风险/损失、全账守恒、snapshot/replay、旧回归、文档/索引/实验收口
- [x] Packet 4A First Checkpoint 完成 M2—M3 冻结合同、World Step resolver、live intent/等待证据只读核对，并先写回接口、反事实、责任注册和回退
- [x] Packet 4A-1 完成 NeedSignal、Goal lifecycle、actor-private events/reducer 与单通道反事实
- [x] Packet 4A-2 完成本人知识候选、subject-known feasibility、contextual partial order、未选原因与 bounded source-backed tie-break
- [x] Packet 4A-3 完成 signature-only player/NPC same-chain、12-step calibration/holdout、snapshot/replay/privacy 和旧回归收口
- [x] Packet 4B First Checkpoint 完成 legacy `_PROFILE_FIELDS`/practice/M4A 只读审计，并写回表示评估、显式迁移/兼容、新生儿边界、双情境反事实与删轴条件
- [x] Packet 4B-1 完成四类成人 RuleSeed 来源、完整规则合同、v8 events/reducer/snapshot 与 M4A 显式投影
- [x] Packet 4B-2 完成六责任最小 prior 表示、调节器、逐轴双情境反事实与无贡献删轴审计
- [x] Packet 4B-3 完成成人最低生存、新生儿边界、calibration/holdout、legacy/v1—v7 回归、文档/索引/实验收口并停止在 M5 前
- [x] Packet 5 First Checkpoint 完成 legacy SourceMemoryAdapter/E03、civilization practice/E13、M4 contracts、来源独立性和 lifecycle 只读核对，并先写回迁移/消融/写入/验证顺序
- [x] Packet 5-1 完成 v9 四参数包、v8 RuleSeed 显式导入和 direct outcome/visible demonstration/sourced record 三条学习管线
- [x] Packet 5-2 完成 naturalistic/symbolic 共责、root 去重、success/failure 多分支、supersede/suppress/forget append-only lifecycle 与冻结 M4A 投影
- [x] Packet 5-3 完成五组对照、S01/S02/S06、source ablation、replay/snapshot、legacy/全仓回归、文档/索引收口并停止在 M6 前
- [x] Packet 6 First Checkpoint 完成关系维度、事实/观察/归因/声誉分区、照料成本、四参数包、六类反事实、隐私/回退与写入边界预注册
- [x] Packet 6-1 完成 v10 四参数包、relation source/attribution/edge event/reducer 与 R02/R05
- [x] Packet 6-2 完成 care/request/resource-cooperation/nonviolent-avoid candidate adapter、物理结算与 R01/R03/R04；approach 继续只复用普通 move 的正向证据提案，不新增未验证专属 operation
- [x] Packet 6-3 完成 relation decay/hysteresis、R06、read-contract draft、privacy/recognizer-off、replay/snapshot、quick/full/实验/索引收口并停止在 M7A/M7B 前
- [x] Packet 8 First Checkpoint 完成 M2—M7 evidence DTO、v1/UI 基线、read-v2 三视角、strict validator、8 人 gate packs/variants、API/文件所有权/回退与浏览器收据计划冻结
- [x] Packet 8-1 完成 game-read-v2 DTO、server-side validator、三视角/payload/pagination/hash 负向 tests
- [x] Packet 8-2 完成 8 人联合 fixture/session、service routes、成功/失败/边界/反事实与旧 v1 server 回归
- [x] Packet 8-3 完成独立 fixed_scene_v2 UI shell、one resident inspector、world timeline/evidence drilldown 与 DOM validator
- [x] Packet 8-4 完成 full/experiments/index/docs 及本地 desktop/mobile browser receipts 后停止

## 验收标准

- 每个能力都区分 `CURRENT_EVIDENCE / DECISION / PROPOSAL / UNKNOWN / OUT_OF_SCOPE / HISTORY`。
- 正式产品/系统合同只含 4 条 outcome-level 需求；每条在同一节具备业务结果、当前条件、系统行为、主要责任区、成功、失败、边界、反事实和具名 `UNKNOWN`。
- 诊断至少覆盖 A01～A13，且能回答“当前模型为什么会看似无目的地等待”。
- 统一模型能用一条可重放链解释：失衡 → 目标 → 候选 → 选择 → 结算 → 关系/规则/身体更新 → 下一轮。
- 领导、群体、信任、暴力、祭司、神圣性、合法性和秩序不作为脱离个体与事件证据的宏观因果变量。
- 权威世界事实与居民超自然信念分区；需要压力不直接生成宗教，公开仪式逐人接收并真实结算，关闭 religion/ritual/sacred/legitimacy/order recognizer 不改变事件账或 state hash。
- 路线明确哪些基础必须串行、哪些夹具/文档/实现可并行，每个阶段有独立完成/阻塞标准。
- Prompt 包中的每个 `/goal` 都小于 4000 字符，包含 outcome、scope、constraints、required reading、verification、iteration 与 stop rule。
- 提示词包只包含 `/goal` 命令；每个 Goal 先完成 `First checkpoint` 的只读核对、执行计划、写入范围、回退与验证设计，遇到未决阻塞即停止，不进入实现。
- 串行 Goal 一次只启动一个；只有依赖图明确允许、共享合同已冻结且 worktree/文件所有权隔离的 Goal 才可并行。
- 文档链接存在，需求校验与 `git diff --check` 通过；Packet 1 的文档轮次不声称运行时能力，后续 packet 只依各自具名完成回执声称已验证范围。

## 当前进度记录

| 日期 | 阶段 | 动作 | 结果 | 下一步 |
| --- | --- | --- | --- | --- |
| 2026-08-04 | Intake | 将 Owner 口述压缩为 A01～A13 概念 Todo，建立独立 Goal 与分支 | 目标、证据边界、并行审计与禁改范围已固定 | 并行恢复设计、代码和实验证据 |
| 2026-08-04 | M0b～M1 | 并行审计原始理论、Python/live、E01～E15、Pilot、K3、read model/UI | 得到 0/13 完整、9/13 部分、4/13 缺核心模型的覆盖矩阵，并定位 95.8% 等待与 live 第 68 步边界 | 综合统一模型 |
| 2026-08-04 | M2～M3 | 形成多层稳态/目标/规则/学习/关系/权威模型、依赖 DAG、阶段验收与 11 组 Goal 提示词包 | 两份 DRAFT 交付文档已完成并通过结构校验 | M4 链接、索引与 Git 审计 |
| 2026-08-04 | M4 | 运行结构、链接、prompt、空白、Git 与 quick regression 校验 | diagnosis/roadmap/REQ validator 均 0 error/0 warning；9 个 Markdown 文件中的 40 个本地链接有效；11 个 Goal 均 <4000 字符且字段齐全；315+22+6 tests PASS | 等待 Owner 逐项确认 D1～D7 或启动 Packet 1 |
| 2026-08-04 | Prompt contract correction | Owner 指出计划模式与 Goal 模式不能同时运行；移除 11 个独立计划命令，把计划核对并入各 Goal 的首个检查点 | 11 个执行包统一为单 `/goal`；每个均含 `First checkpoint`；旧组合术语和独立计划命令块零残留；文档 validator、链接与 Git diff 复检通过 | 等待 Owner 启动 Packet 1 |
| 2026-08-04 | Packet 1 First Checkpoint | 只读核对 REQ、D1—D7、标签、载体责任、依赖、风险、验证、回退与 stop；把执行计划写入本 REQ | 未发现进入 D1 的未决阻塞；当前只授权逐项文档决策，D1/D3/D7 已有禁止性边界但剩余产品规则仍为 `UNKNOWN` | 下一轮只提交 D1 的一个 material decision 给 Owner |
| 2026-08-04 | Packet 1 D1 Decision Package | 将需求排序拆成 A 情境化偏序、B 情境化优先带、C 非支配候选前沿，记录共同硬边界、影响、推荐、验收与精确回复格式 | D1 决策包可供 Owner 单项确认；推荐仍为 `PROPOSAL`，未写成正式规则 | 等待 Owner 对 D1 的精确回复；不进入 D2 |
| 2026-08-04 | Packet 1 D1 Human Gate | 连续复核 D1 决策账与 Owner 回复状态；未收到 A/B/C、修正规则或明确保留为 non-blocking gate 的决定 | 同一 human gate 连续三轮未关闭；目标状态同步为 blocked-on-D1，所有未确认内容保持 `UNKNOWN` | Owner 回复 D1 后恢复；先记录语义差异，仍不同时进入 D2 |
| 2026-08-04 | Packet 1 D1 Owner Decision | Owner 原话：`D1 采用 A`；将 A 从 `PROPOSAL` 升为 `DECISION`，B/C 保留为当前版本拒绝的 `HISTORY` | D1 采用情境化偏序；分类为旧 P0 具体化、无 P0→P1 变化；D7 算法与参数继续 `UNKNOWN` | 本轮停在 D2 之前，等待下一项单独决策 |
| 2026-08-04 | Packet 1 D2 Decision Package | 将首个生存切片拆成 A 基础多通道、B 极窄双压力、C 完整身体—生态周期，记录共同因果边界、P0/P1 影响、推荐和 A 的最小验收合同 | D2 决策包可供 Owner 单项确认；推荐仍为 `PROPOSAL`，疾病和完整作物季节未进入本版本 | 等待 Owner 对 D2 的精确回复；不进入 D3 |
| 2026-08-04 | Packet 1 D2 Human Gate | 连续复核 D2 决策账与 Owner 回复状态；未收到 A/B/C、修正规则或明确保留为 non-blocking gate 的决定 | 同一 human gate 连续三个目标轮次未关闭；D2 保持 `UNKNOWN`，A/B/C 均不生效，目标状态同步为 blocked-on-D2 | Owner 回复 D2 后恢复；先记录 P0/P1 语义差异，仍不同时进入 D3 |
| 2026-08-04 | Packet 1 D2 Owner Decision | Owner 原话：`全部采用推荐方案`；在已展示的 D2 包中将唯一推荐 A 从 `PROPOSAL` 升为 `DECISION`，B/C 保留为 `HISTORY` | D2 采用基础多通道闭环；属于旧 P0 具体化、无 P1 提升；疾病、完整天气/季节和作物生命周期后置，路线同步收窄首包 | 本轮停在 D3 之前；后续逐项形成并写回 D3—D7，不重复要求确认未变化的推荐 |
| 2026-08-04 | Packet 1 D3 Owner Decision | 形成 A 六类最小责任先验、B legacy 原样承接、C 仅情境局部规则先验；依据 Owner 原话 `全部采用推荐方案` 使 A 生效 | 冻结六类语义责任、成人/新生儿边界、慢变和删除条件；无 P1 提升；字段形态与数值继续 `UNKNOWN` | 本轮停在 D4 之前；下一轮只处理 D4 |
| 2026-08-04 | Packet 1 D4 Owner Decision | 形成 A 因果细粒度权威层 + 抽象默认展示、B 双层都粗化、C 解剖级/写实默认；依据 Owner 原话 `全部采用推荐方案` 使 A 生效 | 冻结可失败的暴力因果阶段与展示不反向赋能；无 P1 提升；D6 可见性与 D7 参数/内容规格继续 `UNKNOWN` | 本轮停在 D5 之前；下一轮只处理 D5 |
| 2026-08-04 | Packet 1 D5 Owner Decision | 形成 A 小机制→小联合→72 人独立压力扩展、B 直接 72 人首验、C 只验小规模；依据 Owner 原话 `全部采用推荐方案` 使 A 生效 | 冻结 4—6 人 M7B、4—8 人 M8 与 72 人独立 Goal 的进入/失败归因；无 P1 提升；数值和发布门槛继续 `UNKNOWN` | 本轮停在 D6 之前；下一轮只处理 D6 |
| 2026-08-04 | Packet 1 D6 Owner Decision | 形成 A 三视角证据分区 + 最小披露、B 公开 + 全知 debug、C 共享解释叙事；依据 Owner 原话 `全部采用推荐方案` 使 A 生效 | 冻结 public/self/audit 语义、事实/推断分类与 fail-closed；无 P1 提升；授权/保留/DTO 和推断数值继续 `UNKNOWN` | 本轮停在 D7 之前；下一轮只处理 D7 |
| 2026-08-04 | Packet 1 D7 Owner Decision | 形成 A 责任注册表 + 预注册校准/holdout 分离、B 专家默认包、C 统一目标在线自调；依据 Owner 原话 `全部采用推荐方案` 使 A 生效 | 冻结参数责任、状态生命周期、批次隔离、失败/回退和缺包 fail-closed；无 P1 提升；全部实际值继续具名 `UNKNOWN` | 本轮停在合同压缩之前；下一轮只做 3—4 条正式需求与最终审计 |
| 2026-08-04 | Packet 1 Formal Contract Compression | 将 D1—D7 压缩为 R1 有目的行动、R2 学习/关系、R3 涌现协调、R4 解释/参数治理四条正式需求；每条写入成功/失败/边界/反事实，并建立 §2.6 旧 P0/P1 登记 | 唯一诊断载体升级为 `REVIEWABLE` 正式产品/系统合同；没有把实际算法、数值、授权或 release gate 从 `UNKNOWN` 提升 | 同步必要索引并执行最终完成性审计；不得进入实现 |
| 2026-08-04 | Packet 1 Final Contract Audit | 复跑 formal contract `prd/decision --strict`、REQ/roadmap `decision --strict`，并逐条核对 R1—R4、D1—D7、P0/P1、标签、链接、Goal、空白、状态漂移、变更类型与 Git diff | 四份 validator 均 0 error/0 warning；4 条需求各有 7 个合同字段和 4 类场景；7 个决策包、7 行 P0/P1、6 类标签、51 个相对链接、11 个 Goal（最长 1224）、6 文档空白和 9 个 Markdown-only 变更检查 PASS；`git diff --check` exit 0 | Packet 1 完成并停在实现之前；后续必须另开 Goal 明确选择一个 roadmap packet |
| 2026-08-04 | Packet 1 D8 Research Decision | 调研需求投射、符号意义、共同知识/仪式、合法性、失败信念与现实案例，并区分支持、混合、争议和禁止外推证据 | Owner 采用自然主义事实 + 有来源超自然信念 + 宗教中立机制；支持说明形成七阶段机制、5 组现实案例与 S01—S10 | 把 D8 压入 R1—R4、既有 roadmap 与必要索引；不进入 runtime |
| 2026-08-04 | Packet 1 D8 Contract Delta | 新增 §8.8 决策账，把符号/仪式/秩序责任分配给现有 M2/M5/M7B/M8，保持 11 个 Goal 与 No Runtime Work gate | D8 未新增 R5、A14 或独立宗教 packet；完整宗教组织/神职/超自然结算继续后置；历史 D1—D7 收据未改写 | 复跑 validator、链接、Goal-only、空白与 Git diff 审计后停止 |
| 2026-08-04 | Packet 1 D8 Final Contract Audit | 复跑 diagnosis `prd/decision`、REQ/roadmap `decision`、support note `evidence` 严格 validator，并核对 R1—R4、D1—D8、P0/P1、链接、Goal-only、空白、状态范围和 Git diff | 5 次 validator 均 0 error/0 warning；4 条正式需求、1 个 D8 包、8 行 P0/P1、62 个本地链接、11 个 Goal（最长 1335）、0 个 `/plan`、0 个 Goal 字段错误、0 个尾随空白、10 个 Markdown-only 状态文件与 `git diff --check` 全部 PASS | D8 文档落地完成并停止在 runtime 之前；下一步必须显式选择现有 roadmap packet |
| 2026-08-04 | Packet 2 First Checkpoint | 只读核对 config/state/event/read ownership、v1—v4 依赖、migration/fallback、独占文件、负向合同与回归矩阵，并先写回本 REQ | 采用 v4/state-v4/event-v2 + FOUNDATION_ONLY；D6 production auth 和 D7 actual values 不阻塞内部 foundation，但继续阻塞正式 API/UI 与行为 packet | 按最小 schema→reducer→events→fixture→migration 实施 |
| 2026-08-04 | Packet 2 Foundation Implementation | 增加 versioned resident contract、event evidence type、state root/actor foundation、zero-write advance gate、三视角纯投影、空 fixture 与 migration/snapshot tests | 新增 16 tests、相关 78 tests 与 quick 3/3 suites PASS；v1/v2/v3 和 game-read-v1 保持回归，view/recognizer 不改 state hash | 重建 E01—E15、索引并审计最终 diff |
| 2026-08-04 | Packet 2 Final Audit | 正式重建并只读验证 E01—E15，运行 4 份严格 requirement validator、code-indexer 和 Git diff 检查 | E01—E15 overall PASS；文档 validator 0 error/0 warning；索引 32/41/0。full 为 21/22，唯一失败是 Pilot-05 历史 dirty-worktree scope gate，而非本包断言 | Packet 2 完成并停止；M3 必须由新 Goal 显式启动 |
| 2026-08-05 | Packet 3B First Checkpoint | 只读核对 M2/M3A exact contracts、World Step 时间/屏障、账户/转移/replay、legacy food/ore/marker、K2 §5、K3 资源边界和 movement 逐节点语义，并先写回本 REQ | 固定 opt-in v6/state-v6/event-v4/projection-v3、逐资源/recipe 守恒、温度→地点暴露→body、in-transit 非重复分类、四层反事实、独占文件和版本隔离回退；无实施阻塞 | 先写温度/住所/燃料反事实与负向测试，再进入最小实现 |
| 2026-08-05 | Packet 3B M3B Reference Verified | 按温度/庇护/燃料→水→可达采集/搬运→风险/损失顺序实现 v6 参考切片，逐层复核守恒、replay、snapshot 和旧回归 | M3B 15/15、聚焦 69/69、ecosystem 363/363、quick 3/3 与 E01—E15 PASS；full 21/22 仅历史 Pilot05 dirty-scope gate；索引 35/47/0；零 disease/weather/season/crop 写入 | Stop reached；不启动 agency，M4 必须由新 Goal 显式授权 |
| 2026-08-05 | Packet 4A First Checkpoint | 只读核对 v4—v6 冻结合同、World Step prepare/attempt/resolver/settle、v3 live intent 与 12-step 等待分布；先写回 Need→Goal→candidate→feasibility→comparison 接口、反事实、D7 packs、独占文件和回退 | 固定 opt-in v7/state-v7/event-v5/projection-v4、calibration/holdout 分区和 signature-only player choice；selector 修改在 checkpoint 之后开始 | 按 Need→Goal→candidate→feasibility→comparison→live 顺序逐层首败/修复 |
| 2026-08-05 | Packet 4A M4A Reference Verified | 实现 actor-private Need/Goal/knowledge/feasibility/comparison、情境偏序、同链 player choice、12-step calibration/holdout 与 replay/privacy；复跑全部冻结版本 | M4A 28/28、M2—M3 48/48、World Step/core/旧 live/read 149/149、ecosystem 391/391、quick 3/3；calibration 96 selections 中 NPC remain 75，holdout invariant PASS；full 当次 20/22，其中 M runtime 缓存副产物已定点清理并复验 160/160，只剩历史 Pilot05 dirty-scope gate | Stop reached；M4B、学习、关系、暴力、领导、公开 read/API/UI 均未授权 |
| 2026-08-05 | Packet 4A Final Audit | 正式重建 E01—E15 并只读 status，精确移除一个测试生成的锁目录 `__pycache__` 后复跑 M runtime 独立校验；全根再生 code index 并二次 hash 核验确定性 | E01—E15 overall PASS；M runtime 160/160；index 38/55/0 且二次生成 drift 0；forbidden authority 命中仅为既有负向 guardrail，candidate semantic leakage、缺链目标和 trailing whitespace 均为 0；`git diff --check` PASS | Stop retained；不启动下一 packet，不 stage/commit/push |
| 2026-08-05 | Packet 4B First Checkpoint | 只读审计 legacy profile/practice、M4A pack/candidate/Goal/reducer、birth/maturity 与 D3/D7/K1/framework 边界；运行历史 profile/practice 43 tests 和 M4A 28 tests | 固定 opt-in v8/state-v8/event-v6/projection-v5、六责任显式 pack、四类完整 RuleSeed、legacy 不静默迁移、choice seed 排除、adult/dependent 分区、双情境删轴 Gate；71/71 baseline PASS，无实现 blocker | 先实现四类 RuleSeed 与 v8 事件/reducer，再进入最小 prior 调节器和 M4A 接线 |
| 2026-08-05 | Packet 4B M4B Reference Verified | 实现三类独立 adult packs、六责任 prior、四来源 RuleSeed、callability gate、M4A knowledge 投影、risk/uncertainty/Goal-persistence 调节、成人私有 assessment events 与 dependent/maturity 负边界 | M4B 16/16、M4A 28/28、legacy 43/43、ecosystem 407/407、E01—E15 PASS；calibration/holdout 各 12 steps/1800 events，六名成人存活；prior swap/same-seed/replay/snapshot continuation/display-name invariance PASS | Stop reached；M5 学习/修订、关系、暴力、群体、公开 read/API/UI、production 与产品接受参数均未授权 |
| 2026-08-05 | Packet 5 First Checkpoint | 只读审计 SourceMemoryAdapter/E03、civilization practice/E13、M4A/M4B、D7/D8/K1/K4，并预注册 v9 迁移、四包、五组对照、S01/S02/S06、消融、写入/回退和验证顺序 | baseline memory 4/4、civilization 17/17、M4B 16/16、M4A 28/28 PASS；固定 v9/state-v9/event-v7/projection-v6、root 去重、append-only lifecycle 和无社会关系边界，无实现 blocker | 按 direct outcome→visible demonstration→sourced record→revision→forgetting 实施 |
| 2026-08-05 | Packet 5 M5 Reference Verified | 实现四类 learning packs、24 条显式 M4B import、三条 runtime 来源管线、naturalistic/symbolic 共责、success/failure 多分支、root 去重、supersede/forget 与冻结 M4A 投影 | M5 10/10、resident 102/102、legacy 21/21、ecosystem 417/417、E01—E15 PASS；calibration/holdout 16 steps = 2534/2537 events；同场示范/远程伪造对照、下一次选择差异、source ablation、capability gate、event replay、verified snapshot continuation 与无全知/无超自然物理写入均 PASS | Stop reached；M6、关系、仪式协调、宗教组织、暴力、领导、群体、公开 read/API/UI、production 与产品接受参数均未授权 |
| 2026-08-05 | Packet 6 First Checkpoint | 只读核对 diagnosis §6.8、roadmap M6、M3—M5、K1/K2/framework 与 analysis care boundary；冻结 directed dimensions、事实/观察/归因/声誉、care cost、D7 packs、R01—R06、privacy/rollback/write scope | 上游聚焦 44/44 PASS；固定 opt-in v10/state-v10/event-v8、五个 active 非暴力维度 + 三个 reserved M7 域、四 pack、20-step 双分区与 read-v7 draft；无实现 blocker，运行时代码尚未修改 | 按 relation event→care candidate→outcome attribution→reputation projection 逐层首败/修复 |
| 2026-08-05 | Packet 6 M6 Reference Verified | 实现 v10 四包、private source/attribution/directed edge/lifecycle、care/request/cooperation/avoid 普通候选适配、care fact、read draft 与六类反事实；同步 docs/results/index | 专项 9/9、相关 53/53、quick 426/426 + 22/22 + 6/6、E01—E15 rebuild/status PASS；full 21/22 唯一历史 Pilot05 `WORKTREE-SCOPE` 例外；index 43/63/0 且二次 drift 0；`git diff --check` PASS | Stop reached；M7A/M7B 分拆但均未授权；无 stage/commit/push |
| 2026-08-06 | Packet 8 First Checkpoint | 只读核对 M2—M7 evidence DTO、game-read-v1、resident-action read、v10 relation draft、server/live session、fixed_scene validator、K3/D8/UI 边界；先冻结 read-v2、四 packs、8 人 variants、API、独占文件、回退和收据 | Python 聚焦 72/72、fixed-scene 6/6、Node syntax PASS；普通 v10 20-step/2,989 events 不产生关系边，故显式 source fixture 是硬 gate；M7A/M7B/ritual coordination 继续未授权，无实现 blocker | 按 DTO→server tests 开始；不得先写 UI 或补 M7 字段 |
| 2026-08-06 | Packet 8 M8 Local Reference Verified | 按 DTO→session/routes→UI shell→resident inspector→timeline/evidence→browser acceptance 实现独立 read-v2 与八人页面；注册四包、J01—J04、三视角与 fail-closed binding | 聚焦 25/25、fixed_scene_v2 5/5、quick 451/451 + 22/22 + old UI 6/6、E01—E15 15/15 PASS；desktop/mobile 与 public/self/audit 收据 PASS；full 21/22 仅历史 Pilot05 dirty-scope gate；index 46/70/0 且二次 drift 0 | Stop reached；不进入 72 人、Railway、production、M7A/M7B，不 stage/commit/push |
| 2026-08-06 | Parent Integration First Checkpoint | 只读核对 main/M7A/M7B 三工作区、M6 捕获提交、共享核心 semantic diff、冲突版本/read 合同、逐文件 ownership 与 Stop；checkpoint 前不写 runtime/UI/docs/results/index | 冻结 v11 M7A、v12 M7B、v13 parent、v8/v9/v10 evidence 与唯一 source-bound adapter；确认不能直接 cherry-pick，两个来源 worktree 必须保持只读 | 按 version→event/adapter→settlement→projection→read→UI 逐层合并 |
| 2026-08-06 | Parent v13 Integrated Reference Verified | 在 main 逐 hunk 合并 v11 M7A 与重编号 v12 M7B，新增 v13 parent contract/fixture/adapter、M8-v2 read/session/UI 与独立 parent receipt；保持两个来源 worktree 只读和 v1—v12 历史 | standalone 9/9 + 3/3、parent 4/4、联合 46/46、UI 5/5、quick 472+22+6、E01—E15 15/15、browser PASS；full 有效 21/22 仅历史 Pilot scope gate；index 50/77/0、52 files drift 0 | Stop reached；不进入 72 人、Railway、Godot、production、group/leadership/religion/sacred authority，不 stage/commit/push |
| 2026-08-06 | Owner Acceptance Playground Ready | 在不改 parent runtime/read/session schema 的前提下，为同一 fixed_scene_v2 增加 2/4/8 秒、3/5/Stop、单步/新局、相邻 verified envelope 洞察与 21 点本地轨迹 | public 三步连播自动停于 step 8；self/audit 各到 step 6 并显示合法身体差分；desktop/mobile overflow=0、控件 44 px、console=0；UI 5/5、quick 472+22+6、E01—E15 15/15、index 50/76/0、52 files drift 0 | `READY_FOR_OWNER_REVIEW`；等待 Owner 试玩决定接受/调整/拒绝，不进入 72 人、Railway、Godot 或 production |
| 2026-08-07 | Acceptance Remediation Phase 1—4 | 三 Scout 只读定位故障链；主 Agent 串行修 dependent knowledge、failure feedback、lethal Goal、care ledger；Worker D/E/F 隔离修 seed/root tests/M7B；主 Agent统一 parent joint | 专项 relation 10/10、threat 9/9、adult+agency 39/39、action/body/ecology/learning/threat 67/67、M8/parent/M7B 32/32；根规定命令 145/145（567.500s）OK；parent source 变为 Step 8/head 1622；旧 v1—v12 与 legacy M8-v1 保留 | Phase 5 预注册已提交；等待 Owner 确认，不提前调参 |
| 2026-08-07 | Acceptance Remediation Phase 6 Automated Verified | 在不改 live DTO/schema/write path 的前提下生成 audit-only trace-v3 隔离预览；主 Agent同时修复 UI 暴露的 adult persistence 缩短 hard emergency horizon 首错 | p004/p007 Step 33 hydration 均 active；预览 hash `1e55318…974a0`，七类 alert 153/9/6/0/0/0/8；diagnostics 15/15、fixed_scene_v2 20/20、三个 Node syntax PASS；最新根 resident 145/145（581.312s）、game-read-v2 13/13、quick 473+22+6 overall PASS；受保护 Owner HTML hash 不变 | 自动化完成；fresh desktop/mobile 因 `file://` 安全策略保持 `PROVISIONAL`；不覆盖、不发布、不调参 |
| 2026-08-11 | Acceptance Remediation Phase 5 + Final Reacceptance | Owner 确认门槛并授权合理 `CALIBRATION_ONLY` 微调；主 Agent按首错串行形成 parent overlay-v3，subagent 只读复核 hydration、nutrition 与 failure counterfactual；holdout 始终未读 | 独立八人 absolute Step 100：8/8 alive、26/26 Owner checks、same-seed/Step12 resume/final replay/Step1—100 lineage/conservation/per-actor/M7B/M8/privacy/zero-write exact；报告 `bc6deef…e8c3`；根 resident 145/145、M8 26/26、UI 20/20、Node、quick 473+22+6、E01—E15 rebuild/status、保留历史的独立 clean clone full 22/22 PASS；index 54/71/0 且二次 drift 0 | 九项 remediation 的本地 reference Goal 完成；visual 仍 `PROVISIONAL`，holdout/产品参数/72 人/Railway/Godot/production 不授权 |

## 完成性审计

| 目标要求 | 权威证据 | 判定 |
| --- | --- | --- |
| 唯一 active REQ/Todo 与索引入口 | 本文件、`AGENTS.md`、`.cursor/rules/prototype.md`、`docs/README.md` | 完成 |
| 原始设计、Python、实验与 UI 系统核对 | diagnosis §1、§3～§5 | 完成 |
| 生理、动机、目标、个性、规则/学习、关系、威胁、领导、照料与生老病死覆盖 | diagnosis A01～A13 矩阵 | 完成 |
| 统一居民行动模型并区分证据标签 | diagnosis §6；全文标签合同 | 完成 |
| 依赖路线与可并行工作流 | roadmap §1～§3 | 完成 |
| 每阶段 copy-ready Goal | roadmap §4，共 11 组；每组含 `First checkpoint` | 完成 |
| Owner 未决项不猜测 | diagnosis §8；D1～D8 已确认；M2 foundation、M3A—M7B standalone 与 parent-v13/M8-v2 local reference 已按各自 Stop 验证；所有候选包仅为具名 `CALIBRATION_ONLY` / `PROPOSED_FOR_HOLDOUT`；产品接受值、M8 后续、72 人与 production authorization 依 D7 A 保持具名 `UNKNOWN` | 完成 |
| 3—4 条 outcome-level 正式需求 | diagnosis §2 的 R1—R4 | 完成 |
| 每条需求的成功/失败/边界/反事实 | diagnosis §2.1—§2.4 各自的可证伪验收表 | 完成 |
| 旧 P0/P1 边界变化 | diagnosis §2.6；本 REQ 各 D 的 `P0/P1 影响` | 完成：D1—D8 无 P1 提升，完整宗教组织/神职/超自然结算等后置范围具名 |
| Packet 2 实现范围不越界 | config-v4/state-v4/event-v2、内部 evidence projection、空 fixture/tests、必要 docs/index/results；game-read/service/server/UI/M3 只读 | 完成：`FOUNDATION_ONLY` positive advance 零写入拒绝；无实际参数或行为能力声明 |
| Packet 2 最终校验 | foundation/diagnosis/REQ/roadmap strict validator、专项 16、相关 78、quick 3/3、full profile、E01—E15/status、code-indexer 与 `git diff --check` | 完成并有一项透明环境例外：合同与 quick/实验均 PASS；full 21/22，Pilot-05 仅因历史 worktree-scope gate 拒绝 tracked dirty paths |
| Packet 3B 实现范围不越界 | config-v6/state-v6/event-v4/projection-v3、ecology packs/fixture/tests、必要 docs/index/results；movement/civilization/game-read/service/server/UI/M4 只读 | 完成：有限供给、庇护、可达采集、搬运、风险和损失只通过结算事实写入；无 disease/weather/season/crop/agency 权威写入 |
| Packet 3B 最终校验 | 专项 15、聚焦 69、ecosystem 363、quick 3/3、full profile、E01—E15/status、code-indexer、forbidden scan 与 `git diff --check` | 完成；full 唯一历史 Pilot05 dirty-scope gate 例外已在回执逐项限定，不冲淡 M3B 守恒/replay 证据 |
| Packet 4A 实现范围不越界 | config-v7/state-v7/event-v5/projection-v4、agency packs/fixture/tests、内部 v7 live choice、必要 docs/index/results；game-read/service/server/UI/M4B+ 只读 | 完成：玩家只引用 generated + startable candidate；无 personality/learning/relationship/violence/leadership/social 权威写入 |
| Packet 4A 最终校验 | 专项 28、M2—M3 48、World Step/core/旧 live/read 149、ecosystem 391、quick 3/3、full profile、12-step calibration/holdout、snapshot/replay/privacy、E01—E15/status、code-indexer、forbidden scan 与 `git diff --check` | 完成：正式实验/status 15/15、索引 38/55/0 且二次生成零漂移；full 当次两项失败中的 M runtime 缓存副产物已清理并复验 PASS，只剩历史 Pilot05 dirty-scope gate，不冲淡 M4A 机制/replay/旧版本证据 |
| Packet 4B 实现范围不越界 | config-v8/state-v8/event-v6/projection-v5、adult packs/fixture/tests、冻结 M4A 窄接线与必要 docs/index；M5/game-read/service/server/UI/production 只读 | 完成：无结果学习、规则修订、关系、暴力、群体或社会答案 seed；人格只调节估计、阈值和坚持，不直接输出动作 |
| Packet 4B 最终校验 | 专项 16、M4A 28、legacy 43、ecosystem 407、12-step calibration/holdout、prior swap/same-seed/replay/verified snapshot continuation、显示名/choice-seed/newborn 边界、E01—E15、code-indexer 与 `git diff --check` | 完成：所有代码/实验测试 PASS；参数继续是 `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`，M5 保持未授权 |
| Packet 5 实现范围不越界 | config-v9/state-v9/event-v7/projection-v6、learning packs/fixture/tests、冻结 M4A 窄接线与必要 docs/index；memory/civilization/game-read/service/server/UI/production 只读 | 完成：仅本人实际来源更新；共同 root 去重；symbolic belief 无 world-write 权；无关系、仪式协调、宗教组织、暴力、领导、群体或开放式 LLM 学习 |
| Packet 5 最终校验 | 专项 10、resident 102、legacy 21、ecosystem 417、16-step calibration/holdout、S01/S02/S06、source ablation、event replay/verified snapshot continuation、E01—E15、code-indexer 与 `git diff --check` | 完成：所有代码/实验测试 PASS；参数继续是 `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`，M6 保持未授权 |
| Packet 6 First Checkpoint 不越界 | 仅本 REQ 的 M6 合同、写入范围、四 pack、六类反事实、privacy/read draft 与 rollback 预注册；运行时/docs/index/results 均未在 checkpoint 修改 | 完成：44/44 只读基线 PASS；实现代码全部发生在 checkpoint 记录之后 |
| Packet 6 实现范围不越界 | config-v10/state-v10/event-v8、relation/care packs/fixture/tests、冻结 M4A 窄接线、read draft 与必要 docs/index/results；resident agency/adult/learning/body 参数算法、game-read/service/server/UI/M7+ 只读 | 完成：无 universal score/reputation state、fear/attack/leadership/group write、family/care 标签授权或 public read 接线；求助/合作/回避复用 signal/transfer/move 普通物理链 |
| Packet 6 最终校验 | 专项 9、相关 53、quick 3/3、full profile、六反事实、same-seed/replay/verified snapshot、privacy/recognizer-off、E01—E15、code-indexer、forbidden scan 与 `git diff --check` | 完成并透明保留一项历史治理例外：机制、quick、实验、索引和 diff 均 PASS；full 21/22 唯一 Pilot05 readiness 因受保护 dirty worktree 的 `WORKTREE-SCOPE` gate 拒绝，不冲淡 M6 reference evidence |
| Packet 8 First Checkpoint 不越界 | 仅本 REQ 的 read-v2/request/source/view/pack/DTO、8 人 fixture/session、API、files、rollback 与 browser receipt 预注册；runtime/UI/docs/index/results 在 checkpoint 前保持只读 | 完成：72/72 + 6/6 + Node syntax PASS；明确 M7A/M7B 未授权、ritual 正向证据不可伪造、v1 冻结；下一步只从 DTO/server tests 进入 |
| Packet 8 实现范围不越界 | 新增 `resident_joint_fixture.py`、`game_read_v2.py`、`resident_game_session.py`、server 具名 v2 routes、五组 tests、独立 fixed_scene_v2 与必要 docs/index；冻结 M2—M6 算法、game-read-v1/fixed_scene-v1、M7A/M7B/K3/production | 完成：唯一写路由只推进普通 config-v10 step；无 actor intent/K3/script target；public/self/audit 分别构造，claim/belief/recognizer 无 world-write；未进入 72 人或发布 |
| Packet 8 联合 gate 与最终校验 | 四包 calibration/holdout 隔离、J01—J04、为什么行动/等待、资源/身体/关系/信念/主张/仪式缺口、成功/失败/边界/反事实、privacy/pagination/hash、old v1、desktop/mobile/browser receipts、quick/full/experiments/index/diff | 完成并透明保留一项历史治理例外：聚焦 25/25、UI 5/5、quick 3/3、E01—E15 15/15、浏览器 `PASS_LOCAL_REFERENCE_ONLY`、index 46/70/0 且二次 drift 0；full 21/22 唯一 Pilot05 `WORKTREE-SCOPE` 不冲淡 M8 evidence |
| Parent First Checkpoint 不越界 | 三工作区/M6 捕获基线、semantic diff、版本/read 冲突、逐文件 ownership、实施顺序、回退和 Stop 先只读写回；runtime/UI/docs/results/index 与两个隔离 worktree 未改 | 完成：明确 v11/v12/v13 与 evidence-v8/v9/v10，禁止 cherry-pick/覆盖/清理来源 worktree，按责任层逐步合并 |
| Parent v13 实现范围不越界 | shared core 语义合并、standalone threat/coordination、parent contract/fixture/adapter、M8-v2 fixture/read/session/UI/tests/docs/index；legacy v1—v12 和历史 receipt 保留 | 完成：adapter 仅 public settled observer/party-visible contact/response 且零授权；无 group/leader/religion/sacred/war/production state，无旧版本 downcast |
| Parent 联合 gate 与最终校验 | standalone/parent/replay、M7A→M7B lineage、三视角 privacy、M8-v1/v2 隔离、fixed_scene UI、quick/full/experiments/index/browser、isolated worktree audit | 完成并透明保留一项历史治理例外：9/9 + 3/3 + 4/4、联合 46/46、UI 5/5、quick 472+22+6、E01—E15 15/15、浏览器 `PASS_LOCAL_INTEGRATED_REFERENCE_ONLY`、index 50/77/0 且 52 files drift 0；full 有效 21/22 唯一 Pilot05 `WORKTREE-SCOPE` |
| Owner Acceptance Playground 补件 | 观看节奏、短程连播、单步/新局、合法视角差分、浏览器本地轨迹、三视角 desktop/mobile、回归/实验/索引与独立脱敏收据 | 完成：public 2 秒三步连播自动暂停，self/audit 单步身体差分；public 不构造私有摘要、self 仅 p003、audit 保留授权 owner/source；UI 5/5、quick 472+22+6、E01—E15 15/15、index 50/76/0、52 files drift 0；`PASS_LOCAL_OWNER_ACCEPTANCE_PLAYGROUND_ONLY`，Owner acceptance 仍 pending |
| 九项验收修复范围不越界 | dependent knowledge、failure feedback、lethal Goal、care/signal/ledger、parent-v13 `CALIBRATION_ONLY`、M8 seed、M7B、root tests、audit-only UI；base/holdout/死亡规则/legacy/production 冻结 | 完成：九项均有实现、专项反事实和集成证据；没有 target 私库全知、第二社会引擎、certificate/recognizer 写权、无限资源、脚本结局或产品参数提升 |
| 八人 100 Step 最终再验收 | Owner 九类门槛、same-seed、Step12 snapshot-resume、final replay、逐 Step lineage、逐资源守恒、逐人十类状态、M7B/M8/privacy/zero-write、全量回归 | 完成：audit-v5 26/26、8/8 alive、死亡 0；根 145/145、quick 473+22+6、M8 26/26、UI 20/20、Node syntax、E01—E15 15/15；保留原 Git 历史、叠加当前非临时文件且前后 clean 的独立克隆 `verify full` 22/22 PASS（726.8s，日志 SHA-256 `310e45f8084537414fd8a8179a2201b8c4a161047a3f532a817f429c5fa6da43`） |

## Sync Gate

- auto_index：最终以 repository-local code-indexer 命令 `python -B scripts/generate_code_index.py . --src-dirs prototype/mcsk_ecosystem scripts` 生成 54 indexed / 71 skipped / 0 warnings；auto_index 共 118 个文件，按文件名与文件 SHA-256 汇总的组合 SHA-256 为 `572b93e0a04ee3f0840fa479c9a0cdbeacd88150a33338c43c67b93a8ae2bf9f`，`INDEX.md` / `_meta.json` 分别为 `0bcf84bd57f244e3845c77cda67073868069a2b4521146627b7848e251bc222c` / `e5bbd40716ff43fd77abddb1020cb9255f639f5f9bd8689ae69a4f059a29dd00`；连续第二次生成 drift 0，未手改生成索引。
- 模块规范：居民行动正式合同保持 `REVIEWABLE`；M2 为 `COMPLETE / FOUNDATION_ONLY`，M3A—M6 为独立参考切片 `VERIFIED`；M7A-v11、M7B-v12 standalone 与 parent-v13/M8-v2 为 `REFERENCE_VERIFIED / STOP REACHED`。它们不是产品参数或 production 授权；72 人、Railway、Godot、production、group/leadership/religion/sacred authority 仍 `NOT AUTHORIZED/UNKNOWN`。
- TODO/进度：由本 REQ 与 L2/L3 入口同步。
- process_insights：保留 PI-002/PI-005，并新增 PI-006 固化 subject-known feasibility 与 authoritative settle 分层、player choice 只引用候选的隐藏耦合；不为一般设计讨论滥建。
- 资产/manifest：父任务完成后的 E01—E15 正式 rebuild/status 为 15/15 overall PASS，experiment index verdict PASS；新的脱敏 parent 浏览器证据只写入 `RESIDENT_GAME_READ_V2_PARENT_20260806.json`，结果为 `PASS_LOCAL_INTEGRATED_REFERENCE_ONLY`；旧 M8-v1 receipt 保留，未发布 Railway。
- 最终 full：首次“只有当前文件、没有原 Git 历史”的临时仓库按设计被 Pilot04 拒绝，错误为历史 commit 不存在，不计为实现失败或验收证据；随后在保留原历史的独立本地 clone 中叠加当前全部非临时项目文件并只在该 clone 内形成 clean commit，同一 `verify full` 22/22 PASS，clone 在运行前后均 clean。共享工作区没有为此 clean、stash、stage、commit 或覆盖。
- 临时文件：浏览器临时脚本/log/PID 已按 exact path/PID 清理；full 产生的单个 M runtime `__pycache__` 已定点移除并复验 160/160。两份独立验证 clone 与两份临时日志在记录结果/hash 后按四个 exact path 清理，剩余 0；它们不是项目资产。未清理、stash、stage 或覆盖本 Goal 开始前的 dirty/untracked Owner baseline，也未修改两个隔离 worktree。
- Git/ownership：main 仍为 `41a1cdc2bb49c1edad588b8cdc3744ec78c8bf08`；收口只读状态为 244 个 dirty/untracked path、staged 0，未 commit/push。原有及本 Goal 的 Owner/Agent 文件均保留，不沿用 2026-08-06 的 181 条历史快照。
- 隔离来源：M7A 与 M7B 最终 HEAD 均仍为 `de9b63dd3418ee3b5e20c6462b4ef39be83f0b63`；只读 status 分别为 63/61 条既有工作树记录。本任务未向任一路径写入，也未增加全局 safe-directory 配置。

## 收口清单

- [x] 无未归属临时文件
- [x] 无过期 active 链接或重复 REQ
- [x] 诊断、决策账本、路线与 Prompt 包完成
- [x] D1—D8 已压缩为 R1—R4，且旧 P0/P1 边界显式登记
- [x] 文档、Todo、L2/L3 必要索引完成最终状态同步
- [x] 最终 validator、链接、字段、Goal、空白与 Git diff 证据记录
- [x] 未决 Owner 问题具有明确影响与安全默认处理
- [x] Packet 2 foundation、空 fixture、replay/snapshot、D6/D7/D8 负向合同和 legacy 回归完成
- [x] M3B Stop 边界已成立；随后仅在 Owner 新 `/goal` 授权下进入 M4A
- [x] M4A Stop 边界已成立；未进入 M4B/学习/关系/暴力/领导/公开 read/API/UI，未 stage、commit、push 或 broad stage
- [x] M4B Stop 边界已成立；未进入 M5 学习/规则修订、关系、暴力、群体、公开 read/API/UI，未 stage、commit、push 或 broad stage
- [x] M5 Stop 边界已成立；未进入 M6、关系、仪式协调、宗教组织、暴力、领导、群体、公开 read/API/UI，未 stage、commit、push 或 broad stage
- [x] M6 First Checkpoint 已先写回合同、写入范围、隐私、六类反事实与回退；运行时代码在该记录前零修改
- [x] M6 reference implementation、六类反事实、read-contract draft、same-seed/replay/snapshot、privacy/recognizer-off、quick/full/实验与索引收口完成；Stop reached，未 stage、commit、push 或 broad stage
- [x] Packet 8 read-v2、八人 fixture/session/routes、三视角 fail-closed validator、fixed_scene_v2、J01—J04、old v1 回归及桌面/移动浏览器收据完成；Stop reached，未进入 72 人、Railway、production、M7A/M7B，未 stage、commit、push 或 broad stage
- [x] Parent First Checkpoint 已先冻结三工作区 ownership、v11/v12/v13 谱系、adapter、逐层实施/回退与 Stop；checkpoint 前 runtime/UI/docs/results/index 和隔离 worktree 零修改
- [x] M7A-v11、M7B-v12、parent-v13/M8-v2、显式 M7A→M7B adapter、legacy M8-v1 回归、三视角 read/UI、replay/privacy/守恒/消融、quick/full/实验/索引/浏览器收据完成；Stop reached，未进入 72 人、Railway、Godot、production 或宏观 authority，未 stage、commit、push 或 broad stage
- [x] 2026-08-07 验收修复 1—4、6—9 已实现并由主 Agent复核；共享 parent 从 Step 8 起含两轮四人 M7B，M8-v2 seed 与 actual config exact 绑定，adult persistence 不得缩短 hard emergency horizon
- [x] 仓库根规定 discover 命令在最新 hard-floor/UI 绑定状态下实际收集并执行 145 项：`Ran 145 tests in 581.312s / OK`
- [x] Owner 已确认 Phase 5 九类量化预注册，并补充授权所有合理的 `CALIBRATION_ONLY` 微调；授权不扩展到 holdout 或产品参数
- [x] 只修改具名 parent `CALIBRATION_ONLY` overlay 并达到 100 Step 门槛；base/holdout/死亡规则保持冻结，holdout 未读取或执行
- [x] fixed_scene_v2 只读异常诊断已生成隔离预览并通过 public/self/audit 负向隐私、20/20 UI 与 Node syntax 自动化核验，未覆盖现有 Owner HTML；fresh desktop/mobile 视觉证据保持 `PROVISIONAL`
- [x] 独立全系统八人 100 Step、same-seed/replay/snapshot-resume/lineage、逐人审计与全部业务/回归测试通过；保留历史的独立 clean clone `verify full` 22/22 PASS
