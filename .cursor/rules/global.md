---
description: "Echo Reforged architecture, safety, evidence boundaries, and repository-wide collaboration rules"
globs: ["**/*"]
---

# Global Rule

Status: `GOVERNANCE_STANDARD / CURRENT`

## Architecture Summary

The repository has four evidence layers:

1. `docs/` defines product rules, design intent, theory, and interpretation.
2. `experiments/` qualifies or falsifies scoped MCSK/Pilot claims.
3. `prototype/mcsk_ecosystem/` is the deterministic Python reference simulator.
4. `prototype/mcsk_game_ui/` is a separate presentation project; its archived observer is read-only history.

Never report a target specification as implemented, an experiment as production, or a UI projection as simulator truth.

## Repository-Wide Safety

1. Preserve dirty and untracked owner/parallel-agent work.
2. Do not hand-edit generated indexes or generated experiment manifests.
3. Do not change historical experiment verdicts to match newer code.
4. Keep legacy and opt-in runtime semantics explicit; no silent migration.
5. Do not include credentials, private keys, tokens, production secrets, or private contract material.
6. Use narrow file ownership for parallel agents; central runtime files have one writer at a time.

## Change Workflow

1. Read the current REQ and the affected module rule.
2. Record scope or semantic changes in the REQ before claiming completion.
3. Add or update focused tests, then run the project’s quick verification.
4. If code-hash inputs changed, rebuild and verify E01–E15 before calling archives current.
5. Regenerate the code index after changing indexed source files.
6. Update durable system docs when architecture, contracts, state, or public behavior changes.
7. Report remaining limits explicitly; do not infer Godot production status from the reference implementation.

## Live Documentation Contract

Architecture, APIs, business rules, replay semantics, experiment interpretation, and module ownership must be updated in the same workstream as the code change. Temporary process notes belong in a scoped temp directory; durable decisions belong in the active REQ, system specification, implementation plan, or process insight.
