"""第 17 章 QA Core 包 — 知识库质量评估。

本章引入入库前和入库后的质量检测体系：对 chunk 的质量（过短、
重复）、FAQ CSV 的质量（重复问题、无效来源）、以及 FAQ 标准答案
与正文资料的潜在冲突进行多维度检测，最终汇总为入库质量报告。

核心变化：
  - qa_core/quality/：全新子包，包含质量检测全链路
    - chunk.py：chunk 质量检测（过短、重复内容）
    - faq.py：FAQ CSV 质量检测（重复问题、无效来源、答案有效性）
    - conflicts.py：FAQ 与正文资料冲突检测（数值不一致等）
    - ingestion.py：入库质量报告编排（build_ingestion_quality_report）

章节增量关系：

    第 16 章                              第 17 章（本章）
    ────────                              ────────────────
    入库（ingest_directory）        ──→   入库后质量检测
    （无）                          ──→   质量门禁（quality_gate_passed）

子包结构（增量变化）：
  - intent/scenarios/retrieval/governance/pipeline/llm/prompts/api/memory/config/indexing: 沿用第 16 章
  - quality: 第 17 章全新 — 质量评估全链路

快速入手 —— 从 demo 脚本开始：

    cd codealong/chapters/ch17_quality_evaluation
    python scripts/demo_quality_report.py

对外最常用 API（从子包导入）：

    from qa_core.quality.ingestion import build_ingestion_quality_report
    from qa_core.quality.chunk import analyze_chunk_quality
    from qa_core.quality.faq import analyze_faq_csv
    from qa_core.quality.conflicts import detect_faq_document_conflicts
"""
