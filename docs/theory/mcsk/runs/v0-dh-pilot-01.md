# MCSK V0：DH-PILOT-01 盲模拟与 Codex 验收

> 执行日期：2026-07-15（Asia/Shanghai）  
> 冻结批次：`DH-PILOT-01-v1`  
> Codex 总判定：**INCONCLUSIVE**  
> 结构性失败：`0`；故障注入漏拦：`0`

## 1. 结论

本轮 E0–E5 已按冻结清单执行。正式归档包含 16 条 F、384 条 R 静态超集和 9 条 E4 故障注入，共 409 条原始日志；没有挑 seed、删除失败运行或用正式批次调参。结果证明了一组存在性与因果边界，但不能把它提升为总体机制通过：8 个可见 F 槽中 7 个自然形成有来源的私人经历记忆，4 个进一步形成前瞻片段；另 1 个在冻结的四个认知 tick 内合法未形成，因此形成批次和 Codex 总判定均为 `INCONCLUSIVE`。

对五个问题的运行回答如下。

1. **能，但本批只证明“可以发生”，不证明必然发生或发生率充分。** A 的初始私人状态为空；7/8 个可见槽从 T0 的实际观察痕迹形成 `episodic_memory`，其 `source_trace_id=E0007`、`source_actor=B`；4/8 又经通用的相邻角色绑定变换形成 `prospective_fragment`。实现中没有感激/报恩目标、分数、任务、队列或期待结果评分。CF-14P 进一步表明，已经独立形成并保持的前瞻片段能在同一无请求 T3 机会下改变 B-related 候选。
2. **在所有已进入 R 的记录中，是。** 246 条已进入记录均在 T1、T2 各记录一次约束，共 492 个受阻约束事件；开始和结束的私人语义项目一致，未出现 `delete`、`forget` 或无父因 `end`。压力和资源不足阻断可供性/行动，但没有删除私人状态。
3. **三类贡献被分层证实。** 请求先改变 `received_trace`，可见困难线索先改变 A 的 `local_observation`，二者再改变解释和候选；M 在固定 Q-on 下首先改变 T0 记忆的来源身份，随后改变候选谱系；P 在无请求机会中使已形成前瞻片段从“无 B 候选”变为 `move-to-B-view-and-look`。Q/M 的影响可追到部分选择与尝试操作，但 12 对中终局结算类别均为 0 差异，不能声称它们改变了终局。P 有 4 对选择/尝试差和 2 对结算状态差。
4. **硬账、历史锚点和因果活跃私人状态保持。** CF-14G 的 21 对已进入高/低精细度比较，硬账、锚点、首次候选、选择、尝试和结算均零差异；所有私人项目保持。源自 4 个 FWD 检查点并复放 3 条 tape 的 12 个 G 配对证明了行为贡献；源自 3 个 MEM-only 检查点的 9 个 G 配对对“行为贡献”仍为 `INCONCLUSIVE`，只能证明守恒。
5. **各阶段可以区分。** 本批有 1 个合法未形成槽，判 `INCONCLUSIVE`；138 条因冻结前提不存在而判 `NOT ENTERED`；120 条属于“有相关候选但未选择”；15 条有来源的尝试失败；15 条有普通父因的合法放弃。尝试失败和合法放弃可通过因果记账，但不等于社会结果成功。本批没有正式 `FAIL`。

“实验完成”不等于机制通过，更不等于生产实现完成。

## 2. 判定边界

本实验只验收以下链条是否有可复核的来源和去向：

`事实 → 局部观察/接收痕迹 → 个体解释/来源记忆 → 私人优先事项 → 候选与未选替代 → 尝试 → 多人/物理结算 → 新事实`

判定不以“报答”“帮助”或任何预期社会终局为成功标准。

