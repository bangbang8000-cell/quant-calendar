#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""多周期共振 MTF（v7.41 FR-PS-F08）。

判据：同一形态在 2 个及以上周期同向 → resonance=n（0/2/3）。
周期对齐方式：以日线事件日期为锚，在其对应的周/月周期窗口内查找同 id 同向事件。
"""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List

_LOOKBACK_DAYS = {"weekly": 7, "monthly": 31, "quarterly": 95, "yearly": 380}


def _parse(d: str) -> datetime:
    return datetime.strptime(str(d).replace("-", "")[:8], "%Y%m%d")


def resonance_for(
    daily_events: List[Dict],
    weekly_events: List[Dict],
    monthly_events: List[Dict],
) -> List[Dict]:
    """给每个日线事件算共振强度（同 id + 同方向）。"""
    out: List[Dict] = []
    for e in daily_events:
        try:
            anchor = _parse(e["date"])
        except Exception:
            continue
        n = 1
        for events, period in ((weekly_events, "weekly"), (monthly_events, "monthly")):
            days = _LOOKBACK_DAYS[period]
            if any(
                x["pattern_id"] == e["pattern_id"]
                and int(x["direction"]) == int(e["direction"])
                and abs((_parse(x["date"]) - anchor).days) <= days
                for x in events
            ):
                n += 1
        item = dict(e)
        item["resonance"] = n if n >= 2 else 0
        out.append(item)
    return out


def summary(events: List[Dict]) -> Dict:
    """共振分布，供选股/列表排序用。"""
    buckets: Dict[str, int] = {"0": 0, "2": 0, "3": 0}
    for e in events:
        buckets[str(e.get("resonance", 0))] = buckets.get(str(e.get("resonance", 0)), 0) + 1
    return buckets
