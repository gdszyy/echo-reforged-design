# MCSK 文本社会生态系统交付与验收说明

实现目录：`prototype/mcsk_ecosystem/`

本交付把既有 E01–E09 确定性生态扩展到 E10–E15 的物理占有、可争议产权、私人空间和通用文明传承纵向链。源码存在、单个演示成功或程序正常退出都不等于实验 PASS；某次正式生成的最终 verdict、代码哈希和归档数量只以 [机器可读结果索引](results/index.json) 与 [人类可读报告索引](results/README.md) 为准。本文件不复制这些会随源码变化而失效的数值。

## 交付入口

以下命令均从仓库根目录执行。

启动包含 E10–E15 独立报告和 E15 文明场景的本地界面：

```text
python -B prototype/mcsk_ecosystem/run.py serve --host 127.0.0.1 --port 8000 --factory mcsk_ecosystem.service:create_civilization_demo_service
```

入口为 `http://127.0.0.1:8000/`。

生成全部实验，或只读检查现有结果：

```text
python -B prototype/mcsk_ecosystem/run.py experiments --all
python -B prototype/mcsk_ecosystem/run.py experiments status
python -B prototype/mcsk_ecosystem/run.py experiments index
```

运行新旧回归和前端语法检查：

```text
python -B prototype/mcsk_ecosystem/run.py verify quick
python -B prototype/mcsk_ecosystem/run.py verify full
node --check prototype/mcsk_game_ui/archive/observer_v1/static/app.js
```

## 验收范围与证据

| 范围 | 已落地的运行机制 | 直接复核入口 |
|---|---|---|
| E01–E09 基线 | 确定性账本、观察/信念/来源记忆、资源与人口闭环、协调识别、叙述谱系、保存恢复、切片/LOD 和 10,000-tick 长期运行 | [结果总索引](results/README.md) |
| 物理物与空间 | 真实位置、持有/保管、容器、访问路径、门锁、身体阻拦、统一携带容量、离身留存、共同居住和离开 | [E10](results/E10/report.md)、[E11](results/E11/report.md)、[E12](results/E12/report.md) |
| 多主体产权版本 | 实际占有、权利主张、他人所知、他人预期、个人准备和公开表达分离；同一物或空间可有并存、冲突和修订的主张 | [E10](results/E10/report.md)、[E11](results/E11/report.md)、[E12](results/E12/report.md) |
| 通用实践传承 | 痕迹/记录/示范经实际接收、解释和私人记忆进入普通候选，再经选择、尝试、结算、社会响应和修订；产权与矿区警示共用底层 | [E13](results/E13/report.md) |
| 异议与边界 | 知道不等于认可；遵循、询问、修改、违反、反对、忽略及策略性服从均可发生；排斥和稳定协作边界来自重复互动 | [E14](results/E14/report.md) |
| 只读解释层 | 从个人事件链识别产权惯行、传承、异议、排斥和协作边界；完整自然语言逐句绑定证据；无证据和越权叙述拒绝 | [E15](results/E15/report.md) |
| 因果缺口 | 报告预期机制链上的第一个断点，不以“运行结束”代替 PASS | [E15](results/E15/report.md) |

E15 的缺口分类为：

`NO_WORLD_OBJECT` → `NO_ACCESS_AFFORDANCE` → `NOT_OBSERVED` → `NOT_INTERPRETED` → `NOT_RETAINED` → `NO_CANDIDATE` → `NOT_SELECTED` → `ATTEMPT_FAILED` → `NO_SOCIAL_RESPONSE` → `PATTERN_NOT_RECOGNIZED` → `NARRATIVE_REJECTED` → `UI_NOT_RENDERED`。

## 核心契约验收

- 物理占有不等于合法所有；主张和 `owner_id` 不直接赋予访问权、行动许可或物理保护。
- 规则记忆只能影响候选。没有门锁、身体、路径或资源等物理事实时，社会规则不能硬阻止动作。
- “知道规则”“预测他人会执行”“本人准备遵循”“公开支持”存储为不同的主体状态，不存在同步的全体规则真值。
- 允许、阻拦、见证、归还、拒绝协作、拒绝进入、排斥、支持和退出由具体人物的信号、身体或物操作产生，并保留父事件、主体、时间、原因和结算。
- 识别器、narrative、实验 verdict、报告和 UI 不进入选择器，也不反写世界。关闭或改名社会识别器时，底层事件、状态和人物选择应保持不变。
- 私人信息按主体隔离；未知来源、未观察实践和他人的私人解释不会因证据下钻而泄漏。
- 固定 seed、配置和初态可重放；保存恢复、切片、连续运行和独立指标复算使用同一账本验证。

