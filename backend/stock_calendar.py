#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V5.3.14 (T-SP.P1.3) / v7.27 (FR-3): 交易日判断 — 薄封装 trading_calendar。

v7.27 起交易日历的唯一事实来源是 backend/trading_calendar.py（按年预取 + 落盘缓存 +
显式降级）。本模块保留既有函数名与调用方契约，内部全部委托过去，减少改动面。

对外: is_trade_day(date) / is_trade_date_str(str) / next_trade_day / prev_trade_day /
      next_trade_date_str / prev_trade_date_str / sessions_between / status
"""
import logging
from datetime import date, datetime, timedelta

import trading_calendar as _tc

logger = logging.getLogger(__name__)


def seed_known_trade_days(dates) -> None:
    """注入已知交易日集合(parser.date_list 等真实数据) — 权威且零网络。"""
    _tc.seed_known_trade_days(dates)


def clear_cache() -> None:
    _tc.clear_cache()


def is_trade_day(d: date) -> bool:
    """判断 d 是否为交易日（已知交易日 → 年度日历 → weekday 降级）。"""
    return _tc.is_trade_day(d)


def is_trade_date_str(date_str: str) -> bool:
    try:
        return is_trade_day(datetime.strptime(date_str, '%Y-%m-%d').date())
    except Exception:
        return False


def is_degraded() -> bool:
    return _tc.is_degraded()


def next_trade_day(d: date) -> date:
    """返回 d 之后的下一个交易日（最多向前找 30 天）。

    注: 仍走本模块 is_trade_day，便于调用方/测试对该函数打桩。
    """
    cursor = d
    for _ in range(30):
        cursor = cursor + timedelta(days=1)
        if is_trade_day(cursor):
            return cursor
    return cursor


def prev_trade_day(d: date):
    """返回 d 之前的最近交易日（找不到返回 None）。"""
    cursor = d
    for _ in range(30):
        cursor = cursor - timedelta(days=1)
        if is_trade_day(cursor):
            return cursor
    return None


def next_trade_date_str(date_str: str) -> str:
    """v7.24 FR-5: 字符串版下一交易日（YYYY-MM-DD）；解析失败原样返回。"""
    try:
        return next_trade_day(datetime.strptime(date_str, '%Y-%m-%d').date()).strftime('%Y-%m-%d')
    except Exception:
        return date_str


def prev_trade_date_str(date_str: str) -> str:
    """v7.27 FR-4: 字符串版上一交易日；解析失败原样返回。"""
    try:
        d = prev_trade_day(datetime.strptime(date_str, '%Y-%m-%d').date())
        return d.strftime('%Y-%m-%d') if d else date_str
    except Exception:
        return date_str


def sessions_between(start: str, end: str):
    return _tc.sessions_between(start, end)


def status() -> dict:
    return _tc.status()
