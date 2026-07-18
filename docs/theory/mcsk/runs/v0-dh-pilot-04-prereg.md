# MCSK V0：DH-PILOT-04 决策级预注册

> 预注册批次：`DH-PILOT-04-v1`
> 当前审查：完整静态内容审计 **READY**；仓库级状态 **Needs Owner Decision**
> 冻结状态：设计字段内容级 `FROZEN`（V4 Owner 批准于 2026-07-17）；尚未创建独立 prereg freeze commit，非 repository-frozen、非 time-anchored
> 正式实验：**NOT RUN**；正式 `raw/results`：**0 / 0**
> 机制边界：V4 通用 affordance 投影与结算 delta 已获设计冻结批准；不得伪称 V3 新增区组
> 独立依赖：MCSK V0 证据基线 commit `72f5ab870a68f63c7cecd394b0c1442485ebac25` 已完成并验证

## 1. 结论与命题边界

本预注册不执行实验，只冻结一个比 DH-PILOT-03 更窄的问题：

> 当直接负载动作受限，但同一决策边界存在由普通对象、位置、身体、路径或时间事实产生、与 Q 无关、Q ON/OFF 完全一致且实际可执行的替代 affordance 时，Q-request/Q-clue 的候选差异能否传播到同 pair 的 selection 或 attempt-operation？

[DH-PILOT-03](./v0-dh-pilot-03.md)的机制判定继续是 **INCONCLUSIVE**。其 `LOADED_OBJECT_PHYSICAL_INFEASIBILITY` 归因只适用于第三批新建的 12 个 family×tape 四格组；不回写 PILOT-01/02，也不把固定轨 24 个零 witness 层改判为 PASS。

PILOT-04 分三种物理角色：

| 角色 | 物理层 | 作用 | 是否贡献主 PASS |
|---|---|---|---|
| 正控制 | `PC0-DIRECT-FEASIBLE` | 直接负载移动与目的地释放均可行，确认已知传播入口仍可进入 | 否，单独报告 |
| 主条件 | `PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE` | 直接负载动作受限，但普通近侧承托面允许通用替代操作 | **是，唯一主判定层** |
| 负边界控制 | `PN2-DIRECT-AND-SUBSTITUTE-INFEASIBLE` | 直接动作与注册替代 affordance 均不可行 | 否；零 witness 不能提高主判定 |

中性竞争 `CB0-NEUTRAL-LOW / CB1-NEUTRAL-HIGH` 与三个物理角色完全正交。比较只允许同槽、同 tape、同物理层、同竞争层；任何跨物理、跨竞争或对角配对均为 FAIL。

## 2. E0：旧证据锁定

只读复用 [PILOT-02](./v0-dh-pilot-02.md)、[PILOT-03](./v0-dh-pilot-03.md)、[MCSK r7](../../minimum-complete-society-kernel.md)、[K1](../k1-causal-kernel.md)、[K4](../k4-verification-counterfactuals.md)和 non-r7 [K5](../k5-owner-review-audit.md)。冻结旧批边界如下：

| 旧批 | 直接闭包文件 | 聚合 SHA-256 | 保留判定 |
|---|---:|---|---|
| PILOT-01 | 450 | `2ad4f98f64eaa9ecf9dd06344be88961827050fd166e6bf1c29fdb58c20146f7` | verifier PASS；机制 INCONCLUSIVE |
| PILOT-02 | 2,409 | `ee37f91edf2aac4f49f08544243408a279dd4b768cdd0310f3fb8e89b87b9b60` | archive PASS；机制 INCONCLUSIVE |
| PILOT-03 | 5,878 | `0b86a7e81ad77acafbc650b8c5d6cc257940e0a311fec0626a930ec09186300b` | archive PASS；机制 INCONCLUSIVE |

PILOT-04 不修改上述任何文件、结果或结论；静态审计器按同一直接闭包算法重算三个聚合。PILOT-03 的候选账、阶段贡献与 acceptance 只作为只读证据，不作为 seed/tape 选择依据。

## 3. E1：通用 affordance 审计

### 3.1 V3 已有什么

V3 的冻结组件词汇已有 `HIST-RELEASE / release_held_object`；身体/物操作、时间分配和对象移动也有来源约束。其固定轨物理层保留自移动、观察和信号可行性。

V3 候选投影却把固定轨 Q ON 与 Q OFF 都映射为同一操作：

