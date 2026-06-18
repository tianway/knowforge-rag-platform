# -*- coding: utf-8 -*-
"""第 19 章：真实 LangSmith 适配器与链路事件测试。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.application.service import QAService  # noqa: E402
from qa_core.memory.history import get_history_store  # noqa: E402
from qa_core.observability.langsmith_adapter import langsmith_status  # noqa: E402
from qa_core.pipeline.runtime import create_query_context, finish_error  # noqa: E402


class ObservabilityChapter19Test(unittest.TestCase):
    def test_stream_query_emits_trace_id_and_stage_timings(self) -> None:
        events = list(QAService().stream_query("异地入职需要准备哪些材料", "hr", "trace-test"))

        self.assertEqual(events[0]["type"], "start")
        self.assertIn("trace_id", events[0])
        self.assertIn(events[-1]["type"], {"end", "error"})
        if events[-1]["type"] == "end":
            self.assertIn("stage_timings_ms", events[-1])

    def test_follow_up_debug_payload_keeps_query_variants_closed_loop(self) -> None:
        service = QAService()
        list(service.stream_query("报销需要保留哪些材料？", "finance", "follow-up-trace"))
        debug = service.debug_retrieval("那审批呢", "finance", "follow-up-trace")

        self.assertEqual(debug["intent"]["intent"], "FOLLOW_UP")
        self.assertNotEqual(debug["rewritten_query"], "那审批呢")
        self.assertIn("审批", debug["rewritten_query"])
        self.assertEqual(debug["retrieval_plan"]["query_variants"][0], debug["rewritten_query"])

    def test_langsmith_status_reports_real_adapter_configuration(self) -> None:
        status = langsmith_status()

        self.assertEqual(status["provider"], "langsmith")
        self.assertIn("enabled", status)
        self.assertIn("project", status)
        self.assertIn("endpoint", status)

    def test_error_event_is_created_with_real_history_store(self) -> None:
        context = create_query_context(
            history=get_history_store(),
            validate_source=lambda source, scenario: None,
            query="触发错误",
            source_filter=None,
            session_id="error-trace",
            requested_kb_version=None,
            scenario_id=None,
            tenant_id=None,
            dataset_id=None,
            visibility=None,
            user_role=None,
            user_roles=None,
        )

        event = finish_error(context, RuntimeError("boom"))

        self.assertEqual(event["type"], "error")
        self.assertEqual(event["error"], "boom")


if __name__ == "__main__":
    unittest.main()
