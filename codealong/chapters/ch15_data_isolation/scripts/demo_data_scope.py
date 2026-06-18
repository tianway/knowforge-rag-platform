# -*- coding: utf-8 -*-
"""第 15 章演示：数据域如何影响检索结果。

本脚本展示 DataScope 五维隔离对检索的过滤效果：

  DataScope 五元组：
    - tenant_id   —— 租户标识（不同租户数据完全隔离）
    - dataset_id  —— 数据集标识
    - visibility  —— 文档可见性（public: 所有人 / internal: 同租户 / private: 指定角色）
    - user_roles  —— 用户角色列表（用于 allowed_roles 匹配）

  build_source_expr() 将 DataScope 转换为 Milvus 过滤表达式，
  同时包含 source、kb_version、tenant_id、dataset_id、visibility、
  array_contains(allowed_roles, ...) 共 6 个过滤维度。

  演示要点：
    - default/public 用户 → 能看到当前 active 版本中的公开 IT 文档
    - tenant_b → 看不到 default 租户的数据（跨租户隔离）

使用示例：

    # 默认（public 用户）
    python scripts/demo_data_scope.py

    # 跨租户查询（应返回空结果）
    python scripts/demo_data_scope.py --tenant-id tenant_b
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# ── 路径设置 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.governance.data_scope import resolve_data_scope  # noqa: E402
from qa_core.governance.kb_versions import resolve_active_kb_version  # noqa: E402
from qa_core.retrieval.factory import get_doc_store  # noqa: E402
from qa_core.retrieval.filters import build_source_expr  # noqa: E402
from qa_core.scenarios.registry import resolve_scenario  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="第 15 章：数据隔离检索演示")
    parser.add_argument("--tenant-id", default="default", help="租户 ID")
    parser.add_argument("--dataset-id", default="default", help="数据集 ID")
    parser.add_argument("--visibility", default="public", choices=["public", "internal", "private"], help="文档可见性")
    parser.add_argument("--role", action="append", dest="roles", default=["public"], help="用户角色（可多次指定）")
    parser.add_argument("--query", default="VPN 故障 排查", help="检索查询")
    args = parser.parse_args()
    scenario = resolve_scenario()
    active_version = resolve_active_kb_version(None, scenario.scenario_id)

    # ── 构造 DataScope（自动清洗空白和去重） ──
    scope = resolve_data_scope(
        tenant_id=args.tenant_id,
        dataset_id=args.dataset_id,
        visibility=args.visibility,
        user_roles=args.roles,
    )

    # ── 执行检索（带数据域过滤） ──
    result = get_doc_store(scenario.doc_collection).search(
        args.query,
        k=5,
        source_filter="it",
        kb_version=active_version,
        valid_sources=scenario.valid_sources,
        data_scope=scope,
        source_type="doc",
    )

    # ── 输出数据域参数、过滤表达式和匹配结果 ──
    payload = {
        "data_scope": scope.as_dict(),
        "filter_expr": build_source_expr("it", active_version, scenario.valid_sources, scope),
        "matched_sources": result.source_payloads(limit=5),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