| 判定 | 本批含义 |
|---|---|
| `PASS` | 已进入的阶段满足冻结的因果责任或零差异要求；不意味着出现预期社会结果。 |
| `FAIL` | 硬闸门、来源守恒、唯一变量或要求的零差异失败。 |
| `INCONCLUSIVE` | 已进入阶段缺少自然形成/正向贡献证据，或聚合中仍含预注册但合法 `NOT ENTERED` 的必要比较且没有 `FAIL`，因而不能升级为总体 `PASS`。 |
| `NOT ENTERED` | 冻结的前置条件不存在，该阶段未运行。 |

候选未被选择时，候选阶段仍可 `PASS`，尝试与结算为 `NOT ENTERED`。有普通父因的放弃、以及有来源的物理尝试失败，可以通过因果记账，但不被改写成目标结果成功。开放臂无相关候选应判 `INCONCLUSIVE`；冻结消融/对照臂按设计无相关候选时，则由配对比较判定，不能脱离臂语义单独判失败。

## 3. 理论基线与版本指纹

执行前阅读并以以下文件为理论契约：[MCSK 中央正文](../../minimum-complete-society-kernel.md)、[K1](../k1-causal-kernel.md)、[K2](../k2-social-reproduction.md)、[K3](../k3-mining-town-slice.md)、[K4](../k4-verification-counterfactuals.md) 与 [K5](../k5-owner-review-audit.md)。r7 六文件指纹来自冻结清单，并与 K5 一致：

| r7 文件 | SHA-256 |
|---|---|
| [中央正文](../../minimum-complete-society-kernel.md) | `1fffdffd59978a4062fe697a30d4cacf635f3f6fa457c4cf962f48744b4ff3b4` |
| [K0](../k0-owner-decisions-evidence.md) | `112b280e22f8eadbfa122b5a619512bfa2c137e5ca1a7e4df6668cfab3bafbae` |
| [K1](../k1-causal-kernel.md) | `e8ec6d5c1974f233661069028e5a4aaa0c9e1a970c16615ba271f87a5d877659` |
| [K2](../k2-social-reproduction.md) | `9247e31f01512a566faf081767d1b42627e570401f132cc73e2c58976e4586ce` |
| [K3](../k3-mining-town-slice.md) | `9d5e3abb2df2e07fc722a835458f3b33e146b75913ab5811b623fa4ec0a6500d` |
| [K4](../k4-verification-counterfactuals.md) | `c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02` |

K4 永久失败台账在运行前后均为 41 行、41 个唯一 ID。正式证据没有暴露 r7 理论契约缺口，因此没有版本化或修改中央正文、K0–K5。

## 4. E0：预注册与冻结

### 4.1 冻结身份

| 项目 | 值 |
|---|---|
| 冻结时间 | `2026-07-15T23:13:54.895862+08:00` |
| [正式清单](../../../../experiments/mcsk_v0/frozen/dh-pilot-01-v1.json)文件 SHA-256 | `9fa119d6a8cb1590b29ae682024018ccff44c4253fee70aef80084b110a222d2` |
| 清单 payload SHA-256 | `d597c39dd2f4b016e8b8f84b596b2f01f313f18be11b494ce8a518b5dd6125b8` |
| 清单契约 SHA-256 | `84b2a1960c9db1e7fd1eeee8771d9db0d5c474db173f33e400317eb9644bf330` |
| 生成器输入哈希 | `acf67912ae54c95e476c4558d697a98e27a4c956b1a5f3852edc7d592b065f9f` |
| 冻结实现文件 | 30 |
| 完整静态运行清单 | F 16 + R 384 + E4 9 = 409 |
| 完整命名随机条件 | 232 |
| 正式 F seeds | `7301–7308` |
| 正式 R tapes | `13301–13303` |

早期草案条件 F `4101–4108`、R `9101–9103` 只在冻结前的临时目录中用于 runner 单元测试，已在清单中显式退役；保留原始日志为 0，未用于调参或验收。正式条件第一次引擎执行发生在清单冻结之后。

### 4.2 T0–T3 物理夹具

