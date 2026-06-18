# 第 16 章：文档入库链路

## 本章目标

在第 15 章数据隔离基础上，补齐离线入库闭环：加载本地资料、标准化 metadata、parent-child 切分、FAQ CSV 转文档、写入真实 Milvus Hybrid Store，并把写入统计记录到第 14 章知识库版本对象。

## 和上一章的关系

第 15 章已经让在线检索按 `DataScope` 过滤。本章解决离线侧“这些过滤字段从哪里来”：文档和 FAQ 入库时统一写入 `tenant_id`、`dataset_id`、`visibility`、`allowed_roles`、`kb_version` 等 metadata，并通过 `qa_core/utils.py` 统一生成文件指纹、doc_id、chunk_id 和 faq_id。检索结果和最终回答通过 `document_metadata.py` / `pipeline/citations.py` 形成可追溯来源。

## 本章代码

- `codealong/chapters/ch16_ingestion_pipeline/qa_core/utils.py`
- `codealong/chapters/ch16_ingestion_pipeline/qa_core/document_metadata.py`
- `codealong/chapters/ch16_ingestion_pipeline/qa_core/pipeline/citations.py`
- `codealong/chapters/ch16_ingestion_pipeline/qa_core/indexing/document_loaders.py`
- `codealong/chapters/ch16_ingestion_pipeline/qa_core/indexing/table_documents.py`
- `codealong/chapters/ch16_ingestion_pipeline/qa_core/indexing/document_normalizer.py`
- `codealong/chapters/ch16_ingestion_pipeline/qa_core/indexing/chunking.py`
- `codealong/chapters/ch16_ingestion_pipeline/qa_core/indexing/faq_ingestion.py`
- `codealong/chapters/ch16_ingestion_pipeline/qa_core/indexing/service.py`
- `codealong/chapters/ch16_ingestion_pipeline/scripts/demo_ingestion.py`

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch16_ingestion_pipeline
python scripts\demo_ingestion.py
uvicorn app:app --reload
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `qa_core/utils.py`
- `qa_core/document_metadata.py`
- `qa_core/pipeline/citations.py`
- `qa_core/indexing/document_loaders.py`
- `qa_core/indexing/table_documents.py`
- `qa_core/indexing/document_normalizer.py`
- `qa_core/indexing/chunking.py`
- `qa_core/indexing/faq_ingestion.py`
- `qa_core/indexing/service.py`
- `qa_core/retrieval/store.py`

## 本章边界

本章使用真实 `MilvusHybridStore` 完成写入闭环，不提供内存替代。文档 loader 支持 UTF-8 文本/Markdown、PDF、DOCX、PPTX、CSV 和 Excel，其中 CSV/Excel 会按表格行写入可引用 metadata；老式 DOC/PPT 需要额外转换器。Milvus、embedding 模型或集合 schema 不满足要求时应直接失败。

本章目录：`codealong/chapters/ch16_ingestion_pipeline`
