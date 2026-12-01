#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.28 迁移脚本 (PRD §6.1, 开发计划 T7-1): 治理状态口径纠正。

动作(幂等):
  1. multi_factor.universe: default → all (注册表声明该策略为全市场);
  2. 写入/更新 _meta.schema_version = 7.28;
  3. 备份原文件为 strategy_governance.json.bak-7.28。

用法:
  python scripts/migrate_7_28_governance.py [--data-dir DIR] [--dry-run]
"""
import argparse
import json
import os
import shutil
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))

SCHEMA_VERSION = "7.28"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "data"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    path = os.path.join(args.data_dir, "strategy_governance.json")
    if not os.path.isfile(path):
        print(f"未找到 {path}, 无需迁移")
        return 0

    with open(path, "r", encoding="utf-8") as f:
        state = json.load(f) or {}

    changed = []
    # 以注册表为准: pool.universe == all 的策略纠正 default 脏值
    try:
        import calendar_registry as calreg
        for sid, item in ((i["id"], i) for i in calreg.load_registry()):
            if (item.get("pool") or {}).get("universe") != "all":
                continue
            entry = state.get(sid)
            if isinstance(entry, dict) and entry.get("universe") == "default":
                entry["universe"] = "all"
                changed.append(f"{sid}.universe: default → all")
    except Exception as e:
        print(f"⚠ 注册表不可用, 跳过策略维度纠正: {e}")

    meta = state.get("_meta")
    if not isinstance(meta, dict) or meta.get("schema_version") != SCHEMA_VERSION:
        state["_meta"] = {"schema_version": SCHEMA_VERSION}
        changed.append(f"_meta.schema_version → {SCHEMA_VERSION}")

    if not changed:
        print("✓ 已是 7.28 口径, 无需变更")
        return 0

    for c in changed:
        print("  •", c)
    if args.dry_run:
        print("(dry-run, 未写入)")
        return 0

    bak = path + ".bak-" + datetime.now().strftime("%Y%m%d%H%M%S")
    shutil.copy2(path, bak)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
    print(f"✓ 已迁移, 备份: {bak}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
