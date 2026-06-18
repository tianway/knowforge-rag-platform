"""第 05 章 QA Core 包 — 意图分类与问答路由核心模块。

本章聚焦于 RAG 系统的第一道关卡：在检索之前先判断用户意图，
从而决定是直接回答（问候/转人工/超出范围）、source 边界提示，
还是进入后续真实检索+生成流程。

这是跟敲项目的起点章节。后续第 06~10 章会在本章基础上逐步添加：
  - 第 06 章：消费 IntentResult 生成检索计划（RetrievalPlan）
  - 第 07 章：消费 requires_rewrite 做追问改写
  - 第 08 章：消费 suggested_source 做混合检索 source 过滤

子包结构：
  - intent: 意图分类器（classifier.py），包含规则版直答和检索意图判断
  - scenarios: 场景定义（registry.py）和前置处理（boundary.py）
  - pipeline: 在线路由步骤（steps.py），串联意图 → 路由决策

快速入手 —— 从一个 demo 脚本开始：:

    cd codealong/chapters/ch05_intent_classification
    python scripts/demo_intent.py "你好"
    python scripts/demo_intent.py "报销流程是什么"

对外最常用 API（从子包导入）：:

    from qa_core.pipeline.steps import decide_route
    from qa_core.intent.classifier import classify_intent
    from qa_core.scenarios.registry import ScenarioDefinition, DEFAULT_SCENARIO, resolve_scenario
"""
