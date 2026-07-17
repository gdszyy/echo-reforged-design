# StoryPattern 版本化本体 v0.1.0

## 1. 本体的职责

StoryPattern 本体用于回答三个不同问题：

1. 一个研究概念来自哪里、适用于什么语料、有哪些权利和文化限制？
2. 它如何被重新表达为 Echo Reforged 可执行且事实安全的模式？
3. 某次运行如何证明自己使用了哪个模式、绑定了哪些事实、为何产生该模态和失败结果？

本体不是故事模板合集，也不是外部分类体系的复制品。机器可读快照位于 [story-pattern-ontology.v0.1.0.json](story-pattern-ontology.v0.1.0.json)，固定引用来源宇宙 echo.story-source-universe@2026-07-13.1。

本体版本 0.1.0 是研究侧规范 sidecar。当前参考原型的 PatternPack Schema 1.0.0 仍只保存运行所需字段；origin、region、community_review 等治理字段尚未写入可执行 pack。因此本文不宣称这些字段已经生产集成，也不宣称 Godot 集成完成。

## 2. 四层模型

| 层 | 概念 | 身份 | 权威内容 | 不得承担的职责 |
|---|---|---|---|---|
| L0 ResearchSource | 来源记录 | source_id + edition/locator | 来源身份、范围、权利、限制 | 直接定义游戏事实 |
| L1 NarrativeConcept | 研究概念 | concept_id + ontology_version | 覆盖族、定义、来源映射、反例 | 直接成为可执行模板 |
| L2 StoryPatternSpec | 项目模式规范 | pattern_id@version + pack ref | 角色、约束、结果、模态、proposal 边界 | 创建历史事实 |
| L3 PatternMatch / StoryArtifact | 一次匹配与叙述 | artifact_id + hashes + refs | fact bindings、claims、template、seed trace | 反向修改 EventJournal |

数据流是单向的：

ResearchSource → NarrativeConcept → 项目自有 StoryPatternSpec → 对 FactGraph 的 PatternMatch → StoryArtifact / BackfillProposal。

StoryArtifact 不能反向成为 canonical fact；只有世界模拟写入的新 EventRecord 才能在未来重建中成为事实。

## 3. 声明覆盖族

| family_id | 最小定义 | 项目中的用途 | 核心警告 |
|---|---|---|---|
| classical_structure | 对完整性、阶段、转折和戏剧组织的结构分析 | 研究标签与完整性审查 | 不作普遍模板 |
| folktale_type_and_motif | 对整篇类型、可迁移母题和分类索引的研究 | 漏项检索与来源交叉索引 | 不导入受限条目 |
| character_function | 角色在行动、目标、意图或社会关系中的功能 | event role 与 actor constraint | 功能不是人格本质 |
| plot_and_emotional_arc | 事件组织、价值张力和文本情绪轨迹 | 候选排序与评估维度 | 情绪不等于情节/因果 |
| event_chain | 事件的参与者关联、先后、子事件、使能和因果关系 | FactGraph 搜索与 CausalLink 审核 | 相邻/共现不等于因果 |
| interactive_and_quest_narrative | 玩家/代理能动性、任务与可探索叙事空间 | 未来 task/clue/encounter proposal | proposal 不是事实 |
| planning_based_generation | 目标、前置、效果、意图与搜索 | 有界未来规划 | 不规划过去 |
| grammar_and_constraint_generation | 规则化组合与显式约束 | roles + constraints + node budget | 规则携带领域偏差 |
| simulation_and_emergent_narrative | 从代理和世界模拟结果中发现叙事 | 模拟先、发现后 | 涌现不保证显著性 |
| cross_cultural_limits | 对语言、地域、媒介、档案和社群边界的记录 | 元数据、审查和排除闸门 | 不声称全球代表性 |

来源与每族的具体映射见 [coverage-matrix.md](coverage-matrix.md)。

## 4. StoryPatternSpec 的规范语义

### 4.1 身份

- pattern_id：小写 snake_case，描述项目语义，不复用外部分类型号作为主键。
- version：SemVer；任何运行结果必须固定精确版本。
- pack_id / pack_version：声明模式发布在哪个 PatternPack。
- ontology_ref / source_universe_ref：研究追踪 sidecar 中固定本体和来源快照。
- aliases：只用于去重和迁移，不参与运行时随机选择。

外部类型号若未来获准登记，只能放 crosswalk，并同时记录 source_id、edition、rights 和 exact/not_exact 映射。它不能替代 project pattern_id。

### 4.2 来源与治理元数据

研究侧每个候选 Pattern 至少需要：

