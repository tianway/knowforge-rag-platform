# -*- coding: utf-8 -*-
"""第 05 章：入口路由的数据结构。

``IntentResult`` 描述"用户想问什么"（意图维度），
``RouteDecision`` 描述"系统下一步怎么处理"（路由维度）。

两个数据结构的分工：
  - IntentResult → 在 classifier.py 中生成，包含意图分类元信息
  - RouteDecision → 在 steps.py 的 decide_route() 中生成，把意图转化为系统行为决策

把它单独放在这里，是为了让 `steps.py` 专注于 `decide_route()` 的判断流程，
而不用在同一个文件中维护数据结构定义。

路由类型说明：
  - direct_answer: 已有可直接返回的文案，无需检索（问候/越界/转人工/source冲突）
  - faq_exact: 第 09/10 章以后由带 RAGQueryContext 的真实 Pipeline 调用 Milvus FAQ collection 精确命中时直接返回
  - retrieval: 需要进入完整检索+生成流程，交由后续章节处理
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from qa_core.intent.classifier import IntentResult

# 路由名称 — 三个决策路径的枚举类型
RouteName = Literal["direct_answer", "faq_exact", "retrieval"]


@dataclass(frozen=True)
class RouteDecision:
    """在线问答入口的低成本路由结果。

    这是 decide_route() 的统一返回值，告诉调用方下一步怎么做：
      - route="direct_answer" → 直接返回 answer 字段给用户
      - route="faq_exact" → 真实 FAQ collection 精确命中后直接返回 answer 字段
      - route="retrieval" → 需要调用 classify_intent() 获取精细意图，
        然后走检索计划（第 06 章）+ 混合检索（第 08 章）+ RAG 生成

    字段说明：
      - route: 路由类型（三选一）— 决定系统下一步行为
      - answer: 可直接返回的文案。direct_answer 或真实 faq_exact 时有值，
        retrieval 时为 None（答案需要后续检索+生成）
      - intent: 路由阶段的意图分类结果。direct_answer 或真实 faq_exact 时包含
        classify_direct_intent() 的返回；retrieval 时为 None
        （需由调用方用 classify_intent() 另行获取）
      - reason: 路由原因标识（如 "greeting_rule"、"faq_fast_exact_match_probe"、
        "source_boundary"、"no_deterministic_route"），
        用于日志追踪和问题排查
    """

    route: RouteName
    answer: str | None = None
    intent: IntentResult | None = None
    reason: str = ""
