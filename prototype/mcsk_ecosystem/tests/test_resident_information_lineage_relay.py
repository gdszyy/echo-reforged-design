"""Goal 1/P1 delivery, hearing, relay, and source-root counterfactuals."""

from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation, ReplayViolation
from mcsk_ecosystem.model import default_world_step_config
from mcsk_ecosystem.resident_information import (
    EVENT_MESSAGE_RELAYED,
    actor_context_before_sequence,
    stable_record_id,
    validate_delivery_record,
)

if __package__:
    from .test_resident_information_lineage_contract import (
        _construct_full_lineage,
        _event_by_id,
        fresh_full_lineage_engine,
        full_lineage_material,
        information_message_groups,
    )
else:
    from test_resident_information_lineage_contract import (
        _construct_full_lineage,
        _event_by_id,
        fresh_full_lineage_engine,
        full_lineage_material,
        information_message_groups,
    )


@lru_cache(maxsize=1)
def _broadcast_channel_events() -> list[dict]:
    config = default_world_step_config(seed=225)
    for field in (
        "capable_actor_food",
        "dependent_actor_food",
        "field_food",
        "outpost_environment_food",
        "settlement_store_food",
        "outpost_store_food",
    ):
        config["initial_stocks"][field] = 0
    config["initial_stocks"]["mine_ore"] = 0
    config["rules"]["consume_interval_ticks"] = 1
    engine = EcosystemEngine.create(config)
    engine.advance(2)
    return engine.journal.export()


def _message_event_for_tick(engine: EcosystemEngine, tick: int, actor_id: str) -> dict:
    return next(
        event
        for event in engine.journal.export()
        if event["kind"]
        in {"resident_information_message_published", EVENT_MESSAGE_RELAYED}
        and event["tick"] == tick
        and event["actor_id"] == actor_id
    )


def _receipt_event_for(
    engine: EcosystemEngine, *, recipient_actor_id: str, received_tick: int
) -> dict:
    return next(
        event
        for event in engine.journal.export()
        if event["kind"] == "resident_information_receipt_recorded"
        and event["actor_id"] == recipient_actor_id
        and event["tick"] == received_tick
    )


