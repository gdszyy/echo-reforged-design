# REQ-20260720-m-runtime-design：M 运行时系统设计交付

状态：Complete  
负责人：Codex  
最后更新：2026-07-20  
当前里程碑：M5（已归档）

## 交付结论

M 已从合成测量架构转化为 implementation-grade 系统契约和可执行 reference：NPC 对自己实际感知且能归因到具体来源的早先事件形成私人记忆；当同一来源主体的当前请求或可见线索到达时，该记忆可以增加一个现场普通 affordance 允许的候选。M 不表示好感、报恩、债务或义务，不选择动作、不保证执行，也不写世界。

状态边界：系统设计和 Python reference 完成；Godot production 未实现；当前无 Pilot05 empirical M verdict。

## 范围结果

已完成：

- 项目级交付驱动协作规范及机器记录；
- M 人类系统说明、机器契约、冻结 consumer policy、两阶段示例；
- 感知/普通原因/记忆事件三账本绑定重放；
- current-Q kind、recipient、decision、first-boundary 和 inbox revision 绑定；
- `SelectorInput` 与 `PrivateTraceSidecar` 物理分离；
- 确定性 reference、资源上限、独立 validator、哈希锁和对抗测试；
- Godot 组件/端口映射、已知生产缺口与下一轮选项；
- 根入口、MCSK 索引、M 运行报告和函数索引同步。

未执行：

- Pilot05 proposal、prereg、freeze、formal run、tag、release 或外部发布；
- Pilot04 历史证据或官方 `INCONCLUSIVE` 改写；
- r7 K0–K5 原始指纹改写；
- Godot production 集成或 empirical M 结论生成。

## 影响面

代码：新增隔离的 Python standard-library reference model、独立 validator 和测试。  
文档：新增 M 运行时系统设计、机器契约、协作规范和运行报告同步。  
测试：新增 56 项 runtime/contract tests 与 11 项 validator adversarial tests。  
auto index：涉及；`code-indexer` 已同步 3 个大文件（runtime、validator、runtime tests）。  
模块规范：涉及；由设计包 README 与 `system-contract.json` 承担。  
TODO/进度大盘：仓库无现有 TODO 大盘；由本归档卡记录。  
process insights：涉及；交付驱动规范已写入根 README 与机器记录。  
资产索引：不涉及。

## 里程碑

- [x] M0 需求澄清：Owner 要求取消微授权，直接交付并据成品复盘
- [x] M1 方案确认：采用隔离 reference design，不伪称现有 Godot production 接入
- [x] M2 实现完成：系统设计、契约、reference model、示例与决策日志完成
- [x] M3 验证完成：reference、独立 validator、对抗测试和历史兼容回归通过
- [x] M4 索引同步：根 README、MCSK 索引、M 运行报告、auto index 与需求卡同步
- [x] M5 收口归档：无临时文件，活动需求卡转入 archive

## 验收结果

- [x] Owner 能从交付物直接看懂系统在游戏里改变什么
- [x] 数据结构、组件职责、状态流、API、失败语义和接入边界可直接指导实现
- [x] reference 证明来源记忆只通过具名 consumer 改变候选，不直接触发行为
- [x] arm、mask、隐藏真值、社会标签、结果标签和全局随机不能进入 consumer
- [x] 手工状态、伪造记忆形成、跨 actor/Q replay、非法 Q kind 和资源放大均 fail closed
- [x] selector 输入不包含私有 provenance
- [x] 新旧验证全部通过，Pilot04/r7 冻结字节不变
- [x] 最终状态明确区分 reference design complete 与 production not implemented

## 验证账

| 验证面 | 结果 |
|---|---|
| consumer policy | PASS；冻结 limits 与六字段语义契约有效 |
| 两阶段 reference replay | 8/8 PASS；identified source 增加候选，identity unknown 不增加 |
| runtime + validator adversarial tests | 67/67 PASS（56 + 11） |
| runtime independent validator | 160/160 PASS；不导入/执行 reference |
| M architecture reference | 31/31 PASS |
| M architecture independent validator | 86/86 PASS |
| M architecture tests | 26/26 PASS |
| K4 M overlay independent validator | 117/117 PASS |
| K4 M overlay tests | 35/35 PASS |
| M target validator | 68/68 PASS |
| Pilot05 readiness validator | 340/340 PASS |
| readiness/M-target tests | 25/25 PASS |
| Pilot04 postmortem tests | 10/10 PASS |
| Markdown local links | 62 files / 405 local links / 0 errors |
| strict UTF-8 | 8,900 checked files / 0 errors |
| artifact lock / forbidden paths / pycache | 17 entries / 0 hash errors / 0 forbidden paths / 0 pycache |
| `git diff --check` | PASS；仅现有 Windows LF→CRLF 提示 |

## 决策记录

详细 `MRT-01`～`MRT-10` 见 `m_runtime_design/system-contract.json`。关键结果：

- 运行时 reference 与叙事 prototype、历史实验工具隔离；
- M 的效果边界固定在 pre-random/pre-selection candidate contribution；
- 来源身份只来自主体 perception-safe attribution；
- 记忆必须从三类 actor-scoped 账本重放，裸状态 helper 只允许测试；
- current Q 只允许请求/可见线索，并绑定 recipient、decision 和 first boundary；
- 私有 provenance 与六字段候选语义分路；
- K4 classifier 只属于离线验收；
- 内部可逆决策由 Codex 记录并推进，Owner 基于最终交付复盘。

## 已知生产缺口

- reference 只能证明所给账本自洽，不能证明它是 store 的完整原子前缀；生产需把 revision/head commitment 与 decision transaction 绑定；
- reference 能核对 `MemoryCauseRecord` commitment 和允许标签，不能证明上游没有错分原因；生产需由 typed EventJournal mapper 唯一产出并审计分类；
- reference 能校验 Q 绑定字段，不能跨独立调用保证 exactly-once；生产需原子 reservation/consume inbox；
- selector/sidecar 分离已在 reference 类型中实现，Godot 类型路由与 telemetry privacy gate 未实现；
- priority policy、eligible-source query、world-backed affordance provider、actor-private persistence/migration、通用 selector/attempt/settlement、LOD/concurrency/load/conformance 测试仍待生产实现。

## 收口清单

- [x] 无未归属临时文件
- [x] 无错误/过期文档留在活跃入口
- [x] 所有索引已更新
- [x] 测试证据已记录
- [x] 需求状态已同步
- [x] Owner 可从本卡和设计入口看懂系统意义、完成度与限制

