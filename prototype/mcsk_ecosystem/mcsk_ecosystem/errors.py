"""Fail-closed error types used across the ecosystem."""


class EcosystemError(RuntimeError):
    """Base class for ecosystem failures."""


class ContractViolation(EcosystemError):
    """Raised before an invalid event or state transition can be committed."""


class LiveSessionConflict(EcosystemError):
    """Raised when a live-session request conflicts with its authoritative head."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class LiveSessionCapacityError(EcosystemError):
    """Raised when the bounded in-process live-session registry is full."""

    code = "session_capacity"


class LiveSessionRateLimitError(EcosystemError):
    """Raised when a live session is asked to advance faster than its policy."""

    code = "live_step_rate_limited"


class LiveSessionInternalError(EcosystemError):
    """Raised when a live-session operation fails inside its trusted boundary."""

    code = "live_session_internal_error"


class ReplayViolation(EcosystemError):
    """Raised when persisted evidence cannot be replayed exactly."""


class PrivacyViolation(EcosystemError):
    """Raised when one subject attempts to consume another subject's private data."""


class NarrativeEvidenceError(EcosystemError):
    """Raised when a story claim lacks legal evidence."""
