# 第 18 章：测试体系与门禁

## 本章目标

把第 05-17 章已经形成的核心链路收束成可执行门禁：结构 guardrails、章节单测、QAService/API 冒烟、检索诊断和入库质量 gate，形成课程版“小 CI”。

## 和上一章的关系

第 17 章回答“知识库质量是否可以激活”。本章回答“代码和接口是否被改坏”：它不新增业务能力，而是把已有能力组合成自动化验收入口。

## 本章代码

- `codealong/chapters/ch18_test_system/scripts/check_project_guardrails.py`
- `codealong/chapters/ch18_test_system/scripts/acceptance_smoke.py`
- `codealong/chapters/ch18_test_system/tests/test_test_system.py`
- `codealong/chapters/ch18_test_system/qa_core/indexing/table_documents.py`
- `codealong/chapters/ch18_test_system/qa_core/`

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch18_test_system
python scripts\check_project_guardrails.py
python scripts\acceptance_smoke.py
uvicorn app:app --reload
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `scripts/check_project_guardrails.py`
- `scripts/acceptance_smoke.py`
- `qa_core/indexing/table_documents.py`
- `tests/`

## 本章边界

本章的 smoke 直接调用跟敲项目内的 API 辅助函数和 QAService，不启动真实 HTTP/WebSocket 服务，也不连接外部 Milvus/LLM；第 19 章会继续补观测 trace，让验收结果进入可诊断的运行时元数据。
