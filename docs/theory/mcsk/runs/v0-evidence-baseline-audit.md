# MCSK V0 Git 证据基线闭包审计与提交门

> 审计日期：2026-07-16（Asia/Shanghai）
> 审计阶段：E0/E1 完成；Owner 于 2026-07-17 确认方案 A，并追加授权 §11 的根 `.gitattributes`；E2 精确暂存集合已形成，6 个 CRLF 假阳性已由最小元数据修正，原样 whitespace 闸门通过
> 写入边界：本文与 Owner 精确授权的根 `.gitattributes` 是仅有的新增审计/复现元数据。已从原 HEAD 创建目标分支，并只按 8,793 个精确 pathspec 暂存；未提交、推送、stash、reset、clean，也未修改 frozen、raw、results、既有实验报告或实验结论。

## 1. 结论先行

1. 当前脏工作区中的三批 final verifier 全部退出码 0；旧批基线哈希、r7 `6/6`、K4 `41/41` 均命中。
2. 三批结论保持各自历史边界：
   - DH-PILOT-01：final verifier `PASS`，机制总判定 `INCONCLUSIVE`；其报告未单列 archive-completion verdict。
   - DH-PILOT-02：archive `PASS`，mechanism `INCONCLUSIVE`。
   - DH-PILOT-03：archive `PASS`，mechanism `INCONCLUSIVE`，限制归因为 `LOADED_OBJECT_PHYSICAL_INFEASIBILITY`；该归因未应用于旧批。
3. 按当前“禁止暂存 `docs/narrative`、`docs/research/story-generation`、`prototype`”的边界，允许闭包有 `8,745` 个现有文件、`338,308,214` bytes，但它不是干净提交树上的 verifier/link 闭包：
   - PILOT-01 verifier 强制重哈希这三个禁止根下的 46 个 protected 文件；PILOT-02 又传递调用该检查。
   - r7 的 K1 与 K3 直接链接未跟踪的 `docs/narrative/story-generation.md`。
4. 真正的 verifier + 本地链接闭包必须再纳入冻结清单中的 46 个精确文件，共 `8,791` 个现有文件、`338,650,756` bytes。其本地链接闭包为 0 缺失。
5. Owner 已于 2026-07-17 明确确认方案 A，只授权纳入冻结清单当前 46 个精确路径；保护路径决策门已退出。
6. 确认后的 E2 preflight 定位到 16 处 Markdown 有意双空格换行和 8 个既有空白 EOF；首次 staged 检查又定位到 6 个原生 CRLF 文件的 45,545 个 CR 假阳性。证据本体未改；根 `.gitattributes` 只作 §11 的精确属性声明，修正后原样 `git diff --cached --check` exit 0、输出为空。

## 2. Git 与仓库基线及 E2 分支快照

| 项目 | 当前值 |
|---|---|
| 工作区 | `D:/claude/echo-reforged-design` |
| 当前分支 | E0/E2 preflight 为 `main`；报告固化时为 `codex/mcsk-v0-evidence-baseline` |
| HEAD | `3508e16cd585f3d4451e5b0069fbd2d55cea1114` |
| HEAD tree | `87b9a3e689ce1990e35e3eb7c94e3aaf2464e9aa` |
| 上游 | `main...origin/main` |
| Git | `2.53.0.windows.1` |
| Git LFS | `3.7.1`；仓库内无 LFS 跟踪规则 |
| 目标分支 | 已从原 HEAD 创建；未合并、未推送 |
| staged | 8,793 个精确路径；修正后原样 `git diff --cached --check` exit 0、输出为空 |
| tracked | 14 文件，其中 4 个 modified；目标证据中 tracked 为 0 |
| untracked | 8,813 文件（8,793 个计划路径、6 个原排除文档、14 个后发现无关路径） |
| ignored | 27 个 `__pycache__/*.pyc`，707,316 bytes |
| 根 `.gitignore` | 不存在 |
| 生效的工作区 ignore | 仅 `experiments/mcsk_v0/.gitignore`：`__pycache__/`、`*.pyc`、`*.tmp`、`*.partial` |
| `.git/info/exclude` | 只有默认注释，无有效规则 |
| 根 `.gitattributes` / `.lfsconfig` | `.gitattributes` 已按 Owner 授权创建并作 §11.3 最小修正，1,958 bytes；`.lfsconfig` 不存在 |
| `core.autocrlf` | `true` |
| 可用磁盘 | D: 约 37.16 GB |

最近五个提交均只作只读读取；HEAD 与 PILOT-01 的 `environment-baseline.json` 中冻结的 `repo_head`、`repo_branch` 一致。

### 2.1 明确排除的现有用户改动

以下 tracked modified 文件不属于本证据提交，必须保持 unstaged：

- `README.md`
- `docs/narrative/cultivation.md`
- `docs/narrative/progression.md`
- `docs/world/world-morphing.md`

`README.md` 是 K2 的链接目标，但该路径已存在于 HEAD；排除当前修改不会令提交树缺少该路径。

以下 6 个 untracked 理论文档与本闭包无实际 verifier/link 依赖，必须保持 unstaged：

- `docs/theory/mcsk/README.md`
- `docs/theory/mcsk/p1-local-evaluation-character-morality-emergence.md`
- `docs/theory/mcsk/p1-money-emergence-research.md`
- `docs/theory/mcsk/p1-multiview-story-open-discovery.md`
- `docs/theory/mcsk/p1-multiview-story-paper-pilot.md`
- `docs/theory/mcsk/p1-obligation-debt-emergence-research.md`

