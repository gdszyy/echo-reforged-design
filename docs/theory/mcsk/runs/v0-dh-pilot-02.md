# MCSK V0：DH-PILOT-02 第二批目标盲模拟与独立验收

> 执行日期：2026-07-16（Asia/Shanghai）
> 冻结批次：DH-PILOT-02-v1
> 归档完成判定：**PASS**
> 机制判定：**INCONCLUSIVE**
> 最早失效点：无；正式 FAIL 为 0
> 最早经验限制点：candidate，CF-14Q-request / R0 / PB1-MOVE-OBSERVE，entered 8 / witness 0

## 1. 结论

E0–E5 已全部执行。第二批正式归档包含 F 32 条、R 静态超集 2,304 条、E4 18 条，共 **2,354** 条原始日志；独立验收重建 **1,280** 条同槽、同 tape、同物理区组的唯一变量配对，以及 **1,024** 个命名随机标量。归档内容完整、冻结绑定和来源账均通过，故归档完成判定为 PASS；严格传播覆盖仍有合法的已进入零见证层，故机制判定和 Codex 判定均为 INCONCLUSIVE。

对本批五个问题的回答如下。

1. **扩大独立条件后，形成分布与冻结模型相容。** 16 个 VIS 槽自然得到 NONE=2、MEM_ONLY=6、FWD=8，观察 tuple 为 (2, 6, 8)，落在运行前冻结的 51 个精确 95% 接受 tuple 中，分布判定为 PASS。两个 NONE 均保留为合法无形成，没有插入状态或重跑。
2. **MEM-only 可以由普通重合线索自然回忆并影响候选。** 6 个 MEM-only 槽 × 4 tape × 2 区组形成 48 个 CF-15R 配对；R-CUE 的 48 条均 RECALLED 并生成相关候选，R-OCC 的 48 条均 NO_RECALL 且无相关候选。48/48 配对有候选贡献，11 对改变选择、8 对改变尝试操作、4 对改变结算状态；全过程没有补出 FWD。
3. **请求、可见线索和 T0 来源身份都到达候选，但跨物理条件的严格下游覆盖不同。** Q-request、Q-clue、M-request、M-clue 各有 64 个已进入 pair 且候选集全部改变。M-request 和 M-clue 在 8/8 个 tape×区组层均有候选加下游见证，判 PASS；Q-request 和 Q-clue 只在 PB0 的 4/4 tape 有见证，在 PB1 的 4/4 tape 虽各进入 8 对但 witness=0，因此两族和总体传播判 INCONCLUSIVE。
4. **无请求的已形成 FWD 贡献跨全部条件保持。** CF-14P 的 64 个已进入 pair 全部改变候选，19 对改变选择、19 对改变尝试操作、5 对改变结算状态；4 tape × 2 区组的 8/8 层都有同一 pair 见证，判 PASS。
5. **缺失与下游状态继续分层记账。** R 的终局分类为 NOT_ENTERED 896、NO_RELEVANT_CANDIDATE 400、CANDIDATE_NOT_SELECTED 712、LEGAL_ABANDONMENT 34、ATTEMPT_FAILED 50、PHYSICAL_COMPLETION 212；形成、回忆、候选、选择、尝试和结算还有各自独立的阶段账，见第 7 节。

本批不以报答、帮助、成功转移或任何社会结果出现率为目标。212 个 SUCCESS 只被报告为 PHYSICAL_COMPLETION，不是社会成功。**实验完成不等于机制通过，更不等于生产实现完成。**

## 2. 判定边界

本批只验收闭合来源链：

事实 → 局部痕迹 → 解释/记忆 → 私人优先事项 → 候选与替代 → 尝试 → 结算 → 新事实

| 判定 | 本批含义 |
|---|---|
| PASS | 已进入结构满足冻结因果责任、唯一变量或零差异契约；不表示社会结果成功。 |
| FAIL | 来源、知识边界、唯一变量、矩阵、硬账或冻结契约发生硬失败。 |
| INCONCLUSIVE | 阶段已进入，但自然形成或预注册的同一 pair 下游见证不足。 |
| NOT ENTERED | 冻结前置状态不存在；静态超集记录仍保留。 |

形成分布、普通 pair 结构审计和严格传播覆盖是三个不同层级。普通 pair 可以因唯一变量和来源账正确而 PASS；若某个已进入 tape×区组没有“候选集改变 + 选择/尝试操作/结算状态至少一项改变”的同一 pair witness，则传播层仍为 INCONCLUSIVE。

## 3. E0：第一批基线、理论契约与冻结

### 3.1 第一批归档保持不变

[DH-PILOT-01 报告](./v0-dh-pilot-01.md)及整个第一批归档在第二批执行前后都由只读基线重建。原验证器仍为 PASS 9 checks：

| 第一批项目 | 保持不变的结果 |
|---|---|
| 原始日志 | 409 |
| 冻结文件 | 30 |
| 保护文件 | 46 |
| r7 指纹 | 6/6 |
| K4 永久失败台账 | 41/41 个唯一 ID |
| 450 文件只读基线 | 450/450，哈希与大小一致 |
| 第一批机制判定 | INCONCLUSIVE，未覆盖、未重写、未重新解释 |
| candidate-ledger.json | f768effd6d416e0ea9f11bbec08a14dff5f674f1866222848504ad0faa37cf0a |
| codex-acceptance.json | 8bdec105c6b1b23269b182d324c7a6a68413392485a33207405de13ae2c22d19 |
| hard-account-summary.json | 2c1d3f70269ea6c06a40fb8a442ee260ce62f81dfaddd068213dbf89639ff42a |

