# Resident Threat, Violence, Fear and Coercive Compliance Foundation

Status: `REFERENCE_VERIFIED / M7A_REFERENCE_ONLY / READ_CONTRACT_DRAFT_ONLY`

Request: `REQ-20260804-resident-agency-system / Packet 7A`

## 2026-08-07 parent-v13 failure-feedback addendum

本补充只作用于 parent-v13 集成，不改 standalone config-v11 合同。一次 `seize_resource` 以 `REJECTED / source-resource-insufficient` settled 后，actor 的 M5 direct-outcome 记录会把同一 `(actor, source account, target, resource, amount)` seize 标记为无新证据不可连续重试；下一轮候选保留明确的 `settled-source-resource-insufficient-without-new-evidence` blocker，而不是让失败结果丢出 selector。

恢复条件只能是该 actor 之后通过普通、可见来源观察到同一 source account/资源收到新的公开 `resource_transferred`。时间经过、无关事件、私下篡改余额或读取 target 当前私有库存都不能恢复；合法新证据恢复后，候选重新进入普通 feasibility/selection/settlement。该反馈不授予夺取成功、fear、recognition、leader 或 group 写权限。

## 1. 结论与证据等级

Packet 7A 建立了独立、opt-in 的参考切片：

`config-v11 → state-v11 → event-v9`

它证明威胁可以先被逐人解释，目标仍保留普通候选和七类回应，攻击经过可失败的 attempt/contact 结算，只有 `HIT` 才能把明确 contact fact 交给 M3 injury 入口。资源夺取或被迫交付是之后独立的资源动作；信号、所持物、接触能力、fear、body、resource 与 recognition 没有合并为一个按钮。

这不是 Godot production、产品验收参数、公开 API/UI、写实伤害表现、战争、leader/group recognizer 或 M7B 实现。本文中的 calibration/holdout 结果只是 reference evidence；伤害大小、接触可信度、恢复比较、归因 delta、衰减和内容参数的产品能力继续为 `UNKNOWN`。

## 2. 权威链与禁止跨层写入

冻结的权威顺序是：

1. `intent`：issuer-private directed demand；
2. `signal`：公开物理信号，只携带有来源的 trace；
3. `interpretation`：target-private，记录相同措辞和能力可见性；
4. `options`：target-private，生成回应候选但不替目标选择；
5. `attempt`：普通 M4A candidate/feasibility/comparison/World Step；
6. `contact`：公开 `HIT/MISSED/EVADED/BLOCKED`；
7. `body`：只有 `HIT` contact 可作为 M3 exposure 的直接父因；
8. `resource`：被迫交付或夺取必须是独立资源结算；
9. `observe`：只为实际 observer 生成 owner-private observation；
10. `attribute`：owner-private attribution 更新逐人 directed component。

以下写入一律禁止：

- signal 直接转移资源；
- capability/weapon/object presence 直接写 fear；
- attack attempt 直接写 injury；
- contact 同时写 injury 和资源；
- coerced compliance 自动写 recognition；
- 无 observer 的后果自动写公开 reputation；
- presentation profile、措辞强度或 read 层反向改变 state hash、事件账或后续轨迹；
- leader/group/membership/legitimacy/ritual/order 标签获得写权限。

## 3. 状态、事件与隐私分区

### 3.1 M7A 私有状态

每个 actor 只持有自己的：

- directed threat intents；
- signal interpretations；
- response option sets；
- observations；
- attributions；
- `owner → target → dimension` edges；
- append-only history 与已处理 world event IDs。

M7A 激活 M6 预留的三个具名维度，但不修改 v10 M6 reducer：

- `fear_and_expected_harm`
- `grievance_or_hostility`
- `concrete_obedience_and_resistance_history`

不存在 `relationship_score`、被评价者持有的 reputation state 或全局 fear/obedience 状态。

### 3.2 event-v9

私有事件：

- `resident_threat_intent_recorded`
- `resident_threat_interpretation_recorded`
- `resident_threat_options_generated`
- `resident_threat_observation_recorded`
- `resident_threat_attribution_recorded`
- `resident_threat_edge_updated`
- `resident_threat_lifecycle_changed`

