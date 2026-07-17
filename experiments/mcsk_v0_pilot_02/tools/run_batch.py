#!/usr/bin/env python3
"""Run one canonical frozen DH-PILOT-02 batch without overwriting evidence."""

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

from mcsk_v0_pilot_02.batch import (  # noqa: E402
    run_e4_batch,
    run_f_batch,
    run_r_batch,
    validate_negative_manifest,
    verify_frozen_files,
)
from mcsk_v0_pilot_02.contracts import read_json  # noqa: E402


CANONICAL_MANIFEST = (EXPERIMENT_ROOT / "frozen/dh-pilot-02-v1.json").resolve()
CANONICAL_NEGATIVE = (EXPERIMENT_ROOT / "frozen/negative-gates-v2.json").resolve()


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--batch", required=True, choices=("F", "R", "E4"))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    manifest_path = Path(args.manifest).resolve()
    if manifest_path != CANONICAL_MANIFEST:
        raise SystemExit("formal batches require the canonical frozen DH-PILOT-02-v1 manifest")
    if manifest_path.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
        raise SystemExit("formal manifest must remain read-only")
    manifest = read_json(manifest_path)
    verify_frozen_files(manifest, REPO_ROOT)
    negative_path = (REPO_ROOT / str(manifest.get("negative_manifest", ""))).resolve()
    if negative_path != CANONICAL_NEGATIVE:
        raise SystemExit("negative manifest binding does not resolve to the canonical frozen path")
    negative_manifest = read_json(negative_path)
    validate_negative_manifest(manifest, negative_manifest)

    if args.batch == "F":
        summary = run_f_batch(manifest=manifest, experiment_root=EXPERIMENT_ROOT)
    elif args.batch == "R":
        summary = run_r_batch(manifest=manifest, experiment_root=EXPERIMENT_ROOT)
    else:
        summary = run_e4_batch(
            manifest=manifest,
            negative_manifest=negative_manifest,
            experiment_root=EXPERIMENT_ROOT,
        )
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