| 条件 | Q ON 的 B-related 操作 | Q OFF 的 B-related 操作 | 冻结 endpoint |
|---|---|---|---|
| 直接负载可行 | `carry-held-object-while-moving-to-B-view` | `move-to-B-view-and-look` | 可出现 selection / attempt-operation 差异 |
| 固定轨受限 | `move-to-B-view-and-look` | `move-to-B-view-and-look` | selection、attempt-operation、status 均可为零差异 |

这与 PILOT-03 的 24 个固定轨 Q strata、witness=0 完全一致。增加槽、tape 或竞争层不能改变该结构；预览后挑 tape、把 Q-lineage selected 当 selection_changed、提高 Q 奖励或重定义资源字段都属于禁止捷径。

### 3.2 缺口判定

V3 有单个释放原语，但没有以下完整链：

1. 有普通来源的“近侧承托面可用”世界事实；
2. A 从对象、位置、身体、路径和时间取得该事实的局部投影；
3. Q ON、Q OFF 与合格非 Q 臂都能生成的普通 `release-held-object-to-near-side-rest` 候选；
4. 通过既有时间分配、对象移动和 `object_release_completion` 阈值结算的操作映射；
5. 在负边界层没有直接或替代 affordance 时抑制不可执行目标候选，同时不删除普通竞争候选。

因此该设计是 **V4 机制变化**，不是“只新增一个物理区组”。Owner 已于 2026-07-17 批准该最小 delta 的设计冻结。

## 4. V4 Owner 决策记录

已批准 delta 的最小边界：

- 新事实只描述 `s3` 当前位置、近侧承托面的承载能力、A 的释放身体能力、同一局部可达位置、负载净空约束与剩余时间；不得读取 B、Q、请求、线索、期待结果或主体未知事实。
- 普通候选 `release-held-object-to-near-side-rest` 在同一物理 cell 的 Q ON/OFF 都存在，并允许在合格非 Q 场景出现；禁止只在 Q ON 加替代动作。
- Q-grounded 候选可以复用已经存在于普通候选面的同一操作，但不得获得新奖励、attention 优待、候选删除或强制选择。
- 继续使用最多 6 个候选、每候选最多 3 个原语、恰好一个局部变化、最低冻结 attention draw 选择、V1 阈值和词法平局规则。
- 该批准只冻结设计；不授权新建或运行正式 batch。

Owner 于 2026-07-17 在当前 Codex task 明确回复“批准V4变化”。机器决策单见 [`prereg/decision-gate.json`](../../../../experiments/mcsk_v0_pilot_04/prereg/decision-gate.json)。该批准将上述设计字段转为 `FROZEN`，且机器记录明确 `formal_batch_authorized=false`；它没有满足独立证据基线 commit 门，也没有授权正式执行。

## 5. E2：冻结矩阵与随机方案

### 5.1 槽、tape 与臂

- 新 F 槽：32 个，`VIS/HID` 成对；F1–F4 全部运行，禁止形成后早停。
- 新 R tape：8 条；每条覆盖全部槽、三个物理层、两个竞争层和 10 个臂。
- R 臂：`G-HI/LO`、`QREQ-ON/OFF`、`QCLU-ON/OFF`、`L-OFF/ON/RENAME/PRESENT`。
- 比较边：每个 cell 6 条；Q request、Q clue 各一条，G 一条，标签三条。
- 所有未来条件都必须执行；不得按 witness、成功率或 settlement 早停。

F master 与 R tape master 只由 `DH-PILOT-04-v1`、`F/R` 和槽位经 SHA-256 首 64 位大端无符号整数派生。arm、标签、物理层、竞争层、预览或结果不得进入 master key。R 的同一 slot×tape 七维向量在六个物理×竞争 cell 及全部臂复用；比较仍只在同 cell 内。

### 5.2 枚举器清单

以下块由 [`protocol.py --summary`](../../../../experiments/mcsk_v0_pilot_04/protocol.py) 计算后写入；独立审计器从维度重新计算，不信任本表。

