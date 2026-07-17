# 运行时非 AI 故事生成契约

> **文档版本**：0.1.0（研究垂直切片）
>
> **状态**：Python 标准库参考原型；尚未接入 Godot 生产运行时
>
> **边界**：本文不修改既有世界观、战斗规则或世界模拟结果

## 1. 目标

Echo Reforged 的故事生成器不是“剧情导演”，而是权威世界历史的只读解释器。它从 `EventJournal` 重建事实与显式因果，识别仓库内可命名的故事模式，将同一组事实组织成歌谣、石碑或闲谈，并可向未来世界模拟提交受约束的任务、线索或遭遇提案。

完成一次生成后必须同时成立：

- 已发生事实、角色状态和 `EventJournal` 字节语义不变；
- 每个事实性陈述都能追到 `fact_ids`；
- 每条权威因果都能追到 `cause_event_ids` 或已登记的派生规则；
- 随机种子只改变选择、媒介或措辞，不改变事实集合；
- 未来机会仍是等待世界模拟校验的 proposal，不是已经发生的事件；
- 无合法匹配时保留空白，输出“未完故事”或事实年表。

研究来源、许可边界、覆盖矩阵和“所有模式”的限定定义见 [`../research/story-generation/`](../research/story-generation/)。可执行参考实现见 [`../../prototype/narrative_mvp/`](../../prototype/narrative_mvp/)。

## 2. 与现有设计的关系

本契约落实而不改写以下既有设计：

- `progression.md` 的跨周期传说、歌谣、石碑、村民闲谈与“自我追溯”；
- `world-morphing.md` 的开采、晶石爆发、聚落兴衰与迁徙；
- `world-integration.md` 的难民、扩张、生态压力及其世界事件；
- `mechanism_atom_engine.md` 的单一职责思想：故事层消费事件，不代替事件执行器；
- 当前社会涌现理论中的五层真相、故事因果子图、历史锚点与反补边界。

旧文档中的示例只在相应事件真实发生后才可成为传说素材。例如“开采导致聚落毁灭”必须有显式因果来源；只有时间相邻时，生成器最多表现为世界内的传闻或争议归因。

## 3. 真相分层

| 层 | 对象 | 责任 | 能否改变正典 |
|---|---|---|---|
| 权威历史 | `EventRecord`、`Fact`、`CausalLink` | 保存已发生状态转移和可验证因果 | 仅世界模拟可追加新事件；故事层不可写 |
| 感知与信息 | observation、claim、`AudienceBelief` | 保存谁看见、谁转述、谁相信及来源谱系 | 否 |
| 模式识别 | `StoryPattern`、fact bindings | 命名一个有限因果子图并选择视角 | 否 |
| 世界内表达 | `StoryArtifact` | 用媒介和模板表达事实、传闻、争议或解释 | 否；artifact 自身可作为未来的新信息载体事件 |
| 未来机会 | `BackfillProposal` | 建议未来任务、线索或遭遇供世界模拟审核 | 否；被接受后仍须由模拟产生新事件 |

不得把 `AudienceBelief` 当作世界事实，也不得把 `StoryArtifact` 中的修辞倒灌为 `Fact`。

## 4. 八类交换对象

机器可读定义位于 `prototype/narrative_mvp/schemas/`。下表是稳定的语义责任；实现字段若升级，必须提升 Schema/PatternPack 版本并保留迁移说明。

| 对象 | 最小责任 | 关键来源 |
|---|---|---|
| `EventRecord` | 一次已经发生的权威状态转移；含周期、逻辑时间、类型、参与者、地点、显式原因与结构化载荷；可选受众信念必须声明 `about_event_ids` 与 `relation` | `EventJournal` |
| `Fact` | 从单个或多个事件确定性抽取的命题；含稳定 `fact_id`、来源事件、主体/谓词/客体、时间与状态 | FactGraph 构建器 |
| `CausalLink` | 原因事实到结果事实的有向边；标明 `explicit_event` 或登记派生规则及版本 | `cause_event_ids` / ruleset |
| `AudienceBelief` | 特定受众对一组已知事件及关系的置信；保留 `belief_id`、`fact_ids`、`relation`、来源事件与模态 | 信息/社会模拟输入 |
| `StoryPattern` | 版本化模式定义：角色槽、事实槽、前置、因果要求、结局状态、允许媒介与失败回退 | `PatternPack` |
| `BackfillProposal` | 只指向未来逻辑时间的待审核机会；含前置、禁止效果、所需存活/位置条件与拒绝原因 | planner 输出 |
| `StoryArtifact` | 一次可复现表达；含 claims、fact bindings、媒介/模板、模式、种子轨迹和完整哈希 | renderer 输出 |
| `PatternPack` | 正常模式、显式兜底、模板、事件抽取规则、派生因果规则和兼容 Schema 的版本化封装 | 只读配置 |

所有稳定 ID 和哈希都由规范化 UTF-8 JSON 计算，不使用 Python 进程相关的 `hash()`，也不读取墙钟时间、网络或全局随机状态。

