# 第 10 章：RAG Pipeline 主流程

## 本章目标

把第 09 章 `QAService` 内部的问答编排下沉为 `qa_core.pipeline.rag`，形成主项目同向的 RAG Pipeline。

## 和上一章的关系

第 09 章已经交付应用服务门面。本章保留 `QAService` 对外接口，但让它委托 `rag.stream_query()` 和 `rag.debug_retrieval()`，把 route、prepare、FAQ/doc retrieval、answer、end event 拆成可观察的 pipeline 阶段。

## 本章代码

- `codealong/chapters/ch10_rag_pipeline/qa_core/pipeline/rag.py`
- `codealong/chapters/ch10_rag_pipeline/qa_core/pipeline/runtime.py`
- `codealong/chapters/ch10_rag_pipeline/qa_core/pipeline/events.py`
- `codealong/chapters/ch10_rag_pipeline/qa_core/pipeline/context.py`
- `codealong/chapters/ch10_rag_pipeline/qa_core/pipeline/retrieval_steps.py`
- `codealong/chapters/ch10_rag_pipeline/scripts/demo_rag_pipeline.py`

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch10_rag_pipeline
python scripts\demo_rag_pipeline.py "报销超过5000需要谁审批" --source finance
python scripts\demo_rag_pipeline.py "公司入职流程文档在哪里查看" --source hr --debug
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `qa_core/pipeline/rag.py`
- `qa_core/pipeline/runtime.py`
- `qa_core/pipeline/events.py`
- `qa_core/pipeline/context.py`
- `qa_core/pipeline/retrieval_steps.py`
- `qa_core/application/service.py`

## 本章边界

本章交付同步 generator 事件流和课堂版确定性回答；真实 Prompt Profile、LLM 流式 token、引用补强会在第 11 章继续补齐。
