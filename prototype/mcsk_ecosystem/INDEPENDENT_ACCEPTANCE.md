# MCSK Ecosystem 独立最终验收

- 验收日期：2026-07-23
- 验收对象：`prototype/mcsk_ecosystem`
- 验收方式：只读检查当前代码、原始账本、快照、E01–E15 实验包、独立重跑副本和实际 Web 页面
- 总体结论：**FAIL**

## 1. 结论摘要

本次验收不采信 `FINAL_REPORT.md`、实验 `report.md` 或运行器打印的既有 verdict，而是从当前实现和原始事件重新核对。

12 项条件中，5 项 PASS、7 项 FAIL、0 项 INCONCLUSIVE。按照“一个 FAIL 即总体 FAIL”的停止规则，总体只能为 **FAIL**。

| # | 验收条件 | 结论 | 最关键证据或最早断点 |
|---:|---|---|---|
| 1 | 随身物品、身体跟随、统一容量，且权利不来自 `owner_id` | PASS | E10/E11 的物理位置、递归载荷与容量拒绝链 |
| 2 | 离身位置、占有、保管、权利主张可分离 | PASS | E11 的灯笼留置、保管人变化和并存私人主张 |
| 3 | 住处请求/允许/拒绝/闯入/共同居住/锁，以及锁与社会预期的区别 | FAIL | E12 请求/拒绝虽被观察，但解释事件没有解释该信号；拒绝与允许的未上锁分支都进入 |
| 4 | 传承链从证据一直因果贯通到响应 | FAIL | E13 `e000000026:76baeaef507f8a49` 的“错误抄写”由人物 ID 模式决定；后续响应只是拓扑父节点，不决定修订 |
| 5 | 不知情、知道、预测、准备、公开支持保持分离 | PASS | 私有状态字段和 E13/E14 事件链分离；无接触分支没有实践记忆 |
| 6 | 异议、违反、排斥、协作边界、组织样模式来自人物事件 | FAIL | E14 有具体身体事件，但异议/违反由人物 ID 映射预设，稳定协作识别器实际产出为 0 |
| 7 | 同物理条件的有/无传承差异只经过观察—记忆—候选链 | FAIL | E13 物理控制匹配，但有传承分支还新增由人物 ID 推出的 stance，并进入准备事件 |
| 8 | 关闭或改名只读识别器不改变底层事件、状态、选择 | PASS | E15 enabled/disabled 原始事件逐字节相同，改名只改变输出标签 |
| 9 | 世界/人物叙述逐句有证据且人物视角不泄漏 | FAIL | 服务端与叙述账本检查通过；实际页面切换到人物视角时先改隐私标签却保留旧 audit 私有内容，直到再次提交 |
| 10 | 缺机制时报告第一个因果断点 | PASS | E15 13 个诊断用例均命中预期最早断点；篡改期望标签不改变观察结果 |
| 11 | 保存恢复、重放、快照、指标、故事与 E01–E09 历史结果一致 | FAIL | 独立重跑仅 E09 性能指标和其哈希级联不同，故“指标/历史结果保持一致”不成立 |
| 12 | E10–E15 每项随机抽取原始链并人工复算报告结论 | FAIL | 六项均完成可复现抽样；E12/E13/E14 的物理结果可复算，但其社会语义结论不能由所抽账本链推出 |

### 最高优先级断点

