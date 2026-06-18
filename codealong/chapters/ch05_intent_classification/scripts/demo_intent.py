# -*- coding: utf-8 -*-
# ============================================================================
# 第 05 章 演示脚本：意图分类与路由入口
# ============================================================================
# 这是一个命令行交互脚本，演示本章核心功能：
#   1. decide_route() — 路由决策（direct_answer / retrieval）
#   2. classify_intent() — 意图分类（六种业务意图 + source 推断）
#
# 用法示例：
#   # 基础用法：输入一个问题，查看路由和意图分类结果
#   python scripts\\demo_intent.py "你好"
#   python scripts\\demo_intent.py "报销流程是什么"
#
#   # 带历史对话：演示追问识别
#   python scripts\\demo_intent.py "那审批呢" --history "报销流程是什么"
#   python scripts\\demo_intent.py "费用呢" --history "出差需要准备什么"
#
#   # 转人工和越界演示
#   python scripts\\demo_intent.py "我要转人工处理报销问题"
#   python scripts\\demo_intent.py "请帮我预测彩票"
#
#   # source_boundary 演示：用户选了 HR，却问财务报销
#   python scripts\\demo_intent.py "报销流程是什么" --source-filter hr
#
# 输出格式：缩进美化的 JSON，包含 route、reason、answer、intent、retrieval_intent
# ============================================================================

# argparse: Python 标准命令行参数解析库
import argparse
import json
import sys
from pathlib import Path
from langchain_core.messages import HumanMessage

# ── 路径设置 ──
# 当从任意目录运行此脚本时，需要确保 Python 能找到 qa_core 包。
# __file__           → scripts/demo_intent.py 的路径（可能是相对路径）
# .resolve()         → 转为绝对路径
# .parents[1]        → 向上两层，即 ch05_intent_classification/ 目录
# sys.path.insert(0) → 将此目录插入模块搜索路径最前面
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))
from qa_core.intent.classifier import IntentResult, classify_intent
from qa_core.pipeline.route import RouteDecision
from qa_core.pipeline.steps import decide_route

def route_to_dict(route: RouteDecision, retrieval_intent: IntentResult | None = None) -> dict[str, object]:
    """将路由决策和可选的检索意图序列化为 JSON 友好的 dict。
    Args:
        route: decide_route() 返回的路由决策结果
        retrieval_intent: 当 route=retrieval 时，classify_intent() 的返回结果

    Returns:
        dict: 包含以下字段 -
          - route (str): "direct_answer" | "retrieval"
          - reason (str): 路由原因码
          - answer (str|None): 直答/FAQ 答案（retrieval 时为 null）
          - intent (dict|None): 路由阶段的意图分类结果（retrieval 时为 null）
          - retrieval_intent (dict|None): 检索阶段的意图分类（仅 retrieval 时存在）
    """
    # 构建基础字段：路由类型、原因、直答答案、路由阶段的意图
    payload: dict[str, object] = {
        "route": route.route,
        "reason": route.reason,
        "answer": route.answer,
        # route.intent 在 direct_answer 时有值，retrieval 时为 None
        "intent": route.intent.as_dict() if route.intent else None,
    }

    # ── 附加检索意图 ──
    # 只在 route=retrieval 时有值，此时 classify_intent() 已运行并返回意图分类结果
    if retrieval_intent is not None:
        payload["retrieval_intent"] = retrieval_intent.as_dict()

    return payload


def main() -> None:
    """解析命令行参数 → 执行路由判断 → (可选)意图分类 → 输出 JSON 结果。

    执行流程：
      1. 解析命令行参数（query 必传，--history 可选）
      2. 调用 decide_route(query) — 低成本路由决策
      3. 如果 route=retrieval → 调用 classify_intent() 做精细意图分类
      4. 如果 route=direct_answer → 跳过意图分类（已有答案）
      5. 序列化为 JSON 并打印
    """

    # ── 步骤 1：构建参数解析器 ──
    parser = argparse.ArgumentParser(
        description="第 05 章：意图分类与路由入口 — 判断用户问题应该直答、FAQ匹配还是进入检索"
    )

    # 位置参数：用户问题（必传）
    # argparse 自动将第一个非 - 开头的参数绑定到此
    parser.add_argument("query", help="用户输入的问题")

    # 可选参数：历史对话列表
    # --history: 参数名前缀（argparse 自动转为 args.history）
    # nargs="*": 接受 0 个或多个值 → list[str]（空时为空列表）
    # default=None: 未传时为 None，透传给 classify_intent(history=None)
    parser.add_argument(
        "--history", nargs="*", default=None,
        help='可选历史问题，用于演示追问识别（如：--history "报销流程是什么"）'
    )
    parser.add_argument(
        "--source-filter", default=None,
        help='可选业务分类，用于演示 source_boundary（如：--source-filter hr）',
    )

    # 解析命令行参数（sys.argv 自动被 argparse 读取）
    args = parser.parse_args()

    # ── 步骤 2：路由决策 ──
    # decide_route() 返回三种路由之一
    scenario = resolve_scenario()
    route = decide_route(args.query, scenario=scenario, source_filter=args.source_filter)

    # ── 步骤 3：可选的意图分类 ──
    # 只有检索路由需要进一步的意图分类
    # 本章不会本地返回 FAQ 标准答案；FAQ_QUERY 也会继续进入 retrieval 分支
    retrieval_intent = None
    if route.route == "retrieval":
        history_messages = [HumanMessage(content=item) for item in args.history or []]
        retrieval_intent = classify_intent(args.query, history=history_messages, scenario=scenario)

    # ── 步骤 4：格式化输出 ──
    # json.dumps 将 Python dict 转为 JSON 字符串
    # ensure_ascii=False — 中文字符不会转义为 \uXXXX
    # indent=2 — 每个嵌套层级缩进 2 空格
    print(json.dumps(
        route_to_dict(route, retrieval_intent),
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    # 当脚本直接运行时（python demo_intent.py），__name__ == "__main__"
    # 当作为模块导入时（import demo_intent），__name__ == "demo_intent"
    # — 此时 main() 不被调用
    main()
