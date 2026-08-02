---
id: "PI-003"
version: "v1.0"
last_updated: "2026-07-29"
author: "Codex"
related_modules: ["repository governance", "prototype/mcsk_ecosystem"]
status: "active"
---

# PI-003: Python code indexes require AST ranges and native comment markers

## Summary

The bundled code-indexer recognizes only `// @section` and estimates Python function ranges using the next regex-matched definition. That misses native `# @section`, multiline signatures, and real nesting boundaries.

## Pitfalls

- Correct Python markers can be reported as zero sections.
- A nested `def` can truncate its outer function’s apparent range.
- A class body can be mislabeled as a giant function.
- Bundled single-file runs can leave the summary inconsistent with the full repository scan.

## Correct Procedure

Use the repository-local generator:

```text
python -B scripts/generate_code_index.py . --src-dirs prototype/mcsk_ecosystem scripts
```

It uses Python AST `end_lineno`, recognizes tokenized `# @section` comments, excludes classes from giant-callable counts, and keeps single-file updates from replacing `INDEX.md`. At phase closure, always run a full scan and inspect `_meta.json` plus the summary warning count.