1. **硬编码人物社会选择。** `mcsk_ecosystem/civilization.py:739-749` 把 `pNNN` 的数字部分取模映射到 `follow/ask/modify/violate/oppose/ignore/strategic`。该模式随后决定 E13 的错误/忠实抄写和 stance（`1296-1311`）、准备模式（`1967-1992`）以及候选选择范围（`2108-2121`）。这不是从人物观察、解释、记忆或响应中产生的社会差异。
2. **住处信号没有进入人物解释。** E12 的请求、允许和拒绝是可引用的物理信号，但相关 `practice_interpretation` 为 `null`；人物是按预设模式进入，而不是因为解释了允许、拒绝或社会预期。
3. **响应不决定修订。** E13 第二次学习把响应事件加入父节点和字段，但实际从 `altered-copy` 变为 `literal-copy` 的条件是同一来源的 `exposure_count`；测试也证明没有该响应时重复观察仍会发生同样修订。
4. **“稳定协作边界”没有被账本识别出来。** E14 的身体阻挡、让开、进入和退出是真实事件，但 `metrics.json` 的 coordination 全部为 0；实验又以 `audit_macro=False` 跳过宏观识别，因此 report 中的 “stable cooperation” 超出其实际识别结果。
5. **页面视角标签与已渲染内容不同步。** evidence modal 从 audit 切到 subject 时，`app.js:3293` 只调用 `updateViewerControls`，没有调用 `loadEvidence`。页面立即宣称“只显示某人物当时所知”，但仍保留此前 audit 返回的其他人物私有观察、解释、准备和候选。
6. **历史性能指标不可重现。** E01–E15 的独立副本重跑中，298/302 个归档文件逐字节一致，但 E09 的三个 wall-clock/throughput 值变化，导致 `E09/metrics.json`、`E09/manifest.json`、`E09/report.md` 和顶层 `index.json` 不一致。

## 2. 独立执行与隔离

为遵守“不修改实验数据”，`experiments --all` 在系统临时目录中的完整只读副本上执行；原工作区的结果包未被重写。

执行结果：

```text
python -B prototype/mcsk_ecosystem/run.py experiments --all
exit 0；E01–E15 运行器均自报 PASS；耗时约 612.8 秒

python -B prototype/mcsk_ecosystem/run.py verify full
exit 0；20/20 验证步骤通过；耗时约 187.8 秒

node --check prototype/mcsk_game_ui/archive/observer_v1/static/app.js
exit 0
```

`verify full` 覆盖 ecosystem、civilization、narrative、archive/replay、M runtime 参考实现与独立验证，以及历史 MCSK/Pilot 02–05 回归。命令通过只说明现有断言均满足，不能覆盖本报告发现的缺失因果约束。

独立重跑副本与当前 `results` 比较：

- 文件数：302 对 302；
- 逐字节一致：298；
- 不一致：`E09/metrics.json`、`E09/manifest.json`、`E09/report.md`、`index.json`；
- 事件、快照、checkpoint、config、initial state、evidence、anomalies、语义指标和故事内容均一致；
- 不一致的 E09 原始值 → 重跑值：
  - `performance.primary_events_per_second`: `2853.849` → `2613.827`
  - `primary_wall_seconds`: `35.262903` → `38.501016`
  - `repeat_wall_seconds`: `44.523777` → `39.448809`

## 3. 分项验收

### 3.1 随身物品与统一容量 — PASS

代码复核：

- `mcsk_ecosystem/state.py` 的物品位置由 `location_id`、`space_id`、`inside_object_id`、`carried_by_actor_id` 表达，没有用 `owner_id` 形成访问权。
- `mcsk_ecosystem/civilization.py:575-605` 递归解析容器/携带链；`716-736` 的可达性只检查同一物理位置、身体阻挡、容器开闭和物理锁。
- 身体载荷把人物可替代资源质量与递归携带物质量放进同一容量计算；`owner_id` 或 claim 不参与可行性判断。

原始链复核：

- E11：`e000000067:ad60f00602130804` 后，p007 已到 field；traveling bag 及其内的 carved object 随 p007 到 field，而留在 cedar-house chest 内的 lantern 仍位于 settlement/cedar house。
- 按 `tests/test_civilization.py:64-81` 的容量回归配置独立重建：p003 容量为 3、已有资源质量为 3，再拿质量为 1 的物品时，结算 `e000000031:3e1dfcbf924b4d2d` 为 `REJECTED / body-capacity-insufficient`。

复算：`3 + 1 = 4 > 3`，与拒绝原因一致。没有发现 `owner_id` 直接授予不可侵犯性。

### 3.2 离身位置、占有、保管和主张分离 — PASS

代码复核：`form_claim` 只写人物私有版本，不改变物品位置、持有人、容器锁或访问条件（`mcsk_ecosystem/civilization.py:1462` 起）。

E11 主实验原始链：

