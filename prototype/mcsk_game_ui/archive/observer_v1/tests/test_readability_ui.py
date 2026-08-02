from __future__ import annotations

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "static" / "index.html"
APP = ROOT / "static" / "app.js"
STYLES = ROOT / "static" / "styles.css"


class ObserverReadabilityUiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = INDEX.read_text(encoding="utf-8")
        cls.javascript = APP.read_text(encoding="utf-8")
        cls.css = STYLES.read_text(encoding="utf-8")

    def test_default_reading_order_is_story_first_and_research_is_collapsed(self) -> None:
        self.assertLess(self.html.index('id="world"'), self.html.index('class="time-controller"'))
        self.assertLess(self.html.index('class="time-controller"'), self.html.index('id="people"'))
        self.assertLess(self.html.index('id="people"'), self.html.index('id="tools"'))
        research_tag = re.search(r'<details\s+id="research-suite"[^>]*>', self.html)
        self.assertIsNotNone(research_tag)
        self.assertNotIn(" open", research_tag.group(0))
        self.assertIn("一句话看世界", self.html)
        self.assertIn("到现在为止，发生了这些事", self.html)

    def test_primary_html_uses_plain_chinese_not_runtime_tokens(self) -> None:
        for forbidden in (
            "WORLD / AUDIT TRUTH",
            "DETERMINISTIC TIME",
            "SUBJECT-ISOLATED EXPERIENCE",
            "CAUSAL EVIDENCE DRILLDOWN",
            "schema_version",
            "truth_scope",
            "state_hash",
        ):
            self.assertNotIn(forbidden, self.html)
        self.assertIn('lang="zh-CN"', self.html)
        self.assertIn("这个世界，正在发生什么？", self.html)
        self.assertIn("查看完整技术记录", self.html)

    def test_frontend_keeps_subject_requests_isolated_and_has_no_html_injection(self) -> None:
        self.assertIn("/api/people/${encodeURIComponent(actorId)}/story", self.javascript)
        self.assertIn('{ viewer_mode: "subject", subject_id: subjectId }', self.javascript)
        self.assertNotIn("innerHTML", self.javascript)
        self.assertNotIn("insertAdjacentHTML", self.javascript)
        self.assertNotRegex(self.javascript, r"\beval\s*\(")
        self.assertIn("人物当时所知", self.javascript)
        self.assertIn("查看这段经历的依据", self.javascript)

    def test_civilization_views_separate_world_facts_private_versions_and_evidence(self) -> None:
        for element_id in (
            "civilization-objects",
            "civilization-spaces",
            "civilization-expressions",
            "civilization-patterns",
            "civilization-carrying",
            "civilization-experiments",
            "person-civilization",
        ):
            self.assertIn(f'id="{element_id}"', self.html)
        self.assertIn("持有和保管不等于合法所有", self.html)
        self.assertIn("不会补入别人未被他观察到的私人记录", self.html)
        self.assertIn("/api/civilization${suffix}", self.javascript)
        self.assertIn("/civilization${selectedTickQuery()}", self.javascript)
        self.assertIn("renderCivilizationPatterns(value)", self.javascript)
        self.assertIn("renderPersonCivilization(value, actorId)", self.javascript)
        self.assertIn('"subject", actorId', self.javascript)
        self.assertIn("evidenceDisclosure(ids, viewerMode, subjectId", self.javascript)
        mobile = self.css[self.css.index("@media (max-width: 760px)"):]
        self.assertRegex(mobile, r"\.civilization-layout\s*\{[^}]*grid-template-columns:\s*1fr")

    def test_human_labels_cover_core_runtime_vocabulary(self) -> None:
        for token, label in (
            ("dependent", "需要照料"),
            ("capable", "可独立行动"),
            ("settlement", "聚居地"),
            ("resource_transferred", "资源转移"),
            ("belief_updated", "更新看法"),
            ("action_settled", "行动完成结算"),
        ):
            self.assertRegex(self.javascript, rf"{re.escape(token)}:\s*\"{re.escape(label)}\"")

    def test_person_experience_expands_concrete_semantic_chain(self) -> None:
        for section in (
            "当时的处境与实际观察",
            "判断与当时看法",
            "当时有哪些可选方案",
            "作出的选择与理由边界",
            "实际动作与结算",
            "行动真正造成的结果",
            "记录中的因果",
        ):
            self.assertIn(section, self.javascript)
        for concrete_field in (
            "local_accessible_food",
            "local_accessible_ore",
            "own_food",
            "own_ore",
            "own_stress",
            "certainty_u64",
            "candidates",
            "feasible_at_attempt",
            "source_before",
            "destination_after",
        ):
            self.assertIn(concrete_field, self.javascript)
        self.assertIn("没有记录人物的主观选择理由", self.javascript)
        self.assertIn("这个理由解释的是行动能否执行，不是人物为什么作出选择", self.javascript)
        self.assertIn("这些数值只是他的观察投影，不代表他看到了整个世界", self.javascript)
        self.assertIn("sameTickEvents", self.javascript)
        self.assertIn("raw_world_payload_redacted", self.javascript)
        self.assertIn("不能单独归因给这一条世界事实", self.javascript)
        self.assertIn("startsNewChain", self.javascript)
        self.assertIn("marker_presence_detected", self.javascript)
        self.assertIn("交换标记不在自己当前可及范围内", self.javascript)

    def test_each_person_clause_has_subject_safe_evidence_and_no_audit_fallback(self) -> None:
        self.assertIn("async function subjectEventDetail", self.javascript)
        self.assertIn('queryString({ viewer_mode: "subject", subject_id: subjectId })', self.javascript)
        self.assertIn("已拒绝用其他视角补写经历", self.javascript)
        self.assertIn("没有改用全局审计数据补写", self.javascript)
        self.assertIn("查看“${clause.label || \"这一步\"}”的依据", self.javascript)
        subject_loader = self.javascript[
            self.javascript.index("async function subjectEventDetail"):
            self.javascript.index("function idsFromEvents")
        ]
        self.assertNotIn('viewer_mode: "audit"', subject_loader)
        episode_builder = self.javascript[
            self.javascript.index("async function personEpisode"):
            self.javascript.index("function selectReadableStory")
        ]
        self.assertNotIn("考虑并选择了接下来的行动", episode_builder)
        self.assertNotIn("行动结果随后被记录", episode_builder)
        self.assertIn("selectedGroups", episode_builder)

    def test_evidence_dialog_focuses_current_chain_without_losing_full_trace(self) -> None:
        self.assertIn("function focusedCausalEvents", self.javascript)
        self.assertIn("下面聚焦当前这一轮", self.javascript)
        self.assertIn("较早或外部前因没有混入当前轮次", self.javascript)
        self.assertIn("完整技术记录中查看", self.javascript)

    def test_anonymous_signal_tokens_are_not_rendered_as_people(self) -> None:
        self.assertIn('String(value).startsWith("unknown:")', self.javascript)
        self.assertIn("一个当时无法识别身份的来源", self.javascript)
        self.assertIn("匿名信号标识已隐藏", self.javascript)
        self.assertNotIn("signal.signal_id", self.javascript)
        self.assertNotIn("trace.signal_id", self.javascript)

    def test_episode_layout_is_readable_on_narrow_screens(self) -> None:
        self.assertIn(".episode-steps", self.css)
        self.assertIn("grid-template-columns: minmax(8.4rem, 11rem) minmax(0, 1fr)", self.css)
        mobile = self.css[self.css.index("@media (max-width: 760px)"):]
        self.assertRegex(mobile, r"\.episode-steps\s*\{[^}]*grid-template-columns:\s*1fr")

    def test_accessibility_and_mobile_gates_are_present(self) -> None:
        self.assertIn('class="skip-link"', self.html)
        self.assertIn('aria-live="polite"', self.html)
        self.assertIn('<dialog id="evidence-dialog"', self.html)
        self.assertIn("min-height: 2.75rem", self.css)
        self.assertIn("@media (max-width: 760px)", self.css)
        self.assertIn("@media (max-width: 520px)", self.css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", self.css)

    def test_missing_observation_numbers_are_not_fabricated_as_zero(self) -> None:
        self.assertIn('function numberText(value, fallback = "未记录")', self.javascript)
        self.assertIn("服务没有提供可验证的当前时刻", self.javascript)
        self.assertIn("缺失项不会补成零", self.javascript)

    def test_full_sentence_evidence_is_not_silently_truncated(self) -> None:
        evidence_loader = self.javascript[
            self.javascript.index("function evidenceIds"):
            self.javascript.index("function displayValue")
        ]
        self.assertNotIn("slice(0, 30)", self.javascript)
        self.assertNotIn("slice(0, 30)", evidence_loader)
        self.assertIn("function evidenceDisclosure", evidence_loader)
        self.assertIn("条逐项依据", evidence_loader)

    def test_browser_receipt_hooks_bind_claims_buttons_and_loaded_events(self) -> None:
        self.assertIn("listItem.dataset.claimId = storyItem.claim_id", self.javascript)
        self.assertIn("listItem.dataset.evidenceEventIds = ids.join", self.javascript)
        self.assertIn("listItem.dataset.narrativeText = readableText", self.javascript)
        self.assertIn("card.dataset.eventId = primary.event_id", self.javascript)
        self.assertIn("delete elements.dialog.dataset.loadedEventId", self.javascript)
        self.assertIn("elements.dialog.dataset.loadedEventId = snapshot.eventId", self.javascript)
        self.assertIn("elements.dialog.dataset.loadedViewKey", self.javascript)

    def test_report_evidence_keeps_its_run_scoped_reference(self) -> None:
        self.assertIn("function normalizeEvidenceRefs", self.javascript)
        self.assertIn("function evidenceRefs", self.javascript)
        self.assertIn("item.evidence_refs", self.javascript)
        self.assertIn("button.dataset.runId = ref.run_id", self.javascript)
        self.assertIn("/api/runs/${encodeURIComponent(snapshot.runId)}/events/", self.javascript)
        self.assertIn("state.activeEvidenceRunId = runId", self.javascript)
        self.assertIn("knowledge_anchor_event_id", self.javascript)
        self.assertIn("button.dataset.knowledgeAnchorEventId", self.javascript)

    def test_evidence_view_changes_invalidate_old_dom_and_guard_async_commits(self) -> None:
        self.assertIn("function createEvidenceLoadCoordinator", self.javascript)
        self.assertIn("new AbortController()", self.javascript)
        self.assertIn("evidenceLoadCoordinator.invalidate", self.javascript)
        self.assertIn("evidenceLoadCoordinator.canCommit", self.javascript)
        self.assertIn("currentEvidenceSnapshot()", self.javascript)
        self.assertIn("{ signal: token.controller.signal }", self.javascript)
        self.assertIn(
            "查看视角或人物已变化；旧证据已撤下，请重新读取。",
            self.javascript,
        )
        mutation_handler = self.javascript[
            self.javascript.index("const handleEvidenceViewerMutation"):
            self.javascript.index("elements.viewForm.addEventListener")
        ]
        self.assertLess(
            mutation_handler.index("evidenceLoadCoordinator.invalidate"),
            mutation_handler.index("updateViewerControls"),
        )

    def test_civilization_recognition_is_translated_but_not_recomputed(self) -> None:
        for category in (
            "contested_control_practice",
            "practice_transmission",
            "dissent_distribution",
            "exclusion_trajectory",
            "stable_cooperation_boundary",
        ):
            self.assertIn(category, self.javascript)
        self.assertIn('recognition?.authorization_effect === "none"', self.javascript)
        self.assertIn("recognition?.input_integrity?.read_only_verified === true", self.javascript)
        self.assertIn("recognition?.privacy_boundary?.private_payloads_emitted === false", self.javascript)
        self.assertIn("item.non_authorizing === true", self.javascript)
        self.assertIn('status === "RECOGNIZED" && verdict === "PASS"', self.javascript)
        self.assertIn("这个事后标签不授予权限，也不进入人物选择", self.javascript)

    def test_subject_private_cards_require_isolated_service_contract(self) -> None:
        self.assertIn("value.actor_id === actorId", self.javascript)
        self.assertIn('value.knowledge_scope === "subject_available_records_only"', self.javascript)
        self.assertIn("value.other_actor_private_versions_omitted === true", self.javascript)
        self.assertIn("界面已拒绝渲染", self.javascript)
        people_renderer = self.javascript[
            self.javascript.index("function renderPeopleList"):
            self.javascript.index("function renderPeople(value)")
        ]
        self.assertNotIn("person.location_id", people_renderer)
        self.assertNotIn("person.balances", people_renderer)

    def test_v2_world_effects_have_plain_language_and_episode_coverage(self) -> None:
        for kind in (
            "physical_object_seeded",
            "physical_space_seeded",
            "physical_actor_seeded",
            "object_relocated",
            "object_state_changed",
            "actor_space_changed",
            "body_block_changed",
            "practice_memory_recorded",
            "practice_memory_revised",
            "practice_memory_forgotten",
            "claim_version_recorded",
            "response_expectation_recorded",
            "action_prepared",
            "stance_recorded",
        ):
            self.assertRegex(self.javascript, rf'case "{re.escape(kind)}"|"{re.escape(kind)}",')
        self.assertIn("这只陈述物理持有和保管变化，不判断权利", self.javascript)
        self.assertIn("这条记录不推断是否得到社会许可", self.javascript)

    def test_e10_e15_report_area_rejects_absent_or_unproved_results(self) -> None:
        self.assertIn("function renderExperimentReports", self.javascript)
        self.assertIn("当前观察 API 没有返回 E10–E15 报告包", self.javascript)
        self.assertIn("integrity.verified === true", self.javascript)
        self.assertIn("报告哈希与 manifest 哈希", self.javascript)
        self.assertIn("不会从当前演示状态推断 PASS", self.html)
        self.assertNotIn("E10：PASS", self.html)

    def test_dense_evidence_and_cards_are_bounded_on_narrow_screens(self) -> None:
        self.assertIn(".evidence-disclosure", self.css)
        self.assertIn("overflow-wrap: anywhere", self.css)
        self.assertRegex(self.css, r"\.civilization-panel,\s*\.fact-card,[^{]+\{\s*min-width:\s*0")
        mobile = self.css[self.css.index("@media (max-width: 520px)"):]
        self.assertRegex(mobile, r"\.civilization-panel\s*\{[^}]*padding:\s*0\.75rem")
        self.assertRegex(mobile, r"\.evidence-button\s*\{[^}]*white-space:\s*normal")


if __name__ == "__main__":
    unittest.main()
