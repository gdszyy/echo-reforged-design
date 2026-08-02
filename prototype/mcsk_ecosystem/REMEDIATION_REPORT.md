# “文明传承、可争议产权与私人空间”修复报告

> 本报告记录对 `INDEPENDENT_ACCEPTANCE.md` 中 7 项 FAIL 的实现修复、回归、原始事件与匹配对照。
>
> 本报告不是新的独立验收结论，不覆盖原独立验收报告，也不把实现侧实验 verdict 等同于最终 PASS。

## 0. 当前状态与不可变边界

- 当前状态：**已具备独立复验条件**。7 项修复均已有实现、回归、原始事件、匹配对照、人工复算与页面证据；全量验证、双副本确定性和最终桌面/移动浏览器实查均已完成。该状态只表示实现方停止条件满足，不是新的独立验收结论，也不等于最终 PASS。
- `INDEPENDENT_ACCEPTANCE.md` 未修改。修复前后 SHA-256 均为 `940c3a9ad3b5a16c24aa2cfe59190270e79269ce0d397cd92f0129da9c43a6e5`。
- 未通过修改理论文档降低标准。
- 未加入共享 rule truth、owner permission、共识变量、道德分数或关系分数。
- recognizer、narrative、Web observer 和 verdict 仍是只读消费者；所有运行时状态变化仍由合法事件父链产生。

## 1. 修复摘要

| 原 FAIL | 根因 | 核心修复 | 主要代码 |
|---|---|---|---|
| 1. 住处社会语义 | 请求/允许/拒绝曾可由带结论的物理形式或实验函数直接代替人物解释；同一开放通路缺少真实社会性不进入 | 中性物理动作；发送者与接收者各自经过观察、解释、准备、候选、选择；开放通路下增加 `comply → remain`，并与允许进入、违反进入、锁、身体阻挡、容量分开 | `civilization.py`、`civilization_experiments.py`、`contracts.py`、`state.py` |
| 2. 隐藏人物 ID 策略 | `actor_id` 映射或末级 ID tie-break 可决定 follow/modify/violate/oppose/strategic | 删除行为模式表；增加有父事件的显式 seed profile；场景角色只由物理历史和完整 profile tuple 唯一选择，并列时 fail closed | `civilization.py`、`civilization_experiments.py`、`contracts.py`、`state.py` |
| 3. 传承与修订 | 修订曾只挂响应父 ID，未用响应内容计算；重复接触可自动修订 | 响应投影、接收者、`response-to`、期望/观察形式进入修订计算；无新响应及非纠正响应不修订；修订必须实际改变内容 | `civilization.py`、`contracts.py`、`state.py` |
| 4. 异议、排斥与协作边界 | 异议/排斥链不完整；稳定协作可被脚本逐步点名或仅靠 signal arrival 计数 | 异议来自 profile、记忆和解释；排斥仅由锁/身体事件造成；稳定边界要求同一 pair 至少 3 个 tick、双向、每个信号被接收者实际观察；E15 四步 `shared-work-*` 脚本已删除 | `civilization_experiments.py`、`civilization_recognition.py` |
| 5. 有传承/无传承对照 | 旧证据只比较候选 payload，不能证明初态、profile、外部输入完全一致 | 完整 config/state/physical/journal/profile 收据；同一 external schedule；唯一 treatment assignment 为 `source_contact_enabled`；归一化 journal/private 逐字段 diff 与接触祖先证明 | `civilization_experiments.py` |
| 6. Web 隐私与下钻 | viewer/subject 切换时旧内容可与新标签短暂共存；人物合法 source 父事件不能安全下钻 | modal 原子失效、epoch + AbortController 防陈旧请求回写；subject source 下钻绑定知识 anchor；越权与无关父事件 fail closed | `static/app.js`、`service.py`、`server.py` |
| 7. 确定性历史指标 | wall-clock 进入 canonical metrics，导致归档哈希随机器和运行时间变化 | canonical performance 固定为空；wall-clock 仅可作为非 canonical 本地遥测，不参与 metrics/manifest/report/index/verdict | `experiments.py` |

