#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V5.0.2 T-5.0.22: 基准对比 (benchmark.py)

沪深300/中证500/中证1000/自定义基准 + 超额收益 + IR + alpha/beta/跟踪误差。
- BENCHMARKS: 内置指数注册表
- compare_with_benchmark(strat, bench): 纯函数绩效对比 (可注入/测试)
- fetch_benchmark_series(code, start, end, fetcher): 基准日收益序列 (fetcher 可注入)
- attach_benchmark(result, bench_returns, ...): 结果 dict 附加基准对比字段

测试: tests/test_backtest_benchmark.py。
"""
import logging
import math
from typing import Dict

import numpy as np

logger = logging.getLogger(__name__)

ANNUAL_DAYS = 252

BENCHMARKS = {
    "hs300": {"code": "000300.SH", "label": "沪深300"},
    "zz500": {"code": "000905.SH", "label": "中证500"},
    "zz1000": {"code": "000852.SH", "label": "中证1000"},
}


def benchmark_label(key):
    """基准显示名: 注册表返回 label, 未知按自定义代码原样返回。"""
    b = BENCHMARKS.get(key)
    return b["label"] if b else str(key)


def _resolve_code(code_or_key):
    b = BENCHMARKS.get(code_or_key)
    return b["code"] if b else code_or_key


def _annualize(cum, n):
    """累计收益 → 年化复利；样本不足或基数非法返回 None。"""
    if n <= 0 or (1.0 + cum) <= 0:
        return None
    return (1.0 + cum) ** (ANNUAL_DAYS / float(n)) - 1.0


def compare_with_benchmark(strat_returns, bench_returns,
                           strat_dates=None, bench_dates=None):
    """策略 vs 基准绩效对比。

    v7.31 (FR-A4):
    - 提供 ``strat_dates/bench_dates`` 时**按日期 join**，不再按位置截断；
    - ``benchmark_annual`` 用复利年化，不再等于累计收益；
    - 另给 ``excess_annual_compound`` 复利口径，旧算术口径保留在 ``excess_annual``。

    返回: {benchmark_total, benchmark_annual, excess_total, excess_annual,
           excess_annual_compound, alpha, beta, tracking_error,
           information_ratio, correlation}
    """
    empty = {"benchmark_total": None, "benchmark_annual": None,
             "excess_total": None, "excess_annual": None,
             "excess_annual_compound": None,
             "alpha": None, "beta": None, "tracking_error": None,
             "information_ratio": None, "correlation": None}
    if not strat_returns or not bench_returns:
        return empty
    if strat_dates is not None and bench_dates is not None:
        bmap = {str(d): float(r) for d, r in zip(bench_dates, bench_returns)}
        _s, _b = [], []
        for d, r in zip(strat_dates, strat_returns):
            key = str(d)
            if key in bmap:
                _s.append(float(r))
                _b.append(bmap[key])
        if len(_s) < 2:
            return empty
        s = np.asarray(_s, dtype=float)
        b = np.asarray(_b, dtype=float)
        n = len(_s)
    else:
        n = min(len(strat_returns), len(bench_returns))
        s = np.asarray(list(strat_returns)[:n], dtype=float)
        b = np.asarray(list(bench_returns)[:n], dtype=float)
    excess = s - b
    cum_s = float(np.prod(1.0 + s) - 1.0)
    cum_b = float(np.prod(1.0 + b) - 1.0)
    excess_total = ((1.0 + cum_s) / (1.0 + cum_b) - 1.0
                    if (1.0 + cum_b) != 0 else None)
    excess_annual = float(excess.mean() * ANNUAL_DAYS)
    excess_annual_compound = (_annualize(excess_total, n)
                              if excess_total is not None else None)
    te = float(excess.std(ddof=0) * math.sqrt(ANNUAL_DAYS)) if n > 1 else 0.0
    ir = (float(excess.mean() * ANNUAL_DAYS) / te) if te > 1e-12 else (
        0.0 if float(np.abs(excess).max()) < 1e-12 else None)
    var_b = float(b.var(ddof=0))
    beta = float(np.cov(s, b)[0, 1] / var_b) if var_b > 1e-12 else None
    alpha = (float(s.mean()) - (beta * float(b.mean())) if beta is not None
             else None)
    if alpha is not None:
        alpha = alpha * ANNUAL_DAYS
    corr = (float(np.corrcoef(s, b)[0, 1]) if n > 1 else None)
    return {"benchmark_total": cum_b, "benchmark_annual": _annualize(cum_b, n),
            "excess_total": excess_total, "excess_annual": excess_annual,
            "excess_annual_compound": excess_annual_compound,
            "alpha": alpha, "beta": beta,
            "tracking_error": te, "information_ratio": ir,
            "correlation": corr}


def fetch_benchmark_series(code_or_key, start_date, end_date, fetcher=None):
    """基准日收益序列。fetcher(code, start, end) -> list[float] 可注入 (测试/离线)。

    默认经 DataPortal 取指数 K 线计算日收益 (升序日期的 pct_change)。
    """
    code = _resolve_code(code_or_key)
    if fetcher is not None:
        return list(fetcher(code, start_date, end_date))
    try:
        from data_portal2 import get_portal
        # v7.31 (FR-A4): 尊重请求区间; 500 根不足以覆盖长区间, 提到 2000
        rows = get_portal().fetch("kline", code, period="daily",
                                  adjust="qfq", limit=2000)
        rows = sorted(rows, key=lambda r: r.get("trade_date", ""))
        if start_date:
            rows = [r for r in rows if str(r.get("trade_date", "")) >= str(start_date)]
        if end_date:
            rows = [r for r in rows if str(r.get("trade_date", "")) <= str(end_date)]
        closes = [r["close"] for r in rows if r.get("close") is not None]
        rets = []
        prev = None
        for c in closes:
            if prev is not None and prev > 0:
                rets.append(float(c) / float(prev) - 1.0)
            prev = c
        return rets
    except Exception as e:
        logger.warning("基准序列获取失败 %s: %s", code, e)
        return []


def attach_benchmark(result, bench_returns, strategy_returns=None,
                     benchmark_name="自定义基准"):
    """结果 dict 附加基准对比字段 (benchmark_returns 为空则跳过)。"""
    if not bench_returns:
        return result
    if strategy_returns is None:
        eq = result.get("equity_curve")
        if not eq:
            return result
        # v7.31 (FR-A4): equity_curve 可能是金额(起点=初始资金)或净值(起点=1)。
        # 旧实现 eq[0]-1 对金额序列会得到 999999, 现按起点量级判定首项收益。
        vals = [float(e.get('equity')) if isinstance(e, dict) else float(e) for e in eq]
        first = vals[0] if vals else 0.0
        first_ret = (first - 1.0) if 0.5 <= first <= 50 else 0.0
        strategy_returns = [first_ret] + [
            (vals[i] / vals[i - 1] - 1.0) if vals[i - 1] else 0.0
            for i in range(1, len(vals))]
    cmp = compare_with_benchmark(strategy_returns, bench_returns)
    cmp["benchmark_name"] = benchmark_name
    result["benchmark"] = cmp
    return result


# ==================== 分年度报告 (T-5.1.26 / FR-5.1.2.6) ====================

def yearly_returns(dates, daily_returns) -> Dict[str, float]:
    """分年度复利收益: {year: 累计收益}。

    dates: 与 daily_returns 等长的日期列表 (YYYY-MM-DD 或 YYYYMMDD)。
    """
    yearly: Dict[str, float] = {}
    for d, r in zip(dates, daily_returns):
        try:
            year = str(d)[:4]
        except (TypeError, ValueError):
            continue
        if r is None:
            continue
        yearly.setdefault(year, 1.0)
        yearly[year] *= (1 + float(r))
    return {y: v - 1.0 for y, v in yearly.items()}


def yearly_excess(dates, strategy_returns, bench_returns) -> Dict[str, float]:
    """分年度超额收益: 策略年收益 - 基准年收益。"""
    s = yearly_returns(dates, strategy_returns)
    b = yearly_returns(dates, bench_returns)
    years = sorted(set(s) | set(b))
    return {y: s.get(y, 0.0) - b.get(y, 0.0) for y in years}


def yearly_benchmark_report(dates, strategy_returns, bench_returns,
                            benchmark_name="基准") -> Dict:
    """分年度报告: [{year, strategy, benchmark, excess}] + best/worst 年份。"""
    s = yearly_returns(dates, strategy_returns)
    b = yearly_returns(dates, bench_returns)
    years = sorted(set(s) | set(b))
    rows = []
    for y in years:
        rows.append({
            'year': y,
            'strategy': round(s.get(y, 0.0) * 100, 2),
            'benchmark': round(b.get(y, 0.0) * 100, 2),
            'excess': round(s.get(y, 0.0) - b.get(y, 0.0), 4),
        })
    if not rows:
        return {'years': [], 'best_year': None, 'worst_year': None}
    best = max(rows, key=lambda r: r['excess'])
    worst = min(rows, key=lambda r: r['excess'])
    return {
        'years': rows,
        'best_year': best['year'],
        'worst_year': worst['year'],
        'benchmark_name': benchmark_name,
    }