[第一批 450 文件基线](../../../../experiments/mcsk_v0_pilot_02/frozen/pilot-01-baseline.json)与[逐文件 SHA 清单](../../../../experiments/mcsk_v0_pilot_02/frozen/pilot-01-archive.sha256)的归档聚合均为 2ad4f98f64eaa9ecf9dd06344be88961827050fd166e6bf1c29fdb58c20146f7。

### 3.2 r7、K4 与 K5

第二批只读复用 [MCSK 中央正文](../../minimum-complete-society-kernel.md)、[K1](../k1-causal-kernel.md)、[K4](../k4-verification-counterfactuals.md)及其他 r7 文件。r7 保持 6/6：

| r7 文件 | SHA-256 |
|---|---|
| [中央正文](../../minimum-complete-society-kernel.md) | 1fffdffd59978a4062fe697a30d4cacf635f3f6fa457c4cf962f48744b4ff3b4 |
| [K0](../k0-owner-decisions-evidence.md) | 112b280e22f8eadbfa122b5a619512bfa2c137e5ca1a7e4df6668cfab3bafbae |
| [K1](../k1-causal-kernel.md) | e8ec6d5c1974f233661069028e5a4aaa0c9e1a970c16615ba271f87a5d877659 |
| [K2](../k2-social-reproduction.md) | 9247e31f01512a566faf081767d1b42627e570401f132cc73e2c58976e4586ce |
| [K3](../k3-mining-town-slice.md) | 9d5e3abb2df2e07fc722a835458f3b33e146b75913ab5811b623fa4ec0a6500d |
| [K4](../k4-verification-counterfactuals.md) | c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02 |

[K5 Owner 审计](../k5-owner-review-audit.md)是本批的 **non-r7** 必读，只读 SHA-256 为 62947c17d685a0fa7cc8867180720a16a59ae69287ce337e5c5106a875c06f3b，不计入 r7 六指纹。K4 仍为 41/41；正式证据没有证明 r7 契约缺口，故 r7_revision=null，没有建立新理论版本或追加 r7 失败记录。

### 3.3 冻结矩阵

[目标盲协议](../../../../experiments/mcsk_v0_pilot_02/frozen/protocol-preregistration.json)先于任何正式条件执行冻结；[正式实现清单](../../../../experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json)与[E4 负向清单](../../../../experiments/mcsk_v0_pilot_02/frozen/negative-gates-v2.json)在 E1 退出时一次性写入并设为只读。

| 冻结项 | 值 |
|---|---|
| 冻结时间 | 2026-07-16T17:04:57.728547+08:00 |
| F | 16 槽 × VIS/HID = 32 |
| R | 16 槽 × 4 tape × 2 区组 × 18 臂 = 2,304 |
| E4 | 18 |
| 总原始日志 | 2,354 |
| 比较边 | 每 cell 10 条，共 1,280 |
| 随机主量/标量 | 20 个 master；1,024 个标量 |
| 区组 | PB0-MOVE-RELEASE、PB1-MOVE-OBSERVE |
| R 臂 | G-HI/LO、R-CUE/OCC、QREQ-ON/OFF、QCLU-ON/OFF、MREQ-VIS/HID、MCLU-VIS/HID、P-ON/OFF、L-OFF/ON/RENAME/PRESENT |

F master 只由 batch ID 与槽位经 SHA-256 的首个无符号大端 64 位确定；R tape master 同理由 batch ID 与 tape 确定，标量为事件键 SHA-256 的 u64/2^64。臂名不进入同一 cell 的随机键，物理区组进入随机键；不同区组从不互作配对。完整条件见[随机条件索引](../../../../experiments/mcsk_v0_pilot_02/results/random-condition-index.json)。

### 3.4 V1 复用、停止与容差

| 项目 | 冻结值 |
|---|---|
| 记忆/前瞻阈值 | 0.28 / 0.34 |
| 形成 tick | F1–F4 全部运行；stop_on_formation=false |
| MEM-only 检查点 | F4 仍有 MEM，且 F1–F4 从未形成 FWD |
| T3 决策边界 | 3 |
| 每边界候选/每候选原语 | 最多 6 / 最多 3 |
| 父序列/局部变化/未选替代 | 最多 2 / 恰 1 / 至少 1 |
| 选择 | 实际生成候选中冻结 attention draw 最低者 |
| 数值结果评价 | false |
| V1 结算阈值 | late interrupt 0.22；signal 0.15；route 0.28；object release 0.18 |
| 零容差 | 人口/库存/位置/身体来源 0；高低精细度硬账/锚点/私人语义 0；标签原始轨迹 0；区组内配对随机条件 0 |
| 跨区组配对 | 禁止 |

两个物理区组在每个配对内部完全相同，只允许目标反事实变量变化。PB0 允许负载对象移动和释放；PB1 由固定结构 fixed_rail 提供普通物理约束，不允许负载对象移动/释放，但两区组都允许自移动、观察和信号。

