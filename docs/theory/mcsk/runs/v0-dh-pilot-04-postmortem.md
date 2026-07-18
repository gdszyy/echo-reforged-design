# MCSK V0：DH-PILOT-04 因果复盘与 Pilot05 决策包

> 复盘编号：`DH-PILOT-04-POSTMORTEM-v1`
>
> 证据类别：**POST-HOC / EXPLORATORY**
>
> Pilot04 官方结论：**INCONCLUSIVE（未改变）**
>
> 三选一决策：**THEORY_REQUIRED**
>
> Pilot05：**NO-GO FOR FORMAL RUN / NO PROPOSAL**
>
> production：**NOT IMPLEMENTED**

## 1. 决策摘要

本复盘从 Pilot04 已冻结的 prereg、raw、results、manifest、ledger 与独立 audit 只读重放，不执行 formal runner，也不修改任何既有证据。锁定分析计划规定的三选一规则返回 **THEORY_REQUIRED**，不是 STOP，也不是 REDESIGN。

直接可见的失败位置很清楚：32 个 primary Q strata 中，每层都有 17 个 pair 通过准入，17 个 pair 的 candidate projection 发生变化，但 selection、attempt operation、settlement status 三个 downstream endpoint 全部保持不变，因此 witness 为 0。可是这批数据不能进一步区分以下至少四个同观测解释：目标机制效应缺失、endpoint 对 `parent_kinds` 变化不敏感、witness 串联 downstream 门造成归零、matrix 缺少区分机制与测量的对照。冻结阈值与准入只部分影响覆盖，不能独立解释已进入 pair 的 downstream 碰撞。

因此：

- Pilot04 的正式机制 verdict 始终是 **INCONCLUSIVE**；本复盘不得回写或替换它。
- 所有替代阈值、tick horizon、拆门与 leave-one-gate-out 结果均为 **POST-HOC / EXPLORATORY**，不构成 preregistered evidence。
- 当前没有一个被证据唯一锁定、仅改变一个设计维度、保持原目标机制且可证伪的 Pilot05 方案，故不产出 Pilot05 proposal。
- Pilot05 formal run 与 prereg freeze 均 **NOT AUTHORIZED**；production 始终 **NOT IMPLEMENTED**。

## 2. 证据范围与分析锁

分析前先锁定 [`analysis-plan.json`](../../../../experiments/mcsk_v0_pilot_04_postmortem/analysis-plan.json)，其 exact-byte SHA-256 为：

```text
9ce919759b17cdbedc2de1c3bc0cb4ece36ef99924fa0a08709a47f8abacef26
```

三选一决策规则子树的 canonical SHA-256 为：

```text
e906c0da0ccdf3ade38d5141d607870d2138c7081674d92399e9c67883c14272
```

锁定输入共 10 个文件，input-set SHA-256 为 `c157048288746e1f5b63857099415a749e605dac184de8da131e2e1a274bf932`。其中关键正式证据为：

| 输入 | SHA-256 |
|---|---|
| Pilot04 frozen prereg | `5c69faa1661f584f854e9febaf14ab1f108816623cd491374c86f74e6eb4c881` |
| `raw/formation.jsonl` | `e3cc02e1a278808b7d8bdfe5361bdb94f0ed266bf4f65e855ca110a3ffc9807d` |
| `raw/recall.jsonl` | `2424cb4b1185b1171f3e7ef5752092df760605d7bda041464bbb1947c1b93d2e` |
| `results/runner-results.json` | `e46e50d5428d654800c7e4328f7255e78efabe333c9d1f9fffa130cc1ad477a3` |
| formal `manifest.json` | `731021d4437013a154f58523e273ccd07e7359144c7b1cdcae6dbef332ca5f0c` |
| `execution-ledger.json` | `c1d7e7fd3acf6d652b7cc4b6110634a4e95892b287f2d9fbe5aeb5ba953ac719` |
| formal independent audit | `f7e2df5c36704fac97c49a95ea3dc96ee1acac48926a2347999c308c5ce4e53a` |
| formal `hashes.sha256` | `8fa8d1505153177cc604c7f0a001675d9dc5d23c258a69581d46ac000f124480` |

