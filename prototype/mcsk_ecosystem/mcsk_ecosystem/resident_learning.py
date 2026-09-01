"""Packet 5 actor-private rule and belief learning reference contract.

M5 consumes only explicit personal outcomes, locally visible demonstrations,
and directly accessible sourced records.  The module owns no world mutation
and returns no action.  Active rules can only be projected into the frozen
M4A knowledge shape, where the existing feasibility and comparison gates
remain authoritative.
"""

from __future__ import annotations

from copy import deepcopy
import re
from typing import Any, Mapping, Sequence

from .canonical import canonical_json_bytes, sha256_json
from .errors import ContractViolation
from .resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from .resident_adult import RESIDENT_ADULT_RULE_SCHEMA_VERSION
from .resident_body import CALIBRATION_MODE, HOLDOUT_MODE


RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v9"
RESIDENT_LEARNING_ECOSYSTEM_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v9"
RESIDENT_LEARNING_EVENT_SCHEMA_VERSION = "mcsk-ecosystem-event-v7"
RESIDENT_LEARNING_PROJECTION_SCHEMA_VERSION = "mcsk-resident-action-evidence-v6"

RESIDENT_LEARNING_CONTRACT_SCHEMA_VERSION = "mcsk-resident-learning-config-v1"
RESIDENT_LEARNING_PARAMETER_REGISTRY_SCHEMA_VERSION = (
    "mcsk-resident-learning-parameter-registry-v1"
)
RESIDENT_LEARNING_PARAMETER_PACK_SCHEMA_VERSION = (
    "mcsk-resident-learning-parameter-pack-v1"
)
RESIDENT_LEARNING_EXECUTION_SCHEMA_VERSION = "mcsk-resident-learning-execution-v1"
RESIDENT_LEARNING_STATE_SCHEMA_VERSION = "mcsk-resident-learning-state-v1"
RESIDENT_LEARNING_ACTOR_STATE_SCHEMA_VERSION = (
    "mcsk-resident-learning-actor-state-v1"
)
RESIDENT_LEARNING_RULE_SCHEMA_VERSION = "mcsk-resident-learned-rule-v1"
RESIDENT_LEARNING_SOURCE_SCHEMA_VERSION = "mcsk-resident-learning-source-v1"
RESIDENT_LEARNING_IMPLEMENTATION_STATUS = "M5_REFERENCE_ONLY"
RESIDENT_LEARNING_PACKET_ID = "M5"

PACK_KIND_INTEGRATION = "learning_m4b_integration"
PACK_KIND_SOURCE_LINEAGE = "learning_source_lineage"
PACK_KIND_MEMORY_LIFECYCLE = "learning_memory_lifecycle"
PACK_KIND_UPDATE_REVISION = "learning_update_revision"
PACK_KINDS = frozenset(
    {
        PACK_KIND_INTEGRATION,
        PACK_KIND_SOURCE_LINEAGE,
        PACK_KIND_MEMORY_LIFECYCLE,
        PACK_KIND_UPDATE_REVISION,
    }
)

SOURCE_DIRECT_OUTCOME = "direct_outcome"
SOURCE_OBSERVED_DEMONSTRATION = "observed_demonstration"
SOURCE_EXPRESSION_OR_RECORD = "sourced_expression_or_record"
SOURCE_M4B_INITIAL_SEED = "m4b_initial_seed"
SOURCE_STAGES = (
    SOURCE_DIRECT_OUTCOME,
    SOURCE_OBSERVED_DEMONSTRATION,
    SOURCE_EXPRESSION_OR_RECORD,
    SOURCE_M4B_INITIAL_SEED,
)

EPISTEMIC_NATURALISTIC_RULE = "naturalistic_rule"
EPISTEMIC_SYMBOLIC_BELIEF = "symbolic_belief"
EPISTEMIC_KINDS = frozenset(
    {EPISTEMIC_NATURALISTIC_RULE, EPISTEMIC_SYMBOLIC_BELIEF}
)

RULE_ACTIVE = "active"
RULE_SUPPRESSED = "suppressed"
RULE_SUPERSEDED = "superseded"
RULE_FORGOTTEN = "forgotten"
RULE_LIFECYCLE_STATUSES = frozenset(
    {RULE_ACTIVE, RULE_SUPPRESSED, RULE_SUPERSEDED, RULE_FORGOTTEN}
)
TERMINAL_RULE_STATUSES = frozenset({RULE_SUPERSEDED, RULE_FORGOTTEN})

OUTCOME_SUCCESS = "success"
OUTCOME_FAILURE = "failure"
OUTCOME_EXPOSURE = "exposure"
OUTCOMES = frozenset({OUTCOME_SUCCESS, OUTCOME_FAILURE, OUTCOME_EXPOSURE})

_ALLOWED_OPERATIONS = frozenset(
    {
        "consume_resource",
        "gather_resource",
        "move",
        "rest_body",
        "transform_resource",
    }
)
_ALLOWED_MODES = frozenset({CALIBRATION_MODE, HOLDOUT_MODE})
_ALLOWED_STATUSES = frozenset(
    {
        PARAMETER_STATUS_CALIBRATION_ONLY,
        PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
    }
)
_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")
_FORBIDDEN_WORLD_AUTHORITY_TOKENS = frozenset(
    {
        "objective_supernatural_effect",
        "supernatural_effect",
        "divine_effect",
        "miracle_effect",
        "religion_state",
        "ritual_state",
        "leader_state",
        "violence_state",
        "recognizer_write",
        "story_write",
    }
)

_CONTRACT_FIELDS = frozenset(
    {
        "schema_version",
        "implementation_status",
        "state_schema_version",
        "event_schema_version",
        "projection_schema_version",
        "parameter_registries",
        "execution",
    }
)
_REGISTRY_FIELDS = frozenset({"schema_version", "pack_kind", "packs"})
_PACK_FIELDS = frozenset(
    {
        "schema_version",
        "pack_kind",
        "pack_id",
        "pack_version",
        "packet_id",
        "owner",
        "status",
        "source",
        "preregistration",
        "values",
        "content_sha256",
    }
)
_PACK_REF_FIELDS = frozenset(
    {"pack_kind", "pack_id", "pack_version", "packet_id"}
)
_PREREGISTRATION_FIELDS = frozenset(
    {
        "mode",
        "fixture_set_id",
        "seeds",
        "observation_window_ticks",
        "tolerance_u64",
        "stop_rule",
    }
)
_EXECUTION_FIELDS = frozenset(
    {
        "schema_version",
        "mode",
        "fixture_set_id",
        "seed",
        "observation_window_ticks",
        "tolerance_u64",
        "stop_rule",
        "pack_refs",
    }
)

