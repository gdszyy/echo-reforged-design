---
id: "PI-001"
version: "v1.1"
last_updated: "2026-08-03"
author: "Codex"
related_modules: ["prototype/mcsk_ecosystem", "prototype/mcsk_game_ui/fixed_scene_v1", "experiments"]
status: "active"
---

# PI-001: Simulator source changes invalidate current experiment code hashes

## Summary

E01–E15 manifests bind a hash of simulator code inputs plus selected fixed-scene UI source, tests, and browser receipts. A source or receipt change can leave every old archive internally valid while making it non-current for the new code.

## Pitfall

Passing unit tests or an old archive verifier does not mean the archive represents the current implementation. Partial experiment runs can also replace the current result index with only the selected batch. A public browser receipt written after rebuilding E01–E15 immediately makes that rebuild stale.

## Correct Procedure

1. Finish the phase’s source and test changes.
2. Freeze any final desktop/mobile browser receipt without storing credentials or live bearer capabilities.
3. Run `python -B prototype/mcsk_ecosystem/run.py verify quick`.
4. Rebuild all experiments in one command: `python -B prototype/mcsk_ecosystem/run.py experiments --all`.
5. Run `python -B prototype/mcsk_ecosystem/run.py experiments status`.
6. Record the new code hash and experiment index hash in the active REQ.

Do not rewrite historical verdicts. A rebuild creates current evidence for the new code; it does not retroactively change older evidence.