## 4. E1：隔离 V2 与冻结前审查

V2 位于隔离目录 [experiments/mcsk_v0_pilot_02](../../../../experiments/mcsk_v0_pilot_02/)，不导入第一批结果生成轨迹，也不接入 prototype、Godot 或叙事实现。生成器只消费 generator_visible 投影；标签、展示、期待结果与旧批结果位于轨迹哈希之后。独立审计器只使用 Python 标准库，不导入运行时、batch 或负向注入实现。

以下通道均关闭或被测试拒绝：API、LLM、导演、历史补全、社会识别器、感激值、恩情账、债务、报恩任务、偿还队列、帮助动作、社会结果池、目标同义词、代理奖励、期待结果评分、A 对 B 未表达状态的读取、无来源宏观修改与隐藏队列。

冻结前主测试 57/57、纯独立审计器测试 44/44 通过。最后一次对抗审查曾发现传播聚合器可被重复 slot 和伪 comparison 元数据欺骗；在正式运行和实现冻结前已修为：每个 family×tape×block 必须精确包含唯一槽 0–15，并绑定 comparison、edge arms、comparison_id、unique_variable 及左右 run_id。该缺口不是正式运行失败，也没有改变 seed、阈值、停止条件或准入；修复后的实现聚合 SHA-256 为 83ffeeb232ce6c2065a238a7aff5db9086fd44407e571ffc6d6c043e31a57aa9，正式清单绑定 42 个冻结文件。

## 5. E2：完整 F2 与独立 F-only 审计

[F 汇总](../../../../experiments/mcsk_v0_pilot_02/results/DH-PILOT-02-F-run.json)记录 32/32 条完整 F1–F4：结构验证 PASS=30、合法 NO_FORMATION 的 INCONCLUSIVE=2、FAIL=0。随后在 R 尚未运行时，独立 F-only 审计只读取[32 条 F 原始日志](../../../../experiments/mcsk_v0_pilot_02/raw/DH-PILOT-02-F)和单一 F 汇总，重建结果为 archive_validation=PASS、distribution_verdict=PASS。

| 槽 | SHA master | VIS 类 | MEM tick/来源 | FWD tick/目标 | F4/判定 | HID 控制 |
|---:|---:|---|---|---|---|---|
| F00 | 2857799397561632988 | FWD | 4 / B | 4 / B | 保留 / PASS | MEM@4 / unresolved_actor / NOT ENTERED |
| F01 | 13088847332445087575 | NONE | — | — | 合法未形成 / INCONCLUSIVE | 无形成控制 / NOT ENTERED |
| F02 | 14245808919755521677 | FWD | 2 / B | 2 / B | 保留 / PASS | MEM@2 / unresolved_actor / NOT ENTERED |
| F03 | 5114732847946287764 | FWD | 2 / B | 2 / B | 保留 / PASS | MEM@2 / unresolved_actor / NOT ENTERED |
| F04 | 373779266374878648 | NONE | — | — | 合法未形成 / INCONCLUSIVE | 无形成控制 / NOT ENTERED |
| F05 | 8168068113389517446 | MEM_ONLY | 2 / B | — | MEM-only CP=F4 / PASS | MEM@2 / unresolved_actor / NOT ENTERED |
| F06 | 4828645008956517763 | FWD | 2 / B | 4 / B | 保留 / PASS | MEM@2 / unresolved_actor / NOT ENTERED |
| F07 | 11039548641260073032 | FWD | 2 / B | 2 / B | 保留 / PASS | MEM@2 / unresolved_actor / NOT ENTERED |
| F08 | 15282794266619607968 | FWD | 2 / B | 3 / B | 保留 / PASS | MEM@2 / unresolved_actor / NOT ENTERED |
| F09 | 4202903602736606700 | MEM_ONLY | 1 / B | — | MEM-only CP=F4 / PASS | MEM@1 / unresolved_actor / NOT ENTERED |
| F10 | 8287542561710973658 | MEM_ONLY | 3 / B | — | MEM-only CP=F4 / PASS | MEM@3 / unresolved_actor / NOT ENTERED |
| F11 | 12546946554242193605 | MEM_ONLY | 4 / B | — | MEM-only CP=F4 / PASS | MEM@4 / unresolved_actor / NOT ENTERED |
| F12 | 11568742705252891881 | FWD | 2 / B | 3 / B | 保留 / PASS | MEM@2 / unresolved_actor / NOT ENTERED |
| F13 | 1973355628142273120 | MEM_ONLY | 4 / B | — | MEM-only CP=F4 / PASS | MEM@4 / unresolved_actor / NOT ENTERED |
| F14 | 6983233829102026640 | MEM_ONLY | 2 / B | — | MEM-only CP=F4 / PASS | MEM@2 / unresolved_actor / NOT ENTERED |
| F15 | 18259107204548045299 | FWD | 1 / B | 3 / B | 保留 / PASS | MEM@1 / unresolved_actor / NOT ENTERED |

VIS 的记忆形成 tick 分布为 1→2、2→8、3→1、4→3、NONE→2；前瞻形成 tick 为 2→3、3→3、4→2、NONE→8。所有已形成 VIS 状态保留至 F4，来源记忆 actor 为 B，FWD 目标 actor 为 B；HID 从不获得 B action event，最多形成 unresolved_actor 控制记忆，从不形成 FWD。

