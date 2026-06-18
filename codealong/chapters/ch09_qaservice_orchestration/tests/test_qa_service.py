import sys
import unittest
from pathlib import Path


CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.application.factory import get_qa_service  # noqa: E402
from qa_core.application.service import QAService  # noqa: E402


class QAServiceTest(unittest.TestCase):
    def test_faq_exact_bypasses_retrieval(self) -> None:
        events = list(QAService().stream_query("报销需要保留哪些材料？", source_filter="finance", session_id="s1"))

        self.assertEqual(events[0]["type"], "start")
        self.assertEqual(events[-1]["hit_type"], "faq_direct")
        self.assertEqual(events[-1]["retrieval"]["route"], "faq_exact")
        self.assertTrue(events[-1]["sources"])

    def test_stream_query_returns_retrieval_sources(self) -> None:
        events = list(QAService().stream_query("报销超过5000需要谁审批", source_filter="finance", session_id="s2"))
        answer = "".join(event["token"] for event in events if event["type"] == "token")
        end = events[-1]

        self.assertTrue(answer.strip())
        self.assertEqual(end["hit_type"], "rag")
        self.assertTrue(any(item["metadata"].get("source") == "finance" for item in end["sources"]))

    def test_debug_retrieval_is_retrieval_half_chain(self) -> None:
        debug = QAService().debug_retrieval("公司入职流程文档在哪里查看", source_filter="hr")

        self.assertEqual(debug["intent"]["intent"], "KNOWLEDGE_QUERY")
        self.assertIn("query_variants", debug["retrieval_plan"])
        self.assertTrue(debug["doc_sources"])

    def test_follow_up_debug_retrieval_keeps_query_variants_closed_loop(self) -> None:
        service = QAService()
        list(service.stream_query("报销需要保留哪些材料？", source_filter="finance", session_id="follow-up-s1"))
        debug = service.debug_retrieval("那审批呢", source_filter="finance", session_id="follow-up-s1")

        self.assertEqual(debug["intent"]["intent"], "FOLLOW_UP")
        self.assertNotEqual(debug["rewritten_query"], "那审批呢")
        self.assertIn("审批", debug["rewritten_query"])
        self.assertEqual(debug["retrieval_plan"]["query_variants"][0], debug["rewritten_query"])
        self.assertGreaterEqual(len(debug["retrieval_plan"]["query_variants"]), 1)

    def test_factory_returns_singleton_service(self) -> None:
        self.assertIs(get_qa_service(), get_qa_service())


if __name__ == "__main__":
    unittest.main()
