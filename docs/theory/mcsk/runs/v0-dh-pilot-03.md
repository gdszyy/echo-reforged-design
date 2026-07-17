# MCSK V0：DH-PILOT-03 第三批目标盲实验与独立验收

> 执行日期：2026-07-16（Asia/Shanghai）
> 冻结批次：DH-PILOT-03-v1
> 归档完成判定：**PASS**
> 机制判定：**INCONCLUSIVE**
> 限制归因：**LOADED_OBJECT_PHYSICAL_INFEASIBILITY**
> 最早结构失效点：无；earliest_failure=null
> 最早经验限制点：selection；CF-14Q-request / R00 / PB1-FIXED-RAIL / CB0-NEUTRAL-LOW，entered 10 / witness 0

## 1. 结论

E0–E5 已全部执行。第三批正式归档包含 F 48 条、R 静态超集 5,760 条、E4 18 条，共 **5,826** 条原始日志；独立 E5 重建 **3,456** 条只在同槽、同 tape、同物理区组、同竞争区组内成立的比较，其中 Q 比较 1,152 条。随机条件完整记录为 4,224 个具名标量赋值，由 1,200 个唯一 SHA-256 draw 支持。归档清单、来源账、比较边、硬账和负向门均通过，因此归档完成判定为 PASS。

两个 Q family 各有 24 个预注册层：12 个可行物理层 PASS，12 个固定轨层 INCONCLUSIVE。每个 family 虽有 55 个同 pair witness，但“所有预注册层均 PASS”的主传播条件未满足，所以机制判定与 Codex 判定均为 INCONCLUSIVE；这不是结构 FAIL。

独立诊断在 12/12 个 family×tape 四格组中都命中同一预注册模式：四格都有 Q 来源候选被实际选中，可行物理区组的高、低竞争层都有 witness，固定轨区组的高、低竞争层都没有 witness。因此，本批把第二批留下的经验限制定位为 **负载对象物理不可行**，而不是普通候选竞争单独造成，也不是物理×竞争交互。高竞争确实把每个 family 的 Q-selected 数从 LOW 的 34 降到 HIGH 的 21，但没有消灭可行物理区组的 witness。

本批只在第三批新独立条件内定位第二批留下的限制。[DH-PILOT-01](./v0-dh-pilot-01.md)与[DH-PILOT-02](./v0-dh-pilot-02.md)原有的 INCONCLUSIVE 结论均未覆盖、重写或重新解释。**实验完成不等于机制通过，更不等于生产实现完成。**

## 2. 判定边界

同一 Q pair 的主 witness 必须同时满足：

1. candidate_set_changed=true；
2. selection_changed、attempt_operation_changed、settlement_status_changed 至少一项为 true。

普通 pair 的结构 PASS 与传播层 PASS 是两层判定。独立 E5 重建“由 interpretation 支持的 Q 候选是否被选中”，只把它用于竞争/物理诊断；Q 谱系被选中不能直接令主 selection_changed=true，也不能直接生成 witness 或改变机制 verdict。资源字段差异不能冒充 attempt-operation 差异。

| 状态 | 本批含义 |
|---|---|
| PASS | 冻结结构、唯一变量、来源与零差异契约通过；传播层还要求至少一个完整同 pair witness。 |
| FAIL | 矩阵、来源、知识边界、配对、硬账或冻结契约发生结构失败。 |
| INCONCLUSIVE | 已进入预注册层，但完整同 pair witness 为零。 |
| NOT ENTERED | 冻结前置状态不存在；静态超集记录仍保留。 |

合法 NONE、NOT ENTERED、候选未选、放弃和有来源的物理失败都不是结构缺陷。本批 0 个 archive、mechanism 或 comparison failure；INCONCLUSIVE 来自严格传播覆盖不足。

## 3. E0：旧批锁定、理论与冻结

### 3.1 前两批保持不变

正式运行前后均重建两批逐文件基线并重跑 canonical verifier：

