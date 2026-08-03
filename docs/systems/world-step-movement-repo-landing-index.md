# World Step 与移动进度 Repository Landing Index

Status: `REPO_LANDED / R4 COMPLETE / REQ ARCHIVED`
Owner: `Codex / 社会模拟器核心`
Primary Object Type: `REQ`
Evidence Level: `E3（参考实现与可重放测试，不是 Godot production）`
Maturity: `R4`
Current Entry: `docs/systems/world-step-movement-repo-landing-index.md`
Exit Condition: `已满足：R4 API、fixture、独立 UI、真实浏览器、quick/full、实验与索引闸门通过，REQ 归档`

Current conclusion:

`config-v3 + runtime_mode=world_step_v1` 已具备共享快照、全员准备、确定性冲突解析、统一结算、单边移动进度，以及 R4 `mcsk-game-read-v1`。独立 `fixed_scene_v1` 用真实 API 回放 A→R1→B、两居民与一物品切片；旧 `config-v1/v2` 继续保持即时移动与 byte-exact legacy 语义。该结论仅覆盖 Python reference，不覆盖 Godot production。

Status note: R1～R3 receipts below are predecessor history. The movement-kernel REQ remains archived at R4; the adjacent Game UI live-session extension is also Railway published and archived under its own REQ, without rewriting that verdict.

Do not misread as:

- 单边移动进度等于整条 route/path 自动导航；
- Civilization 外部 cue planner 已并入 World Step；
- `world_step_resolved` 已提供进程崩溃后的整步原子回滚；
- `fixed_scene_v1` 等于 Godot production、正式游戏 shell 或动态内容系统；
- 系统改成了连续 2D 坐标、速度、碰撞或逐帧寻路。

## 1. Recommended Reading Path

| Reader | Read first | Read next | Do not start with |
| --- | --- | --- | --- |
| Owner | 本 landing 的当前结论与闸门 | 场景/移动规范的验收场景 | 生成的函数索引或历史事件明细 |
| Product | `scene-node-world-step-movement.md` | 归档 REQ 的范围与验收 | `engine.py` 内部调度细节 |
| Engineering | `world-step-movement-kernel-implementation-plan.md` | 归档 REQ、auto index、核心 README | UI 动画或历史 observer |
| QA | 归档 REQ 的 R4 验收账 | API/fixture/UI、legacy、replay/full 测试与浏览器收据 | 只看页面截图 |
| UI | 场景/移动规范第 9 节 | `fixed_scene_v1/README.md` 与 browser receipt | 旧 observer API 拼接 |
| Operations | 核心 README 的运行与限制 | 实验索引和 manifest 验证 | 将本地服务视为公网生产服务 |

## 2. Current Effective Files

| File | Status | Use | Evidence boundary |
| --- | --- | --- | --- |
| `docs/systems/scene-node-world-step-movement.md` | `CURRENT / R4 ACCEPTANCE EVIDENCE` | 产品规则、硬不变量和验收场景 | 参考验收不等于 Godot production |
| `docs/systems/world-step-movement-kernel-implementation-plan.md` | `R1～R4 REFERENCE IMPLEMENTED` | 兼容策略、事件形状、阶段闸门 | 动态路线、道路关闭、连续减速与生产加固仍后置 |
| `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md` | `DONE / R4 ARCHIVED` | 最终范围、里程碑、验证账和决策记录 | 历史实施账本，不是活跃任务 |
| `prototype/mcsk_ecosystem/README.md` | `CURRENT` | 运行入口、核心能力和限制 | Python 参考实现，不是 Godot production |
| `prototype/mcsk_game_ui/fixed_scene_v1/README.md` | `CURRENT / LIVE RAILWAY PUBLISHED; R4 REGRESSION PRESERVED` | live session、冻结回放、运行命令与浏览器证据 | Python 参考 UI，不是正式游戏 shell |
| `docs/systems/live-mining-world-session.md` | `REFERENCE IMPLEMENTED / RAILWAY PUBLISHED / REQ ARCHIVED` | live 会话、意图、幂等 step 与回放合同 | 进程内单人参考路径，不是生产持久化或认证多人服务 |
| `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-live-mining-world.md` | `DONE / RAILWAY PUBLISHED / ARCHIVED` | live 范围、决策、验收与发布账 | 历史实施账本，不是活跃任务 |
| `prototype/mcsk_game_ui/fixed_scene_v1/browser_receipts/LIVE_MINING_WORLD_20260803.json` | `M4 / INDEPENDENT BROWSER EVIDENCE` | 脱敏的本地、公网 API、桌面与手机验收事实 | 不保存 bearer session/run ID，也不证明 Godot production |
| `.cursor/rules/auto_index/INDEX.md` | `L0 / GENERATED` | 函数与 `@section` 定位 | 只回答位置，不判断业务是否 current |