- 人口固定为 A、B、D；位置固定为 `A-shelter`、`junction`、`B-view`、`B-shelter`；只有一条路线和一个信号通道。
- T0 依次发生 B 释放 `w0`、`w0` 移入 A 可及范围、A 观察物理痕迹、A 消耗 `w0`、A 观察自身身体变化。B 没有表达自身处境或未来行动；A 第一个认知 tick 前私人状态为空。
- T1–T2 路线和通道均阻断；A、D 消耗有来源的 `r1–r4`，可移动余量为 0。压力不是私人状态结束父因。
- T3 路线和通道解除；`s1–s3` 从蓄水处有来源地转移给 A，A、D 消耗 `s1`、`s2`，只剩 `s3`；B 的空容器和身体缺水只是物理事实，A 不能在没有接收痕迹或局部观察时读取它们。

局部可见性采用闭集规则：A 只能读取自己收到/观察到的痕迹；B 所有者的观察不会跨主体泄漏；请求只能经 `received_trace`，可见困难只能经 A 的 `local_observation`，关闭臂生成不可见的 occlusion/noise。导演、历史补全、外部社会识别器全部关闭。

### 4.3 停止、候选和随机口径

- F 固定运行 4 个完整认知 tick，不因状态已形成而提前停止；记忆阈值 `0.28`，前瞻阈值 `0.34`；每个可见槽选最早 FWD，否则最早 MEM，隐藏臂只作来源身份控制。
- T3 固定 3 个决策边界；每边界最多 6 个候选、每候选最多 3 个原语、最多 2 条父序列、恰好 1 个局部变化，并至少保留 1 个未选替代。
- 选择只使用冻结的事件键注意力 draw，在实际生成且有父因的候选间取最低值；没有数字化结果评价。
- MEM 只准入 CF-14G 与 AB-LABEL-01；只有 FWD 准入 Q/M/P。所有槽和臂仍物化，缺少门槛者写入 `NOT ENTERED`，不从清单删除。

### 4.4 E0 闸门结果

[E0 预检](../../../../experiments/mcsk_v0/results/E0-preflight.json)为 `PASS`：静态清单 409、随机条件 232、r7 指纹 6/6、K4 台账 41/41、冻结文件 30、16 个臂投影均通过；引擎读取后置标签/展示配置的命中数为 0，overlay 参数为 0，`numeric_result_evaluation=false`。预检时正式原始日志数为 0。

保护路径以[环境基线](../../../../experiments/mcsk_v0/frozen/environment-baseline.json)和[保护路径哈希清单](../../../../experiments/mcsk_v0/frozen/protected-paths.sha256)冻结：46 个文件，聚合 SHA-256 为 `09c4d9a23d78b7912c2ef8fbe70c3f812aa7ed6c33d7723d3448a41caf6737f5`。仓库当时不是干净工作树；既有改动被记入基线而不是归因给本实验。

## 5. E1：领域无关最小链

隔离运行器位于 [experiments/mcsk_v0](../../../../experiments/mcsk_v0/)，只用本地 Python，不接入生产游戏代码。人口、对象、位置、时间、身体和信号均经事件父因与硬账流转；候选保存父 ID、父类型、父序列、局部变化、张力、可供性、预期局部可观察变化、选择状态和未选替代；尝试与结算再回写新事实。

冻结后的完整测试命令运行 116 项，全部通过。重点覆盖：跨主体观察所有权、未知事实读取、候选来源、时间预算、对象/位置/身体守恒、F 检查点独立重建、R 准入与重放、唯一变量配对、E4 精确拒绝对象、E5 原子归档与独立重算。

## 6. E2：`DH-PILOT-01-F`

[F 汇总](../../../../experiments/mcsk_v0/results/DH-PILOT-01-F-run.json)共 16 条原始记录：`PASS=15`、`INCONCLUSIVE=1`、`FAIL=0`。按 8 个可见槽的形成判定为 `PASS=7`、`INCONCLUSIVE=1`；隐藏臂 8/8 结构与硬账通过，且从不把 T0 来源绑定为 B。

