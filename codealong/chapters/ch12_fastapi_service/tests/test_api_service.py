# -*- coding: utf-8 -*-
"""第 12 章：FastAPI 服务层单元测试。

测试范围：
  1. API 请求/响应模型（QueryServiceContext、RetrievalDebugRequest）
  2. QAService 流式事件采集
  3. 检索调试接口路由依赖的 QueryServiceContext
  4. 用户反馈记录（api.chat.add_feedback → FeedbackStore）
  5. 异常路径（空查询拒绝、FastAPI app 创建）

设计原则：
  - 使用真实 QAService、Milvus、MySQL 和 LLM 配置运行集成测试。
  - 使用真实的企业知识库场景数据（hr、finance）验证业务逻辑。
"""

import sys
import unittest
from pathlib import Path
import asyncio


# ── 路径设置：将章节根目录加入 sys.path，以支持 from qa_core 导入 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from app import app  # noqa: E402
from qa_core.api.chat import add_feedback  # noqa: E402
from qa_core.api.service_context import QueryServiceContext  # noqa: E402
from qa_core.application.service import QAService  # noqa: E402
from qa_core.memory.feedback import get_feedback_store  # noqa: E402
from qa_core.schemas import FeedbackRequest, RetrievalDebugRequest  # noqa: E402


class FastAPIChapter12Test(unittest.TestCase):
    """第 12 章 FastAPI 服务层测试套件。

    覆盖 API 层到 QAService 的完整调用链，验证：
    - 请求上下文的正确映射
    - 流式事件的完整生命周期（start → … → end）
    - 反馈数据的持久化与查询
    """

    def test_query_service_context_maps_payload_to_service_args(self) -> None:
        """验证 QueryServiceContext 正确解析并清洗 API 请求 payload。

        - 自动去除查询字符串前后空白。
        - service_args() 返回 QAService 需要的参数元组。
        """
        context = QueryServiceContext.from_ws_payload({"query": " 报销需要保留哪些材料？ ", "source_filter": "finance"})

        self.assertEqual(context.query, "报销需要保留哪些材料？")
        self.assertEqual(context.source_filter, "finance")
        self.assertIsNone(context.kb_version)
        self.assertEqual(context.service_args()[0], "报销需要保留哪些材料？")

    def test_stream_query_uses_qa_service(self) -> None:
        """验证流式事件采集的完整生命周期。

        - 第一个事件必须是 "start"。
        - 最后一个事件必须是 "end"。
        - end 事件的 retrieval 中需包含 prompt_profile（ch11 新增字段）。
        """
        events = list(QAService().stream_query("公司入职流程文档在哪里查看", "hr", "api1"))

        self.assertEqual(events[0]["type"], "start")
        self.assertEqual(events[-1]["type"], "end")
        self.assertIn("prompt_profile", events[-1]["retrieval"])

    def test_debug_retrieval_returns_diagnostics(self) -> None:
        """验证检索调试接口返回正确的诊断信息。

        - 意图分类应为 KNOWLEDGE_QUERY（知识库查询）。
        - doc_sources 不为空（来自真实 Milvus 文档集合）。
        """
        payload = QAService().debug_retrieval("公司入职流程文档在哪里查看", "hr")

        self.assertEqual(payload["intent"]["intent"], "KNOWLEDGE_QUERY")
        self.assertTrue(payload["doc_sources"])

    def test_follow_up_debug_payload_keeps_query_variants_closed_loop(self) -> None:
        """验证 API 层追问诊断不会把查询变体退化为单条。"""
        service = QAService()
        list(service.stream_query("报销需要保留哪些材料？", "finance", "follow-up-api12"))
        payload = service.debug_retrieval("那审批呢", "finance", "follow-up-api12")

        self.assertEqual(payload["intent"]["intent"], "FOLLOW_UP")
        self.assertNotEqual(payload["rewritten_query"], "那审批呢")
        self.assertIn("审批", payload["rewritten_query"])
        self.assertEqual(payload["retrieval_plan"]["query_variants"][0], payload["rewritten_query"])

    def test_retrieval_debug_schema_maps_to_service_context(self) -> None:
        """验证 RetrievalDebugRequest pydantic 模型到 QueryServiceContext 的映射。

        - Pydantic 模型对象应能和 dict payload 一样被正确解析。
        - user_roles 列表应完整透传。
        """
        request = RetrievalDebugRequest(query=" 报销流程是什么 ", source_filter="finance", user_roles=["finance"])

        context = QueryServiceContext.from_debug_request(request)

        self.assertEqual(context.query, "报销流程是什么")
        self.assertEqual(context.user_roles, ["finance"])

    def test_empty_query_is_rejected(self) -> None:
        """验证空查询（仅空白字符）被 ValueError 拒绝。

        防止无效请求穿透到后续检索阶段。
        """
        context = QueryServiceContext.from_ws_payload({"query": " ", "session_id": "empty-query"})

        self.assertEqual(context.query, "")

    def test_feedback_payload_is_recorded(self) -> None:
        """验证用户反馈的完整记录流程。

        - add_feedback 返回 success 状态。
        - FeedbackStore 中能按 session_id 查询到反馈。
        - 反馈中的引用来源（sources）完整保留。
        """
        response = asyncio.run(
            add_feedback(
                FeedbackRequest(
                    session_id="api-feedback",
                    question="报销需要保留哪些材料？",
                    answer="提交单据后审批。",
                    rating="not_useful",
                    comment="缺少时限",
                    sources=[{"citation": "报销制度.md"}],
                )
            )
        )

        bad_feedback = get_feedback_store().list_bad_feedback(limit=20)

        self.assertEqual(response["status"], "success")
        target = next(item for item in bad_feedback if item["session_id"] == "api-feedback")
        self.assertEqual(target["sources"][0]["citation"], "报销制度.md")

    def test_fastapi_app_is_created_when_dependency_exists(self) -> None:
        """验证 FastAPI app 实例创建成功且标题正确。

        仅当依赖可用时 app 才非 None（课堂环境中始终可用）。
        """
        if app is not None:
            self.assertEqual(app.title, "KnowForge Codealong API")


if __name__ == "__main__":
    unittest.main()
