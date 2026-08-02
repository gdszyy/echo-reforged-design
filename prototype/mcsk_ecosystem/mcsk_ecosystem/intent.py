"""Narrow deterministic intent-driver contract for config-v3 World Step runs."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import re
from typing import Any, Mapping, Protocol

from .errors import ContractViolation


INTENT_DRIVER_SCHEMA_VERSION = "mcsk-scripted-intent-driver-v1"
_CANDIDATE_FIELDS = {
    "signature",
    "primitives",
    "operation_intent",
    "local_change",
    "expected_observable",
    "target_actor_id",
}
_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class IntentDirective:
    """One exact semantic candidate and its matching physical specification."""

    candidate: Mapping[str, Any]
    spec: Mapping[str, Any]


class IntentDriver(Protocol):
    """Read-only deterministic policy injected at the World Step boundary."""

    driver_id: str
    script_sha256: str

    def intent_for(
        self,
        *,
        actor_id: str,
        public_world_projection: Mapping[str, Any],
    ) -> IntentDirective | None:
        """Return one forced candidate/spec pair, or no injected candidate."""


def validate_intent_driver_identity(
    driver: IntentDriver,
    *,
    expected_driver_id: str,
    expected_script_sha256: str,
) -> None:
    """Fail closed before a World Step writes when an injected driver is wrong."""

    if getattr(driver, "driver_id", None) != expected_driver_id:
        raise ContractViolation("scripted intent driver ID does not match config metadata")
    supplied_hash = getattr(driver, "script_sha256", None)
    if (
        not isinstance(supplied_hash, str)
        or _SHA256_PATTERN.fullmatch(supplied_hash) is None
        or supplied_hash != expected_script_sha256
    ):
        raise ContractViolation("scripted intent script hash does not match config metadata")
    if not callable(getattr(driver, "intent_for", None)):
        raise ContractViolation("scripted intent driver lacks intent_for")


def copy_validated_directive(value: Any) -> IntentDirective | None:
    """Validate and detach an injected result before it joins normal candidates."""

    if value is None:
        return None
    if not isinstance(value, IntentDirective):
        raise ContractViolation("scripted intent driver must return IntentDirective or None")
    if not isinstance(value.candidate, Mapping) or set(value.candidate) != _CANDIDATE_FIELDS:
        raise ContractViolation("scripted intent candidate fields are not exact")
    candidate = deepcopy(dict(value.candidate))
    for field in (
        "signature",
        "operation_intent",
        "local_change",
        "expected_observable",
        "target_actor_id",
    ):
        if not isinstance(candidate[field], str) or not candidate[field]:
            raise ContractViolation(f"scripted intent candidate {field} is invalid")
    if (
        not isinstance(candidate["primitives"], list)
        or not candidate["primitives"]
        or not all(
            isinstance(primitive, str) and primitive
            for primitive in candidate["primitives"]
        )
    ):
        raise ContractViolation("scripted intent candidate primitives are invalid")
    if (
        not isinstance(value.spec, Mapping)
        or not isinstance(value.spec.get("operation"), str)
        or not value.spec["operation"]
    ):
        raise ContractViolation("scripted intent physical specification is invalid")
    return IntentDirective(candidate=candidate, spec=deepcopy(dict(value.spec)))
