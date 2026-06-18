"""第 16 章 QA Core 包 — 离线文档入库管线。

本章补齐 RAG 系统的离线数据链路：从文件系统加载多种格式的文档
（Markdown、PDF、Word、PPT、CSV、Excel），经元数据标准化、
文档切分（chunking）后写入检索 Store，并与知识库版本管理和
数据域隔离机制集成。

核心变化：
  - qa_core/indexing/：全新子包，包含入库全链路
    - document_loaders.py：多格式文档加载器注册表
    - document_normalizer.py：元数据标准化（注入 source/kb_version/scope）
    - chunking.py：文档切分（滑动窗口 + 稳定哈希）
    - faq_ingestion.py：FAQ CSV 导入
    - table_documents.py：CSV/Excel 表格行级文档转换
    - service.py：入库编排（ingest_directory）
  - qa_core/utils.py：入库和检索共用的小型工具函数
  - qa_core/document_metadata.py：文档元数据公共判断和展示
  - qa_core/pipeline/citations.py：回答引用来源兜底

章节增量关系：

    第 15 章                              第 16 章（本章）
    ────────                              ────────────────
    检索（消费文档）                 ──→   入库（生产文档）
    数据隔离（检索侧过滤）           ──→   数据隔离（入库侧注入 metadata）

子包结构（增量变化）：
  - intent/scenarios/retrieval/governance/pipeline/llm/prompts/api/memory/config: 沿用第 15 章
  - indexing: 第 16 章全新 — 离线入库全链路
  - pipeline/citations.py: 第 16 章新增
  - utils.py: 第 16 章新增
  - document_metadata.py: 第 16 章新增

快速入手 —— 从 demo 脚本开始：

    cd codealong/chapters/ch16_ingestion_pipeline
    python scripts/demo_ingestion.py

对外最常用 API（从子包导入）：

    from qa_core.indexing.service import ingest_directory
    from qa_core.indexing.chunking import split_documents, stable_hash
    from qa_core.indexing.document_loaders import load_file, SUPPORTED_DOCUMENT_SUFFIXES
    from qa_core.indexing.faq_ingestion import faq_documents_from_csv
"""