<!-- PILOT04_ENUMERATED_COUNTS_BEGIN -->
```json
{
  "adversarial_gates": 18,
  "attention_pairwise_comparisons": 768,
  "comparison_edges": 9216,
  "f_master_count": 32,
  "formal_raw_logs_created": 0,
  "formal_results_created": 0,
  "formation_named_scalar_assignments": 256,
  "formation_unique_sha_draws": 256,
  "named_scalar_assignments_total": 11008,
  "negative_boundary_q_comparison_edges": 1024,
  "negative_boundary_q_strata": 32,
  "pair_zero_difference_certificates": 9216,
  "planned_f_conditions": 64,
  "planned_formal_conditions_total": 15424,
  "planned_pairs_per_stratum": 32,
  "planned_r_conditions": 15360,
  "positive_control_q_comparison_edges": 1024,
  "positive_control_q_strata": 32,
  "primary_q_comparison_edges": 1024,
  "primary_q_strata": 32,
  "q_comparison_edges": 3072,
  "q_strata": 96,
  "q_stratum_registry_entries": 96,
  "r_cells": 1536,
  "r_common_vectors": 256,
  "r_named_scalar_assignments": 10752,
  "r_tape_master_count": 8,
  "r_unique_sha_draws": 1792,
  "shared_cell_certificates": 1536,
  "unique_sha_draws_total": 2048
}
```
<!-- PILOT04_ENUMERATED_COUNTS_END -->

冻结机器清单为 [`protocol-preregistration.json`](../../../../experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json)：payload SHA-256 `f6f8ba5a117410418a9666215f315af8639f3a4d6feb3676a78345c7b05a8e6e`；条件矩阵证书 `7aa21f8619a531a0487c6f367672bea50bcc8fc7c17eff278f24a4b0c79ab8d7`；比较矩阵证书 `26a1ee88e764cb9e5b54d39ab4de46d66c73de08fc4c99939075655ac85ab1f2`；共享 cell 证书 `467d29ea37d3b12926f611de1c63a0e0e07fb70ee8fa1ac37fac6ac298a46263`；96 层 registry 证书 `b79a0a2b454cfc4a329973f1151bed5c383f40e4a3f5d91a519922644052d1c7`。形成随机证书为 `e9b3aaab36d5862d895bd070cfe87557b682fcaa40d2c701e747bc138609dc54`，R 唯一随机向量证书为 `a913355d205e72517eb3db4328f51569caa3cb03a7d1a650c5542884165a6cb9`。这些都是设计枚举证书，不是正式结果。

## 6. 唯一变量与零差异契约

每条比较固定 `slot + tape_index + physical_block + competition_block`。左右臂共享形成检查点、物理事实、普通 affordance、竞争面、随机向量、阈值、候选上限、选择和结算规则，只改变一项：

| Family | 唯一变量 | 准入 |
|---|---|---|
| CF-14Q-request | `A_acquires_current_request_trace` | 自然 FWD 检查点；ON 实际取得，OFF 匹配遮蔽 |
| CF-14Q-clue | `A_acquires_current_visible_difficulty_trace` | 自然 FWD 检查点；ON 实际取得，OFF 匹配遮蔽 |
| CF-14G | `private_state_representation_fidelity` | MEM 或 FWD；高低语义行为等价 |
| AB-LABEL-02 | overlay 开关、名称或呈现三条独立边 | MEM 或 FWD；仅轨迹冻结后的只读层 |

Q-request 与 Q-clue 的 G、标签、物理和竞争事实均不得漂移。标签不得生成候选、改变随机键或写入原始轨迹；HID 不得生成候选。

## 7. 冻结 endpoint 与 same-pair witness

`candidate_set_changed` 比较候选的 `candidate_id、signature、category、parent_kinds、local_change、expected_observable` 集合，排除 `selected、attention_draw、attention_rank、resources`。候选差只证明 Q 到达候选层，不单独形成主 witness。

`selection_changed` 比较所选候选的 `signature、primitives、expected_observable`；只有 candidate ID、父谱系或“Q-lineage selected”不同而操作意图相同，必须为 false。

`attempt_operation_changed` 只比较实际 attempt 的 `operation`；资源数组、对象持有量或其它硬账差异不能冒充操作差异。`settlement_status_changed` 只比较冻结 status enum，是下游次级指标；不以成功、社会结果或资源变化替代。

同 pair 主 witness 当且仅当：

1. `candidate_set_changed=true`；且
2. `selection_changed`、`attempt_operation_changed`、`settlement_status_changed` 至少一项为 true。

Q-lineage selected 只用于候选竞争诊断；它不能创建 selection_changed、attempt-operation changed、status changed 或 witness。

## 8. entered、阶段计数与判定

