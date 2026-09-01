# Resident game-read-v2：八人父级联合矿镇参考集成

状态：`M8-v2 ACCEPTANCE REMEDIATION COMPLETE / SEED BINDING VERIFIED / EIGHT-RESIDENT 100-STEP PASS / UI DIAGNOSTICS AUTOMATED VERIFIED / VISUAL PROVISIONAL / PRODUCT PARAMETERS NOT ACCEPTED`

日期：2026-08-11

权威进度与决策记录：[`REQ-20260804-resident-agency-system`](../../prototype/mcsk_ecosystem/work_items/active/REQ-20260804-resident-agency-system.md)

父级合同：[`resident-agency-parent-integration.md`](resident-agency-parent-integration.md)

本页记录当前 `config-v13/state-v13/event-v11` 与 M8-v2 的本地 Python reference/evaluation 集成，并保留原 config-v10/M8-v1 为显式历史回归层。当前具名 factory 能从八步、八居民、source-bound 的联合 fixture 继续推进普通 World Step，解释行动或等待，并按 public/self/audit 权限下钻 M2—M7 证据。它不是 72 人扩展、Railway 发布、Godot production 或产品接受参数证明。

2026-08-07 修复使 parent M8-v2 execution seed 必须与权威 `engine.config.seed` exact 相等，并与所选 calibration/holdout registry entry 同时一致；任何内部自洽但不等于实际 config seed 的 pack，在 session 创建或 snapshot projection 之前 fail closed。legacy config-v10/M8-v1 的历史 seed 行为显式保持不变。

同日 Phase 6 以 audit-only `mcsk-owner-acceptance-offline-trace-v3` 生成隔离诊断预览，没有改变 live public/self/audit DTO schema、projection version 或 write path。该预览继续保留为 2026-08-07 Step 35 首错历史：SHA-256 `1e55318cc3d045593b6198d84f60cb1f31c292b531ce7540d38b9921027974a0`，七类诊断计数为 repeated 153、held-resource 9、missing-affordance 6、urgent-goal-paused 0、consecutive-settle-failure 0、ledger-imbalance 0、death-chain 8。它不再冒充当前 calibration 的终态。

2026-08-11 当前 `CALIBRATION_ONLY` parent 已由独立 audit-v5 推进至 Step 100，8/8 存活并通过 26/26 Owner 门槛；M8 同次核对 public/self/audit privacy、actual config seed、source/grant/pack binding、certificate/recognizer 零写全部 exact，holdout 未读取。`static/app.js` 的四个 M8-v2 refs 与当前 Step 8 初始 source 已同步，validator 未放宽；文件 SHA-256 为 `3a10ec507ac6a7f57bd3f5160965e73096a60c4ade15ed258745ebf917c24062`。fixed_scene_v2 全套 20/20 与三个 Node syntax check 均 PASS，受保护 Owner HTML SHA-256 仍为 `d6d6995003c00c433d5fc28c239695c1ccf56df67e16268e3caaedf7d0dcfdf7`。in-app browser 安全策略拒绝本地 `file://` 页面，因此没有以旧收据冒充本轮视觉证据，桌面/移动视觉状态保持 `PROVISIONAL`。

## 1. 当前交付链

```text
config-v13 / state-v13 / event-v11
  → resident_parent.py（v11 M7A + v12 M7B source commitments 与唯一 adapter）
  → resident_parent_fixture.py（八人 parent world）
  → resident_joint_fixture.py（M8-v2 四包与 source-bound joint fixture）
  → game_read_v2.py（v10/v13 双 lineage 的纯 snapshot/evidence 投影）
  → resident_game_session.py（单 writer、幂等 step、last-good/fault）
  → server.py（具名 /api/resident-live/v2 路由）
  → fixed_scene_v2（地图、resident inspector、timeline、evidence drilldown）
```

唯一改变父级联合世界的接口是具名 v2 `steps` 路由。它只推进一个普通 World Step，不接受 actor intent、K3 路径、故事目标或脚本选择。地图坐标、动画、选人、暂停、recognizer 隐藏/改名和 evidence drawer 都是 view-only。

## 2. 保留的历史 M8-v1

2026-08-06 早先完成的 Packet 8 config-v10/M8-v1 仍原样保留：

- integration/pack/execution 分别为 `mcsk-resident-game-read-v2-integration-v1`、`...parameter-pack-v1`、`...execution-v1`；
- legacy fixture/session/serializer 仍只消费 config-v10/state-v10/event-v8 与 M2—M6；
- 旧收据 [`RESIDENT_GAME_READ_V2_20260806.json`](../../prototype/mcsk_game_ui/fixed_scene_v2/browser_receipts/RESIDENT_GAME_READ_V2_20260806.json) 继续表示当时的 `PASS_LOCAL_REFERENCE_ONLY`；
- direct class construction 的兼容默认与 legacy tests 继续走 v10，当前三个具名 public/self/audit factory 才默认走 v13/M8-v2；
- `game_read.py`、`mcsk-game-read-v1`、`/api/game/*`、`/api/live/*` 与 fixed_scene-v1 不变。

