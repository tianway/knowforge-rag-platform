# -*- coding: utf-8 -*-
# ============================================================================
# 第 07 章回归测试：第 06 章检索策略与动态计划仍然可用
# ============================================================================
# 本测试模块覆盖 retrieval/strategy.py 的全部核心功能，
# 并验证第 05/06 章能力在第 07 章仍可用。
#
# 测试范围（按 README.md 声明的检索路径）：
#   1. 直答不生成检索计划 → run_faq=False + run_doc=False
#   2. FAQ 查询 → route=retrieval + FAQ 优先计划（doc 减半、阈值降低）
#   3. 知识查询 → 扩大文档候选 + use_query_variants=True
#   4. 追问 → 扩大候选池 + 提高阈值 + requires_rewrite
#   5. 短问题保护 → 提高阈值 + 收缩文档候选
#   6. 费用类 → pricing_guard：阈值 ≥ 0.84 + 扩大上下文
#   7. 合规类 → compliance_guard：阈值 ≥ 0.86（最高）
#   8. 表格类 → table_row_preferred + faq_direct_exact_only
#   9. source 推断在第 07 章仍正常工作
#
# 运行方式：
#   cd codealong\chapters\ch07_query_rewrite_variants
#   python -m unittest discover -s tests           # 运行全部测试
#   python -m unittest tests.test_retrieval_plan   # 指定模块
#   python -m unittest tests.test_retrieval_plan.RetrievalPlanTest.test_faq_query_uses_faq_first_plan  # 指定方法
# ============================================================================

# sys: 用于 sys.path 操作（将本章目录加入搜索路径）
import sys

# unittest: Python 标准测试框架
#   TestCase: 测试基类，提供 assertEqual/assertTrue/assertIn 等断言方法
import unittest

# pathlib.Path: 面向对象的文件路径操作
#   Path(__file__).resolve().parents[1] 获取本章根目录
from pathlib import Path

from langchain_core.messages import HumanMessage

# ── 路径设置 ──
# 确保测试运行器无论从哪个当前目录启动都能找到 qa_core 包。
# __file__ → tests/test_retrieval_plan.py
# parents[1] → ch07_query_rewrite_variants/（本章根目录）
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

# ── 导入被测试的模块 ──
# noqa: E402 抑制 flake8 的 "module level import not at top of file" 警告
# （因为 sys.path 必须在 import 之前修改）
from qa_core.intent.classifier import classify_intent, infer_source  # noqa: E402
from qa_core.intent.question_category import (  # noqa: E402
    infer_question_category,    # 问题类别推断（费用/合规/排障/总结）
    is_table_query,             # 表格问题识别
)
from qa_core.pipeline.steps import decide_route  # noqa: E402 — 入口路由
from qa_core.config.settings import get_settings  # noqa: E402
from qa_core.retrieval.strategy import build_retrieval_plan  # noqa: E402
from qa_core.scenarios.registry import resolve_scenario  # noqa: E402


