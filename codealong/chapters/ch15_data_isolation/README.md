# 第 15 章：数据隔离

## 本章目标

把第 14 章已经具备的知识库版本管理继续往检索链路里推进，补齐 `DataScope`、metadata 写入语义和检索过滤表达式，让 tenant、dataset、visibility、roles 真的参与 FAQ/doc 检索。

## 和上一章的关系

第 14 章解决“当前查询使用哪个知识库版本”。本章在同一条 `qa_core` 代码线上继续解决“当前用户能看到这个版本里的哪些数据”，并让 API、Pipeline、Hybrid Store 共用同一个数据域对象。

## 本章代码

- `codealong/chapters/ch15_data_isolation/qa_core/governance/data_scope.py`
- `codealong/chapters/ch15_data_isolation/qa_core/retrieval/filters.py`
- `codealong/chapters/ch15_data_isolation/qa_core/retrieval/store.py`
- `codealong/chapters/ch15_data_isolation/scripts/demo_data_scope.py`

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch15_data_isolation
python scripts\demo_data_scope.py
python scripts\demo_data_scope.py --visibility private --role admin
uvicorn app:app --reload
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `qa_core/governance/data_scope.py`
- `qa_core/retrieval/filters.py`
- `qa_core/retrieval/store.py`
- `qa_core/pipeline/runtime.py`

## 本章边界

本章使用真实 `MilvusHybridStore` 的过滤表达式和检索入口验证隔离语义。`build_source_expr()` 输出的 Milvus boolean expr 会同时携带 source、kb_version 和 DataScope；真实 Milvus 或集合数据缺失时测试应失败暴露环境问题。

本章目录：`codealong/chapters/ch15_data_isolation`
