#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略日历 API 路由
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from .threading_bridge import run_in_thread
from typing import Dict, Any, Optional

from auth import get_non_guest_user, get_admin_user
from data_parser import parser, STRATEGY_CONFIG
import calendar_registry as calreg
from stock_info import stock_manager
from data_sources import data_source_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/calendar", tags=["策略日历"])


@router.get("/dates")
async def get_dates():
    """获取所有可用日期列表"""
    return {
        "dates": parser.get_available_dates(),
        "latest": parser.get_available_dates()[-1] if parser.get_available_dates() else None
    }


@router.get("/strategies")
async def get_strategies():
    """获取日历策略列表 (v7.28 FR-7.28-A1: 注册表驱动; 旧字段 id/name 保留)"""
    try:
        items = calreg.api_list()
    except Exception as exc:  # 注册表异常不得白屏 — 回退解析配置
        logger.warning("策略注册表读取失败, 回退解析配置: %s", exc)
        items = [{"id": sid, "name": cfg.get("name", sid)}
                 for sid, cfg in STRATEGY_CONFIG.items()]
    return {
        "strategies": items,
        "schema_version": calreg.schema_version(),
        "legacy_mode": calreg.is_legacy_mode(),
    }


@router.get("/health")
async def get_calendar_health():
    """v7.28 (FR-7.28-B8): 日历数据健康摘要(缺口/ST 回退/缺失策略)。"""
    from calendar_health import collect_calendar_health
    try:
        return collect_calendar_health(parser)
    except Exception as exc:  # noqa: BLE001
        logger.warning("日历健康摘要构建失败: %s", exc)
        return {"data_gaps": [], "gap_count": 0, "st_fallbacks": [],
                "missing": [], "latest_date": None}


# ---- v7.12 (PRD §6.5.2): 股票级受控入库 custom_selections ----
# 注意: 必须声明在 `/{date}` 之前, 否则 "custom-selection" 会被当作 date 参数吃掉。

@router.get("/custom-selection")
async def list_custom_selections(date: Optional[str] = None,
                                 strategy_id: Optional[str] = None,
                                 mine: bool = False,
                                 user: Dict = Depends(get_non_guest_user)):
    """查询股票级勾选(默认查全站, mine=true 只看自己)"""
    import custom_selection as cs
    try:
        rows = cs.list_selections(date=date, strategy_id=strategy_id,
                                  user=(user.get("username") if mine else None))
    except cs.CustomSelectionError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"items": rows, "count": len(rows)}


@router.post("/custom-selection")
async def upsert_custom_selection(payload: Dict[str, Any],
                                  user: Dict = Depends(get_non_guest_user)):
    """提交一组股票级勾选(同一 用户+日期+策略 覆盖式写入, 幂等)"""
    import custom_selection as cs
    actor = str(user.get("username") or "").strip()
    if not actor:
        raise HTTPException(status_code=403, detail="缺少有效用户身份")
    symbols = payload.get("symbols")
    if symbols is None and payload.get("symbol"):
        symbols = [payload.get("symbol")]
    try:
        rec = cs.upsert_selection(
            user=actor, date=payload.get("date", ""), symbols=symbols or [],
            strategy_id=payload.get("strategy_id", ""), note=payload.get("note", ""),
        )
    except cs.CustomSelectionError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"success": True, "item": rec}


@router.delete("/custom-selection")
async def delete_custom_selection(date: str, symbol: Optional[str] = None,
                                  strategy_id: Optional[str] = None,
                                  user: Dict = Depends(get_non_guest_user)):
    """删除勾选: 带 symbol 只摘该票, 不带则删整行"""
    import custom_selection as cs
    actor = str(user.get("username") or "").strip()
    if not actor:
        raise HTTPException(status_code=403, detail="缺少有效用户身份")
    try:
        out = cs.delete_selection(user=actor, date=date, symbol=symbol,
                                  strategy_id=strategy_id)
    except cs.CustomSelectionError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"success": True, **out}


# ---- v7.30 (FR-4): 冻结集合查询与重算 ----

@router.get("/sets")
async def list_calendar_sets(start: Optional[str] = Query(None, alias="from"),
                             end: Optional[str] = Query(None, alias="to")):
    """区间冻结集合（升序）；缺失交易日返回 status=missing。"""
    import calendar_sets as cs
    if not start or not end:
        raise HTTPException(status_code=400, detail="需要 from 与 to 参数")
    items = cs.list_sets(start, end)
    return {"from": start, "to": end, "count": len(items), "items": items}


