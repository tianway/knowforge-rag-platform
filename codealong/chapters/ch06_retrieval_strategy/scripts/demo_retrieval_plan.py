# -*- coding: utf-8 -*-
# ============================================================================
# 第 06 章 演示脚本：检索策略与动态计划
# ============================================================================
# 这是一个命令行交互脚本，演示本章核心功能：
#   1. decide_route() — 路由决策（复用第 05 章，只处理 route=retrieval 分支）
#   2. classify_intent() — 意图分类（复用第 05 章，得到 IntentResult）
#   3. build_retrieval_plan() — 检索计划（本章新增，将 IntentResult 转为 RetrievalPlan）
#
# 与第 05 章 demo_intent.py 的区别：
#   - 第 05 章：输出 route + intent
#   - 第 06 章：输出 route + intent + retrieval_plan（三层完整展示）
#   - 只有 route=retrieval 时才生成 retrieval_plan
#
# 用法示例：
#   # FAQ 优先计划
#   python scripts\demo_retrieval_plan.py "异地入职材料办理时需要准备哪些资料和审批信息"
#
#   # 知识查询扩大文档候选
#   python scripts\demo_retrieval_plan.py "公司会议室预约规则在哪里查看以及需要遵守哪些流程要求"
#
#   # 追问扩充候选 + 打开改写
#   python scripts\demo_retrieval_plan.py "那审批呢" --history "报销流程是什么"
#
#   # 费用类保护
#   python scripts\demo_retrieval_plan.py "报销费用超过5000需要谁审批"
#
#   # 表格类偏好
#   python scripts\demo_retrieval_plan.py "材料清单里的付款金额字段是什么"
#
# 输出格式：缩进美化的 JSON，包含 route、intent、source_filter、retrieval_plan 四个区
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
# __file__           → scripts/demo_retrieval_plan.py 的路径（可能是相对路径）
# .resolve()         → 转为绝对路径
# .parents[1]        → 向上两层，即 ch06_retrieval_strategy/ 目录
# sys.path.insert(0) → 将此目录插入模块搜索路径最前面
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

# ── 导入核心 API ──
# decide_route: 路由决策统一入口（复用第 05 章）
from qa_core.pipeline.steps import decide_route
from qa_core.pipeline.route import RouteDecision

# classify_intent: 意图分类统一入口（复用第 05 章）
from qa_core.intent.classifier import IntentResult, classify_intent

# build_retrieval_plan: 检索计划生成（第 06 章新增）
# RetrievalPlan: 检索计划结果对象
from qa_core.retrieval.strategy import RetrievalPlan, build_retrieval_plan


def result_to_dict(
    route: RouteDecision,
    intent: IntentResult | None,
    plan: RetrievalPlan | None,
) -> dict[str, object]:
    """将路由、意图、检索计划三层结果序列化为 JSON 友好的 dict。

    三层输出的含义：
      - route: 系统下一步怎么处理（direct_answer / retrieval）
      - intent: 用户问题语义上属于哪类（GREETING / FAQ_QUERY / KNOWLEDGE_QUERY…）
      - retrieval_plan: 如果 route=retrieval，这次检索应该用什么参数
      - source_filter: 从 intent 中提取 suggested_source，第 08 章用于 Milvus 过滤

    Args:
        route: decide_route() 返回的路由决策结果
        intent: classify_intent() 返回的意图分类结果（route=retrieval 时存在）
        plan: build_retrieval_plan() 返回的检索计划（route=retrieval 时存在）

    Returns:
        dict: 包含以下四个顶层 key —
          - route (dict): 路由层信息（route / reason / answer / intent）
          - intent (dict|None): 意图分类完整字段
          - source_filter (str|None): 推断的数据源（如 "finance"）
          - retrieval_plan (dict|None): 检索计划的全部 15 个字段
    """
    return {
        # ── 路由层：系统动作 + 直答答案（如有）──
        "route": {
            "route": route.route,
            "reason": route.reason,
            "answer": route.answer,
            # route.intent：在 direct_answer 时由 decide_route 直接产出
            "intent": route.intent.as_dict() if route.intent else None,
        },
        # ── 意图层：classify_intent() 的完整输出 ──
        "intent": intent.as_dict() if intent else None,
        # ── Source 推断：第 08 章混合检索时用于 source 过滤 ──
        "source_filter": intent.suggested_source if intent else None,
        # ── 检索计划层：build_retrieval_plan() 的完整输出 ──
        "retrieval_plan": plan.as_dict() if plan else None,
    }


def main() -> None:
    """解析命令行参数 → 路由判断 → 意图分类 → 检索计划 → 输出 JSON。

    执行流程：
      1. 解析命令行参数（query 必传，--history 可选）
      2. 调用 decide_route(query) — 复用第 05 章的低成本路由决策
      3. 如果 route=retrieval：
         a. 调用 classify_intent(query, history) — 复用第 05 章的意图分类
         b. 调用 build_retrieval_plan(query, intent) — 第 06 章新增的检索计划
      4. 如果 route=direct_answer → 跳过检索计划（已有答案）
      5. 序列化为 JSON 并打印

    这个流程体现了第 06 章和第 05 章的增量关系：
      - 先跑第 05 章的 decide_route() 和 classify_intent()
      - 只有在 route=retrieval 时才进入第 06 章的 build_retrieval_plan()
      - direct_answer 不生成检索计划（不需要检索）
    """

    # ── 步骤 1：构建参数解析器 ──
    parser = argparse.ArgumentParser(
        description="第 06 章：检索策略与动态计划 — 生成基于意图和问题特征的检索参数"
    )

    # 位置参数：用户问题（必传）
    parser.add_argument("query", help="用户输入的问题")

    # 可选参数：历史对话列表（用于演示追问检索计划）
    # nargs="*": 接受 0 个或多个值 → list[str]
    parser.add_argument(
        "--history", nargs="*", default=None,
        help='可选历史问题，用于演示追问检索计划（如：--history "报销流程是什么"）'
    )

    args = parser.parse_args()

    # ── 步骤 2：路由决策（复用第 05 章）──
    scenario = resolve_scenario()
    route = decide_route(args.query, scenario=scenario)

    # ── 步骤 3：仅 retrieval 时才执行后续分类和计划 ──
    # 本章不会本地返回 FAQ 标准答案；FAQ_QUERY 也会生成真实检索计划
    intent = None
    plan = None
    if route.route == "retrieval":
        # 3a. 意图分类（复用第 05 章）
        history_messages = [HumanMessage(content=item) for item in args.history or []]
        intent = classify_intent(args.query, history=history_messages, scenario=scenario)
        # 3b. 检索计划生成（第 06 章新增）
        plan = build_retrieval_plan(args.query, intent)

    # ── 步骤 4：格式化输出 ──
    # ensure_ascii=False — 中文字符不会转义为 \uXXXX
    # indent=2 — 每个嵌套层级缩进 2 空格
    print(json.dumps(
        result_to_dict(route, intent, plan),
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    # 当脚本直接运行时（python demo_retrieval_plan.py），__name__ == "__main__"
    # 当作为模块导入时（import demo_retrieval_plan），__name__ == "demo_retrieval_plan"
    # — 此时 main() 不被调用
    main()
