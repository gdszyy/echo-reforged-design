from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path


APP_ROOT = Path(__file__).resolve().parents[1]
STATIC_ROOT = APP_ROOT / "static"
NODE = shutil.which("node")


class FixedSceneUITest(unittest.TestCase):
    maxDiff = None

    @unittest.skipUnless(NODE, "node is required for the deterministic DOM harness")
    def test_deterministic_dom_harness(self) -> None:
        completed = subprocess.run(
            [NODE, str(APP_ROOT / "tests" / "fixed_scene_dom_harness.mjs")],
            cwd=APP_ROOT,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(
            completed.returncode,
            0,
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}",
        )
        summary = json.loads(completed.stdout)
        self.assertEqual(summary["schema_version"], "mcsk-fixed-scene-dom-harness-v1")
        self.assertGreaterEqual(summary["lifecycle_assertions"], 18)
        self.assertGreaterEqual(summary["pagination_assertions"], 6)
        self.assertGreaterEqual(summary["presentation_replay_assertions"], 3)
        self.assertGreaterEqual(summary["negative_page_assertions"], 12)
        self.assertGreaterEqual(summary["api_accessibility_assertions"], 24)
        self.assertGreaterEqual(summary["mine_graph_assertions"], 38)
        self.assertGreaterEqual(summary["story_frame_assertions"], 6)
        self.assertGreaterEqual(summary["exit_contract_assertions"], 2)
        self.assertGreaterEqual(summary["controller_api_assertions"], 12)
        self.assertGreaterEqual(summary["controller_pause_resume_assertions"], 8)
        self.assertGreaterEqual(summary["live_contract_markup_assertions"], 22)
        self.assertGreaterEqual(summary["live_controller_assertions"], 24)
        self.assertEqual(summary["total_assertion_groups"], 198)

    @unittest.skipUnless(NODE, "node is required for JavaScript syntax validation")
    def test_javascript_is_valid_and_scopes_mutation_to_live_session_posts(self) -> None:
        app_path = STATIC_ROOT / "app.js"
        completed = subprocess.run(
            [NODE, "--check", str(app_path)],
            cwd=APP_ROOT,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        source = app_path.read_text(encoding="utf-8")
        self.assertIn("/api/game/snapshot?step=", source)
        self.assertIn("/api/game/events?after_sequence=", source)
        self.assertIn('return "/api/live/sessions"', source)
        self.assertIn('}/steps`', source)
        self.assertIn('method,', source)
        self.assertIn('return requestJson(fetchImpl, url, "POST", payload, signal)', source)
        self.assertIn("globalScope.sessionStorage", source)
        self.assertNotIn("globalScope.localStorage", source)
        self.assertNotIn("setInterval", source)
        self.assertNotIn("style=", source)
        for forbidden in (
            "/api/control",
            "/api/people",
            "/api/world",
            "/api/timeline",
            "/api/events/",
            'method: "PUT"',
            'method: "PATCH"',
            'method: "DELETE"',
        ):
            self.assertNotIn(forbidden, source)

    def test_static_entry_has_no_inline_code_and_exposes_accessible_landmarks(self) -> None:
        html = (STATIC_ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('lang="zh-CN"', html)
        self.assertIn('href="#game-app"', html)
        self.assertIn('id="game-app"', html)
        self.assertIn("data-game-root", html)
        self.assertIn('aria-busy="true"', html)
        self.assertIn('src="/app.js"', html)
        self.assertIn('href="/styles.css"', html)
        self.assertIn("石坳镇矿场世界", html)
        self.assertIn("石坳镇：矿门之下", html)
        self.assertIn("实时单人会话", html)
        self.assertIn("进程内保存", html)
        self.assertNotIn("只读回放 ·", html)
        self.assertNotIn("<style", html.lower())
        self.assertNotIn("onclick=", html.lower())
        self.assertNotIn("onchange=", html.lower())
        scripts = [line for line in html.splitlines() if "<script" in line]
        self.assertEqual(len(scripts), 1)
        self.assertIn('src="/app.js"', scripts[0])

    def test_responsive_accessibility_css_guards_are_present(self) -> None:
        css = (STATIC_ROOT / "styles.css").read_text(encoding="utf-8")
        self.assertIn("overflow-x: hidden", css)
        self.assertIn("min-height: 44px", css)
        self.assertIn(":focus-visible", css)
        self.assertIn("@media (max-width: 520px)", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertIn("overflow-wrap: anywhere", css)
        self.assertIn("grid-template-columns: minmax(0, 1fr)", css)
        self.assertIn(".world-map", css)
        self.assertIn(".story-deck", css)
        self.assertIn(".developer-view", css)
        self.assertIn(".world-layout", css)
        self.assertIn(".world-inspector", css)
        self.assertIn(".world-edge", css)
        self.assertIn(".view-switcher", css)
        self.assertIn(".judgment-panel", css)
        self.assertIn(".story-timeline", css)
        self.assertIn(".runtime-switcher", css)
        self.assertIn(".live-command-panel", css)
        self.assertIn(".intent-button", css)

    def test_actor_bubbles_do_not_intercept_pointer_input(self) -> None:
        css = (STATIC_ROOT / "styles.css").read_text(encoding="utf-8")
        self.assertRegex(
            css,
            r"(?s)\.actor-bubble\s*\{[^}]*pointer-events:\s*none\s*;",
        )

    def test_readme_freezes_boundary_factory_and_verification(self) -> None:
        readme = (APP_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("mcsk-game-read-v1", readme)
        self.assertIn(
            "mcsk_ecosystem.live_session:create_live_mine_world_service",
            readme,
        )
        self.assertIn("mcsk_ecosystem.service:create_mine_world_service", readme)
        self.assertIn("mcsk_ecosystem.service:create_game_acceptance_service", readme)
        self.assertIn("--static-dir prototype/mcsk_game_ui/fixed_scene_v1/static", readme)
        self.assertIn("不是 Godot production", readme)
        self.assertIn("node --check", readme)
        self.assertIn("unittest discover", readme)
        self.assertNotIn("archive/observer_v1/static", readme)


if __name__ == "__main__":
    unittest.main()
