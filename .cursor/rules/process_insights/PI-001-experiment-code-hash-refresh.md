---
id: "PI-001"
version: "v1.0"
last_updated: "2026-07-29"
author: "Codex"
related_modules: ["prototype/mcsk_ecosystem", "experiments"]
status: "active"
---

# PI-001: Simulator source changes invalidate current experiment code hashes

## Summary

E01–E15 manifests bind a hash of simulator code inputs. A source change can leave every old archive internally valid while making it non-current for the new code.

## Pitfall

Passing unit tests or an old archive verifier does not mean the archive represents the current implementation. Partial experiment runs can also replace the current result index with only the selected batch.

## Correct Procedure

1. Finish the phase’s source and test changes.
2. Run `python -B prototype/mcsk_ecosystem/run.py verify quick`.
3. Rebuild all experiments in one command: `python -B prototype/mcsk_ecosystem/run.py experiments --all`.
4. Run `python -B prototype/mcsk_ecosystem/run.py experiments status`.
5. Record the new code hash and experiment index hash in the active REQ.

Do not rewrite historical verdicts. A rebuild creates current evidence for the new code; it does not retroactively change older evidence.