## 5. 权威事实与因果契约

### 5.1 FactGraph 重建

`FactGraph` 必须能仅凭完整 `EventJournal`、确定版本的抽取 ruleset 重建。缓存、artifact、belief、proposal 或上一轮 FactGraph 都不能成为隐藏输入。

重建步骤：

1. 按日志中的权威顺序校验事件身份、周期和逻辑时间；
2. 由登记抽取规则生成稳定 facts；
3. 将 `cause_event_ids` 映射为显式 causal links；
4. 仅执行 PatternPack 中按 ID 与版本登记的派生规则；
5. 对输出做规范排序并计算 `event_log_hash`、`ruleset_hash`。

### 5.2 因果来源

权威 `CausalLink` 只允许两种来源：

- **显式事件因果**：结果事件的 `cause_event_ids` 引用日志内既存事件；
- **登记派生规则**：纯函数规则的前置全部由 facts 满足，输出记录 `rule_id`、`rule_version` 和使用的 `fact_ids`。

即使存在合法 `CausalLink`，因果 claim 也只有在原因与结果两端 facts 均为 `canonical` 时才能标为 `canonical`。任一端仍是 rumor/disputed 时，必须有覆盖该方向关系的 AudienceBelief 并保留不确定模态；否则候选不成立。

逻辑时间相邻、共同地点、同一角色或统计相关都只能用于候选检索，不能升级为因果。缺少合法因果时：

- 可以写“后来”“同一时期”等时间关系；
- 若世界内受众存在相应 belief，可以写成 `rumor` 或 `disputed` 归因；
- 不得用“因此”“导致”“为了”或等价措辞作事实性断言。

### 5.3 Claims

每条 artifact claim 都独立标记模态。事实性 claim 必须绑定非空 `fact_ids`；传闻/争议 claim 必须以非空 `belief_ids` 绑定来源谱系，且 belief 覆盖该 claim 的事实与关系；两者都不能被下游当作权威前置。纯修辞可以改变语气，但不得暗含未绑定的人物、动作、地点、数量、动机或结果。

## 6. PatternPack 与模式覆盖

“模式”是可审计的匹配规则，不是可自由填充的故事梗概。每个 `StoryPattern` 至少声明：

- `pattern_id`、语义版本和来源/项目原生依据；
- 必需/可选 fact slots、角色约束、周期窗口与因果边要求；
- 可接受的 claim modality、结局状态和合法回退；
- 媒介/模板引用、模板版本与全部槽位；
- 最大搜索节点数或使用调用方的更小预算。

`PatternPack.event_types` 必须是当前 `EventRecord` Schema 事件枚举的子集；pack 内部自洽但日志 Schema 无法表达的事件类型必须在装包阶段拒绝。

参考包至少提供四个 Echo Reforged 原生模式：

| 模式 | 最小事实骨架 | 合法输出 |
|---|---|---|
| `heroic_defense` | 防御发生；参与者真实存在；防御结果已记录 | 已解决的防御传说；无结果则未完 |
| `mining_tragedy` | 开采、风险/爆发、损失；悲剧因果必须显式或由登记规则证明 | 事实悲剧；仅相邻时只能传闻式归因 |
| `unfinished_migration` | 迁徙已开始但未有抵达/终止事实 | 未完故事；可提未来护送/调查机会 |
| `self_trace_next_cycle` | 前周期行为/遗物事实与后周期合法知情或发现窗口 | 跨周期自我追溯；不能预先声称已发现 |

正常模式之外，`PatternPack.fallback_patterns` 显式登记 `factual_chronicle@1.0.0`，且触发条件固定为 `no_legal_pattern`。它不参与正常模式搜索，也不计入四个 StoryPattern；只在没有合法匹配或固定节点预算耗尽时，按日志事实输出可追溯年表。

模式库的研究覆盖只对声明的来源宇宙与版本成立。新增来源、新版分类或跨文化样本不会静默并入旧版本；它们必须进入来源台账、去重审查、覆盖差异和新 pack 版本。

## 7. 有界、可复现的生成流程

```text
EventJournal snapshot
  -> Schema / reference validation
  -> deterministic FactGraph rebuild
  -> pattern candidates in stable order
  -> bounded fact-slot search
  -> constraint and causality gate
  -> deterministic medium/template selection
  -> claim validation
  -> StoryArtifact + optional future proposal
  -> verify EventJournal hash unchanged
```

planner 必须记录：

- 调用 seed 与由其派生的每一步选择标签；
- 实际访问节点数、固定预算和终止原因；
- pattern/template/pack/ruleset 版本；
- 输入 `event_log_hash` 与输出前复核哈希。

同一日志、PatternPack 和 seed 的规范 JSON 输出必须字节一致。不同 seed 可以改变：候选取舍、三种媒介之一、同义模板或安全的事实排序；不得改变 FactGraph、claim 的事实真值或 proposal 的合法性。

## 8. 媒介契约

