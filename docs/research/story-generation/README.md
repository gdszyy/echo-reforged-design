# Echo Reforged 运行时故事生成研究基线

> 状态：research baseline v0.1.0
>
> 来源宇宙快照：echo.story-source-universe@2026-07-13.1
>
> 适用范围：离线、确定性、非模型运行时的故事模式发现与约束生成
>
> 非目标：不宣称穷尽人类叙事模式，不代表 Godot 生产集成已经完成

## 基线结论

Echo Reforged 的故事生成不应从“编一个过去”开始，而应从权威 EventJournal 重建 FactGraph，在已登记因果边上发现可叙述结构。系统可以排序、取舍和视角化事实；可以把没有证实的归因标成 rumor 或 disputed；可以提交等待世界模拟校验的未来 task、clue 或 encounter proposal。系统不得创建过去未发生的 canonical fact，不得修改 EventJournal，不得替角色完成行为，也不得把时间相邻自动升级为因果。

因此，本研究把外部叙事理论当作“候选结构和检查问题”，不把任何单一传统当作普遍模板。真正可执行的 StoryPattern 必须重新表达为项目自有的角色槽、事实槽、约束图、模态策略、失败结果和搜索预算，并经来源、版权、文化局限和事实不变式审查。

## 精确范围

当前台账包含 **32 项来源**：

- 9 项仓库内部权威或参考文档；
- 23 项外部原始文本、官方分类记录、制度性文件或同行评审研究；
- 10 个声明覆盖族全部至少有 5 项来源触达；
- 权利状态：9 project_owned、3 verified_open_license、2 public_domain_claim_jurisdiction_caveat、15 permission_needed、3 unknown。

这里的“所有模式”只表示：在快照 echo.story-source-universe@2026-07-13.1 所声明的来源宇宙内，10 个覆盖族及其未覆盖项均已版本化登记。它不表示跨语言、跨媒介、跨社群或历史上的普遍穷尽。

## 文档导航

| 文件 | 用途 |
|---|---|
| [sources.json](sources.json) | 机器可读来源台账：身份键、版本、权威依据、范围、权利状态、允许/禁止提交内容 |
| [methodology.md](methodology.md) | 纳入、去重、证据、版权、AI 语料、版本和更新协议 |
| [coverage-matrix.md](coverage-matrix.md) | 10 个研究族的来源覆盖、可提取结构、项目映射和局限 |
| [story-pattern-ontology.md](story-pattern-ontology.md) | StoryPattern 分层本体、身份、版本、约束和失败语义 |
| [story-pattern-ontology.v0.1.0.json](story-pattern-ontology.v0.1.0.json) | 可验证的本体快照、当前四个仓库原生模式与显式事实年表兜底登记 |
| [risks.md](risks.md) | 15 项未关闭风险及进入生产或扩展语料前的闸门 |

## 覆盖概览

| 覆盖族 | 来源数 | 基线能支持什么 | 不应据此声称什么 |
|---|---:|---|---|
| classical_structure | 5 | 完整性、转折、阶段性张力等候选检查维度 | 单一戏剧结构适用于所有故事 |
| folktale_type_and_motif | 5 | 类型、母题、区域索引是不同层级的检索工具 | 可复制受版权保护的分类条目；ATU 覆盖全球 |
| character_function | 6 | 把角色功能表达为事件角色和行动约束 | 固定人物原型具有跨文化普遍性 |
| plot_and_emotional_arc | 6 | 区分事件结构、价值变化与文本情绪曲线 | 情绪曲线等同情节或因果 |
| event_chain | 8 | 事件关联、先后、子事件与因果候选的区分 | 共现或相邻就是因果 |
| interactive_and_quest_narrative | 11 | 任务结构、玩家能动性、可探索叙事空间 | 预写任务可以替代世界模拟校验 |
| planning_based_generation | 8 | 目标、前置条件、效果、意图和搜索边界 | 规划器可以补造历史事实 |
| grammar_and_constraint_generation | 9 | 受限组合、关系约束和可终止搜索 | 一个语法就是一个文化中立的故事理论 |
| simulation_and_emergent_narrative | 9 | 从社会模拟事件发现事后结构 | 所有涌现事件自然都值得讲述 |
| cross_cultural_limits | 14 | 明示地域、语言、档案和社群权利边界 | 目前已经具备全球代表性 |

完整的来源到结论映射见 [coverage-matrix.md](coverage-matrix.md)。

## 当前仓库原生模式

本体快照登记四个 project_native 模式，均为 echo_reforged.core@1.0.0 中的项目自有表达，而不是对外部分类条目的复制：

- heroic_defense@1.0.0
- mining_tragedy@1.0.0
- unfinished_migration@1.0.0
- self_trace_next_cycle@1.0.0

dead_actor_backfill_rejected 是负向验收场景，不是 StoryPattern。它证明“未来 proposal 不得复活、移动或替已死亡角色行动”的约束，而不是增加第五种故事结构。

`factual_chronicle@1.0.0` 是 `echo_reforged.core@1.0.0` 顶层 `fallback_patterns` 中的显式安全兜底：只在没有合法正常模式或固定节点预算耗尽时触发，不参与四个 project_native StoryPattern 的覆盖计数。

## 剩余缺口

风险登记目前有 **15 项开放项**：5 项许可/权利风险、6 项跨文化风险、4 项方法与评估风险。最重要的未覆盖项是：

- 尚未取得 ATU、Thompson、Propp 译本及多项 20 世纪作品的条目级复用许可；
- 尚无社群或文化保管者参与的审查流程；
- 撒哈拉以南非洲、南亚、东亚、东南亚、美洲原住民与大洋洲等区域/语言索引仍未进入声明来源宇宙；
- 口述、表演、翻译和殖民档案偏差尚未通过专门样本与评审纠正；
- 神圣、受限或语境绑定材料尚无排除/授权登记机制；
- 情绪弧、新闻事件链、任务规划和商业游戏案例都存在语料域偏差，不能直接当作因果真理或文化普遍规律。

未关闭风险不阻止当前离线参考原型验证，但会阻止把受限来源条目加入 PatternPack、扩大训练语料或宣称跨文化覆盖。详情见 [risks.md](risks.md)。

## 使用顺序

1. 先锁定 sources.json 的 snapshot_id 和本体版本。
2. 从 EventJournal 重建 FactGraph；不得从故事文本反推 canonical fact。
3. 用 PatternPack 的 StoryPattern 做有界匹配。
4. 每个事实性 claim 绑定 fact_ids；每个因果 claim 绑定已登记 CausalLink。
5. 无证实因果时降级为 rumor/disputed；无合法完整模式时输出 unfinished_story 或 factual_chronicle。
6. 未来机会仅以 BackfillProposal 提交世界模拟校验；规划前后 EventJournal 哈希必须不变。
7. 发布新模式或语料前执行方法文档中的来源、权利、文化和版本闸门。

## 更新规则

来源宇宙、本体与 PatternPack 分别版本化，不互相隐式漂移。新增来源必须先进入台账并完成权利字段；新增结构必须先进入覆盖矩阵和本体；只有项目自有或许可明确、能够表达成事实约束并有负向用例的结构，才可进入 PatternPack。任何会改变既有模式匹配结果、事实模态或失败行为的修改，都必须提升相应版本并增加回归 fixture。