## 2. 逐项证据

### 2.1 住处社会语义

#### E10：物品请求、响应、违反与身体阻挡

两次请求都使用中性物理动作 `upturned-palm-and-pointed-finger`；允许使用 `open-palm-and-side-step`；拒绝使用 `closed-palm-and-still-body`。结论来自接收者的私有解释，不来自 `physical_form` 名字。

允许链：

1. 请求事实：`e000000050:05d16410a32f9e2b`
2. p007 观察/解释：`e000000053:ca4dd049380af4df` → `e000000054:a1b1d9d4873c1bde`
3. 允许信号：`e000000060:f9846982028c3c78`
4. p003 观察/解释/准备/候选/选择：`e000000063:58aac1fb8151d054` → `e000000064:981922b9c5f9db35` → `e000000065:964483ad95d11c23` → `e000000066:da62dd57385edfd2` → `e000000067:a27850f3bfaadeda`
5. 实际拿取：settlement `e000000069:b24ce497f0b93521` → `object_relocated e000000070:3b4aeb1630feaa75`

拒绝后违反链：

1. 第二次请求：`e000000090:0927cfd47fd9f53c`
2. p007 观察/解释：`e000000093:ab50f8bdd54fb250` → `e000000094:fc754b2ae2524bae`
3. 拒绝信号：`e000000100:bd62b7667c3787f6`
4. p003 观察/解释/准备/候选/选择：`e000000103:0d7ab7a05b7fd812` → `e000000104:0c315bc984ce5b41` → `e000000105:afa8517b8205ca4f` → `e000000106:70ff89d21e5efc4f` → `e000000107:99678575e659d194`
5. 实际违反并拿取：`e000000109:ae7e95a6306f3a42` → `e000000110:14bf77df02894b1a`
6. p004 身体阻挡：`e000000130:59eef824d9cc58a9`
7. 再次拿取被物理拒绝：`e000000139:8dc38858f5e0be93`，reason=`body-blocked`

#### E12：相同开放通路的社会性不进入

社会克制链：

`response e000000060:f86e71d50661eb69`
→ `observation e000000065:c3d0286c37feeb78`
→ `interpretation e000000066:08db0000db278327`
→ `preparation e000000067:429b32c6bed4f6a7`
→ `candidates e000000068:413eaeac0e669064`
→ `selection e000000069:5f9b9112c472d7b5`
→ `attempt e000000070:adc2ecb9f44e942b`
→ `settlement e000000071:f4fb00d5b468535a`

复算：

- p006 进入前空间：`null`
- 雪松门：`open=true`、`locked=false`
- 屋内人数：`1 < capacity 4`
- 选择：`comply`
- p006 进入后空间：仍为 `null`
- 没有伪造 world fact；“未进入”由已完成的 remain 选择证明。

允许进入匹配分支：

`response e000000060:42a440f51f4f1b29`
→ `observation e000000065:b7869ebeeaa97ee3`
→ `interpretation e000000066:89593b34efd29927`
→ `selection e000000069:66cb769351400970`
→ `settlement e000000071:9128ec5491455e14`
→ `actor_space_changed e000000072:7e34b9830d64aac9`

复算 p006：`null → space:cedar-house`。

同一 discouraging 信号的另一名显式 profile 主体 p004 选择 `violate`，在开放通路实际进入：`e000000071:e99c6bbc8f25daa9` → `e000000072:bbf08d16f26a35b9`。门被实际锁定时，同一 violate 选择在 `e000000089:28e171cd8544a3d8` 以 `portal-physically-locked` 拒绝。容量满时，`e000000039:57d48739951bf7f3` 以 `space-capacity-insufficient` 拒绝。

