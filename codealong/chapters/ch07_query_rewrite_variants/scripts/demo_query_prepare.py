# -*- coding: utf-8 -*-
# ============================================================================
# 第 07 章 演示脚本：查询改写与变体生成
# ============================================================================
# 这是一个命令行交互脚本，演示本章核心功能：
#   1. decide_route() — 路由决策（复用第 05 章）
#   2. classify_intent() — 意图分类（复用第 05 章）
#   3. build_retrieval_plan() — 检索计划（复用第 06 章）
#   4. rewrite_query_if_needed() — 追问改写（第 07 章新增）
#   5. generate_query_variants() — 查询变体生成（第 07 章新增）
#
# 与第 06 章 demo_retrieval_plan.py 的区别：
#   - 第 06 章：输出 route + intent + retrieval_plan
#   - 第 07 章：输出 route + intent + retrieval_plan + rewritten_query + query_variants
#   - 只有 route=retrieval 时才执行追问改写和变体生成
#
# 用法示例：
#   # 追问改写：追问被补全为完整检索问题
#   python scripts\demo_query_prepare.py "那审批呢" --history "报销流程是什么"
#
#   # 查询变体：知识查询生成同义表达
#   python scripts\demo_query_prepare.py "入职流程文档在哪里查看"
#
#   # 短结构化问题豁免：已精确的问题不生成变体
#   python scripts\demo_query_prepare.py "入职流程怎么走"
#
#   # 无需改写和变体的场景：原样输出
#   python scripts\demo_query_prepare.py "报销流程是什么"
#
# 三章串联执行流程：:
#
#   demo_query_prepare.py
#     ├─ 第 05 章：decide_route(query) → RouteDecision
#     ├─ 第 05 章：classify_intent(query, history) → IntentResult
#     ├─ 第 07 章：rewrite_query_if_needed(query, history, requires_rewrite) → 改写后问题
#     ├─ 第 06 章：build_retrieval_plan(rewritten_query, intent) → RetrievalPlan
#     └─ 第 07 章：generate_query_variants(..., allow_short_structured=FOLLOW_UP) → 变体列表
#
# 输出格式：缩进美化的 JSON，包含 query、route、intent、retrieval_plan、
# rewritten_query、query_variants 六个区
# ============================================================================

# from __future__ import annotations 使所有类型注解延时求值
from __future__ import annotations

# argparse: Python 标准命令行参数解析库
#   提供位置参数(query)和可选参数(--history)的解析
import argparse

# json: 标准 JSON 序列化库
#   json.dumps(..., ensure_ascii=False) 保证中文正常显示
#   json.dumps(..., indent=2) 提供可读的缩进格式
import json

# sys: 系统相关功能
#   sys.path.insert(0, ...) 将本章目录加入 Python 模块搜索路径
import sys

# pathlib.Path: 面向对象的文件路径操作
#   Path(__file__).resolve().parents[1] 获取本章根目录的绝对路径
from pathlib import Path
from langchain_core.messages import HumanMessage

# ── 路径设置 ──
# 当从任意目录运行此脚本时，需要确保 Python 能找到 qa_core 包。
# __file__           → scripts/demo_query_prepare.py 的路径（可能是相对路径）
# .resolve()         → 转为绝对路径
# .parents[1]        → 向上两层，即 ch07_query_rewrite_variants/ 目录
# sys.path.insert(0) → 将此目录插入模块搜索路径最前面
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

# ── 导入核心 API ──
# decide_route: 路由决策统一入口（复用第 05 章）
from qa_core.pipeline.steps import decide_route  # noqa: E402
from qa_core.scenarios.registry import resolve_scenario  # noqa: E402
from qa_core.pipeline.route import RouteDecision  # noqa: E402

# classify_intent: 意图分类统一入口（复用第 05 章）
from qa_core.intent.classifier import classify_intent  # noqa: E402

# build_retrieval_plan: 检索计划生成（复用第 06 章）
# RetrievalPlan: 检索计划结果对象
from qa_core.retrieval.strategy import RetrievalPlan, build_retrieval_plan  # noqa: E402

# rewrite_query_if_needed: 追问改写（第 07 章新增）
from qa_core.pipeline.rewrite import rewrite_query_if_needed  # noqa: E402

# generate_query_variants: 查询变体生成（第 07 章新增）
from qa_core.pipeline.query_variants import generate_query_variants  # noqa: E402