独立重放恢复 64 条 formation、15,360 条 recall、9,216 条 comparison edge、96 个 Q strata，其中 32 个为 primary strata；重建的官方投影 SHA 与正式结果投影 SHA 同为 `392ce7d556cfeac4bad3a21e06eea355856bf994a60f3b7a17e43beea19f0721`。正式 12 文件 hash inventory 全部命中，formal attempt 仍恰好 1 次。

## 3. 为什么 32 层全部是 17 / 17 / 0

### 3.1 32 层来自同一 admission 集的结构性复用

32 个 primary strata 是两个 Q family（request、clue）× 8 个 tape × 2 个 competition block。每层有 32 个计划 slot pair；formation gate 对所有这些层复用了同一组已准入 slot：

```text
[0, 1, 2, 4, 7, 9, 11, 12, 14, 17, 22, 25, 26, 27, 29, 30, 31]
```

所以每层恰有 17 个 pair 满足 `both_entered`，另外 15 个 slot 没有 gate-conditioned downstream raw。该结构直接给出每层 `entered=17`，而不是 32 次独立估计恰好都得到 17。

### 3.2 已进入的 17 个 pair 全部只改变 candidate 的 `parent_kinds`

在每个 primary stratum 内，17 个 entered pair 全部发生 candidate projection 变化，因此 `candidate_changed=17`。跨全部 9,216 条 comparison edge，共有 1,088 条 candidate-changed pair；这 1,088 条变化全部是 `parent_kinds` 字段变化，且：

- selected candidate id 不变：1,088 / 1,088；
- selection projection 不变：1,088 / 1,088；
- attempt operation 不变：1,088 / 1,088；
- settlement status 不变：1,088 / 1,088；
- attention 对应量不变：1,088 / 1,088；
- endpoint mask 全部为 `000`：1,088 / 1,088。

这说明冻结 endpoint 没有把已观测到的 upstream `parent_kinds` 差异映射为 downstream 差异。它与“endpoint 不敏感”一致，但不能证明目标机制已经存在，也不能证明目标机制不存在。

### 3.3 完整漏斗

| 范围 | planned | both entered | candidate changed | selection changed | attempt changed | status changed | witness |
|---|---:|---:|---:|---:|---:|---:|---:|
| 单个 primary stratum | 32 | 17 | 17 | 0 | 0 | 0 | 0 |
| 32 个 primary strata | 1,024 | 544 | 544 | 0 | 0 | 0 | 0 |
| 全部 9,216 edges | 9,216 | 7,776 | 1,088 | 0 | 0 | 0 | 0 |

因此，`witness=0` 的直接逻辑原因是：所有 candidate-changed pair 都在 `downstream_any` 处首次阻断。这个定位是描述性和逻辑性的，不是机制因果通过的证据。

## 4. 阈值 margin 与完整一维敏感性

本节所有内容均为 **POST-HOC / EXPLORATORY**。分析对六个冻结阈值逐条保存 signed margin，并覆盖 `0.0`、所有观测 binary64 draw、每个 draw 的 `nextafter(+∞)`、冻结点与 `1.0`；每次只改变一个维度。未选择“最佳”或“最有利”阈值。

### 4.1 冻结阈值 margin

| 轴 | 冻结阈值 | 适用决策数 | PASS 数 | 最小绝对 margin |
|---|---:|---:|---:|---:|
| formation encode episode | 0.28 | 256 | 72 | 0.0027562000 |
| formation prospective fragment | 0.34 | 256 | 76 | 0.0012754133 |
| settlement late dependent interrupt | 0.22 | 8,632 | 6,784 | 0.0002133626 |
| settlement signal reply completion | 0.15 | 0 | 0 | 不适用 |
| settlement route attempt completion | 0.28 | 1,924 | 492 | 0.0004790024 |
| settlement object release completion | 0.18 | 1,924 | 348 | 0.0034888483 |

