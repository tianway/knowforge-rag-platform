"""第 12 章 QA Core 包 — FastAPI 服务化与 API 层。

本章将第 11 章完成的 RAG Pipeline 封装为 FastAPI Web 服务，
对外暴露 RESTful API 端点，同时引入 API 层的请求/响应模型、
异常处理和用户反馈收集。

核心变化：
  - 根目录 app.py：FastAPI 应用入口（create_app 工厂函数）
  - qa_core/schemas.py：Pydantic 请求/响应模型（QueryRequest、
    FeedbackRequest、RetrievalDebugRequest 等）
  - qa_core/api/chat.py：问答与检索调试 API 路由
  - qa_core/api/error_handlers.py：统一异常处理与错误响应格式
  - qa_core/api/service_context.py：API payload → QAService 参数的映射
  - qa_core/memory/feedback.py：用户反馈存储（FeedbackStore）

章节增量关系：

    第 11 章                              第 12 章（本章）
    ────────                              ────────────────
    pipeline/rag.stream_query()    ──→    api/chat.websocket_endpoint()
    prompts/selector               ──→    （通过 QAService 间接消费）
    （无）                          ──→    FastAPI app + schemas + error_handlers

子包结构（增量变化）：
  - intent/scenarios/retrieval/governance/llm/prompts/pipeline: 沿用第 11 章
  - api: 第 12 章新增 — chat.py、error_handlers.py、service_context.py
  - memory: 新增 feedback.py（用户反馈记忆 Store）
  - schemas.py: 第 12 章新增 — Pydantic 模型定义

快速入手 —— 从 demo 脚本开始：

    cd codealong/chapters/ch12_fastapi_service
    python scripts/demo_api_payload.py "入职流程查询" --source-filter hr

对外最常用 API（从子包导入）：

    from qa_core.api.service_context import QueryServiceContext
    from qa_core.application.service import QAService
    from qa_core.api.service_context import QueryServiceContext
    from qa_core.schemas import QueryRequest, FeedbackRequest
"""
