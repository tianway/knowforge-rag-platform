# 第 06 章：检索策略与动态计划

## 本章目标

在第 05 章已经完成入口路由和意图分类的基础上，继续实现 `route="retrieval"` 后面的下一步：把 `IntentResult` 转成一份可执行的 `RetrievalPlan`。

本章不连接 Milvus，也不真正召回文档。它只回答一个问题：

> 如果这个问题需要检索，系统应该怎么检索？

## 和上一章的关系

第 05 章已经实现：

```text
用户问题
  ↓
decide_route()
  ├─ direct_answer：直接返回
  └─ retrieval：进入后续 RAG 链路
```

第 06 章只接住 `retrieval` 分支：

```text
route="retrieval"
  ↓
classify_intent()
  ↓
build_retrieval_plan()
  ↓
RetrievalPlan
```

如果第 05 章已经返回 `direct_answer`，本章不会生成检索计划。FAQ_QUERY 仍会进入 `route="retrieval"`，并生成 FAQ 优先计划。

## 本章代码

建议按下面顺序打开文件，不需要一开始把所有代码都展开：

| 顺序 | 文件 | 只看什么 |
| --- | --- | --- |
| 1 | `scripts/demo_retrieval_plan.py` | 唯一运行入口，看 route、intent、retrieval_plan 三层输出 |
| 2 | `qa_core/pipeline/steps.py` | 复用第 05 章的 `decide_route()`，确认只有 retrieval 才进入本章新增逻辑 |
| 3 | `qa_core/intent/classifier.py` | 复用第 05 章的 `classify_intent()`，得到 `IntentResult` |
| 4 | `qa_core/intent/question_category.py` | 本章新增：识别费用、合规、排障、总结、表格类问题 |
| 5 | `qa_core/retrieval/strategy.py` | 本章核心：`build_retrieval_plan()` 生成检索计划 |
| 6 | `tests/test_retrieval_plan.py` | 用测试验证不同问题会生成不同计划 |

本章课堂主线是：

```text
demo_retrieval_plan.py
  -> decide_route()
  -> classify_intent()
  -> build_retrieval_plan()
  -> RetrievalPlan JSON
```

第 06 章目录保留了第 05 章的 `qa_core/intent`、`qa_core/pipeline`、`qa_core/scenarios` 结构，并新增 `qa_core/retrieval`。这样每一章都是前一章的增量版本。

## 对应主项目源码

| 跟敲文件 | 主项目对应文件 | 对齐点 |
| --- | --- | --- |
| `qa_core/retrieval/strategy.py` | `qa_core/retrieval/strategy.py` | `RetrievalPlan` 字段、意图分支、短句保护、风险类别、表格偏好 |
| `qa_core/intent/question_category.py` | `qa_core/intent/question_category.py` | pricing/compliance/troubleshooting/summary/default 问题类别 |
| `qa_core/intent/classifier.py` | `qa_core/intent/classifier.py` | 第 05 章输出的 `IntentResult` 被检索策略消费 |
| `qa_core/pipeline/steps.py` | `qa_core/pipeline/steps.py` | `route="retrieval"` 才进入检索计划 |

## 和业务流程动画的关系

本章对应在线问答流程的 Stage 2 检索计划部分。

[打开业务流程总图](../../../docs/animation/business-flow.html)

本章自己的代码执行动画：

[打开第 06 章检索策略与动态计划代码执行动画](../../../docs/animation/06-retrieval-flow.html)

| 动画步骤 | 动画节点 | 本章对应代码 | 本章实现范围 |
| --- | --- | --- | --- |
| Stage 1 | `decide_route()` | `qa_core/pipeline/steps.py` | 复用第 05 章入口路由，只处理 `route="retrieval"` 分支 |
| Stage 2 前半段 | `classify_intent()` | `qa_core/intent/classifier.py` | 复用第 05 章意图分类输出 `IntentResult` |
| Stage 2 检索计划 | `build_retrieval_plan()` | `qa_core/retrieval/strategy.py` | 根据意图、问题长度、问题类别和表格特征生成 `RetrievalPlan` |
| Stage 2 查询变体开关 | `use_query_variants` | `RetrievalPlan.use_query_variants` | 知识查询和追问会打开查询变体开关，第 07 章继续实现具体改写 |
| Stage 3 之后 | FAQ/doc 检索 | 第 08 章继续实现 | 本章不连接 Milvus，只生成计划参数 |

