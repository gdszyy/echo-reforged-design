# 居民最小生态与资源参考切片：M3B 环境、供给、搬运与风险合同

> 状态：`CURRENT / M3B REFERENCE VERIFIED / STOP REACHED / M4 NOT AUTHORIZED`
> 日期：2026-08-05
> 对应请求：[REQ-20260804-resident-agency-system](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260804-resident-agency-system.md)
> 前置合同：[M2 状态/事件基础](./resident-action-state-event-foundation.md)、[M3A 身体稳态参考切片](./resident-body-homeostasis-foundation.md)
> 产品规则：[居民行动正式产品/系统合同](./resident-agency-system-diagnosis.md)

## 1. 证明范围

本切片证明：在独立 opt-in 的 Python reference/evaluation 路径中，严寒、地点暴露、保温、占用容量、有限食物/水/燃料来源、工具与劳动门槛、逐节点搬运、显式风险、资源转化和损失能通过同一个可重放 World Step 账本影响 M3A 身体。环境来源减少、actor 或地点账户增加、消费/转化/损失 sink 增加均由具名事件同时记录 before/after；路线中的货物仍是同一 actor 账户，只被互斥归类为 `in_transit`。

本切片不证明参数已成为产品定值，也不证明 Godot production、公开 API/UI、完整天气或季节、降雨补水、资源再生、作物生命周期、疾病、人格、Need/Goal/selector、学习、关系、领导或社会秩序已经实现。两套参数登记表都只有 `CALIBRATION_ONLY` 与 `PROPOSED_FOR_HOLDOUT`，没有 `ACCEPTED_FOR_NAMED_PACKET`。

## 2. 版本与冻结边界

| 路径 | 状态 | 正 tick 行为 | 读取 |
| --- | --- | --- | --- |
| config-v1/v2 | legacy frozen | 原单主体生命周期/文明层 | legacy |
| config-v3/state-v3/event-v1 | accepted Python World Step reference | legacy food/ore/marker、movement、live | `mcsk-game-read-v1` |
| config-v4/state-v4/event-v2 | M2 `FOUNDATION_ONLY` | 首次正 tick 前零写入拒绝 | evidence projection v1 |
| config-v5/state-v5/event-v3 | M3A `M3A_REFERENCE_ONLY` | 预注册身体脚本与统一 body settlement | evidence projection v2 |
| config-v6/state-v6/event-v4 | M3B `M3B_REFERENCE_ONLY` | 预注册最小生态脚本、地点暴露与 body settlement | evidence projection v3；无 API/UI |

v6 只能从 exact config-v3 创建新 run，并同时嵌入未改义的 M3A body contract 与独立 M3B ecology contract。它不迁移或 downcast v4/v5 archive。v1—v5 的 schema、event allowlist、hash、fixture 和推进语义保持原样。

## 3. D7 参数登记

body-integration 和 ecology 各自登记一份 calibration pack 与一份 holdout proposal。每个 pack 都固定 identity、version、packet、owner、status、source、content hash、fixture、互不重叠的 seed、观察窗、容差和 stop rule。execution 只能绑定同 mode、同 partition、同 preregistration 的唯一 pack。

ecology pack 的 exact 必填值包括：

- 每个 location 的 `ambient_thermal_delta_i64`、暴露、保温、占用容量、rest/warm/cool 支撑和 route 分类；
- 每个有限 source 的账户、地点、资源、初值、单次采集量、工具和最低 labor；
- 每个 recipe 的地点、输入、输出、比率、目的账户类别、工具和最低 labor；
- gather/loaded-move 的疲劳、确定性风险 modulus/threshold、injury/pain magnitude；
- 每条显式 loss 的 source account、resource、interval 和 amount。

缺包、额外或缺失字段、跨 partition seed、status/mode 不一致、hash 漂移、未知 source/recipe/tool/location，都会在 root 或 action settlement 前失败。运行时不存在 legacy 97 tick、零值、中点或随机默认 fallback。

## 4. 温度、住所与燃料

v6 body pack 的所有 `environment_by_location[*].thermal_delta_i64` 必须为零，避免第二份环境真值。唯一地点热贡献是：

```text
sign(ambient) × floor(abs(ambient) × exposure × (scale - insulation) / scale²)
```

引擎在所有 primary action facts 发布后，为每个仍存活 actor 生成至多一个 `resident_ecology_exposure_recorded`；该 fact 直接引用同 step 的 `time_advanced` 和相关 gather/transform/movement facts。随后 M3A body transition 把它作为直接父原因消费。地点名、建筑名、职业或 UI 标签没有写权。

占用容量是冻结 public snapshot 上的显式 resolver claim。目标地点已满时移动被拒绝；同一步离开不会偷偷为同时进入者释放容量。进入有保温的地点只减慢热负荷恶化，不清零身体通道。

燃料必须依次经历：有限 source → actor 账户 → 逐相邻路线节点 → 已登记 `resource_transformed` recipe。该原子 fact 把 fuel 输入写入 `sink:transformed`，同时把明确数量的 `thermal_support` 写入 actor 账户；随后实际 `body_warming` 再把热支持移入 `sink:consumed` 并只把当前热负荷向零移动。