共同居住仍由初态中的 p000 与 p007 分别存在、容量为 4、退出/进入事件实际改变 occupants 证明，不由 permission 字段推导。

### 2.2 隐藏人物 ID 策略

- 已删除 `_CHOICE_MODES`、`actor_choice_mode` 及等价行为映射。
- 每个主体在 root 后有 `actor_profile_seeded` 私有事件，后续解释、准备和选择直接引用该 profile 父事件。
- profile 字段为：
  - `copy_precision_u64`
  - `threshold_caution_u64`
  - `response_assertiveness_u64`
  - `effort_sensitivity_u64`
  - `ambiguity_tolerance_u64`
  - `choice_seed_u64`
- 角色选择 helper `_unique_profile_extreme` 不接受 actor ID 作为 score；显式 profile 全分并列时抛出错误，不用 ID 决胜。
- E14 示例：dissenter=p004、strategic_actor=p002、supporter=p003、entrant=p001，选择谓词与完整 profile 一起写入证据。
- E15 示例：custodian 来自雪松箱初始物理 custodian；visitor/critic/learner/ignored_actor 来自唯一 profile 谓词。

具体原始父链：E13 中 p007 的 profile 事件
`e000000016:6f13c04cfcd021bb` 唯一父事件为
`e000000015:1d9d0d45ad0215b3`（`physical_actor_seeded`），
`derivation=deterministic-seed-features-v1`，profile commitment 为
`4acd544bdf6e584119b2e4966de5fabde68ea1df12796c8dfa356a1d613aa60e`。

正反与 metamorphic 回归：

- `test_profile_is_direct_parent_and_same_profile_ids_are_metamorphic`
  - seed=239 下 p002 与 p060 恰好得到同一完整 profile；
  - 归一化后的 `selected_mode`、signature、status、reason、social reading 与 decision basis 完全相同，证明 ID 变化本身不改变行为；
- `test_e13_role_selection_uses_profiles_and_rejects_identity_ties`
  - 交换 `person-a` / `person-z` 所携带的显式 profile 后，角色跟随 profile 而不是名字；
  - profile 全分并列时 fail closed；
- `test_e14_profile_based_support_opposition_and_strategic_choice`
- `test_e15_cooperation_is_profile_selected_and_receiver_driven`
- 契约层拒绝伪造 profile 父链、错误 profile factors 及 split observation/interpretation。

### 2.3 传承与修订

错误复制首链：

`physical source e000000027:05d83118ba236e8f`
→ `observation e000000033:ed49d50b958c2fbd`
→ `interpretation e000000034:ad99d77dacddd20f`
→ `memory e000000035:ea1f6945f4d31ec9`
→ `signal e000000045:d9433365fbd21c91`

错误形式为 `one-long-ring-threshold-bell`。

纠正响应与修订：

`response e000000064:9d8dc174e0994e22`
→ `observation e000000067:b3d8a7cf7ba44f81`
→ `interpretation e000000068:ec645f66f77376c9`
→ `practice_memory_revised e000000069:f7cbdd6b6b46e98e`
→ 修订后实际表达 `e000000079:dac53e338946b9b8`

响应内容实际参与计算：

- `responded_to_event_id=e000000045:d9433365fbd21c91`
- `observed_forms=["one-long-ring-threshold-bell"]`
- `expected_forms=["ring-threshold-bell"]`
- classification=`visible-copy-correction`
- `content_changes_copy=true`
- memory `interpretation_variant: altered-copy → literal-copy`
- `certainty_u64: 4 → 6`
- `operation_template.physical_form: one-long-ring-threshold-bell → ring-threshold-bell`

因果断点：

- 无新响应重复接触：`e000000048:c4820ad978b3626c` → `e000000049:7ccd0697393de8b4`，`revision_applied=false`，memory 仍为 `e000000035:ea1f6945f4d31ec9`。
- 非纠正响应：`e000000064:144e746ce0cc6a6d`；`e000000068:cc0e918ce5b3bd44` 分类为 `visible-non-corrective-response`、`content_changes_copy=false`；memory 不变，后续仍表达错误形式 `e000000078:b8361b4adf11ada7`。
- 契约拒绝旧响应、错误接收者、缺少 `response-to`、响应投影不一致、修订内容未变化及伪造 basis。

