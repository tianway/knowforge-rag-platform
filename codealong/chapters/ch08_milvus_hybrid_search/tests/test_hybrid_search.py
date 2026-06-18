# -*- coding: utf-8 -*-
"""第 08 章测试：真实 Milvus hybrid search 执行层。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

from langchain_core.messages import HumanMessage


CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.config.rules import get_rule_config  # noqa: E402
from qa_core.governance.data_scope import DataScope  # noqa: E402
from qa_core.intent.classifier import classify_intent  # noqa: E402
from qa_core.pipeline.query_variants import generate_query_variants  # noqa: E402
from qa_core.pipeline.rewrite import rewrite_query_if_needed  # noqa: E402
from qa_core.retrieval.factory import get_doc_store, get_faq_store  # noqa: E402
from qa_core.retrieval.filters import build_source_expr  # noqa: E402
from qa_core.retrieval.ranking import normalize_queries  # noqa: E402
from qa_core.retrieval.store import MilvusHybridStore  # noqa: E402
from qa_core.retrieval.strategy import build_retrieval_plan  # noqa: E402


class HybridSearchChapter08Test(unittest.TestCase):
    def test_fast_path_rules_are_loaded_from_config_file(self) -> None:
        rules = get_rule_config()

        self.assertEqual(rules.faq_fast_path.max_chars, 48)
        self.assertTrue(rules.faq_fast_path.hint_matches("报销需要谁审批"))

    def test_factory_returns_real_milvus_store(self) -> None:
        self.assertIsInstance(get_faq_store(), MilvusHybridStore)
        self.assertIsInstance(get_doc_store(), MilvusHybridStore)

    def test_faq_search_returns_real_milvus_result_shape(self) -> None:
        result = get_faq_store().search_many(
            ["报销超过5000需要谁审批"],
            k=5,
            source_filter="finance",
            kb_version=None,
            valid_sources=["hr", "finance", "it"],
            data_scope=DataScope(),
            source_type="faq",
            rerank=False,
        )

        self.assertEqual(result.source_type, "faq")
        for hit in result.hits:
            self.assertEqual(hit.document.metadata.get("source"), "finance")

    def test_doc_search_consumes_query_variants_from_chapter_07(self) -> None:
        query = "公司入职流程文档在哪里查看"
        intent = classify_intent(query, history=[])
        rewritten = rewrite_query_if_needed(query, [], intent.requires_rewrite)
        plan = build_retrieval_plan(rewritten, intent)
        variants = generate_query_variants(
            rewritten,
            enabled=plan.use_query_variants,
            allow_short_structured=intent.intent == "FOLLOW_UP",
        )

        result = get_doc_store().search_many(
            variants,
            k=plan.doc_top_k,
            source_filter="hr",
            kb_version=None,
            valid_sources=["hr", "finance", "it"],
            data_scope=DataScope(),
            source_type="doc",
            rerank=False,
        )

        self.assertIn("公司入职SOP文档在哪里查看", variants)
        self.assertIn(" | ", result.query)
        for hit in result.hits:
            self.assertEqual(hit.document.metadata.get("source"), "hr")

    def test_follow_up_query_variants_are_consumed_by_search_many(self) -> None:
        query = "那审批呢"
        history = [HumanMessage(content="报销需要保留哪些材料？")]
        intent = classify_intent(query, history=history)
        rewritten = rewrite_query_if_needed(query, history, intent.requires_rewrite)
        plan = build_retrieval_plan(rewritten, intent)
        variants = generate_query_variants(
            rewritten,
            enabled=plan.use_query_variants,
            allow_short_structured=intent.intent == "FOLLOW_UP",
        )
        result = get_doc_store().search_many(
            variants,
            k=plan.doc_top_k,
            source_filter="finance",
            kb_version=None,
            valid_sources=["hr", "finance", "it"],
            data_scope=DataScope(),
            source_type="doc",
            rerank=False,
        )

        self.assertEqual(intent.intent, "FOLLOW_UP")
        self.assertTrue(rewritten)
        self.assertNotEqual(rewritten, query)
        self.assertIn("审批", rewritten)
        self.assertEqual(variants[0], rewritten)
        self.assertGreaterEqual(len(variants), 1)
        self.assertEqual(result.query, " | ".join(variants))

    def test_build_source_expr_keeps_main_project_shape(self) -> None:
        expr = build_source_expr(
            "finance",
            "kb_demo",
            ["hr", "finance"],
            DataScope(tenant_id="tenant_a", dataset_id="ops", visibility="private", user_roles=["admin"]),
        )

        self.assertIn('source == "finance"', expr)
        self.assertIn('kb_version == "kb_demo"', expr)
        self.assertIn('tenant_id == "tenant_a"', expr)
        self.assertIn('array_contains(allowed_roles, "admin")', expr)

    def test_normalize_queries_dedupes_variants(self) -> None:
        self.assertEqual(
            normalize_queries(["报销审批", " ", "报销审批", "财务审批"]),
            ["报销审批", "财务审批"],
        )


if __name__ == "__main__":
    unittest.main()
