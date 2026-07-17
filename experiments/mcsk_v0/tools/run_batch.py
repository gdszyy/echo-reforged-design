#!/usr/bin/env python3
"""Run one frozen MCSK V0 batch without overwriting evidence."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EXPERIMENT_ROOT.parents[1]
if str(EXPERIMENT_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT_ROOT))

from mcsk_v0.batch import (  # noqa: E402
    run_e4_batch,
    run_f_batch,
    run_r_batch,
    validate_negative_manifest,
    verify_frozen_files,
)
from mcsk_v0.contracts import read_json  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--batch", required=True, choices=("F", "R", "E4"))
    args = parser.parse_args()
    manifest_path = Path(args.manifest).resolve()
    canonical_manifest = (EXPERIMENT_ROOT / "frozen/dh-pilot-01-v1.json").resolve()
    if manifest_path != canonical_manifest:
        raise SystemExit("formal batches require the canonical frozen DH-PILOT-01-v1 manifest")
    manifest = read_json(manifest_path)
    verify_frozen_files(manifest, REPO_ROOT)
    negative_path = (REPO_ROOT / str(manifest["negative_manifest"])).resolve()
    canonical_negative = (EXPERIMENT_ROOT / "frozen/negative-gates-v1.json").resolve()
    if negative_path != canonical_negative:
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
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
