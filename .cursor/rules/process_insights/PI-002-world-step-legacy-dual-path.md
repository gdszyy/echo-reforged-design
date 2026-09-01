---
id: "PI-002"
version: "v1.2"
last_updated: "2026-08-04"
author: "Codex"
related_modules: ["prototype/mcsk_ecosystem"]
status: "active"
---

# PI-002: Legacy tick and opt-in World Step are intentionally dual semantics

## Summary

`config-v1/v2` use the historical single-actor tick path. `config-v3 + runtime_mode=world_step_v1` enables the original shared-snapshot World Step path; config-v4 freezes the resident-action foundation at step zero; config-v5 keeps the same World Step barriers while opting into Packet 3A body settlement. These are explicit compatibility boundaries, not an automatic migration ladder.

## Pitfalls

- Adding a default runtime mode to v1/v2 silently changes historical meaning.
- Reusing legacy `CivilizationRuntime.decide()` or `elapse()` in v3 creates a second clock.
- Treating v3 `actor_profile_seeded` facts as evidence that World Step selection uses personality. Bootstrap records the legacy profile, but `_WorldStepCivilizationGuard` blocks legacy `decide/elapse`, and the core World Step candidate selector does not read that profile.
- Treating legacy practice fragments, stances or response expectations as live resident agency. They remain valuable cue-driven experiment evidence but are not automatically connected to the v3 all-actor selector.
- Sequentially invoking legacy actor turns in v3 lets later actors observe same-step results.
- Treating `world_step_resolved` as crash-atomic commit overstates the current implementation.
- Applying config-v5 body transitions before all primary action facts makes resident order observable and breaks the M3A parent contract.
- Treating config-v5 calibration/holdout parameters as accepted product values crosses D7 A even when every fixture passes.

## Correct Procedure

- Keep v1/v2 golden journal and replay tests byte-exact.
- Fail closed before event writes for illegal config/mode or v3 legacy clock entry.
- Preserve prepare, attempts, single resolve, settlements, all primary facts, then independent body transitions/deaths; never settle one resident's body while another resident's primary fact is still pending.
- Add new v3 event shapes explicitly; never infer event version from accidental field absence.
- Keep config-v4 zero-write and opt into config-v5/event-v3 for M3A; do not retrofit body behavior into v4 or downcast v5 archives.
- For every new personality, memory or relationship state, require a direct candidate/selection contribution test in the intended runtime mode; state presence alone is not behavioral evidence.
- Re-run replay, restore/continuation, actor-order perturbation, and experiment verification after semantic changes.

## Capability Consequence

The config-v3 live eight-resident world uses core threshold-driven candidates and deterministic priority bands. Config-v5 replaces that candidate source with a fixture-bound M3A operation driver and consumes body capability only for authorized feasibility checks; it still does not implement general goals or a selector. Legacy personality/practice experiments cannot be cited as proof that residents differ in goals, social preferences or learned policies until an explicit, tested later integration exists.
