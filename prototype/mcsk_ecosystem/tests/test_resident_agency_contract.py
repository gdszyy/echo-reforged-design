from __future__ import annotations

from copy import deepcopy
import unittest

from mcsk_ecosystem.engine import EcosystemEngine
from mcsk_ecosystem.errors import ContractViolation
from mcsk_ecosystem.resident_agency import (
    RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
    RESIDENT_AGENCY_ECOSYSTEM_STATE_SCHEMA_VERSION,
    RESIDENT_AGENCY_EVENT_SCHEMA_VERSION,
    resolve_resident_agency_pack,
)
from mcsk_ecosystem.resident_agency_fixture import (
    CALIBRATION_FIXTURE_ID,
    CALIBRATION_SEED,
    HOLDOUT_FIXTURE_ID,
    HOLDOUT_SEED,
    create_resident_agency_fixture,
)
from mcsk_ecosystem.resident_body import CALIBRATION_MODE, HOLDOUT_MODE


class ResidentAgencyContractTests(unittest.TestCase):
    def test_calibration_and_holdout_are_exact_isolated_v7_runs(self) -> None:
        calibration = create_resident_agency_fixture(mode=CALIBRATION_MODE)
        self.assertEqual(
            calibration.engine.config["schema_version"],
            RESIDENT_AGENCY_CONFIG_SCHEMA_VERSION,
        )
        self.assertEqual(
            calibration.engine.state["schema_version"],
            RESIDENT_AGENCY_ECOSYSTEM_STATE_SCHEMA_VERSION,
        )
        self.assertEqual(
            calibration.engine.journal.event_schema_version,
            RESIDENT_AGENCY_EVENT_SCHEMA_VERSION,
        )
        calibration_execution = calibration.engine.config["resident_agency"][
            "execution"
        ]
        self.assertEqual(
            (calibration_execution["fixture_set_id"], calibration_execution["seed"]),
            (CALIBRATION_FIXTURE_ID, CALIBRATION_SEED),
        )
        for contract_name in ("resident_body", "resident_ecology", "resident_agency"):
            contract = calibration.engine.config[contract_name]
            packs = contract["parameter_registry"]["packs"]
            by_status = {pack["status"]: pack for pack in packs}
            self.assertEqual(
                set(by_status),
                {"CALIBRATION_ONLY", "PROPOSED_FOR_HOLDOUT"},
            )
            calibration_pack = by_status["CALIBRATION_ONLY"]
            sealed_holdout = by_status["PROPOSED_FOR_HOLDOUT"]
            self.assertEqual(
                calibration_pack["preregistration"]["fixture_set_id"],
                CALIBRATION_FIXTURE_ID,
            )
            self.assertEqual(
                calibration_pack["preregistration"]["seeds"], [CALIBRATION_SEED]
            )
            self.assertEqual(
                sealed_holdout["preregistration"]["fixture_set_id"],
                HOLDOUT_FIXTURE_ID,
            )
            self.assertEqual(
                sealed_holdout["preregistration"]["seeds"], [HOLDOUT_SEED]
            )
            self.assertNotEqual(
                calibration_pack["content_sha256"],
                sealed_holdout["content_sha256"],
            )
            self.assertRegex(sealed_holdout["content_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(
                calibration_execution["pack_ref"]
                if contract_name == "resident_agency"
                else contract["execution"]["pack_ref"],
                {
                    field: calibration_pack[field]
                    for field in ("pack_id", "pack_version", "packet_id")
                },
            )
        self.assertEqual(
            {
                actor_id: calibration.engine.config["civilization"][
                    "actor_spaces"
                ].get(actor_id)
                for actor_id in ("p000", "p007")
            },
            {
                "p000": "space:cedar-house",
                "p007": "space:cedar-house",
            },
        )
        with self.assertRaisesRegex(
            ContractViolation, "holdout fixture requires explicit authorization"
        ):
            create_resident_agency_fixture(mode=HOLDOUT_MODE)

    def test_missing_pack_extra_field_and_hash_drift_fail_before_root(self) -> None:
        fixture = create_resident_agency_fixture()
        valid = fixture.engine.config
        mutations = []

        missing = deepcopy(valid)
        missing["resident_agency"]["parameter_registry"]["packs"] = []
        mutations.append(missing)

        extra = deepcopy(valid)
        extra["resident_agency"]["unexpected"] = True
        mutations.append(extra)

        drift = deepcopy(valid)
        selected = resolve_resident_agency_pack(drift["resident_agency"])
        selected_id = selected["pack_id"]
        for pack in drift["resident_agency"]["parameter_registry"]["packs"]:
            if pack["pack_id"] == selected_id:
                pack["values"]["candidate_limit_u64"] += 1
        mutations.append(drift)

        for config in mutations:
            with self.subTest(kind=list(config)[-1]):
                with self.assertRaises(ContractViolation):
                    EcosystemEngine.create(config)

    def test_root_records_all_three_responsibility_contracts(self) -> None:
        fixture = create_resident_agency_fixture()
        root = fixture.engine.journal.export()[0]
        self.assertEqual(root["kind"], "world_initialized")
        self.assertEqual(
            set(root["payload"]),
            {
                "config_hash",
                "rules_hash",
                "actors",
                "locations",
                "accounts",
                "objects",
                "spaces",
                "actor_spaces",
                "runtime_mode",
                "resident_body",
                "resident_ecology",
                "resident_agency",
            },
        )
        self.assertEqual(
            root["payload"]["resident_agency"]["execution"]["seed"],
            fixture.engine.config["seed"],
        )


if __name__ == "__main__":
    unittest.main()
