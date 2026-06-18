"""跟敲版 RAG Pipeline 步骤包。

第 07 章继续沿用第 05/06 章的入口路由逻辑（steps.py + route.py），
保证 ``decide_route()`` 的业务判断顺序和完整项目一致。

本章在 Pipeline 中新增两个检索前准备模块：
  - rewrite.py: 按需把追问改写成独立检索问题
  - query_variants.py: 按 RetrievalPlan.use_query_variants 生成查询变体

与后续章节的关系：
  - 第 08 章：消费 RetrievalPlan 的 run_faq/run_doc/top_k 执行 Milvus 混合检索
"""
