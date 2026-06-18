# Codealong Plan

本计划只约束跟敲型项目，不写入学生讲义。

## 目标

第 05-19 章是一条连续代码线。学生按章跟完后，应得到与根目录完整项目核心链路一致的 RAG 平台。

## 不可违反的规则

1. 跟敲代码不使用 fake、mock、内存替身或技术降级。
2. 第 07 章 LLM 改写和结构化查询变体走真实 `ChatOpenAI` 兼容客户端。
3. 第 08 章检索执行层走真实 `MilvusHybridStore`。
4. 第 09 章会话历史走真实 MySQL `ChatHistoryStore`。
5. 第 12 章反馈写入真实 MySQL `FeedbackStore`。
6. 章节测试按真实基础设施运行，缺少 LLM/Milvus/MySQL/模型/知识库版本时必须失败暴露。

## 分章闭环

| 章节 | 闭环 |
| --- | --- |
| 05 | 入口路由、source 边界、意图分类 |
| 06 | 意图到检索计划 |
| 07 | 真实 LLM 追问改写与查询变体 |
| 08 | 真实 Milvus Hybrid Search 与 FAQ/Doc 分层检索 |
| 09 | QAService 统一入口 |
| 10 | RAG Pipeline 事件流 |
| 11 | Prompt Profile 与模板 |
| 12 | FastAPI / WebSocket / 反馈 |
| 13 | 运行时配置与前置校验 |
| 14 | 知识库版本 |
| 15 | 数据域隔离 |
| 16 | 文档与 FAQ 入库 |
| 17 | 质量评估 |
| 18 | 测试门禁 |
| 19 | LangSmith trace 与可观测性 |
