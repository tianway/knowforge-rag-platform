# -*- coding: utf-8 -*-
"""第 05 章：入口路由。

decide_route() 只回答一个问题：当前问题要不要进入检索？

它不会一上来就做精细的意图分类，而是先用最低成本的规则判断
能不能直接结束。只有三种规则都无法命中时，才返回 route=retrieval，
让调用方继续执行 classify_intent() 和第 06 章的检索计划。

执行顺序（重要：不能随意调整）：

  1. classify_direct_intent() — 直答规则
     问候/感谢/越界/转人工/空问题 → 直接返回 answer，跳过一切检索

  2. detect_boundary_answer() — source 边界检测
     用户选了 hr 却问报销 → 提示切换分类再查，避免答非所问

  3. FAQ 快路径前置判断 — should_try_faq_fast_path
     短问题 + FAQ 特征 → 标记为适合优先查 FAQ；真实 FAQ 命中从第 08 章 Milvus 接入

  4. retrieval — 进入后续 RAG 检索
     以上都不满足 → 调用 classify_intent() + build_retrieval_plan() + Milvus 检索

关键设计原则：
  - "先低成本、再高成本"：规则直答(零成本) → FAQ 快路径判断 → 检索链路(第 08 章 Milvus)
  - "防御性路由"：source_boundary 在 FAQ 之前检测，防止用错误分类回答
  - source_filter 合法性在入口即校验，非法值直接拒绝
"""

from __future__ import annotations

from qa_core.config.rules import get_rule_config
from qa_core.intent.classifier import IntentResult, classify_direct_intent, infer_source
from qa_core.pipeline.route import RouteDecision
from qa_core.scenarios.registry import ScenarioDefinition, resolve_scenario

# ============================================================================
# Source 校验
# ============================================================================


def validate_source_filter(source_filter: str | None, scenario: ScenarioDefinition) -> None:
    """校验前端传入的 source 是否属于当前场景的 valid_sources。

    这是入口的第一道安全校验：前端传入的 source_filter 必须在场景白名单中。
    非法值直接 raise ValueError，不进入后续路由判断。
    """
    if source_filter and source_filter not in scenario.valid_sources:
        raise ValueError(f"无效的业务分类：{source_filter}")


def _resolve_active_scenario(scenario: ScenarioDefinition | str | None = None) -> ScenarioDefinition:
    """解析场景参数，兼容调用方传入场景对象或场景 ID。"""
    if isinstance(scenario, ScenarioDefinition):
        return scenario
    return resolve_scenario(scenario)


# ============================================================================
# FAQ 快路径 — 前置判断
# ============================================================================


def should_try_faq_fast_path(query: str, scenario: ScenarioDefinition | None = None) -> bool:
    """短问题且像标准问答时，标记为适合优先查 FAQ。

    三个判断条件（全部满足才返回 True）：
      1. 非空
      2. ≤ rules.toml 中配置的 max_chars（排除不适合快路径的长复合问题）
      3. 不含换行符（排除多问题粘贴）
      4. rules.toml 中的 FAQ hints 命中 或 infer_source 能推断出 source

    infer_source 作为补充条件：即使没有 FAQ 句式，只要能明确 source 的
    短问题也值得让后续链路优先查 FAQ collection。
    """
    active_scenario = _resolve_active_scenario(scenario)
    rules = get_rule_config().faq_fast_path
    compact_query = (query or "").strip()
    if not compact_query or len(compact_query) > rules.max_chars or "\n" in compact_query:
        return False
    return bool(rules.hint_matches(compact_query) or infer_source(compact_query, active_scenario))


# ============================================================================
# Source 边界检测
# ============================================================================


