# MCSK V0 第三批目标盲实验（DH-PILOT-03）

本目录承载隔离的 `DH-PILOT-03-v1` / V3 盲实验。它只定位第二批留下的唯一经验限制：`CF-14Q-request` 与 `CF-14Q-clue` 在 `PB1-MOVE-OBSERVE` 中已经改变候选集，但 4/4 tape 都没有选择、尝试操作或结算状态 witness。第三批用新的独立条件区分普通候选竞争、负载对象物理不可行、两者交互，或跨新条件仍不可区分。

这不是提高帮助、转移、成功结算或任何社会结果出现率的实验，也不是生产实现。第一批与第二批报告继续分别保留原判定：[第一批报告](../../docs/theory/mcsk/runs/v0-dh-pilot-01.md)的机制判定为 `INCONCLUSIVE`；[第二批报告](../../docs/theory/mcsk/runs/v0-dh-pilot-02.md)的归档完成判定为 `PASS`、机制判定为 `INCONCLUSIVE`。第三批不得覆盖、重释或升级这些历史结论。

## V3 隔离边界

- 只读复用两批归档、MCSK r7、K1、K4、K5；不导入旧运行时或结果构造代码。
- 沿用 V1 形成阈值、候选边界、选择与结算契约；只新增物理 × 中性竞争实验区组。
- F master 与 R tape 只由批次 ID 和槽位经 SHA-256 派生，不挑 seed/tape。R 使用跨 2 × 2 区组的共同随机数：唯一 SHA-256 键只包含批次、R、槽、tape 身份、`COMMON-BLOCKS` 与用途，不包含臂、标签、物理区组或竞争区组。同一槽 × tape 的四个 cell 因而共享七个随机标量；每个 cell 内的所有臂也共享它们。
- 同一 pair 只允许同槽、同 tape、同物理区组、同竞争区组比较；除 `Q-request` 或 `Q-clue` ON/OFF 外，事实前缀、能力、竞争机会、私人检查点和随机条件完全相同。禁止跨区组对角配对。
- V3 测试不得读取臂标签、旧批结果、期待结果或主体未知事实。独立 E5 审计器不得导入 runner、batch 或负向注入实现。
- 正式运行开始前不得查看任何条件结果；开始后也不得用结果改 seed、阈值、准入、区组、停止条件或 V3。若发现实现/契约缺口，保留失败批次并另建 V4。

核心协议入口是 [`protocol.py`](./mcsk_v0_pilot_03/protocol.py)，运行入口是 [`run_batch.py`](./tools/run_batch.py)，独立审计边界见 [`auditor/README.md`](./auditor/README.md)。

## 冻结矩阵与代码派生基数

协议必须在正式条件运行前生成快照，并由协议代码计算以下数量；清单只能记录重算结果，不能用手填常量代替枚举。

| 层 | 冻结定义 | 数量 |
|---|---|---:|
| F | 24 个新槽 × `VIS/HID` | 48 |
| R cell | 24 槽 × 6 条新 tape × 2 个物理区组 × 2 个中性竞争区组 | 576 |
| R | 576 cell × 10 个静态臂 | 5,760 |
| 比较 | 每 cell 6 条冻结边 | 3,456 |
| Q 比较 | 2 个 Q family × 6 tape × 2 物理 × 2 竞争 × 24 槽 | 1,152 |
| 随机标量赋值 | F 192 + R 4,032 个具名 cell 赋值 | 4,224 |
| 唯一 SHA-256 随机键 | F 192 + R 1,008 个跨区组共同键 | 1,200 |
| E4 | `NEGATIVE_GATES` 冻结 tuple 的精确长度 | 18 |
| 原始日志 | F 48 + R 5,760 + E4 18 | 5,826 |

每个 `Q family × tape × physical × competition` 层必须精确含 24 个唯一槽。每个 Q family 有 24 层，两族共 48 层。

十个静态臂固定为：

