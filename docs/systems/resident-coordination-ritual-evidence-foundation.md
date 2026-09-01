# 居民提案、仪式参与与只读证书参考切片

Status: `REFERENCE_VERIFIED / M7B_REFERENCE_ONLY / READ-ONLY_CERTIFICATES`

Request: `REQ-20260804-resident-agency-system / Packet 7B`

## 2026-08-07 四人长轨迹验收补充

新增 source-bound 四接收者、两轮 coordination evidence fixture。每轮由一个具名 proposal 开始，p001/p005/p006/p007 各自形成 `receive → interpret → respond → invest`：response 引用提案之后该居民的首个 ordinary `action_settled`（允许如实记录 `REJECTED`），participation/investment 则必须引用之后首个 `COMPLETED` 普通动作。fixture 最多额外推进一个 World Step；仍缺完成动作即 fail closed，不得复制响应或脚本化成功。

parent-v13 实际链从 Step 4 推进至 Step 8，两轮共增加 44 条 coordination 事件：proposal 2、receive 8、interpret 8、response claim 8、response record 8、participation 8、outcome 2。p005 第一轮 response 如实引用 Step 5 的资源不足拒绝，participation 引用 Step 6 的完成动作。certificate/recognizer 只读，开关前后 state hash 差异为 0；没有 group actor、leader、membership、ritual、legitimacy 或 order 写权限。

## 1. 结论与证据等级

Packet 7B 增加独立 opt-in 参考路径：

`config-v12 → state-v12 → event-v10 / mcsk-resident-action-evidence-v9-draft`

它证明局部提案、公开仪式、参与、加入、退出、领导与合法性证据可以从具名居民的重复事件链重建。提案者只提交自己的提案；每个接收者分别接收、私下解释、公开回应；参与只引用已经通过普通候选、可行性、选择、尝试与结算链完成的动作。证书只读取事件副本，不写 state，不进入候选生成或比较。

这不是 Godot production、公开 API/UI、宗教组织、祭司权限、国家、战争、客观神迹或全局合法性系统。`ritual`、`sacred`、`priest`、`membership`、`leader`、`legitimacy` 与 `order` 都没有能力或结算权限。

## 2. 逐人因果链

公开提案必须绑定本地物理信号，或绑定本地实体载体并同时引用提案者已经结算的普通动作。随后每个接收者独立形成：

1. `resident_coordination_received`：本人对信号到达、本人观察或可达实体载体的私有接收记录；
2. `resident_coordination_interpreted`：本人私有解释，可引用本人的 M5 belief/rule head 与本人的 M6 directed relation head；
3. `resident_coordination_response_claimed`：本人以之后的普通动作作为公开回应证据；
4. `resident_coordination_response_recorded`：本人把私有解释与公开回应重新绑定。

跨 owner 私有 parent 被拒绝。standalone v12 不消费 M7A，因此 `m7a_evidence_event_ids` 只允许空列表并 fail closed。`forced_presence_only=true` 只是本人接收记录的限定，不推导接受、相信或合法性。父级 v13 的非空输入只能走 §8 记录的独立适配器，不能放宽 standalone reducer。

## 3. 普通动作投入与群体边界

`resident_coordination_participation_recorded` 不执行动作，只引用该参与者在提案之后已经完成的 `action_settled` 与可选 world facts/cost evidence。允许的 operation 仍是冻结内核中的普通移动、停留、信号、采集、消费、资源转移、休息、照料、求助与回避；不存在 `perform_ritual` 或 group action。

`resident_affiliation_claim_recorded` 只记录某个人的 `join_claim`、`exit_claim` 或 `remain_outside`，并要求该人的后续信号或普通动作。加入或退出不会移动 actor、改变能力、复制信念或创建 group actor。状态只保存 proposal/evidence ID、逐 actor 私有记录与 append-only history；没有 `groups`、`leaders`、`legitimacy_score` 或 `cohesion_score`。

## 4. 参数包与回退

M7B 使用四个 exact-key、内容 hash 固定的 D7 A 参数包：

| 参数包 | 责任 |
| --- | --- |
| `coordination_m6_integration` | 冻结 M5/M6 owner 边界、普通操作清单、M7A fail-closed 适配与标签零授权 |
| `proposal_delivery_response` | 1—5 名接收者、逐人 delivery/interpretation/response、跨主体私有 parent 禁止 |
| `participation_affiliation_lifecycle` | 一人一主动作、至少两名投入者、重复 tick、join/exit/outside append-only 历史 |
| `coordination_certificate_window` | 领导、边界、仪式、合法性证书的观察窗和最小证据，不提供总分 |

