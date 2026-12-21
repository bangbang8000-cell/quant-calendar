#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多视图聚合 API 路由
"""
import csv
import io
import logging
import threading
from typing import Dict

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from auth import get_non_guest_user
from views_aggregator import views_aggregator

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/view", tags=["多视图聚合"])


def _last_strategy_error(date: str) -> str:
    """v7.24 FR-5: 该日期最近一次策略运行失败原因（无则空串）。"""
    try:
        from scheduler import scheduler
        history = scheduler.get_execution_history(days=30, task='strategy_run', limit=200)
        for rec in history or []:
            if rec.get('success'):
                continue
            if date in str(rec.get('detail') or ''):
                return str(rec.get('detail') or '策略运行失败')[:200]
    except Exception as e:  # noqa: BLE001 — 历史不可读不阻塞状态接口
        logger.info('读取调度历史失败: %s', e)
    return ''


@router.get('/status/{date}')
async def view_status(date: str):
    """v7.24 FR-5 / v7.27 FR-5: 日历状态五分类 —— 非交易日 / 正常 / 继承 / 待生成 / 失败。"""
    trading = True
    try:
        from stock_calendar import is_trade_date_str
        trading = bool(is_trade_date_str(date))
    except Exception as e:  # noqa: BLE001 — 日历不可用时按交易日保守处理
        logger.info('交易日判断失败: %s', e)
    view = {}
    try:
        view = views_aggregator.get_day_view(date) or {}
    except Exception:
        view = {}
    total = int(view.get('total') or 0)
    has_own = bool(view.get('has_own_data', views_aggregator.has_own_data(date)))
    inherited = bool(view.get('data_inherited'))
    inherited_from = view.get('inherited_from')
    day_status = view.get('status')
    can_generate = False
    if not trading:
        status, reason = 'non_trading_day', '所选日期为非交易日'
    elif day_status == 'empty' or (has_own and total <= 0):
        status, reason = 'empty', '当日无入选（已生成）'
    elif has_own:
        status, reason = 'ok', ''
    elif day_status == 'inherited_fallback' or inherited:
        status = 'inherited'
        reason = '当日持仓尚未生成，当前沿用 %s 持仓' % (inherited_from or '上一交易日')
        can_generate = True
    elif total > 0:
        status, reason = 'ok', ''
    else:
        status, reason = 'not_generated', '当日持仓尚未生成'
        can_generate = True
        err = _last_strategy_error(date)
        if err:
            status, reason = 'failed', err
    # v7.54 FR-754-D01: 数据新鲜度消费契约（stale/as_of/reason 单一来源，与 7.50 O02 同源）
    # 只新增字段，不动既有五分类口径；契约读取失败由可靠性模块内部降级，不打断状态查询。
    from reliability.heal import api_freshness_payload
    freshness_payload = api_freshness_payload()
    return {
        'success': True,
        'date': date,
        'is_trading_day': trading,
        'has_holdings': total > 0,
        'total': total,
        'status': status,
        'status_label': day_status,
        'reason': reason,
        'can_generate': can_generate,
        'has_own_data': has_own,
        'data_inherited': inherited,
        'inherited_from': inherited_from,
        'backfilled': bool(view.get('backfilled')),
        'sets': view.get('sets'),
        'freshness': freshness_payload,
    }


@router.post('/generate-today')
async def generate_today_holdings(_: Dict = Depends(get_non_guest_user)):
    """v7.24 FR-5 / v7.27 FR-5: 立即生成**今日**持仓（后台执行，避免阻塞请求）。

    - 今日已有自有持仓 → mode=noop
    - 缺失/继承日     → mode=backfill（signal=上一交易日, target=今日）
    - 非交易日         → mode=skipped
    """
    from timeutil import cst_today
    from stock_calendar import is_trade_date_str, prev_trade_date_str
    today = cst_today()
    try:
        trading = bool(is_trade_date_str(today))
    except Exception:
        trading = True
    if not trading:
        return {'success': True, 'accepted': False, 'mode': 'skipped',
                'signal_date': None, 'target_date': today,
                'message': '今日为非交易日，无需生成持仓'}
    try:
        has_own = views_aggregator.has_own_data(today)
    except Exception:
        has_own = False
    signal = prev_trade_date_str(today)
    if has_own:
        return {'success': True, 'accepted': True, 'mode': 'noop',
                'signal_date': signal, 'target_date': today,
                'message': '今日持仓已存在，无需重复生成'}

    def _run():
        try:
            from scheduler import run_strategy_once
            from data_parser import parser as _parser
            run_strategy_once(mode='backfill', signal_date=signal, target_date=today)
            _parser.reload()
            views_aggregator.reload()
        except Exception as e:  # noqa: BLE001
            logger.exception('立即生成今日持仓失败: %s', e)

    threading.Thread(target=_run, daemon=True, name='qc-generate-today').start()
    return {'success': True, 'accepted': True, 'mode': 'backfill',
            'signal_date': signal, 'target_date': today,
            'message': '已按上一交易日收盘开始补生成今日持仓，请稍后刷新'}


def _stocks_to_csv(stocks, view_type, date):
    """将股票列表转为CSV流"""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["code", "name", "strategy_count", "strategies", "status", "days_count", "first_appear", "last_appear"])
    for s in stocks:
        writer.writerow([
            s.get("code", ""),
            s.get("name", ""),
            s.get("strategy_count", 0),
            "|".join(s.get("strategies", [])),
            s.get("status", ""),
            s.get("days_count", 1),
            s.get("first_appear", ""),
            s.get("last_appear", ""),
        ])
    output.seek(0)
    return output


@router.get("/{view_type}/{date}")
async def get_view_data(
    view_type: str,
    date: str,
    status: str = "all",
    format: str = Query(default="json", description="输出格式: json 或 csv"),
):
    """
    获取多视图数据

    Args:
        view_type: day/week/month/year (日/周/月/年视图)
        date: 日期 YYYY-MM-DD
        status: all/new/current/out 状态筛选
        format: json (默认) 或 csv 导出
    """
    try:
        if view_type == "day":
            result = views_aggregator.get_day_view(date)
        elif view_type == "week":
            result = views_aggregator.get_week_view(date)
        elif view_type == "month":
            result = views_aggregator.get_month_view(date)
        elif view_type == "year":
            result = views_aggregator.get_year_view(date)
        else:
            raise HTTPException(status_code=400, detail="不支持的视图类型")

        # v7.12 (PRD §6.5.2): 读侧合并股票级勾选 — 手工票进视图片, 并标 manual
        try:
            import custom_selection as cs
            result = cs.merge_into_view(result, date)
        except Exception as exc:      # 合并失败不影响视图本身
            logger.warning("视图合并自定义勾选失败: %s", exc)

        # v7.30 FR-5: 状态由服务端状态机统一给出；股票级 status 仅用于筛选/展示。
        result["inherited_from"] = result.get("inherited_from")
        if "stocks" in result:
            for s in result["stocks"]:
                s["status"] = views_aggregator.calculate_status(s["code"], date, view_type)
            if status != "all":
                result["stocks"] = [s for s in result["stocks"] if s["status"] == status]
                result["filtered_count"] = len(result["stocks"])
        result["data_inherited"] = bool(result.get("data_inherited"))

        # CSV 导出
        if format == "csv":
            csv_stream = _stocks_to_csv(result.get("stocks", []), view_type, date)
            filename = f"quant_{view_type}_{date}.csv"
            return StreamingResponse(
                csv_stream,
                media_type="text/csv; charset=utf-8-sig",
                headers={"Content-Disposition": f'attachment; filename="{filename}"'}
            )

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