## 核心对象

`RetrievalPlan` 在 `qa_core/retrieval/strategy.py` 中定义，表示一次检索要使用的参数：

| 字段 | 含义 |
| --- | --- |
| `run_faq` | 是否检索 FAQ 集合 |
| `run_doc` | 是否检索文档集合 |
| `faq_top_k` | FAQ 初始召回数量 |
| `doc_top_k` | 文档初始召回数量 |
| `rerank` | 是否进入后续重排 |
| `faq_direct_threshold` | FAQ 相似命中可直出的最低分数 |
| `final_context_top_n` | 最终进入 Prompt 的上下文条数 |
| `min_context_score` | 低于这个分数的上下文不进入 Prompt |
| `max_context_chars` | 上下文总字符上限 |
| `max_context_doc_chars` | 单条文档上下文字符上限 |
| `use_query_variants` | 第 07 章是否生成查询变体 |
| `question_category` | 问题类别：`default/pricing/compliance/troubleshooting/summary` |
| `prefer_table` | 是否偏向表格、清单、字段类资料 |
| `faq_direct_exact_only` | 是否只允许精确 FAQ 直出 |
| `reason` | 本次计划的原因标签，方便测试和排查 |

`source` 不放进 `RetrievalPlan`。它继续保存在 `IntentResult.suggested_source` 中，第 08 章真正检索时再转换成 Milvus 过滤条件。

## 代码执行主线

### 一、唯一运行入口

```python
route = decide_route(args.query)
intent = None
plan = None

if route.route == "retrieval":
    intent = classify_intent(args.query, history=args.history)
    plan = build_retrieval_plan(args.query, intent)
```

这段代码在 `scripts/demo_retrieval_plan.py` 中。它体现了本章和第 05 章的增量关系：

- 先跑第 05 章的 `decide_route()`
- 只有 `route="retrieval"` 才继续
- 然后跑第 05 章的 `classify_intent()`
- 最后进入第 06 章新增的 `build_retrieval_plan()`

### 二、检索计划四层决策

`build_retrieval_plan()` 先初始化默认参数，再按四层规则逐步调整：

```text
默认参数
  ↓
按 intent 调整
  ↓
短问题保护
  ↓
风险类别保护
  ↓
表格资料偏好
  ↓
RetrievalPlan
```

四层规则的作用：

| 决策层 | 输入 | 主要影响 |
| --- | --- | --- |
| 意图分支 | `IntentResult.intent` | FAQ 优先、知识查询扩大文档、追问扩大候选并打开查询变体 |
| 短问题保护 | `len(query) <= 20` | 短问题提高 FAQ 直出门槛，收缩文档候选 |
| 风险类别保护 | `infer_question_category()` | 费用、合规、排障、总结类问题扩大候选或提高阈值 |
| 表格偏好 | `is_table_query()` | 表格/清单/字段类问题扩大文档候选，并关闭模糊 FAQ 直出 |

### 三、模块调用关系

```mermaid
flowchart TB
    Demo["scripts/demo_retrieval_plan.py<br/>唯一运行入口"]
    Route["pipeline.steps<br/>decide_route()"]
    Intent["intent.classifier<br/>classify_intent()"]
    Category["intent.question_category<br/>infer_question_category() / is_table_query()"]
    Strategy["retrieval.strategy<br/>build_retrieval_plan()"]
    Plan["RetrievalPlan<br/>检索参数 JSON"]

    Demo --> Route
    Route -->|"route=retrieval"| Intent
    Intent --> Strategy
    Category --> Strategy
    Strategy --> Plan
```

## 典型路径

### FAQ 类问题

```powershell
python scripts\demo_retrieval_plan.py "异地入职材料办理时需要准备哪些资料和审批信息"
```

关键输出：

```json
{
  "intent": "FAQ_QUERY",
  "reason": "faq_first",
  "run_faq": true,
  "run_doc": true,
  "doc_top_k": 10,
  "use_query_variants": false
}
```