- origin_type：project_native、licensed_adaptation 或 research_abstraction；
- source_refs：sources.json 中的稳定 ID；
- coverage_families；
- rights_status 和 allowed_use；
- region、language、medium、corpus_scope；
- community_review_status、cultural_restrictions；
- known_limitations。

当前四个可执行模式全部是 project_native；外部文献只支持研究家族和边界，不是模板内容来源。

### 4.3 roles 与 fact bindings

role 声明可接受的 event_types。运行时角色绑定必须来自由 EventJournal 重建的 Fact：

- 一个 role 可以绑定一个或多个 fact_ids，具体数量由 Pattern 约束；
- fact binding 保留 source_event_id；
- role 的 event_types 必须同时属于 PatternPack 声明和 EventRecord Schema 枚举；
- 角色名只描述模式内功能，例如 threat、victory、departure，不改变 actor 身份；
- 同一角色不得通过模板槽补出日志中不存在的人、地点、行动或结果。

### 4.4 约束

当前可执行白名单：

| constraint | 语义 | 是否产生因果 |
|---|---|---|
| same_location | 两个角色事实具有相同地点 | 否 |
| shares_actor | 两个角色事实共享 actor_id | 否 |
| cycle_order | before 在 after 之前并满足周期差 | 否 |
| causal | from 到 to 存在权威 CausalLink | 是，仅在链接已登记时 |
| no_later_event | 锚点后不存在指定完成/放弃事件 | 否，用于未完故事 |
| payload_references | 一个事件 payload 明示引用另一个事件 | 否；引用本身不是因果 |

causal.on_missing 只能是：

- reject：候选不成立；
- rumor：只有重建出的 AudienceBelief 以 `relation=causes` 覆盖原因/结果 facts 时，才允许叙述“有人归因于”；claim modality 必须是 rumor、`belief_ids` 非空，且不得伪造 causal_link_id。没有该谱系时候选不成立。

未知约束必须验证失败，不得静默当作通过。

### 4.5 outcome 与 fallback

模式可产生：

- story：事实和必要约束齐备；
- unfinished_story：存在可追踪开端，但缺少合法完成事件；
- factual_chronicle：没有可合法匹配的模式或固定搜索预算耗尽时，按事实顺序输出年表。它必须以 `PatternPack.fallback_patterns` 中的版本化条目解析，是显式引擎 fallback，不是强行匹配的 StoryPattern outcome。

无解时不得创建桥接事件、结果或角色行为。一个“更好听”的故事不优先于 factual_chronicle。

### 4.6 claim modality

| modality | 含义 | 引用要求 |
|---|---|---|
| canonical | 直接陈述已重建事实或权威因果 | fact_ids；因果还需 CausalLink，且两端 facts 均为 canonical |
| rumor | 受众/媒介提出未经权威因果证明的归因 | 支撑事件的 fact_ids + 可解析 belief_ids；不得伪造因果边 |
| disputed | 世界中存在明确冲突证词或登记争议 | 对应事实与可解析 belief_ids；保留冲突 |
| unknown | 记录缺口或无法判定 | 可追溯到已知边界/事实，不填造未知内容 |

模态属于 claim，不是对 EventJournal 的修改。AudienceBelief 记录受众对 `about_event_ids + relation` 的相信、怀疑或未知；所引事件不得来自未来，且 belief 永远不能把 rumor 提升为 canonical。

### 4.7 template 与 medium

当前媒介为 ballad、stele、gossip。Template 只负责选择措辞和填充已声明槽：

- template_id@version 与 required_slots 必须固定；
- 只允许简单已声明槽，模板不得执行表达式或访问任意 payload；
- 更换媒介/措辞不能改变 fact bindings、claim modality 或 outcome；
- ballad 的夸饰、stele 的确定语气、gossip 的传闻语气都不能越过 claim 的真实模态。

### 4.8 proposal

BackfillProposal 只允许未来 task、clue 或 encounter。它必须包含：

- source_fact_ids；
- proposal_type；
- temporal_scope = future_only；
- not_before = cycle/tick；
- actor_ids 与 constraints（包括执行时重验的角色状态、地点或资源前置）；
- requires_simulation_validation = true；
- status = pending_simulation_validation/rejected 与 rejection_codes。

它永远不能：

- 写入或修改过去 EventRecord；
- 把 proposal 当成已经发生的事实；
- 复活或移动死亡角色；
- 替角色完成行动；
- 绕过世界模拟的资源、地点、时间与 actor state 校验。

proposal 被接受后，也必须由世界模拟在实际发生时生成新的 EventRecord；故事系统本身不提交 canonical event。

### 4.9 确定性与有界搜索

每次结果必须携带：

- pattern id/version 和 pack id/version；
- fact_bindings；
- claims 及模态；
- template id/version 和 medium；
- seed_trace，包含算法、seed 和每个选择决策；
- ruleset_hash；
- event_log_hash。

