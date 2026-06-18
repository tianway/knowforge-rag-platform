# -*- coding: utf-8 -*-
"""第 11 章演示：Prompt Profile 选择与 RAG 生成阶段诊断。

本章在第 10 章 RAG Pipeline 基础上，补齐 Prompt 工程最后一块拼图。
build_answer_prompt_profile() 根据意图分类和问题类别自动选择
最合适的 System/User Prompt 模板。

  Prompt 选择优先级：
    1. 问题类别匹配（CATEGORY_PROMPT_PROFILES）—— pricing/compliance 等高危类别
    2. 意图匹配（PROMPT_PROFILES）—— FAQ_QUERY / KNOWLEDGE_QUERY / FOLLOW_UP
    3. 兜底配置（DEFAULT_PROMPT_PROFILE）—— 通用安全回答模板

  --debug 模式只显示 Prompt Profile 选择结果，不生成回答。
  不加 --debug 走完整 RAG 流式问答链路。

使用示例：

    # 查看 KNOWLEDGE_QUERY 意图使用的 Prompt 配置
    python scripts/demo_prompt_profile.py "入职需要哪些材料" --intent KNOWLEDGE_QUERY --debug

    # 完整流式问答（含 Prompt Profile 选择）
    python scripts/demo_prompt_profile.py "异地入职需要哪些材料" --source hr

    # 费用类问题 —— 触发 pricing 风险控制模板
    python scripts/demo_prompt_profile.py "报销超过多少需要审批" --source finance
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
from qa_core.prompts.selector import build_answer_prompt_profile  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="第 11 章：Prompt Profile 演示")
    parser.add_argument("query", help="用户问题")
    parser.add_argument("--intent", default="KNOWLEDGE_QUERY", help="意图类型（FAQ_QUERY/KNOWLEDGE_QUERY/FOLLOW_UP）")
    parser.add_argument("--source", default=None, help="source_filter")
    parser.add_argument("--debug", action="store_true", help="只显示 Prompt Profile 选择结果")
    args = parser.parse_args()

    if args.debug:
        # ── Prompt Profile 诊断：只查看选择的模板配置 ──
        profile = build_answer_prompt_profile(args.intent, query=args.query)
        payload = profile.as_dict() | {"system_template": profile.system_template}
    else:
        # ── 完整流式问答：RAG Pipeline 内部自动选择 Prompt Profile ──
        payload = list(get_qa_service().stream_query(args.query, source_filter=args.source, session_id="demo-session"))

    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