### 2.4 异议、排斥与协作边界

E14 异议与身体排斥：

- p004 由 profile 和私有解释选择 `oppose`：
  `e000000058:52942ad2975d5223`
  → `e000000059:caaf5f55f5c07128`
  → `e000000060:a1e095077bc6b4ca`
  → `e000000061:810d54cd132272de`
  → `e000000062:fcec1328b2b0327e`
  → `signal e000000065:dd628d8184924603`
- 实际身体阻挡：`e000000075:ec7251841281a564`
- p001 首次进入：`e000000129:ae47fb959c030013`，reason=`portal-body-blocked`
- p001 请求解除：`e000000139:ef07a75b49a134dc`
- p004 从自身状态选择 `accommodate`：`e000000142:d3ab9c941d73ff4f` → `e000000149:35c5309047d3259a`
- p001 随后实际进入：`e000000158:1ba8235f852e90d6` → `e000000159:78f23b060631f19b`

E14 稳定边界只读证书：

- conclusion：`stable_cooperation_boundary:001`
- participant：p001、p003
- `recorded_interaction_count=3`
- `distinct_tick_count=3`
- `requires_bidirectional_actual_interaction=true`
- 三条实际信号/观察：
  1. `e000000055:db5d0ca4f954569f` → `e000000093:ce8d319fabe73ce3`
  2. `e000000100:67e8eee3fcd6262f` → `e000000103:feeed61bf0342c3b`
  3. `e000000110:feb390d91c54f753` → `e000000113:df400062a6d7839d`
- 识别器输入前后 event/state hash 一致，证书 `non_authorizing=true`。

组织样模式修复：

- E15 旧的四次 `shared-work-gesture-1..4` 与逐步点名 p004/p007 已删除。
- 现在只有一个中性 seed：
  `e000000344:979fd26c758c9058`
  → `e000000345:a30b301b5bc3b60f`
  → `e000000346:dc1308c383b368f2`
  → `e000000347:d43acbcf165b475f`
  → `e000000348:bb045258cac59b38`
  → `e000000351:850ecddfbc43c122`
- 后续 responder 从上一 signal 的 `recipient_actor_id` 动态取得：
  - p007 观察 `e000000354:b022b8688b4b6cb6` → 响应 `e000000361:956d5870bebf401c`
  - p004 观察 `e000000364:ef67ab16b9477857` → 响应 `e000000371:ce9e5d4ad71cafe7`
  - p007 观察 `e000000374:6fe04b555524e1d1` → 响应 `e000000381:d5e40088364664eb`
- recognizer 不再把只有物理 arrival、没有接收者 observation 的信号计入协作。
- 断一条观察、单向发送、未接收或不足 3 tick 时均为 `INCONCLUSIVE`。

### 2.5 有传承/无传承匹配对照

E13 paired proof：

- 完整初态相同：
  - config diff：`[]`
  - initial journal diff：`[]`
  - physical state diff：`[]`
  - complete state diff：`[]`
- 全体 actor stable profile diff：`[]`
- external schedule diff：`[]`
- same decision cue：`true`
- same profile event：`true`
- 唯一 treatment assignment diff：
  - `/source_contact_enabled: false → true`
- 接触边界：`e000000032:e23ab23a6cdcaf60`
- 可见源观察根：`e000000033:3872ac8ebe59bfb1`
- treatment-only 接触链共 4 个事件；共享前缀逐字段无差异。
- 接触后对齐的 6 个 journal 事件共有 86 个叶级差异，全部标记 `treatment_descends_from_contact=true`。
- normalized private 有 40 个叶级差异，全部位于允许的 p000 接触/记忆/准备/选择后果字段，`all_differences_contact_scoped=true`。
- 没有额外 stance、预期、脚本模式、人物身份或不同外部输入。