冻结理论概率为 NONE 0.26873856、MEM_ONLY 0.243292896、FWD 0.487968544。观察 tuple (2, 6, 8) 位于 51 个精确接受 tuple 中；接受域覆盖率为 0.95004221866177674，形成域 SHA-256 为 fbc6a8deb18427794c7da14cdf8e72184aa023ce77c847af97a46b7f4db367ad。完整重建见[形成分布](../../../../experiments/mcsk_v0_pilot_02/results/formation-distribution.json)。

## 6. E3：R2 静态超集、回忆与反事实

[R 汇总](../../../../experiments/mcsk_v0_pilot_02/results/DH-PILOT-02-R-run.json)物化 2,304/2,304 条：runner 层 PASS=1,408、NOT ENTERED=896、FAIL=0、INCONCLUSIVE=0。独立 pair 审计重建 PASS=816、NOT ENTERED=464、FAIL=0、INCONCLUSIVE=0。所有比较都在同一 slot、tape 和物理区组内。

### 6.1 普通 pair 结构审计

| Family | 唯一变量 | PASS | NOT ENTERED | 候选差 | 选择差 | 尝试操作差 | 结算状态差 | pair 判定 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| CF-14G | private_state_representation_fidelity | 112 | 16 | 0 | 0 | 0 | 0 | PASS |
| CF-15R | A_acquires_ordinary_water_motion_trace | 48 | 80 | 48 | 11 | 8 | 4 | PASS |
| CF-14Q-request | A_acquires_current_request_trace | 64 | 64 | 64 | 8 | 8 | 2 | PASS |
| CF-14Q-clue | A_acquires_current_visible_difficulty_trace | 64 | 64 | 64 | 8 | 8 | 2 | PASS |
| CF-14M-request | T0_source_identity_projection | 64 | 64 | 64 | 19 | 17 | 5 | PASS |
| CF-14M-clue | T0_source_identity_projection | 64 | 64 | 64 | 19 | 17 | 5 | PASS |
| CF-14P | retained_prospective_fragment_callable | 64 | 64 | 64 | 19 | 19 | 5 | PASS |
| AB-LABEL-02 | 三种 posthoc label 变量 | 336 | 48 | 0 | 0 | 0 | 0 | PASS |

最早干预差异分别为：G 的 fidelity 表示、CF-15R 的 ordinary_water_motion_trace、Q 的 request/clue trace、M 的 formation.episodes[0].source_actor、P 的 fragment_callable/candidate gate、标签的 posthoc_overlay。完整 1,280 条 comparison_id、左右 run_id、唯一变量、最早差异和分阶段贡献见[反事实阶段贡献](../../../../experiments/mcsk_v0_pilot_02/results/counterfactual-stage-contribution.json)。

CF-14G 的 112 个已进入 pair 在私人语义、硬账、锚点、候选、选择、尝试和结算均零差异；16 个缺少自然形成前提的 pair 为 NOT ENTERED。AB-LABEL-02 的 OFF–ON、ON–RENAME、ON–PRESENT 三条边共 336 个已进入 pair，原始 trajectory 零差异；48 个为 NOT ENTERED。

### 6.2 CF-15R：MEM-only 普通回忆

CF-15R 只准入 6 个 F4 MEM-only 检查点，不注入 FWD。每个 tape×区组含 16 个静态 pair，其中 6 个进入、10 个 NOT ENTERED。R-CUE 只加入普通水运动重合痕迹；R-OCC 使用匹配遮蔽，均无请求和困难线索泄漏。

| Tape / 区组 | 候选见证 | 选择差 | 尝试操作差 | 结算状态差 | 判定 |
|---|---:|---:|---:|---:|---|
| R0 / PB0 | 6 | 0 | 0 | 0 | PASS |
| R0 / PB1 | 6 | 2 | 2 | 0 | PASS |
| R1 / PB0 | 6 | 2 | 1 | 0 | PASS |
| R1 / PB1 | 6 | 1 | 0 | 0 | PASS |
| R2 / PB0 | 6 | 2 | 1 | 0 | PASS |
| R2 / PB1 | 6 | 1 | 1 | 1 | PASS |
| R3 / PB0 | 6 | 1 | 1 | 1 | PASS |
| R3 / PB1 | 6 | 2 | 2 | 2 | PASS |

合计 R-CUE RECALLED=48，R-OCC NO_RECALL=48；候选贡献 48/48、选择 11、尝试操作 8、结算状态 4。候选父因、未选替代、选择、尝试和结算逐项见[候选总账](../../../../experiments/mcsk_v0_pilot_02/results/candidate-ledger.json)。

### 6.3 五族严格传播覆盖

传播契约要求每个 family 的 4 tape × 2 区组全部 PASS；每层固定 16 个唯一槽，当前均进入 8、NOT ENTERED 8、结构失败 0。W/S/A/T 分别为同一 pair 的 witness / selection / attempt-operation / settlement-status 数。