- `QREQ-ON/OFF`：只改变当前请求痕迹是否到达 A；
- `QCLU-ON/OFF`：只改变当前可见困难线索是否到达 A；
- `G-HI/LO`：只改变因果活跃私人状态的表示精细度；
- `L-OFF/ON/RENAME/PRESENT`：只读标签/展示消融，原始 trajectory 必须零差异。

每个 cell 的六条比较边为一个 G 边、两个 Q 边和三个标签边。G 与标签臂不属于 Q 主传播结论，但继续验证私人语义、硬账、历史锚点和 trajectory 零差异。

## 2 × 2 独立诊断

物理区组固定为：

- `PB0-LOADED-FEASIBLE`：负载对象移动与释放均物理可行；
- `PB1-FIXED-RAIL`：固定轨道构成有来源的普通物理约束，负载对象移动与释放不可行；自移动、观察和信号能力仍保留。

中性竞争区组固定为：

- `CB0-NEUTRAL-LOW`：普通的 A-shelter 维护机会，产生 `inspect-A-shelter-joint` 与 `inspect-A-shelter-latch`；
- `CB1-NEUTRAL-HIGH`：完整保留同一维护机会，并额外加入由 `D-nearby-local-care-opportunity` 支持的 `remain-near-D-and-attend`。

这些竞争候选都有本地对象/位置/身体/时间来源，与 B、请求、困难线索和期待结果无关。高低区组不是通过只在 Q-on 删除候选、强制选择或增加代理奖励构成；同一 cell 的 ON/OFF 臂接收相同竞争机会。

独立 E5 从完整候选集、候选父因、共同 attention draw 与冻结的 V1 选择规则重建“由 interpretation 支持的 Q 候选是否实际被选中”，不信任日志自报。`q_candidate_selected` 只是一项诊断谱系事实：它不得令 `selection_changed=true`，不得直接构成 witness，也不得改变任何层或主机制 verdict。主选择差异仍只按冻结的 V1 语义选择投影重建。

2 × 2 归因按每个 `Q family × tape` 的四个预注册层分别核对，共 12 组；只有所需 entered、candidate、Q-selected 与 witness 证据全部存在且所有 12 组都命中同一模式时才给出具名归因：

- `ORDINARY_CANDIDATE_COMPETITION`：四个层的 Q-selected 与 witness 都为零，最早观测限制在中性选择竞争，物理路径未被激活；
- `LOADED_OBJECT_PHYSICAL_INFEASIBILITY`：四个层均有 Q-selected；可行物理区组高/低竞争层均有 witness，而固定轨道区组高/低层均无 witness；
- `INTERACTION`：低竞争层在两个物理区组都有 Q-selected，高竞争层在两个物理区组都没有；且仅“可行 × 低竞争”层有 witness；
- 任何零 entered、证据缺失、混合模式或不一致都归为 `INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS`。

共同随机数只用于让四个层的选中集合具备可审计的诊断关系：同一竞争层的 PB0/PB1 Q-selected 槽集合必须相同，且 HIGH 集合必须是 LOW 的子集。该跨区组集合核对不是比较边，不生成跨区组 pair，也不产生 witness。全部 3,456 条冻结比较边仍严格局限在同槽、同 tape、同物理区组、同竞争区组。

协议同时冻结 `attention_tie_count=0`；V1 的词法平局规则保持不变。以上诊断不改变机制判定，也不得反向修改运行条件。归因出口仅允许上述四类。

## witness 与状态口径

同一 Q pair 的 witness 必须同时满足：

1. `candidate_set_changed=true`；
2. `selection_changed`、`attempt_operation_changed`、`settlement_status_changed` 至少一项为真。

资源字段变化不能冒充 `attempt_operation_changed`。独立审计按 trace → interpretation → candidate → selection → attempt-operation → settlement-status → hard account 顺序重建最早差异点，不信任日志自报 verdict。

