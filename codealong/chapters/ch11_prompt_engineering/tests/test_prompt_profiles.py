import sys
import unittest
from pathlib import Path


CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.application.service import QAService  # noqa: E402
from qa_core.pipeline.context import build_context  # noqa: E402
from qa_core.prompts.selector import build_answer_prompt_profile  # noqa: E402
from qa_core.retrieval.results import Document  # noqa: E402
from qa_core.scenarios.registry import resolve_scenario  # noqa: E402


class PromptProfileChapter11Test(unittest.TestCase):
    def test_pricing_category_overrides_faq_intent(self) -> None:
        profile = build_answer_prompt_profile("FAQ_QUERY", resolve_scenario(), "报销超过5000需要谁审批")

        self.assertEqual(profile.name, "pricing_guard")
        self.assertIn("费用", profile.system_template)

    def test_knowledge_query_uses_knowledge_profile(self) -> None:
        profile = build_answer_prompt_profile("KNOWLEDGE_QUERY", resolve_scenario(), "公司入职流程文档在哪里查看")

        self.assertEqual(profile.name, "knowledge_answer")
        self.assertIn("企业知识助手", profile.system_template)
        self.assertIn("HR 制度", profile.system_template)

    def test_user_prompt_contains_history_context_and_question(self) -> None:
        profile = build_answer_prompt_profile("KNOWLEDGE_QUERY", resolve_scenario(), "入职流程")
        prompt = profile.user_template.format(
            history="上一轮问题",
            question="入职流程",
            context=build_context([Document(page_content="入职需要提交身份证。", metadata={"file_name": "onboarding.md"})]),
        )

        self.assertIn("上一轮问题", prompt)
        self.assertIn("onboarding.md", prompt)
        self.assertIn("入职流程", prompt)

    def test_pipeline_records_prompt_profile(self) -> None:
        events = list(QAService().stream_query("公司入职流程文档在哪里查看", source_filter="hr", session_id="s11"))
        end = events[-1]
        answer = "".join(event["token"] for event in events if event["type"] == "token")

        self.assertEqual(end["retrieval"]["prompt_profile"]["name"], "knowledge_answer")
        self.assertIn("context_count", end["retrieval"])
        self.assertTrue(answer.strip())

    def test_follow_up_keeps_query_variants_after_prompt_profile_selection(self) -> None:
        service = QAService()
        list(service.stream_query("报销需要保留哪些材料？", source_filter="finance", session_id="follow-up-s11"))
        debug = service.debug_retrieval("那审批呢", source_filter="finance", session_id="follow-up-s11")

        self.assertEqual(debug["intent"]["intent"], "FOLLOW_UP")
        self.assertNotEqual(debug["rewritten_query"], "那审批呢")
        self.assertIn("审批", debug["rewritten_query"])
        self.assertEqual(debug["retrieval_plan"]["query_variants"][0], debug["rewritten_query"])


if __name__ == "__main__":
    unittest.main()