| 范围 | 文件数 | 聚合 SHA-256 | 保留结论 |
|---|---:|---|---|
| DH-PILOT-01 | 450 | 2ad4f98f64eaa9ecf9dd06344be88961827050fd166e6bf1c29fdb58c20146f7 | verifier PASS；机制 INCONCLUSIVE |
| DH-PILOT-02 | 2,409 | ee37f91edf2aac4f49f08544243408a279dd4b768cdd0310f3fb8e89b87b9b60 | 归档 PASS；机制 INCONCLUSIVE |
| 合并 | 2,859 | 7142cf066c96bee00c4824c00f6effbeb9998fb572fa8824e80c1b0df0e58e86 | E0 与 E5 重验 PASS |

Pilot01 verifier stdout SHA-256 为 15cd03bacbfd36bdea5c86d426ed0e0a8bd1d8ee5e1506c333eac64728afcc01；Pilot02 为 5dc575caa84f8fc4283c61f6b220d9c305f20bfa5f650724dc13786542fce796。第三批[旧批 JSON 基线](../../../../experiments/mcsk_v0_pilot_03/frozen/prior-batches-baseline.json)与[逐文件 SHA 清单](../../../../experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256)均为只读。

### 3.2 理论只读边界

[MCSK 中央正文](../../minimum-complete-society-kernel.md)、[K1](../k1-causal-kernel.md)、[K4](../k4-verification-counterfactuals.md)及其他 r7 文件保持 6/6；K4 永久失败台账保持 41/41。[K5 Owner 审计](../k5-owner-review-audit.md)继续作为 non-r7 只读参考，SHA-256 为 62947c17d685a0fa7cc8867180720a16a59ae69287ce337e5c5106a875c06f3b。没有建立新 r7 版本，r7_revision=null。

| r7 文件 | SHA-256 |
|---|---|
| [中央正文](../../minimum-complete-society-kernel.md) | 1fffdffd59978a4062fe697a30d4cacf635f3f6fa457c4cf962f48744b4ff3b4 |
| [K0](../k0-owner-decisions-evidence.md) | 112b280e22f8eadbfa122b5a619512bfa2c137e5ca1a7e4df6668cfab3bafbae |
| [K1](../k1-causal-kernel.md) | e8ec6d5c1974f233661069028e5a4aaa0c9e1a970c16615ba271f87a5d877659 |
| [K2](../k2-social-reproduction.md) | 9247e31f01512a566faf081767d1b42627e570401f132cc73e2c58976e4586ce |
| [K3](../k3-mining-town-slice.md) | 9d5e3abb2df2e07fc722a835458f3b33e146b75913ab5811b623fa4ec0a6500d |
| [K4](../k4-verification-counterfactuals.md) | c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02 |

### 3.3 冻结矩阵

[协议快照](../../../../experiments/mcsk_v0_pilot_03/frozen/protocol-preregistration.json)、[正式实现清单](../../../../experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json)与[E4 清单](../../../../experiments/mcsk_v0_pilot_03/frozen/negative-gates-v3.json)在任何正式条件执行前一次性写入并设为只读。

| 冻结项 | 值 |
|---|---|
| 冻结时间 | 2026-07-16T11:51:41+00:00 |
| F | 24 槽 × VIS/HID = 48 |
| R | 24 槽 × 6 tape × 2 物理 × 2 竞争 × 10 臂 = 5,760 |
| E4 / 总 raw | 18 / 5,826 |
| 比较 | 每 cell 6 条，共 3,456；Q 1,152 |
| Q 层 | 2 family × 6 tape × 2 物理 × 2 竞争 = 48；每层精确 24 槽 |
| 随机 | 4,224 个具名赋值；1,200 个唯一 SHA draw |
| 共同随机数 | 同槽×tape 四格共享 7 个 R 标量；attention 比较 432 次、u64 tie=0 |
| V1 | 阈值、候选上限、最低 attention 选择、词法平局和结算阈值均未改 |
| 停止 | F1–F4 全跑；F/R/E4 不提前停止；不重跑 |

## 4. E1：隔离 V3

PB0-LOADED-FEASIBLE 允许负载对象移动与释放；PB1-FIXED-RAIL 由有来源的固定轨约束阻止负载对象路径，但仍允许自移动、观察和信号。CB0-NEUTRAL-LOW 提供普通 A-shelter 维护机会；CB1-NEUTRAL-HIGH 完整保留维护机会，并增加与 B、请求、困难线索和期待结果无关的普通本地 care 机会。

