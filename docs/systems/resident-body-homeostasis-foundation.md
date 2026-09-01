# 居民身体稳态参考切片：M3A 状态、演化、操作与死亡合同

> 状态：`CURRENT / M3A REFERENCE VERIFIED / M4 NOT AUTHORIZED`
> 日期：2026-08-05
> 对应请求：[REQ-20260804-resident-agency-system](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260804-resident-agency-system.md)
> 前置合同：[居民行动状态/事件基础](./resident-action-state-event-foundation.md)
> 产品规则：[居民行动正式产品/系统合同](./resident-agency-system-diagnosis.md)

## 1. 本文能证明什么

本文记录 Packet 3A 的 Python 参考实现合同。它能证明：在 opt-in、预注册的 M3A fixture 中，具体居民的营养、饮水、热负荷、睡眠债、疲劳、疼痛、伤势和年龄会随时间、地点环境和已结算操作独立变化；变化可沿事件父链回放，并会降低具体移动/携带/劳动/行动能力或产生不可逆死亡。玩家死亡不再终止 config-v3 live 世界的后续步。

本文不能证明这些数值已成为产品定值，也不能证明 Godot production、任意人口/环境、疾病、公共卫生、专业医疗、作物、通用目标选择、关系或社会解释已经实现。两份参数包分别是 `CALIBRATION_ONLY` 与 `PROPOSED_FOR_HOLDOUT`，没有 `ACCEPTED_FOR_NAMED_PACKET`。

## 2. 版本与兼容边界

| 路径 | 状态 | 正 tick 行为 | 读取 |
| --- | --- | --- | --- |
| config-v1/v2 | legacy frozen | 原单主体生命周期 | legacy |
| config-v3/state-v3/event-v1 | accepted Python World Step reference | 原 `stress`/consume/lifecycle/movement/live | `mcsk-game-read-v1` |
| config-v4/state-v4/event-v2 | Packet 2 `FOUNDATION_ONLY` | 任何正 tick 在首写前拒绝 | evidence projection v1 |
| config-v5/state-v5/event-v3 | Packet 3A `M3A_REFERENCE_ONLY` | 预注册 scripted fixture 操作 + 统一 body settlement | evidence projection v2；无 game-read/API/UI |

v5 从 exact config-v3 显式创建新 run，不迁移 v4 或已有 archive。v4 继续是零行为基础，v1—v4 的 schema、bytes、hash 和回放语义不因 M3A 改义。v5 仍继承 World Step 的共同快照、全部 prepare/attempt、单 resolver、全部 settlement、全部 primary fact 屏障；身体转换和死亡只在这些事实之后统一结算。

## 3. D7 参数合同

一份可执行 v5 config 必须同时包含：

- 两份完整 pack：一份 `CALIBRATION_ONLY`、一份 `PROPOSED_FOR_HOLDOUT`；
- pack identity/version/owner/source/status/content hash；
- mode、fixture set、互不重叠的 seed、观察窗、容差和 stop rule；
- 每名 actor 的初始通道、基础能力和身体资源；
- 每个 location 的热暴露与 rest/warm/cool 支撑条件；
- 所有被动量、操作量、死亡阈值和逐通道 penalty；
- 一份只可选择与其 mode/status/preregistration 完全一致 pack 的 execution binding。

缺 pack、额外/缺失字段、hash 漂移、status/mode 不匹配、跨 calibration/holdout seed、fixture/窗口/容差/stop rule 漂移均在 root event 前失败。代码没有 legacy、零值、区间中点、随机值或其他 fallback。

当前 fixture 的数值只是两组预注册参考值。主要单位如下：

| 类别 | 显式参考值 | 证据限制 |
| --- | --- | --- |
| 通道范围 | 一般通道 `0..100`；热负荷 `-100..100` | fixture-only |
| 每 tick 被动量 | nutrition `-2`、hydration `-3`、awake sleep debt `+2`、awake fatigue `+1`、age `+1` | calibration/proposed only |
| 操作量 | food `+20`、water `+25`、warm/cool 最多向 0 移动 `15`、rest sleep/fatigue/pain `-15/-12/-4` | 需实际 settlement |
| 伤势 | exposure magnitude 直接增加 injury；pain 按 `1×magnitude` 增加 | 只开放测试受控 injury port |
| 基础照料 | 前一 tick 有 actual rest 且本 tick 实耗 basic-care supply 时 injury/pain `-10/-8` | 无休息或无物资不恢复 |
| 死亡 | nutrition/hydration `<=0`、`abs(thermal)>=100`、injury `>=100`、age 达显式阈值 | 不是产品定值 |

## 4. 身体状态与能力

每名居民的 state-v5 body record 独立保存：

- `nutrition_u64`
- `hydration_u64`
- `thermal_load_i64`
- `sleep_debt_u64`
- `fatigue_u64`
- `pain_u64`
- `injury_u64`
- `age_ticks`
- actual rest/basic-care support heads
- base capabilities、逐通道 penalty 和 effective capabilities
- pending controlled exposures、last transition、death event

`alive` 仍是 actor 的唯一权威生死位；body record 只保存死亡事件引用，不复制第二个可变 alive。旧 actor `stress`/`last_consumed_tick` 留在继承的根形状中以保持 legacy schema，但 v5 不生成 `own_stress` 观察、不运行 legacy body effect，也不把它用于 M3A 转换、能力或死亡。

能力是四个独立量：`movement_work_u64`、`carry_capacity_u64`、`labor_u64`、`action_u64`。每条 penalty rule 只由自己的通道阈值触发，并在输出中保留该通道的贡献；effective 值等于显式 base 减各通道贡献后下限截到 0。当前 M3A 已把 movement work 和 carry capacity 接到真实 feasibility/binding；labor/action 值已计算并限制已授权身体操作，但没有新增采矿、作物或通用 labor selector。

