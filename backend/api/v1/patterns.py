#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""K 线形态识别（v7.40 FR-PS-*）。

与既有 `/api/pattern/*`（v7.6 形态匹配实验室：用户案例 → 四维相似度）不同：
本模块做的是「经典形态识别 + 上下文过滤」，接口前缀 `/api/market/patterns`，
不修改原 K 线接口返回结构（FR-PS-U01）。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query

from auth import get_current_active_user

from patterns import catalog, service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/market", tags=["K线形态"])

_MAX_BATCH = 50


@router.get("/patterns/catalog")
async def get_pattern_catalog(_: Dict = Depends(get_current_active_user)) -> Dict[str, Any]:
    """形态目录：61 项，含中文名/方向/是否默认/图上缩写。"""
    return {"success": True, "data": {"items": catalog.public_catalog(), "default_set": catalog.DEFAULT_SET}}


@router.get("/patterns/batch")
async def get_patterns_batch(
    codes: str = Query(..., description="逗号分隔的代码，最多 50 只"),
    period: str = "daily",
    set: str = "core",
    limit: int = 250,
    _: Dict = Depends(get_current_active_user),
) -> Dict[str, Any]:
    """批量形态查询（列表页/选股预加载用）。"""
    items: List[Dict[str, Any]] = []
    warns: List[str] = []
    code_list = [c.strip() for c in str(codes).split(",") if c.strip()]
    if len(code_list) > _MAX_BATCH:
        raise HTTPException(status_code=400, detail="单次最多 %d 只" % _MAX_BATCH)
    for code in code_list:
        try:
            r = service.get_events(code, period=period, set_name=set, limit=limit)
            items.append({"ts_code": code, "events": r["events"], "meta": r["meta"]})
        except Exception as e:  # pragma: no cover - 单只失败不影响整批
            warns.append("%s: %s" % (code, e))
            items.append({"ts_code": code, "events": [], "meta": {"degraded": True, "reason": str(e)}})
    return {"success": True, "data": {"items": items, "warnings": warns}}


@router.get("/patterns/{ts_code}")
async def get_patterns(
    ts_code: str,
    period: str = "daily",
    set: str = "core",
    limit: int = 250,
    ctx: bool = True,
    adx: bool = False,
    _: Dict = Depends(get_current_active_user),
) -> Dict[str, Any]:
    """单只形态事件（稀疏）。

    - period: daily/weekly/monthly/quarterly/yearly
    - set: core（默认 8 种）| all（61 种）| 逗号分隔 id
    - ctx: 是否带三级上下文过滤（默认 true）
    - adx: L2 是否叠加 ADX≥25 门限（默认 false，FR-PS-F03）
    """
    if period not in ("daily", "weekly", "monthly", "quarterly", "yearly"):
        raise HTTPException(status_code=400, detail="不支持的周期: %s" % period)
    result = service.get_events(
        ts_code, period=period, set_name=set, limit=limit, with_context=ctx, use_adx_gate=adx
    )
    return {"success": True, **result}