E2 分支前精确集合复核另发现 14 个未授权路径，合计 743,726 bytes；其写入时间为 2026-07-17 01:11–01:40，早于本轮 E2。三批与完整闭包聚合随后仍全部命中，现有哈希绑定证据也不可能新增对它们的引用，因此它们属于独立后续工作流/缓存，必须保持 unstaged：

- DH-PILOT-04 预注册工作流（9 文件）：
  - `docs/theory/mcsk/runs/v0-dh-pilot-04-prereg.md`
  - `experiments/mcsk_v0_pilot_04/README.md`
  - `experiments/mcsk_v0_pilot_04/audit_prereg.py`
  - `experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json`
  - `experiments/mcsk_v0_pilot_04/prereg/decision-gate.json`
  - `experiments/mcsk_v0_pilot_04/protocol.py`
  - `experiments/mcsk_v0_pilot_04/tests/__init__.py`
  - `experiments/mcsk_v0_pilot_04/tests/test_audit_prereg.py`
  - `experiments/mcsk_v0_pilot_04/tests/test_protocol.py`
- PILOT-03 未忽略缓存（5 文件）：
  - `experiments/mcsk_v0_pilot_03/auditor/__pycache__/__init__.cpython-314.pyc`
  - `experiments/mcsk_v0_pilot_03/auditor/__pycache__/artifacts.cpython-314.pyc`
  - `experiments/mcsk_v0_pilot_03/auditor/__pycache__/independent.cpython-314.pyc`
  - `experiments/mcsk_v0_pilot_03/tools/__pycache__/audit_results.cpython-314.pyc`
  - `experiments/mcsk_v0_pilot_03/tools/__pycache__/e5_integrity.cpython-314.pyc`

这 5 个 pyc 不进入证据闭包或提交树；本目标禁止 `git clean` 且要求无关工作区改动保持原样，因此只隔离、记录，不删除。

## 3. 三批直接归档闭包

聚合算法沿用 `capture_prior_baselines.py`：以 repo-relative POSIX path 按 `(casefold, exact)` 排序；每行 `lowercase_sha256 + two spaces + path + LF`，包括末尾 LF；再对 UTF-8 字节作 SHA-256。

| 批次 | 直接闭包 | 文件 | bytes | 聚合 SHA-256 |
|---|---|---:|---:|---|
| PILOT-01 | `experiments/mcsk_v0/**`（排除 cache）+ 报告 | 450 | 12,201,887 | `2ad4f98f64eaa9ecf9dd06344be88961827050fd166e6bf1c29fdb58c20146f7` |
| PILOT-02 | `experiments/mcsk_v0_pilot_02/**` + 报告 | 2,409 | 84,955,359 | `ee37f91edf2aac4f49f08544243408a279dd4b768cdd0310f3fb8e89b87b9b60` |
| PILOT-03 | `experiments/mcsk_v0_pilot_03/**` + 报告 | 5,878 | 240,675,481 | `0b86a7e81ad77acafbc650b8c5d6cc257940e0a311fec0626a930ec09186300b` |

PILOT-01 + PILOT-02 的冻结合并基线是 2,859 文件，聚合 `7142cf066c96bee00c4824c00f6effbeb9998fb572fa8824e80c1b0df0e58e86`。

### 3.1 文件类别

| 批次 | 报告 | root/README | runtime | auditor | tests | tools | frozen | raw | results |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PILOT-01 | 1 | 2（README + `.gitignore`） | 9 | 0 | 13 | 5 | 4 | 409 | 7 |
| PILOT-02 | 1 | 1 | 8 | 9 | 11 | 9 | 5 | 2,354 | 11 |
| PILOT-03 | 1 | 1 | 8 | 9 | 8 | 9 | 5 | 5,826 | 11 |

| 批次 | 报告 bytes | root bytes | runtime bytes | auditor bytes | tests bytes | tools bytes | frozen bytes | raw bytes | results bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PILOT-01 | 26,541 | 3,700 | 273,950 | 0 | 145,575 | 106,392 | 86,360 | 10,323,531 | 1,235,838 |
| PILOT-02 | 31,831 | 4,843 | 237,888 | 363,657 | 65,765 | 132,441 | 2,633,926 | 68,229,629 | 13,255,379 |
| PILOT-03 | 22,248 | 14,536 | 270,616 | 417,493 | 39,690 | 194,302 | 9,697,027 | 188,175,958 | 41,843,611 |

Raw 明细：

| 批次 | F | R | E4 | 合计 |
|---|---:|---:|---:|---:|
| PILOT-01 | 16 | 384 | 9 | 409 |
| PILOT-02 | 32 | 2,304 | 18 | 2,354 |
| PILOT-03 | 48 | 5,760 | 18 | 5,826 |

三批 README、冻结清单、final acceptance 与 verifier 均在上述目录闭包内：

- PILOT-01：`experiments/mcsk_v0/README.md`、`frozen/{dh-pilot-01-v1.json,environment-baseline.json,negative-gates-v1.json,protected-paths.sha256}`、`results/codex-acceptance.json`、`tools/verify_archive.py`。
- PILOT-02：`experiments/mcsk_v0_pilot_02/README.md`、`frozen/{dh-pilot-02-v1.json,negative-gates-v2.json,pilot-01-archive.sha256,pilot-01-baseline.json,protocol-preregistration.json}`、`results/codex-acceptance.json`、`tools/verify_archive.py`。
- PILOT-03：`experiments/mcsk_v0_pilot_03/README.md`、`frozen/{dh-pilot-03-v1.json,negative-gates-v3.json,prior-batches-archive.sha256,prior-batches-baseline.json,protocol-preregistration.json}`、`results/codex-acceptance.json`、`tools/verify_archive.py`。