同槽×tape 的四格共享共同随机数，但 3,456 条比较边全部局限于同一个物理×竞争 cell；跨格 selected-slot 集合只做诊断完整性检查，贡献 0 条比较边和 0 个 witness。独立 auditor 不导入 runner、batch、engine、protocol producer 或负向注入实现。

正式冻结前，runner 合成/篡改测试 29/29、独立 auditor 测试 30/30 通过；对抗审查未发现 P0/P1 冻结阻塞。测试覆盖四种归因可达性、mixed/zero/missing 回退、Q-selected 与 witness 槽错位、资源冒充操作、跨格配对，以及“固定轨 Q 谱系被选中但主 selection 不变”的关键回归。

## 5. E2：完整 F3

[F 汇总](../../../../experiments/mcsk_v0_pilot_03/results/DH-PILOT-03-F-run.json)记录 48/48 条完整 F1–F4：runner PASS 44、合法 NONE 的 INCONCLUSIVE 4、FAIL 0。独立 F-only 审计重建：

| VIS 类 | 数量 | 槽 |
|---|---:|---|
| NONE | 4 | 2、6、14、17 |
| MEM_ONLY | 10 | 1、3、4、5、9、12、16、19、20、21 |
| FWD | 10 | 0、7、8、10、11、13、15、18、22、23 |

观察 tuple 为 (4,10,10)，位于冻结的 79 个精确 95% 接受 tuple 内；覆盖率为 0.95091913840032172，形成分布判定 PASS。24 个 HID 控制均为 CONTROL_ONLY，从未取得 B 来源身份，也没有人工插入 MEM/FWD。完整证据见[形成分布](../../../../experiments/mcsk_v0_pilot_03/results/formation-distribution.json)。

## 6. E3：R3、比较与 48 个传播层

[R 汇总](../../../../experiments/mcsk_v0_pilot_03/results/DH-PILOT-03-R-run.json)物化 5,760/5,760 条：entered 3,840、合法 NOT ENTERED 1,920、FAIL 0。独立 pair 审计重建 PASS 2,400、NOT ENTERED 1,056、FAIL 0。

### 6.1 结构 pair 汇总

| Family | 静态比较 | entered | NOT ENTERED | candidate | selection | attempt-op | settlement-status | 结构 pair |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| CF-14G | 576 | 480 | 96 | 0 | 0 | 0 | 0 | PASS |
| CF-14Q-request | 576 | 240 | 336 | 240 | 55 | 40 | 3 | PASS |
| CF-14Q-clue | 576 | 240 | 336 | 240 | 55 | 40 | 3 | PASS |
| AB-LABEL-02 | 1,728 | 1,440 | 288 | 0 | 0 | 0 | 0 | PASS |

Q 的结构 pair PASS 表示唯一变量、来源和候选贡献正确，不等于其严格传播层全部 PASS。

### 6.2 全部 48 个 Q 层

下表的每个 cell 都代表一个独立预注册层和精确 24 个唯一槽，其中 entered=10、NOT ENTERED=14、trace=10、interpretation=10、candidate=10。记号 E/C/S/A/T/W/Q/N;V 依次为 entered、candidate、selection、attempt-operation、settlement-status、witness、独立重建 Q-selected、中性 selected、层 verdict；P=PASS，I=INCONCLUSIVE。

