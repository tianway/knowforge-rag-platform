# -*- coding: utf-8 -*-
"""第 13 章演示：启动前置校验。

本脚本展示 FastAPI 应用启动前的配置完整性检查流程。

  run_preflight() 检查项（各返回 CheckResult）：
    - scenario_config_dir  —— 场景配置目录是否存在
    - llm_api_key          —— API Key 是否为占位值
    - rules_config         —— 规则配置文件是否可读
    - scenario 目录扫描     —— 是否能加载到至少一个场景

  validate_runtime_environment() 在所有检查通过后，
  返回一个摘要字典（含 scenario_id 等），否则抛出 RuntimeError。

  输出格式：
    {
        "ready": true/false,
        "checks": [{"name": "llm_api_key", "ok": true, "message": "..."}, ...],
        "summary": {"scenario_id": "enterprise_knowledge", ...}
    }

使用示例：

    # 默认配置校验
    python scripts/demo_preflight.py

    # 设置 API Key 为占位值查看失败输出
    # （需要修改 Settings 或环境变量）
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

# ── 路径设置 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.config.preflight import run_preflight, validate_runtime_environment  # noqa: E402


def main() -> None:
    # ── 执行前置校验 ──
    results = run_preflight()

    # ── 构造输出 ──
    payload = {
        "ready": all(result.ok for result in results),
        "checks": [asdict(result) for result in results],
    }

    # ── 只有全部通过才执行环境校验 ──
    if payload["ready"]:
        payload["summary"] = validate_runtime_environment()

    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