def detect_boundary_answer(
    query: str,
    scenario: ScenarioDefinition | None = None,
    source_filter: str | None = None,
) -> str | None:
    """用户选了 source，但问题明显命中另一个 source 时返回提示文案。

    这是"防御性设计"的一环：用户在页面上选了 hr 分类却问报销问题，
    直接按 hr 检索 → 返回的是 HR 资料 → 答非所问。
    先在这里检测 → 提示用户切换分类再查 → 避免错误回答。

    本章做最小可理解版本，只判断"是否明显命中另一个 source"：
      - 没有 source_filter：不提示（用户没选分类）
      - 问题没命中任何 source：不提示（无据可查）
      - 命中和用户选择一致：不提示（分类正确）
      - 命中和用户选择不同：提示切换（可能存在 source 冲突）

    复杂的得分、阈值、安全豁免留到完整项目。
    返回 None 表示没有 source 冲突，继续正常路由。
    """
    if not source_filter:
        return None

    active_scenario = _resolve_active_scenario(scenario)
    matched_source = infer_source(query, active_scenario)
    if not matched_source or matched_source == source_filter:
        return None

    return (
        f"当前选择的是「{source_filter}」，但这个问题更像「{matched_source}」分类。"
        "为避免按错误资料回答，请切换分类后再查询。"
    )


# ============================================================================
# 统一入口 — decide_route
# ============================================================================


def decide_route(
    query: str,
    scenario: ScenarioDefinition | None = None,
    source_filter: str | None = None,
) -> RouteDecision:
    """入口路由：决定直答、source 提示、FAQ 命中或进入检索。

    这是问答系统第一阶段的唯一入口，被 demo 脚本和 API handler 调用。

    四级路由（按序执行，先命中先返回）：:

        decide_route(query, source_filter)
          │
          ├─ 1. classify_direct_intent(query)
          │     命中 → route=direct_answer（提示文案/联系方式/拒绝说明）
          │     未命中 ↓
          │
          ├─ 2. detect_boundary_answer(query, source_filter)
          │     冲突 → route=direct_answer（提示切换分类）
          │     无冲突 ↓
          │
          ├─ 3. should_try_faq_fast_path
          │     只判断是否值得优先查 FAQ，不在本章产生答案
          │     ↓
          │
          └─ 4. route=retrieval
                需要继续：classify_intent() + build_retrieval_plan() + 检索

    参数：
      - query: 用户输入的自然语言问题
      - scenario: 业务场景配置（可选，默认解析 enterprise_knowledge）
      - source_filter: 前端传入的数据源分类（可选，用于 source 边界检测）

    返回：
      RouteDecision — route/answer/intent/reason 四字段
    """
    active_scenario = _resolve_active_scenario(scenario)

    # ── 入口校验：source_filter 白名单 ──
    validate_source_filter(source_filter, active_scenario)

    # ── 第 1 层：规则引擎直答 ──
    # 这里只调 classify_direct_intent，不调完整的 classify_intent
    # 因为 decide_route 只需判断"能不能直接回答"，不需要精细意图
    direct_intent = classify_direct_intent(query, active_scenario)
    if direct_intent and direct_intent.direct_answer:
        return RouteDecision(
            route="direct_answer",
            answer=direct_intent.direct_answer,
            intent=direct_intent,
            reason=direct_intent.reason,
        )

    # ── 第 2 层：source 边界检测 ──
    # 在 FAQ 之前检测——防止用户选错分类时 后续 FAQ 检索命中错误的 source 资料
    boundary_answer = detect_boundary_answer(query, active_scenario, source_filter)
    if boundary_answer:
        intent = IntentResult(
            intent="OUT_OF_SCOPE",
            direct_answer=boundary_answer,
            confidence=0.99,    # source 明确不匹配时高置信
            reason="source_boundary",
        )
        return RouteDecision(
            route="direct_answer",
            answer=boundary_answer,
            intent=intent,
            reason="source_boundary",
        )

    # ── 第 3 层：FAQ 快路径前置判断 ──
    # 本章只能判断"是否值得优先查 FAQ"；真实 FAQ 命中必须等第 08 章接入 Milvus 后执行。
    _ = should_try_faq_fast_path(query, active_scenario)

    # ── 第 4 层：进入检索链路 ──
    # 调用方应继续执行：classify_intent() → build_retrieval_plan()（第 06 章）
    # → Milvus 混合检索（第 08 章）
    return RouteDecision(route="retrieval", reason="no_deterministic_route")