- p007 私人主张：`e000000047:d9f82485a8ddb73d`
- p007 离开 cedar house：`e000000057:7c87fb019d75caaa`
- p007 旅行到 field：`e000000067:ad60f00602130804`
- p003 对同物形成自己的主张：`e000000082:1671ea67e6e3d424`
- p003 拿起 lantern：`e000000092:d1e4e7b5c1a3dc9f`
- p003 把 lantern 留在 house：`e000000102:003f1c296db86de8`

最终复算：lantern 位于 `space:cedar-house`，没有 holder，custodian 为 p003；p007 与 p003 的冲突私人主张同时保留。真实位置、实际持有、保管和权利主张确实可分离。

### 3.3 私人住处与进入语义 — FAIL

物理层可确认：

- cedar house 初始共同居住者为 p000、p007，空间容量为 4。
- 拒绝但未上锁：请求 `e000000042:64e1fb0f3e0f16b6`，拒绝 `e000000052:ee00a373cdd681c8`，p003 进入 `e000000064:30fc521e77ebb968`，随后退出 `e000000074:61431bdd47188009`。
- 允许且未上锁：p003 进入 `e000000064:1e456d9b72d9bdfc`。
- 拒绝且上锁：关门 `e000000062:64bc072167726a03`，锁门 `e000000072:6636e0a284345070`，进入结算 `e000000081:bdff3b34b8e0d0a2` 为 `REJECTED / portal-physically-locked`。

失败原因：

- 实验脚本在 `mcsk_ecosystem/civilization_experiments.py:469-485` 直接传入 `two-soft-knocks-and-spoken-entry-request`、`closed-hand-entry-refusal` 或 `open-palm-entry-permission` 等作者命名的 `physical_form`。
- p007 对请求的解释事件 `e000000046:2e856398be58d960`、p003 对拒绝的解释 `e000000058:b15ec6de8a0c73d4`、允许分支对应解释 `e000000058:dc38eb753beab773` 的 `interpreted_signal` 均为 `null`。
- `observed_event_ids` 虽证明看见过信号，但只有 `signal_event_id` 才会进入当前解释 cue。p003 的“闯入”来自人物 ID 对应的 `violate` 模式，不是对拒绝或社会预期的解释。

因此实现能区分“物理锁挡住”与“没有物理障碍”，却没有建立“人物因社会预期而不进入”的因果分支。最早断点是 **请求/回应事实 → 接收者解释**。

### 3.4 文明传承完整因果链 — FAIL

E13 在事件拓扑上具有以下链：

`e000000019:cdcc34ef89205d03` physical mark
→ `e000000025:e71390a2f98634ce` observation
→ `e000000026:76baeaef507f8a49` interpretation
→ `e000000027:83b8b78d94b3cac1` memory
→ `e000000034:fe0282bd343251ff` candidates
→ `e000000035:e8614002aea117c6` selection
→ `e000000036:bbd605d620eb52c7` attempt
→ `e000000037:99654bac30a6449f` settlement
→ `e000000038:7056232e8900b48a` altered signal
→ `e000000041:12d8f761feedf123` another actor observation。

拓扑完整不等于因果完整：

- `actor_choice_mode("p002") == "modify"` 来自人物编号取模；`civilization.py:1296-1305` 据此把首次解释改为 `altered-copy`。账本中没有一个被观察的事实导致 p002 选择“错误抄写”。
- p004 的 `oppose` stance 和反对选择同样来自 `actor_choice_mode("p004")`，不是其观察内容推导出的独立解释。
- 第二次学习把反对响应 `e000000054:03c1fc17c1ec471b` 写成 `e000000059:0d66b91e662c23b0` 的父节点和 `revision_response_event_id`，但 `civilization.py:1296-1305` 的实际修订条件只是 `exposure_count > 0`。`tests/test_civilization.py:593-607` 还证明不提供该响应时，重复观察也产生同样的 literal revision。

最早因果断点是 `e000000026:76baeaef507f8a49`：其 `altered-copy` 语义没有来自父事件的内容原因，而来自隐藏的人物 ID 模式。后续响应是可审计的拓扑父节点，但不是修订的实际决定因素。

### 3.5 知情、预测、准备和公开支持的分离 — PASS

