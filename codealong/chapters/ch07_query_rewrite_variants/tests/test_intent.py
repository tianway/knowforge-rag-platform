# -*- coding: utf-8 -*-
"""第 07 章主路径测试。

测试目标：
  1. 入口路由能区分 direct_answer / retrieval
  2. source_boundary 保留，但只做简单关键词冲突提示
  3. 检索类意图能识别 FOLLOW_UP / FAQ_QUERY / KNOWLEDGE_QUERY

本章不测试 LLM 结构化兜底，因为教学版第 07 章不引入这条复杂链路。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

from langchain_core.messages import HumanMessage


CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.intent.classifier import classify_intent, infer_source  # noqa: E402
from qa_core.pipeline.steps import (  # noqa: E402
    decide_route,
    should_try_faq_fast_path,
)
from qa_core.config.rules import get_rule_config  # noqa: E402
from qa_core.scenarios.registry import ScenarioDefinition, resolve_scenario  # noqa: E402


class TestIntentChapter07(unittest.TestCase):
    def test_fast_path_rules_are_loaded_from_config_file(self) -> None:
        rules = get_rule_config()

        self.assertEqual(rules.faq_fast_path.max_chars, 48)
        self.assertTrue(rules.faq_fast_path.hint_matches("报销需要谁审批"))

    def test_greeting_goes_to_direct_answer(self) -> None:
        route = decide_route("您好")

        self.assertEqual(route.route, "direct_answer")
        self.assertEqual(route.reason, "greeting_rule")
        self.assertIn("你好", route.answer or "")
        self.assertEqual(route.intent.intent if route.intent else None, "GREETING")

    def test_human_service_goes_to_direct_answer(self) -> None:
        route = decide_route("我要转人工")

        self.assertEqual(route.route, "direct_answer")
        self.assertEqual(route.reason, "human_service_rule")
        self.assertIn("人工支持", route.answer or "")

    def test_out_of_scope_goes_to_direct_answer(self) -> None:
        route = decide_route("帮我预测彩票")

        self.assertEqual(route.route, "direct_answer")
        self.assertEqual(route.reason, "safety_rule")
        self.assertEqual(route.intent.intent if route.intent else None, "OUT_OF_SCOPE")

    def test_source_boundary_is_kept_but_simple(self) -> None:
        route = decide_route("报销流程是什么", source_filter="hr")

        self.assertEqual(route.route, "direct_answer")
        self.assertEqual(route.reason, "source_boundary")
        self.assertIn("finance", route.answer or "")

    def test_matching_source_does_not_trigger_boundary(self) -> None:
        route = decide_route("报销流程是什么", source_filter="finance")

        self.assertEqual(route.route, "retrieval")
        self.assertEqual(route.reason, "no_deterministic_route")

    def test_invalid_source_filter_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            decide_route("报销流程是什么", source_filter="unknown")

    def test_faq_like_question_enters_retrieval_until_milvus_is_added(self) -> None:
        route = decide_route("报销流程是什么")

        self.assertEqual(route.route, "retrieval")
        self.assertEqual(route.reason, "no_deterministic_route")
        self.assertIsNone(route.answer)

    def test_long_query_skips_faq_fast_path(self) -> None:
        query = (
            "报销流程是什么，另外请解释预算审批、付款凭证、发票归档、"
            "跨部门复核、特殊费用申请、外地差旅补贴和项目成本归集分别由谁负责"
        )

        self.assertFalse(should_try_faq_fast_path(query))
        self.assertEqual(decide_route(query).route, "retrieval")

    def test_business_question_enters_retrieval_then_faq_query(self) -> None:
        scenario = resolve_scenario()
        route = decide_route("新人入职需要哪些材料")
        intent = classify_intent("新人入职需要哪些材料", history=[], scenario=scenario)

        self.assertEqual(route.route, "retrieval")
        self.assertEqual(intent.intent, "FAQ_QUERY")
        self.assertEqual(intent.suggested_source, "hr")

    def test_follow_up_requires_rewrite(self) -> None:
        intent = classify_intent(
            "那审批呢",
            history=[HumanMessage(content="报销流程是什么")],
            scenario=resolve_scenario(),
        )

        self.assertEqual(intent.intent, "FOLLOW_UP")
        self.assertTrue(intent.requires_rewrite)
        self.assertEqual(intent.reason, "follow_up_rule")

    def test_knowledge_query_rule(self) -> None:
        intent = classify_intent("公司入职制度文档在哪里", history=[], scenario=resolve_scenario())

        self.assertEqual(intent.intent, "KNOWLEDGE_QUERY")
        self.assertEqual(intent.reason, "strong_knowledge_rule")
        self.assertEqual(intent.suggested_source, "hr")

    def test_default_business_question_is_knowledge_query(self) -> None:
        intent = classify_intent("会议室预订入口在哪里", history=[], scenario=resolve_scenario())

        self.assertEqual(intent.intent, "KNOWLEDGE_QUERY")
        self.assertEqual(intent.reason, "default_knowledge")
        self.assertIsNone(intent.suggested_source)

    def test_custom_scenario_source_inference(self) -> None:
        scenario = ScenarioDefinition.from_mapping({
            "scenario_id": "office",
            "display_name": "办公流程",
            "industry": "office",
            "description": "办公流程测试场景",
            "assistant_name": "办公助手",
            "business_domain": "办公流程",
            "support_contact": "办公服务台",
            "valid_sources": ["meeting", "asset"],
            "faq_collection": "office_faq",
            "doc_collection": "office_doc",
            "source_patterns": {
                "meeting": "会议室|预订",
                "asset": "资产|设备",
            },
        })

        self.assertEqual(infer_source("会议室怎么预订", scenario), "meeting")

    def test_default_scenario_reads_real_project_config(self) -> None:
        scenario = resolve_scenario()

        self.assertEqual(scenario.scenario_id, "enterprise_knowledge")
        self.assertIn("hr", scenario.valid_sources)
        self.assertIn("finance", scenario.valid_sources)


if __name__ == "__main__":
    unittest.main()