含义：FAQ 问题优先查 FAQ，同时保留少量文档候选，防止 FAQ 未覆盖。

### 知识类问题

```powershell
python scripts\demo_retrieval_plan.py "公司会议室预约规则在哪里查看以及需要遵守哪些流程要求"
```

关键输出：

```json
{
  "intent": "KNOWLEDGE_QUERY",
  "reason": "knowledge_doc_enriched",
  "doc_top_k": 24,
  "final_context_top_n": 5,
  "use_query_variants": true
}
```

含义：知识类问题需要更多文档候选，并在第 07 章生成查询变体。

### 追问问题

```powershell
python scripts\demo_retrieval_plan.py "那审批呢" --history "报销流程是什么"
```

关键输出：

```json
{
  "intent": "FOLLOW_UP",
  "requires_rewrite": true,
  "reason": "history_aware_follow_up",
  "faq_top_k": 24,
  "doc_top_k": 24,
  "use_query_variants": true
}
```

含义：追问会保留更大的候选池，并交给第 07 章先做追问改写。

### 费用类问题

```powershell
python scripts\demo_retrieval_plan.py "报销费用超过5000需要谁审批"
```

关键输出：

```json
{
  "question_category": "pricing",
  "faq_direct_threshold": 0.84,
  "final_context_top_n": 6,
  "reason": "faq_first_short_query_guard_pricing_guard"
}
```

含义：费用类问题更容易造成错误决策，所以提高 FAQ 直出阈值，并扩大上下文数量。

### 表格类问题

```powershell
python scripts\demo_retrieval_plan.py "材料清单里的付款金额字段是什么"
```

关键输出：

```json
{
  "prefer_table": true,
  "faq_direct_exact_only": true,
  "final_context_top_n": 7,
  "reason": "faq_first_pricing_guard_table_row_preferred"
}
```

含义：表格类问题要尽量定位正确行列，不能只靠相似 FAQ 分数直接回答。

## 参数数字怎么理解

本章使用的数字对齐主项目默认配置，但它们不是官方标准，也不是固定承诺。

| 参数 | 本章默认值 | 可以这样理解 |
| --- | --- | --- |
| `faq_top_k` | 20 | FAQ 先召回一批候选，留给后续重排筛选 |
| `doc_top_k` | 20 | 文档也先召回一批候选，避免过早漏掉相关片段 |
| `faq_short_query_top_k` | 30 | 短问题信息少，FAQ 多召回一些候选 |
| `doc_complex_query_top_k` | 24 | 复杂知识问题需要更多文档候选 |
| `faq_direct_score_threshold` | 0.72 | FAQ 相似直出的基础保护线 |
| `0.78 / 0.84 / 0.86` | 风险保护线 | 短问题、费用类、合规类更容易误答，所以阈值更高 |

这些数值来自项目当前样例规模下的教学配置。真实项目应通过评测集、召回率、误直出率、延迟和人工抽检继续校准。

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch06_retrieval_strategy

python scripts\demo_retrieval_plan.py "异地入职材料办理时需要准备哪些资料和审批信息"
python scripts\demo_retrieval_plan.py "报销费用超过5000需要谁审批"
python scripts\demo_retrieval_plan.py "那审批呢" --history "报销流程是什么"
```

## 测试

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch06_retrieval_strategy
python -m unittest discover -s tests
```

当前测试覆盖：

- 第 05 章入口路由和意图分类能力仍然可用
- `FAQ_QUERY` 生成 FAQ 优先计划
- `KNOWLEDGE_QUERY` 扩大文档候选并打开查询变体
- `FOLLOW_UP` 扩大候选并要求第 07 章改写
- 短问题提高 FAQ 直出门槛
- 费用/合规类问题提高保护阈值
- 表格类问题偏向表格行资料

## 本章边界

本章只生成检索计划，不执行真实检索。

后续章节会继续补齐：

- 第 07 章：根据 `requires_rewrite` 和 `use_query_variants` 做追问改写与查询变体
- 第 08 章：按照 `run_faq/run_doc/top_k` 连接 Milvus 执行混合检索
- 第 09 章以后：把检索结果接入 QAService 和最终生成链路