存在靠近冻结阈值的记录，说明阈值可以改变 formation admission 或 settlement 状态总量；但成对 arms 共享的映射仍使 primary status difference 与 witness 保持为 0。

### 4.2 全曲线结果

| 轴 | 完整切点数 | raw-supported | unsupported | 冻结 plateau | raw-supported 非零 witness 点 |
|---|---:|---:|---:|---|---:|
| formation encode episode | 259 | 75 | 184 | `[0.2670102402, 0.2840209244]` | 0 |
| formation prospective fragment | 259 | 87 | 172 | `[0.3342923065, 0.3636360918]` | 0 |
| settlement late dependent interrupt | 515 | 515 | 0 | `[0.2090744607, 0.2202133626]` | 0 |
| settlement signal reply completion | 515 | 515 | 0 | `[0.0, 1.0]`；适用记录为 0 | 0 |
| settlement route attempt completion | 515 | 515 | 0 | `[0.2795209976, 0.2872703411]` | 0 |
| settlement object release completion | 515 | 515 | 0 | `[0.1765111517, 0.2044559900]` | 0 |

两个 formation 轴一旦放宽到准入新 slot，新增 slot 没有冻结 gate-conditioned downstream raw，故 downstream estimate 必须为 `null` 并标记 `UNSUPPORTED_FROM_RAW`。不能用这些 356 个 unsupported cutpoint（184 + 172）主张阈值调整可产生 witness。

四个 tick horizon 也完整报告，没有择点：

| tick horizon | admitted slots | primary entered | primary candidate changed | primary downstream any | primary witness |
|---:|---:|---:|---:|---:|---:|
| 1 | 3 | 96 | 96 | 0 | 0 |
| 2 | 5 | 160 | 160 | 0 | 0 |
| 3 | 10 | 320 | 320 | 0 | 0 |
| 4 | 17 | 544 | 544 | 0 | 0 |

结论边界是：冻结阈值遮蔽 **部分可疑**，因为它确实改变覆盖；但全部 raw-supported 一维点仍是零 witness，放宽后的新 slot 又缺下游 raw。因此不能把阈值锁定为唯一主瓶颈。

## 5. Witness 串联门与 leave-one-gate-out

拆门结果同样全部是 **POST-HOC / EXPLORATORY**：

| 拆门/单门定义 | 全部 edge | primary edge | 解释 |
|---|---:|---:|---|
| 去掉 downstream 要求，仅保留 candidate changed | 1,088 | 544 | upstream 差异存在 |
| 去掉 candidate 要求，仅看 downstream any | 0 | 0 | downstream 三端点均无差异 |
| leave selection out | 0 | 0 | attempt/status 仍均为 0 |
| leave attempt out | 0 | 0 | selection/status 仍均为 0 |
| leave status out | 0 | 0 | selection/attempt 仍均为 0 |
| single selection / attempt / status | 0 / 0 / 0 | 0 / 0 / 0 | 任一冻结 endpoint 单独都无信号 |
| 不要求 admission，raw-supported | 7,776 | 544 | 仅指已有 raw 可观察范围 |
| 不要求 admission，unsupported | 1,440 | 480 | 缺 gate-conditioned downstream raw，不估计 |

在 stratum 规则层，去掉 `witness_gt_zero` 后 64 个非 negative-boundary strata 可存活；其他必要条件不是这 64 层的结构性失败源。故串联 witness 的观测瓶颈可定位到 downstream 门，但三项 endpoint 同时为 0，不能通过只拆掉其中一门得到信号，也不能将拆门计数替代官方 witness。

## 6. 六类解释的量化与可辨识性

