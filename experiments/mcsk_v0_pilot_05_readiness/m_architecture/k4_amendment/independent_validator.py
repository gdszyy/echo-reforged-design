#!/usr/bin/env python3
"""Independent validator for the Owner-authorized Pilot05 M K4 overlay.

The validator never imports or executes classifier.py, architecture.py, a
Pilot04 module, or a formal surface. It independently reconstructs the scoped
truth table and fail-closes on byte, authority, scope, or inventory drift.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence


PREFIX = "experiments/mcsk_v0_pilot_05_readiness/m_architecture/k4_amendment"
THEORY_REL = f"{PREFIX}/k4-m-scoped-conditional-falsifier-amendment.md"
OWNER_REL = f"{PREFIX}/owner-authorization.json"
RULE_REL = f"{PREFIX}/m-scoped-falsifier-rule.json"
CLASSIFIER_REL = f"{PREFIX}/classifier.py"
ASSESSMENT_REL = f"{PREFIX}/amendment-assessment.json"
MANIFEST_REL = f"{PREFIX}/locked-hashes.sha256"

CORE_SHA256 = {
    ASSESSMENT_REL: "b6dfac8494176ab9e4466b895432335759f70921bc1dc1d12b1144eed8352596",
    CLASSIFIER_REL: "57bdab0dc75fc8db76b5069f45ef6ab031217f57f4815a33436c082690f76450",
    THEORY_REL: "8c1c4424f328611ea1635645cf9130943e11612c44ba235fdc53aba5e2084ad8",
    RULE_REL: "38773e17d4149fc5c76dbf246a7f98ea933d82daf7a57f5ccb7c6373237804e6",
    OWNER_REL: "0839fca6557ea6457b4d367d668bd6e96a904b695bf84410d3c234abe1fdbfd1",
}

HISTORICAL_SHA256 = {
    "docs/theory/minimum-complete-society-kernel.md": "1fffdffd59978a4062fe697a30d4cacf635f3f6fa457c4cf962f48744b4ff3b4",
    "docs/theory/mcsk/k0-owner-decisions-evidence.md": "112b280e22f8eadbfa122b5a619512bfa2c137e5ca1a7e4df6668cfab3bafbae",
    "docs/theory/mcsk/k1-causal-kernel.md": "e8ec6d5c1974f233661069028e5a4aaa0c9e1a970c16615ba271f87a5d877659",
    "docs/theory/mcsk/k2-social-reproduction.md": "9247e31f01512a566faf081767d1b42627e570401f132cc73e2c58976e4586ce",
    "docs/theory/mcsk/k3-mining-town-slice.md": "9d5e3abb2df2e07fc722a835458f3b33e146b75913ab5811b623fa4ec0a6500d",
    "docs/theory/mcsk/k4-verification-counterfactuals.md": "c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02",
    "docs/theory/mcsk/k5-owner-review-audit.md": "62947c17d685a0fa7cc8867180720a16a59ae69287ce337e5c5106a875c06f3b",
    "experiments/mcsk_v0_pilot_05_readiness/definition-plan.json": "c5b5a5540fd9cf6385c1bd68eb5f463d2ebf42ce0a349bd13608fb6894f908e3",
    "experiments/mcsk_v0_pilot_05_readiness/measurement-contract.json": "254e20cb6d00adb654119d28a830d7702f4ab0ab3550d3724501ba906f8c809a",
    "experiments/mcsk_v0_pilot_05_readiness/owner-decision.json": "1d7f8db5004b5bfd67285080ea1f35b6d017cec7d98ec1502ef9139785cab0c9",
    "experiments/mcsk_v0_pilot_05_readiness/m-target-assessment.json": "a0994f011fb624cd2267d8bb02c27c50ba22aab6f11fabff867996a41c1906f8",
    "experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture-spec.json": "e63bcfa7b6b748d8fc9c7d01d05ae6d3faf2d990344e1d6de9468c46bc572208",
    "experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture.py": "f658daf1837f4cac1c86a9f35022d8eb3abfade0216b9c91b0c1694eb2f908c9",
    "experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture-assessment.json": "2971c2c7fa29a31f228c38cfde833089ca3dea34888e67cd1c34e7b139ae254f",
    "experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json": "5c69faa1661f584f854e9febaf14ab1f108816623cd491374c86f74e6eb4c881",
    "experiments/mcsk_v0_pilot_04_execution/runner.py": "4250a017d9d1a89ca87284989ed9ccf8032fa2d03e43a27d7de76c0eaed0ef28",
    "experiments/mcsk_v0_pilot_04_execution/verifier.py": "f2987ddeb83d63265b593a7def520daa0560831d61a682cfede8f593810c0dbc",
    "docs/theory/mcsk/runs/v0-dh-pilot-04.md": "6c7925ca3e6ffbfa8355819d21fc83c99dc86715c39415847693a665eff1c6ed",
    "docs/theory/mcsk/runs/v0-dh-pilot-04-postmortem.md": "6c708501de26c5f3a17af81a391573a02947ffb64686c9e4663e5785862a4f11",
}

FORMAL_SHA256 = {
    "experiments/mcsk_v0_pilot_04_execution/formal/RUN-STARTED.json": "927316e31ee6f6c2e7f3ac2d547e8b3bbd44ceaf5bc2d69bc19753bc39f3ced6",
    "experiments/mcsk_v0_pilot_04_execution/formal/audit/independent-audit.json": "f7e2df5c36704fac97c49a95ea3dc96ee1acac48926a2347999c308c5ce4e53a",
    "experiments/mcsk_v0_pilot_04_execution/formal/audit/verifier-ledger.json": "81ff428ddf29d742ec91e22609c22cfd8bd865a79674bff2cdff9f0ebf119695",
    "experiments/mcsk_v0_pilot_04_execution/formal/audit/verifier-stderr.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "experiments/mcsk_v0_pilot_04_execution/formal/environment.json": "4e5a64d30671004ca6609b7ab559e4c40fddd3bdbaff4e5f293a83116a0cb05e",
    "experiments/mcsk_v0_pilot_04_execution/formal/execution-ledger.json": "c1d7e7fd3acf6d652b7cc4b6110634a4e95892b287f2d9fbe5aeb5ba953ac719",
    "experiments/mcsk_v0_pilot_04_execution/formal/formal_stderr.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "experiments/mcsk_v0_pilot_04_execution/formal/formal_stdout.log": "e58e332706782e9d1bec6fe7837ce6073035fad6b34de3b9f0e26ad29927ad1b",
    "experiments/mcsk_v0_pilot_04_execution/formal/hashes.sha256": "8fa8d1505153177cc604c7f0a001675d9dc5d23c258a69581d46ac000f124480",
    "experiments/mcsk_v0_pilot_04_execution/formal/manifest.json": "731021d4437013a154f58523e273ccd07e7359144c7b1cdcae6dbef332ca5f0c",
    "experiments/mcsk_v0_pilot_04_execution/formal/raw/formation.jsonl": "e3cc02e1a278808b7d8bdfe5361bdb94f0ed266bf4f65e855ca110a3ffc9807d",
    "experiments/mcsk_v0_pilot_04_execution/formal/raw/recall.jsonl": "2424cb4b1185b1171f3e7ef5752092df760605d7bda041464bbb1947c1b93d2e",
    "experiments/mcsk_v0_pilot_04_execution/formal/results/runner-results.json": "e46e50d5428d654800c7e4328f7255e78efabe333c9d1f9fffa130cc1ad477a3",
}

EXPECTED_INTEGRITY_GATES = (
    "AMENDMENT_AND_SUPPORT_IDENTITY_FROZEN",
    "NO_POST_HOC_UNIT_OR_ENDPOINT_SELECTION",
    "ENDPOINT_IDENTITY_FROZEN",
    "EXACT_PREDECLARED_UNIT_INVENTORY",
    "CONTAMINATION_DISCLOSURE_COMPLETE",
    "RAW_INVENTORY_AND_REPORTING_INTEGRITY",
)
EXPECTED_SUPPORT_GATES = (
    "UNIQUE_SOURCE_IDENTITY_INTERVENTION",
    "FIXED_Q_EQUALITY",
    "SOURCE_STATE_MANIPULATION_SUCCEEDED",
    "NAMED_CONSUMER_TRACE_OBSERVED",
    "INDEPENDENT_ENDPOINT_SENSITIVITY_PASSED",
    "NO_SOURCE_CONTAMINATION",
    "ADMISSION_SUPPORTED",
    "THRESHOLD_HANDLING_SUPPORTED",
    "RANDOM_DEPENDENCE_ACCOUNTED",
    "COMPLETE_PREDECLARED_ELIGIBLE_UNITS",
)
EXPECTED_ENDPOINT = "M-FIXED-Q-CONSUMER-ACTIVE-CANDIDATE-SEMANTIC-DELTA"
EXPECTED_FIELDS = (
    "signature",
    "primitives",
    "operation_intent",
    "local_change",
    "expected_observable",
    "target_actor_id",
)
EXPECTED_OUTCOMES = {
    "M_FALSIFIED_WITHIN_SUPPORT",
    "M_NOT_FALSIFIED_WITHIN_SUPPORT",
    "INCONCLUSIVE",
    "INVALID",
}
FORBIDDEN_PILOT05_PATH_TERMS = {
    "proposal",
    "prereg",
    "runner",
    "seed",
    "tape",
    "matrix",
    "formal",
    "raw",
    "results",
}


class ValidationFailure(RuntimeError):
    """Raised for malformed input or unsafe repository access."""


class Checks:
    def __init__(self) -> None:
        self.passed: list[str] = []
        self.errors: list[str] = []

    def expect(self, condition: bool, code: str, detail: str = "") -> None:
        if condition:
            self.passed.append(code)
        else:
            self.errors.append(f"{code}{': ' + detail if detail else ''}")


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _reject_constant(value: str) -> None:
    raise ValidationFailure(f"non-finite JSON constant: {value}")


def _object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValidationFailure(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _load_json(payload: bytes, label: str) -> dict[str, Any]:
    try:
        value = json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=_object_pairs,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationFailure(f"{label}: invalid strict JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise ValidationFailure(f"{label}: top-level object required")
    return value


def _safe_path(repo: Path, relative: str) -> Path:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValidationFailure(f"unsafe relative path: {relative}")
    target = (repo / path).resolve()
    try:
        target.relative_to(repo)
    except ValueError as exc:
        raise ValidationFailure(f"path escapes repository: {relative}") from exc
    return target


def _read(
    repo: Path,
    relative: str,
    overrides: Mapping[str, bytes | None] | None,
) -> bytes:
    if overrides is not None and relative in overrides:
        payload = overrides[relative]
        if payload is None:
            raise ValidationFailure(f"required file virtually deleted: {relative}")
        return payload
    return _safe_path(repo, relative).read_bytes()


def _formal_snapshot(
    repo: Path,
    overrides: Mapping[str, bytes | None] | None,
) -> dict[str, str]:
    prefix = "experiments/mcsk_v0_pilot_04_execution/formal/"
    directory = _safe_path(repo, prefix.rstrip("/"))
    paths = {
        path.relative_to(repo).as_posix()
        for path in directory.rglob("*")
        if path.is_file()
    }
    if overrides:
        for relative, payload in overrides.items():
            if relative.startswith(prefix):
                if payload is None:
                    paths.discard(relative)
                else:
                    paths.add(relative)
    return {relative: _sha256(_read(repo, relative, overrides)) for relative in sorted(paths)}


def _pilot05_paths(
    repo: Path,
    overrides: Mapping[str, bytes | None] | None,
) -> set[str]:
    paths = {
        path.relative_to(repo).as_posix()
        for path in (repo / "experiments/mcsk_v0_pilot_05_readiness").rglob("*")
        if path.is_file()
    }
    if overrides:
        for relative, payload in overrides.items():
            if relative.startswith("experiments/mcsk_v0_pilot_05_readiness/"):
                if payload is None:
                    paths.discard(relative)
                else:
                    paths.add(relative)
    return paths


def _find_patch(contract: Mapping[str, Any], patch_id: str) -> Mapping[str, Any] | None:
    stack: list[Any] = [contract]
    while stack:
        current = stack.pop()
        if isinstance(current, Mapping):
            if current.get("id") == patch_id:
                return current
            stack.extend(current.values())
        elif isinstance(current, list):
            stack.extend(current)
    return None


def _manifest_payload() -> bytes:
    order = (ASSESSMENT_REL, CLASSIFIER_REL, THEORY_REL, RULE_REL, OWNER_REL)
    lines = [f"{CORE_SHA256[path]}  {Path(path).name}\n" for path in order]
    return "".join(lines).encode("ascii")


def _classifier_ast_checks(payload: bytes, checks: Checks) -> None:
    try:
        source = payload.decode("utf-8")
        tree = ast.parse(source)
    except (UnicodeDecodeError, SyntaxError) as exc:
        checks.expect(False, "CLASSIFIER-AST-PARSE", str(exc))
        return

    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    checks.expect(imports <= {"__future__", "typing"}, "CLASSIFIER-IMPORTS-PURE", repr(sorted(imports)))

    functions = {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    classify = functions.get("classify")
    args = [arg.arg for arg in classify.args.args] if isinstance(classify, ast.FunctionDef) else []
    checks.expect(args == ["evidence", "rule"], "CLASSIFIER-SIGNATURE", repr(args))

    calls: set[str] = set()
    string_constants: set[str] = set()
    has_projection_inequality = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                calls.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                calls.add(node.func.attr)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            string_constants.add(node.value)
        if (
            isinstance(node, ast.Compare)
            and isinstance(node.left, ast.Name)
            and node.left.id == "left"
            and len(node.ops) == 1
            and isinstance(node.ops[0], ast.NotEq)
            and len(node.comparators) == 1
            and isinstance(node.comparators[0], ast.Name)
            and node.comparators[0].id == "right"
        ):
            has_projection_inequality = True
    forbidden_calls = {
        "open",
        "read_text",
        "read_bytes",
        "write_text",
        "write_bytes",
        "eval",
        "exec",
        "compile",
        "__import__",
        "system",
        "Popen",
        "run",
    }
    checks.expect(not calls.intersection(forbidden_calls), "CLASSIFIER-NO-IO-OR-EXEC", repr(sorted(calls.intersection(forbidden_calls))))
    checks.expect("endpoint_deltas" not in string_constants, "CLASSIFIER-NO-CALLER-DELTA")
    checks.expect(
        {"left_projection_sha256", "right_projection_sha256"}.issubset(string_constants),
        "CLASSIFIER-READS-PROJECTION-HASHES",
    )
    checks.expect(has_projection_inequality, "CLASSIFIER-DERIVES-HASH-INEQUALITY")


def _valid_hash(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _independent_classify(evidence: Mapping[str, Any], rule: Mapping[str, Any]) -> str:
    scope = rule["scope"]
    if (
        evidence.get("amendment_id") != rule.get("amendment_id")
        or evidence.get("target") != scope.get("primary_target")
        or evidence.get("pilot_scope") != scope.get("pilot_scope")
        or evidence.get("evidence_class") != scope.get("eligible_evidence_class")
    ):
        return "INVALID"

    integrity = evidence.get("integrity_gates", {})
    support = evidence.get("support_gates", {})
    if set(integrity) != set(EXPECTED_INTEGRITY_GATES):
        raise ValidationFailure("independent truth case integrity inventory drift")
    if set(support) != set(EXPECTED_SUPPORT_GATES):
        raise ValidationFailure("independent truth case support inventory drift")
    if any(integrity[gate_id] == "BREACH" for gate_id in EXPECTED_INTEGRITY_GATES):
        return "INVALID"
    if any(integrity[gate_id] != "PASS" for gate_id in EXPECTED_INTEGRITY_GATES):
        return "INCONCLUSIVE"
    if any(support[gate_id] != "PASS" for gate_id in EXPECTED_SUPPORT_GATES):
        return "INCONCLUSIVE"

    unit_ids = evidence.get("predeclared_unit_ids")
    endpoint_ids = evidence.get("predeclared_endpoint_ids")
    units = evidence.get("units")
    if (
        not isinstance(unit_ids, list)
        or not unit_ids
        or len(set(unit_ids)) != len(unit_ids)
        or endpoint_ids != [EXPECTED_ENDPOINT]
        or not isinstance(units, list)
    ):
        return "INVALID"
    actual_ids = [unit.get("unit_id") for unit in units if isinstance(unit, Mapping)]
    if len(actual_ids) != len(units) or len(set(actual_ids)) != len(actual_ids) or set(actual_ids) != set(unit_ids):
        return "INVALID"

    any_delta = False
    for unit in units:
        if set(unit) != {"unit_id", "eligible", "consumer_active", "endpoint_observations"}:
            return "INVALID"
        if unit.get("eligible") is not True or unit.get("consumer_active") is not True:
            return "INVALID"
        observations = unit.get("endpoint_observations")
        if not isinstance(observations, Mapping) or set(observations) != {EXPECTED_ENDPOINT}:
            return "INVALID"
        observation = observations[EXPECTED_ENDPOINT]
        if not isinstance(observation, Mapping) or set(observation) != {
            "left_projection_sha256",
            "right_projection_sha256",
        }:
            return "INVALID"
        left = observation["left_projection_sha256"]
        right = observation["right_projection_sha256"]
        if not _valid_hash(left) or not _valid_hash(right):
            raise ValidationFailure("independent truth case malformed projection hash")
        any_delta = any_delta or left != right
    return "M_NOT_FALSIFIED_WITHIN_SUPPORT" if any_delta else "M_FALSIFIED_WITHIN_SUPPORT"


def _truth_case(rule: Mapping[str, Any], delta: bool = False) -> dict[str, Any]:
    endpoint = rule["authorized_endpoint_contract"]["endpoint_ids"][0]
    return {
        "amendment_id": rule["amendment_id"],
        "target": "M",
        "pilot_scope": "FUTURE_PILOT05_ONLY",
        "evidence_class": "FUTURE_PILOT05_M_EMPIRICAL_FROZEN_BATCH",
        "integrity_gates": {gate_id: "PASS" for gate_id in EXPECTED_INTEGRITY_GATES},
        "support_gates": {gate_id: "PASS" for gate_id in EXPECTED_SUPPORT_GATES},
        "predeclared_unit_ids": ["UNIT-01", "UNIT-02"],
        "predeclared_endpoint_ids": [endpoint],
        "units": [
            {
                "unit_id": "UNIT-01",
                "eligible": True,
                "consumer_active": True,
                "endpoint_observations": {
                    endpoint: {
                        "left_projection_sha256": "a" * 64,
                        "right_projection_sha256": "b" * 64 if delta else "a" * 64,
                    }
                },
            },
            {
                "unit_id": "UNIT-02",
                "eligible": True,
                "consumer_active": True,
                "endpoint_observations": {
                    endpoint: {
                        "left_projection_sha256": "c" * 64,
                        "right_projection_sha256": "c" * 64,
                    }
                },
            },
        ],
    }


def validate(
    repo_root: str | Path,
    overrides: Mapping[str, bytes | None] | None = None,
) -> dict[str, Any]:
    repo = Path(repo_root).resolve()
    checks = Checks()

    try:
        formal_before = _formal_snapshot(repo, overrides)
        checks.expect(formal_before == FORMAL_SHA256, "FORMAL-INVENTORY-EXACT-BEFORE")
    except (OSError, ValidationFailure) as exc:
        formal_before = {}
        checks.expect(False, "FORMAL-INVENTORY-BEFORE", str(exc))

    payloads: dict[str, bytes] = {}
    for relative, expected in {**HISTORICAL_SHA256, **CORE_SHA256}.items():
        try:
            payload = _read(repo, relative, overrides)
            payloads[relative] = payload
            checks.expect(_sha256(payload) == expected, f"HASH-{relative}")
        except (OSError, ValidationFailure) as exc:
            checks.expect(False, f"READ-{relative}", str(exc))

    try:
        manifest = _read(repo, MANIFEST_REL, overrides)
        checks.expect(manifest == _manifest_payload(), "LOCKED-MANIFEST-EXACT")
    except (OSError, ValidationFailure) as exc:
        checks.expect(False, "LOCKED-MANIFEST-READ", str(exc))

    try:
        owner = _load_json(payloads[OWNER_REL], OWNER_REL)
        rule = _load_json(payloads[RULE_REL], RULE_REL)
        assessment = _load_json(payloads[ASSESSMENT_REL], ASSESSMENT_REL)
        contract = _load_json(
            payloads["experiments/mcsk_v0_pilot_05_readiness/measurement-contract.json"],
            "measurement contract",
        )
        old_spec = _load_json(
            payloads["experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture-spec.json"],
            "architecture spec",
        )
        old_assessment = _load_json(
            payloads["experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture-assessment.json"],
            "architecture assessment",
        )
    except (KeyError, ValidationFailure) as exc:
        return {
            "schema_version": "mcsk-v0-pilot-05-k4-m-amendment-independent-validation-v1",
            "verdict": "FAIL",
            "checks_passed": len(checks.passed),
            "errors": checks.errors + [str(exc)],
            "classifier_imported_or_executed": False,
            "architecture_imported_or_executed": False,
            "formal_module_imported_or_executed": False,
            "read_only": True,
        }

    authority = owner.get("authority", {})
    authorization = owner.get("authorization", {})
    invariants = owner.get("invariants", {})
    checks.expect(owner.get("schema_version") == "mcsk-v0-pilot-05-k4-m-owner-authorization-v1", "OWNER-SCHEMA")
    checks.expect(authority.get("kind") == "EXPLICIT_OWNER_AUTHORIZATION" and authority.get("utterance") == "授权", "OWNER-EXPLICIT-UTTERANCE")
    checks.expect("selected M target" in authority.get("decision_presented", ""), "OWNER-DECISION-CONTEXT-M")
    checks.expect(owner.get("binding_context", {}).get("selected_primary_target") == "M", "OWNER-TARGET-M-ONLY")
    checks.expect(len(authorization.get("now_authorized", [])) == 3, "OWNER-AUTHORIZED-INVENTORY")
    not_authorized = " ".join(authorization.get("not_authorized", [])).lower()
    checks.expect(all(token in not_authorized for token in ("proposal", "preregistration", "formal", "production", "tag", "release")), "OWNER-NO-AUTHORIZATION-BROADENING")
    checks.expect(invariants.get("pilot04_official_verdict") == "INCONCLUSIVE" and invariants.get("pilot04_official_verdict_changed") is False, "OWNER-P04-INCONCLUSIVE")
    checks.expect(invariants.get("q_or_p_rule_changed") is False and invariants.get("empirical_m_result_created") is False, "OWNER-NO-QP-OR-RESULT")

    checks.expect(rule.get("schema_version") == "mcsk-v0-pilot-05-k4-m-scoped-falsifier-rule-v1", "RULE-SCHEMA")
    checks.expect(rule.get("amendment_id") == "K4-M-SCOPED-CONDITIONAL-FALSIFIER-2026-07-20-A1", "RULE-ID")
    checks.expect(rule.get("status") == "EFFECTIVE_OWNER_AUTHORIZED_SCOPED_OVERLAY", "RULE-EFFECTIVE")
    checks.expect(rule.get("authority", {}).get("owner_authorization_sha256") == CORE_SHA256[OWNER_REL], "RULE-OWNER-BINDING")
    base = rule.get("base_contract", {})
    checks.expect(base.get("version") == "MCSK-ORC-2026-07-15-r7" and base.get("sha256") == HISTORICAL_SHA256["docs/theory/mcsk/k4-verification-counterfactuals.md"], "RULE-R7-BASE-BINDING")
    scope = rule.get("scope", {})
    checks.expect(scope.get("primary_target") == "M" and scope.get("pilot_scope") == "FUTURE_PILOT05_ONLY", "RULE-M-P05-SCOPE")
    checks.expect(scope.get("q_status") == scope.get("p_status") == "DEFERRED_UNCHANGED", "RULE-QP-UNCHANGED")
    checks.expect(scope.get("pilot04_status") == "HISTORICAL_OFFICIAL_INCONCLUSIVE_UNCHANGED" and scope.get("synthetic_architecture_fixture_eligible") is False, "RULE-EXCLUDES-P04-SYNTHETIC")
    precedence = rule.get("precedence", {})
    checks.expect(precedence.get("mode") == "SCOPED_OVERLAY" and precedence.get("otherwise") == "The r7 K4 text remains authoritative.", "RULE-SCOPED-PRECEDENCE")
    checks.expect(precedence.get("version_effect") == "NO_R7_BYTE_REWRITE_AND_NO_FULL_R8_BASELINE", "RULE-NO-R8-CLAIM")

    endpoint = rule.get("authorized_endpoint_contract", {})
    checks.expect(endpoint.get("consumer_id") == "join_source_memory_with_fixed_q", "RULE-NAMED-CONSUMER")
    checks.expect(endpoint.get("endpoint_ids") == [EXPECTED_ENDPOINT], "RULE-ONE-AUTHORIZED-ENDPOINT")
    checks.expect(endpoint.get("stage") == "FIRST_Q_ON_CANDIDATE_BOUNDARY_PRE_RANDOM_PRE_SELECTION", "RULE-ENDPOINT-STAGE")
    checks.expect(tuple(endpoint.get("projection_fields", [])) == EXPECTED_FIELDS, "RULE-ENDPOINT-FIELDS")
    checks.expect(endpoint.get("caller_supplied_delta_forbidden") is True and endpoint.get("candidate_id_or_lineage_proxy_forbidden") is True, "RULE-NO-DELTA-OR-PROXY")
    checks.expect(endpoint.get("later_endpoint_requires_separate_qualification_and_authority") is True, "RULE-NO-LATER-ENDPOINT-BROADENING")

    gates = rule.get("gate_contract", {})
    checks.expect(tuple(gates.get("integrity_gate_ids", [])) == EXPECTED_INTEGRITY_GATES, "RULE-INTEGRITY-GATES")
    checks.expect(tuple(gates.get("support_gate_ids", [])) == EXPECTED_SUPPORT_GATES, "RULE-SUPPORT-GATES")
    checks.expect(set(gates.get("status_values", [])) == {"PASS", "NOT_PROVED", "BREACH"}, "RULE-GATE-STATUS-VALUES")
    checks.expect("INCONCLUSIVE" in gates.get("unproved_rule", "") and "BREACH" in gates.get("integrity_breach_rule", ""), "RULE-FAIL-CLOSED-GATES")
    checks.expect("schema errors" in gates.get("malformed_input_rule", ""), "RULE-MALFORMED-OUTSIDE-VERDICT")
    matrix_contract = rule.get("endpoint_matrix_contract", {})
    checks.expect(matrix_contract.get("nonempty_support_required") is True and matrix_contract.get("exact_unit_inventory_required") is True, "RULE-NONEMPTY-EXACT-SUPPORT")
    checks.expect(matrix_contract.get("endpoint_delta_type") == "DERIVED_FROM_PROJECTION_SHA256_INEQUALITY", "RULE-DELTA-DERIVED")
    checks.expect(set(rule.get("outcomes", {})) == EXPECTED_OUTCOMES, "RULE-FOUR-OUTCOMES")
    boundary = rule.get("authorization_boundary", {})
    checks.expect(all(boundary.get(key) is False for key in ("pilot05_proposal_authorized", "pilot05_preregistration_authorized", "pilot05_formal_execution_authorized", "production_implementation_authorized")), "RULE-NO-AUTHORIZATION-BROADENING")
    checks.expect(boundary.get("current_empirical_m_verdict") == "NOT_AVAILABLE_NO_PILOT05_BATCH", "RULE-NO-CURRENT-M-VERDICT")

    bindings = assessment.get("bindings", {})
    checks.expect(bindings.get("theory_amendment_sha256") == CORE_SHA256[THEORY_REL], "ASSESSMENT-THEORY-BINDING")
    checks.expect(bindings.get("owner_authorization_sha256") == CORE_SHA256[OWNER_REL], "ASSESSMENT-OWNER-BINDING")
    checks.expect(bindings.get("rule_sha256") == CORE_SHA256[RULE_REL], "ASSESSMENT-RULE-BINDING")
    checks.expect(bindings.get("classifier_sha256") == CORE_SHA256[CLASSIFIER_REL], "ASSESSMENT-CLASSIFIER-BINDING")
    activation = assessment.get("activation", {})
    checks.expect(activation.get("status") == "EFFECTIVE_OWNER_AUTHORIZED_SCOPED_OVERLAY" and activation.get("activation_conclusion") == "K4_M_SCOPED_CONDITIONAL_FALSIFIER_EFFECTIVE", "ASSESSMENT-ACTIVATION")
    checks.expect(all(activation.get(key) is False for key in ("base_r7_rewritten", "full_r8_baseline_created", "q_rule_changed", "p_rule_changed")), "ASSESSMENT-NO-BASE-OR-QP-CHANGE")
    current = assessment.get("current_state", {})
    checks.expect(current.get("technical_architecture") == "M_MEASUREMENT_ARCHITECTURE_QUALIFIED" and current.get("governance_rule") == "K4_M_SCOPED_CONDITIONAL_FALSIFIER_EFFECTIVE", "ASSESSMENT-CURRENT-LAYERS")
    checks.expect(current.get("current_empirical_m_verdict") == "NOT_AVAILABLE_NO_PILOT05_BATCH", "ASSESSMENT-NO-EMPIRICAL-VERDICT")
    checks.expect(current.get("current_overall_conclusion") == "READY_FOR_SEPARATE_PILOT05_PROPOSAL_DECISION", "ASSESSMENT-NEXT-DECISION")
    checks.expect(all(current.get(key) is False for key in ("pilot05_proposal_authorized", "pilot05_proposal_created", "pilot05_preregistration_authorized", "pilot05_formal_execution_authorized", "production_implementation_authorized")), "ASSESSMENT-NO-AUTHORIZATION-BROADENING")
    historical = assessment.get("historical_evidence", {})
    checks.expect(historical.get("measurement_contract_patch_status_remains_historical") == "PROPOSED_ONLY_NOT_APPLIED" and historical.get("effective_rule_source") == "OWNER_AUTHORIZED_SCOPED_OVERLAY", "ASSESSMENT-HISTORICAL-PLUS-OVERLAY")
    checks.expect(historical.get("pilot04_official_verdict") == "INCONCLUSIVE" and historical.get("pilot04_official_verdict_changed") is False, "ASSESSMENT-P04-INCONCLUSIVE")

    old_patch = _find_patch(contract, "PROPOSED-K4-CONDITIONAL-FALSIFIERS")
    checks.expect(isinstance(old_patch, Mapping) and old_patch.get("status") == "PROPOSED_ONLY_NOT_APPLIED", "HISTORICAL-CONTRACT-PATCH-UNCHANGED")
    checks.expect(old_spec.get("conditional_falsifier", {}).get("current_k4_authority") == "NOT_EFFECTIVE", "HISTORICAL-ARCH-SPEC-SNAPSHOT")
    checks.expect(old_assessment.get("decision", {}).get("current_overall_conclusion") == "OWNER_THEORY_GOVERNANCE_DECISION_REQUIRED", "HISTORICAL-ARCH-ASSESSMENT-SNAPSHOT")

    theory = payloads[THEORY_REL].decode("utf-8")
    checks.expect("OWNER AUTHORIZED / EFFECTIVE" in theory and "窄范围权威增补层" in theory, "THEORY-AUTHORITY-AND-SCOPE")
    checks.expect(EXPECTED_ENDPOINT in theory and "FIRST_Q_ON_CANDIDATE_BOUNDARY_PRE_RANDOM_PRE_SELECTION" not in theory, "THEORY-ENDPOINT-HUMAN-BOUNDARY")
    checks.expect(all(outcome in theory for outcome in EXPECTED_OUTCOMES), "THEORY-FOUR-OUTCOMES")
    checks.expect("合成架构 fixture" in theory and "当前没有 Pilot05 empirical batch" in theory, "THEORY-NO-SYNTHETIC-OR-CURRENT-CLAIM")

    _classifier_ast_checks(payloads[CLASSIFIER_REL], checks)

    try:
        zero_case = _truth_case(rule, delta=False)
        delta_case = _truth_case(rule, delta=True)
        checks.expect(_independent_classify(zero_case, rule) == "M_FALSIFIED_WITHIN_SUPPORT", "TRUTH-ALL-ZERO-FALSIFIED")
        checks.expect(_independent_classify(delta_case, rule) == "M_NOT_FALSIFIED_WITHIN_SUPPORT", "TRUTH-ANY-DELTA-NOT-FALSIFIED")
        for gate_id in EXPECTED_SUPPORT_GATES:
            case = _truth_case(rule)
            case["support_gates"][gate_id] = "NOT_PROVED"
            checks.expect(_independent_classify(case, rule) == "INCONCLUSIVE", f"TRUTH-SUPPORT-NOT-PROVED-{gate_id}")
        for gate_id in EXPECTED_INTEGRITY_GATES:
            unproved_case = _truth_case(rule)
            unproved_case["integrity_gates"][gate_id] = "NOT_PROVED"
            checks.expect(_independent_classify(unproved_case, rule) == "INCONCLUSIVE", f"TRUTH-INTEGRITY-NOT-PROVED-{gate_id}")
            breach_case = _truth_case(rule)
            breach_case["integrity_gates"][gate_id] = "BREACH"
            checks.expect(_independent_classify(breach_case, rule) == "INVALID", f"TRUTH-INTEGRITY-BREACH-{gate_id}")
        outside = _truth_case(rule)
        outside["evidence_class"] = "SYNTHETIC_INTERFACE_QUALIFICATION_ONLY"
        checks.expect(_independent_classify(outside, rule) == "INVALID", "TRUTH-SYNTHETIC-INVALID")
        empty = _truth_case(rule)
        empty["predeclared_unit_ids"] = []
        empty["units"] = []
        checks.expect(_independent_classify(empty, rule) == "INVALID", "TRUTH-EMPTY-SUPPORT-INVALID")
        wrong_endpoint = _truth_case(rule)
        wrong_endpoint["predeclared_endpoint_ids"] = ["LATER-BEHAVIOR-PROXY"]
        checks.expect(_independent_classify(wrong_endpoint, rule) == "INVALID", "TRUTH-LATER-ENDPOINT-INVALID")
        reversed_units = _truth_case(rule, delta=True)
        reversed_units["units"].reverse()
        checks.expect(_independent_classify(reversed_units, rule) == "M_NOT_FALSIFIED_WITHIN_SUPPORT", "TRUTH-UNIT-ORDER-INVARIANT")
    except (KeyError, TypeError, ValidationFailure) as exc:
        checks.expect(False, "INDEPENDENT-TRUTH-TABLE", str(exc))

    try:
        paths = _pilot05_paths(repo, overrides)
        forbidden = sorted(
            relative
            for relative in paths
            if any(term in part.lower() for part in Path(relative).parts for term in FORBIDDEN_PILOT05_PATH_TERMS)
        )
        checks.expect(not forbidden, "NO-FORBIDDEN-PILOT05-PATHS", repr(forbidden))
    except OSError as exc:
        checks.expect(False, "PILOT05-PATH-SCAN", str(exc))

    try:
        root_readme = _read(repo, "README.md", overrides).decode("utf-8")
        mcsk_readme = _read(repo, "docs/theory/mcsk/README.md", overrides).decode("utf-8")
        report = _read(repo, "docs/theory/mcsk/runs/v0-dh-pilot-05-m-target.md", overrides).decode("utf-8")
        checks.expect(all("K4_M_SCOPED_CONDITIONAL_FALSIFIER_EFFECTIVE" in text for text in (root_readme, mcsk_readme, report)), "CURRENT-INDEXES-EFFECTIVE")
        checks.expect(all("proposal" in text.lower() for text in (root_readme, mcsk_readme, report)), "CURRENT-INDEXES-PROPOSAL-BOUNDARY")
    except (OSError, UnicodeDecodeError, ValidationFailure) as exc:
        checks.expect(False, "CURRENT-INDEX-READ", str(exc))

    try:
        formal_after = _formal_snapshot(repo, overrides)
        checks.expect(formal_after == formal_before == FORMAL_SHA256, "FORMAL-INVENTORY-EXACT-AFTER")
    except (OSError, ValidationFailure) as exc:
        checks.expect(False, "FORMAL-INVENTORY-AFTER", str(exc))

    return {
        "schema_version": "mcsk-v0-pilot-05-k4-m-amendment-independent-validation-v1",
        "verdict": "PASS" if not checks.errors else "FAIL",
        "checks_passed": len(checks.passed),
        "errors": checks.errors,
        "summary": {
            "authority_model": "R7_BASE_PLUS_M_SCOPED_OVERLAY",
            "amendment_status": rule.get("status"),
            "activation_conclusion": assessment.get("activation", {}).get("activation_conclusion"),
            "current_empirical_m_verdict": assessment.get("current_state", {}).get("current_empirical_m_verdict"),
            "next_gate": assessment.get("current_state", {}).get("current_overall_conclusion"),
            "authorized_endpoint": endpoint.get("endpoint_ids", [None])[0],
            "formal_inventory_count": len(formal_before),
        },
        "classifier_imported_or_executed": False,
        "architecture_imported_or_executed": False,
        "formal_module_imported_or_executed": False,
        "read_only": True,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=".", help="repository root")
    parser.add_argument("--require-pass", action="store_true", help="exit nonzero unless validation passes")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        result = validate(args.repo_root)
    except (OSError, ValidationFailure, ValueError) as exc:
        result = {
            "schema_version": "mcsk-v0-pilot-05-k4-m-amendment-independent-validation-v1",
            "verdict": "FAIL",
            "checks_passed": 0,
            "errors": [str(exc)],
            "classifier_imported_or_executed": False,
            "architecture_imported_or_executed": False,
            "formal_module_imported_or_executed": False,
            "read_only": True,
        }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result["verdict"] == "PASS" or not args.require_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
