"""第 06 章 QA Core 包 — 检索策略与动态计划。

本章在第 05 章完成入口路由和意图分类的基础上，继续实现 ``route="retrieval"``
后面的下一步：把 IntentResult 转成一份可执行的 RetrievalPlan（检索计划）。

本章不连接 Milvus，不真正召回文档。它只回答一个问题：

    如果这个问题需要检索，系统应该怎么检索？

三章增量关系：:

    第 05 章                    第 06 章（本章）              第 08 章
    ────────                    ────────────────              ────────
    decide_route()     ──→      decide_route()       ──→     （复用）
    classify_intent()  ──→      classify_intent()    ──→     （复用）
                                build_retrieval_plan() ──→   执行 Milvus 混合检索
                                RetrievalPlan                 消费 plan 参数

子包结构（增量变化）：
  - intent: 沿用第 05 章（classifier.py, types.py, rules.py），新增 question_category.py
  - scenarios: 沿用第 05 章（registry.py, boundary.py）
  - pipeline: 沿用第 05 章（steps.py, route.py）
  - retrieval: 第 06 章新增 — 检索计划生成（strategy.py）

快速入手 —— 从 demo 脚本开始：:

    cd codealong/chapters/ch06_retrieval_strategy
    python scripts/demo_retrieval_plan.py "异地入职材料办理时需要准备哪些资料和审批信息"
    python scripts/demo_retrieval_plan.py "那审批呢" --history "报销流程是什么"

对外最常用 API（从子包导入）：:

    from qa_core.pipeline.steps import decide_route
    from qa_core.intent.classifier import classify_intent
    from qa_core.retrieval.strategy import build_retrieval_plan, RetrievalPlan, RetrievalSettings
"""
