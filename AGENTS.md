# Echo Reforged Agent Entry

Status: `GOVERNANCE_STANDARD / CURRENT`

This is the L2 entry point for AI collaboration in `echo-reforged-design`. The repository contains design/theory, falsifiable experiments, a deterministic social-simulator reference implementation, and a separate game-facing UI project. Do not collapse those evidence levels into one “implemented” claim.

## Required Reading

1. Read `AGENTS.md`, `.cursor/rules/global.md`, and `.cursor/rules/index_governance.md`.
2. Read the rule for the area being changed:
   - experiments: `.cursor/rules/experiments.md`
   - simulator or game UI: `.cursor/rules/prototype.md`
3. For resident developmental learning, experience inference, knowledge seeking, or danger-warning work, also read:
   - `prototype/mcsk_ecosystem/work_items/active/REQ-20260812-resident-developmental-learning-warning.md`
   - `docs/systems/resident-developmental-learning-warning.md`
   - `docs/systems/resident-information-lineage-foundation.md`
4. For World Step or movement work, also read:
   - `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md`
   - `docs/systems/scene-node-world-step-movement.md`
   - `docs/systems/world-step-movement-kernel-implementation-plan.md`
5. Use `.cursor/rules/auto_index/INDEX.md` for code location and `.cursor/rules/process_insights/index.md` for hidden coupling.

## Repository Truth Boundaries

| Area | Responsibility | Current entry |
| --- | --- | --- |
| `docs/` | Product rules, design, theory, evidence interpretation, and implementation plans. | `docs/README.md` |
| `experiments/` | Reproducible MCSK/Pilot qualification artifacts and reference runtime design. | `.cursor/rules/experiments.md` |
| `prototype/mcsk_ecosystem/` | Deterministic event-sourced social simulator, tests, services, and experiment runner. | `prototype/mcsk_ecosystem/README.md` |
| `prototype/mcsk_game_ui/` | Game-facing presentation code and frozen observer history. | `prototype/mcsk_game_ui/README.md` |

An experiment PASS is not production evidence. The Python reference simulator is not the Godot production implementation. A UI animation is not authoritative world state.

## Current Work State

| Request | Status | Source of truth |
| --- | --- | --- |
| `REQ-20260812-resident-developmental-learning-warning` | `REVIEWABLE / Goal 1 P1 VERIFIED / config-v14-state-v14-event-v12 Reference Foundation / P2-P7 Not Authorized / Selector-Fixtures-Parameters-Results-UI-M8-v2 Unchanged` | `prototype/mcsk_ecosystem/work_items/active/REQ-20260812-resident-developmental-learning-warning.md` |
| `REQ-20260804-resident-agency-system` | `Acceptance Remediation Complete / CALIBRATION_ONLY Eight-Resident 100-Step Owner-Preregistration PASS / Holdout Read Not Authorized / Core + Parent Integration Verified / UI Diagnostics Automated Verified / Visual Provisional / Product-Parameter Acceptance Not Authorized / 72-person-Railway-Godot-Production Not Authorized` | `prototype/mcsk_ecosystem/work_items/active/REQ-20260804-resident-agency-system.md` |
| `REQ-20260803-live-mining-world` | `Done / Railway Published / Archived` | `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-live-mining-world.md` |
| `REQ-20260803-semantic-mining-world` | `Done / Railway Published / Archived` | `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-semantic-mining-world.md` |
| `REQ-20260803-visual-game-stage` | `Done / Published / Archived` | `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-visual-game-stage.md` |
| `REQ-20260803-github-railway-publish` | `Done / Railway Published / Archived` | `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-github-railway-publish.md` |
| `REQ-20260729-world-step-movement-kernel` | `Done / R4 Accepted / Archived` | `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md` |

The independent [resident developmental learning, experience inference, knowledge seeking, and danger-warning contract](docs/systems/resident-developmental-learning-warning.md) is `REVIEWABLE` with four outcome requirements and serial implementation gates. Owner D1=B is recorded: an experienced adult must be `capable` and have at least one personally settled same-domain practice with explicit success or failure feedback. Goal 1 has verified only the [config-v14/state-v14/event-v12 information-lineage reference foundation](docs/systems/resident-information-lineage-foundation.md): it binds settled fact roots, fact-time perception, public messages, per-recipient delivery/receipt, ordered relay, explicit lifecycle, direct-interaction evidence and separately constructed public/self/audit reads. It does not implement P2-P7, enter the selector, change fixtures/parameters/results/UI/M8-v2, or reopen any conclusion, parameter status, receipt, or evidence of `REQ-20260804-resident-agency-system`.

