"""Fail-closed error types used across the ecosystem."""


class EcosystemError(RuntimeError):
    """Base class for ecosystem failures."""


class ContractViolation(EcosystemError):
    """Raised before an invalid event or state transition can be committed."""


class ReplayViolation(EcosystemError):
    """Raised when persisted evidence cannot be replayed exactly."""


class PrivacyViolation(EcosystemError):
    """Raised when one subject attempts to consume another subject's private data."""


class NarrativeEvidenceError(EcosystemError):
    """Raised when a story claim lacks legal evidence."""

