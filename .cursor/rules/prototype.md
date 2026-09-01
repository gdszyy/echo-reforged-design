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
- Published config-v3 fixed-scene UI: `prototype/mcsk_game_ui/fixed_scene_v1/README.md`
- Local eight-resident game-read-v2 reference UI: `prototype/mcsk_game_ui/fixed_scene_v2/README.md`
- Active resident-agency decision/history backlog: `prototype/mcsk_ecosystem/work_items/active/REQ-20260804-resident-agency-system.md`
- Resident-agency formal product/system contract and evidence appendices: `docs/systems/resident-agency-system-diagnosis.md`
- Resident-agency symbolic-meaning/ritual/order supporting evidence: `docs/systems/symbolic-meaning-ritual-order-evidence.md`
- Resident-agency contract-aligned roadmap and Goal prompt pack: `docs/systems/resident-agency-system-roadmap.md`
- Resident-agency Packet 2 foundation contract: `docs/systems/resident-action-state-event-foundation.md`
- Resident-agency Packet 3A body-homeostasis contract: `docs/systems/resident-body-homeostasis-foundation.md`
- Resident-agency Packet 3B minimal ecology/resource contract: `docs/systems/resident-ecology-resource-foundation.md`
- Resident-agency Packet 4A Need/Goal/contextual-selector contract: `docs/systems/resident-need-goal-selector-foundation.md`
- Resident-agency Packet 4B adult-prior/initial-rule contract: `docs/systems/resident-adult-personality-rule-foundation.md`
- Resident-agency Packet 5 learning/source/lifecycle contract: `docs/systems/resident-learning-rule-lifecycle-foundation.md`
- Resident-agency Packet 6 relation/care contract and read draft: `docs/systems/resident-relation-care-foundation.md`
- Resident-agency Packet 7A threat/contact/coercion reference: `docs/systems/resident-threat-violence-foundation.md`
- Resident-agency Packet 7B proposal/participation/certificate reference: `docs/systems/resident-coordination-ritual-evidence-foundation.md`
- Resident-agency parent v13 integration contract: `docs/systems/resident-agency-parent-integration.md`
- Resident-agency Packet 8/M8-v2 local game-read-v2 integration: `docs/systems/resident-game-read-v2-integration.md`
- Archived live mining-world publication record: `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-live-mining-world.md`
- Archived semantic mining-world publication record: `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-semantic-mining-world.md`
- Archived visual game-stage record: `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-visual-game-stage.md`
- Archived GitHub/Railway publication record: `prototype/mcsk_game_ui/work_items/archive/REQ-20260803-github-railway-publish.md`
- Archived implementation record: `prototype/mcsk_ecosystem/work_items/archive/REQ-20260729-world-step-movement-kernel.md`
- Product contract: `docs/systems/scene-node-world-step-movement.md`
- Technical plan: `docs/systems/world-step-movement-kernel-implementation-plan.md`
- Code navigation: `.cursor/rules/auto_index/INDEX.md`

## Runtime Boundaries