class RetrievalPlanTest(unittest.TestCase):
    """检索策略与动态计划的完整测试套件（9 个测试方法）。

    每个测试方法验证一个明确的检索决策路径。
    命名遵循 test_<what>_<expected> 模式，测试方法本身是独立可运行的。

    测试设计原则：
      - 每个测试方法只测试一个检索决策路径（单一职责）
      - 检索计划测试本身不连接 Milvus；第 07 章改写/变体测试会调用真实 LLM
      - 参数断言用具体数字（不模糊的 >= / <=）
      - reason 标签验证（确保决策路径可追溯）
    """

    def setUp(self) -> None:
        self.scenario = resolve_scenario()

    # ==================================================================
    # 1. 直答路由应关闭检索
    # ==================================================================

    def test_direct_answer_route_disables_retrieval(self) -> None:
        """直答路由 → run_faq=False + run_doc=False + run_faq=False + run_doc=False。

        验证点：
          - decide_route("我要转人工") → direct_answer
          - 传入其 intent → build_retrieval_plan 应关闭所有检索
          - faq_direct_threshold=1.0（没有任何 FAQ 能直出）
          - reason="direct_answer_no_retrieval"
          - rerank 仍为 True（这是默认值，不影响）
        """
        # ── 第 05 章路由 ──
        route = decide_route("我要转人工")
        intent = route.intent
        self.assertIsNotNone(intent)

        # ── 第 06 章检索计划 ──
        plan = build_retrieval_plan("我要转人工", intent)

        # ── 路由断言 ──
        self.assertEqual(route.route, "direct_answer")

        # ── 检索应该被完全关闭 ──
        self.assertFalse(plan.run_faq or plan.run_doc)
        self.assertFalse(plan.run_faq)
        self.assertFalse(plan.run_doc)
        self.assertTrue(plan.rerank)  # rerank 默认 True，不影响
        self.assertEqual(plan.faq_direct_threshold, 1.0)  # 阈值拉满
        self.assertIn("direct_answer_no_retrieval", plan.reason)

    # ==================================================================
    # 2. FAQ_QUERY 进入真实检索计划
    # ==================================================================

    def test_faq_query_still_enters_real_retrieval_plan(self) -> None:
        """FAQ_QUERY → route=retrieval + FAQ 优先检索计划。

        验证点：
          - 第 05-07 章不使用本地 FAQ 答案字典
          - 标准 FAQ 问题仍进入 retrieval
          - classify_intent() 标记为 FAQ_QUERY
          - build_retrieval_plan() 生成 FAQ 优先计划
        """
        query = "报销流程是什么"
        route = decide_route(query)
        intent = classify_intent(query, history=[], scenario=self.scenario)
        plan = build_retrieval_plan(query, intent)

        self.assertEqual(route.route, "retrieval")
        self.assertIsNone(route.answer)
        self.assertEqual(intent.intent, "FAQ_QUERY")
        self.assertTrue(plan.run_faq or plan.run_doc)
        self.assertTrue(plan.run_faq)
        self.assertTrue(plan.run_doc)
        self.assertIn("faq_first", plan.reason)
        self.assertIn("short_query_guard", plan.reason)

    # ==================================================================
    # 3. Source 推断在检索阶段仍生效
    # ==================================================================

    def test_infer_source_stays_on_intent_result(self) -> None:
        """source 推断在 classify_intent 后仍保存在 IntentResult.suggested_source。

        验证点：
          - "异地入职材料需要准备哪些" → source="hr"（"入职" 关键词）
          - classify_intent 和 infer_source 返回一致的 source
          - source 不放进 RetrievalPlan（保持第 05 章设计）
        """
        query = "异地入职材料需要准备哪些"
        intent = classify_intent(query, history=[], scenario=self.scenario)

        # ── direct infer_source 和 classify_intent 一致 ──
        self.assertEqual(infer_source(query, self.scenario), "hr")
        self.assertEqual(intent.suggested_source, "hr")

    # ==================================================================
    # 4. FAQ 查询 → FAQ 优先计划
    # ==================================================================

    def test_faq_query_uses_faq_first_plan(self) -> None:
        """FAQ_QUERY → faq_first：doc 减半、阈值降低、不开启查询变体。

        验证点：
          - intent=FAQ_QUERY
          - doc_top_k=10（默认 20 减半）
          - faq_direct_threshold=0.64（默认 0.72 - 0.08）
          - use_query_variants=False（FAQ 不需要查询变体）
          - reason="faq_first"
        """
        query = "异地入职材料办理时需要准备哪些资料和审批信息"
        intent = classify_intent(query, history=[], scenario=self.scenario)
        plan = build_retrieval_plan(query, intent)

        # ── 基本检索开关 ──
        self.assertTrue(plan.run_faq or plan.run_doc)
        self.assertTrue(plan.run_faq)
        self.assertTrue(plan.run_doc)

        # ── 意图正确 ──
        self.assertEqual(intent.intent, "FAQ_QUERY")

        # ── FAQ 优先参数 ──
        self.assertEqual(plan.faq_top_k, get_settings().faq_top_k)  # 未修改
        self.assertEqual(plan.doc_top_k, 10)  # 默认 20 // 2
        self.assertEqual(plan.faq_direct_threshold, 0.64)  # 0.72 - 0.08

        # ── 查询变体：FAQ 不开启 ──
        self.assertFalse(plan.use_query_variants)

        # ── reason 标签 ──
        self.assertEqual(plan.reason, "faq_first")

    # ==================================================================
    # 5. 知识查询 → 扩大文档候选 + 查询变体
    # ==================================================================

    def test_knowledge_query_expands_doc_candidates_and_variants(self) -> None:
        """KNOWLEDGE_QUERY → knowledge_doc_enriched：扩大 doc、开启查询变体。

        验证点：
          - intent=KNOWLEDGE_QUERY
          - doc_top_k=doc_complex_query_top_k（24）
          - final_context_top_n≥5（需要更多片段拼接答案）
          - use_query_variants=True（知识查询需要多个变体覆盖不同角度）
          - reason="knowledge_doc_enriched"
        """
        query = "公司会议室预约规则在哪里查看以及需要遵守哪些流程要求"
        intent = classify_intent(query, history=[], scenario=self.scenario)
        plan = build_retrieval_plan(query, intent)

        # ── 意图正确 ──
        self.assertEqual(intent.intent, "KNOWLEDGE_QUERY")

        # ── 文档候选扩大 ──
        self.assertEqual(plan.doc_top_k, get_settings().doc_complex_query_top_k)  # 24
        self.assertEqual(plan.final_context_top_n, 5)

        # ── 查询变体开启 ──
        self.assertTrue(plan.use_query_variants)

        # ── reason 标签 ──
        self.assertEqual(plan.reason, "knowledge_doc_enriched")

    # ==================================================================
    # 6. 追问 → 扩大候选 + 提高阈值 + 开启改写
    # ==================================================================

    def test_follow_up_expands_candidates_and_raises_threshold(self) -> None:
        """FOLLOW_UP → history_aware_follow_up：扩大候选、提高阈值、开启改写。

        验证点：
          - intent=FOLLOW_UP + requires_rewrite=True
          - faq_top_k=24（至少 24 候选）
          - doc_top_k=doc_complex_query_top_k（至少 24）
          - faq_direct_threshold=0.78（追问语义模糊，不能随便直出）
          - use_query_variants=True（第 07 章改写）
          - reason="history_aware_follow_up"
        """
        query = "那审批呢"
        intent = classify_intent(query, history=[HumanMessage(content="报销流程是什么")], scenario=self.scenario)
        plan = build_retrieval_plan(query, intent)

        # ── 意图：追问 ──
        self.assertEqual(intent.intent, "FOLLOW_UP")
        self.assertTrue(intent.requires_rewrite)

        # ── 候选池扩大 ──
        self.assertEqual(plan.faq_top_k, 24)  # 默认 20 → 24
        self.assertEqual(plan.doc_top_k, get_settings().doc_complex_query_top_k)  # 24

        # ── 阈值提高 ──
        self.assertEqual(plan.faq_direct_threshold, 0.78)

        # ── 查询变体开启 ──
        self.assertTrue(plan.use_query_variants)

        # ── reason 标签 ──
        self.assertEqual(plan.reason, "history_aware_follow_up")

    # ==================================================================
    # 7. 短问题保护
    # ==================================================================

    def test_short_query_guard_raises_threshold_for_non_follow_up(self) -> None:
        """短问题（≤20字）非追问 → 提高阈值 + 收缩文档候选。

        验证点：
          - "登录" = 2 字 → is_short=True
          - FAQ_QUERY（非 FOLLOW_UP）→ 触发短问题保护
          - faq_direct_threshold ≥ 0.78（从 0.64 提高到至少 0.78）
          - doc_top_k ≤ 12（收缩到 final_context_top_n×2 以内）
          - reason 包含 "short_query_guard"
        """
        query = "登录"
        intent = classify_intent(query, history=[], scenario=self.scenario)
        plan = build_retrieval_plan(query, intent)

        # ── 意图应被 FAQ_HINTS 捕获为 FAQ_QUERY ──
        self.assertEqual(intent.intent, "FAQ_QUERY")

        # ── 短问题保护生效 ──
        self.assertGreaterEqual(plan.faq_direct_threshold, 0.78)
        self.assertLessEqual(plan.doc_top_k, 12)

        # ── reason 标签包含 short_query_guard ──
        self.assertIn("short_query_guard", plan.reason)

    # ==================================================================
    # 8. 费用类 → 更保守的策略
    # ==================================================================

    def test_pricing_category_is_more_conservative(self) -> None:
        """费用类问题 → pricing_guard：提高阈值、扩大候选、扩大上下文。

        验证点：
          - "报销费用超过5000需要谁审批" → pricing
          - doc_top_k ≥ doc_complex_query_top_k（24）
          - final_context_top_n ≥ 6
          - faq_direct_threshold ≥ 0.84（费用错误后果严重）
          - reason 包含 "pricing_guard"
        """
        query = "报销费用超过5000需要谁审批"
        intent = classify_intent(query, history=[], scenario=self.scenario)
        plan = build_retrieval_plan(query, intent)

        # ── 问题类别：pricing ──
        self.assertEqual(infer_question_category(query), "pricing")
        self.assertEqual(plan.question_category, "pricing")

        # ── 费用类保护 ──
        self.assertGreaterEqual(plan.doc_top_k, get_settings().doc_complex_query_top_k)
        self.assertGreaterEqual(plan.final_context_top_n, 6)
        self.assertGreaterEqual(plan.faq_direct_threshold, 0.84)

        # ── reason 标签包含 pricing_guard ──
        self.assertIn("pricing_guard", plan.reason)

    # ==================================================================
    # 9. 合规类 → 最高阈值保护
    # ==================================================================

    def test_compliance_category_raises_threshold_more(self) -> None:
        """合规类问题 → compliance_guard：各类别中最高的阈值。

        验证点：
          - "合同隐私条款如果违规有什么风险" → compliance
          - faq_direct_threshold ≥ 0.86（最高阈值，合规错误有法律风险）
          - reason 包含 "compliance_guard"
        """
        query = "合同隐私条款如果违规有什么风险"
        intent = classify_intent(query, history=[], scenario=self.scenario)
        plan = build_retrieval_plan(query, intent)

        # ── 问题类别：compliance ──
        self.assertEqual(plan.question_category, "compliance")

        # ── 合规类保护（阈值最高）──
        self.assertGreaterEqual(plan.faq_direct_threshold, 0.86)

        # ── reason 标签包含 compliance_guard ──
        self.assertIn("compliance_guard", plan.reason)

    # ==================================================================
    # 10. 表格类 → 精确 FAQ 直出 + 扩大候选
    # ==================================================================

    def test_table_query_prefers_table_rows_and_exact_faq_only(self) -> None:
        """表格类问题 → table_row_preferred + faq_direct_exact_only。

        验证点：
          - "材料清单里的付款金额字段是什么" → prefer_table=True
          - is_table_query 返回 True
          - faq_direct_exact_only=True（只能精确 FAQ 直出，不能靠相似分数）
          - final_context_top_n ≥ 7（需要多条文档交叉验证表格数据）
          - reason 包含 "table_row_preferred"
        """
        query = "材料清单里的付款金额字段是什么"
        intent = classify_intent(query, history=[], scenario=self.scenario)
        plan = build_retrieval_plan(query, intent)

        # ── 表格特征 ──
        self.assertTrue(is_table_query(query))
        self.assertTrue(plan.prefer_table)

        # ── 精确 FAQ 直出 ──
        self.assertTrue(plan.faq_direct_exact_only)

        # ── 扩大上下文：表格数据需要交叉验证 ──
        self.assertGreaterEqual(plan.final_context_top_n, 7)

        # ── reason 标签包含 table_row_preferred ──
        self.assertIn("table_row_preferred", plan.reason)


if __name__ == "__main__":
    # 当直接运行 python test_retrieval_plan.py 时执行所有测试
    unittest.main()
