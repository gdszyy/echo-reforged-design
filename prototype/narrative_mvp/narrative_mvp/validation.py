"""Small, deterministic validator for the JSON Schema subset used by the MVP."""

from __future__ import annotations

import json
import re
import string
from pathlib import Path
from typing import Any, Iterable, Mapping, MutableSequence, Sequence
from urllib.parse import urldefrag

from .errors import PatternPackValidationError, SchemaValidationError
from .io import canonical_json_bytes, load_json


SCHEMA_DIRECTORY = Path(__file__).resolve().parent.parent / "schemas"
REQUIRED_PATTERN_IDS = {
    "heroic_defense",
    "mining_tragedy",
    "unfinished_migration",
    "self_trace_next_cycle",
}
REQUIRED_FALLBACK_IDS = {"factual_chronicle"}
REQUIRED_MEDIA = {"ballad", "stele", "gossip"}


def load_schema(name: str | Path) -> dict[str, Any]:
    """Load a bundled schema by filename/stem, or a schema at an explicit path."""

    path = Path(name)
    if not path.is_absolute() and path.parent == Path("."):
        filename = path.name
        if not filename.endswith(".json"):
            if not filename.endswith(".schema"):
                filename += ".schema"
            filename += ".json"
        path = SCHEMA_DIRECTORY / filename
    value = load_json(path)
    if not isinstance(value, dict):
        raise TypeError(f"schema must be a JSON object: {path}")
    return value


def _issue(path: str, schema_path: str, code: str, message: str) -> dict[str, str]:
    return {"path": path, "schema_path": schema_path, "code": code, "message": message}


def _json_type_matches(value: Any, expected: str) -> bool:
    if expected == "null":
        return value is None
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "string":
        return isinstance(value, str)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    return False


def _escape_path_key(key: str) -> str:
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
        return "." + key
    return "[" + json.dumps(key, ensure_ascii=False) + "]"