## 5. 时间、操作与身体结算顺序

一个 v5 World Step 的顺序是：

1. `time_advanced`；
2. 所有活 actor 基于同一 public commitment 准备；
3. 所有 attempt 进入单一 resolver；
4. 所有 settlement 完成；
5. 所有 primary facts 发布；
6. 对 step 开始时存在且仍活着的每个 body，按 actor ID 逐一发布独立 lifecycle condition/attempt/settlement；
7. `resident_body_state_changed` 同时直接引用 lifecycle settlement、time、前一 transition、实际 action facts 和 pending exposure facts；
8. 用变更后的各独立通道判断死亡；需要时先取消 pending movement，再发布不可逆 `actor_died`。

步骤 6 的发布顺序不会改变计算输入：每名 body 只消费本人的当前身体记录、本 step 已完成事实、具名 location 参数和本人 pending exposure。不存在先结算 actor 抢占后结算 actor 身体输入的路径。

基础操作合同：

| 操作 | 必须先结算的事实 | 身体效果 |
| --- | --- | --- |
| eat/drink | 本人账户到 `sink:consumed` 的 food/water transfer | 独立恢复 nutrition/hydration |
| rest | `resident_body_support_applied`，地点允许 actual rest | 不加 awake debt/fatigue，并按 pack 恢复 sleep/fatigue/pain |
| warm/cool | 实耗 `thermal_support`，地点允许对应支持 | 只把当前 step 的冷热负荷向 0 移动，不越过 0 |
| basic care | 实耗 `basic_care` | 只有前一 tick actual rest 才恢复 injury/pain |
| move | 原 World Step movement fact | 增加 fatigue；effective movement work 决定进度 |
| controlled injury | `resident_body_exposure_recorded` 直接引用既有 world cause | 下一 body transition 消费一次并增加 injury/pain |

v5 的 scripted driver 只是 fixture 输入，不是 Need/Goal/selector。每个未脚本化主体只得到 `remain`；不会调用旧 food/stress selector 或生成 M4 目标。

## 6. 父因、replay 与死亡

`resident_body_state_changed` 的 payload 保存 before/after/delta/changed channels、每个 source event 的逐通道 contribution、support 和 before/after capability vector。Reducer 会用当前 state、选定 pack、同 step time/location、直接父 action facts 和 pending exposure 完整重算 payload；仅算术自洽但来源不符的伪造事件不能 replay。

死亡 fact 保存：time、place、direct cause、body transition event、同场 observer IDs、原 inventory account 和原地资产保留记录。死亡不删除账户、资源、地点、其他居民或账本；死者停止后续 attempt/消费，其他居民和时钟继续。年龄边界 fixture 与 fatal injury fixture 都沿同一 body transition → lifecycle → death 链执行。

config-v3 live seam 同时把“玩家可否提交身体动作”和“世界可否继续”分开：alive-but-next-step-ineligible 或已死亡玩家只允许 observer `wait`；不为该玩家伪造 attempt，其他居民仍进入同一 resolver。session 只因显式 world-step 上限或 fault 结束，不因玩家死亡自动结束。

## 7. 隐私投影

event-v3 延续 D6/D8 自然主义 evidence type。projection-v2 的行为是：

- public：只返回 world event metadata/hash/source，所有 raw payload 为空，`body_state=null`；
- self：只增加本人 private events、本人 `resident_body_state_changed`/injury exposure raw payload 和本人 exact body record；
- audit：返回全部事件 payload 和全部 body records；
- 任何 view/authorization/inference 切换都不改变 ledger、state hash 或下一步轨迹。

World Step 给 scripted fixture 的 public projection只含 resident-body commitment hash，不含所有居民的精确身体值。

## 8. Fixtures、验证与停止边界

当前具名 fixture：

- `mcsk-resident-body-calibration-v1` / seed `2026080401`
- `mcsk-resident-body-holdout-v1` / seed `2026080491`
- 各自的 age-boundary 变体；fixture ID 不与普通组复用

专项 tests 覆盖 food、water、cold/warm、heat/cool、rest/sleep/fatigue、injury/pain、rest+care recovery、无 rest 不恢复、逐通道 penalty 对实际 movement work、fatal injury、age death、death continuation、父链、资源消耗、event replay、verified snapshot、public/self/audit 和 config-v3 alive-but-ineligible live seam。

最终验收收据（2026-08-05）：

- 两个预注册 partition 均实际推进，逐 transition 绑定自身 execution mode 与 pack ref；八个 body channel 分别只触发自身 capability penalty rule；M3A 专项 17/17 PASS；
- `verify quick`：ecosystem 348/348、observer 22/22、fixed-scene 6/6；
- `verify full`：22/22 suites PASS，包含 narrative MVP、M runtime 与历史 MCSK/Pilot 守卫；
- 正式 E01—E15 重建及只读 status：15/15 PASS，code hash `5a538b9d32aa25d7edf592a4b35e673abb92548702d692113019a61c6671f3a4`，index hash `143fca4818777a57680c071168fbfc163d76c680690677d4b84cb9e3983e7a64`；
- code-indexer full scan：33 indexed / 45 skipped / 0 warnings；`git diff --check` exit 0。

停止边界：M3A 只到上述 Python reference/evaluation 能力。疾病、传染、公共卫生、专业医疗、作物、完整生态、Need/Goal/selector、关系、社会解释、read-v2 UI/API、Godot production 和 Railway 均未进入本包；下一步不得自动进入 M3B 或 M4。