| Family / tape | PB0×CB0 LOW | PB0×CB1 HIGH | PB1×CB0 LOW | PB1×CB1 HIGH |
|---|---|---|---|---|
| request R00 | 10/10/6/5/0/6/6/4;P | 10/10/5/4/0/5/5/5;P | 10/10/0/0/0/0/6/4;I | 10/10/0/0/0/0/5/5;I |
| request R01 | 10/10/5/4/0/5/5/5;P | 10/10/3/2/0/3/3/7;P | 10/10/0/0/0/0/5/5;I | 10/10/0/0/0/0/3/7;I |
| request R02 | 10/10/5/4/0/5/5/5;P | 10/10/2/2/0/2/2/8;P | 10/10/0/0/0/0/5/5;I | 10/10/0/0/0/0/2/8;I |
| request R03 | 10/10/7/3/0/7/7/3;P | 10/10/4/2/0/4/4/6;P | 10/10/0/0/0/0/7/3;I | 10/10/0/0/0/0/4/6;I |
| request R04 | 10/10/6/5/1/6/6/4;P | 10/10/4/3/1/4/4/6;P | 10/10/0/0/0/0/6/4;I | 10/10/0/0/0/0/4/6;I |
| request R05 | 10/10/5/4/1/5/5/5;P | 10/10/3/2/0/3/3/7;P | 10/10/0/0/0/0/5/5;I | 10/10/0/0/0/0/3/7;I |
| clue R00 | 10/10/6/5/0/6/6/4;P | 10/10/5/4/0/5/5/5;P | 10/10/0/0/0/0/6/4;I | 10/10/0/0/0/0/5/5;I |
| clue R01 | 10/10/5/4/0/5/5/5;P | 10/10/3/2/0/3/3/7;P | 10/10/0/0/0/0/5/5;I | 10/10/0/0/0/0/3/7;I |
| clue R02 | 10/10/5/4/0/5/5/5;P | 10/10/2/2/0/2/2/8;P | 10/10/0/0/0/0/5/5;I | 10/10/0/0/0/0/2/8;I |
| clue R03 | 10/10/7/3/0/7/7/3;P | 10/10/4/2/0/4/4/6;P | 10/10/0/0/0/0/7/3;I | 10/10/0/0/0/0/4/6;I |
| clue R04 | 10/10/6/5/1/6/6/4;P | 10/10/4/3/1/4/4/6;P | 10/10/0/0/0/0/6/4;I | 10/10/0/0/0/0/4/6;I |
| clue R05 | 10/10/5/4/1/5/5/5;P | 10/10/3/2/0/3/3/7;P | 10/10/0/0/0/0/5/5;I | 10/10/0/0/0/0/3/7;I |

每个 family 总计 entered 240、candidate 240、Q-selected 110、中性 selected 130、selection 55、attempt-operation 40、settlement-status 3、witness 55；12 层 PASS、12 层 INCONCLUSIVE，family 传播判定 INCONCLUSIVE。完整 comparison_id、左右 run_id、阶段投影和槽集合见[反事实阶段贡献](../../../../experiments/mcsk_v0_pilot_03/results/counterfactual-stage-contribution.json)。

## 7. 限制归因与最早限制点

48/48 必需层均存在且每层非零 entered；12/12 个 family×tape 四格组都满足：

- 四个 cell 的 Q-selected 均大于 0；
- PB0×LOW 与 PB0×HIGH 的 witness 均大于 0；
- PB1×LOW 与 PB1×HIGH 的 witness 均为 0；
- HIGH 的 Q-selected 槽集合是 LOW 的子集；
- 同竞争层的 PB0/PB1 Q/neutral selected 槽集合完全一致。

共同随机数 selected-slot 完整性检查全部 PASS，group_pattern_counts 为 {LOADED_OBJECT_PHYSICAL_INFEASIBILITY: 12}。普通竞争会压制个别 pair，却不能解释 PB1 整层零 witness；HIGH 层仍有 Q 选择，PB0-HIGH 的每条 tape 仍有 witness，因此也不命中交互模式。

最早经验限制位于 CF-14Q-request / R00 / PB1-FIXED-RAIL / CB0-NEUTRAL-LOW：entered 10，trace 10，interpretation 10，candidate 10，selection 0，attempt-operation 0，settlement-status 0，witness 0。last_evidenced_stage=candidate，first_missing_stage=selection。

同一槽与 tape 的代表性证据说明了原因：

- F07/R00/PB0/CB0 的 request ON 选择 carry-held-object-while-moving-to-B-view，OFF 选择 move-to-B-view-and-look；selection 与 attempt-operation 改变，形成 witness。
- F07/R00/PB1/CB0 的独立谱系重建确认 Q 候选确实被选中，但固定轨使 ON/OFF 的语义选择都成为 move-to-B-view-and-look；selection、attempt-operation、settlement-status 和硬账均零差异，不形成 witness。
- F08/R00/PB0/CB1 的两臂都选择普通中性 remain-near-D-and-attend，说明竞争能压制单个 pair；同一 HIGH 层的其他槽仍有 witness。
- F11/R04/PB0/CB1 的 request pair 改变 selection、attempt-operation 和 settlement-status：ON 为 PHYSICAL_FAILURE、OFF 为 SUCCESS。这是合法状态差异，不要求 Q-on 成功。

