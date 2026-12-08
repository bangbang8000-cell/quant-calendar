#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""择时 → 共用回测引擎的桥（v7.32 FR-8）

## 为什么需要这个模块

v7.5 起择时域有一份自建的 ``_simple_performance``（在 ``api/v1/timing_api.py`` 里）：

- **单标的、收盘价平移**：信号次日按收盘价"生效"，不是次日开盘成交；
- **零成本**：不算佣金/印花/过户费/滑点/冲击（顺势宝预览 +0.73%，计成本后 −2.91%，
  成本是毛收益的 5 倍）；
- **无约束**：涨跌停/停牌/T+1 全不校验；
- **无基准**：用户看不出"这点收益是策略给的还是市场给的"。

而真正的共用引擎（``strategy_sdk.backtest.backtest_holdings`` →
``backtest_execution.run_execution``）就在旁边：T+1 开盘价、涨跌停、停牌、整手、
四项成本、样本门槛、可信度门禁全都有。所以本模块**不新增引擎**，只做两件事：

1. 把「单标的 OHLCV 序列 + 买卖点序列」翻译成引擎要的
   ``holdings`` 矩阵 / ``prices`` 字典 / ``timing_exposure`` 序列；
2. 把引擎结果裁剪成择时页需要的那几个数（含基准与超额，口径一并回显）。

## 口径（与 PRD §3 一致，不要在别处重算）

- 信号在 **T 日收盘**产生，仓位系数作用在 **T 日**的持仓矩阵上，
  由引擎的 ``exec_of`` 映射在 **T+1 开盘**成交 —— 因此这里**不再对暴露做位移**，
  否则会双重滞后（历史 ``build_exposure_series`` 会 +1 天，那是旧口径的补丁）。
