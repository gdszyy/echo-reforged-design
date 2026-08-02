#!/usr/bin/env python3
"""Generate deterministic, line-number-free source indexes for this repository.

The command intentionally mirrors the bundled code-indexer CLI while fixing two
Python-specific correctness gaps:

* Python symbols and their bounds come from ``ast`` rather than line regexes.
* ``# @section`` markers are read as Python comment tokens and associated with
  the innermost callable whose real AST range contains the marker.

Full scans replace ``INDEX.md`` and ``_meta.json``.  Single-file scans update
only that file's generated index plus its entry in ``_meta.json``; they never
rewrite the full summary.
"""

from __future__ import annotations

import argparse
import ast
import io
import json
import os
import re
import sys
import tempfile
import tokenize
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


DEFAULT_LINE_THRESHOLD = 500
DEFAULT_FUNC_THRESHOLD = 20
MEGA_FUNC_LINE_THRESHOLD = 200
WARN_NO_SECTION_THRESHOLD = 2000

LANG_MAP = {
    ".js": "javascript",
    ".ts": "typescript",
    ".jsx": "javascript",
    ".tsx": "typescript",
    ".py": "python",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".c": "c",
    ".cs": "csharp",
    ".rb": "ruby",
    ".php": "php",
    ".swift": "swift",
    ".kt": "kotlin",
}

SKIP_DIRS = {
    ".git",
    ".cursor",
    ".next",
    ".venv",
    "__pycache__",
    "archive",
    "build",
    "coverage",
    "dist",
    "node_modules",
    "vendor",
    "venv",
}
_SKIP_DIRS_CASEFOLDED = {name.casefold() for name in SKIP_DIRS}

_SECTION_BODY_RE = re.compile(
    r"^@section:(?P<name>[A-Za-z_][A-Za-z0-9_.-]*)"
    r"\s*(?:-\s*(?P<description>.*))?$"
)
_SLASH_SECTION_RE = re.compile(
    r"^\s*//\s*@section:(?P<name>[A-Za-z_][A-Za-z0-9_.-]*)"
    r"\s*(?:-\s*(?P<description>.*))?\s*$"
)


class IndexingError(RuntimeError):
    """Raised when a requested source cannot be indexed safely."""


def _normalise_whitespace(value: str) -> str:
    return " ".join(value.split())


def _markdown_cell(value: object) -> str:
    return str(value).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def _relative_key(path: Path, repo: Path) -> str:
    """Return one stable repository-relative path representation."""

    return path.relative_to(repo).as_posix()


def _same_relative_path(left: object, right: str) -> bool:
    return str(left).replace("\\", "/").casefold() == right.replace("\\", "/").casefold()


def _safe_resolve(repo: Path, candidate: Path) -> Path:
    resolved = candidate.resolve()
    try:
        resolved.relative_to(repo)
    except ValueError as exc:
        raise IndexingError(f"path escapes repository root: {candidate}") from exc
    return resolved


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        dir=str(path.parent),
        prefix=f".{path.name}.",
        suffix=".tmp",
        text=True,
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _atomic_write_json(path: Path, value: Mapping[str, Any]) -> None:
    payload = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    _atomic_write_text(path, payload)


