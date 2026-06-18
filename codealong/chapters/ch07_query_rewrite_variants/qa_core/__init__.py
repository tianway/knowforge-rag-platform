"""第 07 章 QA Core 包 — 查询改写与变体生成。

本章在第 06 章已经生成 RetrievalPlan 的基础上，继续完成检索前最后一步：
把追问改写成独立检索问题，并按需生成少量查询变体。

本章不连接 Milvus，不真正召回文档。它只回答两个问题：

    如果这是追问，应该用什么完整问题去检索？
    如果检索计划打开查询变体，应该额外生成哪些等价表达？

章节增量关系：:

    第 05 章              第 06 章                  第 07 章（本章）             第 08 章
    ────────              ────────                  ───────────────              ────────
    decide_route()  ──→   build_retrieval_plan() ──→ rewrite_query_if_needed() ──→ Milvus 检索
    classify_intent()     RetrievalPlan             generate_query_variants()     search_many()

子包结构（增量变化）：
  - intent: 沿用第 06 章
  - scenarios: 沿用第 06 章
  - retrieval: 沿用第 06 章的 RetrievalPlan
  - pipeline: 第 07 章新增 rewrite.py 和 query_variants.py

快速入手 —— 从 demo 脚本开始：:

    cd codealong/chapters/ch07_query_rewrite_variants
    python scripts/demo_query_prepare.py "那审批呢" --history "报销流程是什么"
    python scripts/demo_query_prepare.py "入职流程怎么走"

对外最常用 API（从子包导入）：:

    from qa_core.pipeline.steps import decide_route
    from qa_core.intent.classifier import classify_intent
    from qa_core.retrieval.strategy import build_retrieval_plan, RetrievalPlan, RetrievalSettings
    from qa_core.pipeline.rewrite import rewrite_query_if_needed
    from qa_core.pipeline.query_variants import generate_query_variants
"""