报告文件哈希：

| 报告 | SHA-256 |
|---|---|
| `v0-dh-pilot-01.md` | `e237154e6e3bb829c3d351c750d1ca89c7d8406be27b03b9ed966d725d890d33` |
| `v0-dh-pilot-02.md` | `6b52f56b0fef6b535809e3d61e30014a33775fe27ca0c89cea02d0eb06bf7faa` |
| `v0-dh-pilot-03.md` | `5c2fd707ea7bf2580e1f9930f2055a177951289d0b9b89b498e086d4ed785682` |

## 4. r7、K1、K4、K5 与实际引用

r7 的六份实质文件及当前哈希如下；K5、索引、framework 与仓库 README 不计入 r7 `6/6`：

| r7 文件 | bytes | SHA-256 |
|---|---:|---|
| `docs/theory/minimum-complete-society-kernel.md` | 39,101 | `1fffdffd59978a4062fe697a30d4cacf635f3f6fa457c4cf962f48744b4ff3b4` |
| `docs/theory/mcsk/k0-owner-decisions-evidence.md` | 42,079 | `112b280e22f8eadbfa122b5a619512bfa2c137e5ca1a7e4df6668cfab3bafbae` |
| `docs/theory/mcsk/k1-causal-kernel.md` | 71,936 | `e8ec6d5c1974f233661069028e5a4aaa0c9e1a970c16615ba271f87a5d877659` |
| `docs/theory/mcsk/k2-social-reproduction.md` | 40,655 | `9247e31f01512a566faf081767d1b42627e570401f132cc73e2c58976e4586ce` |
| `docs/theory/mcsk/k3-mining-town-slice.md` | 96,603 | `9d5e3abb2df2e07fc722a835458f3b33e146b75913ab5811b623fa4ec0a6500d` |
| `docs/theory/mcsk/k4-verification-counterfactuals.md` | 70,159 | `c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02` |

K5 是 non-r7 必读：

- `docs/theory/mcsk/k5-owner-review-audit.md`
- 25,228 bytes
- SHA-256 `62947c17d685a0fa7cc8867180720a16a59ae69287ce337e5c5106a875c06f3b`

实际引用关系：

- 三批报告均绑定 r7 六文件、K4 `41/41`，PILOT-02/03 另将 K5 作为独立 non-r7 只读参考。
- PILOT-01 `verify_archive.py` 从 K5 的 r7 表重建六指纹，并直接解析 K4 永久失败台账。
- PILOT-02 auditor/final verifier 与 PILOT-03 protocol/final verifier 再次绑定相同六指纹、K4 `41/41`、K5 hash，以及旧批基线。
- K1/K2/K3 直接链接 `docs/theory/social-emergence-simulation-framework.md`；该文件 89,726 bytes，SHA-256 `66fe7a2a6ba3f4c3a5f62546a7c814ad238a0764f408f71882f165fa25f78e38`，故纳入允许闭包。
- K1 第 39 行、K3 第 17 行直接链接 `docs/narrative/story-generation.md`；该文件不在 HEAD，属于当前禁止暂存根，构成决策门。
- K2 链接根 `README.md`；HEAD 已有该文件，故无需暂存当前修改。

## 5. 当前 verifier 与只读完整性结果

所有 Python 命令均设置 `PYTHONDONTWRITEBYTECODE=1`；未运行 writer、freeze、run-batch 或会覆盖证据的入口。

### 5.1 PILOT-01

```powershell
python experiments/mcsk_v0/tools/verify_archive.py `
  --manifest experiments/mcsk_v0/frozen/dh-pilot-01-v1.json `
  --protected-manifest experiments/mcsk_v0/frozen/protected-paths.sha256 `
  --report docs/theory/mcsk/runs/v0-dh-pilot-01.md `
  --repo-root .
```

退出码 0，`PASS verify_archive: 9 checks`：raw `409/409`、frozen `30/30`、protected `46/46`、r7 `6/6`、K4 `41/41`，E5 三产物重建一致，机制 verdict `INCONCLUSIVE`。

### 5.2 PILOT-02

```powershell
python experiments/mcsk_v0_pilot_02/tools/verify_archive.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json `
  --report docs/theory/mcsk/runs/v0-dh-pilot-02.md
```

退出码 0：`ok=true`、archive `PASS`、mechanism `INCONCLUSIVE`、raw `2,354/2,354`、results 11、E4 `18/18`、stale recovery 0、PILOT-01 `450/450`、r7 `6/6`、K4 `41/41`。

### 5.3 旧批冻结基线重建

```powershell
python experiments/mcsk_v0_pilot_03/tools/capture_prior_baselines.py `
  --check --run-verifiers --repo-root .
```

退出码 0，`outputs_written=false`：PILOT-01 `450 / 2ad4...`、PILOT-02 `2,409 / ee37...`、combined `2,859 / 7142...`；两个旧 verifier 子进程均 exit 0；r7 `6/6`，K4 `41/41`。

### 5.4 PILOT-03

