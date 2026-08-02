# Echo Reforged 最小完整社会内核（MCSK）工作基线索引

> 状态：**MCSK P0 工作理论基线（待模拟结果验收；验证夹具非项目正典）**
>
> 审查日期：2026-07-20
>
> 版本与纸面证据包：v0.9.6 / `MCSK-ORC-2026-07-15-r7`（v0.9.2/r3、v0.9.3/r4 为历史证据；v0.9.4/r5 为未冻结指纹的失败审计草案；v0.9.5/r6 为有冻结指纹、后由 `AUD-FIDELITY-01` 取代的历史工作基线）
>
> 当前边界：理论、纸面状态推演、内部归档实验、反事实与文档治理；Pilot04 正式批 archive/audit PASS、机制 INCONCLUSIVE；M 技术架构与 K4 scoped overlay 已资格化，M runtime reference system design 已完成并通过 67 项测试与 160 项独立校验；当前无 Pilot05 M empirical verdict，Godot production 未实现

## 运行状态账

| 范围 | 归档/内容状态 | 机制或运行结论 | 可作出的最强表述 |
|---|---|---|---|
| [DH-PILOT-01](./runs/v0-dh-pilot-01.md) | archive verifier **PASS** | **INCONCLUSIVE** | 当前可复算的内部归档实验 |
| [DH-PILOT-02](./runs/v0-dh-pilot-02.md) | archive **PASS** | **INCONCLUSIVE** | 当前可复算的内部归档实验 |
| [DH-PILOT-03](./runs/v0-dh-pilot-03.md) | archive **PASS** | **INCONCLUSIVE** | 当前可复算的内部归档实验；`LOADED_OBJECT_PHYSICAL_INFEASIBILITY` 只适用于第三批新增四格组 |
| [DH-PILOT-04](./runs/v0-dh-pilot-04.md) | **RUN COMPLETE**；archive/audit **PASS** | **INCONCLUSIVE** | prereg A、runner C 与结果证据已通过 [PR #1](https://github.com/gdszyy/echo-reforged-design/pull/1) 以 merge commit 合并至 `main`；非 independently time-anchored |
| [DH-PILOT-04 POSTMORTEM](./runs/v0-dh-pilot-04-postmortem.md) | analyzer/auditor **PASS**；**POST-HOC / EXPLORATORY** | **THEORY_REQUIRED**（不回写正式 verdict） | Pilot05 正式运行与 prereg freeze **NO-GO**；未产出 Pilot05 proposal |
| [DH-PILOT-05 READINESS](./runs/v0-dh-pilot-05-readiness.md) | definition/contract/independent validator **PASS** | **OWNER_THEORY_DECISION_REQUIRED**（历史阶段） | 当时 Q/M/P 尚未唯一选择；后续已选择 M，但未创建 Pilot05 proposal、freeze、formal run |
| [DH-PILOT-05 M TARGET](./runs/v0-dh-pilot-05-m-target.md) | Owner decision / M-specific independent validator **PASS** | **NO_VALID_MEASUREMENT** | M 为唯一主目标，Q/P 延后；qualified architecture + executable reference 已完成，但尚无 production endpoint 或 empirical run |
| [DH-PILOT-05 M ARCHITECTURE + K4 OVERLAY](./runs/v0-dh-pilot-05-m-target.md#11-k4m-条件证伪增补已授权并生效) | architecture 31/31、independent 86/86、tests 26/26；overlay validator 117/117、tests 35/35 **PASS** | **K4_M_SCOPED_CONDITIONAL_FALSIFIER_EFFECTIVE** | [M-only 增补](../../../experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment/k4-m-scoped-conditional-falsifier-amendment.md) 已生效；当前无 empirical verdict，未授权 proposal/prereg/formal |
| [M RUNTIME SYSTEM DESIGN](../../../experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/README.md) | reference replay **PASS**；tests 67/67；independent validator 160/160 **PASS** | **REFERENCE SYSTEM DESIGN COMPLETE** | 私人来源记忆从感知/原因/记忆三账本绑定重放后只增加普通候选；选择/执行/结算保持通用；production **NOT IMPLEMENTED** |
| production | **NOT IMPLEMENTED** | 不适用 | 当前实验工具和纸面契约不是生产系统 |

[V0 证据基线审计](./runs/v0-evidence-baseline-audit.md)绑定 Git 归档提交 `72f5ab870a68f63c7cecd394b0c1442485ebac25`。Pilot01–03 的字节闭包和 canonical verifier 当前可复算，机制结论仍均为 INCONCLUSIVE；没有发现独立时间锚。Pilot04 已在单独 Goal 授权下完成一次正式批：prereg A `47fbfae07035a96c5dffc7d29df265c3c853da17`、attestation B `cf27dd94dc950e1b33fb6a0e767c80a42ad21214`、runner C `ebf879060c64f818479229668a85c120c911e0ce`、evidence commit `75fba310d2103f99e9050b899e4f195f41263e5f`，archive/audit PASS，机制 INCONCLUSIVE。完整六提交证据链已通过 [PR #1](https://github.com/gdszyy/echo-reforged-design/pull/1) 以 merge commit `d9ca1b9c4494094cea8b7b77cca26ab1c9c65566` 合并至 `main`。当前状态为 **MERGED TO MAIN / RUN COMPLETE**；不得称 independently time-anchored、production-ready 或 MCSK/V0 机制整体通过。

## 1. 本目录的用途

`[证据:C][状态:已约束]` 本目录服务于当前 `/goal` 所定义的“矿镇—外部供给点—商路”最小完整社会内核。当前 `/goal` 固定范围和硬闸门，但不把后续综合出的 `[S]` 结论自动升级为既有正典 `[C]`。

`[证据:C][状态:工作基线]` 2026-07-14 用户决定不设置预批准；当时先直接采用 v0.9.2，由 Codex 验收模拟结果并据结果修订。本目录保留该历史证据及后续版本的 K0–K5 契约、纸面切片、反事实与失败记录；工作基线可证伪，不等于代码已实现。

`[证据:C][状态:工作基线]` 用户随后明确社会现象不得由 Owner 预选或从模块池启用。v0.9.3 要求所有货币、义务、债务、产权、岗位、家庭、组织、制度、价格和宏观路径都由同一通用事实—主体行动链形成，再由世界内主体提出可争议称谓、由外部审计者只读识别。识别器没有世界写入权。

`[证据:C][状态:工作基线]` 2026-07-15 用户确认主体可以已有普通语言，但意义属于具体主体，允许漏听、误解、遗忘和改变；新记号与新社会含义仍从局部互动形成。v0.9.4/r5 据此增加私人意图—物理信号—接收痕迹—个体解释链、记忆父因、相邻候选谱系、首次形成中立性与 H-12，但其 H-12 预注册经审计失败，未退出且没有冻结指纹。

`[证据:S][状态:历史记录]` v0.9.5/r6 修订了十段个体语义链、信号因果贡献、首次形成隔离与有界搜索/停止条件，并以六份实质文件的冻结指纹退出当时的纸面闸门。后续审计发现它没有明确保持“已经形成、仍被主体保留且在冻结未来窗口内因果可达”的未外显私人来源记忆、优先事项与未尝试意向，也没有无请求主动发起的独立夹具；该缺口以 `AUD-FIDELITY-01` 永久保留，r6 因而被 r7 取代，但其指纹、结论和三十九项失败记录仍作为历史证据保留。

`[证据:S][状态:工作基线]` v0.9.6/r7 只修上述最早缺口：因果活跃私人状态不得因人物提级、降级或暂未调用而无父因消失；压力或资源条件改变后，后续行动仍须经普通的局部观察、候选、尝试与结算链，可表现为实际请求/线索到达后的响应，也可表现为没有请求时主动搜索、询问、观察或准备。两条路径不是预写行为类型，不创建感激值、恩情账、报恩任务/队列或社会动作。r7 的纸面判定契约已退出，当前保留四十一项永久失败（旧三十九项 + `AUD-FIDELITY-01` + `NEG-FIDELITY-INTENT-01`）；私人状态的运行形成、间隔保持、实际调用、候选贡献和目标盲生成仍为 `UNPROVEN`，生产实现未完成。

## 2. 文件与成熟度

| 检查点 | 文件 | 当前状态 | 权威边界 | 标签 |
|---|---|---|---|---|
| K0 | [用户决策与证据台账](./k0-owner-decisions-evidence.md) | r7 边界复核已退出 | 用户要求直接修补通用契约缺口；无新增 Owner 社会结果选择，范围、标签、迁移和结果验收规则可追溯 | `[证据:C][状态:工作基线]` |
| K1 | [因果内核](./k1-causal-kernel.md) | 已纳入 v0.9.6/r7 工作基线 | 保留 r6 十段链、三层隔离、六族规则、个体语义、记忆父因与相邻候选；新增因果活跃私人状态的跨精细度行为等价 | `[证据:S][状态:工作基线]` |
| K2 | [社会再生产](./k2-social-reproduction.md) | 已纳入 v0.9.6/r7 工作基线 | 人口/照料/物质闭合；精细度切换保留仍有未来因果作用的私人状态；社会模式继续只读识别 | `[证据:S][状态:工作基线]` |
| K3 | [矿镇切片](./k3-mining-town-slice.md) | 已纳入 v0.9.6/r7 工作基线 | r6 历史夹具保留；r7 以形成/确认分批和 `CF-14G/Q/M/P` 覆盖私人状态保持、请求/线索响应、来源贡献与无请求主动窗口；夹具非正典 | `[证据:S][状态:工作基线]` |
| K4 | [验证与反事实](./k4-verification-counterfactuals.md) | r7 纸面判定契约已退出 | H-01—H-10 历史回归及 H-11/r6 H-12 契约保留；r7 补私人状态跨精细度保持和延迟行动双路径，目标盲运行未证明；四十一项永久失败全部保留 | `[证据:S][状态:工作基线]` |
| K5 | [工作基线启用与完成性审计](./k5-owner-review-audit.md) | 已退出（r7 治理） | 保留 r3/r4 来源、r5 失败草案与 r6 冻结指纹，锁定 r7 当前指纹、同步权威入口并交接模拟结果验收 | `[证据:C][状态:工作基线]` |
| 当前基线 | [最小完整社会内核](../minimum-complete-society-kernel.md) | v0.9.6/r7 已启用 | 当前唯一 MCSK P0 工作理论入口；可由模拟结果证伪和版本化修订 | `[证据:C][状态:工作基线]` |

`[证据:C][状态:已约束]` K0–K5 已按 r7 在当前纸面与治理范围内退出；这不把 S 级理论结论升级为既有世界正典，也不表示状态保持、候选贡献、目标盲生成或代码实现已经通过运行验收。仓库 `README.md` 与 `social-emergence-simulation-framework.md` 只在 K5 同步当前入口和成熟度。

### 2.1 P1 独立专题与纸面证据（不属于 r7）

| 专题 | 文件 | 当前状态 | 权威边界 |
|---|---|---|---|
| 货币开放形成 | [货币涌现的证据、判定与反事实](./p1-money-emergence-research.md) | 讨论稿 r1；运行 `UNPROVEN` | 不预写货币、币种、起源或阶段，只读识别局部货币样功能 |
| 义务/债务开放形成 | [义务／债务涌现的证据、判定与反事实](./p1-obligation-debt-emergence-research.md) | 讨论稿 r1；运行 `UNPROVEN` | 不预写义务、债务或契约类型，只读识别未来表现关系 |
| 多视角故事 | [开放发现、讲述与权限契约 r4](./p1-multiview-story-open-discovery.md) | 纸面契约无未退出硬失败；运行 `UNPROVEN` | 个人内在、实际讲述、全景投影和玩家知识分离；故事只读 |
| 多视角故事证据 | [`MV-PILOT-01` 纸面契约批](./p1-multiview-story-paper-pilot.md) | 整体 `INCONCLUSIVE`；三项失败已保留 | 作者夹具，不是目标盲模拟结果；确认批 `NOT RUN` |
| 局部评价、品行与道德意义 | [开放形成契约 r2](./p1-local-evaluation-character-morality-emergence.md) | 独立纸面复核 `PASS`；运行 `UNPROVEN` | 评价是局部、有来源、可错且可修订的个人版本，不是字段、类型池或全局声誉 |

`[证据:S][状态:G]` 上述 P1 文档只冻结研究问题、通用责任、反事实和失败闸门，不进入当前 P0 指纹，不表示系统已经自然形成货币、义务、故事、评价或道德常识。没有自然样本时必须报告 `INCONCLUSIVE`，不得让 Owner 预选社会结果，也不得把纸面夹具冒充模拟结果。

### 2.2 跨仓研究证据固定账

`[证据:C][状态:已约束]` 2026-07-17，Owner 授权把下列八份 `echo-alchemist` 实际引用版本形成独立 evidence commit、push 到远程，并允许本仓按固定 commit 引用。固定提交为 [`13598bf0f01eddac4f5648683d25a009cd6eb98a`](https://github.com/gdszyy/echo-alchemist/commit/13598bf0f01eddac4f5648683d25a009cd6eb98a)，其父提交为 `17ee5c5f0fb52569462178385667192188d6e20c`。SHA-256 按该提交中的 Git blob 字节计算，不使用 Windows 工作树换行版本。

| 来源 ID | 固定来源 | 提交内容 SHA-256 |
|---|---|---|
| XR-MCSK-01 | [综合研究笔记](https://github.com/gdszyy/echo-alchemist/blob/13598bf0f01eddac4f5648683d25a009cd6eb98a/docs/v3_research/research_notes.md) | `aa5f0649945192bf69a5c7954955b1b63435d84db48cce71c75f9c3ec26113b2` |
| XR-MCSK-02 | [信念笔记](https://github.com/gdszyy/echo-alchemist/blob/13598bf0f01eddac4f5648683d25a009cd6eb98a/docs/v3_research/research_notes_belief.md) | `89d1c8839a925b54e7a14157c71e53acf073af04c5f0df4aff318493a696ec8c` |
| XR-MCSK-03 | [经济与商路笔记](https://github.com/gdszyy/echo-alchemist/blob/13598bf0f01eddac4f5648683d25a009cd6eb98a/docs/v3_research/research_notes_economy_trade.md) | `0ae5dff974a8a6050385cb2d383a6cde36ecf74ff1316c32e65a8f9dec815e2d` |
| XR-MCSK-04 | [团体笔记](https://github.com/gdszyy/echo-alchemist/blob/13598bf0f01eddac4f5648683d25a009cd6eb98a/docs/v3_research/research_notes_group.md) | `848454c64333aa5d7f75f6b9075c697b57c7bd4f5bc82a86c5c432fd956d8997` |
| XR-MCSK-05 | [领导—追随笔记](https://github.com/gdszyy/echo-alchemist/blob/13598bf0f01eddac4f5648683d25a009cd6eb98a/docs/v3_research/research_notes_leadership_followership.md) | `8268961f5612dba548ab7f9fc841f04d13166718b9082d14c96497ad829507ca` |
| XR-MCSK-06 | [历史反补笔记](https://github.com/gdszyy/echo-alchemist/blob/13598bf0f01eddac4f5648683d25a009cd6eb98a/docs/v3_research/research_notes_retroactive.md) | `c8acee182c61526f4ee8618718e723627454af46480e2713ad9ce12dd0c9f9fe` |
| XR-MCSK-07 | [分工笔记](https://github.com/gdszyy/echo-alchemist/blob/13598bf0f01eddac4f5648683d25a009cd6eb98a/docs/v3_research/research_notes_social_division_of_labor.md) | `a166fd54027413ef276f202a7325792bd137df0052ce06ced2373636991a43e8` |
| XR-MCSK-08 | [故事筛选笔记](https://github.com/gdszyy/echo-alchemist/blob/13598bf0f01eddac4f5648683d25a009cd6eb98a/docs/v3_research/research_notes_story_sifting.md) | `4a4e49690100caba3ae968ba41f30b1ea46c51602dc42a7b4a90e5664f28a764` |

`[证据:C][状态:已约束]` 该跨仓授权只关闭本证据包的发布与固定引用边界，不把研究笔记升级为项目正典、机制定案或外部时间锚；它本身未授权 Pilot04 正式运行，正式批由后续单独 Goal 授权。三份 P1 文档中的 19 个原 repo-escape 已全部改为上述固定提交 URL。

## 3. C/F/R/S/D/G 图例

`[证据:S][状态:工作基线]` 证据来源与结论状态是两个不同维度，必须同时显示：

| 代码 | 维度 | 含义 | 使用限制 |
|---|---|---|---|
| C | 证据 | 既有 Echo Reforged 正典，或当前 `/goal` 直接写明的范围/硬约束 | 只在原有作用域内有效；不能把派生结论一并升级为 C |
| F | 证据 | Echo V3 已形成的正式机制或验收标准 | 可支持候选机制，但不自动覆盖 C |
| R | 证据 | 定向研究笔记中的理论、模型或案例 | 只能支持；不能单独成为项目定案 |
| S | 证据 | 本轮跨来源综合、纸面假设或切片设定 | 必须有证伪、反例或验证入口 |
| D | 状态 | 需要用户逐项选择方向 | 未决时只能分支、冻结或排除，不得伪装成正典 |
| G | 状态 | 仍缺理论契约、证据或验证 | 必须标出最早受影响检查点，不得用 D 掩盖 |

`[证据:S][状态:工作基线]` 推荐格式为 `[证据:C/F/R/S][状态:已约束/工作基线/D/G]`。一条结论只选一个主要证据等级；其他来源放在证据栏。已决定的 D 必须保留原问题与决策记录，生效结论再以带决策引用的 C 表示。

## 4. 当前检查点

| 检查点 | 退出判据摘要 | 当前判定 | 标签 |
|---|---|---|---|
| K0 | 范围、正典、P0/P1/P2、术语、迁移、证据和边界决策可审查 | r7 边界复核已退出；用户要求直接修补，不新增 Owner 社会结果选择 | `[证据:C][状态:工作基线]` |
| K1 | 因果、三层隔离、六族规则、个体语义、记忆父因、相邻候选、时间、关系和精细度守恒闭合 | r7 理论契约通过；因果活跃私人状态跨精细度保持已可判，运行保持与候选贡献待验 | `[证据:S][状态:工作基线]` |
| K2 | 社会再生产基础轨迹闭合，私人因果状态连续，社会模式只读 | r7 纸面通过；精细度可压缩表现但不得删除仍会改变未来行动的个体原因 | `[证据:S][状态:工作基线]` |
| K3 | 成熟再生产、首次形成与延迟行动确认夹具分离；响应/主动窗口均走通用规则 | r7 纸面分解与反事实覆盖；私人状态形成、实际调用、自主候选和分叉由真实运行验证 | `[证据:S][状态:工作基线]` |
| K4 | 理论硬闸门、消融和失败测试契约完成且反例保留 | r7 H-08/H-12 纸面判定契约已退出；运行形成/保持/候选贡献和目标盲生成待验；四十一项永久失败保留 | `[证据:S][状态:工作基线]` |
| K5 | 工作基线启用、指纹历史、指向更新与模拟验收交接 | 已退出（r7 治理）；后续等待的是模拟结果，不是预批准 | `[证据:C][状态:工作基线]` |

## 5. 当前未决边界

- `[证据:C][状态:工作基线]` Beta 保留其物质/生态事实；是否在何处、对谁承担哪些货币功能不由 Owner 预选，只能从报价、接受、拒绝、兑现和再次转手轨迹形成局部画像，不能宣布全图通用货币。
- `[证据:C][状态:D]` 永恒之城的跨周期保留方式仍未决定，本轮不声称跨周期理论闭合。
- `[证据:C][状态:D]` 初始神话、固定遗迹、主角宿命与最终真相的预写正典边界仍未决定，本轮切片初态只是 `[S]` 试验夹具。
- `[证据:C][状态:D]` 剥削、迫害、死亡和偏见可为因果验证进行非图像化理论建模；具体展示黑暗度和内容边界仍未决定。
- `[证据:C][状态:工作基线]` 文档入口已确定；当前目录是工作理论证据包，验证夹具仍不是项目世界正典。

## 6. 后续模拟结果 Gate

`[证据:C][状态:工作基线]` v0.9.6/r7 已直接进入模拟验证。每批结果都必须先冻结基础初态、无目标等价历史证书、有界搜索与停止条件、外压、观察窗、唯一改变量和容差，再由 Codex 按私人语义不透明、信号因果贡献、噪声/修复、记忆父因、相邻候选来源、初态中立、社会标签无因果权、硬守恒、局部信息、多人下钻、匹配反事实、故事只读、提级收敛与玩家同链逐项验收。

`[证据:C][状态:工作基线]` 涉及延迟行动时，还必须把私人状态首次形成批与间隔保持/调用确认批分开，完整报告有无合格形成结果；沿 `CF-14G/Q/M/P` 分别检查人物精细度、请求或线索到达、来源记忆贡献及无请求主动窗口。高低人物预算不得删除、补造或向他人泄漏因果活跃私人状态；压力解除、资源恢复、故事标签或隐藏“感激/报恩”队列都不能直接创建候选或移动世界状态。无合格私人状态、无候选、候选被真实替代压过或来源贡献不可区分时必须记为 `INCONCLUSIVE` 或合法不行动，不得伪报系统已经形成感激、报恩或延迟帮助。

`[证据:C][状态:工作基线]` 失败时只修最早失效契约，保留包括 `AUD-FIDELITY-01` 与 `NEG-FIDELITY-INTENT-01` 在内的全部四十一项反例并形成新版本；专题讨论通用规则或世界边界，不替系统选择社会结果。纸面退出不证明运行中的私人状态形成/保持/调用、候选贡献、目标盲生成或生产实现已经完成。