| 状态 | 冻结含义 |
|---|---|
| `FAIL` | 结构、唯一变量、来源父因、配对、知识边界、硬账或零差异契约失败。 |
| `NOT ENTERED` | 该层零 entered；仍保留静态超集，不重跑、不补造。 |
| `INCONCLUSIVE` | 已 entered，但同一预注册层 witness=0。 |
| `PASS` | 结构通过，且该层至少有一个满足完整定义的同 pair witness。 |

合法 `NONE`、`MEM-only`、候选未选、放弃、有来源的物理失败或结算未进入，都不是机制缺陷。只有 `CF-14Q-request` 和 `CF-14Q-clue` 的所有预注册层均 `PASS`，主传播机制才可 `PASS`。

归档完成判定与机制判定必须分开输出：完整执行并可复核可以构成归档完成，即使机制最终为 `PASS`、`INCONCLUSIVE` 或 `FAIL`。实验完成不等于机制通过，更不等于生产实现完成。

## 非社会结果边界

本批不添加帮助、报答、恩情、债务、社会结果池、目标专用动作、代理奖励或期待结果评分。候选、尝试与结算只按普通物理和因果契约记账；物理完成不能被重命名为社会结果成功。不得为提高 Q 候选胜率而删除竞争候选、强制选择、挑条件或重跑。

## E0 prior baseline

[`capture_prior_baselines.py`](./tools/capture_prior_baselines.py)只用 Python 标准库，对两个旧实验目录及两份报告中的每个 regular file 计算 SHA-256 与大小，排除 `__pycache__`、`.pyc`、`.pyo`，按仓库相对 POSIX 路径 `casefold + exact` 排序。它不导入旧运行时、结果或 verifier；只有显式 `--run-verifiers` 才以子进程运行两个旧 final verifier。

首次写入目标固定为 `frozen/prior-batches-baseline.json` 和 `frozen/prior-batches-archive.sha256`，存在任一目标即拒绝覆盖。`--check` 会重枚举并拒绝任何路径、大小、文件哈希、scope aggregate、combined aggregate、旧 verdict marker、r7 或 K4 漂移。

E0 身份门槛是：pilot-01 含报告 450 个文件，aggregate `2ad4f98f64eaa9ecf9dd06344be88961827050fd166e6bf1c29fdb58c20146f7`；pilot-02 含报告 2,409 个文件，aggregate `ee37f91edf2aac4f49f08544243408a279dd4b768cdd0310f3fb8e89b87b9b60`；r7 `6/6`、K4 `41/41`。这些值必须由当前字节重算命中，不能被直接当成扫描结果回填。

## 完整安全命令序列

所有命令从仓库根目录执行。下列顺序是协议的一部分；不得跳过前置闸门，不得预览正式条件结果后回头改冻结输入。所有正式 writer 都是 write-once，并拒绝覆盖已有文件。

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"

# E0：先直接重跑两批 canonical final verifier。
python experiments/mcsk_v0/tools/verify_archive.py `
  --manifest experiments/mcsk_v0/frozen/dh-pilot-01-v1.json `
  --protected-manifest experiments/mcsk_v0/frozen/protected-paths.sha256 `
  --report docs/theory/mcsk/runs/v0-dh-pilot-01.md `
  --repo-root .

python experiments/mcsk_v0_pilot_02/tools/verify_archive.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json `
  --report docs/theory/mcsk/runs/v0-dh-pilot-02.md

# 只读重算，再执行唯一一次 E0 写入；--run-verifiers 只使用子进程。
python experiments/mcsk_v0_pilot_03/tools/capture_prior_baselines.py `
  --summary --repo-root .

python experiments/mcsk_v0_pilot_03/tools/capture_prior_baselines.py `
  --write --run-verifiers --repo-root .

python experiments/mcsk_v0_pilot_03/tools/capture_prior_baselines.py `
  --check --run-verifiers --repo-root .

