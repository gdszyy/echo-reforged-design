# MCSK Resident Game Read V2

## 2026-08-11 当前验收状态

当前 live public/self(p003)/audit 页面已绑定通过八人 100 Step 验收的 parent-v13 `CALIBRATION_ONLY` source：config `797c286d8a24d21b246c716117dd64c82737e984e037911aea2bde06632c3a88`，Step 8、head sequence 1754、state `b7887c8c1d6dc1b4d3811b20d9b183d62dad502d2e0d94859d46a5728585cc67`。`static/app.js` SHA-256 为 `3a10ec507ac6a7f57bd3f5160965e73096a60c4ade15ed258745ebf917c24062`；M8 seed/config、四包、view/scope/grant/source 仍在 session/projection 前 fail closed。

独立 audit-v5 已把同一 parent 推进到 absolute Step 100，8/8 存活并通过 26/26 Owner 门槛。UI 自动化 20/20 和三个 Node syntax check 通过，public/self/audit 隐私及 certificate/recognizer 零写边界不变。受保护 `OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html` 没有被覆盖；由于本轮没有取得新的真实 desktop/mobile 浏览器证据，视觉状态仍为 `PROVISIONAL`。这不是产品参数、72 人、Railway 或 Godot production 接受。

## 2026-08-07 历史首错：只读异常诊断预览

当前 Phase 6 交付是独立文件
[`OWNER_ACCEPTANCE_DIAGNOSTICS_PREVIEW_20260807.html`](OWNER_ACCEPTANCE_DIAGNOSTICS_PREVIEW_20260807.html)。
它以 `OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html` 为受保护 T0 模板，但不会覆盖该文件；
T0 的 SHA-256 固定为
`d6d6995003c00c433d5fc28c239695c1ccf56df67e16268e3caaedf7d0dcfdf7`。
旧 `START_OWNER_ACCEPTANCE_PLAYGROUND.cmd` 仍属于历史 Owner 入口，本轮不得调用，因为它没有传入隔离输出路径。

预览内嵌 `mcsk-owner-acceptance-offline-trace-v3`：`view=audit`、
`actor_scope=all`、`write_authority=false`、`authorization_effect=none`。
每一帧均由 Python parent-v13 reference engine 重放后一次性生成完整 config/head/state
commitment、全部 actor/env/store/sink 账户、包括 `thermal_support` 在内的全部资源、
初始/当前/残差总账，以及以下七类具名诊断：

- `repeated_action`
- `held_resource_unused`
- `missing_affordance`
- `urgent_goal_paused`
- `consecutive_settle_failure`
- `ledger_imbalance`
- `death_chain`

浏览器只渲染这些已经生成的诊断，不重新推断阈值、候选、可行性、账本或死亡因果，
也没有外部请求或世界写回入口。该文件是**2026-08-07 校准前首错历史**，不是当前 calibration 终态或产品验收结论；
在未获得新的 `1280×800` 与 `390×844` 浏览器截图、布局指标和 console 证据前，
视觉状态保持 `PROVISIONAL`。

首次隔离生成必须显式提供模板和不存在的新输出，且不得使用 replace 标志：

```text
python -B prototype/mcsk_game_ui/fixed_scene_v2/scripts/build_owner_acceptance_offline.py --max-step 100 --template prototype/mcsk_game_ui/fixed_scene_v2/OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html --output prototype/mcsk_game_ui/fixed_scene_v2/OWNER_ACCEPTANCE_DIAGNOSTICS_PREVIEW_20260807.html
```

builder 会拒绝模板与输出同路径、拒绝任何受保护文件输出、拒绝
`fixed_scene_v2` 之外或不以 `OWNER_ACCEPTANCE_DIAGNOSTICS_PREVIEW_` 开头的输出，
并默认拒绝覆盖已存在预览。`--replace-preview` 只用于明确授权的同名预览再生成，
不能覆盖 T0。初次创建预览时没有使用该标志；随后在共享 hard-emergency-floor 修复完成后，经本 Goal 授权仅对同名隔离预览使用该标志重生成，T0 前后 hash 均未变化。

该历史未调参轨迹是 Step 0—35 共 36 帧，并在 Step 35 全员死亡。
诊断明确呈现 p000、p001、p005 在致死 hydration 窗口持水却未使用且缺少
source-bound consume affordance；旧 p005 连续 seize failure 链不再出现；所有帧逐资源
最大绝对守恒残差为 0；八条死亡记录均绑定 `actor_died`、body transition 与合法父证据。
这些是当时的失败定位证据；当前 100-Step 结论以 audit-v5 和 live source binding 为准，但仍不构成产品参数接受。