```powershell
python experiments/mcsk_v0_pilot_03/tools/verify_archive.py `
  --manifest experiments/mcsk_v0_pilot_03/frozen/dh-pilot-03-v1.json `
  --report docs/theory/mcsk/runs/v0-dh-pilot-03.md
```

退出码 0：archive `PASS`、mechanism `INCONCLUSIVE`、raw 5,826、comparison edges 3,456、random assignments 4,224、unique SHA draws 1,200、results 11、strict UTF-8 files 5,878、local links 61。

### 5.5 跨闭包静态检查

对“完整 verifier/link 闭包”8,791 文件另行只读检查：

- strict UTF-8：8,791/8,791；BOM 0。
- strict JSON：8,655/8,655；重复 key、NaN/Infinity、解析错误均为 0。
- Markdown：23 文件；本地链接 230 次、98 个唯一目标；工作区缺失 0，完整提交闭包缺失 0。
- 冲突标记 0；symlink/reparse point 0；casefold 路径冲突 0。
- 8,791 文件证据闭包内 cache/recovery/transaction 残留 0。工作区外层另有 PILOT-01 `.gitignore` 已忽略的 27 个 pyc，以及 §2.1 后发现的 5 个未忽略 PILOT-03 pyc；它们均不在任何归档聚合或计划提交路径中，按无关改动原样保留。

`git fsck --full --strict --no-reflogs` 退出码 0，无连通性错误；报告 12 个 dangling tree 与 7 个 dangling blob。`git count-objects -vH` 另报告 9 个 `.git/objects/*/tmp_obj_*`、30.88 KiB 的既存 garbage。它们位于 `.git` 内、不属于工作区证据，且本目标禁止清理；只记录，不删除。

## 6. 容量、路径与 Git 字节保真风险

### 6.1 容量

- 允许闭包：8,745 文件、338,308,214 bytes（约 322.64 MiB）。
- 完整 verifier/link 闭包：8,791 文件、338,650,756 bytes（约 322.96 MiB）。
- 最大文件：`experiments/mcsk_v0_pilot_03/results/candidate-ledger.json`，18,194,164 bytes。
- 另有 12,790,525、7,308,905、5,541,350 bytes 的三个 ≥5 MiB 文件。
- ≥50 MiB、≥100 MiB 文件均为 0；最长 repo-relative path 106 字符；无单文件 GitHub 100 MiB 限制风险。
- 仓库无 LFS 跟踪规则；本次新增的 `.gitattributes` 仅固化证据字节与已审计 whitespace 例外，不启用 LFS。当前容量不要求删除、压缩、改写或外置 raw。

### 6.2 `core.autocrlf=true` 会污染 6 个冻结 blob

以 `git hash-object --stdin-paths` 只读模拟默认 clean filter 时，8,745 个允许文件中 6 个会改变 blob 字节：

- `experiments/mcsk_v0/frozen/dh-pilot-01-v1.json`
- `experiments/mcsk_v0/frozen/negative-gates-v1.json`
- `experiments/mcsk_v0/results/candidate-ledger.json`
- `experiments/mcsk_v0/results/codex-acceptance.json`
- `experiments/mcsk_v0/results/E0-preflight.json`
- `experiments/mcsk_v0/results/hard-account-summary.json`

用命令级 `git -c core.autocrlf=false hash-object` 模拟时 8,745/8,745 均与原始字节一致。现有 `.gitattributes` 又为完整证据路径设置 `-text`，使该约束跨 checkout 配置可复现。E2 的 `git add` 仍带 `-c core.autocrlf=false` 作双重防护，并在 commit 前逐 blob 对照 index OID 与 raw-working-tree OID。不得使用默认 `git add`。

### 6.3 Windows read-only 元数据不进入 Git tree

当前 PILOT-01 450 个归档文件全部为 read-only；PILOT-02/03 各有 5 个冻结绑定文件为 read-only。PILOT-02 的旧批基线检查和 PILOT-03 的 bootstrap 会检查这些位。Git blob/tree 不保存 Windows read-only 属性；干净 checkout 必须先以文档化步骤恢复这些元数据，并以 `core.autocrlf=false` 检出，才能重跑相同 verifier。当前工作区提交不会改变现有 read-only 属性，因此确认后的本地 post-commit 回归可直接执行。

## 7. E1 精确 include / exclude

### 7.1 允许闭包（现有文件 8,745）

以下是唯一允许扩展为逐文件 pathspec 流的锚点；实际 `git add` 不直接传目录或 glob，而是先只读展开、按 `(casefold, exact)` 排序、复核文件数/聚合，再逐文件通过 stdin 传给 Git：

```text
docs/theory/minimum-complete-society-kernel.md
docs/theory/mcsk/k0-owner-decisions-evidence.md
docs/theory/mcsk/k1-causal-kernel.md
docs/theory/mcsk/k2-social-reproduction.md
docs/theory/mcsk/k3-mining-town-slice.md
docs/theory/mcsk/k4-verification-counterfactuals.md
docs/theory/mcsk/k5-owner-review-audit.md
docs/theory/social-emergence-simulation-framework.md
docs/theory/mcsk/runs/v0-dh-pilot-01.md
docs/theory/mcsk/runs/v0-dh-pilot-02.md
docs/theory/mcsk/runs/v0-dh-pilot-03.md
experiments/mcsk_v0/
experiments/mcsk_v0_pilot_02/
experiments/mcsk_v0_pilot_03/
```

展开规则只排除 `**/__pycache__/**`、`**/*.pyc`、`**/*.pyo`；不得排除 raw、results、frozen、README、代码、测试或 verifier。允许闭包的基准聚合为：

