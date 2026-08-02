from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.civilization_diagnostics import (
    BREAK_CODES,
    BROWSER_RECEIPT_SCHEMA_VERSION,
    UI_BROWSER_ARTIFACT_SCHEMA_VERSION,
    diagnose_first_break,
)
from mcsk_ecosystem.civilization_recognition import recognize_civilization_patterns
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation, ReplayViolation
from mcsk_ecosystem.model import default_civilization_config
from mcsk_ecosystem.narrative import world_story


def _mine_engine(*actor_ids: str) -> EcosystemEngine:
    config = default_civilization_config()
    for actor_id in actor_ids:
        config["civilization"]["actor_spaces"].pop(actor_id, None)
        config["civilization"]["actor_locations"][actor_id] = "mine"
    return EcosystemEngine.create(config)


def _with_hash(value: dict, field: str) -> dict:
    result = deepcopy(value)
    result.pop(field, None)
    result[field] = sha256_json(result)
    return result


def _focused_narrative(events: list[dict], evidence_event_id: str) -> dict:
    complete = world_story(events, max_claims=500)
    sentence = next(
        sentence
        for sentence in complete["sentences"]
        if evidence_event_id in sentence["evidence_event_ids"]
    )
    return world_story(
        events,
        as_of=complete["as_of_tick"],
        claims=[sentence],
    )


def _browser_artifact(events: list[dict], narrative: dict) -> dict:
    evidence = list(
        dict.fromkeys(
            event_id
            for sentence in narrative["sentences"]
            for event_id in sentence["evidence_event_ids"]
        )
    )

    def receipt(width: int, height: int) -> dict:
        return _with_hash(
            {
                "schema_version": BROWSER_RECEIPT_SCHEMA_VERSION,
                "producer": {
                    "kind": "independent-browser-driver",
                    "name": "unit-browser-harness",
                    "version": "1",
                },
                "viewport": {
                    "width": width,
                    "height": height,
                    "device_scale_factor": 1,
                },
                "page_url": "http://127.0.0.1:8765/",
                "event_input_hash": sha256_json(events),
                "narrative_story_hash": narrative["story_hash"],
                "visible_sentences": [
                    {"claim_id": sentence["claim_id"], "text": sentence["text"]}
                    for sentence in narrative["sentences"]
                ],
                "visible_evidence_buttons": [
                    {
                        "claim_id": sentence["claim_id"],
                        "label": "View sentence evidence",
                        "evidence_event_ids": list(sentence["evidence_event_ids"]),
                    }
                    for sentence in narrative["sentences"]
                ],
                "evidence_drilldowns": [
                    {
                        "claim_id": sentence["claim_id"],
                        "clicked_evidence_event_ids": list(
                            sentence["evidence_event_ids"]
                        ),
                        "visible_evidence_event_ids": list(
                            sentence["evidence_event_ids"]
                        ),
                    }
                    for sentence in narrative["sentences"]
                ],
            },
            "receipt_hash",
        )

    return _with_hash(
        {
            "schema_version": UI_BROWSER_ARTIFACT_SCHEMA_VERSION,
            "event_input_hash": sha256_json(events),
            "narrative_story_hash": narrative["story_hash"],
            "receipts": [receipt(1280, 800), receipt(390, 844)],
            "evidence_event_ids": evidence,
        },
        "artifact_hash",
    )


class CivilizationFirstBreakTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = _mine_engine("p004", "p007")
        runtime = self.engine.civilization
        assert runtime is not None
        self.runtime = runtime
        self.initial_events = self.engine.journal.export()
        self.expectation = {
            "actor_id": "p007",
            "world_target": {"kind": "object", "id": "object:mine-warning-mark"},
            "source_ref": "object:mine-warning-mark",
            "cue": {"kind": "space_entry", "target_id": "space:mine-chamber"},
            "pattern_category": "practice_transmission",
        }

    @staticmethod
    def _through(events: list[dict], event_id: str) -> list[dict]:
        sequence = next(event["sequence"] for event in events if event["event_id"] == event_id)
        return events[: sequence + 1]

    def _finish_expected_chain(self) -> tuple[list[dict], dict]:
        self.runtime.observe_practice_source(
            "p007", source_object_id="object:mine-warning-mark"
        )
        primary = self.runtime.decide(
            "p007", {"kind": "space_entry", "target_id": "space:mine-chamber"}
        )
        self.runtime.observe_practice_source(
            "p004", source_object_id="object:mine-warning-mark"
        )
        response = self.runtime.decide(
            "p004",
            {
                "kind": "signal_response",
                "target_id": "space:mine-chamber",
                "signal_event_id": primary["fact_event_id"],
            },
        )
        self.assertEqual(response["status"], "COMPLETED")
        return self.engine.journal.export(), primary

    def test_all_twelve_break_codes_are_ordered_and_completion_alone_never_passes(self) -> None:
        missing = {
            **self.expectation,
            "world_target": {"kind": "object", "id": "object:does-not-exist"},
            "source_ref": "object:does-not-exist",
        }
        self.assertEqual(
            diagnose_first_break(self.initial_events, missing)["first_break_code"],
            "NO_WORLD_OBJECT",
        )
        self.assertEqual(
            diagnose_first_break([self.initial_events[0]], self.expectation)["first_break_code"],
            "NO_ACCESS_AFFORDANCE",
        )
        self.assertEqual(
            diagnose_first_break(self.initial_events, self.expectation)["first_break_code"],
            "NOT_OBSERVED",
        )

        learned = self.runtime.observe_practice_source(
            "p007", source_object_id="object:mine-warning-mark"
        )
        learned_events = self.engine.journal.export()
        self.assertEqual(
            diagnose_first_break(
                self._through(learned_events, learned["observation_event_id"]), self.expectation
            )["first_break_code"],
            "NOT_INTERPRETED",
        )
        self.assertEqual(
            diagnose_first_break(
                self._through(learned_events, learned["interpretation_event_id"]), self.expectation
            )["first_break_code"],
            "NOT_RETAINED",
        )
        self.assertEqual(
            diagnose_first_break(learned_events, self.expectation)["first_break_code"],
            "NO_CANDIDATE",
        )

        primary = self.runtime.decide(
            "p007", {"kind": "space_entry", "target_id": "space:mine-chamber"}
        )
        primary_events = self.engine.journal.export()
        self.assertEqual(
            diagnose_first_break(
                self._through(primary_events, primary["candidate_event_id"]), self.expectation
            )["first_break_code"],
            "NOT_SELECTED",
        )
        self.assertEqual(
            diagnose_first_break(
                self._through(primary_events, primary["selection_event_id"]), self.expectation
            )["first_break_code"],
            "ATTEMPT_FAILED",
        )
        self.assertEqual(
            diagnose_first_break(primary_events, self.expectation)["first_break_code"],
            "NO_SOCIAL_RESPONSE",
        )

        self.runtime.observe_practice_source(
            "p004", source_object_id="object:mine-warning-mark"
        )
        response = self.runtime.decide(
            "p004",
            {
                "kind": "signal_response",
                "target_id": "space:mine-chamber",
                "signal_event_id": primary["fact_event_id"],
            },
        )
        self.assertEqual(response["status"], "COMPLETED")
        full_events = self.engine.journal.export()
        disabled_recognition = recognize_civilization_patterns(full_events, enabled=False)
        self.assertEqual(
            diagnose_first_break(
                full_events,
                self.expectation,
                recognition=disabled_recognition,
            )["first_break_code"],
            "PATTERN_NOT_RECOGNIZED",
        )
        narrative_rejected = diagnose_first_break(full_events, self.expectation)
        self.assertEqual(narrative_rejected["first_break_code"], "NARRATIVE_REJECTED")
        evidence_id = primary["fact_event_id"]
        self_certified_narrative = {
            "status": "ACCEPTED",
            "evidence_event_ids": [evidence_id],
        }
        self.assertEqual(
            diagnose_first_break(
                full_events,
                self.expectation,
                narrative=self_certified_narrative,
            )["first_break_code"],
            "NARRATIVE_REJECTED",
        )

        accepted_narrative = _focused_narrative(full_events, evidence_id)
        self.assertEqual(
            diagnose_first_break(
                full_events,
                self.expectation,
                narrative=accepted_narrative,
            )["first_break_code"],
            "UI_NOT_RENDERED",
        )
        self_certified_ui = {"rendered": True, "evidence_event_ids": [evidence_id]}
        self.assertEqual(
            diagnose_first_break(
                full_events,
                self.expectation,
                narrative=accepted_narrative,
                ui=self_certified_ui,
            )["first_break_code"],
            "UI_NOT_RENDERED",
        )

        rendered_ui = _browser_artifact(full_events, accepted_narrative)
        passed = diagnose_first_break(
            self.engine.journal,
            self.expectation,
            self.engine.reducer,
            narrative=accepted_narrative,
            ui=rendered_ui,
        )
        self.assertEqual(passed["status"], "PASS")
        self.assertIsNone(passed["first_break_code"])
        self.assertTrue(passed["completion_is_not_evidence"])
        self.assertTrue(passed["input_integrity"]["read_only_verified"])
        self.assertEqual(
            [step["code"] for step in passed["steps"]],
            list(BREAK_CODES),
        )
        self.assertTrue(all(step["status"] == "SATISFIED" for step in passed["steps"]))

    def test_recomputes_and_rejects_rehashed_self_certified_artifacts(self) -> None:
        events, primary = self._finish_expected_chain()
        evidence_id = primary["fact_event_id"]
        recognition = recognize_civilization_patterns(events)
        narrative = _focused_narrative(events, evidence_id)
        ui = _browser_artifact(events, narrative)
        self.assertEqual(
            diagnose_first_break(
                events,
                self.expectation,
                recognition=recognition,
                narrative=narrative,
                ui=ui,
            )["status"],
            "PASS",
        )

        forged_recognition = deepcopy(recognition)
        forged_recognition["authorization_effect"] = "granted"
        self.assertEqual(
            diagnose_first_break(
                events,
                self.expectation,
                recognition=forged_recognition,
                narrative=narrative,
                ui=ui,
            )["first_break_code"],
            "PATTERN_NOT_RECOGNIZED",
        )

        invented_narrative = deepcopy(narrative)
        invented_narrative["sentences"][0]["text"] = "Everyone agreed this was the law."
        invented_narrative["text"] = "Everyone agreed this was the law."
        invented_narrative = _with_hash(invented_narrative, "story_hash")
        self.assertEqual(
            diagnose_first_break(
                events,
                self.expectation,
                narrative=invented_narrative,
                ui=ui,
            )["first_break_code"],
            "NARRATIVE_REJECTED",
        )

        extra_field_narrative = deepcopy(narrative)
        extra_field_narrative["status"] = "ACCEPTED"
        extra_field_narrative = _with_hash(extra_field_narrative, "story_hash")
        self.assertEqual(
            diagnose_first_break(
                events,
                self.expectation,
                narrative=extra_field_narrative,
                ui=ui,
            )["first_break_code"],
            "NARRATIVE_REJECTED",
        )

        leaked_provenance = deepcopy(narrative)
        leaked_provenance["provenance"]["private_payload_graph_embedded"] = True
        leaked_provenance = _with_hash(leaked_provenance, "story_hash")
        self.assertEqual(
            diagnose_first_break(
                events,
                self.expectation,
                narrative=leaked_provenance,
                ui=ui,
            )["first_break_code"],
            "NARRATIVE_REJECTED",
        )

        invented_ui = deepcopy(ui)
        invented_ui["receipts"][0]["visible_sentences"][0]["text"] = (
            "Everyone agreed this was the law."
        )
        invented_ui["receipts"][0] = _with_hash(
            invented_ui["receipts"][0], "receipt_hash"
        )
        invented_ui = _with_hash(invented_ui, "artifact_hash")
        self.assertEqual(
            diagnose_first_break(
                events,
                self.expectation,
                narrative=narrative,
                ui=invented_ui,
            )["first_break_code"],
            "UI_NOT_RENDERED",
        )

        source_scan_ui = deepcopy(ui)
        source_scan_ui["rendered"] = True
        source_scan_ui = _with_hash(source_scan_ui, "artifact_hash")
        self.assertEqual(
            diagnose_first_break(
                events,
                self.expectation,
                narrative=narrative,
                ui=source_scan_ui,
            )["first_break_code"],
            "UI_NOT_RENDERED",
        )

        desktop_only = deepcopy(ui)
        desktop_only["receipts"] = desktop_only["receipts"][:1]
        desktop_only = _with_hash(desktop_only, "artifact_hash")
        self.assertEqual(
            diagnose_first_break(
                events,
                self.expectation,
                narrative=narrative,
                ui=desktop_only,
            )["first_break_code"],
            "UI_NOT_RENDERED",
        )

        forged_events = deepcopy(events)
        forged_events[-1]["payload"]["reason"] = "self-certified"
        with self.assertRaises((ContractViolation, ReplayViolation)):
            diagnose_first_break(forged_events, self.expectation)

        forged_state = deepcopy(self.engine.reducer.snapshot())
        forged_state["tick"] += 1
        with self.assertRaises(ContractViolation):
            diagnose_first_break(events, self.expectation, forged_state)

    def test_rejected_attempt_is_reported_at_attempt_stage_with_evidence(self) -> None:
        engine = _mine_engine("p003", "p004", "p007")
        runtime = engine.civilization
        assert runtime is not None
        demonstration = runtime.decide(
            "p003", {"kind": "space_entry", "target_id": "space:mine-chamber"}
        )
        runtime.observe_practice_source(
            "p007",
            source_event_id=demonstration["fact_event_id"],
            cue={"kind": "space_entry", "target_id": "space:mine-chamber"},
        )
        runtime.decide(
            "p004",
            {
                "kind": "body_block",
                "target_id": "object:mine-gate",
            },
        )
        rejected = runtime.decide(
            "p007", {"kind": "space_entry", "target_id": "space:mine-chamber"}
        )
        self.assertEqual(rejected["status"], "REJECTED")
        events = engine.journal.export()
        expectation = {
            "actor_id": "p007",
            "world_target": {"kind": "space", "id": "space:mine-chamber"},
            "source_ref": demonstration["fact_event_id"],
            "cue": {"kind": "space_entry", "target_id": "space:mine-chamber"},
            "pattern_category": "practice_transmission",
        }
        result = diagnose_first_break(events, expectation)
        self.assertEqual(result["first_break_code"], "ATTEMPT_FAILED")
        attempt_step = next(step for step in result["steps"] if step["code"] == "ATTEMPT_FAILED")
        self.assertIn(rejected["settlement_event_id"], attempt_step["evidence_event_ids"])


if __name__ == "__main__":
    unittest.main()
