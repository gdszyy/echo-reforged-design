"""Goal 1/P1 version, source, perception, and direct-interaction contracts."""

from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from functools import lru_cache
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.model import (
    migrate_resident_parent_config_to_information_v14,
    validate_config,
)
from mcsk_ecosystem.resident_information import (
    RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
    RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
    ROOT_ELIGIBLE_SETTLED_KINDS,
    actor_context_before_sequence,
    build_fact_source_record,
    build_resident_information_contract,
    source_space_id,
)
from mcsk_ecosystem.resident_joint_fixture import (
    _seed_calibration_parent_care_evidence,
    _seed_joint_relation_evidence,
    _seed_parent_social_evidence,
)
from mcsk_ecosystem.resident_parent_fixture import create_resident_parent_fixture


TEST_SIGNAL_TTL_TICKS = 4


def _event_by_id(events: list[dict], event_id: str) -> dict:
    return next(event for event in events if event["event_id"] == event_id)


def _events_at(engine: EcosystemEngine, *, tick: int, kind: str) -> list[dict]:
    return [
        event
        for event in engine.journal.export()
        if event["tick"] == tick and event["kind"] == kind
    ]


@lru_cache(maxsize=1)
def _cached_parent_config() -> dict:
    return deepcopy(create_resident_parent_fixture().engine.config)


def information_config(*, signal_ttl_ticks: int = TEST_SIGNAL_TTL_TICKS) -> dict:
    parent = deepcopy(_cached_parent_config())
    parent["rules"]["signal_ttl_ticks"] = signal_ttl_ticks
    validate_config(parent)
    contract = build_resident_information_contract(
        resident_parent_contract=parent["resident_parent"]
    )
    return migrate_resident_parent_config_to_information_v14(
        parent,
        resident_information_contract=contract,
    )


def _eligible_visual_sources(
    engine: EcosystemEngine, actor_id: str
) -> list[dict]:
    events = engine.journal.export()
    eligible: list[dict] = []
    for event in events:
        if (
            event["kind"] not in ROOT_ELIGIBLE_SETTLED_KINDS
            or event["scope"] != "world"
            or event["evidence_type"] != "WORLD/SETTLED FACT"
        ):
            continue
        try:
            space_id = source_space_id(event, events)
        except ContractViolation:
            continue
        context = actor_context_before_sequence(
            events, actor_id, event["sequence"]
        )
        if context is not None and (
            context["location_id"], context["space_id"]
        ) == (event["location_id"], space_id):
            eligible.append(event)
    return eligible


@lru_cache(maxsize=1)
def _cached_initial_material() -> tuple[dict, list[dict], dict]:
    config = information_config()
    engine = EcosystemEngine.create(config)
    observation_event_ids_by_actor: dict[str, list[str]] = {}
    source_event_ids_by_actor: dict[str, list[str]] = {}
    for actor_id in sorted(engine.state["actors"]):
        sources = _eligible_visual_sources(engine, actor_id)[:2]
        source_event_ids_by_actor[actor_id] = [
            source["event_id"] for source in sources
        ]
        observation_event_ids_by_actor[actor_id] = [
            engine.record_resident_information_visual_observation(
                observer_actor_id=actor_id,
                source_event_id=source["event_id"],
            )["event_id"]
            for source in sources
        ]
    metadata = {
        "observation_event_ids_by_actor": observation_event_ids_by_actor,
        "source_event_ids_by_actor": source_event_ids_by_actor,
    }
    return deepcopy(config), engine.journal.export(), metadata


def initial_material() -> tuple[dict, list[dict], dict]:
    config, events, metadata = _cached_initial_material()
    return deepcopy(config), deepcopy(events), deepcopy(metadata)


def fresh_initial_engine() -> tuple[EcosystemEngine, dict]:
    config, events, metadata = initial_material()
    return EcosystemEngine.from_events(config, events), metadata


