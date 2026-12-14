#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""研究模式接口（v7.44）。

独立入口、默认关闭、不进选股与回测（PRD §8）。
所有响应带 research_only=true，前端据此渲染「研究」页签并显示口径提示。
"""

from __future__ import annotations

import logging
from typing import Dict, List

from fastapi import APIRouter, Depends

from auth import get_current_active_user
from frames import service as frames_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/market/research", tags=["研究模式"])

RESEARCH_FRAMEWORKS = ("elliott", "wyckoff", "cyq", "vsa")


@router.get("/{ts_code}")
async def get_research(
    ts_code: str,
    period: str = "daily",
    frameworks: str = "elliott,wyckoff,cyq,vsa",
    limit: int = 250,
    _: Dict = Depends(get_current_active_user),
) -> Dict:
    """研究模式结构（波浪候选 / 威科夫阶段 / 筹码分布 / VSA 观察点）。"""
    wanted: List[str] = [f.strip() for f in str(frameworks).split(",") if f.strip() in RESEARCH_FRAMEWORKS]
    result = frames_service.build(ts_code, period=period, frameworks=wanted or list(RESEARCH_FRAMEWORKS),
                                  limit=limit)
    return {
        "success": True,
        "research_only": True,
        "disclaimer": "研究模式：结果仅供结构研究，不构成投资建议，不参与选股与回测",
        **result,
    }
