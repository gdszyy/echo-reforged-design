"""Versioned signal identity checks for same-step World Step emissions."""

from __future__ import annotations

import unittest

from mcsk_ecosystem.canonical import sha256_json
from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.model import default_config


TICK = 7
TRACE_TOKENS = ["hello", "world"]


def identity_material(*, sender_actor_id: str | None = None) -> dict[str, object]:
    material: dict[str, object] = {
        "tick": TICK,
        "operation_domain": "physical_expression",
        "physical_form": "spoken-words",
        "trace_tokens": TRACE_TOKENS,
        "target_actor_id": None,
        "location_id": "settlement",
        "space_id": None,
    }
    if sender_actor_id is not None:
        material["identity_version"] = "sender-bound-v2"
        material["sender_actor_id"] = sender_actor_id
    return material


def signal_id(*, version: str, sender_actor_id: str) -> str:
    if version == "legacy":
        return f"signal:{TICK}:{sha256_json(identity_material())[:16]}"
    if version == "v2":
        material = identity_material(sender_actor_id=sender_actor_id)
        return f"signal-v2:{TICK}:{sha256_json(material)[:16]}"
    raise AssertionError(f"unsupported test signal version: {version}")


def signal_event(*, sender_actor_id: str, supplied_signal_id: object) -> dict[str, object]:
    semantic = {
        "operation_domain": "physical_expression",
        "physical_form": "spoken-words",
        "trace_tokens": TRACE_TOKENS,
    }
    return {
        "event_id": f"test-signal:{sender_actor_id}:{supplied_signal_id}",
        "tick": TICK,
        "actor_id": sender_actor_id,
        "location_id": "settlement",
        "payload": {
            "signal_id": supplied_signal_id,
            "sender_actor_id": sender_actor_id,
            "recipient_actor_id": None,
            "operation_domain": semantic["operation_domain"],
            "physical_form": semantic["physical_form"],
            "semantic_payload_sha256": sha256_json(semantic),
            "trace_tokens": list(TRACE_TOKENS),
            "source_identity_visible": True,
            "emitted_tick": TICK,
            "expires_tick": TICK + 10,
            "location_id": "settlement",
            "space_id": None,
        },
    }


class WorldStepSignalIdentityTests(unittest.TestCase):
    def engine(self) -> EcosystemEngine:
        return EcosystemEngine.create(default_config(seed=101, actor_count=3))

    def apply_signal(
        self,
        engine: EcosystemEngine,
        *,
        sender_actor_id: str,
        supplied_signal_id: object,
    ) -> None:
        engine.reducer._apply_signal_emitted(  # noqa: SLF001 - focused reducer contract test
            signal_event(
                sender_actor_id=sender_actor_id,
                supplied_signal_id=supplied_signal_id,
            )
        )

    def test_legacy_identity_formula_remains_byte_exact(self) -> None:
        engine = self.engine()
        legacy_id = signal_id(version="legacy", sender_actor_id="p000")

        self.assertEqual(legacy_id, "signal:7:d78bb7399fafbaac")
        self.apply_signal(
            engine,
            sender_actor_id="p000",
            supplied_signal_id=legacy_id,
        )

        self.assertIn(legacy_id, engine.reducer.state["signals"])

    def test_v2_identity_includes_sender_and_allows_same_content_same_step(self) -> None:
        engine = self.engine()
        p000_id = signal_id(version="v2", sender_actor_id="p000")
        p001_id = signal_id(version="v2", sender_actor_id="p001")

        self.assertEqual(p000_id, "signal-v2:7:87a489f355f15be9")
        self.assertEqual(p001_id, "signal-v2:7:314563647d8f9363")
        self.assertNotEqual(p000_id, p001_id)

        self.apply_signal(
            engine,
            sender_actor_id="p000",
            supplied_signal_id=p000_id,
        )
        self.apply_signal(
            engine,
            sender_actor_id="p001",
            supplied_signal_id=p001_id,
        )

        self.assertEqual(
            set(engine.reducer.state["signals"]),
            {p000_id, p001_id},
        )

    def test_v2_rejects_identity_that_omits_or_uses_another_sender(self) -> None:
        for invalid_id in (
            f"signal-v2:{TICK}:{sha256_json(identity_material())[:16]}",
            signal_id(version="v2", sender_actor_id="p001"),
        ):
            with self.subTest(invalid_id=invalid_id):
                engine = self.engine()
                with self.assertRaisesRegex(
                    ContractViolation,
                    "signal identity is not deterministic",
                ):
                    self.apply_signal(
                        engine,
                        sender_actor_id="p000",
                        supplied_signal_id=invalid_id,
                    )

    def test_unknown_or_non_string_identity_prefix_is_rejected(self) -> None:
        for invalid_id in (
            "signal-v3:7:9bc1523456a02b26",
            "broadcast:7:9bc1523456a02b26",
        ):
            with self.subTest(invalid_id=invalid_id):
                engine = self.engine()
                with self.assertRaisesRegex(
                    ContractViolation,
                    "unsupported signal identity prefix",
                ):
                    self.apply_signal(
                        engine,
                        sender_actor_id="p000",
                        supplied_signal_id=invalid_id,
                    )

        engine = self.engine()
        with self.assertRaisesRegex(
            ContractViolation,
            "signal identity must be a string",
        ):
            self.apply_signal(
                engine,
                sender_actor_id="p000",
                supplied_signal_id=7,
            )


if __name__ == "__main__":
    unittest.main()
