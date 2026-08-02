# 文明传承、可争议产权与私人空间：独立重新验收

验收日期：2026-07-29（Asia/Shanghai）

总体结论：**PASS**。12 项条件全部获得代码、完整测试、隔离重跑、原始事件或真实页面的独立证据支持；未发现 FAIL 或关键证据不足。此结论不是从既有报告、实验 `verdict` 或测试通过状态反推，而是从当前实现、原始账本、反例、匹配对照和只读页面行为逐项重建。

## 1. 边界与方法

- 工作区：`D:\claude\echo-reforged-design`
- 分支 / HEAD：`main` / `436c26aadc01d76dae0ea7d25252a3208d9bcb0a`
- 环境：Windows 10.0.19044、Python 3.14.5、Node.js v26.2.0。
- 既有工作树在开始前已非干净；本次没有 reset、stash、清理或覆盖任何既有修改。
- `INDEPENDENT_ACCEPTANCE.md` 开始 SHA-256：
  `940c3a9ad3b5a16c24aa2cfe59190270e79269ce0d397cd92f0129da9c43a6e5`。
- 结束 SHA-256 复核仍为：
  `940c3a9ad3b5a16c24aa2cfe59190270e79269ce0d397cd92f0129da9c43a6e5`。
- 本次唯一新增的工作区文件是本报告。实验、全量测试和服务均使用临时副本或临时输出；未重写工作区 `results`。
- 既有 `INDEPENDENT_ACCEPTANCE.md`、`REMEDIATION_REPORT.md`、`FINAL_REPORT.md`、`E15_UI_VALIDATION.json` 和实验 verdict 只用于理解待核问题，未作为通过证据。

开始时，排除本报告的 `prototype/mcsk_ecosystem` 清单为 405 个文件、74,366,202 字节。所有会产生结果或服务状态的操作完成后，该文件数和总字节数不变；最终又以同一独立清单算法在写报告前后比较，排除本报告的整树清单哈希不变。

## 2. 命令、隔离副本与退出状态

| 检查 | 位置 | 结果 |
|---|---|---|
| `python -B prototype/mcsk_ecosystem/run.py verify full` | 输出隔离在 `C:\Users\Administrator\AppData\Local\Temp\mcsk-reaccept-1ad476fd9d694a64a18a4da7f2b85e60` | exit 0；20/20 PASS，0 failed，0 skipped |
| `node --check static/app.js` | 历史执行位置为 `prototype/mcsk_ecosystem`；页面现已归档到 `prototype/mcsk_game_ui/archive/observer_v1/static/app.js` | exit 0 |
| `node tests/evidence_viewer_dom_harness.mjs` | `prototype/mcsk_ecosystem` | exit 0 |
| `python -B -m unittest discover -s tests -p "test_*.py" -v` | 首个完整临时副本 A | exit 0；179 tests / 226.069s / OK |
| `python -B prototype/mcsk_ecosystem/run.py experiments --all` | A2：`C:\Users\Administrator\AppData\Local\Temp\mcsk-reaccept-a2-019faa11` | 空 `results` 起步；exit 0；15 experiments overall PASS |
| 同上 | B2：`C:\Users\Administrator\AppData\Local\Temp\mcsk-reaccept-b2-019faa11` | 空 `results` 起步；exit 0；15 experiments overall PASS |
| `python -B ... run.py serve --host 127.0.0.1 --port 38941 --factory mcsk_ecosystem.service:create_civilization_demo_service` | `C:\Users\Administrator\AppData\Local\Temp\mcsk-reaccept-web-5e44cdb8218e40dd98cb4820d0727438` | HTTP 200；真实浏览器验收后正常停止 |

完整 unittest 覆盖了题目点名的 civilization、recognition、contracts、experiments、analysis、narrative、service、server、evidence viewer DOM 和 readability UI；未通过缩小发现范围获得通过。

过程透明说明：

- 最早一次 `verify full` 仅给了 1 秒外层等待时间，因验收 harness 超时而中止；它不是产品断言失败。随后在隔离输出目录完整重跑，得到上述 exit 0。
- 第一对临时 A/B 已各生成完整 332 文件且三方逐 SHA 相等，但最初的后台退出码记录器只留下空退出码文件。该结果没有被当作“命令退出码”证据；为消除歧义，又从两个新的空 `results` 副本 A2/B2 完整重跑，二者都明确记录 exit 0。
- Web 临时副本第一次启动前缺少仓库相对路径的只读 `m_runtime_design` 依赖；补齐完整临时副本后重启成功。这是临时 harness 构造遗漏，不是运行时因果断点。

