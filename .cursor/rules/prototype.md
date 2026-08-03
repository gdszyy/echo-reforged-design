---
description: "Social-simulator core and separate game-UI project boundaries, tests, and active work"
globs: ["prototype/**/*"]
---

# Prototype Module Rule

Status: `GOVERNANCE_STANDARD / CURRENT`

## Responsibility

- `prototype/mcsk_ecosystem/` owns authoritative state, deterministic decisions, conflict resolution, event contracts, replay, read services, experiments, and core tests.
- `prototype/mcsk_game_ui/` owns visual presentation and interaction. It consumes settled simulator facts and must not invent authoritative movement, ownership, speech delivery, or time.
- `prototype/mcsk_game_ui/archive/observer_v1/` is a frozen evidence observer, not the new fixed-scene game application.

## Current Entry Points

- Core: `prototype/mcsk_ecosystem/README.md`
- Game UI: `prototype/mcsk_game_ui/README.md`
- Current fixed-scene UI: `prototype/mcsk_game_ui/fixed_scene_v1/README.md`
- Active live mining-world request: `prototype/mcsk_game_ui/work_items/active/REQ-20260803-live-mining-world.md`
- Archived semantic mining-world publication record: `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-semantic-mining-world.md`
- Archived visual game-stage record: `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-visual-game-stage.md`
- Archived GitHub/Railway publication record: `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-github-railway-publish.md`
- Archived implementation record: `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md`
- Product contract: `docs/systems/scene-node-world-step-movement.md`
- Technical plan: `docs/systems/world-step-movement-kernel-implementation-plan.md`
- Code navigation: `.cursor/rules/auto_index/INDEX.md`

## Runtime Boundaries

- `config-v1/v2` remain legacy and byte-exact.
- `config-v3 + runtime_mode=world_step_v1` is the only World Step path.
- R2 historically introduced the shared snapshot and centralized resolution; R3 added movement progress. Whole-step crash-atomic rollback remains unimplemented.
- R3/R4 movement remains graph/node based: no 2D coordinates, velocity vectors, collision bodies, navmesh, or per-frame sight.
- R4 `mcsk-game-read-v1` and `fixed_scene_v1` are connected to the frozen Python reference acceptance fixture and the separate seven-scene mining-world fixture; neither is the Godot production implementation.
- The public zero-argument factory uses `mcsk_ecosystem.live_session:create_live_mine_world_service`: each browser tab holds only a bearer session reference, while the server validates one `wait` or adjacent `move`, advances one authoritative World Step, and returns a receipt. Sessions are bounded, in-memory reference state, not authenticated multiplayer or cross-process persistence.
- UI state remains a read-only projection of each settled receipt. Animation, camera, emoji, and dialogue presentation cannot mutate simulator truth.

## Verification

Run focused unit tests while developing. Before phase closure:

```text
python -B prototype/mcsk_ecosystem/run.py verify quick
python -B prototype/mcsk_ecosystem/run.py verify full
python -B prototype/mcsk_ecosystem/run.py experiments --all
python -B prototype/mcsk_ecosystem/run.py experiments status
```

Run `verify full` before freezing a new public game read API. Regenerate the code index after indexed source changes. A public game-UI closure also requires desktop/mobile browser evidence and an archived REQ.

## Parallel Work

The live mining-world workstream uses branch `codex/REQ-20260803-live-mining-world` and is in M6 publication after Railway browser acceptance and current M5 evidence. Parallel agents must own disjoint files, preserve the frozen fixtures and legacy semantics, and leave GitHub `main` publication, final Railway confirmation, and archival to the parent workstream.
