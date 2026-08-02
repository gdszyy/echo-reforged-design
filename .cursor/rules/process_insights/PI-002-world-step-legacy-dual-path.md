---
id: "PI-002"
version: "v1.0"
last_updated: "2026-07-29"
author: "Codex"
related_modules: ["prototype/mcsk_ecosystem"]
status: "active"
---

# PI-002: Legacy tick and opt-in World Step are intentionally dual semantics

## Summary

`config-v1/v2` use the historical single-actor tick path. Only `config-v3 + runtime_mode=world_step_v1` enables the shared-snapshot World Step path. The difference is an explicit compatibility boundary, not unfinished automatic migration.

## Pitfalls

- Adding a default runtime mode to v1/v2 silently changes historical meaning.
- Reusing legacy `CivilizationRuntime.decide()` or `elapse()` in v3 creates a second clock.
- Sequentially invoking legacy actor turns in v3 lets later actors observe same-step results.
- Treating `world_step_resolved` as crash-atomic commit overstates the current implementation.

## Correct Procedure

- Keep v1/v2 golden journal and replay tests byte-exact.
- Fail closed before event writes for illegal config/mode or v3 legacy clock entry.
- Preserve prepare, attempts, single resolve, settlements, facts, and lifecycle barriers.
- Add new v3 event shapes explicitly; never infer event version from accidental field absence.
- Re-run replay, restore/continuation, actor-order perturbation, and experiment verification after semantic changes.
