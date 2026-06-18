# -*- coding: utf-8 -*-
"""第 14 章演示：知识库版本的生命周期管理。

本脚本展示 KnowledgeBaseVersionStore 的完整状态机：

  状态流转：
    staged（暂存）──→ active（激活）──→ archived（归档）
                      ↑
                同时只有一个 active 版本
                激活新版本时，前一个 active 自动回退为 staged

  禁止操作：
    - 不能归档当前 active 版本（需先切换到其他版本）

  持久化：
    - 版本数据保存到 MySQL 控制面表
    - active 指针和版本记录由事务保证一致

  本演示创建两个版本，依次激活，最后归档旧版本，
  输出包含 active_version 和完整版本列表的 payload。

使用示例：

    python scripts/demo_kb_versions.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# ── 路径设置 ──
CHAPTER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CHAPTER_DIR))

from qa_core.governance.kb_versions import get_kb_version_store  # noqa: E402


def main() -> None:
    # ── 创建当前场景的 MySQL 版本 store ──
    store = get_kb_version_store("enterprise_knowledge")

    # ── 创建两个版本（初始状态均为 staged） ──
    v1 = store.ensure_version("kb_demo_v1", description="初始演示版本")
    v2 = store.ensure_version("kb_demo_v2", description="新入库版本")

    # ── 依次激活：先激活 v1，再激活 v2（v1 自动回退为 staged） ──
    store.activate_version(v1.kb_version)
    store.activate_version(v2.kb_version)

    # ── 归档旧版本（只有非 active 版本可以归档） ──
    store.archive_version(v1.kb_version)

    # ── 输出当前状态 ──
    print(json.dumps(store.as_payload(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
