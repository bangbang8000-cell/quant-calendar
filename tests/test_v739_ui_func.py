# -*- coding: utf-8 -*-
"""v7.39 (UI-FUNC) 定向测试

覆盖批次 A 三项:
- FR-05 akshare 指数日线新旧接口兼容（三分支 + 版本提示）
- FR-07 AI 校验失败明细新增股票/日期列（模板静态断言）
- FR-02 美林「本轮演进」预测段标识与 live 同源（脚本/CSS 静态断言）
"""
import os
import types

import pandas as pd
import pytest

from data_sources._index_daily import (
    AKSHARE_MIN_INDEX_API_VERSION,
    _normalize_index_df,
    fetch_index_daily,
    is_legacy_akshare,
)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS_DIR = os.path.join(BASE, 'frontend', 'js', 'components')
CSS_DIR = os.path.join(BASE, 'frontend', 'css')


def _read(*parts):
    with open(os.path.join(*parts), encoding='utf-8') as f:
        return f.read()


def _raw_df():
    """新浪指数日线的原始列名 (date/volume)，用于验证归一"""
    return pd.DataFrame({
        'date': ['2026-12-08', '2026-12-09'],
        'open': [3900.0, 3910.0], 'high': [3920.0, 3930.0],
        'low': [3880.0, 3890.0], 'close': [3915.0, 3925.0],
        'volume': [100, 200],
    })


# ==================== FR-05 akshare 兼容 ====================

def test_fetch_index_daily_prefers_new_api():
    ak = types.SimpleNamespace(__version__='1.20.74',
                               index_zh_daily_sina=lambda symbol: _raw_df())
    df = fetch_index_daily('sh000001', ak=ak)
    assert list(df.columns) == ['trade_date', 'open', 'high', 'low', 'close', 'vol']
    assert len(df) == 2
    assert df.iloc[-1]['trade_date'] == '2026-12-09'


def test_fetch_index_daily_falls_back_to_legacy():
    ak = types.SimpleNamespace(__version__='1.20.30',
                               stock_zh_index_daily=lambda symbol: _raw_df())
    df = fetch_index_daily('sh000001', ak=ak)
    assert list(df.columns) == ['trade_date', 'open', 'high', 'low', 'close', 'vol']
    assert len(df) == 2


def test_fetch_index_daily_raises_with_version_when_both_missing():
    ak = types.SimpleNamespace(__version__='1.20.0')
    with pytest.raises(RuntimeError) as ei:
        fetch_index_daily('sh000001', ak=ak)
    msg = str(ei.value)
    assert '1.20.0' in msg and '指数日线接口' in msg


def test_legacy_akshare_version_hint():
    assert is_legacy_akshare(types.SimpleNamespace(__version__='1.20.30')) is True
    assert is_legacy_akshare(types.SimpleNamespace(__version__=AKSHARE_MIN_INDEX_API_VERSION)) is False
    assert is_legacy_akshare(types.SimpleNamespace(__version__='1.20.74')) is False
    # 版本未知 → 不误报
    assert is_legacy_akshare(types.SimpleNamespace()) is False


def test_normalize_index_df_keeps_empty_df():
    empty = pd.DataFrame()
    out = _normalize_index_df(empty)
    assert out is not None and len(out) == 0


def test_manager_adapter_uses_compat_wrapper(monkeypatch):
    import data_sources._manager_fetch as mf
    monkeypatch.setattr(mf, 'fetch_index_daily', lambda symbol: _raw_df().rename(
        columns={'date': 'trade_date', 'volume': 'vol'}))
    row = mf.DataSourceFetchMixin._fetch_index_daily(None, 'akshare', '000001.SH', None)
    assert row['ts_code'] == '000001.SH'
    assert row['trade_date'] == '2026-12-09'


# ==================== FR-07 AI 校验失败明细 ====================

def test_fact_check_failure_table_has_stock_and_date_columns():
    src = _read(JS_DIR, 'system', 'view-part1.js')
    assert 'label="股票"' in src
    assert 'label="日期"' in src
    assert "row.stock_name || '—'" in src
    assert "row.date || '—'" in src
    assert 'prop="number" label="未匹配数值"' in src


# ==================== FR-02 美林预测段 ====================

def test_merrill_ghost_segment_has_badge_and_secondary_name():
    tpl = _read(JS_DIR, 'strategies', 'view-part1.js')
    css = _read(CSS_DIR, 'layout.css')
    assert 'mc-seg-badge' in tpl and '预测' in tpl
    assert 'mc-sync-chip' in tpl
    assert '.mc-seg.is-ghost .mc-seg-name' in css
    assert '.mc-seg-badge' in css
    assert '.mc-sync-chip' in css


def test_merrill_live_segment_synced_to_top_stage():
    page = _read(JS_DIR, 'strategies-page.js')
    assert 'syncWarning' in page
    assert "g.stage = liveStage" in page
    assert "if (g.ghost) parts.push('预测')" in page
    assert "'3px dashed '" in page


