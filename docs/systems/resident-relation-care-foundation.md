# Resident Relation Evidence and Costed Care Foundation

Status: `REFERENCE_VERIFIED / M6_REFERENCE_ONLY / READ_CONTRACT_DRAFT_ONLY`

Request: `REQ-20260804-resident-agency-system / Packet 6`

## 2026-08-07 acceptance-remediation addendum

当前 care 结算事实升级为 `mcsk-resident-care-fact-v2`：`basic_care` 从具名 provider source account 原子转入 `sink:consumed`，并同时承诺 source/destination 的 before/after。`COMPLETED` 与 `FAILED_RESCUE` 都消耗同一份已结算照料物资并进入该具名 sink；失败只禁止 target body 获益，不允许资源凭空消失。reducer 对 v2 同时推进两个账户 fact head，全账户逐资源总量不变；历史 v1 事件仍按原单边语义 replay，不能静默重写。

`request_care` 继续复用普通 `emit_signal` attempt/resolver/settle 链：成功到达生成普通 signal fact，错误物理绑定 fail closed，跨 space 边界结算为拒绝且不生成 signal。它没有第二套社会动作引擎，也不读取 target 私有库存或把“求助”标签提升为照料成功。

## 1. 结论与证据等级

Packet 6 建立了一条独立、opt-in 的参考切片：

`config-v10 → state-v10 → event-v8`

它证明具体的、本人持有的 actor→actor 证据可以生成有向关系分量，并让照料、定向求助、具体资源合作和非暴力回避与普通自利候选进入同一套 M4A 部分序比较。`provide_basic_care` 携带一主行动、一个 World Step、`basic_care` 物资、劳动/行动门槛、疲劳、救援风险和放弃其他行动的机会成本；其余三条适配复用既有 signal、resource transfer 与相邻节点 movement 结算，不另建第二套社会动作引擎。

这不是 Godot 生产实现，不是公共 API，不是产品参数验收，也不是关系、家庭、群体、领导、攻击、暴力或宗教系统。`mcsk-resident-action-evidence-v7-draft` 只是 read-contract draft；`resident_action_read.py` 仍未实现 v10 读取。

## 2. 冻结边界

### 2.1 M6 可写的有向维度

- `closeness`
- `trust_by_domain`
  - `care_willingness`
  - `care_effectiveness`
  - `resource_followthrough`
  - `route_information`
  - `resource_honesty`
- `dependency_by_resource_or_capability`
- `recognition_by_context`
- `reciprocity_history`

每个分量由 `(owner_actor_id, target_actor_id, dimension, domain)` 唯一定位。没有 `relationship_score`，不同领域不能互相覆盖，反向边也不会自动生成。

以下维度保留给 M7，v10 参数验证和 reducer 都禁止写入：

- `fear_and_expected_harm`
- `grievance_or_hostility`
- `concrete_obedience_and_resistance_history`

因此 M6 的回避只能引用匹配领域的低信任/失败证据、已知路径、普通风险与机会成本，不能偷渡恐惧、威胁、服从或攻击模型。

### 2.2 事实、观察、归因与声誉

权威顺序固定为：

1. 世界结算事实；
2. 本地观察或有来源记录；
3. owner 私有归因；
4. owner→target 有向分量；
5. 普通目标/候选比较；
6. 行动尝试与世界结算；
7. 下一轮私有归因；
8. 只读、audience-scoped 声誉投影。

身体与资源只读取结算事实；关系只读取 owner 经历或相信的版本。误归因可以改变相信的边，但不能改写原世界事实。无人观察的照料事实不生成任何声誉投影。

## 3. D7 A 参数包

M6 只通过四个独立版本包运行：

| 参数包 | 责任 |
| --- | --- |
| `relation_m5_integration` | 冻结 M4A/M5/身体结算权威，禁止 legacy relation migration、保留维度写入和 reputation state |
| `relation_evidence_update` | 可写维度、领域、来源阶段、每维 outcome delta、边界和单事件上限 |
| `relation_lifecycle_hysteresis` | 向零衰减、锚定阈值、弱证据阻尼、强独立修复、容量和禁止在线调参 |
| `care_action_cost` | 一主行动、时间、物资、行动/劳动门槛、疲劳、救援风险与 allowed operations |

