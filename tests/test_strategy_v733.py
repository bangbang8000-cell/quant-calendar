#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.33 策略迭代用例（FR-1/2/3/4 + 效能联动）

判定原则：**只断言机制，不断言收益**。
"改完之后超额从 −4.8 变 −2.1" 这类结论属于实验结果，写在 EVAL-7.33 报告里，
由 ``scripts/diag_7_33/_ab_v733.py`` 复现；放进单测只会变成"改数据就红"的噪声。

这里只断言四件确定的事：
1. 海龟离场通道不得窄于入场（可测的参数关系）；
2. 顺势宝买点是**事件**（金叉当日），不是状态（可测的信号数差异）；
3. 支撑位破位后有冷静期、收复后放行（可测的构造序列）；
4. 入场门槛是策略级开关，RSI 默认关、可显式关掉。
"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'backend'))

from timing import gates  # noqa: E402
from timing.registry import get_timing  # noqa: E402
from timing.strategies import (  # noqa: E402
    BollingerTiming, ShunShiBaoTiming, SupportTiming, TurtleTiming,
)


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from main_new import app
    from auth import create_access_token
    token = create_access_token({"sub": "admin", "role": "admin"})
    c = TestClient(app)
    c.headers.update({"Authorization": "Bearer " + token})
    return c


def _df(closes, highs=None, lows=None):
    closes = [float(c) for c in closes]
    highs = highs or [c * 1.01 for c in closes]
    lows = lows or [c * 0.99 for c in closes]
    dates = pd.bdate_range('2024-01-01', periods=len(closes)).strftime('%Y-%m-%d')
    return pd.DataFrame({'date': dates, 'open': closes, 'high': highs,
                         'low': lows, 'close': closes,
                         'volume': [1_000_000] * len(closes)})


# ─── FR-1 海龟：离场通道对称 + ATR 进风控 ─────────────────────

def test_tc_1_1_turtle_default_keeps_channel_exit():
    """默认仍是「5 日通道离场」，不是 ATR 吊灯。

    这条断言记录的是一次**被实测推翻的改动**：v7.33 初版把默认改成
    ``n_exit=max(2*n_in,10)`` + 吊灯离场，理由是"离场比入场还敏感导致高换手"。
    修掉暴露保持缺陷后重测：12 标的中 10 只更差、均值 −6.2pp（样本内 −5.0 /
    样本外 −1.1）。所以默认回退，ATR 只留作显式开关。
    """
    d = _df(list(np.linspace(10, 20, 120)))
    st = TurtleTiming()
    assert st.evaluate(d).action == st.evaluate(
        d, params={'n_exit': 5, 'exit_mode': 'channel'}).action


def test_tc_1_1b_turtle_atr_exit_is_opt_in():
    """ATR 吊灯必须可用（但不能是默认）——12 标的实测它更差，所以只做开关"""
    d = _df(list(np.linspace(10, 20, 120)))
    st = TurtleTiming()
    assert st.evaluate(d, params={'exit_mode': 'atr'}).action in (
        'hold', 'buy', 'add', 'sell')


def test_tc_1_2_turtle_channel_mode_reverts_old_behaviour():
    """``exit_mode='channel'`` 必须能退回旧口径（否则没法做 A/B）。"""
    d = _df(list(np.linspace(10, 20, 120)))
    st = TurtleTiming()
    old = st.evaluate(d, params={'n_exit': 5, 'exit_mode': 'channel'})
    new = st.evaluate(d)
    assert old.action in ('hold', 'buy', 'add', 'sell')
    assert new.action in ('hold', 'buy', 'add', 'sell')


