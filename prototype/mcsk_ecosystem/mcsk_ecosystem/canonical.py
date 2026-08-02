"""Canonical serialization and event-keyed deterministic randomness."""

from __future__ import annotations

import gzip
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Iterable


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant is forbidden: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def strict_json_loads(value: str | bytes) -> Any:
    """Load strict JSON while rejecting duplicate keys and non-finite values."""

    return json.loads(
        value,
        object_pairs_hook=_unique_object,
        parse_constant=_reject_constant,
    )


def strict_json_load(path: str | Path) -> Any:
    return strict_json_loads(Path(path).read_bytes())


def canonical_json_bytes(value: Any) -> bytes:
    """Return the one canonical UTF-8 representation used for all hashes."""

    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def canonical_json_line(value: Any) -> bytes:
    return canonical_json_bytes(value) + b"\n"


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_json(value: Any) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def keyed_u64(seed: int, *parts: Any) -> int:
    """Stable random-looking integer keyed only by declared deterministic inputs."""

    digest = hashlib.sha256(canonical_json_bytes([seed, *parts])).digest()
    return int.from_bytes(digest[:8], "big", signed=False)


def stable_order(seed: int, namespace: str, values: Iterable[Any]) -> list[Any]:
    return sorted(values, key=lambda item: (keyed_u64(seed, namespace, item), canonical_json_bytes(item)))


def deterministic_gzip(value: bytes, *, compresslevel: int = 9) -> bytes:
    """Create reproducible gzip bytes (mtime and original filename are absent)."""

    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", compresslevel=compresslevel, mtime=0) as stream:
        stream.write(value)
    return buffer.getvalue()


def canonical_jsonl_bytes(values: Iterable[Any]) -> bytes:
    return b"".join(canonical_json_line(value) for value in values)