_INTEGRATION_FIELDS = frozenset(
    {
        "upstream_adult_pack_refs",
        "m4b_import_policy",
        "legacy_source_memory_migration",
        "legacy_practice_migration",
        "projection_semantics",
        "capability_affordance_policy",
        "supernatural_world_effect_policy",
    }
)
_SOURCE_LINEAGE_FIELDS = frozenset(
    {
        "source_stages",
        "root_independence_policy",
        "retelling_policy",
        "unobserved_policy",
        "visible_demonstration_policy",
        "record_token_prefixes",
        "record_templates",
    }
)
_MEMORY_LIFECYCLE_FIELDS = frozenset(
    {
        "rule_capacity_u64",
        "source_capacity_u64",
        "retrieval_limit_u64",
        "minimum_recall_confidence_u64",
        "decay_interval_ticks",
        "decay_delta_u64",
        "forget_below_confidence_u64",
        "import_grace_ticks",
        "history_policy",
        "terminal_policy",
        "formation_stop_policy",
        "retrieval_stop_policy",
    }
)
_UPDATE_REVISION_FIELDS = frozenset(
    {
        "confidence_scale_u64",
        "initial_confidence_by_stage",
        "success_delta_u64",
        "failure_delta_u64",
        "independent_source_bonus_u64",
        "common_source_delta_u64",
        "suppression_below_confidence_u64",
        "supersede_below_confidence_u64",
        "failure_branch_order",
        "online_tuning_policy",
    }
)
_RECORD_TEMPLATE_FIELDS = frozenset(
    {
        "template_id",
        "semantic_slot",
        "epistemic_kind",
        "content",
        "domains",
        "physical_spec_template",
        "expected_observables",
        "expected_failures",
        "requirements",
        "cost_risk_delay",
    }
)

