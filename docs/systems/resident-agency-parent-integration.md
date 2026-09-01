# Resident Agency Parent Integration：M7A、M7B 与 M8-v2

状态：`ACCEPTANCE REMEDIATION COMPLETE / CALIBRATION_ONLY EIGHT-RESIDENT 100-STEP OWNER-PREREGISTRATION PASS / HOLDOUT UNREAD / UI DIAGNOSTICS AUTOMATED VERIFIED / VISUAL PROVISIONAL / PRODUCT PARAMETERS NOT ACCEPTED`

日期：2026-08-11

权威进度：[`REQ-20260804-resident-agency-system`](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260804-resident-agency-system.md)

## 2026-08-11 验收修复完成

九项修复已经接入同一 parent-v13：dependent 保留年龄适当 M4A 生存知识但成人 prior/rule 仍为 0；settled seize failure 进入下一轮候选反馈且没有新证据时不重复；致死 Need 可抢占较长 Goal，成人 persistence 不得缩短冻结 emergency horizon；care success/failure 都进入具名 sink，`request_care` 走普通 signal；八人可持续推进至 Step 100；M8-v2 execution seed 与实际 config seed exact 绑定；父轨迹包含四接收者两轮 M7B receive/interpret/respond/invest；仓库根测试入口真实收集 145 项；Owner UI 提供只读异常诊断且保持 public/self/audit 隔离。

Owner 在量化预注册之后进一步授权“所有合理微调参权限”。本次只在 parent-v13 的 `CALIBRATION_ONLY` overlay-v3 内使用该权限：补齐有限且会扣账的食物、水与热支持、年龄适当的 consume/gather/warm/care 知识与规则、显式庇护/恢复/能力代价和较长学习记忆；Need/Goal 的 nutrition 有效阈值为 51，hydration 有效阈值为 59。原 M4A hydration base 仍为 60，原 standalone packs、holdout pack/seed/fixture、死亡规则和权威算法不变。没有增加无限资源、没有 actor 特判的必胜脚本，也没有读取或执行 holdout。

独立只读 `mcsk-resident-parent-acceptance-audit-v5` 从真实 parent fixture 运行至 absolute Step 100，状态为 `OWNER_PREREGISTRATION_PASS`，26/26 门槛通过：8/8 存活、死亡 0；最长相同失败 1、最长 rejection 1；active Goal 无候选率 0、紧迫 Goal 暂停 0；在手资源未使用按“先休息、下一步本人消耗 basic-care”的 exact 两步证据结算后为 `6/173 = 3.4682%`；每一步和终态七类资源守恒差额均为 0；八类动作、每人 4—6 类；`remain + rest` 为 52.9891%，非豁免重复为 1.2228%；7 人产生 care/threat-contact 互动，6 人产生学习。same-seed、Step 12 verified snapshot-backed resume、final replay、Step 1—100 event→state lineage、逐人终态、M7B、M8 privacy、certificate/recognizer 零写均 exact。

最终报告的内部 SHA-256 为 `bc6deef8553397b886673be4e2be62435c102d41f39505c15e335fc72d6ee8c3`，完整 JSON 文件 SHA-256 为 `2c7167395458901568aa553096cd7ac34b35d46d3d3cd5b9d42dbec07745a82a`。终态 config/state 分别为 `797c286d8a24d21b246c716117dd64c82737e984e037911aea2bde06632c3a88` / `f2592e507c1d232c29a5e71d25224a91df828fbe297fa362251d57c7f162f736`，head sequence 为 18590。2026-08-07 未调参 Step 35 全员死亡与 audit-v2 hash `3198df…14f91` 继续作为首错历史，不再代表当前 calibration。

audit-only Owner 诊断隔离预览仍通过 20/20 自动化测试，受保护 Owner HTML 未变；因本地 `file://` 被浏览器安全策略拒绝，新的桌面/移动视觉证据仍为 `PROVISIONAL`。这不影响本地 Python reference/evaluation 的 100-Step 结论，但仍禁止把本结论提升为产品参数、72 人、Railway 或 Godot production 验收。

## 1. 结论与证据等级