## 3. Workspace Items

| File / REQ | Status | Blocker | Exit condition |
| --- | --- | --- | --- |
| `REQ-20260803-live-mining-world` | `DONE / ARCHIVED` | 无 | GitHub main、Railway 与归档闸门已完成 |
| `REQ-20260729-world-step-movement-kernel` | `DONE / ARCHIVED` | 无 | 已完成 R4 验收与归档 |
| Godot production integration | `NOT IMPLEMENTED` | 需要独立生产方案、运行时与验收 | 不得从 Python reference 自动晋级 |

## 4. History And Archive

| File | Historical identity | Superseded by | Usage limit |
| --- | --- | --- | --- |
| `prototype/mcsk_game_ui/archive/observer_v1/` | E10–E15 证据观察器 | `prototype/mcsk_game_ui/fixed_scene_v1/` | 只读历史 UI，不作为新游戏壳 |
| `prototype/mcsk_game_ui/work_items/archive/REQ-20260729-scene-node-game-shell-foundation.md` | 已归档的游戏壳基础工作项 | `fixed_scene_v1` R4 reference UI | 不代表 Godot production 已完成 |
| `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md` | R1～R4 实施与验收记录 | 后续独立 production REQ | 不作为活跃任务或生产上线证明 |

## 5. R4 / Done Gates

- 四个超长核心文件具有稳定 `@section` 导航，full code index 无物理阻断警告。
- v3 标准 100/100 一步到达和 50/100 两步到达可重放。
- 主要交互能暂停并保留进度；强制取消清零并给出原因。
- 高 mobility 不跳节点、不结转溢出；`A → R1 → B` 逐场景到达。
- `config-v1/v2` golden journal、digest、状态哈希和 replay 不变。
- snapshot restore + continuation 与连续运行等价。
- focused tests、`verify quick`、E01–E15 rebuild/status 和 auto index 同步通过。
- snapshot/events 使用冻结 schema、公开 allowlist、raw sequence cursor 与 privacy fail-closed。
- 7-step fixture 通过 journal/reducer/contracts/Audit，并与 API step snapshots/events 一致。
- 独立 `fixed_scene_v1` 不调用旧 observer 或 mutation API；DOM harness 覆盖暂停继续单播放链。
- 桌面 `1280×800` 与移动 `390×844` 真实浏览器回放到 sequence 156，无横向溢出或 console error。
- `verify full`、E01～E15 current rebuild/status/index、code index、repo index health 与 Markdown links 同步通过。
- 文档准确区分 R4 Python reference 与未实现的 Godot production。

R3 historical receipt: core 242/242、observer 22/22、E01～E15 15/15；code hash `2e4bec06001e0891f61dbdc36357cb4923c3585cc7890445d9d37005cc95ddc3`；experiment index hash `776ff1e5fdc93d5af99b18cfe7d5e73fdf380d5f394994b24a940dd0a7056fae`；repo index health 0 findings。

R4 final receipt（2026-08-02）：quick 3/3 suites（278 + 22 + 5 tests）、full 22/22 suites / 820/820 tests、E01～E15 15/15 PASS；33 manifests 统一 code hash `3f929e746d670cbea32bbe552e754d8937cc4510e29d693e3607110212aa0ab4`，experiment index hash `8b49153196006393abdcd61531ece62e4bdc342e078c9bf7b2a067af3d07ad27`；code index 29 indexed / 31 skipped / 0 warnings，repo index health 0 findings；149 个 Markdown、511 个本地链接、0 missing。完整账目冻结在归档 REQ、浏览器 receipt 与当前 experiment/code indexes。