Calibration fixture 为 `mcsk-resident-coordination-calibration-v1 / seed 2026080607`；holdout proposal 为 `mcsk-resident-coordination-holdout-v1 / seed 2026080697`；观察窗均为 24 ticks、容差 0。参数状态分别为 `CALIBRATION_ONLY` 与 `PROPOSED_FOR_HOLDOUT`，未成为产品定值。

回退只允许停用 config-v12 并继续 byte-exact v1—v10。不得 downcast v12 event/snapshot、删除历史、把证书写回状态、自动切换参数包或清理并行 worktree。

## 5. 四类只读证书

`build_coordination_read_projection` 从事件副本重算：

- `local_leadership`：同一人的重复提案、不同回应者、不同投入者与结果声明；竞争提案者使证据成为 contested；
- `coordination_boundary`：逐人 participation/join/refuse/outside/exit 轨迹；
- `public_ritual_evidence`：实体/信号载体、公开回应与至少两人的普通动作投入；不推导相信或超自然效果；
- `local_legitimacy`：严格分开 `power_capability_evidence`、`actual_compliance_evidence`、`normative_acceptance_evidence` 与 `governance_performance_evidence`。

证书没有 leadership/legitimacy/cohesion 总分，`authorization_effect` 恒为 `none`，只引用非私有 evidence event IDs。关闭 recognizer 或改名只改变只读输出；不会改变 journal、state、下一次候选或结算轨迹。

## 6. 4—6 人 fixture 与反事实

六名焦点居民为 `p001`—`p006`。主链使用 `p004` 提案，`p005`/`p006` 至少各投入一个已结算普通主动作，`p001` 明确拒绝并保持在外；`p005` 随后提出竞争提案并记录加入/退出，`p002`/`p003` 作为因果隔离旁观者用于不变性核对。实际协调链为四人，未进入 72 人。

预注册 S03—S05/S07—S10 覆盖逐人私密/公开边界、claim-only 与真实成本、仪式与物质协作、提案者/载体移除、到场/服从与规范接受分离、recognizer 关闭/改名，以及象征文本消融。移除 participation 会使领导/治理证据不足；移除载体或 ritual presentation 会使仪式证书不成立；只改 symbolic text commitment、证书名称或加入隔离旁观者不改变焦点证书内容之外的世界轨迹。

## 7. 验证与停止

专项测试验证了：v12/state-v12/event-v10 opt-in、四包、四人逐人链、M5/M6 same-owner head、跨 owner 与 standalone 非空 M7A 输入 fail-closed、至少两名真实主动作投入、拒绝/加入/退出、重复提案、竞争提案者、提案者/载体/participation/ritual/text/certificate 消融、四维合法性、无总分、无 group actor、资源/身体/人口零写入、隔离旁观者、snapshot/event replay、下一步同轨迹，以及 recognizer off/rename 零写入。

M7B standalone 在 4—6 人 reference gate 停止；它本身没有 M8/API/UI。当前父任务已另行完成 v13 + M8-v2 的本地八人集成，但没有修改这个停止线，也未启动 72 人、Railway、战争、国家、完整宗教组织或 production。

## 8. 当前父级适配边界

父级 `config-v13/state-v13/event-v11` 以内容 hash 同时承诺 standalone v11 M7A 和 standalone v12 M7B，并新增唯一适配器 `mcsk-m7a-to-m7b-evidence-adapter-v1`。它只接受父 event-v11 中公开、已结算的 M7A contact/response，并要求当前 M7B interpretation owner 确实是 contact observer 或 response party。适配记录逐条保存 source event ID/kind/schema、observer、visibility basis、source commitment hash 与 `authorization_effect=none`。

私有 M7A state/head、旧 event-v9/v10、未知 kind、无 observer/party 可见性、跨 owner 或仅有标签的输入全部拒绝。证书仍从事件副本重算，不能写 group actor、leader state、legitimacy score、身体、资源、移动或人口。联合合同、M8-v2 三视角和验证收据见 [父级集成合同](resident-agency-parent-integration.md) 与 [game-read-v2 集成记录](resident-game-read-v2-integration.md)。
