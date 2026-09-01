from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest


APP_ROOT = Path(__file__).resolve().parents[1]
BUILDER_PATH = APP_ROOT / "scripts" / "build_owner_acceptance_offline.py"
PROTECTED_PATH = APP_ROOT / "OWNER_ACCEPTANCE_PLAYGROUND_OFFLINE.html"
PREVIEW_PATH = APP_ROOT / "OWNER_ACCEPTANCE_DIAGNOSTICS_PREVIEW_20260807.html"
NODE = shutil.which("node")

SPEC = importlib.util.spec_from_file_location("owner_diagnostics_builder", BUILDER_PATH)
assert SPEC is not None and SPEC.loader is not None
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


def action_event(
    sequence: int,
    tick: int,
    signature: str,
    *,
    status: str = "COMPLETED",
    reason: str = "physical-preconditions-met",
) -> dict:
    return {
        "event_id": f"e{sequence:04d}:action",
        "sequence": sequence,
        "tick": tick,
        "kind": "action_settled",
        "actor_id": "p005",
        "scope": "world",
        "owner_actor_id": None,
        "parent_event_ids": [],
        "payload": {
            "candidate_signature": signature,
            "operation": "remain",
            "status": status,
            "reason": reason,
            "physical_commitment": {"operation": "remain", "target_actor_id": "p005"},
        },
    }


