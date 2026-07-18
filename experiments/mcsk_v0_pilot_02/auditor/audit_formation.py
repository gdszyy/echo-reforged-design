"""Read-only independent audit of the committed DH-PILOT-02 F checkpoint."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from .independent import AuditFailure, audit_formation_archive


sys.dont_write_bytecode = True
REPO_ROOT = Path(__file__).resolve().parents[3]
EXPERIMENT_ROOT = REPO_ROOT / "experiments/mcsk_v0_pilot_02"
DEFAULT_MANIFEST = EXPERIMENT_ROOT / "frozen/dh-pilot-02-v1.json"


def _print_json(value: Any, *, stream: Any = sys.stdout) -> None:
    print(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False),
        file=stream,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--experiment-root", type=Path, default=EXPERIMENT_ROOT)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = audit_formation_archive(
            manifest_path=args.manifest.resolve(),
            experiment_root=args.experiment_root.resolve(),
            repo_root=args.repo_root.resolve(),
        )
        _print_json(result)
        return 0
    except (AuditFailure, OSError, ValueError) as exc:
        failure = (
            exc.as_dict()
            if isinstance(exc, AuditFailure)
            else {
                "code": type(exc).__name__,
                "stage": "io",
                "message": str(exc),
                "evidence": None,
            }
        )
        _print_json(
            {
                "status": "FAIL",
                "mode": "F_ONLY_READ_ONLY",
                "archive_validation_verdict": "FAIL",
                "failure": failure,
            },
            stream=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
