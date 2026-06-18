# -*- coding: utf-8 -*-
"""第 18 章：跟敲项目结构守护检查。

课程版 guardrail 只检查 codealong 项目最关键的约束：
qa_core/scripts/tests 必须存在、旧 src 不得回归、每章要求的模块必须在位。
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


CHAPTER_DIR = Path(__file__).resolve().parents[1]
REQUIRED_MODULES = (
    "qa_core/intent/classifier.py",
    "qa_core/retrieval/strategy.py",
    "qa_core/pipeline/query_variants.py",
    "qa_core/retrieval/store.py",
    "qa_core/application/service.py",
    "qa_core/pipeline/rag.py",
    "qa_core/prompts/profiles.py",
    "qa_core/api/chat.py",
    "qa_core/config/preflight.py",
    "qa_core/governance/kb_versions.py",
    "qa_core/governance/data_scope.py",
    "qa_core/indexing/service.py",
    "qa_core/quality/ingestion.py",
)


@dataclass(frozen=True)
class GuardrailIssue:
    path: str
    message: str


def run_guardrails(chapter_dir: Path = CHAPTER_DIR) -> dict[str, object]:
    issues: list[GuardrailIssue] = []
    if (chapter_dir / "src").exists():
        issues.append(GuardrailIssue("src", "最终跟敲项目不应回退到孤立 src 小样例。"))
    for required_dir in ("qa_core", "scripts", "tests"):
        if not (chapter_dir / required_dir).exists():
            issues.append(GuardrailIssue(required_dir, f"缺少 {required_dir} 目录。"))
    for relative in REQUIRED_MODULES:
        if not (chapter_dir / relative).exists():
            issues.append(GuardrailIssue(relative, "缺少主项目同向模块。"))
    if not list((chapter_dir / "tests").glob("test_*.py")):
        issues.append(GuardrailIssue("tests", "缺少 test_*.py 单元测试。"))
    if not list((chapter_dir / "scripts").glob("*.py")):
        issues.append(GuardrailIssue("scripts", "缺少课堂运行脚本。"))
    return {
        "report_type": "codealong_project_guardrails",
        "ok": not issues,
        "checked_root": str(chapter_dir),
        "issue_count": len(issues),
        "issues": [asdict(issue) for issue in issues],
    }


def main() -> int:
    report = run_guardrails()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
