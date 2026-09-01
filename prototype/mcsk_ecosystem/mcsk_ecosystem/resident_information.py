"""P1 source, perception, delivery, and information-lineage foundation.

This module is deliberately narrower than learning or action selection.  It
defines an opt-in v14 contract, exact append-only record shapes, deterministic
source/context helpers, and three separately built read views.  It never
chooses an action or writes knowledge, rules, body, inventory, relation, Goal,
or macro-social authority.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from copy import deepcopy
import re
from typing import Any

from .canonical import sha256_json
from .errors import ContractViolation
from .resident_action import OBSERVATION_CLAIM_BELIEF, WORLD_SETTLED_FACT
from .resident_parent import (
    RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
    RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
)


# @section:versions_contract_and_event_kinds - P1 精确版本、合同与事件分类
RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION = "mcsk-ecosystem-config-v14"
RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION = "mcsk-ecosystem-state-v14"
RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION = "mcsk-ecosystem-event-v12"
RESIDENT_INFORMATION_CONTRACT_SCHEMA_VERSION = (
    "mcsk-resident-information-lineage-contract-v1"
)
RESIDENT_INFORMATION_STATE_SCHEMA_VERSION = (
    "mcsk-resident-information-lineage-state-v1"
)
RESIDENT_INFORMATION_READ_SCHEMA_VERSION = (
    "mcsk-resident-information-lineage-read-v1"
)
RESIDENT_INFORMATION_READ_REQUEST_SCHEMA_VERSION = (
    "mcsk-resident-information-lineage-read-request-v1"
)
RESIDENT_INFORMATION_READ_SOURCE_SCHEMA_VERSION = (
    "mcsk-resident-information-lineage-read-source-v1"
)
RESIDENT_INFORMATION_IMPLEMENTATION_STATUS = "P1_REFERENCE_ONLY"

FACT_SOURCE_SCHEMA_VERSION = "mcsk-information-fact-source-v1"
PERSONAL_OBSERVATION_SCHEMA_VERSION = "mcsk-information-personal-observation-v1"
MESSAGE_SCHEMA_VERSION = "mcsk-information-message-v1"
DELIVERY_SCHEMA_VERSION = "mcsk-information-delivery-v1"
RECEIPT_SCHEMA_VERSION = "mcsk-information-receipt-v1"
RELAY_SCHEMA_VERSION = "mcsk-information-relay-v1"
DIRECT_INTERACTION_SCHEMA_VERSION = "mcsk-information-direct-interaction-v1"
INFORMATION_LIFECYCLE_SCHEMA_VERSION = "mcsk-information-lifecycle-v1"

EVENT_FACT_OBSERVED = "resident_information_fact_observed"
EVENT_MESSAGE_PUBLISHED = "resident_information_message_published"
EVENT_MESSAGE_DELIVERED = "resident_information_message_delivered"
EVENT_RECEIPT_RECORDED = "resident_information_receipt_recorded"
EVENT_MESSAGE_RELAYED = "resident_information_message_relayed"
EVENT_DIRECT_INTERACTION_RECORDED = (
    "resident_information_direct_interaction_recorded"
)
EVENT_PUBLIC_LIFECYCLE_RECORDED = (
    "resident_information_public_lifecycle_recorded"
)
EVENT_PRIVATE_LIFECYCLE_RECORDED = (
    "resident_information_private_lifecycle_recorded"
)
EVENT_SUBJECT_REVISED = "resident_information_subject_revised"

P1_EVENT_KINDS = frozenset(
    {
        EVENT_FACT_OBSERVED,
        EVENT_MESSAGE_PUBLISHED,
        EVENT_MESSAGE_DELIVERED,
        EVENT_RECEIPT_RECORDED,
        EVENT_MESSAGE_RELAYED,
        EVENT_DIRECT_INTERACTION_RECORDED,
        EVENT_PUBLIC_LIFECYCLE_RECORDED,
        EVENT_PRIVATE_LIFECYCLE_RECORDED,
        EVENT_SUBJECT_REVISED,
    }
)
P1_PRIVATE_EVENT_KINDS = frozenset(
    {
        EVENT_FACT_OBSERVED,
        EVENT_RECEIPT_RECORDED,
        EVENT_PRIVATE_LIFECYCLE_RECORDED,
    }
)
P1_WORLD_EVENT_KINDS = frozenset(
    {
        EVENT_MESSAGE_PUBLISHED,
        EVENT_MESSAGE_DELIVERED,
        EVENT_MESSAGE_RELAYED,
        EVENT_PUBLIC_LIFECYCLE_RECORDED,
        EVENT_SUBJECT_REVISED,
    }
)
P1_AUDIT_EVENT_KINDS = frozenset({EVENT_DIRECT_INTERACTION_RECORDED})

ROOT_ELIGIBLE_SETTLED_KINDS = frozenset(
    {
        "resource_transferred",
        "resource_transformed",
        "resident_care_settled",
        "resident_body_support_applied",
        "resident_body_state_changed",
        "actor_born",
        "actor_grew",
        "actor_died",
        "physical_object_seeded",
        "object_relocated",
        "object_state_changed",
        "body_block_changed",
        "resident_threat_contact_resolved",
        "resident_threat_response_settled",
    }
)

_CONTRACT_FIELDS = frozenset(
    {
        "schema_version",
        "implementation_status",
        "config_schema_version",
        "state_schema_version",
        "event_schema_version",
        "read_schema_version",
        "upstream_parent",
        "root_eligible_settled_kinds",
        "event_kinds",
        "visibility_policy",
        "authorizations",
    }
)
_UPSTREAM_FIELDS = frozenset(
    {
        "config_schema_version",
        "state_schema_version",
        "event_schema_version",
        "contract_sha256",
    }
)
_VISIBILITY_FIELDS = frozenset(
    {
        "public",
        "self",
        "audit",
        "construction_policy",
        "distinct_root_policy",
    }
)
_AUTHORIZATION_FIELDS = frozenset(
    {
        "knowledge_write",
        "rule_write",
        "capability_write",
        "body_write",
        "inventory_write",
        "relation_write",
        "goal_write",
        "selector_input",
        "group_actor",
        "leadership_state",
        "ritual_authority",
        "certificate_write",
        "recognizer_authority",
        "production_deployment",
    }
)

_HASH_PATTERN = re.compile(r"[0-9a-f]{64}")
MAX_U64 = (1 << 64) - 1


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ContractViolation(message)


def _require_exact(value: Any, fields: frozenset[str], label: str) -> Mapping[str, Any]:
    _require(
        isinstance(value, Mapping) and set(value) == fields,
        f"{label} fields must be exact: {sorted(fields)}",
    )
    return value


def _require_string(value: Any, label: str) -> str:
    _require(
        isinstance(value, str) and bool(value) and value == value.strip(),
        f"{label} must be a non-empty trimmed string",
    )
    return value


def _require_optional_string(value: Any, label: str) -> str | None:
    if value is None:
        return None
    return _require_string(value, label)


def _require_u64(value: Any, label: str) -> int:
    _require(
        isinstance(value, int)
        and not isinstance(value, bool)
        and 0 <= value <= MAX_U64,
        f"{label} must fit in u64",
    )
    return value


def _require_hash(value: Any, label: str) -> str:
    _require(
        isinstance(value, str) and _HASH_PATTERN.fullmatch(value) is not None,
        f"{label} must be a lowercase SHA-256 digest",
    )
    return value


def stable_record_id(prefix: str, material: Mapping[str, Any]) -> str:
    """Return one content-addressed P1 record identity."""

    _require_string(prefix, "record ID prefix")
    return f"{prefix}:{sha256_json(material)[:24]}"


def build_resident_information_contract(
    *, resident_parent_contract: Mapping[str, Any]
) -> dict[str, Any]:
    """Build the exact additive config-v14 P1 boundary."""

    contract = {
        "schema_version": RESIDENT_INFORMATION_CONTRACT_SCHEMA_VERSION,
        "implementation_status": RESIDENT_INFORMATION_IMPLEMENTATION_STATUS,
        "config_schema_version": RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
        "state_schema_version": RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
        "event_schema_version": RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
        "read_schema_version": RESIDENT_INFORMATION_READ_SCHEMA_VERSION,
        "upstream_parent": {
            "config_schema_version": RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
            "state_schema_version": RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION,
            "event_schema_version": RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
            "contract_sha256": sha256_json(resident_parent_contract),
        },
        "root_eligible_settled_kinds": sorted(ROOT_ELIGIBLE_SETTLED_KINDS),
        "event_kinds": sorted(P1_EVENT_KINDS),
        "visibility_policy": {
            "public": "safe-facts-public-messages-and-deliveries-no-private-records",
            "self": "public-plus-only-requesting-actors-private-records",
            "audit": "complete-p1-chain-without-unrelated-private-state",
            "construction_policy": "separate-builders-never-audit-then-redact",
            "distinct_root_policy": "count-only-roots-visible-in-current-view",
        },
        "authorizations": {field: False for field in sorted(_AUTHORIZATION_FIELDS)},
    }
    validate_resident_information_contract(
        contract, resident_parent_contract=resident_parent_contract
    )
    return contract


def validate_resident_information_contract(
    contract: Mapping[str, Any], *, resident_parent_contract: Mapping[str, Any]
) -> None:
    """Validate version lineage, content address, and zero-authority boundary."""

    _require_exact(contract, _CONTRACT_FIELDS, "resident information contract")
    _require(
        contract["schema_version"] == RESIDENT_INFORMATION_CONTRACT_SCHEMA_VERSION
        and contract["implementation_status"]
        == RESIDENT_INFORMATION_IMPLEMENTATION_STATUS
        and contract["config_schema_version"]
        == RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION
        and contract["state_schema_version"]
        == RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION
        and contract["event_schema_version"]
        == RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION
        and contract["read_schema_version"]
        == RESIDENT_INFORMATION_READ_SCHEMA_VERSION,
        "resident information version lineage is invalid",
    )
    upstream = _require_exact(
        contract["upstream_parent"], _UPSTREAM_FIELDS, "resident information upstream"
    )
    _require(
        dict(upstream)
        == {
            "config_schema_version": RESIDENT_PARENT_CONFIG_SCHEMA_VERSION,
            "state_schema_version": RESIDENT_PARENT_ECOSYSTEM_STATE_SCHEMA_VERSION,
            "event_schema_version": RESIDENT_PARENT_EVENT_SCHEMA_VERSION,
            "contract_sha256": sha256_json(resident_parent_contract),
        },
        "resident information upstream parent commitment is invalid",
    )
    _require(
        contract["root_eligible_settled_kinds"]
        == sorted(ROOT_ELIGIBLE_SETTLED_KINDS),
        "resident information root allowlist drifted",
    )
    _require(
        contract["event_kinds"] == sorted(P1_EVENT_KINDS),
        "resident information event-kind registry drifted",
    )
    visibility = _require_exact(
        contract["visibility_policy"],
        _VISIBILITY_FIELDS,
        "resident information visibility policy",
    )
    _require(
        visibility["public"]
        == "safe-facts-public-messages-and-deliveries-no-private-records"
        and visibility["self"]
        == "public-plus-only-requesting-actors-private-records"
        and visibility["audit"]
        == "complete-p1-chain-without-unrelated-private-state"
        and visibility["construction_policy"]
        == "separate-builders-never-audit-then-redact"
        and visibility["distinct_root_policy"]
        == "count-only-roots-visible-in-current-view",
        "resident information visibility policy is invalid",
    )
    authorizations = _require_exact(
        contract["authorizations"],
        _AUTHORIZATION_FIELDS,
        "resident information authorizations",
    )
    _require(
        all(value is False for value in authorizations.values()),
        "resident information P1 cannot authorize downstream writes",
    )


def information_contract_commitment(contract: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": RESIDENT_INFORMATION_CONTRACT_SCHEMA_VERSION,
        "implementation_status": RESIDENT_INFORMATION_IMPLEMENTATION_STATUS,
        "contract_sha256": sha256_json(contract),
        "upstream_parent": deepcopy(contract["upstream_parent"]),
        "authorizations": deepcopy(contract["authorizations"]),
    }


# @section:exact_record_shapes - 八类 P1 记录的 exact-key 校验
FACT_SOURCE_FIELDS = frozenset(
    {
        "schema_version",
        "fact_source_id",
        "root_source_id",
        "source_event_id",
        "source_event_kind",
        "source_event_schema_version",
        "source_event_sequence_u64",
        "source_tick",
        "location_id",
        "space_id",
        "source_payload_sha256",
        "source_event_hash",
        "truth_basis",
        "safe_summary",
    }
)
PERSONAL_OBSERVATION_FIELDS = frozenset(
    {
        "schema_version",
        "observation_id",
        "observer_actor_id",
        "age_ticks_u64",
        "life_stage",
        "perception_mode",
        "observed_tick",
        "observed_sequence_u64",
        "location_id",
        "space_id",
        "context_event_id",
        "direct_source_event_id",
        "perception_evidence_event_ids",
        "fact_source_id",
        "root_source_id",
        "content_commitment_sha256",
        "uncertainty_status",
    }
)
MESSAGE_FIELDS = frozenset(
    {
        "schema_version",
        "message_id",
        "message_type",
        "sender_actor_id",
        "public_content",
        "public_content_sha256",
        "truth_status",
        "fact_source_id",
        "root_source_id",
        "direct_source_event_id",
        "original_message_id",
        "predecessor_message_id",
        "relay_hop_u64",
        "actor_path",
        "sent_tick",
        "sent_sequence_u64",
        "location_id",
        "space_id",
        "expires_tick",
        "signal_emitted_event_id",
        "settled_action_event_id",
    }
)
DELIVERY_FIELDS = frozenset(
    {
        "schema_version",
        "delivery_id",
        "message_id",
        "send_event_id",
        "signal_id",
        "signal_arrived_event_id",
        "sender_actor_id",
        "recipient_actor_id",
        "delivered_tick",
        "delivered_sequence_u64",
        "location_id",
        "space_id",
        "fact_source_id",
        "root_source_id",
        "original_message_id",
        "relay_hop_u64",
        "payload_commitment_sha256",
        "passive",
        "major_action_count_delta_u64",
    }
)
RECEIPT_FIELDS = frozenset(
    {
        "schema_version",
        "receipt_id",
        "recipient_actor_id",
        "delivery_id",
        "message_id",
        "direct_source_event_id",
        "received_tick",
        "received_sequence_u64",
        "location_id",
        "space_id",
        "fact_source_id",
        "root_source_id",
        "original_message_id",
        "public_content_sha256",
        "perception_mode",
        "claim_truth_status",
        "passive",
        "major_action_count_delta_u64",
    }
)
RELAY_HOP_FIELDS = frozenset(
    {
        "hop_u64",
        "sender_actor_id",
        "message_id",
        "send_event_id",
        "recipient_actor_id",
        "delivery_event_id",
        "receipt_event_id",
    }
)
RELAY_FIELDS = frozenset(
    {
        "schema_version",
        "relay_id",
        "relay_actor_id",
        "prior_receipt_id",
        "prior_receipt_event_id",
        "predecessor_message_id",
        "relay_message_id",
        "original_message_id",
        "fact_source_id",
        "root_source_id",
        "relay_hop_u64",
        "actor_path",
        "hop_chain",
        "relayed_tick",
        "relayed_sequence_u64",
        "new_send_event_id",
        "settled_action_event_id",
    }
)
DIRECT_INTERACTION_FIELDS = frozenset(
    {
        "schema_version",
        "interaction_evidence_id",
        "party_actor_ids",
        "basis_kind",
        "source_event_ids",
        "occurred_tick",
        "location_id",
        "space_id",
        "root_evidence_event_id",
        "source_commitment_sha256",
    }
)
INFORMATION_LIFECYCLE_FIELDS = frozenset(
    {
        "schema_version",
        "lifecycle_record_id",
        "subject_kind",
        "subject_id",
        "root_source_id",
        "previous_head_event_id",
        "revision_u64",
        "transition",
        "from_status",
        "to_status",
        "reason_code",
        "effective_tick",
        "evidence_event_ids",
        "new_subject_id",
        "expires_tick",
    }
)

OBSERVATION_MODES = frozenset(
    {"visual_at_source", "auditory_per_recipient_delivery"}
)
UNCERTAINTY_STATUSES = frozenset(
    {"DIRECT_PERCEPTION_LIMITED", "RECEIVED_CLAIM_UNVERIFIED_TRUTH"}
)
LIFECYCLE_STATUSES = frozenset(
    {"active", "expired", "refuted", "revised", "replaced"}
)
LIFECYCLE_TRANSITIONS = frozenset(
    {"expire", "refute", "revise", "replace"}
)


def validate_fact_source_record(value: Any) -> Mapping[str, Any]:
    record = _require_exact(value, FACT_SOURCE_FIELDS, "FactSource")
    _require(record["schema_version"] == FACT_SOURCE_SCHEMA_VERSION, "FactSource schema is invalid")
    for field in (
        "fact_source_id",
        "root_source_id",
        "source_event_id",
        "source_event_kind",
        "source_event_schema_version",
        "location_id",
    ):
        _require_string(record[field], f"FactSource {field}")
    _require_optional_string(record["space_id"], "FactSource space_id")
    _require_u64(record["source_event_sequence_u64"], "FactSource source sequence")
    _require_u64(record["source_tick"], "FactSource source tick")
    _require_hash(record["source_payload_sha256"], "FactSource payload commitment")
    _require_hash(record["source_event_hash"], "FactSource event hash")
    _require(record["truth_basis"] == WORLD_SETTLED_FACT, "FactSource truth basis is invalid")
    summary = _require_exact(
        record["safe_summary"],
        frozenset(
            {
                "event_kind",
                "actor_id",
                "location_id",
                "space_id",
                "event_tick",
                "event_sequence_u64",
            }
        ),
        "FactSource safe summary",
    )
    _require_string(summary["event_kind"], "safe summary kind")
    _require_string(summary["actor_id"], "safe summary actor")
    _require_string(summary["location_id"], "safe summary location")
    _require_optional_string(summary["space_id"], "safe summary space")
    _require_u64(summary["event_tick"], "safe summary tick")
    _require_u64(summary["event_sequence_u64"], "safe summary sequence")
    return record


def validate_personal_observation_record(value: Any) -> Mapping[str, Any]:
    record = _require_exact(
        value, PERSONAL_OBSERVATION_FIELDS, "PersonalObservation"
    )
    _require(
        record["schema_version"] == PERSONAL_OBSERVATION_SCHEMA_VERSION,
        "PersonalObservation schema is invalid",
    )
    for field in (
        "observation_id",
        "observer_actor_id",
        "life_stage",
        "location_id",
        "context_event_id",
        "direct_source_event_id",
        "fact_source_id",
        "root_source_id",
    ):
        _require_string(record[field], f"PersonalObservation {field}")
    _require_optional_string(record["space_id"], "PersonalObservation space")
    for field in ("age_ticks_u64", "observed_tick", "observed_sequence_u64"):
        _require_u64(record[field], f"PersonalObservation {field}")
    _require(
        record["perception_mode"] in OBSERVATION_MODES,
        "PersonalObservation perception mode is invalid",
    )
    evidence_ids = record["perception_evidence_event_ids"]
    _require(
        isinstance(evidence_ids, list)
        and bool(evidence_ids)
        and all(isinstance(item, str) and bool(item) for item in evidence_ids)
        and len(evidence_ids) == len(set(evidence_ids)),
        "PersonalObservation perception evidence is invalid",
    )
    _require_hash(
        record["content_commitment_sha256"],
        "PersonalObservation content commitment",
    )
    _require(
        record["uncertainty_status"] in UNCERTAINTY_STATUSES,
        "PersonalObservation uncertainty status is invalid",
    )
    return record


def _validate_actor_path(value: Any, *, label: str) -> list[str]:
    _require(
        isinstance(value, list)
        and bool(value)
        and all(isinstance(item, str) and bool(item) for item in value)
        and len(value) == len(set(value)),
        f"{label} must be a non-empty acyclic actor path",
    )
    return value


def validate_message_record(value: Any) -> Mapping[str, Any]:
    record = _require_exact(value, MESSAGE_FIELDS, "Message")
    _require(record["schema_version"] == MESSAGE_SCHEMA_VERSION, "Message schema is invalid")
    for field in (
        "message_id",
        "sender_actor_id",
        "public_content_sha256",
        "fact_source_id",
        "root_source_id",
        "direct_source_event_id",
        "original_message_id",
        "location_id",
        "signal_emitted_event_id",
        "settled_action_event_id",
    ):
        _require_string(record[field], f"Message {field}")
    _require(record["message_type"] == "sourced_public_statement", "Message type is invalid")
    _require(isinstance(record["public_content"], Mapping), "Message public content must be structured")
    _require_hash(record["public_content_sha256"], "Message public content hash")
    _require(
        record["public_content_sha256"] == sha256_json(record["public_content"]),
        "Message public content commitment mismatch",
    )
    _require(
        record["truth_status"] == "PUBLIC_CLAIM_NOT_SETTLED_TRUTH",
        "Message cannot claim settled truth",
    )
    _require_optional_string(record["predecessor_message_id"], "Message predecessor")
    _require_u64(record["relay_hop_u64"], "Message relay hop")
    path = _validate_actor_path(record["actor_path"], label="Message actor path")
    _require(path[-1] == record["sender_actor_id"], "Message actor path must end at sender")
    for field in ("sent_tick", "sent_sequence_u64", "expires_tick"):
        _require_u64(record[field], f"Message {field}")
    _require(record["expires_tick"] > record["sent_tick"], "Message lifetime is invalid")
    _require_optional_string(record["space_id"], "Message space")
    if record["relay_hop_u64"] == 0:
        _require(
            record["predecessor_message_id"] is None
            and record["original_message_id"] == record["message_id"]
            and path == [record["sender_actor_id"]],
            "initial Message root/path fields are invalid",
        )
    else:
        _require(
            record["predecessor_message_id"] is not None
            and record["original_message_id"] != record["message_id"]
            and len(path) == record["relay_hop_u64"] + 1,
            "relayed Message root/path fields are invalid",
        )
    return record


def validate_delivery_record(value: Any) -> Mapping[str, Any]:
    record = _require_exact(value, DELIVERY_FIELDS, "Delivery")
    _require(record["schema_version"] == DELIVERY_SCHEMA_VERSION, "Delivery schema is invalid")
    for field in (
        "delivery_id",
        "message_id",
        "send_event_id",
        "signal_id",
        "signal_arrived_event_id",
        "sender_actor_id",
        "recipient_actor_id",
        "location_id",
        "fact_source_id",
        "root_source_id",
        "original_message_id",
    ):
        _require_string(record[field], f"Delivery {field}")
    _require(record["sender_actor_id"] != record["recipient_actor_id"], "Delivery cannot target sender")
    for field in ("delivered_tick", "delivered_sequence_u64", "relay_hop_u64"):
        _require_u64(record[field], f"Delivery {field}")
    _require_optional_string(record["space_id"], "Delivery space")
    _require_hash(record["payload_commitment_sha256"], "Delivery payload commitment")
    _require(
        record["passive"] is True and record["major_action_count_delta_u64"] == 0,
        "Delivery must remain passive and action-free",
    )
    return record


def validate_receipt_record(value: Any) -> Mapping[str, Any]:
    record = _require_exact(value, RECEIPT_FIELDS, "Receipt")
    _require(record["schema_version"] == RECEIPT_SCHEMA_VERSION, "Receipt schema is invalid")
    for field in (
        "receipt_id",
        "recipient_actor_id",
        "delivery_id",
        "message_id",
        "direct_source_event_id",
        "location_id",
        "fact_source_id",
        "root_source_id",
        "original_message_id",
    ):
        _require_string(record[field], f"Receipt {field}")
    for field in ("received_tick", "received_sequence_u64"):
        _require_u64(record[field], f"Receipt {field}")
    _require_optional_string(record["space_id"], "Receipt space")
    _require_hash(record["public_content_sha256"], "Receipt content commitment")
    _require(
        record["perception_mode"] == "heard_by_explicit_delivery"
        and record["claim_truth_status"] == "UNVERIFIED"
        and record["passive"] is True
        and record["major_action_count_delta_u64"] == 0,
        "Receipt hearing/truth/action boundary is invalid",
    )
    return record


def validate_relay_record(value: Any) -> Mapping[str, Any]:
    record = _require_exact(value, RELAY_FIELDS, "Relay")
    _require(record["schema_version"] == RELAY_SCHEMA_VERSION, "Relay schema is invalid")
    for field in (
        "relay_id",
        "relay_actor_id",
        "prior_receipt_id",
        "prior_receipt_event_id",
        "predecessor_message_id",
        "relay_message_id",
        "original_message_id",
        "fact_source_id",
        "root_source_id",
        "new_send_event_id",
        "settled_action_event_id",
    ):
        _require_string(record[field], f"Relay {field}")
    for field in ("relay_hop_u64", "relayed_tick", "relayed_sequence_u64"):
        _require_u64(record[field], f"Relay {field}")
    path = _validate_actor_path(record["actor_path"], label="Relay actor path")
    _require(path[-1] == record["relay_actor_id"], "Relay path must end at relay actor")
    hops = record["hop_chain"]
    _require(
        isinstance(hops, list) and len(hops) == record["relay_hop_u64"],
        "Relay hop chain length mismatch",
    )
    for index, hop in enumerate(hops, start=1):
        _require_exact(hop, RELAY_HOP_FIELDS, "Relay hop")
        _require(hop["hop_u64"] == index, "Relay hop order is invalid")
        for field in RELAY_HOP_FIELDS - {"hop_u64"}:
            _require_string(hop[field], f"Relay hop {field}")
    return record


def validate_direct_interaction_record(value: Any) -> Mapping[str, Any]:
    record = _require_exact(
        value, DIRECT_INTERACTION_FIELDS, "DirectInteractionEvidence"
    )
    _require(
        record["schema_version"] == DIRECT_INTERACTION_SCHEMA_VERSION,
        "DirectInteractionEvidence schema is invalid",
    )
    _require_string(record["interaction_evidence_id"], "interaction evidence ID")
    parties = record["party_actor_ids"]
    _require(
        isinstance(parties, list)
        and len(parties) == 2
        and parties == sorted(parties)
        and len(set(parties)) == 2
        and all(isinstance(item, str) and bool(item) for item in parties),
        "DirectInteractionEvidence requires two sorted distinct parties",
    )
    _require(
        record["basis_kind"] in {"actual_co_participation", "delivered_and_received_signal"},
        "DirectInteractionEvidence basis is invalid",
    )
    source_ids = record["source_event_ids"]
    _require(
        isinstance(source_ids, list)
        and bool(source_ids)
        and all(isinstance(item, str) and bool(item) for item in source_ids)
        and len(source_ids) == len(set(source_ids)),
        "DirectInteractionEvidence sources are invalid",
    )
    _require_u64(record["occurred_tick"], "DirectInteractionEvidence tick")
    _require_string(record["location_id"], "DirectInteractionEvidence location")
    _require_optional_string(record["space_id"], "DirectInteractionEvidence space")
    _require_string(record["root_evidence_event_id"], "DirectInteractionEvidence root")
    _require_hash(record["source_commitment_sha256"], "DirectInteractionEvidence commitment")
    return record


def validate_information_lifecycle_record(value: Any) -> Mapping[str, Any]:
    record = _require_exact(
        value, INFORMATION_LIFECYCLE_FIELDS, "InformationLifecycle"
    )
    _require(
        record["schema_version"] == INFORMATION_LIFECYCLE_SCHEMA_VERSION,
        "InformationLifecycle schema is invalid",
    )
    for field in (
        "lifecycle_record_id",
        "subject_kind",
        "subject_id",
        "root_source_id",
        "reason_code",
    ):
        _require_string(record[field], f"InformationLifecycle {field}")
    _require_optional_string(record["previous_head_event_id"], "lifecycle previous head")
    _require_optional_string(record["new_subject_id"], "lifecycle new subject")
    if record["expires_tick"] is not None:
        _require_u64(record["expires_tick"], "lifecycle expiry")
    _require_u64(record["revision_u64"], "lifecycle revision")
    _require(record["revision_u64"] > 0, "lifecycle revision must be positive")
    _require(record["transition"] in LIFECYCLE_TRANSITIONS, "lifecycle transition is invalid")
    _require(record["from_status"] in LIFECYCLE_STATUSES, "lifecycle source status is invalid")
    _require(record["to_status"] in LIFECYCLE_STATUSES, "lifecycle target status is invalid")
    _require(
        record["from_status"] == "active"
        and record["to_status"]
        == {
            "expire": "expired",
            "refute": "refuted",
            "revise": "revised",
            "replace": "replaced",
        }[record["transition"]],
        "lifecycle status transition is invalid",
    )
    _require_u64(record["effective_tick"], "lifecycle effective tick")
    evidence_ids = record["evidence_event_ids"]
    _require(
        isinstance(evidence_ids, list)
        and all(isinstance(item, str) and bool(item) for item in evidence_ids)
        and len(evidence_ids) == len(set(evidence_ids)),
        "lifecycle evidence IDs are invalid",
    )
    if record["transition"] in {"revise", "replace"}:
        _require(record["new_subject_id"] is not None, "revision/replacement requires a new subject")
    else:
        _require(record["new_subject_id"] is None, "non-revision lifecycle cannot name a new subject")
    return record


# @section:source_and_historical_context - 已结算事实根与发生时居民上下文重算
def source_space_id(
    source_event: Mapping[str, Any], prior_events: Iterable[Mapping[str, Any]]
) -> str | None:
    """Resolve only an explicit or historically bound physical space."""

    payload = source_event.get("payload")
    if not isinstance(payload, Mapping):
        return None
    if "space_id" in payload:
        value = payload.get("space_id")
        return value if isinstance(value, str) else None
    for key in ("resolved_context", "location"):
        context = payload.get(key)
        if isinstance(context, Mapping) and "space_id" in context:
            value = context.get("space_id")
            return value if isinstance(value, str) else None
    item = payload.get("object")
    if isinstance(item, Mapping):
        location = item.get("location")
        if isinstance(location, Mapping) and location.get("kind") == "in_space":
            value = location.get("id")
            return value if isinstance(value, str) else None
    subject_actor_id = None
    for field in (
        "actor_id",
        "subject_actor_id",
        "provider_actor_id",
        "target_actor_id",
        "issuer_actor_id",
    ):
        value = payload.get(field)
        if isinstance(value, str):
            subject_actor_id = value
            break
    contact = payload.get("contact")
    if isinstance(contact, Mapping) and isinstance(
        contact.get("attacker_actor_id"), str
    ):
        subject_actor_id = contact["attacker_actor_id"]
    if subject_actor_id is None and not str(source_event.get("actor_id", "")).startswith("system:"):
        subject_actor_id = str(source_event["actor_id"])
    if subject_actor_id is None:
        return None
    context = actor_context_before_sequence(
        prior_events, subject_actor_id, int(source_event["sequence"])
    )
    return None if context is None else context["space_id"]


def build_fact_source_record(
    source_event: Mapping[str, Any], *, space_id: str | None
) -> dict[str, Any]:
    """Content-address one eligible existing settled fact without inventing text."""

    _require(
        source_event.get("schema_version") == RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
        "FactSource requires the event-v12 lineage",
    )
    _require(
        source_event.get("kind") in ROOT_ELIGIBLE_SETTLED_KINDS
        and source_event.get("scope") == "world"
        and source_event.get("evidence_type") == WORLD_SETTLED_FACT,
        "FactSource requires an allowlisted WORLD/SETTLED FACT event",
    )
    location_id = _require_string(
        source_event.get("location_id"), "FactSource event location"
    )
    material = {
        "source_event_id": source_event["event_id"],
        "source_event_hash": source_event["event_hash"],
    }
    fact_source_id = stable_record_id("fact-source", material)
    record = {
        "schema_version": FACT_SOURCE_SCHEMA_VERSION,
        "fact_source_id": fact_source_id,
        "root_source_id": fact_source_id,
        "source_event_id": source_event["event_id"],
        "source_event_kind": source_event["kind"],
        "source_event_schema_version": source_event["schema_version"],
        "source_event_sequence_u64": source_event["sequence"],
        "source_tick": source_event["tick"],
        "location_id": location_id,
        "space_id": space_id,
        "source_payload_sha256": sha256_json(source_event["payload"]),
        "source_event_hash": source_event["event_hash"],
        "truth_basis": WORLD_SETTLED_FACT,
        "safe_summary": {
            "event_kind": source_event["kind"],
            "actor_id": source_event["actor_id"],
            "location_id": location_id,
            "space_id": space_id,
            "event_tick": source_event["tick"],
            "event_sequence_u64": source_event["sequence"],
        },
    }
    validate_fact_source_record(record)
    return record


def actor_context_before_sequence(
    events: Iterable[Mapping[str, Any]], actor_id: str, sequence: int
) -> dict[str, Any] | None:
    """Recompute location, space, age, and life stage before one source event."""

    _require_string(actor_id, "historical actor ID")
    _require_u64(sequence, "historical source sequence")
    location_id: str | None = None
    space_id: str | None = None
    age_ticks: int | None = None
    life_stage: str | None = None
    context_event_id: str | None = None
    for event in sorted(events, key=lambda item: int(item["sequence"])):
        if int(event["sequence"]) >= sequence:
            break
        kind = event["kind"]
        payload = event["payload"]
        changed = False
        if kind == "world_initialized":
            actor = next(
                (
                    item
                    for item in payload.get("actors", [])
                    if item.get("actor_id") == actor_id
                ),
                None,
            )
            if isinstance(actor, Mapping):
                location_id = actor.get("location_id")
                space_id = actor.get("space_id")
                age_ticks = actor.get("initial_age_ticks")
                life_stage = actor.get("stage")
                changed = True
        elif kind == "physical_actor_seeded":
            actor = payload.get("actor")
            if isinstance(actor, Mapping) and actor.get("actor_id") == actor_id:
                location_id = actor.get("location_id")
                space_id = actor.get("space_id")
                age_ticks = actor.get("initial_age_ticks", age_ticks)
                life_stage = actor.get("stage", life_stage)
                changed = True
        elif kind == "actor_moved" and event.get("actor_id") == actor_id:
            location_id = payload.get("to_location_id")
            space_id = None
            changed = True
        elif kind == "actor_space_changed" and event.get("actor_id") == actor_id:
            location_id = event.get("location_id") or location_id
            space_id = payload.get("to_space_id")
            changed = True
        elif kind == "resident_body_state_changed" and payload.get("actor_id") == actor_id:
            after = payload.get("after_channels")
            if isinstance(after, Mapping):
                age_ticks = after.get("age_ticks")
                changed = True
        elif kind == "actor_grew" and payload.get("actor_id") == actor_id:
            life_stage = payload.get("to_stage")
            changed = True
        elif kind == "actor_born":
            actor = payload.get("actor")
            if isinstance(actor, Mapping) and actor.get("actor_id") == actor_id:
                location_id = actor.get("location_id")
                space_id = actor.get("space_id")
                age_ticks = actor.get("initial_age_ticks", 0)
                life_stage = actor.get("stage")
                changed = True
        if changed:
            context_event_id = event["event_id"]
    if not (
        isinstance(location_id, str)
        and isinstance(age_ticks, int)
        and not isinstance(age_ticks, bool)
        and age_ticks >= 0
        and isinstance(life_stage, str)
        and isinstance(context_event_id, str)
    ):
        return None
    return {
        "actor_id": actor_id,
        "age_ticks_u64": age_ticks,
        "life_stage": life_stage,
        "location_id": location_id,
        "space_id": space_id,
        "context_event_id": context_event_id,
    }


def public_content_from_signal(signal_event: Mapping[str, Any]) -> dict[str, Any]:
    """Return exactly what the settled physical signal proves was expressed."""

    _require(signal_event.get("kind") == "signal_emitted", "Message carrier must be signal_emitted")
    payload = signal_event.get("payload")
    _require(isinstance(payload, Mapping), "Message signal payload is invalid")
    content = {
        "operation_domain": payload.get("operation_domain"),
        "physical_form": payload.get("physical_form"),
        "trace_tokens": deepcopy(payload.get("trace_tokens")),
    }
    _require(
        sha256_json(content) == payload.get("semantic_payload_sha256"),
        "Message content differs from the physical signal commitment",
    )
    return content


# @section:event_payload_contracts - P1 事件载荷的 journal 层 exact 校验
P1_EVENT_PAYLOAD_FIELDS: dict[str, frozenset[str]] = {
    EVENT_FACT_OBSERVED: frozenset({"fact_source", "observation"}),
    EVENT_MESSAGE_PUBLISHED: frozenset({"fact_source", "message"}),
    EVENT_MESSAGE_DELIVERED: frozenset({"delivery"}),
    EVENT_RECEIPT_RECORDED: frozenset({"receipt"}),
    EVENT_MESSAGE_RELAYED: frozenset({"fact_source", "message", "relay"}),
    EVENT_DIRECT_INTERACTION_RECORDED: frozenset({"evidence"}),
    EVENT_PUBLIC_LIFECYCLE_RECORDED: frozenset({"lifecycle"}),
    EVENT_PRIVATE_LIFECYCLE_RECORDED: frozenset({"lifecycle"}),
    EVENT_SUBJECT_REVISED: frozenset({"lifecycle"}),
}


def validate_information_event_payload(
    event: Mapping[str, Any], parents: Sequence[Mapping[str, Any]]
) -> None:
    """Validate exact record shapes and directly named parent references."""

    kind = event["kind"]
    _require(kind in P1_EVENT_KINDS, "unknown resident information event")
    payload = _require_exact(
        event["payload"], P1_EVENT_PAYLOAD_FIELDS[kind], f"{kind} payload"
    )
    parent_by_id = {parent["event_id"]: parent for parent in parents}
    if kind == EVENT_FACT_OBSERVED:
        fact = validate_fact_source_record(payload["fact_source"])
        observation = validate_personal_observation_record(payload["observation"])
        _require(
            observation["observer_actor_id"] == event["actor_id"] == event["owner_actor_id"],
            "P1 observation owner mismatch",
        )
        _require(
            fact["source_event_id"] in parent_by_id
            and observation["context_event_id"] in parent_by_id
            and set(observation["perception_evidence_event_ids"]).issubset(parent_by_id),
            "P1 observation evidence must be direct parents",
        )
    elif kind == EVENT_MESSAGE_PUBLISHED:
        fact = validate_fact_source_record(payload["fact_source"])
        message = validate_message_record(payload["message"])
        _require(message["relay_hop_u64"] == 0, "published Message must be an initial message")
        for event_id in (
            fact["source_event_id"],
            message["direct_source_event_id"],
            message["signal_emitted_event_id"],
            message["settled_action_event_id"],
        ):
            _require(event_id in parent_by_id, "published Message reference must be a direct parent")
    elif kind == EVENT_MESSAGE_DELIVERED:
        delivery = validate_delivery_record(payload["delivery"])
        _require(
            delivery["send_event_id"] in parent_by_id
            and delivery["signal_arrived_event_id"] in parent_by_id,
            "Delivery message and arrival must be direct parents",
        )
    elif kind == EVENT_RECEIPT_RECORDED:
        receipt = validate_receipt_record(payload["receipt"])
        _require(
            receipt["recipient_actor_id"] == event["actor_id"] == event["owner_actor_id"]
            and receipt["direct_source_event_id"] in parent_by_id,
            "Receipt owner or delivery parent mismatch",
        )
    elif kind == EVENT_MESSAGE_RELAYED:
        fact = validate_fact_source_record(payload["fact_source"])
        message = validate_message_record(payload["message"])
        relay = validate_relay_record(payload["relay"])
        _require(message["relay_hop_u64"] > 0, "relay event requires a relayed Message")
        _require(
            relay["relay_actor_id"] == event["actor_id"] == message["sender_actor_id"]
            and relay["relay_message_id"] == message["message_id"],
            "relay producer or Message mismatch",
        )
        for event_id in (
            fact["source_event_id"],
            relay["prior_receipt_event_id"],
            relay["new_send_event_id"],
            relay["settled_action_event_id"],
        ):
            _require(event_id in parent_by_id, "Relay reference must be a direct parent")
    elif kind == EVENT_DIRECT_INTERACTION_RECORDED:
        evidence = validate_direct_interaction_record(payload["evidence"])
        _require(
            set(evidence["source_event_ids"]) == set(parent_by_id),
            "DirectInteractionEvidence must directly cite every source",
        )
    else:
        lifecycle = validate_information_lifecycle_record(payload["lifecycle"])
        _require(
            set(lifecycle["evidence_event_ids"]).issubset(parent_by_id),
            "lifecycle evidence must be direct parents",
        )


# @section:state_shell_and_read_views - append-only P1 状态与分别构造的三种视图
def initial_information_state(contract: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": RESIDENT_INFORMATION_STATE_SCHEMA_VERSION,
        "implementation_status": RESIDENT_INFORMATION_IMPLEMENTATION_STATUS,
        "contract_hash": sha256_json(contract),
        "fact_sources": {},
        "observations": {},
        "messages": {},
        "deliveries": {},
        "receipts": {},
        "relays": {},
        "direct_interactions": {},
        "subject_status": {},
        "lifecycle_heads": {},
        "lifecycle_history": [],
    }


READ_SOURCE_FIELDS = frozenset(
    {
        "schema_version",
        "config_schema_version",
        "state_schema_version",
        "event_schema_version",
        "config_sha256",
        "journal_head_sequence_u64",
        "journal_head_event_id",
        "journal_head_hash",
        "journal_sha256",
        "state_sha256",
    }
)
READ_REQUEST_FIELDS = frozenset(
    {"schema_version", "view", "actor_scope", "authorization", "source"}
)


def build_information_read_source(
    *,
    config: Mapping[str, Any],
    state: Mapping[str, Any],
    event_schema_version: str,
    journal_head_sequence_u64: int,
    journal_head_event_id: str,
    journal_head_hash: str,
    journal_sha256: str,
) -> dict[str, Any]:
    source = {
        "schema_version": RESIDENT_INFORMATION_READ_SOURCE_SCHEMA_VERSION,
        "config_schema_version": config["schema_version"],
        "state_schema_version": state["schema_version"],
        "event_schema_version": event_schema_version,
        "config_sha256": sha256_json(config),
        "journal_head_sequence_u64": journal_head_sequence_u64,
        "journal_head_event_id": journal_head_event_id,
        "journal_head_hash": journal_head_hash,
        "journal_sha256": journal_sha256,
        "state_sha256": sha256_json(state),
    }
    validate_information_read_source(source)
    return source


def validate_information_read_source(value: Any) -> Mapping[str, Any]:
    source = _require_exact(value, READ_SOURCE_FIELDS, "information read source")
    _require(
        source["schema_version"] == RESIDENT_INFORMATION_READ_SOURCE_SCHEMA_VERSION
        and source["config_schema_version"] == RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION
        and source["state_schema_version"] == RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION
        and source["event_schema_version"] == RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
        "information read source version mismatch",
    )
    _require_u64(source["journal_head_sequence_u64"], "information read head sequence")
    _require_string(source["journal_head_event_id"], "information read head event")
    for field in (
        "config_sha256",
        "journal_head_hash",
        "journal_sha256",
        "state_sha256",
    ):
        _require_hash(source[field], f"information read {field}")
    return source


def build_information_read_request(
    *, view: str, actor_scope: str, source: Mapping[str, Any]
) -> dict[str, Any]:
    authorization = (
        "public"
        if view == "public"
        else "audit"
        if view == "audit"
        else f"self:{actor_scope}"
    )
    request = {
        "schema_version": RESIDENT_INFORMATION_READ_REQUEST_SCHEMA_VERSION,
        "view": view,
        "actor_scope": actor_scope,
        "authorization": authorization,
        "source": deepcopy(dict(source)),
    }
    validate_information_read_request(request)
    return request


def validate_information_read_request(value: Any) -> Mapping[str, Any]:
    request = _require_exact(value, READ_REQUEST_FIELDS, "information read request")
    _require(
        request["schema_version"] == RESIDENT_INFORMATION_READ_REQUEST_SCHEMA_VERSION,
        "information read request schema is invalid",
    )
    view = request["view"]
    _require(view in {"public", "self", "audit"}, "information read view is invalid")
    _require_string(request["actor_scope"], "information read actor scope")
    expected_scope = "public" if view == "public" else "all" if view == "audit" else request["actor_scope"]
    _require(request["actor_scope"] == expected_scope, "information read actor scope is invalid")
    expected_authorization = "public" if view == "public" else "audit" if view == "audit" else f"self:{request['actor_scope']}"
    _require(
        request["authorization"] == expected_authorization,
        "information read authorization mismatch",
    )
    validate_information_read_source(request["source"])
    return request


def _public_message(record: Mapping[str, Any]) -> dict[str, Any]:
    hidden = {"direct_source_event_id"}
    return {key: deepcopy(value) for key, value in record.items() if key not in hidden}


def _public_relay(record: Mapping[str, Any]) -> dict[str, Any]:
    hidden = {"prior_receipt_id", "prior_receipt_event_id", "hop_chain"}
    return {key: deepcopy(value) for key, value in record.items() if key not in hidden}


def _public_lifecycle(record: Mapping[str, Any]) -> dict[str, Any]:
    hidden = {"previous_head_event_id", "evidence_event_ids"}
    return {key: deepcopy(value) for key, value in record.items() if key not in hidden}


def _audit_record(
    wrapper: Mapping[str, Any], event_by_id: Mapping[str, Mapping[str, Any]]
) -> dict[str, Any]:
    """Attach the exact producing event without mutating the stored record."""

    event_id = wrapper["event_id"]
    _require(event_id in event_by_id, "information audit record event is unavailable")
    return {
        **deepcopy(wrapper["record"]),
        "record_event": deepcopy(event_by_id[event_id]),
    }


def build_information_read_projection(
    *,
    state: Mapping[str, Any],
    events: Iterable[Mapping[str, Any]],
    request: Mapping[str, Any],
    current_source: Mapping[str, Any],
) -> dict[str, Any]:
    """Build public, self, or audit independently from the authoritative P1 state."""

    validate_information_read_request(request)
    validate_information_read_source(current_source)
    _require(
        dict(request["source"]) == dict(current_source),
        "information read request source is stale or forged",
    )
    info = state.get("resident_information")
    _require(isinstance(info, Mapping), "information read requires state-v14")
    event_by_id = {event["event_id"]: event for event in events}
    view = request["view"]
    actor_scope = request["actor_scope"]
    if view == "self":
        _require(actor_scope in state.get("actors", {}), "information self view actor is unknown")

    fact_sources = [
        deepcopy(wrapper["record"])
        for _, wrapper in sorted(info["fact_sources"].items())
    ]
    observations: list[dict[str, Any]] = []
    receipts: list[dict[str, Any]] = []
    direct_interactions: list[dict[str, Any]] = []
    deliveries: list[dict[str, Any]] = []
    messages: list[dict[str, Any]] = []
    relays: list[dict[str, Any]] = []
    lifecycle: list[dict[str, Any]] = []

    for _, wrapper in sorted(info["messages"].items()):
        record = wrapper["record"]
        if view == "audit":
            messages.append(_audit_record(wrapper, event_by_id))
        elif view == "self" and record["sender_actor_id"] == actor_scope:
            messages.append(deepcopy(record))
        else:
            messages.append(_public_message(record))
    for _, wrapper in sorted(info["relays"].items()):
        record = wrapper["record"]
        if view == "audit":
            relays.append(_audit_record(wrapper, event_by_id))
        elif view == "self" and record["relay_actor_id"] == actor_scope:
            relays.append(deepcopy(record))
        else:
            relays.append(_public_relay(record))
    if view in {"self", "audit"}:
        observations = [
            (
                _audit_record(wrapper, event_by_id)
                if view == "audit"
                else deepcopy(wrapper["record"])
            )
            for _, wrapper in sorted(info["observations"].items())
            if view == "audit" or wrapper["record"]["observer_actor_id"] == actor_scope
        ]
        receipts = [
            (
                _audit_record(wrapper, event_by_id)
                if view == "audit"
                else deepcopy(wrapper["record"])
            )
            for _, wrapper in sorted(info["receipts"].items())
            if view == "audit" or wrapper["record"]["recipient_actor_id"] == actor_scope
        ]
        direct_interactions = [
            (
                _audit_record(wrapper, event_by_id)
                if view == "audit"
                else deepcopy(wrapper["record"])
            )
            for _, wrapper in sorted(info["direct_interactions"].items())
            if view == "audit" or actor_scope in wrapper["record"]["party_actor_ids"]
        ]
    deliveries = [
        (
            _audit_record(wrapper, event_by_id)
            if view == "audit"
            else deepcopy(wrapper["record"])
        )
        for _, wrapper in sorted(info["deliveries"].items())
    ]
    visible_subject_keys = {
        *(f"message:{record['message_id']}" for record in messages),
        *(f"observation:{record['observation_id']}" for record in observations),
        *(f"receipt:{record['receipt_id']}" for record in receipts),
    }
    for wrapper in info["lifecycle_history"]:
        record = wrapper["record"]
        key = f"{record['subject_kind']}:{record['subject_id']}"
        if key not in visible_subject_keys:
            continue
        lifecycle.append(
            _audit_record(wrapper, event_by_id)
            if view == "audit"
            else _public_lifecycle(record)
        )
    if view == "audit":
        fact_sources = [
            {
                **_audit_record(wrapper, event_by_id),
                "source_event": deepcopy(
                    event_by_id[wrapper["record"]["source_event_id"]]
                ),
            }
            for _, wrapper in sorted(info["fact_sources"].items())
        ]
    roots = {
        record["root_source_id"]
        for collection in (
            fact_sources,
            observations,
            messages,
            receipts,
            relays,
        )
        for record in collection
        if isinstance(record, Mapping) and isinstance(record.get("root_source_id"), str)
    }
    projection = {
        "schema_version": RESIDENT_INFORMATION_READ_SCHEMA_VERSION,
        "view": view,
        "actor_scope": actor_scope,
        "source": deepcopy(dict(current_source)),
        "records": {
            "fact_sources": fact_sources,
            "observations": observations,
            "messages": messages,
            "deliveries": deliveries,
            "receipts": receipts,
            "relays": relays,
            "direct_interactions": direct_interactions,
            "lifecycle_history": lifecycle,
            "current_status": {
                key: value
                for key, value in sorted(info["subject_status"].items())
                if key in visible_subject_keys
            },
        },
        "distinct_root_count_u64": len(roots),
        "authority_effect": "none",
    }
    return deepcopy(projection)


__all__ = [
    "DELIVERY_SCHEMA_VERSION",
    "DIRECT_INTERACTION_SCHEMA_VERSION",
    "EVENT_DIRECT_INTERACTION_RECORDED",
    "EVENT_FACT_OBSERVED",
    "EVENT_MESSAGE_DELIVERED",
    "EVENT_MESSAGE_PUBLISHED",
    "EVENT_MESSAGE_RELAYED",
    "EVENT_PRIVATE_LIFECYCLE_RECORDED",
    "EVENT_PUBLIC_LIFECYCLE_RECORDED",
    "EVENT_RECEIPT_RECORDED",
    "EVENT_SUBJECT_REVISED",
    "FACT_SOURCE_SCHEMA_VERSION",
    "INFORMATION_LIFECYCLE_SCHEMA_VERSION",
    "MESSAGE_SCHEMA_VERSION",
    "OBSERVATION_CLAIM_BELIEF",
    "P1_AUDIT_EVENT_KINDS",
    "P1_EVENT_KINDS",
    "P1_PRIVATE_EVENT_KINDS",
    "P1_WORLD_EVENT_KINDS",
    "PERSONAL_OBSERVATION_SCHEMA_VERSION",
    "RECEIPT_SCHEMA_VERSION",
    "RELAY_SCHEMA_VERSION",
    "RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION",
    "RESIDENT_INFORMATION_CONTRACT_SCHEMA_VERSION",
    "RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION",
    "RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION",
    "RESIDENT_INFORMATION_IMPLEMENTATION_STATUS",
    "RESIDENT_INFORMATION_READ_REQUEST_SCHEMA_VERSION",
    "RESIDENT_INFORMATION_READ_SCHEMA_VERSION",
    "RESIDENT_INFORMATION_STATE_SCHEMA_VERSION",
    "ROOT_ELIGIBLE_SETTLED_KINDS",
    "actor_context_before_sequence",
    "build_fact_source_record",
    "build_information_read_projection",
    "build_information_read_request",
    "build_information_read_source",
    "build_resident_information_contract",
    "information_contract_commitment",
    "initial_information_state",
    "public_content_from_signal",
    "source_space_id",
    "stable_record_id",
    "validate_delivery_record",
    "validate_direct_interaction_record",
    "validate_fact_source_record",
    "validate_information_event_payload",
    "validate_information_lifecycle_record",
    "validate_information_read_request",
    "validate_information_read_source",
    "validate_message_record",
    "validate_personal_observation_record",
    "validate_receipt_record",
    "validate_relay_record",
    "validate_resident_information_contract",
]