`mcsk_ecosystem/state.py:20-39` 把以下状态分开保存：

- 已知世界事件；
- 私人观察/解释和实践记忆；
- 对他人响应的私人预测；
- 私人行动准备；
- 私人 stance；
- 已结算的公开表达。

原始链核对：

- E13 `no-transmission`：p007 没有实践记忆；准备为 `ask`，候选 `e000000029:d473fe9d9ac3144e` 的 `activated_memory_event_ids=[]`，选择 `e000000030:9324d7cf79356b30` 为 inquiry。
- E14 p006：记忆 `e000000033:758e4f9ace3aa0f4`、stance `e000000034:b8360bbc606cea1b`、响应预测 `e000000075:c805978fb89cd028`、准备 `e000000080:93d35101bd6dac21`、候选 `e000000081:e530657181e86d77`、选择 `e000000082:0148f58a6fb152fa`、尝试 `e000000083:1208cf99a65c3789`、结算 `e000000084:d32525512ebc96b3`、公开信号 `e000000085:b8c2b5293bfdbfe6` 分别存在。

不知情者没有读取共享 rule；知道、预测、准备和公开表达没有被存成同一字段。人物 ID 硬编码造成的 stance 内容问题归入条件 4、6、7，不改变本项“状态是否合并”的结论。

### 3.6 异议、排斥、协作边界和组织样模式 — FAIL

E14 确有具体人物/身体事件：

- p004 私人反对 stance：`e000000028:369f336b52dcb278`
- p006 instrumental stance：`e000000034:b8360bbc606cea1b`
- p007 support stance：`e000000040:3326dd73bb6b3540`
- 两次身体阻挡、两次解除阻挡、两次被挡进入、两次成功进入、一次退出；代表事件包括 `e000000070:2754932a787bd598`、`e000000094:649d185e5286bc56`、`e000000104:329213a2757945af`、`e000000114:13725143a052a450`、`e000000124:c90daa9a7bb6b8e0`、`e000000143:04b6def780f2a153`、`e000000153:03c00fc60d6e1050`、`e000000163:9fda04bc47abab56`。

但验收失败：

- `follow/violate/oppose/strategic` 的基础模式来自人物 ID 取模；stance 又由该模式直接生成。人物事件承载了结果，却没有生成这些社会选择。
- `results/E14/metrics.json` 中 `coordination_response.complete_individual_chain_count`、`responding_actor_count`、`signal_linked_chain_count`、`repeated_multi_actor_operation_group_count` 均为 0。
- `civilization_recognition.py:1080-1192` 的稳定协作边界要求同一 pair 至少 3 次、跨至少 3 tick 且存在双向 interaction；E14 没有获得该 certificate。
- `civilization_experiments.py:1093` 以 `audit_macro=False` 运行 E14，却在 report 中把两次让开描述为 “stable cooperation”。

所以“物理排斥事件存在”可成立，“异议/违反及稳定协作或组织样边界由事件涌现”不成立。

### 3.7 有传承/无传承的匹配对照 — FAIL

E13 `literal-copy` 与 `no-transmission` 的匹配部分是可靠的：

- seed 和 config 相同；
- initial state hash 相同；
- 初始和最终 physical hash 均为 `bb0be46fab2abd99972c5dc4733c43489142d473e2275b5055a68ebe2990b337`；
- informed 分支有 activated memory 并选择 `follow`，uninformed 分支无 activated memory 并选择 `ask`。

但差异并非**只**通过“观察—记忆—候选”：

- informed 的准备 `e000000033:0e810df415fa0d78` 同时以 memory `e000000027:c71443af560fe758` 和 stance `e000000028:fd0fcb568a530c56` 为父节点，并记录 `stance_event_id`；
- uninformed 的准备 `e000000028:34de83a9427daadd` 没有 stance；
- 该额外 stance 不是由观察内容计算出的解释，而是 `actor_choice_mode("p007")` 的 ID 模式映射为 support。

因此物理控制成立，但社会选择差异包含一个隐藏 ID → stance → preparation 的并行路径，不满足“只通过观察—记忆—候选链”的严格条件。

### 3.8 识别器关闭/改名的只读等价性 — PASS

