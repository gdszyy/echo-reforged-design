---
description: "Experiment qualification, evidence preservation, and MCSK/Pilot archive rules"
globs: ["experiments/**/*", "docs/theory/mcsk/runs/**/*"]
---

# Experiments Module Rule

Status: `GOVERNANCE_STANDARD / CURRENT`

## Responsibility

`experiments/` contains reproducible claim qualification, independent validators, reference runtime design, and archived work items. It does not establish Godot production status or silently upgrade historical evidence.

## Current Entry Points

- Repository-level state: `README.md`
- MCSK evidence map: `docs/theory/mcsk/README.md`
- Pilot05 M target: `docs/theory/mcsk/runs/v0-dh-pilot-05-m-target.md`
- Reference runtime design: `experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/README.md`

## Rules And Boundaries

- Preserve frozen inputs, hashes, validator outputs, and historical verdict wording.
- A newer implementation may invalidate “current code hash” status; it does not rewrite what an older run proved.
- Distinguish `PASS` of archive integrity, validator correctness, reference-system design, and empirical claims.
- Do not call an internal reproducible archive independently time-anchored evidence unless the archive explicitly establishes that.
- Record code-hash and index-hash changes in the active implementation REQ when simulator source changes require rebuilding E01–E15.
- Generated experiment artifacts are updated by the experiment runner, not manual edits.