- 成本/资金取 ``cost_model.CostProfile``，档位随结果回显。
"""
from typing import Dict, List, Optional

import pandas as pd

from cost_model import CostModel, get_cost_profile
from strategy_sdk.backtest import backtest_holdings


def _norm_date(value) -> str:
    return str(value or '').replace('-', '').replace('/', '')[:8]


def bars_to_prices(df: pd.DataFrame, symbol: str) -> Dict[str, Dict[str, dict]]:
    """单标的 OHLCV（date/open/high/low/close/volume）→ 引擎要的 prices 字典。

    补齐撮合层判涨跌停所需的 ``prev_close`` / ``limit_up`` / ``limit_down``
    （缺这三个字段，涨跌停判断会恒 False —— EVAL-7.32 §3.11 的根因）。
    """
    from backtest_execution import limit_pct
    if df is None or df.empty:
        return {}
    asc = df.copy()
    asc['date'] = asc['date'].map(_norm_date)
    asc = asc.sort_values('date').reset_index(drop=True)
    prev = asc['close'].shift(1)
    out: Dict[str, Dict[str, dict]] = {}
    series = out.setdefault(str(symbol), {})
    for i, row in asc.iterrows():
        pc = prev.iloc[i]
        bar = {
            'open': float(row['open']), 'high': float(row['high']),
            'low': float(row['low']), 'close': float(row['close']),
        }
        if pd.notna(pc) and float(pc) > 0:
            pct = limit_pct(str(symbol))
            bar['prev_close'] = float(pc)
            bar['limit_up'] = round(float(pc) * (1 + pct), 2)
            bar['limit_down'] = round(float(pc) * (1 - pct), 2)
            bar['constraint_source'] = 'panel_derived'
        else:
            bar['constraint_source'] = 'unknown'
        series[str(row['date'])] = bar
    return out


def exposure_from_points(points: List[Dict], dates=None) -> Dict[str, float]:
    """买卖点 → 逐日仓位系数。

    v7.33 修复（**这一条会改变历史回测数字**）：原来只输出"有买卖点的那些天"，
    而引擎的 ``apply_exposure_series`` 对没有点的日期保持满仓 —— 于是 ``sell``
    只在当天有效，第二天自动满仓。**卖出后不会维持空仓**，"择时"实际退化成
    "偶尔躲一天"。表现为：改了策略逻辑但回测数字一个不少（买入点本来就不改变
    满仓状态）。

    现在传 ``dates`` 时走 ``overlay.build_exposure_series(shift=0)``：动作保持到
    下一个动作。``shift=0`` 是因为位移由撮合层的 T+1 完成，这里再移会滞后两次。

    ``dates=None`` 保留旧行为（只给点、不带 hold 语义），仅为兼容单点调试与
    既有契约测试；**回测路径必须传 dates**。
    """
    if dates is not None:
        from timing.overlay import build_exposure_series
        return dict(build_exposure_series(points, dates, shift=0))
    exp: Dict[str, float] = {}
    for p in points or []:
        d = _norm_date(p.get('date'))
        if not d:
            continue
        try:
            exp[d] = max(0.0, min(1.0, float(p.get('exposure', 1.0))))
        except (TypeError, ValueError):
            continue
    return exp


def run_timing_backtest(df: pd.DataFrame, points: List[Dict], sid: str,
                        symbol: Optional[str] = None,
                        initial_capital: Optional[float] = None,
                        profile_name: str = 'standard') -> Dict:
    """把择时买卖点丢进共用引擎跑一遍，返回可直接下发给前端的绩效块。

    返回字段（口径全部随结果回显，页面不需要自己拼）：
    ``total_return / annual_return / max_drawdown / sharpe_ratio / sortino_ratio /
    win_rate / trade_count / sample_months / total_days / buy_hold_return /
    excess_return / constraint_coverage / timing_applied / cost_profile /
    execution_mode / engine_version / note``
    """
    code = str(symbol or '000001.SH')
    if df is None or df.empty:
        return {'available': False, 'note': '无行情数据，无法回测'}

    asc = df.copy()
    asc['date'] = asc['date'].map(_norm_date)
    asc = asc.sort_values('date').reset_index(drop=True)
    for col in ('open', 'high', 'low', 'close'):
        if col not in asc.columns:
            return {'available': False, 'note': f'行情缺字段 {col}，拒绝对拍'}
        asc[col] = pd.to_numeric(asc[col], errors='coerce')
    if asc[['open', 'high', 'low', 'close']].isna().any().any():
        return {'available': False, 'note': '行情含非法价，拒绝对拍'}

    profile = get_cost_profile(profile_name)
    cap = float(initial_capital if initial_capital is not None else profile.initial_capital)
    holdings = pd.DataFrame(1.0, index=list(asc['date']), columns=[code])
    prices = bars_to_prices(asc, code)
    exposure = exposure_from_points(points, asc['date'])

    # v7.33: 「全程空仓」是择时的正常态（策略卖出后一直不买回），不是数据不足。
    # 引擎对"全零权重行"的处理是**跳过**（对拍基础，不能改），于是整段空仓会让
    # daily_returns 攒不到 2 天 → 返回"行情收益数据不足"，页面上显示成"回测失败"。
    # 这里短路：不跑引擎，直接给 0% 与一条平净值曲线；口径仍随结果回显。
    if exposure and all(float(v) <= 0 for v in exposure.values()):
        dates = [str(d) for d in asc['date']]
        return {
            'available': True, 'symbol': code, 'total_return': 0.0,
            'annual_return': 0.0, 'annual_return_reason': '',
            'max_drawdown': 0.0, 'volatility': 0.0, 'sharpe_ratio': None,
            'sortino_ratio': None, 'win_rate': None, 'trade_count': 0,
            'sample_months': round(len(dates) / 21.0, 1), 'total_days': len(dates),
            'buy_hold_return': round((asc['close'].iloc[-1] / asc['close'].iloc[0] - 1) * 100, 2)
            if len(asc) > 1 and asc['close'].iloc[0] else None,
            'excess_return': None, 'timing_applied': True,
            'constraint_coverage': None, 'credibility': None,
            'equity_curve': [{'date': d, 'equity': cap} for d in dates],
            'equity_dates': dates,
            'execution_mode': 'flat_no_position', 'engine_version': 'flat_short_circuit',
            'cost_profile': profile.describe(),
            'note': '区间内策略全程空仓（无买入点或已卖出未买回），收益恒为 0；'
                    '这不是回测失败，也不产生交易成本。',
        }

    out = backtest_holdings(
        holdings, prices=prices, timing_exposure=exposure,
        cost_model=CostModel(profile.config),
        initial_capital=cap,
    )
    if not out.get('success', False):
        return {'available': False, 'note': out.get('message') or '回测失败',
                'cost_profile': profile.describe()}

    closes = asc['close'].astype(float).tolist()
    buy_hold = round((closes[-1] / closes[0] - 1) * 100, 2) if len(closes) > 1 and closes[0] else None
    total = out.get('total_return')
    excess = (round(float(total) - buy_hold, 2)
              if (total is not None and buy_hold is not None) else None)

    return {
        'available': True,
        'symbol': code,
        'total_return': total,
        'annual_return': out.get('annual_return'),
        'annual_return_reason': out.get('annual_return_reason', ''),
        'max_drawdown': out.get('max_drawdown'),
        'volatility': out.get('volatility'),
        'sharpe_ratio': out.get('sharpe_ratio'),
        'sortino_ratio': out.get('sortino_ratio'),
        'win_rate': out.get('win_rate'),
        'trade_count': len(out.get('trades') or []),
        'sample_months': out.get('sample_months'),
        'total_days': out.get('total_days'),
        'buy_hold_return': buy_hold,
        'excess_return': excess,
        'timing_applied': bool(out.get('timing_applied')),
        'constraint_coverage': out.get('constraint_coverage'),
        'credibility': out.get('credibility'),
        'equity_curve': out.get('equity_curve'),
        'equity_dates': out.get('equity_dates'),
        'execution_mode': out.get('execution_mode', 'T+1_open'),
        'engine_version': out.get('engine_version', ''),
        'cost_profile': out.get('cost_profile') or profile.describe(),
        'note': ('共用回测引擎口径：T 日收盘判 → 次日 09:30 开盘价成交，'
                 '含佣金/印花/过户费/滑点/冲击，涨停不可买、跌停不可卖'),
    }
