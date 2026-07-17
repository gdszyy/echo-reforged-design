#!/usr/bin/env python3
"""Replay fixtures, assert byte determinism, and compare semantic goldens."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from _common import (
    GOLDEN_ROOT,
    assert_byte_determinism,
    canonical_json_bytes,
    golden_path,
    load_default_pattern_pack,
    load_fixtures,
    load_json,
    semantic_projection,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--all", action="store_true", help="replay all fixtures")
    selection.add_argument("--fixture", action="append", dest="fixtures")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--assert-golden", action="store_true")
    parser.add_argument(
        "--write-golden",
        action="store_true",
        help="write prose-free semantic projections (development only)",
    )
    return parser


def replay(
    *,
    names: list[str] | None,
    runs: int,
    assert_golden: bool,
    write_golden: bool,
) -> dict[str, object]:
    if runs < 1:
        raise ValueError("--runs must be at least 1")
    pack = load_default_pattern_pack()
    fixtures = load_fixtures(names)
    records: list[dict[str, object]] = []
    if write_golden:
        GOLDEN_ROOT.mkdir(parents=True, exist_ok=True)

    for fixture in fixtures:
        result, result_hash = assert_byte_determinism(fixture, pack, runs)
        projection = semantic_projection(fixture, result)
        path = golden_path(fixture)
        if write_golden:
            path.write_bytes(canonical_json_bytes(projection) + b"\n")
        if assert_golden:
            if not path.is_file():
                raise AssertionError(f"missing semantic golden: {path}")
            expected = load_json(path)
            if canonical_json_bytes(projection) != canonical_json_bytes(expected):
                raise AssertionError(
                    f"semantic golden mismatch for {fixture['fixture_id']}: {path}"
                )
        records.append(
            {
                "fixture_id": fixture["fixture_id"],
                "runs": runs,
                "byte_deterministic": True,
                "result_sha256": result_hash,
                "golden_checked": assert_golden,
                "golden_path": str(path.relative_to(path.parents[2])),
            }
        )
    return {"ok": True, "fixture_count": len(records), "fixtures": records}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = replay(
            names=None if args.all else args.fixtures,
            runs=args.runs,
            assert_golden=args.assert_golden,
            write_golden=args.write_golden,
        )
    except Exception as exc:  # CLI boundary: emit one stable failure object.
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

