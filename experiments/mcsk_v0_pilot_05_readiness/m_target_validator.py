#!/usr/bin/env python3
"""Read-only independent validator for the selected-M readiness reassessment.

This module does not import or execute the Pilot04 runner, verifier, prior
readiness validator, postmortem analyzer, or auditor.  It inspects frozen
source as text/AST and reads frozen JSON/JSONL evidence only.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, BinaryIO, Iterable, Mapping, Sequence


PLAN_REL = "experiments/mcsk_v0_pilot_05_readiness/definition-plan.json"
PLAN_SIDECAR_REL = "experiments/mcsk_v0_pilot_05_readiness/definition-plan.sha256"
CONTRACT_REL = "experiments/mcsk_v0_pilot_05_readiness/measurement-contract.json"
CONTRACT_SIDECAR_REL = "experiments/mcsk_v0_pilot_05_readiness/measurement-contract.sha256"
DECISION_REL = "experiments/mcsk_v0_pilot_05_readiness/owner-decision.json"
DECISION_SIDECAR_REL = "experiments/mcsk_v0_pilot_05_readiness/owner-decision.sha256"
ASSESSMENT_REL = "experiments/mcsk_v0_pilot_05_readiness/m-target-assessment.json"
ASSESSMENT_SIDECAR_REL = "experiments/mcsk_v0_pilot_05_readiness/m-target-assessment.sha256"
PREREG_REL = "experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json"
RUNNER_REL = "experiments/mcsk_v0_pilot_04_execution/runner.py"
FORMATION_REL = "experiments/mcsk_v0_pilot_04_execution/formal/raw/formation.jsonl"
RECALL_REL = "experiments/mcsk_v0_pilot_04_execution/formal/raw/recall.jsonl"

EXPECTED_HASHES = {
    PLAN_REL: "c5b5a5540fd9cf6385c1bd68eb5f463d2ebf42ce0a349bd13608fb6894f908e3",
    CONTRACT_REL: "254e20cb6d00adb654119d28a830d7702f4ab0ab3550d3724501ba906f8c809a",
    DECISION_REL: "1d7f8db5004b5bfd67285080ea1f35b6d017cec7d98ec1502ef9139785cab0c9",
    ASSESSMENT_REL: "a0994f011fb624cd2267d8bb02c27c50ba22aab6f11fabff867996a41c1906f8",
    PREREG_REL: "5c69faa1661f584f854e9febaf14ab1f108816623cd491374c86f74e6eb4c881",
    RUNNER_REL: "4250a017d9d1a89ca87284989ed9ccf8032fa2d03e43a27d7de76c0eaed0ef28",
    FORMATION_REL: "e3cc02e1a278808b7d8bdfe5361bdb94f0ed266bf4f65e855ca110a3ffc9807d",
    RECALL_REL: "2424cb4b1185b1171f3e7ef5752092df760605d7bda041464bbb1947c1b93d2e",
    "docs/theory/mcsk/k0-owner-decisions-evidence.md": "112b280e22f8eadbfa122b5a619512bfa2c137e5ca1a7e4df6668cfab3bafbae",
    "docs/theory/mcsk/k1-causal-kernel.md": "e8ec6d5c1974f233661069028e5a4aaa0c9e1a970c16615ba271f87a5d877659",
    "docs/theory/mcsk/k2-social-reproduction.md": "9247e31f01512a566faf081767d1b42627e570401f132cc73e2c58976e4586ce",
    "docs/theory/mcsk/k3-mining-town-slice.md": "9d5e3abb2df2e07fc722a835458f3b33e146b75913ab5811b623fa4ec0a6500d",
    "docs/theory/mcsk/k4-verification-counterfactuals.md": "c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02",
}

EXPECTED_READY_TUPLE = {
    "authoritative_unique_target": True,
    "one_valid_current_endpoint": False,
    "one_consumer_linked_modifiable_dimension": False,
    "one_explicit_operational_falsifier": False,
    "all_alternative_explanations_have_executable_contrasts": False,
}

EXPECTED_ENDPOINT_RESULTS = {
    "M-SOURCE-STATE-MANIPULATION-CHECK": ("PREREQUISITE_ONLY", False, False),
    "M-FIXED-Q-CONSUMER-DELTA": ("UNMEASURABLE_IN_CURRENT_DATA", False, False),
    "M-FIXED-Q-CONSUMER-DELTA-FUTURE": ("FUTURE_DESIGN_CANDIDATE", False, False),
}

EXPECTED_ALTERNATIVE_GATES = {
    "mechanism_effect_absent": "UNRESOLVED_NO_VALID_M_ENDPOINT",
    "endpoint_insensitive": "UNRESOLVED_NO_CONSUMER_INPUT_OR_POSITIVE_CONTROL",
    "witness_serial_gate_zeroing": "UNRESOLVED_NO_VALID_FIRST_M_ENDPOINT",
    "threshold_or_admission_masking": "UNRESOLVED_NO_GATE_CONDITIONED_M_DOWNSTREAM_ROWS",
    "matrix_random_vector_aliasing": "UNRESOLVED_NO_M_CONTRAST_OR_INDEPENDENT_M_UNITS",
}

FORBIDDEN_IMPORT_PARTS = {"runner", "verifier", "validator", "analyzer", "auditor"}
FORBIDDEN_P05_PATH_TERMS = {"proposal", "prereg", "runner", "seed", "tape", "matrix", "formal", "raw", "results"}


class ValidationFailure(RuntimeError):
    pass


class Checks:
    def __init__(self) -> None:
        self.passed: list[str] = []
        self.errors: list[str] = []

    def expect(self, condition: bool, check_id: str, detail: str = "") -> None:
        if condition:
            self.passed.append(check_id)
        else:
            self.errors.append(f"{check_id}: {detail}" if detail else check_id)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValidationFailure(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> Any:
    raise ValidationFailure(f"non-finite JSON constant: {value}")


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
    if path.is_absolute() or normalized.startswith("/") or ".." in path.parts:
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


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_relative(repo: Path, relative: str, overrides: Mapping[str, bytes]) -> str:
    if _safe_relative(relative) in overrides:
        return sha256_bytes(overrides[_safe_relative(relative)])
    digest = hashlib.sha256()
    with (repo / _safe_relative(relative)).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_sidecar(data: bytes, expected_name: str) -> str:
    try:
        parts = data.decode("ascii").strip().split()
    except UnicodeDecodeError as exc:
        raise ValidationFailure("sidecar is not ASCII") from exc
    if len(parts) != 2 or parts[1].lstrip("*") != expected_name:
        raise ValidationFailure(f"malformed sidecar for {expected_name}")
    digest = parts[0]
    if len(digest) != 64 or digest != digest.lower() or any(char not in "0123456789abcdef" for char in digest):
        raise ValidationFailure(f"invalid SHA-256 for {expected_name}")
    return digest


def iter_jsonl(repo: Path, relative: str, overrides: Mapping[str, bytes]) -> Iterable[dict[str, Any]]:
    with open_relative(repo, relative, overrides) as handle:
        for line_number, raw in enumerate(handle, start=1):
            if not raw.strip():
                raise ValidationFailure(f"{relative}:{line_number}: empty row")
            value = load_json_bytes(raw, f"{relative}:{line_number}")
            if not isinstance(value, dict):
                raise ValidationFailure(f"{relative}:{line_number}: row is not an object")
            yield value


def _function_nodes(source: str) -> dict[str, ast.FunctionDef]:
    tree = ast.parse(source)
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }


def _function_source(source: str, node: ast.FunctionDef) -> str:
    segment = ast.get_source_segment(source, node)
    if segment is None:
        raise ValidationFailure(f"cannot recover source for {node.name}")
    return segment


def _assigned_expression(node: ast.FunctionDef, name: str) -> str | None:
    for item in ast.walk(node):
        if not isinstance(item, ast.Assign):
            continue
        if any(isinstance(target, ast.Name) and target.id == name for target in item.targets):
            return ast.unparse(item.value)
    return None


def derive_m_readiness(
    *,
    selected_target: str | None,
    authoritative: bool,
    valid_endpoint: bool,
    consumer_linked_dimension: bool,
    operational_falsifier: bool,
    executable_alternative_contrasts: bool,
) -> str:
    if selected_target != "M" or not authoritative:
        return "OWNER_THEORY_DECISION_REQUIRED"
    if not valid_endpoint:
        return "NO_VALID_MEASUREMENT"
    if consumer_linked_dimension and operational_falsifier and executable_alternative_contrasts:
        return "READY_FOR_PILOT05_DESIGN"
    return "NO_VALID_MEASUREMENT"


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
        raise ValidationFailure(completed.stderr.strip() or "git status failed")
    return [line[3:].strip().strip('"').replace("\\", "/") for line in completed.stdout.splitlines() if len(line) >= 4]


def validate(repo_root: Path, *, overrides: Mapping[str, bytes] | None = None) -> dict[str, Any]:
    repo = repo_root.resolve()
    supplied = {_safe_relative(key): value for key, value in (overrides or {}).items()}
    checks = Checks()

    try:
        payloads = {
            relative: read_relative(repo, relative, supplied)
            for relative in (PLAN_REL, CONTRACT_REL, DECISION_REL, ASSESSMENT_REL, PREREG_REL, RUNNER_REL)
        }
        plan = load_json_bytes(payloads[PLAN_REL], PLAN_REL)
        contract = load_json_bytes(payloads[CONTRACT_REL], CONTRACT_REL)
        decision = load_json_bytes(payloads[DECISION_REL], DECISION_REL)
        assessment = load_json_bytes(payloads[ASSESSMENT_REL], ASSESSMENT_REL)
        prereg = load_json_bytes(payloads[PREREG_REL], PREREG_REL)
        plan_sidecar = parse_sidecar(read_relative(repo, PLAN_SIDECAR_REL, supplied), "definition-plan.json")
        contract_sidecar = parse_sidecar(read_relative(repo, CONTRACT_SIDECAR_REL, supplied), "measurement-contract.json")
        decision_sidecar = parse_sidecar(read_relative(repo, DECISION_SIDECAR_REL, supplied), "owner-decision.json")
        assessment_sidecar = parse_sidecar(read_relative(repo, ASSESSMENT_SIDECAR_REL, supplied), "m-target-assessment.json")
    except (OSError, ValidationFailure) as exc:
        return {
            "schema_version": "mcsk-v0-pilot-05-m-target-validation-v1",
            "verdict": "FAIL",
            "checks_passed": 0,
            "errors": [f"LOAD-AND-PARSE: {exc}"],
            "formal_runner_executed": False,
        }

    if not all(isinstance(value, dict) for value in (plan, contract, decision, assessment, prereg)):
        return {
            "schema_version": "mcsk-v0-pilot-05-m-target-validation-v1",
            "verdict": "FAIL",
            "checks_passed": 0,
            "errors": ["LOAD-AND-PARSE: all primary JSON values must be objects"],
            "formal_runner_executed": False,
        }

    sidecars = {
        PLAN_REL: plan_sidecar,
        CONTRACT_REL: contract_sidecar,
        DECISION_REL: decision_sidecar,
        ASSESSMENT_REL: assessment_sidecar,
    }
    for relative, expected_hash in EXPECTED_HASHES.items():
        try:
            actual_hash = sha256_relative(repo, relative, supplied)
        except (OSError, ValidationFailure) as exc:
            checks.expect(False, "SOURCE-READ", f"{relative}: {exc}")
            continue
        checks.expect(actual_hash == expected_hash, "SOURCE-EXACT-PIN", relative)
        if relative in sidecars:
            checks.expect(sidecars[relative] == actual_hash, "SIDECAR-MATCH", relative)

    checks.expect(plan.get("schema_version") == "mcsk-v0-pilot-05-readiness-definition-plan-v1", "PLAN-SCHEMA")
    checks.expect(contract.get("schema_version") == "mcsk-v0-pilot-05-readiness-measurement-contract-v1", "CONTRACT-SCHEMA")
    checks.expect(decision.get("schema_version") == "mcsk-v0-pilot-05-owner-target-decision-v1", "DECISION-SCHEMA")
    checks.expect(assessment.get("schema_version") == "mcsk-v0-pilot-05-m-target-assessment-v1", "ASSESSMENT-SCHEMA")

    selection = decision.get("selection", {})
    authority = decision.get("authority", {})
    checks.expect(authority.get("kind") == "EXPLICIT_OWNER_DECISION", "OWNER-AUTHORITY")
    checks.expect(authority.get("utterance") == "那就M", "OWNER-UTTERANCE")
    checks.expect(selection.get("authoritative_unique_target") == "M", "OWNER-SELECTS-M")
    deferred = selection.get("deferred_not_rejected", [])
    checks.expect(
        isinstance(deferred, list)
        and {item.get("target") for item in deferred if isinstance(item, dict)} == {"Q", "P"},
        "OWNER-DEFERS-Q-P",
    )
    authorization = decision.get("authorization", {})
    checks.expect(
        authorization.get("now_authorized") == [
            "M-specific readiness reassessment against the already locked decision algorithm"
        ],
        "OWNER-AUTHORIZES-ASSESSMENT-ONLY",
    )
    not_authorized = set(authorization.get("not_authorized", []))
    checks.expect("Pilot05 preregistration or freeze" in not_authorized, "OWNER-NO-FREEZE")
    checks.expect("Pilot04 or Pilot05 formal execution" in not_authorized, "OWNER-NO-FORMAL")
    checks.expect("production implementation" in not_authorized, "OWNER-NO-PRODUCTION")
    checks.expect("tag or release" in not_authorized, "OWNER-NO-RELEASE")

    readiness_algorithm = plan.get("readiness_algorithm", {})
    decision_order = readiness_algorithm.get("decision_order", [])
    checks.expect(
        isinstance(decision_order, list)
        and any(
            isinstance(item, dict)
            and item.get("conclusion") == "NO_VALID_MEASUREMENT"
            and "current raw/schema and actual consumers contain no endpoint" in item.get("when", "")
            for item in decision_order
        ),
        "LOCKED-NO-VALID-RULE",
    )
    endpoint_rules = plan.get("endpoint_admissibility", {})
    checks.expect(
        endpoint_rules.get("future_endpoint_rule")
        == "An endpoint not present and consumer-traceable in current Pilot04 raw/schema may be recorded only as FUTURE_DESIGN_CANDIDATE and cannot repair or reinterpret Pilot04 evidence.",
        "LOCKED-FUTURE-ENDPOINT-RULE",
    )

    m_contract = contract.get("claim_contracts", {}).get("M", {})
    checks.expect(m_contract.get("claim_id") == "M", "CONTRACT-M-CLAIM")
    checks.expect(m_contract.get("evidence_status") == "UNMEASURABLE_IN_CURRENT_DATA", "CONTRACT-M-UNMEASURABLE")
    contract_endpoints = {
        item.get("id"): item
        for item in m_contract.get("current_endpoints", [])
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    checks.expect(set(contract_endpoints) == set(EXPECTED_ENDPOINT_RESULTS), "CONTRACT-M-ENDPOINT-INVENTORY")
    checks.expect(
        contract_endpoints.get("M-FIXED-Q-CONSUMER-DELTA-FUTURE", {}).get("evidence_status")
        == "FUTURE_DESIGN_CANDIDATE",
        "CONTRACT-M-FUTURE-NOT-CURRENT",
    )
    checks.expect(
        "no candidate/selection/attempt/settlement consumer reads source_identity or private_semantics"
        in m_contract.get("consumers", []),
        "CONTRACT-M-NO-CONSUMER",
    )

    try:
        runner_source = payloads[RUNNER_REL].decode("utf-8")
        functions = _function_nodes(runner_source)
        required = {"simulate_formation", "generate_candidates", "simulate_recall", "_settlement", "execute_design"}
        checks.expect(required <= set(functions), "RUNNER-FUNCTION-INVENTORY")
        generate_node = functions["generate_candidates"]
        generate_source = _function_source(runner_source, generate_node)
        generate_args = [arg.arg for arg in generate_node.args.args]
        checks.expect(generate_args == ["design", "physical", "competition", "arm", "entered"], "CANDIDATE-INPUT-SURFACE")
        checks.expect(
            all(token not in generate_source for token in ("source_identity", "prospective_fragments", "private_semantics", "fwd_admitted")),
            "CANDIDATE-NO-T0-MEMORY-READ",
        )
        recall_node = functions["simulate_recall"]
        recall_source = _function_source(runner_source, recall_node)
        checks.expect(
            '"private_semantics": {"prospective_fragment_available": fwd_admitted}' in recall_source,
            "RECALL-PRIVATE-STATE-RECORDED",
        )
        checks.expect(
            'generate_candidates(design, physical, competition, arm, entered)' in recall_source,
            "RECALL-CANDIDATE-CALL-NO-PRIVATE-ARG",
        )
        checks.expect(
            _assigned_expression(recall_node, "selected")
            == "min(candidates, key=lambda item: (item['attention_u64'], item['signature'])) if candidates else None",
            "SELECTION-EXACT-MAPPING",
        )
        checks.expect(_assigned_expression(recall_node, "operation") == "selected['signature'] if selected else None", "ATTEMPT-EXACT-MAPPING")
        execute_source = _function_source(runner_source, functions["execute_design"])
        checks.expect(
            'admitted = {row["slot"]: row["fwd_admitted"] for row in formation if row["arm"] == "VIS"}' in execute_source,
            "EXECUTE-HANDOFF-FWD-ONLY",
        )
        checks.expect("source_identity" not in execute_source and "prospective_fragments" not in execute_source, "EXECUTE-DROPS-SOURCE-STATE")
        settlement_source = _function_source(runner_source, functions["_settlement"])
        checks.expect("source_identity" not in settlement_source and "private_semantics" not in settlement_source, "SETTLEMENT-NO-MEMORY-READ")
    except (KeyError, SyntaxError, UnicodeDecodeError, ValidationFailure) as exc:
        checks.expect(False, "RUNNER-AST", str(exc))

    arm_specs = prereg.get("r_arm_specs", {})
    arm_families = {item.get("family") for item in arm_specs.values() if isinstance(item, dict)}
    checks.expect("CF-14M" not in arm_families, "PREREG-NO-M-ARM")
    checks.expect(
        not any("source_identity" in json.dumps(item, ensure_ascii=False) for item in arm_specs.values()),
        "PREREG-NO-FIXED-Q-SOURCE-HISTORY-JOIN",
    )

    formation_summary = {"records": 0, "vis": 0, "hid": 0, "vis_admitted": 0, "hid_fragments": 0}
    source_identities: Counter[str] = Counter()
    try:
        for row in iter_jsonl(repo, FORMATION_REL, supplied):
            formation_summary["records"] += 1
            arm = row.get("arm")
            if arm == "VIS":
                formation_summary["vis"] += 1
                formation_summary["vis_admitted"] += int(row.get("fwd_admitted") is True)
            elif arm == "HID":
                formation_summary["hid"] += 1
                formation_summary["hid_fragments"] += len(row.get("prospective_fragments", []))
            for fragment in row.get("prospective_fragments", []):
                source_identities[str(fragment.get("source_identity"))] += 1
    except (OSError, ValidationFailure) as exc:
        checks.expect(False, "FORMATION-READ", str(exc))
    checks.expect(
        formation_summary == {"records": 64, "vis": 32, "hid": 32, "vis_admitted": 17, "hid_fragments": 0},
        "FORMATION-SIGNATURE",
        repr(formation_summary),
    )
    checks.expect(set(source_identities) <= {"B-visible-episode"}, "FORMATION-SOURCE-IDENTITY-VOCAB")

    recall_count = 0
    recall_families: set[str] = set()
    recall_has_source_state = False
    try:
        for row in iter_jsonl(repo, RECALL_REL, supplied):
            recall_count += 1
            recall_families.add(str(row.get("family")))
            if "source_identity" in row or "prospective_fragments" in row:
                recall_has_source_state = True
    except (OSError, ValidationFailure) as exc:
        checks.expect(False, "RECALL-READ", str(exc))
    checks.expect(recall_count == 15360, "RECALL-COUNT", str(recall_count))
    checks.expect("CF-14M" not in recall_families, "RECALL-NO-M-FAMILY")
    checks.expect(not recall_has_source_state, "RECALL-NO-T0-SOURCE-STATE")

    actual_endpoint_results = {
        item.get("endpoint_id"): (
            item.get("current_status"),
            item.get("consumer_chain_complete"),
            item.get("legal_for_m_effect"),
        )
        for item in assessment.get("current_endpoint_audit", [])
        if isinstance(item, dict) and isinstance(item.get("endpoint_id"), str)
    }
    checks.expect(actual_endpoint_results == EXPECTED_ENDPOINT_RESULTS, "ASSESSMENT-ENDPOINT-RESULTS")
    checks.expect(assessment.get("ready_tuple") == EXPECTED_READY_TUPLE, "ASSESSMENT-READY-TUPLE")
    checks.expect(assessment.get("alternative_explanation_gates") == EXPECTED_ALTERNATIVE_GATES, "ASSESSMENT-ALTERNATIVE-GATES")

    derived_valid_endpoint = False
    derived_dimension = False
    derived_falsifier = False
    derived_contrasts = False
    derived_conclusion = derive_m_readiness(
        selected_target=selection.get("authoritative_unique_target"),
        authoritative=authority.get("kind") == "EXPLICIT_OWNER_DECISION",
        valid_endpoint=derived_valid_endpoint,
        consumer_linked_dimension=derived_dimension,
        operational_falsifier=derived_falsifier,
        executable_alternative_contrasts=derived_contrasts,
    )
    stored_decision = assessment.get("decision", {})
    checks.expect(derived_conclusion == "NO_VALID_MEASUREMENT", "INDEPENDENT-M-CONCLUSION")
    checks.expect(stored_decision.get("conclusion") == derived_conclusion, "ASSESSMENT-CONCLUSION-MATCH")
    checks.expect(stored_decision.get("proposal_authorized") is False, "ASSESSMENT-NO-PROPOSAL-AUTH")
    checks.expect(stored_decision.get("proposal_created") is False, "ASSESSMENT-NO-PROPOSAL-CREATED")
    invariants = assessment.get("invariants", {})
    checks.expect(invariants.get("pilot04_official_verdict") == "INCONCLUSIVE", "P04-INCONCLUSIVE")
    checks.expect(invariants.get("pilot04_official_verdict_changed") is False, "P04-UNCHANGED")
    checks.expect(invariants.get("production_status") == "NOT IMPLEMENTED", "PRODUCTION-NOT-IMPLEMENTED")
    checks.expect(invariants.get("formal_runner_executed") is False, "NO-FORMAL-EXECUTION")
    checks.expect(invariants.get("r7_theory_fingerprint_changed") is False, "R7-FINGERPRINT-UNCHANGED")

    readiness_dir = repo / "experiments/mcsk_v0_pilot_05_readiness"
    forbidden_paths: list[str] = []
    for path in readiness_dir.rglob("*"):
        if path.is_dir():
            continue
        relative = path.relative_to(readiness_dir).as_posix()
        if any(term in part.lower() for part in Path(relative).parts for term in FORBIDDEN_P05_PATH_TERMS):
            forbidden_paths.append(relative)
    checks.expect(not forbidden_paths, "NO-FORBIDDEN-P05-ARTIFACT-PATHS", repr(forbidden_paths))

    if not supplied:
        try:
            dirty = _git_dirty_paths(repo)
            allowed_prefixes = (
                "experiments/mcsk_v0_pilot_05_readiness/",
                "docs/theory/mcsk/runs/v0-dh-pilot-05-m-target.md",
                "README.md",
                "docs/theory/mcsk/README.md",
                "docs/theory/mcsk/k5-owner-review-audit.md",
            )
            unexpected = [path for path in dirty if not path.startswith(allowed_prefixes)]
            checks.expect(not unexpected, "WORKTREE-SCOPE", repr(unexpected))
        except ValidationFailure as exc:
            checks.expect(False, "WORKTREE-SCOPE", str(exc))

    return {
        "schema_version": "mcsk-v0-pilot-05-m-target-validation-v1",
        "verdict": "PASS" if not checks.errors else "FAIL",
        "checks_passed": len(checks.passed),
        "errors": checks.errors,
        "summary": {
            "selected_target": selection.get("authoritative_unique_target"),
            "derived_conclusion": derived_conclusion,
            "valid_current_endpoint": derived_valid_endpoint,
            "consumer_linked_dimension": derived_dimension,
            "operational_falsifier": derived_falsifier,
            "formation": formation_summary,
            "recall_count": recall_count,
            "m_family_present": "CF-14M" in recall_families,
        },
        "formal_runner_executed": False,
        "read_only": True,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--require-pass", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    result = validate(Path(args.repo_root))
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 1 if result["verdict"] != "PASS" else 0


if __name__ == "__main__":
    raise SystemExit(main())
