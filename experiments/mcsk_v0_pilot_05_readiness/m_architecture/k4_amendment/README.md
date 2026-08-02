# K4 / M 条件证伪增补包

本目录落实 Owner 对 M scoped conditional falsifier 的窄授权。它是未来 Pilot05 M 证据的治理层，不是 proposal、prereg、formal runner 或实证结果。

## 当前状态

- M 架构：`M_MEASUREMENT_ARCHITECTURE_QUALIFIED`；
- K4/M 增补：`K4_M_SCOPED_CONDITIONAL_FALSIFIER_EFFECTIVE`；
- 当前 M 实证 verdict：`NOT_AVAILABLE_NO_PILOT05_BATCH`；
- 下一门：`READY_FOR_SEPARATE_PILOT05_PROPOSAL_DECISION`；proposal 仍未授权、未创建。
- 独立复核：validator **PASS 117/117**；对抗测试 **PASS 35/35**，其中包含 caller-supplied rule rebinding 攻击。

## 文件

| 文件 | 作用 |
|---|---|
| [k4-m-scoped-conditional-falsifier-amendment.md](./k4-m-scoped-conditional-falsifier-amendment.md) | Owner 授权后生效的 M-only K4 权威增补文本 |
| [owner-authorization.json](./owner-authorization.json) | “授权”原文、所回答的明确决策和扩权禁止项 |
| [m-scoped-falsifier-rule.json](./m-scoped-falsifier-rule.json) | 增补范围、资格门、四类结论与固定判定顺序 |
| [classifier.py](./classifier.py) | 纯函数分类器；不读仓库、不生成或选择证据 |
| [amendment-assessment.json](./amendment-assessment.json) | 生效状态、当前无实证 verdict 和历史不变量 |
| [locked-hashes.sha256](./locked-hashes.sha256) | 五份权威/可执行对象的 exact-byte 清单 |
| [independent_validator.py](./independent_validator.py) | 独立重建规则、真值表、散列和保护边界 |
| [tests/test_amendment.py](./tests/test_amendment.py) | 分类与篡改对抗测试 |

## 只读复核

```powershell
python -B experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/independent_validator.py --repo-root . --require-pass
python -B -m unittest discover -s experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/tests -p "test_*.py" -v
```

任何未来 evidence 输入必须来自另行授权并在运行前冻结的 Pilot05 M batch；当前合成架构 fixture 明确不合格。
