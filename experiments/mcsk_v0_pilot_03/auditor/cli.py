"""Command-line entry point for the independent DH-PILOT-03 E5 audit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from .artifacts import build_e5_artifacts, write_artifacts_once
from .independent import AuditFailure, audit_archive, sha256_json


sys.dont_write_bytecode = True
REPO_ROOT = Path(__file__).resolve().parents[3]
EXPERIMENT_ROOT = REPO_ROOT / "experiments/mcsk_v0_pilot_03"
DEFAULT_MANIFEST = EXPERIMENT_ROOT / "frozen/dh-pilot-03-v1.json"
DEFAULT_OUTPUT = EXPERIMENT_ROOT / "results"


def _print_json(value: Any, *, stream: Any = sys.stdout) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False), file=stream)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--experiment-root", type=Path, default=EXPERIMENT_ROOT)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--write", action="store_true", help="write all eight artifacts once; otherwise audit in memory only")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = audit_archive(
            manifest_path=args.manifest.resolve(),
            experiment_root=args.experiment_root.resolve(),
            repo_root=args.repo_root.resolve(),
        )
        artifacts = build_e5_artifacts(result)
        if args.write:
            write_artifacts_once(args.output_dir.resolve(), artifacts)
        acceptance = artifacts["codex-acceptance.json"]
        response = {
            "status": "PASS" if acceptance["archive_completion_verdict"] == "PASS" else "FAIL",
            "mode": "WRITE_ONCE" if args.write else "CHECK_ONLY",
            "archive_completion_verdict": acceptance["archive_completion_verdict"],
            "mechanism_verdict": acceptance["mechanism_verdict"],
            "raw_log_count": acceptance["raw_log_count"],
            "artifact_count": len(artifacts),
            "artifact_payload_sha256": {name: sha256_json(value) for name, value in artifacts.items()},
            "output_dir": args.output_dir.resolve().as_posix() if args.write else None,
        }
        _print_json(response)
        return 0 if response["status"] == "PASS" else 1
    except (AuditFailure, FileExistsError, OSError, ValueError) as exc:
        failure = exc.as_dict() if isinstance(exc, AuditFailure) else {"code": type(exc).__name__, "stage": "io", "message": str(exc), "evidence": None}
        _print_json({"status": "FAIL", "mode": "WRITE_ONCE" if args.write else "CHECK_ONLY", "failure": failure}, stream=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