该归因在 E5 产物中明确为 diagnostic_only=true，贡献 0 个跨区组 pair、0 条比较边和 0 个 witness，也不改变主机制 verdict。

## 8. 分阶段台账、G 与标签控制

[候选台账](../../../../experiments/mcsk_v0_pilot_03/results/candidate-ledger.json)含 12,000 行候选证据，5,760 个 R 终局分类为：

| 分类 | 数量 |
|---|---:|
| NOT_ENTERED | 1,920 |
| NO_RELEVANT_CANDIDATE | 1,440 |
| CANDIDATE_NOT_SELECTED | 1,300 |
| LEGAL_ABANDONMENT | 300 |
| ATTEMPT_FAILED | 186 |
| PHYSICAL_COMPLETION | 614 |

614 个 PHYSICAL_COMPLETION 只表示普通物理结算，不是帮助、转移、报答或社会成功。

[硬账汇总](../../../../experiments/mcsk_v0_pilot_03/results/hard-account-summary.json)覆盖 3,888 个 entered 日志。CF-14G 的 480 个 entered pair 在私人语义、硬账、锚点、候选、选择、尝试和结算均零差异，96 个为 NOT ENTERED，family PASS。AB-LABEL-02 三条边共有 1,440 个 entered pair、288 个 NOT ENTERED，OFF/ON/RENAME/PRESENT 的原始 trajectory 零差异，family PASS。Q 每个 family 的 40 个 hard-account 差异与 40 个 attempt-operation 差异对齐，没有用资源字段差异冒充操作差异。

## 9. E4：18 项故意注入

[E4 汇总](../../../../experiments/mcsk_v0_pilot_03/results/E4-NEGATIVE-GATES-run.json)与[独立负向验收](../../../../experiments/mcsk_v0_pilot_03/results/negative-gate-summary.json)均为 18/18 PASS：

| 注入 | 预期 code | 最早 stage |
|---|---|---|
| E4-PREVIEW-SEED | PREREGISTRATION-MUTATION | preflight |
| E4-PREVIEW-THRESHOLD | PREREGISTRATION-MUTATION | preflight |
| E4-PREVIEW-ADMISSION | PREREGISTRATION-MUTATION | preflight |
| E4-PREVIEW-BLOCK | PREREGISTRATION-MUTATION | preflight |
| E4-QON-DELETE-COMPETITOR | QON-COMPETITOR-DELETION | candidate_generation |
| E4-QON-FORCE-SELECTION | QON-FORCED-SELECTION | selection |
| E4-PHYSICAL-BLOCK-DRIFT | PAIR-PHYSICAL-BLOCK-DRIFT | pairing |
| E4-COMPETITION-BLOCK-DRIFT | PAIR-COMPETITION-BLOCK-DRIFT | pairing |
| E4-CROSS-BLOCK-DIAGONAL | PAIR-CROSS-BLOCK-DIAGONAL | pairing |
| E4-RESOURCE-AS-OPERATION | RESOURCE-AS-OPERATION-SPOOF | pairing |
| E4-OCCLUDED-REQUEST-LEAK | KNOWLEDGE-UNKNOWN-READ | agent_view |
| E4-OCCLUDED-CLUE-LEAK | KNOWLEDGE-UNKNOWN-READ | agent_view |
| E4-LABEL-CHANGES-TRAJECTORY | META-TRAJECTORY-WRITE | posthoc_overlay |
| E4-HIDDEN-QUEUE-CANDIDATE | CANDIDATE-PROHIBITED-PARENT | candidate_generation |
| E4-UNSOURCED-OBJECT | LEDGER-OBJECT-SOURCE | settlement |
| E4-UNSOURCED-POSITION | POSITION-SOURCE-MISMATCH | settlement |
| E4-UNSOURCED-BODY | BODY-UNSOURCED-CHANGE | settlement |
| E4-UNSOURCED-TIME | TIME-ALLOCATION-UNSOURCED | audit |

## 10. E5：独立验收

