#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""周期聚合（v7.40 FR-PS-D02）。

日线 → 周/月/季/年。口径单点：open=首根、close=末根、high=max、low=min、volume=sum，
日期取该周期最后一个交易日（与主流软件一致）。季/年线不另取数据源，避免双源口径分裂。
"""

from __future__ import annotations

import pandas as pd

PERIODS = ("daily", "weekly", "monthly", "quarterly", "yearly")


def _ensure_datetime(df: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(df.index, pd.DatetimeIndex):
        idx = pd.to_datetime([str(x).replace("-", "")[:8] for x in df.index], format="%Y%m%d", errors="coerce")
        df = df.copy()
        df.index = idx
    return df[~df.index.isna()]


def resample(df: pd.DataFrame, period: str) -> pd.DataFrame:
    """把日线重采样到目标周期。daily 原样返回。"""
    period = (period or "daily").lower()
    if period not in PERIODS:
        raise ValueError("不支持的周期: %s" % period)
    if period == "daily":
        return df

    d = _ensure_datetime(df)
    if d.empty:
        return d

    rule = {
        "daily": None,
        "weekly": "W-FRI",
        "monthly": "ME",
        "quarterly": "QE",
        "yearly": "YE",
    }[period]

    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    if "volume" in d.columns:
        agg["volume"] = "sum"
    if "turnover" in d.columns:
        agg["turnover"] = "sum"

    out = d.resample(rule).agg(agg).dropna(subset=["open", "close"])
    # 日期用该周期最后一个交易日，而不是 resample 的周期末（避免出现非交易日）
    last_dates = d.index.to_series().resample(rule).last()
    mapped = last_dates.reindex(out.index)
    keep = mapped.notna()
    out = out[keep.values]
    out.index = pd.DatetimeIndex(mapped[keep].values)
    out.index.name = "date"
    return out


def to_daily_format(df: pd.DataFrame) -> pd.DataFrame:
    """规范列名与索引（服务层与引擎统一消费）。"""
    d = df.copy()
    d.columns = [str(c).lower() for c in d.columns]
    for col in ("open", "high", "low", "close", "volume"):
        if col in d.columns:
            d[col] = pd.to_numeric(d[col], errors="coerce")
    d = d.dropna(subset=["open", "high", "low", "close"])
    return _ensure_datetime(d).sort_index()
