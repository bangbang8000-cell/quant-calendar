#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.28 (开发计划 T0-1 / PRD FR-7.28-C7): 保存指定版本的最后一份策略池快照。

用法:
  python scripts/snapshot_holdings.py --version 7.27-final
  python scripts/snapshot_holdings.py --version 7.27-final --dry-run

来源: data/holdings/{YYYY-MM-DD}/*.csv
目标: data/snapshots/{version}/{YYYY-MM-DD}/*.csv

快照仅供"口径变更前后对照"查询 (/api/calendar/{date}/snapshot?version=...),
不参与当日共识计算, 也不会被前向填充。
"""
import argparse
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="7.27-final")
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "data"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    src_root = os.path.join(args.data_dir, "holdings")
    if not os.path.isdir(src_root):
        print(f"未找到 {src_root}, 无可快照数据")
        return 1
    dst_root = os.path.join(args.data_dir, "snapshots", args.version)

    copied_dates = 0
    copied_files = 0
    for name in sorted(os.listdir(src_root)):
        src = os.path.join(src_root, name)
        if not os.path.isdir(src):
            continue
        csvs = [f for f in os.listdir(src) if f.endswith(".csv")]
        if not csvs:
            continue
        print(f"  • {name}: {len(csvs)} 个文件")
        copied_dates += 1
        copied_files += len(csvs)
        if args.dry_run:
            continue
        dst = os.path.join(dst_root, name)
        os.makedirs(dst, exist_ok=True)
        for fn in csvs:
            shutil.copy2(os.path.join(src, fn), os.path.join(dst, fn))

    if not copied_dates:
        print("没有可复制的持仓日期")
        return 1
    if args.dry_run:
        print(f"(dry-run) 将复制 {copied_dates} 个日期 / {copied_files} 个文件 → {dst_root}")
    else:
        print(f"✓ 快照完成: {copied_dates} 个日期 / {copied_files} 个文件 → {dst_root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
