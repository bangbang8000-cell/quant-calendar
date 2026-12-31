#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""强度与拐点接口（v7.42 FR-PS-S01~S04）。

GET /api/market/strength/rs/{ts_code}?benchmark=000300.SH&window=20
GET /api/market/strength/rank?codes=...&window=250&target=...   横截面百分位
GET /api/market/strength/turn/{ts_code}?n=18&m=55&q=3            自研趋势拐点
GET /api/market/strength/turn/{ts_code}/sensitivity               参数敏感性
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from .threading_bridge import run_in_thread

from auth import get_current_active_user
from strength import rs as rs_mod
from strength import turn as turn_mod

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/market/strength", tags=["强度与拐点"])

DEFAULT_BENCH = "000300.SH"
_MAX_CODES = 80


def _load_close(ts_code: str, limit: int) -> pd.Series:
    from data_sources import data_source_manager as dsm  # noqa: PLC0415

    res = dsm.get_kline_data(ts_code, "daily", limit)
    rows = (res.get("data") if isinstance(res, dict) else res) or []
    if not rows:
        raise LookupError("取不到行情数据: %s" % ts_code)
    idx = pd.to_datetime([str(r[0]).replace("-", "")[:8] for r in rows], format="%Y%m%d", errors="coerce")
    s = pd.Series([float(r[2]) for r in rows], index=idx, name=ts_code)
    return s[~s.index.isna()].sort_index()


def _load_frame(ts_code: str, limit: int) -> pd.DataFrame:
    from data_sources import data_source_manager as dsm  # noqa: PLC0415

    res = dsm.get_kline_data(ts_code, "daily", limit)
    rows = (res.get("data") if isinstance(res, dict) else res) or []
    if not rows:
        raise LookupError("取不到行情数据: %s" % ts_code)
    idx = pd.to_datetime([str(r[0]).replace("-", "")[:8] for r in rows], format="%Y%m%d", errors="coerce")
    df = pd.DataFrame(
        {"open": [r[1] for r in rows], "close": [r[2] for r in rows],
         "low": [r[3] for r in rows], "high": [r[4] for r in rows],
         "volume": [r[5] if len(r) > 5 else 0 for r in rows]},
        index=idx,
    )
    return df[~df.index.isna()].sort_index()


@router.get("/rs/{ts_code}")
@run_in_thread
def get_rs(
    ts_code: str,
    benchmark: str = DEFAULT_BENCH,
    window: int = 20,
    limit: int = 250,
    _: Dict = Depends(get_current_active_user),
) -> Dict:
    """RS 价格比：个股/基准，含 20 日新高新低标记。"""
    try:
        stock = _load_close(ts_code, limit)
        bench = _load_close(benchmark, limit)
    except Exception as e:
        return {"success": False, "message": str(e), "degraded": True}
    data = rs_mod.price_ratio(stock, bench, window=window)
    return {
        "success": True,
        "ts_code": ts_code,
        "benchmark": benchmark,
        "mode": "ratio",
        "data": data,
        "latest": (data["series"][-1] if data["series"] else None),
    }


@router.get("/rank")
@run_in_thread
def get_rank(
    codes: str = Query(..., description="逗号分隔，最多 80 只"),
    window: int = 250,
    target: Optional[str] = None,
    _: Dict = Depends(get_current_active_user),
) -> Dict:
    """横截面百分位（RS Rating 口径）：给定票池，算 N 日涨幅排名 0–100。"""
    code_list: List[str] = [c.strip() for c in str(codes).split(",") if c.strip()]
    if len(code_list) > _MAX_CODES:
        raise HTTPException(status_code=400, detail="单次最多 %d 只" % _MAX_CODES)

    returns: Dict[str, float] = {}
    errors: List[str] = []
    for code in code_list:
        try:
            s = _load_close(code, window + 30)
            r = rs_mod.return_over(s, window)
            if r is not None:
                returns[code] = r
        except Exception as e:  # pragma: no cover - 单只失败不阻塞整批
            errors.append("%s: %s" % (code, e))

    items = []
    for code, r in returns.items():
        pr = rs_mod.pct_rank(returns, r)
        items.append({"ts_code": code, "return_pct": round(r, 2), "rank": pr["rank"]})
    items.sort(key=lambda x: -(x["rank"] or 0))

    resp = {"success": True, "window": window, "universe": len(returns), "items": items, "errors": errors}
    if target:
        resp["target"] = rs_mod.pct_rank(returns, returns.get(target))
    return resp


@router.get("/turn/{ts_code}")
@run_in_thread
def get_turn(
    ts_code: str,
    n: int = 18,
    m: int = 55,
    q: int = 3,
    limit: int = 250,
    _: Dict = Depends(get_current_active_user),
) -> Dict:
    """自研趋势拐点信号（G/S）。**口径为自研，非同花顺官方 GS**。"""
    try:
        df = _load_frame(ts_code, limit)
    except Exception as e:
        return {"success": False, "message": str(e), "degraded": True}
    data = turn_mod.compute(df, n=n, m=m, q=q)
    return {
        "success": True,
        "ts_code": ts_code,
        "disclaimer": "自研口径，非同花顺 GS，不保证与任何第三方软件一致",
        "data": data,
        "latest": (data["signals"][-1] if data["signals"] else None),
    }


@router.get("/turn/{ts_code}/sensitivity")
@run_in_thread
def get_turn_sensitivity(
    ts_code: str,
    limit: int = 400,
    _: Dict = Depends(get_current_active_user),
) -> Dict:
    """参数敏感性：九组 N×M 的信号频次离散度（>50% 判不可用）。"""
    try:
        df = _load_frame(ts_code, limit)
    except Exception as e:
        return {"success": False, "message": str(e), "degraded": True}
    return {"success": True, "ts_code": ts_code, "data": turn_mod.sensitivity(df)}
