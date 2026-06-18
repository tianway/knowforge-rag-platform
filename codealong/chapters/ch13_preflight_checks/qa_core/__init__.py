"""第 13 章 QA Core 包 — 启动前置校验与配置管理。

本章引入生产级启动检查机制：在 FastAPI 应用启动前，自动校验
运行时环境的完整性（场景配置目录、LLM API Key、规则文件等），
校验不通过则拒绝启动并给出明确诊断信息。

核心变化：
  - qa_core/config/settings.py：运行时配置数据类（Settings）
  - qa_core/config/preflight.py：前置校验函数集（run_preflight/is_ready/
    validate_runtime_environment），每个检查项返回 CheckResult
  - qa_core/config/logging_config.py：统一日志配置
  - app.py：支持 create_app(run_preflight=True)，启动时执行校验

章节增量关系：

    第 12 章                              第 13 章（本章）
    ────────                              ────────────────
    app.create_app()                ──→   注入 preflight 校验
    （无）                          ──→   启动失败时给出明确诊断

子包结构（增量变化）：
  - intent/scenarios/retrieval/governance/llm/prompts/pipeline/api/memory: 沿用第 12 章
  - config: 第 13 章扩展 — settings.py（运行时配置）、
    preflight.py（前置校验）、logging_config.py（日志配置）

快速入手 —— 从 demo 脚本开始：

    cd codealong/chapters/ch13_preflight_checks
    python scripts/demo_preflight.py

对外最常用 API（从子包导入）：

    from qa_core.config.preflight import run_preflight, is_ready, validate_runtime_environment
    from qa_core.config.settings import Settings
"""