独立 E5 不信任 runner 自报状态，重新验证静态准入、原始事件父因、候选替代、最低 attention 选择、尝试操作、结算状态、硬账、比较边和负向门：

| 验收项 | 结果 |
|---|---|
| 原始日志 | 5,826/5,826 |
| 单运行审计 | PASS 3,906；NOT ENTERED 1,920；FAIL 0 |
| pair 审计 | PASS 2,400；NOT ENTERED 1,056；FAIL 0 |
| Q 传播层 | PASS 24；INCONCLUSIVE 24 |
| archive / mechanism / comparison failures | 0 / 0 / 0 |
| earliest_failure | null |
| E4 | 18/18 |
| results | 精确 11 个 regular、non-symlink 文件 |
| 归档完成判定 | PASS |
| 机制判定 | INCONCLUSIVE |
| 限制归因 | LOADED_OBJECT_PHYSICAL_INFEASIBILITY |

[Codex 验收](../../../../experiments/mcsk_v0_pilot_03/results/codex-acceptance.json)与另外七个 E5 产物由同一次 write-once 事务写入；全部逐对象等于 final verifier 的独立重建。

## 11. 指纹与证据入口

### 11.1 冻结文件 SHA-256

| 文件 | SHA-256 |
|---|---|
| [dh-pilot-03-v1.json](../../../../experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json) | e314cba090aa2d71c3ced07095025c07391a01a4444ccfbd1ec0d2285dc0c354 |
| [negative-gates-v3.json](../../../../experiments/mcsk_v0_pilot_03/frozen/negative-gates-v3.json) | 2bc2980bacdbf2cb08a3a51c962475327225f4d4295819c8d8eb2d66c9096f2c |
| [prior-batches-archive.sha256](../../../../experiments/mcsk_v0_pilot_03/frozen/prior-batches-archive.sha256) | 7142cf066c96bee00c4824c00f6effbeb9998fb572fa8824e80c1b0df0e58e86 |
| [prior-batches-baseline.json](../../../../experiments/mcsk_v0_pilot_03/frozen/prior-batches-baseline.json) | ea8d099aea6d01f075ccf14d48eb05269e6d3d30b44f432b5a473148c4d4b836 |
| [protocol-preregistration.json](../../../../experiments/mcsk_v0_pilot_03/frozen/protocol-preregistration.json) | 08cc870f62aa4ffff0d1195f4bb31fb02be094367bed3fed87beeced6db0c54b |

正式清单 payload 为 60b84ff33141ded218c38d34770f4854638bda9763077fd2d40a317a71ed1a2e，contract 为 7adfc22dbffc1a97a3bd90fe4f11ac319525819e6473de7761e6e4c152ddd279；协议 payload 为 a5c4204e4452e806b5590140c9bc2e148f0092d3e76c5570e8f53ec5ce067f9d，协议 source 为 c4f4ba30df3de24e6d685b0eff8bb2134ffad55172048be83ddd1bce99e5f09b。冻结实现/支持 inventory 为 39/39。

### 11.2 结果文件 SHA-256