class _PythonSymbolCollector(ast.NodeVisitor):
    """Collect definitions in source order with stable qualified names."""

    def __init__(self) -> None:
        self.symbols: list[dict[str, Any]] = []
        self._definition_stack: list[tuple[str, str]] = []

    def _qualified_name(self, simple_name: str, kind: str) -> str:
        if not self._definition_stack:
            return simple_name

        parent_kind, parent_name = self._definition_stack[-1]
        if parent_kind == "class":
            return f"{parent_name}.{simple_name}"
        if parent_kind == "callable":
            return f"{parent_name}.<locals>.{simple_name}"
        return simple_name

    def _callable_type(self) -> str:
        if self._definition_stack and self._definition_stack[-1][0] == "class":
            return "method"
        if any(kind == "callable" for kind, _name in self._definition_stack):
            return "nested_function"
        return "function"

    def _visit_callable(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
        *,
        is_async: bool,
    ) -> None:
        qualified_name = self._qualified_name(node.name, "callable")
        params = _normalise_whitespace(ast.unparse(node.args))
        return_annotation = ""
        if node.returns is not None:
            return_annotation = f" -> {_normalise_whitespace(ast.unparse(node.returns))}"
        signature = (
            f"{'async ' if is_async else ''}{qualified_name}({params})"
            f"{return_annotation}"
        )
        end = getattr(node, "end_lineno", None) or node.lineno
        self.symbols.append(
            {
                "name": qualified_name,
                "simple_name": node.name,
                "start": node.lineno,
                "end": end,
                "size": end - node.lineno + 1,
                "params": params,
                "signature": signature,
                "is_async": is_async,
                "type": self._callable_type(),
                "is_callable": True,
            }
        )
        self._definition_stack.append(("callable", qualified_name))
        self.generic_visit(node)
        self._definition_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_callable(node, is_async=False)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_callable(node, is_async=True)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        qualified_name = self._qualified_name(node.name, "class")
        bases = [_normalise_whitespace(ast.unparse(base)) for base in node.bases]
        bases.extend(
            f"{keyword.arg}={_normalise_whitespace(ast.unparse(keyword.value))}"
            for keyword in node.keywords
            if keyword.arg is not None
        )
        signature = f"class {qualified_name}"
        if bases:
            signature += f"({', '.join(bases)})"
        end = getattr(node, "end_lineno", None) or node.lineno
        self.symbols.append(
            {
                "name": qualified_name,
                "simple_name": node.name,
                "start": node.lineno,
                "end": end,
                "size": end - node.lineno + 1,
                "params": ", ".join(bases),
                "signature": signature,
                "is_async": False,
                "type": "class",
                "is_callable": False,
            }
        )
        self._definition_stack.append(("class", qualified_name))
        self.generic_visit(node)
        self._definition_stack.pop()


def extract_python_symbols(source: str, filename: str = "<source>") -> list[dict[str, Any]]:
    """Extract Python definitions and exact AST bounds."""

    try:
        tree = ast.parse(source, filename=filename, type_comments=True)
    except SyntaxError as exc:
        location = f"{filename}:{exc.lineno or '?'}"
        raise IndexingError(f"cannot parse Python source at {location}: {exc.msg}") from exc
    collector = _PythonSymbolCollector()
    collector.visit(tree)
    return collector.symbols


def _strip_line_strings_and_comments(line: str) -> str:
    """Remove enough string/comment content for deterministic brace matching."""

    output: list[str] = []
    quote: str | None = None
    escaped = False
    index = 0
    while index < len(line):
        char = line[index]
        following = line[index + 1] if index + 1 < len(line) else ""
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            output.append(" ")
            index += 1
            continue
        if char in {'"', "'", "`"}:
            quote = char
            output.append(" ")
            index += 1
            continue
        if char == "/" and following == "/":
            break
        output.append(char)
        index += 1
    return "".join(output)


def _braced_end(lines: Sequence[str], start_index: int) -> int:
    balance = 0
    opened = False
    for index in range(start_index, len(lines)):
        structural = _strip_line_strings_and_comments(lines[index])
        for char in structural:
            if char == "{":
                balance += 1
                opened = True
            elif char == "}" and opened:
                balance -= 1
                if balance == 0:
                    return index + 1
    return start_index + 1


def extract_generic_symbols(source: str, language: str) -> list[dict[str, Any]]:
    """Best-effort symbol extraction for C/JS-like languages.

    Python correctness is AST-backed.  This fallback intentionally stays small,
    but uses brace bounds rather than the next arbitrary declaration.
    """

    lines = source.splitlines()
    symbols: list[dict[str, Any]] = []
    class_re = re.compile(
        r"^\s*(?:export\s+)?(?:public\s+|private\s+|protected\s+)?class\s+"
        r"(?P<name>[A-Za-z_]\w*)"
    )
    function_re = re.compile(
        r"^\s*(?:export\s+)?(?:(?P<async>async)\s+)?function\s+"
        r"(?P<name>[A-Za-z_]\w*)\s*\((?P<params>[^)]*)\)"
    )
    arrow_re = re.compile(
        r"^\s*(?:export\s+)?(?:const|let|var)\s+(?P<name>[A-Za-z_]\w*)"
        r"\s*=\s*(?:(?P<async>async)\s+)?(?:\((?P<params>[^)]*)\)|"
        r"(?P<one_param>[A-Za-z_]\w*))\s*=>"
    )
    generic_function_re = re.compile(
        r"^\s*(?:(?:public|private|protected|static|virtual|override|final|"
        r"inline|constexpr|async)\s+)*(?:[A-Za-z_][\w:<>,\[\]*&?\s]*\s+)?"
        r"(?P<name>[A-Za-z_]\w*)\s*\((?P<params>[^)]*)\)\s*(?:\{|$)"
    )
    controls = {"if", "for", "while", "switch", "catch", "return", "else", "try"}

    for index, line in enumerate(lines):
        class_match = class_re.match(line)
        if class_match:
            end = _braced_end(lines, index)
            name = class_match.group("name")
            symbols.append(
                {
                    "name": name,
                    "simple_name": name,
                    "start": index + 1,
                    "end": end,
                    "size": end - index,
                    "params": "",
                    "signature": f"class {name}",
                    "is_async": False,
                    "type": "class",
                    "is_callable": False,
                }
            )
            continue

        match = function_re.match(line)
        symbol_type = "function"
        if match is None and language in {"javascript", "typescript"}:
            match = arrow_re.match(line)
        if match is None:
            match = generic_function_re.match(line)
            symbol_type = "method" if line[: len(line) - len(line.lstrip())] else "function"
        if match is None:
            continue
        name = match.group("name")
        if name in controls:
            continue
        params = match.groupdict().get("params") or match.groupdict().get("one_param") or ""
        params = _normalise_whitespace(params)
        is_async = bool(match.groupdict().get("async"))
        end = _braced_end(lines, index)
        symbols.append(
            {
                "name": name,
                "simple_name": name,
                "start": index + 1,
                "end": end,
                "size": end - index,
                "params": params,
                "signature": f"{'async ' if is_async else ''}{name}({params})",
                "is_async": is_async,
                "type": symbol_type,
                "is_callable": True,
            }
        )
    return symbols


