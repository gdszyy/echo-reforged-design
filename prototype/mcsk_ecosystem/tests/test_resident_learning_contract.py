from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.resident_action import (
    PARAMETER_STATUS_CALIBRATION_ONLY,
    PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT,
)
from mcsk_ecosystem.resident_body import CALIBRATION_MODE, HOLDOUT_MODE
from mcsk_ecosystem.resident_learning import (
    EPISTEMIC_NATURALISTIC_RULE,
    PACK_KIND_INTEGRATION,
    PACK_KIND_MEMORY_LIFECYCLE,
    PACK_KIND_SOURCE_LINEAGE,
    PACK_KIND_UPDATE_REVISION,
    PACK_KINDS,
    RESIDENT_LEARNING_EVENT_SCHEMA_VERSION,
    SOURCE_OBSERVED_DEMONSTRATION,
    build_learning_source,
    resolve_resident_learning_packs,
)
from mcsk_ecosystem.resident_learning_fixture import (
    CALIBRATION_FIXTURE_ID,
    CALIBRATION_SEED,
    HOLDOUT_FIXTURE_ID,
    HOLDOUT_SEED,
    create_resident_learning_fixture,
)


class ResidentLearningContractTests(unittest.TestCase):
    def test_v9_is_opt_in_with_four_versioned_packs_and_explicit_imports(self) -> None:
        calibration = create_resident_learning_fixture().engine
        self.assertEqual(calibration.config["schema_version"], "mcsk-ecosystem-config-v9")
        self.assertEqual(calibration.state["schema_version"], "mcsk-ecosystem-state-v9")
        contract = calibration.config["resident_learning"]
        packs = resolve_resident_learning_packs(contract)
        self.assertEqual(set(packs), set(PACK_KINDS))
        self.assertTrue(
            all(
                pack["status"] == PARAMETER_STATUS_CALIBRATION_ONLY
                for pack in packs.values()
            )
        )
        for pack_kind in PACK_KINDS:
            registry = contract["parameter_registries"][pack_kind]["packs"]
            by_status = {pack["status"]: pack for pack in registry}
            calibration_pack = by_status[PARAMETER_STATUS_CALIBRATION_ONLY]
            sealed_holdout = by_status[PARAMETER_STATUS_PROPOSED_FOR_HOLDOUT]
            self.assertEqual(
                calibration_pack["preregistration"]["mode"], CALIBRATION_MODE
            )
            self.assertEqual(
                calibration_pack["preregistration"]["fixture_set_id"],
                CALIBRATION_FIXTURE_ID,
            )
            self.assertEqual(
                calibration_pack["preregistration"]["seeds"], [CALIBRATION_SEED]
            )
            self.assertEqual(sealed_holdout["preregistration"]["mode"], HOLDOUT_MODE)
            self.assertEqual(
                sealed_holdout["preregistration"]["fixture_set_id"],
                HOLDOUT_FIXTURE_ID,
            )
            self.assertEqual(
                sealed_holdout["preregistration"]["seeds"], [HOLDOUT_SEED]
            )
            self.assertRegex(sealed_holdout["content_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(
                contract["execution"]["pack_refs"][pack_kind],
                {
                    field: calibration_pack[field]
                    for field in (
                        "pack_kind",
                        "pack_id",
                        "pack_version",
                        "packet_id",
                    )
                },
            )
        imports = [
            event
            for event in calibration.journal.events
            if event["kind"] == "resident_rule_imported"
        ]
        self.assertEqual(len(imports), 24)
        self.assertTrue(
            all(
                event["schema_version"] == RESIDENT_LEARNING_EVENT_SCHEMA_VERSION
                and event["scope"] == "private"
                and event["owner_actor_id"] == event["actor_id"]
                for event in imports
            )
        )
        integration = packs[PACK_KIND_INTEGRATION]["values"]
        self.assertEqual(
            integration["legacy_source_memory_migration"],
            "disabled-explicit-adapter-required",
        )
        self.assertEqual(
            integration["legacy_practice_migration"],
            "disabled-explicit-adapter-required",
        )
        self.assertEqual(
            integration["supernatural_world_effect_policy"],
            "forbidden-private-belief-has-physical-plan-only",
        )
        with self.assertRaisesRegex(
            ContractViolation, "holdout fixture requires explicit authorization"
        ):
            create_resident_learning_fixture(mode=HOLDOUT_MODE)

    def test_forged_remote_demonstration_or_pack_ref_is_rejected_by_replay_state_gate(self) -> None:
        engine = create_resident_learning_fixture().engine
        engine.advance(1)
        actor_id = "p003"
        observation = [
            event
            for event in engine.journal.events
            if event["kind"] == "observation_recorded"
            and event["actor_id"] == actor_id
            and event["tick"] == 1
        ][-1]
        remote = next(
            event
            for event in engine.journal.events
            if event["kind"] == "action_settled"
            and event["actor_id"] != actor_id
            and event["location_id"] != engine.state["actors"][actor_id]["location_id"]
        )
        source = build_learning_source(
            source_id="source:forged-remote-demo",
            stage=SOURCE_OBSERVED_DEMONSTRATION,
            root_source_id=f"world-demonstration:{remote['event_id']}",
            evidence_event_ids=[remote["event_id"]],
            observed_actor_id=remote["actor_id"],
            epistemic_kind=EPISTEMIC_NATURALISTIC_RULE,
            outcome="success",
            payload=remote["payload"],
        )
        source_ref = engine.state["resident_learning"]["pack_refs"][
            PACK_KIND_SOURCE_LINEAGE
        ]
        with self.assertRaisesRegex(
            ContractViolation, "another actor's local settled action"
        ):
            engine._commit(
                tick=1,
                phase="remember",
                kind="resident_learning_source_recorded",
                actor_id=actor_id,
                scope="private",
                owner_actor_id=actor_id,
                parents=[observation["event_id"], remote["event_id"]],
                payload={"source": source, "pack_ref": source_ref},
                location_id=engine.state["actors"][actor_id]["location_id"],
            )

        valid_source = next(
            event
            for event in engine.journal.events
            if event["kind"] == "resident_learning_source_recorded"
        )
        forged_payload = deepcopy(valid_source["payload"])
        forged_payload["pack_ref"]["pack_version"] = "v999-forged"
        state_before_forgery = engine.state
        events_before_forgery = engine.journal.export()
        head_before_forgery = engine.journal.head_hash
        sequence_before_forgery = engine.reducer.last_sequence
        with self.assertRaisesRegex(
            ContractViolation, "differs from config authority"
        ):
            engine._commit(
                tick=engine.current_tick + 1,
                phase=valid_source["phase"],
                kind=valid_source["kind"],
                actor_id=valid_source["actor_id"],
                scope=valid_source["scope"],
                owner_actor_id=valid_source["owner_actor_id"],
                parents=valid_source["parent_event_ids"],
                payload=forged_payload,
                location_id=valid_source["location_id"],
            )
        self.assertEqual(engine.state, state_before_forgery)
        self.assertEqual(engine.journal.export(), events_before_forgery)
        self.assertEqual(engine.journal.head_hash, head_before_forgery)
        self.assertEqual(engine.reducer.last_sequence, sequence_before_forgery)

        imported = next(
            event
            for event in engine.journal.events
            if event["kind"] == "resident_rule_imported"
        )
        for pack_kind in (
            PACK_KIND_MEMORY_LIFECYCLE,
            PACK_KIND_UPDATE_REVISION,
        ):
            forged_import = deepcopy(imported)
            forged_import["payload"]["pack_refs"][pack_kind][
                "pack_version"
            ] = "v999-forged"
            state_before_forgery = engine.state
            with self.assertRaisesRegex(
                ContractViolation, "differs from config authority"
            ):
                engine.reducer._apply_resident_rule_imported(forged_import)
            self.assertEqual(engine.state, state_before_forgery)

        for kind, pack_kind in (
            ("resident_rule_formed", PACK_KIND_UPDATE_REVISION),
            ("resident_rule_revised", PACK_KIND_MEMORY_LIFECYCLE),
            ("resident_rule_lifecycle_changed", PACK_KIND_UPDATE_REVISION),
            ("resident_rule_recalled", PACK_KIND_MEMORY_LIFECYCLE),
        ):
            event = next(item for item in engine.journal.events if item["kind"] == kind)
            forged_payload = deepcopy(event["payload"])
            ref = (
                forged_payload["pack_ref"]
                if "pack_ref" in forged_payload
                else forged_payload["pack_refs"][pack_kind]
            )
            ref["pack_version"] = "v999-forged"
            state_before_forgery = engine.state
            events_before_forgery = engine.journal.export()
            head_before_forgery = engine.journal.head_hash
            sequence_before_forgery = engine.reducer.last_sequence
            with self.assertRaisesRegex(
                ContractViolation, "differs from config authority"
            ):
                engine._commit(
                    tick=engine.current_tick + 1,
                    phase=event["phase"],
                    kind=event["kind"],
                    actor_id=event["actor_id"],
                    scope=event["scope"],
                    owner_actor_id=event["owner_actor_id"],
                    parents=event["parent_event_ids"],
                    payload=forged_payload,
                    location_id=event["location_id"],
                )
            self.assertEqual(engine.state, state_before_forgery)
            self.assertEqual(engine.journal.export(), events_before_forgery)
            self.assertEqual(engine.journal.head_hash, head_before_forgery)
            self.assertEqual(engine.reducer.last_sequence, sequence_before_forgery)


if __name__ == "__main__":
    unittest.main()
