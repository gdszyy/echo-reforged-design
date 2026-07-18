# 故事生成研究覆盖矩阵

## 1. 判读方式

本矩阵的计数表示某来源对研究族有实质证据贡献，不表示内容可自由复制，也不表示该族已具备跨文化代表性。权利和允许提交边界以 [sources.json](sources.json) 为准；方法上的 baseline_mapped 与 production_ready 区分见 [methodology.md](methodology.md)。

快照 echo.story-source-universe@2026-07-13.1 共 32 项来源、10 个声明覆盖族。所有族均达到 baseline_mapped；没有任何族被标为 universally_exhaustive。

## 2. 总矩阵

| 覆盖族 | 来源数 | 外部锚点 | 可提取的最小结构 | Echo Reforged 映射 | 状态 |
|---|---:|---|---|---|---|
| classical_structure | 5 | Aristotle、Freytag、Campbell | 完整性、阶段、转折、识别、旅程式组织可作为候选观察维度 | 只用于 pattern family 标签和审查问题；不直接生成事实 | baseline_mapped / reuse_restricted |
| folktale_type_and_motif | 5 | ATU、Thompson、Propp、El-Shamy | 类型、母题、功能、区域索引是不同检索层级 | 外部编号只做研究交叉索引；项目模式独立创作 | baseline_mapped / entries_not_imported |
| character_function | 6 | Campbell、Propp、TALE-SPIN、IPOCL、Prom Week、Versu | 角色可由其在行动、目标、意图和社会关系中的功能刻画 | StoryPattern.role 绑定事件类型；不把人物锁成原型 | baseline_mapped |
| plot_and_emotional_arc | 6 | Aristotle、Freytag、Reagan、MINSTREL、MEXICA | 事件组织、价值张力与文本情绪轨迹是可分离维度 | Pattern 约束处理事件；情绪仅用于选择/评估，不造因果 | baseline_mapped / domain_bias_open |
| event_chain | 8 | Chambers & Jurafsky、Bejan & Harabagiu、IPOCL | 先后、共现、子事件、理由、目的、使能、因果必须区分 | 只有 cause_event_ids 或登记派生规则可建 CausalLink | baseline_mapped |
| interactive_and_quest_narrative | 11 | Doran & Parberry、Trenton、ICAPS survey、ASP、Aylett、Prom Week、Versu | 任务、玩家能动性、可探索空间和社会互动可作为未来机会结构 | 只输出待模拟验证的 task/clue/encounter proposal | baseline_mapped |
| planning_based_generation | 8 | TALE-SPIN、MINSTREL、MEXICA、IPOCL、ICAPS survey、ASP | 目标、前置条件、效果、意图和有界搜索 | 规划读取 FactGraph；禁止写 EventJournal 或替角色行动 | baseline_mapped |
| grammar_and_constraint_generation | 9 | Propp、事件链、MINSTREL、MEXICA、quest grammar、ASP、Versu | 规则、关系约束和组合空间可显式化 | Pattern roles + constraints + fixed node budget | baseline_mapped |
| simulation_and_emergent_narrative | 9 | TALE-SPIN、Aylett、Prom Week、Versu | 故事可从代理、社会关系和世界状态的运行结果中被发现 | 模拟先产生权威事件，故事系统后发现与渲染 | baseline_mapped / salience_open |
| cross_cultural_limits | 14 | ATU 2024 导论、El-Shamy、UNESCO ICH、各语料论文 | 分类覆盖、语料语言、翻译、档案、社区权利均构成边界 | 每个来源/Pattern 记录 origin、scope、rights、limitations | baseline_mapped / major_gaps_open |

## 3. 分族证据与边界

### 3.1 古典结构 classical_structure

主要证据：