`c99d37b18a6dedeb328d2767613d7906d43c36cc54cf763c6d1b82ec5382a105`

本文另作为单一精确 pathspec：

`docs/theory/mcsk/runs/v0-evidence-baseline-audit.md`

本文不进入上述证据聚合，避免自引用哈希。本文最终大小固定为 `00034609` bytes。故“允许闭包 + 本文”的规模是 8,746 文件、`338342823` bytes。

### 7.2 完整 verifier/link 闭包所需的 46 个额外文件

精确逐文件清单已经冻结在 `experiments/mcsk_v0/frozen/protected-paths.sha256`，不得用 glob 替代、扩大或缩小：

| 路径组 | 文件 | bytes | 当前状态 |
|---|---:|---:|---|
| `docs/narrative/story-generation.md` | 1 | 纳入下方合计 | untracked；当前禁止暂存；同时是 K1/K3 链接目标 |
| `docs/research/story-generation/*` | 7 | 纳入下方合计 | untracked；当前禁止暂存 |
| `prototype/narrative_mvp/*` 精确清单 | 38 | 纳入下方合计 | untracked；当前禁止暂存 |
| 合计 | 46 | 342,542 | 46/46 hash 匹配 |

其冻结聚合算法以 `environment-baseline.json` 为准（排序后 LF 连接且无末尾 LF），当前 aggregate：

`09c4d9a23d78b7912c2ef8fbe70c3f812aa7ed6c33d7723d3448a41caf6737f5`

加入这 46 个文件后，8,791 个现有文件按本文统一的带末尾 LF 算法聚合为：

`b0af4e7a543b980442566a68414b6a4d9cfa3603ff99d2288ee3c38962832f2e`

“完整 verifier/link 闭包 + 本文”的规模是 8,792 文件、`338685365` bytes；再加入 1,958 bytes 的根 `.gitattributes`，最终精确 staged 规模是 8,793 文件、`338687323` bytes。

### 7.3 永久 exclude

无论 Owner 如何决定 46 个 protected 依赖，以下均不得暂存：

- 4 个 tracked modified 用户文件（见 §2.1）。
- 6 个 non-closure MCSK/P1 文档（见 §2.1）。
- 27 个 ignored PILOT-01 pyc，以及 §2.1 的 5 个未忽略 PILOT-03 pyc / 全部 `__pycache__`。
- §2.1 的 9 个 DH-PILOT-04 预注册工作流文件。
- `.git/**`、dangling objects、`tmp_obj_*`。
- 任何审计完成后新出现、未进入已确认精确集合的文件。

## 8. Owner 决策记录

### 方案 A：允许纳入 46 个冻结 protected 依赖

这是满足原 Outcome 中“干净提交树 link-closed，三批 verifier 可复核”的唯一不改写证据本体方案。授权必须明确覆盖 `protected-paths.sha256` 当前 46 个精确路径；不授权其它 `docs/narrative`、`docs/research` 或 `prototype` 文件，也不授权修改这些文件。

**Owner 确认记录：2026-07-17 已确认方案 A，并在收到 §11 的完整内容、作用范围和 8,793 文件预计规模后回复“允许 继续”。** §10 的 46 个逐路径清单与 §11 的单一根 `.gitattributes` 即完整新增授权边界，46/46 当前哈希仍命中。

最终方案创建 1 个原子归档提交、8,793 文件。§11 的根 `.gitattributes` 已按授权原文创建；证据文件本体与 `b0af...` 聚合不变。

### 方案 B：维持原禁止范围

停止在 E1，不创建分支、不暂存、不提交。此时可保留本文作为审计结论，但不能宣称已建立可复现、link-closed 的 Git 证据基线。仅在当前脏工作区运行 verifier 会因 46 个未跟踪文件残留而产生“现地 PASS”，不能证明 commit tree 自包含。

### 不可选方案

- 修改 frozen、verifier、K1/K3 链接或既有报告来规避依赖：超出授权且破坏冻结证据。
- 删除、压缩、重写或外置 raw：当前无容量必要，也被明确禁止。
- 把 PILOT-03 限制归因应用于旧批：禁止。

## 9. Owner 确认后的 E2 执行方案

Owner 已确认方案 A 与 §11 的根 `.gitattributes` 精确内容；按以下顺序执行：

1. 重新读取 `git status --short --branch`、HEAD、staged；若 HEAD、证据文件或 protected manifest 漂移，停止并回到 E0。
2. 重算三批 450 / 2,409 / 5,878 文件聚合、r7 `6/6`、K4 `41/41`、K5、protected `46/46` 与完整闭包 `8,791 / b0af...`；复核 `.gitattributes` 的 SHA-256、字节数及属性命中边界。
3. 创建并切换到 `codex/mcsk-v0-evidence-baseline`；不使用 stash/reset/clean。
4. 在内存中生成 8,793 个已确认的精确 repo-relative paths（8,791 个证据文件、本文、根 `.gitattributes`）；以 NUL 分隔逐文件传给：

   ```text
   git -c core.autocrlf=false add --pathspec-from-file=- --pathspec-file-nul
   ```

   不使用 `git add .`、目录 pathspec、glob 或临时 pathspec 文件。