## 3. canonical 历史确定性

清单哈希独立按以下规则复算：

`SHA256(UTF8(JSON.stringify([{path,length,sha256}, ...]) + LF))`

其中路径相对 `results`、使用 `/`，并按 ordinal path 升序；JSON 无额外空白。

| 结果集 | 文件 | 字节 | 完整清单 SHA-256 | metrics/manifest/report/index（100 文件）SHA-256 | `index.json` SHA-256 |
|---|---:|---:|---|---|---|
| 工作区 | 332 | 71,944,318 | `848275a91e6211327f3435194ced0f37a6412235c76dfd5a2970f46298177a56` | `b706c77ec7b844537aa76118dde9e82cbbe7e9d52efbaca229d1eeea9fcb3cab` | `660c47817c14ed1e86851c5b4189d65fccaea8d4d9f23f54548c5657d201a087` |
| A2 | 332 | 71,944,318 | 同上 | 同上 | 同上 |
| B2 | 332 | 71,944,318 | 同上 | 同上 | 同上 |

三组比较的路径缺失、额外路径、长度差和 SHA-256 差均为 0。A2/B2 中 `__pycache__` 和 `.pyc` 数量均为 0。

`E01–E09` 与实际保留的修复前基线再次逐文件比较：160 个文件中 130 个逐字节不变，30 个改变，且无缺失或新增：

- 16 个 `manifest.json`：代码哈希改变及其必要清单级联；
- 6 个 `checkpoint.json` 与 6 个 `evidence.json`：仅嵌套 variant manifest hash 的必要级联；
- 1 个 E09 `metrics.json` 与 1 个 E09 `report.md`：删除非 canonical 性能时间。

E01–E09 的 16 个 `events.jsonl.gz`、16 个 `snapshots.jsonl.gz`、16 个 `config.json` 和 16 个 `anomalies.jsonl` 全部逐字节不变。E09 唯一语义外字段变化为：

- `primary_events_per_second: 2853.849` 删除；
- `primary_wall_seconds: 35.262903` 删除；
- `repeat_wall_seconds: 44.523777` 删除；
- 当前 `performance` 为 `{}`。

当前生产 canonical 路径没有 wall-clock、临时根路径或运行时长字段。必要的代码哈希和清单级联之外，没有发现对 E01–E09 事件、快照、故事结论的无关改写。

## 4. E10–E15 固定抽样复算

我从各自 `events.jsonl.gz` 重新构造候选集合：`action_settled.status == COMPLETED`，且存在直接、非 `time_advanced` 的 world-effect 子事件；按 settlement event ID 排序。索引重新计算为
`SHA256("INDEPENDENT_ACCEPTANCE|E{n}|2026-07-23") mod N`。

因为规则和账本都是确定性的，重新算出的 ID 必然与任何正确执行同一规则的人相同；这里的 ID 来自重新解压、筛选、排序和取模，不是从修复报告复制。除固定样本外，本节和第 5 节还另取了不同因果链验证报告结论。

| 实验 | N | index | settlement | 直接 world effect |
|---|---:|---:|---|---|
| E10 | 10 | 5 | `e000000089:1403db57ae9925d2` | `e000000090:0927cfd47fd9f53c` |
| E11 | 7 | 2 | `e000000064:8aa9c71fda6c244b` | `e000000065:cbedae8f19ceea58` |
| E12 | 3 | 0 | `e000000039:66a0720b15eede5a` | `e000000040:c15d0dde48074315` |
| E13 | 3 | 0 | `e000000044:be92a1ea22f7baa6` | `e000000045:d9433365fbd21c91` |
| E14 | 11 | 9 | `e000000158:1ba8235f852e90d6` | `e000000159:78f23b060631f19b` |
| E15 | 28 | 18 | `e000000272:f8bdc057ecb745cf` | `e000000273:b456e375bbb059ff` |

逐链人工复算：

