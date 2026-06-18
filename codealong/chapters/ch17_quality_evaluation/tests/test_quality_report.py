# -*- coding: utf-8 -*-
"""第 17 章：知识库质量评估单元测试。

测试范围：
  1. Chunk 质量检测（过短、重复内容）
  2. FAQ CSV 质量检测（重复问题、无效来源）
  3. FAQ 与正文资料冲突检测（数值不一致）
  4. 入库质量报告编排（build_ingestion_quality_report 端到端）

设计原则：
  - 使用内存 Document 对象构造测试场景。
  - table_row 类型的 chunk 不因过短被误报。
  - 通过 warnings、failed_files_count、conflict_count 等真实报告字段综合判定质量门禁。
"""

import csv
import sys
import tempfile
import unittest
from pathlib import Path


# ── 路径设置 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.quality.chunk import analyze_chunk_quality  # noqa: E402
from qa_core.quality.conflicts import detect_faq_document_conflicts  # noqa: E402
from qa_core.quality.faq import analyze_faq_csv  # noqa: E402
from qa_core.quality.ingestion import build_ingestion_quality_report  # noqa: E402
from qa_core.application.service import QAService  # noqa: E402
from qa_core.retrieval.results import Document  # noqa: E402


class QualityReportChapter17Test(unittest.TestCase):
    """第 17 章质量评估测试套件。

    覆盖入库前和入库后的质量检测链路：
    chunk → FAQ → 冲突 → 综合报告。
    """

    def _temp_dir(self):
        """创建带自动清理的临时目录。"""
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        return Path(temp_dir.name)

    def _faq_csv(self, root: Path, rows: list[dict[str, str]]) -> Path:
        """在临时目录中创建一个 FAQ CSV 文件并返回路径。"""
        path = root / "faq.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["question", "answer", "source"])
            writer.writeheader()
            writer.writerows(rows)
        return path

    def test_chunk_quality_detects_short_and_duplicate_content(self) -> None:
        """验证 chunk 质量检测识别过短内容和重复内容。

        - "短"（1 字符）→ too_short
        - 两个完全相同的较长 chunk → duplicate_content
        """
        chunks = [
            Document(page_content="短", metadata={"chunk_id": "c1", "source": "hr"}),
            Document(page_content="重复内容足够长用于检测重复内容", metadata={"chunk_id": "c2", "source": "hr"}),
            Document(page_content="重复内容足够长用于检测重复内容", metadata={"chunk_id": "c3", "source": "hr"}),
        ]

        issues, stats = analyze_chunk_quality(chunks)
        issue_names = {item["issue"] for item in issues}

        self.assertIn("too_short", issue_names)
        self.assertIn("duplicate_content", issue_names)
        self.assertEqual(stats["chunk_count"], 3)

    def test_table_row_chunk_is_not_flagged_as_too_short(self) -> None:
        """验证表格行（table_row）类型的短 chunk 不会被误报为过短。

        表格行天然较短（如 "状态：完成"），不应触发 too_short 警告。
        """
        chunks = [
            Document(page_content="状态：完成", metadata={"chunk_id": "t1", "source": "finance", "content_type": "table_row"}),
        ]

        issues, _ = analyze_chunk_quality(chunks)

        self.assertNotIn("too_short", {item["issue"] for item in issues})

    def test_faq_quality_detects_duplicates_and_invalid_source(self) -> None:
        """验证 FAQ 质量检测：重复问题和无效来源。

        - 相同 question 出现两次 → duplicate_questions。
        - source 不在有效来源白名单中 → invalid_sources。
        """
        root = self._temp_dir()
        faq_csv = self._faq_csv(
            root,
            [
                {"question": "异地入职需要什么材料", "answer": "身份证", "source": "hr"},
                {"question": "异地入职需要什么材料", "answer": "银行卡", "source": "unknown"},
            ],
        )

        result = analyze_faq_csv(faq_csv, ["hr"])

        self.assertEqual(result["duplicate_questions"], ["异地入职需要什么材料"])
        self.assertEqual(result["invalid_sources"][0]["source"], "unknown")

    def test_conflict_detector_finds_numeric_mismatch(self) -> None:
        """验证 FAQ 标准答案与正文资料的数值冲突检测。

        FAQ 说 "超过5000元"，正文说 "超过3000元" → numeric_mismatch。
        """
        root = self._temp_dir()
        faq_csv = self._faq_csv(root, [{"question": "报销超过多少需要审批", "answer": "超过5000元需要审批", "source": "finance"}])
        chunks = [Document(page_content="报销超过3000元需要负责人审批。", metadata={"source": "finance", "chunk_id": "c1"})]

        result = detect_faq_document_conflicts(faq_csv, chunks)

        self.assertEqual(result["issue_counts"]["numeric_mismatch"], 1)

    def test_ingestion_quality_report_uses_chapter16_outputs(self) -> None:
        """验证 build_ingestion_quality_report 端到端编排。

        整合文件加载、FAQ 质量、chunk 质量、冲突检测四个维度，
        当没有解析失败、FAQ 有效且没有冲突时视为质量门禁通过。
        """
        root = self._temp_dir()
        data_dir = root / "hr_data"
        data_dir.mkdir()
        (data_dir / "onboarding.md").write_text("异地入职需要身份证、银行卡、学历证明和离职证明。", encoding="utf-8")
        faq_csv = self._faq_csv(root, [{"question": "异地入职需要什么材料", "answer": "身份证、银行卡、学历证明和离职证明。", "source": "hr"}])

        report = build_ingestion_quality_report(
            data_dir=data_dir,
            faq_csv=faq_csv,
            kb_version="kb_v17",
            tenant_id="tenant_a",
            dataset_id="ops",
            allowed_roles=["hr"],
        )

        self.assertEqual(report["files_loaded_count"], 1)
        self.assertEqual(report["faq_quality"]["valid_record_count"], 1)
        self.assertEqual(report["faq_document_conflicts"]["conflict_count"], 0)
        self.assertEqual(report["failed_files_count"], 0)
        self.assertFalse(report["faq_quality"]["duplicate_questions"])

    def test_follow_up_debug_keeps_query_variants_with_quality_gate(self) -> None:
        """验证质量评估章节没有破坏在线追问变体闭环。"""
        service = QAService()
        list(service.stream_query("报销需要保留哪些材料？", source_filter="finance", session_id="follow-up-s17"))
        debug = service.debug_retrieval("那审批呢", source_filter="finance", session_id="follow-up-s17")

        self.assertEqual(debug["intent"]["intent"], "FOLLOW_UP")
        self.assertNotEqual(debug["rewritten_query"], "那审批呢")
        self.assertIn("审批", debug["rewritten_query"])
        self.assertEqual(debug["retrieval_plan"]["query_variants"][0], debug["rewritten_query"])


if __name__ == "__main__":
    unittest.main()