@router.get("/sets/{date}")
async def get_calendar_sets(date: str):
    """单日冻结集合（缺失返回 status=missing）。"""
    import calendar_sets as cs
    item = cs.read_sets(date)
    if not item:
        return {"date": date, "status": "missing", "sets": None}
    return item


@router.post("/sets/{date}/recompute")
async def recompute_calendar_sets(date: str, payload: Optional[Dict[str, Any]] = None,
                                  user: Dict = Depends(get_admin_user)):
    """管理员显式重算：revision+1 并留痕审计。"""
    import calendar_sets as cs
    try:
        out = cs.recompute(date, operator=str(user.get("username") or "admin"),
                           reason=str((payload or {}).get("reason") or "manual"))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))
    return {"success": True, "item": out}


@router.get("/{date}")
async def get_calendar_date(date: str, strategy: Optional[str] = None):
    """获取指定日期的持仓数据(v7.12: 合并当日股票级勾选为"手动勾选"分组)"""
    # v7.28 (FR-7.28-A8): type=signal 策略不进日历池, 显式拒绝而非静默忽略
    if strategy:
        _item = calreg.get_strategy(strategy) or {}
        if (_item.get("type") or "pool") != "pool":
            raise HTTPException(status_code=400, detail="signal 类型策略暂不支持日历池视图")
    import custom_selection as cs
    try:
        holdings = parser.get_holdings_by_date(date, strategy, include_meta=True)
    except TypeError:
        holdings = parser.get_holdings_by_date(date, strategy)
    # 指定单一策略时不做人工合并(避免把手工票混进单策略视图)
    if not strategy:
        holdings = cs.merge_into_holdings(holdings, date, strategy_manager=stock_manager)
    payload = {"date": date, "holdings": holdings}
    # v7.28: 增量字段(旧前端忽略即可)
    try:
        payload["provenance"] = parser.get_provenance_map(date)
        payload["consensus"] = parser.get_consensus_meta(date)
        payload["data_gaps"] = parser.get_data_gaps()
    except Exception as exc:
        logger.debug("日历增量字段构建跳过: %s", exc)
    return payload


@router.get("/{date}/snapshot")
@run_in_thread
def get_snapshot(date: str, version: str = "7.27-final"):
    """v7.28 (FR-7.28-C7): 历史快照池查询 — 口径变更前后对照。"""
    holdings = {}
    try:
        holdings = parser.load_snapshot_holdings(version, date)
    except AttributeError:
        logger.warning("解析器不支持快照查询")
    return {
        "date": date,
        "version": version,
        "holdings": holdings,
        "available": bool(holdings),
    }


@router.get("/{date}/summary")
async def get_date_summary(date: str):
    """获取指定日期的汇总数据"""
    summary = parser.get_date_summary(date)
    return summary


@router.get("/{date}/consensus")
async def get_consensus(date: str, top_n: int = 50):
    """获取指定日期的策略共识度分析"""
    consensus = parser.get_strategy_consensus(date)[:top_n]
    payload = {
        "date": date,
        "consensus": consensus,
        "total_count": len(consensus),
    }
    # v7.28 FR-7.28-A4: 动态分母 + inherited/missing 明示
    try:
        payload.update(parser.get_consensus_meta(date))
    except Exception as exc:
        logger.debug("共识元信息构建跳过: %s", exc)
    return payload


# v3.7.11: 入池信号解读
@router.post("/pool-signal")
async def get_pool_signal(data: Dict[str, Any]):
    """生成入池/出池 AI 简短语解读"""
    stock_code = data.get("stock_code", "")
    stock_name = data.get("stock_name", "")
    event_type = data.get("event_type", "enter")  # enter / exit
    market_snapshot = data.get("market_snapshot", None)
    if not stock_code:
        raise HTTPException(status_code=400, detail="stock_code 必填")
    from ai_evaluator import ai_evaluator
    signal = ai_evaluator.generate_pool_signal(stock_code, stock_name, event_type, market_snapshot)
    return {"success": True, "stock_code": stock_code, "signal": signal}


