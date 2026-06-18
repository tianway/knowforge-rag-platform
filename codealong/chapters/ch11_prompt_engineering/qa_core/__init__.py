"""第 11 章 QA Core 包 — Prompt 工程与回答生成。

本章在第 10 章 RAG Pipeline 的基础上，补齐了从检索结果到最终回答的
最后一块拼图：Prompt 模板体系。

核心变化：
  - prompts/templates.py：按意图分类（FAQ/KNOWLEDGE/FOLLOW_UP）和
    问题类别（pricing/compliance）的专用 System/User Prompt 模板
  - prompts/profiles.py：PromptProfile 数据类，封装 system_template、
    user_template 和 category 信息
  - prompts/selector.py：build_answer_prompt_profile() 根据意图和
    问题类别自动选择最合适的 Prompt 配置
  - pipeline/steps.py：prepare_retrieval() 注入 prompt_profile

章节增量关系：

    第 10 章                              第 11 章（本章）
    ────────                              ────────────────
    pipeline/rag.stream_query()    ──→    （消费 prompt_profile 生成回答）
    context.build_context()        ──→    （复用）
    runtime.RAGQueryContext        ──→    注入 prompt_profile 字段
    （无）                          ──→    prompts/profiles.py + selector.py

子包结构（增量变化）：
  - intent/scenarios/retrieval/governance/llm/memory: 沿用第 10 章
  - pipeline: prepare_retrieval() 新增 prompt_profile 选择逻辑
  - prompts: 第 11 章大幅扩展 — templates.py（全部模板）、
    profiles.py（PromptProfile 定义）、selector.py（选择器）

快速入手 —— 从 demo 脚本开始：

    cd codealong/chapters/ch11_prompt_engineering
    python scripts/demo_prompt_profile.py "异地入职需要哪些材料" --source-filter hr
    python scripts/demo_prompt_profile.py "报销超过多少需要审批" --source-filter finance

对外最常用 API（从子包导入）：

    from qa_core.prompts.selector import build_answer_prompt_profile
    from qa_core.prompts.profiles import PromptProfile, PROMPT_PROFILES
    from qa_core.prompts.templates import ANSWER_SYSTEM_PROMPT, ANSWER_USER_TEMPLATE
    from qa_core.pipeline.rag import stream_query
"""
