#!/usr/bin/env python3
"""Read-only final verifier for the complete DH-PILOT-03 archive and report."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import re
import stat
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EXPERIMENT_ROOT.parents[1]
CANONICAL_MANIFEST = (EXPERIMENT_ROOT / "frozen/dh-pilot-03-v1.json").resolve()
CANONICAL_REPORT = (REPO_ROOT / "docs/theory/mcsk/runs/v0-dh-pilot-03.md").resolve()
WRITE_MASK = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
RESULT_NAMES = (
    "DH-PILOT-03-F-run.json",
    "DH-PILOT-03-R-run.json",
    "E4-NEGATIVE-GATES-run.json",
    "codex-acceptance.json",
    "counterfactual-stage-contribution.json",
    "candidate-ledger.json",
    "hard-account-summary.json",
    "formation-distribution.json",
    "random-condition-index.json",
    "negative-gate-summary.json",
    "run-hash-index.json",
)
ARTIFACT_NAMES = RESULT_NAMES[3:]
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
CONFLICT_RE = re.compile(r"^(?:<<<<<<<|=======|>>>>>>>)", re.MULTILINE)


class VerificationError(RuntimeError):
    pass


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise VerificationError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _constant(value: str) -> None:
    raise VerificationError(f"non-finite JSON constant: {value}")


def _strict_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise VerificationError(f"UTF-8 BOM is forbidden: {path}")
    try:
        return raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise VerificationError(f"not strict UTF-8: {path}: {exc}") from exc


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(_strict_text(path), object_pairs_hook=_object, parse_constant=_constant)
    except (json.JSONDecodeError, OSError) as exc:
        raise VerificationError(f"invalid strict JSON {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise VerificationError(f"JSON root is not an object: {path}")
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
    rows: set[str] = set()
    for relative_root in ("mcsk_v0_pilot_03", "tools", "tests", "auditor"):
        for path in (EXPERIMENT_ROOT / relative_root).rglob("*.py"):
            if "__pycache__" in {part.casefold() for part in path.parts}:
                continue
            if path.is_symlink() or not path.is_file():
                raise VerificationError(f"frozen source is not regular: {path}")
            rows.add(path.resolve().relative_to(REPO_ROOT).as_posix())
    for relative in ("README.md", "auditor/README.md"):
        path = EXPERIMENT_ROOT / relative
        if path.is_file():
            if path.is_symlink():
                raise VerificationError(f"frozen README is a symlink: {path}")
            rows.add(path.resolve().relative_to(REPO_ROOT).as_posix())
    rows.update(
        f"experiments/mcsk_v0_pilot_03/frozen/{name}"
        for name in (
            "protocol-preregistration.json",
            "negative-gates-v3.json",
            "prior-batches-baseline.json",
            "prior-batches-archive.sha256",
        )
    )
    return sorted(rows)


def _minimal_bootstrap(manifest_path: Path) -> None:
    if (
        manifest_path.resolve() != CANONICAL_MANIFEST
        or manifest_path.is_symlink()
        or not manifest_path.is_file()
        or manifest_path.stat().st_mode & WRITE_MASK
    ):
        raise VerificationError("final verification requires the canonical read-only manifest")
    manifest = _load(manifest_path)
    payload = dict(manifest)
    claimed_payload = payload.pop("manifest_payload_sha256", None)
    contract = dict(payload)
    claimed_contract = contract.pop("manifest_contract_sha256", None)
    if claimed_payload != _json_hash(payload) or claimed_contract != _json_hash(contract):
        raise VerificationError("formal manifest self hash mismatch")
    expected = _expected_inventory()
    frozen = manifest.get("frozen_file_hashes")
    if not isinstance(frozen, Mapping) or list(frozen) != expected or manifest.get("frozen_inventory") != expected:
        raise VerificationError("formal frozen inventory is not the exact closed set")
    for relative in expected:
        path = (REPO_ROOT / relative).resolve()
        if path.is_symlink() or not path.is_file() or _file_hash(path) != frozen.get(relative):
            raise VerificationError(f"frozen file changed before trusted imports: {relative}")
    bindings = (
        ("protocol-preregistration.json", manifest.get("protocol_preregistration", {}).get("file_sha256") if isinstance(manifest.get("protocol_preregistration"), Mapping) else None),
        ("negative-gates-v3.json", manifest.get("negative_manifest_file_sha256")),
        ("prior-batches-baseline.json", manifest.get("prior_baseline", {}).get("json_sha256") if isinstance(manifest.get("prior_baseline"), Mapping) else None),
        ("prior-batches-archive.sha256", manifest.get("prior_baseline", {}).get("sha_manifest_sha256") if isinstance(manifest.get("prior_baseline"), Mapping) else None),
    )
    for name, expected_hash in bindings:
        path = EXPERIMENT_ROOT / "frozen" / name
        if path.is_symlink() or not path.is_file() or path.stat().st_mode & WRITE_MASK or _file_hash(path) != expected_hash:
            raise VerificationError(f"canonical read-only binding mismatch before trusted imports: {name}")


def _verify_results(auditor: Any, integrity: Any, manifest_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    if tuple(auditor.ARTIFACT_NAMES) != ARTIFACT_NAMES:
        raise VerificationError("auditor artifact registry differs from final frozen result inventory")
    integrity.require_no_recovery_state(EXPERIMENT_ROOT)
    inventory = integrity.require_results_inventory(EXPERIMENT_ROOT, ARTIFACT_NAMES, phase="FINAL")
    if inventory.get("file_count") != 11 or tuple(sorted(inventory.get("files", []))) != tuple(sorted(RESULT_NAMES)):
        raise VerificationError("final results inventory is not exactly 11 files")
    result = auditor.audit_archive(manifest_path=manifest_path, experiment_root=EXPERIMENT_ROOT, repo_root=REPO_ROOT)
    summary_check = integrity.validate_batch_summary_semantics(result, EXPERIMENT_ROOT)
    rebuilt = auditor.build_e5_artifacts(result)
    for name in ARTIFACT_NAMES:
        committed = _load(EXPERIMENT_ROOT / "results" / name)
        if committed != rebuilt[name]:
            raise VerificationError(f"committed E5 artifact differs from independent reconstruction: {name}")
    acceptance = rebuilt["codex-acceptance.json"]
    if acceptance.get("archive_completion_verdict") != "PASS":
        raise VerificationError("archive completion verdict is not PASS")
    if acceptance.get("mechanism_verdict") not in {"PASS", "INCONCLUSIVE", "FAIL"}:
        raise VerificationError("mechanism verdict left the frozen vocabulary")
    if acceptance.get("raw_log_count") != 5826:
        raise VerificationError("acceptance raw log count is not 5,826")
    random_index = rebuilt["random-condition-index.json"]
    hashes = rebuilt["run-hash-index.json"]
    counterfactual = rebuilt["counterfactual-stage-contribution.json"]
    negative = rebuilt["negative-gate-summary.json"]
    limitation = counterfactual.get("limitation_attribution", {})
    propagation = counterfactual.get("propagation_coverage", {})
    propagation_families = propagation.get("families", {}) if isinstance(propagation, Mapping) else {}
    strata = [
        row
        for family in propagation_families.values()
        if isinstance(family, Mapping)
        for row in family.get("strata", [])
        if isinstance(row, Mapping)
    ] if isinstance(propagation_families, Mapping) else []
    required_stratum_fields = {
        "family",
        "tape_index",
        "physical_block",
        "competition_block",
        "entered_pair_count",
        "candidate_changed_pair_count",
        "independently_reconstructed_selection_pair_count",
        "q_candidate_present_pair_count",
        "q_candidate_selected_pair_count",
        "neutral_selected_pair_count",
        "witness_pair_count",
        "witness_slots",
        "q_candidate_selected_slots",
        "neutral_selected_slots",
        "selection_source",
        "diagnostic_selection_does_not_change_main_witness",
    }
    common_random = random_index.get("common_random_number_certificate", {})
    cross_block_scope = limitation.get("cross_block_aggregate_scope", {}) if isinstance(limitation, Mapping) else {}
    witness_rule = propagation.get("same_pair_witness_rule", {}) if isinstance(propagation, Mapping) else {}
    if (
        random_index.get("scalar_count") != 4224
        or random_index.get("named_assignment_count") != 4224
        or len(random_index.get("conditions", {})) != 4224
        or random_index.get("unique_sha_key_count") != 1200
        or len(random_index.get("unique_draws", {})) != 1200
        or not isinstance(common_random, Mapping)
        or common_random.get("attention_pairwise_comparisons") != 432
        or common_random.get("attention_tie_count") != 0
        or common_random.get("v1_lexical_signature_tie_break_unchanged") is not True
        or hashes.get("raw_log_count") != 5826
        or len(hashes.get("raw_log_sha256_by_repo_relative_path", {})) != 5826
        or len(hashes.get("batch_summary_sha256_by_repo_relative_path", {})) != 3
        or counterfactual.get("pair_count") != 3456
        or propagation.get("family_count") != 2
        or len(strata) != 48
        or any(not required_stratum_fields.issubset(row) for row in strata)
        or any(row.get("selection_source") != "independently_reconstructed" for row in strata)
        or any(row.get("diagnostic_selection_does_not_change_main_witness") is not True for row in strata)
        or witness_rule.get("all_of") != ["candidate_set_changed"]
        or witness_rule.get("any_of") != ["selection_changed", "attempt_operation_changed", "settlement_status_changed"]
        or limitation.get("required_strata") != 48
        or limitation.get("required_groups") != 12
        or len(limitation.get("groups", [])) != 12
        or limitation.get("diagnostic_only") is not True
        or limitation.get("changes_mechanism_verdict") is not False
        or limitation.get("changes_main_witness") is not False
        or limitation.get("selection_source") != "independently_reconstructed"
        or limitation.get("logged_selected_signature_trusted") is not False
        or cross_block_scope.get("creates_counterfactual_pairs") is not False
        or cross_block_scope.get("contributes_comparison_edges") != 0
        or cross_block_scope.get("contributes_witnesses") != 0
        or cross_block_scope.get("same_cell_comparison_edge_count_remains") != 3456
        or negative.get("record_count") != 18
        or negative.get("all_18_intercepted") is not True
        or limitation.get("attribution") not in {
            "ORDINARY_CANDIDATE_COMPETITION",
            "LOADED_OBJECT_PHYSICAL_INFEASIBILITY",
            "INTERACTION",
            "INDETERMINATE_ACROSS_NEW_INDEPENDENT_CONDITIONS",
        }
    ):
        raise VerificationError("final E5 cardinality or limitation diagnostic drifted")
    prior = acceptance.get("prior_batches_archive_reverification", {})
    if (
        prior.get("status") != "PASS"
        or prior.get("prior_invariants", {}).get("r7", {}).get("value") != "6/6"
        or prior.get("prior_invariants", {}).get("k4", {}).get("value") != "41/41"
    ):
        raise VerificationError("prior batches/r7/K4 were not independently reverified")
    return rebuilt, summary_check


def _verify_utf8_conflicts_and_links(report_path: Path) -> dict[str, Any]:
    text_paths = [
        path
        for path in EXPERIMENT_ROOT.rglob("*")
        if path.is_file() and path.suffix.casefold() in {".py", ".json", ".md", ".sha256"}
    ]
    text_paths.append(report_path)
    checked: set[Path] = set()
    for path in text_paths:
        resolved = path.resolve()
        if resolved in checked:
            continue
        checked.add(resolved)
        text = _strict_text(resolved)
        if CONFLICT_RE.search(text):
            raise VerificationError(f"unresolved conflict marker: {resolved}")
    link_sources = [EXPERIMENT_ROOT / "README.md", EXPERIMENT_ROOT / "auditor/README.md", report_path]
    links = 0
    for source in link_sources:
        if not source.is_file():
            continue
        text = _strict_text(source)
        for match in LINK_RE.finditer(text):
            target = match.group(1).strip().strip("<>")
            if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            resolved = (source.parent / target).resolve()
            if not resolved.exists():
                raise VerificationError(f"broken local Markdown link in {source}: {target}")
            links += 1
    return {"strict_utf8_files": len(checked), "local_links_checked": links}


def _report_value_bound(text: str, labels: Sequence[str], value: Any) -> bool:
    """Require a report label and its exact value on the same Markdown line."""

    expected = str(value)
    trailing = r"(?=$|[ \t*`|,，;；()（）])"
    for label in labels:
        pattern = (
            re.escape(label)
            + r"(?:[ \t]|[*`|:：=—-])*"
            + re.escape(expected)
            + trailing
        )
        if re.search(pattern, text, flags=re.MULTILINE):
            return True
    return False


def _verify_report(report_path: Path, acceptance: Mapping[str, Any]) -> dict[str, Any]:
    if report_path.resolve() != CANONICAL_REPORT or report_path.is_symlink() or not report_path.is_file():
        raise VerificationError("final report must be the canonical regular Pilot03 report")
    text = _strict_text(report_path)
    required_literals = (
        "DH-PILOT-03",
        str(acceptance.get("archive_completion_verdict")),
        str(acceptance.get("mechanism_verdict")),
        str(acceptance.get("limitation_attribution", {}).get("attribution")),
        "DH-PILOT-01",
        "DH-PILOT-02",
        "INCONCLUSIVE",
    )
    missing = [value for value in required_literals if value and value not in text]
    if missing:
        raise VerificationError(f"final report lacks required verdict/baseline literal: {missing[0]}")
    if not _report_value_bound(
        text,
        ("归档完成判定", "archive_completion_verdict"),
        acceptance.get("archive_completion_verdict"),
    ):
        raise VerificationError("final report does not bind archive completion label to its exact verdict")
    if not _report_value_bound(
        text,
        ("机制判定", "mechanism_verdict"),
        acceptance.get("mechanism_verdict"),
    ):
        raise VerificationError("final report does not bind mechanism label to its exact verdict")
    if not _report_value_bound(
        text,
        ("限制归因", "limitation_attribution"),
        acceptance.get("limitation_attribution", {}).get("attribution"),
    ):
        raise VerificationError("final report does not bind limitation attribution label to its exact value")
    return {"path": report_path.relative_to(REPO_ROOT).as_posix(), "sha256": _file_hash(report_path)}


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--report", required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_argument_parser().parse_args(argv)
    manifest_path = Path(args.manifest).resolve()
    report_path = Path(args.report).resolve()
    try:
        _minimal_bootstrap(manifest_path)
        if str(EXPERIMENT_ROOT) not in sys.path:
            sys.path.insert(0, str(EXPERIMENT_ROOT))
        trusted_bootstrap = importlib.import_module("tools.audit_results")
        trusted_bootstrap.bootstrap_manifest(manifest_path)
        auditor = importlib.import_module("auditor")
        integrity = importlib.import_module("tools.e5_integrity")
        rebuilt, summary_check = _verify_results(auditor, integrity, manifest_path)
        report = _verify_report(report_path, rebuilt["codex-acceptance.json"])
        text_checks = _verify_utf8_conflicts_and_links(report_path)
        integrity.require_no_recovery_state(EXPERIMENT_ROOT)
    except (VerificationError, OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL final DH-PILOT-03 verification: {exc}", file=sys.stderr)
        return 1
    acceptance = rebuilt["codex-acceptance.json"]
    print(
        json.dumps(
            {
                "status": "PASS",
                "archive_completion_verdict": acceptance["archive_completion_verdict"],
                "mechanism_verdict": acceptance["mechanism_verdict"],
                "limitation_attribution": acceptance["limitation_attribution"]["attribution"],
                "raw_logs": 5826,
                "comparison_edges": 3456,
                "random_scalar_assignments": 4224,
                "unique_sha_draws": 1200,
                "results": 11,
                "batch_summaries": summary_check,
                "report": report,
                **text_checks,
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