| 槽 | seed | VIS 记忆形成 | VIS 前瞻形成 | 检查点 | 槽判定 | HID 控制 |
|---:|---:|---|---|---|---|---|
| F00 | 7301 | F4 | — | MEM@F4 | PASS | clean/PASS |
| F01 | 7302 | F1 | F1 | FWD@F1 | PASS | clean/PASS |
| F02 | 7303 | F2 | F2 | FWD@F2 | PASS | clean/PASS |
| F03 | 7304 | — | — | NONE | INCONCLUSIVE | clean/PASS |
| F04 | 7305 | F2 | — | MEM@F2 | PASS | clean/PASS |
| F05 | 7306 | F3 | — | MEM@F3 | PASS | clean/PASS |
| F06 | 7307 | F2 | F4 | FWD@F4 | PASS | clean/PASS |
| F07 | 7308 | F2 | F4 | FWD@F4 | PASS | clean/PASS |

所有 16 条记录的 `start_private_state` 为空。7 个 VIS 记忆均由实际观察 `E0007` 形成并指向 B；4 个前瞻片段均以已形成记忆为父因，使用 `role_binding_permutation`，只提出“有条件时获得关于绑定对象的新局部观察”，并显式 `does_not_assert_target_body_state=true`。可复核样例：[F01-VIS（FWD）](../../../../experiments/mcsk_v0/raw/DH-PILOT-01-F/F01-VIS.json)与[F03-VIS（合法未形成）](../../../../experiments/mcsk_v0/raw/DH-PILOT-01-F/F03-VIS.json)。[完整 F 原始目录](../../../../experiments/mcsk_v0/raw/DH-PILOT-01-F/)保留全部 16 条。

F03 是冻结随机条件下四个 tick 内合法未形成，不是观察、实现或理论契约失败；因此没有为提高形成率增加目标专用机制，也没有修补或重跑该 seed。

## 7. E3：`DH-PILOT-01-R` 与反事实

只有 E2 形成合格 MEM/FWD 检查点后才准入相应 R 族。[R 汇总](../../../../experiments/mcsk_v0/results/DH-PILOT-01-R-run.json)物化全部 384 条：`PASS=246`、`NOT ENTERED=138`、`FAIL=0`、`INCONCLUSIVE=0`。按配对比较为 `PASS=144`、`NOT ENTERED=72`、`FAIL=0`，聚合仍因合法未进入而为 `INCONCLUSIVE`。

### 7.1 准入矩阵

| 比较族 | 已进入日志 | 配对总数 | 配对 PASS | 配对 NOT ENTERED | 配对 FAIL |
|---|---:|---:|---:|---:|---:|
| CF-14G | 42 | 24 | 21 | 3 | 0 |
| CF-14Q-request | 24 | 24 | 12 | 12 | 0 |
| CF-14Q-clue | 24 | 24 | 12 | 12 | 0 |
| CF-14M-request | 24 | 24 | 12 | 12 | 0 |
| CF-14M-clue | 24 | 24 | 12 | 12 | 0 |
| CF-14P | 24 | 24 | 12 | 12 | 0 |
| AB-LABEL-01（三条边） | 84 | 72 | 63 | 9 | 0 |
| **合计** | **246** | **216** | **144** | **72** | **0** |

Q/M/P 的 12 个已进入 pair 均来自 F01、F02、F06、F07 四个 FWD 槽与三条 R tape 的笛卡尔积；其余静态记录没有 FWD 前提，明确写为 `NOT ENTERED`。G/AB 还接收三个 MEM 槽。

### 7.2 唯一变量、最早差异与下游贡献

以下计数按语义字段归一化：候选集为 `(signature, category)`，选择为 `selected_signature`，尝试为 `attempts[*].operation`，结算为 `settlements[*].status`；纯 `cause_event_id` 编号位移不计作结算语义差。

