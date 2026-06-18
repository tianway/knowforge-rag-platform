# 第 09 章：QAService 核心编排

## 本章目标

把第 05-08 章的入口路由、意图分类、追问改写、查询变体、FAQ/doc 混合检索封装成一个可调用的 `QAService`。

## 和上一章的关系

第 08 章已经能根据 `query_variants` 执行 FAQ 和文档双路检索。本章把这些散落在 demo 脚本里的步骤收进 `qa_core/application/service.py`，并把会话历史抽到 `qa_core/memory/history.py`，形成后续 FastAPI 和 RAG Pipeline 都能调用的应用服务门面。

## 本章代码

- `codealong/chapters/ch09_qaservice_orchestration/qa_core/memory/base.py`
- `codealong/chapters/ch09_qaservice_orchestration/qa_core/memory/history.py`
- `codealong/chapters/ch09_qaservice_orchestration/qa_core/application/service.py`
- `codealong/chapters/ch09_qaservice_orchestration/qa_core/application/factory.py`
- `codealong/chapters/ch09_qaservice_orchestration/scripts/demo_qa_service.py`
- `codealong/chapters/ch09_qaservice_orchestration/tests/test_qa_service.py`

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch09_qaservice_orchestration
python scripts\demo_qa_service.py "报销超过5000需要谁审批" --source finance
python scripts\demo_qa_service.py "公司入职流程文档在哪里查看" --source hr --debug
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `qa_core/memory/base.py`
- `qa_core/memory/history.py`
- `qa_core/application/service.py`
- `qa_core/application/factory.py`
- 下一章开始继续对齐 `qa_core/pipeline/rag.py`，第 12 章再接 `qa_core/api/chat.py`

## 本章边界

本章交付课堂版服务编排闭环：`stream_query()` 产出 start/status/token/end 事件，`debug_retrieval()` 只跑检索半链路。真实 LLM 流式生成、Prompt 上下文构建、引用补强和异常事件会在第 10-12 章继续增量补齐。