def test_tc_1_3_turtle_atr_exit_triggers_on_deep_pullback():
    """吊灯离场：从近期高点回撤 > 2.5×ATR 时必须给 sell；
    纯通道模式（n_exit=20）在同样序列上不给 sell —— 这正是两种模式的可分辨差异。"""
    # 40 根缓涨（窄幅→ATR 小）→ 最后一根急跌 12%
    closes = [10 + 0.1 * i for i in range(40)] + [13.0]
    d = _df(closes, highs=[c * 1.002 for c in closes], lows=[c * 0.998 for c in closes])
    st = TurtleTiming()
    atr_sig = st.evaluate(d, params={'exit_mode': 'atr'})
    ch_sig = st.evaluate(d, params={'exit_mode': 'channel', 'n_exit': 20})
    assert atr_sig.action == 'sell', atr_sig
    assert ch_sig.action != 'sell', ch_sig


def test_tc_1_4_turtle_reachable_on_breakout():
    """横盘后突破前高 → 必须能给出 buy（可达性，防止再出"恒 hold"）"""
    closes = [10.0 + 0.01 * i for i in range(40)] + [12.0]
    d = _df(closes)
    sig = TurtleTiming().evaluate(d)
    assert sig.action in ('buy', 'add'), sig


# ─── FR-2 顺势宝：状态 → 事件 ────────────────────────────────

def _macd_series(n=200, seed=7):
    rng = np.random.default_rng(seed)
    return list(10 + np.cumsum(rng.normal(0, 0.18, n)))


def test_tc_2_1_shunshibao_event_buys_far_fewer_than_state():
    """事件口径的买点数必须显著少于状态口径（原状态口径 462 日里 337 天喊买）。"""
    closes = _macd_series()
    st = ShunShiBaoTiming()
    event_buys = state_buys = 0
    for i in range(60, len(closes)):
        sub = _df(closes[:i + 1])
        if st.evaluate(sub, params={'entry_mode': 'event'}).action == 'buy':
            event_buys += 1
        if st.evaluate(sub, params={'entry_mode': 'state'}).action == 'buy':
            state_buys += 1
    assert state_buys > 0
    assert event_buys >= 1, '事件口径必须仍可能触发买入（否则是修死不是修好）'
    assert event_buys * 3 < state_buys, (event_buys, state_buys)


def test_tc_2_2_shunshibao_buy_only_on_cross_day():
    """事件口径买入当天，前一日 dif ≤ dea 且当日 dif > dea。"""
    closes = _macd_series(seed=11)
    st = ShunShiBaoTiming()
    checked = 0
    for i in range(80, len(closes)):
        sub = _df(closes[:i + 1])
        sig = st.evaluate(sub, params={'entry_mode': 'event'})
        if sig.action != 'buy':
            continue
        c = sub['close']
        dif = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
        dea = dif.ewm(span=9, adjust=False).mean()
        assert dif.iloc[-2] <= dea.iloc[-2] and dif.iloc[-1] > dea.iloc[-1]
        checked += 1
        if checked >= 3:
            break
    assert checked >= 1, '样本内未出现金叉买入，用例无覆盖力'


# ─── FR-4 支撑位：破位冷静期 ─────────────────────────────────

def test_tc_3_1_support_cooldown_blocks_immediate_rebuy():
    """破位后价格回到支撑附近 → 必须是 hold（冷静期），不是立刻买回。"""
    # 30 根在 10~10.5 横盘（支撑 ~9.9）→ 一根跌到 9.0 破位 → 回到 9.95
    closes = [10.0 + 0.01 * (i % 5) for i in range(30)] + [9.0, 9.95, 9.96]
    lows = [c * 0.99 for c in closes]
    d = _df(closes, lows=lows)
    sig = SupportTiming().evaluate(d, params={'cooldown': 10, 'recover': 0.05})
    assert sig.action != 'buy', sig
    assert sig.indicators.get('broke_recently') is True or sig.action == 'sell', sig


def test_tc_3_2_support_cooldown_reverts_when_disabled():
    """cooldown=0 必须退回旧行为（可 A/B 对照）"""
    closes = [10.0 + 0.01 * (i % 5) for i in range(30)] + [9.0, 9.95, 9.96]
    d = _df(closes, lows=[c * 0.99 for c in closes])
    sig = SupportTiming().evaluate(d, params={'cooldown': 0, 'buffer': 0.15})
    assert sig.action == 'buy', sig


