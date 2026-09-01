from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest


APP_ROOT = Path(__file__).resolve().parents[1]
STATIC_ROOT = APP_ROOT / "static"
ECOSYSTEM_ROOT = Path(__file__).resolve().parents[3] / "mcsk_ecosystem"
NODE = shutil.which("node")
if str(ECOSYSTEM_ROOT) not in sys.path:
    sys.path.insert(0, str(ECOSYSTEM_ROOT))

from mcsk_ecosystem.resident_game_session import ResidentGameService  # noqa: E402


class ResidentGameUITests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls) -> None:
        cls.fixtures: dict[str, dict] = {}
        services: dict[str, ResidentGameService] = {}
        for view, scope in (("public", "public"), ("self", "p003"), ("audit", "all")):
            service = ResidentGameService(
                view=view, actor_scope=scope, lineage="parent-v13"
            )
            services[view] = service
            session = service.resident_create_session(
                request_id=f"ui-{view}-create",
                read_request=service.initial_read_request(),
            )
            page = service.resident_evidence_page(
                session["session_id"],
                read_request=deepcopy(session["read_request"]),
                after_sequence=0,
                limit=100,
            )
            record = page["records"][0]
            detail = service.resident_evidence_detail(
                session["session_id"],
                read_request=deepcopy(session["read_request"]),
                evidence_id=record["evidence_id"],
            )
            cls.fixtures[view] = {
                "session": session,
                "page": page,
                "detail": detail,
            }
        public = cls.fixtures["public"]["session"]
        cls.fixtures["public"]["receipt"] = services["public"].resident_step_session(
            public["session_id"],
            request_id="ui-public-step-1",
            expected_world_step=public["world_step"],
            read_request=deepcopy(public["read_request"]),
        )
        stepped = cls.fixtures["public"]["receipt"]["session"]
        cls.fixtures["public"]["receipt_page"] = services[
            "public"
        ].resident_evidence_page(
            stepped["session_id"],
            read_request=deepcopy(stepped["read_request"]),
            after_sequence=public["head_sequence"],
            limit=100,
        )

    @unittest.skipUnless(NODE, "node is required for the deterministic DOM harness")
    def test_real_three_view_payloads_pass_dom_and_negative_harness(self) -> None:
        completed = subprocess.run(
            [NODE, str(APP_ROOT / "tests" / "resident_game_dom_harness.mjs")],
            cwd=APP_ROOT,
            input=json.dumps(self.fixtures, ensure_ascii=False),
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
        )
        self.assertEqual(
            completed.returncode,
            0,
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}",
        )
        summary = json.loads(completed.stdout)
        self.assertEqual(
            summary["schema_version"],
            "mcsk-resident-game-dom-harness-v1",
        )
        self.assertGreaterEqual(summary["contract_assertions"], 34)
        self.assertGreaterEqual(summary["privacy_assertions"], 14)
        self.assertGreaterEqual(summary["evidence_assertions"], 18)
        self.assertGreaterEqual(summary["presentation_assertions"], 16)
        self.assertGreaterEqual(summary["negative_assertions"], 18)
        self.assertGreaterEqual(summary["route_assertions"], 7)
        self.assertGreaterEqual(summary["playground_assertions"], 25)
        self.assertGreaterEqual(summary["total_assertion_groups"], 132)

    @unittest.skipUnless(NODE, "node is required for JavaScript syntax validation")
    def test_javascript_is_valid_and_only_posts_named_v2_routes(self) -> None:
        app_path = STATIC_ROOT / "app.js"
        completed = subprocess.run(
            [NODE, "--check", str(app_path)],
            cwd=APP_ROOT,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        source = app_path.read_text(encoding="utf-8")
        self.assertIn('return "/api/resident-live/v2/sessions"', source)
        self.assertIn('/evidence/${encodeURIComponent(evidenceId)}`', source)
        self.assertIn('method: "POST"', source)
        self.assertIn("expected_world_step: prior.world_step", source)
        self.assertIn("read_request: prior.read_request", source)
        self.assertIn("globalScope.sessionStorage", source)
        self.assertNotIn("globalScope.localStorage", source)
        self.assertNotIn("setInterval", source)
        self.assertIn("PLAYBACK_INTERVALS_MS", source)
        self.assertIn("buildObservationEntry", source)
        self.assertIn("playStepsRemaining", source)
        for forbidden in (
            "/api/control",
            "/api/game/snapshot",
            "/api/live/sessions",
            'method: "GET"',
            'method: "PUT"',
            'method: "PATCH"',
            'method: "DELETE"',
            "72 residents",
            "Railway",
        ):
            self.assertNotIn(forbidden, source)

    def test_static_entry_has_no_inline_code_and_names_truth_boundary(self) -> None:
        html = (STATIC_ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('lang="zh-CN"', html)
        self.assertIn('href="#game-app"', html)
        self.assertIn('id="game-app"', html)
        self.assertIn("data-game-root", html)
        self.assertIn('aria-busy="true"', html)
        self.assertIn('src="/app.js"', html)
        self.assertIn('href="/styles.css"', html)
        self.assertIn("居民判断台", html)
        self.assertIn("三视角单授权", html)
        self.assertIn("证据只读", html)
        self.assertNotIn("<style", html.lower())
        self.assertNotIn("onclick=", html.lower())
        self.assertNotIn("onchange=", html.lower())

    def test_responsive_accessibility_and_overflow_guards_are_present(self) -> None:
        css = (STATIC_ROOT / "styles.css").read_text(encoding="utf-8")
        self.assertIn("overflow-x: hidden", css)
        self.assertIn("min-height: 44px", css)
        self.assertIn(":focus-visible", css)
        self.assertIn("@media (max-width: 620px)", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertIn("overflow-wrap: anywhere", css)
        self.assertIn(".map-board", css)
        self.assertIn('class="panel resident-inspector"', (STATIC_ROOT / "app.js").read_text(encoding="utf-8"))
        self.assertIn(".detail-drawer", css)
        self.assertIn(".control-actions", css)
        self.assertIn(".playground-deck", css)
        self.assertIn(".insight-panel", css)
        self.assertIn(".trajectory-list", css)
        self.assertIn("grid-template-columns: minmax(0, 1fr)", css)

    def test_readme_freezes_local_factories_verification_and_stop(self) -> None:
        readme = (APP_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("mcsk-game-read-v2", readme)
        self.assertIn("create_resident_public_service", readme)
        self.assertIn("create_resident_self_p003_service", readme)
        self.assertIn("create_resident_audit_service", readme)
        self.assertIn("--static-dir prototype/mcsk_game_ui/fixed_scene_v2/static", readme)
        self.assertIn("UNKNOWN/REDACTED", readme)
        self.assertIn("mcsk-resident-action-evidence-v10-draft", readme)
        self.assertIn("threat-contact-evidence", readme)
        self.assertIn("coordination-evidence", readme)
        self.assertIn("READ_ONLY_AVAILABLE", readme)
        self.assertIn("religion / sacred", readme)
        self.assertIn("authorization_effect=none", readme)
        self.assertIn("不是 Godot production", readme)
        self.assertIn("不进入 72 人", readme)
        self.assertIn("不部署 Railway", readme)
        self.assertIn("node --check", readme)
        self.assertIn("unittest discover", readme)


if __name__ == "__main__":
    unittest.main()