@router.get("/stock/{stock_code}")
async def get_stock_history(stock_code: str, date: Optional[str] = None):
    """获取单只股票的持仓历史 + 行情数据 + 评分"""
    import asyncio
    history = await asyncio.to_thread(parser.get_stock_history, stock_code)

    # 如果指定了日期，获取当日行情和评分 (V4.2: 同步数据源调用迁 to_thread)
    if date:
        daily_data = await asyncio.to_thread(stock_manager.get_daily_data, stock_code, date)
        # v7.39 (FR-13): tushare daily 不含换手率 — 用 daily_basic 回填 (失败不阻断详情)
        if daily_data is not None and daily_data.get('turnover_rate') in (None, ''):
            try:
                db = await asyncio.to_thread(data_source_manager.get_daily_basic, stock_code)
                if db:
                    if db.get('turnover_rate') is not None:
                        daily_data['turnover_rate'] = db['turnover_rate']
                    if daily_data.get('total_mv') is None and db.get('total_mv') is not None:
                        daily_data['total_mv'] = db['total_mv']
            except Exception as exc:  # noqa: BLE001 — 回填失败不阻断详情
                logger.warning('turnover_rate 回填失败 %s: %s', stock_code, exc)
        ma_data = await asyncio.to_thread(stock_manager.get_ma_data, stock_code, date, 30)
        score_data = await asyncio.to_thread(stock_manager.calculate_score, daily_data, ma_data)

        history["daily_data"] = daily_data
        history["ma_data"] = ma_data
        history["score_data"] = score_data

    return history


@router.get("/stock/{stock_code}/score")
async def get_stock_score(stock_code: str, date: Optional[str] = None):
    """轻量端点：仅返回股票评分数据，用于弹窗内刷新"""
    import datetime as _dt
    if not date:
        date = _dt.date.today().strftime('%Y-%m-%d')
    daily_data = stock_manager.get_daily_data(stock_code, date)
    ma_data = stock_manager.get_ma_data(stock_code, date, days=30)
    score_data = stock_manager.calculate_score(daily_data, ma_data)
    return {"success": True, "score_data": score_data, "date": date}


@router.get("/stock/{stock_code}/factors")
async def get_stock_factors(stock_code: str, date: Optional[str] = None):
    """个股多因子体检面板 (v3.17 / FR-3.17.3) — 估值/基本面/资金面/情绪面/技术面
    数据源不可达时优雅降级为"无数据"占位，不抛错"""
    from factor_engine import build_factor_panel

    class _StockInfoAdapter:
        """从 K 线数据抽取收盘价序列（旧→新）供技术因子"""
        def get_close_series(self, code, n=60):
            try:
                k = data_source_manager.get_kline_data(code, period='daily', limit=n)
                rows = k.get('data') if isinstance(k, dict) else k
                closes = [r.get('close') for r in (rows or []) if r and r.get('close') is not None]
                return [float(c) for c in closes]
            except Exception:
                return []

    panel = build_factor_panel(stock_code, data_source=data_source_manager,
                               stock_info=_StockInfoAdapter(), today=date)
    return {"success": True, **panel}


@router.get("/{date}/compare")
async def compare_strategies(date: str):
    """多策略对比分析"""
    holdings = parser.get_holdings_by_date(date)

    # 计算各种交集并集
    stock_sets = {s: set(x.get("code") for x in data.get("stocks", []) if x and x.get("code")) for s, data in holdings.items()}
    strategies = list(stock_sets.keys())

    result = {
        "date": date,
        "holdings": holdings,
        "comparison": {},
        # v7.28 FR-7.28-A3: 策略展示名由注册表给出, 前端不再维护名称表
        "strategies_meta": {
            sid: {
                "name": (calreg.get_strategy(sid) or {}).get("name", sid),
                "short_name": (calreg.get_strategy(sid) or {}).get("short_name", sid),
            }
            for sid in stock_sets
        },
    }

    if len(strategies) >= 2:
        # 全量交集
        all_intersection = set.intersection(*stock_sets.values())
        result["comparison"]["all_intersection"] = sorted(list(all_intersection))

        # 两两对比
        for i, s1 in enumerate(strategies):
            for s2 in strategies[i+1:]:
                set1 = stock_sets[s1]
                set2 = stock_sets[s2]
                key = f"{s1}_vs_{s2}"
                result["comparison"][key] = {
                    "intersection": sorted(list(set1 & set2)),
                    "intersection_count": len(set1 & set2),
                    "only_s1": sorted(list(set1 - set2)),
                    "only_s1_count": len(set1 - set2),
                    "only_s2": sorted(list(set2 - set1)),
                    "only_s2_count": len(set2 - set1),
                    "union": sorted(list(set1 | set2)),
                    "union_count": len(set1 | set2)
                }

    return result