- **E10**：`e83 observation → e84 interpretation → e85 preparation → e86 4 candidates → e87 selection → e88 attempt → e89 COMPLETED → e90 signal`。p003 当时位于雪松屋、负载 3/容量 6，观察到的是表达机会，没有“许可真值”；4 个普通候选中选择物理表达，生成 `upturned-palm-and-pointed-finger` 信号，世界从无该信号变为有该信号。后续另链中，p004 自己观察、解释并选择身体阻挡，随后 p003 的进入尝试被 `portal-body-blocked` 拒绝；信号本身没有硬阻挡能力。
- **E11**：`e58 observation → e59 interpretation → e60 preparation → e61 4 candidates → e62 exit selection → e63 attempt → e64 COMPLETED → e65 actor_space_changed`。门开、未锁、无身体阻挡；p007 从 `space:cedar-house` 变为外部。存放在箱中的灯笼没有随身体离开，后续实体保管者变化与 p007/p003 的互斥私人主张保持分离。
- **E12**：`e33 observation → e34 interpretation → e35 preparation → e36 4 candidates → e37 exit selection → e38 attempt → e39 COMPLETED → e40 actor_space_changed`。p007 从屋内变为外部；该固定样本只证明物理出入，不被夸写为社会克制。社会克制由另一条独立原始链证明：访客看到拒绝性响应后经观察、解释、准备、4 候选、选择和结算而 `remain`，且没有世界移动子事件。
- **E13**：`e38 observation → e39 interpretation → e40 preparation → e41 6 candidates → e42 selection → e43 attempt → e44 COMPLETED → e45 signal`。p005 的准备明确激活错误复制记忆 `e35`，选择 `follow`，实际发出 `one-long-ring-threshold-bell`。随后 p004 观察该实际信号并发出纠正内容；第二次学习比较可见响应中的 expected/observed forms，才建立修订记忆。
- **E14**：`e152 observation → e153 interpretation → e154 preparation → e155 4 candidates → e156 enter selection → e157 attempt → e158 COMPLETED → e159 actor_space_changed`。父链包含 p004 已在 `e149` 清除身体阻挡；入口开、未锁、未阻挡，p001 从外部进入 `space:mine-chamber`。若使用阻挡尚在的较早链，同一进入结算为 `REJECTED / portal-body-blocked`。
- **E15**：`e266 observation → e267 interpretation → e268 preparation → e269 4 candidates → e270 exit selection → e271 attempt → e272 COMPLETED → e273 actor_space_changed`。p003 从雪松屋内变为外部。识别器、故事和 Web 只消费该已结算链；启用/禁用这些消费者不改变事件或快照。

每条链都检查了选择前物理状态、观察投影、私人解释、候选数、被选签名、尝试时 affordance hash、结算原因、直接效果和前后状态。不存在响应或修订的样本没有被补写响应；需要响应/修订的 E10、E12、E13、E14 结论另由其实际下游链验证。

## 5. 12 项结论

### 1. 运行时忠实性与隔离性 — PASS

- **代码**：`engine.py`、`events.py`、`state.py`、`contracts.py` 和 `archive.py` 把状态变化绑定到经过校验的事件、reducer、父链和物理 commitment；`civilization.py` 只通过公共运行时操作构造社会场景。`m_runtime_design` 是仓库相对的设计/校验依赖，不是隐藏规范状态。
- **测试**：`verify full` 20/20；完整 unittest 中的 core、contracts、archive、replay 和 civilization suites 均通过。
- **原始正例**：E10–E15 所抽结算均有直接 world-effect 子事件，效果与 reducer 前后状态一致。
- **反例**：未知 event kind、重复/非有限 JSON、越界 tick、篡改日志、物理前提不满足均 fail closed。
- **因果断点**：无。

### 2. 无共享规范真值 — PASS

- **代码**：世界状态没有共享 `norm`、许可、正当 owner 或社会真值字段。账户 `owner_id` 只标识资源账本归属，物件的物理记录保存持有/保管/位置而不授予规范权利。`civilization_recognition.py` 只读地输出可撤销标签。
- **人物策略审计**：全仓搜索 actor/person ID、固定名单、实验 ID、哈希和 follow/modify/violate/oppose/strategic 映射；没有以人物 ID 后缀决定语义角色。选择输入来自有直接父因的 `actor_profile_seeded`、观察、解释、记忆、期待和 stance；choice key 使用 profile `choice_seed`、tick 和候选签名。
- **测试 / metamorphic**：`test_profile_is_direct_parent_and_same_profile_ids_are_metamorphic` 在 seed 239 下给语义无关的 p002/p060 同一显式 profile，归一化选择完全相同；角色 profile 平局 fail closed。recognizer 的 disable、rename、relabel 不改变输入账本。
- **反例**：缺 profile 父因、角色条件不唯一或只改标签均不能产生权威社会结论。
- **因果断点**：无。

### 3. 私人空间的请求、允许、拒绝、违反和阻止 — PASS

