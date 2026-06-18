"""跟敲版 RAG Pipeline 步骤包。

本章只实现了 Pipeline 的第一阶段：入口路由（Stage 1）。

核心组件：
  - route.py: RouteDecision 路由决策数据结构（direct_answer / retrieval）
  - steps.py: decide_route() 统一路由入口，低成本判断系统下一步
  - should_try_faq_fast_path(): FAQ 快路径前置判断
  - detect_boundary_answer(): source 边界冲突检测

与业务流程动画的对应关系：
  Stage 0: 场景定义 → qa_core/scenarios/
  Stage 1: decide_route() → 本章实现（入口路由）
  Stage 2+: 检索计划、追问改写、混合检索 → 后续章节实现

对外 API：
  - decide_route(): 路由决策唯一入口（被 demo 脚本和 API handler 调用）
  - RouteDecision: 路由决策结果数据结构

设计原则：
  - "先低成本、再高成本"：规则直答 → FAQ 快路径前置判断 → 检索链路
  - "防御性路由"：source 边界检测防止用错误资料回答用户
  - "失败不静默"：非法 source_filter 直接 raise ValueError
"""
