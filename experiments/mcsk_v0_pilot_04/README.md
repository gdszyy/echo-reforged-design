# MCSK V0 DH-PILOT-04 预注册包

当前状态：V4 设计字段已获 Owner 批准并保持内容级 `FROZEN`；MCSK V0 证据基线 commit `72f5ab870a68f63c7cecd394b0c1442485ebac25` 已完成并验证；完整独立静态审查为 **content-ready**。本预注册包尚未进入独立 prereg freeze commit，因此仓库级状态为 **Needs Owner Decision**，不得称为 repository-frozen 或 time-anchored。本目录只包含设计、冻结枚举、独立静态审计和测试；没有正式 runner、`raw/` 或 `results/`，也没有执行任何正式条件，Pilot04 为 **NOT RUN**。

PILOT-04 检验更窄命题：直接负载动作受限时，如果同一决策边界存在由普通对象、位置、身体、路径和时间事实产生、Q ON/OFF 一致且实际可执行的替代 affordance，Q-request/Q-clue 的候选差异能否传播到同 pair 的 selection 或 attempt-operation。主判定只使用 `PM1-DIRECT-BLOCKED-SUBSTITUTE-EXECUTABLE`；正控制和负边界控制分别报告，不能给主 PASS 补 witness。

## 文件

- `protocol.py`：纯数据枚举器；确定性计算槽、tape、矩阵、数量和 SHA 证书，不导入或执行世界。
- `frozen/protocol-preregistration.json`：枚举器的冻结输出，当前 freeze state 为 `FROZEN`。
- `audit_prereg.py`：独立静态审计器；不导入枚举器、未来 runner 或负向注入实现。
- `prereg/decision-gate.json`：V4 机制变化、Owner 批准记录及剩余证据基线门。
- `tests/`：枚举、SHA、唯一变量、affordance 边界和独立审计测试。
- [决策级预注册](../../docs/theory/mcsk/runs/v0-dh-pilot-04-prereg.md)：人类可读契约。

## 枚举结果

以下数量由 `protocol.py --summary` 计算并由独立审计器重建：F 条件 64、R 条件 15,360、未来正式条件总数 15,424；R cell 1,536、比较边 9,216、Q 比较 3,072；三个物理角色各有 1,024 条 Q 比较和 32 个 Q strata，每个 stratum 固定 32 个计划 pair。随机条件为 11,008 个具名标量赋值，由 2,048 个唯一 SHA draw 支持。当前正式 raw/results 数均为 0。

## 安全命令

这些命令只枚举、读取或测试预注册，不执行正式条件：

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"

python -B experiments/mcsk_v0_pilot_04/protocol.py --check
python -B experiments/mcsk_v0_pilot_04/protocol.py --summary
python -B experiments/mcsk_v0_pilot_04/audit_prereg.py --quick
python -B -m unittest discover -s experiments/mcsk_v0_pilot_04/tests -t experiments/mcsk_v0_pilot_04 -p "test_*.py" -v
```

`--quick` 必须输出 `audit_scope=static_prereg_without_prior_archive_rehash`、`skipped_checks=["PRIOR-ARCHIVE-AGGREGATES"]` 和 `verdict=PARTIAL`。`--quick --require-ready` 必须退出 2，不能把跳过旧批重哈希的结果提升为 READY。省略 `--quick` 会额外重建前三批 8,737 个直接闭包文件的聚合 SHA；仍不会运行 writer 或正式条件。只有完整 `python -B experiments/mcsk_v0_pilot_04/audit_prereg.py --require-ready` 在全部静态门通过时预期退出 0；这里的 READY 只表示内容审计通过，不表示已提交或已取得独立时间锚。

## 冻结与未来入口

V3 已有 `release_held_object` 原语，但没有普通近侧承托面事实、Q ON/OFF 恒定的候选投影和对应结算映射。该缺口是 V4 机制变化，不是新增物理区组。Owner 批准只允许把这一通用 delta 冻结为未来独立 runner 的输入；不授权预览结果、改 seed/tape、改阈值、删竞争候选、强制选择、提高 Q 奖励或执行正式 batch。

Owner 已于 2026-07-17 批准 V4 设计字段冻结，但明确不授权正式 batch。MCSK V0 证据基线 commit 已满足；本预注册包是否创建独立 prereg freeze commit 仍待 Owner 决策。未来若另获正式执行授权，仍须新建隔离 runner 冻结版本并通过同一静态审计。正式执行必须另行进入未来入口；本目录不得直接增加 runner、`raw/` 或 `results/`。