| 解释 | 量化证据 | 可辨识性 | 本复盘允许的结论 |
|---|---|---|---|
| 机制效应缺失 | 1,088 个 candidate-changed pair 的 selection、operation、status 全部不变 | **NOT_IDENTIFIABLE** | 与零 downstream 一致；endpoint 与 matrix 解释同样成立，不能证明机制缺失 |
| witness 串联门瓶颈 | 去掉 downstream 后保留 1,088（primary 544）；去掉任一单 endpoint 仍为 0 | **PARTIAL** | 首次阻断点是 `downstream_any`；不能把逻辑拆门写成机制通过 |
| endpoint 不敏感 | 1,088 个变化均为 `parent_kinds_only`，endpoint mask 全为 `000` | **PARTIAL** | 诊断到测量碰撞；没有 alternative valid endpoint，不能证明机制存在 |
| 冻结阈值遮蔽 | 六轴共 2,578 个 cutpoint，raw-supported 非零 witness 点为 0；formation 放宽点缺下游 raw | **PARTIAL** | 阈值影响覆盖，但没有证据唯一锁定阈值瓶颈 |
| 准入/停止条件影响 | 17/32 slot 准入、15/32 被排除；formation/recall early stop 均为 0，全部 recall 执行 3 个 decision boundaries | **PARTIAL** | 准入限制覆盖；不能解释 17 个已进入 pair 的 endpoint 碰撞，停止条件未触发 |
| matrix 信息不足 | 名义 15,360 recall 全覆盖，但仅 256 个 slot×tape 随机向量，每个向量复用 60 次；缺 4 类区分对照 | **IDENTIFIED** | 名义无空 cell 不等于可辨识；当前 matrix 无法分开机制、测量与复用别名 |

“IDENTIFIED”在 matrix 行只表示“信息缺口已经被定位”，不表示任何目标因果机制已通过。

## 7. Matrix 覆盖不等于因果可辨识

名义 Cartesian 覆盖完整：64/64 formation、15,360/15,360 recall、9,216/9,216 comparison edge、96/96 Q strata，空 cell 均为 0。但有效随机单元显著少于名义行数：

- 32 个 slot、8 个 tape，共 256 个唯一 slot×tape random vector；
- 每个 random vector 跨 physical block、competition block、family 与 arm 共复用 60 次；
- request 与 clue 的 endpoint observable signature 完全相同；
- AB-LABEL-02 与 CF-14G 的 endpoint observable signature 也完全相同；
- PC0 与 PM1 各有 544 个 candidate change、witness 均为 0；PN2 candidate change 为 0、witness 为 0。

当前批次缺少四类必要区分对照：

1. `parent_kinds` candidate 变化后能否引发 downstream response；
2. 新准入 slot 的 gate-conditioned downstream 行为；
3. block/family 间独立 random vector；
4. 同一机制变化对应的另一个有效 endpoint。

缺少这些 contrast 时，零 downstream 既可能来自机制无效，也可能来自 endpoint 未读取变化字段或 matrix 复用造成的可辨识性不足。

## 8. 三选一决策

分析计划在见到派生结果前锁定优先级：`ANALYSIS_INVALID → THEORY_REQUIRED → REDESIGN → STOP`。完整性前置条件已 PASS，故执行三选一：

| 选项 | 锁定条件 | 本批判定 |
|---|---|---|
| STOP | matrix 与测量充分；少于两个同观测解释；没有合格 redesign | **不满足**：matrix/measurement adequacy 未建立，至少四个解释同观测 |
| REDESIGN | 唯一锁定一个测量/门控维度；一维改动 raw-supported；保持目标；有证伪点；跨 family/tape/competition 一致；无同签名竞争解释 | **不满足**：唯一维度、raw-supported 改动、显式证伪点与无竞争解释均不成立 |
| THEORY_REQUIRED | 至少两个解释同观测，或缺少区分机制与测量/matrix 的 contrast，或需先重定义 endpoint/机制 | **满足**：前两项均为真 |

最终决策为 **THEORY_REQUIRED**。这是一项后续研究治理决策，不是 Pilot04 正式 verdict；Pilot04 仍为 **INCONCLUSIVE**。

## 9. Pilot05 GO / NO-GO 包

