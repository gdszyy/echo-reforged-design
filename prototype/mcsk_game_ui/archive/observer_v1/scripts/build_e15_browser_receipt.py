"""Build the E15 UI artifact from independently captured browser observations.

This script does not drive or simulate a browser.  It accepts only the small
observation record captured after real desktop/mobile interactions, binds it
to a freshly replayed E15 ledger and native narrative, validates the complete
diagnostic browser contract, and then writes the deterministic receipt bundle.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping
from copy import deepcopy
from pathlib import Path
from typing import Any


OBSERVER_ROOT = Path(__file__).resolve().parents[1]
CORE_ROOT = OBSERVER_ROOT.parents[2] / "mcsk_ecosystem"
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

from mcsk_ecosystem.canonical import sha256_json  # noqa: E402
from mcsk_ecosystem.civilization_diagnostics import (  # noqa: E402
    BROWSER_RECEIPT_SCHEMA_VERSION,
    UI_BROWSER_ARTIFACT_SCHEMA_VERSION,
    _browser_receipt_evidence,
)
from mcsk_ecosystem.civilization_experiments import (  # noqa: E402
    _e15_browser_narrative,
    _run_e15_world,
)


OBSERVATION_SCHEMA_VERSION = "mcsk-e15-browser-observations-v1"
OUTPUT_PATH = OBSERVER_ROOT / "browser_receipts" / "E15.json"


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _exact_mapping(value: Any, fields: set[str], label: str) -> Mapping[str, Any]:
    _require(isinstance(value, Mapping), f"{label} must be an object")
    _require(set(value) == fields, f"{label} fields must be exactly {sorted(fields)}")
    return value


def _expected() -> tuple[list[dict[str, Any]], dict[str, Any], str, dict[str, dict[str, Any]]]:
    engine, outcome = _run_e15_world()
    events = engine.journal.export()
    narrative = _e15_browser_narrative(
        engine, outcome["unanswered_use"]["fact_event_id"]
    )
    claims = {
        sentence["claim_id"]: deepcopy(sentence)
        for sentence in narrative["sentences"]
    }
    return events, narrative, sha256_json(events), claims


def expected_record() -> dict[str, Any]:
    events, narrative, event_input_hash, claims = _expected()
    return {
        "schema_version": OBSERVATION_SCHEMA_VERSION,
        "event_count": len(events),
        "event_input_hash": event_input_hash,
        "narrative_story_hash": narrative["story_hash"],
        "claims": [
            {
                "claim_id": claim_id,
                "text": claim["text"],
                "evidence_event_ids": claim["evidence_event_ids"],
            }
            for claim_id, claim in claims.items()
        ],
    }


def _validate_claim_observations(
    view: Mapping[str, Any], claims: Mapping[str, Mapping[str, Any]], label: str
) -> None:
    visible = view["visible_sentences"]
    buttons = view["visible_evidence_buttons"]
    drilldowns = view["evidence_drilldowns"]
    for value, name in (
        (visible, "visible_sentences"),
        (buttons, "visible_evidence_buttons"),
        (drilldowns, "evidence_drilldowns"),
    ):
        _require(isinstance(value, list), f"{label}.{name} must be a list")

    visible_by_id: dict[str, Mapping[str, Any]] = {}
    for item in visible:
        item = _exact_mapping(item, {"claim_id", "text"}, f"{label}.visible_sentence")
        claim_id = item["claim_id"]
        _require(isinstance(claim_id, str) and claim_id, "visible claim_id is required")
        _require(claim_id not in visible_by_id, f"{label} duplicates visible claim {claim_id}")
        visible_by_id[claim_id] = item

    button_by_id: dict[str, Mapping[str, Any]] = {}
    for item in buttons:
        item = _exact_mapping(
            item,
            {"claim_id", "label", "evidence_event_ids"},
            f"{label}.visible_evidence_button",
        )
        claim_id = item["claim_id"]
        _require(isinstance(claim_id, str) and claim_id, "button claim_id is required")
        _require(claim_id not in button_by_id, f"{label} duplicates button claim {claim_id}")
        button_by_id[claim_id] = item

    drilldown_by_id: dict[str, Mapping[str, Any]] = {}
    for item in drilldowns:
        item = _exact_mapping(
            item,
            {"claim_id", "clicked_evidence_event_ids", "visible_evidence_event_ids"},
            f"{label}.evidence_drilldown",
        )
        claim_id = item["claim_id"]
        _require(isinstance(claim_id, str) and claim_id, "drilldown claim_id is required")
        _require(claim_id not in drilldown_by_id, f"{label} duplicates drilldown claim {claim_id}")
        drilldown_by_id[claim_id] = item

    expected_ids = set(claims)
    _require(set(visible_by_id) == expected_ids, f"{label} must visibly cover every expected claim")
    _require(set(button_by_id) == expected_ids, f"{label} must expose one evidence control per claim")
    _require(set(drilldown_by_id) == expected_ids, f"{label} must record one click result per claim")
    for claim_id, claim in claims.items():
        evidence_ids = claim["evidence_event_ids"]
        _require(visible_by_id[claim_id]["text"] == claim["text"], f"{label} visible text differs")
        _require(
            isinstance(button_by_id[claim_id]["label"], str)
            and bool(button_by_id[claim_id]["label"]),
            f"{label} button label is empty",
        )
        _require(
            button_by_id[claim_id]["evidence_event_ids"] == evidence_ids,
            f"{label} button evidence differs for {claim_id}",
        )
        _require(
            drilldown_by_id[claim_id]["clicked_evidence_event_ids"] == evidence_ids,
            f"{label} clicked IDs differ for {claim_id}",
        )
        _require(
            drilldown_by_id[claim_id]["visible_evidence_event_ids"] == evidence_ids,
            f"{label} visible drilldown IDs differ for {claim_id}",
        )


def build_artifact(observations: Mapping[str, Any]) -> dict[str, Any]:
    observations = _exact_mapping(
        observations,
        {"schema_version", "producer", "page_url", "views"},
        "observations",
    )
    _require(
        observations["schema_version"] == OBSERVATION_SCHEMA_VERSION,
        "observation schema version is invalid",
    )
    producer = _exact_mapping(
        observations["producer"], {"kind", "name", "version"}, "producer"
    )
    _require(producer["kind"] == "independent-browser-driver", "producer kind is invalid")
    _require(isinstance(producer["name"], str) and producer["name"], "producer name is required")
    _require(
        isinstance(producer["version"], str) and producer["version"],
        "producer version is required",
    )
    page_url = observations["page_url"]
    _require(
        isinstance(page_url, str) and page_url.startswith(("http://", "https://")),
        "page_url must be absolute HTTP(S)",
    )
    views = observations["views"]
    _require(isinstance(views, list) and len(views) == 2, "exactly two viewport observations are required")

    events, narrative, event_input_hash, claims = _expected()
    receipts: list[dict[str, Any]] = []
    viewport_classes: set[str] = set()
    for index, raw_view in enumerate(views):
        label = f"views[{index}]"
        view = _exact_mapping(
            raw_view,
            {
                "viewport",
                "visible_sentences",
                "visible_evidence_buttons",
                "evidence_drilldowns",
            },
            label,
        )
        viewport = _exact_mapping(
            view["viewport"], {"width", "height", "device_scale_factor"}, f"{label}.viewport"
        )
        width = viewport["width"]
        height = viewport["height"]
        scale = viewport["device_scale_factor"]
        _require(isinstance(width, int) and not isinstance(width, bool), f"{label} width is invalid")
        _require(isinstance(height, int) and not isinstance(height, bool), f"{label} height is invalid")
        _require(
            isinstance(scale, (int, float)) and not isinstance(scale, bool) and scale > 0,
            f"{label} device scale is invalid",
        )
        _require(width >= 240 and height >= 240, f"{label} viewport is too small")
        viewport_classes.add("mobile" if width <= 767 else "desktop" if width >= 1024 else "intermediate")
        _validate_claim_observations(view, claims, label)
        receipt = {
            "schema_version": BROWSER_RECEIPT_SCHEMA_VERSION,
            "producer": deepcopy(dict(producer)),
            "viewport": deepcopy(dict(viewport)),
            "page_url": page_url,
            "event_input_hash": event_input_hash,
            "narrative_story_hash": narrative["story_hash"],
            "visible_sentences": deepcopy(view["visible_sentences"]),
            "visible_evidence_buttons": deepcopy(view["visible_evidence_buttons"]),
            "evidence_drilldowns": deepcopy(view["evidence_drilldowns"]),
        }
        receipt["receipt_hash"] = sha256_json(receipt)
        receipts.append(receipt)
    _require(
        {"desktop", "mobile"}.issubset(viewport_classes),
        "observations must include both desktop and mobile viewports",
    )

    evidence_event_ids = list(
        dict.fromkeys(
            event_id
            for claim in claims.values()
            for event_id in claim["evidence_event_ids"]
        )
    )
    artifact = {
        "schema_version": UI_BROWSER_ARTIFACT_SCHEMA_VERSION,
        "event_input_hash": event_input_hash,
        "narrative_story_hash": narrative["story_hash"],
        "receipts": receipts,
        "evidence_event_ids": evidence_event_ids,
    }
    artifact["artifact_hash"] = sha256_json(artifact)
    valid, validated_evidence, reason = _browser_receipt_evidence(
        artifact,
        event_input_hash=event_input_hash,
        narrative_story_hash=narrative["story_hash"],
        narrative_claims=claims,
    )
    _require(valid, f"built browser artifact did not validate: {reason}")
    _require(set(validated_evidence) == set(evidence_event_ids), "validated evidence index differs")
    _require(len(events) > 0, "E15 ledger is empty")
    return artifact


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--print-expected", action="store_true")
    parser.add_argument("--observations", type=Path)
    args = parser.parse_args()
    if args.print_expected:
        print(json.dumps(expected_record(), ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    _require(args.observations is not None, "--observations is required")
    observations = json.loads(args.observations.read_text(encoding="utf-8"))
    artifact = build_artifact(observations)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(artifact, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "output": str(OUTPUT_PATH),
                "artifact_hash": artifact["artifact_hash"],
                "receipt_hashes": [item["receipt_hash"] for item in artifact["receipts"]],
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