5. 运行 `git diff --cached --check`；要求 exit 0。
6. 核对 staged 精确集合、文件数、总 bytes；默认 filter 会变化的 6 个文件必须在 index 中仍与原字节一致。
7. 对每个 staged blob 比较 `git -c core.autocrlf=false hash-object --path` OID 与 index OID；要求 8,793/8,793 一致。另重算不含本文和 `.gitattributes` 的证据聚合，要求 `b0af...` 不变。
8. 创建一个提交：`archive(mcsk): add V0 evidence baseline`。不推送、不合并、不改写历史。
9. 提交后记录 branch、commit SHA、tree SHA、`git show --stat --summary` 和完整提交文件清单。
10. 重新运行 §5 的三批 verifier、旧批 `--check --run-verifiers`、r7 `6/6`、K4 `41/41`、严格 UTF-8/JSON、本地链接、冲突标记、cache/recovery、归档聚合与 `git fsck --full --strict --no-reflogs`。
11. `git status` 只允许保留 §2.1 的 4 个 tracked modifications、6 个 unrelated theory 文档、9 个 DH-PILOT-04 预注册文件、5 个既有未忽略 PILOT-03 pyc 和 27 个 ignored PILOT-01 pyc；不得残留 staged、恢复文件或本轮新增缓存。

若任一步失败，定位最早的闭包、链接、哈希、容量、暂存污染或 verifier 问题；不得删除证据、改写冻结结果或放宽 verifier 通过检查。

## 10. 附录 A：需 Owner 额外授权的 46 个精确 pathspec

以下逐行复制自 `experiments/mcsk_v0/frozen/protected-paths.sha256`。Owner 对方案 A 的授权只覆盖这些精确路径和当前哈希；执行 E2 时从冻结清单读取并逐文件传入 Git，不按目录或 glob 扩大范围。