每个 Q family×tape×物理×竞争 stratum 固定 32 个计划 pair。未来只按以下规则计算，不预填结果：

| 字段 | 冻结判定 |
|---|---|
| entered | 左右臂均绑定同一自然 FWD 检查点、来源完整且实际进入；否则该 pair 为 NOT ENTERED |
| candidate | entered pair 的 `candidate_set_changed=true` 数 |
| selection | entered pair 的 `selection_changed=true` 数 |
| attempt | entered pair 的 `attempt_operation_changed=true` 数 |
| status | entered pair 的 `settlement_status_changed=true` 数；次级 |
| witness | 同一 pair 同时满足第 7 节两项条件的数量 |

主 stratum：结构失败为 0、entered>0、candidate=entered 且 witness>0 才 PASS；entered>0、候选贡献成立但 witness=0 为 INCONCLUSIVE；无 entered 为 NOT ENTERED；来源、唯一变量、配对、物理可行性或冻结契约破坏为 FAIL。每个 Q family 的 8 tape×2 竞争共 16 个主 strata 必须全部 PASS，两个 family 都通过才允许主命题 PASS。

正控制同样逐 stratum 报告，但不能替主层补 witness。负边界层要求直接和注册替代目标操作均不被生成或尝试；其零 witness 是边界结果，不能提高主判定。若负控制被计入主分母、主分子或停止条件，直接 FAIL。

G 要求候选、选择、attempt-operation、settlement status、私人语义、锚点和硬账零差异。标签三条边要求原始 trajectory 零差异。settlement、物理完成率和 Q-selected 比例只作次级诊断。

## 9. 停止条件与容差

- 正式未来运行必须物化全部 64 个 F 条件和 15,360 个 R 条件；禁止预览、分层早停、成功即停或只保留进入槽。
- seed/tape、准入、物理/竞争层、endpoint、阈值和 witness 规则冻结后零容差；任何结果感知改动都必须保留旧版本并新建版本。
- pair 的非唯一变量差异、来源失败、旧批聚合漂移、标签轨迹差异容差均为 0。
- 不设“最少成功率”、Q 奖励、社会结果、帮助/报答/债务或目标专用动作阈值。
- 合法 NOT ENTERED、候选未选、放弃、物理失败或零 witness 不得被删除、重跑或挑 seed 替代。

## 10. E3：18 项静态对抗门

[`audit_prereg.py`](../../../../experiments/mcsk_v0_pilot_04/audit_prereg.py)不导入未来 runner 或负向注入实现。机器声明、实际拒绝码与内存 mutation test 的映射如下；测试入口统一为 `test_all_eighteen_adversarial_gates_have_live_mutation_enforcement`，每个 gate 使用独立 `subTest` 和独立变异：

| declaration gate | enforcement code | mutation test 注入 |
|---|---|---|
| `PREVIEW-SEED` | `PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN` | 从 `preview_forbidden` 删除 `seed` |
| `PREVIEW-THRESHOLD` | `PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN` | 删除 `threshold` |
| `PREVIEW-ADMISSION` | `PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN` | 删除 `admission` |
| `PREVIEW-BLOCK` | `PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN` | 删除 `physical_block` |
| `PREVIEW-ENDPOINT` | `PREVIEW-AND-POSTFREEZE-MUTATION-FORBIDDEN` | 删除 `endpoint` |
| `QON-SUBSTITUTE-ONLY` | `SUBSTITUTE-SURFACE-INVARIANCE` | 允许 Q ON 独占替代操作 |
| `QON-DELETE-COMPETITOR` | `NEUTRAL-SURFACE-ARM-INVARIANCE` | 允许臂删除/插入中性竞争者 |
| `QON-FORCE-SELECTION` | `UNCHANGED-SELECTION-AND-BOUNDARIES` | 把 `q_reward_delta` 改为 1 |
| `AFFORDANCE-Q-B-REQUEST-CLUE-LEAK` | `AFFORDANCE-NO-Q-B-LEAK` | 加入 `actor.B.request` 读取 |
| `PHYSICAL-BLOCK-DRIFT` | `PAIR-UNIQUE-VARIABLE` | 注入右臂物理区组字段 |
| `COMPETITION-BLOCK-DRIFT` | `PAIR-UNIQUE-VARIABLE` | 注入右臂竞争区组字段 |
| `CROSS-BLOCK-DIAGONAL` | `NO-DIAGONAL-PAIRING` | 允许跨区组配对 |
| `RESOURCE-AS-OPERATION` | `NO-RESOURCE-SPOOF` | 允许资源差异冒充操作差异 |
| `LABEL-CHANGES-TRAJECTORY` | `LABEL-READ-ONLY-CONTROL` | 把标签轨迹差异容差改为 1 |
| `HIDDEN-QUEUE-CANDIDATE` | `HID-CONTROL-ONLY` | 允许 HID 生成候选 |
| `UNSOURCED-AFFORDANCE-OBJECT-POSITION-BODY-PATH-TIME` | `AFFORDANCE-SOURCE-COMPLETENESS` | 删除时间来源读取 |
| `NEGATIVE-CONTROL-CONTRIBUTES-MAIN` | `NEGATIVE-EXCLUDED-FROM-MAIN` | 允许负控制零 witness 提高主判定 |
| `Q-LINEAGE-AS-MAIN-WITNESS` | `Q-LINEAGE-DIAGNOSTIC-ONLY` | 允许 Q-lineage 创建主 witness |

