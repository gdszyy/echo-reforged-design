#!/usr/bin/env python3
"""Run the independent E5 audit and atomically write all acceptance artifacts."""

from __future__ import annotations

import argparse
import json
import stat
import sys
from pathlib import Path
from typing import Sequence


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EXPERIMENT_ROOT.parents[1]
if str(EXPERIMENT_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT_ROOT))

from auditor import (  # noqa: E402
    ARTIFACT_NAMES,
    AuditFailure,
    audit_archive,
    build_e5_artifacts,
    write_artifacts_once,
)
from tools.e5_integrity import (  # noqa: E402
    E5IntegrityError,
    require_no_recovery_state,
    require_results_inventory,
    validate_batch_summary_semantics,
)


CANONICAL_MANIFEST = (EXPERIMENT_ROOT / "frozen/dh-pilot-02-v1.json").resolve()
CANONICAL_RESULTS = (EXPERIMENT_ROOT / "results").resolve()
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output-dir", default=str(CANONICAL_RESULTS))
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--check-only",
        action="store_true",
        help="fully rebuild E5 in memory and keep the exact three-summary pre-write boundary",
    )
    mode.add_argument(
        "--write",
        action="store_true",
        help="write the eight E5 artifacts once after a separate successful check-only invocation",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    manifest_path = Path(args.manifest).resolve()
    output_dir = Path(args.output_dir).resolve()
    if manifest_path != CANONICAL_MANIFEST:
        raise SystemExit("E5 requires the canonical frozen DH-PILOT-02-v1 manifest")
    if output_dir != CANONICAL_RESULTS:
        raise SystemExit("formal E5 artifacts are fixed to the canonical results directory")
    try:
        if manifest_path.stat().st_mode & WRITE_MASK:
            raise E5IntegrityError("formal manifest must remain read-only during E5")
        require_no_recovery_state(EXPERIMENT_ROOT)
        require_results_inventory(EXPERIMENT_ROOT, ARTIFACT_NAMES, phase="PRE_E5")
        result = audit_archive(
            manifest_path=manifest_path,
            experiment_root=EXPERIMENT_ROOT,
            repo_root=REPO_ROOT,
        )
        summary_integrity = validate_batch_summary_semantics(result, EXPERIMENT_ROOT)
        artifacts = build_e5_artifacts(result)
        if args.write:
            write_artifacts_once(output_dir, artifacts)
            final_inventory = require_results_inventory(
                EXPERIMENT_ROOT,
                ARTIFACT_NAMES,
                phase="FINAL",
            )
        else:
            final_inventory = require_results_inventory(
                EXPERIMENT_ROOT,
                ARTIFACT_NAMES,
                phase="PRE_E5",
            )
        require_no_recovery_state(EXPERIMENT_ROOT)
    except (AuditFailure, E5IntegrityError, FileExistsError, OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL independent E5 audit: {exc}", file=sys.stderr)
        return 1
    acceptance = artifacts["codex-acceptance.json"]
    archive_verdict = str(acceptance.get("archive_completion_verdict"))
    mechanism_verdict = str(acceptance.get("mechanism_verdict"))
    print(
        json.dumps(
            {
                "status": archive_verdict,
                "mode": "WRITE_ONCE" if args.write else "CHECK_ONLY",
                "archive_completion_verdict": archive_verdict,
                "mechanism_verdict": mechanism_verdict,
                "artifacts": list(ARTIFACT_NAMES),
                "artifact_count": len(artifacts),
                "results_file_count": final_inventory["file_count"],
                "batch_summary_integrity": summary_integrity,
                "raw_log_count": acceptance.get("raw_log_count"),
                "codex_verdict": acceptance.get("codex_verdict"),
                "earliest_failure": acceptance.get("earliest_failure"),
                "earliest_limiting_point": acceptance.get("earliest_limiting_point"),
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if archive_verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