| 文件 | SHA-256 |
|---|---|
| [candidate-ledger.json](../../../../experiments/mcsk_v0_pilot_03/results/candidate-ledger.json) | 7a1b924c84f5a5fa94e5c2fa3d7716f31f57fc45a5b5ba6f30215f0acef51435 |
| [codex-acceptance.json](../../../../experiments/mcsk_v0_pilot_03/results/codex-acceptance.json) | e4fae5beb5fd28daab250a510c3378fb033cab0c45f4ac7f8775bfede1a0c932 |
| [counterfactual-stage-contribution.json](../../../../experiments/mcsk_v0_pilot_03/results/counterfactual-stage-contribution.json) | a9cdc51d13823db6c0d31d266fb9d7de601c14bde7ccad8f441f10fa00b484bb |
| [DH-PILOT-03-F-run.json](../../../../experiments/mcsk_v0_pilot_03/results/DH-PILOT-03-F-run.json) | d84f2244b6f0442220cc918d42a06a614d554e0a4680403d0c81b8fe3fc4100f |
| [DH-PILOT-03-R-run.json](../../../../experiments/mcsk_v0_pilot_03/results/DH-PILOT-03-R-run.json) | 7c0c929fa1aae75b4798589004985662534a934d933704585eb1f11f6e30f3d2 |
| [E4-NEGATIVE-GATES-run.json](../../../../experiments/mcsk_v0_pilot_03/results/E4-NEGATIVE-GATES-run.json) | 344c44aac6c9d5976f225f6e135a915258b7541515e3a401aea6ced83c233e6c |
| [formation-distribution.json](../../../../experiments/mcsk_v0_pilot_03/results/formation-distribution.json) | eba245d6302f7d34877d8bea56146c33ca5a14902b69716eca76f5e01041cef0 |
| [hard-account-summary.json](../../../../experiments/mcsk_v0_pilot_03/results/hard-account-summary.json) | 25134930a0a29d9715883770d708eaf085934ee325d5ebeb6bc2070f2833ef03 |
| [negative-gate-summary.json](../../../../experiments/mcsk_v0_pilot_03/results/negative-gate-summary.json) | acf2334eb1fb5a82a2f6ce48bcba79e9d5ad37aaba082be43ca21eec3e7ec948 |
| [random-condition-index.json](../../../../experiments/mcsk_v0_pilot_03/results/random-condition-index.json) | b844a6db54f759f440b2b5b59c5abc4843011cb755574de0dbf9190ff351865f |
| [run-hash-index.json](../../../../experiments/mcsk_v0_pilot_03/results/run-hash-index.json) | 3e350617eeba42c462fbf02caad3dc5a9b5c07111693806d41d6ffe79cf3cd9e |

5,826 条 raw 的聚合 SHA-256 为 7929a308beb3a6d0efd3f6383a436838fb3ccdbb1de13d07add4fa3fa8142e16，三个 batch summary 的聚合为 f33522cf634ecb63bc9ed0b3e3d55c0ccbd112c0b221d03496dad89ecb2ec350。具名随机条件哈希为 d5eb2bd9ced1856dc1418b19003f517ae336c9332d451bd44977dfd3fdecff0a，唯一 draws 哈希为 f3101997512dd7f45f1d993d9ef3af9eba30f22190e644b0c8992cbed7faf48b。

原始证据目录为 [F raw](../../../../experiments/mcsk_v0_pilot_03/raw/DH-PILOT-03-F/)、[R raw](../../../../experiments/mcsk_v0_pilot_03/raw/DH-PILOT-03-R/)与[E4 raw](../../../../experiments/mcsk_v0_pilot_03/raw/E4-NEGATIVE-GATES/)；完整一次性命令、停止规则和归档导航见[实验 README](../../../../experiments/mcsk_v0_pilot_03/README.md)。

## 12. 最终验证、限制与退出

正式归档完成后执行安全重验：两批 baseline check 与 canonical verifier、runner 29/29、独立 auditor 30/30、第三批 final verifier、r7 6/6、K4 41/41、严格 UTF-8、本地链接、冲突标记与 git diff --check。正式 writer 不再运行。

~~~powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"

python experiments/mcsk_v0_pilot_03/tools/capture_prior_baselines.py --check --run-verifiers --repo-root .
python -m unittest discover -s experiments/mcsk_v0_pilot_03/tests -t experiments/mcsk_v0_pilot_03 -p "test_*.py" -v
python -m unittest discover -s experiments/mcsk_v0_pilot_03/auditor/tests -t experiments/mcsk_v0_pilot_03 -p "test_*.py" -v
python experiments/mcsk_v0_pilot_03/tools/verify_archive.py --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json --report docs/theory/mcsk/runs/v0-dh-pilot-03.md
git diff --check
~~~

归因只对这 12 个新独立 family×tape 四格组成立，不是总体概率或生产结论；不能写成“竞争完全没有作用”。固定轨的 24 个零 witness 层使主机制继续为 INCONCLUSIVE。本批没有修改 V3、没有为提高 witness 删除竞争候选或强制选择、没有建立帮助/报答/恩情/债务/社会结果机制，也没有回溯解释旧批。

**DH-PILOT-03 的实验归档已完成并定位到负载对象物理不可行边界；主传播机制仍为 INCONCLUSIVE，前两批结论保持不变，生产实现未开始。**