`fixed_scene_v2` 是 `mcsk-game-read-v2` 的独立八人矿镇判断页面。当前三个具名 factory 默认绑定 `config-v13 → state-v13 → event-v11` 父集成与 M8 v2 packs；它可以从 source-bound 的五步联合 fixture 继续推进普通 World Step，也可以暂停观看地图、检查一个居民为什么行动或等待，并从 explanation 引用下钻到当前视角允许读取的 evidence page/detail。页面不修改 `fixed_scene_v1`，旧 `mcsk-game-read-v1`、`/api/game/*`、`/api/live/*`、legacy config-v10/M8-v1 fixture 与 read-v2 serializer 继续作为回归面保留。

## Owner 验收 Playground

无需启动本地服务的验收入口是 [`OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html`](OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html)：下载或在文件管理器中双击即可打开，不依赖端口、网络请求或外部资源。它内嵌由 `parent-v13` audit factory 确定性生成的 World Step 0—35 共 36 帧失败基线，支持 `2 / 4 / 8` 秒、`3 / 5 / 到末尾`、单步、重来、居民选择、相邻帧洞察和轨迹跳转。按 2026-08-06 Owner 反馈，离线页已把地图从“仅显示当前有人地点”扩为完整 11 地点连接网络，并把全部可见地点、居民、阶段、动作、Need/Goal、账本与资源文案中文化；新增地点聚焦卡、角色状态面板、回合战报、资源图标、36 节点角色轨迹和键盘快捷操作，以增强游戏观察感。该文件是只读验收回放，不替代实时 session，不写回 state/journal，也不构成 Goal 已接受、72 人、Railway、Godot 或 production 证据。

当前受保护单文件已通过离线脚本语法和 DOM 交互回归：11 个地点节点、8 名居民、36 个回合节点均被渲染，地点/居民选择、单步、重来、5 步连播与跳到第 35 步均通过，且无外部请求。新的诊断隔离预览另外通过 diagnostics 15/15 与 fixed_scene_v2 全套 20/20。由于自动化浏览器安全策略不接管 `file://` 标签页，本轮桌面/移动视觉结论保持 `PROVISIONAL`，不沿用此前在线页收据替代本轮视觉证据。

页面现在以本地 Owner 验收 Playground 方式交付：可在暂停状态选择 `2 / 4 / 8` 秒观看间隔，按 `3 步 / 5 步 / 到 Stop` 做短程连播，也可单步推进或重新开局。每次推进仍只调用一次原有 `POST .../steps`，浏览器不能指定居民意图、动作或脚本目标。

变化洞察台只比较浏览器已验证的相邻 session envelope：显示当前视角合法可见的动作/位置、资源、身体通道和 evidence partition 差分，并为所选居民保留最多 21 个本标签页采样点。轨迹不写回 journal/state、不跨进程持久化，也不冒充权威 replay 或 snapshot restore。public 不构造身体/Need/Goal 等私有摘要；self 只构造 p003；audit 保留其已授权的 owner/source 证据。

本补件的脱敏浏览器收据是 [`RESIDENT_GAME_READ_V2_PLAYGROUND_20260806.json`](browser_receipts/RESIDENT_GAME_READ_V2_PLAYGROUND_20260806.json)，结果为 `PASS_LOCAL_OWNER_ACCEPTANCE_PLAYGROUND_ONLY`。这表示页面已可供 Owner 试玩检查；不表示 Owner 已接受当前 Goal，也不授权 72 人、Railway、Godot 或 production。

## 证据与授权边界

- public、self(p003)、audit 由三个独立本地 reference factory 提供单一 grant；URL hash 只选择要提交的静态 bootstrap，不能把 public/self 服务切换成 audit。服务端仍严格核对 view、actor scope、authorization、source 与四个 approved M8 pack refs。
- public explanation 只含已结算公开效果或 `UNKNOWN/REDACTED`，不会先构造完整 audit payload 再遮罩；公开 M7 摘要也只引用已结算 contact/response/proposal/certificate source。self 只给 p003 一人的 body、Need、Goal、candidate、why-not、knowledge、belief，以及 `mcsk-resident-action-evidence-v10-draft` 中本人的 relation、M7A threat/contact 和 M7B coordination 证据。audit 每条保留 owner/type/source/tick 与合法 adapter lineage。
- 世界事实、主体私有状态、观察/主张/信念、只读推断与 `UNKNOWN/REDACTED` 分区显示。公开主张固定标为 `PUBLIC_CLAIM_NOT_SETTLED_TRUTH`；symbolic belief 没有 world-write authority。
- relation、`threat-contact-evidence`、`coordination-evidence`、ritual、legitimacy 与 order recognizer 只读取已发生的 source-bound 个体事件，状态为 `READ_ONLY_AVAILABLE` 且 `write_authority=false`。这只证明当前 fixture 中存在相应证据窗口；`authorization_effect=none`，不能创建 group actor、成员资格、领导权、服从、能力、移动、身体、资源或人口写入。religion / sacred 仍固定 `UNAVAILABLE_NOT_AUTHORIZED`，象征文本和公开 claim 也不会晋升为超自然世界事实。
- 地图布局、居民选择、暂停、识别器隐藏/改名、动画和证据抽屉都是 view-only 状态；它们不调用 step，不改变 source、journal 或 state hash。
- 唯一写世界的路径是 `POST .../steps`，请求只有 request ID、expected world step 与完整 read binding，不接受 actor intent、K3 路径、故事目标或选择脚本。
- 这是 Python reference/evaluation 页面，不是 Godot production。当前授权映射没有关闭，本交付不进入 72 人、不部署 Railway，也不做 production promotion；M7A/M7B 的 calibration/holdout 值同样没有获得产品接受状态。