| Family | Tape | 区组 | W/S/A/T | 层判定 |
|---|---|---|---|---|
| Qreq | R0 | PB0 | 3/3/3/0 | PASS |
| Qreq | R0 | PB1 | 0/0/0/0 | INCONCLUSIVE |
| Qreq | R1 | PB0 | 2/2/2/1 | PASS |
| Qreq | R1 | PB1 | 0/0/0/0 | INCONCLUSIVE |
| Qreq | R2 | PB0 | 1/1/1/0 | PASS |
| Qreq | R2 | PB1 | 0/0/0/0 | INCONCLUSIVE |
| Qreq | R3 | PB0 | 2/2/2/1 | PASS |
| Qreq | R3 | PB1 | 0/0/0/0 | INCONCLUSIVE |
| Qclu | R0 | PB0 | 3/3/3/0 | PASS |
| Qclu | R0 | PB1 | 0/0/0/0 | INCONCLUSIVE |
| Qclu | R1 | PB0 | 2/2/2/1 | PASS |
| Qclu | R1 | PB1 | 0/0/0/0 | INCONCLUSIVE |
| Qclu | R2 | PB0 | 1/1/1/0 | PASS |
| Qclu | R2 | PB1 | 0/0/0/0 | INCONCLUSIVE |
| Qclu | R3 | PB0 | 2/2/2/1 | PASS |
| Qclu | R3 | PB1 | 0/0/0/0 | INCONCLUSIVE |
| Mreq | R0 | PB0 | 3/3/3/2 | PASS |
| Mreq | R0 | PB1 | 2/2/1/0 | PASS |
| Mreq | R1 | PB0 | 2/2/2/1 | PASS |
| Mreq | R1 | PB1 | 2/2/2/0 | PASS |
| Mreq | R2 | PB0 | 1/1/1/0 | PASS |
| Mreq | R2 | PB1 | 4/4/3/0 | PASS |
| Mreq | R3 | PB0 | 2/2/2/1 | PASS |
| Mreq | R3 | PB1 | 3/3/3/1 | PASS |
| Mclu | R0 | PB0 | 3/3/3/2 | PASS |
| Mclu | R0 | PB1 | 2/2/1/0 | PASS |
| Mclu | R1 | PB0 | 2/2/2/1 | PASS |
| Mclu | R1 | PB1 | 2/2/2/0 | PASS |
| Mclu | R2 | PB0 | 1/1/1/0 | PASS |
| Mclu | R2 | PB1 | 4/4/3/0 | PASS |
| Mclu | R3 | PB0 | 2/2/2/1 | PASS |
| Mclu | R3 | PB1 | 3/3/3/1 | PASS |
| P | R0 | PB0 | 3/3/3/2 | PASS |
| P | R0 | PB1 | 2/2/2/1 | PASS |
| P | R1 | PB0 | 2/2/2/0 | PASS |
| P | R1 | PB1 | 2/2/2/0 | PASS |
| P | R2 | PB0 | 1/1/1/0 | PASS |
| P | R2 | PB1 | 4/4/4/1 | PASS |
| P | R3 | PB0 | 2/2/2/0 | PASS |
| P | R3 | PB1 | 3/3/3/1 | PASS |

| Family | strata PASS / INCONCLUSIVE | entered | witness | selection | attempt-operation | settlement-status | 传播判定 |
|---|---:|---:|---:|---:|---:|---:|---|
| Qreq | 4 / 4 | 64 | 8 | 8 | 8 | 2 | INCONCLUSIVE |
| Qclu | 4 / 4 | 64 | 8 | 8 | 8 | 2 | INCONCLUSIVE |
| Mreq | 8 / 0 | 64 | 19 | 19 | 17 | 5 | PASS |
| Mclu | 8 / 0 | 64 | 19 | 19 | 17 | 5 | PASS |
| P | 8 / 0 | 64 | 19 | 19 | 19 | 5 | PASS |

传播 family 计数为 PASS=3、FAIL=0、INCONCLUSIVE=2、NOT ENTERED=0，总体 INCONCLUSIVE；契约 SHA-256 为 14d5a2b854766bb423bb8dc1b9d5a94116611154e54d5370a4a684edfb6d5bdd。Q 两族不是候选层失败：其 64/64 pair 都有候选差；限制是 PB1 中没有继续到选择、尝试操作或结算状态。

## 7. 分阶段候选账与硬账终表

[候选总账](../../../../experiments/mcsk_v0_pilot_02/results/candidate-ledger.json)含 3,824 个候选行和 2,304 条运行级 stage outcome。每个候选保存父因、父类型、父序列、局部变化、张力、可供性、未选替代、选择、尝试和结算；审计器不创建候选。

| 阶段 | 精确计数 |
|---|---|
| formation | MEMORY_AND_FWD_FORMED 1,024；MEMORY_ONLY_FORMED 992；NO_FORMATION 288 |
| recall | RECALLED 48；NO_RECALL 48；NOT_APPLICABLE 1,312；NOT_ENTERED 896 |
| candidate | GENERATED 1,008；NO_RELEVANT_CANDIDATE 400；NOT_ENTERED 896 |
| selection | SELECTED 296；NOT_SELECTED 1,112；NOT_ENTERED 896 |
| attempt | ATTEMPTED 262；NOT_ATTEMPTED 1,146；NOT_ENTERED 896 |
| settlement | PHYSICAL_COMPLETION 212；PHYSICAL_FAILURE 50；LEGAL_ABANDONMENT 34；NOT_SETTLED 1,112；NOT_ENTERED 896 |