def result_to_dict(
    query: str,
    history: list[str],
    route: RouteDecision,
    plan: RetrievalPlan | None,
    rewritten_query: str | None,
    variants: list[str] | None,
) -> dict[str, object]:
    """将五层结果序列化为 JSON 友好的 dict。

    五层输出的含义：
      - query: 用户原始输入
      - history: 历史对话列表
      - route: 系统下一步怎么处理（第 05 章产出）
      - intent: 用户问题语义意图（第 05 章产出）
      - retrieval_plan: 本次检索参数计划（第 06 章产出）
      - rewritten_query: 改写后的检索问题（第 07 章产出，追问时非 None）
      - query_variants: 检索变体列表（第 07 章产出，需要变体时长度 > 1）

    Args:
        query: 用户原始输入的问题
        history: 历史对话列表
        route: decide_route() 返回的路由决策
        plan: build_retrieval_plan() 返回的检索计划
        rewritten_query: rewrite_query_if_needed() 返回的改写后问题
        variants: generate_query_variants() 返回的变体列表

    Returns:
        dict: 包含六个顶层 key — query、history、route、intent、
        retrieval_plan、rewritten_query、query_variants
    """
    intent = route.intent
    return {
        # ── 用户输入 ──
        "query": query,
        "history": history,
        # ── 第 05 章：路由层 ──
        "route": {
            "route": route.route,
            "reason": route.reason,
            "answer": route.answer,
            "intent": route.intent.as_dict() if route.intent else None,
        },
        # ── 第 05 章：意图层 ──
        "intent": intent.as_dict() if intent else None,
        # ── 第 06 章：检索计划层 ──
        "retrieval_plan": plan.as_dict() if plan else None,
        # ── 第 07 章：追问改写层 ──
        "rewritten_query": rewritten_query,
        # ── 第 07 章：查询变体层 ──
        "query_variants": variants,
    }


def main() -> None:
    """解析命令行参数 → 路由 → 意图 → 改写 → 计划 → 变体 → 输出 JSON。

    执行流程（完整串联第 05/06/07 章）：
      1. 解析命令行参数（query 必传，--history 可选）
      2. 调用 decide_route(query) — 复用第 05 章路由决策
      3. 如果 route=retrieval：
         a. classify_intent(query, history) — 复用第 05 章意图分类
         b. rewrite_query_if_needed(query, history, intent.requires_rewrite) — 第 07 章改写
         c. build_retrieval_plan(rewritten_query, intent) — 复用第 06 章检索计划
         d. generate_query_variants(..., allow_short_structured=FOLLOW_UP) — 第 07 章变体
      4. 如果 route=direct_answer → 跳过后续全部步骤
      5. 序列化为 JSON 并打印
    """
    # ── 步骤 1：构建参数解析器 ──
    parser = argparse.ArgumentParser(
        description="第 07 章：查询改写与变体生成 — 串联第 05/06/07 章检索前准备链路"
    )

    # 位置参数：用户问题（必传）
    parser.add_argument("query", help="用户输入的问题")

    # 可选参数：历史对话列表（用于演示追问改写）
    # nargs="*": 接受 0 个或多个值 → list[str]
    parser.add_argument(
        "--history",
        nargs="*",
        default=None,
        help='可选历史问题，用于演示追问改写（如：--history "报销流程是什么"）',
    )

    args = parser.parse_args()

    # ── 步骤 2：路由决策（第 05 章）──
    history = list(args.history or [])
    scenario = resolve_scenario()
    route = decide_route(args.query, scenario=scenario)

    # ── 步骤 3：仅 retrieval 时才执行后续链路 ──
    plan = None
    rewritten_query = None
    variants = None
    if route.route == "retrieval":
        # 3a. 意图分类（第 05 章）
        history_messages = [HumanMessage(content=item) for item in history]
        intent = classify_intent(args.query, history=history_messages, scenario=scenario)
        # 更新 route 的 intent 字段（decide_route 在 retrieval 时不设置 intent）
        route = RouteDecision(route=route.route, reason=route.reason, intent=intent)
        # 3b. 追问改写（第 07 章新增）— 消费 IntentResult.requires_rewrite
        rewritten_query = rewrite_query_if_needed(args.query, history_messages, intent.requires_rewrite)
        # 3c. 检索计划（第 06 章）— 基于改写后的问题生成计划
        plan = build_retrieval_plan(rewritten_query, intent)
        # 3d. 查询变体（第 07 章新增）— 消费 RetrievalPlan.use_query_variants
        variants = generate_query_variants(
            rewritten_query,
            enabled=plan.use_query_variants,
            allow_short_structured=intent.intent == "FOLLOW_UP",
        )

    # ── 步骤 4：格式化输出 ──
    # ensure_ascii=False — 中文字符不会转义为 \uXXXX
    # indent=2 — 每个嵌套层级缩进 2 空格
    print(
        json.dumps(
            result_to_dict(args.query, history, route, plan, rewritten_query, variants),
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    # 当脚本直接运行时（python demo_query_prepare.py），__name__ == "__main__"
    # 当作为模块导入时（import demo_query_prepare），__name__ == "demo_query_prepare"
    # — 此时 main() 不被调用
    main()
