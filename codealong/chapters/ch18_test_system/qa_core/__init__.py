"""第 18 章 QA Core 包 — 项目测试系统与验收。

本章为跟敲项目引入自动化测试基础设施：项目结构守护检查
（check_project_guardrails）确保目录和文件命名符合规范，
验收冒烟测试（acceptance_smoke）端到端跑通核心问答链路。

核心变化：
  - scripts/acceptance_smoke.py：验收冒烟脚本（完整问答链路）
  - scripts/check_project_guardrails.py：项目结构守护检查
  - tests/test_test_system.py：测试系统自身的单元测试

章节增量关系：

    第 17 章                              第 18 章（本章）
    ────────                              ────────────────
    质量评估（入库侧）               ──→   项目测试系统（全局）
    （无）                          ──→   守护检查 + 冒烟测试

子包结构（增量变化）：
  - 所有业务子包沿用第 17 章，本章不新增 qa_core 子包
  - scripts: 新增 acceptance_smoke.py、check_project_guardrails.py

快速入手：

    cd codealong/chapters/ch18_test_system
    python scripts/check_project_guardrails.py
    python scripts/acceptance_smoke.py

对外最常用 API（从子包导入）：

    from acceptance_smoke import run_acceptance_smoke
    from check_project_guardrails import run_guardrails
"""