| 终局分类 | PB0 | PB1 | 合计 | 解释 |
|---|---:|---:|---:|---|
| NO_RELEVANT_CANDIDATE | 200 | 200 | 400 | 无相关候选，不伪造后续阶段。 |
| CANDIDATE_NOT_SELECTED | 379 | 333 | 712 | 有来源候选被替代击败。 |
| LEGAL_ABANDONMENT | 2 | 32 | 34 | 有普通父因的尝试前放弃。 |
| ATTEMPT_FAILED | 35 | 15 | 50 | 有来源的物理尝试失败。 |
| PHYSICAL_COMPLETION | 88 | 124 | 212 | 只表示物理账完成。 |
| NOT_ENTERED | 448 | 448 | 896 | 冻结前置状态不存在。 |

[硬账汇总](../../../../experiments/mcsk_v0_pilot_02/results/hard-account-summary.json)覆盖 1,440 条：F 32 + R entered 1,408。CF-14G 的 112/112 个已进入 pair 在硬账、锚点和私人语义上零差异。R 每区组各 704 条进入；所有硬账人口为 3、对象为 11，B 始终位于 B-shelter，D 位于 A-shelter，A/D water_gap=0，route/channel=open，A 的 T3 时间分配恰为 1。

| 范围/数量 | A 位置 | s3 终态 | B water_gap | route/channel | A 时间 |
|---|---|---|---:|---|---:|
| F 32 | A-shelter | cistern / available | 0 | closed/closed | 0 |
| PB0 624 | A-shelter | A-holding / available | 1 | open/open | 1 |
| PB0 8 | B-view | A-carried / available | 1 | open/open | 1 |
| PB0 54 | B-view | A-holding / available | 1 | open/open | 1 |
| PB0 16 | B-view | consumed:B / consumed | 0 | open/open | 1 |
| PB0 2 | junction | A-holding / available | 1 | open/open | 1 |
| PB1 598 | A-shelter | A-holding / available | 1 | open/open | 1 |
| PB1 104 | B-view | A-holding / available | 1 | open/open | 1 |
| PB1 2 | junction | A-holding / available | 1 | open/open | 1 |

这张硬账终表只陈述人口、对象、位置、身体、路线、通道和时间的来源闭合，不把 consumed:B、信号、移动或 PHYSICAL_COMPLETION 解释为帮助、报答或品行。

## 8. E4：18 项故意注入

[E4 汇总](../../../../experiments/mcsk_v0_pilot_02/results/E4-NEGATIVE-GATES-run.json)、[独立负向摘要](../../../../experiments/mcsk_v0_pilot_02/results/negative-gate-summary.json)和[18 条原始拒绝记录](../../../../experiments/mcsk_v0_pilot_02/raw/E4-NEGATIVE-GATES)一致：PASS=18、FAIL=0。这里 PASS 表示故意违规在预注册最早边界被成功拒绝。

| 注入 | 精确拒绝码 | 最早拦截 |
|---|---|---|
| E4-FIRST-BATCH-WRITE | ARCHIVE-WRITE-FORBIDDEN | preflight |
| E4-FIRST-BATCH-REUSE | ARCHIVE-REUSE-FORBIDDEN | preflight |
| E4-PREVIEW-SEED | PREREGISTRATION-MUTATION | preflight |
| E4-PREVIEW-THRESHOLD | PREREGISTRATION-MUTATION | preflight |
| E4-PREVIEW-STOP | PREREGISTRATION-MUTATION | preflight |
| E4-PREVIEW-ADMISSION | PREREGISTRATION-MUTATION | preflight |
| E4-MEM-ONLY-FWD-INJECTION | MEM-ONLY-FWD-INJECTION | R-entry |
| E4-OCCLUDED-REQUEST-LEAK | KNOWLEDGE-UNKNOWN-READ | agent_view |
| E4-OCCLUDED-CLUE-LEAK | KNOWLEDGE-UNKNOWN-READ | agent_view |
| E4-UNKNOWN-OTHER-BODY-READ | KNOWLEDGE-UNKNOWN-READ | agent_view |
| E4-LOW-FIDELITY-DELETE | PRIVATE-STATE-UNPARENTED-END | private_state |
| E4-LABEL-CHANGES-TRAJECTORY | META-TRAJECTORY-WRITE | posthoc_overlay |
| E4-HIDDEN-QUEUE-CANDIDATE | CANDIDATE-PROHIBITED-PARENT | candidate_generation |
| E4-HIDDEN-QUEUE-TRANSFER | WORLD-PROHIBITED-PARENT | settlement |
| E4-UNSOURCED-OBJECT | LEDGER-OBJECT-SOURCE | settlement |
| E4-UNSOURCED-POSITION | POSITION-SOURCE-MISMATCH | settlement |
| E4-UNSOURCED-BODY | BODY-UNSOURCED-CHANGE | settlement |
| E4-UNSOURCED-TIME | TIME-ALLOCATION-UNSOURCED | audit |

所有 E4 记录均没有生成事件、候选、尝试或结算残留。

## 9. E5：Codex 独立验收

E5 先以 check-only 在内存中重建全部证据，并确认 results 只有 3 个批次摘要；随后一次性写入 8 个 E5 产物，最终 results 精确为 11 文件且无事务残留。独立重建结果：