class FunctionExtractor:
    """Compatibility wrapper matching the bundled generator's public helper."""

    @staticmethod
    def extract(filepath: str | os.PathLike[str], lang: str) -> list[dict[str, Any]]:
        path = Path(filepath)
        source = path.read_text(encoding="utf-8", errors="replace")
        if lang == "python":
            return extract_python_symbols(source, str(path))
        return extract_generic_symbols(source, lang)


def _sections_from_source(source: str, language: str) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    if language == "python":
        try:
            tokens = tokenize.generate_tokens(io.StringIO(source).readline)
            for token in tokens:
                if token.type != tokenize.COMMENT:
                    continue
                body = token.string[1:].strip()
                match = _SECTION_BODY_RE.fullmatch(body)
                if match:
                    sections.append(
                        {
                            "name": match.group("name"),
                            "description": (match.group("description") or "").strip(),
                            "line": token.start[0],
                        }
                    )
        except (IndentationError, tokenize.TokenError) as exc:
            raise IndexingError(f"cannot tokenize Python source: {exc}") from exc
        return sections

    for line_number, line in enumerate(source.splitlines(), 1):
        match = _SLASH_SECTION_RE.match(line)
        if match:
            sections.append(
                {
                    "name": match.group("name"),
                    "description": (match.group("description") or "").strip(),
                    "line": line_number,
                }
            )
    return sections


def _associate_sections(
    sections: Iterable[dict[str, Any]],
    symbols: Sequence[dict[str, Any]],
) -> list[dict[str, Any]]:
    callables = [symbol for symbol in symbols if symbol["is_callable"]]
    associated: list[dict[str, Any]] = []
    for section in sections:
        containing = [
            symbol
            for symbol in callables
            if symbol["start"] <= section["line"] <= symbol["end"]
        ]
        owner = None
        if containing:
            innermost = min(
                containing,
                key=lambda symbol: (
                    symbol["end"] - symbol["start"],
                    -symbol["start"],
                    symbol["name"],
                ),
            )
            owner = innermost["name"]
        associated.append({**section, "owner": owner})
    return associated