_SOURCE_FIELDS = frozenset(
    {
        "schema_version",
        "source_id",
        "stage",
        "root_source_id",
        "evidence_event_ids",
        "observed_actor_id",
        "carrier_object_id",
        "template_id",
        "epistemic_kind",
        "outcome",
        "failure_reason",
        "payload_commitment_sha256",
    }
)
_RULE_FIELDS = frozenset(
    {
        "schema_version",
        "rule_id",
        "owner_actor_id",
        "semantic_slot",
        "epistemic_kind",
        "content",
        "source_summary",
        "confidence_u64",
        "applicability",
        "goal_contributions",
        "plan_fragment",
        "requirements",
        "cost_risk_delay",
        "lifecycle",
        "evidence_history",
    }
)
_SOURCE_SUMMARY_FIELDS = frozenset(
    {"stages", "root_source_ids", "source_event_ids"}
)
_APPLICABILITY_FIELDS = frozenset(
    {"domains", "location_ids", "actor_stages", "preconditions"}
)
_GOAL_FIELDS = frozenset({"domains", "expected_relief_u64"})
_PLAN_FIELDS = frozenset(
    {"physical_spec", "expected_observables", "expected_failures"}
)
_REQUIREMENTS_FIELDS = frozenset({"capabilities", "affordances"})
_COST_FIELDS = frozenset({"effort_u64", "risk_u64", "delay_ticks"})
_LIFECYCLE_FIELDS = frozenset(
    {
        "status",
        "reason",
        "revision_u64",
        "formed_tick",
        "last_evidence_tick",
        "last_recalled_tick",
        "last_decay_tick",
        "supersedes_rule_id",
        "superseded_by_rule_id",
    }
)
_EVIDENCE_ENTRY_FIELDS = frozenset(
    {
        "source_event_id",
        "stage",
        "root_source_id",
        "outcome",
        "independent",
        "confidence_delta_i64",
        "tick",
        "branch",
    }
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _non_empty_string(value: Any, label: str) -> str:
    _require(
        isinstance(value, str) and bool(value),
        f"{label} must be a non-empty string",
    )
    return value


def _integer(value: Any, label: str) -> int:
    _require(
        isinstance(value, int) and not isinstance(value, bool),
        f"{label} must be an integer",
    )
    return value


def _u64(value: Any, label: str, *, maximum: int | None = None) -> int:
    parsed = _integer(value, label)
    _require(parsed >= 0, f"{label} cannot be negative")
    if maximum is not None:
        _require(parsed <= maximum, f"{label} exceeds its registered scale")
    return parsed


def _string_list(value: Any, label: str, *, allow_empty: bool = True) -> list[str]:
    _require(
        isinstance(value, list)
        and (allow_empty or bool(value))
        and all(isinstance(item, str) and bool(item) for item in value)
        and len(value) == len(set(value)),
        f"{label} must be a unique string list",
    )
    return list(value)


def _validate_preregistration(value: Mapping[str, Any]) -> None:
    _require(
        isinstance(value, Mapping) and set(value) == _PREREGISTRATION_FIELDS,
        "learning preregistration fields must be exact",
    )
    _require(value["mode"] in _ALLOWED_MODES, "learning mode is invalid")
    _non_empty_string(value["fixture_set_id"], "learning fixture set ID")
    seeds = value["seeds"]
    _require(
        isinstance(seeds, list)
        and bool(seeds)
        and len(seeds) == len(set(seeds))
        and all(
            isinstance(seed, int) and not isinstance(seed, bool) and seed > 0
            for seed in seeds
        ),
        "learning preregistration seeds are invalid",
    )
    _require(
        _u64(value["observation_window_ticks"], "learning observation window")
        > 0,
        "learning observation window must be positive",
    )
    _u64(value["tolerance_u64"], "learning tolerance")
    _non_empty_string(value["stop_rule"], "learning stop rule")


def _validate_physical_spec(spec: Any, *, allow_placeholder: bool) -> None:
    _require(isinstance(spec, Mapping), "learning physical spec must be an object")
    _require(
        spec.get("operation") in _ALLOWED_OPERATIONS,
        "learning physical operation is outside frozen M4A scope",
    )
    serialized = canonical_json_bytes(spec).decode("utf-8").lower()
    forbidden = sorted(
        token for token in _FORBIDDEN_WORLD_AUTHORITY_TOKENS if token in serialized
    )
    _require(
        not forbidden,
        f"learning physical spec contains forbidden world authority: {forbidden}",
    )
    target = spec.get("target_actor_id")
    _require(
        target == "$actor" if allow_placeholder else isinstance(target, str) and bool(target),
        "learning physical target is invalid",
    )


def _validate_record_template(value: Mapping[str, Any]) -> None:
    _require(
        isinstance(value, Mapping) and set(value) == _RECORD_TEMPLATE_FIELDS,
        "learning record template fields must be exact",
    )
    _non_empty_string(value["template_id"], "learning template ID")
    _non_empty_string(value["semantic_slot"], "learning semantic slot")
    _require(
        value["epistemic_kind"] in EPISTEMIC_KINDS,
        "learning template epistemic kind is invalid",
    )
    _non_empty_string(value["content"], "learning template content")
    domains = _string_list(
        value["domains"], "learning template domains", allow_empty=False
    )
    _validate_physical_spec(
        value["physical_spec_template"], allow_placeholder=True
    )
    _string_list(
        value["expected_observables"],
        "learning template expected observables",
        allow_empty=False,
    )
    _string_list(
        value["expected_failures"],
        "learning template expected failures",
        allow_empty=False,
    )
    requirements = value["requirements"]
    _require(
        isinstance(requirements, Mapping)
        and set(requirements) == _REQUIREMENTS_FIELDS,
        "learning template requirements fields must be exact",
    )
    _string_list(requirements["capabilities"], "learning template capabilities")
    _string_list(requirements["affordances"], "learning template affordances")
    costs = value["cost_risk_delay"]
    _require(
        isinstance(costs, Mapping) and set(costs) == _COST_FIELDS,
        "learning template cost fields must be exact",
    )
    _u64(costs["effort_u64"], "learning template effort", maximum=100)
    _u64(costs["risk_u64"], "learning template risk", maximum=100)
    _u64(costs["delay_ticks"], "learning template delay")
    _require(bool(domains), "learning template must support a domain")


def _validate_pack_values(pack_kind: str, values: Mapping[str, Any]) -> None:
    _require(isinstance(values, Mapping), "learning pack values must be an object")
    if pack_kind == PACK_KIND_INTEGRATION:
        _require(
            set(values) == _INTEGRATION_FIELDS,
            "learning integration fields must be exact",
        )
        refs = values["upstream_adult_pack_refs"]
        _require(
            isinstance(refs, Mapping)
            and bool(refs)
            and all(
                isinstance(ref, Mapping)
                and set(ref) == {"pack_kind", "pack_id", "pack_version", "packet_id"}
                for ref in refs.values()
            ),
            "learning upstream adult pack refs are invalid",
        )
        _require(
            values["m4b_import_policy"]
            == "explicit-per-rule-private-import-event",
            "learning M4B import policy is invalid",
        )
        _require(
            values["legacy_source_memory_migration"]
            == "disabled-explicit-adapter-required"
            and values["legacy_practice_migration"]
            == "disabled-explicit-adapter-required",
            "legacy memory migration must remain explicit and disabled",
        )
        _require(
            values["projection_semantics"]
            == "active-applicable-retrieved-rule-to-frozen-m4a-knowledge-only",
            "learning projection semantics are invalid",
        )
        _require(
            values["capability_affordance_policy"]
            == "existing-m4a-feasibility-remains-authoritative",
            "learning capability gate is invalid",
        )
        _require(
            values["supernatural_world_effect_policy"]
            == "forbidden-private-belief-has-physical-plan-only",
            "learning supernatural boundary is invalid",
        )
        return

    if pack_kind == PACK_KIND_SOURCE_LINEAGE:
        _require(
            set(values) == _SOURCE_LINEAGE_FIELDS,
            "learning source-lineage fields must be exact",
        )
        _require(
            values["source_stages"] == list(SOURCE_STAGES),
            "learning source stages must be exact and ordered",
        )
        _require(
            values["root_independence_policy"]
            == "distinct-root-evidence-only",
            "learning root independence policy is invalid",
        )
        _require(
            values["retelling_policy"]
            == "shared-root-does-not-count-as-independent-confirmation",
            "learning retelling policy is invalid",
        )
        _require(
            values["unobserved_policy"] == "no-private-update",
            "learning unobserved policy is invalid",
        )
        _require(
            values["visible_demonstration_policy"]
            == "same-physical-context-world-facts-only-no-private-intent",
            "learning demonstration policy is invalid",
        )
        prefixes = values["record_token_prefixes"]
        _require(
            prefixes
            == {
                "template": "learning-template|",
                "root_source": "root-source|",
                "epistemic_kind": "epistemic-kind|",
            },
            "learning record token prefixes are invalid",
        )
        templates = values["record_templates"]
        _require(
            isinstance(templates, list), "learning record templates must be a list"
        )
        for template in templates:
            _validate_record_template(template)
        template_ids = [item["template_id"] for item in templates]
        _require(
            len(template_ids) == len(set(template_ids)),
            "learning template IDs must be unique",
        )
        return

    if pack_kind == PACK_KIND_MEMORY_LIFECYCLE:
        _require(
            set(values) == _MEMORY_LIFECYCLE_FIELDS,
            "learning lifecycle fields must be exact",
        )
        for field in (
            "rule_capacity_u64",
            "source_capacity_u64",
            "retrieval_limit_u64",
            "decay_interval_ticks",
            "import_grace_ticks",
        ):
            _require(_u64(values[field], f"learning {field}") > 0, f"learning {field} must be positive")
        for field in (
            "minimum_recall_confidence_u64",
            "decay_delta_u64",
            "forget_below_confidence_u64",
        ):
            _u64(values[field], f"learning {field}", maximum=100)
        _require(
            values["retrieval_limit_u64"] <= values["rule_capacity_u64"],
            "learning retrieval limit exceeds rule capacity",
        )
        _require(
            values["history_policy"] == "append-only-never-physical-delete"
            and values["terminal_policy"]
            == "superseded-and-forgotten-never-reactivate"
            and values["formation_stop_policy"] == "stop-at-rule-capacity"
            and values["retrieval_stop_policy"]
            == "stop-after-ranked-retrieval-limit",
            "learning lifecycle stop/history policies are invalid",
        )
        return

    _require(
        pack_kind == PACK_KIND_UPDATE_REVISION,
        "learning pack kind is unsupported",
    )
    _require(
        set(values) == _UPDATE_REVISION_FIELDS,
        "learning update/revision fields must be exact",
    )
    scale = _u64(values["confidence_scale_u64"], "learning confidence scale")
    _require(scale == 100, "learning confidence scale must be 100")
    initial = values["initial_confidence_by_stage"]
    _require(
        isinstance(initial, Mapping) and set(initial) == set(SOURCE_STAGES),
        "learning initial confidence stages must be exact",
    )
    for stage, amount in initial.items():
        _u64(amount, f"learning initial confidence {stage}", maximum=scale)
    for field in (
        "success_delta_u64",
        "failure_delta_u64",
        "independent_source_bonus_u64",
        "common_source_delta_u64",
        "suppression_below_confidence_u64",
        "supersede_below_confidence_u64",
    ):
        _u64(values[field], f"learning {field}", maximum=scale)
    _require(
        values["common_source_delta_u64"] == 0,
        "a common source cannot add independent confidence",
    )
    _require(
        values["failure_branch_order"]
        == [
            "interpretation_retained",
            "context_narrowed",
            "confidence_lowered",
            "exit_suppressed",
            "alternative_superseded",
        ],
        "learning failure branches must be explicit and ordered",
    )
    _require(
        values["online_tuning_policy"]
        == "forbidden-no-story-k3-recognizer-or-acceptance-feedback",
        "learning online tuning boundary is invalid",
    )


def build_resident_learning_parameter_pack(
    *,
    pack_kind: str,
    pack_id: str,
    pack_version: str,
    owner: str,
    status: str,
    source: str,
    preregistration: Mapping[str, Any],
    values: Mapping[str, Any],
) -> dict[str, Any]:
    _require(pack_kind in PACK_KINDS, "learning pack kind is invalid")
    _non_empty_string(pack_id, "learning pack ID")
    _non_empty_string(pack_version, "learning pack version")
    _non_empty_string(owner, "learning pack owner")
    _non_empty_string(source, "learning pack source")
    _require(status in _ALLOWED_STATUSES, "learning pack status is invalid")
    _validate_preregistration(preregistration)
    _validate_pack_values(pack_kind, values)
    pack = {
        "schema_version": RESIDENT_LEARNING_PARAMETER_PACK_SCHEMA_VERSION,
        "pack_kind": pack_kind,
        "pack_id": pack_id,
        "pack_version": pack_version,
        "packet_id": RESIDENT_LEARNING_PACKET_ID,
        "owner": owner,
        "status": status,
        "source": source,
        "preregistration": deepcopy(dict(preregistration)),
        "values": deepcopy(dict(values)),
    }
    pack["content_sha256"] = sha256_json(pack)
    return pack


def pack_ref(pack: Mapping[str, Any]) -> dict[str, str]:
    return {
        "pack_kind": str(pack["pack_kind"]),
        "pack_id": str(pack["pack_id"]),
        "pack_version": str(pack["pack_version"]),
        "packet_id": str(pack["packet_id"]),
    }


def _resolve_pack(contract: Mapping[str, Any], pack_kind: str) -> dict[str, Any]:
    ref = contract["execution"]["pack_refs"][pack_kind]
    registry = contract["parameter_registries"][pack_kind]
    matches = [pack for pack in registry["packs"] if pack_ref(pack) == ref]
    _require(
        len(matches) == 1,
        f"learning {pack_kind} execution pack must resolve exactly once",
    )
    return deepcopy(matches[0])


def resolve_resident_learning_packs(
    contract: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    return {kind: _resolve_pack(contract, kind) for kind in PACK_KINDS}


def validate_resident_learning_contract(
    contract: Mapping[str, Any], *, config_seed: int
) -> None:
    _require(
        isinstance(contract, Mapping) and set(contract) == _CONTRACT_FIELDS,
        "resident learning contract fields must be exact",
    )
    _require(
        contract["schema_version"] == RESIDENT_LEARNING_CONTRACT_SCHEMA_VERSION
        and contract["implementation_status"]
        == RESIDENT_LEARNING_IMPLEMENTATION_STATUS,
        "resident learning contract identity is invalid",
    )
    _require(
        contract["state_schema_version"]
        == RESIDENT_LEARNING_ECOSYSTEM_STATE_SCHEMA_VERSION
        and contract["event_schema_version"]
        == RESIDENT_LEARNING_EVENT_SCHEMA_VERSION
        and contract["projection_schema_version"]
        == RESIDENT_LEARNING_PROJECTION_SCHEMA_VERSION,
        "resident learning outer schema versions are invalid",
    )
    registries = contract["parameter_registries"]
    _require(
        isinstance(registries, Mapping) and set(registries) == set(PACK_KINDS),
        "resident learning registries must cover four responsibilities",
    )
    for kind, registry in registries.items():
        _require(
            isinstance(registry, Mapping) and set(registry) == _REGISTRY_FIELDS,
            "learning registry fields must be exact",
        )
        _require(
            registry["schema_version"]
            == RESIDENT_LEARNING_PARAMETER_REGISTRY_SCHEMA_VERSION
            and registry["pack_kind"] == kind,
            "learning registry identity is invalid",
        )
        packs = registry["packs"]
        _require(isinstance(packs, list) and bool(packs), "learning registry is empty")
        for pack in packs:
            _require(
                isinstance(pack, Mapping) and set(pack) == _PACK_FIELDS,
                "learning pack fields must be exact",
            )
            _require(
                pack["schema_version"]
                == RESIDENT_LEARNING_PARAMETER_PACK_SCHEMA_VERSION
                and pack["pack_kind"] == kind
                and pack["packet_id"] == RESIDENT_LEARNING_PACKET_ID
                and pack["status"] in _ALLOWED_STATUSES,
                "learning pack identity is invalid",
            )
            _validate_preregistration(pack["preregistration"])
            _validate_pack_values(kind, pack["values"])
            content = {key: deepcopy(pack[key]) for key in pack if key != "content_sha256"}
            _require(
                isinstance(pack["content_sha256"], str)
                and _SHA256_PATTERN.fullmatch(pack["content_sha256"]) is not None
                and pack["content_sha256"] == sha256_json(content),
                "learning pack content hash is invalid",
            )
    execution = contract["execution"]
    _require(
        isinstance(execution, Mapping) and set(execution) == _EXECUTION_FIELDS,
        "learning execution fields must be exact",
    )
    _require(
        execution["schema_version"] == RESIDENT_LEARNING_EXECUTION_SCHEMA_VERSION
        and execution["mode"] in _ALLOWED_MODES,
        "learning execution identity is invalid",
    )
    _require(
        isinstance(config_seed, int)
        and not isinstance(config_seed, bool)
        and config_seed > 0
        and isinstance(execution["seed"], int)
        and not isinstance(execution["seed"], bool)
        and execution["seed"] > 0,
        "learning seeds must be explicit positive integers",
    )
    _require(
        isinstance(execution["pack_refs"], Mapping)
        and set(execution["pack_refs"]) == set(PACK_KINDS)
        and all(
            isinstance(ref, Mapping) and set(ref) == _PACK_REF_FIELDS
            for ref in execution["pack_refs"].values()
        ),
        "learning execution pack refs are invalid",
    )
    selected = resolve_resident_learning_packs(contract)
    for kind, pack in selected.items():
        prereg = pack["preregistration"]
        _require(
            prereg["mode"] == execution["mode"]
            and prereg["fixture_set_id"] == execution["fixture_set_id"]
            and execution["seed"] in prereg["seeds"]
            and prereg["observation_window_ticks"]
            == execution["observation_window_ticks"]
            and prereg["tolerance_u64"] == execution["tolerance_u64"]
            and prereg["stop_rule"] == execution["stop_rule"],
            f"learning {kind} preregistration differs from execution",
        )
        expected_status = (
            PARAMETER_STATUS_CALIBRATION_ONLY
            if execution["mode"] == CALIBRATION_MODE
            else PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT
        )
        _require(
            pack["status"] == expected_status,
            "learning pack status differs from execution mode",
        )


def build_resident_learning_contract(
    *,
    registries: Mapping[str, Sequence[Mapping[str, Any]]],
    execution: Mapping[str, Any],
    config_seed: int,
) -> dict[str, Any]:
    contract = {
        "schema_version": RESIDENT_LEARNING_CONTRACT_SCHEMA_VERSION,
        "implementation_status": RESIDENT_LEARNING_IMPLEMENTATION_STATUS,
        "state_schema_version": RESIDENT_LEARNING_ECOSYSTEM_STATE_SCHEMA_VERSION,
        "event_schema_version": RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
        "projection_schema_version": RESIDENT_LEARNING_PROJECTION_SCHEMA_VERSION,
        "parameter_registries": {
            kind: {
                "schema_version": RESIDENT_LEARNING_PARAMETER_REGISTRY_SCHEMA_VERSION,
                "pack_kind": kind,
                "packs": [deepcopy(dict(pack)) for pack in registries[kind]],
            }
            for kind in PACK_KINDS
        },
        "execution": deepcopy(dict(execution)),
    }
    validate_resident_learning_contract(contract, config_seed=config_seed)
    return contract


def validate_learning_source(value: Mapping[str, Any]) -> dict[str, Any]:
    _require(
        isinstance(value, Mapping) and set(value) == _SOURCE_FIELDS,
        "learning source fields must be exact",
    )
    _require(
        value["schema_version"] == RESIDENT_LEARNING_SOURCE_SCHEMA_VERSION,
        "learning source schema is invalid",
    )
    _non_empty_string(value["source_id"], "learning source ID")
    _require(value["stage"] in SOURCE_STAGES, "learning source stage is invalid")
    _non_empty_string(value["root_source_id"], "learning root source ID")
    _string_list(
        value["evidence_event_ids"],
        "learning source evidence events",
        allow_empty=False,
    )
    for field in ("observed_actor_id", "carrier_object_id", "template_id", "failure_reason"):
        _require(
            value[field] is None
            or (isinstance(value[field], str) and bool(value[field])),
            f"learning source {field} is invalid",
        )
    _require(
        value["epistemic_kind"] in EPISTEMIC_KINDS,
        "learning source epistemic kind is invalid",
    )
    _require(value["outcome"] in OUTCOMES, "learning source outcome is invalid")
    _require(
        isinstance(value["payload_commitment_sha256"], str)
        and _SHA256_PATTERN.fullmatch(value["payload_commitment_sha256"])
        is not None,
        "learning source payload commitment is invalid",
    )
    _require(
        value["stage"] != SOURCE_EXPRESSION_OR_RECORD
        or value["carrier_object_id"] is not None,
        "sourced expression or record requires a physical carrier",
    )
    return deepcopy(dict(value))


def build_learning_source(
    *,
    source_id: str,
    stage: str,
    root_source_id: str,
    evidence_event_ids: Sequence[str],
    epistemic_kind: str,
    outcome: str,
    observed_actor_id: str | None = None,
    carrier_object_id: str | None = None,
    template_id: str | None = None,
    failure_reason: str | None = None,
    payload: Mapping[str, Any],
) -> dict[str, Any]:
    source = {
        "schema_version": RESIDENT_LEARNING_SOURCE_SCHEMA_VERSION,
        "source_id": source_id,
        "stage": stage,
        "root_source_id": root_source_id,
        "evidence_event_ids": list(evidence_event_ids),
        "observed_actor_id": observed_actor_id,
        "carrier_object_id": carrier_object_id,
        "template_id": template_id,
        "epistemic_kind": epistemic_kind,
        "outcome": outcome,
        "failure_reason": failure_reason,
        "payload_commitment_sha256": sha256_json(payload),
    }
    return validate_learning_source(source)


def _replace_actor_placeholder(value: Any, actor_id: str) -> Any:
    if isinstance(value, str):
        return value.replace("$actor", actor_id)
    if isinstance(value, list):
        return [_replace_actor_placeholder(item, actor_id) for item in value]
    if isinstance(value, Mapping):
        return {
            key: _replace_actor_placeholder(item, actor_id)
            for key, item in value.items()
        }
    return deepcopy(value)


def instantiate_record_template(
    template: Mapping[str, Any], *, actor_id: str
) -> dict[str, Any]:
    _validate_record_template(template)
    _non_empty_string(actor_id, "learning template actor ID")
    spec = _replace_actor_placeholder(template["physical_spec_template"], actor_id)
    _validate_physical_spec(spec, allow_placeholder=False)
    return {
        "semantic_slot": template["semantic_slot"],
        "epistemic_kind": template["epistemic_kind"],
        "content": template["content"],
        "applicability": {
            "domains": deepcopy(template["domains"]),
            "location_ids": [],
            "actor_stages": ["capable"],
            "preconditions": ["owner-private-source-is-retrievable"],
        },
        "goal_contributions": {
            "domains": deepcopy(template["domains"]),
            "expected_relief_u64": 60,
        },
        "plan_fragment": {
            "physical_spec": spec,
            "expected_observables": deepcopy(template["expected_observables"]),
            "expected_failures": deepcopy(template["expected_failures"]),
        },
        "requirements": deepcopy(template["requirements"]),
        "cost_risk_delay": deepcopy(template["cost_risk_delay"]),
    }


def adapt_demonstrated_spec(
    spec: Mapping[str, Any], *, learner_actor_id: str, observed_actor_id: str
) -> dict[str, Any]:
    """Copy only a public physical plan and retarget actor-local endpoints."""

    _validate_physical_spec(spec, allow_placeholder=False)
    _non_empty_string(learner_actor_id, "demonstration learner actor ID")
    _non_empty_string(observed_actor_id, "demonstration observed actor ID")
    adapted = _replace_actor_placeholder(
        deepcopy(dict(spec)), observed_actor_id
    )
    old_account = f"acct:{observed_actor_id}"
    new_account = f"acct:{learner_actor_id}"

    def retarget(value: Any) -> Any:
        if value == observed_actor_id:
            return learner_actor_id
        if value == old_account:
            return new_account
        if isinstance(value, list):
            return [retarget(item) for item in value]
        if isinstance(value, Mapping):
            return {key: retarget(item) for key, item in value.items()}
        return deepcopy(value)

    adapted = retarget(adapted)
    adapted["target_actor_id"] = learner_actor_id
    _validate_physical_spec(adapted, allow_placeholder=False)
    return adapted


def _rule_common_fields(
    *,
    actor_id: str,
    rule_id: str,
    source_event_id: str,
    source: Mapping[str, Any],
    confidence_u64: int,
    tick: int,
    semantics: Mapping[str, Any],
) -> dict[str, Any]:
    source = validate_learning_source(source)
    return {
        "schema_version": RESIDENT_LEARNING_RULE_SCHEMA_VERSION,
        "rule_id": rule_id,
        "owner_actor_id": actor_id,
        "semantic_slot": semantics["semantic_slot"],
        "epistemic_kind": source["epistemic_kind"],
        "content": semantics["content"],
        "source_summary": {
            "stages": [source["stage"]],
            "root_source_ids": [source["root_source_id"]],
            "source_event_ids": [source_event_id],
        },
        "confidence_u64": confidence_u64,
        "applicability": deepcopy(semantics["applicability"]),
        "goal_contributions": deepcopy(semantics["goal_contributions"]),
        "plan_fragment": deepcopy(semantics["plan_fragment"]),
        "requirements": deepcopy(semantics["requirements"]),
        "cost_risk_delay": deepcopy(semantics["cost_risk_delay"]),
        "lifecycle": {
            "status": RULE_ACTIVE,
            "reason": "formed-from-source",
            "revision_u64": 0,
            "formed_tick": tick,
            "last_evidence_tick": tick,
            "last_recalled_tick": None,
            "last_decay_tick": tick,
            "supersedes_rule_id": None,
            "superseded_by_rule_id": None,
        },
        "evidence_history": [
            {
                "source_event_id": source_event_id,
                "stage": source["stage"],
                "root_source_id": source["root_source_id"],
                "outcome": source["outcome"],
                "independent": True,
                "confidence_delta_i64": confidence_u64,
                "tick": tick,
                "branch": "formed",
            }
        ],
    }


def validate_learning_rule(
    value: Mapping[str, Any], *, confidence_scale_u64: int = 100
) -> dict[str, Any]:
    _require(
        isinstance(value, Mapping) and set(value) == _RULE_FIELDS,
        "learning rule fields must be exact",
    )
    _require(
        value["schema_version"] == RESIDENT_LEARNING_RULE_SCHEMA_VERSION,
        "learning rule schema is invalid",
    )
    _non_empty_string(value["rule_id"], "learning rule ID")
    _non_empty_string(value["owner_actor_id"], "learning rule owner")
    _non_empty_string(value["semantic_slot"], "learning semantic slot")
    _require(
        value["epistemic_kind"] in EPISTEMIC_KINDS,
        "learning rule epistemic kind is invalid",
    )
    _non_empty_string(value["content"], "learning rule content")
    summary = value["source_summary"]
    _require(
        isinstance(summary, Mapping) and set(summary) == _SOURCE_SUMMARY_FIELDS,
        "learning source summary fields must be exact",
    )
    stages = _string_list(
        summary["stages"], "learning source summary stages", allow_empty=False
    )
    _require(set(stages).issubset(SOURCE_STAGES), "learning source summary stage is invalid")
    roots = _string_list(
        summary["root_source_ids"], "learning root sources", allow_empty=False
    )
    events = _string_list(
        summary["source_event_ids"], "learning source events", allow_empty=False
    )
    _require(bool(roots) and bool(events), "learning rule requires source lineage")
    _u64(
        value["confidence_u64"],
        "learning rule confidence",
        maximum=confidence_scale_u64,
    )
    applicability = value["applicability"]
    _require(
        isinstance(applicability, Mapping)
        and set(applicability) == _APPLICABILITY_FIELDS,
        "learning applicability fields must be exact",
    )
    domains = _string_list(
        applicability["domains"], "learning applicability domains", allow_empty=False
    )
    _string_list(applicability["location_ids"], "learning applicability locations")
    _require(
        _string_list(
            applicability["actor_stages"],
            "learning applicability stages",
            allow_empty=False,
        )
        == ["capable"],
        "learned rules apply only to capable actors in M5",
    )
    _string_list(applicability["preconditions"], "learning preconditions")
    goals = value["goal_contributions"]
    _require(
        isinstance(goals, Mapping) and set(goals) == _GOAL_FIELDS,
        "learning goal fields must be exact",
    )
    _require(
        _string_list(goals["domains"], "learning goal domains", allow_empty=False)
        == domains,
        "learning goal and applicability domains differ",
    )
    _u64(goals["expected_relief_u64"], "learning expected relief", maximum=100)
    plan = value["plan_fragment"]
    _require(
        isinstance(plan, Mapping) and set(plan) == _PLAN_FIELDS,
        "learning plan fields must be exact",
    )
    _validate_physical_spec(plan["physical_spec"], allow_placeholder=False)
    _require(
        plan["physical_spec"]["target_actor_id"] == value["owner_actor_id"],
        "learning rule plan target differs from owner",
    )
    _string_list(
        plan["expected_observables"],
        "learning expected observables",
        allow_empty=False,
    )
    _string_list(
        plan["expected_failures"],
        "learning expected failures",
        allow_empty=False,
    )
    requirements = value["requirements"]
    _require(
        isinstance(requirements, Mapping)
        and set(requirements) == _REQUIREMENTS_FIELDS,
        "learning requirements fields must be exact",
    )
    _string_list(requirements["capabilities"], "learning capabilities")
    _string_list(requirements["affordances"], "learning affordances")
    costs = value["cost_risk_delay"]
    _require(
        isinstance(costs, Mapping) and set(costs) == _COST_FIELDS,
        "learning cost fields must be exact",
    )
    _u64(costs["effort_u64"], "learning effort", maximum=100)
    _u64(costs["risk_u64"], "learning risk", maximum=100)
    _u64(costs["delay_ticks"], "learning delay")
    lifecycle = value["lifecycle"]
    _require(
        isinstance(lifecycle, Mapping) and set(lifecycle) == _LIFECYCLE_FIELDS,
        "learning lifecycle fields must be exact",
    )
    _require(
        lifecycle["status"] in RULE_LIFECYCLE_STATUSES,
        "learning lifecycle status is invalid",
    )
    _non_empty_string(lifecycle["reason"], "learning lifecycle reason")
    for field in (
        "revision_u64",
        "formed_tick",
        "last_evidence_tick",
        "last_decay_tick",
    ):
        _u64(lifecycle[field], f"learning lifecycle {field}")
    for field in ("last_recalled_tick",):
        _require(
            lifecycle[field] is None
            or (
                isinstance(lifecycle[field], int)
                and not isinstance(lifecycle[field], bool)
                and lifecycle[field] >= 0
            ),
            f"learning lifecycle {field} is invalid",
        )
    for field in ("supersedes_rule_id", "superseded_by_rule_id"):
        _require(
            lifecycle[field] is None
            or (isinstance(lifecycle[field], str) and bool(lifecycle[field])),
            f"learning lifecycle {field} is invalid",
        )
    history = value["evidence_history"]
    _require(isinstance(history, list) and bool(history), "learning evidence history is empty")
    for entry in history:
        _require(
            isinstance(entry, Mapping) and set(entry) == _EVIDENCE_ENTRY_FIELDS,
            "learning evidence entry fields must be exact",
        )
        _non_empty_string(entry["source_event_id"], "learning evidence source event")
        _require(entry["stage"] in SOURCE_STAGES, "learning evidence stage is invalid")
        _non_empty_string(entry["root_source_id"], "learning evidence root source")
        _require(entry["outcome"] in OUTCOMES, "learning evidence outcome is invalid")
        _require(isinstance(entry["independent"], bool), "learning evidence independence is invalid")
        _integer(entry["confidence_delta_i64"], "learning evidence confidence delta")
        _u64(entry["tick"], "learning evidence tick")
        _non_empty_string(entry["branch"], "learning evidence branch")
    serialized = canonical_json_bytes(value).decode("utf-8").lower()
    forbidden = sorted(
        token for token in _FORBIDDEN_WORLD_AUTHORITY_TOKENS if token in serialized
    )
    _require(
        not forbidden,
        f"learning rule contains forbidden world authority: {forbidden}",
    )
    return deepcopy(dict(value))


def import_m4b_rule(
    rule: Mapping[str, Any],
    *,
    actor_id: str,
    adult_rule_event_id: str,
    tick: int,
) -> dict[str, Any]:
    _require(
        rule.get("schema_version") == RESIDENT_ADULT_RULE_SCHEMA_VERSION,
        "learning import requires an M4B rule seed",
    )
    source = build_learning_source(
        source_id=f"source:import:{actor_id}:{rule['rule_id']}",
        stage=SOURCE_M4B_INITIAL_SEED,
        root_source_id=f"m4b-root:{actor_id}:{rule['rule_id']}",
        evidence_event_ids=[adult_rule_event_id],
        epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
        outcome=OUTCOME_EXPOSURE,
        payload=rule,
    )
    semantics = {
        "semantic_slot": f"m4b:{rule['rule_id']}",
        "content": f"imported:{rule['source']['type']}:{rule['rule_id']}",
        "applicability": deepcopy(rule["applicability"]),
        "goal_contributions": deepcopy(rule["goal_contributions"]),
        "plan_fragment": deepcopy(rule["plan_fragment"]),
        "requirements": deepcopy(rule["requirements"]),
        "cost_risk_delay": deepcopy(rule["cost_risk_delay"]),
    }
    imported = _rule_common_fields(
        actor_id=actor_id,
        rule_id=f"learned:{actor_id}:import:{rule['rule_id']}",
        source_event_id=adult_rule_event_id,
        source=source,
        confidence_u64=int(rule["confidence_u64"]),
        tick=tick,
        semantics=semantics,
    )
    imported["lifecycle"]["reason"] = "explicit-m4b-import"
    imported["evidence_history"][0]["branch"] = "imported"
    return validate_learning_rule(imported)


def form_learning_rule(
    *,
    actor_id: str,
    rule_id: str,
    source_event_id: str,
    source: Mapping[str, Any],
    semantics: Mapping[str, Any],
    tick: int,
    update_pack: Mapping[str, Any],
) -> dict[str, Any]:
    values = update_pack["values"]
    initial = int(values["initial_confidence_by_stage"][source["stage"]])
    rule = _rule_common_fields(
        actor_id=actor_id,
        rule_id=rule_id,
        source_event_id=source_event_id,
        source=source,
        confidence_u64=initial,
        tick=tick,
        semantics=semantics,
    )
    return validate_learning_rule(
        rule, confidence_scale_u64=values["confidence_scale_u64"]
    )


def revise_learning_rule(
    rule: Mapping[str, Any],
    *,
    source_event_id: str,
    source: Mapping[str, Any],
    tick: int,
    update_pack: Mapping[str, Any],
    contextual_failure: bool = False,
) -> tuple[dict[str, Any], str]:
    values = update_pack["values"]
    current = validate_learning_rule(
        rule, confidence_scale_u64=values["confidence_scale_u64"]
    )
    _require(
        current["lifecycle"]["status"] not in TERMINAL_RULE_STATUSES,
        "terminal learning rule cannot be revised",
    )
    source = validate_learning_source(source)
    roots = current["source_summary"]["root_source_ids"]
    independent = source["root_source_id"] not in roots
    if not independent:
        delta = int(values["common_source_delta_u64"])
        branch = "common-source-no-independent-confirmation"
    elif source["outcome"] == OUTCOME_SUCCESS:
        delta = int(values["success_delta_u64"]) + int(
            values["independent_source_bonus_u64"]
        )
        branch = "confidence-raised"
    elif source["outcome"] == OUTCOME_FAILURE:
        delta = -int(values["failure_delta_u64"])
        projected = max(0, int(current["confidence_u64"]) + delta)
        if (
            current["epistemic_kind"] == EPISTEMIC_SYMBOLIC_BELIEF
            and len(roots) >= 2
        ):
            branch = "interpretation-retained"
        elif contextual_failure:
            branch = "context-narrowed"
        elif projected < int(values["suppression_below_confidence_u64"]):
            branch = "exit-suppressed"
        else:
            branch = "confidence-lowered"
    else:
        delta = int(values["independent_source_bonus_u64"]) if independent else 0
        branch = "independent-source-added" if independent else branch

    revised = deepcopy(current)
    revised["confidence_u64"] = max(
        0,
        min(
            int(values["confidence_scale_u64"]),
            int(current["confidence_u64"]) + delta,
        ),
    )
    summary = revised["source_summary"]
    if source["stage"] not in summary["stages"]:
        summary["stages"].append(source["stage"])
    if independent:
        summary["root_source_ids"].append(source["root_source_id"])
    summary["source_event_ids"].append(source_event_id)
    lifecycle = revised["lifecycle"]
    lifecycle["revision_u64"] += 1
    lifecycle["last_evidence_tick"] = tick
    lifecycle["reason"] = branch
    if branch == "context-narrowed" and source["failure_reason"]:
        precondition = f"exclude-context:{source['failure_reason']}"
        if precondition not in revised["applicability"]["preconditions"]:
            revised["applicability"]["preconditions"].append(precondition)
    if branch == "exit-suppressed":
        lifecycle["status"] = RULE_SUPPRESSED
    revised["evidence_history"].append(
        {
            "source_event_id": source_event_id,
            "stage": source["stage"],
            "root_source_id": source["root_source_id"],
            "outcome": source["outcome"],
            "independent": independent,
            "confidence_delta_i64": delta,
            "tick": tick,
            "branch": branch,
        }
    )
    return (
        validate_learning_rule(
            revised, confidence_scale_u64=values["confidence_scale_u64"]
        ),
        branch,
    )


def decay_learning_rule(
    rule: Mapping[str, Any],
    *,
    tick: int,
    lifecycle_pack: Mapping[str, Any],
    update_pack: Mapping[str, Any],
) -> tuple[dict[str, Any] | None, str | None]:
    values = lifecycle_pack["values"]
    current = validate_learning_rule(
        rule,
        confidence_scale_u64=update_pack["values"]["confidence_scale_u64"],
    )
    lifecycle = current["lifecycle"]
    if lifecycle["status"] in TERMINAL_RULE_STATUSES:
        return None, None
    grace_end = lifecycle["formed_tick"] + int(values["import_grace_ticks"])
    due_from = max(lifecycle["last_evidence_tick"], lifecycle["last_decay_tick"])
    if tick <= grace_end or tick - due_from < int(values["decay_interval_ticks"]):
        return None, None
    decayed = deepcopy(current)
    delta = -int(values["decay_delta_u64"])
    decayed["confidence_u64"] = max(0, decayed["confidence_u64"] + delta)
    decayed["lifecycle"]["revision_u64"] += 1
    decayed["lifecycle"]["last_decay_tick"] = tick
    decayed["lifecycle"]["reason"] = "explicit-decay"
    branch = "decayed"
    if decayed["confidence_u64"] < int(values["forget_below_confidence_u64"]):
        decayed["lifecycle"]["status"] = RULE_FORGOTTEN
        decayed["lifecycle"]["reason"] = "forgotten-below-explicit-threshold"
        branch = "forgotten"
    return validate_learning_rule(decayed), branch


def supersede_learning_rule(
    rule: Mapping[str, Any], *, replacement_rule_id: str
) -> dict[str, Any]:
    current = validate_learning_rule(rule)
    _require(
        current["lifecycle"]["status"] not in TERMINAL_RULE_STATUSES,
        "terminal learning rule cannot be superseded",
    )
    updated = deepcopy(current)
    updated["lifecycle"]["status"] = RULE_SUPERSEDED
    updated["lifecycle"]["reason"] = "alternative-superseded"
    updated["lifecycle"]["revision_u64"] += 1
    updated["lifecycle"]["superseded_by_rule_id"] = _non_empty_string(
        replacement_rule_id, "replacement learning rule ID"
    )
    return validate_learning_rule(updated)


def recalled_learning_rules(
    rules: Sequence[Mapping[str, Any]],
    *,
    actor_stage: str,
    location_id: str,
    active_goal_domain: str | None,
    lifecycle_pack: Mapping[str, Any],
) -> list[dict[str, Any]]:
    values = lifecycle_pack["values"]
    minimum = int(values["minimum_recall_confidence_u64"])
    eligible: list[dict[str, Any]] = []
    for rule in rules:
        parsed = validate_learning_rule(rule)
        applicability = parsed["applicability"]
        locations = applicability["location_ids"]
        if (
            parsed["lifecycle"]["status"] == RULE_ACTIVE
            and parsed["confidence_u64"] >= minimum
            and actor_stage in applicability["actor_stages"]
            and (not locations or location_id in locations)
            and (
                active_goal_domain is None
                or active_goal_domain in parsed["goal_contributions"]["domains"]
            )
        ):
            eligible.append(parsed)
    eligible.sort(
        key=lambda item: (
            -int(item["confidence_u64"]),
            -int(item["lifecycle"]["last_evidence_tick"]),
            item["rule_id"],
        )
    )
    return eligible[: int(values["retrieval_limit_u64"])]


def project_learning_rule_to_agency_knowledge(
    rule: Mapping[str, Any], *, source_event_id: str
) -> dict[str, Any]:
    parsed = validate_learning_rule(rule)
    _require(
        parsed["lifecycle"]["status"] == RULE_ACTIVE,
        "only an active learned rule may project to M4A",
    )
    return {
        "knowledge_id": parsed["rule_id"],
        "source_event_id": _non_empty_string(
            source_event_id, "learning rule projection source event"
        ),
        "certainty_u64": parsed["confidence_u64"],
        "supports_domains": deepcopy(parsed["goal_contributions"]["domains"]),
        "physical_spec": deepcopy(parsed["plan_fragment"]["physical_spec"]),
    }


def source_template_by_id(
    source_pack: Mapping[str, Any], template_id: str
) -> dict[str, Any]:
    matches = [
        item
        for item in source_pack["values"]["record_templates"]
        if item["template_id"] == template_id
    ]
    _require(len(matches) == 1, "learning source template must resolve exactly once")
    return deepcopy(matches[0])


__all__ = [
    "EPISTEMIC_NATURALISTIC_RULE",
    "EPISTEMIC_SYMBOLIC_BELIEF",
    "OUTCOME_EXPOSURE",
    "OUTCOME_FAILURE",
    "OUTCOME_SUCCESS",
    "PACK_KIND_INTEGRATION",
    "PACK_KIND_MEMORY_LIFECYCLE",
    "PACK_KIND_SOURCE_LINEAGE",
    "PACK_KIND_UPDATE_REVISION",
    "PACK_KINDS",
    "RESIDENT_LEARNING_ACTOR_STATE_SCHEMA_VERSION",
    "RESIDENT_LEARNING_CONFIG_SCHEMA_VERSION",
    "RESIDENT_LEARNING_CONTRACT_SCHEMA_VERSION",
    "RESIDENT_LEARNING_ECOSYSTEM_STATE_SCHEMA_VERSION",
    "RESIDENT_LEARNING_EVENT_SCHEMA_VERSION",
    "RESIDENT_LEARNING_EXECUTION_SCHEMA_VERSION",
    "RESIDENT_LEARNING_IMPLEMENTATION_STATUS",
    "RESIDENT_LEARNING_PARAMETER_REGISTRY_SCHEMA_VERSION",
    "RESIDENT_LEARNING_PROJECTION_SCHEMA_VERSION",
    "RESIDENT_LEARNING_RULE_SCHEMA_VERSION",
    "RESIDENT_LEARNING_SOURCE_SCHEMA_VERSION",
    "RESIDENT_LEARNING_STATE_SCHEMA_VERSION",
    "RULE_ACTIVE",
    "RULE_FORGOTTEN",
    "RULE_SUPERSEDED",
    "SOURCE_DIRECT_OUTCOME",
    "SOURCE_EXPRESSION_OR_RECORD",
    "SOURCE_M4B_INITIAL_SEED",
    "SOURCE_OBSERVED_DEMONSTRATION",
    "adapt_demonstrated_spec",
    "build_learning_source",
    "build_resident_learning_contract",
    "build_resident_learning_parameter_pack",
    "decay_learning_rule",
    "form_learning_rule",
    "import_m4b_rule",
    "instantiate_record_template",
    "pack_ref",
    "project_learning_rule_to_agency_knowledge",
    "recalled_learning_rules",
    "resolve_resident_learning_packs",
    "revise_learning_rule",
    "source_template_by_id",
    "supersede_learning_rule",
    "validate_learning_rule",
    "validate_learning_source",
    "validate_resident_learning_contract",
]