公开事实：

- `resident_attack_contact_resolved`
- `resident_threat_response_settled`
- 复用 M3 `resident_body_exposure_recorded` / `resident_body_state_changed`
- 复用 `resource_transferred`

公开 contact 记录明确 observer IDs，但 observation/attribution 仍逐 owner 私有。错误归因只能改变该 owner 相信的边，不能追溯改写 contact、body 或 resource fact。

## 4. 威胁解释与候选回应

同一 signal 保留同一 `wording_token` 与 `physical_form`。能力是否可见只由物体确实被 issuer 携带且双方处于同一 physical context 决定；该差异进入 target-private interpretation，并固定 `persistent_fear_written: false`。

目标取得完整、确定性排序的七类回应：

- `negotiate`
- `comply`
- `deceive`
- `flee`
- `seek_help`
- `resist`
- `counterattack`

M4A 的普通 remain、body、resource、movement 与其他已知候选继续保留。回应与普通候选一起经过冻结的 feasibility、partial-order comparison、tie-break 和 World Step resolver；措辞或能力展示不直接决定选项。

`flee` 复用逐边 movement。第一步可只形成 pending move；只要先前逃离仍未完成，下一 World Step 生成 continuation candidate。movement conflict 可以先于攻击接触被采用，随后攻击必须记录 `EVADED`，不能补写伤害或资源变化。

## 5. 攻击、伤势、恢复与资源

### 5.1 contact

`attack_actor` 是普通、可拒绝、可冲突的主动作。接触 resolver 只返回：

- `HIT`
- `MISSED`
- `EVADED`
- `BLOCKED`

所有非 `HIT` 结果的 injury magnitude 为 0 且 `resource_transferred: false`。`HIT` 也仍固定 `resource_transferred: false`。

### 5.2 M3 body 接线

只有 `HIT` 先发布 world contact fact，再调用既有 M3 controlled injury port：

`contact event → resident_body_exposure_recorded → resident_body_state_changed`

M7A 不新增 injury、pain、death 或 recovery state。接触后的休息只是一个进入普通比较的 M7A-sourced candidate，实际结算仍为 M3 `rest_body`。injury 恢复只有在 actual rest 后又发生真实 `basic_care` 资源消耗时，才由 M3 transition 写入。

### 5.3 独立资源结算

两条资源路径均独立于 contact：

- `m7a_resource_seizure`：必须引用之前的 `HIT`，在后续 World Step 单独比较、尝试与结算；
- `m7a_coerced_compliance`：target 自己的 comply candidate 被采用后，先结算真实资源转移，再发布 response fact。

两者都复用账户 before/after 守恒。compliance fact 固定 `recognition_claimed: false`；攻击 contact 与被迫交付也不能创建 M6 recognition。

## 6. Fear、归因、衰减与 read draft

只有具体 world consequence 被 observer 实际取得后，才按以下私有链更新：

`world consequence → observation → attribution → directed edge`

signal interpretation 本身不能成为 fear edge 的 world source。每条 edge 保留 source event ID、attribution parent、before/applied/after 与 pack lineage。衰减按独立 attribution lifecycle pack 向零变化，产生可 replay 的私有 lifecycle event。

read draft：`mcsk-resident-action-evidence-v8-draft`

共享 social evidence draft：`mcsk-resident-social-evidence-v1-draft`

read 只接受 audience actor 和两个抽象 presentation profile：

- `abstract-minimal`：将具体接触结果压缩为非写实的 `adverse-social-contact`；
- `abstract-expanded`：显示抽象枚举、来源 ID 和逐人分量。

两者都固定：

- `public_reputation: null`
- `recognition: null`

presentation profile 不属于 authoritative config/state；读取不写 journal。专项反事实已验证只切换 profile 时，读取前后 state hash 和 event ledger 不变，继续推进后的事件与状态也相同。

## 7. D7 A 参数包

M7A 只允许五类独立 registry：

