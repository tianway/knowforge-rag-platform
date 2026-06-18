# -*- coding: utf-8 -*-
"""第 08 章演示：消费第 05~07 章产物，执行 Milvus Hybrid Search。

术语边界：
  - Milvus Hybrid Search 指单个 collection 内的 dense 向量 + BM25 sparse 混合召回。
  - FAQ collection + Doc collection 是两路/分层检索，由 RetrievalPlan.run_faq/run_doc 控制。

本脚本展示从用户输入到检索结果的完整调用链（不生成最终回答）：

  1. decide_route()        —— 入口路由（直答/FAQ 快路径/检索）
  2. classify_intent()     —— 意图分类（FAQ_QUERY / KNOWLEDGE_QUERY 等）
  3. rewrite_query_if_needed() —— 追问改写（如 "那审批呢" → 完整问题）
  4. build_retrieval_plan() —— 生成检索计划（top_k、source、rerank 等参数）
  5. generate_query_variants() —— 生成查询变体（同义词、等价表达）
  6. search_many()         —— 按 RetrievalPlan 分别或同时检索 FAQ/文档库

这是第 05~08 章所有模块首次协同工作的演示。

使用示例：

    # 基础知识查询
    python scripts/demo_hybrid_search.py "入职流程是什么"

    # 指定 source 过滤
    python scripts/demo_hybrid_search.py "报销" --source finance

    # 追问 + 历史
    python scripts/demo_hybrid_search.py "那审批呢" --history "报销流程是什么"

    # 指定知识库版本和数据域；不指定版本时使用当前 active 知识库版本
    python scripts/demo_hybrid_search.py "账号回收" --kb-version kb_v2 --tenant-id default --visibility public --role public
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from langchain_core.messages import HumanMessage

# ── 路径设置：将章节根目录加入 sys.path ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.governance.data_scope import DataScope  # noqa: E402
from qa_core.governance.kb_versions import resolve_active_kb_version  # noqa: E402
from qa_core.intent.classifier import classify_intent  # noqa: E402
from qa_core.pipeline.query_variants import generate_query_variants  # noqa: E402
from qa_core.pipeline.rewrite import rewrite_query_if_needed  # noqa: E402
from qa_core.pipeline.steps import decide_route  # noqa: E402
from qa_core.scenarios.registry import resolve_scenario  # noqa: E402
from qa_core.retrieval.factory import get_doc_store, get_faq_store  # noqa: E402
from qa_core.retrieval.results import RetrievalResult  # noqa: E402
from qa_core.retrieval.strategy import build_retrieval_plan  # noqa: E402


def main() -> None:
    # ── 命令行参数 ──
    parser = argparse.ArgumentParser(description="第 08 章：Milvus Hybrid Search 与 FAQ/Doc 分层检索演示")
    parser.add_argument("query", help="用户问题")
    parser.add_argument("--history", nargs="*", default=None, help="可选历史问题列表")
    parser.add_argument("--source", default=None, help="source_filter，如 finance/hr/it")
    parser.add_argument("--kb-version", default=None, help="知识库版本；默认使用当前 active 版本")
    parser.add_argument("--tenant-id", default="default", help="租户 ID（数据隔离）")
    parser.add_argument("--dataset-id", default="default", help="数据集 ID")
    parser.add_argument("--visibility", default="public", help="文档可见性：public/internal/private")
    parser.add_argument("--role", action="append", dest="roles", default=None, help="用户角色（可多次指定）")
    args = parser.parse_args()

    history = [HumanMessage(content=item) for item in args.history or []]

    # ── 第 1 步：入口路由 —— 判断是否需要检索 ──
    # 本章脚本只在命中直答规则（问候/转人工/超出范围/source 边界）时直接返回
    scenario = resolve_scenario()
    route = decide_route(args.query, scenario=scenario, source_filter=args.source)
    if route.answer:
        payload = {"query": args.query, "route": route.route, "answer": route.answer}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    # ── 第 2 步：意图分类 —— 判断问题类型 ──
    intent = classify_intent(args.query, history=history, scenario=scenario)

    # ── 第 3 步：追问改写 —— 将依赖上下文的问题独立化 ──
    rewritten_query = rewrite_query_if_needed(args.query, history, intent.requires_rewrite)

    # ── 第 4 步：检索计划 —— 根据意图生成检索参数 ──
    plan = build_retrieval_plan(rewritten_query, intent)

    # ── 第 5 步：查询变体 —— 生成等价表达以提升召回 ──
    query_variants = generate_query_variants(
        rewritten_query,
        enabled=plan.use_query_variants,
        allow_short_structured=intent.intent == "FOLLOW_UP",
    )

    # ── 第 6 步：构造数据域隔离参数 ──
    data_scope = DataScope(
        tenant_id=args.tenant_id,
        dataset_id=args.dataset_id,
        visibility=args.visibility,
        user_roles=args.roles or ["public"],
    )

    # ── 第 7 步：按检索计划执行 FAQ/Doc 两路检索 ──
    # 检索范围：企业知识库场景预置了 hr、finance、it 三个来源
    valid_sources = scenario.valid_sources
    active_kb_version = args.kb_version or resolve_active_kb_version(None, scenario.scenario_id)

    # FAQ/Doc 是两路检索；每一路内部的 search_many() 才是 Milvus dense + BM25 sparse hybrid search。
    # 企业问答默认两路都查，但真实业务不能写死，必须服从第 06 章生成的 run_faq/run_doc。
    if plan.run_faq:
        faq_result = get_faq_store().search_many(
            query_variants,
            k=plan.faq_top_k,
            source_filter=args.source or intent.suggested_source,
            kb_version=active_kb_version,
            valid_sources=valid_sources,
            data_scope=data_scope,
            source_type="faq",
            rerank=plan.rerank,
        )
    else:
        faq_result = RetrievalResult(query=" | ".join(query_variants), source_type="faq")

    if plan.run_doc:
        doc_result = get_doc_store().search_many(
            query_variants,
            k=plan.doc_top_k,
            source_filter=args.source or intent.suggested_source,
            kb_version=active_kb_version,
            valid_sources=valid_sources,
            data_scope=data_scope,
            source_type="doc",
            rerank=plan.rerank,
        )
    else:
        doc_result = RetrievalResult(query=" | ".join(query_variants), source_type="doc")

    # ── 输出：汇总所有中间产物和检索结果 ──
    payload = {
        "query": args.query,
        "rewritten_query": rewritten_query,
        "kb_version": active_kb_version,
        "query_variants": query_variants,
        "retrieval_plan": plan.as_dict(),
        "faq_sources": faq_result.source_payloads(),
        "doc_sources": doc_result.source_payloads(),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
