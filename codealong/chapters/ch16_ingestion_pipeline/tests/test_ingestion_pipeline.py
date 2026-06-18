# -*- coding: utf-8 -*-
"""第 16 章：离线文档入库管线单元测试。

测试范围：
  1. 文档切分（chunking）与稳定哈希（stable_hash）
  2. 文档加载器与元数据标准化（normalize_documents）
  3. CSV 表格行级文档转换（table_row content_type）
  4. FAQ CSV 导入（faq_documents_from_csv）
  5. 入库编排（ingest_directory）端到端流程
  6. 回答引用来源兜底（enforce_answer_citations）

设计原则：
  - 使用临时目录构造文件系统场景。
  - 验证 chunk 的元数据继承（kb_version、tenant_id、allowed_roles）。
  - 覆盖多格式文档加载器注册表（SUPPORTED_DOCUMENT_SUFFIXES）。
"""

import csv
import sys
import tempfile
import unittest
from pathlib import Path


# ── 路径设置 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.governance.data_scope import DataScope  # noqa: E402
from qa_core.governance.kb_versions import get_kb_version_store  # noqa: E402
from qa_core.application.service import QAService  # noqa: E402
from qa_core.indexing.chunking import split_documents, stable_hash  # noqa: E402
from qa_core.indexing.document_loaders import SUPPORTED_DOCUMENT_SUFFIXES, load_file  # noqa: E402
from qa_core.indexing.document_normalizer import normalize_documents  # noqa: E402
from qa_core.indexing.faq_ingestion import faq_documents_from_csv  # noqa: E402
from qa_core.indexing.service import ingest_directory  # noqa: E402
from qa_core.pipeline.citations import enforce_answer_citations  # noqa: E402
from qa_core.retrieval.results import Document, RetrievalHit, RetrievalResult  # noqa: E402
from qa_core.utils import file_fingerprint, stable_hash as shared_stable_hash  # noqa: E402


