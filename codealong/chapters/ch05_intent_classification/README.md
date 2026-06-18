# 第 05 章：意图分类与路由入口

## 本章目标

本章实现在线问答入口的低成本判断：

```text
用户问题
  -> decide_route()
  -> direct_answer / retrieval
  -> classify_intent()
  -> IntentResult
```

本章不产生 FAQ 标准答案。FAQ 是否精确命中，只在第 08 章接入真实 Milvus FAQ collection 后判断。

## 和上一章的关系

前四章已经解释 LangChain、Milvus 和业务场景的基础概念。本章开始进入真实问答主链路，先建立入口路由和意图分类结果，后续章节在这个结果上继续增量开发。

## 本章代码

| 顺序 | 文件 | 重点 |
| --- | --- | --- |
| 1 | `scripts/demo_intent.py` | 命令行入口，输出 route 与 retrieval_intent |
| 2 | `qa_core/pipeline/steps.py` | `decide_route()` 的直答、source 边界和 retrieval 分支 |
| 3 | `qa_core/intent/classifier.py` | 完整项目同款 `IntentResult`、追问、FAQ_QUERY、KNOWLEDGE_QUERY |
| 4 | `qa_core/scenarios/registry.py` | 读取真实 `scenarios/*/scenario.toml` |
| 5 | `qa_core/config/rules.py`、`config/rules.toml` | 读取 FAQ fast path 触发词和查询变体规则 |

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch05_intent_classification

python scripts\demo_intent.py "你好"
python scripts\demo_intent.py "报销流程是什么"
python scripts\demo_intent.py "新人入职需要哪些材料"
python scripts\demo_intent.py "那审批呢" --history "报销流程是什么"
python scripts\demo_intent.py "报销流程是什么" --source-filter hr
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `qa_core/intent/classifier.py`
- `qa_core/pipeline/steps.py`
- `qa_core/pipeline/route.py`
- `qa_core/scenarios/registry.py`
- `qa_core/scenarios/boundary.py`
- `qa_core/config/rules.py`

## 本章边界

- 不调用 LLM。
- 不连接 Milvus。
- 不返回 FAQ 标准答案。
- 只完成入口路由、source 边界和意图分类，为第 06 章检索计划提供输入。

本章目录：`codealong/chapters/ch05_intent_classification`
