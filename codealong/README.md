# KnowForge RAG Codealong

这是主仓库中的跟敲型项目目录，用来从第 05 章开始，按章节逐步实现完整 KnowForge RAG Platform。

## 硬标准

- 跟敲代码是完整项目的分阶段实现，不是独立 demo。
- 不使用 fake LLM、内存 Milvus、mock store 或技术降级。
- 第 08 章开始接入真实 `MilvusHybridStore`。
- 第 09 章开始使用真实 MySQL 历史存储。
- 第 12 章开始 API、反馈、检索诊断都走真实项目模块。
- 测试按真实基础设施运行；环境缺失应失败暴露，而不是本地替代。

## 目录结构

```text
chapters/
  ch05_intent_classification/
  ch06_retrieval_strategy/
  ch07_query_rewrite_variants/
  ...
```

每章保留同一结构：

```text
README.md       本章目标、运行方式、代码边界
qa_core/        本章业务源码，目录和主项目保持同向
scripts/        本章命令行演示入口
tests/          本章测试
```

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform
python codealong\run_all_tests.py
```

`run_all_tests.py` 默认优先使用 `C:\ProgramData\anaconda3\envs\knowforge-rag\python.exe`，
也可以通过 `KNOWFORGE_PYTHON` 或 `--python` 指定解释器。第 08 章开始是真实
Milvus/模型链路，建议排查时按章节运行：

```powershell
python codealong\run_all_tests.py --chapter 08 --timeout 240
python codealong\run_all_tests.py --from 14 --skip-alignment --timeout 240
```

如果 LLM Key、Milvus、MySQL、embedding/reranker 模型或知识库版本没有准备好，真实集成测试会失败。