Calibration：`mcsk-resident-relation-calibration-v1 / seed 2026080505`

Holdout proposal：`mcsk-resident-relation-holdout-v1 / seed 2026080595`

两者均为 20 World Steps、容差 0，且参数状态分别是 `CALIBRATION_ONLY` 与 `PROPOSED_FOR_HOLDOUT`。运行时不得根据 story recognizer、验收结果或展示效果在线调参。

## 4. 事件与状态合同

### 4.1 私有事件链

- `resident_relation_source_recorded`
- `resident_relation_attribution_recorded`
- `resident_relation_edge_updated`
- `resident_relation_lifecycle_changed`

所有事件均为 owner 私有；跨 owner 私有父事件会失败关闭。source 保存 `root_source_id` 和显式 evidence event IDs；attribution 保存相信对象、维度、领域与注册 delta；edge reducer 重算边界、迟滞和独立 root 集合，拒绝调用方伪造 after value。

状态从空边开始。每个 actor 只持有自己的 sources、attributions、directed edges 和 append-only history。旧 config-v1…v9 不自动迁移、不 downcast，也不会获得 `resident_relation` root。

### 4.2 照料候选与结算

`provide_basic_care` 只有在以下证据成立时才成为候选：

- provider 对具体 target 的 `trust_by_domain:care_willingness` 为正；
- target 是同地、存活且受伤的具体 actor；
- 关系分量的当前 head event 进入候选 lineage。

开始条件还包括：target 上一 World Step 有实际休息、provider 有注册的行动/劳动能力与 `basic_care`。不满足条件时候选仍可保留为 `known_blocked`，不会消耗物资或冒充已照料。

一旦 startable care 被普通部分序选中，`resident_care_settled` 原子记录：

- provider/target/location；
- 一主行动和实际持续时间；
- `basic_care` before/after；
- provider 疲劳；
- target injury/pain before/after；
- 注册救援 risk draw；
- `COMPLETED` 或 `FAILED_RESCUE`；
- relation event 与 care pack lineage。

失败救援仍消耗物资和主行动，并按参数给 provider 带来 injury/pain；target 不获得虚假恢复。成功与失败随后分别进入 target 对 provider 的 `care_willingness` / `care_effectiveness` 私有归因；provider 的 `reciprocity_history` 只记录这次具体付出。

`care`、`family`、`sacred` 等标签没有写权限，不能跳过物理门槛、结算或风险。

### 4.3 求助、合作与非暴力回避

- `request-care:{requester}:{target}` 只由 requester 自己的 injury、同场具名 target 和 requester→target 的正 `care_willingness` head 生成；它复用 `emit_signal`，占一个主行动，信号可失败或被忽略，不能直接移动或治疗 target。
- `cooperate-care-supply:{provider}:{target}` 只由 provider→target 的正 `resource_followthrough`、target 的具体 injury、同场可达性和 provider 实际持有的 `basic_care` 生成；它复用普通 `transfer_resource`，真实扣减 provider 账户并占一个主行动，不直接恢复 target 身体。
- `avoid:{actor}:{target}:to:{neighbor}` 只由 actor 自己的负 `care_willingness` failure head、含 target/location 的来源链和已知相邻路径生成；它复用逐节点 `move`，承担移动时间、身体 work、容量与机会成本。该适配不读取或写入 fear、hostility、threat、obedience 或 attack。

三类候选均保留 edge head 作为 `candidates_generated` 父事件和 comparison evidence；不满足条件时是具名 `known_blocked` 或根本不生成。实际 fixture 中，求助、合作与回避均进入 ordinary feasibility/comparison，回避反事实由同一 selector 实际选中。

## 5. 衰减、迟滞与修复

分量按独立 lifecycle pack 的固定间隔向零衰减。锚定分量遇到反向证据时：

- 弱证据只施加注册的阻尼量；
- 介于弱阈值和强阈值之间的证据保持不动；
- 强证据还必须满足独立 root 数量；
- 达到强度与独立性要求后才允许修复。

