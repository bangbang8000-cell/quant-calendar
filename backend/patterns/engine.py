#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""形态计算引擎（v7.40 FR-PS-P01/P05/P06）。

职责：把 OHLCV DataFrame → 稀疏事件列表。只做「算 + 转结构」，不做过滤、不做缓存。
因果性：TA-Lib 的 CDL* 全部是因果实现（t 时刻只用 ≤t 的 bar），本模块不引入任何
forward-looking 操作 —— 这是 Q01 未来函数门禁能被满足的前提。
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

from . import catalog

logger = logging.getLogger(__name__)

_REQUIRED = ("open", "high", "low", "close")


def _talib():
    try:
        import talib  # noqa: PLC0415
        return talib
    except Exception as e:  # pragma: no cover - 依赖缺失时给出可处置错误
        raise RuntimeError("TA-Lib 未安装或加载失败: %s" % e) from e


def compute_arrays(df: pd.DataFrame, pattern_ids: Optional[Sequence[str]] = None) -> Dict[str, np.ndarray]:
    """按形态 id 计算原始 TA-Lib 输出（int32，+100/-100/0）。

    返回 {pattern_id: ndarray}，长度与 df 一致。
    """
    missing = [c for c in _REQUIRED if c not in df.columns]
    if missing:
        raise ValueError("缺少必需列: %s" % ",".join(missing))

    ids = list(pattern_ids) if pattern_ids else catalog.all_ids()
    talib = _talib()
    o = df["open"].to_numpy(dtype=np.float64)
    h = df["high"].to_numpy(dtype=np.float64)
    low = df["low"].to_numpy(dtype=np.float64)
    c = df["close"].to_numpy(dtype=np.float64)

    out: Dict[str, np.ndarray] = {}
    for pid in ids:
        meta = catalog.BY_ID.get(pid)
        if not meta:
            continue
        fn = getattr(talib, meta["fn"], None)
        if fn is None:
            logger.warning("TA-Lib 缺少形态函数 %s（%s）", meta["fn"], pid)
            continue
        out[pid] = fn(o, h, low, c)
    return out


def _date_str(idx) -> str:
    """索引 → YYYYMMDD（与现有 K 线接口一致）。"""
    v = idx
    if hasattr(v, "strftime"):
        return v.strftime("%Y%m%d")
    s = str(v)
    return s.replace("-", "")[:8]


def to_events(
    df: pd.DataFrame,
    arrays: Dict[str, np.ndarray],
    ctx: Optional[Dict[str, dict]] = None,
) -> List[dict]:
    """原始数组 → 稀疏事件列表。

    ctx 可选：{date: {"l1":bool,"l2":bool,"l3":bool,"level":int}}，
    由 context 模块提供；未提供时 level=0（裸形态）。
    """
    if df.empty:
        return []
    dates = [str(x) for x in df.index]
    events: List[dict] = []
    for pid, arr in arrays.items():
        meta = catalog.BY_ID.get(pid)
        if not meta:
            continue
        nz = np.flatnonzero(arr)
        for i in nz:
            raw = int(arr[i])
            direction = meta["direction"] if meta["direction"] != 0 else (1 if raw > 0 else -1)
            d = _date_str(dates[i])
            row = {
                "date": d,
                "pattern_id": pid,
                "name": meta["cn"],
                "abbr": meta["abbr"],
                "direction": direction,
                "raw": raw,
            }
            c = (ctx or {}).get(d)
            if c:
                row["ctx"] = {"L1": bool(c["l1"]), "L2": bool(c["l2"]), "L3": bool(c["l3"])}
                row["ctx_level"] = int(c["level"])
            else:
                row["ctx_level"] = 0
            events.append(row)
    events.sort(key=lambda e: (e["date"], e["pattern_id"]))
    return events


def compute_events(df: pd.DataFrame, pattern_ids: Optional[Sequence[str]] = None) -> List[dict]:
    """一步到位：DataFrame → 稀疏事件（不含上下文过滤）。"""
    return to_events(df, compute_arrays(df, pattern_ids))
