"""第 10 章 QA Core 包 — RAG Pipeline 重构与上下文构建。

本章对第 09 章的 QAService 进行架构升级：将编排逻辑从
application/service.py 中抽离到 pipeline/rag.py，
同时引入 RAGQueryContext（请求运行上下文）和事件流机制，
为后续章节（Prompt 工程、API 化、观测）铺设基础。

核心变化：
  - pipeline/rag.py：独立的 stream_query() 和 debug_retrieval()
  - pipeline/runtime.py：RAGQueryContext 携带计时、阶段、trace 信息
  - pipeline/events.py：标准化的事件构造函数（start/status/token/end/error）
  - pipeline/context.py：检索结果到 LLM 上下文的构建（build_context）
  - pipeline/retrieval_steps.py：检索执行步骤函数（search_faq/search_doc）

章节增量关系：

    第 09 章                              第 10 章（本章）                 第 11 章
    ────────                              ────────────────                ────────
    QAService.stream_query()       ──→    pipeline/rag.stream_query() ──→ 注入 PromptProfile
    QAService._search()            ──→    retrieval_steps.search_faq()
    QAService._build_context()     ──→    context.build_context()
    （无）                          ──→    runtime.RAGQueryContext      ──→  消费 prompt_profile

子包结构（增量变化）：
  - intent/scenarios/retrieval/governance/llm/prompts/memory: 沿用第 09 章
  - pipeline: 第 10 章大幅扩展 — rag.py（主流程）、runtime.py（运行上下文）、
    events.py（事件构造）、context.py（上下文构建）、retrieval_steps.py（检索步骤）
  - application/service.py: 简化为委托层

快速入手 —— 从 demo 脚本开始：

    cd codealong/chapters/ch10_rag_pipeline
    python scripts/demo_rag_pipeline.py "入职需要哪些材料" --source-filter hr

对外最常用 API（从子包导入）：

    from qa_core.pipeline.rag import stream_query, debug_retrieval
    from qa_core.pipeline.runtime import create_query_context
    from qa_core.pipeline.context import build_context
    from qa_core.application.factory import get_qa_service
"""