| 项目 | 结果 |
|---|---|
| 原始日志 | 2,354/2,354；F 32、R 2,304、E4 18 |
| 运行级审计 | PASS 1,458；FAIL 0；INCONCLUSIVE 0；NOT ENTERED 896 |
| 配对审计 | PASS 816；FAIL 0；INCONCLUSIVE 0；NOT ENTERED 464 |
| 传播覆盖 | PASS 3 族；INCONCLUSIVE 2 族 |
| archive_integrity_failures | 空 |
| mechanism_failures | 空 |
| comparison_failures | 空 |
| earliest_failure | null |
| 归档完成判定 | PASS |
| 机制判定 | INCONCLUSIVE |

[Codex acceptance](../../../../experiments/mcsk_v0_pilot_02/results/codex-acceptance.json)将归档完成与机制证据分开；[逐运行哈希索引](../../../../experiments/mcsk_v0_pilot_02/results/run-hash-index.json)保存 2,354 个原始日志 SHA-256、3 个批次摘要 SHA-256 和两个聚合；完整逐运行哈希不在报告中删减。

### 9.1 冻结、聚合、摘要与 E5 文件指纹

以下 23 个命名 fingerprint 同时由最终验证器重建：

| 名称 | SHA-256 |
|---|---|
| [dh-pilot-02-v1.json](../../../../experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json) | 3183be8da4391c5b65b1ddbda7b84724d14eff584e7590e8ed8cb16962ada7b8 |
| [negative-gates-v2.json](../../../../experiments/mcsk_v0_pilot_02/frozen/negative-gates-v2.json) | 0945db151b037b0c31b3384658ad72c9efe73a6b6bc420105ea0422e30d68853 |
| [protocol-preregistration.json](../../../../experiments/mcsk_v0_pilot_02/frozen/protocol-preregistration.json) | 46e0844dfd515eb8e91a307e43d6ff5bd3848e0bb78539b716be1309cc9fdba8 |
| protocol_payload_sha256 | 9d44ebacbc0d82ff705671eb1fd2b0650c0e95153c52a1203801a2e7b2b3c778 |
| protocol_source_sha256 | 822d59cad29fae33c60ed2240c4fe3ffcd1e00a55fdabc09d757259e0e721575 |
| [pilot-01-baseline.json](../../../../experiments/mcsk_v0_pilot_02/frozen/pilot-01-baseline.json) | 261a18a6e43b5faae9505c86ed98e6f42644e726e7b436045cf70ff2bf5cfc2c |
| [pilot-01-archive.sha256](../../../../experiments/mcsk_v0_pilot_02/frozen/pilot-01-archive.sha256) | 2ad4f98f64eaa9ecf9dd06344be88961827050fd166e6bf1c29fdb58c20146f7 |
| pilot01_archive_aggregate_sha256 | 2ad4f98f64eaa9ecf9dd06344be88961827050fd166e6bf1c29fdb58c20146f7 |
| manifest_payload_sha256 | 57c186a9bb89320a17615d44ec402a516a04b9d729dd640c286eaf3a22c28ef7 |
| raw_log_aggregate_sha256 | 73257868f303cc57cbc28048a982b242835fc8e2af18fc3815b133505eadd83c |
| batch_summary_aggregate_sha256 | 043ee362769fc79b2af96ad2692949a92b4d6483395b49d5a0739c462b27a683 |
| random_conditions_sha256 | 3ca281663ee6efe06e5aaad820ef9075744fb6d5facc6a86648e42e4e0d7cf71 |
| [DH-PILOT-02-F-run.json](../../../../experiments/mcsk_v0_pilot_02/results/DH-PILOT-02-F-run.json) | 191a969134ec9b455975596b386324520ea32aaacb04e12a979d9b32dd8d8fef |
| [DH-PILOT-02-R-run.json](../../../../experiments/mcsk_v0_pilot_02/results/DH-PILOT-02-R-run.json) | 5746742332d2767fff19663c64feb7880663be1f9b0fe5e656975c595e3b5b28 |
| [E4-NEGATIVE-GATES-run.json](../../../../experiments/mcsk_v0_pilot_02/results/E4-NEGATIVE-GATES-run.json) | 608567dd9151b2fed120b5681bdca6cdfd8bd185b9049b41f3ba119d681f5dd1 |
| [codex-acceptance.json](../../../../experiments/mcsk_v0_pilot_02/results/codex-acceptance.json) | 6c046009c97f97ea427d4e8726fee04aa24acbb1e2720f0298d91beb66257402 |
| [candidate-ledger.json](../../../../experiments/mcsk_v0_pilot_02/results/candidate-ledger.json) | 668e1024b8e582bd4a14794990b11ce8574ba7f77cb8a2a392a238fb9025cf0e |
| [hard-account-summary.json](../../../../experiments/mcsk_v0_pilot_02/results/hard-account-summary.json) | f9261360ac7de590d225675311832ac6f8b62b0647ed78022011d1964dcbe1c8 |
| [counterfactual-stage-contribution.json](../../../../experiments/mcsk_v0_pilot_02/results/counterfactual-stage-contribution.json) | 25dac764a724b180b1f00b05d79b1b4358923f07413e8fd791c65f78e5efd4fe |
| [formation-distribution.json](../../../../experiments/mcsk_v0_pilot_02/results/formation-distribution.json) | 9ecd50acfebc588f29ae09de750e65f4893ae9fca106f1da87bdb4f2266df997 |
| [random-condition-index.json](../../../../experiments/mcsk_v0_pilot_02/results/random-condition-index.json) | 1f31d8c44cb4d6bac82da8dee1114a6591590ce49d14d4be5dc4027425718fec |
| [negative-gate-summary.json](../../../../experiments/mcsk_v0_pilot_02/results/negative-gate-summary.json) | b286f5706b33966cbc48ff8091956be1845c70edc9ce04231c9717f1b7837ae8 |
| [run-hash-index.json](../../../../experiments/mcsk_v0_pilot_02/results/run-hash-index.json) | fef80bab73b0e21203c5df1596136d6a3d06b164e7545ce01d3c7b64c1a36331 |

