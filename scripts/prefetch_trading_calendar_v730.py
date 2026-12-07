#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.30 FR-9: 预取交易日历缓存 data/trading_calendar/{YYYY}.json。

用法: python scripts/prefetch_trading_calendar_v730.py 2024 2025 2026
数据源不可达时显式降级（不落盘 weekday 伪日历），健康页显示"日历降级"。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))

import trading_calendar as tc  # noqa: E402


def main():
    years = [int(a) for a in sys.argv[1:] if a.isdigit()] or \
        [2024, 2025, 2026]
    print("预取交易日历: %s" % ",".join(str(y) for y in years))
    for y in years:
        p = tc.ensure_year(y, force=True)
        print("  %d: source=%s degraded=%s days=%d" % (
            y, p.get("source"), p.get("degraded"), len(p.get("days") or [])))
    print("缓存目录: %s" % tc.status().get("cache_dir"))


if __name__ == "__main__":
    main()