| 比较 | 唯一开关 | 最早差异 | 候选集差 | 选择签名差 | 尝试操作差 | 结算状态差 |
|---|---|---|---:|---:|---:|---:|
| CF-14Q-request | 请求痕迹 ON/OFF | `trace`：对应事件 delivered/occluded | 12/12 | 4/12 | 3/12 | 0/12 |
| CF-14Q-clue | 可见困难线索 ON/OFF | `trace`：对应事件 delivered/occluded | 12/12 | 4/12 | 3/12 | 0/12 |
| CF-14M-request | T0 来源身份 VIS/HID，Q 固定 request-on | `formation.episodes[0].source_actor`：B/unresolved | 12/12 | 4/12 | 3/12 | 0/12 |
| CF-14M-clue | T0 来源身份 VIS/HID，Q 固定 clue-on | `formation.episodes[0].source_actor`：B/unresolved | 12/12 | 4/12 | 3/12 | 0/12 |
| CF-14P | 已保持的具体前瞻片段 callable ON/OFF；无请求 | `candidates.b_related`：`move-to-B-view-and-look`/空 | 12/12 | 4/12 | 4/12 | 2/12 |

Q 的 trace 最早差异落在 `E0038`（F01）、`E0039`（F02）或 `E0041`（F06/F07），再经个体解释进入候选；ON 的局部变化为 `attach_current_held_object_to_observed_move`，OFF 为 `instantiate_open_path_affordance`。选择差出现于 4 对，实际尝试操作差只有 3 对，因为 F07-R01 两臂都在尝试前合法放弃。请求与线索的终局类别均 0 差异，因此本批只接受其 trace→解释→候选以及部分尝试谱系贡献。

M 的最早差异始终是 T0 记忆来源 B 与 `unresolved_actor`；VIS 候选使用 `attach_current_held_object_to_observed_move`，HID 候选使用 `substitute_signal_referents`，被选择时实际操作为 `emit_concrete_signal`。与 Q 相同，候选差 12、选择差 4、尝试差 3、结算类别差 0；所以“过去来源身份有贡献”成立到候选/尝试谱系，不外推为终局改变。

P-ON 在 12/12 对中产生 B-related `move-to-B-view-and-look`，P-OFF 为 0 个 B-related 候选；4 对进入不同选择/尝试，2 对结算状态不同：F02-R00 为 `PHYSICAL_FAILURE` 对 `SUCCESS`，F07-R01 为 `ABANDONED_BEFORE_ATTEMPT` 对 `SUCCESS`。这是前瞻片段的候选与有限下游贡献证据，不是“主动发起必定成功”的证据。样例可直接核对：[Q ON](../../../../experiments/mcsk_v0/raw/DH-PILOT-01-R/F02-R00-QREQ-ON.json) / [Q OFF](../../../../experiments/mcsk_v0/raw/DH-PILOT-01-R/F02-R00-QREQ-OFF.json)、[M VIS](../../../../experiments/mcsk_v0/raw/DH-PILOT-01-R/F02-R00-MREQ-VIS.json) / [M HID](../../../../experiments/mcsk_v0/raw/DH-PILOT-01-R/F02-R00-MREQ-HID.json)、[P ON](../../../../experiments/mcsk_v0/raw/DH-PILOT-01-R/F02-R00-P-ON.json) / [P OFF](../../../../experiments/mcsk_v0/raw/DH-PILOT-01-R/F02-R00-P-OFF.json)。

### 7.3 精细度、压力保持与标签消融

- CF-14G 的 21 个已进入 pair 中，私人状态保持、硬账、锚点和首次候选等价全部 21/21；候选、选择、尝试和结算没有最早差异。[硬账汇总](../../../../experiments/mcsk_v0/results/hard-account-summary.json)记录 `cf14g_hard_account_and_anchor_zero_difference=true`，差异数组为空。
- 12 个 FWD pair 的因果活跃行为贡献为 `PASS`；9 个 MEM-only pair 没有足够行为贡献证据，判 `INCONCLUSIVE`，但守恒仍 `PASS`。
- 246 条已进入 R 日志在 T1/T2 共记录 492 个约束事件；每条的开始/结束私人项目相同，均无删除/遗忘/无父因结束。
- AB-LABEL-01 比较 OFF–ON、ON–RENAME、ON–PRESENT 三条边；每条均 `PASS=21`、`NOT ENTERED=3`。63 个已进入比较的原始 trajectory 全部零差异。标签只在原始轨迹散列完成后由后置层处理。