## 5. 水、食物、采集与搬运

M3B fixture 把 legacy `field_food` 和 `outpost_environment_food` 置零，也把两个 legacy store food 置零。首批可用来源是：

| source | 地点 | 初始量 | 单次采集 | 工具/劳动 |
| --- | --- | ---: | ---: | --- |
| `wild-food` | field | 24 food | 2 | harvest knife / labor 20 |
| `river-water` | river | 32 water | 2 | 无工具 / labor 10 |
| `woodlot-fuel` | outpost | 20 fuel | 2 | wood axe / labor 20 |

这些数值只是当前 calibration/holdout reference 候选。来源不会再生。gather 必须由 actor 与 source 同场、工具物理可达、effective labor/action 足够、携带容量可用，并占用一个主行动；成功时 source 与 actor before/after 在同一 `resource_transferred` 中守恒。drink/eat/warm 继续使用 M3A 已冻结的 own-account → `sink:consumed` 接口。

路线由显式 `route:*` 节点组成。单步只进入一个相邻节点，货物跟随 actor 的同一账户；`resource_ledger_snapshot` 将 route 节点上的 actor account 只归入 `in_transit`，不同时计入 inventory，也不创建 cargo 副本。

## 6. 风险、恢复、损失与账本

gather 和达到显式负重门槛的 move/progress 才能计算风险；roll 只由登记 seed、tick、actor 和 activity kind 决定。失败或未结算行动不会生成活动风险。风险 contribution 通过 ecology exposure 增加 fatigue/injury/pain，不直接改 body state。恢复仍只经 M3A actual rest 与实际 basic-care 消耗；没有自动恢复、职业加成或隐藏医疗。

显式 source loss 先生成 environment condition/attempt/settlement，再把 source 余额转入 `sink:loss`。fixture 当前登记 wild-food 5 tick/1、river-water 7 tick/1、woodlot-fuel 11 tick/1；不足一个声明量时不做部分扣减。v6 不运行 legacy actor food/ore 的 97 tick loss，marker 仍不参与损失。

账本审计把每个余额恰好归入 environment、inventory、in-transit、location、consumed、transformed 或 loss。普通 transfer/consume/loss 对逐资源全账户总量守恒；recipe 另用同一原子 fact 的 input、transformed sink 与 output 算术复核。任何来源账户增量、sink recovery、边界注入或无 recipe 输出都会失败。

## 7. World Step 与因果顺序

一个 v6 step 的顺序是：

1. 一个 `time_advanced`；
2. 到期的显式 ecology loss；
3. 全员基于同一冻结 public snapshot prepare/attempt；
4. 单一 resolver；
5. 全部 settlement；
6. 全部 primary action facts；
7. 逐 actor 发布地点/活动 ecology exposure；
8. 逐 actor 发布可重算 M3A body transition；
9. 用变更后的身体通道判定死亡，必要时先取消 pending movement。

World Step tick 不是现实秒。所有热、采集、风险、损失和观察窗都使用 ecology pack 的显式整数 tick；`cycle_ticks` 与 legacy consume/loss interval 不提供 M3B 参数。

## 8. Fixtures、验证与收据

具名 partitions：

- `mcsk-resident-ecology-calibration-v1` / seed `2026080501`
- `mcsk-resident-ecology-holdout-v1` / seed `2026080591`

专项覆盖：参数分区、严寒/保温、building-label 消融、容量满、燃料采集/路线/转化/取暖、水采集/饮用、资源不可达、工具/labor/carry、采集与负重风险、rest+care recovery、显式损失、无来源增量、in-transit 单次分类、snapshot/replay、projection-v3、food/ore/marker 兼容，以及 disease/weather/season/crop 权威字段零写入。

2026-08-05 收据：

- M3B 新专项：15/15 PASS；聚焦 M2/M3A/World Step/core 回归：69/69 PASS；
- ecosystem 全量：363/363 PASS；`verify quick`：363/363 + 22/22 + 6/6，3/3 suites PASS；
- `verify full`：21/22 suites PASS；唯一失败是历史 Pilot-05 dirty-worktree scope gate，它拒绝同一 active REQ 中尚未提交的 tracked `results/**` 等 Owner baseline，不是 M3B 机制、守恒、replay 或旧语义失败；未清理、隐藏或提交这些改动；
- E01—E15 经正式 runner 重建并由只读 `status` 验证为 15/15 PASS；E09 仍完成 10,000 ticks / 100,635 events；
- source scan 与运行时三层对象均无 disease/weather/season/crop 权威字段；`git diff --check` 和 code-indexer 收据见当前 REQ 最终记录。

## 9. 停止边界

M3B 在最小生态可以持续推进、四层反事实、逐资源账本、snapshot/replay、旧回归、正式实验归档、文档和索引完成后停止。当前实现仍是 Python reference/evaluation，参数仍是 calibration/holdout 候选。

停止后不得创建 Need/Goal/selector，不开始 M4 agency，不新增人格、学习、关系、领导、疾病、完整天气/季节或作物状态，不接 service/server/game-read/UI，不把结果提升为 product acceptance 或 production evidence。下一步必须由 Owner 另行授权现有 roadmap 中的后续 packet。
