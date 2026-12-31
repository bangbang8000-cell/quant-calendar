#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
仪表盘 API 路由
"""
from fastapi import APIRouter, HTTPException
from .threading_bridge import run_in_thread

from dashboard_api import analyzer
from data_parser import parser

router = APIRouter(tags=["仪表盘"])


@router.get("/dates")
async def get_available_dates():
    """获取所有可用的交易日列表"""
    try:
        dates = parser.get_available_dates()
        return {
            "success": True,
            "data": {
                "dates": dates,
                "total": len(dates),
                "latest": dates[-1] if dates else None
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard")
@run_in_thread
def get_dashboard_overview():
    """获取仪表盘总览数据（FR-759-D02: 复用 analyzer 60s TTL，补同 key 单飞）"""
    import ttl_cache
    try:
        data = ttl_cache.cached(
            ('dashboard-overview',), analyzer._cache_ttl, analyzer.get_overview)
        return {
            "success": True,
            "data": data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
