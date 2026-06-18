# -*- coding: utf-8 -*-
"""第 06 章沿用的意图识别数据结构。

本章只保留跟入口路由闭环直接相关的数据结构：
  - Intent：用户问题的语义类型（6 种）
  - IntentResult：意图分类结果（含直答文案和检索元信息）

这里不引入 LLM 结构化分类器。规则无法细分的问题默认进入
KNOWLEDGE_QUERY，让第 05 章先保持清晰、稳定、可离线运行。

置信度常量不是模型概率，而是"规则有多确定"的工程分档：
  ┌──────────┬──────────────────────────────────┐
  │ 区间      │ 含义                              │
  ├──────────┼──────────────────────────────────┤
  │ 0.95~0.99│ 确定性规则：模式 100% 确定，无歧义   │
  │ 0.80~0.84│ 强规则：关键词/句式命中，高置信      │
  │ 0.60     │ 默认兜底：规则无法判断时的最低置信    │
  └──────────┴──────────────────────────────────┘
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

# ============================================================================
# Intent — 六种业务意图枚举
# ============================================================================

Intent = Literal[
    "GREETING",         # 问候/感谢 — 直答欢迎语或"不客气"
    "FOLLOW_UP",        # 追问 — requires_rewrite=True → 第 07 章追问改写消费
    "KNOWLEDGE_QUERY",  # 知识查询 — 需查文档的深度问题 → 走完整检索+生成
    "FAQ_QUERY",        # FAQ 查询 — 高频标准问答 → 可走 FAQ 精确命中或检索
    "HUMAN_SERVICE",    # 转人工 — 直答联系方式
    "OUT_OF_SCOPE",     # 越界 — 直答拒绝文案
]

# 合法意图白名单（本章未用于 LLM 校验，保留供后续章节）
VALID_INTENTS: set[str] = {
    "GREETING",
    "FOLLOW_UP",
    "KNOWLEDGE_QUERY",
    "FAQ_QUERY",
    "HUMAN_SERVICE",
    "OUT_OF_SCOPE",
}

# ============================================================================
# 置信度常量 — 规则确定性分档（不是模型概率）
# ============================================================================
# 这些值用于日志、测试断言和后续检索计划中的阈值判断。
# 真正上线前需要结合测试集、误判样本和业务反馈继续调整。

CONFIDENCE_EXACT_RULE = 0.99       # 确定性最高 — 空问题、问候、感谢（模式 100% 确定）
CONFIDENCE_HANDOFF_RULE = 0.98     # 转人工 — HUMAN_SERVICE_PATTERN 命中 + 短问题
CONFIDENCE_SCOPE_RULE = 0.96       # 越界 — OUT_OF_SCOPE_PATTERN 命中（不限 anchor）
CONFIDENCE_FOLLOW_UP = 0.80        # 追问 — 有历史 + FOLLOW_UP_HINTS（有误判可能）
CONFIDENCE_FAQ_RULE = 0.82         # FAQ 规则 — FAQ_HINTS 或 FAQ 句式命中
CONFIDENCE_KNOWLEDGE_RULE = 0.84   # 知识规则 — KNOWLEDGE_HINTS 命中
CONFIDENCE_DEFAULT_KNOWLEDGE = 0.60  # 默认兜底 — 规则无法判断，最低置信

# ============================================================================
# IntentResult — 意图分类的统一输出
# ============================================================================


@dataclass(frozen=True)
class IntentResult:
    """意图分类结果（不可变）。

    不管走直答规则还是检索意图规则，最终都返回此结构。

    字段说明：
      - intent: 用户问题属于哪类意图（六选一）
      - direct_answer: 可直接返回的文案。
        GREETING/HUMAN_SERVICE/OUT_OF_SCOPE 有值；
        FAQ_QUERY/KNOWLEDGE_QUERY/FOLLOW_UP 为 None（需要后续检索）
      - confidence: 规则确定性分档，方便日志和测试观察
      - reason: 命中的规则标识（如 "greeting_rule"、"faq_rule"、
        "default_knowledge"），用于日志追踪
      - requires_rewrite: FOLLOW_UP 时为 True → 第 07 章追问改写消费
      - suggested_source: 从问题关键词推断的资料分类（如 "hr"、"finance"），
        → 第 08 章混合检索时做 source 过滤
    """

    intent: Intent
    direct_answer: str | None = None
    confidence: float = CONFIDENCE_DEFAULT_KNOWLEDGE
    reason: str = "default_knowledge"
    requires_rewrite: bool = False
    suggested_source: str | None = None

    @property
    def answer(self) -> str | None:
        """兼容早期跟敲代码中的 ``answer`` 字段名。

        早期版本字段叫 answer，后改为 direct_answer 以更清晰表达
        "不检索直接回答" 的语义。此 property 保留向后兼容。
        """
        return self.direct_answer

    def as_dict(self) -> dict[str, object]:
        """转换为 demo 脚本更容易展示的字典。

        刻意省略 direct_answer：展示 dict 时只保留分类元信息，
        直答文案由 route.answer 单独输出。
        """
        return {
            "intent": self.intent,
            "confidence": self.confidence,
            "reason": self.reason,
            "requires_rewrite": self.requires_rewrite,
            "suggested_source": self.suggested_source,
        }
