# -*- coding: utf-8 -*-
"""第 09 章演示：用 QAService 串起第 05~08 章全部能力。

本章是跟敲项目的关键转折点 —— 从"零件"到"组装"。
QAService 将前面四章构建的独立模块串联为一个完整的问答服务：

  内部调用链：
    validate_source()    → 校验 source_filter 合法性
    classify_intent()    → 意图分类
    decide_route()      → 入口路由（直答/FAQ 快路径/检索）
    build_retrieval_plan() → 生成检索计划
    rewrite + variants  → 查询改写与变体生成
    search_faq + search_doc → 混合检索
    build_context       → 构建 LLM 上下文（ch10 章节起）

  QAService 对外暴露两种模式：
    stream_query()      → 流式问答（逐 token 输出事件）
    debug_retrieval()   → 检索诊断（只返回检索结果，不生成回答）

使用示例：

    # 流式问答
    python scripts/demo_qa_service.py "入职流程是什么"

    # 指定 source 过滤
    python scripts/demo_qa_service.py "报销流程" --source finance

    # 检索诊断模式 —— 不调用 LLM，只看检索结果
    python scripts/demo_qa_service.py "入职需要哪些材料" --debug
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# ── 路径设置 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.application.factory import get_qa_service  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="第 09 章：QAService 核心编排演示")
    parser.add_argument("query", help="用户问题")
    parser.add_argument("--source", default=None, help="source_filter，如 finance/hr/it")
    parser.add_argument("--session-id", default="demo-session", help="会话 ID（用于对话历史管理）")
    parser.add_argument("--kb-version", default=None, help="知识库版本；默认使用当前 active 版本")
    parser.add_argument("--debug", action="store_true", help="检索诊断模式：只输出检索结果，不调用 LLM")
    args = parser.parse_args()

    # ── 获取 QAService 单例 ──
    service = get_qa_service()

    if args.debug:
        # 检索诊断模式：返回意图分类 + 检索结果，用于调试
        payload = service.debug_retrieval(
            args.query,
            source_filter=args.source,
            session_id=args.session_id,
            kb_version=args.kb_version,
        )
    else:
        # 流式问答模式：返回 SSE 风格事件列表 [start, status, token, ..., end]
        payload = list(
            service.stream_query(
                args.query,
                source_filter=args.source,
                session_id=args.session_id,
                kb_version=args.kb_version,
            )
        )

    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