# ==================== FR-03 择时矩阵缓存 ====================

def test_timing_matrix_cache_wiring():
    src = _read(os.path.join(BASE, 'backend', 'api', 'v1', 'timing_api.py'))
    assert 'TIMING_CACHE_TTL_HOURS' in src
    assert 'force_refresh' in src
    assert '"cached"' in src and '"cached_at"' in src and '"ttl_hours"' in src
    cfg = _read(os.path.join(BASE, 'backend', 'config.py'))
    assert 'TIMING_CACHE_TTL_HOURS: int = 24' in cfg
    js = _read(JS_DIR, 'overlay-radar.js')
    assert 'matrixCacheText' in js and 'force_refresh' in js
    assert 'loadMatrix(true)' in js


# ==================== FR-09 短线日期列表缓存 ====================

def test_shortterm_dates_summary_cache_wiring():
    src = _read(os.path.join(BASE, 'backend', 'api', 'v1', 'shortterm.py'))
    assert "'dates_summary|" in src
    assert "'cached': True" in src and "'cached': False" in src
    assert "ttl_cache.invalidate('dates_summary')" in src
    js = _read(JS_DIR, 'shortterm', 'logic-cache.js')
    assert 'TTL_SUMMARY' in js and 'shortterm' in js
    page = _read(JS_DIR, 'shortterm-page.js')
    assert 'loadDateList(true)' in page


# ==================== FR-01 概览四卡 ====================

def test_dashboard_grid_content_driven():
    css = _read(CSS_DIR, 'themes-market.css')
    assert 'repeat(auto-fit, minmax(190px, 1fr))' in css
    assert 'justify-content: stretch' in css
    assert 'repeat(2, minmax(0, 1fr))' in css
    hint = _read(CSS_DIR, 'components.css')
    assert 'text-overflow: ellipsis' in hint
    tpl = _read(JS_DIR, 'strategies', 'view-part1.js')
    for s in ('已覆盖交易日', '累计覆盖标的', '启用策略数', '今日在池标的'):
        assert s in tpl


# ==================== FR-13 行情卡 ====================

def test_quote_cards_layout_and_empty_state():
    tpl = _read(JS_DIR, 'dialogs', 'stock-detail.js')
    for key in ('quote-grid', 'quote-grid-range', 'quote-empty',
                'quoteTodayCards', 'quoteRangeCards', 'hasDailyQuote'):
        assert key in tpl
    assert "'day'" not in tpl  # 「当日」卡已删除, 与涨跌幅不重复
    css = _read(CSS_DIR, 'themes-market.css')
    assert '.quote-grid {' in css and 'repeat(6, minmax(0, 1fr))' in css
    assert 'repeat(4, minmax(0, 1fr))' in css


def test_index_dialog_fixed_grid_and_no_total_mv():
    idx = _read(JS_DIR, 'dialogs', 'index-detail.js')
    assert '总市值' not in idx
    css = _read(CSS_DIR, 'themes-features.css')
    assert 'repeat(4, minmax(0, 1fr))' in css
    cal = _read(os.path.join(BASE, 'backend', 'api', 'v1', 'calendar.py'))
    assert 'get_daily_basic' in cal and 'turnover_rate' in cal


# ==================== FR-08 执行看板字号 ====================

def test_exec_board_font_scale():
    tpl = _read(JS_DIR, 'strategies', 'view-part2.js')
    assert 'card qc-exec-board' in tpl
    css = _read(CSS_DIR, 'themes-market.css')
    assert '.qc-exec-board .strategy-count' in css
    assert 'font-variant-numeric: tabular-nums' in css


# ==================== FR-04 主题色一行 ====================

def test_theme_swatches_single_row():
    css = _read(CSS_DIR, 'themes-market.css')
    assert 'repeat(6, minmax(0, 1fr))' in css
    assert 'width: 24px' in css
    assert 'border-radius: var(--qc-radius-full)' in css


# ==================== FR-06 页面热度半宽 ====================

def test_usage_heat_card_in_grid():
    tpl = _read(JS_DIR, 'system', 'view-part2b.js')
    assert tpl.index('usage-card-extra usage-card') < tpl.index('/usage-card-grid')
    css = _read(CSS_DIR, 'layout.css')
    assert '.usage-rank-scroll' in css and 'max-height: 220px' in css


# ==================== FR-10 连板梯队语义色 ====================

def test_ladder_semantic_colors():
    js = _read(JS_DIR, 'shortterm-page.js')
    assert 'LADDER_TONES' in js and '--state-info-solid' in js
    assert "'var(--chart-split)'" not in js


# ==================== FR-11 计数 chip 统一 ====================

def test_count_chip_unified_spec():
    css = _read(CSS_DIR, 'themes-market.css')
    idx = css.index('.status-tab .count,')
    assert 'var(--qc-role-caption-size)' in css[idx:idx + 400]
    assert 'font-variant-numeric: tabular-nums' in css[idx:idx + 400]