| pack kind | 责任 |
| --- | --- |
| `threat_m6_integration` | 上游 M6 pack refs 与跨层禁止写策略 |
| `threat_interpretation` | 同措辞、能力可见性与 private interpretation |
| `threat_response_options` | 七类回应、普通候选保留、无 forced choice |
| `attack_contact_settlement` | 接触 draw、injury exposure、失败零效果、独立 seizure 与恢复比较 |
| `fear_attribution_lifecycle` | 三维 delta、边界、衰减和无观察策略 |

Calibration：`mcsk-resident-threat-calibration-v1 / seed 2026080507`

Holdout proposal：`mcsk-resident-threat-holdout-v1 / seed 2026080597`

两者 fixture、seed、content hash 和数值均独立，状态只能是 `CALIBRATION_ONLY` / `PROPOSED_FOR_HOLDOUT`。本 Packet 不产生 `ACCEPTED_FOR_NAMED_PACKET`，也不存在 legacy/default/在线调参 fallback。缺包、hash 漂移、跨 mode 绑定、错误上游 M6 ref 或未注册值在 root event 前 fail closed。

## 8. M7B 共享接口与独立切片停止边界

M7A 只向未来 M7B 暴露只读、逐人、有来源的接口：

- `schema_version: mcsk-resident-social-evidence-v1-draft`
- audience/owner actor ID；
- target actor ID；
- dimension；
- estimate；
- world source event IDs；
- private attribution head；
- presentation-only abstract outcome。

未来 M7B 可以把这些 source-bound components 作为 proposal/coordination 解释输入，但不得：

- 修改 M7A intent/contact/body/resource/observation/attribution 历史；
- 把 obedience history 当成认可、成员资格或合法性；
- 从 reputation、leader 或 group label 反向写 fear；
- 复用 v11/event-v9 作为 M7B 写入版本。

M7B 的独立切片使用 `config-v12/state-v12/event-v10/read-draft-v9`，从 exact v10 分叉。M7A 自己仍在输出上述共享 read interface 后停止，不在 v11 内合并 M7B 语义。

## 9. 专项反事实与验证

专项测试：`tests.test_resident_threat_contract`

覆盖：

1. v11/state-v11/event-v9 与 calibration/holdout 隔离；
2. 同措辞、同 physical form 的 capability visible / not visible；
3. 七类回应与普通候选并存；
4. private history 对远端 actor 不可见；
5. 两步逃离，攻击两次 `EVADED`；
6. 失败攻击无 contact-parented body exposure、无 M7A resource transfer；
7. `HIT → M3 exposure → M3 body transition`；
8. 后续独立 seizure 与 food conservation；
9. actual rest + basic care 后的 M3 injury/pain recovery；
10. 无远端 observation 即无 evidence/reputation；
11. coerced compliance 资源结算与 recognition 分离；
12. observation→attribution→edge 私有 source lineage；
13. full event replay；
14. minimal/expanded display profile 的 state/event/trajectory invariance。

2026-08-05 专项结果：

```text
python -m unittest tests.test_resident_threat_contract -v

Ran 9 tests in 36.169s
OK
```

上游回归、repository verify 与生成索引结果以当前 REQ 的 Packet 7A progress ledger 为准。

## 10. 当前父级集成说明

2026-08-06 的父任务没有修改上述 standalone v11 合同，而是新增 opt-in：

`config-v13 → state-v13 → event-v11 / mcsk-resident-action-evidence-v10-draft`

父版以内容 hash 同时绑定 v11 M7A 与 v12 M7B 合同，并只通过 `mcsk-m7a-to-m7b-evidence-adapter-v1` 把公开、已结算且对当前 observer/party 可见的 `resident_attack_contact_resolved` 或 `resident_threat_response_settled` 投影为 M7B interpretation evidence。私有 intent、interpretation、observation、attribution、edge，旧 event-v9/v10 输入，以及仅靠标签推断的输入仍 fail closed。适配记录保留 source event commitment，`authorization_effect` 恒为 `none`。

当前联合 read/API/UI、回归与浏览器证据见 [父级集成合同](resident-agency-parent-integration.md) 与 [game-read-v2 集成记录](resident-game-read-v2-integration.md)。这只把 M7A 纳入本地八人 integrated reference；不提升 calibration/holdout 参数，不授权 group/leadership/religion/sacred/war、72 人、Railway、Godot 或 production。