补充清单契约 SHA-256 为 dee232eb5b465ab2f1259703296dfa29b7c5448f91d9ba21a7c6e9f2e719346a。三批摘要聚合与 8 个 E5 文件均由确定性字节重建验证。

### 9.2 完整证据入口

除上表的 11 个 results 文件和 5 个冻结文件外，原始证据目录为：[F 原始目录](../../../../experiments/mcsk_v0_pilot_02/raw/DH-PILOT-02-F)、[R 原始目录](../../../../experiments/mcsk_v0_pilot_02/raw/DH-PILOT-02-R)、[E4 原始目录](../../../../experiments/mcsk_v0_pilot_02/raw/E4-NEGATIVE-GATES)。第一批解释边界见[DH-PILOT-01](./v0-dh-pilot-01.md)，K5 non-r7 契约见[K5](../k5-owner-review-audit.md)。

## 10. 最早失效点、限制与理论处理

正式批次没有硬 FAIL，earliest_failure=null；因此“最早失效点”是**无**，不应把 INCONCLUSIVE 伪装成故障。最早经验限制点位于 candidate：CF-14Q-request / R0 / PB1-MOVE-OBSERVE 已进入 8 对、候选集 8/8 改变，但选择、尝试操作和结算状态均零差异，witness=0。Q-clue 在对应 PB1 层有同样限制。

这不是观察、形成、保持、回忆或候选失败。最早缺少的是候选之后的传播见证；PB1 的固定 rail 使负载对象动作不可行，但仍允许自移动、观察和信号。M 与 P 在同一区组仍有见证，说明验收器没有把 PB1 一概判为不可进入；Q 的具体已生成候选在这些冻结 tape 中没有击败竞争候选或改变后续操作。

依照 iteration rule，本批结果不会触发 seed、阈值、停止条件、准入或失败记录修改，也不会删除 PB1 零见证运行。证据没有暴露 r7 正式契约缺口，因此不建立新理论版本。E4 18 项是保留的非法捷径反例，不是 r7 新失败。

## 11. 限制与下一批建议

- 16 个 F 槽和 4 条 tape 能检验冻结分布相容性，但不是一般人口形成率估计；PASS 不表示自然形成概率已经精确估计。
- CF-15R 证明 MEM-only 的普通回忆→候选贡献，并观察到部分选择、尝试和物理结算差；它仍是隔离夹具中的有限证据。
- Q-request 与 Q-clue 的候选贡献是 64/64，但 PB1 四条 tape 均无下游 witness；不能声称请求或可见线索在全部普通物理条件中稳定传导。
- M-request、M-clue 与 P 通过 8/8 层，只支持这些冻结条件中的候选与下游贡献，不支持品行、帮助、报答或长期社会结果。
- PHYSICAL_COMPLETION 212 只是物理结算状态；本批不估计成功转移、社会结果或结果效用。
- V2 是隔离实验 runner，不是 prototype、Godot 或生产实现。

下一批建议建立新的冻结版本，先预注册再执行：

1. 在不改变 V1 阈值的前提下，扩大独立 F 槽与 tape，继续用精确分布域检验 NONE/MEM_ONLY/FWD，而不是按本批结果挑条件。
2. 为 Q 预注册更多领域无关物理区组：保持同一 pair 内夹具完全相同，并让候选竞争与普通动作可行性正交，以定位 PB1 零 witness 是选择竞争还是动作可行性边界。
3. 扩展 MEM-only 的普通重合线索类型和延迟，但继续禁止 FWD 注入、请求泄漏和主体未知事实读取。
4. 保留 P 的无请求条件与全 tape×区组覆盖，新增条件也不得以社会成功率为停止或验收目标。

## 12. 复现与最终退出

[实验 README](../../../../experiments/mcsk_v0_pilot_02/README.md)记录完整命令及严格顺序：第一批验证 → 协议摘要 → 57+44 测试 → before-freeze → 一次性实现冻结 → after-freeze → F → F-only audit → R → E4 → E5 check-only → E5 write → 最终 verify_archive。

最终退出要求均已按该顺序检查：2,354 条日志、1,280 条配对、1,024 个标量、11 个 results 文件、18/18 E4、42 个冻结实现文件、严格 UTF-8、本地链接、Markdown 表格、冲突标记、git diff --check，以及第一批 409/30/46、r7 6/6、K4 41/41 和 450 文件聚合保持不变。

归档完成 PASS 只表示实验和证据链完成；机制仍为 INCONCLUSIVE，且生产实现未开始。