```text
4c3af44079fc70a4934d60737178a67b2ecc40153e3590a16e66816ef1ac1668  docs/narrative/story-generation.md
242a3acdd6c6932f15e5d0ce2a9d5e7da7a3dbbb1eb3788d28b1b65409abb845  docs/research/story-generation/coverage-matrix.md
26ffe3910ed6bfd74199ed9ab0478e45ae965cdb0019dbd46fbca63456a16625  docs/research/story-generation/methodology.md
3697b2f51c130e1a8dc8c33139eef13d54a6950a2e88fc4ff7dddde125f31320  docs/research/story-generation/README.md
be637b851b396137bf9c3242592b5348204bbcafd9c6d298a412751f7b7a678c  docs/research/story-generation/risks.md
2b33b1d25e774b4c2aa9c31a4402d957b936e349571d56c79aca0f219d734275  docs/research/story-generation/sources.json
e75c6c76a9a894cbddc9dee3e26794253be9b4e85893101f0677f7677f7ad5f2  docs/research/story-generation/story-pattern-ontology.md
1c30f10b02f7bc9ba6d535379613c1a57a2d7c4294b253f428b8f439f1294848  docs/research/story-generation/story-pattern-ontology.v0.1.0.json
7552add90fca18c2d161ba229f0bce5ed88e894a2a344d756e8848c9abae7a99  prototype/narrative_mvp/fixtures/dead_actor_backfill_rejected.json
83aecb7e5469099d96d0dfbe23e30fc37456281014c2c145270c5a57b7c382f8  prototype/narrative_mvp/fixtures/heroic_defense.json
8252d0828e2eff73334973afb79ead952c85d77ee19d3cfe93d02022692c585e  prototype/narrative_mvp/fixtures/mining_tragedy.json
77db2252c9c5ba43d9e0069ba2d5f69f540c1f4e8eff196536be5c0a716942df  prototype/narrative_mvp/fixtures/self_trace_next_cycle.json
06fd4bda0dff8e561497f8725c937e68b0b2cbb3cb951d2571891d5d2f249eff  prototype/narrative_mvp/fixtures/unfinished_migration.json
871e684f13aa5f8e63c2938ef1ebe33af62b55a8019e6f3e1441ff4d0f0f0206  prototype/narrative_mvp/golden/dead_actor_backfill_rejected.semantic.json
f755ea9c269225d772fd06785679017d26e9f119d5764824cc69ae7ad7023ac8  prototype/narrative_mvp/golden/heroic_defense.semantic.json
d0a49a55a84e2b0c3be41e3867fec6e044a4b20b55380ec9b7a38dd71b365a82  prototype/narrative_mvp/golden/mining_tragedy.semantic.json
83ef1479c9d4c1d0c91d45f8cbe736420363a65970d27f010b9446dc20a6fa03  prototype/narrative_mvp/golden/self_trace_next_cycle.semantic.json
0218af8d1f3631346a6fad09588e22172c5a8e2ac8d9c15c8829f0754255083a  prototype/narrative_mvp/golden/unfinished_migration.semantic.json
ff9adf7b3c7b6db2e4e06fa86d075f859e05f3bd6b7bfdb91686153398557d3d  prototype/narrative_mvp/narrative_mvp/__init__.py
82b8f743304d252ff800c63a871e3eaadd8c06b9d152271f3ea88c36efc2b48e  prototype/narrative_mvp/narrative_mvp/contracts.py
2a958410c3ec4e9a9646c8104f9355214463eee00eecfd9ca40f45c37e7186bd  prototype/narrative_mvp/narrative_mvp/engine.py
abf5d33cf5f9266db7693b764caf131c5cc1c7e2f9a6230048cdf7996e018d8a  prototype/narrative_mvp/narrative_mvp/errors.py
473f25e92a0a2cb6d34b58dcb1cefb30a01da05845e85988bcf41dfccc044d4e  prototype/narrative_mvp/narrative_mvp/fact_graph.py
a3a8c031d6811827f1297140ac485ea6855ea945b0f61186b645e0ddf8681733  prototype/narrative_mvp/narrative_mvp/io.py
80bb8909199b765a4d5788ddee23079ee690cd5f01f199d41667ffa95fb076ad  prototype/narrative_mvp/narrative_mvp/validation.py
ec94eecd50817b2093695eb709f7137a730128409bc9b26d6033b7f51462fbdb  prototype/narrative_mvp/pattern_packs/echo_reforged_core_v1.json
a87b8e787c013e476c4fe6f5c484d6635a934e06c39b31f175e46c6e65e0c344  prototype/narrative_mvp/README.md
1f0e0b0c62b4d6e1d36d5ef783382c482843c11d7a3a1f4bdb7011b5564ee922  prototype/narrative_mvp/schemas/audience_belief.schema.json
dece25d796e4f9fa90d8f0dc4152124ac9cebf3700dcf0a2c969cb0b7daf5963  prototype/narrative_mvp/schemas/backfill_proposal.schema.json
3f9b54a9f8a59afbd33e223b231ee6368743da34483b3603230ff12316caef42  prototype/narrative_mvp/schemas/causal_link.schema.json
67e196d171c0d4e0fcad60ade81d94455ed37fb3148862aa21047fdbc188582e  prototype/narrative_mvp/schemas/event_journal.schema.json
fd7006c6c95b3a5659d6d408c70e3d1be105b88758ec131a3db61ae387e6956d  prototype/narrative_mvp/schemas/event_record.schema.json
d13b0485aa3293d0d878f5f2fa4d3123836e902cdd17c68cc2eb739c0a273bf4  prototype/narrative_mvp/schemas/fact.schema.json
63864faf3872fdfa7543230280cb171bd9797308cce0bd05c8f453b99e18d9ea  prototype/narrative_mvp/schemas/fact_graph.schema.json
ea0b8c939a733951fb2bab5925437ae1cb9d754ece99ed22fe5bace7d9cda2a4  prototype/narrative_mvp/schemas/fallback_pattern.schema.json
3a87b7c88dfefb65f240e5b6df53214952f261d8c439501feee9c4c4796faf51  prototype/narrative_mvp/schemas/generation_result.schema.json
ce12ed4b0c1d95c429ff7aaac8a3ed26d36334d93f896176a2fc87210b1b049a  prototype/narrative_mvp/schemas/pattern_pack.schema.json
ee8051b78d8f1f67ce6c36d34564a300c4c670918ac25dcc3595ce4244d45e02  prototype/narrative_mvp/schemas/ruleset.schema.json
adfbe16e3044c7e75266a379b711a6579bdaa6b4b216fc123bf0288e5a674e87  prototype/narrative_mvp/schemas/story_artifact.schema.json
7517ff03c19f80088b3df15c718f0eabc2ffb349953648b33f7bdde3564fd543  prototype/narrative_mvp/schemas/story_pattern.schema.json
d29baa008d76c8b0b429becd1f3f61c5e296689ab1c74bd32abcc19c11063cde  prototype/narrative_mvp/tests/test_runtime_invariants.py
9bcbc6aa8e3551163c52384b7f2c66d9d314ffa95d0dfc8926977d9c754361b8  prototype/narrative_mvp/tests/test_semantic_goldens.py
d0b55c8597de391b7f6f69c29cacef20d60dcd2f768cf6bca11f288f060cc3bb  prototype/narrative_mvp/tools/_common.py
612a62b8cf731c91718ab0714919a42ab0c5e97188cd64e9d4e77b92af30c32f  prototype/narrative_mvp/tools/evaluate.py
ded4a886885004a8f1c52cef7baec9d349d578c3cc3fa7139db368f9c5d223f5  prototype/narrative_mvp/tools/replay_fixtures.py
4c6979e89537c03735b1d19143e0b9377c82df66394a8919751eb4ff4ba59f16  prototype/narrative_mvp/tools/validate_packs.py
```

## 11. 附录 B：E2 whitespace / EOL 元数据决策门

### 11.1 Git 原生命令确认的失败

在任何分支创建或暂存前，用 `git -c core.autocrlf=false diff --no-index --check -- NUL <path>` 逐个确认：默认 whitespace 规则会报告 24 个既有问题并返回非零。

- 16 处 `trailing whitespace`：都是 Markdown blockquote 行末的两个空格，位于中央正文、K4、K5 和 PILOT-01 报告；这些双空格是 Markdown 强制换行语法，且文件受 r7/K5/报告哈希约束。
- 8 处 `new blank line at EOF`：位于 1 个 protected research 文档、5 个 PILOT-01 文件和 2 个 protected prototype 文件中的 8 个唯一文件；文件均受归档或 protected hash 约束。
- `space-before-tab` 为 0；其它 8,792 个计划文件未发现新的 whitespace 类型。

直接删除这些字节会改变 r7、K5、PILOT-01 或 protected 哈希，违反“不修改 frozen/raw/results/既有报告和结论”及聚合哈希不变要求。用命令行关闭全部 whitespace 检查虽不改文件，却不能证明字节级规则在未来 checkout 中可复现，也不满足默认 `git diff --cached --check` 闸门。

### 11.2 Owner 授权并创建的唯一 Git 元数据文件

Owner 已额外授权新增根 `.gitattributes`，仅对本次精确证据路径做三件事：

