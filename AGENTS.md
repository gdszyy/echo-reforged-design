# Echo Reforged Agent Entry

Status: `GOVERNANCE_STANDARD / CURRENT`

This is the L2 entry point for AI collaboration in `echo-reforged-design`. The repository contains design/theory, falsifiable experiments, a deterministic social-simulator reference implementation, and a separate game-facing UI project. Do not collapse those evidence levels into one “implemented” claim.

## Required Reading

1. Read `AGENTS.md`, `.cursor/rules/global.md`, and `.cursor/rules/index_governance.md`.
2. Read the rule for the area being changed:
   - experiments: `.cursor/rules/experiments.md`
   - simulator or game UI: `.cursor/rules/prototype.md`
3. For World Step or movement work, also read:
   - `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md`
   - `docs/systems/scene-node-world-step-movement.md`
   - `docs/systems/world-step-movement-kernel-implementation-plan.md`
4. Use `.cursor/rules/auto_index/INDEX.md` for code location and `.cursor/rules/process_insights/index.md` for hidden coupling.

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
| `REQ-20260803-live-mining-world` | `Implementing / M6; M4 Railway Browser Accepted; M5 Evidence Current` | `prototype/mcsk_game_ui/work_items/active/REQ-20260803-live-mining-world.md` |
| `REQ-20260803-semantic-mining-world` | `Done / Railway Published / Archived` | `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-semantic-mining-world.md` |
| `REQ-20260803-visual-game-stage` | `Done / Published / Archived` | `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-visual-game-stage.md` |
| `REQ-20260803-github-railway-publish` | `Done / Railway Published / Archived` | `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-github-railway-publish.md` |
| `REQ-20260729-world-step-movement-kernel` | `Done / R4 Accepted / Archived` | `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md` |

The active request has replaced the public frozen four-step presentation with an isolated live-session path in a browser-accepted Railway deployment; M5 evidence is current and M6 is publishing the exact closure to GitHub `main`. The deterministic seven-scene mine fixture and original R4 acceptance fixture remain regression evidence. The target remains a Python reference UI: it must not be silently promoted to Godot production, cross-process persistence, authenticated multiplayer, or the unimplemented 72-person K3 paper fixture.

## Safety Rules

- Preserve owner decisions, user changes, historical evidence, and legacy `config-v1/v2` semantics.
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
