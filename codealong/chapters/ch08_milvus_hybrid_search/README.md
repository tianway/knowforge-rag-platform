# 第 08 章：Milvus 混合检索

## 本章目标

第 07 章已经生成 `rewritten_query` 和 `query_variants`。本章接入真实 `MilvusHybridStore`，执行 Milvus Hybrid Search 与 FAQ/Doc 分层检索：

```text
query_variants
  -> RetrievalPlan.run_faq ? get_faq_store().search_many(...) : skip
  -> RetrievalPlan.run_doc ? get_doc_store().search_many(...) : skip
  -> RetrievalResult / source_payloads()
```

这里要严格区分两个概念：

- `MilvusHybridStore.search_many()` 内部的 Hybrid Search，是单个 collection 内的 Dense 向量召回 + BM25 Sparse 召回 + 融合排序。
- FAQ collection 和 Doc collection 是两路/分层检索，是否同时执行由第 06 章的 `RetrievalPlan.run_faq/run_doc` 决定。

本章需要真实 Milvus、embedding 模型和 reranker 模型配置。集合 schema 不符合 hybrid search 要求时直接报错。

## 和上一章的关系

第 07 章已经交付 `rewritten_query` 和 `query_variants`。本章不再停留在“准备检索”，而是把这些查询真正送入 Milvus FAQ/doc collection，返回可排序、可过滤、可追溯的候选证据。

## 本章代码

| 顺序 | 文件 | 作用 |
| --- | --- | --- |
| 1 | `scripts/demo_hybrid_search.py` | 串联第 05-08 章，输出 FAQ/doc 检索结果 |
| 2 | `qa_core/retrieval/store.py` | 真实 `MilvusHybridStore` |
| 3 | `qa_core/retrieval/milvus_compat.py` | Milvus 连接、BM25 function、数据库初始化 |
| 4 | `qa_core/retrieval/models.py` | embedding / reranker 模型加载 |
| 5 | `qa_core/retrieval/results.py` | `RetrievalHit`、`RetrievalResult`、`source_payloads()` |
| 6 | `qa_core/retrieval/filters.py` | source、kb_version、DataScope 过滤表达式 |
| 7 | `qa_core/retrieval/factory.py` | FAQ/doc store 工厂 |

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch08_milvus_hybrid_search

python scripts\demo_hybrid_search.py "报销超过5000需要谁审批" --source finance
python scripts\demo_hybrid_search.py "公司入职流程文档在哪里查看" --source hr
python scripts\demo_hybrid_search.py "账号权限回收" --source it --tenant-id tenant_a --dataset-id ops --visibility private --role it
```

## 测试

```powershell
python -m unittest discover -s tests
```

需要真实 Milvus、embedding 模型和集合数据；依赖缺失时测试应失败并暴露环境问题。

## 对应主项目源码

- `qa_core/retrieval/store.py`
- `qa_core/retrieval/milvus_compat.py`
- `qa_core/retrieval/models.py`
- `qa_core/retrieval/results.py`
- `qa_core/retrieval/filters.py`
- `qa_core/retrieval/ranking.py`
- `qa_core/retrieval/factory.py`
- `qa_core/governance/data_scope.py`

## 本章边界

- 不使用内存检索。
- 不调用最终回答 LLM，只返回候选 FAQ/doc。
- 完整 QAService 编排在第 09 章接入。

本章目录：`codealong/chapters/ch08_milvus_hybrid_search`