| 项 | 决策 |
|---|---|
| Pilot05 formal run | **NO-GO / NOT AUTHORIZED** |
| Pilot05 formal prereg freeze | **NO-GO / NOT AUTHORIZED** |
| Pilot05 proposal | **NO PROPOSAL** |
| 进入 production | **NOT IMPLEMENTED** |

由于结论不是 REDESIGN，本复盘不提供未冻结 Pilot05 设计草案。启动下一轮设计前，必须先补齐理论/测量定义：明确目标机制应改变的最小可观察量、说明 `parent_kinds` 与有效 endpoint 的关系，并定义能够区分机制无效、endpoint 碰撞和 matrix aliasing 的 contrast。只有这些定义形成可证伪且单维的设计候选后，才可另行评审是否进入 Pilot05 proposal；本文件不构成授权。

## 10. Claim → raw → derived → decision 映射

完整机器可读映射见 [`claim-trace.json`](../../../../experiments/mcsk_v0_pilot_04_postmortem/derived/claim-trace.json)。核心链如下：

| Claim | 关键 raw field | derived table | 决策作用与因果边界 |
|---|---|---|---|
| C01 raw 完整重建 64 / 15,360 / 9,216 | `formation.*`、`recall.*`、frozen dimensions/edges | `input_integrity.counts`、`normalized_replay` | 完整性前置条件；只证明基数和重放 |
| C02 32 层均 17 / 17 / 0 | `gate_entered`、candidate/selection/attempt/status trajectory | `funnel.by_stratum`、`funnel.primary` | 建立共同失败签名；官方 verdict 不变 |
| C03 candidate 变化与 endpoint 碰撞 | `candidate_projection[].parent_kinds`、selected id、selection、operation、status | `endpoint_deltas.collision_summary`、`gate_ablations` | 维持机制缺失与测量解释不可分；不证明机制存在 |
| C04 17 准入、15 排除、无 early stop | formation ticks/admission/stop、recall gate/stop | `formation_diagnostics`、tick horizon curve | 阻止从缺失 raw 推断新准入 slot 的下游行为 |
| C05 完整一维敏感性无 raw-supported witness | formation draw、recall random vector、attempt operation | `sensitivity_curves.curves` | 阈值分析全为 exploratory；不唯一识别阈值瓶颈 |
| C06 名义矩阵完整但有效单元 alias | slot、tape、random vector、shared cell、family、block | `matrix_identifiability` | 触发 THEORY_REQUIRED 的 missing-contrast 规则 |
| C07 锁定规则返回 THEORY_REQUIRED | C01–C06 的全部字段链 | `explanation_assessments`、`decision.rule_evaluation` | 最终治理决策；Pilot04 仍 INCONCLUSIVE，production 未实现 |

## 11. 派生产物与独立审计

| 产物 | exact-byte SHA-256 | 作用 |
|---|---|---|
| [`postmortem-analysis.json`](../../../../experiments/mcsk_v0_pilot_04_postmortem/derived/postmortem-analysis.json) | `f861b53313d72313a5e448abc839238ab13c6f4b18cf8907eaad29bd20d3d17c` | 全量重放、漏斗、margin、endpoint、拆门、曲线、matrix 与决策 |
| [`claim-trace.json`](../../../../experiments/mcsk_v0_pilot_04_postmortem/derived/claim-trace.json) | `b541851262732842668324a62dbb7c7dc063be4f2b2b82541afd6da12acdb59f` | claim 到 raw/derived/decision 的映射 |
| [`analysis-manifest.json`](../../../../experiments/mcsk_v0_pilot_04_postmortem/derived/analysis-manifest.json) | `5f83adb7ecabe5067f0de1aeefa34a838e1c2183b8898762954a74650b0416ad` | 输入与派生产物 exact-byte 绑定 |
| [`independent-audit.json`](../../../../experiments/mcsk_v0_pilot_04_postmortem/derived/independent-audit.json) | `e5b9d3047a2713ecdd4a3e236303ba7977f2159377be527ceb8988fc1de90319` | 独立只读复算与决策审计 |

