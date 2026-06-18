# -*- coding: utf-8 -*-
"""第 16 章演示：文档和 FAQ 入库闭环。

本脚本展示离线入库管线的完整流程 —— 从文件系统到检索 Store：

  入库步骤：
    1. 创建临时数据目录（含 .md 文档和 FAQ CSV）
    2. ingest_directory()  —— 加载文档 → 标准化元数据 → 切分 → 写入 store
    3. faq_documents_from_csv() —— 解析 FAQ CSV → 生成 FAQ Document
    4. 输出版本统计和元数据验证结果

  入库过程中自动注入的元数据：
    - source、kb_version     —— 来源和版本标识
    - tenant_id、dataset_id  —— 数据域隔离
    - allowed_roles          —— 访问控制

  本演示使用临时目录，执行完毕自动清理。

使用示例：

    python scripts/demo_ingestion.py
"""

from __future__ import annotations

import csv
import json
import sys
import tempfile
from pathlib import Path

# ── 路径设置 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.governance.kb_versions import get_kb_version_store  # noqa: E402
from qa_core.indexing.faq_ingestion import faq_documents_from_csv  # noqa: E402
from qa_core.indexing.service import ingest_directory  # noqa: E402


def main() -> None:
    # ── 使用临时目录构造文件系统场景 ──
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)

        # ── 创建演示文档 ──
        data_dir = root / "hr_data"
        data_dir.mkdir()
        (data_dir / "onboarding.md").write_text(
            "异地入职需要身份证、银行卡、学历证明和离职证明。", encoding="utf-8"
        )

        # ── 创建演示 FAQ CSV ──
        faq_csv = root / "faq.csv"
        with faq_csv.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["question", "answer", "source"])
            writer.writeheader()
            writer.writerow({
                "question": "异地入职需要什么材料",
                "answer": "身份证、银行卡、学历证明和离职证明。",
                "source": "hr",
            })

        # ── 初始化 MySQL 版本管理 ──
        version_store = get_kb_version_store("enterprise_knowledge")
        version_store.ensure_version("kb_demo_v16")

        # ── 执行文档入库 ──
        chunk_count = ingest_directory(
            data_dir,
            source="hr",
            scenario_id="enterprise_knowledge",
            tenant_id="tenant_a",
            dataset_id="ops",
            visibility="internal",
            allowed_roles=["hr"],
            kb_version="kb_demo_v16",
            force=True,
        )

        # ── 执行 FAQ 入库 ──
        faq_docs, faq_ids = faq_documents_from_csv(
            faq_csv,
            "kb_demo_v16",
            scenario_id="enterprise_knowledge",
            tenant_id="tenant_a",
            dataset_id="ops",
            visibility="internal",
            allowed_roles=["hr"],
        )

        # ── 输出入库结果验证 ──
        payload = {
            "doc_chunks_written": chunk_count,
            "metadata_store": version_store.as_payload()["metadata_store"],
            "faq_ids": faq_ids,
            "first_faq_metadata": faq_docs[0].metadata if faq_docs else {},
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
