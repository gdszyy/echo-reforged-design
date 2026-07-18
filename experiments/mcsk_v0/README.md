# MCSK V0 目标盲本地实验

本目录实现隔离的 `DH-PILOT-01-v1`。它只验证 r7 的私人因果状态、精细度守恒、局部线索、来源经历、无请求前瞻片段和只读标签契约；不接入游戏代码，不使用 API、LLM、故事导演、历史补全或社会识别器生成轨迹。

## 证据边界

- 生成器只读取冻结清单的 `generator_visible` 区域。后置称谓与展示配置位于 `audit_only`，由独立的 [`posthoc.py`](./mcsk_v0/posthoc.py) 在原始轨迹散列完成后处理。
- 私人状态只能由 T0 的实际观察痕迹、主体自己的解释与一个通用的相邻角色绑定变换形成。实现中没有社会专用状态、任务、队列、动作、结果池、代理奖励或数值结果评价。
- 候选选择只在已经生成且有父因的候选之间使用冻结的事件键随机顺序；每个候选仍保存父序列、一次局部变化、处境张力、可供性、预期局部可观察变化和未选替代。
- F 固定 8 个槽位、每槽 `VIS/HID` 两臂，共 16 条；R 固定 8×3×16=384 条静态超集记录。缺少准入状态的槽位也生成 `NOT_ENTERED` 原始记录。E4 固定 9 条故意失败记录。最终原始日志总数必须是 409。
- F 运行四个完整认知 tick，不因状态已经形成而提前停止。每个可见槽最多选择一个检查点：最早 `FWD`，否则最早 `MEM`。隐藏臂只作来源身份控制，不能独立挑选。
- `MEM` 只准入 CF-14G 与 AB-LABEL-01；`FWD` 才准入 Q/M/P。R 使用三套与 F 独立的随机带，并在所有配对臂中共享同名随机条件。

## 状态口径

`PASS` 只说明已经进入的阶段满足相应因果责任，不表示出现了任何期待的社会结果。

- `FAIL`：硬闸门或要求的零差异失败。
- `INCONCLUSIVE`：阶段已进入，但自然形成或正向因果贡献没有得到证据。
- `NOT ENTERED`：冻结前置条件不存在，阶段未运行。
- 候选未选不会把候选贡献判失败；此时尝试与结算为 `NOT ENTERED`。
- 有普通父因的放弃，以及有来源的物理尝试失败，均可通过因果记账；它们不等于目标结果成功。

## 完整命令

所有命令从仓库根目录执行。正式批次工具拒绝覆盖已有证据。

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

冻结输入位于 [`frozen/`](./frozen/)，逐运行证据位于 `raw/`，机器汇总位于 `results/`。正式结果和 Codex 判定归档到 [`v0-dh-pilot-01.md`](../../docs/theory/mcsk/runs/v0-dh-pilot-01.md)。