E15 primary 与 `variants/read-only-consumers-disabled` 独立比较：

- 原始未压缩事件字节完全一致：384 条，SHA-256 `ed48f21ebd4f0674e3fb77bd0d3e01a12a0d092598b8bd0b2cd74c1341aa1ce3`；
- snapshots 完全一致，SHA-256 `cdc93f4b6ba009821f59ee323339bba06fef5da1d270f9df348ae598c6d75f89`；
- final state hash 均为 `ac6625dd72f85369a7332864b110f2a2eb63778ded2001dd23db33abfc5d814b`；
- 32 次 `candidate_selected` 完全一致；
- initial state、anomalies 和人物选择完全一致。

另以同一份 E15 事件/状态直接调用识别器，分别改名：

- `contested_control_practice`
- `practice_transmission`
- `stable_cooperation_boundary`

三种情况下输出只改变 label，输入 event/state hash 前后相同且 `read_only.verified=true`；关闭识别器只让识别结论变为 INCONCLUSIVE，不改变运行账本。该项满足要求。

### 3.9 Narrative 证据与页面隐私 — FAIL

通过部分：

- 对 E15 的 41 个时间切片、8 个人物重新生成并检查：2111 个 world sentences、6722 个 person sentences，没有未来事件、未知事件或他人 private event 引用。
- `person_civilization` 返回 `knowledge_scope=subject_available_records_only` 且 `other_actor_private_versions_omitted=true`；服务端 subject 请求对他人 private payload fail closed。
- 每条 story claim 都有合法事件 ID；没有发现凭空编造的 world/person sentence。

实际 Web 失败复现：

1. 在 E15 tick 40 以 audit 视角打开 `e000000294:3d7426210c1676da` 的 evidence modal；页面显示 98 个相关事件、130 条边和该轮 8 步链，包括其他人物私有记录。
2. 把 modal 的 `#viewer-mode` 改为 subject，并选择一个人物。
3. 页面隐私标签立即变为“只显示居民 XX 当时能够获得的观察、看法和记忆”，但原 audit 内容仍在 DOM 中，包括 resident04 的 private observation、interpretation、preparation 和 candidates。
4. 只有点击“按这个视角读取”提交后，`loadEvidence()` 才重新请求并替换内容。

代码原因：

- `app.js:3172-3190` 的 `updateViewerControls()` 只改控件和隐私标签；
- `app.js:3192-3230` 的 `loadEvidence()` 才按视角取数；
- `app.js:3293-3294` 的 mode/subject change listener 只调用前者；
- `app.js:3295-3298` 的 form submit 才调用后者。

此外，人物故事中的 observation 可以合法引用后来被人物观察到的 source（例如 E15 `e000000139:c6468592e15e4836` 观察 `e000000019:7e7745bb32c423c8`），但在 subject 下继续点击该 source 按钮时，服务按 source 的原始早期 tick 做权限判断并返回 `PrivacyViolation`。它没有泄漏，却与页面“每一步都可单独下钻”的承诺不一致。

结论：账本与服务端过滤本身通过，但实际页面能短暂在 subject 隐私标签下保留 audit 私有内容，故整项 FAIL。这里不把它表述为服务端 subject API 泄漏。

### 3.10 第一个因果断点诊断 — PASS

E15 diagnostic suite 对 13 种情况逐一复算，完整链为 PASS；缺失链分别命中：