- [Aristotle, Poetics（Perseus 规范文本记录）](https://www.perseus.tufts.edu/hopper/text?doc=Perseus%3Atext%3A1999.01.0055)，来源 ID EXT-ARISTOTLE-POETICS；
- [Freytag, Die Technik des Dramas（Project Gutenberg 50616）](https://www.gutenberg.org/ebooks/50616)，来源 ID EXT-FREYTAG-TECHNIK；
- [Joseph Campbell Foundation 对 Hero's Journey 的官方介绍](https://www.jcf.org/learn/joseph-campbell-heros-journey)，来源 ID EXT-CAMPBELL-HERO；
- 仓库内部 INT-README、INT-NARRATIVE-CULTIVATION。

研究结论：

- Poetics 支持把情节完整性、转折与识别视为可辨认结构，但其主要论域是古希腊悲剧与史诗。
- Freytag 的阶段模型属于特定戏剧传统的分析工具，不是所有互动或涌现故事必须满足的模板。
- Campbell 的旅程模型影响广泛，但版权和普遍化争议使它只能作为比较对象；PatternPack 不导入其专有图示或措辞。

项目边界：这类结构只能给匹配结果增加研究标签或完整性检查，不得凭“应该有转折/归来”而新增过去事件。

### 3.2 民间故事类型与母题 folktale_type_and_motif

主要证据：

- [Folklore Fellows 的 ATU 2004/2011 版官方记录](https://www.folklorefellows.fi/ffc-editors/recent-volumes/ffc-280-289/ffc-284-286/)，EXT-ATU-2004；
- [ATU 2024 修订导论](https://www.folklorefellows.fi/wp-content/uploads/FFC-284-286-Uther-2024-Introductions.pdf)，EXT-ATU-2024-INTRO；
- [WorldCat 的 Thompson Motif-Index 书目记录](https://search.worldcat.org/title/781296002)，EXT-THOMPSON-MOTIF；
- [University of Texas Press 的 Propp 1968 英译本记录](https://utpress.utexas.edu/9780292783768/)，EXT-PROPP-MORPHOLOGY；
- [Indiana University Press 的 El-Shamy 阿拉伯地区类型索引记录](https://iupress.org/9780253028839/types-of-the-folktale-in-the-arab-world/)，EXT-ELSHAMY-ARAB。

研究结论：

- tale type、motif 和 character function 是不同粒度：一个组织整篇类型，一个索引可迁移元素，一个描述行动中的角色功能。
- ATU 2024 导论明确讨论了分类体系的北欧材料基础及无法容纳全球所有主题、情节和母题的问题，因此必须并列区域体系和局限说明。
- El-Shamy 提供区域性反证：单一欧洲中心索引不足；但一个阿拉伯地区索引也不能替代其他地区、语言和社群。

项目边界：只保存体系身份、研究层级和限制，不复制类型条目、母题条文、译文或编号对应模板。若未来需要条目级交叉索引，必须先获得许可或使用许可清晰的替代数据。

### 3.3 角色功能 character_function

主要证据：EXT-PROPP-MORPHOLOGY、EXT-CAMPBELL-HERO、[TALE-SPIN](https://dblp.org/rec/conf/ijcai/Meehan77)（EXT-MEEHAN-TALESPIN）、[IPOCL](https://auld.aaai.org/Library/JAIR/Vol39/jair39-005.php)（EXT-RIEDL-YOUNG-IPOCL）、[Prom Week](https://doi.org/10.1609/aiide.v9i1.12662)（EXT-PROM-WEEK）、[Versu](https://doi.org/10.1109/TCIAIG.2013.2287297)（EXT-VERSU）。

研究结论：

- 角色功能可以是叙事行动中的位置、规划中的意图承担者，或社会模拟中的关系角色。
- 功能不是人格本质，也不要求角色在每个故事中保持同一原型。

项目映射：

- StoryPattern.roles 只声明可绑定的 event_types。
- shares_actor、payload_references 等约束检验事件间身份关系。
- 角色死亡或失能由 FactGraph actor state 控制；故事模式不能覆盖世界状态。

### 3.4 情节与情感弧 plot_and_emotional_arc

主要证据：

- EXT-ARISTOTLE-POETICS、EXT-FREYTAG-TECHNIK；
- [Reagan 等人的 emotional arcs 研究](https://doi.org/10.1140/epjds/s13688-016-0093-1)，EXT-REAGAN-EMOTIONAL-ARCS；
- [MINSTREL](https://cdn.aaai.org/Symposia/Spring/1993/SS-93-01/SS93-01-021.pdf)，EXT-TURNER-MINSTREL；
- [MEXICA](https://doi.org/10.1080/09528130010029820)，EXT-MEXICA；
- INT-NARRATIVE-PROGRESSION。

研究结论：

- emotional arc 是文本情绪随叙述位置的统计轨迹，不等于情节、事件顺序或因果图。
- Reagan 等人的结果来自 1,327 部经筛选、主要为英语的 Project Gutenberg 小说，适合证明一种分析方法，不足以证明跨语言普遍结构。
- 基于张力、冲突或评价的生成系统可提供选择指标，但指标不能制造 canonical fact。

项目边界：情绪或张力可对已合法匹配的候选排序；任何事实绑定、因果模态和失败结果必须先于情绪排序确定。

### 3.5 事件链 event_chain

主要证据：

- [Chambers & Jurafsky, Unsupervised Learning of Narrative Event Chains](https://aclanthology.org/P08-1090/)，EXT-CHAMBERS-EVENT-CHAINS；
- [Bejan & Harabagiu, A Linguistic Resource for Discovering Event Structures](https://aclanthology.org/L08-1554/)，EXT-BEJAN-EVENT-STRUCTURES；
- EXT-RIEDL-YOUNG-IPOCL；
- INT-WORLDVIEW、INT-WORLD-MORPHING、INT-WORLD-INTEGRATION、INT-WORLD-COMBAT-INTERACTION、INT-SOCIAL-EMERGENCE。

研究结论：

- 叙事事件链可从共享参与者与语料统计中学习关联和偏序，但这类关联不证明世界因果。
- 事件结构资源区分 subevent、reason、purpose、enablement、precedence 和 related，说明“有关系”本身不足以标为 caused。

项目映射：

- same_location、shares_actor、cycle_order 只是匹配约束。
- CausalLink 只由 cause_event_ids 或已登记 derived rule 重建。
- causal constraint 缺边时只能 reject，或按模式显式降为 rumor。

### 3.6 互动与任务叙事 interactive_and_quest_narrative

主要证据：

- [Doran & Parberry 的任务生成技术报告](https://ianparberry.com/techreports/LARC-2011-02.pdf)，EXT-DORAN-PARBERRY-QUESTS；
- [Trenton 等人的 quest pattern 研究](https://doi.org/10.1609/aiide.v6i1.12408)，EXT-TRENTON-QUEST-PATTERNS；
- [Cardona-Rivera 等人的叙事规划综述](https://doi.org/10.1609/icaps.v34i1.31509)，EXT-CARDONA-NARRATIVE-PLANNING-2024；
- [Dabral & Martens 的 ASP 可探索叙事空间](https://doi.org/10.1609/aiide.v16i1.7406)，EXT-DABRAL-MARTENS-ASP；
- EXT-AYLETT-EMERGENT、EXT-PROM-WEEK、EXT-VERSU 及四项内部世界/叙事文档。

研究结论：任务由目标、动作、动机、前置条件和结果组成时可以系统生成；互动叙事还必须保留玩家/代理的未来能动性。

项目边界：BackfillProposal 是非权威计划，不是故事系统创建的事件。它可以建议 task、clue 或 encounter，但必须由世界模拟校验、调度和实际执行。已死亡角色、不可达地点、资源不足和时间窗关闭都会导致 proposal 被拒。

### 3.7 规划式生成 planning_based_generation

主要证据：EXT-MEEHAN-TALESPIN、EXT-TURNER-MINSTREL、EXT-MEXICA、EXT-RIEDL-YOUNG-IPOCL、EXT-CARDONA-NARRATIVE-PLANNING-2024、EXT-DABRAL-MARTENS-ASP、INT-MECHANISM-ATOM、INT-SOCIAL-EMERGENCE。

研究结论：

- 规划方法把动作的前置条件、效果、目标和角色意图显式化，便于验证可行性和解释搜索路径。
- 规划生成的“完整故事”通常依赖领域模型；领域模型遗漏会成为叙事偏差。

项目映射：规划域只描述未来 proposal。历史 EventJournal 是只读初始条件，不是规划器可修改的世界状态；搜索固定节点预算并在耗尽时产生明确失败。

### 3.8 语法/约束式生成 grammar_and_constraint_generation

主要证据：EXT-PROPP-MORPHOLOGY、EXT-CHAMBERS-EVENT-CHAINS、EXT-TURNER-MINSTREL、EXT-MEXICA、EXT-DORAN-PARBERRY-QUESTS、EXT-TRENTON-QUEST-PATTERNS、EXT-DABRAL-MARTENS-ASP、EXT-VERSU、INT-MECHANISM-ATOM。

研究结论：语法和约束可以限制组合空间、表达关系并保证搜索终止；但规则集合本身带有作者、语料与领域选择。

项目映射：StoryPattern 由 roles、constraints、outcome、allowed_media、template_slots 和可选 proposal 构成。约束类型必须由 Schema 白名单定义；未知类型不得静默忽略。PatternPack 固定版本和搜索预算。

### 3.9 模拟与涌现叙事 simulation_and_emergent_narrative

主要证据：

- [Aylett, Narrative in Virtual Environments](https://cdn.aaai.org/Symposia/Fall/1999/FS-99-01/FS99-01-014.pdf)，EXT-AYLETT-EMERGENT；
- EXT-MEEHAN-TALESPIN、EXT-PROM-WEEK、EXT-VERSU；
- INT-README、INT-WORLDVIEW、INT-WORLD-MORPHING、INT-WORLD-INTEGRATION、INT-SOCIAL-EMERGENCE。

研究结论：代理目标、社会关系和世界状态可以先产生事件，叙事结构随后被发现；这比让故事引擎预写世界历史更符合项目事实优先原则。

项目边界：涌现不保证有趣、连贯或值得传播。StoryPattern 是对事实图的可解释选择器；媒介和受众信念影响传播，不改变底层事实。

### 3.10 跨文化局限 cross_cultural_limits

主要证据：

- EXT-ATU-2024-INTRO 和 EXT-ELSHAMY-ARAB；
- [UNESCO 2003 非物质文化遗产保护公约](https://ich.unesco.org/en/convention)，EXT-UNESCO-ICH-2003；
- 所有带语言、地域、媒介或领域样本限制的实证来源；
- INT-NARRATIVE-PROGRESSION、INT-NARRATIVE-CULTIVATION、INT-SOCIAL-EMERGENCE。

研究结论：

- 分类体系是由具体档案、语言、采集史和学术传统形成的；缺席不等于某文化没有该结构。
- 活态传统的社群参与、习惯性访问规则和语境不能由“公版文本”判断替代。
- 翻译、书面记录和殖民档案可能改变角色、因果、幽默、节奏和禁忌的可见性。

项目边界：origin、region、language、medium、community_review 和 restrictions 应成为未来 Pattern 元数据的必填治理字段；本体 v0.1.0 只定义这些字段，当前四个 project_native 模式不声称代表任何外部文化。

## 4. 来源计数明细

以下计数由 sources.json 的 scope_tags 得出；同一来源可以覆盖多个族：

| 覆盖族 | 来源 ID |
|---|---|
| classical_structure（5） | INT-README, INT-NARRATIVE-CULTIVATION, EXT-ARISTOTLE-POETICS, EXT-FREYTAG-TECHNIK, EXT-CAMPBELL-HERO |
| folktale_type_and_motif（5） | EXT-ATU-2004, EXT-ATU-2024-INTRO, EXT-THOMPSON-MOTIF, EXT-PROPP-MORPHOLOGY, EXT-ELSHAMY-ARAB |
| character_function（6） | EXT-CAMPBELL-HERO, EXT-PROPP-MORPHOLOGY, EXT-MEEHAN-TALESPIN, EXT-RIEDL-YOUNG-IPOCL, EXT-PROM-WEEK, EXT-VERSU |
| plot_and_emotional_arc（6） | INT-NARRATIVE-PROGRESSION, EXT-ARISTOTLE-POETICS, EXT-FREYTAG-TECHNIK, EXT-REAGAN-EMOTIONAL-ARCS, EXT-TURNER-MINSTREL, EXT-MEXICA |
| event_chain（8） | INT-WORLDVIEW, INT-WORLD-MORPHING, INT-WORLD-INTEGRATION, INT-WORLD-COMBAT-INTERACTION, INT-SOCIAL-EMERGENCE, EXT-CHAMBERS-EVENT-CHAINS, EXT-BEJAN-EVENT-STRUCTURES, EXT-RIEDL-YOUNG-IPOCL |
| interactive_and_quest_narrative（11） | INT-NARRATIVE-PROGRESSION, INT-WORLD-MORPHING, INT-WORLD-COMBAT-INTERACTION, INT-SOCIAL-EMERGENCE, EXT-DORAN-PARBERRY-QUESTS, EXT-TRENTON-QUEST-PATTERNS, EXT-CARDONA-NARRATIVE-PLANNING-2024, EXT-DABRAL-MARTENS-ASP, EXT-AYLETT-EMERGENT, EXT-PROM-WEEK, EXT-VERSU |
| planning_based_generation（8） | INT-MECHANISM-ATOM, INT-SOCIAL-EMERGENCE, EXT-MEEHAN-TALESPIN, EXT-TURNER-MINSTREL, EXT-MEXICA, EXT-RIEDL-YOUNG-IPOCL, EXT-CARDONA-NARRATIVE-PLANNING-2024, EXT-DABRAL-MARTENS-ASP |
| grammar_and_constraint_generation（9） | INT-MECHANISM-ATOM, EXT-PROPP-MORPHOLOGY, EXT-CHAMBERS-EVENT-CHAINS, EXT-TURNER-MINSTREL, EXT-MEXICA, EXT-DORAN-PARBERRY-QUESTS, EXT-TRENTON-QUEST-PATTERNS, EXT-DABRAL-MARTENS-ASP, EXT-VERSU |
| simulation_and_emergent_narrative（9） | INT-README, INT-WORLDVIEW, INT-WORLD-MORPHING, INT-WORLD-INTEGRATION, INT-SOCIAL-EMERGENCE, EXT-MEEHAN-TALESPIN, EXT-AYLETT-EMERGENT, EXT-PROM-WEEK, EXT-VERSU |
| cross_cultural_limits（14） | INT-NARRATIVE-PROGRESSION, INT-NARRATIVE-CULTIVATION, INT-SOCIAL-EMERGENCE, EXT-CAMPBELL-HERO, EXT-ATU-2004, EXT-ATU-2024-INTRO, EXT-THOMPSON-MOTIF, EXT-PROPP-MORPHOLOGY, EXT-ELSHAMY-ARAB, EXT-UNESCO-ICH-2003, EXT-REAGAN-EMOTIONAL-ARCS, EXT-CHAMBERS-EVENT-CHAINS, EXT-DORAN-PARBERRY-QUESTS, EXT-CARDONA-NARRATIVE-PLANNING-2024 |

## 5. 未覆盖宇宙

以下内容明确不在当前“所有模式”声明内：

- 未建立权威来源记录的区域或语言分类；
- 仅以表演、仪式、音乐、舞蹈、图像或游戏规则存在且尚未有合适研究/社群许可的结构；
- 私密、神圣、受限或由社群习惯法控制访问的材料；
- 当代影视、网络连载、直播、玩家模组和社交媒体叙事的系统抽样；
- 儿童、残障、方言、非文字传统和低资源语言的代表性评估；
- 任何无法核验许可的 AI 训练或提示语料；
- “有趣”“传奇性”“文化适切”的跨受众量化基准。

它们必须作为新来源宇宙快照的扩展议题，而不能被当前矩阵的 baseline_mapped 状态遮蔽。