历史收据不得被重写成当时已有 M7A/M7B。当前父级证据由新的 v2 receipt 单独承载。

## 3. read-v2、证据与 recognizer 合同

请求仍是 exact `mcsk-game-read-view-request-v2`，必须同时绑定 view、actor scope、authorization、source 与四个 approved M8 pack refs。snapshot、evidence page/detail 都有 exact schema；page 使用 raw event sequence cursor，客户端在 DOM commit 前校验 binding、source/head/state、cursor、record variant 与 canonical UTF-8 SHA-256。

三种视角分别构造，不先创建 audit payload 再遮罩：

| 视角 | actor scope | 责任 |
| --- | --- | --- |
| `public` | `null` | 公开 settled fact、safe M7 contact/response/proposal/certificate 摘要、公开 claim 边界和 `UNKNOWN/REDACTED`；不构造 actor-private account/body/Need/Goal/rule/relation |
| `self` | `p003` | public 之外只构造 p003 本人的 body、Need、Goal、candidate/why-not、knowledge/belief/relation、M7A private projection 与 M7B certificate projection |
| `audit` | `*` | 八人 full causal audit；保留 scope/owner/type/phase/source/tick/raw payload、payload hash 与合法 M7A→M7B adapter lineage |

事实继续分为 `WORLD/SETTLED FACT`、`ACTOR-PRIVATE STATE`、`OBSERVATION/CLAIM/BELIEF`、`READ-ONLY INFERENCE`、`UNKNOWN/REDACTED`。公开 claim 固定为 `PUBLIC_CLAIM_NOT_SETTLED_TRUTH`；symbolic belief 没有 world-write authority。

当前 parent fixture 中：

- relation、`threat-contact-evidence`、`coordination-evidence`、ritual、legitimacy、order 为 `READ_ONLY_AVAILABLE`；
- religion、sacred 为 `UNAVAILABLE_NOT_AUTHORIZED`；
- 全部八个 recognizer 都 `write_authority=false`，所有 certificate/adapter 均 `authorization_effect=none`。

`READ_ONLY_AVAILABLE` 只说明当前事件窗有足够的具名 evidence，不会创建 group actor、成员资格、领导/服从权、能力、移动、身体、资源、人口、宗教/神圣 state 或超自然事实。

## 4. M8-v2 pack 与 session gate

M8-v2 使用 `mcsk-resident-game-read-v2-integration-v2`，calibration/holdout 仍独立登记，8 actors、20 ticks、`tolerance_u64=0` 与 `stop-after-eight-resident-read-v2-browser-gate` 不变。当前 calibration 四包 commitment：

| pack | SHA-256 |
| --- | --- |
| `read_v2_contract` | `f2fb43e526e1d8c0715e5218ccbf3fccbe1e0c7c3d1f5962e8457034877d3a00` |
| `joint_fixture_evidence` | `a82ed0ff862fdb9724c30f144fe3e241ae22fcc42977e0999ba95914b1e1d2a1` |
| `session_runtime` | `e54d33cfaea8a140414ee69ff3605b4ba6e480f752073928d7f18f28c7bb1273` |
| `ui_performance` | `1680718f4028aa580ffabe84ec541fa07e400f5b66e07993fe337c4f1242be5a` |

状态仍是 `CALIBRATION_ONLY` / `PROPOSED_FOR_HOLDOUT`，不是产品 `ACCEPTED`。session 固定进程内、最多 8 sessions、idle 1,800 秒、每 session 最多 20 World Steps、最小 step 间隔 2,000 ms；重复 request ID 只有相同 payload 才可幂等复用。

当前初始父级 calibration source 使用 config/execution seed `2026080502`，为 step 8、head sequence 1754、head event `e000001754:a6e3593c941508f3`、config hash `797c286d8a24d21b246c716117dd64c82737e984e037911aea2bde06632c3a88`、state hash `b7887c8c1d6dc1b4d3811b20d9b183d62dad502d2e0d94859d46a5728585cc67`；holdout seed `2026080592` 仍未读取或执行。source/grant/pack/view/seed 任一缺失、额外、错配、过期、跨 run/session，或 stale expected step 都 fail closed。

## 5. HTTP 与 fault 边界

服务只使用五个严格 POST 路由：

```text
POST /api/resident-live/v2/sessions
POST /api/resident-live/v2/sessions/{session_id}/resume
POST /api/resident-live/v2/sessions/{session_id}/steps
POST /api/resident-live/v2/sessions/{session_id}/evidence
POST /api/resident-live/v2/sessions/{session_id}/evidence/{evidence_id}
```