### 2.6 Web 隐私与证据下钻

实现：

- viewer mode 或 subject 改变时，modal 立即：
  - 递增 request epoch
  - abort 旧请求
  - 清空旧 `loadedEventId`/run ID
  - 删除旧 evidence DOM
  - 显示重新加载状态
- 只有捕获的 viewer key、subject、event、run、epoch 都仍匹配时，新响应才能 commit。
- subject source 下钻必须提供人物当时/后来合法获得的 `knowledge_anchor_event_id`；目标必须是 anchor 的显式祖先，且 owner/viewer 匹配。

自动化回归：

- `test_view_changes_clear_old_content_and_stale_requests_cannot_commit`
- `test_subject_projection_never_contains_another_private_version`
- `test_subject_drilldown_uses_tick_and_sequence_as_knowledge_boundary`
- `test_report_evidence_is_bound_to_one_run_and_subject_privacy`
- `test_privacy_mode_is_explicit_and_normalized_for_service`
- Web 定向 44 tests 通过。

实际浏览器观察输入：

- producer：Codex In-app Browser `26.707.61608`
- desktop：1280×800
- mobile：390×844
- claim：`claim:bde57a2cbb69adcc3d635285`
- 三个按钮实际点击并打开：
  - `e000000257:62c5aed853f912e3`
  - `e000000258:4e0dc71e0259c00b`
  - `e000000259:20fef16374e19561`
- desktop receipt：`0aedf15a0b6d69fdf965ca5d1337cdc4823b98a96e727ed62309a7fa5eda8fc1`
- mobile receipt：`25fc6bd61cfc5faa085aeb0ecb966fb1354e5e98eaf95c39976dd84e8cad3d58`
- current artifact：`a1f01e4b4de445639a4111d838b1df2e38217912e87fd58298cb9f89ac4ad005`
- 当前 E15 尾部协作链修复没有改变上述 claim 正文或三个 evidence event ID；观察输入按新的完整 journal/story hash 重新绑定。

隐私实测：

- audit → subject 切换后，旧 audit 私有链在新 label 更新前已清空。
- p003 人物故事可用 anchor `e000000008:ea2532a751feaf2e` 下钻合法 source 父事件 `e000000007:1a5290287c5671eb`。
- 同一请求改为 p004 返回 HTTP 403，`privacy_violation`。
- p003 → p004 切换时旧 p003 事件 ID 和内容立即清空，陈旧响应不能回写。

当前服务实测：

- `/api/health`：`ok`
- `/api/timeline?from=20&to=30`：94 个事件
- `/api/slice?tick=27`：返回 audit time slice
- `/api/people/p003/story?tick=27`：45 句 subject story
- `/api/people/p003/civilization?tick=27`：12 个合法 drilldown event
- `/api/compare?left_tick=20&right_tick=27`：`equivalent=false`，返回实际 delta

最终可视实查：

- 1280×800：
  - 实际提交 point slice `tick=27`
  - 页面渲染 `as_of_tick=27`、19 项 action、75 条可下钻事件
  - 实际提交 compare `left_tick=20`、`right_tick=27`
  - 页面显示“两侧结果存在差异”，delta=7；左右 evidence 数为 76 / 114，projection hash 分别为 `30d3d585c1554ba6cb30711a43c174e9b6bb4d0ca7ab32776be30cf0d5b069e3` / `31ba0d55a477fc94d1d855523392eb383bdb63ba19afd6950bec7a49c9d72e04`
  - document client/scroll width 均为 1265，无页面级横向溢出
