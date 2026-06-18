# -*- coding: utf-8 -*-
"""第 14 章：知识库版本管理单元测试。"""

import sys
import unittest
from pathlib import Path

from sqlalchemy import text


CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.application.service import QAService  # noqa: E402
from qa_core.governance.kb_versions import (  # noqa: E402
    KB_ACTIVE_TABLE,
    KB_VERSIONS_TABLE,
    KnowledgeBaseVersionStore,
)


class KBVersionChapter14Test(unittest.TestCase):
    """第 14 章知识库版本管理测试套件。"""

    scenario_id = "enterprise_knowledge"

    def setUp(self) -> None:
        """记录原 active 指针，并清理本测试使用的版本号。"""
        self.store = KnowledgeBaseVersionStore(self.scenario_id)
        self.store.ensure_tables()
        self._original_pointer = self.store._active_pointer()
        self._cleanup_test_rows()
        self._restore_original_pointer()

    def tearDown(self) -> None:
        """恢复原 active 指针，避免测试污染真实入库版本。"""
        self._cleanup_test_rows()
        self._restore_original_pointer()

    def _restore_original_pointer(self) -> None:
        """恢复进入测试前的 active/previous 指针。"""
        with self.store.engine.begin() as conn:
            conn.execute(
                text(
                    f"""
                    INSERT INTO {KB_ACTIVE_TABLE}
                        (scenario_id, active_kb_version, previous_kb_version)
                    VALUES
                        (:scenario_id, :active_kb_version, :previous_kb_version)
                    ON DUPLICATE KEY UPDATE
                        active_kb_version=VALUES(active_kb_version),
                        previous_kb_version=VALUES(previous_kb_version)
                    """
                ),
                {
                    "scenario_id": self.scenario_id,
                    "active_kb_version": self._original_pointer[0],
                    "previous_kb_version": self._original_pointer[1],
                },
            )

    def _cleanup_test_rows(self) -> None:
        """删除本章测试创建的 kb_v* 记录。"""
        with self.store.engine.begin() as conn:
            conn.execute(
                text(f"DELETE FROM {KB_VERSIONS_TABLE} WHERE scenario_id=:scenario_id AND kb_version LIKE 'kb_v%'"),
                {"scenario_id": self.scenario_id},
            )

    def test_new_versions_start_as_active_when_no_active_exists(self) -> None:
        """首次创建版本时应自动成为 active。"""
        with self.store.engine.begin() as conn:
            conn.execute(
                text(
                    f"""
                    UPDATE {KB_ACTIVE_TABLE}
                    SET active_kb_version='', previous_kb_version=''
                    WHERE scenario_id=:scenario_id
                    """
                ),
                {"scenario_id": self.scenario_id},
            )
        version = self.store.ensure_version("kb_v1")

        self.assertEqual(version.status, "ACTIVE")
        self.assertEqual(self.store.resolve_active_version(), "kb_v1")

    def test_activate_moves_previous_active_back_to_staged(self) -> None:
        """激活新版本时，前一个活跃版本应回退为 staged。"""
        self.store.ensure_version("kb_v1")
        self.store.ensure_version("kb_v2")
        self.store.activate_version("kb_v1")
        self.store.activate_version("kb_v2")

        self.assertEqual(self.store.get("kb_v2").status, "ACTIVE")
        self.assertEqual(self.store.get("kb_v1").status, "STAGED")
        self.assertEqual(self.store.data["previous_version"], "kb_v1")

    def test_archive_rejects_active_version(self) -> None:
        """禁止直接归档当前活跃版本，应抛出 ValueError。"""
        self.store.ensure_version("kb_v1")
        self.store.activate_version("kb_v1")

        with self.assertRaises(ValueError):
            self.store.archive_version("kb_v1")

    def test_archive_non_active_version(self) -> None:
        """归档非活跃版本后状态应为 archived。"""
        self.store.ensure_version("kb_v1")
        self.store.ensure_version("kb_v2")
        self.store.activate_version("kb_v2")
        archived = self.store.archive_version("kb_v1")

        self.assertEqual(archived.status, "ARCHIVED")

    def test_resolve_active_version(self) -> None:
        """resolve_active_version 无参时返回当前活跃版本 ID。"""
        self.store.ensure_version("kb_v1")
        self.store.activate_version("kb_v1")

        self.assertEqual(self.store.resolve_active_version(), "kb_v1")
        self.assertEqual(self.store.resolve_active_version("kb_v1"), "kb_v1")

    def test_api_payload_helpers(self) -> None:
        """as_payload() 返回 MySQL 存储来源和版本列表。"""
        self.store.ensure_version("kb_v1")
        self.store.activate_version("kb_v1")

        payload = self.store.as_payload()

        self.assertEqual(payload["metadata_store"], "mysql")
        self.assertEqual(payload["active_version"], "kb_v1")
        self.assertEqual(payload["versions"][0]["kb_version"], "kb_v1")

    def test_record_ingest_result_updates_stats(self) -> None:
        """入库统计应写入 MySQL 版本记录。"""
        self.store.ensure_version("kb_v1")
        version = self.store.record_ingest_result("kb_v1", content_type="doc", count=3, source="finance")

        self.assertEqual(version.stats["last_doc_count"], 3)
        self.assertEqual(version.stats["doc_ingest_runs"], 1)
        self.assertIn("finance", version.sources)

    def test_follow_up_debug_keeps_query_variants_with_kb_version(self) -> None:
        """验证知识库版本参数接入后，追问变体不会退化。"""
        service = QAService()
        list(service.stream_query("报销需要保留哪些材料？", source_filter="finance", session_id="follow-up-s14"))
        debug = service.debug_retrieval("那审批呢", source_filter="finance", session_id="follow-up-s14")

        self.assertEqual(debug["intent"]["intent"], "FOLLOW_UP")
        self.assertNotEqual(debug["rewritten_query"], "那审批呢")
        self.assertIn("审批", debug["rewritten_query"])
        self.assertEqual(debug["retrieval_plan"]["query_variants"][0], debug["rewritten_query"])


if __name__ == "__main__":
    unittest.main()
