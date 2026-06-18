# -*- coding: utf-8 -*-
"""第 18 章：跟敲项目验收冒烟。"""

from __future__ import annotations

import csv
import json
import sys
import tempfile
from pathlib import Path

CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.application.service import QAService  # noqa: E402
from qa_core.quality.ingestion import build_ingestion_quality_report  # noqa: E402


def _quality_gate_sample() -> dict[str, object]:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        data_dir = root / "hr_data"
        data_dir.mkdir()
        (data_dir / "onboarding.md").write_text("异地入职需要身份证、银行卡、学历证明和离职证明。", encoding="utf-8")
        faq_csv = root / "faq.csv"
        with faq_csv.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["question", "answer", "source"])
            writer.writeheader()
            writer.writerow({"question": "异地入职需要什么材料", "answer": "身份证、银行卡、学历证明和离职证明。", "source": "hr"})
        return build_ingestion_quality_report(data_dir=data_dir, faq_csv=faq_csv, kb_version="kb_demo_v18")


def _quality_gate_passed(report: dict[str, object]) -> bool:
    faq_quality = report.get("faq_quality") or {}
    conflicts = report.get("faq_document_conflicts") or {}
    return (
        int(report.get("failed_files_count") or 0) == 0
        and int(conflicts.get("conflict_count") or 0) == 0
        and int(faq_quality.get("valid_record_count") or 0) > 0
        and not faq_quality.get("duplicate_questions")
        and not faq_quality.get("invalid_sources")
    )


def run_acceptance_smoke() -> dict[str, object]:
    service = QAService()
    follow_up_session = "acceptance-follow-up"
    list(service.stream_query("报销需要保留哪些材料？", "finance", follow_up_session))
    follow_up_debug = service.debug_retrieval("那审批呢", "finance", follow_up_session)
    events = list(service.stream_query("异地入职需要准备哪些材料", "hr", "acceptance-smoke"))
    debug = service.debug_retrieval("报销超过5000需要谁审批", "finance", "acceptance-smoke")
    quality = _quality_gate_sample()
    event_types = [event.get("type") for event in events]
    checks = {
        "stream_has_start": "start" in event_types,
        "stream_has_token": "token" in event_types,
        "stream_has_end": "end" in event_types,
        "debug_has_sources": bool(debug.get("faq_sources") or debug.get("doc_sources")),
        "follow_up_rewritten": follow_up_debug.get("rewritten_query") != "那审批呢",
        "follow_up_mentions_approval": "审批" in str(follow_up_debug.get("rewritten_query") or ""),
        "follow_up_has_query_variants": bool(follow_up_debug.get("retrieval_plan", {}).get("query_variants")),
        "quality_gate_passed": _quality_gate_passed(quality),
    }
    return {
        "report_type": "acceptance_smoke",
        "ok": all(checks.values()),
        "checks": checks,
        "event_types": event_types,
        "debug_source_filter": debug.get("source_filter"),
        "follow_up_intent": follow_up_debug.get("intent", {}).get("intent"),
        "follow_up_query_variants": follow_up_debug.get("retrieval_plan", {}).get("query_variants", []),
        "follow_up_rewritten_query": follow_up_debug.get("rewritten_query"),
        "quality_warnings": quality.get("warnings", []),
    }


def main() -> int:
    report = run_acceptance_smoke()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
