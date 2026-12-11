#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.39 (FR-7.39-05): akshare 指数日线接口兼容封装

akshare 1.20.44 起 `stock_zh_index_daily` 更名为 `index_zh_daily_sina`，
继续直调旧名会抛 AttributeError（表面为「连接失败」）。本模块统一入口：
优先新接口，缺失时回退旧接口，并把列名归一为 tushare 标准列
（trade_date/open/high/low/close/vol）。
"""
import logging

logger = logging.getLogger(__name__)

#: 新接口下限版本；低于此版本走旧接口回退，自检给出「建议升级」提示
AKSHARE_MIN_INDEX_API_VERSION = '1.20.44'

#: 新旧接口列名差异 → tushare 标准列
_INDEX_COLUMN_MAP = {'date': 'trade_date', 'volume': 'vol'}
_INDEX_KEEP = ('trade_date', 'open', 'high', 'low', 'close', 'vol')


def _version_tuple(v):
    """'1.20.74' → (1, 20, 74)；无法解析的段按 0 处理"""
    parts = []
    for seg in str(v or '').split('.'):
        num = ''
        for ch in seg:
            if ch.isdigit():
                num += ch
            else:
                break
        parts.append(int(num) if num else 0)
    return tuple(parts)


def akshare_version(ak=None):
    """当前 akshare 版本号；读取失败返回空串"""
    try:
        if ak is None:
            import akshare as ak
        return getattr(ak, '__version__', '') or ''
    except Exception:  # noqa: BLE001 — 版本读取失败不影响取数
        return ''


def is_legacy_akshare(ak=None):
    """是否需要升级 akshare（低于 1.20.44）；版本未知时保守返回 False"""
    ver = akshare_version(ak)
    if not ver:
        return False
    return _version_tuple(ver) < _version_tuple(AKSHARE_MIN_INDEX_API_VERSION)


def _normalize_index_df(df):
    """列名归一：date→trade_date、volume→vol，并按标准列序保留"""
    if df is None:
        return None
    try:
        if len(df) == 0:
            return df
    except Exception:  # noqa: BLE001 — 非 DataFrame 容器原样返回
        return df
    df = df.rename(columns={k: v for k, v in _INDEX_COLUMN_MAP.items() if k in df.columns})
    keep = [c for c in _INDEX_KEEP if c in df.columns]
    return df[keep] if keep else df


def fetch_index_daily(symbol, ak=None):
    """获取指数日线（symbol 形如 'sh000001'）。

    新接口 `index_zh_daily_sina` 优先，缺失时回退旧接口 `stock_zh_index_daily`；
    两者都不可用抛 RuntimeError（消息含 akshare 版本，便于定位）。
    """
    if ak is None:
        import akshare as ak
    new_fn = getattr(ak, 'index_zh_daily_sina', None)
    if callable(new_fn):
        return _normalize_index_df(new_fn(symbol=symbol))
    legacy_fn = getattr(ak, 'stock_zh_index_daily', None)
    if callable(legacy_fn):
        logger.warning('akshare %s 缺少 index_zh_daily_sina，回退旧接口 stock_zh_index_daily（建议升级至 %s+）',
                       akshare_version(ak), AKSHARE_MIN_INDEX_API_VERSION)
        return _normalize_index_df(legacy_fn(symbol=symbol))
    raise RuntimeError(
        'akshare 无可用指数日线接口 (version=%s, 期望 index_zh_daily_sina 或 stock_zh_index_daily)'
        % (akshare_version(ak) or '?'))
