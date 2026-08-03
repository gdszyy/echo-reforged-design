# Documentation Entry

Status: `CURRENT / L2`

This page routes current Echo Reforged product rules, implementation work, theory, and historical evidence. A document’s explicit status and evidence boundary take precedence over its directory name.

## Current Implementation Work

| Topic | Status | Product truth | Implementation truth |
| --- | --- | --- | --- |
| Live mining-world session | Implementing; M4 Railway browser accepted, M5 evidence current, M6 publication | [Live session contract](systems/live-mining-world-session.md) | [Active REQ](../prototype/mcsk_game_ui/work_items/active/REQ-20260803-live-mining-world.md) and [live browser receipt](../prototype/mcsk_game_ui/fixed_scene_v1/browser_receipts/LIVE_MINING_WORLD_20260803.json) |
| Scene nodes, World Step, and movement | R4 acceptance complete; REQ archived | [Topic landing index](systems/world-step-movement-repo-landing-index.md) and [scene-node specification](systems/scene-node-world-step-movement.md) | [Implementation plan](systems/world-step-movement-kernel-implementation-plan.md) and [archived REQ](../prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md) |
| Social simulator | Deterministic Python reference implementation | System rules and MCSK theory below | [MCSK ecosystem README](../prototype/mcsk_ecosystem/README.md) |
| Game presentation | Separate project; fixed-scene reference UI connected | Scene-node specification | [MCSK Game UI README](../prototype/mcsk_game_ui/README.md) and [R4 browser receipt](../prototype/mcsk_game_ui/fixed_scene_v1/browser_receipts/R4.json) |

## Current Theory And Evidence Routes

- [Minimum Complete Society Kernel](theory/minimum-complete-society-kernel.md): current P0 working theory; use its version and evidence limits.
- [MCSK evidence map](theory/mcsk/README.md): K0–K5, owner decisions, Pilot runs, and current evidence status.
- [Social-emergence framework](theory/social-emergence-simulation-framework.md): broader research map, not a competing implementation baseline.
- [Story-generation research](research/story-generation/README.md): sources, permission boundaries, ontology, coverage, and risks.

## Other Design Domains

- `systems/`: combat, build, techniques, world integration, and the current scene/movement contract.
- `world/`: world setting and world-system design.
- `narrative/`: progression, cultivation, and evidence-bound story generation.
- `research/`: scoped research packages and source ledgers.

## Status Rules

- `REVIEWABLE` or `R3` means actionable specification, not completed production code.
- `R4` means acceptance evidence exists for the named implementation slice; it is not automatically production evidence.
- `PARTIALLY IMPLEMENTED` must name the implemented and missing slices.
- Experiment or validator `PASS` proves only the named scope.
- Historical run records and archived work items are not silently promoted to current rules.
- Godot production remains `NOT IMPLEMENTED` unless a current production record says otherwise.
