"""Canonical JSON and deterministic hashing helpers.

No helper in this module reads the clock, consults process randomness, or uses
Python's randomized ``hash()`` function.  Hashes therefore remain portable
across supported Python processes and operating systems.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, BinaryIO, TextIO, Union


PathLike = Union[str, Path]


def load_json(path: PathLike) -> Any:
    """Load UTF-8 JSON from *path* with duplicate object keys rejected."""

    def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON object key: {key}")
            result[key] = value
        return result

    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle, object_pairs_hook=reject_duplicates)


def canonical_json_bytes(value: Any) -> bytes:
    """Encode *value* using the project's canonical JSON representation.

    Object keys are sorted, insignificant whitespace is removed, Unicode is
    emitted directly, NaN/Infinity are rejected, and no trailing newline is
    included.  Inputs must already be ordinary JSON values.
    """

    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def canonical_json_text(value: Any) -> str:
    """Return :func:`canonical_json_bytes` decoded as UTF-8."""

    return canonical_json_bytes(value).decode("utf-8")


def sha256(value: Any) -> str:
    """Return a lower-case SHA-256 digest for bytes, text, or a JSON value."""

    if isinstance(value, bytes):
        payload = value
    elif isinstance(value, bytearray):
        payload = bytes(value)
    elif isinstance(value, memoryview):
        payload = value.tobytes()
    elif isinstance(value, str):
        payload = value.encode("utf-8")
    else:
        payload = canonical_json_bytes(value)
    return hashlib.sha256(payload).hexdigest()


def dump_canonical_json(value: Any, target: Union[PathLike, BinaryIO, TextIO]) -> None:
    """Write canonical JSON plus one POSIX newline.

    The newline is a file-format convenience and is not included by
    :func:`canonical_json_bytes` or :func:`sha256`.
    """

    payload = canonical_json_bytes(value) + b"\n"
    if hasattr(target, "write"):
        try:
            target.write(payload)  # type: ignore[arg-type]
        except TypeError:
            target.write(payload.decode("utf-8"))  # type: ignore[arg-type]
        return
    Path(target).write_bytes(payload)