- `config-v1/v2` remain legacy and byte-exact.
- `config-v3 + runtime_mode=world_step_v1` remains the only published live World Step path and the only path consumed by `mcsk-game-read-v1`.
- Opt-in `config-v4 + state-v4 + event-v2` is a Packet 2 `FOUNDATION_ONLY` reference path: it may initialize, replay, restore a verified step-zero snapshot and serve the internal evidence projection, but any positive-tick advance must fail before writing. It has no service/server/UI route and is not a fallback replacement for v3.
- Opt-in `config-v5 + state-v5 + event-v3` is a Packet 3A `M3A_REFERENCE_ONLY` path. It advances only explicit calibration/holdout fixture scripts, settles independent body transitions after all World Step primary facts, and has no game-read/service/UI route or product-accepted parameters. It must not be used as an M4 selector or downcast to v4/v3.
- Opt-in `config-v6 + state-v6 + event-v4` is a Packet 3B `M3B_REFERENCE_ONLY` path. It composes the frozen M3A body contract with an independent calibration/holdout ecology registry for explicit location exposure/capacity, finite sources, reachable gathering, route-carried inventory, recipes, deterministic activity risk and explicit loss. It has no game-read/service/UI route, no regeneration/full weather/season/crop state and no product-accepted parameters. It must not be used as an M4 selector or downcast to older versions.
- Opt-in `config-v7 + state-v7 + event-v5` is a Packet 4A `M4A_REFERENCE_ONLY` path. It composes frozen M3A/M3B facts with actor-private Need/Goal/knowledge/feasibility/comparison state and an internal signature-only player-choice seam. It has no public game-read/service/UI route, personality, learning, relationship/social mechanisms or product-accepted parameters. It must not be downcast to older versions or used to authorize M4B.
- Opt-in `config-v8 + state-v8 + event-v6` is a Packet 4B `M4B_REFERENCE_ONLY` path. It composes frozen M4A with explicit capable-adult six-responsibility priors and four-source initial RuleSeeds. Personality can modulate only estimates, thresholds, salience, persistence and frozen update gates; it cannot create or select actions. Dependents receive no adult seeds. It has no public game-read/service/UI route, result learning, relationship, violence, group mechanisms or product-accepted parameters. It must not be downcast to older versions or used to authorize M5.
- Opt-in `config-v9 + state-v9 + event-v7` is a Packet 5 `M5_REFERENCE_ONLY` path. It imports v8 RuleSeeds through explicit private events and allows only an actor's settled outcomes, locally visible demonstrations and currently accessible sourced records to form or revise actor-private rules/beliefs. Shared roots do not count as independent evidence; lifecycle history is append-only; learned candidates remain subject to frozen M4A feasibility and ordinary settlement. It has no public game-read/service/UI route, relationship, ritual coordination, religion, violence, leadership, group mechanisms or product-accepted parameters. It must not be downcast to older versions or used to authorize M6.
- Opt-in `config-v10 + state-v10 + event-v8` is a Packet 6 `M6_REFERENCE_ONLY` path. It adds source-bound actor-private directed/domain relation edges and costed care/request/resource-cooperation/nonviolent-avoid adapters while preserving frozen M4A comparison and authoritative settlement. Reputation is audience-scoped read-only inference; no universal relation/reputation state, M7A/M7B mechanism or product-accepted parameter exists.
- Opt-in `config-v11 + state-v11 + event-v9` is the standalone M7A reference: private threat intent/interpretation/attribution stays separated from ordinary attempt, public contact, M3 body exposure and later independent resource settlement. Opt-in `config-v12 + state-v12 + event-v10` is the standalone M7B reference: person-authored proposal/response/participation/affiliation events support read-only certificates but no group actor or authority state. Neither lineage may be downcast.
- Opt-in `config-v13 + state-v13 + event-v11` is the parent integrated reference. It content-binds exact v11/v12 source contracts and permits only public settled contact/response visible to the M7B owner through `mcsk-m7a-to-m7b-evidence-adapter-v1`; private/old/unversioned/cross-owner inputs fail closed and `authorization_effect=none`.
- Packet 8 preserves legacy config-v10/M8-v1 and adds M8-v2 for the parent lineage. Exact public/self/audit serializers bind view, actor scope, authorization, source and all four M8 pack refs before constructing payloads. Only the named v2 step route may advance one ordinary v13 World Step; UI state, adapters, certificates and recognizers have no write authority. This path is local reference/evaluation only and does not authorize 72 residents, Railway, public deployment, production identity mapping, Godot production, group/leadership authority, religion/sacred state or parameter promotion.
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

Run `verify full` before freezing a new game read API. Regenerate the code index after indexed source changes. A local reference game-UI Stop requires desktop/mobile browser evidence in the active REQ; public deployment or production closure additionally requires its own authorization and archived REQ.

## Parallel Work

The resident-agency contract on branch `codex/REQ-20260804-resident-agency-system` remains `REVIEWABLE`: D1-D8 are recorded and compressed into R1-R4. M2 remains `FOUNDATION_ONLY`; M3A—M6 remain separate calibration/holdout references; M7A-v11 and M7B-v12 remain separately testable; parent v13 + M8-v2 remains a local integrated reference. The nine acceptance-remediation issues are closed inside the named parent `CALIBRATION_ONLY` overlay: an independent eight-resident run reached absolute Step 100 with 8/8 alive and all 26 Owner-preregistered checks PASS, and the final history-preserving independent clone passed `verify full` 22/22. The earlier Step 0—35 all-dead trace remains only historical first-error evidence. Holdout was not read or executed, fresh desktop/mobile diagnostics evidence remains `PROVISIONAL`, and the M7 mechanisms and tuned values are not product-accepted parameters or production authorization. D8 keeps authoritative world facts naturalistic; supernatural content is actor belief/public claim/read-only inference, and religion/sacred/ritual/legitimacy/order labels have no world-write authority. Preserve frozen fixtures, historical evidence and legacy semantics; the published live path remains config-v3, legacy M8-v1 remains a regression layer, and v13/fixed_scene_v2 remains local evidence only. No 72 residents, Railway, Godot, production, group/leadership authority or parameter promotion is authorized.