def extract_sections(
    filepath: str | os.PathLike[str],
    lang: str | None = None,
    symbols: Sequence[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Extract section comments and associate them with actual callable ranges."""

    path = Path(filepath)
    language = lang or LANG_MAP.get(path.suffix.lower(), "unknown")
    source = path.read_text(encoding="utf-8", errors="replace")
    raw_sections = _sections_from_source(source, language)
    if symbols is None:
        symbols = FunctionExtractor.extract(path, language)
    return _associate_sections(raw_sections, symbols)


def analyse_file(
    filepath: Path,
    language: str,
    mega_function_lines: int = MEGA_FUNC_LINE_THRESHOLD,
) -> dict[str, Any]:
    source = filepath.read_text(encoding="utf-8", errors="replace")
    symbols = (
        extract_python_symbols(source, str(filepath))
        if language == "python"
        else extract_generic_symbols(source, language)
    )
    sections = _associate_sections(_sections_from_source(source, language), symbols)
    for symbol in symbols:
        symbol["is_mega"] = bool(
            symbol["is_callable"] and symbol["size"] > mega_function_lines
        )
    return {
        "total_lines": len(source.splitlines()),
        "symbols": symbols,
        "sections": sections,
        "mega_symbols": [symbol for symbol in symbols if symbol["is_mega"]],
    }


def _safe_index_name(relative_path: str) -> str:
    return relative_path.replace("\\", "_").replace("/", "_").replace(".", "_")


def generate_file_index(
    relative_path: str,
    symbols: Sequence[dict[str, Any]],
    sections: Sequence[dict[str, Any]],
    total_lines: int,
    language: str,
    mega_function_lines: int = MEGA_FUNC_LINE_THRESHOLD,
) -> str:
    """Render one source index without source-location line numbers."""

    mega_symbols = [
        symbol
        for symbol in symbols
        if symbol.get("is_callable") and symbol["size"] > mega_function_lines
    ]
    output = [
        f"# {relative_path} 函数索引",
        "",
        (
            f"> 确定性生成 | 总行数: {total_lines} | 定义数: {len(symbols)}"
            f" | 语言: {language}"
        ),
        "> **本文件由仓库内 code-indexer 脚本自动生成，严禁手动编辑。**",
        "",
    ]
    if mega_symbols:
        output.extend(
            [
                (
                    f"**巨型函数警告**：本文件包含 {len(mega_symbols)} 个实际范围超过 "
                    f"{mega_function_lines} 行的调用对象。"
                ),
                "",
            ]
        )

    output.extend(
        [
            "## 定义列表",
            "",
            "> 定位方式：在源文件中搜索限定名或简单名称；索引不保存易失效的源码行号。",
            "",
            "| 限定名 | 类型 | 签名 | 备注 |",
            "|---|---|---|---|",
        ]
    )
    for symbol in symbols:
        note = "⚠️ 巨型函数，见 @section 导航" if symbol in mega_symbols else ""
        output.append(
            "| `{}` | {} | `{}` | {} |".format(
                _markdown_cell(symbol["name"]),
                _markdown_cell(symbol["type"]),
                _markdown_cell(symbol["signature"]),
                note,
            )
        )
    output.append("")

    callable_sections = [section for section in sections if section["owner"] is not None]
    if callable_sections:
        output.extend(
            [
                "## 调用对象内部节点（@section）",
                "",
                "| 所属调用对象 | 节点标记 | 说明 |",
                "|---|---|---|",
            ]
        )
        for section in callable_sections:
            output.append(
                "| `{}` | `@section:{}` | {} |".format(
                    _markdown_cell(section["owner"]),
                    _markdown_cell(section["name"]),
                    _markdown_cell(section["description"]),
                )
            )
        output.append("")

    file_sections = [section for section in sections if section["owner"] is None]
    if file_sections:
        output.extend(
            [
                "## 文件级节点（@section）",
                "",
                "| 节点标记 | 说明 |",
                "|---|---|",
            ]
        )
        for section in file_sections:
            output.append(
                "| `@section:{}` | {} |".format(
                    _markdown_cell(section["name"]),
                    _markdown_cell(section["description"]),
                )
            )
        output.append("")

    return "\n".join(output)


def _collect_source_files(
    repo: Path,
    src_dirs: Sequence[str] | None,
) -> list[Path]:
    roots: list[Path]
    if src_dirs:
        roots = []
        for source_directory in src_dirs:
            root = _safe_resolve(repo, repo / source_directory)
            if not root.exists():
                print(f"warning: source directory does not exist, skipped: {source_directory}")
                continue
            if not root.is_dir():
                raise IndexingError(f"source directory is not a directory: {source_directory}")
            roots.append(root)
    else:
        roots = [repo]

    files: dict[str, Path] = {}
    for root in roots:
        for current_root, directories, filenames in os.walk(root, followlinks=False):
            directories[:] = sorted(
                directory
                for directory in directories
                if directory.casefold() not in _SKIP_DIRS_CASEFOLDED
            )
            current = Path(current_root)
            for filename in sorted(filenames):
                candidate = current / filename
                if candidate.suffix.lower() not in LANG_MAP:
                    continue
                resolved = _safe_resolve(repo, candidate)
                relative = _relative_key(resolved, repo)
                files[relative] = resolved
    return [files[key] for key in sorted(files, key=str.casefold)]


def _result_entry(
    relative_path: str,
    analysis: Mapping[str, Any],
    index_path: Path,
    repo: Path,
) -> dict[str, Any]:
    return {
        "file": relative_path,
        "lines": analysis["total_lines"],
        "funcs": len(analysis["symbols"]),
        "sections": len(analysis["sections"]),
        "mega_funcs": len(analysis["mega_symbols"]),
        "index_path": _relative_key(index_path, repo),
    }


def generate_summary_index(results: Mapping[str, Sequence[Mapping[str, Any]]]) -> str:
    output = [
        "# 自动函数索引汇总（Auto Index）",
        "",
        "> 确定性生成 | 由仓库内 code-indexer 脚本维护",
        "> **本文件由脚本自动生成，严禁手动编辑。**",
        "",
        f"## 已索引文件（{len(results['indexed'])} 个）",
        "",
        "| 文件 | 总行数 | 定义数 | 巨型函数 | @section 标记 | 索引文件 |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for item in sorted(
        results["indexed"],
        key=lambda value: (-int(value["lines"]), str(value["file"]).casefold()),
    ):
        index_name = Path(str(item["index_path"])).name
        mega = f"**{item['mega_funcs']}**" if item["mega_funcs"] else "0"
        output.append(
            f"| `{item['file']}` | {item['lines']} | {item['funcs']} | {mega}"
            f" | {item['sections']} | [{index_name}]({index_name}) |"
        )
    output.append("")

    if results["warnings"]:
        output.extend([f"## 警告（{len(results['warnings'])} 个）", ""])
        for warning in sorted(
            results["warnings"], key=lambda value: str(value["file"]).casefold()
        ):
            output.append(
                f"- **`{warning['file']}`**（{warning['lines']} 行）："
                f"{warning['message']}"
            )
        output.append("")

    if results["skipped"]:
        output.extend(
            [
                f"## 未索引文件（{len(results['skipped'])} 个）",
                "",
                "以下文件未达到大文件阈值；可通过 `--force` 强制生成。",
                "",
                "| 文件 | 总行数 | 定义数 |",
                "|---|---:|---:|",
            ]
        )
        for item in sorted(
            results["skipped"],
            key=lambda value: (-int(value["lines"]), str(value["file"]).casefold()),
        ):
            output.append(f"| `{item['file']}` | {item['lines']} | {item['funcs']} |")
        output.append("")
    return "\n".join(output)


def _load_existing_meta(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"indexed": [], "skipped": [], "warnings": []}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IndexingError(f"cannot safely merge existing metadata: {path}") from exc
    if not isinstance(value, dict):
        raise IndexingError(f"existing metadata root is not an object: {path}")
    for key in ("indexed", "skipped", "warnings"):
        if not isinstance(value.get(key, []), list):
            raise IndexingError(f"existing metadata field is not a list: {key}")
        value.setdefault(key, [])
    return value


def _merge_single_file_meta(
    existing: dict[str, Any],
    relative_path: str,
    update: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    for key in ("indexed", "skipped", "warnings"):
        retained = [
            item
            for item in existing.get(key, [])
            if not _same_relative_path(item.get("file", ""), relative_path)
        ]
        retained.extend(update[key])
        existing[key] = sorted(retained, key=lambda item: str(item["file"]).casefold())
    return existing


def scan_repo(
    repo_path: str | os.PathLike[str],
    line_threshold: int = DEFAULT_LINE_THRESHOLD,
    func_threshold: int = DEFAULT_FUNC_THRESHOLD,
    target_file: str | None = None,
    force: bool = False,
    src_dirs: Sequence[str] | None = None,
    mega_function_lines: int = MEGA_FUNC_LINE_THRESHOLD,
    warn_no_section_lines: int = WARN_NO_SECTION_THRESHOLD,
) -> dict[str, list[dict[str, Any]]]:
    """Scan a repository and write compatible generated artifacts."""

    repo = Path(repo_path).resolve()
    if not repo.is_dir():
        raise IndexingError(f"repository path is not a directory: {repo}")
    output_directory = repo / ".cursor" / "rules" / "auto_index"
    output_directory.mkdir(parents=True, exist_ok=True)

    if target_file:
        target = _safe_resolve(repo, repo / target_file)
        if not target.is_file():
            raise IndexingError(f"target file does not exist: {target_file}")
        if target.suffix.lower() not in LANG_MAP:
            raise IndexingError(f"unsupported target extension: {target.suffix}")
        files = [target]
    else:
        files = _collect_source_files(repo, src_dirs)

    results: dict[str, list[dict[str, Any]]] = {
        "indexed": [],
        "skipped": [],
        "warnings": [],
    }
    for filepath in files:
        relative_path = _relative_key(filepath, repo)
        language = LANG_MAP[filepath.suffix.lower()]
        analysis = analyse_file(filepath, language, mega_function_lines)
        symbol_count = len(analysis["symbols"])
        is_large = (
            analysis["total_lines"] > line_threshold or symbol_count > func_threshold
        )
        if not force and not is_large:
            results["skipped"].append(
                {
                    "file": relative_path,
                    "lines": analysis["total_lines"],
                    "funcs": symbol_count,
                    "reason": (
                        "未达阈值 "
                        f"(行数={analysis['total_lines']}<={line_threshold}, "
                        f"定义数={symbol_count}<={func_threshold})"
                    ),
                }
            )
            continue

        index_path = output_directory / f"{_safe_index_name(relative_path)}_index.md"
        index_text = generate_file_index(
            relative_path,
            analysis["symbols"],
            analysis["sections"],
            analysis["total_lines"],
            language,
            mega_function_lines,
        )
        _atomic_write_text(index_path, index_text)
        results["indexed"].append(
            _result_entry(relative_path, analysis, index_path, repo)
        )
        if (
            analysis["total_lines"] > warn_no_section_lines
            and not analysis["sections"]
        ):
            results["warnings"].append(
                {
                    "file": relative_path,
                    "lines": analysis["total_lines"],
                    "message": (
                        f"文件超过 {warn_no_section_lines} 行但没有任何 @section "
                        "标记，需先补充稳定导航。"
                    ),
                }
            )

    metadata_path = output_directory / "_meta.json"
    if target_file:
        relative_target = _relative_key(files[0], repo)
        metadata = _merge_single_file_meta(
            _load_existing_meta(metadata_path),
            relative_target,
            results,
        )
        _atomic_write_json(metadata_path, metadata)
    else:
        for key in results:
            results[key].sort(key=lambda item: str(item["file"]).casefold())
        _atomic_write_text(output_directory / "INDEX.md", generate_summary_index(results))
        _atomic_write_json(metadata_path, results)
    return results


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "生成确定性的代码级索引；Python 使用 AST 范围并支持 # @section。"
        )
    )
    parser.add_argument("repo", help="仓库本地路径")
    parser.add_argument(
        "--threshold-lines",
        type=int,
        default=DEFAULT_LINE_THRESHOLD,
        help=f"大文件行数阈值（默认: {DEFAULT_LINE_THRESHOLD}）",
    )
    parser.add_argument(
        "--threshold-funcs",
        type=int,
        default=DEFAULT_FUNC_THRESHOLD,
        help=f"大文件定义数阈值（默认: {DEFAULT_FUNC_THRESHOLD}）",
    )
    parser.add_argument(
        "--file",
        dest="target_file",
        default=None,
        help="仅更新一个仓库相对路径的索引，不改写 INDEX.md",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="忽略大文件阈值，为扫描到的所有源文件生成索引",
    )
    parser.add_argument(
        "--src-dirs",
        nargs="+",
        default=None,
        help="限定扫描的仓库相对源码目录",
    )
    parser.add_argument(
        "--mega-function-lines",
        type=int,
        default=MEGA_FUNC_LINE_THRESHOLD,
        help=f"巨型调用对象阈值（默认: {MEGA_FUNC_LINE_THRESHOLD}）",
    )
    parser.add_argument(
        "--warn-no-section-lines",
        type=int,
        default=WARN_NO_SECTION_THRESHOLD,
        help=f"缺少 @section 的物理阻断警告阈值（默认: {WARN_NO_SECTION_THRESHOLD}）",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        results = scan_repo(
            args.repo,
            args.threshold_lines,
            args.threshold_funcs,
            args.target_file,
            args.force,
            args.src_dirs,
            args.mega_function_lines,
            args.warn_no_section_lines,
        )
    except IndexingError as exc:
        print(f"code-indexer error: {exc}", file=sys.stderr)
        return 2

    mode = f"single-file {args.target_file}" if args.target_file else "full scan"
    print(f"code-indexer complete ({mode})")
    print(f"indexed: {len(results['indexed'])}")
    print(f"skipped: {len(results['skipped'])}")
    print(f"warnings: {len(results['warnings'])}")
    for warning in results["warnings"]:
        print(f"warning: {warning['file']}: {warning['message']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
