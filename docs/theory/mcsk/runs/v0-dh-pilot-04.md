# MCSK V0：DH-PILOT-04 正式运行与独立审计报告

> 批次：`DH-PILOT-04-v1`
> 当前状态：**MERGED TO MAIN / RUN COMPLETE**
> 运行状态：**RUN COMPLETE**；正式 batch 恰好 1 次
> archive/audit：**PASS**
> mechanism verdict：**INCONCLUSIVE**
> production：**NOT IMPLEMENTED**
> 证据状态：完整证据链已通过 PR #1 以 merge commit 合并至 `main`；非 independently time-anchored

## 1. 结论

本批按冻结 seed、tape、32×8×3×2 matrix、唯一变量、准入、阈值、endpoint、停止条件与 witness 定义完整执行。64 个形成条件、15,360 个确认条件和 9,216 条比较边全部物化，early stop 为 0。独立只读 verifier 从 raw 重建每条记录与全部 results，archive/audit PASS、failure count 0、规范化 runner results 完全一致。

两个主 Q family 的 32 个 primary strata 都满足 `entered=17`、`candidate_changed=17`，但 `witness=0`。按冻结口径，这不是 FAIL，也不是 PASS，而是 **INCONCLUSIVE**。本结果只适用于单次隔离 Pilot04；不得外推为 MCSK/V0 机制整体通过。

## 2. 冻结与发布链

| 角色 | 完整 SHA | 内容与边界 |
|---|---|---|
| evidence baseline | `72f5ab870a68f63c7cecd394b0c1442485ebac25` | Pilot01–03 当前内部证据基线 |
| prereg freeze A | `47fbfae07035a96c5dffc7d29df265c3c853da17` | 上一 Goal 验收的 19 文件；未混入其它文件 |
| prereg attestation B | `cf27dd94dc950e1b33fb6a0e767c80a42ad21214` | 仅更新根状态入口并绑定 A |
| runner freeze C | `ebf879060c64f818479229668a85c120c911e0ce` | 10 文件隔离 runner/verifier surface |
| C tree | `fddce4081e1490e51e0dfe7262187fbd410e55ad` | 正式 manifest 绑定的 runner tree |
| formal evidence | `75fba310d2103f99e9050b899e4f195f41263e5f` | 一次正式 batch 的 raw/results/manifest/log/environment/hash 与独立审计 |
| publication status | `3ec9b089d3d225bc84d70b867a43ce7b1a7969a0` | 记录远程分支与 Draft PR 状态，不修改实验证据 |
| main merge | `d9ca1b9c4494094cea8b7b77cca26ab1c9c65566` | PR #1 merge commit；保留完整六提交祖先链 |

