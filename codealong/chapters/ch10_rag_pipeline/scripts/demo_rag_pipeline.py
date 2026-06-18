# -*- coding: utf-8 -*-
"""第 10 章演示：RAG Pipeline 主流程事件。

本章将第 09 章 QAService 内部的编排逻辑重构为独立的 pipeline/rag.py，
同时引入 RAGQueryContext（请求运行上下文）和标准化事件流。

  新架构要点：
    pipeline/rag.py         —— 独立的 stream_query() / debug_retrieval()
    pipeline/runtime.py     —— RAGQueryContext 携带计时、阶段、trace 信息
    pipeline/events.py      —— 标准化事件构造（start/status/token/end/error）
    pipeline/context.py     —— 检索结果 → LLM 上下文构建
    pipeline/retrieval_steps.py —— 检索执行步骤函数

  SSE 事件流格式：
    {"type": "start"}       —— 请求开始
    {"type": "status", ...} —— 阶段状态更新
    {"type": "token", ...}  —— LLM 逐 token 输出
    {"type": "end", ...}    —— 请求结束（含 retrieval 诊断摘要）

使用示例：

    # 流式问答
    python scripts/demo_rag_pipeline.py "入职需要哪些材料" --source hr

    # 检索诊断
    python scripts/demo_rag_pipeline.py "报销流程" --debug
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
    parser = argparse.ArgumentParser(description="第 10 章：RAG Pipeline 主流程演示")
    parser.add_argument("query", help="用户问题")
    parser.add_argument("--source", default=None, help="source_filter")
    parser.add_argument("--session-id", default="demo-session", help="会话 ID")
    parser.add_argument("--debug", action="store_true", help="检索诊断模式")
    args = parser.parse_args()

    service = get_qa_service()

    # ── 两种模式：debug 返回检索诊断，否则返回完整事件流 ──
    if args.debug:
        payload = service.debug_retrieval(args.query, source_filter=args.source, session_id=args.session_id)
    else:
        # stream_query 返回生成器，list() 收集全部事件
        payload = list(service.stream_query(args.query, source_filter=args.source, session_id=args.session_id))

    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
