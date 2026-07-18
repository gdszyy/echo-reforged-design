"""Stable exceptions for the narrative reference implementation."""

from __future__ import annotations

from typing import Any, Iterable, Mapping


class NarrativeMVPError(Exception):
    """Base class for all public narrative MVP exceptions."""


class ValidationError(NarrativeMVPError):
    """Base class for contract validation failures.

    ``issues`` is deliberately JSON-serializable so command-line tools can emit
    the same diagnostics without parsing exception text.
    """

    def __init__(self, message: str, issues: Iterable[Mapping[str, Any]] = ()) -> None:
        self.issues = tuple(dict(issue) for issue in issues)
        super().__init__(message)


class SchemaValidationError(ValidationError):
    """A JSON value does not conform to the supported schema subset."""


class PatternPackValidationError(ValidationError):
    """A PatternPack is structurally or semantically invalid."""


class EventJournalError(ValidationError):
    """An EventJournal violates its append-only input contract."""


class SearchBudgetError(NarrativeMVPError):
    """Raised only by strict callers when a bounded search cannot start."""
