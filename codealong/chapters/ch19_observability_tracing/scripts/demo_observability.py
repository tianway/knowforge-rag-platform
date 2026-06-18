# -*- coding: utf-8 -*-
"""第 19 章演示：运行一次问答并查看 LangSmith 适配器状态。"""

from __future__ import annotations

import json
import sys
from pathlib import Path


CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.application.service import QAService  # noqa: E402
from qa_core.observability.langsmith_adapter import langsmith_status  # noqa: E402


def main() -> None:
    events = list(QAService().stream_query("异地入职需要准备哪些材料", "hr", "observability-demo"))
    payload = {
        "event_types": [event.get("type") for event in events],
        "trace_id": events[0].get("trace_id") if events else None,
        "langsmith_status": langsmith_status(),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