def _construct_full_lineage() -> tuple[dict, list[dict], dict]:
    engine, initial_metadata = fresh_initial_engine()
    observations = initial_metadata["observation_event_ids_by_actor"]
    _seed_joint_relation_evidence(engine)
    _seed_parent_social_evidence(engine)
    _seed_calibration_parent_care_evidence(engine)
    if engine.current_tick != 7:
        raise AssertionError("P1 fixture prerequisite must end at Step 7")

    message_by_signal_id: dict[str, dict] = {}
    receipt_by_route: dict[tuple[str, str, int], dict] = {}
    message_event_ids: list[str] = []
    delivery_event_ids: list[str] = []
    receipt_event_ids: list[str] = []
    relay_event_ids: list[str] = []
    direct_interaction_event_ids: list[str] = []
    signal_event_ids: list[str] = []
    arrival_event_ids: list[str] = []

    for tick in range(8, 18):
        engine.advance(1)
        signals = _events_at(engine, tick=tick, kind="signal_emitted")
        arrivals = _events_at(engine, tick=tick, kind="signal_arrived")
        signal_event_ids.extend(event["event_id"] for event in signals)
        arrival_event_ids.extend(event["event_id"] for event in arrivals)

        for arrival in arrivals:
            message_event = message_by_signal_id.get(
                arrival["payload"]["signal_id"]
            )
            if message_event is None:
                continue
            chain = engine.record_resident_information_delivery_and_receipt(
                message_event_id=message_event["event_id"],
                signal_arrived_event_id=arrival["event_id"],
            )
            delivery = chain["delivery"]
            receipt = chain["receipt"]
            delivery_event_ids.append(delivery["event_id"])
            receipt_event_ids.append(receipt["event_id"])
            route = (
                message_event["actor_id"],
                arrival["payload"]["recipient_actor_id"],
                tick,
            )
            receipt_by_route[route] = receipt
            if not direct_interaction_event_ids:
                direct = engine.record_resident_information_direct_interaction(
                    basis_kind="delivered_and_received_signal",
                    source_event_ids=(
                        delivery["event_id"],
                        receipt["event_id"],
                    ),
                )
                direct_interaction_event_ids.append(direct["event_id"])

        for signal in signals:
            actor_id = signal["actor_id"]
            if tick == 12 and actor_id == "p007":
                prior_receipt = receipt_by_route[("p001", "p007", 11)]
                message = engine.record_resident_information_relay(
                    relay_actor_id=actor_id,
                    prior_receipt_event_id=prior_receipt["event_id"],
                    signal_emitted_event_id=signal["event_id"],
                )
                relay_event_ids.append(message["event_id"])
            elif observations.get(actor_id):
                observation_index = (
                    1
                    if tick in {10, 13}
                    and actor_id in {"p001", "p007"}
                    and len(observations[actor_id]) > 1
                    else 0
                )
                message = engine.record_resident_information_message(
                    sender_actor_id=actor_id,
                    observation_event_id=observations[actor_id][
                        observation_index
                    ],
                    signal_emitted_event_id=signal["event_id"],
                )
            else:
                continue
            message_event_ids.append(message["event_id"])
            message_by_signal_id[signal["payload"]["signal_id"]] = message

    metadata = {
        **initial_metadata,
        "message_event_ids": message_event_ids,
        "delivery_event_ids": delivery_event_ids,
        "receipt_event_ids": receipt_event_ids,
        "relay_event_ids": relay_event_ids,
        "direct_interaction_event_ids": direct_interaction_event_ids,
        "signal_event_ids": signal_event_ids,
        "arrival_event_ids": arrival_event_ids,
    }
    return deepcopy(engine.config), engine.journal.export(), metadata


@lru_cache(maxsize=1)
def _cached_full_lineage() -> tuple[dict, list[dict], dict]:
    return _construct_full_lineage()


def full_lineage_material() -> tuple[dict, list[dict], dict]:
    config, events, metadata = _cached_full_lineage()
    return deepcopy(config), deepcopy(events), deepcopy(metadata)


def fresh_full_lineage_engine() -> tuple[EcosystemEngine, dict]:
    config, events, metadata = full_lineage_material()
    return EcosystemEngine.from_events(config, events), metadata


def information_message_groups(engine: EcosystemEngine) -> list[list[dict]]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for wrapper in engine.state["resident_information"]["messages"].values():
        groups[wrapper["record"]["root_source_id"]].append(wrapper["record"])
    ordered = []
    for records in groups.values():
        ordered.append(
            sorted(records, key=lambda record: record["sent_sequence_u64"])
        )
    return sorted(ordered, key=lambda records: (-len(records), records[0]["root_source_id"]))