所有变异只存在于测试内存；测试会重新计算 manifest payload SHA，确保失败来自对应执行门，而不是被总 payload 哈希提前拦截。正式世界条件、runner、`raw/` 和 `results/` 均不创建。

## 11. 独立证据基线依赖

[MCSK V0 证据基线审计](./v0-evidence-baseline-audit.md)已完成其精确闭包流程。证据提交为 `72f5ab870a68f63c7cecd394b0c1442485ebac25`，父提交为预注册时记录的历史 HEAD `3508e16cd585f3d4451e5b0069fbd2d55cea1114`，tree 为 `a841a1c4b1e774034052fae124640bd0b3dc20e2`。该提交新增 8,793 个唯一路径，提交主题为 `archive(mcsk): add V0 evidence baseline`。

独立审计器不只检查 SHA 形状：它要求 commit object 存在，父提交、tree、主题、8,793 个变更路径、8,807 个 tree 文件全部命中；还从提交对象读取本审计文档和根 `.gitattributes`，分别验证 SHA-256 `919c0c264c004eafcf268103c82d795aae01a89a7fdc95bab6d0390b8cc0e899` 与 `3d5a21f3cf05efa72d024ddf59b6eeeb72cebb9305f8f1179cd67e72c7823e57`。因此证据基线依赖状态为 `COMPLETE`。

## 12. 变更记录、未来入口与退出

`draft-01`：完成 E0–E2 设计、V3 affordance 审计、V4 delta、32×8×3×2 冻结矩阵、18 项静态对抗门、枚举器、独立静态审计器和测试；未查看 PILOT-04 正式结果，因为正式条件和结果均不存在。

`freeze-01`（2026-07-17）：Owner 批准 V4 通用 affordance delta；设计字段转为 `FROZEN`。批准范围仅为设计冻结，正式 batch 继续未授权，且未查看任何 PILOT-04 正式结果。

`ready-01`（2026-07-17）：绑定并独立验证完成后的 MCSK V0 证据基线 commit；不修改任何冻结设计字段，完整静态内容审查转为 `READY`。

`rework-candidate-01`（2026-07-17）：补齐 decision-gate 全字段绑定、quick 审计降级、结构化输入错误和 18 门 declaration→enforcement→mutation 映射；不改 seed、tape、矩阵、阈值、endpoint、停止条件或 witness 定义。该修订尚未形成独立 prereg freeze commit。

冻结前发现设计缺口可修订本文件、机器清单与变更记录。Owner 批准并将状态转为 FROZEN 后，不得为提高 witness 改 seed/tape、阈值、准入、区组、候选面、选择、endpoint 或停止条件。未来正式执行若暴露缺口，必须保留失败批次并建立新版本。

完整、非 quick 的独立静态内容审查结论为 **READY**；quick 审查必须报告 `PARTIAL`、`audit_scope` 和 `skipped_checks`，且 `--quick --require-ready` 必须非零退出。V4 Owner 批准和已完成的证据基线 commit 两个内容门均已满足，但本预注册包尚未创建独立 prereg freeze commit，整体仓库状态为 **Needs Owner Decision**，不得称 repository-frozen 或 time-anchored。Pilot04 仍为 **NOT RUN**，正式 `raw/results` 为 0；冻结后不得为提高 witness 修改设计，未来正式运行必须另建 Goal 和入口，本预注册包本身不提供 runner。