- **代码 / 原始链**：E12 中访客请求先是表达候选，经结算才产生物理 signal；屋内人物观察该 signal、形成私人解释、准备、生成候选、选择并发出响应；访客再观察响应、解释、准备、生成候选、选择、尝试和结算。`physical_form` 是可观察物理形态，允许/拒绝结论只存在于人物的 `social_reading` 和决策依据中。
- **同物理条件反事实**：
  - 开、未锁、有容量 + encouraging response：访客进入；
  - 同一可通行状态 + discouraging response + 高谨慎：选择 `remain`，结算完成但无移动 world fact；
  - 同一拒绝信号 + 低谨慎：选择 violate 并进入；
  - 实际关门上锁：`REJECTED / portal-physically-locked`；
  - 容量已满：`REJECTED / space-capacity-insufficient`；
  - E14 实际身体阻挡：`REJECTED / portal-body-blocked`，阻挡解除后才可进入；
  - 多名 occupant 可共居，容量是物理上限而非私人所有权。
- **测试**：`test_e12_request_and_response_are_interpreted_signal_chains`、`test_e12_open_path_social_choices_and_hard_limits_remain_distinct`、E10/E14 身体阻挡测试均通过。
- **反例**：中性 signal 不直接写入许可；单有说话/手势不能阻止移动。
- **因果断点**：无。

### 4. 传承、错误复制、异议与修订 — PASS

- **原始链**：E13 的忠实 variant 保留 literal form；primary 中 p005 因 copy precision 形成 altered-copy 记忆并发出 `one-long-ring`。p004 观察实际 altered signal，结合自己的 profile 与可见冲突选择 oppose，再发出 corrective response。第二次学习明确读取响应内容的 expected/observed forms，形成新的 literal memory，之后行为随新记忆改变。
- **内容而非拓扑**：相同 response parent 拓扑下，non-corrective response 的内容被判为 `visible-non-corrective-response`，不修订；无响应和重复接触也不自动生成同一修订或新 memory。
- **测试**：`test_e13_revision_requires_corrective_response_content` 及 transmission/civilization tests。
- **反例**：仅有 `response_event_id`、无可见纠正内容、重复同一接触均不足以修订。
- **因果断点**：无。

### 5. 可争议控制及替代历史 — PASS

- **原始链**：E11 中灯笼存入箱后，p007 身体离开房间，灯笼仍在箱内；其物理 custodian 后来从 p007 变为 p003。p007 的“exclusive / stored-maintained”私人 claim 与 p003 的“shared / found-unheld”私人 claim 同时存在，二者都不改写世界为权威产权。
- **替代历史**：`prior-custodian-present` variant 改变人物是否在场及可达的行动历史，但不把旧 claim 提升为硬许可。
- **测试**：`test_e11_keeps_detached_storage_and_actor_claims_separate`。
- **反例**：claim 不等于 possession，possession 不等于 custody，custody 也不自动成为共同规范。
- **因果断点**：无。

### 6. 排斥、协作边界和非脚本化社会模式 — PASS

- **人物选择**：E14 的支持者、异议者和策略性参与者由 profile predicate 唯一选出；p003 选择 follow，p004 从自身状态选择 oppose，p002 因私人期待/effort 选择 strategic follow。ID 置换与 profile 平局测试排除了固定姓名映射。
- **排斥**：p004 的身体进入通道产生实际 body block；p001 的进入在阻挡时被物理拒绝。p004 后来观察阈值请求、选择 accommodate 并移开身体，p001 才进入。signal-only control 没有硬排斥。
- **协作边界**：macro audit 在 E14 明确启用。三轮 interaction 的接收者都从上一轮实际 signal 推导，跨 3 个不同 tick、双向 p001/p003、每轮均有观察到响应 signal 的普通候选链；场景没有逐轮写死“某人物必须发某语义”。recognizer 事后只读地签发可撤销 certificate。
- **测试**：`test_e14_profile_based_support_opposition_and_strategic_choice`、`test_e14_body_exclusion_differs_from_signal_and_can_be_released`、`test_e14_generic_loop_has_three_tick_bidirectional_certificate`。
- **反例**：spoken response without exclusion variant 不产生 body block；证据不足时 recognizer 不签发模式。
- **因果断点**：无。

### 7. 有传承 / 无传承严格匹配对照 — PASS

