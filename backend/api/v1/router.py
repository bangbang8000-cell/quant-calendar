#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API v1 路由汇总
"""
from fastapi import APIRouter

from .market import router as market_router
from .market_ws import router as market_ws_router
# 6.6: 行情扩展（美林订正 + 行情摘要）从 market.py 拆出, 保持单文件 ≤700 行
from .market_extras import router as market_extras_router
# 6.7: Fuyao 状态/影子对拍从 market.py 拆出, 保持单文件 ≤700 行
from .market_fuyao import router as market_fuyao_router
# 6.9: 盘中情绪与事件流接口从 shortterm.py 拆出
from .shortterm_extras import router as shortterm_extras_router
# 7.0: DWH 状态与刷新
from .dwh import router as dwh_router
# 7.1: 研究看板（行业强度/导出）
from .research import router as research_router
from .auth import router as auth_router
from .calendar import router as calendar_router
from .views import router as views_router
from .feishu import router as feishu_router
from .ai import router as ai_router
from .backtest import router as backtest_router
from .dashboard import router as dashboard_router
from .user_config import router as user_config_router
from .data_refresh import router as data_refresh_router
from .watchlist import router as watchlist_router
from .groups import router as groups_router
from .search import router as search_router
from .setup_wizard import router as setup_router
from .chat import router as chat_router
from .feedback import router as feedback_router
from .backup import router as backup_router
from .export import router as export_router
from .audit import router as audit_router
from .system import router as system_router
from .analytics import router as analytics_router
from .portfolio import router as portfolio_router
from .openapi import router as openapi_router
from .alerts import router as alerts_router
from .reports import router as reports_router
from .stock_report import router as stock_report_router  # v7.9 五维分析报告
from .marketplace import router as marketplace_router  # v7.10 策略/案例市场
from .strategy_research import router as strategy_research_router
from .strategy_overview import router as strategy_overview_router  # v7.19 (T3.2)
from .strategy_scores import router as strategy_scores_router  # v7.4 五维评分
from .timing_api import router as timing_router  # v7.5 择时研究
from .pattern import router as pattern_router  # v7.6 形态匹配实验室
from .patterns import router as patterns_router  # v7.40 K线经典形态识别（/api/market/patterns/*）
from .frames import router as frames_router  # v7.41 信号框架（/api/market/frames/*）
from .strength import router as strength_router  # v7.42 强度与拐点（/api/market/strength/*）
from .research_lab import router as research_lab_router  # v7.44 研究模式（/api/market/research/*）
from .param_governance import router as param_governance_router  # v7.7 参数治理
from .execution import router as execution_router  # v7.8 执行与实盘联动
from .strategy_execution import router as strategy_execution_router
from .reliability import router as reliability_router
from .quality import router as quality_router
from .data_dict import router as data_dict_router
from .lineage import router as lineage_router
from .jobs import router as jobs_router
from .rbac import router as rbac_router
from .collab import router as collab_router
from .shortterm import router as shortterm_router
from .focus import router as focus_router
from .freshness import router as freshness_router
from api.v3.router import router as v3_router

# 创建 v1 路由汇总
api_router = APIRouter(prefix="/api")

# 注册各模块路由
api_router.include_router(market_router)
api_router.include_router(market_fuyao_router)
api_router.include_router(shortterm_extras_router)
api_router.include_router(dwh_router)
api_router.include_router(research_router)
api_router.include_router(market_ws_router)
api_router.include_router(market_extras_router)
api_router.include_router(auth_router)
api_router.include_router(calendar_router)
api_router.include_router(views_router)
api_router.include_router(feishu_router)
api_router.include_router(ai_router)
api_router.include_router(backtest_router)
api_router.include_router(dashboard_router)
api_router.include_router(user_config_router, prefix="/user_config")  # V5.0.9 T-5.0.97: 契约对齐前端 /api/user_config/*
api_router.include_router(watchlist_router)
api_router.include_router(data_refresh_router)
api_router.include_router(groups_router)
api_router.include_router(search_router)
api_router.include_router(setup_router)
api_router.include_router(chat_router)
api_router.include_router(feedback_router)
api_router.include_router(backup_router)
api_router.include_router(export_router)
api_router.include_router(audit_router)
api_router.include_router(focus_router)  # V5.4.0: 重点跟踪评估 (清单/结果/历史/推送)
api_router.include_router(system_router)
api_router.include_router(analytics_router)
api_router.include_router(portfolio_router)
api_router.include_router(strategy_execution_router)
# v3.17.15 (FR-3.17.15): 开放 API v2 (公开只读 + Key/Webhook 管理)
api_router.include_router(openapi_router)
# V4.0 M4-3: API v2 版本前缀 — 开放 API 的可版本化契约 (/api/v2/openapi/...), v1 (/api/openapi) 保持兼容
api_router.include_router(openapi_router, prefix="/v2")
api_router.include_router(param_governance_router)  # v7.7: /strategies/{sid}/lock/* 先于通配
api_router.include_router(strategy_scores_router)  # v7.4: /strategies/scores/* 须先于 {sid} 通配
api_router.include_router(timing_router)  # v7.5: /api/timing/*
api_router.include_router(pattern_router)  # v7.6: /api/pattern/*
api_router.include_router(execution_router)  # v7.8: /api/execution/*
api_router.include_router(strategy_research_router)
api_router.include_router(strategy_overview_router)  # v7.19 (T3.2): /strategies/overview
api_router.include_router(reliability_router)
# V5.0.4 T-5.0.43: 自定义预警规则
api_router.include_router(alerts_router)
# V5.0.5 T-5.0.52/5.5.3: 报表中心
api_router.include_router(reports_router)
api_router.include_router(stock_report_router)  # v7.9: /api/reports/stock/{symbol}
api_router.include_router(marketplace_router)  # v7.10: /api/marketplace/*
api_router.include_router(quality_router)
api_router.include_router(data_dict_router)
api_router.include_router(lineage_router)
api_router.include_router(jobs_router)
api_router.include_router(rbac_router)
api_router.include_router(collab_router)
api_router.include_router(shortterm_router)
api_router.include_router(freshness_router)  # 数据新鲜度 (原 glossary.py 迁出)
api_router.include_router(v3_router)
api_router.include_router(patterns_router)  # v7.40: /api/market/patterns/*
api_router.include_router(frames_router)  # v7.41: /api/market/frames/*
api_router.include_router(strength_router)  # v7.42: /api/market/strength/*
api_router.include_router(research_lab_router)  # v7.44: /api/market/research/*

__all__ = ["api_router"]