class ResidentInformationLineageRelayTests(unittest.TestCase):
    def test_one_send_supports_per_recipient_fanout_without_new_action_or_root(self) -> None:
        channel_events = _broadcast_channel_events()
        fanout_signal, arrivals = max(
            (
                (
                    signal,
                    [
                        event
                        for event in channel_events
                        if event["kind"] == "signal_arrived"
                        and event["payload"]["signal_id"]
                        == signal["payload"]["signal_id"]
                    ],
                )
                for signal in channel_events
                if signal["kind"] == "signal_emitted"
            ),
            key=lambda item: len(item[1]),
        )
        self.assertIsNone(fanout_signal["payload"]["recipient_actor_id"])
        self.assertGreaterEqual(len(arrivals), 2)
        self.assertTrue(
            all(
                event["parent_event_ids"] == [fanout_signal["event_id"]]
                and event["tick"] == fanout_signal["tick"] + 1
                for event in arrivals
            )
        )
        action_parent_ids = [
            event_id
            for event_id in fanout_signal["parent_event_ids"]
            if _event_by_id(channel_events, event_id)["kind"]
            == "action_settled"
        ]
        self.assertEqual(len(action_parent_ids), 1)

        engine, _ = fresh_full_lineage_engine()
        message_event = _message_event_for_tick(engine, 8, "p007")
        message = message_event["payload"]["message"]
        actual_delivery = next(
            wrapper["record"]
            for wrapper in engine.state["resident_information"][
                "deliveries"
            ].values()
            if wrapper["record"]["message_id"] == message["message_id"]
        )
        fanout_records = []
        for recipient_actor_id in (
            event["payload"]["recipient_actor_id"] for event in arrivals
        ):
            delivery = deepcopy(actual_delivery)
            delivery["delivery_id"] = stable_record_id(
                "delivery",
                {
                    "message_id": message["message_id"],
                    "recipient_actor_id": recipient_actor_id,
                },
            )
            delivery["recipient_actor_id"] = recipient_actor_id
            delivery["signal_arrived_event_id"] = (
                f"arrival:{message['message_id']}:{recipient_actor_id}"
            )
            validate_delivery_record(delivery)
            fanout_records.append(delivery)
        self.assertEqual(
            len({item["delivery_id"] for item in fanout_records}),
            len(arrivals),
        )
        self.assertEqual(
            {item["root_source_id"] for item in fanout_records},
            {message["root_source_id"]},
        )
        self.assertTrue(all(item["passive"] for item in fanout_records))
        self.assertTrue(
            all(item["major_action_count_delta_u64"] == 0 for item in fanout_records)
        )
        self.assertEqual(
            sum(
                event["kind"] == "action_settled"
                and event["event_id"] == message["settled_action_event_id"]
                for event in engine.journal.export()
            ),
            1,
        )
        self.assertEqual(
            sum(
                wrapper["record"]["signal_emitted_event_id"]
                == message["signal_emitted_event_id"]
                for wrapper in engine.state["resident_information"][
                    "messages"
                ].values()
            ),
            1,
        )

    def test_colocation_without_that_residents_arrival_produces_no_hearing(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        events = engine.journal.export()
        message_event = _message_event_for_tick(engine, 8, "p007")
        message = message_event["payload"]["message"]
        signal = engine.journal.get(message["signal_emitted_event_id"])
        p005_context = actor_context_before_sequence(
            events, "p005", signal["sequence"]
        )
        self.assertIsNotNone(p005_context)
        assert p005_context is not None
        self.assertEqual(p005_context["location_id"], message["location_id"])
        self.assertFalse(
            any(
                wrapper["record"]["message_id"] == message["message_id"]
                and wrapper["record"]["recipient_actor_id"] == "p005"
                for wrapper in engine.state["resident_information"][
                    "receipts"
                ].values()
            )
        )

    def test_exact_arrival_creates_passive_delivery_and_only_that_residents_receipt(self) -> None:
        engine, _ = fresh_full_lineage_engine()
        delivery = next(
            wrapper["record"]
            for wrapper in engine.state["resident_information"][
                "deliveries"
            ].values()
            if wrapper["record"]["delivered_tick"] == 9
        )
        receipt = next(
            wrapper["record"]
            for wrapper in engine.state["resident_information"]["receipts"].values()
            if wrapper["record"]["delivery_id"] == delivery["delivery_id"]
        )
        self.assertEqual(delivery["recipient_actor_id"], "p006")
        self.assertEqual(receipt["recipient_actor_id"], "p006")
        self.assertEqual(receipt["perception_mode"], "heard_by_explicit_delivery")
        self.assertEqual(receipt["direct_source_event_id"], next(
            wrapper["event_id"]
            for wrapper in engine.state["resident_information"]["deliveries"].values()
            if wrapper["record"]["delivery_id"] == delivery["delivery_id"]
        ))
        self.assertTrue(delivery["passive"] and receipt["passive"])
        self.assertEqual(delivery["major_action_count_delta_u64"], 0)
        self.assertEqual(receipt["major_action_count_delta_u64"], 0)

    def test_cross_message_or_cross_location_direct_delivery_is_rejected(self) -> None:
        channel_events = _broadcast_channel_events()
        mine_signal = next(
            event
            for event in channel_events
            if event["kind"] == "signal_emitted"
            and event["location_id"] == "mine"
        )
        self.assertFalse(
            any(
                event["kind"] == "signal_arrived"
                and event["payload"]["signal_id"]
                == mine_signal["payload"]["signal_id"]
                and event["location_id"] != mine_signal["location_id"]
                for event in channel_events
            )
        )
        self.assertFalse(
            any(
                event["kind"] == "signal_arrived"
                and event["payload"]["signal_id"]
                == mine_signal["payload"]["signal_id"]
                for event in channel_events
            )
        )

        engine, metadata = fresh_full_lineage_engine()
        message_event = _message_event_for_tick(engine, 8, "p007")
        wrong_arrival = next(
            engine.journal.get(event_id)
            for event_id in metadata["arrival_event_ids"]
            if engine.journal.get(event_id)["payload"]["signal_id"]
            != message_event["payload"]["message"]["signal_emitted_event_id"]
            and engine.journal.get(event_id)["payload"]["signal_id"]
            != engine.journal.get(
                message_event["payload"]["message"]["signal_emitted_event_id"]
            )["payload"]["signal_id"]
        )
        before = (sha256_json(engine.state), engine.journal.digest())
        with self.assertRaisesRegex(ContractViolation, "does not belong"):
            engine.record_resident_information_delivery(
                message_event_id=message_event["event_id"],
                signal_arrived_event_id=wrong_arrival["event_id"],
            )
        self.assertEqual((sha256_json(engine.state), engine.journal.digest()), before)

    def test_relay_without_a_retained_prior_receipt_is_rejected(self) -> None:
        engine, metadata = fresh_full_lineage_engine()
        signal = next(
            engine.journal.get(event_id)
            for event_id in metadata["signal_event_ids"]
            if engine.journal.get(event_id)["tick"] == 12
            and engine.journal.get(event_id)["actor_id"] == "p007"
        )
        before = (sha256_json(engine.state), engine.journal.digest())
        with self.assertRaisesRegex(ContractViolation, "retained prior Receipt"):
            engine.record_resident_information_relay(
                relay_actor_id="p007",
                prior_receipt_event_id=metadata["delivery_event_ids"][0],
                signal_emitted_event_id=signal["event_id"],
            )
        self.assertEqual((sha256_json(engine.state), engine.journal.digest()), before)

    def test_relay_send_must_be_strictly_after_the_actual_receipt(self) -> None:
        engine, metadata = fresh_full_lineage_engine()
        receipt = _receipt_event_for(
            engine, recipient_actor_id="p007", received_tick=11
        )
        earlier_signal = next(
            engine.journal.get(event_id)
            for event_id in metadata["signal_event_ids"]
            if engine.journal.get(event_id)["tick"] == 10
            and engine.journal.get(event_id)["actor_id"] == "p007"
        )
        with self.assertRaisesRegex(ContractViolation, "after its prior Receipt"):
            engine.record_resident_information_relay(
                relay_actor_id="p007",
                prior_receipt_event_id=receipt["event_id"],
                signal_emitted_event_id=earlier_signal["event_id"],
            )

    def test_successful_relay_preserves_ordered_hops_original_message_and_root(self) -> None:
        engine, metadata = fresh_full_lineage_engine()
        relay_event = engine.journal.get(metadata["relay_event_ids"][0])
        relay = relay_event["payload"]["relay"]
        message = relay_event["payload"]["message"]
        self.assertEqual(relay["actor_path"], ["p001", "p007"])
        self.assertEqual(relay["relay_hop_u64"], 1)
        self.assertEqual(relay["root_source_id"], message["root_source_id"])
        self.assertEqual(relay["original_message_id"], message["original_message_id"])
        self.assertEqual(len(relay["hop_chain"]), 1)
        downstream = next(
            wrapper
            for wrapper in engine.state["resident_information"]["receipts"].values()
            if wrapper["record"]["message_id"] == message["message_id"]
        )
        self.assertEqual(len(downstream["hop_chain"]), 2)
        self.assertEqual(
            [item["hop_u64"] for item in downstream["hop_chain"]], [1, 2]
        )
        same_root_copies = information_message_groups(engine)[0]
        self.assertGreater(len(same_root_copies), 1)
        self.assertEqual(
            len({record["root_source_id"] for record in same_root_copies}), 1
        )

    def test_deleting_the_intermediate_receipt_breaks_replay(self) -> None:
        config, events, metadata = full_lineage_material()
        relay = _event_by_id(events, metadata["relay_event_ids"][0])
        prior_receipt_id = relay["payload"]["relay"]["prior_receipt_event_id"]
        damaged = [
            event for event in events if event["event_id"] != prior_receipt_id
        ]
        with self.assertRaises((ContractViolation, ReplayViolation)):
            EcosystemEngine.from_events(config, damaged)

    def test_resetting_the_root_or_forming_an_actor_cycle_is_rejected(self) -> None:
        config, events, metadata = full_lineage_material()
        relay = _event_by_id(events, metadata["relay_event_ids"][0])
        prefix = events[: relay["sequence"]]
        engine = EcosystemEngine.from_events(config, prefix)
        payload = deepcopy(relay["payload"])
        other_root = next(
            group[0]["root_source_id"]
            for group in information_message_groups(
                EcosystemEngine.from_events(config, events)
            )
            if group[0]["root_source_id"]
            != payload["message"]["root_source_id"]
        )
        payload["message"]["root_source_id"] = other_root
        payload["relay"]["root_source_id"] = other_root
        before = (sha256_json(engine.state), engine.journal.digest())
        with self.assertRaisesRegex(
            ContractViolation, "root|source|ordered receipt/message chain"
        ):
            engine._commit(
                tick=relay["tick"],
                phase=relay["phase"],
                kind=relay["kind"],
                actor_id=relay["actor_id"],
                scope=relay["scope"],
                parents=relay["parent_event_ids"],
                payload=payload,
                location_id=relay["location_id"],
            )
        self.assertEqual((sha256_json(engine.state), engine.journal.digest()), before)

        complete = EcosystemEngine.from_events(config, events)
        original_relay = relay["payload"]["relay"]
        predecessor = deepcopy(
            complete.state["resident_information"]["messages"]
            [original_relay["predecessor_message_id"]]["record"]
        )
        predecessor["actor_path"].append(original_relay["relay_actor_id"])
        signal = complete.journal.get(original_relay["new_send_event_id"])
        settlement = complete.journal.get(
            original_relay["settled_action_event_id"]
        )
        fact = relay["payload"]["fact_source"]
        with self.assertRaisesRegex(ContractViolation, "cycle"):
            EcosystemEngine._build_information_message_record(
                sender_actor_id=original_relay["relay_actor_id"],
                signal=signal,
                settlement=settlement,
                fact=fact,
                direct_source_event_id=original_relay[
                    "prior_receipt_event_id"
                ],
                predecessor=predecessor,
            )

    def test_same_inputs_regenerate_identical_events_state_and_hashes(self) -> None:
        expected_config, expected_events, expected_metadata = full_lineage_material()
        actual_config, actual_events, actual_metadata = _construct_full_lineage()
        self.assertEqual(actual_config, expected_config)
        self.assertEqual(actual_events, expected_events)
        self.assertEqual(actual_metadata, expected_metadata)
        left = EcosystemEngine.from_events(expected_config, expected_events)
        right = EcosystemEngine.from_events(actual_config, actual_events)
        self.assertEqual(left.journal.canonical_bytes(), right.journal.canonical_bytes())
        self.assertEqual(left.state, right.state)
        self.assertEqual(left.reducer.snapshot_hash(), right.reducer.snapshot_hash())


if __name__ == "__main__":
    unittest.main()
