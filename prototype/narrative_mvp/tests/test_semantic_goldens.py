"""Semantic golden regression checks deliberately exclude rendered prose."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


PROTOTYPE_ROOT = Path(__file__).resolve().parents[1]
TOOLS_ROOT = PROTOTYPE_ROOT / "tools"
for path in (PROTOTYPE_ROOT, TOOLS_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from _common import (  # noqa: E402
    canonical_json_bytes,
    generate_fixture,
    golden_path,
    load_default_pattern_pack,
    load_fixtures,
    load_json,
    semantic_projection,
)


class SemanticGoldenTests(unittest.TestCase):
    def test_all_fixture_semantics_match_reviewable_goldens(self) -> None:
        pack = load_default_pattern_pack()
        for fixture in load_fixtures():
            with self.subTest(fixture=fixture["fixture_id"]):
                path = golden_path(fixture)
                self.assertTrue(path.is_file(), f"missing semantic golden: {path}")
                actual = semantic_projection(
                    fixture, generate_fixture(fixture, pattern_pack=pack)
                )
                expected = load_json(path)
                self.assertEqual(
                    canonical_json_bytes(expected), canonical_json_bytes(actual)
                )


if __name__ == "__main__":
    unittest.main()

