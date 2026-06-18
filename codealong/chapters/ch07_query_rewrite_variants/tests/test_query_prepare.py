# -*- coding: utf-8 -*-
"""第 07 章单元测试：查询改写与查询变体。

测试重点：
- 追问改写走真实 LLM 调用路径。
- 查询变体先走配置化规则，规则未覆盖时走结构化 LLM 输出。
- 第 05/06/07 章能串成完整的检索前准备链路。
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from langchain_core.messages import HumanMessage

CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.intent.classifier import classify_intent  # noqa: E402
from qa_core.pipeline.query_variants import (  # noqa: E402
    _looks_like_short_structured_question,
    generate_query_variants,
)
from qa_core.pipeline.rewrite import rewrite_query_if_needed  # noqa: E402
from qa_core.pipeline.steps import decide_route  # noqa: E402
from qa_core.retrieval.strategy import build_retrieval_plan  # noqa: E402


class QueryPrepareTest(unittest.TestCase):
    def test_follow_up_rewrite_calls_real_llm(self) -> None:
        rewritten = rewrite_query_if_needed(
            "那审批呢",
            [HumanMessage(content="新人入职流程怎么走"), HumanMessage(content="报销流程是什么")],
            should_rewrite=True,
        )

        self.assertTrue(rewritten.strip())
        self.assertNotEqual(rewritten.strip(), "那审批呢")

    def test_rewrite_skips_without_flag_or_history(self) -> None:
        self.assertEqual(
            rewrite_query_if_needed("那审批呢", [HumanMessage(content="报销流程是什么")], should_rewrite=False),
            "那审批呢",
        )
        self.assertEqual(
            rewrite_query_if_needed("那审批呢", [], should_rewrite=True),
            "那审批呢",
        )

    def test_query_variants_disabled_returns_single_query(self) -> None:
        self.assertEqual(
            generate_query_variants("入职流程怎么走", enabled=False),
            ["入职流程怎么走"],
        )

    def test_short_structured_question_skips_variants(self) -> None:
        self.assertTrue(_looks_like_short_structured_question("入职流程怎么走"))
        self.assertEqual(
            generate_query_variants("入职流程怎么走", enabled=True),
            ["入职流程怎么走"],
        )

    def test_follow_up_rewrite_can_expand_short_structured_anchor(self) -> None:
        variants = generate_query_variants(
            "报销流程是什么；追问：那审批呢",
            enabled=True,
            allow_short_structured=True,
        )

        self.assertEqual(variants[0], "报销流程是什么；追问：那审批呢")
        self.assertIn("报销SOP是什么；追问：那审批呢", variants)
        self.assertIn("报销处理步骤是什么；追问：那审批呢", variants)
        self.assertLessEqual(len(variants), 3)

    def test_knowledge_query_generates_flow_variants_from_config_rules(self) -> None:
        variants = generate_query_variants("公司入职流程文档在哪里查看", enabled=True)

        self.assertIn("公司入职流程文档在哪里查看", variants)
        self.assertIn("公司入职SOP文档在哪里查看", variants)
        self.assertEqual(len(variants), len(set(variants)))
        self.assertLessEqual(len(variants), 3)

    def test_query_variants_use_real_llm_when_rules_do_not_cover(self) -> None:
        variants = generate_query_variants("制度在哪里查看", enabled=True)

        self.assertEqual(variants[0], "制度在哪里查看")
        self.assertGreaterEqual(len(variants), 1)
        self.assertLessEqual(len(variants), 3)

    def test_follow_up_pipeline_outputs_rewritten_query_and_variants(self) -> None:
        query = "那审批呢"
        history = [HumanMessage(content="报销需要保留哪些材料？")]

        route = decide_route(query)
        intent = classify_intent(query, history=history)
        rewritten = rewrite_query_if_needed(query, history, intent.requires_rewrite)
        plan = build_retrieval_plan(rewritten, intent)
        variants = generate_query_variants(
            rewritten,
            enabled=plan.use_query_variants,
            allow_short_structured=intent.intent == "FOLLOW_UP",
        )

        self.assertEqual(route.route, "retrieval")
        self.assertEqual(intent.intent, "FOLLOW_UP")
        self.assertTrue(intent.requires_rewrite)
        self.assertNotEqual(rewritten, query)
        self.assertIn("审批", rewritten)
        self.assertTrue(plan.use_query_variants)
        self.assertEqual(variants[0], rewritten)
        self.assertGreaterEqual(len(variants), 1)


if __name__ == "__main__":
    unittest.main()