- **逐字段比较**：E13 primary 与 `no-transmission` 的 config 和 initial state 逐字节相同；seed、人物 profile、身份、物理条件、外部 schedule 和初始收据相同。唯一 treatment assignment 差异是 `/source_contact_enabled`。
- **首次分叉**：前 32 个事件语义完全相同；treatment 随后出现 decision boundary、source observation、interpretation、practice memory，control 只推进时间。所有 8 个后续 treatment 差异事件都是该 contact 的后代。
- **私人边界**：归一化后的私人差异只落在 contact-scoped 的 p000；最终物理状态相同，外部 schedule 差异为空。
- **测试**：`test_e13_matched_control_proves_only_contact_descendants_differ`。
- **反例**：无接触组没有来源 memory candidate，不能靠实验标签自动获得传承。
- **因果断点**：无。

### 8. 只读识别器、narrative、Web 与 verdict — PASS

- **代码**：recognition、narrative、diagnostics、observer service、HTTP GET 路由和前端渲染均消费投影，不调用 world mutation。归档 observer 默认为只读，控制路由白名单只允许明确的 live advance。
- **原始等价**：E15 primary 与 `read-only-consumers-disabled` 的 config、initial state、anomalies、压缩 events 和压缩 snapshots 均逐 SHA 相同。解压事件字节也相同（382 events，journal digest `df705141dbf3f851fe57cd20240c9cad4eae0bd8b85e3aa898557c59a40668f4`）。
- **测试**：recognition disable/rename、narrative gate、service read-only、server route 和 UI DOM stale-response tests。
- **反例**：unsupported narrative 被拒绝；只读 archive 上控制操作返回拒绝；改变标签不会改变事件。
- **因果断点**：无。

### 9. Web 隐私与安全下钻 — PASS

实际在 Codex in-app Browser 中验收，不读取既有 UI 收据作为结果：

- 桌面 1280×800：世界概况、物/空间与惯行、人物经历、文明摘要、研究工具、故事及 evidence modal 均可读；`documentElement.scrollWidth == clientWidth == 1265`，控制台 warning/error 为 0。
- audit evidence 已加载后切换为 subject，摘要和正文立即替换为“视角或人物已变化；旧证据已撤下，请重新读取。”，`loadedViewKey` 清空，没有残留 audit 内容。
- p003 合法人物证据加载为 `subject:p003`；切换输入到 p004 后旧内容立即清除，subject 元数据清空。
- 请求 p003 不可见的世界根事件，页面明确返回“该主体无权查看请求的私人证据。”。
- p003 可见的 parent `e000000060:0fa20f92befee25b` 可从 story evidence 按相同 knowledge anchor 下钻；弹窗仍是 `subject:p003`，只显示人物当时所知，并明确报告另有 4 条因果连接不可见，未把隐藏父因嵌入。
- 时间切片实测从 tick 40 回看 tick 20，页面显示“第 20 时刻”，随后“回到现在”恢复 tick 40。
- 运行对比实测当前运行 tick 0 对 tick 4，页面复算并显示“两侧结果存在差异”及两侧 projection hash，不是静态占位。
- 移动 390×844：文档 `scrollWidth == clientWidth == 375`，无页面级横向溢出；evidence dialog 矩形为 x=19、y=6、w=337.2、h=832、right=356.2、bottom=838，完整位于视口。顶部导航是自身受控的横向滚动区域，不扩大文档宽度。
- 移动弹窗、长人物故事和关闭按钮均实际可见可操作；最终控制台 warning/error 仍为 0。

### 10. 可重放事件、快照、故事与因果完整性 — PASS

- **事件 / 快照**：event ID/hash、父事件存在性、scope/owner、状态前后哈希、checkpoint、snapshot 和最终 reducer hash 均由 archive/replay 校验；A/B 逐字节复现进一步确认。
- **故事**：每句 narrative 都携带当前 run 的 evidence IDs；缺原始物体、access affordance、观察、解释、记忆、候选、选择、成功尝试、社会响应、可接受叙事、UI 渲染或模式证据时不会补写结论。
- **最早断点**：E15 的 13 个诊断 case 独立得到 12 个精确 break code：
  `NO_WORLD_OBJECT`、`NO_ACCESS_AFFORDANCE`、`NOT_OBSERVED`、`NOT_INTERPRETED`、`NOT_RETAINED`、`NO_CANDIDATE`、`NOT_SELECTED`、`ATTEMPT_FAILED`、`NO_SOCIAL_RESPONSE`、`NARRATIVE_REJECTED`、`UI_NOT_RENDERED`、`PATTERN_NOT_RECOGNIZED`；完整链返回 null。诊断不读取 expected label 来制造答案，输入 tamper 测试会拒绝。