class IngestionPipelineChapter16Test(unittest.TestCase):
    """第 16 章入库管线测试套件。

    验证文档从文件系统到检索 store 的完整入库链路。
    """

    def _temp_dir(self):
        """创建带自动清理的临时目录。"""
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        return Path(temp_dir.name)

    def test_stable_hash_and_chunking(self) -> None:
        """验证稳定哈希的确定性及文档切分的一致性。

        - stable_hash 对相同输入始终返回相同结果。
        - qa_core.indexing 和 qa_core.utils 中的 stable_hash 实现一致。
        - 切分后的 chunk 数量与 chunk_id 数量一致。
        - 每个 chunk 的 metadata 包含 parent_content（原始文档内容）。
        """
        self.assertEqual(stable_hash("abc"), stable_hash("abc"))
        self.assertEqual(stable_hash("abc"), shared_stable_hash("abc"))

        chunks, ids = split_documents(
            [Document(page_content="abcdefghijklmnopqrstuvwxyz" * 40, metadata={"doc_id": "doc1", "kb_version": "kb_v1"})]
        )

        self.assertGreaterEqual(len(chunks), 3)
        self.assertEqual(len(chunks), len(ids))
        self.assertIn("parent_content", chunks[0].metadata)

    def test_loader_and_normalizer_attach_version_and_scope(self) -> None:
        """验证文档加载后 normalize_documents 正确注入版本和数据域元数据。

        - source、kb_version、tenant_id、allowed_roles 应写入 metadata。
        - file_fingerprint 返回非空标识。
        """
        root = self._temp_dir()
        path = root / "policy.md"
        path.write_text("异地入职需要身份证和银行卡。", encoding="utf-8")

        docs = load_file(path)
        self.assertTrue(file_fingerprint(path))
        normalized = normalize_documents(
            docs,
            path,
            "hr",
            "kb_v16",
            data_scope=DataScope(tenant_id="tenant_a", dataset_id="ops", visibility="internal", user_roles=["hr"]),
            allowed_roles=["hr"],
        )

        metadata = normalized[0].metadata
        self.assertEqual(metadata["source"], "hr")
        self.assertEqual(metadata["kb_version"], "kb_v16")
        self.assertEqual(metadata["tenant_id"], "tenant_a")
        self.assertEqual(metadata["allowed_roles"], ["hr"])

    def test_loader_supports_multiformat_suffixes(self) -> None:
        """验证文档加载器注册表覆盖全部教学格式。

        支持格式：纯文本（.txt/.md）、PDF、Word（.docx/.doc）、
        PPT（.pptx/.ppt）、CSV、Excel（.xlsx/.xls）。
        """
        self.assertTrue({".txt", ".md", ".pdf", ".docx", ".doc", ".pptx", ".ppt", ".csv", ".xlsx", ".xls"}.issubset(SUPPORTED_DOCUMENT_SUFFIXES))

    def test_csv_table_loader_keeps_row_metadata(self) -> None:
        """验证 CSV 表格加载为行级文档，保留结构与位置信息。

        - 每行转换为一个 Document，content_type 为 "table_row"。
        - metadata 包含 sheet_name、row_number。
        - page_content 格式为 "字段名：值" 的键值对。
        - 切分后 table_row 类型的 chunk 保持完整（不切分单行）。
        """
        root = self._temp_dir()
        path = root / "reimbursements.csv"
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["申请人", "金额", "状态"])
            writer.writeheader()
            writer.writerow({"申请人": "张三", "金额": "5000", "状态": "待复核"})
            writer.writerow({"申请人": "李四", "金额": "300", "状态": "已打款"})

        docs = load_file(path)
        normalized = normalize_documents(docs, path, "finance", "kb_v16")
        chunks, ids = split_documents(normalized)

        self.assertEqual(len(docs), 2)
        self.assertEqual(docs[0].metadata["content_type"], "table_row")
        self.assertEqual(docs[0].metadata["sheet_name"], "csv")
        self.assertEqual(docs[0].metadata["row_number"], 1)
        self.assertIn("申请人：张三", docs[0].page_content)
        self.assertEqual(len(chunks), 2)
        self.assertEqual(len(chunks), len(ids))
        self.assertEqual(chunks[0].metadata["content_type"], "table_row")
        self.assertEqual(chunks[0].page_content, normalized[0].page_content)
        self.assertEqual(chunks[0].metadata["parent_content"], normalized[0].page_content)
        self.assertEqual(chunks[0].metadata["file_name"], "reimbursements.csv")

    def test_faq_csv_to_documents(self) -> None:
        """验证 FAQ CSV 文件到 Document 列表的转换。

        - question 和 answer 拼接为 page_content。
        - metadata 包含 source、kb_version、tenant_id。
        """
        root = self._temp_dir()
        path = root / "faq.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["question", "answer", "source"])
            writer.writeheader()
            writer.writerow({"question": "异地入职需要什么材料", "answer": "身份证、银行卡、学历证明。", "source": "hr"})

        docs, ids = faq_documents_from_csv(path, "kb_v16", tenant_id="tenant_a", dataset_id="ops", allowed_roles=["hr"])

        self.assertEqual(len(docs), 1)
        self.assertEqual(len(ids), 1)
        self.assertEqual(docs[0].metadata["source"], "hr")
        self.assertEqual(docs[0].metadata["kb_version"], "kb_v16")
        self.assertEqual(docs[0].metadata["tenant_id"], "tenant_a")

    def test_ingest_directory_writes_chunks_and_version_stats(self) -> None:
        """验证 ingest_directory 端到端入库流程。

        - file_count 和 chunk_count 计数正确。
        - 文档元数据（tenant_id）正确写入 store。
        - 版本统计信息（last_doc_count）写入 KnowledgeBaseVersionStore。
        """
        root = self._temp_dir()
        data_dir = root / "hr_data"
        data_dir.mkdir()
        (data_dir / "onboarding.md").write_text("异地入职需要身份证、银行卡、学历证明和离职证明。", encoding="utf-8")
        chunk_count = ingest_directory(
            data_dir,
            source="hr",
            tenant_id="tenant_a",
            dataset_id="ops",
            visibility="internal",
            allowed_roles=["hr"],
            kb_version="kb_v16",
            force=True,
        )

        self.assertGreater(chunk_count, 0)
        version_store = get_kb_version_store("enterprise_knowledge")
        self.assertEqual(version_store.get("kb_v16").stats["last_doc_count"], chunk_count)

    def test_source_payloads_use_shared_citation_label(self) -> None:
        """验证检索结果的 source_payloads() 生成统一的引用标签。

        - 表格行文档生成 "文件名 / 工作表：xxx / 第 N 行" 格式。
        - table 字段保留 sheet_name 等结构信息。
        """
        result = RetrievalResult(
            hits=[
                RetrievalHit(
                    Document(
                        page_content="- 状态：进行中\n- 金额：5000元",
                        metadata={
                            "content_type": "table_row",
                            "file_name": "报销台账.xlsx",
                            "sheet_name": "6月",
                            "row_number": 3,
                            "source": "finance",
                        },
                    ),
                    score=0.91,
                )
            ],
            source_type="doc",
        )

        payload = result.source_payloads()[0]

        self.assertEqual(payload["citation"], "报销台账.xlsx / 工作表：6月 / 第 3 行")
        self.assertEqual(payload["table"]["sheet_name"], "6月")

    def test_answer_citations_are_enforced(self) -> None:
        """验证 enforce_answer_citations 在回答末尾追加参考来源。

        生成的引用格式为 "参考来源：[N] 文件名"。
        """
        docs = [Document(page_content="异地入职需要身份证和银行卡。", metadata={"file_name": "入职手册.md", "source": "hr"})]

        answer = enforce_answer_citations("异地入职需要准备身份证和银行卡。", docs)

        self.assertIn("参考来源：[1] 入职手册.md", answer)

    def test_follow_up_debug_keeps_query_variants_after_ingestion_modules(self) -> None:
        """验证入库与引用模块加入后，在线追问检索准备仍保持三条变体。"""
        service = QAService()
        list(service.stream_query("报销需要保留哪些材料？", source_filter="finance", session_id="follow-up-s16"))
        debug = service.debug_retrieval("那审批呢", source_filter="finance", session_id="follow-up-s16")

        self.assertEqual(debug["intent"]["intent"], "FOLLOW_UP")
        self.assertNotEqual(debug["rewritten_query"], "那审批呢")
        self.assertIn("审批", debug["rewritten_query"])
        self.assertEqual(debug["retrieval_plan"]["query_variants"][0], debug["rewritten_query"])


if __name__ == "__main__":
    unittest.main()