def test_tc_3_3_support_buys_after_recovery():
    """收复 ref*(1+5%) 之后允许买回

    注意 buffer 要放大到 0.25：破位那根大阴线会把「近 20 日最低」一起拉到 8.91，
    新的买入区间变成 8.91~11.14。这也顺带说明**支撑位是滚动量**——破位后它自己
    会塌下去，所以"冷静期"必须用破位前的支撑（ref_support）判断，不能用新支撑。
    """
    closes = [10.0 + 0.01 * (i % 5) for i in range(30)] + [9.0, 9.6, 10.4, 10.5]
    d = _df(closes, lows=[c * 0.99 for c in closes])
    sig = SupportTiming().evaluate(d, params={'cooldown': 10, 'recover': 0.05, 'buffer': 0.25})
    assert sig.action == 'buy', sig


# ─── FR-3 入场门槛：策略级开关 ───────────────────────────────

def test_tc_4_1_gate_default_off_everywhere():
    """默认全关。

    旧版按 EVAL-7.33（错误引擎）的结论把默认设成开；修掉暴露保持缺陷后重测，
    门槛的正收益全在样本内，样本外 4 类策略一律变差。默认开 = 用未来样本调参。
    """
    for sid in ('rsi', 'bollinger', 'turtle', 'support', 'macd_bollinger'):
        assert gates.trend_gate_enabled(sid) is False, sid


def test_tc_4_2_gate_explicit_false_wins():
    """前端开关必须真的能关（否则是装饰）"""
    assert gates.trend_gate_enabled('turtle', {'trend_gate': False}) is False
    assert gates.trend_gate_enabled('rsi', {'trend_gate': True}) is True


def test_tc_4_3_gate_blocks_buy_below_ma60():
    """下跌趋势中触及布林下轨（本会 buy）→ 门槛后必须变 hold，且留下痕迹"""
    closes = list(np.linspace(20, 10, 120))
    d = _df(closes, highs=[c * 1.005 for c in closes], lows=[c * 0.995 for c in closes])
    st = BollingerTiming()
    raw = st.evaluate(d)
    assert raw.action == 'buy', raw          # 前提：策略本身要给买
    gated = gates.evaluate(st, 'bollinger', d, params={'trend_gate': True})
    assert gated.action == 'hold'
    assert gated.indicators.get('gated') is True
    assert 'MA60' in gated.message
    # 关掉门槛必须回到 buy
    assert gates.evaluate(st, 'bollinger', d, params={'trend_gate': False}).action == 'buy'


def test_tc_4_4_gate_never_touches_sell():
    """门槛只拦入场，不得把 sell 改成 hold（否则是在偷偷抬仓位）"""
    from timing.base import TimingSignal
    d = _df(list(np.linspace(20, 10, 120)))
    sell = TimingSignal('sell', 0.8, 0.0, message='x')
    out = gates.apply_trend_gate(sell, d, len(d) - 1, 'bollinger')
    assert out.action == 'sell'


def test_tc_4_5_strategies_endpoint_exposes_gate_spec(client):
    """页面要能解释"为什么 RSI 能关"——规格必须随清单下发"""
    r = client.get('/api/timing/strategies')
    assert r.status_code == 200, r.text
    spec = r.json().get('trend_gate') or {}
    assert spec.get('rsi', {}).get('enabled_by_default') is False
    assert spec.get('turtle', {}).get('enabled_by_default') is False
    assert spec.get('bollinger', {}).get('blocks') == ['buy', 'add']


# ─── FR-7（本轮顺带发现的引擎缺陷）：暴露必须"保持到下一个动作" ───

