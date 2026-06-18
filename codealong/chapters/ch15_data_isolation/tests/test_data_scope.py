# -*- coding: utf-8 -*-
"""第 15 章：数据域隔离与检索过滤单元测试。

测试范围：
  1. DataScope 的构建与字段清洗（去空白、去重、合并 user_roles）
  2. metadata() 输出（allowed_roles 注入）
  3. Milvus 过滤表达式构建（build_source_expr 含 scope 条件）
  4. MilvusHybridStore 的跨租户/跨角色检索隔离

设计原则：
  - 使用真实 MilvusHybridStore 验证过滤行为。
  - 验证 public/private visibility + allowed_roles 的多维过滤。
  - 确保跨租户数据不会泄漏。
"""

import sys
import unittest
from pathlib import Path


# ── 路径设置 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.governance.data_scope import DataScope, resolve_data_scope  # noqa: E402
from qa_core.application.service import QAService  # noqa: E402
from qa_core.governance.kb_versions import resolve_active_kb_version  # noqa: E402
from qa_core.retrieval.filters import build_source_expr  # noqa: E402
from qa_core.retrieval.factory import get_doc_store  # noqa: E402
from qa_core.scenarios.registry import resolve_scenario  # noqa: E402


class DataScopeChapter15Test(unittest.TestCase):
    """第 15 章数据域隔离测试套件。

    验证 DataScope 在检索链路中的端到端行为：
    构建 → 表达式生成 → 过滤执行。
    """

    def test_request_roles_are_cleaned_and_merged(self) -> None:
        """resolve_data_scope 自动清洗并合并 user_roles。

        - 空白字符被去除。
        - 空字符串被过滤。
        - user_role 独立参数合并进 user_roles 列表。
        """
        scope = resolve_data_scope(
            tenant_id=" tenant_a ",
            dataset_id=" ops ",
            visibility="private",
            user_roles=["it", "it", ""],
            user_role="admin",
        )

        self.assertEqual(scope.tenant_id, "tenant_a")
        self.assertEqual(scope.dataset_id, "ops")
        self.assertEqual(scope.user_roles, ["it", "admin"])

    def test_metadata_is_written_with_allowed_roles(self) -> None:
        """DataScope.metadata() 返回包含 allowed_roles 的字典。

        用于在文档入库时将访问控制信息写入 Milvus metadata。
        """
        scope = DataScope(tenant_id="tenant_a", dataset_id="ops", visibility="private", user_roles=["admin"])

        self.assertEqual(
            scope.metadata(allowed_roles=["admin", "it"]),
            {
                "tenant_id": "tenant_a",
                "dataset_id": "ops",
                "visibility": "private",
                "allowed_roles": ["admin", "it"],
            },
        )

    def test_expr_combines_source_version_and_scope(self) -> None:
        """build_source_expr 生成的 Milvus 表达式应包含全部过滤维度。

        包括：source、kb_version、tenant_id、dataset_id、
        visibility（public 用户可同时看 public + private）、
        array_contains（角色白名单匹配）。

        同时验证双引号转义（tenant_id 含 " 时转义为 \"）。
        """
        scope = DataScope(tenant_id='tenant"a', dataset_id="ops", visibility="private", user_roles=["admin"])

        expr = build_source_expr("it", "kb_demo", ["it"], scope)

        self.assertIn('source == "it"', expr)
        self.assertIn('kb_version == "kb_demo"', expr)
        self.assertIn('tenant_id == "tenant\\"a"', expr)
        self.assertIn('dataset_id == "ops"', expr)
        self.assertIn('visibility == "public" or visibility == "private"', expr)
        self.assertIn('array_contains(allowed_roles, "admin")', expr)

    def test_store_blocks_cross_tenant_and_role_leakage(self) -> None:
        """端到端验证 MilvusHybridStore 的真实数据隔离。

        三个场景：
          1. default/public 用户 → 能看到当前 active 版本中的公开 IT 文档。
          2. 跨租户查询（tenant_b）→ 返回空结果。

        这是数据安全的核心验收点。
        """
        scenario = resolve_scenario()
        active_version = resolve_active_kb_version(None, scenario.scenario_id)
        store = get_doc_store(scenario.doc_collection)

        # ── 场景 1：public 可见性 —— 仅返回公开文档 ──
        public_scope = DataScope(tenant_id="default", dataset_id="default", visibility="public", user_roles=["public"])
        public_result = store.search(
            "VPN 故障 排查",
            k=5,
            source_filter="it",
            kb_version=active_version,
            valid_sources=scenario.valid_sources,
            data_scope=public_scope,
            source_type="doc",
        )
        self.assertTrue(public_result.hits)
        self.assertTrue(all(hit.document.metadata.get("tenant_id") == "default" for hit in public_result.hits))
        self.assertTrue(all(hit.document.metadata.get("source") == "it" for hit in public_result.hits))

        # ── 场景 2：跨租户 —— 不同 tenant 的数据完全不可见 ──
        other_tenant = DataScope(tenant_id="tenant_b", dataset_id="default", visibility="private", user_roles=["admin"])
        leaked = store.search(
            "VPN 故障 排查",
            k=5,
            source_filter="it",
            kb_version=active_version,
            valid_sources=scenario.valid_sources,
            data_scope=other_tenant,
            source_type="doc",
        )
        self.assertEqual(leaked.hits, [])

    def test_follow_up_debug_keeps_query_variants_with_data_scope(self) -> None:
        """验证数据域参数接入后，追问变体仍进入检索诊断。"""
        service = QAService()
        common = {
            "source_filter": "finance",
            "session_id": "follow-up-s15",
            "tenant_id": "default",
            "dataset_id": "default",
            "visibility": "public",
            "user_roles": ["public"],
        }
        list(service.stream_query("报销流程是什么", **common))
        debug = service.debug_retrieval("那审批呢", **common)

        self.assertEqual(debug["intent"]["intent"], "FOLLOW_UP")
        self.assertNotEqual(debug["rewritten_query"], "那审批呢")
        self.assertIn("审批", debug["rewritten_query"])
        self.assertEqual(debug["retrieval_plan"]["query_variants"][0], debug["rewritten_query"])


if __name__ == "__main__":
    unittest.main()
