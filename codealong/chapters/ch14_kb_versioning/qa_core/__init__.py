"""第 14 章 QA Core 包 — 知识库版本管理。

本章引入知识库的多版本管理能力：每个知识库版本有独立的文档集合，
支持 staged（暂存）→ active（激活）→ archived（归档）的完整生命周期。
检索时自动使用当前活跃版本，入库时写入指定版本。

核心变化：
  - qa_core/governance/kb_versions.py：KnowledgeBaseVersionStore
    （基于 MySQL 控制面表的知识库版本状态机）
  - qa_core/memory/base.py：MySQL Store 基类与表名校验
  - qa_core/common.py：qa_core 内部复用的轻量公共工具
  - qa_core/api/kb_versions.py：版本管理 API（创建/激活/归档）
  - 检索过滤表达式新增 kb_version 维度

章节增量关系：

    第 13 章                              第 14 章（本章）
    ────────                              ────────────────
    检索过滤（source 单维度）        ──→   检索过滤（source + kb_version 双维度）
    （无）                          ──→   知识库版本生命周期管理

子包结构（增量变化）：
  - intent/scenarios/retrieval/pipeline/llm/prompts/api/memory/config: 沿用第 13 章
  - governance: 第 14 章扩展 — kb_versions.py（版本管理）、data_scope.py（沿用）
  - common.py: 第 14 章新增 — 公共工具函数
  - memory/base.py: 第 14 章复用 — MySQL 存储基类

快速入手 —— 从 demo 脚本开始：

    cd codealong/chapters/ch14_kb_versioning
    python scripts/demo_kb_versions.py

对外最常用 API（从子包导入）：

    from qa_core.governance.kb_versions import KnowledgeBaseVersionStore, KB_VERSION_STATUS_ACTIVE
"""
