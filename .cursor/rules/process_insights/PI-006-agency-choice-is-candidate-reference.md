# PI-006：主体已知可行性与权威结算必须分层，玩家只能引用候选

Status: `CURRENT / v1.0`

## Context

Packet 4A 把 Need、Goal、候选、可行性和比较接入 World Step 时暴露了两个容易被误合并的边界：

1. 候选的“主体认为可开始”不等于权威世界一定允许或成功；
2. 玩家控制选择来源不等于玩家有权创建物理动作或绕过结算。

## Insight

- candidate generation 只消费 actor-private knowledge/affordance；未知权威余额、已过时知识或尚未观察到的变化不能被 prepare 层偷读成 blocker。
- feasibility 只过滤主体已知硬约束。物理 spec 暂时无法权威绑定时，若主体也已知它被阻塞，应保留原候选/spec 和具名 blocker；不能静默删除候选或补一个成功路径。
- authoritative feasibility 仍在 `action_attempted` 与 single resolver 中重算；startable 可以失败，失败必须留下 attempt/settle 证据。
- v3 `IntentDirective` 会 append/force candidate，只能继续服务冻结的 scripted/live v3 路径。M4A 玩家输入必须使用独立 signature-only choice protocol：它只能选择本轮 generated + startable candidate，随后复用 NPC 的 attempt/resolver/settle。
- move 输入应在 World Step 首写前校验结构、相邻性和本人已知路径；最终 signature membership 与 startable 状态仍在 prepare 链内复核。

## Consequence

以后扩展 M4B/M5 或公开 read-v2 时，不得把 UI intent、人格标签、学习结果或权威世界查询直接变成新候选。新来源必须先成为具名 actor-private knowledge/affordance evidence，再走同一候选与结算链；否则会破坏 D1、D6、D7、replay 和 player/NPC 等价边界。

## Related paths

- `prototype/mcsk_ecosystem/mcsk_ecosystem/resident_agency.py`
- `prototype/mcsk_ecosystem/mcsk_ecosystem/engine.py`
- `prototype/mcsk_ecosystem/mcsk_ecosystem/intent.py`
- `prototype/mcsk_ecosystem/mcsk_ecosystem/live_mine_world.py`
- `docs/systems/resident-need-goal-selector-foundation.md`