共同转述不能冒充独立确认。衰减和迟滞都生成私有事件并可由 snapshot/replay 重建。

## 6. Read-contract draft

Draft schema：`mcsk-resident-action-evidence-v7-draft`

按 audience 返回：

- `directed_edges[]`
  - `owner_actor_id`
  - `target_actor_id`
  - `components[]`
    - `component_key`
    - `dimension`
    - `domain`
    - `estimate_i64`
    - `source_event_ids`
    - `attribution_event_ids`
- `reputation_projections[]`
  - `target_actor_id`
  - `domain`
  - observed success/failure counts
  - `source_event_ids`
  - `observation_event_ids`
- `recognizer_enabled`
- `recognizer_write_authority: false`

声誉投影只统计该 audience 的 `observation_recorded` 明确包含的世界事实；不是全局 actor 属性，不写 state，不反哺参数，不授权目标选择。recognizer-on/off 只能改变只读说明字段，不能改变事件、边、行动或世界状态。

## 7. 六类预注册反事实

| ID | 反事实 | 必须证明 |
| --- | --- | --- |
| R01 | 受伤 target 的具体来源链 vs 无 directed relation source | 只有有 target-specific lineage 的 provider 生成照料候选；无人观察无声誉另由全局隐私不变量验证 |
| R02 | 照料意愿成功 vs 路线信息失败 | 同一有向边可同时具有相反领域信任 |
| R03 | 选择照料 vs 保留普通自利行动 | 照料进入同一普通比较；时间、物资、疲劳、风险与未选行动可见 |
| R04 | risk draw 低于阈值 vs 不低于阈值 | 失败救援耗费物资并伤及 provider，不虚构 target 恢复 |
| R05 | 误归因对象 vs 纠正后的对象 | 只修改相信的边，世界事实不被追溯改写 |
| R06 | 弱/非独立反证 vs 强独立修复 | 衰减向零，迟滞只向注册的强独立证据让步 |

## 8. 验证结果与停止点

2026-08-05 执行：

```text
python -B -m unittest \
  tests.test_resident_body_channels \
  tests.test_resident_body_lifecycle \
  tests.test_resident_agency_selection \
  tests.test_resident_adult_integration \
  tests.test_resident_learning_contract \
  tests.test_resident_learning_integration \
  tests.test_resident_learning_lifecycle \
  tests.test_analysis \
  tests.test_resident_action_read \
  tests.test_resident_relation_contract

Ran 53 tests in 140.586s — OK
```

覆盖：v10 opt-in、calibration/holdout 包隔离、保留维度 fail-closed、有向/领域隔离、隐私与 source lineage、照料/求助/资源合作/非暴力回避的普通候选接入、机会成本、成功照料计算、失败救援、误归因纠正、衰减/迟滞/修复、无人观察无声誉、recognizer on/off 零写入、same-seed canonical bytes、event replay、verified snapshot continuation，以及 M3–M5/read/analysis 回归。

仓库级收口：`verify quick` 为 ecosystem 426/426、observer 22/22、fixed-scene 6/6，三组 PASS；正式 E01—E15 rebuild 与随后只读 status 都是 15/15 `Overall: PASS`。`verify full` 为 21/22，唯一失败是历史 `pilot05-readiness-unittest` 的 canonical readiness case 因当前 active REQ 与既有 tracked dirty paths 触发 `WORKTREE-SCOPE`；单独复验该套件为 24/25，其余 full suites 通过。按治理未清理、隐藏或绕过该 gate。

代码索引使用 repository-local generator 按 ecosystem、fixed-scene、scripts 三根全量再生：43 indexed / 63 skipped / 0 warnings；第二次全量生成的 49 个生成文件 hash drift 为 0。禁区扫描只命中 reserved registry、负向 validator/tests、模块说明与文档边界；`git diff --check` PASS。

M6 在“具体关系证据能解释选择且不成为宏观魔法”的参考停止点结束。M7A/M7B 尚未授权；攻击、领导、group state、宏观声誉写入和生产 UI/API 均不得从本结果推断。
