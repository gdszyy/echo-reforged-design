# 研究、来源与语料方法

## 1. 研究问题与边界

本基线回答一个受限问题：Echo Reforged 如何在运行时不调用生成式模型、不联网、不改写历史的前提下，从权威世界事件中发现可复现的故事结构，并只向未来提交受约束机会。

研究对象分四层：

1. 来源中的叙事概念：结构、类型、母题、角色功能、情绪弧、事件关系、任务、规划、语法、约束和模拟涌现。
2. 项目本体中的概念：来源概念的版本化登记、限制和可映射关系。
3. PatternPack 中的 StoryPattern：项目自有、机器可执行的角色槽和事实约束。
4. 运行时 StoryArtifact：某次日志、规则集、PatternPack 和 seed 下的可追溯产物。

外部理论只为第 1 层提供证据。未经项目重写、许可检查和事实约束验证，不得直接成为第 3 层的模板或分类条目。

“所有模式”是一个集合内的覆盖声明，而不是普遍性声明：

> all_patterns(snapshot) = 在指定 source_universe snapshot 中被登记、去重、分类、标注权利并记录缺口的模式概念集合。

当前 snapshot 为 echo.story-source-universe@2026-07-13.1，声明 10 个覆盖族。新增语言、区域、媒介或理论时必须创建新快照，不得悄悄扩大旧快照的含义。

## 2. 来源选择

### 2.1 纳入顺序

按以下优先级选择证据：

1. 仓库中定义事实、因果、周期、世界模拟和叙事边界的项目文档；
2. 原始文本、作者论文或系统报告；
3. 官方出版社、学术机构、标准组织或政府间机构记录；
4. 同行评审的综述，仅用于定位和比较原始研究；
5. 无法取得原文时的权威书目记录，仅用于身份和出版元数据。

博客、写作清单、百科式摘要和粉丝分类不作为本快照的规范证据。它们可形成后续检索线索，但必须回到可核验来源才能入账。

### 2.2 纳入条件

每项来源至少要满足：

- 有稳定身份：DOI、规范 URN、OCLC、ISBN+版次、官方 URL 或规范化仓库路径之一；
- 能支持至少一个声明覆盖族，或定义项目事实边界；
- 记录作者/机构、版本或版次、访问日期和证据用途；
- 记录权利状态、判断依据、允许提交内容和禁止提交内容；
- 记录语料地域、语言、媒介或领域限制。

### 2.3 排除条件

下列内容不得进入可执行 PatternPack：

- 许可不明确的分类条目、母题条文、译文、示例或模板原文；
- 仅由时间相邻或词语共现推断的因果边；
- 没有项目事实槽和失败语义的“灵感模式”；
- 把某一地域、语言、档案或商业产品样本称为普遍结构的规则；
- 神圣、受限、私密或社群权利不明的文化表达；
- 模型生成但无法记录模型、版本、提示、日期、条款和样本量的语料。

## 3. 台账字段与权利状态

[sources.json](sources.json) 是规范台账。每条记录包含：

- id、kind、title、creators、publication_year、edition；
- canonical_locator 和 accessed_on；
- authority_basis、scope_tags、corpus_scope、evidence_used；
- use_status；
- rights.status、license_id、basis、verified_on、jurisdiction_note；
- content_policy.may_commit 和 content_policy.must_not_commit；
- notes。

权利状态是研究工作流状态，不是法律意见：

| 状态 | 含义 | 默认处理 |
|---|---|---|
| project_owned | 仓库管理的项目材料 | 可提交项目自有映射；不推定公共许可 |
| verified_open_license | 已从权威页面核对开放许可 | 仍按署名、范围和版本履约 |
| public_domain_claim_jurisdiction_caveat | 底层作品有公版依据，但版本/地区有差异 | 只提交独立结构化事实；复用前按司法辖区复核 |
| permission_needed | 版权存在或未取得条目级许可 | 只提交元数据、高层结构事实和自主表达 |
| unknown | 权利证据不足 | 与 permission_needed 同等保守，直到证据更新 |

