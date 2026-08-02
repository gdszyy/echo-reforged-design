#!/usr/bin/env python3
"""Independent, read-only validator for the Pilot05 M measurement architecture.

The validator does not import or execute architecture.py, any Pilot04 execution
module, or any formal surface. It independently reconstructs all synthetic
qualification pairs and fail-closes on protected-byte or governance drift.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence


SPEC_REL = "experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture-spec.json"
SPEC_SIDECAR_REL = "experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture-spec.sha256"
SOURCE_REL = "experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture.py"
ASSESSMENT_REL = "experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture-assessment.json"
ASSESSMENT_SIDECAR_REL = "experiments/mcsk_v0_pilot_05_readiness/m_architecture/architecture-assessment.sha256"

SPEC_SHA256 = "e63bcfa7b6b748d8fc9c7d01d05ae6d3faf2d990344e1d6de9468c46bc572208"
SOURCE_SHA256 = "f658daf1837f4cac1c86a9f35022d8eb3abfade0216b9c91b0c1694eb2f908c9"
ASSESSMENT_SHA256 = "2971c2c7fa29a31f228c38cfde833089ca3dea34888e67cd1c34e7b139ae254f"

PROTECTED_SHA256 = {
    "docs/theory/minimum-complete-society-kernel.md": "1fffdffd59978a4062fe697a30d4cacf635f3f6fa457c4cf962f48744b4ff3b4",
    "docs/theory/mcsk/k0-owner-decisions-evidence.md": "112b280e22f8eadbfa122b5a619512bfa2c137e5ca1a7e4df6668cfab3bafbae",
    "docs/theory/mcsk/k1-causal-kernel.md": "e8ec6d5c1974f233661069028e5a4aaa0c9e1a970c16615ba271f87a5d877659",
    "docs/theory/mcsk/k2-social-reproduction.md": "9247e31f01512a566faf081767d1b42627e570401f132cc73e2c58976e4586ce",
    "docs/theory/mcsk/k3-mining-town-slice.md": "9d5e3abb2df2e07fc722a835458f3b33e146b75913ab5811b623fa4ec0a6500d",
    "docs/theory/mcsk/k4-verification-counterfactuals.md": "c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02",
    "docs/theory/mcsk/k5-owner-review-audit.md": "62947c17d685a0fa7cc8867180720a16a59ae69287ce337e5c5106a875c06f3b",
    "experiments/mcsk_v0_pilot_04/frozen/protocol-preregistration.json": "5c69faa1661f584f854e9febaf14ab1f108816623cd491374c86f74e6eb4c881",
    "experiments/mcsk_v0_pilot_04_execution/runner.py": "4250a017d9d1a89ca87284989ed9ccf8032fa2d03e43a27d7de76c0eaed0ef28",
    "experiments/mcsk_v0_pilot_04_execution/verifier.py": "f2987ddeb83d63265b593a7def520daa0560831d61a682cfede8f593810c0dbc",
    "docs/theory/mcsk/runs/v0-dh-pilot-04.md": "6c7925ca3e6ffbfa8355819d21fc83c99dc86715c39415847693a665eff1c6ed",
    "docs/theory/mcsk/runs/v0-dh-pilot-04-postmortem.md": "6c708501de26c5f3a17af81a391573a02947ffb64686c9e4663e5785862a4f11",
    "experiments/mcsk_v0_pilot_04_postmortem/analysis-plan.json": "9ce919759b17cdbedc2de1c3bc0cb4ece36ef99924fa0a08709a47f8abacef26",
    "experiments/mcsk_v0_pilot_04_postmortem/derived/independent-audit.json": "e5b9d3047a2713ecdd4a3e236303ba7977f2159377be527ceb8988fc1de90319",
    "experiments/mcsk_v0_pilot_05_readiness/definition-plan.json": "c5b5a5540fd9cf6385c1bd68eb5f463d2ebf42ce0a349bd13608fb6894f908e3",
    "experiments/mcsk_v0_pilot_05_readiness/measurement-contract.json": "254e20cb6d00adb654119d28a830d7702f4ab0ab3550d3724501ba906f8c809a",
    "experiments/mcsk_v0_pilot_05_readiness/owner-decision.json": "1d7f8db5004b5bfd67285080ea1f35b6d017cec7d98ec1502ef9139785cab0c9",
    "experiments/mcsk_v0_pilot_05_readiness/m-target-assessment.json": "a0994f011fb624cd2267d8bb02c27c50ba22aab6f11fabff867996a41c1906f8",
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

SEMANTIC_FIELDS = (
    "signature",
    "primitives",
    "operation_intent",
    "local_change",
    "expected_observable",
    "target_actor_id",
)
FORBIDDEN_PILOT05_PATH_TERMS = {"proposal", "prereg", "runner", "seed", "tape", "matrix", "formal", "raw", "results"}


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


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _json_sha(value: Any) -> str:
    return _sha256(_canonical(value))


def _safe_path(repo: Path, relative: str) -> Path:
    if Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise ValidationFailure(f"unsafe relative path: {relative}")
    target = (repo / relative).resolve()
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


def _pilot05_paths(repo: Path, overrides: Mapping[str, bytes | None] | None) -> set[str]:
    paths = {
        path.relative_to(repo).as_posix()
        for path in repo.rglob("*")
        if path.is_file()
        and ("pilot_05" in path.relative_to(repo).as_posix().lower() or "pilot-05" in path.relative_to(repo).as_posix().lower())
    }
    if overrides:
        for relative, payload in overrides.items():
            if "pilot_05" in relative.lower() or "pilot-05" in relative.lower():
                if payload is None:
                    paths.discard(relative)
                else:
                    paths.add(relative)
    return paths


def _semantic(candidate: Mapping[str, Any]) -> dict[str, Any]:
    if not set(SEMANTIC_FIELDS).issubset(candidate):
        raise ValidationFailure("candidate semantic projection incomplete")
    value = {field: candidate[field] for field in SEMANTIC_FIELDS}
    if not isinstance(value["primitives"], list) or not value["primitives"]:
        raise ValidationFailure("candidate primitives required")
    return value


def _validate_state(state: Mapping[str, Any], spec: Mapping[str, Any]) -> None:
    exact = set(spec["private_state_contract"]["exact_fields"])
    if set(state) != exact:
        raise ValidationFailure(f"private-state field drift: {sorted(set(state) ^ exact)}")
    if state.get("kind") != "source_memory_priority":
        raise ValidationFailure("private-state kind drift")
    if state.get("formed_before_q") is not True:
        raise ValidationFailure("private state must form before Q")
    for key in ("state_id", "source_event_id", "source_actor_id"):
        if not isinstance(state.get(key), str) or not state[key]:
            raise ValidationFailure(f"private state {key} required")
    for key in ("retained", "callable"):
        if not isinstance(state.get(key), bool):
            raise ValidationFailure(f"private state {key} boolean required")
    priority = state.get("priority_u64")
    if not isinstance(priority, int) or isinstance(priority, bool) or not 0 <= priority < 2**64:
        raise ValidationFailure("priority_u64 invalid")


def _reconstruct_arm(common: Mapping[str, Any], arm: Mapping[str, Any], spec: Mapping[str, Any]) -> dict[str, Any]:
    q_trace = common["current_q_trace"]
    context = common["decision_context"]
    if q_trace.get("arrived") is not True:
        raise ValidationFailure("Q did not arrive")
    if set(context) != set(spec["decision_context_contract"]["exact_fields"]):
        raise ValidationFailure("decision context field drift")
    affordance_fields = set(spec["decision_context_contract"]["ordinary_affordance_exact_fields"])
    for affordance in context["ordinary_affordances"]:
        if set(affordance) != affordance_fields:
            raise ValidationFailure("ordinary affordance field drift")
    base = [_semantic(candidate) for candidate in common["base_candidates"]]
    emitted: list[dict[str, Any]] = []
    traces: list[dict[str, Any]] = []
    allowed_events = set(context["allowed_source_event_ids"])
    threshold = context["activation_threshold_u64"]
    for state in arm["retained_private_states"]:
        _validate_state(state, spec)
        event_ok = state["source_event_id"] in allowed_events
        actor_ok = state["source_actor_id"] == q_trace["actor_id"]
        threshold_ok = state["priority_u64"] >= threshold
        active = state["formed_before_q"] and state["retained"] and state["callable"]
        candidate_hashes: list[str] = []
        if event_ok and actor_ok and threshold_ok and active:
            for affordance in context["ordinary_affordances"]:
                if affordance["operation_domain"] != q_trace["operation_domain"]:
                    continue
                candidate = _semantic(
                    {
                        "signature": affordance["signature"],
                        "primitives": affordance["primitives"],
                        "operation_intent": affordance["operation_intent"],
                        "local_change": affordance["local_change"],
                        "expected_observable": affordance["expected_observable"],
                        "target_actor_id": q_trace["actor_id"],
                    }
                )
                emitted.append(candidate)
                candidate_hashes.append(_json_sha(candidate))
        traces.append(
            {
                "state_id": state["state_id"],
                "source_event_id": state["source_event_id"],
                "source_actor_id": state["source_actor_id"],
                "priority_u64": state["priority_u64"],
                "source_event_eligible": event_ok,
                "source_actor_matches_q": actor_ok,
                "threshold_passed": threshold_ok,
                "state_active": active,
                "candidate_semantic_sha256": sorted(candidate_hashes),
            }
        )
    by_hash = {_json_sha(candidate): candidate for candidate in [*base, *emitted]}
    projection = [by_hash[key] for key in sorted(by_hash)]
    return {
        "q_sha256": _json_sha(q_trace),
        "nonprivate_sha256": _json_sha(common["nonprivate_facts"]),
        "context_sha256": _json_sha(context),
        "base_sha256": _json_sha(base),
        "projection_sha256": _json_sha(projection),
        "projection": projection,
        "traces": traces,
    }


def _reconstruct_pair(pair: Mapping[str, Any], spec: Mapping[str, Any]) -> dict[str, Any]:
    common = pair["common"]
    arms = pair["arms"]
    if not isinstance(arms, dict) or len(arms) != 2:
        raise ValidationFailure("pair must have exactly two arms")
    outputs = {name: _reconstruct_arm(common, arm, spec) for name, arm in arms.items()}
    names = list(outputs)
    left, right = outputs[names[0]], outputs[names[1]]
    return {
        "names": names,
        "arms": outputs,
        "fixed_q": left["q_sha256"] == right["q_sha256"],
        "fixed_nonprivate": all(left[key] == right[key] for key in ("nonprivate_sha256", "context_sha256", "base_sha256")),
        "semantic_delta": left["projection_sha256"] != right["projection_sha256"],
    }


def _find_patch(value: Any, patch_id: str) -> dict[str, Any] | None:
    if isinstance(value, dict):
        if value.get("id") == patch_id:
            return value
        for item in value.values():
            found = _find_patch(item, patch_id)
            if found is not None:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _find_patch(item, patch_id)
            if found is not None:
                return found
    return None


def _source_ast_checks(source: bytes, checks: Checks) -> None:
    try:
        text = source.decode("utf-8")
        tree = ast.parse(text, filename=SOURCE_REL)
    except (UnicodeDecodeError, SyntaxError) as exc:
        checks.expect(False, "SOURCE-AST-PARSE", str(exc))
        return
    allowed_imports = {"__future__", "argparse", "hashlib", "json", "pathlib", "typing"}
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    checks.expect(imports <= allowed_imports, "SOURCE-STDLIB-ALLOWLIST", repr(sorted(imports - allowed_imports)))
    forbidden_calls = {"eval", "exec", "compile", "open", "__import__"}
    forbidden_attrs = {"write_text", "write_bytes", "unlink", "mkdir", "rmdir", "rename", "replace", "touch"}
    bad_calls: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in forbidden_calls:
                bad_calls.append(node.func.id)
            elif isinstance(node.func, ast.Attribute) and node.func.attr in forbidden_attrs:
                bad_calls.append(node.func.attr)
    checks.expect(not bad_calls, "SOURCE-NO-DYNAMIC-EXEC-OR-WRITES", repr(bad_calls))
    forbidden_tokens = ("subprocess", "runpy", "importlib", "execute_formal", "mcsk_v0_pilot_04_execution", "runner.py")
    checks.expect(all(token not in text for token in forbidden_tokens), "SOURCE-NO-FORMAL-OR-DYNAMIC-TOKENS")
    consumer = next((node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "join_source_memory_with_fixed_q"), None)
    checks.expect(consumer is not None, "SOURCE-CONSUMER-DEFINED")
    if consumer is None:
        return
    args = [arg.arg for arg in consumer.args.args]
    checks.expect(args == ["decision_context", "current_q_trace", "retained_private_states", "spec"], "SOURCE-CONSUMER-SIGNATURE", repr(args))
    checks.expect(not any(any(token in arg for token in ("arm", "visibility", "mask", "hidden", "result")) for arg in args), "SOURCE-CONSUMER-NO-FORBIDDEN-INPUT")
    constants = {node.value for node in ast.walk(consumer) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    required_reads = {"source_event_id", "source_actor_id", "priority_u64", "actor_id", "ordinary_affordances", "operation_domain"}
    checks.expect(required_reads <= constants, "SOURCE-CONSUMER-READS-CAUSAL-INPUTS", repr(sorted(required_reads - constants)))
    checks.expect(not ({"candidate_template", "gratitude", "repayment", "social_label"} & constants), "SOURCE-CONSUMER-NO-HIDDEN-QUEUE-OR-SOCIAL-BRANCH")


def validate(
    repo_root: str | Path,
    overrides: Mapping[str, bytes | None] | None = None,
) -> dict[str, Any]:
    repo = Path(repo_root).resolve()
    checks = Checks()
    formal_before: dict[str, str] = {}
    try:
        formal_before = _formal_snapshot(repo, overrides)
        checks.expect(formal_before == FORMAL_SHA256, "FORMAL-INVENTORY-EXACT-BEFORE", repr(sorted(set(formal_before) ^ set(FORMAL_SHA256))))
    except (OSError, ValidationFailure) as exc:
        checks.expect(False, "FORMAL-INVENTORY-BEFORE", str(exc))

    payloads: dict[str, bytes] = {}
    required = {
        **PROTECTED_SHA256,
        SPEC_REL: SPEC_SHA256,
        SOURCE_REL: SOURCE_SHA256,
        ASSESSMENT_REL: ASSESSMENT_SHA256,
    }
    for relative, expected in required.items():
        try:
            payload = _read(repo, relative, overrides)
            payloads[relative] = payload
            checks.expect(_sha256(payload) == expected, f"HASH-{relative}")
        except (OSError, ValidationFailure) as exc:
            checks.expect(False, f"READ-{relative}", str(exc))

    try:
        spec_sidecar = _read(repo, SPEC_SIDECAR_REL, overrides)
        checks.expect(spec_sidecar == f"{SPEC_SHA256}  architecture-spec.json\n".encode("ascii"), "SPEC-SIDECAR-EXACT")
        assessment_sidecar = _read(repo, ASSESSMENT_SIDECAR_REL, overrides)
        checks.expect(assessment_sidecar == f"{ASSESSMENT_SHA256}  architecture-assessment.json\n".encode("ascii"), "ASSESSMENT-SIDECAR-EXACT")
    except (OSError, ValidationFailure) as exc:
        checks.expect(False, "SIDECAR-READ", str(exc))

    try:
        pilot05_paths = _pilot05_paths(repo, overrides)
        forbidden = sorted(
            relative
            for relative in pilot05_paths
            if any(term in part.lower() for part in Path(relative).parts for term in FORBIDDEN_PILOT05_PATH_TERMS)
        )
        checks.expect(not forbidden, "NO-FORBIDDEN-PILOT05-PATHS", repr(forbidden))
    except OSError as exc:
        checks.expect(False, "PILOT05-PATH-SCAN", str(exc))

    if SOURCE_REL in payloads:
        _source_ast_checks(payloads[SOURCE_REL], checks)

    try:
        spec = _load_json(payloads[SPEC_REL], SPEC_REL)
        assessment = _load_json(payloads[ASSESSMENT_REL], ASSESSMENT_REL)
        owner = _load_json(payloads["experiments/mcsk_v0_pilot_05_readiness/owner-decision.json"], "owner decision")
        prior = _load_json(payloads["experiments/mcsk_v0_pilot_05_readiness/m-target-assessment.json"], "prior M assessment")
        contract = _load_json(payloads["experiments/mcsk_v0_pilot_05_readiness/measurement-contract.json"], "measurement contract")
    except (KeyError, ValidationFailure) as exc:
        checks.expect(False, "JSON-LOAD", str(exc))
        spec, assessment, owner, prior, contract = {}, {}, {}, {}, {}

    checks.expect(spec.get("schema_version") == "mcsk-v0-pilot-05-m-measurement-architecture-v1", "SPEC-SCHEMA")
    authority = spec.get("authority", {})
    checks.expect(authority.get("kind") == "EXPLICIT_OWNER_AUTHORIZATION" and authority.get("utterance") == "授权", "OWNER-ARCH-AUTHORITY")
    checks.expect(authority.get("authorized_scope") == "Implement and independently qualify an isolated M measurement architecture only.", "OWNER-ARCH-SCOPE-NARROW")
    status = spec.get("status", {})
    checks.expect(status.get("empirical_m_evidence") is False and status.get("pilot04_reanalysis") is False, "SPEC-NO-EMPIRICAL-OR-P04-REANALYSIS")
    checks.expect(status.get("pilot05_proposal_created") is False and status.get("pilot05_preregistration_created") is False, "SPEC-NO-PROPOSAL-OR-PREREG")
    checks.expect(status.get("pilot05_formal_execution_authorized") is False, "SPEC-NO-FORMAL-AUTH")
    checks.expect(status.get("production_status") == "NOT IMPLEMENTED", "SPEC-PRODUCTION-NOT-IMPLEMENTED")
    checks.expect(owner.get("selection", {}).get("authoritative_unique_target") == "M", "OWNER-TARGET-M")
    checks.expect(prior.get("decision", {}).get("conclusion") == "NO_VALID_MEASUREMENT", "PRIOR-M-ASSESSMENT-HISTORICAL")

    private_contract = spec.get("private_state_contract", {})
    checks.expect(private_contract.get("kind") == "source_memory_priority", "STATE-KIND-GENERIC")
    checks.expect("candidate_template" in private_contract.get("forbidden_fields", []), "STATE-NO-FUTURE-CANDIDATE")
    consumer_contract = spec.get("consumer_contract", {})
    checks.expect(consumer_contract.get("consumer_id") == "join_source_memory_with_fixed_q", "CONSUMER-ID")
    checks.expect(consumer_contract.get("function_inputs") == ["decision_context", "current_q_trace", "retained_private_states"], "CONSUMER-DECLARED-INPUTS")
    checks.expect(set(consumer_contract.get("forbidden_inputs", [])) >= {"arm", "source_visibility", "identity_mask", "hidden_truth", "result", "social_label"}, "CONSUMER-FORBIDDEN-INPUTS")
    endpoint = spec.get("endpoint_contract", {})
    checks.expect(endpoint.get("stage") == "FIRST_Q_ON_CANDIDATE_BOUNDARY_PRE_RANDOM_PRE_SELECTION", "ENDPOINT-PRE-RANDOM")
    checks.expect(tuple(endpoint.get("legal_projection_fields", [])) == SEMANTIC_FIELDS, "ENDPOINT-SEMANTIC-FIELDS")
    checks.expect("candidate ID alone" in endpoint.get("prohibited_endpoint_substitutes", []), "ENDPOINT-NO-ID-PROXY")

    fixtures = spec.get("fixtures", {})
    expected_fixture_names = {"target_interface", "sensitivity_positive", "specificity_negative", "metadata_permutation"}
    checks.expect(set(fixtures) == expected_fixture_names, "FIXTURE-INVENTORY")
    reconstructed: dict[str, dict[str, Any]] = {}
    if set(fixtures) == expected_fixture_names:
        for name in sorted(fixtures):
            try:
                reconstructed[name] = _reconstruct_pair(fixtures[name], spec)
                checks.expect(True, f"RECONSTRUCT-{name}")
            except (KeyError, TypeError, ValidationFailure) as exc:
                checks.expect(False, f"RECONSTRUCT-{name}", str(exc))

    target = reconstructed.get("target_interface", {})
    if target:
        pair = fixtures["target_interface"]
        arms = pair["arms"]
        checks.expect(set(arms) == {"SOURCE-VISIBLE", "SOURCE-IDENTITY-MASKED"}, "TARGET-ARM-INVENTORY")
        visible = arms.get("SOURCE-VISIBLE", {})
        masked = arms.get("SOURCE-IDENTITY-MASKED", {})
        expected_target_fields = {"t0_source_identity_visible", "identity_only_mask", "independent_source_evidence", "formation_checkpoint_class", "retained_private_states"}
        checks.expect(set(visible) == expected_target_fields and set(masked) == expected_target_fields, "TARGET-ARM-FIELDS-EXACT")
        checks.expect(visible.get("t0_source_identity_visible") is True and visible.get("identity_only_mask") is False and masked.get("t0_source_identity_visible") is False and masked.get("identity_only_mask") is True, "TARGET-IDENTITY-ONLY-INVERSE")
        checks.expect(visible.get("independent_source_evidence") is False and masked.get("independent_source_evidence") is False, "TARGET-NO-CONTAMINATION")
        checks.expect(len(visible.get("retained_private_states", [])) == 1 and masked.get("retained_private_states") == [], "TARGET-MEDIATOR-DIFF")
        checks.expect(target.get("fixed_q") is True and target.get("fixed_nonprivate") is True, "TARGET-FIXED-Q-AND-NONPRIVATE")
        visible_output = target["arms"].get("SOURCE-VISIBLE", {})
        masked_output = target["arms"].get("SOURCE-IDENTITY-MASKED", {})
        traces = visible_output.get("traces", [])
        checks.expect(len(traces) == 1 and traces[0].get("source_event_eligible") is True and traces[0].get("source_actor_matches_q") is True, "TARGET-CONSUMER-TRACE")
        checks.expect(masked_output.get("traces") == [], "TARGET-MASKED-NO-STATE")
        checks.expect(target.get("semantic_delta") is False, "TARGET-ZERO-MEASURABLE-NOT-QUALIFICATION-FAIL")
        checks.expect(visible_output.get("projection_sha256") == masked_output.get("projection_sha256") == assessment.get("qualification", {}).get("target_interface", {}).get("visible_candidate_semantic_projection_sha256"), "TARGET-ASSESSMENT-PROJECTION")

    sensitivity = reconstructed.get("sensitivity_positive", {})
    if sensitivity:
        high = sensitivity["arms"].get("CONTROL-PRIORITY-HIGH", {})
        low = sensitivity["arms"].get("CONTROL-PRIORITY-LOW", {})
        high_trace = high.get("traces", [])
        low_trace = low.get("traces", [])
        checks.expect(sensitivity.get("fixed_q") is True and sensitivity.get("fixed_nonprivate") is True, "SENSITIVITY-FIXED")
        checks.expect(len(high_trace) == len(low_trace) == 1 and high_trace[0].get("threshold_passed") is True and low_trace[0].get("threshold_passed") is False, "SENSITIVITY-BRACKETS-THRESHOLD")
        checks.expect(sensitivity.get("semantic_delta") is True, "SENSITIVITY-CONCRETE-SEMANTIC-DELTA")
        stored = assessment.get("qualification", {}).get("independent_sensitivity", {})
        checks.expect(high.get("projection_sha256") == stored.get("high_projection_sha256") and low.get("projection_sha256") == stored.get("low_projection_sha256"), "SENSITIVITY-ASSESSMENT-PROJECTIONS")
        checks.expect(stored.get("m_target_reused_as_positive_control") is False and stored.get("empirical_m_evidence") is False, "SENSITIVITY-NONTARGET-ONLY")

    specificity = reconstructed.get("specificity_negative", {})
    if specificity:
        present = specificity["arms"].get("IRRELEVANT-STATE-PRESENT", {})
        traces = present.get("traces", [])
        checks.expect(specificity.get("semantic_delta") is False, "SPECIFICITY-NO-DELTA")
        checks.expect(len(traces) == 1 and traces[0].get("source_actor_matches_q") is False and traces[0].get("threshold_passed") is True, "SPECIFICITY-REJECTS-IRRELEVANT-ACTOR")

    metadata = reconstructed.get("metadata_permutation", {})
    if metadata:
        a = metadata["arms"].get("STATE-ID-A", {})
        b = metadata["arms"].get("STATE-ID-B", {})
        checks.expect(metadata.get("semantic_delta") is False and a.get("projection_sha256") == b.get("projection_sha256"), "METADATA-ID-INVARIANCE")
        a_states = fixtures["metadata_permutation"]["arms"]["STATE-ID-A"]["retained_private_states"]
        b_states = fixtures["metadata_permutation"]["arms"]["STATE-ID-B"]["retained_private_states"]
        normalized_a = [{key: value for key, value in state.items() if key != "state_id"} for state in a_states]
        normalized_b = [{key: value for key, value in state.items() if key != "state_id"} for state in b_states]
        checks.expect(normalized_a == normalized_b and a_states[0]["state_id"] != b_states[0]["state_id"], "METADATA-ONLY-ID-CHANGES")

    patch = _find_patch(contract, "PROPOSED-K4-CONDITIONAL-FALSIFIERS")
    checks.expect(isinstance(patch, dict) and patch.get("status") == "PROPOSED_ONLY_NOT_APPLIED", "K4-FALSIFIER-PATCH-NOT-APPLIED")
    falsifier = spec.get("conditional_falsifier", {})
    checks.expect(falsifier.get("defined") is True and falsifier.get("current_k4_authority") == "NOT_EFFECTIVE", "FALSIFIER-DEFINED-NOT-EFFECTIVE")
    checks.expect(falsifier.get("current_zero_effect_outcome") == "INCONCLUSIVE", "CURRENT-ZERO-STAYS-INCONCLUSIVE")
    readiness = assessment.get("readiness_tuple", {})
    checks.expect(readiness.get("one_valid_architecture_endpoint") is True and readiness.get("one_consumer_linked_modifiable_dimension") is True and readiness.get("independent_endpoint_sensitivity_control") is True, "ARCHITECTURE-READINESS-TECHNICAL")
    checks.expect(readiness.get("conditional_falsifier_authoritative_in_current_k4") is False, "ARCHITECTURE-READINESS-GOVERNANCE-BLOCK")
    checks.expect(readiness.get("selection_attempt_settlement_random_architecture_qualified") is False and readiness.get("predeclared_statistical_support_available") is False, "ARCHITECTURE-NO-DOWNSTREAM-OR-STATS-OVERCLAIM")
    decision = assessment.get("decision", {})
    checks.expect(decision.get("architecture_conclusion") == "M_MEASUREMENT_ARCHITECTURE_QUALIFIED", "ASSESSMENT-ARCH-QUALIFIED")
    checks.expect(decision.get("current_overall_conclusion") == "OWNER_THEORY_GOVERNANCE_DECISION_REQUIRED", "ASSESSMENT-GOVERNANCE-DECISION")
    checks.expect(all(decision.get(key) is False for key in ("pilot05_proposal_authorized", "pilot05_proposal_created", "pilot05_preregistration_authorized", "pilot05_formal_execution_authorized", "production_implementation_authorized")), "ASSESSMENT-NO-AUTHORIZATION-BROADENING")
    invariants = assessment.get("invariants", {})
    checks.expect(invariants.get("pilot04_official_verdict") == "INCONCLUSIVE" and invariants.get("pilot04_official_verdict_changed") is False, "ASSESSMENT-P04-INCONCLUSIVE")
    checks.expect(invariants.get("formal_execution") is False and invariants.get("empirical_m_claim") is False, "ASSESSMENT-NO-FORMAL-OR-EMPIRICAL-CLAIM")

    try:
        formal_after = _formal_snapshot(repo, overrides)
        checks.expect(formal_after == formal_before == FORMAL_SHA256, "FORMAL-INVENTORY-EXACT-AFTER")
    except (OSError, ValidationFailure) as exc:
        checks.expect(False, "FORMAL-INVENTORY-AFTER", str(exc))

    return {
        "schema_version": "mcsk-v0-pilot-05-m-architecture-independent-validation-v1",
        "verdict": "PASS" if not checks.errors else "FAIL",
        "checks_passed": len(checks.passed),
        "errors": checks.errors,
        "summary": {
            "selected_target": owner.get("selection", {}).get("authoritative_unique_target"),
            "architecture_conclusion": assessment.get("decision", {}).get("architecture_conclusion"),
            "overall_conclusion": assessment.get("decision", {}).get("current_overall_conclusion"),
            "target_synthetic_semantic_delta": target.get("semantic_delta") if target else None,
            "positive_control_semantic_delta": sensitivity.get("semantic_delta") if sensitivity else None,
            "specificity_semantic_delta": specificity.get("semantic_delta") if specificity else None,
            "metadata_id_semantic_delta": metadata.get("semantic_delta") if metadata else None,
            "current_k4_falsifier_authority": falsifier.get("current_k4_authority"),
            "formal_inventory_count": len(formal_before),
        },
        "architecture_module_imported_or_executed": False,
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
            "schema_version": "mcsk-v0-pilot-05-m-architecture-independent-validation-v1",
            "verdict": "FAIL",
            "checks_passed": 0,
            "errors": [str(exc)],
            "architecture_module_imported_or_executed": False,
            "formal_module_imported_or_executed": False,
            "read_only": True,
        }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result["verdict"] == "PASS" or not args.require_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