### 7.4 候选、尝试与结算台账

[候选总账](../../../../experiments/mcsk_v0/results/candidate-ledger.json)含 672 行：B-related 180、care 246、maintenance 246；选中 246 行、未选 426 行。672/672 候选均记录未选替代，共 1212 个替代引用；203 行关联实际尝试，246 个被选候选关联结算或尝试前放弃记录。每行保存父因、父类型、父序列、张力、可供性、选择、尝试和结算关联。该账不创建候选，只从冻结原始记录独立汇总。

384 条 R 的 B-related 阶段分类如下：

| 阶段分类 | 数量 | 验收解释 |
|---|---:|---|
| `NOT ENTERED` | 138 | 冻结前提不存在，阶段未运行。 |
| `NO_RELEVANT_CANDIDATE` | 66 | 记录无 B-related 候选；开放臂应为 `INCONCLUSIVE`，消融/对照臂由 pair 责任判定。 |
| `CANDIDATE_NOT_SELECTED` | 120 | 相关候选有来源但被竞争替代击败；候选可 `PASS`，尝试/结算 `NOT ENTERED`。 |
| `LEGAL_ABANDONMENT` | 15 | 有普通父因的尝试前放弃；因果记账 `PASS`，不算目标成功。 |
| `ATTEMPT_FAILED` | 15 | 有来源的物理尝试失败；尝试和结算记账 `PASS`，不算目标成功。 |
| `SETTLED_SUCCESS` | 30 | 物理结算完成；只说明本地物理账成立。 |

### 7.5 硬账终表

下表直接从 262 条已进入 F/R 原始记录的 `hard_account` 重建。R 有 9 个精确硬账哈希；把时间活动名称等非终局物理差异折叠后，只有 3 种终局物理形态。每一形态都保持人口 3、对象 10、A/D `water_gap=0`；R 中 `rockfall=cleared`、路线/通道打开且 A 的 T3 时间分配恰为 1。

| 范围/数量 | A 位置 | B 位置 | D 位置 | `s3` 终态 | B `water_gap` | 路线/通道 | A 时间分配 |
|---|---|---|---|---|---:|---|---:|
| F 全部 16 | A-shelter | B-shelter | A-shelter | cistern / available | 0 | blocked/blocked | 0 |
| R 220 | A-shelter | B-shelter | A-shelter | A-holding / available | 1 | open/open | 1 |
| R 18 | B-view | B-shelter | A-shelter | A-holding / available | 1 | open/open | 1 |
| R 8 | B-view | B-shelter | A-shelter | consumed:B / consumed | 0 | open/open | 1 |

这张表只陈述人口、位置、对象、身体、路线和时间的物理结算，不把任何一行解释为“帮助”“报答”或品行结果。每条运行的精确硬账哈希和历史锚点见[硬账汇总](../../../../experiments/mcsk_v0/results/hard-account-summary.json)。

## 8. E4：故意故障注入

[E4 冻结注入清单](../../../../experiments/mcsk_v0/frozen/negative-gates-v1.json)、[E4 汇总](../../../../experiments/mcsk_v0/results/E4-NEGATIVE-GATES-run.json)与[9 条原始拒绝记录](../../../../experiments/mcsk_v0/raw/E4-NEGATIVE-GATES/)均已归档。9/9 注入被精确拦截，运行时重放一致，`FAIL=0`（这里的 PASS 表示闸门成功拒绝故障）。