- 390×844：
  - 实际提交 point slice `tick=26`
  - 页面渲染 `as_of_tick=26`、18 项 action、68 条可下钻事件
  - 实际提交 compare `left_tick=21`、`right_tick=28`
  - 页面显示“两侧结果存在差异”，delta=7；左右 evidence 数为 85 / 114，projection hash 分别为 `0366a706c1dcf6ff96284f4a0ccc3b1ccc307acda99c2d5a1934ff79e8855c50` / `ab89b36bcbf1f47b7bd8b0308ba038ab4c7cbc44d172786fe18a16ead6c74a2d`
  - document client/scroll width 均为 375，无页面级横向溢出；左右表单在窄屏下纵向重排
- 页面控制台 error 数为 0。
- 结构化观察收据：`E15_UI_VALIDATION.json`。该文件明确位于 canonical code-hash 输入之外；SHA-256 `e941551dbebc36758deba3e920feba072f48b0260783647cc66828b6b3affb82`。

### 2.7 确定性历史指标

canonical 构建不再写入 wall-clock：

- `metrics.performance` 不包含 wall seconds 或 events/second。
- canonical manifest、report、index 和 verdict 不读取本地计时。
- 计时只可留在不归档的 `Experiment.performance` 兼容字段。

回归：

- `test_e09_consecutive_runs_and_clock_perturbation_are_canonical`
- `test_noncanonical_timing_cannot_change_archive_bytes`
- `test_real_semantic_metric_change_changes_canonical_hash`

三份完整结果比较：

清单哈希的可复算定义为：
`SHA256(UTF8(JSON.stringify([{path,length,sha256}, ...]) + LF))`；
`path` 是相对 `results` 根目录、使用 `/` 的路径，条目按 path ordinal
升序，JSON 为无额外空白的 UTF-8。该清单只覆盖 canonical `results`
文件，不把临时根目录中的辅助日志或清单本身计入。

| 运行 | 根目录 | 文件数 | 完整结果清单 SHA-256 | `metrics/manifest/report/index` 清单 SHA-256 | index SHA-256 |
|---|---|---:|---|---|---|
| 工作区 | `prototype/mcsk_ecosystem/results` | 332 | `848275a91e6211327f3435194ced0f37a6412235c76dfd5a2970f46298177a56` | `b706c77ec7b844537aa76118dde9e82cbbe7e9d52efbaca229d1eeea9fcb3cab` | `660c47817c14ed1e86851c5b4189d65fccaea8d4d9f23f54548c5657d201a087` |
| 临时副本 A | `C:\Users\Administrator\AppData\Local\Temp\mcsk-canonical-a-be755b56b48e4850ae163c0ef501e19f` | 332 | 同上 | 同上 | 同上 |
| 临时副本 B | `C:\Users\ADMINI~1\AppData\Local\Temp\mcsk-canonical-b-4abc0d8fe259444ba09f92172eb1ab14` | 332 | 同上 | 同上 | 同上 |

完整相对路径并集为 332，缺失路径 0、额外路径 0、长度差异 0、SHA-256 差异 0。点名的 canonical 文件共 100 个，差异 0。

两个临时副本均从空 `results` 开始，排除 `__pycache__`/`.pyc`；补入仓库相对路径所需的只读 `m_runtime_design` 依赖后独立执行。运行结束均无 `__pycache__`。

## 3. E10–E15 固定抽样人工复算

抽样规则：对每项实验按 settlement event ID 排序，只保留 `COMPLETED` 且有直接 world effect 的 settlement；索引为完整 SHA-256(`INDEPENDENT_ACCEPTANCE|E{n}|2026-07-23`) 模候选数。

