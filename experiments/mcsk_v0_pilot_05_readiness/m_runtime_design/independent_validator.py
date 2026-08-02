#!/usr/bin/env python3
"""Read-only validator for the M runtime design; never imports or executes it."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence


PACKAGE_REL = "experiments/mcsk_v0_pilot_05_readiness/m_runtime_design"
CONTRACT_REL = f"{PACKAGE_REL}/system-contract.json"
POLICY_REL = f"{PACKAGE_REL}/consumer-policy.json"
RUNTIME_REL = f"{PACKAGE_REL}/reference_runtime.py"
EXAMPLE_REL = f"{PACKAGE_REL}/example-session.json"
EXAMPLE_REPLAY_REL = f"{PACKAGE_REL}/example_replay.py"
README_REL = f"{PACKAGE_REL}/README.md"
LOCK_REL = f"{PACKAGE_REL}/artifact-lock.json"
ASSESSMENT_REL = f"{PACKAGE_REL}/design-assessment.json"
VALIDATOR_REL = f"{PACKAGE_REL}/independent_validator.py"
NORM_REL = "experiments/mcsk_v0_pilot_05_readiness/collaboration-norm.json"
INDEX_REL = "experiments/mcsk_v0_pilot_05_readiness/.cursor/rules/auto_index/INDEX.md"
RUNTIME_INDEX_REL = "experiments/mcsk_v0_pilot_05_readiness/.cursor/rules/auto_index/m_runtime_design_reference_runtime_py_index.md"
VALIDATOR_INDEX_REL = "experiments/mcsk_v0_pilot_05_readiness/.cursor/rules/auto_index/m_runtime_design_independent_validator_py_index.md"
TEST_INDEX_REL = "experiments/mcsk_v0_pilot_05_readiness/.cursor/rules/auto_index/m_runtime_design_tests_test_reference_runtime_py_index.md"
INDEX_META_REL = "experiments/mcsk_v0_pilot_05_readiness/.cursor/rules/auto_index/_meta.json"

CANDIDATE_FIELDS = (
    "signature",
    "primitives",
    "operation_intent",
    "local_change",
    "expected_observable",
    "target_actor_id",
)
CURRENT_Q_FIELDS = {
    "trace_id",
    "kind",
    "actor_id",
    "recipient_actor_id",
    "decision_id",
    "boundary_sequence_u64",
    "inbox_revision_u64",
    "arrived",
    "operation_domain",
    "tick",
    "semantic_payload_sha256",
}
ALLOWED_CURRENT_Q_KINDS = {
    "current_request",
    "current_visible_clue",
}
MEMORY_EVENT_FIELDS = {
    "memory_event_id",
    "event_kind",
    "state_id",
    "owner_actor_id",
    "tick",
    "cause_event_id",
    "cause_kind",
    "cause_commitment_sha256",
    "payload",
}
MEMORY_CAUSE_RECORD_FIELDS = {
    "cause_event_id",
    "cause_kind",
    "actor_id",
    "tick",
    "semantic_payload_sha256",
}
STATE_FIELDS = {
    "state_id",
    "kind",
    "owner_actor_id",
    "source_event_id",
    "source_actor_id",
    "formed_tick",
    "last_updated_tick",
    "retained",
    "callable",
    "priority_u64",
    "revision",
    "last_cause_event_id",
    "last_cause_kind",
}
ENVELOPE_FIELDS = {
    "schema_version",
    "selector_input",
    "private_trace_sidecar",
}
SELECTOR_INPUT_FIELDS = {
    "schema_version",
    "decision_id",
    "actor_id",
    "stage",
    "candidate_semantic_projection",
    "candidate_semantic_projection_sha256",
}
PRIVATE_SIDECAR_FIELDS = {
    "schema_version",
    "decision_id",
    "actor_id",
    "stage",
    "current_q_trace_sha256",
    "decision_context_sha256",
    "base_candidate_semantic_projection_sha256",
    "candidate_semantic_projection_sha256",
    "memory_provenance_status",
    "memory_provenance_sha256",
    "consumer_status",
    "consumer_traces",
    "input_sha256_before",
    "input_sha256_after",
    "randomness_used",
    "selection_performed",
    "world_mutation_performed",
    "selection_status",
    "world_mutation_status",
}
EXPECTED_LIMITS = {
    "max_memory_events": 1024,
    "max_allowed_source_event_ids": 1024,
    "max_retained_private_states": 256,
    "max_ordinary_affordances": 128,
    "max_base_candidates": 256,
    "max_candidate_projection": 512,
    "max_primitives_per_candidate": 16,
    "max_string_characters": 1024,
}
FORBIDDEN_STATE_FIELDS = {
    "candidate_template",
    "future_response",
    "gratitude",
    "favor",
    "repayment",
    "debt",
    "obligation",
    "morality",
    "social_label",
}
COMPONENT_IDS = {
    "ObservationAttributionPort",
    "MemoryLifecycleService",
    "ActorPrivateCausalStateStore",
    "SourceMemoryReducer",
    "ActorCurrentQInbox",
    "DecisionSnapshotBuilder",
    "SourceMemoryQJoinConsumer",
    "CandidateSetBuilder",
    "GenericSelectorAttemptSettlement",
    "PrivateDecisionTraceSink",
    "OfflineMEvaluationHarness",
}
PUBLIC_FUNCTIONS = {
    "load_json_strict",
    "canonical_json_bytes",
    "sha256_json",
    "validate_consumer_policy",
    "form_source_memory_event",
    "make_memory_update_event",
    "reduce_source_memory_events",
    "semantic_projection",
    "join_source_memory_with_fixed_q",
    "assemble_decision_envelope",
}
FORBIDDEN_CONSUMER_INPUT_PARTS = {
    "arm",
    "variant",
    "visibility",
    "mask",
    "hidden_truth",
    "result",
    "social_label",
    "seed",
    "rng",
}
FORBIDDEN_IMPORT_ROOTS = {
    "random",
    "secrets",
    "time",
    "uuid",
    "os",
    "socket",
    "subprocess",
    "requests",
    "urllib",
    "http",
    "datetime",
    "calendar",
    "importlib",
    "ctypes",
    "builtins",
}
FORBIDDEN_CAPABILITY_CALLS = {
    "open",
    "write",
    "write_text",
    "write_bytes",
    "unlink",
    "remove",
    "rename",
    "replace",
    "mkdir",
    "rmdir",
    "touch",
    "chmod",
    "chown",
    "system",
    "popen",
    "run",
    "call",
    "check_call",
    "check_output",
    "connect",
    "send",
    "request",
    "urlopen",
    "eval",
    "exec",
    "compile",
    "__import__",
}
PROTECTED_SHA256 = {
    "docs/theory/minimum-complete-society-kernel.md": "1fffdffd59978a4062fe697a30d4cacf635f3f6fa457c4cf962f48744b4ff3b4",
    "docs/theory/mcsk/k0-owner-decisions-evidence.md": "112b280e22f8eadbfa122b5a619512bfa2c137e5ca1a7e4df6668cfab3bafbae",
    "docs/theory/mcsk/k1-causal-kernel.md": "e8ec6d5c1974f233661069028e5a4aaa0c9e1a970c16615ba271f87a5d877659",
    "docs/theory/mcsk/k2-social-reproduction.md": "9247e31f01512a566faf081767d1b42627e570401f132cc73e2c58976e4586ce",
    "docs/theory/mcsk/k3-mining-town-slice.md": "9d5e3abb2df2e07fc722a835458f3b33e146b75913ab5811b623fa4ec0a6500d",
    "docs/theory/mcsk/k4-verification-counterfactuals.md": "c121056ad791a8aa1ae34d4ba8aa9ae7952edaee2efbf41a6c723c000fa05d02",
    "docs/theory/mcsk/k5-owner-review-audit.md": "62947c17d685a0fa7cc8867180720a16a59ae69287ce337e5c5106a875c06f3b",
}
REQUIRED_LOCK_PATHS = {
    "README.md",
    NORM_REL,
    README_REL,
    CONTRACT_REL,
    POLICY_REL,
    RUNTIME_REL,
    EXAMPLE_REL,
    EXAMPLE_REPLAY_REL,
    f"{PACKAGE_REL}/tests/test_reference_runtime.py",
    f"{PACKAGE_REL}/tests/test_independent_validator.py",
    VALIDATOR_REL,
    ASSESSMENT_REL,
    INDEX_REL,
    RUNTIME_INDEX_REL,
    VALIDATOR_INDEX_REL,
    TEST_INDEX_REL,
    INDEX_META_REL,
}
LOCK_EXTERNAL_PATHS = {
    "README.md",
    NORM_REL,
    INDEX_REL,
    RUNTIME_INDEX_REL,
    VALIDATOR_INDEX_REL,
    TEST_INDEX_REL,
    INDEX_META_REL,
}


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


def _reject_constant(value: str) -> None:
    raise ValidationFailure(f"non-finite JSON constant: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValidationFailure(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json_strict(path: Path) -> Any:
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_unique_object,
        parse_constant=_reject_constant,
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValidationFailure(f"{label} must be an object")
    return value


def _function_map(tree: ast.AST) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    return {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def _parameter_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    return [
        argument.arg
        for argument in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
    ]


def _imports(tree: ast.AST) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def _called_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Name):
            names.add(node.func.id)
        elif isinstance(node.func, ast.Attribute):
            names.add(node.func.attr)
    return names


def _reachable_functions(
    functions: Mapping[str, ast.FunctionDef | ast.AsyncFunctionDef],
    entry_name: str,
) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    """Follow direct same-module function calls for a structural capability audit."""

    reachable: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
    pending = [entry_name]
    while pending:
        name = pending.pop()
        if name in reachable or name not in functions:
            continue
        node = functions[name]
        reachable[name] = node
        pending.extend(sorted(_called_names(node) & set(functions)))
    return reachable


def _literal_assignment(tree: ast.Module, name: str) -> Any:
    for node in tree.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        if any(isinstance(target, ast.Name) and target.id == name for target in targets):
            value = node.value
            if value is None:
                break
            return ast.literal_eval(value)
    raise ValidationFailure(f"literal assignment missing: {name}")


def validate(repo_root: Path) -> dict[str, Any]:
    checks = Checks()
    required_paths = [
        CONTRACT_REL,
        POLICY_REL,
        RUNTIME_REL,
        EXAMPLE_REL,
        EXAMPLE_REPLAY_REL,
        README_REL,
        LOCK_REL,
        ASSESSMENT_REL,
        NORM_REL,
        INDEX_REL,
        RUNTIME_INDEX_REL,
    ]
    for relative in required_paths:
        checks.expect((repo_root / relative).is_file(), f"FILE-{relative}", "required file missing")
    if checks.errors:
        return _result(checks)

    contract = _mapping(load_json_strict(repo_root / CONTRACT_REL), "system contract")
    policy = _mapping(load_json_strict(repo_root / POLICY_REL), "consumer policy")
    example = _mapping(load_json_strict(repo_root / EXAMPLE_REL), "reference example")
    lock = _mapping(load_json_strict(repo_root / LOCK_REL), "artifact lock")
    assessment = _mapping(load_json_strict(repo_root / ASSESSMENT_REL), "design assessment")
    norm = _mapping(load_json_strict(repo_root / NORM_REL), "collaboration norm")

    checks.expect(
        contract.get("schema_version") == "echo-reforged-m-runtime-system-contract-v1",
        "CONTRACT-SCHEMA",
    )
    status = _mapping(contract.get("status"), "system status")
    checks.expect(status.get("system_design") == "COMPLETE", "STATUS-DESIGN-COMPLETE")
    checks.expect(status.get("reference_model") == "IMPLEMENTED", "STATUS-REFERENCE-IMPLEMENTED")
    checks.expect(status.get("production_integration") == "NOT_IMPLEMENTED", "STATUS-PRODUCTION-NOT-IMPLEMENTED")
    checks.expect(status.get("empirical_m_verdict") == "NOT_AVAILABLE", "STATUS-NO-EMPIRICAL-VERDICT")
    checks.expect(status.get("historical_pilot04_verdict") == "INCONCLUSIVE", "STATUS-PILOT04-INCONCLUSIVE")

    qualified = _mapping(contract.get("qualified_binding"), "qualified binding")
    checks.expect(
        tuple(qualified.get("candidate_semantic_fields", [])) == CANDIDATE_FIELDS,
        "CONTRACT-SIX-FIELD-ENDPOINT",
    )
    checks.expect(
        qualified.get("endpoint_stage") == "FIRST_Q_ON_CANDIDATE_BOUNDARY_PRE_RANDOM_PRE_SELECTION",
        "CONTRACT-PRE-SELECTION-STAGE",
    )
    components = contract.get("components", [])
    component_ids = {
        item.get("component_id")
        for item in components
        if isinstance(item, Mapping)
    }
    checks.expect(component_ids == COMPONENT_IDS and len(components) == len(COMPONENT_IDS), "COMPONENT-INVENTORY")
    data_contracts = _mapping(contract.get("data_contracts"), "data contracts")
    candidate_contract = _mapping(data_contracts.get("CandidateSemanticProjection"), "candidate contract")
    q_contract = _mapping(data_contracts.get("CurrentQTrace"), "Q contract")
    memory_event_contract = _mapping(data_contracts.get("SourceMemoryEvent"), "memory event contract")
    cause_contract = _mapping(data_contracts.get("MemoryCauseRecord"), "memory cause contract")
    state_contract = _mapping(data_contracts.get("SourceMemoryState"), "state contract")
    envelope_contract = _mapping(data_contracts.get("DecisionEnvelope"), "decision envelope contract")
    selector_contract = _mapping(data_contracts.get("SelectorInput"), "selector input contract")
    sidecar_contract = _mapping(data_contracts.get("PrivateTraceSidecar"), "private sidecar contract")
    checks.expect(tuple(candidate_contract.get("exact_fields", [])) == CANDIDATE_FIELDS, "DATA-CANDIDATE-FIELDS")
    checks.expect(set(q_contract.get("exact_fields", [])) == CURRENT_Q_FIELDS, "DATA-CURRENT-Q-FIELDS")
    checks.expect(set(q_contract.get("allowed_kinds", [])) == ALLOWED_CURRENT_Q_KINDS, "DATA-CURRENT-Q-KINDS")
    checks.expect(set(memory_event_contract.get("exact_fields", [])) == MEMORY_EVENT_FIELDS, "DATA-MEMORY-EVENT-FIELDS")
    checks.expect(set(cause_contract.get("exact_fields", [])) == MEMORY_CAUSE_RECORD_FIELDS, "DATA-MEMORY-CAUSE-FIELDS")
    checks.expect(set(state_contract.get("exact_fields", [])) == STATE_FIELDS, "DATA-STATE-FIELDS")
    checks.expect(set(state_contract.get("forbidden_fields", [])) == FORBIDDEN_STATE_FIELDS, "DATA-STATE-FORBIDDEN-FIELDS")
    checks.expect(set(envelope_contract.get("exact_fields", [])) == ENVELOPE_FIELDS, "DATA-ENVELOPE-FIELDS")
    checks.expect(set(selector_contract.get("exact_fields", [])) == SELECTOR_INPUT_FIELDS, "DATA-SELECTOR-FIELDS")
    checks.expect(set(sidecar_contract.get("exact_fields", [])) == PRIVATE_SIDECAR_FIELDS, "DATA-PRIVATE-SIDECAR-FIELDS")
    checks.expect("consumer_traces" not in SELECTOR_INPUT_FIELDS, "DATA-SELECTOR-NO-PRIVATE-TRACE")
    checks.expect("selector" in str(envelope_contract.get("privacy_rule", "")).lower(), "DATA-ENVELOPE-CHANNEL-SEPARATION")
    checks.expect("false" in str(sidecar_contract.get("authority_rule", "")).lower(), "DATA-ENDPOINT-NO-DOWNSTREAM-AUTHORITY")
    lifecycle = _mapping(contract.get("memory_lifecycle"), "memory lifecycle")
    checks.expect("FORGOTTEN cannot be restored" in str(lifecycle.get("terminal_rule")), "LIFECYCLE-FORGOTTEN-TERMINAL")
    checks.expect("LOD" in str(lifecycle.get("lod_rule")), "LIFECYCLE-LOD-EXPLICIT")
    boundaries = _mapping(contract.get("integration_boundaries"), "integration boundaries")
    checks.expect(str(boundaries.get("narrative_mvp", "")).startswith("NO_RUNTIME_DEPENDENCY"), "BOUNDARY-NARRATIVE-READ-ONLY")
    checks.expect("NOT_IMPLEMENTED" not in status.get("system_design", ""), "BOUNDARY-DESIGN-NOT-DOWNGRADED")
    decisions = contract.get("decision_nodes", [])
    decision_ids = [item.get("decision_id") for item in decisions if isinstance(item, Mapping)]
    checks.expect(decision_ids == [f"MRT-{index:02d}" for index in range(1, 11)], "DECISION-NODE-INVENTORY")
    decision_fields = {
        "decision_id",
        "problem",
        "choice",
        "rationale",
        "system_impact",
        "reversibility",
        "verification_evidence",
    }
    checks.expect(
        all(isinstance(item, Mapping) and set(item) == decision_fields for item in decisions),
        "DECISION-NODE-FIELDS",
    )

    checks.expect(
        set(policy) == {
            "schema_version",
            "policy_id",
            "consumer_id",
            "state_kind",
            "endpoint_stage",
            "candidate_semantic_fields",
            "limits",
        },
        "POLICY-MINIMAL-EXACT-FIELDS",
    )
    checks.expect(policy.get("consumer_id") == "join_source_memory_with_fixed_q", "POLICY-CONSUMER-ID")
    checks.expect(tuple(policy.get("candidate_semantic_fields", [])) == CANDIDATE_FIELDS, "POLICY-CANDIDATE-FIELDS")
    checks.expect(policy.get("endpoint_stage") == qualified.get("endpoint_stage"), "POLICY-CONTRACT-STAGE-BINDING")
    limits = _mapping(policy.get("limits"), "policy limits")
    checks.expect(all(isinstance(value, int) and not isinstance(value, bool) and value > 0 for value in limits.values()), "POLICY-POSITIVE-INTEGER-LIMITS")
    checks.expect(dict(limits) == EXPECTED_LIMITS, "POLICY-FROZEN-EXACT-LIMITS")

    checks.expect(example.get("schema_version") == "echo-reforged-m-reference-session-v1", "EXAMPLE-SCHEMA")
    variants = _mapping(example.get("variants"), "example variants")
    checks.expect(set(variants) == {"identified_source", "identity_unknown"}, "EXAMPLE-VARIANT-INVENTORY")
    identified = _mapping(_mapping(variants.get("identified_source"), "identified variant").get("perceived_source_event"), "identified perception")
    unknown = _mapping(_mapping(variants.get("identity_unknown"), "unknown variant").get("perceived_source_event"), "unknown perception")
    checks.expect(identified.get("source_identity_visible") is True and identified.get("perceived_source_actor_id") == "B", "EXAMPLE-IDENTIFIED-SOURCE")
    checks.expect(unknown.get("source_identity_visible") is False and unknown.get("perceived_source_actor_id") is None, "EXAMPLE-UNKNOWN-SOURCE")
    confirmation = _mapping(example.get("confirmation"), "example confirmation")
    current_q = _mapping(confirmation.get("current_q_trace"), "example current Q")
    checks.expect(set(current_q) == CURRENT_Q_FIELDS and current_q.get("arrived") is True, "EXAMPLE-CURRENT-Q-EXACT")
    decision_context = _mapping(confirmation.get("decision_context"), "example decision context")
    checks.expect(
        current_q.get("recipient_actor_id") == decision_context.get("actor_id")
        and current_q.get("decision_id") == decision_context.get("decision_id")
        and current_q.get("boundary_sequence_u64") == 1
        and isinstance(current_q.get("inbox_revision_u64"), int)
        and current_q.get("inbox_revision_u64", 0) > 0,
        "EXAMPLE-CURRENT-Q-ACTOR-DECISION-BOUND",
    )
    checks.expect(
        set(decision_context)
        == {"decision_id", "actor_id", "tick", "allowed_source_event_ids", "activation_threshold_u64", "ordinary_affordances"},
        "EXAMPLE-DECISION-CONTEXT-EXACT",
    )

    runtime_source = (repo_root / RUNTIME_REL).read_text(encoding="utf-8")
    runtime_tree = ast.parse(runtime_source, filename=RUNTIME_REL)
    functions = _function_map(runtime_tree)
    checks.expect(PUBLIC_FUNCTIONS <= set(functions), "AST-PUBLIC-FUNCTION-INVENTORY")
    reducer = functions.get("reduce_source_memory_events")
    reducer_parameters = [] if reducer is None else _parameter_names(reducer)
    checks.expect(
        reducer_parameters
        == [
            "memory_events",
            "perceived_source_events",
            "ordinary_cause_records",
            "owner_actor_id",
            "as_of_tick",
            "consumer_policy",
        ],
        "AST-LEDGER-BOUND-REDUCER-SIGNATURE",
        repr(reducer_parameters),
    )
    entry = functions.get("assemble_decision_envelope")
    entry_parameters = [] if entry is None else _parameter_names(entry)
    checks.expect(
        entry_parameters
        == [
            "base_candidates",
            "decision_context",
            "current_q_trace",
            "memory_events",
            "perceived_source_events",
            "ordinary_cause_records",
            "consumer_policy",
        ],
        "AST-LEDGER-BOUND-ENTRY-SIGNATURE",
        repr(entry_parameters),
    )
    checks.expect("retained_private_states" not in entry_parameters, "AST-ENTRY-NO-DERIVED-STATE-INPUT")
    checks.expect("_assemble_from_reduced_states" in functions, "AST-QUALIFIED-STATE-HELPER-INTERNAL")
    consumer = functions.get("join_source_memory_with_fixed_q")
    if consumer is None:
        checks.expect(False, "AST-CONSUMER-PRESENT")
    else:
        consumer_parameters = _parameter_names(consumer)
        checks.expect(
            consumer_parameters
            == ["decision_context", "current_q_trace", "retained_private_states", "consumer_policy"],
            "AST-CONSUMER-SIGNATURE",
            repr(consumer_parameters),
        )
        checks.expect(
            not any(part in parameter.lower() for parameter in consumer_parameters for part in FORBIDDEN_CONSUMER_INPUT_PARTS),
            "AST-CONSUMER-NO-FORBIDDEN-INPUT",
        )
        reachable = _reachable_functions(functions, "join_source_memory_with_fixed_q")
        calls = {
            name.lower()
            for node in reachable.values()
            for name in _called_names(node)
        }
        forbidden_call_parts = ("select", "attempt", "settle", "write", "save", "publish", "emit_event")
        checks.expect(
            not any(part in call for call in calls for part in forbidden_call_parts),
            "AST-CONSUMER-CALLGRAPH-NO-DOWNSTREAM-AUTHORITY",
            repr(sorted(calls)),
        )
        checks.expect(
            FORBIDDEN_CAPABILITY_CALLS.isdisjoint(calls),
            "AST-CONSUMER-CALLGRAPH-NO-IO-EXEC-CAPABILITY",
            repr(sorted(FORBIDDEN_CAPABILITY_CALLS & calls)),
        )
        string_literals = {
            node.value.lower()
            for node in ast.walk(consumer)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        }
        checks.expect(
            not any(term in literal for literal in string_literals for term in FORBIDDEN_STATE_FIELDS),
            "AST-CONSUMER-NO-SOCIAL-BRANCH",
        )
    checks.expect(FORBIDDEN_IMPORT_ROOTS.isdisjoint(_imports(runtime_tree)), "AST-NO-RANDOM-CLOCK-ENV-NETWORK")
    runtime_calls = {name.lower() for name in _called_names(runtime_tree)}
    checks.expect({"eval", "exec", "compile", "__import__", "hash"}.isdisjoint(runtime_calls), "AST-NO-DYNAMIC-OR-PROCESS-HASH")
    checks.expect(FORBIDDEN_CAPABILITY_CALLS.isdisjoint(runtime_calls), "AST-NO-WRITE-EXEC-NETWORK-CAPABILITY")
    checks.expect("narrative_mvp" not in runtime_source.lower(), "AST-NO-NARRATIVE-DEPENDENCY")
    checks.expect("k4_amendment" not in runtime_source.lower(), "AST-NO-K4-RUNTIME-DEPENDENCY")
    checks.expect(tuple(_literal_assignment(runtime_tree, "CANDIDATE_SEMANTIC_FIELDS")) == CANDIDATE_FIELDS, "AST-CANDIDATE-FIELDS")
    checks.expect(set(_literal_assignment(runtime_tree, "CURRENT_Q_TRACE_FIELDS")) == CURRENT_Q_FIELDS, "AST-CURRENT-Q-FIELDS")
    checks.expect(set(_literal_assignment(runtime_tree, "ALLOWED_CURRENT_Q_KINDS")) == ALLOWED_CURRENT_Q_KINDS, "AST-CURRENT-Q-KINDS")
    checks.expect(set(_literal_assignment(runtime_tree, "MEMORY_EVENT_FIELDS")) == MEMORY_EVENT_FIELDS, "AST-MEMORY-EVENT-FIELDS")
    checks.expect(set(_literal_assignment(runtime_tree, "MEMORY_CAUSE_RECORD_FIELDS")) == MEMORY_CAUSE_RECORD_FIELDS, "AST-MEMORY-CAUSE-FIELDS")
    checks.expect(set(_literal_assignment(runtime_tree, "MEMORY_STATE_FIELDS")) == STATE_FIELDS, "AST-STATE-FIELDS")
    checks.expect(dict(_literal_assignment(runtime_tree, "EXPECTED_LIMITS")) == EXPECTED_LIMITS, "AST-FROZEN-EXACT-LIMITS")

    validator_source = (repo_root / VALIDATOR_REL).read_text(encoding="utf-8")
    validator_tree = ast.parse(validator_source, filename=VALIDATOR_REL)
    validator_imports = _imports(validator_tree)
    checks.expect("reference_runtime" not in validator_imports and "example_replay" not in validator_imports, "VALIDATOR-INDEPENDENT-NO-REFERENCE-IMPORT")
    checks.expect("subprocess" not in validator_imports, "VALIDATOR-NO-REFERENCE-EXECUTION-SURFACE")

    readme = (repo_root / README_REL).read_text(encoding="utf-8")
    for required_phrase, check_id in (
        ("不会强制 NPC 行动", "README-NO-GUARANTEED-BEHAVIOR"),
        ("生产 Godot 接入未实现", "README-PRODUCTION-BOUNDARY"),
        ("M 只拥有图中的 consumer 权限", "README-CONSUMER-AUTHORITY"),
        ("交付驱动协作规范", "README-DELIVERABLE-ITERATION"),
    ):
        checks.expect(required_phrase in readme, check_id)

    norm_rules = norm.get("rules", [])
    checks.expect(norm.get("operating_model") == "DELIVERABLE_FIRST_ITERATION", "NORM-DELIVERABLE-FIRST")
    checks.expect(any("Record consequential decision nodes" in rule for rule in norm_rules), "NORM-DECISION-RECORDING")
    checks.expect(norm.get("iteration_loop") == ["DELIVER", "OWNER_REVIEW", "RETROSPECT", "REVISE", "DELIVER_AGAIN"], "NORM-ITERATION-LOOP")

    checks.expect(lock.get("schema_version") == "echo-reforged-m-runtime-artifact-lock-v1", "LOCK-SCHEMA")
    checks.expect(lock.get("hash_algorithm") == "sha256", "LOCK-ALGORITHM")
    entries = lock.get("entries", [])
    lock_paths = [entry.get("path") for entry in entries if isinstance(entry, Mapping)]
    checks.expect(len(entries) == len(lock_paths) == len(set(lock_paths)), "LOCK-UNIQUE-PATHS")
    checks.expect(lock_paths == sorted(lock_paths), "LOCK-SORTED-PATHS")
    checks.expect(REQUIRED_LOCK_PATHS <= set(lock_paths), "LOCK-REQUIRED-PATH-COVERAGE")
    package_root = repo_root / PACKAGE_REL
    package_inventory = {
        path.relative_to(repo_root).as_posix()
        for path in package_root.rglob("*")
        if path.is_file() and path != repo_root / LOCK_REL
    }
    expected_lock_paths = LOCK_EXTERNAL_PATHS | package_inventory
    checks.expect(
        set(lock_paths) == expected_lock_paths,
        "LOCK-PACKAGE-INVENTORY-EXACT",
        repr(sorted(set(lock_paths) ^ expected_lock_paths)),
    )
    for entry in entries:
        if not isinstance(entry, Mapping):
            checks.expect(False, "LOCK-ENTRY-OBJECT")
            continue
        path = entry.get("path")
        expected_digest = entry.get("sha256")
        target = repo_root / str(path)
        checks.expect(set(entry) == {"path", "sha256"}, f"LOCK-ENTRY-FIELDS-{path}")
        checks.expect(target.is_file(), f"LOCK-FILE-{path}")
        if target.is_file():
            checks.expect(sha256_file(target) == expected_digest, f"LOCK-HASH-{path}")

    for path, digest in PROTECTED_SHA256.items():
        target = repo_root / path
        checks.expect(target.is_file(), f"PROTECTED-FILE-{path}")
        if target.is_file():
            checks.expect(sha256_file(target) == digest, f"PROTECTED-HASH-{path}")

    forbidden_path_parts = {"proposal", "prereg", "runner", "seed", "tape", "matrix", "formal", "raw", "results"}
    bad_paths = sorted(
        path.relative_to(package_root).as_posix()
        for path in package_root.rglob("*")
        if any(
            term in part.lower()
            for part in path.relative_to(package_root).parts
            for term in forbidden_path_parts
        )
    )
    checks.expect(not bad_paths, "PACKAGE-NO-EXPERIMENT-EXECUTION-SURFACE", repr(bad_paths))
    pycache = sorted(path.relative_to(package_root).as_posix() for path in package_root.rglob("__pycache__"))
    checks.expect(not pycache, "PACKAGE-NO-PYCACHE", repr(pycache))

    index_text = (repo_root / RUNTIME_INDEX_REL).read_text(encoding="utf-8")
    checks.expect(all(name in index_text for name in PUBLIC_FUNCTIONS), "INDEX-PUBLIC-FUNCTION-COVERAGE")
    checks.expect(assessment.get("schema_version") == "echo-reforged-m-runtime-design-assessment-v1", "ASSESSMENT-SCHEMA")
    checks.expect(assessment.get("conclusion") == "REFERENCE_SYSTEM_DESIGN_COMPLETE_PRODUCTION_NOT_IMPLEMENTED", "ASSESSMENT-CONCLUSION")
    checks.expect(assessment.get("acceptance_status") == "PASS", "ASSESSMENT-PASS")
    return _result(checks)


def _result(checks: Checks) -> dict[str, Any]:
    return {
        "schema_version": "echo-reforged-m-runtime-independent-validation-v1",
        "verdict": "PASS" if not checks.errors else "FAIL",
        "checks_passed": len(checks.passed),
        "checks_total": len(checks.passed) + len(checks.errors),
        "failed_checks": checks.errors,
        "reference_imported_or_executed": False,
        "read_only": True,
        "conclusion": (
            "REFERENCE_SYSTEM_DESIGN_INDEPENDENTLY_VALIDATED"
            if not checks.errors
            else "REFERENCE_SYSTEM_DESIGN_VALIDATION_FAILED"
        ),
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--require-pass", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        result = validate(args.repo_root.resolve())
    except (OSError, ValueError, SyntaxError, ValidationFailure) as exc:
        result = {
            "schema_version": "echo-reforged-m-runtime-independent-validation-v1",
            "verdict": "FAIL",
            "error": str(exc),
            "reference_imported_or_executed": False,
            "read_only": True,
        }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result.get("verdict") == "PASS" or not args.require_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
