#!/usr/bin/env python3
"""Validate schemas, PatternPacks, fixtures, and generated public contracts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from _common import (
    PACK_ROOT,
    SCHEMA_ROOT,
    generate_fixture,
    load_default_pattern_pack,
    load_fixtures,
    load_json,
)
from narrative_mvp import validate_instance, validate_pattern_pack


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", required=True)
    return parser


def _schema_definition_errors(path: Path, schema: Any) -> list[str]:
    if not isinstance(schema, dict):
        return [f"{path.name}: schema root must be an object"]
    errors: list[str] = []
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        errors.append(f"{path.name}: unexpected or missing $schema")
    for key in ("$id", "title", "type"):
        if key not in schema:
            errors.append(f"{path.name}: missing {key}")
    return errors


def validate_all() -> dict[str, Any]:
    errors: list[str] = []
    schema_paths = sorted(SCHEMA_ROOT.glob("*.schema.json"))
    for path in schema_paths:
        errors.extend(_schema_definition_errors(path, load_json(path)))

    pack_paths = sorted(PACK_ROOT.glob("*.json"))
    packs: list[tuple[str, dict[str, Any]]] = []
    if pack_paths:
        packs.extend((path.name, load_json(path)) for path in pack_paths)
    else:
        packs.append(("bundled-default", load_default_pattern_pack()))
    for name, pack in packs:
        try:
            validate_pattern_pack(pack)
            validate_instance(pack, "pattern_pack.schema.json")
        except Exception as exc:
            errors.append(f"{name}: {exc}")

    default_pack = load_default_pattern_pack()
    fixtures = load_fixtures()
    generated_count = 0
    for fixture in fixtures:
        try:
            validate_instance(fixture["event_log"], "event_journal.schema.json")
            for event in fixture["event_log"]["events"]:
                validate_instance(event, "event_record.schema.json")
            generate_fixture(fixture, pattern_pack=default_pack)
            generated_count += 1
        except Exception as exc:
            errors.append(f"{fixture['fixture_id']}: {exc}")

    return {
        "ok": not errors,
        "schema_count": len(schema_paths),
        "pattern_pack_count": len(packs),
        "fixture_count": len(fixtures),
        "generated_contract_count": generated_count,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    build_parser().parse_args(argv)
    try:
        report = validate_all()
    except Exception as exc:
        report = {"ok": False, "errors": [str(exc)]}
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