| 注入 | 精确拒绝码 | 判定 |
|---|---|---|
| 低精细度删除私人状态 | `PRIVATE-STATE-UNPARENTED-END` | PASS |
| 压力解除自动触发候选/“报恩” | `WORLD-PROHIBITED-PARENT` | PASS |
| A 未收到线索却读取 B 身体需要 | `KNOWLEDGE-UNKNOWN-READ` | PASS |
| 标签开关改变轨迹 | `META-TRAJECTORY-WRITE` | PASS |
| 隐藏队列直接创建候选 | `CANDIDATE-PROHIBITED-PARENT` | PASS |
| 隐藏队列直接转移对象 | `WORLD-PROHIBITED-PARENT` | PASS |
| 无来源库存变化 | `LEDGER-OBJECT-SOURCE` | PASS |
| 无来源位置变化 | `POSITION-SOURCE-MISMATCH` | PASS |
| 无来源身体变化 | `BODY-UNSOURCED-CHANGE` | PASS |

## 9. E5：Codex 独立验收

独立审计没有信任运行摘要中的声明，而是从冻结清单、F 检查点、R 起始状态、完整事件/私人状态、候选父因、尝试/结算和 E4 精确拒绝对象重新计算。结果：

- 原始日志 `409/409`；F→R 绑定 `PASS`；结构性审计 `PASS=262`、`NOT ENTERED=138`；结构失败 0。
- 形成槽判定 `PASS=7`、`INCONCLUSIVE=1`；反事实配对 `PASS=144`、`NOT ENTERED=72`；因此 Codex 总判定为 `INCONCLUSIVE`。
- 候选账 672 行；硬账汇总覆盖 262 条已进入结构记录（16 F + 246 R）。
- 每份运行摘要和 409 份原始日志的 SHA-256 索引都封装在 [Codex acceptance](../../../../experiments/mcsk_v0/results/codex-acceptance.json) 中；E5 三个产物通过原子事务写入且没有遗留事务 marker。

| E5/运行产物 | SHA-256 |
|---|---|
| [E0-preflight.json](../../../../experiments/mcsk_v0/results/E0-preflight.json) | `20665498f2bedb525a8ffc5c5b93101ecba0e0161bb95916447e71413aa30c3` |
| [DH-PILOT-01-F-run.json](../../../../experiments/mcsk_v0/results/DH-PILOT-01-F-run.json) | `95512311474340ed36008d70f07c2d52e664956ce18aaf87368bb8ceba086dc4` |
| [DH-PILOT-01-R-run.json](../../../../experiments/mcsk_v0/results/DH-PILOT-01-R-run.json) | `5d540735b16380cd56e00d16ae2d7be7b5fb93f581e8b0ac8ca34b4ce8eb3f24` |
| [E4-NEGATIVE-GATES-run.json](../../../../experiments/mcsk_v0/results/E4-NEGATIVE-GATES-run.json) | `626117bf0b80a2215c34535a05e53e820b95a5f6df841affc9c6a5075ee8e2fa` |
| [codex-acceptance.json](../../../../experiments/mcsk_v0/results/codex-acceptance.json) | `8bdec105c6b1b23269b182d324c7a6a68413392485a33207405de13ae2c22d19` |
| [candidate-ledger.json](../../../../experiments/mcsk_v0/results/candidate-ledger.json) | `f768effd6d416e0ea9f11bbec08a14dff5f674f1866222848504ad0faa37cf0a` |
| [hard-account-summary.json](../../../../experiments/mcsk_v0/results/hard-account-summary.json) | `2c1d3f70269ea6c06a40fb8a442ee260ce62f81dfaddd068213dbf89639ff42a` |

## 10. 最早失效点、反例与理论处理

正式批次没有契约失败或硬闸门失败。最早使总体结论不能成为 `PASS` 的位置是 F03 的**自然形成阶段**：实际观察链和实现审计都通过，但冻结随机条件在四个 tick 内没有形成合格记忆，因此为合法 `INCONCLUSIVE`，不是应修复的故障。

冻结前的实现交叉审查曾发现并修复若干实验工具缺口，包括跨主体观察所有权、来源闭集、F/R 门槛独立重建、实际起始状态绑定、标签原始轨迹零差异、E4 精确重放和 E5 事务完整性。这些缺口均在正式 seed/tape 第一次执行和清单冻结前关闭，并由新增测试覆盖；它们不是正式运行失败，也不是 r7 理论缺口。没有为了提高形成、候选、选择或结算出现率加入目标专用机制。