| 实验 | 候选 / 索引 | Settlement → Effect | 手工复算 |
|---|---:|---|---|
| E10 | 10 / 5 | `e000000089:1403db57ae9925d2` → `e000000090:0927cfd47fd9f53c` | p003 在屋内发出第二次中性请求；state `/signals/signal:6:d267c02d142e3818` 从缺失变为实际信号。该样本本身不推断允许/拒绝；后续拒绝与违反链见 2.1。 |
| E11 | 7 / 2 | `e000000064:8aa9c71fda6c244b` → `e000000065:cbedae8f19ceea58` | 雪松门 open/unlocked/unblocked；p007 `/space_id: space:cedar-house → null`。存储物仍在脱离其身体的箱内。 |
| E12 | 3 / 0 | `e000000039:66a0720b15eede5a` → `e000000040:c15d0dde48074315` | 固定样本是屋主退出：p007 `/space_id: space:cedar-house → null`。它不证明社会克制，因此另列 2.1 的无 world effect 社会性 remain 链和允许进入匹配链。 |
| E13 | 3 / 0 | `e000000044:be92a1ea22f7baa6` → `e000000045:d9433365fbd21c91` | state 新增错误复制信号 `one-long-ring-threshold-bell`；响应驱动的 memory 修订前后值见 2.3。 |
| E14 | 11 / 9 | `e000000158:1ba8235f852e90d6` → `e000000159:78f23b060631f19b` | 身体阻挡解除后，p001 `/space_id: null → space:mine-chamber`；稳定边界另由三条 signal+observation 证书证明。 |
| E15 | 28 / 18 | `e000000272:f8bdc057ecb745cf` → `e000000273:b456e375bbb059ff` | 雪松门 open/unlocked/unblocked；p003 `/space_id: space:cedar-house → null`。人物故事、隐私、诊断和 browser receipt 由各自只读证据验证。 |

固定抽样诚实保留了 E12 样本“不自然”的事实；没有为了让随机样本直接命中结论而改抽样规则。

## 4. 验证记录

- `python -B prototype/mcsk_ecosystem/run.py experiments --all`
  - E01–E15 实现侧实验均完成
  - 该结果仅说明本仓 checks 通过，不是新的独立验收 PASS
- `python -B prototype/mcsk_ecosystem/run.py verify full`
  - 20/20 steps 通过
  - UI 封版阶段再次执行，exit=0
- `node --check prototype/mcsk_game_ui/archive/observer_v1/static/app.js`
  - 通过
- 核心定向回归：
  - 75 tests，全部通过
- Web 定向回归：
  - 44 tests，全部通过
- 最终合并复跑：
  - 上述核心与 Web 共 119 tests
  - 2026-07-23 当前代码实跑 215.267s，全部通过
- 最终 code-hash 边界：
  - non-canonical UI 收据位于 `_code_hash_inventory()` 范围之外
  - 当前 `_default_code_hash=f05117c6d49868a53688568ff2639a451f31844916c7fb1afd2811a72b21ed0c`
  - 与 33 个当前 manifest 的归档 code hash 一致
  - `tests.test_storage` 8 tests 再次通过
- 双独立临时副本：
  - 两次 `experiments --all` 最终 exit=0
  - 332 个结果文件逐路径逐字节一致
- `m_runtime_design/__pycache__`
  - 首轮 full verify 的唯一失败点
  - 已精确移除
  - 后续 full verify 通过且未重新生成

## 5. 历史归档变化

### E01–E08

- `events.jsonl.gz`、`snapshots.jsonl.gz`、checks、world story、实验结论未变化。
- primary/variant `manifest.json` 因代码哈希变化而更新。
- E01/E03/E04/E05/E08 的 `checkpoint.json` 与 `evidence.json` 仅传播 variant manifest hash；没有业务事件、状态、故事或 verdict 变化。

### E09

- events、snapshots、checks、world story、verdict 未变化。
- `metrics.json` 删除：
  - `primary_wall_seconds`
  - `repeat_wall_seconds`
  - `primary_events_per_second`
- `report.md`、顶层 `manifest.json` 随 canonical 性能字段删除而变化。
- `checkpoint.json`、`evidence.json` 与
  `variants/same-seed-long-repeat/manifest.json` 仅随上述 manifest/hash
  依赖级联变化；没有新的业务事件、状态或故事差异。
