# 第 07 章：查询改写与变体生成

## 本章目标

第 06 章已经能在 `route="retrieval"` 后生成 `RetrievalPlan`。本章继续完成检索前的两个真实动作：

```text
IntentResult.requires_rewrite
  -> rewrite_query_if_needed()
RetrievalPlan.use_query_variants
  -> generate_query_variants()
```

追问改写和规则未覆盖的查询变体都走真实 `get_chat_model()`，需要有效的 LLM API 配置。

## 和上一章的关系

第 06 章已经根据意图生成 `RetrievalPlan`，但检索前还缺少“追问能独立检索”和“同一问题多种表达召回”。本章补齐这两个动作，并把输出交给第 08 章真实 Milvus 检索。

## 本章代码

| 顺序 | 文件 | 重点 |
| --- | --- | --- |
| 1 | `scripts/demo_query_prepare.py` | 串联第 05-07 章，输出 route、intent、plan、rewrite、variants |
| 2 | `qa_core/llm/client.py` | 完整项目同款 ChatOpenAI 兼容客户端 |
| 3 | `qa_core/pipeline/rewrite.py` | 真实 LLM 追问改写 |
| 4 | `qa_core/pipeline/query_variants.py` | 配置化规则优先，规则未覆盖时结构化 LLM 扩展 |
| 5 | `config/rules.toml` | 查询变体替换规则 |

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch07_query_rewrite_variants

python scripts\demo_query_prepare.py "那审批呢" --history "报销流程是什么"
python scripts\demo_query_prepare.py "公司入职流程文档在哪里查看"
```

如果 `DASHSCOPE_API_KEY` / `OPENAI_API_KEY` 无效，本章真实 LLM 调用会失败并暴露配置问题。

## 测试

```powershell
python -m unittest discover -s tests
```

需要有效 LLM 配置；配置错误时测试应失败，而不是切换到本地替代客户端。

## 对应主项目源码

- `qa_core/llm/client.py`
- `qa_core/pipeline/rewrite.py`
- `qa_core/pipeline/query_variants.py`
- `qa_core/pipeline/steps.py`
- `qa_core/retrieval/strategy.py`
- `qa_core/config/rules.py`

## 本章边界

- 不执行 Milvus 检索，第 08 章消费 `query_variants`。
- 不生成最终回答，第 10 章进入 RAG Pipeline。
- 使用完整项目同款真实 LLM 客户端。

本章目录：`codealong/chapters/ch07_query_rewrite_variants`