## 归档结构

`experiments --all` 为 E01–E15 生成主归档和匹配对照。每个主归档包含：

- `manifest.json`、`config.json`、`initial_state.json`；
- `events.jsonl.gz` 原始账本、`snapshots.jsonl.gz` 快照和 `checkpoint.json`；
- `metrics.json`、`anomalies.jsonl`、`evidence.json` 和 `report.md`；
- `variants/` 中的对照、消融或同 seed 重跑证据。

manifest 绑定配置、规则、代码和产物摘要；归档读回会重新校验确定性 gzip、事件哈希链、父因/作用域、快照、检查点与最终状态。源码变化后应重跑受影响实验，不能沿用旧 PASS 或旧哈希。

报告入口：

- [E01–E15 人类可读索引](results/README.md)
- [E01–E15 机器可读索引](results/index.json)
- [E10 报告](results/E10/report.md)
- [E11 报告](results/E11/report.md)
- [E12 报告](results/E12/report.md)
- [E13 报告](results/E13/report.md)
- [E14 报告](results/E14/report.md)
- [E15 报告](results/E15/report.md)

## Web 桌面与移动实测

真实本地浏览器检查使用文明演示服务，不以静态 HTML 或测试专用页面替代运行系统。

- 桌面 `1280×800`：E15 的自然语言实践表达句完整显示；句子绑定的三个证据按钮逐一点击后，弹窗加载的 `event_id` 与对应按钮、证据卡完全一致。
- 移动 `390×844`：同一自然语言句和三项证据均可见、可点；文档没有横向溢出，窄屏证据弹窗可读且可关闭。
- 人物隐私：主体页显示该人物自己的主张依据，不显示另一人物的私人依据，并明确提示“其他人物的私有记录未被载入”。
- 报告下钻：E10–E15 的按钮携带 `run_id + event_id`，服务只从指定实验发布的不可变账本返回事件，不回退到实时世界。

浏览器观察输入与绑定收据现归档于独立 UI 项目：[E15 observations](../mcsk_game_ui/archive/observer_v1/browser_receipts/E15.observations.json) 和 [E15 receipt](../mcsk_game_ui/archive/observer_v1/browser_receipts/E15.json)。收据验证 UI 是否真实渲染和打开精确证据；实验的因果成立、隐私和 verdict 仍由归档与回归独立验证。

## 验证口径

- `verify quick` 运行当前生态的单元与集成测试。
- `verify full` 额外覆盖 narrative MVP、M runtime 策略/示例/单测/独立校验，以及 MCSK v0、Pilot02–Pilot05 历史回归。
- `experiments --all` 生成 E01–E15 的固定 seed 对照、报告与证据包；命令退出码为零不是充分条件，各实验还必须给出明确 verdict 且没有失败检查。
- `node --check` 验证浏览器脚本语法；真实浏览器收据验证桌面、移动、主体隐私、自然语言和逐句下钻。
- 20 主体、10,000 ticks、同 seed 重跑、保存恢复、独立指标复算以及识别器关闭/改名惰性必须继续由实验与 full verify 同时守护。

## 真实限制

- Web 服务面向可信本机观察，不提供公网身份认证、TLS 或多租户权限系统；审计视图可读取世界真值，不应暴露到不可信网络。
- 主体隔离是应用层和因果层边界，不是针对拥有本机文件访问权管理员的加密隔离。
- 运行时是单进程确定性参考实现，不提供分布式多写者、跨机器共识或热备切换。
- narrative 使用有限、版本化、证据约束的自然语言模板，优先保证可追溯和隐私，不追求开放式文学生成。
- 产权惯行、传承、异议、排斥和协作边界是只读识别器对账本重复结构的命名，不授予权限，也不证明合法性、共享动机、制度真值或群体共识。
- E09 的长期基线只证明固定规则、seed、配置、初态和宿主环境下的运行，不保证任意配置或无限时长稳定。
- 浏览器验收覆盖本机 Chromium 的 `1280×800` 与 `390×844`；不等同于完整跨浏览器、辅助技术或公网部署认证。

## 结论

交付代码已形成从物理对象/空间，经主体私有观察与实践记忆，到候选、选择、结算、具体社会响应，再到只读识别、自然语言和证据下钻的完整纵向链。是否完成某一次正式 E01–E15 生成及其最终 verdict，必须从结果索引读取；这样可以避免源码变化后把过期 PASS 当作当前证据。
