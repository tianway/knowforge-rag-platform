# 第 17 章：质量评估

## 本章目标

在第 16 章入库链路基础上，补齐入库质量 gate：检查 chunk 质量、FAQ CSV 基础质量、FAQ 与正文资料潜在冲突，并输出可用于“是否激活知识库版本”的质量报告。

## 和上一章的关系

第 16 章把资料写成带版本、权限和引用 metadata 的 chunk/FAQ。本章不再写库，而是复用同一套 loader、normalizer、chunking 试运行入库过程，并通过 `document_metadata.py` 区分普通文本和表格行，提前发现低质量 chunk、重复 FAQ、非法 source 和 FAQ/正文口径冲突。

## 本章代码

- `codealong/chapters/ch17_quality_evaluation/qa_core/document_metadata.py`
- `codealong/chapters/ch17_quality_evaluation/qa_core/indexing/table_documents.py`
- `codealong/chapters/ch17_quality_evaluation/qa_core/quality/chunk.py`
- `codealong/chapters/ch17_quality_evaluation/qa_core/quality/faq.py`
- `codealong/chapters/ch17_quality_evaluation/qa_core/quality/conflicts.py`
- `codealong/chapters/ch17_quality_evaluation/qa_core/quality/ingestion.py`
- `codealong/chapters/ch17_quality_evaluation/scripts/demo_quality_report.py`

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch17_quality_evaluation
python scripts\demo_quality_report.py
uvicorn app:app --reload
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `qa_core/document_metadata.py`
- `qa_core/indexing/table_documents.py`
- `qa_core/quality/chunk.py`
- `qa_core/quality/faq.py`
- `qa_core/quality/conflicts.py`
- `qa_core/quality/ingestion.py`
- `scripts/check_evaluation_gate.py`

## 本章边界

本章实现入库前质量报告和轻量 gate，不调用真实线上 API，也不跑完整评测集；接口验收、回归脚本和项目门禁会放到第 18 章统一收束。
