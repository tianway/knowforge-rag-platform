# 第 12 章：FastAPI 服务入口

## 本章目标

把第 11 章完整问答能力暴露成 FastAPI/API 入口，同时保留可测试的 payload 调用方式。

## 和上一章的关系

第 11 章已经完成 Prompt Profile 和 RAG 生成阶段。本章新增薄 API 层：`app.py` 创建 FastAPI 应用，`qa_core/schemas.py` 定义请求模型，`qa_core/api/chat.py` 把 HTTP/WebSocket 请求转换成 `QAService` 调用，并通过 `qa_core/memory/feedback.py` 记录用户反馈。

## 本章代码

- `codealong/chapters/ch12_fastapi_service/app.py`
- `codealong/chapters/ch12_fastapi_service/qa_core/schemas.py`
- `codealong/chapters/ch12_fastapi_service/qa_core/memory/feedback.py`
- `codealong/chapters/ch12_fastapi_service/qa_core/api/chat.py`
- `codealong/chapters/ch12_fastapi_service/qa_core/api/service_context.py`
- `codealong/chapters/ch12_fastapi_service/qa_core/api/error_handlers.py`
- `codealong/chapters/ch12_fastapi_service/scripts/demo_api_payload.py`

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch12_fastapi_service
python scripts\demo_api_payload.py "公司入职流程文档在哪里查看" --source hr
python scripts\demo_api_payload.py "公司入职流程文档在哪里查看" --source hr --debug
uvicorn app:app --reload
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `app.py`
- `qa_core/schemas.py`
- `qa_core/memory/feedback.py`
- `qa_core/api/chat.py`
- `qa_core/api/service_context.py`
- `qa_core/api/error_handlers.py`

## 本章边界

本章只交付轻量 HTTP/WebSocket 入口和参数适配；限流、静态页面、管理路由、启动前预检会在后续章节继续补齐。