class OwnerDiagnosticClassifierTests(unittest.TestCase):
    def assert_exact_alert(self, alert: dict, kind: str) -> None:
        self.assertEqual(set(alert), builder.ALERT_FIELDS)
        self.assertEqual(alert["kind"], kind)
        self.assertTrue(alert["diagnostic_id"].startswith(f"diagnostic:{kind}:"))

    def test_repeated_action_positive_and_nearby_negative(self) -> None:
        rows = [action_event(1, 1, "remain:observe"), action_event(2, 2, "remain:observe")]
        alert = builder.classify_repeated_action(
            actor_id="p005", alive=True, settlements=rows
        )
        self.assertIsNotNone(alert)
        self.assert_exact_alert(alert, "repeated_action")
        self.assertEqual(alert["count"], 2)
        self.assertIsNone(
            builder.classify_repeated_action(
                actor_id="p005",
                alive=True,
                settlements=[rows[0], action_event(2, 2, "consume:water")],
            )
        )

    def test_consecutive_failure_positive_boundary_and_nearby_negative(self) -> None:
        first = action_event(
            1,
            1,
            "m7a:seize:one",
            status="REJECTED",
            reason="source-resource-insufficient",
        )
        observation = {
            "event_id": "e0002:observation",
            "sequence": 2,
            "tick": 2,
            "kind": "observation_recorded",
            "actor_id": "p005",
            "scope": "private",
            "owner_actor_id": "p005",
            "parent_event_ids": [],
            "payload": {"no_inventory_payload": True},
        }
        second = action_event(
            3,
            3,
            "m7a:seize:one",
            status="REJECTED",
            reason="source-resource-insufficient",
        )
        alert = builder.classify_consecutive_settle_failure(
            actor_id="p005",
            settlements=[first, second],
            events=[first, observation, second],
        )
        self.assertIsNotNone(alert)
        self.assert_exact_alert(alert, "consecutive_settle_failure")
        self.assertEqual(
            alert["details"]["ordinary_new_evidence_boundary_facts"][0]["event_id"],
            observation["event_id"],
        )
        self.assertFalse(alert["details"]["target_private_inventory_read"])
        self.assertIsNone(
            builder.classify_consecutive_settle_failure(
                actor_id="p005",
                settlements=[first, action_event(3, 3, "m7a:seize:one")],
                events=[first, observation],
            )
        )

    def _held_arguments(self) -> dict:
        return {
            "actor_id": "p000",
            "alive": True,
            "actor_account_id": "acct:p000",
            "active_goals": [
                {
                    "goal_id": "goal:p000:hydration",
                    "domain": "hydration",
                    "status": "active",
                    "horizon_or_deadline": {"estimated_time_to_harm": 3},
                    "originating_need_event_id": "need:event",
                }
            ],
            "balances": {"water": 1},
            "resources_by_domain": {"hydration": ["water"]},
            "knowledge_items": [],
            "generated_event": None,
            "settlement_event": action_event(4, 4, "remain:observe"),
            "selected_pack_content_sha256": "a" * 64,
            "supporting_event_ids": ["need:event"],
            "step": 4,
        }

    def test_held_resource_unused_positive_and_nearby_negative(self) -> None:
        arguments = self._held_arguments()
        arguments["knowledge_items"] = [
            {
                "knowledge_id": "drink",
                "physical_spec": {
                    "operation": "consume_resource",
                    "resource": "water",
                    "source_account_id": "acct:p000",
                },
            }
        ]
        alerts = builder.classify_held_resource_symptoms(**arguments)
        self.assertEqual([row["kind"] for row in alerts], ["held_resource_unused"])
        self.assert_exact_alert(alerts[0], "held_resource_unused")
        consumed = action_event(4, 4, "consume:water")
        consumed["payload"]["physical_commitment"] = {
            "operation": "consume_resource",
            "resource": "water",
            "source_account_id": "acct:p000",
        }
        arguments["settlement_event"] = consumed
        self.assertEqual(builder.classify_held_resource_symptoms(**arguments), [])

    def test_missing_affordance_positive_and_nearby_negative(self) -> None:
        arguments = self._held_arguments()
        alerts = builder.classify_held_resource_symptoms(**arguments)
        missing = next(row for row in alerts if row["kind"] == "missing_affordance")
        self.assert_exact_alert(missing, "missing_affordance")
        arguments["knowledge_items"] = [
            {
                "knowledge_id": "drink",
                "physical_spec": {
                    "operation": "consume_resource",
                    "resource": "water",
                    "source_account_id": "acct:p000",
                },
            }
        ]
        alerts = builder.classify_held_resource_symptoms(**arguments)
        self.assertNotIn("missing_affordance", {row["kind"] for row in alerts})

    def test_urgent_goal_paused_positive_and_nearby_negative(self) -> None:
        need = {
            "signal_id": "need:p004:hydration",
            "domain": "hydration",
            "estimated_time_to_harm": 3,
            "source_event_ids": ["need:event"],
        }
        paused = {
            "goal_id": "goal:p004:hydration",
            "domain": "hydration",
            "status": "paused",
            "transition_reason": "competing_need_deferred",
        }
        alerts = builder.classify_urgent_goal_paused(
            actor_id="p004",
            alive=True,
            needs=[need],
            goals=[paused],
            emergency_horizon_ticks=3,
            step=10,
            supporting_event_ids=["goal:event"],
        )
        self.assertEqual(len(alerts), 1)
        self.assert_exact_alert(alerts[0], "urgent_goal_paused")
        active = {**paused, "status": "active"}
        self.assertEqual(
            builder.classify_urgent_goal_paused(
                actor_id="p004",
                alive=True,
                needs=[need],
                goals=[active],
                emergency_horizon_ticks=3,
                step=10,
                supporting_event_ids=[],
            ),
            [],
        )

    def test_ledger_imbalance_positive_and_nearby_negative(self) -> None:
        alert, summary = builder.classify_ledger_imbalance(
            initial_totals={"water": 10, "food": 5},
            current_totals={"water": 11, "food": 5},
            step=5,
            evidence_event_ids=["world", "head"],
        )
        self.assertIsNotNone(alert)
        self.assert_exact_alert(alert, "ledger_imbalance")
        self.assertEqual(summary["max_abs_residual"], 1)
        clear, summary = builder.classify_ledger_imbalance(
            initial_totals={"water": 10},
            current_totals={"water": 10},
            step=5,
            evidence_event_ids=[],
        )
        self.assertIsNone(clear)
        self.assertEqual(summary["max_abs_residual"], 0)

    def test_death_chain_positive_and_nearby_negative(self) -> None:
        root = {
            "event_id": "root",
            "sequence": 0,
            "tick": 0,
            "kind": "world_initialized",
            "scope": "world",
            "owner_actor_id": None,
            "parent_event_ids": [],
            "payload": {},
        }
        time = {**root, "event_id": "time", "sequence": 1, "tick": 4, "kind": "time_advanced"}
        transition = {
            **root,
            "event_id": "transition",
            "sequence": 2,
            "tick": 4,
            "kind": "resident_body_state_changed",
            "actor_id": "p004",
            "parent_event_ids": ["time", "root"],
            "payload": {
                "before_channels": {"hydration_u64": 1},
                "after_channels": {"hydration_u64": 0},
                "causes": [{"event_id": "time"}],
            },
        }
        death = {
            **root,
            "event_id": "death",
            "sequence": 3,
            "tick": 4,
            "kind": "actor_died",
            "actor_id": "p004",
            "parent_event_ids": ["time", "transition", "root"],
            "payload": {
                "actor_id": "p004",
                "reason": "hydration-depletion",
                "direct_cause": "hydration-depletion",
                "body_transition_event_id": "transition",
            },
        }
        alerts = builder.classify_death_chains_at_step(
            events=[root, time, transition, death], step=4
        )
        self.assertEqual(len(alerts), 1)
        self.assert_exact_alert(alerts[0], "death_chain")
        self.assertEqual(alerts[0]["details"]["body_transition"]["event_id"], "transition")
        self.assertEqual(
            builder.classify_death_chains_at_step(
                events=[root, time, transition, death], step=3
            ),
            [],
        )


class OwnerDiagnosticPreviewArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = PREVIEW_PATH.read_text(encoding="utf-8")
        match = re.search(
            r"/\* OWNER_DATA_START \*/\s*var D=(.*?);\s*/\* OWNER_DATA_END \*/",
            cls.html,
            re.DOTALL,
        )
        if match is None:
            raise AssertionError("preview has no embedded trace")
        cls.trace = json.loads(match.group(1))

    def test_exact_v3_audit_only_schema_and_current_terminal(self) -> None:
        trace = self.trace
        self.assertEqual(trace["schema_version"], "mcsk-owner-acceptance-offline-trace-v3")
        self.assertEqual(trace["view"], "audit")
        self.assertEqual(trace["actor_scope"], "all")
        self.assertFalse(trace["write_authority"])
        self.assertEqual(trace["authorization_effect"], "none")
        self.assertEqual(
            trace["acceptance_status"],
            "PRE_CALIBRATION_REMEDIATION_CANDIDATE_NOT_PRODUCT_ACCEPTANCE",
        )
        self.assertEqual(len(trace["people"]), 8)
        self.assertEqual(len(trace["frames"]), 36)
        self.assertEqual(trace["terminal_step"], 35)
        self.assertEqual(trace["terminal_reason"], "all_residents_dead")
        self.assertEqual(trace["diagnostic_kinds"], list(builder.ALERT_KINDS))

    def test_full_source_accounts_resources_and_zero_residual(self) -> None:
        trace = self.trace
        self.assertIn("thermal_support", trace["resources"])
        self.assertEqual(
            set(trace["accounts"]),
            {
                "acct:p000", "acct:p001", "acct:p002", "acct:p003",
                "acct:p004", "acct:p005", "acct:p006", "acct:p007",
                "env:field", "env:mine", "env:outpost", "env:river-water",
                "env:wild-food", "env:woodlot-fuel", "sink:consumed",
                "sink:loss", "sink:transformed", "store:outpost",
                "store:settlement",
            },
        )
        for frame in trace["frames"]:
            self.assertEqual(len(frame), 10)
            source = frame[7]
            self.assertEqual(
                set(source),
                {"config_hash", "head_sequence", "head_event_id", "head_event_hash", "state_hash"},
            )
            for field in ("config_hash", "head_event_hash", "state_hash"):
                self.assertRegex(source[field], r"^[0-9a-f]{64}$")
            self.assertEqual(frame[1], source["head_sequence"])
            self.assertEqual(frame[2], source["state_hash"][:12])
            self.assertEqual(len(frame[4]), len(trace["accounts"]))
            self.assertTrue(all(len(row) == len(trace["resources"]) for row in frame[4]))
            self.assertEqual(frame[9]["max_abs_residual"], 0)
            self.assertTrue(all(value == 0 for value in frame[9]["residuals"].values()))
            self.assertFalse(any(row["kind"] == "ledger_imbalance" for row in frame[8]))

    def test_current_hydration_symptoms_and_m7a_repeat_fix_are_visible(self) -> None:
        alerts = [row for frame in self.trace["frames"] for row in frame[8]]
        held = {
            row["owner_actor_id"]
            for row in alerts
            if row["kind"] == "held_resource_unused"
            and row["details"]["goal_domain"] == "hydration"
            and row["details"]["resource"] == "water"
            and row["details"]["estimated_time_to_harm"] is not None
            and row["details"]["estimated_time_to_harm"] <= 3
        }
        missing = {
            row["owner_actor_id"]
            for row in alerts
            if row["kind"] == "missing_affordance"
            and row["details"]["goal_domain"] == "hydration"
            and row["details"]["resource"] == "water"
            and row["details"]["estimated_time_to_harm"] is not None
            and row["details"]["estimated_time_to_harm"] <= 3
        }
        self.assertTrue({"p000", "p001", "p005"}.issubset(held))
        self.assertTrue({"p000", "p001", "p005"}.issubset(missing))
        self.assertFalse(
            any(
                row["kind"] == "consecutive_settle_failure"
                and row["owner_actor_id"] == "p005"
                and str(row["details"].get("candidate_signature", "")).startswith("m7a:seize:")
                for row in alerts
            )
        )
        self.assertFalse(
            any(
                row["kind"] == "urgent_goal_paused"
                and row["owner_actor_id"] in {"p004", "p007"}
                and row["details"].get("domain") == "hydration"
                for row in alerts
            )
        )

    def test_current_death_chains_are_exact_and_source_bound(self) -> None:
        deaths = [
            row
            for frame in self.trace["frames"]
            for row in frame[8]
            if row["kind"] == "death_chain"
        ]
        self.assertEqual(len(deaths), 8)
        self.assertEqual({row["owner_actor_id"] for row in deaths}, {f"p{i:03d}" for i in range(8)})
        for row in deaths:
            details = row["details"]
            self.assertIsNotNone(details["body_transition"])
            self.assertEqual(
                details["actor_died"]["body_transition_event_id"],
                details["body_transition"]["event_id"],
            )
            self.assertIn(details["actor_died"]["event_id"], row["evidence_event_ids"])
            self.assertIn(details["body_transition"]["event_id"], row["evidence_event_ids"])
            self.assertTrue(details["legal_parent_ancestry"])

    def test_protected_static_and_live_three_view_contract_are_byte_frozen(self) -> None:
        import hashlib

        expected = {
            PROTECTED_PATH: "d6d6995003c00c433d5fc28c239695c1ccf56df67e16268e3caaedf7d0dcfdf7",
            APP_ROOT / "static" / "app.js": "3a10ec507ac6a7f57bd3f5160965e73096a60c4ade15ed258745ebf917c24062",
            APP_ROOT / "static" / "index.html": "d815e44ba6e0e07eb27662699d3d0ed2b9a4bca2683131b60325778191539b04",
            APP_ROOT / "static" / "styles.css": "4bdf8514eadd4cbc6cbbbcace92a957453c7918cba580e0afa284ef1db031789",
        }
        for path, digest in expected.items():
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)
        for path in (APP_ROOT / "static" / "app.js", APP_ROOT / "static" / "index.html"):
            self.assertNotIn("OWNER_DIAGNOSTICS", path.read_text(encoding="utf-8"))
        self.assertIn('public: Object.freeze({ view: "public"', (APP_ROOT / "static" / "app.js").read_text(encoding="utf-8"))
        self.assertIn('self: Object.freeze({ view: "self", actorScope: "p003"', (APP_ROOT / "static" / "app.js").read_text(encoding="utf-8"))
        self.assertIn('audit: Object.freeze({ view: "audit", actorScope: "all"', (APP_ROOT / "static" / "app.js").read_text(encoding="utf-8"))

    def test_template_output_guards_refuse_protected_and_existing_preview(self) -> None:
        with self.assertRaises(ValueError):
            builder._resolve_build_paths(
                template=PROTECTED_PATH,
                output=PROTECTED_PATH,
                replace_preview=False,
            )
        with self.assertRaises(FileExistsError):
            builder._resolve_build_paths(
                template=PROTECTED_PATH,
                output=PREVIEW_PATH,
                replace_preview=False,
            )
        template, output = builder._resolve_build_paths(
            template=PROTECTED_PATH,
            output=PREVIEW_PATH,
            replace_preview=True,
        )
        self.assertEqual(template, PROTECTED_PATH.resolve())
        self.assertEqual(output, PREVIEW_PATH.resolve())

    def test_preview_is_audit_only_offline_and_has_responsive_hooks(self) -> None:
        html = self.html
        self.assertIn("异常诊断 / READ ONLY / AUDIT-ONLY", html)
        self.assertIn("校准前修复候选 · 非产品验收结论", html)
        self.assertIn("write_authority=false", html)
        self.assertIn("authorization_effect=none", html)
        self.assertIn("data-diagnostic-id", html)
        self.assertIn("@media(max-width:620px)", html)
        self.assertIn(".diagnostic-card{min-height:44px", html)
        for forbidden in ("fetch(", "XMLHttpRequest", '<script src=', "http://", "https://"):
            self.assertNotIn(forbidden, html)

    @unittest.skipUnless(NODE, "node is required for inline preview validation")
    def test_inline_javascript_syntax_and_diagnostic_dom_interaction(self) -> None:
        scripts = re.findall(r"<script>(.*?)</script>", self.html, re.DOTALL)
        self.assertEqual(len(scripts), 1)
        checked = subprocess.run(
            [NODE, "--check", "-"],
            input=scripts[0],
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
            timeout=30,
        )
        self.assertEqual(checked.returncode, 0, checked.stderr)
        harness = subprocess.run(
            [NODE, str(APP_ROOT / "tests" / "owner_diagnostics_preview_harness.mjs")],
            input=self.html,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
            timeout=30,
        )
        self.assertEqual(harness.returncode, 0, harness.stderr)
        result = json.loads(harness.stdout)
        self.assertTrue(result["selected_alert"])
        self.assertTrue(result["click_round_trip"])
        self.assertEqual(result["write_controls"], 0)


if __name__ == "__main__":
    unittest.main()