# E1：runner 与独立 auditor 测试必须都先通过。
python -m unittest discover `
  -s experiments/mcsk_v0_pilot_03/tests `
  -t experiments/mcsk_v0_pilot_03 `
  -p "test_*.py" -v

python -m unittest discover `
  -s experiments/mcsk_v0_pilot_03/auditor/tests `
  -t experiments/mcsk_v0_pilot_03 `
  -p "test_*.py" -v

# 先只读显示协议基数，再唯一一次冻结 protocol snapshot。
python experiments/mcsk_v0_pilot_03/tools/freeze_protocol.py `
  --summary

python experiments/mcsk_v0_pilot_03/tools/freeze_protocol.py `
  --output experiments/mcsk_v0_pilot_03/frozen/protocol-preregistration.json `
  --summary

# manifest 写入前 preflight；此时 raw/results 与 formal manifest 必须不存在。
python experiments/mcsk_v0_pilot_03/tools/preflight.py `
  --phase before-freeze --repo-root . --summary

# 唯一一次冻结实现清单与 E4 清单。
python experiments/mcsk_v0_pilot_03/tools/freeze_manifest.py `
  --output experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json `
  --negative-output experiments/mcsk_v0_pilot_03/frozen/negative-gates-v3.json

python experiments/mcsk_v0_pilot_03/tools/preflight.py `
  --phase after-freeze --repo-root . --summary

# E2：完整 F1-F4；不得提前停止或人工插入 MEM/FWD。
python experiments/mcsk_v0_pilot_03/tools/run_batch.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json `
  --batch F

python experiments/mcsk_v0_pilot_03/tools/audit_formation.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json

# E3：无论 FWD 数量如何都物化完整静态 R 超集，不重跑。
python experiments/mcsk_v0_pilot_03/tools/run_batch.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json `
  --batch R

# E4：执行冻结 tuple 的全部 18 项故意注入。
python experiments/mcsk_v0_pilot_03/tools/run_batch.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json `
  --batch E4

# E5：先完整内存重建，再执行唯一一次八项验收产物写入。
python experiments/mcsk_v0_pilot_03/tools/audit_results.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json `
  --check-only

python experiments/mcsk_v0_pilot_03/tools/audit_results.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json `
  --write

# 报告只能依据冻结 E5 产物归档；不得在这里调条件或重跑。
# 报告归档完成后，再次锁定前两批并执行第三批 final verifier。
python experiments/mcsk_v0_pilot_03/tools/capture_prior_baselines.py `
  --check --run-verifiers --repo-root .

python experiments/mcsk_v0_pilot_03/tools/verify_archive.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json `
  --report docs/theory/mcsk/runs/v0-dh-pilot-03.md

git diff --check
```

`freeze_protocol --output`、`capture_prior_baselines --write`、`freeze_manifest`、三个 `run_batch` 和 `audit_results --write` 都只能各执行一次；输出已存在时必须停下核查，不能删除后重跑。形成不足、`NOT ENTERED`、零 witness、正式 `FAIL`、运行时间或预算消耗都不是 Blocked，也不授权更改 V3。

## 归档导航

- 旧边界：[pilot-01 manifest](../mcsk_v0/frozen/dh-pilot-01-v1.json)、[pilot-02 manifest](../mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json)；
- V3 协议与实现：[`protocol.py`](./mcsk_v0_pilot_03/protocol.py)、[`contracts.py`](./mcsk_v0_pilot_03/contracts.py)、[`engine.py`](./mcsk_v0_pilot_03/engine.py)、[`batch.py`](./mcsk_v0_pilot_03/batch.py)；
- 独立验收：[`independent.py`](./auditor/independent.py)、[`audit_results.py`](./tools/audit_results.py)、[`verify_archive.py`](./tools/verify_archive.py)；
- 正式产物在完成前仅以约定路径出现：`frozen/`、`raw/`、`results/` 与 `docs/theory/mcsk/runs/v0-dh-pilot-03.md`。

本 README 是运行协议，不是结果报告；其中没有第三批机制 verdict，也不预告任何条件结果。