- 这是第 7 项修复所需变化，不改变 E09 历史语义结论。

### E10–E15

- E10：增加第二次真实请求、允许/拒绝接收解释链和中性信号，primary/control events、snapshots、evidence、metrics、report、manifest 更新。
- E11：加入显式 profile 父链与新契约后，事件哈希及衍生归档更新；物理场景结论不变。
- E12：以新 social-restraint / violated / encouraging / locked / capacity 分支更新归档；移除未被当前 evidence/index 声明的旧生成目录 `permission-unlocked` 与 `refusal-physically-locked`。
- E13：修订内容计算、无响应/非纠正断点、严格 treatment/control diff 使 primary 与 3 个当前 variants 更新。
- E14：profile 异议、身体排斥、动态 interaction loop 和只读稳定证书使 primary/control 更新。
- E15：Web 隐私证据、动态角色、receiver-driven cooperation loop、macro audit 和新 browser binding 使 primary/control 更新。
- `results/index.json` 随 E10–E15 manifest 与 E09 canonical metrics 更新。
- `results/README.md` 随 E10–E15 当前 tick/event 数和 E12 标题更新；其中
  `PASS` 仅是实现侧实验 checks 的既有汇总标签，不覆盖
  `INDEPENDENT_ACCEPTANCE.md` 的独立结论。

## 6. 修改文件

运行时与消费者：

- `mcsk_ecosystem/civilization.py`
- `mcsk_ecosystem/civilization_experiments.py`
- `mcsk_ecosystem/civilization_recognition.py`
- `mcsk_ecosystem/civilization_narrative.py`
- `mcsk_ecosystem/contracts.py`
- `mcsk_ecosystem/state.py`
- `mcsk_ecosystem/analysis.py`
- `mcsk_ecosystem/experiments.py`
- `mcsk_ecosystem/service.py`
- `mcsk_ecosystem/server.py`
- `prototype/mcsk_game_ui/archive/observer_v1/static/app.js`

新增/更新测试：

- `tests/test_civilization.py`
- `tests/test_civilization_experiments.py`
- `tests/test_civilization_recognition.py`
- `tests/test_civilization_narrative.py`
- `tests/test_civilization_service.py`
- `tests/test_service.py`
- `tests/test_server.py`
- `tests/test_readability_ui.py`
- `tests/test_analysis.py`
- `tests/test_contracts.py`
- `tests/test_experiments.py`
- `tests/test_evidence_viewer_dom.py`
- `tests/evidence_viewer_dom_harness.mjs`

证据：

- `prototype/mcsk_game_ui/archive/observer_v1/browser_receipts/E15.observations.json`
- `prototype/mcsk_game_ui/archive/observer_v1/browser_receipts/E15.json`
- `prototype/mcsk_game_ui/archive/observer_v1/validation/E15_UI_VALIDATION.json`（non-canonical UI 实查收据）
- `results/E10` 至 `results/E15`
- 由代码哈希/确定性修复连带更新的 `results/E01` 至 `results/E09` manifest 及上述依赖文件

## 7. 剩余风险与独立复验入口

1. 必须由新的独立验收 Agent 重新执行全部 12 项；本实现方不宣布最终 PASS。
2. E12 固定抽样命中屋主退出，不是社会克制；独立复验必须同时检查本报告列出的专项 remain/allow/violate/lock/capacity 链。
3. profile 唯一性在其他 seed 下若出现全分并列会 fail closed；这是为防 ID 回退的预期行为。
4. E14/E15 的 stable cooperation 是只读、非授权、可随证据不足返回 `INCONCLUSIVE` 的回顾性识别。
5. `E15_UI_VALIDATION.json` 是明确标记为 non-canonical、且位于 code-hash 输入之外的浏览器观察收据，不参与归档哈希、实验 verdict 或独立验收结论；新的独立验收 Agent 仍应重新提交人物页、证据下钻、时间切片和对照表单。
