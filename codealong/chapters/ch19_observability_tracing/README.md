# 第 19 章：可观测性与 Trace

## 本章目标

在第 18 章测试门禁基础上补上运行时观测：生成 trace_id，记录阶段耗时、首 token、命中路径、数据域、知识库版本、来源数量和错误信息，并通过 `qa_core/observability/langsmith_adapter.py` 统一输出 trace metadata。

## 和上一章的关系

第 18 章证明“上线前能验收”。本章证明“上线后能排查”：每次 QAService 问答结束时都会把同一条链路的业务 metadata 汇总到 adapter，包含引用补强后的最终答案、来源、首 token 和阶段耗时，后续可接 LangSmith 平台做 Trace、Annotation、Dataset 和 Evaluation。

## 本章代码

- `codealong/chapters/ch19_observability_tracing/qa_core/observability/langsmith_adapter.py`
- `codealong/chapters/ch19_observability_tracing/qa_core/indexing/table_documents.py`
- `codealong/chapters/ch19_observability_tracing/qa_core/pipeline/citations.py`
- `codealong/chapters/ch19_observability_tracing/qa_core/pipeline/runtime.py`
- `codealong/chapters/ch19_observability_tracing/qa_core/pipeline/rag.py`
- `codealong/chapters/ch19_observability_tracing/scripts/demo_observability.py`

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch19_observability_tracing
python scripts\demo_observability.py
python scripts\acceptance_smoke.py
uvicorn app:app --reload
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `qa_core/observability/langsmith_adapter.py`
- `qa_core/indexing/table_documents.py`
- `qa_core/pipeline/citations.py`
- `qa_core/pipeline/runtime.py`
- `qa_core/pipeline/rag.py`
- `qa_core/pipeline/events.py`

## 本章边界

本章使用完整项目同款 `langsmith_adapter.py`，不保存本地替代 trace。`langsmith_status()` 会明确当前 LangSmith 是否启用；环境未配置时观测上报不启用，但问答链路仍保留 trace_id、阶段耗时和错误 metadata。

本章目录：`codealong/chapters/ch19_observability_tracing`
