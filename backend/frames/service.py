#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""信号框架服务层（v7.41）。

一次取数 → 多框架计算 → 统一缓存。降级语义与形态服务一致：
失败必须 degraded=true + reason，不得静默返回空。
"""

from __future__ import annotations

import hashlib
import logging
from typing import Dict, List, Optional

import pandas as pd

import cache as cache_mod

from . import chan, cyq, dow, elliott, gap, harmonic, ichimoku, smc, td, volatility, vsa, wyckoff

logger = logging.getLogger(__name__)

NS = "frames"
TTL = 24 * 3600
SUPPORTED = (
    "dow", "atr", "keltner", "donchian", "adx", "td", "ichimoku", "gap",
    "chan", "harmonic", "smc",                      # v7.43
    "elliott", "wyckoff", "cyq", "vsa",             # v7.44（研究模式）
)


def data_version() -> str:
    try:
        return str(cache_mod._latest_batch_id("kline_daily") or "na")  # noqa: SLF001
    except Exception:
        return "na"


def _key(ts_code: str, period: str, frameworks: List[str], version: str) -> str:
    return "%s:%s:%s:%s:%s" % (NS, ts_code, period, ",".join(frameworks), version)


def _load(ts_code: str, period: str, limit: int):
    from data_sources import data_source_manager as dsm  # noqa: PLC0415

    from ..periods import resample, to_daily_format

    mult = {"daily": 1, "weekly": 7, "monthly": 31, "quarterly": 95, "yearly": 380}
    daily_limit = max(limit * mult.get(period, 1), 300)
    res = dsm.get_kline_data(ts_code, "daily", daily_limit)
    rows = (res.get("data") if isinstance(res, dict) else res) or []
    if not rows:
        raise LookupError("取不到行情数据: %s" % ts_code)
    df = pd.DataFrame([{"date": r[0], "open": r[1], "close": r[2], "low": r[3], "high": r[4],
                        "volume": r[5] if len(r) > 5 else 0} for r in rows])
    df = to_daily_format(df.set_index("date"))
    if period != "daily":
        df = resample(df, period)
    return df.tail(limit)


def build(ts_code: str, period: str = "daily", frameworks: Optional[List[str]] = None,
          limit: int = 250) -> Dict:
    wanted = [f for f in (frameworks or ["dow", "atr", "td", "ichimoku", "gap"]) if f in SUPPORTED]
    version = data_version()
    key = _key(ts_code, period, wanted, version)

    cached = cache_mod.get(key)
    if cached is not None:
        cached = dict(cached)
        cached["meta"] = dict(cached.get("meta") or {})
        cached["meta"]["cached"] = True
        return cached

    meta = {
        "data_version": version,
        "params_hash": hashlib.sha256("|".join(wanted).encode()).hexdigest()[:12],  # 非安全用途
        "cached": False,
        "degraded": False,
        "reason": None,
        "bars": 0,
        "computed_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    frames: Dict = {}
    try:
        df = _load(ts_code, period, limit)
        meta["bars"] = int(len(df))
        if len(df) < 40:
            raise ValueError("样本不足: %d 根" % len(df))

        if "dow" in wanted:
            frames["dow"] = dow.build(df)
        vol_want = [f for f in ("atr", "keltner", "donchian", "adx") if f in wanted]
        if vol_want:
            frames["volatility"] = volatility.build(df, want=tuple(vol_want))
        if "td" in wanted:
            frames["td"] = td.build(df)
        if "ichimoku" in wanted:
            frames["ichimoku"] = ichimoku.build(df)
        if "gap" in wanted:
            frames["gap"] = gap.build(df)
        # v7.43 结构进阶
        if "chan" in wanted:
            frames["chan"] = chan.build(df)
        if "harmonic" in wanted:
            frames["harmonic"] = harmonic.build(df)
        if "smc" in wanted:
            frames["smc"] = smc.build(df)
        # v7.44 研究模式
        if "elliott" in wanted:
            frames["elliott"] = elliott.build(df)
        if "wyckoff" in wanted:
            frames["wyckoff"] = wyckoff.build(df)
        if "cyq" in wanted:
            frames["cyq"] = cyq.build(df)
        if "vsa" in wanted:
            frames["vsa"] = vsa.build(df)
    except Exception as e:
        logger.warning("框架计算降级 %s %s: %s", ts_code, period, e)
        meta["degraded"] = True
        meta["reason"] = "%s: %s" % (type(e).__name__, e)
        return {"frames": {}, "meta": meta}

    payload = {"frames": frames, "meta": meta, "frameworks": wanted, "ts_code": ts_code, "period": period}
    cache_mod.set(key, payload, ttl=TTL)
    return payload


def invalidate(ts_code: Optional[str] = None) -> int:
    if ts_code:
        cache_mod.invalidate_by_namespace(NS)
        return -1
    cache_mod.invalidate_by_namespace(NS)
    return -1
