# MCSK V0 第二批目标盲模拟

本目录是隔离的 `DH-PILOT-02-v1`。它扩大独立 SHA-256 条件，增加严格的 F4 `MEM-only` 回忆检查、两个领域无关物理可行性区组和 18 项负向拦截；不修改或重新解释第一批 `INCONCLUSIVE`，也不接入产品代码。

模拟器只消费清单的 `generator_visible` 投影。标签、展示和判定位于轨迹哈希之后；独立 E5 审计器只用 Python 标准库，且不导入运行时、batch 或负向注入实现。没有 API、LLM、导演、历史补全、社会识别器、代理奖励或数值结果评分。

## 冻结边界

- 第一批 450 个归档内容文件及报告由 [`pilot-01-baseline.json`](./frozen/pilot-01-baseline.json) 和 [`pilot-01-archive.sha256`](./frozen/pilot-01-archive.sha256) 锁定，全部只读；第一批仍由其原始 [`verify_archive.py`](../mcsk_v0/tools/verify_archive.py) 验证。
- [`protocol-preregistration.json`](./frozen/protocol-preregistration.json) 是运行结果出现前唯一写入的目标盲协议快照，完整保存 2,354 条预期日志、1,280 个区组内配对和 1,024 个随机标量证书。
- `dh-pilot-02-v1.json` 是 E1 退出时生成的第二阶段实现清单，绑定运行时、独立审计器、工具、测试、README、E0 快照和 18 项负向清单。两个冻结阶段都拒绝覆盖。
- `protocol.py` 的 F/R 主整数仅由批次 ID、条件种类和槽位经 SHA-256 派生；R 臂名不进入随机键，物理区组进入随机键，任何配对都只发生在同一槽、tape 和区组内。

矩阵固定为 16 个 F 槽 × `VIS/HID`（32 条）、16 槽 × 4 tape × 2 物理区组 × 18 静态臂（2,304 条）和 18 条 E4（总计 2,354 条）。正式 F 总是完整运行 F1–F4；没有形成也是保留的正式结果。

## 状态口径

- `PASS`：已进入的结构阶段满足冻结因果责任，不代表出现预期社会结果。
- `FAIL`：硬闸门、唯一变量、知识边界、来源账或零差异契约失败。
- `INCONCLUSIVE`：阶段已进入，但自然形成、回忆或正向候选贡献没有得到证据。
- `NOT ENTERED`：冻结前置状态不存在，静态超集记录仍保留。

形成缺失、未回忆、无相关候选、候选未选、合法放弃、有来源的物理尝试失败、物理完成和未进入分别记账。实验完成不等于机制通过，也不等于生产实现完成。

## 完整命令

所有命令从仓库根目录执行。正式写入命令都拒绝覆盖，且必须保持下列顺序。

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"

python experiments/mcsk_v0/tools/verify_archive.py `
  --manifest experiments/mcsk_v0/frozen/dh-pilot-01-v1.json `
  --protected-manifest experiments/mcsk_v0/frozen/protected-paths.sha256 `
  --report docs/theory/mcsk/runs/v0-dh-pilot-01.md `
  --repo-root .

python experiments/mcsk_v0_pilot_02/tools/capture_pilot01_baseline.py `
  --check --repo-root .

python experiments/mcsk_v0_pilot_02/tools/freeze_protocol.py `
  --summary

python -m unittest discover `
  -s experiments/mcsk_v0_pilot_02/tests `
  -t experiments/mcsk_v0_pilot_02 `
  -p "test_*.py" -v

python -m unittest discover `
  -s experiments/mcsk_v0_pilot_02/auditor/tests `
  -t experiments/mcsk_v0_pilot_02 `
  -p "test_*.py" -v

python experiments/mcsk_v0_pilot_02/tools/preflight.py `
  --phase before-freeze --repo-root . --summary

python experiments/mcsk_v0_pilot_02/tools/freeze_manifest.py

python experiments/mcsk_v0_pilot_02/tools/preflight.py `
  --phase after-freeze --repo-root . --summary

python experiments/mcsk_v0_pilot_02/tools/run_batch.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json `
  --batch F

python experiments/mcsk_v0_pilot_02/tools/audit_formation.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json

python experiments/mcsk_v0_pilot_02/tools/run_batch.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json `
  --batch R

python experiments/mcsk_v0_pilot_02/tools/run_batch.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json `
  --batch E4

python experiments/mcsk_v0_pilot_02/tools/audit_results.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json `
  --check-only

python experiments/mcsk_v0_pilot_02/tools/audit_results.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json `
  --write

python experiments/mcsk_v0_pilot_02/tools/verify_archive.py `
  --manifest experiments/mcsk_v0_pilot_02/frozen/dh-pilot-02-v1.json `
  --report docs/theory/mcsk/runs/v0-dh-pilot-02.md

git diff --check
```

原始 F/R/E4 日志位于 `raw/`，批次提交摘要和八个 E5 重建产物位于 `results/`。最终解释、限制和下一批建议归档在 [`v0-dh-pilot-02.md`](../../docs/theory/mcsk/runs/v0-dh-pilot-02.md)。
