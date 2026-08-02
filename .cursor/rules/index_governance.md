---
description: "Status-driven L0-L5 index governance and generated code-index rules"
globs: ["AGENTS.md", "README.md", "docs/**/*.md", "prototype/**/work_items/**/*.md", ".cursor/rules/**/*.md"]
---

# Index Governance

Status: `GOVERNANCE_STANDARD / CURRENT`

Indexes route current knowledge; they are not raw file lists.

## Content Status

| Status | Default placement |
| --- | --- |
| `Draft / R0` | L1 workspace |
| `R1 / Review Input` | L1 or an L3 review section |
| `R2 / Decision Package` | L3, or L2 only with `NOT_R3`, blockers, and exit conditions |
| `R3 / Implementation Ready` | L2 current index plus an active implementation REQ |
| `R4 / Acceptance Evidence` | L2 current index or archive acceptance |
| `Done / Current` | L2 or L3 current section |
| `Governance Standard` | L2 |
| `Waiting External Evidence` | L1 |
| `Superseded / Obsolete` | L4 with successor or tombstone |
| `Reference Only` | L3 reference section or L4 |

## Repository Routes

- L0: `.cursor/rules/auto_index/**` and `rg`; location only.
- L1: `prototype/*/work_items/active/` and experiment-local active work items.
- L2: `AGENTS.md`, `README.md`, and `docs/README.md`.
- L3: topic READMEs, current system specifications, and implementation plans.
- L4: explicit archive directories, archived work items, and status-marked historical evidence.
- L5: REQ decision logs and `.cursor/rules/process_insights/**`.

## Promotion Gates

Promote only when status, owner, evidence, scope, successor, and exit-condition gates pass. Demote when content is superseded, stale, under-evidenced, invalidated, too large for an entry point, or reference-only. Never silently delete a historical route: add a successor, reason, or tombstone.

## Generated Code Index

- `.cursor/rules/auto_index/**` is 100% machine-generated and must never be patched manually.
- Generate it with the repository-local `scripts/generate_code_index.py`. It preserves the bundled CLI shape while using Python AST ranges and native `# @section` comments.
- Files over 2,000 lines require stable `@section` markers before further source modification.
- Use single-file updates during development and a full scan for phase closure.
- Verify the generated `INDEX.md`, each affected per-file index, `_meta.json`, and the absence of unresolved physical-blocker warnings.

## Staging

Group review/staging by topic: governance entries, source/runtime, tests, durable docs, generated indexes, and regenerated experiment evidence. Do not use broad `git add -A` for index governance.
