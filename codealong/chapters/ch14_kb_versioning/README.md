# 第 14 章：知识库版本管理

## 本章目标

实现 `STAGED -> ACTIVE -> ARCHIVED` 的知识库版本状态流转，并提供轻量 API 管理入口。

## 和上一章的关系

第 13 章已经补上启动前置校验。本章继续补知识库版本控制面，把版本记录和 active 指针保存到 MySQL，让系统能解析 active version，并支持低成本激活/归档版本。

## 本章代码

- `codealong/chapters/ch14_kb_versioning/qa_core/common.py`
- `codealong/chapters/ch14_kb_versioning/qa_core/governance/kb_versions.py`
- `codealong/chapters/ch14_kb_versioning/qa_core/api/kb_versions.py`
- `codealong/chapters/ch14_kb_versioning/app.py`
- `codealong/chapters/ch14_kb_versioning/scripts/demo_kb_versions.py`

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch14_kb_versioning
python scripts\demo_kb_versions.py
uvicorn app:app --reload
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `qa_core/common.py`
- `qa_core/governance/kb_versions.py`
- `qa_core/api/kb_versions.py`

## 本章边界

本章实现 MySQL 版状态机，不直接修改 Milvus 数据；后续第 16 章入库流程会把写入统计记录到同一个版本对象上。
