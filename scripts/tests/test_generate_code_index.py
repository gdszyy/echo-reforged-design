from __future__ import annotations

import importlib.util
import json
import tempfile
import textwrap
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "generate_code_index.py"
SPEC = importlib.util.spec_from_file_location("generate_code_index", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
INDEXER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INDEXER)


class PythonExtractionTests(unittest.TestCase):
    def test_multiline_signature_is_extracted_from_ast(self) -> None:
        source = textwrap.dedent(
            """
            async def collect(
                first: int,
                *,
                label: str = "x",
            ) -> list[str]:
                return [f"{label}:{first}"]
            """
        ).lstrip()

        symbols = INDEXER.extract_python_symbols(source)

        self.assertEqual(1, len(symbols))
        self.assertEqual("collect", symbols[0]["name"])
        self.assertTrue(symbols[0]["is_async"])
        self.assertEqual("function", symbols[0]["type"])
        self.assertEqual(
            "async collect(first: int, *, label: str='x') -> list[str]",
            symbols[0]["signature"],
        )

    def test_nested_definitions_keep_their_actual_ast_bounds(self) -> None:
        source = textwrap.dedent(
            """
            def outer():
                before = 1

                def inner():
                    return before

                after = inner()
                return after

            def next_function():
                return None
            """
        ).lstrip()

        symbols = {
            symbol["name"]: symbol
            for symbol in INDEXER.extract_python_symbols(source)
            if symbol["is_callable"]
        }

        outer = symbols["outer"]
        inner = symbols["outer.<locals>.inner"]
        following = symbols["next_function"]
        self.assertGreater(outer["end"], inner["end"])
        self.assertLess(inner["end"], outer["end"])
        self.assertLess(outer["end"], following["start"])
        self.assertEqual(2, inner["size"])

    def test_python_sections_use_comment_tokens_and_innermost_owner(self) -> None:
        source = textwrap.dedent(
            """
            # @section:file_bootstrap - file scope
            TEXT = "# @section:not_a_comment - ignored"

            def outer():
                # @section:outer_work - outer scope
                def inner():
                    # @section:inner_work - inner scope
                    return 1

                return inner()
            """
        ).lstrip()
        symbols = INDEXER.extract_python_symbols(source)
        sections = INDEXER._associate_sections(
            INDEXER._sections_from_source(source, "python"),
            symbols,
        )

        by_name = {section["name"]: section for section in sections}
        self.assertEqual({"file_bootstrap", "outer_work", "inner_work"}, set(by_name))
        self.assertIsNone(by_name["file_bootstrap"]["owner"])
        self.assertEqual("outer", by_name["outer_work"]["owner"])
        self.assertEqual(
            "outer.<locals>.inner",
            by_name["inner_work"]["owner"],
        )

    def test_slash_section_marker_is_recognized(self) -> None:
        source = "// @section:bootstrap - top-level setup\nconst value = 1;\n"
        sections = INDEXER._sections_from_source(source, "javascript")
        self.assertEqual("bootstrap", sections[0]["name"])
        self.assertEqual("top-level setup", sections[0]["description"])

    def test_only_actual_callable_extent_can_be_mega(self) -> None:
        source = textwrap.dedent(
            """
            class LargeContainer:
                marker_1 = 1
                marker_2 = 2
                marker_3 = 3
                marker_4 = 4
                marker_5 = 5
                marker_6 = 6

                def long_method(self):
                    value = 1
                    value += 1
                    value += 1
                    value += 1
                    value += 1
                    return value

                def short_method(self):
                    return 1
            """
        ).lstrip()

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.py"
            path.write_text(source, encoding="utf-8")
            analysis = INDEXER.analyse_file(path, "python", mega_function_lines=5)

        mega_names = {symbol["name"] for symbol in analysis["mega_symbols"]}
        self.assertEqual({"LargeContainer.long_method"}, mega_names)
        class_symbol = next(
            symbol
            for symbol in analysis["symbols"]
            if symbol["name"] == "LargeContainer"
        )
        self.assertFalse(class_symbol["is_callable"])
        self.assertFalse(class_symbol["is_mega"])


class ArtifactUpdateTests(unittest.TestCase):
    def test_single_file_mode_preserves_summary_and_merges_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            source_directory = repo / "src"
            source_directory.mkdir()
            target = source_directory / "sample.py"
            target.write_text("def sample(value: int) -> int:\n    return value\n", encoding="utf-8")

            output = repo / ".cursor" / "rules" / "auto_index"
            output.mkdir(parents=True)
            summary = output / "INDEX.md"
            sentinel = "# existing full summary\n\nDO NOT REPLACE\n"
            summary.write_text(sentinel, encoding="utf-8")
            metadata = {
                "indexed": [
                    {
                        "file": "src/other.py",
                        "lines": 1000,
                        "funcs": 1,
                        "sections": 0,
                        "mega_funcs": 0,
                        "index_path": ".cursor/rules/auto_index/src_other_py_index.md",
                    }
                ],
                "skipped": [],
                "warnings": [],
                "custom": {"preserve": True},
            }
            (output / "_meta.json").write_text(
                json.dumps(metadata),
                encoding="utf-8",
            )

            INDEXER.scan_repo(repo, target_file="src/sample.py", force=True)

            self.assertEqual(sentinel, summary.read_text(encoding="utf-8"))
            merged = json.loads((output / "_meta.json").read_text(encoding="utf-8"))
            self.assertEqual({"preserve": True}, merged["custom"])
            self.assertEqual(
                {"src/other.py", "src/sample.py"},
                {item["file"] for item in merged["indexed"]},
            )
            self.assertTrue((output / "src_sample_py_index.md").is_file())

    def test_full_scan_writes_summary_and_metadata_while_skipping_excluded_dirs(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            (repo / "src").mkdir()
            (repo / "src" / "main.py").write_text(
                "def main():\n    return 1\n",
                encoding="utf-8",
            )
            (repo / "src" / "archive").mkdir()
            (repo / "src" / "archive" / "old.py").write_text(
                "def old():\n    return 0\n",
                encoding="utf-8",
            )

            results = INDEXER.scan_repo(
                repo,
                src_dirs=["src"],
                force=True,
            )

            output = repo / ".cursor" / "rules" / "auto_index"
            self.assertTrue((output / "INDEX.md").is_file())
            self.assertTrue((output / "_meta.json").is_file())
            self.assertEqual(["src/main.py"], [item["file"] for item in results["indexed"]])
            markdown = (output / "src_main_py_index.md").read_text(encoding="utf-8")
            self.assertNotIn("| 起始行 |", markdown)
            self.assertNotIn("| 结束行 |", markdown)


if __name__ == "__main__":
    unittest.main()