相同 EventJournal、PatternPack、ruleset 和 seed 必须得到字节一致结果。更换 seed 只允许改变候选选择、媒介或措辞；不能改变事实、合法因果、actor state 或历史。搜索必须按固定节点预算停止，并在预算耗尽时产生可诊断失败，不得无限回溯。

## 5. 模式身份、去重与版本

### 5.1 语义指纹

规范语义指纹由以下有序规范化对象计算：

1. coverage family；
2. role 名及其排序后的 event_types；
3. 约束类型、方向、参数和 on_missing；
4. outcome / fallback；
5. allowed modalities；
6. proposal 类型与 actor-action 边界。

序列化采用 UTF-8、键排序、无多余空白，再计算 SHA-256。模板文本、媒介选择权重、优先级和展示名不进入模式语义指纹。

### 5.2 去重

- 指纹相同：保留一个 canonical pattern_id，其余为 alias。
- 指纹不同但名称相同：拒绝装包，直到改名或提升不兼容版本。
- 只增加媒介/措辞：提升 Template，不新增 Pattern。
- 外部分类交叉索引相同：不代表项目语义指纹相同；必须比较事实槽和约束。

### 5.3 SemVer

- MAJOR：旧日志的匹配集合、事实模态、因果要求、outcome 或 proposal 安全边界发生不兼容变化。
- MINOR：新增兼容角色选项、约束能力或可选治理元数据，旧 fixture 仍保持语义结果。
- PATCH：说明、链接、别名或不改变语义的错误修复。

PatternPack、Template、规则集、来源宇宙和本体各自版本化；运行结果必须固定所有引用，禁止解析 latest。

## 6. 当前项目原生模式登记

| pattern_ref | 主家族 | 事实结构 | 因果策略 | 结果 |
|---|---|---|---|---|
| heroic_defense@1.0.0 | event_chain / character_function | threat + feat + victory；同地、共享参与者 | 缺因果时仅 rumor | story |
| mining_tragedy@1.0.0 | event_chain / plot_and_emotional_arc | extraction + surge + collapse + loss；同地链 | 每段缺边均仅 rumor | story |
| unfinished_migration@1.0.0 | interactive_and_quest_narrative | departure 且之后无 arrived/abandoned | 不虚构结局 | unfinished_story + future encounter proposal |
| self_trace_next_cycle@1.0.0 | simulation_and_emergent_narrative | 前周期 legacy，后周期 relic + clue，payload 明示引用 | relic→clue 必须有权威因果，否则 reject | story |

这些模式都来自 echo_reforged.core@1.0.0 的 project_native 表达。它们没有声称是 Aristotle、ATU、Propp、Campbell 或其他外部体系中某个条目的改写。

正常模式之外，pack 顶层显式登记 `factual_chronicle@1.0.0`，其 trigger 为 `no_legal_pattern`、outcome 为 `factual_chronicle`。该条目只负责安全终止，不参与 StoryPattern 覆盖计数或正常候选排序。

## 7. 负向场景的本体位置

dead_actor_backfill_rejected 不是第五个 StoryPattern。它属于 rejection_case：

- 给定事实：候选 actor 已死亡；
- 尝试：为未完故事生成要求该 actor 行动的未来 proposal；
- 预期：世界前置校验拒绝；
- 不变量：不新增过去事实、不改变 actor state、不写 EventJournal。

把负向验收场景误登记为 Pattern 会污染覆盖计数，也会让搜索把“拒绝”当成一种可选择故事。

## 8. 兼容性与演进

本体 v0.1.0 与当前原型的对应关系：

| 本体概念 | 当前原型承载处 | 状态 |
|---|---|---|
| StoryPatternSpec 运行字段 | story_pattern.schema.json / PatternPack | 已有参考实现 |
| factual_chronicle 显式兜底 | fallback_pattern.schema.json / PatternPack.fallback_patterns | 已有参考实现与无匹配/预算耗尽回归 |
| claim modality 与 fact citations | story_artifact.schema.json | 已有参考实现 |
| source universe / rights / limitations | 本研究 sidecar | 已文档化，未进入 pack schema |
| origin / region / language / community review | 本研究 sidecar | 治理候选字段，未生产实现 |
| semantic fingerprint | 方法规范 | 尚未成为 pack 必填字段 |
| fixed node budget | 引擎搜索元数据与回归测试 | 已有参考实现；每次输出节点数、预算和终止原因 |
| Godot 生产适配 | 无 | 明确未完成 |

若未来把治理字段加入 PatternPack，应先发布兼容 Schema 新版本和迁移器，并保持当前 1.0.0 pack 可重放。不得只修改文档就声称运行时已执行文化或许可闸门。
