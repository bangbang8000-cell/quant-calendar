#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""信号框架接口（v7.41 FR-PS-F01~F08）。

GET /api/market/frames/{ts_code}?period=&frameworks=dow,atr,td,ichimoku,gap
     ，也支持 adx/keltner/donchian。
GET /api/market/frames/{ts_code}/gaps/stats  → 缺口统计（回补概率/天数/未回补）
GET /api/market/resonance/{ts_code}          → 多周期共振（形态）
"""

from __future__ import annotations

import logging
from typing import Dict, List

from fastapi import APIRouter, Depends

from auth import get_current_active_user
from frames import mtf
from frames import service as frames_service
from patterns import service as pattern_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/market", tags=["信号框架"])

_ALLOWED = {"dow", "atr", "keltner", "donchian", "adx", "td", "ichimoku", "gap"}


@router.get("/frames/{ts_code}")
async def get_frames(
    ts_code: str,
    period: str = "daily",
    frameworks: str = "dow,atr,td,ichimoku,gap",
    limit: int = 250,
    _: Dict = Depends(get_current_active_user),
) -> Dict:
    """多框架结构数据（面级标识：色带/云图/通道/数字）。"""
    wanted: List[str] = [f.strip() for f in str(frameworks).split(",") if f.strip() in _ALLOWED]
    result = frames_service.build(ts_code, period=period, frameworks=wanted, limit=limit)
    return {"success": True, **result}


@router.get("/resonance/{ts_code}")
async def get_resonance(
    ts_code: str,
    set: str = "core",
    limit: int = 250,
    _: Dict = Depends(get_current_active_user),
) -> Dict:
    """多周期共振：日线事件 × 周/月同向 → resonance=2/3。"""
    daily = pattern_service.get_events(ts_code, "daily", set, limit)
    weekly = pattern_service.get_events(ts_code, "weekly", set, max(limit // 5, 60))
    monthly = pattern_service.get_events(ts_code, "monthly", set, max(limit // 20, 40))
    events = mtf.resonance_for(daily["events"], weekly["events"], monthly["events"])
    return {
        "success": True,
        "events": events,
        "summary": mtf.summary(events),
        "meta": {
            "degraded": any(m["meta"].get("degraded") for m in (daily, weekly, monthly)),
            "data_version": daily["meta"].get("data_version"),
        },
    }