本父任务把已经分别验证的 M7A 与 M7B 参考切片接入 main 的 M2—M6/M8，而不改写各自 standalone 版本：

```text
M7A standalone: config-v11 → state-v11 → event-v9 → evidence-v8-draft
M7B standalone: config-v12 → state-v12 → event-v10 → evidence-v9-draft
parent:          config-v13 → state-v13 → event-v11 → evidence-v10-draft
game read:       mcsk-game-read-v2 / M8-v2 packs
```

父版是新的 opt-in `INTEGRATED_REFERENCE_ONLY` 路径。它证明：同一可 replay 八人世界可以同时保存 M7A contact/body/resource/逐人归因链、M7B proposal/response/participation/affiliation 链，并通过显式适配器把合法的 M7A 公开后果作为同 owner 的 M7B interpretation evidence。它不把历史 config-v10/M8-v1、v11 或 v12 snapshot/event 向上或向下静默转换。

这不是参数产品验收、72 人扩展、Railway 发布、Godot production、战争、国家、group actor、领导权、宗教状态、神圣状态或超自然世界事实实现。

## 2. 版本、来源与写权限

`mcsk-resident-agency-parent-integration-v1` 同时承诺两份 source contract 的 exact config/event version 与 SHA-256。v13 state 保存父合同 commitment；event-v11 统一承载已验证的 M2—M7 事件，但每类事件仍由原责任 validator/reducer 处理。

父合同中的所有额外授权固定为 `false`：

- `group_actor`
- `leadership_state`
- `legitimacy_score`
- `supernatural_world_fact`
- `war_state`
- `production_deployment`

M7B certificate、game-read recognizer、UI 标签或公开 claim 都没有 reducer/selector/settlement 写权限。攻击接触只有 M7A 的 `HIT → M3 exposure → M3 body transition` 窄链；资源夺取或被迫交付仍是之后独立的普通资源结算。

## 3. 唯一 M7A→M7B 适配器

`mcsk-m7a-to-m7b-evidence-adapter-v1` 只接受父 event-v11 中两类公开已结算事件：

- `resident_attack_contact_resolved`：interpretation owner 必须列在 `observer_actor_ids`；
- `resident_threat_response_settled`：interpretation owner 必须是 issuer 或 target party。

每条适配记录 exact 保存 source event ID/kind/schema、observer、visibility basis、source event canonical commitment 与 `authorization_effect=none`。M7B coordination record 对非空 M7A evidence 做一对一校验，不能只提交一个 ID 或标签。

以下输入在任何写入前 fail closed：private intent/interpretation/observation/attribution/edge、event-v9/v10、未知 kind、缺 observer/party 可见性、跨 owner、source commitment 漂移、记录与 source 不一致。standalone v12 继续只允许空 M7A evidence；适配器不会反向修改 v11/v12。

## 4. M8-v2 与三视角

父级八人 fixture 使用 `mcsk-resident-game-read-v2-integration-v2` 与四个 M8-v2 packs。具名 public/self(p003)/audit factories 默认创建 v13 session；直接构造 legacy session 的默认行为仍保留 v10/M8-v1，以保护原测试与调用方。

- public 只构造公开 settled fact、safe M7 summary、公开 claim 边界与 `UNKNOWN/REDACTED`；
- self 只增加 p003 自己的 body/Need/Goal/rule/relation、M7A 私有投影与 M7B 只读证书；
- audit 为八人保留 scope/owner/type/phase/source/tick/raw payload 与合法 adapter lineage。

relation、threat-contact、coordination、ritual、legitimacy、order recognizer 在当前 fixture 为 `READ_ONLY_AVAILABLE`；religion 与 sacred 仍为 `UNAVAILABLE_NOT_AUTHORIZED`。八个 recognizer 均 `write_authority=false`，可用证书也固定 `authorization_effect=none`。

当前通过验收的父级初始 source 为 step 8、head sequence 1754，共 1755 条事件：

| commitment | SHA-256 / ID |
| --- | --- |
| config | `797c286d8a24d21b246c716117dd64c82737e984e037911aea2bde06632c3a88` |
| head event | `e000001754:a6e3593c941508f3` / `e6f268cd23aebd27873d28f1db24c51a28b5713ff5faa9bbf5b7e04aea65fb6a` |
| state | `b7887c8c1d6dc1b4d3811b20d9b183d62dad502d2e0d94859d46a5728585cc67` |

