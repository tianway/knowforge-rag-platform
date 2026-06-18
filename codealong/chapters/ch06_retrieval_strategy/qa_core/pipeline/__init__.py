"""跟敲版 RAG Pipeline 步骤包。

第 06 章继续沿用第 05 章的入口路由逻辑（steps.py + route.py），
保证 ``decide_route()`` 的业务判断顺序和完整项目一致。

本章在 Pipeline 中的新增逻辑在 retrieval 子包中：
  - build_retrieval_plan() 在 decide_route 返回 route=retrieval 后才被调用
  - 它不修改 steps.py 和 route.py，而是作为 Pipeline 的下一个阶段独立存在

与后续章节的关系：
  - 第 07 章：消费 RetrievalPlan.use_query_variants 生成查询变体
  - 第 08 章：消费 RetrievalPlan 的 run_faq/run_doc/top_k 执行 Milvus 混合检索
"""
