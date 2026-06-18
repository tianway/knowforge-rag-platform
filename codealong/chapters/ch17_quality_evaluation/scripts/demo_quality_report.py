# -*- coding: utf-8 -*-
"""第 17 章演示：构建入库质量报告。

本脚本展示 build_ingestion_quality_report() 的端到端编排，
将第 16 章的入库产物送入多维度质量检测：

  质量检测维度：
    1. 文件加载  —— 统计加载文件数
    2. Chunk 质量 —— 检测过短、重复内容（table_row 类型豁免过短检查）
    3. FAQ 质量   —— 检测重复问题、无效来源、答案有效性
    4. 冲突检测   —— FAQ 标准答案 vs 正文资料的数值/事实不一致

  输出字段：
    - files_loaded_count          —— 加载文件数
    - faq_quality.valid_record_count —— 有效 FAQ 记录数
    - faq_document_conflicts.conflict_count —— FAQ 与正文冲突数
    - warnings                    —— 需要人工复核的质量提示
    - failed_files_count/conflict_count —— 阻断性质量问题统计

  本演示使用临时目录，执行完毕自动清理。

使用示例：

    python scripts/demo_quality_report.py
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

from qa_core.quality.ingestion import build_ingestion_quality_report  # noqa: E402


def main() -> None:
    # ── 使用临时目录构造数据场景 ──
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

        # ── 构建入库质量报告（整合全部检测维度） ──
        report = build_ingestion_quality_report(
            data_dir=data_dir,
            faq_csv=faq_csv,
            kb_version="kb_demo_v17",
            tenant_id="tenant_a",
            dataset_id="ops",
            allowed_roles=["hr"],
        )

        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