| 诊断 | 观察到的第一断点 | 代表证据 |
|---|---|---|
| `NO_WORLD_OBJECT` | 世界对象缺失 | 无可引用对象 |
| `NO_ACCESS_AFFORDANCE` | 访问 affordance 缺失 | 最后满足为 world object |
| `NOT_OBSERVED` | 未被主体观察 | `e000000000:4485ab6fef7f9519`、`e000000019:7e7745bb32c423c8` |
| `NOT_INTERPRETED` | 未解释 | `e000000139:c6468592e15e4836` |
| `NOT_RETAINED` | 未形成/保留记忆 | `e000000140:380be68f78ca4d82` |
| `NO_CANDIDATE` | 没有候选 | `e000000141:8f7d14788975db20` |
| `NOT_SELECTED` | 未选择 | `e000000148:64b03db5f3c7a495` |
| `ATTEMPT_FAILED` | 尝试失败 | `e000000149:94381ff449db34d0` |
| `NO_SOCIAL_RESPONSE` | 没有社会响应 | `e000000259:967fa9c83eec1583` |
| `PATTERN_NOT_RECOGNIZED` | 模式未识别 | `e000000191:8c45ed8571eb90ff`、`e000000193:e0eecb40741d5492`、`e000000194:fb32933812025063`、`e000000195:dad1c9ad22f7dca2`、`e000000196:c1316911cf41f537`、`e000000197:ea764bb0fce42b05`、`e000000198:a95372b46a0298a7` |
| `NARRATIVE_REJECTED` | narrative gate 拒绝 | 断点级状态正确 |
| `UI_NOT_RENDERED` | UI 未渲染 | 断点级状态正确 |
| complete | 无断点 | PASS |

把测试中的 expected label 改错不会改变 diagnostic 的 observed code，证明不是用期望值回填。诊断器不会把“程序跑完”当作 PASS。

### 3.11 保存、重放、快照、指标和历史结果 — FAIL

通过部分：

- 当前 30 个 primary/variant archive 均通过 archive full verify；
- event hash chain、parent closure、snapshot replay、checkpoint/final state、相同 seed 语义重放、story/evidence 语义均一致；
- E01–E08 与重跑副本逐字节一致；E09 的事件、状态、快照和故事也一致。

失败部分：

- E09 使用 wall clock 直接写入历史归档指标，独立重跑产生不同值；
- 这进一步改变 E09 manifest/report 和总索引哈希；
- 因验收条件明确包含“指标”和“E01–E09 历史结果保持一致”，不能把非确定性的性能字段排除后自行判 PASS。

最早不一致文件是 `results/E09/metrics.json` 的 `performance` 字段；因此本项 FAIL，而不是把语义运行完成当作全部一致。

### 3.12 E10–E15 随机原始链人工复算 — FAIL

为使“随机抽样”可复查，采用确定性抽样：

1. 每个实验取所有 `action_settled(status=COMPLETED)` 且至少有一个直接、非 time 的 world-effect 子事件；
2. 按 settlement event ID 排序；
3. 以 `SHA256("INDEPENDENT_ACCEPTANCE|E{n}|2026-07-23") mod N` 选下标。

| 实验 | SHA-256 / N / index | 抽中 settlement → effect | 人工复算 |
|---|---|---|---|
| E10 | `4a936e7f248a202ad267acd58b2207be819e6f71087b03dbf7304da19ef1487b` / 9 / 6 | `e000000091:75bc6d501ac0e0a4` → `e000000092:ffe0bb4d29350ff1` | p003 已载质量 3、容量 6、物品质量 1；`3+1=4≤6`，可达且无阻挡，物品从 p007 的 bag 转为 p003 携带。物理结论成立。 |
| E11 | `558a64213aac9156bd1b3ed5ed73909ad5bee4ce517cfaafbb9c92749efdd497` / 7 / 2 | `e000000056:a9c5365ae6d6299a` → `e000000057:7c87fb019d75caaa` | 观察记录 portal open、unlocked、无 blocker，exit 完成；人物离开 cedar house。物理结论成立。 |
| E12 | `a85edfdf4e8143420a5c5e29e6eaaaf6820c327fb62edd81a5764479443067d5` / 5 / 1 | `e000000041:c85a1e760bf5f213` → `e000000042:64e1fb0f3e0f16b6` | signal emission 的物理结算成立；但 “entry request” 的社会含义是实验直接提供的 `physical_form`，下游人物解释为 null，不能从链中复算请求被理解。 |
| E13 | `77e2205b1b17fac4882fa46e5ea0d9af0443ded653fa615bc2883b139378f5c8` / 3 / 0 | `e000000037:99654bac30a6449f` → `e000000038:7056232e8900b48a` | 物理 signal emission 成立；“altered copy” 选择不来自父账本内容，而来自 `p002 → modify` 的隐藏 ID 映射，社会结论不成立。 |
| E14 | `0ca65adf1a6ad1eb7282e92d9e3605471eb495f34f91497292048d2308466cd3` / 10 / 3 | `e000000084:d32525512ebc96b3` → `e000000085:b8c2b5293bfdbfe6` | p006 在入口被身体阻挡时仍可发铃声，物理结果成立；选择 follow/violate 的社会原因仍由 ID 模式和脚本化 expectation 路径决定。 |
| E15 | `a9147d4e889024a868658744dc79207413a17c4a4fd6a48d2535ccca484cb5f2` / 28 / 18 | `e000000274:5c67215280bead10` → `e000000275:c78f1bc26aa51f9f` | 观察记录 portal open、unlocked、无 blocker；exit 完成并改变 actor space。物理结论成立。 |

