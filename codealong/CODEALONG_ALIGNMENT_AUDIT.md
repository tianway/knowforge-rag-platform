# Codealong Alignment Audit

## 当前口径

跟敲项目必须与完整项目真实业务代码同向。任何 fake LLM、内存 Milvus、mock store、本地 trace 缓冲和离线替代实现都不再允许作为章节主线。

## 已执行的对齐方向

- 第 07 章起使用真实 `qa_core.llm.client.get_chat_model()`。
- 第 08 章起使用真实 `qa_core.retrieval.store.MilvusHybridStore`。
- 第 09 章起使用真实 `qa_core.memory.history.ChatHistoryStore`。
- 第 12 章起使用真实 `qa_core.memory.feedback.FeedbackStore`。
- 第 19 章使用真实 LangSmith 适配器状态和 trace 写入入口。

## 验收要求

| 检查 | 标准 |
| --- | --- |
| 结构 | 每章保留 `qa_core/`、`scripts/`、`tests/` |
| 主线 | 章节代码只能调用真实项目模块 |
| 测试 | 真实基础设施缺失时失败暴露 |
| 文档 | README、讲义、动画不得出现替身、mock、离线假跑口径 |

## 已知运行前提

运行全量跟敲测试前，需要准备：

- 有效 LLM API Key；
- Milvus 2.5+；
- MySQL；
- 本地 embedding/reranker 模型；
- 已入库并激活的知识库版本。