1. `-text`：阻止任何 `core.autocrlf` clean/smudge 转换，使冻结字节在不同 checkout 配置下保持一致。
2. `whitespace=-blank-at-eol` 或 `whitespace=-blank-at-eof`：只对 12 个已审计文件豁免对应的既有、哈希绑定格式；`space-before-tab` 等其它错误继续由 Git 检查。
3. `whitespace=cr-at-eol`：只对 §11.3 的 6 个原生 CRLF 文件声明 CR 是行结束的一部分，不豁免其它行尾空白。

批准并创建的内容如下：

```gitattributes
# MCSK V0 evidence is byte-hash bound; never normalize its line endings.
docs/theory/minimum-complete-society-kernel.md -text whitespace=-blank-at-eol
docs/theory/social-emergence-simulation-framework.md -text
docs/theory/mcsk/k0-owner-decisions-evidence.md -text
docs/theory/mcsk/k1-causal-kernel.md -text
docs/theory/mcsk/k2-social-reproduction.md -text
docs/theory/mcsk/k3-mining-town-slice.md -text
docs/theory/mcsk/k4-verification-counterfactuals.md -text whitespace=-blank-at-eol
docs/theory/mcsk/k5-owner-review-audit.md -text whitespace=-blank-at-eol
docs/theory/mcsk/runs/v0-dh-pilot-01.md -text whitespace=-blank-at-eol
docs/theory/mcsk/runs/v0-dh-pilot-02.md -text
docs/theory/mcsk/runs/v0-dh-pilot-03.md -text
docs/theory/mcsk/runs/v0-evidence-baseline-audit.md -text
docs/narrative/story-generation.md -text
docs/research/story-generation/** -text
prototype/narrative_mvp/** -text
experiments/mcsk_v0/** -text
experiments/mcsk_v0_pilot_02/** -text
experiments/mcsk_v0_pilot_03/** -text
experiments/mcsk_v0/frozen/dh-pilot-01-v1.json whitespace=cr-at-eol
experiments/mcsk_v0/frozen/negative-gates-v1.json whitespace=cr-at-eol
experiments/mcsk_v0/results/E0-preflight.json whitespace=cr-at-eol
experiments/mcsk_v0/results/candidate-ledger.json whitespace=cr-at-eol
experiments/mcsk_v0/results/codex-acceptance.json whitespace=cr-at-eol
experiments/mcsk_v0/results/hard-account-summary.json whitespace=cr-at-eol
docs/research/story-generation/coverage-matrix.md whitespace=-blank-at-eof
experiments/mcsk_v0/.gitignore whitespace=-blank-at-eof
experiments/mcsk_v0/mcsk_v0/__init__.py whitespace=-blank-at-eof
experiments/mcsk_v0/README.md whitespace=-blank-at-eof
experiments/mcsk_v0/tests/__init__.py whitespace=-blank-at-eof
experiments/mcsk_v0/tests/test_negative.py whitespace=-blank-at-eof
prototype/narrative_mvp/tests/test_semantic_goldens.py whitespace=-blank-at-eof
prototype/narrative_mvp/tools/replay_fixtures.py whitespace=-blank-at-eof
```

最小修正后只读核验结果：1,958 bytes，SHA-256 `3d5a21f3cf05efa72d024ddf59b6eeeb72cebb9305f8f1179cd67e72c7823e57`，UTF-8/LF、末尾 LF。证据根均命中 `text: unset`；4 个 Markdown 双空格文件只命中 `whitespace=-blank-at-eol`，8 个空白 EOF 文件只命中 `whitespace=-blank-at-eof`，6 个原生 CRLF 文件只命中 `whitespace=cr-at-eol`；无关 `README.md`、6 个 non-closure MCSK/P1 文档和 `.gitattributes` 自身均未命中。`.gitattributes` 不进入三批证据聚合，r7/K5/protected/三批归档哈希必须保持不变。

### 11.3 首次 staged whitespace 闸门与最小修正

首次 8,793/8,793 精确暂存后，证据闭包仍为 `b0af...`，但原样 `git diff --cached --check` 返回 2：共 45,545 个 `trailing whitespace` 报告，且只覆盖以下 6 个文件的每一行：

- `experiments/mcsk_v0/frozen/dh-pilot-01-v1.json`：2,536 行
- `experiments/mcsk_v0/frozen/negative-gates-v1.json`：83 行
- `experiments/mcsk_v0/results/E0-preflight.json`：55 行
- `experiments/mcsk_v0/results/candidate-ledger.json`：26,796 行
- `experiments/mcsk_v0/results/codex-acceptance.json`：13,971 行
- `experiments/mcsk_v0/results/hard-account-summary.json`：2,104 行

这 6 个文件正是 §6.2 识别的原生 CRLF 文件。`-text` 正确保住了 CRLF 原始字节，但 Git whitespace 引擎在没有 `cr-at-eol` 时把每个 CR 当作尾随空白。故只向上述 6 个精确路径追加 `whitespace=cr-at-eol`；该规则把 CR 识别为 EOL 的一部分，不允许 CR 前的空格，也不关闭 `blank-at-eol`、`blank-at-eof` 或 `space-before-tab`。证据本体和已暂存证据 blob 均未改动。修正后的 `.gitattributes` 与本文以两个精确 pathspec 重新暂存；第二次原样运行 `git diff --cached --check` 已 exit 0、stdout/stderr 均为 0 bytes。本文最终重暂存后仍须重复同一闸门，只有再次 exit 0 才提交。