class ResidentInformationLineageContractTests(unittest.TestCase):
    def test_v14_is_exact_opt_in_and_v13_remains_isolated(self) -> None:
        config, events, _ = initial_material()
        engine = EcosystemEngine.from_events(config, events)
        self.assertEqual(
            engine.config["schema_version"],
            RESIDENT_INFORMATION_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(
            engine.state["schema_version"],
            RESIDENT_INFORMATION_ECOSYSTEM_STATE_SCHEMA_VERSION,
        )
        self.assertEqual(
            engine.journal.event_schema_version,
            RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION,
        )
        self.assertTrue(
            all(
                event["schema_version"]
                == RESIDENT_INFORMATION_EVENT_SCHEMA_VERSION
                for event in events
            )
        )
        self.assertTrue(
            all(
                value is False
                for value in config["resident_information"][
                    "authorizations"
                ].values()
            )
        )

        parent = create_resident_parent_fixture().engine
        self.assertNotIn("resident_information", parent.state)
        with self.assertRaisesRegex(ContractViolation, "config-v14"):
            parent.resident_information_read_source()
        with self.assertRaisesRegex(ContractViolation, "exact config-v13"):
            migrate_resident_parent_config_to_information_v14(
                config,
                resident_information_contract=config["resident_information"],
            )

    def test_visual_observation_binds_fact_time_age_stage_place_and_root(self) -> None:
        engine, metadata = fresh_initial_engine()
        observation_event = engine.journal.get(
            metadata["observation_event_ids_by_actor"]["p000"][0]
        )
        observation = observation_event["payload"]["observation"]
        fact = observation_event["payload"]["fact_source"]
        source = engine.journal.get(fact["source_event_id"])
        self.assertEqual(observation["observer_actor_id"], "p000")
        self.assertEqual(observation["perception_mode"], "visual_at_source")
        self.assertEqual(observation["observed_tick"], source["tick"])
        self.assertEqual(observation["location_id"], source["location_id"])
        self.assertEqual(observation["life_stage"], "dependent")
        self.assertIsInstance(observation["age_ticks_u64"], int)
        self.assertEqual(observation["fact_source_id"], fact["fact_source_id"])
        self.assertEqual(observation["root_source_id"], fact["root_source_id"])
        self.assertEqual(observation["direct_source_event_id"], source["event_id"])
        self.assertEqual(
            observation["perception_evidence_event_ids"],
            [observation["context_event_id"], source["event_id"]],
        )

    def test_missing_perception_stays_missing_and_later_colocation_cannot_backfill(self) -> None:
        config = information_config()
        engine = EcosystemEngine.create(config)
        source = _eligible_visual_sources(engine, "p000")[0]
        self.assertEqual(engine.state["resident_information"]["observations"], {})
        engine.advance(1)
        before_state = sha256_json(engine.state)
        before_journal = engine.journal.digest()
        with self.assertRaisesRegex(ContractViolation, "fact's own tick"):
            engine.record_resident_information_visual_observation(
                observer_actor_id="p000",
                source_event_id=source["event_id"],
            )
        self.assertEqual(engine.state["resident_information"]["observations"], {})
        self.assertEqual(sha256_json(engine.state), before_state)
        self.assertEqual(engine.journal.digest(), before_journal)

    def test_unknown_claim_old_version_and_arbitrary_text_cannot_be_fact_roots(self) -> None:
        config = information_config()
        engine = EcosystemEngine.create(config)
        before_state = sha256_json(engine.state)
        before_journal = engine.journal.digest()
        with self.assertRaisesRegex(ContractViolation, "unknown event"):
            engine.record_resident_information_visual_observation(
                observer_actor_id="p000", source_event_id="event:forged-text"
            )
        with self.assertRaisesRegex(ContractViolation, "allowlisted"):
            build_fact_source_record(
                engine.journal.export()[0],
                space_id=None,
            )
        old_parent = create_resident_parent_fixture().engine
        old_source = next(
            event
            for event in old_parent.journal.export()
            if event["kind"] == "physical_object_seeded"
        )
        with self.assertRaisesRegex(ContractViolation, "event-v12"):
            build_fact_source_record(old_source, space_id=None)
        self.assertEqual(sha256_json(engine.state), before_state)
        self.assertEqual(engine.journal.digest(), before_journal)

    def test_direct_interaction_rejects_relation_labels_and_accepts_delivery_receipt(self) -> None:
        engine, metadata = fresh_full_lineage_engine()
        before_state = sha256_json(engine.state)
        with self.assertRaisesRegex(ContractViolation, "basis is invalid"):
            engine.record_resident_information_direct_interaction(
                basis_kind="relation_label",
                source_event_ids=(metadata["receipt_event_ids"][0],),
            )
        self.assertEqual(sha256_json(engine.state), before_state)

        direct_event = engine.journal.get(
            metadata["direct_interaction_event_ids"][0]
        )
        evidence = direct_event["payload"]["evidence"]
        self.assertEqual(evidence["basis_kind"], "delivered_and_received_signal")
        self.assertEqual(len(evidence["source_event_ids"]), 2)
        self.assertEqual(len(evidence["party_actor_ids"]), 2)
        self.assertEqual(
            evidence["source_commitment_sha256"],
            sha256_json(
                [
                    engine.journal.get(event_id)
                    for event_id in evidence["source_event_ids"]
                ]
            ),
        )


if __name__ == "__main__":
    unittest.main()