def _resolve_pointer(document: Any, fragment: str) -> Any:
    if not fragment:
        return document
    if not fragment.startswith("/"):
        raise ValueError(f"unsupported JSON Pointer fragment: #{fragment}")
    current = document
    for raw_part in fragment[1:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        if isinstance(current, list):
            current = current[int(part)]
        else:
            current = current[part]
    return current


def _resolve_ref(
    ref: str,
    root_document: Mapping[str, Any],
    base_directory: Path,
    cache: dict[Path, Mapping[str, Any]],
) -> tuple[Any, Mapping[str, Any], Path, str]:
    document_ref, fragment = urldefrag(ref)
    if not document_ref:
        document = root_document
        document_base = base_directory
        label = "#"
    else:
        if "://" in document_ref:
            filename = document_ref.rsplit("/", 1)[-1]
            candidate = SCHEMA_DIRECTORY / filename
        else:
            candidate = (base_directory / document_ref).resolve()
        if candidate not in cache:
            loaded = load_json(candidate)
            if not isinstance(loaded, dict):
                raise ValueError(f"referenced schema is not an object: {candidate}")
            cache[candidate] = loaded
        document = cache[candidate]
        document_base = candidate.parent
        label = document_ref
    return _resolve_pointer(document, fragment), document, document_base, label + ("#" + fragment if fragment else "")


def collect_validation_errors(
    instance: Any,
    schema: str | Path | Mapping[str, Any],
) -> list[dict[str, str]]:
    """Return structured errors for the supported Draft 2020-12 subset.

    The supported keywords are exactly those used by bundled schemas: ``$ref``,
    ``type``, ``const``, ``enum``, ``oneOf``, ``anyOf``, ``allOf``, ``required``,
    ``properties``, ``additionalProperties``, string/array/numeric bounds,
    ``pattern``, and ``uniqueItems``.  Unknown annotation keywords are ignored;
    unknown assertion keywords beginning with neither ``$`` nor a recognized
    annotation are rejected by pack semantics rather than silently interpreted.
    """

    if isinstance(schema, (str, Path)):
        schema_path = Path(schema)
        if not schema_path.is_absolute() and schema_path.parent == Path("."):
            loaded = load_schema(schema_path)
            filename = schema_path.name
            if not filename.endswith(".json"):
                if not filename.endswith(".schema"):
                    filename += ".schema"
                filename += ".json"
            resolved_path = SCHEMA_DIRECTORY / filename
        else:
            loaded = load_schema(schema_path)
            resolved_path = schema_path.resolve()
        root: Mapping[str, Any] = loaded
        base_directory = resolved_path.parent
        cache: dict[Path, Mapping[str, Any]] = {resolved_path.resolve(): root}
    else:
        root = schema
        base_directory = SCHEMA_DIRECTORY
        cache = {}

    errors: list[dict[str, str]] = []

    def visit(
        value: Any,
        current_schema: Any,
        path: str,
        schema_path: str,
        current_root: Mapping[str, Any],
        current_base: Path,
        target: MutableSequence[dict[str, str]],
    ) -> None:
        if current_schema is True:
            return
        if current_schema is False:
            target.append(_issue(path, schema_path, "false_schema", "value is forbidden by schema"))
            return
        if not isinstance(current_schema, Mapping):
            target.append(_issue(path, schema_path, "invalid_schema", "schema node is not an object or boolean"))
            return

        if "$ref" in current_schema:
            try:
                referred, referred_root, referred_base, label = _resolve_ref(
                    str(current_schema["$ref"]), current_root, current_base, cache
                )
            except (OSError, KeyError, ValueError, IndexError) as exc:
                target.append(_issue(path, schema_path + ".$ref", "invalid_ref", str(exc)))
                return
            visit(value, referred, path, label, referred_root, referred_base, target)
            sibling_schema = {key: item for key, item in current_schema.items() if key != "$ref"}
            if sibling_schema:
                visit(value, sibling_schema, path, schema_path, current_root, current_base, target)
            return

        for keyword in ("allOf",):
            if keyword in current_schema:
                for index, branch in enumerate(current_schema[keyword]):
                    visit(value, branch, path, f"{schema_path}.{keyword}[{index}]", current_root, current_base, target)

        for keyword in ("oneOf", "anyOf"):
            if keyword not in current_schema:
                continue
            successes = 0
            for index, branch in enumerate(current_schema[keyword]):
                branch_errors: list[dict[str, str]] = []
                visit(
                    value,
                    branch,
                    path,
                    f"{schema_path}.{keyword}[{index}]",
                    current_root,
                    current_base,
                    branch_errors,
                )
                if not branch_errors:
                    successes += 1
            valid = successes == 1 if keyword == "oneOf" else successes >= 1
            if not valid:
                target.append(
                    _issue(
                        path,
                        f"{schema_path}.{keyword}",
                        keyword,
                        f"matched {successes} branches; expected {'exactly one' if keyword == 'oneOf' else 'at least one'}",
                    )
                )
                return

        if "const" in current_schema and value != current_schema["const"]:
            target.append(_issue(path, schema_path + ".const", "const", "value differs from required constant"))
        if "enum" in current_schema and value not in current_schema["enum"]:
            target.append(_issue(path, schema_path + ".enum", "enum", "value is not in the allowed set"))

        expected_types = current_schema.get("type")
        if expected_types is not None:
            if isinstance(expected_types, str):
                expected = [expected_types]
            else:
                expected = list(expected_types)
            if not any(_json_type_matches(value, item) for item in expected):
                target.append(
                    _issue(path, schema_path + ".type", "type", "expected " + " or ".join(expected))
                )
                return

        if isinstance(value, dict):
            required = current_schema.get("required", [])
            for key in required:
                if key not in value:
                    target.append(
                        _issue(path, schema_path + ".required", "required", f"missing required property: {key}")
                    )
            properties = current_schema.get("properties", {})
            for key, item in value.items():
                child_path = path + _escape_path_key(str(key))
                if key in properties:
                    visit(
                        item,
                        properties[key],
                        child_path,
                        schema_path + ".properties" + _escape_path_key(str(key)),
                        current_root,
                        current_base,
                        target,
                    )
                elif current_schema.get("additionalProperties", True) is False:
                    target.append(
                        _issue(child_path, schema_path + ".additionalProperties", "additional_properties", "property is not allowed")
                    )
                elif isinstance(current_schema.get("additionalProperties"), Mapping):
                    visit(
                        item,
                        current_schema["additionalProperties"],
                        child_path,
                        schema_path + ".additionalProperties",
                        current_root,
                        current_base,
                        target,
                    )

        if isinstance(value, list):
            if "minItems" in current_schema and len(value) < current_schema["minItems"]:
                target.append(_issue(path, schema_path + ".minItems", "min_items", "array is too short"))
            if "maxItems" in current_schema and len(value) > current_schema["maxItems"]:
                target.append(_issue(path, schema_path + ".maxItems", "max_items", "array is too long"))
            if current_schema.get("uniqueItems"):
                seen: set[bytes] = set()
                for item in value:
                    encoded = canonical_json_bytes(item)
                    if encoded in seen:
                        target.append(_issue(path, schema_path + ".uniqueItems", "unique_items", "array items are not unique"))
                        break
                    seen.add(encoded)
            if "items" in current_schema:
                for index, item in enumerate(value):
                    visit(
                        item,
                        current_schema["items"],
                        f"{path}[{index}]",
                        schema_path + ".items",
                        current_root,
                        current_base,
                        target,
                    )

        if isinstance(value, str):
            if "minLength" in current_schema and len(value) < current_schema["minLength"]:
                target.append(_issue(path, schema_path + ".minLength", "min_length", "string is too short"))
            if "maxLength" in current_schema and len(value) > current_schema["maxLength"]:
                target.append(_issue(path, schema_path + ".maxLength", "max_length", "string is too long"))
            if "pattern" in current_schema:
                try:
                    matched = re.search(current_schema["pattern"], value)
                except re.error as exc:
                    target.append(_issue(path, schema_path + ".pattern", "invalid_pattern", str(exc)))
                else:
                    if matched is None:
                        target.append(_issue(path, schema_path + ".pattern", "pattern", "string does not match pattern"))

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if "minimum" in current_schema and value < current_schema["minimum"]:
                target.append(_issue(path, schema_path + ".minimum", "minimum", "number is below minimum"))
            if "maximum" in current_schema and value > current_schema["maximum"]:
                target.append(_issue(path, schema_path + ".maximum", "maximum", "number is above maximum"))

    visit(instance, root, "$", "$", root, base_directory, errors)
    return errors


def validate_instance(instance: Any, schema: str | Path | Mapping[str, Any]) -> Any:
    """Validate *instance*, raising :class:`SchemaValidationError` on failure."""

    errors = collect_validation_errors(instance, schema)
    if errors:
        raise SchemaValidationError(f"schema validation failed with {len(errors)} issue(s)", errors)
    return instance


def _semantic_issue(path: str, code: str, message: str) -> dict[str, str]:
    return _issue(path, "semantic", code, message)


def _constraint_role_names(constraint: Mapping[str, Any]) -> Iterable[str]:
    for key in ("before", "after", "from", "to", "role", "references"):
        value = constraint.get(key)
        if isinstance(value, str):
            yield value
    for value in constraint.get("roles", []):
        if isinstance(value, str):
            yield value


def collect_pattern_pack_errors(pack: Any) -> list[dict[str, str]]:
    """Return structural plus cross-reference errors for a PatternPack."""

    errors = collect_validation_errors(pack, "pattern_pack.schema.json")
    if errors or not isinstance(pack, Mapping):
        return errors

    event_types = set(pack["event_types"])
    event_record_schema = load_schema("event_record.schema.json")
    event_record_types = set(
        event_record_schema["properties"]["event_type"]["enum"]
    )
    incompatible_event_types = event_types - event_record_types
    if incompatible_event_types:
        errors.append(
            _semantic_issue(
                "$.event_types",
                "pack_event_type_not_in_event_record",
                "PatternPack event type(s) absent from EventRecord enum: "
                + ", ".join(sorted(incompatible_event_types)),
            )
        )
    patterns: Sequence[Mapping[str, Any]] = pack["patterns"]
    fallback_patterns: Sequence[Mapping[str, Any]] = pack["fallback_patterns"]
    templates: Sequence[Mapping[str, Any]] = pack["templates"]

    pattern_keys: set[tuple[str, str]] = set()
    pattern_ids: set[str] = set()
    for index, pattern in enumerate(patterns):
        path = f"$.patterns[{index}]"
        key = (pattern["id"], pattern["version"])
        if key in pattern_keys:
            errors.append(_semantic_issue(path, "duplicate_pattern_ref", f"duplicate pattern {key[0]}@{key[1]}"))
        pattern_keys.add(key)
        pattern_ids.add(pattern["id"])
        role_names = [role["name"] for role in pattern["roles"]]
        if len(role_names) != len(set(role_names)):
            errors.append(_semantic_issue(path + ".roles", "duplicate_role", "role names must be unique"))
        role_set = set(role_names)
        for role_index, role in enumerate(pattern["roles"]):
            unknown = set(role["event_types"]) - event_types
            if unknown:
                errors.append(
                    _semantic_issue(
                        f"{path}.roles[{role_index}].event_types",
                        "unknown_event_type",
                        "unknown event type(s): " + ", ".join(sorted(unknown)),
                    )
                )
        for constraint_index, constraint in enumerate(pattern["constraints"]):
            constraint_path = f"{path}.constraints[{constraint_index}]"
            required_by_type = {
                "same_location": {"roles"},
                "shares_actor": {"roles"},
                "cycle_order": {"before", "after"},
                "causal": {"from", "to", "on_missing"},
                "no_later_event": {"role", "event_types", "match"},
                "payload_references": {"role", "references", "field"},
            }
            missing_fields = required_by_type[constraint["type"]] - set(constraint)
            if missing_fields:
                errors.append(
                    _semantic_issue(
                        constraint_path,
                        "incomplete_constraint",
                        "missing field(s): " + ", ".join(sorted(missing_fields)),
                    )
                )
            unknown_roles = set(_constraint_role_names(constraint)) - role_set
            if unknown_roles:
                errors.append(
                    _semantic_issue(
                        constraint_path,
                        "unknown_role_ref",
                        "unknown role(s): " + ", ".join(sorted(unknown_roles)),
                    )
                )
            unknown_events = set(constraint.get("event_types", [])) - event_types
            if unknown_events:
                errors.append(
                    _semantic_issue(
                        f"{path}.constraints[{constraint_index}].event_types",
                        "unknown_event_type",
                        "unknown event type(s): " + ", ".join(sorted(unknown_events)),
                    )
                )
        proposal = pattern.get("proposal")
        if proposal is not None and proposal["actor_role"] not in role_set:
            errors.append(_semantic_issue(path + ".proposal.actor_role", "unknown_role_ref", "proposal actor_role is not declared"))

    missing_patterns = REQUIRED_PATTERN_IDS - pattern_ids
    if missing_patterns:
        errors.append(
            _semantic_issue("$.patterns", "missing_required_pattern", "missing pattern(s): " + ", ".join(sorted(missing_patterns)))
        )

    fallback_keys: set[tuple[str, str]] = set()
    fallback_ids: set[str] = set()
    for index, fallback in enumerate(fallback_patterns):
        path = f"$.fallback_patterns[{index}]"
        key = (fallback["id"], fallback["version"])
        if key in fallback_keys:
            errors.append(
                _semantic_issue(path, "duplicate_fallback_ref", f"duplicate fallback {key[0]}@{key[1]}")
            )
        if key in pattern_keys:
            errors.append(
                _semantic_issue(path, "fallback_pattern_ref_collision", f"fallback collides with normal pattern {key[0]}@{key[1]}")
            )
        fallback_keys.add(key)
        fallback_ids.add(fallback["id"])
    missing_fallbacks = REQUIRED_FALLBACK_IDS - fallback_ids
    if missing_fallbacks:
        errors.append(
            _semantic_issue(
                "$.fallback_patterns",
                "missing_required_fallback",
                "missing fallback(s): " + ", ".join(sorted(missing_fallbacks)),
            )
        )

    formatter = string.Formatter()
    template_keys: set[tuple[str, str]] = set()
    media_templates: dict[str, list[Mapping[str, Any]]] = {medium: [] for medium in REQUIRED_MEDIA}
    for index, template in enumerate(templates):
        path = f"$.templates[{index}]"
        key = (template["id"], template["version"])
        if key in template_keys:
            errors.append(_semantic_issue(path, "duplicate_template_ref", f"duplicate template {key[0]}@{key[1]}"))
        template_keys.add(key)
        media_templates.setdefault(template["medium"], []).append(template)
        required_slots = set(template["required_slots"])
        for variant_index, variant in enumerate(template["text_variants"]):
            try:
                parsed = list(formatter.parse(variant))
            except ValueError as exc:
                errors.append(_semantic_issue(f"{path}.text_variants[{variant_index}]", "invalid_template", str(exc)))
                continue
            fields: set[str] = set()
            for _, field, format_spec, conversion in parsed:
                if field is None:
                    continue
                if not re.fullmatch(r"[a-z][a-z0-9_]*", field):
                    errors.append(
                        _semantic_issue(
                            f"{path}.text_variants[{variant_index}]",
                            "unsafe_template_field",
                            f"template field is not a simple declared slot: {field}",
                        )
                    )
                if format_spec or conversion:
                    errors.append(
                        _semantic_issue(
                            f"{path}.text_variants[{variant_index}]",
                            "unsafe_template_format",
                            "format specifications and conversions are forbidden",
                        )
                    )
                fields.add(field)
            if fields != required_slots:
                errors.append(
                    _semantic_issue(
                        f"{path}.text_variants[{variant_index}]",
                        "template_slot_mismatch",
                        f"variant slots {sorted(fields)} differ from required_slots {sorted(required_slots)}",
                    )
                )

    for medium in sorted(REQUIRED_MEDIA):
        if not media_templates.get(medium):
            errors.append(_semantic_issue("$.templates", "missing_medium_template", f"no template for medium {medium}"))

    for pattern_index, pattern in enumerate(patterns):
        declared_slots = set(pattern["template_slots"])
        for medium in pattern["allowed_media"]:
            candidates = media_templates.get(medium, [])
            if not candidates:
                continue
            for template in candidates:
                missing_slots = set(template["required_slots"]) - declared_slots
                if missing_slots:
                    errors.append(
                        _semantic_issue(
                            f"$.patterns[{pattern_index}].template_slots",
                            "pattern_template_slot_mismatch",
                            f"{medium} template requires undeclared slots: {', '.join(sorted(missing_slots))}",
                        )
                    )

    for fallback_index, fallback in enumerate(fallback_patterns):
        declared_slots = set(fallback["template_slots"])
        for medium in fallback["allowed_media"]:
            candidates = media_templates.get(medium, [])
            if not candidates:
                continue
            for template in candidates:
                missing_slots = set(template["required_slots"]) - declared_slots
                if missing_slots:
                    errors.append(
                        _semantic_issue(
                            f"$.fallback_patterns[{fallback_index}].template_slots",
                            "fallback_template_slot_mismatch",
                            f"{medium} template requires undeclared slots: {', '.join(sorted(missing_slots))}",
                        )
                    )

    rule_keys: set[tuple[str, str]] = set()
    for index, rule in enumerate(pack["ruleset"]["derived_causal_rules"]):
        path = f"$.ruleset.derived_causal_rules[{index}]"
        key = (rule["id"], rule["version"])
        if key in rule_keys:
            errors.append(_semantic_issue(path, "duplicate_rule_ref", f"duplicate rule {key[0]}@{key[1]}"))
        rule_keys.add(key)
        unknown = (set(rule["cause_event_types"]) | set(rule["effect_event_types"])) - event_types
        if unknown:
            errors.append(_semantic_issue(path, "unknown_event_type", "unknown event type(s): " + ", ".join(sorted(unknown))))

    return errors


def collect_claim_provenance_errors(result: Any) -> list[dict[str, str]]:
    """Check cross-object Fact/AudienceBelief lineage in a generation result."""

    if not isinstance(result, Mapping):
        return [
            _semantic_issue("$", "invalid_generation_result", "result must be an object")
        ]
    graph = result.get("fact_graph", {})
    if not isinstance(graph, Mapping):
        return [
            _semantic_issue(
                "$.fact_graph", "invalid_fact_graph", "fact_graph must be an object"
            )
        ]
    facts = graph.get("facts", [])
    beliefs = graph.get("audience_beliefs", [])
    if not isinstance(facts, list) or not isinstance(beliefs, list):
        return [
            _semantic_issue(
                "$.fact_graph",
                "invalid_provenance_collections",
                "facts and audience_beliefs must be arrays",
            )
        ]

    errors: list[dict[str, str]] = []
    fact_ids = {
        fact.get("fact_id")
        for fact in facts
        if isinstance(fact, Mapping) and isinstance(fact.get("fact_id"), str)
    }
    belief_by_id = {
        belief.get("belief_id"): belief
        for belief in beliefs
        if isinstance(belief, Mapping)
        and isinstance(belief.get("belief_id"), str)
    }
    for belief_index, belief in enumerate(beliefs):
        if not isinstance(belief, Mapping):
            continue
        unknown = set(belief.get("fact_ids", [])) - fact_ids
        if unknown:
            errors.append(
                _semantic_issue(
                    f"$.fact_graph.audience_beliefs[{belief_index}].fact_ids",
                    "belief_unknown_fact",
                    "belief references unknown fact(s): " + ", ".join(sorted(unknown)),
                )
            )

    claims = result.get("claims", [])
    if not isinstance(claims, list):
        return errors + [
            _semantic_issue("$.claims", "invalid_claims", "claims must be an array")
        ]
    artifact = result.get("artifact")
    if isinstance(artifact, Mapping) and artifact.get("claims") != claims:
        errors.append(
            _semantic_issue(
                "$.artifact.claims",
                "artifact_claims_mismatch",
                "artifact claims must equal top-level claims",
            )
        )

    for claim_index, claim in enumerate(claims):
        path = f"$.claims[{claim_index}]"
        if not isinstance(claim, Mapping):
            errors.append(_semantic_issue(path, "invalid_claim", "claim must be an object"))
            continue
        cited_belief_ids = claim.get("belief_ids", [])
        if not isinstance(cited_belief_ids, list):
            errors.append(
                _semantic_issue(path + ".belief_ids", "invalid_belief_ids", "belief_ids must be an array")
            )
            continue
        unknown_belief_ids = set(cited_belief_ids) - set(belief_by_id)
        if unknown_belief_ids:
            errors.append(
                _semantic_issue(
                    path + ".belief_ids",
                    "claim_unknown_belief",
                    "claim references unknown belief(s): "
                    + ", ".join(sorted(unknown_belief_ids)),
                )
            )
        modality = claim.get("modality")
        if modality in {"canonical", "unknown"} and cited_belief_ids:
            errors.append(
                _semantic_issue(
                    path + ".belief_ids",
                    "belief_ids_forbidden_for_modality",
                    f"{modality} claims must not cite AudienceBelief",
                )
            )
        valid_beliefs = [
            belief_by_id[belief_id]
            for belief_id in cited_belief_ids
            if belief_id in belief_by_id
        ]
        if modality in {"rumor", "disputed"}:
            if not cited_belief_ids:
                errors.append(
                    _semantic_issue(
                        path + ".belief_ids",
                        "belief_provenance_required",
                        "rumor/disputed claims require AudienceBelief ids",
                    )
                )
            covered_fact_ids = {
                fact_id
                for belief in valid_beliefs
                for fact_id in belief.get("fact_ids", [])
            }
            missing_coverage = set(claim.get("fact_ids", [])) - covered_fact_ids
            if missing_coverage:
                errors.append(
                    _semantic_issue(
                        path + ".belief_ids",
                        "belief_fact_coverage_incomplete",
                        "cited beliefs do not cover claim fact(s): "
                        + ", ".join(sorted(missing_coverage)),
                    )
                )
            if claim.get("kind") == "causal_attribution":
                causes = list(claim.get("cause_fact_ids", []))
                effects = list(claim.get("effect_fact_ids", []))
                for cause_fact_id in causes:
                    for effect_fact_id in effects:
                        direction_supported = any(
                            belief.get("relation") == "causes"
                            and cause_fact_id in belief.get("fact_ids", [])
                            and effect_fact_id in belief.get("fact_ids", [])
                            and belief["fact_ids"].index(cause_fact_id)
                            < belief["fact_ids"].index(effect_fact_id)
                            for belief in valid_beliefs
                        )
                        if not direction_supported:
                            errors.append(
                                _semantic_issue(
                                    path + ".belief_ids",
                                    "causal_belief_direction_mismatch",
                                    f"no cited causes belief orders {cause_fact_id} before {effect_fact_id}",
                                )
                            )
    return errors


def validate_generation_result(result: Any) -> Any:
    """Validate generation schema plus claim-to-belief provenance."""

    validate_instance(result, "generation_result.schema.json")
    errors = collect_claim_provenance_errors(result)
    if errors:
        raise SchemaValidationError(
            f"generation provenance validation failed with {len(errors)} issue(s)",
            errors,
        )
    return result


def validate_pattern_pack(pack: Any) -> Any:
    """Validate a PatternPack structurally and semantically, returning it."""

    errors = collect_pattern_pack_errors(pack)
    if errors:
        raise PatternPackValidationError(f"PatternPack validation failed with {len(errors)} issue(s)", errors)
    return pack