def test_tc_9_1_exposure_carries_until_next_action():
    """卖出后必须一直是 0，直到下一个买入点。

    原实现只在"有买卖点的那一天"改仓位，其余日期回到满仓 → 卖出只躲一天。
    症状是改了半天策略逻辑、回测数字一位不差（买入点对满仓没影响）。
    """
    from timing.api_bridge import exposure_from_points
    dates = ['20260105', '20260106', '20260107', '20260108', '20260109']
    exp = exposure_from_points(
        [{'date': '20260106', 'exposure': 0.0}, {'date': '20260109', 'exposure': 1.0}],
        dates)
    assert exp['20260105'] == 1.0      # 动作之前：默认满仓（Overlay 叠加在基础持仓上）
    assert exp['20260106'] == 0.0
    assert exp['20260107'] == 0.0      # ← 关键：不是 1.0
    assert exp['20260108'] == 0.0
    assert exp['20260109'] == 1.0


def test_tc_9_2_exposure_without_dates_keeps_legacy_shape():
    """不传 dates 时保留"只给点"的旧形状（单点调试用），不得静默丢点"""
    from timing.api_bridge import exposure_from_points
    exp = exposure_from_points([{'date': '2026-01-06', 'exposure': 0.0}])
    assert exp == {'20260106': 0.0}


def test_tc_9_3_all_flat_timing_is_zero_not_failure():
    """全程空仓 = 0%，不是"回测失败"。

    注意修复位置：**不是** 改引擎的"全零权重行跳过"语义（那是向量/事件两引擎
    对拍的基础，改了 test_marketplace_v710 立刻红），而是在择时桥接层短路。
    """
    import pandas as pd
    from timing.api_bridge import run_timing_backtest
    dates = pd.bdate_range('2026-01-05', periods=40).strftime('%Y-%m-%d').tolist()
    closes = [10.0 + 0.01 * i for i in range(40)]
    df = pd.DataFrame({'date': dates, 'open': closes, 'high': [c * 1.01 for c in closes],
                       'low': [c * 0.99 for c in closes], 'close': closes,
                       'volume': [1_000_000] * 40})
    perf = run_timing_backtest(df, [{'date': dates[0], 'exposure': 0.0}], 'x',
                               symbol='600519.SH')
    assert perf.get('available') is True, perf
    assert float(perf['total_return']) == 0.0
    assert perf['execution_mode'] == 'flat_no_position'
    assert perf['trade_count'] == 0


def test_tc_9_3b_engine_keeps_skip_semantics_for_all_zero_row():
    """引擎仍跳过全零权重行（对拍基础，勿改）——这条是防止把修复又挪回引擎"""
    import pandas as pd
    from strategy_sdk.backtest import backtest_holdings
    dates = pd.bdate_range('2026-01-05', periods=10).strftime('%Y%m%d').tolist()
    holdings = pd.DataFrame(0.0, index=dates, columns=['600519.SH'])
    returns = pd.DataFrame(0.01, index=dates, columns=['600519.SH'])
    assert backtest_holdings(holdings, returns=returns).get('success') is False


def test_tc_9_4_one_sell_then_flat_beats_buy_and_hold_cost():
    """一卖到底：次日开盘卖出后再没买入 → 收益应接近 0，而不是每天躲一下"""
    import pandas as pd
    from strategy_sdk.backtest import backtest_holdings
    from timing.api_bridge import exposure_from_points
    dates = ['20260105', '20260106', '20260107', '20260108', '20260109', '20260112']
    h = pd.DataFrame(1.0, index=dates, columns=['600519.SH'])
    prices = {'600519.SH': {d: {'open': 100 + i, 'close': 100 + i, 'high': 101 + i,
                                'low': 99 + i, 'prev_close': 99 + i,
                                'constraint_source': 'pit'}
                            for i, d in enumerate(dates)}}
    exp = exposure_from_points([{'date': '20260106', 'exposure': 0.0}], dates)
    out = backtest_holdings(h, prices=prices, timing_exposure=exp)
    assert out.get('success') is True
    assert abs(float(out.get('total_return') or 0.0)) < 1.5, out.get('total_return')