The resident-agency [formal product/system contract and evidence appendices](docs/systems/resident-agency-system-diagnosis.md) are `REVIEWABLE`: Owner decisions D1-D8 are recorded and compressed into four outcome requirements R1-R4. Packet 2 remains a separate [config-v4/state-v4/event-v2 foundation](docs/systems/resident-action-state-event-foundation.md); Packets 3A, 3B, 4A, 4B, 5 and 6 remain separately verified config-v5—v10 body, ecology/resource, Need/Goal/selector, adult-prior/rule, learning/lifecycle and relation/care reference slices. M7A has a standalone [config-v11/state-v11/event-v9 threat/contact/coercion reference](docs/systems/resident-threat-violence-foundation.md); M7B has a standalone [config-v12/state-v12/event-v10 proposal/participation/certificate reference](docs/systems/resident-coordination-ritual-evidence-foundation.md). The current [parent integration](docs/systems/resident-agency-parent-integration.md) binds both exact source contracts under config-v13/state-v13/event-v11 and exposes only public, settled, observer/party-visible M7A consequences through `mcsk-m7a-to-m7b-evidence-adapter-v1`. The [eight-resident game-read-v2 integration](docs/systems/resident-game-read-v2-integration.md) begins at Step 8 after two four-recipient M7B rounds and binds the M8-v2 execution seed to the actual config seed, while preserving legacy config-v10/M8-v1 tests and receipt history. The nine remediation issues are implemented: dependent M4A knowledge retention, settled-failure feedback, lethal-Need Goal preemption, conserving care/request signaling, long-horizon survival, M8 seed binding, M7B coverage, root test discovery, and audit-only Owner diagnostics. Owner confirmed the quantitative preregistration and authorized reasonable tuning only inside the named `CALIBRATION_ONLY` parent overlay. The independent `mcsk-resident-parent-acceptance-audit-v5` run reached absolute Step 100 with 8/8 alive and passed all 26 Owner checks, including same-seed, Step 12 snapshot-resume, final replay, every-Step lineage, resource conservation, per-person review, M7B/M8 privacy, and zero-write certificate/recognizer boundaries. A history-preserving independent clean clone also passed the full 22/22 verification profile. Holdout was not read or executed. The isolated diagnostics preview still passes 20/20 automated UI tests while the protected Owner HTML remains unchanged; fresh desktop/mobile visual evidence remains `PROVISIONAL` because the in-app browser security policy rejected the local `file://` page.

All M3A—M8 numeric/content packs remain only `CALIBRATION_ONLY`/`PROPOSED_FOR_HOLDOUT`; the M7A/M7B mechanisms are authorized only as local reference slices, not as product-accepted or production capability. D8 keeps authoritative world facts naturalistic while allowing sourced resident supernatural beliefs and public claims; the [supporting research note](docs/systems/symbolic-meaning-ritual-order-evidence.md) is evidence, not a second contract or runtime claim. No group actor, leadership authority, membership power, religion/sacred state, ritual/legitimacy/order write authority, war/nation state, family authority, global relationship/reputation state, full weather/season/crop system, 72-person qualification, public deployment, Godot production or product-accepted parameter capability may be inferred. The published live page remains the config-v3 Python reference UI; `fixed_scene_v2` and its v13 factories remain local integrated reference evidence only.

## Safety Rules

- Preserve owner decisions, user changes, historical evidence, and legacy `config-v1/v2` semantics.
- Treat supernatural content as actor belief, public claim, signal, artifact, or read-only inference—not settled world fact. Ritual, priest, sacred, legitimacy, or order labels have no causal write authority.
- Do not hand-edit `.cursor/rules/auto_index/**`; regenerate it with the code-indexer.
- Before modifying a source file over 2,000 lines, ensure stable `@section` navigation exists.
- Keep simulator truth and game UI presentation in separate projects.
- Do not copy credentials, tokens, private keys, production DSNs, or contract-sensitive values into documentation or generated indexes.
- Use staged file lists grouped by topic; never use broad staging as a substitute for ownership review.
- Treat archive/reference files as history unless a current index explicitly promotes them.

## L0-L5 Index Routing

| Layer | Purpose | Current entry |
| --- | --- | --- |
| L0 | Machine/file/function location. | `.cursor/rules/auto_index/INDEX.md` and `rg --files` |
| L1 | Active workspace and waiting items. | Project-local `work_items/active/` directories |
| L2 | Current formal rules and decisions. | `AGENTS.md`, `README.md`, `docs/README.md` |
| L3 | Topic landing indexes. | `docs/systems/world-step-movement-repo-landing-index.md`, `docs/theory/mcsk/README.md`, `docs/research/story-generation/README.md` |
| L4 | Archive/reference history. | Explicit `archive/`, `work_items/archive/`, and status-marked historical evidence |
| L5 | Decision/change reasons and hidden coupling. | REQ progress/archive logs and `.cursor/rules/process_insights/` |

## Archive / Reference Areas

| Path | Layer | Usage limit |
| --- | --- | --- |
| `prototype/mcsk_game_ui/archive/observer_v1/` | L4 | Frozen historical observer; do not turn it into the new game shell. |
| `prototype/mcsk_game_ui/work_items/archive/` | L4 | Completed UI work-item history. |
| `experiments/mcsk_v0_pilot_05_readiness/work_items/archive/` | L4 | Completed experimental-governance work items. |
| `docs/theory/mcsk/runs/` | L3/L4 | Evidence records; use each document’s explicit status and never rewrite historical verdicts. |
