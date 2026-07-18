#!/usr/bin/env python3
"""Stdlib-bootstrap the independent read-only DH-PILOT-03 F audit."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import stat
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EXPERIMENT_ROOT.parents[1]
CANONICAL_MANIFEST = (EXPERIMENT_ROOT / "frozen/dh-pilot-03-v1.json").resolve()
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH


class FormationBootstrapError(RuntimeError):
    pass


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise FormationBootstrapError(f"duplicate JSON key: {key!r}")
        value[key] = item
    return value


def _constant(value: str) -> None:
    raise FormationBootstrapError(f"non-finite JSON constant: {value}")


def _load(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise FormationBootstrapError(f"UTF-8 BOM is forbidden: {path}")
    value = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=_object, parse_constant=_constant)
    if not isinstance(value, dict):
        raise FormationBootstrapError(f"JSON root is not an object: {path}")
    return value


def _file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _expected_inventory() -> list[str]:
    paths = {
        path.resolve().relative_to(REPO_ROOT).as_posix()
        for relative_root in ("mcsk_v0_pilot_03", "tools", "tests", "auditor")
        for path in (EXPERIMENT_ROOT / relative_root).rglob("*.py")
        if path.is_file() and not path.is_symlink() and "__pycache__" not in {part.casefold() for part in path.parts}
    }
    for relative in ("README.md", "auditor/README.md"):
        path = EXPERIMENT_ROOT / relative
        if path.is_file() and not path.is_symlink():
            paths.add(path.resolve().relative_to(REPO_ROOT).as_posix())
    paths.update(
        f"experiments/mcsk_v0_pilot_03/frozen/{name}"
        for name in (
            "protocol-preregistration.json",
            "negative-gates-v3.json",
            "prior-batches-baseline.json",
            "prior-batches-archive.sha256",
        )
    )
    return sorted(paths)


def _minimal_bootstrap(path: Path) -> None:
    if path.resolve() != CANONICAL_MANIFEST or path.is_symlink() or not path.is_file() or path.stat().st_mode & WRITE_MASK:
        raise FormationBootstrapError("F audit requires the canonical read-only formal manifest")
    manifest = _load(path)
    payload = dict(manifest)
    claimed_payload = payload.pop("manifest_payload_sha256", None)
    contract = dict(payload)
    claimed_contract = contract.pop("manifest_contract_sha256", None)
    if claimed_payload != _json_hash(payload) or claimed_contract != _json_hash(contract):
        raise FormationBootstrapError("formal manifest self hash mismatch")
    expected = _expected_inventory()
    frozen = manifest.get("frozen_file_hashes")
    if not isinstance(frozen, Mapping) or list(frozen) != expected or manifest.get("frozen_inventory") != expected:
        raise FormationBootstrapError("closed frozen inventory mismatch")
    for relative in expected:
        current = (REPO_ROOT / relative).resolve()
        if current.is_symlink() or not current.is_file() or _file_hash(current) != frozen.get(relative):
            raise FormationBootstrapError(f"frozen file changed: {relative}")
    bindings = (
        ("protocol-preregistration.json", manifest.get("protocol_preregistration", {}).get("file_sha256") if isinstance(manifest.get("protocol_preregistration"), Mapping) else None),
        ("negative-gates-v3.json", manifest.get("negative_manifest_file_sha256")),
        ("prior-batches-baseline.json", manifest.get("prior_baseline", {}).get("json_sha256") if isinstance(manifest.get("prior_baseline"), Mapping) else None),
        ("prior-batches-archive.sha256", manifest.get("prior_baseline", {}).get("sha_manifest_sha256") if isinstance(manifest.get("prior_baseline"), Mapping) else None),
    )
    for name, bound_hash in bindings:
        current = EXPERIMENT_ROOT / "frozen" / name
        if current.stat().st_mode & WRITE_MASK or _file_hash(current) != bound_hash:
            raise FormationBootstrapError(f"canonical read-only binding mismatch: {name}")


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    manifest_path = Path(args.manifest).resolve()
    try:
        _minimal_bootstrap(manifest_path)
        if str(EXPERIMENT_ROOT) not in sys.path:
            sys.path.insert(0, str(EXPERIMENT_ROOT))
        trusted_bootstrap = importlib.import_module("tools.audit_results")
        trusted_bootstrap.bootstrap_manifest(manifest_path)
        formation = importlib.import_module("auditor.audit_formation")
        return int(formation.main(["--manifest", str(manifest_path), "--experiment-root", str(EXPERIMENT_ROOT), "--repo-root", str(REPO_ROOT)]))
    except (FormationBootstrapError, OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL independent F audit: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