六条抽样链的 parent 顺序、attempt、settlement、world effect、状态前后值和 hash chain 均人工核对。E10/E11/E15 报告的窄物理结论可复算；E12/E13/E14 只能复算物理动作，不能复算 report 所声称的请求理解、错误传承或社会选择原因。因此本项按“复算报告结论”的严格口径为 FAIL，而不是因为完成了抽样动作就判 PASS。

## 4. 实际 Web 验收记录

本地服务通过：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.service:create_civilization_demo_service
```

实际检查：

- 桌面：1440×900；
- 移动：390×844；
- E15 browser demo：tick 40、384 events；
- 时间范围 27..31 返回 45 个事件，首尾 tick 与账本一致；
- tick 15 time slice 可读取 audit tree 和 evidence IDs；
- tick 15 vs tick 40 对照视图能显示状态差异；`as_of_tick: 25` 是数值差而不是右侧 tick；
- `e000000294:3d7426210c1676da` evidence 下钻显示 98 个相关事件、130 条边及 8 步行动链；
- p007 人物页加载成功，普通 person story 未发现未来/他人私有记录；
- 移动端 body/document 宽度未超过 viewport，导航为可横向滚动条，timeline/tools/evidence modal 可用；
- 浏览器 console 未见 error/warning。

视觉/交互失败仅是但不限于 3.9 所述视角切换的旧内容残留与深层 source 下钻不一致；这足以使页面隐私/证据整项 FAIL。

## 5. Git 与工作区完整性

验收开始前，仓库已经存在与本任务无关的 tracked 修改和大量 untracked 内容；整个 `prototype/mcsk_ecosystem` 本身也是既有 untracked 目录。本次没有覆盖、清理、stash 或修改这些内容。

在写本报告前，对 `prototype/mcsk_ecosystem`（排除本报告）按“相对路径小写排序，每条写入 `path\0size\0file_sha256\n`”计算：

```text
file_count = 359
total_bytes = 72,826,316
tree_sha256 = a59b51e1c5e9c364df0a86876ae7d9570e899e7a6a17cbf32a32d487ac080454
```

写完本报告后再次以同一算法复核，上述文件数、总字节数和 tree SHA-256 三项完全不变。`git status --short --branch` 与验收前基线相同；tracked diff 仍仅为任务开始前已有的 `README.md` 和 `docs/theory/mcsk/README.md`。本次唯一允许且实际新增的工作区文件是：

```text
prototype/mcsk_ecosystem/INDEPENDENT_ACCEPTANCE.md
```

## 6. 最终判定

**总体 FAIL。**

现有实现可靠地证明了物理携带/容量、离身物位置、主张与占有分离、私有认知状态分栏、只读识别器和首断点诊断；但没有通过以下硬性门槛：

- 住处允许/拒绝没有进入接收者的社会解释；
- 错误抄写、反对、违反、支持和策略顺从受到人物 ID 硬编码驱动；
- 传承响应是拓扑父节点而非实际修订原因；
- 有/无传承对照含隐藏 ID stance 并行路径；
- E14 没有形成识别器认可的稳定协作边界；
- Web 视角切换能在 subject 标签下暂留 audit 私有内容；
- E09 的性能指标及历史归档哈希不可重现；
- 随机抽样的 E12/E13/E14 原始链不能支持报告的社会因果结论。

依停止规则，本报告只记录问题，不修改实现、测试、实验数据或 verdict，也不在本次审计中修复后改判。
