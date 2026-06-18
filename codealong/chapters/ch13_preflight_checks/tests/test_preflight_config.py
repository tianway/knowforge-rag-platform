# -*- coding: utf-8 -*-
"""第 13 章：启动前置校验与配置管理单元测试。

测试范围：
  1. 运行时环境校验返回真实依赖摘要
  2. FastAPI app 创建时携带 preflight_summary
  3. QAService 在前置校验章节后仍保持追问闭环

设计原则：
  - 不构造临时配置。
  - 使用完整项目的真实模型、场景、Milvus、MySQL 和 LLM 配置。
"""

import sys
import unittest
from pathlib import Path


# ── 路径设置 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from app import create_app  # noqa: E402
from qa_core.application.service import QAService  # noqa: E402
from qa_core.config.preflight import validate_runtime_environment  # noqa: E402


class PreflightChapter13Test(unittest.TestCase):
    """第 13 章前置校验测试套件。

    验证启动时配置完整性检查和 API 接入后的真实运行链路。
    """

    def test_validate_runtime_environment_returns_real_summary(self) -> None:
        """真实前置校验通过后应返回当前业务场景和 active KB 版本。"""
        summary = validate_runtime_environment()

        self.assertEqual(summary["scenario_id"], "enterprise_knowledge")
        self.assertTrue(str(summary["active_kb_version"]).startswith("kb_enterprise_knowledge_"))
        self.assertIn("enterprise_knowledge", summary["available_scenarios"])

    def test_app_stores_preflight_summary(self) -> None:
        """验证 create_app(run_preflight=True) 将校验摘要写入 app.state。

        摘要中应包含成功加载的 scenario_id。
        """
        app = create_app(run_preflight=True)
        if app is not None:
            self.assertEqual(app.state.preflight_summary["scenario_id"], "enterprise_knowledge")

    def test_follow_up_debug_payload_keeps_query_variants_after_preflight(self) -> None:
        """验证启动校验章节接入 API 后，追问变体仍保持闭环。"""
        service = QAService()
        list(service.stream_query("报销需要保留哪些材料？", "finance", "follow-up-s13"))
        payload = service.debug_retrieval("那审批呢", "finance", "follow-up-s13")

        self.assertEqual(payload["intent"]["intent"], "FOLLOW_UP")
        self.assertNotEqual(payload["rewritten_query"], "那审批呢")
        self.assertIn("审批", payload["rewritten_query"])
        self.assertEqual(payload["retrieval_plan"]["query_variants"][0], payload["rewritten_query"])


if __name__ == "__main__":
    unittest.main()