A、B、C、formal evidence 与 publication status commit 均已通过 [PR #1](https://github.com/gdszyy/echo-reforged-design/pull/1) 进入 `main`。合并使用 merge commit，未 squash/rebase；未 tag、未 release，也没有独立时间锚。

runner C 自检前曾拒绝两个无效本地候选：`c82bf34313482865afd10af7481f6be7efcfb716` 暴露 binary Git blob 被错误 strip，`698a002b01c9088e54a3d5e8b94240dda6bd2c86` 暴露 decision-gate 字段路径假设。两次均发生在 `formal/` 与 `RUN-STARTED.json` 创建之前；按最早失效契约修复、全门复跑并 amend 后，最终 C preflight 才 PASS。未处理由 amend 产生的 dangling objects。

## 3. 正式运行台账

| 项 | 记录 |
|---|---|
| 命令 | `python -B experiments/mcsk_v0_pilot_04_execution/runner.py formal --runner-commit ebf879060c64f818479229668a85c120c911e0ce` |
| formal 调用次数 | 1 |
| attempt | 1；write-once；`rerun_permitted=false` |
| started UTC | `2026-07-17T14:46:37.272206+00:00` |
| completed UTC | `2026-07-17T14:46:39.570894+00:00` |
| elapsed | `2.2978068000011262s` |
| exit code | 0 |
| stdout | `FORMAL_START` 与 `FORMAL_COMPLETE`；formation 64、recall 15,360、verdict INCONCLUSIVE |
| stderr | 0 bytes |
| Python | CPython 3.14.5；`python_dont_write_bytecode=true` |
| OS | Windows 10.0.19044；AMD64；中国标准时间 |

完整环境见 [`environment.json`](../../../../experiments/mcsk_v0_pilot_04_execution/formal/environment.json)，执行台账见 [`execution-ledger.json`](../../../../experiments/mcsk_v0_pilot_04_execution/formal/execution-ledger.json)，A/B/C 与输入/runner SHA 绑定见 [`manifest.json`](../../../../experiments/mcsk_v0_pilot_04_execution/formal/manifest.json)。

## 4. 条件、矩阵与停止

| 指标 | 冻结计划 | 实际 | 状态 |
|---|---:|---:|---|
| F conditions | 64 | 64 | PASS |
| R conditions | 15,360 | 15,360 | PASS |
| total conditions | 15,424 | 15,424 | PASS |
| comparison edges | 9,216 | 9,216 | PASS |
| Q comparisons | 3,072 | 3,072 | PASS |
| Q strata | 96 | 96 | PASS |
| early stop | 0 | 0 | PASS |
| VIS admitted slots | 不预填 | 17 / 32 | observed |
| VIS formed fragments | 不预填 | 20 | observed |

随机主键只使用冻结 batch/kind/slot；R 的同 slot×tape 七维向量跨物理、竞争与 arm 复用。正式输入 payload SHA 为 `f6f8ba5a117410418a9666215f315af8639f3a4d6feb3676a78345c7b05a8e6e`，冻结 JSON 文件 SHA 为 `5c69faa1661f584f854e9febaf14ab1f108816623cd491374c86f74e6eb4c881`。

## 5. 结果与 witness

| 角色 | strata | PASS | INCONCLUSIVE | FAIL | 关键观测 |
|---|---:|---:|---:|---:|---|
| positive control | 32 | 0 | 32 | 0 | 每层 entered/candidate 17/17，witness 0 |
| primary | 32 | 0 | 32 | 0 | 每层 entered/candidate 17/17，witness 0 |
| negative boundary | 32 | 32 | 0 | 0 | 直接/替代目标 candidate 与 attempt 均为 0 |

Q-request 与 Q-clue 各有 544 个 `candidate_set_changed` pair，但 selection、attempt-operation、settlement-status 与 witness 均为 0。G 边及三条标签边在 1,536 个 pair 上的 candidate、selection、attempt、status 与 witness 全部为 0，满足零差异控制。

因此：

- `CF-14Q-request`：INCONCLUSIVE；
- `CF-14Q-clue`：INCONCLUSIVE；
- Pilot04 mechanism verdict：**INCONCLUSIVE**；
- archive/audit：**PASS**；
- production：**NOT IMPLEMENTED**。

runner 结果见 [`runner-results.json`](../../../../experiments/mcsk_v0_pilot_04_execution/formal/results/runner-results.json)，raw 分别见 [`formation.jsonl`](../../../../experiments/mcsk_v0_pilot_04_execution/formal/raw/formation.jsonl) 与 [`recall.jsonl`](../../../../experiments/mcsk_v0_pilot_04_execution/formal/raw/recall.jsonl)。

## 6. 独立只读审计

verifier 命令：

```powershell
python -B experiments/mcsk_v0_pilot_04_execution/verifier.py experiments/mcsk_v0_pilot_04_execution/formal --require-pass
```

退出码 0。verifier 不导入 runner 或 prereg enumerator，不写 evidence；运行前后既有证据哈希变化数为 0。它独立重建 seed/tape、形成、候选、selection、attempt、settlement、9,216 pair、96 strata 与 verdict：

- audit/archive PASS；
- 29 checks，0 failures；
- formal attempts observed = 1；
- raw count = 64 + 15,360；
- normalized runner results match = true；
- runner 与 auditor 重算结果 canonical SHA 均为 `cea03edb8082ddf9598fdd8c8dd9aadbb3c3992a5b83254c1a4474e7d6ba1978`；
- mechanism verdict = INCONCLUSIVE。

审计输出见 [`independent-audit.json`](../../../../experiments/mcsk_v0_pilot_04_execution/formal/audit/independent-audit.json)，调用台账见 [`verifier-ledger.json`](../../../../experiments/mcsk_v0_pilot_04_execution/formal/audit/verifier-ledger.json)。

## 7. Gate、失败注入与重放证据

[`gate-map.json`](../../../../experiments/mcsk_v0_pilot_04_execution/gate-map.json)把 prereg 的 18 个 declaration 逐项映射到 runner enforcement、auditor enforcement 与 mutation test。`test_all_18_gate_mutations_rejected_by_runner_and_auditor` 对 18 项逐一注入并要求两套实现均拒绝；其它非正式测试覆盖：

- 不同 batch id、3 slots、2 tapes 的 smoke fixture；未运行正式条件；
- raw/results 字节确定性；
- 第 7 条 recall 后故障注入，marker 保留且第二次启动被拒绝；
- 4 ticks、3 decision boundaries 与 no-early-stop；
- manifest/environment 捕获；
- raw、manifest、decision-gate、runner SHA 任一突变均失败；
- verifier 不共享 verdict 实现并可逐记录独立重放；
- `entered>0、candidate=entered、witness=0` 保持 INCONCLUSIVE。

## 8. 哈希清单

正式证据完整 SHA-256 清单见 [`hashes.sha256`](../../../../experiments/mcsk_v0_pilot_04_execution/formal/hashes.sha256)。关键文件：

| 文件 | SHA-256 |
|---|---|
| `raw/formation.jsonl` | `e3cc02e1a278808b7d8bdfe5361bdb94f0ed266bf4f65e855ca110a3ffc9807d` |
| `raw/recall.jsonl` | `2424cb4b1185b1171f3e7ef5752092df760605d7bda041464bbb1947c1b93d2e` |
| `results/runner-results.json` | `e46e50d5428d654800c7e4328f7255e78efabe333c9d1f9fffa130cc1ad477a3` |
| `manifest.json` | `731021d4437013a154f58523e273ccd07e7359144c7b1cdcae6dbef332ca5f0c` |
| `execution-ledger.json` | `c1d7e7fd3acf6d652b7cc4b6110634a4e95892b287f2d9fbe5aeb5ba953ac719` |
| `independent-audit.json` | `f7e2df5c36704fac97c49a95ea3dc96ee1acac48926a2347999c308c5ce4e53a` |

`hashes.sha256` 自身不进入自引用清单；其 SHA-256 为 `8fa8d1505153177cc604c7f0a001675d9dc5d23c258a69581d46ac000f124480`。

## 9. 验证命令台账

| 命令/门 | 退出码 | 结果 |
|---|---:|---|
| `protocol.py --check` | 0 | enumeration PASS |
| `protocol.py --summary` | 0 | 15,424 conditions / 9,216 edges |
| `audit_prereg.py --quick` | 0 | PARTIAL / 72 checks |
| `audit_prereg.py --quick --require-ready` | 2 | 预期拒绝 |
| Pilot04 prereg unittest | 0 | 42 tests OK；18/18 mutation |
| `audit_prereg.py --require-ready` | 0 | READY / 73 checks |
| narrative MVP unittest | 0 | 20 tests OK |
| MCSK V0 unittest | 0 | 116 tests OK |
| Pilot02 unittest / auditor | 0 / 0 | 57 / 44 tests OK |
| Pilot03 unittest / auditor | 0 / 0 | 29 / 30 tests OK |
| 上一轮七组总计 | 0 | 338 tests OK |
| Pilot04 execution unittest | 0 | 14 tests OK |
| final C preflight | 0 | A/B/C/tree/input/surface hash PASS |
| formal runner | 0 | RUN COMPLETE；恰好 1 次 |
| independent verifier `--require-pass` | 0 | archive/audit PASS；mechanism INCONCLUSIVE |
| Pilot01 / 02 / 03 canonical verifier | 0 / 0 / 0 | archive PASS；机制结论仍均为 INCONCLUSIVE |
| narrative `validate_packs.py --all` | 0 | 1 pack、5 fixtures、13 schemas；0 errors |
| narrative replay 5×100 | 0 | byte deterministic；golden 全命中 |
| 正式运行后七组回归 | 0 | 338 tests OK |
| 正式运行后 Pilot04 execution 回归 | 0 | 14 tests OK |
| 全仓 Markdown | 0 | 49 files、303 local links；0 missing target、0 missing anchor、0 repo-escape |
| `hashes.sha256` 重算 | 0 | 全部 12 个非自引用正式证据文件命中 |
| `git diff --check` | 0 | PASS |
| postflight | 0 | C 后 runner/冻结输入/历史漂移 0；formal marker 1；新增副产物 0 |

Owner 已在后续消息依次明确“提交”“push”“回写并建 Draft PR”，并授权后续此类已验收 Git 流程自主闭环至 `main`。本报告、两个状态入口与 `formal/` 完整证据已进入 formal evidence commit，经 PR #1 以 merge commit 合并至 `main`。

## 10. 五层验收

| 层 | 验收对象 | 状态 | 边界 |
|---|---|---|---|
| L1 | prereg freeze A + attestation B | PASS | repository-frozen 且由远程分支引用；非独立时间锚 |
| L2 | isolated runner/verifier freeze C | PASS | 仅 Pilot04；不接 production |
| L3 | one-and-only formal batch | PASS | 15,424 conditions；无重跑/删样/早停 |
| L4 | raw→results 独立复算 | PASS | archive/audit PASS；mechanism INCONCLUSIVE |
| L5 | 历史、生产与发布边界 | PASS | Pilot01–03/K0–K5 漂移 0；production NOT IMPLEMENTED；不外推；PR #1 已合并至 `main`，未 tag/release |

## 11. 本地 evidence commit 文件表

| 工作树范围 | 文件数 | Git 状态 | 内容 |
|---|---:|---|---|
| `.gitattributes` | 1 | modified | 正式证据禁用文本归一化，并将 CRLF 的 CR 视作行尾而非尾随空白 |
| `README.md` | 1 | modified | 根状态账 |
| `docs/theory/mcsk/README.md` | 1 | modified | MCSK 状态入口 |
| `docs/theory/mcsk/runs/v0-dh-pilot-04.md` | 1 | new | 本正式运行报告 |
| `formal/RUN-STARTED.json`、环境、manifest、两份 ledger、两份 stdout/stderr、hash 清单 | 9 | new | 运行/审计台账与绑定 |
| `formal/raw/` | 2 | new | 64 条形成与 15,360 条确认 raw |
| `formal/results/` | 1 | new | runner results |
| `formal/audit/independent-audit.json` | 1 | new | 独立复算报告 |

合计 17 个文件：3 modified、14 new；`formal/` 共 13 文件、47,931,164 bytes。`.gitattributes` 仅保证这些正式证据的 Git blob 保留原始字节，并使 `git diff --check` 正确识别 CRLF；不修改任何正式证据内容。每个正式证据文件的逐项大小与 SHA 以 `hashes.sha256` 和本报告第 8 节为准。

## 12. Owner 决策与 `main` 发布记录

Owner 决策链已经闭合：

1. “提交”：授权 formal evidence commit `75fba310d2103f99e9050b899e4f195f41263e5f`；
2. “push”：授权发布远程分支 `codex/dh-pilot-04-formal-run`；
3. “回写并建 Draft PR”：授权本状态回写与 [Draft PR #1](https://github.com/gdszyy/echo-reforged-design/pull/1)。
4. 后续指示授权已验收、边界明确的 Git 流程自主 push/merge 至 `main`，仅在重大风险时再请求决策。

PR #1 相对原 `main` 包含完整六提交 evidence chain；其中 evidence baseline commit 带入此前尚未进入 `main` 的 Pilot01–03 归档。PR 已使用 merge commit `d9ca1b9c4494094cea8b7b77cca26ab1c9c65566` 合并，A/B/C 完整 SHA 与祖先关系均保留。当前状态为 **MERGED TO MAIN / RUN COMPLETE**；未授权 tag 或 release。

### 12.1 Windows checkout 字节物化闭环

PR 合并后的首次全新 `main` checkout 暴露了一个仓库物化契约缺口：系统级 `core.autocrlf=true` 把 Pilot04 prereg 与 runner surface 的 LF Git blob 转为 CRLF 工作树字节，导致独立 verifier 正确拒绝 18 个路径哈希，并额外报告 decision-gate 绑定失败。此时 raw→results 重放、正式 batch 次数、witness、阈值和机制 verdict 均未漂移。

闭环修复只在 `.gitattributes` 为 `experiments/mcsk_v0_pilot_04/**` 与 `experiments/mcsk_v0_pilot_04_execution/**` 增加 `-text`，随后从既有 index blob 重新物化工作树。没有修改 prereg、runner、verifier、阈值或任何 formal 证据；C tree、正式证据 SHA 与历史归档保持不变，也没有执行第二次 formal batch。修复后独立 verifier 恢复为 archive/audit PASS、29 checks、0 failures，机制 verdict 仍为 INCONCLUSIVE。