“网页可访问”“论文可下载”“学术用途”都不等于允许把原文、分类条目或模板提交到仓库。

## 4. 去重与身份规则

### 4.1 来源去重

身份键优先级固定为：

1. DOI
2. canonical URN
3. OCLC
4. ISBN + edition
5. canonical URL
6. normalized local path

处理规则：

- 同一 DOI 的出版社页、作者自存档和镜像是同一 source record 的多个 access locator，不计为多个来源。
- 新版只有在范围、分类、权利证据或限制说明发生实质变化时才单列；ATU 2024 导论因此与 2004/2011 版分类记录分开。
- 翻译是独立 manifestation。底层作品公版不自动使现代翻译公版。
- 书目记录只证明身份和元数据，不证明全文许可。
- URL 参数、协议跳转、尾斜杠和镜像域名不构成新身份。
- 仓库文件以大小写规范化相对路径和 Git 内容状态识别；用户未提交改动仍属于当前研究快照的本地证据，台账必须显式标注。

### 4.2 模式去重

StoryPattern 的语义指纹由以下规范化成分组成：

- pattern_family；
- 必需角色及每个角色接受的事件类型；
- 事实槽及其来源要求；
- 约束图，包括方向、缺失策略和跨周期条件；
- outcome 与 fallback；
- 允许的 claim modality；
- proposal 类型及执行边界。

名称相同但语义指纹不同，是不同版本或不同模式；名称不同但指纹相同，应登记 alias，不得重复占用搜索预算。仅换媒介或措辞不产生新模式，属于 Template 版本。

## 5. 覆盖判定

覆盖矩阵以“证据触达”而非“已获复用许可”计数。每个覆盖族分别记录：

- authoritative anchors：哪些来源支持该研究族存在及其关键区分；
- extracted abstraction：只提取哪些结构事实；
- project mapping：怎样映射成项目自有本体或约束；
- exclusion/caution：哪些内容不能复制或不能推断；
- unresolved gap：哪些语言、区域、媒介、评估或权利问题未解决。

一个覆盖族达到 baseline_mapped 的条件是：

1. 至少一个权威或原始来源；
2. 至少一个项目内边界或可执行映射；
3. 权利和语料限制已登记；
4. 未覆盖项已记录；
5. 没有用单一来源宣称普遍性。

baseline_mapped 不等于 production_ready。后者还需要条目级许可或项目自有表达、模式 fixture、负向 fixture、性能预算和跨文化审查。

## 6. 从研究概念到 StoryPattern

每个候选结构按以下步骤降维：

1. 提取最小结构事实，例如“存在转折概念”或“任务可由动作与动机关系描述”；不复制受保护的条目措辞。
2. 判断它是故事发现线索、角色功能、情绪统计、事件关系、生成方法还是文化限定；不同层不能混写。
3. 定义能从 EventJournal 重建的角色槽和 fact binding。
4. 对每条关系指定证据来源：cause_event_ids、已登记 derived causal rule，或非因果约束。
5. 指定因果缺失行为。允许 reject 或降级 rumor；不得默认 canonical。
6. 指定完整故事、unfinished_story 或 factual_chronicle 的失败结果。
7. 若提出未来机会，只生成 task、clue 或 encounter proposal，交世界模拟验证。
8. 绑定 project_native 来源说明、模式版本、PatternPack 版本、模板槽和固定节点预算。
9. 增加正向、反例、无解、死亡角色和相邻非因果 fixture。

这一流程刻意不建立“外部类型编号 → 游戏模板”的直接复制关系。外部分类可帮助发现漏项，但 PatternPack 内容必须是可证明独立创作的项目表达。

## 7. 因果、模态和历史不变式

权威因果只来自：

- EventRecord.cause_event_ids 明示的事件边；
- ruleset 中已登记、版本化、可重建的派生规则。

共现、同地点、共享角色、文本相似、情绪走势和时间先后只能成为搜索约束或 rumor 候选，不能成为 canonical CausalLink。

