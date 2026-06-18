# -*- coding: utf-8 -*-
"""第 18 章：项目测试系统与验收冒烟单元测试。

测试范围：
  1. 项目守护检查（check_project_guardrails）—— 验证目录结构完整性
  2. 验收冒烟测试（acceptance_smoke）—— 端到端跑通核心问答链路

设计原则：
  - guardrails 检查面向当前章节目录，确保跟敲项目结构没有被意外破坏。
  - acceptance_smoke 调用真实的流式问答链路，验证质量门禁计算结果。
  - 两者都是项目级健康检查，调用真实 Milvus、MySQL 和 LLM 链路。
"""

import sys
import unittest
from pathlib import Path


# ── 路径设置：章节根目录 + scripts 子目录 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))
sys.path.insert(0, str(CHAPTER_DIR / "scripts"))

from acceptance_smoke import run_acceptance_smoke  # noqa: E402
from check_project_guardrails import run_guardrails  # noqa: E402


class TestSystemChapter18Test(unittest.TestCase):
    """第 18 章项目测试系统套件。

    验证项目基础设施的完整性：
    - 目录结构符合跟敲规范
    - 核心链路（意图分类 → 检索 → 回答生成）可正常运行
    """

    def test_guardrails_pass_for_current_chapter(self) -> None:
        """验证当前章节目录通过项目守护检查。

        run_guardrails 扫描目录结构、文件命名等约定，
        报告中的 ok 字段为 True 表示全部通过。
        """
        report = run_guardrails(CHAPTER_DIR)

        self.assertTrue(report["ok"], report["issues"])

    def test_acceptance_smoke_exercises_core_chain(self) -> None:
        """验证验收冒烟测试跑通核心问答链路。

        - event_types 包含 "end" 表示流式问答正常完成。
        - FOLLOW_UP 追问“那审批呢”必须被真实 LLM 改写，并保留“审批”主题。
        - checks.quality_gate_passed 为 True 表示质量门禁通过。
        """
        report = run_acceptance_smoke()

        self.assertTrue(report["ok"], report)
        self.assertIn("end", report["event_types"])
        self.assertEqual(report["follow_up_intent"], "FOLLOW_UP")
        self.assertTrue(report["checks"]["follow_up_rewritten"])
        self.assertTrue(report["checks"]["follow_up_mentions_approval"])
        self.assertTrue(report["follow_up_rewritten_query"])
        self.assertIn("审批", report["follow_up_rewritten_query"])
        self.assertEqual(report["follow_up_query_variants"][0], report["follow_up_rewritten_query"])
        self.assertTrue(report["checks"]["quality_gate_passed"])


if __name__ == "__main__":
    unittest.main()