独立 auditor 不导入 analyzer、Pilot04 runner、verifier 或 protocol；它从锁定 raw 独立重算计划 SHA、决策规则 SHA、输入 hash、64/15,360/9,216/96/32 基数、32 层签名、完整敏感性、matrix 诊断与三选一规则。审计结果为 **PASS**，19 项检查全部通过，failures 为 0；auditor 未执行 formal runner。

## 12. Preflight、证据链与验证台账

分析启动时 `main`、`origin/main` 与 HEAD 均为 `3a0a34d1aaf0cec2d51277c3570730fa34202d9f`，工作树干净。PR #1 的六提交线性证据链、merge commit 与 main closure 均存在：

| 顺序 | 提交 | 角色 |
|---:|---|---|
| 1 | `72f5ab870a68f63c7cecd394b0c1442485ebac25` | Pilot01–03 evidence baseline |
| 2 | `47fbfae07035a96c5dffc7d29df265c3c853da17` | Pilot04 prereg freeze A |
| 3 | `cf27dd94dc950e1b33fb6a0e767c80a42ad21214` | prereg attestation B |
| 4 | `ebf879060c64f818479229668a85c120c911e0ce` | runner freeze C |
| 5 | `75fba310d2103f99e9050b899e4f195f41263e5f` | formal evidence |
| 6 | `3ec9b089d3d225bc84d70b867a43ce7b1a7969a0` | publication status |
| merge | `d9ca1b9c4494094cea8b7b77cca26ab1c9c65566` | PR #1 merge commit |
| closure | `3a0a34d1aaf0cec2d51277c3570730fa34202d9f` | main closure before this postmortem |

Preflight 与 postflight 的只读验证结果：

| 门 | 结果 |
|---|---|
| Pilot04 protocol enumeration | **PASS**；64 formation、15,360 recall、9,216 edges、96 Q strata |
| Pilot04 full static audit | **READY**；73 / 73，failure 0，未执行 formal condition |
| Pilot04 prereg tests | **PASS**；42 / 42，其中 18 / 18 mutation gates 均被 runner/auditor 拒绝 |
| Pilot04 execution tests | **PASS**；14 / 14 |
| Pilot04 independent verifier | **PASS**；29 checks，formal attempts = 1，normalized results match |
| formal evidence inventory | **PASS**；12 / 12 exact SHA，`RUN-STARTED.json` 恰好 1 |
| Pilot01–03 canonical archive verifier | **PASS / PASS / PASS**；三批机制 verdict 均保持 INCONCLUSIVE |
| 历史回归 | **PASS**；338 / 338，构成为 20 + 116 + 57 + 44 + 29 + 30 + 42 |
| postmortem tests | **PASS**；10 / 10，覆盖确定性、故障注入和全部指定篡改场景 |
| postmortem independent auditor | **PASS**；19 / 19，failure 0，输出两次 exact-byte 一致 |
| 旧证据 Git diff | **0**；Pilot01–04、K0–K5、五份 P1、runner C、formal 与历史报告均无字节修改 |
| Markdown | missing target = 0；missing anchor = 0；repo escape = 0 |
| hygiene | `git diff --check` = 0；postmortem 新增 pycache/pyc/temp = 0 |

所有 Python 验证均使用 `python -B`。本轮没有调用 Pilot04 或 Pilot05 formal runner，没有 tag、release 或旧提交改写。

## 13. 最终边界声明

本报告只允许写成“与某解释一致”或“当前数据不能区分”。不得从相关性、拆门、post-hoc 曲线、同一批次的重复层或零 endpoint 差异推出目标因果机制通过/失败。正式结论闭合如下：

- Pilot04 official mechanism verdict：**INCONCLUSIVE**；
- postmortem evidence class：**POST-HOC / EXPLORATORY**；
- Pilot05 decision：**THEORY_REQUIRED；NO-GO FOR FORMAL RUN；NO PROPOSAL**；
- production：**NOT IMPLEMENTED**；
- MCSK/V0 整体：未被本复盘证明通过。