## API

页面只使用以下严格 POST 路由：

```text
POST /api/resident-live/v2/sessions
POST /api/resident-live/v2/sessions/{session_id}/resume
POST /api/resident-live/v2/sessions/{session_id}/steps
POST /api/resident-live/v2/sessions/{session_id}/evidence
POST /api/resident-live/v2/sessions/{session_id}/evidence/{evidence_id}
```

create 将会话绑定到 factory 的单一 view/scope/grant/source/pack；resume、step 与 evidence 必须重复当前 exact binding。缺字段、多字段、错 grant、错 pack、过期 source、stale world step、跨 session/run 或重复 request ID 不同内容均 fail closed。任何写后投影失败会把会话标为 faulted，只保留 last-good verified envelope。

Evidence page 使用 raw-sequence cursor；不可见事件可以形成 sequence 间隔。浏览器先校验 exact fields、binding、单调 cursor、head/state、记录 variant，再用 Web Crypto 复算不含 `page_hash` 字段的 canonical UTF-8 SHA-256，全部通过后才提交新页面。

## 本地运行

从仓库根目录启动 public factory：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.resident_game_session:create_resident_public_service --static-dir prototype/mcsk_game_ui/fixed_scene_v2/static
```

打开 `http://127.0.0.1:8000/#view=public`。self 与 audit 分别使用以下 factory，并让 hash 与 factory 对应：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.resident_game_session:create_resident_self_p003_service --static-dir prototype/mcsk_game_ui/fixed_scene_v2/static
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.resident_game_session:create_resident_audit_service --static-dir prototype/mcsk_game_ui/fixed_scene_v2/static
```

self 打开 `#view=self`，audit 打开 `#view=audit`。grant 是本地 reference metadata，不是 production identity secret；错误组合会由服务端拒绝。

## 文件与验证

```text
fixed_scene_v2/
├── README.md
├── OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html
├── OWNER_ACCEPTANCE_DIAGNOSTICS_PREVIEW_20260807.html
├── START_OWNER_ACCEPTANCE_PLAYGROUND.cmd
├── browser_receipts/
│   ├── RESIDENT_GAME_READ_V2_20260806.json
│   ├── RESIDENT_GAME_READ_V2_PARENT_20260806.json
│   └── RESIDENT_GAME_READ_V2_PLAYGROUND_20260806.json
├── scripts/
│   └── build_owner_acceptance_offline.py
├── static/
│   ├── index.html
│   ├── app.js
│   └── styles.css
└── tests/
    ├── owner_diagnostics_preview_harness.mjs
    ├── resident_game_dom_harness.mjs
    ├── test_owner_diagnostics_preview.py
    └── test_resident_game_ui.py
```

聚焦验证：

```text
node --check prototype/mcsk_game_ui/fixed_scene_v2/static/app.js
python -B -m unittest discover -s prototype/mcsk_game_ui/fixed_scene_v2/tests -p "test_*.py" -v
```

浏览器 gate 使用 desktop `1280×800` 与 mobile `390×844`，核对八名居民、权威位置/资源、实时 step/pause/resume、一个居民 inspector、why/why-not、M7A/M7B sections、八类 recognizer、world timeline、evidence page/detail exact provenance、`UNKNOWN/REDACTED`、无 document 横向溢出、console warning/error 为零，以及 view-only hash 零差异。Owner Playground 另核对 2/4/8 秒、3/5/Stop、三步自动暂停、相邻 envelope 洞察、21 点本地轨迹、三视角隐私与移动端 44 px 控件。当前父级收据为 `RESIDENT_GAME_READ_V2_PARENT_20260806.json`，补件收据为 `RESIDENT_GAME_READ_V2_PLAYGROUND_20260806.json`；旧 `RESIDENT_GAME_READ_V2_20260806.json` 只保留 legacy config-v10/M8-v1 历史。所有收据都不得写 grant secret、完整 audit payload 或 production 身份映射。
