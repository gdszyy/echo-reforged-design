# Echo Reforged - 游戏设计文档

> **项目状态**: 设计阶段；DH-PILOT-05 理论—测量预定义就绪审查已闭环，等待 Owner 选择科学目标
> **目标引擎**: Godot 4.x
> **当前焦点**: DH-PILOT-04 官方结论保持 INCONCLUSIVE；readiness 唯一结论为 OWNER_THEORY_DECISION_REQUIRED，未授权 Pilot05 proposal、freeze 或正式运行
> **最后更新**: 2026-07-20

## MCSK V0 运行状态

| 范围 | 归档/内容状态 | 机制或运行结论 | 当前边界 |
|---|---|---|---|
| [DH-PILOT-01](docs/theory/mcsk/runs/v0-dh-pilot-01.md) | archive verifier **PASS** | **INCONCLUSIVE** | 当前可复算的内部归档实验 |
| [DH-PILOT-02](docs/theory/mcsk/runs/v0-dh-pilot-02.md) | archive **PASS** | **INCONCLUSIVE** | 当前可复算的内部归档实验 |
| [DH-PILOT-03](docs/theory/mcsk/runs/v0-dh-pilot-03.md) | archive **PASS** | **INCONCLUSIVE** | 当前可复算的内部归档实验；限制归因不回写旧批 |
| [DH-PILOT-04](docs/theory/mcsk/runs/v0-dh-pilot-04.md) | **RUN COMPLETE**；archive/audit **PASS** | **INCONCLUSIVE** | prereg/runner 与结果证据已通过 [PR #1](https://github.com/gdszyy/echo-reforged-design/pull/1) 以 merge commit 合并至 `main`；非 independently time-anchored |
| [DH-PILOT-04 POSTMORTEM](docs/theory/mcsk/runs/v0-dh-pilot-04-postmortem.md) | analyzer/auditor **PASS**；**POST-HOC / EXPLORATORY** | **THEORY_REQUIRED**（不回写正式 verdict） | Pilot05 正式运行与 prereg freeze **NO-GO**；未产出 Pilot05 proposal |
| [DH-PILOT-05 READINESS](docs/theory/mcsk/runs/v0-dh-pilot-05-readiness.md) | definition/contract/independent validator **PASS** | **OWNER_THEORY_DECISION_REQUIRED** | Q/M/P 目标未获权威唯一选择；仅完成测量预定义，未创建或授权 Pilot05 proposal、freeze、formal run |
| production | **NOT IMPLEMENTED** | 不适用 | 隔离实验与纸面契约不等于生产系统 |

[MCSK V0 证据基线审计](docs/theory/mcsk/runs/v0-evidence-baseline-audit.md)绑定 Git 归档提交 `72f5ab870a68f63c7cecd394b0c1442485ebac25`。Pilot01–03 的归档字节和机制 INCONCLUSIVE 结论保持不变。Pilot04 prereg A 为 `47fbfae07035a96c5dffc7d29df265c3c853da17`，attestation B 为 `cf27dd94dc950e1b33fb6a0e767c80a42ad21214`，runner freeze C 为 `ebf879060c64f818479229668a85c120c911e0ce`，正式 evidence commit 为 `75fba310d2103f99e9050b899e4f195f41263e5f`。完整证据链已通过 [PR #1](https://github.com/gdszyy/echo-reforged-design/pull/1) 以 merge commit `d9ca1b9c4494094cea8b7b77cca26ab1c9c65566` 合并至 `main`。正式结果只支持本批机制 INCONCLUSIVE，不支持 MCSK/V0 整体通过；没有 tag、release 或独立时间锚。

## 项目简介

《Echo Reforged》是一款融合了 **Roguelike 元素**、**回合制弹珠战斗** 和 **深度 Build 构建** 的独立游戏。玩家将扮演一位在无尽轮回中觉醒的旅者，在一个由晶石与以太构成的动态世界中探索、战斗、成长，并最终追溯自己的神话。

### 前置项目

本项目的设计理念源自两个概念验证 MVP：

- **Echo Alchemist**: 验证弹珠/打砖块战斗机制与属性系统
- **World Morphing Simulator**: 验证动态世界演化与细胞自动机系统

### 核心玩法支柱

| 支柱 | 描述 |
| :--- | :--- |
| **战斗** | 回合制"打砖块"战斗，融合物理弹射的爽快感与策略构建的深度。 |
| **探索** | 在一个会动态演化的世界中探索，玩家的行为会影响世界的走向。 |
| **构建** | 通过"钉盘养成"、"子弹编程"和"符文填字谜"三大系统，打造独一无二的 Build。 |

---

## 文档结构

本仓库包含游戏的核心设计文档，按主题分类如下：

```
docs/
├── theory/                 # 社会涌现理论与验证证据
│   ├── minimum-complete-society-kernel.md # 当前 MCSK P0 工作理论基线
│   ├── social-emergence-simulation-framework.md # 广域社会涌现理论地图
│   └── mcsk/               # K0–K5 证据、纸面切片、反事实与失败台账
│
├── world/                  # 世界观与世界系统
│   ├── worldview.md        # 核心世界观设定（以太、晶石、晶化）
│   ├── world-morphing.md   # 世界演变机制（四层模拟）
│   ├── world-integration.md # 世界系统整合细节
│   └── world-combat-interaction.md # 世界与战斗的联动
│
├── systems/                # 核心游戏系统
│   ├── combat.md           # 战斗框架设计
│   ├── combat-philosophy.md # 战斗哲学（波粒二象性）
│   ├── build-system.md     # 复合 Build 系统设计
│   ├── technique-system.md # 功法系统设计
│   ├── mechanism_atom_engine.md # 机制原子组合框架
│   └── world-combat-integration.md # 世界与战斗系统整合
│
├── narrative/              # 叙事与进度
│   ├── progression.md      # 叙事与传承系统
│   ├── cultivation.md      # 炼金到修仙的演进
│   └── story-generation.md # 运行时非 AI 故事生成契约
│
└── research/               # 专项分析材料
    ├── echo-attribute-analysis.md # 属性体系分析
    └── story-generation/   # 故事模式来源、覆盖与许可台账
        └── README.md        # 研究基线入口
```

---

## 快速导航

### 理论基线

- **[minimum-complete-society-kernel.md](docs/theory/minimum-complete-society-kernel.md)**: 当前唯一 MCSK P0 工作理论基线为 v0.9.6 / `MCSK-ORC-2026-07-15-r7`；r7 以通用契约保持跨精细度仍有因果作用的未外显私人状态，并分别覆盖请求/可见线索响应与无请求主动路径，不引入感激值、恩情账或报恩队列。四十一项永久失败记录保留，私人状态的运行形成、保持、候选贡献及目标盲生成仍 `UNPROVEN`，生产实现未完成；v0.9.5/r6 是保留冻结指纹、后由 `AUD-FIDELITY-01` 取代的历史基线，v0.9.4/r5 是未冻结指纹的失败审计草案。
- **[social-emergence-simulation-framework.md](docs/theory/social-emergence-simulation-framework.md)**: 社会关系、信念、团体、制度、经济、聚落、势力、历史与涌现叙事的广域理论地图；未决专题逐项讨论，不与 MCSK P0 正文竞争。

### 世界观与背景

- **[worldview.md](docs/world/worldview.md)**: 了解以太、晶石、晶化等核心概念，以及主角的背景故事。
- **[world-morphing.md](docs/world/world-morphing.md)**: 了解世界的四层模拟结构（地幔、气候、晶石、生物）及其演变规则。

### 核心系统

- **[combat.md](docs/systems/combat.md)**: 了解"装填-发射"战斗循环、敌人设计、失败条件等战斗框架。
- **[combat-philosophy.md](docs/systems/combat-philosophy.md)**: 了解"波粒二象性"战斗哲学，以及从"炼金"到"修仙"的战斗模式演变。
- **[build-system.md](docs/systems/build-system.md)**: 了解钉盘、子弹编程、符文填字谜三大子系统及其联动。

### 叙事与进度

- **[progression.md](docs/narrative/progression.md)**: 了解神话叙事系统、跨周期遗产（永恒之城）等核心进度机制。
- **[cultivation.md](docs/narrative/cultivation.md)**: 了解从"炼金"到"修仙"的世界演进里程碑和玩家能力扩展。
- **[story-generation.md](docs/narrative/story-generation.md)**: 运行时只读事件日志、事实/因果契约、受约束未来反补与标准库参考原型。
- **[故事生成研究基线](docs/research/story-generation/README.md)**: 权威来源台账、许可边界、模式覆盖矩阵、版本化本体与剩余风险。

---

## 设计亮点

1. **"波粒二象性"战斗哲学**: 前期"炼金战斗"强调随机物理模拟，后期"修仙战斗"则转变为可控的规则计算，统一在同一个世界观框架下。

2. **"神话叙事"系统**: 玩家的行为会被记录并转化为下一周期世界中的传说，最终追溯自我神话，形成宏大的叙事闭环。

3. **"晶石博弈"**: β晶石既是核心资源，也是抑制危险α晶石的守护者。开采资源会打破世界平衡，迫使玩家做出有意义的策略抉择。

4. **"世界即战场"**: 战斗场景由世界地块属性动态生成，探索与战斗深度绑定。

---

## 设计原则

- **有意义的选择**: 每个决策都应带来权衡
- **涌现式玩法**: 系统间的交互产生意想不到的策略
- **世界的真实感**: 玩家的行为有逻辑性的后果

---

## 贡献与反馈

欢迎通过 Issue 或 Pull Request 提出建议和反馈。

---

*本仓库由 Manus AI 协助维护*
