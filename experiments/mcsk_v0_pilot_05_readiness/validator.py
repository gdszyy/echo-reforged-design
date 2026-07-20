#!/usr/bin/env python3
"""Read-only independent validator for the MCSK Pilot05 readiness package.

This module never imports or executes the Pilot04 runner, verifier, protocol,
postmortem analyzer, or postmortem auditor.  It reads frozen evidence, inspects
the runner as source text/AST, independently reconstructs the small set of raw
facts needed by the readiness decision, and emits a validation result only.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, BinaryIO, Iterable, Mapping, Sequence


PLAN_REL = "experiments/mcsk_v0_pilot_05_readiness/definition-plan.json"
PLAN_SIDECAR_REL = "experiments/mcsk_v0_pilot_05_readiness/definition-plan.sha256"
CONTRACT_REL = "experiments/mcsk_v0_pilot_05_readiness/measurement-contract.json"
CONTRACT_SIDECAR_REL = "experiments/mcsk_v0_pilot_05_readiness/measurement-contract.sha256"
RUNNER_REL = "experiments/mcsk_v0_pilot_04_execution/runner.py"
PREREG_REL = "experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json"
FORMATION_REL = "experiments/mcsk_v0_pilot_04_execution/formal/raw/formation.jsonl"
RECALL_REL = "experiments/mcsk_v0_pilot_04_execution/formal/raw/recall.jsonl"
RESULTS_REL = "experiments/mcsk_v0_pilot_04_execution/formal/results/runner-results.json"
FORMAL_AUDIT_REL = "experiments/mcsk_v0_pilot_04_execution/formal/audit/independent-audit.json"
POSTMORTEM_AUDIT_REL = "experiments/mcsk_v0_pilot_04_postmortem/derived/independent-audit.json"

EXPECTED_PLAN_SHA256 = "c5b5a5540fd9cf6385c1bd68eb5f463d2ebf42ce0a349bd13608fb6894f908e3"
EXPECTED_READINESS_ALGORITHM_SHA256 = "aa81131dc0e138ef32db00117ebd4bdf835b590c130ab60a4420222b4554d624"
EXPECTED_CONTRACT_SHA256 = "254e20cb6d00adb654119d28a830d7702f4ab0ab3550d3724501ba906f8c809a"

EXPECTED_SOURCE_HASHES = {
    "docs/theory/minimum-complete-society-kernel.md": "1fffdffd59978a4062fe697a30d4cacf635f3f6fa457c4cf962f48744b4ff3b4",
    "docs/theory/mcsk/k1-causal-kernel.md": "e8ec6d5c1974f233661069028e5a4aaa0c9e1a970c16615ba271f87a5d877659",
    "docs/theory/mcsk/k3-mining-town-slice.md": "9d5e3abb2df2e07fc722a835458f3b33e146b75913ab5811b623fa4ec0a6500d",
    "docs/theory/mcsk/k4-verification-counterfactuals.md": "c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02",
    "docs/theory/mcsk/runs/v0-dh-pilot-04-prereg.md": "a04334d50a8ce612aecb40fb95f1476fbcfab0bf03d3c3e6b8227e0a88ff0f3d",
    "docs/theory/mcsk/runs/v0-dh-pilot-04.md": "6c7925ca3e6ffbfa8355819d21fc83c99dc86715c39415847693a665eff1c6ed",
    "docs/theory/mcsk/runs/v0-dh-pilot-04-postmortem.md": "6c708501de26c5f3a17af81a391573a02947ffb64686c9e4663e5785862a4f11",
    PREREG_REL: "5c69faa1661f584f854e9febaf14ab1f108816623cd491374c86f74e6eb4c881",
    RUNNER_REL: "4250a017d9d1a89ca87284989ed9ccf8032fa2d03e43a27d7de76c0eaed0ef28",
    "experiments/mcsk_v0_pilot_04_execution/verifier.py": "f2987ddeb83d63265b593a7def520daa0560831d61a682cfede8f593810c0dbc",
    FORMATION_REL: "e3cc02e1a278808b7d8bdfe5361bdb94f0ed266bf4f65e855ca110a3ffc9807d",
    RECALL_REL: "2424cb4b1185b1171f3e7ef5752092df760605d7bda041464bbb1947c1b93d2e",
    RESULTS_REL: "e46e50d5428d654800c7e4328f7255e78efabe333c9d1f9fffa130cc1ad477a3",
    FORMAL_AUDIT_REL: "f7e2df5c36704fac97c49a95ea3dc96ee1acac48926a2347999c308c5ce4e53a",
    "experiments/mcsk_v0_pilot_04_postmortem/analysis-plan.json": "9ce919759b17cdbedc2de1c3bc0cb4ece36ef99924fa0a08709a47f8abacef26",
    "experiments/mcsk_v0_pilot_04_postmortem/derived/claim-trace.json": "b541851262732842668324a62dbb7c7dc063be4f2b2b82541afd6da12acdb59f",
    "experiments/mcsk_v0_pilot_04_postmortem/derived/postmortem-analysis.json": "f861b53313d72313a5e448abc839238ab13c6f4b18cf8907eaad29bd20d3d17c",
    POSTMORTEM_AUDIT_REL: "e5b9d3047a2713ecdd4a3e236303ba7977f2159377be527ceb8988fc1de90319",
}

EXPECTED_SOURCE_IDS = {
    "THEORY-MCSK",
    "THEORY-K1",
    "THEORY-K3",
    "THEORY-K4",
    "P04-PREREG-REPORT",
    "P04-FORMAL-REPORT",
    "P04-POSTMORTEM-REPORT",
    "P04-FROZEN-PREREG",
    "P04-RUNNER",
    "P04-VERIFIER",
    "P04-FORMATION-RAW",
    "P04-RECALL-RAW",
    "P04-RUNNER-RESULTS",
    "P04-FORMAL-AUDIT",
    "P04-POSTMORTEM-PLAN",
    "P04-POSTMORTEM-TRACE",
    "P04-POSTMORTEM-ANALYSIS",
    "P04-POSTMORTEM-AUDIT",
}

ALLOWED_CONCLUSIONS = {
    "READY_FOR_PILOT05_DESIGN",
    "OWNER_THEORY_DECISION_REQUIRED",
    "NO_VALID_MEASUREMENT",
}
CLAIM_IDS = {"Q", "M", "P"}
EXPLANATION_IDS = {
    "mechanism_effect_absent",
    "endpoint_insensitive",
    "witness_serial_gate_zeroing",
    "threshold_or_admission_masking",
    "matrix_random_vector_aliasing",
}

EXPECTED_CLAIM_SOURCE_PARAGRAPHS = {
    "Q": (
        ("THEORY-K3", "5.4.1 CF-14 single-variable matched family", "`CF-14Q` 请求/线索到达"),
        ("THEORY-K4", "9.6.2 matching counterfactual execution", "独立子批次中，B 的同一具体请求痕迹"),
    ),
    "M": (
        ("THEORY-K3", "5.4.1 CF-14M", "`CF-14M` 来源记忆贡献"),
        ("THEORY-K4", "9.6.2", "响应路径要分别证明两个贡献"),
    ),
    "P": (
        ("THEORY-K3", "5.4.1 CF-14P", "`CF-14P` 无请求主动发起"),
        ("THEORY-K4", "9.6.2", "两臂均无 B 当前需要线索"),
    ),
}

EXPECTED_CLAIM_CONSUMERS = {
    "Q": (
        "runner.py::_q_parent consumes arm and returns a lineage string",
        "runner.py::_candidate_projection exposes parent_kinds to candidate_set_changed",
        "runner.py::simulate_recall selector consumes attention_u64 and signature, not parent_kinds",
        "runner.py::_settlement consumes operation and random vector, not parent_kinds",
    ),
    "M": (
        "execute_design consumes VIS fwd_admitted as admission",
        "simulate_recall records prospective_fragment_available",
        "no candidate/selection/attempt/settlement consumer reads source_identity or private_semantics",
    ),
    "P": (
        "no candidate/selection/attempt/settlement consumer reads the fragment or private_semantics",
        "Q-OFF still executes an externally scheduled recall boundary and generates the same ordinary candidate surface",
    ),
}

EXPECTED_AUTHORIZATION_BOUNDARY = {
    "current_next_step": "Owner selects exactly one scientific target or explicitly authorizes a theory revision; no Pilot05 design work is authorized by this package.",
    "if_owner_selects_target": "A later goal may reassess whether one endpoint, one modifiable design dimension, and one falsifier can be uniquely fixed before drafting any unfrozen proposal.",
    "ready_would_authorize_only": "drafting an unfrozen Pilot05 proposal in a later goal",
    "never_authorized_here": [
        "Pilot05 proposal creation",
        "Pilot05 preregistration or freeze",
        "Pilot05 runner, seed, tape, matrix, threshold, witness, raw, results, or formal artifacts",
        "Pilot04 or Pilot05 formal execution",
        "production implementation",
        "tag or release",
    ],
}

EXPECTED_READY_TUPLE_KEYS = {
    "unique_target",
    "one_valid_endpoint_for_selected_target",
    "one_consumer_linked_modifiable_dimension",
    "explicit_falsifier_for_selected_target",
}

PROTECTED_PREFIXES = (
    "experiments/mcsk_v0/",
    "experiments/mcsk_v0_pilot_02/",
    "experiments/mcsk_v0_pilot_03/",
    "experiments/mcsk_v0_pilot_04/",
    "experiments/mcsk_v0_pilot_04_execution/",
    "experiments/mcsk_v0_pilot_04_postmortem/",
)
PROTECTED_EXACT_DOCS = {
    "docs/theory/minimum-complete-society-kernel.md",
    "docs/theory/mcsk/k0-owner-decisions-evidence.md",
    "docs/theory/mcsk/k1-causal-kernel.md",
    "docs/theory/mcsk/k2-social-reproduction.md",
    "docs/theory/mcsk/k3-mining-town-slice.md",
    "docs/theory/mcsk/k4-verification-counterfactuals.md",
    "docs/theory/mcsk/k5-owner-review-audit.md",
    "docs/theory/mcsk/runs/v0-dh-pilot-01.md",
    "docs/theory/mcsk/runs/v0-dh-pilot-02.md",
    "docs/theory/mcsk/runs/v0-dh-pilot-03.md",
    "docs/theory/mcsk/runs/v0-dh-pilot-04.md",
    "docs/theory/mcsk/runs/v0-dh-pilot-04-prereg.md",
    "docs/theory/mcsk/runs/v0-dh-pilot-04-postmortem.md",
    "docs/theory/mcsk/runs/v0-evidence-baseline-audit.md",
}


class ValidationFailure(RuntimeError):
    """Raised internally for malformed JSON and unsafe paths."""


class Checks:
    def __init__(self) -> None:
        self.passed: list[str] = []
        self.errors: list[str] = []

    def expect(self, condition: bool, check_id: str, detail: str = "") -> None:
        if condition:
            self.passed.append(check_id)
        else:
            suffix = f": {detail}" if detail else ""
            self.errors.append(f"{check_id}{suffix}")


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _reject_constant(value: str) -> Any:
    raise ValidationFailure(f"non-finite JSON constant: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValidationFailure(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json_bytes(data: bytes, label: str) -> Any:
    try:
        return json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValidationFailure) as exc:
        raise ValidationFailure(f"{label}: {exc}") from exc


def _safe_relative(relative: str) -> str:
    normalized = relative.replace("\\", "/")
    path = Path(normalized)
    if path.is_absolute() or ".." in path.parts or normalized.startswith("/"):
        raise ValidationFailure(f"unsafe repository-relative path: {relative}")
    return normalized


def read_relative(repo: Path, relative: str, overrides: Mapping[str, bytes]) -> bytes:
    normalized = _safe_relative(relative)
    if normalized in overrides:
        return overrides[normalized]
    path = (repo / normalized).resolve()
    try:
        path.relative_to(repo.resolve())
    except ValueError as exc:
        raise ValidationFailure(f"path escapes repository: {relative}") from exc
    return path.read_bytes()


def open_relative(repo: Path, relative: str, overrides: Mapping[str, bytes]) -> BinaryIO:
    normalized = _safe_relative(relative)
    if normalized in overrides:
        return io.BytesIO(overrides[normalized])
    return (repo / normalized).open("rb")


def sha256_relative(repo: Path, relative: str, overrides: Mapping[str, bytes]) -> str:
    normalized = _safe_relative(relative)
    if normalized in overrides:
        return hashlib.sha256(overrides[normalized]).hexdigest()
    digest = hashlib.sha256()
    with (repo / normalized).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_sha_sidecar(data: bytes, expected_name: str) -> str:
    try:
        text = data.decode("ascii").strip()
    except UnicodeDecodeError as exc:
        raise ValidationFailure("SHA sidecar is not ASCII") from exc
    parts = text.split()
    if len(parts) != 2 or parts[1].lstrip("*") != expected_name:
        raise ValidationFailure(f"malformed SHA sidecar for {expected_name}")
    digest = parts[0]
    if len(digest) != 64 or digest.lower() != digest or any(char not in "0123456789abcdef" for char in digest):
        raise ValidationFailure(f"invalid SHA-256 in sidecar for {expected_name}")
    return digest


def iter_jsonl(repo: Path, relative: str, overrides: Mapping[str, bytes]) -> Iterable[dict[str, Any]]:
    with open_relative(repo, relative, overrides) as handle:
        for line_number, raw in enumerate(handle, start=1):
            if not raw.strip():
                raise ValidationFailure(f"{relative}:{line_number}: empty JSONL row")
            value = load_json_bytes(raw, f"{relative}:{line_number}")
            if not isinstance(value, dict):
                raise ValidationFailure(f"{relative}:{line_number}: row is not an object")
            yield value


def _function_sources(source: str) -> dict[str, str]:
    tree = ast.parse(source)
    result: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            segment = ast.get_source_segment(source, node)
            if segment is not None:
                result[node.name] = segment
    return result


def _selector_expression(source: str) -> str | None:
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef) or node.name != "simulate_recall":
            continue
        for inner in ast.walk(node):
            if not isinstance(inner, ast.Assign):
                continue
            if any(isinstance(target, ast.Name) and target.id == "selected" for target in inner.targets):
                return ast.unparse(inner.value)
    return None


def _attempt_expression(source: str) -> str | None:
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef) or node.name != "simulate_recall":
            continue
        for inner in ast.walk(node):
            if not isinstance(inner, ast.Assign):
                continue
            if any(isinstance(target, ast.Name) and target.id == "operation" for target in inner.targets):
                return ast.unparse(inner.value)
    return None


def _strip_parent_kinds(projection: Any) -> Any:
    if not isinstance(projection, list):
        return projection
    cleaned = []
    for item in projection:
        if not isinstance(item, dict):
            cleaned.append(item)
        else:
            cleaned.append({key: value for key, value in item.items() if key != "parent_kinds"})
    return cleaned


def _target_candidate(record: Mapping[str, Any]) -> dict[str, Any] | None:
    for candidate in record.get("candidates", []):
        if str(candidate.get("candidate_id", "")).startswith("target:"):
            return candidate
    return None


def derive_readiness(
    active_targets: Sequence[str],
    authoritative_unique_target: str | None,
    *,
    valid_endpoint: bool,
    unique_dimension: bool,
    explicit_falsifier: bool,
) -> str:
    """Independently apply the locked three-conclusion readiness logic."""

    unique_targets = sorted(set(active_targets))
    if len(unique_targets) > 1 and authoritative_unique_target not in unique_targets:
        return "OWNER_THEORY_DECISION_REQUIRED"
    if authoritative_unique_target is None:
        return "NO_VALID_MEASUREMENT"
    if authoritative_unique_target not in unique_targets:
        return "NO_VALID_MEASUREMENT"
    if not valid_endpoint:
        return "NO_VALID_MEASUREMENT"
    if unique_dimension and explicit_falsifier:
        return "READY_FOR_PILOT05_DESIGN"
    return "NO_VALID_MEASUREMENT"


def _collect_allowed_conclusion_values(value: Any, found: list[str]) -> None:
    if isinstance(value, dict):
        for child in value.values():
            _collect_allowed_conclusion_values(child, found)
    elif isinstance(value, list):
        for child in value:
            _collect_allowed_conclusion_values(child, found)
    elif isinstance(value, str) and value in ALLOWED_CONCLUSIONS:
        found.append(value)


def _git_dirty_paths(repo: Path) -> list[str]:
    completed = subprocess.run(
        ["git", "status", "--porcelain=v1", "--untracked-files=all"],
        cwd=repo,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if completed.returncode != 0:
        raise ValidationFailure(f"git status failed: {completed.stderr.strip()}")
    paths: list[str] = []
    for line in completed.stdout.splitlines():
        if len(line) < 4:
            continue
        path = line[3:].strip().strip('"').replace("\\", "/")
        if " -> " in path:
            old, new = path.split(" -> ", 1)
            paths.extend([old, new])
        else:
            paths.append(path)
    return paths


def _is_protected(path: str) -> bool:
    normalized = path.replace("\\", "/")
    return normalized in PROTECTED_EXACT_DOCS or normalized.startswith(PROTECTED_PREFIXES)


def validate(repo_root: Path, *, overrides: Mapping[str, bytes] | None = None) -> dict[str, Any]:
    repo = repo_root.resolve()
    supplied_overrides = {_safe_relative(key): value for key, value in (overrides or {}).items()}
    checks = Checks()
    summary: dict[str, Any] = {}

    try:
        plan_bytes = read_relative(repo, PLAN_REL, supplied_overrides)
        contract_bytes = read_relative(repo, CONTRACT_REL, supplied_overrides)
        plan_sidecar = parse_sha_sidecar(
            read_relative(repo, PLAN_SIDECAR_REL, supplied_overrides),
            "definition-plan.json",
        )
        contract_sidecar = parse_sha_sidecar(
            read_relative(repo, CONTRACT_SIDECAR_REL, supplied_overrides),
            "measurement-contract.json",
        )
        plan = load_json_bytes(plan_bytes, PLAN_REL)
        contract = load_json_bytes(contract_bytes, CONTRACT_REL)
    except (OSError, ValidationFailure) as exc:
        return {
            "schema_version": "mcsk-v0-pilot-05-readiness-validation-v1",
            "verdict": "FAIL",
            "checks_passed": 0,
            "errors": [f"LOAD-AND-PARSE: {exc}"],
        }

    if not isinstance(plan, dict) or not isinstance(contract, dict):
        return {
            "schema_version": "mcsk-v0-pilot-05-readiness-validation-v1",
            "verdict": "FAIL",
            "checks_passed": 0,
            "errors": ["LOAD-AND-PARSE: plan and contract must both be JSON objects"],
        }

    plan_hash = hashlib.sha256(plan_bytes).hexdigest()
    contract_hash = hashlib.sha256(contract_bytes).hexdigest()
    checks.expect(plan_hash == plan_sidecar, "PLAN-SIDECAR")
    checks.expect(plan_hash == EXPECTED_PLAN_SHA256, "PLAN-PINNED-EXACT-BYTES")
    checks.expect(contract_hash == contract_sidecar, "CONTRACT-SIDECAR")
    checks.expect(contract_hash == EXPECTED_CONTRACT_SHA256, "CONTRACT-PINNED-EXACT-BYTES")
    checks.expect(
        contract.get("schema_version") == "mcsk-v0-pilot-05-readiness-measurement-contract-v1",
        "CONTRACT-SCHEMA",
    )
    checks.expect(
        contract.get("contract_id") == "MCSK-PILOT05-READINESS-MEASUREMENT-v1",
        "CONTRACT-ID",
    )
    checks.expect(
        plan.get("schema_version") == "mcsk-v0-pilot-05-readiness-definition-plan-v1",
        "PLAN-SCHEMA",
    )
    readiness_algorithm = plan.get("readiness_algorithm", {})
    readiness_algorithm_hash = canonical_sha256(readiness_algorithm)
    checks.expect(
        readiness_algorithm_hash == EXPECTED_READINESS_ALGORITHM_SHA256,
        "PLAN-READINESS-RULE-PIN",
    )
    binding = contract.get("definition_plan_binding", {})
    checks.expect(binding.get("path") == PLAN_REL, "CONTRACT-PLAN-PATH")
    checks.expect(binding.get("sidecar") == PLAN_SIDECAR_REL, "CONTRACT-PLAN-SIDECAR-PATH")
    checks.expect(binding.get("exact_bytes_sha256") == plan_hash, "CONTRACT-PLAN-HASH")
    checks.expect(
        binding.get("readiness_algorithm_canonical_sha256") == readiness_algorithm_hash,
        "CONTRACT-READINESS-RULE-HASH",
    )

    integrity = contract.get("integrity", {})
    digest_bindings = {
        "source_registry_canonical_sha256": contract.get("source_registry"),
        "field_semantics_canonical_sha256": contract.get("field_semantics"),
        "claim_contracts_canonical_sha256": contract.get("claim_contracts"),
        "alternative_explanations_canonical_sha256": contract.get("alternative_explanation_assessments"),
        "readiness_evaluation_canonical_sha256": contract.get("readiness_evaluation"),
        "owner_options_canonical_sha256": contract.get("owner_decision_options"),
    }
    for key, value in digest_bindings.items():
        checks.expect(integrity.get(key) == canonical_sha256(value), f"CONTRACT-SUBTREE-{key}")

    source_registry = contract.get("source_registry", [])
    sources_by_id: dict[str, dict[str, Any]] = {}
    source_paths: set[str] = set()
    if isinstance(source_registry, list):
        for item in source_registry:
            if not isinstance(item, dict):
                checks.expect(False, "SOURCE-REGISTRY-OBJECT")
                continue
            source_id = item.get("id")
            path = item.get("path")
            if not isinstance(source_id, str) or not isinstance(path, str):
                checks.expect(False, "SOURCE-REGISTRY-ID-PATH")
                continue
            checks.expect(source_id not in sources_by_id, "SOURCE-ID-UNIQUE", source_id)
            checks.expect(path not in source_paths, "SOURCE-PATH-UNIQUE", path)
            sources_by_id[source_id] = item
            source_paths.add(path)
    checks.expect(set(sources_by_id) == EXPECTED_SOURCE_IDS, "SOURCE-ID-INVENTORY")
    checks.expect(source_paths == set(EXPECTED_SOURCE_HASHES), "SOURCE-PATH-INVENTORY")

    for source_id, item in sources_by_id.items():
        path = item["path"]
        expected_hash = EXPECTED_SOURCE_HASHES.get(path)
        try:
            actual_hash = sha256_relative(repo, path, supplied_overrides)
        except (OSError, ValidationFailure) as exc:
            checks.expect(False, "SOURCE-READ", f"{source_id}: {exc}")
            continue
        checks.expect(item.get("sha256") == expected_hash, "SOURCE-CONTRACT-PIN", source_id)
        checks.expect(actual_hash == expected_hash, "SOURCE-ACTUAL-PIN", source_id)
        anchors = item.get("anchors")
        checks.expect(isinstance(anchors, list), "SOURCE-ANCHOR-LIST", source_id)
        if anchors:
            try:
                text = read_relative(repo, path, supplied_overrides).decode("utf-8")
            except (OSError, UnicodeDecodeError, ValidationFailure) as exc:
                checks.expect(False, "SOURCE-ANCHOR-READ", f"{source_id}: {exc}")
                continue
            for anchor in anchors:
                checks.expect(
                    isinstance(anchor, str) and bool(anchor) and anchor in text,
                    "SOURCE-ANCHOR-PRESENT",
                    f"{source_id}: {anchor!r}",
                )

    try:
        runner_source = read_relative(repo, RUNNER_REL, supplied_overrides).decode("utf-8")
        functions = _function_sources(runner_source)
    except (OSError, UnicodeDecodeError, SyntaxError, ValidationFailure) as exc:
        checks.expect(False, "RUNNER-AST-PARSE", str(exc))
        functions = {}
        runner_source = ""
    required_functions = {
        "_candidate",
        "_q_parent",
        "generate_candidates",
        "_candidate_projection",
        "_selection_projection",
        "_settlement",
        "simulate_recall",
        "compare_pair",
        "execute_design",
    }
    checks.expect(required_functions <= set(functions), "RUNNER-FUNCTION-INVENTORY")
    if functions:
        checks.expect("parent_kinds" in functions["_candidate"], "PARENT-WRITTEN-IN-CANDIDATE")
        checks.expect("parents.append(q_parent)" in functions["generate_candidates"], "PARENT-Q-LINEAGE-APPENDED")
        checks.expect("parent_kinds" in functions["_candidate_projection"], "PARENT-AUDIT-PROJECTION")
        checks.expect("parent_kinds" not in functions["_selection_projection"], "PARENT-NOT-SELECTION-PROJECTION")
        checks.expect("parent_kinds" not in functions["_settlement"], "PARENT-NOT-SETTLEMENT")
        selector_expression = _selector_expression(runner_source) or ""
        checks.expect(
            "attention_u64" in selector_expression
            and "signature" in selector_expression
            and "parent_kinds" not in selector_expression,
            "PARENT-NOT-SELECTION-KEY",
            selector_expression,
        )
        attempt_expression = _attempt_expression(runner_source) or ""
        checks.expect(
            "selected['signature']" in attempt_expression or 'selected["signature"]' in attempt_expression,
            "ATTEMPT-FROM-SELECTED-SIGNATURE",
            attempt_expression,
        )
        checks.expect(
            '"prospective_fragment_available": fwd_admitted' in functions["simulate_recall"],
            "PRIVATE-STATE-RECORDED",
        )
        checks.expect(
            "generate_candidates(design, physical, competition, arm, entered)" in functions["simulate_recall"],
            "CANDIDATE-GENERATOR-NO-PRIVATE-STATE-ARG",
        )
        checks.expect(
            'if row["arm"] == "VIS"' in functions["execute_design"],
            "HID-NOT-PROPAGATED-TO-RECALL",
        )

    try:
        prereg = load_json_bytes(read_relative(repo, PREREG_REL, supplied_overrides), PREREG_REL)
    except (OSError, ValidationFailure) as exc:
        checks.expect(False, "PREREG-PARSE", str(exc))
        prereg = {}
    witness_contract = prereg.get("witness_contract", {})
    checks.expect(
        "parent_kinds" in witness_contract.get("candidate_set_changed", {}).get("projection", []),
        "PREREG-PARENT-IN-CANDIDATE-PROJECTION",
    )
    checks.expect(
        witness_contract.get("q_lineage_selected", {}).get("diagnostic_only") is True
        and witness_contract.get("q_lineage_selected", {}).get("may_not_create_witness") is True,
        "PREREG-Q-LINEAGE-DIAGNOSTIC",
    )
    checks.expect(
        witness_contract.get("selection_changed", {}).get("lineage_only_difference_is_false") is True,
        "PREREG-LINEAGE-NOT-SELECTION",
    )
    r_arm_specs = prereg.get("r_arm_specs", {})
    arm_families = {spec.get("family") for spec in r_arm_specs.values() if isinstance(spec, dict)}
    checks.expect(
        arm_families == {"CF-14G", "CF-14Q-request", "CF-14Q-clue", "AB-LABEL-02"},
        "PREREG-FAMILY-INVENTORY",
        repr(sorted(str(item) for item in arm_families)),
    )
    checks.expect("CF-14M" not in arm_families and "CF-14P" not in arm_families, "PREREG-M-P-CONTRASTS-ABSENT")

    field_semantics = contract.get("field_semantics", {})
    parent_semantics = field_semantics.get("parent_kinds", {})
    checks.expect(parent_semantics.get("stored_role") == "CANDIDATE_SOURCE_RECORD", "PARENT-STORED-ROLE")
    checks.expect(
        parent_semantics.get("behavioral_classification") == "DIAGNOSTIC_ONLY_AUDIT_METADATA",
        "PARENT-BEHAVIORAL-CLASSIFICATION",
    )
    checks.expect(parent_semantics.get("behavior_consumers") == [], "PARENT-NO-BEHAVIOR-CONSUMERS")
    checks.expect(parent_semantics.get("selection_consumed") is False, "PARENT-NOT-SELECTION-CONSUMED")
    checks.expect(parent_semantics.get("attempt_consumed") is False, "PARENT-NOT-ATTEMPT-CONSUMED")
    checks.expect(parent_semantics.get("settlement_consumed") is False, "PARENT-NOT-SETTLEMENT-CONSUMED")

    claim_contracts = contract.get("claim_contracts", {})
    checks.expect(set(claim_contracts) == CLAIM_IDS, "CLAIM-EXACT-Q-M-P")
    required_claim_fields = set(plan.get("required_trace_schema", {}).get("per_claim_fields", []))
    endpoint_statuses = set(
        plan.get("measurement_contract_output_schema", {}).get("endpoint_evidence_status_enum", [])
    )
    for claim_id in sorted(CLAIM_IDS):
        claim = claim_contracts.get(claim_id, {})
        checks.expect(required_claim_fields <= set(claim), "CLAIM-REQUIRED-FIELDS", claim_id)
        checks.expect(claim.get("claim_id") == claim_id, "CLAIM-ID-MATCHES-KEY", claim_id)
        source_paragraphs = claim.get("source_paragraphs", [])
        checks.expect(isinstance(source_paragraphs, list) and bool(source_paragraphs), "CLAIM-SOURCE-PARAGRAPHS", claim_id)
        normalized_source_paragraphs = tuple(
            (
                reference.get("source_id"),
                reference.get("section"),
                reference.get("anchor"),
            )
            for reference in source_paragraphs
            if isinstance(reference, dict)
        )
        checks.expect(
            normalized_source_paragraphs == EXPECTED_CLAIM_SOURCE_PARAGRAPHS[claim_id],
            "CLAIM-SOURCE-MAPPING",
            claim_id,
        )
        for reference in source_paragraphs:
            source_id = reference.get("source_id") if isinstance(reference, dict) else None
            anchor = reference.get("anchor") if isinstance(reference, dict) else None
            checks.expect(source_id in sources_by_id, "CLAIM-SOURCE-ID-RESOLVES", f"{claim_id}:{source_id}")
            registered_anchors = sources_by_id.get(str(source_id), {}).get("anchors", [])
            checks.expect(anchor in registered_anchors, "CLAIM-SOURCE-ANCHOR-RESOLVES", f"{claim_id}:{anchor}")
        consumers = claim.get("consumers")
        checks.expect(
            isinstance(consumers, list)
            and tuple(consumers) == EXPECTED_CLAIM_CONSUMERS[claim_id],
            "CLAIM-CONSUMER-MAPPING",
            claim_id,
        )
        endpoints = claim.get("current_endpoints", [])
        endpoint_ids: set[str] = set()
        prohibited_ids: set[str] = set()
        for endpoint in endpoints:
            endpoint_id = endpoint.get("id") if isinstance(endpoint, dict) else None
            status = endpoint.get("evidence_status") if isinstance(endpoint, dict) else None
            checks.expect(isinstance(endpoint_id, str) and endpoint_id not in endpoint_ids, "ENDPOINT-ID-UNIQUE", f"{claim_id}:{endpoint_id}")
            if isinstance(endpoint_id, str):
                endpoint_ids.add(endpoint_id)
            checks.expect(status in endpoint_statuses, "ENDPOINT-STATUS-ENUM", f"{claim_id}:{endpoint_id}:{status}")
            if status == "PROHIBITED_PROXY" and isinstance(endpoint_id, str):
                prohibited_ids.add(endpoint_id)
            if status == "FUTURE_DESIGN_CANDIDATE":
                observed = str(endpoint.get("observed_pilot04", ""))
                checks.expect("not Pilot04 evidence" in observed, "FUTURE-ENDPOINT-NOT-P04-EVIDENCE", f"{claim_id}:{endpoint_id}")
        legal = claim.get("legal_endpoints", [])
        checks.expect(isinstance(legal, list) and bool(legal), "CLAIM-LEGAL-ENDPOINT-NONEMPTY", claim_id)
        checks.expect(set(legal) <= endpoint_ids, "CLAIM-LEGAL-ENDPOINT-RESOLVES", claim_id)
        checks.expect(not (set(legal) & prohibited_ids), "PROXY-NOT-LEGAL-ENDPOINT", claim_id)
        for text_field in (
            "minimum_observable_effect",
            "falsifier",
            "causal_limit",
            "candidate_construction",
            "selection_mapping",
            "attempt_mapping",
            "settlement_mapping",
        ):
            checks.expect(isinstance(claim.get(text_field), str) and bool(claim[text_field]), "CLAIM-TEXT-FIELD", f"{claim_id}:{text_field}")

    checks.expect(
        "parent_kinds-only candidate_set_changed" in claim_contracts.get("Q", {}).get("prohibited_proxies", []),
        "Q-PARENT-KINDS-PROXY",
    )
    q_endpoints_by_id = {
        endpoint.get("id"): endpoint
        for endpoint in claim_contracts.get("Q", {}).get("current_endpoints", [])
        if isinstance(endpoint, dict) and isinstance(endpoint.get("id"), str)
    }
    parent_only_endpoint = q_endpoints_by_id.get("P04-CANDIDATE-SET-CHANGED-PARENT-ONLY", {})
    checks.expect(
        parent_only_endpoint.get("evidence_status") == "PROHIBITED_PROXY"
        and parent_only_endpoint.get("fields") == ["parent_kinds"],
        "Q-PARENT-ONLY-ENDPOINT-IS-PROXY",
    )
    checks.expect(
        "P04-CANDIDATE-SET-CHANGED-PARENT-ONLY"
        not in claim_contracts.get("Q", {}).get("legal_endpoints", []),
        "Q-PARENT-ONLY-ENDPOINT-NOT-LEGAL",
    )
    checks.expect(
        claim_contracts.get("M", {}).get("evidence_status") == "UNMEASURABLE_IN_CURRENT_DATA",
        "M-CURRENTLY-UNMEASURABLE",
    )
    checks.expect(
        claim_contracts.get("P", {}).get("evidence_status") == "UNMEASURABLE_IN_CURRENT_DATA",
        "P-CURRENTLY-UNMEASURABLE",
    )

    explanations = contract.get("alternative_explanation_assessments", {})
    checks.expect(set(explanations) == EXPLANATION_IDS, "EXPLANATION-EXACT-FIVE")
    for explanation_id in sorted(EXPLANATION_IDS):
        item = explanations.get(explanation_id, {})
        checks.expect(
            isinstance(item.get("missing_minimum_contrast"), str) and bool(item["missing_minimum_contrast"]),
            "EXPLANATION-MINIMUM-CONTRAST",
            explanation_id,
        )
        checks.expect(
            isinstance(item.get("causal_limit"), str) and bool(item["causal_limit"]),
            "EXPLANATION-CAUSAL-LIMIT",
            explanation_id,
        )

    formation_summary = {
        "records": 0,
        "vis": 0,
        "hid": 0,
        "vis_admitted": 0,
        "hid_fragments": 0,
        "stopped_early": 0,
    }
    try:
        for row in iter_jsonl(repo, FORMATION_REL, supplied_overrides):
            formation_summary["records"] += 1
            arm = row.get("arm")
            if arm == "VIS":
                formation_summary["vis"] += 1
                formation_summary["vis_admitted"] += int(row.get("fwd_admitted") is True)
            elif arm == "HID":
                formation_summary["hid"] += 1
                formation_summary["hid_fragments"] += len(row.get("prospective_fragments", []))
            formation_summary["stopped_early"] += int(row.get("stopped_early") is True)
    except (OSError, ValidationFailure) as exc:
        checks.expect(False, "FORMATION-RAW-READ", str(exc))
    checks.expect(formation_summary == {
        "records": 64,
        "vis": 32,
        "hid": 32,
        "vis_admitted": 17,
        "hid_fragments": 0,
        "stopped_early": 0,
    }, "FORMATION-RAW-SIGNATURE", repr(formation_summary))

    recall_index: dict[tuple[int, int, str, str, str], dict[str, Any]] = {}
    vector_digests_by_unit: dict[tuple[int, int], set[str]] = defaultdict(set)
    vector_rows_by_unit: Counter[tuple[int, int]] = Counter()
    parent_kind_values: set[str] = set()
    recall_stopped_early = 0
    recall_boundaries: Counter[int] = Counter()
    try:
        for row in iter_jsonl(repo, RECALL_REL, supplied_overrides):
            key = (
                int(row["slot"]),
                int(row["tape_index"]),
                str(row["physical_block"]),
                str(row["competition_block"]),
                str(row["arm"]),
            )
            if key in recall_index:
                raise ValidationFailure(f"duplicate recall key: {key}")
            recall_index[key] = row
            unit = (key[0], key[1])
            vector_digests_by_unit[unit].add(canonical_sha256(row.get("random_vector_u64")))
            vector_rows_by_unit[unit] += 1
            recall_stopped_early += int(row.get("stopped_early") is True)
            recall_boundaries[int(row.get("decision_boundaries_executed", -1))] += 1
            for candidate in row.get("candidates", []):
                for parent in candidate.get("parent_kinds", []):
                    parent_kind_values.add(str(parent))
    except (OSError, KeyError, TypeError, ValueError, ValidationFailure) as exc:
        checks.expect(False, "RECALL-RAW-READ", str(exc))

    checks.expect(len(recall_index) == 15360, "RECALL-RAW-COUNT", str(len(recall_index)))
    checks.expect(recall_stopped_early == 0, "RECALL-NO-EARLY-STOP", str(recall_stopped_early))
    checks.expect(recall_boundaries == Counter({3: 15360}), "RECALL-BOUNDARY-SIGNATURE", repr(recall_boundaries))
    checks.expect(len(vector_digests_by_unit) == 256, "MATRIX-EFFECTIVE-UNITS")
    checks.expect(
        all(len(values) == 1 for values in vector_digests_by_unit.values())
        and all(count == 60 for count in vector_rows_by_unit.values()),
        "MATRIX-VECTOR-REUSE-60",
    )
    checks.expect(
        len({next(iter(values)) for values in vector_digests_by_unit.values() if values}) == 256,
        "MATRIX-UNIQUE-VECTOR-COUNT",
    )
    checks.expect(parent_kind_values == {
        "current-request-trace",
        "current-visible-difficulty-trace",
        "ordinary_near_side_rest_opportunity_exists",
        "ordinary-care-opportunity",
        "ordinary-loaded-route-opportunity",
        "ordinary-maintenance-opportunity",
    }, "PARENT-KIND-VOCABULARY", repr(sorted(parent_kind_values)))

    q_summary: dict[str, Any] = {
        "planned": 0,
        "both_entered": 0,
        "candidate_changed": 0,
        "parent_kinds_only": 0,
        "semantic_candidate_changed": 0,
        "selection_changed": 0,
        "attempt_changed": 0,
        "status_changed": 0,
        "primary": {
            "planned": 0,
            "both_entered": 0,
            "candidate_changed": 0,
            "downstream_any": 0,
        },
        "by_family_candidate_changed": Counter(),
    }
    target_selected_diagnostic_pair_found = False
    dims = prereg.get("dimensions", {})
    q_pairs = [
        ("CF-14Q-request", "QREQ-ON", "QREQ-OFF"),
        ("CF-14Q-clue", "QCLU-ON", "QCLU-OFF"),
    ]
    try:
        for slot in range(int(dims.get("f_slot_count", 0))):
            for tape in range(int(dims.get("r_tape_count", 0))):
                for physical in dims.get("physical_blocks", []):
                    for competition in dims.get("competition_blocks", []):
                        for family, left_arm, right_arm in q_pairs:
                            left = recall_index[(slot, tape, physical, competition, left_arm)]
                            right = recall_index[(slot, tape, physical, competition, right_arm)]
                            q_summary["planned"] += 1
                            primary = left.get("physical_role") == "primary"
                            if primary:
                                q_summary["primary"]["planned"] += 1
                            entered = left.get("gate_entered") is True and right.get("gate_entered") is True
                            q_summary["both_entered"] += int(entered)
                            if primary:
                                q_summary["primary"]["both_entered"] += int(entered)
                            left_projection = left.get("trajectory", {}).get("candidate_projection")
                            right_projection = right.get("trajectory", {}).get("candidate_projection")
                            candidate_changed = left_projection != right_projection
                            semantic_changed = _strip_parent_kinds(left_projection) != _strip_parent_kinds(right_projection)
                            selection_changed = left.get("trajectory", {}).get("selection_projection") != right.get("trajectory", {}).get("selection_projection")
                            attempt_changed = left.get("trajectory", {}).get("attempt_operation") != right.get("trajectory", {}).get("attempt_operation")
                            status_changed = left.get("trajectory", {}).get("settlement_status") != right.get("trajectory", {}).get("settlement_status")
                            downstream = selection_changed or attempt_changed or status_changed
                            q_summary["candidate_changed"] += int(candidate_changed)
                            q_summary["semantic_candidate_changed"] += int(semantic_changed)
                            q_summary["parent_kinds_only"] += int(candidate_changed and not semantic_changed)
                            q_summary["selection_changed"] += int(selection_changed)
                            q_summary["attempt_changed"] += int(attempt_changed)
                            q_summary["status_changed"] += int(status_changed)
                            q_summary["by_family_candidate_changed"][family] += int(candidate_changed)
                            if primary:
                                q_summary["primary"]["candidate_changed"] += int(candidate_changed)
                                q_summary["primary"]["downstream_any"] += int(downstream)
                            if (
                                family == "CF-14Q-request"
                                and entered
                                and left.get("selected_candidate_id") == right.get("selected_candidate_id")
                                and left.get("q_lineage_selected") is True
                                and right.get("q_lineage_selected") is False
                                and _target_candidate(left) is not None
                                and not downstream
                            ):
                                target_selected_diagnostic_pair_found = True
    except (KeyError, TypeError, ValueError) as exc:
        checks.expect(False, "Q-PAIR-RECONSTRUCTION", str(exc))

    q_summary["by_family_candidate_changed"] = dict(q_summary["by_family_candidate_changed"])
    checks.expect(q_summary["planned"] == 3072, "Q-PAIR-PLANNED")
    checks.expect(q_summary["both_entered"] == 1632, "Q-PAIR-ENTERED")
    checks.expect(q_summary["candidate_changed"] == 1088, "Q-CANDIDATE-CHANGED")
    checks.expect(q_summary["parent_kinds_only"] == 1088, "Q-PARENT-KINDS-ONLY")
    checks.expect(q_summary["semantic_candidate_changed"] == 0, "Q-SEMANTIC-CANDIDATE-ZERO")
    checks.expect(
        q_summary["selection_changed"] == 0
        and q_summary["attempt_changed"] == 0
        and q_summary["status_changed"] == 0,
        "Q-DOWNSTREAM-ZERO",
    )
    checks.expect(q_summary["primary"] == {
        "planned": 1024,
        "both_entered": 544,
        "candidate_changed": 544,
        "downstream_any": 0,
    }, "Q-PRIMARY-SIGNATURE", repr(q_summary["primary"]))
    checks.expect(q_summary["by_family_candidate_changed"] == {
        "CF-14Q-request": 544,
        "CF-14Q-clue": 544,
    }, "Q-FAMILY-SIGNATURE", repr(q_summary["by_family_candidate_changed"]))
    checks.expect(target_selected_diagnostic_pair_found, "Q-TARGET-SELECTED-DIAGNOSTIC-PAIR")

    try:
        official_results = load_json_bytes(read_relative(repo, RESULTS_REL, supplied_overrides), RESULTS_REL)
        formal_audit = load_json_bytes(read_relative(repo, FORMAL_AUDIT_REL, supplied_overrides), FORMAL_AUDIT_REL)
        postmortem_audit = load_json_bytes(read_relative(repo, POSTMORTEM_AUDIT_REL, supplied_overrides), POSTMORTEM_AUDIT_REL)
    except (OSError, ValidationFailure) as exc:
        checks.expect(False, "AUDIT-RESULT-READ", str(exc))
        official_results = {}
        formal_audit = {}
        postmortem_audit = {}
    checks.expect(official_results.get("mechanism_verdict") == "INCONCLUSIVE", "P04-OFFICIAL-INCONCLUSIVE")
    checks.expect(
        formal_audit.get("audit_verdict") == "PASS"
        and formal_audit.get("normalized_runner_results_match") is True,
        "P04-FORMAL-AUDIT-PASS",
    )
    postmortem_decision = postmortem_audit.get("decision", {})
    checks.expect(postmortem_audit.get("audit_verdict") == "PASS", "P04-POSTMORTEM-AUDIT-PASS")
    checks.expect(postmortem_decision.get("decision") == "THEORY_REQUIRED", "P04-POSTMORTEM-THEORY-REQUIRED")

    boundaries = contract.get("evidence_boundaries", {})
    checks.expect(boundaries.get("pilot04_official_mechanism_verdict") == "INCONCLUSIVE", "BOUNDARY-P04-INCONCLUSIVE")
    checks.expect(boundaries.get("pilot04_official_verdict_changed") is False, "BOUNDARY-P04-UNCHANGED")
    checks.expect(boundaries.get("pilot05_proposal_created") is False, "BOUNDARY-NO-P05-PROPOSAL")
    checks.expect(boundaries.get("pilot05_preregistration_created") is False, "BOUNDARY-NO-P05-PREREG")
    checks.expect(boundaries.get("pilot05_preregistration_freeze_authorized") is False, "BOUNDARY-NO-P05-FREEZE")
    checks.expect(boundaries.get("pilot05_formal_run_authorized") is False, "BOUNDARY-NO-P05-FORMAL")
    checks.expect(boundaries.get("pilot05_formal_runner_executed") is False, "BOUNDARY-NO-FORMAL-EXECUTION")
    checks.expect(boundaries.get("production_status") == "NOT IMPLEMENTED", "BOUNDARY-PRODUCTION-NOT-IMPLEMENTED")

    readiness = contract.get("readiness_evaluation", {})
    active_targets = [claim_id for claim_id in ("Q", "M", "P") if claim_id in claim_contracts]
    stored_active = readiness.get("active_theory_supported_targets")
    checks.expect(stored_active == active_targets, "READINESS-ACTIVE-TARGETS")
    checks.expect(readiness.get("active_target_count") == len(active_targets), "READINESS-TARGET-COUNT")
    authoritative_target = readiness.get("authoritative_unique_target")
    ready_tuple_value = readiness.get("ready_tuple", {})
    ready_tuple = ready_tuple_value if isinstance(ready_tuple_value, dict) else {}
    checks.expect(
        set(ready_tuple) == EXPECTED_READY_TUPLE_KEYS
        and all(type(ready_tuple[key]) is bool for key in EXPECTED_READY_TUPLE_KEYS),
        "READINESS-TUPLE-EXACT-BOOLEAN-SCHEMA",
        repr(ready_tuple),
    )
    derived_conclusion = derive_readiness(
        active_targets,
        authoritative_target,
        valid_endpoint=bool(ready_tuple.get("one_valid_endpoint_for_selected_target")),
        unique_dimension=bool(ready_tuple.get("one_consumer_linked_modifiable_dimension")),
        explicit_falsifier=bool(ready_tuple.get("explicit_falsifier_for_selected_target")),
    )
    checks.expect(readiness.get("conclusion") == derived_conclusion, "READINESS-INDEPENDENT-DECISION")
    checks.expect(readiness.get("conclusion") in ALLOWED_CONCLUSIONS, "READINESS-CONCLUSION-ENUM")
    checks.expect(
        len(active_targets) == 3 and authoritative_target is None,
        "READINESS-MULTIPLE-TARGETS-NO-SELECTION",
    )
    checks.expect(
        set(ready_tuple) == EXPECTED_READY_TUPLE_KEYS
        and all(ready_tuple[key] is False for key in EXPECTED_READY_TUPLE_KEYS),
        "READINESS-NOT-READY-TUPLE",
        repr(ready_tuple),
    )
    found_conclusions: list[str] = []
    _collect_allowed_conclusion_values(contract, found_conclusions)
    checks.expect(found_conclusions == [derived_conclusion], "READINESS-EXACTLY-ONE-CONCLUSION", repr(found_conclusions))

    options = contract.get("owner_decision_options", [])
    option_targets = [option.get("selected_target") for option in options if isinstance(option, dict)]
    recommendations = [
        option for option in options if isinstance(option, dict) and option.get("recommendation_status") == "RECOMMENDED"
    ]
    checks.expect(2 <= len(options) <= 3, "OWNER-OPTION-COUNT")
    checks.expect(len(option_targets) == len(set(option_targets)), "OWNER-OPTIONS-MUTUALLY-EXCLUSIVE")
    checks.expect(set(option_targets) == CLAIM_IDS, "OWNER-OPTIONS-COVER-Q-M-P")
    checks.expect(len(recommendations) == 1, "OWNER-EXACTLY-ONE-RECOMMENDATION")
    checks.expect(
        len(recommendations) == 1 and recommendations[0].get("selected_target") == "M",
        "OWNER-EVIDENCE-SUPPORTED-RECOMMENDATION",
    )
    for option in options:
        checks.expect(
            all(isinstance(option.get(key), str) and bool(option[key]) for key in (
                "option_id",
                "selected_target",
                "would_prove",
                "would_not_prove_or_abandons",
                "evidence_support",
                "recommendation_status",
            )),
            "OWNER-OPTION-FIELDS",
            repr(option.get("option_id")),
        )

    authorization = contract.get("authorization_boundary", {})
    checks.expect(
        authorization == EXPECTED_AUTHORIZATION_BOUNDARY,
        "AUTHORIZATION-EXACT-BOUNDARY",
    )
    never_authorized = set(authorization.get("never_authorized_here", []))
    checks.expect("Pilot05 proposal creation" in never_authorized, "AUTH-NO-PROPOSAL")
    checks.expect("Pilot05 preregistration or freeze" in never_authorized, "AUTH-NO-FREEZE")
    checks.expect("Pilot04 or Pilot05 formal execution" in never_authorized, "AUTH-NO-FORMAL")
    checks.expect("production implementation" in never_authorized, "AUTH-NO-PRODUCTION")
    checks.expect("tag or release" in never_authorized, "AUTH-NO-TAG-RELEASE")

    proposed_patches = contract.get("proposed_theory_patches", [])
    checks.expect(isinstance(proposed_patches, list) and bool(proposed_patches), "PROPOSED-PATCHES-PRESENT")
    checks.expect(
        all(item.get("status") == "PROPOSED_ONLY_NOT_APPLIED" for item in proposed_patches if isinstance(item, dict)),
        "PROPOSED-PATCHES-NOT-APPLIED",
    )

    readiness_dir = repo / "experiments/mcsk_v0_pilot_05_readiness"
    forbidden_path_terms = {"prereg", "runner", "seed", "tape", "matrix", "formal", "raw", "results"}
    unexpected_paths: list[str] = []
    if readiness_dir.is_dir():
        for path in readiness_dir.rglob("*"):
            relative = path.relative_to(readiness_dir).as_posix()
            if path.is_dir() and relative == "tests":
                continue
            lowered_parts = {part.lower() for part in Path(relative).parts}
            if any(term in part for part in lowered_parts for term in forbidden_path_terms):
                unexpected_paths.append(relative)
    checks.expect(not unexpected_paths, "NO-FORBIDDEN-P05-ARTIFACT-PATHS", repr(unexpected_paths))

    if not supplied_overrides:
        try:
            dirty_paths = _git_dirty_paths(repo)
            protected_dirty = sorted(path for path in dirty_paths if _is_protected(path))
            checks.expect(not protected_dirty, "PROTECTED-WORKTREE-DIFF-ZERO", repr(protected_dirty))
        except ValidationFailure as exc:
            checks.expect(False, "PROTECTED-WORKTREE-CHECK", str(exc))

    summary.update(
        {
            "definition_plan_sha256": plan_hash,
            "measurement_contract_sha256": contract_hash,
            "source_count": len(sources_by_id),
            "formation": formation_summary,
            "recall_count": len(recall_index),
            "q_reconstruction": q_summary,
            "effective_random_units": len(vector_digests_by_unit),
            "parent_kinds_behavioral_classification": parent_semantics.get("behavioral_classification"),
            "active_targets": active_targets,
            "derived_conclusion": derived_conclusion,
            "pilot04_official_verdict": official_results.get("mechanism_verdict"),
            "production_status": boundaries.get("production_status"),
        }
    )
    return {
        "schema_version": "mcsk-v0-pilot-05-readiness-validation-v1",
        "verdict": "PASS" if not checks.errors else "FAIL",
        "checks_passed": len(checks.passed),
        "errors": checks.errors,
        "summary": summary,
        "formal_runner_executed_by_validator": False,
        "read_only": True,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=".", help="repository root")
    parser.add_argument("--require-pass", action="store_true", help="return nonzero unless validation passes")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    result = validate(Path(args.repo_root))
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    if result["verdict"] != "PASS":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