事实性 claim 必须引用 fact_ids；权威因果 claim 还必须引用 causal_link_ids、cause_fact_ids 和 effect_fact_ids；rumor/disputed 必须引用可解析的 belief_ids。canonical、rumor、disputed、unknown 是关于 claim 的模态，不改变底层 EventJournal。AudienceBelief 记录某受众如何相信及其所指事件/关系，不把信念升级为事实。

规划器只能读取事实图并输出 proposal。任何匹配、规划或渲染前后，EventJournal 的规范序列化哈希必须相同。无合法方案时，输出 unfinished_story 或 factual_chronicle；不得以“让故事完整”为由补过去。

## 8. AI 语料治理

当前参考原型不调用模型，也没有 AI 语料依赖。若未来只在离线研究阶段使用 AI 辅助归纳，数据必须逐项满足项目自有或许可明确，并为每个批次记录：

| 字段 | 要求 |
|---|---|
| corpus_id / corpus_version | 稳定身份和不可变快照 |
| owner / provenance | 项目所有者或逐项来源链 |
| license_id / terms_url / terms_snapshot | 可核验许可、用途范围和条款快照 |
| allowed_purpose / redistribution | 是否允许分析、训练、衍生和再发布 |
| item_count / excluded_count | 输入样本量和过滤量 |
| language / region / medium / date_range | 语料代表性边界 |
| model_provider / model_id / model_version | 精确模型身份；“最新版”不合格 |
| prompt_text 或 prompt_hash | 提示版本；受限提示只存哈希与所有权 |
| run_date / seed / decoding_parameters | 可复现实验条件 |
| reviewer / decision_log | 人工复核者、保留/拒绝原因 |

提交边界：

- 可以提交：结构化事件、来源 ID、项目自有本体映射、计数、分布、置信区间、聚合规律和审查日志。
- 不得提交：无授权原文、长摘录、分类条目全文、译文、模型复述的近似原文或可逆重建语料。
- 聚合结果必须设置最小样本阈值并检查稀有组合是否泄露单项文本。
- 模型输出永远是研究候选，不是 canonical fact、许可证明或文化代表性证明。

若任一字段缺失，该批次不得进入本体或 PatternPack，只能留在不提交的探索区。

## 9. 版本策略

### 9.1 来源宇宙

格式：echo.story-source-universe@YYYY-MM-DD.N。

- 同日仅修复非语义元数据时增加 N；
- 新增/删除来源、改变权利状态、覆盖族或纳入规则时创建新快照；
- 旧快照保留，不覆盖历史研究结果。

### 9.2 研究本体

遵循 SemVer：

- MAJOR：概念身份、层级、因果/历史边界不兼容变化；
- MINOR：新增覆盖族、概念、关系或兼容字段；
- PATCH：不改变语义的说明、链接或拼写修复。

### 9.3 StoryPattern 与 Template

- Pattern 的角色、约束、模态、outcome、fallback 或 proposal 边界改变：至少 MINOR；使旧 fixture 匹配结果改变时 MAJOR。
- 新增兼容的说明或权重、不改变语义匹配：PATCH。
- 只改措辞或媒介变体：提升 Template 版本，不提升 Pattern 版本。
- PatternPack 必须固定引用 Pattern 与 Template 版本；运行结果不得解析“latest”。

## 10. 研究更新闸门

每次更新依次执行：

1. 身份核验：稳定标识和版次是否明确；
2. 权利核验：权威条款、日期、地区和内容边界是否记录；
3. 去重核验：是否只是镜像、译本或同义模式；
4. 覆盖核验：属于哪个研究族，补了什么缺口；
5. 文化核验：来源社群、语言、媒介、档案偏差和访问习俗是否记录；
6. 本体核验：层级和关系是否清楚，是否错误地把情绪、相邻或信念当因果；
7. 工程核验：是否能落为 fact binding、受约束搜索、失败结果与负向 fixture；
8. 发布核验：来源宇宙、本体、PatternPack、Template 和 golden 的版本引用是否一致。

任一闸门失败，来源仍可作为“待核验线索”留在工作记录，但不得计入发布快照或可执行 PatternPack。
