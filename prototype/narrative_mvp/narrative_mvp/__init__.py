"""Echo Reforged deterministic, non-AI runtime story reference engine."""

from .engine import generate, load_default_pattern_pack
from .contracts import (
    AudienceBelief,
    BackfillProposal,
    CausalLink,
    EventAudienceBelief,
    EventRecord,
    Fact,
    FallbackPattern,
    PatternPack,
    StoryArtifact,
    StoryClaim,
    StoryPattern,
)
from .errors import (
    EventJournalError,
    NarrativeMVPError,
    PatternPackValidationError,
    SchemaValidationError,
    SearchBudgetError,
    ValidationError,
)
from .fact_graph import build_fact_graph
from .io import canonical_json_bytes, canonical_json_text, load_json, sha256
from .validation import (
    collect_claim_provenance_errors,
    collect_pattern_pack_errors,
    collect_validation_errors,
    load_schema,
    validate_generation_result,
    validate_instance,
    validate_pattern_pack,
)

__all__ = [
    "EventJournalError",
    "EventAudienceBelief",
    "EventRecord",
    "Fact",
    "FallbackPattern",
    "CausalLink",
    "AudienceBelief",
    "StoryPattern",
    "BackfillProposal",
    "StoryArtifact",
    "StoryClaim",
    "PatternPack",
    "NarrativeMVPError",
    "PatternPackValidationError",
    "SchemaValidationError",
    "SearchBudgetError",
    "ValidationError",
    "build_fact_graph",
    "canonical_json_bytes",
    "canonical_json_text",
    "collect_claim_provenance_errors",
    "collect_pattern_pack_errors",
    "collect_validation_errors",
    "generate",
    "load_default_pattern_pack",
    "load_json",
    "load_schema",
    "sha256",
    "validate_generation_result",
    "validate_instance",
    "validate_pattern_pack",
]

__version__ = "1.0.0"
