# DH-PILOT-04 Postmortem

本目录是 `DH-PILOT-04-POSTMORTEM-v1` 的独立、只读、可重放分析包。

> 证据类别：**POST-HOC / EXPLORATORY**
>
> Pilot04 官方结论：**INCONCLUSIVE（不变）**
>
> 三选一决策：**THEORY_REQUIRED**
>
> Pilot05：**NO-GO FOR FORMAL RUN / NO PROPOSAL**
>
> production：**NOT IMPLEMENTED**

## 边界

- 只读取 Pilot04 已冻结的 prereg、formal raw/results、manifest、ledger 与独立 audit。
- 不导入或执行 Pilot04 runner/verifier；不执行 Pilot04 或 Pilot05 formal runner。
- 不修改、格式化或重新生成任何 Pilot01–04 frozen/raw/results/formal 证据。
- 替代阈值、tick horizon、拆门、leave-one-gate-out 与敏感性曲线全部标记 **POST-HOC / EXPLORATORY**。
- 不用 post-hoc 结果替换 Pilot04 的正式 `INCONCLUSIVE` verdict。
- 因决策不是 REDESIGN，本目录不包含 Pilot05 proposal、prereg freeze 或执行产物。

## 文件

| 文件 | 作用 |
|---|---|
| [`analysis-plan.json`](analysis-plan.json) | 见结果前锁定派生字段、分层键、诊断、完整曲线与三选一规则 |
| [`analysis-plan.sha256`](analysis-plan.sha256) | exact-byte plan SHA sidecar |
| [`analyzer.py`](analyzer.py) | 从冻结输入独立重建 64 formation、15,360 recall 与 9,216 comparison edges |
| [`auditor.py`](auditor.py) | 不共享 analyzer 分类/verdict 实现的独立复算与 fail-closed 审计 |
| [`derived/postmortem-analysis.json`](derived/postmortem-analysis.json) | 漏斗、margin、endpoint、拆门、全曲线、matrix、六解释与决策 |
| [`derived/claim-trace.json`](derived/claim-trace.json) | claim → raw field → derived table → decision 映射 |
| [`derived/analysis-manifest.json`](derived/analysis-manifest.json) | 锁定输入与 analyzer 产物 exact-byte hash |
| [`derived/independent-audit.json`](derived/independent-audit.json) | 独立 auditor 的 19 项检查与最终 PASS |
| [`tests/test_postmortem.py`](tests/test_postmortem.py) | 确定性、故障注入、输入/计划/规则/派生产物篡改与 unsupported 反事实测试 |
| [复盘与决策报告](../../docs/theory/mcsk/runs/v0-dh-pilot-04-postmortem.md) | 人类可读的证据、边界和 Pilot05 决策包 |

## 锁与预期结果

```text
analysis plan SHA-256:
9ce919759b17cdbedc2de1c3bc0cb4ece36ef99924fa0a08709a47f8abacef26

decision-rule subtree SHA-256:
e906c0da0ccdf3ade38d5141d607870d2138c7081674d92399e9c67883c14272

input-set SHA-256:
c157048288746e1f5b63857099415a749e605dac184de8da131e2e1a274bf932
```

预期重放不变量：

- formation = 64；
- recall = 15,360；
- comparison edges = 9,216；
- Q strata = 96，primary Q strata = 32；
- 每个 primary stratum：`entered=17`、`candidate_changed=17`、`witness=0`；
- normalized replay 与正式 runner results 一致；
- 三选一决策 = `THEORY_REQUIRED`；
- Pilot04 official verdict = `INCONCLUSIVE`；
- Pilot05 formal run/freeze = `NOT AUTHORIZED`；
- production = `NOT IMPLEMENTED`。

## 只读重放

所有 Python 命令必须禁用 bytecode：

```powershell
python -B experiments/mcsk_v0_pilot_04_postmortem/analyzer.py `
  --repo-root . `
  --output-dir experiments/mcsk_v0_pilot_04_postmortem/derived

python -B experiments/mcsk_v0_pilot_04_postmortem/auditor.py `
  --repo-root . `
  --derived-dir experiments/mcsk_v0_pilot_04_postmortem/derived `
  --output experiments/mcsk_v0_pilot_04_postmortem/derived/independent-audit.json

python -B -m unittest discover `
  -s experiments/mcsk_v0_pilot_04_postmortem/tests `
  -p "test_*.py" `
  -v
```

Analyzer 只向指定 output directory 原子写入三件产物；auditor 另写 `independent-audit.json`。任何 locked raw、manifest、analysis plan、decision-rule 或 derived artifact 改动都必须 fail closed；故障注入不得留下部分产物。

## 核心诊断

32 个 primary strata 是 2 个 Q family × 8 个 tape × 2 个 competition block。它们复用同一组 17 个已准入 slot；每个 entered pair 的 candidate projection 都发生 `parent_kinds` 变化，但 selection、operation、status 均不变，因此全部在 `downstream_any` 处阻断并得到 witness 0。

这只能定位观测漏斗，不能证明目标机制存在或缺失。六类解释中，matrix 信息不足已被定位；机制效应缺失仍不可识别，witness 串联门、endpoint 不敏感、冻结阈值与准入/停止影响均只能部分识别。至少四个解释具有同一观测签名，且缺少区分机制、测量和 matrix aliasing 的 contrast，所以锁定规则返回 `THEORY_REQUIRED`。

完整六轴敏感性包含 2,578 个 cutpoint，另有 4 个 tick horizon；未选择最佳点。所有 raw-supported 点的 witness 仍为 0。放宽 formation 阈值后新准入 slot 没有 gate-conditioned downstream raw，相关下游估计保持 `null` 并标记 `UNSUPPORTED_FROM_RAW`。

## 独立审计摘要

`independent-audit.json` 的 `audit_verdict` 为 `PASS`，19 项检查全部通过，failures 为 0。Auditor 独立复算计划/规则 SHA、10 个锁定输入、12 文件 formal inventory、raw 基数、9,216 pair、96/32 strata、完整一维敏感性、六解释和三选一决策，并确认自己没有执行 formal runner。

派生产物 exact-byte SHA-256：

| 文件 | SHA-256 |
|---|---|
| `postmortem-analysis.json` | `f861b53313d72313a5e448abc839238ab13c6f4b18cf8907eaad29bd20d3d17c` |
| `claim-trace.json` | `b541851262732842668324a62dbb7c7dc063be4f2b2b82541afd6da12acdb59f` |
| `analysis-manifest.json` | `5f83adb7ecabe5067f0de1aeefa34a838e1c2183b8898762954a74650b0416ad` |
| `independent-audit.json` | `e5b9d3047a2713ecdd4a3e236303ba7977f2159377be527ceb8988fc1de90319` |

以上 SHA 绑定当前规范化派生产物。若合法重放后字节变化，应先定位最早失效契约，不得通过删除分析项、修改决策规则或选择性展示点来取得期望结论。