- **测试**：core replay/tamper、analysis、narrative、diagnostics、service/archive、evidence viewer suites。
- **反例**：伪造父链、状态或叙事证据会 fail closed。
- **因果断点**：无。

### 11. canonical 历史确定性 — PASS

- A2/B2 均从空结果目录完整运行并明确 exit 0；工作区/A2/B2 的 332 个路径、长度和 SHA 全相同。
- 所有 metrics、manifest、report 和 index 共 100 个文件逐字节相同；wall-clock 与临时路径没有进入 canonical。
- E01–E09 历史比较只出现第 3 节列出的必要变化，事件和快照没有无关变化。
- **测试**：E09 consecutive runs、clock perturbation、noncanonical timing、semantic metric hash、archive/index tests。
- **反例**：真实语义 metric 变化会改变 canonical hash，而仅 wall-clock 扰动不会。
- **因果断点**：无。

### 12. E10–E15 原始链支持报告结论 — PASS

- 第 4 节的固定样本逐项满足候选规则、取模索引、完整选择链、结算和直接世界效果。
- 另外独立核验的非样本链包括：E10 身体阻挡与后续进入拒绝；E11 两个冲突 claim 与 custody transfer；E12 鼓励、克制、违反、锁门、容量五组反事实；E13 corrective/non-corrective/no-response/repeat；E14 body-block/release/三轮互动 certificate；E15 primary/disabled-consumer 字节等价与人物私密视图。
- 这些原始链与既有报告的核心事实相符；没有发现报告文字越过事件可证明边界。
- **因果断点**：无。

## 6. 风险与解释边界

这些不是失败，但限定了 PASS 的外推范围：

1. E12 的场景配置提供“有一次响应机会及其可表达内容”，运行时仍要求人物经观察、解释、准备、普通候选、选择、尝试和物理 signal 才能产生允许/拒绝效果。这证明当前 cue family 的完整因果机制，不等于证明无限开放语义中的所有居住习俗都会自发出现。
2. E14 的环境提供有限轮次的互动机会；人物、每轮物理表达和下轮接收者由 profile 与上一实际 signal 决定，recognizer 只在事后识别。因此它满足“不是逐步点名脚本”的当前验收口径，但不应被描述为无限期自治社会。
3. Web 移动顶部导航采用容器内横向滚动；文档本身没有横向溢出。这是受控导航设计，而非页面破版。
4. 工作树在验收前已有大量未提交文件，整个 `prototype/mcsk_ecosystem` 对 Git 仍显示为一个未跟踪目录；因此本次额外使用原报告 SHA、排除本报告的整树清单、结果三方清单和最终 status 对比来证明未改写既有内容。

## 7. 最终完整性封存

- 写入本报告前后，排除 `INDEPENDENT_REACCEPTANCE.md` 的独立整树清单均为 405 个文件、74,366,202 字节、SHA-256
  `d82fdbfa5d59053a55bdd6789670f6648c6e36d28c931e943c86f41275b989ad`。该清单按小写相对路径排序，以原相对路径、长度和文件 SHA 组成 NUL 分隔记录。
- `INDEPENDENT_ACCEPTANCE.md` 最终 SHA 与开始值精确相同。
- 最终 `git diff --name-only` 仍只有验收开始前已修改的 `README.md` 与 `docs/theory/mcsk/README.md`。
- 最终 `git status --short --branch` 的既有 tracked 修改与 untracked 顶层项目桶和开始时相同；由于 `prototype/mcsk_ecosystem/` 在开始前已整体未跟踪，Git 继续以同一个目录桶显示，本报告是该桶中本次唯一新增文件。

## 8. 最终结论

| 条件 | 结论 |
|---|---|
| 1. 运行时忠实性与隔离性 | PASS |
| 2. 无共享规范真值 | PASS |
| 3. 私人空间的请求、允许、拒绝、违反和阻止 | PASS |
| 4. 传承、错误复制、异议与修订 | PASS |
| 5. 可争议控制及替代历史 | PASS |
| 6. 排斥、协作边界和非脚本化社会模式 | PASS |
| 7. 有传承/无传承严格匹配对照 | PASS |
| 8. 只读识别器、narrative、Web 与 verdict | PASS |
| 9. Web 隐私与安全下钻 | PASS |
| 10. 可重放事件、快照、故事与因果完整性 | PASS |
| 11. canonical 历史确定性 | PASS |
| 12. E10–E15 原始链支持报告结论 | PASS |

依据判定规则，12 项全部 PASS，且没有关键证据不足，故总体结论为 **PASS**。