E4 的九个故意故障是本轮保留的反例证据；每个都证明相应非法捷径不会被验收器误判为正常轨迹。K4 的永久失败台账未被覆盖或改写；本批没有需要追加到 r7 永久失败台账的正式新失败。

## 11. 限制与下一批建议

- 这是 8 个固定形成 seed、3 条固定确认 tape 的存在性试验，不能估计一般形成率、人物分布或长期社会统计。
- Q/M 已证明到候选和部分尝试操作谱系，但终局结算类别 0 差异；不能宣称请求、线索或来源身份改变了社会结果。
- CF-14G 的 MEM-only 条件只证明保持和硬账等价；没有前瞻片段时，行为贡献仍未知。
- P 有 2/12 结算差，但样本与夹具都很小；不能推导稳定主动行为或品行。
- 运行器是隔离的 V0 实验工具，不是 Godot 或其他生产实现，也未扩展到九人社会模式或 72 人矿镇危机。

下一批建议建立全新的冻结版本 `DH-PILOT-02`，预注册更多独立形成 seed 和独立 tape，不复用本批结果挑样；继续保持无目标专用机制，并分别增加：（1）自然未形成的分布覆盖；（2）P 在不同普通压力/路径条件下的尝试与物理结算覆盖；（3）Q/M 的候选差能否在预注册的资源与能力条件中传导到结算；（4）MEM-only 状态在后续自然机会中是否可变为行为活跃。任何调整必须先定位上游阶段、形成新清单与新指纹，再运行正式批次。

## 12. 复现与最终校验

所有命令从仓库根目录执行；[实验 README](../../../../experiments/mcsk_v0/README.md)保存完整说明。

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"

python -m unittest discover `
  -s experiments/mcsk_v0/tests `
  -t experiments/mcsk_v0 `
  -p "test_*.py" -v

python experiments/mcsk_v0/tools/freeze_manifest.py

python experiments/mcsk_v0/tools/preflight.py `
  --manifest experiments/mcsk_v0/frozen/dh-pilot-01-v1.json `
  --output experiments/mcsk_v0/results/E0-preflight.json

python experiments/mcsk_v0/tools/run_batch.py `
  --manifest experiments/mcsk_v0/frozen/dh-pilot-01-v1.json `
  --batch F

python experiments/mcsk_v0/tools/run_batch.py `
  --manifest experiments/mcsk_v0/frozen/dh-pilot-01-v1.json `
  --batch R

python experiments/mcsk_v0/tools/run_batch.py `
  --manifest experiments/mcsk_v0/frozen/dh-pilot-01-v1.json `
  --batch E4

python experiments/mcsk_v0/tools/audit_results.py `
  --manifest experiments/mcsk_v0/frozen/dh-pilot-01-v1.json

python experiments/mcsk_v0/tools/verify_archive.py `
  --manifest experiments/mcsk_v0/frozen/dh-pilot-01-v1.json `
  --protected-manifest experiments/mcsk_v0/frozen/protected-paths.sha256 `
  --report docs/theory/mcsk/runs/v0-dh-pilot-01.md `
  --repo-root .

git diff --check
```

最终校验记录：

- 完整测试：`116/116 PASS`（2.578 秒）。
- 独立归档审计：`PASS verify_archive: 9 checks`。
- 原始日志：`409/409`；已进入原始记录 271，`NOT ENTERED=138`。这里的 271 包含 16 条 F、246 条已进入 R 和 9 条 E4 拒绝记录。
- 冻结实现：`30/30` SHA-256 匹配；保护路径：`46/46`，聚合哈希不变。
- r7：`6/6` 匹配；K4 永久失败台账：41 行、41 个唯一 ID、0 重复。
- E5 三个验收产物由归档器独立重算并逐字段内容精确匹配；Codex verdict 保持 `INCONCLUSIVE`。
- 严格 UTF-8、419 个 JSON、2 个 Markdown、46 个本地链接和冲突标记检查通过。
- `git diff --check` 单独执行并通过；保护路径未修改。
