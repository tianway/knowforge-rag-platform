# -*- coding: utf-8 -*-
"""第 12 章演示：用 API 请求上下文调用 QAService。

本章将第 11 章完成的 RAG Pipeline 封装为 API 层。
api/service_context.py 负责把 WebSocket JSON payload 映射为 QAService 参数；
在线流式问答和检索诊断仍统一委托真实 QAService。

  payload 格式：
    {
        "query": "用户问题",
        "source_filter": "hr",       # 可选
        "session_id": "demo-session", # 可选
        "kb_version": null,           # 可选；不传时使用当前 active 知识库版本
    }

  与前面章节的区别：本章通过 API 层的 QueryServiceContext 完成 payload 映射，
  然后调用真实 QAService，不引入额外课堂 helper。

使用示例：

    # 流式问答
    python scripts/demo_api_payload.py "入职流程查询" --source hr

    # 检索诊断
    python scripts/demo_api_payload.py "报销流程" --source finance --debug
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# ── 路径设置 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.api.service_context import QueryServiceContext  # noqa: E402
from qa_core.application.service import QAService  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="第 12 章：API payload 演示")
    parser.add_argument("query", help="用户问题")
    parser.add_argument("--source", default=None, help="source_filter")
    parser.add_argument("--debug", action="store_true", help="检索诊断模式")
    args = parser.parse_args()

    # ── 构造 API payload（模拟 WebSocket 请求体） ──
    payload = {"query": args.query, "source_filter": args.source, "session_id": "demo-session"}

    # ── 通过真实 API 请求上下文映射到 QAService ──
    service = QAService()
    context = QueryServiceContext.from_ws_payload(payload)
    result = (
        service.debug_retrieval(*context.service_args())
        if args.debug
        else list(service.stream_query(*context.service_args()))
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