这些 commitment 只标识当前 local calibration fixture，不是产品参数或生产数据。

## 5. 验证收据

2026-08-11 最终收据：仓库根规定命令真实收集并通过 145/145（376.900s）；M8/game-read/session/server 聚焦 26/26；fixed_scene_v2 20/20；三个 Node syntax check PASS；`verify quick` 为 ecosystem 473/473、observer-v1 22/22、fixed_scene-v1 6/6；E01—E15 正式重建与独立 status 均为 15/15 overall PASS。独立八人 Step 100 不是单测替代品，而是另一次 329.2 秒的全系统运行；其 26 个 Owner 门槛和逐人记录全部通过。最终又在一份保留原 Git 历史、叠加当前全部非临时项目文件且前后均为 clean 的独立本地克隆中运行同一 `verify full`，22/22 全部 PASS（726.8s）；完整日志 SHA-256 为 `310e45f8084537414fd8a8179a2201b8c4a161047a3f532a817f429c5fa6da43`。这关闭了共享 dirty worktree 无法直接满足历史 scope gate 的环境例外。

此前 Step 35 audit-v2、Step 12 smoke `02a8e24b…3add` 与修复前长跑 `084d9080…0da9` 只作为发现首错的历史证据，不再代表当前 source。

以下为 2026-08-06 父集成历史收据，继续保留作回归证据：

- M7A standalone 9/9、M7B standalone 3/3、父合同/adapter 4/4 PASS；
- threat、coordination、parent、read contract/privacy/parent、fixture、legacy session、parent session 与 server 联合聚焦 46/46 PASS；
- `fixed_scene_v2` 5/5、Node syntax 与 DOM harness PASS；
- `verify quick`：ecosystem 472/472、observer-v1 22/22、fixed_scene-v1 6/6 PASS；
- E01—E15 正式 rebuild 与只读 status 均为 15/15 overall PASS；
- `verify full` 的有效结果为 21/22：M runtime 的单个可再生 `__pycache__` 已定点删除并由 independent validator 160/160 复验，唯一剩余失败是历史 Pilot05 `WORKTREE-SCOPE` 对受保护 dirty worktree 的预期拒绝；
- repository-local code-indexer 全量结果为 50 indexed / 77 skipped / 0 warnings，52 个生成物二次组合 SHA-256 `8c3d6fc3145c7dd032c12666b381073ffbe96c25983c0df9528b6ec1b7dd9cc0`，drift 0。

真实浏览器收据：[`RESIDENT_GAME_READ_V2_PARENT_20260806.json`](../../prototype/mcsk_game_ui/fixed_scene_v2/browser_receipts/RESIDENT_GAME_READ_V2_PARENT_20260806.json)，结果 `PASS_LOCAL_INTEGRATED_REFERENCE_ONLY`。desktop `1280×800`、mobile `390×844`、public/self/audit 均无横向溢出或 console warning/error；一次 step 从 5 精确推进到 6，选人、recognizer rename/hide 与证据审阅保持 state hash 不变。

## 6. 历史保留与停止线

- config-v1—v10、`mcsk-game-read-v1`、fixed_scene-v1 和所有既有归档语义不变；
- M7A-v11 与 M7B-v12 仍可独立验证，不被 parent snapshot/event downcast；
- legacy config-v10/M8-v1 fixture、packs、serializer/session tests 与旧浏览器收据继续作为历史回归证据；
- 两个隔离 worktree 只读使用，最终 HEAD 均为 `de9b63dd3418ee3b5e20c6462b4ef39be83f0b63`，只读 status 为 M7A 63 / M7B 61 条既有记录；未 reset、stash、清理、覆盖、stage、commit、push 或写全局 safe-directory 配置；
- 当前在本地八人 integrated reference Stop。72 人、Railway、public hosting、production identity、Godot、产品参数接受、group/leadership authority、religion/sacred state 与 supernatural fact promotion 必须由后续明确授权另行进入。
