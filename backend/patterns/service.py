#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""形态服务层（v7.40 FR-PS-X03/X04、FR-PS-D03）。

职责：取数 → 引擎 → 上下文 → 缓存 → 返回。缓存复用 backend/cache.py
（namespace=pattern，TTL 24h，数据版本变更后失效）。

降级约定（FR-PS-X04）：任何一步失败都不得静默返回空数组，必须带 degraded + reason。
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

import pandas as pd

import cache as cache_mod
from periods import resample, to_daily_format

from . import catalog, context, engine

logger = logging.getLogger(__name__)

NS = "pattern"
TTL = 24 * 3600
MIN_BARS = 30  # 形态最少需要的 bar 数（多根形态 lookback 约 20）


def data_version() -> str:
    """当前行情数据版本（lineage 最新批次 id）；取不到时返回 'na'。"""
    try:
        v = cache_mod._latest_batch_id("kline_daily")  # noqa: SLF001 - 复用单一来源
        return str(v or "na")
    except Exception:
        return "na"


def _cache_key(ts_code: str, period: str, set_name: str, version: str) -> str:
    return "%s:%s:%s:%s:%s" % (NS, ts_code, period, set_name, version)


def _load_frame(ts_code: str, period: str, limit: int) -> tuple:
    """取日线并聚合到目标周期；返回 (DataFrame, source)。"""
    from data_sources import data_source_manager as dsm  # noqa: PLC0415 - 延迟导入避免循环

    # 多周期都由日线聚合，故按目标周期所需 bar 数放大日线请求量
    mult = {"daily": 1, "weekly": 7, "monthly": 31, "quarterly": 95, "yearly": 380}
    daily_limit = max(limit * mult.get(period, 1), 250)

    res = dsm.get_kline_data(ts_code, "daily", daily_limit)
    if isinstance(res, dict):
        rows = res.get("data") or []
        source = res.get("data_source") or "unknown"
    else:
        rows = res or []
        source = "legacy"
    if not rows:
        raise LookupError("取不到行情数据: %s" % ts_code)

    # 行格式：[date, open, close, low, high, vol]
    df = pd.DataFrame(
        [{"date": r[0], "open": r[1], "close": r[2], "low": r[3], "high": r[4],
          "volume": r[5] if len(r) > 5 else 0} for r in rows]
    )
    df = to_daily_format(df.set_index("date"))
    if period != "daily":
        df = resample(df, period)
    return df.tail(limit), source


def get_events(
    ts_code: str,
    period: str = "daily",
    set_name: str = "core",
    limit: int = 250,
    with_context: bool = True,
    use_adx_gate: bool = False,
) -> Dict:
    """返回 {'events': [...], 'meta': {...}}；异常时 meta.degraded=True。"""
    version = data_version()
    ids = catalog.resolve_set(set_name)
    key = _cache_key(ts_code, period, ",".join(ids), version)

    cached = cache_mod.get(key)
    if cached is not None:
        cached = dict(cached)
        cached["meta"] = dict(cached.get("meta") or {})
        cached["meta"]["cached"] = True
        return cached

    meta = {
        "data_version": version,
        "computed_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
        "params_hash": _params_hash(ids, use_adx_gate),
        "cached": False,
        "degraded": False,
        "reason": None,
        "source": None,
        "bars": 0,
    }
    try:
        df, source = _load_frame(ts_code, period, limit)
        meta["source"] = source
        meta["bars"] = int(len(df))
        if len(df) < MIN_BARS:
            raise ValueError("样本不足: %d 根 < %d" % (len(df), MIN_BARS))
        arrays = engine.compute_arrays(df, ids)
        ctx = context.build_context(df, use_adx_gate=use_adx_gate) if with_context else None
        events = engine.to_events(df, arrays, ctx)
    except Exception as e:
        logger.warning("形态计算降级 %s %s: %s", ts_code, period, e)
        meta["degraded"] = True
        meta["reason"] = "%s: %s" % (type(e).__name__, e)
        return {"events": [], "meta": meta}

    payload = {"events": events, "meta": meta, "set": ids}
    if not meta["degraded"]:
        cache_mod.set(key, payload, ttl=TTL)
    return payload


def _params_hash(ids: List[str], use_adx_gate: bool) -> str:
    import hashlib

    raw = "|".join(ids) + ("|adx" if use_adx_gate else "|ma")
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]  # 非安全用途，仅作参数指纹


def invalidate(ts_code: Optional[str] = None) -> int:
    """失效缓存；ts_code 为空则整命名空间失效。"""
    if ts_code:
        n = 0
        for period in ("daily", "weekly", "monthly", "quarterly", "yearly"):
            for set_name in ("core", "all"):
                k = _cache_key(ts_code, period, set_name, data_version())
                if cache_mod.get(k) is not None:
                    cache_mod.delete(k)
                    n += 1
        return n
    cache_mod.invalidate_by_namespace(NS)
    return -1