create 把 session 永久绑定到 factory 的单一 view/scope/grant/source/pack。只有 `steps` 在锁内推进；任何写后投影失败都会把 session 标为 faulted，只保留 last-good verified envelope，绝不提交半成功 DTO。

## 6. UI 与浏览器验收

独立 [`fixed_scene_v2`](../../prototype/mcsk_game_ui/fixed_scene_v2/README.md) 的 2026-08-06 机器可读脱敏收据 [`RESIDENT_GAME_READ_V2_PARENT_20260806.json`](../../prototype/mcsk_game_ui/fixed_scene_v2/browser_receipts/RESIDENT_GAME_READ_V2_PARENT_20260806.json) 继续作为历史 parent-v13 UI 证据，结果为 `PASS_LOCAL_INTEGRATED_REFERENCE_ONLY`。它尚未证明 2026-08-07 异常诊断字段或当前 step-8 fixture；本轮必须先生成隔离预览并通过 public/self/audit 核验，不能覆盖现有 Owner HTML。

Owner 在接受当前 Goal 前要求可玩的观看/洞察入口，因此同一页面新增本地 Playground，而没有复制 runtime 或新建世界线：

- 可选 `2 / 4 / 8` 秒观看间隔，以及 `3 步 / 5 步 / 到 Stop` 短程连播；手动单步和重新开局保留；
- 连播每次仍只提交一个普通 World Step，遵守服务端 2 秒最短间隔，并在目标步数或 Stop 自动暂停；
- 洞察台比较两个已验证 envelope，只展示当前视角合法的动作/位置、账本、身体和 evidence partition 差分；最多保留 21 个本标签页采样点；
- public 不构造私有身体/Need/Goal 摘要，self 只显示 p003，audit 只在 audit grant 中呈现 owner/source；轨迹不写 journal/state，也不是 replay/snapshot restore。

独立补件收据为 [`RESIDENT_GAME_READ_V2_PLAYGROUND_20260806.json`](../../prototype/mcsk_game_ui/fixed_scene_v2/browser_receipts/RESIDENT_GAME_READ_V2_PLAYGROUND_20260806.json)，结果 `PASS_LOCAL_OWNER_ACCEPTANCE_PLAYGROUND_ONLY`。这只把页面推进到 `READY_FOR_OWNER_REVIEW`，没有替 Owner 接受 Goal。

- desktop `1280×800` 与 mobile `390×844` 均显示 8 unique actors，无横向溢出，console warning/error 为 0；
- public evidence detail 为 `WORLD/SETTLED FACT`；self 只暴露 p003；audit 可见八人 owner/type/source/tick 与 `scope=world / owner=WORLD / phase=settle` provenance；
- 一次 step 从 world step 5/head 1020 精确推进到 step 6/head 1186，config hash 不变，state hash 改变后回到 paused；
- 选人、recognizer rename/hide 和证据审阅保持 state hash 零差异；
- mobile 主按钮满足至少 44 px，内部 timeline 可滚动到边界，固定控制不遮挡文档尾部；
- public/self/audit 都显示正确的 parent evidence/authorization 边界。
- public 在真实浏览器中按 2 秒间隔连播 3 步，从 step 5 到 step 8 后自动暂停并形成 4 个本地采样点；self 与 audit 各从 step 5 推进一步，合法身体差分与 evidence partitions 可见；
- mobile Playground 六个分段控件均为 44 px，无横向溢出；三视图 warning/error console 合计为 0。

## 7. 历史验证与当前停止线

最终收据：联合聚焦 46/46、fixed_scene_v2 5/5、Node syntax/DOM harness PASS；`verify quick` 为 ecosystem 472/472 + observer-v1 22/22 + fixed_scene-v1 6/6；E01—E15 rebuild/status 15/15 overall PASS。`verify full` 有效为 21/22，唯一剩余失败是历史 Pilot05 `WORKTREE-SCOPE` 对受保护 dirty worktree 的预期拒绝；M runtime 缓存副产物已定点清理并由 independent validator 160/160 复验。

Playground 补件复跑 fixed_scene-v2 5/5、Node syntax/DOM harness、quick 472/472 + 22/22 + 6/6；E01—E15 正式 rebuild/status 仍为 15/15 overall PASS。repository-local code-indexer 对 ecosystem、fixed_scene-v1、fixed_scene-v2 与 scripts 全量结果为 50 indexed / 76 skipped / 0 warnings；52 个生成物二次组合 SHA-256 相同，drift 0。

上述 2026-08-06 收据保留为历史回归层。2026-08-11 当前实现已通过 M8/game-read/session/server 聚焦 26/26、fixed_scene_v2 20/20、三个 Node syntax check，以及独立八人 Step 100 中的 M7B/M8/privacy/zero-write 门槛；九项 remediation 的本地 reference Goal 已关闭。没有进行 holdout、72 人、Railway、公网托管、production identity、Godot、产品参数接受、group/leadership authority、religion/sacred state、战争/国家或超自然世界事实提升。
