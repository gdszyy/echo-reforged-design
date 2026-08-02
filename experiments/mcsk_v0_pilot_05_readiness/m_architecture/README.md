# Pilot05 M 测量架构（非正式、非实证）

本目录只资格化 M 的测量接口：T0 来源状态作为普通私人状态进入具名 consumer，在完全相同的当前 Q 下，到达首个 concrete candidate-semantic endpoint。它不复用或修改 Pilot04 runner/schema，不是 Pilot05 proposal、prereg、formal 或 production 实现。

## 分层结论

- 技术架构：**`M_MEASUREMENT_ARCHITECTURE_QUALIFIED`**；
- 本目录根部的 spec/assessment 是 Owner 第二次授权前的 immutable qualification snapshot，其中 **`OWNER_THEORY_GOVERNANCE_DECISION_REQUIRED`** 与 `PROPOSED_ONLY_NOT_APPLIED` 保留为当时事实；
- 后续 Owner 已另行授权 [`k4_amendment/`](./k4_amendment/) 增补层，当前治理为 **`K4_M_SCOPED_CONDITIONAL_FALSIFIER_EFFECTIVE`**；
- 当前 empirical M verdict：**`NOT_AVAILABLE_NO_PILOT05_BATCH`**；
- Proposal / prereg / formal：**未创建、未授权、未执行**。

## 文件

| 文件 | 作用 |
|---|---|
| [architecture-spec.json](./architecture-spec.json) | 授权边界、因果链、fixed-Q 对照、endpoint、controls 与治理阻塞 |
| [architecture.py](./architecture.py) | 纯内存、结果中立的 reference qualification；不读 arm，不写文件 |
| [architecture-assessment.json](./architecture-assessment.json) | 技术 ready tuple、合成对照结果与 Owner 决策入口 |
| [independent_validator.py](./independent_validator.py) | 不导入/执行 reference 或 formal 的独立复算、AST 与保护库存审计 |
| [tests/test_architecture.py](./tests/test_architecture.py) | 扩权、污染、隐藏队列、proxy、formal 库存和严格 JSON 对抗测试 |
| [k4_amendment/](./k4_amendment/) | Owner 授权的 M-only 条件证伪增补、分类器、独立验证与对抗测试 |

## 只读复核

```powershell
python -B experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture.py --require-pass
python -B experiments/mcsk_v0_pilot_05_readiness/m_architecture/independent_validator.py --repo-root . --require-pass
python -B -m unittest discover -s experiments/mcsk_v0_pilot_05_readiness/m_architecture/tests -p "test_*.py" -v
```

主 M 合成 fixture 的零差异只是证明“零可以被合法测量且不会使架构资格失败”，不是 M 的实验结果。独立 C 正控必须改变同一 concrete endpoint；X 无关状态和 state-ID 置换不得改变它。