| 媒介 | 允许变化 | 仍然禁止 |
|---|---|---|
| 歌谣 `ballad` | 节奏、称谓、重复、事实取舍 | 夸出新战果、新参与者或新动机 |
| 石碑 `stele` | 简短、地点导向、纪念视角 | 把传闻刻成无模态的权威事实 |
| 闲谈 `gossip` | 受众视角、来源提示、疑问与争议 | 省略 rumor/disputed 标记后冒充事实 |

模板只消费已验证槽位。PatternPack 校验必须拒绝未知模板、版本不兼容、缺失槽位、额外未声明槽位和会产生无绑定事实陈述的模板。

## 9. 受约束反补

### 9.1 允许

- 为晚于当前日志最大逻辑时间/周期的任务、线索或遭遇建立 proposal；
- 指向仍存活、具备已知位置与能力的角色，要求模拟在执行时重新校验；
- 建议玩家未来调查一个传闻、护送已开始迁徙的群体、寻找已存在的遗物；
- 保留多个候选或直接拒绝，不强迫世界闭合故事。

### 9.2 禁止

- 创建过去未发生的 canonical fact 或补写 EventJournal；
- 修改死亡、出生、位置、库存、关系或事件结果；
- 复活角色、瞬移人/物/消息，或替角色声明已经完成行为；
- 让死者承担未来任务；
- 把 artifact、belief 或时间相邻当成已发生原因；
- 先决定奖励/高潮，再倒推篡改历史。

proposal 至少包含来源 facts、机会类型、`future_only` 时间范围、`not_before` 周期/逻辑时间、参与角色、世界校验约束、状态 `pending_simulation_validation` 或 `rejected`，以及拒绝原因。planner 的“待校验”只表示契约合法，不代表世界模拟已接受或执行。

### 9.3 无解回退

没有完整模式或合法 proposal 时，按以下顺序降级：

1. `unfinished_story`：明确缺少哪个结局/因果/存活条件；
2. `factual_chronicle@1.0.0`：从 pack 的显式兜底定义解析，只按逻辑时间列出已绑定事实，不表达未登记因果；
3. 空候选报告：没有可安全表达的公开事实。

“故事不完整”是有效结果，不得为提高产出率放宽事实不变量。

## 10. 参考垂直切片

参考原型覆盖两个周期、15 种事件类型、四个正常模式、一个显式事实年表兜底和三种媒介。五组回归场景承担不同的证伪责任：

| Fixture | 主要证明 |
|---|---|
| `heroic_defense` | 显式事件链可形成事实性英雄防御传说 |
| `mining_tragedy` | 有/无明确因果的表达模态不会混淆 |
| `unfinished_migration` | 无结局时不补过去，只保留未完与未来机会 |
| `self_trace_next_cycle` | 上一周期事实可在下一周期被表达但不能预演发现 |
| `dead_actor_backfill_rejected` | 死亡角色不能被复活、移动或指派未来行为 |

原型是数据契约与不变量的可执行说明，不是内容规模、文学质量、社会传播模拟或 Godot 性能的证明。

## 11. 验收与故障分层

```powershell
python -m unittest discover -s prototype/narrative_mvp/tests -v
python prototype/narrative_mvp/tools/validate_packs.py --all
python prototype/narrative_mvp/tools/replay_fixtures.py --all --runs 100 --assert-golden
python prototype/narrative_mvp/tools/evaluate.py --all
git diff --check
```

失败必须先归类，再增加回归 fixture/test：

| 层 | 典型失败 | 修复方向 |
|---|---|---|
| 事实层 | hash 漂移、FactGraph 不能重建、无来源 fact | 修事件校验/抽取，不改写日志 |
| 模式层 | 错槽位、错版本、错误模式命中 | 修 PatternPack 或匹配器 |
| 约束层 | 伪因果、过去补写、死者 proposal、预算越界 | 收紧 gate 并保留拒绝回归 |
| 渲染层 | claim 无引用、模板漏槽、措辞暗含新事实 | 修模板/claim 生成，不放宽事实层 |

不得删除失败测试、降低事实引用要求、把 rumor 改名为 fact，或提高到无限搜索预算来通过验收。

## 12. 集成前置与剩余风险

若未来接入 Godot，适配器只能：读取不可变 EventJournal 快照、提交 proposal 到世界模拟的命令/校验边界、在模拟产生新事件后重新生成。它不能直接改场景树、角色状态或存档。当前仓库没有这项生产集成。

仍需后续验证：

- EventJournal 在实际运行时的唯一 ID、逻辑时间和可见性契约尚未定案；
- 社会模拟中的 observation、source lineage 与 AudienceBelief 尚无生产数据接口；
- 三种中文模板只验证事实安全和可复现性，不代表跨文化叙事质量；
- 研究分类的授权边界、翻译版本与地域偏差必须随来源台账持续复核；
- 大规模日志下的增量索引、性能预算、存档迁移和 Godot 序列化尚未测试；
- future proposal 的最终接受者、资源守恒与冲突仲裁属于世界模拟，不属于故事生成器。
