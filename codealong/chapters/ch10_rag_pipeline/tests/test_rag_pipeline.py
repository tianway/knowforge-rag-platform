import sys
import unittest
from pathlib import Path


CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.application.service import QAService  # noqa: E402
from qa_core.memory.history import get_history_store  # noqa: E402
from qa_core.pipeline.rag import debug_retrieval, stream_query  # noqa: E402
from qa_core.retrieval.filters import validate_source_filter  # noqa: E402


def _validate_source(source_filter, scenario) -> None:
    validate_source_filter(source_filter, scenario.valid_sources)


class RAGPipelineChapter10Test(unittest.TestCase):
    def test_retrieval_pipeline_emits_stage_events_and_end_diagnostics(self) -> None:
        events = list(
            stream_query(
                get_history_store(),
                _validate_source,
                "公司入职流程文档在哪里查看",
                "hr",
                "s1",
            )
        )

        self.assertEqual(events[0]["type"], "start")
        self.assertEqual([event["type"] for event in events[-2:]], ["token", "end"])
        self.assertIn("正在检索业务 FAQ 知识库...", [event.get("message") for event in events if event["type"] == "status"])
        self.assertEqual(events[-1]["hit_type"], "rag")
        self.assertIn("route_direct_intent", events[-1]["stage_timings_ms"])
        self.assertTrue(events[-1]["sources"])

    def test_faq_exact_route_stops_before_retrieval(self) -> None:
        events = list(
            stream_query(
                get_history_store(),
                _validate_source,
                "报销需要保留哪些材料？",
                "finance",
                "s2",
            )
        )
        status_messages = [event.get("message") for event in events if event["type"] == "status"]

        self.assertEqual(events[-1]["hit_type"], "faq_direct")
        self.assertNotIn("正在匹配相关业务资料...", status_messages)

    def test_debug_retrieval_does_not_generate_token_event(self) -> None:
        debug = debug_retrieval(
            get_history_store(),
            _validate_source,
            "公司入职流程文档在哪里查看",
            "hr",
            session_id="s3",
        )

        self.assertEqual(debug["intent"]["intent"], "KNOWLEDGE_QUERY")
        self.assertIn("query_variants", debug["retrieval_plan"])
        self.assertTrue(debug["doc_sources"])
        self.assertIn("faq_retrieval", debug["stage_timings_ms"])

    def test_follow_up_pipeline_keeps_query_variants_closed_loop(self) -> None:
        history = get_history_store()
        list(stream_query(history, _validate_source, "报销需要保留哪些材料？", "finance", "follow-up-s2"))
        debug = debug_retrieval(
            history,
            _validate_source,
            "那审批呢",
            "finance",
            session_id="follow-up-s2",
        )

        self.assertEqual(debug["intent"]["intent"], "FOLLOW_UP")
        self.assertNotEqual(debug["rewritten_query"], "那审批呢")
        self.assertIn("审批", debug["rewritten_query"])
        self.assertEqual(debug["retrieval_plan"]["query_variants"][0], debug["rewritten_query"])
        self.assertGreaterEqual(len(debug["retrieval_plan"]["query_variants"]), 1)

    def test_qa_service_delegates_to_rag_pipeline(self) -> None:
        service = QAService()
        events = list(service.stream_query("报销超过5000需要谁审批", source_filter="finance", session_id="s4"))

        self.assertEqual(events[0]["type"], "start")
        self.assertEqual(events[-1]["retrieval"]["route"], "retrieval")


if __name__ == "__main__":
    unittest.main()
